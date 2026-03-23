"""
Whisper Service — Audio extraction + speech recognition using Faster-Whisper.
Phase 4: WHSP-01, WHSP-02, WHSP-03, WHSP-04
"""

import os
import json
import subprocess
import logging

logger = logging.getLogger(__name__)


class WhisperServiceError(Exception):
    """Bilingual error: Vietnamese message + technical detail."""
    def __init__(self, message_vi, technical_detail=None):
        self.message_vi = message_vi
        self.technical_detail = technical_detail
        full = f"{message_vi}\n[Technical] {technical_detail}" if technical_detail else message_vi
        super().__init__(full)


class WhisperService:
    def __init__(self, output_dir):
        self.output_dir = output_dir
        self.model = None
        self.model_size = 'small'
        self.device = None
        self.compute_type = None
        os.makedirs(output_dir, exist_ok=True)

    # ─── Audio Extraction (WHSP-01) ─────────────────────
    def extract_audio(self, video_path, video_id, log_callback=None):
        """Extract audio from video using ffmpeg → WAV 16kHz mono."""
        out_dir = os.path.join(self.output_dir, video_id)
        os.makedirs(out_dir, exist_ok=True)
        audio_path = os.path.join(out_dir, 'audio.wav')

        # Skip if already extracted
        if os.path.exists(audio_path) and os.path.getsize(audio_path) > 1024:
            if log_callback:
                log_callback("⏩ Audio đã được tách trước đó, bỏ qua")
            return audio_path

        if log_callback:
            log_callback("⏳ Đang tách audio từ video...")

        cmd = [
            'ffmpeg', '-y', '-i', video_path,
            '-vn', '-acodec', 'pcm_s16le', '-ar', '16000', '-ac', '1',
            audio_path
        ]

        try:
            result = subprocess.run(
                cmd, capture_output=True, text=True, timeout=300
            )
            if result.returncode != 0:
                raise WhisperServiceError(
                    "❌ Lỗi tách audio — ffmpeg thất bại",
                    f"ffmpeg exit code: {result.returncode}\nstderr: {result.stderr[:500]}"
                )
        except subprocess.TimeoutExpired:
            raise WhisperServiceError(
                "❌ Lỗi tách audio — quá thời gian (>5 phút)",
                "ffmpeg timeout after 300s"
            )
        except FileNotFoundError:
            raise WhisperServiceError(
                "❌ Không tìm thấy ffmpeg — hãy cài đặt ffmpeg",
                "ffmpeg not found in PATH"
            )

        if not os.path.exists(audio_path) or os.path.getsize(audio_path) < 1024:
            raise WhisperServiceError(
                "❌ Lỗi tách audio — file output rỗng",
                f"Output file missing or too small: {audio_path}"
            )

        # Get audio duration for log
        duration_s = self._get_audio_duration(audio_path)
        if log_callback:
            log_callback(f"✅ Tách audio thành công ({duration_s:.1f}s)")

        return audio_path

    def _get_audio_duration(self, audio_path):
        """Get audio duration in seconds using ffprobe."""
        try:
            result = subprocess.run(
                ['ffprobe', '-v', 'error', '-show_entries', 'format=duration',
                 '-of', 'default=noprint_wrappers=1:nokey=1', audio_path],
                capture_output=True, text=True, timeout=10
            )
            return float(result.stdout.strip())
        except Exception:
            return 0.0

    # ─── Device Detection ───────────────────────────────
    def _detect_device(self):
        """Auto-detect best device and compute type."""
        try:
            import torch
            if torch.cuda.is_available():
                try:
                    # Test CUDA memory allocation
                    torch.cuda.mem_get_info(0)
                    return 'cuda', 'float16'
                except Exception:
                    return 'cpu', 'int8'
        except ImportError:
            pass
        return 'cpu', 'int8'

    # ─── Model Loading ──────────────────────────────────
    def _load_model(self, device=None, compute_type=None, log_callback=None):
        """Load or reload Faster-Whisper model."""
        from faster_whisper import WhisperModel

        if device is None or compute_type is None:
            device, compute_type = self._detect_device()

        self.device = device
        self.compute_type = compute_type

        if log_callback:
            log_callback(f"⏳ Đang khởi tạo Whisper (model: {self.model_size}, {device}: {compute_type})...")

        self.model = WhisperModel(
            self.model_size,
            device=device,
            compute_type=compute_type
        )

    # ─── Transcription (WHSP-02, WHSP-03, WHSP-04) ─────
    def transcribe(self, audio_path, video_id, lang=None, log_callback=None):
        """Transcribe audio to subtitle segments. Returns list of {start, end, text}."""
        json_path = os.path.join(self.output_dir, video_id, 'subtitles.json')

        # Skip if already transcribed (WHSP-03: re-process optimization)
        if os.path.exists(json_path):
            if log_callback:
                log_callback("⏩ Phụ đề đã có sẵn, bỏ qua Whisper")
            with open(json_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            return data.get('segments', [])

        # Load model if needed
        if self.model is None:
            self._load_model(log_callback=log_callback)

        # Language parameter (WHSP-04)
        language = None if (lang is None or lang == 'auto') else lang

        if log_callback:
            lang_display = language or 'auto-detect'
            log_callback(f"⏳ Đang nhận dạng giọng nói (ngôn ngữ: {lang_display})...")

        # Run transcription
        segments_iter, info = self.model.transcribe(
            audio_path,
            language=language,
            beam_size=5,
            vad_filter=True
        )

        # Collect segments with progress
        result = []
        total_duration = getattr(info, 'duration', 0) or 0

        for i, seg in enumerate(segments_iter):
            result.append({
                'start': round(seg.start, 3),
                'end': round(seg.end, 3),
                'text': seg.text.strip()
            })
            # Progress logging every 10 segments
            if log_callback and total_duration > 0 and (i + 1) % 10 == 0:
                pct = min(100, int((seg.end / total_duration) * 100))
                log_callback(f"⏳ Đang nhận dạng giọng nói... ({pct}%)")

        detected_lang = getattr(info, 'language', 'unknown')

        if log_callback:
            log_callback(f"✅ Hoàn thành nhận dạng — {len(result)} segments, ngôn ngữ: {detected_lang}")

        # Save to JSON (WHSP-03)
        output_data = {
            'lang': detected_lang,
            'model': self.model_size,
            'device': self.device,
            'compute_type': self.compute_type,
            'segments': result
        }
        os.makedirs(os.path.dirname(json_path), exist_ok=True)
        with open(json_path, 'w', encoding='utf-8') as f:
            json.dump(output_data, f, ensure_ascii=False, indent=2)

        return result

    # ─── Transcription with Auto-Retry ──────────────────
    def transcribe_with_retry(self, audio_path, video_id, lang=None, log_callback=None):
        """Transcribe with automatic fallback on failure."""
        try:
            return self.transcribe(audio_path, video_id, lang, log_callback)
        except WhisperServiceError:
            raise  # Don't retry our own controlled errors (e.g., file not found)
        except Exception as first_error:
            # Determine fallback configuration
            prev_device = self.device or 'unknown'
            prev_compute = self.compute_type or 'unknown'

            if prev_device == 'cuda' and prev_compute == 'float16':
                fallback_device, fallback_compute = 'cuda', 'int8'
            elif prev_device == 'cuda':
                fallback_device, fallback_compute = 'cpu', 'int8'
            else:
                # Already on CPU — no further fallback
                raise WhisperServiceError(
                    "❌ Lỗi nhận dạng giọng nói — không thể fallback thêm",
                    str(first_error)
                )

            if log_callback:
                log_callback(
                    f"⚠️ Lỗi nhận dạng, đang thử lại với cấu hình nhẹ hơn...\n"
                    f"[Technical] {type(first_error).__name__}: {str(first_error)[:200]}"
                )

            # Reset model and retry
            self.model = None

            # Remove partial subtitles.json if exists
            json_path = os.path.join(self.output_dir, video_id, 'subtitles.json')
            if os.path.exists(json_path):
                os.remove(json_path)

            try:
                self._load_model(
                    device=fallback_device,
                    compute_type=fallback_compute,
                    log_callback=log_callback
                )
                return self.transcribe(audio_path, video_id, lang, log_callback)
            except Exception as second_error:
                raise WhisperServiceError(
                    "❌ Lỗi nhận dạng giọng nói — retry cũng thất bại",
                    f"First: {type(first_error).__name__}: {str(first_error)[:150]}\n"
                    f"Retry: {type(second_error).__name__}: {str(second_error)[:150]}"
                )
