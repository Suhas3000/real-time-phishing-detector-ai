// popup.js - FIXED VERSION (updates percentage pill next to PHISHING/SAFE)
console.log("🚀 Real-Time Phish AI - Extension Loaded");

const urlText = document.getElementById('url-text');
const siteDomain = document.getElementById('site-domain');
const siteFavicon = document.getElementById('site-favicon');
const confText = document.getElementById('conf-text');
const confSvgCircle = document.querySelector('.circle');
const confBar = document.getElementById('confidence-bar');
const labelPill = document.getElementById('label-pill');
const confidencePill = document.getElementById('confidence-pill'); // 👈 NEW
const themeToggle = document.getElementById('theme-toggle');

const API_URL = 'http://127.0.0.1:8000/predict';

// Set circle percentage
function setCirclePercent(percent, type) {
    const p = Math.max(0, Math.min(100, Math.round(percent)));

    confSvgCircle.setAttribute('stroke-dasharray', `${p},100`);
    confSvgCircle.className = `circle ${type}`;
    confText.textContent = `${p}%`;
}

// Update the small percentage pill next to PHISHING/SAFE
function setConfidencePillValue(percent, type) {
    if (!confidencePill) return;

    const p = Math.max(0, Math.min(100, Math.round(percent)));
    confidencePill.textContent = `${p}%`;
    confidencePill.className = `pill confidence ${type === 'phishing' ? 'phish' : 'safe'}`;
}

// Reset/placeholder states for the percentage pill
function setConfidencePillLoading() {
    if (!confidencePill) return;
    confidencePill.textContent = '...';
    confidencePill.className = 'pill confidence safe';
}

function setConfidencePillEmpty() {
    if (!confidencePill) return;
    confidencePill.textContent = '--%';
    confidencePill.className = 'pill confidence safe';
}

// Update progress bar
function updateProgressBar(percent, type) {
    const p = Math.max(0, Math.min(100, Math.round(percent)));
    confBar.style.width = `${p}%`;

    if (type === 'safe') {
        confBar.style.background = 'var(--success)';
    } else if (type === 'phishing') {
        confBar.style.background = 'var(--danger)';
    } else {
        confBar.style.background = 'var(--accent)';
    }
}

// Main function to check current tab
async function checkCurrentTab() {
    console.log("🔍 Checking current tab...");

    try {
        const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
        const url = tab.url;

        console.log("🌐 Current URL:", url);

        if (!url || !url.startsWith('http')) {
            showNoData();
            return;
        }

        // Update URL display
        urlText.textContent = url.length > 50 ? url.substring(0, 50) + '...' : url;

        // Update domain and favicon
        try {
            const domain = new URL(url).hostname;
            const cleanDomain = domain.replace(/^www\./, '');
            siteDomain.textContent = cleanDomain;

            siteFavicon.src = `https://www.google.com/s2/favicons?domain=${cleanDomain}&sz=64`;
            siteFavicon.style.display = 'block';
            siteFavicon.onerror = function () {
                siteFavicon.src =
                    'data:image/svg+xml,<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"><rect width="100" height="100" fill="%230b78e3"/><text x="50" y="60" font-family="Arial" font-size="40" fill="white" text-anchor="middle">🌐</text></svg>';
            };
        } catch (e) {
            siteDomain.textContent = 'Invalid URL';
            siteFavicon.style.display = 'none';
        }

        // Show loading state
        showLoading();

        // Call API for prediction
        console.log("📡 Calling prediction API...");
        const response = await fetch(API_URL, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ url: url })
        });

        if (!response.ok) {
            throw new Error(`API error: ${response.status}`);
        }

        const data = await response.json();
        console.log('📊 API Response:', data);

        // Process prediction
        const isPhishing = data.label === '1';
        const confidence = (data.confidence || 0) * 100;

        console.log('🎯 Prediction:', {
            isPhishing: isPhishing,
            confidence: confidence,
            display: isPhishing ? 'PHISHING' : 'SAFE'
        });

        // Display result
        if (isPhishing) {
            showResult('PHISHING', 'phishing', confidence);
        } else {
            showResult('SAFE', 'safe', confidence);
        }

    } catch (error) {
        console.error('❌ Error:', error);
        showError();
    }
}

