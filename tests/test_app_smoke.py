"""
Kiểm thử khói (Smoke Test) cho Giao diện chính app.py và các hàm hỗ trợ Liquid Glass.
"""

import sys
from pathlib import Path
import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


def test_app_py_syntax_and_compilation():
    """Kiểm tra cú pháp biên dịch của app.py không có lỗi."""
    import py_compile
    app_path = PROJECT_ROOT / "app.py"
    assert app_path.exists(), "Tệp app.py không tồn tại!"
    compiled = py_compile.compile(str(app_path), doraise=True)
    assert compiled is not None


def test_app_helpers_logic():
    """Kiểm tra các hàm trợ giúp trong app.py khi xử lý dữ liệu và cấu hình."""
    # Import các hàm helper độc lập
    from src.ui import inject_liquid_glass_css, render_header, render_kpi_card
    from src.preprocess import is_compound_feedback, split_complex_clauses
    from src.recommendation import recommend_action

    # 1. Test render header
    header_html = render_header(title="Test Title", subtitle="Test Subtitle")
    assert "Test Title" in header_html
    assert "Test Subtitle" in header_html

    # 2. Test render KPI card
    kpi_html = render_kpi_card(title="Tỷ lệ Hài lòng", value="89.5%", subtext="1,200 ý kiến", color="#10B981", icon="🌟")
    assert "Tỷ lệ Hài lòng" in kpi_html
    assert "89.5%" in kpi_html
    assert "#10B981" in kpi_html

    # 3. Test multi-aspect compound sentence handling
    compound_text = "Thầy dạy rất nhiệt tình nhưng máy chiếu phòng B102 mờ quá"
    assert is_compound_feedback(compound_text) is True
    clauses = split_complex_clauses(compound_text)
    assert len(clauses) >= 2

    # 4. Test smart recommendation engine integration
    rec = recommend_action(compound_text, sentiment_id=0, topic_id=2, is_urgent=True)
    assert rec.category in ["FACILITY", "GENERAL"]
    assert rec.priority in ["URGENT", "HIGH", "MEDIUM", "LOW"]
    assert len(rec.action_plan) > 0
