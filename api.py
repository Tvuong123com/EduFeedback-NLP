"""
REST API Backend cho hệ thống EduFeedback AI.
Cung cấp dịch vụ Microservice chuẩn hóa phục vụ phân tích Cảm xúc và phân loại Chủ đề cho phản hồi của sinh viên.
Đặc biệt chuyên biệt hóa cho:
- Phân tích Cảm xúc (Sentiment): 0 (Tiêu cực), 1 (Trung lập), 2 (Tích cực)
- Phân loại Chủ đề (Topic): 0 (Giảng viên), 1 (Chương trình), 2 (Cơ sở vật chất), 3 (Khác)
- Phân tích Đa khía cạnh (Multi-aspect ABSA): Tách mệnh đề đối lập và nhận diện đa chủ đề
- Quản trị Phân cấp Giáo dục: Khoa, Bộ môn, Giảng viên, Học phần
- Quản trị Điểm nóng & Phiếu Sự cố (Action Tickets): Kanban lifecycle và gợi ý hành động tự động
"""

import sys
import re
import csv
import json
from pathlib import Path
from typing import Dict, List, Any, Optional
from datetime import datetime

from fastapi import FastAPI, HTTPException, Request, status, Depends, Query, UploadFile, File
from fastapi.responses import Response, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from sqlalchemy import select, desc

from src.batch_processor import batch_processor
from src.schemas import (
    BatchJobSubmitResponse,
    BatchJobStatusResponse,
    BatchJobResultResponse,
)

PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.data_loader import TOPIC_MAP, TOPIC_COLORS, SENTIMENT_MAP, SENTIMENT_COLORS
from src.predict import predict_single, load_models, explain_prediction, triage_feedback_quality
from src.db import (
    get_db,
    get_db_session,
    init_db,
    Faculty,
    Department,
    Lecturer,
    Course,
    Semester,
    ClassSection,
    Feedback,
    FeedbackAspect,
    ActionTicket,
    TicketLog,
    create_faculty,
    get_faculties,
    get_faculty_by_code,
    create_department,
    get_departments,
    create_lecturer,
    get_lecturers,
    get_lecturer_by_id,
    create_course,
    get_courses,
    create_feedback,
    get_feedbacks,
    count_feedbacks,
    get_feedback_statistics,
    create_action_ticket,
    get_action_tickets,
    update_ticket_status,
    seed_default_academic_hierarchy,
    ensure_rich_academic_seed,
    resolve_or_create_class_section,
    get_sla_monitoring_summary,
    get_faculty_analytics_summary,
    get_feedback_tracking_detail,
    get_low_confidence_feedbacks,
    verify_and_override_feedback,
    seed_default_campaigns,
    create_survey_campaign,
    get_survey_campaigns,
    get_campaign_by_code,
    upvote_feedback,
    respond_to_ticket,
    submit_ticket_csat,
    get_public_campus_feed,
)
from src.schemas.models import (
    FeedbackRequest,
    FeedbackResponse,
    BatchFeedbackRequest,
    BatchFeedbackResponse,
    AspectClauseResult,
    MultiAspectFeedbackResponse,
    ActionTicketCreate,
    ActionTicketResponse,
    FacultyResponse,
    LecturerProfileResponse,
)

