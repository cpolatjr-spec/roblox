// node tools/_cands.mjs <buildDir> <jobs.json> <outDir>   jobs: [[t,[px,py,pz],[lx,ly,lz],fov], ...] -> one jpg per job (camera override)
import fs from 'node:fs'; import path from 'node:path'; import http from 'node:http';
import puppeteer from 'puppeteer-core';
const dir = path.resolve(process.argv[2]), out = path.resolve(process.argv[4]); fs.mkdirSync(out, { recursive: true });
const server = http.createServer((req, res) => { const p = path.join(dir, decodeURIComponent(req.url.split(/[?#]/)[0]).replace(/\/$/, '/index.html'));
  fs.readFile(p, (err, d) => err ? res.writeHead(404).end() : res.writeHead(200, { 'Content-Type': p.endsWith('.js') ? 'text/javascript' : p.endsWith('.html') ? 'text/html' : 'application/octet-stream' }).end(d)); }).listen(0);
const browser = await puppeteer.launch({ executablePath: '/usr/bin/google-chrome', protocolTimeout: 1800000, args: ['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
const page = await browser.newPage();
await page.evaluateOnNewDocument(() => { window.__renderSize = [270, 480]; });
await page.goto(`http://localhost:${server.address().port}/`);
await page.waitForFunction('window.app && window.app.ready', { timeout: 600000 });
const jobs = JSON.parse(fs.readFileSync(process.argv[3], 'utf8'));
for (let i = 0; i < jobs.length; i++) { const [t, pre] = jobs[i];
  const b64 = await page.evaluate((t, pre) => { const D = window.__film.dbg; (new Function("D", pre || ""))(D); window.app.frame(t); (new Function("D", pre || ""))(D); window.app.frame(t); return document.getElementById('out').toDataURL('image/jpeg', 0.85).split(',')[1]; }, t, pre);
  fs.writeFileSync(path.join(out, String(i).padStart(2, '0') + '_' + t + '.jpg'), Buffer.from(b64, 'base64')); }
await browser.close(); server.close();
