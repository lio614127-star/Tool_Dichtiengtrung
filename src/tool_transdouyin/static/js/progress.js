/* ─── Phase 7: Progress Tracking ─────────────────────────── */

let _progressSource = null;

/**
 * Start real-time progress tracking for a video job via SSE.
 * @param {string} videoId 
 */
function startProgressTracking(videoId) {
    // Close existing source if any
    if (_progressSource) {
        _progressSource.close();
        _progressSource = null;
    }

    // Show progress container
    const container = document.getElementById('progress-container');
    if (container) container.style.display = 'block';

    // Reset stepper to waiting state
    resetPipelineStepper();

    const source = new EventSource('/api/progress/' + videoId);
    _progressSource = source;

    source.onmessage = function(event) {
        try {
            const data = JSON.parse(event.data);

            if (data.error) {
                console.warn('[Progress] SSE error:', data.error);
                source.close();
                return;
            }

            updatePipelineStepper(data.step, data.status, data.progress);
            appendLogs(data.logs);

            if (data.status === 'done') {
                source.close();
                _progressSource = null;
                showResultButton(videoId);
            } else if (data.status === 'error') {
                source.close();
                _progressSource = null;
            }
        } catch (e) {
            console.error('[Progress] Parse error:', e);
        }
    };

    source.onerror = function() {
        // EventSource auto-reconnects on error — no action needed
        // Unless we explicitly closed it
    };
}

/**
 * Stop progress tracking.
 */
function stopProgressTracking() {
    if (_progressSource) {
        _progressSource.close();
        _progressSource = null;
    }
}

/**
 * Reset all pipeline steps to 'waiting' state.
 */
function resetPipelineStepper() {
    const steps = ['whisper', 'translate', 'tts', 'merge'];
    steps.forEach(step => {
        const el = document.getElementById('step-' + step);
        if (el) {
            el.className = 'pipeline-step waiting';
            const fill = el.querySelector('.step-progress-fill');
            if (fill) fill.style.width = '0%';
        }
    });
    // Clear log
    const logEl = document.getElementById('progress-log');
    if (logEl) logEl.innerHTML = '';
}

/**
 * Get per-step progress percentage based on overall progress value.
 * @param {number} overallProgress 0-100
 * @param {number} stepIndex 0=whisper,1=translate,2=tts,3=merge
 * @returns {number} 0-100
 */
function getStepProgress(overallProgress, stepIndex) {
    // Progress ranges: whisper 0-40, translate 40-60, tts 60-80, merge 80-100
    const ranges = [
        [0, 40],
        [40, 60],
        [60, 80],
        [80, 100]
    ];
    const [start, end] = ranges[stepIndex];
    if (overallProgress <= start) return 0;
    if (overallProgress >= end) return 100;
    return Math.round((overallProgress - start) / (end - start) * 100);
}

/**
 * Update the pipeline stepper UI based on current step and status.
 * @param {string} currentStep  – 'whisper'|'translate'|'tts'|'merge'
 * @param {string} status       – 'running'|'done'|'error'|'paused'
 * @param {number} progress     – 0-100
 */
function updatePipelineStepper(currentStep, status, progress) {
    const steps = ['whisper', 'translate', 'tts', 'merge'];
    const stepIndex = steps.indexOf(currentStep);

    steps.forEach((step, i) => {
        const el = document.getElementById('step-' + step);
        if (!el) return;

        el.className = 'pipeline-step';

        if (i < stepIndex) {
            el.classList.add('done');
        } else if (i === stepIndex) {
            if (status === 'error') {
                el.classList.add('error');
            } else if (status === 'done') {
                el.classList.add('done');
            } else {
                el.classList.add('running');
            }
        } else {
            el.classList.add('waiting');
        }

        // Update mini progress bar
        const fill = el.querySelector('.step-progress-fill');
        if (fill) {
            if (i < stepIndex) {
                fill.style.width = '100%';
            } else if (i === stepIndex) {
                fill.style.width = getStepProgress(progress, i) + '%';
            } else {
                fill.style.width = '0%';
            }
        }
    });
}

/**
 * Append new log entries to the log panel with auto-scroll.
 * @param {string[]} logs 
 */
function appendLogs(logs) {
    if (!logs || logs.length === 0) return;
    const logEl = document.getElementById('progress-log');
    if (!logEl) return;

    logs.forEach(logText => {
        const div = document.createElement('div');
        div.className = 'log-entry';
        div.textContent = logText;
        logEl.appendChild(div);
    });

    // Auto-scroll to bottom
    logEl.scrollTop = logEl.scrollHeight;
}

/**
 * Show the result/download button once processing is done.
 * @param {string} videoId 
 */
function showResultButton(videoId) {
    // Find the queue item for this video and update its action buttons
    const card = document.querySelector(`[data-id="${videoId}"]`);
    if (card) {
        const actionsEl = card.querySelector('.item-actions');
        if (actionsEl && !actionsEl.querySelector('.btn-view-result')) {
            const btn = document.createElement('button');
            btn.className = 'btn-ghost btn-sm btn-view-result';
            btn.textContent = '🎬 Xem kết quả';
            btn.onclick = () => openResultViewer(videoId);
            actionsEl.prepend(btn);
        }
    }
}

// ─── Tab Switching ─────────────────────────────────────────

document.addEventListener('DOMContentLoaded', function() {
    const progressContainer = document.getElementById('progress-container');
    if (!progressContainer) return;

    progressContainer.addEventListener('click', function(e) {
        const btn = e.target.closest('.tab-btn');
        if (!btn) return;

        const tabName = btn.dataset.tab;
        if (!tabName) return;

        // Update active button
        progressContainer.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
        btn.classList.add('active');

        // Show/hide tab content
        progressContainer.querySelectorAll('.tab-content').forEach(content => {
            const isActive = content.id === (tabName === 'log' ? 'progress-log' : 'subtitle-preview');
            content.style.display = isActive ? '' : 'none';
        });
    });
});
