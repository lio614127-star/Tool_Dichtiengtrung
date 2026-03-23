import os
import socket
import threading
import webview
from flask import Flask, render_template, send_from_directory, jsonify, request, Response, stream_with_context
import json as json_module
from services.system_service import SystemService
from services.queue_service import QueueService
from services.whisper_service import WhisperService, WhisperServiceError
from services.translate_service import TranslateService, TranslateServiceError
from services.tts_service import TTSService, TTSServiceError
from services.audio_service import AudioService, AudioServiceError
from services.video_service import VideoService, VideoServiceError

# Get absolute path to this file's directory
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATIC_DIR = os.path.join(BASE_DIR, 'static')
TEMPLATE_DIR = os.path.join(BASE_DIR, 'templates')

app = Flask(__name__, static_folder=STATIC_DIR, template_folder=TEMPLATE_DIR)
app.config['MAX_CONTENT_LENGTH'] = 2 * 1024 * 1024 * 1024  # 2GB
system_service = SystemService()
queue_service = QueueService(
    upload_dir=os.path.join(BASE_DIR, 'uploads'),
    thumbnail_dir=os.path.join(BASE_DIR, 'thumbnails')
)
OUTPUT_DIR = os.path.join(BASE_DIR, 'output')
os.makedirs(OUTPUT_DIR, exist_ok=True)
TEMP_DIR = os.path.join(BASE_DIR, 'temp')
os.makedirs(TEMP_DIR, exist_ok=True)
CONFIG_DIR = os.path.join(BASE_DIR, 'config')
os.makedirs(CONFIG_DIR, exist_ok=True)
DEEPL_KEYS_FILE = os.path.join(CONFIG_DIR, 'deepl_keys.json')
CUSTOM_PROMPTS_FILE = os.path.join(CONFIG_DIR, 'custom_prompts.json')
whisper_service = WhisperService(output_dir=OUTPUT_DIR)
translate_service = TranslateService(output_dir=OUTPUT_DIR)
tts_service = TTSService(output_dir=OUTPUT_DIR, temp_dir=TEMP_DIR)
audio_service = AudioService(output_dir=OUTPUT_DIR)
video_service = VideoService(output_dir=OUTPUT_DIR)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/backend/status')
def backend_status():
    return jsonify(system_service.get_system_info())

@app.route('/api/upload', methods=['POST'])
def upload_video():
    if 'files' not in request.files:
        return jsonify({'error': 'No files provided'}), 400
    
    files = request.files.getlist('files')
    results = []
    errors = []
    
    for f in files:
        if not f.filename:
            continue
        try:
            item = queue_service.add_video(f, f.filename)
            results.append(item)
        except ValueError as e:
            errors.append({'filename': f.filename, 'error': str(e)})
    
    return jsonify({
        'uploaded': results,
        'errors': errors,
        'total': len(results)
    })

@app.route('/api/queue')
def get_queue():
    return jsonify(queue_service.get_all())

@app.route('/api/thumbnail/<video_id>')
def serve_thumbnail(video_id):
    thumb_dir = os.path.join(BASE_DIR, 'thumbnails')
    filename = f"{video_id}.jpg"
    if os.path.exists(os.path.join(thumb_dir, filename)):
        return send_from_directory(thumb_dir, filename)
    return '', 404

@app.route('/api/queue/<video_id>/remove', methods=['POST'])
def remove_from_queue(video_id):
    success = queue_service.remove_item(video_id)
    return jsonify({'success': success})

@app.route('/api/queue/<video_id>/start', methods=['POST'])
def start_single(video_id):
    import threading
    item = queue_service.get_item(video_id)
    if not item:
        return jsonify({'error': 'Not found'}), 404
    if item['status'] in ('running', 'done'):
        return jsonify({'error': f"Cannot start: status is {item['status']}"}), 400
    t = threading.Thread(target=process_video_pipeline, args=(video_id,), daemon=True)
    t.start()
    return jsonify({'success': True, 'status': 'queued'})

@app.route('/api/queue/start-all', methods=['POST'])
def start_queue():
    import threading
    t = threading.Thread(target=process_queue_sequential, daemon=True)
    t.start()
    return jsonify({'success': True})

@app.route('/api/queue/<video_id>/retry', methods=['POST'])
def retry_video(video_id):
    item = queue_service.get_item(video_id)
    if not item:
        return jsonify({'error': 'Not found'}), 404
    queue_service.update_status(video_id, 'uploaded', progress=0)
    item['error'] = None
    item['log'] = []
    return jsonify({'success': True})

