"""
Module cung cấp dịch vụ xuất báo cáo quản trị đa định dạng (Export Service).
Hỗ trợ:
1. Excel đa trang (.xlsx) 4 Sheets bằng openpyxl (Chi tiết, Cảm xúc, Chủ đề, Điểm nóng sự cố) kèm định dạng bảng chuyên nghiệp.
2. Báo cáo PDF Tóm tắt Điều hành (Executive Summary PDF) bằng reportlab chuẩn A4, hỗ trợ đầy đủ tiếng Việt Unicode.
3. CSV chuẩn UTF-8-SIG (có BOM) tương thích 100% Microsoft Excel tiếng Việt không lỗi font.
"""

import html
import io
import os
import re
from datetime import datetime
from typing import Dict, List, Optional, Any, Tuple

import pandas as pd
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

from src.recommendation import recommend_action


# Ký tự điều khiển XML/Excel không hợp lệ trong openpyxl & ReportLab
_ILLEGAL_CTRL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")


def _sanitize_text(val: Any) -> str:
    """Làm sạch ký tự điều khiển ẩn gây lỗi openpyxl IllegalCharacterError hoặc lỗi parser PDF."""
    if val is None:
        return ""
    try:
        if pd.isna(val):
            return ""
    except Exception:
        pass
    return _ILLEGAL_CTRL_RE.sub("", str(val)).strip()


def _safe_excel_text(val: Any) -> str:
    """Ngăn chuỗi bắt đầu bằng '=' hoặc '@' bị Excel hiểu nhầm là công thức lỗi khi mở tệp."""
    s = _sanitize_text(val)
    if s.startswith(("=", "@")):
        return "'" + s
    return s


def _xml_escape(val: Any) -> str:
    """Escape ký tự đặc biệt XML (&, <, >) trước khi đưa vào ReportLab Paragraph."""
    return html.escape(_sanitize_text(val), quote=False)


def _is_row_urgent(row: pd.Series) -> bool:
    if "is_urgent" in row and pd.notna(row["is_urgent"]):
        if bool(row["is_urgent"]):
            return True
    urg_lvl = _sanitize_text(row.get("urgency_level", "")).upper()
    return urg_lvl in ("P1", "URGENT", "HIGH")


def _extract_feedback_text(row: pd.Series) -> str:
    for col in ("sentence", "raw_text", "original_text", "feedback_text", "text"):
        if col in row and pd.notna(row[col]):
            s = _sanitize_text(row[col])
            if s:
                return s
    return ""


def _extract_confidence(row: pd.Series, candidates: Tuple[str, ...]) -> float:
    for col in candidates:
        if col in row and pd.notna(row[col]):
            try:
                val = float(row[col])
                return val / 100.0 if val > 1.0 else val
            except (TypeError, ValueError):
                continue
    return 0.0


def _normalize_topic_name(label: str) -> str:
    s = _sanitize_text(label)
    if s in ("Chương trình", "Chương trình đào tạo"):
        return "Chương trình"
    if s in ("Giảng viên", "Cơ sở vật chất", "Khác"):
        return s
    return "Khác"


# =====================================================================
# 1. ĐĂNG KÝ FONT TIẾNG VIỆT CHO REPORTLAB (KÈM FONT FAMILY MAPPING)
# =====================================================================
_FONT_NAME = "Helvetica"
_FONT_BOLD_NAME = "Helvetica-Bold"


