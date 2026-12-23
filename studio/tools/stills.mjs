// Quick look at frames while building a film: several browser pages at once, live files (no build needed after an edit).
// Usage: node tools/stills.mjs <film> <out.jpg> --times 1.2,5.0 [--size 270x480] [--cols 6] [--jobs 3] [--shadow 1024]
// Reads films/<film>/*.js straight from the source folder; models, textures and three.js come from dist/<film>/local (build once first).
// A small shadow map keeps software rendering fast; the real render keeps its own size. Prints every page error.
import fs from 'node:fs'; import path from 'node:path'; import http from 'node:http'; import puppeteer from 'puppeteer-core'; import { execFileSync } from 'node:child_process';
const a = process.argv.slice(2), [film, out] = a, opt = (k, d) => { const i = a.indexOf('--' + k); return i >= 0 ? a[i + 1] : d; };
const times = opt('times', '0').split(',').map(Number), [W, H] = opt('size', '270x480').split('x').map(Number), cols = +opt('cols', 6), jobs = Math.min(+opt('jobs', 3), times.length), sh = +opt('shadow', 1024);
const root = path.resolve(path.dirname(new URL(import.meta.url).pathname), '..'), dirs = [path.join(root, 'films', film), path.join(root, 'shared'), path.join(root, 'dist', film, 'local')];
const types = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json', '.woff2': 'font/woff2', '.jpg': 'image/jpeg' };
const server = http.createServer((q, r) => { const u = decodeURIComponent(q.url.split(/[?#]/)[0]).replace(/\/$/, '/index.html'); const f = dirs.map(d => path.join(d, u)).find(f => fs.existsSync(f)); if (!f) return r.writeHead(404).end(); let b = fs.readFileSync(f); if (/\.(html|js)$/.test(f) && f.startsWith(dirs[0])) { b = b.toString().replaceAll('https://cdn.jsdelivr.net/npm/three@0.187.0/', './vendor/three/'); if (f.endsWith('engine.js')) b = b.replaceAll('mapSize.set(4096, 4096)', `mapSize.set(${sh}, ${sh})`); } r.writeHead(200, { 'Content-Type': types[path.extname(f)] || 'application/octet-stream' }).end(b); }).listen(0);
const chrome = process.env.CHROME || ['/usr/bin/google-chrome', '/opt/pw-browsers/chromium/chrome-linux64/chrome', '/opt/pw-browsers/chromium'].find(f => fs.existsSync(f) && fs.statSync(f).isFile());
const t0 = Date.now(), tmp = out.replace(/\.jpg$/, '') + '_tiles'; fs.rmSync(tmp, { recursive: true, force: true }); fs.mkdirSync(tmp, { recursive: true }); let next = 0, loaded = 0; const seen = new Set();
const browser = await puppeteer.launch({ executablePath: chrome, protocolTimeout: 1800000, args: ['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--disable-dev-shm-usage'] });
const say = m => { if (!seen.has(m)) { seen.add(m); console.log(m); } };
await Promise.all(Array.from({ length: jobs }, async () => { const p = await browser.newPage(); p.on('pageerror', e => { say('page error: ' + (e.stack || e.message).slice(0, 700)); if (!loaded) { browser.close(); process.exit(1); } }); p.on('console', m => { if (m.type() === 'error' && !/404/.test(m.text())) say('console: ' + m.text().slice(0, 900)); });
  await p.evaluateOnNewDocument((w, h) => { window.__renderSize = [w, h]; window.requestAnimationFrame = () => 0; }, W, H); await p.goto(`http://localhost:${server.address().port}/`); await p.waitForFunction('window.app && window.app.ready', { timeout: 200000, polling: 300 }); loaded++; say(`loaded ${((Date.now() - t0) / 1000).toFixed(0)}s`);
  while (next < times.length) { const i = next++, s = Date.now(); const b = await p.evaluate(t => window.app.frame(t), times[i]); fs.writeFileSync(path.join(tmp, String(i).padStart(3, '0') + '.jpg'), Buffer.from(b, 'base64')); if (Date.now() - s > 12000) console.log(`slow: t=${times[i]} ${((Date.now() - s) / 1000).toFixed(0)}s`); } }));
await browser.close(); server.close();
execFileSync('python3', ['-c', `import sys,cv2,glob,numpy as np
T=${JSON.stringify(times)}; fs=sorted(glob.glob(sys.argv[1]+'/*.jpg')); ims=[cv2.imread(f) for f in fs]; h,w=ims[0].shape[:2]; c=min(${cols},len(ims)); r=-(-len(ims)//c); S=np.zeros((r*h,c*w,3),np.uint8)
for i,m in enumerate(ims):
  cv2.putText(m,f'{T[i]:.2f}',(5,18),0,.5,(0,0,0),4); cv2.putText(m,f'{T[i]:.2f}',(5,18),0,.5,(60,235,255),1); S[i//c*h:(i//c+1)*h,i%c*w:(i%c+1)*w]=m
cv2.imwrite(sys.argv[2],S,[1,88])`, tmp, out]);
console.log(`${out}: ${times.length} frames in ${((Date.now() - t0) / 1000).toFixed(0)}s`);