# Khởi tạo ứng dụng FastAPI
app = FastAPI(
    title="EduFeedback AI - REST API Engine",
    description=(
        "Microservice cung cấp API phân tích Cảm xúc (Sentiment), phân loại Chủ đề (Topic), "
        "phân tích Đa khía cạnh (Multi-aspect ABSA) và quản trị trải nghiệm giáo dục chuẩn EdTech."
    ),
    version="2.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Cấu hình CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# =====================================================================
# CÁC PYDANTIC SCHEMAS MỞ RỘNG (EXTENDED SCHEMAS)
# =====================================================================
class TopicClassInfo(BaseModel):
    """Thông tin chi tiết của một lớp chủ đề."""
    id: int
    name: str
    color: str
    description: str


class TopicMetadataResponse(BaseModel):
    """Schema thông tin siêu dữ liệu của Nhiệm vụ 2 (Chủ đề)."""
    task_name: str
    total_classes: int
    classes: List[TopicClassInfo]


class FacultyCreateRequest(BaseModel):
    """Yêu cầu tạo mới một Khoa / Viện."""
    code: str = Field(..., min_length=1, max_length=20, description="Mã khoa (vd: SE, CS)")
    name: str = Field(..., min_length=1, max_length=200, description="Tên khoa đầy đủ")
    dean_name: Optional[str] = Field(None, description="Tên Trưởng khoa")


class DepartmentResponse(BaseModel):
    """Thông tin Bộ môn."""
    id: int
    faculty_id: int
    code: str
    name: str


class DepartmentCreateRequest(BaseModel):
    """Yêu cầu tạo mới Bộ môn."""
    faculty_id: int = Field(..., description="Mã định danh Khoa trực thuộc")
    code: str = Field(..., min_length=1, max_length=20, description="Mã bộ môn")
    name: str = Field(..., min_length=1, max_length=200, description="Tên bộ môn")


class CourseResponse(BaseModel):
    """Thông tin Môn học / Học phần."""
    id: int
    department_id: int
    course_code: str
    course_name: str
    credits: int


class CourseCreateRequest(BaseModel):
    """Yêu cầu tạo mới Môn học."""
    department_id: int = Field(..., description="Mã định danh Bộ môn phụ trách")
    course_code: str = Field(..., min_length=1, max_length=20, description="Mã học phần")
    course_name: str = Field(..., min_length=1, max_length=200, description="Tên học phần")
    credits: int = Field(3, ge=1, le=10, description="Số tín chỉ")


class LecturerResponse(BaseModel):
    """Thông tin Giảng viên cơ bản."""
    id: int
    department_id: int
    staff_code: str
    full_name: str
    email: Optional[str] = None
    title: Optional[str] = None


class LecturerCreateRequest(BaseModel):
    """Yêu cầu tạo mới Giảng viên."""
    department_id: int = Field(..., description="Mã định danh Bộ môn trực thuộc")
    staff_code: str = Field(..., min_length=1, max_length=20, description="Mã số cán bộ/giảng viên")
    full_name: str = Field(..., min_length=1, max_length=100, description="Họ và tên giảng viên")
    email: Optional[str] = None
    title: Optional[str] = None


class UpdateTicketStatusRequest(BaseModel):
    """Yêu cầu cập nhật trạng thái phiếu sự cố."""
    status: str = Field(..., description="Trạng thái mới: NEW, IN_PROGRESS, RESOLVED, CLOSED")
    note: Optional[str] = Field(None, description="Ghi chú cập nhật tiến độ xử lý")


class TicketLogResponse(BaseModel):
    """Nhật ký biến động trạng thái của phiếu sự cố."""
    id: int
    ticket_id: int
    previous_status: str
    new_status: str
    note: str
    changed_at: datetime


class HotspotItem(BaseModel):
    """Bản ghi sự cố / điểm nóng khẩn cấp."""
    id: int
    raw_text: str
    topic_label: str
    sentiment_label: str
    urgent_reason: Optional[str] = None
    location: Optional[str] = None
    device: Optional[str] = None
    created_at: datetime


class HotspotsResponse(BaseModel):
    """Phản hồi danh sách điểm nóng toàn trường."""
    total_urgent: int
    facility_issues_count: int
    lecturer_issues_count: int
    hotspots: List[HotspotItem]


class AnalyticsOverviewResponse(BaseModel):
    """Tổng quan KPI phân tích phục vụ Dashboard điều hành."""
    total_feedbacks: int
    positive_count: int
    negative_count: int
    neutral_count: int
    urgent_count: int
    satisfaction_rate: float
    sentiment_distribution: Dict[str, int]
    topic_distribution: Dict[str, int]


# =====================================================================
# HÀM BỔ TRỢ: TÁCH MỆNH ĐỀ & GỢI Ý HÀNH ĐỘNG (DOMAIN HELPERS)
# =====================================================================
def split_feedback_clauses(text: str) -> List[str]:
    """
    Phân tách câu phản hồi tiếng Việt thành các mệnh đề thành phần dựa trên
    các liên từ tương phản, liên từ đẳng lập và dấu phân câu.
    Ví dụ: 'Thầy dạy rất hay nhưng máy chiếu phòng B102 mờ quá'
    -> ['Thầy dạy rất hay', 'máy chiếu phòng B102 mờ quá']
    """
    if not isinstance(text, str) or not text.strip():
        return []

    raw = text.strip()

    # Thử gọi từ src.preprocess nếu đã được cài đặt
    try:
        from src.preprocess import split_complex_clauses
        result = split_complex_clauses(raw)
        if result:
            return result
    except (ImportError, AttributeError):
        pass

    try:
        from src.preprocess import split_clauses
        result = split_clauses(raw)
        if result:
            return result
    except (ImportError, AttributeError):
        pass

    # Phân tách theo regex liên từ tiếng Việt chuẩn
    pattern = (
        r"(?:,\s*|\s+)"
        r"(?:nhưng mà|tuy nhiên|thế nhưng|mỗi tội|dù vậy|trái lại|ngược lại|mặc dù|nhưng|song)"
        r"(?:\s+|,|\b)|;\s*"
    )
    splits = re.split(pattern, raw, flags=re.IGNORECASE)
    clauses = [s.strip(" ,.;-") for s in splits if s and len(s.strip(" ,.;-")) >= 3]
    return clauses if clauses else [raw]


def generate_recommendation_for_aspect(
    clause: str, topic_id: int, sentiment_id: int, is_urgent: bool
) -> Optional[str]:
    """
    Tự động sinh gợi ý hành động cụ thể cho từng khía cạnh phản hồi tiêu cực / khẩn cấp.
    """
    if sentiment_id != 0 and not is_urgent:
        return None

    try:
        from src.recommendation import recommend_action
        rec_obj = recommend_action(
            clause,
            sentiment_id=sentiment_id,
            topic_id=topic_id,
            is_urgent=is_urgent,
        )
        if rec_obj:
            if getattr(rec_obj, "action_plan", None):
                return f"{rec_obj.title}: {rec_obj.action_plan}"
            if getattr(rec_obj, "action_description", None):
                return rec_obj.action_description
    except (ImportError, AttributeError):
        pass

    try:
        from src.recommendation import generate_action_recommendation
        return generate_action_recommendation(clause, topic_id, sentiment_id, is_urgent)
    except (ImportError, AttributeError):
        pass

    clause_lower = clause.lower()

    if topic_id == 2:  # Cơ sở vật chất
        loc_match = re.search(r"\b(phòng\s+[a-z0-9\.\-]+|[a-z]\d{3}|khu\s+[a-z]|lab\s+[a-z0-9]+)\b", clause_lower)
        location = loc_match.group(0).upper() if loc_match else "phòng học liên quan"

        device = "thiết bị phòng học"
        if any(w in clause_lower for w in ["máy chiếu", "projector"]):
            device = "máy chiếu"
        elif any(w in clause_lower for w in ["điều hòa", "máy lạnh", "máy điều hoà"]):
            device = "hệ thống điều hòa"
        elif any(w in clause_lower for w in ["wifi", "mạng", "internet"]):
            device = "hệ thống mạng Wifi"
        elif any(w in clause_lower for w in ["mic", "micro", "loa", "âm thanh"]):
            device = "hệ thống âm thanh / micro"
        elif any(w in clause_lower for w in ["máy tính", "pc", "máy lab"]):
            device = "dàn máy tính phòng lab"
        elif any(w in clause_lower for w in ["bàn", "ghế"]):
            device = "bàn ghế học tập"

        return f"Tạo phiếu bảo trì gấp {device} tại {location} gửi Phòng Quản trị Thiết bị (SLA: 24h)."

    elif topic_id == 0:  # Giảng viên
        if any(w in clause_lower for w in ["nhanh", "chậm", "tốc độ", "không kịp", "chép"]):
            return "Đề xuất điều chỉnh nhịp độ bài giảng và dành 10 phút cuối giờ tóm tắt các điểm chốt kiến thức trọng tâm."
        elif any(w in clause_lower for w in ["slide", "tài liệu", "giáo trình", "bài giảng"]):
            return "Đề xuất chia sẻ trước slide và học liệu điện tử lên LMS tối thiểu 24 giờ trước buổi học."
        elif any(w in clause_lower for w in ["bài tập", "đồ án", "tiêu chí", "rubric", "chấm điểm"]):
            return "Đề xuất công bố bảng tiêu chí chấm điểm (Rubric) chi tiết và chia nhỏ các mốc đánh giá bài tập lớn."
        return "Đề xuất tăng cường khảo sát ẩn danh giữa kỳ và tổ chức buổi thảo luận mở lắng nghe nguyện vọng sinh viên."

    elif topic_id == 1:  # Chương trình
        if any(w in clause_lower for w in ["nặng", "quá tải", "nhiều môn", "khó"]):
            return "Đề xuất rà soát khối lượng học tập và cân đối phân bổ thời lượng giữa lý thuyết và thực hành trong học kỳ tới."
        elif any(w in clause_lower for w in ["lạc hậu", "cũ", "thực tế", "thực tiễn"]):
            return "Đề xuất cập nhật giáo trình theo công nghệ mới và bổ sung bài toán thực tế từ doanh nghiệp."
        return "Gửi kiến nghị đến Ban chủ nhiệm Khoa rà soát chuẩn đầu ra môn học."

    return "Chuyển tiếp ý kiến phản hồi đến đơn vị phụ trách để xử lý theo quy trình tiếp nhận."


def extract_hotspot_entities(text: str) -> Dict[str, Optional[str]]:
    """Trích xuất vị trí phòng học và thiết bị gặp sự cố từ văn bản."""
    text_lower = text.lower()
    loc_match = re.search(r"\b(phòng\s+[a-z0-9\.\-]+|[a-z]\d{3}|khu\s+[a-z]|lab\s+[a-z0-9]+)\b", text_lower)
    location = loc_match.group(0).upper() if loc_match else None

    device = None
    if any(w in text_lower for w in ["máy chiếu", "projector"]):
        device = "Máy chiếu"
    elif any(w in text_lower for w in ["điều hòa", "máy lạnh", "máy điều hoà"]):
        device = "Điều hòa"
    elif any(w in text_lower for w in ["wifi", "mạng", "internet"]):
        device = "Wifi"
    elif any(w in text_lower for w in ["mic", "micro", "loa", "âm thanh"]):
        device = "Micro / Loa"
    elif any(w in text_lower for w in ["máy tính", "pc", "máy lab"]):
        device = "Máy tính Lab"
    elif any(w in text_lower for w in ["bàn", "ghế"]):
        device = "Bàn ghế"

    return {"location": location, "device": device}


def seed_initial_feedbacks_if_empty(db: Session):
    """Nạp dữ liệu phản hồi thực tế từ sample_feedback.csv nếu DB chưa có bản ghi phản hồi nào."""
    if count_feedbacks(db) > 0:
        return
    csv_path = PROJECT_ROOT / "sample_feedback.csv"
    if not csv_path.exists():
        return
    try:
        with open(csv_path, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                text = row.get("noi_dung_phan_hoi", "").strip()
                if not text:
                    continue
                pred = predict_single(text)
                fb = create_feedback(
                    db=db,
                    raw_text=text,
                    cleaned_text=pred.get("processed_text", text),
                    sentiment_id=pred.get("sentiment_id", 1),
                    sentiment_label=pred.get("sentiment_label", "Trung lập"),
                    sentiment_confidence=pred.get("sentiment_confidence", 0.0),
                    topic_id=pred.get("topic_id", 3),
                    topic_label=pred.get("topic_label", "Khác"),
                    topic_confidence=pred.get("topic_confidence", 0.0),
                    is_urgent=pred.get("is_urgent", False),
                    urgent_reason=pred.get("urgent_reason", ""),
                )
                if pred.get("is_urgent", False):
                    rec = generate_recommendation_for_aspect(
                        text, pred.get("topic_id", 2), pred.get("sentiment_id", 0), True
                    )
                    create_action_ticket(
                        db=db,
                        feedback_id=fb.id,
                        ticket_type="FACILITY" if pred.get("topic_id") == 2 else "PEDAGOGY",
                        priority="HIGH",
                        assigned_department="Phòng Quản trị Thiết bị" if pred.get("topic_id") == 2 else "Ban Chủ nhiệm Khoa",
                        description=text,
                        recommendation_action=rec or "Xử lý sự cố kỹ thuật khẩn cấp.",
                    )
        db.commit()
    except Exception as e:
        db.rollback()
        print(f"[CẢNH BÁO] Không thể nạp sample_feedback.csv vào DB: {e}")


# =====================================================================
# STARTUP EVENT & HELPER
# =====================================================================
@app.on_event("startup")
def startup_event():
    """Tải trước mô hình học máy và khởi tạo dữ liệu quan hệ khi khởi động máy chủ."""
    try:
        load_models()
    except Exception as e:
        print(f"[CẢNH BÁO] Không thể nạp mô hình khi khởi động: {e}")

    try:
        init_db()
        with get_db_session() as db:
            seed_default_academic_hierarchy(db)
            ensure_rich_academic_seed(db)
            seed_initial_feedbacks_if_empty(db)
            seed_default_campaigns(db)
    except Exception as e:
        print(f"[CẢNH BÁO] Không thể khởi tạo / seed DB khi khởi động: {e}")


# Khởi tạo DB tables ngay thời điểm import (đáp ứng TestClient và CLI tools)
try:
    init_db()
    with get_db_session() as _init_db_s:
        seed_default_academic_hierarchy(_init_db_s)
        ensure_rich_academic_seed(_init_db_s)
        seed_initial_feedbacks_if_empty(_init_db_s)
        seed_default_campaigns(_init_db_s)
except Exception as _e_init:
    print(f"[CẢNH BÁO] Khởi tạo DB ban đầu: {_e_init}")


def _load_metrics_json() -> Dict[str, Any]:
    metrics_path = PROJECT_ROOT / "models" / "metrics.json"
    if not metrics_path.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Tệp thông số đánh giá 'models/metrics.json' không tồn tại."
        )
    with open(metrics_path, "r", encoding="utf-8") as f:
        return json.load(f)


FRONTEND_DIST_DIR = PROJECT_ROOT / "frontend" / "dist"
FRONTEND_INDEX_HTML = FRONTEND_DIST_DIR / "index.html"


# =====================================================================
# API ENDPOINTS: THÔNG TIN HỆ THỐNG & ĐÁNH GIÁ (BASELINE)
# =====================================================================
@app.get("/", tags=["Thông tin chung"])
def get_root(request: Request):
    """Phục vụ Giao diện Web React Apple Liquid Glass cho trình duyệt, hoặc trả JSON trạng thái cho API client."""
    accept_header = (request.headers.get("accept") or "").lower()
    if "text/html" in accept_header and FRONTEND_INDEX_HTML.exists():
        return FileResponse(str(FRONTEND_INDEX_HTML), media_type="text/html")

    return {
        "name": "EduFeedback AI - Backend & API Engine",
        "status": "online",
        "docs": "/docs",
        "version": "2.0.0",
        "supported_tasks": {
            "task_1_sentiment": "0: Tiêu cực, 1: Trung lập, 2: Tích cực",
            "task_2_topic": "0: Giảng viên, 1: Chương trình, 2: Cơ sở vật chất, 3: Khác",
            "task_3_multi_aspect": "Phân tích Đa khía cạnh dựa trên mệnh đề (Clause Splitter ABSA)",
            "task_4_action_tickets": "Quản trị phiếu sự cố khẩn cấp (Kanban lifecycle & Recommendations)",
            "task_5_academic_hierarchy": "Quản lý Khoa, Bộ môn, Môn học, Giảng viên"
        }
    }


@app.get("/health", tags=["Hệ thống"])
def health_check():
    """Kiểm tra sức khỏe dịch vụ và độ sẵn sàng của mô hình học máy."""
    try:
        sentiment_model, topic_model = load_models()
        models_ready = sentiment_model is not None and topic_model is not None
    except Exception as exc:
        return {
            "status": "degraded",
            "models_loaded": False,
            "error": str(exc)
        }

    return {
        "status": "healthy",
        "models_loaded": models_ready,
        "device": "CPU"
    }


@app.get("/topics", response_model=TopicMetadataResponse, tags=["Nhiệm vụ 2: Chủ đề"])
def get_topics_metadata():
    """
    Trả về danh mục chi tiết 4 lớp Chủ đề của Nhiệm vụ 2:
    - 0: Giảng viên
    - 1: Chương trình
    - 2: Cơ sở vật chất
    - 3: Khác
    """
    topic_descriptions = {
        0: "Đội ngũ giảng dạy: phong cách giảng dạy, thái độ, kiến thức chuyên môn, phản hồi sinh viên.",
        1: "Chương trình đào tạo: cấu trúc môn học, tiến độ, tính thực tế, giáo trình, khối lượng bài tập.",
        2: "Cơ sở vật chất: phòng học, điều hòa, quạt, máy chiếu, phòng thí nghiệm, máy tính, mạng Wifi.",
        3: "Các chủ đề khác: học phí, thủ tục hành chính, quy chế thi, hoạt động đoàn hội, giữ xe."
    }

    classes = [
        TopicClassInfo(
            id=topic_id,
            name=name,
            color=TOPIC_COLORS.get(topic_id, "#6B7280"),
            description=topic_descriptions.get(topic_id, "")
        )
        for topic_id, name in sorted(TOPIC_MAP.items())
    ]

    return TopicMetadataResponse(
        task_name="Nhiệm vụ 2: Phân loại Chủ đề (Topic Classification)",
        total_classes=len(classes),
        classes=classes
    )


@app.get("/labels", tags=["Thông tin chung"])
def get_all_labels():
    """Cung cấp ánh xạ nhãn đầy đủ cho cả hai tác vụ Cảm xúc & Chủ đề."""
    return {
        "sentiment_map": SENTIMENT_MAP,
        "sentiment_colors": SENTIMENT_COLORS,
        "topic_map": TOPIC_MAP,
        "topic_colors": TOPIC_COLORS
    }


@app.post("/predict", response_model=FeedbackResponse, tags=["Dự đoán Suy luận"])
def predict_feedback(request: FeedbackRequest):
    """
    Thực hiện suy luận cho một câu phản hồi duy nhất.
    Đầu ra bao gồm nhãn Cảm xúc & Chủ đề, xác suất từng lớp và cờ cảnh báo sự cố khẩn cấp.
    """
    try:
        result = predict_single(request.text)
        return FeedbackResponse(**result)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Lỗi trong quá trình suy luận mô hình: {str(exc)}"
        )


