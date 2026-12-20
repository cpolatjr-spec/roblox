// Renderer for "The Obby That Never Ends". The world (world.js) and the effects (fx.js) are built once;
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
import { loadTextureSets, kindFor, KINDS } from './textures.js';
import { Face } from './faces.js';
import * as STORY from './story.js';
import { ease, clamp01, ramp, lerp, bump, v3, rnd, ROOM, CAGE } from './util.js';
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
// track: [[t, x, y, z, e?], ...] piecewise; e = ease name for the segment ending at that key, 'jump' adds a hop arc (value = height)
function sampleTrack(tr, t) {
  if (t <= tr[0][0]) return tr[0].slice(1, 4);
  for (let i = 1; i < tr.length; i++) { const a = tr[i - 1], b = tr[i]; if (t <= b[0]) { const u = clamp01((t - a[0]) / Math.max(1e-4, b[0] - a[0]));
      const e = b[4], k = typeof e === 'string' ? ease[e](u) : u; const p = [lerp(a[1], b[1], k), lerp(a[2], b[2], k), lerp(a[3], b[3], k)];
      if (typeof e === 'number') p[1] += Math.sin(PI * u) * e; return p; } }
  return tr[tr.length - 1].slice(1, 4);
}

export async function createFilm({ glCanvas, outCanvas, width, height, onProgress = () => {} }) {
  const renderer = new THREE.WebGLRenderer({ canvas: glCanvas, antialias: false, preserveDrawingBuffer: true, powerPreference: 'high-performance' });
  renderer.setPixelRatio(1);
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  const scene = new THREE.Scene();
  scene.background = new THREE.Color('#e0a0c0');
  const camera = new THREE.PerspectiveCamera(44, width / height, 0.1, 8000);
  scene.fog = new THREE.Fog('#e8b8d0', 300, 3000);

  const pmrem = new THREE.PMREMGenerator(renderer);
  scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
  const hemi = new THREE.HemisphereLight('#bcd0ff', '#ffa0b0', 1.4); scene.add(hemi);
  const sun = new THREE.DirectionalLight('#ffc89a', 3.0);
  sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048); sun.shadow.bias = -0.0004; sun.shadow.normalBias = 0.05;
  scene.add(sun, sun.target);
  const rim = new THREE.DirectionalLight('#a080ff', 0.9); rim.position.set(30, 20, 60); scene.add(rim);

  // ---------------- assets ----------------
  const loader = new GLTFLoader();
  const files = ['gamer', 'pip', 'keeper', 'player'];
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
    if (kind === 'glow') { m.emissive = m.color.clone(); m.emissiveIntensity = 2.2; m.toneMapped = true; }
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
  const radTex = (stops) => { const c = document.createElement('canvas'); c.width = c.height = 128; const g = c.getContext('2d'); const gr = g.createRadialGradient(64, 64, 0, 64, 64, 64);
    stops.forEach(([o, col]) => gr.addColorStop(o, col)); g.fillStyle = gr; g.fillRect(0, 0, 128, 128); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t; };
  const glowTex = radTex([[0, 'rgba(255,255,255,1)'], [0.2, 'rgba(255,255,255,0.7)'], [0.5, 'rgba(255,255,255,0.15)'], [1, 'rgba(255,255,255,0)']]);
  const softTex = radTex([[0, 'rgba(255,255,255,0.85)'], [0.5, 'rgba(255,255,255,0.4)'], [1, 'rgba(255,255,255,0)']]);

  // ---------------- world + effects ----------------
  const world = buildWorld({ scene, tm, std, TEX, glowTex, softTex });
  const fx = buildFx({ scene, world, tm, std, glowTex, softTex, BT });
  STORY.setup?.(world, fx);

  // ---------------- actors ----------------
  const actors = {};
  function addActor(key, src, faceOpts, tint) {
    const root = SkeletonUtils.clone(src), face = new Face(faceOpts);
    prep(root, face, tint); scene.add(root);
    const bones = {}; root.traverse(o => { if (o.isBone) bones[o.name] = o; });
    const rest = {}; for (const [n, b] of Object.entries(bones)) rest[n] = { q: b.quaternion.clone(), p: b.position.clone() };
    const mats = {}; root.traverse(o => { if (o.isMesh) mats[o.material.name] = o.material; });
    const base = Object.fromEntries(Object.entries(mats).map(([k, m]) => [k, { c: m.color.clone(), e: m.emissive ? m.emissive.clone() : null, ei: m.emissiveIntensity }]));
    actors[key] = { root, bones, rest, face, mats, base };
    return actors[key];
  }
  addActor('hero', loaded.gamer.scene, {});
  addActor('pip', loaded.pip.scene, { lashes: false });
  addActor('keeper', loaded.keeper.scene, { moustache: true });
  const shirts = ['#e04040', '#3a8ae0', '#40c060', '#f0a020', '#a050e0', '#20c0c0', '#ff6aa0', '#f0e040', '#6a6af0', '#e06a20', '#30a070', '#c03060', '#5ac8ff', '#ffd040'];
  const pantsC = ['#2a3a5a', '#3a3a40', '#4a3a2a', '#20304a', '#5a5a6a'];
  const skins = ['#f0c8a0', '#c68e63', '#8d5a3b', '#f5d6b8', '#a86b45'];
  const hairs = ['#3a2316', '#1b1a20', '#a0522d', '#d8b060', '#6a6a6a'];
  const caps = ['#ff4040', '#2a6aff', '#ffffff', '#20c060', '#ffb020', '#a040ff'];
  for (let i = 0; i < 14; i++) addActor('crowd' + i, loaded.player.scene, { lashes: i % 3 === 2 }, { cloth_shirt: shirts[i], canvas_pants: pantsC[i % 5], skin: skins[i % 5], hair_dark: hairs[i % 5], plastic_cap: caps[i % 6] });
  // frozen statues inside the cage (static, posed once)
  const STAT = new THREE.Group(); scene.add(STAT);
  { const statM = new THREE.MeshStandardMaterial({ color: '#a8f0ff', emissive: '#40c8ff', emissiveIntensity: 0.9, roughness: 0.3, metalness: 0.1, transparent: true, opacity: 0.92 });
    const r = rnd(44);
    for (let k = 0; k < 34; k++) { const ring = k < 12 ? 0 : k < 24 ? 1 : 2, n = [12, 12, 10][ring], j = k - [0, 12, 24][ring];
      const a = (j + ring * 0.5) / n * 2 * PI, d = [5, 9.5, 13][ring];
      const root = SkeletonUtils.clone(loaded.player.scene); root.traverse(o => { if (o.isMesh) { o.material = statM; o.castShadow = true; o.frustumCulled = false; } });
      root.position.set(CAGE.x + Math.cos(a) * d, CAGE.y + (ring === 2 ? 0.3 : 0), CAGE.z + Math.sin(a) * d); root.rotation.y = -a - PI / 2 + (r() - 0.5) * 1.2; STAT.add(root);
      const bones = {}; root.traverse(o => { if (o.isBone) bones[o.name] = o; });
      const pose = { LeftArm: [-2.6 - r() * 0.5, 0, 0.3], RightArm: [-2.4 - r() * 0.6, 0, -0.3 - r() * 0.3], Head: [-0.4 + r() * 0.3, (r() - 0.5) * 0.6, 0], LeftLeg: [(r() - 0.5) * 0.8, 0, 0.1], RightLeg: [(r() - 0.5) * 0.8, 0, -0.1], Torso: [(r() - 0.5) * 0.3, 0, (r() - 0.5) * 0.2] };
      for (const [b, e] of Object.entries(pose)) bones[b].quaternion.multiply(new THREE.Quaternion().setFromEuler(new THREE.Euler(...e, 'YXZ')));
      root.scale.setScalar(0.85 + r() * 0.25); } }

  // the Keeper's extra parts
  const KP = actors.keeper;
  const backFlags = fx.flagsBack(); KP.bones.Torso.add(backFlags); backFlags.visible = false;
  const clawL = fx.claws(), clawR = fx.claws(); KP.bones.LeftArm.add(clawL); KP.bones.RightArm.add(clawR); clawL.position.set(0, -1.95, 0); clawR.position.set(0, -1.95, 0);
  const hatL = fx.hatHalf(1), hatR = fx.hatHalf(-1); KP.bones.Head.add(hatL, hatR); hatL.visible = hatR.visible = false;
  const HAT_MATS = ['plastic_hatblack', 'plastic_hatwhite', 'metal_hatband'];

  // hand props
  const handOff = new THREE.Vector3(0, -1.85, -0.1);
  const props = {};
  const makeProp = kind => { const g = kind === 'cane' ? fx.caneProp() : kind === 'mflag' ? fx.masterFlagProp() : new THREE.Group(); g.traverse(o => { if (o.isMesh) o.castShadow = true; }); return g; };
  function showProps(shot, t) {
    for (const [key, a] of Object.entries(actors)) {
      const d = shot.actors[key];
      const lt = t - shot.from; const list = d ? [].concat(d.prop && !(d.propUntil !== undefined && lt > d.propUntil) && !(d.propFrom !== undefined && lt < d.propFrom) ? [[d.prop, d.propArm || 'RightArm']] : []) : [];
      const P = props[key] || (props[key] = {});
      const want = new Set(list.map(([k, arm]) => k + '@' + arm));
      for (const [k, arm] of list) { const id = k + '@' + arm; if (!P[id]) { P[id] = makeProp(k); a.bones[arm].add(P[id]); P[id].position.copy(handOff); } const o = P[id]; o.rotation.set(d.propRot?.[0] || 0, d.propRot?.[1] || 0, d.propRot?.[2] || 0);
        if (o.userData.cloth) { const cl = o.userData.cloth, p = cl.geometry.attributes.position, b = cl.userData.base; for (let i = 0; i < p.count; i++) { const x = b[i * 3], kk = x / 5.5; p.setZ(i, Math.sin(x - t * 6) * 0.6 * kk); } p.needsUpdate = true; } }
      for (const [id, o] of Object.entries(P)) o.visible = want.has(id) && !!d;
    }
  }
  // parachutes on actors
  const chuteCols = ['#4ad8ff', '#ff6ad0', '#ffd040', '#7dff9a', '#b07aff', '#ff8a3a'];
  const chuteOf = {};
  function showChutes(shot, lt) {
    for (const [key, a] of Object.entries(actors)) { const d = shot.actors[key]; let c = chuteOf[key];
      if (d?.chute) { if (!c) { c = chuteOf[key] = fx.parachute(chuteCols[(key.length + (key.charCodeAt(key.length - 1) || 0)) % 6]); a.bones.Torso.add(c); }
        c.visible = lt >= (d.chute.from ?? 0); const k = ease.back(clamp01((lt - (d.chute.from ?? 0)) / 0.6)); c.scale.setScalar(Math.max(0.01, k)); c.rotation.z = Math.sin(lt * 1.2 + key.length) * 0.08; }
      else if (c) c.visible = false; }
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
          c = n > 0.0 ? sum / n : vec3(8.0); }
        gl_FragColor = vec4(min(c, vec3(64.0)), 1.0); }` });
  composer.addPass(new RenderPass(scene, camera));
  composer.addPass(sanitize());
  const gtao = new GTAOPass(scene, camera, width, height);
  gtao.updateGtaoMaterial({ radius: 0.9, distanceExponent: 1.5, thickness: 1.5, scale: 1.2, samples: 16 });
  gtao.updatePdMaterial({ lumaPhi: 10, depthPhi: 2, normalPhi: 3, radius: 3, rings: 2, samples: 16 });
  gtao.blendIntensity = 0.6; composer.addPass(gtao);
  { const r0 = gtao.render.bind(gtao); gtao.render = (...a) => { const hid = []; scene.traverse(o => { if (o.visible && (o.isSprite || o.isPoints || o.isLine || (o.isMesh && o.material && (o.material.depthWrite === false || o.material.isShaderMaterial)))) { o.visible = false; hid.push(o); } }); r0(...a); for (const o of hid) o.visible = true; }; }
  const bokeh = new BokehPass(scene, camera, { focus: 14, aperture: 0.0008, maxblur: 0.0035 }); composer.addPass(bokeh); composer.addPass(sanitize());
  const bloom = new UnrealBloomPass(new THREE.Vector2(width, height), 0.4, 0.45, 0.9); composer.addPass(bloom);
  composer.addPass(new OutputPass());
  const grade = new ShaderPass({
    uniforms: { tDiffuse: { value: null }, amount: { value: 0.35 }, aspect: { value: width / height }, texel: { value: new THREE.Vector2(1 / width, 1 / height) }, sharpen: { value: 0.4 }, flash: { value: 0 }, fade: { value: 0 }, tint: { value: new THREE.Color(1, 1, 1) }, sat: { value: 1.15 }, flashCol: { value: new THREE.Color(1, 1, 1) } },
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
    if (def.attach) { const A = actors[def.attach.key]; A.root.updateMatrixWorld(true); A.bones[def.attach.arm || 'RightArm'].localToWorld(tmp2.set(0, -1.9, 0)); const o = def.attach.off || [0, -3, 0]; return [tmp2.x + o[0], tmp2.y + o[1], tmp2.z + o[2]]; }
    if (def.track) return sampleTrack(def.track, lt);
    let p = def.pos.slice();
    if (def.path) { const k = ease[def.path.e || 'io'](ramp(lt, def.path.from, def.path.to)); p = p.map((x, i) => lerp(x, def.path.p[i], k)); if (def.path.arc) p[1] += Math.sin(PI * k) * def.path.arc; }
    return p;
  }
  function poseActor(a, def, t) {
    const pose = samplePose(def.keys, t);
    def.extra?.(t, pose, def.idx || 0);
    const br = Math.sin(t * (def.breath || 2.4) + def.pos[0] + (def.idx || 0)) * (def.breathAmp || 0.025);
    pose.Torso[0] += br * 0.4; pose.LeftArm[2] += br; pose.RightArm[2] -= br;
    for (const n of BONES) a.bones[n].quaternion.copy(a.rest[n].q).multiply(q.setFromEuler(e.set(...pose[n], 'YXZ')));
    const r = a.bones.Root;
    r.quaternion.copy(a.rest.Root.q).multiply(qy.setFromAxisAngle(up, pose.rotY)).multiply(q.setFromEuler(e.set(pose.rotX, 0, pose.rotZ, 'YXZ')));
    r.position.copy(a.rest.Root.p); r.position.x += pose.x; r.position.y += pose.y; r.position.z += pose.z;
    a.root.rotation.set(0, typeof def.rotY === 'function' ? def.rotY(t) : def.rotY, 0);
    if (a.face) a.face.set(def.faces.reduce((f, [ft, n]) => (t >= ft ? n : f), def.faces[0][1]));
  }
  // colour drained (pale) / frozen
  const PALE = new THREE.Color('#dfe6ee');
  function tintActor(a, pale) { for (const [n, m] of Object.entries(a.mats)) { if (n === 'face') continue; const b = a.base[n]; m.color.copy(b.c).lerp(PALE, pale * (n === 'skin' ? 0.85 : 0.6)); } }

  function camAt(shot, lt) {
    const ks = shot.cam, a = ks[0], b = ks[ks.length - 1];
    const k = ease[shot.camEase || 'io'](clamp01((lt - a.t) / Math.max(0.01, b.t - a.t)));
    const Lr = (x, y) => x.map((vv, j) => vv + (y[j] - vv) * k);
    let pos = Lr(a.pos, b.pos), lk = Lr(a.look, b.look);
    const relKey = a.rel || a.relLive;
    if (relKey) {
      const def = shot.actors[relKey]; let ox, oy, oz;
      if (a.relLive) { actors[relKey].bones.Root.getWorldPosition(tmp2); ox = tmp2.x; oy = tmp2.y - 2.0; oz = tmp2.z; } else [ox, oy, oz] = rootPos(def, lt);
      const ry = a.relRot ? (typeof def.rotY === 'function' ? def.rotY(lt) : def.rotY) : 0, cy = Math.cos(ry), sy = Math.sin(ry);
      const tr = p => [ox + p[0] * cy + p[2] * sy, oy + p[1], oz - p[0] * sy + p[2] * cy];
      pos = tr(pos); lk = tr(lk);
    }
    if (shot.frame) { const F = shot.frame, on = [].concat(F.on || 'hero').filter(k => shot.actors[k] && actors[k]);
      if (on.length) { const pts = on.map(k => { const h = new THREE.Vector3(); actors[k].bones.Head.getWorldPosition(h); const f = new THREE.Vector3(); actors[k].root.getWorldPosition(f); return { h, f, k }; });
        const c = new THREE.Vector3(); pts.forEach(p => c.add(p.h).add(p.f)); c.multiplyScalar(1 / (2 * pts.length));
        const bias = F.bias ?? 0.5; c.y = lerp(Math.min(...pts.map(p => p.f.y)), Math.max(...pts.map(p => p.h.y)) + 0.6, bias + 0.1);
        let yawW; const kk = clamp01((lt - (F.t0 ?? 0)) / Math.max(0.01, (F.t1 ?? (shot.to - shot.from)) - (F.t0 ?? 0)));
        const ek = ease[shot.camEase || 'sin'](kk), yl = Array.isArray(F.yaw) ? lerp(F.yaw[0], F.yaw[1], ek) : (F.yaw ?? 0);
        const def0 = shot.actors[F.of || on[0]]; const ry0 = typeof def0.rotY === 'function' ? def0.rotY(lt) : (def0.rotY ?? 0);
        if (F.yawW !== undefined) yawW = (Array.isArray(F.yawW) ? lerp(F.yawW[0], F.yawW[1], ek) : F.yawW);
        else if (on.length > 1 && F.side !== false) { const a = pts[0].f, b = pts[pts.length - 1].f; const lineYaw = Math.atan2(b.x - a.x, b.z - a.z);
          const c1 = lineYaw + Math.PI / 2, c2 = lineYaw - Math.PI / 2; const dd = x => Math.abs(Math.atan2(Math.sin(x - ry0), Math.cos(x - ry0)));
          yawW = (dd(c1) < dd(c2) ? c1 : c2) + yl; }
        else yawW = ry0 + yl;
        const pitch = Array.isArray(F.pitch) ? lerp(F.pitch[0], F.pitch[1], ek) : (F.pitch ?? 0.12);
        const dir = new THREE.Vector3(Math.sin(yawW) * Math.cos(pitch), Math.sin(pitch), Math.cos(yawW) * Math.cos(pitch));
        const right = new THREE.Vector3(dir.z, 0, -dir.x).normalize();
        let w = 0, hgt = 0; for (const p of pts) for (const q of pts) { w = Math.max(w, Math.abs(p.h.clone().sub(q.h).dot(right))); }
        hgt = Math.max(...pts.map(p => p.h.y)) - Math.min(...pts.map(p => p.f.y)) + 1;
        const fov = Array.isArray(F.fov) ? lerp(F.fov[0], F.fov[1], ek) : (F.fov ?? 40), tv = Math.tan(fov * Math.PI / 360), th = tv * width / height;
        const pad = Array.isArray(F.pad) ? lerp(F.pad[0], F.pad[1], ek) : (F.pad ?? 1.6);
        let dist = Math.max((w / 2 + pad) / th, (hgt / 2 + pad * 0.6) / tv, F.min ?? 4); dist *= Array.isArray(F.zoom) ? lerp(F.zoom[0], F.zoom[1], ek) : (F.zoom ?? 1);
        const cp = c.clone().addScaledVector(dir, dist); if (F.off) cp.add(new THREE.Vector3(...F.off));
        if (F.floor !== undefined) cp.y = Math.max(cp.y, F.floor);
        return { pos: cp.toArray(), look: c.toArray(), fov }; } }
    { const md = shot.minD ?? ((shot.set || 'sky') === 'room' ? 0 : 9); const dx = pos.map((v, j) => v - lk[j]); const d = Math.hypot(...dx);
      if (d > 1e-3 && d < md) pos = lk.map((v, j) => v + dx[j] * md / d); }
    pos[0] += Math.sin(lt * 1.3) * 0.03; pos[1] += Math.sin(lt * 1.7 + 1) * 0.02;
    return { pos, look: lk, fov: a.fov + (b.fov - a.fov) * k };
  }

  function drawCaption(t) {
    const c = STORY.CAPTIONS.find(c => t >= c.from && t < c.to);
    if (!c || t >= BT.card) return;
    const age = t - c.from, sc = age < 0.08 ? 1.22 - 0.22 * (age / 0.08) : 1;
    const Wd = outCanvas.width, size = Math.round(Wd * 0.1 * sc);
    out.save();
    out.font = `800 ${size}px Poppins, "Arial Black", sans-serif`;
    out.textAlign = 'center'; out.textBaseline = 'middle'; out.lineJoin = 'round';
    const x = Wd / 2, y = outCanvas.height * 0.665;
    out.shadowColor = 'rgba(0,0,0,0.55)'; out.shadowBlur = size * 0.18; out.shadowOffsetY = size * 0.05;
    out.lineWidth = size * 0.2; out.strokeStyle = c.villain ? '#082a12' : '#000'; out.strokeText(c.text, x, y);
    out.shadowColor = 'transparent'; out.fillStyle = c.color || (c.villain ? '#7dff9a' : '#fff'); out.fillText(c.text, x, y);
    out.restore();
  }
  function drawCard(t) {
    const k = ramp(t, BT.card + 0.2, BT.card + 1.0);
    if (k <= 0) return;
    const Wd = outCanvas.width, size = Math.round(Wd * 0.1);
    out.save(); out.globalAlpha = k; out.textAlign = 'center'; out.textBaseline = 'middle';
    out.shadowColor = 'rgba(255,200,60,0.9)'; out.shadowBlur = size * 0.6;
    out.fillStyle = '#ffe08a'; out.font = `800 ${size}px Poppins, "Arial Black", sans-serif`;
    out.fillText('THE END', Wd / 2, outCanvas.height * 0.44);
    out.restore();
  }

  const shotAt = t => STORY.SHOTS.find(s => t >= s.from && t < s.to) || STORY.SHOTS[STORY.SHOTS.length - 1];
  const SET = {
    sky: { hemi: ['#c8d8ff', '#ffa8b8', 1.5], sun: ['#ffc89a', 3.2], rim: 0.9, env: 0.55, fog: ['#e8b0c8', 350, 3200], exp: 0.95, tint: [1.02, 0.99, 1.0], sat: 1.15, vig: 0.3 },
    storm: { hemi: ['#8a90c0', '#30283a', 0.9], sun: ['#a0b0ff', 0.9], rim: 1.4, env: 0.25, fog: ['#2a2838', 60, 520], exp: 1.05, tint: [0.92, 0.95, 1.08], sat: 1.0, vig: 0.45 },
    room: { hemi: ['#6a5ab0', '#2a1a30', 0.6], sun: ['#ffd0a0', 0.0], rim: 0.0, env: 0.25, fog: ['#100c18', 200, 900], exp: 1.15, tint: [1.0, 0.97, 1.03], sat: 1.12, vig: 0.42 },
    cage: { hemi: ['#7affa8', '#0a2a14', 0.9], sun: ['#c0ffd0', 1.2], rim: 0.6, env: 0.3, fog: ['#0a2a14', 40, 220], exp: 1.05, tint: [0.96, 1.04, 0.98], sat: 1.1, vig: 0.45 },
  };

  function renderAt(t, { captions = true } = {}) {
    const shot = shotAt(t);
    const lt = t - shot.from;
    const set = shot.set || 'sky', S = SET[set];
    const stormK = set === 'storm' ? 1 : 0;
    const shakeK = (STORY.shake?.(t) || 0) * (shot.shakeAmp ?? 1);
    world.U.storm.value = stormK;

    // ---- actors ----
    const order = Object.entries(actors).sort((x, y) => (shot.actors[x[0]]?.attach ? 1 : 0) - (shot.actors[y[0]]?.attach ? 1 : 0));
    for (const [key, a] of order) {
      const def = shot.actors[key];
      a.root.visible = !!def;
      if (!def) continue;
      const p = rootPos(def, lt);
      a.root.position.set(...p);
      const sc = typeof def.scale === 'function' ? def.scale(lt, t) : (def.scale ?? (key === 'keeper' ? 0.82 : 1));
      if (Array.isArray(sc)) a.root.scale.set(...sc); else a.root.scale.setScalar(sc);
      poseActor(a, def, lt);
      if (def.shudder) { a.root.position.x += Math.sin(t * 47) * def.shudder; a.root.rotation.z = Math.sin(t * 31) * def.shudder * 0.3; } else a.root.rotation.z = def.rotZ || 0;
      tintActor(a, typeof def.pale === 'function' ? def.pale(t) : (def.pale ?? (key === 'pip' ? STORY.palePip(t) : 0)));
      a.root.updateMatrixWorld(true);
    }
    STAT.visible = set === 'cage';
    // the Keeper: hat split, flags on his back, claws, glowing
    { const d = shot.actors.keeper; if (d) { const sp = d.hatSplit !== undefined ? lt - d.hatSplit : -1; const split = sp >= 0;
        for (const n of HAT_MATS) if (KP.mats[n]) KP.mats[n].visible = !split;
        hatL.visible = hatR.visible = split; if (split) { const k = ease.out(clamp01(sp / 0.5)); hatL.position.set(k * 1.6, 1.22 + k * 1.2, 0); hatR.position.set(-k * 1.6, 1.22 + k * 0.9, 0); hatL.rotation.z = -k * 0.9; hatR.rotation.z = k * 0.8; hatL.position.y -= Math.max(0, sp - 0.5) ** 2 * 6; hatR.position.y -= Math.max(0, sp - 0.5) ** 2 * 6; }
        const fb = d.flags !== undefined ? clamp01((lt - d.flags) / 0.6) : 0; backFlags.visible = fb > 0; backFlags.children.forEach((f, i) => { f.scale.setScalar(ease.back(clamp01(fb * 1.6 - (i % 10) * 0.06))); f.userData.c.rotation.y = Math.sin(t * 6 + f.userData.ph) * 0.5; });
        clawL.visible = clawR.visible = !!d.claws; } }
    scene.updateMatrixWorld(true);
    showProps(shot, t); showChutes(shot, lt);

    // ---- camera ----
    const cam = camAt(shot, lt);
    if (shot.lookAt) { actors[shot.lookAt].bones.Head.getWorldPosition(tmp2); const k = shot.lookK ?? 1; cam.look = cam.look.map((x, i) => lerp(x, tmp2.getComponent(i), k)); }
    tmp.set(...cam.pos); look.set(...cam.look);
    const shk = shakeK * (shot.shakeCam ?? 0.35);
    if (shk > 0) { tmp.x += Math.sin(t * 61) * shk; tmp.y += Math.cos(t * 53) * shk * 0.7; look.x += Math.sin(t * 47) * shk * 0.6; }
    camera.position.copy(tmp); camera.up.set(0, 1, 0); camera.lookAt(look);
    if (shot.roll) camera.rotateZ(typeof shot.roll === 'number' ? shot.roll : lerp(shot.roll[0], shot.roll[1], ramp(lt, 0, shot.to - shot.from)));
    camera.fov = cam.fov; camera.far = 8000; { const co = typeof window !== 'undefined' && window.__camOverride; if (co) { camera.position.set(...co.pos); camera.lookAt(...co.look); camera.fov = co.fov || camera.fov; } } camera.updateProjectionMatrix();

    // ---- world + fx ----
    { const k = Math.max(0, t - BT.floor - 0.5); world.chair.position.y = shot.tilesBack ? 0 : -9.8 * k * k * 2; world.chair.rotation.z = shot.tilesBack ? 0 : k * 0.8; }
    world.FLAGS.forEach(F => { F.bright = 0; F.open = 0; });
    STORY.flagState?.(t, world);
    world.update(t, { camPos: camera.position, set, collapse: BT.collapse, apart: BT.apart, flagTaken: t > BT.pull + 0.1 });
    if (set === 'room') world.drawScreen(shot.screen || 'off', t - (shot.screenT0 ?? shot.from));
    world.TILES.forEach(T => { const k = Math.max(0, t - BT.floor - 0.1 - T.r * 0.7 - Math.hypot(T.i - 2.5, T.j - 2.5) * 0.12); T.o.position.y = -0.25 - 9.8 * k * k * 2; T.o.rotation.set(k * (T.r - 0.5) * 3, 0, k * (T.r - 0.3) * 2); if (shot.tilesBack) { T.o.position.y = -0.25; T.o.rotation.set(0, 0, 0); T.o.visible = true; } else T.o.visible = k < 3; });
    fx.update(t, { set, lava: !!shot.lava, burst: BT.burst, paper: shot.paper });

    // ---- lights ----
    hemi.color.set(S.hemi[0]); hemi.groundColor.set(S.hemi[1]); hemi.intensity = S.hemi[2] * (shot.hemi ?? 1);
    sun.color.set(S.sun[0]); sun.intensity = S.sun[1] * (shot.sunI ?? 1);
    const bolt = STORY.boltFlash?.(t) || 0; if (bolt > 0) { hemi.intensity += bolt * 3; sun.intensity += bolt * 4; }
    rim.intensity = S.rim; scene.environmentIntensity = S.env * (shot.env ?? 1);
    scene.background.set(S.fog[0]);
    bloom.strength = (shot.bloom ?? 0.45) * 0.5; bloom.threshold = shot.bloomT ?? (set === "sky" ? 2.5 : 1.2);
    renderer.toneMappingExposure = shot.exposure ?? S.exp;
    scene.fog.color.set(S.fog[0]); scene.fog.near = shot.fogNear ?? S.fog[1]; scene.fog.far = shot.fogFar ?? S.fog[2];
    world.U.fogCol.value.copy(scene.fog.color); world.U.fogNear.value = scene.fog.near; world.U.fogFar.value = scene.fog.far;

    const hDef = shot.actors.hero;
    const focusKey = shot.focus === undefined ? (hDef ? 'hero' : Object.keys(shot.actors)[0]) : shot.focus;
    if (Array.isArray(focusKey)) tmp.set(...focusKey);
    else if (focusKey && actors[focusKey] && shot.actors[focusKey]) actors[focusKey].bones.Head.getWorldPosition(tmp); else tmp.copy(look);
    bokeh.enabled = shot.aperture !== 0;
    bokeh.uniforms.focus.value = camera.position.distanceTo(tmp);
    bokeh.uniforms.aperture.value = shot.aperture ?? 0.0006;
    gtao.enabled = shot.gtao !== false && (set === 'room' || set === 'cage' || !!shot.gtao);
    const span = shot.wide ? 90 : 30;
    const fc = shot.wide ? look.clone() : tmp.clone();
    const sd = set === 'room' ? v3(0.3, 1, -0.4).normalize() : v3(-0.35, 0.55, 0.75).normalize();
    sun.target.position.copy(fc); sun.position.copy(fc).addScaledVector(sd, 160);
    Object.assign(sun.shadow.camera, { left: -span, right: span, top: span, bottom: -span, near: 1, far: 400 });
    sun.shadow.camera.updateProjectionMatrix();

    // ---- grade ----
    const fl = (STORY.FLASHES || []).find(([x, , , d]) => t > x && t < x + d);
    grade.uniforms.flash.value = fl ? fl[1] * (1 - (t - fl[0]) / fl[3]) : 0;
    if (fl) grade.uniforms.flashCol.value.set(fl[2]);
    grade.uniforms.fade.value = Math.max(ramp(t, BT.end, BT.end + 0.6) * 0.95, 1 - ramp(t, 0, 0.6), shot.dip ? bump(lt, 0, shot.dip) * 0.9 : 0, shot.fadeIn ? 1 - ramp(lt, 0, shot.fadeIn) : 0);
    grade.uniforms.tint.value.setRGB(...S.tint);
    grade.uniforms.sat.value = S.sat;
    grade.uniforms.amount.value = S.vig;

    composer.render();
    // wait for the GPU, copy, check the copy is not empty, retry (frozen/black frames on the Mac GPU)
    const gl = renderer.getContext(); gl.finish();
    for (let k = 0; k < 4; k++) {
      out.globalAlpha = 1; out.fillStyle = '#000'; out.fillRect(0, 0, outCanvas.width, outCanvas.height); out.drawImage(glCanvas, 0, 0, outCanvas.width, outCanvas.height);
      const W = outCanvas.width, H = outCanvas.height; let sum = 0;
      for (const [fx, fy] of [[0.5, 0.2], [0.2, 0.8], [0.8, 0.5], [0.5, 0.95]]) { const p = out.getImageData(Math.floor(W * fx), Math.floor(H * fy), 1, 1).data; sum += p[0] + p[1] + p[2]; }
      if (sum > 0 || t < 0.9 || t > BT.end) break;
      gl.finish(); composer.render(); gl.finish();
    }
    if (captions) drawCaption(t);
    drawCard(t);
    out.getImageData(0, 0, 1, 1);   // sync point before the recorder takes the frame
  }

  return { renderAt, setSize, duration: STORY.DURATION, renderer, dbg: { STORY, scene, camera, world, fx, actors, bloom, bokeh, gtao, renderer, grade, THREE } };
}
