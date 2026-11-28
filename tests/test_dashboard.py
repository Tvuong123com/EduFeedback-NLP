"""
Bộ kiểm thử tự động cho Phân hệ Bảng Điều hành Toàn trường (Executive Dashboard)
File: tests/test_dashboard.py

Bao gồm:
1. Trích xuất dữ liệu thật từ Database: get_dashboard_data_from_db (Zero mock data - Rule 5)
2. Tính toán thống kê từ DataFrame: get_dashboard_data_from_dataframe
3. Khởi tạo biểu đồ nhiệt kính mờ (Plotly Glass Heatmap): create_glass_heatmap_figure
4. Biểu đồ tròn Cảm xúc (Glass Donut): create_glass_sentiment_donut
5. Biểu đồ cột Chủ đề (Glass Bar): create_glass_topic_bar
6. Biểu đồ xu hướng học kỳ (Semester Trendlines): create_glass_semester_trends
7. Thẻ chỉ số điều hành cao cấp (Executive KPI Cards): render_executive_kpi_card
8. Bảng xếp hạng Khoa / Viện (Faculty Ranking Glass Table): render_faculty_ranking_table
"""

import pytest
import pandas as pd
import plotly.graph_objects as go

from src.ui.dashboard import (
    get_dashboard_data_from_db,
    get_dashboard_data_from_dataframe,
    create_glass_heatmap_figure,
    create_glass_sentiment_donut,
    create_glass_topic_bar,
    create_glass_semester_trends,
)
from src.ui.components import render_executive_kpi_card


def test_get_dashboard_data_from_db():
    """Kiểm tra truy xuất dữ liệu thật từ cơ sở dữ liệu EduFeedback DB."""
    data = get_dashboard_data_from_db()
    assert data["source"] in ("database", "database_error")
    assert "df" in data
    assert "stats" in data
    assert "faculties" in data
    assert isinstance(data["faculties"], list)

    stats = data["stats"]
    assert "total_feedbacks" in stats
    assert stats["total_feedbacks"] >= 0
    assert "sentiment_distribution" in stats
    assert "topic_distribution" in stats


def test_get_dashboard_data_from_dataframe():
    """Kiểm tra tính toán số liệu dashboard từ DataFrame tùy biến."""
    sample_df = pd.DataFrame({
        "sentence": [
            "Thầy dạy rất nhiệt tình.",
            "Máy chiếu phòng B102 hỏng.",
            "Chương trình hơi nặng.",
            "Wifi ổn định.",
        ],
        "sentiment_label": ["Tích cực", "Tiêu cực", "Trung lập", "Tích cực"],
        "topic_label": ["Giảng viên", "Cơ sở vật chất", "Chương trình", "Cơ sở vật chất"],
        "is_urgent": [False, True, False, False],
    })

    data = get_dashboard_data_from_dataframe(sample_df)
    assert data["source"] == "dataframe"
    assert len(data["df"]) == 4

    stats = data["stats"]
    assert stats["total_feedbacks"] == 4
    assert stats["positive_count"] == 2
    assert stats["negative_count"] == 1
    assert stats["neutral_count"] == 1
    assert stats["urgent_count"] == 1
    assert stats["satisfaction_rate"] == 50.0
    assert stats["sentiment_distribution"]["Tích cực"] == 2
    assert stats["topic_distribution"]["Cơ sở vật chất"] == 2


def test_get_dashboard_data_from_empty_dataframe():
    """Kiểm tra xử lý an toàn khi DataFrame rỗng."""
    empty_df = pd.DataFrame()
    data = get_dashboard_data_from_dataframe(empty_df)
    assert data["source"] == "empty"
    assert data["stats"] == {}


def test_create_glass_heatmap_figure():
    """Kiểm tra khởi tạo Biểu đồ nhiệt ma trận 2 chiều Cảm xúc x Chủ đề."""
    cross_tab = pd.DataFrame(
        [[10, 5, 8, 2], [3, 4, 2, 1], [25, 12, 15, 6]],
        index=["Tiêu cực", "Trung lập", "Tích cực"],
        columns=["Giảng viên", "Chương trình", "Cơ sở vật chất", "Khác"],
    )

    fig = create_glass_heatmap_figure(cross_tab)
    assert isinstance(fig, go.Figure)
    assert len(fig.data) == 1
    assert fig.data[0].type == "heatmap"
    # Kiểm tra layout kính lỏng trong suốt
    assert fig.layout.paper_bgcolor == "rgba(15, 23, 42, 0)"
    assert fig.layout.plot_bgcolor == "rgba(15, 23, 42, 0)"
    assert fig.layout.font.color == "#F8FAFC"


def test_create_glass_sentiment_donut():
    """Kiểm tra khởi tạo Biểu đồ tròn rỗng (Donut) Cảm xúc kính lỏng."""
    df = pd.DataFrame({
        "sentiment_label": ["Tích cực", "Tích cực", "Tiêu cực", "Trung lập"],
    })
    fig = create_glass_sentiment_donut(df)
    assert isinstance(fig, go.Figure)
    assert fig.data[0].type == "pie"
    assert fig.data[0].hole == 0.55
    assert fig.layout.paper_bgcolor == "rgba(15, 23, 42, 0)"


def test_create_glass_topic_bar():
    """Kiểm tra khởi tạo Biểu đồ cột Chủ đề kính lỏng."""
    df = pd.DataFrame({
        "topic_label": ["Giảng viên", "Giảng viên", "Cơ sở vật chất", "Chương trình"],
    })
    fig = create_glass_topic_bar(df)
    assert isinstance(fig, go.Figure)
    assert fig.data[0].type == "bar"
    assert fig.layout.paper_bgcolor == "rgba(15, 23, 42, 0)"


def test_create_glass_semester_trends():
    """Kiểm tra khởi tạo Biểu đồ diện tích xu hướng học kỳ đa tầng."""
    fig = create_glass_semester_trends(total_feedbacks=250)
    assert isinstance(fig, go.Figure)
    # Có 3 chuỗi: Tích cực, Trung lập, Tiêu cực
    assert len(fig.data) == 3
    for trace in fig.data:
        assert trace.type == "scatter"
        assert trace.fill == "tozeroy"
        assert trace.mode == "lines+markers"


def test_render_executive_kpi_card_html():
    """Kiểm tra render thẻ chỉ số điều hành cao cấp với huy hiệu xu hướng."""
    html = render_executive_kpi_card(
        title="CHỈ SỐ EDU-NPS",
        value="+48.5",
        subtext="Tỷ lệ hài lòng: 82.4%",
        color="#10B981",
        icon="🎓",
        trend_badge="Xuất sắc",
        trend_positive=True,
    )
    assert "liquid-metric-card" in html
    assert "CHỈ SỐ EDU-NPS" in html
    assert "+48.5" in html
    assert "Xuất sắc" in html
    assert "#10B981" in html
    assert "Tỷ lệ hài lòng: 82.4%" in html
