---
phase: 5
title: "Translation & TTS Services"
created: "2026-03-22"
gray_areas_discussed: 4
---

# Phase 5 Context: Translation & TTS Services

<domain>
## Phase Boundary

Dịch phụ đề sang tiếng Việt + tạo audio lồng tiếng. Requirements: TRAN-01 → TRAN-04, TTS-01 → TTS-06.
- Dịch phụ đề từ `subtitles.json` (Phase 4 output)
- Output `translated_subtitles.json` giữ nguyên timing
- Tạo audio lồng tiếng per-segment bằng Edge TTS
- Voice preview API + danh sách voice động
- Thay thế mock steps (translate + TTS) trong pipeline thật

</domain>

## Prior Decisions Applied
- `subtitles.json` output: `{lang, segments: [{start, end, text}]}` (Phase 4)
- Config modal: `lang`, `style`, `voice`, `dubbing` toggle, speed/volume/pitch (Phase 3)
- 12 hardcoded voices → Phase 5 sẽ thay bằng danh sách động từ Edge TTS
- Pipeline: `process_video_pipeline()` trong `app.py` — thay mock translate + TTS

---

<decisions>
## Implementation Decisions

### 1. Translation API — Chain miễn phí, tự động fallback

**YÊU CẦU QUAN TRỌNG: Tất cả API phải miễn phí.**

Thay thế DeepSeek API bằng chain 3 tầng dịch thuật miễn phí:

| Priority | Engine | Free Quota | Chất lượng | Ghi chú |
|----------|--------|-----------|-----------|---------|
| 1 (chính) | **DeepL API Free** | 500K chars/tháng | ⭐⭐⭐⭐⭐ | Đăng ký tại api-free.deepl.com, key lưu `.env` |
| 2 (fallback) | **Google Translate** (via `deep-translator`) | Không giới hạn | ⭐⭐⭐⭐ | Unofficial API, miễn phí hoàn toàn |
| 3 (backup) | **MyMemory API** | 5000 chars/ngày (anonymous) | ⭐⭐⭐ | Không cần key, REST API |

**Cơ chế fallback:**
- Bắt đầu với DeepL. Nếu hết quota (HTTP 456) → **thông báo user** + tự chuyển Google Translate
- Nếu Google Translate fail → chuyển MyMemory
- Nếu tất cả fail → giữ nguyên text gốc + đánh dấu `[UNTRANSLATED]`
- Thông báo trong log khi chuyển engine: "⚠️ DeepL hết quota tháng, chuyển sang Google Translate"

**API key storage:**
- DeepL key lưu trong file `.env`: `DEEPL_API_KEY=xxx`
- Load bằng `python-dotenv`
- Google Translate + MyMemory: không cần key

### 2. Translation — Chất lượng & xử lý lỗi
- **Batch translation:** Gom 20-30 segments/request. Format JSON `[{id, text}]` → `[{id, translated}]`
- **Retry:** 2 lần khi fail. Nếu vẫn fail → giữ text gốc + đánh dấu `[UNTRANSLATED]`
- **Prompt template theo văn phong:** System prompt dạng template, thay `{style}`:
  - `default` → "Dịch tự nhiên, chính xác"
  - `movie` → "Dịch phong cách phim, cảm xúc, tự nhiên"
  - `vlog` → "Dịch giọng vui vẻ, gần gũi, như người Việt nói"
  - `sports` → "Dịch phong cách thể thao, năng động"
  - `nature` → "Dịch phong cách khoa học thiên nhiên, rõ ràng"
  - `science` → "Dịch phong cách khoa học, chính xác"
  - `product` → "Dịch phong cách review sản phẩm, thuyết phục"
  - `custom` → User nhập prompt tự do
- **Note:** Style prompts chỉ áp dụng cho DeepL (qua glossary) và Google (via context). MyMemory chỉ dịch thẳng.
- **Output:** Ghi `translated_subtitles.json` vào `output/{video_id}/`
  - Format: `{lang_src, lang_dst, engine_used, segments: [{start, end, text, translated_text}]}`
  - Giữ nguyên timing gốc (TRAN-04)

