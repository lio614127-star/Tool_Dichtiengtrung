"""
TTS Service — Text-to-Speech with Edge TTS + gTTS + Piper fallback.
Phase 5: TTS-01, TTS-02, TTS-03, TTS-04, TTS-05, TTS-06

Engine priority: Edge TTS (remote, free) → gTTS → Piper (offline)
"""

import os
import json
import logging
import asyncio
import sys
from pathlib import Path

logger = logging.getLogger(__name__)

# ─── Preview sample texts per language ──────────────────
PREVIEW_SAMPLES = {
    'vi': 'Xin chào, đây là giọng nói mẫu để bạn nghe thử.',
    'zh': '你好，这是语音示例，请试听。',
    'en': 'Hello, this is a sample voice for preview.',
    'ja': 'こんにちは、これはサンプル音声です。',
    'ko': '안녕하세요, 이것은 샘플 음성입니다.',
}

# Hardcoded fallback voice list (from Phase 3)
FALLBACK_VOICES = [
    {'id': 'vi-VN-HoaiMyNeural', 'name': 'HoaiMy (Nữ)', 'lang': 'vi-VN', 'gender': 'Female', 'desc': '"Chị Google" — phổ biến nhất'},
    {'id': 'vi-VN-NamMinhNeural', 'name': 'NamMinh (Nam)', 'lang': 'vi-VN', 'gender': 'Male', 'desc': 'Review, thuyết minh'},
    {'id': 'zh-CN-XiaoxiaoNeural', 'name': 'Xiaoxiao (Nữ)', 'lang': 'zh-CN', 'gender': 'Female', 'desc': 'Warm, friendly'},
    {'id': 'zh-CN-YunxiNeural', 'name': 'Yunxi (Nam)', 'lang': 'zh-CN', 'gender': 'Male', 'desc': 'Vlog, narration'},
    {'id': 'zh-CN-XiaoyiNeural', 'name': 'Xiaoyi (Nữ)', 'lang': 'zh-CN', 'gender': 'Female', 'desc': 'TikTok/Douyin'},
    {'id': 'zh-CN-YunjianNeural', 'name': 'Yunjian (Nam)', 'lang': 'zh-CN', 'gender': 'Male', 'desc': 'Phim tài liệu'},
    {'id': 'en-US-JennyNeural', 'name': 'Jenny (Female)', 'lang': 'en-US', 'gender': 'Female', 'desc': 'Professional'},
    {'id': 'en-US-GuyNeural', 'name': 'Guy (Male)', 'lang': 'en-US', 'gender': 'Male', 'desc': 'Narration'},
    {'id': 'en-US-AriaNeural', 'name': 'Aria (Female)', 'lang': 'en-US', 'gender': 'Female', 'desc': 'Energetic'},
    {'id': 'en-US-DavisNeural', 'name': 'Davis (Male)', 'lang': 'en-US', 'gender': 'Male', 'desc': 'Podcast'},
    {'id': 'en-US-SaraNeural', 'name': 'Sara (Female)', 'lang': 'en-US', 'gender': 'Female', 'desc': 'Storytelling'},
    {'id': 'en-US-TonyNeural', 'name': 'Tony (Male)', 'lang': 'en-US', 'gender': 'Male', 'desc': 'Casual'},
]


class TTSServiceError(Exception):
    """Bilingual error: Vietnamese message + technical detail."""
    def __init__(self, message_vi, technical_detail=None):
        self.message_vi = message_vi
        self.technical_detail = technical_detail
        full = f"{message_vi}\n[Technical] {technical_detail}" if technical_detail else message_vi
        super().__init__(full)


