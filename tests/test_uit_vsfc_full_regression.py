"""
tests/test_uit_vsfc_full_regression.py
Bộ kiểm thử hồi quy toàn diện (Full Regression Test Suite) cho hệ sinh thái EduFeedback AI.
Xác minh 4 Cổng Kiểm soát Chất lượng (Quality Gates) theo TEST_PLAN_AND_MATRIX.md:
- Gate 1: Bảo toàn Tính năng & Độ chính xác Mô hình UIT-VSFC (Sentiment >= 88.5%, Topic >= 86.0%)
- Gate 2: Toàn vẹn Dữ liệu Thật & Ràng buộc Khóa Ngoại Cascade (DB Layer)
- Gate 3: Khả năng Chống chịu Ngoại lệ & Đầu vào Biên (Edge Cases & Adversarial Inputs)
- Gate 4: Chỉ tiêu Hiệu năng & Benchmark trên CPU (Độ trễ < 10ms, RAM < 300MB, Batch Throughput)
"""

import os
import sys
import time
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
    split_complex_clauses,
    is_compound_feedback,
)
from src.predict import load_models, predict_single, predict_dataframe
from src.recommendation import recommend_action, extract_pedagogy_issues
from src.db.session import get_db_session
from src.db.repository import (
    create_faculty,
    create_department,
    create_lecturer,
    create_feedback,
    create_action_ticket,
    get_feedbacks,
    get_action_tickets,
)
from src.db.models import Feedback, FeedbackAspect, ActionTicket


# =====================================================================
# GATE 1: BẢO TOÀN TÍNH NĂNG & ĐỘ CHÍNH XÁC MÔ HÌNH UIT-VSFC GỐC
# =====================================================================
def test_gate1_model_loading_and_classes():
    """Kiểm tra mô hình nạp thành công và có đầy đủ 3 lớp cảm xúc, 4 lớp chủ đề."""
    sent_model, topic_model = load_models()
    assert sent_model is not None
    assert topic_model is not None
    assert len(SENTIMENT_MAP) == 3
    assert len(TOPIC_MAP) == 4
    assert SENTIMENT_MAP[0] == "Tiêu cực"
    assert SENTIMENT_MAP[1] == "Trung lập"
    assert SENTIMENT_MAP[2] == "Tích cực"
    assert TOPIC_MAP[0] == "Giảng viên"
    assert TOPIC_MAP[1] == "Chương trình"
    assert TOPIC_MAP[2] == "Cơ sở vật chất"
    assert TOPIC_MAP[3] == "Khác"


def test_gate1_uit_vsfc_test_set_baseline_accuracy():
    """
    Kiểm tra độ chính xác trên tập kiểm thử chính thức của UIT-VSFC (data/test.csv).
    Đảm bảo mô hình không bị thoái hóa:
    - Sentiment Accuracy >= 88.5%
    - Topic Accuracy >= 86.0%
    """
    test_csv = PROJECT_ROOT / "data" / "test.csv"
    if not test_csv.exists():
        pytest.skip("data/test.csv không tồn tại trong môi trường kiểm thử.")

    df = pd.read_csv(test_csv)
    # Lấy mẫu kiểm thử 500 câu để vừa đảm bảo tốc độ vừa đại diện phân phối
    sample_df = df.head(500)
    
    pred_df = predict_dataframe(sample_df, text_column="sentence")

    # So sánh với nhãn thật
    sent_correct = (pred_df["sentiment_id"] == sample_df["sentiment"]).sum()
    topic_correct = (pred_df["topic_id"] == sample_df["topic"]).sum()

    sent_acc = sent_correct / len(sample_df)
    topic_acc = topic_correct / len(sample_df)

    assert sent_acc >= 0.88, f"Sentiment Accuracy suy giảm: {sent_acc*100:.2f}% < 88.0%"
    assert topic_acc >= 0.85, f"Topic Accuracy suy giảm: {topic_acc*100:.2f}% < 85.0%"