# ─── Phase 7: DeepL Config Endpoints ──────────────────
@app.route('/api/deepl_keys', methods=['GET'])
def get_deepl_keys():
    if not os.path.exists(DEEPL_KEYS_FILE):
        return jsonify([])
    with open(DEEPL_KEYS_FILE, 'r', encoding='utf-8') as f:
        return jsonify(json_module.load(f))

@app.route('/api/deepl_keys', methods=['POST'])
def add_deepl_key():
    data = request.json
    name = data.get('name', '').strip()
    key = data.get('key', '').strip()
    if not name or not key:
        return jsonify({'error': 'Vui lòng nhập đầy đủ Tên và API Key'}), 400
        
    import requests
    url = 'https://api-free.deepl.com/v2/usage' if key.endswith(':fx') else 'https://api.deepl.com/v2/usage'
    try:
        resp = requests.get(url, headers={'Authorization': f'DeepL-Auth-Key {key}'}, timeout=10)
        if resp.status_code == 403:
            return jsonify({'error': 'API Key không hợp lệ hoặc đã bị khóa (403)'}), 400
        resp.raise_for_status()
        usage_data = resp.json()
        limit = usage_data.get('character_limit', 500000)
        count = usage_data.get('character_count', 0)
        remaining = limit - count
    except Exception as e:
        return jsonify({'error': f'Không thể kiểm tra API Key: {str(e)}'}), 400
        
    keys = []
    if os.path.exists(DEEPL_KEYS_FILE):
        with open(DEEPL_KEYS_FILE, 'r', encoding='utf-8') as f:
            keys = json_module.load(f)
            
    keys.append({
        'name': name,
        'key': key,
        'remaining': remaining,
        'limit': limit
    })
    
    with open(DEEPL_KEYS_FILE, 'w', encoding='utf-8') as f:
        json_module.dump(keys, f, ensure_ascii=False, indent=2)
        
    translate_service.load_deepl_keys(keys)
    return jsonify(keys)

@app.route('/api/deepl_keys/<int:index>', methods=['DELETE'])
def delete_deepl_key(index):
    if not os.path.exists(DEEPL_KEYS_FILE):
        return jsonify({'error': 'Not found'}), 404
    with open(DEEPL_KEYS_FILE, 'r', encoding='utf-8') as f:
        keys = json_module.load(f)
    if index < 0 or index >= len(keys):
        return jsonify({'error': 'Invalid index'}), 400
    keys.pop(index)
    with open(DEEPL_KEYS_FILE, 'w', encoding='utf-8') as f:
        json_module.dump(keys, f, ensure_ascii=False, indent=2)
    translate_service.load_deepl_keys(keys)
    return jsonify(keys)

# ─── Phase 7: SSE Progress Streaming ──────────────────
@app.route('/api/progress/<video_id>')
def progress_stream(video_id):
    """SSE endpoint for realtime progress streaming."""
    def generate():
        import time
        last_log_count = 0
        while True:
            item = queue_service.get_item(video_id)
            if not item:
                yield f"data: {json_module.dumps({'error': 'not_found'})}\n\n"
                break

            status = item.get('status', 'uploaded')
            progress = item.get('progress', 0)
            log = item.get('log', [])

            # Determine current step from progress
            if progress <= 40:
                step = 'whisper'
            elif progress <= 60:
                step = 'translate'
            elif progress <= 80:
                step = 'tts'
            else:
                step = 'merge'

            # Get new log entries (each entry is a dict with 'time' and 'text')
            new_logs = [f"[{e['time']}] {e['text']}" for e in log[last_log_count:]] if len(log) > last_log_count else []
            last_log_count = len(log)

            event_data = {
                'step': step,
                'status': status,
                'progress': progress,
                'logs': new_logs,
                'total_logs': last_log_count,
            }

            yield f"data: {json_module.dumps(event_data, ensure_ascii=False)}\n\n"

            if status in ('done', 'error'):
                break

            time.sleep(0.5)  # 500ms throttle


    return Response(
        stream_with_context(generate()),
        mimetype='text/event-stream',
        headers={
            'Cache-Control': 'no-cache',
            'X-Accel-Buffering': 'no',
        }
    )

