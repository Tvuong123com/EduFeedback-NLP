"""
Module chứa các Pydantic Schemas dùng chung (Shared Data Contracts) cho hệ thống EduFeedback AI.
Tuân thủ tiêu chuẩn Pydantic v2, định nghĩa rõ ràng cho API requests, responses, đa khía cạnh và quản trị sự cố.
"""

from typing import Dict, List, Optional, Any
from datetime import datetime
from pydantic import BaseModel, Field


# =====================================================================
# 1. SCHEMAS CHO SUY LUẬN ĐƠN LẺ & THEO LÔ (CORE NLP INFERENCE)
# =====================================================================
class FeedbackRequest(BaseModel):
    """Schema yêu cầu phân tích một câu phản hồi."""
    text: str = Field(..., min_length=1, max_length=5000, description="Nội dung câu phản hồi cần phân tích")
    faculty_id: Optional[int] = Field(None, description="Mã định danh Khoa (nếu có)")
    course_id: Optional[int] = Field(None, description="Mã môn học / học phần (nếu có)")
    lecturer_id: Optional[int] = Field(None, description="Mã giảng viên (nếu có)")

    model_config = {
        "json_schema_extra": {
            "example": {
                "text": "Thầy cô rất nhiệt tình hỗ trợ giải đáp thắc mắc của sinh viên trong giờ thực hành.",
                "faculty_id": 1,
                "course_id": 101,
                "lecturer_id": 12
            }
        }
    }


class FeedbackResponse(BaseModel):
    """Schema kết quả phân tích câu phản hồi."""
    original_text: str = Field(..., description="Văn bản gốc của sinh viên")
    processed_text: str = Field(..., description="Văn bản sau tiền xử lý (NFC + Dấu mới + Tách từ)")
    sentiment_id: int = Field(..., description="ID cảm xúc: 0: Tiêu cực, 1: Trung lập, 2: Tích cực")
    sentiment_label: str = Field(..., description="Tên nhãn cảm xúc tiếng Việt")
    sentiment_confidence: float = Field(..., description="Độ tin cậy của nhãn cảm xúc cao nhất (0.0 -> 1.0)")
    sentiment_probs: Dict[str, float] = Field(..., description="Phân phối xác suất tất cả các lớp cảm xúc")
    topic_id: int = Field(..., description="ID chủ đề: 0: Giảng viên, 1: Chương trình, 2: Cơ sở vật chất, 3: Khác")
    topic_label: str = Field(..., description="Tên nhãn chủ đề tiếng Việt")
    topic_confidence: float = Field(..., description="Độ tin cậy của nhãn chủ đề cao nhất (0.0 -> 1.0)")
    topic_probs: Dict[str, float] = Field(..., description="Phân phối xác suất tất cả các lớp chủ đề")
    is_urgent: bool = Field(..., description="Cờ cảnh báo khẩn cấp (Tiêu cực về Giảng viên hoặc Cơ sở vật chất)")
    urgent_reason: str = Field("", description="Lý do cảnh báo khẩn cấp nếu có")


class BatchFeedbackRequest(BaseModel):
    """Schema yêu cầu phân tích hàng loạt."""
    texts: List[str] = Field(..., min_items=1, max_items=1000, description="Danh sách các câu phản hồi")


class BatchFeedbackResponse(BaseModel):
    """Schema kết quả phân tích theo lô."""
    total: int = Field(..., description="Tổng số câu phản hồi đã phân tích")
    results: List[FeedbackResponse] = Field(..., description="Danh sách chi tiết kết quả từng câu")
    urgent_count: int = Field(0, description="Tổng số phản hồi bị gắn cờ khẩn cấp")
    sentiment_summary: Dict[str, int] = Field(default_factory=dict, description="Tổng hợp số lượng theo cảm xúc")
    topic_summary: Dict[str, int] = Field(default_factory=dict, description="Tổng hợp số lượng theo chủ đề")


# =====================================================================
# 2. SCHEMAS CHO PHÂN TÍCH ĐA KHÍA CẠNH (MULTI-ASPECT ABSA)
# =====================================================================
class AspectClauseResult(BaseModel):
    """Kết quả phân tích cho một mệnh đề/khía cạnh cụ thể."""
    clause_text: str = Field(..., description="Nội dung mệnh đề thành phần")
    aspect_topic_id: int = Field(..., description="ID chủ đề khía cạnh")
    aspect_topic_label: str = Field(..., description="Tên chủ đề khía cạnh")
    sentiment_id: int = Field(..., description="ID cảm xúc của khía cạnh")
    sentiment_label: str = Field(..., description="Nhãn cảm xúc khía cạnh")
    confidence: float = Field(..., description="Độ tin cậy của dự đoán")
    is_urgent: bool = Field(False, description="Cờ cảnh báo nếu mệnh đề có tính bức xúc")
    recommended_action: Optional[str] = Field(None, description="Gợi ý hành động tức thì cho khía cạnh này")


