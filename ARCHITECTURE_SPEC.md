# Đặc tả Kiến trúc Hệ thống: EduFeedback AI (ARCHITECTURE_SPEC.md)

Tài liệu đặc tả kiến trúc mục tiêu, mô hình dữ liệu quan hệ, giao tiếp API/UI và thiết kế giải pháp cho hệ thống **EduFeedback AI** — Nền tảng Quản trị Trải nghiệm Giáo dục Thông minh.

---

## 1. TỔNG QUAN KIẾN TRÚC MỤC TIÊU (HIGH-LEVEL ARCHITECTURE)

Hệ thống được thiết kế theo mô hình **Kiến trúc Tách biệt (Decoupled Clean Architecture)**, phân định rõ ràng giữa các tầng Presentation (UI), API Service (FastAPI), Domain & NLP Inference (Scikit-learn/Underthesea/Pyvi), và Persistence Layer (SQLAlchemy ORM + SQLite/PostgreSQL).

```mermaid
flowchart TD
    subgraph Presentation_Layer["Presentation Layer (Liquid Glass UI)"]
        UI_Streamlit["Giao diện Web Streamlit / Liquid Glass (app.py)"]
        UI_ClientApp["Next.js / React Client (Mở rộng trong tương lai)"]
        UI_Export["Mô-đun Xuất Báo cáo Đa định dạng (Excel, CSV, PDF)"]
    end

    subgraph API_Gateway_Layer["API Service & Gateway Layer (api.py)"]
        FastAPI_App["FastAPI Microservice Engine"]
        CORS_MW["CORS & Error Normalization Middleware"]
        Route_Predict["/predict & /predict/batch (Suy luận tức thì)"]
        Route_Admin["/api/departments, /api/lecturers, /api/courses"]
        Route_Tickets["/api/tickets & /api/incidents (Xử lý sự cố)"]
        Route_Analytics["/api/analytics/trends & /api/metrics"]
    end

    subgraph Domain_NLP_Layer["Domain & NLP Intelligence Layer"]
        Preprocess["Tiền xử lý Văn bản (Unicode NFC, Dấu thanh mới, Viết tắt, Tách từ)"]
        Clause_Splitter["Mô-đun Tách Mệnh đề Đa khía cạnh (Multi-aspect ABSA Heuristic)"]
        Sentiment_Model["Calibrated LinearSVC Sentiment Model (3 nhãn)"]
        Topic_Model["Calibrated LinearSVC Topic Model (4 nhãn)"]
        Action_Engine["Động cơ Gợi ý Hành động Tự động (Recommendation Engine)"]
    end

    subgraph Data_Persistence_Layer["Data Persistence & Storage Layer"]
        ORM["SQLAlchemy ORM (src/db/models.py)"]
        DB[(EduFeedback Relational Database: SQLite / PostgreSQL)]
        File_Storage["Tệp Ngữ liệu Chuẩn UIT-VSFC & Uploaded Files (CSV/Excel)"]
        Model_Registry["Kho Lưu trữ Trọng số Mô hình (.joblib, metrics.json)"]
    end

    UI_Streamlit -->|HTTP / REST Call| FastAPI_App
    UI_ClientApp -->|HTTP / REST Call| FastAPI_App
    FastAPI_App --> Route_Predict
    FastAPI_App --> Route_Admin
    FastAPI_App --> Route_Tickets
    FastAPI_App --> Route_Analytics

    Route_Predict --> Preprocess
    Preprocess --> Clause_Splitter
    Clause_Splitter --> Sentiment_Model
    Clause_Splitter --> Topic_Model
    Topic_Model --> Action_Engine
    Sentiment_Model --> Action_Engine

    Route_Admin --> ORM
    Route_Tickets --> ORM
    Route_Analytics --> ORM
    ORM --> DB
    Domain_NLP_Layer --> Model_Registry
```

---

## 2. CHIẾN LƯỢC DỮ LIỆU THỰC & TOÀN VẸN NGHIỆP VỤ (REAL DATA STRATEGY - RULE 5)

