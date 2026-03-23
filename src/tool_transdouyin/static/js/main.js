// ═══════════════════════════════════════════════════════
//  Tool_TransDouyin — Main JavaScript
// ═══════════════════════════════════════════════════════

const VIDEO_EXTENSIONS = ['.mp4', '.mkv', '.avi', '.mov', '.webm', '.flv', '.ts'];

// ─── Drop Zone ─────────────────────────────────────────
function initDropZone() {
    const dropZone = document.getElementById('drop-zone');
    const fileInput = document.getElementById('video-input');

    if (!dropZone || !fileInput) return;

    // Click to open file picker
    dropZone.addEventListener('click', () => fileInput.click());

    // File input change
    fileInput.addEventListener('change', (e) => {
        if (e.target.files.length > 0) {
            handleFiles(Array.from(e.target.files));
            e.target.value = '';
        }
    });

    // Drag events
    ['dragenter', 'dragover'].forEach(evt => {
        dropZone.addEventListener(evt, (e) => {
            e.preventDefault();
            e.stopPropagation();
            dropZone.classList.add('drag-over');
        });
    });

    ['dragleave', 'drop'].forEach(evt => {
        dropZone.addEventListener(evt, (e) => {
            e.preventDefault();
            e.stopPropagation();
            dropZone.classList.remove('drag-over');
        });
    });

    dropZone.addEventListener('drop', async (e) => {
        const items = e.dataTransfer.items;
        const files = [];

        if (items) {
            for (const item of items) {
                const entry = item.webkitGetAsEntry ? item.webkitGetAsEntry() : null;
                if (entry) {
                    if (entry.isDirectory) {
                        const dirFiles = await scanDirectory(entry);
                        files.push(...dirFiles);
                    } else {
                        const file = item.getAsFile();
                        if (file && isVideoFile(file.name)) files.push(file);
                    }
                } else {
                    const file = item.getAsFile();
                    if (file && isVideoFile(file.name)) files.push(file);
                }
            }
        } else {
            for (const file of e.dataTransfer.files) {
                if (isVideoFile(file.name)) files.push(file);
            }
        }

        if (files.length > 0) {
            handleFiles(files);
        } else {
            showStatus('⚠️ Không tìm thấy file video hợp lệ', 'warning');
        }
    });
}

function isVideoFile(filename) {
    const ext = '.' + filename.split('.').pop().toLowerCase();
    return VIDEO_EXTENSIONS.includes(ext);
}

async function scanDirectory(dirEntry) {
    return new Promise((resolve) => {
        const reader = dirEntry.createReader();
        const files = [];

        function readEntries() {
            reader.readEntries(async (entries) => {
                if (entries.length === 0) {
                    resolve(files);
                    return;
                }
                for (const entry of entries) {
                    if (entry.isFile) {
                        const file = await new Promise(res => entry.file(f => res(f)));
                        if (isVideoFile(file.name)) files.push(file);
                    } else if (entry.isDirectory) {
                        const subFiles = await scanDirectory(entry);
                        files.push(...subFiles);
                    }
                }
                readEntries(); // Continue reading (handles >100 entries)
            });
        }
        readEntries();
    });
}

async function handleFiles(files) {
    showStatus(`⏳ Đang tải lên ${files.length} video...`, 'info');

    const formData = new FormData();
    files.forEach(f => formData.append('files', f));

    try {
        const response = await fetch('/api/upload', {
            method: 'POST',
            body: formData
        });

        if (!response.ok) {
            throw new Error(`Upload failed: ${response.status}`);
        }

        const data = await response.json();

        if (data.total > 0) {
            showStatus(`✅ Đã tải lên ${data.total} video thành công`, 'success');
            refreshQueue();
        }

        if (data.errors && data.errors.length > 0) {
            const errMsg = data.errors.map(e => `${e.filename}: ${e.error}`).join(', ');
            showStatus(`⚠️ ${data.total} thành công, ${data.errors.length} lỗi: ${errMsg}`, 'warning');
        }

        if (data.total === 0 && (!data.errors || data.errors.length === 0)) {
            showStatus('⚠️ Không có file nào được tải lên', 'warning');
        }
    } catch (err) {
        console.error('Upload error:', err);
        showStatus(`❌ Lỗi tải lên: ${err.message}`, 'error');
    }
}

function showStatus(text, type = 'info') {
    const el = document.getElementById('upload-status');
    if (!el) return;
    el.textContent = text;
    el.style.color = {
        error: 'var(--error)', success: 'var(--success)',
        warning: 'var(--warning)', info: 'var(--text-dim)'
    }[type] || 'var(--text-dim)';

    setTimeout(() => { if (el.textContent === text) el.textContent = ''; }, 5000);
}

// ─── Backend Status Polling ────────────────────────────
async function updateStatus() {
    try {
        const response = await fetch('/api/backend/status');
        const data = await response.json();

        const valCompute = document.getElementById('val-compute');
        const valWhisper = document.getElementById('val-whisper');
        const valDemucs = document.getElementById('val-demucs');
        const valEncoder = document.getElementById('val-encoder');
        const badge = document.getElementById('status-badge');
        const summary = document.getElementById('status-summary');

        if (valCompute) valCompute.innerText = data.gpu.available ? data.gpu.name : data.cpu.name;
        if (valWhisper) valWhisper.innerText = data.models.whisper ? 'Sẵn sàng' : 'Chưa cài đặt';
        if (valDemucs) valDemucs.innerText = data.models.demucs ? 'Sẵn sàng' : 'Chưa cài đặt';
        if (valEncoder) valEncoder.innerText = data.ffmpeg.available ? 'FFmpeg Ready' : 'Thiếu FFmpeg';

        if (badge && summary) {
            if (data.gpu.available) {
                badge.innerText = 'GPU Mode';
                badge.classList.add('online');
                summary.innerText = 'Hệ thống đã sẵn sàng xử lý bằng GPU tăng tốc.';
            } else {
                badge.innerText = 'CPU Mode';
                badge.classList.remove('online');
                summary.innerText = 'Hệ thống sẵn sàng (Chế độ CPU - Chậm hơn).';
            }
        }
    } catch (err) {
        console.error('Failed to fetch status:', err);
    }
}

// ─── Queue Rendering ───────────────────────────────────
let queueData = [];
let queuePollInterval = null;

async function refreshQueue() {
    try {
        const resp = await fetch('/api/queue');
        queueData = await resp.json();
        renderQueue(queueData);
    } catch (err) {
        console.error('Failed to refresh queue:', err);
    }
}

