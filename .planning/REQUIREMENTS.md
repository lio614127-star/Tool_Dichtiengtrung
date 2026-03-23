# Requirements: VideoTransAI Clone

**Defined:** 2026-03-22
**Core Value:** Xử lý video tự động từ đầu đến cuối: nhận video gốc → trích xuất lời nói → dịch sang tiếng Việt → lồng giọng AI → xuất video hoàn chỉnh với phụ đề.

## v1 Requirements

### App Foundation (FOUND)

- [ ] **FOUND-01**: App khởi động bằng Python script, mở pywebview desktop window chứa Flask web UI
- [ ] **FOUND-02**: Flask server phục vụ static files (HTML/CSS/JS) và API endpoints
- [ ] **FOUND-03**: Giao diện dark-theme với Inter font, glassmorphism effects, responsive layout
- [ ] **FOUND-04**: Sidebar navigation (Hàng đợi, Liên hệ) + footer (version)
- [ ] **FOUND-05**: Backend status card hiển thị GPU/CPU, Whisper, Demucs, Video encoder
- [ ] **FOUND-06**: Contact modal hiển thị thông tin liên hệ

### Upload & Queue (QUEUE)

- [x] **QUEUE-01**: Drag & drop hoặc click upload nhiều video (MP4, MKV, AVI, MOV, WEBM)
- [x] **QUEUE-02**: Queue list hiển thị thumbnail, filename, status badge, voice label
- [x] **QUEUE-03**: Nút "Bắt đầu xử lý hàng đợi" xử lý tuần tự tất cả video
- [x] **QUEUE-04**: Nút "Bắt đầu xử lý" cho từng video riêng lẻ
- [x] **QUEUE-05**: Xóa video khỏi queue / Tiếp tục video lỗi
- [x] **QUEUE-06**: Progress bar + phần trăm realtime cho mỗi video đang xử lý
- [x] **QUEUE-07**: Log entries realtime cho mỗi video (hiển thị bước đang thực hiện)

### Video Configuration (CONF)

- [ ] **CONF-01**: Modal cấu hình per-video (mở khi click "Edit cấu hình")
- [ ] **CONF-02**: Chọn ngôn ngữ gốc (auto, zh, en, ja, ko, vi)
- [ ] **CONF-03**: Chọn văn phong dịch (default, movie, vlog, sports, nature, science, product, custom)
- [ ] **CONF-04**: Custom translation prompt khi chọn văn phong "custom"
- [ ] **CONF-05**: Bật/tắt lồng tiếng (dubbing toggle)
- [ ] **CONF-06**: Chọn giọng lồng tiếng từ danh sách voices API
- [ ] **CONF-07**: SmartVoice toggle (tách giọng gốc bằng AI Demucs)
- [ ] **CONF-08**: Slider tốc độ (0.5x - 3.0x), âm lượng giọng (10% - 200%), pitch (0.1 - 1.0), âm lượng gốc (0% - 100%)
- [ ] **CONF-09**: Nghe thử giọng (preview voice)
- [ ] **CONF-10**: Tỉ lệ video đầu ra (giữ nguyên / 16:9 / 9:16)
- [ ] **CONF-11**: Logo ảnh (upload, kéo thả vị trí, điều chỉnh kích thước)
- [ ] **CONF-12**: Logo text (nhập text, cỡ chữ, màu sắc, kéo thả vị trí)
- [ ] **CONF-13**: Phụ đề hardsub (bật/tắt, vị trí, kích thước, màu chữ, màu viền)
- [ ] **CONF-14**: Vùng làm mờ (blur regions) trên video - thêm/xóa/kéo thả
- [ ] **CONF-15**: Video preview trong modal với play/pause controls
- [ ] **CONF-16**: Subtitle preview trên video trong modal
- [ ] **CONF-17**: Nút "Áp dụng cho tất cả video còn lại"
- [ ] **CONF-18**: Lưu cấu hình qua API `/api/save_config`

### Whisper Service (WHSP)

- [ ] **WHSP-01**: Trích xuất audio từ video bằng ffmpeg
- [ ] **WHSP-02**: Nhận dạng giọng nói bằng Faster-Whisper (hỗ trợ GPU/CPU)
- [ ] **WHSP-03**: Tạo danh sách phụ đề (start, end, text) từ audio
- [ ] **WHSP-04**: Hỗ trợ detect ngôn ngữ tự động hoặc theo config

### Translate Service (TRAN)

- [ ] **TRAN-01**: Dịch phụ đề sang tiếng Việt bằng DeepSeek API
- [ ] **TRAN-02**: Hỗ trợ nhiều văn phong dịch (movie, vlog, sports, science, ...)
- [ ] **TRAN-03**: Hỗ trợ custom translation prompt
- [ ] **TRAN-04**: Giữ nguyên timing của phụ đề gốc

