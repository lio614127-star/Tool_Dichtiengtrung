---
plan: "07-01"
phase: 7
title: "SSE Progress Streaming + 4-Step Pipeline UI"
status: complete
completed_at: "2026-03-22"
---

# Summary: Plan 07-01 — SSE Progress Streaming + 4-Step Pipeline UI

## What Was Built

### SSE Backend (`app.py`)
- Added `from flask import Response, stream_with_context` and `import json as json_module`
- Added `GET /api/progress/<video_id>` SSE endpoint that:
  - Polls queue item every 500ms (throttled)
  - Maps progress (0-100) → pipeline step (whisper/translate/tts/merge)
  - Extracts new log entries from `item['log']` (dicts → formatted strings)
  - Yields JSON events with `step`, `status`, `progress`, `logs`
  - Auto-closes when status is `done` or `error`

### `progress.css` (new)
- `.pipeline-stepper` horizontal flex container with 4 steps
- `.pipeline-step` with 4 states: `waiting`, `running` (pulse animation), `done`, `error`
- `.step-progress` mini progress bar inside each step
- `.pipeline-connector` lines between steps
- `.progress-log` scrollable monospace log area (200px)
- `.subtitle-table` 2-column table for Gốc/Dịch preview
- `.tab-btn` / `.progress-tabs` tab switcher
- `@keyframes pulse` animation for active step

### `progress.js` (new)
- `startProgressTracking(videoId)` — opens EventSource, handles messages
- `updatePipelineStepper(step, status, progress)` — updates all 4 step states
- `appendLogs(logs)` — appends log entries with auto-scroll
- `getStepProgress(overall, stepIndex)` — maps overall% to per-step%
- `showResultButton(videoId)` — adds "Xem kết quả" button on done
- Tab switching (Log / Phụ đề)

### `index.html` (modified)
- Added `<link>` for `progress.css` and `result-viewer.css`
- Added `#progress-container` with full 4-step pipeline stepper HTML
- Added `<script>` tags for `progress.js` and `result-viewer.js`

## Key Files Created/Modified
- `src/tool_transdouyin/app.py` — added SSE endpoint
- `src/tool_transdouyin/static/css/progress.css` — NEW
- `src/tool_transdouyin/static/js/progress.js` — NEW
- `src/tool_transdouyin/templates/index.html` — modified

## Self-Check: PASSED
All acceptance criteria verified programmatically.
