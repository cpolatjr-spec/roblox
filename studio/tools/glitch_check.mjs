// Fast pre-render glitch check (no drawing, ~40 s for a 3-minute film): walks every frame of a built film at 60 fps
// and reports in-shot camera jumps (the camera moving far more in one frame than in the frame before) and crowd
// extras that pop in or out mid-shot. Shake shots show up as many small jumps; anything above ~0.5 is a real glitch.
//   node tools/glitch_check.mjs <film>        (build it first: node tools/build_film.mjs <film> <models>)
import fs from 'node:fs'; import path from 'node:path'; import http from 'node:http';
import puppeteer from 'puppeteer-core';
const film = process.argv[2], dir = path.resolve(`dist/${film}/local`);
const server = http.createServer((req, res) => { const p = path.join(dir, decodeURIComponent(req.url.split(/[?#]/)[0]).replace(/\/$/, '/index.html'));
  fs.readFile(p, (err, d) => err ? res.writeHead(404).end() : res.writeHead(200, { 'Content-Type': p.endsWith('.js') ? 'text/javascript' : p.endsWith('.html') ? 'text/html' : 'application/octet-stream' }).end(d)); }).listen(0);
const browser = await puppeteer.launch({ executablePath: ['/usr/bin/google-chrome', '/opt/pw-browsers/chromium'].find(f => fs.existsSync(f)), args: ['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
const page = await browser.newPage();
page.on('pageerror', e => console.log('page error:', e.stack || e.message));
await page.evaluateOnNewDocument(() => { window.__renderSize = [36, 64]; });
await page.goto(`http://localhost:${server.address().port}/`);
await page.waitForFunction('window.app && window.app.ready', { timeout: 240000 });
const R = await page.evaluate(() => {
  const E = window.__film, D = E.dbg; D.renderer.render = () => {}; const res = [], d = new D.THREE.Vector3();
  for (let n = 0; n < Math.floor(E.duration * 60); n++) { E.renderAt(n / 60, { captions: false }); const c = D.camera; c.getWorldDirection(d);
    const vis = Object.entries(D.actors).filter(([k, a]) => k.startsWith('x') && a.root.visible).map(([k]) => k).join(',');
    res.push([n, c.position.x, c.position.y, c.position.z, d.x, d.y, d.z, vis]); }
  return res; });
await browser.close(); server.close();
const m = await import(path.resolve(`dist/${film}/local/story.js`));
const starts = m.SHOTS.map(s => Math.round(s.from * 60)), cut = n => starts.some(s => Math.abs(s - n) <= 1 || Math.abs(s - n + 1) <= 1);
const jumps = [], pops = [];
for (let i = 2; i < R.length; i++) { const n = R[i][0]; if (cut(n)) continue;
  const v1 = [1, 2, 3].map(k => R[i][k] - R[i - 1][k]), v0 = [1, 2, 3].map(k => R[i - 1][k] - R[i - 2][k]);
  const j = Math.hypot(...v1.map((x, k) => x - v0[k])), sp = Math.hypot(...v0);
  const dj = Math.hypot(...[4, 5, 6].map(k => R[i][k] - 2 * R[i - 1][k] + R[i - 2][k]));
  if ((j > 0.15 && j > 3 * sp) || dj > 0.03) jumps.push([n / 60, j, dj]);
  if (R[i][7] !== R[i - 1][7]) pops.push(n / 60); }
const big = jumps.filter(([, j, dj]) => j > 0.5 || dj > 0.06);
console.log(`${film}: ${m.SHOTS.length} shots, ${R.length} frames`);
console.log(`camera jumps inside shots: ${jumps.length} (big: ${big.length})`, big.slice(0, 30).map(([t, j]) => `${t.toFixed(2)}s(${j.toFixed(1)})`).join(' '));
console.log(`crowd extras popping in/out: ${pops.length}`, pops.slice(0, 30).map(t => t.toFixed(2) + 's').join(' '));
console.log(big.length || pops.length ? 'FIX BEFORE RENDERING' : 'OK');
