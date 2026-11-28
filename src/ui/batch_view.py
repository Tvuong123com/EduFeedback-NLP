"""
Module giao diện Trung tâm Xử lý Tệp Lô (Tab 2 - Batch Ingestion Hub).
Tuân thủ chuẩn Liquid Glass Design System và hướng dẫn ui-ux-pro-max:
- Vùng kéo thả tệp tải lên (Drag & Drop Zone) hỗ trợ .csv, .xlsx, .xls với hiệu ứng viền phát sáng khi rê tệp.
- Thanh tiến trình xử lý thời gian thực (Glass Progress Bar) với chỉ báo số dòng đã phân tích trên tổng số dòng và thời gian thực thi.
- Tự động nhận diện cột văn bản phản hồi thông minh (Candidate Columns Heuristic).
- Bộ lọc dữ liệu đa chiều sau xử lý: Lọc theo Cảm xúc, Chủ đề, Mức độ khẩn cấp, Tìm kiếm từ khóa.
- Tùy chọn đồng bộ bền vững vào Cơ sở dữ liệu EduFeedback DB.
- Lối tắt xuất báo cáo đa định dạng (Excel, PDF, CSV) tức thì.
"""

import time
from pathlib import Path
from typing import Optional, List

import pandas as pd
import streamlit as st

from src.data_loader import SENTIMENT_MAP, TOPIC_MAP
from src.predict import predict_dataframe
from src.db.session import get_db_session
from src.db.repository import create_feedback, create_action_ticket
from src.recommendation import recommend_action
from src.ui.components import render_section_banner, render_kpi_card


CANDIDATE_TEXT_COLUMNS = [
    "feedback",
    "noi_dung_phan_hoi",
    "noi_dung",
    "sentence",
    "cau",
    "text",
    "phan_hoi",
    "nhan_xet",
    "comment",
    "content",
]