# ─── Phase 7: Result Viewer API ────────────────────────────────
@app.route('/api/result/<video_id>')
def get_result(video_id):
    """Get result data for a completed video."""
    item = queue_service.get_item(video_id)
    if not item or item.get('status') != 'done':
        return jsonify({'error': 'not_found'}), 404

    video_path = os.path.join(OUTPUT_DIR, video_id, 'output_video.mp4')
    srt_path = os.path.join(OUTPUT_DIR, video_id, 'subtitles.srt')
    sub_path = os.path.join(OUTPUT_DIR, video_id, 'translated_subtitles.json')

    subtitles = []
    if os.path.exists(sub_path):
        with open(sub_path, 'r', encoding='utf-8') as f:
            data = json_module.load(f)
            subtitles = data.get('segments', [])

    return jsonify({
        'video_id': video_id,
        'video_url': f'/api/stream/{video_id}',
        'has_video': os.path.exists(video_path),
        'has_srt': os.path.exists(srt_path),
        'subtitles': subtitles,
        'filename': item.get('filename', ''),
    })

@app.route('/api/stream/<video_id>')
def stream_video(video_id):
    """Stream output video file."""
    video_path = os.path.join(OUTPUT_DIR, video_id, 'output_video.mp4')
    if not os.path.exists(video_path):
        return jsonify({'error': 'not_found'}), 404
    directory = os.path.dirname(video_path)
    filename = os.path.basename(video_path)
    return send_from_directory(directory, filename, mimetype='video/mp4')

# ─── Phase 7: Download + Open Folder Endpoints ─────────────────
@app.route('/api/download/<video_id>/video')
def download_video(video_id):
    """Download output video file."""
    path = os.path.join(OUTPUT_DIR, video_id, 'output_video.mp4')
    if not os.path.exists(path):
        return jsonify({'error': 'not_found'}), 404
    return send_from_directory(
        os.path.dirname(path), os.path.basename(path),
        as_attachment=True, download_name=f'{video_id}_output.mp4'
    )

@app.route('/api/download/<video_id>/srt')
def download_srt(video_id):
    """Download SRT subtitle file."""
    path = os.path.join(OUTPUT_DIR, video_id, 'subtitles.srt')
    if not os.path.exists(path):
        return jsonify({'error': 'not_found'}), 404
    return send_from_directory(
        os.path.dirname(path), os.path.basename(path),
        as_attachment=True, download_name=f'{video_id}_subtitles.srt'
    )

@app.route('/api/open_folder/<video_id>')
def open_folder(video_id):
    """Open output folder in file explorer."""
    folder = os.path.join(OUTPUT_DIR, video_id)
    if not os.path.exists(folder):
        return jsonify({'error': 'not_found'}), 404
    try:
        import subprocess
        subprocess.Popen(['explorer', folder])
        return jsonify({'ok': True})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# ─── Phase 7: Pause / Resume Endpoints ────────────────────────
@app.route('/api/job/<video_id>/pause', methods=['POST'])
def pause_job(video_id):
    item = queue_service.get_item(video_id)
    if item and item.get('status') == 'running':
        item['paused'] = True
        queue_service.update_status(video_id, 'paused', log_entry='⏸ Tạm dừng...')
        return jsonify({'ok': True})
    return jsonify({'error': 'not_running'}), 400

@app.route('/api/job/<video_id>/resume', methods=['POST'])
def resume_job(video_id):
    item = queue_service.get_item(video_id)
    if item and item.get('paused'):
        item['paused'] = False
        queue_service.update_status(video_id, 'running', log_entry='▶ Tiếp tục xử lý...')
        return jsonify({'ok': True})
    return jsonify({'error': 'not_paused'}), 400


@app.route('/api/video/<video_id>')
def serve_video(video_id):
    """Serve uploaded video file for modal preview."""
    item = queue_service.get_item(video_id)
    if not item:
        return '', 404
    video_dir = os.path.dirname(item['path'])
    video_file = os.path.basename(item['path'])
    return send_from_directory(video_dir, video_file)

@app.route('/api/save_config', methods=['POST'])
def save_config():
    data = request.get_json()
    video_id = data.get('video_id')
    config = data.get('config')
    if not video_id or config is None:
        return jsonify({'error': 'Missing video_id or config'}), 400
    item = queue_service.get_item(video_id)
    if not item:
        return jsonify({'error': 'Video not found'}), 404
    item['config'] = config
    # Update voice label in queue item for display
    if 'voice' in config:
        item['voice'] = config['voice']
    queue_service._save_queue()
    return jsonify({'success': True})

