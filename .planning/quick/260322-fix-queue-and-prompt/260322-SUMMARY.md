# Quick Task: Fix queue persistence and prompt management

## Objective
Fix video queue persistence (so videos remain in queue and retain configuration after app restart) and add a custom prompt save/delete feature in the config modal.

## Changes Made
- **queue_service.py**: Added `_load_queue()` and `_save_queue()` to persist queue state to `uploads/queue.json`.
- **app.py**: Added APIs `/api/custom_prompts` (GET, POST, PUT, DELETE) to persist translation prompts in `config/custom_prompts.json` as named objects `{"name": "...", "prompt": "..."}`.
- **index.html**: Added a dedicated `<optgroup>` in the "Văn phong dịch" dropdown, dynamic fields for saving prompt name, and an "Cập nhật nhãn" button.
- **main.js**: Loaded custom prompts into the `<select>` dropdown, added logic to sync `custom_X` selections to the config properly, and implemented save/update/delete handlers directly integrated with the dropdown state.

## Date completed
2026-03-22