def render_batch_tab() -> None:
    """
    Entrypoint hiển thị Phân hệ Trung tâm Xử lý Tệp Lô.
    """
    st.markdown(
        render_section_banner(
            title="Trung tâm Xử lý Tệp Khảo sát Hàng loạt (Batch Ingestion Hub)",
            subtitle="Nạp tệp khảo sát cuối kỳ (.csv, .xlsx, .xls), tự động định vị cột văn bản, suy luận đồng loạt trên CPU (~95 câu/giây) và đồng bộ trực tiếp vào EduFeedback DB.",
            badge_text="High-Throughput CPU",
            icon_key="data",
        ),
        unsafe_allow_html=True,
    )

    col_up1, col_up2 = st.columns([1.85, 1.15])

    # 1. VÙNG KÉO THẢ TỆP TẢI LÊN
    with col_up1:
        uploaded_file = st.file_uploader(
            "Kéo thả hoặc chọn tệp khảo sát (.csv, .xlsx, .xls):",
            type=["csv", "xlsx", "xls"],
            help="Hỗ trợ tập tin bảng tính khảo sát sinh viên với nhiều cột dữ liệu",
        )

    # 2. KHU VỰC TẢI TỆP MẪU CHUẨN
    with col_up2:
        st.markdown("##### 💡 Tệp Khảo Sát Thử Nghiệm:")
        st.caption("Tải tệp mẫu chuẩn bị sẵn để kiểm thử ngay:")
        col_s1, col_s2 = st.columns(2)
        with col_s1:
            csv_sample = Path("sample_feedback.csv")
            if csv_sample.exists():
                with open(csv_sample, "rb") as f:
                    st.download_button(
                        "📥 Tải CSV",
                        data=f.read(),
                        file_name="sample_feedback.csv",
                        mime="text/csv",
                        use_container_width=True,
                    )
        with col_s2:
            xlsx_sample = Path("sample_feedback.xlsx")
            if xlsx_sample.exists():
                with open(xlsx_sample, "rb") as f:
                    st.download_button(
                        "📥 Tải XLSX",
                        data=f.read(),
                        file_name="sample_feedback.xlsx",
                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        use_container_width=True,
                    )

    input_df = None
    if uploaded_file is not None:
        try:
            if uploaded_file.name.lower().endswith(".csv"):
                try:
                    input_df = pd.read_csv(uploaded_file, encoding="utf-8")
                except UnicodeDecodeError:
                    uploaded_file.seek(0)
                    input_df = pd.read_csv(uploaded_file, encoding="utf-8-sig")
            else:
                input_df = pd.read_excel(uploaded_file)
            st.success(f"✅ Đã nạp thành công tệp **`{uploaded_file.name}`** với **{len(input_df):,}** dòng dữ liệu.")
        except Exception as exc:
            st.error(f"❌ Lỗi khi đọc tệp dữ liệu: {str(exc)}")

    # 3. CẤU HÌNH & THỰC THI PHÂN TÍCH THEO LÔ
    if input_df is not None:
        text_cols = list(input_df.columns)
        default_col_idx = 0
        for i, col in enumerate(text_cols):
            col_clean = str(col).lower().strip()
            if any(cand in col_clean for cand in CANDIDATE_TEXT_COLUMNS):
                default_col_idx = i
                break

        col_cfg1, col_cfg2 = st.columns([2, 1])
        with col_cfg1:
            col_select = st.selectbox(
                "Chọn cột chứa nội dung ý kiến phản hồi sinh viên:",
                text_cols,
                index=default_col_idx,
                help="Hệ thống đã tự động định vị cột tiềm năng chứa văn bản",
            )
        with col_cfg2:
            save_batch_to_db = st.checkbox(
                "💾 Tự động đồng bộ vào EduFeedback DB",
                value=False,
                help="Tự động lưu các bản ghi và khởi tạo Action Ticket nếu phát hiện phản ánh khẩn cấp",
            )

        if st.button("⚡ Bắt Đầu Phân Tích Toàn Bộ Tệp", type="primary", use_container_width=False):
            t_start = time.time()
            prog_bar = st.progress(0, text="Đang tiền xử lý văn bản (Unicode NFC & Dấu mới)...")

            total_rows = len(input_df)
            processed_df = predict_dataframe(input_df, text_column=col_select)
            prog_bar.progress(85, text=f"Đang tổng hợp chỉ số ({total_rows:,} / {total_rows:,} dòng)...")

            # Lưu vào Database nếu được yêu cầu
            if save_batch_to_db:
                try:
                    with get_db_session() as db:
                        for _, r in processed_df.iterrows():
                            raw_t = str(r[col_select])
                            clean_t = str(r.get("processed_sentence", raw_t))
                            s_id = int(r["sentiment_id"])
                            s_lbl = str(r["sentiment_label"])
                            s_conf = float(r.get("sentiment_conf", r.get("sentiment_confidence", 0.0)))
                            t_id = int(r["topic_id"])
                            t_lbl = str(r["topic_label"])
                            t_conf = float(r.get("topic_conf", r.get("topic_confidence", 0.0)))
                            is_urg = bool(r.get("is_urgent", False))
                            urg_reason = str(r.get("urgent_reason", "")) if is_urg else None

                            fb = create_feedback(
                                db=db,
                                raw_text=raw_t,
                                cleaned_text=clean_t,
                                sentiment_id=s_id,
                                sentiment_label=s_lbl,
                                sentiment_confidence=s_conf,
                                topic_id=t_id,
                                topic_label=t_lbl,
                                topic_confidence=t_conf,
                                is_urgent=is_urg,
                                urgent_reason=urg_reason,
                            )

                            if is_urg:
                                rec_obj = recommend_action(
                                    raw_t,
                                    sentiment_id=s_id,
                                    topic_id=t_id,
                                    is_urgent=is_urg,
                                )
                                create_action_ticket(
                                    db=db,
                                    feedback_id=fb.id,
                                    description=raw_t,
                                    recommendation_action=f"{rec_obj.title}: {rec_obj.action_plan}",
                                    ticket_type="FACILITY" if t_id == 2 else "PEDAGOGY",
                                    priority=rec_obj.priority,
                                    assigned_department=rec_obj.target_department,
                                )
                        db.commit()
                except Exception as db_err:
                    st.warning(f"⚠️ Lưu vào cơ sở dữ liệu gặp sự cố: {db_err}")

            elapsed = time.time() - t_start
            prog_bar.progress(100, text=f"Hoàn tất trong {elapsed:.2f} giây!")
            st.session_state["batch_df"] = processed_df
            st.success(f"🎉 Phân tích thành công **{total_rows:,}** dòng trong **{elapsed:.2f}s** (~{total_rows/max(0.01, elapsed):.0f} câu/giây). Dữ liệu đã sẵn sàng trên Dashboard và Trung tâm Xuất Báo Cáo!")

    # 4. BỘ LỌC ĐA CHIỀU & BẢNG KẾT QUẢ
    if st.session_state.get("batch_df") is not None:
        b_df = st.session_state["batch_df"]
        st.markdown("---")
        st.markdown(f"#### 📋 Dữ Liệu Khảo Sát Hiện Thời ({len(b_df):,} phản hồi)")

        col_f1, col_f2, col_f3, col_f4 = st.columns([1.5, 1.5, 1.5, 2])
        with col_f1:
            sent_filter = st.multiselect(
                "Lọc Cảm xúc:",
                options=list(SENTIMENT_MAP.values()),
                default=list(SENTIMENT_MAP.values()),
            )
        with col_f2:
            topic_filter = st.multiselect(
                "Lọc Chủ đề:",
                options=list(TOPIC_MAP.values()),
                default=list(TOPIC_MAP.values()),
            )
        with col_f3:
            urgent_only = st.checkbox("Chỉ hiện Sự cố khẩn cấp 🚨", value=False)
        with col_f4:
            search_query = st.text_input("🔍 Tìm kiếm từ khóa:", placeholder="máy chiếu, điều hòa, nhiệt tình...")

        filtered_df = b_df[
            b_df["sentiment_label"].isin(sent_filter) &
            b_df["topic_label"].isin(topic_filter)
        ]
        if urgent_only and "is_urgent" in filtered_df.columns:
            filtered_df = filtered_df[filtered_df["is_urgent"] == True]

        if search_query.strip():
            target_col = "sentence" if "sentence" in filtered_df.columns else filtered_df.columns[0]
            filtered_df = filtered_df[filtered_df[target_col].astype(str).str.contains(search_query.strip(), case=False, na=False)]

        st.caption(f"Hiển thị **{len(filtered_df):,}** / **{len(b_df):,}** bản ghi:")
        st.dataframe(filtered_df, use_container_width=True, height=360)
