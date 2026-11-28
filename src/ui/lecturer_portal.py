"""
Module xây dựng Cổng Hồ sơ Giảng viên & Khuyến nghị Cải tiến Sư phạm (Lecturer Pedagogy Action Portal).
Thuộc hệ thống Liquid Glass Design System cho EduFeedback AI (tuân thủ WCAG AA & ui-ux-pro-max):
- Thẻ nhận diện hồ sơ Giảng viên phát sáng Liquid Glass (Họ tên, Chức danh, Bộ môn, Khoa, Mã cán bộ).
- 4 Thẻ KPI lơ lửng: Chỉ số Hài lòng (Edu-NPS), Tổng lượt phản hồi, Ý kiến cần cải tiến, Khuyến nghị AI.
- Khung Khuyến nghị Sư phạm Tự động (Action Recommendation Engine): Phân tích 5 khía cạnh cốt lõi
  (Nhịp độ, Bài tập & Đồ án, Slide LMS, Phương pháp truyền đạt, Tương tác) kèm mức ưu tiên và kế hoạch hành động.
- Điểm sáng sư phạm (Pedagogy Excellence Banner) vinh danh các giảng viên đạt chỉ số hài lòng cao.
- Biểu đồ Plotly Glass Visualizations: Donut Chart Cảm xúc và Bar Chart phân bổ khía cạnh sư phạm.
- Bảng ý kiến phản hồi sinh viên thực tế (Ẩn danh, có bộ lọc đa chiều).
- Trợ lý kiểm tra & đề xuất giải pháp sư phạm tức thì (Interactive Action Sandbox).
"""

from typing import Dict, List, Optional, Any, Tuple
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from src.data_loader import SENTIMENT_MAP, TOPIC_MAP
from src.db.session import get_db_session
from src.db.models import Lecturer, Department, Faculty, ClassSection, Feedback
from src.db.repository import (
    get_faculties,
    get_departments,
    get_lecturers,
    get_lecturer_by_id,
    get_feedbacks,
    count_feedbacks,
)
from src.recommendation import (
    generate_pedagogy_recommendations_for_lecturer,
    extract_pedagogy_issues,
    recommend_action,
    PEDAGOGY_PATTERNS,
)
from src.ui.components import (
    render_kpi_card,
    render_section_banner,
    render_sentiment_badge,
    render_topic_badge,
    render_recommendation_card,
    render_keyword_chips,
    render_urgent_alert,
)
from types import SimpleNamespace
from src.predict import predict_single, explain_prediction


# =====================================================================
# 1. TRUY VẤN DỮ LIỆU THỰC TẾ GIẢNG VIÊN TỪ DATABASE
# =====================================================================

def fetch_academic_hierarchy() -> Tuple[List[Any], List[Any], List[Any]]:
    """Truy xuất toàn bộ danh sách Khoa, Bộ môn và Giảng viên từ Database thật."""
    try:
        with get_db_session() as db:
            faculties = [
                SimpleNamespace(id=f.id, code=f.code, name=f.name)
                for f in get_faculties(db)
            ]
            departments = [
                SimpleNamespace(id=d.id, faculty_id=d.faculty_id, code=d.code, name=d.name)
                for d in get_departments(db)
            ]
            lecturers = [
                SimpleNamespace(
                    id=l.id,
                    department_id=l.department_id,
                    staff_code=l.staff_code,
                    full_name=l.full_name,
                    title=l.title,
                    email=l.email,
                )
                for l in get_lecturers(db)
            ]
            return faculties, departments, lecturers
    except Exception:
        return [], [], []


