"""
Package src.schemas - Khai báo và xuất khẩu các Schema chuẩn hóa cho EduFeedback AI.
"""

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
    BatchJobSubmitResponse,
    BatchJobStatusResponse,
    BatchJobResultResponse,
)

__all__ = [
    "FeedbackRequest",
    "FeedbackResponse",
    "BatchFeedbackRequest",
    "BatchFeedbackResponse",
    "AspectClauseResult",
    "MultiAspectFeedbackResponse",
    "ActionTicketCreate",
    "ActionTicketResponse",
    "FacultyResponse",
    "LecturerProfileResponse",
    "BatchJobSubmitResponse",
    "BatchJobStatusResponse",
    "BatchJobResultResponse",
]
