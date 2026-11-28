"""
Bộ kiểm thử tự động toàn diện cho REST API Backend của EduFeedback AI (api.py).
Bao phủ 100% các phân hệ và endpoints:
1. Thông tin chung & Hệ thống (GET /, GET /health, GET /topics, GET /labels)
2. Số liệu đánh giá mô hình học máy (GET /metrics, GET /metrics/topic)
3. Dự đoán câu đơn lẻ & theo lô (POST /predict, POST /predict/batch, Validation errors 422)
4. Phân tích Đa khía cạnh (POST /predict/multi-aspect: câu ghép tương phản, câu đơn, tự động tạo ticket)
5. Quản lý phân cấp đào tạo (Faculties, Departments, Courses, Lecturers: GET & POST 201/400)
6. Hồ sơ Giảng viên & Khuyến nghị sư phạm (GET /api/lecturers/{id}: 200 & 404)
7. Quản trị Điểm nóng & Tổng quan KPI (GET /api/hotspots, GET /api/analytics/overview)
8. Quản trị Phiếu sự cố & Nhật ký (POST /api/tickets, GET /api/tickets, PATCH /api/tickets/{id}, GET /api/tickets/{id}/logs: 200/201/404/422)
9. Xử lý lô phi đồng bộ Background Batch (POST /api/batch/submit, POST /api/batch/upload, GET /api/batch/status, GET /api/batch/result, GET /api/batch/jobs: 200/202/400/404)
"""

import io
import time
import uuid
import pytest
from fastapi.testclient import TestClient
from api import app

client = TestClient(app)


# =====================================================================
# 1. THÔNG TIN CHUNG & HỆ THỐNG
# =====================================================================
def test_root_endpoint():
    """Kiểm tra endpoint gốc trả về thông tin hệ thống và nhiệm vụ."""
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "online"
    assert "supported_tasks" in data
    assert "task_1_sentiment" in data["supported_tasks"]
    assert "task_2_topic" in data["supported_tasks"]
    assert "0: Giảng viên" in data["supported_tasks"]["task_2_topic"]


def test_health_check_endpoint():
    """Kiểm tra trạng thái sẵn sàng của mô hình học máy."""
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert data["models_loaded"] is True
    assert data["device"] == "CPU"


def test_topics_metadata_endpoint():
    """Kiểm tra endpoint siêu dữ liệu của Nhiệm vụ 2 (Chủ đề)."""
    response = client.get("/topics")
    assert response.status_code == 200
    data = response.json()
    assert data["total_classes"] == 4

    classes_by_id = {item["id"]: item for item in data["classes"]}
    assert classes_by_id[0]["name"] == "Giảng viên"
    assert classes_by_id[1]["name"] == "Chương trình"
    assert classes_by_id[2]["name"] == "Cơ sở vật chất"
    assert classes_by_id[3]["name"] == "Khác"


def test_labels_endpoint():
    """Kiểm tra ánh xạ đầy đủ các nhãn Cảm xúc và Chủ đề."""
    response = client.get("/labels")
    assert response.status_code == 200
    data = response.json()
    assert "topic_map" in data
    assert "sentiment_map" in data
    assert data["topic_map"]["0"] == "Giảng viên"
    assert data["topic_map"]["1"] == "Chương trình"
    assert data["topic_map"]["2"] == "Cơ sở vật chất"
    assert data["topic_map"]["3"] == "Khác"


# =====================================================================
# 2. SỐ LIỆU ĐÁNH GIÁ MÔ HÌNH (METRICS)
# =====================================================================
def test_metrics_general_endpoint():
    """Kiểm tra endpoint trả về toàn bộ metrics của cả 2 mô hình."""
    response = client.get("/metrics")
    assert response.status_code == 200
    data = response.json()
    assert "sentiment_metrics" in data
    assert "topic_metrics" in data
    assert data["sentiment_metrics"]["test_accuracy"] >= 0.85
    assert data["topic_metrics"]["test_accuracy"] >= 0.85


def test_topic_metrics_endpoint():
    """Kiểm tra endpoint số liệu đánh giá mô hình Chủ đề."""
    response = client.get("/metrics/topic")
    assert response.status_code == 200
    data = response.json()
    assert data["task"] == "topic"
    assert data["test_accuracy"] >= 0.85
    assert data["test_macro_f1"] >= 0.70
    assert "Giảng viên" in data["classification_report"]
    assert "Cơ sở vật chất" in data["classification_report"]
    assert "Chương trình" in data["classification_report"]
    assert "Khác" in data["classification_report"]