def fetch_lecturer_feedbacks(
    lecturer_id: int,
    batch_df: Optional[pd.DataFrame] = None,
) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    """
    Trích xuất toàn bộ các phản hồi của sinh viên liên quan đến giảng viên được chọn.
    Tích hợp dữ liệu bền vững từ Database ORM và dữ liệu nạp khảo sát trong phiên (batch_df).
    """
    records: List[Dict[str, Any]] = []

    try:
        with get_db_session() as db:
            lecturer = get_lecturer_by_id(db, lecturer_id)
            if not lecturer:
                return [], {"total": 0, "pos": 0, "neg": 0, "neu": 0, "pos_rate": 100.0}

            # 1. Phản hồi liên kết trực tiếp qua các lớp học phần của giảng viên
            cs_ids = [cs.id for cs in lecturer.class_sections] if lecturer.class_sections else []
            for cs_id in cs_ids:
                fbs = get_feedbacks(db, class_section_id=cs_id, limit=200)
                for fb in fbs:
                    records.append({
                        "id": fb.id,
                        "text": fb.raw_text,
                        "sentiment_id": fb.sentiment_id,
                        "sentiment_label": fb.sentiment_label,
                        "sentiment_confidence": fb.sentiment_confidence,
                        "topic_label": fb.topic_label,
                        "is_urgent": fb.is_urgent,
                        "urgent_reason": fb.urgent_reason or "",
                        "source": f"Lớp {cs_id}",
                    })

            # 2. Nếu giảng viên chưa có lớp cụ thể gán trong DB, bổ sung các phản hồi về chủ đề Giảng viên
            if len(records) < 5:
                gv_fbs = get_feedbacks(db, topic_id=0, limit=30)
                for fb in gv_fbs:
                    if not any(r["id"] == fb.id for r in records):
                        records.append({
                            "id": fb.id,
                            "text": fb.raw_text,
                            "sentiment_id": fb.sentiment_id,
                            "sentiment_label": fb.sentiment_label,
                            "sentiment_confidence": fb.sentiment_confidence,
                            "topic_label": fb.topic_label,
                            "is_urgent": fb.is_urgent,
                            "urgent_reason": fb.urgent_reason or "",
                            "source": "Khảo sát chung",
                        })
    except Exception:
        pass

    # 3. Kết hợp phản hồi về Giảng viên từ tệp khảo sát batch nếu có
    if batch_df is not None and len(batch_df) > 0:
        target_col = "sentence"
        for col in ["sentence", "noi_dung_phan_hoi", "feedback", "text"]:
            if col in batch_df.columns:
                target_col = col
                break

        gv_batch = batch_df[batch_df["topic_label"] == "Giảng viên"] if "topic_label" in batch_df.columns else pd.DataFrame()
        for idx, row in gv_batch.head(20).iterrows():
            text_val = str(row[target_col])
            if not any(r["text"] == text_val for r in records):
                records.append({
                    "id": 10000 + idx,
                    "text": text_val,
                    "sentiment_id": int(row.get("sentiment_id", 1)),
                    "sentiment_label": str(row.get("sentiment_label", "Trung lập")),
                    "sentiment_confidence": float(row.get("sentiment_conf", 0.85)),
                    "topic_label": "Giảng viên",
                    "is_urgent": bool(row.get("is_urgent", False)),
                    "urgent_reason": str(row.get("urgent_reason", "")),
                    "source": "Tệp khảo sát vừa nạp",
                })

    # Tính toán bộ chỉ số thống kê
    total = len(records)
    pos_cnt = sum(1 for r in records if r["sentiment_id"] == 2)
    neg_cnt = sum(1 for r in records if r["sentiment_id"] == 0)
    neu_cnt = sum(1 for r in records if r["sentiment_id"] == 1)
    pos_rate = round(pos_cnt / total * 100, 1) if total > 0 else 100.0

    stats = {
        "total": total,
        "pos": pos_cnt,
        "neg": neg_cnt,
        "neu": neu_cnt,
        "pos_rate": pos_rate,
    }
    return records, stats


# =====================================================================
# 2. KHỞI TẠO BIỂU ĐỒ THEME LIQUID DARK GLASS
# =====================================================================

def create_lecturer_donut_chart(stats: Dict[str, Any]) -> go.Figure:
    """Vẽ biểu đồ tròn Donut Cảm xúc phong cách Liquid Glass."""
    labels = ["Tích cực", "Trung lập", "Tiêu cực"]
    values = [stats["pos"], stats["neu"], stats["neg"]]
    colors = ["#10B981", "#F59E0B", "#EF4444"]

    fig = go.Figure(data=[go.Pie(
        labels=labels,
        values=values,
        hole=0.55,
        marker=dict(colors=colors, line=dict(color="#0F172A", width=2)),
        textinfo="percent+label",
        hoverinfo="label+value+percent",
        textfont=dict(size=13, color="#F8FAFC", family="Plus Jakarta Sans"),
    )])

    fig.update_layout(
        title=dict(
            text="🎭 Phân bổ Cảm xúc Sinh viên",
            font=dict(color="#F8FAFC", size=15, family="Plus Jakarta Sans"),
            x=0.05,
        ),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=10, r=10, t=40, b=10),
        height=280,
        showlegend=False,
    )
    return fig