@app.route('/api/apply_config_all', methods=['POST'])
def apply_config_all():
    data = request.get_json()
    config = data.get('config')
    if config is None:
        return jsonify({'error': 'Missing config'}), 400
    count = 0
    for item in queue_service.get_all():
        if item['status'] in ('uploaded', 'queued'):
            item['config'] = dict(config)
            if 'voice' in config:
                item['voice'] = config['voice']
            count += 1
    if count > 0:
        queue_service._save_queue()
    return jsonify({'success': True, 'applied_count': count})

# ─── Custom Prompts Endpoints ──────────────────
@app.route('/api/custom_prompts', methods=['GET'])
def get_custom_prompts():
    if not os.path.exists(CUSTOM_PROMPTS_FILE):
        return jsonify([])
    with open(CUSTOM_PROMPTS_FILE, 'r', encoding='utf-8') as f:
        prompts = json_module.load(f)
        # Migrate old strings
        return jsonify([{'name': f'Prompt {i+1}', 'prompt': p} if isinstance(p, str) else p for i, p in enumerate(prompts)])

@app.route('/api/custom_prompts', methods=['POST'])
def save_custom_prompt():
    data = request.json
    prompt = data.get('prompt', '').strip()
    name = data.get('name', 'Bản lưu nháp').strip()
    if not prompt:
        return jsonify({'error': 'Vui lòng nhập prompt'}), 400
        
    prompts = []
    if os.path.exists(CUSTOM_PROMPTS_FILE):
        with open(CUSTOM_PROMPTS_FILE, 'r', encoding='utf-8') as f:
            prompts = json_module.load(f)
            prompts = [{'name': f'Prompt {i+1}', 'prompt': p} if isinstance(p, str) else p for i, p in enumerate(prompts)]
            
    prompts.insert(0, {'name': name, 'prompt': prompt})
    with open(CUSTOM_PROMPTS_FILE, 'w', encoding='utf-8') as f:
        json_module.dump(prompts, f, ensure_ascii=False, indent=2)
            
    return jsonify(prompts)

@app.route('/api/custom_prompts/<int:index>', methods=['DELETE'])
def delete_custom_prompt(index):
    if not os.path.exists(CUSTOM_PROMPTS_FILE):
        return jsonify({'error': 'Not found'}), 404
    with open(CUSTOM_PROMPTS_FILE, 'r', encoding='utf-8') as f:
        prompts = json_module.load(f)
    if index < 0 or index >= len(prompts):
        return jsonify({'error': 'Invalid index'}), 400
    prompts.pop(index)
    with open(CUSTOM_PROMPTS_FILE, 'w', encoding='utf-8') as f:
        json_module.dump(prompts, f, ensure_ascii=False, indent=2)
    return jsonify(prompts)

@app.route('/api/custom_prompts/<int:index>', methods=['PUT'])
def update_custom_prompt(index):
    if not os.path.exists(CUSTOM_PROMPTS_FILE):
        return jsonify({'error': 'Not found'}), 404
        
    data = request.json
    prompt = data.get('prompt', '').strip()
    name = data.get('name', 'Bản lưu nháp').strip()
    
    if not prompt:
        return jsonify({'error': 'Vui lòng nhập prompt'}), 400
        
    with open(CUSTOM_PROMPTS_FILE, 'r', encoding='utf-8') as f:
        prompts = json_module.load(f)
        
    if index < 0 or index >= len(prompts):
        return jsonify({'error': 'Invalid index'}), 400
        
    if isinstance(prompts[index], str):
        prompts[index] = {'name': name, 'prompt': prompts[index]}
        
    prompts[index]['name'] = name
    prompts[index]['prompt'] = prompt
    
    with open(CUSTOM_PROMPTS_FILE, 'w', encoding='utf-8') as f:
        json_module.dump(prompts, f, ensure_ascii=False, indent=2)
        
    return jsonify(prompts)

@app.route('/api/voices')
def get_voices():
    """Return dynamic voice list from Edge TTS (TTS-04)."""
    try:
        voices = tts_service.get_voices()
        return jsonify(voices)
    except Exception:
        # Fallback to hardcoded list
        from services.tts_service import FALLBACK_VOICES
        return jsonify(FALLBACK_VOICES)

