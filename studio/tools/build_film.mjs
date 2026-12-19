// Package films/<name> into dist/<name>/{share,local}. Usage: node tools/build_film.mjs <name> street,palace,baker,...
// share = Three.js from jsdelivr (for GitHub/CDN + the Mac GPU render), local = Three.js from node_modules (stills here).
import fs from 'node:fs';
import path from 'node:path';
import { glbToGltfJson } from './gltf.mjs';
const root = path.resolve(path.dirname(new URL(import.meta.url).pathname), '..');
const [name, models] = process.argv.slice(2);
const CDN = 'https://cdn.jsdelivr.net/npm/three@0.187.0/';
const out = path.join(root, 'dist', name);
fs.rmSync(out, { recursive: true, force: true });
for (const kind of ['share', 'local']) {
  const dir = path.join(out, kind); fs.mkdirSync(dir, { recursive: true });
  for (const f of fs.readdirSync(path.join(root, 'films', name)).filter(f => /\.(js|html)$/.test(f))) {
    let s = fs.readFileSync(path.join(root, 'films', name, f), 'utf8');
    if (kind === 'local') s = s.replaceAll(CDN, './vendor/three/');
    fs.writeFileSync(path.join(dir, f), s);
  }
  fs.copyFileSync(path.join(root, 'node_modules/@fontsource/poppins/files/poppins-latin-800-normal.woff2'), path.join(dir, 'poppins-800.woff2'));
  fs.cpSync(path.join(root, 'assets/textures'), path.join(dir, 'textures'), { recursive: true });
  for (const m of models.split(',')) fs.writeFileSync(path.join(dir, m + '.json'), glbToGltfJson(path.join(root, 'assets', m + '.glb')));
  if (kind === 'local') for (const p of ['build', 'examples/jsm'])
    fs.cpSync(path.join(root, 'node_modules/three', p), path.join(dir, 'vendor/three', p), { recursive: true });
}
console.log('Built', out);