def _setup_vietnamese_pdf_fonts() -> Tuple[str, str]:
    """Tự động dò tìm, đăng ký font TrueType tiếng Việt và ánh xạ FontFamily cho thẻ <b>/<i>."""
    global _FONT_NAME, _FONT_BOLD_NAME
    if _FONT_NAME != "Helvetica":
        return _FONT_NAME, _FONT_BOLD_NAME

    candidate_fonts = [
        ("ArialVN", "C:/Windows/Fonts/arial.ttf", "ArialVN-Bold", "C:/Windows/Fonts/arialbd.ttf"),
        ("TahomaVN", "C:/Windows/Fonts/tahoma.ttf", "TahomaVN-Bold", "C:/Windows/Fonts/tahomabd.ttf"),
        ("SegoeVN", "C:/Windows/Fonts/segoeui.ttf", "SegoeVN-Bold", "C:/Windows/Fonts/segoeuib.ttf"),
        (
            "DejaVuVN",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "DejaVuVN-Bold",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        ),
        (
            "DejaVuTTF",
            "/usr/share/fonts/TTF/DejaVuSans.ttf",
            "DejaVuTTF-Bold",
            "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
        ),
        (
            "LiberationVN",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
            "LiberationVN-Bold",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        ),
        (
            "MacArialVN",
            "/System/Library/Fonts/Supplemental/Arial.ttf",
            "MacArialVN-Bold",
            "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
        ),
    ]

    for regular_name, regular_path, bold_name, bold_path in candidate_fonts:
        if os.path.exists(regular_path):
            try:
                pdfmetrics.registerFont(TTFont(regular_name, regular_path))
                if os.path.exists(bold_path):
                    pdfmetrics.registerFont(TTFont(bold_name, bold_path))
                    resolved_bold = bold_name
                else:
                    resolved_bold = regular_name

                pdfmetrics.registerFontFamily(
                    regular_name,
                    normal=regular_name,
                    bold=resolved_bold,
                    italic=regular_name,
                    boldItalic=resolved_bold,
                )
                _FONT_NAME = regular_name
                _FONT_BOLD_NAME = resolved_bold
                break
            except Exception:
                continue

    return _FONT_NAME, _FONT_BOLD_NAME


_setup_vietnamese_pdf_fonts()


# =====================================================================
# 2. XUẤT EXCEL ĐA TRANG (MULTI-SHEET EXCEL 4 SHEETS)
# =====================================================================

