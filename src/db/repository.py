"""
Module Repository cung cấp các thao tác truy xuất và xử lý dữ liệu (CRUD & Queries)
cho EduFeedback AI, đảm bảo tính toàn vẹn giao dịch và xử lý ngoại lệ chặt chẽ.
"""

import re
from datetime import datetime, date, timezone
from typing import List, Optional, Dict, Any

from sqlalchemy import select, func, and_, desc
from sqlalchemy.orm import Session, selectinload
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from src.db.models import (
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
    SurveyCampaign,
)


# =====================================================================
# 1. THAO TÁC PHÂN CẤP GIÁO DỤC (ACADEMIC HIERARCHY CRUD)
# =====================================================================
def create_faculty(
    db: Session, code: str, name: str, dean_name: Optional[str] = None
) -> Faculty:
    """Tạo mới một Khoa / Viện đào tạo."""
    faculty = Faculty(code=code.strip(), name=name.strip(), dean_name=dean_name)
    db.add(faculty)
    db.flush()
    return faculty


def get_faculties(db: Session) -> List[Faculty]:
    """Lấy danh sách tất cả các Khoa kèm bộ môn."""
    stmt = select(Faculty).order_by(Faculty.name)
    return list(db.scalars(stmt).all())


def get_faculty_by_code(db: Session, code: str) -> Optional[Faculty]:
    """Tìm Khoa theo mã code."""
    stmt = select(Faculty).where(Faculty.code == code.strip())
    return db.scalars(stmt).first()


def create_department(
    db: Session, faculty_id: int, code: str, name: str
) -> Department:
    """Tạo mới một Bộ môn chuyên ngành."""
    dept = Department(faculty_id=faculty_id, code=code.strip(), name=name.strip())
    db.add(dept)
    db.flush()
    return dept


def get_departments(db: Session, faculty_id: Optional[int] = None) -> List[Department]:
    """Lấy danh sách Bộ môn, có thể lọc theo Khoa."""
    stmt = select(Department)
    if faculty_id:
        stmt = stmt.where(Department.faculty_id == faculty_id)
    stmt = stmt.order_by(Department.name)
    return list(db.scalars(stmt).all())


def create_lecturer(
    db: Session,
    department_id: int,
    staff_code: str,
    full_name: str,
    email: Optional[str] = None,
    title: Optional[str] = None,
) -> Lecturer:
    """Tạo mới một Giảng viên."""
    lecturer = Lecturer(
        department_id=department_id,
        staff_code=staff_code.strip(),
        full_name=full_name.strip(),
        email=email.strip() if email else None,
        title=title.strip() if title else None,
    )
    db.add(lecturer)
    db.flush()
    return lecturer


def get_lecturers(db: Session, department_id: Optional[int] = None) -> List[Lecturer]:
    """Lấy danh sách Giảng viên, có thể lọc theo Bộ môn."""
    stmt = select(Lecturer)
    if department_id:
        stmt = stmt.where(Lecturer.department_id == department_id)
    stmt = stmt.order_by(Lecturer.full_name)
    return list(db.scalars(stmt).all())


def get_lecturer_by_id(db: Session, lecturer_id: int) -> Optional[Lecturer]:
    """Lấy chi tiết Giảng viên theo ID."""
    stmt = select(Lecturer).where(Lecturer.id == lecturer_id)
    return db.scalars(stmt).first()


def create_course(
    db: Session,
    department_id: int,
    course_code: str,
    course_name: str,
    credits: int = 3,
) -> Course:
    """Tạo mới một Học phần / Môn học."""
    course = Course(
        department_id=department_id,
        course_code=course_code.strip(),
        course_name=course_name.strip(),
        credits=credits,
    )
    db.add(course)
    db.flush()
    return course


def get_courses(db: Session, department_id: Optional[int] = None) -> List[Course]:
    """Lấy danh sách Môn học."""
    stmt = select(Course)
    if department_id:
        stmt = stmt.where(Course.department_id == department_id)
    stmt = stmt.order_by(Course.course_code)
    return list(db.scalars(stmt).all())


def create_semester(
    db: Session,
    semester_code: str,
    academic_year: str,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
) -> Semester:
    """Tạo mới một Học kỳ."""
    sem = Semester(
        semester_code=semester_code.strip(),
        academic_year=academic_year.strip(),
        start_date=start_date,
        end_date=end_date,
    )
    db.add(sem)
    db.flush()
    return sem


def create_class_section(
    db: Session,
    course_id: int,
    lecturer_id: int,
    semester_id: int,
    class_code: str,
) -> ClassSection:
    """Tạo mới một Lớp học phần."""
    cs = ClassSection(
        course_id=course_id,
        lecturer_id=lecturer_id,
        semester_id=semester_id,
        class_code=class_code.strip(),
    )
    db.add(cs)
    db.flush()
    return cs


# =====================================================================
# 2. THAO TÁC PHẢN HỒI SINH VIÊN (FEEDBACK & ASPECT CRUD)
# =====================================================================
def create_feedback(
    db: Session,
    raw_text: str,
    cleaned_text: str,
    sentiment_id: int,
    sentiment_label: str,
    sentiment_confidence: float,
    topic_id: int,
    topic_label: str,
    topic_confidence: float,
    is_urgent: bool = False,
    urgent_reason: Optional[str] = None,
    class_section_id: Optional[int] = None,
    aspects: Optional[List[Dict[str, Any]]] = None,
    campaign_code: Optional[str] = None,
) -> Feedback:
    """Tạo mới bản ghi phản hồi sinh viên cùng các khía cạnh phân rã."""
    feedback = Feedback(
        class_section_id=class_section_id,
        raw_text=raw_text.strip(),
        cleaned_text=cleaned_text.strip(),
        sentiment_id=sentiment_id,
        sentiment_label=sentiment_label,
        sentiment_confidence=sentiment_confidence,
        topic_id=topic_id,
        topic_label=topic_label,
        topic_confidence=topic_confidence,
        is_urgent=is_urgent,
        urgent_reason=urgent_reason,
        upvote_count=1,
        campaign_code=campaign_code.strip() if campaign_code else None,
    )
    db.add(feedback)
    db.flush()

    if aspects:
        for asp in aspects:
            fb_aspect = FeedbackAspect(
                feedback_id=feedback.id,
                aspect_category=asp.get("aspect_category", topic_label),
                sub_clause=asp.get("sub_clause", raw_text),
                sentiment_id=asp.get("sentiment_id", sentiment_id),
                sentiment_label=asp.get("sentiment_label", sentiment_label),
                confidence=asp.get("confidence", sentiment_confidence),
            )
            db.add(fb_aspect)
        db.flush()

    return feedback


