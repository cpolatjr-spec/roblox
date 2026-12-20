// Renderer for "Pirates, part 1: The Kraken": the ocean, the ship-village Driftwood, the kraken, effects, post, captions.
// Everything on or around the ship lives in `ship` (ship-local coordinates, deck at y = DECK); the ship bobs on the sea.
// renderAt(t) is deterministic: every effect is computed from t, never from the previous frame.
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
import { loadTextureSets, kindFor, KINDS, starTexture } from './textures.js';
import { Face } from './faces.js';
import * as STORY from './story.js';

const ease = {
  io: t => t < 0.5 ? 4 * t * t * t : 1 - (-2 * t + 2) ** 3 / 2,
  out: t => 1 - (1 - t) ** 3, in: t => t * t * t, lin: t => t,
  back: t => { const c = 1.9, d = c + 1; return 1 + d * (t - 1) ** 3 + c * (t - 1) ** 2; },
};
const clamp01 = x => Math.min(1, Math.max(0, x));
const ramp = (t, a, b) => clamp01((t - a) / (b - a));
const lerp = (a, b, k) => a + (b - a) * k;
const BONES = ['Torso', 'Head', 'LeftArm', 'RightArm', 'LeftLeg', 'RightLeg'];
const ROOT = ['x', 'y', 'z', 'rotY', 'rotZ', 'rotX'];
const BT = STORY.BEATS, LN = STORY.LINES, W = STORY.WORLD;
const DECK = W.deck;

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
// seeded random
function rnd(seed) { let s = seed >>> 0 || 1; return () => ((s = Math.imul(s ^ (s >>> 15), 2246822519) + 0x9e3779b9 >>> 0) / 4294967296); }

// ---- the ship's shape ----
export function hullHalfWidth(z) {
  if (z < -40) return 11.6 + (z + 40) * 0.16;
  if (z <= 16) return 12.4 + Math.min(0.6, (z + 40) * 0.03);
  return 13 * Math.sqrt(Math.max(0, 1 - ((z - 16) / 31) ** 2));
}
const prof = y => 1 - 0.5 * ((7.6 - y) / 11.6) ** 2;