@app.post("/predict/batch", response_model=List[FeedbackResponse], tags=["Dự đoán Suy luận"])
def predict_feedback_batch(request: BatchFeedbackRequest):
    """Thực hiện suy luận hàng loạt cho danh sách các câu phản hồi."""
    try:
        results = [predict_single(text) for text in request.texts]
        return [FeedbackResponse(**res) for res in results]
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Lỗi trong quá trình suy luận hàng loạt: {str(exc)}"
        )


@app.get("/metrics", tags=["Đánh giá"])
def get_metrics():
    """Trả về toàn bộ thông số đánh giá học máy cho cả 2 tác vụ từ tập kiểm thử."""
    return _load_metrics_json()


@app.get("/metrics/topic", tags=["Nhiệm vụ 2: Chủ đề"])
def get_topic_metrics():
    """
    Trả về riêng chỉ số đánh giá của Nhiệm vụ 2 (Chủ đề):
    Bao gồm Accuracy, Macro-F1 và chi tiết Precision, Recall, F1 trên từng lớp (0, 1, 2, 3).
    """
    metrics = _load_metrics_json()
    topic_data = metrics.get("topic_metrics")
    if not topic_data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Không tìm thấy thông số 'topic_metrics' trong file metrics.json."
        )
    return topic_data


# =====================================================================
# API ENDPOINTS: PHÂN TÍCH ĐA KHÍA CẠNH (MULTI-ASPECT ABSA)
# =====================================================================
@app.post("/predict/multi-aspect", response_model=MultiAspectFeedbackResponse, tags=["Dự đoán Suy luận"])
def predict_multi_aspect(
    request: FeedbackRequest,
    db: Session = Depends(get_db),
):
    """
    Thực hiện phân tích Đa khía cạnh (Multi-aspect ABSA) cho câu phản hồi của sinh viên.
    Tự động phân tách các mệnh đề đối lập, dự đoán nhãn cho từng khía cạnh,
    sinh khuyến nghị hành động tức thì, lưu trữ vào Database và kích hoạt Action Ticket nếu khẩn cấp.
    """
    try:
        raw_text = request.text.strip()
        clauses = split_feedback_clauses(raw_text)
        is_multi = len(clauses) > 1

        aspect_results = []
        has_urgent = False
        sentiment_ids = []
        db_aspects_data = []

        for clause in clauses:
            res = predict_single(clause)
            c_urgent = res.get("is_urgent", False)
            if c_urgent:
                has_urgent = True

            c_sentiment_id = res.get("sentiment_id", 1)
            sentiment_ids.append(c_sentiment_id)

            rec_action = generate_recommendation_for_aspect(
                clause=clause,
                topic_id=res.get("topic_id", 3),
                sentiment_id=c_sentiment_id,
                is_urgent=c_urgent,
            )

            aspect_obj = AspectClauseResult(
                clause_text=clause,
                aspect_topic_id=res.get("topic_id", 3),
                aspect_topic_label=res.get("topic_label", "Khác"),
                sentiment_id=c_sentiment_id,
                sentiment_label=res.get("sentiment_label", "Trung lập"),
                confidence=round(res.get("sentiment_confidence", 0.0), 4),
                is_urgent=c_urgent,
                recommended_action=rec_action,
            )
            aspect_results.append(aspect_obj)

            db_aspects_data.append({
                "aspect_category": res.get("topic_label", "Khác"),
                "sub_clause": clause,
                "sentiment_id": c_sentiment_id,
                "sentiment_label": res.get("sentiment_label", "Trung lập"),
                "confidence": res.get("sentiment_confidence", 0.0),
            })

        # Đánh giá cảm xúc tổng hòa
        if 0 in sentiment_ids and 2 in sentiment_ids:
            overall_sentiment = "Hỗn hợp (Tích cực & Tiêu cực)"
        elif 0 in sentiment_ids:
            overall_sentiment = "Tiêu cực"
        elif 2 in sentiment_ids:
            overall_sentiment = "Tích cực"
        else:
            overall_sentiment = "Trung lập"

        # Dự đoán tổng thể toàn câu
        overall_res = predict_single(raw_text)

        # Lưu bản ghi vào Database (tự động gắn kết lớp học phần nếu có thông tin Khoa/Môn/GV)
        try:
            resolved_cs = resolve_or_create_class_section(
                db=db,
                faculty_id=request.faculty_id,
                course_id=request.course_id,
                lecturer_id=request.lecturer_id,
            )
            created_fb = create_feedback(
                db=db,
                raw_text=raw_text,
                cleaned_text=overall_res.get("processed_text", raw_text),
                sentiment_id=overall_res.get("sentiment_id", 1),
                sentiment_label=overall_res.get("sentiment_label", "Trung lập"),
                sentiment_confidence=overall_res.get("sentiment_confidence", 0.0),
                topic_id=overall_res.get("topic_id", 3),
                topic_label=overall_res.get("topic_label", "Khác"),
                topic_confidence=overall_res.get("topic_confidence", 0.0),
                is_urgent=has_urgent or overall_res.get("is_urgent", False),
                urgent_reason=overall_res.get("urgent_reason", ""),
                class_section_id=resolved_cs.id if resolved_cs else None,
                aspects=db_aspects_data,
            )

            # Tự động tạo Action Ticket nếu có khía cạnh khẩn cấp
            if has_urgent or overall_res.get("is_urgent", False):
                urgent_aspects = [a for a in aspect_results if a.is_urgent]
                desc_text = "; ".join(a.clause_text for a in urgent_aspects) if urgent_aspects else raw_text
                rec_text = "; ".join(a.recommended_action for a in urgent_aspects if a.recommended_action) or "Khắc phục sự cố kỹ thuật khẩn cấp."

                ticket_type = "FACILITY"
                assigned_dept = "Phòng Quản trị Thiết bị"
                if any(a.aspect_topic_id == 0 for a in urgent_aspects):
                    ticket_type = "PEDAGOGY"
                    assigned_dept = "Ban Chủ nhiệm Khoa"

                create_action_ticket(
                    db=db,
                    feedback_id=created_fb.id,
                    ticket_type=ticket_type,
                    priority="HIGH",
                    assigned_department=assigned_dept,
                    description=desc_text,
                    recommendation_action=rec_text,
                )

            db.commit()
        except Exception as db_err:
            db.rollback()
            print(f"[CẢNH BÁO] Không thể lưu phản hồi vào DB: {db_err}")

        return MultiAspectFeedbackResponse(
            original_text=raw_text,
            is_multi_aspect=is_multi,
            aspect_count=len(aspect_results),
            aspects=aspect_results,
            overall_sentiment_label=overall_sentiment,
            has_urgent_aspect=has_urgent,
        )

    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Lỗi phân tích đa khía cạnh: {str(exc)}",
        )


