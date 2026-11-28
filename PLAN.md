# Master Execution Plan: EduFeedback AI (PLAN.md)

Lộ trình nâng cấp toàn diện hệ thống EduFeedback-NLP thành **Nền tảng Quản trị Trải nghiệm Giáo dục Thông minh (Smart Education Experience & Feedback Management System)** với giao diện **Liquid Glass** cao cấp. Tuân thủ nghiêm ngặt **Rule 4 (UI/UX Preservation & Liquid Glass)**, **Rule 8 (Context Continuity)** và **Rule 9 (Atomic & Cohesive Planning)**.

### Bộ Tài liệu Đặc tả Kỹ thuật Tham chiếu (Spec Reference):
- **Đặc tả Kiến trúc Hệ thống & API/DB:** [ARCHITECTURE_SPEC.md](file:///D:/EduFeedback-NLP/ARCHITECTURE_SPEC.md)
- **Đặc tả Giao diện & Design Tokens Liquid Glass:** [FRONTEND_UIUX_SPEC.md](file:///D:/EduFeedback-NLP/FRONTEND_UIUX_SPEC.md)
- **Kế hoạch & Ma trận Kiểm thử Chất lượng:** [TEST_PLAN_AND_MATRIX.md](file:///D:/EduFeedback-NLP/TEST_PLAN_AND_MATRIX.md)
- **Sổ Cần Sếp Duyệt (Vượt quyền / Ranh giới đỏ):** [CAN-ANH.md](file:///D:/EduFeedback-NLP/CAN-ANH.md)
- **Sổ Bài học & Cái chặn tự động:** [BAI-HOC.md](file:///D:/EduFeedback-NLP/BAI-HOC.md)
- **Nhật ký Chuyển giao Kỹ thuật:** [DEV_LOG.md](file:///D:/EduFeedback-NLP/DEV_LOG.md)

---

## I. DANH MỤC MÀN HÌNH NGHIỆP VỤ & SƠ ĐỒ ĐIỀU HƯỚNG (DOMAIN SCREEN INVENTORY & ROUTE MAP)

Hệ thống được tổ chức thành 6 phân hệ màn hình nghiệp vụ chuẩn EdTech, áp dụng phong cách thiết kế **Liquid Glass** (Kính mờ đa tầng, viền phát sáng lỏng, bảng màu tương phản cao, chuyển động vi tương tác mượt mà):

1. **Màn hình Cửa ngõ & Đóng góp Ý kiến Sinh viên (Student Voice Portal - `/feedback`)**:
   - Giao diện kính mượt mà cho phép sinh viên gửi phản hồi ẩn danh hoặc định danh.
   - Chọn Đơn vị Đào tạo (Khoa), Môn học, Giảng viên hoặc Cơ sở vật chất.
   - Khả năng phân tích tức thì (Real-time NLP Preview) hiển thị cảm xúc, chủ đề và phân tách các khía cạnh (Multi-aspect) kèm chỉ số minh bạch.
2. **Bảng Điều hành Toàn trường & Đảm bảo Chất lượng (Executive & QA Analytics Dashboard - `/dashboard`)**:
   - Thẻ chỉ số lơ lửng (Floating Glass KPI Cards): Tổng phản hồi, Tỷ số Hài lòng (NPS Giáo dục), Tỷ lệ Tiêu cực, Chỉ số Bức xúc Khẩn cấp.
   - Bản đồ nhiệt tương tác Cảm xúc x Chủ đề, biểu đồ xu hướng theo kỳ học (Semester Trendlines).
   - Bảng xếp hạng mức độ tín nhiệm của các Khoa và Bộ môn.
3. **Cổng Phân tích Chi tiết Khoa & Môn học (Faculty & Course Drill-down - `/departments`)**:
   - Phân tích sâu theo từng Khoa/Bộ môn và Mã học phần.
   - So sánh định lượng giữa các học kỳ; phát hiện môn học có tải trọng kiến thức quá nặng hoặc giáo trình bất cập.
4. **Cổng Hồ sơ Giảng viên & Khuyến nghị Sư phạm (Lecturer Profile & Pedagogy Action - `/lecturers`)**:
   - Báo cáo cảm xúc ẩn danh theo từng giảng viên, bảo vệ quyền riêng tư sư phạm.
   - **Động cơ gợi ý hành động tự động (Pedagogy Action Recommendations)**: Đề xuất phương pháp giảng dạy, cách phân bổ bài tập lớn và điều tiết tương tác lớp học dựa trên các phàn nàn phổ biến.
5. **Trung tâm Xử lý Điểm nóng & Sự cố Cơ sở Vật chất (Emergency Hotspot & Ticketing Hub - `/incidents`)**:
   - Bảng Kanban quản lý quy trình xử lý sự cố CSVC (máy chiếu, điều hòa, wifi, phòng máy) và khiếu nại giảng dạy nghiêm trọng.
   - Vòng đời xử lý phiếu (Ticket Lifecycle): `Tiếp nhận` -> `Đang xác minh` -> `Đang sửa chữa/Điều phối` -> `Đã hoàn tất` -> `Phản hồi sinh viên`.
6. **Trung tâm Xử lý Dữ liệu Lô & Báo cáo Quản trị (Batch Processing & Ingestion Hub - `/batch`)**:
   - Tải lên tệp khảo sát cuối kỳ (.csv, .xlsx, .xls) với cơ chế background worker và progress bar thời gian thực.
   - Xuất báo cáo đa định dạng (Excel Multi-sheet, PDF Executive Summary, CSV UTF-8 BOM).

---

## II. QUYẾT ĐỊNH KIẾN TRÚC MỤC TIÊU (ARCHITECTURE & TECHNICAL DECISIONS)

1. **Kiến trúc Tách biệt (Decoupled Microservice & UI Architecture)**:
   - **Backend Core**: FastAPI (Python 3.10+) đảm nhiệm xử lý NLP, REST API, Background Tasks và Business Logic.
   - **Data Layer**: Bổ sung SQLite/SQLAlchemy ORM với cấu trúc quan hệ đầy đủ (Institutions, Faculties, Lecturers, Courses, Feedbacks, Tickets), chấm dứt kiến trúc in-memory tạm thời.
   - **NLP Engine**:
     - Duy trì pipeline siêu nhanh TF-IDF + Calibrated LinearSVC cho suy luận tức thì trên CPU (< 5ms).
     - Bổ sung bộ phân tích Đa khía cạnh dựa trên mệnh đề (Clause-based Multi-aspect Heuristic) để xử lý câu phức của sinh viên.
     - Tích hợp Engine Gợi ý Hành động Tự động (Rule-based + Pattern Matching Action Recommendation Engine).
   - **Frontend UI/UX**:
     - Nâng cấp giao diện Web Streamlit hiện hữu với bộ CSS Liquid Glass Design System cao cấp (`backdrop-filter: blur(18px)`, viền phát sáng gradient, dark slate/neon glow, touch target >= 44px, contrast >= 4.5:1).
     - Chuẩn bị sẵn cấu trúc API Client để sẵn sàng kết nối React/Next.js Liquid Glass Dashboard khi mở rộng.

---

## III. LỘ TRÌNH THỰC THI CHI TIẾT (ACTIONABLE CHECKLIST)

### Phase 0: Khảo sát Hiện trạng & Phân tích Nghiệp vụ (Business Analysis & Architecture Blueprint)
- [x] [Phase 0] [Analysis] Phân tích toàn diện 7 luồng nghiệp vụ khép kín, mô hình dữ liệu quan hệ (To-Be 10 thực thể) và giải pháp hóa giải 5 điểm nghẽn cốt lõi (Xem [BUSINESS_ANALYSIS.md](file:///D:/EduFeedback-NLP/BUSINESS_ANALYSIS.md)).
- [x] [Phase 0] [Spec] Xây dựng bộ tài liệu đặc tả kiến trúc ([ARCHITECTURE_SPEC.md](file:///D:/EduFeedback-NLP/ARCHITECTURE_SPEC.md)), giao diện Liquid Glass ([FRONTEND_UIUX_SPEC.md](file:///D:/EduFeedback-NLP/FRONTEND_UIUX_SPEC.md)), ma trận kiểm thử ([TEST_PLAN_AND_MATRIX.md](file:///D:/EduFeedback-NLP/TEST_PLAN_AND_MATRIX.md)) và hợp đồng dữ liệu chuẩn hóa (`src/schemas/models.py`, `src/schemas/types.ts`).

### Phase 1: Chuẩn bị & Tái cấu trúc nền tảng (Foundation, Database & Liquid Glass Design System)
- [x] [Phase 1] [Data Integration] Thiết kế mô hình cơ sở dữ liệu quan hệ EduFeedback DB (Faculties, Lecturers, Courses, Feedbacks, ActionTickets) bằng SQLAlchemy/SQLite.
- [x] [Phase 1] [Frontend UI/UX] Xây dựng bộ Design Tokens và Shared CSS Stylesheet phong cách Liquid Glass (Backdrop blur, Glass cards, Neon border accents, Glow shadows, High contrast tokens).
- [x] [Phase 1] [Backend] Khởi tạo mô-đun Database Repository và các hàm CRUD dữ liệu phục vụ quản trị phân cấp giáo dục trong `src/db/`.
- [x] [Phase 1] [Testing/QA] Viết bộ kiểm thử đơn vị cho Database Schema và Data Migration đảm bảo tính toàn vẹn dữ liệu.

### Phase 2: Nâng cấp Backend Microservice, AI Inference & Nghiệp vụ Mở rộng
- [x] [Phase 2] [Backend] Nâng cấp `src/preprocess.py` bổ sung mô-đun tách mệnh đề câu phức (Clause Splitter) hỗ trợ phân tích Đa khía cạnh (Multi-aspect NLP).
- [x] [Phase 2] [Backend] Xây dựng Động cơ Khuyến nghị Hành động Thông minh (`src/recommendation.py`) tự động đề xuất giải pháp cho Giảng viên và Quản trị CSVC.
- [x] [Phase 2] [Backend] Mở rộng các endpoints REST API trong `api.py` (Quản lý Khoa/Môn học/Giảng viên, Tra cứu Điểm nóng, Phân tích Đa khía cạnh, Tạo & Cập nhật Ticket).
- [x] [Phase 2] [Backend] Bổ sung cơ chế xử lý tệp hàng loạt phi đồng bộ (Background Batch Processing) với báo cáo tiến độ.
- [x] [Phase 2] [Testing/QA] Mở rộng bộ kiểm thử API `tests/test_api.py` bao phủ 100% các endpoints mới và logic nghiệp vụ mở rộng.

### Phase 3: Triển khai Giao diện Web Liquid Glass Hiện đại
- [x] [Phase 3] [Frontend UI/UX] Tái cấu trúc Giao diện chính `app.py` tích hợp bố cục Liquid Glass đa tầng và thanh điều hướng thương hiệu cao cấp.
- [x] [Phase 3] [Frontend UI/UX] Nâng cấp Màn hình Cửa ngõ Sinh viên (Tab Phân tích câu đơn & Đóng góp ý kiến) với thẻ kính nổi và bộ chọn Đơn vị Đào tạo/Giảng viên.
- [x] [Phase 3] [Frontend UI/UX] Xây dựng Phân hệ Bảng Điều hành Toàn trường (Executive Dashboard) với KPI Cards Liquid Glass và Plotly Glass Heatmap.
- [x] [Phase 3] [Frontend UI/UX] Triển khai Phân hệ Trung tâm Xử lý Sự cố & Ticket Quản trị CSVC (Kanban View kính mờ theo dõi tiến độ xử lý).
- [x] [Phase 3] [Frontend UI/UX] Nâng cấp Cổng Hồ sơ Giảng viên & Khuyến nghị Cải tiến Sư phạm hiển thị gợi ý hành động cụ thể.
- [x] [Phase 3] [Frontend UI/UX] Tối ưu hóa Phân hệ Xử lý Tệp Lô và Xuất Báo cáo Quản trị đa định dạng (Excel, CSV, PDF).

### Phase 4: Kiểm thử Tích hợp, Tối ưu Hiệu năng & Đóng gói Docker
- [x] [Phase 4] [Testing/QA] Thực thi toàn diện bộ kiểm thử hồi quy (Full Regression Test Suite) đảm bảo không phá vỡ bất kỳ tính năng UIT-VSFC cũ nào.
- [x] [Phase 4] [Testing/QA] Kiểm thử hiển thị trực quan (Visual Verification) và độ phản hồi Liquid Glass trên cả Desktop và Mobile viewport.
- [x] [Phase 4] [Backend] Tối ưu hóa Dockerfile đa tầng (Multi-stage Docker Build) theo chuẩn `docker-expert` đóng gói toàn bộ hệ sinh thái EduFeedback AI.
- [x] [Phase 4] [Data Integration] Cập nhật tài liệu kỹ thuật, sơ đồ kiến trúc và bàn giao hệ thống trong `README.md` và `DEV_LOG.md`.

### Phase 5: Cải tiến Nghiệp vụ Thực tiễn Đại học & Tái Thiết kế Toàn diện Bố cục Aurora Bento Liquid Glass v3.0
- [x] [Phase 5] [Backend] Bổ sung bộ giải thích từ khóa trọng số cao (`explain_prediction` TF-IDF feature attribution) và bộ kiểm định chất lượng phản hồi / cảnh báo độ tin cậy thấp (`triage_feedback_quality`) trong `src/predict.py`.
- [x] [Phase 5] [Data Integration] Nâng cấp `src/db/repository.py` hỗ trợ tự động liên kết ngữ cảnh Lớp học phần (`resolve_or_create_class_section`), thống kê thật theo Khoa/Môn học (`get_faculty_analytics_summary`), tra cứu mã phản hồi khép kín (`get_feedback_tracking_detail`) và giám sát quá hạn SLA (`get_sla_monitoring_summary`).
- [x] [Phase 5] [Backend] Khắc phục lỗi truyền ngược tham số `recommend_action` và lỗi thiếu import; mở rộng FastAPI endpoints trong `api.py` (`/predict/explain`, `/api/feedbacks/track/{feedback_id}`, `/api/tickets/sla-summary`, `/api/analytics/faculty-summary`, `/api/feedbacks/review-queue`).
- [x] [Phase 5] [Frontend UI/UX] Thiết kế lại toàn bộ hệ thống giao diện theo kiến trúc **Aurora Bento Command Shell (Liquid Glass v3.0)** trong `src/ui/liquid_glass.css` và `src/ui/components.py` (Navigation Rail phân vai trò, Global Live Pulse Bar, Bento Grid, SVG Semantic Icons, Tabular Numerals, SLA Countdown Badges).
- [x] [Phase 5] [Frontend UI/UX] Tái cấu trúc toàn diện bố cục `app.py` và 5 không gian làm việc chuyên sâu (`Cổng Tiếng nói & Tra cứu Minh bạch Sinh viên`, `Bảng Điều hành & Phân tích Khoa/Môn học`, `Hồ sơ Giảng viên & Sư phạm AI`, `Trung tâm Điều phối Sự cố & SLA`, `Trung tâm Dữ liệu Lô, Triage & Xuất Báo cáo`).
- [x] [Phase 5] [Testing/QA] Mở rộng kiểm thử đơn vị/API cho các tính năng thực tiễn v3.0, chạy toàn bộ Regression Suite, kiểm thử chạy thật (Live API + Streamlit UI) và ghi nhận `DEV_LOG.md`.

### Phase 6: Xây dựng Web App React + Vite Phong cách Apple HIG Liquid Glass (Tham chiếu VKU Assist) & Bổ sung Nghiệp vụ Thực tiễn Đại học v4.0
- [x] [Phase 6] [Data Integration] Mở rộng cơ sở dữ liệu ORM hỗ trợ Chiến dịch Khảo sát Lớp học phần (QR Campaign), Đồng tình Điểm nóng Cộng đồng (Upvote Escalation) và Phản hồi Chính thức / CSAT
  - File/Module mục tiêu: `src/db/models.py`, `src/db/repository.py`, `src/db/__init__.py`
  - Dữ liệu / Schema / API: Thực thể `SurveyCampaign` (`campaign_code`, `title`, `class_section_id`, `target_respondents`, `is_active`), bổ sung cột an toàn SQLite migration (`upvote_count` trên `feedbacks`, `official_response` & `student_csat` trên `action_tickets`)
  - Giao diện / UX: Cung cấp dữ liệu thật cho QR Check-in lớp học, nút `+1 Đồng tình` tự động nâng cấp mức ưu tiên SLA khi `>= 5` lượt đồng tình
  - Tiêu chí nghiệm thu (DoD): Tự động migrate cột thiếu không làm hỏng DB `edufeedback.db` hiện hữu; vượt qua toàn bộ unit test `pytest tests/test_db.py`
- [x] [Phase 6] [Backend] Mở rộng REST API v4.0 cho React SPA (Readiness Probe, Admin Auth, Campaigns, Upvote, Official Response & Xuất Báo cáo Trực tiếp)
  - File/Module mục tiêu: `api.py`
  - Dữ liệu / Schema / API: `GET /ready`, `POST /api/admin/login`, `GET/POST /api/campaigns`, `GET /api/feedbacks/public-feed`, `POST /api/feedbacks/submit`, `POST /api/feedbacks/{id}/upvote`, `POST /api/tickets/{id}/respond`, `GET /api/export/{fmt}` (`xlsx`, `pdf`, `csv`)
  - Giao diện / UX: Trả về hợp đồng JSON chuẩn hóa phục vụ Segmented Switch `[Mẫu | Backend :8000]` và tải báo cáo đa định dạng trực tiếp từ trình duyệt
  - Tiêu chí nghiệm thu (DoD): 100% API cũ và mới hoạt động chính xác (`pytest tests/test_api.py` & `tests/test_v4_apple_spa_api.py`)
- [x] [Phase 6] [Frontend UI/UX] Khởi tạo kiến trúc React 19 + Vite + Design Tokens Apple HIG Liquid Glass chuẩn 60-30-10 & Shared AppShell
  - File/Module mục tiêu: `frontend/package.json`, `frontend/vite.config.js`, `frontend/src/index.css`, `frontend/src/App.css`, `frontend/src/App.jsx`, `frontend/src/components/Navbar.jsx`, `frontend/src/components/SpotlightModal.jsx`, `frontend/src/components/PreferencesModal.jsx`, `frontend/src/services/api.js`, `frontend/src/services/storage.js`, `frontend/src/services/mockData.js`
  - Dữ liệu / Schema / API: Tích hợp `AbortController`, chuẩn hóa lỗi `ApiError`, chuyển mạch mượt mà `[Mẫu | Backend]` kèm kiểm tra `/health` & `/ready`
  - Giao diện / UX: Mặc định Light Mode sáng trang nhã (`#F4F6FA`, chữ `#0F172A`, nhấn `#0071E3` đúng quy tắc 60-30-10) kèm chuyển đổi Dark Mode (`#090D16`), Giảm trong suốt (`solid`), Cỡ chữ (`sm/md/lg`), Thanh trượt pill `Navbar`, hộp lệnh `⌘K` Spotlight, iOS Mobile Bottom Dock và 100% vector SVG `lucide-react` (0 emoji làm UI icon)
  - Tiêu chí nghiệm thu (DoD): `npm run build` biên dịch sạch 0 lỗi, tương phản chữ >= 4.5:1, vùng chạm >= 44px
- [x] [Phase 6] [Frontend UI/UX] Xây dựng 7 Phân hệ Màn hình Nghiệp vụ Thực tiễn trên React SPA (`HomePage`, `VoicePage`, `AnalyticsPage`, `LecturersPage`, `ToolsPage`, `SavedPage`, `AdminPage`)
  - File/Module mục tiêu: `frontend/src/pages/HomePage.jsx`, `frontend/src/pages/VoicePage.jsx`, `frontend/src/pages/AnalyticsPage.jsx`, `frontend/src/pages/LecturersPage.jsx`, `frontend/src/pages/ToolsPage.jsx`, `frontend/src/pages/SavedPage.jsx`, `frontend/src/pages/AdminPage.jsx`
  - Dữ liệu / Schema / API: Kết nối toàn bộ luồng gửi phản hồi đa khía cạnh + XAI, tra cứu `#FB-XXXX`, đồng tình `+1` sự cố, tạo QR chiến dịch khảo sát, mô phỏng What-If Edu-NPS, checklist kiểm định AUN-QA, Kanban SLA, Batch Upload & Hàng đợi hậu kiểm ĐBCL
  - Giao diện / UX: Lưới Bento 12 cột, biểu đồ SVG/Glass tương tác mượt (Donut, Topic Bars, Heatmap 2D, Area Trendline), bảng xếp hạng Khoa/Học phần và Modal phản hồi chính thức
  - Tiêu chí nghiệm thu (DoD): `npm run build` thành công, kiểm thử chạy thật trên trình duyệt ở Desktop (`1440x900`) & Mobile (`390x844`) với ảnh chụp `.png` xác thực bằng `read_file`, 0 lỗi Console/Page/5xx
- [x] [Phase 6] [Testing/QA] Kiểm thử Toàn diện Backend + Frontend Build, Kiểm tra Trực quan Chạy thật & Cập nhật Nhật ký `DEV_LOG.md`
  - File/Module mục tiêu: `tests/test_v4_apple_spa_api.py`, `DEV_LOG.md`, `PLAN.md`
  - Dữ liệu / Schema / API: Bao phủ 100% endpoints mới v4.0, bảo toàn 219 tests hiện hữu và xác nhận `D:\VKU Assist` nguyên vẹn 100% không bị chỉnh sửa
  - Giao diện / UX: Xác thực trực quan cả Light Mode & Dark Mode trên Desktop (`1440x900`) và Mobile (`390x844`)
  - Tiêu chí nghiệm thu (DoD): `pytest tests/` đạt 100% PASS, `npm run build` đạt 0 warnings/errors, ảnh chụp màn hình được đọc kiểm chứng trực tiếp

---

## IV. TIÊU CHÍ NGHIỆM THU TỔNG THỂ (DEFINITION OF DONE - DoD)
1. **Kiểm thử tự động**: 100% Unit Tests và API Tests vượt qua không lỗi (`pytest tests/`).
2. **Bảo toàn tính năng (Rule 5)**: Đầy đủ các tính năng nạp mô hình UIT-VSFC, dự đoán sentiment 3 lớp, topic 4 lớp, cảnh báo khẩn cấp và xuất Excel đa sheet.
3. **Chuẩn thẩm mỹ Liquid Glass (Rule 4)**: Độ mờ kính phủ đều các thẻ dữ liệu, viền lân tinh tinh tế, độ tương phản văn bản đạt WCAG AA (>= 4.5:1), touch target tối thiểu 44px, 0 lỗi giao diện.
4. **Hạ tầng bền vững**: Dữ liệu có thể lưu trữ qua các phiên làm việc; mô-đun gợi ý hành động hoạt động chính xác theo từng kịch bản nghiệp vụ.
