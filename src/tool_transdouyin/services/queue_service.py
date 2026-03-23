import os
import uuid
import subprocess
import json
from datetime import datetime

ALLOWED_EXTENSIONS = {'.mp4', '.mkv', '.avi', '.mov', '.webm', '.flv', '.ts'}
MAX_FILE_SIZE = 2 * 1024 * 1024 * 1024  # 2GB


class QueueService:
    def __init__(self, upload_dir='uploads', thumbnail_dir='thumbnails'):
        self.upload_dir = upload_dir
        self.thumbnail_dir = thumbnail_dir
        self.queue = {}  # id -> queue_item dict
        self.queue_file = os.path.join(upload_dir, 'queue.json')
        os.makedirs(upload_dir, exist_ok=True)
        os.makedirs(thumbnail_dir, exist_ok=True)
        self._load_queue()

    def _load_queue(self):
        if os.path.exists(self.queue_file):
            try:
                with open(self.queue_file, 'r', encoding='utf-8') as f:
                    self.queue = json.load(f)
            except Exception:
                self.queue = {}

    def _save_queue(self):
        try:
            with open(self.queue_file, 'w', encoding='utf-8') as f:
                json.dump(self.queue, f, ensure_ascii=False, indent=2)
        except Exception:
            pass

    def add_video(self, file_obj, original_filename):
        """Save uploaded file and create queue entry. Returns queue item dict."""
        ext = os.path.splitext(original_filename)[1].lower()
        if ext not in ALLOWED_EXTENSIONS:
            raise ValueError(f"Unsupported format: {ext}")

        video_id = str(uuid.uuid4())[:8]
        safe_name = f"{video_id}{ext}"
        save_path = os.path.join(self.upload_dir, safe_name)
        file_obj.save(save_path)

        file_size = os.path.getsize(save_path)
        if file_size > MAX_FILE_SIZE:
            os.remove(save_path)
            raise ValueError("File too large (max 2GB)")

        # Extract thumbnail
        thumb_path = os.path.join(self.thumbnail_dir, f"{video_id}.jpg")
        self._extract_thumbnail(save_path, thumb_path)

        # Get duration
        duration = self._get_duration(save_path)

        item = {
            'id': video_id,
            'filename': original_filename,
            'path': save_path,
            'thumbnail': thumb_path if os.path.exists(thumb_path) else None,
            'file_size': file_size,
            'duration': duration,
            'status': 'uploaded',  # uploaded → queued → running → done / error
            'progress': 0,
            'voice': 'vi-VN-HoaiMyNeural',
            'log': [],
            'config': {},
            'error': None,
            'created_at': datetime.now().isoformat()
        }
        self.queue[video_id] = item
        self._save_queue()
        return item

    def get_all(self):
        """Return list of all queue items ordered by creation."""
        return sorted(self.queue.values(), key=lambda x: x['created_at'])

    def get_item(self, video_id):
        return self.queue.get(video_id)

    def remove_item(self, video_id):
        item = self.queue.pop(video_id, None)
        if item:
            # Clean up files
            if os.path.exists(item['path']):
                os.remove(item['path'])
            if item.get('thumbnail') and os.path.exists(item['thumbnail']):
                os.remove(item['thumbnail'])
            self._save_queue()
        return item is not None

    def update_status(self, video_id, status, progress=None, log_entry=None, error=None):
        item = self.queue.get(video_id)
        if not item:
            return False
        item['status'] = status
        if progress is not None:
            item['progress'] = progress
        if log_entry:
            item['log'].append({'time': datetime.now().strftime('%H:%M:%S'), 'text': log_entry})
        if error:
            item['error'] = error
        self._save_queue()
        return True

    def _extract_thumbnail(self, video_path, thumb_path):
        """Extract a frame at 1 second using ffmpeg."""
        try:
            subprocess.run([
                'ffmpeg', '-y', '-i', video_path,
                '-ss', '00:00:01', '-vframes', '1',
                '-vf', 'scale=184:-1',
                thumb_path
            ], capture_output=True, timeout=15)
        except Exception:
            pass  # Thumbnail extraction is best-effort

    def _get_duration(self, video_path):
        """Get video duration in seconds using ffprobe."""
        try:
            result = subprocess.run([
                'ffprobe', '-v', 'error',
                '-show_entries', 'format=duration',
                '-of', 'default=noprint_wrappers=1:nokey=1',
                video_path
            ], capture_output=True, text=True, timeout=10)
            return float(result.stdout.strip())
        except Exception:
            return 0
