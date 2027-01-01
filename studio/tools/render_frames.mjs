// Render frames of a film build with headless Chrome (deterministic clock).
//   Contact sheet (the default check: ONE image to look at):
//     node tools/render_frames.mjs <buildDir> <out.jpg> --sheet [--shots 0.5 | --times 1.2,5 | --every 4] [--size 360x640] [--cols 8 --rows 4 --thumb 216]
//     More than cols x rows frames go to <out>-1.jpg, <out>-2.jpg, ...
//     --shots f: one frame per shot of story.js (at fraction f of each shot, default 0.5); --from/--to limit seconds.
//     Each tile is labelled with its time (and shot number), so a fix can go straight to the right shot.
//   Separate stills: node tools/render_frames.mjs <buildDir> <outDir> --times 1.2,5.0 [--size 1080x1920]
//   Frame sequence:  node tools/render_frames.mjs <buildDir> <outDir> --fps 30 --from 0 --to 899
import fs from 'node:fs';
import path from 'node:path';
import http from 'node:http';
import puppeteer from 'puppeteer-core';
const a = process.argv.slice(2), dir = path.resolve(a[0]), outPath = path.resolve(a[1]);
const opt = k => { const i = a.indexOf('--' + k); return i >= 0 ? (a[i + 1] && !a[i + 1].startsWith('--') ? a[i + 1] : '') : null; };
const sheet = opt('sheet') !== null;
const fps = +(opt('fps') || 30), from = +(opt('from') || 0), to = +(opt('to') ?? -1);
const [W, H] = (opt('size') || (sheet ? '360x640' : '1080x1920')).split('x').map(Number);
let times = opt('times')?.split(',').map(Number);
const chrome = opt('chrome') || process.env.CHROME || ['/usr/bin/google-chrome', '/opt/pw-browsers/chromium/chrome-linux64/chrome'].find(f => fs.existsSync(f));
const types = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json', '.woff2': 'font/woff2', '.jpg': 'image/jpeg' };
const server = http.createServer((req, res) => {
  const p = path.join(dir, decodeURIComponent(req.url.split(/[?#]/)[0]).replace(/\/$/, '/index.html'));
  fs.readFile(p, (err, d) => err ? res.writeHead(404).end() : res.writeHead(200, { 'Content-Type': types[path.extname(p)] || 'application/octet-stream' }).end(d));
}).listen(0);
const browser = await puppeteer.launch({ executablePath: chrome, protocolTimeout: 1800000,
  args: ['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--disable-dev-shm-usage'] });
try {
  const page = await browser.newPage();
  page.on('pageerror', e => console.error('page error:', e.message));
  page.on('console', m => { if (m.type() === 'error') console.error('console:', m.text().slice(0, 300)); });
  await page.setViewport({ width: 600, height: 1000 });
  await page.evaluateOnNewDocument((w, h, f) => { window.__renderSize = [w, h]; window.__fast = f; }, W, H, process.argv.includes('--fast'));
  await page.goto(`http://localhost:${server.address().port}/`);
  await page.waitForFunction('window.app && window.app.ready', { timeout: 600000 });
  const s = Date.now();
  if (sheet) {
    const lo = +(opt('from') || 0), hi = opt('to') ? +opt('to') : 1e9;
    let labels = null;
    if (!times) {
      const pick = await page.evaluate(async (frac, every, lo, hi) => {
        const dur = window.__film?.duration ?? (await import('./timeline.js')).DURATION;
        let shots = null; try { shots = (await import('./story.js')).SHOTS; } catch { }
        if (frac !== null && shots?.length) return shots.map((x, k) => ({ t: Math.min(dur - 0.05, x.from + (Math.min(x.to ?? dur, dur) - x.from) * (+frac || 0.5)), k: k + 1 }))
          .filter(x => x.t >= lo && x.t < hi);
        const out = []; for (let t = Math.max(lo, 0.5); t < Math.min(hi, dur); t += +every || 4) out.push({ t, k: 0 }); return out;
      }, opt('shots') ?? (opt('every') === null ? '0.5' : null), opt('every'), lo, hi);
      times = pick.map(x => +x.t.toFixed(2)); labels = pick.map(x => x.k ? `#${x.k} ${x.t.toFixed(1)}s` : `${x.t.toFixed(1)}s`);
    }
    labels ??= times.map(t => `${t.toFixed(1)}s`);
    const cols = +(opt('cols') || 8), per = cols * +(opt('rows') || 4), tw = +(opt('thumb') || 216), th = Math.round(tw * H / W);
    fs.mkdirSync(path.dirname(outPath), { recursive: true });
    const outs = [];
    for (let p0 = 0; p0 < times.length; p0 += per) {   // 32 tiles per sheet, so every tile stays readable
      const ts = times.slice(p0, p0 + per), ls = labels.slice(p0, p0 + per);
      const b64 = await page.evaluate(async (times, labels, cols, tw, th) => {
        const src = document.getElementById('out'), rows = Math.ceil(times.length / cols);
        const c = document.createElement('canvas'); c.width = cols * tw; c.height = rows * th;
        const g = c.getContext('2d'); g.fillStyle = '#000'; g.fillRect(0, 0, c.width, c.height);
        for (let i = 0; i < times.length; i++) {
          window.app.frame(times[i]);
          const x = (i % cols) * tw, y = Math.floor(i / cols) * th;
          g.drawImage(src, x, y, tw, th);
          g.font = `bold ${Math.round(tw / 11)}px sans-serif`; g.lineWidth = 4; g.strokeStyle = '#000'; g.fillStyle = '#ffeb3b';
          g.strokeText(labels[i], x + 6, y + tw / 9); g.fillText(labels[i], x + 6, y + tw / 9);
          g.strokeStyle = '#fff'; g.lineWidth = 2; g.strokeRect(x, y, tw, th);
        }
        return c.toDataURL('image/jpeg', 0.85).split(',')[1];
      }, ts, ls, cols, tw, th);
      const f = times.length > per ? outPath.replace(/(\.jpg)?$/, `-${p0 / per + 1}.jpg`) : outPath;
      fs.writeFileSync(f, Buffer.from(b64, 'base64')); outs.push(f);
    }
    console.log(`sheet ${outs.join(' ')}: ${times.length} frames (${times.join(',')}) in ${((Date.now() - s) / 1000).toFixed(0)}s`);
  } else {
    fs.mkdirSync(outPath, { recursive: true });
    const grab = async t => Buffer.from(await page.evaluate(t => app.frame(t), t), 'base64');
    if (times) for (const t of times) { fs.writeFileSync(path.join(outPath, `t${t.toFixed(2)}.jpg`), await grab(t)); console.log('still', t, ((Date.now() - s) / 1000).toFixed(1) + 's'); }
    else for (let i = from; i <= to; i++) {
      const f = path.join(outPath, `f${String(i).padStart(5, '0')}.jpg`);
      if (fs.existsSync(f)) continue;
      fs.writeFileSync(f + '.tmp', await grab(i / fps)); fs.renameSync(f + '.tmp', f);
      if ((i - from) % 10 === 0) console.log(`frame ${i} (${i - from + 1}/${to - from + 1}) ${((Date.now() - s) / 1000).toFixed(0)}s`);
    }
  }
} finally { await browser.close(); server.close(); }
