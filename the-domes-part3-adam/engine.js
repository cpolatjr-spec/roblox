// Renderer for "The Domes, part 3": world, actors, glass effects, lighting, post, captions.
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
import { loadTextureSets, kindFor, KINDS, starTexture, clockTexture } from './textures.js';
import { Face } from './faces.js';
import { makeDome, makeShards, makeShockwave } from './dome.js';
import { buildScenery, fbm, distToRoads } from './scenery.js';
import * as STORY from './story.js';

const ease = {
  io: t => t < 0.5 ? 4 * t * t * t : 1 - (-2 * t + 2) ** 3 / 2,
  out: t => 1 - (1 - t) ** 3, in: t => t * t * t, lin: t => t,
  back: t => { const c = 1.9, d = c + 1; return 1 + d * (t - 1) ** 3 + c * (t - 1) ** 2; },
};
const clamp01 = x => Math.min(1, Math.max(0, x));
const ramp = (t, a, b) => clamp01((t - a) / (b - a));
const BONES = ['Torso', 'Head', 'LeftArm', 'RightArm', 'LeftLeg', 'RightLeg'];
const ROOT = ['x', 'y', 'z', 'rotY'];
const W = STORY.WORLD, BT = STORY.BEATS, LN = STORY.LINES;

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

const TOWNS = [W.town, W.cityB, W.cityC, W.townD, W.townE];
const FLAT = [...TOWNS.map(c => [c.dome, 84]), [W.palace.pos, 205]];
function terrainHeight(x, z) {
  let m = 1;
  for (const [c, r] of FLAT) m = Math.min(m, clamp01((Math.hypot(x - c[0], z - c[2]) - r) / 90));
  m = Math.min(m, clamp01((distToRoads(x, z, STORY.ROADS) - 10) / 70));
  m = m * m * (3 - 2 * m);
  const hills = fbm(x / 260, z / 260) * 46 - 14 + fbm(x / 55, z / 55) * 5;
  const far = Math.hypot(x - 30, z - 500);
  const mountains = clamp01((far - 1300) / 500) ** 1.5 * (fbm(x / 300 + 9, z / 300) * 520);
  return -0.25 + m * (Math.max(0, hills) + mountains);
}
function isClear(x, z, margin) {
  for (const [c, r] of FLAT) if (Math.hypot(x - c[0], z - c[2]) < r - 20 + margin) return false;
  if (Math.hypot(x - W.hill[0], z - W.hill[2]) < 24 + margin) return false;
  return true;
}