function renderQueue(items) {
    const cardQueue = document.getElementById('card-queue');
    const listEl = document.getElementById('queue-list');
    const countBadge = document.getElementById('queue-count-badge');
    const startBtn = document.getElementById('btn-start-queue');

    if (!cardQueue || !listEl) return;

    // Show/hide queue section
    cardQueue.style.display = items.length > 0 ? '' : 'none';
    if (countBadge) countBadge.textContent = items.length;

    // Enable start button when there are uploadable items
    if (startBtn) {
        const hasStartable = items.some(i => ['uploaded', 'queued'].includes(i.status));
        startBtn.disabled = !hasStartable;
    }

    // Save scroll positions
    const scrollStates = {};
    const oldLogs = listEl.querySelectorAll('.queue-item');
    oldLogs.forEach(el => {
        const id = el.dataset.id;
        const logBox = el.querySelector('.qi-log');
        if (id && logBox) scrollStates[id] = logBox.scrollTop;
    });

    listEl.innerHTML = items.map(item => renderQueueItem(item)).join('');

    // Restore scroll positions
    const newLogs = listEl.querySelectorAll('.queue-item');
    newLogs.forEach(el => {
        const id = el.dataset.id;
        const logBox = el.querySelector('.qi-log');
        if (id && logBox && scrollStates[id] !== undefined) {
            logBox.scrollTop = scrollStates[id];
        } else if (id && logBox && !scrollStates[id]) {
            // Auto-scroll to bottom for new logs if they weren't scrolled before
            logBox.scrollTop = logBox.scrollHeight;
        }
    });
}

function renderQueueItem(item) {
    const thumbHtml = item.thumbnail
        ? `<img class="qi-thumb-img" src="/api/thumbnail/${item.id}" alt="Thumbnail" loading="lazy" />`
        : `<div class="qi-thumb-placeholder"><span style="font-size:1.5rem;">🎬</span><span>Preview</span></div>`;

    const statusLabel = {
        uploaded: 'Chờ xử lý', queued: 'Đang chờ',
        running: 'Đang xử lý', done: 'Hoàn thành', error: 'Lỗi'
    }[item.status] || item.status;

    const duration = item.duration > 0 ? formatDuration(item.duration) : '--:--';
    const fileSize = formatFileSize(item.file_size);

    // Progress bar (show for running/done)
    const progressHtml = ['running', 'done'].includes(item.status)
        ? `<div class="qi-progress-wrap">
             <div class="qi-progress-bar"><div class="qi-progress-fill" style="width:${item.progress}%"></div></div>
             <span class="qi-pct">${item.progress}%</span>
           </div>`
        : '';

    // Log entries
    const logHtml = item.log && item.log.length > 0
        ? `<div class="qi-log">${item.log.map(l =>
             `<div class="qi-log-entry"><span style="color:var(--text-muted)">${l.time}</span> ${escapeHtml(l.text)}</div>`
           ).join('')}</div>`
        : '';

    // Action buttons based on status
    let actionsHtml = '<div class="qi-actions">';
    if (['uploaded', 'queued'].includes(item.status)) {
        actionsHtml += `<button class="btn-ghost btn-sm" onclick="openConfig('${item.id}')">⚙️ Cấu hình</button>`;
        actionsHtml += `<button class="btn-ghost btn-sm" onclick="startSingle('${item.id}')">▶️ Xử lý</button>`;
    }
    if (item.status === 'error') {
        actionsHtml += `<button class="btn-ghost btn-sm" onclick="retryVideo('${item.id}')">🔄 Thử lại</button>`;
    }
    if (item.status === 'done') {
        actionsHtml += `<button class="btn-ghost btn-sm" onclick="viewResult('${item.id}')">👁 Xem kết quả</button>`;
    }
    if (item.status !== 'running') {
        actionsHtml += `<button class="btn-danger btn-sm" onclick="removeVideo('${item.id}')">🗑️ Xóa</button>`;
    }
    actionsHtml += '</div>';

    // Error message
    const errorHtml = item.error
        ? `<div style="font-size:0.78rem;color:var(--error);margin-top:2px;">❌ ${escapeHtml(item.error)}</div>`
        : '';

    return `
    <div class="queue-item" data-id="${item.id}">
        <div class="qi-info">
            <div class="qi-thumb-wrap">${thumbHtml}</div>
            <div class="qi-details">
                <div class="qi-filename" title="${escapeHtml(item.filename)}">${escapeHtml(item.filename)}</div>
                <div class="qi-meta">
                    <span class="qi-status status-${item.status}">${statusLabel}</span>
                    <span class="qi-meta-item">⏱ ${duration}</span>
                    <span class="qi-meta-item">📦 ${fileSize}</span>
                    <span class="qi-voice">🎤 ${escapeHtml(item.voice || 'Mặc định')}</span>
                </div>
                ${errorHtml}
            </div>
        </div>
        ${progressHtml}
        ${logHtml}
        ${actionsHtml}
    </div>`;
}

// ─── Helpers ───────────────────────────────────────────
function escapeHtml(str) {
    if (!str) return '';
    return String(str)
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;');
}

function formatDuration(seconds) {
    const m = Math.floor(seconds / 60);
    const s = Math.floor(seconds % 60);
    return `${m}:${s.toString().padStart(2, '0')}`;
}

function formatFileSize(bytes) {
    if (!bytes) return '0 B';
    if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB';
    if (bytes < 1024 * 1024 * 1024) return (bytes / (1024 * 1024)).toFixed(1) + ' MB';
    return (bytes / (1024 * 1024 * 1024)).toFixed(2) + ' GB';
}

// ─── Queue Actions ─────────────────────────────────────
async function removeVideo(id) {
    try {
        await fetch(`/api/queue/${id}/remove`, { method: 'POST' });
        refreshQueue();
    } catch (err) { console.error('Remove failed:', err); }
}

async function startSingle(id) {
    try {
        await fetch(`/api/queue/${id}/start`, { method: 'POST' });
        startQueuePolling();
        refreshQueue();
    } catch (err) { console.error('Start failed:', err); }
}

async function retryVideo(id) {
    try {
        await fetch(`/api/queue/${id}/retry`, { method: 'POST' });
        refreshQueue();
    } catch (err) { console.error('Retry failed:', err); }
}

// ─── Config Modal ──────────────────────────────────────
let currentConfigVideoId = null;