# =====================================================================
# 3. DỰ ĐOÁN SUY LUẬN ĐƠN LẺ & THEO LÔ (CORE PREDICTION)
# =====================================================================
def test_predict_topic_lecturer():
    """Kiểm tra dự đoán câu về Giảng viên (Topic 0)."""
    payload = {"text": "Thầy cô rất nhiệt tình chỉ dạy và hỗ trợ sinh viên hết mình."}
    response = client.post("/predict", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["topic_id"] == 0
    assert data["topic_label"] == "Giảng viên"
    assert 0.0 <= data["topic_confidence"] <= 1.0
    assert "Giảng viên" in data["topic_probs"]


def test_predict_topic_program():
    """Kiểm tra dự đoán câu về Chương trình (Topic 1)."""
    payload = {"text": "Khung chương trình đào tạo nặng về lý thuyết, thiếu tính ứng dụng thực tế."}
    response = client.post("/predict", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["topic_id"] == 1
    assert data["topic_label"] == "Chương trình"
    assert 0.0 <= data["topic_confidence"] <= 1.0


def test_predict_topic_facility_urgent():
    """Kiểm tra dự đoán câu về Cơ sở vật chất (Topic 2) kèm cờ cảnh báo gấp khi tiêu cực."""
    payload = {"text": "Phòng học quá nóng do điều hòa hỏng, máy chiếu thì mờ không thấy rõ bài giảng."}
    response = client.post("/predict", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["topic_id"] == 2
    assert data["topic_label"] == "Cơ sở vật chất"
    assert data["sentiment_label"] == "Tiêu cực"
    assert data["is_urgent"] is True
    assert "cơ sở vật chất" in data["urgent_reason"].lower()


def test_predict_topic_other():
    """Kiểm tra dự đoán câu thuộc nhóm Khác (Topic 3)."""
    payload = {"text": "ổn ."}
    response = client.post("/predict", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["topic_id"] == 3
    assert data["topic_label"] == "Khác"


def test_predict_batch():
    """Kiểm tra dự đoán hàng loạt qua REST API."""
    payload = {
        "texts": [
            "Giảng viên giải thích bài tập rất kỹ lưỡng.",
            "Tài liệu môn học chưa được cập nhật phiên bản mới.",
            "Máy lạnh phòng lab kêu to và phả hơi nóng.",
        ]
    }
    response = client.post("/predict/batch", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 3
    assert data[0]["topic_id"] == 0
    assert data[1]["topic_id"] == 1
    assert data[2]["topic_id"] == 2


def test_predict_validation_error_empty_string():
    """Kiểm tra xử lý ngoại lệ 422 khi đầu vào là chuỗi rỗng."""
    response = client.post("/predict", json={"text": ""})
    assert response.status_code == 422


def test_predict_batch_validation_error_empty_list():
    """Kiểm tra xử lý ngoại lệ 422 khi danh sách rỗng."""
    response = client.post("/predict/batch", json={"texts": []})
    assert response.status_code == 422


# =====================================================================
# 4. PHÂN TÍCH ĐA KHÍA CẠNH (MULTI-ASPECT ABSA)
# =====================================================================
def test_predict_multi_aspect_compound_sentence():
    """Kiểm tra phân tích câu ghép tương phản (khen Giảng viên, chê CSVC)."""
    payload = {
        "text": "Thầy dạy rất nhiệt tình nhưng máy chiếu phòng B102 mờ quá."
    }
    response = client.post("/predict/multi-aspect", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["is_multi_aspect"] is True
    assert data["aspect_count"] >= 2
    assert data["has_urgent_aspect"] is True
    assert len(data["aspects"]) >= 2

    topics = [a["aspect_topic_label"] for a in data["aspects"]]
    assert "Giảng viên" in topics or "Cơ sở vật chất" in topics
    # Khía cạnh khẩn cấp phải có hành động khuyến nghị
    urgent_aspects = [a for a in data["aspects"] if a["is_urgent"]]
    assert len(urgent_aspects) >= 1
    assert urgent_aspects[0]["recommended_action"] is not None


def test_predict_multi_aspect_single_sentence():
    """Kiểm tra câu đơn không có liên từ tương phản."""
    payload = {"text": "Thầy giảng bài rất hay và dễ hiểu."}
    response = client.post("/predict/multi-aspect", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["is_multi_aspect"] is False
    assert data["aspect_count"] == 1
    assert data["has_urgent_aspect"] is False


def test_predict_multi_aspect_validation_error():
    """Kiểm tra lỗi 422 khi gửi câu rỗng đến /predict/multi-aspect."""
    response = client.post("/predict/multi-aspect", json={"text": ""})
    assert response.status_code == 422


# =====================================================================
# 5. QUẢN LÝ PHÂN CẤP ĐÀO TẠO (ACADEMIC HIERARCHY)
# =====================================================================
def test_faculties_get_and_post():
    """Kiểm tra lấy danh sách Khoa và tạo Khoa mới."""
    # 1. GET danh sách Khoa
    get_res = client.get("/api/faculties")
    assert get_res.status_code == 200
    faculties = get_res.json()
    assert isinstance(faculties, list)
    assert len(faculties) >= 1

    # 2. POST tạo Khoa mới với mã unique
    unique_code = f"FAC_{uuid.uuid4().hex[:6].upper()}"
    post_res = client.post(
        "/api/faculties",
        json={"code": unique_code, "name": f"Khoa Thử Nghiệm {unique_code}", "dean_name": "TS. Test"},
    )
    assert post_res.status_code == 201
    created_fac = post_res.json()
    assert created_fac["code"] == unique_code

    # 3. POST trùng mã -> 400 Bad Request
    dup_res = client.post(
        "/api/faculties",
        json={"code": unique_code, "name": "Khoa Trùng", "dean_name": "TS. Dup"},
    )
    assert dup_res.status_code == 400


def test_departments_get_and_post():
    """Kiểm tra lấy danh sách Bộ môn và tạo Bộ môn mới."""
    # 1. GET danh sách Bộ môn
    get_res = client.get("/api/departments")
    assert get_res.status_code == 200
    depts = get_res.json()
    assert isinstance(depts, list)

    # 2. POST tạo Bộ môn mới
    unique_code = f"DEPT_{uuid.uuid4().hex[:6].upper()}"
    post_res = client.post(
        "/api/departments",
        json={"faculty_id": 1, "code": unique_code, "name": f"Bộ môn Test {unique_code}"},
    )
    assert post_res.status_code == 201
    created_dept = post_res.json()
    assert created_dept["code"] == unique_code

    # 3. GET lọc theo faculty_id
    filter_res = client.get("/api/departments?faculty_id=1")
    assert filter_res.status_code == 200
    assert len(filter_res.json()) >= 1


def test_courses_get_and_post():
    """Kiểm tra lấy danh sách Môn học và tạo Môn học mới."""
    # 1. GET danh sách Môn học
    get_res = client.get("/api/courses")
    assert get_res.status_code == 200
    courses = get_res.json()
    assert isinstance(courses, list)

    # 2. POST tạo Môn học mới
    unique_code = f"CS_{uuid.uuid4().hex[:6].upper()}"
    post_res = client.post(
        "/api/courses",
        json={
            "department_id": 1,
            "course_code": unique_code,
            "course_name": f"Môn Học Thử Nghiệm {unique_code}",
            "credits": 3,
        },
    )
    assert post_res.status_code == 201
    created_course = post_res.json()
    assert created_course["course_code"] == unique_code


def test_lecturers_get_and_post():
    """Kiểm tra lấy danh sách Giảng viên và tạo Giảng viên mới."""
    # 1. GET danh sách Giảng viên
    get_res = client.get("/api/lecturers")
    assert get_res.status_code == 200
    lecturers = get_res.json()
    assert isinstance(lecturers, list)

    # 2. POST tạo Giảng viên mới
    unique_code = f"GV_{uuid.uuid4().hex[:6].upper()}"
    post_res = client.post(
        "/api/lecturers",
        json={
            "department_id": 1,
            "staff_code": unique_code,
            "full_name": f"Thầy Test {unique_code}",
            "email": f"{unique_code.lower()}@test.edu.vn",
            "title": "ThS.",
        },
    )
    assert post_res.status_code == 201
    created_lec = post_res.json()
    assert created_lec["staff_code"] == unique_code


def test_lecturer_profile_endpoint():
    """Kiểm tra endpoint hồ sơ Giảng viên kèm gợi ý sư phạm."""
    # Giảng viên ID 1 (đã seed mặc định)
    res = client.get("/api/lecturers/1")
    assert res.status_code == 200
    data = res.json()
    assert data["id"] == 1
    assert "full_name" in data
    assert "positive_rate" in data
    assert "pedagogy_recommendations" in data
    assert len(data["pedagogy_recommendations"]) >= 1


def test_lecturer_profile_not_found():
    """Kiểm tra lỗi 404 khi truy vấn giảng viên không tồn tại."""
    res = client.get("/api/lecturers/999999")
    assert res.status_code == 404


# =====================================================================
# 6. QUẢN TRỊ ĐIỂM NÓNG & TỔNG QUAN KPI
# =====================================================================
def test_hotspots_endpoint():
    """Kiểm tra tra cứu danh sách điểm nóng sự cố khẩn cấp."""
    res = client.get("/api/hotspots?limit=10&offset=0")
    assert res.status_code == 200
    data = res.json()
    assert "total_urgent" in data
    assert "facility_issues_count" in data
    assert "lecturer_issues_count" in data
    assert "hotspots" in data
    assert isinstance(data["hotspots"], list)


def test_analytics_overview_endpoint():
    """Kiểm tra tổng quan KPI phân tích phục vụ Executive Dashboard."""
    res = client.get("/api/analytics/overview")
    assert res.status_code == 200
    data = res.json()
    assert "total_feedbacks" in data
    assert "positive_count" in data
    assert "negative_count" in data
    assert "satisfaction_rate" in data
    assert "sentiment_distribution" in data
    assert "topic_distribution" in data


# =====================================================================
# 7. QUẢN TRỊ PHIẾU SỰ CỐ & VÒNG ĐỜI KANBAN (ACTION TICKETS)
# =====================================================================
def test_action_tickets_crud_and_lifecycle():
    """Kiểm tra toàn diện quy trình tạo, lọc, cập nhật trạng thái và lấy log phiếu sự cố."""
    # 1. Tạo phiếu sự cố mới
    create_payload = {
        "description": "Máy chiếu phòng B102 bị mờ và nhấp nháy liên tục.",
        "recommendation_action": "Cử kỹ thuật viên thay bóng đèn máy chiếu trong 24 giờ.",
        "ticket_type": "FACILITY",
        "priority": "HIGH",
        "assigned_department": "Phòng Quản trị Thiết bị",
    }
    create_res = client.post("/api/tickets", json=create_payload)
    assert create_res.status_code == 201
    ticket = create_res.json()
    ticket_id = ticket["id"]
    assert ticket["status"] == "NEW"
    assert ticket["ticket_type"] == "FACILITY"
    assert ticket["priority"] == "HIGH"

    # 2. Lấy danh sách phiếu sự cố có bộ lọc
    list_res = client.get("/api/tickets?status=NEW&ticket_type=FACILITY")
    assert list_res.status_code == 200
    tickets = list_res.json()
    assert any(t["id"] == ticket_id for t in tickets)

    # 3. Cập nhật trạng thái sang IN_PROGRESS
    patch_res = client.patch(
        f"/api/tickets/{ticket_id}",
        json={"status": "IN_PROGRESS", "note": "Kỹ thuật viên Nguyễn Văn B đã tiếp nhận phiếu."},
    )
    assert patch_res.status_code == 200
    assert patch_res.json()["status"] == "IN_PROGRESS"

    # 4. Cập nhật trạng thái sang RESOLVED
    resolve_res = client.patch(
        f"/api/tickets/{ticket_id}",
        json={"status": "RESOLVED", "note": "Đã thay bóng đèn máy chiếu mới, nghiệm thu hiển thị sắc nét."},
    )
    assert resolve_res.status_code == 200
    assert resolve_res.json()["status"] == "RESOLVED"
    assert resolve_res.json()["resolved_at"] is not None

    # 5. Lấy nhật ký biến động trạng thái (Ticket Logs)
    logs_res = client.get(f"/api/tickets/{ticket_id}/logs")
    assert logs_res.status_code == 200
    logs = logs_res.json()
    assert len(logs) >= 2
    statuses = [l["new_status"] for l in logs]
    assert "IN_PROGRESS" in statuses
    assert "RESOLVED" in statuses


def test_update_ticket_invalid_status():
    """Kiểm tra lỗi 422 khi cập nhật trạng thái không hợp lệ."""
    # Lấy 1 ticket có sẵn
    tickets = client.get("/api/tickets").json()
    if tickets:
        t_id = tickets[0]["id"]
        res = client.patch(f"/api/tickets/{t_id}", json={"status": "INVALID_STATUS"})
        assert res.status_code == 422


def test_ticket_not_found_endpoints():
    """Kiểm tra lỗi 404 với ticket ID không tồn tại."""
    patch_res = client.patch("/api/tickets/999999", json={"status": "RESOLVED"})
    assert patch_res.status_code == 404

    logs_res = client.get("/api/tickets/999999/logs")
    assert logs_res.status_code == 404


# =====================================================================
# 8. XỬ LÝ LÔ PHI ĐỒNG BỘ BACKGROUND BATCH
# =====================================================================
def test_batch_submit_job_texts():
    """Kiểm tra tiếp nhận danh sách câu để xử lý nền phi đồng bộ."""
    payload = {
        "texts": [
            "Giảng viên giải thích bài tập rất dễ hiểu.",
            "Máy lạnh phòng học bị hỏng, nóng quá.",
            "Môn học có thời lượng thực hành hơi ít.",
        ]
    }
    response = client.post("/api/batch/submit?save_to_db=false", json=payload)
    assert response.status_code == 202
    data = response.json()
    assert "job_id" in data
    assert data["total_items"] == 3
    assert data["status"] in ["queued", "processing", "completed"]

    job_id = data["job_id"]

    # Đợi worker hoàn tất
    time.sleep(0.3)

    # Truy vấn tiến độ
    status_res = client.get(f"/api/batch/status/{job_id}")
    assert status_res.status_code == 200
    s_data = status_res.json()
    assert s_data["job_id"] == job_id
    assert s_data["total_items"] == 3


def test_batch_upload_csv_file():
    """Kiểm tra tải lên tệp CSV để xử lý hàng loạt."""
    csv_content = (
        "feedback\n"
        "Thầy cô rất nhiệt tình hỗ trợ sinh viên.\n"
        "Máy chiếu phòng B102 hỏng liên tục cần sửa gấp.\n"
    )
    files = {
        "file": ("test_survey.csv", io.BytesIO(csv_content.encode("utf-8")), "text/csv")
    }
    response = client.post("/api/batch/upload?save_to_db=false", files=files)
    assert response.status_code == 202
    data = response.json()
    assert "job_id" in data
    assert data["total_items"] == 2

    job_id = data["job_id"]
    time.sleep(0.3)

    # Lấy kết quả job
    res_data = client.get(f"/api/batch/result/{job_id}")
    assert res_data.status_code == 200
    result_json = res_data.json()
    assert result_json["total_items"] == 2
    assert len(result_json["results"]) == 2


def test_batch_upload_unsupported_file_extension():
    """Kiểm tra lỗi 400 khi tải lên định dạng file không hỗ trợ (.txt)."""
    files = {
        "file": ("test_doc.txt", io.BytesIO(b"noi dung test"), "text/plain")
    }
    response = client.post("/api/batch/upload", files=files)
    assert response.status_code == 400
    assert "Định dạng tệp không được hỗ trợ" in response.json()["detail"]


def test_batch_upload_empty_file():
    """Kiểm tra lỗi 400 khi tải lên tệp 0 byte."""
    files = {
        "file": ("empty.csv", io.BytesIO(b""), "text/csv")
    }
    response = client.post("/api/batch/upload", files=files)
    assert response.status_code == 400
    assert "0 byte" in response.json()["detail"]


def test_batch_status_and_result_not_found():
    """Kiểm tra lỗi 404 khi truy vấn job_id không tồn tại."""
    fake_id = str(uuid.uuid4())
    s_res = client.get(f"/api/batch/status/{fake_id}")
    assert s_res.status_code == 404

    r_res = client.get(f"/api/batch/result/{fake_id}")
    assert r_res.status_code == 404


def test_list_batch_jobs():
    """Kiểm tra danh sách các tác vụ xử lý lô gần đây."""
    response = client.get("/api/batch/jobs?limit=10")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
