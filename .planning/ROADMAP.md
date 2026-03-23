# Roadmap: VideoTransAI Clone

## Overview

Clone tool VideoTransAI v1.1.38 — Desktop app tự động lồng tiếng video đa ngôn ngữ sang tiếng Việt. Build từ nền tảng (Flask + pywebview) → frontend UI → backend AI services → đến integration hoàn chỉnh. Ưu tiên build pipeline xử lý end-to-end trước, polish UI sau.

## Phases

- [ ] **Phase 1: App Foundation** - Flask server + pywebview + dark-theme UI skeleton
- [ ] **Phase 2: Upload & Queue UI** - Drag-drop upload, queue list, queue management
- [ ] **Phase 3: Video Configuration Modal** - Full config modal với tất cả options
- [ ] **Phase 4: Whisper Service** - Trích xuất phụ đề từ video bằng Faster-Whisper
- [ ] **Phase 5: Translation & TTS Services** - Dịch phụ đề + tạo giọng lồng tiếng
- [ ] **Phase 6: Audio & Video Processing** - Demucs tách giọng + ffmpeg ghép video
- [x] **Phase 7: Progress Tracking & Results** - SSE realtime progress + result viewer


## Phase Details

### Phase 1: App Foundation
**Goal**: Flask web server chạy trong pywebview window với dark-theme UI skeleton
**Depends on**: Nothing (first phase)
**Requirements**: FOUND-01, FOUND-02, FOUND-03, FOUND-04, FOUND-05, FOUND-06
**Success Criteria** (what must be TRUE):
  1. App khởi động, mở desktop window hiển thị dark-theme web UI
  2. Sidebar navigation hoạt động (Hàng đợi active, Liên hệ mở modal)
  3. Backend status card hiển thị thông tin GPU/CPU/Whisper/Demucs/Video encoder
  4. Contact modal mở/đóng đúng
  5. CSS Inter font, glassmorphism effects, background blobs render đúng
**Plans**: 3 plans

Plans:
- [ ] 01-01: Flask server + pywebview setup + project structure
- [ ] 01-02: Dark-theme CSS (clone style.css gốc) + HTML skeleton
- [ ] 01-03: Backend status API + sidebar + contact modal

### Phase 2: Upload & Queue UI
**Goal**: Upload video drag-drop + queue list UI hoàn chỉnh
**Depends on**: Phase 1
**Requirements**: QUEUE-01, QUEUE-02, QUEUE-03, QUEUE-04, QUEUE-05, QUEUE-06, QUEUE-07
**Success Criteria** (what must be TRUE):
  1. Drag-drop hoặc click upload thêm video vào queue
  2. Queue list hiển thị thumbnail, filename, status badge, voice label
  3. Các nút Bắt đầu / Xóa / Tiếp tục hoạt động đúng
  4. Progress bar + log entries cập nhật inline cho mỗi video
**Plans**: 2 plans

Plans:
- [ ] 02-01: Upload API + file handling + drop zone UI
- [ ] 02-02: Queue list rendering + queue actions (start/remove/retry)

### Phase 3: Video Configuration Modal
**Goal**: Full config modal với tất cả options (voice, subtitle, blur, logo, ratio)
**Depends on**: Phase 2
**Requirements**: CONF-01 → CONF-18
**Success Criteria** (what must be TRUE):
  1. Modal mở với video preview + play controls
  2. Tất cả config fields (ngôn ngữ, văn phong, voice, sliders) hoạt động
  3. Blur regions có thể thêm/xóa/kéo thả trên video
  4. Logo ảnh + text có thể kéo thả vị trí trên video preview
  5. Subtitle preview hiển thị trên video theo config
  6. Lưu config qua API, "Áp dụng tất cả" hoạt động
**Plans**: 3 plans

Plans:
- [x] 03-01: Config modal UI (fields, selectors, sliders)
- [x] 03-02: Video preview + blur regions + logo/watermark drag-drop
- [x] 03-03: Save config API + apply-all + voice preview