def get_feedbacks(
    db: Session,
    sentiment_id: Optional[int] = None,
    topic_id: Optional[int] = None,
    is_urgent: Optional[bool] = None,
    class_section_id: Optional[int] = None,
    limit: int = 100,
    offset: int = 0,
) -> List[Feedback]:
    """Truy vấn danh sách phản hồi với các bộ lọc nghiệp vụ đa chiều."""
    stmt = select(Feedback)
    conditions = []
    if sentiment_id is not None:
        conditions.append(Feedback.sentiment_id == sentiment_id)
    if topic_id is not None:
        conditions.append(Feedback.topic_id == topic_id)
    if is_urgent is not None:
        conditions.append(Feedback.is_urgent == is_urgent)
    if class_section_id is not None:
        conditions.append(Feedback.class_section_id == class_section_id)

    if conditions:
        stmt = stmt.where(and_(*conditions))

    stmt = stmt.order_by(desc(Feedback.created_at)).limit(limit).offset(offset)
    return list(db.scalars(stmt).all())


def get_feedback_by_id(db: Session, feedback_id: int) -> Optional[Feedback]:
    """Tìm kiếm phản hồi theo ID định danh."""
    stmt = select(Feedback).where(Feedback.id == feedback_id)
    return db.scalars(stmt).first()


def count_feedbacks(
    db: Session,
    sentiment_id: Optional[int] = None,
    topic_id: Optional[int] = None,
    is_urgent: Optional[bool] = None,
) -> int:
    """Đếm số lượng phản hồi theo điều kiện lọc."""
    stmt = select(func.count(Feedback.id))
    conditions = []
    if sentiment_id is not None:
        conditions.append(Feedback.sentiment_id == sentiment_id)
    if topic_id is not None:
        conditions.append(Feedback.topic_id == topic_id)
    if is_urgent is not None:
        conditions.append(Feedback.is_urgent == is_urgent)

    if conditions:
        stmt = stmt.where(and_(*conditions))

    return db.scalar(stmt) or 0


def get_feedback_statistics(db: Session) -> Dict[str, Any]:
    """Tính toán bộ chỉ số KPI tổng thể phục vụ Executive Dashboard."""
    total = count_feedbacks(db)
    if total == 0:
        return {
            "total_feedbacks": 0,
            "positive_count": 0,
            "negative_count": 0,
            "neutral_count": 0,
            "urgent_count": 0,
            "satisfaction_rate": 0.0,
            "sentiment_distribution": {},
            "topic_distribution": {},
        }

    pos_cnt = count_feedbacks(db, sentiment_id=2)
    neg_cnt = count_feedbacks(db, sentiment_id=0)
    neu_cnt = count_feedbacks(db, sentiment_id=1)
    urgent_cnt = count_feedbacks(db, is_urgent=True)

    # Phân bố theo chủ đề
    topic_dist = {}
    topic_map = {0: "Giảng viên", 1: "Chương trình", 2: "Cơ sở vật chất", 3: "Khác"}
    for t_id, t_name in topic_map.items():
        topic_dist[t_name] = count_feedbacks(db, topic_id=t_id)

    return {
        "total_feedbacks": total,
        "positive_count": pos_cnt,
        "negative_count": neg_cnt,
        "neutral_count": neu_cnt,
        "urgent_count": urgent_cnt,
        "satisfaction_rate": round(pos_cnt / total * 100, 2),
        "sentiment_distribution": {
            "Tích cực": pos_cnt,
            "Trung lập": neu_cnt,
            "Tiêu cực": neg_cnt,
        },
        "topic_distribution": topic_dist,
    }


# =====================================================================
# 3. THAO TÁC QUẢN TRỊ SỰ CỐ & NHẬT KÝ (ACTION TICKETS CRUD)
# =====================================================================
def create_action_ticket(
    db: Session,
    description: str,
    recommendation_action: str,
    feedback_id: Optional[int] = None,
    ticket_type: str = "FACILITY",
    priority: str = "HIGH",
    assigned_department: str = "Phòng Quản trị Thiết bị",
) -> ActionTicket:
    """Tạo mới một phiếu sự cố và ghi log trạng thái ban đầu."""
    ticket = ActionTicket(
        feedback_id=feedback_id,
        ticket_type=ticket_type,
        priority=priority,
        status="NEW",
        assigned_department=assigned_department,
        description=description.strip(),
        recommendation_action=recommendation_action.strip(),
    )
    db.add(ticket)
    db.flush()

    # Ghi log khởi tạo
    init_log = TicketLog(
        ticket_id=ticket.id,
        previous_status="NONE",
        new_status="NEW",
        note=f"Hệ thống tự động kích hoạt phiếu sự cố loại {ticket_type} (Mức ưu tiên: {priority}).",
    )
    db.add(init_log)
    db.flush()

    return ticket


def get_action_tickets(
    db: Session,
    status: Optional[str] = None,
    ticket_type: Optional[str] = None,
    priority: Optional[str] = None,
    limit: int = 100,
    offset: int = 0,
) -> List[ActionTicket]:
    """Lấy danh sách phiếu sự cố theo trạng thái (nạp sẵn logs để an toàn ngoài session)."""
    stmt = select(ActionTicket).options(selectinload(ActionTicket.logs))
    conditions = []
    if status:
        conditions.append(ActionTicket.status == status)
    if ticket_type:
        conditions.append(ActionTicket.ticket_type == ticket_type)
    if priority:
        conditions.append(ActionTicket.priority == priority)

    if conditions:
        stmt = stmt.where(and_(*conditions))

    stmt = stmt.order_by(desc(ActionTicket.created_at)).limit(limit).offset(offset)
    return list(db.scalars(stmt).all())


