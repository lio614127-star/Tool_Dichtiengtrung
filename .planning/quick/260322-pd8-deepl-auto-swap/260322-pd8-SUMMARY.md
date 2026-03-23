# Quick Task 260322-pd8: DeepL Auto-Swap Migration

## Scope
Sửa đổi chức năng dịch thuật để hỗ trợ danh sách nhiều `DEEPL_API_KEYS` (khai báo trong `.env`). Khi API key hiện tại bị lỗi 456 (Quá tải dung lượng) hoặc 403 (Token không hợp lệ), nó sẽ tự động bị xoay vòng đẩy xuống cuối hảng đợi và lấy API key tiếp theo lên dùng. 

Cách này bảo toàn key cũ để hệ thống vẫn có thể tái sử dụng vào tháng sau khi quota được phục hồi.

## Files Modified
- `src/tool_transdouyin/services/translate_service.py`
