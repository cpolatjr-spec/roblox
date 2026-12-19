// Renderer for "Pirates, part 3: The Skeleton Emperor": the stormy sea, the ship-village Driftwood, the whirlpool,
// skeleton ships, Skull Island (a giant stone skull with a throne room inside), Saltbone, the hero's fate, post, captions.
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
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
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
  const files = ['lookout', 'pip', 'sailor'];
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
    whirl: { value: 0 }, whirlC: { value: new THREE.Vector2(0, 0) }, whirlR: { value: 280 },
    glowAll: { value: 0 }, dots: { value: 0 }, dotK: { value: 0 }, dotSize: { value: 1 }, dotSwirl: { value: 0 }, dotC: { value: new THREE.Vector2(0, 0) },
  };
  const seaG = new THREE.PlaneGeometry(9000, 9000, 600, 600); seaG.rotateX(-Math.PI / 2);
  const sea = new THREE.Mesh(seaG, new THREE.ShaderMaterial({
    uniforms: seaU, fog: false,
    vertexShader: `uniform float time, swell, calm, whirl, whirlR; uniform vec2 whirlC; varying vec3 vW; varying vec3 vN;
      vec3 wave(vec2 p){ vec3 r = vec3(0.);
        vec4 W[4]; W[0] = vec4(0.8, 0.6, 0.045, 0.55); W[1] = vec4(-0.4, 0.9, 0.07, 0.32); W[2] = vec4(0.95, -0.3, 0.11, 0.2); W[3] = vec4(-0.7, -0.7, 0.03, 0.7);
        for (int i = 0; i < 4; i++) { vec2 d = normalize(W[i].xy); float k = W[i].z, a = W[i].w * swell * (1. - calm * 0.8), ph = dot(d, p) * k + time * sqrt(9.8 * k);
          r.x += a * sin(ph); r.y += a * k * cos(ph) * d.x; r.z += a * k * cos(ph) * d.y; }
        return r; }
      void main(){ vec4 w = modelMatrix * vec4(position, 1.);
        float fade = 1. - smoothstep(600., 2500., length(w.xz - cameraPosition.xz));
        fade *= mix(1., smoothstep(whirlR * 0.8, whirlR * 1.3, length(w.xz - whirlC)), whirl);
        vec3 h = wave(w.xz) * fade; w.y += h.x; vN = normalize(vec3(-h.y, 1., -h.z)); vW = w.xyz;
        gl_Position = projectionMatrix * viewMatrix * w; }`,
    fragmentShader: `uniform float whirl, whirlR; uniform vec2 whirlC; uniform float time, black, green, skullAmt, jaw, calm, wake, glowAll, dots, dotK, dotSize, dotSwirl; uniform vec2 dotC; uniform vec3 sunDir, sunCol, skyTop, skyLow, deep, shallow, fogCol, skullC; uniform vec2 blackC, greenC;
      uniform float fogNear, fogFar; uniform sampler2D skull; uniform mat4 shipM; varying vec3 vW; varying vec3 vN;
      float h(vec2 p){ return fract(sin(dot(p, vec2(127.1,311.7)))*43758.5453); }
      float n(vec2 p){ vec2 i=floor(p), f=fract(p); f=f*f*(3.-2.*f); return mix(mix(h(i),h(i+vec2(1,0)),f.x), mix(h(i+vec2(0,1)),h(i+vec2(1,1)),f.x), f.y); }
      float fb(vec2 p){ return n(p) * .5 + n(p * 2.1) * .25 + n(p * 4.3) * .125 + n(p * 8.7) * .0625; }
      void main(){
        if (whirl > 0.5 && length(vW.xz - whirlC) < whirlR * 0.985) discard;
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
        c = mix(c, vec3(0.3, 0.85, 0.5) * 0.55, bone * skullAmt * 0.8);
        c += vec3(0.1, 1.6, 0.5) * eyes * skullAmt * 0.9;
        c += vec3(0.05, 0.9, 0.3) * skullAmt * smoothstep(0.75, 0.0, length(su)) * 0.15;
        // glowing water everywhere, and hundreds of lights under the surface drifting in towards the ship
        c += vec3(0.02, 0.6, 0.28) * glowAll * (smoothstep(0.45, 0.85, fb(p * 0.02 + vec2(time * 0.012, -time * 0.008))) * 0.8 + 0.08);
        if (dots > 0.001) {
          vec2 d0 = p - dotC; float cs = cos(dotSwirl), sn = sin(dotSwirl);
          vec2 ps = dotC + vec2(cs * d0.x - sn * d0.y, sn * d0.x + cs * d0.y) * (1. + dotK);
          vec2 gq = ps / 7.; vec2 ip = floor(gq); float br = 0.;
          for (int i = -1; i <= 1; i++) for (int j = -1; j <= 1; j++) {
            vec2 cc = ip + vec2(float(i), float(j));
            float on = step(0.4, h(cc + 5.1));
            vec2 pt = cc + 0.15 + 0.7 * vec2(h(cc), h(cc + 17.3)) + 0.12 * vec2(sin(time * 0.7 + h(cc) * 6.), cos(time * 0.6 + h(cc + 3.) * 5.));
            float dd = length(gq - pt) * 7. / (1. + dotK);
            br += on * exp(-dd * dd / (dotSize * dotSize)) * (0.65 + 0.35 * sin(time * 2.5 + h(cc + 9.) * 20.));
          }
          c += vec3(0.12, 1.0, 0.5) * br * dots * 1.1 * (1. - smoothstep(250., 600., length(d0)));
        }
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
  let mainMast, rack, harpoonRack, bellG, net, shipWheel;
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
    const wheel = new THREE.Group(); wheel.position.set(0, QH + 3, -38); parent.add(wheel); if (full) shipWheel = wheel;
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

  // ---------------- particles (all deterministic in t) ----------------
  const R0 = rnd(7);
  function pool(geom, mat, list, castShadow = false) {
    const m = new THREE.InstancedMesh(geom, mat, list.length); m.count = list.length; m.frustumCulled = false; m.castShadow = castShadow; m.userData.list = list; return m;
  }
  const v3 = (a, b, c) => new THREE.Vector3(a, b, c);
  // spray: water droplets thrown up by splashes
  const sprayList = [];
  function splashAt(t0, x, z, n, power = 1, y = 0) { for (let i = 0; i < n; i++) { const a = R0() * 6.283, sp = (2 + R0() * 6) * power; sprayList.push({ t0: t0 + R0() * 0.15, p: v3(x + Math.cos(a) * R0() * 2 * power, y, z + Math.sin(a) * R0() * 2 * power), v: v3(Math.cos(a) * sp * 0.5, 6 + R0() * 12 * power, Math.sin(a) * sp * 0.5), life: 2.2, s: 0.18 + R0() * 0.35 * power }); } }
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

  // cannon smoke + muzzle flashes
  const smokeTex = (() => { const c = document.createElement('canvas'); c.width = c.height = 128; const g = c.getContext('2d'); const gr = g.createRadialGradient(64, 64, 0, 64, 64, 64);
    gr.addColorStop(0, 'rgba(255,255,255,0.9)'); gr.addColorStop(0.5, 'rgba(240,240,240,0.5)'); gr.addColorStop(1, 'rgba(255,255,255,0)'); g.fillStyle = gr; g.fillRect(0, 0, 128, 128); return new THREE.CanvasTexture(c); })();
  const starTex = starTexture();
  // the captain's sword
  const sword = new THREE.Group();
  mesh(new THREE.BoxGeometry(0.12, 3.2, 0.32), std('#d8dde4', { metalness: 1, roughness: 0.2 }), sword, 0, -1.6 - 0.4, 0);
  mesh(new THREE.BoxGeometry(0.2, 0.12, 0.9), MAT.gold, sword, 0, -0.35, 0);
  mesh(new THREE.CylinderGeometry(0.09, 0.09, 0.5, 8), MAT.darkWood, sword, 0, 0, 0);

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
  const shirts = ['#e8e0cc', '#c0392b', '#2e86c1', '#f4d03f', '#229954', '#e84393', '#f2f2f2', '#8e44ad'];
  const vests = ['#7a3b2a', '#2a3a5a', '#4a5a2a', '#5a2a4a', '#3a2a1a', '#7a5a2a'];
  const pantsC = ['#4a5a7a', '#5a4a3a', '#2a2a30', '#7a6a50', '#3a4a3a'];
  const skins = ['#f0c8a0', '#c68e63', '#8d5a3b', '#f5d6b8', '#a86b45'];
  const hairs = ['#3a2316', '#1b1a20', '#a0522d', '#d8b060', '#6a6a6a'];
  const kidT = [['#ffd23f', '#2e86c1'], ['#e84393', '#229954'], ['#7fe9ff', '#c0392b']];
  for (let i = 0; i < 3; i++) addActor('kid' + i, loaded.sailor.scene, { lashes: i === 1 }, { cloth_shirt: kidT[i][0], cloth_vest: kidT[i][1], canvas_pants: pantsC[i], cloth_scarf: kidT[i][1], skin: skins[(i + 1) % 5], hair_dark: hairs[(i + 2) % 5] });
  for (let i = 0; i < 14; i++) addActor('crowd' + i, loaded.sailor.scene, { moustache: i % 4 === 1, lashes: i % 3 === 2 }, {
    cloth_shirt: shirts[i % 8], cloth_vest: vests[i % 6], canvas_pants: pantsC[i % 5], cloth_scarf: shirts[(i + 3) % 8], skin: skins[i % 5], hair_dark: hairs[i % 5] });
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

  let stage = ship;
  function actorY(def) { return def.ground && stage === ship ? DECK : def.pos[1]; }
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
    if (a.face) a.face.set(def.faces.reduce((f, [ft, n]) => (t >= ft ? n : f), def.faces[0][1]));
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
      if (a.relLive) { actors[relKey].bones.Root.getWorldPosition(tmp2); stage.worldToLocal(tmp2); ox = tmp2.x; oz = tmp2.z; if (a.relY) oy = tmp2.y - 2.5; }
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
    out.fillStyle = '#7dffa8'; out.font = `800 ${Math.round(size * 1.5)}px Poppins, "Arial Black", sans-serif`; out.fillText('THE END?', Wd / 2, outCanvas.height * 0.46);
    out.restore();
  }

  // resolve tentacle key points: plain = ship-local, 'm' = on the main mast (tilts with it), 'p' = around Pip's waist
  const pipWaist = new THREE.Vector3();
  function resolvePts(pts) { return pts.map(p => v3(p[0], p[1], p[2])); }
  function tentAt(def, t) {
    const K = def.keys; if (t < K[0].t || t > K[K.length - 1].t) return null;
    let i = 0; while (i < K.length - 1 && K[i + 1].t <= t) i++;
    const a = K[i], b = K[Math.min(i + 1, K.length - 1)], k = b.t > a.t ? ease[b.e || 'io'](clamp01((t - a.t) / (b.t - a.t))) : 0;
    const A = resolvePts(a.pts), B = resolvePts(b.pts), wig = lerp(a.wig ?? 1, b.wig ?? 1, k);
    return A.map((p, j) => { const q2 = p.clone().lerp(B[j], k); const w = j / (A.length - 1);
      if (j > 0 && wig > 0) { q2.x += Math.sin(t * 1.9 + j * 1.3 + def.ph) * wig * w * 1.2; q2.y += Math.sin(t * 1.4 + j * 0.9 + def.ph) * wig * w * 0.8; q2.z += Math.cos(t * 1.7 + j * 1.1 + def.ph) * wig * w * 1.2; }
      return q2; });
  }

  // ---------------- props in hands: broom, oar, pan, bucket, lantern, boat hook ----------------
  const handOff2 = new THREE.Vector3(0, -1.9, 0);
  function makeProp(kind) {
    const g = new THREE.Group(), wood = MAT.lightWood;
    const stick = (len, y0) => mesh(new THREE.CylinderGeometry(0.08, 0.08, len, 8), wood, g, 0, y0 - len / 2, 0);
    if (kind === 'broom') { stick(4.6, 1.2); const b = mesh(new THREE.CylinderGeometry(0.2, 0.55, 1.2, 10), std('#d8b060', { roughness: 0.9 }), g, 0, -3.9, 0); b.scale.set(1, 1, 0.45); }
    if (kind === 'oar') { stick(5.4, 1.4); box(g, 0.75, 1.9, 0.12, tm('wood', '#a87a4a'), 0, -4.6, 0); }
    if (kind === 'pan') { box(g, 0.12, 1.3, 0.12, MAT.darkWood, 0, -0.4, 0); const p = mesh(new THREE.CylinderGeometry(0.75, 0.65, 0.2, 18), MAT.iron, g, 0, -1.75, 0); p.rotation.x = Math.PI / 2; }
    if (kind === 'bucket') { mesh(new THREE.TorusGeometry(0.42, 0.03, 6, 14, Math.PI), MAT.iron, g, 0, -0.15, 0).rotation.z = Math.PI;
      mesh(new THREE.CylinderGeometry(0.5, 0.4, 0.85, 14), tm('wood', '#9a6a40'), g, 0, -0.85, 0); for (const yy of [-0.6, -1.1]) mesh(new THREE.TorusGeometry(0.47, 0.04, 6, 14), MAT.iron, g, 0, yy, 0).rotation.x = Math.PI / 2; }
    if (kind === 'lantern') { const lg = new THREE.Group(); lg.position.y = -0.55; g.add(lg);
      box(lg, 0.5, 0.06, 0.5, MAT.iron, 0, -0.35, 0); mesh(new THREE.BoxGeometry(0.4, 0.5, 0.4), std('#ffe0a0', { emissive: '#ffa040', emissiveIntensity: 3 }), lg, 0, 0, 0, false);
      mesh(new THREE.ConeGeometry(0.4, 0.26, 4), MAT.iron, lg, 0, 0.38, 0).rotation.y = Math.PI / 4;
      const h = new THREE.Sprite(new THREE.SpriteMaterial({ map: warmGlow, color: '#ffc070', blending: THREE.AdditiveBlending, depthWrite: false, transparent: true })); h.scale.setScalar(2.6); lg.add(h);
      const l = new THREE.PointLight('#ffb060', 14, 14, 1.4); lg.add(l); }
    if (kind === 'hook') { stick(9.5, 1.0); const hk = mesh(new THREE.TorusGeometry(0.35, 0.07, 6, 12, Math.PI * 1.3), MAT.iron, g, 0.3, -8.6, 0); hk.rotation.z = Math.PI / 2;
      const tip = new THREE.Object3D(); tip.position.set(0.5, -8.7, 0); g.add(tip); g.userData.tip = tip; }
    g.traverse(o => { if (o.isMesh) o.castShadow = true; });
    return g;
  }
  const props = {};
  function showProps(shot, t) {
    for (const [key, a] of Object.entries(actors)) {
      const d = shot.actors[key], want = d?.prop && !(d.propUntil && t >= d.propUntil) ? d.prop : undefined;
      const P = props[key] || (props[key] = {});
      if (want && !P[want]) { P[want] = makeProp(want); a.bones.RightArm.add(P[want]); P[want].position.set(0, -1.85, -0.1); }
      for (const [k, o] of Object.entries(P)) o.visible = k === want && !!shot.actors[key];
    }
  }

  // ---------------- the captain's hat and the compass ----------------
  function tricorn() {
    const g = new THREE.Group(), hm = std('#1b1716', { roughness: 0.55 });
    mesh(new THREE.CylinderGeometry(0.66, 0.7, 0.55, 32), hm, g, 0, 1.35, 0);
    mesh(new THREE.CylinderGeometry(1.15, 1.15, 0.08, 36), hm, g, 0, 1.1, 0);
    for (let k = 0; k < 3; k++) {
      const a = Math.PI / 2 + k * 2 * Math.PI / 3, r = a + Math.PI / 3, cx = Math.cos(r) * 0.95, cy = Math.sin(r) * 0.95;
      for (const [y, sz, m, f] of [[1.38, [1.4, 0.62, 0.12], hm, 1], [1.68, [1.42, 0.05, 0.13], MAT.gold, 1.02]]) {
        const b = mesh(new THREE.BoxGeometry(...sz), m, g, cx * f, y, -cy * f); b.rotation.order = 'YXZ'; b.rotation.y = r + Math.PI / 2; b.rotation.x = 0.25; }
    }
    mesh(new THREE.SphereGeometry(0.14, 12, 8), MAT.gold, g, 0.75, 1.55, 0.25);
    g.traverse(o => { if (o.isMesh) o.castShadow = true; });
    return g;
  }
  const hat = tricorn(); ship.add(hat);
  const hatLight = new THREE.PointLight('#a8c8ff', 0, 14, 1.2); scene.add(hatLight);
  const hatPose = new THREE.Group(); hat.add(hatPose);
  const dripM = new THREE.InstancedMesh(new THREE.SphereGeometry(0.06, 6, 4), new THREE.MeshStandardMaterial({ color: '#cfefff', roughness: 0.1, transparent: true, opacity: 0.8 }), 10); dripM.frustumCulled = false; scene.add(dripM);
  const faceTex = (() => { const c = document.createElement('canvas'); c.width = c.height = 256; const g = c.getContext('2d');
    g.fillStyle = '#f4ead0'; g.beginPath(); g.arc(128, 128, 126, 0, 7); g.fill(); g.strokeStyle = '#6a4a20'; g.lineWidth = 5; g.beginPath(); g.arc(128, 128, 110, 0, 7); g.stroke();
    g.fillStyle = '#3a2a10'; g.font = 'bold 34px serif'; g.textAlign = 'center'; g.textBaseline = 'middle';
    for (const [s, a] of [['N', 0], ['E', 1], ['S', 2], ['W', 3]]) { const r = a * Math.PI / 2; g.fillText(s, 128 + Math.sin(r) * 86, 128 - Math.cos(r) * 86); }
    for (let k = 0; k < 32; k++) { const r = k / 32 * 6.283; g.lineWidth = k % 4 ? 2 : 4; g.beginPath(); g.moveTo(128 + Math.sin(r) * 100, 128 - Math.cos(r) * 100); g.lineTo(128 + Math.sin(r) * (k % 4 ? 92 : 84), 128 - Math.cos(r) * (k % 4 ? 92 : 84)); g.stroke(); }
    g.fillStyle = '#2a8a4a'; g.beginPath(); g.arc(128, 60, 9, 0, 7); g.fill();          // a tiny green skull-island mark
    const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t; })();
  const compass = new THREE.Group(); ship.add(compass);
  const compassBody = new THREE.Group(); compass.add(compassBody);
  mesh(new THREE.CylinderGeometry(0.55, 0.58, 0.2, 28), MAT.gold, compassBody, 0, 0, 0);
  mesh(new THREE.TorusGeometry(0.55, 0.05, 8, 28), MAT.gold, compassBody, 0, 0.1, 0).rotation.x = Math.PI / 2;
  mesh(new THREE.CircleGeometry(0.5, 28), new THREE.MeshStandardMaterial({ map: faceTex, roughness: 0.5, emissive: '#ffffff', emissiveMap: faceTex, emissiveIntensity: 0.15 }), compassBody, 0, 0.101, 0).rotation.x = -Math.PI / 2;
  const needle = new THREE.Group(); needle.position.y = 0.13; compassBody.add(needle);
  { const ng = new THREE.BufferGeometry(); ng.setAttribute('position', new THREE.Float32BufferAttribute([0, 0, 0.42, 0.06, 0, 0, -0.06, 0, 0], 3)); ng.computeVertexNormals();
    const sg = new THREE.BufferGeometry(); sg.setAttribute('position', new THREE.Float32BufferAttribute([0, 0, -0.36, -0.06, 0, 0, 0.06, 0, 0], 3)); sg.computeVertexNormals();
    mesh(ng, std('#d0262c', { side: THREE.DoubleSide, emissive: '#600000' }), needle); mesh(sg, std('#f0f0f0', { side: THREE.DoubleSide }), needle);
    mesh(new THREE.CylinderGeometry(0.05, 0.05, 0.05, 10), MAT.gold, needle, 0, 0.02, 0); }
  const glassC = mesh(new THREE.CylinderGeometry(0.5, 0.5, 0.02, 28), new THREE.MeshPhysicalMaterial({ color: '#ffffff', transparent: true, opacity: 0.15, roughness: 0, clearcoat: 1 }), compassBody, 0, 0.2, 0, false);
  const needleWob = t => Math.sin(t * 2.1) * 0.08 + Math.sin(t * 5.3) * 0.03;
  const qLevel = new THREE.Quaternion(), qPar = new THREE.Quaternion();
  function attachTo(obj, parent, pos, level, yaw = 0) {
    if (obj.parent !== parent) parent.add(obj);
    obj.position.copy(pos); obj.rotation.set(0, 0, 0);
    if (level) { parent.updateWorldMatrix(true, false); parent.getWorldQuaternion(qPar); stage.getWorldQuaternion(qLevel); qLevel.multiply(q.setFromAxisAngle(up, yaw)); obj.quaternion.copy(qPar.invert().multiply(qLevel)); }
  }
  const handWorld = (key, arm = 'RightArm', out = v3()) => { actors[key].bones[arm].localToWorld(out.copy(handOff2)); return stage.worldToLocal(out); };


  // ======================= PART 3: THE SKELETON EMPEROR =======================
  const QH = 11.5, QD = QH + 0.4, FY = W.FY;
  const glowTex = (inner, outer) => { const c = document.createElement('canvas'); c.width = c.height = 128; const g = c.getContext('2d'); const gr = g.createRadialGradient(64, 64, 0, 64, 64, 64);
    gr.addColorStop(0, inner); gr.addColorStop(0.35, outer); gr.addColorStop(1, 'rgba(0,0,0,0)'); g.fillStyle = gr; g.fillRect(0, 0, 128, 128); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t; };
  const warmGlow = glowTex('rgba(255,230,160,1)', 'rgba(255,150,50,0.35)');
  const flameTex = glowTex('rgba(255,250,210,1)', 'rgba(255,140,30,0.6)');
  const greenTex = glowTex('rgba(220,255,225,1)', 'rgba(40,255,110,0.55)');
  const sprite = (map, color, scale, parent, opacity = 1) => { const s = new THREE.Sprite(new THREE.SpriteMaterial({ map, color, blending: THREE.AdditiveBlending, depthWrite: false, transparent: true, opacity }));
    s.scale.setScalar(scale); if (parent) parent.add(s); return s; };
  const bump = (t, a, b) => Math.sin(Math.PI * clamp01((t - a) / (b - a)));
  const island = new THREE.Group(); scene.add(island);
  const R1 = rnd(31);

  // stars + a moon for the last scenes
  const starG = new THREE.BufferGeometry(); { const r = rnd(11), P = [];
    for (let i = 0; i < 1600; i++) { const a = r() * 6.283, y = 0.08 + r() * 0.92, rr = Math.sqrt(1 - y * y); P.push(Math.cos(a) * rr * 6000, y * 6000, Math.sin(a) * rr * 6000); }
    starG.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); }
  const starMat = new THREE.PointsMaterial({ color: '#dfe8ff', size: 2.2, sizeAttenuation: false, transparent: true, depthWrite: false, fog: false });
  const stars = new THREE.Points(starG, starMat); stars.frustumCulled = false; scene.add(stars);

  // world splashes (not tied to the ship)
  const wsprayList = [];
  function wsplash(t0, x, z, n, power = 1, y = 0, list = wsprayList) { for (let i = 0; i < n; i++) { const a = R1() * 6.283, sp = (2 + R1() * 6) * power; list.push({ t0: t0 + R1() * 0.15, p: v3(x + Math.cos(a) * R1() * 2 * power, y, z + Math.sin(a) * R1() * 2 * power), v: v3(Math.cos(a) * sp * 0.5, 6 + R1() * 12 * power, Math.sin(a) * sp * 0.5), life: 2.2, s: 0.18 + R1() * 0.35 * power }); } }
  const sprayMat = new THREE.MeshStandardMaterial({ color: '#d8ecff', emissive: '#203040', roughness: 0.2, transparent: true, opacity: 0.85 });

  // ---------------- the new steering wheel (bright fresh wood) ----------------
  const newWheel = new THREE.Group(); newWheel.position.set(0, QH + 3, -38); ship.add(newWheel);
  { const nw = tm('wood', '#d8a868');
    mesh(new THREE.TorusGeometry(1.5, 0.14, 8, 32), nw, newWheel);
    for (let k = 0; k < 8; k++) { const sp = mesh(new THREE.CylinderGeometry(0.075, 0.075, 4.2, 6), nw, newWheel); sp.rotation.z = k * Math.PI / 8; }
    mesh(new THREE.CylinderGeometry(0.35, 0.35, 0.4, 12), MAT.gold, newWheel).rotation.x = Math.PI / 2; }
  shipWheel.visible = false;

  // ---------------- the main sail that burns: a separate copy of the lowest main sail ----------------
  const mainSails = sails.filter(s => s.userData.mast === MASTS.main.z).sort((a, b) => a.position.y - b.position.y);
  const lowSail = mainSails[0];
  const fallSail = lowSail.clone(); fallSail.geometry = lowSail.geometry.clone(); fallSail.geometry.userData.base = lowSail.geometry.userData.base; fallSail.userData = { ...lowSail.userData };
  fallSail.material = MAT.sail.clone(); ship.add(fallSail); fallSail.visible = false;
  const sailBurnM = fallSail.material;
  const sailRopes = [];
  for (const s of [1, -1]) sailRopes.push(rope(ship, [s * 10.3, DECK + 9.3, MASTS.main.z + 1.3], [s * 11.7, 8.8, MASTS.main.z + 1.5], 0.09));
  const sailFlames = [];
  for (let i = 0; i < 60; i++) { const sp = sprite(flameTex, '#ffb050', 2, ship); sp.userData = { u: R1() - 0.5, v: R1() - 0.5, ph: R1(), d: R1() }; sailFlames.push(sp); }
  const sailFireLight = new THREE.PointLight('#9dff70', 0, 70, 1.3); ship.add(sailFireLight);
  // the axe that cuts the sail loose
  const axe = new THREE.Group();
  mesh(new THREE.CylinderGeometry(0.09, 0.09, 2.6, 8), MAT.lightWood, axe, 0, -1.2, 0);
  box(axe, 0.12, 0.7, 0.9, std('#b8bcc4', { metalness: 1, roughness: 0.3 }), 0, -2.3, 0.4);

  // ---------------- the whirlpool ----------------
  const WR = W.whirl.r, WOUT = W.whirl.out;
  const whirlU = { time: { value: 0 }, depth: { value: 70 }, rf: { value: WR }, rout: { value: WOUT }, deep: seaU.deep, shallow: seaU.shallow, skyTop: seaU.skyTop, skyLow: seaU.skyLow,
    sunDir: seaU.sunDir, sunCol: seaU.sunCol, fogCol: seaU.fogCol, fogNear: seaU.fogNear, fogFar: seaU.fogFar, amt: { value: 0 } };
  const whirlG = (() => { const NR = 90, NS = 160, pos = [], idx = [];
    for (let i = 0; i <= NR; i++) { const r = 1 + (WOUT - 1) * (i / NR) ** 1.4; for (let j = 0; j <= NS; j++) { const a = j / NS * 6.283; pos.push(Math.cos(a) * r, 0, Math.sin(a) * r); } }
    for (let i = 0; i < NR; i++) for (let j = 0; j < NS; j++) { const a = i * (NS + 1) + j, b = a + NS + 1; idx.push(a, a + 1, b, b, a + 1, b + 1); }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setIndex(idx); return g; })();
  const whirl = new THREE.Mesh(whirlG, new THREE.ShaderMaterial({ uniforms: whirlU, fog: false,
    vertexShader: `uniform float time, depth, rf, rout, amt; varying vec3 vW; varying float vR; varying float vTh; varying vec3 vN;
      float H(float r){ float f = r < rf ? pow(1. - r / rf, 2.2) : 0.; return -depth * amt * f + amt * 2.5 * exp(-pow((r - rf) / 14., 2.)); }
      void main(){ vec3 p = position; float r = length(p.xz); vR = r; vTh = atan(p.z, p.x);
        p.y = H(r) + amt * 0.6 * sin(vTh * 6. + r * 0.08 - time * 3.);
        float e = 1.5, d = (H(r + e) - H(r - e)) / (2. * e); vec2 dir = p.xz / max(r, 0.01);
        vN = normalize(vec3(-d * dir.x, 1., -d * dir.y));
        vec4 w = modelMatrix * vec4(p, 1.); vW = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }`,
    fragmentShader: `uniform float time, rf, rout, amt; uniform vec3 deep, shallow, skyTop, skyLow, sunDir, sunCol, fogCol; uniform float fogNear, fogFar;
      varying vec3 vW; varying float vR; varying float vTh; varying vec3 vN;
      float h(vec2 p){ return fract(sin(dot(p, vec2(127.1,311.7)))*43758.5453); }
      float n(vec2 p){ vec2 i=floor(p), f=fract(p); f=f*f*(3.-2.*f); return mix(mix(h(i),h(i+vec2(1,0)),f.x), mix(h(i+vec2(0,1)),h(i+vec2(1,1)),f.x), f.y); }
      float fb(vec2 p){ return n(p) * .5 + n(p * 2.1) * .25 + n(p * 4.3) * .125; }
      void main(){
        vec3 V = normalize(cameraPosition - vW); float dist = length(cameraPosition - vW);
        float r = vR, sp = amt * (0.25 + 40. / (r + 20.));
        float s = vTh * 3. + log(r + 4.) * 7. - time * sp * 2.2;
        float streak = smoothstep(0.55, 0.85, fb(vec2(s * 1.2, r * 0.035 - time * 0.2))) * amt;
        float inner = 1. - smoothstep(0., rf, r);
        vec3 N = normalize(vN + vec3(sin(s * 4.) * 0.08, 0., cos(s * 4.) * 0.08) * amt);
        float fres = 0.03 + 0.97 * pow(1. - max(dot(N, V), 0.), 5.);
        vec3 R = reflect(-V, N); vec3 skyc = mix(skyLow, skyTop, smoothstep(0.0, 0.5, R.y));
        vec3 body = mix(shallow, deep * 0.35, inner * inner * amt);
        vec3 c = mix(body, skyc, fres * 0.8 * (1. - inner * 0.6 * amt));
        c += sunCol * pow(max(dot(R, sunDir), 0.), 200.) * 3.;
        float rim = exp(-pow((r - rf) / 18., 2.)) * smoothstep(0.35, 0.7, fb(vec2(vTh * 20. - time * 2., r * 0.1))) * amt;
        c = mix(c, vec3(0.92, 0.95, 1.0), clamp(streak * (0.35 + 0.5 * inner) + rim * 0.8, 0., 0.9));
        c *= 1. - 0.75 * smoothstep(rf * 0.35, 0., r) * amt;
        float fg = smoothstep(fogNear, fogFar, dist);
        gl_FragColor = vec4(mix(c, fogCol, fg), 1.);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }` }));
  whirl.position.set(W.whirl.c[0], 0.02, W.whirl.c[1]); whirl.frustumCulled = false; scene.add(whirl);
  // spray mist rising out of the funnel
  const whirlMist = [];
  for (let i = 0; i < 40; i++) { const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: smokeTex, color: '#dfe8f0', transparent: true, depthWrite: false, opacity: 0 }));
    s.userData = { a: R1() * 6.283, ph: R1(), r: WR * (0.85 + R1() * 0.3) }; scene.add(s); whirlMist.push(s); }

  // ---------------- skeletons (procedural, posed like the R6 rig: Root, Torso, Head, arms, legs) ----------------
  const crackTex = (n, seed) => { const c = document.createElement('canvas'); c.width = c.height = 256; const g = c.getContext('2d');
    g.fillStyle = '#ffffff'; g.fillRect(0, 0, 256, 256); const r = rnd(seed);
    for (let i = 0; i < 900; i++) { g.fillStyle = `rgba(120,100,70,${r() * 0.12})`; g.fillRect(r() * 256, r() * 256, 3, 3); }
    g.strokeStyle = 'rgba(40,28,16,0.95)'; g.lineCap = 'round';
    for (let k = 0; k < n; k++) { let x = r() * 256, y = r() * 256; g.lineWidth = 2 + r() * 2.5; g.beginPath(); g.moveTo(x, y);
      for (let j = 0; j < 7; j++) { x += (r() - 0.5) * 50; y += r() * 30; g.lineTo(x, y); } g.stroke(); }
    const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; return t; };
  const BONE_TEX = [crackTex(0, 1), crackTex(6, 2), crackTex(16, 3), crackTex(34, 4)];
  const boneMat = (c = '#ece2c6') => new THREE.MeshStandardMaterial({ color: c, map: BONE_TEX[0], roughness: 0.75, metalness: 0 });
  const darkM = std('#050403', { roughness: 1 });
  function makeSkel({ mat, coat = false, eye = '#45ff80', helmet = false, crown = false, crystal = false }) {
    const root = new THREE.Group(), bones = {}, pieces = [];
    const mk = (name, parent, x, y, z) => { const o = new THREE.Group(); o.name = name; o.position.set(x, y, z); parent.add(o); bones[name] = o; return o; };
    mk('Root', root, 0, 2, 0); mk('Torso', bones.Root, 0, 0, 0); mk('Head', bones.Torso, 0, 2, 0);
    mk('LeftArm', bones.Torso, 1.5, 1.6, 0); mk('RightArm', bones.Torso, -1.5, 1.6, 0); mk('LeftLeg', bones.Root, 0.5, 0, 0); mk('RightLeg', bones.Root, -0.5, 0, 0);
    const piece = (bone, x = 0, y = 0, z = 0, kind = 'bone') => { const g = new THREE.Group(); g.position.set(x, y, z); bones[bone].add(g); pieces.push({ g, bone, kind }); return g; };
    const cyl = (g, r, len, x, y, z, m = mat, rz = 0, rx = 0) => { const o = mesh(new THREE.CylinderGeometry(r, r * 0.9, len, 8), m, g, x, y, z); o.rotation.set(rx, 0, rz); return o; };
    const ball = (g, r, x, y, z, m = mat) => mesh(new THREE.SphereGeometry(r, 10, 8), m, g, x, y, z);
    // pelvis
    { const p = piece('Root'); mesh(new THREE.BoxGeometry(1.5, 0.45, 0.75), mat, p, 0, -0.05, 0); for (const s of [-1, 1]) ball(p, 0.22, s * 0.5, -0.15, 0); }
    // spine + ribs + sternum + collarbones
    { const sp = piece('Torso'); for (let k = 0; k < 7; k++) { mesh(new THREE.BoxGeometry(0.3, 0.2, 0.3), mat, sp, 0, 0.2 + k * 0.27, -0.25); } }
    for (let k = 0; k < 4; k++) { const rg = piece('Torso', 0, 0.95 + k * 0.25, -0.05);
      const rib = mesh(new THREE.TorusGeometry(0.72 - k * 0.04 - (k === 0 ? 0.08 : 0), 0.075, 6, 16, Math.PI * 1.25), mat, rg, 0, 0, 0); rib.rotation.set(Math.PI / 2, 0, -Math.PI * 0.125 + Math.PI); rib.scale.set(1, 0.85, 1); }
    { const st = piece('Torso'); mesh(new THREE.BoxGeometry(0.22, 1.0, 0.14), mat, st, 0, 1.35, 0.62); for (const s of [-1, 1]) { const cb = mesh(new THREE.BoxGeometry(1.25, 0.16, 0.18), mat, st, s * 0.7, 1.9, 0.2); cb.rotation.z = s * 0.12; } }
    // head: cranium, face, eye sockets, nose, teeth; jaw is its own piece
    const head = piece('Head', 0, 0, 0, 'skull');
    { cyl(head, 0.14, 0.5, 0, 0.2, -0.05);
      const cr = mesh(new THREE.SphereGeometry(0.85, 18, 14), mat, head, 0, 1.0, -0.05); cr.scale.set(1, 0.95, 1.05);
      mesh(new THREE.BoxGeometry(1.25, 0.6, 0.7), mat, head, 0, 0.62, 0.35);
      for (const s of [-1, 1]) { const so = mesh(new THREE.SphereGeometry(0.27, 12, 10), darkM, head, s * 0.33, 0.95, 0.66); so.scale.set(1, 1.05, 0.55); }
      const nose = mesh(new THREE.ConeGeometry(0.13, 0.26, 3), darkM, head, 0, 0.66, 0.69); nose.rotation.set(Math.PI, 0, 0); nose.scale.z = 0.5;
      for (let k = 0; k < 6; k++) mesh(new THREE.BoxGeometry(0.13, 0.17, 0.08), mat, head, -0.35 + k * 0.14, 0.31, 0.68);
      if (helmet) { const hm = std('#3a3830', { metalness: 0.7, roughness: 0.5 }); const hl = mesh(new THREE.SphereGeometry(0.95, 16, 10, 0, 6.283, 0, 1.5), hm, head, 0, 1.08, -0.05); hl.scale.set(1.02, 0.9, 1.08);
        box(head, 0.15, 0.7, 0.12, hm, 0, 1.2, 0.95); mesh(new THREE.ConeGeometry(0.12, 0.7, 6), hm, head, 0, 2.0, -0.1); } }
    const eyes = [];
    for (const s of [-1, 1]) { const e = mesh(new THREE.SphereGeometry(0.1, 8, 6), new THREE.MeshBasicMaterial({ color: eye }), head, s * 0.33, 0.95, 0.72, false);
      const gl = sprite(greenTex, eye, 0.9, head); gl.position.set(s * 0.33, 0.97, 0.8); const fl = sprite(flameTex, eye, 0.7, head); fl.position.set(s * 0.33, 1.2, 0.8); eyes.push({ e, gl, fl, s }); }
    const jaw = piece('Head', 0, 0.45, 0.12, 'jaw');
    { mesh(new THREE.BoxGeometry(1.05, 0.26, 0.72), mat, jaw, 0, -0.12, 0.28); for (let k = 0; k < 6; k++) mesh(new THREE.BoxGeometry(0.12, 0.15, 0.07), mat, jaw, -0.33 + k * 0.13, 0.05, 0.58); }
    // arms: upper bone, elbow, two forearm bones, hand + fingers
    const hands = {};
    for (const side of ['LeftArm', 'RightArm']) {
      ball(piece(side), 0.22, 0, 0, 0);
      const up = piece(side); cyl(up, 0.13, 0.95, 0, -0.5, 0); ball(up, 0.17, 0, -1.0, 0);
      const fo = piece(side); cyl(fo, 0.07, 0.8, 0.08, -1.42, 0); cyl(fo, 0.07, 0.8, -0.08, -1.42, 0);
      const hd = piece(side, 0, -1.85, 0, 'hand'); box(hd, 0.36, 0.14, 0.3, mat, 0, 0, 0); for (let k = 0; k < 4; k++) box(hd, 0.06, 0.38, 0.07, mat, -0.13 + k * 0.087, -0.22, 0.06);
      box(hd, 0.06, 0.26, 0.07, mat, (side === 'LeftArm' ? -1 : 1) * 0.2, -0.12, 0.12);
      hands[side] = hd;
    }
    for (const side of ['LeftLeg', 'RightLeg']) {
      const fe = piece(side); cyl(fe, 0.15, 0.95, 0, -0.5, 0); ball(fe, 0.18, 0, -1.0, 0);
      const ti = piece(side); cyl(ti, 0.12, 0.8, 0, -1.45, 0);
      const ft = piece(side); box(ft, 0.38, 0.16, 0.72, mat, 0, -1.92, 0.14);
    }
    const sk = { root, bones, pieces, eyes, jaw, head, hands, mat };
    if (coat) {
      const cm = tm('leather', '#141216', { roughness: 0.7 }), gold = MAT.gold, cp = (bone, ...a) => { const g = piece(bone, 0, 0, 0, 'coat'); box(g, ...a.slice(0, 3), cm, ...a.slice(3)); return g; };
      cp('Torso', 1.95, 2.1, 0.14, 0, 0.95, -0.62); for (const s of [-1, 1]) { const f = cp('Torso', 0.5, 2.1, 0.14, s * 0.78, 0.95, 0.6); box(f, 0.08, 2.1, 0.16, gold, -s * 0.26 + s * 0.78, 0.95, 0.6);
        for (let k = 0; k < 3; k++) mesh(new THREE.SphereGeometry(0.07, 8, 6), gold, f, s * 0.68, 0.5 + k * 0.5, 0.69); cp('Torso', 0.14, 2.1, 1.2, s * 1.0, 0.95, 0); }
      for (const s of [-1, 1]) { const col = cp('Torso', 0.6, 0.7, 0.14, s * 0.6, 2.15, 0.45); col.children[0].rotation.set(-0.4, 0, s * 0.3); }
      cp('Root', 1.95, 1.7, 0.12, 0, -0.85, -0.55); for (const s of [-1, 1]) { cp('Root', 0.5, 1.6, 0.12, s * 0.78, -0.8, 0.55); cp('Root', 0.12, 1.7, 1.1, s * 1.0, -0.85, 0); }
      for (const side of ['LeftArm', 'RightArm']) { const sl = piece(side, 0, 0, 0, 'coat'); mesh(new THREE.CylinderGeometry(0.36, 0.33, 1.25, 12), cm, sl, 0, -0.55, 0);
        mesh(new THREE.TorusGeometry(0.34, 0.07, 6, 14), gold, sl, 0, -1.15, 0).rotation.x = Math.PI / 2;
        const ep = box(sl, 0.75, 0.16, 0.75, gold, 0, 0.32, 0); for (let k = 0; k < 7; k++) box(sl, 0.05, 0.28, 0.05, gold, -0.33 + k * 0.11, 0.15, 0.36); }
    }
    if (crown) {
      const c = new THREE.Group(); c.position.set(0, 1.62, -0.05); bones.Head.add(c); sk.crown = c;
      mesh(new THREE.CylinderGeometry(0.82, 0.78, 0.42, 24, 1, true), std('#e0b040', { metalness: 1, roughness: 0.25, side: THREE.DoubleSide }), c, 0, 0, 0);
      for (let k = 0; k < 8; k++) { const a = k / 8 * 6.283; mesh(new THREE.ConeGeometry(0.16, 0.5, 4), MAT.gold, c, Math.sin(a) * 0.8, 0.42, Math.cos(a) * 0.8);
        mesh(new THREE.SphereGeometry(0.09, 8, 6), new THREE.MeshStandardMaterial({ color: '#30ff70', emissive: '#20ff60', emissiveIntensity: 2.5 }), c, Math.sin(a) * 0.84, 0.05, Math.cos(a) * 0.84, false); }
    }
    if (crystal) {
      const cg = piece('Torso', 0, 1.25, 0.32, 'crystal'); sk.crystal = cg;
      const cmat = new THREE.MeshStandardMaterial({ color: '#7dffb0', emissive: '#20ff70', emissiveIntensity: 3, roughness: 0.1, metalness: 0.1, transparent: true, opacity: 0.92 });
      const cr = mesh(new THREE.OctahedronGeometry(0.42, 0), cmat, cg, 0, 0, 0, false); cr.scale.set(0.9, 1.5, 0.9); sk.crystalM = cmat; sk.crystalMesh = cr;
      sk.crystalGlow = sprite(greenTex, '#50ff90', 2.4, cg); sk.crystalLight = new THREE.PointLight('#40ff80', 14, 30, 1.6); cg.add(sk.crystalLight);
      // crack lines that appear when the harpoon hits
      const cracks = new THREE.Group(); cg.add(cracks); sk.cracks = cracks;
      for (let k = 0; k < 9; k++) { const c = mesh(new THREE.BoxGeometry(0.035, 0.5 + R1() * 0.4, 0.035), new THREE.MeshBasicMaterial({ color: '#f4fff8' }), cracks, (R1() - 0.5) * 0.3, (R1() - 0.5) * 0.6, 0.2 + R1() * 0.08, false); c.rotation.z = (R1() - 0.5) * 2.2; }
    }
    root.traverse(o => { if (o.isMesh) { o.castShadow = true; o.receiveShadow = true; } });
    for (const p of pieces) p.home = { parent: p.g.parent, pos: p.g.position.clone(), q: p.g.quaternion.clone() };
    return sk;
  }
  function addSkel(key, opts) {
    const sk = makeSkel(opts); ship.add(sk.root);
    const rest = {}; for (const [n, b] of Object.entries(sk.bones)) rest[n] = { q: b.quaternion.clone(), p: b.position.clone() };
    actors[key] = { root: sk.root, bones: sk.bones, rest, face: null, skel: sk };
    return sk;
  }
  const SB_MAT = boneMat('#efe4c4');
  const saltbone = addSkel('saltbone', { mat: SB_MAT, coat: true, crown: true, crystal: true });
  const guardMat = boneMat('#ddd3b8');
  for (let i = 0; i < 8; i++) addSkel('guard' + i, { mat: guardMat, helmet: true });
  // weapons
  function makeSword(sc = 1) { const g = new THREE.Group();
    const bl = mesh(new THREE.BoxGeometry(0.12, 3.4, 0.38), std('#c8ccd4', { metalness: 1, roughness: 0.25 }), g, 0, -2.15, 0.05); bl.rotation.x = 0.06;
    mesh(new THREE.BoxGeometry(0.2, 0.14, 1.0), std('#1a1a1a', { metalness: 0.8, roughness: 0.4 }), g, 0, -0.42, 0);
    mesh(new THREE.TorusGeometry(0.32, 0.05, 6, 14, Math.PI), MAT.gold, g, 0, -0.1, 0.25).rotation.y = Math.PI / 2;
    mesh(new THREE.CylinderGeometry(0.09, 0.09, 0.55, 8), MAT.darkWood, g, 0, -0.05, 0); g.scale.setScalar(sc); g.traverse(o => { if (o.isMesh) o.castShadow = true; }); return g; }
  const sbSword = makeSword(1.0); saltbone.hands.RightArm.add(sbSword); sbSword.position.set(0, 0.1, 0.05);
  function makeSpear() { const g = new THREE.Group(); mesh(new THREE.CylinderGeometry(0.09, 0.09, 7, 6), MAT.darkWood, g, 0, 0, 0);
    mesh(new THREE.ConeGeometry(0.22, 0.9, 6), std('#9aa0a8', { metalness: 1, roughness: 0.3 }), g, 0, 3.9, 0); return g; }
  for (let i = 0; i < 8; i++) { const sp = makeSpear(); sp.name = 'heldSpear'; actors['guard' + i].skel.hands.RightArm.add(sp); sp.position.set(0, -0.1, 0.1); sp.rotation.x = Math.PI / 2; }

  // ---------------- skeleton ships: hulls of planks that fall apart like sticks ----------------
  const tornTex = (() => { const c = document.createElement('canvas'); c.width = 128; c.height = 128; const g = c.getContext('2d'); const r = rnd(5);
    g.fillStyle = '#fff'; g.fillRect(0, 0, 128, 128); g.fillStyle = '#000';
    for (let i = 0; i < 16; i++) { g.beginPath(); g.ellipse(r() * 128, r() * 128, 4 + r() * 12, 3 + r() * 9, r() * 3, 0, 7); g.fill(); }
    g.beginPath(); g.moveTo(0, 128); for (let x = 0; x <= 128; x += 8) g.lineTo(x, 100 + r() * 26); g.lineTo(128, 128); g.fill();
    return new THREE.CanvasTexture(c); })();
  const ghostWood = tm('wood', '#3a332c'), ghostDark = tm('wood', '#221e1a');
  const ghostSailM = new THREE.MeshStandardMaterial({ color: '#141414', alphaMap: tornTex, alphaTest: 0.5, side: THREE.DoubleSide, roughness: 0.95, emissive: '#06200c', emissiveIntensity: 0.6 });
  const ghostCrewMat = boneMat('#d8d0b8');
  const ghosts = [];
  W.ghosts.forEach((gd, gi) => {
    const g = new THREE.Group(); scene.add(g); const r = rnd(70 + gi), S = 0.55, list = [];
    const hw = z => hullHalfWidth(z / S) * S, pr = y => prof(y / S);
    for (let z = -25; z <= 25.5; z += 1.25) for (let y = -2.0; y <= 4.0; y += 0.82) for (const s of [1, -1]) {
      if (r() < 0.07) continue;                                                        // rotten holes
      list.push({ p: v3(s * hw(z) * pr(y), y, z), sc: v3(0.28, 0.78, 1.32), ry: 0, rz: 0 });
    }
    for (let z = -24; z <= 24; z += 1.1) list.push({ p: v3(0, 4.2, z), sc: v3(hw(z) * pr(4.2) * 1.9, 0.2, 1.0), ry: 0, rz: 0 });
    for (const mz of [-8, 9]) { for (let k = 0; k < 4; k++) list.push({ p: v3(0, 7.5 + k * 6, mz), sc: v3(0.6, 6, 0.6), ry: 0, rz: (r() - 0.5) * 0.04 });
      for (const yy of [13, 21, 27]) list.push({ p: v3(0, yy, mz + 0.5), sc: v3(yy > 25 ? 7 : 11, 0.35, 0.35), ry: 0, rz: 0 }); }
    for (let z = -24; z <= 24; z += 2.4) for (const s of [1, -1]) list.push({ p: v3(s * hw(z) * pr(4.2) * 0.95, 5.0, z), sc: v3(0.25, 1.4, 0.25), ry: 0, rz: 0 });
    const im = new THREE.InstancedMesh(new THREE.BoxGeometry(1, 1, 1), r() > 0 ? ghostWood : ghostDark, list.length); im.castShadow = true; im.receiveShadow = true; im.frustumCulled = false; g.add(im);
    list.forEach((it, i) => { const out = it.p.clone().setY(0).normalize(); it.v = v3(out.x * (4 + r() * 10) + (r() - 0.5) * 6, 6 + r() * 14, out.z * (2 + r() * 6) + (r() - 0.5) * 8);
      it.spin = v3((r() - 0.5) * 9, (r() - 0.5) * 9, (r() - 0.5) * 9); it.sink = 0.3 + r() * 0.8; it.delay = r() * 0.25; });
    // tattered black sails
    const gs = [];
    for (const [mz, yy, w, h] of [[-8, 17, 10, 7.5], [-8, 24, 6.5, 5.5], [9, 17, 10, 7.5], [9, 24, 6.5, 5.5]]) { const sm = mesh(new THREE.PlaneGeometry(w, h, 8, 6), ghostSailM, g, 0, yy, mz + 0.9); gs.push(sm); }
    // cannons with green fire in them
    const ports = [];
    for (const s of [1, -1]) for (const z of [-15, -5, 5, 15]) { const x = s * (hw(z) * pr(2.0) + 0.3);
      const c = mesh(new THREE.CylinderGeometry(0.32, 0.4, 2.2, 10), MAT.iron, g, x, 2.0, z); c.rotation.z = Math.PI / 2;
      const fl = sprite(greenTex, '#40ff80', 2.6, g); fl.position.set(x + s * 1.2, 2.0, z); ports.push({ p: v3(x + s * 1.3, 2.0, z), fl, s }); }
    const glow = gi === 2 ? new THREE.PointLight('#40ff80', 0, 60, 1.5) : new THREE.Object3D(); glow.position.set(0, 3, 0); g.add(glow);
    for (const [x, z] of [[2, 14], [-2, -15], [0, 20]]) { const l = sprite(greenTex, '#50ff80', 2, g); l.position.set(x, 6.5, z); }
    // a few skeleton sailors on deck
    const crew = [];
    for (let k = 0; k < 3; k++) { const sk = makeSkel({ mat: ghostCrewMat }); sk.root.position.set((k - 1) * 2.6, 4.3, -2 + k * 7); sk.root.rotation.y = (gd.side || 1) * Math.PI / 2 + (r() - 0.5);
      sk.bones.RightArm.rotation.set(-2.6, 0, 0.2); sk.bones.LeftArm.rotation.set(-0.4, 0, 0.5); g.add(sk.root); crew.push(sk); }
    g.traverse(o => { if (o.isMesh) o.castShadow = true; });
    ghosts.push({ g, im, list, sails: gs, ports, glow, crew, gd });
  });

  // ---------------- cannon fire: green fireballs, Driftwood's iron balls, smoke ----------------
  const fireballs = [];       // { t0, t1, from: fn->Vector3(world), to: fn->Vector3(world), arc, splash }
  const fbSprites = []; for (let i = 0; i < 70; i++) { const s = sprite(flameTex, '#7dff90', 3, scene); s.visible = false; fbSprites.push(s); }
  const balls = []; const ballM = new THREE.InstancedMesh(new THREE.SphereGeometry(0.75, 12, 10), MAT.iron, 40); ballM.frustumCulled = false; scene.add(ballM);
  const puffs = []; const puffS = []; for (let i = 0; i < 80; i++) { const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: smokeTex, color: '#c8c4bc', transparent: true, depthWrite: false, opacity: 0 })); scene.add(s); puffS.push(s); }
  const flashS = []; for (let i = 0; i < 24; i++) { const s = sprite(flameTex, '#ffd080', 6, scene); s.visible = false; flashS.push(s); }

  // ---------------- Skull Island ----------------
  const SK = W.skull;     // cranium centre, radius
  const skullM = tm('rock', '#bdb39a', { side: THREE.DoubleSide });
  const rockM = tm('rock', '#5e5b58'), rockDark = tm('rock', '#3c3a38');
  const eyeDirs = [-1, 1].map(s => v3(s * 0.36, -0.03, -0.93).normalize());
  { // cranium: a sphere with two holes for the eyes (the throne room is inside)
    const g = new THREE.SphereGeometry(SK.r, 96, 64); const P = g.attributes.position, U = g.attributes.uv, I = g.index.array, keep = [];
    for (let i = 0; i < P.count; i++) { U.setXY(i, U.getX(i) * 6.283 * SK.r * 0.5, U.getY(i) * 3.14 * SK.r * 0.5);
      const d = v3(P.getX(i), P.getY(i), P.getZ(i)).normalize(); const nz = 1 + (Math.sin(d.x * 9) * Math.sin(d.y * 7 + 1) * Math.sin(d.z * 8) * 0.018);
      P.setXYZ(i, P.getX(i) * nz, P.getY(i) * nz, P.getZ(i) * nz); }
    const cen = v3();
    for (let f = 0; f < I.length; f += 3) { cen.set(0, 0, 0); for (let k = 0; k < 3; k++) cen.add(v3(P.getX(I[f + k]), P.getY(I[f + k]), P.getZ(I[f + k]))); cen.normalize();
      if (eyeDirs.some(d => cen.angleTo(d) < SK.eyeA)) continue; keep.push(I[f], I[f + 1], I[f + 2]); }
    g.setIndex(keep); g.computeVertexNormals();
    const cr = mesh(g, skullM, island, ...SK.c); cr.scale.set(1, 0.95, 1.05);
    // rims around the eye holes
    for (const d of eyeDirs) { const rim = mesh(new THREE.TorusGeometry(Math.sin(SK.eyeA) * SK.r * 1.02, 3.2, 10, 40), skullM, island); rim.position.set(...SK.c).add(d.clone().multiplyScalar(SK.r * Math.cos(SK.eyeA)).multiply(v3(1, 0.95, 1.05)));
      rim.lookAt(rim.position.clone().add(d)); }
  }
  const eyeCenter = s => v3(...SK.c).add(eyeDirs[s > 0 ? 1 : 0].clone().multiplyScalar(SK.r * 0.96).multiply(v3(1, 0.95, 1.05)));
  // face: cheekbones, the bony muzzle, nose hole, upper teeth; the lower jaw half in the sea
  const faceM = tm('rock', '#b4aa92');
  for (const s of [-1, 1]) { const cb = mesh(new THREE.SphereGeometry(1, 24, 16), faceM, island, s * 50, 62, -42); cb.scale.set(26, 18, 34); }
  { const mz = mesh(new THREE.SphereGeometry(1, 32, 20), faceM, island, 0, 46, -44); mz.scale.set(46, 24, 33);
    const nose = new THREE.Shape(); nose.moveTo(0, 12); nose.lineTo(-8, -6); nose.quadraticCurveTo(0, -10, 8, -6); nose.lineTo(0, 12);
    const nm = mesh(new THREE.ShapeGeometry(nose), darkM, island, 0, 63, -78.6, false); nm.rotation.y = Math.PI;
    for (let k = 0; k < 11; k++) { const a = -1.05 + k * 0.21, tz = -44 - Math.cos(a) * 33, tx = Math.sin(a) * 40;
      const th = mesh(wbox(6.2, 15, 6), tm('rock', '#e2d8bc'), island, tx, 27, tz); th.rotation.y = -a; }
    const mand = mesh(new THREE.SphereGeometry(1, 32, 16, 0, 6.283, Math.PI * 0.5, Math.PI * 0.5), faceM, island, 0, 14, -40); mand.scale.set(44, 22, 36);
    for (let k = 0; k < 11; k++) { const a = -1.0 + k * 0.2, tz = -41 - Math.cos(a) * 34, tx = Math.sin(a) * 41;
      const th = mesh(wbox(5.6, 12, 5.6), tm('rock', '#e2d8bc'), island, tx, 15, tz); th.rotation.y = -a; }
    // the dark mouth behind the teeth
    const mouth = mesh(new THREE.SphereGeometry(1, 24, 12), darkM, island, 0, 22, -48, false); mouth.scale.set(34, 9, 24);
  }
  // green fire burning in the eyes, seen from outside
  const eyeFires = [];
  for (const s of [-1, 1]) { const c = eyeCenter(s); const g = new THREE.Group(); g.position.copy(c).add(v3(0, -4, 6)); island.add(g);
    const fl = []; for (let i = 0; i < 16; i++) { const sp = sprite(flameTex, '#50ff80', 10, g); sp.userData = { ph: i / 16, ox: (R1() - 0.5) * 16, oz: (R1() - 0.5) * 6 }; fl.push(sp); }
    const big = sprite(greenTex, '#40ff70', 60, g, 0.6); const L = new THREE.PointLight('#40ff80', 0, 260, 1.2); L.position.set(0, 4, -12); g.add(L);
    eyeFires.push({ g, fl, big, L }); }
  // rocks and cliffs around the skull; the front pair of cliffs is where the guards stand
  function rockBlob(x, y, z, sx, sy, sz, seed, m = rockM) {
    const g = new THREE.IcosahedronGeometry(1, 3), P = g.attributes.position, r = rnd(seed), off = [r() * 9, r() * 9, r() * 9];
    for (let i = 0; i < P.count; i++) { const px = P.getX(i), py = P.getY(i), pz = P.getZ(i); const n = 1 + 0.22 * Math.sin(px * 3 + off[0]) * Math.sin(py * 2.6 + off[1]) + 0.12 * Math.sin(pz * 5.1 + off[2]) * Math.sin(px * 4.4);
      P.setXYZ(i, px * n * sx, py * n * sy, pz * n * sz); }
    g.computeVertexNormals(); const uv = g.attributes.uv; for (let i = 0; i < P.count; i++) uv.setXY(i, P.getX(i) + P.getZ(i), P.getY(i));
    return mesh(g, m, island, x, y, z);
  }
  for (const [x, y, z, w, d] of W.ledges) box(island, w, 3, d, rockDark, x, y - 1.5, z);
  for (const [x, y, z, sx, sy, sz] of W.cliffs) rockBlob(x, y, z, sx, sy, sz, Math.round(x * 7 + z), R1() > 0.5 ? rockM : rockDark);
  { const r = rnd(91); for (let i = 0; i < 46; i++) { const a = r() * 6.283, d = 95 + r() * 120; if (Math.cos(a) < -0.55) continue;   // keep the channel to the mouth open
      rockBlob(Math.sin(a) * d, -2 + r() * 6, Math.cos(a) * d * 0.9 + 10, 8 + r() * 16, 6 + r() * 18, 8 + r() * 16, i + 200, r() > 0.5 ? rockM : rockDark); } }
  // rough steps from the water up into the mouth
  for (let k = 0; k < 9; k++) { const z = -108 + k * 5.2, y = -1 + k * 2.0; rockBlob((k % 2 ? 3 : -3), y, z, 9, 2.2, 3.6, 400 + k, rockDark); }
  // mist around the island
  const mists = [];
  for (let i = 0; i < 46; i++) { const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: smokeTex, color: '#cfd8d4', transparent: true, depthWrite: false, opacity: 0, fog: true }));
    const a = R1() * 6.283, d = 110 + R1() * 260; s.position.set(Math.sin(a) * d, 6 + R1() * 26, Math.cos(a) * d - 40); s.userData = { b: s.position.clone(), ph: R1() * 6, sz: 60 + R1() * 90 };
    island.add(s); mists.push(s); }
  // fog bank sprites for the battle (moved to the ghost ships)
  const fogBank = [];
  for (let i = 0; i < 40; i++) { const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: smokeTex, color: '#c8d0cc', transparent: true, depthWrite: false, opacity: 0 }));
    s.userData = { x: (R1() - 0.5) * 420, y: 4 + R1() * 30, z: 220 + R1() * 260, sz: 60 + R1() * 80, ph: R1() * 6 }; scene.add(s); fogBank.push(s); }

  // ---------------- the throne room inside the skull ----------------
  const room = new THREE.Group(); island.add(room);
  const floorM = tm('slab', '#5a564e'), floorM2 = tm('slab', '#4a463f');
  const CRZ = W.crackZ;
  const crackLine = (() => { const r = rnd(17), P = []; for (let x = -80; x <= 80; x += 5) P.push([x, CRZ + (r() - 0.5) * 4 + Math.sin(x * 0.07) * 3]); return P; })();
  function halfFloor(front) {
    const RX = 72.5, RZ = 75.5, xe = RX * Math.sqrt(1 - (CRZ / RZ) ** 2), s = new THREE.Shape(), aR = Math.asin(CRZ / RZ), arc = [];
    const a1 = front ? -Math.PI - aR : Math.PI - aR;
    for (let k = 1; k < 64; k++) { const a = aR + (a1 - aR) * k / 64; arc.push([Math.cos(a) * RX, Math.sin(a) * RZ]); }
    s.moveTo(xe, CRZ); for (const [x, z] of arc) s.lineTo(x, z); s.lineTo(-xe, CRZ);
    for (const [x, z] of crackLine) if (Math.abs(x) < xe - 1) s.lineTo(x, z);
    s.lineTo(xe, CRZ);
    const g = new THREE.ExtrudeGeometry(s, { depth: 3, bevelEnabled: false, curveSegments: 4 }); g.rotateX(Math.PI / 2);
    const P = g.attributes.position, uv = g.attributes.uv; for (let i = 0; i < P.count; i++) uv.setXY(i, P.getX(i), P.getZ(i));
    return mesh(g, front ? floorM2 : floorM, room, 0, FY, 0);
  }
  const floorBack = halfFloor(false), floorFront = halfFloor(true);
  // the glowing abyss under the floor
  const abyss = mesh(new THREE.PlaneGeometry(200, 200), new THREE.MeshBasicMaterial({ color: '#2aff6a' }), room, 0, FY - 10, 0, false); abyss.rotation.x = -Math.PI / 2;
  const abyssLight = new THREE.PointLight('#40ff80', 0, 60, 1.3); abyssLight.position.set(0, FY - 3, CRZ); room.add(abyssLight);
  const abyssGlow = []; for (let i = 0; i < 20; i++) { const s = sprite(greenTex, '#40ff80', 6, room, 0); s.position.set(-60 + i * 6.3, FY - 1, CRZ - 2 + (R1() - 0.5) * 2); abyssGlow.push(s); }
  // the stair hole the crew climbs out of
  box(room, 10, 0.3, 12, darkM, 0, FY + 0.05, W.stairs[2], false);
  for (let k = 0; k < 5; k++) box(room, 9, 0.8, 2, rockDark, 0, FY - 0.6 - k * 1.2, W.stairs[2] - 4 + k * 2.0);
  for (const s of [-1, 1]) box(room, 0.8, 1.2, 12.5, rockM, s * 5.4, FY + 0.6, W.stairs[2]);
  // carpet from the stairs to the throne
  { const cg = new THREE.PlaneGeometry(7, W.throne[2] - W.stairs[2] - 8); cg.rotateX(-Math.PI / 2); mesh(cg, tm('canvas', '#4a0e12'), room, 0, FY + 0.06, (W.throne[2] + W.stairs[2]) / 2 + 2, false);
    for (const s of [-1, 1]) box(room, 0.3, 0.08, W.throne[2] - W.stairs[2] - 8, MAT.gold, s * 3.4, FY + 0.08, (W.throne[2] + W.stairs[2]) / 2 + 2, false); }
  // the throne of bones on its dais
  const TH = v3(...W.throne);
  const throneG = new THREE.Group(); throneG.position.copy(TH); room.add(throneG);
  const thBone = boneMat('#e6dcc0'); thBone.map = BONE_TEX[1];
  { box(throneG, 18, 1.6, 14, rockDark, 0, 0.8, 2); box(throneG, 14, 1.6, 10, rockM, 0, 2.4, 3);
    const boneStick = (x, y, z, len, rx = 0, rz = 0, r = 0.28) => { const b = new THREE.Group(); b.position.set(x, y, z); b.rotation.set(rx, 0, rz); throneG.add(b);
      mesh(new THREE.CylinderGeometry(r, r, len, 8), thBone, b); for (const e of [-1, 1]) for (const o of [-1, 1]) mesh(new THREE.SphereGeometry(r * 1.25, 8, 6), thBone, b, o * r * 0.8, e * len / 2, 0); };
    for (let k = 0; k < 9; k++) boneStick(-3.6 + k * 0.9, 4.2, 1.2, 3.2, 0, 0, 0.32);            // seat front
    for (let k = 0; k < 7; k++) boneStick(0, 5.0 + 0, 1.0 + k * 0.6 - 0.6, 8, 0, Math.PI / 2, 0.3);  // seat top
    for (let k = 0; k < 13; k++) { const a = (k - 6) * 0.13; boneStick(Math.sin(a) * 8, 11 + Math.cos(a) * 4.5 - 4, 4.6, 12 - Math.abs(k - 6) * 0.7, 0.12, -a, 0.3); }   // back, fanned
    for (const s of [-1, 1]) { boneStick(s * 4.5, 6.4, 1.6, 5, Math.PI / 2, 0, 0.35); boneStick(s * 4.5, 5.2, -0.6, 2.6, 0, 0, 0.3);
      const sk = mesh(new THREE.SphereGeometry(1.05, 14, 10), thBone, throneG, s * 4.5, 7.4, -0.8); sk.scale.set(1, 0.95, 1.1);
      for (const e of [-1, 1]) mesh(new THREE.SphereGeometry(0.3, 8, 6), darkM, throneG, s * 4.5 + e * 0.38, 7.45, -1.75); }
    for (let k = 0; k < 5; k++) { const a = (k - 2) * 0.42; const sk = mesh(new THREE.SphereGeometry(1.2, 14, 10), thBone, throneG, Math.sin(a) * 7.5, 15.2 + Math.cos(a) * 2.5, 4.8);
      for (const e of [-1, 1]) mesh(new THREE.SphereGeometry(0.34, 8, 6), new THREE.MeshBasicMaterial({ color: '#40ff80' }), throneG, Math.sin(a) * 7.5 + e * 0.42, 15.25 + Math.cos(a) * 2.5, 3.7, false); }
    throneG.traverse(o => { if (o.isMesh) o.castShadow = true; }); }
  const hatPeg = v3(TH.x + 4.6, TH.y + 8.0, TH.z - 1.2);                // the dead man's hat ends up hanging on the throne
  // braziers with green fire
  const braziers = [];
  for (const [x, z] of W.braziers) { const g = new THREE.Group(); g.position.set(x, FY, z); room.add(g);
    for (let k = 0; k < 3; k++) { const a = k * 2.094; const leg = mesh(new THREE.CylinderGeometry(0.15, 0.15, 5, 6), MAT.iron, g, Math.sin(a) * 0.9, 2.4, Math.cos(a) * 0.9); leg.rotation.set(Math.cos(a) * 0.25, 0, -Math.sin(a) * 0.25); }
    mesh(new THREE.CylinderGeometry(1.8, 0.9, 1.1, 16, 1, true), std('#1e1e22', { metalness: 0.8, roughness: 0.4, side: THREE.DoubleSide }), g, 0, 5.2, 0);
    const fl = []; for (let i = 0; i < 12; i++) { const s = sprite(flameTex, '#60ff90', 2.4, g); s.userData = { ph: i / 12, ox: (R1() - 0.5) * 1.6, oz: (R1() - 0.5) * 1.6 }; fl.push(s); }
    const L = braziers.length < 4 ? new THREE.PointLight('#40ff80', 0, 55, 1.3) : new THREE.Object3D(); L.position.set(0, 8, 0); g.add(L); braziers.push({ g, fl, L, p: v3(x, FY + 6.5, z) }); }
  // bone pillars, hanging chains, banners, treasure and piles of bones
  for (const [x, z] of W.pillars) { const g = new THREE.Group(); g.position.set(x, FY, z); room.add(g);
    for (let k = 0; k < 14; k++) { const sk = mesh(new THREE.SphereGeometry(1.3, 12, 9), thBone, g, Math.sin(k * 2.4) * 1.2, 1.2 + k * 2.1, Math.cos(k * 2.4) * 1.2); sk.rotation.y = k * 2.4;
      for (const e of [-1, 1]) mesh(new THREE.SphereGeometry(0.35, 8, 6), darkM, g, Math.sin(k * 2.4) * 2.2 + e * 0.45 * Math.cos(k * 2.4), 1.25 + k * 2.1, Math.cos(k * 2.4) * 2.2 - e * 0.45 * Math.sin(k * 2.4)); }
    mesh(new THREE.CylinderGeometry(1.6, 2.2, 30, 10), rockDark, g, 0, 15, 0); }
  { const chainM = std('#2a2a2e', { metalness: 0.9, roughness: 0.4 });
    for (const [x, z, len] of [[-22, 5, 26], [18, 18, 30], [-8, 30, 20], [26, -14, 24], [-30, -18, 28]]) for (let k = 0; k < len; k++) { const l = mesh(new THREE.TorusGeometry(0.35, 0.09, 5, 10), chainM, room, x, FY + 58 - k * 0.6, z, false); l.rotation.y = k % 2 ? Math.PI / 2 : 0; } }
  const bannerTex = (() => { const c = document.createElement('canvas'); c.width = 128; c.height = 256; const g = c.getContext('2d'); g.fillStyle = '#0e0e10'; g.fillRect(0, 0, 128, 256);
    g.fillStyle = '#3dff7a'; g.beginPath(); g.ellipse(64, 100, 34, 36, 0, 0, 7); g.fill(); g.fillRect(44, 120, 40, 26); g.fillStyle = '#0e0e10';
    for (const s of [-1, 1]) { g.beginPath(); g.ellipse(64 + s * 15, 102, 10, 12, 0, 0, 7); g.fill(); } for (let k = 0; k < 4; k++) g.fillRect(48 + k * 10, 132, 3, 14);
    g.fillStyle = '#c9a040'; g.fillRect(0, 0, 128, 10); g.beginPath(); g.moveTo(0, 256); for (let x = 0; x <= 128; x += 16) g.lineTo(x, 236 + (x / 16 % 2) * 20); g.lineTo(128, 256); g.fill();
    const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t; })();
  for (const [x, z, ry] of W.banners) { const b = mesh(new THREE.PlaneGeometry(6, 12), new THREE.MeshStandardMaterial({ map: bannerTex, side: THREE.DoubleSide, roughness: 0.9, alphaTest: 0.5 }), room, x, FY + 22, z, false); b.rotation.y = ry; }
  { const goldC = std('#e8b84a', { metalness: 1, roughness: 0.3 }); const r = rnd(55);
    for (const [x, z, s] of W.treasure) { const h = mesh(new THREE.SphereGeometry(s, 16, 8, 0, 6.283, 0, Math.PI / 2), goldC, room, x, FY, z); h.scale.y = 0.45;
      for (let k = 0; k < 4; k++) { const ch = box(room, 2.2, 1.4, 1.5, tm('wood', '#6a3a1e'), x + (r() - 0.5) * s * 2, FY + 0.7, z + (r() - 0.5) * s * 2); ch.rotation.y = r() * 3; } }
    const coin = new THREE.InstancedMesh(new THREE.CylinderGeometry(0.28, 0.28, 0.06, 10), goldC, 300); const m = new THREE.Matrix4(), q2 = new THREE.Quaternion();
    for (let i = 0; i < 300; i++) { const [x, z, s] = W.treasure[i % W.treasure.length]; const a = r() * 6.283, d = s * (0.8 + r() * 1.2); q2.setFromEuler(new THREE.Euler(r() * 0.4, r() * 3, 0)); m.compose(v3(x + Math.cos(a) * d, FY + 0.04, z + Math.sin(a) * d), q2, v3(1, 1, 1)); coin.setMatrixAt(i, m); }
    room.add(coin);
    const pile = new THREE.InstancedMesh(new THREE.CylinderGeometry(0.18, 0.18, 1.6, 6), thBone, 260);
    for (let i = 0; i < 260; i++) { const [x, z] = W.bonePiles[i % W.bonePiles.length]; const a = r() * 6.283, d = r() * 4; q2.setFromEuler(new THREE.Euler(Math.PI / 2 + (r() - 0.5), r() * 6, (r() - 0.5)));
      m.compose(v3(x + Math.cos(a) * d, FY + 0.2 + r() * 1.4 * (1 - d / 4), z + Math.sin(a) * d), q2, v3(1, 1, 1)); pile.setMatrixAt(i, m); }
    pile.castShadow = true; room.add(pile);
    for (const [x, z] of W.bonePiles) for (let k = 0; k < 3; k++) { const s2 = mesh(new THREE.SphereGeometry(0.75, 12, 9), thBone, room, x + (r() - 0.5) * 3, FY + 0.7 + k * 0.3, z + (r() - 0.5) * 3); s2.rotation.y = r() * 6; } }
  // green light streams flowing into the crystal
  const streams = []; for (let i = 0; i < 110; i++) { const s = sprite(greenTex, '#60ff90', 1.2, room, 0); s.userData = { src: i % (W.braziers.length + 2), ph: R1(), w: (R1() - 0.5) * 6 }; streams.push(s); }
  const roomFill = new THREE.PointLight('#b0b8c8', 0, 140, 1.1); roomFill.position.set(0, FY + 40, 0); room.add(roomFill);
  const rocksFall = []; const rockFallM = new THREE.InstancedMesh(new THREE.DodecahedronGeometry(1, 0), rockM, 60); rockFallM.frustumCulled = false; rockFallM.castShadow = true; island.add(rockFallM);
  // stone that grows over the hero's feet
  const stoneFeet = new THREE.Group(); room.add(stoneFeet);
  { const r = rnd(66); for (let i = 0; i < 16; i++) { const a = r() * 6.283, d = 0.4 + r() * 1.2; const b = mesh(new THREE.DodecahedronGeometry(0.45 + r() * 0.4, 0), tm('rock', '#6a665e'), stoneFeet, Math.cos(a) * d, 0.2 + r() * 0.9, Math.sin(a) * d); b.rotation.set(r() * 3, r() * 3, r() * 3); b.userData.k = r(); } }

  // ---------------- the hero's right hand: fingers that turn to bone, and green fire running up the arm ----------------
  const heroHand = new THREE.Group(); const skinM = std('#f0c8a0', { roughness: 0.6 }), handBone = boneMat('#efe6cc');
  { box(heroHand, 0.62, 0.22, 0.5, skinM, 0, -0.05, 0); }
  const fingers = [];
  for (let k = 0; k < 5; k++) { const g = new THREE.Group(); const thumb = k === 4; g.position.set(thumb ? 0.36 : -0.24 + k * 0.16, thumb ? -0.05 : -0.16, thumb ? 0.18 : 0.08); if (thumb) g.rotation.z = 0.7; heroHand.add(g);
    const skin = box(g, 0.14, thumb ? 0.34 : 0.46, 0.15, skinM, 0, -0.2, 0); const bone = new THREE.Group(); g.add(bone);
    for (let j = 0; j < 3; j++) { mesh(new THREE.CylinderGeometry(0.045, 0.045, 0.13, 6), handBone, bone, 0, -0.07 - j * 0.15, 0); mesh(new THREE.SphereGeometry(0.06, 6, 5), handBone, bone, 0, -0.15 - j * 0.15, 0); }
    fingers.push({ g, skin, bone }); }
  const armFlames = []; for (let i = 0; i < 26; i++) { const s = sprite(flameTex, '#50ff80', 0.9, null); s.userData = { u: i / 26, ph: R1() }; armFlames.push(s); }
  const armLight = new THREE.PointLight('#40ff80', 0, 16, 1.4); scene.add(armLight);
  const harpoon = new THREE.Group();
  { mesh(new THREE.CylinderGeometry(0.1, 0.1, 6.5, 8), MAT.lightWood, harpoon, 0, 0, 0); const tip = std('#b8bcc4', { metalness: 1, roughness: 0.3 });
    mesh(new THREE.ConeGeometry(0.28, 1.1, 8), tip, harpoon, 0, 3.75, 0); for (const s of [-1, 1]) { const b = mesh(new THREE.ConeGeometry(0.1, 0.6, 5), tip, harpoon, s * 0.22, 3.2, 0); b.rotation.z = Math.PI + s * 0.5; }
    mesh(new THREE.TorusGeometry(0.16, 0.04, 6, 10), MAT.iron, harpoon, 0, -3.2, 0); harpoon.traverse(o => { if (o.isMesh) o.castShadow = true; }); }
  ship.add(harpoon);
  // the spyglass
  const spyglass = new THREE.Group();
  { const brass = std('#c8a050', { metalness: 1, roughness: 0.3 }); mesh(new THREE.CylinderGeometry(0.16, 0.2, 1.4, 12), brass, spyglass, 0, 0.6, 0); mesh(new THREE.CylinderGeometry(0.21, 0.26, 1.3, 12), std('#3a2418', { roughness: 0.6 }), spyglass, 0, -0.6, 0);
    mesh(new THREE.CylinderGeometry(0.28, 0.28, 0.2, 12), brass, spyglass, 0, -1.3, 0); }
  // the grabbing hand that comes out of the pile
  const grabArm = new THREE.Group(); room.add(grabArm);
  { cylGA(grabArm); }
  function cylGA(g) { const fo = new THREE.Group(); g.add(fo); for (const s of [-1, 1]) mesh(new THREE.CylinderGeometry(0.08, 0.07, 1.6, 6), SB_MAT, fo, s * 0.09, -0.8, 0);
    mesh(new THREE.SphereGeometry(0.18, 8, 6), SB_MAT, fo, 0, 0, 0); box(fo, 0.4, 0.14, 0.34, SB_MAT, 0, -1.7, 0);
    const fs = []; for (let k = 0; k < 4; k++) { const f = new THREE.Group(); f.position.set(-0.14 + k * 0.095, -1.78, 0.1); fo.add(f); box(f, 0.065, 0.45, 0.07, SB_MAT, 0, -0.2, 0); fs.push(f); }
    g.userData.fingers = fs; const gl = sprite(greenTex, '#50ff80', 2.5, fo); gl.position.y = -1.2; }
  // whispering green wisps around the new emperor's head
  const wisps = []; for (let i = 0; i < 40; i++) { const s = sprite(greenTex, '#60ff90', 0.6, room, 0); s.userData = { k: i % 5, ph: i / 40 }; wisps.push(s); }

  // ---------------- every ship in the world: the fleet sailing to war ----------------
  const crestTex = (bg, fg, kind) => { const c = document.createElement('canvas'); c.width = 128; c.height = 96; const g = c.getContext('2d'); g.fillStyle = bg; g.fillRect(0, 0, 128, 96);
    g.fillStyle = fg; if (kind === 0) { g.beginPath(); g.arc(64, 48, 26, 0, 7); g.fill(); } else if (kind === 1) { g.fillRect(0, 36, 128, 24); g.fillRect(52, 0, 24, 96); }
    else if (kind === 2) { g.beginPath(); g.moveTo(64, 14); g.lineTo(96, 80); g.lineTo(32, 80); g.fill(); } else { for (let k = 0; k < 5; k++) { const a = k * 1.2566 - 1.57; g.beginPath(); g.arc(64 + Math.cos(a) * 26, 48 + Math.sin(a) * 26, 9, 0, 7); g.fill(); } }
    const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t; };
  const CREST = [['#c0262c', '#ffd23f'], ['#1e4a8a', '#ffffff'], ['#1f7a3a', '#f4efe4'], ['#f4efe4', '#c0262c'], ['#6a2a8a', '#ffd23f'], ['#ffd23f', '#1a1a1a']];
  const fleet = [];
  W.fleet.forEach(([x, z, sc], i) => {
    const g = new THREE.Group(); buildShip(g, false); g.position.set(x, 0, z); g.rotation.y = Math.atan2(-x, -z); g.scale.setScalar(sc); scene.add(g);
    const flag = new THREE.Mesh(new THREE.PlaneGeometry(12, 8, 10, 4), new THREE.MeshStandardMaterial({ map: crestTex(...CREST[i % 6], i % 4), side: THREE.DoubleSide, roughness: 0.8, emissive: '#ffffff', emissiveMap: null, emissiveIntensity: 0 }));
    flag.geometry.translate(6, 0, 0); flag.userData.base = Float32Array.from(flag.geometry.attributes.position.array); g.add(flag);
    const outs = []; for (const s of [1, -1]) for (const cz of [-22, -10, 2, 14, 26]) { const c = mesh(new THREE.CylinderGeometry(0.5, 0.65, 4, 10), MAT.iron, g, s * (hullHalfWidth(cz) - 1.2), 4.2, cz); c.rotation.z = s * Math.PI / 2; outs.push({ c, s, cz }); }
    const lights = []; for (let k = 0; k < 8; k++) { const l = sprite(warmGlow, '#ffc070', 7, g); l.position.set((k % 2 ? 1 : -1) * 11, 9.5, -36 + k * 10); lights.push(l); }
    const top = sprite(warmGlow, '#ffd090', 10, g); top.position.set(0, 52, 2);
    fleet.push({ g, flag, outs, base: v3(x, 0, z), sc, i });
  });
  const farLights = (() => { const r = rnd(123), P = []; for (let i = 0; i < 260; i++) { const a = r() * 6.283, d = 2600 + r() * 2600; P.push(Math.sin(a) * d, 6 + r() * 10, Math.cos(a) * d); }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3));
    const p = new THREE.Points(g, new THREE.PointsMaterial({ color: '#ffc070', size: 3.5, sizeAttenuation: false, transparent: true, depthWrite: false, fog: false })); p.frustumCulled = false; scene.add(p); return p; })();

  // ---------------- the Saltbone collapse: every bone becomes a loose piece in the room ----------------
  const loose = new THREE.Group(); room.add(loose);
  let looseOn = false, looseCache = null;
  const shotAt = t => STORY.SHOTS.find(s => t >= s.from && t < s.to) || STORY.SHOTS[STORY.SHOTS.length - 1];
  function placeActorRoot(a, def, lt) { a.root.position.set(def.pos[0], actorY(def), def.pos[2]); a.root.scale.setScalar(def.scale || 1); poseActor(a, def, lt); }
  function buildLooseCache() {
    const sh = shotAt(BT.apart - 0.001), def = sh.actors.saltbone, a = actors.saltbone;
    const prevStage = stage; stage = room.parent === island ? island : island; if (a.root.parent !== island) island.add(a.root);
    placeActorRoot(a, def, BT.apart - 0.001 - sh.from); applySaltbone(BT.apart - 0.001, sh); island.updateMatrixWorld(true);
    const inv = new THREE.Matrix4().copy(room.matrixWorld).invert(); const r = rnd(808);
    looseCache = saltbone.pieces.map((p, i) => { const m = new THREE.Matrix4().multiplyMatrices(inv, p.g.matrixWorld); const P = v3(), Q = new THREE.Quaternion(), Sc = v3(); m.decompose(P, Q, Sc);
      const out = P.clone().sub(v3(def.pos[0], P.y, def.pos[2])); out.y = 0; if (out.lengthSq() < 0.01) out.set(r() - 0.5, 0, r() - 0.5); out.normalize();
      const pile = { P, Q, S: Sc.x, v: v3(out.x * (0.8 + r() * 2.2), r() * 2.5, out.z * (0.8 + r() * 2.2)), axis: v3(r() - 0.5, r() - 0.5, r() - 0.5).normalize(), spin: 3 + r() * 7, delay: (1 - (P.y - FY) / 10) * 0.25 * r(), rest: 0.25 + r() * 0.35, kind: p.kind };
      if (p.kind === 'skull') { pile.final = W.skullRest; }
      if (p.kind === 'jaw') { pile.final = W.jawRest; }
      return pile; });
    stage = prevStage;
  }
  function setLoose(on) {
    if (on === looseOn) return; looseOn = on;
    for (const p of saltbone.pieces) { if (on) loose.add(p.g); else { p.home.parent.add(p.g); p.g.position.copy(p.home.pos); p.g.quaternion.copy(p.home.q); p.g.scale.setScalar(1); } }
  }
  const qa = new THREE.Quaternion(), qb = new THREE.Quaternion();
  function updateLoose(t) {
    const G = 32;
    saltbone.pieces.forEach((p, i) => { const c = looseCache[i]; const dt = Math.max(0, t - BT.apart - c.delay);
      p.g.scale.setScalar(c.S);
      if (c.final) { const k = ease.io(clamp01(dt / 0.9)); const F = c.final; const fp = v3(F[0], FY + F[1], F[2]);
        p.g.position.copy(c.P).lerp(fp, k); p.g.position.y += Math.sin(Math.PI * k) * 0.8;
        qb.setFromEuler(new THREE.Euler(F[3] || 0, F[4] || 0, F[5] || 0, 'YXZ')); p.g.quaternion.copy(c.Q).slerp(qb, k);
        if (c.kind === 'jaw' && t > BT.speak - 0.2) { const vl = villainLines.find(l => t > l.from - 0.05 && t < l.to + 0.1); const o = vl && vl.from > BT.speak - 1 ? 0.25 + 0.25 * Math.abs(Math.sin((t - vl.from) * 9)) : 0.05; p.g.rotateX(o); }
        return; }
      const floor = FY + c.rest * c.S;
      let y = c.P.y + c.v.y * dt - 0.5 * G * dt * dt, land = dt;
      if (y < floor) { const a = 0.5 * G, b = -c.v.y, cc = floor - c.P.y; land = (-b + Math.sqrt(Math.max(0, b * b - 4 * a * cc))) / (2 * a); y = floor + Math.abs(Math.sin((dt - land) * 10)) * Math.exp(-(dt - land) * 6) * 0.25; }
      const tm2 = Math.min(dt, land) + (dt > land ? (1 - Math.exp(-(dt - land) * 4)) * 0.15 : 0);
      p.g.position.set(c.P.x + c.v.x * tm2, y, c.P.z + c.v.z * tm2);
      p.g.quaternion.copy(c.Q).premultiply(qa.setFromAxisAngle(c.axis, c.spin * Math.min(dt, land) + (dt > land ? 0 : 0)));
    });
  }
  const linesOf = sp => Object.values(STORY.LINES).filter(l => l.speaker === sp);
  const villainLines = linesOf('E');
  // Saltbone's state before the collapse: eyes, crystal, crack textures, jaw, sword
  function applySaltbone(t, shot) {
    const sk = saltbone;
    const flick = t > BT.flicker && t < BT.apart ? (Math.sin(t * 37) > 0.2 ? 1 : 0.15) * (1 - 0.6 * ramp(t, BT.flicker, BT.apart)) : 1;
    const eyeOn = (t < BT.apart ? flick : 0) + (t > BT.speak - 0.6 && t < BT.armFire + 2 ? ramp(t, BT.speak - 0.6, BT.speak) : 0) + (t > BT.grab - 0.2 && t < BT.speak ? 0.8 : 0);
    for (const e of sk.eyes) { e.gl.material.opacity = Math.min(1, eyeOn); e.fl.material.opacity = Math.min(1, eyeOn) * (0.6 + 0.4 * Math.sin(t * 13 + e.s)); e.fl.position.y = 1.2 + Math.sin(t * 9 + e.s) * 0.06; e.e.visible = eyeOn > 0.1; }
    const crackK = t > BT.hit ? 1 : 0, dim = t < BT.hit ? 1 : t < BT.apart ? 0.65 * (Math.sin(t * 29) > -0.3 ? 1 : 0.3) * (1 - 0.7 * ramp(t, BT.crack, BT.apart)) : 0.04;
    sk.crystalM.emissiveIntensity = 3 * dim + (t > BT.hit && t < BT.hit + 0.3 ? 6 : 0); sk.crystalGlow.material.opacity = Math.min(1, dim + (shot.streams ? 0.4 : 0)); sk.crystalLight.intensity = 14 * dim;
    sk.crystalGlow.scale.setScalar(2.4 * (shot.streams ? 1.4 + 0.2 * Math.sin(t * 8) : 1));
    sk.cracks.visible = crackK > 0; sk.cracks.scale.setScalar(0.4 + 0.6 * ease.out(ramp(t, BT.hit, BT.crack + 0.3)));
    sk.crystalM.color.set(t > BT.apart ? '#2a3a30' : '#7dffb0');
    const st = t < BT.cracking ? 0 : t < BT.cracking + 0.6 ? 1 : t < BT.jawLoose + 0.3 ? 2 : 3;
    if (SB_MAT.map !== BONE_TEX[st]) { SB_MAT.map = BONE_TEX[st]; SB_MAT.needsUpdate = true; }
    // jaw: talking on his lines, then hanging loose
    const vl = villainLines.find(l => t > l.from - 0.05 && t < l.to + 0.1);
    let jo = vl && t < BT.apart ? 0.2 + 0.2 * Math.abs(Math.sin((t - vl.from) * 9)) : 0.03;
    if (t > BT.jawLoose) { jo = 0.55 + 0.1 * Math.sin((t - BT.jawLoose) * 5) * Math.exp(-(t - BT.jawLoose) * 1.5); }
    if (!looseOn) { sk.jaw.rotation.set(jo, 0, t > BT.jawLoose ? 0.22 * ease.out(ramp(t, BT.jawLoose, BT.jawLoose + 0.4)) : 0); sk.jaw.position.y = 0.45 - (t > BT.jawLoose ? 0.15 * ease.out(ramp(t, BT.jawLoose, BT.jawLoose + 0.4)) : 0); }
  }

  // sword: in his hand, then dropped and lying on the floor
  const swordFall = { p: null };
  const qTmp = new THREE.Quaternion();
  // chips of bone flying off while he cracks
  const chipList = []; { const r = rnd(321); for (const tt0 of [0, 0.35, 0.8, 1.3, 1.9, 2.5]) for (let i = 0; i < 10; i++) chipList.push({ t0: BT.cracking + tt0 + r() * 0.1, o: v3((r() - 0.5) * 2, 1.5 + r() * 5, (r() - 0.5) * 1.5), v: v3((r() - 0.5) * 8, 3 + r() * 6, (r() - 0.5) * 8), life: 1.4, s: 0.08 + r() * 0.1, spin: v3(r() * 9, r() * 9, r() * 9) }); }
  const chipM = new THREE.InstancedMesh(new THREE.BoxGeometry(1, 1, 1), SB_MAT, chipList.length); chipM.frustumCulled = false; chipM.userData.list = chipList; room.add(chipM);
  // crystal shards when it cracks
  const shardList = []; { const r = rnd(444); for (let i = 0; i < 26; i++) shardList.push({ t0: BT.hit + r() * 0.05, v: v3((r() - 0.5) * 10, 2 + r() * 7, 2 + r() * 8), life: 2.0, s: 0.08 + r() * 0.12, spin: v3(r() * 12, r() * 12, r() * 12) }); }
  const shardM = new THREE.InstancedMesh(new THREE.OctahedronGeometry(1, 0), new THREE.MeshStandardMaterial({ color: '#9dffc0', emissive: '#30ff70', emissiveIntensity: 2.5 }), shardList.length); shardM.frustumCulled = false; shardM.userData.list = shardList; room.add(shardM);
  const crown = saltbone.crown;

  // ---------------- extra props ----------------
  const _makeProp = makeProp;
  makeProp = kind => { if (kind === 'axe') { const g = axe.clone(); return g; } if (kind === 'spyglass') { const g = spyglass.clone(); g.rotation.x = 0; return g; } return _makeProp(kind); };

  // spears thrown by the guards
  const spearObjs = STORY.SPEARS.map(() => { const s = makeSpear(); island.add(s); s.visible = false; return s; });
  // rowboats
  const boats = W.boats.map(([x, z, ry]) => { const g = new THREE.Group(); g.position.set(x, 0, z); g.rotation.y = ry; island.add(g);
    const h = mesh(HULL_G, MAT.hullWood, g, 0, 0.6, 0); h.scale.set(0.16, 0.22, 0.13);
    for (const s of [-1, 1]) for (const zz of [-2.5, 0, 2.5]) { const o = mesh(new THREE.CylinderGeometry(0.06, 0.06, 5, 6), MAT.lightWood, g, s * 2.2, 1.5, zz); o.rotation.set(0.3, 0, s * 1.1); }
    for (const zz of [-3, 0, 3]) box(g, 3.2, 0.15, 0.6, MAT.lightWood, 0, 1.1, zz);
    return g; });
  const stuckSpear = makeSpear(); island.add(stuckSpear); stuckSpear.visible = false;

  const C1 = new THREE.Color(), C2 = new THREE.Color(), C3 = new THREE.Color();
  const SKY = {
    storm: { top: '#121a22', mid: '#2e3a44', low: '#4a5860', cloud: '#38444c', sun: '#c8d2dc', cover: 0.72, fog: '#5a6870', deep: '#06202c', shallow: '#1e4250', hemi: 1.0, sunI: 1.5, exp: 1.05, ground: '#3a4650' },
    fog: { top: '#1e2628', mid: '#34403e', low: '#44504c', cloud: '#2e3836', sun: '#c8d4c8', cover: 0.85, fog: '#4a5654', deep: '#081e22', shallow: '#1c3a38', hemi: 1.0, sunI: 0.9, exp: 1.05, ground: '#2a4a3a' },
    island: { top: '#080e12', mid: '#18222a', low: '#2a3640', cloud: '#1a2228', sun: '#c0d0d8', cover: 0.8, fog: '#26323a', deep: '#03101a', shallow: '#0e2a34', hemi: 0.9, sunI: 1.4, exp: 1.15, ground: '#2a3430' },
    night: { top: '#000208', mid: '#020818', low: '#071629', cloud: '#0a1422', sun: '#b8ccff', cover: 0.3, fog: '#040c18', deep: '#010a0e', shallow: '#06202c', hemi: 0.6, sunI: 1.2, exp: 1.3, ground: '#0b3a24' },
  };
  const SKYKEYS = [[0, 'storm'], [BT.fog - 0.8, 'storm'], [BT.fog + 0.8, 'fog'], [BT.rise - 0.6, 'fog'], [BT.rise + 2.5, 'island'], [BT.night - 0.4, 'island'], [BT.night + 0.2, 'night']];
  const SUNDIR = { storm: v3(-0.45, 0.42, 0.78), fog: v3(-0.3, 0.5, 0.8), island: v3(0.3, 0.45, -0.85), night: v3(0.35, 0.5, -0.8) };
  const skyAt = t => { let i = 0; while (i < SKYKEYS.length - 1 && SKYKEYS[i + 1][0] <= t) i++; const a = SKYKEYS[i], b = SKYKEYS[Math.min(i + 1, SKYKEYS.length - 1)];
    const k = b[0] > a[0] ? ease.io(clamp01((t - a[0]) / (b[0] - a[0]))) : 0; return [SKY[a[1]], SKY[b[1]], k, a[1], b[1]]; };
  const lightning = t => { let f = 0; for (const l of W.lightning) { const d = t - l; if (d > 0 && d < 0.5) f = Math.max(f, (d < 0.08 ? 1 : d < 0.16 ? 0.3 : d < 0.24 ? 0.8 : 0) * (1 - d * 1.5)); } return f; };

  // ship pose from the story's path
  const shipM4 = new THREE.Matrix4(), _q = new THREE.Quaternion(), _e = new THREE.Euler();
  function shipMatrixAt(t, out = shipM4) { const p = STORY.shipPose(t); _q.setFromEuler(_e.set(0, p.yaw, p.roll, 'YXZ')); return out.compose(v3(p.x, 0, p.z), _q, v3(1, 1, 1)); }
  function ghostPose(gi, t) { const gd = W.ghosts[gi]; const dt = Math.max(0, t - BT.fog); const yaw = gd.yaw;
    return { x: gd.pos[0] + Math.sin(yaw) * gd.v * dt, z: gd.pos[1] + Math.cos(yaw) * gd.v * dt, yaw }; }
  const gM = new THREE.Matrix4();
  function ghostMatrix(gi, t) { const p = ghostPose(gi, t); return gM.compose(v3(p.x, 0, p.z), _q.setFromEuler(_e.set(0, p.yaw, 0)), v3(1, 1, 1)); }
  const dummy = new THREE.Object3D();

  function renderAt(t, { captions = true } = {}) {
    const shot = shotAt(t);
    const lt = t - shot.from;
    const set = shot.set || 'ship';
    stage = set === 'island' ? island : ship;
    const inside = !!shot.inside;
    const [A, B2, kS, nA, nB] = skyAt(t);
    const nightK = nB === 'night' ? kS : nA === 'night' ? 1 : 0;

    // ---- the Driftwood: path, bobbing, tilting in the whirlpool ----
    const sp = STORY.shipPose(t);
    const bob = Math.sin(t * 0.8) * 0.25 - 0.1;
    ship.position.set(sp.x, bob + (sp.dy || 0), sp.z);
    ship.rotation.set(Math.sin(t * 0.55) * 0.008 + (sp.pitch || 0), sp.yaw, Math.sin(t * 0.7 + 1) * 0.012 + sp.roll, 'YXZ');
    ship.visible = !(inside && !shot.showShip) && t < BT.night;
    ship.updateMatrixWorld(true);
    seaU.shipM.value.copy(ship.matrixWorld).invert();
    seaU.time.value = t; seaU.calm.value = 0; seaU.wake.value = Math.min(1, Math.abs(sp.v || 0) / 6);
    seaU.swell.value = set === 'island' || t > BT.rise ? 0.7 : 1.15;

    // ---- the whirlpool ----
    const wk = ease.io(ramp(t, BT.whirl - 3, BT.whirl - 0.5)) * (1 - ramp(t, BT.shoot + 2.5, BT.shoot + 5));
    whirlU.amt.value = wk; whirlU.time.value = t; whirl.visible = wk > 0.005; gtao.enabled = !whirl.visible;   // GTAO's depth/normal pass ignores the funnel's shader displacement -> streaks and black wedges seaU.whirl.value = wk > 0.005 ? 1 : 0; seaU.whirlC.value.set(...W.whirl.c); seaU.whirlR.value = WOUT;
    for (const m of whirlMist) { const u = (t * 0.12 + m.userData.ph) % 1, a = m.userData.a - t * 0.35; m.visible = wk > 0.01;
      m.position.set(W.whirl.c[0] + Math.cos(a) * m.userData.r * (1 - u * 0.3), -20 + u * 40, W.whirl.c[1] + Math.sin(a) * m.userData.r * (1 - u * 0.3)); m.scale.setScalar(40 + u * 50); m.material.opacity = 0.35 * Math.sin(Math.PI * u) * wk; }

    // ---- actors (stage = ship or island) ----
    for (const [key, a] of Object.entries(actors)) {
      const def = shot.actors[key];
      a.root.visible = !!def;
      if (!def) continue;
      if (a.root.parent !== stage) stage.add(a.root);
      let p = [def.pos[0], actorY(def), def.pos[2]];
      if (def.path) { const k = ease[def.path.e || 'io'](ramp(lt, def.path.from, def.path.to)); p = p.map((x, i) => lerp(x, def.path.p[i], k)); if (def.path.arc) p[1] += Math.sin(Math.PI * k) * def.path.arc; }
      a.root.position.set(...p); a.root.scale.setScalar(def.scale || 1);
      poseActor(a, def, lt);
      if (def.shudder) { a.root.position.x += Math.sin(t * 47) * def.shudder; a.root.rotation.z = Math.sin(t * 31) * def.shudder * 0.3; } else a.root.rotation.z = 0;
    }
    stage.updateMatrixWorld(true);
    showProps(shot, t);

    // ---- Saltbone ----
    const sbDef = shot.actors.saltbone;
    if (t >= BT.apart) { if (!looseCache) buildLooseCache(); setLoose(true); } else setLoose(false);
    if (t >= BT.apart) { updateLoose(t); applySaltbone(t, shot); loose.visible = set === 'island'; }
    else if (sbDef) applySaltbone(t, shot);
    // the sword: in hand until it drops
    if (t < BT.drop + 0.35) { if (sbSword.parent !== saltbone.hands.RightArm) { saltbone.hands.RightArm.add(sbSword); sbSword.position.set(0, 0.1, 0.05); sbSword.rotation.set(0, 0, 0); } sbSword.visible = !!sbDef; }
    else { if (sbSword.parent !== room) room.add(sbSword); const k = ramp(t, BT.drop + 0.35, BT.drop + 0.85), F = W.swordRest;
      sbSword.position.set(lerp(F[0] - 0.6, F[0], k), lerp(FY + 5.5, FY + 0.25, ease.in(k)) + (k >= 1 ? Math.abs(Math.sin((t - BT.drop - 0.85) * 12)) * Math.exp(-(t - BT.drop - 0.85) * 7) * 0.4 : 0), lerp(F[2] - 0.3, F[2], k));
      sbSword.rotation.set(lerp(0.3, Math.PI / 2, ease.in(k)), F[3], lerp(0.2, 0, k)); sbSword.visible = set === 'island'; }
    // bone chips and crystal shards
    updatePool(chipM, t, (p, dt) => { const o = sbDef ? actors.saltbone.root.position : v3(0, 0, 0); tv.copy(o).add(p.o).addScaledVector(p.v, dt); tv.y -= 15 * dt * dt; if (tv.y < FY + 0.05) tv.y = FY + 0.05;
      ee.set(p.spin.x * dt, p.spin.y * dt, p.spin.z * dt); qq.setFromEuler(ee); m4.compose(tv, qq, sv.set(p.s, p.s * 0.6, p.s)); });
    chipM.visible = set === 'island';
    const cryW = v3(); saltbone.crystal.getWorldPosition(cryW); room.worldToLocal(cryW);
    updatePool(shardM, t, (p, dt) => { tv.copy(W.cryHit).addScaledVector(p.v, dt); tv.y -= 15 * dt * dt; if (tv.y < FY + 0.05) tv.y = FY + 0.05; ee.set(p.spin.x * dt, p.spin.y * dt, p.spin.z * dt); qq.setFromEuler(ee); m4.compose(tv, qq, sv.set(p.s, p.s * 1.6, p.s)); });
    shardM.visible = set === 'island';
    // the crown: on his skull, rolling to the floor, in the hero's hand, then on the hero's head
    if (t < BT.apart) { if (crown.parent !== saltbone.bones.Head) { saltbone.bones.Head.add(crown); crown.position.set(0, 1.62, -0.05); crown.rotation.set(0, 0, 0); crown.scale.setScalar(1); } }
    else if (t < BT.pick) { if (crown.parent !== room) room.add(crown); const c = looseCache.find(x => x.kind === 'skull'), F = W.crownRest, k = ease.in(ramp(t, BT.apart, BT.apart + 0.7));
      crown.position.set(lerp(c.P.x, F[0], k), lerp(c.P.y + 1.5, FY + 0.45, k) + (k >= 1 ? Math.abs(Math.sin((t - BT.apart - 0.7) * 9)) * Math.exp(-(t - BT.apart - 0.7) * 5) * 0.5 : 0), lerp(c.P.z, F[2], k));
      crown.rotation.set(lerp(0, 1.25, k), 0.4, 0); crown.scale.setScalar(1.35); }
    else if (shot.crown === 'head') { const h = actors.hero.bones.Head; if (crown.parent !== h) h.add(crown); crown.position.set(0, 2.35, 0); crown.rotation.set(0, 0, 0); crown.scale.setScalar(1.1); }
    else { const h = actors.hero.bones.LeftArm; if (crown.parent !== h) h.add(crown); crown.position.set(0, -2.15, 0.2); crown.rotation.set(Math.PI / 2 - 0.3, 0, 0); crown.scale.setScalar(1.1); }
    crown.visible = set === 'island' && (t < BT.apart ? !!sbDef : t < BT.pick || !!shot.actors.hero);

    // ---- the harpoon: in the hero's hand, flying, stuck in the crystal ----
    const hs = shot.harpoon;
    harpoon.visible = set === 'island' && (!!hs || t > BT.hit);
    if (t > BT.hit) { if (harpoon.parent !== saltbone.crystal) saltbone.crystal.add(harpoon); harpoon.position.set(0, 0.05, 2.85); harpoon.rotation.set(-Math.PI / 2 + 0.12, 0, 0.05); harpoon.scale.setScalar(1 / 1.35); }
    else if (hs === 'fly') { if (harpoon.parent !== room) room.add(harpoon); const A0 = v3(...W.throwFrom), B0 = v3(...W.cryHit), k = ramp(t, BT.throw + 0.25, BT.hit);
      const P = A0.clone().lerp(B0, k); P.y += Math.sin(Math.PI * k) * 0.8; harpoon.position.copy(P); harpoon.scale.setScalar(1);
      harpoon.quaternion.setFromUnitVectors(up, B0.clone().sub(A0).normalize()); harpoon.rotateY(t * 2); }
    else if (hs) { const ar = actors.hero.bones.RightArm; if (harpoon.parent !== ar) ar.add(harpoon); harpoon.scale.setScalar(1); harpoon.position.set(0, -1.9, 0.1);
      const fy = shot.actors.hero.rotY, dir = hs === 'aim' ? v3(Math.sin(fy) * 0.97, 0.18, Math.cos(fy) * 0.97) : v3(Math.sin(fy) * 0.3, 0.95, Math.cos(fy) * 0.3);
      ar.updateWorldMatrix(true, false); ar.getWorldQuaternion(qPar); qLevel.setFromUnitVectors(up, dir.normalize()); harpoon.quaternion.copy(qPar.invert().multiply(qLevel));
      harpoon.position.set(0, -1.9, 0.1); if (hs === 'aim') { harpoon.updateMatrix(); harpoon.position.add(v3(0, -1.2, 0).applyQuaternion(harpoon.quaternion)); } }

    // ---- the grabbing hand, the hero's hand turning to bone, green fire on his arm ----
    const hero = actors.hero, heroOn = !!shot.actors.hero;
    const gk = t < BT.grab ? -1 : ease.out(ramp(t, BT.grab, BT.grabbed + 0.2));
    grabArm.visible = set === 'island' && gk >= 0 && t < BT.yell + 1.2;
    if (grabArm.visible && heroOn) { const w = handWorld('hero', 'RightArm'); const P0 = v3(...W.pileC); P0.y = FY - 0.5;
      grabArm.position.copy(P0.clone().lerp(w.clone().add(v3(0, 2.0, 0.0)), gk)); grabArm.lookAt(w.clone().add(v3(0, 2.0, 2))); grabArm.rotateX(-Math.PI / 2 * gk);
      const close = ramp(t, BT.grabbed - 0.1, BT.grabbed + 0.15); for (const [k, f] of grabArm.userData.fingers.entries()) f.rotation.x = 1.4 * close + k * 0.05;
      if (t > BT.grabbed + 0.15) { const pull = Math.sin((t - BT.grabbed) * 6) * 0.04; grabArm.position.y += pull; } }
    const showHand = heroOn && set === 'island' && t > BT.grab;
    if (showHand && heroHand.parent !== hero.bones.RightArm) { hero.bones.RightArm.add(heroHand); heroHand.position.set(0, -2.0, 0); heroHand.scale.setScalar(1.45); }   // palm as wide as the blocky arm, fingers below its end
    heroHand.visible = showHand;
    fingers.forEach((f, k) => { const tk = BT.fingers + 0.3 + k * (BT.lastFinger - BT.fingers - 0.3) / 5; const b = t > tk; f.skin.visible = !b; f.bone.visible = b;
      f.g.rotation.x = (shot.fist ? 1.2 : 0.15) + (t > tk - 0.15 && t < tk + 0.15 ? Math.sin((t - tk) * 60) * 0.25 : 0); });
    const fireK = t < BT.armFire ? 0 : ramp(t, BT.armFire, BT.armFire + 2.4) * (1 - 0.7 * ramp(t, BT.shake, BT.sail)) + (nightK > 0.5 ? 0.25 : 0);
    armLight.intensity = 0;
    for (const f of armFlames) { const show = showHand && f.userData.u < fireK * 1.05;
      if (show) { if (f.parent !== hero.bones.RightArm) hero.bones.RightArm.add(f); const u = f.userData.u, ph = (t * 2 + f.userData.ph) % 1;
        f.position.set(Math.sin(u * 40 + t * 3) * 0.6, -2.0 + u * 2.1 + ph * 0.6, Math.cos(u * 33 + t * 2) * 0.6); f.scale.setScalar((1.4 - ph * 0.7) * (nightK > 0.5 ? 0.5 : 1)); f.material.opacity = (1 - ph) * 0.95; }
      f.visible = show; }
    if (showHand && fireK > 0) { hero.bones.RightArm.localToWorld(armLight.position.set(0, -1.3, 0.5)); armLight.intensity = 5 * fireK; }
    // stone over the hero's feet
    stoneFeet.visible = heroOn && set === 'island' && t > BT.feet - 0.7;
    if (stoneFeet.visible) { const hd = shot.actors.hero; stoneFeet.position.set(hd.pos[0], FY, hd.pos[2]); stoneFeet.rotation.y = hd.rotY;
      for (const b of stoneFeet.children) { const k = ease.out(ramp(t, BT.feet - 0.6 + b.userData.k * 0.9, BT.feet + 0.1 + b.userData.k * 0.9)); b.scale.setScalar(0.01 + k); } }

    // ---- the floor cracks open, the island shakes ----
    const gap = ease.out(ramp(t, BT.split, BT.split + 1.0)) * 4.5 * (t < BT.night ? 1 : 0);
    floorFront.position.set(0, FY, -gap);
    abyssLight.intensity = gap > 0.05 ? 50 * (0.8 + 0.2 * Math.sin(t * 9)) : 0;
    for (const s of abyssGlow) s.material.opacity = gap > 0.05 ? 0.9 * Math.min(1, gap) : 0;
    const shakeK = t > BT.split - 0.1 && t < BT.sail + 0.6 ? (t < BT.split + 0.8 ? 1.0 : 0.55) * (1 - ramp(t, BT.sail - 1.5, BT.sail + 0.6)) : 0;
    updatePool(rockFallM, t, (p, dt) => { tv.copy(p.p); tv.y -= 0.5 * 40 * dt * dt; if (tv.y < p.floor) tv.y = p.floor; ee.set(p.spin.x * dt, p.spin.y * dt, 0); qq.setFromEuler(ee); m4.compose(tv, qq, sv.set(p.s, p.s, p.s)); });

    // ---- throne room lights, braziers, green streams ----
    const roomK = set === 'island' ? 1 : 0;
    const bLit = t > BT.split + 0.3 && t < BT.night ? 0.6 + 0.4 * Math.sin(t * 17) : 1;
    for (const b of braziers) { b.L.intensity = roomK * (inside ? 32 : 0) * bLit * (shot.brazier ?? 1) * (0.9 + 0.1 * Math.sin(t * 11 + b.p.x));
      for (const f of b.fl) { const { ph, ox, oz } = f.userData; const u = (t * 1.4 + ph) % 1; f.position.set(ox * (1 - u * 0.6), 5.6 + u * 3.6, oz * (1 - u * 0.6)); f.scale.setScalar(2.6 - u * 1.8); f.material.opacity = (1 - u) * 0.95; } }
    roomFill.intensity = inside ? (shot.fill ?? 30) : 0;
    const strK = shot.streams ? ramp(t, BT.streams - 0.3, BT.streams + 0.8) : 0;
    for (const s of streams) { s.visible = strK > 0; if (!s.visible) continue; const { src, ph, w } = s.userData; const u = (t * 0.45 + ph) % 1;
      const from = src < braziers.length ? braziers[src].p.clone() : eyeCenter(src === braziers.length ? -1 : 1).add(v3(0, 0, 8));
      const P = from.lerp(cryW, ease.in(u)); P.x += Math.sin(u * 9 + w) * (1 - u) * 3; P.y += Math.sin(Math.PI * u) * 4; s.position.copy(P); s.material.opacity = strK * Math.sin(Math.PI * u) * 0.9; s.scale.setScalar(1.4 - u * 0.6); }
    // ---- eyes of the skull ----
    const eyeK = ramp(t, BT.eyes - 0.3, BT.eyes + 0.8) * (nightK > 0.5 ? 1 : 1);
    eyeFires.forEach((ef, i) => { const efOn = !shot.noEyeFire; ef.g.visible = efOn; ef.L.intensity = efOn ? eyeK * (inside ? 0 : 200) * (shot.eyeBoost ?? 1) : 0; ef.big.material.opacity = eyeK * 0.3 * (inside ? 0.15 : 1);
      for (const f of ef.fl) { const { ph, ox, oz } = f.userData; const u = (t * 0.8 + ph) % 1; f.position.set(ox * (1 - u * 0.5), -6 + u * 18, oz); f.scale.setScalar((14 - u * 9) * eyeK + 0.01); f.material.opacity = (1 - u) * eyeK * (inside ? 0.25 : 1); } });
    // whispering wisps around the new emperor
    const wK = t > BT.whisper - 0.5 && t < BT.spy ? ramp(t, BT.whisper - 0.5, BT.whisper + 0.8) : (t > BT.come ? 0.6 * ramp(t, BT.come, BT.come + 1) : 0);
    for (const s of wisps) { s.visible = wK > 0 && heroOn; if (!s.visible) continue; const { k, ph } = s.userData; const a = t * (0.9 + k * 0.25) + ph * 6.283, u = (t * 0.5 + ph) % 1;
      hero.bones.Head.getWorldPosition(tmp); room.worldToLocal(tmp); s.position.set(tmp.x + Math.cos(a) * (1.4 + k * 0.25), tmp.y + 0.8 + Math.sin(a * 1.7) * 0.8 + u * 0.4, tmp.z + Math.sin(a) * (1.4 + k * 0.25)); s.material.opacity = wK * Math.sin(Math.PI * u) * 0.9; }

    // ---- the island, mist, guards' spears, boats ----
    island.visible = t > BT.rise - 1.0 || set === 'island';
    for (const m of mists) { const d = m.userData, k = (t > BT.rise - 1 ? 1 - 0.55 * ease.io(ramp(t, BT.rise, BT.rise + 5)) : 1) * (t > BT.night ? 0.35 : 1);
      m.position.set(d.b.x + Math.sin(t * 0.07 + d.ph) * 12, d.b.y, d.b.z + Math.cos(t * 0.05 + d.ph) * 10); m.scale.setScalar(d.sz); m.material.opacity = 0.55 * k * (inside ? 0 : 1); m.material.color.set(nightK > 0.5 ? '#28324a' : '#b8c4c0'); }
    STORY.SPEARS.forEach((s, i) => { const o = spearObjs[i]; const k = (t - s.t0) / s.dur; o.visible = k > 0 && k < 1 + 3 && !inside;
      if (!o.visible) return; const A0 = v3(...s.from), B0 = v3(...s.to); const kk = Math.min(1, k); const P = A0.clone().lerp(B0, kk); P.y += Math.sin(Math.PI * kk) * s.arc;
      const P2 = A0.clone().lerp(B0, Math.min(1, kk + 0.02)); P2.y += Math.sin(Math.PI * Math.min(1, kk + 0.02)) * s.arc; o.position.copy(P);
      if (k < 1) o.quaternion.setFromUnitVectors(up, P2.sub(P).normalize()); else { o.position.y -= 1.5 + (k - 1) * 0.6; } });
    stuckSpear.visible = t > W.stuck.t && t < BT.sail && !inside; if (stuckSpear.visible) { stuckSpear.position.set(...W.stuck.p); stuckSpear.rotation.set(0.5, 0, 0.3); }
    boats.forEach(b => { b.visible = t > BT.rise && t < BT.sail - 0.5 && !inside; b.position.y = Math.sin(t * 1.1 + b.position.x) * 0.15; });
    for (const g of ghosts) g.g.visible = t > BT.fog - 0.5 && t < BT.rise + 1;

    // ---- the battle: ghost ships, green fireballs, the burning sail, Driftwood's broadside ----
    ghosts.forEach((G, gi) => { if (!G.g.visible) return; const p = ghostPose(gi, t), br = BT[G.gd.brk];
      G.g.position.set(p.x, Math.sin(t * 0.6 + gi) * 0.3, p.z); G.g.rotation.set(Math.sin(t * 0.5 + gi) * 0.01, p.yaw, Math.sin(t * 0.7 + gi) * 0.02);
      const dt = t - br;
      G.list.forEach((it, i) => { if (dt < it.delay) { dummy.position.copy(it.p); dummy.rotation.set(0, it.ry, it.rz); dummy.scale.copy(it.sc); }
        else { const d = dt - it.delay; dummy.position.copy(it.p).addScaledVector(it.v, Math.min(d, 1.2) * 0.9); let y = it.p.y + it.v.y * d - 15 * d * d; const wy = -0.2 + Math.sin(t * 1.3 + i) * 0.15 - Math.max(0, d - 2) * it.sink * 0.4;
          if (y < wy) y = wy; dummy.position.y = y; const sd = Math.min(d, 1.6); dummy.rotation.set(it.spin.x * sd, it.spin.y * sd, it.spin.z * sd); dummy.scale.copy(it.sc); }
        dummy.updateMatrix(); G.im.setMatrixAt(i, dummy.matrix); });
      G.im.instanceMatrix.needsUpdate = true;
      G.sails.forEach((s, k) => { if (dt < 0) { s.position.y = [17, 24, 17, 24][k]; s.rotation.set(0, 0, Math.sin(t * 1.3 + k) * 0.04); } else { const d = Math.min(dt, 1.5); s.position.y = Math.max(0.3, [17, 24, 17, 24][k] - 12 * d * d); s.rotation.set(-Math.PI / 2 * ease.in(clamp01(d / 1.5)), 0, 0.3 * d); } });
      G.crew.forEach((c, k) => { if (dt < 0) { c.root.position.y = 4.3; c.root.rotation.x = 0; c.bones.RightArm.rotation.x = -2.6 + Math.sin(t * 4 + k) * 0.25; } else { const d = Math.min(dt, 1.2); c.root.position.y = 4.3 + 8 * d - 16 * d * d; c.root.position.x = (k - 1) * 2.6 + (k - 1) * 6 * d; c.root.rotation.x = d * 4; } c.root.visible = dt < 1.3; });
      const gf = ramp(t, BT.gfire - 0.2, BT.gfire + 0.6) * (dt < 0 ? 1 : 0);
      G.ports.forEach((pt, k) => { pt.fl.material.opacity = gf * (0.75 + 0.25 * Math.sin(t * 13 + k)); pt.fl.scale.setScalar(2.6 + (STORY.FIREBALLS.some(f => f.g === gi && f.port === k && t > f.t0 && t < f.t0 + 0.3) ? 4 : 0)); });
      G.glow.intensity = gf * 40; });
    // fireballs
    let fi = 0;
    for (const f of STORY.FIREBALLS) { const k = (t - f.t0) / f.dur; if (k < 0 || k > 1) continue;
      const G = ghosts[f.g]; ghostMatrix(f.g, f.t0); const A0 = G.ports[f.port].p.clone().applyMatrix4(gM); shipMatrixAt(f.t0 + f.dur); const B0 = v3(...f.to).applyMatrix4(shipM4);
      for (let j = 0; j < 4 && fi < fbSprites.length; j++, fi++) { const kk = Math.max(0, k - j * 0.035); const P = A0.clone().lerp(B0, kk); P.y += Math.sin(Math.PI * kk) * f.arc;
        const s = fbSprites[fi]; s.visible = true; s.position.copy(P); s.scale.setScalar((j ? 3.2 - j * 0.6 : 4.2) * (f.big ? 1.6 : 1)); s.material.opacity = 1 - j * 0.22; s.material.color.set(j ? '#30ff70' : '#c0ffc8'); } }
    for (; fi < fbSprites.length; fi++) fbSprites[fi].visible = false;
    for (const f of STORY.FIREBALLS) if (f.splash && !f.done) { f.done = true; shipMatrixAt(f.t0 + f.dur); const B0 = v3(...f.to).applyMatrix4(shipM4); wsplash(f.t0 + f.dur, B0.x, B0.z, 40, 1.2); }
    // the burning sail
    const burn = ramp(t, BT.sailHit, BT.sailHit + 1.6);
    lowSail.visible = t < BT.sailHit; fallSail.visible = t >= BT.sailHit && t < BT.rise;
    if (fallSail.visible) { const fk = ramp(t, BT.sailFall, BT.sailFall + 1.3);
      fallSail.position.set(lerp(0, 17, ease.in(fk)), lerp(DECK + lowSail.position.y, -1.5, ease.in(fk)) - Math.max(0, t - BT.sailFall - 1.3) * 0.5, MASTS.main.z + 1.2 + fk * 3);
      fallSail.rotation.set(-ease.in(fk) * 1.2, 0, -ease.in(fk) * 1.0); bendSail(fallSail, Math.sin(t * 9) * 0.5 * (fk > 0 && fk < 1 ? 1 : 0.2), 0, 0);
      sailBurnM.color.set('#f2e8d4').lerp(C1.set('#2a2420'), burn * 0.85); sailBurnM.emissive = sailBurnM.emissive || new THREE.Color(); sailBurnM.emissive.set('#000000'); }
    for (const s of sailRopes) s.visible = t < BT.cut + 0.2;
    const fireOn = fallSail.visible ? (1 - ramp(t, BT.sailFall + 1.3, BT.sailFall + 3.5)) : 0;
    sailFireLight.intensity = fireOn * burn * (80 + 20 * Math.sin(t * 23));
    if (fallSail.visible) { fallSail.updateMatrix(); fallSail.getWorldPosition(sailFireLight.position); ship.worldToLocal(sailFireLight.position); sailFireLight.position.y += 2; }
    for (const f of sailFlames) { const { u, v, ph, d } = f.userData; const show = fallSail.visible && d < burn && fireOn > 0.02; f.visible = show; if (!show) continue;
      const w = fallSail.userData.w, h = fallSail.userData.h, uu = (t * 1.6 + ph) % 1; tmp.set(u * w, v * h + uu * 2.5, 1.5); fallSail.localToWorld(tmp); ship.worldToLocal(tmp); f.position.copy(tmp);
      f.scale.setScalar((3.6 - uu * 2.4) * fireOn); f.material.opacity = (1 - uu) * fireOn; f.material.color.set(d < 0.5 ? '#9dff70' : '#ffb050'); }
    // Driftwood's cannonballs + smoke and flashes (world)
    let bi = 0, pi2 = 0, fl2 = 0;
    for (const b of STORY.BALLS) { const k = (t - b.t0) / b.dur; const c = cannons[b.c]; shipMatrixAt(b.t0); const A0 = c.muzzle.clone().applyMatrix4(shipM4);
      if (k > -0.01 && k < 1) { ghostMatrix(b.g, b.t0 + b.dur); const B0 = v3(...b.hit).applyMatrix4(gM); const P = A0.clone().lerp(B0, k); P.y += Math.sin(Math.PI * k) * 6; m4.makeScale(1, 1, 1).setPosition(P); ballM.setMatrixAt(bi++, m4); }
      const d = t - b.t0; if (d > 0 && d < 3 && pi2 < puffS.length) { for (let j = 0; j < 2; j++) { const s = puffS[pi2++]; const u = d / 3; s.position.copy(A0).add(v3(c.side * (2 + u * 8 + j * 2), 1 + u * 4 + j, (j - 0.5) * 2)); s.scale.setScalar(4 + u * 14); s.material.opacity = 0.7 * (1 - u); s.material.color.set('#c8c4bc'); } }
      if (d > 0 && d < 0.15 && fl2 < flashS.length) { const s = flashS[fl2++]; s.visible = true; s.position.copy(A0).add(v3(c.side * 1.5, 0, 0)); s.scale.setScalar(9); s.material.color.set('#ffd080'); } }
    for (const f of STORY.FIREBALLS) { const d = t - f.t0; if (d > 0 && d < 2.5 && pi2 < puffS.length) { ghostMatrix(f.g, f.t0); const A0 = ghosts[f.g].ports[f.port].p.clone().applyMatrix4(gM); const s = puffS[pi2++]; const u = d / 2.5;
      s.position.copy(A0).add(v3(0, 1 + u * 4, 0)); s.scale.setScalar(3 + u * 10); s.material.opacity = 0.55 * (1 - u); s.material.color.set('#4a8a5a'); }
      if (d > 0 && d < 0.15 && fl2 < flashS.length) { ghostMatrix(f.g, f.t0); const s = flashS[fl2++]; s.visible = true; s.position.copy(ghosts[f.g].ports[f.port].p).applyMatrix4(gM); s.scale.setScalar(8); s.material.color.set('#80ff90'); } }
    for (; pi2 < puffS.length; pi2++) puffS[pi2].material.opacity = 0;
    for (; fl2 < flashS.length; fl2++) flashS[fl2].visible = false;
    ballM.count = bi; ballM.instanceMatrix.needsUpdate = true;
    // fog bank around the ghost ships
    const fogK = t > BT.fog - 1 && t < BT.rise + 2 ? ramp(t, BT.fog - 1, BT.fog + 1) * (1 - 0.6 * ramp(t, BT.ghosts, BT.fireBack)) * (1 - ramp(t, BT.rise - 0.5, BT.rise + 1.5)) : 0;
    shipMatrixAt(BT.fog);
    for (const s of fogBank) { const d = s.userData; s.visible = fogK > 0.01; if (!s.visible) continue; s.position.set(d.x + Math.sin(t * 0.1 + d.ph) * 10, d.y, d.z).applyMatrix4(shipM4); s.scale.setScalar(d.sz); s.material.opacity = 0.22 * fogK; }
    // world spray
    updatePool(wsprayM, t, (p, dt) => { ballistic(p, dt, 22); const s = p.s * (1 - dt / p.life * 0.6); m4.makeScale(s, s, s).setPosition(tv.x, tv.y, tv.z); if (tv.y < -1) m4.makeScale(0, 0, 0); });
    updatePool(sprayM, t, (p, dt) => { ballistic(p, dt, 22); const s = p.s * (1 - dt / p.life * 0.6); m4.makeScale(s, s, s).setPosition(tv.x, tv.y, tv.z); if (tv.y < -1) m4.makeScale(0, 0, 0); });

    // ---- the fleet at night ----
    const fleetOn = t > BT.night - 1;
    farLights.visible = fleetOn;
    for (const f of fleet) { f.g.visible = fleetOn; if (!fleetOn) continue; const dir = f.base.clone().setY(0).normalize().multiplyScalar(-1); const tr = Math.max(0, t - BT.spy) * 6;
      f.g.position.copy(f.base).addScaledVector(dir, tr); f.g.position.y = Math.sin(t * 0.7 + f.i) * 0.4 * f.sc;
      const fk = ease.out(ramp(t, BT.flags + f.i * 0.06, BT.flags + 0.9 + f.i * 0.06)); f.flag.position.set(0, lerp(14, 58, fk), 2.3); f.flag.visible = fk > 0.01;
      const p = f.flag.geometry.attributes.position, b = f.flag.userData.base; for (let i = 0; i < p.count; i++) { const x = b[i * 3]; p.setZ(i, Math.sin(x * 0.6 - t * 5 + f.i) * x * 0.08); } p.needsUpdate = true;
      const ck = ease.out(ramp(t, BT.cannons + f.i * 0.04, BT.cannons + 0.6 + f.i * 0.04)); for (const o of f.outs) o.c.position.x = o.s * (hullHalfWidth(o.cz) - 1.2 + ck * 2.6); }

    // ---- sky, light, fog ----
    const mixC = key => C1.set(A[key]).lerp(C2.set(B2[key]), kS);
    sunDir.copy(SUNDIR[nA]).lerp(SUNDIR[nB], kS).normalize();
    const lf = (set === 'island' || t > BT.rise - 0.5) && t < BT.night ? lightning(t) : 0;
    const su = sky.material.uniforms;
    su.top.value.copy(mixC('top')).lerp(C3.set('#8aa0c0'), lf * 0.4); su.mid.value.copy(mixC('mid')).lerp(C3.set('#a8b8d0'), lf * 0.5); su.low.value.copy(mixC('low')); su.cloud.value.copy(mixC('cloud')).lerp(C3.set('#c8d8f0'), lf * 0.6); su.sunCol.value.copy(mixC('sun'));
    su.cover.value = lerp(A.cover, B2.cover, kS); su.time.value = t * (t < BT.night ? 3 : 1);
    starMat.opacity = nightK;
    scene.fog.color.copy(mixC('fog'));
    seaU.fogCol.value.copy(scene.fog.color); seaU.sunCol.value.copy(mixC('sun')).multiplyScalar(0.2 + 0.5 * (1 - nightK)); seaU.skyTop.value.copy(mixC('mid')); seaU.skyLow.value.copy(mixC('low'));
    seaU.deep.value.copy(mixC('deep')); seaU.shallow.value.copy(mixC('shallow'));
    sun.color.copy(mixC('sun')); sun.intensity = (lerp(A.sunI, B2.sunI, kS) + lf * 3) * (shot.dimSun ?? 1) * (inside ? 0.25 : 1);
    hemi.intensity = (lerp(A.hemi, B2.hemi, kS) + lf * 1.2) * (inside ? (shot.hemi ?? 0.35) : 1); hemi.color.copy(mixC('mid')).lerp(C2.set('#8aa0b0'), 0.5).lerp(C2.set('#ffffff'), 0.3 * (1 - nightK));
    hemi.groundColor.copy(mixC('ground'));
    renderer.toneMappingExposure = lerp(A.exp, B2.exp, kS) * (shot.exposure ?? 1);
    scene.environmentIntensity = 0.3 * hemi.intensity;
    scene.fog.near = shot.fogNear ?? (inside ? 80 : lerp(120, 60, fogK)); scene.fog.far = shot.fogFar ?? (inside ? 600 : t > BT.rise ? 1500 : lerp(1600, 520, fogK));
    if (shot.fogTo && lt > shot.fogTo.from) { const k = ramp(lt, shot.fogTo.from, shot.fogTo.to); scene.fog.near = lerp(scene.fog.near, shot.fogTo.near, k); scene.fog.far = lerp(scene.fog.far, shot.fogTo.far, k); }
    seaU.fogNear.value = scene.fog.near; seaU.fogFar.value = scene.fog.far;

    // flags on the Driftwood
    for (const m of [mainMast, ...ship.children.filter(o => o.userData.flag)]) { const fl = m.userData.flag; if (!fl) continue; const p = fl.geometry.attributes.position, b = fl.userData.base;
      for (let i = 0; i < p.count; i++) { const x = b[i * 3]; p.setZ(i, Math.sin(x * 1.6 - t * 7) * x * 0.12); } p.needsUpdate = true; }
    newWheel.rotation.z = shot.wheelSpin ? -lt * shot.wheelSpin + Math.sin(t * 20) * 0.03 : Math.sin(t * 0.5) * 0.3;

    // ---- the hat and the compass ----
    let hsh = shot.hat; hat.visible = !!hsh; dripM.visible = false; hatLight.intensity = 0;
    if (hsh) { if (hsh === 'peg') attachTo(hat, room, hatPeg, true, 0.3);
      else if (hsh.at === 'head') attachTo(hat, actors[hsh.key].bones.Head, v3(0, hsh.lift ?? 0.14, 0), false); }
    const cs = shot.compass; compass.visible = !!cs;
    if (cs) { const h = handWorld(cs.key, cs.arm || 'RightArm'); const yaw = shot.actors[cs.key].rotY + (cs.yaw || 0);
      attachTo(compass, stage, h.add(v3(...(cs.off || [0, 0.05, 0]))), true, yaw); compassBody.rotation.x = cs.tilt || 0; compass.scale.setScalar(cs.scale || 1);
      compass.getWorldPosition(tmp); const target = Math.atan2(-tmp.x, -tmp.z); needle.rotation.y = target - (sp.yaw + yaw) + needleWob(t) + (t < BT.compass ? Math.sin(t * 1.7) * 0.6 : 0); }

    // ---- camera ----
    const cam = camAt(shot, lt);
    if (shot.camObj) { const o = shot.camObj === 'compass' ? compass : heroHand; o.getWorldPosition(tmp2); stage.worldToLocal(tmp2);
      cam.pos = cam.pos.map((x, i) => x + tmp2.getComponent(i)); cam.look = cam.look.map((x, i) => x + tmp2.getComponent(i)); }
    tmp.set(...cam.pos); look.set(...cam.look);
    if (!shot.worldCam) { stage.localToWorld(tmp); stage.localToWorld(look); }
    const shk = shakeK * (shot.shakeAmp ?? 0.35);
    if (shk > 0) { tmp.x += Math.sin(t * 61) * shk; tmp.y += Math.cos(t * 53) * shk * 0.7; look.x += Math.sin(t * 47) * shk * 0.6; }
    camera.position.copy(tmp); camera.up.set(0, 1, 0); camera.lookAt(look);
    sky.position.copy(camera.position); stars.position.copy(camera.position);
    sea.position.set(Math.round(camera.position.x / 15) * 15, 0, Math.round(camera.position.z / 15) * 15);
    if (shot.roll) camera.rotateZ(typeof shot.roll === 'number' ? shot.roll : lerp(shot.roll[0], shot.roll[1], ramp(lt, 0, shot.to - shot.from)));
    camera.fov = cam.fov; camera.updateProjectionMatrix();
    const hDef = shot.actors.hero;
    const focusKey = shot.focus === undefined ? (hDef ? 'hero' : Object.keys(shot.actors)[0]) : shot.focus;
    if (focusKey === 'compass') compass.getWorldPosition(tmp);
    else if (focusKey === 'crystal') saltbone.crystal.getWorldPosition(tmp);
    else if (focusKey === 'hand') heroHand.getWorldPosition(tmp);
    else if (focusKey && actors[focusKey] && shot.actors[focusKey]) actors[focusKey].bones.Head.getWorldPosition(tmp); else tmp.copy(look);
    bokeh.enabled = shot.aperture !== 0;
    bokeh.uniforms.focus.value = camera.position.distanceTo(tmp);
    bokeh.uniforms.aperture.value = shot.aperture ?? 0.0006;
    const span = shot.wide ? 80 : 32;
    const fc = shot.wide ? look.clone() : tmp.clone();
    sun.target.position.copy(fc); sun.position.copy(fc).addScaledVector(sunDir, 150);
    Object.assign(sun.shadow.camera, { left: -span, right: span, top: span, bottom: -span, near: 1, far: 320 });
    sun.shadow.camera.updateProjectionMatrix();

    // ---- grade ----
    const flashes = [[BT.sailHit, 0.25, '#b0ffb0'], [BT.hit, 0.45, '#c0ffd0'], [BT.crack, 0.25, '#ffffff'], [BT.apart + 0.1, 0.15, '#ffffff'], [BT.grabbed, 0.3, '#60ff90'],
      [BT.split, 0.3, '#60ff90'], [BT.eyesOn, 0.25, '#60ff90'], [BT.eyes, 0.2, '#60ff90']];
    const fl = flashes.find(([x]) => t > x && t < x + 0.3);
    grade.uniforms.flash.value = fl ? fl[1] * (1 - (t - fl[0]) / 0.3) : (lf && !inside ? lf * 0.25 : 0);
    if (fl) grade.uniforms.flashCol.value.set(fl[2]); else grade.uniforms.flashCol.value.set('#dfe8ff');
    grade.uniforms.fade.value = Math.max(ramp(t, BT.out, BT.out + 0.6) * 0.95, 1 - ramp(t, 0, 0.8), shot.dip ? bump(lt, 0, shot.dip) * 0.9 : 0);
    grade.uniforms.tint.value.setRGB(0.95, 1.0, 1.03).lerp(C2.setRGB(0.9, 1.04, 0.98), set === 'island' ? 1 : 0).lerp(C2.setRGB(0.9, 0.97, 1.1), nightK);
    grade.uniforms.sat.value = 1.05;
    grade.uniforms.amount.value = shot.spy ? 0.2 : 0.42;

    composer.render();
    out.drawImage(glCanvas, 0, 0, outCanvas.width, outCanvas.height);
    if (shot.spy) drawSpy(lt);
    if (captions) drawCaption(t);
    drawCard(t);
  }
  function drawSpy(lt) {     // looking through the spyglass: a round brass-ringed view, black around it
    const Wd = outCanvas.width, Hd = outCanvas.height, r = Wd * 0.47, cx = Wd / 2 + Math.sin(lt * 0.9) * Wd * 0.004, cy = Hd * 0.4;
    out.save(); out.beginPath(); out.rect(0, 0, Wd, Hd); out.arc(cx, cy, r, 0, Math.PI * 2, true); out.fillStyle = '#000'; out.fill('evenodd');
    const g = out.createRadialGradient(cx, cy, r * 0.75, cx, cy, r); g.addColorStop(0, 'rgba(0,0,0,0)'); g.addColorStop(1, 'rgba(0,0,0,0.85)'); out.fillStyle = g; out.beginPath(); out.arc(cx, cy, r, 0, Math.PI * 2); out.fill();
    out.lineWidth = Wd * 0.018; out.strokeStyle = '#8a6a2a'; out.beginPath(); out.arc(cx, cy, r + out.lineWidth / 2, 0, Math.PI * 2); out.stroke();
    out.strokeStyle = 'rgba(255,255,255,0.18)'; out.lineWidth = 2; out.beginPath(); out.moveTo(cx - r * 0.06, cy); out.lineTo(cx + r * 0.06, cy); out.moveTo(cx, cy - r * 0.06); out.lineTo(cx, cy + r * 0.06); out.stroke();
    out.restore();
  }
  const wsprayM = pool(new THREE.IcosahedronGeometry(1, 0), sprayMat, wsprayList); scene.add(wsprayM);
  const sprayM = pool(new THREE.IcosahedronGeometry(1, 0), sprayMat, sprayList); ship.add(sprayM);
  // falling rocks during the quake (room-local)
  { const r = rnd(999); for (let i = 0; i < 60; i++) rocksFall.push({ t0: BT.split + r() * (BT.sail - BT.split), p: v3((r() - 0.5) * 70, FY + 50 + r() * 15, (r() - 0.5) * 70), floor: FY + 0.5, life: 99, s: 0.6 + r() * 1.4, spin: v3(r() * 6, r() * 6, 0) }); }
  rockFallM.userData.list = rocksFall; rockFallM.count = rocksFall.length;
  // splashes for the whirlpool exit, the falling sail, the breaking ships and the spears
  { shipMatrixAt(BT.shoot); const P = v3(0, 0, 40).applyMatrix4(shipM4); wsplash(BT.shoot, P.x, P.z, 140, 2.2); }
  { shipMatrixAt(BT.sailFall + 1.3); const P = v3(17, 0, MASTS.main.z + 4).applyMatrix4(shipM4); wsplash(BT.sailFall + 1.3, P.x, P.z, 90, 1.8); }
  ghosts.forEach((G, gi) => { const br = BT[G.gd.brk]; for (let k = 0; k < 4; k++) { const p = ghostPose(gi, br + 0.8); wsplash(br + 0.7 + k * 0.25, p.x + (k - 1.5) * 8, p.z + (k % 2 ? 6 : -6), 40, 1.4); } });
  for (const s of STORY.SPEARS) wsplash(s.t0 + s.dur, s.to[0], s.to[2], 14, 0.6);
  for (const s of STORY.BALLS) { }

  return { renderAt, setSize, duration: STORY.DURATION, renderer, dbg: { scene, camera, island, ship, room } };
}
