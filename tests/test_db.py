"""
Bộ kiểm thử đơn vị cho mô hình cơ sở dữ liệu quan hệ EduFeedback DB (SQLAlchemy/SQLite).
Kiểm tra tính toàn vẹn khóa ngoại, quan hệ thực thể, phân rã đa khía cạnh và vòng đời phiếu sự cố.
"""

import pytest
from datetime import datetime, date
from sqlalchemy import create_engine, select, func
from sqlalchemy.orm import sessionmaker
from sqlalchemy.exc import IntegrityError

from src.db.models import (
    Base,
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
)
from src.db.repository import (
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
    create_semester,
    create_class_section,
    create_feedback,
    get_feedbacks,
    count_feedbacks,
    get_feedback_statistics,
    create_action_ticket,
    get_action_tickets,
    update_ticket_status,
    seed_default_academic_hierarchy,
)


@pytest.fixture
def db_session():
    """Tạo phiên SQLite in-memory độc lập cho từng ca kiểm thử."""
    test_engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        future=True,
    )
    # Bật ràng buộc khóa ngoại SQLite
    from sqlalchemy import event
    @event.listens_for(test_engine, "connect")
    def set_sqlite_pragma(dbapi_connection, connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(bind=test_engine)
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine, future=True)
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=test_engine)


# =====================================================================
# 1. KIỂM THỬ KHỞI TẠO BẢNG & PHÂN CẤP GIÁO DỤC
# =====================================================================
def test_create_academic_hierarchy(db_session):
    """Kiểm tra tạo cây phân cấp Khoa -> Bộ môn -> Giảng viên & Môn học."""
    # 1. Tạo Khoa
    faculty = create_faculty(db_session, code="SE", name="Khoa Kỹ thuật Phần mềm", dean_name="TS. Nguyễn Công Hoan")
    db_session.commit()
    assert faculty.id is not None
    assert faculty.code == "SE"

    # 2. Tạo Bộ môn
    dept = create_department(db_session, faculty_id=faculty.id, code="SE_DEPT", name="Bộ môn CNPM")
    db_session.commit()
    assert dept.id is not None
    assert dept.faculty_id == faculty.id

    # 3. Tạo Giảng viên
    lecturer = create_lecturer(
        db_session, department_id=dept.id, staff_code="GV001", full_name="TS. Phạm Văn A", email="pva@uit.edu.vn", title="TS."
    )
    db_session.commit()
    assert lecturer.id is not None
    assert lecturer.full_name == "TS. Phạm Văn A"

    # 4. Tạo Môn học
    course = create_course(db_session, department_id=dept.id, course_code="SE101", course_name="Phương pháp PTPM", credits=4)
    db_session.commit()
    assert course.id is not None
    assert course.course_code == "SE101"

    # 5. Tạo Học kỳ & Lớp học phần
    semester = create_semester(db_session, semester_code="HK1-2026-2027", academic_year="2026-2027")
    db_session.commit()
    assert semester.id is not None

    cs = create_class_section(db_session, course_id=course.id, lecturer_id=lecturer.id, semester_id=semester.id, class_code="SE101.P11")
    db_session.commit()
    assert cs.id is not None
    assert cs.class_code == "SE101.P11"


def test_unique_constraint_enforcement(db_session):
    """Kiểm tra ràng buộc duy nhất (Unique Constraints) không cho phép trùng lặp mã."""
    create_faculty(db_session, code="CS", name="Khoa Khoa học Máy tính")
    db_session.commit()

    with pytest.raises(IntegrityError):
        create_faculty(db_session, code="CS", name="Khoa Trùng Mã")
        db_session.commit()
    db_session.rollback()


def test_foreign_key_enforcement(db_session):
    """Kiểm tra ràng buộc khóa ngoại (Foreign Key) ngăn chặn chèn id không tồn tại."""
    with pytest.raises(IntegrityError):
        create_department(db_session, faculty_id=99999, code="INVALID_DEPT", name="Bộ môn lỗi")
        db_session.commit()
    db_session.rollback()


# =====================================================================
# 2. KIỂM THỬ PHẢN HỒI SINH VIÊN & ĐA KHÍA CẠNH
# =====================================================================
def test_create_feedback_with_aspects(db_session):
    """Kiểm tra tạo phản hồi sinh viên kèm các khía cạnh phân rã."""
    aspects_data = [
        {
            "aspect_category": "Giảng viên",
            "sub_clause": "Thầy dạy rất nhiệt tình",
            "sentiment_id": 2,
            "sentiment_label": "Tích cực",
            "confidence": 0.98,
        },
        {
            "aspect_category": "Cơ sở vật chất",
            "sub_clause": "máy chiếu phòng B102 mờ quá",
            "sentiment_id": 0,
            "sentiment_label": "Tiêu cực",
            "confidence": 0.95,
        },
    ]

    fb = create_feedback(
        db=db_session,
        raw_text="Thầy dạy rất nhiệt tình nhưng máy chiếu phòng B102 mờ quá",
        cleaned_text="thầy dạy rất nhiệt_tình nhưng máy_chiếu phòng b102 mờ quá",
        sentiment_id=0,
        sentiment_label="Tiêu cực",
        sentiment_confidence=0.88,
        topic_id=2,
        topic_label="Cơ sở vật chất",
        topic_confidence=0.85,
        is_urgent=True,
        urgent_reason="Sự cố máy chiếu phòng B102 cần khắc phục",
        aspects=aspects_data,
    )
    db_session.commit()

    assert fb.id is not None
    assert fb.is_urgent is True
    assert len(fb.aspects) == 2
    assert fb.aspects[0].aspect_category == "Giảng viên"
    assert fb.aspects[1].aspect_category == "Cơ sở vật chất"


