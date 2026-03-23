---
phase: 6
title: "Audio & Video Processing"
created: "2026-03-22"
gray_areas_discussed: 4
---

# Phase 6 Context: Audio & Video Processing

<domain>
## Phase Boundary

Tách giọng gốc (Demucs) + ghép audio lồng tiếng + xử lý video đầu ra hoàn chỉnh.
Requirements: AUDI-01 → AUDI-04, VIDP-01 → VIDP-06.

- Demucs tách vocals/accompaniment → giữ nhạc nền
- Ghép TTS audio lồng tiếng + nhạc nền (sync timing)
- ffmpeg: hardsub, blur regions, logo/text watermark, ratio
- GPU encoding (NVENC) với CPU fallback
- Thay thế mock Step 5 (Merge) trong pipeline

</domain>

## Prior Decisions Applied
- `output/{id}/tts/{0000..N}.mp3` — TTS per-segment (Phase 5)
- `output/{id}/translated_subtitles.json` — phụ đề đã dịch (Phase 5)
- Config modal: blur `{x,y,w,h}`, logo `{x,y}`, subtitle style, ratio (Phase 3)
- Pipeline: `process_video_pipeline()` — Step 5 Merge still mock

---

<decisions>
## Implementation Decisions

### 1. Demucs — Tách giọng gốc (AUDI-01)
- **Model:** `htdemucs` — nhanh, chất lượng tốt
- **Optional:** Toggle "Giữ nhạc nền gốc" trong config. Nếu tắt → skip Demucs, chỉ TTS thay audio
- **CPU mode:** Vẫn chạy Demucs trên CPU, cảnh báo: "⚠️ Demucs đang chạy trên CPU, có thể mất 5-10 phút..."
- **Output:** `output/{id}/demucs/vocals.wav` + `output/{id}/demucs/no_vocals.wav`
- **Auto-install:** Tự download model `htdemucs` lần đầu chạy

### 2. Audio Mixing & Sync (AUDI-02, AUDI-03, AUDI-04)
- **Ghép audio:** Overlay TTS lên nhạc nền (Demucs output `no_vocals.wav`)
- **Timing sync:** Speed up TTS segment (max 1.5x) khi dài hơn khoảng timing gốc
- **Tỉ lệ âm lượng mặc định:** 30% nhạc nền : 100% TTS
- **Fade:** 50ms fade in/out giữa các segment TTS để tránh pop/click
- **Output:** `output/{id}/final_audio.wav`

### 3. ffmpeg Video Processing (VIDP-01 → VIDP-05)

**Thứ tự filter chain: Blur → Logo/Watermark → Hardsub → Ratio**

**Subtitle (hardsub) — VIDP-02:**
- Font: Arial/Roboto, trắng viền đen, cỡ 24, bottom center
- Hardcode mặc định đẹp, user có thể tùy chỉnh trong config modal

**Blur regions — VIDP-03:**
- Format config: `{x, y, w, h}` → ffmpeg `boxblur` filter
- **THÊM: Thanh điều chỉnh độ mờ blur** — slider trong config modal, value 1-20 (default: 10)

**Logo — VIDP-04:**
- **Hỗ trợ 2 loại:**
  1. **Ảnh PNG/JPG** — overlay bằng ffmpeg `overlay` filter, vị trí từ config `{x, y}`
  2. **Text watermark** — ffmpeg `drawtext` filter
- **THÊM: Chế độ text watermark di chuyển (DVD bouncing effect)**
  - Text watermark bounce ngẫu nhiên quanh màn hình như logo DVD xưa
  - ffmpeg `drawtext` với `x` và `y` dùng expression `mod()` để tạo bounce
  - Toggle: "Watermark di chuyển" ON/OFF trong config

**Ratio — VIDP-05:**
- User chọn `original/16:9/9:16` trong config
- `original`: giữ nguyên
- `16:9`: pad (add black bars) or crop
- `9:16`: pad (add black bars) or crop — cho vertical video TikTok/Douyin

### 4. Video Output & Encoding (VIDP-06)
- **GPU encoding:** Tự detect NVENC → fallback `libx264`
  - Check: `ffmpeg -encoders | grep nvenc`
  - Nếu có → `h264_nvenc`, nếu không → `libx264`
- **Codec:** H.264 (tương thích rộng, mọi device)
- **Quality:** CRF 23 (default)
- **Output:** `output/{id}/output_video.mp4`

### Claude's Discretion
- Demucs Python API usage details
- ffmpeg filter chain expression syntax
- Audio speed adjustment implementation
- DVD bounce math expression for drawtext

</decisions>

<canonical_refs>
## Canonical References

### Prior Phase Context
- `.planning/phases/05-translation-tts-services/05-CONTEXT.md` — TTS output format
- `.planning/phases/04-whisper-service/04-CONTEXT.md` — Pipeline structure
- `.planning/phases/03-config-modal/03-CONTEXT.md` — Config fields, blur, logo

### Existing Code
- `src/tool_transdouyin/app.py` — `process_video_pipeline()`, mock Merge step (Step 5)
- `src/tool_transdouyin/services/tts_service.py` — per-segment output paths
- `src/tool_transdouyin/services/whisper_service.py` — `extract_audio()` audio path

</canonical_refs>

<code_context>
## Code Integration Points

### Pipeline (app.py)
- Lines ~214-217: mock Merge step → replace with real audio+video processing
- Need: `audio_service` and `video_service` instances
- Error handlers: `AudioServiceError`, `VideoServiceError`

### Config Fields (from Phase 3)
- `config.blur_regions` — list of `{x, y, w, h}`
- `config.blur_intensity` — **NEW** slider value (1-20, default 10)
- `config.logo_path` — path to logo image
- `config.logo_x`, `config.logo_y` — logo position
- `config.text_watermark` — watermark text string
- `config.watermark_bounce` — **NEW** toggle for DVD bounce effect
- `config.ratio` — `original/16:9/9:16`

### Dependencies to Install
- `demucs` — AI voice separation
- `torch` — Demucs requires PyTorch (already needed for Whisper)
- `pydub` — audio mixing/manipulation
- `ffmpeg` — already required

</code_context>

<deferred>
## Deferred Ideas

- Custom subtitle font selection UI → v2
- Multiple blur region presets → v2
- Audio noise reduction → v2
- Video quality presets (fast/medium/slow) → v2

</deferred>

---

*Phase: 06-audio-video-processing*
*Context gathered: 2026-03-22*
