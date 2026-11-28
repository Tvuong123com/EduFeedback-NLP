"""
Module tiền xử lý văn bản tiếng Việt cho EduFeedback AI
Bao gồm:
1. Chuẩn hóa Unicode NFC (unicodedata)
2. Chuẩn hóa dấu tiếng Việt (chuẩn hóa vị trí dấu thanh kiểu mới)
3. Mở rộng từ viết tắt thường gặp của sinh viên (gv -> giảng viên, sv -> sinh viên,...)
4. Tách từ (word segmentation): underthesea / pyvi / regex
"""

import re
import unicodedata
import warnings
from typing import Optional, List, Dict, Any

# Tắt cảnh báo VisibleDeprecationWarning từ pyvi trên Python 3.13 / NumPy 2.x
warnings.filterwarnings("ignore", category=UserWarning)
warnings.filterwarnings("ignore", category=DeprecationWarning)

# Bảng nguyên âm tiếng Việt và các dấu thanh
VOWELS_TABLE = [
    ['a', 'à', 'á', 'ả', 'ã', 'ạ'],
    ['ă', 'ằ', 'ắ', 'ẳ', 'ẵ', 'ặ'],
    ['â', 'ầ', 'ấ', 'ẩ', 'ẫ', 'ậ'],
    ['e', 'è', 'é', 'ẻ', 'ẽ', 'ẹ'],
    ['ê', 'ề', 'ế', 'ể', 'ễ', 'ệ'],
    ['i', 'ì', 'í', 'ỉ', 'ĩ', 'ị'],
    ['o', 'ò', 'ó', 'ỏ', 'õ', 'ọ'],
    ['ô', 'ồ', 'ố', 'ổ', 'ỗ', 'ộ'],
    ['ơ', 'ờ', 'ớ', 'ở', 'ỡ', 'ợ'],
    ['u', 'ù', 'ú', 'ủ', 'ũ', 'ụ'],
    ['ư', 'ừ', 'ứ', 'ử', 'ữ', 'ự'],
    ['y', 'ỳ', 'ý', 'ỷ', 'ỹ', 'ỵ']
]

# Ánh xạ chuẩn hóa vị trí dấu thanh (kiểu cũ -> kiểu mới chuẩn hóa)
TONE_PAIRS = {
    "òa": "oà", "óa": "oá", "ỏa": "oả", "õa": "oã", "ọa": "oạ",
    "òe": "oè", "óe": "oé", "ỏe": "oẻ", "õe": "oẽ", "ọe": "oẹ",
    "ùy": "uỳ", "úy": "uý", "ủy": "uỷ", "ũy": "uỹ", "ụy": "uỵ",
    "Ủy": "Uỷ", "Úy": "Uý", "Ùy": "Uỳ", "Ũy": "Uỹ", "Ụy": "Uỵ",
    "Òa": "Oà", "Óa": "Oá", "Ỏa": "Oả", "Õa": "Oã", "Ọa": "Oạ",
    "Òe": "Oè", "Óe": "Oé", "Ỏe": "Oẻ", "Õe": "Oẽ", "Ọe": "Oẹ",
}

# Từ điển viết tắt phổ biến trong phản hồi sinh viên
ABBREVIATIONS = {
    r"\bgv\b": "giảng viên",
    r"\bgvhd\b": "giảng viên hướng dẫn",
    r"\bsv\b": "sinh viên",
    r"\bcsvc\b": "cơ sở vật chất",
    r"\bcs\s+vc\b": "cơ sở vật chất",
    r"\bct\b": "chương trình",
    r"\bctdt\b": "chương trình đào tạo",
    r"\bph\b": "phòng học",
    r"\bko\b": "không",
    r"\bk\b": "không",
    r"\bkhg\b": "không",
    r"\bkh\b": "không",
    r"\bđc\b": "được",
    r"\bdc\b": "được",
    r"\bvs\b": "với",
    r"\bth\b": "thực hành",
    r"\blt\b": "lý thuyết",
    r"\bmôn\b(?!\s+học)": "môn học",
    r"\bntn\b": "như thế nào",
    r"\btks\b": "cảm ơn",
    r"\bthanks\b": "cảm ơn",
    r"\bok\b": "tốt",
    r"\bokay\b": "tốt",
}


def normalize_unicode(text: str) -> str:
    """Chuẩn hóa chuỗi văn bản về chuẩn Unicode NFC (Precomposed)."""
    if not isinstance(text, str):
        return ""
    return unicodedata.normalize("NFC", text)