Tuyệt đối tuân thủ **Rule 5 (Cấm Mock Data cho luồng chính)**:
1. **Dữ liệu huấn luyện & benchmark:** Sử dụng toàn vẹn bộ ngữ liệu chuẩn học thuật **UIT-VSFC** (16,175 phản hồi sinh viên thực tế đã được gán nhãn tại IEEE KSE 2018).
2. **Dữ liệu phân cấp giáo dục:** Dữ liệu trường đại học được cấu trúc phân cấp từ thực tế:
   - Khoa (Faculty) -> Bộ môn (Department) -> Giảng viên (Lecturer) -> Học phần (Course) -> Lớp học phần (Class Section).
3. **Dữ liệu xử lý hàng loạt:** Kết nối trực tiếp parser đọc từ các tệp Excel/CSV thực tế nộp từ phòng Đảm bảo chất lượng hoặc khảo sát trực tuyến cuối kỳ.
4. **Xử lý ngoại lệ toàn vẹn:** Validate schema Pydantic ở cửa ngõ API, bắt lỗi định dạng file (.xlsx, .csv, corrupt files, missing columns) và trả về thông điệp người dùng thân thiện, không làm sập tiến trình máy chủ.

---

## 3. LƯỢC ĐỒ CƠ SỞ DỮ LIỆU QUAN HỆ (DATABASE SCHEMA)

```mermaid
erDiagram
    FACULTY ||--o{ DEPARTMENT : contains
    DEPARTMENT ||--o{ LECTURER : employs
    DEPARTMENT ||--o{ COURSE : manages
    COURSE ||--o{ CLASS_SECTION : offers
    LECTURER ||--o{ CLASS_SECTION : teaches
    SEMESTER ||--o{ CLASS_SECTION : occurs_in
    CLASS_SECTION ||--o{ FEEDBACK : receives
    FEEDBACK ||--o{ FEEDBACK_ASPECT : decomposes_to
    FEEDBACK ||--o| ACTION_TICKET : triggers
    ACTION_TICKET ||--o{ TICKET_LOG : tracks

    FACULTY {
        int id PK
        string code UK
        string name
        string dean_name
    }

    DEPARTMENT {
        int id PK
        int faculty_id FK
        string code UK
        string name
    }

    LECTURER {
        int id PK
        int department_id FK
        string staff_code UK
        string full_name
        string email
        string title
    }

    COURSE {
        int id PK
        int department_id FK
        string course_code UK
        string course_name
        int credits
    }

    SEMESTER {
        int id PK
        string semester_code UK
        string academic_year
        date start_date
        date end_date
    }

    CLASS_SECTION {
        int id PK
        int course_id FK
        int lecturer_id FK
        int semester_id FK
        string class_code UK
    }

    FEEDBACK {
        int id PK
        int class_section_id FK
        text raw_text
        text cleaned_text
        int sentiment_id
        string sentiment_label
        float sentiment_confidence
        int topic_id
        string topic_label
        float topic_confidence
        boolean is_urgent
        string urgent_reason
        datetime created_at
    }

    FEEDBACK_ASPECT {
        int id PK
        int feedback_id FK
        string aspect_category
        string sub_clause
        int sentiment_id
        string sentiment_label
        float confidence
    }

    ACTION_TICKET {
        int id PK
        int feedback_id FK
        string ticket_type
        string priority
        string status
        string assigned_department
        text recommendation_action
        datetime created_at
        datetime resolved_at
    }

    TICKET_LOG {
        int id PK
        int ticket_id FK
        string previous_status
        string new_status
        text note
        datetime changed_at
    }
```

---

## 4. CHI TIẾT BẢN VẼ GIAO TIẾP API (API COMMUNICATION SPECIFICATION)

### 4.1. Chuẩn hóa Lỗi & Mã Trạng thái (Error Normalization)
Mọi lỗi phản hồi từ API đều tuân thủ cấu trúc chuẩn:
```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Nội dung phản hồi không được để trống hoặc vượt quá 5,000 ký tự.",
    "status": 422,
    "details": [
      {
        "field": "text",
        "issue": "String should have at least 1 character"
      }
    ],
    "timestamp": "2026-11-22T09:30:00Z"
  }
}
```

### 4.2. Danh mục Endpoints Cốt lõi & Mở rộng

