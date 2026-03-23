# Phase 1: App Foundation - Context

**Gathered:** 2026-03-22
**Status:** Ready for planning

<domain>
## Phase Boundary

Xây dựng nền tảng ứng dụng (App Foundation): Flask server phục vụ giao diện web dark-theme, chạy trong pywebview window. Cung cấp API cơ bản để check trạng thái hệ thống (GPU/CPU/FFmpeg).

</domain>

<decisions>
## Implementation Decisions

### App Startup & Window
- **Name**: "Tool_TransDouyin" (Thay thế VideoTrans AI).
- **Window mode**: Claude tự quyết định (Windowed/Maximized/Fixed).
- **Network**: Flask port tự động tìm (random) hoặc cố định tùy Claude.
- **Structure**: Kiến trúc package chuẩn (src/...) để dễ bảo trì.

### UI Clone Strategy
- **Styling**: Tối ưu hóa CSS (Clean & Refactor) dựa trên style.css gốc, không copy 100% rác.
- **Templating**: Sử dụng Plain HTML tĩnh như tool gốc (không dùng Jinja2 phức tạp).
- **Language**: Chỉ hỗ trợ Tiếng Việt (Hardcoded).
- **Assets**: Claude tự chọn phương án tối ưu cho Fonts (Inter) và Icons.

### Backend Status Detection
- **Detection**: Tự động phát hiện GPU/CUDA bằng logic thực tế (numba/torch).
- **Models**: Kiểm tra sự tồn tại của file weights thực tế để báo Ready.
- **Updates**: Sử dụng Polling (gọi API mỗi 5s) để cập nhật UI status.
- **Dependencies**: Tự động tải FFmpeg essentials nếu máy user chưa có.

### Auth Handling (Cleaned)
- **Login**: Loại bỏ hoàn toàn màn hình Login/Register. Mở app vào thẳng Dashboard (`index.html`).
- **Subscription**: Xóa toàn bộ logic kiểm tra "Expired" hay "Subscription". App luôn ở trạng thái Premium.
- **Header**: Ẩn hoặc xóa hoàn toàn vùng thông tin User (#user-info) để tối giản UI.
- **Fetch**: Loại bỏ logic can thiệp Bearer Token trong JS fetch override.

### Claude's Discretion
- Window size & window title bar style.
- CSS organization (splitting files vs single bundle).
- Exact project folder naming inside `src/`.
- FFmpeg download URL & logic.

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Project Context
- `.planning/PROJECT.md` — Vision & Tech Stack
- `.planning/REQUIREMENTS.md` — Requirement matrix
- `.planning/ROADMAP.md` — Phase mapping

### Original Tool References (Asset Source)
- `VideoTransAI/runtime/VideoTransAI/_internal/static/index.html` — Layout reference
- `VideoTransAI/runtime/VideoTransAI/_internal/static/css/style.css` — Style reference
- `VideoTransAI/runtime/VideoTransAI/_internal/static/js/main.js` — Logic reference

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- **Style patterns**: Glassmorphism (`.modal-box`, `.app-layout`), Background Blobs (`.bg-blob`).
- **Icons**: Sử dụng Unicode emojis (🎬, ⚙️, 🚀) như tool gốc hoặc SVGs tương đương.

### Integration Points
- `/api/backend/status`: API porting cho status card.
- `pywebview.create_window`: Entry point cho desktop app.

</code_context>

<specifics>
## Specific Ideas
- "Tool_TransDouyin" sẽ là tên định danh cho brand mới của clone tool này.
- Giữ nguyên cảm giác "Glassmorphism" nhưng code gọn sạch hơn tool gốc.

</specifics>

<deferred>
## Deferred Ideas
- Phase 2 sẽ xử lý Upload API thực tế.
- Phase 4 sẽ implement Whisper service thực tế.

</deferred>

---

*Phase: 01-app-foundation*
*Context gathered: 2026-03-22*