def normalize_vietnamese_tone(text: str) -> str:
    """
    Chuẩn hóa vị trí dấu thanh tiếng Việt về chuẩn thống nhất hiện đại.
    Ví dụ: 'hòa' -> 'hoà', 'thủy' -> 'thuỷ', 'hóa' -> 'hoá'.
    """
    if not isinstance(text, str):
        return ""
    text = normalize_unicode(text)
    for old_tone, new_tone in TONE_PAIRS.items():
        text = text.replace(old_tone, new_tone)
    return text


def expand_student_abbreviations(text: str) -> str:
    """Thay thế các từ viết tắt thông dụng trong phản hồi của sinh viên."""
    if not isinstance(text, str):
        return ""
    for pattern, replacement in ABBREVIATIONS.items():
        text = re.sub(pattern, replacement, text, flags=re.IGNORECASE)
    return text


def clean_text(
    text: str,
    lowercase: bool = True,
    expand_abbr: bool = True,
    normalize_tone: bool = True
) -> str:
    """
    Làm sạch văn bản:
    - Chuẩn hóa Unicode NFC
    - Chuẩn hóa dấu tiếng Việt
    - Mở rộng viết tắt
    - Chuẩn hóa chữ thường
    - Khử khoảng trắng thừa và ký tự điều khiển
    """
    if not isinstance(text, str):
        return ""

    # 1. Unicode NFC
    text = normalize_unicode(text)

    # 2. Chuẩn hóa dấu tiếng Việt
    if normalize_tone:
        text = normalize_vietnamese_tone(text)

    # 3. Chuẩn hóa chữ thường
    if lowercase:
        text = text.lower()

    # 4. Viết tắt
    if expand_abbr:
        text = expand_student_abbreviations(text)

    # 5. Loại bỏ ký tự lạ / khoảng trắng dư thừa
    text = re.sub(r"[\r\n\t]+", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def tokenize_text(text: str, method: str = "pyvi") -> str:
    """
    Tách từ (word segmentation) tiếng Việt.
    Hỗ trợ:
    - 'pyvi': nhanh, chính xác, tạo từ ghép với dấu gạch dưới (VD: cơ_sở vật_chất)
    - 'underthesea': công cụ NLP tiếng Việt phong phú
    - 'regex': tách từ đơn giản bằng biểu thức chính quy (fallback)
    """
    if not isinstance(text, str) or not text.strip():
        return ""

    method = (method or "pyvi").lower()
    if method == "pyvi":
        try:
            from pyvi import ViTokenizer
            return ViTokenizer.tokenize(text)
        except Exception:
            method = "underthesea"

    if method == "underthesea":
        try:
            import underthesea
            return underthesea.word_tokenize(text, format="text")
        except Exception:
            method = "regex"

    # Fallback: Regex tokenization (tách theo từ)
    tokens = re.findall(r"\w+|[^\w\s]", text, re.UNICODE)
    return " ".join(tokens)


def preprocess_feedback(
    text: str,
    tokenizer: str = "pyvi",
    lowercase: bool = True,
    expand_abbr: bool = True
) -> str:
    """
    Hàm pipeline hoàn chỉnh xử lý một văn bản phản hồi sinh viên:
    Unicode NFC -> Chuẩn hóa dấu -> Viết tắt -> Lowercase -> Tách từ ghép.
    """
    cleaned = clean_text(text, lowercase=lowercase, expand_abbr=expand_abbr, normalize_tone=True)
    segmented = tokenize_text(cleaned, method=tokenizer)
    return segmented


# =====================================================================
# 5. MÔ-ĐUN TÁCH MỆNH ĐỀ CÂU PHỨC (CLAUSE SPLITTER CHO MULTI-ASPECT NLP)
# =====================================================================
# Biểu thức chính quy phát hiện dấu phân cách mệnh đề và liên từ tương phản / đẳng lập
CLAUSE_DELIMITER_RE = re.compile(
    r'(?:'
    r'[\.;!]\s*'                                                     # Dấu câu kết thúc / ngắt ý
    r'|,\s*(?:nhưng mà|thế nhưng|tuy nhiên|tuy vậy|có điều|nhưng|song|đồng thời|mặt khác|hơn nữa|ngoài ra|với lại|còn)\s*' # Dấu phẩy + liên từ
    r'|\s+(?:nhưng mà|thế nhưng|tuy nhiên|tuy vậy|có điều|nhưng|song|đồng thời|mặt khác|hơn nữa|ngoài ra|với lại)\s+'        # Liên từ độc lập đứng giữa câu
    r')',
    re.IGNORECASE
)

# Biểu thức chính quy loại bỏ liên từ thừa ở đầu mệnh đề sau khi tách
LEADING_CONJ_RE = re.compile(
    r'^(?:nhưng mà|thế nhưng|tuy nhiên|tuy vậy|có điều|nhưng|song|đồng thời|mặt khác|hơn nữa|ngoài ra|với lại|còn)\s+',
    re.IGNORECASE
)


def split_complex_clauses(text: str, min_words: int = 3) -> List[str]:
    """
    Tách câu phản hồi phức/câu ghép đa khía cạnh của sinh viên thành các mệnh đề độc lập.
    Hỗ trợ xử lý bài toán Aspect-Based Sentiment Analysis (ABSA).

    Ví dụ:
    - 'Thầy dạy rất nhiệt tình nhưng máy chiếu phòng B102 mờ quá'
      -> ['Thầy dạy rất nhiệt tình', 'máy chiếu phòng B102 mờ quá']
    - 'Chương trình hơi nặng, tuy nhiên giảng viên hỗ trợ rất chu đáo'
      -> ['Chương trình hơi nặng', 'giảng viên hỗ trợ rất chu đáo']

    Tham số:
    - text: Chuỗi văn bản phản hồi đầu vào
    - min_words: Số lượng từ tối thiểu để một mệnh đề có nghĩa (mặc định: 3 từ)

    Trả về:
    - Danh sách các chuỗi mệnh đề thành phần. Nếu không tách được, trả về danh sách chứa 1 câu ban đầu.
    """
    if not isinstance(text, str) or not text.strip():
        return []

    cleaned_input = normalize_unicode(text).strip()
    raw_segments = CLAUSE_DELIMITER_RE.split(cleaned_input)

    clauses: List[str] = []
    for seg in raw_segments:
        s = seg.strip(" ,.-;:!?\t\n")
        # Khử liên từ nối ở đầu vế câu
        s = LEADING_CONJ_RE.sub("", s).strip(" ,.-;:!?\t\n")
        if s and len(s.split()) >= min_words:
            clauses.append(s)

    # Nếu sau khi tách không được mệnh đề nào đạt ngưỡng, giữ nguyên câu gốc
    if not clauses and cleaned_input:
        return [cleaned_input]

    return clauses


# Alias tương thích ngược
split_compound_feedback = split_complex_clauses


def is_compound_feedback(text: str, min_words: int = 3) -> bool:
    """
    Kiểm tra xem câu phản hồi có phải là câu ghép đa khía cạnh (Multi-aspect) hay không.
    Trả về True nếu câu tách được từ 2 mệnh đề có nghĩa trở lên.
    """
    if not isinstance(text, str) or not text.strip():
        return False
    clauses = split_complex_clauses(text, min_words=min_words)
    return len(clauses) > 1


def extract_aspect_clauses(
    text: str,
    tokenizer: str = "pyvi",
    min_words: int = 3
) -> List[Dict[str, Any]]:
    """
    Trích xuất danh sách các mệnh đề kèm dữ liệu tiền xử lý sẵn sàng đưa vào mô hình suy luận NLP.

    Trả về danh sách dict:
    - clause_index: Thứ tự mệnh đề (0, 1, 2...)
    - raw_clause: Mệnh đề gốc sau khi tách
    - cleaned_clause: Mệnh đề sau làm sạch (NFC + dấu tiếng Việt mới + viết tắt)
    - preprocessed_clause: Mệnh đề sau tách từ (pyvi/underthesea)
    - word_count: Số từ trong mệnh đề
    """
    if not isinstance(text, str) or not text.strip():
        return []

    clauses = split_complex_clauses(text, min_words=min_words)
    results: List[Dict[str, Any]] = []

    for idx, raw_clause in enumerate(clauses):
        c_clean = clean_text(raw_clause, lowercase=True, expand_abbr=True, normalize_tone=True)
        c_prep = tokenize_text(c_clean, method=tokenizer)
        results.append({
            "clause_index": idx,
            "raw_clause": raw_clause,
            "cleaned_clause": c_clean,
            "preprocessed_clause": c_prep,
            "word_count": len(raw_clause.split()),
        })

    return results


if __name__ == "__main__":
    sample_texts = [
        "GV dạy rất nhiệt tình, giải đáp thắc mắc của SV nhanh chóng.",
        "CSVC phòng B1.11 quá tệ, máy chiếu bị mờ và mic rè, ko nghe thấy gì.",
        "Chương trình đào tạo hơi nặng, môn học có nhiều bài tập lớn nhưng rất bổ ích.",
        "thầy cô rất hoà đồng, nhiệt tình giúp đỡ sv."
    ]

    print("=== KIỂM THỬ TIỀN XỬ LÝ (PREPROCESS PIPELINE) ===")
    for s in sample_texts:
        processed = preprocess_feedback(s, tokenizer="pyvi")
        print(f"\n[Gốc]       : {s}")
        print(f"[Tiền xử lý]: {processed}")