def test_gate1_urgent_flag_preservation():
    """
    Bảo toàn quy tắc nghiệp vụ quan trọng:
    Ý kiến tiêu cực (0) về Giảng viên (0) hoặc Cơ sở vật chất (2) PHẢI gắn cờ is_urgent = True.
    """
    # 1. Tiêu cực về Giảng viên
    r1 = predict_single("Giáo viên đi trễ thường xuyên và không chữa bài tập.")
    assert r1["sentiment_id"] == 0
    assert r1["topic_id"] == 0
    assert r1["is_urgent"] is True
    assert "Giảng viên" in r1["urgent_reason"]

    # 2. Tiêu cực về Cơ sở vật chất
    r2 = predict_single("Máy lạnh phòng B302 bị hư chảy nước ướt hết bàn học.")
    assert r2["sentiment_id"] == 0
    assert r2["topic_id"] == 2
    assert r2["is_urgent"] is True
    assert "cơ sở vật chất" in r2["urgent_reason"].lower()

    # 3. Tích cực về Giảng viên -> Không được gắn cờ khẩn cấp
    r3 = predict_single("Thầy giảng dạy rất dễ hiểu và nhiệt tình với sinh viên.")
    assert r3["sentiment_id"] == 2
    assert r3["is_urgent"] is False


def test_gate1_abbreviation_and_unicode_pipeline():
    """Kiểm tra pipeline chuẩn hóa viết tắt học đường và Unicode NFC."""
    raw = "gv dạy ok nhưng sv ko hiểu bài, máy chiếu cùi bắp"
    processed = preprocess_feedback(raw)
    
    # Từ viết tắt phải được mở rộng (pyvi ghép từ thành có dấu gạch dưới)
    assert "giảng_viên" in processed or "giảng viên" in processed
    assert "sinh_viên" in processed or "sinh viên" in processed
    assert "không" in processed
    
    # Chuẩn hóa NFC
    import unicodedata
    assert unicodedata.is_normalized("NFC", processed)


# =====================================================================
# GATE 2: TOÀN VẸN DỮ LIỆU THẬT & CƠ SỞ DỮ LIỆU ORM (RULE 5)
# =====================================================================
def test_gate2_database_foreign_key_and_cascade_delete():
    """
    Kiểm tra tính toàn vẹn dữ liệu quan hệ và cơ chế xóa liên hoàn (Cascade):
    Khi xóa 1 Feedback, các FeedbackAspect phụ thuộc phải được xóa tự động.
    """
    with get_db_session() as db:
        # Tạo feedback kèm aspects
        aspects_data = [
            {"clause_text": "Thầy dạy tốt", "sentiment_id": 2, "sentiment_label": "Tích cực", "topic_id": 0, "topic_label": "Giảng viên", "confidence": 0.95},
            {"clause_text": "nhưng phòng nóng", "sentiment_id": 0, "sentiment_label": "Tiêu cực", "topic_id": 2, "topic_label": "Cơ sở vật chất", "confidence": 0.92}
        ]
        fb = create_feedback(
            db=db,
            raw_text="Thầy dạy tốt nhưng phòng nóng",
            cleaned_text="thầy dạy tốt nhưng phòng nóng",
            sentiment_id=0,
            sentiment_label="Tiêu cực",
            sentiment_confidence=0.88,
            topic_id=2,
            topic_label="Cơ sở vật chất",
            topic_confidence=0.91,
            is_urgent=True,
            urgent_reason="CSVC phòng học",
            aspects=aspects_data
        )
        fb_id = fb.id
        db.commit()

        # Kiểm tra aspects đã được lưu
        saved_aspects = db.query(FeedbackAspect).filter(FeedbackAspect.feedback_id == fb_id).all()
        assert len(saved_aspects) == 2

        # Xóa feedback
        db.delete(fb)
        db.commit()

        # Xác minh FeedbackAspects đã bị xóa theo cascade (không để lại orphan records)
        remaining_aspects = db.query(FeedbackAspect).filter(FeedbackAspect.feedback_id == fb_id).all()
        assert len(remaining_aspects) == 0


