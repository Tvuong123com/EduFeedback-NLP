"""
Module cung cấp dịch vụ xuất báo cáo quản trị đa định dạng (Export Service).
Hỗ trợ:
1. Excel đa trang (.xlsx) 4 Sheets bằng openpyxl (Chi tiết, Cảm xúc, Chủ đề, Điểm nóng sự cố) kèm định dạng bảng chuyên nghiệp.
2. Báo cáo PDF Tóm tắt Điều hành (Executive Summary PDF) bằng reportlab chuẩn A4, hỗ trợ đầy đủ tiếng Việt Unicode.
3. CSV chuẩn UTF-8-SIG (có BOM) tương thích 100% Microsoft Excel tiếng Việt không lỗi font.
"""

import io
import os
from datetime import datetime, timezone
from typing import Dict, List, Optional, Any, Tuple

import pandas as pd
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, KeepTogether, HRFlowable
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

from src.recommendation import recommend_action


# =====================================================================
# 1. ĐĂNG KÝ FONT TIẾNG VIỆT CHO REPORTLAB
# =====================================================================
_FONT_NAME = "Helvetica"
_FONT_BOLD_NAME = "Helvetica-Bold"

def _setup_vietnamese_pdf_fonts() -> Tuple[str, str]:
    """Tự động dò tìm và đăng ký font TrueType tiếng Việt trên hệ thống."""
    global _FONT_NAME, _FONT_BOLD_NAME
    if _FONT_NAME != "Helvetica":
        return _FONT_NAME, _FONT_BOLD_NAME

    candidate_fonts = [
        ("ArialVN", "C:/Windows/Fonts/arial.ttf", "ArialVN-Bold", "C:/Windows/Fonts/arialbd.ttf"),
        ("TahomaVN", "C:/Windows/Fonts/tahoma.ttf", "TahomaVN-Bold", "C:/Windows/Fonts/tahomabd.ttf"),
        ("SegoeVN", "C:/Windows/Fonts/segoeui.ttf", "SegoeVN-Bold", "C:/Windows/Fonts/segoeuib.ttf"),
        ("DejaVuVN", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "DejaVuVN-Bold", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
    ]

    for regular_name, regular_path, bold_name, bold_path in candidate_fonts:
        if os.path.exists(regular_path):
            try:
                pdfmetrics.registerFont(TTFont(regular_name, regular_path))
                if os.path.exists(bold_path):
                    pdfmetrics.registerFont(TTFont(bold_name, bold_path))
                    _FONT_BOLD_NAME = bold_name
                else:
                    _FONT_BOLD_NAME = regular_name
                _FONT_NAME = regular_name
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

    # Chuẩn bị Sheet 1: Chi tiết
    detail_records = []
    for idx, row in df.iterrows():
        text_val = str(row.get("sentence", row.get("raw_text", row.get("original_text", ""))))
        cleaned_val = str(row.get("processed_sentence", row.get("cleaned_text", text_val)))
        sent_label = str(row.get("sentiment_label", "Trung lập"))
        sent_conf = float(row.get("sentiment_confidence", row.get("sentiment_conf", 0.0)))
        topic_label = str(row.get("topic_label", "Khác"))
        topic_conf = float(row.get("topic_confidence", row.get("topic_conf", 0.0)))
        is_urgent = bool(row.get("is_urgent", False))
        urgent_reason = str(row.get("urgent_reason", "")) if is_urgent else ""

        rec = ""
        if is_urgent or sent_label == "Tiêu cực":
            t_id = 0 if topic_label == "Giảng viên" else (1 if topic_label == "Chương trình" else (2 if topic_label == "Cơ sở vật chất" else 3))
            s_id = 0 if sent_label == "Tiêu cực" else (2 if sent_label == "Tích cực" else 1)
            rec_obj = recommend_action(text_val, sentiment_id=s_id, topic_id=t_id, is_urgent=is_urgent)
            rec = f"{rec_obj.title}: {rec_obj.action_plan}"

        detail_records.append({
            "STT": idx + 1,
            "Nội Dung Phản Hồi Gốc": text_val,
            "Văn Bản Sau Tiền Xử Lý": cleaned_val,
            "Cảm Xúc": sent_label,
            "Độ Tin Cậy Cảm Xúc (%)": round(sent_conf * 100, 1),
            "Chủ Đề": topic_label,
            "Độ Tin Cậy Chủ Đề (%)": round(topic_conf * 100, 1),
            "Khẩn Cấp": "CÓ (SLA 24h)" if is_urgent else "Không",
            "Lý Do Khẩn Cấp": urgent_reason,
            "Khuyến Nghị Hành Động (AI)": rec,
        })
    df_detail = pd.DataFrame(detail_records)

    # Chuẩn bị Sheet 2: Thống kê Cảm xúc
    total_items = max(1, len(df))
    sent_counts = df["sentiment_label"].value_counts() if "sentiment_label" in df.columns else pd.Series()
    pos_cnt = int(sent_counts.get("Tích cực", 0))
    neu_cnt = int(sent_counts.get("Trung lập", 0))
    neg_cnt = int(sent_counts.get("Tiêu cực", 0))
    edu_nps = round(((pos_cnt - neg_cnt) / total_items) * 100, 1)

    df_sentiment = pd.DataFrame([
        {"Trạng Thái Cảm Xúc": "Tích cực (Hài lòng)", "Số Lượng": pos_cnt, "Tỷ Lệ (%)": round(pos_cnt / total_items * 100, 2), "Ghi Chú Đánh Giá": "Điểm sáng trải nghiệm, tiếp tục nhân rộng"},
        {"Trạng Thái Cảm Xúc": "Trung lập (Góp ý)", "Số Lượng": neu_cnt, "Tỷ Lệ (%)": round(neu_cnt / total_items * 100, 2), "Ghi Chú Đánh Giá": "Ý kiến xây dựng cần tiếp thu"},
        {"Trạng Thái Cảm Xúc": "Tiêu cực (Bức xúc)", "Số Lượng": neg_cnt, "Tỷ Lệ (%)": round(neg_cnt / total_items * 100, 2), "Ghi Chú Đánh Giá": "Cần ưu tiên xử lý khắc phục"},
        {"Trạng Thái Cảm Xúc": "TỔNG CỘNG / CHỈ SỐ EDU-NPS", "Số Lượng": len(df), "Tỷ Lệ (%)": 100.0, "Ghi Chú Đánh Giá": f"Chỉ số Edu-NPS toàn trường: {edu_nps:+} điểm"},
    ])

    # Chuẩn bị Sheet 3: Phân bố Chủ đề
    topic_counts = df["topic_label"].value_counts() if "topic_label" in df.columns else pd.Series()
    topic_dept_map = {
        "Giảng viên": "Ban Chủ nhiệm Khoa & Bộ môn",
        "Chương trình": "Phòng Đào tạo & Hội đồng Khoa học",
        "Cơ sở vật chất": "Phòng Quản trị Thiết bị",
        "Khác": "Phòng Công tác Sinh viên & ĐBCL",
    }
    topic_records = []
    for t_name in ["Giảng viên", "Chương trình", "Cơ sở vật chất", "Khác"]:
        cnt = int(topic_counts.get(t_name, 0))
        topic_records.append({
            "Lĩnh Vực Đánh Giá": t_name,
            "Số Lượng Ý Kiến": cnt,
            "Tỷ Lệ (%)": round(cnt / total_items * 100, 2),
            "Đơn Vị Chịu Trách Nhiệm Tiếp Nhận": topic_dept_map.get(t_name, "Ban Giám hiệu"),
        })
    df_topic = pd.DataFrame(topic_records)

    # Chuẩn bị Sheet 4: Điểm nóng Sự cố & Khẩn cấp
    urgent_records = []
    urgent_df = df[df["is_urgent"] == True] if "is_urgent" in df.columns else pd.DataFrame()
    for idx, row in urgent_df.iterrows():
        text_val = str(row.get("sentence", row.get("raw_text", row.get("original_text", ""))))
        topic_val = str(row.get("topic_label", "Cơ sở vật chất"))
        reason_val = str(row.get("urgent_reason", "Sự cố kỹ thuật cần xử lý gấp"))

        assigned_dept = "Phòng Quản trị Thiết bị" if topic_val == "Cơ sở vật chất" else "Ban Chủ nhiệm Khoa"
        priority = "URGENT" if any(w in text_val.lower() for w in ["chập điện", "cháy", "nguy hiểm", "sập"]) else "HIGH"
        sla = "4 - 8 giờ" if priority == "URGENT" else "24 giờ"

        urgent_records.append({
            "Mã Phiếu": f"TICK-{1000 + len(urgent_records) + 1}",
            "Nội Dung Bức Xúc Phản Ánh": text_val,
            "Chủ Đề": topic_val,
            "Lý Do Khẩn Cấp": reason_val,
            "Mức Độ Ưu Tiên": priority,
            "Thời Hạn SLA": sla,
            "Đơn Vị Phụ Trách Tiếp Nhận": assigned_dept,
            "Trạng Thái Tiếp Nhận": "MỚI (NEW)",
        })
    df_urgent = pd.DataFrame(urgent_records) if urgent_records else pd.DataFrame([{
        "Thông Báo": "Không ghi nhận sự cố khẩn cấp nào trong tập dữ liệu khảo sát này."
    }])

    # Ghi vào workbook và định dạng chuyên nghiệp
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        df_detail.to_excel(writer, sheet_name="Danh_Sach_Chi_Tiet", index=False)
        df_sentiment.to_excel(writer, sheet_name="Thong_Ke_Cam_Xuc", index=False)
        df_topic.to_excel(writer, sheet_name="Phan_Bo_Chu_De", index=False)
        df_urgent.to_excel(writer, sheet_name="Diem_Nong_Su_Co_CSVC", index=False)

        # Style từng sheet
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
            for col_idx, cell in enumerate(ws[1], 1):
                cell.fill = header_fill
                cell.font = header_font
                cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
                ws.row_dimensions[1].height = 28

            for row_idx, row in enumerate(ws.iter_rows(min_row=2), 2):
                ws.row_dimensions[row_idx].height = 20
                for cell in row:
                    cell.font = cell_font
                    cell.border = thin_border
                    cell.alignment = Alignment(vertical="center")
                    if row_idx % 2 == 0:
                        cell.fill = zebra_fill

            # Tự động căn chỉnh độ rộng cột
            for col in ws.columns:
                max_len = 0
                col_letter = get_column_letter(col[0].column)
                for cell in col:
                    val_str = str(cell.value or "")
                    if len(val_str) > max_len:
                        max_len = len(val_str)
                ws.column_dimensions[col_letter].width = min(50, max(12, max_len + 3))

    return output.getvalue()


# =====================================================================
# 3. XUẤT BÁO CÁO TÓM TẮT ĐIỀU HÀNH PDF (EXECUTIVE SUMMARY PDF)
# =====================================================================

def generate_executive_pdf_report(df: pd.DataFrame, stats: Optional[Dict[str, Any]] = None) -> bytes:
    """
    Tạo Báo cáo Tóm tắt Điều hành PDF (Executive Summary) chuẩn khổ A4,
    hỗ trợ đầy đủ tiếng Việt Unicode, bố cục đẹp mắt theo chuẩn học thuật và quản trị.
    """
    regular_font, bold_font = _setup_vietnamese_pdf_fonts()
    output = io.BytesIO()

    doc = SimpleDocTemplate(
        output,
        pagesize=A4,
        rightMargin=36,
        leftMargin=36,
        topMargin=36,
        bottomMargin=36,
    )

    base_styles = getSampleStyleSheet()

    # Định nghĩa các style văn bản có font tiếng Việt
    style_org = ParagraphStyle(
        "VN_Org",
        fontName=bold_font,
        fontSize=10,
        leading=13,
        textColor=colors.HexColor("#64748B"),
        alignment=0,
    )
    style_title = ParagraphStyle(
        "VN_Title",
        fontName=bold_font,
        fontSize=18,
        leading=22,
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
        fontSize=12,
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
        fontSize=9,
        leading=12,
        textColor=colors.HexColor("#FFFFFF"),
        alignment=1,
    )
    style_td = ParagraphStyle(
        "VN_TD",
        fontName=regular_font,
        fontSize=8.5,
        leading=11,
        textColor=colors.HexColor("#1E293B"),
    )
    style_td_center = ParagraphStyle(
        "VN_TD_Center",
        fontName=regular_font,
        fontSize=8.5,
        leading=11,
        textColor=colors.HexColor("#1E293B"),
        alignment=1,
    )

    elements = []

    # 1. Header cơ quan & Tiêu đề chính
    elements.append(Paragraph("TRƯỜNG ĐẠI HỌC CÔNG NGHỆ THÔNG TIN - ĐHQG-HCM", style_org))
    elements.append(Paragraph("HỆ THỐNG QUẢN TRỊ TRẢI NGHIỆM GIÁO DỤC EDUFEEDBACK AI", style_org))
    elements.append(Spacer(1, 4))
    elements.append(HRFlowable(width="100%", thickness=1.5, color=colors.HexColor("#06B6D4"), spaceAfter=10))

    elements.append(Paragraph("BÁO CÁO TỔNG HỢP KẾT QUẢ KHẢO SÁT & ĐIỀU HÀNH CHẤT LƯỢNG", style_title))
    now_str = datetime.now().strftime("%d/%m/%Y %H:%M")
    total_count = len(df)
    elements.append(Paragraph(f"Thời gian xuất: <b>{now_str}</b> | Tổng số phản hồi phân tích: <b>{total_count:,}</b> | Mô hình NLP: <b>UIT-VSFC Calibrated Dual-SVC</b>", style_meta))
    elements.append(Spacer(1, 10))

    # 2. Bảng 4 KPI chỉ số điều hành cốt lõi
    pos_cnt = int((df["sentiment_label"] == "Tích cực").sum()) if "sentiment_label" in df.columns else 0
    neg_cnt = int((df["sentiment_label"] == "Tiêu cực").sum()) if "sentiment_label" in df.columns else 0
    neu_cnt = int((df["sentiment_label"] == "Trung lập").sum()) if "sentiment_label" in df.columns else 0
    urgent_cnt = int(df["is_urgent"].sum()) if "is_urgent" in df.columns else 0

    sat_rate = round(pos_cnt / max(1, total_count) * 100, 1)
    edu_nps = round(((pos_cnt - neg_cnt) / max(1, total_count)) * 100, 1)

    kpi_table_data = [
        [
            Paragraph("TỔNG Ý KIẾN KHẢO SÁT", style_th),
            Paragraph("TỶ LỆ HÀI LÒNG", style_th),
            Paragraph("CHỈ SỐ EDU-NPS", style_th),
            Paragraph("SỰ CỐ KHẨN CẤP (SLA 24H)", style_th),
        ],
        [
            Paragraph(f"<font size=14 color='#0284C7'><b>{total_count:,}</b></font><br/>phản hồi", style_td_center),
            Paragraph(f"<font size=14 color='#16A34A'><b>{sat_rate}%</b></font><br/>{pos_cnt:,} tích cực", style_td_center),
            Paragraph(f"<font size=14 color='#0D9488'><b>{edu_nps:+}</b></font><br/>Net Promoter Score", style_td_center),
            Paragraph(f"<font size=14 color='#DC2626'><b>{urgent_cnt:,}</b></font><br/>cần khắc phục gấp", style_td_center),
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
    elements.append(Spacer(1, 12))

    # 3. Phân bổ Cảm xúc & Chủ đề
    elements.append(Paragraph("1. Phân Bổ Cảm Xúc & Trọng Tâm Chủ Đề", style_h2))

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
            Paragraph(f"{pos_cnt/max(1, total_count)*100:.1f}%", style_td_center),
            Paragraph("Giảng viên", style_td),
            Paragraph(f"{int((df['topic_label']=='Giảng viên').sum()):,}" if 'topic_label' in df.columns else "0", style_td_center),
            Paragraph(f"{int((df['topic_label']=='Giảng viên').sum())/max(1, total_count)*100:.1f}%" if 'topic_label' in df.columns else "0%", style_td_center),
        ],
        [
            Paragraph("Trung lập (Góp ý)", style_td),
            Paragraph(f"{neu_cnt:,}", style_td_center),
            Paragraph(f"{neu_cnt/max(1, total_count)*100:.1f}%", style_td_center),
            Paragraph("Chương trình đào tạo", style_td),
            Paragraph(f"{int((df['topic_label']=='Chương trình').sum()):,}" if 'topic_label' in df.columns else "0", style_td_center),
            Paragraph(f"{int((df['topic_label']=='Chương trình').sum())/max(1, total_count)*100:.1f}%" if 'topic_label' in df.columns else "0%", style_td_center),
        ],
        [
            Paragraph("Tiêu cực (Bức xúc)", style_td),
            Paragraph(f"{neg_cnt:,}", style_td_center),
            Paragraph(f"{neg_cnt/max(1, total_count)*100:.1f}%", style_td_center),
            Paragraph("Cơ sở vật chất", style_td),
            Paragraph(f"{int((df['topic_label']=='Cơ sở vật chất').sum()):,}" if 'topic_label' in df.columns else "0", style_td_center),
            Paragraph(f"{int((df['topic_label']=='Cơ sở vật chất').sum())/max(1, total_count)*100:.1f}%" if 'topic_label' in df.columns else "0%", style_td_center),
        ],
    ]
    t_st = Table(sent_topic_data, colWidths=[100, 70, 80, 110, 70, 90])
    t_st.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0F766E")),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    elements.append(t_st)
    elements.append(Spacer(1, 12))

    # 4. Danh sách Điểm nóng Bức xúc Khẩn cấp
    elements.append(Paragraph("2. Điểm Nóng Bức Xúc & Sự Cố Khẩn Cấp (SLA 24h)", style_h2))

    urgent_df = df[df["is_urgent"] == True] if "is_urgent" in df.columns else pd.DataFrame()
    if not urgent_df.empty:
        u_table_data = [
            [
                Paragraph("STT", style_th),
                Paragraph("NỘI DUNG PHẢN ÁNH BỨC XÚC", style_th),
                Paragraph("CHỦ ĐỀ", style_th),
                Paragraph("ĐƠN VỊ TIẾP NHẬN", style_th),
                Paragraph("ƯU TIÊN", style_th),
            ]
        ]
        for u_idx, (_, u_row) in enumerate(urgent_df.head(6).iterrows(), 1):
            u_text = str(u_row.get("sentence", u_row.get("raw_text", u_row.get("original_text", ""))))
            if len(u_text) > 95:
                u_text = u_text[:92] + "..."
            u_topic = str(u_row.get("topic_label", "Cơ sở vật chất"))
            u_dept = "Phòng QT Thiết bị" if u_topic == "Cơ sở vật chất" else "BCN Khoa"

            u_table_data.append([
                Paragraph(str(u_idx), style_td_center),
                Paragraph(u_text, style_td),
                Paragraph(u_topic, style_td_center),
                Paragraph(u_dept, style_td_center),
                Paragraph("<font color='#DC2626'><b>HIGH</b></font>", style_td_center),
            ])

        t_urgent = Table(u_table_data, colWidths=[30, 270, 80, 90, 50])
        t_urgent.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#991B1B")),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#FEF2F2")]),
            ("TOPPADDING", (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ]))
        elements.append(t_urgent)
    else:
        elements.append(Paragraph("<i>Không có sự cố khẩn cấp nào được ghi nhận trong đợt khảo sát này.</i>", style_body))

    elements.append(Spacer(1, 12))

    # 5. Khuyến nghị Quản trị Chiến lược
    elements.append(Paragraph("3. Khuyến Nghị Quản Trị Chiến Lược (AI Strategic Advisory)", style_h2))
    advice_p1 = "• <b>Phòng Quản trị Thiết bị:</b> Ưu tiên rà soát định kỳ các phòng máy Lab và hệ thống máy chiếu, điều hòa tại các tòa nhà trọng điểm trước mỗi đợt thi học kỳ để tránh gián đoạn giờ giảng."
    advice_p2 = "• <b>Ban Chủ nhiệm các Khoa:</b> Tổ chức sinh hoạt chuyên môn, chia sẻ phương pháp truyền đạt và công bố sớm đề cương chi tiết cùng tiêu chí chấm điểm (Rubric) cho các môn học có khối lượng đồ án lớn."
    advice_p3 = "• <b>Phòng Đảm bảo Chất lượng:</b> Tiếp tục duy trì kênh thu nhận ý kiến sinh viên liên tục và tự động hóa quy trình phân luồng xử lý phiếu khắc phục (Action Tickets)."
    elements.append(Paragraph(advice_p1, style_body))
    elements.append(Spacer(1, 3))
    elements.append(Paragraph(advice_p2, style_body))
    elements.append(Spacer(1, 3))
    elements.append(Paragraph(advice_p3, style_body))

    # Build PDF
    doc.build(elements)
    return output.getvalue()


# =====================================================================
# 4. XUẤT CSV CHUẨN UTF-8-SIG (EXCEL COMPATIBLE)
# =====================================================================

def generate_utf8_sig_csv(df: pd.DataFrame) -> bytes:
    """
    Xuất DataFrame ra định dạng CSV chuẩn UTF-8-SIG (chứa byte-order-mark \\xef\\xbb\\xbf)
    đảm bảo Microsoft Excel trên Windows mở trực tiếp không bao giờ bị lỗi dấu tiếng Việt.
    """
    export_df = df.copy()
    # Loại bỏ các cột phụ kỹ thuật không cần thiết khi bàn giao
    cols_to_drop = [c for c in ["_st_id", "processed_text_tokens", "tokens"] if c in export_df.columns]
    if cols_to_drop:
        export_df = export_df.drop(columns=cols_to_drop)

    csv_str = export_df.to_csv(index=False, encoding="utf-8-sig")
    return csv_str.encode("utf-8-sig")