const DEFAULT_CONFIG = {
    lang: 'auto', style: 'default', customPrompt: '',
    dubbingEnabled: true, voice: 'vi-VN-HoaiMyNeural',
    smartVoice: true, rate: 100, voiceVol: 120, pitch: 50, origVol: 20,
    ratio: 'original',
    logoFile: null, logoDataUrl: null, logoSize: 18,
    logoText: '', logoTextSize: 40, logoTextColor: '#FFFFFF',
    logoImagePos: { x: 75, y: 5 }, logoTextPos: { x: 75, y: 88 },
    subEnabled: true, subPos: '2', subSize: 50, subColor: '#FFFF00', subOutline: '#000000',
    blurRegions: []
};

function openConfig(videoId) {
    currentConfigVideoId = videoId;
    const overlay = document.getElementById('modal-overlay');
    if (!overlay) return;

    // Find existing config
    const item = queueData.find(i => i.id === videoId);
    const config = (item && item.config && Object.keys(item.config).length > 0)
        ? Object.assign({}, DEFAULT_CONFIG, item.config)
        : Object.assign({}, DEFAULT_CONFIG);

    writeConfigToForm(config);

    // Load video
    const video = document.getElementById('modal-video');
    if (video) {
        video.src = `/api/video/${videoId}`;
        video.load();
    }

    // Restore blur regions on video wrap
    renderBlurRegionsOnVideo(config.blurRegions || []);

    // Load custom prompts from server
    loadCustomPrompts();

    overlay.removeAttribute('hidden');
    document.body.style.overflow = 'hidden';
}

function closeModal() {
    const overlay = document.getElementById('modal-overlay');
    if (overlay) overlay.setAttribute('hidden', '');
    const video = document.getElementById('modal-video');
    if (video) { video.pause(); video.src = ''; }
    document.body.style.overflow = '';
    currentConfigVideoId = null;
    blurRegions = [];
    blurIdCounter = 0;
}

function writeConfigToForm(cfg) {
    setVal('m-lang', cfg.lang);
    setVal('m-style', cfg.style);
    
    // Auto-select exact matching saved prompt if style is custom
    if (cfg.style === 'custom' && cfg.customPrompt && window.savedCustomPrompts) {
        const foundIdx = window.savedCustomPrompts.findIndex(p => p.prompt === cfg.customPrompt);
        if (foundIdx >= 0) {
            setVal('m-style', `custom_${foundIdx}`);
        }
    }
    
    setVal('m-custom-prompt', cfg.customPrompt || '');
    setChk('m-dubbing-enabled', cfg.dubbingEnabled !== false);
    setVal('m-voice', cfg.voice || 'vi-VN-HoaiMyNeural');
    setChk('m-smart-voice', !!cfg.smartVoice);
    setRange('m-rate', cfg.rate || 100, v => `${(v/100).toFixed(2)}x`, 'm-rate-val');
    setRange('m-voice-vol', cfg.voiceVol || 120, v => `${v}%`, 'm-voice-vol-val');
    setRange('m-pitch', cfg.pitch || 50, v => `${(v/100).toFixed(2)}`, 'm-pitch-val');
    setRange('m-orig-vol', cfg.origVol !== undefined ? cfg.origVol : 20, v => `${v}%`, 'm-orig-vol-val');
    setVal('m-ratio', cfg.ratio || 'original');
    setRange('m-logo-size', cfg.logoSize || 18, v => `${v}%`, 'm-logo-size-val');
    setVal('m-logo-text', cfg.logoText || '');
    setRange('m-logo-text-size', cfg.logoTextSize || 40, v => `${v}px`, 'm-logo-text-size-val');
    setVal('m-logo-text-color', cfg.logoTextColor || '#FFFFFF');
    setChk('m-sub-enabled', cfg.subEnabled !== false);
    setVal('m-sub-pos', cfg.subPos || '2');
    setRange('m-sub-size', cfg.subSize || 50, v => `${v}`, 'm-sub-size-val');
    setVal('m-sub-color', cfg.subColor || '#FFFF00');
    setVal('m-sub-outline', cfg.subOutline || '#000000');

    // Logo image restore
    const logoBox = document.getElementById('modal-logo-image-box');
    const logoImg = document.getElementById('modal-logo-image');
    const logoFileName = document.getElementById('m-logo-file-name');
    if (cfg.logoDataUrl && logoImg && logoBox) {
        logoImg.src = cfg.logoDataUrl;
        logoBox.hidden = false;
        const pos = cfg.logoImagePos || { x: 75, y: 5 };
        logoBox.style.left = pos.x + '%'; logoBox.style.top = pos.y + '%';
        const pct = cfg.logoSize || 18;
        logoBox.style.width = pct + '%';
        if (logoFileName) logoFileName.textContent = '(logo ảnh đã lưu)';
    } else {
        if (logoBox) logoBox.hidden = true;
        if (logoFileName) logoFileName.textContent = 'Chưa chọn logo ảnh';
    }

    // Logo text restore
    updateLogoTextPreview();

    // Trigger toggle visibility
    const styleVal = document.getElementById('m-style')?.value || '';
    handleStyleChange(styleVal);
    toggleSection('m-dubbing-controls', document.getElementById('m-dubbing-enabled')?.checked !== false);
    toggleSection('m-sub-options', document.getElementById('m-sub-enabled')?.checked !== false);

    // Subtitle preview
    updateSubtitlePreview();
}

function readConfigFromForm() {
    const cfg = Object.assign({}, DEFAULT_CONFIG);
    cfg.lang = getVal('m-lang');
    cfg.style = getVal('m-style');
    if (cfg.style.startsWith('custom_')) {
        cfg.style = 'custom';
    }
    cfg.customPrompt = getVal('m-custom-prompt');
    cfg.dubbingEnabled = getChk('m-dubbing-enabled');
    cfg.voice = getVal('m-voice');
    cfg.smartVoice = getChk('m-smart-voice');
    cfg.rate = parseInt(getVal('m-rate'));
    cfg.voiceVol = parseInt(getVal('m-voice-vol'));
    cfg.pitch = parseInt(getVal('m-pitch'));
    cfg.origVol = parseInt(getVal('m-orig-vol'));
    cfg.ratio = getVal('m-ratio');
    cfg.logoSize = parseInt(getVal('m-logo-size'));
    cfg.logoText = getVal('m-logo-text');
    cfg.logoTextSize = parseInt(getVal('m-logo-text-size'));
    cfg.logoTextColor = getVal('m-logo-text-color');
    cfg.subEnabled = getChk('m-sub-enabled');
    cfg.subPos = getVal('m-sub-pos');
    cfg.subSize = parseInt(getVal('m-sub-size'));
    cfg.subColor = getVal('m-sub-color');
    cfg.subOutline = getVal('m-sub-outline');
    cfg.blurRegions = blurRegions.map(r => ({...r}));
    // Save logo data URL if available
    const logoImg = document.getElementById('modal-logo-image');
    cfg.logoDataUrl = (logoImg && logoImg.src && !logoImg.src.endsWith('/')) ? logoImg.src : null;
    // Save logo positions
    const logoBox = document.getElementById('modal-logo-image-box');
    if (logoBox) cfg.logoImagePos = { x: parseFloat(logoBox.style.left) || 75, y: parseFloat(logoBox.style.top) || 5 };
    const textBox = document.getElementById('modal-logo-text-box');
    if (textBox) cfg.logoTextPos = { x: parseFloat(textBox.style.left) || 75, y: parseFloat(textBox.style.top) || 88 };
    return cfg;
}

