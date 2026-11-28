"""
Kiểm thử tự động cho Cổng Hồ sơ Giảng viên & Khuyến nghị Cải tiến Sư phạm (Lecturer Pedagogy Portal).
Tuân thủ chuẩn TEST_PLAN_AND_MATRIX.md và quy chuẩn Rule 9.
"""

import sys
from pathlib import Path
import pytest
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.ui.lecturer_portal import (
    fetch_academic_hierarchy,
    fetch_lecturer_feedbacks,
    create_lecturer_donut_chart,
    create_pedagogy_aspects_bar_chart,
    render_lecturer_portal,
)
from src.recommendation import (
    generate_pedagogy_recommendations_for_lecturer,
    extract_pedagogy_issues,
)


def test_fetch_academic_hierarchy():
    """Kiểm tra truy xuất phân cấp Khoa - Bộ môn - Giảng viên từ Database."""
    faculties, departments, lecturers = fetch_academic_hierarchy()
    assert isinstance(faculties, list)
    assert isinstance(departments, list)
    assert isinstance(lecturers, list)
    assert len(faculties) > 0, "Database cần có ít nhất 1 Khoa"
    assert len(lecturers) > 0, "Database cần có ít nhất 1 Giảng viên"


def test_fetch_lecturer_feedbacks_with_real_db():
    """Kiểm tra trích xuất phản hồi thực tế của một giảng viên từ DB."""
    faculties, departments, lecturers = fetch_academic_hierarchy()
    assert len(lecturers) > 0
    target_lec = lecturers[0]

    feedbacks, stats = fetch_lecturer_feedbacks(target_lec.id)
    assert isinstance(feedbacks, list)
    assert isinstance(stats, dict)
    assert "total" in stats
    assert "pos" in stats
    assert "neg" in stats
    assert "neu" in stats
    assert "pos_rate" in stats
    assert 0.0 <= stats["pos_rate"] <= 100.0


def test_fetch_lecturer_feedbacks_with_batch_df():
    """Kiểm tra tích hợp dữ liệu khảo sát từ DataFrame batch."""
    dummy_batch = pd.DataFrame([
        {
            "sentence": "Thầy giảng dạy rất nhiệt tình và hỗ trợ sinh viên chu đáo.",
            "sentiment_id": 2,
            "sentiment_label": "Tích cực",
            "sentiment_conf": 0.95,
            "topic_label": "Giảng viên",
            "is_urgent": False,
        },
        {
            "sentence": "Thầy nói hơi nhanh, bài tập lớn dồn dập quá sinh viên làm không kịp.",
            "sentiment_id": 0,
            "sentiment_label": "Tiêu cực",
            "sentiment_conf": 0.91,
            "topic_label": "Giảng viên",
            "is_urgent": False,
        }
    ])

    feedbacks, stats = fetch_lecturer_feedbacks(lecturer_id=1, batch_df=dummy_batch)
    assert len(feedbacks) >= 2
    assert stats["total"] >= 2


def test_create_lecturer_donut_chart():
    """Kiểm tra tạo biểu đồ tròn Donut Cảm xúc."""
    stats = {"pos": 15, "neu": 3, "neg": 2, "pos_rate": 75.0, "total": 20}
    fig = create_lecturer_donut_chart(stats)
    assert fig is not None
    assert fig.layout.paper_bgcolor == "rgba(0,0,0,0)"
    assert fig.layout.title.text == "🎭 Phân bổ Cảm xúc Sinh viên"


def test_create_pedagogy_aspects_bar_chart():
    """Kiểm tra tạo biểu đồ thanh ngang phân tích 5 khía cạnh sư phạm."""
    mock_fbs = [
        {"text": "Thầy giảng hơi nhanh quá không kịp chép bài."},
        {"text": "Nhiều bài tập lớn và deadline gấp quá."},
        {"text": "Slide bài giảng thiếu ví dụ thực tế và chưa up lên LMS."},
        {"text": "Giảng viên ít tương tác và trả lời email chậm."},
    ]
    fig = create_pedagogy_aspects_bar_chart(mock_fbs)
    assert fig is not None
    assert fig.layout.paper_bgcolor == "rgba(0,0,0,0)"
    assert "5 Trụ cột Sư phạm" in fig.layout.title.text


def test_pedagogy_recommendations_actionable_insights():
    """Kiểm tra sinh gợi ý hành động cải tiến sư phạm cụ thể."""
    feedbacks = [
        "Thầy nói rất nhanh, sinh viên không theo kịp bài giảng trên lớp.",
        "Bài tập quá tải, deadline dồn dập khiến sinh viên rất áp lực.",
        "Slide bài giảng sơ sài và không đăng tài liệu lên LMS trước buổi học.",
    ]
    recs = generate_pedagogy_recommendations_for_lecturer(feedbacks)
    assert len(recs) > 0
    # Phải có ít nhất 1 khuyến nghị về nhịp độ hoặc khối lượng bài tập
    has_speed_or_workload = any(
        ("nhịp độ" in r.lower() or "tốc độ" in r.lower() or "bài tập" in r.lower() or "đồ án" in r.lower())
        for r in recs
    )
    assert has_speed_or_workload, f"Khuyến nghị không nhận diện đúng vấn đề: {recs}"


def test_pedagogy_excellence_recognition():
    """Kiểm tra tự động ghi nhận điểm sáng sư phạm khi giảng viên có tỷ lệ tích cực cao."""
    positive_feedbacks = [
        {"raw_text": "Thầy cô giảng dạy rất hay, nhiệt tình hỗ trợ sinh viên.", "sentiment_id": 2},
        {"raw_text": "Rất thích phong cách truyền đạt của thầy, dễ hiểu và truyền cảm hứng.", "sentiment_id": 2},
        {"raw_text": "Giảng viên tâm huyết, giải đáp thắc mắc tận tình.", "sentiment_id": 2},
        {"raw_text": "Môn học tuyệt vời, thầy tạo không khí lớp học rất sôi nổi.", "sentiment_id": 2},
    ]
    recs = generate_pedagogy_recommendations_for_lecturer(positive_feedbacks)
    assert len(recs) > 0
    assert any("điểm sáng sư phạm" in r.lower() for r in recs), "Không tìm thấy ghi nhận điểm sáng sư phạm"
