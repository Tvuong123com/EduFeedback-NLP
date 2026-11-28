"""
Module giao diện Bảng Kanban kính mờ Quản trị Sự cố Cơ sở vật chất & Rà soát Sư phạm (Kanban Incident Hub)
Thuộc Liquid Glass Design System cho EduFeedback AI.
Tuân thủ chuẩn WCAG AA (Contrast >= 4.5:1, Touch Target >= 44px).
"""

from datetime import datetime, timezone
from typing import Dict, List, Optional, Any

import streamlit as st
from sqlalchemy.orm import Session

from src.db.session import get_db_session
from src.db.models import ActionTicket, TicketLog, Feedback
from src.db.repository import (
    get_action_tickets,
    create_action_ticket,
    update_ticket_status,
    get_feedbacks,
    compute_ticket_sla_state,
    get_sla_monitoring_summary,
)
from src.recommendation import (
    recommend_action,
    extract_facility_entities,
    extract_pedagogy_issues,
    PriorityLevel,
)
from src.ui.components import (
    render_kpi_card,
    render_executive_kpi_card,
    render_section_banner,
    render_kanban_column_header,
    render_kanban_ticket_card,
    render_urgent_alert,
)


def extract_ticket_entities(text: str) -> Dict[str, Optional[str]]:
    """Trích xuất mã phòng và loại thiết bị từ mô tả sự cố để gắn nhãn thẻ Kanban."""
    fac_ent = extract_facility_entities(text)
    return {
        "room_code": fac_ent.room_code,
        "device_type": fac_ent.device_type,
    }


def sync_urgent_feedbacks_to_tickets(limit: int = 20) -> int:
    """
    Tự động quét các phản ánh tiêu cực khẩn cấp trong CSDL chưa có ActionTicket
    và kích hoạt khởi tạo phiếu sự cố với khuyến nghị hành động từ AI.
    """
    created_count = 0
    try:
        with get_db_session() as db:
            urgent_fbs = get_feedbacks(db, is_urgent=True, limit=limit)
            for fb in urgent_fbs:
                if not fb.action_ticket:
                    # Sinh khuyến nghị hành động từ AI Engine
                    rec = recommend_action(
                        text=fb.raw_text,
                        sentiment_id=fb.sentiment_id,
                        topic_id=fb.topic_id,
                        is_urgent=True,
                    )
                    t_type = "FACILITY" if fb.topic_id == 2 else ("PEDAGOGY" if fb.topic_id == 0 else "GENERAL")
                    create_action_ticket(
                        db=db,
                        description=fb.raw_text,
                        recommendation_action=rec.action_plan,
                        feedback_id=fb.id,
                        ticket_type=t_type,
                        priority=rec.priority,
                        assigned_department=rec.target_department,
                    )
                    created_count += 1
    except Exception as e:
        st.error(f"Lỗi khi đồng bộ phiếu sự cố: {e}")
    return created_count


def _format_sla_badge_args(ticket: ActionTicket) -> Dict[str, Optional[str]]:
    """Chuẩn bị thông số hiển thị trạng thái SLA trực tiếp trên thẻ Kanban."""
    sla = compute_ticket_sla_state(ticket)
    st_code = sla["sla_status"]
    rem = sla["remaining_hours"]
    elap = sla["elapsed_hours"]
    if st_code == "BREACHED":
        detail = f"(+{ abs(rem):.1f}h)"
    elif st_code in ("AT_RISK", "ON_TRACK"):
        detail = f"(còn {max(0.0, rem):.1f}h)"
    else:
        detail = f"({elap:.1f}h)"
    return {"sla_status": st_code, "sla_detail": detail}


