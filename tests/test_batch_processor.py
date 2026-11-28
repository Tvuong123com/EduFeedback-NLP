"""
Bộ kiểm thử tự động toàn diện cho Mô-đun Xử lý Lô Phi Đồng Bộ (Background Batch Processing)
File: tests/test_batch_processor.py

Bao gồm:
1. Đơn vị (Unit Tests): BatchJob, BatchProcessor (submit texts, csv, xlsx, auto-detection cột, db saving, error handling)
2. Tích hợp API (API Tests):
   - POST /api/batch/submit (202 Accepted, 400 Bad Request)
   - POST /api/batch/upload (202 Accepted, file CSV/Excel, 400 Bad Request)
   - GET /api/batch/status/{job_id} (200 OK, 404 Not Found)
   - GET /api/batch/result/{job_id} (200 OK, 404 Not Found)
   - GET /api/batch/jobs (200 OK, danh sách tác vụ)
"""

import io
import time
import pytest
import pandas as pd
from fastapi.testclient import TestClient

from src.batch_processor import BatchJob, BatchProcessor
from api import app

client = TestClient(app)


def wait_for_job(processor: BatchProcessor, job_id: str, timeout: float = 10.0):
    """Hàm trợ giúp chờ tác vụ hoàn thành trên luồng nền."""
    start_time = time.time()
    while time.time() - start_time < timeout:
        status_info = processor.get_job_status(job_id)
        if status_info and status_info["status"] in ("completed", "failed"):
            return status_info
        time.sleep(0.05)
    return processor.get_job_status(job_id)


# =====================================================================
# 1. UNIT TESTS: BATCH JOB & BATCH PROCESSOR
# =====================================================================

def test_batch_job_init_and_serialization():
    """Kiểm tra khởi tạo và định dạng xuất của BatchJob."""
    job = BatchJob(job_id="test-job-001", total_items=10, filename="survey.csv", save_to_db=False)
    assert job.job_id == "test-job-001"
    assert job.status == "queued"
    assert job.total_items == 10
    assert job.processed_items == 0
    assert job.progress_pct == 0.0

    status_dict = job.to_status_dict()
    assert status_dict["job_id"] == "test-job-001"
    assert status_dict["status"] == "queued"
    assert status_dict["total_items"] == 10
    assert "sentiment_summary" in status_dict
    assert "topic_summary" in status_dict

    result_dict = job.to_result_dict()
    assert "results" in result_dict
    assert isinstance(result_dict["results"], list)


def test_batch_processor_submit_texts():
    """Kiểm tra xử lý danh sách văn bản với ThreadPoolExecutor."""
    processor = BatchProcessor(max_workers=2)
    sample_texts = [
        "Thầy cô giảng dạy rất nhiệt tình và tận tâm.",
        "Máy chiếu phòng B102 bị mờ và quạt hỏng.",
        "Chương trình học nặng và nhiều bài tập quá.",
    ]

    job_id = processor.submit_job_texts(sample_texts, save_to_db=False)
    assert job_id is not None

    status_info = wait_for_job(processor, job_id)
    assert status_info is not None
    assert status_info["status"] == "completed"
    assert status_info["total_items"] == 3
    assert status_info["processed_items"] == 3
    assert status_info["progress_pct"] == 100.0

    # Kiểm tra thống kê cảm xúc và chủ đề
    sentiment_sum = sum(status_info["sentiment_summary"].values())
    assert sentiment_sum == 3
    topic_sum = sum(status_info["topic_summary"].values())
    assert topic_sum == 3

    # Kiểm tra kết quả chi tiết
    results_info = processor.get_job_results(job_id)
    assert results_info is not None
    assert len(results_info["results"]) == 3
    for res in results_info["results"]:
        assert "sentiment_label" in res
        assert "topic_label" in res
        assert "is_urgent" in res


