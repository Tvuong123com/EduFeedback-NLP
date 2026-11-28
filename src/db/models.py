"""
Module định nghĩa các mô hình thực thể (ORM Models) cho cơ sở dữ liệu EduFeedback AI.
Sử dụng SQLAlchemy 2.0 Declarative Mapping và thiết lập đầy đủ quan hệ (Relationships)
giữa các cấp bậc giáo dục, phản hồi sinh viên, phân tích đa khía cạnh và phiếu sự cố.
"""

from datetime import datetime, date, timezone
from typing import List, Optional

from sqlalchemy import (
    Integer,
    String,
    Text,
    Float,
    Boolean,
    DateTime,
    Date,
    ForeignKey,
    Index,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.db.session import Base


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


# =====================================================================
# 1. CÁC THỰC THỂ PHÂN CẤP GIÁO DỤC (ACADEMIC HIERARCHY)
# =====================================================================
class Faculty(Base):
    """Khoa / Viện đào tạo trong trường đại học."""
    __tablename__ = "faculties"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    dean_name: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_utc_now)

    # Quan hệ
    departments: Mapped[List["Department"]] = relationship(
        "Department", back_populates="faculty", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<Faculty code={self.code} name={self.name}>"


class Department(Base):
    """Bộ môn chuyên ngành trực thuộc Khoa."""
    __tablename__ = "departments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    faculty_id: Mapped[int] = mapped_column(Integer, ForeignKey("faculties.id", ondelete="CASCADE"), nullable=False, index=True)
    code: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_utc_now)

    # Quan hệ
    faculty: Mapped["Faculty"] = relationship("Faculty", back_populates="departments")
    lecturers: Mapped[List["Lecturer"]] = relationship(
        "Lecturer", back_populates="department", cascade="all, delete-orphan"
    )
    courses: Mapped[List["Course"]] = relationship(
        "Course", back_populates="department", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<Department code={self.code} name={self.name}>"


class Lecturer(Base):
    """Giảng viên phụ trách giảng dạy."""
    __tablename__ = "lecturers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    department_id: Mapped[int] = mapped_column(Integer, ForeignKey("departments.id", ondelete="CASCADE"), nullable=False, index=True)
    staff_code: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)
    full_name: Mapped[str] = mapped_column(String(150), nullable=False)
    email: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    title: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)  # TS., ThS., PGS.TS.
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_utc_now)

    # Quan hệ
    department: Mapped["Department"] = relationship("Department", back_populates="lecturers")
    class_sections: Mapped[List["ClassSection"]] = relationship(
        "ClassSection", back_populates="lecturer"
    )

    def __repr__(self) -> str:
        return f"<Lecturer staff_code={self.staff_code} full_name={self.full_name}>"


class Course(Base):
    """Môn học / Học phần đào tạo."""
    __tablename__ = "courses"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    department_id: Mapped[int] = mapped_column(Integer, ForeignKey("departments.id", ondelete="CASCADE"), nullable=False, index=True)
    course_code: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)
    course_name: Mapped[str] = mapped_column(String(200), nullable=False)
    credits: Mapped[int] = mapped_column(Integer, default=3)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_utc_now)

    # Quan hệ
    department: Mapped["Department"] = relationship("Department", back_populates="courses")
    class_sections: Mapped[List["ClassSection"]] = relationship(
        "ClassSection", back_populates="course"
    )

    def __repr__(self) -> str:
        return f"<Course code={self.course_code} name={self.course_name}>"


class Semester(Base):
    """Học kỳ & Năm học."""
    __tablename__ = "semesters"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    semester_code: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)  # VD: HK1-2026-2027
    academic_year: Mapped[str] = mapped_column(String(50), nullable=False)  # VD: 2026-2027
    start_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    end_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_utc_now)

    # Quan hệ
    class_sections: Mapped[List["ClassSection"]] = relationship(
        "ClassSection", back_populates="semester"
    )

    def __repr__(self) -> str:
        return f"<Semester code={self.semester_code} year={self.academic_year}>"