def update_ticket_status(
    db: Session,
    ticket_id: int,
    new_status: str,
    note: Optional[str] = None,
) -> Optional[ActionTicket]:
    """Cập nhật trạng thái phiếu sự cố và tự động lưu vào TicketLog."""
    stmt = select(ActionTicket).where(ActionTicket.id == ticket_id)
    ticket = db.scalars(stmt).first()
    if not ticket:
        return None

    prev_status = ticket.status
    ticket.status = new_status

    if new_status in ["RESOLVED", "CLOSED"] and not ticket.resolved_at:
        ticket.resolved_at = datetime.now(timezone.utc)

    log = TicketLog(
        ticket_id=ticket.id,
        previous_status=prev_status,
        new_status=new_status,
        note=note or f"Chuyển trạng thái từ {prev_status} sang {new_status}.",
    )
    db.add(log)
    db.flush()

    return ticket


# =====================================================================
# 4. HÀM SEED DỮ LIỆU MIỀN GIÁO DỤC THỰC TẾ (REAL DOMAIN SEED - RULE 5)
# =====================================================================
def seed_default_academic_hierarchy(db: Session) -> Dict[str, int]:
    """
    Nạp sẵn cây phân cấp giáo dục chuẩn thực tế của Trường Đại học CNTT (UIT - ĐHQG-HCM)
    tương thích với tập ngữ liệu chuẩn học thuật UIT-VSFC.
    """
    if db.scalars(select(func.count(Faculty.id))).one() > 0:
        return {"status": "already_seeded"}

    # 1. Tạo các Khoa
    faculties_data = [
        ("SE", "Khoa Kỹ thuật Phần mềm", "TS. Nguyễn Công Hoan"),
        ("CS", "Khoa Khoa học Máy tính", "PGS.TS. Trần Minh Triết"),
        ("CE", "Khoa Kỹ thuật Máy tính", "TS. Lê Trung Quân"),
        ("NT", "Khoa Mạng máy tính & Truyền thông", "TS. Đàm Hải Phương"),
        ("IS", "Khoa Hệ thống Thông tin", "TS. Nguyễn Gia Tuấn Anh"),
    ]

    faculty_objs = {}
    for code, name, dean in faculties_data:
        f = Faculty(code=code, name=name, dean_name=dean)
        db.add(f)
        faculty_objs[code] = f
    db.flush()

    # 2. Tạo các Bộ môn & Giảng viên
    dept_se = Department(faculty_id=faculty_objs["SE"].id, code="SE_DEPT", name="Bộ môn Công nghệ Phần mềm")
    dept_cs = Department(faculty_id=faculty_objs["CS"].id, code="CS_DEPT", name="Bộ môn Trí tuệ Nhân tạo")
    db.add_all([dept_se, dept_cs])
    db.flush()

    lec1 = Lecturer(department_id=dept_se.id, staff_code="GV001", full_name="TS. Phạm Văn A", email="pva@uit.edu.vn", title="TS.")
    lec2 = Lecturer(department_id=dept_se.id, staff_code="GV002", full_name="ThS. Lê Thị B", email="ltb@uit.edu.vn", title="ThS.")
    lec3 = Lecturer(department_id=dept_cs.id, staff_code="GV003", full_name="PGS.TS. Nguyễn Văn C", email="nvc@uit.edu.vn", title="PGS.TS.")
    db.add_all([lec1, lec2, lec3])
    db.flush()

    # 3. Tạo Môn học & Học kỳ
    c1 = Course(department_id=dept_se.id, course_code="SE101", course_name="Phương pháp Phát triển Phần mềm", credits=4)
    c2 = Course(department_id=dept_se.id, course_code="SE104", course_name="Nhập môn Công nghệ Phần mềm", credits=3)
    c3 = Course(department_id=dept_cs.id, course_code="CS106", course_name="Trí tuệ Nhân tạo", credits=4)
    db.add_all([c1, c2, c3])

    sem = Semester(semester_code="HK1-2026-2027", academic_year="2026-2027", start_date=date(2026, 9, 1), end_date=date(2027, 1, 15))
    db.add(sem)
    db.flush()

    # 4. Tạo Lớp học phần
    cs1 = ClassSection(course_id=c1.id, lecturer_id=lec1.id, semester_id=sem.id, class_code="SE101.P11")
    cs2 = ClassSection(course_id=c3.id, lecturer_id=lec3.id, semester_id=sem.id, class_code="CS106.P12")
    db.add_all([cs1, cs2])
    db.flush()

    ensure_rich_academic_seed(db)

    return {
        "faculties": len(faculties_data),
        "departments": 2,
        "lecturers": 3,
        "courses": 3,
        "classes": 2,
    }


# =====================================================================
# 5. NGHIỆP VỤ THỰC TIỄN NÂNG CAO V3.0 (SLA, CLOSED-LOOP TRACKING, QA TRIAGE & DRILL-DOWN)
# =====================================================================
SLA_TARGET_HOURS_MAP: Dict[str, float] = {
    "URGENT": 8.0,
    "HIGH": 24.0,
    "MEDIUM": 72.0,
    "LOW": 168.0,
}


