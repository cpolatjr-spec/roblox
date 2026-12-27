// Stills in parallel: node tools/fight_stills.mjs <film> <part> <parts> <jobs.json [[name, time], ...]> <outdir> [540x960]. Run one process per part.
import puppeteer from 'puppeteer-core'; import http from 'node:http'; import fs from 'node:fs'; import path from 'node:path';
let ready=false;const [k,n]=process.argv.slice(3,5).map(Number), jobs=JSON.parse(fs.readFileSync(process.argv[5])), dir=`dist/${process.argv[2]}/local`, out=process.argv[6]; fs.mkdirSync(out,{recursive:true});
const types={'.html':'text/html','.js':'text/javascript','.json':'application/json','.woff2':'font/woff2','.jpg':'image/jpeg'};
const s=http.createServer((q,r)=>{const p=path.join(dir,decodeURIComponent(q.url.split(/[?#]/)[0]).replace(/\/$/,'/index.html'));fs.readFile(p,(e,d)=>e?r.writeHead(404).end():r.writeHead(200,{'Content-Type':types[path.extname(p)]||'application/octet-stream'}).end(d));}).listen(0);
const b=await puppeteer.launch({executablePath:'/usr/bin/google-chrome',protocolTimeout:600000,args:['--no-sandbox','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--disable-dev-shm-usage']});
const p=await b.newPage();p.on('pageerror',e=>{console.log('PE',e.message);if(!ready)process.exit(1);});await p.evaluateOnNewDocument(x=>{window.__renderSize=x;},(process.argv[7]||'540x960').split('x').map(Number));await p.goto(`http://localhost:${s.address().port}/`);await p.waitForFunction('window.app&&window.app.ready',{timeout:120000});ready=true;
for(let i=k;i<jobs.length;i+=n){const [nm,t]=jobs[i],f=`${out}/${nm}.jpg`;if(fs.existsSync(f))continue;const d=Buffer.from(await p.evaluate(t=>app.frame(t),t),'base64');fs.writeFileSync(f,d);}
await b.close();s.close();