export async function createFilm({ glCanvas, outCanvas, width, height, onProgress = () => {} }) {
  const renderer = new THREE.WebGLRenderer({ canvas: glCanvas, antialias: false, preserveDrawingBuffer: true, powerPreference: 'high-performance' });
  renderer.setPixelRatio(1);
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.0;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(44, width / height, 0.1, 7000);

  const sky = new THREE.Mesh(new THREE.SphereGeometry(6000, 48, 24), new THREE.ShaderMaterial({
    side: THREE.BackSide, depthWrite: false, fog: false,
    uniforms: { top: { value: new THREE.Color('#1d1438') }, mid: { value: new THREE.Color('#6a45a0') }, low: { value: new THREE.Color('#f09aa8') }, cloud: { value: new THREE.Color(0.98, 0.7, 0.8) }, stars: { value: 0.8 } },
    vertexShader: 'varying vec3 vp; void main(){ vp = normalize(position); gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.); }',
    fragmentShader: `uniform vec3 top, mid, low, cloud; uniform float stars; varying vec3 vp;
      float h(vec2 p){ return fract(sin(dot(p, vec2(127.1,311.7)))*43758.5453); }
      float n(vec2 p){ vec2 i=floor(p), f=fract(p); f=f*f*(3.-2.*f); return mix(mix(h(i),h(i+vec2(1,0)),f.x), mix(h(i+vec2(0,1)),h(i+vec2(1,1)),f.x), f.y); }
      void main(){ float y = vp.y;
        vec3 c = y < 0.14 ? mix(low, mid, smoothstep(-0.05, 0.14, y)) : mix(mid, top, smoothstep(0.14, 0.65, y));
        vec2 q = vp.xz / max(0.12, vp.y + 0.25) * 1.4;
        float cl = n(q) * 0.55 + n(q * 2.3) * 0.3 + n(q * 5.1) * 0.15;
        c = mix(c, cloud, smoothstep(0.52, 0.8, cl) * smoothstep(0.03, 0.3, y) * 0.45);
        c += step(0.997, h(floor(vp.xz / max(0.2, vp.y) * 220.0))) * smoothstep(0.35, 0.8, y) * stars;
        gl_FragColor = vec4(c, 1.); }`,
  }));
  scene.add(sky);
  scene.fog = new THREE.Fog('#8a64a8', 120, 2900);

  const pmrem = new THREE.PMREMGenerator(renderer);
  scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
  scene.environmentIntensity = 0.25;
  const hemi = new THREE.HemisphereLight('#9a7ad8', '#4a3a40', 0.85); scene.add(hemi);
  const sun = new THREE.DirectionalLight('#ffb48c', 2.4);
  sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048); sun.shadow.bias = -0.0004; sun.shadow.normalBias = 0.04;
  scene.add(sun, sun.target);
  const rim = new THREE.DirectionalLight('#b9a2ff', 1.2); rim.position.set(9, 9, -14); scene.add(rim);
  const fill = new THREE.DirectionalLight('#ffe0f0', 0.35); fill.position.set(4, 5, 18); scene.add(fill);
  for (const [x, y, z, c, i, d] of [[-2.5, 4.2, -5.6, '#ffb05a', 16, 14], [-10.5, 10.3, -7.2, '#ffd08a', 45, 22], [-17, 4, -8.2, '#ffb05a', 14, 12], [17, 4, -8.2, '#ffb05a', 14, 12]]) {
    const p = new THREE.PointLight(c, i, d, 2); p.position.set(x, y, z); scene.add(p);
  }

  // --- assets ---
  const loader = new GLTFLoader();
  const files = ['street', 'palace', 'baker', 'kid', 'hero', 'emperor2', 'mask', 'guard', 'throne', 'cart', 'mom'];
  const loaded = {}; let done = 0; const total = files.length + 1;
  const texP = loadTextureSets(Object.keys(KINDS), renderer.capabilities.getMaxAnisotropy()).then(t => { onProgress(++done / total); return t; });
  await Promise.all(files.map(f => new Promise((res, rej) => loader.load(`./${f}.json`, g => { loaded[f] = g; onProgress(++done / total); res(); }, undefined, rej))));
  const TEX = await texP;
  const clockTex = clockTexture(11, 58); clockTex.flipY = false;

  const glowMats = [];
  function dress(m, face) {
    const name = m.name || '', kind = name.split('_')[0], tk = kindFor(name);
    if (tk) { const t = TEX[tk]; m.map = t.map; m.normalMap = t.normalMap; m.roughnessMap = t.roughnessMap; m.normalScale.setScalar(KINDS[tk].normal); m.roughness = 1; m.metalness = 0; if (KINDS[tk].colored) m.color.set('#ffffff'); }
    if (kind === 'skin') { m.roughness = 0.6; m.metalness = 0; }
    if (kind === 'hair') { m.roughness = 0.4; m.metalness = 0; }
    if (kind === 'metal') { m.metalness = name.includes('gold') || name.includes('silver') ? 1 : name.includes('matte') ? 0.5 : 0.85; m.roughness = name.includes('gold') ? 0.3 : name.includes('matte') ? 0.55 : 0.32; }
    if (kind === 'glow') {
      m.emissive.copy(m.color);
      m.emissiveIntensity = name.includes('lamp') ? 2.2 : name.includes('dim') ? 0.35 : name.includes('shop') ? 0.3 : name.includes('fire') ? 4
        : name.includes('purple') ? 3.5 : name.includes('cyan') ? 4 : name.includes('red') ? 2.5 : 0.75;
      if (name.includes('cyan')) glowMats.push(m);
    }
    if (kind === 'glass') { m.transparent = true; m.opacity = 0.16; m.roughness = 0.05; m.depthWrite = false; m.metalness = 0; }
    if (name === 'clock_face') { m.map = clockTex; m.color.set('#ffffff'); }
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
      const n = o.material.name;
      o.castShadow = !n.startsWith('glass') && n !== 'face'; o.receiveShadow = true;
      o.frustumCulled = !o.isSkinnedMesh;
    });
  }

  // towns (street clones), palace, throne hall, cart
  const street = loaded.street.scene; prep(street);
  for (const c of TOWNS) { const s = c === W.town ? street : street.clone(); s.position.set(...c.pos); s.rotation.y = c.rotY; scene.add(s); }
  const palace = loaded.palace.scene; prep(palace);
  palace.position.set(...W.palace.pos); palace.rotation.y = W.palace.rotY; palace.scale.setScalar(W.palace.scale); scene.add(palace);
  const hall = loaded.throne.scene; prep(hall); hall.position.set(...W.hall); scene.add(hall);
  const doorL = hall.getObjectByName('DoorL'), doorR = hall.getObjectByName('DoorR');
  const hallWins = []; hall.traverse(o => { if (o.isMesh && o.material.name === 'glow_purple' && !hallWins.includes(o.material)) hallWins.push(o.material); });
  const breadT = []; street.traverse(o => { if (o.isMesh && o.material.name.startsWith('bread')) breadT.push(o); });
  const hallLights = [];
  for (const [x, z, c, i] of [[-6.5, -40, '#ff9a3a', 60], [6.5, -40, '#ff9a3a', 60], [-5.5, -24, '#ff9a3a', 30], [5.5, -24, '#ff9a3a', 30], [-5.5, 0, '#ff9a3a', 30], [5.5, 0, '#ff9a3a', 30], [0, 30, '#b04dff', 40], [0, -10, '#b04dff', 25]]) {
    const p = new THREE.PointLight(c, i, 30, 2); p.position.set(W.hall[0] + x, 5, W.hall[2] + z); scene.add(p); hallLights.push(p);
  }
  const cart = loaded.cart.scene; prep(cart); scene.add(cart);

  // landscape
  buildScenery({ scene, height: terrainHeight, roads: STORY.ROADS, clear: isClear, focus: STORY.FOCUS, tex: TEX });

  // posters on the town walls
  const posterTex = (() => {
    const c = document.createElement('canvas'); c.width = 512; c.height = 720; const g = c.getContext('2d');
    g.fillStyle = '#2a1238'; g.fillRect(0, 0, 512, 720); g.strokeStyle = '#d9ab45'; g.lineWidth = 14; g.strokeRect(20, 20, 472, 680);
    g.fillStyle = '#16141c'; g.beginPath(); g.ellipse(256, 300, 150, 175, 0, 0, 7); g.fill();
    g.fillStyle = '#ff2a2a'; for (const s of [-1, 1]) { g.save(); g.translate(256 + s * 62, 270); g.rotate(-s * 0.3); g.fillRect(-48, -10, 96, 22); g.restore(); }
    g.fillStyle = '#d9ab45'; g.fillRect(250, 300, 12, 90); for (let k = -1; k <= 1; k++) g.fillRect(250 + k * 26, 420, 10, 40);
    g.textAlign = 'center'; g.font = '800 54px Georgia, serif'; g.fillStyle = '#f2e6c8'; g.fillText('THE EMPEROR', 256, 560); g.fillText('PROTECTS', 256, 625);
    const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t;
  })();
  const posters = new THREE.Group();
  const posterMat = new THREE.MeshStandardMaterial({ map: posterTex, roughness: 0.8, emissiveMap: posterTex, emissive: '#ff2030', emissiveIntensity: 0 });
  for (const [x, y, z] of [[13.2, 5.4, -9.55], [-14.5, 5.0, -9.55], [20.8, 5.2, -9.55], [-20, 9, -9.55]]) {
    const p = new THREE.Mesh(new THREE.PlaneGeometry(2.6, 3.65), posterMat);
    p.position.set(x, y, z); p.receiveShadow = true; posters.add(p);
  }
  scene.add(posters);

  // domes: the towns he freed in part 1 (T, D, E) are open; B and C are still sealed; the palace dome has its door
  const domes = {};
  domes.P = makeDome({ radius: W.palace.r, tint: '#2a0a36', rim: '#ff3d6e', opacity: 0.1 }); domes.P.position.set(...W.palace.dome); scene.add(domes.P);
  domes.P.material.uniforms.door.value.set(7.5, 10, 0); domes.P.material.uniforms.impact.value.set(60, 4.1, 1245);
  const HALL = (x, y, z) => [W.hall[0] + x, W.hall[1] + y, W.hall[2] + z];
  domes.R = makeDome({ radius: 10, tint: '#2a0a36', rim: '#ff3d6e', opacity: 0.08 }); domes.R.position.set(...HALL(0, 0, -40)); scene.add(domes.R);   // around the throne
  domes.G = makeDome({ radius: W.gold.r, tint: '#5a3a08', rim: '#ffc23a', opacity: 0.03 }); domes.G.position.set(...W.gold.c); domes.G.material.uniforms.radius.value = 300; scene.add(domes.G);
  domes.S = makeDome({ radius: 20, tint: '#3a0a20', rim: '#ff3d6e', opacity: 0.07 }); domes.S.position.set(...HALL(0, 0, -30)); scene.add(domes.S);   // the hall seals itself
  const trap = makeDome({ radius: 6.2, opacity: 0.12 }); scene.add(trap);
  const shards = { X: makeShards(6.2) }; shards.X.material.uniforms.speed.value = 16; scene.add(shards.X);
  const fxLight = new THREE.PointLight('#8fe6ff', 0, 40, 2); scene.add(fxLight);
  const redLight = new THREE.PointLight('#ff2a3a', 0, 40, 2); redLight.position.set(11, 6, -4); scene.add(redLight);

  // Mom's room (a small cottage interior, far from everything)
  const texMat = (kind, color, w, h) => {
    const t = TEX[kind], m = new THREE.MeshStandardMaterial({ color, roughness: 1 });
    for (const k of ['map', 'normalMap', 'roughnessMap']) { const c = t[k].clone(); c.wrapS = c.wrapT = THREE.RepeatWrapping; c.repeat.set(w / KINDS[kind].tile, h / KINDS[kind].tile); c.needsUpdate = true; m[k] = c; }
    m.normalScale.setScalar(KINDS[kind].normal); return m;
  };
  const room = new THREE.Group(); room.position.set(...W.room); scene.add(room);
  const rbox = (w, h, d, m, x, y, z) => { const o = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), m); o.position.set(x, y, z); o.castShadow = o.receiveShadow = true; room.add(o); return o; };
  rbox(18, 0.4, 16, texMat('wood', '#8a5a36', 18, 16), 0, -0.2, -1);
  const wallM = texMat('plaster', '#e8d6b8', 18, 12);
  rbox(18, 12, 0.6, wallM, 0, 6, -7);
  rbox(0.6, 12, 16, wallM, -8.5, 6, -1); rbox(0.6, 12, 16, wallM, 8.5, 6, -1);
  rbox(18, 0.5, 16, texMat('wood', '#5a3a24', 18, 16), 0, 12, -1);
  for (const x of [-5, 0, 5]) rbox(0.6, 0.6, 16, texMat('wood', '#4a2e1c', 1, 16), x, 11.6, -1);       // beams
  rbox(3.2, 6.6, 0.4, texMat('wood', '#6a4026', 3, 7), 4.4, 3.3, -6.6);                                 // door
  rbox(0.5, 0.5, 0.3, new THREE.MeshStandardMaterial({ color: '#d9ab45', metalness: 1, roughness: 0.3 }), 5.6, 3.3, -6.3);
  rbox(4.2, 0.3, 2.4, texMat('wood', '#7a4a2a', 4, 2.4), -2.4, 2.6, -3.6);                              // table
  for (const [x, z] of [[-4.2, -4.6], [-0.6, -4.6], [-4.2, -2.6], [-0.6, -2.6]]) rbox(0.3, 2.5, 0.3, texMat('wood', '#5a3a24', 0.3, 2.5), x, 1.25, z);
  rbox(0.2, 0.7, 0.2, new THREE.MeshStandardMaterial({ color: '#f4ecd8', roughness: 0.7 }), -2.4, 3.1, -3.6);   // candle
  const flame = new THREE.Mesh(new THREE.SphereGeometry(0.11, 10, 8), new THREE.MeshBasicMaterial({ color: new THREE.Color('#ffb347').multiplyScalar(6) }));
  flame.scale.set(1, 1.8, 1); flame.position.set(-2.4, 3.6, -3.6); room.add(flame);
  const candle = new THREE.PointLight('#ffa24a', 40, 22, 1.6); candle.position.set(-2.4, 4.2, -3.4); room.add(candle);
  const win = rbox(0.2, 3.2, 3.2, new THREE.MeshStandardMaterial({ color: '#2a3a7a', emissive: '#3a4aa8', emissiveIntensity: 0.8 }), -8.15, 6.5, -2);   // night window
  rbox(0.3, 0.3, 3.6, texMat('wood', '#5a3a24', 3.6, 0.3), -8.1, 4.8, -2); rbox(0.3, 3.6, 0.3, texMat('wood', '#5a3a24', 0.3, 3.6), -8.1, 6.5, -2);
  rbox(0.8, 0.25, 4.5, texMat('wood', '#6a4026', 4.5, 0.8), 7.8, 6, -1.5);                              // shelf + jars
  for (let k = 0; k < 5; k++) { const j = new THREE.Mesh(new THREE.CylinderGeometry(0.28, 0.28, 0.7 + (k % 2) * 0.3, 14), new THREE.MeshStandardMaterial({ color: ['#c77dff', '#d9ab45', '#7fe9ff', '#e8d6b8', '#a04000'][k], roughness: 0.3, transparent: true, opacity: 0.85 })); j.position.set(7.8, 6.5 + (k % 2) * 0.15, -3.3 + k * 0.9); room.add(j); }
  const roomFill = new THREE.PointLight('#ffcf9a', 12, 26, 1.5); roomFill.position.set(0, 9, 6); room.add(roomFill);
  room.traverse(o => { if (o.isLight) o.userData.room = true; });

  // the darkness on the edge of the world: a towering storm wall with lightning inside
  const storm = new THREE.Mesh(new THREE.PlaneGeometry(W.storm.w, W.storm.h, 1, 1), new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, fog: false, uniforms: { time: { value: 0 }, flash: { value: 0 } },
    vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.); }',
    fragmentShader: `uniform float time, flash; varying vec2 vUv;
      float h(vec2 p){ return fract(sin(dot(p, vec2(127.1,311.7)))*43758.5453); }
      float n(vec2 p){ vec2 i=floor(p), f=fract(p); f=f*f*(3.-2.*f); return mix(mix(h(i),h(i+vec2(1,0)),f.x), mix(h(i+vec2(0,1)),h(i+vec2(1,1)),f.x), f.y); }
      float fb(vec2 p){ float v=0., a=.5; for(int i=0;i<5;i++){ v+=a*n(p); p*=2.03; a*=.5; } return v; }
      void main(){
        vec2 p = vUv * vec2(9., 3.);
        float top = 0.62 + 0.25 * fb(vec2(vUv.x * 7. + time * 0.05, 1.3)) + 0.08 * sin(vUv.x * 23. + time * 0.4);
        float body = fb(p + vec2(time * 0.04, -time * 0.07));
        float a = (1.0 - smoothstep(top - 0.08, top, vUv.y)) * smoothstep(0.0, 0.08, vUv.x) * (1.0 - smoothstep(0.92, 1.0, vUv.x));
        vec3 c = mix(vec3(0.002, 0.001, 0.004), vec3(0.018, 0.008, 0.03), body * body);
        float edge = smoothstep(top - 0.22, top, vUv.y) * a;
        c += vec3(0.25, 0.06, 0.35) * edge * 0.5;
        float bolt = flash * smoothstep(0.55, 0.9, fb(p * 1.7 + 11.)) * (0.6 + 0.4 * sin(vUv.x * 40.));
        c += vec3(0.75, 0.55, 1.0) * bolt * 2.2 + vec3(0.12, 0.05, 0.18) * flash * body;
        gl_FragColor = vec4(c, a * 0.97); }`,
  }));
  storm.rotation.y = Math.PI; storm.userData.fx = true; scene.add(storm);

  // stones thrown by the crowd, the baby bundle in the flashback
  const stones = new THREE.InstancedMesh(new THREE.DodecahedronGeometry(0.28, 0), new THREE.MeshStandardMaterial({ color: '#7d7468', roughness: 0.9 }), 30);
  stones.castShadow = true; scene.add(stones);
  const bundle = new THREE.Mesh(new THREE.SphereGeometry(0.55, 20, 14), new THREE.MeshStandardMaterial({ color: '#efe4cf', roughness: 0.9 }));
  bundle.scale.set(1.25, 0.8, 0.85); bundle.castShadow = true; scene.add(bundle);

  const cc = new THREE.Color();
  const shirts0 = ['#c0392b', '#2e86c1', '#d68910', '#7d3c98', '#229954', '#a04000', '#1abc9c', '#e84393', '#5d6d7e', '#f4d03f', '#3a4f7a', '#8e44ad'];
  const skins0 = ['#f0c8a0', '#c68e63', '#8d5a3b', '#f5d6b8', '#a86b45'];
  // the fleeing throng: thousands of small blocky people streaming down the road
  const THN = 900;
  const thBody = new THREE.InstancedMesh(new THREE.BoxGeometry(1.6, 2.6, 0.9), new THREE.MeshStandardMaterial({ roughness: 0.8 }), THN);
  const thHead = new THREE.InstancedMesh(new THREE.SphereGeometry(0.62, 12, 8), new THREE.MeshStandardMaterial({ roughness: 0.6 }), THN);
  const thLegs = new THREE.InstancedMesh(new THREE.BoxGeometry(1.5, 1.6, 0.8), new THREE.MeshStandardMaterial({ color: '#3a4458', roughness: 0.9 }), THN);
  const thSeed = [];
  for (let i = 0; i < THN; i++) {
    thBody.setColorAt(i, cc.set(shirts0[i % shirts0.length])); thHead.setColorAt(i, cc.set(skins0[i % skins0.length]));
    thSeed.push([Math.random(), (Math.random() - 0.5) * 2, Math.random() * 10, 3.6 + Math.random() * 1.6]);
  }
  const throng = new THREE.Group(); throng.add(thBody, thHead, thLegs); thBody.castShadow = thHead.castShadow = true; scene.add(throng);
  const roadAt = u => {      // point along the road from (40,840) to (60,1250) at u in [0,1]
    const pts = [[40, 840], [55, 1100], [60, 1250]], d = u * 2, k = Math.min(1, Math.floor(d)), f = d - k;
    return [pts[k][0] + (pts[k + 1][0] - pts[k][0]) * f, pts[k][1] + (pts[k + 1][1] - pts[k][1]) * f];
  };
  function updateThrong(t) {
    const m4 = new THREE.Matrix4(), qq = new THREE.Quaternion().setFromAxisAngle(up, Math.PI);
    for (let i = 0; i < THN; i++) {
      const [u0, lat, ph, sp] = thSeed[i];
      const u = ((u0 - t * sp / 410) % 1 + 1) % 1, [x0, z0] = roadAt(u);
      if (z0 < 1000) { m4.makeScale(0, 0, 0); thBody.setMatrixAt(i, m4); thHead.setMatrixAt(i, m4); thLegs.setMatrixAt(i, m4); continue; }
      const x = x0 + lat * 13, z = z0, y = terrainHeight(x, z) + 0.25 + Math.abs(Math.sin(t * 7 + ph)) * 0.35;
      m4.compose(tmp.set(x, y + 2.9, z), qq, v.set(1, 1, 1)); thBody.setMatrixAt(i, m4);
      m4.compose(tmp.set(x, y + 4.8, z), qq, v.set(1, 1, 1)); thHead.setMatrixAt(i, m4);
      m4.compose(tmp.set(x, y + 0.8, z), qq, v.set(1, 1, 1)); thLegs.setMatrixAt(i, m4);
    }
    thBody.instanceMatrix.needsUpdate = thHead.instanceMatrix.needsUpdate = thLegs.instanceMatrix.needsUpdate = true;
  }

  // confetti
  const confetti = new THREE.InstancedMesh(new THREE.PlaneGeometry(0.22, 0.32), new THREE.MeshStandardMaterial({ side: THREE.DoubleSide, roughness: 0.6, emissive: '#222' }), 500);
  const confCols = ['#ffd23f', '#ff4a7d', '#7fe9ff', '#9cff6b', '#c77dff', '#ffffff'];
  for (let i = 0; i < 500; i++) confetti.setColorAt(i, cc.set(confCols[i % confCols.length]));
  confetti.userData.fx = true; confetti.visible = false; scene.add(confetti);

  // --- actors ---
  const actors = {};
  function addActor(key, src, faceOpts, tint) {
    const root = SkeletonUtils.clone(src), face = new Face(faceOpts);
    prep(root, face, tint); scene.add(root);
    if (key === 'baker' || key.startsWith('crowd')) root.traverse(o => { if (o.isMesh && o.material.name.startsWith('bread')) o.visible = false; });
    const bones = {}; root.traverse(o => { if (o.isBone) bones[o.name] = o; });
    const rest = {}; for (const [n, b] of Object.entries(bones)) rest[n] = { q: b.quaternion.clone(), p: b.position.clone() };
    actors[key] = { root, bones, rest, face };
    return actors[key];
  }
  addActor('baker', loaded.baker.scene, { moustache: true });
  addActor('kid', loaded.kid.scene, {});
  addActor('hero', loaded.hero.scene, {});
  addActor('emperor', loaded.emperor2.scene, { stubble: true });
  addActor('mom', loaded.mom.scene, { lashes: true });
  for (let i = 0; i < 4; i++) addActor('guard' + i, loaded.guard.scene, {});
  const shirts = ['#c0392b', '#2e86c1', '#d68910', '#7d3c98', '#229954', '#a04000', '#1abc9c', '#e84393', '#5d6d7e', '#f4d03f', '#3a4f7a', '#8e44ad'];
  const skins = ['#f0c8a0', '#c68e63', '#8d5a3b', '#f5d6b8', '#a86b45'];
  for (let i = 0; i < 16; i++) {
    const src = i % 2 ? loaded.kid.scene : loaded.baker.scene;
    addActor('crowd' + i, src, { moustache: i % 4 === 0 }, {
      knit_green: shirts[i % 12], knit_greendark: shirts[(i + 3) % 12], knit_navy: shirts[(i + 5) % 12], knit_navydark: shirts[(i + 7) % 12],
      knit_mustard: shirts[(i + 2) % 12], skin: skins[i % skins.length], denim_grey: i % 3 ? '#3a4458' : '#6d7583' });
  }
  const mask = loaded.mask.scene; prep(mask);
  actors.emperor.bones.Head.add(mask); mask.position.set(0, 0.62, 0);
  const platform = new THREE.Group();
  const pm = new THREE.Mesh(new THREE.CylinderGeometry(3.4, 2.4, 0.9, 32), new THREE.MeshStandardMaterial({ color: '#1b1922', metalness: 0.8, roughness: 0.35 }));
  pm.position.y = -0.45; pm.castShadow = true;
  const ring = new THREE.Mesh(new THREE.TorusGeometry(3.0, 0.14, 8, 48), new THREE.MeshBasicMaterial({ color: new THREE.Color('#b04dff').multiplyScalar(5) }));
  ring.rotation.x = Math.PI / 2; ring.position.y = -0.95; platform.add(pm, ring); scene.add(platform);
  const orbLight = new THREE.PointLight('#b04dff', 40, 30, 2); scene.add(orbLight);
  const handLight = new THREE.PointLight('#5ff3ff', 10, 12, 2); scene.add(handLight);
  const starTex = starTexture();
  const handGlow = new THREE.Sprite(new THREE.SpriteMaterial({ map: starTex, color: new THREE.Color(0.8, 2.6, 3), blending: THREE.AdditiveBlending, depthWrite: false, transparent: true }));
  handGlow.userData.fx = true; scene.add(handGlow);

  // --- post ---
  const target = new THREE.WebGLRenderTarget(width, height, { type: THREE.HalfFloatType, samples: 4 });
  const composer = new EffectComposer(renderer, target);
  composer.addPass(new RenderPass(scene, camera));
  const fxObjs = []; scene.traverse(o => { if (o.userData.fx) fxObjs.push(o); });
  const hideFx = pass => { const r = pass.render.bind(pass); pass.render = (...a) => { const v = fxObjs.map(o => o.visible); fxObjs.forEach(o => (o.visible = false)); r(...a); fxObjs.forEach((o, i) => (o.visible = v[i])); }; };
  const gtao = new GTAOPass(scene, camera, width, height);
  gtao.updateGtaoMaterial({ radius: 0.9, distanceExponent: 1.5, thickness: 1.5, scale: 1.2, samples: 16 });
  gtao.updatePdMaterial({ lumaPhi: 10, depthPhi: 2, normalPhi: 3, radius: 3, rings: 2, samples: 16 });
  gtao.blendIntensity = 0.9; hideFx(gtao); composer.addPass(gtao);
  const bokeh = new BokehPass(scene, camera, { focus: 14, aperture: 0.0008, maxblur: 0.0035 }); hideFx(bokeh); composer.addPass(bokeh);
  composer.addPass(new UnrealBloomPass(new THREE.Vector2(width, height), 0.38, 0.5, 1.0));
  composer.addPass(new OutputPass());
  const grade = new ShaderPass({
    uniforms: { tDiffuse: { value: null }, amount: { value: 0.45 }, aspect: { value: width / height }, texel: { value: new THREE.Vector2(1 / width, 1 / height) }, sharpen: { value: 0.45 }, flash: { value: 0 }, fade: { value: 0 }, sepia: { value: 0 }, grey: { value: 0 }, gold: { value: 0 } },
    vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.); }',
    fragmentShader: `uniform sampler2D tDiffuse; uniform float amount, aspect, sharpen, flash, fade, sepia, grey, gold; uniform vec2 texel; varying vec2 vUv;
      void main(){ vec4 c = texture2D(tDiffuse, vUv);
        vec3 blur = (texture2D(tDiffuse, vUv + vec2(texel.x, 0.)).rgb + texture2D(tDiffuse, vUv - vec2(texel.x, 0.)).rgb + texture2D(tDiffuse, vUv + vec2(0., texel.y)).rgb + texture2D(tDiffuse, vUv - vec2(0., texel.y)).rgb) * 0.25;
        c.rgb = clamp(c.rgb + (c.rgb - blur) * sharpen, 0., 1.);
        c.rgb = mix(c.rgb, c.rgb * c.rgb * (3. - 2. * c.rgb), 0.22);
        vec2 d = (vUv - 0.5) * vec2(aspect, 1.0) * 1.35;
        c.rgb *= mix(1.0 - amount, 1.0, smoothstep(0.95, 0.25, length(d)));
        c.rgb = mix(vec3(dot(c.rgb, vec3(0.299,0.587,0.114))), c.rgb, 1.1);
        float lum = dot(c.rgb, vec3(0.299,0.587,0.114)); c.rgb = mix(c.rgb, vec3(lum * 1.15, lum * 0.95, lum * 0.72), sepia);
        c.rgb = mix(c.rgb, vec3(dot(c.rgb, vec3(0.299,0.587,0.114)) * 0.9), grey);
        c.rgb = mix(c.rgb, vec3(1.0, 0.85, 0.5), flash * gold); c.rgb = mix(c.rgb, vec3(1.0), flash * (1. - gold)); c.rgb *= 1.0 - fade;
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

  const e = new THREE.Euler(), q = new THREE.Quaternion(), qy = new THREE.Quaternion(), v = new THREE.Vector3(), up = new THREE.Vector3(0, 1, 0);
  const look = new THREE.Vector3(), tmp = new THREE.Vector3(), tmp2 = new THREE.Vector3();

  function actorY(def) { return def.ground ? terrainHeight(def.pos[0], def.pos[2]) + 0.25 : def.pos[1]; }
  function poseActor(a, def, t) {
    const pose = samplePose(def.keys, t);
    if (def.walk) {
      const w0 = def.walk.from || 0, wt = Math.max(0, Math.min(t, def.walk.until) - w0);
      const moving = t < w0 ? 0 : t < def.walk.until ? 1 : clamp01(1 - (t - def.walk.until) * 3);
      pose.z += def.walk.speed * wt;
      const p = t * 7.5, s = Math.sin(p) * 0.7 * moving;
      pose.LeftLeg[0] -= s; pose.RightLeg[0] += s; pose.LeftArm[0] += s * 0.8; pose.RightArm[0] -= s * 0.8;
      pose.y += Math.abs(Math.cos(p)) * 0.12 * moving; pose.Torso[1] += Math.sin(p) * 0.05 * moving;
    }
    if (def.slide) pose.z += def.slide * t;
    def.extra?.(t, pose, def.idx || 0);
    const br = Math.sin(t * 2.4 + def.pos[0] + (def.idx || 0)) * 0.025;
    pose.Torso[0] += br * 0.4; pose.LeftArm[2] += br; pose.RightArm[2] -= br;
    for (const n of BONES) a.bones[n].quaternion.copy(a.rest[n].q).multiply(q.setFromEuler(e.set(...pose[n], 'YXZ')));
    const r = a.bones.Root;
    r.quaternion.copy(a.rest.Root.q).multiply(qy.setFromAxisAngle(up, pose.rotY));
    r.position.copy(a.rest.Root.p); r.position.x += pose.x; r.position.y += pose.y; r.position.z += pose.z;
    a.face.set(def.faces.reduce((f, [ft, n]) => (t >= ft ? n : f), def.faces[0][1]));
  }

  function camAt(shot, lt) {
    const ks = shot.cam, a = ks[0], b = ks[ks.length - 1];
    const k = ease.io(clamp01((lt - a.t) / Math.max(0.01, b.t - a.t)));
    const Lr = (x, y) => x.map((vv, j) => vv + (y[j] - vv) * k);
    let pos = Lr(a.pos, b.pos), lk = Lr(a.look, b.look);
    const relKey = a.rel || a.relLive;
    if (relKey) {
      const def = shot.actors[relKey], cy = Math.cos(def.rotY), sy = Math.sin(def.rotY);
      let ox = def.pos[0], oy = actorY(def), oz = def.pos[2];
      if (a.relLive) { actors[relKey].bones.Root.getWorldPosition(tmp2); ox = tmp2.x; oz = tmp2.z; }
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

  function glassState(d, t, { touch = null, crackFrom = null, crackTo = null, heal = null, shatter = null, impact = null, holeSpeed = 30, shardMesh = null, pulse = 0 }) {
    const u = d.material.uniforms;
    if (impact) u.impact.value.set(...impact);
    u.ripple.value = touch !== null && t > touch ? t - touch : 0;
    let cr = crackFrom !== null ? ramp(t, crackFrom, crackTo) : 0;
    if (heal) cr *= 1 - ramp(t, heal[0], heal[1]);
    u.crack.value = cr;
    u.hole.value = shatter !== null && t > shatter ? (t - shatter) * holeSpeed : 0;
    u.pulse.value = pulse;
    if (shardMesh) {
      shardMesh.visible = shatter !== null && t > shatter && t < shatter + 4.5;
      shardMesh.material.uniforms.t.value = t - (shatter ?? 0);
      if (impact) shardMesh.material.uniforms.impactLocal.value.set(impact[0] - shardMesh.position.x, impact[1] - shardMesh.position.y, impact[2] - shardMesh.position.z);
    }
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
    out.lineWidth = size * 0.2; out.strokeStyle = c.villain ? '#2a0016' : '#000'; out.strokeText(c.text, x, y);
    out.shadowColor = 'transparent'; out.fillStyle = c.color || (c.villain ? '#ffd6dc' : '#fff'); out.fillText(c.text, x, y);
    out.restore();
  }
  function drawCard(t) {
    const k = ramp(t, BT.card + 0.3, BT.card + 1.0);
    if (k <= 0) return;
    const Wd = outCanvas.width, size = Math.round(Wd * 0.085);
    out.save(); out.globalAlpha = k;
    out.font = `800 ${size}px Poppins, "Arial Black", sans-serif`; out.textAlign = 'center'; out.textBaseline = 'middle';
    out.shadowColor = 'rgba(255,190,60,0.8)'; out.shadowBlur = size * 0.5;
    out.fillStyle = '#ffd23f'; out.fillText('THE END', Wd / 2, outCanvas.height * 0.5);
    out.restore();
  }

  const L0 = i => LN[i].from, L1 = i => LN[i].to, PI = Math.PI;
  const HIT = STORY.T.HIT;
  const RED = new THREE.Color('#ff3d6e'), GOLD = new THREE.Color('#ffc23a'), RTINT = new THREE.Color('#2a0a36'), GTINT = new THREE.Color('#5a3a08');
  const HALL_ORANGE = new THREE.Color('#ff9a3a'), HALL_GOLD = new THREE.Color('#ffc878');
  // gold dome radius (fraction of W.gold.r) over time: it bursts out of the palace, sweeps over the towns and hills, then fills the kingdom
  const GK = [[BT.grow, 0.02], [L0(24) + 0.3, 0.1], [L0(24) + 1.0, 0.45], [L0(24) + 1.6, 0.66], [L0(24) + 2.5, 0.72], [L0(25) + 1.6, 1.0]];
  const gScale = t => { if (t <= GK[0][0]) return GK[0][1]; for (let k = 1; k < GK.length; k++) if (t < GK[k][0]) { const [a, va] = GK[k - 1], [b, vb] = GK[k]; return va + (vb - va) * ease.io((t - a) / (b - a)); } return 1; };
  function renderAt(t, { captions = true } = {}) {
    const shot = STORY.SHOTS.find(s => t >= s.from && t < s.to) || STORY.SHOTS[STORY.SHOTS.length - 1];
    const lt = t - shot.from;
    // actors
    for (const [key, a] of Object.entries(actors)) {
      const def = shot.actors[key];
      a.root.visible = !!def;
      if (!def) continue;
      a.root.position.set(def.pos[0], actorY(def), def.pos[2]); a.root.rotation.y = def.rotY; a.root.scale.setScalar(def.scale || 1);
      poseActor(a, def, lt);
    }
    const emp = shot.actors.emperor, hero = shot.actors.hero;
    platform.visible = false; orbLight.visible = !!emp; mask.visible = false;
    bundle.visible = false; stones.visible = false; trap.visible = false; shards.X.visible = false; domes.S.visible = false;
    scene.updateMatrixWorld(true);

    // phases of the story
    const dim = !!shot.dim, warm = !!shot.warm, hallShot = !!shot.hall;
    const goldK = ramp(t, BT.touch + 0.6, BT.gold);              // red -> gold in the hall
    if (emp) actors.emperor.bones.LeftArm.localToWorld(orbLight.position.set(0, -2.1, 0));
    orbLight.color.copy(RED).lerp(GOLD, goldK);
    orbLight.intensity = dim ? (shot.flicker ? 9 * (Math.sin(t * 23) > -0.2 ? 1 : 0.15) : 9) * (1 - goldK) + 50 * goldK : warm ? 12 : 30;

    // hero's glowing hand
    let glow = shot.glowBoost ?? 1;
    if (shot.glowRamp) { const [a, b, g0, g1] = shot.glowRamp; glow = g0 + (g1 - g0) * ease.io(ramp(lt, a, b)); }
    if (t > BT.touch && t < BT.gold + 0.5) glow *= 1.1 + 0.3 * ramp(t, BT.touch, BT.gold);
    handLight.visible = handGlow.visible = !!hero && glow > 0.01;
    glowMats.forEach(m => (m.emissiveIntensity = 4 * glow));
    if (hero) {
      actors.hero.bones.RightArm.localToWorld(handLight.position.set(0, -1.6, 0));
      handGlow.position.copy(handLight.position); handGlow.scale.setScalar(1.3 * glow * (1 + Math.sin(t * 9) * 0.1));
      handLight.intensity = 10 * glow;
    }

    // ---- glass ----
    // the palace dome: its glass door opens at the gate; it is swallowed by the gold dome
    domes.P.visible = t < BT.grow + 0.3;
    domes.P.material.uniforms.door.value.z = ease.out(ramp(t, BT.gate - 0.4, BT.gate + 0.5));
    // the last dome in the throne hall: weak red, then both hands, then gold, then it grows
    const R = domes.R, ru = R.material.uniforms;
    R.visible = t < BT.stop;
    ru.rim.value.copy(RED).lerp(GOLD, goldK); ru.tint.value.copy(RTINT).lerp(GTINT, goldK);
    const flick = shot.flicker ? (Math.sin(t * 23) > -0.2 ? 1 : 0.2) : 1;
    glassState(R, t, { touch: BT.touch, impact: [W.hall[0] + 0.3, 4.0, W.hall[2] - 30], pulse: (t < BT.touch ? 0.12 * flick : 0.3 + 0.9 * goldK) + 0.1 * Math.sin(t * 3) });
    const rs = 1 + 7 * ease.in(ramp(t, BT.grow - 0.2, BT.grow + 1.6));
    R.scale.setScalar(rs);
    // the gold dome over the kingdom
    domes.G.visible = !!shot.gold && t > BT.grow - 0.1;
    domes.G.scale.setScalar(gScale(t));
    const hitK = t > HIT ? Math.exp(-(t - HIT) * 2.2) : 0;
    domes.G.material.uniforms.pulse.value = (shot.goldPulse ?? 0.25) + 0.15 * Math.sin(t * 2) + 1.6 * hitK + (t < L0(25) ? 0.5 : 0);
    domes.G.material.uniforms.opacity.value = shot.morning ? 0.0 : 0.03;
    if (shot.morning) domes.G.material.uniforms.pulse.value = 0.35 + 0.1 * Math.sin(t * 2);
    fxLight.intensity = 0;
    if (hallShot && t > BT.touch - 0.1 && t < BT.stop) { fxLight.color.copy(RED).lerp(GOLD, goldK); fxLight.position.set(W.hall[0] + 0.3, 4.2, W.hall[2] - 29.6); fxLight.intensity = 5 + 18 * goldK; }
    else if (hallShot && dim) { fxLight.color.copy(RED); fxLight.position.set(W.hall[0], 4, W.hall[2] - 30.2); fxLight.intensity = 6 * flick; }

    // hall: doors open; dark at first, gold after the hands meet
    doorL.rotation.y = -1.6; doorR.rotation.y = 1.6;
    const hallGold = Math.max(goldK, warm ? 1 : 0);
    hallWins.forEach(m => { m.emissive.set('#ff2a48').lerp(GOLD, hallGold); m.emissiveIntensity = dim && hallGold < 1 ? 1.2 + 4 * hallGold : 3.5; });
    hallLights.forEach(l => { l.visible = hallShot; l.color.copy(HALL_ORANGE).lerp(HALL_GOLD, hallGold); });
    hallLights.forEach((l, k) => (l.intensity = [60, 60, 30, 30, 30, 30, 40, 25][k] * (dim ? 0.18 + 1.2 * goldK : warm ? 1.25 : 1)));
    room.traverse(o => { if (o.isLight) o.visible = !!shot.room; });
    candle.intensity = 40 * (0.9 + 0.1 * Math.sin(t * 13) * Math.sin(t * 7.3));

    // sky and light
    const night = !!shot.night, gloom = !!shot.gloom, morning = !!shot.morning;
    sun.intensity = hallShot || shot.room ? 0.0 : night ? 0.3 : gloom ? 1.1 : morning ? 2.8 : 2.4;
    sun.color.set(night ? '#8fa2ff' : gloom ? '#ff8a6a' : morning ? '#ffe2b8' : '#ffb48c');
    hemi.intensity = hallShot ? (dim ? 0.12 + 0.3 * goldK : 0.4) : shot.room ? 0.2 : night ? 0.28 : gloom ? 0.5 : morning ? 1.0 : 0.85;
    rim.intensity = hallShot ? 0.25 : shot.room ? 0.1 : 1.2;
    const sk = sky.material.uniforms;
    if (night) { sk.top.value.set('#05040f'); sk.mid.value.set('#17123a'); sk.low.value.set('#3a2a5e'); sk.cloud.value.set('#2a2450'); sk.stars.value = 1.6; scene.fog.color.set('#1c1634'); }
    else if (gloom) { sk.top.value.set('#0e0a1c'); sk.mid.value.set('#3a2450'); sk.low.value.set('#8a4a5a'); sk.cloud.value.set('#4a3050'); sk.stars.value = 0.5; scene.fog.color.set('#4a3450'); }
    else if (morning) { sk.top.value.set('#2a5aa8'); sk.mid.value.set('#7fb0e8'); sk.low.value.set('#ffd6a8'); sk.cloud.value.set('#ffffff'); sk.stars.value = 0; scene.fog.color.set('#b8c8e0'); }
    else { sk.top.value.set('#1d1438'); sk.mid.value.set('#6a45a0'); sk.low.value.set('#f09aa8'); sk.cloud.value.set('#fab3cc'); sk.stars.value = 0.8; scene.fog.color.set('#8a64a8'); }
    renderer.toneMappingExposure = night ? 0.72 : gloom ? 0.85 : 1.0; scene.environmentIntensity = night ? 0.12 : morning ? 0.35 : 0.25;
    scene.fog.near = hallShot || shot.room ? 400 : 120;
    scene.fog.far = shot.farFog ? 12000 : 2900; if (shot.farFog) scene.fog.near = 1500;

    // the darkness: far away, rolling in over the hills, then it hits the gold wall and stops
    storm.visible = !!shot.storm;
    const sw = W.storm;
    let sz = t < BT.dark ? sw.far : t < L0(8) ? sw.far + (sw.mid - sw.far) * ease.io(ramp(t, BT.dark, L1(5))) : t < L0(26) ? sw.mid + (sw.near - sw.mid) * ramp(t, L0(8), BT.gate) : sw.near + (sw.stop - sw.near) * ease.in(ramp(t, L0(26) + 2.3, HIT));
    storm.position.set(sw.x, sw.h / 2 - 140, sz);
    storm.material.uniforms.time.value = t;
    const bolts = [BT.dark, BT.dark + 0.5, L0(3) + 3.2, L0(4) + 1.0, L0(10) + 3.0, HIT, HIT + 0.35, HIT + 0.9];
    const bf = bolts.reduce((m, b) => Math.max(m, t > b && t < b + 0.45 ? (1 - (t - b) / 0.45) * (Math.sin((t - b) * 60) > -0.2 ? 1 : 0.3) : 0), 0);
    storm.material.uniforms.flash.value = bf + 0.4 * Math.max(0, Math.sin(t * 2.3) * Math.sin(t * 7.1) * Math.sin(t * 13.7) - 0.15);

    // the throng, the posters, the cart
    throng.visible = !!shot.throng;
    if (throng.visible) updateThrong(t);
    posterMat.emissiveIntensity = 0;
    posters.visible = t < L0(33) + 2.1 + 1.6;
    posters.children.forEach((pp, k) => { pp.rotation.set(0, 0, 0); pp.position.y = [5.4, 5.0, 5.2, 9][k]; });
    if (shot.posterFall) { const u = ease.in(ramp(lt, 0.45, 1.3)); const pp = posters.children[0]; pp.rotation.x = u * 1.2; pp.rotation.z = u * 0.4; pp.position.y = 5.4 - u * 5.0; }
    cart.visible = !!shot.cart;
    if (shot.cart) { const c = shot.cart; cart.position.set(c.from[0], c.from[1] + Math.sin(t * 3) * 0.12, c.from[2] - c.speed * Math.min(lt, 2.4)); cart.rotation.y = 0; }

    // camera
    const cam = camAt(shot, lt);
    camera.position.set(...cam.pos); look.set(...cam.look); camera.lookAt(look);
    camera.fov = cam.fov; camera.updateProjectionMatrix();
    const focusActor = hero ? actors.hero : emp ? actors.emperor : Object.keys(shot.actors).length ? actors[Object.keys(shot.actors)[0]] : null;
    if (focusActor) focusActor.bones.Head.getWorldPosition(tmp); else tmp.copy(look);
    bokeh.enabled = shot.aperture !== 0;
    bokeh.uniforms.focus.value = camera.position.distanceTo(tmp);
    bokeh.uniforms.aperture.value = shot.aperture ?? 0.0008;
    const span = shot.wide ? 80 : 26;
    const fc = shot.wide ? v.set(0, 0, -8) : tmp.clone();
    sun.target.position.copy(fc); sun.position.copy(fc).add(tmp2.set(-30, 40, shot.morning ? -34 : 34));
    Object.assign(sun.shadow.camera, { left: -span, right: span, top: span, bottom: -span, near: 1, far: 180 });
    sun.shadow.camera.updateProjectionMatrix();

    const flashes = [[BT.dark, 0.35, 0], [BT.gold, 0.6, 1], [BT.grow, 0.5, 1], [HIT, 0.7, 0]];
    const fl = flashes.find(([x, , d]) => t > x && t < x + d * 0 + 0.3);
    grade.uniforms.flash.value = fl ? fl[1] * (1 - (t - fl[0]) / 0.3) : 0;
    grade.uniforms.gold.value = fl ? fl[2] : 0;
    grade.uniforms.grey.value = shot.grey ? 0.85 * ease.io(ramp(lt, shot.grey[0], shot.grey[1])) : 0;
    grade.uniforms.fade.value = ramp(t, BT.card, BT.card + 0.6) * 0.75;
    grade.uniforms.sepia.value = 0;

    composer.render();
    out.drawImage(glCanvas, 0, 0, outCanvas.width, outCanvas.height);
    if (captions) drawCaption(t);
    drawCard(t);
  }

  return { renderAt, setSize, duration: STORY.DURATION, renderer };
}
