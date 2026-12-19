// Renderer for "Crystal Deep, part 1: The Warm Crystal". The world (world.js) and the props/effects (fx.js) are built
// once; renderAt(t) is deterministic: every effect is computed from t, never from the previous frame.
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
import { ease, clamp01, ramp, lerp, bump, v3, rnd, groundY, TUN, CANAL, BRIDGE } from './util.js';
const BRIDGE_W = BRIDGE.w;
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

export async function createFilm({ glCanvas, outCanvas, width, height, onProgress = () => {} }) {
  const renderer = new THREE.WebGLRenderer({ canvas: glCanvas, antialias: false, preserveDrawingBuffer: true, powerPreference: 'high-performance' });
  renderer.setPixelRatio(1);
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  const scene = new THREE.Scene();
  scene.background = new THREE.Color('#06040a');
  const camera = new THREE.PerspectiveCamera(44, width / height, 0.1, 3000);
  scene.fog = new THREE.Fog('#1b1530', 80, 900);

  const pmrem = new THREE.PMREMGenerator(renderer);
  scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
  const hemi = new THREE.HemisphereLight('#8a7ad8', '#2a1a34', 1.1); scene.add(hemi);
  const sky = new THREE.DirectionalLight('#c8b8ff', 1.6);          // the crystal sky's light from above
  sky.castShadow = true; sky.shadow.mapSize.set(2048, 2048); sky.shadow.bias = -0.0004; sky.shadow.normalBias = 0.05;
  scene.add(sky, sky.target);
  const skyDir = v3(0.25, 1, 0.35).normalize();
  const warm = new THREE.DirectionalLight('#ffb070', 0.5); warm.position.set(-30, 20, 40); scene.add(warm);

  // ---------------- assets ----------------
  const loader = new GLTFLoader();
  const files = ['miner', 'nib', 'baron', 'mguard', 'villager'];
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
    if (kind === 'plastic') { m.roughness = 0.35; m.metalness = 0; }
    if (kind === 'glow') { m.emissive = m.color.clone(); m.emissiveIntensity = name === 'glow_lamp' ? 4 : 2.2; m.toneMapped = true; }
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
  const tm = (kind, color, o = {}) => { const t = TEX[kind]; const m = new THREE.MeshStandardMaterial({ color, map: t.map, normalMap: t.normalMap, roughnessMap: t.roughnessMap, roughness: 1, ...o }); m.normalScale.setScalar(KINDS[kind].normal); return m; };
  const std = (color, o = {}) => new THREE.MeshStandardMaterial({ color, roughness: 0.7, ...o });
  const mesh = (g, m, parent, x = 0, y = 0, z = 0, shadow = true) => { const o = new THREE.Mesh(g, m); o.position.set(x, y, z); o.castShadow = shadow; o.receiveShadow = true; parent.add(o); return o; };
  const up = new THREE.Vector3(0, 1, 0);
  const radTex = (stops) => { const c = document.createElement('canvas'); c.width = c.height = 128; const g = c.getContext('2d'); const gr = g.createRadialGradient(64, 64, 0, 64, 64, 64);
    stops.forEach(([o, col]) => gr.addColorStop(o, col)); g.fillStyle = gr; g.fillRect(0, 0, 128, 128); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t; };
  const glowTex = radTex([[0, 'rgba(255,255,255,1)'], [0.2, 'rgba(255,255,255,0.7)'], [0.5, 'rgba(255,255,255,0.15)'], [1, 'rgba(255,255,255,0)']]);
  const softTex = radTex([[0, 'rgba(255,255,255,0.85)'], [0.5, 'rgba(255,255,255,0.4)'], [1, 'rgba(255,255,255,0)']]);

  // ---------------- world + effects ----------------
  const world = buildWorld({ scene, tm, std, TEX, glowTex, softTex });
  const fx = buildFx({ scene, world, tm, std, glowTex, softTex, BT });

  // ---------------- actors ----------------
  const actors = {};
  function addActor(key, src, faceOpts, tint) {
    const root = SkeletonUtils.clone(src), face = new Face(faceOpts);
    prep(root, face, tint); scene.add(root);
    const bones = {}; root.traverse(o => { if (o.isBone) bones[o.name] = o; });
    const rest = {}; for (const [n, b] of Object.entries(bones)) rest[n] = { q: b.quaternion.clone(), p: b.position.clone() };
    actors[key] = { root, bones, rest, face };
    return actors[key];
  }
  addActor('hero', loaded.miner.scene, {});
  addActor('nib', loaded.nib.scene, {});
  addActor('baron', loaded.baron.scene, { stubble: false });
  addActor('guard0', loaded.mguard.scene, { moustache: true });
  addActor('guard1', loaded.mguard.scene, {});
  const shirts = ['#7a6a5a', '#5a6a8a', '#8a4a3a', '#4a6a4a', '#6a4a7a', '#8a7a4a', '#3a4a5a', '#7a3a4a'];
  const aprons = ['#5a4030', '#3a3028', '#6a5038', '#4a3a2a', '#2a2a30'];
  const pantsC = ['#4a5a7a', '#5a4a3a', '#2a2a30', '#6a5a4a', '#3a4a3a'];
  const skins = ['#f0c8a0', '#c68e63', '#8d5a3b', '#f5d6b8', '#a86b45'];
  const hairs = ['#3a2316', '#1b1a20', '#a0522d', '#d8b060', '#6a6a6a'];
  const hats = ['#d8a020', '#e0b830', '#c88a20', '#d0d0c0', '#b8a060'];
  for (let i = 0; i < 16; i++) addActor('crowd' + i, loaded.villager.scene, { moustache: i % 4 === 1, lashes: i % 3 === 2 }, {
    cloth_shirt: shirts[i % 8], cloth_apron: aprons[i % 5], canvas_pants: pantsC[i % 5], plastic_hat: hats[i % 5], skin: skins[i % 5], hair_dark: hairs[i % 5] });
  const handOff = new THREE.Vector3(0, -1.85, -0.1);

  // hand props
  const props = {};
  const makeProp = kind => { const g = kind === 'pickaxe' ? fx.pickaxe() : kind === 'knife' ? fx.knife() : kind === 'lantern' ? fx.handLantern() : new THREE.Group(); g.traverse(o => { if (o.isMesh) o.castShadow = true; }); return g; };
  function showProps(shot, t) {
    for (const [key, a] of Object.entries(actors)) {
      const d = shot.actors[key];
      const list = d ? [].concat(d.prop ? [[d.prop, d.propArm || 'RightArm']] : [], d.prop2 ? [[d.prop2, 'LeftArm']] : []) : [];
      const P = props[key] || (props[key] = {});
      const want = new Set(list.map(([k, arm]) => k + '@' + arm));
      for (const [k, arm] of list) { const id = k + '@' + arm; if (!P[id]) { P[id] = makeProp(k); a.bones[arm].add(P[id]); P[id].position.copy(handOff); } const o = P[id]; o.rotation.set(d.propRot?.[0] || 0, d.propRot?.[1] || 0, d.propRot?.[2] || 0); }
      for (const [id, o] of Object.entries(P)) o.visible = want.has(id) && !!d;
    }
  }

  // ---------------- post ----------------
  const target = new THREE.WebGLRenderTarget(width, height, { type: THREE.HalfFloatType, samples: 4 });
  const composer = new EffectComposer(renderer, target);
  composer.addPass(new RenderPass(scene, camera));
  const gtao = new GTAOPass(scene, camera, width, height);
  gtao.updateGtaoMaterial({ radius: 0.9, distanceExponent: 1.5, thickness: 1.5, scale: 1.2, samples: 16 });
  gtao.updatePdMaterial({ lumaPhi: 10, depthPhi: 2, normalPhi: 3, radius: 3, rings: 2, samples: 16 });
  gtao.blendIntensity = 0.7; composer.addPass(gtao);
  const bokeh = new BokehPass(scene, camera, { focus: 14, aperture: 0.0008, maxblur: 0.0035 }); composer.addPass(bokeh);
  const bloom = new UnrealBloomPass(new THREE.Vector2(width, height), 0.55, 0.55, 0.82); composer.addPass(bloom);
  composer.addPass(new OutputPass());
  const grade = new ShaderPass({
    uniforms: { tDiffuse: { value: null }, amount: { value: 0.45 }, aspect: { value: width / height }, texel: { value: new THREE.Vector2(1 / width, 1 / height) }, sharpen: { value: 0.4 }, flash: { value: 0 }, fade: { value: 0 }, tint: { value: new THREE.Color(1, 1, 1) }, sat: { value: 1.12 }, flashCol: { value: new THREE.Color(1, 1, 1) } },
    vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.); }',
    fragmentShader: `uniform sampler2D tDiffuse; uniform float amount, aspect, sharpen, flash, fade, sat; uniform vec3 tint, flashCol; uniform vec2 texel; varying vec2 vUv;
      void main(){ vec4 c = texture2D(tDiffuse, vUv);
        vec3 blur = (texture2D(tDiffuse, vUv + vec2(texel.x, 0.)).rgb + texture2D(tDiffuse, vUv - vec2(texel.x, 0.)).rgb + texture2D(tDiffuse, vUv + vec2(0., texel.y)).rgb + texture2D(tDiffuse, vUv - vec2(0., texel.y)).rgb) * 0.25;
        c.rgb = clamp(c.rgb + (c.rgb - blur) * sharpen, 0., 1.);
        c.rgb = mix(c.rgb, c.rgb * c.rgb * (3. - 2. * c.rgb), 0.2);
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

  const e = new THREE.Euler(), q = new THREE.Quaternion(), qy = new THREE.Quaternion();
  const look = new THREE.Vector3(), tmp = new THREE.Vector3(), tmp2 = new THREE.Vector3();

  function rootPos(def, lt) {
    if (def.bridge) {                                   // standing on / hanging from the rope bridge
      const { s = 0, hang = 0 } = def.bridge; let d = def.bridge.d; if (Array.isArray(d)) d = lerp(d[0], d[1], ease.io(ramp(lt, d[2], d[3])));
      const ang = fx.bridge.rotation.z;
      const P = fx.deckAt(d), deck = [P.x, P.y, P.z + s * 0.6];
      if (!hang) return deck;
      const G = fx.gripAt(d, 1); const mid = G.z - (BRIDGE_W / 2 - 0.1); const hp = [G.x - 0.9, G.y - 6.0, mid];
      const k = clamp01(ang / 0.7); return deck.map((x, i) => lerp(x, hp[i], k));
    }
    let p = [def.pos[0], def.ground ? groundY(def.pos[0], def.pos[2]) + (def.pos[1] || 0) : def.pos[1], def.pos[2]];
    if (def.path) { const k = ease[def.path.e || 'io'](ramp(lt, def.path.from, def.path.to)); const tgt = def.path.p.slice(); if (def.ground && def.path.ground !== false) tgt[1] = groundY(tgt[0], tgt[2]) + (tgt[1] || 0);
      p = p.map((x, i) => lerp(x, tgt[i], k)); if (def.path.arc) p[1] += Math.sin(PI * k) * def.path.arc; }
    return p;
  }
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
    const br = Math.sin(t * (def.breath || 2.4) + def.pos[0] + (def.idx || 0)) * (def.breathAmp || 0.025);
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
      let [ox, oy, oz] = rootPos(def, lt);
      if (a.relLive) { actors[relKey].bones.Root.getWorldPosition(tmp2); ox = tmp2.x; oz = tmp2.z; if (a.relY) oy = tmp2.y - 2.5; }
      const tr = p => [ox + p[0] * cy + p[2] * sy, oy + p[1], oz - p[0] * sy + p[2] * cy];
      pos = tr(pos); lk = tr(lk);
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
    out.lineWidth = size * 0.2; out.strokeStyle = c.villain ? '#2a1600' : '#000'; out.strokeText(c.text, x, y);
    out.shadowColor = 'transparent'; out.fillStyle = c.color || (c.villain ? '#ffe08a' : '#fff'); out.fillText(c.text, x, y);
    out.restore();
  }
  function drawCard(t) {
    const k = ramp(t, BT.card + 0.2, BT.card + 1.0);
    if (k <= 0) return;
    const Wd = outCanvas.width, size = Math.round(Wd * 0.085);
    out.save(); out.globalAlpha = k; out.textAlign = 'center'; out.textBaseline = 'middle';
    out.shadowColor = 'rgba(190,110,255,0.9)'; out.shadowBlur = size * 0.6;
    out.fillStyle = '#e2b8ff'; out.font = `800 ${Math.round(size * 1.15)}px Poppins, "Arial Black", sans-serif`;
    out.fillText('TO BE', Wd / 2, outCanvas.height * 0.42); out.fillText('CONTINUED', Wd / 2, outCanvas.height * 0.42 + size * 1.35);
    out.restore();
  }

  // ---------------- the bag, the egg, the strap ----------------
  const bagOn = (t, shot) => shot.bag ?? (t >= BT.hid + 0.4);
  const qPar = new THREE.Quaternion();
  const shotAt = t => STORY.SHOTS.find(s => t >= s.from && t < s.to) || STORY.SHOTS[STORY.SHOTS.length - 1];

  function renderAt(t, { captions = true } = {}) {
    const shot = shotAt(t);
    const lt = t - shot.from;
    const set = shot.set || 'cave';
    // global shake: the ground shaking, the drill hitting the rock, the Baron's threat
    const shakeK = Math.max(bump(t, BT.shake - 0.2, BT.burst + 3), bump(t, BT.drillHit - 0.1, BT.follow + 0.5) * 0.8, bump(t, BT.smash - 0.1, BT.smash + 1.5) * 0.7, bump(t, BT.bringDown, BT.moved - 0.5) * 0.5) * (shot.shakeAmp ?? 1);

    // ---- world + fx ----
    const bellK = ramp(t, BT.bell - 0.3, BT.bell) * (1 - ramp(t, BT.tunnel - 1, BT.tunnel));
    world.update(t, { shake: shakeK, bellK, steamAmt: 1, lavaK: 1 });
    fx.update(t, { show: !shot.noDrill, set });
    // tower door: intact until it bursts
    fx.bridge.updateWorldMatrix(true, true);
    world.doorM.visible = t < BT.burst + 0.05;
    // crystal sky pulses (the Baron's threat)
    const threat = ramp(t, BT.bringDown, BT.bringDown + 0.6) * (1 - ramp(t, BT.moved, BT.moved + 1));
    world.ceilMat.uniforms.pulse.value = threat * (0.5 + 0.5 * Math.sin(t * 6)); world.ceilMat.uniforms.pulseCol.value.set('#ff3a6a');
    world.glintMat.uniforms.amt.value = 1 - threat * 0.4;

    // ---- actors ----
    for (const [key, a] of Object.entries(actors)) {
      const def = shot.actors[key];
      a.root.visible = !!def;
      if (!def) continue;
      const p = rootPos(def, lt);
      a.root.position.set(...p); a.root.scale.setScalar(def.scale || 1);
      poseActor(a, def, lt);
      if (def.shudder) { a.root.position.x += Math.sin(t * 47) * def.shudder; a.root.rotation.z = Math.sin(t * 31) * def.shudder * 0.3; } else a.root.rotation.z = 0;
    }
    scene.updateMatrixWorld(true);
    showProps(shot, t);

    // ---- the bag on the hero's hip, glowing through the cloth ----
    const hero = actors.hero, heroOn = !!shot.actors.hero;
    const bagShow = heroOn && bagOn(t, shot);
    if (bagShow && fx.bag.parent !== hero.bones.Torso) { hero.bones.Torso.add(fx.bag); fx.bag.position.set(-1.25, 2.15, 0.05); fx.bag.rotation.set(0, -PI / 2 + 0.25, 0); hero.bones.Torso.add(fx.strap); fx.strap.position.set(-0.05, 3.15, -0.52); fx.strap.rotation.set(0, 0, 0.78); }
    fx.bag.visible = fx.strap.visible = bagShow;
    const beats = [BT.thump1, BT.thump2, BT.thump3, BT.thump4];
    const beat = fx.beatAt(t, beats) + (t > BT.glowUp ? 0.4 * Math.max(0, Math.sin(t * 7.5)) ** 8 : 0);
    const bagGlowK = t < BT.glow - 0.2 ? 0.15 : t < BT.dark ? 0.55 + 0.25 * Math.sin(t * 3) : 0.6 + ramp(t, BT.glowUp - 0.3, BT.glowUp + 0.5) * 1.6;
    fx.bagM.emissiveIntensity = bagShow ? bagGlowK * (0.5 + beat * 0.8) * (shot.bagGlow ?? 1) : 0;
    fx.bagGlow.material.opacity = bagShow ? Math.min(1, bagGlowK * 0.7 + beat * 0.5) * (shot.bagGlow ?? 1) : 0;
    fx.bagLight.intensity = bagShow ? (bagGlowK * 12 + beat * 20) * (shot.bagGlow ?? 1) : 0;
    const mv = ramp(t, BT.moved - 0.1, BT.moved + 0.3);
    fx.bulge.position.set(Math.sin(t * 5) * 0.12 * mv, -0.05 + Math.sin(t * 3.3) * 0.08 * mv, 0.05 + bump(t, BT.moved - 0.1, BT.moved + 0.6) * 0.32 + mv * 0.08);

    // ---- the egg: in the tunnel wall, in the hero's hands, then hidden in the bag ----
    const eggMode = shot.egg || (t < BT.touch + 2 ? 'wall' : t < BT.hid + 0.4 ? 'hand' : null);
    const E = fx.egg;
    E.visible = !!eggMode && (eggMode !== 'wall' || set === 'tunnel');
    fx.niche.visible = set === 'tunnel';
    if (eggMode === 'wall') { if (E.parent !== scene) scene.add(E); E.position.copy(world.egglet); E.rotation.set(0, 0, 0.2); E.scale.setScalar(0.78 * (1 + beat * 0.08)); }
    else if (eggMode === 'hand' && heroOn) { const tgt = shot.eggAt ? actors[shot.eggAt.key || 'hero'].bones[shot.eggAt.arm || 'RightArm'] : hero.bones.RightArm; if (E.parent !== tgt) tgt.add(E); E.position.set(...(shot.eggAt?.off || [0.6, -2.2, -0.5])); E.rotation.set(0, 0, 0); E.scale.setScalar(0.78 * (1 + beat * 0.08)); }
    else if (eggMode && eggMode.pos) { if (E.parent !== scene) scene.add(E); E.position.set(...eggMode.pos); E.scale.setScalar(0.78 * (1 + beat * 0.08)); }
    fx.eggU.beat.value = beat; fx.eggU.glow.value = 1 + ramp(t, BT.warm - 0.3, BT.warm + 0.5) * 0.5;
    fx.eggLight.intensity = E.visible ? 25 + beat * 50 : 0; fx.eggHalo.material.opacity = 0.55 + beat * 0.45;
    fx.eggShellM.emissiveIntensity = 0.5 + beat * 1.2;

    // ---- lights per set ----
    const inTun = set === 'tunnel', inCrack = set === 'crack';
    hemi.intensity = (inTun ? 0.35 : inCrack ? 0.12 : 1.1) * (shot.hemi ?? 1);
    hemi.color.set(inTun ? '#c89070' : '#8a7ad8');
    sky.intensity = inTun || inCrack ? 0 : 1.6 * (shot.skyI ?? 1);
    warm.intensity = inTun ? 0 : inCrack ? 0.05 : 0.5;
    scene.environmentIntensity = (inCrack ? 0.05 : 0.2) * (shot.env ?? 1);
    bloom.strength = shot.bloom ?? 0.55;
    world.towerMat.uniforms.glow.value = 1.15 * (shot.towerGlow ?? 1);
    renderer.toneMappingExposure = shot.exposure ?? (inTun ? 1.1 : inCrack ? 1.0 : 1.05);
    scene.fog.color.set(inTun ? '#2a140c' : '#1b1530'); scene.fog.near = shot.fogNear ?? (inTun ? 20 : 80); scene.fog.far = shot.fogFar ?? (inTun ? 140 : 900);
    world.U.fogCol.value.copy(scene.fog.color); world.U.fogNear.value = scene.fog.near; world.U.fogFar.value = scene.fog.far;

    // ---- camera ----
    const cam = camAt(shot, lt);
    if (shot.camFollow === 'drill') { fx.head.getWorldPosition(tmp2); cam.pos = cam.pos.map((x, i) => x + tmp2.getComponent(i)); cam.look = cam.look.map((x, i) => x + tmp2.getComponent(i)); }
    if (shot.lookAt === 'drill') { fx.headTip(tmp2); cam.look = [lerp(cam.look[0], tmp2.x, shot.lookK ?? 1), lerp(cam.look[1], tmp2.y, shot.lookK ?? 1), lerp(cam.look[2], tmp2.z, shot.lookK ?? 1)]; }
    tmp.set(...cam.pos); look.set(...cam.look);
    const shk = shakeK * (shot.shakeCam ?? 0.35);
    if (shk > 0) { tmp.x += Math.sin(t * 61) * shk; tmp.y += Math.cos(t * 53) * shk * 0.7; look.x += Math.sin(t * 47) * shk * 0.6; }
    camera.position.copy(tmp); camera.up.set(0, 1, 0); camera.lookAt(look);
    if (shot.roll) camera.rotateZ(typeof shot.roll === 'number' ? shot.roll : lerp(shot.roll[0], shot.roll[1], ramp(lt, 0, shot.to - shot.from)));
    camera.fov = cam.fov; camera.far = shot.far ?? 3000; camera.updateProjectionMatrix();
    const hDef = shot.actors.hero;
    const focusKey = shot.focus === undefined ? (hDef ? 'hero' : Object.keys(shot.actors)[0]) : shot.focus;
    if (focusKey === 'egg') E.getWorldPosition(tmp);
    else if (focusKey === 'drill') fx.headTip(tmp);
    else if (focusKey === 'bag') fx.bag.getWorldPosition(tmp);
    else if (Array.isArray(focusKey)) tmp.set(...focusKey);
    else if (focusKey && actors[focusKey] && shot.actors[focusKey]) actors[focusKey].bones.Head.getWorldPosition(tmp); else tmp.copy(look);
    bokeh.enabled = shot.aperture !== 0;
    bokeh.uniforms.focus.value = camera.position.distanceTo(tmp);
    bokeh.uniforms.aperture.value = shot.aperture ?? 0.0006;
    gtao.enabled = shot.gtao !== false;
    const span = shot.wide ? 90 : 30;
    const fc = shot.wide ? look.clone() : tmp.clone();
    sky.target.position.copy(fc); sky.position.copy(fc).addScaledVector(skyDir, 160);
    Object.assign(sky.shadow.camera, { left: -span, right: span, top: span, bottom: -span, near: 1, far: 400 });
    sky.shadow.camera.updateProjectionMatrix();

    // ---- grade ----
    const flashes = [[BT.hit, 0.35, '#ffe0a0'], [BT.burst, 0.3, '#e0c0ff'], [BT.smash, 0.4, '#ffb060'], [BT.drillHit, 0.3, '#ffd080'], [BT.thump1, 0.12, '#d090ff'], [BT.thump2, 0.12, '#d090ff']];
    const fl = flashes.find(([x]) => t > x && t < x + 0.3);
    grade.uniforms.flash.value = fl ? fl[1] * (1 - (t - fl[0]) / 0.3) : 0;
    if (fl) grade.uniforms.flashCol.value.set(fl[2]);
    grade.uniforms.fade.value = Math.max(ramp(t, BT.out, BT.out + 0.6) * 0.95, 1 - ramp(t, 0, 1.4), shot.dip ? bump(lt, 0, shot.dip) * 0.9 : 0, shot.fadeIn ? 1 - ramp(lt, 0, shot.fadeIn) : 0);
    grade.uniforms.tint.value.setRGB(...(inTun ? [1.04, 0.98, 0.92] : inCrack ? [0.95, 0.95, 1.08] : [0.98, 0.97, 1.05]));
    grade.uniforms.amount.value = inCrack ? 0.6 : 0.45;

    composer.render();
    out.drawImage(glCanvas, 0, 0, outCanvas.width, outCanvas.height);
    if (captions) drawCaption(t);
    drawCard(t);
  }

  return { renderAt, setSize, duration: STORY.DURATION, renderer, dbg: { scene, camera, world, fx, actors } };
}
