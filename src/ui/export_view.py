"""
Module giao diện Trung tâm Xuất Báo cáo Quản trị Đa định dạng (Tab 5 - Export Hub).
Tuân thủ chuẩn Liquid Glass Design System và hướng dẫn ui-ux-pro-max:
- Hỗ trợ nguồn dữ liệu: Cơ sở dữ liệu Toàn trường (EduFeedback DB) và Dữ liệu khảo sát theo lô (Session Data).
- 4 Thẻ KPI tóm tắt dữ liệu xuất bản (Tổng phản hồi, Tỷ lệ Hài lòng, Tỷ lệ Tiêu cực, Điểm nóng Khẩn cấp).
- Bảng thống kê phân phối Cảm xúc & Chủ đề kính mờ (WCAG AA).
- Bộ ba nút tải xuống đa định dạng đạt chuẩn Touch Target >= 44px:
  1. Excel đa trang (.xlsx) 4 Sheets (Chi tiết, Cảm xúc, Chủ đề, Sự cố CSVC).
  2. Báo cáo Tóm tắt Điều hành PDF (Executive Summary PDF) hỗ trợ tiếng Việt Unicode.
  3. Tệp CSV chuẩn UTF-8-SIG (có BOM) tương thích Microsoft Excel không lỗi font.
"""

from datetime import datetime
from typing import Optional, Dict, Any
import pandas as pd
import streamlit as st

from src.ui.components import render_kpi_card, render_section_banner
from src.ui.export_service import (
    generate_multi_sheet_excel,
    generate_executive_pdf_report,
    generate_utf8_sig_csv,
)
from src.ui.dashboard import get_dashboard_data_from_db, get_dashboard_data_from_dataframe


