"""
Kiểm thử tự động mở rộng cho các API Endpoints mới của EduFeedback AI (api.py).
Bao gồm:
- Quản lý phân cấp giáo dục (Khoa, Bộ môn, Học phần, Giảng viên)
- Tra cứu Điểm nóng (Hotspots) & Thống kê KPI tổng thể
- Phân tích Đa khía cạnh (Multi-aspect ABSA)
- Vòng đời Phiếu sự cố (Action Tickets) & Audit Logs
"""

import uuid
import pytest
from fastapi.testclient import TestClient
from api import app

client = TestClient(app)


def test_list_faculties():
    """Kiểm tra lấy danh sách các Khoa."""
    response = client.get("/api/faculties")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) >= 1
    codes = [f["code"] for f in data]
    assert "SE" in codes or len(codes) > 0


def test_create_faculty():
    """Kiểm tra tạo mới một Khoa."""
    uniq = uuid.uuid4().hex[:4].upper()
    code = f"F_{uniq}"
    payload = {
        "code": code,
        "name": f"Khoa Kiểm Thử Hệ Thống {uniq}",
        "dean_name": "TS. Kiểm Thử Viên"
    }
    response = client.post("/api/faculties", json=payload)
    assert response.status_code == 201
    data = response.json()
    assert data["code"] == code
    assert data["name"] == payload["name"]

    # Trùng mã code -> 400
    res_dup = client.post("/api/faculties", json=payload)
    assert res_dup.status_code == 400


def test_departments_endpoints():
    """Kiểm tra danh sách và tạo mới Bộ môn."""
    # Lấy danh sách
    res = client.get("/api/departments")
    assert res.status_code == 200
    depts = res.json()
    assert isinstance(depts, list)

    # Tạo mới bộ môn
    fac_res = client.get("/api/faculties")
    fac_id = fac_res.json()[0]["id"]
    uniq = uuid.uuid4().hex[:4].upper()
    code = f"D_{uniq}"
    payload = {
        "faculty_id": fac_id,
        "code": code,
        "name": f"Bộ môn Đảm bảo Chất lượng {uniq}"
    }
    res_create = client.post("/api/departments", json=payload)
    assert res_create.status_code == 201
    assert res_create.json()["code"] == code


def test_courses_endpoints():
    """Kiểm tra danh sách và tạo mới Môn học."""
    dept_res = client.get("/api/departments")
    dept_id = dept_res.json()[0]["id"]
    uniq = uuid.uuid4().hex[:4].upper()
    code = f"C_{uniq}"
    payload = {
        "department_id": dept_id,
        "course_code": code,
        "course_name": f"Kiểm thử Nâng cao {uniq}",
        "credits": 3
    }
    res = client.post("/api/courses", json=payload)
    assert res.status_code == 201
    assert res.json()["course_code"] == code

    res_list = client.get("/api/courses")
    assert res_list.status_code == 200
    codes = [c["course_code"] for c in res_list.json()]
    assert code in codes


def test_lecturers_endpoints():
    """Kiểm tra danh sách, tạo mới và hồ sơ Giảng viên kèm khuyến nghị."""
    dept_res = client.get("/api/departments")
    dept_id = dept_res.json()[0]["id"]
    uniq = uuid.uuid4().hex[:4].upper()
    code = f"GV_{uniq}"
    payload = {
        "department_id": dept_id,
        "staff_code": code,
        "full_name": f"ThS. Giảng Viên Mẫu {uniq}",
        "email": f"gv_{uniq.lower()}@uit.edu.vn",
        "title": "ThS."
    }
    res = client.post("/api/lecturers", json=payload)
    assert res.status_code == 201
    lec_id = res.json()["id"]

    # Xem hồ sơ giảng viên
    profile_res = client.get(f"/api/lecturers/{lec_id}")
    assert profile_res.status_code == 200
    pdata = profile_res.json()
    assert pdata["full_name"] == payload["full_name"]
    assert "pedagogy_recommendations" in pdata
    assert len(pdata["pedagogy_recommendations"]) > 0

    # Giảng viên không tồn tại -> 404
    not_found_res = client.get("/api/lecturers/999999")
    assert not_found_res.status_code == 404


