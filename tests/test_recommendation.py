"""
Bộ kiểm thử đơn vị cho Động cơ Khuyến nghị Hành động Thông minh (src/recommendation.py).
Bao phủ:
1. Trích xuất thực thể phòng học và thiết bị cơ sở vật chất (Facility Entity Extraction).
2. Phát hiện nguy cơ an toàn khẩn cấp (Safety Hazard Detection - P1 Urgent).
3. Nhận diện các vấn đề phương pháp sư phạm (Pedagogy Issues Extraction).
4. Nhận diện bất cập chương trình đào tạo (Curriculum Issues Extraction).
5. Khuyến nghị hành động kỹ thuật & sư phạm chi tiết (Action Plans & SLA).
6. Khuyến nghị phát huy khi nhận phản hồi tích cực (Positive Recognition).
7. Xử lý các ca biên (Edge cases: None, rỗng, ký tự lạ).
8. Tổng hợp khuyến nghị cấp giảng viên (Lecturer Pedagogy Report).
9. Tổng hợp điểm nóng cơ sở vật chất (Facility Hotspot Report).
10. Tích hợp tự động khởi tạo ActionTicket trong cơ sở dữ liệu.
"""

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from src.db.session import Base
from src.db.models import Feedback, ActionTicket, TicketLog
from src.recommendation import (
    extract_facility_entity,
    extract_pedagogy_issues,
    extract_curriculum_issues,
    recommend_action,
    generate_pedagogy_recommendations_for_lecturer,
    generate_facility_hotspot_report,
    auto_create_ticket_from_feedback,
    RecommendationCategory,
    PriorityLevel,
    FacilityEntity,
)


@pytest.fixture
def db_session():
    """Tạo database in-memory SQLite biệt lập phục vụ kiểm thử tích hợp DB."""
    engine = create_engine("sqlite:///:memory:", echo=False)
    Base.metadata.create_all(bind=engine)
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)


# =====================================================================
# 1. KIỂM THỬ TRÍCH XUẤT THỰC THỂ CƠ SỞ VẬT CHẤT
# =====================================================================
def test_extract_facility_entity_room_and_device():
    """Kiểm tra trích xuất mã phòng và loại thiết bị."""
    text = "Máy chiếu phòng B102 bị mờ và nhấp nháy liên tục."
    entity = extract_facility_entity(text)
    assert entity.room_code == "B102"
    assert entity.device_type == "máy chiếu"
    assert entity.issue_detail == "mờ"
    assert entity.is_safety_hazard is False


def test_extract_facility_entity_air_conditioner():
    """Kiểm tra trích xuất điều hòa phòng A205 chảy nước."""
    text = "Điều hòa phòng A205 bị chảy nước kêu to quá."
    entity = extract_facility_entity(text)
    assert entity.room_code == "A205"
    assert entity.device_type == "điều hòa"
    assert entity.issue_detail == "chảy nước"


def test_extract_facility_entity_safety_hazard():
    """Kiểm tra nhận diện sự cố chập điện nguy hiểm (Safety Hazard)."""
    text = "Ổ điện phòng C101 bị chập tóe lửa có mùi khét rất nguy hiểm."
    entity = extract_facility_entity(text)
    assert entity.room_code == "C101"
    assert entity.device_type == "ổ điện"
    assert entity.is_safety_hazard is True


def test_extract_facility_entity_lab_room():
    """Kiểm tra nhận diện phòng máy tính Lab."""
    text = "Máy tính phòng Lab 2 bị màn hình xanh không khởi động được."
    entity = extract_facility_entity(text)
    assert "LAB" in entity.room_code or "2" in entity.room_code
    assert entity.device_type == "máy tính"


def test_extract_facility_entity_no_room():
    """Kiểm tra khi phản hồi CSVC không nêu số phòng cụ thể."""
    text = "Hệ thống wifi trường mình dạo này yếu và rớt mạng liên tục."
    entity = extract_facility_entity(text)
    assert entity.room_code is None
    assert entity.device_type == "wifi"
    assert entity.is_safety_hazard is False


# =====================================================================
# 2. KIỂM THỬ TRÍCH XUẤT VẤN ĐỀ SƯ PHẠM
# =====================================================================
def test_extract_pedagogy_issues_speed():
    """Kiểm tra nhận diện vấn đề tốc độ giảng dạy."""
    text = "Thầy giảng quá nhanh, sinh viên không kịp chép bài và hiểu bài."
    issues = extract_pedagogy_issues(text)
    assert len(issues) >= 1
    issue_types = [i.issue_type for i in issues]
    assert "speed" in issue_types


def test_extract_pedagogy_issues_workload():
    """Kiểm tra nhận diện vấn đề áp lực bài tập lớn / đồ án."""
    text = "Môn này nhiều bài tập quá tải, deadline dồn dập rất áp lực."
    issues = extract_pedagogy_issues(text)
    assert any(i.issue_type == "workload" for i in issues)