class ClassSection(Base):
    """Lớp học phần cụ thể được mở trong học kỳ."""
    __tablename__ = "class_sections"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    course_id: Mapped[int] = mapped_column(Integer, ForeignKey("courses.id", ondelete="CASCADE"), nullable=False, index=True)
    lecturer_id: Mapped[int] = mapped_column(Integer, ForeignKey("lecturers.id", ondelete="CASCADE"), nullable=False, index=True)
    semester_id: Mapped[int] = mapped_column(Integer, ForeignKey("semesters.id", ondelete="CASCADE"), nullable=False, index=True)
    class_code: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)  # VD: SE101.P11
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_utc_now)

    # Quan hệ
    course: Mapped["Course"] = relationship("Course", back_populates="class_sections")
    lecturer: Mapped["Lecturer"] = relationship("Lecturer", back_populates="class_sections")
    semester: Mapped["Semester"] = relationship("Semester", back_populates="class_sections")
    feedbacks: Mapped[List["Feedback"]] = relationship(
        "Feedback", back_populates="class_section", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<ClassSection class_code={self.class_code}>"


# =====================================================================
# 2. THỰC THỂ PHẢN HỒI & ĐA KHÍA CẠNH (FEEDBACK & MULTI-ASPECT)
# =====================================================================
class Feedback(Base):
    """Bản ghi phản hồi sinh viên và kết quả phân tích NLP."""
    __tablename__ = "feedbacks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    class_section_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("class_sections.id", ondelete="SET NULL"), nullable=True, index=True
    )
    raw_text: Mapped[str] = mapped_column(Text, nullable=False)
    cleaned_text: Mapped[str] = mapped_column(Text, nullable=False)

    # Kết quả phân tích Cảm xúc (Sentiment)
    sentiment_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)  # 0: Neg, 1: Neu, 2: Pos
    sentiment_label: Mapped[str] = mapped_column(String(50), nullable=False)
    sentiment_confidence: Mapped[float] = mapped_column(Float, nullable=False)

    # Kết quả phân loại Chủ đề (Topic)
    topic_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)  # 0: GV, 1: CT, 2: CSVC, 3: Khác
    topic_label: Mapped[str] = mapped_column(String(50), nullable=False)
    topic_confidence: Mapped[float] = mapped_column(Float, nullable=False)

    # Cờ cảnh báo khẩn cấp (Urgency) & Đồng tình cộng đồng (v4.0)
    is_urgent: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    urgent_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    upvote_count: Mapped[int] = mapped_column(Integer, default=1)
    campaign_code: Mapped[Optional[str]] = mapped_column(String(50), nullable=True, index=True)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=_utc_now, index=True)

    # Quan hệ
    class_section: Mapped[Optional["ClassSection"]] = relationship("ClassSection", back_populates="feedbacks")
    aspects: Mapped[List["FeedbackAspect"]] = relationship(
        "FeedbackAspect", back_populates="feedback", cascade="all, delete-orphan"
    )
    action_ticket: Mapped[Optional["ActionTicket"]] = relationship(
        "ActionTicket", back_populates="feedback", uselist=False, cascade="all, delete-orphan"
    )

    __table_args__ = (
        Index("ix_feedbacks_sentiment_topic", "sentiment_id", "topic_id"),
        Index("ix_feedbacks_urgent_created", "is_urgent", "created_at"),
    )

    def __repr__(self) -> str:
        return f"<Feedback id={self.id} sent={self.sentiment_label} topic={self.topic_label} urgent={self.is_urgent}>"


