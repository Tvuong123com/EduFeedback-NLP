"""
Module quản lý xử lý phản hồi hàng loạt phi đồng bộ (Background Batch Processor).
Hỗ trợ:
- Tiếp nhận danh sách câu hoặc tệp tin (.csv, .xlsx, .xls)
- Tự động nhận diện cột chứa văn bản phản hồi
- Xử lý trên luồng nền (ThreadPoolExecutor) không làm nghẽn API/Web
- Cập nhật tiến độ phần trăm (progress_pct) thời gian thực
- Tính toán tổng hợp KPI Cảm xúc, Chủ đề và đếm số lượng cảnh báo khẩn cấp
- Lưu trữ kết quả vào cơ sở dữ liệu nếu được yêu cầu
"""

import io
import time
import uuid
import logging
from datetime import datetime, timezone
from threading import Lock
from concurrent.futures import ThreadPoolExecutor
from typing import Dict, List, Optional, Any

import pandas as pd

from src.predict import predict_single

logger = logging.getLogger(__name__)

# Danh sách tên cột tiềm năng chứa văn bản phản hồi
CANDIDATE_TEXT_COLUMNS = [
    "feedback",
    "noi_dung_phan_hoi",
    "noi_dung",
    "sentence",
    "cau",
    "text",
    "phan_hoi",
    "nhan_xet",
    "content",
    "comment",
]


class BatchJob:
    """Đối tượng lưu trữ trạng thái và tiến độ của một tác vụ xử lý lô."""

    def __init__(
        self,
        job_id: str,
        total_items: int,
        filename: Optional[str] = None,
        save_to_db: bool = False,
    ):
        self.job_id = job_id
        self.filename = filename
        self.save_to_db = save_to_db
        self.status = "queued"  # queued, processing, completed, failed
        self.total_items = total_items
        self.processed_items = 0
        self.progress_pct = 0.0
        self.urgent_count = 0
        self.created_at = datetime.now(timezone.utc)
        self.started_at: Optional[datetime] = None
        self.completed_at: Optional[datetime] = None
        self.duration_seconds: float = 0.0
        self.results: List[Dict[str, Any]] = []
        self.sentiment_summary: Dict[str, int] = {
            "Tích cực": 0,
            "Trung lập": 0,
            "Tiêu cực": 0,
        }
        self.topic_summary: Dict[str, int] = {
            "Giảng viên": 0,
            "Chương trình": 0,
            "Cơ sở vật chất": 0,
            "Khác": 0,
        }
        self.error_message: Optional[str] = None

    def to_status_dict(self) -> Dict[str, Any]:
        """Xuất thông tin trạng thái phục vụ API polling."""
        return {
            "job_id": self.job_id,
            "status": self.status,
            "filename": self.filename,
            "total_items": self.total_items,
            "processed_items": self.processed_items,
            "progress_pct": round(self.progress_pct, 1),
            "urgent_count": self.urgent_count,
            "duration_seconds": round(self.duration_seconds, 2),
            "created_at": self.created_at.isoformat(),
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "sentiment_summary": self.sentiment_summary,
            "topic_summary": self.topic_summary,
            "error_message": self.error_message,
        }

    def to_result_dict(self) -> Dict[str, Any]:
        """Xuất toàn bộ kết quả phân tích sau khi hoàn tất."""
        status_data = self.to_status_dict()
        status_data["results"] = self.results
        return status_data