### TTS Service (TTS)

- [ ] **TTS-01**: Tạo audio lồng tiếng bằng Edge TTS (remote, miễn phí)
- [ ] **TTS-02**: Hỗ trợ gTTS làm fallback
- [ ] **TTS-03**: Hỗ trợ Piper TTS (offline, local)
- [ ] **TTS-04**: Danh sách giọng nói động qua API `/api/voices`
- [ ] **TTS-05**: Điều chỉnh tốc độ, âm lượng, pitch theo config
- [ ] **TTS-06**: Preview giọng nói qua API `/api/preview_voice`

### Audio Service (AUDI)

- [ ] **AUDI-01**: Tách giọng gốc bằng AI Demucs (SmartVoice)
- [ ] **AUDI-02**: Ghép audio lồng tiếng + nhạc nền gốc
- [ ] **AUDI-03**: Điều chỉnh âm lượng giọng lồng tiếng và âm thanh gốc
- [ ] **AUDI-04**: Sync audio lồng tiếng với timing phụ đề

### Video Processing (VIDP)

- [ ] **VIDP-01**: Ghép audio mới vào video bằng ffmpeg
- [ ] **VIDP-02**: Burn phụ đề (hardsub) vào video với font/màu/vị trí tùy chỉnh
- [ ] **VIDP-03**: Thêm blur regions vào video
- [ ] **VIDP-04**: Thêm logo ảnh + text vào video ở vị trí tùy chỉnh
- [ ] **VIDP-05**: Chuyển đổi tỉ lệ video (16:9 ↔ 9:16)
- [ ] **VIDP-06**: Hỗ trợ GPU encoding (NVENC) với CPU fallback

### Progress & Results (PROG)

- [ ] **PROG-01**: SSE (Server-Sent Events) stream realtime progress
- [ ] **PROG-02**: 4-step pipeline UI (Whisper → Dịch → TTS → Ghép video)
- [ ] **PROG-03**: Progress percentage cho mỗi bước
- [ ] **PROG-04**: Log entries realtime cho từng bước xử lý
- [ ] **PROG-05**: Hiển thị bảng phụ đề live (gốc + đã dịch) trong quá trình xử lý
- [ ] **PROG-06**: Pause/Resume job đang xử lý

### Result Viewer (RESU)

- [ ] **RESU-01**: Modal xem kết quả với video player
- [ ] **RESU-02**: Sidebar hiển thị phụ đề sync với video
- [ ] **RESU-03**: Download video output
- [ ] **RESU-04**: Download file SRT phụ đề
- [ ] **RESU-05**: Mở thư mục output

## v2 Requirements

### Advanced Features

- **ADV-01**: Batch import (tải hàng loạt video từ thư mục)
- **ADV-02**: Scheduled processing (lên lịch xử lý)
- **ADV-03**: Preset configurations (lưu/tải cấu hình mẫu)
- **ADV-04**: Multi-language output (dịch sang nhiều ngôn ngữ cùng lúc)

## Out of Scope

| Feature | Reason |
|---------|--------|
| Hệ thống thanh toán/subscription (Pay2S) | Tool dùng nội bộ, không bán |
| Auto-update từ CDN | Không cần, deploy thủ công |
| Giới hạn thiết bị (device token) | Không cần cho nội bộ |
| Bootstrap launcher 2 lớp | Sẽ build trực tiếp 1 layer |
| Auth remote (ali33.site) | Bỏ auth hoặc dùng local simple auth |
| Plans/Pricing page | Không bán tool |

## Traceability

| Requirement | Phase | Status |
|-------------|-------|--------|
| FOUND-01 → FOUND-06 | Phase 1 | Pending |
| QUEUE-01 → QUEUE-07 | Phase 2 | Pending |
| CONF-01 → CONF-18 | Phase 3 | Pending |
| WHSP-01 → WHSP-04 | Phase 4 | Pending |
| TRAN-01 → TRAN-04 | Phase 5 | Pending |
| TTS-01 → TTS-06 | Phase 5 | Pending |
| AUDI-01 → AUDI-04 | Phase 6 | Pending |
| VIDP-01 → VIDP-06 | Phase 6 | Pending |
| PROG-01 → PROG-06 | Phase 7 | Pending |
| RESU-01 → RESU-05 | Phase 7 | Pending |

**Coverage:**
- v1 requirements: 55 total
- Mapped to phases: 55
- Unmapped: 0 ✓

---
*Requirements defined: 2026-03-22*
*Last updated: 2026-03-22 after initial definition*
