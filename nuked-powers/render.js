// index.html#render: renders the finished film (picture + soundtrack) on this computer's GPU and downloads it
// automatically as <film>-<date>-<time>.mp4 (a new name every time, so files never overwrite each other).
// Open the link, leave the tab open (it can be in the background), and the MP4 lands in Downloads.
import { recordFilm, parseAdts } from './recorder.js';

export async function renderAndDownload(app, canvas, { width, height, fps = 60 }) {
  const seg = location.pathname.split('/').filter(Boolean);
  const film = (seg.length > 1 ? seg[seg.length - 2] : 'film').replace(/[^\w-]/g, '');
  const box = document.createElement('div');
  box.style.cssText = 'font:600 18px/1.4 system-ui;text-align:center;padding:12px 16px;border-radius:12px;border:1px solid var(--line);max-width:540px';
  const status = document.createElement('p'), hint = document.createElement('p');
  status.style.margin = '0'; hint.style.cssText = 'margin:6px 0 0;font-weight:400;font-size:15px;opacity:.8';
  hint.textContent = 'Keep this tab open. The video downloads by itself when it is done.';
  box.append(status, hint); document.querySelector('main').append(box);
  window.__render = { progress: 0, done: false };
  let lock = null;
  try { lock = await navigator.wakeLock?.request('screen'); } catch { /* not allowed: fine */ }
  try {
    let audio = null;
    const res = await fetch('./audio.aac');
    if (res.ok) audio = parseAdts(await res.arrayBuffer());
    else hint.textContent = 'No audio.aac next to this page: the video will be silent.';
    const blob = await recordFilm(app, canvas, { fps, width, height, audio, onProgress: (p, s) => {
      window.__render.progress = p; window.__render.seconds = s;
      const left = p > 0.02 ? s / p - s : null;
      status.textContent = `Rendering ${film}… ${Math.round(p * 100)}%` + (left != null ? ` (about ${Math.ceil(left / 60)} min left)` : '');
      document.title = `${Math.round(p * 100)}% · ${film}`; } });
    const d = new Date(), z = x => String(x).padStart(2, '0');
    const name = `${film}-${d.getFullYear()}${z(d.getMonth() + 1)}${z(d.getDate())}-${z(d.getHours())}${z(d.getMinutes())}${z(d.getSeconds())}.mp4`;
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url; a.download = name; a.textContent = 'Download again';
    a.style.cssText = 'display:inline-block;margin-top:10px;font:600 15px system-ui;color:var(--accent)';
    document.body.append(a); a.click(); box.append(a);
    Object.assign(window.__render, { done: true, bytes: blob.size, url, name, audio: !!audio });
    status.textContent = `Done: ${name} (${(blob.size / 1e6).toFixed(0)} MB${audio ? ', with sound' : ', silent'}) is in your Downloads.`;
    hint.textContent = 'You can close this tab.';
    document.title = `Done · ${film}`;
  } catch (err) {
    window.__render.error = String(err);
    status.textContent = 'Render failed: ' + err;
    hint.textContent = 'Use Chrome, or Safari 17 or newer, and keep the tab open.';
  } finally { lock?.release?.().catch(() => {}); }
}
