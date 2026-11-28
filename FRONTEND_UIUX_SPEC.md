# Đặc tả Giao diện & Trải nghiệm Người dùng: Liquid Glass (FRONTEND_UIUX_SPEC.md)

Tài liệu đặc tả toàn diện về Ngôn ngữ Thiết kế **Liquid Glass**, Danh mục 6 Phân hệ Màn hình Nghiệp vụ, Bảng Design Tokens, Sơ đồ Tương tác và Tiêu chuẩn Khả dụng (WCAG AA) cho nền tảng **EduFeedback AI**. Tuân thủ nghiêm ngặt **Rule 4 (UI/UX Excellence & Preservation)** và bộ quy chuẩn **`ui-ux-pro-max`**.

---

## 1. TRIẾT LÝ THIẾT KẾ: LIQUID GLASS (FLUID GLASSERA)

EduFeedback AI là nền tảng quản trị trải nghiệm giáo dục thế hệ mới, đòi hỏi phong cách thị giác chuyên nghiệp, hiện đại, thanh thoát nhưng vẫn đảm bảo sự tập trung cao độ vào dữ liệu (Data-Dense & Noise-Free).

### 1.1. Các Trụ Cột Thiết Kế
1. **Kính Lỏng Đa Tầng (Multi-layered Frosted Glass):**
   - Các khối dữ liệu sử dụng nền kính mờ bán trong suốt kết hợp bộ lọc làm mờ phông nền sâu (`backdrop-filter: blur(18px) saturate(180%)`).
   - Đảm bảo chiều sâu không gian (Z-index layering), tách biệt rõ ràng giữa phông nền, lớp điều hướng và các thẻ nội dung nổi.
2. **Viền Phát Sáng Lân Tinh (Liquid Glow & Neon Borders):**
   - Viền thẻ sử dụng dải màu gradient mờ tinh tế (`1px solid rgba(255, 255, 255, 0.12)`).
   - Tương tác hover kích hoạt hiệu ứng phát sáng neon xanh ngọc (Cyan `#06B6D4`) hoặc chàm ánh tím (Indigo `#6366F1`) mượt mà (`transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1)`).
3. **Tiêu Chuẩn Tiếp Cận Vượt Trội (Accessibility WCAG AA Standard):**
   - **Tỷ lệ tương phản chữ/nền:** Tuyệt đối duy trì `>= 4.5:1` cho văn bản thông thường và `>= 3:1` cho văn bản lớn/tiêu đề.
   - **Kích thước mục tiêu chạm (Touch Target):** Tối thiểu `44x44px` cho toàn bộ nút bấm, bộ chọn và thanh điều hướng trên thiết bị cảm ứng.
   - **Trạng thái tương tác hoàn chỉnh:** Mọi thành phần đều có đủ 5 trạng thái: `default`, `hover`, `focus-visible`, `active`, `disabled`.

---

## 2. BẢNG DESIGN TOKENS QUY CHUẨN (DESIGN SYSTEM TOKENS)

### 2.1. Bảng Màu Ngữ Nghĩa (Semantic Color Palette)

