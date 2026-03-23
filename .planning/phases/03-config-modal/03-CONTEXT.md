---
phase: 3
title: "Video Configuration Modal"
created: "2026-03-22"
gray_areas_discussed: 3
---

# Phase 3 Context: Video Configuration Modal

## Phase Boundary (from ROADMAP)
Full config modal with all options: voice, subtitle, blur, logo, ratio. Requirements: CONF-01 → CONF-18.

## Prior Decisions Applied
- UI cloned from original VideoTransAI (`index.html` lines 146-377)
- In-memory queue already has `config: {}` dict per video (Phase 2)
- Phase 3 is UI-only — actual backend services (TTS, Whisper) come in Phase 4-5

---

## Implementation Decisions

### 1. Video Preview — Clone 100% giống gốc
- **Video player:** `<video>` element thật trong modal + play/pause controls, progress bar, time display
- **Blur regions:** Kéo thả trực quan trên video preview. Nút "Thêm vùng mờ" + "Xóa tất cả"
- **Logo ảnh + text:** Draggable trên khung preview. Logo ảnh upload + slider size. Logo text input + slider size + color picker
- **Subtitle preview:** Overlay trên video (`position: absolute`). Text mẫu theo config (size, color, outline)
- **Reference:** Original `index.html` lines 155-186, 298-335, 337-370

### 2. Voice List — 12 hardcoded voices, free only
Danh sách grouped bằng `<optgroup>`. Nút "Nghe thử" → stub alert. Khi Phase 5 TTS implement, sẽ load danh sách động thay thế.

Tất cả voices từ **Edge TTS (Microsoft)** — miễn phí, chất lượng cao, neural.

#### 🇻🇳 vi-VN (2 giọng — tất cả giọng vi-VN có sẵn)
| ID | Display Name | Mô tả |
|----|-------------|-------|
| vi-VN-HoaiMyNeural | HoaiMy (Nữ) | "Chị Google" — giọng nữ phổ biến nhất VN |
| vi-VN-NamMinhNeural | NamMinh (Nam) | Giọng nam review, thuyết minh |

#### 🇨🇳 zh-CN (4 giọng — hot cho dịch video Trung)
| ID | Display Name | Mô tả |
|----|-------------|-------|
| zh-CN-XiaoxiaoNeural | Xiaoxiao (Nữ) | Giọng nữ TQ phổ biến nhất — warm, friendly |
| zh-CN-YunxiNeural | Yunxi (Nam) | Giọng nam trẻ — vlog, narration |
| zh-CN-XiaoyiNeural | Xiaoyi (Nữ) | Giọng nữ trẻ — energetic, TikTok/Douyin |
| zh-CN-YunjianNeural | Yunjian (Nam) | Giọng nam trầm — phim tài liệu, review |

#### 🇺🇸 en-US (6 giọng — trending quốc tế)
| ID | Display Name | Mô tả |
|----|-------------|-------|
| en-US-JennyNeural | Jenny (Female) | Professional — default, dễ nghe |
| en-US-GuyNeural | Guy (Male) | Deep male — narration, documentary |
| en-US-AriaNeural | Aria (Female) | Energetic — vlog, product review |
| en-US-DavisNeural | Davis (Male) | Calm narrator — podcast style |
| en-US-SaraNeural | Sara (Female) | Warm — storytelling |
| en-US-TonyNeural | Tony (Male) | Casual — YouTube, social media |

### 3. Lưu cấu hình & "Áp dụng tất cả"
- **Storage:** In-memory `queue[video_id]['config']`. API `/api/save_config` cập nhật dict
- **"Áp dụng tất cả":** Chỉ video status = `uploaded` / `queued`
- **Pre-fill:** Mở lại modal → pre-fill từ config đã lưu. Chưa có config → default values

---

## Code Context
- `queue_service.queue[video_id]['config']` — dict sẵn có
- `openConfig(id)` stub trong `main.js` — sẽ wire vào modal
- Original modal HTML: `VideoTransAI/.../static/index.html` lines 146-377
- Original modal CSS/JS: same directory

## Deferred Ideas
- Dynamic voice list → Phase 5
- Voice preview audio → Phase 5
- Config presets → v2 (ADV-03)
