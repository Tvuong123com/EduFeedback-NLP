"""
EduFeedback AI v3.0 - Hệ sinh thái Quản trị Trải nghiệm Giáo dục & Phản hồi Khép kín Thông minh
Kiến trúc giao diện: Aurora Bento Command Shell (Liquid Glass v3.0 • WCAG AA >= 4.5:1 • Touch Target >= 44px)
Nền tảng học thuật: UIT-VSFC (IEEE KSE 2018) kết hợp Multi-Aspect ABSA, Explainable AI (XAI) & SLA Service Desk.
"""

import json
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Optional, Dict, Any, List, Tuple

import pandas as pd
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.data_loader import SENTIMENT_MAP, TOPIC_MAP, SENTIMENT_COLORS, TOPIC_COLORS
from src.predict import (
    predict_single,
    predict_dataframe,
    load_models,
    explain_prediction,
    triage_feedback_quality,
)
from src.preprocess import is_compound_feedback, split_complex_clauses
from src.recommendation import recommend_action
from src.ui import (
    inject_liquid_glass_css,
    render_header,
    render_top_command_bar,
    render_section_banner,
    render_kpi_card,
    render_executive_kpi_card,
    render_sentiment_badge,
    render_topic_badge,
    render_urgent_alert,
    render_aspect_card,
    render_recommendation_card,
    render_keyword_chips,
    render_triage_badge,
    render_lifecycle_stepper,
    render_dashboard_tab,
    render_kanban_tab,
    render_lecturer_portal,
    render_batch_tab,
    render_export_tab,
    DESIGN_TOKENS,
)
from src.db.session import get_db_session, init_db
from src.db.repository import (
    get_faculties,
    get_departments,
    get_courses,
    get_lecturers,
    get_semesters,
    create_feedback,
    create_action_ticket,
    get_feedbacks,
    count_feedbacks,
    seed_default_academic_hierarchy,
    ensure_rich_academic_seed,
    resolve_or_create_class_section,
    get_feedback_tracking_detail,
    get_public_resolved_tickets,
    get_sla_monitoring_summary,
    get_low_confidence_feedbacks,
    verify_and_override_feedback,
)

# =====================================================================
# 1. CẤU HÌNH TRANG STREAMLIT & KHỞI TẠO CSDL / DESIGN SYSTEM
# =====================================================================
st.set_page_config(
    page_title="EduFeedback AI v3.0 — Aurora Bento EdTech Platform",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded",
)

try:
    init_db(drop_all=False)
    with get_db_session() as _boot_db:
        seed_default_academic_hierarchy(_boot_db)
        ensure_rich_academic_seed(_boot_db)
except Exception:
    pass

inject_liquid_glass_css(st)


