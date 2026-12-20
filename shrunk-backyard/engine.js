// Renderer for "Shrunk in the Backyard". The world (world.js) and the creatures/effects (fx.js) are built once;
// renderAt(t) is deterministic: everything is computed from t, never from the previous frame.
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
import { ease, clamp01, ramp, lerp, bump, v3, groundY, NS, GARAGE, ROOM } from './util.js';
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
const scaleAt = (sc, lt, dflt) => { if (sc === undefined) return dflt; if (typeof sc === 'function') return sc(lt); if (Array.isArray(sc)) return lerp(sc[0], sc[1], ease[sc[4] || 'io'](ramp(lt, sc[2], sc[3]))); return sc; };

export async function createFilm({ glCanvas, outCanvas, width, height, onProgress = () => {} }) {
  const renderer = new THREE.WebGLRenderer({ canvas: glCanvas, antialias: false, preserveDrawingBuffer: true, powerPreference: 'high-performance' });
  renderer.setPixelRatio(1);
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(44, width / height, 0.1, 12000);
  scene.fog = new THREE.Fog('#cfe2f2', 1500, 9000);

  const pmrem = new THREE.PMREMGenerator(renderer);
  scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
  const hemi = new THREE.HemisphereLight('#bfdcff', '#5a7a3a', 1.2); scene.add(hemi);
  const sun = new THREE.DirectionalLight('#fff0d6', 3.0);
  sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048); sun.shadow.bias = -0.0003; sun.shadow.normalBias = 0.04;
  scene.add(sun, sun.target);
  const sunDir = v3(-0.45, 0.78, 0.43).normalize();
  const fill = new THREE.DirectionalLight('#ffd8b0', 0.5); fill.position.set(400, 200, -600); scene.add(fill);
  const bulbL = new THREE.PointLight('#ffd890', 0, 700, 1.4); bulbL.position.set((GARAGE.x0 + GARAGE.x1) / 2 - 30, GARAGE.h - 50, (GARAGE.z0 + GARAGE.z1) / 2); scene.add(bulbL);
  const keyL = new THREE.PointLight('#fff0dd', 0, 200, 1.6); scene.add(keyL);   // a soft key near the actor in close tiny shots

  // ---------------- assets ----------------
  const loader = new GLTFLoader();
  const files = ['boy', 'grubbs', 'neighbour'];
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
    if (name === 'face' && face) {
      m.map = face.texture; m.transparent = true; m.alphaTest = 0.4; m.color.set('#ffffff');
      m.emissiveMap = face.glow; m.emissive.set('#ffffff'); m.emissiveIntensity = 3;
      m.polygonOffset = true; m.polygonOffsetFactor = -2; m.roughness = 0.6; m.metalness = 0;
    }
    m.needsUpdate = true;
  }
  function prep(root, face, tint, hide = []) {
    root.traverse(o => {
      if (!o.isMesh) return;
      const mats = Array.isArray(o.material) ? o.material : [o.material];
      const nm = mats.map(m0 => { const m = m0.clone(); dress(m, face); if (tint && tint[m.name]) m.color.set(tint[m.name]); if (hide.includes(m.name)) m.visible = false; return m; });
      o.material = Array.isArray(o.material) ? nm : nm[0];
      o.castShadow = true; o.receiveShadow = true; o.frustumCulled = !o.isSkinnedMesh;
    });
  }
  const tm = (kind, color, o = {}) => { const t = TEX[kind]; const m = new THREE.MeshStandardMaterial({ color, map: t.map, normalMap: t.normalMap, roughnessMap: t.roughnessMap, roughness: 1, ...o }); m.normalScale.setScalar(KINDS[kind].normal); return m; };
  const std = (color, o = {}) => new THREE.MeshStandardMaterial({ color, roughness: 0.7, ...o });
  const up = new THREE.Vector3(0, 1, 0);
  const radTex = (stops) => { const c = document.createElement('canvas'); c.width = c.height = 128; const g = c.getContext('2d'); const gr = g.createRadialGradient(64, 64, 0, 64, 64, 64);
    stops.forEach(([o, col]) => gr.addColorStop(o, col)); g.fillStyle = gr; g.fillRect(0, 0, 128, 128); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t; };
  const glowTex = radTex([[0, 'rgba(255,255,255,1)'], [0.2, 'rgba(255,255,255,0.7)'], [0.5, 'rgba(255,255,255,0.15)'], [1, 'rgba(255,255,255,0)']]);
  const softTex = radTex([[0, 'rgba(255,255,255,0.85)'], [0.5, 'rgba(255,255,255,0.4)'], [1, 'rgba(255,255,255,0)']]);

  const sunSprite = new THREE.Sprite(new THREE.SpriteMaterial({ map: null, color: '#fff6d8', transparent: true, depthWrite: false, fog: false }));
  // ---------------- world + effects ----------------
  const world = buildWorld({ scene, tm, std, TEX, glowTex, softTex });
  const fx = buildFx({ scene, world, tm, std, glowTex, softTex });
  sunSprite.material.map = glowTex; sunSprite.visible = false; scene.add(sunSprite);

  // ---------------- actors ----------------
  const actors = {};
  function addActor(key, src, faceOpts, tint, hide) {
    const root = SkeletonUtils.clone(src), face = new Face(faceOpts);
    prep(root, face, tint, hide); scene.add(root);
    const bones = {}; root.traverse(o => { if (o.isBone) bones[o.name] = o; });
    const rest = {}; for (const [n, b] of Object.entries(bones)) rest[n] = { q: b.quaternion.clone(), p: b.position.clone() };
    actors[key] = { root, bones, rest, face };
    return actors[key];
  }
  addActor('hero', loaded.boy.scene, {});
  addActor('grubbs', loaded.grubbs.scene, { moustache: true });
  // the neighbours (people in the jars): the mailman, the ice cream lady and the rest of the street
  const shirts = ['#2a4a8a', '#ffffff', '#c84a3a', '#4a8a5a', '#8a5ac8', '#e0a030', '#3a7ac8', '#d86a8a', '#6a6a72', '#a8c040'];
  const pantsC = ['#2a3a6a', '#f0d0e0', '#3a3a48', '#5a4a3a', '#2a2a30', '#4a5a7a'];
  const skins = ['#f0c8a0', '#c68e63', '#8d5a3b', '#f5d6b8', '#a86b45', '#e0b090'];
  const hairs = ['#3a2316', '#d8b060', '#1b1a20', '#a0522d', '#8a8a8a', '#e8d8b0'];
  const NN = 30;
  for (let i = 0; i < NN; i++) {
    const hat = i === 0 ? '#2a4a8a' : i === 1 ? '#ff8ac0' : ['#e04a3a', '#3a8ad8', '#f0c040'][i % 3];
    addActor('n' + i, loaded.neighbour.scene, { moustache: i % 5 === 2, lashes: i % 2 === 1 }, { cloth_shirt: shirts[i % 10], canvas_pants: pantsC[i % 6], skin: skins[i % 6], hair_dark: hairs[i % 6], plastic_hat: hat },
      (i < 2 || i % 4 === 3) ? [] : ['plastic_hat']);
  }
  const handOff = new THREE.Vector3(0, -1.85, -0.1);

  // hand props: the spray bottle
  const props = {}; let activeBottle = null;
  for (const key of ['grubbs', 'hero']) { const b = fx.makeBottle(); actors[key].bones.RightArm.add(b); b.position.copy(handOff); b.visible = false; props[key] = { 'bottle@RightArm': b }; }
  function showProps(shot, t) {
    activeBottle = null;
    for (const [key, a] of Object.entries(actors)) {
      const d = shot.actors[key]; const lt = t - shot.from;
      const list = d && d.prop && !(d.propUntil !== undefined && lt > d.propUntil) && !(d.propFrom !== undefined && lt < d.propFrom) ? [[d.prop, d.propArm || 'RightArm']] : [];
      const P = props[key] || (props[key] = {});
      const want = new Set(list.map(([k, arm]) => k + '@' + arm));
      for (const [k, arm] of list) { const id = k + '@' + arm; if (!P[id]) { P[id] = fx.makeBottle(); a.bones[arm].add(P[id]); P[id].position.copy(handOff); }
        const o = P[id]; o.rotation.set(d.propRot?.[0] || 0, d.propRot?.[1] || 0, d.propRot?.[2] || 0); if (!activeBottle || key === (shot.bottleOf || key)) activeBottle = o; }
      for (const [id, o] of Object.entries(P)) o.visible = want.has(id) && !!d;
    }
    if (shot.bottleOf && props[shot.bottleOf]) { const o = Object.values(props[shot.bottleOf]).find(o => o.visible); if (o) activeBottle = o; }
    if (activeBottle) { const sw = shot.sw; let k = 0; if (Array.isArray(sw)) k = lerp(sw[0], sw[1], ease.io(ramp(t - shot.from, sw[2], sw[3]))); else if (typeof sw === 'number') k = sw; activeBottle.userData.setSwitch(k);
      const sq = shot.squeeze; activeBottle.userData.squeeze(sq ? sq.reduce((m, s0) => Math.max(m, bump(t - shot.from, s0, s0 + 0.3)), 0) : 0); }
  }

  // ---------------- post ----------------
  const target = new THREE.WebGLRenderTarget(width, height, { type: THREE.HalfFloatType, samples: 4 });
  const composer = new EffectComposer(renderer, target);
  composer.addPass(new RenderPass(scene, camera));
  const gtao = new GTAOPass(scene, camera, width, height);
  gtao.updateGtaoMaterial({ radius: 0.9, distanceExponent: 1.5, thickness: 1.5, scale: 1.2, samples: 16 });
  gtao.updatePdMaterial({ lumaPhi: 10, depthPhi: 2, normalPhi: 3, radius: 3, rings: 2, samples: 16 });
  gtao.blendIntensity = 0.6; composer.addPass(gtao);
  { const r0 = gtao.render.bind(gtao); gtao.render = (...a) => { const hid = []; scene.traverse(o => { if (o.visible && (o.isSprite || o.isPoints || (o.isMesh && o.material && o.material.depthWrite === false))) { o.visible = false; hid.push(o); } }); r0(...a); for (const o of hid) o.visible = true; }; }
  const bokeh = new BokehPass(scene, camera, { focus: 14, aperture: 0.0008, maxblur: 0.0035 }); composer.addPass(bokeh);
  const bloom = new UnrealBloomPass(new THREE.Vector2(width, height), 0.4, 0.45, 0.92); composer.addPass(bloom);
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

  function rootPos(def, lt) {
    if (def.onBottle) { const B = props[def.onBottle.of || 'grubbs']['bottle@RightArm']; B.updateMatrixWorld(true); B.localToWorld(tmp2.set(...(typeof def.onBottle.off === 'function' ? def.onBottle.off(lt) : def.onBottle.off))); return [tmp2.x, tmp2.y, tmp2.z]; }
    if (def.onC?.part) { const P = fx.parts[def.onC.part]; P.updateMatrixWorld(true); const off = typeof def.onC.off === 'function' ? def.onC.off(lt) : (def.onC.off || [0, 0, 0]); P.localToWorld(tmp2.set(...off)); return [tmp2.x, tmp2.y, tmp2.z]; }
    if (def.onC) { const c = fx.C[def.onC.c]; c.G.updateMatrixWorld(true); const off = typeof def.onC.off === 'function' ? def.onC.off(lt) : (def.onC.off || [0, 0, 0]); const node = def.onC.node ? def.onC.node() : c.G; node.updateMatrixWorld(true); node.localToWorld(tmp2.set(...off)); return [tmp2.x, tmp2.y, tmp2.z]; }
    if (def.attachL) { const A = actors[def.attachL.key]; A.root.updateMatrixWorld(true); const l = typeof def.attachL.local === 'function' ? def.attachL.local(lt) : def.attachL.local; A.bones[def.attachL.bone || 'Torso'].localToWorld(tmp2.set(...l)); return [tmp2.x, tmp2.y, tmp2.z]; }
    if (def.jar !== undefined) { const J = world.jars[def.jar]; J.G.updateMatrixWorld(true); J.G.localToWorld(tmp2.set(0, 0.25, 0)); const o = def.jarOff || [0, 0, 0]; return [tmp2.x + o[0], tmp2.y + o[1], tmp2.z + o[2]]; }
    if (def.inJar) { const J = def.inJar; J.G.updateMatrixWorld(true); J.G.localToWorld(tmp2.set(0, 0.25, 0)); return [tmp2.x, tmp2.y, tmp2.z]; }
    let p = [def.pos[0], def.ground ? groundY(def.pos[0], def.pos[2]) + (def.pos[1] || 0) : def.pos[1], def.pos[2]];
    if (def.path) { const k = ease[def.path.e || 'io'](ramp(lt, def.path.from, def.path.to)); const tgt = def.path.p.slice(); if (def.ground && def.path.ground !== false) tgt[1] = groundY(tgt[0], tgt[2]) + (tgt[1] || 0);
      p = p.map((x, i) => lerp(x, tgt[i], k)); if (def.path.arc) p[1] += Math.sin(PI * k) * def.path.arc; }
    if (def.path2) { const k = ease[def.path2.e || 'io'](ramp(lt, def.path2.from, def.path2.to)); const tgt = def.path2.p.slice(); if (def.ground && def.path2.ground !== false) tgt[1] = groundY(tgt[0], tgt[2]) + (tgt[1] || 0);
      if (k > 0) p = p.map((x, i) => lerp(x, tgt[i], k)); if (def.path2.arc) p[1] += Math.sin(PI * k) * def.path2.arc; }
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
    let ry = def.rotY; if (typeof ry === 'function') ry = ry(t); if (def.onC?.yaw !== undefined) ry = fx.C[def.onC.c].G.rotation.y + def.onC.yaw;
    if (def.yawOfActor) ry += actors[def.yawOfActor].root.rotation.y;
    if (def.attachL?.yawOf) ry += actors[def.attachL.key].root.rotation.y;
    a.root.rotation.set(0, ry, 0);
    if (a.face) a.face.set(def.faces.reduce((f, [ft, n]) => (t >= ft ? n : f), def.faces[0][1]));
  }
  const curScale = {};
  function camAt(shot, lt) {
    const ks = shot.cam, a = ks[0], b = ks[ks.length - 1];
    const k = ease[shot.camEase || 'io'](clamp01((lt - a.t) / Math.max(0.01, b.t - a.t)));
    const Lr = (x, y) => x.map((vv, j) => vv + (y[j] - vv) * k);
    let pos = Lr(a.pos, b.pos), lk = Lr(a.look, b.look);
    const relKey = a.rel || a.relLive;
    if (relKey) {
      const def = shot.actors[relKey]; let ry = def.rotY; if (typeof ry === 'function') ry = ry(lt); if (a.noYaw) ry = 0;
      const cy = Math.cos(ry), sy = Math.sin(ry);
      let [ox, oy, oz] = rootPos(def, lt);
      if (a.relLive) { actors[relKey].bones.Root.getWorldPosition(tmp2); ox = tmp2.x; oz = tmp2.z; if (a.relY) oy = tmp2.y - 2.5 * (curScale[relKey] || 1); }
      const s = a.relScale ? (curScale[relKey] || 1) : 1;
      const tr = p => [ox + (p[0] * cy + p[2] * sy) * s, oy + p[1] * s, oz + (-p[0] * sy + p[2] * cy) * s];
      pos = tr(pos); lk = tr(lk);
    }
    const sh = shot.handheld ?? 1;
    pos[0] += Math.sin(lt * 1.3) * 0.03 * sh; pos[1] += Math.sin(lt * 1.7 + 1) * 0.02 * sh;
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
    out.lineWidth = size * 0.2; out.strokeStyle = c.villain ? '#1a2a00' : '#000'; out.strokeText(c.text, x, y);
    out.shadowColor = 'transparent'; out.fillStyle = c.color || (c.villain ? '#b8ff6a' : '#fff'); out.fillText(c.text, x, y);
    out.restore();
  }
  function drawCard(t) {
    const k = ramp(t, BT.card + 0.2, BT.card + 1.0);
    if (k <= 0) return;
    const Wd = outCanvas.width, size = Math.round(Wd * 0.085);
    out.save(); out.globalAlpha = k; out.textAlign = 'center'; out.textBaseline = 'middle';
    out.shadowColor = 'rgba(80,200,90,0.9)'; out.shadowBlur = size * 0.6;
    out.fillStyle = '#d8ffb8'; out.font = `800 ${Math.round(size * 1.15)}px Poppins, "Arial Black", sans-serif`;
    out.fillText('THE END', Wd / 2, outCanvas.height * 0.44);
    out.restore();
  }

  const shotAt = t => STORY.SHOTS.find(s => t >= s.from && t < s.to) || STORY.SHOTS[STORY.SHOTS.length - 1];
  const nozzleW = new THREE.Vector3(), nozzleDir = new THREE.Vector3();

  function renderAt(t, { captions = true } = {}) {
    const shot = shotAt(t);
    const lt = t - shot.from;
    const set = shot.set || 'yard';
    const shakeK = (shot.shake ? shot.shake.reduce((m, [a, b, amp]) => Math.max(m, bump(lt, a, b) * (amp ?? 1)), 0) : 0);

    // ---- creatures first (riders sit on them) ----
    const info = { mist: null, sparkle: null, jets: typeof shot.jets === 'function' ? shot.jets(lt) : (shot.jets ?? 0), bursts: [...(shot.bursts || [])], puffs: shot.puffs || [], knock: shot.knock };
    if (shot.knock !== undefined) info.bursts.push(...fx.fallBursts(shot.knock));
    world.update(t, { wind: shot.wind ?? 1, sprinkPop: shot.sprinkPop ?? clamp01((t - BT.click) / 0.15), sprinkTick: shot.sprinkTick ?? (t > BT.chch ? t - BT.chch : 0), waterLevel: typeof shot.water === 'function' ? shot.water(lt) : (shot.water ?? -3), night: shot.night ? shot.night(lt) : 0, pollen: set !== 'room' });
    fx.update(t, shot, lt, info);

    // ---- actors (anything held by another actor is placed last) ----
    const dep = k => { const d = shot.actors[k]; return d && (d.attachL || d.attach || d.onBottle) ? 1 : 0; };
    const order = Object.entries(actors).sort((x, y) => dep(x[0]) - dep(y[0]));
    for (const [key, a] of order) {
      const def = shot.actors[key];
      a.root.visible = !!def;
      if (!def) continue;
      const p = rootPos(def, lt);
      const s = scaleAt(def.scale, lt, key === 'grubbs' || key.startsWith('n') && def.big ? NS : 1); curScale[key] = s;
      a.root.position.set(...p); a.root.scale.setScalar(s);
      poseActor(a, def, lt);
      if (def.shudder) { a.root.position.x += Math.sin(t * 47) * def.shudder; a.root.rotation.z = Math.sin(t * 31) * def.shudder * 0.3; } else a.root.rotation.z = 0;
      a.root.updateMatrixWorld(true);
    }
    scene.updateMatrixWorld(true);
    showProps(shot, t);
    // mist from the bottle's nozzle (or a fixed point)
    if (shot.mist) { const M = shot.mist; let origin, dir;
      if (activeBottle && M.from !== 'fixed') { activeBottle.updateMatrixWorld(true); activeBottle.localToWorld(nozzleW.copy(activeBottle.userData.nozzle)); origin = nozzleW.clone(); activeBottle.localToWorld(nozzleDir.copy(activeBottle.userData.nozzle).add(v3(0, -1, 0))); dir = nozzleDir.sub(nozzleW).normalize(); }
      if (M.origin) origin = v3(...M.origin); if (M.dir) dir = v3(...M.dir); if (M.dirTo) dir = v3(...M.dirTo).sub(origin).normalize();
      if (origin && dir) info.mist = { ...M, origin, dir, t0: shot.from + M.t0, t1: shot.from + M.t1 }; }
    if (shot.sparkle) { const S = shot.sparkle; let c; if (typeof S.on === 'string') { actors[S.on].root.getWorldPosition(tmp); c = tmp.clone(); } else c = v3(...S.on); const sc = typeof S.on === 'string' ? (curScale[S.on] || 1) : 1;
      info.sparkle = { c, r: (S.r ?? 3) * sc, h: (S.h ?? 6) * sc, amt: typeof S.amt === 'function' ? S.amt(lt) : (S.amt ?? 1), size: (S.size ?? 0.4) * Math.sqrt(sc), col: S.col }; }
    if (info.mist || info.sparkle) fx.update(t, shot, lt, info);
    { const hj = shot.hideJars ? shot.hideJars(t) : null; world.jars.forEach((J, i) => { if (J.person < 0 && J.y > 100) return; J.G.visible = !(hj && hj.includes(i)); }); }        // second pass only to place the mist/sparkle uniforms

    // ---- lights per set ----
    const inGarage = set === 'garage', room = set === 'room';
    hemi.intensity = (inGarage ? 0.55 : room ? 0.6 : 1.25) * (shot.hemi ?? 1);
    hemi.color.set(inGarage ? '#e8d8c0' : '#bfdcff'); hemi.groundColor.set(inGarage ? '#4a4038' : room ? '#6a5040' : '#5a7a3a');
    sun.intensity = (inGarage ? 0.9 : room ? 0.0 : 3.0) * (shot.sunI ?? 1);
    fill.intensity = inGarage ? 0.15 : 0.5;
    bulbL.intensity = inGarage ? 3500 * (shot.bulb ?? 1) : 0;
    const wn = shot.winNight ? shot.winNight(lt) : 0;
    world.roomWin.light.intensity = room ? 8000 * (shot.winI ?? 1) * (1 - 0.8 * wn) : 0; world.roomWin.light.color.set(wn > 0.5 ? '#8aa8ff' : '#fff0d0');
    world.roomWin.sky.material.color.set('#a8d4ff').lerp(new THREE.Color('#0a1236'), wn);
    sunSprite.visible = !!shot.sunAt; if (shot.sunAt) { sunSprite.position.set(...shot.sunAt); sunSprite.scale.setScalar(shot.sunSize ?? 900); }
    scene.environmentIntensity = (inGarage ? 0.35 : room ? 0.5 : 0.75) * (shot.env ?? 1);
    bloom.strength = (shot.bloom ?? 0.3) * 0.45;
    renderer.toneMappingExposure = shot.exposure ?? (inGarage ? 1.0 : room ? 1.0 : 0.92);
    scene.fog.color.set(inGarage ? '#2a2420' : '#cfe2f2'); scene.fog.near = shot.fogNear ?? (inGarage ? 400 : 1500); scene.fog.far = shot.fogFar ?? (inGarage ? 2000 : 9000);
    if (shot.key) { keyL.intensity = shot.key[3] ?? 60; keyL.position.set(shot.key[0], shot.key[1], shot.key[2]); } else keyL.intensity = 0;

    // ---- camera ----
    const cam = camAt(shot, lt);
    const nodeOf = k => k === 'bottle' ? activeBottle : k.startsWith('p:') ? fx.parts[k.slice(2)] : k.startsWith('c:') ? fx.C[k.slice(2)].G : k.startsWith('j:') ? world.jars[+k.slice(2)].G : actors[k].bones.Head;
    if (shot.camRel) { let o; if (shot.camRel === 'bottle' || shot.camRel.startsWith('p:') || shot.camRel.startsWith('j:')) o = nodeOf(shot.camRel); else if (shot.camRel.startsWith('c:')) o = fx.C[shot.camRel.slice(2)].G; else o = actors[shot.camRel].bones.Head;
      o.getWorldPosition(tmp2); const yaw = shot.camRelRot ? (shot.camRel.startsWith('c:') ? o.rotation.y : actors[shot.camRel]?.root.rotation.y || 0) : 0, cy = Math.cos(yaw), sy = Math.sin(yaw);
      for (const k of ['pos', 'look']) { const [x, y, z] = cam[k]; cam[k] = [tmp2.x + x * cy + z * sy, tmp2.y + y, tmp2.z - x * sy + z * cy]; } }
    if (shot.lookAt) { const o = nodeOf(shot.lookAt); o.getWorldPosition(tmp2); if (shot.lookOff) tmp2.add(v3(...shot.lookOff)); const k = shot.lookK ?? 1; cam.look = cam.look.map((x, i) => lerp(x, tmp2.getComponent(i), k)); }
    tmp.set(...cam.pos); look.set(...cam.look);
    const shk = shakeK * (shot.shakeCam ?? 0.35);
    if (shk > 0) { tmp.x += Math.sin(t * 61) * shk; tmp.y += Math.cos(t * 53) * shk * 0.7; look.x += Math.sin(t * 47) * shk * 0.6; look.y += Math.cos(t * 41) * shk * 0.5; }
    camera.position.copy(tmp); camera.up.set(0, 1, 0); camera.lookAt(look);
    if (shot.roll) camera.rotateZ(typeof shot.roll === 'number' ? shot.roll : lerp(shot.roll[0], shot.roll[1], ramp(lt, 0, shot.to - shot.from)));
    camera.fov = cam.fov; camera.near = shot.near ?? Math.min(1, Math.max(0.15, tmp.distanceTo(look) * 0.04)); /* far looks: more depth precision, no z-fighting on far windows */ camera.far = shot.far ?? 12000;
    { const co = typeof window !== 'undefined' && window.__camOverride; if (co) { camera.position.set(...co.pos); camera.lookAt(...co.look); camera.fov = co.fov || camera.fov; } }
    camera.updateProjectionMatrix();
    world.U.proj.value = height / (2 * Math.tan(camera.fov * PI / 360));
    // focus for depth of field
    const hDef = shot.actors.hero;
    const focusKey = shot.focus === undefined ? (hDef ? 'hero' : Object.keys(shot.actors)[0]) : shot.focus;
    if (Array.isArray(focusKey)) tmp.set(...focusKey);
    else if (typeof focusKey === 'string' && /^(c|p|j):|^bottle$/.test(focusKey)) nodeOf(focusKey).getWorldPosition(tmp);
    else if (focusKey && actors[focusKey] && shot.actors[focusKey]) actors[focusKey].bones.Head.getWorldPosition(tmp); else tmp.copy(look);
    bokeh.enabled = shot.aperture !== 0;
    bokeh.uniforms.focus.value = camera.position.distanceTo(tmp);
    bokeh.uniforms.aperture.value = shot.aperture ?? 0.0008;
    gtao.enabled = shot.gtao !== false;
    const span = shot.span ?? 40;
    const fc = shot.shadowAt ? v3(...shot.shadowAt) : (shot.wide ? look.clone() : tmp.clone());
    sun.target.position.copy(fc); sun.position.copy(fc).addScaledVector(sunDir, Math.max(400, span * 4));
    Object.assign(sun.shadow.camera, { left: -span, right: span, top: span, bottom: -span, near: 1, far: Math.max(900, span * 9) });
    sun.shadow.camera.updateProjectionMatrix();

    // ---- grade ----
    const flashes = STORY.FLASHES || [];
    const fl = flashes.find(([x, , , d]) => t > x && t < x + d);
    grade.uniforms.flash.value = fl ? fl[1] * (1 - (t - fl[0]) / fl[3]) : 0;
    if (fl) grade.uniforms.flashCol.value.set(fl[2]);
    grade.uniforms.fade.value = Math.max(ramp(t, BT.end, BT.end + 0.6) * 0.95, 1 - ramp(t, 0, 0.6), shot.dip ? bump(lt, 0, shot.dip) * 0.9 : 0, shot.fadeIn ? 1 - ramp(lt, 0, shot.fadeIn) : 0);
    grade.uniforms.tint.value.setRGB(...(inGarage ? [1.04, 0.98, 0.92] : room ? [1.02, 1.0, 0.98] : [1.0, 1.0, 0.98]));
    grade.uniforms.sat.value = shot.sat ?? (inGarage ? 1.08 : 1.18);
    grade.uniforms.amount.value = inGarage ? 0.45 : 0.32;

    composer.render();
    // Copy the GL frame to the 2D canvas. On the Mac GPU this copy sometimes came back empty under load (a black frame, or the
    // previous frame with two captions on top of each other), so: wait for the GPU, copy, check, retry.
    const gl = renderer.getContext(); gl.finish();
    for (let k = 0; k < 4; k++) {
      out.globalAlpha = 1; out.fillStyle = '#000'; out.fillRect(0, 0, outCanvas.width, outCanvas.height); out.drawImage(glCanvas, 0, 0, outCanvas.width, outCanvas.height);
      const W = outCanvas.width, H = outCanvas.height; let sum = 0;
      for (const [fx, fy] of [[0.5, 0.2], [0.2, 0.8], [0.8, 0.5], [0.5, 0.95]]) { const p = out.getImageData(Math.floor(W * fx), Math.floor(H * fy), 1, 1).data; sum += p[0] + p[1] + p[2]; }
      if (sum > 0 || t < 0.9) break;
      gl.finish(); composer.render(); gl.finish();
    }
    if (captions) drawCaption(t);
    drawCard(t);
    out.getImageData(0, 0, 1, 1);   // sync point: the frame is complete before the recorder takes it
  }

  return { renderAt, setSize, duration: STORY.DURATION, renderer, dbg: { scene, camera, world, fx, actors, bloom, bokeh, gtao, renderer, grade, THREE } };
}
