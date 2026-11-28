"""
Bộ kiểm thử đơn vị cho mô-đun Tách mệnh đề câu phức (Clause Splitter)
trong src/preprocess.py phục vụ phân tích Đa khía cạnh (Multi-aspect ABSA).
"""

import pytest
from src.preprocess import (
    split_complex_clauses,
    is_compound_feedback,
    extract_aspect_clauses,
)


def test_split_contrast_conjunction_nhung():
    """Kiểm tra tách câu ghép với liên từ 'nhưng'."""
    text = "Thầy dạy rất nhiệt tình nhưng máy chiếu phòng B102 mờ quá"
    clauses = split_complex_clauses(text)
    assert len(clauses) == 2
    assert clauses[0] == "Thầy dạy rất nhiệt tình"
    assert clauses[1] == "máy chiếu phòng B102 mờ quá"
    assert is_compound_feedback(text) is True


def test_split_contrast_conjunction_tuy_nhien():
    """Kiểm tra tách câu ghép với liên từ 'tuy nhiên'."""
    text = "Giáo trình môn học viết rất chi tiết, tuy nhiên bài tập lớn quá dài và khó hiểu"
    clauses = split_complex_clauses(text)
    assert len(clauses) == 2
    assert "Giáo trình môn học viết rất chi tiết" in clauses[0]
    assert "bài tập lớn quá dài và khó hiểu" in clauses[1]


def test_split_contrast_conjunction_song_and_the_nhung():
    """Kiểm tra tách câu với các liên từ 'song', 'thế nhưng'."""
    text1 = "Cơ sở vật chất của trường rất khang trang song học phí năm nay tăng cao"
    clauses1 = split_complex_clauses(text1)
    assert len(clauses1) == 2
    assert "Cơ sở vật chất của trường rất khang trang" in clauses1[0]
    assert "học phí năm nay tăng cao" in clauses1[1]

    text2 = "Thầy giáo rất nhiệt huyết thế nhưng bài giảng hơi nhanh đối với sinh viên mới"
    clauses2 = split_complex_clauses(text2)
    assert len(clauses2) == 2


def test_split_coordinate_conjunctions():
    """Kiểm tra tách câu ghép với liên từ đẳng lập 'đồng thời', 'còn', 'mặt khác'."""
    text = "Môn học cung cấp kiến thức nền tảng vững chắc, đồng thời giảng viên hỗ trợ thực hành rất tận tâm"
    clauses = split_complex_clauses(text)
    assert len(clauses) == 2
    assert "kiến thức nền tảng vững chắc" in clauses[0]
    assert "giảng viên hỗ trợ thực hành rất tận tâm" in clauses[1]


def test_split_punctuation_semicolon_and_period():
    """Kiểm tra tách mệnh đề bằng dấu chấm phẩy hoặc dấu chấm ngắt ý."""
    text = "Phòng máy B204 máy tính cấu hình cao; tuy nhiên mạng wifi thường xuyên chập chờn."
    clauses = split_complex_clauses(text)
    assert len(clauses) == 2
    assert "Phòng máy B204 máy tính cấu hình cao" in clauses[0]
    assert "mạng wifi thường xuyên chập chờn" in clauses[1]


def test_single_simple_sentence():
    """Kiểm tra câu đơn không bị tách nhầm và is_compound_feedback là False."""
    text = "Thầy cô rất nhiệt tình hỗ trợ giải đáp thắc mắc của sinh viên trong giờ thực hành."
    clauses = split_complex_clauses(text)
    assert len(clauses) == 1
    assert clauses[0] == text.strip().rstrip(".")
    assert is_compound_feedback(text) is False


def test_leading_conjunction_removal():
    """Kiểm tra vế thứ hai tự động loại bỏ liên từ 'nhưng', 'tuy nhiên' ở đầu câu."""
    text = "Thầy dạy hay. Nhưng máy chiếu mờ quá."
    clauses = split_complex_clauses(text)
    assert len(clauses) == 2
    assert not clauses[1].lower().startswith("nhưng")
    assert clauses[1] == "máy chiếu mờ quá"


def test_extract_aspect_clauses_metadata():
    """Kiểm tra hàm extract_aspect_clauses trả về cấu trúc tiền xử lý đầy đủ."""
    text = "GV dạy rất nhiệt tình nhưng CSVC phòng học quá nóng"
    aspects = extract_aspect_clauses(text, tokenizer="pyvi")
    assert len(aspects) == 2

    # Vế 1
    assert aspects[0]["clause_index"] == 0
    assert "GV dạy rất nhiệt tình" in aspects[0]["raw_clause"]
    assert "giảng viên" in aspects[0]["cleaned_clause"]  # Mở rộng gv -> giảng viên
    assert "giảng_viên" in aspects[0]["preprocessed_clause"]  # Tokenize pyvi
    assert aspects[0]["word_count"] >= 3

    # Vế 2
    assert aspects[1]["clause_index"] == 1
    assert "cơ sở vật chất" in aspects[1]["cleaned_clause"]  # Mở rộng csvc


def test_edge_cases_and_non_strings():
    """Kiểm tra các trường hợp ngoại lệ: None, số, chuỗi rỗng, khoảng trắng."""
    assert split_complex_clauses(None) == []
    assert split_complex_clauses("") == []
    assert split_complex_clauses("   ") == []
    assert split_complex_clauses(12345) == []
    assert is_compound_feedback(None) is False
    assert is_compound_feedback("") is False
    assert extract_aspect_clauses(None) == []
    assert extract_aspect_clauses("") == []
