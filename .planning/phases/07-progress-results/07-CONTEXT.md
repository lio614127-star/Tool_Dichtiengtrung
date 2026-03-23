---
phase: 7
title: "Progress Tracking & Results"
created: "2026-03-22"
gray_areas_discussed: 4
---

# Phase 7 Context: Progress Tracking & Results

<domain>
## Phase Boundary

SSE realtime progress tracking + result viewer modal hoàn chỉnh.
Requirements: PROG-01 → PROG-06, RESU-01 → RESU-05.

- SSE endpoint streaming progress/log/subtitle live
- 4-step pipeline UI (Whisper → Dịch → TTS → Ghép video)
- Result viewer modal: video player + subtitle sync sidebar
- Download video + SRT, mở thư mục output
- Pause/Resume job đang xử lý

</domain>

## Prior Decisions Applied
- Pipeline 5 bước: Whisper(P4) → Translate(P5) → TTS(P5) → AudioMix(P6) → VideoOutput(P6)
- `queue_service.update_status(id, status, progress, log_entry)` — đã có
- Output files: `output/{id}/output_video.mp4`, `subtitles.srt`, `translated_subtitles.json`
- Frontend: Flask + pywebview, HTML/CSS/JS (Phase 1-3)

---

<decisions>
## Implementation Decisions

### 1. SSE Progress Streaming (PROG-01, PROG-03, PROG-04)
- **Endpoint:** `/api/progress/<video_id>` — SSE stream (text/event-stream)
- **Throttle:** 500ms — tránh flood, đủ nhanh cho realtime feel
- **Data format mỗi event:**
  ```json
  {
    "step": "whisper|translate|tts|merge",
    "status": "running|done|error|paused",
    "progress": 0-100,
    "log": "Đang tách audio...",
    "subtitle_preview": {"text": "原文", "translated": "Dịch"}
  }
  ```
- **Auto-reconnect:** EventSource API tự retry, server gửi `id` mỗi event
- **Backend:** Thêm SSE generator vào `app.py`, polling `queue_service` state mỗi 500ms
- **Frontend:** `new EventSource('/api/progress/' + videoId)` trong JS

### 2. 4-Step Pipeline UI (PROG-02, PROG-05)
- **Layout:** Horizontal stepper — 4 bước trên 1 hàng
- **Mỗi bước:**
  - Icon (emoji hoặc SVG)
  - Tên bước (Whisper / Dịch / TTS / Ghép video)
  - Mini progress bar bên dưới
- **Trạng thái:**
  - ⏳ Chờ: xám, mờ (opacity 0.4)
  - 🔄 Đang chạy: xanh dương, pulse animation
  - ✅ Hoàn thành: xanh lá, checkmark icon
  - ❌ Lỗi: đỏ, X icon
- **Log area:** 1 ô log chung phía dưới stepper, ~200px chiều cao, scrollable, auto-scroll xuống dưới
- **Phụ đề live (PROG-05):** 2 tab: "Log" | "Phụ đề"
  - Tab phụ đề: bảng 2 cột (Gốc | Dịch), cập nhật realtime qua SSE

### 3. Result Viewer Modal (RESU-01 → RESU-05)
- **Video player:** `<video>` native HTML5 + controls
  - Source: `/api/download/{id}/video`
- **Phụ đề sync sidebar:**
  - Sidebar phải, danh sách dòng phụ đề
  - 2 cột: thời gian | translated text
  - Cuộn tự động theo video timeline, dòng hiện tại highlight
  - Click dòng → seek video tới timestamp tương ứng
- **Download buttons:**
  - 📥 "Tải video" → `/api/download/{id}/video` (send_file)
  - 📄 "Tải SRT" → `/api/download/{id}/srt` (send_file)
- **Mở thư mục (RESU-05):**
  - pywebview: `window.evaluate_js()` → `os.startfile(path)` (Windows)
  - Hoặc API endpoint `/api/open_folder/{id}` → `subprocess.Popen(['explorer', path])`

### 4. Pause/Resume (PROG-06)
- **Level:** Pause giữa các bước — hoàn thành bước hiện tại rồi pause
- **Resume:** Tiếp tục từ bước tiếp theo, các bước trước đã có output file → skip
- **UI:** Nút Pause/Resume trên mỗi job trong queue list khi đang processing
- **Implementation:** Flag `paused` trong queue item
  - Pipeline check `item['paused']` sau mỗi bước
  - Nếu `True` → `status='paused'`, sleep loop check mỗi 1s
  - Resume → set `paused=False`, pipeline tiếp tục bước tiếp

### Claude's Discretion
- SSE generator implementation details
- EventSource reconnection handling
- CSS animations for stepper states
- Video player custom controls styling

</decisions>

<canonical_refs>
## Canonical References

### Existing Code
- `src/tool_transdouyin/app.py` — `process_video_pipeline()`, API routes, queue integration
- `src/tool_transdouyin/services/queue_service.py` — `update_status()`, `get_item()`, `get_all()`
- `src/tool_transdouyin/static/js/` — existing frontend JS
- `src/tool_transdouyin/templates/index.html` — existing HTML structure

### Prior Phase Context
- `.planning/phases/06-audio-video-processing/06-CONTEXT.md` — output file paths
- `.planning/phases/05-translation-tts-services/05-CONTEXT.md` — subtitle JSON format

</canonical_refs>

<code_context>
## Code Integration Points

### Backend (app.py)
- New routes: `/api/progress/<id>`, `/api/download/<id>/video`, `/api/download/<id>/srt`, `/api/open_folder/<id>`
- New route: `/api/job/<id>/pause`, `/api/job/<id>/resume`
- SSE generator function using Flask `Response(stream_with_context(generate()), mimetype='text/event-stream')`
- Modify `process_video_pipeline()` to check pause flag between steps

### Frontend (JS/HTML/CSS)
- New: pipeline stepper component (HTML + CSS)
- New: result viewer modal (HTML + CSS + JS)
- New: SSE client (EventSource)
- New: pause/resume button on queue items
- Modify: queue item click → open result viewer (when done)

### Dependencies
- No new Python dependencies
- Frontend: pure JS EventSource API (built-in)

</code_context>

<deferred>
## Deferred Ideas

- Video preview thumbnails timeline → v2
- Export to multiple formats (MP4/AVI/MKV) → v2
- Batch progress dashboard → v2

</deferred>

---

*Phase: 07-progress-results*
*Context gathered: 2026-03-22*
