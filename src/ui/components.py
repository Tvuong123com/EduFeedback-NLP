"""
Module cung cấp các thành phần giao diện tái sử dụng (Shared UI Components)
được thiết kế theo kiến trúc Aurora Bento Liquid Glass v3.0 (WCAG AA >= 4.5:1, Touch Target >= 44px).
"""

from typing import Optional, List, Dict, Any

# Bộ icon SVG sắc nét chuẩn Lucide/Heroicons phục vụ Bento Header
SVG_ICONS: Dict[str, str] = {
    "voice": '<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/><path d="M8 10h.01"/><path d="M12 10h.01"/><path d="M16 10h.01"/></svg>',
    "dashboard": '<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="7" height="9" rx="1"/><rect x="14" y="3" width="7" height="5" rx="1"/><rect x="14" y="12" width="7" height="9" rx="1"/><rect x="3" y="16" width="7" height="5" rx="1"/></svg>',
    "lecturer": '<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M22 10v6M2 10l10-5 10 5-10 5z"/><path d="M6 12v5c3 3 9 3 12 0v-5"/></svg>',
    "incident": '<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"/><line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/></svg>',
    "data": '<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><ellipse cx="12" cy="5" rx="9" ry="3"/><path d="M21 12c0 1.66-4 3-9 3s-9-1.34-9-3"/><path d="M3 5v14c0 1.66 4 3 9 3s9-1.34 9-3V5"/></svg>',
    "pulse": '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="#10B981" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><polyline points="22 12 18 12 15 21 9 3 6 12 2 12"/></svg>',
}


def render_header(
    title: str = "🎓 EduFeedback AI",
    subtitle: str = "Nền tảng Quản trị Trải nghiệm Giáo dục & Phân tích Phản hồi Thông minh",
) -> str:
    """Tạo mã HTML cho thanh tiêu đề thương hiệu cao cấp."""
    return f"""
    <div style="margin-bottom: 18px;">
        <div class="main-title">{title}</div>
        <div class="sub-title">{subtitle}</div>
    </div>
    """


def render_top_command_bar(
    workspace_name: str,
    scope_label: str = "Toàn trường",
    semester_label: str = "HK1-2026-2027",
    total_db_feedbacks: int = 0,
    open_tickets: int = 0,
    sla_rate: float = 100.0,
) -> str:
    """Thanh trạng thái điều hành gọn gàng trên đỉnh không gian làm việc (Aurora Command Ribbon)."""
    sla_color = "#10B981" if sla_rate >= 85 else ("#F59E0B" if sla_rate >= 65 else "#EF4444")
    ticket_color = "#EF4444" if open_tickets > 0 else "#10B981"
    return f"""
    <div class="aurora-command-bar">
        <div style="display: flex; align-items: center; gap: 12px; flex-wrap: wrap;">
            <span style="display: inline-flex; align-items: center; gap: 7px; background: rgba(6, 182, 212, 0.16); border: 1px solid rgba(56, 189, 248, 0.45); color: #38BDF8; padding: 5px 12px; border-radius: 9999px; font-size: 0.78rem; font-weight: 800; letter-spacing: 0.03em;">
                {SVG_ICONS["pulse"]}
                <span>EDUFEEDBACK v3.0</span>
            </span>
            <span style="color: #F8FAFC; font-weight: 700; font-size: 0.96rem;">{workspace_name}</span>
            <span style="color: #64748B;">•</span>
            <span style="color: #94A3B8; font-size: 0.85rem;">Phạm vi: <strong style="color: #E2E8F0;">{scope_label}</strong> ({semester_label})</span>
        </div>
        <div style="display: flex; align-items: center; gap: 8px; flex-wrap: wrap;">
            <div class="command-pill">
                <span style="color: #94A3B8;">Bản ghi DB:</span>
                <span class="command-pill-mono" style="color: #38BDF8;">{total_db_feedbacks:,}</span>
            </div>
            <div class="command-pill">
                <span style="color: #94A3B8;">Phiếu đang mở:</span>
                <span class="command-pill-mono" style="color: {ticket_color};">{open_tickets:,}</span>
            </div>
            <div class="command-pill">
                <span style="color: #94A3B8;">Tuân thủ SLA:</span>
                <span class="command-pill-mono" style="color: {sla_color};">{sla_rate:.0f}%</span>
            </div>
        </div>
    </div>
    """


