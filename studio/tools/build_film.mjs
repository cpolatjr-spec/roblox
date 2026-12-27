// Package films/<name> into dist/<name>/{share,local}. Usage: node tools/build_film.mjs <name> street,palace,baker,...
// share = Three.js from jsdelivr (for GitHub/CDN + the Mac GPU render), local = Three.js from node_modules (stills here).
// Every build gets the shared render page code (shared/recorder.js, shared/render.js): index.html#render renders
// picture + sound on the GPU and downloads the finished MP4 by itself. Older films' index.html is patched to use it.
// films/<name>/audio.wav is encoded once to share/audio.aac (AAC 192k, the same as the old finish.sh).
import fs from 'node:fs';
import path from 'node:path';
import { execFileSync } from 'node:child_process';
import { glbToGltfJson } from './gltf.mjs';
const root = path.resolve(path.dirname(new URL(import.meta.url).pathname), '..');
const [name, models] = process.argv.slice(2);
const CDN = 'https://cdn.jsdelivr.net/npm/three@0.187.0/';
const film = path.join(root, 'films', name);
const out = path.join(root, 'dist', name);
const RENDER = "if (recording) (await import('./render.js')).renderAndDownload(app, out, { width: w, height: h });\n</script>";
const aac = path.join(out, 'audio.aac'), wav = path.join(film, 'audio.wav');
let keepAac = null;
if (fs.existsSync(aac) && fs.existsSync(wav) && fs.statSync(aac).mtimeMs > fs.statSync(wav).mtimeMs) keepAac = fs.readFileSync(aac);
fs.rmSync(out, { recursive: true, force: true });
fs.mkdirSync(out, { recursive: true });
if (fs.existsSync(wav)) {
  if (keepAac) fs.writeFileSync(aac, keepAac);
  else execFileSync('ffmpeg', ['-nostdin', '-v', 'error', '-y', '-i', wav, '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-ac', '2', '-f', 'adts', aac]);
}
for (const kind of ['share', 'local']) {
  const dir = path.join(out, kind); fs.mkdirSync(dir, { recursive: true });
  for (const f of fs.readdirSync(film).filter(f => /\.(js|html)$/.test(f))) {
    let s = fs.readFileSync(path.join(film, f), 'utf8');
    if (f === 'index.html') s = s.replace(/if \(recording\) \{[\s\S]*?\n\}\n<\/script>/, RENDER);
    if (kind === 'local') s = s.replaceAll(CDN, './vendor/three/');
    fs.writeFileSync(path.join(dir, f), s);
  }
  for (const f of fs.readdirSync(path.join(root, 'shared')).filter(f => f.endsWith('.js'))) fs.copyFileSync(path.join(root, 'shared', f), path.join(dir, f));
  if (kind === 'share' && fs.existsSync(aac)) fs.copyFileSync(aac, path.join(dir, 'audio.aac'));
  fs.copyFileSync(path.join(root, 'node_modules/@fontsource/poppins/files/poppins-latin-800-normal.woff2'), path.join(dir, 'poppins-800.woff2'));
  fs.cpSync(path.join(root, 'assets/textures'), path.join(dir, 'textures'), { recursive: true });
  for (const m of models.split(',')) fs.writeFileSync(path.join(dir, m + '.json'), glbToGltfJson(path.join(root, 'assets', m + '.glb')));
  if (kind === 'local') for (const p of ['build', 'examples/jsm'])
    fs.cpSync(path.join(root, 'node_modules/three', p), path.join(dir, 'vendor/three', p), { recursive: true });
}
if (!fs.existsSync(aac)) console.log('Note: no audio.wav yet, so the render will be silent.');
console.log('Built', out);
