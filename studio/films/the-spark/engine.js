// Renderer for the 2-minute "The Domes": world, actors, glass effects, lighting, post, captions.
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
  out: t => 1 - (1 - t) ** 3, in: t => t * t * t,
  back: t => { const c = 1.9, d = c + 1; return 1 + d * (t - 1) ** 3 + c * (t - 1) ** 2; },
};
const clamp01 = x => Math.min(1, Math.max(0, x));
const ramp = (t, a, b) => clamp01((t - a) / (b - a));
const BONES = ['Torso', 'Head', 'LeftArm', 'RightArm', 'LeftLeg', 'RightLeg'];
const ROOT = ['x', 'y', 'z', 'rotY'];
const W = STORY.WORLD, LN = STORY.LINES;
// beats/lines a film doesn't use resolve to 'never', so shorter films can reuse this engine
const BT = new Proxy(STORY.BEATS, { get: (o, k) => (k in o ? o[k] : 1e9) });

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
  if (Math.abs(z - W.wall.pos[2]) < 8 + margin && Math.abs(x - W.wall.pos[0]) < W.wall.w / 2 + 5) return false;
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
    uniforms: { top: { value: new THREE.Color('#1d1438') }, mid: { value: new THREE.Color('#6a45a0') }, low: { value: new THREE.Color('#f09aa8') } },
    vertexShader: 'varying vec3 vp; void main(){ vp = normalize(position); gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.); }',
    fragmentShader: `uniform vec3 top, mid, low; varying vec3 vp;
      float h(vec2 p){ return fract(sin(dot(p, vec2(127.1,311.7)))*43758.5453); }
      float n(vec2 p){ vec2 i=floor(p), f=fract(p); f=f*f*(3.-2.*f); return mix(mix(h(i),h(i+vec2(1,0)),f.x), mix(h(i+vec2(0,1)),h(i+vec2(1,1)),f.x), f.y); }
      void main(){ float y = vp.y;
        vec3 c = y < 0.14 ? mix(low, mid, smoothstep(-0.05, 0.14, y)) : mix(mid, top, smoothstep(0.14, 0.65, y));
        vec2 q = vp.xz / max(0.12, vp.y + 0.25) * 1.4;
        float cl = n(q) * 0.55 + n(q * 2.3) * 0.3 + n(q * 5.1) * 0.15;
        c = mix(c, vec3(0.98, 0.7, 0.8), smoothstep(0.52, 0.8, cl) * smoothstep(0.03, 0.3, y) * 0.45);
        c += step(0.997, h(floor(vp.xz / max(0.2, vp.y) * 220.0))) * smoothstep(0.35, 0.8, y) * 0.8;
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
  const files = ['street', 'palace', 'baker', 'kid', 'hero', 'emperor2', 'mask', 'guard', 'throne', 'cart'];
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
  for (const [x, y, z] of [[13.2, 5.4, -9.55], [-14.5, 5.0, -9.55], [20.8, 5.2, -9.55], [-20, 9, -9.55]]) {
    const p = new THREE.Mesh(new THREE.PlaneGeometry(2.6, 3.65), new THREE.MeshStandardMaterial({ map: posterTex, roughness: 0.8 }));
    p.position.set(x, y, z); p.receiveShadow = true; posters.add(p);
  }
  scene.add(posters);

  // domes, wall, trap bubble, shards
  const domes = {};
  for (const [k, c] of Object.entries({ T: W.town, B: W.cityB, C: W.cityC, D: W.townD, E: W.townE })) { domes[k] = makeDome({ radius: c.r }); domes[k].position.set(...c.dome); scene.add(domes[k]); }
  domes.P = makeDome({ radius: W.palace.r, tint: '#2a0a36', rim: '#ff3d6e', opacity: 0.1 }); domes.P.position.set(...W.palace.dome); scene.add(domes.P);
  const shards = {};
  for (const k of ['T', 'D', 'E']) { shards[k] = makeShards(60); shards[k].position.copy(domes[k].position); scene.add(shards[k]); }
  const wallGeo = new THREE.PlaneGeometry(W.wall.w, W.wall.h, 96, 60);
  const wall = makeDome({ geometry: wallGeo, opacity: 0.07 }); wall.position.set(W.wall.pos[0], W.wall.h / 2 - 2, W.wall.pos[2]); scene.add(wall);
  shards.W = makeShards(0, '#8fe6ff', new THREE.PlaneGeometry(W.wall.w, W.wall.h, 90, 56)); shards.W.position.copy(wall.position); shards.W.material.uniforms.push.value.set(0, 0, 1); scene.add(shards.W);
  const trap = makeDome({ radius: 6.2, opacity: 0.12 }); scene.add(trap);
  shards.X = makeShards(6.2); shards.X.material.uniforms.speed.value = 16; scene.add(shards.X);
  const shock = makeShockwave(); shock.position.set(W.cityB.dome[0], 0.4, W.cityB.dome[2]); scene.add(shock);
  const flashLight = new THREE.PointLight('#c77dff', 0, 260, 1.5); flashLight.position.set(W.cityB.dome[0], 30, W.cityB.dome[2]); scene.add(flashLight);
  const fxLight = new THREE.PointLight('#8fe6ff', 0, 40, 2); scene.add(fxLight);

  // confetti
  const confetti = new THREE.InstancedMesh(new THREE.PlaneGeometry(0.22, 0.32), new THREE.MeshStandardMaterial({ side: THREE.DoubleSide, roughness: 0.6, emissive: '#222' }), 500);
  const cc = new THREE.Color(); const confCols = ['#ffd23f', '#ff4a7d', '#7fe9ff', '#9cff6b', '#c77dff', '#ffffff'];
  for (let i = 0; i < 500; i++) confetti.setColorAt(i, cc.set(confCols[i % confCols.length]));
  confetti.userData.fx = true; scene.add(confetti);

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
  for (let i = 0; i < 4; i++) addActor('guard' + i, loaded.guard.scene, {});
  const shirts = ['#c0392b', '#2e86c1', '#d68910', '#7d3c98', '#229954', '#a04000', '#1abc9c', '#e84393', '#5d6d7e', '#f4d03f', '#3a4f7a', '#8e44ad'];
  const skins = ['#f0c8a0', '#c68e63', '#8d5a3b', '#f5d6b8', '#a86b45'];
  for (let i = 0; i < 12; i++) {
    const src = i % 2 ? loaded.kid.scene : loaded.baker.scene;
    addActor('crowd' + i, src, { moustache: i % 4 === 0 }, {
      knit_green: shirts[i], knit_greendark: shirts[(i + 3) % 12], knit_navy: shirts[(i + 5) % 12], knit_navydark: shirts[(i + 7) % 12],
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
    uniforms: { tDiffuse: { value: null }, amount: { value: 0.45 }, aspect: { value: width / height }, texel: { value: new THREE.Vector2(1 / width, 1 / height) }, sharpen: { value: 0.45 }, flash: { value: 0 }, fade: { value: 0 } },
    vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.); }',
    fragmentShader: `uniform sampler2D tDiffuse; uniform float amount, aspect, sharpen, flash, fade; uniform vec2 texel; varying vec2 vUv;
      void main(){ vec4 c = texture2D(tDiffuse, vUv);
        vec3 blur = (texture2D(tDiffuse, vUv + vec2(texel.x, 0.)).rgb + texture2D(tDiffuse, vUv - vec2(texel.x, 0.)).rgb + texture2D(tDiffuse, vUv + vec2(0., texel.y)).rgb + texture2D(tDiffuse, vUv - vec2(0., texel.y)).rgb) * 0.25;
        c.rgb = clamp(c.rgb + (c.rgb - blur) * sharpen, 0., 1.);
        c.rgb = mix(c.rgb, c.rgb * c.rgb * (3. - 2. * c.rgb), 0.22);
        vec2 d = (vUv - 0.5) * vec2(aspect, 1.0) * 1.35;
        c.rgb *= mix(1.0 - amount, 1.0, smoothstep(0.95, 0.25, length(d)));
        c.rgb = mix(vec3(dot(c.rgb, vec3(0.299,0.587,0.114))), c.rgb, 1.1);
        c.rgb = mix(c.rgb, vec3(1.0), flash); c.rgb *= 1.0 - fade;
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
      const wt = Math.min(t, def.walk.until), moving = t < def.walk.until ? 1 : clamp01(1 - (t - def.walk.until) * 3);
      pose.z += def.walk.speed * wt;
      const p = t * 7.5, s = Math.sin(p) * 0.7 * moving;
      pose.LeftLeg[0] -= s; pose.RightLeg[0] += s; pose.LeftArm[0] += s * 0.8; pose.RightArm[0] -= s * 0.8;
      pose.y += Math.abs(Math.cos(p)) * 0.12 * moving; pose.Torso[1] += Math.sin(p) * 0.05 * moving;
    }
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
    out.fillStyle = '#ff4a3d'; out.fillText('TO BE', Wd / 2, outCanvas.height * 0.46); out.fillText('CONTINUED…', Wd / 2, outCanvas.height * 0.46 + size * 1.15);
    out.restore();
  }

  const L0 = i => (LN[i] ? LN[i].from : 1e9);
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
    platform.visible = !!emp && !shot.hall; orbLight.visible = !!emp;
    if (emp) platform.position.set(...emp.pos);
    mask.visible = !!(emp && emp.mask);
    mask.position.set(0, 0.62, 0); mask.rotation.set(0, 0, 0);
    if (shot.maskOff) {   // the mask comes away with his hand, then he lowers it out of frame
      const u = ramp(lt, 0.65, 1.35);
      mask.position.set(0.7 * u, 0.62 - 1.6 * u * u, 1.4 * u); mask.rotation.set(-1.2 * u, 0.4 * u, 0);
      mask.visible = lt < 1.35;
    }
    scene.updateMatrixWorld(true);
    if (emp) actors.emperor.bones.RightArm.localToWorld(orbLight.position.set(0, -2.1, 0));

    // hero's glowing hand
    let glow = 1;
    if (t > L0(31) + 1.4 && t < BT.push + 0.6) glow = 0.0;
    if (t >= BT.push + 0.6 && t < BT.push + 2.5) glow = 2.2;
    if (shot.glowBoost) glow *= shot.glowBoost;
    if (shot.glowFlicker) glow *= 0.4 + 0.6 * (Math.sin(t * 37) > 0.2 ? 1 : 0.2);
    handLight.visible = handGlow.visible = !!hero && glow > 0.01;
    glowMats.forEach(m => (m.emissiveIntensity = 4 * glow));
    if (hero) {
      actors.hero.bones.RightArm.localToWorld(handLight.position.set(0, -1.6, 0));
      handGlow.position.copy(handLight.position); handGlow.scale.setScalar(1.3 * glow * (1 + Math.sin(t * 9) * 0.1));
      handLight.intensity = 10 * glow;
    }

    // ---- glass ----
    const sh = BT.shatter1;
    glassState(domes.T, t, { touch: BT.touch, crackFrom: BT.touch + 0.2, crackTo: sh - 0.1, shatter: sh, impact: [8.2, 4.1, 51.3], shardMesh: shards.T, pulse: t > BT.touch && t < sh ? 0.3 + 0.3 * Math.sin(t * 30) : 0 });
    domes.T.visible = !(t > sh + 6);
    const s4 = STORY.SHOTS.find(s => s.slam) || { from: 1e9 };
    let drop = 0;
    if (t >= s4.from && t < s4.from + 0.5) drop = 110 * (1 - ease.in(ramp(t, s4.from, s4.from + 0.5)));
    else if (t >= s4.from - 2.3 && t < s4.from) drop = 110;
    domes.B.position.y = W.cityB.dome[1] + drop;
    const since = t - (s4.from + 0.5);
    domes.B.material.uniforms.pulse.value = since > 0 && since < 1.5 ? (1 - since / 1.5) * 0.6 : 0;
    shock.visible = since > 0 && since < 1.4;
    if (shock.visible) { shock.scale.setScalar(W.cityB.r + since * 110); shock.material.opacity = 1 - since / 1.4; }
    flashLight.intensity = since > 0 && since < 0.8 ? (1 - since / 0.8) * 1500 : 0;
    const dHit = L0(19) + 0.45;
    glassState(domes.D, t, { touch: dHit - 0.05, shatter: dHit, impact: [-73, 4.1, 411.6], shardMesh: shards.D });
    domes.D.visible = t < dHit + 6;
    const eHit = BT.montage + 0.35;
    glassState(domes.E, t, { touch: eHit - 0.1, shatter: eHit, impact: [120, 4, 692], shardMesh: shards.E });
    domes.E.visible = t < eHit + 6;
    // the wall: crack, heal, then smashed
    const wImp = [40, 4.2, W.wall.pos[2]];
    glassState(wall, t, { touch: L0(25) + 0.4, crackFrom: L0(25) + 0.5, crackTo: L0(25) + 1.5, heal: [L0(25) + 1.7, L0(25) + 2.7], shatter: BT.wallHit, impact: wImp, holeSpeed: 90, shardMesh: shards.W });
    if (t > BT.wallHit - 0.05 && t < BT.wallHit) wall.material.uniforms.ripple.value = 0.01;
    wall.visible = t < BT.wallHit + 5;
    // the guards' bubble around the hero
    const trapOn = (STORY.BEATS.trap0 ?? L0(28)) + 0.45, heroTrap = [50, terrainHeight(50, 990) + 0.25, 990];
    trap.position.set(heroTrap[0], heroTrap[1] + 10 * (1 - ease.out(ramp(t, trapOn, trapOn + 0.25))), heroTrap[2]);
    trap.visible = t > trapOn && t < BT.trapBreak + 0.6;
    glassState(trap, t, { touch: BT.trapBreak - 0.05, shatter: BT.trapBreak, impact: [50, heroTrap[1] + 4, 994.6], holeSpeed: 20, shardMesh: shards.X });
    shards.X.position.set(heroTrap[0], heroTrap[1], heroTrap[2]);
    // the Emperor's own dome: burns, then opens a door
    const pImp = [60, 4.1, 1245];
    const burnOn = L0(31) + 0.45;
    glassState(domes.P, t, { touch: t > BT.push + 0.6 ? BT.push + 0.6 : burnOn, crackFrom: BT.push + 0.6, crackTo: BT.push + 1.3, impact: pImp,
      pulse: 0.25 + 0.2 * Math.sin(t * 2.2) + (t > burnOn && t < burnOn + 1.4 ? 1.2 * (1 - ramp(t, burnOn, burnOn + 1.4)) : 0) + (t > BT.push + 0.6 && t < BT.push + 2.2 ? 0.8 : 0) });
    domes.P.material.uniforms.door.value.set(7.5, 10, ease.out(ramp(t, BT.push + 1.2, BT.push + 2.2)));
    if (t > BT.push + 2.2) domes.P.material.uniforms.crack.value *= 1 - ramp(t, BT.push + 2.2, BT.push + 3.0);
    fxLight.intensity = 0;
    if (t > BT.touch && t < sh + 0.4) { fxLight.position.set(...[8.2, 4.1, 51]); fxLight.intensity = 30; }
    if (t > burnOn && t < burnOn + 1.4) { fxLight.color.set('#ff3d6e'); fxLight.position.set(...pImp); fxLight.intensity = 60 * (1 - ramp(t, burnOn, burnOn + 1.4)); } else fxLight.color.set('#8fe6ff');

    // hall doors, lights, sun
    const hallShot = !!shot.hall;
    const dOpen = shot.hallDoors ? ease.io(ramp(lt, 0.2, 2.0)) : (t > (STORY.SHOTS.find(s => s.hallDoors) || { from: 1e9 }).from ? 1 : 0);
    doorL.rotation.y = -dOpen * 1.6; doorR.rotation.y = dOpen * 1.6;
    hallLights.forEach(l => (l.visible = hallShot));
    sun.intensity = hallShot ? 0.0 : 2.4; hemi.intensity = hallShot ? 0.32 : 0.85; rim.intensity = hallShot ? 0.25 : 1.2;
    scene.fog.near = hallShot ? 400 : 120;

    // cart, posters, confetti
    cart.visible = !!shot.cart;
    if (shot.cart) { cart.position.set(W.cart[0], 1.2 + Math.sin(t * 3) * 0.15, W.cart[2] + 16 - lt * 3.2); cart.rotation.y = 0; }
    confetti.visible = !!shot.confetti;
    if (shot.confetti) {
      const m4 = new THREE.Matrix4(), qq = new THREE.Quaternion(), ee = new THREE.Euler();
      for (let i = 0; i < 500; i++) {
        const hx = Math.sin(i * 12.9898) * 43758.5453 % 1, hz = Math.sin(i * 78.233) * 12543.123 % 1, hy = Math.sin(i * 3.17) * 9341.1 % 1;
        const fall = ((lt * 2.2 + Math.abs(hy) * 14) % 14);
        tmp.set(120 + hx * 16, 16 - fall, 674 + hz * 12);
        ee.set(lt * 3 + i, lt * 2 + i * 0.5, 0); qq.setFromEuler(ee);
        m4.compose(tmp, qq, v.set(1, 1, 1)); confetti.setMatrixAt(i, m4);
      }
      confetti.instanceMatrix.needsUpdate = true;
    }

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
    sun.target.position.copy(fc); sun.position.copy(fc).add(tmp2.set(-30, 40, 34));
    Object.assign(sun.shadow.camera, { left: -span, right: span, top: span, bottom: -span, near: 1, far: 180 });
    sun.shadow.camera.updateProjectionMatrix();

    const flashT = [sh, BT.wallHit, s4.from + 0.5, BT.push + 1.2].find(x => t > x && t < x + 0.25);
    grade.uniforms.flash.value = flashT !== undefined ? 0.5 * (1 - (t - flashT) / 0.25) : (t > trapOn && t < trapOn + 0.15 ? 0.6 : 0);
    grade.uniforms.fade.value = ramp(t, BT.card, BT.card + 0.6) * 0.92;

    composer.render();
    out.drawImage(glCanvas, 0, 0, outCanvas.width, outCanvas.height);
    if (captions) drawCaption(t);
    drawCard(t);
  }

  return { renderAt, setSize, duration: STORY.DURATION, renderer };
}
