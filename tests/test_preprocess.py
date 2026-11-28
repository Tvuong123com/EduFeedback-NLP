"""
Bộ kiểm thử QA toàn diện cho module tiền xử lý (src/preprocess.py).
Bao gồm:
1. Chuẩn hóa Unicode NFC (unicodedata)
2. Chuẩn hóa dấu tiếng Việt (vị trí dấu thanh kiểu mới vs kiểu cũ)
3. Mở rộng từ viết tắt sinh viên (GV, SV, CSVC, KO,...) & kiểm tra ranh giới từ (word boundary)
4. Làm sạch văn bản (clean_text) & các tuỳ chọn bật/tắt
5. Tách từ ghép (tokenize_text): pyvi, underthesea, regex fallback
6. Pipeline tổng hợp (preprocess_feedback) với các mẫu phản hồi thực tế
7. Xử lý các giá trị biên / dữ liệu dị thường (Edge cases: None, rỗng, số, ký tự đặc biệt)
"""

import unicodedata
import pytest
from src.preprocess import (
    normalize_unicode,
    normalize_vietnamese_tone,
    expand_student_abbreviations,
    clean_text,
    tokenize_text,
    preprocess_feedback,
    TONE_PAIRS,
    ABBREVIATIONS,
)


# =====================================================================
# 1. KIỂM THỬ CHUẨN HÓA UNICODE NFC
# =====================================================================
class TestUnicodeNormalization:
    """Kiểm thử chuẩn hóa Unicode NFC."""

    def test_nfd_to_nfc_conversion(self):
        """Chuyển đổi chuỗi từ Unicode tổ hợp (NFD) sang Unicode dựng sẵn (NFC)."""
        text = "Trường Đại học Công nghệ Thông tin"
        decomposed = unicodedata.normalize("NFD", text)
        assert unicodedata.is_normalized("NFD", decomposed)
        assert not unicodedata.is_normalized("NFC", decomposed)

        normalized = normalize_unicode(decomposed)
        assert unicodedata.is_normalized("NFC", normalized)
        assert normalized == text

    def test_combining_accents_normalization(self):
        """Kiểm tra các ký tự dấu tổ hợp riêng biệt (combining accents)."""
        decomposed = "e\u0301 a\u0300 u\u0303 o\u0323"  # é à ũ ọ
        normalized = normalize_unicode(decomposed)
        assert unicodedata.is_normalized("NFC", normalized)
        assert normalized == "é à ũ ọ"

    def test_already_nfc_unchanged(self):
        """Chuỗi đã là NFC phải được giữ nguyên."""
        text = "Sinh viên khóa mới tích cực tham gia các hoạt động."
        assert normalize_unicode(text) == text

    @pytest.mark.parametrize("invalid_input", [None, 12345, 3.14, [], {}, True])
    def test_non_string_inputs(self, invalid_input):
        """Đầu vào không phải chuỗi trả về chuỗi rỗng an toàn, không báo lỗi."""
        assert normalize_unicode(invalid_input) == ""

    def test_empty_and_whitespace_string(self):
        """Chuỗi rỗng hoặc chỉ có khoảng trắng."""
        assert normalize_unicode("") == ""
        assert normalize_unicode("   ") == "   "


# =====================================================================
# 2. KIỂM THỬ CHUẨN HÓA DẤU TIẾNG VIỆT
# =====================================================================
class TestVietnameseToneNormalization:
    """Kiểm thử chuẩn hóa vị trí dấu thanh tiếng Việt kiểu mới."""

    @pytest.mark.parametrize(
        "old_tone,expected_new_tone",
        [
            ("hòa bình", "hoà bình"),
            ("hóa học", "hoá học"),
            ("hỏa hoạn", "hoả hoạn"),
            ("thủy điện", "thuỷ điện"),
            ("khỏe mạnh", "khoẻ mạnh"),
            ("lóe sáng", "loé sáng"),
            ("túy quyền", "tuý quyền"),
            ("hủy bỏ", "huỷ bỏ"),
            ("hòa nhập cộng đồng", "hoà nhập cộng đồng"),
        ],
    )
    def test_tone_pairs_replacement(self, old_tone, expected_new_tone):
        """Kiểm tra thay thế từng cặp dấu thanh kiểu cũ sang kiểu mới."""
        assert normalize_vietnamese_tone(old_tone) == expected_new_tone

    def test_capitalized_and_uppercase_tones(self):
        """Kiểm tra chuẩn hóa cho các từ viết hoa chữ cái đầu hoặc viết hoa toàn bộ."""
        assert normalize_vietnamese_tone("Hòa bình") == "Hoà bình"
        assert normalize_vietnamese_tone("Ủy ban nhân dân") == "Uỷ ban nhân dân"
        assert normalize_vietnamese_tone("Úy lạo tinh thần") == "Uý lạo tinh thần"

    def test_idempotence(self):
        """Chuẩn hóa dấu phải có tính lũy suy (idempotent): f(f(x)) == f(x)."""
        text = "hòa hợp, thủy chung, lóe sáng"
        first_pass = normalize_vietnamese_tone(text)
        second_pass = normalize_vietnamese_tone(first_pass)
        assert first_pass == second_pass

    @pytest.mark.parametrize("invalid_input", [None, 123, False, []])
    def test_non_string_safe(self, invalid_input):
        """Đầu vào phi chuỗi trả về chuỗi rỗng."""
        assert normalize_vietnamese_tone(invalid_input) == ""