def render_section_banner(
    title: str,
    subtitle: str,
    badge_text: str = "AI Engine Ready",
    icon_key: str = "voice",
) -> str:
    """Tiêu đề phân hệ chuẩn Bento Grid kèm vector SVG icon."""
    svg_html = SVG_ICONS.get(icon_key, SVG_ICONS["voice"])
    return f"""
    <div class="bento-section-header">
        <div style="display: flex; align-items: flex-start; gap: 16px; max-width: 78%;">
            <div class="bento-icon-box">{svg_html}</div>
            <div>
                <div style="font-size: 1.35rem; font-weight: 800; color: #F8FAFC; letter-spacing: -0.02em; line-height: 1.25;">{title}</div>
                <div style="font-size: 0.9rem; color: #94A3B8; margin-top: 5px; line-height: 1.55;">{subtitle}</div>
            </div>
        </div>
        <div>
            <span style="background: rgba(6, 182, 212, 0.16); border: 1px solid rgba(56, 189, 248, 0.45); color: #38BDF8; padding: 6px 14px; border-radius: 9999px; font-size: 0.78rem; font-weight: 700; display: inline-flex; align-items: center; gap: 6px;">
                ● {badge_text}
            </span>
        </div>
    </div>
    """


def render_kpi_card(
    title: str,
    value: str,
    subtext: str = "",
    color: str = "#06B6D4",
    icon: str = "📊",
) -> str:
    """Tạo mã HTML cho thẻ chỉ số lơ lửng (Floating Metric Card)."""
    subtext_html = f'<div style="font-size: 0.83rem; color: #94A3B8; margin-top: 4px; line-height: 1.4;">{subtext}</div>' if subtext else ""
    return (
        f'<div class="liquid-metric-card">'
        f'<div style="display: flex; justify-content: space-between; align-items: center; color: #94A3B8; font-size: 0.82rem; font-weight: 600; text-transform: uppercase; letter-spacing: 0.03em; gap: 6px;">'
        f'<span>{title}</span><span style="font-size: 1.05rem; flex-shrink: 0;">{icon}</span>'
        f'</div>'
        f'<div class="liquid-metric-val" style="color: {color};">{value}</div>'
        f'{subtext_html}'
        f'</div>'
    )


def render_executive_kpi_card(
    title: str,
    value: str,
    subtext: str = "",
    color: str = "#06B6D4",
    icon: str = "📊",
    trend_badge: Optional[str] = None,
    trend_positive: bool = True,
) -> str:
    """Tạo mã HTML cho thẻ chỉ số điều hành cao cấp với huy hiệu xu hướng (không có dòng trống thụt lề tránh lỗi Markdown code block)."""
    trend_html = ""
    if trend_badge:
        badge_bg = "rgba(16, 185, 129, 0.18)" if trend_positive else "rgba(239, 68, 68, 0.18)"
        badge_color = "#10B981" if trend_positive else "#EF4444"
        badge_border = "1px solid rgba(16, 185, 129, 0.4)" if trend_positive else "1px solid rgba(239, 68, 68, 0.4)"
        trend_html = f'<span style="background: {badge_bg}; color: {badge_color}; border: {badge_border}; font-size: 0.72rem; font-weight: 700; padding: 2px 7px; border-radius: 10px; white-space: nowrap;">{trend_badge}</span>'

    subtext_html = f'<div style="font-size: 0.82rem; color: #94A3B8; margin-top: 6px; line-height: 1.45;">{subtext}</div>' if subtext else ""

    return (
        f'<div class="liquid-metric-card" style="text-align: left; position: relative; overflow: hidden;">'
        f'<div style="display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 4px; gap: 6px; flex-wrap: wrap;">'
        f'<span style="color: #94A3B8; font-size: 0.79rem; font-weight: 700; letter-spacing: 0.02em; line-height: 1.3;">{title}</span>'
        f'<div style="display: inline-flex; align-items: center; gap: 5px; flex-shrink: 0;">{trend_html}<span style="font-size: 1.05rem;">{icon}</span></div>'
        f'</div>'
        f'<div class="liquid-metric-val" style="color: {color}; text-shadow: 0 0 18px {color}30;">{value}</div>'
        f'{subtext_html}'
        f'</div>'
    )