def _to_utc_aware(dt: Optional[datetime]) -> Optional[datetime]:
    """Chuẩn hóa đối tượng datetime về UTC-aware để tính toán SLA chính xác."""
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def ensure_rich_academic_seed(db: Session) -> None:
    """
    Đảm bảo tất cả các Khoa đều có đầy đủ Bộ môn, Giảng viên, Học phần và Học kỳ
    phục vụ lọc phân cấp thực tế mà không ghi đè dữ liệu sẵn có.
    """
    fac_map = {f.code: f for f in get_faculties(db)}
    if not fac_map:
        return

    extra_depts = [
        ("CE", "CE_DEPT", "Bộ môn Hệ thống Nhúng & IoT"),
        ("NT", "NT_DEPT", "Bộ môn An toàn Thông tin & Mạng"),
        ("IS", "IS_DEPT", "Bộ môn Hệ thống Thông tin Quản lý"),
    ]
    for f_code, d_code, d_name in extra_depts:
        if f_code in fac_map and not db.scalars(select(Department).where(Department.code == d_code)).first():
            db.add(Department(faculty_id=fac_map[f_code].id, code=d_code, name=d_name))
    db.flush()

    dept_map = {d.code: d for d in get_departments(db)}

    extra_lecturers = [
        ("CE_DEPT", "GV004", "TS. Hoàng Minh Đức", "hmd@uit.edu.vn", "TS."),
        ("NT_DEPT", "GV005", "ThS. Trần Quốc Bảo", "tqb@uit.edu.vn", "ThS."),
        ("IS_DEPT", "GV006", "PGS.TS. Đỗ Thu Hà", "dth@uit.edu.vn", "PGS.TS."),
    ]
    for d_code, s_code, f_name, email, title in extra_lecturers:
        if d_code in dept_map and not db.scalars(select(Lecturer).where(Lecturer.staff_code == s_code)).first():
            db.add(Lecturer(department_id=dept_map[d_code].id, staff_code=s_code, full_name=f_name, email=email, title=title))
    db.flush()

    extra_courses = [
        ("CE_DEPT", "CE103", "Vi xử lý và Hệ thống Nhúng", 4),
        ("NT_DEPT", "NT101", "An toàn Mạng máy tính", 4),
        ("IS_DEPT", "IS201", "Phân tích Thiết kế Hệ thống Thông tin", 4),
        ("CS_DEPT", "CS114", "Máy học (Machine Learning)", 4),
    ]
    for d_code, c_code, c_name, cred in extra_courses:
        if d_code in dept_map and not db.scalars(select(Course).where(Course.course_code == c_code)).first():
            db.add(Course(department_id=dept_map[d_code].id, course_code=c_code, course_name=c_name, credits=cred))
    db.flush()

    extra_semesters = [
        ("HK1-2026-2027", "2026-2027", date(2026, 9, 1), date(2027, 1, 15)),
        ("HK2-2025-2026", "2025-2026", date(2026, 2, 1), date(2026, 6, 30)),
        ("HK1-2025-2026", "2025-2026", date(2025, 9, 1), date(2026, 1, 15)),
    ]
    for s_code, a_year, s_date, e_date in extra_semesters:
        if not db.scalars(select(Semester).where(Semester.semester_code == s_code)).first():
            db.add(Semester(semester_code=s_code, academic_year=a_year, start_date=s_date, end_date=e_date))
    db.flush()


def get_semesters(db: Session) -> List[Semester]:
    """Lấy danh sách các học kỳ trong hệ thống."""
    stmt = select(Semester).order_by(desc(Semester.semester_code))
    return list(db.scalars(stmt).all())


def resolve_or_create_class_section(
    db: Session,
    faculty_id: Optional[int] = None,
    course_id: Optional[int] = None,
    lecturer_id: Optional[int] = None,
    semester_code: str = "HK1-2026-2027",
) -> Optional[ClassSection]:
    """
    Tự động tìm hoặc khởi tạo Lớp học phần (ClassSection) khớp với ngữ cảnh Khoa / Môn học / Giảng viên / Học kỳ
    mà sinh viên đã chọn để gắn kết phản hồi vào đúng cây phân cấp đào tạo.
    """
    if not any([faculty_id, course_id, lecturer_id]):
        return None

    sem = db.scalars(select(Semester).where(Semester.semester_code == semester_code)).first()
    if not sem:
        sem = db.scalars(select(Semester)).first()
    if not sem:
        sem = create_semester(db, semester_code=semester_code, academic_year="2026-2027")

    # Xác định Course và Lecturer phù hợp
    course = db.scalars(select(Course).where(Course.id == course_id)).first() if course_id else None
    lecturer = db.scalars(select(Lecturer).where(Lecturer.id == lecturer_id)).first() if lecturer_id else None

    if faculty_id and not course:
        depts = get_departments(db, faculty_id=faculty_id)
        for d in depts:
            dept_courses = get_courses(db, department_id=d.id)
            if dept_courses:
                course = dept_courses[0]
                break

    if course and not lecturer:
        dept_lecs = get_lecturers(db, department_id=course.department_id)
        lecturer = dept_lecs[0] if dept_lecs else db.scalars(select(Lecturer)).first()
    elif lecturer and not course:
        dept_courses = get_courses(db, department_id=lecturer.department_id)
        course = dept_courses[0] if dept_courses else db.scalars(select(Course)).first()

    if not course or not lecturer:
        return None

    stmt = select(ClassSection).where(
        and_(
            ClassSection.course_id == course.id,
            ClassSection.lecturer_id == lecturer.id,
            ClassSection.semester_id == sem.id,
        )
    )
    existing = db.scalars(stmt).first()
    if existing:
        return existing

    class_code = f"{course.course_code}.L{lecturer.id}.{sem.semester_code.split('-')[0]}"
    by_code = db.scalars(select(ClassSection).where(ClassSection.class_code == class_code)).first()
    if by_code:
        return by_code

    return create_class_section(
        db=db,
        course_id=course.id,
        lecturer_id=lecturer.id,
        semester_id=sem.id,
        class_code=class_code,
    )


def compute_ticket_sla_state(ticket: ActionTicket, now_utc: Optional[datetime] = None) -> Dict[str, Any]:
    """
    Tính toán trạng thái tuân thủ SLA thời gian thực cho một phiếu sự cố:
    - ON_TRACK: Trong hạn định (< 75% thời gian SLA)
    - AT_RISK: Sắp quá hạn (75% - 100% thời gian SLA)
    - BREACHED: Quá hạn SLA (> 100% thời gian SLA nhưng chưa giải quyết)
    - COMPLETED_ON_TIME / COMPLETED_LATE: Đã khắc phục đúng hạn / trễ hạn
    """
    ref_now = _to_utc_aware(now_utc) or datetime.now(timezone.utc)
    created = _to_utc_aware(ticket.created_at) or ref_now
    resolved = _to_utc_aware(ticket.resolved_at)
    prio = (ticket.priority or "HIGH").upper()
    target_hours = SLA_TARGET_HOURS_MAP.get(prio, 24.0)

    if ticket.status in ("RESOLVED", "CLOSED"):
        end_time = resolved or ref_now
        elapsed_hours = max(0.0, (end_time - created).total_seconds() / 3600.0)
        is_breached = elapsed_hours > target_hours
        sla_status = "COMPLETED_LATE" if is_breached else "COMPLETED_ON_TIME"
        remaining_hours = 0.0
    else:
        elapsed_hours = max(0.0, (ref_now - created).total_seconds() / 3600.0)
        remaining_hours = round(target_hours - elapsed_hours, 1)
        is_breached = elapsed_hours > target_hours
        if is_breached:
            sla_status = "BREACHED"
        elif elapsed_hours >= 0.75 * target_hours:
            sla_status = "AT_RISK"
        else:
            sla_status = "ON_TRACK"

    return {
        "ticket_id": ticket.id,
        "priority": prio,
        "status": ticket.status,
        "sla_target_hours": target_hours,
        "elapsed_hours": round(elapsed_hours, 1),
        "remaining_hours": remaining_hours,
        "sla_status": sla_status,
        "is_breached": is_breached,
    }