# =====================================================================
# 3. KIỂM THỬ MỞ RỘNG TỪ VIẾT TẮT SINH VIÊN
# =====================================================================
class TestStudentAbbreviations:
    """Kiểm thử mở rộng từ viết tắt thường gặp của sinh viên."""

    def test_common_abbreviations_expansion(self):
        """Kiểm tra các từ viết tắt phổ biến."""
        raw = "gv và sv cùng bảo dưỡng csvc tại ph"
        expanded = expand_student_abbreviations(raw)
        assert "giảng viên" in expanded
        assert "sinh viên" in expanded
        assert "cơ sở vật chất" in expanded
        assert "phòng học" in expanded

    def test_abbreviation_variants_of_khong(self):
        """Kiểm tra các biến thể của từ 'không' (ko, k, khg, kh)."""
        assert expand_student_abbreviations("ko hiểu") == "không hiểu"
        assert expand_student_abbreviations("k hiểu") == "không hiểu"
        assert expand_student_abbreviations("khg hiểu") == "không hiểu"
        assert expand_student_abbreviations("kh hiểu") == "không hiểu"

    def test_abbreviation_variants_of_duoc(self):
        """Kiểm tra các biến thể của từ 'được' (đc, dc)."""
        assert expand_student_abbreviations("học đc nhiều") == "học được nhiều"
        assert expand_student_abbreviations("học dc nhiều") == "học được nhiều"

    def test_word_boundary_isolation(self):
        """Kiểm tra tính an toàn của ranh giới từ: không thay thế nhầm từ chứa chuỗi con."""
        # 'k' không được làm biến dạng 'kỳ thi'
        assert expand_student_abbreviations("kỳ thi học kỳ") == "kỳ thi học kỳ"
        # 'kh' không được làm biến dạng 'khoa', 'khách sạn'
        assert expand_student_abbreviations("khoa công nghệ") == "khoa công nghệ"
        # 'sv' không được biến đổi nếu nằm trong từ khác (nếu có)
        assert expand_student_abbreviations("sinh viên") == "sinh viên"
        # 'th' không làm biến dạng 'tháng', 'thầy'
        assert expand_student_abbreviations("thầy giáo tháng mười") == "thầy giáo tháng mười"

    def test_case_insensitive_expansion(self):
        """Viết hoa hoặc viết thường đều được mở rộng chuẩn xác."""
        assert "giảng viên" in expand_student_abbreviations("GV dạy hay")
        assert "sinh viên" in expand_student_abbreviations("SV tích cực")
        assert "cơ sở vật chất" in expand_student_abbreviations("CSVC khang trang")
        assert "không" in expand_student_abbreviations("KO có gì")


# =====================================================================
# 4. KIỂM THỬ LÀM SẠCH VĂN BẢN (CLEAN_TEXT)
# =====================================================================
class TestCleanText:
    """Kiểm thử hàm làm sạch văn bản clean_text."""

    def test_whitespace_and_newline_cleaning(self):
        """Khử khoảng trắng dư thừa, dấu xuống dòng, tab."""
        raw = "   Giảng viên   rất\n\nnhiệt\t\ttình   "
        cleaned = clean_text(raw)
        assert cleaned == "giảng viên rất nhiệt tình"

    def test_toggle_parameters(self):
        """Kiểm tra các cờ bật/tắt cấu hình."""
        raw = "Thầy Cô Dạy Rất Hay"
        # Tắt lowercase: các từ giữ nguyên chữ hoa ban đầu
        res_no_lower = clean_text(raw, lowercase=False)
        assert "Thầy Cô Dạy" in res_no_lower
        # Bật lowercase: toàn bộ chuỗi thành chữ thường
        res_lower = clean_text(raw, lowercase=True)
        assert "thầy cô dạy" in res_lower

        # Tắt expand_abbr: không mở rộng từ viết tắt
        raw_abbr = "gv dạy nhiệt tình"
        assert clean_text(raw_abbr, expand_abbr=False) == "gv dạy nhiệt tình"

        # Tắt normalize_tone: giữ nguyên vị trí dấu cũ
        tone_raw = "hòa bình"
        assert clean_text(tone_raw, normalize_tone=False, lowercase=False) == "hòa bình"

    def test_non_string_handling(self):
        """Kiểm tra an toàn với giá trị None hoặc phi chuỗi."""
        assert clean_text(None) == ""
        assert clean_text(123) == ""


