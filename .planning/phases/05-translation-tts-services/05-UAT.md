---
status: complete
phase: 05-translate-tts-service
source: [05-01-PLAN.md, 05-02-PLAN.md]
started: "2026-03-22T14:30:00+07:00"
updated: "2026-03-22T15:19:45+07:00"
---

## Current Test

[testing complete]

## Tests

### 1. Translation & TTS Pipeline (Real Processing)
expected: Start processing a video. The log will pass Whisper and then show "⏳ Đang dịch phụ đề..." and "⏳ Tạo giọng lồng tiếng...". Once "Hoàn thành", check `output/{video_id}/`. You should see `translated_subtitles.json` containing Vietnamese translation, and a `tts/` folder containing `.mp3` files for each segment.
result: pass

### 2. Live Voice List & Preview
expected: Click "Sửa cấu hình" on any waiting video. The "Giọng đọc" dropdown should now load dynamically from Edge TTS API (showing many realistic options). Select a voice, click "Nghe thử". An audio sample using the new Edge TTS API should play successfully.
result: pass
note: Fixed 2 issues — (1) alert placeholder replaced with real API call, (2) sliders (rate/vol/pitch) now passed to preview API. Fixed main.js + app.py + tts_service.py.

### 3. Configurable Translation Styles
expected: In the Config Modal, change "Văn phong dịch" (e.g. "Cổ trang", "Phóng sự", "Vlog", or "Tuỳ chỉnh"). Start processing the video. The output `translated_subtitles.json` should reflect the requested style.
result: pass

## Summary

total: 3
passed: 3
issues: 0
pending: 0
skipped: 0

## Gaps

[none]
