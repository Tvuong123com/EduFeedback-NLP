# Kế hoạch & Ma trận Kiểm thử Toàn diện: EduFeedback AI (TEST_PLAN_AND_MATRIX.md)

Tài liệu kế hoạch, chiến lược và ma trận kiểm thử chất lượng (Quality Gate) cho toàn bộ hệ thống **EduFeedback AI**. Tuân thủ nghiêm ngặt **Rule 5 (Bảo toàn Tính năng & Dữ liệu Thật)**, **Rule 9 (Kiểm thử Chạy thật & DoD)** và tiêu chuẩn **`code-reviewer`**.

---

## 1. MỤC TIÊU & CÁC CỔNG KIỂM SOÁT CHẤT LƯỢNG (QUALITY GATES)

Mọi thay đổi mã nguồn trong dự án EduFeedback AI đều phải vượt qua 4 cổng kiểm soát chất lượng nghiêm ngặt trước khi được phép sáp nhập hoặc triển khai:

1. **Gate 1 - Bảo toàn Tính năng Kế thừa (Baseline Feature Preservation):**
   - 100% trong số **64 kiểm thử tự động hiện hữu** (`pytest tests/`) phải chạy qua sạch sẽ (**Pass 64/64**).
   - Tuyệt đối không làm thay đổi hay suy giảm độ chính xác của hai mô hình học máy UIT-VSFC (Sentiment Accuracy >= 89%, Topic Accuracy >= 86%).
2. **Gate 2 - Toàn vẹn Dữ liệu Thật (Real Data & Schema Integrity - Rule 5):**
   - Không sử dụng dữ liệu giả (mock/stub) cho các luồng nghiệp vụ cốt lõi. Toàn bộ dữ liệu phải được lưu trữ và truy vấn qua SQLAlchemy ORM / SQLite thực tế.
   - Các bảng phân cấp giáo dục (`Faculties`, `Lecturers`, `Courses`, `Feedbacks`, `ActionTickets`) phải đảm bảo toàn vẹn khóa ngoại (Foreign Key Constraints) và tính nguyên tử của giao dịch (ACID).
3. **Gate 3 - Chuẩn hóa API & Xử lý Ngoại lệ (API Safety & Error Normalization):**
   - Kiểm tra định dạng đầu vào chặt chẽ qua Pydantic v2 schemas.
   - Bắt giữ và chuẩn hóa 100% các ngoại lệ (Exception Handling): File hỏng, thiếu cột bắt buộc, chuỗi rỗng, vượt quá giới hạn ký tự, không làm gián đoạn máy chủ.
4. **Gate 4 - Khả năng Hiển thị & Không Lỗi Runtime (Visual & Runtime Verification):**
   - Ứng dụng Web Streamlit khởi chạy ổn định, không có lỗi ngoại lệ Python trên Console hay giao diện người dùng.
   - Các hiệu ứng Liquid Glass hiển thị sắc nét trên cả màn hình máy tính (Desktop) và thiết bị di động (Mobile).

---

## 2. MA TRẬN PHÂN LOẠI & ĐỘ BAO PHỦ KIỂM THỬ (TEST MATRIX)

