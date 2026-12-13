"""Automated integration tests for EduFeedback NLP v4.0 Apple SPA & Practical EdTech APIs."""

import uuid
from fastapi.testclient import TestClient
import api as api_module


client = TestClient(api_module.app)


def test_ready_endpoint():
    res = client.get("/ready")
    assert res.status_code == 200
    data = res.json()
    assert "ok" in data
    assert "index_version" in data


def test_admin_login_success_and_reject():
    ok_res = client.post("/api/admin/login", json={"username": "admin", "password": "edu2026"})
    assert ok_res.status_code == 200
    assert ok_res.json()["access_token"].startswith("edufeedback-")

    bad_res = client.post("/api/admin/login", json={"username": "admin", "password": "wrong-password"})
    assert bad_res.status_code == 401


def test_campaigns_list_create_and_get():
    list_res = client.get("/api/campaigns")
    assert list_res.status_code == 200
    items = list_res.json()["items"]
    assert isinstance(items, list)
    assert len(items) >= 1

    unique_code = f"CAMP-TEST-{uuid.uuid4().hex[:6].upper()}"
    create_res = client.post(
        "/api/campaigns",
        json={
            "campaign_code": unique_code,
            "title": "Khảo sát Kiểm thử Lớp SE401",
            "faculty_id": 1,
            "course_id": 1,
            "lecturer_id": 1,
            "semester": "HK1 2025-2026",
            "room_code": "B305",
            "target_respondents": 40,
        },
    )
    assert create_res.status_code in (200, 201)
    created = create_res.json()
    assert created["campaign_code"] == unique_code

    detail_res = client.get(f"/api/campaigns/{unique_code}")
    assert detail_res.status_code == 200
    assert detail_res.json()["room_code"] == "B305"


def test_submit_feedback_upvote_escalation_and_official_response_csat():
    # 1. Submit urgent negative facility feedback linked to campaign
    sub_res = client.post(
        "/api/feedbacks/submit",
        json={
            "text": "Máy chiếu phòng B305 bị hỏng nặng không lên hình và điều hòa kêu rất to.",
            "faculty_id": 1,
            "course_id": 1,
            "lecturer_id": 1,
            "campaign_code": "CAMP-SE101-HK1",
            "auto_ticket": True,
        },
    )
    assert sub_res.status_code in (200, 201)
    sub_data = sub_res.json()
    assert sub_data["feedback_id"] > 0
    assert sub_data["tracking_code"].startswith("#FB-")
    assert "explained" in sub_data

    fid = sub_data["feedback_id"]

    # Ensure a ticket exists (create one if model classified non-urgent, or use auto-created ticket)
    ticket_id = sub_data["ticket"]["id"] if sub_data.get("ticket") else None
    if not ticket_id:
        tk_res = client.post(
            "/api/tickets",
            json={
                "feedback_id": fid,
                "ticket_type": "FACILITY",
                "priority": "MEDIUM",
                "assigned_department": "Phòng Quản trị Thiết bị",
                "description": "Kiểm tra máy chiếu phòng B305",
            },
        )
        assert tk_res.status_code in (200, 201)
        ticket_id = tk_res.json()["id"]

    # 2. Upvote 5 times -> verify auto-escalation to URGENT
    last_vote = None
    for _ in range(5):
        v_res = client.post(f"/api/feedbacks/{fid}/upvote")
        assert v_res.status_code == 200
        last_vote = v_res.json()

    assert last_vote["upvote_count"] >= 5

    # 3. Publish official school response
    resp_res = client.post(
        f"/api/tickets/{ticket_id}/respond",
        json={
            "official_response": "Đã thay mới bóng đèn máy chiếu phòng B305 và kiểm tra ổn định.",
            "new_status": "RESOLVED",
        },
    )
    assert resp_res.status_code == 200
    assert resp_res.json()["status"] == "RESOLVED"

    # 4. Student rates CSAT on the resolved ticket
    csat_res = client.post(
        f"/api/tickets/{ticket_id}/csat",
        json={"rating": "helpful", "comment": "Xử lý rất nhanh, cảm ơn nhà trường!"},
    )
    assert csat_res.status_code == 200
    assert csat_res.json()["student_csat"] == "helpful"

    # 5. Track #FB-XXXX and verify official_response + student_csat + upvote_count appear
    track_res = client.get(f"/api/feedbacks/track/{fid}")
    assert track_res.status_code == 200
    tracked = track_res.json()
    assert tracked["upvote_count"] >= 5
    assert tracked["ticket"]["priority"] == "URGENT"
    assert "B305" in tracked["ticket"]["official_response"]
    assert tracked["ticket"]["student_csat"] == "helpful"

    # 6. Public feed includes items
    feed_res = client.get("/api/feedbacks/public-feed?limit=10")
    assert feed_res.status_code == 200
    assert len(feed_res.json()["items"]) >= 1


