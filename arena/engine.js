// Renderer for "My Village Is a Battle ARENA" (the anti-glitch engine of last-bus). The world (world.js) and props/effects (fx.js) are built once; renderAt(t) is
// deterministic: every effect is computed from t, never from the previous frame.
// Post chain and GPU guards are the lighthouse film's (NaN/firefly sanitize, GPU wait + retry on the frame copy).
import * as THREE from 'three';
import { wear, realLight, streetGround, litter } from './look.js';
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
import * as STORY0 from './story.js';
let STORY = STORY0;
import { ease, clamp01, ramp, lerp, v3, hash, SETX } from './util.js';
import { buildWorld } from './world.js';
import { buildFx } from './fx.js';

const BONES = ['Torso', 'Head', 'LeftArm', 'RightArm', 'LeftLeg', 'RightLeg'];
const ROOT = ['x', 'y', 'z', 'rotY', 'rotZ', 'rotX'];
const BT = STORY0.BEATS;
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
  renderer.shadowMap.enabled = true; renderer.localClippingEnabled = true;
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
  const NAMES = ['hero', 'rico', 'grandma', 'mom', 'nia', 'bo', 'twin', 'tim', 'zap', 'wyn', 'otto', 'post'], MODEL = { hero: 'milo', twin: 'bo' }, OUTFITS = Object.fromEntries(NAMES.map(n => [n, 'ar_' + (MODEL[n] || n)]));
  const files = [...new Set(Object.values(OUTFITS)), 'ar_folka', 'ar_folkb', 'ar_kid', 'ar_crowd', 'ar_emperor', 'ar_lion', 'ar_duck', 'ar_ducklite', 'ar_dragonhead'];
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
    if (kind === 'cloth') m.side = THREE.DoubleSide;                       // torn capes are single sheets
    if (kind === 'plastic') { m.roughness = 0.35; m.metalness = 0; }
    if (kind === 'glow') { m.emissive = m.color.clone(); m.color.set('#000000'); m.emissiveIntensity = 1.5; }
    if (name === 'face' && face) {
      m.map = face.texture; m.transparent = true; m.alphaTest = 0.4; m.color.set('#ffffff');
      m.emissiveMap = face.glow; m.emissive.set('#ffffff'); m.emissiveIntensity = 3;
      m.polygonOffset = true; m.polygonOffsetFactor = -2; m.roughness = 0.6; m.metalness = 0;
    }
    wear(m, name); m.needsUpdate = true;
  }
  // the winner's gold: it climbs over the body from the shoes (height in the rest pose, 0..6.4; below 0 = none)
  function gild(m, U, face) { const prev = m.onBeforeCompile, key = m.customProgramCacheKey?.() || ''; m.onBeforeCompile = (sh, r) => { prev?.call(m, sh, r); Object.assign(sh.uniforms, U); sh.vertexShader = 'varying vec3 vGp;\n' + sh.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\n vGp = position;');
      sh.fragmentShader = 'varying vec3 vGp; uniform float uGh, uGe, uGt;\n' + sh.fragmentShader.replace('#include <metalnessmap_fragment>', `#include <metalnessmap_fragment>
        float gEdge = uGh + .16 * sin(vGp.x * 5. + vGp.z * 4.) + .10 * sin(vGp.x * 13. - vGp.z * 9. + 2.), gOn = 1. - smoothstep(-.04, .04, vGp.y - gEdge); if (uGh < -.4) gOn = 0.;
        { float l = dot(diffuseColor.rgb, vec3(.3, .59, .11)); diffuseColor.rgb = mix(diffuseColor.rgb, vec3(1., .60, .13) * (${face ? '.10 + .75 * l' : '.62 + .55 * l'}), gOn); metalnessFactor = mix(metalnessFactor, ${face ? '.4' : '1.'}, gOn); roughnessFactor = mix(roughnessFactor, .30, gOn); }`)
        .replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>
        { totalEmissiveRadiance = mix(totalEmissiveRadiance, vec3(.13, .062, .006), gOn); if (uGh > -.4 && uGh < 6.6) totalEmissiveRadiance += vec3(2.6, 1.35, .25) * exp(-abs(vGp.y - gEdge) * 16.) * uGe; }`); }; m.customProgramCacheKey = () => key + 'gild' + (face ? 'f' : ''); }
  function prep(root, face) {
    const mats = {}, U = { uGh: { value: -1 }, uGe: { value: 1 }, uGt: { value: 0 } }; root.userData.gold = U;
    root.traverse(o => {
      if (!o.isMesh) return;
      o.material = o.material.clone(); dress(o.material, face); gild(o.material, U, o.material.name === 'face'); mats[o.material.name] = o.material;
      o.castShadow = o.material.name !== 'face'; o.receiveShadow = true;
      o.frustumCulled = !o.isSkinnedMesh;
    });
    return mats;
  }
  const tm = (kind, color, o = {}) => { const t = TEX[kind]; const m = new THREE.MeshStandardMaterial({ color, map: t.map, normalMap: t.normalMap, roughnessMap: t.roughnessMap, roughness: 1, ...o }); m.normalScale.setScalar(KINDS[kind].normal); return wear(m, 'set_' + kind); };
  const std = (color, o = {}) => new THREE.MeshStandardMaterial({ color, roughness: 0.7, ...o });
  const radTex = (stops) => { const c = document.createElement('canvas'); c.width = c.height = 128; const g = c.getContext('2d'); const gr = g.createRadialGradient(64, 64, 0, 64, 64, 64);
    stops.forEach(([o, col]) => gr.addColorStop(o, col)); g.fillStyle = gr; g.fillRect(0, 0, 128, 128); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t; };
  const glowTex = radTex([[0, 'rgba(255,255,255,1)'], [0.2, 'rgba(255,255,255,0.7)'], [0.5, 'rgba(255,255,255,0.15)'], [1, 'rgba(255,255,255,0)']]);
  const softTex = radTex([[0, 'rgba(255,255,255,0.85)'], [0.5, 'rgba(255,255,255,0.4)'], [1, 'rgba(255,255,255,0)']]);

  // ---------------- world + effects ----------------
  const world = buildWorld({ scene, tm, std, TEX, glowTex, softTex, loaded });
  const fx = buildFx({ scene, glowTex, softTex });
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
    root.updateMatrixWorld(true);
    actors[key] = { root, bones, rest, face, mats };
    return actors[key];
  }
  for (const [k, f] of Object.entries(OUTFITS)) addActor(k, loaded[f].scene, { moustache: { post: '#6a4a34' }[k], lashes: ['mom', 'nia', 'wyn', 'grandma'].includes(k) });
  const extras = [];                                                                          // the people of the town: two models, recoloured
  const recolor = (a, main, skin, hair) => { for (const [n, m] of Object.entries(a.mats)) { const c = n === 'skin' ? skin : n === 'hair_main' ? hair : main[n.replace(/^[a-z]+_/, '')]; if (c) { m.color.set(c); m.userData.c0 = m.color.clone(); } } };
  // xa-xd men and xe-xg women of the village, xh-xm six of the forty kids
  [['xa', 'ar_folka', {}, '#dca47c', '#5a3a2a'], ['xb', 'ar_folka', { 'a83a30': '#2f6a7a', '7a4a2c': '#4a5a3a' }, '#8a5a3c', '#1a1418'], ['xc', 'ar_folka', { 'a83a30': '#d0902c', '7a4a2c': '#5a3a4a' }, '#eab894', '#c88a3a'], ['xd', 'ar_folka', { 'e8d8b8': '#c8a070', 'a83a30': '#5a7a48' }, '#a8704c', '#3a2a24'],
    ['xe', 'ar_folkb', {}, '#eab894', '#8a4a2a'], ['xf', 'ar_folkb', { '3f6a8a': '#a84a3a', 'c8904a': '#e8d090' }, '#dca47c', '#2a1a1c'], ['xg', 'ar_folkb', { '3f6a8a': '#5a7a48', '6a3a4a': '#a86a2a' }, '#a8704c', '#1a1418'],
    ['xh', 'ar_kid', {}, '#e8b08a', '#5a3a26'], ['xi', 'ar_kid', { 'b8763c': '#4a7a8a' }, '#a8704c', '#1c1418'], ['xj', 'ar_kid', { 'b8763c': '#a84a3a' }, '#f2c8a4', '#e0a040'], ['xk', 'ar_kid', { 'b8763c': '#6a8a4a' }, '#8a5a3c', '#2a1c1a'], ['xl', 'ar_kid', { 'b8763c': '#7a5a8a' }, '#eab894', '#a83a24'], ['xm', 'ar_kid', { 'b8763c': '#d8a83c' }, '#dca47c', '#3a2a4a']]
    .forEach(([k, m, ...c]) => { addActor(k, loaded[m].scene, { lashes: m === 'ar_folkb' }); recolor(actors[k], ...c); extras.push(k); });
  recolor(actors.twin, { '3a6a8a': '#c8783a' }, '#f2c09c', '#a84a24');
  world.actors = actors;
  // afterimages: see-through copies of a runner, a few moments behind him
  const ghosts = {}; for (const w of ['hero', 'rico']) ghosts[w] = Array.from({ length: 5 }, (_, i) => { const root = SkeletonUtils.clone(loaded[OUTFITS[w]].scene), m = new THREE.MeshBasicMaterial({ color: w === 'hero' ? '#ffd88a' : '#ff9a3a', transparent: true, opacity: 0.3, depthWrite: false, blending: THREE.AdditiveBlending, fog: false }); root.traverse(o => { if (o.isMesh) { if (o.material.name === 'face') o.visible = false; o.material = m; o.castShadow = false; o.frustumCulled = false; } }); scene.add(root); root.visible = false;
    const bones = {}; root.traverse(o => { if (o.isBone) bones[o.name] = o; }); const rest = {}; for (const [n, b] of Object.entries(bones)) rest[n] = { q: b.quaternion.clone(), p: b.position.clone() }; return { root, bones, rest, m, i }; });
  // ---- things in hands: def.item = 'card' | 'scroll' | 'flower' ... (world.items), and the cup: def.cup = { sips, hand: 'R' | 'L' | 'both', up, tilt: [x, z], glow } ----
  function hold(a, o, hand, sc) { const b = a.bones[hand === 'L' ? 'LeftArm' : 'RightArm']; b.add(o); o.position.set(0, -1.72, 0.05); o.scale.setScalar(sc);
    o.quaternion.setFromRotationMatrix(new THREE.Matrix4().makeBasis(new THREE.Vector3(0, -1, 0), new THREE.Vector3(0, 0, 1), new THREE.Vector3(-1, 0, 0))); }
  function handAt(a, hand, down = 1.62) { const at = n => a.bones[n].localToWorld(new THREE.Vector3(0, -down, 0)); return hand === 'both' ? at('LeftArm').lerp(at('RightArm'), 0.5) : at(hand === 'L' ? 'LeftArm' : 'RightArm'); }
  const anchorOf = (k, bone, o) => actors[k].bones[bone].localToWorld(new THREE.Vector3(...(o || [0, 0, 0])));
  // grey 0..1: the colour drains out of a character
  const greyC = new THREE.Color();
  function drain(a, g) { if (a.greyNow === g) return; a.greyNow = g; for (const [n, m] of Object.entries(a.mats)) { if (n === 'face' || !m.userData.c0) continue; const c = m.userData.c0, l = (c.r * 0.3 + c.g * 0.59 + c.b * 0.11) * 0.75 + 0.05; m.color.copy(c).lerp(greyC.setRGB(l * 0.86, l * 0.97, l * 1.12), g); if (n.startsWith('glow')) m.emissiveIntensity = 1.5 * (1 - g); } }

  // black 0..1: funeral clothes; gold 0..1: a memory made of light
  const blackC = new THREE.Color('#1c1826'), goldC = new THREE.Color('#ffb63a');
  function tone(a, bk, gd) { const id = bk + '|' + gd; if (a.toneNow === id) return; a.toneNow = id; for (const [n, m] of Object.entries(a.mats)) { if (n === 'face' || !m.userData.c0) continue; const cl = !/^(skin|hair|streak|metal|gloss)/.test(n); m.color.copy(m.userData.c0); if (bk && cl) m.color.lerp(blackC, bk * 0.93); if (!n.startsWith('glow')) { m.emissive.copy(goldC).multiply(m.userData.c0.clone().lerp(goldC, 0.5)); m.emissiveIntensity = gd * 0.95; } } }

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
        c = clamp(c, vec3(0.0), vec3(64.0)); gl_FragColor = vec4(c * min(1.0, 9.0 / max(9.0, max(c.r, max(c.g, c.b)))), 1.0); }` });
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
    uniforms: { tDiffuse: { value: null }, amount: { value: 0.45 }, aspect: { value: width / height }, texel: { value: new THREE.Vector2(1 / width, 1 / height) }, sharpen: { value: 0.4 }, flash: { value: 0 }, fade: { value: 0 }, tint: { value: new THREE.Color(1, 1, 1) }, sat: { value: 1.12 }, flashCol: { value: new THREE.Color(1, 1, 1) }, time: { value: 0 }, gold: { value: 0 }, ink: { value: 0 }, inkA: { value: new THREE.Color('#12060a') }, inkB: { value: new THREE.Color('#fff4e0') } },
    vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.); }',
    fragmentShader: `uniform sampler2D tDiffuse; uniform float amount, aspect, sharpen, flash, fade, sat, time, gold, ink; uniform vec3 tint, flashCol, inkA, inkB; uniform vec2 texel; varying vec2 vUv;
      void main(){ vec2 uv = vUv;
        vec4 c = texture2D(tDiffuse, uv);
        vec3 blur = (texture2D(tDiffuse, uv + vec2(texel.x, 0.)).rgb + texture2D(tDiffuse, uv - vec2(texel.x, 0.)).rgb + texture2D(tDiffuse, uv + vec2(0., texel.y)).rgb + texture2D(tDiffuse, uv - vec2(0., texel.y)).rgb) * 0.25;
        c.rgb = clamp(c.rgb + (c.rgb - blur) * sharpen, 0., 1.);
        c.rgb = mix(c.rgb, c.rgb * c.rgb * (3. - 2. * c.rgb), 0.2);
        vec2 d = (vUv - 0.5) * vec2(aspect, 1.0) * 1.35;
        c.rgb *= mix(1.0 - amount, 1.0, (1. - smoothstep(0.25, 0.95, length(d))));
        c.rgb = mix(vec3(dot(c.rgb, vec3(0.299,0.587,0.114))), c.rgb, sat) * tint;
        { float l = dot(c.rgb, vec3(0.299,0.587,0.114)); float w = gold <= 0. ? 0. : smoothstep(0., .22, gold * 1.35 - length((vUv - vec2(.5, .42)) * vec2(aspect, 1.))); vec3 g = mix(vec3(.20,.07,.0), vec3(1.,.70,.16), smoothstep(0., .55, l)); g = mix(g, vec3(1.,.97,.78), smoothstep(.5, 1., l)); c.rgb = mix(c.rgb, g, w * .88); }
        if (ink > 0.) { float l = dot(c.rgb, vec3(0.299,0.587,0.114)); c.rgb = mix(c.rgb, mix(inkA, inkB, smoothstep(.30, .40, l)), ink); }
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
    const br = Math.sin(t * (def.breath || 2.4) + (def.idx || 0) * 1.7) * (def.breathAmp || 0.025);
    pose.Torso[0] += br * 0.4; pose.LeftArm[2] += br; pose.RightArm[2] -= br;
    for (const n of BONES) a.bones[n].quaternion.copy(a.rest[n].q).multiply(q.setFromEuler(e.set(...pose[n], 'YXZ')));
    const r = a.bones.Root;
    r.quaternion.copy(a.rest.Root.q).multiply(qy.setFromAxisAngle(up, pose.rotY)).multiply(q.setFromEuler(e.set(pose.rotX, 0, pose.rotZ, 'YXZ')));
    r.position.copy(a.rest.Root.p); r.position.x += pose.x; r.position.y += pose.y; r.position.z += pose.z;
    a.root.rotation.set(0, rotOf(def, t), 0);
    if (a.face) { const fv = v => typeof v === 'function' ? v(t) : v; a.face.set(def.faces.reduce((f, [ft, n]) => (t >= ft ? n : f), def.faces[0][1]), !!def.blink && ((t + (def.idx || 0) * 0.7 + 0.9) % 1.9) < 0.11, fv(def.eye) || null, fv(def.glow) || 0, !!fv(def.lid)); }
  }

  function camAt(shot, lt) {
    if (shot.camF) return shot.camF(lt, { actors, world });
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

  // the tier of a summoned beast: a huge word that slams in above the picture's middle
  const sc2 = document.createElement('canvas');
  const TRI = (() => { const N = 6, M = 10, P = [], T = []; for (let j = 0; j <= M; j++) for (let i = 0; i <= N; i++) P.push([(i + (i % N ? (hash(i, j) - 0.5) * 0.8 : 0)) / N, (j + (j % M ? (hash(j, i + 7) - 0.5) * 0.8 : 0)) / M]); for (let j = 0; j < M; j++) for (let i = 0; i < N; i++) { const a = j * (N + 1) + i, b = a + 1, c = a + N + 1, d = c + 1; hash(i + 3, j) < 0.5 ? T.push([a, b, c], [b, d, c]) : T.push([a, b, d], [a, d, c]); } return T.map((q, k) => { const p = q.map(n => P[n]); return { p, c: [(p[0][0] + p[1][0] + p[2][0]) / 3, (p[0][1] + p[1][1] + p[2][1]) / 3], k }; }); })();
  function drawOver(t) {                                                                       // drawn on the finished picture: speed lines, and the dream that breaks like glass
    const shot = shotAt(t), S = state(t, shot, t - shot.from), W = outCanvas.width, H = outCanvas.height;
    if (S.lines) { const o = S.lines, cx = W * (o.c?.[0] ?? 0.5), cy = H * (o.c?.[1] ?? 0.42), n = o.n || 70, fr = Math.floor(t * 20), k = o.k ?? 1; out.save(); out.fillStyle = o.col || '#ffffff'; for (let i = 0; i < n; i++) { const a = (i + hash(i, fr)) / n * PI * 2, r0 = H * lerp(0.62, 0.30, hash(i + 9, fr) * k) * (o.r ?? 1), w = (0.004 + 0.010 * hash(i + 3, fr)) * k, R1 = H * 1.1; out.globalAlpha = (o.a ?? 0.5) * k * (0.35 + 0.65 * hash(i + 5, fr)); out.beginPath(); out.moveTo(cx + Math.cos(a) * r0, cy + Math.sin(a) * r0); out.lineTo(cx + Math.cos(a - w) * R1, cy + Math.sin(a - w) * R1); out.lineTo(cx + Math.cos(a + w) * R1, cy + Math.sin(a + w) * R1); out.fill(); } out.restore(); }
    if (S.shards) { const k = S.shards.k, fall = clamp01((k - 0.42) / 0.58), cr = clamp01(k / 0.4); sc2.width = W; sc2.height = H; sc2.getContext('2d').drawImage(outCanvas, 0, 0); out.save();
      if (fall > 0) { const g = out.createLinearGradient(0, 0, 0, H); g.addColorStop(0, '#0c0a20'); g.addColorStop(0.55, '#2a1236'); g.addColorStop(1, '#5a1a30'); out.fillStyle = g; out.fillRect(0, 0, W, H); const q = out.createRadialGradient(W / 2, H * 0.33, 0, W / 2, H * 0.33, W * 0.6); q.addColorStop(0, 'rgba(255,60,50,.75)'); q.addColorStop(0.35, 'rgba(255,30,40,.25)'); q.addColorStop(1, 'rgba(255,30,40,0)'); out.fillStyle = q; out.fillRect(0, 0, W, H); }
      for (const T of TRI) { const d = Math.hypot(T.c[0] - 0.5, (T.c[1] - 0.42) * 1.7), st = clamp01((fall - d * 0.32 - 0.08 * hash(T.k)) / 0.6), on = cr * 1.35 > d; out.save(); if (st > 0) { const cx = T.c[0] * W, cy = T.c[1] * H; out.translate(cx + (T.c[0] - 0.5) * W * 0.7 * st, cy + H * (1.25 * st * st + 0.02) - H * 0.06 * Math.sin(PI * st)); out.rotate((hash(T.k, 2) - 0.5) * 3.2 * st); out.scale(Math.max(0.05, Math.cos(st * 4 * hash(T.k, 3))), 1); out.translate(-cx, -cy); } if (fall > 0 || on) { out.beginPath(); T.p.forEach(([x, y], i) => i ? out.lineTo(x * W, y * H) : out.moveTo(x * W, y * H)); out.closePath(); if (fall > 0) { out.save(); out.clip(); out.drawImage(sc2, 0, 0); if (st > 0 && hash(T.k, 5) < 0.5) { out.fillStyle = `rgba(255,250,220,${0.25 * hash(T.k, 6)})`; out.fill(); } out.restore(); } if (on) { out.lineWidth = W * 0.0045; out.strokeStyle = 'rgba(255,252,235,.92)'; out.stroke(); } } out.restore(); } out.restore(); }
  }
  function drawBig(t) {
    const c = (STORY.BIG || []).find(c => t >= c.from && t < c.to); if (!c) return;
    const age = t - c.from, k = clamp01(age / 0.16), sc = (c.s || 1) * (2.1 - 1.1 * ease.out(k)) * (1 + 0.02 * Math.sin(t * 9)), W = outCanvas.width; let size = W * 0.17;
    out.save(); out.font = `800 ${size}px Poppins, "Arial Black", sans-serif`; const w = out.measureText(c.text).width; if (w > W * 0.86) size *= W * 0.86 / w;
    out.font = `800 ${size}px Poppins, "Arial Black", sans-serif`; out.translate(W / 2 + (c.shake ? Math.sin(t * 71) * W * 0.006 : 0), outCanvas.height * (c.y || 0.17)); out.rotate(-0.045); out.scale(sc, sc); out.globalAlpha = k * clamp01((c.to - t) / 0.12);
    out.textAlign = 'center'; out.textBaseline = 'middle'; out.lineJoin = 'round'; out.shadowColor = c.col === 'rainbow' ? '#ffffff' : c.col; out.shadowBlur = size * 0.5; out.lineWidth = size * 0.2; out.strokeStyle = '#0a0612'; out.strokeText(c.text, 0, 0); out.shadowBlur = 0; out.shadowColor = 'transparent';
    const rb = c.col === 'rainbow', g = rb ? out.createLinearGradient(-size * 1.9, 0, size * 1.9, 0) : out.createLinearGradient(0, -size * 0.45, 0, size * 0.4); if (rb) ['#ff5a5a', '#ffb03a', '#ffee5a', '#5aff8a', '#5ac8ff', '#c07aff'].forEach((q, i) => g.addColorStop(i / 5, q)); else { g.addColorStop(0, '#ffffff'); g.addColorStop(0.45, c.col); g.addColorStop(1, c.col); } out.fillStyle = g; out.fillText(c.text, 0, 0); out.restore();
  }
  function drawCaption(t) {
    drawBig(t);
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
    for (const o of Object.values(world.items)) { if (o.parent !== scene) scene.add(o); o.visible = false; }
    const defs = { ...shot.actors, ...(shot.cast ? shot.cast(t, lt, S) : {}) };
    world.beasts.update(t, S, shot);
    for (const [key, a] of Object.entries(actors).sort(([x], [y]) => !!defs[x]?.posB - !!defs[y]?.posB)) {   // whoever is held by somebody else comes last
      const def = defs[key];
      a.root.visible = !!def;
      if (!def) continue;
      const p = rootPos(def, lt); if (def.posB) { const w = def.posB(lt, anchorOf, world); p[0] = w[0] ?? w.x; p[1] = w[1] ?? w.y; p[2] = w[2] ?? w.z; }
      a.root.position.set(...p); a.root.scale.setScalar(def.scaleF ? def.scaleF(lt) : (def.scale || 1));
      if (def.eye === undefined && S.eyes) def.eye = S.eyes[key]; if (def.glow === undefined && S.eyeGlow) def.glow = S.eyeGlow;
      poseActor(a, def, lt); drain(a, typeof def.grey === 'function' ? def.grey(lt) : def.grey || 0); { const f = def.fib, g = f ? Math.max(0, Math.min(1, (lt - f[0]) / 0.12, (f[1] - lt) / 0.25)) * (f[2] ?? 1) : (typeof def.gold === 'function' ? def.gold(lt) : def.gold || 0); a.fibNow = g; a.fibT = f ? lt - f[0] : 0; tone(a, def.black || 0, Math.round(g * (0.92 + 0.08 * Math.sin(t * 19)) * 50) / 50); }
      if (def.rank) { const g = typeof def.rank === 'function' ? def.rank(lt) : def.rank; for (const [n, m] of Object.entries(a.mats)) if (n.startsWith('glow')) { m.emissive.set(g[0]); m.emissiveIntensity = g[1]; } }
      for (const [n, m] of Object.entries(a.mats)) { const w = /_medal/.test(n) ? 'medal' : n.startsWith('knit_sock') ? 'sock' : n === 'hair_brow' ? 'brow' : 0; if (w) m.visible = def[w] !== undefined ? !!(typeof def[w] === 'function' ? def[w](lt) : def[w]) : w === 'sock'; }
      { const g = typeof def.goldH === 'function' ? def.goldH(lt) : def.goldH; a.root.userData.gold.uGh.value = g ?? -1; a.root.userData.gold.uGe.value = def.goldE ?? 1; }
      if (def.off || a.offNow) { a.offNow = !!def.off; for (const [n, m] of Object.entries(a.mats)) m.visible = !(def.off && def.off.some(q => n.includes(q))); }          // parts that are taken off
      if (def.wet !== undefined) for (const [n, m] of Object.entries(a.mats)) if (n !== 'face' && !n.startsWith('glow')) m.envMapIntensity = 1 + def.wet;
      if (def.shudder) { a.root.position.x += Math.sin(t * 47) * def.shudder; }
      if (def.lie !== undefined) a.root.rotation.set(-PI / 2, def.lie, 0, 'YXZ');              // on the back; lie = where the feet point
      if (def.tilt) { const q_ = typeof def.tilt === 'function' ? def.tilt(lt) : def.tilt; a.root.rotation.set(q_[0], a.root.rotation.y, q_[1], 'YXZ'); }
      a.root.updateMatrixWorld(true);
      if (def.item) { const it = typeof def.item === 'string' ? { kind: def.item } : def.item, o = world.items[it.kind]; if (it.hand === 'both') { scene.attach(o); o.position.copy(handAt(a, 'both', 1.75)); o.position.y -= it.dy ?? 0.1; o.rotation.set(0, rotOf(def, lt), 0, 'YXZ'); o.scale.setScalar(it.s || 1); } else hold(a, o, it.hand || 'R', it.s || 1); o.visible = true; if (it.rot) o.rotateX(it.rot[0]), o.rotateY(it.rot[1]), o.rotateZ(it.rot[2]); }
    }
    for (const [key, def] of Object.entries(defs)) for (const it of def.att || []) { if (it.from && lt < it.from) continue; const o = world.items[it.kind]; actors[key].bones[it.bone || 'Torso'].add(o); o.position.set(...(it.o || [0, 0, 0])); o.rotation.set(...(it.rot || [0, 0, 0]), 'YXZ'); o.scale.setScalar(it.s || 1); o.visible = true; }   // things fixed to a body: the backpack, the medal
    for (const it of S.items || []) { const o = world.items[it.kind]; if (o.visible) continue; o.visible = true; if (it.emp) o.position.copy(world.emperor.pt(...it.emp)); else o.position.set(it.p[0] + setX, it.p[1], it.p[2]); o.rotation.set(...(it.rot || [0, 0, 0]), 'YXZ'); Array.isArray(it.s) ? o.scale.set(...it.s) : o.scale.setScalar(it.s || 1); }
    for (const w in ghosts) { const def = defs[w], G = def?.ghosts, on = !!G && !probe; for (const g of ghosts[w]) { const l2 = lt - (g.i + 1) * (G?.dt || 0.06); g.root.visible = on && g.i < (G.n || 4) && l2 > (G.from ?? 0) && l2 < (G.to ?? 99); if (!g.root.visible) continue; const p = rootPos(def, l2); g.root.position.set(...p); g.root.scale.setScalar(def.scale || 1); poseActor(g, def, l2); if (def.tilt) { const q_ = typeof def.tilt === 'function' ? def.tilt(l2) : def.tilt; g.root.rotation.set(q_[0], g.root.rotation.y, q_[1], 'YXZ'); } g.m.opacity = (G.a ?? 0.34) * (1 - g.i / 5.5); if (G.col) g.m.color.set(G.col); } }
    scene.updateMatrixWorld(true);
    // a lie: gold light from the body, a stream of gold sparks out of the mouth
    S.fibs = []; for (const key in defs) { const a = actors[key]; if (!a || !(a.fibNow > 0.01) || !defs[key].fib) continue; const h = a.bones.Head, m = h.localToWorld(new THREE.Vector3(0, 0.45, 0.85)), f = h.localToWorld(new THREE.Vector3(0, 0.45, 3)).sub(m); m.x -= setX; S.fibs.push({ p: m.toArray(), d: f.toArray(), k: a.fibNow, s: a.root.scale.x, t: a.fibT }); }
    // light out of somebody's eyes starts at the pupils of the drawn face, wherever the head is
    for (const c of S.cones || []) { const a = c.on && actors[c.on]; if (!a) continue; c.p = a.bones.Head.localToWorld(new THREE.Vector3(0.137 * c.side, 0.67, 0.67)).sub(new THREE.Vector3(setX, 0, 0)).toArray(); }
    fx.update(t, S);

    // ---- camera ----
    const cam = camAt(shot, lt); if (shot.camF) { cam.pos = cam.pos.slice(); cam.look = cam.look.slice(); }
    { const X = SETX[S.set]; if (!shot.cam?.[0]?.rel && !shot.cam?.[0]?.relLive && !shot.abs) { cam.pos[0] += X; cam.look[0] += X; } }
    { const q = shot.trim; if (q) { const f = q.pull ?? 1, l = q.l || [0, 0, 0], d = q.d || [0, 0, 0]; cam.pos = cam.pos.map((v, i) => cam.look[i] + (v - cam.look[i]) * f + d[i]); cam.look = cam.look.map((v, i) => v + l[i]); cam.fov += q.fov || 0; } }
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
    const shk = Math.min(1.3, S.shake || 0) * (shot.shakeCam ?? 0.35);
    if (shk > 0) { tmp.x += Math.sin(t * 61) * shk; tmp.y += Math.cos(t * 53) * shk * 0.7; look.x += Math.sin(t * 47) * shk * 0.6; }
    camera.position.copy(tmp); camera.up.set(0, 1, 0); camera.lookAt(look);
    if (shot.roll) camera.rotateZ(typeof shot.roll === 'number' ? shot.roll : lerp(shot.roll[0], shot.roll[1], ease.io(ramp(lt, 0, shot.to - shot.from))));
    camera.fov = cam.fov; camera.near = shot.near ?? Math.min(2.5, Math.max(0.05, tmp.distanceTo(look) * 0.03)) * (shot.nearK ?? 1); camera.far = shot.far ?? 4000;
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
    scene.fog = fogs[S.sky] || (fogs[S.sky] = new THREE.FogExp2(L_.fog[0], L_.fog[1])); scene.fog.density = L_.fog[1] * (S.fogK ?? 1); camera.userData.H = height;
    const focusKey = shot.focus === undefined ? (shot.actors.hero ? 'hero' : Object.keys(shot.actors)[0]) : shot.focus;
    if (Array.isArray(focusKey)) tmp.set(focusKey[0] + X0, focusKey[1], focusKey[2]);
    else if (focusKey && actors[focusKey] && defs[focusKey]) actors[focusKey].bones.Head.getWorldPosition(tmp); else tmp.copy(look);
    keyL.position.copy(tmp).add(v3(0, 2.5, 0).add(camera.position.clone().sub(tmp).normalize().multiplyScalar(3)));
    keyL.intensity = shot.key ?? L_.key;
    keyL.color.set(L_.kc);
    // the sun: shadow box fixed per shot (snapped to a grid) so shadows never crawl
    { const c = shot.shadow ? sunAt.set(shot.shadow[0] + X0, 0, shot.shadow[1]) : (sunShot !== shot ? sunAt.copy(tmp).setY(0).multiplyScalar(0.25).round().multiplyScalar(4) : sunAt); sunShot = shot; const r = shot.shadowR ?? 26, d = shot.sunD || L_.sunD;
      if (sun.shadow.camera.right !== r) { Object.assign(sun.shadow.camera, { left: -r, right: r, top: r, bottom: -r, near: 1, far: Math.max(260, r * 5) }); sun.shadow.camera.updateProjectionMatrix(); sun.shadow.normalBias = 0.05 * Math.max(1, r / 40); }
      sun.target.position.copy(c); sun.position.copy(c).add(v3(...d).normalize().multiplyScalar(Math.max(130, r * 2.5))); sun.color.set(L_.sunC); sun.intensity = L_.sun * (shot.sun ?? 1); sun.visible = true;
      rim.target.position.copy(c); rim.position.copy(c).add(tmp2.copy(tmp).sub(camera.position).setY(0).normalize().multiplyScalar(30)).add(v3(0, 18, 0)); rim.color.set(L_.rimC); rim.intensity = L_.rim; }
    bokeh.enabled = shot.aperture !== 0;
    bokeh.uniforms.focus.value = camera.position.distanceTo(tmp);
    bokeh.uniforms.aperture.value = shot.aperture ?? 0.0006;
    gtao.enabled = shot.gtao === true;

    // ---- grade ----
    grade.uniforms.flash.value = S.flash || 0; grade.uniforms.flashCol.value.set(S.flashCol || '#ffffff');
    grade.uniforms.fade.value = S.fade || 0; grade.uniforms.gold.value = S.goldAll || 0; grade.uniforms.ink.value = S.ink || 0; grade.uniforms.inkA.value.set(S.inkA || '#12060a'); grade.uniforms.inkB.value.set(S.inkB || '#fff4e0');
    grade.uniforms.tint.value.setRGB(...(S.tint || [1, 1, 1]));
    grade.uniforms.sat.value = S.sat ?? 1.12;
    grade.uniforms.amount.value = S.vignette ?? 0.42; grade.uniforms.time.value = t;

    // glow sprites right in front of the lens fade out instead of filling the frame
    const faded = []; for (const sp of glowSprites) { if (!sp.visible) continue; sp.getWorldPosition(tmp2); const d = tmp2.distanceTo(camera.position), sc = sp.getWorldScale(wsTmp).x;
      if (d < sc * 1.5) { faded.push([sp, sp.material.opacity]); sp.material.opacity *= Math.max(0, d / (sc * 1.5)) ** 2; } }
    realLight({ scene, pmrem, sky: S.sky, outside: !(shot.indoor ?? !sun.visible), hemi, sun, rim, keyL, gtao, grade, renderer, bloom });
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
    if (captions) { drawOver(t); drawCaption(t); }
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
    if (captions) { drawOver(t); drawCaption(t); }
    out.getImageData(0, 0, 1, 1);
  }
  const blurAt = t => { const shot = shotAt(t); return shot.steady === false ? 1 : camPlan(shot).blur(t - shot.from); };

  return { renderAt, blurAt, setSize, duration: STORY.DURATION, renderer, dbg: { setStory: m => { STORY = m; camCache.clear(); sunShot = null; }, scene, camera, world, fx, actors, extras, bloom, bokeh, gtao, renderer, grade, THREE } };
}
