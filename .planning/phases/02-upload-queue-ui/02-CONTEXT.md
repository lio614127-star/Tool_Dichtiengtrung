# Phase 2: Upload & Queue UI - Context

**Gathered:** 2026-03-22
**Status:** Ready for planning

<domain>
## Phase Boundary

Upload video drag-drop + queue list UI hoàn chỉnh. Hỗ trợ kéo thả file/folder, hiển thị queue với thumbnail thật, thông tin chi tiết, và các nút hành động. Xử lý tuần tự.

</domain>

<decisions>
## Implementation Decisions

### Upload & File Storage
- **File handling**: Claude tự quyết cách xử lý file (copy vs reference path).
- **Size limit**: Giới hạn ~2GB/file để tránh treo server.
- **Output directory**: Claude tự quyết thư mục output.
- **Folder upload**: Hỗ trợ kéo thả cả folder — tự scan video bên trong.

### Queue Item UI
- **Thumbnail**: Extract frame thật từ video (dùng ffmpeg hoặc canvas).
- **Info hiển thị**: Đầy đủ — filename, duration, file size, voice label, status badge, progress bar, inline log.
- **Actions**: Đầy đủ — ⚙️ Cấu hình + ▶️ Xử lý riêng + 🗑️ Xóa + 🔄 Retry (khi lỗi).
- **Click Cấu hình**: Mở config modal (Phase 2 tạo stub/placeholder, Phase 3 implement đầy đủ).

### Queue Processing Flow
- **Chế độ xử lý**: Tuần tự (Sequential) — xong video này mới tới video tiếp.
- **Nút Bắt đầu**: Active khi có ≥1 video trong queue (không cần cấu hình trước).
- **Xử lý lỗi**: Bỏ qua video lỗi, đánh dấu Error, tiếp tục xử lý video tiếp trong queue.
- **Status states**: Chi tiết — Uploaded → Queued → Running (sub-steps) → Done / Error.

### Claude's Discretion
- File handling strategy (copy to uploads/ vs use original path).
- Output directory structure.
- Thumbnail extraction method (ffmpeg subprocess vs HTML5 video canvas).
- Queue data structure (in-memory dict vs lightweight DB).

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Project Context
- `.planning/PROJECT.md` — Vision & Tech Stack
- `.planning/REQUIREMENTS.md` — Requirement matrix (QUEUE-01 → QUEUE-07)
- `.planning/ROADMAP.md` — Phase mapping

### Prior Phase Context
- `.planning/phases/01-app-foundation/01-CONTEXT.md` — Phase 1 decisions

### Original Tool References
- `VideoTransAI/runtime/VideoTransAI/_internal/static/index.html` — Queue HTML layout (lines 103-142)
- `VideoTransAI/runtime/VideoTransAI/_internal/static/css/style.css` — Queue CSS (lines 598-761)
- `VideoTransAI/runtime/VideoTransAI/_internal/static/js/main.js` — Queue JS logic

### Existing Code (Phase 1 output)
- `src/tool_transdouyin/app.py` — Flask entry point (add upload/queue routes here)
- `src/tool_transdouyin/templates/index.html` — Main template (add drop zone + queue list)
- `src/tool_transdouyin/static/css/style.css` — Extend with queue styles

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable from Phase 1
- Flask app structure with `app.py` entry point.
- Glassmorphism CSS design system (variables, cards, status grid).
- Status polling pattern (fetch → update DOM every 5s).

### Integration Points
- `/api/upload` — New endpoint for file upload.
- `/api/queue` — New endpoint to list/manage queue items.
- `/api/queue/<id>/start` — Start processing a single video.
- `/api/queue/start-all` — Start processing entire queue.
- `/api/thumbnail/<id>` — Serve extracted thumbnail.

</code_context>

<deferred>
## Deferred Ideas
- Phase 3 sẽ implement config modal đầy đủ (Phase 2 chỉ tạo stub).
- Phase 7 sẽ implement SSE progress streaming (Phase 2 chỉ có mock progress).

</deferred>

---

*Phase: 02-upload-queue-ui*
*Context gathered: 2026-03-22*