### 3. TTS Engine Priority & Fallback
- **Engine mặc định:** Edge TTS (remote, miễn phí, neural voices)
- **Fallback chain:** Edge TTS → gTTS → Piper TTS
  - Edge fail (network) → tự động thử gTTS
  - gTTS fail → thử Piper (nếu đã cài)
  - Tất cả fail → báo lỗi
- **Piper TTS:** Hỗ trợ OPTIONAL. **Auto-install:** Tự tải Piper binary + Vietnamese model khi user chọn Piper voice lần đầu
- **Output per-segment:** Mỗi segment → 1 file WAV riêng trong `output/{video_id}/tts/{segment_index}.wav`
- **Tốc độ/âm lượng/pitch:** Áp dụng từ config (TTS-05)

### 4. Voice Preview — `/api/preview_voice`
- **Tạo on-demand:** Khi user click "Nghe thử" → gọi TTS tạo audio từ câu mẫu
- **Câu mẫu theo ngôn ngữ:**
  - vi-VN: "Xin chào, đây là giọng nói mẫu"
  - zh-CN: "你好，这是语音示例"
  - en-US: "Hello, this is a sample voice"
- **Cache:** Lưu trong `temp/voice_preview/{voice_id}.mp3`. Tạo 1 lần, dùng lại đến khi app đóng
- **Response:** Trả file audio MP3 trực tiếp. Frontend dùng `<audio>` element phát
- **Dynamic voice list:** API `/api/voices` trả danh sách thật từ Edge TTS (thay 12 hardcoded). Grouped by language

### Claude's Discretion
- Cấu trúc translation prompt chi tiết
- Edge TTS async implementation details
- Piper model download logic
- Cách phân tách file services (1 file hay nhiều file)

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Project
- `.planning/PROJECT.md` — Project vision, tech stack
- `.planning/REQUIREMENTS.md` §Translate Service (TRAN-01→04), §TTS Service (TTS-01→06)
- `.planning/ROADMAP.md` §Phase 5

### Prior Phase Context
- `.planning/phases/04-whisper-service/04-CONTEXT.md` — Whisper output format, pipeline structure
- `.planning/phases/03-config-modal/03-CONTEXT.md` — Voice list, config storage, lang/style selection

### Existing Code
- `src/tool_transdouyin/app.py` — `process_video_pipeline()`, mock translate/TTS steps to replace
- `src/tool_transdouyin/services/whisper_service.py` — Output format reference (`subtitles.json`)
- `src/tool_transdouyin/services/queue_service.py` — Queue item structure, `update_status()`

</canonical_refs>

<code_context>
## Existing Code Insights

### Integration Points
- `app.py` line ~200: mock translate step → replace with real translation
- `app.py` line ~205: mock TTS step → replace with real TTS
- `app.py` route `/api/voices` → currently returns hardcoded list (12 voices)
- Config modal: `config.voice`, `config.style`, `config.dubbing`, `config.speed`, `config.volume`, `config.pitch`

### Reusable Assets
- `queue_service.update_status(id, status, progress, log_entry)` — logging
- `whisper_service.py` patterns — fallback chain, bilingual errors, JSON output
- `output/{video_id}/` directory structure — subtitles.json already here

### Dependencies to Install
- `edge-tts` — Edge TTS Python library (async)
- `gTTS` — Google Text-to-Speech
- `deep-translator` — Multi-engine translation (Google, DeepL, MyMemory)
- `python-dotenv` — .env file loading
- `piper-tts` — (optional, auto-install)

</code_context>

<specifics>
## Specific Ideas

- Tất cả API phải miễn phí — KHÔNG có API key trả phí
- DeepL Free quota 500K chars/tháng — hiển thị cảnh báo khi gần hết
- Log song ngữ (VN + technical) giống Phase 4
- Voice list động thay hardcoded — grouped by language `<optgroup>`

</specifics>

<deferred>
## Deferred Ideas

- Multi-language output (dịch nhiều ngôn ngữ cùng lúc) → v2 (ADV-04)
- Voice cloning / custom voice training → v2+
- Offline translation model (MarianMT) → v2

</deferred>

---

*Phase: 05-translation-tts-services*
*Context gathered: 2026-03-22*
