"""
Module quản lý Design Tokens và CSS Injection cho phong cách Liquid Glass.
Cung cấp các hằng số quy chuẩn giao diện, bộ lọc mờ quang học và hàm nhúng giao diện cho Streamlit / Web.
"""

from pathlib import Path
from typing import Dict, Any

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
CSS_FILE_PATH = Path(__file__).resolve().parent / "liquid_glass.css"

# =====================================================================
# 1. BẢNG DESIGN TOKENS LIQUID GLASS CHUẨN HÓA (DESIGN SYSTEM TOKENS)
# =====================================================================
DESIGN_TOKENS: Dict[str, Any] = {
    "colors": {
        "canvas_bg": "#0B0F19",
        "glass_card": "rgba(30, 41, 59, 0.65)",
        "glass_deep": "rgba(15, 23, 42, 0.72)",
        "glass_hover": "rgba(51, 65, 85, 0.75)",
        "accent_cyan": "#06B6D4",
        "accent_indigo": "#6366F1",
        "text_high": "#F8FAFC",      # Slate 50 (Tương phản ~16:1)
        "text_med": "#94A3B8",       # Slate 400 (Tương phản 5.6:1 >= 4.5:1)
        "text_subtle": "#64748B",
        "sentiment_pos": "#10B981",  # Emerald Green
        "sentiment_neu": "#F59E0B",  # Amber Gold
        "sentiment_neg": "#EF4444",  # Crimson Red
        "topic_lecturer": "#38BDF8", # Sky Blue
        "topic_program": "#A855F7",  # Purple
        "topic_facility": "#F43F5E", # Rose
        "topic_other": "#94A3B8",    # Slate
    },
    "blur": {
        "base": "blur(18px) saturate(180%)",
        "heavy": "blur(24px) saturate(200%)",
        "subtle": "blur(12px) saturate(160%)",
    },
    "borders": {
        "subtle": "1px solid rgba(255, 255, 255, 0.12)",
        "cyan_glow": "1px solid rgba(6, 182, 212, 0.55)",
        "indigo_glow": "1px solid rgba(99, 102, 241, 0.50)",
        "crimson_glow": "1px solid rgba(239, 68, 68, 0.60)",
    },
    "shadows": {
        "card": "0 8px 32px 0 rgba(0, 0, 0, 0.37)",
        "glow_cyan": "0 0 25px rgba(6, 182, 212, 0.28)",
        "glow_indigo": "0 0 25px rgba(99, 102, 241, 0.25)",
        "glow_crimson": "0 0 30px rgba(239, 68, 68, 0.35)",
    },
    "radii": {
        "sm": "8px",
        "md": "12px",
        "lg": "16px",
        "full": "9999px",
    },
    "accessibility": {
        "min_contrast_ratio": 4.5,
        "min_touch_target_px": 44,
    },
    "breakpoints": {
        "desktop": 1280,
        "tablet": 1024,
        "mobile_landscape": 768,
        "mobile_portrait": 480,
    },
}

_CACHED_CSS: str = ""


def get_liquid_glass_css(reload: bool = False) -> str:
    """Tải và lưu trữ bộ stylesheet Liquid Glass CSS."""
    global _CACHED_CSS
    if not _CACHED_CSS or reload:
        if CSS_FILE_PATH.exists():
            with open(CSS_FILE_PATH, "r", encoding="utf-8") as f:
                _CACHED_CSS = f.read()
        else:
            _CACHED_CSS = "/* liquid_glass.css not found */"
    return _CACHED_CSS


def inject_liquid_glass_css(st_instance=None) -> None:
    """
    Nhúng bộ CSS Liquid Glass vào ứng dụng Streamlit.
    Tự động áp dụng bộ lọc mờ, bo góc, hiệu ứng phát sáng lỏng và ghi đè style widgets.
    """
    css_content = get_liquid_glass_css()
    html_block = f"<style>\n{css_content}\n</style>"

    if st_instance is not None:
        st_instance.markdown(html_block, unsafe_allow_html=True)
    else:
        try:
            import streamlit as st
            st.markdown(html_block, unsafe_allow_html=True)
        except ImportError:
            pass


def calculate_relative_luminance(hex_color: str) -> float:
    """Tính toán độ sáng tương đối (Relative Luminance) theo chuẩn WCAG 2.1."""
    hex_color = hex_color.lstrip("#")
    r, g, b = [int(hex_color[i:i+2], 16) / 255.0 for i in (0, 2, 4)]
    
    def adjust(c):
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4

    return 0.2126 * adjust(r) + 0.7152 * adjust(g) + 0.0722 * adjust(b)


def calculate_contrast_ratio(hex1: str, hex2: str) -> float:
    """Tính toán tỷ lệ tương phản màu (Contrast Ratio) giữa hai mã màu Hex."""
    lum1 = calculate_relative_luminance(hex1)
    lum2 = calculate_relative_luminance(hex2)
    lighter = max(lum1, lum2)
    darker = min(lum1, lum2)
    return round((lighter + 0.05) / (darker + 0.05), 2)