# =====================================================================
# API ENDPOINTS: QUẢN LÝ ĐƠN VỊ ĐÀO TẠO & PHÂN CẤP (ACADEMIC HIERARCHY)
# =====================================================================
@app.get("/api/faculties", response_model=List[FacultyResponse], tags=["Quản lý Đơn vị Đào tạo"])
def list_faculties(db: Session = Depends(get_db)):
    """Danh sách các Khoa / Viện đào tạo kèm thống kê phản hồi thực tế từ CSDL."""
    faculties = get_faculties(db)
    summary_map = {
        row["faculty_id"]: row
        for row in get_faculty_analytics_summary(db).get("faculties", [])
    }
    results = []
    for f in faculties:
        stat = summary_map.get(f.id, {})
        results.append(
            FacultyResponse(
                id=f.id,
                code=f.code,
                name=f.name,
                dean_name=f.dean_name,
                total_feedbacks=int(stat.get("total_feedbacks", 0)),
                satisfaction_rate=float(stat.get("satisfaction_rate", 100.0)),
            )
        )
    return results


@app.post("/api/faculties", response_model=FacultyResponse, status_code=status.HTTP_201_CREATED, tags=["Quản lý Đơn vị Đào tạo"])
def add_faculty(payload: FacultyCreateRequest, db: Session = Depends(get_db)):
    """Tạo mới một Khoa / Viện đào tạo."""
    if get_faculty_by_code(db, payload.code):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Khoa với mã '{payload.code}' đã tồn tại.",
        )
    try:
        f = create_faculty(db, code=payload.code, name=payload.name, dean_name=payload.dean_name)
        db.commit()
        db.refresh(f)
        return FacultyResponse(
            id=f.id,
            code=f.code,
            name=f.name,
            dean_name=f.dean_name,
            total_feedbacks=0,
            satisfaction_rate=100.0,
        )
    except Exception as exc:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


@app.get("/api/departments", response_model=List[DepartmentResponse], tags=["Quản lý Đơn vị Đào tạo"])
def list_departments(faculty_id: Optional[int] = None, db: Session = Depends(get_db)):
    """Danh sách các Bộ môn chuyên ngành, hỗ trợ lọc theo Khoa."""
    depts = get_departments(db, faculty_id=faculty_id)
    return [
        DepartmentResponse(
            id=d.id,
            faculty_id=d.faculty_id,
            code=d.code,
            name=d.name,
        )
        for d in depts
    ]


@app.post("/api/departments", response_model=DepartmentResponse, status_code=status.HTTP_201_CREATED, tags=["Quản lý Đơn vị Đào tạo"])
def add_department(payload: DepartmentCreateRequest, db: Session = Depends(get_db)):
    """Tạo mới một Bộ môn chuyên ngành."""
    try:
        d = create_department(db, faculty_id=payload.faculty_id, code=payload.code, name=payload.name)
        db.commit()
        db.refresh(d)
        return DepartmentResponse(id=d.id, faculty_id=d.faculty_id, code=d.code, name=d.name)
    except Exception as exc:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


@app.get("/api/courses", response_model=List[CourseResponse], tags=["Quản lý Đơn vị Đào tạo"])
def list_courses(department_id: Optional[int] = None, db: Session = Depends(get_db)):
    """Danh sách các Môn học / Học phần đào tạo."""
    courses = get_courses(db, department_id=department_id)
    return [
        CourseResponse(
            id=c.id,
            department_id=c.department_id,
            course_code=c.course_code,
            course_name=c.course_name,
            credits=c.credits,
        )
        for c in courses
    ]


@app.post("/api/courses", response_model=CourseResponse, status_code=status.HTTP_201_CREATED, tags=["Quản lý Đơn vị Đào tạo"])
def add_course(payload: CourseCreateRequest, db: Session = Depends(get_db)):
    """Tạo mới một Học phần."""
    try:
        c = create_course(
            db,
            department_id=payload.department_id,
            course_code=payload.course_code,
            course_name=payload.course_name,
            credits=payload.credits,
        )
        db.commit()
        db.refresh(c)
        return CourseResponse(
            id=c.id,
            department_id=c.department_id,
            course_code=c.course_code,
            course_name=c.course_name,
            credits=c.credits,
        )
    except Exception as exc:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


@app.get("/api/lecturers", response_model=List[LecturerResponse], tags=["Quản lý Đơn vị Đào tạo"])
def list_lecturers(department_id: Optional[int] = None, db: Session = Depends(get_db)):
    """Danh sách Giảng viên, hỗ trợ lọc theo Bộ môn."""
    lecturers = get_lecturers(db, department_id=department_id)
    return [
        LecturerResponse(
            id=l.id,
            department_id=l.department_id,
            staff_code=l.staff_code,
            full_name=l.full_name,
            email=l.email,
            title=l.title,
        )
        for l in lecturers
    ]


@app.post("/api/lecturers", response_model=LecturerResponse, status_code=status.HTTP_201_CREATED, tags=["Quản lý Đơn vị Đào tạo"])
def add_lecturer(payload: LecturerCreateRequest, db: Session = Depends(get_db)):
    """Tạo mới một Giảng viên."""
    try:
        l = create_lecturer(
            db,
            department_id=payload.department_id,
            staff_code=payload.staff_code,
            full_name=payload.full_name,
            email=payload.email,
            title=payload.title,
        )
        db.commit()
        db.refresh(l)
        return LecturerResponse(
            id=l.id,
            department_id=l.department_id,
            staff_code=l.staff_code,
            full_name=l.full_name,
            email=l.email,
            title=l.title,
        )
    except Exception as exc:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


@app.get("/api/lecturers/{lecturer_id}", response_model=LecturerProfileResponse, tags=["Quản lý Đơn vị Đào tạo"])
def get_lecturer_profile(
    lecturer_id: int,
    db: Session = Depends(get_db),
):
    """
    Lấy thông tin chi tiết hồ sơ Giảng viên, tỷ lệ phản hồi tích cực
    và danh sách các khuyến nghị sư phạm tự động.
    """
    lecturer = get_lecturer_by_id(db, lecturer_id)
    if not lecturer:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Không tìm thấy giảng viên có ID {lecturer_id}.",
        )

    dept_name = lecturer.department.name if lecturer.department else "Không xác định"

    class_section_ids = [cs.id for cs in lecturer.class_sections] if lecturer.class_sections else []

    total_fb = 0
    pos_cnt = 0
    recommendations = []

    if class_section_ids:
        for cs_id in class_section_ids:
            fb_list = get_feedbacks(db, class_section_id=cs_id, limit=200)
            total_fb += len(fb_list)
            for fb in fb_list:
                if fb.sentiment_id == 2:
                    pos_cnt += 1
                elif fb.sentiment_id == 0:
                    rec = generate_recommendation_for_aspect(fb.raw_text, fb.topic_id, fb.sentiment_id, fb.is_urgent)
                    if rec and rec not in recommendations:
                        recommendations.append(rec)

    pos_rate = round(pos_cnt / total_fb * 100, 2) if total_fb > 0 else 100.0

    if not recommendations:
        recommendations.append("Duy trì phương pháp giảng dạy hiện tại, tiếp tục phát huy sự nhiệt tình và tương tác tốt với sinh viên.")

    return LecturerProfileResponse(
        id=lecturer.id,
        staff_code=lecturer.staff_code,
        full_name=lecturer.full_name,
        department_name=dept_name,
        positive_rate=pos_rate,
        total_feedbacks=total_fb,
        pedagogy_recommendations=recommendations,
    )


