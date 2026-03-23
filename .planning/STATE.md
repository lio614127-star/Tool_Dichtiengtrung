# State: VideoTransAI Clone

## Current Phase
Phase 7: Progress Tracking & Results — **COMPLETE** (3/3 plans done)

## Current Status
Phase 7 complete — All 7 phases done. Project feature-complete!

## Context
- Project initialized from reverse-engineered VideoTransAI v1.1.38
- Original tool available as reference at `VideoTransAI/` directory
- Frontend HTML/CSS/JS fully readable, backend services compiled as Cython .pyd
- Phase 6: AudioService (Demucs htdemucs, TTS mixing 30:100, atempo 1.5x) + VideoService (ffmpeg blur+logo+DVD watermark+hardsub+ratio, NVENC/libx264) ✓
- Phase 7: SSE progress streaming + 4-step pipeline UI + result viewer modal + download/open_folder + pause/resume ✓

## Key Reference Files
- Original HTML: `VideoTransAI/runtime/VideoTransAI/_internal/static/index.html`
- Original CSS: `VideoTransAI/runtime/VideoTransAI/_internal/static/css/style.css`
- Original JS: `VideoTransAI/runtime/VideoTransAI/_internal/static/js/main.js`

## Decisions Made
- Bỏ subscription/payment system (tool nội bộ)
- Viết Python source thay vì Cython
- Single-layer app (không bootstrap launcher)
- Giữ nguyên UI design
- Bỏ auth remote
- In-memory queue dict (video_id → item dict) — no DB for Phase 2
- Files saved to `uploads/` with UUID prefix, thumbnails to `thumbnails/`
- Mock processing simulates 4 steps with progress increments (real Whisper in Phase 4)
- XSS escaping via `escapeHtml()` in queue rendering
- SSE uses item['log'] (list of dicts from queue_service) — formats as [HH:MM:SS] text strings
- Pause checks between all 4 pipeline steps using while item.get('paused') loop

## Notes
- config.json đặt mode: interactive, granularity: standard
- 7 phases, 18 plans total — ALL COMPLETE
- Phase 4 (Whisper) có thể chạy song song với Phase 2-3 (UI)

### Quick Tasks Completed

| # | Description | Date | Commit | Directory |
|---|-------------|------|--------|-----------|
| 260322-pd7 | xem lại tất cả task đang chạy cpu có thể đổi qua chạy GPU của tôi không | 2026-03-22 | PENDING | [260322-pd7-xem-l-i-t-t-c-task-ang-ch-y-cpu-c-th-i-q](./quick/260322-pd7-xem-l-i-t-t-c-task-ang-ch-y-cpu-c-th-i-q/) |
| 260322-pd8 | Thêm DeepL Auto-Swap thay phiên nhiều API Keys (thay Google Trans) | 2026-03-22 | PENDING | [260322-pd8-deepl-auto-swap](./quick/260322-pd8-deepl-auto-swap/) |
| 260322-rt3 | Tạo UI quản lý DeepL API Keys ở thanh sidebar trái & hiển thị quota | 2026-03-22 | PENDING | [260322-rt3-t-o-ui-qu-n-l-deepl-api-keys-thanh-sideb](./quick/260322-rt3-t-o-ui-qu-n-l-deepl-api-keys-thanh-sideb/) |
| 260322-pd10 | Tích hợp engine Valtec Vietnamese TTS (5 giọng đọc Bắc/Nam) | 2026-03-22 | PENDING | [260322-pd10-integrate-valtec-tts](./quick/260322-pd10-integrate-valtec-tts/) |
| 260322-fixed | Fix queue persistence and custom prompt management | 2026-03-22 | DONE | [260322-fix-queue-and-prompt](./quick/260322-fix-queue-and-prompt/) |
| 260322-valtec-ui | Fix Valtec TTS voices missing from UI dropdown | 2026-03-22 | DONE | [260322-fix-valtec-ui](./quick/260322-fix-valtec-ui/) |
| 260322-defaults | Cập nhật cấu hình mặc định (smartVoice, rate, volume) | 2026-03-22 | DONE | [260322-update-defaults](./quick/260322-update-defaults/) |
| 260322-valtec-preview | Fix Valtec voice preview reading English text | 2026-03-22 | DONE | [260322-fix-valtec-preview](./quick/260322-fix-valtec-preview/) |
| 260322-valtec-params | Fix Valtec speed and volume application & cache | 2026-03-22 | DONE | [260322-fix-valtec-params](./quick/260322-fix-valtec-params/) |
| 260322-valtec-cutoff | Fix Valtec audio cutoff and punctuation normalization | 2026-03-22 | DONE | [260322-fix-valtec-cutoff](./quick/260322-fix-valtec-cutoff/) |
| 260322-fix-tts-speed | Change default TTS speed to 1.0 to prevent lisping | 2026-03-23 | DONE | [260322-fix-tts-speed](./quick/260322-fix-tts-speed/) |

---
*Last activity: 2026-03-22 - Fixed Valtec audio cutoff via space-aware phonemizer and punctuation normalization.*

## Known Bugs (Cần Fix Sau)

| # | Mô tả | Mức độ | Ghi chú |
|---|--------|--------|---------|
| BUG-001 | **Valtec TTS đọc không nghe được / không có dấu thanh** | 🟢 DONE | Đã fix triệt để. Nguyên nhân do `os.dup(1)` trong `phonemizer.py` bị `OSError` (Bad file descriptor) khi chạy trên môi trường Windows GUI không có console, dẫn đến code bị ném Exception và nhảy vào hàm fallback (char-based phonemizer bị mất thanh điệu). Đã sửa bằng cách thêm `try-except OSError` vào hàm `_redirect_fds_to_devnull`. |