// Form helpers
function setVal(id, val) { const el = document.getElementById(id); if (el) el.value = val; }
function getVal(id) { const el = document.getElementById(id); return el ? el.value : ''; }
function setChk(id, val) { const el = document.getElementById(id); if (el) el.checked = !!val; }
function getChk(id) { const el = document.getElementById(id); return el ? el.checked : false; }
function setRange(id, val, fmt, dispId) {
    const el = document.getElementById(id); if (el) el.value = val;
    const disp = document.getElementById(dispId); if (disp) disp.textContent = fmt(val);
}
function toggleSection(id, show) {
    const el = document.getElementById(id);
    if (el) el.style.display = show ? '' : 'none';
}

// Slider realtime updates
function initSliderListeners() {
    const sliders = [
        { id: 'm-rate', dispId: 'm-rate-val', fmt: v => `${(v/100).toFixed(2)}x` },
        { id: 'm-voice-vol', dispId: 'm-voice-vol-val', fmt: v => `${v}%` },
        { id: 'm-pitch', dispId: 'm-pitch-val', fmt: v => `${(v/100).toFixed(2)}` },
        { id: 'm-orig-vol', dispId: 'm-orig-vol-val', fmt: v => `${v}%` },
        { id: 'm-logo-size', dispId: 'm-logo-size-val', fmt: v => `${v}%` },
        { id: 'm-logo-text-size', dispId: 'm-logo-text-size-val', fmt: v => `${v}px` },
        { id: 'm-sub-size', dispId: 'm-sub-size-val', fmt: v => `${v}` },
    ];
    sliders.forEach(({ id, dispId, fmt }) => {
        const el = document.getElementById(id);
        const disp = document.getElementById(dispId);
        if (el && disp) el.addEventListener('input', () => { disp.textContent = fmt(el.value); });
    });
    // Logo text size also updates preview
    const logoSizeEl = document.getElementById('m-logo-text-size');
    if (logoSizeEl) logoSizeEl.addEventListener('input', updateLogoTextPreview);
    // Logo text color updates preview
    const logoColorEl = document.getElementById('m-logo-text-color');
    if (logoColorEl) logoColorEl.addEventListener('input', updateLogoTextPreview);
    // Logo text input updates preview
    const logoTextEl = document.getElementById('m-logo-text');
    if (logoTextEl) logoTextEl.addEventListener('input', updateLogoTextPreview);
}

function handleStyleChange(styleVal) {
    const isCustomBase = styleVal === 'custom';
    const isCustomSaved = styleVal.startsWith('custom_');
    const isCustomAny = isCustomBase || isCustomSaved;

    toggleSection('m-custom-prompt-wrap', isCustomAny);
    toggleSection('btn-save-custom-prompt', isCustomBase);
    toggleSection('btn-update-custom-prompt', isCustomSaved);
    toggleSection('btn-delete-custom-prompt', isCustomSaved);

    if (isCustomSaved && window.savedCustomPrompts) {
        const idx = parseInt(styleVal.replace('custom_', ''));
        if (!isNaN(idx) && window.savedCustomPrompts[idx]) {
            setVal('m-custom-prompt', window.savedCustomPrompts[idx].prompt);
            setVal('m-custom-prompt-name', window.savedCustomPrompts[idx].name || '');
        }
    } else if (isCustomBase) {
        setVal('m-custom-prompt-name', '');
    }
}

function initToggleListeners() {
    const styleSelect = document.getElementById('m-style');
    if (styleSelect) styleSelect.addEventListener('change', () => {
        handleStyleChange(styleSelect.value);
    });
    const dubbingChk = document.getElementById('m-dubbing-enabled');
    if (dubbingChk) dubbingChk.addEventListener('change', () => {
        toggleSection('m-dubbing-controls', dubbingChk.checked);
    });
    const subChk = document.getElementById('m-sub-enabled');
    if (subChk) subChk.addEventListener('change', () => {
        toggleSection('m-sub-options', subChk.checked);
        updateSubtitlePreview();
    });
    const subPos = document.getElementById('m-sub-pos');
    if (subPos) subPos.addEventListener('change', updateSubtitlePreview);
    const subSize = document.getElementById('m-sub-size');
    if (subSize) subSize.addEventListener('input', updateSubtitlePreview);
    const subColor = document.getElementById('m-sub-color');
    if (subColor) subColor.addEventListener('input', updateSubtitlePreview);
    const subOutline = document.getElementById('m-sub-outline');
    if (subOutline) subOutline.addEventListener('input', updateSubtitlePreview);
}

// ─── Video Player Controls ─────────────────────────────
function initVideoPlayer() {
    const video = document.getElementById('modal-video');
    const playBtn = document.getElementById('modal-play-btn');
    const progress = document.getElementById('modal-progress');
    const currentSpan = document.getElementById('modal-current');
    const durationSpan = document.getElementById('modal-duration');
    if (!video) return;

    playBtn && playBtn.addEventListener('click', () => {
        if (video.paused) { video.play(); playBtn.textContent = '⏸'; }
        else { video.pause(); playBtn.textContent = '▶'; }
    });
    video.addEventListener('timeupdate', () => {
        if (video.duration) {
            if (progress) progress.value = (video.currentTime / video.duration) * 100;
            if (currentSpan) currentSpan.textContent = formatDuration(video.currentTime);
        }
    });
    video.addEventListener('loadedmetadata', () => {
        if (durationSpan) durationSpan.textContent = formatDuration(video.duration);
        if (progress) { progress.value = 0; progress.max = 100; }
    });
    video.addEventListener('ended', () => { if (playBtn) playBtn.textContent = '▶'; });
    progress && progress.addEventListener('input', () => {
        if (video.duration) video.currentTime = (progress.value / 100) * video.duration;
    });
}