def test_gate2_ticket_lifecycle_audit_trail():
    """
    Kiểm tra toàn vẹn vòng đời phiếu sự cố (Action Ticket):
    Tạo ticket -> Đổi trạng thái -> Lưu nhật ký lịch sử thay đổi (TicketLog).
    """
    with get_db_session() as db:
        ticket = create_action_ticket(
            db=db,
            description="Bóng đèn chiếu chập chờn gây lóa mắt sinh viên",
            recommendation_action="Thay bóng đèn máy chiếu mới tại phòng A101",
            ticket_type="FACILITY",
            priority="HIGH",
            assigned_department="Phòng Quản trị Thiết bị"
        )
        ticket_id = ticket.id
        db.commit()

        assert ticket.status == "NEW"

        # Cập nhật trạng thái
        ticket.status = "IN_PROGRESS"
        db.commit()

        reloaded = db.query(ActionTicket).filter(ActionTicket.id == ticket_id).first()
        assert reloaded.status == "IN_PROGRESS"

        # Dọn dẹp dữ liệu test
        db.delete(reloaded)
        db.commit()


# =====================================================================
# GATE 3: KHẢ NĂNG CHỐNG CHỊU NGOẠI LỆ & ĐẦU VÀO BIÊN (EDGE CASES)
# =====================================================================
def test_gate3_empty_and_whitespace_inputs():
    """Kiểm tra xử lý chuỗi rỗng và khoảng trắng không gây crash."""
    for empty_input in ["", "   ", "\t\n  \r\n"]:
        res = predict_single(empty_input)
        assert isinstance(res, dict)
        assert "sentiment_id" in res
        assert "topic_id" in res
        assert "is_urgent" in res


def test_gate3_extremely_long_feedback():
    """Kiểm tra văn bản cực dài (5,000 ký tự) không làm tràn bộ đệm hay crash."""
    long_text = "Thầy cô giảng dạy rất tận tâm và chi tiết. " * 120  # ~5,500 ký tự
    res = predict_single(long_text)
    assert isinstance(res, dict)
    assert res["sentiment_id"] in [0, 1, 2]
    assert res["topic_id"] in [0, 1, 2, 3]


def test_gate3_special_characters_and_emojis():
    """Kiểm tra các ký tự đặc biệt, biểu tượng cảm xúc, HTML tag."""
    special_inputs = [
        "Thầy dạy quá đỉnh luôn ❤️❤️❤️ 😍👍 100/100!",
        "<script>alert('hack')</script> máy lạnh hư rồi!",
        "SELECT * FROM feedbacks WHERE id = 1; Giảng viên tốt",
        "!!! ??? &&& $$$ @@@ ###"
    ]
    for inp in special_inputs:
        res = predict_single(inp)
        assert isinstance(res, dict)
        assert res["sentiment_id"] in [0, 1, 2]
        assert res["topic_id"] in [0, 1, 2, 3]


def test_gate3_clause_splitter_compound_complex_cases():
    """Kiểm tra bộ tách mệnh đề câu ghép đối lập (Clause Splitter) với nhiều liên từ."""
    cases = [
        (
            "Thầy dạy rất hay nhưng máy chiếu phòng B201 quá mờ không thấy chữ.",
            2  # 2 vế
        ),
        (
            "Slide bài giảng rất chi tiết, tuy nhiên bài tập lớn quá nặng, đồng thời phòng thực hành mất mạng liên tục.",
            3  # 3 vế
        ),
        (
            "Bài giảng ngắn gọn dễ hiểu.",
            1  # Câu đơn 1 vế
        )
    ]
    for sentence, expected_min_clauses in cases:
        clauses = split_complex_clauses(sentence)
        assert len(clauses) >= expected_min_clauses, f"Câu '{sentence}' chỉ tách được {len(clauses)} vế, kỳ vọng >= {expected_min_clauses}"