def generate_multi_sheet_excel(df: pd.DataFrame, stats: Optional[Dict[str, Any]] = None) -> bytes:
    """
    Tạo tệp Excel đa trang (.xlsx) 4 Sheets với định dạng bảng chuyên nghiệp:
    - Sheet 1: Danh_Sach_Chi_Tiet
    - Sheet 2: Thong_Ke_Cam_Xuc
    - Sheet 3: Phan_Bo_Chu_De
    - Sheet 4: Diem_Nong_Su_Co_CSVC
    """
    output = io.BytesIO()
    safe_df = df.copy() if isinstance(df, pd.DataFrame) else pd.DataFrame()
    has_enriched_meta = any(c in safe_df.columns for c in ("tracking_code", "faculty_name", "ticket_code"))

    # Chuẩn bị Sheet 1: Chi tiết
    detail_records: List[Dict[str, Any]] = []
    urgent_records: List[Dict[str, Any]] = []

    for stt, (_, row) in enumerate(safe_df.iterrows(), 1):
        text_val = _extract_feedback_text(row)
        cleaned_val = _sanitize_text(row.get("processed_sentence", row.get("cleaned_text", text_val))) or text_val
        sent_label = _sanitize_text(row.get("sentiment_label", "Trung lập")) or "Trung lập"
        sent_conf = _extract_confidence(row, ("sentiment_confidence", "sentiment_conf", "sentiment_score"))
        raw_topic = _sanitize_text(row.get("topic_label", "Khác")) or "Khác"
        norm_topic = _normalize_topic_name(raw_topic)
        topic_conf = _extract_confidence(row, ("topic_confidence", "topic_conf", "topic_score"))
        is_urgent = _is_row_urgent(row)
        urgent_reason = _sanitize_text(row.get("urgent_reason", "")) if is_urgent else ""

        rec = ""
        if is_urgent or sent_label == "Tiêu cực":
            t_id = 0 if norm_topic == "Giảng viên" else (1 if norm_topic == "Chương trình" else (2 if norm_topic == "Cơ sở vật chất" else 3))
            s_id = 0 if sent_label == "Tiêu cực" else (2 if sent_label == "Tích cực" else 1)
            rec_obj = recommend_action(text_val, sentiment_id=s_id, topic_id=t_id, is_urgent=is_urgent)
            rec = f"{rec_obj.title}: {rec_obj.action_plan}"

        record: Dict[str, Any] = {"STT": stt}
        if has_enriched_meta:
            record["Mã Phản Hồi"] = _sanitize_text(row.get("tracking_code", f"#FB-{stt:04d}"))
            record["Khoa / Đơn Vị"] = _safe_excel_text(row.get("faculty_name", "Toàn trường"))
            record["Học Phần"] = _safe_excel_text(row.get("course_name", "Khảo sát chung"))
            record["Giảng Viên"] = _safe_excel_text(row.get("lecturer_name", "Chưa gắn GV"))

        record.update({
            "Nội Dung Phản Hồi Gốc": _safe_excel_text(text_val),
            "Văn Bản Sau Tiền Xử Lý": _safe_excel_text(cleaned_val),
            "Cảm Xúc": sent_label,
            "Độ Tin Cậy Cảm Xúc (%)": round(sent_conf * 100, 1),
            "Chủ Đề": norm_topic,
            "Độ Tin Cậy Chủ Đề (%)": round(topic_conf * 100, 1),
            "Khẩn Cấp": "CÓ (SLA 24h)" if is_urgent else "Không",
            "Lý Do Khẩn Cấp": _safe_excel_text(urgent_reason),
            "Khuyến Nghị Hành Động (AI)": _safe_excel_text(rec),
        })

        if has_enriched_meta:
            record["Lượt Đồng Tình (+1)"] = int(row.get("upvote_count", 0) or 0)
            record["Mã Phiếu SLA"] = _sanitize_text(row.get("ticket_code", ""))
            record["Trạng Thái Phiếu"] = _sanitize_text(row.get("ticket_status", ""))
            record["Phản Hồi Chính Thức"] = _safe_excel_text(row.get("official_response", ""))
            record["Thời Gian Gửi"] = _sanitize_text(row.get("created_at", ""))

        detail_records.append(record)

        if is_urgent:
            tk_code = _sanitize_text(row.get("ticket_code", "")) or f"#TICK-{1000 + len(urgent_records) + 1}"
            tk_prio = _sanitize_text(row.get("ticket_priority", ""))
            if not tk_prio:
                tk_prio = "URGENT" if any(w in text_val.lower() for w in ("chập điện", "cháy", "nguy hiểm", "sập")) else "HIGH"
            sla = "4 - 8 giờ" if tk_prio == "URGENT" else "24 giờ"
            assigned_dept = _sanitize_text(row.get("assigned_department", "")) or (
                "Phòng Quản trị Thiết bị" if norm_topic == "Cơ sở vật chất" else "Ban Chủ nhiệm Khoa"
            )
            tk_status = _sanitize_text(row.get("ticket_status", "")) or "NEW"

            urgent_records.append({
                "Mã Phiếu": tk_code,
                "Nội Dung Bức Xúc Phản Ánh": _safe_excel_text(text_val),
                "Chủ Đề": norm_topic,
                "Lý Do Khẩn Cấp": _safe_excel_text(urgent_reason or "Sự cố kỹ thuật / sư phạm cần xử lý gấp"),
                "Mức Độ Ưu Tiên": tk_prio,
                "Thời Hạn SLA": sla,
                "Đơn Vị Phụ Trách Tiếp Nhận": assigned_dept,
                "Trạng Thái Xử Lý": tk_status,
            })

    df_detail = pd.DataFrame(detail_records) if detail_records else pd.DataFrame(
        columns=["STT", "Nội Dung Phản Hồi Gốc", "Cảm Xúc", "Chủ Đề", "Khẩn Cấp", "Khuyến Nghị Hành Động (AI)"]
    )

    # Chuẩn bị Sheet 2: Thống kê Cảm xúc
    total_rows = len(safe_df)
    denom = max(1, total_rows)
    sent_series = safe_df["sentiment_label"].astype(str) if "sentiment_label" in safe_df.columns else pd.Series(dtype=str)
    pos_cnt = int((sent_series == "Tích cực").sum())
    neu_cnt = int((sent_series == "Trung lập").sum())
    neg_cnt = int((sent_series == "Tiêu cực").sum())
    edu_nps = round(((pos_cnt - neg_cnt) / denom) * 100, 1) if total_rows > 0 else 0.0

    df_sentiment = pd.DataFrame([
        {"Trạng Thái Cảm Xúc": "Tích cực (Hài lòng)", "Số Lượng": pos_cnt, "Tỷ Lệ (%)": round(pos_cnt / denom * 100, 2) if total_rows else 0.0, "Ghi Chú Đánh Giá": "Điểm sáng trải nghiệm, tiếp tục nhân rộng"},
        {"Trạng Thái Cảm Xúc": "Trung lập (Góp ý)", "Số Lượng": neu_cnt, "Tỷ Lệ (%)": round(neu_cnt / denom * 100, 2) if total_rows else 0.0, "Ghi Chú Đánh Giá": "Ý kiến xây dựng cần tiếp thu"},
        {"Trạng Thái Cảm Xúc": "Tiêu cực (Bức xúc)", "Số Lượng": neg_cnt, "Tỷ Lệ (%)": round(neg_cnt / denom * 100, 2) if total_rows else 0.0, "Ghi Chú Đánh Giá": "Cần ưu tiên xử lý khắc phục"},
        {"Trạng Thái Cảm Xúc": "TỔNG CỘNG / CHỈ SỐ EDU-NPS", "Số Lượng": total_rows, "Tỷ Lệ (%)": 100.0 if total_rows else 0.0, "Ghi Chú Đánh Giá": f"Chỉ số Edu-NPS toàn trường: {edu_nps:+} điểm"},
    ])

    # Chuẩn bị Sheet 3: Phân bố Chủ đề
    norm_topics = (
        safe_df["topic_label"].apply(_normalize_topic_name)
        if "topic_label" in safe_df.columns
        else pd.Series(dtype=str)
    )
    topic_counts = norm_topics.value_counts()
    topic_dept_map = {
        "Giảng viên": "Ban Chủ nhiệm Khoa & Bộ môn",
        "Chương trình": "Phòng Đào tạo & Hội đồng Khoa học",
        "Cơ sở vật chất": "Phòng Quản trị Thiết bị",
        "Khác": "Phòng Công tác Sinh viên & ĐBCL",
    }
    topic_records = []
    for t_name in ("Giảng viên", "Chương trình", "Cơ sở vật chất", "Khác"):
        cnt = int(topic_counts.get(t_name, 0))
        topic_records.append({
            "Lĩnh Vực Đánh Giá": t_name,
            "Số Lượng Ý Kiến": cnt,
            "Tỷ Lệ (%)": round(cnt / denom * 100, 2) if total_rows else 0.0,
            "Đơn Vị Chịu Trách Nhiệm Tiếp Nhận": topic_dept_map[t_name],
        })
    df_topic = pd.DataFrame(topic_records)

    # Chuẩn bị Sheet 4: Điểm nóng Sự cố & Khẩn cấp
    df_urgent = pd.DataFrame(urgent_records) if urgent_records else pd.DataFrame([{
        "Thông Báo": "Không ghi nhận sự cố khẩn cấp nào trong tập dữ liệu khảo sát này."
    }])

    # Ghi vào workbook và định dạng chuyên nghiệp
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        df_detail.to_excel(writer, sheet_name="Danh_Sach_Chi_Tiet", index=False)
        df_sentiment.to_excel(writer, sheet_name="Thong_Ke_Cam_Xuc", index=False)
        df_topic.to_excel(writer, sheet_name="Phan_Bo_Chu_De", index=False)
        df_urgent.to_excel(writer, sheet_name="Diem_Nong_Su_Co_CSVC", index=False)

        wb = writer.book
        header_fill = PatternFill(start_color="1E293B", end_color="1E293B", fill_type="solid")
        header_font = Font(name="Arial", size=11, bold=True, color="FFFFFF")
        cell_font = Font(name="Arial", size=10)
        thin_border = Border(
            left=Side(style="thin", color="D1D5DB"),
            right=Side(style="thin", color="D1D5DB"),
            top=Side(style="thin", color="D1D5DB"),
            bottom=Side(style="thin", color="D1D5DB"),
        )
        zebra_fill = PatternFill(start_color="F8FAFC", end_color="F8FAFC", fill_type="solid")

        for ws in wb.worksheets:
            ws.views.sheetView[0].showGridLines = True
            ws.freeze_panes = "A2"
            for cell in ws[1]:
                cell.fill = header_fill
                cell.font = header_font
                cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
            ws.row_dimensions[1].height = 28

            for row_idx, row_cells in enumerate(ws.iter_rows(min_row=2), 2):
                ws.row_dimensions[row_idx].height = 22
                for cell in row_cells:
                    cell.font = cell_font
                    cell.border = thin_border
                    cell.alignment = Alignment(vertical="center", wrap_text=False)
                    if row_idx % 2 == 0:
                        cell.fill = zebra_fill

            for col in ws.columns:
                max_len = 0
                col_letter = get_column_letter(col[0].column)
                for cell in col:
                    val_str = str(cell.value or "")
                    if len(val_str) > max_len:
                        max_len = len(val_str)
                ws.column_dimensions[col_letter].width = min(52, max(13, max_len + 3))

    return output.getvalue()