# =====================================================================
# 5. KIỂM THỬ TÁCH TỪ (TOKENIZATION) - PYVI / UNDERTHESEA / REGEX
# =====================================================================
class TestTokenization:
    """Kiểm thử các backend tách từ: pyvi, underthesea, regex fallback."""

    def test_pyvi_tokenization(self):
        """Tách từ với thư viện pyvi."""
        text = "cơ sở vật chất phòng học rất tốt"
        tok = tokenize_text(text, method="pyvi")
        assert "cơ_sở" in tok or "vật_chất" in tok or "phòng_học" in tok

    def test_underthesea_tokenization(self):
        """Tách từ với thư viện underthesea."""
        text = "giảng viên hướng dẫn rất nhiệt tình"
        tok = tokenize_text(text, method="underthesea")
        assert isinstance(tok, str)
        assert len(tok) > 0
        assert "giảng_viên" in tok or "hướng_dẫn" in tok or "nhiệt_tình" in tok

    def test_regex_fallback_tokenization(self):
        """Tách từ với regex cơ bản."""
        text = "thầy cô dạy dễ hiểu"
        tok = tokenize_text(text, method="regex")
        words = tok.split()
        assert len(words) >= 4
        assert "thầy" in words
        assert "cô" in words

    def test_invalid_method_fallback(self):
        """Khi truyền tên method không hợp lệ, hệ thống fallback về regex an toàn."""
        text = "chương trình đào tạo"
        tok = tokenize_text(text, method="non_existent_engine")
        assert len(tok.split()) >= 3

    @pytest.mark.parametrize("edge_input", ["", "   ", None, 1234])
    def test_empty_or_invalid_inputs(self, edge_input):
        """Kiểm tra an toàn khi chuỗi rỗng hoặc None."""
        assert tokenize_text(edge_input) == ""


# =====================================================================
# 6. KIỂM THỬ PIPELINE TỔNG HỢP (PREPROCESS_FEEDBACK)
# =====================================================================
class TestPreprocessFeedbackPipeline:
    """Kiểm thử hàm pipeline tổng hợp preprocess_feedback."""

    def test_end_to_end_pipeline_default(self):
        """Kiểm tra luồng xử lý trọn vẹn từ viết tắt, Unicode, dấu, lowercase đến tách từ."""
        sentence = "GV nhiệt tình, giải đáp thắc mắc của SV nhanh chóng, CSVC rất ok."
        processed = preprocess_feedback(sentence)
        assert isinstance(processed, str)
        assert "giảng_viên" in processed or "giảng viên" in processed
        assert "sinh_viên" in processed or "sinh viên" in processed
        assert "cơ_sở" in processed or "vật_chất" in processed
        assert "tốt" in processed  # 'ok' -> 'tốt'

    def test_end_to_end_pipeline_with_underthesea(self):
        """Kiểm tra luồng tổng hợp khi cấu hình tách từ bằng underthesea."""
        sentence = "Chương trình đào tạo hơi nặng, môn học có nhiều bài tập lớn."
        processed = preprocess_feedback(sentence, tokenizer="underthesea")
        assert isinstance(processed, str)
        assert "chương_trình" in processed or "đào_tạo" in processed or "bài_tập" in processed

    def test_real_world_feedbacks(self):
        """Kiểm thử trên 4 phản hồi sinh viên thực tế thuộc 4 chủ đề khác nhau."""
        feedbacks = [
            # Giảng viên
            "Thầy dạy rất có tâm, hỗ trợ sv nhiệt tình ngoài giờ học.",
            # Cơ sở vật chất
            "Phòng học nóng quá, máy lạnh phòng B204 bị hư hỏng nặng, mic nói rè ko nghe đc.",
            # Chương trình đào tạo
            "CTDT còn dàn trải nhiều môn lý thuyết, đề nghị tăng thời lượng thực hành TH.",
            # Khác
            "Học phí tăng nhưng dịch vụ gửi xe và căng tin chưa tương xứng.",
        ]
        for fb in feedbacks:
            res_pyvi = preprocess_feedback(fb, tokenizer="pyvi")
            res_uts = preprocess_feedback(fb, tokenizer="underthesea")
            assert len(res_pyvi) > 0
            assert len(res_uts) > 0
            # Không còn tồn tại từ viết tắt 'sv', 'ctdt', 'th', 'ko', 'đc' dạng thô
            assert " ctdt " not in f" {res_pyvi} "
            assert " ko " not in f" {res_pyvi} "
            assert " đc " not in f" {res_pyvi} "