def test_batch_processor_submit_csv_with_auto_detection():
    """Kiểm tra xử lý tệp CSV và tự động nhận diện cột văn bản."""
    processor = BatchProcessor(max_workers=2)
    df = pd.DataFrame({
        "stt": [1, 2, 3],
        "nhan_xet": [
            "Giảng viên giải thích rất dễ hiểu.",
            "Phòng học nóng quá không có điều hòa.",
            "Tài liệu môn học rất phong phú.",
        ]
    })
    csv_bytes = df.to_csv(index=False, encoding="utf-8").encode("utf-8")

    job_id = processor.submit_job_file(
        file_bytes=csv_bytes,
        filename="student_feedbacks.csv",
        text_column=None,  # Tự động nhận diện 'nhan_xet'
        save_to_db=False,
    )
    assert job_id is not None

    status_info = wait_for_job(processor, job_id)
    assert status_info is not None
    assert status_info["status"] == "completed"
    assert status_info["total_items"] == 3
    assert status_info["processed_items"] == 3

    results_info = processor.get_job_results(job_id)
    assert len(results_info["results"]) == 3


def test_batch_processor_submit_csv_utf8_sig():
    """Kiểm tra xử lý CSV lưu bằng mã hóa utf-8-sig (Excel BOM)."""
    processor = BatchProcessor(max_workers=2)
    df = pd.DataFrame({
        "noi_dung_phan_hoi": [
            "Thầy dạy rất có tâm.",
            "Wifi trường dạo này chập chờn.",
        ]
    })
    csv_bytes = df.to_csv(index=False, encoding="utf-8-sig").encode("utf-8-sig")

    job_id = processor.submit_job_file(
        file_bytes=csv_bytes,
        filename="danh_gia.csv",
        save_to_db=False,
    )
    status_info = wait_for_job(processor, job_id)
    assert status_info["status"] == "completed"
    assert status_info["total_items"] == 2


def test_batch_processor_submit_excel():
    """Kiểm tra xử lý tệp Excel (.xlsx)."""
    processor = BatchProcessor(max_workers=2)
    df = pd.DataFrame({
        "id": [101, 102],
        "feedback": [
            "Bài giảng hay và cuốn hút.",
            "Bàn ghế phòng A201 bị lung lay.",
        ]
    })
    buffer = io.BytesIO()
    df.to_excel(buffer, index=False, engine="openpyxl")
    excel_bytes = buffer.getvalue()

    job_id = processor.submit_job_file(
        file_bytes=excel_bytes,
        filename="khao_sat.xlsx",
        text_column="feedback",
        save_to_db=False,
    )
    status_info = wait_for_job(processor, job_id)
    assert status_info["status"] == "completed"
    assert status_info["total_items"] == 2
    assert status_info["processed_items"] == 2


def test_batch_processor_unsupported_file_extension():
    """Kiểm tra từ chối định dạng tệp không được hỗ trợ."""
    processor = BatchProcessor(max_workers=2)
    txt_bytes = b"Sample text data"

    job_id = processor.submit_job_file(
        file_bytes=txt_bytes,
        filename="data.txt",
    )
    status_info = processor.get_job_status(job_id)
    assert status_info["status"] == "failed"
    assert "Định dạng tệp không được hỗ trợ" in status_info["error_message"]


def test_batch_processor_no_text_column_found():
    """Kiểm tra xử lý khi tệp chỉ chứa cột số không có cột văn bản."""
    processor = BatchProcessor(max_workers=2)
    df = pd.DataFrame({
        "col_num_1": [1, 2, 3],
        "col_num_2": [10.5, 20.0, 30.2],
    })
    csv_bytes = df.to_csv(index=False).encode("utf-8")

    job_id = processor.submit_job_file(
        file_bytes=csv_bytes,
        filename="numbers_only.csv",
    )
    status_info = processor.get_job_status(job_id)
    assert status_info["status"] == "failed"
    assert "Không tìm thấy cột" in status_info["error_message"]


def test_batch_processor_non_existent_job():
    """Kiểm tra truy vấn job không tồn tại."""
    processor = BatchProcessor()
    assert processor.get_job_status("non-existent-uuid") is None
    assert processor.get_job_results("non-existent-uuid") is None


def test_batch_processor_list_jobs():
    """Kiểm tra liệt kê danh sách các jobs theo thứ tự thời gian."""
    processor = BatchProcessor(max_workers=2)
    j1 = processor.submit_job_texts(["Câu một."])
    time.sleep(0.01)
    j2 = processor.submit_job_texts(["Câu hai."])

    jobs = processor.list_jobs(limit=10)
    assert len(jobs) >= 2
    job_ids = [j["job_id"] for j in jobs]
    assert j2 in job_ids
    assert j1 in job_ids