| Tầng Kiểm thử | Phạm vi Kiểm tra | Tệp Kiểm thử Thực tế | Tiêu chí Đạt (Pass Criteria) |
| :--- | :--- | :--- | :--- |
| **Tiền xử lý NLP** | Chuẩn hóa Unicode NFC, dấu thanh mới, từ viết tắt sinh viên, tách từ | `tests/test_preprocess.py` | 44/44 tests passed, chuỗi Unicode đồng nhất |
| **Đa khía cạnh (ABSA)** | Bộ tách mệnh đề câu ghép dựa trên liên từ (`Clause Splitter`) | `tests/test_clause_splitter.py` | Tách chính xác các câu phức chứa "nhưng", "tuy nhiên", "mặc dù" |
| **Khuyến nghị Hành động** | Động cơ đề xuất cải tiến sư phạm & bảo trì CSVC | `tests/test_recommendation.py` | Ánh xạ chính xác nguyên nhân phàn nàn sang giải pháp thực tế |
| **Cơ sở Dữ liệu ORM** | Khởi tạo bảng, thêm, sửa, xóa, truy vấn phân cấp và tính bền vững | `tests/test_database.py` | SQLite tạo bảng sạch, cascade delete đúng quy tắc, transaction an toàn |
| **Inference Engine** | Pipeline nạp mô hình `.joblib`, dự đoán đơn lẻ, dự đoán DataFrame theo lô | `tests/test_pipeline.py` | 10/10 tests passed, phân phối xác suất đầy đủ, tính toán `is_urgent` đúng |
| **REST API Microservice** | 8 Endpoints cũ + Các endpoints mở rộng (`/predict/multi-aspect`, `/api/tickets`, v.v.) | `tests/test_api.py` | 100% status code chính xác (200, 201, 422), schema Pydantic hợp lệ |
| **Xử lý Tệp Lô (Batch)** | Nạp tệp Excel đa sheet, tệp CSV lớn, background task tiến độ | `tests/test_batch_processing.py` | Phân tích file 1,000 dòng < 1.5s, xuất file Excel đủ 4 sheets chuẩn |
| **Giao diện Liquid Glass** | Độ phản hồi của Streamlit UI, các khối thẻ kính mờ, bộ chọn phân cấp | Kiểm thử chạy thật (Manual/Playwright) | Giao diện hiển thị mượt mà, độ tương phản text >= 4.5:1, touch target >= 44px |

---

## 3. DANH MỤC CA KIỂM THỬ CHI TIẾT (DETAILED TEST CASES)

### 3.1. Nhóm Kiểm thử Đa khía cạnh & Tách Mệnh đề (Clause Splitter)
- **TC-NLP-01 (Câu đơn một vế):**
  - *Đầu vào:* `"Thầy dạy rất tận tâm và dễ hiểu."`
  - *Kỳ vọng:* Trả về 1 mệnh đề duy nhất: `[{"text": "Thầy dạy rất tận tâm và dễ hiểu.", "topic": "Giảng viên", "sentiment": "Tích cực"}]`.
- **TC-NLP-02 (Câu ghép hai vế tương phản):**
  - *Đầu vào:* `"Thầy giảng rất hay nhưng máy chiếu phòng B201 quá mờ không thấy chữ."`
  - *Kỳ vọng:* Trả về 2 mệnh đề:
    - Vế 1: `"Thầy giảng rất hay"` -> Topic: Giảng viên, Sentiment: Tích cực.
    - Vế 2: `"máy chiếu phòng B201 quá mờ không thấy chữ"` -> Topic: Cơ sở vật chất, Sentiment: Tiêu cực, `is_urgent: true`.
- **TC-NLP-03 (Câu phức ba vế có nhiều liên từ):**
  - *Đầu vào:* `"Giáo trình viết khá chi tiết, tuy nhiên bài tập lớn quá nặng và phòng máy C104 thường xuyên mất mạng."`
  - *Kỳ vọng:* Tách thành 3 mệnh đề độc lập với nhãn cảm xúc và chủ đề riêng biệt.

### 3.2. Nhóm Kiểm thử Động cơ Khuyến nghị Hành động (Action Engine)
- **TC-REC-01 (Sự cố Máy chiếu CSVC):**
  - *Đầu vào:* Phản hồi tiêu cực chứa từ khóa `"máy chiếu mờ"`, vị trí `"phòng H302"`.
  - *Kỳ vọng:* Đề xuất hành động kỹ thuật bảo trì máy chiếu, tự động gán đơn vị xử lý là `"Phòng Quản trị Thiết bị"`, mức ưu tiên `"HIGH"`.
- **TC-REC-02 (Cải tiến Phương pháp Sư phạm Giảng viên):**
  - *Đầu vào:* Phản hồi tiêu cực về `"thầy nói nhanh quá không chép kịp bài"`.
  - *Kỳ vọng:* Gợi ý sư phạm: Điều chỉnh nhịp độ bài giảng, tóm tắt các điểm chốt cuối mỗi tiết học, cung cấp slide tóm tắt trước buổi học.
