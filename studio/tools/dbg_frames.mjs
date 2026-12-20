// Render frames of a film build with headless Chrome (deterministic clock).
// node tools/render_frames.mjs <buildDir> <outDir> --fps 30 --from 0 --to 899 [--size 1080x1920] [--times 1.2,5.0]
// Frames are written as <outDir>/f00000.jpg (frame index); --times writes stills named by time instead.
import fs from 'node:fs';
import path from 'node:path';
import http from 'node:http';
import puppeteer from 'puppeteer-core';
const a = process.argv.slice(2), dir = path.resolve(a[0]), outDir = path.resolve(a[1]);
const opt = k => { const i = a.indexOf('--' + k); return i >= 0 ? a[i + 1] : null; };
const fps = +(opt('fps') || 30), from = +(opt('from') || 0), to = +(opt('to') ?? -1);
const [W, H] = (opt('size') || '1080x1920').split('x').map(Number);
const times = opt('times')?.split(',').map(Number);
const chrome = opt('chrome') || process.env.CHROME || '/usr/bin/google-chrome';
const jobsOpt = null;
const types = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json', '.woff2': 'font/woff2', '.jpg': 'image/jpeg' };
const server = http.createServer((req, res) => {
  const p = path.join(dir, decodeURIComponent(req.url.split(/[?#]/)[0]).replace(/\/$/, '/index.html'));
  fs.readFile(p, (err, d) => err ? res.writeHead(404).end() : res.writeHead(200, { 'Content-Type': types[path.extname(p)] || 'application/octet-stream' }).end(d));
}).listen(0);
const browser = await puppeteer.launch({ executablePath: chrome, protocolTimeout: 900000,
  args: ['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--disable-dev-shm-usage'] });
try {
  const page = await browser.newPage();
  page.on('pageerror', e => console.error('page error:', e.message));
  page.on('console', m => { if (m.type() === 'error') console.error('console:', m.text().slice(0, 300)); });
  await page.setViewport({ width: 600, height: 1000 });
  await page.evaluateOnNewDocument((w, h) => { window.__renderSize = [w, h]; }, W, H);
  await page.goto(`http://localhost:${server.address().port}/`);
  await page.waitForFunction('window.app && window.app.ready', { timeout: 600000 });
  fs.mkdirSync(outDir, { recursive: true });
  const jobs = JSON.parse(fs.readFileSync(opt('jobs'), 'utf8'));
  for (const [name, t, js] of jobs) { const r = await page.evaluate(new Function('t', `const D = window.__film.dbg; ${js || ''}; return app.frame(t);`), t);
    fs.writeFileSync(path.join(outDir, name + '.jpg'), Buffer.from(r, 'base64')); console.log('done', name); }
} finally { await browser.close(); server.close(); }