# =====================================================================
# API ENDPOINTS: TRA CỨU ĐIỂM NÓNG & THỐNG KÊ (HOTSPOTS & ANALYTICS)
# =====================================================================
@app.get("/api/hotspots", response_model=HotspotsResponse, tags=["Quản trị Điểm nóng & Sự cố"])
def get_hotspots(
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    """
    Tra cứu danh sách các điểm nóng bức xúc và sự cố khẩn cấp.
    Bao gồm các phản ánh tiêu cực về Cơ sở vật chất và Giảng viên, kèm thông tin vị trí và thiết bị.
    """
    urgent_feedbacks = get_feedbacks(db, is_urgent=True, limit=limit, offset=offset)

    total_urgent = count_feedbacks(db, is_urgent=True)
    facility_cnt = count_feedbacks(db, is_urgent=True, topic_id=2)
    lecturer_cnt = count_feedbacks(db, is_urgent=True, topic_id=0)

    items = []
    for fb in urgent_feedbacks:
        entities = extract_hotspot_entities(fb.raw_text)
        items.append(
            HotspotItem(
                id=fb.id,
                raw_text=fb.raw_text,
                topic_label=fb.topic_label,
                sentiment_label=fb.sentiment_label,
                urgent_reason=fb.urgent_reason,
                location=entities["location"],
                device=entities["device"],
                created_at=fb.created_at,
            )
        )

    return HotspotsResponse(
        total_urgent=total_urgent,
        facility_issues_count=facility_cnt,
        lecturer_issues_count=lecturer_cnt,
        hotspots=items,
    )


@app.get("/api/analytics/overview", response_model=AnalyticsOverviewResponse, tags=["Thống kê & Báo cáo"])
def get_analytics_overview(db: Session = Depends(get_db)):
    """Lấy tổng quan các chỉ số KPI thống kê phản hồi toàn trường phục vụ Executive Dashboard."""
    stats = get_feedback_statistics(db)
    return AnalyticsOverviewResponse(
        total_feedbacks=stats["total_feedbacks"],
        positive_count=stats["positive_count"],
        negative_count=stats["negative_count"],
        neutral_count=stats["neutral_count"],
        urgent_count=stats["urgent_count"],
        satisfaction_rate=stats["satisfaction_rate"],
        sentiment_distribution=stats["sentiment_distribution"],
        topic_distribution=stats["topic_distribution"],
    )


# =====================================================================
# API ENDPOINTS: QUẢN TRỊ PHIẾU SỰ CỐ & NHẬT KÝ (ACTION TICKETS)
# =====================================================================
@app.get("/api/tickets", response_model=List[ActionTicketResponse], tags=["Quản trị Phiếu Sự cố (Tickets)"])
def list_tickets(
    status: Optional[str] = Query(None, description="Lọc theo trạng thái: NEW, IN_PROGRESS, RESOLVED, CLOSED"),
    ticket_type: Optional[str] = Query(None, description="Lọc theo loại: FACILITY, PEDAGOGY, CURRICULUM"),
    priority: Optional[str] = Query(None, description="Lọc theo ưu tiên: LOW, MEDIUM, HIGH, URGENT"),
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    """Lấy danh sách phiếu sự cố có hỗ trợ bộ lọc trạng thái và độ ưu tiên."""
    tickets = get_action_tickets(
        db, status=status, ticket_type=ticket_type, priority=priority, limit=limit, offset=offset
    )
    return [
        ActionTicketResponse(
            id=t.id,
            feedback_id=t.feedback_id,
            ticket_type=t.ticket_type,
            priority=t.priority,
            status=t.status,
            assigned_department=t.assigned_department,
            description=t.description,
            recommendation_action=t.recommendation_action,
            official_response=t.official_response,
            student_csat=t.student_csat,
            created_at=t.created_at,
            resolved_at=t.resolved_at,
        )
        for t in tickets
    ]


@app.post("/api/tickets", response_model=ActionTicketResponse, status_code=status.HTTP_201_CREATED, tags=["Quản trị Phiếu Sự cố (Tickets)"])
def create_ticket(
    payload: ActionTicketCreate,
    db: Session = Depends(get_db),
):
    """Tạo mới một phiếu sự cố thủ công hoặc từ hệ thống quản trị."""
    try:
        ticket = create_action_ticket(
            db=db,
            description=payload.description,
            recommendation_action=payload.recommendation_action,
            feedback_id=payload.feedback_id,
            ticket_type=payload.ticket_type,
            priority=payload.priority,
            assigned_department=payload.assigned_department,
        )
        db.commit()
        db.refresh(ticket)
        return ActionTicketResponse(
            id=ticket.id,
            feedback_id=ticket.feedback_id,
            ticket_type=ticket.ticket_type,
            priority=ticket.priority,
            status=ticket.status,
            assigned_department=ticket.assigned_department,
            description=ticket.description,
            recommendation_action=ticket.recommendation_action,
            official_response=ticket.official_response,
            student_csat=ticket.student_csat,
            created_at=ticket.created_at,
            resolved_at=ticket.resolved_at,
        )
    except Exception as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Không thể tạo phiếu sự cố: {str(exc)}",
        )


@app.patch("/api/tickets/{ticket_id}", response_model=ActionTicketResponse, tags=["Quản trị Phiếu Sự cố (Tickets)"])
def update_ticket(
    ticket_id: int,
    payload: UpdateTicketStatusRequest,
    db: Session = Depends(get_db),
):
    """Cập nhật trạng thái phiếu sự cố (NEW -> IN_PROGRESS -> RESOLVED -> CLOSED) và ghi nhật ký."""
    valid_statuses = ["NEW", "IN_PROGRESS", "RESOLVED", "CLOSED"]
    if payload.status not in valid_statuses:
        raise HTTPException(
            status_code=422,
            detail=f"Trạng thái không hợp lệ. Chỉ chấp nhận một trong các trạng thái: {', '.join(valid_statuses)}.",
        )

    try:
        ticket = update_ticket_status(
            db=db,
            ticket_id=ticket_id,
            new_status=payload.status,
            note=payload.note,
        )
        if not ticket:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Không tìm thấy phiếu sự cố với ID {ticket_id}.",
            )
        db.commit()
        db.refresh(ticket)
        return ActionTicketResponse(
            id=ticket.id,
            feedback_id=ticket.feedback_id,
            ticket_type=ticket.ticket_type,
            priority=ticket.priority,
            status=ticket.status,
            assigned_department=ticket.assigned_department,
            description=ticket.description,
            recommendation_action=ticket.recommendation_action,
            official_response=ticket.official_response,
            student_csat=ticket.student_csat,
            created_at=ticket.created_at,
            resolved_at=ticket.resolved_at,
        )
    except HTTPException:
        raise
    except Exception as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Lỗi khi cập nhật phiếu sự cố: {str(exc)}",
        )


@app.get("/api/tickets/{ticket_id}/logs", response_model=List[TicketLogResponse], tags=["Quản trị Phiếu Sự cố (Tickets)"])
def get_ticket_logs(
    ticket_id: int,
    db: Session = Depends(get_db),
):
    """Lấy toàn bộ lịch sử biến động trạng thái của một phiếu sự cố."""
    stmt_t = select(ActionTicket).where(ActionTicket.id == ticket_id)
    if not db.scalars(stmt_t).first():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Không tìm thấy phiếu sự cố với ID {ticket_id}.",
        )

    stmt = select(TicketLog).where(TicketLog.ticket_id == ticket_id).order_by(TicketLog.changed_at)
    logs = list(db.scalars(stmt).all())
    return [
        TicketLogResponse(
            id=l.id,
            ticket_id=l.ticket_id,
            previous_status=l.previous_status,
            new_status=l.new_status,
            note=l.note,
            changed_at=l.changed_at,
        )
        for l in logs
    ]


# =====================================================================
# 10. PHÂN HỆ XỬ LÝ LÔ PHI ĐỒNG BỘ (BACKGROUND BATCH PROCESSING)
# =====================================================================
@app.post(
    "/api/batch/submit",
    response_model=BatchJobSubmitResponse,
    status_code=status.HTTP_202_ACCEPTED,
    tags=["Xử lý Lô Phi Đồng Bộ (Background Batch)"]
)
def submit_batch_job(
    request: BatchFeedbackRequest,
    save_to_db: bool = Query(False, description="Tự động lưu các kết quả phân tích vào cơ sở dữ liệu")
):
    """
    Tiếp nhận danh sách các câu phản hồi để xử lý nền phi đồng bộ.
    Trả về ngay mã `job_id` và trạng thái `queued` để client theo dõi tiến độ (polling).
    """
    if not request.texts:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Danh sách phản hồi không được để trống."
        )
    job_id = batch_processor.submit_job_texts(request.texts, save_to_db=save_to_db)
    job_info = batch_processor.get_job_status(job_id)
    return BatchJobSubmitResponse(
        job_id=job_id,
        status=job_info["status"],
        total_items=job_info["total_items"],
        created_at=job_info["created_at"],
    )


