'use strict';
/* QGrab Ultra floating panel: HD / MP3 / clip trimmer / AI studio.
   Downloads are processed by qgrab-lrin.onrender.com. */
(function () {
  const QGRAB_HOST = 'https://qgrab-lrin.onrender.com';
  function injectQGrabPanel() {
    if (document.getElementById('qgrab-ext-panel') || !document.body) return;
    const panel = document.createElement('div');
    panel.id = 'qgrab-ext-panel';
    panel.style.cssText = 'position:fixed;bottom:20px;right:20px;z-index:999999;background:rgba(10,13,20,0.94);backdrop-filter:blur(14px);border:1.5px solid rgba(139,92,246,0.55);box-shadow:0 10px 30px rgba(0,0,0,0.6),0 0 20px rgba(139,92,246,0.25);border-radius:18px;padding:12px 14px;color:#fff;font-family:Segoe UI,system-ui,sans-serif;display:flex;flex-direction:column;gap:8px;width:285px;';
    panel.innerHTML = `
      <div style="display:flex;justify-content:space-between;align-items:center;">
        <span style="font-weight:800;font-size:13.5px;background:linear-gradient(135deg,#3b82f6,#8b5cf6,#ec4899);-webkit-background-clip:text;-webkit-text-fill-color:transparent;">QGrab Ultra Downloader</span>
        <button id="qgExtClose" style="background:transparent;border:none;color:#94a3b8;font-size:15px;cursor:pointer;">✕</button>
      </div>
      <div style="display:grid;grid-template-columns:1fr 1fr;gap:6px;">
        <button id="qgDl1080" style="background:linear-gradient(135deg,#3b82f6,#8b5cf6);color:#fff;border:none;padding:7px;border-radius:10px;font-size:12px;font-weight:700;cursor:pointer;">⬇ HD Video</button>
        <button id="qgDlMp3" style="background:#171c2b;color:#e2e8f0;border:1px solid rgba(255,255,255,0.12);padding:7px;border-radius:10px;font-size:12px;font-weight:600;cursor:pointer;">🎵 MP3 Audio</button>
      </div>
      <div style="display:flex;gap:5px;align-items:center;">
        <input id="qgStart" type="text" placeholder="00:00" style="width:58px;background:#07090e;border:1px solid rgba(255,255,255,0.15);color:#fff;padding:5px 7px;border-radius:8px;font-size:11.5px;">
        <span style="color:#94a3b8;font-size:11px;">to</span>
        <input id="qgEnd" type="text" placeholder="00:30" style="width:58px;background:#07090e;border:1px solid rgba(255,255,255,0.15);color:#fff;padding:5px 7px;border-radius:8px;font-size:11.5px;">
        <button id="qgCutBtn" style="flex:1;background:#1e293b;color:#93c5fd;border:1px solid rgba(59,130,246,0.35);padding:5px 8px;border-radius:8px;font-size:11.5px;font-weight:600;cursor:pointer;">✂️ Cut Clip</button>
      </div>
      <button id="qgOpenStudio" style="background:rgba(236,72,153,0.16);color:#fbcfe8;border:1px solid rgba(236,72,153,0.35);padding:6px;border-radius:10px;font-size:11.5px;font-weight:600;cursor:pointer;">✨ Open in QGrab AI Studio</button>`;
    document.body.appendChild(panel);
    const cur = () => encodeURIComponent(window.location.href);
    document.getElementById('qgExtClose').onclick = () => panel.remove();
    document.getElementById('qgDl1080').onclick = () => window.open(`${QGRAB_HOST}/download?url=${cur()}&format_id=best`, '_blank');
    document.getElementById('qgDlMp3').onclick = () => window.open(`${QGRAB_HOST}/download?url=${cur()}&format_id=bestaudio`, '_blank');
    document.getElementById('qgCutBtn').onclick = () => {
      const s = document.getElementById('qgStart').value.trim() || '00:00';
      const e = document.getElementById('qgEnd').value.trim();
      if (!e) return alert('End time likhein (jaise 00:30)');
      window.open(`${QGRAB_HOST}/download?url=${cur()}&format_id=best&section=${encodeURIComponent(`*${s}-${e}`)}`, '_blank');
    };
    document.getElementById('qgOpenStudio').onclick = () => window.open(`${QGRAB_HOST}/?url=${cur()}`, '_blank');
  }
  setTimeout(injectQGrabPanel, 1500);
})();