def render_sentiment_badge(
    sentiment_id: int,
    sentiment_label: str,
    confidence: Optional[float] = None,
) -> str:
    """Tạo mã HTML cho huy hiệu Cảm xúc kính mờ."""
    conf_str = f" ({confidence*100:.1f}%)" if confidence is not None else ""
    if sentiment_id == 2:
        return f'<div class="liquid-badge-pos">🌟 {sentiment_label}{conf_str}</div>'
    elif sentiment_id == 0:
        return f'<div class="liquid-badge-neg">🛑 {sentiment_label}{conf_str}</div>'
    else:
        return f'<div class="liquid-badge-neu">⚖️ {sentiment_label}{conf_str}</div>'


def render_topic_badge(
    topic_id: int,
    topic_label: str,
    confidence: Optional[float] = None,
) -> str:
    """Tạo mã HTML cho huy hiệu Chủ đề kính mờ."""
    icons = {0: "👨‍🏫", 1: "📚", 2: "🏢", 3: "🔍"}
    icon = icons.get(topic_id, "📌")
    conf_str = f" ({confidence*100:.1f}%)" if confidence is not None else ""
    return f'<div class="liquid-badge-topic">{icon} {topic_label}{conf_str}</div>'


def render_urgent_alert(reason: str, incident_id: Optional[int] = None) -> str:
    """Tạo mã HTML cho biểu ngữ cảnh báo bức xúc khẩn cấp."""
    ticket_info = f"<br><small style='color: #FCA5A5;'>Mã phiếu kỹ thuật kích hoạt: #{incident_id}</small>" if incident_id else ""
    return f"""
    <div class="liquid-urgent-banner">
        <div style="display: flex; align-items: center; gap: 8px; font-size: 1.05rem; font-weight: 700; color: #FCA5A5; margin-bottom: 6px;">
            <span>🚨</span>
            <span>CẢNH BÁO BỨC XÚC CẦN XỬ LÝ GẤP:</span>
        </div>
        <div>{reason}{ticket_info}</div>
    </div>
    """


def render_aspect_card(
    clause_text: str,
    topic_label: str,
    sentiment_label: str,
    confidence: float,
    is_urgent: bool = False,
) -> str:
    """Tạo mã HTML cho thẻ khía cạnh chi tiết phân rã từ câu phức."""
    sent_color = "#10B981" if sentiment_label == "Tích cực" else ("#EF4444" if sentiment_label == "Tiêu cực" else "#F59E0B")
    border_style = "border-left: 4px solid #EF4444;" if is_urgent else "border-left: 4px solid #06B6D4;"
    urgent_tag = '<span style="background: rgba(239,68,68,0.25); color: #EF4444; padding: 2px 8px; border-radius: 12px; font-size: 0.75rem; font-weight: 700; margin-left: 8px;">🚨 Khẩn cấp</span>' if is_urgent else ""

    return f"""
    <div class="liquid-aspect-box" style="{border_style}">
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px; flex-wrap: wrap; gap: 8px;">
            <span style="font-weight: 700; color: #38BDF8; font-size: 0.9rem;">📌 Chủ đề: {topic_label}</span>
            <span style="font-weight: 700; color: {sent_color}; font-size: 0.9rem;">{sentiment_label} ({confidence*100:.1f}%){urgent_tag}</span>
        </div>
        <div style="color: #F8FAFC; font-size: 0.95rem; font-style: italic;">"{clause_text}"</div>
    </div>
    """


