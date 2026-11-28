"""
Bộ kiểm thử toàn diện cho các tính năng thực tiễn v3.0 & Giao diện Aurora Bento Liquid Glass:
1. Giải thích từ khóa TF-IDF x SVM (Explainable AI) & Kiểm định chất lượng phản hồi (Triage)
2. Tự động gắn kết Lớp học phần, Tra cứu mã #FB khép kín, Giám sát SLA & Hậu kiểm Active Learning
3. Các REST API Endpoints mới v3.0 trên FastAPI
4. Kiểm thử chặn hồi quy lỗi truyền ngược tham số `recommend_action` trong Export/Batch
5. Kiểm thử các thành phần giao diện Aurora Bento Command Shell v3.0
"""

import pandas as pd
import pytest
from fastapi.testclient import TestClient

from api import app
from src.predict import explain_prediction, triage_feedback_quality
from src.db.session import get_db_session
from src.db.repository import (
    resolve_or_create_class_section,
    create_feedback,
    create_action_ticket,
    get_feedback_tracking_detail,
    get_sla_monitoring_summary,
    get_faculty_analytics_summary,
)
from src.ui.components import (
    render_top_command_bar,
    render_section_banner,
    render_keyword_chips,
    render_triage_badge,
    render_lifecycle_stepper,
    render_kanban_ticket_card,
)
from src.ui.export_service import generate_multi_sheet_excel

client = TestClient(app)


def test_explain_prediction_and_quality_triage():
    """Kiểm tra giải thích trọng số từ khóa TF-IDF x SVM và chấm điểm chất lượng câu phản hồi."""
    text = "Phòng học B102 máy chiếu bị mờ nghiêm trọng và điều hòa hỏng nóng quá."
    res = explain_prediction(text, top_k=5)

    assert res["sentiment_label"] == "Tiêu cực"
    assert res["topic_label"] == "Cơ sở vật chất"
    assert isinstance(res["sentiment_keywords"], list)
    assert isinstance(res["topic_keywords"], list)
    assert len(res["topic_keywords"]) >= 1
    assert res["triage"]["quality_status"] in ("VALID", "LOW_CONFIDENCE_REVIEW")
    assert res["triage"]["quality_score"] >= 40

    short_triage = triage_feedback_quality("ok")
    assert short_triage["quality_status"] == "UNINFORMATIVE"
    assert short_triage["needs_human_review"] is True


def test_closed_loop_tracking_and_class_section_linking():
    """Kiểm tra gắn kết Lớp học phần tự động và tra cứu mã phản hồi khép kín #FB."""
    with get_db_session() as db:
        cs = resolve_or_create_class_section(db, faculty_id=1, semester_code="HK1-2026-2027")
        assert cs is not None
        fb = create_feedback(
            db=db,
            raw_text="Ổ điện phòng B102 chập cháy bốc mùi khét nguy hiểm.",
            cleaned_text="ổ_điện phòng b102 chập cháy bốc mùi khét nguy_hiểm",
            sentiment_id=0,
            sentiment_label="Tiêu cực",
            sentiment_confidence=0.96,
            topic_id=2,
            topic_label="Cơ sở vật chất",
            topic_confidence=0.94,
            is_urgent=True,
            urgent_reason="Nguy cơ mất an toàn điện",
            class_section_id=cs.id,
        )
        tk = create_action_ticket(
            db=db,
            feedback_id=fb.id,
            ticket_type="FACILITY",
            priority="URGENT",
            assigned_department="Phòng Quản trị Thiết bị & CSVC",
            description=fb.raw_text,
            recommendation_action="Ngắt atomat và thay ổ cắm chống cháy nổ trong 4h.",
        )
        fb_id = fb.id
        tk_id = tk.id

    # Kiểm tra qua API tra cứu khép kín
    track_res = client.get(f"/api/feedbacks/track/{fb_id}")
    assert track_res.status_code == 200
    data = track_res.json()
    assert data["tracking_code"] == f"#FB-{fb_id:04d}"
    assert data["ticket"] is not None
    assert data["ticket"]["ticket_id"] == tk_id
    assert data["ticket"]["sla"]["sla_status"] in ("ON_TRACK", "AT_RISK", "BREACHED")


def test_v3_practical_api_endpoints():
    """Kiểm tra toàn bộ nhóm API thực tiễn v3.0: Explain, SLA Summary, Faculty Summary, QA Review Queue."""
    # 1. /predict/explain
    exp_res = client.post("/predict/explain", json={"text": "Thầy giảng bài rất nhiệt tình và dễ hiểu."})
    assert exp_res.status_code == 200
    exp_json = exp_res.json()
    assert "sentiment_keywords" in exp_json
    assert "topic_keywords" in exp_json
    assert "triage" in exp_json

    # 2. /api/tickets/sla-summary
    sla_res = client.get("/api/tickets/sla-summary")
    assert sla_res.status_code == 200
    sla_json = sla_res.json()
    assert "sla_compliance_rate" in sla_json
    assert "breached_count" in sla_json
    assert "on_track_count" in sla_json

    # 3. /api/analytics/faculty-summary
    fac_res = client.get("/api/analytics/faculty-summary")
    assert fac_res.status_code == 200
    fac_json = fac_res.json()
    assert "faculties" in fac_json
    assert len(fac_json["faculties"]) >= 1

    # 4. /api/feedbacks/review-queue & verify
    with get_db_session() as db:
        ambig_fb = create_feedback(
            db=db,
            raw_text="Môn học bình thường có phần hơi dài.",
            cleaned_text="môn_học bình_thường có phần hơi dài",
            sentiment_id=1,
            sentiment_label="Trung lập",
            sentiment_confidence=0.52,
            topic_id=1,
            topic_label="Chương trình",
            topic_confidence=0.58,
            is_urgent=False,
        )
        ambig_id = ambig_fb.id

    q_res = client.get("/api/feedbacks/review-queue?threshold=0.65")
    assert q_res.status_code == 200
    assert any(item["id"] == ambig_id for item in q_res.json()["items"])

    ver_res = client.patch(
        f"/api/feedbacks/{ambig_id}/verify",
        json={"sentiment_id": 0, "topic_id": 1},
    )
    assert ver_res.status_code == 200
    ver_json = ver_res.json()
    assert ver_json["verified"] is True
    assert ver_json["sentiment_confidence"] == 1.0
    assert ver_json["sentiment_label"] == "Tiêu cực"