| Phương thức | Endpoint | Mô tả | Yêu cầu Đầu vào (Payload) | Phản hồi Thành công (200/201) |
| :--- | :--- | :--- | :--- | :--- |
| `POST` | `/predict` | Dự đoán đơn lẻ cảm xúc & chủ đề | `{ "text": string }` | `FeedbackResponse` |
| `POST` | `/predict/multi-aspect` | Phân tích đa khía cạnh câu ghép | `{ "text": string }` | `MultiAspectFeedbackResponse` |
| `POST` | `/predict/batch` | Phân tích lô đồng bộ/phi đồng bộ | `{ "texts": string[] }` | `BatchFeedbackResponse` |
| `GET` | `/health` | Kiểm tra trạng thái máy chủ & mô hình | Không | `{ "status": "healthy", "device": "CPU" }` |
| `GET` | `/topics` | Danh mục 4 lớp chủ đề UIT-VSFC | Không | Danh sách chi tiết các lớp chủ đề |
| `GET` | `/labels` | Danh mục nhãn Cảm xúc & Chủ đề | Không | Bảng ánh xạ nhãn tiếng Việt |
| `GET` | `/metrics` | Thông số kỹ thuật & F1-score | Không | Accuracy, Macro-F1 từ test set |
| `GET` | `/api/faculties` | Danh sách các Khoa & chỉ số KPI | Tham số lọc kỳ học | Danh sách Khoa & NPS giáo dục |
| `GET` | `/api/lecturers/{id}` | Hồ sơ đánh giá giảng viên & gợi ý | `id` giảng viên | Chi tiết phản hồi & khuyến nghị sư phạm |
| `POST` | `/api/tickets` | Khởi tạo phiếu sự cố khẩn cấp | `{ "feedback_id": int, ... }` | `TicketResponse` (Status: NEW) |
| `PATCH` | `/api/tickets/{id}` | Cập nhật tiến độ xử lý sự cố | `{ "status": string, "note": string }` | `TicketResponse` cập nhật |
| `POST` | `/api/batch/upload` | Tải lên file Excel/CSV chạy nền | Form Data `file: UploadFile` | `{ "job_id": string, "status": "processing" }` |
| `GET` | `/api/batch/status/{job_id}` | Kiểm tra tiến độ xử lý file lô | `job_id` | Tỷ lệ % hoàn thành và kết quả |

### 4.3. Biểu đồ Tuần tự: Luồng Xử lý Phân tích Đa khía cạnh & Gợi ý Hành động

```mermaid
sequenceDiagram
    autonumber
    actor SinhVien as Sinh viên / Người dùng
    participant UI as Liquid Glass UI (app.py)
    participant API as FastAPI Backend (api.py)
    participant Pre as Preprocess & Clause Splitter
    participant Model as Calibrated Dual Models (NLP)
    participant Rec as Recommendation Engine
    participant DB as SQLite / SQLAlchemy DB

    SinhVien->>UI: Nhập: "Thầy dạy rất hay nhưng máy chiếu phòng B102 mờ quá"
    UI->>API: POST /predict/multi-aspect { text, class_id }
    API->>Pre: normalize_unicode() + normalize_tone() + split_clauses()
    Pre-->>API: Trả về 2 mệnh đề: [Vế 1: "Thầy dạy rất hay", Vế 2: "máy chiếu phòng B102 mờ quá"]
    
    par Dự đoán Vế 1
        API->>Model: predict(Vế 1)
        Model-->>API: { Topic: "Giảng viên", Sentiment: "Tích cực", Conf: 0.96 }
    and Dự đoán Vế 2
        API->>Model: predict(Vế 2)
        Model-->>API: { Topic: "Cơ sở vật chất", Sentiment: "Tiêu cực", Conf: 0.94, Urgent: true }
    end

    API->>Rec: generate_action_recommendation(Vế 2)
    Rec-->>API: { Action: "Tạo phiếu bảo trì máy chiếu phòng B102 gửi Phòng Quản trị CSVC", Priority: "HIGH" }
    
    API->>DB: Lưu Feedback, FeedbackAspects và ActionTicket tự động
    DB-->>API: Ghi nhận thành công (ID: 10842, TicketID: 412)
    
    API-->>UI: 200 OK (Chi tiết 2 khía cạnh + Khuyến nghị hành động + Mã phiếu)
    UI-->>SinhVien: Render Thẻ kính Liquid Glass với hiệu ứng phát sáng cảnh báo khẩn cấp
```