// ─── Blur Regions ─────────────────────────────────────
let blurRegions = [];
let blurIdCounter = 0;

function renderBlurRegionsOnVideo(regions) {
    blurRegions = regions.map(r => ({...r}));
    const layer = document.getElementById('modal-blur-layer');
    if (!layer) return;
    layer.innerHTML = '';
    layer.style.pointerEvents = 'all';
    blurRegions.forEach(r => addBlurRectToDOM(r));
    updateBlurCount();
    initDrawBlur(layer);
}

function initDrawBlur(layer) {
    if (layer.dataset.drawInitialized) return;
    layer.dataset.drawInitialized = 'true';

    layer.addEventListener('mousedown', (e) => {
        if (e.target !== layer) return;
        e.preventDefault();
        
        const rect = layer.getBoundingClientRect();
        const startX = ((e.clientX - rect.left) / rect.width) * 100;
        const startY = ((e.clientY - rect.top) / rect.height) * 100;

        const region = { id: ++blurIdCounter, x: startX, y: startY, w: 0, h: 0 };
        blurRegions.push(region);
        const domRect = createBlurRectDOM(region, layer);

        function onMove(ev) {
            const currentX = ((ev.clientX - rect.left) / rect.width) * 100;
            const currentY = ((ev.clientY - rect.top) / rect.height) * 100;
            
            region.x = Math.min(startX, currentX);
            region.y = Math.min(startY, currentY);
            region.w = Math.abs(currentX - startX);
            region.h = Math.abs(currentY - startY);
            
            domRect.style.left = region.x + '%';
            domRect.style.top = region.y + '%';
            domRect.style.width = region.w + '%';
            domRect.style.height = region.h + '%';
        }

        function onUp() {
            document.removeEventListener('mousemove', onMove);
            document.removeEventListener('mouseup', onUp);
            if (region.w < 2 || region.h < 2) {
                blurRegions = blurRegions.filter(r => r.id !== region.id);
                if (domRect.parentNode) domRect.parentNode.removeChild(domRect);
            }
            updateBlurCount();
        }

        document.addEventListener('mousemove', onMove);
        document.addEventListener('mouseup', onUp);
    });
}

function addBlurRegion() {
    const region = { id: ++blurIdCounter, x: 30, y: 30, w: 20, h: 15 };
    blurRegions.push(region);
    addBlurRectToDOM(region);
    updateBlurCount();
}

function addBlurRectToDOM(region) {
    const layer = document.getElementById('modal-blur-layer');
    if (!layer) return;
    createBlurRectDOM(region, layer);
}

function createBlurRectDOM(region, layer) {
    const rect = document.createElement('div');
    rect.className = 'blur-rect';
    rect.dataset.id = region.id;
    rect.style.left = region.x + '%'; rect.style.top = region.y + '%';
    rect.style.width = region.w + '%'; rect.style.height = region.h + '%';

    const handles = ['nw', 'n', 'ne', 'w', 'e', 'sw', 's', 'se'];
    handles.forEach(pos => {
        const handle = document.createElement('div');
        handle.className = `blur-handle handle-${pos}`;
        handle.dataset.pos = pos;
        rect.appendChild(handle);
    });

    const delBtn = document.createElement('button');
    delBtn.className = 'blur-delete-btn'; delBtn.textContent = '✕';
    rect.appendChild(delBtn);
    layer.appendChild(rect);

    // Drag to move
    makeDraggable(rect, layer, region, (r) => { r.x = parseFloat(rect.style.left); r.y = parseFloat(rect.style.top); });
    
    // Drag to resize 8-points
    rect.querySelectorAll('.blur-handle').forEach(handle => {
        handle.addEventListener('mousedown', (e) => {
            e.stopPropagation();
            const pos = handle.dataset.pos;
            const startX = e.clientX, startY = e.clientY;
            const startW = region.w, startH = region.h;
            const startLeft = region.x, startTop = region.y;
            const parentW = layer.offsetWidth, parentH = layer.offsetHeight;

            function onMove(ev) {
                const dx = ((ev.clientX - startX) / parentW) * 100;
                const dy = ((ev.clientY - startY) / parentH) * 100;

                if (pos.includes('e')) {
                    region.w = Math.max(1, startW + dx);
                }
                if (pos.includes('s')) {
                    region.h = Math.max(1, startH + dy);
                }
                if (pos.includes('w')) {
                    const newW = startW - dx;
                    if (newW > 1) { region.w = newW; region.x = startLeft + dx; }
                }
                if (pos.includes('n')) {
                    const newH = startH - dy;
                    if (newH > 1) { region.h = newH; region.y = startTop + dy; }
                }

                rect.style.width = region.w + '%'; rect.style.height = region.h + '%';
                rect.style.left = region.x + '%'; rect.style.top = region.y + '%';
            }
            function onUp() { document.removeEventListener('mousemove', onMove); document.removeEventListener('mouseup', onUp); }
            document.addEventListener('mousemove', onMove); document.addEventListener('mouseup', onUp);
        });
    });

    // Delete
    delBtn.addEventListener('click', (e) => {
        e.stopPropagation();
        blurRegions = blurRegions.filter(r => r.id !== region.id);
        layer.removeChild(rect); updateBlurCount();
    });

    return rect;
}

function makeDraggable(el, parent, region, onUpdate) {
    el.addEventListener('mousedown', (e) => {
        if (e.target.classList.contains('blur-handle') || e.target.classList.contains('blur-delete-btn')) return;
        e.preventDefault();
        const startX = e.clientX, startY = e.clientY;
        const startL = parseFloat(el.style.left), startT = parseFloat(el.style.top);
        const parentW = parent.offsetWidth, parentH = parent.offsetHeight;
        function onMove(ev) {
            const dx = ((ev.clientX - startX) / parentW) * 100;
            const dy = ((ev.clientY - startY) / parentH) * 100;
            el.style.left = Math.max(0, Math.min(80, startL + dx)) + '%';
            el.style.top = Math.max(0, Math.min(80, startT + dy)) + '%';
            onUpdate(region);
        }
        function onUp() { document.removeEventListener('mousemove', onMove); document.removeEventListener('mouseup', onUp); }
        document.addEventListener('mousemove', onMove);
        document.addEventListener('mouseup', onUp);
    });
}