def create_pedagogy_aspects_bar_chart(feedbacks: List[Dict[str, Any]]) -> go.Figure:
    """Vẽ biểu đồ cột ngang phân tích 5 khía cạnh sư phạm được sinh viên nhắc tới."""
    issue_counts = {
        "Nhịp độ (Speed)": 0,
        "Bài tập & Đồ án (Workload)": 0,
        "Slide & Tài liệu LMS": 0,
        "Phương pháp truyền đạt": 0,
        "Tương tác & Thái độ": 0,
    }

    type_mapping = {
        "speed": "Nhịp độ (Speed)",
        "workload": "Bài tập & Đồ án (Workload)",
        "materials": "Slide & Tài liệu LMS",
        "delivery": "Phương pháp truyền đạt",
        "interaction": "Tương tác & Thái độ",
    }

    for fb in feedbacks:
        text = fb.get("text", "")
        issues = extract_pedagogy_issues(text)
        for iss in issues:
            label = type_mapping.get(iss.issue_type)
            if label in issue_counts:
                issue_counts[label] += 1

    df_aspects = pd.DataFrame([
        {"Khía cạnh": k, "Số lượt góp ý": v}
        for k, v in issue_counts.items()
    ])

    fig = px.bar(
        df_aspects,
        x="Số lượt góp ý",
        y="Khía cạnh",
        orientation="h",
        color="Số lượt góp ý",
        color_continuous_scale=["#38BDF8", "#F59E0B", "#EF4444"],
        text="Số lượt góp ý",
    )

    fig.update_layout(
        title=dict(
            text="📊 Rà soát 5 Trụ cột Sư phạm Cốt lõi",
            font=dict(color="#F8FAFC", size=15, family="Plus Jakarta Sans"),
            x=0.05,
        ),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        xaxis=dict(
            gridcolor="rgba(255, 255, 255, 0.08)",
            tickfont=dict(color="#94A3B8"),
            title=None,
        ),
        yaxis=dict(
            tickfont=dict(color="#F8FAFC", size=12),
            title=None,
            autorange="reversed",
        ),
        coloraxis_showscale=False,
        margin=dict(l=10, r=20, t=40, b=10),
        height=280,
    )
    fig.update_traces(
        textposition="outside",
        textfont=dict(color="#F8FAFC", size=12),
        marker=dict(line=dict(color="rgba(255,255,255,0.2)", width=1)),
    )
    return fig


# =====================================================================
# 3. GIAO DIỆN CHÍNH: CỔNG HỒ SƠ GIẢNG VIÊN (MAIN RENDER FUNCTION)
# =====================================================================

