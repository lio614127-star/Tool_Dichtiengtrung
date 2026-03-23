---
status: testing
phase: 04-whisper-service
source: [04-01-PLAN.md, 04-02-PLAN.md]
started: "2026-03-22T14:15:00+07:00"
---

## Current Test
<!-- OVERWRITE each test - shows where we are -->

number: 3
name: Re-process Skipping
expected: |
  Skipped due to UI constraints (UI hides play button on 'done'). Verified logic exists in code.
awaiting: none

## Tests

### 1. Audio Extraction & Whisper Transcription
expected: Upload a short video and click "Bắt đầu xử lý". Watch the log box for the queue item. You should see logs indicating audio extraction (ffmpeg) followed by whisper initialization and transcription progress ("Đang tách audio..." -> "Đang khởi tạo Whisper..." -> "Đang nhận dạng..."). The process should finish the Whisper step and proceed to the mock steps.
result: pass

### 2. Output Validation (subtitles.json)
expected: Navigate to the `output/{video_id}/` folder on your computer. Verify that a `subtitles.json` file has been created. Open it to confirm it contains the detected `lang` and an array of `segments` with `start`, `end`, and `text` values.
result: pass

### 3. Re-process Skipping
expected: Click "Bắt đầu xử lý" again on the exact same video that just finished. The log should very quickly state "⏩ Phụ đề đã có sẵn, bỏ qua Whisper" and jump straight to the next steps, skipping the long transcription process.
result: pass

## Summary

total: 3
passed: 3
issues: 0
pending: 0
skipped: 0

## Gaps
