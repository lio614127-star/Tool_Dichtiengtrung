# Phase 1 Research: App Foundation

## Technical Stack
- **Backend**: Flask 3.0+
- **Desktop Wrapper**: pywebview 5.0+
- **GPU Detection**: `torch` (primary) or `numba` (secondary).
- **Process Management**: Python `threading` to run Flask and pywebview together.

## Implementation Details

### 1. Flask + pywebview Integration
- Use a `threading.Thread` to start the Flask app.
- Use `socket` to find a free port dynamically if not hardcoded to a safe default (e.g., 5555).
- `webview.create_window` will point to `http://127.0.0.1:{port}`.

### 2. Window Styling
- `frameless=True` will be used to allow the custom CSS title bar from the original design.
- Need to handle window dragging in HTML/JS if frameless.

### 3. Backend Status Logic
- **CPU/GPU**: Use `psutil` for CPU/RAM and `torch.cuda` for GPU detection.
- **FFmpeg**: Check version via `subprocess.run(['ffmpeg', '-version'])`. If missing, prepare auto-download logic from a stable static build provider (e.g., gyan.dev for Windows).
- **AI Models**: Check `_internal/models/` path for specific files (`.onnx`, `.bin`).

### 4. Folder Structure
- `src/tool_transdouyin/` (Package root)
  - `app.py` (Flask + WebView entry)
  - `services/` (Backend logic)
    - `system_service.py` (Status detection)
  - `static/` (CSS/JS/Images)
  - `templates/` (HTML)

## Dependencies to Install
- `flask`
- `pywebview`
- `psutil`
- `torch` (if not already present)
- `requests` (for ffmpeg download)
- `python-dotenv`
