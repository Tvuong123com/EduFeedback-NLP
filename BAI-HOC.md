# Bài học & Cái chặn tự động (BAI-HOC.md)

Kho bẫy kỹ thuật cô đọng của dự án. Khi gặp lỗi mới tốn >= 15–20 phút hoặc sửa >= 2 lần mới xử lý được, Agent BẮT BUỘC ghi 1 dòng kèm cơ chế chặn tự động (test, lint, validator) để cả đội không lặp lại lỗi cũ.

| Ngày | Thẻ | Bài học / Bẫy kỹ thuật | Cách xử lý đúng | Cái chặn tự động |
|---|---|---|---|---|
| 22/11/2026 | auto-stop-3x | [Phase 3] [Frontend UI/UX] Nâng cấp Cổng Hồ sơ Giảng viên & Khuyến ng… thất bại 3 lần: ERROR | Dừng thử lặp theo Rule 11, chuyển Sếp duyệt hướng xử lý | CAN-ANH CA-1 |
| 22/11/2026 | auto-stop-3x | [Phase 4] [Testing/QA] Thực thi toàn diện bộ kiểm thử hồi quy (Full R… thất bại 3 lần: ERROR | Dừng thử lặp theo Rule 11, chuyển Sếp duyệt hướng xử lý | CAN-ANH CA-2 |
| 25/11/2026 | sqlalchemy-detached | Truy cập thuộc tính ORM sau khi đóng `with get_db_session()` gây `DetachedInstanceError` trên Streamlit UI | Cấu hình `expire_on_commit=False`, dùng `selectinload(ActionTicket.logs)` hoặc chuyển sang DTO/`SimpleNamespace` trong session | `tests/test_v3_practical_features.py::test_streamlit_apptest_all_workspaces_runtime` |
| 25/11/2026 | kwarg-safety | Truyền nhầm thứ tự positional `(text, topic_id, sentiment_id)` vào `recommend_action(text, sentiment_id, topic_id)` làm đảo ngược khuyến nghị | Luôn truyền keyword arguments tường minh `sentiment_id=..., topic_id=..., is_urgent=...` | `tests/test_v3_practical_features.py::test_export_excel_facility_recommendation_not_swapped` |
| 25/11/2026 | st-markdown-html | Biến rỗng trong f-string đa dòng tạo dòng trống + thụt lề >= 4 spaces khiến `st.markdown(..., unsafe_allow_html=True)` render thành `<pre><code>` | Ghép chuỗi HTML liên tục không dòng trống thụt lề cho các UI card component | `tests/test_v3_practical_features.py::test_aurora_bento_v3_ui_components` |
| 26/11/2026 | navbar-7tabs-width | Thanh Navbar nổi chứa 7 tab + subtitle + Segmented Switch gây tràn ngang ở Desktop `1440px` và Mobile `390px` nếu chỉ ẩn `.brand-subtitle` từ `1120px` | Ẩn `.brand-subtitle`/`.spotlight-label` ở `<= 1580px`, thu gọn `.segmented-switch` trên mobile `<= 640px` và dùng `:root[data-theme="dark"]` để bảo đảm độ ưu tiên biến CSS | Kiểm tra `docScrollWidth <= innerWidth` bằng Playwright ở `1440x900` & `390x844` |
