// Renderer for "In This Town, Magic Costs You a YEAR" (the anti-glitch engine of last-bus/samurai). The world (world.js) and props/effects (fx.js) are built once; renderAt(t) is
// deterministic: every effect is computed from t, never from the previous frame.
// Post chain and GPU guards are the lighthouse film's (NaN/firefly sanitize, GPU wait + retry on the frame copy).
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { GTAOPass } from 'three/addons/postprocessing/GTAOPass.js';
import { BokehPass } from 'three/addons/postprocessing/BokehPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';
import { ShaderPass } from 'three/addons/postprocessing/ShaderPass.js';
import * as SkeletonUtils from 'three/addons/utils/SkeletonUtils.js';
import { loadTextureSets, kindFor, KINDS } from './textures.js';
import { Face } from './faces.js';
import * as STORY from './story.js';
import { ease, clamp01, ramp, lerp, bump, v3, rnd, hash, SETX } from './util.js';
import { buildWorld } from './world.js';
import { buildFx } from './fx.js';
import { dressBeast } from './beast.js';

const BONES = ['Torso', 'Head', 'LeftArm', 'RightArm', 'LeftLeg', 'RightLeg'];
const ROOT = ['x', 'y', 'z', 'rotY', 'rotZ', 'rotX'];
const BT = STORY.BEATS;
const PI = Math.PI;

function samplePose(keys, t) {
  let i = 0;
  while (i < keys.length - 1 && keys[i + 1].t <= t) i++;
  const a = keys[i], b = keys[Math.min(i + 1, keys.length - 1)];
  const span = b.t - a.t, k = span > 0 ? ease[b.e || 'io'](clamp01((t - a.t) / span)) : 0;
  const out = {};
  for (const n of BONES) { const va = a[n] || [0, 0, 0], vb = b[n] || [0, 0, 0]; out[n] = va.map((v, j) => v + (vb[j] - v) * k); }
  for (const r of ROOT) out[r] = (a[r] || 0) + ((b[r] || 0) - (a[r] || 0)) * k;
  return out;
}