def render_recommendation_card(
    title: str,
    action_text: str,
    assigned_dept: str = "Phòng Quản trị Thiết bị",
    priority: str = "HIGH",
) -> str:
    """Tạo mã HTML cho thẻ khuyến nghị hành động cải tiến từ AI."""
    priority_colors = {"LOW": "#10B981", "MEDIUM": "#F59E0B", "HIGH": "#EF4444", "URGENT": "#DC2626"}
    p_color = priority_colors.get(priority.upper(), "#06B6D4")

    return f"""
    <div class="liquid-recommendation-card">
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px; flex-wrap: wrap; gap: 8px;">
            <span style="font-weight: 800; color: #38BDF8; font-size: 0.98rem;">💡 KHUYẾN NGHỊ HÀNH ĐỘNG ({title}):</span>
            <span style="background: {p_color}22; color: {p_color}; border: 1px solid {p_color}66; padding: 2px 10px; border-radius: 14px; font-size: 0.78rem; font-weight: 700;">Ưu tiên: {priority}</span>
        </div>
        <div style="color: #F8FAFC; font-size: 0.94rem; line-height: 1.6; margin-bottom: 6px;">{action_text}</div>
        <div style="color: #94A3B8; font-size: 0.82rem;">Đơn vị phụ trách tiếp nhận: <strong style="color: #E2E8F0;">{assigned_dept}</strong></div>
    </div>
    """


def render_keyword_chips(
    sent_keywords: List[Dict[str, Any]],
    topic_keywords: List[Dict[str, Any]],
) -> str:
    """Hiển thị các từ khóa/cụm từ đóng góp trọng số TF-IDF x SVM cao nhất (Explainable AI)."""
    if not sent_keywords and not topic_keywords:
        return ""

    def _build_chips(items: List[Dict[str, Any]], accent: str) -> str:
        if not items:
            return '<span style="color: #64748B; font-size: 0.84rem;">Chưa phát hiện cụm từ đặc trưng nổi bật</span>'
        chips = []
        for it in items:
            term = it.get("term", "")
            imp = float(it.get("impact", it.get("tfidf", 0.0)))
            chips.append(
                f'<span class="xai-chip" style="border-color: {accent}55;">'
                f'<span>{term}</span>'
                f'<span class="xai-chip-score" style="color: {accent};">+{imp:.2f}</span>'
                f'</span>'
            )
        return "".join(chips)

    return f"""
    <div class="bento-panel" style="padding: 16px 20px; margin-top: 14px;">
        <div style="font-size: 0.88rem; font-weight: 700; color: #E2E8F0; margin-bottom: 10px;">
            🔬 Giải thích Quyết định AI (TF-IDF × LinearSVC Feature Attribution)
        </div>
        <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); gap: 14px;">
            <div>
                <div style="font-size: 0.78rem; color: #94A3B8; text-transform: uppercase; font-weight: 700;">Từ khóa định hình Cảm xúc</div>
                <div class="xai-chip-row">{_build_chips(sent_keywords, "#10B981")}</div>
            </div>
            <div>
                <div style="font-size: 0.78rem; color: #94A3B8; text-transform: uppercase; font-weight: 700;">Từ khóa định hình Chủ đề</div>
                <div class="xai-chip-row">{_build_chips(topic_keywords, "#38BDF8")}</div>
            </div>
        </div>
    </div>
    """


def render_triage_badge(triage: Dict[str, Any]) -> str:
    """Hiển thị điểm chất lượng thông tin phản hồi & trạng thái phân luồng hậu kiểm ĐBCL."""
    q_status = triage.get("quality_status", "VALID")
    q_score = int(triage.get("quality_score", 80))
    reason = triage.get("review_reason", "")

    if q_status == "VALID":
        color = "#10B981"
        label = "Phản hồi cụ thể • Đủ điều kiện tự động hóa"
    elif q_status == "LOW_CONFIDENCE_REVIEW":
        color = "#F59E0B"
        label = "Độ tin cậy biên • Đưa vào hàng đợi hậu kiểm ĐBCL"
    else:
        color = "#EF4444"
        label = "Ngữ cảnh quá ngắn • Khuyến nghị bổ sung chi tiết"

    reason_html = f'<div style="color: #CBD5E1; font-size: 0.83rem; margin-top: 4px;">{reason}</div>' if reason else ""
    return (
        f'<div style="background: rgba(15, 23, 42, 0.72); border: 1px solid {color}44; border-radius: 12px; padding: 12px 16px; margin-top: 12px; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 10px;">'
        f'<div><div style="font-size: 0.85rem; font-weight: 700; color: {color};">🛡️ Kiểm định Chất lượng Phản hồi: {label}</div>{reason_html}</div>'
        f'<div style="background: {color}1F; border: 1px solid {color}55; border-radius: 10px; padding: 6px 12px; text-align: center;">'
        f'<div style="font-size: 0.7rem; color: #94A3B8; font-weight: 600;">ĐIỂM ĐÓNG GÓP</div>'
        f'<div style="font-family: var(--lg-font-mono); font-size: 1.05rem; font-weight: 800; color: {color};">{q_score}/100</div>'
        f'</div></div>'
    )