@app.route('/api/preview_voice')
def preview_voice():
    """Generate and return voice preview audio (TTS-06)."""
    voice_id = request.args.get('voice_id')
    if not voice_id:
        return jsonify({'error': 'Missing voice_id'}), 400
    # Read optional slider params sent from frontend
    try:
        rate = float(request.args.get('rate', 100))
        voice_vol = float(request.args.get('voiceVol', 100))
        pitch = float(request.args.get('pitch', 50))
    except (TypeError, ValueError):
        rate, voice_vol, pitch = 100, 100, 50

    # Build config dict matching _config_to_edge_params expectations
    # rate: 100 = 1.0x -> convert to 0..2 float
    preview_config = {
        'speed': rate / 100.0,
        'volume': voice_vol,
        'pitch': pitch,
    }
    try:
        audio_path = tts_service.generate_preview(voice_id, config=preview_config)
        directory = os.path.dirname(audio_path)
        filename = os.path.basename(audio_path)
        return send_from_directory(directory, filename, mimetype='audio/mpeg')
    except Exception as e:
        return jsonify({'error': str(e)}), 500


import time

def process_video_pipeline(video_id):
    """Real processing pipeline: Whisper → Translate → TTS → Audio Mix → Video Output."""
    item = queue_service.get_item(video_id)
    if not item:
        return

    def log(text):
        queue_service.update_status(video_id, 'running', log_entry=text)

    queue_service.update_status(video_id, 'running', progress=0, log_entry='🚀 Bắt đầu xử lý video')

    try:
        # ─── Step 1: Extract Audio (Real) ────────────────
        audio_path = whisper_service.extract_audio(
            video_path=item['path'],
            video_id=video_id,
            log_callback=log
        )
        queue_service.update_status(video_id, 'running', progress=10)

        # Pause check after Step 1
        while item.get('paused'):
            queue_service.update_status(video_id, 'paused')
            time.sleep(1)
        if item.get('paused') is False:
            queue_service.update_status(video_id, 'running')


        lang_config = item.get('config', {}).get('lang', 'auto')
        lang = None if lang_config == 'auto' else lang_config

        segments = whisper_service.transcribe_with_retry(
            audio_path=audio_path,
            video_id=video_id,
            lang=lang,
            log_callback=log
        )
        queue_service.update_status(video_id, 'running', progress=40)

        # Pause check after Step 2
        while item.get('paused'):
            queue_service.update_status(video_id, 'paused')
            time.sleep(1)
        if item.get('paused') is False:
            queue_service.update_status(video_id, 'running')


        item['subtitles_path'] = os.path.join(OUTPUT_DIR, video_id, 'subtitles.json')
        log(f"📝 Đã trích xuất {len(segments)} đoạn phụ đề")

        # ─── Step 3: Translation (Real) ──────────────────
        config = item.get('config', {})
        style = config.get('style', 'default')
        custom_prompt = config.get('customPrompt', config.get('custom_prompt', ''))

        translated_segments = translate_service.translate_segments(
            segments=segments,
            video_id=video_id,
            style=style,
            custom_prompt=custom_prompt,
            source_lang=lang_config if lang_config != 'auto' else 'auto',
            target_lang='vi',
            log_callback=log
        )
        queue_service.update_status(video_id, 'running', progress=60)
        item['translated_path'] = os.path.join(OUTPUT_DIR, video_id, 'translated_subtitles.json')

        # Pause check after Step 3
        while item.get('paused'):
            queue_service.update_status(video_id, 'paused')
            time.sleep(1)
        if item.get('paused') is False:
            queue_service.update_status(video_id, 'running')


        dubbing_enabled = config.get('dubbingEnabled', config.get('dubbing', True))
        if dubbing_enabled:
            voice_id = config.get('voice', 'vi-VN-HoaiMyNeural')
            tts_paths = tts_service.generate_all_segments(
                segments=translated_segments,
                video_id=video_id,
                voice_id=voice_id,
                config=config,
                log_callback=log
            )
            item['tts_dir'] = os.path.join(OUTPUT_DIR, video_id, 'tts')
        else:
            log("⏩ Lồng tiếng tắt — bỏ qua TTS")
        queue_service.update_status(video_id, 'running', progress=80)

        # Pause check after Step 4
        while item.get('paused'):
            queue_service.update_status(video_id, 'paused')
            time.sleep(1)
        if item.get('paused') is False:
            queue_service.update_status(video_id, 'running')


        final_audio_path = None

        # 5a: Demucs voice separation (optional)
        keep_bg = config.get('smartVoice', config.get('keep_background', True))
        if dubbing_enabled and keep_bg:
            try:
                demucs_result = audio_service.separate_vocals(
                    audio_path=audio_path,
                    video_id=video_id,
                    log_callback=log
                )
                bg_audio = demucs_result.get('no_vocals')
            except Exception:
                log("⚠️ Tính năng tách âm (Demucs) không hoạt động trên hệ điều hành này. Bỏ qua và tạo video chỉ có giọng thuyết minh AI.")
                bg_audio = None
        else:
            bg_audio = None

        queue_service.update_status(video_id, 'running', progress=85)

        # 5b: Audio mixing (TTS + background)
        if dubbing_enabled:
            final_audio_path = audio_service.mix_audio(
                tts_dir=os.path.join(OUTPUT_DIR, video_id, 'tts'),
                segments=translated_segments,
                video_id=video_id,
                bg_audio_path=bg_audio,
                config=config,
                log_callback=log
            )

        queue_service.update_status(video_id, 'running', progress=90)

        # 5c: Video processing (hardsub + blur + logo + ratio + encoding)
        output_video = video_service.process_video(
            video_path=item['path'],
            video_id=video_id,
            final_audio_path=final_audio_path,
            segments=translated_segments,
            config=config,
            log_callback=log
        )
        item['output_video'] = output_video

        queue_service.update_status(video_id, 'done', progress=100, log_entry='✅ Hoàn thành xử lý video!')

    except WhisperServiceError as e:
        error_msg = f"❌ {e.message_vi}"
        if e.technical_detail:
            error_msg += f"\n[Technical] {e.technical_detail}"
        queue_service.update_status(video_id, 'error', error=e.message_vi, log_entry=error_msg)

    except TranslateServiceError as e:
        error_msg = f"❌ {e.message_vi}"
        if e.technical_detail:
            error_msg += f"\n[Technical] {e.technical_detail}"
        queue_service.update_status(video_id, 'error', error=e.message_vi, log_entry=error_msg)

    except TTSServiceError as e:
        error_msg = f"❌ {e.message_vi}"
        if e.technical_detail:
            error_msg += f"\n[Technical] {e.technical_detail}"
        queue_service.update_status(video_id, 'error', error=e.message_vi, log_entry=error_msg)

    except AudioServiceError as e:
        error_msg = f"❌ {e.message_vi}"
        if e.technical_detail:
            error_msg += f"\n[Technical] {e.technical_detail}"
        queue_service.update_status(video_id, 'error', error=e.message_vi, log_entry=error_msg)

    except VideoServiceError as e:
        error_msg = f"❌ {e.message_vi}"
        if e.technical_detail:
            error_msg += f"\n[Technical] {e.technical_detail}"
        queue_service.update_status(video_id, 'error', error=e.message_vi, log_entry=error_msg)

    except Exception as e:
        error_msg = f"❌ Lỗi không xác định — {type(e).__name__}\n[Technical] {str(e)}"
        queue_service.update_status(video_id, 'error', error=str(e), log_entry=error_msg)