export async function createFilm({ glCanvas, outCanvas, width, height, onProgress = () => {} }) {
  const renderer = new THREE.WebGLRenderer({ canvas: glCanvas, antialias: false, preserveDrawingBuffer: true, powerPreference: 'high-performance' });
  renderer.setPixelRatio(1);
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  const scene = new THREE.Scene();
  scene.background = new THREE.Color('#0a0a10');
  const camera = new THREE.PerspectiveCamera(44, width / height, 0.1, 4000);
  const pmrem = new THREE.PMREMGenerator(renderer);
  scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
  const hemi = new THREE.HemisphereLight('#c8d0e8', '#3a2a20', 0.9); scene.add(hemi);
  const keyL = new THREE.PointLight('#fff0dd', 0, 30, 1.6); scene.add(keyL);       // soft fill near the focus actor in close shots
  const sun = new THREE.DirectionalLight('#ffe0b8', 2); sun.castShadow = true; sun.shadow.mapSize.set(4096, 4096); sun.shadow.bias = -0.0004; sun.shadow.normalBias = 0.05; scene.add(sun, sun.target);
  const rim = new THREE.DirectionalLight('#ffb0d0', 0.8); scene.add(rim, rim.target);              // from behind: outlines the characters

  // ---------------- assets ----------------
  const loader = new GLTFLoader();
  const OUTFITS = { hero: 'year_hero', finn: 'year_finn', nana: 'year_nana', sister: 'year_sister', king: 'year_king' };
  const files = [...new Set([...Object.values(OUTFITS), 'year_folka', 'year_folkb', 'year_mane', 'year_beard', 'year_shorthair', 'year_finnhair', 'year_staff', 'year_scythe', 'year_wolf', 'year_serpent', 'dragonhead'])];
  const loaded = {}; let done = 0; const total = files.length + 1;
  const texP = loadTextureSets(Object.keys(KINDS), renderer.capabilities.getMaxAnisotropy()).then(t => { onProgress(++done / total); return t; });
  await Promise.all(files.map(f => new Promise((res, rej) => loader.load(`./${f}.json`, g => { loaded[f] = g; onProgress(++done / total); res(); }, undefined, rej))));
  const TEX = await texP;

  function dress(m, face) {
    const name = m.name || '', kind = name.split('_')[0], tk = kindFor(name);
    if (tk) { const t = TEX[tk]; m.map = t.map; m.normalMap = t.normalMap; m.roughnessMap = t.roughnessMap; m.normalScale.setScalar(KINDS[tk].normal); m.roughness = 1; m.metalness = 0; if (KINDS[tk].colored) m.color.set('#ffffff');
      if (name.startsWith('wood_ceil')) { m.map = m.roughnessMap = null; m.roughness = 0.62; m.normalScale.setScalar(0.15); m.color.set('#6a4226').multiplyScalar({ 0: 0.88, 1: 1, 2: 1.12 }[name.slice(-1)] || 1); } }
    if (kind === 'skin') { m.roughness = 0.6; m.metalness = 0; }
    if (kind === 'hair') { m.roughness = 0.4; m.metalness = 0; }
    if (kind === 'metal') { m.metalness = 1; m.roughness = 0.3; }
    if (kind === 'gloss') { m.roughness = 0.3; m.metalness = 0.1; }
    if (name === 'beastskin_red') { m.roughness = 0.55; m.color.set('#a82a22'); }
    if (kind === 'plastic') { m.roughness = 0.35; m.metalness = 0; }
    if (kind === 'glow') { m.emissive = m.color.clone(); m.color.set('#000000'); m.emissiveIntensity = 1.5; }
    if (name === 'face' && face) {
      m.map = face.texture; m.transparent = true; m.alphaTest = 0.4; m.color.set('#ffffff');
      m.emissiveMap = face.glow; m.emissive.set('#ffffff'); m.emissiveIntensity = 3;
      m.polygonOffset = true; m.polygonOffsetFactor = -2; m.roughness = 0.6; m.metalness = 0;
    }
    m.needsUpdate = true;
  }
  function prep(root, face) {
    const mats = {};
    root.traverse(o => {
      if (!o.isMesh) return;
      o.material = o.material.clone(); dress(o.material, face); mats[o.material.name] = o.material;
      o.castShadow = o.material.name !== 'face'; o.receiveShadow = true;
      o.frustumCulled = !o.isSkinnedMesh;
    });
    return mats;
  }
  const tm = (kind, color, o = {}) => { const t = TEX[kind]; const m = new THREE.MeshStandardMaterial({ color, map: t.map, normalMap: t.normalMap, roughnessMap: t.roughnessMap, roughness: 1, ...o }); m.normalScale.setScalar(KINDS[kind].normal); return m; };
  const std = (color, o = {}) => new THREE.MeshStandardMaterial({ color, roughness: 0.7, ...o });
  const radTex = (stops) => { const c = document.createElement('canvas'); c.width = c.height = 128; const g = c.getContext('2d'); const gr = g.createRadialGradient(64, 64, 0, 64, 64, 64);
    stops.forEach(([o, col]) => gr.addColorStop(o, col)); g.fillStyle = gr; g.fillRect(0, 0, 128, 128); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t; };
  const glowTex = radTex([[0, 'rgba(255,255,255,1)'], [0.2, 'rgba(255,255,255,0.7)'], [0.5, 'rgba(255,255,255,0.15)'], [1, 'rgba(255,255,255,0)']]);
  const softTex = radTex([[0, 'rgba(255,255,255,0.85)'], [0.5, 'rgba(255,255,255,0.4)'], [1, 'rgba(255,255,255,0)']]);

  // ---------------- world + effects ----------------
  const world = buildWorld({ scene, tm, std, TEX, glowTex, softTex });
  const fx = buildFx({ scene, glowTex, softTex, dragonHead: loaded.dragonhead.scene, serpentHead: loaded.year_serpent.scene });
  const ticks = [];
  const wsTmp = new THREE.Vector3(); const glowSprites = []; scene.traverse(o => { if (o.isSprite && o.material.blending === THREE.AdditiveBlending) glowSprites.push(o); });
  // glow points never grow past ~6% of the frame height (a spark next to the lens used to white out the whole frame)
  scene.traverse(o => { if (o.isPoints && o.material && o.material.sizeAttenuation !== false) { o.material.onBeforeCompile = sh => {
    sh.vertexShader = sh.vertexShader.replace('#include <fog_vertex>', 'gl_PointSize = min(gl_PointSize, scale * 0.12);\n#include <fog_vertex>'); }; o.material.needsUpdate = true; } });

  // ---------------- actors ----------------
  const actors = {};
  function addActor(key, src, faceOpts) {
    const root = SkeletonUtils.clone(src), face = new Face(faceOpts);
    const mats = prep(root, face); scene.add(root);
    for (const m of Object.values(mats)) m.userData.c0 = m.color.clone();
    const bones = {}; root.traverse(o => { if (o.isBone) bones[o.name] = o; });
    const rest = {}; for (const [n, b] of Object.entries(bones)) rest[n] = { q: b.quaternion.clone(), p: b.position.clone() };
    actors[key] = { root, bones, rest, face, mats };
    return actors[key];
  }
  const LASH = { nana: 1, sister: 1, xb: 1, xd: 1, xf: 1, xh: 1 };
  for (const [k, f] of Object.entries(OUTFITS)) addActor(k, loaded[f].scene, { lashes: !!LASH[k] });
  actors.nana.face.age = 2;
  const extras = [];                                                                          // the people of the town: two models, recoloured
  [['xa', 'folka'], ['xb', 'folkb'], ['xc', 'folka', '#7a3a2c', '#d8a878', '#3a241a'], ['xd', 'folkb', '#2f7a6a', '#8a5a3c', '#1c1414'], ['xe', 'folka', '#4a4a86', '#a8704c', '#8a8484'], ['xf', 'folkb', '#a8522c', '#e8b890', '#a89c94'], ['xg', 'folka', '#8a6a2c', '#e8bc98', '#c89a50'], ['xh', 'folkb', '#7a3a6a', '#c08a60', '#2a1a28']].forEach(([k, m, robe, skin, hair]) => { const a = addActor(k, loaded['year_' + m].scene, { lashes: !!LASH[k] }); extras.push(a); if (!robe) return;
    const main = m === 'folka' ? 'cloth_3f6a4a' : 'cloth_3a5a86', dark = m === 'folka' ? 'canvas_4a4034' : 'cloth_27395a'; for (const [n, c] of [[main, robe], [dark, new THREE.Color(robe).multiplyScalar(0.55)], ['skin', skin], ['hair_main', hair]]) if (a.mats[n]) { a.mats[n].color.set(c); a.mats[n].userData.c0 = a.mats[n].color.clone(); } });
  // ---- things in a hand: the staff and the king's scythe (def.staff / def.scythe = { hand, up, roll, s }; up = PI / 2: upright while the arm hangs) ----
  function hold(a, o, hand, sc, up_ = 0, roll = 0) { const b = a.bones[hand === 'L' ? 'LeftArm' : 'RightArm']; b.add(o); o.position.set(0, -1.5, 0.05); o.scale.setScalar(sc);
    o.quaternion.setFromRotationMatrix(new THREE.Matrix4().makeBasis(new THREE.Vector3(0, -1, 0), new THREE.Vector3(0, 0, 1), new THREE.Vector3(-1, 0, 0))); o.rotateZ(up_); o.rotateY(roll); }
  const staff = loaded.year_staff.scene, scythe = loaded.year_scythe.scene; prep(staff, null); prep(scythe, null); staff.traverse(o => { if (o.isMesh && o.material.name.startsWith('glow')) staff.userData.g = o.material; });
  // ---- hair and beards that grow with every spell ----
  // look = { s: body scale, short: 0..1 short hair, mane: 0..1 length of the long hair, beard: 0..1, grey: 0..1, hunch, wr: wrinkles }
  const LOOKS = [[12, { s: 0.84, short: 1, mane: 0, beard: 0, grey: 0, hunch: 0, wr: 0 }], [14, { s: 0.91, short: 1, mane: 0, beard: 0, grey: 0, hunch: 0, wr: 0 }], [15.5, { s: 0.93, short: 1, mane: 0, beard: 0, grey: 0, hunch: 0, wr: 0 }], [16, { s: 0.94, short: 0, mane: 0.12, beard: 0, grey: 0, hunch: 0, wr: 0 }], [24, { s: 1.0, short: 0, mane: 0.34, beard: 0.18, grey: 0, hunch: 0, wr: 0 }], [30, { s: 1.02, short: 0, mane: 0.42, beard: 0.27, grey: 0.05, hunch: 0, wr: 0 }], [45, { s: 1.02, short: 0, mane: 0.58, beard: 0.46, grey: 0.38, hunch: 0.03, wr: 1 }], [60, { s: 1.0, short: 0, mane: 0.78, beard: 0.68, grey: 0.7, hunch: 0.10, wr: 1.6 }], [70, { s: 0.98, short: 0, mane: 0.9, beard: 0.85, grey: 0.88, hunch: 0.18, wr: 2 }], [80, { s: 0.96, short: 0, mane: 1, beard: 1, grey: 1, hunch: 0.26, wr: 2 }]];
  const lookAt = age => { let i = 0; while (i < LOOKS.length - 2 && LOOKS[i + 1][0] <= age) i++; const [a0, A] = LOOKS[i], [a1, B] = LOOKS[i + 1], k = clamp01((age - a0) / (a1 - a0)); return Object.fromEntries(Object.keys(A).map(n => [n, lerp(A[n], B[n], k)])); };
  const HAIRC = { hero: ['#5a3018', '#8a4c24'], finn: ['#b04a1c', '#e07a30'] }, GREY = [new THREE.Color('#c4c0be'), new THREE.Color('#9a9694')];
  function piece(a, key, c) { const root = loaded['year_' + key].scene.clone(true), H = { root, mats: [], geo: [] }; root.traverse(o => { if (!o.isMesh) return; o.geometry = o.geometry.clone(); o.material = o.material.clone(); o.material.roughness = 0.42; o.material.color.set(o.material.name.startsWith('streak') ? c[1] : c[0]); o.material.side = THREE.DoubleSide; o.castShadow = o.receiveShadow = true; o.frustumCulled = false; H.mats.push([o.material, o.material.color.clone(), o.material.name.startsWith('streak') ? 1 : 0]); H.geo.push([o.geometry, o.geometry.attributes.position.array.slice()]); });
    root.position.y = 4.62; a.root.add(root); a.root.updateMatrixWorld(true); a.bones.Head.attach(root); return H; }
  for (const k of ['hero', 'finn']) { const a = actors[k]; a.long = { mane: piece(a, 'mane', HAIRC[k]), beard: piece(a, 'beard', HAIRC[k]) }; a.short = piece(a, k === 'hero' ? 'shorthair' : 'finnhair', HAIRC[k]); }
  actors.king.kb = piece(actors.king, 'beard', ['#c8c4c0', '#a8a4a0']);
  function growTo(H, y0, len, t, wind, on) { H.root.visible = on; if (!on) return; for (const [g, P] of H.geo) { const p = g.attributes.position, A = p.array; for (let i = 0; i < A.length; i += 3) { const y = P[i + 1]; if (y >= y0) { A[i] = P[i]; A[i + 1] = y; A[i + 2] = P[i + 2]; continue; } const u = y0 - y, d = u * len, w = Math.min(1, d * 0.5) * wind; A[i] = P[i] * (1 - 0.25 * (1 - len) * Math.min(1, u)) + Math.sin(t * 2.6 - d * 1.5 + P[i] * 1.3) * 0.085 * w; A[i + 1] = y0 - d; A[i + 2] = P[i + 2] + Math.sin(t * 2.1 - d * 1.2 + P[i] * 0.8) * 0.10 * w; } p.needsUpdate = true; } }
  function grow(a, L, t, wind) { growTo(a.short, -9, 1, t, 0, L.short > 0.5); growTo(a.long.mane, -0.42, Math.max(0.03, L.mane), t, wind, L.short <= 0.5 && L.mane > 0); growTo(a.long.beard, -0.55, Math.max(0.03, L.beard), t, wind, L.beard > 0.02); for (const H of [a.short, a.long.mane, a.long.beard]) for (const [m, c, k] of H.mats) m.color.copy(c).lerp(GREY[k], L.grey); a.face.age = L.wr > 1.5 ? 2 : L.wr > 0.6 ? 1 : 0; }
  // ---- the baby in its blanket (S.baby = { p, ry, rx, rz, s }) ----
  const baby = new THREE.Group(); scene.add(baby); { const bl = tm('knit', '#9ab8cc'), sk = std('#efc49c', { roughness: 0.6 }), hr = std('#5a3018', { roughness: 0.5 }), ink = std('#2a1410'); const add = (g, m, x, y, z) => { const o = new THREE.Mesh(g, m); o.position.set(x, y, z); o.castShadow = o.receiveShadow = true; baby.add(o); return o; }; add(new THREE.SphereGeometry(0.62, 28, 20).scale(1.45, 0.82, 0.86), bl, -0.35, 0, 0); add(new THREE.TorusGeometry(0.46, 0.15, 12, 30).scale(1, 1, 0.9), bl, 0.62, 0.12, 0.14).rotation.y = 0.35; add(new THREE.SphereGeometry(0.44, 28, 20), sk, 0.62, 0.12, 0.16); for (let k = 0; k < 5; k++) add(new THREE.ConeGeometry(0.09, 0.34, 6), hr, 0.62 + (k - 2) * 0.09, 0.56 - Math.abs(k - 2) * 0.03, 0.2).rotation.z = -(k - 2) * 0.35; for (const s of [-1, 1]) { const e_ = add(new THREE.TorusGeometry(0.075, 0.02, 6, 14, PI), ink, 0.70 + s * 0.15, 0.12, 0.59); e_.rotation.set(0, 0.2 + s * 0.1, PI); add(new THREE.SphereGeometry(0.06, 10, 8).scale(1, 0.6, 0.3), std('#e88a80'), 0.70 + s * 0.24, 0.0, 0.53); } add(new THREE.TorusGeometry(0.05, 0.016, 6, 12, PI), ink, 0.71, -0.02, 0.60).rotation.z = PI; add(new THREE.BoxGeometry(0.5, 0.12, 0.1), std('#c8202c', { roughness: 0.8 }), -0.4, 0.25, 0.42); }
  // ---- the shadow wolves (S.wolves = [{ p, ry, ph, gait, jaw, k, pitch, s, head }]; k = 0..1 turns to smoke) ----
  const wolfFur = [], wolves = Array.from({ length: 10 }, (_, i) => { const g = loaded.year_wolf.scene.clone(true), parts = {}; g.traverse(o => { if (/^Wolf(Body|Jaw|Tail|Leg\d)$/.test(o.name)) parts[o.name] = o; if (!o.isMesh) return; const n = o.material.name, m = new THREE.MeshStandardMaterial({ name: n, vertexColors: !!o.geometry.attributes.color, roughness: 0.75 }); o.castShadow = o.receiveShadow = true; o.frustumCulled = false; if (n.startsWith('glow')) { m.color.set('#000'); m.emissive.set('#ff1a14'); m.emissiveIntensity = 2.6; } else if (n.startsWith('glass')) { m.roughness = 0.12; m.emissive.set('#7ab8d8'); m.emissiveIntensity = 0.35; } else if (n.startsWith('plain')) { m.color.set('#08070a'); m.roughness = 0.25; } else { m.onBeforeCompile = s => { s.fragmentShader = s.fragmentShader.replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\n { float fr = pow(1.0 - abs(dot(normalize(vNormal), normalize(vViewPosition))), 3.0); totalEmissiveRadiance += vec3(.20,.09,.42) * fr; }'); }; } o.material = m; }); g.visible = false; scene.add(g); return { g, parts }; });
  function setWolves(L, t) { wolves.forEach((w, i) => { const d = L?.[i], on = !!d && (d.k || 0) < 0.55; w.g.visible = on; if (!on) return; const k = d.k || 0, ga = d.gait || 0, ph = (d.ph ?? i * 1.3) + t * (d.rate ?? 11), P = w.parts, sc = (d.s || 1) * (1 - ease.in(clamp01(k / 0.55)) * 0.9); w.g.position.set(d.p[0] + setX, d.p[1] + Math.abs(Math.sin(ph)) * 0.28 * ga, d.p[2]); w.g.rotation.set((d.pitch || 0) + Math.sin(ph) * 0.07 * ga, d.ry || 0, 0, 'YXZ'); w.g.scale.set(sc, sc * (1 + k * 0.6), sc);
    P.WolfJaw.rotation.x = d.jaw ?? 0.25 + 0.06 * Math.sin(t * 5 + i); for (let j = 0; j < 4; j++) { const L_ = P['WolfLeg' + j]; if (L_) L_.rotation.x = Math.sin(ph + (j < 2 ? 0 : PI * 0.85) + (j % 2) * 0.5) * 0.85 * ga + (d.legs ? d.legs * (j < 2 ? -1 : 1) : 0) + (1 - ga) * 0.05 * Math.sin(t * 2 + i + j); } P.WolfTail.rotation.set(0.15 * Math.sin(t * 3 + i), 0.35 * Math.sin(t * 2.3 + i), 0); }); }
  // grey 0..1: the colour drains out of a passenger
  const greyC = new THREE.Color();
  function drain(a, g) { if (a.greyNow === g) return; a.greyNow = g; for (const [n, m] of Object.entries(a.mats)) { if (n === 'face' || !m.userData.c0) continue; const c = m.userData.c0, l = (c.r * 0.3 + c.g * 0.59 + c.b * 0.11) * 0.75 + 0.05; m.color.copy(c).lerp(greyC.setRGB(l * 0.86, l * 0.97, l * 1.12), g); if (n.startsWith('glow')) m.emissiveIntensity = 1.5 * (1 - g); } }

  // ---------------- post ----------------
  const target = new THREE.WebGLRenderTarget(width, height, { type: THREE.HalfFloatType, samples: 4 });
  const composer = new EffectComposer(renderer, target);
  const sanitize = () => new ShaderPass({ uniforms: { tDiffuse: { value: null } }, vertexShader: 'varying vec2 vUv; void main() { vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
    fragmentShader: `uniform sampler2D tDiffuse; varying vec2 vUv;
      bool bad(vec3 c) { return c.r != c.r || c.g != c.g || c.b != c.b || max(c.r, max(c.g, c.b)) > 6e4; }
      void main() { vec3 c = texture2D(tDiffuse, vUv).rgb;
        if (bad(c)) { vec2 tx = 1.0 / vec2(textureSize(tDiffuse, 0)); vec3 sum = vec3(0.0); float n = 0.0;
          for (int i = 1; i <= 4; i++) { float r = float(i * i); vec3 a = texture2D(tDiffuse, vUv + vec2(r, 0.0) * tx).rgb, b = texture2D(tDiffuse, vUv - vec2(r, 0.0) * tx).rgb, e = texture2D(tDiffuse, vUv + vec2(0.0, r) * tx).rgb, f = texture2D(tDiffuse, vUv - vec2(0.0, r) * tx).rgb;
            if (!bad(a)) { sum += min(a, vec3(64.0)); n += 1.0; } if (!bad(b)) { sum += min(b, vec3(64.0)); n += 1.0; } if (!bad(e)) { sum += min(e, vec3(64.0)); n += 1.0; } if (!bad(f)) { sum += min(f, vec3(64.0)); n += 1.0; } }
          c = n > 0.0 ? sum / n : vec3(0.05); }
        else { vec2 tx = 1.0 / vec2(textureSize(tDiffuse, 0)); vec3 m = vec3(0.0);
          for (int i = 0; i < 4; i++) { vec2 o = i == 0 ? vec2(1.0, 0.0) : i == 1 ? vec2(-1.0, 0.0) : i == 2 ? vec2(0.0, 1.0) : vec2(0.0, -1.0);
            vec3 a = texture2D(tDiffuse, vUv + o * tx).rgb; if (!bad(a)) m = max(m, a); }
          float lc = max(c.r, max(c.g, c.b)), lm = max(m.r, max(m.g, m.b));
          if (lc > 3.0 && lc > lm * 3.0 + 1.0) c = c * ((lm * 3.0 + 1.0) / lc); }
        gl_FragColor = vec4(min(c, vec3(64.0)), 1.0); }` });
  composer.addPass(new RenderPass(scene, camera));
  composer.addPass(sanitize());
  const gtao = new GTAOPass(scene, camera, width, height);
  gtao.updateGtaoMaterial({ radius: 0.9, distanceExponent: 1.5, thickness: 1.5, scale: 1.2, samples: 16 });
  gtao.updatePdMaterial({ lumaPhi: 10, depthPhi: 2, normalPhi: 3, radius: 3, rings: 2, samples: 16 });
  gtao.blendIntensity = 0.6; composer.addPass(gtao);
  { const r0 = gtao.render.bind(gtao); gtao.render = (...a) => { const hid = []; scene.traverse(o => { if (o.visible && (o.isSprite || o.isPoints || o.isInstancedMesh || (o.isMesh && o.material && (o.material.depthWrite === false || o.material.isShaderMaterial)))) { o.visible = false; hid.push(o); } }); r0(...a); for (const o of hid) o.visible = true; }; }
  const bokeh = new BokehPass(scene, camera, { focus: 14, aperture: 0.0008, maxblur: 0.0035 }); composer.addPass(bokeh); composer.addPass(sanitize());
  const bloom = new UnrealBloomPass(new THREE.Vector2(width, height), 0.5, 0.5, 0.85); composer.addPass(bloom);
  composer.addPass(new OutputPass());
  const grade = new ShaderPass({
    uniforms: { tDiffuse: { value: null }, amount: { value: 0.45 }, aspect: { value: width / height }, texel: { value: new THREE.Vector2(1 / width, 1 / height) }, sharpen: { value: 0.4 }, flash: { value: 0 }, fade: { value: 0 }, tint: { value: new THREE.Color(1, 1, 1) }, sat: { value: 1.12 }, flashCol: { value: new THREE.Color(1, 1, 1) }, time: { value: 0 } },
    vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.); }',
    fragmentShader: `uniform sampler2D tDiffuse; uniform float amount, aspect, sharpen, flash, fade, sat, time; uniform vec3 tint, flashCol; uniform vec2 texel; varying vec2 vUv;
      void main(){ vec2 uv = vUv;
        vec4 c = texture2D(tDiffuse, uv);
        vec3 blur = (texture2D(tDiffuse, uv + vec2(texel.x, 0.)).rgb + texture2D(tDiffuse, uv - vec2(texel.x, 0.)).rgb + texture2D(tDiffuse, uv + vec2(0., texel.y)).rgb + texture2D(tDiffuse, uv - vec2(0., texel.y)).rgb) * 0.25;
        c.rgb = clamp(c.rgb + (c.rgb - blur) * sharpen, 0., 1.);
        c.rgb = mix(c.rgb, c.rgb * c.rgb * (3. - 2. * c.rgb), 0.2);
        vec2 d = (vUv - 0.5) * vec2(aspect, 1.0) * 1.35;
        c.rgb *= mix(1.0 - amount, 1.0, smoothstep(0.95, 0.25, length(d)));
        c.rgb = mix(vec3(dot(c.rgb, vec3(0.299,0.587,0.114))), c.rgb, sat) * tint;
        c.rgb = mix(c.rgb, flashCol, flash); c.rgb *= 1.0 - fade;
        gl_FragColor = vec4(c.rgb, 1.0); }`,
  });
  composer.addPass(grade);

  const out = outCanvas.getContext('2d');
  function setSize(w, h) {
    width = w; height = h; renderer.setSize(w, h, false); composer.setSize(w, h);
    outCanvas.width = w; outCanvas.height = h; camera.aspect = w / h; camera.updateProjectionMatrix();
    grade.uniforms.aspect.value = w / h; grade.uniforms.texel.value.set(1 / w, 1 / h);
  }
  setSize(width, height);

  const e = new THREE.Euler(), q = new THREE.Quaternion(), qy = new THREE.Quaternion();
  const look = new THREE.Vector3(), tmp = new THREE.Vector3(), tmp2 = new THREE.Vector3();
  const up = new THREE.Vector3(0, 1, 0);

  let setX = 0;                                             // actors and cameras are written in the coordinates of their set
  function rootPos(def, lt) { const p = rootPos0(def, lt).slice(); p[0] += setX; return p; }
  function rootPos0(def, lt) {
    if (def.posF) return def.posF(lt);
    let p = (def.pos || [0, 0, 0]).slice();
    if (def.path) { const k = ease[def.path.e || 'io'](ramp(lt, def.path.from, def.path.to)); p = p.map((x, i) => lerp(x, def.path.p[i], k)); if (def.path.arc) p[1] += Math.sin(PI * k) * def.path.arc; }
    return p;
  }
  const rotOf = (def, lt) => typeof def.rotYF === 'function' ? def.rotYF(lt) : def.rotY || 0;
  function poseActor(a, def, t) {
    const pose = samplePose(def.keys, t);
    if (def.walk) {
      const w0 = def.walk.from || 0, until = def.walk.until ?? 99;
      const moving = t < w0 ? 0 : t < until ? 1 : clamp01(1 - (t - until) * 3);
      const p = t * (def.walk.cadence || 7.5), s = Math.sin(p) * (def.walk.swing || 0.7) * moving;
      pose.LeftLeg[0] -= s; pose.RightLeg[0] += s; pose.LeftArm[0] += s * 0.8 * (def.walk.arms ?? 1); pose.RightArm[0] -= s * 0.8 * (def.walk.arms ?? 1);
      pose.y += Math.abs(Math.cos(p)) * 0.12 * moving; pose.Torso[1] += Math.sin(p) * 0.05 * moving;
    }
    def.extra?.(t, pose, def.idx || 0);
    if (a.hunch) { pose.Torso[0] += a.hunch; pose.Head[0] -= a.hunch * 0.55; pose.LeftArm[0] -= a.hunch; pose.RightArm[0] -= a.hunch; }
    const br = Math.sin(t * (def.breath || 2.4) + (def.idx || 0) * 1.7) * (def.breathAmp || 0.025);
    pose.Torso[0] += br * 0.4; pose.LeftArm[2] += br; pose.RightArm[2] -= br;
    for (const n of BONES) a.bones[n].quaternion.copy(a.rest[n].q).multiply(q.setFromEuler(e.set(...pose[n], 'YXZ')));
    const r = a.bones.Root;
    r.quaternion.copy(a.rest.Root.q).multiply(qy.setFromAxisAngle(up, pose.rotY)).multiply(q.setFromEuler(e.set(pose.rotX, 0, pose.rotZ, 'YXZ')));
    r.position.copy(a.rest.Root.p); r.position.x += pose.x; r.position.y += pose.y; r.position.z += pose.z;
    a.root.rotation.set(0, rotOf(def, t), 0);
    if (a.face) a.face.set(def.faces.reduce((f, [ft, n]) => (t >= ft ? n : f), def.faces[0][1]), !!def.blink && ((t + (def.idx || 0) * 0.7 + 0.9) % 1.9) < 0.11);
  }

  function camAt(shot, lt) {
    if (shot.camF) return shot.camF(lt, { actors });
    const ks = shot.cam, a = ks[0], b = ks[ks.length - 1];
    const k = ease[shot.camEase || 'io'](clamp01((lt - a.t) / Math.max(0.01, b.t - a.t)));
    const Lr = (x, y) => x.map((vv, j) => vv + (y[j] - vv) * k);
    let pos = Lr(a.pos, b.pos), lk = Lr(a.look, b.look);
    const relKey = a.rel || a.relLive;
    if (relKey) {
      const def = shot.actors[relKey]; let ox, oy, oz;
      if (a.relLive) { actors[relKey].bones.Root.getWorldPosition(tmp2); ox = tmp2.x; oy = tmp2.y - 2.0; oz = tmp2.z; } else [ox, oy, oz] = rootPos(def, lt);
      const ry = a.relRot ? rotOf(def, lt) : 0, cy = Math.cos(ry), sy = Math.sin(ry);
      const tr = p => [ox + p[0] * cy + p[2] * sy, oy + p[1], oz - p[0] * sy + p[2] * cy];
      pos = tr(pos); lk = tr(lk);
    }
    pos[0] += Math.sin(lt * 1.3) * 0.03 * (shot.sway ?? 1); pos[1] += Math.sin(lt * 1.7 + 1) * 0.02 * (shot.sway ?? 1);
    return { pos, look: lk, fov: a.fov + (b.fov - a.fov) * k };
  }

  function drawCaption(t) {
    const c = STORY.CAPTIONS.find(c => t >= c.from && t < c.to);
    if (!c) return;
    const age = t - c.from, sc = age < 0.08 ? 1.22 - 0.22 * (age / 0.08) : 1;
    const Wd = outCanvas.width, size = Math.round(Wd * (c.big ? 0.165 : 0.1) * sc * (c.big && c.text.length > 8 ? 0.82 : 1));
    out.save();
    out.font = `800 ${size}px Poppins, "Arial Black", sans-serif`;
    out.textAlign = 'center'; out.textBaseline = 'middle'; out.lineJoin = 'round';
    const x = Wd / 2, y = outCanvas.height * 0.665;
    out.shadowColor = 'rgba(0,0,0,0.55)'; out.shadowBlur = size * 0.18; out.shadowOffsetY = size * 0.05;
    out.lineWidth = size * 0.2; out.strokeStyle = c.villain ? '#1a0626' : '#000'; out.strokeText(c.text, x, y);
    out.shadowColor = 'transparent'; out.fillStyle = c.color || (c.villain ? '#d8a8ff' : '#fff'); out.fillText(c.text, x, y);
    out.restore();
  }

  // the age counter: pops up whenever a spell is paid (STORY.AGES = [{ t, a, b, d }]: the number rolls from a to b in d seconds)
  const icon = (g, x, y, s) => { g.save(); g.translate(x, y); g.lineWidth = s * 0.12; g.strokeStyle = '#ffd870'; g.fillStyle = '#ffc648'; g.lineCap = g.lineJoin = 'round'; g.beginPath(); g.moveTo(-s * 0.36, -s * 0.5); g.lineTo(s * 0.36, -s * 0.5); g.lineTo(-s * 0.36, s * 0.5); g.lineTo(s * 0.36, s * 0.5); g.closePath(); g.stroke(); g.beginPath(); g.moveTo(-s * 0.24, s * 0.44); g.lineTo(s * 0.24, s * 0.44); g.lineTo(0, s * 0.10); g.fill(); g.restore(); };
  function drawAge(t) {
    const A = STORY.AGES.find(a => t >= a.t && t < a.t + (a.hold ?? a.d + 0.9)); if (!A) return;
    const lt = t - A.t, end = (A.hold ?? A.d + 0.9), k = ease.out(clamp01(lt / 0.16)) * (1 - ease.in(clamp01((lt - end + 0.16) / 0.16))), u = ease.out(clamp01(lt / A.d)), n = Math.round(lerp(A.a, A.b, u)), done = clamp01((lt - A.d) / 0.18), pop = 1 + 0.22 * Math.sin(PI * done);
    const Wd = outCanvas.width, H = outCanvas.height, s = Wd * 0.115, y = H * 0.205, txt = String(n);
    out.save(); out.globalAlpha = clamp01(k * 1.4); out.translate(Wd / 2, y); out.scale(0.6 + 0.4 * k, 0.6 + 0.4 * k); out.textBaseline = 'middle'; out.textAlign = 'left'; out.lineJoin = 'round'; out.font = `800 ${Math.round(s * 0.5)}px Poppins, "Arial Black", sans-serif`; const w1 = out.measureText('AGE').width; out.font = `800 ${Math.round(s)}px Poppins, "Arial Black", sans-serif`; const w2 = out.measureText(String(A.b)).width, w = s * 0.62 + s * 0.3 + w1 + s * 0.28 + w2, x0 = -w / 2;
    out.fillStyle = 'rgba(14,10,34,0.72)'; out.beginPath(); out.roundRect(x0 - s * 0.35, -s * 0.72, w + s * 0.7, s * 1.44, s * 0.5); out.fill(); out.lineWidth = s * 0.06; out.strokeStyle = '#ffc648'; out.stroke(); icon(out, x0 + s * 0.31, 0, s * 0.8);
    out.font = `800 ${Math.round(s * 0.5)}px Poppins, "Arial Black", sans-serif`; out.fillStyle = '#ffe9b0'; out.fillText('AGE', x0 + s * 0.92, s * 0.06); out.font = `800 ${Math.round(s)}px Poppins, "Arial Black", sans-serif`; out.translate(x0 + s * 1.2 + w1 + w2 / 2, s * 0.05); out.scale(pop, pop); out.textAlign = 'center'; out.lineWidth = s * 0.14; out.strokeStyle = '#1a0c04'; out.strokeText(txt, 0, 0); out.fillStyle = A.b < A.a ? '#8affa0' : '#ffd040'; out.fillText(txt, 0, 0); out.restore();
  }

  // ---------------- the state of the world at time t ----------------
  const shotAt = t => STORY.SHOTS.find(s => t >= s.from && t < s.to) || STORY.SHOTS[STORY.SHOTS.length - 1];
  function state(t, shot, lt) {
    const S = STORY.baseState(t); S.t = t;
    S.set = shot.set || S.set || 'town';
    if (shot.S) shot.S(S, t, lt);
    return S;
  }

  // ---- steady camera (anti-glitch) ----
  // The lens guards (push-back from heads/bodies, hiding crowd extras in the line of sight) and cameras tied to live
  // bones (relLive, lookAt) used to be solved per frame, so the camera could jump 1-8 units in one frame and extras
  // popped in and out. Now each shot is probed at 30 Hz first (layout only, no drawing): the push-back follows a smooth
  // envelope of the probes (never closer than any nearby probe needed), bone-tied cameras are lightly smoothed, and an
  // extra that would block the lens at any moment of the shot stays hidden for the whole shot. Still a pure function of t.
  const camCache = new Map(), PROBE_HZ = 30;
  function camPlan(shot) {
    let C = camCache.get(shot); if (C) return C;
    const dur = Math.max(0, shot.to - shot.from), n = Math.max(2, Math.ceil(dur * PROBE_HZ) + 1), P = [];
    for (let i = 0; i < n; i++) P.push(drawAt(shot.from + Math.min(dur - 1e-4, i / PROBE_HZ), { probe: true }));
    const at = (arr, lt, sig, win = 0) => {             // gaussian-smoothed (optionally running-max) sample at lt
      const f = lt * PROBE_HZ, r = Math.ceil(3 * sig * PROBE_HZ) + Math.ceil(win * PROBE_HZ); let w = 0, acc = null;
      for (let i = Math.max(0, Math.floor(f) - r); i <= Math.min(arr.length - 1, Math.ceil(f) + r); i++) {
        let v = arr[i];
        if (win > 0) { v = -Infinity; const k = Math.ceil(win * PROBE_HZ); for (let j = Math.max(0, i - k); j <= Math.min(arr.length - 1, i + k); j++) v = Math.max(v, arr[j]); }
        const g = sig > 0 ? Math.exp(-0.5 * ((i - f) / (sig * PROBE_HZ)) ** 2) : (Math.abs(i - f) < 0.5 ? 1 : 0); if (g < 1e-4) continue;
        if (typeof v === 'number') acc = (acc ?? 0) + v * g; else { acc = acc || v.map(() => 0); v.forEach((x, j) => acc[j] += x * g); }
        w += g; }
      return w ? (typeof acc === 'number' ? acc / w : acc.map(x => x / w)) : arr[Math.min(arr.length - 1, Math.round(f))]; };
    // cameras that follow live bones or a custom camF (which may step, e.g. stair by stair) get smoothed; plain key cameras stay exact
    const sig = shot.camF ? 0.08 : (shot.lookAt || shot.cam?.[0]?.relLive) ? 0.05 : 0;
    const hide = new Set(P.flatMap(p => p.hid)), B_ = P.map(p => p.base), K_ = P.map(p => p.look), D_ = P.map(p => p.d);
    C = { hide, push: lt => at(D_, lt, 0.12, 0.25),
      base: sig ? lt => at(B_, lt, sig) : null, look: sig ? lt => at(K_, lt, sig) : null };
    // motion blur where the picture moves fast (60 fps alone strobes: floors racing past, whip pans): how far the image
    // slides per frame, as a share of the frame height, from the probes' view direction turn + parallax
    const fast = P.map((p, i) => { const q = P[Math.min(P.length - 1, i + 1)], r = P[Math.max(0, i - 1)]; if (q === r) return 0;
      const dir = x => { const v = x.look.map((l, j) => l - x.base[j]); const n = Math.hypot(...v) || 1; return v.map(c => c / n); };
      const a = dir(q), b = dir(r), ang = Math.acos(Math.min(1, a.reduce((s_, c, j) => s_ + c * b[j], 0)));
      const pos = x => { const v = x.look.map((l, j) => l - x.base[j]); const n = Math.hypot(...v) || 1; return x.base.map((c, j) => c - v[j] / n * x.d); };
      const pq = pos(q), pr = pos(r), dist = Math.max(1, Math.hypot(...p.look.map((l, j) => l - p.base[j])) + p.d);
      const mv = Math.hypot(...pq.map((c, j) => c - pr[j])) / dist;
      return (ang + mv) / ((P.indexOf(q) - P.indexOf(r)) / PROBE_HZ * 60) / (p.fov * PI / 180); });
    C.blur = lt => { if (typeof shot.blur === 'number') return shot.blur; if (shot.blur === false) return 1;
      const i = Math.min(fast.length - 1, Math.max(0, Math.round(lt * PROBE_HZ))), f = fast[i]; return f > 0.04 || P[i].fly ? 5 : f > 0.015 ? 3 : 1; };   // a flying wand whips across the lens
    camCache.set(shot, C); return C;
  }

  const fogs = {}; let sunShot = null; const sunAt = v3();
  function drawAt(t, { captions = true, probe = false, alpha = 1 } = {}) {
    const shot = shotAt(t);
    const plan = probe || shot.steady === false ? null : camPlan(shot);   // probes first: they move the actors around
    const lt = t - shot.from;
    const S = state(t, shot, lt); setX = SETX[S.set];
    // ---- actors ----
    for (const o of [staff, scythe]) if (o.parent !== scene) { scene.add(o); } staff.visible = scythe.visible = false;
    const defs = { ...shot.actors, ...(shot.cast ? shot.cast(t, lt, S) : {}) };
    for (const [key, a] of Object.entries(actors)) {
      const def = defs[key];
      a.root.visible = !!def;
      if (!def) continue;
      const p = rootPos(def, lt);
      const fv0 = v => typeof v === 'function' ? v(lt) : v, L = a.long ? { ...lookAt(def.age === undefined ? 12 : fv0(def.age)), ...(fv0(def.look) || {}) } : null;
      a.root.position.set(...p); a.root.scale.setScalar((L ? L.s : 1) * (fv0(def.scale) ?? 1)); a.hunch = (L ? L.hunch : 0) + (def.hunch || 0); if (L) grow(a, L, S.tFreeze ?? t, def.wind ?? S.hairWind ?? 1);
      poseActor(a, def, lt); drain(a, typeof def.grey === 'function' ? def.grey(lt) : def.grey || 0);
      if (def.mat) for (const [n, c] of Object.entries(def.mat)) a.mats[n]?.color.set(c);
      if (!a.long) { a.face.age = def.wr === undefined ? (key === 'nana' ? 2 : 0) : fv0(def.wr); if (a.kb) { const b = fv0(def.beard) || 0; growTo(a.kb, -0.55, Math.max(0.03, b), t, 1, b > 0.02); } if (def.hairGrey !== undefined) for (const n of ['hair_main', 'streak_main']) if (a.mats[n]) a.mats[n].color.copy(a.mats[n].userData.c0).lerp(GREY[0], fv0(def.hairGrey)); }
      if (def.gone) a.root.visible = !(fv0(def.gone) > 0);
      if (def.staff) { hold(a, staff, def.staff.hand || 'R', (def.staff.s || 0.9), fv0(def.staff.up) || 0, 0); staff.visible = true; staff.userData.g.emissiveIntensity = fv0(def.staff.glow) ?? 1.5; staff.userData.g.emissive.set(def.staff.col || '#5fe0ff'); }
      if (def.scythe) { hold(a, scythe, def.scythe.hand || 'R', (def.scythe.s || 1), fv0(def.scythe.up) || 0, PI + (fv0(def.scythe.roll) || 0)); scythe.visible = true; }
      if (def.shudder) { a.root.position.x += Math.sin(t * 47) * def.shudder; }
      if (def.tilt) { const q_ = typeof def.tilt === 'function' ? def.tilt(lt) : def.tilt; a.root.rotation.set(q_[0], a.root.rotation.y, q_[1], 'YXZ'); }
      a.root.updateMatrixWorld(true);
    }
    baby.visible = !!S.baby; if (S.baby) { baby.position.set(S.baby.p[0] + setX, S.baby.p[1], S.baby.p[2]); baby.rotation.set(S.baby.rx || 0, S.baby.ry || 0, S.baby.rz || 0, 'YXZ'); baby.scale.setScalar(S.baby.s || 1); }
    if (S.staffAt) { scene.add(staff); staff.visible = true; staff.position.set(S.staffAt.p[0] + setX, S.staffAt.p[1], S.staffAt.p[2]); staff.rotation.set(...(S.staffAt.rot || [0, 0, 0]), 'YXZ'); staff.scale.setScalar(S.staffAt.s || 0.9); staff.userData.g.emissiveIntensity = S.staffAt.glow ?? 0.3; }
    if (S.scytheAt) { scene.add(scythe); scythe.visible = true; scythe.position.set(S.scytheAt.p[0] + setX, S.scytheAt.p[1], S.scytheAt.p[2]); scythe.rotation.set(...(S.scytheAt.rot || [0, 0, 0]), 'YXZ'); scythe.scale.setScalar(S.scytheAt.s || 1); }
    setWolves(S.wolves, S.tFreeze ?? t);
    scene.updateMatrixWorld(true);
    fx.update(t, S, { actors, world });

    // ---- camera ----
    const cam = camAt(shot, lt);
    { const X = SETX[S.set]; if (!shot.cam?.[0]?.rel && !shot.cam?.[0]?.relLive && !shot.abs) { cam.pos[0] += X; cam.look[0] += X; } }
    if (shot.lookAt) { actors[shot.lookAt].bones.Head.getWorldPosition(tmp2); const k = shot.lookK ?? 1; cam.look = cam.look.map((x, i) => lerp(x, tmp2.getComponent(i), k)); }
    tmp.set(...cam.pos); look.set(...cam.look);
    const base = tmp.clone();
    // keep the lens out of heads and bodies: push the camera back along its view line
    if (shot.minD !== 0) for (let it = 0; it < 60; it++) { let worst = 0;
      for (const [key, a] of Object.entries(actors)) { if (!defs[key] || !a.root.visible) continue; const sc = a.root.scale.x;
        for (const [bn, r] of [['Head', 3.4], ['Torso', 2.6]]) { const b = a.bones[bn]; if (!b) continue; b.getWorldPosition(tmp2); const need = r * sc * (shot.minD ?? 1) - tmp.distanceTo(tmp2); if (need > worst) worst = need; }
        // a face near the middle of the frame always shows the whole head and some shoulders (no hair cut off)
        a.bones.Head.getWorldPosition(tmp2); tmp2.y += 0.6 * sc; const dh = tmp.distanceTo(tmp2); const vA = tmp2.clone().sub(tmp).normalize(), vL = look.clone().sub(tmp).normalize();
        const c0 = Math.cos(cam.fov * PI / 180 * 0.55), c1 = Math.cos(cam.fov * PI / 180 * 0.3), w = Math.min(1, Math.max(0, (vA.dot(vL) - c0) / (c1 - c0)));
        if (w > 0) { const need = w * ((shot.frameH ?? 5.2) * sc / (2 * Math.tan(cam.fov * PI / 360)) - dh); if (need > worst) worst = need; } }
      if (worst <= 0.01) break; tmp2.copy(tmp).sub(look); if (tmp2.lengthSq() < 1e-6) tmp2.set(0, 0, 1); tmp.addScaledVector(tmp2.normalize(), Math.min(1.0, worst + 0.02)); }
    // crowd extras never block the lens: hide any extra right next to the camera or standing in the line of sight
    const hid = [];
    if (shot.minD !== 0) { const dir = look.clone().sub(tmp), dl = dir.length(); dir.normalize();
      for (const [key, a] of Object.entries(actors)) { if (!key.startsWith('x') || !a.root.visible) continue; a.bones.Torso.getWorldPosition(tmp2); tmp2.y += 1;
        const rel = tmp2.clone().sub(tmp), along = rel.dot(dir), lat = rel.addScaledVector(dir, -along).length();
        if (tmp.distanceTo(tmp2) < 5 || (along > 0 && along < Math.min(dl - 1.5, 9) && lat < 1.8)) { if (!plan) a.root.visible = false; hid.push(key); } } }
    if (probe) return { base: base.toArray(), look: look.toArray(), d: tmp.distanceTo(base), hid, fov: cam.fov, fly: !!S.fast };
    if (plan) {   // steady camera: smooth push-back envelope, smoothed bone-tied cameras, extras hidden for the whole shot
      if (plan.base) base.fromArray(plan.base(lt)); if (plan.look) look.fromArray(plan.look(lt));
      tmp2.copy(base).sub(look); if (tmp2.lengthSq() < 1e-6) tmp2.set(0, 0, 1);
      tmp.copy(base).addScaledVector(tmp2.normalize(), plan.push(lt));
      for (const key of plan.hide) if (actors[key]) actors[key].root.visible = false; }
    const shk = (S.shake || 0) * (shot.shakeCam ?? 0.35);
    if (shk > 0) { tmp.x += Math.sin(t * 61) * shk; tmp.y += Math.cos(t * 53) * shk * 0.7; look.x += Math.sin(t * 47) * shk * 0.6; }
    camera.position.copy(tmp); camera.up.set(0, 1, 0); camera.lookAt(look);
    if (shot.roll) camera.rotateZ(typeof shot.roll === 'number' ? shot.roll : lerp(shot.roll[0], shot.roll[1], ease.io(ramp(lt, 0, shot.to - shot.from))));
    camera.fov = cam.fov; camera.near = shot.near ?? Math.min(2.5, Math.max(0.05, tmp.distanceTo(look) * 0.03)); camera.far = shot.far ?? 4000;
    { const co = typeof window !== 'undefined' && window.__camOverride; if (co) { camera.position.set(...co.pos); camera.lookAt(...co.look); camera.fov = co.fov || camera.fov; } }
    camera.updateProjectionMatrix();
    world.update(t, S, camera);

    // ---- lights ----
    const L_ = STORY.LIGHT[S.sky] || STORY.LIGHT.night, X0 = SETX[S.set];
    hemi.intensity = L_.hemi * (shot.hemi ?? 1); hemi.color.set(L_.hc); hemi.groundColor.set(L_.hg);
    scene.environmentIntensity = L_.env * (shot.env ?? 1); 
    const fv = v => typeof v === 'function' ? v(lt) : v;
    bloom.strength = (fv(shot.bloom) ?? 0.5) * 0.5;
    bloom.threshold = shot.bloomT ?? L_.bt;
    renderer.toneMappingExposure = fv(shot.exposure) ?? L_.ex;
    scene.fog = fogs[S.sky] || (fogs[S.sky] = new THREE.FogExp2(L_.fog[0], L_.fog[1]));
    const focusKey = shot.focus === undefined ? (shot.actors.hero ? 'hero' : Object.keys(shot.actors)[0]) : shot.focus;
    if (Array.isArray(focusKey)) tmp.set(focusKey[0] + X0, focusKey[1], focusKey[2]);
    else if (focusKey && actors[focusKey] && defs[focusKey]) actors[focusKey].bones.Head.getWorldPosition(tmp); else tmp.copy(look);
    keyL.position.copy(tmp).add(v3(0, 2.5, 0).add(camera.position.clone().sub(tmp).normalize().multiplyScalar(3)));
    keyL.intensity = shot.key ?? L_.key;
    keyL.color.set(L_.kc);
    // the sun: shadow box fixed per shot (snapped to a grid) so shadows never crawl
    { const c = shot.shadow ? sunAt.set(shot.shadow[0] + X0, 0, shot.shadow[1]) : (sunShot !== shot ? sunAt.copy(tmp).setY(0).multiplyScalar(0.25).round().multiplyScalar(4) : sunAt); sunShot = shot; const r = shot.shadowR ?? 26, d = shot.sunD || L_.sunD;
      if (sun.shadow.camera.right !== r) { Object.assign(sun.shadow.camera, { left: -r, right: r, top: r, bottom: -r, near: 1, far: 160 }); sun.shadow.camera.updateProjectionMatrix(); }
      sun.target.position.copy(c); sun.position.copy(c).add(v3(...d).normalize().multiplyScalar(80)); sun.color.set(L_.sunC); sun.intensity = L_.sun * (shot.sun ?? 1); sun.visible = S.set !== 'void' && S.set !== 'room' && S.set !== 'hall';
      rim.target.position.copy(c); rim.position.copy(c).add(tmp2.copy(tmp).sub(camera.position).setY(0).normalize().multiplyScalar(30)).add(v3(0, 18, 0)); rim.color.set(L_.rimC); rim.intensity = L_.rim; }
    bokeh.enabled = shot.aperture !== 0;
    bokeh.uniforms.focus.value = camera.position.distanceTo(tmp);
    bokeh.uniforms.aperture.value = shot.aperture ?? 0.0006;
    gtao.enabled = shot.gtao === true;

    // ---- grade ----
    grade.uniforms.flash.value = S.flash || 0; grade.uniforms.flashCol.value.set(S.flashCol || '#ffffff');
    grade.uniforms.fade.value = S.fade || 0;
    grade.uniforms.tint.value.setRGB(...(S.tint || [1, 1, 1]));
    grade.uniforms.sat.value = S.sat ?? 1.12;
    grade.uniforms.amount.value = S.vignette ?? 0.42; grade.uniforms.time.value = t;

    // glow sprites right in front of the lens fade out instead of filling the frame
    const faded = []; for (const sp of glowSprites) { if (!sp.visible) continue; sp.getWorldPosition(tmp2); const d = tmp2.distanceTo(camera.position), sc = sp.getWorldScale(wsTmp).x;
      if (d < sc * 1.5) { faded.push([sp, sp.material.opacity]); sp.material.opacity *= Math.max(0, d / (sc * 1.5)) ** 2; } }
    composer.render();
    for (const [sp, o] of faded) sp.material.opacity = o;
    const gl = renderer.getContext(); gl.finish();
    // motion-blur subframes after the first go through a scratch canvas and are blended into the running average
    const C2 = alpha === 1 ? out : (scratch.width !== outCanvas.width || scratch.height !== outCanvas.height ? (scratch.width = outCanvas.width, scratch.height = outCanvas.height, sctx) : sctx);
    for (let k = 0; k < 4; k++) {
      C2.globalAlpha = 1; C2.fillStyle = '#000'; C2.fillRect(0, 0, outCanvas.width, outCanvas.height); C2.drawImage(glCanvas, 0, 0, outCanvas.width, outCanvas.height);
      const W = outCanvas.width, H = outCanvas.height; let sum = 0;
      for (const [fx_, fy] of [[0.5, 0.2], [0.2, 0.8], [0.8, 0.5], [0.5, 0.95]]) { const p = C2.getImageData(Math.floor(W * fx_), Math.floor(H * fy), 1, 1).data; sum += p[0] + p[1] + p[2]; }
      if (sum > 0) break;
      gl.finish(); composer.render(); gl.finish();
    }
    if (C2 !== out) { out.globalAlpha = alpha; out.drawImage(scratch, 0, 0); out.globalAlpha = 1; }
    if (captions) { drawAge(t); drawCaption(t); }
    out.getImageData(0, 0, 1, 1);   // sync point: the frame is complete before the recorder takes it
  }

  // a frame = 1 render, or 3-5 subframes over half a frame interval (180 degree shutter) where the picture moves fast;
  // subframes never cross a cut, and captions are drawn once on top
  const scratch = document.createElement('canvas'), sctx = scratch.getContext('2d');
  function renderAt(t, { captions = true } = {}) {
    const shot = shotAt(t), plan = shot.steady === false ? null : camPlan(shot);
    const n = plan ? plan.blur(t - shot.from) : (typeof shot.blur === 'number' ? shot.blur : 1);
    if (n <= 1) return drawAt(t, { captions });
    for (let k = 0; k < n; k++) {
      const tk = Math.min(shot.to - 1e-4, Math.max(shot.from, t + (k / (n - 1) - 0.5) * 0.5 / 60));
      drawAt(tk, { captions: false, alpha: 1 / (k + 1) }); }
    if (captions) { drawAge(t); drawCaption(t); }
    out.getImageData(0, 0, 1, 1);
  }
  const blurAt = t => { const shot = shotAt(t); return shot.steady === false ? 1 : camPlan(shot).blur(t - shot.from); };

  return { renderAt, blurAt, setSize, duration: STORY.DURATION, renderer, dbg: { scene, camera, world, fx, actors, extras, bloom, bokeh, gtao, renderer, grade, THREE } };
}
