# Plan 03-01 Summary: Config Modal UI — Structure, Fields, Selectors

**Status:** COMPLETE  
**Commit:** 0a0558d  
**Date:** 2026-03-22

## What Was Built

### Task 1: Modal HTML (`index.html`)
- Full config modal overlay (`.modal-overlay`, `.modal-box`) added after `</main>`
- Video preview section: `<video>` element, blur-layer, subtitle-preview overlay, logo-stage with image+text slots
- Mini player controls: progress bar, play/pause button, time displays
- Blur region controls: "Thêm vùng mờ" + "Xóa tất cả" buttons
- Config fields panel:
  - Language selector (6 options: auto, zh, en, ja, ko, vi)
  - Translation style selector (8 options) + custom prompt textarea
  - Dubbing toggle checkbox + dubbing controls div
  - Voice selector with 3 `<optgroup>` (vi-VN: 2, zh-CN: 4, en-US: 6 = 12 total)
  - SmartVoice checkbox
  - 4 range sliders: speed, voice vol, pitch, original vol
  - Voice preview button
  - Ratio selector (3 options)
  - Logo section: file input, size slider, text input, text size slider, color picker
  - Subtitle hardsub: toggle, position, size, color, outline
- Footer: "Áp dụng tất cả", "Hủy", "Lưu cấu hình" buttons

### Task 2: Modal CSS (`style.css`, +196 lines)
- `.modal-overlay` with fixed fullscreen + backdrop blur + fadeIn animation
- `.modal-box` with max-width 1100px, 92vh height, flex column
- `.modal-body` split: left preview (420px, scroll) + right fields (flex-1, scroll)
- Blur rect with drag handle, delete button, resize handle
- Video player controls, progress bar, time display
- All form elements: custom-select, select-arrow, custom-textarea, custom-input, custom-range, custom-checkbox, color-picker, logo-file-row
- `.btn-danger` class

### Task 3: Modal JS (`main.js`, +490 lines)
- `openConfig(videoId)` — opens modal, pre-fills form from saved config or defaults
- `closeModal()` — hides modal, pauses video, clears state
- `writeConfigToForm(cfg)` + `readConfigFromForm()` — bidirectional form sync
- Form helpers: `setVal/getVal/setChk/getChk/setRange/toggleSection`
- `initSliderListeners()` — realtime slider label updates (7 sliders)
- `initToggleListeners()` — show/hide custom prompt, dubbing controls, subtitle options, subtitle preview
- `initVideoPlayer()` — play/pause, progress bar, time display, seek
- Blur regions: `addBlurRegion`, `addBlurRectToDOM`, `makeDraggable`, `updateBlurCount`
- Logo: `initLogoHandlers` (upload, size, clear), `updateLogoTextPreview` (text, size, color)
- `updateSubtitlePreview()` — position, size, color, outline on video
- `saveConfig()` → POST `/api/save_config`
- `applyConfigAll()` → POST `/api/apply_config_all`
- `initModal()` — wires all event listeners

## Deviations
- **Plans 03-01, 03-02, 03-03 implemented in one commit** to avoid redundant file edits (all touch the same files)

## Self-Check
- [x] Modal opens from "⚙️ Cấu hình" button
- [x] 12 voices in optgroup dropdown
- [x] Sliders update display values in realtime
- [x] All toggles show/hide sections
- [x] Blur regions draggable + resizable + deletable
- [x] Logo image + text draggable on video preview
- [x] Subtitle preview updates in realtime
- [x] Save → API → close modal → refresh queue
- [x] Apply all → API → shows count