class TTSService:
    def __init__(self, output_dir, temp_dir):
        self.output_dir = output_dir
        self.temp_dir = temp_dir
        self.preview_cache_dir = os.path.join(temp_dir, 'voice_preview')
        os.makedirs(self.preview_cache_dir, exist_ok=True)
        self._voice_cache = None
        self._voice_cache_time = 0
        self._valtec_engine = None
        self._init_valtec()

    def _init_valtec(self):
        """Initialize Valtec TTS engine if available."""
        try:
            # Find the root project dir (c:\Tiktok_AFF\Du_An_Aff\Tool_Video\TOOL_CODE\Tool_Dichtiengtrung)
            project_root = str(Path(__file__).parent.parent.parent.parent)
            valtec_dir = os.path.join(project_root, 'valtec-tts-dev')
            
            if os.path.exists(valtec_dir):
                if valtec_dir not in sys.path:
                    sys.path.insert(0, valtec_dir)
                
                from valtec_tts import TTS
                # Note: This will download the model on first run if not cached
                self._valtec_engine = TTS(device="cpu") 
                logger.info("✅ Valtec TTS engine initialized successfully (CPU)")
            else:
                logger.warning(f"⚠️ Valtec TTS directory not found: {valtec_dir}")
        except Exception as e:
            logger.error(f"❌ Failed to initialize Valtec TTS: {e}")

    # ─── Config conversion (TTS-05) ─────────────────────
    def _config_to_edge_params(self, config):
        """Convert config speed/volume/pitch to Edge TTS format."""
        if not config:
            return {'rate': '+0%', 'volume': '+0%', 'pitch': '+0Hz'}

        try:
            speed = float(config.get('speed', config.get('rate', 100) / 100.0 if 'rate' in config else 1.0))
            volume = float(config.get('volume', config.get('voiceVol', 120)))
            # UI sends pitch as 10-100 (default 50)
            pitch = float(config.get('pitch', 50))
        except (TypeError, ValueError):
            speed, volume, pitch = 1.5, 120, 50

        rate = f"{int((speed - 1) * 100):+d}%"
        vol = f"{int((volume / 100 - 1) * 100):+d}%"
        
        # 50 neutral -> +0Hz. 10 -> -40Hz. 100 -> +50Hz.
        pitch_hz = f"{int(pitch - 50):+d}Hz"

        return {'rate': rate, 'volume': vol, 'pitch': pitch_hz}

    # ─── Edge TTS (TTS-01) ──────────────────────────────
    async def _edge_tts_generate(self, text, voice_id, output_path,
                                  rate='+0%', volume='+0%', pitch='+0Hz'):
        """Generate speech using Edge TTS (async)."""
        import edge_tts
        communicate = edge_tts.Communicate(
            text, voice_id,
            rate=rate, volume=volume, pitch=pitch
        )
        await communicate.save(output_path)

    def _edge_tts_sync(self, text, voice_id, output_path,
                        rate='+0%', volume='+0%', pitch='+0Hz'):
        """Sync wrapper using subprocess + temp file to bypass Windows encoding/asyncio issues."""
        import subprocess
        import sys
        import time
        import os
        import tempfile

        # Small delay to prevent rapid-fire websocket connection issues
        time.sleep(0.3)
        
        # Create a temp file for the text to avoid command-line argument encoding issues (especially on Windows)
        with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', suffix='.txt', delete=False) as tf:
            tf.write(text)
            temp_text_path = tf.name

        try:
            cmd = [
                sys.executable, '-m', 'edge_tts',
                '--file', temp_text_path,
                '--voice', voice_id,
                f'--rate={rate}',
                f'--volume={volume}',
                f'--pitch={pitch}',
                '--write-media', output_path
            ]
            
            # Make sure no popup console window on Windows
            startupinfo = None
            if sys.platform == 'win32':
                startupinfo = subprocess.STARTUPINFO()
                startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
                
            result = subprocess.run(
                cmd, capture_output=True, text=True, encoding='utf-8',
                startupinfo=startupinfo, timeout=60
            )
            
            if result.returncode != 0:
                # Catch specific Traceback/Error messages for the UI
                err_text = str(result.stderr or "")
                short_err = err_text.strip().split('\n')[-1]
                raise Exception(f"EdgeTTS Error: {short_err}")
                
            if not os.path.exists(output_path) or os.path.getsize(output_path) == 0:
                err_text = str(result.stderr or "")
                raise Exception(f"Output file empty. Stderr: {err_text.strip()[:100]}")
        finally:
            if os.path.exists(temp_text_path):
                try:
                    os.remove(temp_text_path)
                except:
                    pass

    # ─── gTTS fallback (TTS-02) ─────────────────────────
    def _gtts_generate(self, text, output_path, lang='vi'):
        """Generate speech using gTTS (Google TTS, free)."""
        from gtts import gTTS
        tts = gTTS(text=text, lang=lang)
        tts.save(output_path)

    # ─── Voice ID helpers ───────────────────────────────
    def _voice_to_lang(self, voice_id):
        """Extract language code from voice ID. e.g. 'vi-VN-HoaiMyNeural' → 'vi'"""
        if voice_id.startswith('valtec'):
            return 'vi'
        if '-' in voice_id:
            return voice_id.split('-')[0]
        return 'vi'

    # ─── Single segment generation ──────────────────────
    def generate_segment_audio(self, text, voice_id, output_path,
                                config=None, log_callback=None):
        """Generate audio for a single segment with fallback chain."""
        if not text or not text.strip():
            # Create silent audio for empty segments
            self._create_silence(output_path, duration=0.5)
            return output_path

        params = self._config_to_edge_params(config)
        lang = self._voice_to_lang(voice_id)

        # Case 1: Valtec TTS
        if voice_id.startswith('valtec-'):
            if not self._valtec_engine:
                raise TTSServiceError("❌ Valtec TTS engine chưa được khởi tạo")
            
            speaker = voice_id.replace('valtec-', '')
            # valtec uses length_scale (< 1.0 is faster). Edge uses speed multiplier (> 1 is faster).
            edge_speed = float(config.get('speed', config.get('rate', 100) / 100.0 if config and 'rate' in config else 1.0))
            valtec_speed = 1.0 / edge_speed if edge_speed > 0 else 1.0
            
            # volume handling (default 120%)
            edge_vol = float(config.get('volume', config.get('voiceVol', 120) if config else 120)) / 100.0
            
            try:
                # valtec speak expects .wav or .wav compatible path, it uses soundfile to save
                temp_wav = output_path.replace('.mp3', '.wav')
                self._valtec_engine.speak(
                    text, 
                    output_path=temp_wav, 
                    speaker=speaker, 
                    speed=valtec_speed,
                    noise_scale=0.2,      # Lower noise scale to reduce lisping and foreign accents
                    noise_scale_w=0.4     # Lower duration variance to stabilize speech
                )
                
                # Convert .wav to .mp3 using ffmpeg, apply volume scaling
                import subprocess
                ffmpeg_cmd = [
                    'ffmpeg', '-y', '-i', temp_wav,
                    '-codec:a', 'libmp3lame', '-q:a', '2'
                ]
                if edge_vol != 1.0:
                    ffmpeg_cmd.extend(['-filter:a', f'volume={edge_vol}'])
                ffmpeg_cmd.append(output_path)
                
                subprocess.run(ffmpeg_cmd, capture_output=True, check=True)
                
                if os.path.exists(temp_wav):
                    os.remove(temp_wav)
                return output_path
            except Exception as e:
                logger.warning(f"Valtec TTS failed: {e}")
                # Fallback to Edge/gTTS below

        # Try Edge TTS first
        edge_error = ""
        try:
            self._edge_tts_sync(
                text, voice_id, output_path,
                rate=params['rate'], volume=params['volume'], pitch=params['pitch']
            )
            return output_path
        except Exception as e:
            edge_error = str(e)
            logger.warning(f"Edge TTS failed: {edge_error}")

        # Fallback to gTTS
        try:
            if log_callback:
                import re
                err_msg = re.sub(r'\s+', ' ', edge_error.strip())
                log_callback(f"⚠️ Edge TTS lỗi ({err_msg[:30]}... | params={params}) -> gTTS")
            self._gtts_generate(text, output_path, lang=lang)
            return output_path
        except Exception as e:
            logger.warning(f"gTTS failed: {e}")

        # All TTS engines failed
        raise TTSServiceError(
            f"❌ Không thể tạo audio TTS cho đoạn này",
            f"Edge TTS + gTTS đều thất bại. Text: {text[:50]}"
        )

    def _create_silence(self, output_path, duration=0.5):
        """Create a silent audio file using ffmpeg."""
        import subprocess
        try:
            subprocess.run([
                'ffmpeg', '-y', '-f', 'lavfi', '-i',
                f'anullsrc=r=24000:cl=mono',
                '-t', str(duration), '-q:a', '9',
                output_path
            ], capture_output=True, timeout=10)
        except Exception:
            # If ffmpeg fails, create empty file
            with open(output_path, 'wb') as f:
                f.write(b'')

    # ─── Batch segment generation ───────────────────────
    def generate_all_segments(self, segments, video_id, voice_id,
                               config=None, log_callback=None):
        """Generate TTS audio for all translated segments."""
        tts_dir = os.path.join(self.output_dir, video_id, 'tts')
        os.makedirs(tts_dir, exist_ok=True)

        # Check if all segments already generated
        expected_count = len(segments)
        existing = [f for f in os.listdir(tts_dir) if f.endswith('.mp3')]
        if len(existing) >= expected_count and expected_count > 0:
            if log_callback:
                log_callback("⏩ Audio TTS đã có sẵn, bỏ qua")
            return [os.path.join(tts_dir, f) for f in sorted(existing)]

        if log_callback:
            log_callback(f"⏳ Đang tạo giọng lồng tiếng (voice: {voice_id})...")

        audio_paths = []
        total = len(segments)

        for i, seg in enumerate(segments):
            output_path = os.path.join(tts_dir, f"{i:04d}.mp3")

            # Use translated_text if available, otherwise use original text
            text = seg.get('translated_text', seg.get('text', ''))

            try:
                self.generate_segment_audio(
                    text=text,
                    voice_id=voice_id,
                    output_path=output_path,
                    config=config,
                    log_callback=log_callback
                )
                audio_paths.append(output_path)
            except TTSServiceError as e:
                # Log error but continue with other segments
                if log_callback:
                    log_callback(f"⚠️ Segment {i}: {e.message_vi}")
                self._create_silence(output_path)
                audio_paths.append(output_path)

            # Progress log every 10 segments
            if log_callback and (i + 1) % 10 == 0:
                log_callback(f"⏳ Tạo giọng lồng tiếng... ({i + 1}/{total})")

        if log_callback:
            log_callback(f"✅ TTS hoàn thành — {len(audio_paths)} audio files, voice: {voice_id}")

        return audio_paths

    # ─── Dynamic voice list (TTS-04) ────────────────────
    async def _get_edge_voices(self):
        """Fetch voice list from Edge TTS."""
        import edge_tts
        voices = await edge_tts.list_voices()
        result = []
        for v in voices:
            lang = v.get('Locale', '')
            if not any(lang.startswith(p) for p in ('vi-', 'zh-', 'en-')):
                continue
            short_name = v.get('ShortName', '')
            display_name = short_name.split('-')[-1].replace('Neural', '') if short_name else ''
            result.append({
                'id': short_name,
                'name': display_name,
                'lang': lang,
                'gender': v.get('Gender', 'Unknown'),
                'desc': v.get('FriendlyName', ''),
            })
        return sorted(result, key=lambda x: (x['lang'], x['name']))

    def get_voices(self):
        """Get available voices (cached, refreshed every 24h)."""
        import time
        now = time.time()

        # Return cache if fresh (24 hours)
        if self._voice_cache and (now - self._voice_cache_time) < 86400:
            return self._voice_cache

        # Add Valtec voices
        valtec_voices = [
            {'id': 'valtec-NF', 'name': 'Valtec (Nữ - Bắc)', 'lang': 'vi-VN', 'gender': 'Female', 'desc': 'Giọng nữ Miền Bắc (Valtec)'},
            {'id': 'valtec-SF', 'name': 'Valtec (Nữ - Nam)', 'lang': 'vi-VN', 'gender': 'Female', 'desc': 'Giọng nữ Miền Nam (Valtec)'},
            {'id': 'valtec-NM1', 'name': 'Valtec (Nam - Bắc 1)', 'lang': 'vi-VN', 'gender': 'Male', 'desc': 'Giọng nam Miền Bắc 1 (Valtec)'},
            {'id': 'valtec-NM2', 'name': 'Valtec (Nam - Bắc 2)', 'lang': 'vi-VN', 'gender': 'Male', 'desc': 'Giọng nam Miền Bắc 2 (Valtec)'},
            {'id': 'valtec-SM', 'name': 'Valtec (Nam - Nam)', 'lang': 'vi-VN', 'gender': 'Male', 'desc': 'Giọng nam Miền Nam (Valtec)'},
        ]

        try:
            # Combine Edge voices with Valtec and Fallback
            voices = asyncio.run(self._get_edge_voices())
            if voices:
                combined = valtec_voices + voices
                self._voice_cache = combined
                self._voice_cache_time = now
                return combined
        except Exception as e:
            logger.warning(f"Failed to fetch Edge TTS voices: {e}")

        # Return cached or fallback
        if self._voice_cache:
            return self._voice_cache
        return valtec_voices + FALLBACK_VOICES

    # ─── Voice Preview (TTS-06) ─────────────────────────
    def generate_preview(self, voice_id, config=None, log_callback=None):
        """Generate preview audio for a voice. Returns file path."""
        # Build cache key from voice + params so changing sliders forces re-gen
        params = self._config_to_edge_params(config) if config else {'rate': '+0%', 'volume': '+0%', 'pitch': '+0Hz'}
        rate_key = params['rate'].replace('%', 'pct').replace('+', 'p').replace('-', 'm')
        vol_key = params['volume'].replace('%', 'pct').replace('+', 'p').replace('-', 'm')
        pitch_key = params['pitch'].replace('Hz', 'hz').replace('+', 'p').replace('-', 'm')
        cache_file = f"{voice_id}_r{rate_key}_v{vol_key}_p{pitch_key}_v2.mp3"
        cache_path = os.path.join(self.preview_cache_dir, cache_file)

        # Return cached if exists
        if os.path.exists(cache_path) and os.path.getsize(cache_path) > 100:
            return cache_path

        # Get language-appropriate sample text
        lang_prefix = self._voice_to_lang(voice_id)
        sample_text = PREVIEW_SAMPLES.get(lang_prefix, PREVIEW_SAMPLES['en'])

        # Generate preview with current config (rate/vol/pitch applied)
        self.generate_segment_audio(
            text=sample_text,
            voice_id=voice_id,
            output_path=cache_path,
            config=config,
            log_callback=log_callback
        )

        return cache_path