function updateBlurCount() {
    const el = document.getElementById('modal-blur-count');
    if (el) el.textContent = blurRegions.length;
}

// ─── Logo Drag ─────────────────────────────────────────
function initLogoHandlers() {
    // Logo image file upload
    const logoFile = document.getElementById('m-logo-file');
    if (logoFile) logoFile.addEventListener('change', (e) => {
        const file = e.target.files[0];
        if (!file) return;
        const reader = new FileReader();
        reader.onload = (ev) => {
            const logoImg = document.getElementById('modal-logo-image');
            const logoBox = document.getElementById('modal-logo-image-box');
            const layer = document.getElementById('modal-logo-stage');
            if (logoImg) logoImg.src = ev.target.result;
            if (logoBox) {
                logoBox.hidden = false;
                logoBox.style.left = '75%'; logoBox.style.top = '5%';
                const pct = parseInt(document.getElementById('m-logo-size')?.value || 18);
                if (logoBox) logoBox.style.width = pct + '%';
                if (layer) makeDraggable(logoBox, layer, {}, () => {});
            }
            const fn = document.getElementById('m-logo-file-name');
            if (fn) fn.textContent = file.name;
        };
        reader.readAsDataURL(file);
    });
    // Logo image size slider
    const logoSize = document.getElementById('m-logo-size');
    if (logoSize) logoSize.addEventListener('input', () => {
        const box = document.getElementById('modal-logo-image-box');
        if (box) box.style.width = logoSize.value + '%';
    });
    // Logo clear
    const logoClear = document.getElementById('m-logo-clear');
    if (logoClear) logoClear.addEventListener('click', () => {
        const logoBox = document.getElementById('modal-logo-image-box');
        const logoImg = document.getElementById('modal-logo-image');
        const fn = document.getElementById('m-logo-file-name');
        const fileInp = document.getElementById('m-logo-file');
        if (logoBox) logoBox.hidden = true;
        if (logoImg) logoImg.src = '';
        if (fn) fn.textContent = 'Chưa chọn logo ảnh';
        if (fileInp) fileInp.value = '';
    });
    // Init logo text drag on load
    const textBox = document.getElementById('modal-logo-text-box');
    const stage = document.getElementById('modal-logo-stage');
    if (textBox && stage) {
        textBox.style.left = '75%'; textBox.style.top = '88%';
        makeDraggable(textBox, stage, {}, () => {});
    }
}

function updateLogoTextPreview() {
    const textBox = document.getElementById('modal-logo-text-box');
    const stage = document.getElementById('modal-logo-stage');
    if (!textBox) return;
    const text = document.getElementById('m-logo-text')?.value || '';
    const size = document.getElementById('m-logo-text-size')?.value || 40;
    const color = document.getElementById('m-logo-text-color')?.value || '#FFFFFF';
    textBox.textContent = text || '';
    textBox.style.fontSize = size + 'px';
    textBox.style.color = color;
    textBox.hidden = !text;
    if (text && stage) makeDraggable(textBox, stage, {}, () => {});
}

// ─── Subtitle Preview ─────────────────────────────────
function updateSubtitlePreview() {
    const el = document.getElementById('modal-subtitle-preview');
    if (!el) return;
    const enabled = getChk('m-sub-enabled');
    if (!enabled) { el.style.display = 'none'; return; }
    el.style.display = 'block';
    const pos = getVal('m-sub-pos');
    const size = getVal('m-sub-size') || 50;
    const color = getVal('m-sub-color') || '#FFFF00';
    const outline = getVal('m-sub-outline') || '#000000';
    // Position
    el.style.bottom = ''; el.style.top = ''; el.style.textAlign = 'center';
    const posMap = { '2': {bottom:'8%'}, '1': {bottom:'8%', textAlign:'left'}, '3': {bottom:'8%', textAlign:'right'},
                    '8': {top:'8%'}, '5': {top:'50%'} };
    const posStyle = posMap[pos] || {bottom:'8%'};
    Object.assign(el.style, posStyle);
    el.style.fontSize = Math.round(size * 0.3) + 'px';
    el.style.color = color;
    el.style.textShadow = `1px 1px 0 ${outline}, -1px -1px 0 ${outline}, 1px -1px 0 ${outline}, -1px 1px 0 ${outline}`;
}

// ─── Save Config ───────────────────────────────────────
async function saveConfig() {
    if (!currentConfigVideoId) return;
    const config = readConfigFromForm();
    try {
        const res = await fetch('/api/save_config', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({video_id: currentConfigVideoId, config})
        });
        const data = await res.json();
        if (data.success) {
            showStatus('✅ Đã lưu cấu hình', 'success');
            closeModal();
            refreshQueue();
        } else {
            showStatus('❌ Lưu thất bại: ' + (data.error || 'Unknown'), 'error');
        }
    } catch (err) {
        showStatus('❌ Lỗi kết nối: ' + err.message, 'error');
    }
}

async function applyConfigAll() {
    const config = readConfigFromForm();
    try {
        const res = await fetch('/api/apply_config_all', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({config})
        });
        const data = await res.json();
        if (data.success) {
            showStatus(`✅ Đã áp dụng cho ${data.applied_count} video chưa xử lý`, 'success');
            closeModal();
            refreshQueue();
        }
    } catch (err) {
        showStatus('❌ Lỗi: ' + err.message, 'error');
    }
}