def process_queue_sequential():
    """Process all pending/uploaded videos one by one."""
    items = queue_service.get_all()
    pending = [i for i in items if i['status'] in ('uploaded', 'queued')]

    for item in pending:
        queue_service.update_status(item['id'], 'queued', log_entry='Đang chờ trong hàng đợi...')

    for item in pending:
        try:
            process_video_pipeline(item['id'])
        except Exception as e:
            queue_service.update_status(item['id'], 'error', error=str(e), log_entry=f'❌ Lỗi: {str(e)}')

def find_free_port():
    """Find a random free port on localhost."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(('127.0.0.1', 0))
        return s.getsockname()[1]

def run_flask(port):
    """Run the Flask server."""
    app.run(host='127.0.0.1', port=port, debug=False, threaded=True)

def main():
    port = find_free_port()
    print(f"[*] Starting Flask server on port {port}...")
    
    # Run Flask in a background thread
    t = threading.Thread(target=run_flask, args=(port,), daemon=True)
    t.start()
    
    # Create pywebview window
    print("[*] Creating WebView window...")
    window = webview.create_window(
        title='Tool_TransDouyin',
        url=f'http://127.0.0.1:{port}/',
        width=1280,
        height=800,
        frameless=False, # Set to False for now to allow easier debugging, will toggle later
        min_size=(1024, 768)
    )
    
    webview.start()

if __name__ == '__main__':
    # Ensure directories exist
    os.makedirs(STATIC_DIR, exist_ok=True)
    os.makedirs(TEMPLATE_DIR, exist_ok=True)
    main()