@app.post(
    "/api/batch/upload",
    response_model=BatchJobSubmitResponse,
    status_code=status.HTTP_202_ACCEPTED,
    tags=["Xử lý Lô Phi Đồng Bộ (Background Batch)"]
)
async def upload_batch_file(
    file: UploadFile = File(..., description="Tệp tin CSV (.csv) hoặc Excel (.xlsx, .xls)"),
    text_column: Optional[str] = Query(None, description="Tên cột chứa nội dung phản hồi (nếu bỏ trống hệ thống sẽ tự động dò tìm)"),
    save_to_db: bool = Query(False, description="Tự động lưu các kết quả phân tích vào cơ sở dữ liệu")
):
    """
    Tiếp nhận tệp dữ liệu khảo sát (.csv, .xlsx) để đưa vào hàng đợi xử lý nền.
    Hệ thống tự động nhận diện cột văn bản, không khóa luồng API chính.
    """
    filename = file.filename or "unknown.csv"
    if not filename.lower().endswith((".csv", ".xlsx", ".xls")):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Định dạng tệp không được hỗ trợ. Vui lòng tải lên tệp .csv hoặc .xlsx!",
        )

    file_bytes = await file.read()
    if not file_bytes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Tệp tin tải lên có kích thước 0 byte.",
        )

    job_id = batch_processor.submit_job_file(
        file_bytes=file_bytes,
        filename=filename,
        text_column=text_column,
        save_to_db=save_to_db,
    )

    job_info = batch_processor.get_job_status(job_id)
    if job_info and job_info.get("status") == "failed":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=job_info.get("error_message", "Lỗi nạp tệp dữ liệu."),
        )

    return BatchJobSubmitResponse(
        job_id=job_id,
        status=job_info["status"],
        total_items=job_info["total_items"],
        created_at=job_info["created_at"],
    )


@app.get(
    "/api/batch/status/{job_id}",
    response_model=BatchJobStatusResponse,
    tags=["Xử lý Lô Phi Đồng Bộ (Background Batch)"]
)
def get_batch_job_status(job_id: str):
    """
    Truy vấn tiến độ xử lý lô thời gian thực (Polling endpoint).
    Trả về phần trăm hoàn thành, số lượng đã xử lý và phân phối cảm xúc hiện thời.
    """
    job_info = batch_processor.get_job_status(job_id)
    if not job_info:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Không tìm thấy tác vụ xử lý lô với job_id: {job_id}.",
        )
    return BatchJobStatusResponse(**job_info)


@app.get(
    "/api/batch/result/{job_id}",
    response_model=BatchJobResultResponse,
    tags=["Xử lý Lô Phi Đồng Bộ (Background Batch)"]
)
def get_batch_job_result(job_id: str):
    """
    Truy xuất toàn bộ danh sách kết quả phân tích sau khi job hoàn thành.
    Bao gồm nhãn Cảm xúc, Chủ đề, độ tin cậy và cờ khẩn cấp cho từng dòng dữ liệu.
    """
    job_result = batch_processor.get_job_results(job_id)
    if not job_result:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Không tìm thấy tác vụ xử lý lô với job_id: {job_id}.",
        )
    return BatchJobResultResponse(**job_result)


@app.get(
    "/api/batch/jobs",
    response_model=List[BatchJobStatusResponse],
    tags=["Xử lý Lô Phi Đồng Bộ (Background Batch)"]
)
def list_batch_jobs(limit: int = Query(20, ge=1, le=100)):
    """Lấy danh sách các tác vụ xử lý lô gần đây nhất."""
    jobs = batch_processor.list_jobs(limit=limit)
    return [BatchJobStatusResponse(**j) for j in jobs]


# =====================================================================
# 11. NGHIỆP VỤ THỰC TIỄN V3.0 (EXPLAINABLE AI, CLOSED-LOOP TRACKING, SLA & QA TRIAGE)
# =====================================================================
class FeedbackVerifyRequest(BaseModel):
    """Yêu cầu xác thực / hiệu chỉnh nhãn phản hồi bởi chuyên viên ĐBCL."""
    sentiment_id: int = Field(..., ge=0, le=2, description="0: Tiêu cực, 1: Trung lập, 2: Tích cực")
    topic_id: int = Field(..., ge=0, le=3, description="0: Giảng viên, 1: Chương trình, 2: Cơ sở vật chất, 3: Khác")


@app.post("/predict/explain", tags=["Giải thích Mô hình & Kiểm định AI (v3.0)"])
def predict_and_explain_feedback(request: FeedbackRequest):
    """
    Thực hiện suy luận kèm giải thích trọng số từ khóa TF-IDF x SVM (Explainable AI)
    và chấm điểm chất lượng / phân luồng hậu kiểm (Human-in-the-loop Triage).
    """
    try:
        return explain_prediction(request.text, top_k=5)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Lỗi khi giải thích dự đoán: {str(exc)}",
        )


@app.get("/api/feedbacks/track/{feedback_id}", tags=["Tra cứu Khép kín Sinh viên (v3.0)"])
def track_feedback_lifecycle(feedback_id: int, db: Session = Depends(get_db)):
    """
    Cho phép sinh viên hoặc cán bộ tra cứu minh bạch tiến độ xử lý của một mã phản hồi (#FB-XXXX),
    bao gồm kết quả phân rã đa khía cạnh, mã phiếu kỹ thuật #TICK-XXXX, SLA và nhật ký khắc phục.
    """
    detail = get_feedback_tracking_detail(db, feedback_id=feedback_id)
    if not detail:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Không tìm thấy mã phản hồi #{feedback_id}.",
        )
    return detail


@app.get("/api/tickets/sla-summary", tags=["Giám sát SLA & Service Desk (v3.0)"])
def get_tickets_sla_summary(db: Session = Depends(get_db)):
    """Tổng hợp tình trạng tuân thủ SLA (Đúng hạn, Sắp trễ hạn, Quá hạn SLA) toàn hệ thống."""
    return get_sla_monitoring_summary(db)


@app.get("/api/analytics/faculty-summary", tags=["Thống kê & Báo cáo"])
def get_faculty_and_course_analytics(db: Session = Depends(get_db)):
    """Thống kê thực tế theo từng Khoa/Viện và Học phần (Tỷ lệ hài lòng, Edu-NPS, Số sự cố khẩn cấp)."""
    return get_faculty_analytics_summary(db)


@app.get("/api/feedbacks/review-queue", tags=["Giải thích Mô hình & Kiểm định AI (v3.0)"])
def get_qa_review_queue(
    threshold: float = Query(0.65, ge=0.1, le=0.99, description="Ngưỡng độ tin cậy tối thiểu"),
    limit: int = Query(30, ge=1, le=200),
    db: Session = Depends(get_db),
):
    """Lấy danh sách các phản hồi có độ tin cậy dự đoán thấp cần chuyên viên ĐBCL hậu kiểm."""
    items = get_low_confidence_feedbacks(db, threshold=threshold, limit=limit)
    return {
        "threshold": threshold,
        "count": len(items),
        "items": [
            {
                "id": fb.id,
                "raw_text": fb.raw_text,
                "sentiment_id": fb.sentiment_id,
                "sentiment_label": fb.sentiment_label,
                "sentiment_confidence": fb.sentiment_confidence,
                "topic_id": fb.topic_id,
                "topic_label": fb.topic_label,
                "topic_confidence": fb.topic_confidence,
                "is_urgent": fb.is_urgent,
                "created_at": fb.created_at.isoformat() if fb.created_at else None,
            }
            for fb in items
        ],
    }


@app.patch("/api/feedbacks/{feedback_id}/verify", tags=["Giải thích Mô hình & Kiểm định AI (v3.0)"])
def verify_feedback_labels(
    feedback_id: int,
    payload: FeedbackVerifyRequest,
    db: Session = Depends(get_db),
):
    """Chuyên viên ĐBCL xác thực hoặc hiệu chỉnh lại nhãn Cảm xúc & Chủ đề (Human-in-the-Loop Active Learning)."""
    sent_label = SENTIMENT_MAP.get(payload.sentiment_id, "Trung lập")
    topic_label = TOPIC_MAP.get(payload.topic_id, "Khác")
    fb = verify_and_override_feedback(
        db=db,
        feedback_id=feedback_id,
        sentiment_id=payload.sentiment_id,
        sentiment_label=sent_label,
        topic_id=payload.topic_id,
        topic_label=topic_label,
    )
    if not fb:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Không tìm thấy phản hồi ID {feedback_id}.",
        )
    db.commit()
    db.refresh(fb)
    return {
        "id": fb.id,
        "sentiment_id": fb.sentiment_id,
        "sentiment_label": fb.sentiment_label,
        "sentiment_confidence": fb.sentiment_confidence,
        "topic_id": fb.topic_id,
        "topic_label": fb.topic_label,
        "topic_confidence": fb.topic_confidence,
        "is_urgent": fb.is_urgent,
        "verified": True,
    }


# =====================================================================
# 12. HỢP ĐỒNG API CHO WEB APP REACT APPLE LIQUID GLASS V4.0
# =====================================================================
class AdminLoginRequest(BaseModel):
    username: str = Field(..., min_length=1)
    password: str = Field(..., min_length=1)


class FeedbackSubmitV4Request(BaseModel):
    text: str = Field(..., min_length=1, max_length=5000)
    faculty_id: Optional[int] = None
    course_id: Optional[int] = None
    lecturer_id: Optional[int] = None
    semester_code: str = Field("HK1-2026-2027")
    campaign_code: Optional[str] = None
    auto_ticket: bool = True