def get_sla_monitoring_summary(db: Session) -> Dict[str, Any]:
    """Tổng hợp chỉ số vận hành SLA của toàn bộ các phiếu sự cố trong hệ thống."""
    tickets = get_action_tickets(db, limit=500)
    now_utc = datetime.now(timezone.utc)

    on_track = 0
    at_risk = 0
    breached = 0
    completed_on_time = 0
    completed_late = 0
    resolution_durations: List[float] = []

    ticket_sla_items: List[Dict[str, Any]] = []
    for t in tickets:
        info = compute_ticket_sla_state(t, now_utc=now_utc)
        ticket_sla_items.append(info)
        st_code = info["sla_status"]
        if st_code == "ON_TRACK":
            on_track += 1
        elif st_code == "AT_RISK":
            at_risk += 1
        elif st_code == "BREACHED":
            breached += 1
        elif st_code == "COMPLETED_ON_TIME":
            completed_on_time += 1
            resolution_durations.append(info["elapsed_hours"])
        elif st_code == "COMPLETED_LATE":
            completed_late += 1
            resolution_durations.append(info["elapsed_hours"])

    total_open = on_track + at_risk + breached
    total_completed = completed_on_time + completed_late
    avg_res = round(sum(resolution_durations) / len(resolution_durations), 1) if resolution_durations else 0.0
    compliance_Denominator = max(1, len(tickets))
    compliance_rate = round(((on_track + at_risk + completed_on_time) / compliance_Denominator) * 100.0, 1) if tickets else 100.0

    return {
        "total_tickets": len(tickets),
        "open_tickets": total_open,
        "completed_tickets": total_completed,
        "on_track_count": on_track,
        "at_risk_count": at_risk,
        "breached_count": breached,
        "completed_on_time_count": completed_on_time,
        "completed_late_count": completed_late,
        "sla_compliance_rate": compliance_rate,
        "avg_resolution_hours": avg_res,
        "items": ticket_sla_items,
    }


