// Renderer for "In This Town, Presents Open YOU". The world (world.js) and props/effects (fx.js) are built once; renderAt(t) is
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
import { ease, clamp01, ramp, lerp, bump, v3, rnd } from './util.js';
import { buildWorld } from './world.js';
import { buildFx } from './fx.js';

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

// townspeople (crowds, people around the tables, big toys): model, jacket colour, hair colour, skin, size
export const EXTRAS = [
  ['townie', '#c83a4a', '#3a2414', '#e0b090', 1.0], ['townie2', '#2f8ac0', '#a04a20', '#f0c8a0', 0.96], ['townie', '#e0a020', '#1a1410', '#8a5a3a', 1.03], ['townie2', '#8a4ab8', '#1a1418', '#c89070', 0.97],
  ['townie', '#2a9a6a', '#d8b060', '#f0c8a0', 0.8], ['townie2', '#e86a9a', '#6a2a14', '#e8b890', 0.78], ['townie', '#3a5ac8', '#6a3a1c', '#c89878', 1.0], ['townie2', '#c85a2a', '#e8d0a0', '#f0d0b0', 0.98],
  ['townie', '#6a7a8a', '#b8b0a8', '#e8c0a0', 1.0], ['townie2', '#1a8a90', '#101010', '#6a4028', 0.95], ['townie', '#a83a8a', '#8a2a1a', '#f0c8a8', 0.82], ['townie2', '#d8c040', '#3a2a1a', '#d0a080', 0.8],
];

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

  // ---------------- assets ----------------
  const loader = new GLTFLoader();
  const files = ['sam', 'milo', 'giftmaker', 'giftboy', 'gmhead', 'mailman', 'teacher', 'baker', 'townie', 'townie2', 'giftwall'];
  const loaded = {}; let done = 0; const total = files.length + 1;
  const texP = loadTextureSets(Object.keys(KINDS), renderer.capabilities.getMaxAnisotropy()).then(t => { onProgress(++done / total); return t; });
  await Promise.all(files.map(f => new Promise((res, rej) => loader.load(`./${f}.json`, g => { loaded[f] = g; onProgress(++done / total); res(); }, undefined, rej))));
  const TEX = await texP;

  function dress(m, face, pl, ed) {
    const name = m.name || '', kind = name.split('_')[0], tk = kindFor(name);
    if (tk) { const t = TEX[tk]; m.map = t.map; m.normalMap = t.normalMap; m.roughnessMap = t.roughnessMap; m.normalScale.setScalar(KINDS[tk].normal); m.roughness = 1; m.metalness = 0; if (KINDS[tk].colored) m.color.set('#ffffff'); }
    if (kind === 'skin') { m.roughness = 0.6; m.metalness = 0; }
    if (kind === 'hair') { m.roughness = 0.4; m.metalness = 0; }
    if (kind === 'metal') { m.metalness = 1; m.roughness = 0.3; }
    if (kind === 'plastic') { m.roughness = 0.35; m.metalness = 0; }
    if (kind === 'glow') { m.emissive = m.color.clone(); m.emissiveIntensity = 2.2; }
    if (name === 'face' && face) {
      m.map = face.texture; m.transparent = true; m.alphaTest = 0.4; m.color.set('#ffffff');
      m.emissiveMap = face.glow; m.emissive.set('#ffffff'); m.emissiveIntensity = 3;
      m.polygonOffset = true; m.polygonOffsetFactor = -2; m.roughness = 0.6; m.metalness = 0;
    }
    // the "turned to plastic" look: glossy flat toy colour up to a height of the body (uPl, in studs), with a glowing edge
    m.onBeforeCompile = sh => { sh.uniforms.uPl = pl; sh.uniforms.uEdge = ed;
      sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying float vBindY;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvBindY = position.y;');
      sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nvarying float vBindY; uniform float uPl, uEdge;')
        .replace('#include <map_fragment>', '#include <map_fragment>\nfloat plK = smoothstep(uPl + 0.04, uPl - 0.04, vBindY);' + (name === 'face' ? '' : '\ndiffuseColor.rgb = mix(diffuseColor.rgb, diffuse * 1.12 + 0.015, plK * 0.9);'))
        .replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\nroughnessFactor = mix(roughnessFactor, 0.13, plK);')
        .replace('#include <normal_fragment_maps>', '#include <normal_fragment_maps>\nnormal = normalize(mix(normal, nonPerturbedNormal, plK));')
        .replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\ntotalEmissiveRadiance += vec3(1.0, 0.75, 0.35) * uEdge * (smoothstep(uPl - 0.4, uPl, vBindY) - smoothstep(uPl, uPl + 0.05, vBindY)) * 1.6;'); };
    m.customProgramCacheKey = () => 'plastic' + (name === 'face');
    m.needsUpdate = true;
  }
  function prep(root, face, pl, ed) {
    const mats = {};
    root.traverse(o => {
      if (!o.isMesh) return;
      o.material = o.material.clone(); dress(o.material, face, pl, ed); mats[o.material.name] = o.material;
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
  const fx = buildFx({ scene, world, tm, std, glowTex });
  const wsTmp = new THREE.Vector3(); const glowSprites = []; scene.traverse(o => { if (o.isSprite && o.material.blending === THREE.AdditiveBlending) glowSprites.push(o); });
  // glow points never grow past ~6% of the frame height (a spark next to the lens used to white out the whole frame)
  scene.traverse(o => { if (o.isPoints && o.material && o.material.sizeAttenuation !== false) { o.material.onBeforeCompile = sh => {
    sh.vertexShader = sh.vertexShader.replace('#include <fog_vertex>', 'gl_PointSize = min(gl_PointSize, scale * 0.12);\n#include <fog_vertex>'); }; o.material.needsUpdate = true; } });

  // ---------------- actors ----------------
  const actors = {};
  function addActor(key, src, faceOpts) {
    const root = SkeletonUtils.clone(src), face = new Face(faceOpts);
    const pl = { value: -1 }, ed = { value: 0 }; const mats = prep(root, face, pl, ed); scene.add(root);
    const bones = {}; root.traverse(o => { if (o.isBone) bones[o.name] = o; });
    const rest = {}; for (const [n, b] of Object.entries(bones)) rest[n] = { q: b.quaternion.clone(), p: b.position.clone() };
    actors[key] = { root, bones, rest, face, mats, pl, ed };
    return actors[key];
  }
  addActor('hero', loaded.sam.scene, {});
  addActor('milo', loaded.milo.scene, {});
  addActor('gm', loaded.giftmaker.scene, {});
  addActor('boy', loaded.giftboy.scene, {});
  addActor('mail', loaded.mailman.scene, { moustache: true });
  addActor('teacher', loaded.teacher.scene, { lashes: true });
  addActor('baker', loaded.baker.scene, { moustache: true });
  const extras = EXTRAS.map(([m, robe, hair, skin, s], i) => {
    const a = addActor('x' + i, loaded[m].scene, { lashes: m === 'townie2' });
    for (const [n, mt] of Object.entries(a.mats)) {
      if (n.startsWith('knit_robe')) mt.color.set(robe).multiplyScalar(n.endsWith('dark') ? 0.6 : 1);
      if (hair && n.startsWith('hair')) mt.color.set(hair); if (n === 'skin') mt.color.set(skin); }
    a.size = s; return a;
  });
  // the Gift Maker's sculpted head: skull + puppet jaw + veined glowing eyes + hair, on his Head bone
  const GM = { eyes: [] };
  { const H = new THREE.Group(); actors.gm.bones.Head.add(H); H.position.set(0, 1.04, 0.16); H.rotation.x = -0.3; H.scale.setScalar(1.06); GM.head = H;
    const src = loaded.gmhead.scene; src.updateMatrixWorld(true); const get = n => src.getObjectByName(n);
    const por = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.42, metalness: 0, envMapIntensity: 1.1 });
    GM.crackU = { value: 0 };
    por.onBeforeCompile = sh => { sh.uniforms.uCr = GM.crackU;
      sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vLP;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvLP = position;');
      sh.fragmentShader = sh.fragmentShader.replace('#include <common>', `#include <common>
varying vec3 vLP; uniform float uCr; vec3 cH(vec3 p){ return fract(sin(vec3(dot(p,vec3(127.1,311.7,74.7)),dot(p,vec3(269.5,183.3,246.1)),dot(p,vec3(113.5,271.9,124.6))))*43758.5453); }
float cE(vec3 x){ vec3 n = floor(x), f = fract(x); float a = 8.0, b = 8.0; for (int k = -1; k <= 1; k++) for (int j = -1; j <= 1; j++) for (int i = -1; i <= 1; i++) { vec3 g = vec3(float(i), float(j), float(k)); vec3 r = g + cH(n + g) - f; float d = dot(r, r); if (d < a) { b = a; a = d; } else if (d < b) b = d; } return sqrt(b) - sqrt(a); }`)
        .replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>
if (uCr > 0.0) { float e = cE(vLP * 3.2), r = length(vLP - vec3(0.12, 0.35, 0.7)); float on = smoothstep(uCr * 1.9 + 0.02, uCr * 1.9 - 0.12, r); float ln = 1.0 - smoothstep(0.02, 0.05, e); diffuseColor.rgb *= 1.0 - on * ln * 0.95; totalEmissiveRadiance += vec3(1.0, 0.72, 0.3) * on * (1.0 - smoothstep(0.0, 0.03, e)) * 2.2 * uCr; }`); };
    for (const n of ['skull', 'jaw', 'hair']) { const o = get(n).clone(); if (n !== 'hair') { const ix = o.geometry.index.array; for (let k = 0; k < ix.length; k += 3) { const q = ix[k]; ix[k] = ix[k + 1]; ix[k + 1] = q; } o.geometry.computeVertexNormals();
      // the painted parts are rosy puppet paint, not raw red
      const c = o.geometry.attributes.color, m = c.normalized ? (c.array instanceof Uint8Array ? 255 : 65535) : 1; for (let k = 0; k < c.count; k++) { const j = k * c.itemSize, r = c.array[j], g = c.array[j + 1], b = c.array[j + 2], w = clamp01((r - 1.5 * Math.max(g, b)) / (r + 1e-6) * 3); c.array[j] = lerp(r, r * 0.8, w); c.array[j + 1] = lerp(g, Math.max(g, r * 0.16), w); c.array[j + 2] = lerp(b, Math.max(b, r * 0.42), w); } } o.material = n === 'hair' ? new THREE.MeshStandardMaterial({ color: '#cfc6d8', roughness: 0.5, side: THREE.DoubleSide }) : por; o.castShadow = o.receiveShadow = true; o.frustumCulled = false; if (n === 'jaw') { const J = new THREE.Group(); J.position.set(0, -0.34, -0.1); o.position.set(0, 0.34, 0.1); J.add(o); H.add(J); GM.jaw = J; } else H.add(o); }
    { const c = new THREE.Mesh(new THREE.SphereGeometry(0.5, 20, 14), new THREE.MeshStandardMaterial({ color: '#1a0208', roughness: 0.9 })); c.scale.set(0.95, 0.8, 0.8); c.position.set(0, -0.42, 0.02); H.add(c); const n = new THREE.Mesh(new THREE.CylinderGeometry(0.34, 0.5, 1.1, 18), por.clone()); n.material.vertexColors = false; n.material.color.set('#4a2a5a'); n.position.set(0, -0.95, -0.2); H.add(n); }
    const irisT = new THREE.CanvasTexture((() => { const c = document.createElement('canvas'); c.width = 512; c.height = 256; const g = c.getContext('2d'); g.fillStyle = '#e8c88a'; g.fillRect(0, 0, 512, 256); g.strokeStyle = 'rgba(190,20,30,0.7)'; for (let k = 0; k < 40; k++) { const a = k * 0.157; g.lineWidth = 1.5; g.beginPath(); let x = 128 + Math.cos(a) * 110, y = 128 + Math.sin(a) * 110; g.moveTo(x, y); for (let j = 0; j < 5; j++) { x += (128 - x) * 0.13 + Math.sin(k * 7 + j * 3) * 5; y += (128 - y) * 0.13 + Math.cos(k * 5 + j * 4) * 5; g.lineTo(x, y); } g.stroke(); }
      const gr = g.createRadialGradient(128, 128, 6, 128, 128, 46); gr.addColorStop(0, '#ffd040'); gr.addColorStop(0.45, '#ff3a10'); gr.addColorStop(1, '#8a0408'); g.fillStyle = gr; g.beginPath(); g.arc(128, 128, 58, 0, 7); g.fill(); g.strokeStyle = 'rgba(90,0,0,0.6)'; for (let k = 0; k < 40; k++) { g.beginPath(); g.moveTo(128 + Math.cos(k * 0.157) * 18, 128 + Math.sin(k * 0.157) * 18); g.lineTo(128 + Math.cos(k * 0.157) * 44, 128 + Math.sin(k * 0.157) * 44); g.stroke(); } g.fillStyle = '#080204'; g.beginPath(); g.ellipse(128, 128, 9, 25, 0, 0, 7); g.fill(); g.fillStyle = '#fff'; g.beginPath(); g.arc(114, 108, 7, 0, 7); g.fill(); return c; })()); irisT.colorSpace = THREE.SRGBColorSpace;
    const em = new THREE.MeshStandardMaterial({ map: irisT, emissiveMap: irisT, emissive: '#ffffff', emissiveIntensity: 0.3, roughness: 0.12, envMapIntensity: 0.5 }); GM.eyeM = em;
    for (const s of [-1, 1]) { const o = new THREE.Mesh(new THREE.SphereGeometry(0.15, 32, 24), em); o.position.set(s * 0.285, 0.1, 0.565); H.add(o); GM.eyes.push(o);
      // heavy slanted lids: the villain's angry almond eyes; they lift when he softens
      const L2 = new THREE.Group(); L2.position.copy(o.position); H.add(L2); L2.rotation.z = s * 0.42; const lm = new THREE.MeshStandardMaterial({ color: '#c4b0ae', roughness: 0.4, side: THREE.DoubleSide }); const cap = new THREE.SphereGeometry(0.164, 28, 12, 0, PI * 2, 0, PI * 0.5);
      const u = new THREE.Mesh(cap, lm), d = new THREE.Mesh(cap, lm); d.scale.y = -1; L2.add(u, d); for (const q of [u, d]) { q.castShadow = false; q.frustumCulled = false; } (GM.lids ||= []).push([u, d, L2, s]); } }

  // the detailed wall behind Sam in the shelf hall (blender/build_interior.py kit): carved door, panels, bookshelves, sconces
  { const wall = loaded.giftwall.scene; prep(wall, null, { value: -1 }, { value: 0 }); wall.scale.setScalar(2.3); wall.rotation.y = PI; wall.position.set(6000, 0, 27); world.SETS.shelf.add(wall);
    const l = new THREE.PointLight('#ffc890', 420, 60, 1.6); l.position.set(6000, 15, 27); world.SETS.shelf.add(l); }

  // things worn or held: def.scarf, def.key (wind-up key in the back), def.hold / def.holdL (a prop from fx.props in a hand)
  const props = {}, ATT = { scarf: ['Torso', [0, 2.06, 0]], key: ['Torso', [0, 1.1, -0.5]] };
  const qP = new THREE.Quaternion(), qR = new THREE.Quaternion(), yAx = new THREE.Vector3(0, 1, 0);      // things in a hand hang straight down
  function showProps(key, d, lt) {
    const a = actors[key], on = v => typeof v === 'function' ? v(lt) : v, list = [];
    if (d) { for (const k of ['scarf', 'key']) if (on(d[k])) list.push([k, ...ATT[k]]); const h = on(d.hold), hl = on(d.holdL); if (h) list.push([h, 'RightArm', [0, -1.6, 0.05]]); if (hl) list.push([hl, 'LeftArm', [0, -1.6, 0.05]]); }
    const P = props[key] || (props[key] = {}); const want = new Set(list.map(l => l[0] + l[1]));
    for (const [k, bone, p] of list) { const id = k + bone; if (!P[id]) { P[id] = fx.props[k](); a.bones[bone].add(P[id]); } P[id].position.set(...p); if (bone.endsWith('Arm')) { a.bones[bone].getWorldQuaternion(qP); P[id].quaternion.copy(qP.invert()).multiply(qR.setFromAxisAngle(yAx, a.root.rotation.y)); } if (P[id].userData.spin) P[id].userData.spin.rotation.z = (d.spin ?? 5) * lt; }
    for (const [id, o] of Object.entries(P)) o.visible = want.has(id);
    a.pl.value = d ? (on(d.plastic) ?? -1) : -1; a.ed.value = d ? (on(d.edge) ?? 0) : 0;
  }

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

  function rootPos(def, lt) {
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
    const br = Math.sin(t * (def.breath || 2.4) + (def.idx || 0) * 1.7) * (def.breathAmp || 0.025);
    pose.Torso[0] += br * 0.4; pose.LeftArm[2] += br; pose.RightArm[2] -= br;
    for (const n of BONES) a.bones[n].quaternion.copy(a.rest[n].q).multiply(q.setFromEuler(e.set(...pose[n], 'YXZ')));
    const r = a.bones.Root;
    r.quaternion.copy(a.rest.Root.q).multiply(qy.setFromAxisAngle(up, pose.rotY)).multiply(q.setFromEuler(e.set(pose.rotX, 0, pose.rotZ, 'YXZ')));
    r.position.copy(a.rest.Root.p); r.position.x += pose.x; r.position.y += pose.y; r.position.z += pose.z;
    a.root.rotation.set(0, rotOf(def, t), 0);
    if (a.face) a.face.set(def.faces.reduce((f, [ft, n]) => (t >= ft ? n : f), def.faces[0][1]));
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
    const Wd = outCanvas.width, size = Math.round(Wd * 0.1 * sc);
    out.save();
    out.font = `800 ${size}px Poppins, "Arial Black", sans-serif`;
    out.textAlign = 'center'; out.textBaseline = 'middle'; out.lineJoin = 'round';
    const x = Wd / 2, y = outCanvas.height * 0.665;
    out.shadowColor = 'rgba(0,0,0,0.55)'; out.shadowBlur = size * 0.18; out.shadowOffsetY = size * 0.05;
    out.lineWidth = size * 0.2; out.strokeStyle = c.villain ? '#1a0626' : '#000'; out.strokeText(c.text, x, y);
    out.shadowColor = 'transparent'; out.fillStyle = c.color || (c.villain ? '#d8a8ff' : '#fff'); out.fillText(c.text, x, y);
    out.restore();
  }

  // ---------------- the state of the world at time t ----------------
  const shotAt = t => STORY.SHOTS.find(s => t >= s.from && t < s.to) || STORY.SHOTS[STORY.SHOTS.length - 1];
  function state(t, shot, lt) {
    const S = STORY.baseState(t);
    S.set = shot.set || S.set || 'class';
    if (shot.S) shot.S(S, t, lt);
    return S;
  }

  const qTmp = new THREE.Quaternion(), eTmp = new THREE.Euler();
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

  function drawAt(t, { captions = true, probe = false, alpha = 1 } = {}) {
    const shot = shotAt(t);
    const plan = probe || shot.steady === false ? null : camPlan(shot);   // probes first: they move the actors around
    const lt = t - shot.from;
    const S = state(t, shot, lt);
    // ---- actors ----
    const defs = { ...shot.actors };
    const ex = shot.extras ? shot.extras(t, lt, S) : [];
    extras.forEach((a, i) => { if (ex[i]) defs['x' + i] = { idx: i, ...ex[i] }; });
    for (const [key, a] of Object.entries(actors)) {
      const def = defs[key];
      a.root.visible = !!def;
      if (!def) { showProps(key, null, lt); continue; }
      const p = rootPos(def, lt);
      a.root.position.set(...p); a.root.scale.setScalar((def.scaleF ? def.scaleF(lt) : (def.scale || 1)) * (a.size || 1));
      poseActor(a, def, lt);
      if (def.shudder) { a.root.position.x += Math.sin(t * 47) * def.shudder; }
      a.root.updateMatrixWorld(true);
      showProps(key, def, lt);
    }
    scene.updateMatrixWorld(true);
    if (shot.after) shot.after(S, t, lt, { actors, fx, world });
    fx.update(t, S, { actors });
    { GM.head.visible = !S.noHead; { let u = GM.crackU; u.value = S.cracks ?? 0; } const f = S.gm || {}; GM.jaw.rotation.x = (f.jaw ?? 0) * 0.42; const e = f.look || [0, 0]; for (const o of GM.eyes) o.rotation.set(-e[1], e[0], 0); GM.eyeM.emissiveIntensity = 0.12 + (f.eyes ?? 0.8) * 0.33; const sf = f.soft ?? 0; for (const [u, d, g, s] of GM.lids) { u.rotation.x = -lerp(0.2, 0.75, sf); d.rotation.x = lerp(0.42, 0.55, sf); g.rotation.z = s * lerp(0.42, -0.3, sf); } }
    if (shot.after2) shot.after2(S, t, lt, { actors, fx, world, props });

    // ---- camera ----
    const cam = camAt(shot, lt);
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
    { const dir = look.clone().sub(tmp), dl = dir.length(); dir.normalize();
      for (const [key, a] of Object.entries(actors)) { if (!key.startsWith('x') || !a.root.visible) continue; a.bones.Torso.getWorldPosition(tmp2); tmp2.y += 1;
        const rel = tmp2.clone().sub(tmp), along = rel.dot(dir), lat = rel.addScaledVector(dir, -along).length();
        if (tmp.distanceTo(tmp2) < 5 || (along > 0 && along < Math.min(dl - 1.5, 9) && lat < 1.8)) { if (!plan) a.root.visible = false; hid.push(key); } } }
    if (probe) return { base: base.toArray(), look: look.toArray(), d: tmp.distanceTo(base), hid, fov: cam.fov, fly: !!(S.fly && S.fly.k > 0 && S.fly.k < 1) };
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
    const set = S.set, mo = S.day ?? 0;
    const L_ = {
      town: { hemi: lerp(0.62, 1.25, mo), hc: mo > 0.5 ? '#dce8ff' : '#8a9ae8', hg: mo > 0.5 ? '#b0b8d0' : '#4a4a78', env: lerp(0.22, 0.4, mo), bg: '#000000', bt: lerp(1.9, 2.6, mo), ex: lerp(1.12, 0.92, mo), fog: new THREE.Fog(mo > 0.5 ? '#c8d8f0' : '#1c1c48', 90, 900), key: 9, kc: '#ffe8d0' },
      tunnel: { hemi: 1.0, hc: '#fff0e0', hg: '#8a4a5a', env: 0.4, bg: '#200810', bt: 2.2, ex: 1.05, fog: new THREE.Fog('#3a0c1c', 20, 120), key: 9, kc: '#ffe8d0' },
      factory: { hemi: 0.95, hc: '#ffd8b8', hg: '#5a2a3a', env: 0.34, bg: '#1a0a14', bt: 2.1, ex: 1.08, fog: new THREE.Fog('#3a1a2c', 70, 330), key: 9, kc: '#ffe4c8' },
      shelf: { hemi: 0.62 * (S.dim ?? 1), hc: '#c8a8e8', hg: '#3a1a2a', env: 0.3, bg: '#10060e', bt: 2.0, ex: 1.1, fog: new THREE.Fog('#1c0c20', 50, 190), key: 9, kc: '#ffe0c8' },
      home: { hemi: 0.75, hc: '#ffe8d0', hg: '#6a3a2a', env: 0.32, bg: '#100808', bt: 2.0, ex: 0.95, fog: null, key: 7, kc: '#ffe4c8' },
    }[set] || {};
    hemi.intensity = L_.hemi * (shot.hemi ?? 1); hemi.color.set(L_.hc); hemi.groundColor.set(L_.hg);
    scene.environmentIntensity = L_.env * (shot.env ?? 1); scene.background.set(L_.bg);
    const fv = v => typeof v === 'function' ? v(lt) : v;
    bloom.strength = (fv(shot.bloom) ?? 0.5) * 0.5;
    bloom.threshold = shot.bloomT ?? L_.bt;
    renderer.toneMappingExposure = fv(shot.exposure) ?? L_.ex;
    scene.fog = L_.fog;
    const focusKey = shot.focus === undefined ? (shot.actors.hero ? 'hero' : Object.keys(shot.actors)[0]) : shot.focus;
    if (Array.isArray(focusKey)) tmp.set(...focusKey);
    else if (focusKey && actors[focusKey] && defs[focusKey]) actors[focusKey].bones.Head.getWorldPosition(tmp); else tmp.copy(look);
    keyL.position.copy(tmp).add(v3(0, 2.5, 0).add(camera.position.clone().sub(tmp).normalize().multiplyScalar(3)));
    keyL.intensity = shot.key ?? L_.key;
    keyL.color.set(L_.kc);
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
    if (captions) drawCaption(t);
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
    if (captions) drawCaption(t);
    out.getImageData(0, 0, 1, 1);
  }
  const blurAt = t => { const shot = shotAt(t); return shot.steady === false ? 1 : camPlan(shot).blur(t - shot.from); };

  return { renderAt, blurAt, setSize, duration: STORY.DURATION, renderer, dbg: { scene, camera, world, fx, actors, extras, bloom, bokeh, gtao, renderer, grade, THREE } };
}
