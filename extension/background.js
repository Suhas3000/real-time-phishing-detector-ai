// background.js (enhanced)
// keep your API_URL and ALERT_THRESHOLD as before
const API_URL = 'http://localhost:8000/predict';
const ALERT_THRESHOLD = 0.8;

// in-memory quick-set to avoid frequent storage reads
let WHITELIST_SET = new Set();

// bootstrap whitelist from storage
chrome.storage.local.get(['whitelist_domains'], function(res) {
  const arr = res.whitelist_domains || [];
  arr.forEach(h => WHITELIST_SET.add(h));
});

// helper: persistent whitelist add
function addToWhitelist(host) {
  WHITELIST_SET.add(host);
  chrome.storage.local.get(['whitelist_domains'], function(res){
    const arr = res.whitelist_domains || [];
    if (!arr.includes(host)) {
      arr.push(host);
      chrome.storage.local.set({whitelist_domains: arr});
    }
  });
}

// helper: push history entry (store last 200)
function addHistoryEntry(entry) {
  chrome.storage.local.get(['history'], function(res) {
    const hist = res.history || [];
    hist.unshift(entry);
    // cap to 200 entries
    if (hist.length > 200) hist.length = 200;
    chrome.storage.local.set({history: hist});
  });
}

// call predict helper
function callPredict(url) {
  return fetch(API_URL, {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({url: url})
  })
  .then(r => r.json())
  .catch(err => {
    console.error("predict fetch error:", err);
    return null;
  });
}

chrome.tabs.onUpdated.addListener(function(tabId, changeInfo, tab) {
  if (changeInfo.status === 'complete' && tab.url && tab.url.startsWith('http')) {
    try {
      // quick whitelist check
      const host = (new URL(tab.url)).hostname.replace(/^www\./, '');
      if (WHITELIST_SET.has(host) || WHITELIST_SET.has(host.split('.').slice(-2).join('.'))) {
        chrome.storage.local.set({ lastPrediction: { url: tab.url, label: '0', confidence: 1.0 }});
        return;
      }
    } catch(e){}

    callPredict(tab.url).then(data => {
      if (!data) return;
      const conf = Number(data.confidence) || 0;
      // save to popup storage
      const entry = { url: tab.url, label: String(data.label), confidence: conf, ts: Date.now() };
      chrome.storage.local.set({ lastPrediction: entry });
      // add to history
      addHistoryEntry({ ...entry, model: data.model || null });
      // notify
      try {
        if ((data.label == '1' || data.label == 'phish' || data.label == 'malicious') && conf >= ALERT_THRESHOLD) {
          chrome.notifications.create('', {
            title: 'Security warning',
            message: `This site may be phishing (${Math.round(conf * 100)}% confidence)`,
            iconUrl: 'icon128.png',
            type: 'basic'
          });
        }
      } catch (e) {
        console.error(e);
      }
    });
  }
});

// receive messages from popup
chrome.runtime.onMessage.addListener(function(msg, sender, sendResponse) {
  if (!msg || !msg.type) {
    return;
  }
  if (msg.type === 'whitelist-add' && msg.host) {
    addToWhitelist(msg.host);
    sendResponse({ok:true});
    return true;
  }
  if (msg.type === 'add-training-label' && msg.url && (msg.label === 0 || msg.label === 1)) {
    // call local API /label
    fetch('http://localhost:8000/label', {
      method: 'POST',
      headers: {'Content-Type':'application/json'},
      body: JSON.stringify({url: msg.url, label: msg.label, source:'extension'})
    }).then(r => r.json())
      .then(res => {
        // add to history with feedback marker
        addHistoryEntry({ url: msg.url, label: String(msg.label), feedback: true, ts: Date.now() });
        sendResponse({ok:true, res: res});
      }).catch(err => {
        console.error("label-post failed", err);
        sendResponse({ok:false, err: String(err)});
      });
    // keep channel open
    return true;
  }
});
