"""
Bộ kiểm thử đơn vị cho hệ thống Design Tokens và Shared UI Components phong cách Liquid Glass.
Xác thực sự tồn tại của CSS, cấu trúc tokens, tỷ lệ tương phản WCAG AA và tính toàn vẹn của các thành phần giao diện.
"""

import pytest
from src.ui.theme import (
    DESIGN_TOKENS,
    get_liquid_glass_css,
    calculate_contrast_ratio,
    calculate_relative_luminance,
)
from src.ui.components import (
    render_header,
    render_kpi_card,
    render_sentiment_badge,
    render_topic_badge,
    render_urgent_alert,
    render_aspect_card,
    render_recommendation_card,
)


def test_liquid_glass_css_content():
    """Kiểm tra tệp liquid_glass.css tồn tại và chứa đầy đủ các tokens cốt lõi."""
    css = get_liquid_glass_css()
    assert len(css) > 500
    assert "--lg-canvas-bg" in css
    assert "--lg-glass-card" in css
    assert "backdrop-filter" in css
    assert "blur(18px)" in css
    assert "--lg-touch-min-height: 44px" in css
    assert ".liquid-glass-card" in css
    assert ".liquid-metric-card" in css
    assert ".liquid-urgent-banner" in css


def test_design_tokens_structure():
    """Kiểm tra cấu trúc từ điển DESIGN_TOKENS chuẩn hóa."""
    assert "colors" in DESIGN_TOKENS
    assert "blur" in DESIGN_TOKENS
    assert "borders" in DESIGN_TOKENS
    assert "shadows" in DESIGN_TOKENS
    assert "radii" in DESIGN_TOKENS
    assert "accessibility" in DESIGN_TOKENS

    colors = DESIGN_TOKENS["colors"]
    assert colors["canvas_bg"] == "#0B0F19"
    assert colors["accent_cyan"] == "#06B6D4"
    assert colors["sentiment_pos"] == "#10B981"
    assert colors["sentiment_neg"] == "#EF4444"


def test_wcag_contrast_ratios():
    """Kiểm tra tỷ lệ tương phản quang học (Contrast Ratio) theo chuẩn WCAG AA (>= 4.5:1)."""
    bg_canvas = DESIGN_TOKENS["colors"]["canvas_bg"]  # #0B0F19
    text_high = DESIGN_TOKENS["colors"]["text_high"]  # #F8FAFC
    text_med = DESIGN_TOKENS["colors"]["text_med"]    # #94A3B8

    ratio_high = calculate_contrast_ratio(text_high, bg_canvas)
    assert ratio_high >= 10.0, f"Tương phản chữ chính phải cao, thực tế: {ratio_high}:1"

    ratio_med = calculate_contrast_ratio(text_med, bg_canvas)
    assert ratio_med >= 4.5, f"Tương phản chữ phụ phải đạt tối thiểu 4.5:1, thực tế: {ratio_med}:1"


def test_render_header_component():
    """Kiểm tra render thành phần Header thương hiệu."""
    html = render_header("🎓 Tiêu đề Thử nghiệm", "Phụ đề mô tả hệ thống")
    assert "main-title" in html
    assert "sub-title" in html
    assert "🎓 Tiêu đề Thử nghiệm" in html
    assert "Phụ đề mô tả hệ thống" in html


def test_render_kpi_card_component():
    """Kiểm tra render thẻ chỉ số lơ lửng."""
    html = render_kpi_card(
        title="Tổng lượt phản hồi",
        value="16,175",
        subtext="+12% so với kỳ trước",
        color="#06B6D4",
        icon="📈",
    )
    assert "liquid-metric-card" in html
    assert "Tổng lượt phản hồi" in html
    assert "16,175" in html
    assert "+12% so với kỳ trước" in html


def test_render_sentiment_badges():
    """Kiểm tra render các huy hiệu Cảm xúc (Tích cực, Tiêu cực, Trung lập)."""
    pos_html = render_sentiment_badge(2, "Tích cực", 0.954)
    assert "liquid-badge-pos" in pos_html
    assert "🌟 Tích cực (95.4%)" in pos_html

    neg_html = render_sentiment_badge(0, "Tiêu cực", 0.882)
    assert "liquid-badge-neg" in neg_html
    assert "🛑 Tiêu cực (88.2%)" in neg_html

    neu_html = render_sentiment_badge(1, "Trung lập", 0.701)
    assert "liquid-badge-neu" in neu_html
    assert "⚖️ Trung lập (70.1%)" in neu_html


def test_render_topic_badges():
    """Kiểm tra render các huy hiệu Chủ đề."""
    gv_html = render_topic_badge(0, "Giảng viên", 0.92)
    assert "liquid-badge-topic" in gv_html
    assert "👨‍🏫 Giảng viên" in gv_html

    csvc_html = render_topic_badge(2, "Cơ sở vật chất", 0.89)
    assert "🏢 Cơ sở vật chất" in csvc_html


def test_render_urgent_alert():
    """Kiểm tra render cảnh báo bức xúc khẩn cấp."""
    html = render_urgent_alert("Máy chiếu phòng B102 hỏng bóng đèn", incident_id=101)
    assert "liquid-urgent-banner" in html
    assert "Máy chiếu phòng B102 hỏng bóng đèn" in html
    assert "#101" in html


def test_render_aspect_and_recommendation_cards():
    """Kiểm tra render thẻ phân tách đa khía cạnh và thẻ gợi ý hành động."""
    aspect_html = render_aspect_card(
        clause_text="Thầy cô giảng dạy rất dễ hiểu",
        topic_label="Giảng viên",
        sentiment_label="Tích cực",
        confidence=0.96,
        is_urgent=False,
    )
    assert "liquid-aspect-box" in aspect_html
    assert "Thầy cô giảng dạy rất dễ hiểu" in aspect_html

    rec_html = render_recommendation_card(
        title="Bảo trì máy chiếu",
        action_text="Thay bóng đèn máy chiếu phòng B102 trong vòng 24h",
        assigned_dept="Phòng Quản trị Thiết bị",
        priority="HIGH",
    )
    assert "liquid-recommendation-card" in rec_html
    assert "Thay bóng đèn máy chiếu phòng B102" in rec_html
    assert "Phòng Quản trị Thiết bị" in rec_html
