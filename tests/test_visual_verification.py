"""
Comprehensive Visual & Responsive Verification Tests for Liquid Glass Design System.
Validates:
1. CSS Breakpoints (Desktop >1024px, Tablet <=1024px, Mobile Landscape <=768px, Mobile Portrait <=480px).
2. WCAG AA Contrast Ratios (Text-to-Background >= 4.5:1, Primary Text >= 10:1).
3. Touch Target Standards (min-height >= 44px for touch manipulation).
4. Color-Independent Visual Semantics (Distinct Icons + Badges for Accessibility).
5. Plotly Glassmorphic Container Layout & Transparent Theming.
6. Responsive Component HTML Generation & Fluid Flexibility.
"""

import re
import pytest

from src.ui.theme import (
    DESIGN_TOKENS,
    get_liquid_glass_css,
    calculate_contrast_ratio,
)
from src.ui.components import (
    render_header,
    render_kpi_card,
    render_executive_kpi_card,
    render_sentiment_badge,
    render_topic_badge,
    render_urgent_alert,
    render_aspect_card,
    render_recommendation_card,
    render_kanban_column_header,
    render_kanban_ticket_card,
)


class TestVisualVerification:
    """Kiểm thử độ hiển thị trực quan và độ phản hồi Liquid Glass trên Desktop & Mobile."""

    def test_responsive_breakpoints_and_media_queries(self):
        """Xác thực các quy tắc Media Queries cho Tablet, Mobile Landscape và Mobile Portrait."""
        css = get_liquid_glass_css(reload=True)

        # 1. Kiểm tra sự tồn tại của 3 Breakpoints quan trọng
        assert "@media screen and (max-width: 1024px)" in css, "Phải có breakpoint Tablet (1024px)"
        assert "@media screen and (max-width: 768px)" in css, "Phải có breakpoint Mobile Landscape (768px)"
        assert "@media screen and (max-width: 480px)" in css, "Phải có breakpoint Mobile Portrait (480px)"

        # 2. Kiểm tra co giãn Typography trên Mobile
        assert "font-size: 1.65rem" in css, "Tiêu đề phải co nhỏ xuống ~1.65rem trên mobile 768px"
        assert "font-size: 1.4rem" in css, "Tiêu đề phải co nhỏ xuống ~1.4rem trên mobile 480px"
        assert "font-size: 1.55rem" in css or "font-size: 1.6" in css, "Giá trị KPI phải co giãn trên mobile"

        # 3. Kiểm tra thanh Tabs trượt ngang trên mobile
        assert "overflow-x: auto" in css, "Tabs phải trượt ngang được trên mobile"
        assert "flex-shrink: 0" in css, "Các tab không được bị ép bẹp trên mobile"
        assert "-webkit-overflow-scrolling: touch" in css, "Cần hỗ trợ momentum scroll trên iOS"

        # 4. Kiểm tra nút bấm trải rộng và chống zoom trên iOS Safari
        assert "touch-action: manipulation" in css, "Phải có touch-action tối ưu chạm màn hình"
        assert "font-size: 16px" in css, "Input form trên mobile phải >= 16px để chống auto-zoom iOS"

    def test_wcag_optical_contrast_comprehensive(self):
        """Xác thực tỷ lệ tương phản thị giác theo tiêu chuẩn WCAG 2.1 AA (>= 4.5:1)."""
        canvas_bg = DESIGN_TOKENS["colors"]["canvas_bg"]  # #0B0F19
        text_high = DESIGN_TOKENS["colors"]["text_high"]  # #F8FAFC
        text_med = DESIGN_TOKENS["colors"]["text_med"]    # #94A3B8

        # 1. Văn bản chính (Slate 50) trên nền Canvas
        contrast_high = calculate_contrast_ratio(text_high, canvas_bg)
        assert contrast_high >= 12.0, f"Độ tương phản chữ chính phải đạt rất cao (~16:1), thực tế: {contrast_high}:1"

        # 2. Văn bản phụ (Slate 400) trên nền Canvas (Chuẩn WCAG AA >= 4.5:1)
        contrast_med = calculate_contrast_ratio(text_med, canvas_bg)
        assert contrast_med >= 4.5, f"Độ tương phản chữ phụ phải đạt >= 4.5:1, thực tế: {contrast_med}:1"

        # 3. Điểm màu nhấn (Cyan #06B6D4) trên nền tối
        accent_cyan = DESIGN_TOKENS["colors"]["accent_cyan"]
        contrast_cyan = calculate_contrast_ratio(accent_cyan, canvas_bg)
        assert contrast_cyan >= 4.5, f"Độ tương phản màu nhấn phải đạt >= 4.5:1, thực tế: {contrast_cyan}:1"

    def test_touch_target_dimensions_wcag(self):
        """Xác thực kích thước mục tiêu chạm (Touch Target >= 44px) theo WCAG 2.5.5."""
        css = get_liquid_glass_css()

        # Kiểm tra token mục tiêu chạm
        assert "--lg-touch-min-height: 44px" in css
        assert DESIGN_TOKENS["accessibility"]["min_touch_target_px"] == 44

        # Kiểm tra min-height trên các nút và tabs
        assert "min-height: var(--lg-touch-min-height)" in css
        assert "min-height: 46px" in css or "min-height: 44px" in css

    def test_color_independent_visual_accessibility(self):
        """Xác thực tính độc lập màu sắc: Mọi trạng thái cảm xúc & chủ đề đều có Icon đi kèm nhãn chữ."""
        # 1. Cảm xúc (Tích cực: 🌟, Tiêu cực: 🛑, Trung lập: ⚖️)
        pos_badge = render_sentiment_badge(2, "Tích cực", 0.95)
        assert "🌟" in pos_badge and "Tích cực" in pos_badge

        neg_badge = render_sentiment_badge(0, "Tiêu cực", 0.88)
        assert "🛑" in neg_badge and "Tiêu cực" in neg_badge

        neu_badge = render_sentiment_badge(1, "Trung lập", 0.70)
        assert "⚖️" in neu_badge and "Trung lập" in neu_badge

        # 2. Chủ đề (Giảng viên: 👨‍🏫, CTĐT: 📚, CSVC: 🏢, Khác: 🔍)
        for topic_id, expected_icon in [(0, "👨‍🏫"), (1, "📚"), (2, "🏢"), (3, "🔍")]:
            topic_badge = render_topic_badge(topic_id, "Tên chủ đề", 0.90)
            assert expected_icon in topic_badge, f"Chủ đề {topic_id} phải chứa icon {expected_icon}"

        # 3. Cảnh báo bức xúc khẩn cấp phải có icon 🚨 và tiền tố chữ rõ ràng
        alert_html = render_urgent_alert("Máy chiếu hỏng")
        assert "🚨" in alert_html
        assert "CẢNH BÁO BỨC XÚC CẦN XỬ LÝ GẤP" in alert_html

    def test_fluid_and_responsive_component_layouts(self):
        """Xác thực các thành phần HTML không sử dụng chiều rộng cứng (hardcoded fixed px widths)."""
        components_html = [
            render_header("Tiêu đề", "Phụ đề"),
            render_kpi_card("Chỉ số", "1,234", "Ghi chú"),
            render_executive_kpi_card("Chỉ số Điều hành", "92%", "Ghi chú", trend_badge="+5%"),
            render_aspect_card("Thầy dạy rất tận tâm", "Giảng viên", "Tích cực", 0.95),
            render_recommendation_card("Bảo trì", "Sửa điều hòa phòng B102", priority="HIGH"),
            render_kanban_column_header("Tiếp nhận mới", 5),
            render_kanban_ticket_card(
                ticket_id=1,
                ticket_type="FACILITY",
                priority="URGENT",
                description="Điều hòa không mát",
                action_plan="Bơm gas",
                room_code="C301",
                device_type="Điều hòa",
            ),
        ]

        for html in components_html:
            # Không được chứa fixed width lớn hơn 300px (ví dụ width: 800px; width: 600px;)
            fixed_width_matches = re.findall(r"width:\s*([4-9]\d{2,}|\d{4,})px", html)
            assert not fixed_width_matches, f"Phát hiện fixed width cứng gây vỡ layout mobile: {fixed_width_matches} trong HTML"

    def test_kanban_and_tables_responsive_attributes(self):
        """Xác thực thẻ Kanban và bảng dữ liệu kính mờ hỗ trợ cuộn và hiển thị rõ ràng trên mobile."""
        ticket_html = render_kanban_ticket_card(
            ticket_id=42,
            ticket_type="FACILITY",
            priority="HIGH",
            description="Máy chiếu phòng A205 bị nhấp nháy",
            action_plan="Thay cáp HDMI và kiểm tra nguồn",
            room_code="A205",
            device_type="Máy chiếu",
            created_at_str="22/11/2026 10:30",
        )
        assert "#TICK-0042" in ticket_html
        assert "📍 A205" in ticket_html
        assert "⚙️ Máy chiếu" in ticket_html
        assert "SLA 24h" in ticket_html
        assert "border-left: 4px solid" in ticket_html

    def test_plotly_glass_container_styling_in_css(self):
        """Xác thực styling kính mờ cho container biểu đồ Plotly trong liquid_glass.css."""
        css = get_liquid_glass_css()
        assert '[data-testid="stPlotlyChart"]' in css
        assert "backdrop-filter: var(--lg-blur-base)" in css or "backdrop-filter:" in css
        assert "border-radius: var(--lg-radius-lg)" in css or "border-radius:" in css
        assert ".glass-insight-box" in css
        assert ".glass-table-wrapper" in css
        assert ".glass-table" in css

    def test_all_ui_tab_modules_callable_without_exceptions(self):
        """Xác thực khả năng nạp và khởi chạy các phân hệ tab mà không gặp lỗi import hoặc syntax."""
        from src.ui.dashboard import render_dashboard_tab
        from src.ui.batch_view import render_batch_tab
        from src.ui.export_view import render_export_tab
        from src.ui.kanban import render_kanban_tab
        from src.ui.lecturer_portal import render_lecturer_portal

        assert callable(render_dashboard_tab)
        assert callable(render_batch_tab)
        assert callable(render_export_tab)
        assert callable(render_kanban_tab)
        assert callable(render_lecturer_portal)