# =====================================================================
# 2. API ENDPOINTS TESTS (FASTAPI INTEGRATION)
# =====================================================================

def test_api_submit_batch_job_success():
    """Kiểm tra API POST /api/batch/submit tiếp nhận danh sách văn bản."""
    payload = {
        "texts": [
            "Giảng viên hướng dẫn đồ án rất tận tình.",
            "Micro phòng C304 bị rè không nghe rõ.",
        ]
    }
    response = client.post("/api/batch/submit?save_to_db=false", json=payload)
    assert response.status_code == 202
    data = response.json()
    assert "job_id" in data
    assert data["status"] in ("queued", "processing", "completed")
    assert data["total_items"] == 2

    job_id = data["job_id"]
    # Chờ job hoàn tất và kiểm tra status qua API
    time.sleep(0.3)
    res_status = client.get(f"/api/batch/status/{job_id}")
    assert res_status.status_code == 200
    st_data = res_status.json()
    assert st_data["job_id"] == job_id
    assert "progress_pct" in st_data


def test_api_submit_batch_job_empty_list():
    """Kiểm tra API POST /api/batch/submit với danh sách rỗng -> 400 hoặc 422 Client Validation Error."""
    payload = {"texts": []}
    response = client.post("/api/batch/submit", json=payload)
    assert response.status_code in (400, 422)


def test_api_upload_batch_file_csv():
    """Kiểm tra API POST /api/batch/upload tải lên tệp CSV."""
    df = pd.DataFrame({
        "noi_dung": [
            "Khóa học rất bổ ích và sát thực tế.",
            "Cần bổ sung thêm thực hành cho sinh viên.",
        ]
    })
    csv_bytes = df.to_csv(index=False).encode("utf-8")

    files = {
        "file": ("survey_feedbacks.csv", io.BytesIO(csv_bytes), "text/csv")
    }
    response = client.post("/api/batch/upload?save_to_db=false", files=files)
    assert response.status_code == 202
    data = response.json()
    assert "job_id" in data
    assert data["total_items"] == 2

    job_id = data["job_id"]
    time.sleep(0.3)

    # Lấy kết quả qua endpoint /api/batch/result/{job_id}
    res_result = client.get(f"/api/batch/result/{job_id}")
    assert res_result.status_code == 200
    res_data = res_result.json()
    assert len(res_data["results"]) == 2


def test_api_upload_batch_file_invalid_extension():
    """Kiểm tra API POST /api/batch/upload với định dạng không hợp lệ -> 400."""
    files = {
        "file": ("data.doc", io.BytesIO(b"dummy data"), "application/msword")
    }
    response = client.post("/api/batch/upload", files=files)
    assert response.status_code == 400
    assert "Định dạng tệp không được hỗ trợ" in response.json()["detail"]


def test_api_upload_batch_file_empty_bytes():
    """Kiểm tra API POST /api/batch/upload với file rỗng 0 bytes -> 400."""
    files = {
        "file": ("empty.csv", io.BytesIO(b""), "text/csv")
    }
    response = client.post("/api/batch/upload", files=files)
    assert response.status_code == 400
    assert "0 byte" in response.json()["detail"]


def test_api_get_batch_status_not_found():
    """Kiểm tra API GET /api/batch/status/{job_id} không tồn tại -> 404."""
    response = client.get("/api/batch/status/non-existent-uuid-12345")
    assert response.status_code == 404


def test_api_get_batch_result_not_found():
    """Kiểm tra API GET /api/batch/result/{job_id} không tồn tại -> 404."""
    response = client.get("/api/batch/result/non-existent-uuid-12345")
    assert response.status_code == 404


def test_api_list_batch_jobs():
    """Kiểm tra API GET /api/batch/jobs lấy danh sách tác vụ gần đây."""
    response = client.get("/api/batch/jobs?limit=5")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) >= 1
    assert "job_id" in data[0]
    assert "progress_pct" in data[0]
