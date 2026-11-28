"""
Bộ kiểm thử tự động cho Phân hệ Trung tâm Xử lý Sự cố & Ticket Quản trị CSVC (Kanban Incident Hub).
"""

import sys
from pathlib import Path
from uuid import uuid4
import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.db.session import get_db_session
from src.db.models import ActionTicket, TicketLog, Feedback
from src.db.repository import (
    create_action_ticket,
    get_action_tickets,
    update_ticket_status,
    create_feedback,
)
from src.ui.components import (
    render_kanban_column_header,
    render_kanban_ticket_card,
)
from src.ui.kanban import (
    extract_ticket_entities,
    sync_urgent_feedbacks_to_tickets,
)


def test_kanban_components_render():
    """Kiểm tra các hàm render giao diện Kanban thẻ kính và tiêu đề cột."""
    # 1. Test header cột
    header_html = render_kanban_column_header("Tiếp nhận mới", count=5, color="#EF4444", icon="📥")
    assert "Tiếp nhận mới" in header_html
    assert "5" in header_html
    assert "#EF4444" in header_html

    # 2. Test thẻ ticket card
    ticket_html = render_kanban_ticket_card(
        ticket_id=12,
        ticket_type="FACILITY",
        priority="URGENT",
        description="Máy chiếu phòng B102 bị mờ và nhấp nháy",
        action_plan="Thay bóng đèn máy chiếu trong 4-8h",
        assigned_dept="Phòng Quản trị Thiết bị",
        created_at_str="22/11 14:30",
        room_code="B102",
        device_type="Máy chiếu",
    )
    assert "#TICK-0012" in ticket_html
    assert "URGENT" in ticket_html
    assert "B102" in ticket_html
    assert "Máy chiếu" in ticket_html
    assert "Thay bóng đèn máy chiếu" in ticket_html
    assert "Phòng Quản trị Thiết bị" in ticket_html


def test_extract_ticket_entities():
    """Kiểm tra trích xuất phòng học và thiết bị từ mô tả sự cố."""
    text1 = "Máy chiếu phòng B102 bị mờ và nhấp nháy"
    ent1 = extract_ticket_entities(text1)
    assert ent1["room_code"] == "B102"
    assert ent1["device_type"] in ["máy chiếu", "Hệ thống Máy chiếu"]

    text2 = "Điều hòa phòng C304 chảy nước lênh láng ra sàn"
    ent2 = extract_ticket_entities(text2)
    assert ent2["room_code"] == "C304"
    assert ent2["device_type"] in ["điều hòa", "Hệ thống Điều hòa (Máy lạnh)"]


def test_action_ticket_crud_and_status_lifecycle():
    """Kiểm thử vòng đời xử lý phiếu sự cố trên Database thật (NEW -> IN_PROGRESS -> RESOLVED -> CLOSED)."""
    unique_desc = f"Sự cố kiểm thử máy chiếu phòng Lab_{uuid4().hex[:6]}"
    with get_db_session() as db:
        # 1. Tạo mới ticket
        ticket = create_action_ticket(
            db=db,
            description=unique_desc,
            recommendation_action="Kiểm tra thay thế dây cáp tín hiệu",
            ticket_type="FACILITY",
            priority="HIGH",
            assigned_department="Phòng Quản trị Thiết bị & CSVC",
        )
        assert ticket.id is not None
        assert ticket.status == "NEW"
        ticket_id = ticket.id

    # 2. Chuyển sang IN_PROGRESS
    with get_db_session() as db:
        t_prog = update_ticket_status(db, ticket_id, "IN_PROGRESS", note="Kỹ thuật viên đã tiếp nhận.")
        assert t_prog.status == "IN_PROGRESS"

    # 3. Chuyển sang RESOLVED
    with get_db_session() as db:
        t_res = update_ticket_status(db, ticket_id, "RESOLVED", note="Đã thay cáp HDMI mới.")
        assert t_res.status == "RESOLVED"
        assert t_res.resolved_at is not None

    # 4. Chuyển sang CLOSED
    with get_db_session() as db:
        t_cls = update_ticket_status(db, ticket_id, "CLOSED", note="Nghiệm thu hoàn tất.")
        assert t_cls.status == "CLOSED"

    # 5. Kiểm tra lịch sử logs
    with get_db_session() as db:
        tickets = get_action_tickets(db, limit=100)
        target = next((t for t in tickets if t.id == ticket_id), None)
        assert target is not None
        # Ít nhất có 4 logs: NONE->NEW, NEW->IN_PROGRESS, IN_PROGRESS->RESOLVED, RESOLVED->CLOSED
        assert len(target.logs) >= 4


def test_sync_urgent_feedbacks_to_tickets():
    """Kiểm tra tính năng tự động đồng bộ phản hồi khẩn cấp thành ActionTickets."""
    unique_text = f"Phòng học D{uuid4().hex[:4]} chập điện tóe lửa rất nguy hiểm"
    with get_db_session() as db:
        fb = create_feedback(
            db=db,
            raw_text=unique_text,
            cleaned_text=unique_text.lower(),
            sentiment_id=0,
            sentiment_label="Tiêu cực",
            sentiment_confidence=0.98,
            topic_id=2,
            topic_label="Cơ sở vật chất",
            topic_confidence=0.95,
            is_urgent=True,
            urgent_reason="Nguy cơ chập cháy điện phòng học",
        )
        fb_id = fb.id

    # Chạy hàm sync
    created = sync_urgent_feedbacks_to_tickets(limit=10)
    assert created >= 1

    # Kiểm tra vé đã được liên kết với feedback
    with get_db_session() as db:
        tickets = get_action_tickets(db, limit=100)
        synced_ticket = next((t for t in tickets if t.feedback_id == fb_id), None)
        assert synced_ticket is not None
        assert synced_ticket.ticket_type == "FACILITY"
        assert synced_ticket.status == "NEW"
