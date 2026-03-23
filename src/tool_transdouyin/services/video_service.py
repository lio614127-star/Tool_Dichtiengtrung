"""
Video Service — ffmpeg video processing with filter chain.
Phase 6: VIDP-01, VIDP-02, VIDP-03, VIDP-04, VIDP-05, VIDP-06

Filter chain order: Blur → Logo/Watermark → Hardsub → Ratio
Encoding: H.264 NVENC (GPU) → libx264 (CPU) fallback, CRF 23
"""

import os
import json
import subprocess
import logging
import math

logger = logging.getLogger(__name__)


class VideoServiceError(Exception):
    """Bilingual error: Vietnamese message + technical detail."""
    def __init__(self, message_vi, technical_detail=None):
        self.message_vi = message_vi
        self.technical_detail = technical_detail
        full = f"{message_vi}\n[Technical] {technical_detail}" if technical_detail else message_vi
        super().__init__(full)


class VideoService:
    def __init__(self, output_dir):
        self.output_dir = output_dir
        self.has_nvenc = self._detect_nvenc()

    # ─── GPU Detection (VIDP-06) ────────────────────────
    def _detect_nvenc(self):
        """Detect if NVENC GPU encoding is available."""
        try:
            result = subprocess.run(
                ['ffmpeg', '-encoders'],
                capture_output=True, text=True, timeout=10
            )
            return 'h264_nvenc' in result.stdout
        except Exception:
            return False

    # ─── Video Info ─────────────────────────────────────
    def _get_video_info(self, video_path):
        """Get video dimensions and duration using ffprobe."""
        try:
            result = subprocess.run([
                'ffprobe', '-v', 'error',
                '-select_streams', 'v:0',
                '-show_entries', 'stream=width,height,r_frame_rate,duration',
                '-show_entries', 'format=duration',
                '-of', 'json', video_path
            ], capture_output=True, text=True, timeout=15)
            data = json.loads(result.stdout)

            stream = data.get('streams', [{}])[0]
            fmt = data.get('format', {})

            w = int(stream.get('width', 1920))
            h = int(stream.get('height', 1080))
            duration = float(fmt.get('duration', stream.get('duration', 60)))

            fps_str = stream.get('r_frame_rate', '30/1')
            if '/' in fps_str:
                num, den = fps_str.split('/')
                fps = float(num) / float(den) if float(den) > 0 else 30.0
            else:
                fps = float(fps_str)

            return {'width': w, 'height': h, 'duration': duration, 'fps': fps}
        except Exception:
            return {'width': 1920, 'height': 1080, 'duration': 60.0, 'fps': 30.0}

    # ─── SRT Generation ────────────────────────────────
    def _generate_srt(self, segments, video_id):
        """Convert translated segments to SRT subtitle file."""
        srt_path = os.path.join(self.output_dir, video_id, 'subtitles.srt')

        import textwrap

        lines = []
        for i, seg in enumerate(segments):
            start = seg.get('start', 0)
            end = seg.get('end', start + 2)
            text = seg.get('translated_text', seg.get('text', ''))

            start_ts = self._seconds_to_srt(start)
            end_ts = self._seconds_to_srt(end)

            # Wrap long subtitles (40 chars max per line) for better readability
            wrapped_text = '\n'.join(textwrap.wrap(text, width=40)) if text else ''

            lines.append(f"{i + 1}")
            lines.append(f"{start_ts} --> {end_ts}")
            lines.append(wrapped_text)
            lines.append("")

        with open(srt_path, 'w', encoding='utf-8') as f:
            f.write('\n'.join(lines))

        return srt_path

    def _seconds_to_srt(self, seconds):
        """Convert seconds to SRT timestamp format (HH:MM:SS,mmm)."""
        h = int(seconds // 3600)
        m = int((seconds % 3600) // 60)
        s = int(seconds % 60)
        ms = int((seconds % 1) * 1000)
        return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"

    # ─── Filter Builders ───────────────────────────────
    def _build_blur_filter(self, regions, intensity=10):
        """Build ffmpeg blur filter for regions. Intensity 1-20 (default 10)."""
        if not regions:
            return ''

        radius = max(1, min(intensity, 20))
        filters = []

        for i, region in enumerate(regions):
            x = region.get('x', 0)
            y = region.get('y', 0)
            w = region.get('w', 100)
            h = region.get('h', 100)

            # Crop region → blur → overlay back
            filters.append(
                f"[vid{i}]crop={w}:{h}:{x}:{y},boxblur={radius}:{radius}[blur{i}];"
                f"[vid{i}][blur{i}]overlay={x}:{y}[vid{i+1}]"
            )

        return filters

    def _build_logo_filter(self, logo_path, x=10, y=10):
        """Build ffmpeg overlay filter for logo image."""
        if not logo_path or not os.path.exists(logo_path):
            return ''
        return f"overlay={x}:{y}"

    def _build_watermark_filter(self, text, bounce=False, w=1920, h=1080):
        """Build ffmpeg drawtext filter for text watermark.
        When bounce=True, creates DVD screensaver bouncing effect."""
        if not text:
            return ''

        # Escape special characters for ffmpeg
        safe_text = text.replace("'", "\\'").replace(":", "\\:")

        if bounce:
            # DVD bounce effect using mod() for ping-pong pattern
            # Speed: 100 pixels/second
            speed = 100
            return (
                f"drawtext=text='{safe_text}':"
                f"fontsize=30:fontcolor=white@0.5:borderw=1:bordercolor=black@0.3:"
                f"x='abs(mod(t*{speed},{2*(w-200)})-{w-200})':"
                f"y='abs(mod(t*{speed//2},{2*(h-60)})-{h-60})'"
            )
        else:
            # Static watermark at bottom-right
            return (
                f"drawtext=text='{safe_text}':"
                f"fontsize=24:fontcolor=white@0.4:borderw=1:bordercolor=black@0.2:"
                f"x=(w-tw-20):y=(h-th-20)"
            )

    def _build_subtitle_filter(self, srt_path, config=None):
        """Build ffmpeg subtitles filter for hardsub."""
        if not srt_path or not os.path.exists(srt_path):
            return ''
        
        config = config or {}

        # 1. Trích xuất config và scale lại Font Size
        raw_size = int(config.get('subSize', 50))
        sub_size = int(raw_size * 0.5)  # 50 -> 25
        
        sub_color = config.get('subColor', '#FFFF00')  # default Yellow
        sub_outline = config.get('subOutline', '#000000')
        sub_pos = config.get('subPos', '2')  # 2: bottom, 8: top, 5: middle

        # 2. Convert Hex (#RRGGBB) to ASS color (&H00BBGGRR)
        def hex_to_ass(hex_color):
            hex_color = str(hex_color).lstrip('#')
            if len(hex_color) == 6:
                r, g, b = hex_color[0:2], hex_color[2:4], hex_color[4:6]
                return f"&H00{b}{g}{r}"
            return "&H00FFFFFF"  # default white

        primary_color = hex_to_ass(sub_color)
        outline_color = hex_to_ass(sub_outline)
        
        # Alignment: 2 = bottom, 8 = top, 5 = center
        alignment = 2 if sub_pos == '2' else (8 if sub_pos == '8' else 5)

        # 3. CRITICAL FIX: Copy SRT to a short ASCII-only temp path.
        # FFmpeg subtitles filter on Windows CANNOT handle Unicode/Vietnamese chars
        # or long paths with spaces — results in exit code -22 (EINVAL).
        import tempfile
        import shutil
        import hashlib
        path_hash = hashlib.md5(srt_path.encode()).hexdigest()[:8]
        tmp_srt = os.path.join(tempfile.gettempdir(), f'sub_{path_hash}.srt')
        try:
            shutil.copy2(srt_path, tmp_srt)
            safe_path_raw = tmp_srt
        except Exception:
            safe_path_raw = srt_path

        # Escape for ffmpeg filter: forward slashes, escape colon in drive letter
        if os.name == 'nt':
            safe_path = safe_path_raw.replace('\\', '/').replace(':', '\\:')
        else:
            safe_path = safe_path_raw.replace(':', '\\:')

        return (
            f"subtitles='{safe_path}':"
            f"force_style='FontName=Arial,FontSize={sub_size},"
            f"PrimaryColour={primary_color},OutlineColour={outline_color},"
            f"Outline=2,Alignment={alignment},MarginV=30'"
        )

    def _build_ratio_filter(self, target_ratio, input_w, input_h):
        """Build ffmpeg scale/pad filter for ratio conversion."""
        if not target_ratio or target_ratio == 'original':
            return ''

        if target_ratio == '16:9':
            target_w = input_h * 16 // 9
            target_w = (target_w // 2) * 2  # ENFORCE EVEN
            if target_w > input_w:
                # Need padding (letterbox)
                return f"pad={target_w}:{input_h}:({target_w}-iw)/2:0:black"
            else:
                # Need cropping
                return f"crop={target_w}:{input_h}"

        elif target_ratio == '9:16':
            target_h = input_w * 16 // 9
            target_h = (target_h // 2) * 2  # ENFORCE EVEN
            if target_h > input_h:
                # Need padding (pillarbox)
                return f"pad={input_w}:{target_h}:0:({target_h}-ih)/2:black"
            else:
                # Need cropping
                return f"crop={input_w}:{target_h}"

        return ''

    # ─── Main Video Processing ─────────────────────────
    def process_video(self, video_path, video_id, final_audio_path=None,
                      segments=None, config=None, log_callback=None):
        """Process video with full filter chain + encoding."""
        output_path = os.path.join(self.output_dir, video_id, 'output_video.mp4')

        # Skip if already processed
        if os.path.exists(output_path) and os.path.getsize(output_path) > 10000:
            if log_callback:
                log_callback("⏩ Video đầu ra đã có sẵn, bỏ qua")
            return output_path

        if log_callback:
            log_callback("⏳ Đang xử lý video đầu ra...")

        config = config or {}
        info = self._get_video_info(video_path)
        w, h = info['width'], info['height']

        # Generate SRT if segments exist
        srt_path = None
        if segments:
            srt_path = self._generate_srt(segments, video_id)
            if log_callback:
                log_callback(f"📝 Tạo file SRT ({len(segments)} segments)")

        # ─── Build inputs list ───────────────────────
        inputs = ['-i', video_path]  # input 0: original video
        audio_input_idx = 0  # default: use audio from original video

        has_final_audio = final_audio_path and os.path.exists(final_audio_path)
        if has_final_audio:
            inputs.extend(['-i', final_audio_path])  # input 1: final audio
            audio_input_idx = 1

        logo_input_idx = -1
        logo_path = config.get('logo_path', '')
        if logo_path and os.path.exists(logo_path):
            logo_input_idx = len(inputs) // 2  # next input index
            inputs.extend(['-i', logo_path])

        # ─── Build video filter chain ────────────────
        video_filters = []

        # 0. Blur regions (VIDP-03)
        blur_regions = config.get('blurRegions', [])
        for i, region in enumerate(blur_regions):
            try:
                rx = float(region.get('x', 0))
                ry = float(region.get('y', 0))
                rw = float(region.get('w', 100))
                rh = float(region.get('h', 100))

                # Convert percentage to pixels, ensuring bounds and EVEN dimensions
                px = max(0, int(w * rx / 100))
                py = max(0, int(h * ry / 100))
                pw = max(1, min(int(w * rw / 100), w - px))
                ph = max(1, min(int(h * rh / 100), h - py))
                
                # ENFORCE EVEN
                px = (px // 2) * 2
                py = (py // 2) * 2
                pw = (pw // 2) * 2
                ph = (ph // 2) * 2

                if pw > 4 and ph > 4: # delogo usually needs min size
                    video_filters.append(f"delogo=x={px}:y={py}:w={pw}:h={ph}")
                    if log_callback and i == 0:
                        log_callback(f"🌫 Làm mờ (blur) {len(blur_regions)} vùng con định sẵn")
            except Exception as e:
                if log_callback: log_callback(f"⚠️ Warning: Lỗi áp dụng vùng mờ {str(e)}")

        # 1. Logo overlay (VIDP-04) — must come first if using separate input
        if logo_input_idx >= 0:
            logo_x = config.get('logo_x', 10)
            logo_y = config.get('logo_y', 10)
            video_filters.append(f"overlay={logo_x}:{logo_y}")
            if log_callback:
                log_callback(f"🖼 Thêm logo tại ({logo_x}, {logo_y})")

        # 2. Text watermark (VIDP-04)
        text_watermark = config.get('text_watermark', '')
        watermark_bounce = config.get('watermark_bounce', False)
        if text_watermark:
            wm_filter = self._build_watermark_filter(text_watermark, watermark_bounce, w, h)
            if wm_filter:
                video_filters.append(wm_filter)
            if log_callback:
                mode = "DVD bounce 📀" if watermark_bounce else "cố định"
                log_callback(f"💧 Watermark: \"{text_watermark}\" ({mode})")

        # 3. Hardsub (VIDP-02)
        if srt_path:
            sub_filter = self._build_subtitle_filter(srt_path, config)
            if sub_filter:
                video_filters.append(sub_filter)
            if log_callback:
                log_callback("📝 Burn phụ đề vào video (hardsub)")

        # 4. Ratio conversion (VIDP-05)
        target_ratio = config.get('ratio', 'original')
        if target_ratio != 'original':
            ratio_filter = self._build_ratio_filter(target_ratio, w, h)
            if ratio_filter:
                video_filters.append(ratio_filter)
            if log_callback:
                log_callback(f"📐 Chuyển đổi tỉ lệ → {target_ratio}")

        # Now that we enforce even scaling and format=yuv420p,
        # h264_nvenc is fully compatible with CPU-based vf filters.
        use_gpu = self.has_nvenc

        def _build_cmd(filters_list, use_gpu_enc):
            c = ['ffmpeg', '-y']
            c.extend(inputs)
            c.extend(['-map', '0:v'])
            if has_final_audio:
                c.extend(['-map', f'{audio_input_idx}:a'])
            else:
                c.extend(['-map', '0:a?'])
                
            # Copy filters_list to avoid mutating the original
            final_filters = list(filters_list)
            
            # CRITICAL: Always append scale=trunc(iw/2)*2:trunc(ih/2)*2 to enforce even dimensions,
            # and format=yuv420p to ensure H.264 compatibility. nvenc fails with -22 if dimensions are odd.
            if final_filters:
                final_filters.append('scale=trunc(iw/2)*2:trunc(ih/2)*2')
                final_filters.append('format=yuv420p')
                c.extend(['-vf', ','.join(final_filters)])
            else:
                # Even without filters, it's safe to force even dimensions & yuv420p if encoding
                c.extend(['-vf', 'scale=trunc(iw/2)*2:trunc(ih/2)*2,format=yuv420p'])
                
            if use_gpu_enc:
                c.extend(['-c:v', 'h264_nvenc', '-preset', 'p4', '-cq', '23'])
            else:
                c.extend(['-c:v', 'libx264', '-preset', 'medium', '-crf', '23'])
            c.extend(['-c:a', 'aac', '-b:a', '192k'])
            c.extend(['-t', str(info['duration'])])
            c.append(output_path)
            return c

        cmd = _build_cmd(video_filters, use_gpu)

        if log_callback:
            enc_name = "GPU NVENC (H.264)" if use_gpu else "CPU libx264"
            flt_msg = f"{len(video_filters)} filter(s) áp dụng" if video_filters else "không có filters"
            log_callback(f"🚀 Encoding: {enc_name} — {flt_msg}")

        # Run ffmpeg
        timeout = int(info['duration'] * 3 + 180)
        import sys
        startupinfo = None
        if sys.platform == 'win32':
            startupinfo = subprocess.STARTUPINFO()
            startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW

        try:
            if log_callback:
                log_callback("⏳ Đang encode video... (có thể mất vài phút)")

            with open(os.path.join(self.output_dir, video_id, 'debug_ffmpeg_cmd.txt'), 'w', encoding='utf-8') as f:
                f.write(subprocess.list2cmdline(cmd))

            result = subprocess.run(
                cmd, capture_output=True, text=True, encoding='utf-8',
                errors='replace', startupinfo=startupinfo, timeout=timeout
            )

            # If failed AND we were using filters → retry without filters (safety fallback)
            if result.returncode != 0 and video_filters:
                stderr_tail = (result.stderr or '')[-400:]
                if log_callback:
                    log_callback(f"⚠️ Encode với filters thất bại — thử lại không filters... ({stderr_tail[:120]})")
                cmd_fallback = _build_cmd([], False)  # No filters, CPU
                result = subprocess.run(
                    cmd_fallback, capture_output=True, text=True, encoding='utf-8',
                    errors='replace', startupinfo=startupinfo, timeout=timeout
                )
                if result.returncode == 0 and log_callback:
                    log_callback("⚠️ Video xuất thành công (phụ đề bị bỏ qua do lỗi filter)")

            if result.returncode != 0:
                stderr_tail = (result.stderr or '')[-800:]
                raise VideoServiceError(
                    "❌ Lỗi encode video — ffmpeg thất bại",
                    f"Exit code: {result.returncode} stderr: {stderr_tail}"
                )
        except subprocess.TimeoutExpired:
            raise VideoServiceError(
                "❌ Encode video quá thời gian",
                f"Timeout after {timeout}s"
            )

        if not os.path.exists(output_path) or os.path.getsize(output_path) < 10000:
            raise VideoServiceError(
                "❌ Video đầu ra rỗng hoặc quá nhỏ",
                f"Output: {output_path}"
            )

        if log_callback:
            size_mb = os.path.getsize(output_path) / (1024 * 1024)
            log_callback(f"✅ Video đầu ra hoàn thành! ({size_mb:.1f} MB)")

        return output_path