class CampaignCreateRequest(BaseModel):
    campaign_code: str = Field(..., min_length=3, max_length=50)
    title: str = Field(..., min_length=3, max_length=220)
    class_section_id: Optional[int] = None
    faculty_id: Optional[int] = None
    course_id: Optional[int] = None
    lecturer_id: Optional[int] = None
    room_code: Optional[str] = None
    target_respondents: int = Field(45, ge=1, le=2000)


class TicketOfficialResponseRequest(BaseModel):
    official_response: str = Field(..., min_length=3, max_length=2000)
    new_status: Optional[str] = Field(None, description="NEW, IN_PROGRESS, RESOLVED, CLOSED")


class TicketCsatRequest(BaseModel):
    rating: str = Field(..., description="helpful | not_helpful")
    comment: Optional[str] = Field(None, max_length=1000)


@app.get("/ready", tags=["Hệ thống"])
def readiness_probe(db: Session = Depends(get_db)):
    """Readiness probe phục vụ Segmented Switch [Mẫu | Backend] trên thanh điều hướng Apple Liquid Glass."""
    try:
        s_model, t_model = load_models()
        ready = s_model is not None and t_model is not None
        total_fb = count_feedbacks(db)
        sla = get_sla_monitoring_summary(db)
        return {
            "ok": ready,
            "index_version": "uit-vsfc-dual-svc-v4.0",
            "total_feedbacks": total_fb,
            "open_tickets": sla.get("open_tickets", 0),
            "sla_compliance_rate": sla.get("sla_compliance_rate", 100.0),
        }
    except Exception as exc:
        return {"ok": False, "reason": str(exc), "index_version": "offline"}


@app.post("/api/admin/login", tags=["Quản trị viên (v4.0)"])
def admin_login(payload: AdminLoginRequest):
    """Xác thực tài khoản Quản trị viên ĐBCL & Service Desk."""
    valid_pairs = {("admin", "edu2026"), ("admin", "vku2026"), ("admin", "admin123")}
    if (payload.username.strip(), payload.password.strip()) not in valid_pairs:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Tên đăng nhập hoặc mật khẩu quản trị không chính xác.",
        )
    return {
        "access_token": "edufeedback-admin-jwt-v4-verified",
        "token_type": "bearer",
        "username": payload.username.strip(),
        "role": "administrator",
    }


@app.post("/api/feedbacks/submit", status_code=status.HTTP_201_CREATED, tags=["Cổng Sinh viên & Cộng đồng (v4.0)"])
def submit_student_feedback_v4(payload: FeedbackSubmitV4Request, db: Session = Depends(get_db)):
    """
    Luồng gửi phản hồi sinh viên hợp nhất v4.0:
    - Chạy suy luận NLP + Giải thích từ khóa XAI + Điểm chất lượng Triage
    - Tách mệnh đề Đa khía cạnh (Multi-aspect ABSA)
    - Tự động gắn kết Lớp học phần (`ClassSection`) hoặc mã Chiến dịch QR (`campaign_code`)
    - Lưu bền vững vào CSDL và tự động phát hành phiếu SLA `#TICK-XXXX` nếu khẩn cấp
    """
    raw_text = payload.text.strip()
    explained = explain_prediction(raw_text, top_k=5)
    clauses = split_feedback_clauses(raw_text)
    is_multi = len(clauses) > 1

    aspects_out = []
    db_aspects = []
    has_urgent = bool(explained.get("is_urgent", False))

    for clause in clauses:
        c_pred = predict_single(clause)
        if c_pred.get("is_urgent"):
            has_urgent = True
        rec_str = generate_recommendation_for_aspect(
            clause, c_pred["topic_id"], c_pred["sentiment_id"], c_pred["is_urgent"]
        )
        aspects_out.append({
            "clause_text": clause,
            "topic_id": c_pred["topic_id"],
            "topic_label": c_pred["topic_label"],
            "sentiment_id": c_pred["sentiment_id"],
            "sentiment_label": c_pred["sentiment_label"],
            "confidence": c_pred["sentiment_confidence"],
            "is_urgent": c_pred["is_urgent"],
            "recommended_action": rec_str,
        })
        db_aspects.append({
            "aspect_category": c_pred["topic_label"],
            "sub_clause": clause,
            "sentiment_id": c_pred["sentiment_id"],
            "sentiment_label": c_pred["sentiment_label"],
            "confidence": c_pred["sentiment_confidence"],
        })

    from src.recommendation import recommend_action
    rec_main = recommend_action(
        text=raw_text,
        sentiment_id=explained["sentiment_id"],
        topic_id=explained["topic_id"],
        is_urgent=has_urgent,
    )

    try:
        cs_id = None
        if payload.campaign_code:
            camp_info = get_campaign_by_code(db, payload.campaign_code)
            if camp_info and camp_info.get("class_section_id"):
                cs_id = camp_info["class_section_id"]
        if not cs_id:
            cs_obj = resolve_or_create_class_section(
                db=db,
                faculty_id=payload.faculty_id,
                course_id=payload.course_id,
                lecturer_id=payload.lecturer_id,
                semester_code=payload.semester_code,
            )
            cs_id = cs_obj.id if cs_obj else None

        fb = create_feedback(
            db=db,
            raw_text=raw_text,
            cleaned_text=explained["processed_text"],
            sentiment_id=explained["sentiment_id"],
            sentiment_label=explained["sentiment_label"],
            sentiment_confidence=explained["sentiment_confidence"],
            topic_id=explained["topic_id"],
            topic_label=explained["topic_label"],
            topic_confidence=explained["topic_confidence"],
            is_urgent=has_urgent,
            urgent_reason=explained.get("urgent_reason", ""),
            class_section_id=cs_id,
            aspects=db_aspects if is_multi else None,
            campaign_code=payload.campaign_code,
        )

        ticket_payload = None
        if payload.auto_ticket and (has_urgent or explained["sentiment_id"] == 0):
            neg_clauses = [a for a in aspects_out if a["is_urgent"] or a["sentiment_id"] == 0]
            target_text = neg_clauses[0]["clause_text"] if neg_clauses else raw_text
            target_tid = neg_clauses[0]["topic_id"] if neg_clauses else explained["topic_id"]
            t_rec = recommend_action(target_text, sentiment_id=0, topic_id=target_tid, is_urgent=True)
            if t_rec.auto_ticket_recommended or has_urgent:
                tk = create_action_ticket(
                    db=db,
                    feedback_id=fb.id,
                    ticket_type=t_rec.ticket_type,
                    priority=t_rec.priority,
                    assigned_department=t_rec.target_department,
                    description=raw_text,
                    recommendation_action=t_rec.action_plan,
                )
                ticket_payload = {
                    "id": tk.id,
                    "ticket_code": f"#TICK-{tk.id:04d}",
                    "priority": tk.priority,
                    "status": tk.status,
                    "assigned_department": tk.assigned_department,
                    "sla_hours": t_rec.sla_hours,
                    "recommendation_action": tk.recommendation_action,
                }

        db.commit()
        return {
            "feedback_id": fb.id,
            "tracking_code": f"#FB-{fb.id:04d}",
            "explained": explained,
            "is_multi_aspect": is_multi,
            "aspects": aspects_out,
            "recommendation": rec_main.to_dict(),
            "ticket": ticket_payload,
        }
    except Exception as exc:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Lỗi lưu phản hồi: {str(exc)}")


@app.get("/api/feedbacks/public-feed", tags=["Cổng Sinh viên & Cộng đồng (v4.0)"])
def list_public_campus_feed(
    limit: int = Query(25, ge=1, le=100),
    db: Session = Depends(get_db),
):
    """Bảng tin công khai các phản ánh & tiến độ khắc phục trên toàn trường để sinh viên tra cứu và '+1 Đồng tình'."""
    return {"items": get_public_campus_feed(db, limit=limit)}


@app.post("/api/feedbacks/{feedback_id}/upvote", tags=["Cổng Sinh viên & Cộng đồng (v4.0)"])
def upvote_campus_feedback(feedback_id: int, db: Session = Depends(get_db)):
    """Tăng lượt đồng tình (+1) cho phản ánh trùng lặp; tự động nâng SLA lên URGENT khi >= 5 lượt đồng tình."""
    res = upvote_feedback(db, feedback_id=feedback_id)
    if not res:
        raise HTTPException(status_code=404, detail=f"Không tìm thấy phản hồi #{feedback_id}.")
    db.commit()
    return res


@app.get("/api/campaigns", tags=["Chiến dịch Khảo sát QR (v4.0)"])
def list_campaigns_endpoint(active_only: bool = Query(False), db: Session = Depends(get_db)):
    """Lấy danh sách các chiến dịch khảo sát lớp học phần kèm tiến độ thu thập."""
    seed_default_campaigns(db)
    db.commit()
    return {"items": get_survey_campaigns(db, active_only=active_only)}


@app.get("/api/campaigns/{campaign_code}", tags=["Chiến dịch Khảo sát QR (v4.0)"])
def get_campaign_detail_endpoint(campaign_code: str, db: Session = Depends(get_db)):
    """Tra cứu chiến dịch khảo sát theo mã QR code."""
    item = get_campaign_by_code(db, campaign_code)
    if not item:
        raise HTTPException(status_code=404, detail=f"Không tìm thấy chiến dịch '{campaign_code}'.")
    return item


