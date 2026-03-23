# Quick Task: GSD Debug - Sửa tính năng nghe thử cho giọng Valtec

## Objective
The user reported that when previewing the newly added Valtec TTS voices ("các giọng lồng tiếng mới được thêm vào tôi nghe thử không hiểu nó đang nói gì luôn"), the audio sounded completely unintelligible.

## Root Cause
The `_voice_to_lang` helper function inside `tts_service.py` determines the preview text's language by looking at the voice ID. Standard voices use a `lang-REGION-Name` format (e.g. `vi-VN-...`), but the new Valtec voices use IDs starting with `valtec-` (e.g. `valtec-NF`). Splitting by `-` caused the engine to evaluate the language as `valtec`, which resulted in the fallback to English preview text ("Hello, this is a sample voice for preview"). Consequently, an English sentence was passed into a dedicated Vietnamese TTS engine, making it read English words with Vietnamese phonology.

## Fix
Updated the `_voice_to_lang` function to correctly check for the `valtec` prefix and explicitly return `vi` for Vietnamese, so the preview reads "Xin chào, đây là giọng nói mẫu để bạn nghe thử."