---

## 5. ĐỘNG CƠ GỢI Ý HÀNH ĐỘNG TỰ ĐỘNG (ACTION RECOMMENDATION ENGINE)

Động cơ hoạt động theo cơ chế **Mô hình Hỗ trợ Ra Quyết định (Decision-Support Pattern Matching)**:
1. **Khía cạnh Cơ sở vật chất (Facility Urgency):**
   - Phân tích thực thể: Phát hiện vị trí phòng học (`phòng [A-Z][0-9]{3}`, `tầng [0-9]`, `khu [A-Z]`) và thiết bị hỏng (`máy chiếu`, `điều hòa`, `wifi`, `bàn ghế`, `ổ điện`, `loa`, `micro`).
   - Hành động tự động: Tạo ngay phiếu kỹ thuật gửi Bộ phận Quản trị Thiết bị; thời gian xử lý mục tiêu SLA: **24 giờ**.
2. **Khía cạnh Giảng viên & Phương pháp Sư phạm (Pedagogy Improvement):**
   - Phân loại nguyên nhân tiêu cực:
     - *Tốc độ giảng*: Đề xuất điều chỉnh nhịp độ bài giảng, dành 10 phút cuối tóm tắt kiến thức.
     - *Tài liệu / Slide*: Đề xuất cập nhật giáo trình điện tử lên LMS trước buổi học 24h.
     - *Bài tập lớn / Đồ án*: Đề xuất chia nhỏ milestone theo tuần, công bố rubric chấm điểm chi tiết.
     - *Thái độ / Tương tác*: Gửi thông báo ẩn danh hỗ trợ sư phạm đến Trưởng bộ môn để dự giờ và chia sẻ kinh nghiệm.
3. **Khía cạnh Chương trình Đào tạo (Curriculum Optimization):**
   - Phát hiện các phản hồi về thời lượng thực hành: Đề xuất tăng tỷ trọng giờ Lab thực hành và giảm tải lý thuyết hàn lâm trong đề cương chi tiết môn học kỳ tới.

---

## 6. KIẾN TRÚC HIỆU NĂNG, BẢO MẬT & MỞ RỘNG (SCALABILITY & SECURITY)

1. **Hiệu năng & Tối ưu hóa CPU:**
   - Sử dụng mô hình tuyến tính hiệu năng cao `CalibratedClassifierCV(LinearSVC)` đã huấn luyện, lưu dưới dạng file nhị phân nén `joblib`.
   - Cơ chế nạp singleton `_SENTIMENT_MODEL` và `_TOPIC_MODEL` trong bộ nhớ, không tốn thời gian nạp lại giữa các request.
   - Vector hóa xử lý theo lô với `scipy.sparse` matrix, cho phép phân tích 10,000 phản hồi trong **dưới 3.5 giây** trên CPU thông thường.
2. **Bảo mật & Ẩn danh (Privacy & Anonymity):**
   - Tiêu chuẩn ẩn danh: Hệ thống tự động lọc bỏ số điện thoại, email hoặc mã số sinh viên trong nội dung văn bản phản hồi trước khi lưu trữ hoặc hiển thị cho Giảng viên.
   - Phân quyền RBAC (Role-Based Access Control):
     - Sinh viên chỉ thấy phản hồi của chính mình và phản hồi công khai của môn học.
     - Giảng viên chỉ xem tổng hợp phản hồi lớp mình phụ trách, không thấy danh tính sinh viên.
     - Ban Giám hiệu & Phòng Đảm bảo chất lượng có quyền xem toàn cảnh bức tranh phân tích toàn trường.
3. **Đóng gói Triển khai (Docker Deployment):**
   - Xây dựng Dockerfile đa tầng (Multi-stage build) dựa trên `python:3.11-slim`.
   - Chạy đồng thời Uvicorn (FastAPI) phục vụ API port 8000 và Streamlit phục vụ Web port 8501, sẵn sàng tích hợp Nginx Reverse Proxy.