| Token | Tên Biến | Giá trị Hex / RGBA | Vai trò & Ứng dụng |
| :--- | :--- | :--- | :--- |
| **Canvas Background** | `--bg-canvas` | `#0B0F19` (Deep Obsidian) | Nền chính của toàn bộ ứng dụng |
| **Glass Background Deep** | `--bg-glass-deep` | `rgba(15, 23, 42, 0.75)` | Thẻ dữ liệu, Sidebar và Khối chứa lớn |
| **Glass Background Floating**| `--bg-glass-card` | `rgba(30, 41, 59, 0.60)` | KPI Cards, Bảng điều khiển, Hộp thoại |
| **Glass Border Base** | `--border-glass` | `rgba(255, 255, 255, 0.12)` | Viền mặc định ngăn cách các khối kính |
| **Glass Border Glow** | `--border-glow` | `rgba(6, 182, 212, 0.45)` | Viền phát sáng khi hover / focus |
| **Accent Primary** | `--accent-primary` | `#06B6D4` (Electric Cyan) | Nút hành động chính, Điểm sáng biểu đồ |
| **Accent Secondary**| `--accent-secondary`| `#6366F1` (Neon Indigo) | Nhãn danh mục, Thẻ học phần |
| **Sentiment Positive**| `--sentiment-pos` | `#10B981` (Emerald Green) | Nhãn Tích cực, Tỷ lệ Hài lòng cao |
| **Sentiment Neutral** | `--sentiment-neu` | `#F59E0B` (Amber Gold) | Nhãn Trung lập, Nhận xét trung tính |
| **Sentiment Negative**| `--sentiment-neg` | `#EF4444` (Vibrant Coral) | Nhãn Tiêu cực, Phản ánh bức xúc |
| **Urgent Hotspot** | `--urgent-pulse` | `#DC2626` (Crimson Pulse) | Cảnh báo sự cố CSVC, Điểm nóng sư phạm |
| **Text High Contrast**| `--text-high` | `#F8FAFC` (Slate 50) | Tiêu đề, Số liệu KPI (Tương phản ~16:1) |
| **Text Medium Contrast**|`--text-med` | `#94A3B8` (Slate 400) | Nhãn phụ, Mô tả, Timestamp (>= 5.2:1) |
| **Text Disabled** | `--text-disabled` | `#64748B` (Slate 500) | Trạng thái không khả dụng |

### 2.2. Quy Chuẩn Không Gian & Bo Góc (Spacing & Elevation)

- **Bo góc (Border Radius):**
  - Thẻ KPI, Card nhỏ: `12px` (`rounded-xl`).
  - Khối chứa lớn, Bảng điều khiển: `18px` (`rounded-2xl`).
  - Hộp nhập liệu, Dropdown, Nút bấm: `10px` (`rounded-lg`).
  - Huy hiệu (Pills / Badges): `9999px` (`rounded-full`).
- **Hiệu ứng Đổ bóng Kính (Glass Elevation Shadows):**
  - `shadow-glass`: `0 8px 32px 0 rgba(0, 0, 0, 0.37)`.
  - `shadow-glow-cyan`: `0 0 20px rgba(6, 182, 212, 0.25)`.
  - `shadow-glow-crimson`: `0 0 24px rgba(239, 68, 68, 0.35)`.

---

## 3. DANH MỤC 6 PHÂN HỆ MÀN HÌNH NGHIỆP VỤ (DOMAIN SCREEN INVENTORY & WIREFRAMES)

```mermaid
flowchart LR
    Portal["1. Cổng Sinh viên<br>(/feedback)"] --> Core["Hệ Thống Phân Tích<br>EduFeedback AI"]
    Core --> Dash["2. Bảng Toàn trường<br>(/dashboard)"]
    Core --> Dept["3. Khoa & Môn học<br>(/departments)"]
    Core --> Lect["4. Hồ sơ Giảng viên<br>(/lecturers)"]
    Core --> Hub["5. Xử lý Sự cố CSVC<br>(/incidents)"]
    Core --> Batch["6. Xử lý Lô & Xuất File<br>(/batch)"]
```

### 3.1. Phân hệ 1: Cổng Sinh viên & Đóng góp Ý kiến (`/feedback`)
- **Mục tiêu:** Tiếp nhận phản hồi của người học với giao diện trực quan, không gây áp lực và cho phép ẩn danh hoàn toàn.
- **Bố cục chính:**
  - Header: Thẻ kính hiển thị slogan *"Lắng nghe tiếng nói người học — Nâng tầm trải nghiệm giáo dục"*.
  - Bộ chọn phân cấp: `Khoa` -> `Học phần` -> `Giảng viên phụ trách` (Hỗ trợ tìm kiếm nhanh).
  - Vùng nhập liệu phản hồi: Hộp văn bản kính mờ lớn, tự động giãn dòng, giới hạn 5,000 ký tự.
  - Phân tích tức thì (Real-time Preview Card): Khi sinh viên gõ văn bản, hệ thống hiển thị phân phối xác suất cảm xúc, nhận diện chủ đề và phát hiện câu ghép đa khía cạnh (Multi-aspect preview).
  - Tùy chọn ẩn danh: Checkbox kính lỏng *"Đóng góp ẩn danh hoàn toàn (Không lưu thông tin tài khoản)"*.

