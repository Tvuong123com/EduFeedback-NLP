"""
Unit test suite cho hệ thống EduFeedback AI.
Kiểm thử toàn diện:
1. Tiền xử lý (Unicode NFC, chuẩn hóa dấu tiếng Việt, viết tắt, tách từ)
2. Tải dữ liệu UIT-VSFC và cấu trúc cột/nhãn
3. Nạp mô hình đã huấn luyện (.joblib)
4. Dự đoán câu đơn (predict_single) & độ tin cậy
5. Dự đoán hàng loạt (predict_dataframe)
6. Logic cảnh báo khẩn cấp (Negative + Lecturer/Facility)
"""

import sys
import unicodedata
from pathlib import Path
import pytest
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.data_loader import SENTIMENT_MAP, TOPIC_MAP
from src.preprocess import (
    normalize_unicode,
    normalize_vietnamese_tone,
    expand_student_abbreviations,
    clean_text,
    tokenize_text,
    preprocess_feedback,
)
from src.predict import load_models, predict_single, predict_dataframe


# =====================================================================
# 1. KIỂM THỬ TIỀN XỬ LÝ (PREPROCESSING)
# =====================================================================
def test_normalize_unicode():
    """Kiểm tra chuẩn hóa Unicode NFC."""
    decomposed = unicodedata.normalize("NFD", "Học viện Công nghệ")
    assert unicodedata.is_normalized("NFD", decomposed)
    normalized = normalize_unicode(decomposed)
    assert unicodedata.is_normalized("NFC", normalized)
    assert normalized == "Học viện Công nghệ"


def test_normalize_vietnamese_tone():
    """Kiểm tra chuẩn hóa dấu tiếng Việt kiểu mới."""
    old_tone = "hòa bình, thủy điện, hóa học"
    new_tone = normalize_vietnamese_tone(old_tone)
    assert "hoà" in new_tone
    assert "thuỷ" in new_tone
    assert "hoá" in new_tone


def test_expand_student_abbreviations():
    """Kiểm tra mở rộng từ viết tắt thường gặp của sinh viên."""
    raw = "gv dạy rất hay, sv hiểu bài, csvc rất tốt, ko có gì phàn nàn"
    expanded = expand_student_abbreviations(raw)
    assert "giảng viên" in expanded
    assert "sinh viên" in expanded
    assert "cơ sở vật chất" in expanded
    assert "không" in expanded


def test_tokenization_methods():
    """Kiểm tra các phương pháp tách từ."""
    text = "giảng viên nhiệt tình giảng dạy"
    tok_pyvi = tokenize_text(text, method="pyvi")
    assert "nhiệt_tình" in tok_pyvi or "giảng_viên" in tok_pyvi

    tok_underthesea = tokenize_text(text, method="underthesea")
    assert "nhiệt_tình" in tok_underthesea or "giảng_viên" in tok_underthesea

    tok_regex = tokenize_text(text, method="regex")
    assert len(tok_regex.split()) >= 4


def test_preprocess_feedback_full_pipeline():
    """Kiểm tra pipeline tiền xử lý trọn gói."""
    sentence = "GV dạy nhiệt tình, nhưng CSVC phòng A201 hơi cũ, ko có điều hoà."
    result = preprocess_feedback(sentence)
    assert isinstance(result, str)
    assert len(result) > 0
    assert "giảng_viên" in result or "giảng viên" in result


# =====================================================================
# 2. KIỂM THỬ MÔ HÌNH VÀ SUY LUẬN (INFERENCE)
# =====================================================================
def test_models_exist_and_load():
    """Kiểm tra các file mô hình tồn tại và nạp thành công."""
    sentiment_model, topic_model = load_models()
    assert sentiment_model is not None
    assert topic_model is not None
    assert hasattr(sentiment_model, "predict")
    assert hasattr(topic_model, "predict")


def test_predict_single_positive_lecturer():
    """Kiểm tra dự đoán phản hồi tích cực về giảng viên."""
    text = "Thầy cô rất nhiệt tình, giảng bài dễ hiểu và giải đáp mọi câu hỏi."
    res = predict_single(text)
    assert res["sentiment_label"] in ["Tích cực", "Trung lập"]
    assert res["topic_label"] == "Giảng viên"
    assert 0.0 <= res["sentiment_confidence"] <= 1.0
    assert 0.0 <= res["topic_confidence"] <= 1.0
    assert res["is_urgent"] is False


def test_predict_single_urgent_facility_negative():
    """Kiểm tra logic cảnh báo khẩn cấp với phản hồi tiêu cực về cơ sở vật chất."""
    text = "Phòng máy thực hành quá nóng, máy chiếu bị mờ và chuột máy tính liệt toàn bộ."
    res = predict_single(text)
    assert res["sentiment_label"] == "Tiêu cực"
    assert res["topic_label"] == "Cơ sở vật chất"
    assert res["is_urgent"] is True
    assert "cơ sở vật chất" in res["urgent_reason"].lower()


def test_predict_dataframe_batch():
    """Kiểm tra xử lý dự đoán trên DataFrame theo lô."""
    df = pd.DataFrame({
        "feedback_text": [
            "Giảng viên giảng dạy rất có tâm.",
            "Điều hòa phòng học bị hỏng, quạt quay rất chậm.",
            "Chương trình học có phần lý thuyết hơi dài."
        ]
    })
    result_df = predict_dataframe(df, text_column="feedback_text")
    assert len(result_df) == 3
    assert "sentiment_label" in result_df.columns
    assert "topic_label" in result_df.columns
    assert "sentiment_conf" in result_df.columns
    assert "is_urgent" in result_df.columns
    assert result_df.columns.is_unique  # Đảm bảo không bị duplicate cột


# =====================================================================
# 3. KIỂM THỬ DỮ LIỆU ĐÃ TẢI
# =====================================================================
def test_cached_datasets():
    """Kiểm tra dữ liệu test set và train set tồn tại và đầy đủ cột."""
    test_path = PROJECT_ROOT / "data" / "test.csv"
    assert test_path.exists(), "Tệp data/test.csv chưa được tạo!"
    test_df = pd.read_csv(test_path, encoding="utf-8-sig")
    assert len(test_df) == 3166
    for required_col in ["sentence", "sentiment", "topic"]:
        assert required_col in test_df.columns
