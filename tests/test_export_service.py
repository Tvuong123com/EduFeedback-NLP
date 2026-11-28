"""
Tests for Management Export Service (Excel 4-Sheets, Executive PDF with Unicode, UTF-8-SIG CSV).
"""

import io
import openpyxl
import pandas as pd
import pytest

from src.ui.export_service import (
    generate_multi_sheet_excel,
    generate_executive_pdf_report,
    generate_utf8_sig_csv,
)


@pytest.fixture
def sample_export_data():
    data = [
        {
            "feedback_text": "Máy chiếu phòng C301 bị mờ và quạt hỏng quá nóng",
            "sentiment_label": "Tiêu cực",
            "topic_label": "Cơ sở vật chất",
            "urgency_level": "P1",
            "sentiment_score": 0.95,
            "topic_score": 0.98,
            "clause_count": 2,
            "source_type": "survey",
        },
        {
            "feedback_text": "Thầy giảng rất nhiệt tình và bài tập thực tế",
            "sentiment_label": "Tích cực",
            "topic_label": "Giảng viên",
            "urgency_level": "P4",
            "sentiment_score": 0.92,
            "topic_score": 0.89,
            "clause_count": 1,
            "source_type": "survey",
        },
        {
            "feedback_text": "Chương trình đào tạo tương đối ổn định",
            "sentiment_label": "Trung lập",
            "topic_label": "Chương trình đào tạo",
            "urgency_level": "P4",
            "sentiment_score": 0.60,
            "topic_score": 0.75,
            "clause_count": 1,
            "source_type": "survey",
        },
    ]
    df = pd.DataFrame(data)
    stats = {
        "total_feedbacks": 3,
        "sentiment_counts": {"Tiêu cực": 1, "Tích cực": 1, "Trung lập": 1},
        "topic_counts": {"Cơ sở vật chất": 1, "Giảng viên": 1, "Chương trình đào tạo": 1},
        "p1_urgent_count": 1,
    }
    return df, stats


class TestExportService:
    def test_generate_utf8_sig_csv(self, sample_export_data):
        df, _ = sample_export_data
        csv_bytes = generate_utf8_sig_csv(df)

        assert isinstance(csv_bytes, bytes)
        assert len(csv_bytes) > 0
        # Must start with UTF-8 BOM (\xef\xbb\xbf)
        assert csv_bytes.startswith(b"\xef\xbb\xbf")

        # Decode and verify Vietnamese strings
        decoded = csv_bytes.decode("utf-8-sig")
        assert "Máy chiếu phòng C301" in decoded
        assert "Thầy giảng rất nhiệt tình" in decoded
        assert "Cơ sở vật chất" in decoded

    def test_generate_utf8_sig_csv_empty(self):
        empty_df = pd.DataFrame()
        csv_bytes = generate_utf8_sig_csv(empty_df)
        assert csv_bytes.startswith(b"\xef\xbb\xbf")

    def test_generate_multi_sheet_excel(self, sample_export_data):
        df, stats = sample_export_data
        excel_bytes = generate_multi_sheet_excel(df, stats)

        assert isinstance(excel_bytes, bytes)
        assert len(excel_bytes) > 1000

        # Load with openpyxl
        wb = openpyxl.load_workbook(io.BytesIO(excel_bytes))
        sheet_names = wb.sheetnames

        expected_sheets = [
            "Danh_Sach_Chi_Tiet",
            "Thong_Ke_Cam_Xuc",
            "Phan_Bo_Chu_De",
            "Diem_Nong_Su_Co_CSVC",
        ]
        for sheet in expected_sheets:
            assert sheet in sheet_names, f"Sheet '{sheet}' should exist in workbook"

        # Check detail sheet has data rows
        ws_detail = wb["Danh_Sach_Chi_Tiet"]
        assert ws_detail.max_row >= 4  # Header + 3 data rows

        # Check P1 incident sheet
        ws_p1 = wb["Diem_Nong_Su_Co_CSVC"]
        assert ws_p1.max_row >= 2  # Header + at least 1 P1 row

        # Check header fill color (navy #1E293B)
        header_cell = ws_detail.cell(row=1, column=1)
        assert header_cell.fill.start_color.rgb in ["001E293B", "1E293B"]
        assert header_cell.font.bold is True

    def test_generate_multi_sheet_excel_empty(self):
        empty_df = pd.DataFrame()
        excel_bytes = generate_multi_sheet_excel(empty_df, {})
        assert isinstance(excel_bytes, bytes)
        assert len(excel_bytes) > 500
        wb = openpyxl.load_workbook(io.BytesIO(excel_bytes))
        assert "Danh_Sach_Chi_Tiet" in wb.sheetnames

    def test_generate_executive_pdf_report(self, sample_export_data):
        df, stats = sample_export_data
        pdf_bytes = generate_executive_pdf_report(df, stats)

        assert isinstance(pdf_bytes, bytes)
        # PDF signature starts with %PDF-
        assert pdf_bytes.startswith(b"%PDF-")
        # Multi-page or detailed executive PDF should be substantial
        assert len(pdf_bytes) > 2000

    def test_generate_executive_pdf_report_empty(self):
        empty_df = pd.DataFrame()
        pdf_bytes = generate_executive_pdf_report(empty_df, {})
        assert isinstance(pdf_bytes, bytes)
        assert pdf_bytes.startswith(b"%PDF-")
