"""
Package src.ui - Liquid Glass Design System cho EduFeedback AI.
"""

from src.ui.theme import (
    DESIGN_TOKENS,
    get_liquid_glass_css,
    inject_liquid_glass_css,
    calculate_contrast_ratio,
    calculate_relative_luminance,
)
from src.ui.components import (
    render_header,
    render_top_command_bar,
    render_section_banner,
    render_kpi_card,
    render_executive_kpi_card,
    render_sentiment_badge,
    render_topic_badge,
    render_urgent_alert,
    render_aspect_card,
    render_recommendation_card,
    render_keyword_chips,
    render_triage_badge,
    render_lifecycle_stepper,
    render_kanban_column_header,
    render_kanban_ticket_card,
)
from src.ui.dashboard import (
    render_dashboard_tab,
    get_dashboard_data_from_db,
    get_dashboard_data_from_dataframe,
    create_glass_heatmap_figure,
    create_glass_sentiment_donut,
    create_glass_topic_bar,
    create_glass_semester_trends,
)
from src.ui.kanban import (
    render_kanban_tab,
    extract_ticket_entities,
    sync_urgent_feedbacks_to_tickets,
)
from src.ui.lecturer_portal import (
    render_lecturer_portal,
    fetch_academic_hierarchy,
    fetch_lecturer_feedbacks,
)
from src.ui.batch_view import render_batch_tab
from src.ui.export_view import render_export_tab
from src.ui.export_service import (
    generate_multi_sheet_excel,
    generate_executive_pdf_report,
    generate_utf8_sig_csv,
)

__all__ = [
    "DESIGN_TOKENS",
    "get_liquid_glass_css",
    "inject_liquid_glass_css",
    "calculate_contrast_ratio",
    "calculate_relative_luminance",
    "render_header",
    "render_top_command_bar",
    "render_section_banner",
    "render_kpi_card",
    "render_executive_kpi_card",
    "render_sentiment_badge",
    "render_topic_badge",
    "render_urgent_alert",
    "render_aspect_card",
    "render_recommendation_card",
    "render_keyword_chips",
    "render_triage_badge",
    "render_lifecycle_stepper",
    "render_kanban_column_header",
    "render_kanban_ticket_card",
    "render_dashboard_tab",
    "get_dashboard_data_from_db",
    "get_dashboard_data_from_dataframe",
    "create_glass_heatmap_figure",
    "create_glass_sentiment_donut",
    "create_glass_topic_bar",
    "create_glass_semester_trends",
    "render_kanban_tab",
    "extract_ticket_entities",
    "sync_urgent_feedbacks_to_tickets",
    "render_lecturer_portal",
    "fetch_academic_hierarchy",
    "fetch_lecturer_feedbacks",
    "render_batch_tab",
    "render_export_tab",
    "generate_multi_sheet_excel",
    "generate_executive_pdf_report",
    "generate_utf8_sig_csv",
]