def test_feedback_filtering_and_statistics(db_session):
    """Kiểm tra các hàm truy vấn lọc và tổng hợp thống kê KPI."""
    # Tạo 3 phản hồi mẫu: 2 tích cực, 1 tiêu cực khẩn cấp
    create_feedback(
        db=db_session,
        raw_text="Giảng viên rất tận tâm",
        cleaned_text="giảng_viên rất tận_tâm",
        sentiment_id=2,
        sentiment_label="Tích cực",
        sentiment_confidence=0.95,
        topic_id=0,
        topic_label="Giảng viên",
        topic_confidence=0.92,
        is_urgent=False,
    )
    create_feedback(
        db=db_session,
        raw_text="Giáo trình rõ ràng",
        cleaned_text="giáo_trình rõ_ràng",
        sentiment_id=2,
        sentiment_label="Tích cực",
        sentiment_confidence=0.90,
        topic_id=1,
        topic_label="Chương trình",
        topic_confidence=0.88,
        is_urgent=False,
    )
    create_feedback(
        db=db_session,
        raw_text="Điều hòa phòng C301 hỏng",
        cleaned_text="điều_hòa phòng c301 hỏng",
        sentiment_id=0,
        sentiment_label="Tiêu cực",
        sentiment_confidence=0.96,
        topic_id=2,
        topic_label="Cơ sở vật chất",
        topic_confidence=0.94,
        is_urgent=True,
        urgent_reason="Điều hòa hỏng",
    )
    db_session.commit()

    # Kiểm tra đếm
    assert count_feedbacks(db_session) == 3
    assert count_feedbacks(db_session, sentiment_id=2) == 2
    assert count_feedbacks(db_session, is_urgent=True) == 1

    # Kiểm tra thống kê KPI
    stats = get_feedback_statistics(db_session)
    assert stats["total_feedbacks"] == 3
    assert stats["positive_count"] == 2
    assert stats["negative_count"] == 1
    assert stats["urgent_count"] == 1
    assert stats["satisfaction_rate"] == 66.67
    assert stats["topic_distribution"]["Giảng viên"] == 1
    assert stats["topic_distribution"]["Cơ sở vật chất"] == 1


# =====================================================================
# 3. KIỂM THỬ QUẢN TRỊ PHIẾU SỰ CỐ & NHẬT KÝ (ACTION TICKETS)
# =====================================================================
def test_action_ticket_lifecycle(db_session):
    """Kiểm tra tạo phiếu sự cố và chuyển đổi trạng thái có lưu nhật ký."""
    ticket = create_action_ticket(
        db=db_session,
        ticket_type="FACILITY",
        priority="HIGH",
        assigned_department="Phòng Quản trị Thiết bị",
        description="Máy chiếu phòng B102 mờ nghiêm trọng",
        recommendation_action="Thay bóng đèn máy chiếu hoặc thay máy mới",
    )
    db_session.commit()

    assert ticket.id is not None
    assert ticket.status == "NEW"
    assert len(ticket.logs) == 1
    assert ticket.logs[0].new_status == "NEW"

    # Chuyển trạng thái sang IN_PROGRESS
    updated = update_ticket_status(db_session, ticket_id=ticket.id, new_status="IN_PROGRESS", note="Đã cử kỹ thuật viên kiểm tra")
    db_session.commit()
    assert updated.status == "IN_PROGRESS"
    assert len(updated.logs) == 2

    # Chuyển trạng thái sang RESOLVED
    resolved = update_ticket_status(db_session, ticket_id=ticket.id, new_status="RESOLVED", note="Đã thay bóng đèn máy chiếu mới")
    db_session.commit()
    assert resolved.status == "RESOLVED"
    assert resolved.resolved_at is not None
    assert len(resolved.logs) == 3


# =====================================================================
# 4. KIỂM THỬ HÀM SEED DỮ LIỆU MIỀN GIÁO DỤC
# =====================================================================
def test_seed_academic_hierarchy(db_session):
    """Kiểm tra hàm nạp dữ liệu phân cấp giáo dục UIT-VSFC."""
    res = seed_default_academic_hierarchy(db_session)
    db_session.commit()

    assert res["faculties"] == 5
    assert count_feedbacks(db_session) == 0  # Chưa nạp feedbacks

    # Kiểm tra nạp lần 2 không bị trùng lặp
    res2 = seed_default_academic_hierarchy(db_session)
    assert res2["status"] == "already_seeded"

    faculties = get_faculties(db_session)
    assert len(faculties) == 5
    codes = [f.code for f in faculties]
    assert "SE" in codes
    assert "CS" in codes