@app.post("/api/campaigns", status_code=status.HTTP_201_CREATED, tags=["Chiến dịch Khảo sát QR (v4.0)"])
def create_campaign_endpoint(payload: CampaignCreateRequest, db: Session = Depends(get_db)):
    """Khởi tạo mới chiến dịch khảo sát QR cho lớp học phần."""
    if get_campaign_by_code(db, payload.campaign_code):
        raise HTTPException(status_code=400, detail=f"Mã chiến dịch '{payload.campaign_code}' đã tồn tại.")
    try:
        cs_id = payload.class_section_id
        if not cs_id and any([payload.faculty_id, payload.course_id, payload.lecturer_id]):
            cs_obj = resolve_or_create_class_section(
                db=db,
                faculty_id=payload.faculty_id,
                course_id=payload.course_id,
                lecturer_id=payload.lecturer_id,
            )
            cs_id = cs_obj.id if cs_obj else None

        camp = create_survey_campaign(
            db=db,
            title=payload.title,
            campaign_code=payload.campaign_code,
            class_section_id=cs_id,
            room_code=payload.room_code,
            target_respondents=payload.target_respondents,
        )
        db.commit()
        return get_campaign_by_code(db, camp.campaign_code)
    except Exception as exc:
        db.rollback()
        raise HTTPException(status_code=400, detail=str(exc))


@app.post("/api/tickets/{ticket_id}/respond", tags=["Quản trị Phiếu Sự cố (Tickets)"])
def post_official_ticket_response(
    ticket_id: int,
    payload: TicketOfficialResponseRequest,
    db: Session = Depends(get_db),
):
    """Đơn vị quản trị đăng phản hồi chính thức và cập nhật trạng thái khắc phục sự cố."""
    ticket = respond_to_ticket(
        db=db,
        ticket_id=ticket_id,
        official_response=payload.official_response,
        new_status=payload.new_status,
    )
    if not ticket:
        raise HTTPException(status_code=404, detail=f"Không tìm thấy phiếu #{ticket_id}.")
    db.commit()
    return {
        "id": ticket.id,
        "status": ticket.status,
        "official_response": ticket.official_response,
        "resolved_at": ticket.resolved_at.isoformat() if ticket.resolved_at else None,
    }


@app.post("/api/tickets/{ticket_id}/csat", tags=["Cổng Sinh viên & Cộng đồng (v4.0)"])
def post_student_ticket_csat(
    ticket_id: int,
    payload: TicketCsatRequest,
    db: Session = Depends(get_db),
):
    """Sinh viên đánh giá mức độ hài lòng (helpful / not_helpful) sau khi nhận phản hồi khắc phục."""
    if payload.rating not in ("helpful", "not_helpful"):
        raise HTTPException(status_code=422, detail="rating phải là 'helpful' hoặc 'not_helpful'.")
    ticket = submit_ticket_csat(db=db, ticket_id=ticket_id, rating=payload.rating, comment=payload.comment)
    if not ticket:
        raise HTTPException(status_code=404, detail=f"Không tìm thấy phiếu #{ticket_id}.")
    db.commit()
    return {"id": ticket.id, "student_csat": ticket.student_csat}


@app.get("/api/export/{fmt}", tags=["Thống kê & Báo cáo"])
def download_executive_report(fmt: str, db: Session = Depends(get_db)):
    """Xuất trực tiếp gói báo cáo quản trị từ CSDL sang Excel 4-Sheet (.xlsx), PDF A4 (.pdf) hoặc CSV UTF-8-BOM (.csv)."""
    import pandas as pd
    from src.ui.export_service import (
        generate_multi_sheet_excel,
        generate_executive_pdf_report,
        generate_utf8_sig_csv,
    )

    fmt_clean = fmt.lower().strip()
    if fmt_clean not in ("xlsx", "pdf", "csv"):
        raise HTTPException(status_code=400, detail="Định dạng xuất chỉ hỗ trợ: xlsx, pdf, csv.")

    from sqlalchemy.orm import selectinload

    stmt = (
        select(Feedback)
        .options(
            selectinload(Feedback.action_ticket),
            selectinload(Feedback.class_section).selectinload(ClassSection.course).selectinload(Course.department).selectinload(Department.faculty),
            selectinload(Feedback.class_section).selectinload(ClassSection.lecturer),
        )
        .order_by(desc(Feedback.created_at), desc(Feedback.id))
        .limit(2000)
    )
    fbs = list(db.scalars(stmt).all())
    stats = get_feedback_statistics(db)
    rows = []
    for f in fbs:
        cs = f.class_section
        course_obj = cs.course if cs else None
        lec_obj = cs.lecturer if cs else None
        fac_obj = course_obj.department.faculty if (course_obj and course_obj.department) else None
        tk = f.action_ticket
        rows.append(
            {
                "id": f.id,
                "tracking_code": f"#FB-{f.id:04d}",
                "faculty_name": f"[{fac_obj.code}] {fac_obj.name}" if fac_obj else "Toàn trường",
                "course_name": f"{course_obj.course_code} - {course_obj.course_name}" if course_obj else "Khảo sát chung",
                "lecturer_name": lec_obj.full_name if lec_obj else "Chưa gắn GV",
                "campaign_code": f.campaign_code or "",
                "sentence": f.raw_text,
                "processed_sentence": f.cleaned_text,
                "sentiment_id": f.sentiment_id,
                "sentiment_label": f.sentiment_label,
                "sentiment_confidence": round(float(f.sentiment_confidence or 0.0), 4),
                "topic_id": f.topic_id,
                "topic_label": f.topic_label,
                "topic_confidence": round(float(f.topic_confidence or 0.0), 4),
                "is_urgent": bool(f.is_urgent),
                "urgent_reason": f.urgent_reason or "",
                "upvote_count": int(f.upvote_count or 0),
                "ticket_code": f"#TICK-{tk.id:04d}" if tk else "",
                "ticket_priority": tk.priority if tk else "",
                "ticket_status": tk.status if tk else "",
                "assigned_department": tk.assigned_department if tk else "",
                "official_response": (tk.official_response or "") if tk else "",
                "created_at": f.created_at.strftime("%Y-%m-%d %H:%M") if f.created_at else "",
            }
        )
    df = pd.DataFrame(rows) if rows else pd.DataFrame([
        {
            "id": 1,
            "tracking_code": "#FB-0001",
            "faculty_name": "Toàn trường",
            "course_name": "Khảo sát chung",
            "lecturer_name": "Chưa gắn GV",
            "campaign_code": "",
            "sentence": "Thầy cô giảng dạy nhiệt tình.",
            "processed_sentence": "thầy_cô giảng_dạy nhiệt_tình",
            "sentiment_label": "Tích cực",
            "sentiment_confidence": 0.95,
            "topic_label": "Giảng viên",
            "topic_confidence": 0.92,
            "is_urgent": False,
            "urgent_reason": "",
            "upvote_count": 0,
            "ticket_code": "",
            "ticket_priority": "",
            "ticket_status": "",
            "assigned_department": "",
            "official_response": "",
            "created_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
        }
    ])

    ts = datetime.now().strftime("%Y%m%d_%H%M")
    expose_hdr = "Content-Disposition"
    if fmt_clean == "xlsx":
        content = generate_multi_sheet_excel(df, stats)
        return Response(
            content=content,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={
                "Content-Disposition": f'attachment; filename="EduFeedback_BaoCao_{ts}.xlsx"',
                "Access-Control-Expose-Headers": expose_hdr,
            },
        )
    elif fmt_clean == "pdf":
        content = generate_executive_pdf_report(df, stats)
        return Response(
            content=content,
            media_type="application/pdf",
            headers={
                "Content-Disposition": f'attachment; filename="EduFeedback_Executive_{ts}.pdf"',
                "Access-Control-Expose-Headers": expose_hdr,
            },
        )
    else:
        content = generate_utf8_sig_csv(df)
        return Response(
            content=content,
            media_type="text/csv; charset=utf-8",
            headers={
                "Content-Disposition": f'attachment; filename="EduFeedback_Data_{ts}.csv"',
                "Access-Control-Expose-Headers": expose_hdr,
            },
        )


# =====================================================================
# 13. PHỤC VỤ TRỰC TIẾP GIAO DIỆN REACT APPLE LIQUID GLASS SPA TRÊN CỔNG 8000
# =====================================================================
if (FRONTEND_DIST_DIR / "assets").exists():
    app.mount("/assets", StaticFiles(directory=str(FRONTEND_DIST_DIR / "assets")), name="spa-assets")


@app.get("/voice", include_in_schema=False)
@app.get("/analytics", include_in_schema=False)
@app.get("/lecturers", include_in_schema=False)
@app.get("/tools", include_in_schema=False)
@app.get("/saved", include_in_schema=False)
@app.get("/admin", include_in_schema=False)
def serve_react_spa_routes():
    """Hỗ trợ điều hướng trực tiếp (deep-linking / F5 refresh) cho các trang React Router ngay trên cổng 8000."""
    if FRONTEND_INDEX_HTML.exists():
        return FileResponse(str(FRONTEND_INDEX_HTML), media_type="text/html")
    raise HTTPException(status_code=404, detail="Chưa biên dịch frontend/dist. Hãy chạy 'npm run build' trong thư mục frontend.")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("api:app", host="0.0.0.0", port=8000, reload=True)