// ─── Modal Init ────────────────────────────────────────
function initModal() {
    // Close buttons
    document.getElementById('modal-close')?.addEventListener('click', closeModal);
    document.getElementById('modal-cancel')?.addEventListener('click', closeModal);
    document.getElementById('modal-save')?.addEventListener('click', saveConfig);
    document.getElementById('modal-apply-all')?.addEventListener('click', applyConfigAll);

    // Overlay click to close
    document.getElementById('modal-overlay')?.addEventListener('click', (e) => {
        if (e.target.id === 'modal-overlay') closeModal();
    });

    // Escape key
    document.addEventListener('keydown', (e) => {
        if (e.key === 'Escape') {
            // Prevent if interacting with inputs
            if (['INPUT', 'TEXTAREA'].includes(document.activeElement?.tagName)) return;
            const overlay = document.getElementById('modal-overlay');
            if (overlay && !overlay.hasAttribute('hidden')) closeModal();
        }
    });

    // Save custom prompt button
    document.getElementById('btn-save-custom-prompt')?.addEventListener('click', saveCustomPrompt);
    
    // Update custom prompt button
    document.getElementById('btn-update-custom-prompt')?.addEventListener('click', async () => {
        const styleVal = getVal('m-style');
        if (!styleVal.startsWith('custom_')) return;
        const idx = parseInt(styleVal.replace('custom_', ''));
        
        const ta = document.getElementById('m-custom-prompt');
        const nameInp = document.getElementById('m-custom-prompt-name');
        const prompt = ta ? ta.value.trim() : '';
        const name = nameInp ? nameInp.value.trim() : '';
        
        if (!prompt) {
            showStatus('⚠️ Vui lòng nhập nội dung prompt', 'warning');
            return;
        }
        
        try {
            const res = await fetch(`/api/custom_prompts/${idx}`, {
                method: 'PUT',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({prompt, name: name || 'Bản lưu nháp'})
            });
            const prompts = await res.json();
            if (res.ok) {
                showStatus('✅ Đã cập nhật nhãn', 'success');
                renderCustomPrompts(prompts);
                setVal('m-style', `custom_${idx}`);
                handleStyleChange(`custom_${idx}`);
            } else {
                showStatus('❌ Lỗi: ' + (prompts.error || 'Unknown'), 'error');
            }
        } catch (err) {
            showStatus('❌ Lỗi kết nối: ' + err.message, 'error');
        }
    });

    // Delete custom prompt button
    document.getElementById('btn-delete-custom-prompt')?.addEventListener('click', () => {
        const styleVal = getVal('m-style');
        if (styleVal.startsWith('custom_')) {
            const idx = parseInt(styleVal.replace('custom_', ''));
            window.deleteCustomPrompt(idx);
        }
    });

    // Blur region buttons
    document.getElementById('modal-btn-add-blur')?.addEventListener('click', addBlurRegion);
    document.getElementById('modal-btn-clear-blur')?.addEventListener('click', () => {
        blurRegions = [];
        const layer = document.getElementById('modal-blur-layer');
        if (layer) layer.innerHTML = '';
        updateBlurCount();
    });

    // Voice preview — call real API
    document.getElementById('m-btn-preview')?.addEventListener('click', async () => {
        const voiceId = getVal('m-voice');
        if (!voiceId) { showStatus('⚠️ Chưa chọn giọng đọc', 'error'); return; }
        const btn = document.getElementById('m-btn-preview');
        const origText = btn.textContent;
        btn.disabled = true;
        btn.textContent = '⏳ Đang tạo...';
        try {
            // Stop any currently playing preview
            if (window._previewAudio) { window._previewAudio.pause(); window._previewAudio = null; }
            const rate = getVal('m-rate') || 100;
            const voiceVol = getVal('m-voice-vol') || 100;
            const pitch = getVal('m-pitch') || 50;
            const previewUrl = `/api/preview_voice?voice_id=${encodeURIComponent(voiceId)}&rate=${rate}&voiceVol=${voiceVol}&pitch=${pitch}`;
            const audio = new Audio(previewUrl);
            window._previewAudio = audio;
            audio.addEventListener('canplaythrough', () => { audio.play(); btn.textContent = '🔊 Đang phát...'; });
            audio.addEventListener('ended', () => { btn.textContent = origText; btn.disabled = false; });
            audio.addEventListener('error', () => { showStatus('❌ Không thể phát giọng thử', 'error'); btn.textContent = origText; btn.disabled = false; });
            // Timeout fallback
            setTimeout(() => { if (btn.disabled) { btn.textContent = origText; btn.disabled = false; } }, 15000);
        } catch (err) {
            showStatus('❌ Lỗi nghe thử: ' + err.message, 'error');
            btn.textContent = origText;
            btn.disabled = false;
        }
    });

    initSliderListeners();
    initToggleListeners();
    initVideoPlayer();
    initLogoHandlers();
}

function viewResult(id) {
    // Stub — Phase 7 will implement the result viewer
    alert(`Xem kết quả video ${id} — sẽ được triển khai ở Phase 7`);
}

async function startQueueAll() {
    try {
        await fetch('/api/queue/start-all', { method: 'POST' });
        startQueuePolling();
        refreshQueue();
    } catch (err) { console.error('Start all failed:', err); }
}

// ─── Queue Polling ─────────────────────────────────────
function startQueuePolling() {
    if (queuePollInterval) return;
    queuePollInterval = setInterval(() => {
        refreshQueue();
        // Stop polling when no items are active
        const hasActive = queueData.some(i => ['running', 'queued'].includes(i.status));
        if (!hasActive && queueData.length > 0) {
            stopQueuePolling();
        }
    }, 1000);
}

function stopQueuePolling() {
    if (queuePollInterval) {
        clearInterval(queuePollInterval);
        queuePollInterval = null;
    }
}

// ─── DeepL API Keys Modal ─────────────────────────────
function initDeeplModal() {
    const btnOpen = document.getElementById('btn-open-deepl');
    const overlay = document.getElementById('deepl-modal-overlay');
    const btnClose = document.getElementById('deepl-modal-close');
    const btnAdd = document.getElementById('btn-add-deepl-key');

    if (btnOpen) btnOpen.addEventListener('click', () => {
        if (overlay) overlay.removeAttribute('hidden');
        loadDeeplKeys();
    });

    if (btnClose) btnClose.addEventListener('click', () => {
        if (overlay) overlay.setAttribute('hidden', '');
    });

    if (overlay) overlay.addEventListener('click', (e) => {
        if (e.target.id === 'deepl-modal-overlay') overlay.setAttribute('hidden', '');
    });

    if (btnAdd) btnAdd.addEventListener('click', async () => {
        const nameInput = document.getElementById('deepl-key-name');
        const keyInput = document.getElementById('deepl-key-value');
        const msgBox = document.getElementById('deepl-status-msg');
        if (!nameInput || !keyInput || !msgBox) return;

        const name = nameInput.value.trim();
        const key = keyInput.value.trim();
        if (!name || !key) {
            msgBox.textContent = '❌ Vui lòng nhập đủ Tên và API Key';
            msgBox.style.color = 'var(--error)';
            return;
        }

        btnAdd.disabled = true;
        btnAdd.textContent = 'Đang kiểm tra...';
        msgBox.textContent = '';

        try {
            const res = await fetch('/api/deepl_keys', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ name, key })
            });
            const data = await res.json();

            if (!res.ok) {
                msgBox.textContent = '❌ Lỗi: ' + (data.error || 'Server error');
                msgBox.style.color = 'var(--error)';
            } else {
                msgBox.textContent = '✅ Đã thêm API Key thành công!';
                msgBox.style.color = 'var(--success)';
                nameInput.value = '';
                keyInput.value = '';
                renderDeeplKeys(data);
            }
        } catch (err) {
            msgBox.textContent = '❌ Lỗi kết nối: ' + err.message;
            msgBox.style.color = 'var(--error)';
        } finally {
            btnAdd.disabled = false;
            btnAdd.textContent = 'Thêm key';
        }
    });
}