export async function createFilm({ glCanvas, outCanvas, width, height, onProgress = () => {} }) {
  const renderer = new THREE.WebGLRenderer({ canvas: glCanvas, antialias: false, preserveDrawingBuffer: true, powerPreference: 'high-performance' });
  renderer.setPixelRatio(1);
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(44, width / height, 0.1, 9000);
  scene.fog = new THREE.Fog('#a8c8e0', 200, 3200);

  // ---------------- sky ----------------
  const sunDir = new THREE.Vector3(-0.45, 0.42, 0.78).normalize();
  const sky = new THREE.Mesh(new THREE.SphereGeometry(7000, 48, 24), new THREE.ShaderMaterial({
    side: THREE.BackSide, depthWrite: false, fog: false,
    uniforms: { top: { value: new THREE.Color() }, mid: { value: new THREE.Color() }, low: { value: new THREE.Color() }, cloud: { value: new THREE.Color() },
      sunDir: { value: sunDir }, sunCol: { value: new THREE.Color() }, cover: { value: 0.4 }, time: { value: 0 } },
    vertexShader: 'varying vec3 vp; void main(){ vp = normalize(position); gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.); }',
    fragmentShader: `uniform vec3 top, mid, low, cloud, sunDir, sunCol; uniform float cover, time; varying vec3 vp;
      float h(vec2 p){ return fract(sin(dot(p, vec2(127.1,311.7)))*43758.5453); }
      float n(vec2 p){ vec2 i=floor(p), f=fract(p); f=f*f*(3.-2.*f); return mix(mix(h(i),h(i+vec2(1,0)),f.x), mix(h(i+vec2(0,1)),h(i+vec2(1,1)),f.x), f.y); }
      void main(){ float y = vp.y;
        vec3 c = y < 0.12 ? mix(low, mid, smoothstep(-0.05, 0.12, y)) : mix(mid, top, smoothstep(0.12, 0.7, y));
        float sd = max(dot(vp, sunDir), 0.);
        c += sunCol * (pow(sd, 900.) * 6. + pow(sd, 18.) * 0.35);
        vec2 q = vp.xz / max(0.1, vp.y + 0.2) * 1.5 + vec2(time * 0.004, 0.);
        float cl = n(q) * 0.5 + n(q * 2.2) * 0.28 + n(q * 5.3) * 0.14 + n(q * 11.) * 0.08;
        float m = smoothstep(1. - cover, 1.2 - cover * 0.6, cl) * smoothstep(0.0, 0.25, y);
        vec3 cc = cloud * (0.82 + 0.3 * n(q * 3.)) + sunCol * pow(sd, 6.) * 0.25;
        c = mix(c, cc, m * 0.85);
        gl_FragColor = vec4(c, 1.); }`,
  }));
  scene.add(sky);

  const pmrem = new THREE.PMREMGenerator(renderer);
  scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
  const hemi = new THREE.HemisphereLight('#bcd8ff', '#3a4a58', 1.0); scene.add(hemi);
  const sun = new THREE.DirectionalLight('#fff0d8', 2.6);
  sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048); sun.shadow.bias = -0.0004; sun.shadow.normalBias = 0.05;
  scene.add(sun, sun.target);
  const rim = new THREE.DirectionalLight('#9fd0ff', 0.8); rim.position.set(20, 15, -30); scene.add(rim);

  // ---------------- assets ----------------
  const loader = new GLTFLoader();
  const files = ['lookout', 'pip', 'captain', 'sailor'];
  const loaded = {}; let done = 0; const total = files.length + 1;
  const texP = loadTextureSets(Object.keys(KINDS), renderer.capabilities.getMaxAnisotropy()).then(t => { onProgress(++done / total); return t; });
  await Promise.all(files.map(f => new Promise((res, rej) => loader.load(`./${f}.json`, g => { loaded[f] = g; onProgress(++done / total); res(); }, undefined, rej))));
  const TEX = await texP;

  function dress(m, face) {
    const name = m.name || '', kind = name.split('_')[0], tk = kindFor(name);
    if (tk) { const t = TEX[tk]; m.map = t.map; m.normalMap = t.normalMap; m.roughnessMap = t.roughnessMap; m.normalScale.setScalar(KINDS[tk].normal); m.roughness = 1; m.metalness = 0; if (KINDS[tk].colored) m.color.set('#ffffff'); }
    if (kind === 'skin') { m.roughness = 0.6; m.metalness = 0; }
    if (kind === 'hair') { m.roughness = 0.4; m.metalness = 0; }
    if (kind === 'metal') { m.metalness = 1; m.roughness = 0.3; }
    if (name === 'face' && face) {
      m.map = face.texture; m.transparent = true; m.alphaTest = 0.4; m.color.set('#ffffff');
      m.emissiveMap = face.glow; m.emissive.set('#ffffff'); m.emissiveIntensity = 3;
      m.polygonOffset = true; m.polygonOffsetFactor = -2; m.roughness = 0.6; m.metalness = 0;
    }
    m.needsUpdate = true;
  }
  function prep(root, face, tint) {
    root.traverse(o => {
      if (!o.isMesh) return;
      o.material = o.material.clone(); dress(o.material, face);
      if (tint && tint[o.material.name]) o.material.color.set(tint[o.material.name]);
      o.castShadow = o.material.name !== 'face'; o.receiveShadow = true;
      o.frustumCulled = !o.isSkinnedMesh;
    });
  }
  // world-unit textured material (uv in world units; the texture repeat is 1/tile)
  const tm = (kind, color, o = {}) => { const t = TEX[kind]; const m = new THREE.MeshStandardMaterial({ color, map: t.map, normalMap: t.normalMap, roughnessMap: t.roughnessMap, roughness: 1, ...o }); m.normalScale.setScalar(KINDS[kind].normal); return m; };
  const std = (color, o = {}) => new THREE.MeshStandardMaterial({ color, roughness: 0.7, ...o });
  // box with world-unit uvs on every face
  function wbox(w, h, d) {
    const g = new THREE.BoxGeometry(w, h, d), p = g.attributes.position, n = g.attributes.normal, uv = g.attributes.uv;
    for (let i = 0; i < p.count; i++) {
      const ax = Math.abs(n.getX(i)), ay = Math.abs(n.getY(i));
      const x = p.getX(i), y = p.getY(i), z = p.getZ(i);
      if (ax > 0.5) uv.setXY(i, z, y); else if (ay > 0.5) uv.setXY(i, x, z); else uv.setXY(i, x, y);
    }
    return g;
  }
  const mesh = (g, m, parent, x = 0, y = 0, z = 0, shadow = true) => { const o = new THREE.Mesh(g, m); o.position.set(x, y, z); o.castShadow = shadow; o.receiveShadow = true; parent.add(o); return o; };
  const box = (parent, w, h, d, m, x, y, z, shadow = true) => mesh(wbox(w, h, d), m, parent, x, y, z, shadow);
  const up = new THREE.Vector3(0, 1, 0);
  function rope(parent, a, b, r = 0.06, m = MAT.rope) {
    const A = new THREE.Vector3(...a), B = new THREE.Vector3(...b), len = A.distanceTo(B);
    const o = new THREE.Mesh(new THREE.CylinderGeometry(r, r, len, 5, 1, true), m);
    o.position.copy(A).add(B).multiplyScalar(0.5); o.quaternion.setFromUnitVectors(up, B.clone().sub(A).normalize()); parent.add(o); return o;
  }

  const MAT = {
    hullWood: tm('wood', '#ffffff', { vertexColors: true, side: THREE.DoubleSide }),
    deck: tm('wood', '#b98d5c'),
    darkWood: tm('wood', '#5a3a24'), midWood: tm('wood', '#7a4e30'), lightWood: tm('wood', '#a87a4a'),
    mast: tm('wood', '#6e4a2e'),
    rope: std('#5e4a32', { roughness: 0.9 }),
    sail: tm('canvas', '#f2e8d4', { side: THREE.DoubleSide }),
    iron: std('#1e1e22', { metalness: 0.8, roughness: 0.4 }),
    gold: std('#d9ab45', { metalness: 1, roughness: 0.3 }),
    glass: new THREE.MeshStandardMaterial({ color: '#a8d8ff', emissive: '#ffc070', emissiveIntensity: 0.25, roughness: 0.05, metalness: 0.2, transparent: true, opacity: 0.7 }),
  };

  // ---------------- the sea ----------------
  const skullTex = (() => {      // a skull face for the water (R = cranium, G = jaw), drawn once
    const c = document.createElement('canvas'); c.width = c.height = 512; const g = c.getContext('2d');
    g.fillStyle = '#000'; g.fillRect(0, 0, 512, 512);
    g.fillStyle = 'rgb(255,0,0)';
    g.beginPath(); g.ellipse(256, 210, 170, 175, 0, 0, 7); g.fill();               // cranium
    g.fillRect(150, 300, 212, 70);                                                   // cheekbones / upper jaw
    g.fillStyle = '#000';
    for (const s of [-1, 1]) { g.beginPath(); g.ellipse(256 + s * 72, 245, 52, 58, s * 0.25, 0, 7); g.fill(); }   // eye sockets
    g.beginPath(); g.moveTo(256, 290); g.lineTo(232, 335); g.lineTo(280, 335); g.fill();                         // nose
    for (let k = 0; k < 7; k++) g.fillRect(166 + k * 27, 352, 4, 22);                                             // upper teeth gaps
    g.fillStyle = 'rgb(0,255,0)';                                                                                 // jaw
    g.beginPath(); g.moveTo(160, 382); g.lineTo(352, 382); g.lineTo(330, 450); g.quadraticCurveTo(256, 480, 182, 450); g.closePath(); g.fill();
    g.fillStyle = '#000'; for (let k = 0; k < 7; k++) g.fillRect(170 + k * 26, 382, 4, 22);
    const t = new THREE.CanvasTexture(c); return t;
  })();
  const seaU = {
    time: { value: 0 }, sunDir: { value: sunDir }, sunCol: { value: new THREE.Color() }, skyTop: { value: new THREE.Color() }, skyLow: { value: new THREE.Color() },
    deep: { value: new THREE.Color('#0a3a5a') }, shallow: { value: new THREE.Color('#1a7a8a') }, fogCol: { value: new THREE.Color() }, fogNear: { value: 200 }, fogFar: { value: 3000 },
    black: { value: 0 }, blackC: { value: new THREE.Vector2(22, 18) }, green: { value: 0 }, greenC: { value: new THREE.Vector2(24, 18) },
    skull: { value: skullTex }, skullAmt: { value: 0 }, skullC: { value: new THREE.Vector3(24, 18, 26) }, jaw: { value: 0 },
    shipM: { value: new THREE.Matrix4() }, calm: { value: 0 }, swell: { value: 1 }, wake: { value: 1 },
  };
  const seaG = new THREE.PlaneGeometry(9000, 9000, 600, 600); seaG.rotateX(-Math.PI / 2);
  const sea = new THREE.Mesh(seaG, new THREE.ShaderMaterial({
    uniforms: seaU, fog: false,
    vertexShader: `uniform float time, swell, calm; varying vec3 vW; varying vec3 vN;
      vec3 wave(vec2 p){ vec3 r = vec3(0.);
        vec4 W[4]; W[0] = vec4(0.8, 0.6, 0.045, 0.55); W[1] = vec4(-0.4, 0.9, 0.07, 0.32); W[2] = vec4(0.95, -0.3, 0.11, 0.2); W[3] = vec4(-0.7, -0.7, 0.03, 0.7);
        for (int i = 0; i < 4; i++) { vec2 d = normalize(W[i].xy); float k = W[i].z, a = W[i].w * swell * (1. - calm * 0.8), ph = dot(d, p) * k + time * sqrt(9.8 * k);
          r.x += a * sin(ph); r.y += a * k * cos(ph) * d.x; r.z += a * k * cos(ph) * d.y; }
        return r; }
      void main(){ vec4 w = modelMatrix * vec4(position, 1.);
        float fade = 1. - smoothstep(600., 2500., length(w.xz - cameraPosition.xz));
        vec3 h = wave(w.xz) * fade; w.y += h.x; vN = normalize(vec3(-h.y, 1., -h.z)); vW = w.xyz;
        gl_Position = projectionMatrix * viewMatrix * w; }`,
    fragmentShader: `uniform float time, black, green, skullAmt, jaw, calm, wake; uniform vec3 sunDir, sunCol, skyTop, skyLow, deep, shallow, fogCol, skullC; uniform vec2 blackC, greenC;
      uniform float fogNear, fogFar; uniform sampler2D skull; uniform mat4 shipM; varying vec3 vW; varying vec3 vN;
      float h(vec2 p){ return fract(sin(dot(p, vec2(127.1,311.7)))*43758.5453); }
      float n(vec2 p){ vec2 i=floor(p), f=fract(p); f=f*f*(3.-2.*f); return mix(mix(h(i),h(i+vec2(1,0)),f.x), mix(h(i+vec2(0,1)),h(i+vec2(1,1)),f.x), f.y); }
      float fb(vec2 p){ return n(p) * .5 + n(p * 2.1) * .25 + n(p * 4.3) * .125 + n(p * 8.7) * .0625; }
      void main(){
        vec3 V = normalize(cameraPosition - vW); float dist = length(cameraPosition - vW);
        float det = (1. - smoothstep(50., 700., dist)) * (1. - calm * 0.7);
        vec2 p = vW.xz;
        float e = 0.25, a1 = fb(p * 0.35 + vec2(time * 0.3, time * 0.18)), a2 = fb(p * 0.35 + vec2(e, 0.) + vec2(time * 0.3, time * 0.18)), a3 = fb(p * 0.35 + vec2(0., e) + vec2(time * 0.3, time * 0.18));
        float b1 = fb(p * 1.3 - vec2(time * 0.5, time * 0.2)), b2 = fb(p * 1.3 + vec2(e, 0.) - vec2(time * 0.5, time * 0.2)), b3 = fb(p * 1.3 + vec2(0., e) - vec2(time * 0.5, time * 0.2));
        vec3 N = normalize(vN + vec3((a1 - a2) * 1.2 + (b1 - b2) * 0.6, 0., (a1 - a3) * 1.2 + (b1 - b3) * 0.6) * det);
        float fres = 0.03 + 0.97 * pow(1. - max(dot(N, V), 0.), 5.);
        vec3 R = reflect(-V, N);
        vec3 skyc = mix(skyLow, skyTop, smoothstep(0.0, 0.5, R.y));
        vec3 body = mix(deep, shallow, 0.25 + 0.5 * a1 * det);
        vec3 c = mix(body, skyc, fres * 0.85);
        c += sunCol * pow(max(dot(R, sunDir), 0.), 280.) * 5. + sunCol * pow(max(dot(R, sunDir), 0.), 30.) * 0.15;
        // foam around the hull + a wake behind it
        vec3 lp = (shipM * vec4(vW, 1.)).xyz;
        float zz = lp.z, hw = zz < -40. ? 11.6 + (zz + 40.) * 0.16 : zz <= 16. ? 12.4 + min(0.6, (zz + 40.) * 0.03) : 13. * sqrt(max(0., 1. - pow((zz - 16.) / 31., 2.)));
        float de = (zz > -46. && zz < 47.) ? abs(lp.x) - hw * 0.86 : length(vec2(max(abs(lp.x) - 6., 0.), zz < 0. ? zz + 46. : zz - 47.)) ;
        float foam = smoothstep(3.5, 0., de) * smoothstep(0.35, 0.75, fb(p * 0.9 + time * 0.4));
        foam += wake * smoothstep(-46., -160., zz) * smoothstep(20. + (-46. - zz) * 0.15, 0., abs(lp.x)) * smoothstep(0.45, 0.8, fb(p * 0.6 - vec2(0., time * 0.6))) * smoothstep(-400., -150., zz);
        c = mix(c, vec3(0.92, 0.96, 1.0) * (0.6 + 0.4 * sunCol), clamp(foam, 0., 1.) * 0.75 * (1. - black));
        // the black water spreading from under the ship
        float bd = length(p - blackC) + (fb(p * 0.05) - 0.5) * 60.;
        float bk = black * smoothstep(black * 160. + 10., black * 160. - 25., bd);
        vec3 ink = vec3(0.004, 0.006, 0.012) + skyc * fres * 0.25;
        c = mix(c, ink, bk);
        // the green glow deep down, and the face of bones rising
        float gd = length(p - greenC);
        float glow = green * (0.3 + 0.7 * smoothstep(0.35, 0.75, fb(p * 0.12 + time * 0.08))) * smoothstep(55., 0., gd);
        c += vec3(0.05, 0.95, 0.35) * glow * glow * 0.45;
        vec2 su = (p - skullC.xy) / skullC.z;
        su += vec2(fb(p * 0.2 + time * 0.6) - 0.5, fb(p * 0.2 - time * 0.5) - 0.5) * 0.06;
        vec2 uv = vec2(0.5 - su.x, 0.5 + su.y);
        float cr = texture2D(skull, uv).r;
        float jw = texture2D(skull, uv - vec2(0., jaw * 0.14)).g;
        float bone = max(cr, jw) * step(0., uv.x) * step(uv.x, 1.) * step(0., uv.y) * step(uv.y, 1.);
        float eyes = 0.;
        for (int s = 0; s < 2; s++) { vec2 ec = vec2(0.5 + (float(s) * 2. - 1.) * 0.141, 0.48); eyes += smoothstep(0.06, 0.0, length(uv - ec)) * (0.7 + 0.3 * sin(time * 9. + float(s))); }
        c = mix(c, vec3(0.55, 1.0, 0.7) * 0.9, bone * skullAmt * 0.85);
        c += vec3(0.1, 1.6, 0.5) * eyes * skullAmt * 1.6;
        c += vec3(0.05, 0.9, 0.3) * skullAmt * smoothstep(0.75, 0.0, length(su)) * 0.35;
        float fg = smoothstep(fogNear, fogFar, dist);
        gl_FragColor = vec4(mix(c, fogCol, fg), 1.);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }`,
  }));
  scene.add(sea);

  // ---------------- the ship ----------------
  const ship = new THREE.Group(); scene.add(ship);
  function hullGeometry() {
    const zs = []; for (let z = -46; z <= 47.001; z += 1) zs.push(z);
    const rows = [[-4, '#4a1e16'], [-1.5, '#5a2418'], [0.9, '#6a2a1e'], [0.9, '#7a4e30'], [3.2, '#7a4e30'], [3.2, '#262020'], [4.9, '#262020'], [4.9, '#8a5a36'], [6.5, '#8a5a36'], [6.5, '#d1a24a'], [6.9, '#d1a24a'], [6.9, '#5a3a24'], [7.6, '#5a3a24']];
    const pos = [], col = [], uv = [], idx = [], c = new THREE.Color();
    for (const s of [1, -1]) {
      const base = pos.length / 3;
      for (const z of zs) for (const [y, hex] of rows) {
        pos.push(s * hullHalfWidth(z) * prof(y), y, z); c.set(hex).convertSRGBToLinear(); col.push(c.r, c.g, c.b); uv.push(z, y);
      }
      const R = rows.length;
      for (let i = 0; i < zs.length - 1; i++) for (let j = 0; j < R - 1; j++) {
        const a = base + i * R + j, b = a + R;
        if (s > 0) idx.push(a, b, a + 1, b, b + 1, a + 1); else idx.push(a, a + 1, b, b, a + 1, b + 1);
      }
    }
    // transom (stern) and a flat bottom
    const tb = pos.length / 3;
    for (const [y, hex] of rows) for (const s of [1, -1]) { pos.push(s * hullHalfWidth(-46) * prof(y), y, -46); c.set(hex).convertSRGBToLinear(); col.push(c.r * 0.8, c.g * 0.8, c.b * 0.8); uv.push(s * hullHalfWidth(-46) * prof(y), y); }
    for (let j = 0; j < rows.length - 1; j++) { const a = tb + j * 2; idx.push(a, a + 1, a + 2, a + 1, a + 3, a + 2); }
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('color', new THREE.Float32BufferAttribute(col, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
    g.setIndex(idx); g.computeVertexNormals(); return g;
  }
  const HULL_G = hullGeometry();
  const deckShape = (() => { const s = new THREE.Shape(); const pts = [];
    for (let z = -46; z <= 47; z += 1) pts.push([hullHalfWidth(z) * prof(DECK) * 0.995, z]);
    s.moveTo(pts[0][0], -pts[0][1]); for (const [x, z] of pts) s.lineTo(x, -z); for (const [x, z] of pts.slice().reverse()) s.lineTo(-x, -z); return s; })();
  const DECK_G = new THREE.ShapeGeometry(deckShape); DECK_G.rotateX(-Math.PI / 2);
  { const uv = DECK_G.attributes.uv, p = DECK_G.attributes.position; for (let i = 0; i < p.count; i++) uv.setXY(i, p.getZ(i), p.getX(i)); }

  const MASTS = { fore: { z: 24, top: 56 }, main: { z: 2, top: 66 }, mizzen: { z: -18, top: 48 } };
  const sails = [];
  function sailMesh(w, h, bulge) {
    const g = new THREE.PlaneGeometry(w, h, 14, 10); const p = g.attributes.position, uv = g.attributes.uv;
    g.userData.base = Float32Array.from(p.array);
    for (let i = 0; i < p.count; i++) uv.setXY(i, p.getX(i), p.getY(i));
    const m = new THREE.Mesh(g, MAT.sail); m.castShadow = true; m.receiveShadow = true; m.userData = { w, h, bulge }; return m;
  }
  function bendSail(m, extra = 0, ex = 0, ey = 0) {
    const g = m.geometry, p = g.attributes.position, b = g.userData.base, { w, h, bulge } = m.userData;
    for (let i = 0; i < p.count; i++) {
      const x = b[i * 3], y = b[i * 3 + 1], u = x / w + 0.5, v = y / h + 0.5;
      let z = (bulge * Math.sin(Math.PI * u) * Math.sin(Math.PI * (0.15 + 0.85 * v)));
      if (extra) z += extra * Math.exp(-((x - ex) ** 2 + (y - ey) ** 2) / (w * w * 0.08));
      p.setZ(i, z);
    }
    p.needsUpdate = true; g.computeVertexNormals();
  }
  function buildMast(parent, { z, top }, full, isMain) {
    const g = new THREE.Group(); g.position.set(0, DECK, z); parent.add(g);
    const H = top - DECK, r = isMain ? 0.95 : 0.8;
    mesh(new THREE.CylinderGeometry(r * 0.6, r, H, 16), MAT.mast, g, 0, H / 2, 0);
    for (const yy of [H * 0.35, H * 0.62]) mesh(new THREE.CylinderGeometry(r * 1.15, r * 1.15, 0.6, 16), MAT.iron, g, 0, yy, 0);
    const yards = isMain ? [[16, 22], [30, 17], [42.5, 13], [60, 8]] : top > 50 ? [[15, 19], [30, 14], [45, 8]] : [[14, 16], [28, 11], [38, 7]];
    let prev = null;
    for (const [yy, w] of yards) {
      const yd = mesh(new THREE.CylinderGeometry(0.32, 0.32, w, 10), MAT.mast, g, 0, yy, 0.9); yd.rotation.z = Math.PI / 2;
      if (prev) {
        const sh = prev[0] - yy;   // sail hangs from this yard down to the one below
      }
      prev = [yy, w];
    }
    // sails between yards (the lowest hangs to a little above the roofs)
    const spans = [[yards[0][0], (isMain ? 9.2 : 9.5), yards[0][1] * 0.95], [yards[1][0], yards[0][0] + 0.8, yards[1][1] * 0.95], [yards[2][0], yards[1][0] + 0.8, yards[2][1] * 0.95]];
    if (isMain) spans.push([60, 52.5, 7.6]);
    for (const [y1, y0, w] of spans) {
      if (isMain && y1 === yards[2][0]) { /* topsail above the crow's nest */ }
      const s = sailMesh(w, y1 - y0, 1.6 + w * 0.05); s.position.set(0, (y1 + y0) / 2 - DECK * 0, 1.2); s.userData.mast = z; g.add(s); bendSail(s);
      if (full) sails.push(s);
    }
    // pennant
    const flag = new THREE.Mesh(new THREE.PlaneGeometry(4, 0.9, 10, 1), std('#c0262c', { side: THREE.DoubleSide, roughness: 0.8 }));
    flag.geometry.translate(2, 0, 0); flag.position.set(0, H + 0.2, 0); flag.userData.base = Float32Array.from(flag.geometry.attributes.position.array); g.add(flag);
    g.userData.flag = flag;
    return g;
  }

  function house(parent, x, z, w, d, h, wallC, roofC, seed, windows) {
    const g = new THREE.Group(); g.position.set(x, DECK, z); parent.add(g);
    const face = x > 0 ? -1 : 1;     // doors face the middle of the deck
    box(g, w, h, d, tm('plaster', wallC), 0, h / 2, 0);
    for (const s of [-1, 1]) for (const t of [-1, 1]) box(g, 0.35, h, 0.35, MAT.darkWood, s * (w / 2 - 0.1), h / 2, t * (d / 2 - 0.1));   // corner beams
    box(g, w + 0.1, 0.3, d + 0.1, MAT.darkWood, 0, h * 0.52, 0);
    // gable roof along z
    const rg = new THREE.BufferGeometry(); const rh = 2.6, ow = w / 2 + 0.5, od = d / 2 + 0.4;
    const P = [[-ow, 0, -od], [ow, 0, -od], [0, rh, -od], [-ow, 0, od], [ow, 0, od], [0, rh, od]];
    const tris = [[0, 2, 3], [3, 2, 5], [1, 4, 2], [4, 5, 2], [0, 1, 2], [3, 5, 4]];
    const pos = [], uvs = [];
    for (const tr of tris) for (const k of tr) { pos.push(...P[k]); uvs.push(P[k][2] * 1.0, Math.hypot(P[k][0], P[k][1]) * 1.0); }
    rg.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); rg.setAttribute('uv', new THREE.Float32BufferAttribute(uvs, 2)); rg.computeVertexNormals();
    const roof = mesh(rg, tm('tiles', roofC, { side: THREE.DoubleSide }), g, 0, h, 0);
    box(g, 0.9, 2.2, 0.9, tm('plaster', '#8a7a6a'), -face * w * 0.22, h + 1.8, d * 0.2);          // chimney
    // door + frame
    box(g, 0.15, 2.8, 1.6, tm('wood', '#6a3a22'), face * (w / 2 + 0.05), 1.4, 0);
    box(g, 0.2, 0.25, 2.0, MAT.darkWood, face * (w / 2 + 0.08), 2.9, 0);
    mesh(new THREE.SphereGeometry(0.09, 8, 6), MAT.gold, g, face * (w / 2 + 0.16), 1.4, 0.5);
    // windows: frame + pane (panes shatter later)
    const r = rnd(seed);
    for (const [wy, wz] of [[h * 0.75, -d * 0.28], [h * 0.75, d * 0.28], [h * 0.28, d * 0.3]]) {
      box(g, 0.2, 1.35, 1.35, MAT.darkWood, face * (w / 2 + 0.05), wy, wz);
      const pane = mesh(new THREE.PlaneGeometry(1.1, 1.1), MAT.glass, g, face * (w / 2 + 0.17), wy, wz, false); pane.rotation.y = face * Math.PI / 2;
      box(g, 0.24, 1.1, 0.08, MAT.darkWood, face * (w / 2 + 0.12), wy, wz); box(g, 0.24, 0.08, 1.1, MAT.darkWood, face * (w / 2 + 0.12), wy, wz);
      box(g, 0.5, 0.3, 1.4, MAT.midWood, face * (w / 2 + 0.3), wy - 0.8, wz);                       // flower box
      for (let k = 0; k < 4; k++) mesh(new THREE.SphereGeometry(0.2, 8, 6), std(['#e84393', '#ffd23f', '#ff6a3d', '#c77dff'][(k + seed) % 4]), g, face * (w / 2 + 0.35), wy - 0.55, wz - 0.5 + k * 0.33, false);
      if (windows) windows.push({ pane, house: g, local: new THREE.Vector3(face * (w / 2 + 0.2), wy, wz), n: face });
    }
    // a lantern by the door and a little sign
    mesh(new THREE.BoxGeometry(0.35, 0.5, 0.35), std('#ffcf7a', { emissive: '#ffb347', emissiveIntensity: 1.6 }), g, face * (w / 2 + 0.35), 3.2, -1.3, false);
    if (r() > 0.4) { const s = box(g, 0.1, 0.8, 1.4, tm('wood', '#c99a5a'), face * (w / 2 + 0.9), 3.6, 1.6); rope(g, [face * (w / 2 + 0.9), 4.0, 1.0], [face * (w / 2), 4.4, 1.0], 0.03); }
    return g;
  }

  const windows = [], cannons = [], crates = [], chickens = [];
  let mainMast, rack, harpoonRack, bellG, net;
  function buildShip(parent, full) {
    mesh(HULL_G, MAT.hullWood, parent);
    mesh(DECK_G, MAT.deck, parent, 0, DECK, 0);
    // gunwale rail + posts
    const railPts = []; for (let z = -46; z <= 46.5; z += 2.2) railPts.push(z);
    for (const s of [1, -1]) for (const z of railPts) box(parent, 0.3, 1.2, 0.3, MAT.darkWood, s * hullHalfWidth(z) * prof(7.6) * 0.97, 8.15, z, false);
    for (const s of [1, -1]) for (let k = 0; k < railPts.length - 1; k++) {
      const z0 = railPts[k], z1 = railPts[k + 1];
      rope(parent, [s * hullHalfWidth(z0) * prof(7.6) * 0.97, 8.8, z0], [s * hullHalfWidth(z1) * prof(7.6) * 0.97, 8.8, z1], 0.2, MAT.midWood);
    }
    // bowsprit + figurehead
    const bs = mesh(new THREE.CylinderGeometry(0.4, 0.7, 26, 10), MAT.mast, parent, 0, 13, 52); bs.rotation.x = Math.PI / 2 - 0.35;
    mesh(new THREE.SphereGeometry(1.1, 16, 12), MAT.gold, parent, 0, 7.6, 46.6);
    // stern castle + quarterdeck
    const QZ0 = -46, QZ1 = -30, QH = 11.5;
    box(parent, 2 * hullHalfWidth(-46) * 0.98, QH - DECK, QZ1 - QZ0, MAT.midWood, 0, (QH + DECK) / 2, (QZ0 + QZ1) / 2);
    box(parent, 2 * hullHalfWidth(-46) * 1.0, 0.4, QZ1 - QZ0 + 0.6, MAT.deck, 0, QH + 0.2, (QZ0 + QZ1) / 2);
    for (let x = -10; x <= 10; x += 2) box(parent, 0.25, 1.1, 0.25, MAT.darkWood, x, QH + 0.95, QZ1 + 0.1, false);
    rope(parent, [-10.3, QH + 1.5, QZ1 + 0.1], [10.3, QH + 1.5, QZ1 + 0.1], 0.18, MAT.midWood);
    box(parent, 2.4, 3.6, 0.3, tm('wood', '#4a2a18'), 0, DECK + 1.8, QZ1 + 0.1);                             // cabin door
    box(parent, 3.0, 0.35, 0.5, MAT.gold, 0, DECK + 3.75, QZ1 + 0.2);
    for (const s of [-1, 1]) {
      box(parent, 1.7, 1.7, 0.25, MAT.darkWood, s * 6.5, DECK + 3.0, QZ1 + 0.1);
      const pane = mesh(new THREE.PlaneGeometry(1.35, 1.35), MAT.glass, parent, s * 6.5, DECK + 3.0, QZ1 + 0.26, false);
      windows.push({ pane, house: parent, local: new THREE.Vector3(s * 6.5, DECK + 3.0, QZ1 + 0.3), n: 0, nz: 1 });
      mesh(new THREE.BoxGeometry(0.4, 0.6, 0.4), std('#ffcf7a', { emissive: '#ffb347', emissiveIntensity: 1.8 }), parent, s * 1.8, DECK + 3.4, QZ1 + 0.4, false);
      for (let k = 0; k < 6; k++) box(parent, 2.4, 0.4, 0.9, MAT.lightWood, s * 8.6, DECK + 0.45 + k * 0.92, QZ1 + 5.2 - k * 0.92);   // stairs up
    }
    // the steering wheel
    const wheel = new THREE.Group(); wheel.position.set(0, QH + 3, -38); parent.add(wheel);
    mesh(new THREE.TorusGeometry(1.5, 0.13, 8, 32), MAT.midWood, wheel);
    for (let k = 0; k < 8; k++) { const sp = mesh(new THREE.CylinderGeometry(0.07, 0.07, 3.8, 6), MAT.midWood, wheel); sp.rotation.z = k * Math.PI / 8; }
    box(parent, 0.6, 2.6, 0.6, MAT.darkWood, 0, QH + 1.5, -38.4);
    // masts
    mainMast = buildMast(parent, MASTS.main, full, true);
    buildMast(parent, MASTS.fore, full, false); buildMast(parent, MASTS.mizzen, full, false);
    // rigging: shrouds from each mast to the rails
    for (const [k, m] of Object.entries(MASTS)) {
      const top = k === 'main' ? 49 : m.top - 8;
      for (const s of [1, -1]) for (let i = 0; i < 4; i++) {
        const z = m.z - 3 + i * 1.6, x = s * hullHalfWidth(z) * 0.95;
        if (k !== 'main') rope(parent, [s * 0.6, top, m.z], [x, 8.8, z], 0.06);
      }
    }
    rope(parent, [0, MASTS.fore.top - 2, MASTS.fore.z], [0, 16, 60], 0.08);
    rope(parent, [0, MASTS.main.top - 4, MASTS.main.z], [0, MASTS.fore.top - 6, MASTS.fore.z], 0.08);
    rope(parent, [0, MASTS.mizzen.top - 3, MASTS.mizzen.z], [0, 40, MASTS.main.z], 0.08);
    // bunting between the masts
    const flagG = new THREE.BufferGeometry(); flagG.setAttribute('position', new THREE.Float32BufferAttribute([-0.35, 0, 0, 0.35, 0, 0, 0, -0.8, 0], 3)); flagG.computeVertexNormals();
    const bunt = new THREE.InstancedMesh(flagG, new THREE.MeshStandardMaterial({ side: THREE.DoubleSide, roughness: 0.8 }), 80); let bi = 0;
    const m4 = new THREE.Matrix4(), cc = new THREE.Color();
    for (const [z0, z1, y] of [[-18, 2, 17], [2, 24, 17]]) for (const sx of [-5, 5]) {
      rope(parent, [sx * 0.2, y + 1, z0 + 0.8], [sx, y - 2, (z0 + z1) / 2], 0.03); rope(parent, [sx, y - 2, (z0 + z1) / 2], [sx * 0.2, y + 1, z1 - 0.8], 0.03);
      for (let k = 1; k < 10 && bi < 80; k++) {
        const u = k / 10, z = lerp(z0 + 0.8, z1 - 0.8, u), yy = y + 1 - 3 * Math.sin(Math.PI * u), xx = lerp(sx * 0.2, sx, Math.sin(Math.PI * u));
        m4.makeRotationY(Math.PI / 2).setPosition(xx, yy, z); bunt.setMatrixAt(bi, m4); bunt.setColorAt(bi, cc.set(['#ffd23f', '#e84393', '#2e86c1', '#229954', '#ff6a3d'][bi % 5])); bi++;
      }
    }
    bunt.count = bi; parent.add(bunt);
    if (!full) { for (const [x, z] of [[6.8, -12], [-6.8, -4], [6.8, 8], [-6.8, 16]]) { box(parent, 5, 5, 5, tm('plaster', '#e8c8a0'), x, DECK + 2.5, z); } return; }

    // crow's nest on the main mast (mast-local y = 44 -> world 50), the bell
    const nest = new THREE.Group(); nest.position.set(0, W.nestY - DECK, 0); mainMast.add(nest);
    mesh(new THREE.CylinderGeometry(2.6, 2.0, 0.5, 24), MAT.midWood, nest, 0, -0.25, 0);
    const wall = mesh(new THREE.CylinderGeometry(2.6, 2.6, 1.5, 24, 1, true), tm('wood', '#7a4e30', { side: THREE.DoubleSide }), nest, 0, 0.75, 0);
    mesh(new THREE.TorusGeometry(2.6, 0.14, 6, 28), MAT.darkWood, nest, 0, 1.5, 0).rotation.x = Math.PI / 2;
    for (const s of [1, -1]) for (let i = 0; i < 4; i++) { const z = MASTS.main.z - 3 + i * 1.6, x = s * hullHalfWidth(z) * 0.95; rope(nest, [s * 2.3, 0, -1.5 + i], [x, 8.8 - W.nestY, z - MASTS.main.z], 0.06); }
    bellG = new THREE.Group(); bellG.position.set(1.9, 2.6, 0.8); nest.add(bellG);
    rope(nest, [1.9, 1.5, 0.8], [1.9, 2.7, 0.8], 0.05, MAT.iron);
    const bellM = new THREE.LatheGeometry([[0.05, 0], [0.38, -0.15], [0.48, -0.7], [0.62, -0.95], [0.6, -1.0], [0, -1.0]].map(([x, y]) => new THREE.Vector2(x, y)), 20);
    mesh(bellM, std('#c9a040', { metalness: 1, roughness: 0.25 }), bellG);
    const bellRope = rope(bellG, [0, -0.9, 0], [0, -2.4, 0], 0.05); bellG.userData.rope = bellRope;
    // cannons: six on each side
    for (const s of [1, -1]) for (const z of [-25, -15, -5, 7, 17, 27]) {
      const c = new THREE.Group(); const x = s * (hullHalfWidth(z) - 2.2); c.position.set(x, DECK, z); parent.add(c);
      box(c, 1.6, 0.7, 1.4, MAT.midWood, 0, 0.6, 0);
      for (const a of [-0.55, 0.55]) for (const b of [-0.6, 0.6]) { const wh = mesh(new THREE.CylinderGeometry(0.38, 0.38, 0.2, 14), MAT.darkWood, c, a, 0.38, b); wh.rotation.x = Math.PI / 2; }
      const barrel = mesh(new THREE.CylinderGeometry(0.33, 0.45, 3.2, 14), MAT.iron, c, s * 1.0, 1.25, 0); barrel.rotation.z = -s * Math.PI / 2;
      mesh(new THREE.TorusGeometry(0.4, 0.08, 6, 14), MAT.iron, c, s * 2.55, 1.25, 0).rotation.y = Math.PI / 2;
      const balls = [[-0.2, 0.25, 1.2], [0.25, 0.25, 1.2], [0, 0.6, 1.2]]; for (const b of balls) mesh(new THREE.SphereGeometry(0.28, 10, 8), MAT.iron, c, b[0], b[1], b[2]);
      cannons.push({ g: c, side: s, z, muzzle: new THREE.Vector3(x + s * 2.7, DECK + 1.25, z), barrel });
    }
    // houses between the masts
    const walls = ['#f2d6a0', '#e8b4a0', '#a8d0e0', '#f0e6c8', '#c8e0b0', '#f4c27a', '#d8b8e0', '#e0d0b8'], roofs = ['#b04a3a', '#3a6a8a', '#8a4a2a', '#5a7a3a'];
    let k = 0;
    for (const z of [-12, -4.2, 8, 16]) for (const s of [1, -1]) { house(parent, s * 6.9, z, 5.2, 5.6, 5.0 + (k % 3) * 0.6, walls[k % 8], roofs[k % 4], k + 3, windows); k++; }
    // laundry lines between houses across the aisle
    // clothes are real shapes (shirts and trousers) hung by pegs; flat rectangles read as stray squares on screen
    const shirtS = new THREE.Shape([[-0.45, 0], [-0.75, -0.2], [-0.6, -0.45], [-0.32, -0.32], [-0.32, -1.05], [0.32, -1.05], [0.32, -0.32], [0.6, -0.45], [0.75, -0.2], [0.45, 0], [0.15, -0.1], [-0.15, -0.1]].map(([x, y]) => new THREE.Vector2(x, y)));
    const pantsS = new THREE.Shape([[-0.36, 0], [0.36, 0], [0.4, -1.15], [0.1, -1.15], [0, -0.45], [-0.1, -1.15], [-0.4, -1.15]].map(([x, y]) => new THREE.Vector2(x, y)));
    const shirtG = new THREE.ShapeGeometry(shirtS), pantsG = new THREE.ShapeGeometry(pantsS);
    for (const z of [-8.1, 12]) { rope(parent, [-4.3, 10.8, z], [4.3, 10.8, z], 0.06);
      for (let i = 0; i < 5; i++) { const x = -3.2 + i * 1.6, sag = 0.12 * (1 - ((x / 4.3) ** 2));
        const cl = mesh(i % 2 ? pantsG : shirtG, std(['#f2f2f2', '#2e86c1', '#e84393', '#ffd23f', '#229954'][i], { side: THREE.DoubleSide, roughness: 0.9 }), parent, x, 10.78 - sag, z, false); cl.rotation.z = (i - 2) * 0.04;
        for (const px of [-0.3, 0.3]) box(parent, 0.07, 0.22, 0.07, MAT.darkWood, x + px, 10.82 - sag, z); } }
    // the market at the bow: stalls with striped awnings, crates, barrels, apples
    const stripe = (() => { const c = document.createElement('canvas'); c.width = 256; c.height = 16; const g = c.getContext('2d');
      for (let i = 0; i < 8; i++) { g.fillStyle = i % 2 ? '#f4efe4' : '#c0262c'; g.fillRect(i * 32, 0, 32, 16); }
      const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t; })();
    const stripe2 = stripe.clone(); stripe2.needsUpdate = true;
    for (const [x, z, rot, col] of [[-6.2, 31, 0.15, '#c0262c'], [6.0, 36.5, -0.2, '#2e86c1'], [-4.5, 40.5, 0.3, '#229954']]) {
      const st = new THREE.Group(); st.position.set(x, DECK, z); st.rotation.y = rot; parent.add(st);
      box(st, 4.2, 0.25, 2.2, MAT.lightWood, 0, 2.2, 0);
      for (const a of [-1.9, 1.9]) for (const b of [-0.9, 0.9]) box(st, 0.2, 2.2, 0.2, MAT.darkWood, a, 1.1, b);
      for (const a of [-1.9, 1.9]) box(st, 0.18, 4.6, 0.18, MAT.darkWood, a, 2.3, -1.0);
      const aw = mesh(new THREE.PlaneGeometry(4.8, 2.8), new THREE.MeshStandardMaterial({ map: stripe, side: THREE.DoubleSide, roughness: 0.8, color: col === '#c0262c' ? '#ffffff' : col }), st, 0, 4.4, 0.2); aw.rotation.x = -Math.PI / 2 + 0.45;
      crates.push({ g: st, kind: 'stall' });
    }
    // crates and barrels in the market (these explode when the tentacle lands)
    const crateM = tm('wood', '#b08050'), barrelM = tm('wood', '#8a5a36');
    const r = rnd(42);
    for (let i = 0; i < 9; i++) {
      const cx = -2 + r() * 8 - 3, cz = 30 + r() * 9, sz = 1.2 + r() * 0.5;
      const g = new THREE.Group(); g.position.set(cx, DECK, cz); parent.add(g);
      if (i % 3) { box(g, sz, sz, sz, crateM, 0, sz / 2, 0); box(g, sz + 0.06, 0.18, sz + 0.06, MAT.darkWood, 0, sz * 0.15, 0); box(g, sz + 0.06, 0.18, sz + 0.06, MAT.darkWood, 0, sz * 0.85, 0);
        if (i % 2) for (let a = 0; a < 6; a++) mesh(new THREE.SphereGeometry(0.2, 10, 8), std('#c0262c', { roughness: 0.4 }), g, -sz * 0.3 + (a % 3) * sz * 0.3, sz + 0.15, -0.2 + Math.floor(a / 3) * 0.4, false);
      } else { mesh(new THREE.CylinderGeometry(0.62, 0.62, 1.5, 16), barrelM, g, 0, 0.75, 0); for (const yy of [0.3, 1.2]) mesh(new THREE.TorusGeometry(0.63, 0.05, 6, 16), MAT.iron, g, 0, yy, 0).rotation.x = Math.PI / 2; }
      crates.push({ g, kind: 'crate', c: new THREE.Vector3(cx, DECK + sz / 2, cz) });
    }
    // general clutter along the deck
    for (let i = 0; i < 18; i++) {
      const s = i % 2 ? 1 : -1, z = -26 + r() * 50, x = s * (hullHalfWidth(z) - 1.2 - r() * 0.6);
      if (cannons.some(c => Math.abs(c.z - z) < 2.6)) continue;
      if (r() > 0.5) mesh(new THREE.CylinderGeometry(0.55, 0.55, 1.3, 14), barrelM, parent, x, DECK + 0.65, z);
      else { const t = mesh(new THREE.TorusGeometry(0.55, 0.22, 8, 16), MAT.rope, parent, x, DECK + 0.2, z); t.rotation.x = Math.PI / 2; }
    }
    // the harpoon rack on the cabin wall
    harpoonRack = new THREE.Group(); harpoonRack.position.set(3.6, DECK + 3.0, QZ1 + 0.35); parent.add(harpoonRack);
    box(harpoonRack, 0.3, 0.3, 0.4, MAT.darkWood, -1.4, -0.3, 0); box(harpoonRack, 0.3, 0.3, 0.4, MAT.darkWood, 1.4, -0.3, 0);
    // the cargo net hanging over the deck
    const ng = new THREE.PlaneGeometry(7, 6, 14, 12); ng.rotateX(-Math.PI / 2); ng.userData.base = Float32Array.from(ng.attributes.position.array);
    const netTex = (() => { const c = document.createElement('canvas'); c.width = c.height = 128; const g = c.getContext('2d'); g.strokeStyle = '#d8c090'; g.lineWidth = 10;
      g.beginPath(); for (let i = 0; i <= 128; i += 32) { g.moveTo(i, 0); g.lineTo(i, 128); g.moveTo(0, i); g.lineTo(128, i); } g.stroke();
      const t = new THREE.CanvasTexture(c); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(5, 4); return t; })();
    net = mesh(ng, new THREE.MeshStandardMaterial({ map: netTex, alphaTest: 0.5, side: THREE.DoubleSide, roughness: 0.9, color: '#e8d4a0' }), parent, ...W.net);
    for (const [a, b] of [[-3.5, -3], [3.5, -3], [-3.5, 3], [3.5, 3]]) rope(parent, [W.net[0] + a, W.net[1], W.net[2] + b], [W.net[0] + a * 0.3, W.net[1] + 7, W.net[2] + b * 0.3], 0.04);
  }
  buildShip(ship, true);

  // other ship-villages on the horizon
  const fleet = [];
  for (const [x, z, ry, sc] of [[-260, 420, 0.6, 1], [320, 640, -0.4, 1], [-520, -260, 1.9, 1], [600, -120, 2.6, 1], [140, 1100, 0.2, 1]]) {
    const g = new THREE.Group(); buildShip(g, false); g.position.set(x, 0, z); g.rotation.y = ry; g.scale.setScalar(sc); scene.add(g); fleet.push(g);
  }

  // ---------------- particles (all deterministic in t) ----------------
  const R0 = rnd(7);
  function pool(geom, mat, list, castShadow = false) {
    const m = new THREE.InstancedMesh(geom, mat, list.length); m.count = list.length; m.frustumCulled = false; m.castShadow = castShadow; m.userData.list = list; return m;
  }
  const v3 = (a, b, c) => new THREE.Vector3(a, b, c);
  // spray: water droplets thrown up by splashes
  const sprayList = [];
  function splashAt(t0, x, z, n, power = 1, y = 0) { for (let i = 0; i < n; i++) { const a = R0() * 6.283, sp = (2 + R0() * 6) * power; sprayList.push({ t0: t0 + R0() * 0.15, p: v3(x + Math.cos(a) * R0() * 2 * power, y, z + Math.sin(a) * R0() * 2 * power), v: v3(Math.cos(a) * sp * 0.5, 6 + R0() * 12 * power, Math.sin(a) * sp * 0.5), life: 2.2, s: 0.18 + R0() * 0.35 * power }); } }
  // wood splinters from the crates, apples, glass shards, bubbles
  const woodList = [], appleList = [], glassList = [], bubbleList = [];
  const crateHit = BT.slam;
  for (const c of crates) if (c.kind === 'crate') for (let i = 0; i < 9; i++) {
    const a = R0() * 6.283, sp = 3 + R0() * 9; woodList.push({ t0: crateHit + R0() * 0.08, p: c.c.clone().add(v3(R0() - 0.5, R0() - 0.5, R0() - 0.5)), v: v3(Math.cos(a) * sp, 5 + R0() * 9, Math.sin(a) * sp), life: 99, s: 1, spin: v3(R0() * 9, R0() * 9, R0() * 9), floor: DECK + 0.08 });
  }
  for (let i = 0; i < 70; i++) { const a = R0() * 6.283, sp = 2 + R0() * 7; appleList.push({ t0: crateHit + R0() * 0.1, p: v3(-1 + R0() * 4, DECK + 1.2, 31 + R0() * 7), v: v3(Math.cos(a) * sp, 3 + R0() * 7, Math.sin(a) * sp - 2), life: 99, s: 1, floor: DECK + 0.22, roll: true }); }
  for (const wdw of windows) for (let i = 0; i < 10; i++) {
    const n = wdw.n ? v3(wdw.n, 0, 0) : v3(0, 0, 1);
    glassList.push({ t0: BT.windows + R0() * 0.25, local: wdw, off: v3((R0() - 0.5) * 0.9, (R0() - 0.5) * 0.9, (R0() - 0.5) * 0.9), v: n.clone().multiplyScalar(4 + R0() * 6).add(v3((R0() - 0.5) * 4, 2 + R0() * 4, (R0() - 0.5) * 4)), life: 3, s: 0.4 + R0() * 0.5, spin: v3(R0() * 12, R0() * 12, R0() * 12), floor: DECK + 0.05 });
  }
  for (let i = 0; i < 160; i++) bubbleList.push({ t0: BT.sink + R0() * 4, p: v3(24 + (R0() - 0.5) * 30, -1.5, 21 + (R0() - 0.5) * 36), v: v3(0, 1.5 + R0() * 2, 0), life: 1.2, s: 0.3 + R0() * 0.9, bub: true });
  for (let i = 0; i < 140; i++) bubbleList.push({ t0: BT.rise2 + R0() * (BT.face - BT.rise2 + 3), p: v3(24 + (R0() - 0.5) * 22, -1.5, 22 + (R0() - 0.5) * 22), v: v3(0, 1.5 + R0() * 2, 0), life: 1.0, s: 0.25 + R0() * 0.7, bub: true });
  // splashes: tentacles breaking the surface, the slam, the head, the sinking
  splashAt(BT.rise, 29, 34, 70, 1.4); splashAt(BT.slam, 28, 34, 40, 1.0); splashAt(BT.head, 30, 21, 120, 2.2); splashAt(BT.sink, 30, 21, 90, 1.6);
  splashAt(BT.wrap - 0.6, -26, 4, 50, 1.2); splashAt(BT.fire - 1.0, 30, -6, 40, 1.0); splashAt(BT.slam - 0.5, -30, 26, 40, 1.0); splashAt(BT.pip - 2.0, 29, 8, 40, 1.0);
  const sprayM = pool(new THREE.IcosahedronGeometry(1, 0), new THREE.MeshStandardMaterial({ color: '#eaf6ff', roughness: 0.2, transparent: true, opacity: 0.85 }), sprayList);
  const woodM = pool(new THREE.BoxGeometry(0.15, 0.12, 0.9), tm('wood', '#b08050'), woodList, true);
  const appleM = pool(new THREE.SphereGeometry(0.2, 10, 8), std('#c0262c', { roughness: 0.4 }), appleList, true);
  const glassM = pool((() => { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute([0, 0.3, 0, -0.2, -0.2, 0, 0.25, -0.15, 0], 3)); g.computeVertexNormals(); return g; })(),
    new THREE.MeshStandardMaterial({ color: '#d8f0ff', emissive: '#a0d0ff', emissiveIntensity: 0.6, metalness: 0.5, roughness: 0.05, side: THREE.DoubleSide }), glassList);
  const bubbleM = pool(new THREE.SphereGeometry(1, 12, 8), new THREE.MeshStandardMaterial({ color: '#d0fff0', emissive: '#30ff90', emissiveIntensity: 0.0, transparent: true, opacity: 0.55, roughness: 0.05 }), bubbleList);
  ship.add(sprayM, woodM, appleM, glassM, bubbleM);
  const m4 = new THREE.Matrix4(), qq = new THREE.Quaternion(), ee = new THREE.Euler(), sv = new THREE.Vector3(), tv = new THREE.Vector3();
  function ballistic(pt, dt, g = 30) {
    tv.copy(pt.p).addScaledVector(pt.v, dt); tv.y -= 0.5 * g * dt * dt;
    if (pt.floor !== undefined && tv.y < pt.floor) {
      const a = 0.5 * g, b = -pt.v.y, c = pt.floor - pt.p.y;             // time it hit the deck
      const th = (-b + Math.sqrt(Math.max(0, b * b - 4 * a * c))) / (2 * a); const after = dt - th;
      const hx = pt.p.x + pt.v.x * th, hz = pt.p.z + pt.v.z * th, k = pt.roll ? 0.9 : 3.5;
      const f = (1 - Math.exp(-k * after)) / k;
      tv.set(hx + pt.v.x * 0.55 * f, pt.floor + (pt.roll ? Math.abs(Math.sin(after * 9)) * Math.exp(-after * 4) * 0.5 : 0), hz + pt.v.z * 0.55 * f);
      return Math.min(th, dt);
    }
    return dt;
  }
  function updatePool(m, t, place) {
    const L = m.userData.list;
    for (let i = 0; i < L.length; i++) {
      const p = L[i], dt = t - p.t0;
      if (dt < 0 || dt > p.life) { m4.makeScale(0, 0, 0); m.setMatrixAt(i, m4); continue; }
      place(p, dt); m.setMatrixAt(i, m4);
    }
    m.instanceMatrix.needsUpdate = true;
  }

  // gulls
  const GN = 44, gullList = [];
  for (let i = 0; i < GN; i++) gullList.push({ r: 8 + R0() * 22, y: 18 + R0() * 40, ph: R0() * 6.28, sp: 0.25 + R0() * 0.2, dir: R0() > 0.5 ? 1 : -1, away: v3((R0() - 0.5) * 2, 0.5 + R0() * 0.6, (R0() - 0.5) * 2).normalize() });
  const gullBody = new THREE.InstancedMesh(new THREE.CapsuleGeometry(0.16, 0.6, 4, 8).rotateX(Math.PI / 2), std('#f4f4f2'), GN);
  const wingG = new THREE.BoxGeometry(1.1, 0.04, 0.38).translate(0.55, 0, 0);
  const gullWL = new THREE.InstancedMesh(wingG, std('#e8e8e8'), GN), gullWR = new THREE.InstancedMesh(wingG, std('#e8e8e8'), GN);
  for (const g of [gullBody, gullWL, gullWR]) { g.frustumCulled = false; ship.add(g); }
  const wq = new THREE.Quaternion(), wq2 = new THREE.Quaternion(), pp = new THREE.Vector3();
  function updateGulls(t) {
    const away = Math.max(0, t - BT.gulls);
    for (let i = 0; i < GN; i++) {
      const g = gullList[i], a = g.ph + t * g.sp * g.dir;
      let x = Math.cos(a) * g.r, z = 2 + Math.sin(a) * g.r, y = g.y + Math.sin(t * 0.7 + i) * 1.5;
      let head = a + g.dir * Math.PI / 2;
      let flap = Math.sin(t * 3 + i) * 0.25 + 0.1;
      if (away > 0) { const d = away * away * 6 + away * 8; x += g.away.x * d; y += g.away.y * d; z += g.away.z * d; head = Math.atan2(g.away.x, g.away.z) - Math.PI / 2; flap = Math.sin(t * 22 + i) * 0.8; }
      if (away > 9) { m4.makeScale(0, 0, 0); gullBody.setMatrixAt(i, m4); gullWL.setMatrixAt(i, m4); gullWR.setMatrixAt(i, m4); continue; }
      wq.setFromAxisAngle(up, -head); pp.set(x, y, z);
      m4.compose(pp, wq, sv.set(1.8, 1.8, 1.8)); gullBody.setMatrixAt(i, m4);
      wq2.setFromEuler(ee.set(0, 0, flap)); m4.compose(pp, wq.clone().multiply(wq2), sv.set(1.8, 1.8, 1.8)); gullWL.setMatrixAt(i, m4);
      wq2.setFromEuler(ee.set(0, Math.PI, flap)); m4.compose(pp, wq.clone().multiply(wq2), sv.set(1.8, 1.8, 1.8)); gullWR.setMatrixAt(i, m4);
    }
    for (const g of [gullBody, gullWL, gullWR]) g.instanceMatrix.needsUpdate = true;
  }

  // chickens (little blocky ones), wandering until the attack, then running in panic
  const chickenG = new THREE.Group(); ship.add(chickenG);
  for (let i = 0; i < 6; i++) {
    const c = new THREE.Group();
    mesh(new THREE.BoxGeometry(0.55, 0.5, 0.75), std(i % 3 ? '#f4f0e6' : '#b8743a'), c, 0, 0.55, 0);
    mesh(new THREE.BoxGeometry(0.35, 0.38, 0.35), std(i % 3 ? '#f4f0e6' : '#b8743a'), c, 0, 0.95, 0.35);
    mesh(new THREE.BoxGeometry(0.1, 0.18, 0.22), std('#d0262c'), c, 0, 1.2, 0.35);
    mesh(new THREE.BoxGeometry(0.12, 0.1, 0.18), std('#f0b020'), c, 0, 0.92, 0.58);
    mesh(new THREE.BoxGeometry(0.4, 0.35, 0.12), std(i % 3 ? '#e8e4da' : '#8a5428'), c, 0, 0.7, -0.4);
    for (const s of [-1, 1]) mesh(new THREE.BoxGeometry(0.06, 0.3, 0.06), std('#f0b020'), c, s * 0.12, 0.15, 0);
    c.scale.setScalar(1.4); c.userData = { ph: i * 1.3, lane: [-2.2, 1.6, -0.8, 2.4, 0.4, -1.6][i], z0: [-2, 10, 20, 4, -8, 14][i] };
    chickenG.add(c); chickens.push(c);
  }
  function updateChickens(t) {
    for (const c of chickens) {
      const { ph, lane, z0 } = c.userData; const panic = t > BT.slam ? 1 : 0;
      const sp = panic ? 6 : 1.4, z = z0 + Math.sin(t * 0.3 + ph) * 3 + (panic ? -((t - BT.slam) * sp) % 40 : 0) + (t > BT.slam ? 0 : 0);
      const zz = ((z + 26) % 52 + 52) % 52 - 26;
      c.position.set(lane + Math.sin(t * 0.7 + ph) * (panic ? 1.5 : 0.6), DECK + Math.abs(Math.sin(t * (panic ? 18 : 9) + ph)) * (panic ? 0.35 : 0.12), zz);
      c.rotation.y = panic ? Math.PI + Math.sin(t * 5 + ph) * 0.4 : Math.cos(t * 0.3 + ph) > 0 ? 0 : Math.PI;
    }
  }

  // cannon smoke + muzzle flashes
  const smokeTex = (() => { const c = document.createElement('canvas'); c.width = c.height = 128; const g = c.getContext('2d'); const gr = g.createRadialGradient(64, 64, 0, 64, 64, 64);
    gr.addColorStop(0, 'rgba(255,255,255,0.9)'); gr.addColorStop(0.5, 'rgba(240,240,240,0.5)'); gr.addColorStop(1, 'rgba(255,255,255,0)'); g.fillStyle = gr; g.fillRect(0, 0, 128, 128); return new THREE.CanvasTexture(c); })();
  const starTex = starTexture();
  const fires = cannons.map((c, i) => ({ c, t0: BT.fire + i * 0.09 + (i % 3) * 0.02 }));
  const puffs = [];
  for (const f of fires) for (let k = 0; k < 5; k++) {
    const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: smokeTex, color: '#d8d4cc', transparent: true, depthWrite: false, opacity: 0 }));
    s.userData = { f, k, dir: v3(f.c.side * (1 + R0()), 0.3 + R0() * 0.4, (R0() - 0.5) * 0.8) }; ship.add(s); puffs.push(s);
  }
  const flashS = fires.map(f => { const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: starTex, color: new THREE.Color(4, 2.4, 0.8), blending: THREE.AdditiveBlending, depthWrite: false, transparent: true })); s.position.copy(f.c.muzzle); ship.add(s); return s; });
  // the cannonballs: fly at a tentacle, bounce off, drop into the sea
  const ballM = new THREE.InstancedMesh(new THREE.SphereGeometry(0.6, 12, 10), MAT.iron, fires.length); ballM.frustumCulled = false; ballM.castShadow = true; ship.add(ballM);

  // ---------------- the kraken ----------------
  const kTex = (() => {      // skin: purple-red, darker spots, pale sucker side (v in 0.55..0.95)
    const c = document.createElement('canvas'); c.width = 1024; c.height = 256; const g = c.getContext('2d');
    const gr = g.createLinearGradient(0, 0, 0, 256); gr.addColorStop(0, '#b83a5e'); gr.addColorStop(0.45, '#d8506a'); gr.addColorStop(0.55, '#f0a898'); gr.addColorStop(0.95, '#f8c0b0'); gr.addColorStop(1, '#b83a5e');
    g.fillStyle = gr; g.fillRect(0, 0, 1024, 256);
    const r = rnd(3);
    for (let i = 0; i < 600; i++) { g.fillStyle = `rgba(90,10,40,${0.2 + r() * 0.35})`; g.beginPath(); g.arc(r() * 1024, r() * 120, 2 + r() * 8, 0, 7); g.fill(); }
    for (let x = 12; x < 1024; x += 26) for (const y of [165, 205]) { const yy = y + ((x / 26) % 2) * 12;
      g.fillStyle = '#f4c4b8'; g.beginPath(); g.arc(x, yy, 10, 0, 7); g.fill(); g.fillStyle = '#b86a6a'; g.beginPath(); g.arc(x, yy, 5, 0, 7); g.fill(); }
    const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.wrapS = THREE.RepeatWrapping; return t; })();
  const kMat = new THREE.MeshPhysicalMaterial({ map: kTex, roughness: 0.4, clearcoat: 1, clearcoatRoughness: 0.12, emissive: '#3a0818', emissiveIntensity: 0.6 });
  // suckers: real 3D cups in two staggered rows along the pale underside of every tentacle
  const suckGeo = new THREE.LatheGeometry([[0, 0.12], [0.5, 0.16], [0.78, 0.02], [0.98, 0.18], [1.0, 0.34], [0.86, 0.42], [0.62, 0.3], [0.3, 0.2], [0, 0.18]].map(([x, y]) => new THREE.Vector2(x, y)), 20);
  const suckMat = new THREE.MeshPhysicalMaterial({ color: '#f4bcae', roughness: 0.35, clearcoat: 1, clearcoatRoughness: 0.15, emissive: '#3a1010', emissiveIntensity: 0.4 });
  const SUCK_N = 46, UP = new THREE.Vector3(0, 1, 0);
  class Tentacle {
    constructor(r0, suck, segs = 90, rad = 18) {
      this.r0 = r0 * 1.45; this.segs = segs; this.rad = rad;
      this.suck = new THREE.Vector3(...(suck || [-1, -0.6, 0])).normalize();
      const g = new THREE.BufferGeometry(), n = (segs + 1) * (rad + 1);
      g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(n * 3), 3));
      g.setAttribute('normal', new THREE.BufferAttribute(new Float32Array(n * 3), 3));
      const uv = []; for (let i = 0; i <= segs; i++) for (let j = 0; j <= rad; j++) uv.push(i / segs * 8, j / rad);
      g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
      const idx = []; for (let i = 0; i < segs; i++) for (let j = 0; j < rad; j++) { const a = i * (rad + 1) + j, b = a + rad + 1; idx.push(a, a + 1, b, b, a + 1, b + 1); }
      g.setIndex(idx); this.mesh = new THREE.Mesh(g, kMat); this.mesh.castShadow = true; this.mesh.receiveShadow = true; this.mesh.frustumCulled = false;
      this.suckers = new THREE.InstancedMesh(suckGeo, suckMat, SUCK_N * 2); this.suckers.frustumCulled = false; this.suckers.castShadow = true;
      this.mesh.add(this.suckers);
      this.curve = new THREE.CatmullRomCurve3([v3(0, 0, 0), v3(0, 1, 0)], false, 'centripetal');
      this.S = []; this.B = []; this.C = []; this.R = [];
      for (let i = 0; i <= segs; i++) { this.S.push(new THREE.Vector3()); this.B.push(new THREE.Vector3()); this.C.push(new THREE.Vector3()); this.R.push(0); }
    }
    radius(u) { return this.r0 * (1 - u * 0.8) * (u > 0.97 ? Math.sqrt((1 - u) / 0.03) * 0.6 + 0.4 : 1); }
    set(points) {
      this.curve.points = points;
      const { segs, rad } = this, P = this.mesh.geometry.attributes.position, Nn = this.mesh.geometry.attributes.normal;
      const fr = this.curve.computeFrenetFrames(segs, false), nn = new THREE.Vector3(), AC = 0.75 * Math.PI * 2;
      for (let i = 0; i <= segs; i++) {
        const u = i / segs, c = this.C[i]; this.curve.getPointAt(u, c);
        const T = fr.tangents[i], s = this.S[i], b = this.B[i];
        // the pale sucker side faces this.suck (projected off the tangent); fall back to the frame normal
        s.copy(this.suck).addScaledVector(T, -this.suck.dot(T));
        if (s.lengthSq() < 0.04) s.copy(fr.normals[i]); else s.normalize();
        if (i > 0) { s.lerp(this.S[i - 1], 0.6).addScaledVector(T, -s.dot(T)).normalize(); }
        b.crossVectors(T, s).normalize();
        const r = this.radius(u); this.R[i] = r;
        for (let j = 0; j <= rad; j++) {
          const a = j / rad * Math.PI * 2 - AC;
          nn.copy(s).multiplyScalar(Math.cos(a)).addScaledVector(b, Math.sin(a));
          const k = i * (rad + 1) + j; P.setXYZ(k, c.x + nn.x * r, c.y + nn.y * r, c.z + nn.z * r); Nn.setXYZ(k, nn.x, nn.y, nn.z);
        }
      }
      P.needsUpdate = true; Nn.needsUpdate = true; this.mesh.geometry.computeBoundingSphere();
      const m = new THREE.Matrix4(), q = new THREE.Quaternion(), d = new THREE.Vector3(), pp = new THREE.Vector3(), sc = new THREE.Vector3();
      let n = 0;
      for (let k = 0; k < SUCK_N; k++) for (const side of [-1, 1]) {
        const u = 0.03 + (k + (side > 0 ? 0.5 : 0)) / SUCK_N * 0.92, i = Math.round(u * segs), r = this.R[i];
        const ang = side * 0.36;
        d.copy(this.S[i]).multiplyScalar(Math.cos(ang)).addScaledVector(this.B[i], Math.sin(ang));
        pp.copy(this.C[i]).addScaledVector(d, r * 0.93);
        q.setFromUnitVectors(UP, d); const z = r * 0.36; sc.set(z, z * 1.1, z);
        m.compose(pp, q, sc); this.suckers.setMatrixAt(n++, m);
      }
      this.suckers.instanceMatrix.needsUpdate = true;
    }
  }
  const tents = STORY.KRAKEN.tentacles.map(d => { const tt = new Tentacle(d.r || 1.9, d.suck); ship.add(tt.mesh); return tt; });
  // the head: a huge wet mantle with one eye facing the ship
  const head = new THREE.Group(); ship.add(head);
  const mantle = mesh(new THREE.SphereGeometry(12, 48, 32), kMat, head); mantle.scale.set(1, 1.25, 1.05);
  const mantle2 = mesh(new THREE.SphereGeometry(8, 32, 24), kMat, head, 6, 11, 0); mantle2.scale.set(1.3, 1.2, 1);
  const irisTex = (() => { const c = document.createElement('canvas'); c.width = c.height = 512; const g = c.getContext('2d');
    const gr = g.createRadialGradient(256, 256, 30, 256, 256, 256); gr.addColorStop(0, '#ffe070'); gr.addColorStop(0.6, '#e09020'); gr.addColorStop(1, '#6a3000'); g.fillStyle = gr; g.fillRect(0, 0, 512, 512);
    for (let i = 0; i < 90; i++) { const a = i / 90 * 6.283; g.strokeStyle = 'rgba(120,50,0,0.4)'; g.lineWidth = 3; g.beginPath(); g.moveTo(256 + Math.cos(a) * 60, 256 + Math.sin(a) * 60); g.lineTo(256 + Math.cos(a) * 250, 256 + Math.sin(a) * 250); g.stroke(); }
    g.fillStyle = '#0a0606'; g.beginPath(); g.ellipse(256, 256, 190, 46, 0, 0, 7); g.fill();          // horizontal slit pupil
    const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t; })();
  const brandTex = (() => { const c = document.createElement('canvas'); c.width = c.height = 512; const g = c.getContext('2d');
    g.fillStyle = '#000'; g.fillRect(0, 0, 512, 512); g.strokeStyle = '#fff'; g.fillStyle = '#fff'; g.lineWidth = 16; g.lineCap = 'round';
    g.beginPath(); g.arc(256, 225, 95, Math.PI * 0.85, Math.PI * 2.15); g.lineTo(330, 300); g.lineTo(182, 300); g.closePath(); g.stroke();   // skull outline
    g.beginPath(); g.ellipse(215, 235, 26, 30, 0, 0, 7); g.fill(); g.beginPath(); g.ellipse(297, 235, 26, 30, 0, 0, 7); g.fill();
    g.beginPath(); g.moveTo(256, 265); g.lineTo(244, 290); g.lineTo(268, 290); g.fill();
    for (let k = 0; k < 4; k++) g.fillRect(205 + k * 32, 305, 14, 36);
    for (const s of [-1, 1]) { g.beginPath(); g.moveTo(256 + s * 150, 420); g.lineTo(256 - s * 150, 120); g.stroke(); }                   // crossed bones
    for (const [x, y] of [[106, 420], [406, 420], [106, 120], [406, 120]]) { g.beginPath(); g.arc(x, y, 18, 0, 7); g.fill(); }
    const t = new THREE.CanvasTexture(c); return t; })();
  const eyeG = new THREE.Group(); head.add(eyeG); eyeG.position.set(-10.6, 3.6, 0); eyeG.rotation.y = -Math.PI / 2;
  mesh(new THREE.SphereGeometry(2.9, 32, 24), std('#f0e8d0', { roughness: 0.15 }), eyeG, 0, 0, -0.9);
  const irisMat = new THREE.MeshPhysicalMaterial({ map: irisTex, emissiveMap: brandTex, emissive: '#30ff70', emissiveIntensity: 0, roughness: 0.05, clearcoat: 1 });
  const iris = mesh(new THREE.CircleGeometry(2.2, 40), irisMat, eyeG, 0, 0, 1.95);
  const lid = new THREE.Object3D();
  const brandLight = new THREE.PointLight('#30ff70', 0, 30, 2); eyeG.add(brandLight); brandLight.position.set(0, 0, 4);
  const harpoonInEye = new THREE.Group(); eyeG.add(harpoonInEye);
  // the harpoon (one object: on the rack, in the hero's hand, then stuck in the eye)
  function harpoon() {
    const g = new THREE.Group();
    mesh(new THREE.CylinderGeometry(0.08, 0.08, 7, 8), tm('wood', '#8a5a36'), g, 0, 0, 0);
    mesh(new THREE.ConeGeometry(0.22, 1.0, 10), std('#b8c0c8', { metalness: 1, roughness: 0.25 }), g, 0, -4.0, 0).rotation.x = Math.PI;
    for (const s of [-1, 1]) { const b = mesh(new THREE.ConeGeometry(0.08, 0.6, 6), std('#b8c0c8', { metalness: 1, roughness: 0.25 }), g, s * 0.22, -3.5, 0); b.rotation.z = s * 0.6 + Math.PI; }
    rope(g, [0, 3.5, 0], [0.3, 2.5, 0.1], 0.04);
    return g;
  }
  const harp = harpoon(); harp.traverse(o => { o.castShadow = true; });
  // the captain's sword
  const sword = new THREE.Group();
  mesh(new THREE.BoxGeometry(0.12, 3.2, 0.32), std('#d8dde4', { metalness: 1, roughness: 0.2 }), sword, 0, -1.6 - 0.4, 0);
  mesh(new THREE.BoxGeometry(0.2, 0.12, 0.9), MAT.gold, sword, 0, -0.35, 0);
  mesh(new THREE.CylinderGeometry(0.09, 0.09, 0.5, 8), MAT.darkWood, sword, 0, 0, 0);

  // the rope the hero swings on, and a green light from under the water
  const swingRope = new THREE.Mesh(new THREE.CylinderGeometry(0.07, 0.07, 1, 6, 1, true), MAT.rope); swingRope.frustumCulled = false; ship.add(swingRope);
  const greenLight = new THREE.PointLight('#40ff80', 0, 60, 1.5); ship.add(greenLight);

  // ---------------- actors ----------------
  const actors = {};
  function addActor(key, src, faceOpts, tint) {
    const root = SkeletonUtils.clone(src), face = new Face(faceOpts);
    prep(root, face, tint); ship.add(root);
    const bones = {}; root.traverse(o => { if (o.isBone) bones[o.name] = o; });
    const rest = {}; for (const [n, b] of Object.entries(bones)) rest[n] = { q: b.quaternion.clone(), p: b.position.clone() };
    actors[key] = { root, bones, rest, face };
    return actors[key];
  }
  addActor('hero', loaded.lookout.scene, {});
  addActor('pip', loaded.pip.scene, {});
  addActor('captain', loaded.captain.scene, { stubble: true });
  const shirts = ['#e8e0cc', '#c0392b', '#2e86c1', '#f4d03f', '#229954', '#e84393', '#f2f2f2', '#8e44ad'];
  const vests = ['#7a3b2a', '#2a3a5a', '#4a5a2a', '#5a2a4a', '#3a2a1a', '#7a5a2a'];
  const pantsC = ['#4a5a7a', '#5a4a3a', '#2a2a30', '#7a6a50', '#3a4a3a'];
  const skins = ['#f0c8a0', '#c68e63', '#8d5a3b', '#f5d6b8', '#a86b45'];
  const hairs = ['#3a2316', '#1b1a20', '#a0522d', '#d8b060', '#6a6a6a'];
  for (let i = 0; i < 14; i++) addActor('crowd' + i, loaded.sailor.scene, { moustache: i % 4 === 1, lashes: i % 3 === 2 }, {
    cloth_shirt: shirts[i % 8], cloth_vest: vests[i % 6], canvas_pants: pantsC[i % 5], cloth_scarf: shirts[(i + 3) % 8], skin: skins[i % 5], hair_dark: hairs[i % 5] });
  actors.captain.bones.RightArm.add(sword); sword.position.set(0, -1.85, -0.1);
  const handOff = new THREE.Vector3(0, -1.85, -0.1);

  // ---------------- post ----------------
  const target = new THREE.WebGLRenderTarget(width, height, { type: THREE.HalfFloatType, samples: 4 });
  const composer = new EffectComposer(renderer, target);
  composer.addPass(new RenderPass(scene, camera));
  const gtao = new GTAOPass(scene, camera, width, height);
  gtao.updateGtaoMaterial({ radius: 0.9, distanceExponent: 1.5, thickness: 1.5, scale: 1.2, samples: 16 });
  gtao.updatePdMaterial({ lumaPhi: 10, depthPhi: 2, normalPhi: 3, radius: 3, rings: 2, samples: 16 });
  gtao.blendIntensity = 0.8; composer.addPass(gtao);
  const bokeh = new BokehPass(scene, camera, { focus: 14, aperture: 0.0008, maxblur: 0.0035 }); composer.addPass(bokeh);
  const bloom = new UnrealBloomPass(new THREE.Vector2(width, height), 0.32, 0.5, 1.0); composer.addPass(bloom);
  composer.addPass(new OutputPass());
  const grade = new ShaderPass({
    uniforms: { tDiffuse: { value: null }, amount: { value: 0.42 }, aspect: { value: width / height }, texel: { value: new THREE.Vector2(1 / width, 1 / height) }, sharpen: { value: 0.45 }, flash: { value: 0 }, fade: { value: 0 }, tint: { value: new THREE.Color(1, 1, 1) }, sat: { value: 1.1 }, flashCol: { value: new THREE.Color(1, 1, 1) } },
    vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.); }',
    fragmentShader: `uniform sampler2D tDiffuse; uniform float amount, aspect, sharpen, flash, fade, sat; uniform vec3 tint, flashCol; uniform vec2 texel; varying vec2 vUv;
      void main(){ vec4 c = texture2D(tDiffuse, vUv);
        vec3 blur = (texture2D(tDiffuse, vUv + vec2(texel.x, 0.)).rgb + texture2D(tDiffuse, vUv - vec2(texel.x, 0.)).rgb + texture2D(tDiffuse, vUv + vec2(0., texel.y)).rgb + texture2D(tDiffuse, vUv - vec2(0., texel.y)).rgb) * 0.25;
        c.rgb = clamp(c.rgb + (c.rgb - blur) * sharpen, 0., 1.);
        c.rgb = mix(c.rgb, c.rgb * c.rgb * (3. - 2. * c.rgb), 0.22);
        vec2 d = (vUv - 0.5) * vec2(aspect, 1.0) * 1.35;
        c.rgb *= mix(1.0 - amount, 1.0, smoothstep(0.95, 0.25, length(d)));
        c.rgb = mix(vec3(dot(c.rgb, vec3(0.299,0.587,0.114))), c.rgb, sat) * tint;
        c.rgb = mix(c.rgb, flashCol, flash); c.rgb *= 1.0 - fade;
        gl_FragColor = c; }`,
  });
  composer.addPass(grade);

  const out = outCanvas.getContext('2d');
  function setSize(w, h) {
    width = w; height = h; renderer.setSize(w, h, false); composer.setSize(w, h);
    outCanvas.width = w; outCanvas.height = h; camera.aspect = w / h; camera.updateProjectionMatrix();
    grade.uniforms.aspect.value = w / h; grade.uniforms.texel.value.set(1 / w, 1 / h);
  }
  setSize(width, height);

  const e = new THREE.Euler(), q = new THREE.Quaternion(), qy = new THREE.Quaternion(), v = new THREE.Vector3();
  const look = new THREE.Vector3(), tmp = new THREE.Vector3(), tmp2 = new THREE.Vector3();
  const mastPivot = new THREE.Vector3(0, DECK, MASTS.main.z);
  let mastTilt = 0;
  const toMast = p => { const c = Math.cos(mastTilt), s = Math.sin(mastTilt), y = p[1] - DECK, z = p[2]; return [p[0] * c - y * s, DECK + p[0] * s + y * c, z]; };   // mast-local (rotated about z at the deck)

  function actorY(def) { return def.ground ? DECK : def.pos[1]; }
  function poseActor(a, def, t) {
    const pose = samplePose(def.keys, t);
    if (def.walk) {
      const w0 = def.walk.from || 0, wt = Math.max(0, Math.min(t, def.walk.until) - w0);
      const moving = t < w0 ? 0 : t < def.walk.until ? 1 : clamp01(1 - (t - def.walk.until) * 3);
      pose.z += def.walk.speed * wt;
      const p = t * (def.walk.cadence || 7.5), s = Math.sin(p) * (def.walk.swing || 0.7) * moving;
      pose.LeftLeg[0] -= s; pose.RightLeg[0] += s; pose.LeftArm[0] += s * 0.8; pose.RightArm[0] -= s * 0.8;
      pose.y += Math.abs(Math.cos(p)) * 0.12 * moving; pose.Torso[1] += Math.sin(p) * 0.05 * moving;
    }
    def.extra?.(t, pose, def.idx || 0);
    const br = Math.sin(t * 2.4 + def.pos[0] + (def.idx || 0)) * 0.025;
    pose.Torso[0] += br * 0.4; pose.LeftArm[2] += br; pose.RightArm[2] -= br;
    for (const n of BONES) a.bones[n].quaternion.copy(a.rest[n].q).multiply(q.setFromEuler(e.set(...pose[n], 'YXZ')));
    const r = a.bones.Root;
    r.quaternion.copy(a.rest.Root.q).multiply(qy.setFromAxisAngle(up, pose.rotY)).multiply(q.setFromEuler(e.set(pose.rotX, 0, pose.rotZ, 'YXZ')));
    r.position.copy(a.rest.Root.p); r.position.x += pose.x; r.position.y += pose.y; r.position.z += pose.z;
    a.root.rotation.set(0, def.rotY, 0);
    a.face.set(def.faces.reduce((f, [ft, n]) => (t >= ft ? n : f), def.faces[0][1]));
  }

  function camAt(shot, lt) {
    const ks = shot.cam, a = ks[0], b = ks[ks.length - 1];
    const k = ease[shot.camEase || 'io'](clamp01((lt - a.t) / Math.max(0.01, b.t - a.t)));
    const Lr = (x, y) => x.map((vv, j) => vv + (y[j] - vv) * k);
    let pos = Lr(a.pos, b.pos), lk = Lr(a.look, b.look);
    const relKey = a.rel || a.relLive;
    if (relKey) {
      const def = shot.actors[relKey], cy = Math.cos(def.rotY), sy = Math.sin(def.rotY);
      let ox = def.pos[0], oy = actorY(def), oz = def.pos[2];
      if (a.relLive) { actors[relKey].bones.Root.getWorldPosition(tmp2); ship.worldToLocal(tmp2); ox = tmp2.x; oz = tmp2.z; if (a.relY) oy = tmp2.y - 2.5; }
      const tr = p => [ox + p[0] * cy + p[2] * sy, oy + p[1], oz - p[0] * sy + p[2] * cy];
      pos = tr(pos); lk = tr(lk);
    }
    for (const s of shot.shake || []) {
      const d = lt - s.t;
      if (d > 0 && d < s.dur) { const m = (1 - d / s.dur) * s.amp; pos[0] += Math.sin(d * 83) * m; pos[1] += Math.cos(d * 71) * m * 0.8; lk[1] += Math.sin(d * 57) * m; }
    }
    pos[0] += Math.sin(lt * 1.3) * 0.03; pos[1] += Math.sin(lt * 1.7 + 1) * 0.02;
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
    out.lineWidth = size * 0.2; out.strokeStyle = c.villain ? '#002a10' : '#000'; out.strokeText(c.text, x, y);
    out.shadowColor = 'transparent'; out.fillStyle = c.color || (c.villain ? '#b8ffcc' : '#fff'); out.fillText(c.text, x, y);
    out.restore();
  }
  function drawCard(t) {
    const k = ramp(t, BT.card + 0.2, BT.card + 1.0);
    if (k <= 0) return;
    const Wd = outCanvas.width, size = Math.round(Wd * 0.085);
    out.save(); out.globalAlpha = k;
    out.font = `800 ${size}px Poppins, "Arial Black", sans-serif`; out.textAlign = 'center'; out.textBaseline = 'middle';
    out.shadowColor = 'rgba(60,255,120,0.8)'; out.shadowBlur = size * 0.5;
    out.fillStyle = '#7dffa8'; out.fillText('TO BE', Wd / 2, outCanvas.height * 0.46); out.fillText('CONTINUED', Wd / 2, outCanvas.height * 0.46 + size * 1.15);
    out.restore();
  }

  // resolve tentacle key points: plain = ship-local, 'm' = on the main mast (tilts with it), 'p' = around Pip's waist
  const pipWaist = new THREE.Vector3();
  function resolvePts(pts) {
    return pts.map(p => p[3] === 'm' ? v3(...toMast(p)) : p[3] === 'p' ? v3(pipWaist.x + p[0], pipWaist.y + p[1], pipWaist.z + p[2]) : v3(p[0], p[1], p[2]));
  }
  function tentAt(def, t) {
    const K = def.keys; if (t < K[0].t || t > K[K.length - 1].t) return null;
    let i = 0; while (i < K.length - 1 && K[i + 1].t <= t) i++;
    const a = K[i], b = K[Math.min(i + 1, K.length - 1)], k = b.t > a.t ? ease[b.e || 'io'](clamp01((t - a.t) / (b.t - a.t))) : 0;
    const A = resolvePts(a.pts), B = resolvePts(b.pts), wig = lerp(a.wig ?? 1, b.wig ?? 1, k);
    return A.map((p, j) => { const q2 = p.clone().lerp(B[j], k); const w = j / (A.length - 1);
      if (j > 0 && wig > 0) { q2.x += Math.sin(t * 1.9 + j * 1.3 + def.ph) * wig * w * 1.2; q2.y += Math.sin(t * 1.4 + j * 0.9 + def.ph) * wig * w * 0.8; q2.z += Math.cos(t * 1.7 + j * 1.1 + def.ph) * wig * w * 1.2; }
      return q2; });
  }
  // the cannonballs aim at a point on a tentacle at impact time
  const ballPaths = fires.map((f, i) => {
    const tdef = STORY.KRAKEN.tentacles[f.c.side > 0 ? STORY.KRAKEN.fireTargets[0] : STORY.KRAKEN.fireTargets[1]];
    const hitT = f.t0 + 0.5, pts = tentAt(tdef, hitT) || [v3(30, 10, f.c.z)];
    const cu = new THREE.CatmullRomCurve3(pts), hit = cu.getPointAt(0.25 + (i % 6) * 0.07);
    const away = hit.clone().sub(f.c.muzzle).normalize();
    return { t0: f.t0, from: f.c.muzzle.clone(), hit, hitT, bounce: v3(-away.x * 6 + (R0() - 0.5) * 6, 6 + R0() * 6, (R0() - 0.5) * 8) };
  });
  for (const b of ballPaths) { const tf = Math.sqrt(2 * (b.hit.y + 8) / 30) + 0.5; splashAt(b.hitT + Math.min(tf, 2.2), b.hit.x + b.bounce.x * 0.8, b.hit.z + b.bounce.z * 0.8, 14, 0.6); }

  const SKY = {
    day: { top: '#2a6ad0', mid: '#7ab4ec', low: '#d8ecff', cloud: '#ffffff', sun: '#fff2dc', cover: 0.42, fog: '#b8d4ee', deep: '#0a3a62', shallow: '#1a8a9a', hemi: 1.0, sunI: 2.7, exp: 1.0 },
    dark: { top: '#1a2228', mid: '#38464e', low: '#5a6a70', cloud: '#4a565c', sun: '#8a9aa0', cover: 0.9, fog: '#4a5a62', deep: '#04141c', shallow: '#0a2a30', hemi: 0.75, sunI: 0.9, exp: 0.95 },
    gold: { top: '#2a4a80', mid: '#e09a60', low: '#ffcf8a', cloud: '#ffd0a0', sun: '#ffb070', cover: 0.5, fog: '#d8a080', deep: '#1a2a4a', shallow: '#3a5a6a', hemi: 0.8, sunI: 2.2, exp: 1.0 },
    dusk: { top: '#1a2248', mid: '#4a3a78', low: '#c87a70', cloud: '#5a4a6a', sun: '#ffa080', cover: 0.5, fog: '#4a3a58', deep: '#163456', shallow: '#2e5e70', hemi: 0.75, sunI: 1.1, exp: 1.05 },
  };
  const C1 = new THREE.Color(), C2 = new THREE.Color();
  const mixC = (a, b, k) => C1.set(a).lerp(C2.set(b), k);
  function skyState(t, shot) {
    // day -> darkness when the water turns black -> golden light after the kraken sinks -> dusk for the ending
    const seq = [[0, 'day'], [BT.black, 'day'], [BT.black + 2.5, 'dark'], [BT.sink + 1, 'dark'], [BT.cheer, 'gold'], [STORY.LINES[27].from, 'gold'], [STORY.LINES[29].from, 'dusk']];
    let i = 0; while (i < seq.length - 1 && seq[i + 1][0] <= t) i++;
    const [ta, A] = seq[i], [tb, B] = seq[Math.min(i + 1, seq.length - 1)];
    return { A: SKY[A], B: SKY[B], k: tb > ta ? ease.io(clamp01((t - ta) / (tb - ta))) : 0 };
  }

  function renderAt(t, { captions = true } = {}) {
    const shot = STORY.SHOTS.find(s => t >= s.from && t < s.to) || STORY.SHOTS[STORY.SHOTS.length - 1];
    const lt = t - shot.from;
    // the ship rides the swell
    const calm = ramp(t, BT.gulls - 2, BT.gulls) * (1 - ramp(t, BT.rise - 0.5, BT.rise + 1));
    ship.position.set(0, Math.sin(t * 0.8) * 0.25 - 0.1, 0);
    ship.rotation.set(Math.sin(t * 0.55) * 0.008, 0, Math.sin(t * 0.7 + 1) * 0.012 * (1 - calm * 0.8) + (shot.lurch ? Math.sin(Math.min(lt, 1.5) * 6) * Math.exp(-lt * 2) * 0.05 : 0));
    ship.updateMatrixWorld(true);
    seaU.shipM.value.copy(ship.matrixWorld).invert();
    seaU.time.value = t; seaU.calm.value = calm;

    // main mast tilt when the tentacle pulls
    mastTilt = 0.62 * ease.io(ramp(t, BT.pull, BT.pull + 2.2)) * (1 - ease.io(ramp(t, BT.sink + 1, BT.sink + 4)) * 0.0);
    mainMast.rotation.z = mastTilt;

    // pip's waist for the tentacle that grabs him
    const pdef = shot.actors.pip;
    if (pdef) { const pose = samplePose(pdef.keys, lt), sc = pdef.scale || 1, c = Math.cos(pdef.rotY), sn = Math.sin(pdef.rotY); pipWaist.set(pdef.pos[0] + (pose.x * c + pose.z * sn) * sc, (pdef.ground ? DECK : pdef.pos[1]) + (pose.y + 2.4) * sc, pdef.pos[2] + (-pose.x * sn + pose.z * c) * sc); }
    else pipWaist.set(14, 20, 10);

    // actors
    for (const [key, a] of Object.entries(actors)) {
      const def = shot.actors[key];
      a.root.visible = !!def;
      if (!def) continue;
      let p = [def.pos[0], actorY(def), def.pos[2]];
      if (def.mast) p = toMast(p);
      a.root.position.set(...p); a.root.scale.setScalar(def.scale || 1);
      poseActor(a, def, lt);
      if (def.mast) a.root.rotation.z += mastTilt;
    }
    // the harpoon: on the rack, in the hero's right hand, then stuck in the eye
    const hDef = shot.actors.hero;
    const inHand = hDef && t > BT.grab && t < BT.stab + 0.25;
    if (inHand) { if (harp.parent !== actors.hero.bones.RightArm) { actors.hero.bones.RightArm.add(harp); } harp.position.set(0, -1.9, 0); harp.rotation.set(0, 0, 0); harp.visible = true; }
    else if (t >= BT.stab + 0.25) { if (harp.parent !== harpoonInEye) harpoonInEye.add(harp); harp.position.set(0, 0, 5.5); harp.rotation.set(-Math.PI / 2 + 0.25, 0, 0.1); harp.visible = t < BT.sink + 3; }
    else { if (harp.parent !== harpoonRack) harpoonRack.add(harp); harp.position.set(0, 0, 0); harp.rotation.set(0, 0, Math.PI / 2); harp.visible = true; }
    sword.visible = !!shot.actors.captain && !shot.noSword;
    swingRope.visible = !!shot.swingRope && !!hDef;
    if (swingRope.visible) {
      const A = v3(...shot.swingRope); actors.hero.bones.RightArm.localToWorld(tmp.set(0, -1.9, 0)); ship.worldToLocal(tmp);
      swingRope.position.copy(A).add(tmp).multiplyScalar(0.5); swingRope.scale.set(1, A.distanceTo(tmp), 1); swingRope.quaternion.setFromUnitVectors(up, tmp.clone().sub(A).normalize());
    }

    // tentacles + head
    STORY.KRAKEN.tentacles.forEach((d, i) => { const pts = tentAt(d, t); tents[i].mesh.visible = !!pts; if (pts) tents[i].set(pts); });
    const hk = STORY.KRAKEN.head; let hy = hk.y0;
    if (t > BT.head) hy = lerp(hk.y0, hk.y1, ease.out(ramp(t, BT.head, BT.head + 2.6)));
    if (t > BT.scream) hy += Math.sin((t - BT.scream) * 30) * 0.4 * Math.exp(-(t - BT.scream) * 1.2);
    if (t > BT.sink) hy = lerp(hk.y1, hk.y0, ease.in(ramp(t, BT.sink, BT.sink + 2.6)));
    head.position.set(hk.pos[0], hy, hk.pos[2]); head.rotation.set(0, 0, t > BT.scream && t < BT.sink ? -0.12 * Math.sin(Math.min(1, (t - BT.scream) * 2) * Math.PI / 2) : 0);
    head.visible = hy > hk.y0 + 0.5;
    const brand = clamp01(ramp(t, BT.brand - 1.4, BT.brand) * 1.0) * (t > BT.stab ? 1 + 3 * Math.exp(-(t - BT.stab) * 3) : 1) * (t > BT.sink ? 1 - ramp(t, BT.sink, BT.sink + 2) : 1);
    irisMat.emissiveIntensity = brand * (0.6 + 0.15 * Math.sin(t * 6)); brandLight.intensity = brand * 6;
    const blink = t > BT.stab ? clamp01((t - BT.stab) * 3) * 0.7 : 0;
    iris.scale.y = 1 - blink * 0.5;

    // the sea: black water, the green glow, the face of bones
    const sk = skyState(t, shot), mix = k => C1.copy(C2.set(sk.A[k])).lerp(new THREE.Color(sk.B[k]), sk.k);
    const blackK = ease.io(ramp(t, BT.black, BT.black + 2.2)) * (1 - ease.io(ramp(t, STORY.LINES[29].from, STORY.LINES[29].from + 2.0)));
    seaU.black.value = blackK;
    const greenK = Math.max(ramp(t, BT.brand - 1, BT.brand) * 0.25 * (t < BT.sink + 3 ? 1 : 0), ramp(t, STORY.LINES[29].from + 1.2, STORY.LINES[29].from + 2.6) * 0.6 + ramp(t, BT.rise2, BT.face) * 0.9) * (1 - ramp(t, BT.out, BT.out + 0.25));
    seaU.green.value = greenK;
    seaU.skullAmt.value = ease.io(ramp(t, BT.face - 0.6, BT.face + 1.8)) * (1 - ramp(t, BT.out, BT.out + 0.2));
    seaU.jaw.value = ease.io(ramp(t, BT.jaw, BT.jaw + 0.7)) * (0.8 + 0.2 * Math.sin(t * 8)) * (1 - ramp(t, BT.out - 0.6, BT.out));
    const sc = STORY.KRAKEN.skull; seaU.skullC.value.set(sc[0], sc[1], sc[2] * (0.75 + 0.25 * ramp(t, BT.face - 1, BT.out)));
    seaU.greenC.value.set(sc[0], sc[1]);
    greenLight.position.set(sc[0] - 6, 1.5, sc[1]); greenLight.intensity = (greenK * 60 + seaU.skullAmt.value * 110) * (shot.greenBoost ?? 1);

    // sky, sun and fog
    const su = sky.material.uniforms;
    su.top.value.copy(mix('top')); su.mid.value.copy(mix('mid')); su.low.value.copy(mix('low')); su.cloud.value.copy(mix('cloud')); su.sunCol.value.copy(mix('sun'));
    su.cover.value = lerp(sk.A.cover, sk.B.cover, sk.k); su.time.value = t;
    scene.fog.color.copy(mix('fog'));
    seaU.fogCol.value.copy(scene.fog.color); seaU.sunCol.value.copy(mix('sun')); seaU.skyTop.value.copy(mix('mid')); seaU.skyLow.value.copy(mix('low'));
    seaU.deep.value.copy(mix('deep')); seaU.shallow.value.copy(mix('shallow'));
    sun.color.copy(mix('sun')); sun.intensity = lerp(sk.A.sunI, sk.B.sunI, sk.k) * (shot.dimSun ?? 1);
    hemi.intensity = lerp(sk.A.hemi, sk.B.hemi, sk.k); hemi.color.copy(mix('mid')).lerp(new THREE.Color('#ffffff'), 0.4);
    renderer.toneMappingExposure = lerp(sk.A.exp, sk.B.exp, sk.k) * (shot.exposure ?? 1);
    scene.environmentIntensity = 0.3 * hemi.intensity;
    scene.fog.near = shot.fogNear ?? 220; scene.fog.far = shot.fogFar ?? lerp(3600, 1400, clamp01(blackK + (sk.B === SKY.dusk ? sk.k : 0) * 0.5));
    seaU.fogNear.value = scene.fog.near; seaU.fogFar.value = scene.fog.far;
    const outK = ramp(t, BT.out, BT.out + 0.3);
    sun.intensity *= 1 - outK * 0.9; hemi.intensity *= 1 - outK * 0.85;

    // the bell, sails, flags
    const ring = t > BT.bell && t < BT.bell + 3.2 ? Math.sin((t - BT.bell) * 18) * 0.55 * (1 - (t - BT.bell) / 3.4) : 0;
    bellG.rotation.x = ring; bellG.userData.rope.rotation.x = -ring * 0.5;
    const sailHit = t > BT.sail ? 2.6 * Math.exp(-(t - BT.sail) * 1.5) * (1 + Math.sin((t - BT.sail) * 10) * 0.3) : 0;
    for (const s of sails) bendSail(s, s.userData.mast === MASTS.fore.z && s.position.y < 20 ? sailHit : 0, 1.5, 0.5);
    for (const m of [mainMast, ...ship.children.filter(o => o.userData.flag)]) {
      const fl = m.userData.flag; if (!fl) continue; const p = fl.geometry.attributes.position, b = fl.userData.base;
      for (let i = 0; i < p.count; i++) { const x = b[i * 3]; p.setZ(i, Math.sin(x * 1.6 - t * 7) * x * 0.12); }
      p.needsUpdate = true;
    }
    // net sags when Pip lands
    { const p = net.geometry.attributes.position, b = net.geometry.userData.base; const sag = 0.6 + (t > BT.net ? 1.6 + Math.sin((t - BT.net) * 9) * Math.exp(-(t - BT.net) * 3) * 0.8 : 0);
      for (let i = 0; i < p.count; i++) { const x = b[i * 3], z = b[i * 3 + 2]; p.setY(i, -sag * Math.cos(x / 7 * Math.PI) * Math.cos(z / 6 * Math.PI)); } p.needsUpdate = true; }

    // crates: whole until the slam, then gone (their splinters fly)
    for (const c of crates) if (c.kind === 'crate') c.g.visible = t < BT.slam;
    // window panes: whole until the scream
    for (const w of windows) w.pane.visible = t < BT.windows;

    // particles
    updatePool(sprayM, t, (p, dt) => { ballistic(p, dt, 22); const s = p.s * (1 - dt / p.life * 0.6); m4.makeScale(s, s, s).setPosition(tv.x, tv.y, tv.z); if (tv.y < -1) m4.makeScale(0, 0, 0); });
    updatePool(woodM, t, (p, dt) => { const th = ballistic(p, dt); ee.set(p.spin.x * th, p.spin.y * th, p.spin.z * th); qq.setFromEuler(ee); m4.compose(tv, qq, sv.set(1, 1, 1)); });
    updatePool(appleM, t, (p, dt) => { ballistic(p, dt); m4.makeTranslation(tv.x, tv.y, tv.z); });
    updatePool(glassM, t, (p, dt) => { const w = p.local; tmp.copy(w.local).add(p.off); if (w.house !== ship) tmp.applyMatrix4(w.house.matrix);
      const pt = { p: tmp.clone(), v: p.v, floor: p.floor }; const th = ballistic(pt, dt); ee.set(p.spin.x * th, p.spin.y * th, p.spin.z * th); qq.setFromEuler(ee); m4.compose(tv, qq, sv.set(p.s, p.s, p.s)); });
    bubbleM.material.emissiveIntensity = t > BT.rise2 ? 1.2 : 0.1;
    updatePool(bubbleM, t, (p, dt) => { const s = p.s * (dt < p.life * 0.8 ? 1 : (p.life - dt) / (p.life * 0.2)); m4.makeScale(s, s * 0.8, s).setPosition(p.p.x + Math.sin(dt * 9 + p.s * 10) * 0.2, -0.6 + dt * 0.6, p.p.z); });
    updateGulls(t); updateChickens(t);
    // cannons: recoil, flash, smoke, balls
    fires.forEach((f, i) => {
      const d = t - f.t0; f.c.g.position.x = f.c.side * (hullHalfWidth(f.c.z) - 2.2) - f.c.side * (d > 0 && d < 1.2 ? Math.sin(Math.min(d, 0.15) / 0.15 * Math.PI / 2) * 1.2 * (1 - clamp01((d - 0.15) / 1.0)) : 0);
      const fs = flashS[i]; fs.visible = d > 0 && d < 0.12; fs.scale.setScalar(4 + d * 30);
      const b = ballPaths[i]; let bp = null;
      if (d > 0 && t < b.hitT) bp = b.from.clone().lerp(b.hit, (t - b.t0) / (b.hitT - b.t0));
      else if (t >= b.hitT && t < b.hitT + 3) { const dt = t - b.hitT; bp = b.hit.clone().addScaledVector(b.bounce, dt); bp.y -= 15 * dt * dt; if (bp.y < -2) bp = null; }
      m4.makeScale(bp ? 1 : 0, bp ? 1 : 0, bp ? 1 : 0); if (bp) m4.setPosition(bp.x, bp.y, bp.z); ballM.setMatrixAt(i, m4);
    });
    ballM.instanceMatrix.needsUpdate = true;
    for (const s of puffs) { const { f, k, dir } = s.userData, d = t - f.t0 - k * 0.04;
      s.visible = d > 0 && d < 5; if (!s.visible) continue;
      s.position.copy(f.c.muzzle).addScaledVector(dir, (1 - Math.exp(-d * 2)) * 6 + d * 0.6); s.position.y += d * 0.8;
      s.scale.setScalar(2 + d * 2.4 + k * 0.4); s.material.opacity = 0.75 * (1 - d / 5); }

    // camera (ship-relative unless the shot says world)
    const cam = camAt(shot, lt);
    tmp.set(...cam.pos); look.set(...cam.look);
    if (!shot.worldCam) { ship.localToWorld(tmp); ship.localToWorld(look); }
    camera.position.copy(tmp); camera.up.set(0, 1, 0); camera.lookAt(look);
    if (shot.roll) camera.rotateZ(shot.roll);
    camera.fov = cam.fov; camera.updateProjectionMatrix();
    const focusKey = shot.focus || (hDef ? 'hero' : Object.keys(shot.actors)[0]);
    if (focusKey && actors[focusKey] && shot.actors[focusKey]) actors[focusKey].bones.Head.getWorldPosition(tmp); else tmp.copy(look);
    bokeh.enabled = shot.aperture !== 0;
    bokeh.uniforms.focus.value = camera.position.distanceTo(tmp);
    bokeh.uniforms.aperture.value = shot.aperture ?? 0.0006;
    const span = shot.wide ? 70 : 30;
    const fc = shot.wide ? ship.localToWorld(v.set(0, DECK, 6)) : tmp.clone();
    sun.target.position.copy(fc); sun.position.copy(fc).addScaledVector(sunDir, 120);
    Object.assign(sun.shadow.camera, { left: -span, right: span, top: span, bottom: -span, near: 1, far: 300 });
    sun.shadow.camera.updateProjectionMatrix();

    // grade
    const flashes = [[BT.slam, 0.35, '#ffffff'], [BT.stab, 0.7, '#7dffa8'], [BT.face, 0.25, '#7dffa8']];
    const fl = flashes.find(([x]) => t > x && t < x + 0.3);
    grade.uniforms.flash.value = fl ? fl[1] * (1 - (t - fl[0]) / 0.3) : 0;
    if (fl) grade.uniforms.flashCol.value.set(fl[2]);
    grade.uniforms.fade.value = Math.max(ramp(t, BT.out, BT.out + 0.5) * 0.92, ramp(t, 0, 0.6) < 1 ? 1 - ramp(t, 0, 0.6) : 0);
    grade.uniforms.tint.value.setRGB(1, 1, 1).lerp(new THREE.Color(0.85, 1.05, 0.95), ramp(t, STORY.LINES[29].from, STORY.LINES[30].from) * 0.8);
    grade.uniforms.sat.value = 1.12 - blackK * 0.25;

    composer.render();
    out.drawImage(glCanvas, 0, 0, outCanvas.width, outCanvas.height);
    if (captions) drawCaption(t);
    drawCard(t);
  }

  return { renderAt, setSize, duration: STORY.DURATION, renderer };
}
