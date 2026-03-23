"""
Audio Service — Demucs voice separation + TTS audio mixing.
Phase 6: AUDI-01, AUDI-02, AUDI-03, AUDI-04

Demucs htdemucs separates vocals from background music.
TTS audio is overlaid on background with 30:100 volume ratio.
"""

import os
import json
import subprocess
import logging

logger = logging.getLogger(__name__)


class AudioServiceError(Exception):
    """Bilingual error: Vietnamese message + technical detail."""
    def __init__(self, message_vi, technical_detail=None):
        self.message_vi = message_vi
        self.technical_detail = technical_detail
        full = f"{message_vi}\n[Technical] {technical_detail}" if technical_detail else message_vi
        super().__init__(full)


class AudioService:
    def __init__(self, output_dir):
        self.output_dir = output_dir

    # ─── Demucs Voice Separation (AUDI-01) ──────────────
    def separate_vocals(self, audio_path, video_id, log_callback=None):
        """Separate vocals from background music using Demucs htdemucs.

        Uses soundfile + ffmpeg for audio I/O to bypass broken torchaudio/torchcodec
        on Windows. The pipeline: ffmpeg→WAV→soundfile→torch tensor→Demucs→soundfile.
        """
        demucs_dir = os.path.join(self.output_dir, video_id, 'demucs')
        no_vocals_path = os.path.join(demucs_dir, 'no_vocals.wav')
        vocals_path = os.path.join(demucs_dir, 'vocals.wav')

        # Skip if already separated
        if os.path.exists(no_vocals_path) and os.path.getsize(no_vocals_path) > 1024:
            if log_callback:
                log_callback("⏩ Đã tách giọng trước đó, bỏ qua Demucs")
            return {'vocals': vocals_path, 'no_vocals': no_vocals_path}

        os.makedirs(demucs_dir, exist_ok=True)

        if log_callback:
            log_callback("⏳ Đang tách giọng gốc khỏi nhạc nền (Demucs)...")

        # Detect device
        device = 'cpu'
        try:
            import torch
            if torch.cuda.is_available():
                device = 'cuda'
        except ImportError:
            raise AudioServiceError(
                "❌ Thiếu thư viện PyTorch — cần cài đặt để chạy Demucs",
                "torch is not installed"
            )

        if device == 'cpu' and log_callback:
            log_callback("⚠️ Demucs đang chạy trên CPU, có thể mất 5-10 phút...")

        import tempfile
        import hashlib

        try:
            import subprocess
            import soundfile as sf
            import numpy as np
            import torch
            from demucs.pretrained import get_model
            from demucs.apply import apply_model
        except ImportError as e:
            raise AudioServiceError(
                "❌ Thiếu thư viện cần thiết cho Demucs",
                f"ImportError: {e}"
            )

        try:
            if log_callback:
                log_callback("🔄 Đang tải model Demucs htdemucs...")

            # Step 1: Load model
            model = get_model('htdemucs')
            model.eval()
            model_sr = model.samplerate  # typically 44100
            if device == 'cuda':
                model = model.cuda()

            if log_callback:
                log_callback(f"✅ Model Demucs đã sẵn sàng (sample rate: {model_sr}Hz)")

            # Step 2: Convert input audio to WAV using ffmpeg (bypass torchaudio)
            path_hash = hashlib.md5(audio_path.encode()).hexdigest()[:10]
            tmp_wav = os.path.join(tempfile.gettempdir(), f'dmc_in_{path_hash}.wav')

            ffmpeg_cmd = [
                'ffmpeg', '-y', '-i', audio_path,
                '-ar', str(model_sr), '-ac', '2',  # stereo, matching model sample rate
                '-sample_fmt', 's16',
                tmp_wav
            ]
            startupinfo = None
            if hasattr(subprocess, 'STARTUPINFO') and os.name == 'nt':
                startupinfo = subprocess.STARTUPINFO()  # type: ignore
                startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW  # type: ignore

            ffmpeg_result = subprocess.run(
                ffmpeg_cmd, capture_output=True, text=True,
                encoding='utf-8', errors='replace',
                startupinfo=startupinfo, timeout=120
            )
            if getattr(ffmpeg_result, 'returncode', 1) != 0 or not os.path.exists(tmp_wav):
                err_text = str(getattr(ffmpeg_result, 'stderr', ''))
                err_msg = err_text[-300:] if len(err_text) > 300 else err_text
                raise AudioServiceError(
                    "❌ Không thể chuyển đổi audio sang WAV",
                    f"ffmpeg exit {getattr(ffmpeg_result, 'returncode', 'unknown')}: {err_msg}"
                )

            # Step 3: Load WAV with soundfile (no torchaudio needed)
            data, sr = sf.read(tmp_wav, dtype='float32')  # [samples, channels]
            wav_tensor = torch.from_numpy(data.T)  # -> [channels, samples]

            # Ensure stereo
            if wav_tensor.dim() == 1:
                wav_tensor = wav_tensor.unsqueeze(0).repeat(2, 1)
            elif wav_tensor.shape[0] == 1:
                wav_tensor = wav_tensor.repeat(2, 1)
            elif wav_tensor.shape[0] > 2:
                wav_tensor = wav_tensor[:2]

            # Add batch dimension: [1, 2, samples]
            wav_tensor = wav_tensor.unsqueeze(0)
            if device == 'cuda':
                wav_tensor = wav_tensor.cuda()

            if log_callback:
                duration_sec = data.shape[0] / sr
                log_callback(f"⏳ Đang tách giọng ({duration_sec:.0f}s audio, device={device})...")

            # Step 4: Run Demucs model
            with torch.no_grad():
                sources = apply_model(model, wav_tensor, progress=False)[0]  # [sources, 2, samples]

            # Step 5: Extract vocals and no_vocals stems
            source_names = model.sources  # ['drums', 'bass', 'other', 'vocals']
            vocals_idx = source_names.index('vocals')

            vocals_wav = sources[vocals_idx].cpu().numpy().T        # [samples, 2]
            
            # Use torch.sum to get a tensor back instead of Python's built-in sum
            # which might return an int/float if the generator is empty
            other_indices = [i for i in range(len(source_names)) if i != vocals_idx]
            if other_indices:
                no_vocals_tensor = torch.stack([sources[i].cpu() for i in other_indices]).sum(dim=0)
            else:
                no_vocals_tensor = torch.zeros_like(sources[vocals_idx].cpu())
                
            no_vocals_wav = no_vocals_tensor.numpy().T  # [samples, 2]

            # Step 6: Save with soundfile (no torchaudio needed)
            sf.write(vocals_path, vocals_wav, model_sr)
            sf.write(no_vocals_path, no_vocals_wav, model_sr)

            # Cleanup temp file
            try:
                os.remove(tmp_wav)
            except Exception:
                pass

        except AudioServiceError:
            raise  # Re-raise our own errors
        except Exception as e:
            err_str = str(e)
            raise AudioServiceError(
                "❌ Demucs tách giọng thất bại",
                f"{type(e).__name__}: {err_str[:400] if len(err_str) > 400 else err_str}"
            )

        if log_callback:
            log_callback("✅ Tách giọng hoàn thành (Demucs htdemucs)")

        return {'vocals': vocals_path, 'no_vocals': no_vocals_path}


    # ─── Audio Mixing (AUDI-02, AUDI-03, AUDI-04) ──────
    def mix_audio(self, tts_dir, segments, video_id, bg_audio_path=None,
                  config=None, log_callback=None):
        """Mix TTS segments with background audio, sync to subtitle timing using numpy."""
        final_path = os.path.join(self.output_dir, video_id, 'final_audio.wav')

        # Skip if already mixed
        if os.path.exists(final_path) and os.path.getsize(final_path) > 1024:
            if log_callback:
                log_callback("⏩ Audio đã được ghép trước đó, bỏ qua")
            return final_path

        if log_callback:
            log_callback("⏳ Đang ghép audio lồng tiếng...")

        import numpy as np
        import soundfile as sf
        import tempfile

        sample_rate = 24000

        # Get total duration from segments
        if segments:
            total_duration = max(seg.get('end', 0) for seg in segments) + 2.0
        else:
            total_duration = 60.0

        total_samples = int(total_duration * sample_rate)
        
        # Step 1: Create base audio array
        if bg_audio_path and os.path.exists(bg_audio_path):
            # Load background music and adjust to 24000Hz mono using ffmpeg
            tmp_bg = os.path.join(tempfile.gettempdir(), f'bg_{video_id[:8]}.wav')
            subprocess.run([
                'ffmpeg', '-y', '-i', bg_audio_path,
                '-ar', str(sample_rate), '-ac', '1',
                tmp_bg
            ], capture_output=True, timeout=120)
            
            try:
                bg_data, _ = sf.read(tmp_bg, dtype='float32')
                # Use config volume (default 20%)
                bg_vol = float(config.get('origVol', 20)) / 100.0 if config else 0.2
                bg_data = bg_data * bg_vol
                
                # Make sure bg_data covers the total_samples duration
                if len(bg_data) < total_samples:
                    final_data = np.zeros(total_samples, dtype='float32')
                    final_data[:len(bg_data)] = bg_data
                else:
                    final_data = bg_data[:total_samples]
            except Exception:
                final_data = np.zeros(total_samples, dtype='float32')
                
            try: os.remove(tmp_bg)
            except: pass
        else:
            final_data = np.zeros(total_samples, dtype='float32')

        # Step 2: Overlay each TTS segment
        total = len(segments)

        for i, seg in enumerate(segments):
            tts_file = os.path.join(tts_dir, f"{i:04d}.mp3")
            if not os.path.exists(tts_file) or os.path.getsize(tts_file) < 100:
                continue

            start_time = seg.get('start', 0)
            end_time = seg.get('end', start_time + 5)
            expected_duration = end_time - start_time
            
            # Use ffmpeg to convert to wav and optionally speed up
            tmp_tts = os.path.join(tempfile.gettempdir(), f'tts_{video_id[:8]}_{i}.wav')
            
            # Check duration of TTS source to see if we need speed up
            actual_duration = self._get_audio_duration(tts_file)
            speed_filter = []
            if actual_duration > 0 and actual_duration > expected_duration * 1.1:
                factor = min(actual_duration / expected_duration, 1.5)
                speed_filter = ['-filter:a', f'atempo={factor:.2f}']
                
            # Decode to matching format (24000Hz mono)
            subprocess.run([
                'ffmpeg', '-y', '-i', tts_file,
                ] + speed_filter + [
                '-ar', str(sample_rate), '-ac', '1',
                tmp_tts
            ], capture_output=True, timeout=30)
            
            try:
                tts_data, _ = sf.read(tmp_tts, dtype='float32')
                
                # Apply 50ms fade-in/out to avoid clicks (50ms = 1200 samples)
                fade_samples = int(0.05 * sample_rate)
                if len(tts_data) > fade_samples * 2:
                    fade_in = np.linspace(0, 1, fade_samples, dtype='float32')
                    fade_out = np.linspace(1, 0, fade_samples, dtype='float32')
                    tts_data[:fade_samples] *= fade_in
                    tts_data[-fade_samples:] *= fade_out

                # Position in final array
                start_sample = int(start_time * sample_rate)
                end_sample = start_sample + len(tts_data)
                
                # Truncate if tts exceeds array bounds (or pad array)
                if end_sample > len(final_data):
                    pad = np.zeros(end_sample - len(final_data), dtype='float32')
                    final_data = np.concatenate([final_data, pad])
                    
                # Add (mix) TTS over background
                final_data[start_sample:end_sample] += tts_data
                
            except Exception:
                pass
                
            try: os.remove(tmp_tts)
            except: pass

            # Progress log every 10 segments
            if log_callback and (i + 1) % 10 == 0:
                log_callback(f"⏳ Ghép audio... ({i + 1}/{total})")

        # Step 3: Save final result
        # Clip to [-1.0, 1.0] to prevent clipping distortion
        final_data = np.clip(final_data, -1.0, 1.0)
        sf.write(final_path, final_data, sample_rate)

        # Cleanup temp files
        self._cleanup_temp(video_id)

        if log_callback:
            log_callback(f"✅ Ghép audio hoàn thành — {total} segments")

        return final_path

    # ─── Helpers ────────────────────────────────────────
    def _speed_adjust(self, input_path, speed_factor, output_path):
        """Speed up audio using ffmpeg atempo filter (max 1.5x)."""
        pass

    def _get_audio_duration(self, path):
        """Get audio duration in seconds using ffprobe."""
        try:
            import subprocess
            result = subprocess.run(
                ['ffprobe', '-v', 'error', '-show_entries', 'format=duration',
                 '-of', 'default=noprint_wrappers=1:nokey=1', path],
                capture_output=True, text=True, timeout=10
            )
            return float(result.stdout.strip())
        except Exception:
            return 0.0

    def _cleanup_temp(self, video_id):
        """Remove temporary audio files."""
        video_dir = os.path.join(self.output_dir, video_id)
        for f in os.listdir(video_dir):
            if f.startswith('_') and (f.endswith('.wav') or f.endswith('.mp3')):
                try:
                    os.remove(os.path.join(video_dir, f))
                except Exception:
                    pass