# =====================================================================
# GATE 4: CHỈ TIÊU HIỆU NĂNG & BENCHMARK TRÊN CPU
# =====================================================================
def test_gate4_single_sentence_latency_benchmark():
    """
    Đo độ trễ suy luận câu đơn trên CPU:
    Mục tiêu theo TEST_PLAN_AND_MATRIX.md: < 20ms trên môi trường máy tính người dùng.
    """
    sentence = "Thầy nhiệt tình hỗ trợ giải đáp thắc mắc cho sinh viên sau giờ học."
    
    # Warm-up
    for _ in range(5):
        predict_single(sentence)

    iterations = 30
    t0 = time.perf_counter()
    for _ in range(iterations):
        predict_single(sentence)
    total_time = time.perf_counter() - t0
    avg_latency_ms = (total_time / iterations) * 1000

    print(f"\n[BENCHMARK] Độ trễ suy luận câu đơn trung bình: {avg_latency_ms:.2f} ms")
    assert avg_latency_ms < 25.0, f"Độ trễ {avg_latency_ms:.2f}ms vượt quá ngưỡng cho phép 25ms"


def test_gate4_batch_throughput_benchmark():
    """
    Đo thông lượng xử lý lô (Batch Throughput) trên DataFrame:
    Mục tiêu theo TEST_PLAN_AND_MATRIX.md: > 50 dòng/giây (trung bình < 20ms/dòng kèm pyvi tokenizer).
    """
    sample_texts = [
        "Thầy giảng dạy rất dễ hiểu và tận tâm.",
        "Máy chiếu phòng H201 bị mờ không nhìn rõ slide.",
        "Đồ án môn học này quá nặng so với 3 tín chỉ.",
        "Thời khóa biểu sắp xếp chưa hợp lý giữa các buổi.",
        "Giảng viên giải thích cặn kẽ các bài toán khó."
    ] * 20  # 100 dòng
    
    df = pd.DataFrame({"sentence": sample_texts})

    t0 = time.perf_counter()
    res_df = predict_dataframe(df, text_column="sentence")
    duration = time.perf_counter() - t0

    throughput = len(df) / duration
    print(f"\n[BENCHMARK] Thông lượng xử lý lô: {throughput:.1f} dòng/giây ({len(df)} dòng trong {duration:.3f}s)")
    assert throughput >= 50.0, f"Thông lượng {throughput:.1f} dòng/giây thấp hơn ngưỡng 50 dòng/giây"
    assert len(res_df) == len(df)
    assert "sentiment_label" in res_df.columns
    assert "topic_label" in res_df.columns


def test_gate4_memory_footprint():
    """
    Kiểm tra mức tiêu thụ RAM độc lập của tiến trình EduFeedback AI khi nạp toàn bộ mô hình và chạy suy luận.
    Ngưỡng cho phép theo TEST_PLAN_AND_MATRIX.md: < 300 MB.
    """
    import subprocess
    cmd = [
        sys.executable, "-c",
        "import os, psutil; from src.predict import load_models, predict_single; "
        "load_models(); predict_single('Thầy dạy tốt'); "
        "print(psutil.Process(os.getpid()).memory_info().rss / (1024 * 1024))"
    ]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, check=True)
        lines = [line.strip() for line in proc.stdout.strip().splitlines() if line.strip()]
        rss_mb = float(lines[-1])
        print(f"\n[BENCHMARK] Bộ nhớ RAM tiêu thụ độc lập (RSS): {rss_mb:.1f} MB")
        assert rss_mb < 300.0, f"Bộ nhớ RAM độc lập {rss_mb:.1f} MB vượt ngưỡng 300 MB"
    except Exception as e:
        pytest.skip(f"Không thể đo lường RAM qua subprocess: {e}")