class FeedbackAspect(Base):
    """Khía cạnh chi tiết được phân rã từ câu ghép phức của sinh viên."""
    __tablename__ = "feedback_aspects"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    feedback_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("feedbacks.id", ondelete="CASCADE"), nullable=False, index=True
    )
    aspect_category: Mapped[str] = mapped_column(String(100), nullable=False)
    sub_clause: Mapped[str] = mapped_column(Text, nullable=False)
    sentiment_id: Mapped[int] = mapped_column(Integer, nullable=False)
    sentiment_label: Mapped[str] = mapped_column(String(50), nullable=False)
    confidence: Mapped[float] = mapped_column(Float, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_utc_now)

    # Quan hệ
    feedback: Mapped["Feedback"] = relationship("Feedback", back_populates="aspects")

    def __repr__(self) -> str:
        return f"<FeedbackAspect id={self.id} category={self.aspect_category} sentiment={self.sentiment_label}>"


# =====================================================================
# 3. THỰC THỂ QUẢN TRỊ SỰ CỐ & NHẬT KÝ (ACTION TICKETS & AUDIT LOGS)
# =====================================================================
class ActionTicket(Base):
    """Phiếu xử lý sự cố cơ sở vật chất hoặc rà soát sư phạm."""
    __tablename__ = "action_tickets"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    feedback_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("feedbacks.id", ondelete="SET NULL"), nullable=True, index=True
    )
    ticket_type: Mapped[str] = mapped_column(String(50), default="FACILITY", index=True)  # FACILITY, PEDAGOGY, CURRICULUM
    priority: Mapped[str] = mapped_column(String(50), default="HIGH", index=True)        # LOW, MEDIUM, HIGH, URGENT
    status: Mapped[str] = mapped_column(String(50), default="NEW", index=True)            # NEW, IN_PROGRESS, RESOLVED, CLOSED
    assigned_department: Mapped[str] = mapped_column(String(150), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    recommendation_action: Mapped[str] = mapped_column(Text, nullable=False)
    official_response: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    student_csat: Mapped[Optional[str]] = mapped_column(String(30), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_utc_now, index=True)
    resolved_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)

    # Quan hệ
    feedback: Mapped[Optional["Feedback"]] = relationship("Feedback", back_populates="action_ticket")
    logs: Mapped[List["TicketLog"]] = relationship(
        "TicketLog", back_populates="ticket", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<ActionTicket id={self.id} type={self.ticket_type} status={self.status} priority={self.priority}>"


class TicketLog(Base):
    """Nhật ký chuyển đổi trạng thái và ghi chú xử lý phiếu sự cố."""
    __tablename__ = "ticket_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    ticket_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("action_tickets.id", ondelete="CASCADE"), nullable=False, index=True
    )
    previous_status: Mapped[str] = mapped_column(String(50), nullable=False)
    new_status: Mapped[str] = mapped_column(String(50), nullable=False)
    note: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    changed_at: Mapped[datetime] = mapped_column(DateTime, default=_utc_now)

    # Quan hệ
    ticket: Mapped["ActionTicket"] = relationship("ActionTicket", back_populates="logs")

    def __repr__(self) -> str:
        return f"<TicketLog ticket_id={self.ticket_id} {self.previous_status}->{self.new_status}>"


# =====================================================================
# 4. THỰC THỂ CHIẾN DỊCH KHẢO SÁT QR LỚP HỌC PHẦN (SURVEY CAMPAIGNS v4.0)
# =====================================================================
class SurveyCampaign(Base):
    """Chiến dịch thu thập phản hồi gắn mã QR cho lớp học phần hoặc khu vực giảng đường."""
    __tablename__ = "survey_campaigns"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    campaign_code: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(220), nullable=False)
    class_section_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("class_sections.id", ondelete="SET NULL"), nullable=True, index=True
    )
    room_code: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    target_respondents: Mapped[int] = mapped_column(Integer, default=45)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_utc_now)

    class_section: Mapped[Optional["ClassSection"]] = relationship("ClassSection")

    def __repr__(self) -> str:
        return f"<SurveyCampaign code={self.campaign_code} active={self.is_active}>"
