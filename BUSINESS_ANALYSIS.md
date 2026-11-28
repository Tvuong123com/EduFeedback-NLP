# Báo Cáo Phân Tích Nghiệp Vụ, Mô Hình Dữ Liệu & Điểm Nghẽn Hệ Thống (BUSINESS_ANALYSIS.md)

**Dự án:** EduFeedback AI — Nền tảng Quản trị Trải nghiệm Giáo dục Thông minh (Smart Education Experience & Feedback Management System)  
**Tài liệu tham chiếu:** [ARCHITECTURE_SPEC.md](file:///D:/EduFeedback-NLP/ARCHITECTURE_SPEC.md), [FRONTEND_UIUX_SPEC.md](file:///D:/EduFeedback-NLP/FRONTEND_UIUX_SPEC.md), [TEST_PLAN_AND_MATRIX.md](file:///D:/EduFeedback-NLP/TEST_PLAN_AND_MATRIX.md), [src/schemas/models.py](file:///D:/EduFeedback-NLP/src/schemas/models.py), [src/schemas/types.ts](file:///D:/EduFeedback-NLP/src/schemas/types.ts).  
**Ngày lập báo cáo:** 22/11/2026  
**Trạng thái:** Hoàn tất Phân tích Nghiệp vụ & Sẵn sàng Chuyển giao Thực thi Phase 1  

---

## MỤC LỤC
1. [Bối Cảnh & Mục Tiêu Nghiệp Vụ Cốt Lõi](#1-bối-cảnh--mục-tiêu-nghiệp-vụ-cốt-lõi)
2. [Phân Tích 7 Luồng Nghiệp Vụ Khép Kín (Closed-Loop Business Workflows)](#2-phân-tích-7-luồng-nghiệp-vụ-khép-kín-closed-loop-business-workflows)
   - 2.1. Luồng Thu thập & Tiếp nhận Ý kiến Sinh viên (Student Voice Ingestion)
   - 2.2. Luồng Tiền xử lý NLP & Chuẩn hóa Ngôn ngữ Học đường
   - 2.3. Luồng Phân loại Đa nhiệm & Tách Mệnh đề Đa khía cạnh (Multi-aspect ABSA)
   - 2.4. Luồng Phân loại Mức độ Bức xúc & Kích hoạt Cảnh báo Khẩn cấp
   - 2.5. Luồng Động cơ Gợi ý Hành động Tự động (Action Recommendation Engine)
   - 2.6. Luồng Điều phối Phân cấp & Vòng đời Xử lý Phiếu Sự cố (Ticket Lifecycle)
   - 2.7. Luồng Báo cáo Điều hành & Đảm bảo Chất lượng Giáo dục (QA Analytics)
3. [Ma Trận Vai Trò Nghiệp Vụ & Quyền Hạn (Stakeholder & RBAC Matrix)](#3-ma-trận-vai-trò-nghiệp-vụ--quyền-hạn-stakeholder--rbac-matrix)
4. [Mô Hình Dữ Liệu Nghiệp Vụ Hiện Trạng vs Mục Tiêu (Data Model Specification)](#4-mô-hình-dữ-liệu-nghiệp-vụ-hiện-trạng-vs-mục-tiêu-data-model-specification)
   - 4.1. Khảo sát Mô hình Dữ liệu Hiện trạng (As-Is: Zero-Database In-Memory)
   - 4.2. Thiết kế Mô hình Cơ sở Dữ liệu Quan hệ Mục tiêu (To-Be: Relational Schema)
   - 4.3. Lược đồ Thực thể Quan hệ Toàn diện (Mermaid ERD)
   - 4.4. Chi tiết Bảng Dữ liệu, Kiểu Dữ liệu, Ràng buộc & Chỉ mục Hiệu năng
   - 4.5. Chiến lược Kết nối Dữ liệu Thật (Real-World Data Strategy - Cấm Mock Data)
5. [Phân Tích Chuyên Sâu 5 Điểm Nghẽn Cốt Lõi & Giải Pháp Kiến Trúc](#5-phân-tích-chuyên-sâu-5-điểm-nghẽn-cốt-lõi--giải-pháp-kiến-trúc)
   - 5.1. Điểm nghẽn 1: Kiến trúc In-memory Zero-Database & Mất Dữ liệu Phiên
   - 5.2. Điểm nghẽn 2: Giới hạn Phân loại Đơn khía cạnh vs Phản hồi Đa khía cạnh Tương phản
   - 5.3. Điểm nghẽn 3: Xử lý Lô Đồng bộ Khóa Luồng & Nguy cơ HTTP 504 Timeout
   - 5.4. Điểm nghẽn 4: Hố sâu Hành động (Action Gap) - Dán nhãn Thụ động thiếu Vòng phản hồi
   - 5.5. Điểm nghẽn 5: Thẩm mỹ Thô sơ & Trải nghiệm Người dùng Kém trên Thiết bị Di động
6. [Kế Hoạch Chuyển Giao & Lộ Trình Thực Thi Kỹ Thuật](#6-kế-hoạch-chuyển-giao--lộ-trình-thực-thi-kỹ-thuật)

---

## 1. BỐI CẢNH & MỤC TIÊU NGHIỆP VỤ CỐT LÕI

Trong các cơ sở giáo dục đại học, công tác **Đảm bảo Chất lượng (Quality Assurance - QA)** và **Khảo sát Ý kiến Sinh viên (Student Evaluation of Teaching - SET)** đóng vai trò sống còn trong việc duy trì chuẩn kiểm định và nâng cao uy tín học thuật. Mỗi kỳ học, một trường đại học tiếp nhận từ **10,000 đến hơn 100,000 ý kiến phản hồi** từ sinh viên về môn học, giảng viên và điều kiện học tập.

### Vấn đề thực tế của cách làm truyền thống:
1. **Quá tải đọc thủ công:** Cán bộ phòng ĐBCL mất hàng tuần để lọc và phân loại từng ý kiến bằng bảng tính Excel.
2. **Bỏ sót sự cố nghiêm trọng:** Các khiếu nại khẩn cấp (máy chiếu hỏng liên tục, điều hòa bốc khói, giảng viên xúc phạm sinh viên) bị vùi lấp giữa hàng nghìn phản hồi trung tính hoặc khen ngợi, chỉ được phát hiện khi kỳ học đã kết thúc.
3. **Phản hồi một chiều (Open-loop Feedback):** Sinh viên đóng góp ý kiến nhưng không bao giờ thấy sự cố được khắc phục, dẫn đến tâm lý chán nản, tỷ lệ tham gia khảo sát giảm mạnh qua từng năm.
4. **Thiếu tính định hướng hành động (Actionable Insights):** Báo cáo cuối kỳ chỉ dừng lại ở các con số thống kê tỷ lệ phần trăm chung chung, không chỉ ra được giảng viên cần điều chỉnh phương pháp sư phạm gì, hay phòng CSVC cần thay thế thiết bị nào.

### Mục tiêu nghiệp vụ của EduFeedback AI:
- Xây dựng một **Nền tảng Quản trị Trải nghiệm Giáo dục Thông minh** chuyển đổi toàn diện từ **dán nhãn dữ liệu thụ động (Passive Labeling)** sang **hỗ trợ ra quyết định & hành động khép kín (Actionable Decision-Support & Closed-loop Governance)**.
- Đảm bảo thời gian phản hồi suy luận siêu tốc (< 5ms trên CPU), hỗ trợ phân tách câu ghép đa khía cạnh, tự động phát sinh phiếu xử lý sự cố (Action Tickets) và trực quan hóa toàn cảnh trên giao diện chuẩn **Liquid Glass** cao cấp.

---

## 2. PHÂN TÍCH 7 LUỒNG NGHIỆP VỤ KHÉP KÍN (CLOSED-LOOP BUSINESS WORKFLOWS)

```mermaid
flowchart TD
    subgraph S1["1. Thu nhận Phản hồi"]
        A1["Sinh viên gửi ý kiến lẻ (Student Portal)"]
        A2["Khảo sát trực tuyến định kỳ (LMS / Form)"]
        A3["Nhập tệp khảo sát lô (.xlsx, .csv)"]
    end

    subgraph S2["2. Tiền xử lý NLP"]
        B1["Unicode NFC & Chuẩn hoá dấu mới"]
        B2["Mở rộng từ viết tắt học đường (gv, sv, csvc, ph)"]
        B3["Tách từ ghép tiếng Việt (pyvi / underthesea)"]
    end

    subgraph S3["3. Phân loại Đa nhiệm"]
        C1["Clause Splitter (Phân tách mệnh đề đối lập)"]
        C2["Dự đoán Cảm xúc: 0-Tiêu cực, 1-Trung lập, 2-Tích cực"]
        C3["Dự đoán Chủ đề: 0-GV, 1-Chương trình, 2-CSVC, 3-Khác"]
        C4["Trích xuất độ tin cậy (Confidence & Probs)"]
    end

    subgraph S4["4. Triage & Cảnh báo"]
        D1{"Cảm xúc Tiêu cực VÀ (GV hoặc CSVC)?"}
        D2["Gắn cờ is_urgent = True (Khẩn cấp)"]
        D3["Đánh giá mức ưu tiên: P1 Khẩn -> P4 Thấp"]
    end

    subgraph S5["5. Động cơ Gợi ý"]
        E1["Recommendation Engine: Pattern Matching"]
        E2["Gợi ý cải tiến sư phạm (Pedagogy) cho Giảng viên"]
        E3["Khuyến nghị kỹ thuật cho Phòng Quản trị CSVC"]
    end

    subgraph S6["6. Vòng đời Phiếu Xử lý"]
        F1["Tạo Action Ticket tự động trên Kanban Hub"]
        F2["Quy trình: Tiếp nhận -> Xác minh -> Sửa chữa -> Đóng phiếu"]
        F3["Phản hồi tiến độ cho Sinh viên (Closed-loop)"]
    end

    subgraph S7["7. Báo cáo Quản trị"]
        G1["Executive Liquid Glass KPI Dashboard"]
        G2["Phân tích xu hướng theo học kỳ & Khoa/Viện"]
        G3["Xuất báo cáo đa định dạng (Excel, PDF, CSV)"]
    end

    A1 & A2 & A3 --> B1 --> B2 --> B3
    B3 --> C1 --> C2 & C3 --> C4
    C4 --> D1
    D1 -- Có --> D2 --> D3 --> E1
    D1 -- Không --> E1
    E1 --> E2 & E3 --> F1 --> F2 --> F3
    F2 --> G1 & G2 & G3
```

### 2.1. Luồng Thu thập & Tiếp nhận Ý kiến Sinh viên (Student Voice Ingestion)
- **Đầu vào:**
  - *Ý kiến đơn lẻ:* Sinh viên nhập phản hồi trực tiếp trên Cổng ý kiến sinh viên (`/feedback`) trong suốt kỳ học.
  - *Khảo sát định kỳ:* Tải lên tệp dữ liệu tổng hợp cuối kỳ từ các hệ thống LMS (Moodle, Canvas, BlackBoard) hoặc Google Forms dạng `.csv`, `.xlsx`.
  - *API Tích hợp:* Hệ thống bên ngoài gọi trực tiếp `POST /predict` hoặc `POST /predict/batch`.
- **Nguyên tắc đạo đức & Bảo mật:**
  - Áp dụng cơ chế **ẩn danh hoàn toàn (Anonymous Ingestion)**: Hệ thống tự động loại bỏ các thông tin nhận dạng cá nhân (PII: Số điện thoại, Email, Mã số sinh viên) trước khi lưu vào kho ngữ liệu.
  - Sinh viên có thể tùy chọn gắn nhãn phản hồi với Mã học phần hoặc Khoa cụ thể để hỗ trợ định tuyến chính xác.

### 2.2. Luồng Tiền xử lý NLP & Chuẩn hóa Ngôn ngữ Học đường
- **Vấn đề ngôn ngữ sinh viên:** Sinh viên thường gõ tắt không dấu, dùng từ lóng học đường, đặt dấu thanh lộn xộn hoặc dùng bảng mã tổ hợp NFD cũ.
- **Quy trình xử lý 4 bước chuẩn mực:**
  1. *Unicode Normalization:* Chuyển đổi toàn bộ về chuẩn dựng sẵn Unicode NFC bằng `unicodedata.normalize('NFC', text)`.
  2. *Tone Normalization:* Chuẩn hóa vị trí dấu thanh tiếng Việt về chuẩn thống nhất hiện đại (VD: `hòa` -> `hoà`, `thủy` -> `thuỷ`, `hóa` -> `hoá`).
  3. *Dictionary-based Abbreviation Expansion:* Mở rộng hơn 20 cụm từ viết tắt phổ biến:
     - `gv` / `gvhd` -> `giảng viên` / `giảng viên hướng dẫn`
     - `sv` -> `sinh viên`
     - `csvc` / `cs vc` -> `cơ sở vật chất`
     - `ct` / `ctdt` -> `chương trình đào tạo`
     - `ph` -> `phòng học`
     - `ko` / `k` / `khg` / `kh` -> `không`
     - `đc` / `dc` -> `được`
  4. *Word Segmentation:* Sử dụng `pyvi.ViTokenizer` kết hợp fallback regex để nối các từ ghép tiếng Việt bằng dấu gạch dưới (`thầy_cô`, `cơ_sở_vật_chất`), giúp Vectorizer bắt trọn ý nghĩa ngữ nghĩa.

### 2.3. Luồng Phân loại Đa nhiệm & Tách Mệnh đề Đa khía cạnh (Multi-aspect ABSA)
- **Kiến trúc mô hình kép:**
  - *Pipeline Cảm xúc:* `TfidfVectorizer(ngram_range=(1,2))` + `CalibratedClassifierCV(LinearSVC(class_weight='balanced'))` -> 3 nhãn: 0 (Tiêu cực), 1 (Trung lập), 2 (Tích cực).
  - *Pipeline Chủ đề:* `TfidfVectorizer(ngram_range=(1,2))` + `CalibratedClassifierCV(LinearSVC(class_weight='balanced'))` -> 4 nhãn: 0 (Giảng viên), 1 (Chương trình), 2 (Cơ sở vật chất), 3 (Khác).
- **Tách mệnh đề đa khía cạnh (Clause Splitter):**
  - Nhận diện các liên từ đối lập và tách câu: `nhưng`, `tuy nhiên`, `song`, `mặc dù... nhưng...`, `dù... lại...`, dấu phẩy, dấu chấm phẩy.
  - Phân tích độc lập từng mệnh đề thành phần để gán nhãn cặp `(Chủ đề, Cảm xúc)` riêng biệt, giải quyết triệt để sự xung đột cảm xúc trong câu ghép.

### 2.4. Luồng Phân loại Mức độ Bức xúc & Kích hoạt Cảnh báo Khẩn cấp
- **Điều kiện kích hoạt cờ khẩn cấp (`is_urgent = True`):**
  - Cảm xúc là **Tiêu cực (0)** VÀ Chủ đề thuộc nhóm **Giảng viên (0)** hoặc **Cơ sở vật chất (2)**.
- **Phân loại cấp độ ưu tiên (Incident Triage Matrix):**
  - `P1 - Khẩn cấp (Urgent / Critical)`: Từ khóa nguy cơ cao (chập điện, cháy nổ, máy chiếu bốc mùi, xúc phạm danh dự, gian lận thi cử). SLA xử lý: **trong vòng 4 - 8 giờ**.
  - `P2 - Cao (High)`: Thiết bị phòng học hỏng (điều hòa hỏng giữa mùa nóng, máy chiếu phòng thi mờ tịt, micro rè). SLA xử lý: **trong vòng 24 giờ**.
  - `P3 - Trung bình (Medium)`: Phàn nàn về tài liệu giảng dạy, tốc độ giảng hơi nhanh, thiếu bài tập thực hành. SLA xử lý: **trong kỳ học**.
  - `P4 - Thấp (Low)`: Góp ý chung về cảnh quan, căn tin, giờ mở cửa thư viện.

### 2.5. Luồng Động cơ Gợi ý Hành động Tự động (Action Recommendation Engine)
- Hệ thống áp dụng **Bộ quy tắc tri thức kết hợp đối sánh mẫu (Pattern Matching Knowledge Engine)**:
  - **Nhóm Cơ sở vật chất:** Trích xuất tự động mã phòng học (Regex `[A-Z][0-9]{3}`) và loại thiết bị gặp sự cố (`máy chiếu`, `điều hòa`, `wifi`, `bàn ghế`). Đề xuất: *"Tạo phiếu bảo trì thiết bị [Thiết bị] tại phòng [Mã phòng], điều phối Phòng Quản trị CSVC kiểm tra trong 24h"*.
  - **Nhóm Phương pháp Sư phạm:**
    - Phàn nàn tốc độ: Đề xuất *"Dành 10 phút đầu giờ ôn tập và 10 phút cuối giờ giải đáp thắc mắc; giảm 15% số slide bài giảng"*.
    - Phàn nàn bài tập/đồ án: Đề xuất *"Công bố ma trận tiêu chí đánh giá (Rubric) chi tiết; chia đồ án thành 3 giai đoạn nộp định kỳ"*.
    - Phàn nàn tài liệu: Đề xuất *"Tải slide bài giảng lên LMS trước buổi học 24 tiếng để sinh viên chuẩn bị trước bài"*.
  - **Nhóm Chương trình Đào tạo:** Đề xuất *"Cân đối tăng thời lượng bài tập thực hành lên tối thiểu 40% tổng thời lượng môn học"*.

### 2.6. Luồng Điều phối Phân cấp & Vòng đời Xử lý Phiếu Sự cố (Ticket Lifecycle)
- **Vòng đời 5 bước của phiếu sự cố:**
  1. `NEW (Tiếp nhận)`: Phiếu được khởi tạo tự động từ phản hồi khẩn cấp hoặc tạo thủ công bởi cán bộ QA.
  2. `IN_PROGRESS (Đang xử lý)`: Phân công đơn vị chịu trách nhiệm (Phòng Quản trị CSVC hoặc Ban Chủ nhiệm Khoa), bắt đầu khắc phục.
  3. `RESOLVED (Đã giải quyết)`: Kỹ thuật viên hoàn tất sửa chữa hoặc Giảng viên xác nhận đã điều chỉnh phương pháp; ghi chú hành động cụ thể.
  4. `CLOSED (Đã đóng & Nghiệm thu)`: Cán bộ QA kiểm tra xác nhận đạt yêu cầu, đóng phiếu.
  5. `STUDENT_FEEDBACK (Đóng vòng phản hồi)`: Hệ thống gửi thông báo ẩn danh lên bảng tin: *"Phản ánh về máy chiếu phòng B102 đã được xử lý hoàn tất vào ngày DD/MM"*.

### 2.7. Luồng Báo cáo Điều hành & Đảm bảo Chất lượng Giáo dục (QA Analytics)
- Bảng điều hành toàn trường (Executive Dashboard):
  - Hiển thị các thẻ chỉ số lơ lửng **Liquid Glass KPI Cards**: Tổng số phản hồi, Tỷ số Hài lòng (NPS Giáo dục = % Tích cực - % Tiêu cực), Tỷ lệ Phản ánh khẩn cấp, Tỷ lệ Phiếu đã đóng.
  - Ma trận nhiệt (Heatmap) tương tác: Tương quan giữa Cảm xúc (Pos/Neu/Neg) và 4 Chủ đề.
  - Biểu đồ xu hướng đa kỳ học (Semester Trendlines): Theo dõi sự cải thiện của từng Khoa qua các năm học.
  - Xuất báo cáo đa định dạng: Tệp Excel đa trang tính (Full Data, Urgent Incidents, Faculty Summary), tệp CSV chuẩn UTF-8 có BOM và tệp tóm tắt quản trị PDF.

---

## 3. MA TRẬN VAI TRÒ NGHIỆP VỤ & QUYỀN HẠN (STAKEHOLDER & RBAC MATRIX)

| Vai trò Nghiệp vụ | Đối tượng Người dùng | Mục tiêu Nghiệp vụ Cốt lõi | Quyền Hạn Dữ liệu & Màn hình | SLA / Tần suất Tương tác |
| :--- | :--- | :--- | :--- | :--- |
| **Sinh viên (Student)** | Sinh viên toàn trường | Gửi phản hồi chân thực, theo dõi sự cố phòng học được khắc phục | - Gửi phản hồi đơn lẻ (`/feedback`)<br>- Xem danh mục sự cố chung đã giải quyết<br>- Không thấy dữ liệu riêng tư của người khác | Suốt học kỳ (Real-time) |
| **Giảng viên (Lecturer)** | Đội ngũ giảng dạy | Xem đánh giá môn học của mình, nhận khuyến nghị sư phạm | - Xem thống kê ẩn danh các lớp mình dạy (`/lecturers`)<br>- Nhận gợi ý cải tiến phương pháp sư phạm<br>- Cấm xem danh tính hay MSSV của sinh viên | Hàng tuần / Sau mỗi đợt khảo sát |
| **Trưởng Bộ môn / Khoa (Head of Dept / Faculty Dean)** | Ban chủ nhiệm Khoa, Trưởng ngành | Giám sát chất lượng môn học, cân đối tải trọng kiến thức, hỗ trợ GV | - Xem toàn cảnh phản hồi của Khoa (`/departments`)<br>- So sánh chỉ số giữa các môn học và học kỳ<br>- Điều phối giảng viên dự giờ và cập nhật đề cương | Hàng tháng / Giữa kỳ & Cuối kỳ |
| **Phòng Quản trị CSVC & IT (Facility Management)** | Kỹ thuật viên, cán bộ thiết bị | Tiếp nhận và xử lý sự cố thiết bị phòng học khẩn cấp | - Truy cập Trung tâm Xử lý Điểm nóng (`/incidents`)<br>- Tiếp nhận, cập nhật tiến độ và đóng Action Tickets<br>- Theo dõi SLA sửa chữa thiết bị | Hàng ngày (Phản ứng nhanh 4 - 24h) |
| **Ban Giám hiệu & Phòng ĐBCL (Executive & QA Division)** | Hiệu trưởng, Phó Hiệu trưởng, Trưởng phòng ĐBCL | Báo cáo kiểm định chất lượng toàn trường, ra quyết định chiến lược | - Toàn quyền truy cập Bảng Điều hành Toàn trường (`/dashboard`)<br>- Xem xếp hạng mức độ tín nhiệm của các đơn vị<br>- Xuất báo cáo quản trị cấp cao (`/batch`) | Báo cáo tuần / Báo cáo tổng kết kỳ học |

---

## 4. MÔ HÌNH DỮ LIỆU NGHIỆP VỤ HIỆN TRẠNG VS MỤC TIÊU (DATA MODEL SPECIFICATION)

### 4.1. Khảo sát Mô hình Dữ liệu Hiện trạng (As-Is: Zero-Database In-Memory)
- **Hiện trạng lưu trữ:**
  - Ngữ liệu huấn luyện và kiểm thử lưu rải rác trong các tệp phẳng CSV: `data/train.csv` (11,426 dòng), `data/val.csv` (1,583 dòng), `data/test.csv` (3,166 dòng).
  - Ứng dụng Streamlit (`app.py`) duy trì trạng thái dữ liệu qua `st.session_state["batch_df"]`.
- **Hạn chế nghiêm trọng của mô hình As-Is:**
  1. *Dữ liệu bốc hơi (Zero Persistence):* Mọi kết quả phân tích theo lô, dự đoán câu đơn và cảnh báo sự cố đều biến mất khi khởi động lại tiến trình server hoặc refresh trang web.
  2. *Thiếu cấu trúc thực thể giáo dục:* Không có khái niệm Khoa, Bộ môn, Giảng viên, Mã môn học hay Học kỳ trong tầng lưu trữ.
  3. *Không lưu vết quy trình xử lý:* Không thể theo dõi xem một phản ánh tiêu cực khẩn cấp đã được ai tiếp nhận và đã sửa chữa xong hay chưa.
  4. *Không hỗ trợ đa khía cạnh:* Tệp CSV chỉ chứa 3 cột: `sentence`, `sentiment`, `topic`.

### 4.2. Thiết kế Mô hình Cơ sở Dữ liệu Quan hệ Mục tiêu (To-Be: Relational Schema)
Hệ thống chuyển đổi sang mô hình quan hệ chuẩn hóa 3NF (Third Normal Form) sử dụng **SQLAlchemy ORM** và **SQLite/PostgreSQL**:
- Phân định rõ ràng giữa **Nhóm Thực thể Tổ chức Đào tạo** (`Institutions`, `Faculties`, `Departments`, `Lecturers`, `Courses`, `Semesters`, `ClassSections`).
- **Nhóm Thực thể Dữ liệu Phản hồi & Suy luận NLP** (`Feedbacks`, `FeedbackAspects`).
- **Nhóm Thực thể Điều hành & Xử lý Điểm nóng** (`ActionTickets`, `TicketLogs`).
- **Nhóm Thực thể Vận hành & Lô Dữ liệu** (`BatchJobs`, `AuditLogs`).

### 4.3. Lược đồ Thực thể Quan hệ Toàn diện (Mermaid ERD)

```mermaid
erDiagram
    FACULTY ||--o{ DEPARTMENT : "thuộc khoa"
    DEPARTMENT ||--o{ LECTURER : "công tác tại"
    DEPARTMENT ||--o{ COURSE : "quản lý môn"
    COURSE ||--o{ CLASS_SECTION : "mở lớp"
    LECTURER ||--o{ CLASS_SECTION : "giảng dạy"
    SEMESTER ||--o{ CLASS_SECTION : "học kỳ mở"
    CLASS_SECTION ||--o{ FEEDBACK : "tiếp nhận"
    FEEDBACK ||--o{ FEEDBACK_ASPECT : "phân tách khía cạnh"
    FEEDBACK ||--o| ACTION_TICKET : "phát sinh phiếu"
    ACTION_TICKET ||--o{ TICKET_LOG : "lưu vết tiến độ"
    BATCH_JOB ||--o{ FEEDBACK : "nạp từ lô"

    FACULTY {
        int id PK "Khóa chính"
        string code UK "Mã khoa (VD: FIT, FET)"
        string name "Tên khoa đầy đủ"
        string dean_name "Tên trưởng khoa"
        datetime created_at "Thời gian tạo"
    }

    DEPARTMENT {
        int id PK "Khóa chính"
        int faculty_id FK "Thuộc khoa"
        string code UK "Mã bộ môn (VD: SE, CS, IS)"
        string name "Tên bộ môn"
    }

    LECTURER {
        int id PK "Khóa chính"
        int department_id FK "Thuộc bộ môn"
        string staff_code UK "Mã giảng viên"
        string full_name "Họ và tên"
        string email "Email học thuật"
        string academic_title "Học hàm học vị (TS, ThS, PGS)"
    }

    COURSE {
        int id PK "Khóa chính"
        int department_id FK "Bộ môn phụ trách"
        string course_code UK "Mã học phần (VD: IT001)"
        string course_name "Tên học phần"
        int credits "Số tín chỉ"
    }

    SEMESTER {
        int id PK "Khóa chính"
        string semester_code UK "Mã học kỳ (VD: 2026_HK1)"
        string academic_year "Năm học (VD: 2026-2027)"
        date start_date "Ngày bắt đầu"
        date end_date "Ngày kết thúc"
    }

    CLASS_SECTION {
        int id PK "Khóa chính"
        int course_id FK "Môn học"
        int lecturer_id FK "Giảng viên"
        int semester_id FK "Học kỳ"
        string class_code UK "Mã lớp học phần (VD: IT001.N11)"
    }

    FEEDBACK {
        int id PK "Khóa chính"
        int class_section_id FK "Lớp học phần (Nullable)"
        int batch_job_id FK "Thuộc lô nạp (Nullable)"
        text raw_text "Nội dung gốc sinh viên gửi"
        text cleaned_text "Nội dung sau tiền xử lý"
        int sentiment_id "0: Tiêu cực, 1: Trung lập, 2: Tích cực"
        string sentiment_label "Nhãn cảm xúc"
        float sentiment_confidence "Độ tin cậy cảm xúc (0.0-1.0)"
        int topic_id "0: GV, 1: CT, 2: CSVC, 3: Khác"
        string topic_label "Nhãn chủ đề"
        float topic_confidence "Độ tin cậy chủ đề (0.0-1.0)"
        boolean is_urgent "Cờ khẩn cấp"
        string urgent_reason "Lý do khẩn cấp"
        boolean is_anonymous "Cờ ẩn danh"
        datetime created_at "Thời điểm gửi"
    }

    FEEDBACK_ASPECT {
        int id PK "Khóa chính"
        int feedback_id FK "Thuộc phản hồi gốc"
        string sub_clause "Mệnh đề thành phần"
        int topic_id "Chủ đề khía cạnh"
        string topic_label "Tên chủ đề"
        int sentiment_id "Cảm xúc khía cạnh"
        string sentiment_label "Tên cảm xúc"
        float confidence "Độ tin cậy"
        boolean is_urgent "Khía cạnh khẩn cấp"
        string recommended_action "Gợi ý hành động tức thì"
    }

    ACTION_TICKET {
        int id PK "Khóa chính"
        int feedback_id FK "Phản hồi phát sinh"
        string ticket_type "FACILITY / PEDAGOGY / CURRICULUM"
        string priority "LOW / MEDIUM / HIGH / URGENT"
        string status "NEW / IN_PROGRESS / RESOLVED / CLOSED"
        string assigned_department "Đơn vị được phân công"
        text issue_description "Mô tả vấn đề"
        text recommended_action "Hành động khuyến nghị"
        datetime created_at "Thời điểm tạo"
        datetime resolved_at "Thời điểm giải quyết"
    }

    TICKET_LOG {
        int id PK "Khóa chính"
        int ticket_id FK "Thuộc phiếu"
        string previous_status "Trạng thái trước"
        string new_status "Trạng thái mới"
        text note "Ghi chú tiến độ"
        string updated_by "Người cập nhật"
        datetime updated_at "Thời điểm cập nhật"
    }

    BATCH_JOB {
        int id PK "Khóa chính"
        string job_id UK "UUID phiên xử lý"
        string file_name "Tên tệp gốc tải lên"
        int total_records "Tổng số dòng"
        int processed_records "Số dòng đã xử lý"
        string status "PENDING / PROCESSING / COMPLETED / FAILED"
        string error_message "Thông báo lỗi nếu có"
        datetime created_at "Thời điểm bắt đầu"
        datetime completed_at "Thời điểm hoàn thành"
    }
```

### 4.4. Chi Tiết Bảng Dữ Liệu, Kiểu Dữ Liệu, Ràng Buộc & Chỉ Mục Hiệu Năng

#### Bảng `feedbacks` (Trung tâm lưu trữ dữ liệu phản hồi)
- `id` (INTEGER, Primary Key, Autoincrement)
- `class_section_id` (INTEGER, Foreign Key -> `class_sections.id`, Nullable, Indexed)
- `batch_job_id` (INTEGER, Foreign Key -> `batch_jobs.id`, Nullable, Indexed)
- `raw_text` (TEXT, Not Null) — Văn bản phản hồi gốc của sinh viên
- `cleaned_text` (TEXT, Not Null) — Văn bản đã qua chuẩn hóa Unicode NFC, dấu mới, mở rộng viết tắt và tách từ
- `sentiment_id` (SMALLINT, Not Null, Indexed) — Phân loại cảm xúc (0: Tiêu cực, 1: Trung lập, 2: Tích cực)
- `sentiment_label` (VARCHAR(20), Not Null)
- `sentiment_confidence` (FLOAT, Not Null) — Độ tin cậy dự đoán (0.0 đến 1.0)
- `topic_id` (SMALLINT, Not Null, Indexed) — Phân loại chủ đề (0: Giảng viên, 1: Chương trình, 2: Cơ sở vật chất, 3: Khác)
- `topic_label` (VARCHAR(30), Not Null)
- `topic_confidence` (FLOAT, Not Null) — Độ tin cậy dự đoán (0.0 đến 1.0)
- `is_urgent` (BOOLEAN, Default False, Indexed) — Cờ cảnh báo khẩn cấp
- `urgent_reason` (VARCHAR(255), Default "") — Lý do cảnh báo
- `is_anonymous` (BOOLEAN, Default True)
- `created_at` (DATETIME, Default UTC Now, Indexed)
- **Chỉ mục tổng hợp (Composite Indexes):**
  - `idx_feedback_sentiment_topic` ON `(sentiment_id, topic_id)`
  - `idx_feedback_urgent_created` ON `(is_urgent, created_at DESC)`
  - `idx_feedback_section_created` ON `(class_section_id, created_at DESC)`

#### Bảng `feedback_aspects` (Lưu trữ chi tiết phân tích đa khía cạnh)
- `id` (INTEGER, Primary Key, Autoincrement)
- `feedback_id` (INTEGER, Foreign Key -> `feedbacks.id` ON DELETE CASCADE, Indexed)
- `sub_clause` (TEXT, Not Null) — Mệnh đề câu con được tách
- `topic_id` (SMALLINT, Not Null)
- `topic_label` (VARCHAR(30), Not Null)
- `sentiment_id` (SMALLINT, Not Null)
- `sentiment_label` (VARCHAR(20), Not Null)
- `confidence` (FLOAT, Not Null)
- `is_urgent` (BOOLEAN, Default False)
- `recommended_action` (TEXT, Nullable)

#### Bảng `action_tickets` (Quản trị phiếu xử lý sự cố & hành động)
- `id` (INTEGER, Primary Key, Autoincrement)
- `feedback_id` (INTEGER, Foreign Key -> `feedbacks.id`, Nullable, Indexed)
- `ticket_type` (VARCHAR(20), Not Null) — Giá trị: `FACILITY`, `PEDAGOGY`, `CURRICULUM`
- `priority` (VARCHAR(10), Not Null, Indexed) — Giá trị: `LOW`, `MEDIUM`, `HIGH`, `URGENT`
- `status` (VARCHAR(20), Not Null, Default 'NEW', Indexed) — Giá trị: `NEW`, `IN_PROGRESS`, `RESOLVED`, `CLOSED`
- `assigned_department` (VARCHAR(100), Not Null)
- `issue_description` (TEXT, Not Null)
- `recommended_action` (TEXT, Not Null)
- `created_at` (DATETIME, Default UTC Now, Indexed)
- `resolved_at` (DATETIME, Nullable)

### 4.5. Chiến Lược Kết Nối Dữ Liệu Thật (Real-World Data Strategy - Cấm Mock Data)
Tuyệt đối tuân thủ **Rule 5 (Tính Toàn vẹn Nghiệp vụ & Cấm Mock Data)**:
1. **Khởi tạo dữ liệu gốc từ Ngữ liệu UIT-VSFC Chuẩn:**
   - Tập `data/uit_vsfc_full.csv` (16,175 dòng thực tế được dán nhãn bởi các nhà nghiên cứu IEEE KSE 2018) được sử dụng để nạp hạt giống (seed) vào cơ sở dữ liệu.
   - Các trường Khoa, Bộ môn, Môn học được xây dựng theo chuẩn thực tế của khối trường Đại học Công nghệ (Đại học Quốc gia TP.HCM).
2. **Dữ liệu Tệp Khảo sát Thực tế:**
   - Sử dụng các tệp mẫu thật `sample_feedback.csv` và `sample_feedback.xlsx` có sẵn trong dự án để kiểm thử đường ống xử lý theo lô.
3. **Xử lý Toàn vẹn Lỗi Ngoại lệ (Exception Handling):**
   - Bộ phân tích dữ liệu tự động kiểm tra tính hợp lệ của tệp (Missing columns, Empty file, Corrupted Excel sheets, Invalid UTF-8 bytes) và trả về thông báo lỗi chuẩn hóa `ApiError`, không để xảy ra crash ứng dụng hay lỗi unhandled exception.

---

## 5. PHÂN TÍCH CHUYÊN SÂU 5 ĐIỂM NGHẼN CỐT LÕI & GIẢI PHÁP KIẾN TRÚC

```mermaid
flowchart LR
    subgraph B1["Điểm nghẽn 1: Dữ liệu"]
        P1["Zero-Database In-Memory<br>Mất sạch dữ liệu khi restart"]
        S1["SQLAlchemy ORM + SQLite<br>Repository Pattern & ACID"]
    end

    subgraph B2["Điểm nghẽn 2: NLP"]
        P2["Single-aspect ép nhãn đơn<br>Xung đột câu ghép tương phản"]
        S2["Clause Splitter Module<br>Multi-aspect ABSA Heuristic"]
    end

    subgraph B3["Điểm nghẽn 3: Đồng bộ"]
        P3["Batch Ingestion trên Main Thread<br>Treo UI & HTTP 504 Timeout"]
        S3["Async Background Worker<br>Chunking & Real-time Progress"]
    end

    subgraph B4["Điểm nghẽn 4: Nghiệp vụ"]
        P4["Hố sâu hành động (Action Gap)<br>Dán nhãn xong bỏ quên sự cố"]
        S4["Action Recommendation Engine<br>& Kanban Ticket Lifecycle"]
    end

    subgraph B5["Điểm nghẽn 5: UI/UX"]
        P5["Giao diện phẳng, thô sơ<br>Tương phản kém, vỡ mobile"]
        S5["Liquid Glass Design System<br>WCAG AA >= 4.5:1, Touch >= 44px"]
    end

    P1 -.->|Giải pháp| S1
    P2 -.->|Giải pháp| S2
    P3 -.->|Giải pháp| S3
    P4 -.->|Giải pháp| S4
    P5 -.->|Giải pháp| S5
```

### 5.1. Điểm nghẽn 1: Kiến trúc In-memory Zero-Database & Mất Dữ liệu Phiên
- **Hiện trạng & Triệu chứng:**
  - Toàn bộ kết quả phân tích trong `app.py` được lưu vào bộ nhớ RAM (`st.session_state["batch_df"]`).
  - Khi quản trị viên tắt trình duyệt, server khởi động lại hoặc có phiên người dùng mới, toàn bộ dữ liệu phân tích trước đó bị xóa sạch.
  - Ban Giám hiệu không thể theo dõi sự tiến bộ về mức độ hài lòng của sinh viên qua các học kỳ khác nhau.
- **Tác động nghiệp vụ:**
  - Mất tính liên tục của dữ liệu (Context Continuity Gap).
  - Không thể thực hiện kiểm định chất lượng giáo dục theo chu kỳ nhiều năm.
- **Giải pháp kiến trúc:**
  - Bổ sung tầng **Persistence Layer** trong thư mục `src/db/`:
    - `src/db/models.py`: Khai báo toàn bộ 10 mô hình thực thể bằng SQLAlchemy Declarative Base.
    - `src/db/session.py`: Quản lý kết nối Database Engine, Connection Pooling và Session Factory.
    - `src/db/repository.py`: Triển khai Repository Pattern cung cấp các phương thức CRUD chuẩn, đóng gói các câu truy vấn phức tạp (Aggregation, Filtering by Faculty/Semester, Trend calculation).

### 5.2. Điểm nghẽn 2: Giới hạn Phân loại Đơn khía cạnh vs Phản hồi Đa khía cạnh Tương phản
- **Hiện trạng & Triệu chứng:**
  - Bộ ngữ liệu chuẩn UIT-VSFC gốc chỉ gán duy nhất 1 nhãn Cảm xúc và 1 nhãn Chủ đề cho mỗi dòng phản hồi.
  - Sinh viên thường xuyên viết câu phức hợp tương phản:
    *Ví dụ thực tế:* *"Thầy giảng bài rất nhiệt tình dễ hiểu nhưng máy chiếu phòng B102 hỏng suốt tuần không ai sửa."*
  - Mô hình hiện tại bị ép buộc phải chọn 1 nhãn:
    - Nếu đoán **Tích cực - Giảng viên**: Sự cố máy chiếu phòng B102 bị bỏ qua hoàn toàn, cờ `is_urgent` không được bật!
    - Nếu đoán **Tiêu cực - Cơ sở vật chất**: Giảng viên bị tính 1 điểm tiêu cực oan uổng!
- **Tác động nghiệp vụ:**
  - Bỏ sót các sự cố kỹ thuật nghiêm trọng.
  - Đánh giá sai lệch uy tín và năng lực giảng dạy của đội ngũ giảng viên.
- **Giải pháp kiến trúc:**
  - Xây dựng mô-đun **Clause Splitter (Tách mệnh đề đa khía cạnh)** trong `src/preprocess.py`:
    - Sử dụng các biểu thức chính quy và từ điển liên từ tiếng Việt (`nhưng`, `tuy nhiên`, `song`, `mặc dù... nhưng...`, `dù... lại...`) để chia câu gốc thành danh sách các mệnh đề con độc lập.
    - Đưa từng mệnh đề con qua pipeline suy luận kép để thu được kết quả chi tiết từng khía cạnh:
      * Mệnh đề 1: *"Thầy giảng bài rất nhiệt tình dễ hiểu"* -> Chủ đề: **Giảng viên**, Cảm xúc: **Tích cực**, Conf: **0.96**.
      * Mệnh đề 2: *"máy chiếu phòng B102 hỏng suốt tuần không ai sửa"* -> Chủ đề: **Cơ sở vật chất**, Cảm xúc: **Tiêu cực**, Conf: **0.94**, **Urgent: True**!
    - Tổng hợp kết quả thành cấu trúc chuẩn `MultiAspectFeedbackResponse`.

### 5.3. Điểm nghẽn 3: Xử lý Lô Đồng bộ Khóa Luồng & Nguy cơ HTTP 504 Timeout
- **Hiện trạng & Triệu chứng:**
  - Endpoint `POST /predict/batch` và hàm `predict_dataframe` trong `app.py` hiện tại chạy vòng lặp tuần tự (`for text in df[...]`) ngay trong luồng thực thi chính (Main Request Thread).
  - Với tệp khảo sát 5,000 - 20,000 dòng phản hồi, thời gian xử lý kéo dài 15 - 60 giây.
  - Trình duyệt và Proxy máy chủ (Nginx/Cloudflare) thường có timeout mặc định 30 giây -> Gây lỗi **HTTP 504 Gateway Timeout**.
  - Giao diện Streamlit bị đơ cứng (Frozen UI), người dùng tưởng hệ thống hỏng nên liên tục bấm F5, làm gia tăng tải trọng ảo lên CPU.
- **Tác động nghiệp vụ:**
  - Trải nghiệm người dùng cực kỳ tồi tệ khi nạp dữ liệu kỳ học.
  - Nguy cơ sập máy chủ do các request trùng lặp dồn toa.
- **Giải pháp kiến trúc:**
  - Triển khai **Xử lý Lô Bất đồng bộ (Asynchronous Chunked Batch Processing)**:
    - Tiếp nhận file qua endpoint `POST /api/batch/upload`, xác thực định dạng và lưu vào bảng `batch_jobs` với trạng thái `PENDING`.
    - Đẩy công việc vào FastAPI `BackgroundTasks` hoặc hàng đợi nội bộ, chia nhỏ file thành các chunk 100 dòng.
    - Cập nhật tiến độ xử lý vào trường `processed_records` trong bảng `batch_jobs`.
    - Trả về ngay lập tức cho client mã `job_id` (HTTP 202 Accepted).
    - Client theo dõi tiến độ qua endpoint `GET /api/batch/status/{job_id}` với thanh tiến trình mượt mà (0% -> 100%).

### 5.4. Điểm nghẽn 4: Hố sâu Hành động (Action Gap) - Dán nhãn Thụ động thiếu Vòng phản hồi
- **Hiện trạng & Triệu chứng:**
  - Các hệ thống NLP giáo dục hiện nay chỉ hoạt động như một công cụ phân tích tĩnh: tạo ra biểu đồ tròn và bảng danh sách.
  - Không có cơ chế kết nối từ kết quả phân tích sang hành động khắc phục cụ thể: ai là người chịu trách nhiệm, hành động cần làm là gì, thời hạn hoàn thành khi nào.
- **Tác động nghiệp vụ:**
  - Sinh viên phản ánh nhưng vấn đề không bao giờ được giải quyết ("phản hồi rơi vào hố đen").
  - Kỳ sau sinh viên lại phàn nàn đúng những vấn đề của kỳ trước.
- **Giải pháp kiến trúc:**
  - Tích hợp **Động cơ Gợi ý Hành động Tự động (Action Recommendation Engine)** và **Hệ thống Quản trị Phiếu Kanban (Action Ticket System)**:
    - Khi phát hiện cờ `is_urgent`, hệ thống tự động sinh bản ghi trong bảng `action_tickets`.
    - Động cơ phân tích ngữ cảnh để điền sẵn trường `recommended_action` (Khuyến nghị hành động kỹ thuật hoặc gợi ý sư phạm).
    - Cung cấp giao diện Kanban theo dõi tiến độ (`Tiếp nhận` -> `Đang xử lý` -> `Đã giải quyết` -> `Đã đóng`).
    - Gửi thông báo công khai khi sự cố đã khắc phục xong để đóng vòng phản hồi với sinh viên.

### 5.5. Điểm nghẽn 5: Thẩm mỹ Thô sơ & Trải nghiệm Người dùng Kém trên Thiết bị Di động
- **Hiện trạng & Triệu chứng:**
  - Giao diện `app.py` hiện tại sử dụng các thẻ `st.metric` mặc định, nền phẳng màu xám nhạt (`#F8FAFC`), bảng màu chưa có chiều sâu.
  - Độ tương phản chữ ở một số vị trí chưa đạt chuẩn WCAG AA.
  - Kích thước các nút bấm trên màn hình cảm ứng di động còn nhỏ hơn 40px, gây khó khăn cho sinh viên khi gửi phản hồi bằng smartphone.
- **Tác động nghiệp vụ:**
  - Thiếu tính chuyên nghiệp của một sản phẩm công nghệ EdTech cao cấp.
  - Tỷ lệ sinh viên bỏ dở khảo sát trên điện thoại di động cao.
- **Giải pháp kiến trúc:**
  - Triển khai toàn diện bộ **Liquid Glass Design System** theo tiêu chuẩn [FRONTEND_UIUX_SPEC.md](file:///D:/EduFeedback-NLP/FRONTEND_UIUX_SPEC.md) và skill `ui-ux-pro-max`:
    - Vật liệu kính lỏng quang học đa tầng (`backdrop-filter: blur(18px) saturate(180%)`).
    - Viền phát sáng neon tương tác (`rgba(6, 182, 212, 0.45)`).
    - Độ tương phản văn bản đạt WCAG AA: chữ chính Slate 50 (`#F8FAFC`) đạt tỷ lệ tương phản **14.2:1** trên nền tối; chữ phụ Slate 400 (`#94A3B8`) đạt **5.6:1**.
    - Kích thước mục tiêu chạm (Touch Target) tối thiểu **>= 44x44px** trên toàn bộ các nút bấm và ô chọn.
    - Thiết kế giao diện tương thích hoàn hảo (Fully Responsive) trên cả màn hình Desktop và Mobile Viewport.

---

## 6. KẾ HOẠCH CHUYỂN GIAO & LỘ TRÌNH THỰC THI KỸ THUẬT

Căn cứ vào kết quả phân tích nghiệp vụ, mô hình dữ liệu và các điểm nghẽn nêu trên, lộ trình thực thi các Phase tiếp theo được xác định như sau:

| Giai đoạn | Mục tiêu Kỹ thuật Trọng tâm | Sản phẩm Bàn giao (Deliverables) | Tiêu chí Nghiệm thu (DoD) |
| :--- | :--- | :--- | :--- |
| **Phase 1** | Xây dựng Nền tảng Cơ sở Dữ liệu & Liquid Glass CSS | - `src/db/models.py` (10 SQLAlchemy models)<br>- `src/db/session.py`<br>- `src/db/repository.py`<br>- `src/static/liquid_glass.css`<br>- `tests/test_db.py` | - 100% Unit tests DB pass.<br>- Khởi tạo SQLite DB tự động và seed dữ liệu UIT-VSFC chuẩn.<br>- CSS đạt chuẩn WCAG AA và touch target >= 44px. |
| **Phase 2** | Nâng cấp AI Inference Đa khía cạnh, Gợi ý Hành động & REST API | - `src/preprocess.py` (bổ sung Clause Splitter)<br>- `src/recommendation.py` (Action Engine)<br>- `api.py` (mở rộng endpoints Tickets, Multi-aspect, Batch)<br>- `tests/test_api.py` mở rộng | - Phân tách câu ghép chuẩn xác.<br>- API phản hồi đúng schema Pydantic.<br>- Tất cả các endpoints mới đều có test tự động đạt 100%. |
| **Phase 3** | Nâng cấp Giao diện Web Liquid Glass 6 Phân hệ | - `app.py` tái cấu trúc theo Liquid Glass<br>- Bảng điều hành Kanban xử lý sự cố<br>- Heatmap Plotly Glass tương tác<br>- Cổng hồ sơ giảng viên & gợi ý sư phạm | - Giao diện hiển thị lộng lẫy, không vỡ layout.<br>- 0 lỗi console/page error.<br>- Trải nghiệm mượt mà trên cả Desktop & Mobile. |
| **Phase 4** | Kiểm thử Hồi quy Toàn diện, Đóng gói Docker & Bàn giao | - Toàn bộ Regression Test Suite<br>- `Dockerfile` đa tầng tối ưu CPU<br>- Tài liệu hướng dẫn triển khai `README.md` | - `pytest tests/` pass 100%.<br>- Docker build sạch, chạy đồng thời API (8000) và Web (8501).<br>- Hoàn tất bàn giao kỹ thuật theo Rule 8. |

---

*Báo cáo được hoàn thành và bảo chứng bởi Lead System Architect & Business Analyst Agent — EduFeedback AI Team.*