def test_export_excel_facility_recommendation_not_swapped():
    """Chặn hồi quy lỗi đảo ngược tham số sentiment_id và topic_id khi xuất báo cáo Excel."""
    df = pd.DataFrame([
        {
            "sentence": "Máy chiếu phòng B102 hỏng không lên hình.",
            "sentiment_label": "Tiêu cực",
            "sentiment_confidence": 0.95,
            "topic_label": "Cơ sở vật chất",
            "topic_confidence": 0.93,
            "is_urgent": True,
            "urgent_reason": "Sự cố cơ sở vật chất",
        }
    ])
    excel_bytes = generate_multi_sheet_excel(df)
    assert len(excel_bytes) > 1000
    import io
    detail_sheet = pd.read_excel(io.BytesIO(excel_bytes), sheet_name="Danh_Sach_Chi_Tiet")
    rec_text = str(detail_sheet.iloc[0]["Khuyến Nghị Hành Động (AI)"])
    assert "máy chiếu" in rec_text.lower() or "bảo trì" in rec_text.lower()
    assert "xuất sắc của giảng viên" not in rec_text.lower()


def test_aurora_bento_v3_ui_components():
    """Kiểm tra render các thành phần giao diện Aurora Bento Liquid Glass v3.0."""
    cmd_html = render_top_command_bar("Cổng Tiếng nói Sinh viên", "SE", "HK1-2026-2027", 150, 3, 92.5)
    assert "aurora-command-bar" in cmd_html
    assert "EDUFEEDBACK v3.0" in cmd_html

    sec_html = render_section_banner("Tiêu đề Bento", "Mô tả phân hệ", "Ready", "dashboard")
    assert "bento-section-header" in sec_html
    assert "<svg" in sec_html

    chips_html = render_keyword_chips([{"term": "máy chiếu", "impact": 0.85}], [{"term": "phòng học", "impact": 0.72}])
    assert "xai-chip" in chips_html
    assert "máy chiếu" in chips_html

    triage_html = render_triage_badge({"quality_status": "VALID", "quality_score": 88, "review_reason": ""})
    assert "88/100" in triage_html

    stepper_html = render_lifecycle_stepper("IN_PROGRESS")
    assert "lifecycle-stepper" in stepper_html
    assert "2. Đang xử lý" in stepper_html

    kanban_html = render_kanban_ticket_card(
        ticket_id=9,
        ticket_type="FACILITY",
        priority="URGENT",
        description="Hỏng máy chiếu",
        action_plan="Thay bóng đèn",
        sla_status="BREACHED",
        sla_detail="(+2.5h)",
    )
    assert "QUÁ HẠN SLA" in kanban_html

    # Chặn hồi quy lỗi dòng trống thụt lề >= 4 spaces biến thẻ KPI thành Markdown code block
    from src.ui.components import render_executive_kpi_card
    kpi_no_trend = render_executive_kpi_card("TỔNG PHIẾU", "148", "Ghi chú", trend_badge=None)
    assert "\n\n" not in kpi_no_trend and "\n    <" not in kpi_no_trend


def test_streamlit_apptest_all_workspaces_runtime():
    """Kiểm thử chạy thật toàn bộ 5 không gian làm việc của app.py qua Streamlit AppTest (0 runtime exceptions)."""
    from pathlib import Path
    from streamlit.testing.v1 import AppTest

    app_file = Path(__file__).resolve().parent.parent / "app.py"
    at = AppTest.from_file(app_file, default_timeout=30).run()
    assert not at.exception, f"Lỗi khởi chạy app.py: {at.exception}"

    workspaces = at.sidebar.radio[0].options
    assert len(workspaces) == 5

    # Kiểm thử gửi phản hồi thực tế ngay trên Cổng Sinh viên
    at.text_area[0].set_value("Thầy dạy rất nhiệt tình nhưng máy chiếu phòng B102 mờ quá.").run()
    at.button[0].click().run()
    assert not at.exception, f"Lỗi phân tích AI trực tiếp trên UI: {at.exception}"

    # Duyệt lần lượt qua cả 5 không gian nghiệp vụ
    for ws in workspaces:
        at.sidebar.radio[0].set_value(ws).run()
        assert not at.exception, f"Lỗi khi chuyển sang không gian '{ws}': {at.exception}"