class MultiAspectFeedbackResponse(BaseModel):
    """Schema kết quả phân tích đa khía cạnh cho toàn câu ghép."""
    original_text: str = Field(..., description="Văn bản gốc")
    is_multi_aspect: bool = Field(..., description="Xác định câu có chứa nhiều khía cạnh hay không")
    aspect_count: int = Field(..., description="Số lượng khía cạnh được phân tách")
    aspects: List[AspectClauseResult] = Field(..., description="Danh sách các khía cạnh chi tiết")
    overall_sentiment_label: str = Field(..., description="Đánh giá cảm xúc tổng hòa")
    has_urgent_aspect: bool = Field(False, description="Có khía cạnh nào cần xử lý gấp không")


# =====================================================================
# 3. SCHEMAS CHO QUẢN TRỊ PHIẾU SỰ CỐ & HÀNH ĐỘNG (ACTION TICKETS)
# =====================================================================
class ActionTicketCreate(BaseModel):
    """Yêu cầu tạo phiếu xử lý sự cố."""
    feedback_id: Optional[int] = Field(None, description="ID của phản hồi kích hoạt phiếu (nếu có)")
    ticket_type: str = Field("FACILITY", description="Loại phiếu: FACILITY, PEDAGOGY, CURRICULUM")
    priority: str = Field("HIGH", description="Mức độ ưu tiên: LOW, MEDIUM, HIGH, URGENT")
    assigned_department: str = Field("Phòng Quản trị Thiết bị", description="Phòng ban chịu trách nhiệm")
    description: str = Field(..., description="Mô tả nội dung sự cố hoặc vấn đề cần xử lý")
    recommendation_action: str = Field(
        "Kiểm tra thực tế và triển khai khắc phục theo cam kết SLA.",
        description="Khuyến nghị hành động kỹ thuật/sư phạm",
    )


class ActionTicketResponse(BaseModel):
    """Thông tin phiếu sự cố hoàn chỉnh."""
    id: int = Field(..., description="Mã số phiếu")
    feedback_id: Optional[int] = None
    ticket_type: str
    priority: str
    status: str = Field(..., description="Trạng thái: NEW, IN_PROGRESS, RESOLVED, CLOSED")
    assigned_department: str
    description: str
    recommendation_action: str
    official_response: Optional[str] = None
    student_csat: Optional[str] = None
    created_at: datetime
    resolved_at: Optional[datetime] = None


# =====================================================================
# 4. SCHEMAS CHO ĐƠN VỊ ĐÀO TẠO & PHÂN CẤP (EDUCATIONAL ENTITIES)
# =====================================================================
class FacultyResponse(BaseModel):
    """Thông tin Khoa / Viện đào tạo."""
    id: int
    code: str
    name: str
    dean_name: Optional[str] = None
    total_feedbacks: int = 0
    satisfaction_rate: float = 0.0


class LecturerProfileResponse(BaseModel):
    """Hồ sơ giảng viên kèm chỉ số đánh giá."""
    id: int
    staff_code: str
    full_name: str
    department_name: str
    positive_rate: float
    total_feedbacks: int
    pedagogy_recommendations: List[str] = Field(default_factory=list)


# =====================================================================
# 5. SCHEMAS CHO TIẾN TRÌNH XỬ LÝ LÔ PHI ĐỒNG BỘ (BACKGROUND BATCH JOBS)
# =====================================================================
class BatchJobSubmitResponse(BaseModel):
    """Phản hồi sau khi tiếp nhận job xử lý lô."""
    job_id: str = Field(..., description="Mã định danh tác vụ xử lý lô")
    status: str = Field("queued", description="Trạng thái ban đầu: queued")
    total_items: int = Field(..., description="Tổng số câu hoặc dòng dữ liệu tiếp nhận")
    created_at: str = Field(..., description="Thời điểm khởi tạo job")


class BatchJobStatusResponse(BaseModel):
    """Phản hồi kiểm tra tiến độ xử lý lô thời gian thực."""
    job_id: str
    status: str = Field(..., description="queued, processing, completed, failed")
    filename: Optional[str] = None
    total_items: int
    processed_items: int
    progress_pct: float = Field(..., description="Tiến độ hoàn thành (0.0 -> 100.0%)")
    urgent_count: int = Field(0, description="Số phản ánh khẩn cấp phát hiện được")
    duration_seconds: float = Field(0.0, description="Thời gian thực thi (giây)")
    created_at: str
    started_at: Optional[str] = None
    completed_at: Optional[str] = None
    sentiment_summary: Dict[str, int] = Field(default_factory=dict)
    topic_summary: Dict[str, int] = Field(default_factory=dict)
    error_message: Optional[str] = None


class BatchJobResultResponse(BaseModel):
    """Kết quả phân tích chi tiết toàn bộ job."""
    job_id: str
    status: str
    filename: Optional[str] = None
    total_items: int
    processed_items: int
    progress_pct: float
    urgent_count: int
    duration_seconds: float
    sentiment_summary: Dict[str, int]
    topic_summary: Dict[str, int]
    results: List[FeedbackResponse]