def render_kanban_tab() -> None:
    """
    Render toàn bộ phân hệ Trung tâm Điều phối Sự cố & Giám sát SLA (Service Desk Kanban v3.0).
    """
    st.markdown(
        render_section_banner(
            title="Trung tâm Điều phối Sự cố & Giám sát SLA (Service Desk)",
            subtitle="Quản trị khép kín sự cố Cơ sở vật chất và rà soát Sư phạm theo chuẩn ITIL 4 bước kèm đồng hồ đếm ngược SLA tự động.",
            badge_text="Live SLA Monitor",
            icon_key="incident",
        ),
        unsafe_allow_html=True,
    )

    all_tickets: List[ActionTicket] = []
    sla_summary: Dict[str, Any] = {}
    try:
        with get_db_session() as db:
            all_tickets = get_action_tickets(db, limit=250)
            sla_summary = get_sla_monitoring_summary(db)
    except Exception as e:
        st.error(f"Lỗi truy vấn cơ sở dữ liệu: {e}")

    total_cnt = len(all_tickets)
    new_cnt = sum(1 for t in all_tickets if t.status == "NEW")
    in_prog_cnt = sum(1 for t in all_tickets if t.status == "IN_PROGRESS")
    resolved_cnt = sum(1 for t in all_tickets if t.status == "RESOLVED")
    closed_cnt = sum(1 for t in all_tickets if t.status == "CLOSED")
    breached_cnt = sla_summary.get("breached_count", 0)
    sla_rate = sla_summary.get("sla_compliance_rate", 100.0)

    col_k1, col_k2, col_k3, col_k4 = st.columns(4)
    with col_k1:
        st.markdown(render_executive_kpi_card(
            title="TỔNG PHIẾU SỰ CỐ",
            value=f"{total_cnt:,}",
            subtext=f"Mới: <strong>{new_cnt}</strong> • Đang xử lý: <strong>{in_prog_cnt}</strong>",
            color="#38BDF8",
            icon="📋",
        ), unsafe_allow_html=True)
    with col_k2:
        st.markdown(render_executive_kpi_card(
            title="TỶ LỆ TUÂN THỦ SLA",
            value=f"{sla_rate:.1f}%",
            subtext=f"Sắp trễ SLA: <strong>{sla_summary.get('at_risk_count', 0)}</strong> phiếu",
            color="#10B981" if sla_rate >= 85 else "#F59E0B",
            icon="⏱️",
            trend_badge="Đạt chuẩn" if sla_rate >= 85 else "Cần đôn đốc",
            trend_positive=sla_rate >= 85,
        ), unsafe_allow_html=True)
    with col_k3:
        st.markdown(render_executive_kpi_card(
            title="CẢNH BÁO QUÁ HẠN SLA",
            value=f"{breached_cnt:,}",
            subtext="Phiếu mở vượt ngưỡng cam kết SLA",
            color="#EF4444" if breached_cnt > 0 else "#10B981",
            icon="🚨",
            trend_badge="Khẩn cấp" if breached_cnt > 0 else "0 quá hạn",
            trend_positive=breached_cnt == 0,
        ), unsafe_allow_html=True)
    with col_k4:
        st.markdown(render_executive_kpi_card(
            title="ĐÃ KHẮC PHỤC & ĐÓNG",
            value=f"{resolved_cnt + closed_cnt:,}",
            subtext=f"{resolved_cnt} chờ nghiệm thu • {closed_cnt} đã đóng",
            color="#10B981",
            icon="✅",
            trend_badge=f"Hoàn tất {((resolved_cnt+closed_cnt)/max(1, total_cnt)*100):.0f}%",
            trend_positive=True,
        ), unsafe_allow_html=True)

    st.markdown("<div style='height: 16px;'></div>", unsafe_allow_html=True)

    # =====================================================================
    # 3. THANH ĐIỀU KHIỂN & BỘ LỌC KANBAN ĐA TIÊU CHÍ
    # =====================================================================
    col_f1, col_f2, col_f3, col_act = st.columns([1.5, 1.5, 2, 2.5])

    with col_f1:
        type_filter = st.selectbox(
            "Phân loại sự cố:",
            ["Tất cả loại sự cố", "FACILITY (Cơ sở vật chất)", "PEDAGOGY (Sư phạm Giảng viên)", "CURRICULUM (Chương trình)"],
            index=0
        )
    with col_f2:
        priority_filter = st.selectbox(
            "Mức độ ưu tiên (SLA):",
            ["Tất cả mức độ", "URGENT (P1 - 4-8h)", "HIGH (P2 - 24h)", "MEDIUM (P3 - 3-5 ngày)", "LOW (P4 - Định kỳ)"],
            index=0
        )
    with col_f3:
        search_kw = st.text_input("🔍 Tìm kiếm theo phòng / thiết bị:", placeholder="B102, C304, máy chiếu, điều hòa...")

    with col_act:
        st.markdown("<div style='height: 28px;'></div>", unsafe_allow_html=True)
        col_btn_sync, col_btn_new = st.columns(2)
        with col_btn_sync:
            if st.button("⚡ Quét Feedback", help="Tự động đồng bộ các phản ánh tiêu cực chưa có phiếu sự cố", use_container_width=True):
                synced = sync_urgent_feedbacks_to_tickets()
                if synced > 0:
                    st.success(f"Đã kích hoạt {synced} phiếu sự cố mới!")
                    st.rerun()
                else:
                    st.info("Tất cả phản ánh khẩn cấp đã có phiếu xử lý.")
        with col_btn_new:
            show_create_modal = st.button("➕ Tạo Phiếu Mới", type="primary", use_container_width=True)

    # Áp dụng bộ lọc
    filtered_tickets = all_tickets
    if type_filter != "Tất cả loại sự cố":
        selected_type = type_filter.split()[0]
        filtered_tickets = [t for t in filtered_tickets if t.ticket_type == selected_type]

    if priority_filter != "Tất cả mức độ":
        selected_prio = priority_filter.split()[0]
        filtered_tickets = [t for t in filtered_tickets if t.priority == selected_prio]

    if search_kw.strip():
        kw = search_kw.strip().lower()
        filtered_tickets = [
            t for t in filtered_tickets
            if kw in t.description.lower() or kw in t.recommendation_action.lower() or kw in (t.assigned_department or "").lower()
        ]

    # =====================================================================
    # 4. FORM TẠO PHIẾU SỰ CỐ MỚI THỦ CÔNG (CREATE TICKET FORM)
    # =====================================================================
    if show_create_modal or st.session_state.get("show_create_ticket_form", False):
        st.session_state["show_create_ticket_form"] = True
        with st.expander("📝 **Biểu mẫu Khởi tạo Phiếu Sự cố / Kỹ thuật Mới**", expanded=True):
            with st.form("create_ticket_form"):
                col_c1, col_c2, col_c3 = st.columns([1.5, 1.5, 2])
                with col_c1:
                    new_ticket_type = st.selectbox("Phân loại:", ["FACILITY", "PEDAGOGY", "CURRICULUM"])
                with col_c2:
                    new_priority = st.selectbox("Mức ưu tiên:", ["URGENT", "HIGH", "MEDIUM", "LOW"], index=1)
                with col_c3:
                    new_dept = st.selectbox(
                        "Đơn vị phụ trách tiếp nhận:",
                        [
                            "Phòng Quản trị Thiết bị & CSVC",
                            "Trung tâm Dịch vụ CNTT & Mạng",
                            "Ban Chủ nhiệm Khoa & Bộ môn",
                            "Phòng Đào tạo & Khảo thí",
                        ]
                    )

                new_desc = st.text_area(
                    "Mô tả chi tiết sự cố (bao gồm phòng học và thiết bị nếu có):",
                    placeholder="Ví dụ: Máy chiếu phòng B102 bị mờ nghiêm trọng và nhấp nháy liên tục khi giảng viên cắm HDMI...",
                    height=80
                )

                new_action = st.text_area(
                    "Khuyến nghị hành động kỹ thuật / Phương án xử lý (Để trống nếu muốn AI tự động đề xuất):",
                    placeholder="Ví dụ: Cử kỹ thuật viên kiểm tra thay bóng đèn máy chiếu hoặc thay cáp tín hiệu HDMI trong 24h.",
                    height=80
                )

                col_sub1, col_sub2 = st.columns([1, 4])
                with col_sub1:
                    submit_create = st.form_submit_button("🚀 Lưu & Kích hoạt Phiếu", type="primary", use_container_width=True)
                with col_sub2:
                    cancel_create = st.form_submit_button("Hủy bỏ")

                if submit_create and new_desc.strip():
                    action_plan_final = new_action.strip()
                    if not action_plan_final:
                        # Gọi Recommendation Engine tự động sinh giải pháp
                        rec = recommend_action(new_desc.strip(), sentiment_id=0, topic_id=2 if new_ticket_type == "FACILITY" else 0, is_urgent=True)
                        action_plan_final = rec.action_plan

                    try:
                        with get_db_session() as db:
                            new_ticket = create_action_ticket(
                                db=db,
                                description=new_desc.strip(),
                                recommendation_action=action_plan_final,
                                ticket_type=new_ticket_type,
                                priority=new_priority,
                                assigned_department=new_dept,
                            )
                        st.success(f"🎉 Khởi tạo thành công phiếu sự cố #{new_ticket.id:04d}!")
                        st.session_state["show_create_ticket_form"] = False
                        st.rerun()
                    except Exception as e:
                        st.error(f"Lỗi khi lưu phiếu: {e}")

                if cancel_create:
                    st.session_state["show_create_ticket_form"] = False
                    st.rerun()

    # =====================================================================
    # 5. BẢNG KANBAN VIEW KÍNH MỜ 4 CỘT (LIQUID GLASS 4-COLUMN KANBAN BOARD)
    # =====================================================================
    tickets_new = [t for t in filtered_tickets if t.status == "NEW"]
    tickets_in_progress = [t for t in filtered_tickets if t.status == "IN_PROGRESS"]
    tickets_resolved = [t for t in filtered_tickets if t.status == "RESOLVED"]
    tickets_closed = [t for t in filtered_tickets if t.status == "CLOSED"]

    col_k_new, col_k_prog, col_k_res, col_k_close = st.columns(4)

    # -------------------------------------------------------------
    # CỘT 1: TIẾP NHẬN MỚI (NEW)
    # -------------------------------------------------------------
    with col_k_new:
        st.markdown(render_kanban_column_header("1. Tiếp nhận mới", len(tickets_new), color="#EF4444", icon="📥"), unsafe_allow_html=True)
        if not tickets_new:
            st.markdown("""
            <div style="background: rgba(15, 23, 42, 0.4); border: 1px dashed rgba(255, 255, 255, 0.1); border-radius: 12px; padding: 24px; text-align: center; color: #94A3B8; font-size: 0.85rem;">
                Không có sự cố mới nào cần tiếp nhận
            </div>
            """, unsafe_allow_html=True)
        else:
            for t in tickets_new:
                ent = extract_ticket_entities(t.description)
                sla_args = _format_sla_badge_args(t)
                time_str = t.created_at.strftime("%d/%m %H:%M") if t.created_at else ""
                st.markdown(render_kanban_ticket_card(
                    ticket_id=t.id,
                    ticket_type=t.ticket_type,
                    priority=t.priority,
                    description=t.description,
                    action_plan=t.recommendation_action,
                    assigned_dept=t.assigned_department,
                    created_at_str=time_str,
                    room_code=ent["room_code"],
                    device_type=ent["device_type"],
                    sla_status=sla_args["sla_status"],
                    sla_detail=sla_args["sla_detail"],
                ), unsafe_allow_html=True)

                # Nút hành động chuyển trạng thái nhanh
                col_btn_mv, col_btn_log = st.columns([1.5, 1])
                with col_btn_mv:
                    if st.button(f"Tiếp nhận ➔ ⚙️", key=f"btn_prog_{t.id}", use_container_width=True):
                        try:
                            with get_db_session() as db:
                                update_ticket_status(db, t.id, "IN_PROGRESS", note="Kỹ thuật viên đã tiếp nhận và đang tiến hành kiểm tra thực tế.")
                            st.rerun()
                        except Exception as e:
                            st.error(f"Lỗi: {e}")
                with col_btn_log:
                    with st.popover("📜 Nhật ký"):
                        st.markdown(f"**Lịch sử xử lý #{t.id:04d}:**")
                        if t.logs:
                            for log in reversed(t.logs):
                                log_time = log.changed_at.strftime("%d/%m/%Y %H:%M") if log.changed_at else ""
                                st.caption(f"• `{log_time}`: **{log.previous_status} ➔ {log.new_status}**\n_{log.note}_")
                        else:
                            st.caption("Chưa có lịch sử cập nhật.")

    # -------------------------------------------------------------
    # CỘT 2: ĐANG XỬ LÝ (IN_PROGRESS)
    # -------------------------------------------------------------
    with col_k_prog:
        st.markdown(render_kanban_column_header("2. Đang xử lý / Kiểm tra", len(tickets_in_progress), color="#06B6D4", icon="⚙️"), unsafe_allow_html=True)
        if not tickets_in_progress:
            st.markdown("""
            <div style="background: rgba(15, 23, 42, 0.4); border: 1px dashed rgba(255, 255, 255, 0.1); border-radius: 12px; padding: 24px; text-align: center; color: #94A3B8; font-size: 0.85rem;">
                Không có sự cố nào đang trong quá trình xử lý
            </div>
            """, unsafe_allow_html=True)
        else:
            for t in tickets_in_progress:
                ent = extract_ticket_entities(t.description)
                sla_args = _format_sla_badge_args(t)
                time_str = t.created_at.strftime("%d/%m %H:%M") if t.created_at else ""
                st.markdown(render_kanban_ticket_card(
                    ticket_id=t.id,
                    ticket_type=t.ticket_type,
                    priority=t.priority,
                    description=t.description,
                    action_plan=t.recommendation_action,
                    assigned_dept=t.assigned_department,
                    created_at_str=time_str,
                    room_code=ent["room_code"],
                    device_type=ent["device_type"],
                    sla_status=sla_args["sla_status"],
                    sla_detail=sla_args["sla_detail"],
                ), unsafe_allow_html=True)

                col_btn_res, col_btn_back, col_btn_log = st.columns([1.4, 0.8, 0.8])
                with col_btn_res:
                    if st.button(f"Khắc phục ➔ ✅", key=f"btn_res_{t.id}", use_container_width=True):
                        try:
                            with get_db_session() as db:
                                update_ticket_status(db, t.id, "RESOLVED", note="Đã sửa chữa / thay thế linh kiện thành công.")
                            st.rerun()
                        except Exception as e:
                            st.error(f"Lỗi: {e}")
                with col_btn_back:
                    if st.button("↩️", key=f"btn_back_new_{t.id}", help="Trả lại trạng thái Mới"):
                        try:
                            with get_db_session() as db:
                                update_ticket_status(db, t.id, "NEW", note="Hoãn kiểm tra, trả lại trạng thái chờ tiếp nhận.")
                            st.rerun()
                        except Exception as e:
                            st.error(f"Lỗi: {e}")
                with col_btn_log:
                    with st.popover("📜"):
                        st.markdown(f"**Lịch sử xử lý #{t.id:04d}:**")
                        if t.logs:
                            for log in reversed(t.logs):
                                log_time = log.changed_at.strftime("%d/%m/%Y %H:%M") if log.changed_at else ""
                                st.caption(f"• `{log_time}`: **{log.previous_status} ➔ {log.new_status}**\n_{log.note}_")
                        else:
                            st.caption("Chưa có lịch sử cập nhật.")

    # -------------------------------------------------------------
    # CỘT 3: ĐÃ GIẢI QUYẾT (RESOLVED)
    # -------------------------------------------------------------
    with col_k_res:
        st.markdown(render_kanban_column_header("3. Đã khắc phục", len(tickets_resolved), color="#6366F1", icon="✅"), unsafe_allow_html=True)
        if not tickets_resolved:
            st.markdown("""
            <div style="background: rgba(15, 23, 42, 0.4); border: 1px dashed rgba(255, 255, 255, 0.1); border-radius: 12px; padding: 24px; text-align: center; color: #94A3B8; font-size: 0.85rem;">
                Không có sự cố nào đang chờ nghiệm thu
            </div>
            """, unsafe_allow_html=True)
        else:
            for t in tickets_resolved:
                ent = extract_ticket_entities(t.description)
                time_str = t.resolved_at.strftime("%d/%m %H:%M") if t.resolved_at else (t.created_at.strftime("%d/%m %H:%M") if t.created_at else "")
                st.markdown(render_kanban_ticket_card(
                    ticket_id=t.id,
                    ticket_type=t.ticket_type,
                    priority=t.priority,
                    description=t.description,
                    action_plan=t.recommendation_action,
                    assigned_dept=t.assigned_department,
                    created_at_str=f"Xong: {time_str}",
                    room_code=ent["room_code"],
                    device_type=ent["device_type"],
                ), unsafe_allow_html=True)

                col_btn_cls, col_btn_reop, col_btn_log = st.columns([1.4, 0.8, 0.8])
                with col_btn_cls:
                    if st.button(f"Đóng phiếu ➔ 🏁", key=f"btn_cls_{t.id}", use_container_width=True):
                        try:
                            with get_db_session() as db:
                                update_ticket_status(db, t.id, "CLOSED", note="Nghiệm thu đạt yêu cầu, chính thức đóng phiếu sự cố.")
                            st.rerun()
                        except Exception as e:
                            st.error(f"Lỗi: {e}")
                with col_btn_reop:
                    if st.button("↩️", key=f"btn_reopen_{t.id}", help="Kiểm tra lại nếu sự cố tái diễn"):
                        try:
                            with get_db_session() as db:
                                update_ticket_status(db, t.id, "IN_PROGRESS", note="Sự cố chưa triệt để, mở lại quy trình kiểm tra.")
                            st.rerun()
                        except Exception as e:
                            st.error(f"Lỗi: {e}")
                with col_btn_log:
                    with st.popover("📜"):
                        st.markdown(f"**Lịch sử xử lý #{t.id:04d}:**")
                        if t.logs:
                            for log in reversed(t.logs):
                                log_time = log.changed_at.strftime("%d/%m/%Y %H:%M") if log.changed_at else ""
                                st.caption(f"• `{log_time}`: **{log.previous_status} ➔ {log.new_status}**\n_{log.note}_")
                        else:
                            st.caption("Chưa có lịch sử cập nhật.")

    # -------------------------------------------------------------
    # CỘT 4: ĐÃ HOÀN TẤT & ĐÓNG PHIẾU (CLOSED)
    # -------------------------------------------------------------
    with col_k_close:
        st.markdown(render_kanban_column_header("4. Đã hoàn tất", len(tickets_closed), color="#10B981", icon="🏁"), unsafe_allow_html=True)
        if not tickets_closed:
            st.markdown("""
            <div style="background: rgba(15, 23, 42, 0.4); border: 1px dashed rgba(255, 255, 255, 0.1); border-radius: 12px; padding: 24px; text-align: center; color: #94A3B8; font-size: 0.85rem;">
                Chưa có phiếu nào được lưu trữ hoàn tất
            </div>
            """, unsafe_allow_html=True)
        else:
            for t in tickets_closed:
                ent = extract_ticket_entities(t.description)
                time_str = t.resolved_at.strftime("%d/%m %H:%M") if t.resolved_at else (t.created_at.strftime("%d/%m %H:%M") if t.created_at else "")
                st.markdown(render_kanban_ticket_card(
                    ticket_id=t.id,
                    ticket_type=t.ticket_type,
                    priority=t.priority,
                    description=t.description,
                    action_plan=t.recommendation_action,
                    assigned_dept=t.assigned_department,
                    created_at_str=f"Đóng: {time_str}",
                    room_code=ent["room_code"],
                    device_type=ent["device_type"],
                ), unsafe_allow_html=True)

                col_btn_arch, col_btn_log = st.columns([2, 1])
                with col_btn_arch:
                    st.caption("🔒 Đã lưu trữ hồ sơ")
                with col_btn_log:
                    with st.popover("📜"):
                        st.markdown(f"**Lịch sử xử lý #{t.id:04d}:**")
                        if t.logs:
                            for log in reversed(t.logs):
                                log_time = log.changed_at.strftime("%d/%m/%Y %H:%M") if log.changed_at else ""
                                st.caption(f"• `{log_time}`: **{log.previous_status} ➔ {log.new_status}**\n_{log.note}_")
                        else:
                            st.caption("Chưa có lịch sử cập nhật.")