def render_export_tab(session_df: Optional[pd.DataFrame] = None) -> None:
    """
    Entrypoint hiển thị Phân hệ Xuất Báo cáo Quản trị Đa định dạng.
    """
    st.markdown(
        render_section_banner(
            title="Trung tâm Xuất Báo cáo Quản trị Đa định dạng",
            subtitle="Đóng gói dữ liệu khảo sát sang Excel 4 Sheets chuyên sâu, PDF Tóm tắt Điều hành chuẩn A4 Unicode và CSV UTF-8 BOM phục vụ Kiểm định Chất lượng.",
            badge_text="Export Ready • 3 Formats",
            icon_key="data",
        ),
        unsafe_allow_html=True,
    )

    # Chọn nguồn dữ liệu xuất báo cáo
    has_session_data = session_df is not None and len(session_df) > 0
    data_source_options = ["🌐 Cơ sở dữ liệu Toàn trường (EduFeedback DB)"]
    if has_session_data:
        data_source_options.append("📁 Dữ liệu Khảo sát tải lên (Session Data)")

    col_src, _ = st.columns([3, 2])
    with col_src:
        selected_source = st.radio(
            "Nguồn dữ liệu xuất báo cáo:",
            data_source_options,
            horizontal=True,
            index=0,
            label_visibility="collapsed",
        )

    # Lấy dữ liệu theo nguồn đã chọn
    if "Cơ sở dữ liệu" in selected_source:
        bundle = get_dashboard_data_from_db()
        report_df = bundle["df"]
        stats = bundle["stats"]

        # Fallback tự nhiên nếu DB chưa có bản ghi
        if (report_df is None or report_df.empty) and has_session_data:
            bundle = get_dashboard_data_from_dataframe(session_df)
            report_df = bundle["df"]
            stats = bundle["stats"]
    else:
        bundle = get_dashboard_data_from_dataframe(session_df)
        report_df = bundle["df"]
        stats = bundle["stats"]

    if report_df is None or report_df.empty:
        st.info("💡 Chưa có dữ liệu phản hồi để xuất báo cáo. Vui lòng tải lên tệp khảo sát tại Tab 2 hoặc thực hiện phân tích câu đơn tại Tab 1!")
        return

    total_count = len(report_df)
    pos_cnt = int((report_df["sentiment_label"] == "Tích cực").sum()) if "sentiment_label" in report_df.columns else 0
    neg_cnt = int((report_df["sentiment_label"] == "Tiêu cực").sum()) if "sentiment_label" in report_df.columns else 0
    urgent_cnt = int(report_df["is_urgent"].sum()) if "is_urgent" in report_df.columns else 0
    sat_rate = round(pos_cnt / max(1, total_count) * 100, 1)

    # 1. DẢI 4 THẺ KPI TÓM TẮT DỮ LIỆU XUẤT
    col_k1, col_k2, col_k3, col_k4 = st.columns(4)
    with col_k1:
        st.markdown(render_kpi_card(
            title="Tổng Mẫu Xuất Bản",
            value=f"{total_count:,}",
            subtext="Phản hồi trong gói báo cáo",
            color="#06B6D4",
            icon="📑"
        ), unsafe_allow_html=True)
    with col_k2:
        st.markdown(render_kpi_card(
            title="Tỷ lệ Hài lòng",
            value=f"{sat_rate}%",
            subtext=f"{pos_cnt:,} phản hồi tích cực",
            color="#10B981",
            icon="🌟"
        ), unsafe_allow_html=True)
    with col_k3:
        st.markdown(render_kpi_card(
            title="Tỷ lệ Bức xúc",
            value=f"{neg_cnt/max(1, total_count)*100:.1f}%",
            subtext=f"{neg_cnt:,} phản hồi tiêu cực",
            color="#EF4444",
            icon="🛑"
        ), unsafe_allow_html=True)
    with col_k4:
        st.markdown(render_kpi_card(
            title="Điểm nóng Khẩn cấp",
            value=f"{urgent_cnt:,}",
            subtext="Sự cố cần khắc phục SLA 24h",
            color="#F43F5E",
            icon="🚨"
        ), unsafe_allow_html=True)

    st.markdown("<div style='margin-top: 20px;'></div>", unsafe_allow_html=True)

    # 2. KHU VỰC TẢI XUỐNG BÁO CÁO ĐA ĐỊNH DẠNG (DOWNLOAD CENTER)
    st.markdown("#### 💾 Trung Tâm Tải Báo Cáo Đa Định Dạng:")
    st.caption("Lựa chọn định dạng tài liệu phù hợp với nhu cầu điều hành, lưu trữ hoặc tích hợp vào hệ thống cơ sở dữ liệu trường học.")

    col_btn_excel, col_btn_pdf, col_btn_csv = st.columns(3)

    # Nút 1: Excel đa trang (.xlsx) 4 Sheets
    with col_btn_excel:
        with st.spinner("Đang kết xuất Excel 4 Sheets..."):
            excel_bytes = generate_multi_sheet_excel(report_df, stats)
        st.download_button(
            label="📊 Tải Báo cáo Excel (.xlsx) 4 Sheets",
            data=excel_bytes,
            file_name=f"EduFeedback_Bao_Cao_{datetime.now().strftime('%Y%m%d_%H%M')}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            type="primary",
            use_container_width=True,
            help="Tệp Excel 4 Sheets (Chi tiết, Cảm xúc, Chủ đề, Điểm nóng sự cố) kèm định dạng bảng chuyên nghiệp",
        )
        st.caption("✅ Gồm 4 Sheets: Chi tiết, Cảm xúc, Chủ đề, Sự cố CSVC kèm công thức tự động.")

    # Nút 2: Báo cáo PDF Tóm tắt Điều hành
    with col_btn_pdf:
        with st.spinner("Đang tạo PDF Executive Summary..."):
            pdf_bytes = generate_executive_pdf_report(report_df, stats)
        st.download_button(
            label="📑 Tải Báo cáo Điều hành PDF (.pdf)",
            data=pdf_bytes,
            file_name=f"EduFeedback_Executive_Summary_{datetime.now().strftime('%Y%m%d_%H%M')}.pdf",
            mime="application/pdf",
            type="secondary",
            use_container_width=True,
            help="Báo cáo Tóm tắt Điều hành PDF chuẩn A4, hỗ trợ tiếng Việt Unicode kèm bảng chỉ số KPI và khuyến nghị quản trị",
        )
        st.caption("✅ Chuẩn A4, tiếng Việt Unicode, tóm tắt KPI và khuyến nghị cho Ban Giám hiệu.")

    # Nút 3: Tệp CSV chuẩn UTF-8 BOM
    with col_btn_csv:
        csv_bytes = generate_utf8_sig_csv(report_df)
        st.download_button(
            label="📄 Tải Tệp Dữ liệu CSV (.csv UTF-8-BOM)",
            data=csv_bytes,
            file_name=f"EduFeedback_Du_Lieu_{datetime.now().strftime('%Y%m%d_%H%M')}.csv",
            mime="text/csv",
            type="secondary",
            use_container_width=True,
            help="Tệp CSV chuẩn UTF-8-SIG tương thích 100% Microsoft Excel tiếng Việt không lỗi font",
        )
        st.caption("✅ Chuẩn UTF-8-SIG có BOM, mở trực tiếp bằng Excel tiếng Việt không lỗi dấu.")

    st.markdown("<hr style='border: none; border-top: 1px solid rgba(255,255,255,0.08); margin: 24px 0;'>", unsafe_allow_html=True)

    # 3. BẢNG THỐNG KÊ TỔNG KẾT PHÂN PHỐI DỮ LIỆU
    st.markdown("#### 📑 Bảng Thống Kê Tổng Kết Phân Phối Dữ Liệu:")

    col_t1, col_t2 = st.columns(2)

    with col_t1:
        st.markdown("##### 🎭 Phân phối Cảm xúc (Sentiment Breakdown):")
        summary_sent = report_df["sentiment_label"].value_counts().reset_index()
        summary_sent.columns = ["Trạng thái Cảm xúc", "Số lượng"]
        summary_sent["Tỷ lệ (%)"] = (summary_sent["Số lượng"] / total_count * 100).round(2)
        st.dataframe(summary_sent, use_container_width=True)

    with col_t2:
        st.markdown("##### 🏛️ Phân phối Chủ đề (Topic Breakdown):")
        summary_topic = report_df["topic_label"].value_counts().reset_index()
        summary_topic.columns = ["Lĩnh vực Chủ đề", "Số lượng"]
        summary_topic["Tỷ lệ (%)"] = (summary_topic["Số lượng"] / total_count * 100).round(2)
        st.dataframe(summary_topic, use_container_width=True)

    # 4. KHUNG XEM TRƯỚC CẤU TRÚC BÁO CÁO (PREVIEW EXPANDER)
    with st.expander("🔍 Xem trước Cấu trúc & Đặc tả Gói Báo cáo Xuất khẩu:"):
        st.markdown("""
        **1. Cấu trúc 4 Sheets của Tệp Excel (.xlsx):**
        - `Danh_Sach_Chi_Tiet`: Văn bản gốc, văn bản làm sạch, nhãn cảm xúc/chủ đề, xác suất %, cờ khẩn cấp, khuyến nghị hành động AI.
        - `Thong_Ke_Cam_Xuc`: Số lượng và tỷ lệ % Tích cực, Trung lập, Tiêu cực, Chỉ số Edu-NPS toàn trường.
        - `Phan_Bo_Chu_De`: Thống kê 4 lĩnh vực và đơn vị chức năng chịu trách nhiệm tiếp nhận (Khoa, Đào tạo, QT Thiết bị).
        - `Diem_Nong_Su_Co_CSVC`: Danh mục các phản ánh khẩn cấp có mã phiếu kỹ thuật `TICK-*`, mức độ ưu tiên và SLA khắc phục.

        **2. Bố cục Báo cáo Điều hành PDF (.pdf):**
        - Chuẩn A4, tiêu đề chính thức Trường ĐH Công nghệ Thông tin - ĐHQG-HCM.
        - Bảng 4 chỉ số KPI điều hành cốt lõi (Tổng ý kiến, Hài lòng, Edu-NPS, Sự cố khẩn cấp).
        - Ma trận đối sánh Cảm xúc × Chủ đề.
        - Top 6 sự cố bức xúc khẩn cấp cần giải quyết tức thì.
        - Khuyến nghị quản trị chiến lược cho Ban Giám hiệu, Trưởng khoa và Trưởng phòng chức năng.
        """)