### 3.2. Phân hệ 2: Bảng Điều hành Toàn trường & Đảm bảo Chất lượng (`/dashboard`)
- **Mục tiêu:** Cung cấp bức tranh toàn cảnh cho Ban Giám hiệu và Phòng Đảm bảo Chất lượng Giáo dục.
- **Bố cục chính:**
  - Dải 4 Thẻ KPI Lơ lửng (Floating Glass KPI Cards):
    1. *Tổng lượt phản hồi:* Con số lớn phát sáng + Xu hướng so với kỳ trước.
    2. *Chỉ số Hài lòng Giáo dục (Edu-NPS):* Tỷ lệ Tích cực trừ Tiêu cực (Màu xanh neon).
    3. *Tỷ lệ Phàn nàn Khẩn cấp:* Số lượng và % phản hồi cần can thiệp tức thì (Màu đỏ neon).
    4. *Tỷ trọng Phân bổ Chủ đề:* Mini sparkline biểu diễn 4 chủ đề.
  - Biểu đồ nhiệt Cảm xúc x Chủ đề (Plotly Glass Heatmap): Ma trận 2 chiều trực quan hóa điểm nóng bức xúc của người học.
  - Xu hướng Cảm xúc theo Học kỳ (Semester Trendlines): Biểu đồ diện tích mềm mại đa tầng.
  - Bảng Xếp hạng Mức độ Hài lòng theo Khoa/Viện.

### 3.3. Phân hệ 3: Cổng Phân tích Chi tiết Khoa & Môn học (`/departments`)
- **Mục tiêu:** Phục vụ Trưởng khoa và Trưởng bộ môn rà soát chương trình đào tạo và điều phối tài nguyên.
- **Bố cục chính:**
  - Cây phân cấp Khoa - Bộ môn: Tabs kính trượt ngang theo từng đơn vị đào tạo.
  - Ma trận So sánh Môn học: Danh sách học phần kèm chỉ số độ khó nhận thức, đánh giá giáo trình, tỷ lệ phản hồi về thời lượng bài tập.
  - Biểu đồ phân rã Chủ đề theo từng Môn: Giúp nhận diện môn nào bị kêu ca về slide lý thuyết, môn nào thiếu giờ Lab thực hành.

### 3.4. Phân hệ 4: Cổng Hồ sơ Giảng viên & Khuyến nghị Sư phạm (`/lecturers`)
- **Mục tiêu:** Hỗ trợ giảng viên cải thiện phương pháp giảng dạy trên tinh thần cầu thị và bảo mật quyền riêng tư.
- **Bố cục chính:**
  - Thẻ thông tin Giảng viên ẩn danh: Điểm tín nhiệm trung bình, phân bổ cảm xúc qua các kỳ học.
  - **Khung Khuyến nghị Sư phạm Tự động (Action Recommendation Engine):**
    - Thẻ kính viền vàng/xanh hiển thị giải pháp hành động cụ thể cho từng vấn đề sinh viên phản ánh:
      - *Vấn đề nhịp độ:* "Đề xuất giảm tốc độ ở các chương cốt lõi và bổ sung 10 phút thảo luận mở cuối buổi".
      - *Vấn đề đồ án:* "Đề xuất cung cấp bảng tiêu chí chấm điểm (Rubric) chi tiết trước khi nộp bài 2 tuần".
  - Đám mây từ khóa (Word Cloud kính mờ) trích xuất từ các lời khen ngợi và góp ý chân thành.

### 3.5. Phân hệ 5: Trung tâm Xử lý Điểm nóng & Sự cố Cơ sở Vật chất (`/incidents`)
- **Mục tiêu:** Quản trị quy trình xử lý khiếu nại CSVC (máy chiếu mờ, điều hòa hỏng, wifi chập chờn) theo mô hình Service Desk chuyên nghiệp.
- **Bố cục chính:**
  - Bảng Kanban kính mờ 4 cột quy trình:
    1. `Tiếp nhận mới` (Badge đỏ phát sáng).
    2. `Đang kiểm tra / Điều phối thợ` (Badge vàng).
    3. `Đang xử lý / Thay thế thiết bị` (Badge xanh dương).
    4. `Đã hoàn tất / Phản hồi sinh viên` (Badge xanh lá).
  - Thẻ sự cố chi tiết: Vị trí phòng học chính xác (vd: B102, C204), thời gian tiếp nhận, mức độ ưu tiên (SLA 24h), ảnh chụp hoặc mô tả chi tiết.
  - Nút chuyển trạng thái nhanh kèm ghi chú xử lý kỹ thuật.