### Phase 4: Whisper Service
**Goal**: Trích xuất phụ đề từ video bằng Faster-Whisper
**Depends on**: Phase 1
**Requirements**: WHSP-01, WHSP-02, WHSP-03, WHSP-04
**Success Criteria** (what must be TRUE):
  1. Extract audio từ video bằng ffmpeg thành công
  2. Faster-Whisper nhận dạng được giọng nói → tạo subtitle segments
  3. Hỗ trợ auto-detect ngôn ngữ và detect theo config chỉ định
  4. Output JSON có start, end, text cho mỗi segment
**Plans**: 2 plans

Plans:
- [x] 04-01: ffmpeg audio extraction + Faster-Whisper setup
- [x] 04-02: Whisper transcription service + language detection

### Phase 5: Translation & TTS Services
**Goal**: Dịch phụ đề sang tiếng Việt + tạo audio lồng tiếng
**Depends on**: Phase 4
**Requirements**: TRAN-01, TRAN-02, TRAN-03, TRAN-04, TTS-01, TTS-02, TTS-03, TTS-04, TTS-05, TTS-06
**Success Criteria** (what must be TRUE):
  1. DeepSeek API dịch phụ đề sang tiếng Việt theo văn phong
  2. Custom translation prompt hoạt động khi chọn "custom"
  3. Edge TTS tạo audio tiếng Việt với giọng chọn
  4. API `/api/voices` trả về danh sách giọng nói
  5. Preview voice qua API `/api/preview_voice` hoạt động
  6. Tốc độ/âm lượng/pitch điều chỉnh được
**Plans**: 2 plans

Plans:
- [x] 05-01: DeepSeek translation service + translation styles/prompts
- [x] 05-02: Edge TTS + gTTS + Piper TTS service + voice preview API

### Phase 6: Audio & Video Processing
**Goal**: Ghép audio lồng tiếng + xử lý video đầu ra hoàn chỉnh
**Depends on**: Phase 5
**Requirements**: AUDI-01, AUDI-02, AUDI-03, AUDI-04, VIDP-01, VIDP-02, VIDP-03, VIDP-04, VIDP-05, VIDP-06
**Success Criteria** (what must be TRUE):
  1. Demucs tách giọng gốc khỏi nhạc nền
  2. Audio lồng tiếng sync đúng timing với phụ đề
  3. ffmpeg ghép audio mới + burn subtitles + blur + logo vào video
  4. Video output đúng tỉ lệ (original/16:9/9:16)
  5. GPU encoding (NVENC) hoạt động khi có GPU, fallback CPU
**Plans**: 3 plans

Plans:
- [x] 06-01: Demucs voice separation + audio mixing
- [x] 06-02: ffmpeg video processing (hardsub, blur, logo, ratio)
- [x] 06-03: GPU/CPU encoding detection + pipeline integration

### Phase 7: Progress Tracking & Results
**Goal**: SSE realtime progress tracking + result viewer hoàn chỉnh
**Depends on**: Phase 6
**Requirements**: PROG-01, PROG-02, PROG-03, PROG-04, PROG-05, PROG-06, RESU-01, RESU-02, RESU-03, RESU-04, RESU-05
**Success Criteria** (what must be TRUE):
  1. SSE stream cập nhật progress realtime (step, pct, log, subtitle)
  2. 4-step pipeline UI hiển thị đúng trạng thái
  3. Result viewer modal mở với video player + phụ đề sync
  4. Download video output + SRT file hoạt động
  5. Mở thư mục output hoạt động
  6. Pause/Resume job hoạt động
**Plans**: 3 plans

Plans:
- [x] 07-01: SSE progress streaming + 4-step pipeline tracking
- [x] 07-02: Result viewer modal (video player + subtitle sync)
- [x] 07-03: Download + open folder + pause/resume integration

## Progress

| Phase | Plans Complete | Status | Completed |
|-------|----------------|--------|-----------|
| 1. App Foundation | 3/3 | Complete | 2026-03-22 |
| 2. Upload & Queue UI | 2/2 | Complete | 2026-03-22 |
| 3. Video Configuration Modal | 3/3 | Complete | 2026-03-22 |
| 4. Whisper Service | 2/2 | Complete | 2026-03-22 |
| 5. Translation & TTS Services | 2/2 | Complete | 2026-03-22 |
| 6. Audio & Video Processing | 3/3 | Complete | 2026-03-22 |
| 7. Progress Tracking & Results | 3/3 | Complete | 2026-03-22 |