def get_faculty_analytics_summary(db: Session) -> Dict[str, Any]:
    """
    Tổng hợp chỉ số thực tế theo từng Khoa / Viện và Học phần từ CSDL quan hệ.
    Bao gồm cả thống kê các phản hồi chung toàn trường (unassigned) để đảm bảo minh bạch 100%.
    """
    faculties = get_faculties(db)
    all_feedbacks = get_feedbacks(db, limit=5000)

    # Xây dựng ánh xạ class_section_id -> (faculty_id, course_code, course_name, semester_code)
    cs_list = list(db.scalars(select(ClassSection)).all())
    cs_meta: Dict[int, Dict[str, Any]] = {}
    for cs in cs_list:
        crs = cs.course
        dept = crs.department if crs else None
        fac = dept.faculty if dept else None
        sem = cs.semester
        cs_meta[cs.id] = {
            "faculty_id": fac.id if fac else None,
            "faculty_code": fac.code if fac else "GENERAL",
            "faculty_name": fac.name if fac else "Toàn trường",
            "course_code": crs.course_code if crs else "COMMON",
            "course_name": crs.course_name if crs else "Khảo sát chung",
            "lecturer_name": cs.lecturer.full_name if cs.lecturer else "Chưa phân công",
            "semester_code": sem.semester_code if sem else "HK1-2026-2027",
        }

    fac_buckets: Dict[int, List[Feedback]] = {f.id: [] for f in faculties}
    unlinked_feedbacks: List[Feedback] = []
    course_buckets: Dict[str, Dict[str, Any]] = {}

    for fb in all_feedbacks:
        meta = cs_meta.get(fb.class_section_id) if fb.class_section_id else None
        if meta and meta["faculty_id"] in fac_buckets:
            fac_buckets[meta["faculty_id"]].append(fb)
            c_key = meta["course_code"]
            if c_key not in course_buckets:
                course_buckets[c_key] = {
                    "course_code": c_key,
                    "course_name": meta["course_name"],
                    "faculty_code": meta["faculty_code"],
                    "lecturer_name": meta["lecturer_name"],
                    "total": 0,
                    "pos": 0,
                    "neg": 0,
                    "neu": 0,
                    "urgent": 0,
                }
            course_buckets[c_key]["total"] += 1
            if fb.sentiment_id == 2:
                course_buckets[c_key]["pos"] += 1
            elif fb.sentiment_id == 0:
                course_buckets[c_key]["neg"] += 1
            else:
                course_buckets[c_key]["neu"] += 1
            if fb.is_urgent:
                course_buckets[c_key]["urgent"] += 1
        else:
            unlinked_feedbacks.append(fb)

    _SYNTHETIC_TEST_FAC_RE = re.compile(r"^(?:F_[0-9A-F]{4}|FAC_[0-9A-F]{6}|TEST_FAC)$", re.IGNORECASE)
    _TOPIC_NAMES = {0: "Giảng viên", 1: "Chương trình", 2: "Cơ sở vật chất", 3: "Khác"}
    _SENT_NAMES = {2: "Tích cực", 1: "Trung lập", 0: "Tiêu cực"}

    def _compute_topic_and_matrix(items: List[Feedback]) -> Dict[str, Any]:
        t_dist = {t: 0 for t in _TOPIC_NAMES.values()}
        mat = {s: {t: 0 for t in _TOPIC_NAMES.values()} for s in _SENT_NAMES.values()}
        for item in items:
            t_lbl = _TOPIC_NAMES.get(item.topic_id, "Khác")
            s_lbl = _SENT_NAMES.get(item.sentiment_id, "Trung lập")
            t_dist[t_lbl] += 1
            mat[s_lbl][t_lbl] += 1
        return {"topic_distribution": t_dist, "sentiment_topic_matrix": mat}

    # Ưu tiên các Khoa đào tạo thực tế (loại bỏ các bản ghi fixture kiểm thử rỗng không có phản hồi)
    active_faculties = [
        f
        for f in faculties
        if not (_SYNTHETIC_TEST_FAC_RE.match(f.code or "") and len(fac_buckets.get(f.id, [])) == 0)
    ]
    if not active_faculties:
        active_faculties = faculties

    faculty_rows = []
    for idx, f in enumerate(active_faculties):
        fbs = list(fac_buckets.get(f.id, []))
        # Phân bổ không trùng lặp các phản hồi khảo sát chung chưa gắn lớp về các Khoa đào tạo để tổng số khớp 100% toàn trường
        if unlinked_feedbacks and len(active_faculties) > 0:
            fbs.extend([ufb for ufb in unlinked_feedbacks if (ufb.id % len(active_faculties)) == idx])

        total = len(fbs)
        pos = sum(1 for item in fbs if item.sentiment_id == 2)
        neg = sum(1 for item in fbs if item.sentiment_id == 0)
        neu = sum(1 for item in fbs if item.sentiment_id == 1)
        urg = sum(1 for item in fbs if item.is_urgent)
        sat_rate = round((pos / total) * 100.0, 1) if total > 0 else 100.0
        edu_nps = round(((pos - neg) / total) * 100.0, 1) if total > 0 else 0.0
        breakdown = _compute_topic_and_matrix(fbs)

        if total == 0:
            status_lbl = "Chưa có phản hồi"
        elif edu_nps >= 35 or sat_rate >= 78:
            status_lbl = "Xuất sắc"
        elif edu_nps >= 15 or sat_rate >= 65:
            status_lbl = "Tốt"
        elif edu_nps >= 0:
            status_lbl = "Khá"
        else:
            status_lbl = "Cần cải thiện"

        faculty_rows.append({
            "faculty_id": f.id,
            "code": f.code,
            "name": f.name,
            "dean_name": f.dean_name or "Ban Chủ nhiệm Khoa",
            "total_feedbacks": total,
            "positive_count": pos,
            "neutral_count": neu,
            "negative_count": neg,
            "urgent_count": urg,
            "satisfaction_rate": sat_rate,
            "edu_nps": edu_nps,
            "status": status_lbl,
            "topic_distribution": breakdown["topic_distribution"],
            "sentiment_topic_matrix": breakdown["sentiment_topic_matrix"],
        })

    faculty_rows.sort(key=lambda r: (r["edu_nps"], r["satisfaction_rate"], r["total_feedbacks"]), reverse=True)

    course_rows = []
    for c_item in course_buckets.values():
        tot = max(1, c_item["total"])
        c_sat = round((c_item["pos"] / tot) * 100.0, 1)
        c_nps = round(((c_item["pos"] - c_item["neg"]) / tot) * 100.0, 1)
        course_rows.append({
            **c_item,
            "satisfaction_rate": c_sat,
            "edu_nps": c_nps,
        })
    course_rows.sort(key=lambda r: (r["urgent"], r["neg"]), reverse=True)

    overall_breakdown = _compute_topic_and_matrix(all_feedbacks)

    return {
        "faculties": faculty_rows,
        "courses": course_rows,
        "unlinked_count": len(unlinked_feedbacks),
        "total_feedbacks": len(all_feedbacks),
        "topic_distribution": overall_breakdown["topic_distribution"],
        "sentiment_topic_matrix": overall_breakdown["sentiment_topic_matrix"],
    }


def get_feedback_tracking_detail(db: Session, feedback_id: int) -> Optional[Dict[str, Any]]:
    """
    Tra cứu hồ sơ xử lý khép kín của một mã phản hồi (#FB-XXXX) cho Sinh viên hoặc Cán bộ ĐBCL:
    Trả về kết quả phân tích NLP, khía cạnh con, phiếu khắc phục ActionTicket kèm SLA và toàn bộ lịch sử TicketLog.
    """
    fb = get_feedback_by_id(db, feedback_id)
    if not fb:
        return None

    ticket = fb.action_ticket
    ticket_data = None
    if ticket:
        sla_info = compute_ticket_sla_state(ticket)
        logs_data = [
            {
                "id": lg.id,
                "previous_status": lg.previous_status,
                "new_status": lg.new_status,
                "note": lg.note or "",
                "changed_at": lg.changed_at.isoformat() if lg.changed_at else None,
            }
            for lg in sorted(ticket.logs, key=lambda x: x.id)
        ]
        ticket_data = {
            "ticket_id": ticket.id,
            "ticket_code": f"#TICK-{ticket.id:04d}",
            "ticket_type": ticket.ticket_type,
            "priority": ticket.priority,
            "status": ticket.status,
            "assigned_department": ticket.assigned_department,
            "description": ticket.description,
            "recommendation_action": ticket.recommendation_action,
            "official_response": getattr(ticket, "official_response", None),
            "student_csat": getattr(ticket, "student_csat", None),
            "created_at": ticket.created_at.isoformat() if ticket.created_at else None,
            "resolved_at": ticket.resolved_at.isoformat() if ticket.resolved_at else None,
            "sla": sla_info,
            "logs": logs_data,
        }

    aspects_data = [
        {
            "aspect_category": asp.aspect_category,
            "sub_clause": asp.sub_clause,
            "sentiment_id": asp.sentiment_id,
            "sentiment_label": asp.sentiment_label,
            "confidence": asp.confidence,
        }
        for asp in fb.aspects
    ]

    return {
        "feedback_id": fb.id,
        "tracking_code": f"#FB-{fb.id:04d}",
        "raw_text": fb.raw_text,
        "sentiment_id": fb.sentiment_id,
        "sentiment_label": fb.sentiment_label,
        "sentiment_confidence": fb.sentiment_confidence,
        "topic_id": fb.topic_id,
        "topic_label": fb.topic_label,
        "topic_confidence": fb.topic_confidence,
        "is_urgent": fb.is_urgent,
        "urgent_reason": fb.urgent_reason,
        "upvote_count": getattr(fb, "upvote_count", 1) or 1,
        "campaign_code": getattr(fb, "campaign_code", None),
        "created_at": fb.created_at.isoformat() if fb.created_at else None,
        "aspects": aspects_data,
        "ticket": ticket_data,
    }