### 3.6. Phân hệ 6: Trung tâm Xử lý Lô & Báo cáo Quản trị (`/batch`)
- **Mục tiêu:** Xử lý dữ liệu khảo sát quy mô lớn cuối học kỳ từ phòng ĐBCL.
- **Bố cục chính:**
  - Vùng kéo thả tệp tải lên (Drag & Drop Zone) hỗ trợ `.xlsx`, `.xls`, `.csv` với hiệu ứng viền phát sáng khi rê tệp.
  - Thanh tiến trình xử lý thời gian thực (Glass Progress Bar) với chỉ báo số dòng đã phân tích trên tổng số dòng.
  - Bộ lọc dữ liệu đa chiều sau xử lý: Lọc theo Cảm xúc, Chủ đề, Mức độ khẩn cấp, Khoa/Bộ môn.
  - Trung tâm Tải Báo cáo Đa định dạng:
    - *Excel Đa Trang:* Sheet chi tiết, Sheet thống kê cảm xúc, Sheet thống kê chủ đề, Sheet tổng hợp sự cố.
    - *Báo cáo Tóm tắt Điều hành (PDF Executive Summary).*
    - *Tệp CSV chuẩn UTF-8 BOM.*

---

## 4. MA TRẬN TRẠNG THÁI GIAO DIỆN (UI STATE MATRIX)

| Thành phần | Default | Loading / Async | Empty State | Error State | Disabled |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Nút Phân tích / Submit** | Nền gradient cyan, chữ trắng | Spinner xoay, viền phát sáng, chữ "Đang phân tích..." | N/A | Lắc nhẹ viền đỏ, thông báo lỗi bên dưới | Nền mờ 50%, con trỏ `not-allowed` |
| **Thẻ KPI Card** | Số liệu rõ ràng, viền kính mỏng | Skeleton shimmer xám bạc chuyển động | Hiển thị gạch ngang `—` kèm nhãn "Chưa có dữ liệu" | Viền đỏ nhạt, nút "Thử lại" | Làm mờ nhẹ |
| **Bảng Sự cố (Kanban)** | Các thẻ xếp theo cột | Spinner trong từng cột đang nạp | Minh họa kính mờ "Không có sự cố khẩn cấp" | Báo lỗi nạp phiếu sự cố | Cột tạm khóa |
| **Vùng Upload Tệp** | Viền đứt nét phát sáng nhẹ | Thanh tiến trình chạy % kèm số dòng | "Kéo thả tệp CSV/Excel vào đây" | Viền đỏ, thông báo định dạng không hợp lệ | Mờ, không nhận kéo thả |

---

## 5. CAM KẾT KHẢ NĂNG TIẾP CẬN & HIỂU QUẢ THỊ GIÁC (ACCESSIBILITY & USABILITY)

1. **Tuân thủ WCAG 2.1 AA:**
   - Mọi cặp màu chữ và nền đều được kiểm tra đạt độ tương phản tối thiểu `4.5:1` (đối với text thông thường) và `3:1` (đối với tiêu đề lớn).
   - Tuyệt đối không chỉ sử dụng màu sắc để truyền đạt thông tin (mọi nhãn cảm xúc đều kết hợp cả biểu tượng icon và nhãn văn bản tiếng Việt).
2. **Hỗ trợ Điều hướng Bàn phím:**
   - Thứ tự phím Tab tuần tự logic từ trên xuống dưới, từ trái sang phải.
   - Vòng viền chỉ báo nét đứt rõ ràng (`outline: 2px solid #06B6D4; outline-offset: 2px`) khi tương tác bằng bàn phím.
3. **Phản hồi Tức thì:**
   - Mọi thao tác người dùng đều có phản hồi thị giác trong vòng dưới `100ms`.