# =====================================================================
# 3. XUẤT BÁO CÁO TÓM TẮT ĐIỀU HÀNH PDF (EXECUTIVE SUMMARY PDF)
# =====================================================================

def generate_executive_pdf_report(df: pd.DataFrame, stats: Optional[Dict[str, Any]] = None) -> bytes:
    """
    Tạo Báo cáo Tóm tắt Điều hành PDF (Executive Summary) chuẩn khổ A4,
    nhúng đầy đủ font TrueType tiếng Việt Unicode và chống lỗi ký tự XML đặc biệt.
    """
    regular_font, bold_font = _setup_vietnamese_pdf_fonts()
    output = io.BytesIO()
    safe_df = df.copy() if isinstance(df, pd.DataFrame) else pd.DataFrame()

    doc = SimpleDocTemplate(
        output,
        pagesize=A4,
        rightMargin=36,
        leftMargin=36,
        topMargin=36,
        bottomMargin=36,
        title="Báo cáo Tổng hợp Kết quả Khảo sát & Điều hành Chất lượng - EduFeedback AI",
        author="EduFeedback AI v4.0",
    )

    getSampleStyleSheet()

    style_org = ParagraphStyle(
        "VN_Org",
        fontName=bold_font,
        fontSize=9.5,
        leading=13,
        textColor=colors.HexColor("#475569"),
        alignment=0,
    )
    style_title = ParagraphStyle(
        "VN_Title",
        fontName=bold_font,
        fontSize=16.5,
        leading=21,
        textColor=colors.HexColor("#0F172A"),
        alignment=0,
        spaceAfter=6,
    )
    style_meta = ParagraphStyle(
        "VN_Meta",
        fontName=regular_font,
        fontSize=9,
        leading=13,
        textColor=colors.HexColor("#475569"),
        alignment=0,
    )
    style_h2 = ParagraphStyle(
        "VN_H2",
        fontName=bold_font,
        fontSize=11.5,
        leading=16,
        textColor=colors.HexColor("#1E3A8A"),
        spaceBefore=12,
        spaceAfter=6,
    )
    style_body = ParagraphStyle(
        "VN_Body",
        fontName=regular_font,
        fontSize=9.5,
        leading=14,
        textColor=colors.HexColor("#1E293B"),
    )
    style_th = ParagraphStyle(
        "VN_TH",
        fontName=bold_font,
        fontSize=8.5,
        leading=11.5,
        textColor=colors.HexColor("#FFFFFF"),
        alignment=1,
    )
    style_td = ParagraphStyle(
        "VN_TD",
        fontName=regular_font,
        fontSize=8.5,
        leading=11.5,
        textColor=colors.HexColor("#1E293B"),
    )
    style_td_center = ParagraphStyle(
        "VN_TD_Center",
        fontName=regular_font,
        fontSize=8.5,
        leading=11.5,
        textColor=colors.HexColor("#1E293B"),
        alignment=1,
    )

    elements = []

    # 1. Header cơ quan & Tiêu đề chính
    elements.append(Paragraph("HỆ THỐNG ĐẢM BẢO CHẤT LƯỢNG GIÁO DỤC ĐẠI HỌC — EDUFEEDBACK AI v4.0", style_org))
    elements.append(Paragraph("PHÒNG ĐẢM BẢO CHẤT LƯỢNG & KHẢO THÍ (BÁO CÁO ĐIỀU HÀNH)", style_org))
    elements.append(Spacer(1, 4))
    elements.append(HRFlowable(width="100%", thickness=1.5, color=colors.HexColor("#0071E3"), spaceAfter=10))

    elements.append(Paragraph("BÁO CÁO TỔNG HỢP KẾT QUẢ KHẢO SÁT & ĐIỀU HÀNH CHẤT LƯỢNG", style_title))
    now_str = datetime.now().strftime("%d/%m/%Y %H:%M")
    total_count = len(safe_df)
    denom = max(1, total_count)
    elements.append(
        Paragraph(
            f"Thời gian xuất: <b>{now_str}</b> | Tổng số phản hồi phân tích: <b>{total_count:,}</b> | Mô hình NLP: <b>UIT-VSFC Calibrated Dual-SVC</b>",
            style_meta,
        )
    )
    elements.append(Spacer(1, 10))

    # 2. Bảng 4 KPI chỉ số điều hành cốt lõi
    sent_series = safe_df["sentiment_label"].astype(str) if "sentiment_label" in safe_df.columns else pd.Series(dtype=str)
    pos_cnt = int((sent_series == "Tích cực").sum())
    neg_cnt = int((sent_series == "Tiêu cực").sum())
    neu_cnt = int((sent_series == "Trung lập").sum())

    urgent_rows: List[pd.Series] = []
    for _, r in safe_df.iterrows():
        if _is_row_urgent(r):
            urgent_rows.append(r)
    urgent_cnt = len(urgent_rows)

    sat_rate = round(pos_cnt / denom * 100, 1) if total_count else 0.0
    edu_nps = round(((pos_cnt - neg_cnt) / denom) * 100, 1) if total_count else 0.0

    kpi_table_data = [
        [
            Paragraph("TỔNG Ý KIẾN KHẢO SÁT", style_th),
            Paragraph("TỶ LỆ HÀI LÒNG", style_th),
            Paragraph("CHỈ SỐ EDU-NPS", style_th),
            Paragraph("SỰ CỐ KHẨN CẤP (SLA)", style_th),
        ],
        [
            Paragraph(f"<font size='13' color='#0284C7'><b>{total_count:,}</b></font><br/>phản hồi đã xử lý", style_td_center),
            Paragraph(f"<font size='13' color='#16A34A'><b>{sat_rate}%</b></font><br/>{pos_cnt:,} ý kiến tích cực", style_td_center),
            Paragraph(f"<font size='13' color='#0D9488'><b>{edu_nps:+}</b></font><br/>Net Promoter Score", style_td_center),
            Paragraph(f"<font size='13' color='#DC2626'><b>{urgent_cnt:,}</b></font><br/>phiếu ưu tiên xử lý", style_td_center),
        ],
    ]
    t_kpi = Table(kpi_table_data, colWidths=[130, 130, 130, 130])
    t_kpi.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1E293B")),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
        ("BACKGROUND", (0, 1), (-1, 1), colors.HexColor("#F8FAFC")),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    elements.append(t_kpi)
    elements.append(Spacer(1, 10))

    # 3. Phân bổ Cảm xúc & Chủ đề
    elements.append(Paragraph("1. Phân Bổ Cảm Xúc & Trọng Tâm Chủ Đề Đào Tạo", style_h2))
    norm_topics = (
        safe_df["topic_label"].apply(_normalize_topic_name)
        if "topic_label" in safe_df.columns
        else pd.Series(dtype=str)
    )
    t_gv = int((norm_topics == "Giảng viên").sum())
    t_ct = int((norm_topics == "Chương trình").sum())
    t_cs = int((norm_topics == "Cơ sở vật chất").sum())
    t_kh = int((norm_topics == "Khác").sum())

    sent_topic_data = [
        [
            Paragraph("TRẠNG THÁI CẢM XÚC", style_th),
            Paragraph("SỐ LƯỢNG", style_th),
            Paragraph("TỶ LỆ (%)", style_th),
            Paragraph("LĨNH VỰC CHỦ ĐỀ", style_th),
            Paragraph("SỐ LƯỢNG", style_th),
            Paragraph("TỶ LỆ (%)", style_th),
        ],
        [
            Paragraph("Tích cực (Khen ngợi)", style_td),
            Paragraph(f"{pos_cnt:,}", style_td_center),
            Paragraph(f"{(pos_cnt / denom * 100 if total_count else 0):.1f}%", style_td_center),
            Paragraph("Giảng viên & Sư phạm", style_td),
            Paragraph(f"{t_gv:,}", style_td_center),
            Paragraph(f"{(t_gv / denom * 100 if total_count else 0):.1f}%", style_td_center),
        ],
        [
            Paragraph("Trung lập (Góp ý)", style_td),
            Paragraph(f"{neu_cnt:,}", style_td_center),
            Paragraph(f"{(neu_cnt / denom * 100 if total_count else 0):.1f}%", style_td_center),
            Paragraph("Chương trình đào tạo", style_td),
            Paragraph(f"{t_ct:,}", style_td_center),
            Paragraph(f"{(t_ct / denom * 100 if total_count else 0):.1f}%", style_td_center),
        ],
        [
            Paragraph("Tiêu cực (Bức xúc)", style_td),
            Paragraph(f"{neg_cnt:,}", style_td_center),
            Paragraph(f"{(neg_cnt / denom * 100 if total_count else 0):.1f}%", style_td_center),
            Paragraph("Cơ sở vật chất / Khác", style_td),
            Paragraph(f"{t_cs:,} / {t_kh:,}", style_td_center),
            Paragraph(f"{((t_cs + t_kh) / denom * 100 if total_count else 0):.1f}%", style_td_center),
        ],
    ]
    t_st = Table(sent_topic_data, colWidths=[105, 65, 75, 115, 75, 85])
    t_st.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0F766E")),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    elements.append(t_st)
    elements.append(Spacer(1, 10))

    # 4. Danh sách Điểm nóng Bức xúc Khẩn cấp
    elements.append(Paragraph("2. Điểm Nóng Bức Xúc & Phiếu Xử Lý Ưu Tiên (SLA)", style_h2))

    if urgent_rows:
        u_table_data = [
            [
                Paragraph("MÃ", style_th),
                Paragraph("NỘI DUNG PHẢN ÁNH CẦN XỬ LÝ", style_th),
                Paragraph("CHỦ ĐỀ", style_th),
                Paragraph("ĐƠN VỊ PHỤ TRÁCH", style_th),
                Paragraph("ƯU TIÊN / TT", style_th),
            ]
        ]
        for u_idx, u_row in enumerate(urgent_rows[:8], 1):
            u_text = _extract_feedback_text(u_row)
            if len(u_text) > 105:
                u_text = u_text[:102] + "..."
            u_topic = _normalize_topic_name(u_row.get("topic_label", "Cơ sở vật chất"))
            u_dept = _sanitize_text(u_row.get("assigned_department", "")) or (
                "Phòng QT Thiết bị" if u_topic == "Cơ sở vật chất" else "BCN Khoa"
            )
            u_code = _sanitize_text(u_row.get("ticket_code", "")) or _sanitize_text(u_row.get("tracking_code", "")) or str(u_idx)
            u_prio = _sanitize_text(u_row.get("ticket_priority", "")) or "HIGH"
            u_stat = _sanitize_text(u_row.get("ticket_status", ""))
            prio_display = f"{_xml_escape(u_prio)}<br/>{_xml_escape(u_stat)}" if u_stat else _xml_escape(u_prio)

            u_table_data.append([
                Paragraph(_xml_escape(u_code), style_td_center),
                Paragraph(_xml_escape(u_text), style_td),
                Paragraph(_xml_escape(u_topic), style_td_center),
                Paragraph(_xml_escape(u_dept), style_td_center),
                Paragraph(f"<font color='#DC2626'><b>{prio_display}</b></font>", style_td_center),
            ])

        t_urgent = Table(u_table_data, colWidths=[64, 223, 78, 95, 60])
        t_urgent.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#991B1B")),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#FEF2F2")]),
            ("TOPPADDING", (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ]))
        elements.append(t_urgent)
    else:
        elements.append(Paragraph("<i>Không có sự cố khẩn cấp nào được ghi nhận trong đợt khảo sát này.</i>", style_body))

    elements.append(Spacer(1, 10))

    # 5. Khuyến nghị Quản trị Chiến lược
    elements.append(Paragraph("3. Khuyến Nghị Hành Động Dành Cho Đơn Vị Chuyên Trách", style_h2))
    advice_items = [
        "• <b>Phòng Quản trị Thiết bị:</b> Ưu tiên khắc phục các phiếu sự cố máy chiếu, điều hòa, mạng Wifi phòng thực hành đang mở trên Service Desk trong cam kết SLA 8h - 24h.",
        "• <b>Ban Chủ nhiệm các Khoa & Bộ môn:</b> Trao đổi riêng với giảng viên ở các học phần có góp ý về tốc độ truyền đạt, đồng thời công bố sớm tiêu chí chấm điểm (Rubric) trên LMS.",
        "• <b>Phòng Đảm bảo Chất lượng:</b> Công bố phản hồi khắc phục chính thức lên mã #FB-XXXX để đóng vòng lặp thông tin với sinh viên trước kỳ rà soát minh chứng AUN-QA.",
    ]
    for adv in advice_items:
        elements.append(Paragraph(adv, style_body))
        elements.append(Spacer(1, 3))

    doc.build(elements)
    return output.getvalue()


