// node tools/_probe.mjs <buildDir> <jobs.json>  jobs: [[t, "js expression using D (dbg)"], ...] -> prints results
import fs from 'node:fs'; import path from 'node:path'; import http from 'node:http';
import puppeteer from 'puppeteer-core';
const dir = path.resolve(process.argv[2]);
const server = http.createServer((req, res) => { const p = path.join(dir, decodeURIComponent(req.url.split(/[?#]/)[0]).replace(/\/$/, '/index.html'));
  fs.readFile(p, (err, d) => err ? res.writeHead(404).end() : res.writeHead(200, { 'Content-Type': p.endsWith('.js') ? 'text/javascript' : p.endsWith('.html') ? 'text/html' : 'application/octet-stream' }).end(d)); }).listen(0);
const browser = await puppeteer.launch({ executablePath: '/usr/bin/google-chrome', args: ['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
const page = await browser.newPage();
page.on('pageerror', e => console.log('page error:', e.stack || e.message));
await page.evaluateOnNewDocument(() => { window.__renderSize = [90, 160]; });
await page.goto(`http://localhost:${server.address().port}/`);
await page.waitForFunction('window.app && window.app.ready', { timeout: 240000 });
const jobs = JSON.parse(fs.readFileSync(process.argv[3], 'utf8'));
for (const [t, js] of jobs) { const r = await page.evaluate(new Function('t', `app.frame(t); const D = window.__film.dbg; const T = D.THREE; const wp = o => { const v = new T.Vector3(); o.getWorldPosition(v); return [v.x, v.y, v.z].map(x => +x.toFixed(2)); }; return JSON.stringify(${js});`), t); console.log(t, r); }
await browser.close(); server.close();