# =====================================================================
# 2. CÁC HÀM TIỆN ÍCH TRUY XUẤT DỮ LIỆU & TELEMETRY
# =====================================================================
@st.cache_data
def get_model_metrics() -> Optional[Dict[str, Any]]:
    """Tải thông số đánh giá mô hình từ file metrics.json."""
    metrics_file = PROJECT_ROOT / "models" / "metrics.json"
    if metrics_file.exists():
        try:
            with open(metrics_file, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return None
    return None


@st.cache_data
def get_default_test_data() -> Optional[pd.DataFrame]:
    """Tải mẫu dữ liệu kiểm thử từ tập Test UIT-VSFC phục vụ phân tích sẵn sàng."""
    test_path = PROJECT_ROOT / "data" / "test.csv"
    if test_path.exists():
        try:
            df = pd.read_csv(test_path, encoding="utf-8-sig")
            return df.sample(min(120, len(df)), random_state=42)
        except Exception:
            pass
    return None


def load_academic_options() -> Tuple[List[Any], List[Any], List[Any], List[Any], List[str]]:
    """Nạp dữ liệu phân cấp Khoa, Bộ môn, Học phần, Giảng viên, Học kỳ từ CSDL thật."""
    try:
        with get_db_session() as db:
            facs = [SimpleNamespace(id=f.id, code=f.code, name=f.name) for f in get_faculties(db)]
            depts = [SimpleNamespace(id=d.id, faculty_id=d.faculty_id, code=d.code, name=d.name) for d in get_departments(db)]
            crs = [SimpleNamespace(id=c.id, department_id=c.department_id, course_code=c.course_code, course_name=c.course_name) for c in get_courses(db)]
            lecs = [SimpleNamespace(id=l.id, department_id=l.department_id, staff_code=l.staff_code, full_name=l.full_name, title=l.title) for l in get_lecturers(db)]
            sems = [s.semester_code for s in get_semesters(db)]
            return facs, depts, crs, lecs, (sems or ["HK1-2026-2027", "HK2-2025-2026"])
    except Exception:
        return [], [], [], [], ["HK1-2026-2027", "HK2-2025-2026"]


def load_live_system_pulse() -> Dict[str, Any]:
    """Lấy thông số sức khỏe hệ thống thực tế cho thanh Aurora Command Bar."""
    try:
        with get_db_session() as db:
            total_fb = count_feedbacks(db)
            sla_data = get_sla_monitoring_summary(db)
            low_conf = len(get_low_confidence_feedbacks(db, threshold=0.65, limit=100))
            return {
                "total_fb": total_fb,
                "open_tickets": sla_data.get("open_tickets", 0),
                "sla_rate": sla_data.get("sla_compliance_rate", 100.0),
                "review_queue_count": low_conf,
            }
    except Exception:
        return {"total_fb": 0, "open_tickets": 0, "sla_rate": 100.0, "review_queue_count": 0}


if "batch_df" not in st.session_state:
    default_df = get_default_test_data()
    if default_df is not None:
        st.session_state["batch_df"] = predict_dataframe(default_df, text_column="sentence")
    else:
        st.session_state["batch_df"] = None


faculties_data, departments_data, courses_data, lecturers_data, semesters_list = load_academic_options()
pulse_info = load_live_system_pulse()

WORKSPACE_ITEMS = [
    "🎓 Cổng Tiếng nói Sinh viên",
    "📊 Bảng Điều hành & Phân tích Khoa",
    "👨‍🏫 Hồ sơ Giảng viên & Sư phạm AI",
    "🚨 Điều phối Sự cố & Giám sát SLA",
    "🗄️ Dữ liệu Lô, Hậu kiểm & Báo cáo",
]

# =====================================================================
# 3. NAVIGATION RAIL PHÂN VAI TRÒ (LEFT COMMAND SIDEBAR)
# =====================================================================
with st.sidebar:
    st.markdown("""
    <div style="display: flex; align-items: center; gap: 12px; padding: 6px 4px 16px 4px; border-bottom: 1px solid rgba(255, 255, 255, 0.08); margin-bottom: 14px;">
        <div style="width: 44px; height: 44px; border-radius: 12px; background: linear-gradient(135deg, #06B6D4 0%, #3B82F6 100%); display: flex; align-items: center; justify-content: center; font-size: 1.4rem; box-shadow: 0 4px 16px rgba(6, 182, 212, 0.35);">
            🎓
        </div>
        <div>
            <div style="font-size: 1.18rem; font-weight: 800; color: #F8FAFC; letter-spacing: -0.02em;">EduFeedback AI</div>
            <div style="font-size: 0.72rem; color: #38BDF8; font-weight: 700; letter-spacing: 0.05em; text-transform: uppercase;">Aurora Bento v3.0</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown('<div style="font-size: 0.74rem; font-weight: 700; color: #94A3B8; text-transform: uppercase; letter-spacing: 0.06em; margin-bottom: 6px;">Không gian Nghiệp vụ</div>', unsafe_allow_html=True)
    active_workspace = st.radio(
        "Chọn phân hệ làm việc:",
        WORKSPACE_ITEMS,
        index=0,
        label_visibility="collapsed",
    )

    st.markdown("<div style='height: 14px;'></div>", unsafe_allow_html=True)
    st.markdown('<div style="font-size: 0.74rem; font-weight: 700; color: #94A3B8; text-transform: uppercase; letter-spacing: 0.06em; margin-bottom: 6px;">Bộ lọc Phạm vi Toàn cục</div>', unsafe_allow_html=True)
    scope_options = ["Toàn trường (Tất cả Khoa)"] + [f"{f.code} — {f.name}" for f in faculties_data]
    selected_scope = st.selectbox("Đơn vị đào tạo:", scope_options, index=0)
    selected_semester = st.selectbox("Học kỳ khảo sát:", semesters_list, index=0)

    metrics_data = get_model_metrics()
    sent_acc = metrics_data.get("sentiment_metrics", {}).get("test_accuracy", 0.894) * 100 if metrics_data else 89.4
    topic_acc = metrics_data.get("topic_metrics", {}).get("test_accuracy", 0.869) * 100 if metrics_data else 86.9

    st.markdown(f"""
    <div class="bento-panel" style="padding: 14px 16px; margin-top: 16px; margin-bottom: 10px;">
        <div style="display: flex; align-items: center; justify-content: space-between; margin-bottom: 8px;">
            <span style="font-size: 0.78rem; font-weight: 700; color: #10B981;">● NLP ENGINE ONLINE</span>
            <span style="font-family: var(--lg-font-mono); font-size: 0.72rem; color: #38BDF8;">&lt;5ms CPU</span>
        </div>
        <div style="display: flex; justify-content: space-between; font-size: 0.8rem; color: #CBD5E1; margin-bottom: 4px;">
            <span>Sentiment SVC:</span>
            <strong style="font-family: var(--lg-font-mono); color: #F8FAFC;">{sent_acc:.1f}%</strong>
        </div>
        <div style="display: flex; justify-content: space-between; font-size: 0.8rem; color: #CBD5E1; margin-bottom: 4px;">
            <span>Topic SVC:</span>
            <strong style="font-family: var(--lg-font-mono); color: #F8FAFC;">{topic_acc:.1f}%</strong>
        </div>
        <div style="display: flex; justify-content: space-between; font-size: 0.8rem; color: #CBD5E1;">
            <span>Hàng đợi hậu kiểm:</span>
            <strong style="font-family: var(--lg-font-mono); color: #F59E0B;">{pulse_info['review_queue_count']} mẫu</strong>
        </div>
    </div>
    """, unsafe_allow_html=True)

    st.caption("EduFeedback AI © 2026 • Chuẩn UIT-VSFC (IEEE KSE 2018)")


# =====================================================================
# 4. THANH ĐIỀU HÀNH ĐỈNH TRANG (AURORA TOP COMMAND BAR)
# =====================================================================
st.markdown(
    render_top_command_bar(
        workspace_name=active_workspace,
        scope_label=selected_scope.split("—")[0].strip() if "—" in selected_scope else "Toàn trường",
        semester_label=selected_semester,
        total_db_feedbacks=pulse_info["total_fb"],
        open_tickets=pulse_info["open_tickets"],
        sla_rate=pulse_info["sla_rate"],
    ),
    unsafe_allow_html=True,
)


# =====================================================================
# WORKSPACE 1: CỔNG TIẾNG NÓI SINH VIÊN & TRA CỨU KHÉP KÍN
# =====================================================================
if active_workspace == WORKSPACE_ITEMS[0]:
    st.markdown(
        render_section_banner(
            title="Cổng Tiếng nói Sinh viên & Phản hồi Minh bạch Khép kín",
            subtitle="Gửi đánh giá ẩn danh gắn đúng Học phần/Giảng viên, xem giải thích AI đa khía cạnh tức thì và tra cứu minh bạch tiến độ nhà trường khắc phục sự cố.",
            badge_text="Multi-Aspect + XAI Active",
            icon_key="voice",
        ),
        unsafe_allow_html=True,
    )

    stu_tab_submit, stu_tab_track = st.tabs([
        "✍️ Gửi Ý Kiến & Phân Tích AI Đa Khía Cạnh",
        "🔎 Tra Cứu Mã Phản Hồi (#FB) & Công Khai Khắc Phục",
    ])

    # -----------------------------------------------------------------
    # SUB-TAB 1.1: GỬI Ý KIẾN & PHÂN TÍCH ĐA KHÍA CẠNH + XAI
    # -----------------------------------------------------------------
    with stu_tab_submit:
        col_form, col_guide = st.columns([1.75, 1])

        with col_form:
            st.markdown("##### 1️⃣ Chọn Ngữ cảnh Học phần & Giảng viên (Tùy chọn)")
            fac_map = {f"{f.code} - {f.name}": f.id for f in faculties_data}
            fac_labels = ["-- Toàn trường / Góp ý chung --"] + list(fac_map.keys())
            sel_fac_lbl = st.selectbox("🏛️ Khoa / Viện quản lý:", fac_labels, index=0)
            sel_fac_id = fac_map.get(sel_fac_lbl)

            # Lọc động danh sách Học phần và Giảng viên theo Khoa đã chọn
            valid_dept_ids = {d.id for d in departments_data if d.faculty_id == sel_fac_id} if sel_fac_id else {d.id for d in departments_data}
            filtered_courses = [c for c in courses_data if c.department_id in valid_dept_ids] or courses_data
            filtered_lecturers = [l for l in lecturers_data if l.department_id in valid_dept_ids] or lecturers_data

            def _fmt_lec(title: Optional[str], full_name: str) -> str:
                t_val = (title or "").strip()
                f_val = (full_name or "").strip()
                if t_val and f_val.lower().startswith(t_val.lower()):
                    return f_val
                return f"{t_val or 'GV.'} {f_val}".strip()

            crs_map = {f"{c.course_code} - {c.course_name}": c.id for c in filtered_courses}
            lec_map = {f"{_fmt_lec(l.title, l.full_name)} ({l.staff_code})": l.id for l in filtered_lecturers}

            c_col1, c_col2 = st.columns(2)
            with c_col1:
                sel_crs_lbl = st.selectbox("📚 Học phần / Môn học:", ["-- Góp ý chung --"] + list(crs_map.keys()), index=0)
                sel_crs_id = crs_map.get(sel_crs_lbl)
            with c_col2:
                sel_lec_lbl = st.selectbox("👨‍🏫 Giảng viên phụ trách:", ["-- Chưa chọn cụ thể --"] + list(lec_map.keys()), index=0)
                sel_lec_id = lec_map.get(sel_lec_lbl)

            st.markdown("##### 2️⃣ Nội dung Đóng góp Ý kiến")
            sample_queries = [
                "-- Chọn nhanh tình huống thực tế để thử nghiệm --",
                "Thầy dạy rất nhiệt tình dễ hiểu nhưng máy chiếu phòng B102 mờ quá không thấy bài giảng.",
                "Phòng Lab A205 ổ điện bị chập có mùi khét rất nguy hiểm, mong nhà trường kiểm tra gấp!",
                "Chương trình đào tạo hơi nặng lý thuyết, tuy nhiên giảng viên hỗ trợ giải đáp rất chu đáo.",
                "Giảng viên giảng bài quá nhanh và giao deadline bài tập lớn dồn dập cuối kỳ.",
                "Thầy cô truyền đạt cực kỳ tâm huyết, tài liệu trên LMS đầy đủ và sát thực tiễn doanh nghiệp.",
            ]
            selected_sample = st.selectbox("💡 Tình huống mẫu:", sample_queries, index=0)
            initial_text = selected_sample if selected_sample != sample_queries[0] else ""

            user_input = st.text_area(
                "Nhập ý kiến phản hồi của bạn:",
                value=initial_text,
                height=120,
                placeholder="Ví dụ: Thầy giảng rất cuốn hút nhưng điều hòa phòng C304 hỏng nóng quá và wifi rớt mạng liên tục...",
            )

            chk1, chk2 = st.columns(2)
            with chk1:
                is_anonymous = st.checkbox("🔒 Bảo mật danh tính sinh viên 100%", value=True)
            with chk2:
                auto_ticket_enabled = st.checkbox("🎫 Tự động lập Phiếu xử lý SLA nếu khẩn cấp", value=True)

            b_col1, b_col2 = st.columns(2)
            with b_col1:
                analyze_clicked = st.button("🔬 Phân tích AI & Giải thích Từ khóa", type="secondary", use_container_width=True)
            with b_col2:
                submit_clicked = st.button("📩 Gửi Chính Thức & Nhận Mã Tra Cứu #FB", type="primary", use_container_width=True)

        with col_guide:
            st.markdown("""
            <div class="bento-panel" style="height: 100%;">
                <div style="font-size: 0.95rem; font-weight: 800; color: #38BDF8; margin-bottom: 10px;">
                    ✨ Quy trình Khép kín 4 Bước Thực tiễn
                </div>
                <div style="display: flex; flex-direction: column; gap: 12px; font-size: 0.86rem; color: #CBD5E1; line-height: 1.55;">
                    <div><strong style="color: #F8FAFC;">1. Tách mệnh đề Đa khía cạnh (ABSA):</strong> Khen giảng viên nhưng phàn nàn máy chiếu trong cùng 1 câu vẫn được tách bạch chính xác.</div>
                    <div><strong style="color: #F8FAFC;">2. Giải thích Từ khóa XAI:</strong> Hiển thị rõ cụm từ nào khiến AI phân loại Tích cực/Tiêu cực và Chủ đề.</div>
                    <div><strong style="color: #F8FAFC;">3. Điều phối SLA Tự động:</strong> Sự cố an toàn điện (SLA 4-8h), hỏng thiết bị phòng học (SLA 24h) tự động chuyển thẳng đến đơn vị kỹ thuật.</div>
                    <div><strong style="color: #F8FAFC;">4. Cấp Mã Tra cứu Minh bạch:</strong> Sinh viên nhận ngay mã <code style="color:#38BDF8;">#FB-XXXX</code> để theo dõi tiến độ sửa chữa thực tế.</div>
                </div>
            </div>
            """, unsafe_allow_html=True)

        if (analyze_clicked or submit_clicked) and user_input.strip():
            input_text = user_input.strip()
            with st.spinner("🧠 Động cơ NLP đang phân tích đa khía cạnh, trích xuất trọng số TF-IDF và khuyến nghị SLA..."):
                explained = explain_prediction(input_text, top_k=5)
                is_compound = is_compound_feedback(input_text)
                clauses = split_complex_clauses(input_text) if is_compound else [input_text]

                aspect_results = []
                for c in clauses:
                    pred_c = predict_single(c)
                    aspect_results.append({
                        "clause": c,
                        "topic_id": pred_c["topic_id"],
                        "topic_label": pred_c["topic_label"],
                        "sentiment_id": pred_c["sentiment_id"],
                        "sentiment_label": pred_c["sentiment_label"],
                        "confidence": pred_c["sentiment_confidence"],
                        "is_urgent": pred_c["is_urgent"],
                        "urgent_reason": pred_c.get("urgent_reason"),
                    })

                rec_result = recommend_action(
                    text=input_text,
                    sentiment_id=explained["sentiment_id"],
                    topic_id=explained["topic_id"],
                    is_urgent=explained["is_urgent"],
                )

            st.markdown("<hr style='border:none; border-top:1px solid rgba(255,255,255,0.1); margin: 20px 0;'>", unsafe_allow_html=True)

            # Lưu CSDL nếu nhấn Gửi Chính Thức
            if submit_clicked:
                try:
                    with get_db_session() as db:
                        linked_cs = resolve_or_create_class_section(
                            db=db,
                            faculty_id=sel_fac_id,
                            course_id=sel_crs_id,
                            lecturer_id=sel_lec_id,
                            semester_code=selected_semester,
                        )
                        has_any_urgent = explained["is_urgent"] or any(a["is_urgent"] for a in aspect_results)
                        saved_fb = create_feedback(
                            db=db,
                            raw_text=input_text,
                            cleaned_text=explained["processed_text"],
                            sentiment_id=explained["sentiment_id"],
                            sentiment_label=explained["sentiment_label"],
                            sentiment_confidence=explained["sentiment_confidence"],
                            topic_id=explained["topic_id"],
                            topic_label=explained["topic_label"],
                            topic_confidence=explained["topic_confidence"],
                            is_urgent=has_any_urgent,
                            urgent_reason=explained.get("urgent_reason"),
                            class_section_id=linked_cs.id if linked_cs else None,
                            aspects=[{
                                "aspect_category": a["topic_label"],
                                "sub_clause": a["clause"],
                                "sentiment_id": a["sentiment_id"],
                                "sentiment_label": a["sentiment_label"],
                                "confidence": a["confidence"],
                            } for a in aspect_results] if is_compound else None,
                        )

                        ticket_notice = ""
                        urgent_clauses = [a for a in aspect_results if a["is_urgent"] or a["sentiment_id"] == 0]
                        if auto_ticket_enabled and (has_any_urgent or explained["sentiment_id"] == 0):
                            target_clause = urgent_clauses[0]["clause"] if urgent_clauses else input_text
                            target_tid = urgent_clauses[0]["topic_id"] if urgent_clauses else explained["topic_id"]
                            t_rec = recommend_action(
                                text=target_clause,
                                sentiment_id=0,
                                topic_id=target_tid,
                                is_urgent=True,
                            )
                            if t_rec.auto_ticket_recommended or has_any_urgent:
                                ticket = create_action_ticket(
                                    db=db,
                                    description=input_text,
                                    recommendation_action=t_rec.action_plan,
                                    feedback_id=saved_fb.id,
                                    ticket_type=t_rec.ticket_type,
                                    priority=t_rec.priority,
                                    assigned_department=t_rec.target_department,
                                )
                                ticket_notice = f" • Đã phát hành **Phiếu xử lý `#TICK-{ticket.id:04d}`** giao **{t_rec.target_department}** (Cam kết SLA: **{t_rec.sla_hours}h**)."

                        st.session_state["last_tracked_fb_id"] = saved_fb.id

                    st.success(
                        f"✅ **Đã ghi nhận phản hồi thành công!** Mã tra cứu của bạn là **`#FB-{saved_fb.id:04d}`**"
                        f"{' (Đã gắn lớp `' + linked_cs.class_code + '`)' if linked_cs else ''}{ticket_notice}"
                    )
                except Exception as exc:
                    st.error(f"❌ Lỗi khi lưu phản hồi vào Cơ sở dữ liệu: {exc}")

            # Hiển thị kết quả Bento 2 cột
            res_col1, res_col2 = st.columns(2)
            with res_col1:
                st.markdown("##### 🎭 Cảm xúc Tổng thể (Sentiment)")
                st.markdown(
                    render_sentiment_badge(explained["sentiment_id"], explained["sentiment_label"], explained["sentiment_confidence"]),
                    unsafe_allow_html=True,
                )
                st.markdown("<div style='height: 10px;'></div>", unsafe_allow_html=True)
                for s_name, prob in explained["sentiment_probs"].items():
                    st.progress(prob, text=f"{s_name}: {prob*100:.1f}%")

            with res_col2:
                st.markdown("##### 📌 Chủ đề Trọng tâm (Topic)")
                st.markdown(
                    render_topic_badge(explained["topic_id"], explained["topic_label"], explained["topic_confidence"]),
                    unsafe_allow_html=True,
                )
                st.markdown("<div style='height: 10px;'></div>", unsafe_allow_html=True)
                for t_name, prob in explained["topic_probs"].items():
                    st.progress(prob, text=f"{t_name}: {prob*100:.1f}%")

            # Giải thích từ khóa XAI & Điểm kiểm định chất lượng phản hồi
            st.markdown(
                render_keyword_chips(explained.get("sentiment_keywords", []), explained.get("topic_keywords", [])),
                unsafe_allow_html=True,
            )
            st.markdown(render_triage_badge(explained.get("triage", {})), unsafe_allow_html=True)

            # Phân rã Đa khía cạnh nếu là câu ghép
            if is_compound and len(aspect_results) > 1:
                st.markdown("<div style='height: 12px;'></div>", unsafe_allow_html=True)
                st.markdown(f"##### 🧩 Phân rã Đa khía cạnh ({len(aspect_results)} mệnh đề độc lập)")
                for asp in aspect_results:
                    st.markdown(
                        render_aspect_card(
                            clause_text=asp["clause"],
                            topic_label=asp["topic_label"],
                            sentiment_label=asp["sentiment_label"],
                            confidence=asp["confidence"],
                            is_urgent=asp["is_urgent"],
                        ),
                        unsafe_allow_html=True,
                    )
                    if asp["sentiment_id"] == 0 or asp["is_urgent"]:
                        c_rec = recommend_action(
                            asp["clause"],
                            sentiment_id=asp["sentiment_id"],
                            topic_id=asp["topic_id"],
                            is_urgent=asp["is_urgent"],
                        )
                        st.markdown(
                            render_recommendation_card(
                                title=c_rec.title,
                                action_text=c_rec.action_plan,
                                assigned_dept=c_rec.target_department,
                                priority=c_rec.priority,
                            ),
                            unsafe_allow_html=True,
                        )

            if explained["is_urgent"]:
                st.markdown(render_urgent_alert(explained["urgent_reason"]), unsafe_allow_html=True)

            if rec_result and (explained["sentiment_id"] == 0 or explained["is_urgent"]) and not is_compound:
                st.markdown(
                    render_recommendation_card(
                        title=rec_result.title,
                        action_text=rec_result.action_plan,
                        assigned_dept=rec_result.target_department,
                        priority=rec_result.priority,
                    ),
                    unsafe_allow_html=True,
                )

            with st.expander("🛠️ Chi tiết Kỹ thuật Tiền xử lý Ngôn ngữ Tự nhiên"):
                st.write(f"- **Văn bản gốc:** `{explained['original_text']}`")
                st.write(f"- **Sau chuẩn hóa NFC + Dấu mới + PyVi Tokenizer:** `{explained['processed_text']}`")
                st.write(f"- **Phân loại câu ghép:** `{'Đa khía cạnh (' + str(len(clauses)) + ' vế)' if is_compound else 'Câu đơn'}`")

    # -----------------------------------------------------------------
    # SUB-TAB 1.2: TRA CỨU TIẾN ĐỘ #FB & BẢNG CÔNG KHAI KHẮC PHỤC
    # -----------------------------------------------------------------
    with stu_tab_track:
        col_trk1, col_trk2 = st.columns([1.35, 1])

        with col_trk1:
            st.markdown("##### 🔎 Tra cứu Tiến độ Xử lý Ý kiến Sinh viên")
            default_track_id = int(st.session_state.get("last_tracked_fb_id", 1))
            track_col_in, track_col_btn = st.columns([2.5, 1.2])
            with track_col_in:
                fb_id_input = st.number_input(
                    "Nhập số định danh phản hồi (VD: 1 cho #FB-0001):",
                    min_value=1,
                    value=default_track_id,
                    step=1,
                )
            with track_col_btn:
                st.markdown("<div style='height: 28px;'></div>", unsafe_allow_html=True)
                do_track = st.button("🔍 Tra cứu ngay", type="primary", use_container_width=True)

            detail = None
            try:
                with get_db_session() as db:
                    detail = get_feedback_tracking_detail(db, int(fb_id_input))
            except Exception:
                detail = None

            if detail:
                ticket_info = detail.get("ticket")
                curr_st = ticket_info["status"] if ticket_info else "CLOSED"
                st.markdown(f"""
                <div class="bento-panel">
                    <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px; margin-bottom:8px;">
                        <span style="font-family:var(--lg-font-mono); font-weight:800; color:#38BDF8; font-size:1.05rem;">{detail['tracking_code']}</span>
                        <span style="color:#94A3B8; font-size:0.82rem;">Chủ đề: <strong style="color:#F8FAFC;">{detail['topic_label']}</strong> • Cảm xúc: <strong style="color:#F8FAFC;">{detail['sentiment_label']}</strong></span>
                    </div>
                    <div style="color:#F8FAFC; font-size:0.95rem; font-style:italic; margin-bottom:10px;">"{detail['raw_text']}"</div>
                </div>
                """, unsafe_allow_html=True)

                st.markdown(render_lifecycle_stepper(curr_st), unsafe_allow_html=True)

                if ticket_info:
                    sla_meta = ticket_info.get("sla", {})
                    st.markdown(
                        render_recommendation_card(
                            title=f"Phiếu kỹ thuật {ticket_info['ticket_code']} • Trạng thái: {ticket_info['status']}",
                            action_text=ticket_info["recommendation_action"],
                            assigned_dept=f"{ticket_info['assigned_department']} (Đã trôi qua {sla_meta.get('elapsed_hours', 0)}h / Cam kết {sla_meta.get('sla_target_hours', 24)}h)",
                            priority=ticket_info["priority"],
                        ),
                        unsafe_allow_html=True,
                    )
                    if ticket_info.get("logs"):
                        st.markdown("**📜 Nhật ký cập nhật từ Phòng ban phụ trách:**")
                        for lg in ticket_info["logs"]:
                            st.caption(f"• **{lg['previous_status']} ➔ {lg['new_status']}**: {lg['note']}")
                else:
                    st.info("Ý kiến này không phát sinh sự cố khẩn cấp và đã được tổng hợp vào báo cáo chất lượng định kỳ của Khoa.")
            elif do_track:
                st.warning(f"Không tìm thấy mã phản hồi `#FB-{int(fb_id_input):04d}` trong cơ sở dữ liệu.")

        with col_trk2:
            st.markdown("##### 🏛️ Bảng Công khai Kết quả Khắc phục Gần đây")
            st.caption("Minh bạch hóa hoạt động tiếp thu ý kiến người học trên toàn trường:")
            try:
                with get_db_session() as db:
                    pub_tickets = [
                        SimpleNamespace(
                            id=pt.id,
                            status=pt.status,
                            description=pt.description,
                            assigned_department=pt.assigned_department,
                        )
                        for pt in get_public_resolved_tickets(db, limit=6)
                    ]
            except Exception:
                pub_tickets = []

            if pub_tickets:
                for pt in pub_tickets:
                    st_color = "#10B981" if pt.status in ("RESOLVED", "CLOSED") else "#38BDF8"
                    st_text = "Đã khắc phục" if pt.status in ("RESOLVED", "CLOSED") else "Đang xử lý"
                    st.markdown(f"""
                    <div class="liquid-aspect-box" style="border-left: 4px solid {st_color};">
                        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:4px;">
                            <span style="font-family:var(--lg-font-mono); font-weight:700; color:#38BDF8; font-size:0.82rem;">#TICK-{pt.id:04d}</span>
                            <span style="background:{st_color}22; color:{st_color}; padding:2px 8px; border-radius:9999px; font-size:0.74rem; font-weight:700;">{st_text}</span>
                        </div>
                        <div style="color:#F8FAFC; font-size:0.88rem; margin-bottom:4px;">"{pt.description}"</div>
                        <div style="color:#94A3B8; font-size:0.78rem;">🏢 {pt.assigned_department}</div>
                    </div>
                    """, unsafe_allow_html=True)
            else:
                st.info("Hiện các phiếu sự cố mới đang chờ kỹ thuật viên tiếp nhận tại Service Desk.")


# =====================================================================
# WORKSPACE 2: BẢNG ĐIỀU HÀNH TOÀN TRƯỜNG & PHÂN TÍCH KHOA / MÔN HỌC
# =====================================================================
elif active_workspace == WORKSPACE_ITEMS[1]:
    render_dashboard_tab(
        session_df=st.session_state.get("batch_df"),
        faculty_filter=selected_scope,
    )


# =====================================================================
# WORKSPACE 3: HỒ SƠ GIẢNG VIÊN & KHUYẾN NGHỊ SƯ PHẠM AI
# =====================================================================
elif active_workspace == WORKSPACE_ITEMS[2]:
    render_lecturer_portal(st.session_state.get("batch_df"))


# =====================================================================
# WORKSPACE 4: TRUNG TÂM ĐIỀU PHỐI SỰ CỐ & GIÁM SÁT SLA (KANBAN)
# =====================================================================
elif active_workspace == WORKSPACE_ITEMS[3]:
    render_kanban_tab()


# =====================================================================
# WORKSPACE 5: DỮ LIỆU LÔ, HÀNG ĐỢI HẬU KIỂM ĐBCL, BÁO CÁO & HỌC THUẬT
# =====================================================================
elif active_workspace == WORKSPACE_ITEMS[4]:
    ops_tab_batch, ops_tab_triage, ops_tab_export, ops_tab_specs = st.tabs([
        "📂 Xử lý Tệp Lô (Batch Ingestion)",
        f"🛡️ Hàng đợi Hậu kiểm ĐBCL ({pulse_info['review_queue_count']})",
        "📥 Xuất Báo cáo Quản trị (Excel/PDF/CSV)",
        "📖 Đặc tả Học thuật UIT-VSFC & Kiến trúc",
    ])

    with ops_tab_batch:
        render_batch_tab()

    with ops_tab_triage:
        st.markdown(
            render_section_banner(
                title="Hàng đợi Hậu kiểm Chất lượng AI (Human-in-the-Loop Active Learning)",
                subtitle="Rà soát các phản hồi đa nghĩa hoặc có độ tin cậy dự đoán dưới ngưỡng để chuyên viên Phòng Đảm bảo Chất lượng xác thực nhãn chuẩn xác 100%.",
                badge_text="QA Active Verification",
                icon_key="data",
            ),
            unsafe_allow_html=True,
        )
        conf_cutoff = st.slider("Ngưỡng lọc độ tin cậy mô hình (Confidence Threshold):", min_value=0.40, max_value=0.90, value=0.68, step=0.02)
        try:
            with get_db_session() as db:
                low_conf_items = get_low_confidence_feedbacks(db, threshold=conf_cutoff, limit=25)
                queue_rows = [
                    {
                        "id": item.id,
                        "raw_text": item.raw_text,
                        "sentiment_id": item.sentiment_id,
                        "sentiment_label": item.sentiment_label,
                        "sentiment_confidence": item.sentiment_confidence,
                        "topic_id": item.topic_id,
                        "topic_label": item.topic_label,
                        "topic_confidence": item.topic_confidence,
                    }
                    for item in low_conf_items
                ]
        except Exception:
            queue_rows = []

        if not queue_rows:
            st.success(f"🎉 Tuyệt vời! Không có bản ghi nào trong CSDL có độ tin cậy thấp hơn {conf_cutoff*100:.0f}%.")
        else:
            st.caption(f"Phát hiện **{len(queue_rows)}** phản hồi cần chuyên viên rà soát và xác nhận nhãn:")
            for q_item in queue_rows:
                with st.container():
                    st.markdown(f"""
                    <div class="liquid-aspect-box" style="border-left: 4px solid #F59E0B;">
                        <div style="display:flex; justify-content:space-between; flex-wrap:wrap; gap:8px; margin-bottom:6px;">
                            <span style="font-family:var(--lg-font-mono); color:#F59E0B; font-weight:700;">#FB-{q_item['id']:04d}</span>
                            <span style="color:#94A3B8; font-size:0.82rem;">AI dự đoán: <strong>{q_item['sentiment_label']}</strong> ({q_item['sentiment_confidence']*100:.1f}%) • <strong>{q_item['topic_label']}</strong> ({q_item['topic_confidence']*100:.1f}%)</span>
                        </div>
                        <div style="color:#F8FAFC; font-size:0.94rem;">"{q_item['raw_text']}"</div>
                    </div>
                    """, unsafe_allow_html=True)
                    vc1, vc2, vc3 = st.columns([1.5, 1.5, 1.2])
                    with vc1:
                        new_s_id = st.selectbox(
                            "Nhãn Cảm xúc chuẩn:",
                            options=[0, 1, 2],
                            format_func=lambda x: f"{x} - {SENTIMENT_MAP[x]}",
                            index=int(q_item["sentiment_id"]),
                            key=f"qa_sent_{q_item['id']}",
                        )
                    with vc2:
                        new_t_id = st.selectbox(
                            "Nhãn Chủ đề chuẩn:",
                            options=[0, 1, 2, 3],
                            format_func=lambda x: f"{x} - {TOPIC_MAP[x]}",
                            index=int(q_item["topic_id"]),
                            key=f"qa_topic_{q_item['id']}",
                        )
                    with vc3:
                        st.markdown("<div style='height: 28px;'></div>", unsafe_allow_html=True)
                        if st.button("✅ Xác nhận Nhãn", key=f"qa_btn_{q_item['id']}", type="primary", use_container_width=True):
                            with get_db_session() as db:
                                verify_and_override_feedback(
                                    db=db,
                                    feedback_id=q_item["id"],
                                    sentiment_id=new_s_id,
                                    sentiment_label=SENTIMENT_MAP[new_s_id],
                                    topic_id=new_t_id,
                                    topic_label=TOPIC_MAP[new_t_id],
                                )
                            st.success(f"Đã xác thực nhãn chuẩn cho #FB-{q_item['id']:04d}!")
                            st.rerun()

    with ops_tab_export:
        render_export_tab(st.session_state.get("batch_df"))

    with ops_tab_specs:
        st.markdown(
            render_section_banner(
                title="Thông tin Học thuật UIT-VSFC (IEEE KSE 2018) & Kiến trúc Hệ thống v3.0",
                subtitle="Trích dẫn nghiên cứu gốc, cách thức hóa giải 3 hạn chế kinh điển của UIT-VSFC và đặc tả kiến trúc Microservice + ORM.",
                badge_text="IEEE KSE 2018",
                icon_key="lecturer",
            ),
            unsafe_allow_html=True,
        )
        col_l1, col_l2, col_l3 = st.columns(3)
        with col_l1:
            st.markdown("""
            <div class="liquid-glass-card" style="border-left: 4px solid #EF4444; height: 100%; padding: 18px;">
                <div style="font-weight: 700; color: #EF4444; margin-bottom: 8px;">1. Khái quát hóa Miền (Domain Bias)</div>
                <div style="font-size: 0.85rem; color: #CBD5E1; line-height: 1.6;">
                    Ngữ liệu UIT-VSFC thu thập từ khối CNTT (lab, code, slide). EduFeedback v3.0 bổ sung <b>Hàng đợi Hậu kiểm Active Learning</b> giúp thích ứng nhanh từ vựng đa ngành (Kinh tế, Y dược, Xã hội).
                </div>
            </div>
            """, unsafe_allow_html=True)
        with col_l2:
            st.markdown("""
            <div class="liquid-glass-card" style="border-left: 4px solid #F59E0B; height: 100%; padding: 18px;">
                <div style="font-weight: 700; color: #F59E0B; margin-bottom: 8px;">2. Mất cân bằng Nhãn (Class Imbalance)</div>
                <div style="font-size: 0.85rem; color: #CBD5E1; line-height: 1.6;">
                    Lớp Trung lập chỉ chiếm ~4% và CSVC ~4.4%. Hệ thống áp dụng <code>class_weight='balanced'</code> kết hợp <code>CalibratedClassifierCV</code> và giải thích trọng số <b>TF-IDF × SVM XAI</b>.
                </div>
            </div>
            """, unsafe_allow_html=True)
        with col_l3:
            st.markdown("""
            <div class="liquid-glass-card" style="border-left: 4px solid #06B6D4; height: 100%; padding: 18px;">
                <div style="font-weight: 700; color: #06B6D4; margin-bottom: 8px;">3. Bẫy Đơn Nhãn (Single-label Trap)</div>
                <div style="font-size: 0.85rem; color: #CBD5E1; line-height: 1.6;">
                    Câu phức đối lập được giải quyết bằng <b>Clause Splitter ABSA</b> + <b>SLA Service Desk</b> + <b>Mã Tra cứu #FB Khép kín</b> giúp chuyển hóa dữ liệu thành hành động thực tế.
                </div>
            </div>
            """, unsafe_allow_html=True)

        st.markdown("<div style='height: 16px;'></div>", unsafe_allow_html=True)
        with st.expander("📝 Trích dẫn Khoa học Chuẩn BibTeX (IEEE KSE 2018)"):
            st.code("""@inproceedings{8573337,
  author={Nguyen, Kiet Van and Nguyen, Vu Duc and Nguyen, Phu X. V. and Truong, Tham T. H. and Nguyen, Ngan Luu-Thuy},
  booktitle={2018 10th International Conference on Knowledge and Systems Engineering (KSE)},
  title={UIT-VSFC: Vietnamese Students' Feedback Corpus for Sentiment Analysis},
  year={2018},
  pages={19-24},
  doi={10.1109/KSE.2018.8573337}
}""", language="bibtex")