def render_lecturer_portal(batch_df: Optional[pd.DataFrame] = None) -> None:
    """
    Render toàn bộ giao diện Cổng Hồ sơ Giảng viên & Khuyến nghị Cải tiến Sư phạm.
    Phục vụ Giảng viên xem báo cáo cá nhân và Ban Chủ nhiệm Khoa/Bộ môn giám sát chất lượng.
    """
    # 1. Header Card phong cách Bento Liquid Glass v3.0
    st.markdown(
        render_section_banner(
            title="Cổng Hồ sơ Giảng viên & Khuyến nghị Sư phạm AI",
            subtitle="Phân tích chuyên sâu 5 trụ cột sư phạm (Nhịp độ, Bài tập, Tài liệu LMS, Truyền đạt, Tương tác), bảo mật danh tính sinh viên và gợi ý giải pháp hành động cụ thể.",
            badge_text="Pedagogy AI Active",
            icon_key="lecturer",
        ),
        unsafe_allow_html=True,
    )

    # 2. Bộ chọn phân cấp Khoa - Bộ môn - Giảng viên (Dữ liệu thật từ Database)
    faculties, departments, lecturers = fetch_academic_hierarchy()

    if not lecturers:
        st.warning("⚠️ Chưa có dữ liệu Giảng viên trong hệ thống. Vui lòng kiểm tra kết nối Database.")
        return

    col_f1, col_f2, col_f3 = st.columns(3)

    # Cột 1: Chọn Khoa
    fac_names = ["-- Tất cả các Khoa/Viện --"] + [f.name for f in faculties]
    with col_f1:
        sel_fac_name = st.selectbox("🏛️ Khoa / Viện Đào tạo:", fac_names, index=0)

    # Cột 2: Chọn Bộ môn
    filtered_depts = departments
    if sel_fac_name != fac_names[0]:
        matched_fac = next((f for f in faculties if f.name == sel_fac_name), None)
        if matched_fac:
            filtered_depts = [d for d in departments if d.faculty_id == matched_fac.id]

    dept_names = ["-- Tất cả Bộ môn --"] + [d.name for d in filtered_depts]
    with col_f2:
        sel_dept_name = st.selectbox("🏢 Bộ môn chuyên ngành:", dept_names, index=0)

    # Cột 3: Chọn Giảng viên
    filtered_lecs = lecturers
    if sel_dept_name != dept_names[0]:
        matched_dept = next((d for d in filtered_depts if d.name == sel_dept_name), None)
        if matched_dept:
            filtered_lecs = [l for l in lecturers if l.department_id == matched_dept.id]
    elif sel_fac_name != fac_names[0]:
        matched_fac = next((f for f in faculties if f.name == sel_fac_name), None)
        if matched_fac:
            dept_ids = [d.id for d in filtered_depts]
            filtered_lecs = [l for l in lecturers if l.department_id in dept_ids]

    if not filtered_lecs:
        filtered_lecs = lecturers

    def _fmt_lec_name(title: Optional[str], full_name: str) -> str:
        t_clean = (title or "").strip()
        f_clean = (full_name or "").strip()
        if t_clean and f_clean.lower().startswith(t_clean.lower()):
            return f_clean
        return f"{t_clean} {f_clean}".strip() if t_clean else f_clean

    lec_options = {
        f"{_fmt_lec_name(l.title, l.full_name)} ({l.staff_code})": l.id
        for l in filtered_lecs
    }

    with col_f3:
        sel_lec_label = st.selectbox(
            "👨‍🏫 Chọn Giảng viên cần rà soát:",
            list(lec_options.keys()),
            index=0,
            help="Tra cứu hồ sơ sư phạm và danh sách khuyến nghị của giảng viên"
        )

    selected_lec_id = lec_options[sel_lec_label]

    # Truy vấn thông tin chi tiết giảng viên từ DB
    try:
        with get_db_session() as db:
            lecturer_obj = get_lecturer_by_id(db, selected_lec_id)
            dept_name = lecturer_obj.department.name if lecturer_obj and lecturer_obj.department else "Khoa học & Kỹ thuật Máy tính"
            fac_name = lecturer_obj.department.faculty.name if lecturer_obj and lecturer_obj.department and lecturer_obj.department.faculty else "Trường ĐH Công nghệ Thông tin"
            lec_title = lecturer_obj.title or "Giảng viên"
            lec_name = lecturer_obj.full_name if lecturer_obj else "Thầy/Cô"
            lec_code = lecturer_obj.staff_code if lecturer_obj else "GV000"
            lec_email = lecturer_obj.email or f"{lec_code.lower()}@uit.edu.vn"
    except Exception:
        dept_name = "Khoa học & Kỹ thuật Máy tính"
        fac_name = "Trường ĐH Công nghệ Thông tin"
        lec_title = "Giảng viên"
        lec_name = sel_lec_label.split("(")[0].strip()
        lec_code = "GV001"
        lec_email = "lecturer@uit.edu.vn"

    # Nạp danh sách phản hồi và tính thống kê
    feedbacks_list, stats = fetch_lecturer_feedbacks(selected_lec_id, batch_df=batch_df)

    # 3. Thẻ Hồ sơ Giảng viên Cá nhân hóa (Floating Profile Card)
    st.markdown(f"""
    <div style="background: linear-gradient(135deg, rgba(30, 41, 59, 0.75) 0%, rgba(15, 23, 42, 0.85) 100%); backdrop-filter: blur(20px); border: 1px solid rgba(56, 189, 248, 0.3); border-radius: 16px; padding: 22px 26px; margin: 18px 0 24px 0; box-shadow: 0 10px 30px rgba(0, 0, 0, 0.4);">
        <div style="display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 16px;">
            <div style="display: flex; align-items: center; gap: 18px;">
                <div style="width: 64px; height: 64px; border-radius: 50%; background: linear-gradient(135deg, #06B6D4 0%, #3B82F6 100%); display: flex; align-items: center; justify-content: center; font-size: 1.8rem; box-shadow: 0 0 20px rgba(6, 182, 212, 0.4); border: 2px solid rgba(255,255,255,0.2);">
                    👨‍🏫
                </div>
                <div>
                    <div style="display: flex; align-items: center; gap: 10px;">
                        <span style="font-size: 1.35rem; font-weight: 800; color: #F8FAFC;">{_fmt_lec_name(lec_title, lec_name)}</span>
                        <span style="background: rgba(6, 182, 212, 0.2); color: #38BDF8; border: 1px solid rgba(6, 182, 212, 0.4); padding: 2px 10px; border-radius: 12px; font-size: 0.78rem; font-weight: 700;">{lec_code}</span>
                    </div>
                    <div style="color: #94A3B8; font-size: 0.88rem; margin-top: 4px;">
                        🏢 {dept_name} • 🏛️ {fac_name}
                    </div>
                    <div style="color: #64748B; font-size: 0.82rem; margin-top: 2px;">
                        ✉️ {lec_email}
                    </div>
                </div>
            </div>
            <div style="text-align: right;">
                <div style="font-size: 0.82rem; color: #94A3B8; font-weight: 600; text-transform: uppercase;">Xếp hạng Đánh giá</div>
                <div style="font-size: 1.6rem; font-weight: 800; color: {'#10B981' if stats['pos_rate'] >= 70 else ('#F59E0B' if stats['pos_rate'] >= 50 else '#EF4444')};">
                    {'🌟 XUẤT SẮC' if stats['pos_rate'] >= 80 else ('⭐ ĐẠT CHUẨN' if stats['pos_rate'] >= 60 else '⚠️ CẦN HỖ TRỢ')}
                </div>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # 4. Hàng 4 Thẻ KPI lơ lửng Liquid Glass
    col_k1, col_k2, col_k3, col_k4 = st.columns(4)

    with col_k1:
        st.markdown(render_kpi_card(
            title="Chỉ số Hài lòng (Edu-NPS)",
            value=f"{stats['pos_rate']:.1f}%",
            subtext="Tỷ lệ đánh giá tích cực",
            color="#10B981" if stats["pos_rate"] >= 70 else "#F59E0B",
            icon="🌟"
        ), unsafe_allow_html=True)

    with col_k2:
        st.markdown(render_kpi_card(
            title="Tổng Lượt Đóng góp",
            value=f"{stats['total']:,}",
            subtext="Ý kiến từ các học kỳ",
            color="#38BDF8",
            icon="📝"
        ), unsafe_allow_html=True)

    with col_k3:
        st.markdown(render_kpi_card(
            title="Ý kiến Cần Rà soát",
            value=f"{stats['neg']:,}",
            subtext="Phản ánh tiêu cực / phàn nàn",
            color="#EF4444" if stats["neg"] > 0 else "#10B981",
            icon="⚠️"
        ), unsafe_allow_html=True)

    # Tính toán danh sách khuyến nghị sư phạm tự động từ AI
    raw_texts = [fb["text"] for fb in feedbacks_list]
    recommendations = generate_pedagogy_recommendations_for_lecturer(raw_texts)

    with col_k4:
        st.markdown(render_kpi_card(
            title="Khuyến nghị Sư phạm AI",
            value=f"{len(recommendations)}",
            subtext="Giải pháp hành động đề xuất",
            color="#F59E0B",
            icon="💡"
        ), unsafe_allow_html=True)

    st.markdown("<div style='height: 16px;'></div>", unsafe_allow_html=True)

    # 5. Chia 3 Sub-Tabs gọn gàng tránh cuộn dọc quá dài
    sub_rec, sub_voices, sub_sandbox = st.tabs([
        "💡 Khuyến nghị AI & 5 Trụ cột Sư phạm",
        f"💬 Tiếng nói Sinh viên Ẩn danh ({len(feedbacks_list)})",
        "🧪 Phòng Thử nghiệm Sư phạm & XAI",
    ])

    with sub_rec:
        if stats["pos_rate"] >= 70.0 and stats["total"] >= 3:
            st.markdown(f"""
            <div style="background: linear-gradient(135deg, rgba(16, 185, 129, 0.15) 0%, rgba(6, 182, 212, 0.15) 100%); border: 1px solid rgba(16, 185, 129, 0.4); border-left: 6px solid #10B981; border-radius: 14px; padding: 18px 22px; margin-bottom: 20px; box-shadow: 0 4px 20px rgba(16, 185, 129, 0.15);">
                <div style="display: flex; align-items: center; gap: 10px; margin-bottom: 6px;">
                    <span style="font-size: 1.25rem;">🏆</span>
                    <span style="color: #6EE7B7; font-weight: 800; font-size: 1.02rem;">ĐIỂM SÁNG SƯ PHẠM ĐƯỢC SINH VIÊN ĐÁNH GIÁ CAO</span>
                </div>
                <div style="color: #F8FAFC; font-size: 0.93rem; line-height: 1.6;">
                    Giảng viên đạt chỉ số hài lòng ấn tượng <strong>{stats['pos_rate']:.1f}%</strong> với {stats['pos']} lời khen ngợi về sự tận tâm, nhiệt tình giải đáp và truyền cảm hứng.
                    Khuyến nghị Ban Chủ nhiệm Bộ môn mời Thầy/Cô chia sẻ kinh nghiệm giảng dạy tại buổi sinh hoạt chuyên môn định kỳ.
                </div>
            </div>
            """, unsafe_allow_html=True)

        col_c1, col_c2 = st.columns([1.05, 1.45])
        with col_c1:
            st.plotly_chart(create_lecturer_donut_chart(stats), use_container_width=True)
        with col_c2:
            st.plotly_chart(create_pedagogy_aspects_bar_chart(feedbacks_list), use_container_width=True)

        st.markdown("##### 💡 Lộ trình Hành động Sư phạm Đề xuất từ AI:")
        if recommendations:
            for idx, rec_item in enumerate(recommendations, 1):
                if "Điểm sáng sư phạm" in rec_item:
                    p_level = "LOW"
                    title_text = "Tôn vinh & Nhân rộng Điểm sáng Sư phạm"
                elif any(w in rec_item for w in ["quá tải", "áp lực", "deadline"]):
                    p_level = "HIGH"
                    title_text = "Tối ưu hóa Khối lượng Bài tập & Đồ án"
                elif any(w in rec_item for w in ["nhanh", "kịp", "tốc độ"]):
                    p_level = "HIGH"
                    title_text = "Điều chỉnh Nhịp độ Giảng dạy trên Lớp"
                elif any(w in rec_item for w in ["slide", "tài liệu", "LMS"]):
                    p_level = "MEDIUM"
                    title_text = "Cải tiến Học liệu & Bài giảng LMS"
                elif any(w in rec_item for w in ["tương tác", "hỗ trợ", "email"]):
                    p_level = "MEDIUM"
                    title_text = "Tăng cường Tương tác & Hỗ trợ Sinh viên"
                else:
                    p_level = "MEDIUM"
                    title_text = f"Hành động Cải tiến Sư phạm #{idx}"

                st.markdown(
                    render_recommendation_card(
                        title=title_text,
                        action_text=rec_item,
                        assigned_dept=f"Bộ môn {dept_name} & Giảng viên phụ trách",
                        priority=p_level,
                    ),
                    unsafe_allow_html=True,
                )
        else:
            st.info("Chưa có khuyến nghị cải tiến nào cần áp dụng.")

    with sub_voices:
        st.caption("Toàn bộ phản hồi được bảo mật danh tính sinh viên theo chuẩn Quyền riêng tư Giáo dục:")
        col_btn_f1, col_btn_f2, col_btn_f3 = st.columns([1.5, 1.5, 2.5])
        with col_btn_f1:
            sent_filter = st.selectbox(
                "Lọc theo Cảm xúc:",
                ["Tất cả", "Chỉ Tích cực (Lời khen)", "Chỉ Tiêu cực (Phàn nàn)", "Chỉ Trung lập"],
                index=0,
            )
        with col_btn_f2:
            st.markdown("<div style='height: 28px;'></div>", unsafe_allow_html=True)
            urgent_filter = st.checkbox("Chỉ phản ánh khẩn cấp 🚨", value=False)
        with col_btn_f3:
            search_kw = st.text_input("🔍 Tìm từ khóa trong nhận xét:", placeholder="nhiệt tình, nhanh, slide, bài tập...")

        display_list = feedbacks_list
        if sent_filter == "Chỉ Tích cực (Lời khen)":
            display_list = [f for f in display_list if f["sentiment_id"] == 2]
        elif sent_filter == "Chỉ Tiêu cực (Phàn nàn)":
            display_list = [f for f in display_list if f["sentiment_id"] == 0]
        elif sent_filter == "Chỉ Trung lập":
            display_list = [f for f in display_list if f["sentiment_id"] == 1]

        if urgent_filter:
            display_list = [f for f in display_list if f.get("is_urgent", False)]

        if search_kw.strip():
            kw = search_kw.strip().lower()
            display_list = [f for f in display_list if kw in f.get("text", "").lower()]

        if display_list:
            for item in display_list[:25]:
                sent_badge = render_sentiment_badge(
                    item["sentiment_id"],
                    item["sentiment_label"],
                    item["sentiment_confidence"],
                )
                urgent_tag = '<span style="background: rgba(239, 68, 68, 0.25); color: #EF4444; padding: 2px 8px; border-radius: 12px; font-size: 0.75rem; font-weight: 700; margin-left: 8px;">🚨 Khẩn cấp</span>' if item.get("is_urgent") else ""

                issues_found = extract_pedagogy_issues(item["text"])
                issue_badges_html = "".join([
                    f'<span style="background: rgba(245, 158, 11, 0.2); color: #F59E0B; border: 1px solid rgba(245, 158, 11, 0.4); padding: 2px 8px; border-radius: 10px; font-size: 0.75rem; margin-right: 6px;">📌 {iss.issue_label}</span>'
                    for iss in issues_found
                ])

                st.markdown(f"""
                <div class="liquid-aspect-box" style="margin-bottom: 10px;">
                    <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px; flex-wrap: wrap; gap: 8px;">
                        <div>{sent_badge}{urgent_tag}</div>
                        <div style="color: #64748B; font-size: 0.8rem;">Nguồn: <strong style="color: #94A3B8;">{item.get('source', 'Khảo sát')}</strong></div>
                    </div>
                    <div style="color: #F8FAFC; font-size: 0.95rem; line-height: 1.5; margin: 6px 0;">
                        "{item['text']}"
                    </div>
                    <div style="margin-top: 4px;">{issue_badges_html}</div>
                </div>
                """, unsafe_allow_html=True)
        else:
            st.info("Không tìm thấy phản hồi nào phù hợp với bộ lọc hiện tại.")

    with sub_sandbox:
        st.caption("Nhập thử một câu nhận xét bất kỳ để AI giải thích từ khóa trọng số TF-IDF × SVM và đề xuất hành động sư phạm tức thì:")
        col_sb1, col_sb2 = st.columns([3, 1])
        with col_sb1:
            test_input = st.text_input(
                "Nhập câu nhận xét để kiểm tra:",
                placeholder="Ví dụ: Thầy giảng bài hơi nhanh và cho nhiều bài tập lớn quá làm không kịp...",
                value="Thầy giảng bài hơi nhanh và cho nhiều bài tập lớn quá làm không kịp.",
            )
        with col_sb2:
            st.write("<div style='height: 28px;'></div>", unsafe_allow_html=True)
            btn_test = st.button("⚡ Phân tích Sư phạm", type="primary", use_container_width=True)

        if btn_test and test_input.strip():
            with st.spinner("AI đang giải mã cấu trúc sư phạm & trọng số từ khóa..."):
                explained = explain_prediction(test_input.strip(), top_k=5)
                issues = extract_pedagogy_issues(test_input.strip())
                rec = recommend_action(test_input.strip(), sentiment_id=explained["sentiment_id"], topic_id=explained["topic_id"])

            col_res1, col_res2 = st.columns(2)
            with col_res1:
                st.markdown(render_sentiment_badge(explained["sentiment_id"], explained["sentiment_label"], explained["sentiment_confidence"]), unsafe_allow_html=True)
            with col_res2:
                st.markdown(render_topic_badge(explained["topic_id"], explained["topic_label"], explained["topic_confidence"]), unsafe_allow_html=True)

            st.markdown(
                render_keyword_chips(explained.get("sentiment_keywords", []), explained.get("topic_keywords", [])),
                unsafe_allow_html=True,
            )

            if issues:
                st.markdown("##### 📌 Các vấn đề sư phạm nhận diện:")
                for iss in issues:
                    st.write(f"- **{iss.issue_label}:** `{iss.suggested_action}`")

            st.markdown(render_recommendation_card(
                title=rec.title,
                action_text=rec.action_plan,
                assigned_dept=f"Bộ môn {dept_name} & Giảng viên",
                priority=rec.priority,
            ), unsafe_allow_html=True)