def test_extract_pedagogy_issues_materials():
    """Kiểm tra nhận diện vấn đề tài liệu và slide bài giảng."""
    text = "Slide bài giảng quá sơ sài, thiếu tài liệu tham khảo chi tiết."
    issues = extract_pedagogy_issues(text)
    assert any(i.issue_type == "materials" for i in issues)


def test_extract_pedagogy_issues_delivery():
    """Kiểm tra nhận diện phương pháp đọc chép đơn điệu."""
    text = "Thầy dạy đọc chép lý thuyết suông rất buồn ngủ và nhàm chán."
    issues = extract_pedagogy_issues(text)
    assert any(i.issue_type == "delivery" for i in issues)


def test_extract_pedagogy_issues_interaction():
    """Kiểm tra nhận diện vấn đề hỗ trợ và tương tác."""
    text = "Giảng viên khó tính, gửi mail hỏi bài tập không bao giờ trả lời."
    issues = extract_pedagogy_issues(text)
    assert any(i.issue_type == "interaction" for i in issues)


# =====================================================================
# 3. KIỂM THỬ TRÍCH XUẤT VẤN ĐỀ CHƯƠNG TRÌNH ĐÀO TẠO
# =====================================================================
def test_extract_curriculum_issues():
    """Kiểm tra nhận diện bất cập thực hành và kiến thức cũ."""
    text = "Chương trình đào tạo quá ít thực hành, lý thuyết nhiều không thực tế."
    issues = extract_curriculum_issues(text)
    assert len(issues) >= 1
    assert issues[0]["category"] == "practice_gap"


# =====================================================================
# 4. KIỂM THỬ KHUYẾN NGHỊ HÀNH ĐỘNG CHI TIẾT (ACTION PLANS)
# =====================================================================
def test_recommend_action_facility_hazard():
    """Kiểm tra khuyến nghị khẩn cấp khi có chập điện phòng học."""
    text = "Ổ cắm điện phòng B102 bị chập tóe lửa có mùi khét."
    res = recommend_action(text, topic_id=2, sentiment_id=0, is_urgent=True)
    assert res.category == RecommendationCategory.FACILITY.value
    assert res.priority == PriorityLevel.URGENT.value
    assert res.sla_hours <= 8
    assert res.auto_ticket_recommended is True
    assert "KHẨN CẤP" in res.title
    assert "B102" in res.action_plan


def test_recommend_action_facility_projector():
    """Kiểm tra khuyến nghị bảo trì máy chiếu phòng học."""
    text = "Máy chiếu phòng B102 bị mờ quá không nhìn rõ chữ."
    res = recommend_action(text, topic_id=2, sentiment_id=0, is_urgent=True)
    assert res.category == RecommendationCategory.FACILITY.value
    assert res.priority == PriorityLevel.HIGH.value
    assert res.sla_hours == 24
    assert res.auto_ticket_recommended is True
    assert "Phòng Quản trị Thiết bị" in res.target_department
    assert "bóng đèn" in res.action_plan or "máy chiếu" in res.action_plan


def test_recommend_action_pedagogy_speed():
    """Kiểm tra khuyến nghị sư phạm điều chỉnh tốc độ giảng."""
    text = "Thầy cô giảng bài quá nhanh sinh viên không kịp hiểu."
    res = recommend_action(text, topic_id=0, sentiment_id=0, is_urgent=True)
    assert res.category == RecommendationCategory.PEDAGOGY.value
    assert "nhịp độ bài giảng" in res.action_plan
    assert "10 phút" in res.action_plan
    assert res.auto_ticket_recommended is True
    assert res.ticket_type == "PEDAGOGY"


def test_recommend_action_positive_pedagogy():
    """Kiểm tra ghi nhận biểu dương khi nhận phản hồi tích cực về giảng viên."""
    text = "Thầy giảng bài rất hay, nhiệt tình và luôn giải đáp tận tình cho sinh viên."
    res = recommend_action(text, topic_id=0, sentiment_id=2, is_urgent=False)
    assert res.category == RecommendationCategory.PEDAGOGY.value
    assert res.priority == PriorityLevel.LOW.value
    assert res.auto_ticket_recommended is False
    assert "Ghi nhận phương pháp giảng dạy xuất sắc" in res.title
    assert "chia sẻ kinh nghiệm" in res.action_plan


def test_recommend_action_student_service():
    """Kiểm tra khuyến nghị liên quan đến học phí và nhà xe."""
    text = "Học phí kỳ này tăng bất ngờ và bãi giữ xe thường xuyên bị ùn tắc."
    res = recommend_action(text, topic_id=3, sentiment_id=0, is_urgent=False)
    assert res.category == RecommendationCategory.STUDENT_SERVICE.value
    assert res.auto_ticket_recommended is False


