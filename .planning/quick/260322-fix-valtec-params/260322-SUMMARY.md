# Quick Task: GSD Debug - Sửa lỗi áp dụng thông số tốc độ và âm lượng cho Valtec TTS

## Objective
The user reported that the newly added Valtec TTS voices ("các giọng lồng tiếng mới được thêm vào") were not applying the voice adjustment parameters correctly (speed, volume, pitch), and the preview was still buggy.

## Root Cause
1. **Speed Scaling Logic Inversion**: Valtec uses a `length_scale` where values less than `1.0` correspond to *faster* speech, and greater than `1.0` correspond to *slower*. It was incorrectly interpreting the Edge TTS positive multiplier (e.g. `1.5x`), slowing the voice down by 50% instead of speeding it up.
2. **Missing Volume Control**: Valtec's `synthesize` endpoint does not take a volume parameter natively.
3. **Cache Stale**: Audio preview results generate a `.mp3` with a cache key tied directly to the parameters. The hotfix for the English sample bug from the previous task was overshadowed because the previously generated, buggy audio string was still being served straight from cache.
4. **Pitch Ignored**: Valtec does not naturally support pitch modifications out of the box.

## Fix
- Re-scaled the speed parameter internally for Valtec (`valtec_speed = 1.0 / edge_speed`).
- Injected an `ffmpeg -filter:a volume=...` flag post-processing step for Valtec to explicitly apply the configured volume scaling.
- Bumped the audio preview internal cache key with `_v2` to seamlessly invalidate corrupted old cache entries.