def test_predict_multi_aspect_compound_sentence():
    """Kiểm tra phân tích Đa khía cạnh với câu ghép tương phản."""
    payload = {
        "text": "Thầy giảng bài rất nhiệt tình dễ hiểu nhưng máy chiếu phòng B102 hỏng suốt tuần không ai sửa."
    }
    response = client.post("/predict/multi-aspect", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["is_multi_aspect"] is True
    assert data["aspect_count"] >= 2
    assert len(data["aspects"]) >= 2

    # Khía cạnh 1: Giảng viên tích cực
    a1 = data["aspects"][0]
    assert "Thầy giảng" in a1["clause_text"]
    assert a1["aspect_topic_label"] == "Giảng viên"
    assert a1["sentiment_label"] == "Tích cực"

    # Khía cạnh 2: Cơ sở vật chất tiêu cực + khẩn cấp
    a2 = data["aspects"][1]
    assert "máy chiếu" in a2["clause_text"]
    assert a2["aspect_topic_label"] == "Cơ sở vật chất"
    assert a2["sentiment_label"] == "Tiêu cực"
    assert a2["is_urgent"] is True
    assert a2["recommended_action"] is not None
    assert "máy chiếu" in a2["recommended_action"].lower()

    # Cờ cảnh báo khẩn cấp tổng thể
    assert data["has_urgent_aspect"] is True


def test_predict_multi_aspect_single_clause():
    """Kiểm tra câu đơn không có mệnh đề tương phản."""
    payload = {
        "text": "Thầy cô rất nhiệt tình chỉ dạy và hỗ trợ sinh viên hết mình."
    }
    response = client.post("/predict/multi-aspect", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["is_multi_aspect"] is False
    assert data["aspect_count"] == 1
    assert data["aspects"][0]["sentiment_label"] == "Tích cực"


def test_hotspots_endpoint():
    """Kiểm tra tra cứu điểm nóng khẩn cấp."""
    response = client.get("/api/hotspots")
    assert response.status_code == 200
    data = response.json()
    assert "total_urgent" in data
    assert "facility_issues_count" in data
    assert "lecturer_issues_count" in data
    assert "hotspots" in data
    assert isinstance(data["hotspots"], list)
    if data["hotspots"]:
        first = data["hotspots"][0]
        assert "raw_text" in first
        assert "topic_label" in first


def test_analytics_overview_endpoint():
    """Kiểm tra thống kê KPI tổng thể toàn trường."""
    response = client.get("/api/analytics/overview")
    assert response.status_code == 200
    data = response.json()
    assert "total_feedbacks" in data
    assert "satisfaction_rate" in data
    assert "sentiment_distribution" in data
    assert "topic_distribution" in data
    assert 0.0 <= data["satisfaction_rate"] <= 100.0


def test_action_tickets_lifecycle():
    """Kiểm tra toàn bộ vòng đời tạo và cập nhật trạng thái Action Ticket."""
    # 1. Tạo phiếu sự cố
    create_payload = {
        "ticket_type": "FACILITY",
        "priority": "HIGH",
        "assigned_department": "Phòng Quản trị Thiết bị",
        "description": "Điều hòa phòng A201 bị rò rỉ nước",
        "recommendation_action": "Cử kỹ thuật viên kiểm tra ống thoát nước trong vòng 12h."
    }
    res_create = client.post("/api/tickets", json=create_payload)
    assert res_create.status_code == 201
    ticket = res_create.json()
    assert ticket["status"] == "NEW"
    ticket_id = ticket["id"]

    # 2. Cập nhật sang IN_PROGRESS
    update_payload = {
        "status": "IN_PROGRESS",
        "note": "Kỹ thuật viên Nguyễn Văn X đã tiếp nhận phiếu."
    }
    res_update = client.patch(f"/api/tickets/{ticket_id}", json=update_payload)
    assert res_update.status_code == 200
    assert res_update.json()["status"] == "IN_PROGRESS"

    # 3. Cập nhật sang RESOLVED
    res_resolve = client.patch(
        f"/api/tickets/{ticket_id}",
        json={"status": "RESOLVED", "note": "Đã thông tắc ống nước và vệ sinh máy lạnh."}
    )
    assert res_resolve.status_code == 200
    resolved_data = res_resolve.json()
    assert resolved_data["status"] == "RESOLVED"
    assert resolved_data["resolved_at"] is not None

    # 4. Kiểm tra audit logs
    res_logs = client.get(f"/api/tickets/{ticket_id}/logs")
    assert res_logs.status_code == 200
    logs = res_logs.json()
    assert len(logs) >= 3  # NEW -> IN_PROGRESS -> RESOLVED

    # 5. Cập nhật trạng thái không hợp lệ -> 422
    res_invalid = client.patch(f"/api/tickets/{ticket_id}", json={"status": "INVALID_STATUS"})
    assert res_invalid.status_code == 422

    # 6. Ticket không tồn tại -> 404
    res_not_found = client.patch("/api/tickets/999999", json={"status": "CLOSED"})
    assert res_not_found.status_code == 404