def test_recommend_action_edge_cases():
    """Kiểm tra xử lý các dữ liệu biên an toàn không crash."""
    # Input rỗng
    res_empty = recommend_action("")
    assert res_empty.category == RecommendationCategory.GENERAL.value

    # Input None
    res_none = recommend_action(None)
    assert res_none.category == RecommendationCategory.GENERAL.value

    # Input chỉ chứa số và ký tự lạ
    res_symbols = recommend_action("@@##$$% 1234567")
    assert res_symbols.category in [c.value for c in RecommendationCategory]
    assert len(res_symbols.action_plan) > 0


# =====================================================================
# 5. KIỂM THỬ BÁO CÁO TỔNG HỢP (AGGREGATE REPORTS)
# =====================================================================
def test_generate_pedagogy_recommendations_for_lecturer():
    """Kiểm tra tổng hợp khuyến nghị cho giảng viên từ nhiều phản hồi."""
    feedbacks = [
        "Thầy giảng nhanh quá không theo kịp.",
        "Giảng nhanh quá thầy ơi.",
        "Bài tập lớn nặng quá dồn dập deadline.",
        "Thầy rất nhiệt tình.",
    ]
    recs = generate_pedagogy_recommendations_for_lecturer(feedbacks)
    assert len(recs) >= 1
    # Vấn đề tốc độ xuất hiện nhiều nhất (2 lần) phải được đưa lên đầu
    assert "Tốc độ giảng dạy" in recs[0]


def test_generate_pedagogy_recommendations_empty():
    """Kiểm tra khi giảng viên chưa có phản hồi nào."""
    recs = generate_pedagogy_recommendations_for_lecturer([])
    assert len(recs) == 1
    assert "Chưa có đủ phản hồi" in recs[0]


def test_generate_facility_hotspot_report():
    """Kiểm tra phát hiện điểm nóng CSVC phòng học hỏng nhiều nhất."""
    feedbacks = [
        "Máy chiếu phòng B102 bị mờ.",
        "Máy chiếu phòng B102 lại tắt ngúm.",
        "Điều hòa phòng B102 không mát.",
        "Wifi phòng C101 không vào được.",
    ]
    report = generate_facility_hotspot_report(feedbacks)
    assert report["total_analyzed"] == 4
    assert len(report["top_problematic_rooms"]) >= 1
    # Phòng B102 có 3 phản ánh, phải đứng đầu danh sách
    assert report["top_problematic_rooms"][0]["room"] == "B102"
    assert report["top_problematic_rooms"][0]["complaints"] == 3


# =====================================================================
# 6. KIỂM THỬ TÍCH HỢP TỰ ĐỘNG KHỞI TẠO TICKET TRONG CƠ SỞ DỮ LIỆU
# =====================================================================
def test_auto_create_ticket_from_feedback_integration(db_session):
    """Kiểm tra tự động phát sinh ActionTicket khi nhận phản hồi CSVC khẩn cấp."""
    # 1. Tạo bản ghi Feedback giả lập trong DB
    fb = Feedback(
        raw_text="Máy chiếu phòng B102 hỏng liên tục không thể dạy học được.",
        cleaned_text="máy_chiếu phòng B102 hỏng liên_tục",
        sentiment_id=0,
        sentiment_label="Tiêu cực",
        sentiment_confidence=0.95,
        topic_id=2,
        topic_label="Cơ sở vật chất",
        topic_confidence=0.98,
        is_urgent=True,
        urgent_reason="Sự cố cơ sở vật chất nghiêm trọng.",
    )
    db_session.add(fb)
    db_session.commit()

    # 2. Kích hoạt động cơ tự động tạo Ticket
    ticket = auto_create_ticket_from_feedback(
        db=db_session,
        feedback_id=fb.id,
        text=fb.raw_text,
        sentiment_id=fb.sentiment_id,
        topic_id=fb.topic_id,
        is_urgent=fb.is_urgent,
    )
    db_session.commit()

    # 3. Xác thực kết quả
    assert ticket is not None
    assert ticket.feedback_id == fb.id
    assert ticket.ticket_type == "FACILITY"
    assert ticket.status == "NEW"
    assert "B102" in ticket.recommendation_action
    assert len(ticket.logs) == 1
    assert ticket.logs[0].new_status == "NEW"


def test_auto_create_ticket_skips_positive_feedback(db_session):
    """Kiểm tra không tạo ticket khi phản hồi là tích cực."""
    ticket = auto_create_ticket_from_feedback(
        db=db_session,
        feedback_id=999,
        text="Thầy cô dạy rất nhiệt tình và chu đáo.",
        sentiment_id=2,
        topic_id=0,
        is_urgent=False,
    )
    assert ticket is None