# =====================================================================
# 4. XUẤT CSV CHUẨN UTF-8-SIG (EXCEL COMPATIBLE - SINGLE BOM)
# =====================================================================

def generate_utf8_sig_csv(df: pd.DataFrame) -> bytes:
    """
    Xuất DataFrame ra định dạng CSV chuẩn UTF-8-SIG (chứa duy nhất 1 BOM \\xef\\xbb\\xbf)
    đảm bảo Microsoft Excel, PowerBI và SPSS mở trực tiếp không lỗi dấu tiếng Việt.
    """
    if not isinstance(df, pd.DataFrame) or df.empty:
        return b"\xef\xbb\xbf"

    export_df = df.copy()
    cols_to_drop = [c for c in ("_st_id", "processed_text_tokens", "tokens") if c in export_df.columns]
    if cols_to_drop:
        export_df = export_df.drop(columns=cols_to_drop)

    # Làm sạch ký tự điều khiển ẩn trên các cột chuỗi
    for col in export_df.columns:
        if export_df[col].dtype == object or pd.api.types.is_string_dtype(export_df[col]):
            export_df[col] = export_df[col].map(_sanitize_text)

    csv_body = export_df.to_csv(index=False).encode("utf-8")
    if csv_body.startswith(b"\xef\xbb\xbf"):
        return csv_body
    return b"\xef\xbb\xbf" + csv_body
