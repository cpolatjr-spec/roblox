import fs from 'node:fs'; import path from 'node:path'; import http from 'node:http'; import { createRequire } from 'node:module';
const puppeteer = (await import('puppeteer-core')).default;
const dir='/home/user/roblox/studio/dist/presents-open-you/local';
const server = http.createServer((q, r) => { const p = path.join(dir, decodeURIComponent(q.url.split(/[?#]/)[0]).replace(/\/$/, '/index.html')); fs.readFile(p, (e, d) => e ? r.writeHead(404).end() : r.writeHead(200, { 'Content-Type': p.endsWith('.js') ? 'text/javascript' : p.endsWith('.html') ? 'text/html' : 'application/octet-stream' }).end(d)); }).listen(0);
const b = await puppeteer.launch({ executablePath: '/usr/bin/google-chrome', protocolTimeout: 100000, args: ['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const pg = await b.newPage(); pg.on('pageerror', e => console.log(e.message)); await pg.evaluateOnNewDocument(() => { window.__renderSize = [450, 800]; });
await pg.goto(`http://localhost:${server.address().port}/`); await pg.waitForFunction('window.app&&window.app.ready', { timeout: 90000 });
const jobs = JSON.parse(process.argv[2]);
for (const [i, j] of jobs.entries()) { const o = await pg.evaluate(async j => { window.__camOverride = j.cam || null; if (j.js) new Function('app', j.js)(app); await app.frame(j.t); const D = (app.dbg || app.film?.dbg || app.app?.dbg); let r = ''; if (j.q) r = new Function('app', 'D', 'return ' + j.q)(app, D); return [document.getElementById('out').toDataURL('image/jpeg', .85), JSON.stringify(r)]; }, j); fs.writeFileSync(`/tmp/h${i}.jpg`, Buffer.from(o[0].split(',')[1], 'base64')); if (j.q) console.log(o[1]); }
await b.close(); server.close();