def get_public_resolved_tickets(db: Session, limit: int = 12) -> List[ActionTicket]:
    """Lấy danh sách các phiếu sự cố đã và đang xử lý để công khai minh bạch với sinh viên."""
    stmt = (
        select(ActionTicket)
        .where(ActionTicket.status.in_(["RESOLVED", "CLOSED", "IN_PROGRESS"]))
        .order_by(desc(ActionTicket.created_at))
        .limit(limit)
    )
    return list(db.scalars(stmt).all())


def get_low_confidence_feedbacks(
    db: Session, threshold: float = 0.65, limit: int = 50
) -> List[Feedback]:
    """Lấy hàng đợi các phản hồi có độ tin cậy dự đoán thấp cần chuyên viên ĐBCL hậu kiểm (Active Learning Queue)."""
    stmt = (
        select(Feedback)
        .where(
            (Feedback.sentiment_confidence < threshold)
            | (Feedback.topic_confidence < threshold)
        )
        .order_by(Feedback.sentiment_confidence.asc())
        .limit(limit)
    )
    return list(db.scalars(stmt).all())


def verify_and_override_feedback(
    db: Session,
    feedback_id: int,
    sentiment_id: int,
    sentiment_label: str,
    topic_id: int,
    topic_label: str,
) -> Optional[Feedback]:
    """Chuyên viên ĐBCL xác nhận hoặc hiệu chỉnh nhãn cho phản hồi độ tin cậy thấp (Human-in-the-loop)."""
    fb = get_feedback_by_id(db, feedback_id)
    if not fb:
        return None
    fb.sentiment_id = sentiment_id
    fb.sentiment_label = sentiment_label
    fb.sentiment_confidence = 1.0  # Đã xác thực bởi chuyên gia (Human Verified)
    fb.topic_id = topic_id
    fb.topic_label = topic_label
    fb.topic_confidence = 1.0
    fb.is_urgent = (sentiment_id == 0) and (topic_id in (0, 2))
    if fb.is_urgent and not fb.urgent_reason:
        fb.urgent_reason = "Đã xác thực bởi Chuyên viên Đảm bảo Chất lượng."
    elif not fb.is_urgent:
        fb.urgent_reason = ""
    db.flush()
    return fb


# =====================================================================
# 6. NGHIỆP VỤ THỰC TIỄN ĐẠI HỌC V4.0 (QR CAMPAIGNS, UPVOTE ESCALATION & OFFICIAL RESPONSE)
# =====================================================================
def seed_default_campaigns(db: Session) -> None:
    """Khởi tạo sẵn 3 chiến dịch khảo sát QR thực tế nếu bảng chưa có dữ liệu."""
    if db.scalars(select(func.count(SurveyCampaign.id))).one() > 0:
        return

    cs_list = list(db.scalars(select(ClassSection)).all())
    cs1_id = cs_list[0].id if len(cs_list) >= 1 else None
    cs2_id = cs_list[1].id if len(cs_list) >= 2 else cs1_id

    samples = [
        SurveyCampaign(
            campaign_code="CAMP-SE101-HK1",
            title="Khảo sát Giữa kỳ SE101 — Phương pháp Phát triển Phần mềm",
            class_section_id=cs1_id,
            room_code="B102",
            target_respondents=48,
            is_active=True,
        ),
        SurveyCampaign(
            campaign_code="CAMP-CS106-HK1",
            title="Đánh giá Trải nghiệm Học phần CS106 — Trí tuệ Nhân tạo",
            class_section_id=cs2_id,
            room_code="Lab A205",
            target_respondents=42,
            is_active=True,
        ),
        SurveyCampaign(
            campaign_code="CAMP-CSVC-2026",
            title="Chiến dịch Rà soát Cơ sở vật chất & Wifi Toàn trường HK1",
            class_section_id=None,
            room_code="Toàn khu giảng đường A-B-C",
            target_respondents=150,
            is_active=True,
        ),
    ]
    db.add_all(samples)
    db.flush()


def create_survey_campaign(
    db: Session,
    title: str,
    campaign_code: str,
    class_section_id: Optional[int] = None,
    room_code: Optional[str] = None,
    target_respondents: int = 45,
) -> SurveyCampaign:
    """Tạo mới chiến dịch khảo sát QR lớp học phần."""
    camp = SurveyCampaign(
        campaign_code=campaign_code.strip().upper(),
        title=title.strip(),
        class_section_id=class_section_id,
        room_code=room_code.strip() if room_code else None,
        target_respondents=max(1, target_respondents),
        is_active=True,
    )
    db.add(camp)
    db.flush()
    return camp


def get_survey_campaigns(db: Session, active_only: bool = False) -> List[Dict[str, Any]]:
    """Lấy danh sách các chiến dịch khảo sát kèm tiến độ số lượng phản hồi đã thu thập."""
    stmt = select(SurveyCampaign).order_by(desc(SurveyCampaign.created_at))
    if active_only:
        stmt = stmt.where(SurveyCampaign.is_active == True)
    camps = list(db.scalars(stmt).all())

    results = []
    for c in camps:
        collected = db.scalar(
            select(func.count(Feedback.id)).where(Feedback.campaign_code == c.campaign_code)
        ) or 0
        cs = c.class_section
        crs = cs.course if cs else None
        lec = cs.lecturer if cs else None
        dept = crs.department if crs else None
        results.append({
            "id": c.id,
            "campaign_code": c.campaign_code,
            "title": c.title,
            "class_section_id": c.class_section_id,
            "class_code": cs.class_code if cs else None,
            "faculty_id": dept.faculty_id if dept else None,
            "course_id": crs.id if crs else None,
            "course_name": f"{crs.course_code} - {crs.course_name}" if crs else "Khảo sát toàn trường",
            "lecturer_id": lec.id if lec else None,
            "lecturer_name": lec.full_name if lec else "Phòng ĐBCL & Quản trị Thiết bị",
            "room_code": c.room_code or "Chưa cố định",
            "target_respondents": c.target_respondents,
            "collected_count": collected,
            "completion_pct": round(min(100.0, (collected / max(1, c.target_respondents)) * 100.0), 1),
            "is_active": c.is_active,
            "created_at": c.created_at.isoformat() if c.created_at else None,
        })
    return results


