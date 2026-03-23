# Quick Task 260322-rt3: Yêu cầu Quản lý DeepL API Keys (UI Form)

## Scope
Xây dựng một giao diện UI trọn vẹn dành riêng cho việc quản lý các DeepL API Keys mà không cần phải truy cập và sửa thủ công file `.env`.
Cập nhật bao gồm: Thêm Button ở Navbar, Modal Form nhập `(Tên - API Key)`, hiển thị được dung lượng hiện còn (Remaining Quota) nhờ check trực tiếp bằng API Endpoint `/v2/usage` của DeepL, và một Backend API chuyên lưu trữ danh sách key vào `config/deepl_keys.json`.

## Files Modified
- `src/tool_transdouyin/app.py` (Added `GET/POST/DELETE /api/deepl_keys`)
- `src/tool_transdouyin/services/translate_service.py` (Added `load_deepl_keys` hook)
- `src/tool_transdouyin/templates/index.html` (Added button & Modal)
- `src/tool_transdouyin/static/js/main.js` (Added Modal toggle, Form Validation & AJAX requests)

## Result
Đã đáp ứng hoàn toàn nhu cầu thêm mới, xoá và theo dõi dung lượng (số ký tự) của TẤT CẢ các tài khoản DeepL nằm trong 1 thanh UI chuyên dụng.
Ngay cả chức năng Auto-Swap (xây dựng ở patch trước) cũng đã được tương thích tự động với hệ thống quản lý danh sách Key này.