- **TC-REC-03 (Chương trình Đào tạo Quá tải):**
  - *Đầu vào:* Phản hồi tiêu cực về `"đề tài đồ án quá nặng so với số tín chỉ"`.
  - *Kỳ vọng:* Gợi ý rà soát khung khối lượng học tập, chia nhỏ đồ án thành các giai đoạn đánh giá từng phần.

### 3.3. Nhóm Kiểm thử Cơ sở Dữ liệu & Tính Toàn vẹn (Database Layer)
- **TC-DB-01 (Tạo Cấu trúc Bảng):**
  - *Kỳ vọng:* Toàn bộ các bảng `faculties`, `departments`, `lecturers`, `courses`, `class_sections`, `feedbacks`, `feedback_aspects`, `action_tickets`, `ticket_logs` được tạo đầy đủ với khóa chính, khóa ngoại.
- **TC-DB-02 (Ràng buộc Khóa ngoại & Cascade):**
  - *Kỳ vọng:* Khi xóa một bản ghi `feedback`, toàn bộ các `feedback_aspects` phụ thuộc phải được xóa tự động mà không gây lỗi mồ côi (Orphan records).
- **TC-DB-03 (Tính Bền vững Dữ liệu):**
  - *Kỳ vọng:* Dữ liệu phản hồi và phiếu sự cố lưu trong `data/edufeedback.db` vẫn tồn tại nguyên vẹn sau khi máy chủ FastAPI khởi động lại.

### 3.4. Nhóm Kiểm thử API & Xử lý Ngoại lệ
- **TC-API-01 (Validation Chuỗi Rỗng):**
  - *Request:* `POST /predict` với payload `{ "text": "   " }`.
  - *Kỳ vọng:* HTTP `422 Unprocessable Entity` với cấu trúc lỗi chuẩn hóa `VALIDATION_ERROR`.
- **TC-API-02 (Batch File Upload Hợp lệ):**
  - *Request:* `POST /api/batch/upload` đính kèm file `sample_feedback.xlsx`.
  - *Kỳ vọng:* HTTP `200 OK`, trả về `job_id` và trạng thái `processing`, sau đó hoàn thành với đầy đủ nhãn dự đoán.
- **TC-API-03 (Tạo và Cập nhật Phiếu Sự cố):**
  - *Request:* `POST /api/tickets` -> `PATCH /api/tickets/{id}`.
  - *Kỳ vọng:* Chuyển đổi trạng thái vé từ `NEW` -> `IN_PROGRESS` -> `RESOLVED` và ghi nhận nhật ký vào `ticket_logs`.

---

## 4. CHỈ TIÊU HIỆU NĂNG & BENCHMARK TRÊN CPU (PERFORMANCE GOALS)

| Chỉ số Hiệu năng | Mục tiêu Kỳ vọng (Target) | Phương pháp Đo lường |
| :--- | :--- | :--- |
| **Độ trễ Suy luận Câu đơn** | `< 10ms` (Thực tế đạt `< 5ms`) | Đo thời gian thực thi `predict_single()` trên CPU i5/Ryzen 5 |
| **Tốc độ Xử lý Lô (Batch)** | `> 2,000 dòng/giây` | Đo thời gian chạy `predict_dataframe()` trên file 10,000 dòng |
| **Thời gian Khởi động Dịch vụ** | `< 2.5 giây` | Đo thời gian khởi động FastAPI Microservice từ trạng thái nguội |
| **Dung lượng Bộ nhớ RAM** | `< 300MB` khi nạp cả 2 mô hình | Đo mức tiêu thụ RAM tiến trình Python |
| **Độ Phản hồi Giao diện Streamlit** | `< 150ms` khi tương tác widget | Đo thời gian render lại giao diện trên trình duyệt |

---

## 5. QUY TRÌNH HỒI QUY & BÀN GIAO (REGRESSION PROTOCOL)

Trước khi đánh dấu hoàn thành bất kỳ Phase nào:
```powershell
# 1. Chạy toàn bộ test suite
pytest -v tests/

# 2. Kiểm tra type và cú pháp sạch
python -m py_compile app.py api.py

# 3. Xác minh ứng dụng hoạt động thực tế
# Đảm bảo không có lỗi traceback nào xuất hiện trên console
```
