---
phase: 4
title: "Whisper Service"
created: "2026-03-22"
gray_areas_discussed: 4
---

# Phase 4 Context: Whisper Service

<domain>
## Phase Boundary

Trích xuất phụ đề từ video bằng Faster-Whisper. Requirements: WHSP-01 → WHSP-04.
- ffmpeg extract audio từ video → WAV/PCM
- Faster-Whisper nhận dạng giọng nói → tạo subtitle segments `[{start, end, text}]`
- Hỗ trợ auto-detect ngôn ngữ và detect theo config chỉ định
- Output JSON có start, end, text cho mỗi segment

</domain>

## Prior Decisions Applied
- `config.lang` per video lưu trong `queue[id]['config']` (Phase 3) → dùng làm language hint
- Xử lý video tuần tự (sequential) — Phase 2
- `system_service.py` đã check GPU + ffmpeg availability
- `process_video_mock()` trong `app.py` — sẽ được thay thế bằng pipeline thật

---

<decisions>
## Implementation Decisions

### 1. Whisper Model Selection
- **Model mặc định:** `small` — cân bằng tốc độ/chất lượng, chạy trên GPU 4GB
- **UI selector:** Không — hardcode trong code, không thêm dropdown vào config modal
- **Auto fallback:** Có — nếu GPU VRAM không đủ hoặc lỗi, tự switch sang `int8` quantization hoặc CPU mode
- **Compute type:** `float16` cho GPU, `int8` cho CPU fallback

### 2. Subtitle Output & Storage
- **Lưu trữ:** Ghi ra file `.json` trong thư mục output video (đảm bảo không mất khi restart app)
  - File path: `output/{video_id}/subtitles.json`
  - Format: `{"lang": "zh", "segments": [{"start": 0.0, "end": 2.5, "text": "..."}]}`
  - Đồng thời cập nhật `queue[id]['subtitles_path']` trỏ tới file
- **Re-process:** Nếu video đã có file subtitles.json (từ lần xử lý trước), **bỏ qua** bước Whisper để tiết kiệm thời gian. User muốn chạy lại Whisper phải xóa file hoặc bấm "Xử lý lại từ đầu"

### 3. Error & Retry
- **Retry:** Khi lỗi (OOM/crash), tự động thử lại **1 lần** với cấu hình nhẹ hơn (`int8` quantization, hoặc CPU mode nếu GPU fail)
- **Nếu retry cũng fail:** Dừng lại, set status = `error`, hiển thị thông báo
- **Log format:** Hiển thị **cả hai** — câu tiếng Việt thân thiện kèm log kỹ thuật bên dưới
  - Ví dụ: `"❌ Lỗi nhận dạng giọng nói — VRAM không đủ\n[Technical] CUDA OOM at segment 45/120"`

### 4. Pipeline Integration
- **Replace mock:** Phase 4 thay thế `process_video_mock()` bằng pipeline thật cho bước Whisper
- **Các bước sau (Dịch, TTS, Ghép video):** Vẫn dùng mock/placeholder cho đến Phase 5-6
- **Pipeline steps:** `[extract_audio → whisper_transcribe → (mock: translate) → (mock: tts) → (mock: merge)]`
- **Real-time log chi tiết:** Hiện từng bước rõ ràng:
  - "⏳ Đang tách audio từ video..."
  - "⏳ Đang khởi tạo Whisper (model: small, GPU: float16)..."
  - "⏳ Đang nhận dạng giọng nói... (segment 45/120)"
  - "✅ Hoàn thành nhận dạng — 120 segments, ngôn ngữ: zh-CN"

### Claude's Discretion
- Cấu trúc thư mục output cụ thể
- FFmpeg audio extraction parameters (sample rate, channels, format)
- Whisper beam_size, VAD filter settings
- Cách implement progress callback từ Whisper

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Project
- `.planning/PROJECT.md` — Project vision, tech stack
- `.planning/REQUIREMENTS.md` §Whisper Service (WHSP-01→04)
- `.planning/ROADMAP.md` §Phase 4

### Prior Phase Context
- `.planning/phases/03-config-modal/03-CONTEXT.md` — Voice list, config storage, lang selection

### Existing Code
- `src/tool_transdouyin/services/system_service.py` — GPU/ffmpeg/whisper availability checks
- `src/tool_transdouyin/services/queue_service.py` — Queue item structure, status management
- `src/tool_transdouyin/app.py` — `process_video_mock()` function to replace

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `system_service.check_gpu()` — returns GPU info (name, VRAM) for compute type selection
- `system_service.check_whisper()` — already checks if faster-whisper is installed
- `system_service.check_ffmpeg()` — verifies ffmpeg availability
- `queue_service.update_status(id, status, progress)` — status/progress update mechanism
- `queue_service.add_log(id, text)` — log entry mechanism for realtime UI updates

### Established Patterns
- Services in `src/tool_transdouyin/services/` as Python modules
- Queue item dict: `{id, filename, path, status, progress, config, log[], ...}`
- Status flow: `uploaded → queued → running → done/error`

### Integration Points
- `app.py` route `POST /api/queue/<id>/start` triggers processing
- `process_video_mock()` — replace with real pipeline
- `config.lang` from Phase 3 modal → language hint for Whisper

</code_context>

<specifics>
## Specific Ideas

- Log phải song ngữ: tiếng Việt thân thiện + technical detail
- Khi re-process, bỏ qua Whisper nếu đã có subtitles.json (tiết kiệm thời gian GPU)
- Auto-retry 1 lần với config nhẹ hơn trước khi báo error

</specifics>

<deferred>
## Deferred Ideas

- UI chọn Whisper model → có thể thêm vào Advanced Settings (v2)
- Whisper word-level timestamps → có thể cần cho karaoke subtitles (v2)

</deferred>

---

*Phase: 04-whisper-service*
*Context gathered: 2026-03-22*