class BatchProcessor:
    """Hệ thống quản lý hàng đợi và thực thi xử lý lô phi đồng bộ."""

    def __init__(self, max_workers: int = 2):
        self.executor = ThreadPoolExecutor(max_workers=max_workers, thread_name_prefix="EduBatchWorker")
        self.jobs: Dict[str, BatchJob] = {}
        self.lock = Lock()

    def submit_job_texts(self, texts: List[str], save_to_db: bool = False) -> str:
        """Đưa danh sách văn bản vào hàng đợi xử lý nền."""
        valid_texts = [str(t).strip() for t in texts if str(t).strip()]
        job_id = str(uuid.uuid4())
        job = BatchJob(job_id=job_id, total_items=len(valid_texts), save_to_db=save_to_db)

        with self.lock:
            self.jobs[job_id] = job

        df = pd.DataFrame({"sentence": valid_texts})
        self.executor.submit(self._run_job_processing, job_id, df, "sentence", save_to_db)
        return job_id

    def submit_job_file(
        self,
        file_bytes: bytes,
        filename: str,
        text_column: Optional[str] = None,
        save_to_db: bool = False,
    ) -> str:
        """Đưa tệp tin CSV / Excel vào hàng đợi phân tích nền."""
        job_id = str(uuid.uuid4())

        # Đọc dữ liệu từ byte stream
        try:
            if filename.lower().endswith(".csv"):
                try:
                    df = pd.read_csv(io.BytesIO(file_bytes), encoding="utf-8")
                except UnicodeDecodeError:
                    df = pd.read_csv(io.BytesIO(file_bytes), encoding="utf-8-sig")
            elif filename.lower().endswith((".xlsx", ".xls")):
                df = pd.read_excel(io.BytesIO(file_bytes))
            else:
                raise ValueError("Định dạng tệp không được hỗ trợ. Vui lòng tải lên .csv hoặc .xlsx!")
        except Exception as e:
            job = BatchJob(job_id=job_id, total_items=0, filename=filename)
            job.status = "failed"
            job.error_message = f"Lỗi đọc file: {str(e)}"
            with self.lock:
                self.jobs[job_id] = job
            return job_id

        # Tự động nhận diện cột văn bản
        resolved_col = text_column
        if not resolved_col or resolved_col not in df.columns:
            for col in df.columns:
                col_clean = str(col).lower().strip()
                if any(cand in col_clean for cand in CANDIDATE_TEXT_COLUMNS):
                    resolved_col = col
                    break

        if not resolved_col:
            # Chọn cột kiểu chuỗi đầu tiên nếu không khớp từ khóa
            for col in df.columns:
                if df[col].dtype == object:
                    resolved_col = col
                    break

        if not resolved_col:
            job = BatchJob(job_id=job_id, total_items=len(df), filename=filename)
            job.status = "failed"
            job.error_message = "Không tìm thấy cột chứa nội dung văn bản phản hồi trong tệp."
            with self.lock:
                self.jobs[job_id] = job
            return job_id

        job = BatchJob(job_id=job_id, total_items=len(df), filename=filename, save_to_db=save_to_db)
        with self.lock:
            self.jobs[job_id] = job

        self.executor.submit(self._run_job_processing, job_id, df, resolved_col, save_to_db)
        return job_id

    def _run_job_processing(
        self,
        job_id: str,
        df: pd.DataFrame,
        text_column: str,
        save_to_db: bool = False,
    ) -> None:
        """Hàm công nhân (Worker) chạy trên luồng phụ để suy luận theo từng lô."""
        with self.lock:
            job = self.jobs.get(job_id)
            if not job:
                return
            job.status = "processing"
            job.started_at = datetime.now(timezone.utc)

        t_start = time.time()
        results: List[Dict[str, Any]] = []
        urgent_count = 0
        sentiment_summary = {"Tích cực": 0, "Trung lập": 0, "Tiêu cực": 0}
        topic_summary = {"Giảng viên": 0, "Chương trình": 0, "Cơ sở vật chất": 0, "Khác": 0}

        try:
            total = len(df)
            for idx, (_, row) in enumerate(df.iterrows()):
                raw_text = str(row[text_column]).strip()
                if not raw_text or raw_text.lower() == "nan":
                    continue

                # Suy luận NLP đơn lẻ
                pred = predict_single(raw_text)
                results.append(pred)

                # Cập nhật thống kê
                sent_lbl = pred.get("sentiment_label", "")
                if sent_lbl in sentiment_summary:
                    sentiment_summary[sent_lbl] += 1

                topic_lbl = pred.get("topic_label", "")
                if topic_lbl in topic_summary:
                    topic_summary[topic_lbl] += 1

                if pred.get("is_urgent", False):
                    urgent_count += 1

                # Cập nhật tiến độ mỗi 5 dòng hoặc khi đến dòng cuối
                if (idx + 1) % 5 == 0 or (idx + 1) == total:
                    with self.lock:
                        job.processed_items = idx + 1
                        job.progress_pct = ((idx + 1) / total) * 100.0 if total > 0 else 100.0
                        job.urgent_count = urgent_count
                        job.sentiment_summary = sentiment_summary.copy()
                        job.topic_summary = topic_summary.copy()
                        job.duration_seconds = time.time() - t_start

            # Lưu vào Database và tự động sinh phiếu xử lý SLA cho các dòng khẩn cấp nếu được yêu cầu
            if save_to_db and results:
                try:
                    from src.db.session import get_db_session
                    from src.db.repository import create_feedback, create_action_ticket
                    from src.recommendation import recommend_action

                    with get_db_session() as db:
                        for item in results:
                            fb = create_feedback(
                                db=db,
                                raw_text=item["original_text"],
                                cleaned_text=item["processed_text"],
                                sentiment_id=item["sentiment_id"],
                                sentiment_label=item["sentiment_label"],
                                sentiment_confidence=item["sentiment_confidence"],
                                topic_id=item["topic_id"],
                                topic_label=item["topic_label"],
                                topic_confidence=item["topic_confidence"],
                                is_urgent=item["is_urgent"],
                                urgent_reason=item["urgent_reason"],
                            )
                            if item.get("is_urgent") or item.get("sentiment_id") == 0:
                                rec = recommend_action(
                                    item["original_text"],
                                    sentiment_id=item["sentiment_id"],
                                    topic_id=item["topic_id"],
                                    is_urgent=bool(item.get("is_urgent")),
                                )
                                if rec.auto_ticket_recommended or item.get("is_urgent"):
                                    create_action_ticket(
                                        db=db,
                                        feedback_id=fb.id,
                                        ticket_type=rec.ticket_type,
                                        priority=rec.priority,
                                        assigned_department=rec.target_department,
                                        description=item["original_text"],
                                        recommendation_action=rec.action_plan,
                                    )
                except Exception as db_err:
                    logger.warning(f"Không thể lưu kết quả batch vào database: {db_err}")

            with self.lock:
                job.status = "completed"
                job.completed_at = datetime.now(timezone.utc)
                job.duration_seconds = time.time() - t_start
                job.results = results
                job.processed_items = len(results)
                job.progress_pct = 100.0

        except Exception as exc:
            with self.lock:
                job.status = "failed"
                job.error_message = f"Lỗi trong quá trình xử lý lô: {str(exc)}"
                job.duration_seconds = time.time() - t_start

    def get_job_status(self, job_id: str) -> Optional[Dict[str, Any]]:
        """Lấy thông tin tiến độ của một job."""
        with self.lock:
            job = self.jobs.get(job_id)
            if not job:
                return None
            return job.to_status_dict()

    def get_job_results(self, job_id: str) -> Optional[Dict[str, Any]]:
        """Lấy toàn bộ kết quả phân tích chi tiết của một job."""
        with self.lock:
            job = self.jobs.get(job_id)
            if not job:
                return None
            return job.to_result_dict()

    def list_jobs(self, limit: int = 50) -> List[Dict[str, Any]]:
        """Lấy danh sách các jobs gần đây."""
        with self.lock:
            job_list = [j.to_status_dict() for j in self.jobs.values()]
        job_list.sort(key=lambda x: x["created_at"], reverse=True)
        return job_list[:limit]


# Khởi tạo singleton processor dùng chung
batch_processor = BatchProcessor(max_workers=2)
