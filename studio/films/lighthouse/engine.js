// Renderer for "The Lighthouse at the End of the World". The world (world.js) and the creatures/effects (fx.js) are
// built once; renderAt(t) is deterministic: every effect is computed from t, never from the previous frame.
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
import { ease, clamp01, ramp, lerp, bump, v3, rnd, groundY, waveH, TOWER, INT, UW, STEP_H, STEP_A, SHIP0, SHIP1, SHIPC } from './util.js';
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
  scene.background = new THREE.Color('#02040a');
  const camera = new THREE.PerspectiveCamera(44, width / height, 0.1, 6000);

  const pmrem = new THREE.PMREMGenerator(renderer);
  scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
  const hemi = new THREE.HemisphereLight('#5a78c0', '#10182a', 0.9); scene.add(hemi);
  const moon = new THREE.DirectionalLight('#a8c0ff', 1.4);             // moonlight
  moon.castShadow = true; moon.shadow.mapSize.set(2048, 2048); moon.shadow.bias = -0.0004; moon.shadow.normalBias = 0.05;
  scene.add(moon, moon.target);
  const moonDir = v3(-0.35, 0.7, 0.84).normalize();
  const seaGlow = new THREE.HemisphereLight('#1a3a50', '#20c0b0', 0);   // light from the glowing sea below
  scene.add(seaGlow);

  // ---------------- assets ----------------
  const loader = new GLTFLoader();
  const files = ['keeper', 'oldkeeper'];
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
    if (kind === 'glow') { m.emissive = m.color.clone(); m.emissiveIntensity = 2.2; }
    if (name === 'face' && face) {
      m.map = face.texture; m.transparent = true; m.alphaTest = 0.4; m.color.set('#ffffff');
      m.emissiveMap = face.glow; m.emissive.set('#ffffff'); m.emissiveIntensity = 3;
      m.polygonOffset = true; m.polygonOffsetFactor = -2; m.roughness = 0.6; m.metalness = 0;
    }
    m.needsUpdate = true;
  }
  function prep(root, face) {
    root.traverse(o => {
      if (!o.isMesh) return;
      o.material = o.material.clone(); dress(o.material, face);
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

  // ---------------- actors ----------------
  const actors = {};
  function addActor(key, src, faceOpts) {
    const root = SkeletonUtils.clone(src), face = new Face(faceOpts);
    prep(root, face); scene.add(root);
    const bones = {}; root.traverse(o => { if (o.isBone) bones[o.name] = o; });
    const rest = {}; for (const [n, b] of Object.entries(bones)) rest[n] = { q: b.quaternion.clone(), p: b.position.clone() };
    actors[key] = { root, bones, rest, face };
    return actors[key];
  }
  addActor('hero', loaded.keeper.scene, {});
  addActor('old', loaded.oldkeeper.scene, { moustache: false, stubble: false });
  const handOff = new THREE.Vector3(0, -1.85, -0.1);

  // hand props: lantern, key, paper, crystal, the keeper's lantern of stolen light
  const props = {};
  const makeProp = kind => kind === 'lantern' ? fx.heroLantern() : kind === 'key' ? fx.keyProp() : kind === 'paper' ? fx.paperProp() : kind === 'crystal' ? fx.crystal(0.45) : kind === 'klantern' ? fx.kLantern : new THREE.Group();
  function showProps(shot, t) {
    for (const [key, a] of Object.entries(actors)) {
      const d = shot.actors[key];
      const lt = t - shot.from; const list = d ? [].concat(d.prop && !(d.propUntil !== undefined && lt > d.propUntil) && !(d.propFrom !== undefined && lt < d.propFrom) ? [[d.prop, d.propArm || 'RightArm']] : [], d.prop2 && !(d.prop2From !== undefined && lt < d.prop2From) ? [[d.prop2, 'LeftArm']] : []) : [];
      const P = props[key] || (props[key] = {});
      const want = new Set(list.map(([k, arm]) => k + '@' + arm));
      for (const [k, arm] of list) { const id = k + '@' + arm; if (!P[id]) { P[id] = makeProp(k); P[id].traverse(o => { if (o.isMesh) o.castShadow = false; }); } const o = P[id]; if (o.parent !== a.bones[arm]) { a.bones[arm].add(o); } o.position.copy(handOff); o.rotation.set(d.propRot?.[0] || 0, d.propRot?.[1] || 0, d.propRot?.[2] || 0); }
      for (const [id, o] of Object.entries(P)) o.visible = want.has(id) && !!d;
    }
  }

  // ---------------- post ----------------
  const target = new THREE.WebGLRenderTarget(width, height, { type: THREE.HalfFloatType, samples: 4 });
  const composer = new EffectComposer(renderer, target);
  // NaN/Inf guard: one bad pixel (a light touching geometry, a degenerate normal) becomes a black or ghosted frame
  // once bloom spreads it, so every frame is cleaned before and after the GTAO/bokeh passes.
  const sanitize = () => new ShaderPass({ uniforms: { tDiffuse: { value: null } }, vertexShader: 'varying vec2 vUv; void main() { vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
    fragmentShader: `uniform sampler2D tDiffuse; varying vec2 vUv;
      bool bad(vec3 c) { return c.r != c.r || c.g != c.g || c.b != c.b || max(c.r, max(c.g, c.b)) > 6e4; }
      void main() { vec3 c = texture2D(tDiffuse, vUv).rgb;
        if (bad(c)) { vec2 tx = 1.0 / vec2(textureSize(tDiffuse, 0)); vec3 sum = vec3(0.0); float n = 0.0;
          for (int i = 1; i <= 4; i++) { float r = float(i * i); vec3 a = texture2D(tDiffuse, vUv + vec2(r, 0.0) * tx).rgb, b = texture2D(tDiffuse, vUv - vec2(r, 0.0) * tx).rgb, e = texture2D(tDiffuse, vUv + vec2(0.0, r) * tx).rgb, f = texture2D(tDiffuse, vUv - vec2(0.0, r) * tx).rgb;
            if (!bad(a)) { sum += min(a, vec3(64.0)); n += 1.0; } if (!bad(b)) { sum += min(b, vec3(64.0)); n += 1.0; } if (!bad(e)) { sum += min(e, vec3(64.0)); n += 1.0; } if (!bad(f)) { sum += min(f, vec3(64.0)); n += 1.0; } }
          c = n > 0.0 ? sum / n : vec3(0.05); }
        else { // a lone super-bright pixel (firefly) turns into a ring once the bokeh pass blurs it: clamp it to its neighbours
          vec2 tx = 1.0 / vec2(textureSize(tDiffuse, 0)); vec3 m = vec3(0.0);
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
    uniforms: { tDiffuse: { value: null }, amount: { value: 0.45 }, aspect: { value: width / height }, texel: { value: new THREE.Vector2(1 / width, 1 / height) }, sharpen: { value: 0.4 }, flash: { value: 0 }, fade: { value: 0 }, tint: { value: new THREE.Color(1, 1, 1) }, sat: { value: 1.12 }, flashCol: { value: new THREE.Color(1, 1, 1) }, uw: { value: 0 }, time: { value: 0 } },
    vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.); }',
    fragmentShader: `uniform sampler2D tDiffuse; uniform float amount, aspect, sharpen, flash, fade, sat, uw, time; uniform vec3 tint, flashCol; uniform vec2 texel; varying vec2 vUv;
      void main(){ vec2 uv = vUv + uw * vec2(sin(vUv.y * 30. + time * 2.) , cos(vUv.x * 25. + time * 1.7)) * 0.0015;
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

  // ---------------- boats, the ship, the stairs ----------------
  const boatM = { row: new THREE.Matrix4(), black: new THREE.Matrix4() };
  function placeBoat(B, def, lt, t, swell, key) {
    B.visible = !!def; if (!def) return;
    let [x, z] = def.pos; if (def.path) { const k = ease[def.path.e || 'io'](ramp(lt, def.path.from, def.path.to)); x = lerp(x, def.path.p[0], k); z = lerp(z, def.path.p[1], k); }
    if (def.posF) [x, z] = def.posF(lt, t);
    const h = waveH(x, z, t, swell), hx = waveH(x + 2, z, t, swell) - waveH(x - 2, z, t, swell), hz = waveH(x, z + 2, t, swell) - waveH(x, z - 2, t, swell);
    let ry = typeof def.ry === 'function' ? def.ry(lt, t) : def.ry ?? 0;
    B.position.set(x, h - 0.1, z); B.rotation.set(Math.atan(-hz * 0.25) * 0.8, ry, Math.atan(hx * 0.25) * 0.8, 'YXZ');
    if (def.rock) { B.rotation.z += Math.sin(t * 7) * def.rock; B.rotation.x += Math.cos(t * 6) * def.rock * 0.6; }
    const oars = B.userData.oars; const rate = def.rowRate ?? 0; const ph = t * rate;
    oars.forEach((o, i) => { const s = i ? 1 : -1; o.rotation.set(0, (def.oarsIn ? 1.2 * s : Math.sin(ph) * 0.6 * (rate ? 1 : 0)), rate ? (Math.cos(ph) * 0.25 - 0.1) * s : 0.15 * s); });
    B.updateMatrixWorld(true); boatM[key].copy(B.matrixWorld);
  }
  const shipPos = new THREE.Vector3();
  function rootPos(def, lt) {
    if (def.boat) { tmp2.set(...def.seat); tmp2.applyMatrix4(boatM[def.boat]); return [tmp2.x, tmp2.y, tmp2.z]; }
    if (def.onShip) { fx.shipStage.updateMatrixWorld(true); tmp2.set(...def.onShip); fx.shipStage.localToWorld(tmp2); return [tmp2.x, tmp2.y, tmp2.z]; }
    if (def.stair) { const s = def.stair, k = lerp(s.from, s.to, ease[s.e || 'lin'](ramp(lt, s.t0 ?? 0, s.t1 ?? 1))); const a = k * STEP_A, r = s.r ?? 3.5;
      return [INT.x + Math.cos(a) * r, k * STEP_H + 0.15, INT.z + Math.sin(a) * r]; }
    if (def.posF) return def.posF(lt);
    let p = [def.pos[0], def.ground ? groundY(def.pos[0], def.pos[2]) + (def.pos[1] || 0) : def.pos[1], def.pos[2]];
    if (def.path) { const k = ease[def.path.e || 'io'](ramp(lt, def.path.from, def.path.to)); const tgt = def.path.p.slice(); if (def.ground && def.path.ground !== false) tgt[1] = groundY(tgt[0], tgt[2]) + (tgt[1] || 0);
      p = p.map((x, i) => lerp(x, tgt[i], k)); if (def.path.arc) p[1] += Math.sin(PI * k) * def.path.arc; }
    return p;
  }
  function rotOf(def, lt) {
    if (def.stair) { const s = def.stair, k = lerp(s.from, s.to, ease[s.e || 'lin'](ramp(lt, s.t0 ?? 0, s.t1 ?? 1))), a = k * STEP_A; return Math.atan2(-Math.sin(a), Math.cos(a)) * -1 + (def.rotY || 0); }
    const base = typeof def.rotYF === 'function' ? def.rotYF(lt) : def.rotY || 0;
    if (def.boat) { const B = def.boat === 'row' ? world.rowboat : world.blackBoat; return base + B.rotation.y; }
    if (def.onShip) return base + fx.SHIP.rotation.y;
    return base;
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
    a.root.rotation.set(0, rotOf(def, t), 0);
    if (a.face) a.face.set(def.faces.reduce((f, [ft, n]) => (t >= ft ? n : f), def.faces[0][1]));
  }

  function camAt(shot, lt, t) {
    if (shot.camF) return shot.camF(lt, t, { actors, fx, world });
    const ks = shot.cam, a = ks[0], b = ks[ks.length - 1];
    const k = ease[shot.camEase || 'io'](clamp01((lt - a.t) / Math.max(0.01, b.t - a.t)));
    const Lr = (x, y) => x.map((vv, j) => vv + (y[j] - vv) * k);
    let pos = Lr(a.pos, b.pos), lk = Lr(a.look, b.look);
    const relKey = a.rel || a.relLive;
    if (relKey) {
      const def = shot.actors[relKey], ry = rotOf(def, lt), cy = Math.cos(ry), sy = Math.sin(ry);
      let [ox, oy, oz] = rootPos(def, lt);
      if (a.relLive) { actors[relKey].bones.Root.getWorldPosition(tmp2); ox = tmp2.x; oz = tmp2.z; if (a.relY) oy = tmp2.y - 2.5; }
      const tr = p => [ox + p[0] * cy + p[2] * sy, oy + p[1], oz - p[0] * sy + p[2] * cy];
      pos = tr(pos); lk = tr(lk);
    }
    pos[0] += Math.sin(lt * 1.3) * 0.03 * (shot.sway ?? 1); pos[1] += Math.sin(lt * 1.7 + 1) * 0.02 * (shot.sway ?? 1);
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
    out.lineWidth = size * 0.2; out.strokeStyle = c.villain ? '#1a0626' : '#000'; out.strokeText(c.text, x, y);
    out.shadowColor = 'transparent'; out.fillStyle = c.color || (c.villain ? '#d8a8ff' : '#fff'); out.fillText(c.text, x, y);
    out.restore();
  }
  function drawCard(t) {
    const k = ramp(t, BT.card + 0.2, BT.card + 1.0);
    if (k <= 0) return;
    const Wd = outCanvas.width, size = Math.round(Wd * 0.085);
    out.save(); out.globalAlpha = k; out.textAlign = 'center'; out.textBaseline = 'middle';
    out.shadowColor = 'rgba(255,200,90,0.9)'; out.shadowBlur = size * 0.6;
    out.fillStyle = '#ffe2a0'; out.font = `800 ${Math.round(size * 1.15)}px Poppins, "Arial Black", sans-serif`;
    out.fillText('THE END', Wd / 2, outCanvas.height * 0.42);
    out.restore();
  }

  // ---------------- the state of the world at time t ----------------
  const shotAt = t => STORY.SHOTS.find(s => t >= s.from && t < s.to) || STORY.SHOTS[STORY.SHOTS.length - 1];
  const fr = rnd(77); const FLASHES = []; for (let x = BT.came - 0.4; x < BT.explode - 1; x += 2.2 + fr() * 2.6) FLASHES.push([x, fr() < 0.5 ? Math.floor(fr() * 5) : -1, 0.3 + fr() * 0.4]);
  FLASHES.push([BT.hitL, 'main', 1]);
  const HUEB = ['blue', 'green', 'pink', 'gold'];
  function state(t, shot, lt) {
    const S = { set: shot.set || 'sea', camPos: camera.position };
    const stormIn = ramp(t, BT.storm - 0.5, BT.purple + 0.5), stormOut = ramp(t, BT.explode, BT.burn + 2);
    S.storm = stormIn * (1 - stormOut);
    S.swell = lerp(0.45, 2.3, S.storm);
    S.rain = S.storm;
    let flash = 0, far = -1, main = 0;
    for (const [x, k, a] of FLASHES) { const d = t - x; if (d >= 0 && d < 0.6) { const f = a * (d < 0.08 ? 1 : d < 0.14 ? 0.3 : d < 0.22 ? 0.8 : Math.exp(-(d - 0.22) * 9)); if (f > flash) flash = f; if (k === 'main') main = f; else if (k >= 0 && d < 0.3) far = k; } }
    S.flash = flash * (shot.flashK ?? 1); S.farBolt = far; S.mainBolt = main;
    S.dawn = ramp(t, BT.still - 3, BT.end) * 0.85; S.gold = ramp(t, BT.explode, BT.explode + 1) * (1 - ramp(t, BT.lit, BT.thousands)) ;
    const lightOut = t >= BT.shatter + 0.1 && t < BT.turnK + 0.2;
    S.lampOn = t < BT.out1 - 0.15 ? 1 : t < BT.ago ? 0 : (t < BT.shatter ? 1 : (t >= BT.turnK + 0.2 ? 1 : 0));
    if (t < BT.out1 + 0.2 && t > BT.out1 - 0.7) S.lampOn = (Math.sin(t * 60) > 0 ? 1 : 0.2) * (t < BT.out1 - 0.15 ? 1 : 0);
    if (t > BT.hitL && t < BT.shatter) S.lampOn = Math.sin(t * 45) > -0.2 ? 1.6 : 0.3;
    S.flare = bump(t, BT.turnK + 0.1, BT.turnK + 1.6) * 1.2 + bump(t, BT.explode - 0.1, BT.explode + 2.5) * 1.6;
    S.lensBroken = lightOut;
    S.beamK = S.lampOn * (t > BT.explode ? 1.8 : 1) + S.flare * 0.8;
    S.beamA = t * 0.55;
    if (t > BT.explode - 0.5) { const a0 = BT.explode * 0.55, hitA = Math.atan2(shipPos.x, shipPos.z); const k = ease.io(ramp(t, BT.sweep, BT.hitS)); S.beamA = t < BT.hitS ? lerp(a0 + (t - BT.explode) * 0.55, hitA, k) : hitA + Math.sin((t - BT.hitS) * 0.4) * 0.05 + Math.max(0, t - BT.burn - 3) * 0.4; }
    S.beamCol = '#ffd27a';
    S.winOn = (t < BT.shatter + 0.1 || t > BT.explode) ? 1 : 0;
    if (t < BT.ago) S.winOn = t < BT.out1 ? 1 : 0;
    const goneK = ramp(t, BT.black - 0.2, BT.gone + 0.6);
    S.glow = (t < BT.ago ? (t < BT.out1 ? 1 : 0.15) : t < BT.black ? 1 : 1 - goneK) * (1 - S.storm * 0.35);
    S.black = t < BT.ago ? 0 : goneK * (1 - ramp(t, BT.sweep, BT.lit + 1));
    S.rainbow = ramp(t, BT.lit - 0.5, BT.thousands + 0.5);
    S.fishK = t < BT.ago ? (t < BT.out1 ? 1 : 0) : 1 - goneK; S.jellyK = S.fishK;
    S.fireworks = ramp(t, BT.thousands - 0.4, BT.thousands + 3.5);
    S.shadowsK = t < BT.rose ? 0 : ramp(t, BT.rose, BT.hundreds + 1.2) * (t > BT.end ? 0 : 1);
    S.turnK = ramp(t, BT.turned, BT.turned + 1.6);
    S.shrink = ramp(t, BT.thousands - 0.4, BT.thousands + 1.6); if (S.shrink >= 1) S.shadowsK = 0;
    S.gather = ramp(t, BT.help - 0.2, BT.help + 3.5) * (1 - ramp(t, BT.chase, BT.chase + 1));
    S.sunk = t < BT.grabC ? 1 : 0;
    S.litK = (i, hue) => { if (t < BT.pour) return 0; const b = BT[HUEB[hue]], d = fx.shD[i].delay * 0.5; return ramp(t, b - 0.4 + d, b + 0.1 + d); };
    S.climbK = 0; S.climbT = 0;
    S.fogCol = new THREE.Color(S.set === 'uw' ? '#05202c' : '#0a1020').lerp(new THREE.Color('#2a0c34'), S.set === 'sea' ? S.storm * 0.6 : 0).lerp(new THREE.Color('#6a4a5a'), S.dawn * 0.6);
    // the black ship: sails in, chases, burns, sinks
    if (t >= BT.ship - 0.5 && t < BT.end) { const SH0 = SHIP0, SH1 = SHIP1; const k = ease.io(ramp(t, BT.ship - 0.5, BT.creatures + 2));
      let x = lerp(SH0[0], SH1[0], k), z = lerp(SH0[1], SH1[1], k); const kc = ease.io(ramp(t, BT.chase - 1, BT.explode));
      x = lerp(x, SHIPC[0], kc); z = lerp(z, SHIPC[1], kc);
      const sk = ramp(t, BT.sank - 0.3, BT.sank + 6);
      shipPos.set(x, 0, z);
      S.ship = { pos: shipPos.clone(), ry: Math.atan2(-x, -z) + 0.15, dy: -ease.in(sk) * 40 + waveH(x, z, t, S.swell) * 0.6, pitch: -sk * 0.5 + Math.sin(t * 0.7) * 0.03 * (1 + S.storm), roll: sk * 0.25 + Math.sin(t * 0.55) * 0.06 * (1 + S.storm) };
      S.shipP = shipPos; } else { S.ship = null; S.shipP = v3(0, 0, -9999); }
    S.burn = ramp(t, BT.hitS + 0.2, BT.burn + 2.8);
    S.lanternBroken = t > BT.crackL + 0.25; S.lanternShardsAt = null;
    S.darkSplash = t > BT.chase - 1 && t < BT.push;
    S.splashes = shot.splashes ? shot.splashes(t) : [];
    S.shots = shot.cannon ? shot.cannon(t) : null;
    S.holdLight = 0; S.cabinOpen = 0; S.hatchOpen = 0; S.boxOpen = 0; S.spareVisible = true;
    S.bigCrystal = null; S.bubbles = null; S.eel = null; S.boatShadow = null; S.follow = null; S.streams = null;
    if (shot.S) shot.S(S, t, lt, { actors, fx, world, shipPos });
    return S;
  }

  function renderAt(t, { captions = true } = {}) {
    const shot = shotAt(t);
    const lt = t - shot.from;
    camera.position.set(...camAt(shot, lt, t).pos);
    const S = state(t, shot, lt);

    // ---- boats first (actors sit in them) ----
    placeBoat(world.rowboat, shot.boats?.row, lt, t, S.swell, 'row');
    placeBoat(world.blackBoat, shot.boats?.black, lt, t, S.swell, 'black');
    if (!shot.boats?.row) { world.rowboat.visible = S.set === 'sea'; placeBoat(world.rowboat, { pos: [14, 39], ry: 0.12 }, lt, t, S.swell, 'row'); world.rowboat.visible = S.set === 'sea' && (t < BT.row || t > BT.steps); }
    // ---- fx (the ship's stage must be placed before actors stand on it) ----
    fx.update(t, S);
    // ---- actors ----
    for (const [key, a] of Object.entries(actors)) {
      const def = shot.actors[key];
      a.root.visible = !!def;
      if (!def) continue;
      const p = rootPos(def, lt);
      a.root.position.set(...p); a.root.scale.setScalar(def.scale || 1);
      poseActor(a, def, lt);
      if (def.shudder) { a.root.position.x += Math.sin(t * 47) * def.shudder; a.root.rotation.z = Math.sin(t * 31) * def.shudder * 0.3; } else a.root.rotation.z = 0;
      a.root.updateMatrixWorld(true);
    }
    scene.updateMatrixWorld(true);
    showProps(shot, t);
    // the keeper's lantern breaks: shards fly from where it was; streams of light come out
    if (shot.actors.old && fx.kLantern.parent) { fx.kLantern.getWorldPosition(tmp); if (S.lanternBroken) { S.lanternShardsAt = { t0: BT.crackL + 0.25, p: tmp.clone() }; } if (t > BT.pour - 0.6) S.streams = { t0: BT.pour - 0.5, from: tmp.clone() }; }
    if (!S.streams && t > BT.pour - 0.6 && t < BT.thousands + 2) { S.streams = { t0: BT.pour - 0.5, from: shipPos.clone().add(v3(0, 12, 0)) }; }
    if (shot.after) shot.after(S, t, lt, { actors, fx, world, tmp });
    fx.update(t, S);
    world.update(t, S, camera);

    // ---- lights ----
    const uw = S.set === 'uw', inside = S.set === 'int';
    hemi.intensity = (uw ? 0.3 : inside ? 0.35 : 0.7 + S.dawn * 0.6 + S.rainbow * 0.3 + S.flash * 0.7) * (1 - S.black * 0.35) * (shot.hemi ?? 1);
    hemi.color.set(S.storm > 0.3 ? '#6a4a9a' : '#5a78c0').lerp(new THREE.Color('#ffc8a0'), S.dawn);
    moon.intensity = (uw ? 0 : inside ? 0 : 1.3 * (1 - S.storm * 0.7) + S.flash * 2.5 + S.dawn * 1.2) * (shot.moonI ?? 1); moon.color.set('#a8c0ff').lerp(new THREE.Color('#ffd0a0'), S.dawn);
    seaGlow.intensity = S.set === 'sea' ? (S.glow * 0.9 + S.rainbow * 1.2) : 0; seaGlow.groundColor.set(S.rainbow > 0.3 ? '#d080ff' : '#20c0b0');
    scene.environmentIntensity = (uw ? 0.15 : 0.25) * (shot.env ?? 1);
    scene.background.set(uw ? '#04202c' : '#02040a');
    const fv = v => typeof v === 'function' ? v(lt) : v;
    bloom.strength = (fv(shot.bloom) ?? 0.5) * 0.5;
    renderer.toneMappingExposure = fv(shot.exposure) ?? (uw ? 1.2 : inside ? 1.1 : 1.15);
    scene.fog = uw ? new THREE.FogExp2('#05303c', 0.022) : (inside ? null : new THREE.Fog(S.fogCol, shot.fogNear ?? 220, shot.fogFar ?? 2400));

    // ---- camera ----
    const cam = camAt(shot, lt, t);
    if (shot.lookAt) { const o = shot.lookAt === 'ship' ? fx.shipStage : actors[shot.lookAt].bones.Head; o.getWorldPosition(tmp2); const k = shot.lookK ?? 1; cam.look = cam.look.map((x, i) => lerp(x, tmp2.getComponent(i), k)); }
    tmp.set(...cam.pos); look.set(...cam.look);
    const shakeK = Math.max(bump(t, BT.hitL - 0.05, BT.hitL + 0.9) * 0.8, bump(t, BT.slam, BT.slam + 0.5) * 0.5, bump(t, BT.eel, BT.eel + 1.2) * 0.6, bump(t, BT.explode - 0.1, BT.explode + 1.5) * 0.8,
      S.storm * 0.12 * (S.set === 'sea' ? 1 : 0), bump(t, BT.cannons, BT.cannons + 2.6) * 0.35, bump(t, BT.crack, BT.crack + 0.6) * 0.4) * (shot.shakeAmp ?? 1);
    const shk = shakeK * (shot.shakeCam ?? 0.35);
    if (shk > 0) { tmp.x += Math.sin(t * 61) * shk; tmp.y += Math.cos(t * 53) * shk * 0.7; look.x += Math.sin(t * 47) * shk * 0.6; }
    if (shot.boatCam && world.rowboat.visible) { tmp.y += Math.sin(t * 1.3) * 0.25 * (1 + S.storm * 2); }
    camera.position.copy(tmp); camera.up.set(0, 1, 0); camera.lookAt(look);
    if (shot.roll) camera.rotateZ(typeof shot.roll === 'number' ? shot.roll : lerp(shot.roll[0], shot.roll[1], ramp(lt, 0, shot.to - shot.from)));
    camera.fov = cam.fov; camera.far = shot.far ?? 6000; { const co = typeof window !== 'undefined' && window.__camOverride; if (co) { camera.position.set(...co.pos); camera.lookAt(...co.look); camera.fov = co.fov || camera.fov; } } camera.updateProjectionMatrix();
    world.update(t, S, camera);
    const focusKey = shot.focus === undefined ? (shot.actors.hero ? 'hero' : Object.keys(shot.actors)[0]) : shot.focus;
    if (Array.isArray(focusKey)) tmp.set(...focusKey);
    else if (focusKey && actors[focusKey] && shot.actors[focusKey]) actors[focusKey].bones.Head.getWorldPosition(tmp); else tmp.copy(look);
    bokeh.enabled = shot.aperture !== 0;
    bokeh.uniforms.focus.value = camera.position.distanceTo(tmp);
    bokeh.uniforms.aperture.value = shot.aperture ?? 0.0006;
    gtao.enabled = shot.gtao === true;
    const span = shot.wide ? 90 : 30;
    const fc = shot.wide ? look.clone() : tmp.clone();
    moon.target.position.copy(fc); moon.position.copy(fc).addScaledVector(moonDir, 160);
    Object.assign(moon.shadow.camera, { left: -span, right: span, top: span, bottom: -span, near: 1, far: 400 });
    moon.shadow.camera.updateProjectionMatrix();

    // ---- grade ----
    const flashes = [[BT.hitL, 0.5, '#e8e0ff', 0.35], [BT.explode, 0.9, '#fff4d8', 1.2], [BT.turnK + 0.1, 0.35, '#ffe8b0', 0.5], [BT.eel, 0.15, '#ffffff', 0.2], [BT.crackL + 0.25, 0.3, '#ffffff', 0.35]];
    const fl = flashes.find(([x, , , d]) => t > x && t < x + d);
    grade.uniforms.flash.value = fl ? fl[1] * (1 - (t - fl[0]) / fl[3]) : 0;
    if (fl) grade.uniforms.flashCol.value.set(fl[2]);
    grade.uniforms.fade.value = Math.max(ramp(t, BT.end, BT.end + 0.8) * 0.75, 1 - ramp(t, 0, 0.8), shot.dip ? bump(lt, 0, shot.dip) * 0.9 : 0, shot.fadeIn ? 1 - ramp(lt, 0, shot.fadeIn) : 0, (t > BT.out1 && t < BT.ago) ? 0.7 * ramp(t, BT.out1, BT.out1 + 0.2) * (1 - ramp(t, BT.ago - 0.4, BT.ago)) : 0);
    grade.uniforms.tint.value.setRGB(...(uw ? [0.85, 1.0, 1.05] : [0.98, 0.98, 1.04]));
    grade.uniforms.sat.value = 1.15 + S.rainbow * 0.1;
    grade.uniforms.amount.value = 0.42; grade.uniforms.uw.value = uw ? 1 : 0; grade.uniforms.time.value = t;

    composer.render();
    // Copy the GL frame to the 2D canvas. On the Mac GPU this copy sometimes came back empty under load (a black frame, or the
    // previous frame with two captions on top of each other), so: wait for the GPU, copy, check, retry.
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
    out.getImageData(0, 0, 1, 1);   // sync point: the frame is complete before the recorder takes it
  }

  return { renderAt, setSize, duration: STORY.DURATION, renderer, dbg: { scene, camera, world, fx, actors, bloom, bokeh, gtao, renderer, grade, THREE } };
}