function renderDeeplKeys(keys) {
    const listEl = document.getElementById('deepl-keys-list');
    if (!listEl) return;
    if (!keys || keys.length === 0) {
        listEl.innerHTML = '<div style="color:var(--text-dim);font-style:italic;padding:8px;">Chưa có API Key nào được thêm. Hệ thống sẽ tự động sử dụng Google Translate.</div>';
        return;
    }

    listEl.innerHTML = keys.map((item, index) => {
        const remainingStr = item.remaining !== undefined ? item.remaining.toLocaleString() : '???';
        const pct = item.limit ? Math.max(0, Math.min(100, (item.remaining / item.limit) * 100)) : 0;
        const color = pct > 20 ? 'var(--success)' : (pct > 0 ? 'var(--warning)' : 'var(--error)');
        const maskKey = item.key.length > 10 ? item.key.substring(0, 5) + '...' + item.key.substring(item.key.length - 4) : '***';

        return `
        <div style="background:var(--bg-lighter); padding:10px; border-radius:6px; display:flex; justify-content:space-between; align-items:center;">
            <div style="display:flex; flex-direction:column; gap:4px;">
                <div style="font-weight:600; color:var(--text-bright);">${escapeHtml(item.name)} <span style="font-size:0.85em; color:var(--text-dim); font-weight:normal; margin-left:6px;">${escapeHtml(maskKey)}</span></div>
                <div style="font-size:0.85rem; color:${color};">Còn lại: ${remainingStr} ký tự</div>
            </div>
            <button class="btn-danger btn-sm" onclick="deleteDeeplKey(${index})" style="padding:4px 8px;">✕</button>
        </div>`;
    }).join('');
}

async function loadDeeplKeys() {
    try {
        const res = await fetch('/api/deepl_keys');
        const data = await res.json();
        renderDeeplKeys(data);
    } catch (err) {
        console.error('Failed to load DeepL keys:', err);
    }
}

async function deleteDeeplKey(index) {
    if (!confirm('Bạn có chắc muốn xoá API Key này không?')) return;
    try {
        const res = await fetch(`/api/deepl_keys/${index}`, { method: 'DELETE' });
        const data = await res.json();
        if (res.ok) {
            renderDeeplKeys(data);
        } else {
            alert('Lỗi khi xoá: ' + (data.error || 'Unknown'));
        }
    } catch (err) {
        console.error('Delete failed:', err);
    }
}

// ─── Custom Prompts ────────────────────────────────────
async function loadCustomPrompts() {
    try {
        const res = await fetch('/api/custom_prompts');
        const prompts = await res.json();
        renderCustomPrompts(prompts);
    } catch (err) { console.error('Failed to load prompts', err); }
}

function renderCustomPrompts(prompts) {
    window.savedCustomPrompts = prompts || [];
    const optgroup = document.getElementById('saved-prompts-optgroup');
    if (!optgroup) return;

    if (!prompts || prompts.length === 0) {
        optgroup.label = 'Prompt đã lưu (trống)';
        optgroup.innerHTML = '';
        return;
    }
    
    optgroup.label = `Prompt đã lưu (${prompts.length})`;
    optgroup.innerHTML = prompts.map((p, index) => {
        const displayName = p.name || `Prompt ${index+1}`;
        return `<option value="custom_${index}">🏷️ ${escapeHtml(displayName)}</option>`;
    }).join('');

    // If modal is open, re-apply the currently selected if needed
    const currentStyle = getVal('m-style');
    if (currentStyle === 'custom') {
        const customPrompt = getVal('m-custom-prompt');
        const foundIdx = prompts.findIndex(p => p.prompt === customPrompt);
        if (foundIdx >= 0) {
            setVal('m-style', `custom_${foundIdx}`);
            handleStyleChange(`custom_${foundIdx}`);
        }
    }
}

async function saveCustomPrompt() {
    const ta = document.getElementById('m-custom-prompt');
    const nameInp = document.getElementById('m-custom-prompt-name');
    const prompt = ta ? ta.value.trim() : '';
    const name = nameInp ? nameInp.value.trim() : '';
    
    if (!prompt) {
        showStatus('⚠️ Vui lòng nhập nội dung prompt trước khi lưu', 'warning');
        return;
    }
    try {
        const res = await fetch('/api/custom_prompts', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({prompt, name: name || 'Bản lưu nháp'})
        });
        const prompts = await res.json();
        if (res.ok) {
            showStatus('✅ Đã lưu prompt làm nhãn', 'success');
            if (nameInp) nameInp.value = ''; // clear name hint
            renderCustomPrompts(prompts);
            
            // Auto-select the newly saved prompt (which is always at index 0)
            setVal('m-style', 'custom_0');
            handleStyleChange('custom_0');
        } else {
            showStatus('❌ Lỗi: ' + (prompts.error || 'Unknown'), 'error');
        }
    } catch (err) {
        showStatus('❌ Lỗi kết nối: ' + err.message, 'error');
    }
}

window.deleteCustomPrompt = async function(index) {
    if (!confirm('Bạn có chắc muốn xóa prompt này?')) return;
    try {
        const res = await fetch(`/api/custom_prompts/${index}`, { method: 'DELETE' });
        const prompts = await res.json();
        if (res.ok) {
            renderCustomPrompts(prompts);
            setVal('m-style', 'custom');
            handleStyleChange('custom');
            showStatus('✅ Đã xóa prompt lưu trữ', 'success');
        } else {
            alert('Lỗi khi xoá: ' + (prompts.error || 'Unknown'));
        }
    } catch (err) {
        console.error('Delete prompt failed:', err);
    }
};

// ─── Init ──────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
    initDropZone();
    initModal();
    initDeeplModal();
    updateStatus();
    setInterval(updateStatus, 5000);

    // Wire up start queue button
    const startBtn = document.getElementById('btn-start-queue');
    if (startBtn) {
        startBtn.addEventListener('click', startQueueAll);
    }

    // Initial queue load
    refreshQueue();
});
