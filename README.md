# EduFeedback AI (v4.0)

Hệ thống phân tích ngôn ngữ tự nhiên tiếng Việt và điều phối xử lý phản hồi sinh viên khép kín cho trường đại học, huấn luyện trên bộ ngữ liệu chuẩn học thuật **UIT-VSFC** (*Vietnamese Students' Feedback Corpus*, IEEE KSE 2018).

[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-0071E3.svg)](https://www.python.org/)
[![React 19 + Vite 6](https://img.shields.io/badge/Frontend-React%2019%20%2B%20Vite%206-0A84FF.svg)](https://react.dev/)
[![FastAPI](https://img.shields.io/badge/Backend-FastAPI%20REST-009688.svg)](https://fastapi.tiangolo.com/)
[![SQLAlchemy 2.0](https://img.shields.io/badge/ORM-SQLAlchemy%202.0-D9381E.svg)](https://www.sqlalchemy.org/)
[![Pytest](https://img.shields.io/badge/Tests-224%2F224%20Passed-15803D.svg)](./tests)
[![Dataset UIT-VSFC](https://img.shields.io/badge/Corpus-UIT--VSFC%20(16%2C175%20cau)-F59E0B.svg)](https://doi.org/10.1109/KSE.2018.8573337)

## Mục lục

1. [Bài toán thực tế và chức năng chính](#bài-toán-thực-tế-và-chức-năng-chính)
2. [Kiến trúc hệ thống](#kiến-trúc-hệ-thống)
3. [Mô hình dữ liệu quan hệ (ERD)](#mô-hình-dữ-liệu-quan-hệ-erd)
4. [Cấu trúc thư mục](#cấu-trúc-thư-mục)
5. [Bảy phân hệ trên giao diện Web Apple Liquid Glass](#bảy-phân-hệ-trên-giao-diện-web-apple-liquid-glass)
6. [Danh mục REST API (FastAPI)](#danh-mục-rest-api-fastapi)
7. [Kết quả thực nghiệm trên tập UIT-VSFC](#kết-quả-thực-nghiệm-trên-tập-uit-vsfc)
8. [Hạn chế của ngữ liệu gốc và hướng xử lý kỹ thuật](#hạn-chế-của-ngữ-liệu-gốc-và-hướng-xử-lý-kỹ-thuật)
9. [Hướng dẫn cài đặt và khởi chạy](#hướng-dẫn-cài-đặt-và-khởi-chạy)
10. [Kiểm thử tự động](#kiểm-thử-tự-động)
11. [Trích dẫn học thuật](#trích-dẫn-học-thuật)

## Bài toán thực tế và chức năng chính

Trong khảo sát học phần cuối kỳ tại các trường đại học, hàng nghìn ý kiến tự luận của sinh viên thường bị dồn lại thành bảng tổng hợp tĩnh, mất nhiều thời gian đọc thủ công và thiếu cơ chế phản hồi ngược cho người học. EduFeedback AI v4.0 giải quyết trực tiếp quy trình vận hành của Phòng Đảm bảo Chất lượng (ĐBCL), Ban Chủ nhiệm Khoa và Phòng Quản trị Thiết bị qua 6 nhóm nghiệp vụ:

- Phân tích đa khía cạnh (Multi-aspect ABSA) và giải thích mô hình (Explainable AI): Tách câu ghép có liên từ đối lập (ví dụ khen giảng viên nhưng báo hỏng máy chiếu phòng B102) thành từng mệnh đề độc lập, trích xuất trọng số từ khóa `TF-IDF x LinearSVC` và chấm điểm mức độ thông tin của câu góp ý (0 đến 100).
- Chiến dịch khảo sát QR tại lớp học: Khởi tạo mã khảo sát theo lớp học phần và phòng học (như `CAMP-SE101-HK1`), phát hành mã QR SVG để chiếu trên slide cuối giờ, tự động điền sẵn Khoa, Học phần, Giảng viên và đếm tiến độ thu thập phiếu theo thời gian thực.
- Tra cứu mã phản hồi khép kín (`#FB-XXXX`) và đồng tình cộng đồng (`+1`): Sinh viên gửi góp ý ẩn danh nhận mã theo dõi tiến độ 4 bước. Với các sự cố chung trên giảng đường, sinh viên khác có thể bấm đồng tình; khi đạt từ 5 lượt trở lên, hệ thống tự động nâng mức ưu tiên phiếu xử lý lên `URGENT` (hạn SLA 8 giờ).
- Service Desk Kanban theo cam kết SLA và phản hồi chính thức: Tự động định tuyến sự cố tiêu cực về đúng đơn vị phụ trách, theo dõi hạn xử lý (8h, 24h, 72h), công bố nội dung khắc phục chính thức lên mã `#FB-XXXX` và thu nhận đánh giá hài lòng sau xử lý (CSAT) từ sinh viên.
- Công cụ hỗ trợ kiểm định chất lượng đào tạo: Tích hợp bộ mô phỏng cải thiện điểm hài lòng Khoa (`What-If Edu-NPS Simulator`), danh mục tự rà soát minh chứng học phần chuẩn `AUN-QA` và xuất báo cáo trực tiếp ra Excel 4-Sheet (`.xlsx`), PDF điều hành khổ A4 (`.pdf`), CSV chuẩn `UTF-8-BOM` (`.csv`) hoặc biên bản họp Bộ môn (`.md`).
- Hậu kiểm chủ động (Human-in-the-Loop Active Learning): Tự động lọc các câu có độ tự tin phân loại thấp đưa vào hàng đợi để chuyên viên ĐBCL duyệt lại nhãn, phục vụ huấn luyện bổ sung định kỳ.

## Kiến trúc hệ thống

Hệ thống tách biệt tầng giao diện SPA (React 19 + Vite), tầng dịch vụ RESTful (FastAPI), động cơ NLP chạy trực tiếp trên CPU và cơ sở dữ liệu quan hệ SQLAlchemy 2.0. Gói giao diện sản xuất (`frontend/dist`) được gắn trực tiếp vào FastAPI để toàn bộ ứng dụng có thể vận hành hợp nhất trên một cổng duy nhất (`8000`), đồng thời vẫn giữ nguyên bản giao diện Python Streamlit (`app.py` ở cổng `8501`).

```mermaid
flowchart TD
    subgraph Client_Layer ["TẦNG GIAO DIỆN NGƯỜI DÙNG"]
        React_SPA["Web App React 19 + Vite (Apple Liquid Glass SPA - Cổng 8000 / 5173)"]
        Streamlit_UI["Ứng dụng Streamlit (Cổng 8501)"]
    end

    subgraph API_Layer ["TẦNG DỊCH VỤ BACKEND (FastAPI)"]
        Predict_API["/predict, /predict/explain, /predict/multi-aspect"]
        Student_API["/api/feedbacks/submit, /track, /public-feed, /upvote"]
        Campaign_API["/api/campaigns (QR Classroom Survey)"]
        Admin_API["/api/tickets, /respond, /csat, /api/batch, /api/export"]
    end

    subgraph NLP_Engine ["TẦNG XỬ LÝ NGÔN NGỮ TỰ NHIÊN (CPU Native)"]
        Preprocess["Chuẩn hóa Unicode NFC + Từ điển viết tắt + PyVi Tokenizer"]
        Splitter["Bộ tách mệnh đề đối lập (Clause Splitter)"]
        Dual_SVC["2 mô hình TF-IDF + Calibrated LinearSVC (Cảm xúc & Chủ đề)"]
        XAI_Triage["Trích xuất trọng số từ khóa XAI + Chấm điểm chất lượng"]
        Rec_Engine["Động cơ khuyến nghị hành động & định tuyến SLA"]
    end

    subgraph Data_Layer ["TẦNG LƯU TRỮ BỀN VỮNG (SQLAlchemy 2.0 / SQLite)"]
        Academic_DB["Khoa, Bộ môn, Học phần, Học kỳ, Lớp học phần, Giảng viên"]
        Feedback_DB["Phản hồi, Mệnh đề khía cạnh, Chiến dịch QR"]
        Ticket_DB["Phiếu sự cố SLA & Nhật ký kiểm toán (Audit Logs)"]
    end

    React_SPA --> API_Layer
    Streamlit_UI --> NLP_Engine
    Streamlit_UI --> Data_Layer
    API_Layer --> NLP_Engine
    API_Layer --> Data_Layer
```

## Mô hình dữ liệu quan hệ (ERD)

Cơ sở dữ liệu `data/edufeedback.db` gồm 11 bảng chuẩn hóa quan hệ:

```mermaid
erDiagram
    FACULTIES ||--o{ DEPARTMENTS : contains
    DEPARTMENTS ||--o{ LECTURERS : employs
    DEPARTMENTS ||--o{ COURSES : manages
    COURSES ||--o{ CLASS_SECTIONS : offers
    LECTURERS ||--o{ CLASS_SECTIONS : teaches
    SEMESTERS ||--o{ CLASS_SECTIONS : schedules
    CLASS_SECTIONS ||--o{ SURVEY_CAMPAIGNS : opens
    CLASS_SECTIONS ||--o{ FEEDBACKS : receives
    FEEDBACKS ||--o{ FEEDBACK_ASPECTS : splits_into
    FEEDBACKS ||--o| ACTION_TICKETS : triggers
    ACTION_TICKETS ||--o{ TICKET_LOGS : records

    SURVEY_CAMPAIGNS {
        int id PK
        string campaign_code UK
        string title
        int class_section_id FK
        string room_code
        int target_respondents
        boolean is_active
    }
    FEEDBACKS {
        int id PK
        int class_section_id FK
        string campaign_code
        text raw_text
        int sentiment_id
        float sentiment_confidence
        int topic_id
        float topic_confidence
        boolean is_urgent
        int upvote_count
        datetime created_at
    }
    ACTION_TICKETS {
        int id PK
        int feedback_id FK
        string ticket_type
        string priority
        string status
        string assigned_department
        text official_response
        string student_csat
        datetime created_at
        datetime resolved_at
    }
```

## Cấu trúc thư mục

```text
EduFeedback-NLP/
├── api.py                        # Máy chủ FastAPI phục vụ REST API và gói giao diện frontend/dist
├── app.py                        # Giao diện Python Streamlit (tùy chọn chạy độc lập ở cổng 8501)
├── start_app.bat                 # Tệp khởi chạy nhanh 1 chạm trên Windows (tự mở trình duyệt cổng 8000)
├── requirements.txt              # Danh sách thư viện Python (chạy hoàn toàn trên CPU)
├── Dockerfile                    # Đóng gói container đa tầng (Multi-stage Docker build)
├── docker-compose.yml            # Khởi chạy cụm dịch vụ FastAPI + Web + Volume lưu trữ bền vững
├── sample_feedback.csv           # Dữ liệu khảo sát mẫu định dạng CSV
├── sample_feedback.xlsx          # Dữ liệu khảo sát mẫu định dạng Excel
├── frontend/                     # Ứng dụng đơn trang React 19 + Vite 6 (Apple HIG Liquid Glass)
│   ├── package.json              # Khai báo phụ thuộc React 19, React Router 7, Lucide Icons
│   ├── vite.config.js            # Cấu hình Vite dev server và proxy API sang cổng 8000
│   ├── dist/                     # Bản biên dịch tĩnh sẵn sàng chạy ngay với FastAPI
│   └── src/
│       ├── index.css             # Hệ thống Design Tokens (Light/Dark, Liquid Glass/Solid, Font Scale)
│       ├── App.css               # Bố cục Bento Grid, Floating Pill Navbar, Kanban, Mobile Dock
│       ├── components/           # Navbar, SpotlightModal (Ctrl+K), PreferencesModal, QrCodeModal
│       ├── pages/                # 7 màn hình: Home, Voice, Analytics, Lecturers, Tools, Saved, Admin
│       └── services/             # API client có AbortController, LocalStorage helper và Mock fallback
├── src/
│   ├── data_loader.py            # Tải và chuẩn hóa bộ dữ liệu UIT-VSFC
│   ├── preprocess.py             # Chuẩn hóa tiếng Việt, từ điển viết tắt, tách mệnh đề câu ghép
│   ├── train.py                  # Huấn luyện TF-IDF + LinearSVC hiệu chỉnh xác suất Platt Scaling
│   ├── evaluate.py               # Tính toán Accuracy, Macro F1, Confusion Matrix
│   ├── predict.py                # Suy luận câu đơn, suy luận lô, giải thích XAI và lọc chất lượng
│   ├── recommendation.py         # Khuyến nghị hành động theo chủ đề và phân mức SLA
│   ├── batch_processor.py        # Hàng đợi xử lý tệp CSV/XLSX bất đồng bộ
│   ├── db/                       # Tầng ORM SQLAlchemy 2.0 (models.py, session.py, repository.py)
│   ├── schemas/                  # Hợp đồng dữ liệu Pydantic và định nghĩa kiểu
│   └── ui/                       # Các mô-đun giao diện và dịch vụ xuất Excel/PDF/CSV
├── data/                         # Tập dữ liệu UIT-VSFC (train/val/test) và SQLite edufeedback.db
├── models/                       # Trọng số mô hình (.joblib) và thống kê đánh giá metrics.json
└── tests/                        # 19 tệp kiểm thử tự động (224 bài kiểm thử pytest)
```

## Bảy phân hệ trên giao diện Web Apple Liquid Glass

Giao diện React SPA áp dụng bố cục Bento Grid, hỗ trợ chuyển đổi chế độ Sáng/Tối, giảm độ trong suốt cho người dùng nhạy cảm thị giác, công tắc chuyển nguồn dữ liệu `[Mẫu | Backend]` và hộp lệnh nhanh `Ctrl+K` (`⌘K`):

| Đường dẫn | Phân hệ | Chức năng vận hành |
| :--- | :--- | :--- |
| `/` | Tổng quan điều hành | Thanh nhập nhanh phản hồi, 4 thẻ chỉ số toàn trường, danh sách điểm nóng học đường có nút `+1 Đồng tình`, tiến độ các chiến dịch QR đang mở và bảng xếp hạng Khoa. |
| `/voice` | Tiếng nói sinh viên | Biểu mẫu gửi góp ý ẩn danh gắn với Khoa/Môn/Giảng viên hoặc mã QR lớp học; hiển thị tách vế đa khía cạnh, từ khóa trọng số XAI, cấp mã `#FB-XXXX`; tab tra cứu tiến độ 4 bước, đọc phản hồi chính thức của trường và chấm điểm CSAT. |
| `/analytics` | Phân tích ĐBCL | Biểu đồ tròn cơ cấu cảm xúc, thanh phân bố 4 chủ đề, đường xu hướng hài lòng qua các học kỳ, ma trận điểm nóng 2 chiều (Cảm xúc x Chủ đề) và bảng xếp hạng `Edu-NPS` cấp Khoa. |
| `/lecturers` | Giảng viên & Mã QR | Hồ sơ phân tích 5 trụ cột sư phạm của từng giảng viên, gợi ý cải tiến phương pháp giảng dạy và trình tạo mã QR khảo sát cuối buổi học. |
| `/tools` | Công cụ ĐBCL | Bộ mô phỏng `What-If Edu-NPS` theo tỷ lệ khắc phục sự cố, bảng kiểm tự đánh giá học phần chuẩn `AUN-QA` lưu tự động và trung tâm tải báo cáo `.xlsx`, `.pdf`, `.csv`. |
| `/saved` | Kho lưu trữ cá nhân | Lưu lại các ca phân tích XAI hoặc hồ sơ sư phạm tiêu biểu kèm ghi chú chuyên viên, hỗ trợ lọc nhanh và xuất biên bản họp định dạng Markdown (`.md`). |
| `/admin` | Quản trị Service Desk | Đăng nhập quản trị (`admin` / `edu2026`), bảng Kanban 4 cột xử lý phiếu SLA, cửa sổ công bố phản hồi chính thức cho sinh viên, tải lên lô tệp khảo sát `.csv`/`.xlsx` và duyệt hàng đợi hậu kiểm nhãn AI. |

## Danh mục REST API (FastAPI)

Tài liệu tương tác OpenAPI 3.0 được cung cấp tự động tại `/docs` và `/redoc`:

- Hệ thống & Kiểm tra trạng thái: `GET /`, `GET /health`, `GET /ready`, `GET /topics`, `GET /labels`, `GET /metrics`, `GET /metrics/topic`.
- Suy luận & Giải thích AI: `POST /predict`, `POST /predict/explain`, `POST /predict/multi-aspect`, `POST /predict/batch`.
- Cổng sinh viên & Đồng tình cộng đồng: `POST /api/feedbacks/submit`, `GET /api/feedbacks/track/{feedback_id}`, `GET /api/feedbacks/public-feed`, `POST /api/feedbacks/{feedback_id}/upvote`, `POST /api/tickets/{ticket_id}/csat`.
- Chiến dịch khảo sát QR: `GET /api/campaigns`, `GET /api/campaigns/{campaign_code}`, `POST /api/campaigns`.
- Quản trị danh mục đào tạo: `GET/POST /api/faculties`, `GET/POST /api/departments`, `GET/POST /api/courses`, `GET/POST /api/lecturers`, `GET /api/lecturers/{lecturer_id}`.
- Quản trị phiếu SLA, Hậu kiểm & Báo cáo: `POST /api/admin/login`, `GET/POST /api/tickets`, `PATCH /api/tickets/{ticket_id}`, `POST /api/tickets/{ticket_id}/respond`, `GET /api/tickets/sla-summary`, `GET /api/feedbacks/review-queue`, `PATCH /api/feedbacks/{feedback_id}/verify`, `GET /api/analytics/overview`, `GET /api/analytics/faculty-summary`, `GET /api/export/{fmt}`.
- Xử lý lô bất đồng bộ: `POST /api/batch/submit`, `POST /api/batch/upload`, `GET /api/batch/status/{job_id}`, `GET /api/batch/result/{job_id}`, `GET /api/batch/jobs`.

## Kết quả thực nghiệm trên tập UIT-VSFC

Đánh giá độc lập trên tập kiểm thử chuẩn gồm **3,166 câu phản hồi** của bộ ngữ liệu UIT-VSFC:

| Tác vụ | Mô hình | Test Accuracy | Macro F1 | Ghi chú chi tiết theo lớp |
| :--- | :--- | :---: | :---: | :--- |
| Phân tích Cảm xúc (3 lớp) | TF-IDF (1-2 ngram) + Calibrated LinearSVC | **89.42%** | **68.35%** | F1 Tích cực: 92.09%, Tiêu cực: 91.17%, Trung lập: 21.78% |
| Phân loại Chủ đề (4 lớp) | TF-IDF (1-2 ngram) + Calibrated LinearSVC | **86.89%** | **72.70%** | F1 Giảng viên: 92.61%, CSVC: 91.87%, Chương trình: 71.74%, Khác: 34.58% |

Hiệu năng vận hành thực tế trên CPU tiêu chuẩn (không cần GPU):
- Độ trễ suy luận câu đơn: `~1.2 ms / câu`.
- Thông lượng phân loại hàng loạt: `> 280 câu / giây`.
- Mức tiêu thụ RAM của tiến trình dịch vụ: `~168 MB`.

## Hạn chế của ngữ liệu gốc và hướng xử lý kỹ thuật

1. Thiên lệch miền từ vựng (Domain Bias): Ngữ liệu UIT-VSFC thu thập từ trường đại học khối Công nghệ Thông tin nên tần suất các từ như *phòng máy, lab, code, đồ án, slide* cao. Hệ thống tách riêng bộ từ điển chuẩn hóa tiếng Việt học đường trong `src/preprocess.py` để dễ mở rộng khi triển khai cho khối ngành Kinh tế hoặc Y dược.
2. Mất cân bằng phân phối nhãn (Class Imbalance): Nhãn *Trung lập* (~4%) và chủ đề *Khác* (~5%) chiếm tỷ lệ nhỏ so với chủ đề *Giảng viên* (>70%). Pipeline huấn luyện sử dụng trọng số `class_weight='balanced'` kết hợp `CalibratedClassifierCV` và hàng đợi hậu kiểm độ tự tin thấp (`/api/feedbacks/review-queue`) để bổ sung mẫu thực tế.
3. Gán nhãn đơn trên câu ghép (Single-label Constraint): Một câu góp ý thực tế thường chứa nhiều vế trái chiều. Bộ tách mệnh đề `split_feedback_clauses` bóc tách câu theo các liên từ đối lập trước khi đưa qua hai mô hình phân loại để không bỏ sót phản ánh về cơ sở vật chất.

## Hướng dẫn cài đặt và khởi chạy

### Yêu cầu môi trường
- Python `3.10` trở lên.
- Node.js `18+` (chỉ cần khi bạn muốn chỉnh sửa mã nguồn giao diện trong `frontend/`; bản biên dịch sẵn trong `frontend/dist` đã đi kèm kho mã nguồn).

### Cách 1: Khởi chạy hợp nhất trên 1 cổng duy nhất (Khuyên dùng)

Cài đặt thư viện Python (chỉ cần chạy lần đầu):
```powershell
pip install -r requirements.txt
```

Trên Windows, nhấp đúp tệp `start_app.bat` hoặc chạy lệnh:
```powershell
python -m uvicorn api:app --host 127.0.0.1 --port 8000
```

Mở trình duyệt tại:
- Giao diện Web App chính: `http://127.0.0.1:8000`
- Tài khoản đăng nhập mục Quản trị (`/admin`): `admin` / `edu2026`
- Tài liệu Swagger REST API: `http://127.0.0.1:8000/docs`

### Cách 2: Chế độ phát triển giao diện React (Hot-Reload ở cổng 5173)

Nếu cần chỉnh sửa mã nguồn React trong `frontend/src/`:
```powershell
# Terminal 1: Chạy Backend FastAPI
python -m uvicorn api:app --host 127.0.0.1 --port 8000 --reload

# Terminal 2: Cài đặt gói Node và bật Vite dev server
cd frontend
npm.cmd install
npm.cmd run dev
```
Sau khi chỉnh sửa giao diện xong, chạy `npm.cmd run build` trong `frontend/` để cập nhật lại bản tĩnh phục vụ trên cổng `8000`.

### Cách 3: Khởi chạy bằng Docker Compose hoặc Streamlit

```powershell
# Chạy cụm dịch vụ qua Docker Compose
docker compose up -d --build

# Hoặc chạy riêng giao diện Python Streamlit ở cổng 8501
streamlit run app.py
```

## Kiểm thử tự động

Chạy toàn bộ **224 bài kiểm thử** bao phủ tiền xử lý tiếng Việt, mô hình NLP, cơ sở dữ liệu ORM, dịch vụ xuất báo cáo và toàn bộ REST API v1-v4:

```powershell
pytest tests/ -q
```

## Trích dẫn học thuật

Nếu sử dụng bộ ngữ liệu UIT-VSFC trong nghiên cứu học thuật, vui lòng trích dẫn bài báo gốc:

```bibtex
@inproceedings{8573337,
  author={Nguyen, Kiet Van and Nguyen, Vu Duc and Nguyen, Phu X. V. and Truong, Tham T. H. and Nguyen, Ngan Luu-Thuy},
  booktitle={2018 10th International Conference on Knowledge and Systems Engineering (KSE)},
  title={UIT-VSFC: Vietnamese Students' Feedback Corpus for Sentiment Analysis},
  year={2018},
  pages={19-24},
  doi={10.1109/KSE.2018.8573337}
}
```