function showLoading() {
    labelPill.className = 'pill safe';
    labelPill.textContent = 'ANALYZING...';

    setCirclePercent(0, 'safe');
    updateProgressBar(0, 'safe');
    setConfidencePillLoading(); // 👈 show "..."
}

function showResult(text, type, confidence) {
    console.log("🔄 Showing result:", { text, type, confidence });

    labelPill.className = `pill ${type === 'safe' ? 'safe' : 'phish'}`;
    labelPill.textContent = text;

    const circleType = type === 'safe' ? 'safe' : 'phishing';
    setCirclePercent(confidence, circleType);
    updateProgressBar(confidence, circleType);
    setConfidencePillValue(confidence, type); // 👈 update green/red % pill
}

function showNoData() {
    labelPill.className = 'pill safe';
    labelPill.textContent = 'NO DATA';

    setCirclePercent(0, 'safe');
    updateProgressBar(0, 'safe');
    setConfidencePillEmpty(); // 👈 "--%"
    siteFavicon.style.display = 'none';
    siteDomain.textContent = '—';
    urlText.textContent = 'No active website';
}

function showError() {
    labelPill.className = 'pill safe';
    labelPill.textContent = 'ERROR';

    setCirclePercent(0, 'safe');
    updateProgressBar(0, 'safe');
    setConfidencePillEmpty(); // 👈 "--%"
}

// Theme Toggle Handler
themeToggle.addEventListener('change', function () {
    const isDark = themeToggle.checked;
    console.log("🎨 Toggling theme:", isDark ? 'dark' : 'light');

    if (isDark) {
        document.documentElement.classList.add('dark');
    } else {
        document.documentElement.classList.remove('dark');
    }

    chrome.storage.local.set({ theme: isDark ? 'dark' : 'light' });
});

// Load saved theme
chrome.storage.local.get('theme', function (res) {
    const theme = res.theme || 'light';
    console.log("🎨 Loading saved theme:", theme);
    if (theme === 'dark') {
        document.documentElement.classList.add('dark');
        themeToggle.checked = true;
    }
});

// Button Handlers
document.getElementById('btn-whitelist').addEventListener('click', function () {
    console.log("🔒 Whitelist clicked");
    chrome.tabs.query({ active: true, currentWindow: true }, function (tabs) {
        const url = tabs[0].url;
        alert(`Added ${url} to whitelist!`);
    });
});

document.getElementById('btn-inspect').addEventListener('click', function () {
    console.log("🔍 Inspect clicked - Refreshing...");
    checkCurrentTab();
});

document.getElementById('btn-report').addEventListener('click', function () {
    console.log("🚨 Report clicked");
    chrome.tabs.query({ active: true, currentWindow: true }, function (tabs) {
        const url = tabs[0].url;
        const reportUrl = `https://safebrowsing.google.com/safebrowsing/report_phish/?url=${encodeURIComponent(url)}`;
        chrome.tabs.create({ url: reportUrl });
    });
});

document.getElementById('btn-mark-safe').addEventListener('click', function () {
    console.log("✅ Mark Safe clicked");
    alert('Thanks for the feedback! Site marked as safe.');
});

document.getElementById('btn-mark-phish').addEventListener('click', function () {
    console.log("❌ Mark Phish clicked");
    alert('Thanks for the feedback! Site marked as phishing.');
});

document.getElementById('open-history').addEventListener('click', function (e) {
    e.preventDefault();
    console.log("📊 History clicked");
    alert('History feature coming soon!');
});

// Initialize when DOM loads
document.addEventListener('DOMContentLoaded', function () {
    console.log("🎯 DOM loaded - starting check");
    checkCurrentTab();
});
