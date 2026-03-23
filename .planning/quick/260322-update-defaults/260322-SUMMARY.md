# Quick Task: Cập nhật giá trị mặc định cho video mới

## Objective
The user requested that the default configurations for newly added videos match specific values:
- Bật giọng lồng tiếng: Checked
- Giọng lồng tiếng: HoaiMy (Nữ)
- SmartVoice: Checked
- Tốc độ: 1.50x
- Âm lượng giọng: 120%
- Pitch: 0.50
- Âm lượng gốc: 20%

## Implementation
1. **Frontend Updates (`main.js`)**:
   - Modified `DEFAULT_CONFIG` to include the requested new default values (`smartVoice: true`, `rate: 150`, `voiceVol: 120`, `origVol: 20`).
   - Updated the fallback thresholds in `writeConfigToForm` to reflect these new defaults appropriately.

2. **Backend Logic Corrections (`app.py`, `tts_service.py`, `audio_service.py`)**:
   - Fixed the mismatch between JavaScript payload names and Python configuration extractors (`smartVoice` vs `keep_background`, `dubbingEnabled` vs `dubbing`, `customPrompt` vs `custom_prompt`).
   - Modified `tts_service.py` to use `rate=1.5` and `volume=120` as fallbacks if parsing an empty config payload.
   - Fixed `audio_service.py` background volume scaling; previously it was hardcoded strictly to `0.3` ignoring `origVol` completely. Now computes it dynamically from JS requests.
