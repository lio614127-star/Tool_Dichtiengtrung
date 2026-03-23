/* ─── Phase 7: Result Viewer JavaScript ────────────────────── */

let _currentResultVideoId = null;

/**
 * Open the result viewer modal for a completed video.
 * @param {string} videoId
 */
function openResultViewer(videoId) {
    _currentResultVideoId = videoId;

    fetch('/api/result/' + videoId)
        .then(r => r.json())
        .then(data => {
            if (data.error) {
                console.error('[ResultViewer] Error:', data.error);
                return;
            }
            showResultModal(data, videoId);
        })
        .catch(err => console.error('[ResultViewer] Fetch error:', err));
}

/**
 * Populate and show the result modal.
 * @param {Object} data  – API response from /api/result/<id>
 * @param {string} videoId
 */
function showResultModal(data, videoId) {
    const modal = document.getElementById('result-modal');
    const video = document.getElementById('result-video');

    if (!modal || !video) return;

    // Set video source
    video.src = data.video_url || '';
    video.load();

    // Set download links
    const btnVideo = document.getElementById('btn-download-video');
    const btnSrt = document.getElementById('btn-download-srt');
    if (btnVideo) {
        btnVideo.href = '/api/download/' + videoId + '/video';
        btnVideo.download = (data.filename || videoId) + '_output.mp4';
    }
    if (btnSrt) {
        btnSrt.href = '/api/download/' + videoId + '/srt';
        btnSrt.download = (data.filename || videoId) + '_subtitles.srt';
        if (!data.has_srt) btnSrt.style.display = 'none';
        else btnSrt.style.display = '';
    }

    // Populate subtitle sidebar
    const sidebar = document.getElementById('subtitle-list');
    if (sidebar) {
        sidebar.innerHTML = '';
        const subtitles = data.subtitles || [];

        subtitles.forEach((sub, i) => {
            const row = document.createElement('div');
            row.className = 'subtitle-row';
            row.dataset.start = sub.start;
            row.dataset.end = sub.end;

            const timeEl = document.createElement('span');
            timeEl.className = 'time';
            timeEl.textContent = formatTime(sub.start);

            const textEl = document.createElement('span');
            textEl.className = 'text';
            textEl.textContent = sub.translated_text || sub.text || '';

            row.appendChild(timeEl);
            row.appendChild(textEl);
            row.onclick = () => { video.currentTime = sub.start; };
            sidebar.appendChild(row);
        });
    }

    // Show modal
    modal.style.display = 'flex';

    // Sync subtitles during playback
    video.ontimeupdate = () => syncSubtitles(video.currentTime);
}

/**
 * Highlight the currently active subtitle row and auto-scroll.
 * @param {number} currentTime  – seconds
 */
function syncSubtitles(currentTime) {
    const rows = document.querySelectorAll('#subtitle-list .subtitle-row');
    rows.forEach(row => {
        const start = parseFloat(row.dataset.start);
        const end = parseFloat(row.dataset.end);
        if (currentTime >= start && currentTime <= end) {
            if (!row.classList.contains('active')) {
                row.classList.add('active');
                row.scrollIntoView({ behavior: 'smooth', block: 'center' });
            }
        } else {
            row.classList.remove('active');
        }
    });
}

/**
 * Close the result viewer modal and pause video.
 */
function closeResultViewer() {
    const modal = document.getElementById('result-modal');
    const video = document.getElementById('result-video');

    if (modal) modal.style.display = 'none';
    if (video) {
        video.pause();
        video.src = '';
        video.ontimeupdate = null;
    }
    _currentResultVideoId = null;
}

/**
 * Open the output folder in the file explorer.
 */
function openOutputFolder() {
    if (!_currentResultVideoId) return;
    fetch('/api/open_folder/' + _currentResultVideoId)
        .then(r => r.json())
        .then(data => {
            if (data.error) console.error('[ResultViewer] Open folder error:', data.error);
        })
        .catch(err => console.error('[ResultViewer] Open folder fetch error:', err));
}

/**
 * Format seconds to mm:ss string.
 * @param {number} seconds
 * @returns {string}
 */
function formatTime(seconds) {
    if (!seconds || isNaN(seconds)) return '0:00';
    const m = Math.floor(seconds / 60);
    const s = Math.floor(seconds % 60);
    return `${m}:${s.toString().padStart(2, '0')}`;
}

// ── Close modal on overlay click ─────────────────────────────
document.addEventListener('DOMContentLoaded', function() {
    const overlay = document.getElementById('result-modal');
    if (overlay) {
        overlay.addEventListener('click', function(e) {
            if (e.target === overlay) closeResultViewer();
        });
    }
});