def render_lifecycle_stepper(current_status: str = "NEW") -> str:
    """Thanh tiến trình 4 bước minh bạch cho sinh viên tra cứu trạng thái xử lý ý kiến."""
    stages = [
        ("NEW", "1. Đã tiếp nhận", "Ghi nhận & phân loại AI"),
        ("IN_PROGRESS", "2. Đang xử lý", "Đơn vị kiểm tra thực tế"),
        ("RESOLVED", "3. Đã khắc phục", "Hoàn tất sửa chữa / điều chỉnh"),
        ("CLOSED", "4. Nghiệm thu", "Đóng hồ sơ & công khai"),
    ]
    order_map = {"NONE": 0, "NEW": 0, "IN_PROGRESS": 1, "RESOLVED": 2, "CLOSED": 3}
    curr_idx = order_map.get(current_status.upper(), 0)

    steps_html = []
    for idx, (_, title, desc) in enumerate(stages):
        if idx < curr_idx or current_status.upper() == "CLOSED":
            cls = "lifecycle-step done"
            dot = "✅"
            t_col = "#10B981"
        elif idx == curr_idx:
            cls = "lifecycle-step active"
            dot = "🔵"
            t_col = "#38BDF8"
        else:
            cls = "lifecycle-step"
            dot = "⚪"
            t_col = "#94A3B8"

        steps_html.append(f"""
        <div class="{cls}">
            <div style="font-size: 0.88rem; font-weight: 700; color: {t_col};">{dot} {title}</div>
            <div style="font-size: 0.76rem; color: #94A3B8; margin-top: 3px;">{desc}</div>
        </div>
        """)

    return f'<div class="lifecycle-stepper">{"".join(steps_html)}</div>'


def render_kanban_column_header(
    title: str,
    count: int,
    color: str = "#EF4444",
    icon: str = "📥",
) -> str:
    """Tạo mã HTML cho tiêu đề cột Kanban phong cách Liquid Glass."""
    return f"""
    <div style="background: rgba(15, 23, 42, 0.80); border: 1px solid rgba(255, 255, 255, 0.12); border-top: 3px solid {color}; border-radius: 12px; padding: 12px 16px; margin-bottom: 12px; display: flex; justify-content: space-between; align-items: center; box-shadow: 0 4px 16px rgba(0,0,0,0.22);">
        <div style="display: flex; align-items: center; gap: 8px; font-weight: 700; color: #F8FAFC; font-size: 0.92rem;">
            <span>{icon}</span>
            <span>{title}</span>
        </div>
        <span style="font-family: var(--lg-font-mono); background: {color}26; color: {color}; border: 1px solid {color}66; padding: 2px 10px; border-radius: 9999px; font-size: 0.8rem; font-weight: 800;">{count}</span>
    </div>
    """


