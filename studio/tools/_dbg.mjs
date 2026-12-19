import fs from 'node:fs'; import path from 'node:path'; import http from 'node:http';
import puppeteer from 'puppeteer-core';
const dir = path.resolve(process.argv[2]);
const server = http.createServer((req, res) => { const p = path.join(dir, decodeURIComponent(req.url.split(/[?#]/)[0]).replace(/\/$/, '/index.html'));
  fs.readFile(p, (err, d) => err ? (console.log('404', req.url), res.writeHead(404).end()) : res.writeHead(200, { 'Content-Type': p.endsWith('.js') ? 'text/javascript' : p.endsWith('.html') ? 'text/html' : 'application/octet-stream' }).end(d)); }).listen(0);
const browser = await puppeteer.launch({ executablePath: '/usr/bin/google-chrome', args: ['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
const page = await browser.newPage();
page.on('pageerror', e => console.log('page error:', e.stack || e.message));
await page.evaluateOnNewDocument(() => { window.__renderSize = [90, 160]; });
await page.goto(`http://localhost:${server.address().port}/`);
try { await page.waitForFunction('window.app && window.app.ready', { timeout: 240000 }); console.log('ready');
  const ts = (process.argv[3] || '').split(',').filter(Boolean).map(Number); const t0 = Date.now();
  for (const t of ts) { try { await page.evaluate(t => app.frame(t), t); } catch (e) { console.log('err at', t, e.message.slice(0, 300)); } }
  console.log('frames', ts.length, (Date.now() - t0) / 1000, 's'); } catch (e) { console.log('timeout'); }
await browser.close(); server.close();
