---
plan: "07-03"
phase: 7
title: "Download + Open Folder + Pause/Resume"
status: complete
completed_at: "2026-03-22"
---

# Summary: Plan 07-03 — Download + Open Folder + Pause/Resume

## What Was Built

### Download Endpoints (`app.py`)
- `GET /api/download/<video_id>/video` — sends `output_video.mp4` as attachment
- `GET /api/download/<video_id>/srt` — sends `subtitles.srt` as attachment
- `GET /api/open_folder/<video_id>` — opens output folder with `subprocess.Popen(['explorer', folder])`

### Pause/Resume Endpoints (`app.py`)
- `POST /api/job/<video_id>/pause` — sets `item['paused'] = True`, updates status to `paused`
- `POST /api/job/<video_id>/resume` — clears `item['paused']`, updates status to `running`

### Pipeline Pause Integration (`process_video_pipeline()` in `app.py`)
Added `while item.get('paused')` check (sleeps 1s) between all 4 steps:
- After Step 1 (progress=10, before Whisper transcription)
- After Step 2 (progress=40, before Translation)
- After Step 3 (progress=60, before TTS)
- After Step 4 (progress=80, before Audio/Video processing)

### UI (`index.html`)
- Result modal download buttons (`#btn-download-video`, `#btn-download-srt`) already added in 07-02 HTML
- `result-viewer.js` sets download hrefs dynamically via `openResultViewer()`
- `openOutputFolder()` calls `/api/open_folder/`

## Key Files Modified
- `src/tool_transdouyin/app.py` — download, open_folder, pause_job, resume_job, pipeline pause checks

## Self-Check: PASSED
All acceptance criteria verified programmatically.