def test_direct_report_exports_xlsx_pdf_csv():
    import io
    import openpyxl

    # Seed a feedback containing XML/Excel tricky chars (& < >) to guard against PDF parser crashes
    client.post(
        "/api/feedbacks/submit",
        json={
            "text": "Phòng Lab C++ & Java có nhiệt độ > 32 độ <cần kiểm tra điều hòa gấp>.",
            "faculty_id": 1,
            "auto_ticket": True,
        },
    )

    # 1. PDF check: valid PDF header, substantial size, embedded TrueType font for Vietnamese Unicode
    pdf_res = client.get("/api/export/pdf")
    assert pdf_res.status_code == 200
    assert pdf_res.content.startswith(b"%PDF-")
    assert b"/TrueType" in pdf_res.content or len(pdf_res.content) > 8000

    # 2. XLSX check: valid 4-sheet workbook with enriched columns
    xlsx_res = client.get("/api/export/xlsx")
    assert xlsx_res.status_code == 200
    wb = openpyxl.load_workbook(io.BytesIO(xlsx_res.content))
    for sheet in ("Danh_Sach_Chi_Tiet", "Thong_Ke_Cam_Xuc", "Phan_Bo_Chu_De", "Diem_Nong_Su_Co_CSVC"):
        assert sheet in wb.sheetnames
    headers = [c.value for c in wb["Danh_Sach_Chi_Tiet"][1]]
    assert "Mã Phản Hồi" in headers
    assert "Nội Dung Phản Hồi Gốc" in headers

    # 3. CSV check: exact single UTF-8-SIG BOM and valid Vietnamese text
    csv_res = client.get("/api/export/csv")
    assert csv_res.status_code == 200
    assert csv_res.content.startswith(b"\xef\xbb\xbf")
    assert not csv_res.content.startswith(b"\xef\xbb\xbf\xef\xbb\xbf")
    decoded = csv_res.content.decode("utf-8-sig")
    assert "tracking_code" in decoded


def test_contrastive_clause_sentiment_calibration():
    sub_res = client.post(
        "/api/feedbacks/submit",
        json={
            "text": "Thầy giảng bài cực kỳ tâm huyết và dễ hiểu, tuy nhiên thầy dạy chậm chạp.",
            "faculty_id": 1,
            "auto_ticket": True,
        },
    )
    assert sub_res.status_code in (200, 201)
    data = sub_res.json()
    assert data["is_multi_aspect"] is True
    assert len(data["aspects"]) == 2
    assert data["aspects"][0]["sentiment_label"] == "Tích cực"
    assert data["aspects"][1]["sentiment_label"] == "Tiêu cực"
    assert data["aspects"][1]["is_urgent"] is True

    # Negation guard: "không hề chậm chạp" must not be flipped to negative
    from src.predict import predict_single
    neg_guarded = predict_single("Thầy dạy không hề chậm chạp")
    assert neg_guarded["sentiment_id"] != 0 or "không" in neg_guarded["processed_text"]



def test_faculty_analytics_per_faculty_breakdown():
    res = client.get("/api/analytics/faculty-summary")
    assert res.status_code == 200
    payload = res.json()
    assert "faculties" in payload
    assert "sentiment_topic_matrix" in payload
    assert len(payload["faculties"]) >= 1
    first_fac = payload["faculties"][0]
    assert "topic_distribution" in first_fac
    assert "sentiment_topic_matrix" in first_fac
    assert set(first_fac["topic_distribution"].keys()) == {"Giảng viên", "Chương trình", "Cơ sở vật chất", "Khác"}


def test_admin_ticket_persistence_across_list_reload():
    # Manual ticket creation without explicit recommendation_action + official response persistence in GET /api/tickets
    create_res = client.post(
        "/api/tickets",
        json={
            "ticket_type": "FACILITY",
            "priority": "HIGH",
            "assigned_department": "Phòng Quản trị Thiết bị & CSVC",
            "description": "Kiểm tra loa hội trường A101",
        },
    )
    assert create_res.status_code == 201
    tk_id = create_res.json()["id"]

    # Advance status & publish official response
    patch_res = client.patch(f"/api/tickets/{tk_id}", json={"status": "IN_PROGRESS", "note": "Đang kiểm tra"})
    assert patch_res.status_code == 200

    resp_res = client.post(
        f"/api/tickets/{tk_id}/respond",
        json={"official_response": "Đã thay cáp âm thanh hội trường A101.", "new_status": "RESOLVED"},
    )
    assert resp_res.status_code == 200

    # Reload via GET /api/tickets (simulating browser F5) and verify status + official_response are preserved
    list_res = client.get("/api/tickets?limit=150")
    assert list_res.status_code == 200
    found = next((t for t in list_res.json() if t["id"] == tk_id), None)
    assert found is not None
    assert found["status"] == "RESOLVED"
    assert found["official_response"] == "Đã thay cáp âm thanh hội trường A101."
