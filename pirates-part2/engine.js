// Renderer for "Pirates, part 2: Night Creatures": the night sea, the ship-village Driftwood, glowing crabs and eels,
// the sea serpent, lanterns, fire, post, captions.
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
    glowAll: { value: 0 }, dots: { value: 0 }, dotK: { value: 0 }, dotSize: { value: 1 }, dotSwirl: { value: 0 }, dotC: { value: new THREE.Vector2(0, 0) },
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
    fragmentShader: `uniform float time, black, green, skullAmt, jaw, calm, wake, glowAll, dots, dotK, dotSize, dotSwirl; uniform vec2 dotC; uniform vec3 sunDir, sunCol, skyTop, skyLow, deep, shallow, fogCol, skullC; uniform vec2 blackC, greenC;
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
  addActor('captain', loaded.captain.scene, { stubble: true });
  const shirts = ['#e8e0cc', '#c0392b', '#2e86c1', '#f4d03f', '#229954', '#e84393', '#f2f2f2', '#8e44ad'];
  const vests = ['#7a3b2a', '#2a3a5a', '#4a5a2a', '#5a2a4a', '#3a2a1a', '#7a5a2a'];
  const pantsC = ['#4a5a7a', '#5a4a3a', '#2a2a30', '#7a6a50', '#3a4a3a'];
  const skins = ['#f0c8a0', '#c68e63', '#8d5a3b', '#f5d6b8', '#a86b45'];
  const hairs = ['#3a2316', '#1b1a20', '#a0522d', '#d8b060', '#6a6a6a'];
  const kidT = [['#ffd23f', '#2e86c1'], ['#e84393', '#229954'], ['#7fe9ff', '#c0392b']];
  for (let i = 0; i < 3; i++) addActor('kid' + i, loaded.sailor.scene, { lashes: i === 1 }, { cloth_shirt: kidT[i][0], cloth_vest: kidT[i][1], canvas_pants: pantsC[i], cloth_scarf: kidT[i][1], skin: skins[(i + 1) % 5], hair_dark: hairs[(i + 2) % 5] });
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

  // ======================= PART 2: NIGHT CREATURES =======================
  const QH = 11.5, QD = QH + 0.4;
  const railX = z => hullHalfWidth(z) * prof(7.6) * 0.97;
  const glowTex = (inner, outer) => { const c = document.createElement('canvas'); c.width = c.height = 128; const g = c.getContext('2d'); const gr = g.createRadialGradient(64, 64, 0, 64, 64, 64);
    gr.addColorStop(0, inner); gr.addColorStop(0.35, outer); gr.addColorStop(1, 'rgba(0,0,0,0)'); g.fillStyle = gr; g.fillRect(0, 0, 128, 128); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t; };
  const warmGlow = glowTex('rgba(255,230,160,1)', 'rgba(255,150,50,0.35)');
  const flameTex = glowTex('rgba(255,250,210,1)', 'rgba(255,140,30,0.6)');

  // stars (fade out at dawn)
  const starG = new THREE.BufferGeometry(); { const r = rnd(11), P = [];
    for (let i = 0; i < 1600; i++) { const a = r() * 6.283, y = 0.08 + r() * 0.92, rr = Math.sqrt(1 - y * y); P.push(Math.cos(a) * rr * 6000, y * 6000, Math.sin(a) * rr * 6000); }
    starG.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); }
  const starMat = new THREE.PointsMaterial({ color: '#dfe8ff', size: 2.2, sizeAttenuation: false, transparent: true, depthWrite: false, fog: false });
  const stars = new THREE.Points(starG, starMat); stars.frustumCulled = false; scene.add(stars);

  // ---- lanterns on the railing (each one goes dark on its own) ----
  const lanterns = [];
  const offAt = {}; for (const [k, tt] of STORY.LANTERN_OFF) offAt[k] = tt;
  W.lanternZ.forEach((z, k) => { for (const s of [1, -1]) {
    const idx = (s > 0 ? 0 : W.lanternZ.length) + k;
    const g = new THREE.Group(); g.position.set(s * (railX(z) - 0.05), 9.0, z); ship.add(g);
    box(g, 0.62, 0.08, 0.62, MAT.iron, 0, 0.04, 0);
    for (const a of [-1, 1]) for (const b of [-1, 1]) box(g, 0.07, 0.72, 0.07, MAT.iron, a * 0.27, 0.44, b * 0.27, false);
    const glassM = new THREE.MeshStandardMaterial({ color: '#ffe0a0', emissive: '#ffa040', emissiveIntensity: 3, roughness: 0.2 });
    mesh(new THREE.BoxGeometry(0.46, 0.6, 0.46), glassM, g, 0, 0.42, 0, false);
    mesh(new THREE.ConeGeometry(0.46, 0.3, 4), MAT.iron, g, 0, 0.95, 0).rotation.y = Math.PI / 4;
    mesh(new THREE.TorusGeometry(0.13, 0.03, 6, 12), MAT.iron, g, 0, 1.15, 0);
    const halo = new THREE.Sprite(new THREE.SpriteMaterial({ map: warmGlow, color: '#ffc070', blending: THREE.AdditiveBlending, depthWrite: false, transparent: true, opacity: 0.9 }));
    halo.position.set(0, 0.45, 0); halo.scale.setScalar(3.2); g.add(halo);
    const on = STORY.LINES[3].from + 0.4 + (k + (s > 0 ? 0 : 0.5)) * 0.32;
    lanterns.push({ g, glassM, halo, z, s, on, off: offAt[idx] ?? (z > -8 ? BT.dark + (k % 5) * 0.12 + (s > 0 ? 0 : 0.06) : 1e9), idx, pos: new THREE.Vector3(s * (railX(z) - 0.05), 9.45, z) });
  } });
  const lanternLit = (L, t) => t < L.on ? 0 : t < L.off ? Math.min(1, (t - L.on) * 6) * (0.92 + 0.08 * Math.sin(t * 13 + L.idx * 2.1)) : Math.max(0, 1 - (t - L.off) * 7) * (0.5 + 0.5 * Math.sin((t - L.off) * 60));
  const deckLights = [];
  for (const s of [1, -1]) for (const z of [-20, 0, 22]) { const l = new THREE.PointLight('#ffb060', 0, 26, 1.4); l.position.set(s * 8.6, 11, z); ship.add(l); deckLights.push(l); }

  // ---- the oil barrel by the cannons, and the fire ----
  const OIL = v3(...W.oil);
  const oilG = new THREE.Group(); oilG.position.copy(OIL); ship.add(oilG);
  mesh(new THREE.CylinderGeometry(0.95, 0.85, 2.0, 18), tm('wood', '#5a3a20'), oilG, 0, 1.0, 0);
  for (const yy of [0.3, 1.0, 1.7]) mesh(new THREE.TorusGeometry(0.95, 0.06, 6, 18), MAT.iron, oilG, 0, yy, 0).rotation.x = Math.PI / 2;
  mesh(new THREE.CircleGeometry(0.88, 18), std('#1a1208', { roughness: 0.2 }), oilG, 0, 2.01, 0).rotation.x = -Math.PI / 2;
  const fireLight = new THREE.PointLight('#ff8a30', 0, 60, 1.3); fireLight.position.set(OIL.x, OIL.y + 4, OIL.z); ship.add(fireLight);
  const FLN = 46, flames = [];
  for (let i = 0; i < FLN; i++) { const sp = new THREE.Sprite(new THREE.SpriteMaterial({ map: flameTex, color: '#ffb050', blending: THREE.AdditiveBlending, depthWrite: false, transparent: true }));
    sp.userData = { ph: i / FLN, ox: (R0() - 0.5) * 1.3, oz: (R0() - 0.5) * 1.3, sp: 0.9 + R0() * 0.6 }; ship.add(sp); flames.push(sp); }
  const smokes = [];
  for (let i = 0; i < 14; i++) { const sp = new THREE.Sprite(new THREE.SpriteMaterial({ map: smokeTex, color: '#2a2622', transparent: true, depthWrite: false, opacity: 0 })); sp.userData = { ph: i / 14, ox: (R0() - 0.5) }; ship.add(sp); smokes.push(sp); }
  const fireK = t => (t < BT.light ? 0 : Math.min(1, (t - BT.light) * 3)) * (1 - 0.6 * ramp(t, BT.still, BT.hat + 4)) * (1 - ramp(t, BT.dawn - 1, BT.dawn + 3));

  // ---- crates and barrels the children hide behind on the quarterdeck ----
  for (const [x, z, k] of [[-1.2, -41.2, 0], [1.6, -41.6, 1], [3.6, -41.0, 0], [-3.2, -41.4, 1]]) {
    if (k) { mesh(new THREE.CylinderGeometry(0.6, 0.6, 1.5, 14), tm('wood', '#8a5a36'), ship, x, QD + 0.75, z); }
    else box(ship, 1.5, 1.4, 1.2, tm('wood', '#b08050'), x, QD + 0.7, z);
  }
  // the broken wheel: a hub and two snapped spokes, left after the serpent smashes it
  const brokenWheel = new THREE.Group(); brokenWheel.position.set(0, QH + 3, -38); ship.add(brokenWheel);
  mesh(new THREE.CylinderGeometry(0.35, 0.35, 0.4, 12), MAT.midWood, brokenWheel).rotation.x = Math.PI / 2;
  for (const [a, l] of [[0.4, 1.9], [2.1, 1.2], [3.9, 1.6], [5.3, 1.0]]) { const sp = mesh(new THREE.CylinderGeometry(0.08, 0.08, l, 6), MAT.midWood, brokenWheel); sp.rotation.z = a; sp.position.set(-Math.sin(a) * l / 2, Math.cos(a) * l / 2, 0); }
  // wheel splinters
  const splList = [];
  for (let i = 0; i < 46; i++) { const a = R0() * 6.283, sp = 4 + R0() * 10; splList.push({ t0: BT.wheel + R0() * 0.06, p: v3((R0() - 0.5) * 3, QH + 3 + (R0() - 0.5) * 3, -38), v: v3(Math.cos(a) * sp, 6 + R0() * 10, Math.sin(a) * sp * 0.7), life: 99, s: 0.7 + R0() * 0.8, spin: v3(R0() * 12, R0() * 12, R0() * 12), floor: QD + 0.05 }); }
  const splM = pool(new THREE.BoxGeometry(0.18, 0.14, 1.1), MAT.midWood, splList, true); ship.add(splM);
  // spray (splashes) — serpent, eels, Rook going under, the bucket crab
  splashAt(BT.wrap + 0.4, 20, -24, 80, 1.6); splashAt(BT.wrap + 0.6, -20, -27, 80, 1.6); splashAt(BT.head, 0, -57, 90, 1.8);
  splashAt(BT.roll + 0.6, 18, -52, 90, 1.8); splashAt(BT.under, 17, -50, 120, 2.0); splashAt(BT.under + 0.4, -18, -26, 60, 1.4);
  const sprayM = pool(new THREE.IcosahedronGeometry(1, 0), new THREE.MeshStandardMaterial({ color: '#cfe8ff', emissive: '#103a2a', roughness: 0.2, transparent: true, opacity: 0.85 }), sprayList);
  ship.add(sprayM);

  // ---------------- tubes: eels and the serpent ----------------
  class Tube {
    constructor({ segs = 90, rad = 16, mat, radius, suck = [0, -1, 0], studs = null, uvRep = 8 }) {
      this.segs = segs; this.rad = rad; this.radius = radius; this.suck = v3(...suck).normalize(); this.studs = studs;
      const g = new THREE.BufferGeometry(), n = (segs + 1) * (rad + 1);
      g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(n * 3), 3));
      g.setAttribute('normal', new THREE.BufferAttribute(new Float32Array(n * 3), 3));
      const uv = []; for (let i = 0; i <= segs; i++) for (let j = 0; j <= rad; j++) uv.push(i / segs * uvRep, j / rad);
      g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
      const idx = []; for (let i = 0; i < segs; i++) for (let j = 0; j < rad; j++) { const a = i * (rad + 1) + j, b = a + rad + 1; idx.push(a, a + 1, b, b, a + 1, b + 1); }
      g.setIndex(idx); this.mesh = new THREE.Mesh(g, mat); this.mesh.castShadow = true; this.mesh.receiveShadow = true; this.mesh.frustumCulled = false;
      if (studs) { this.st = new THREE.InstancedMesh(studs.geo, studs.mat, studs.n * studs.rows.length); this.st.frustumCulled = false; this.st.castShadow = true; this.mesh.add(this.st); }
      this.curve = new THREE.CatmullRomCurve3([v3(0, 0, 0), v3(0, 1, 0)], false, 'centripetal');
      this.S = []; this.B = []; this.C = []; this.R = []; this.T = [];
      for (let i = 0; i <= segs; i++) { this.S.push(v3()); this.B.push(v3()); this.C.push(v3()); this.T.push(v3()); this.R.push(0); }
    }
    set(points) {
      this.curve.points = points; this.len = this.curve.getLength();
      const { segs, rad } = this, P = this.mesh.geometry.attributes.position, Nn = this.mesh.geometry.attributes.normal;
      const fr = this.curve.computeFrenetFrames(segs, false), nn = v3(), AC = 0.75 * Math.PI * 2;
      for (let i = 0; i <= segs; i++) {
        const u = i / segs, c = this.C[i]; this.curve.getPointAt(u, c);
        const T = fr.tangents[i], s = this.S[i], b = this.B[i]; this.T[i].copy(T);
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
      if (!this.studs) return;
      const m = new THREE.Matrix4(), q = new THREE.Quaternion(), d = v3(), pp = v3(), sc = v3(); let n = 0;
      const { n: N0, rows, u0, u1, size } = this.studs;
      for (let k = 0; k < N0; k++) for (const ang of rows) {
        const u = u0 + (k + 0.5) / N0 * (u1 - u0), i = Math.round(u * segs), r = this.R[i];
        d.copy(this.S[i]).multiplyScalar(Math.cos(ang)).addScaledVector(this.B[i], Math.sin(ang));
        pp.copy(this.C[i]).addScaledVector(d, r * 0.9);
        q.setFromUnitVectors(up, d); const z = r * size; sc.set(z, z * 1.6, z);
        m.compose(pp, q, sc); this.st.setMatrixAt(n++, m);
      }
      this.st.instanceMatrix.needsUpdate = true;
    }
    at(u, out) { const i = Math.round(clamp01(u) * this.segs); out.copy(this.C[i]); return this.R[i]; }
  }

  // eels: long, glowing, fast; each one hits a lantern (or just leaps past the hull)
  const eelTex = (() => { const c = document.createElement('canvas'); c.width = 256; c.height = 64; const g = c.getContext('2d');
    g.fillStyle = '#000'; g.fillRect(0, 0, 256, 64);
    for (const y of [16, 48]) { g.fillStyle = '#9fffd0'; g.fillRect(0, y - 3, 256, 6); }
    for (let x = 8; x < 256; x += 22) for (const y of [16, 48]) { g.beginPath(); g.arc(x, y, 6, 0, 7); g.fillStyle = '#e8fff4'; g.fill(); }
    g.fillStyle = 'rgba(120,255,190,0.25)'; g.fillRect(0, 26, 256, 12);
    const t = new THREE.CanvasTexture(c); t.wrapS = THREE.RepeatWrapping; return t; })();
  const eelMat = new THREE.MeshPhysicalMaterial({ color: '#0e2c2a', roughness: 0.3, clearcoat: 1, emissive: '#40ffb0', emissiveMap: eelTex, emissiveIntensity: 2.6 });
  const eelHeadM = new THREE.InstancedMesh(new THREE.SphereGeometry(1, 12, 8), std('#ffffff', { emissive: '#80ffcc', emissiveIntensity: 4 }), 64); eelHeadM.frustumCulled = false; ship.add(eelHeadM);
  const EEL_LEN = 9.5, EEL_NB = 12;
  const eels = STORY.EELS.map(d => {
    const curve = new THREE.CatmullRomCurve3(d.pts.map(p => v3(...p)), false, 'centripetal');
    const len = curve.getLength(), tb = curve.getSpacedPoints(400);
    let sHit = 0; if (d.hit !== undefined) { const hp = v3(...d.pts[d.hit]); let best = 1e9; tb.forEach((p, i) => { const dd = p.distanceTo(hp); if (dd < best) { best = dd; sHit = i / 400 * len; } }); }
    const tube = new Tube({ segs: 48, rad: 10, mat: eelMat, radius: u => 0.42 * (0.25 + 0.75 * Math.sin(Math.PI * Math.min(1, 0.15 + u * 0.95)) ** 0.5), uvRep: 3 });
    ship.add(tube.mesh);
    return { d, curve, len, sHit, tube };
  });
  function updateEels(t) {
    let hi = 0;
    for (const e of eels) {
      const sh = e.sHit + (t - e.d.t) * e.d.speed;
      const vis = sh > 0 && sh - EEL_LEN < e.len && Math.abs(t - e.d.t) < 6;
      e.tube.mesh.visible = vis; if (!vis) continue;
      const pts = [];
      for (let j = EEL_NB; j >= 0; j--) {
        const s = clamp01((sh - j * EEL_LEN / EEL_NB) / e.len), p = e.curve.getPointAt(s);
        const w = Math.sin(t * 16 - j * 0.9 + e.d.t) * 0.45 * (j / EEL_NB + 0.2);
        p.z += w; pts.push(p);
      }
      e.tube.set(pts);
      const hd = pts[pts.length - 1], tg = hd.clone().sub(pts[pts.length - 2]).normalize();
      for (const s of [-1, 1]) { tmp.copy(hd).addScaledVector(tg, 0.05); tmp.y += 0.22; tmp.x += s * 0.22 * Math.abs(tg.z) ; tmp.z += s * 0.22 * Math.abs(tg.x);
        m4.makeScale(0.11, 0.11, 0.11).setPosition(tmp.x, tmp.y, tmp.z); eelHeadM.setMatrixAt(hi++, m4); }
    }
    for (let i = hi; i < 64; i++) { m4.makeScale(0, 0, 0); eelHeadM.setMatrixAt(i, m4); }
    eelHeadM.instanceMatrix.needsUpdate = true;
  }

  // the sea serpent: scaled body, a spiked back, and a head with a jaw full of teeth
  const scaleTex = (() => { const c = document.createElement('canvas'); c.width = 1024; c.height = 256; const g = c.getContext('2d');
    const gr = g.createLinearGradient(0, 0, 0, 256);
    gr.addColorStop(0, '#16413c'); gr.addColorStop(0.5, '#24584c'); gr.addColorStop(0.62, '#a8b060'); gr.addColorStop(0.88, '#c8c878'); gr.addColorStop(1, '#16413c');
    g.fillStyle = gr; g.fillRect(0, 0, 1024, 256);
    for (let y = 0; y < 150; y += 14) for (let x = (y / 14) % 2 * 10; x < 1024; x += 20) { g.strokeStyle = 'rgba(4,24,20,0.55)'; g.lineWidth = 2.5; g.beginPath(); g.arc(x, y, 10, 0.1, Math.PI - 0.1); g.stroke(); }
    for (let x = 0; x < 1024; x += 24) { g.strokeStyle = 'rgba(80,80,30,0.5)'; g.lineWidth = 3; g.beginPath(); g.moveTo(x, 160); g.lineTo(x, 225); g.stroke(); }
    const r = rnd(5); for (let i = 0; i < 70; i++) { g.fillStyle = `rgba(110,255,170,${0.25 + r() * 0.3})`; g.beginPath(); g.arc(r() * 1024, 40 + r() * 70, 3 + r() * 4, 0, 7); g.fill(); }
    const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.wrapS = THREE.RepeatWrapping; return t; })();
  const serpMat = new THREE.MeshPhysicalMaterial({ map: scaleTex, roughness: 0.45, clearcoat: 0.6, clearcoatRoughness: 0.3, emissive: '#06180f', emissiveIntensity: 0.4 });
  const spikeMat = std('#2a3a30', { roughness: 0.4, emissive: '#0a3a20', emissiveIntensity: 0.4 });
  const SR0 = 2.3;
  const serp = new Tube({ segs: 340, rad: 20, mat: serpMat, suck: [0, -1, 0], radius: u => SR0 * (0.22 + 0.78 * Math.min(1, u / 0.3) ** 0.7) * (u > 0.9 ? 1 - (u - 0.9) * 1.6 : 1),
    studs: { geo: new THREE.ConeGeometry(0.4, 1, 6).translate(0, 0.5, 0), mat: spikeMat, n: 90, rows: [Math.PI], u0: 0.06, u1: 0.97, size: 0.42 }, uvRep: 40 });
  ship.add(serp.mesh);
  const sHead = new THREE.Group(); ship.add(sHead);
  { const skin = serpMat, dark = std('#0e2a26', { roughness: 0.5 }), toothM = std('#f4f0e0', { roughness: 0.3 }), mouthM = std('#5a1420', { roughness: 0.6 });
    const skull = new THREE.Group(); sHead.add(skull);
    mesh(new THREE.SphereGeometry(2.4, 24, 16), skin, skull, 0, 0.6, -0.6).scale.set(1.1, 0.85, 1.25);
    mesh(new THREE.BoxGeometry(3.0, 1.4, 4.2), skin, skull, 0, 0.55, 2.4);                                   // snout
    mesh(new THREE.BoxGeometry(2.6, 0.5, 3.6), mouthM, skull, 0, -0.1, 2.2);                                   // roof of the mouth
    for (const s of [-1, 1]) {
      mesh(new THREE.BoxGeometry(0.9, 0.6, 2.6), dark, skull, s * 1.25, 1.55, 0.2).rotation.y = s * 0.12;     // brow ridge
      const ey = mesh(new THREE.SphereGeometry(0.5, 16, 12), std('#ccffdd', { emissive: '#40ff80', emissiveIntensity: 5 }), skull, s * 1.35, 1.2, 1.0); ey.scale.set(0.7, 0.8, 1);
      for (let k = 0; k < 3; k++) { const h = mesh(new THREE.ConeGeometry(0.35, 2.4 - k * 0.5, 8), dark, skull, s * (0.9 + k * 0.35), 1.6 + k * 0.1, -1.6 - k * 0.9); h.rotation.x = -1.0 - k * 0.2; h.rotation.z = -s * 0.5; }
      for (let k = 0; k < 6; k++) { const tt = mesh(new THREE.ConeGeometry(0.16, 0.6, 6), toothM, skull, s * 1.2, -0.35, 0.8 + k * 0.6); tt.rotation.x = Math.PI; }
      mesh(new THREE.SphereGeometry(0.12, 8, 6), dark, skull, s * 0.5, 1.0, 4.4);                              // nostrils
    }
    const jaw = new THREE.Group(); jaw.position.set(0, -0.2, -0.8); sHead.add(jaw); sHead.userData.jaw = jaw;
    mesh(new THREE.BoxGeometry(2.7, 0.7, 4.6), skin, jaw, 0, -0.45, 2.7);
    mesh(new THREE.BoxGeometry(2.3, 0.2, 4.2), mouthM, jaw, 0, -0.05, 2.7);
    for (const s of [-1, 1]) for (let k = 0; k < 6; k++) mesh(new THREE.ConeGeometry(0.15, 0.55, 6), toothM, jaw, s * 1.05, 0.2, 1.4 + k * 0.6);
    const eyeL = new THREE.PointLight('#40ff80', 0, 22, 1.5); eyeL.position.set(0, 1.4, 3); sHead.add(eyeL); sHead.userData.light = eyeL;
    sHead.traverse(o => { if (o.isMesh) { o.castShadow = true; } });
  }
  const serpentPts = t => { const S = STORY.SERPENT; return tentAt(S, t); };

  // ---------------- crabs: dog-sized, green eyes, clicking claws ----------------
  const CRAB_N = 70, crabSc = 0.82;
  const shellM = new THREE.MeshPhysicalMaterial({ color: '#8a2a22', roughness: 0.38, clearcoat: 0.8, clearcoatRoughness: 0.2 });
  const legMat = new THREE.MeshStandardMaterial({ color: '#6a1e18', roughness: 0.5, side: THREE.DoubleSide });
  const clawMat = new THREE.MeshPhysicalMaterial({ color: '#b03a2c', roughness: 0.35, clearcoat: 0.8 });
  const crabEyeMat = new THREE.MeshStandardMaterial({ color: '#c8ffd8', emissive: '#30ff70', emissiveIntensity: 2.2 });
  const bodyG = mergeGeometries([
    new THREE.SphereGeometry(1, 18, 10).scale(0.95, 0.42, 0.72).translate(0, 0.62, 0),
    new THREE.BoxGeometry(1.4, 0.18, 0.9).translate(0, 0.45, 0),
    new THREE.CylinderGeometry(0.06, 0.07, 0.55, 6).translate(0.25, 1.15, 0.42), new THREE.CylinderGeometry(0.06, 0.07, 0.55, 6).translate(-0.25, 1.15, 0.42)]);
  const legGeo = s => { const parts = []; for (let k = 0; k < 3; k++) { const z = -0.38 + k * 0.38;
      parts.push(new THREE.BoxGeometry(0.85, 0.13, 0.13).rotateZ(s * 0.45).translate(s * 0.38, 0.17, z + k * 0.0));
      parts.push(new THREE.BoxGeometry(0.12, 0.85, 0.12).rotateZ(-s * 0.25).translate(s * 0.86, -0.15, z)); }
    return mergeGeometries(parts); };
  const clawGeo = s => mergeGeometries([new THREE.BoxGeometry(0.24, 0.24, 0.7).translate(0, 0, 0.35),
    new THREE.SphereGeometry(0.34, 12, 8).scale(0.9, 0.75, 1.2).translate(0, 0.05, 0.95), new THREE.BoxGeometry(0.16, 0.12, 0.55).translate(s * 0.08, -0.2, 1.2),
    new THREE.ConeGeometry(0.1, 0.5, 6).rotateX(Math.PI / 2).translate(0, 0.08, 1.45)]);
  const crabParts = { body: new THREE.InstancedMesh(bodyG, shellM, CRAB_N), lL: new THREE.InstancedMesh(legGeo(1), legMat, CRAB_N), lR: new THREE.InstancedMesh(legGeo(-1), legMat, CRAB_N),
    cL: new THREE.InstancedMesh(clawGeo(1), clawMat, CRAB_N), cR: new THREE.InstancedMesh(clawGeo(-1), clawMat, CRAB_N), eyes: new THREE.InstancedMesh(new THREE.SphereGeometry(0.15, 10, 8), crabEyeMat, CRAB_N * 2) };
  for (const m of Object.values(crabParts)) { m.frustumCulled = false; m.castShadow = true; ship.add(m); }
  const HOUSE_Z = [[-15.2, -8.8], [-7.4, -1.0], [4.8, 11.2], [12.8, 19.2]];
  const freeZ = z => !HOUSE_Z.some(([a, b]) => z > a && z < b);
  const CR = rnd(77), crabs = [];
  for (let i = 0; i < CRAB_N; i++) {
    const s = i % 2 ? -1 : 1;
    let tReach, z;
    if (i === 0) { tReach = BT.crab1 + 0.6; z = W.crab1Z; }
    else if (i <= 10) tReach = BT.swarm - 0.6 + (i / 10) * 1.8;
    else tReach = BT.fifty - 0.6 + ((i - 11) / 59) * 5.5 + CR() * 0.4;
    if (z === undefined) { do { z = -26 + CR() * 66; } while (!freeZ(z)); }
    let tx = (CR() - 0.5) * 6.4, tz = z + (CR() - 0.5) * 5;
    if (z > 19.5) tx = (CR() - 0.5) * 14;
    if (i === 1) { tx = W.bucket[0]; tz = W.bucket[1]; }
    if (i === 0) { tx = s * 7.5; tz = z - 1; }
    const climb = 3.6 + CR() * 0.6;
    crabs.push({ i, s, z, tReach, tStart: tReach - climb, climb, entry: v3(s * (railX(z) - 1.3), DECK, z), target: v3(tx, DECK, tz), ph: CR() * 6.28, tRet: BT.roll + 0.2 + CR() * 1.8, spd: 2.0 + CR() * 1.0 });
  }
  const cq = new THREE.Quaternion(), cq2 = new THREE.Quaternion(), cm = new THREE.Matrix4(), cm2 = new THREE.Matrix4(), cX = v3(), cY = v3(), cZ = v3(), cP = v3(), cS = v3(1, 1, 1);
  function basis(upv, fwd) { cY.copy(upv).normalize(); cZ.copy(fwd).addScaledVector(cY, -fwd.dot(cY)).normalize(); cX.crossVectors(cY, cZ); cm.makeBasis(cX, cY, cZ); return cq.setFromRotationMatrix(cm).clone(); }
  // where crab c is at time t (ship-local), its orientation, gait and claw raise
  function crabAt(c, t) {
    if (t < c.tStart) return null;
    const out = { p: v3(), q: null, gait: 1, raise: 0, spin: null };
    if (t < c.tReach) {                                                            // climbing the hull
      const k = (t - c.tStart) / c.climb, y = -1.2 + k * 10.0;
      out.p.set(c.s * (hullHalfWidth(c.z) * prof(Math.min(y, 7.6)) + 0.35), y, c.z + Math.sin(k * 6 + c.ph) * 0.3);
      out.q = basis(v3(c.s, -0.15 * c.s * 0, 0), v3(0, 1, 0)); return out;
    }
    if (t < c.tReach + 0.7) {                                                      // over the railing
      const k = (t - c.tReach) / 0.7, ex = c.entry;
      out.p.set(lerp(c.s * (railX(c.z) + 0.4), ex.x, k), lerp(8.8, DECK, k) + Math.sin(Math.PI * k) * 1.6, c.z);
      const u = v3(c.s, 0, 0).lerp(v3(0, 1, 0), clamp01(k * 1.4)), f = v3(0, 1, 0).lerp(v3(-c.s, 0, 0), clamp01(k * 1.4));
      out.q = basis(u, f); return out;
    }
    // on the deck: walk to the target, then scuttle about it
    const d0 = c.target.clone().sub(c.entry), dist = d0.length(), tw = dist / c.spd, lt2 = t - c.tReach - 0.7;
    let heading = d0.clone().normalize();
    if (lt2 < tw) out.p.copy(c.entry).addScaledVector(heading, lt2 * c.spd);
    else { out.p.copy(c.target); out.p.x += Math.sin(t * 1.3 + c.ph) * 0.7; out.p.z += Math.cos(t * 1.1 + c.ph) * 0.7; out.gait = 0.4; heading = v3(-out.p.x, 0, Math.sin(t * 0.5 + c.ph) * 2).normalize(); }
    // the bucket crab flies overboard
    if (c.i === 1 && t > BT.bucket) {
      const dt = t - BT.bucket, v = v3(W.bucketDir[0], 16, W.bucketDir[1]);
      out.p.copy(c.target).addScaledVector(v, dt); out.p.y = DECK + 1 + v.y * dt - 15 * dt * dt;
      out.spin = dt * 9; out.raise = 1; out.gait = 3; if (out.p.y < -2) return null;
      out.q = basis(v3(0, 1, 0), v3(1, 0, 0)); return out;
    }
    // backing away from the fire, claws up, hissing
    if (t > BT.light) {
      const dv = out.p.clone().sub(OIL); dv.y = 0; const dd = dv.length();
      if (dd < 17) { const k = ease.out(ramp(t, BT.light + 0.2 + dd * 0.04, BT.light + 2.2 + dd * 0.04)); out.p.addScaledVector(dv.normalize(), (17 - dd) * k); out.raise = Math.max(out.raise, ramp(t, BT.light, BT.light + 0.6) * (1 - ramp(t, BT.back + 4, BT.back + 6))); heading = dv.clone().negate(); }
      out.p.x = Math.max(-railX(out.p.z) + 1.2, Math.min(railX(out.p.z) - 1.2, out.p.x));
    }
    if (c.i === 0 && t < BT.crab1 + 3) out.raise = ramp(t, BT.crab1 + 0.5, BT.crab1 + 1);
    // the retreat: run to the railing and drop into the sea
    if (t > c.tRet) {
      const side = out.p.x >= 0 ? 1 : -1, rx = side * (railX(out.p.z) + 0.4), k = ramp(t, c.tRet, c.tRet + 1.0);
      const from = out.p.clone(); out.p.x = lerp(from.x, rx, ease.io(k)); heading = v3(side, 0, 0);
      if (t > c.tRet + 1.0) { const dt = t - c.tRet - 1.0; out.p.x = rx + side * dt * 3; out.p.y = DECK + 2.5 + 3 * dt - 15 * dt * dt; out.spin = dt * 4; if (out.p.y < -1.5) return null; }
    }
    out.q = basis(v3(0, 1, 0), heading);
    return out;
  }
  const crabSplash = []; // (splashes where retreating crabs land, added below once)
  function updateCrabs(t) {
    const P = crabParts; let ei = 0;
    for (let i = 0; i < CRAB_N; i++) {
      const c = crabs[i], st = crabAt(c, t);
      if (!st || t > BT.still + 2) { m4.makeScale(0, 0, 0); for (const k of ['body', 'lL', 'lR', 'cL', 'cR']) P[k].setMatrixAt(i, m4); P.eyes.setMatrixAt(ei++, m4); P.eyes.setMatrixAt(ei++, m4); continue; }
      let q0 = st.q; if (st.spin) q0 = q0.clone().multiply(cq2.setFromEuler(ee.set(st.spin, st.spin * 0.6, 0)));
      const bob = Math.abs(Math.sin(t * 14 * st.gait + c.ph)) * 0.08 * Math.min(1, st.gait);
      cP.copy(st.p).add(tmp.set(0, bob, 0).applyQuaternion(q0));
      cm.compose(cP, q0, cS.setScalar(crabSc));
      P.body.setMatrixAt(i, cm);
      for (const [k, s] of [['lL', 1], ['lR', -1]]) {
        const a = Math.sin(t * 16 * Math.min(2, st.gait) + c.ph + (s > 0 ? 0 : Math.PI)) * 0.28 * Math.min(1, st.gait + 0.2);
        cm2.compose(tmp.set(s * 0.55, 0.55, 0), cq2.setFromEuler(ee.set(0, a, a * 0.5 * s)), sv.set(1, 1, 1)); P[k].setMatrixAt(i, cm.clone().multiply(cm2));
      }
      for (const [k, s] of [['cL', 1], ['cR', -1]]) {
        const snap = Math.max(0, Math.sin(t * 9 + c.ph + s)) * 0.25, lift = -0.3 - st.raise * 1.0 - snap;
        cm2.compose(tmp.set(s * 0.55, 0.62, 0.45), cq2.setFromEuler(ee.set(lift, s * (0.45 - st.raise * 0.2), 0)), sv.set(1, 1, 1)); P[k].setMatrixAt(i, cm.clone().multiply(cm2));
      }
      for (const s of [-1, 1]) { cm2.makeTranslation(s * 0.25, 1.42, 0.42); P.eyes.setMatrixAt(ei++, cm.clone().multiply(cm2)); }
    }
    for (const m of Object.values(P)) m.instanceMatrix.needsUpdate = true;
  }
  for (const c of crabs) if (c.i !== 1) splashAt(c.tRet + 1.0 + 0.95, (c.i % 2 ? -1 : 1) * 15, c.target.z, 6, 0.5);
  splashAt(BT.bucket + 1.4, W.bucket[0] + W.bucketDir[0] * 1.4, W.bucket[1] + W.bucketDir[1] * 1.4, 26, 0.9);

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
  const NEEDLE_END = Math.atan2(W.sunrise[0], W.sunrise[2]);
  function needleAngle(t) {
    if (t < BT.spin) return NEEDLE_END + 2.2 + Math.sin(t * 0.8) * 0.3;
    const d = t - BT.spin, stopT = BT.stop - BT.spin;
    if (d < stopT) { const k = d / stopT; return NEEDLE_END + (1 - k) ** 2 * 26 + Math.sin(d * 3) * 0.2 * (1 - k); }
    const a = d - stopT; return NEEDLE_END + Math.sin(a * 9) * 0.25 * Math.exp(-a * 3);
  }
  const qLevel = new THREE.Quaternion(), qPar = new THREE.Quaternion();
  function attachTo(obj, parent, pos, level, yaw = 0) {
    if (obj.parent !== parent) parent.add(obj);
    obj.position.copy(pos); obj.rotation.set(0, 0, 0);
    if (level) { parent.updateWorldMatrix(true, false); parent.getWorldQuaternion(qPar); ship.getWorldQuaternion(qLevel); qLevel.multiply(q.setFromAxisAngle(up, yaw)); obj.quaternion.copy(qPar.invert().multiply(qLevel)); }
  }
  const handWorld = (key, arm = 'RightArm', out = v3()) => { actors[key].bones[arm].localToWorld(out.copy(handOff2)); return ship.worldToLocal(out); };

  // a stern-side point the serpent passes (for the captain to ride)
  const rideP = v3();
  const greenLight = new THREE.PointLight('#40ff80', 0, 60, 1.5); ship.add(greenLight);


  // ---------------- night, then dawn ----------------
  const SKY = {
    night: { top: '#000208', mid: '#020818', low: '#071629', cloud: '#0a1422', sun: '#b8ccff', cover: 0.32, fog: '#040c18', deep: '#010a0e', shallow: '#06202c', hemi: 0.6, sunI: 1.35, exp: 1.25, ground: '#0b3a24' },
    dawn: { top: '#2a4a80', mid: '#e09a60', low: '#ffcf8a', cloud: '#ffd0a0', sun: '#ffb070', cover: 0.45, fog: '#d8a080', deep: '#1a2a4a', shallow: '#3a5a6a', hemi: 0.85, sunI: 2.4, exp: 1.0, ground: '#3a4a58' },
  };
  const MOON = v3(0.5, 0.45, -0.74).normalize(), SUNRISE = v3(...W.sunrise).normalize();
  const C1 = new THREE.Color(), C2 = new THREE.Color();
  const greenLight2 = new THREE.PointLight('#40ff80', 0, 60, 1.5); ship.add(greenLight2);
  const bump = (t, a, b) => Math.sin(Math.PI * clamp01((t - a) / (b - a)));
  const linesOf = sp => Object.values(STORY.LINES).filter(l => l.speaker === sp);
  const villainLines = linesOf('E');
  function flags() { return [mainMast, ...ship.children.filter(o => o.userData.flag)]; }

  function renderAt(t, { captions = true } = {}) {
    const shot = STORY.SHOTS.find(s => t >= s.from && t < s.to) || STORY.SHOTS[STORY.SHOTS.length - 1];
    const lt = t - shot.from;
    const dawnK = ease.io(ramp(t, BT.dawn - 0.3, BT.dawn + 3.5)), nightK = 1 - dawnK;

    // the ship: bobbing, tipped back when the serpent grabs the stern, and turned toward the sunrise at the end
    const tiltK = ease.io(ramp(t, BT.tilt, BT.tilt + 0.9)) * (1 - ease.io(ramp(t, BT.under + 0.5, BT.under + 4)));
    const thrash = t > BT.stab1 && t < BT.roll + 1.5 ? Math.sin(t * 7) * 0.012 : 0;
    const calm = ramp(t, BT.under + 1, BT.still + 1) * (1 - ramp(t, BT.voice - 1, BT.voice + 1) * 0.6);
    ship.position.set(0, Math.sin(t * 0.8) * 0.25 - 0.1 - tiltK * 0.8, 0);
    ship.rotation.set(Math.sin(t * 0.55) * 0.008 - 0.085 * tiltK, -1.33 * ease.io(ramp(t, BT.steer, BT.steer + 6)),
      Math.sin(t * 0.7 + 1) * 0.012 * (1 - calm * 0.8) + 0.03 * tiltK + thrash + (shot.lurch ? Math.sin(Math.min(lt, 1.5) * 6) * Math.exp(-lt * 2) * 0.05 : 0));
    ship.updateMatrixWorld(true);
    seaU.shipM.value.copy(ship.matrixWorld).invert();
    seaU.time.value = t; seaU.calm.value = calm;

    // the serpent
    const sp = serpentPts(t);
    serp.mesh.visible = !!sp; sHead.visible = !!sp;
    if (sp) {
      serp.set(sp);
      const n = serp.segs; cZ.copy(serp.T[n]).normalize(); cX.crossVectors(up, cZ); if (cX.lengthSq() < 0.01) cX.set(1, 0, 0); cX.normalize(); cY.crossVectors(cZ, cX);
      cm.makeBasis(cX, cY, cZ); sHead.quaternion.setFromRotationMatrix(cm);
      sHead.position.copy(serp.C[n]).addScaledVector(cZ, 0.6);
      const jk = Math.max(bump(t, BT.head + 0.4, BT.head + 3.4), bump(t, BT.stab1, BT.stab1 + 0.8), bump(t, BT.stab2, BT.stab2 + 1.0), bump(t, BT.wheel - 0.6, BT.wheel + 0.8), bump(t, BT.roll, BT.roll + 2.2), STORY.SERPENT.jawIdle ? 0.15 : 0);
      sHead.userData.jaw.rotation.x = 0.8 * jk + 0.05 * Math.sin(t * 3);
      sHead.userData.light.intensity = 40 * nightK;
    }

    // actors
    for (const [key, a] of Object.entries(actors)) {
      const def = shot.actors[key];
      a.root.visible = !!def;
      if (!def) continue;
      let p = [def.pos[0], actorY(def), def.pos[2]];
      if (def.ride && sp) {
        const r = def.ride, rr = serp.at(1 - r.back / serp.len, rideP), k = ease.io(ramp(lt, r.from, r.to));
        p = [lerp(p[0], rideP.x, k), lerp(p[1], rideP.y + rr - 1.7, k) + Math.sin(Math.PI * k) * (r.arc || 0), lerp(p[2], rideP.z, k)];
        if (p[1] < -4.5) a.root.visible = false;
      }
      a.root.position.set(...p); a.root.scale.setScalar(def.scale || 1);
      poseActor(a, def, lt);
    }
    ship.updateMatrixWorld(true);
    showProps(shot, t);
    sword.visible = !!shot.actors.captain && !shot.noSword;

    // the hat
    let hs = shot.hat;
    if (hs && shot.hatSwap !== undefined && lt >= shot.hatSwap) hs = { ...hs, key: 'hero' };
    if (hs && shot.hatHead !== undefined && lt >= shot.hatHead) hs = { key: 'hero', at: 'head' };
    hat.visible = !!hs; dripM.visible = false;
    hatLight.intensity = hs === 'water' ? 45 : 0; if (hs === 'water') hat.getWorldPosition(hatLight.position).add(v3(2, 4, -3));
    if (hs) {
      if (hs === 'water') { const dr = (t - BT.under) * 0.25; attachTo(hat, ship, v3(W.hatFloat[0] + dr * 0.3, -0.85 + Math.sin(t * 1.4) * 0.1 + (1 - calm) * Math.sin(t * 0.8) * 0.2, W.hatFloat[1] + dr), true, 0.6 + Math.sin(t * 0.3) * 0.1); hat.rotateZ(Math.sin(t * 1.1) * 0.06); }
      else if (hs.at === 'head') attachTo(hat, actors[hs.key].bones.Head, v3(0, hs.lift ?? 0.14, 0), false);
      else if (hs.at === 'tip') { const tipO = props[hs.key]?.hook?.userData.tip; if (tipO) { tipO.getWorldPosition(tmp); ship.worldToLocal(tmp); attachTo(hat, ship, tmp.add(v3(0, -1.25, 0)), true, 0.4); hat.rotateX(0.35); } }
      else if (hs.at === 'hand') { const h = handWorld(hs.key, hs.arm || 'RightArm'); attachTo(hat, ship, h.add(v3(...(hs.off || [0, -1.0, 0]))), true, shot.actors[hs.key].rotY + (hs.yaw || 0)); }
      else if (hs.at === 'hands') { const h = handWorld(hs.key, 'RightArm'), h2 = handWorld(hs.key, 'LeftArm', v3()); h.add(h2).multiplyScalar(0.5); attachTo(hat, ship, h.add(v3(...(hs.off || [0, -1.0, 0]))), true, shot.actors[hs.key].rotY + (hs.yaw || 0)); }
      if (hs.wet || hs === 'water') {
        dripM.visible = hs !== 'water';
        for (let k = 0; k < 10; k++) { const a = k / 10 * 6.283, ph = (t * 1.3 + k * 0.37) % 1; hat.localToWorld(tmp.set(Math.cos(a) * 1.05, 1.08, Math.sin(a) * 1.05)); tmp.y -= ph * ph * 3.5;
          m4.makeScale(1, 1.6, 1).setPosition(tmp.x, tmp.y, tmp.z); dripM.setMatrixAt(k, m4); }
        dripM.instanceMatrix.needsUpdate = true;
      }
    }
    // the compass
    const cs = shot.compass; compass.visible = !!cs;
    if (cs) {
      let yaw = 0;
      if (cs === 'fly') {
        const k = ramp(t, BT.throw, BT.catch), A = handWorld('captain', 'LeftArm'), B2 = handWorld('hero', 'RightArm', v3());
        const p = A.lerp(B2, k); p.y += Math.sin(Math.PI * k) * 3.5; attachTo(compass, ship, p, true, k * 14); yaw = k * 14;
        compassBody.rotation.x = k * 9;
      } else {
        const h = handWorld(cs.key, cs.arm || 'RightArm'); yaw = shot.actors[cs.key].rotY + (cs.yaw || 0);
        attachTo(compass, ship, h.add(v3(...(cs.off || [0, 0.05, 0]))), true, yaw); compassBody.rotation.x = cs.tilt || 0;
      }
      compass.scale.setScalar(cs.scale || 1);
      needle.rotation.y = needleAngle(t) - yaw - ship.rotation.y * 0;
    }

    // crabs, eels
    updateCrabs(t); updateEels(t);

    // lanterns and the light they throw on the deck
    const lit = lanterns.map(L => lanternLit(L, t));
    lanterns.forEach((L, i) => {
      const k = lit[i] * nightK; L.g.visible = t >= L.on - 0.05;
      L.glassM.emissiveIntensity = 0.03 + 3 * k; L.glassM.color.set(k > 0.05 ? '#ffe0a0' : '#5a4a3a');
      L.halo.visible = k > 0.02; L.halo.material.opacity = 0.9 * k;
      L.g.rotation.z = offAt[L.idx] !== undefined ? L.s * 0.55 * ease.out(ramp(t, L.off, L.off + 0.25)) : 0;
    });
    deckLights.forEach((dl, i) => { const s = i < 3 ? 1 : -1; let sum = 0; lanterns.forEach((L, j) => { if (L.s === s && Math.abs(L.z - dl.position.z) < 12) sum += lit[j]; }); dl.intensity = Math.min(4, sum) * 16 * nightK * (shot.deckLight ?? 1); });
    MAT.glass.emissiveIntensity = 0.25 + 1.2 * nightK;

    // the fire
    const fk = fireK(t);
    fireLight.intensity = fk * (110 + 30 * Math.sin(t * 23) + 18 * Math.sin(t * 37)) * (shot.fireBoost ?? 1);
    for (const f of flames) { const { ph, ox, oz, sp: spd } = f.userData; const u = (t * spd * 1.3 + ph) % 1; f.visible = fk > 0.01;
      if (!f.visible) continue; const burst = 1 + 1.5 * Math.exp(-(t - BT.light) * 3);
      f.position.set(OIL.x + ox * (1 - u * 0.6), OIL.y + 2.0 + u * 4.8 * fk * burst, OIL.z + oz * (1 - u * 0.6));
      f.scale.setScalar((2.2 - u * 1.5) * (0.4 + 0.6 * fk) * burst); f.material.opacity = (1 - u) * fk; f.material.color.setRGB(1, 0.75 - u * 0.45, 0.35 - u * 0.3); }
    for (const s of smokes) { const { ph, ox } = s.userData; const u = (t * 0.35 + ph) % 1; s.visible = fk > 0.01; if (!s.visible) continue;
      s.position.set(OIL.x + ox + u * 3, OIL.y + 6 + u * 14, OIL.z - u * 2); s.scale.setScalar(3 + u * 8); s.material.opacity = 0.45 * Math.sin(Math.PI * u) * fk; }

    // particles
    updatePool(sprayM, t, (p, dt) => { ballistic(p, dt, 22); const s = p.s * (1 - dt / p.life * 0.6); m4.makeScale(s, s, s).setPosition(tv.x, tv.y, tv.z); if (tv.y < -1) m4.makeScale(0, 0, 0); });
    updatePool(splM, t, (p, dt) => { const th = ballistic(p, dt); ee.set(p.spin.x * th, p.spin.y * th, p.spin.z * th); qq.setFromEuler(ee); m4.compose(tv, qq, sv.set(p.s, p.s, p.s)); });
    shipWheel.visible = t < BT.wheel; brokenWheel.visible = t >= BT.wheel;
    if (t < BT.wheel) shipWheel.rotation.z = Math.sin(t * 0.5) * 0.3 + (t > BT.tilt ? Math.sin(t * 5) * 0.4 : 0);
    brokenWheel.rotation.z = -1.6 * ease.io(ramp(t, BT.steer, BT.steer + 3));

    // the sea: glowing water, lights drifting in under the surface, the face of bones
    const L0 = i => STORY.LINES[i].from;
    let dots = 0.3 + 0.3 * ramp(t, L0(2), L0(2) + 2) + 0.35 * ramp(t, BT.rise - 0.5, BT.rise + 1);
    dots *= 1 - ease.io(ramp(t, BT.still + 0.2, BT.still + 2.6));
    seaU.dots.value = dots * nightK;
    seaU.dotK.value = 1.6 * ease.io(ramp(t, BT.move, BT.rise + 2.5)) - 0.8 * ramp(t, BT.still, BT.still + 2.6);
    seaU.dotSwirl.value = 0.25 * ease.io(ramp(t, BT.move, BT.rise + 3)) + t * 0.004;
    seaU.dotSize.value = (0.5 + 0.45 * ramp(t, BT.rise - 0.5, BT.rise + 0.8)) * (1 - 0.6 * ramp(t, BT.still, BT.still + 2.6));
    seaU.dotC.value.set(ship.position.x, ship.position.z);
    const glowAll = Math.max(0.04 + 0.18 * ramp(t, L0(2), L0(2) + 2.5), 0) * (1 - ramp(t, BT.still, BT.still + 2.6)) + 0.45 * ramp(t, BT.voice - 0.3, BT.voice + 1.2) * (1 - ramp(t, L0(29), L0(29) + 1.5));
    seaU.glowAll.value = glowAll * nightK;
    const skA = ease.io(ramp(t, BT.face - 0.6, BT.face + 1.6)) * (1 - ramp(t, L0(29) - 0.3, L0(29) + 1.0));
    seaU.skullAmt.value = skA;
    const vl = villainLines.find(l => t > l.from - 0.05 && t < l.to + 0.1);
    seaU.jaw.value = vl ? 0.45 + 0.45 * Math.abs(Math.sin((t - vl.from) * 9)) : 0.1;
    seaU.skullC.value.set(...W.skull); seaU.greenC.value.set(W.skull[0], W.skull[1]); seaU.green.value = skA * 0.8;
    seaU.black.value = 0;
    greenLight.position.set(W.skull[0] - 8, 1.5, W.skull[1]); greenLight.intensity = (skA * 45 + glowAll * 12 + dots * 6) * nightK * (shot.greenBoost ?? 1);
    greenLight2.position.set(-16, 0.5, -4); greenLight2.intensity = (glowAll * 12 + dots * 6) * nightK * (shot.greenBoost ?? 1);

    // sky, moon/sun, fog
    const A = SKY.night, B = SKY.dawn, k = dawnK, mix = key => C1.set(A[key]).lerp(C2.set(B[key]), k);
    sunDir.copy(MOON).lerp(SUNRISE, k).normalize();
    const su = sky.material.uniforms;
    su.top.value.copy(mix('top')); su.mid.value.copy(mix('mid')); su.low.value.copy(mix('low')); su.cloud.value.copy(mix('cloud')); su.sunCol.value.copy(mix('sun'));
    su.cover.value = lerp(A.cover, B.cover, k); su.time.value = t;
    starMat.opacity = nightK;
    scene.fog.color.copy(mix('fog'));
    seaU.fogCol.value.copy(scene.fog.color); seaU.sunCol.value.copy(mix('sun')).multiplyScalar(0.12 + 0.88 * k); seaU.skyTop.value.copy(mix('mid')); seaU.skyLow.value.copy(mix('low'));
    seaU.deep.value.copy(mix('deep')); seaU.shallow.value.copy(mix('shallow'));
    sun.color.copy(mix('sun')); sun.intensity = lerp(A.sunI, B.sunI, k) * (shot.dimSun ?? 1);
    hemi.intensity = lerp(A.hemi, B.hemi, k); hemi.color.copy(mix('mid')).lerp(C2.set('#8aa0d0'), 0.5 * nightK).lerp(C2.set('#ffffff'), 0.4 * k);
    hemi.groundColor.copy(mix('ground')).lerp(C2.set('#20a060'), clamp01(glowAll * 0.5 + skA * 0.4) * nightK);
    renderer.toneMappingExposure = lerp(A.exp, B.exp, k) * (shot.exposure ?? 1);
    scene.environmentIntensity = 0.3 * hemi.intensity;
    scene.fog.near = shot.fogNear ?? lerp(90, 220, k); scene.fog.far = shot.fogFar ?? lerp(1100, 3600, k);
    seaU.fogNear.value = scene.fog.near; seaU.fogFar.value = scene.fog.far;

    // flags
    for (const m of flags()) { const fl = m.userData.flag; if (!fl) continue; const p = fl.geometry.attributes.position, b = fl.userData.base;
      for (let i = 0; i < p.count; i++) { const x = b[i * 3]; p.setZ(i, Math.sin(x * 1.6 - t * 7) * x * 0.12); } p.needsUpdate = true; }

    // camera (ship-relative unless the shot says world); camObj = offsets from the compass or hat
    const cam = camAt(shot, lt);
    if (shot.camObj) { const o = shot.camObj === 'compass' ? compass : hat; o.getWorldPosition(tmp2); ship.worldToLocal(tmp2);
      cam.pos = cam.pos.map((x, i) => x + tmp2.getComponent(i)); cam.look = cam.look.map((x, i) => x + tmp2.getComponent(i)); }
    tmp.set(...cam.pos); look.set(...cam.look);
    if (!shot.worldCam) { ship.localToWorld(tmp); ship.localToWorld(look); }
    camera.position.copy(tmp); camera.up.set(0, 1, 0); camera.lookAt(look);
    if (shot.roll) camera.rotateZ(shot.roll);
    camera.fov = cam.fov; camera.updateProjectionMatrix();
    const hDef = shot.actors.hero;
    const focusKey = shot.focus === undefined ? (hDef ? 'hero' : Object.keys(shot.actors)[0]) : shot.focus;
    if (focusKey === 'compass' || focusKey === 'hat') (focusKey === 'compass' ? compass : hat).getWorldPosition(tmp);
    else if (focusKey && actors[focusKey] && shot.actors[focusKey]) actors[focusKey].bones.Head.getWorldPosition(tmp); else tmp.copy(look);
    bokeh.enabled = shot.aperture !== 0;
    bokeh.uniforms.focus.value = camera.position.distanceTo(tmp);
    bokeh.uniforms.aperture.value = shot.aperture ?? 0.0006;
    const span = shot.wide ? 70 : 30;
    const fc = shot.wide ? ship.localToWorld(v.set(0, DECK, -6)) : tmp.clone();
    sun.target.position.copy(fc); sun.position.copy(fc).addScaledVector(sunDir, 120);
    Object.assign(sun.shadow.camera, { left: -span, right: span, top: span, bottom: -span, near: 1, far: 300 });
    sun.shadow.camera.updateProjectionMatrix();

    // grade
    const flashes = [[BT.stab1, 0.3, '#ffffff'], [BT.stab2, 0.35, '#ffffff'], [BT.light, 0.35, '#ffb060'], [BT.wheel, 0.2, '#ffffff'], [BT.face, 0.25, '#7dffa8']];
    const fl = flashes.find(([x]) => t > x && t < x + 0.3);
    grade.uniforms.flash.value = fl ? fl[1] * (1 - (t - fl[0]) / 0.3) : 0;
    if (fl) grade.uniforms.flashCol.value.set(fl[2]);
    grade.uniforms.fade.value = Math.max(ramp(t, BT.out, BT.out + 0.5) * 0.9, 1 - ramp(t, 0, 0.8));
    grade.uniforms.tint.value.setRGB(0.92, 0.97, 1.08).lerp(C2.setRGB(1.05, 1.0, 0.94), k);
    grade.uniforms.sat.value = 1.12;

    composer.render();
    out.drawImage(glCanvas, 0, 0, outCanvas.width, outCanvas.height);
    if (captions) drawCaption(t);
    drawCard(t);
  }

  return { renderAt, setSize, duration: STORY.DURATION, renderer };
}