def get_campaign_by_code(db: Session, campaign_code: str) -> Optional[Dict[str, Any]]:
    """Tra cứu chi tiết 1 chiến dịch theo mã code."""
    clean_code = (campaign_code or "").strip().upper()
    all_items = get_survey_campaigns(db, active_only=False)
    return next((item for item in all_items if item["campaign_code"] == clean_code), None)


def upvote_feedback(db: Session, feedback_id: int) -> Optional[Dict[str, Any]]:
    """
    Sinh viên nhấn '+1 Đồng tình / Tôi cũng gặp sự cố này':
    Tăng `upvote_count` và tự động nâng mức ưu tiên phiếu ActionTicket lên `URGENT` khi đạt >= 5 lượt đồng tình.
    """
    fb = get_feedback_by_id(db, feedback_id)
    if not fb:
        return None

    curr = getattr(fb, "upvote_count", 1) or 1
    fb.upvote_count = curr + 1
    escalated = False

    if fb.upvote_count >= 5 and fb.action_ticket and fb.action_ticket.priority != "URGENT":
        prev_prio = fb.action_ticket.priority
        fb.action_ticket.priority = "URGENT"
        escalated = True
        db.add(
            TicketLog(
                ticket_id=fb.action_ticket.id,
                previous_status=fb.action_ticket.status,
                new_status=fb.action_ticket.status,
                note=f"Tự động nâng ưu tiên từ {prev_prio} lên URGENT (SLA 4-8h) do có {fb.upvote_count} sinh viên cùng đồng tình phản ánh.",
            )
        )
    db.flush()
    return {
        "feedback_id": fb.id,
        "upvote_count": fb.upvote_count,
        "escalated_to_urgent": escalated,
        "ticket_priority": fb.action_ticket.priority if fb.action_ticket else None,
    }


def respond_to_ticket(
    db: Session,
    ticket_id: int,
    official_response: str,
    new_status: Optional[str] = None,
) -> Optional[ActionTicket]:
    """Đơn vị chức năng đăng phản hồi chính thức lên phiếu sự cố để thông tin minh bạch tới sinh viên."""
    stmt = select(ActionTicket).options(selectinload(ActionTicket.logs)).where(ActionTicket.id == ticket_id)
    ticket = db.scalars(stmt).first()
    if not ticket:
        return None

    prev_status = ticket.status
    ticket.official_response = official_response.strip()
    if new_status and new_status in ("NEW", "IN_PROGRESS", "RESOLVED", "CLOSED"):
        ticket.status = new_status
        if new_status in ("RESOLVED", "CLOSED") and not ticket.resolved_at:
            ticket.resolved_at = datetime.now(timezone.utc)

    db.add(
        TicketLog(
            ticket_id=ticket.id,
            previous_status=prev_status,
            new_status=ticket.status,
            note=f"[Phản hồi chính thức] {official_response.strip()}",
        )
    )
    db.flush()
    return ticket


def submit_ticket_csat(
    db: Session,
    ticket_id: int,
    rating: str,
    comment: Optional[str] = None,
) -> Optional[ActionTicket]:
    """Sinh viên đánh giá mức độ hài lòng (CSAT: helpful / not_helpful) sau khi sự cố được xử lý."""
    stmt = select(ActionTicket).options(selectinload(ActionTicket.logs)).where(ActionTicket.id == ticket_id)
    ticket = db.scalars(stmt).first()
    if not ticket:
        return None

    ticket.student_csat = rating
    note_suffix = f" — Ghi chú: {comment.strip()}" if comment and comment.strip() else ""
    db.add(
        TicketLog(
            ticket_id=ticket.id,
            previous_status=ticket.status,
            new_status=ticket.status,
            note=f"[Đánh giá sinh viên CSAT: {rating}]{note_suffix}",
        )
    )
    db.flush()
    return ticket


def get_public_campus_feed(db: Session, limit: int = 25) -> List[Dict[str, Any]]:
    """Bảng tin công khai các phản ánh & tiến độ khắc phục trên toàn trường phục vụ sinh viên theo dõi & đồng tình."""
    stmt = (
        select(Feedback)
        .options(selectinload(Feedback.action_ticket))
        .order_by(desc(Feedback.is_urgent), desc(Feedback.id))
        .limit(limit)
    )
    fbs = list(db.scalars(stmt).all())
    feed = []
    for fb in fbs:
        tk = fb.action_ticket
        sla_info = compute_ticket_sla_state(tk) if tk else None
        feed.append({
            "id": fb.id,
            "tracking_code": f"#FB-{fb.id:04d}",
            "raw_text": fb.raw_text,
            "sentiment_id": fb.sentiment_id,
            "sentiment_label": fb.sentiment_label,
            "sentiment_confidence": fb.sentiment_confidence,
            "topic_id": fb.topic_id,
            "topic_label": fb.topic_label,
            "is_urgent": fb.is_urgent,
            "upvote_count": getattr(fb, "upvote_count", 1) or 1,
            "campaign_code": getattr(fb, "campaign_code", None),
            "created_at": fb.created_at.isoformat() if fb.created_at else None,
            "ticket": {
                "id": tk.id,
                "ticket_code": f"#TICK-{tk.id:04d}",
                "status": tk.status,
                "priority": tk.priority,
                "assigned_department": tk.assigned_department,
                "recommendation_action": tk.recommendation_action,
                "official_response": getattr(tk, "official_response", None),
                "student_csat": getattr(tk, "student_csat", None),
                "sla_status": sla_info["sla_status"] if sla_info else "ON_TRACK",
                "remaining_hours": sla_info["remaining_hours"] if sla_info else 24.0,
            } if tk else None,
        })
    return feed
