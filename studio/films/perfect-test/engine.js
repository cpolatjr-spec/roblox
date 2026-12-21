// Renderer for "The Perfect Test". The world (world.js) and props/effects (fx.js) are built once; renderAt(t) is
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

// the 18 classmates: which model, hair/skin colours, size
export const EXTRAS = [
  ['oldkid', null, '#e8c0a0', 1.22], ['oldkid', null, '#c89878', 1.22], ['oldkid', null, '#f0c8a8', 1.22], ['oldkid', null, '#a87858', 1.22], ['oldkid', null, '#e0b090', 1.22], ['oldkid', null, '#d0a080', 1.22],
  ['kid', '#1a1410', '#c88a60', 1.12], ['kid', '#d8b060', '#f0c8a0', 1.12], ['kid', '#2a1a10', '#8a5a3a', 1.12], ['kid', '#a04a20', '#f0c8a0', 0.98], ['kid', '#3a2a1a', '#e0b090', 0.98], ['kid', '#101010', '#6a4028', 1.12],
  ['maya', '#e0b850', '#f0c8a0', 0.98], ['maya', '#6a2a14', '#e8b890', 1.1], ['maya', '#1a1418', '#8a5a3a', 1.1], ['maya', '#c04030', '#f0d0b0', 0.98], ['maya', '#3a2414', '#c89070', 1.1], ['maya', '#d8d0c0', '#f0c8a0', 0.98],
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
  const files = ['kid', 'maya', 'grimsby', 'oldkid', 'monitor'];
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
    const mats = {};
    root.traverse(o => {
      if (!o.isMesh) return;
      o.material = o.material.clone(); dress(o.material, face); mats[o.material.name] = o.material;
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

  // ---------------- actors ----------------
  const actors = {};
  function addActor(key, src, faceOpts) {
    const root = SkeletonUtils.clone(src), face = new Face(faceOpts);
    const mats = prep(root, face); scene.add(root);
    const bones = {}; root.traverse(o => { if (o.isBone) bones[o.name] = o; });
    const rest = {}; for (const [n, b] of Object.entries(bones)) rest[n] = { q: b.quaternion.clone(), p: b.position.clone() };
    actors[key] = { root, bones, rest, face, mats };
    return actors[key];
  }
  addActor('hero', loaded.kid.scene, {});
  addActor('maya', loaded.maya.scene, { lashes: true });
  addActor('grim', loaded.grimsby.scene, {});
  addActor('monitor', loaded.monitor.scene, { moustache: true });
  const extras = EXTRAS.map(([m, hair, skin, s], i) => {
    const a = addActor('x' + i, loaded[m].scene, { lashes: m === 'maya', moustache: m === 'oldkid' && i % 2 === 0 });
    for (const [n, mt] of Object.entries(a.mats)) { if (hair && n.startsWith('hair')) mt.color.set(hair); if (n === 'skin') mt.color.set(skin); }
    a.size = s; return a;
  });
  // the badge plate on Grimsby's jacket, the note for the hero's cheek
  actors.grim.bones.Torso.add(fx.badge); fx.badge.position.set(0.55, 1.3, 0.53);
  actors.hero.bones.Head.add(fx.faceNote); fx.faceNote.position.set(-0.36, 0.5, 0.64); fx.faceNote.rotation.set(0, -0.25, 0.2);
  const handOff = new THREE.Vector3(0, -1.85, -0.1);

  const props = {};
  function showProps(key, d, lt) {
    const a = actors[key];
    const list = d ? [].concat(d.prop && !(d.propUntil !== undefined && lt > d.propUntil) && !(d.propFrom !== undefined && lt < d.propFrom) ? [[d.prop, d.propArm || 'RightArm']] : [], d.prop2 && !(d.prop2From !== undefined && lt < d.prop2From) && !(d.prop2Until !== undefined && lt > d.prop2Until) ? [[d.prop2, 'LeftArm']] : []) : [];
    const P = props[key] || (props[key] = {});
    const want = new Set(list.map(([k, arm]) => k + '@' + arm));
    for (const [k, arm] of list) { const id = k + '@' + arm; if (!P[id]) { P[id] = fx.props[k](); } const o = P[id]; if (o.parent !== a.bones[arm]) a.bones[arm].add(o); o.position.copy(handOff); o.rotation.set(d.propRot?.[0] || 0, d.propRot?.[1] || 0, d.propRot?.[2] || 0); }
    for (const [id, o] of Object.entries(P)) o.visible = want.has(id) && !!d;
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
    let p = def.pos.slice();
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

  function renderAt(t, { captions = true } = {}) {
    const shot = shotAt(t);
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
      a.root.position.set(...p); a.root.scale.setScalar((def.scale || 1) * (a.size || 1));
      poseActor(a, def, lt);
      if (def.shudder) { a.root.position.x += Math.sin(t * 47) * def.shudder; }
      a.root.updateMatrixWorld(true);
      showProps(key, def, lt);
    }
    scene.updateMatrixWorld(true);
    fx.faceNote.visible = !!S.faceNote; fx.badge.visible = true;
    if (S.snap != null) { actors.hero.bones.RightArm.localToWorld(tmp.copy(handOff)); S.snapAt = tmp.clone(); }
    if (shot.after) shot.after(S, t, lt, { actors, fx, world });
    fx.update(t, S, { actors });
    // props with state: the paper Grimsby holds
    for (const P of Object.values(props)) for (const o of Object.values(P)) {
      if (o.userData.m && S.heldPaper) { const tx = fx.paperT(S.heldPaper); if (o.userData.m.map !== tx) { o.userData.m.map = tx; o.userData.m.needsUpdate = true; } }
      if (o.userData.km) { const tx = fx.paperT('key', S.keyP ?? 1); if (o.userData.km.map !== tx) { o.userData.km.map = tx; o.userData.km.needsUpdate = true; } } }

    // ---- camera ----
    const cam = camAt(shot, lt);
    if (shot.lookAt) { actors[shot.lookAt].bones.Head.getWorldPosition(tmp2); const k = shot.lookK ?? 1; cam.look = cam.look.map((x, i) => lerp(x, tmp2.getComponent(i), k)); }
    tmp.set(...cam.pos); look.set(...cam.look);
    const shk = (S.shake || 0) * (shot.shakeCam ?? 0.35);
    if (shk > 0) { tmp.x += Math.sin(t * 61) * shk; tmp.y += Math.cos(t * 53) * shk * 0.7; look.x += Math.sin(t * 47) * shk * 0.6; }
    camera.position.copy(tmp); camera.up.set(0, 1, 0); camera.lookAt(look);
    if (shot.roll) camera.rotateZ(typeof shot.roll === 'number' ? shot.roll : lerp(shot.roll[0], shot.roll[1], ease.io(ramp(lt, 0, shot.to - shot.from))));
    camera.fov = cam.fov; camera.near = shot.near ?? Math.min(0.5, Math.max(0.05, tmp.distanceTo(look) * 0.03)); camera.far = shot.far ?? 4000;
    { const co = typeof window !== 'undefined' && window.__camOverride; if (co) { camera.position.set(...co.pos); camera.lookAt(...co.look); camera.fov = co.fov || camera.fov; } }
    camera.updateProjectionMatrix();
    world.update(t, S, camera);

    // ---- lights ----
    const set = S.set, night = S.night;
    hemi.intensity = (set === 'ext' ? lerp(0.7, 1.5, S.sunny) : set === 'lib' ? 0.28 : set === 'hall' ? 0.8 + S.hallSun * 0.8 : 0.55 + 0.45 * S.roomLights) * (shot.hemi ?? 1);
    hemi.color.set(set === 'lib' ? '#5a70b0' : set === 'ext' ? (S.sunny > 0.5 ? '#d8e8ff' : '#a890c0') : night ? '#5a70b0' : '#f0e8d8');
    hemi.groundColor.set(set === 'ext' ? '#3a4a2a' : '#4a3424');
    scene.environmentIntensity = (set === 'lib' ? 0.12 : 0.3) * (shot.env ?? 1);
    scene.background.set(set === 'lib' ? '#04060e' : '#0a0a10');
    const fv = v => typeof v === 'function' ? v(lt) : v;
    bloom.strength = (fv(shot.bloom) ?? 0.5) * 0.5;
    bloom.threshold = shot.bloomT ?? (set === 'ext' && S.sunny > 0.5 ? 2.2 : set === 'lib' ? 1.3 : 2.0);
    renderer.toneMappingExposure = fv(shot.exposure) ?? (set === 'lib' ? 1.25 : set === 'ext' ? 1.05 : 1.1);
    scene.fog = set === 'ext' ? new THREE.Fog(S.sunny > 0.5 ? '#cfe0f0' : '#4a3a58', 120, 900) : set === 'lib' ? new THREE.FogExp2('#0a1020', 0.008) : null;
    const focusKey = shot.focus === undefined ? (shot.actors.hero ? 'hero' : Object.keys(shot.actors)[0]) : shot.focus;
    if (Array.isArray(focusKey)) tmp.set(...focusKey);
    else if (focusKey && actors[focusKey] && defs[focusKey]) actors[focusKey].bones.Head.getWorldPosition(tmp); else tmp.copy(look);
    keyL.position.copy(tmp).add(v3(0, 2.5, 0).add(camera.position.clone().sub(tmp).normalize().multiplyScalar(3)));
    keyL.intensity = shot.key ?? (set === 'lib' ? 6 : 10);
    keyL.color.set(set === 'lib' ? '#a8b8ff' : '#fff0dd');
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

    composer.render();
    const gl = renderer.getContext(); gl.finish();
    for (let k = 0; k < 4; k++) {
      out.globalAlpha = 1; out.fillStyle = '#000'; out.fillRect(0, 0, outCanvas.width, outCanvas.height); out.drawImage(glCanvas, 0, 0, outCanvas.width, outCanvas.height);
      const W = outCanvas.width, H = outCanvas.height; let sum = 0;
      for (const [fx_, fy] of [[0.5, 0.2], [0.2, 0.8], [0.8, 0.5], [0.5, 0.95]]) { const p = out.getImageData(Math.floor(W * fx_), Math.floor(H * fy), 1, 1).data; sum += p[0] + p[1] + p[2]; }
      if (sum > 0) break;
      gl.finish(); composer.render(); gl.finish();
    }
    if (captions) drawCaption(t);
    out.getImageData(0, 0, 1, 1);   // sync point: the frame is complete before the recorder takes it
  }

  return { renderAt, setSize, duration: STORY.DURATION, renderer, dbg: { scene, camera, world, fx, actors, extras, bloom, bokeh, gtao, renderer, grade, THREE } };
}
