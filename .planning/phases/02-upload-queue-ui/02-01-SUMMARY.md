---
phase: "02"
plan: "02-01"
subsystem: "upload-queue-ui"
tags: [flask, upload, queue, drag-drop, ffmpeg]
requires: []
provides: [upload-api, queue-service, drop-zone-ui, thumbnail-api]
affects: [app.py, index.html, style.css]
tech-stack:
  added: [QueueService, FormData, FileSystem API]
  patterns: [in-memory-queue, multipart-upload, thumbnail-extraction]
key-files:
  created:
    - src/tool_transdouyin/services/queue_service.py
    - src/tool_transdouyin/static/js/main.js
  modified:
    - src/tool_transdouyin/app.py
    - src/tool_transdouyin/templates/index.html
    - src/tool_transdouyin/static/css/style.css
key-decisions:
  - In-memory queue dict (video_id → item) chosen over SQLite for simplicity in this phase
  - Files copied to uploads/ with uuid prefix for collision safety
  - Thumbnail extraction via ffmpeg subprocess (best-effort, graceful fallback)
  - All queue API routes also added in this plan to avoid splitting app.py edits
requirements-completed: [QUEUE-01]
duration: "~12 min"
completed: "2026-03-22T10:12:00Z"
---

# Phase 2 Plan 02-01: Upload API + File Handling + Drop Zone UI Summary

Flask upload backend and drag-drop UI implementing video file ingestion with thumbnail extraction, in-memory queue management, and all essential queue action API endpoints.

## Duration
~12 min | Start: 2026-03-22T09:59:53Z | End: 2026-03-22T10:12:00Z
Tasks: 5 code tasks | Files: 5 (2 created, 3 modified)

## What Was Built

- **`QueueService`** — in-memory queue manager: `add_video()` saves files to `uploads/`, extracts thumbnail via ffmpeg, gets duration via ffprobe, creates dict entry with status/progress/log/voice fields
- **Upload API** — `POST /api/upload` accepts multipart `files[]`, calls `queue_service.add_video()` per file, returns `{uploaded, errors, total}`
- **Queue endpoints** — `GET /api/queue`, `GET /api/thumbnail/<id>`, `POST /api/queue/<id>/remove`, `POST /api/queue/<id>/start`, `POST /api/queue/start-all`, `POST /api/queue/<id>/retry`
- **Mock processing** — `process_video_mock()` simulates 4 steps (Whisper, translate, TTS, encode) with 5% progress increments; `process_queue_sequential()` processes all pending items one-by-one in background thread
- **Drop Zone HTML** — `.card#card-upload` with `.step-badge`, `.drop-zone`, `#video-input[multiple]`, `.drop-content`, `#upload-status`
- **Queue List HTML** — `.card#card-queue` (hidden when empty), queue count badge, `.queue-list`, "Bắt đầu xử lý hàng đợi" button
- **CSS** — Full card styles, drop zone hover/drag-over, queue item layout, thumbnail, status badges (5 states), progress bar with animation, inline log, all button variants (btn-primary, btn-ghost, btn-danger)
- **`main.js`** — `initDropZone()`, folder scanning via File API, `handleFiles()` with FormData upload, `renderQueueItem()` with full HTML generation, `escapeHtml()` for XSS safety, polling via setInterval during processing

## Next
Ready for plan 02-02 (queue list rendering — already implemented inline in this plan's main.js and app.py)

## Deviations from Plan

**[Rule 2 - Missing Critical] XSS escaping** — Added `escapeHtml()` for filename, voice label, error message, and log entries rendering — not in plan but critical for security when rendering user-supplied filenames.

**[Scope expansion] Queue action routes** — Plan 02-01 only called for `/api/upload`, `/api/queue`, `/api/thumbnail`. However, since app.py was already open, also added all queue action routes (`/remove`, `/start`, `/start-all`, `/retry`) and the `process_video_mock` / `process_queue_sequential` functions that were planned for 02-02. This prevents double-editing app.py.

**[Scope expansion] Full main.js** — Implemented complete queue rendering JS (from 02-02 scope) in main.js to avoid splitting the file across two commits.

Total deviations: 1 security fix (auto), 2 scope expansions (beneficial). Impact: Plan 02-02 now only needs SUMMARY.md creation (all code is done).

## Self-Check: PASSED
- `src/tool_transdouyin/services/queue_service.py` exists ✓
- `src/tool_transdouyin/static/js/main.js` exists ✓
- git log contains feat(02-01) commits ✓
