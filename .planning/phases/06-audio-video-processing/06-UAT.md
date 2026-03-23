---
status: testing
phase: 06-audio-video-processing
source: [06-01-PLAN.md, 06-02-PLAN.md, 06-03-PLAN.md]
started: "2026-03-22T15:21:15+07:00"
updated: "2026-03-22T15:21:15+07:00"
---

## Current Test
<!-- OVERWRITE each test - shows where we are -->

number: 2
name: Video Output Quality (Hardsub + Audio Sync)
expected: |
  Mở file `output_video.mp4` vừa tạo. Kiểm tra: (1) Phụ đề tiếng Việt hiển thị đúng trên video (hardsub), (2) Giọng lồng tiếng sync đúng timing với phụ đề, (3) Nhạc nền gốc vẫn nghe được (âm lượng thấp hơn giọng đọc). Video phát bình thường không bị lỗi codec.
awaiting: user response

## Tests

### 1. End-to-End Pipeline (No More Mocks)
expected: Bắt đầu xử lý một video. Xem log trong hàng đợi — tất cả 5 bước phải là thật (không còn "(mock)" nào). Log sẽ hiển thị: Whisper → Dịch → TTS → Demucs tách giọng → Mix audio → Xử lý video → "✅ Hoàn thành". Kiểm tra thư mục `output/{video_id}/`: có `final_audio.wav` và `output_video.mp4`.
result: pass
note: Edge TTS errors fallback sang gTTS thành công. Tất cả files đầy đủ.

### 2. Video Output Quality (Hardsub + Audio Sync)
expected: Mở file `output_video.mp4` vừa tạo. Kiểm tra: (1) Phụ đề tiếng Việt hiển thị đúng trên video (hardsub), (2) Giọng lồng tiếng sync đúng timing với phụ đề, (3) Nhạc nền gốc vẫn nghe được (âm lượng thấp hơn giọng đọc). Video phát bình thường không bị lỗi codec.
result: [pending]
note: Lần 1 (bug): Phụ đề không xuống dòng và final_audio.wav bị mất tiếng (do bug của ffmpeg amix). Đã fix bằng `numpy` và `textwrap`. Cần user test lại ở lần chạy tiếp theo.

### 3. GPU/CPU Encoding Detection
expected: Xem log xử lý video. Nếu máy có NVIDIA GPU, log sẽ hiện "NVENC" hoặc "GPU encoding". Nếu không có GPU, log hiện "libx264" hoặc "CPU encoding". Video output vẫn tạo thành công dù dùng GPU hay CPU.
result: [pending]

## Summary

total: 3
passed: 1
issues: 1
pending: 2
skipped: 0

## Gaps

