import fs from 'node:fs'; import path from 'node:path'; import http from 'node:http';
import puppeteer from 'puppeteer-core';
const dir = path.resolve(process.argv[2]);
const server = http.createServer((req, res) => { const p = path.join(dir, decodeURIComponent(req.url.split(/[?#]/)[0]).replace(/\/$/, '/index.html'));
  fs.readFile(p, (err, d) => err ? (console.log('404', req.url), res.writeHead(404).end()) : res.writeHead(200, { 'Content-Type': p.endsWith('.js') ? 'text/javascript' : p.endsWith('.html') ? 'text/html' : 'application/octet-stream' }).end(d)); }).listen(0);
const browser = await puppeteer.launch({ executablePath: '/usr/bin/google-chrome', args: ['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
const page = await browser.newPage();
page.on('pageerror', e => console.log('page error:', e.stack || e.message));
await page.evaluateOnNewDocument(() => { window.__renderSize = [270, 480]; });
await page.goto(`http://localhost:${server.address().port}/`);
try { await page.waitForFunction('window.app && window.app.ready', { timeout: 240000 }); console.log('ready');
  const ts = (process.argv[3] || '').split(',').filter(Boolean).map(Number); const t0 = Date.now();
  const variants = (process.argv[4]||'none').split('|');
  for (const t of ts) for (const [vi, v] of variants.entries()) { try { const r = await page.evaluate((t, v) => { const D = window.__film.dbg; D.island.visible = true;
      app.frame(t); let c = document.getElementById('out') || document.querySelectorAll('canvas')[1]; if (v === 'GL') c = document.getElementById('gl'); else if (v !== 'none') { eval(v); window.__film.renderer.render(D.scene, D.camera); c = document.getElementById('gl'); }
       return { cam: D.camera.position.toArray().map(x=>+x.toFixed(1)), far: D.camera.far, fov: D.camera.fov, url: c.toDataURL('image/jpeg', 0.8) }; }, t, v);
      console.log(t, vi, JSON.stringify({ cam: r.cam, far: r.far, fov: r.fov })); fs.writeFileSync(`out/spy_${t}_${vi}.jpg`, Buffer.from(r.url.split(',')[1], 'base64')); } catch (e) { console.log('err at', t, e.message.slice(0, 300)); } }
  console.log('frames', ts.length, (Date.now() - t0) / 1000, 's'); } catch (e) { console.log('timeout'); }
await browser.close(); server.close();