def render_kanban_ticket_card(
    ticket_id: int,
    ticket_type: str,
    priority: str,
    description: str,
    action_plan: str,
    assigned_dept: str = "Phòng Quản trị Thiết bị",
    created_at_str: str = "",
    room_code: Optional[str] = None,
    device_type: Optional[str] = None,
    sla_status: Optional[str] = None,
    sla_detail: Optional[str] = None,
) -> str:
    """Tạo mã HTML cho thẻ sự cố Kanban Liquid Glass với viền lân tinh và đồng hồ cảnh báo SLA."""
    priority_colors = {
        "URGENT": "#EF4444",
        "HIGH": "#F97316",
        "MEDIUM": "#F59E0B",
        "LOW": "#10B981",
    }
    p_color = priority_colors.get(priority.upper(), "#06B6D4")
    sla_map = {
        "URGENT": "SLA 4-8h",
        "HIGH": "SLA 24h",
        "MEDIUM": "SLA 3-5 ngày",
        "LOW": "SLA Định kỳ",
    }
    sla_text = sla_map.get(priority.upper(), "SLA 24h")

    badges_html = []
    if room_code:
        badges_html.append(f'<span style="background: rgba(56, 189, 248, 0.18); color: #38BDF8; border: 1px solid rgba(56, 189, 248, 0.35); padding: 2px 8px; border-radius: 6px; font-size: 0.74rem; font-weight: 700;">📍 {room_code}</span>')
    if device_type:
        badges_html.append(f'<span style="background: rgba(168, 85, 247, 0.18); color: #C084FC; border: 1px solid rgba(168, 85, 247, 0.35); padding: 2px 8px; border-radius: 6px; font-size: 0.74rem; font-weight: 700;">⚙️ {device_type}</span>')

    if sla_status == "BREACHED":
        badges_html.append(f'<span style="background: rgba(239, 68, 68, 0.25); color: #FCA5A5; border: 1px solid rgba(239, 68, 68, 0.6); padding: 2px 8px; border-radius: 6px; font-size: 0.73rem; font-weight: 800;">⏰ QUÁ HẠN SLA {sla_detail or ""}</span>')
    elif sla_status == "AT_RISK":
        badges_html.append(f'<span style="background: rgba(245, 158, 11, 0.22); color: #FCD34D; border: 1px solid rgba(245, 158, 11, 0.5); padding: 2px 8px; border-radius: 6px; font-size: 0.73rem; font-weight: 700;">⏳ Sắp hết SLA {sla_detail or ""}</span>')
    elif sla_status == "ON_TRACK" and sla_detail:
        badges_html.append(f'<span style="background: rgba(16, 185, 129, 0.16); color: #6EE7B7; border: 1px solid rgba(16, 185, 129, 0.35); padding: 2px 8px; border-radius: 6px; font-size: 0.73rem; font-weight: 700;">⏱️ {sla_detail}</span>')

    badges_row = f'<div style="display: flex; gap: 6px; margin-bottom: 8px; flex-wrap: wrap;">{"".join(badges_html)}</div>' if badges_html else ""
    time_html = f'<div style="font-size: 0.74rem; color: #64748B;">{created_at_str}</div>' if created_at_str else ""

    return (
        f'<div class="liquid-glass-card" style="margin-bottom: 12px; padding: 14px 16px; border-left: 4px solid {p_color}; background: rgba(30, 41, 59, 0.72); box-shadow: 0 4px 20px rgba(0,0,0,0.25);">'
        f'<div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px; gap: 6px; flex-wrap: wrap;">'
        f'<span style="font-family: var(--lg-font-mono); font-weight: 800; color: #38BDF8; font-size: 0.84rem;">#TICK-{ticket_id:04d}</span>'
        f'<span style="background: {p_color}22; color: {p_color}; border: 1px solid {p_color}55; padding: 2px 8px; border-radius: 9999px; font-size: 0.73rem; font-weight: 700;">{priority} • {sla_text}</span>'
        f'</div>'
        f'{badges_row}'
        f'<div style="color: #F8FAFC; font-size: 0.89rem; font-weight: 500; line-height: 1.5; margin-bottom: 8px;">"{description}"</div>'
        f'<div style="background: rgba(15, 23, 42, 0.65); border-radius: 8px; padding: 8px 10px; font-size: 0.8rem; color: #CBD5E1; margin-bottom: 6px; line-height: 1.45;">'
        f'<strong style="color: #38BDF8;">💡 Đề xuất xử lý:</strong> {action_plan}'
        f'</div>'
        f'<div style="display: flex; justify-content: space-between; align-items: center; font-size: 0.75rem; color: #94A3B8; gap: 6px;">'
        f'<span>🏢 {assigned_dept}</span>{time_html}'
        f'</div>'
        f'</div>'
    )
