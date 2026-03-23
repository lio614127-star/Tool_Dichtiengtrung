# VideoTransAI Clone — Tool Lồng Tiếng Đa Ngôn Ngữ

## What This Is

Một desktop tool tự động lồng tiếng video đa ngôn ngữ sang tiếng Việt, clone chính xác từ tool VideoTransAI (v1.1.38). Sử dụng AI để trích xuất phụ đề (Whisper), dịch thuật (DeepSeek), tạo giọng nói (Edge TTS/gTTS/Piper), và ghép video (ffmpeg). Giao diện web dark-theme hiện đại chạy trong desktop window qua pywebview.

## Core Value

**Xử lý video tự động từ đầu đến cuối: nhận video gốc → trích xuất lời nói → dịch sang tiếng Việt → lồng giọng AI → xuất video hoàn chỉnh với phụ đề.**

## Requirements

### Validated

(None yet — ship to validate)

### Active

- [ ] Hệ thống đăng nhập/đăng ký tài khoản người dùng
- [ ] Giao diện dark-theme với sidebar, video queue, modal cấu hình
- [ ] Upload và quản lý queue xử lý nhiều video tuần tự
- [ ] Trích xuất phụ đề từ audio bằng Faster-Whisper
- [ ] Dịch phụ đề sang tiếng Việt bằng DeepSeek AI
- [ ] Tạo giọng lồng tiếng bằng Edge TTS / gTTS / Piper
- [ ] Tách giọng gốc bằng AI Demucs (SmartVoice)
- [ ] Ghép audio/video bằng ffmpeg
- [ ] Cấu hình per-video: ngôn ngữ gốc, văn phong dịch, giọng lồng tiếng
- [ ] Kiểm soát tốc độ, âm lượng, pitch cho giọng lồng tiếng
- [ ] Hardsub phụ đề (vị trí, kích thước, màu sắc, viền)
- [ ] Vùng làm mờ (blur regions) trên video
- [ ] Logo/watermark (ảnh + text) với kéo thả vị trí
- [ ] Tỉ lệ video đầu ra (giữ nguyên / 16:9 / 9:16)
- [ ] Xem trước giọng nói (preview voice)
- [ ] Trang xem kết quả với video player & phụ đề sync
- [ ] Tải video output và file SRT
- [ ] Progress tracking realtime bằng SSE (Server-Sent Events)
- [ ] Backend status card (GPU/CPU, Whisper, Demucs, Video encoder)
- [ ] Prompt dịch tùy chỉnh (custom translation prompt)
- [ ] Khả năng pause/resume job đang xử lý

### Out of Scope

- Hệ thống thanh toán/subscription (Pay2S) — sẽ bỏ, tool dùng nội bộ
- Auto-update từ CDN — không cần, deploy thủ công
- Giới hạn thiết bị (device token) — không cần cho nội bộ
- Bootstrap launcher 2 lớp — sẽ build trực tiếp 1 layer

## Context

### Nguồn gốc
Tool được reverse-engineer từ VideoTransAI v1.1.38 tại `VideoTransAI/` trong cùng thư mục. Tool gốc được đóng gói bằng PyInstaller, services core biên dịch Cython (.pyd) không thể đọc trực tiếp. Phân tích dựa trên:
- HTML/CSS/JS frontend (hoàn toàn readable)
- Flask API endpoints (xác định qua JS calls)
- Dependency analysis (_internal/ directory)
- Runtime manifest và log files

### Kiến trúc tool gốc
- **Bootstrap launcher** (PyInstaller exe) → tải runtime từ CDN
- **Runtime** (PyInstaller exe) → Flask web server + pywebview desktop window
- **Frontend**: HTML/CSS/JS (Inter font, dark theme, glassmorphism)
- **Backend**: Flask, 4 Cython services: `whisper_service`, `translate_service`, `tts_service`, `audio_service`
- **AI Stack**: Whisper, DeepSeek, Edge TTS, gTTS, Piper, Demucs, torch, onnxruntime
- **Auth**: Remote API tại `ali33.site` (PHP backend)

### API Endpoints đã xác định
- `POST /api/upload` — Upload video
- `POST /api/save_config` — Lưu cấu hình per-video
- `GET /api/voices` — Danh sách giọng nói
- `POST /api/start` — Bắt đầu xử lý single job
- `POST /api/queue/start` — Bắt đầu hàng đợi
- `GET /api/progress/{job_id}` — SSE stream
- `GET /api/result/{job_id}` — Kết quả job
- `GET /api/video/{job_id}` — Stream video output
- `POST /api/preview_voice` — Nghe thử giọng
- `GET /api/backend/status` — Trạng thái GPU/CPU
- `POST /api/queue/pause` — Tạm dừng job
- `POST /api/queue/resume` — Tiếp tục job
- `GET /api/queue/status` — Trạng thái hàng đợi
- `POST /api/queue/remove` — Xóa job
- `POST /api/open_output_folder/{job_id}` — Mở thư mục output
- `GET /api/input_video/{job_id}` — Stream video gốc
- `GET /api/update/check` — Kiểm tra cập nhật
- `POST /api/update/apply` — Áp dụng cập nhật

## Constraints

- **Tech stack**: Python 3.10+, Flask, pywebview — giữ nguyên stack của tool gốc
- **AI Models**: Faster-Whisper (local), DeepSeek API (remote), Edge TTS (remote/free)
- **Media**: ffmpeg (bundled) cho xử lý audio/video
- **Platform**: Windows desktop only (giống tool gốc)
- **Frontend**: Vanilla HTML/CSS/JS — không framework, giữ nguyên approach gốc

## Key Decisions

| Decision | Rationale | Outcome |
|----------|-----------|---------|
| Bỏ subscription/payment system | Tool dùng nội bộ, không bán | — Pending |
| Viết Python source thay Cython | Cần readable, maintainable code | — Pending |
| Single-layer app (không bootstrap) | Đơn giản hóa deployment | — Pending |
| Giữ nguyên UI design | Clone chính xác giao diện gốc | — Pending |
| Self-hosted auth hoặc bỏ auth | Không phụ thuộc ali33.site | — Pending |

---
*Last updated: 2026-03-22 after initialization*
