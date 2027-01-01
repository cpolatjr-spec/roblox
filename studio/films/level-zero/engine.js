// Renderer for "In This Town, Never Fight a LEVEL 0" (the anti-glitch engine of last-bus). The world (world.js) and props/effects (fx.js) are built once; renderAt(t) is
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
import { ease, clamp01, ramp, lerp, bump, v3, rnd, hash, comma, SETX } from './util.js';
import { buildWorld } from './world.js';
import { buildFx } from './fx.js';
import { dressBeast } from './beast.js';
import { buildNumbers } from './numbers.js';
import { buildDragon } from './dragon.js';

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
  scene.background = new THREE.Color('#0a0a10');
  const camera = new THREE.PerspectiveCamera(44, width / height, 0.1, 4000);
  const pmrem = new THREE.PMREMGenerator(renderer);
  scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
  const hemi = new THREE.HemisphereLight('#c8d0e8', '#3a2a20', 0.9); scene.add(hemi);
  const keyL = new THREE.PointLight('#fff0dd', 0, 30, 1.6); scene.add(keyL);       // soft fill near the focus actor in close shots
  const sun = new THREE.DirectionalLight('#ffe0b8', 2); sun.castShadow = true; sun.shadow.mapSize.set(4096, 4096); sun.shadow.bias = -0.0004; sun.shadow.normalBias = 0.05; scene.add(sun, sun.target);
  const rim = new THREE.DirectionalLight('#ffb0d0', 0.8); scene.add(rim, rim.target);              // from behind: outlines the characters

  // ---------------- assets ----------------
  const loader = new GLTFLoader();
  const OUTFITS = { boy: 'z_boy', voss: 'z_voss', vossp: 'z_vossplain', mom: 'z_mom', baker: 'z_baker', knight: 'z_steelk', elf: 'z_elf', dwarf: 'z_dwarf', witch: 'z_witch', gob: 'z_goblin', ogre: 'z_ogre' };
  const PROPS = ['broom', 'rusty', 'hammer', 'iceclub', 'horse'];
  const files = [...new Set([...Object.values(OUTFITS), 'z_villa', 'z_villb', 'z_gobhead', 'z_ogrehead', 'z_dragonhead', 'z_dragonwing', ...PROPS.map(p => 'z_' + p)])];
  const loaded = {}; let done = 0; const total = files.length + 1;
  const texP = loadTextureSets(Object.keys(KINDS), renderer.capabilities.getMaxAnisotropy()).then(t => { onProgress(++done / total); return t; });
  await Promise.all(files.map(f => new Promise((res, rej) => loader.load(`./${f}.json`, g => { loaded[f] = g; onProgress(++done / total); res(); }, undefined, rej))));
  const TEX = await texP;

  function dress(m, face) {
    const name = m.name || '', kind = name.split('_')[0], tk = kindFor(name);
    if (tk) { const t = TEX[tk]; m.map = t.map; m.normalMap = t.normalMap; m.roughnessMap = t.roughnessMap; m.normalScale.setScalar(KINDS[tk].normal); m.roughness = 1; m.metalness = 0; if (KINDS[tk].colored) m.color.set('#ffffff');
      if (name.startsWith('wood_ceil')) { m.map = m.roughnessMap = null; m.roughness = 0.62; m.normalScale.setScalar(0.15); m.color.set('#6a4226').multiplyScalar({ 0: 0.88, 1: 1, 2: 1.12 }[name.slice(-1)] || 1); } }
    if (kind === 'skin') { m.roughness = 0.6; m.metalness = 0; }
    if (kind === 'hair') { m.roughness = 0.4; m.metalness = 0; }
    if (kind === 'metal') { m.metalness = 1; m.roughness = 0.3; }
    if (kind === 'gloss') { m.roughness = 0.3; m.metalness = 0.1; }
    if (kind === 'beastskin' || kind === 'beast') m.roughness = 0.62;
    if (kind === 'ice') { m.roughness = 0.12; m.metalness = 0; m.emissive.copy(m.color).multiplyScalar(0.18); m.transparent = true; m.opacity = 0.86; }
    if (kind === 'horseeye') m.roughness = 0.1;
    if (kind === 'plastic') { m.roughness = 0.35; m.metalness = 0; }
    if (kind === 'glow') { m.emissive = m.color.clone(); m.color.set('#000000'); m.emissiveIntensity = 1.5; }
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
  const fx = buildFx({ scene, glowTex, softTex });
  const dragon = buildDragon({ scene, headModel: loaded.z_dragonhead.scene, wingModel: loaded.z_dragonwing.scene, glowTex }), num = buildNumbers(scene);
  const wsTmp = new THREE.Vector3(); const glowSprites = []; scene.traverse(o => { if (o.isSprite && o.material.blending === THREE.AdditiveBlending) glowSprites.push(o); });
  // glow points never grow past ~6% of the frame height (a spark next to the lens used to white out the whole frame)
  scene.traverse(o => { if (o.isPoints && o.material && o.material.sizeAttenuation !== false) { o.material.onBeforeCompile = sh => {
    sh.vertexShader = sh.vertexShader.replace('#include <fog_vertex>', 'gl_PointSize = min(gl_PointSize, scale * 0.12);\n#include <fog_vertex>'); }; o.material.needsUpdate = true; } });

  // ---------------- actors ----------------
  const actors = {};
  function addActor(key, src, faceOpts) {
    const root = SkeletonUtils.clone(src), face = new Face(faceOpts);
    const mats = prep(root, face); scene.add(root);
    for (const m of Object.values(mats)) m.userData.c0 = m.color.clone();
    const bones = {}; root.traverse(o => { if (o.isBone) bones[o.name] = o; });
    const rest = {}; for (const [n, b] of Object.entries(bones)) rest[n] = { q: b.quaternion.clone(), p: b.position.clone() };
    actors[key] = { root, bones, rest, face, mats };
    return actors[key];
  }
  const LASH = { mom: 1, elf: 1, witch: 1, xb: 1, xd: 1, xf: 1, xh: 1 };
  for (const [k, f] of Object.entries(OUTFITS)) addActor(k, loaded[f].scene, { lashes: !!LASH[k] });
  const extras = [];                                                                          // the people of the town: two models, recoloured
  [['xa', 'villa'], ['xb', 'villb'], ['xc', 'villa', '#7a3a2c', '#d8a878', '#3a241a', '#d8b060'], ['xd', 'villb', '#2f7a6a', '#8a5a3c', '#1c1414'], ['xe', 'villa', '#3c5a8a', '#a8704c', '#5a3a20', '#c84a3a'], ['xf', 'villb', '#c07a2c', '#e8b890', '#7a2c1c'], ['xg', 'villa', '#5a3a78', '#e8bc98', '#c89a50', '#4a8a6a'], ['xh', 'villb', '#a83a5a', '#c08a60', '#2a1a28']].forEach(([k, m, robe, skin, hair, mantle]) => { const a = addActor(k, loaded['z_' + m].scene, { lashes: !!LASH[k] }); extras.push(a); if (!robe) return;
    const main = m === 'villa' ? 'cloth_3f7a5a' : 'cloth_4a6aa0'; for (const [n, c] of [[main, robe], ['cloth_c88a3c', m === 'villa' ? mantle : null], ['skin', skin], ['hair_main', hair]]) if (c && a.mats[n]) { a.mats[n].color.set(c); a.mats[n].userData.c0 = a.mats[n].color.clone(); } });
  // sculpted heads of the monsters
  for (const [k, h_, eye] of [['gob', 'z_gobhead', '#ffd020'], ['ogre', 'z_ogrehead', '#60f0ff']]) { const a = actors[k], h = loaded[h_].scene.clone(true), H = dressBeast(h, { eye, emberCol: k === 'gob' ? '#ff7a18' : '#40c0ff', ember: k === 'gob' ? 0.6 : 1.6 }); h.position.y = 4.62; a.root.add(h); a.root.updateMatrixWorld(true); a.bones.Head.attach(h); a.head = H; }
  // ---- props: def.prop = [{ n, hand, rot | to, up, s, sy, off }] in a hand, S.props = [{ n, p, rot, s }] standing free ----
  //   rot = orientation in the character's own frame (or fn(lt)); to = a point in the set the prop's tip aims at; neither = fixed to the arm (points forward when the arm hangs, up when it reaches forward)
  const props = {}; for (const n of PROPS) { const o = loaded['z_' + n].scene; prep(o, null); const g = new THREE.Group(); g.add(o); g.visible = false; scene.add(g); props[n] = g; }
  const handP = new THREE.Vector3(), qI = new THREE.Quaternion(), ARMQ = new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().makeBasis(new THREE.Vector3(0, -1, 0), new THREE.Vector3(0, 0, 1), new THREE.Vector3(-1, 0, 0)));
  function giveProps(a, def, lt) { for (const w of [].concat(def.prop || [])) { const o = props[w.n], b = a.bones[w.hand === 'L' ? 'LeftArm' : 'RightArm'], sc = a.root.scale.x * (w.s || 1); b.updateWorldMatrix(true, false); handP.set(0, -1.62, 0.05); b.localToWorld(handP); o.visible = true;
      const f = x => typeof x === 'function' ? x(lt) : x;
      if (w.to) { const p = f(w.to); tmp2.set(p[0] + setX, p[1], p[2]).sub(handP).normalize(); o.quaternion.setFromUnitVectors(up, tmp2); }
      else if (w.rot) { a.root.getWorldQuaternion(qI); o.quaternion.setFromEuler(e.set(...f(w.rot), 'YXZ')).premultiply(qI); }
      else { b.getWorldQuaternion(qI); o.quaternion.copy(qI).multiply(ARMQ); }
      tmp2.set(0, f(w.up) || 0, 0).applyQuaternion(o.quaternion).multiplyScalar(sc); o.position.copy(handP).add(tmp2); o.scale.set(sc, sc * (f(w.sy) ?? 1), sc); if (w.reach) o.scale.y = handP.distanceTo(tmp2.set(f(w.to)[0] + setX, f(w.to)[1], f(w.to)[2])) / 5.2 * f(w.reach); } }
  // ---- ice blocks round frozen people: def.ice = fn(lt) 0..1 ----
  const blocks = Array.from({ length: 12 }, (_, i) => { const g = new THREE.IcosahedronGeometry(1, 1), p = g.attributes.position; for (let j = 0; j < p.count; j++) { const x = p.getX(j), y = p.getY(j), z = p.getZ(j), k = 0.86 + 0.3 * hash(Math.round((x + 2) * 50) + i * 7, Math.round((y + 2) * 50) + Math.round((z + 2) * 31)); p.setXYZ(j, x * k * 2.35, (y * k + 0.95) * 3.0, z * k * 1.75); } g.computeVertexNormals(); const o = new THREE.Mesh(g, world.ICE); o.visible = false; o.renderOrder = 3; scene.add(o); return o; }); let nBlock = 0;
  const icy = new THREE.Color('#9ad4f0'); function freeze(a, k) { if (a.iceNow === k) return; a.iceNow = k; for (const [n, m] of Object.entries(a.mats)) { if (n === 'face' || !m.userData.c0) continue; m.color.copy(m.userData.c0).lerp(icy, 0.62 * k); } }

  // grey 0..1: the colour drains out of a passenger
  const greyC = new THREE.Color();
  function drain(a, g) { if ((a.greyNow || 0) === g) return; a.greyNow = g; for (const [n, m] of Object.entries(a.mats)) { if (n === 'face' || !m.userData.c0) continue; const c = m.userData.c0, l = (c.r * 0.3 + c.g * 0.59 + c.b * 0.11) * 0.75 + 0.05; m.color.copy(c).lerp(greyC.setRGB(l * 0.86, l * 0.97, l * 1.12), g); } }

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
        c = clamp(c, vec3(0.0), vec3(64.0)); gl_FragColor = vec4(c * min(1.0, 9.0 / max(9.0, max(c.r, max(c.g, c.b)))), 1.0); }` });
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

  let setX = 0;                                             // actors and cameras are written in the coordinates of their set
  function rootPos(def, lt) { const p = rootPos0(def, lt).slice(); p[0] += setX; return p; }
  function rootPos0(def, lt) {
    if (def.posF) return def.posF(lt);
    let p = (def.pos || [0, 0, 0]).slice();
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
    if (def.freezeAt !== undefined) t = Math.min(t, def.freezeAt);
    const br = Math.sin(t * (def.breath || 2.4) + (def.idx || 0) * 1.7) * (def.breathAmp || 0.025);
    pose.Torso[0] += br * 0.4; pose.LeftArm[2] += br; pose.RightArm[2] -= br;
    for (const n of BONES) a.bones[n].quaternion.copy(a.rest[n].q).multiply(q.setFromEuler(e.set(...pose[n], 'YXZ')));
    const r = a.bones.Root;
    r.quaternion.copy(a.rest.Root.q).multiply(qy.setFromAxisAngle(up, pose.rotY)).multiply(q.setFromEuler(e.set(pose.rotX, 0, pose.rotZ, 'YXZ')));
    r.position.copy(a.rest.Root.p); r.position.x += pose.x; r.position.y += pose.y; r.position.z += pose.z;
    a.root.rotation.set(0, rotOf(def, t), 0);
    if (a.face) a.face.set(def.faces.reduce((f, [ft, n]) => (t >= ft ? n : f), def.faces[0][1]), !!def.blink && ((t + (def.idx || 0) * 0.7 + 0.9) % 1.9) < 0.11);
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
    const S = STORY.baseState(t); S.t = t;
    S.set = shot.set || S.set || 'town';
    if (shot.S) shot.S(S, t, lt);
    return S;
  }

  // ---- steady camera (anti-glitch) ----
  // The lens guards (push-back from heads/bodies, hiding crowd extras in the line of sight) and cameras tied to live
  // bones (relLive, lookAt) used to be solved per frame, so the camera could jump 1-8 units in one frame and extras
  // popped in and out. Now each shot is probed at 30 Hz first (layout only, no drawing): the push-back follows a smooth
  // envelope of the probes (never closer than any nearby probe needed), bone-tied cameras are lightly smoothed, and an
  // extra that would block the lens at any moment of the shot stays hidden for the whole shot. Still a pure function of t.
  const camCache = new Map(), PROBE_HZ = 30;
  function camPlan(shot) {
    let C = camCache.get(shot); if (C) return C;
    const dur = Math.max(0, shot.to - shot.from), n = Math.max(2, Math.ceil(dur * PROBE_HZ) + 1), P = [];
    for (let i = 0; i < n; i++) P.push(drawAt(shot.from + Math.min(dur - 1e-4, i / PROBE_HZ), { probe: true }));
    const at = (arr, lt, sig, win = 0) => {             // gaussian-smoothed (optionally running-max) sample at lt
      const f = lt * PROBE_HZ, r = Math.ceil(3 * sig * PROBE_HZ) + Math.ceil(win * PROBE_HZ); let w = 0, acc = null;
      for (let i = Math.max(0, Math.floor(f) - r); i <= Math.min(arr.length - 1, Math.ceil(f) + r); i++) {
        let v = arr[i];
        if (win > 0) { v = -Infinity; const k = Math.ceil(win * PROBE_HZ); for (let j = Math.max(0, i - k); j <= Math.min(arr.length - 1, i + k); j++) v = Math.max(v, arr[j]); }
        const g = sig > 0 ? Math.exp(-0.5 * ((i - f) / (sig * PROBE_HZ)) ** 2) : (Math.abs(i - f) < 0.5 ? 1 : 0); if (g < 1e-4) continue;
        if (typeof v === 'number') acc = (acc ?? 0) + v * g; else { acc = acc || v.map(() => 0); v.forEach((x, j) => acc[j] += x * g); }
        w += g; }
      return w ? (typeof acc === 'number' ? acc / w : acc.map(x => x / w)) : arr[Math.min(arr.length - 1, Math.round(f))]; };
    // cameras that follow live bones or a custom camF (which may step, e.g. stair by stair) get smoothed; plain key cameras stay exact
    const sig = shot.camF ? 0.08 : (shot.lookAt || shot.cam?.[0]?.relLive) ? 0.05 : 0;
    const hide = new Set(P.flatMap(p => p.hid)), B_ = P.map(p => p.base), K_ = P.map(p => p.look), D_ = P.map(p => p.d);
    C = { hide, push: lt => at(D_, lt, 0.12, 0.25),
      base: sig ? lt => at(B_, lt, sig) : null, look: sig ? lt => at(K_, lt, sig) : null };
    // motion blur where the picture moves fast (60 fps alone strobes: floors racing past, whip pans): how far the image
    // slides per frame, as a share of the frame height, from the probes' view direction turn + parallax
    const fast = P.map((p, i) => { const q = P[Math.min(P.length - 1, i + 1)], r = P[Math.max(0, i - 1)]; if (q === r) return 0;
      const dir = x => { const v = x.look.map((l, j) => l - x.base[j]); const n = Math.hypot(...v) || 1; return v.map(c => c / n); };
      const a = dir(q), b = dir(r), ang = Math.acos(Math.min(1, a.reduce((s_, c, j) => s_ + c * b[j], 0)));
      const pos = x => { const v = x.look.map((l, j) => l - x.base[j]); const n = Math.hypot(...v) || 1; return x.base.map((c, j) => c - v[j] / n * x.d); };
      const pq = pos(q), pr = pos(r), dist = Math.max(1, Math.hypot(...p.look.map((l, j) => l - p.base[j])) + p.d);
      const mv = Math.hypot(...pq.map((c, j) => c - pr[j])) / dist;
      return (ang + mv) / ((P.indexOf(q) - P.indexOf(r)) / PROBE_HZ * 60) / (p.fov * PI / 180); });
    C.blur = lt => { if (typeof shot.blur === 'number') return shot.blur; if (shot.blur === false) return 1;
      const i = Math.min(fast.length - 1, Math.max(0, Math.round(lt * PROBE_HZ))), f = fast[i]; return f > 0.04 || P[i].fly ? 5 : f > 0.015 ? 3 : 1; };   // a flying wand whips across the lens
    camCache.set(shot, C); return C;
  }

  const fogs = {}; let sunShot = null; const sunAt = v3();
  function drawAt(t, { captions = true, probe = false, alpha = 1 } = {}) {
    const shot = shotAt(t);
    const plan = probe || shot.steady === false ? null : camPlan(shot);   // probes first: they move the actors around
    const lt = t - shot.from;
    const S = state(t, shot, lt); setX = SETX[S.set];
    // ---- actors ----
    for (const o of Object.values(props)) o.visible = false; for (const o of blocks) o.visible = false; nBlock = 0;
    const defs = { ...shot.actors, ...(shot.cast ? shot.cast(t, lt, S) : {}) };
    for (const [key, a] of Object.entries(actors)) {
      const def = defs[key];
      a.root.visible = !!def;
      if (!def) continue;
      const p = rootPos(def, lt);
      a.root.position.set(...p); a.root.scale.setScalar(def.scaleF ? def.scaleF(lt) : (def.scale || 1));
      poseActor(a, def, lt); const ice = def.ice ? clamp01(typeof def.ice === 'function' ? def.ice(lt) : def.ice) : 0; if (def.grey || a.greyNow) drain(a, typeof def.grey === 'function' ? def.grey(lt) : def.grey || 0); if (!def.grey) freeze(a, ice);
      if (a.head) a.head.jaw.rotation.x = def.jaw ? def.jaw(lt) : 0.12;
      if (ice > 0 && nBlock < blocks.length) { const o = blocks[nBlock++], s_ = a.root.scale.x; o.visible = true; o.position.copy(a.root.position); o.rotation.y = nBlock * 1.3; o.scale.set(s_ * (0.7 + 0.3 * ice), s_ * Math.max(0.02, ease.out(ice)), s_ * (0.7 + 0.3 * ice)); }
      if (def.shudder) { a.root.position.x += Math.sin(t * 47) * def.shudder; }
      if (def.tilt) { const q_ = typeof def.tilt === 'function' ? def.tilt(lt) : def.tilt; a.root.rotation.set(q_[0], a.root.rotation.y, q_[1], 'YXZ'); }
      a.root.updateMatrixWorld(true);
    }
    scene.updateMatrixWorld(true);
    for (const [key, a] of Object.entries(actors)) if (defs[key]?.prop) giveProps(a, defs[key], lt);
    for (const w of S.props || []) { const o = props[w.n]; o.visible = true; o.position.set(w.p[0] + setX, w.p[1], w.p[2]); o.rotation.set(...(w.rot || [0, 0, 0]), 'YXZ'); o.scale.setScalar(w.s || 1); }
    fx.update(t, S, { actors, world });
    const chest = dragon.update(t, probe ? null : S.drag, setX);
    scene.updateMatrixWorld(true);

    // ---- camera ----
    const cam = camAt(shot, lt);
    { const X = SETX[S.set]; if (!shot.cam?.[0]?.rel && !shot.cam?.[0]?.relLive && !shot.abs) { cam.pos[0] += X; cam.look[0] += X; } }
    if (shot.lookAt) { actors[shot.lookAt].bones.Head.getWorldPosition(tmp2); const k = shot.lookK ?? 1; cam.look = cam.look.map((x, i) => lerp(x, tmp2.getComponent(i), k)); }
    tmp.set(...cam.pos); look.set(...cam.look);
    const base = tmp.clone();
    // keep the lens out of heads and bodies: push the camera back along its view line
    if (shot.minD !== 0) for (let it = 0; it < 60; it++) { let worst = 0;
      for (const [key, a] of Object.entries(actors)) { if (!defs[key] || !a.root.visible) continue; const sc = a.root.scale.x;
        for (const [bn, r] of [['Head', 3.4], ['Torso', 2.6]]) { const b = a.bones[bn]; if (!b) continue; b.getWorldPosition(tmp2); const need = r * sc * (shot.minD ?? 1) - tmp.distanceTo(tmp2); if (need > worst) worst = need; }
        // a face near the middle of the frame always shows the whole head and some shoulders (no hair cut off)
        a.bones.Head.getWorldPosition(tmp2); tmp2.y += 0.6 * sc; const dh = tmp.distanceTo(tmp2); const vA = tmp2.clone().sub(tmp).normalize(), vL = look.clone().sub(tmp).normalize();
        const c0 = Math.cos(cam.fov * PI / 180 * 0.55), c1 = Math.cos(cam.fov * PI / 180 * 0.3), w = Math.min(1, Math.max(0, (vA.dot(vL) - c0) / (c1 - c0)));
        if (w > 0) { const need = w * ((shot.frameH ?? 5.2) * sc / (2 * Math.tan(cam.fov * PI / 360)) - dh); if (need > worst) worst = need; } }
      if (worst <= 0.01) break; tmp2.copy(tmp).sub(look); if (tmp2.lengthSq() < 1e-6) tmp2.set(0, 0, 1); tmp.addScaledVector(tmp2.normalize(), Math.min(1.0, worst + 0.02)); }
    // crowd extras never block the lens: hide any extra right next to the camera or standing in the line of sight
    const hid = [];
    if (shot.minD !== 0) { const dir = look.clone().sub(tmp), dl = dir.length(); dir.normalize();
      for (const [key, a] of Object.entries(actors)) { if (!key.startsWith('x') || !a.root.visible) continue; a.bones.Torso.getWorldPosition(tmp2); tmp2.y += 1;
        const rel = tmp2.clone().sub(tmp), along = rel.dot(dir), lat = rel.addScaledVector(dir, -along).length();
        if (tmp.distanceTo(tmp2) < 5 || (along > 0 && along < Math.min(dl - 1.5, 9) && lat < 1.8)) { if (!plan) a.root.visible = false; hid.push(key); } } }
    if (probe) return { base: base.toArray(), look: look.toArray(), d: tmp.distanceTo(base), hid, fov: cam.fov, fly: !!S.fast };
    if (plan) {   // steady camera: smooth push-back envelope, smoothed bone-tied cameras, extras hidden for the whole shot
      if (plan.base) base.fromArray(plan.base(lt)); if (plan.look) look.fromArray(plan.look(lt));
      tmp2.copy(base).sub(look); if (tmp2.lengthSq() < 1e-6) tmp2.set(0, 0, 1);
      tmp.copy(base).addScaledVector(tmp2.normalize(), plan.push(lt));
      for (const key of plan.hide) if (actors[key]) actors[key].root.visible = false; }
    const shk = (S.shake || 0) * (shot.shakeCam ?? 0.35);
    if (shk > 0) { tmp.x += Math.sin(t * 61) * shk; tmp.y += Math.cos(t * 53) * shk * 0.7; look.x += Math.sin(t * 47) * shk * 0.6; }
    camera.position.copy(tmp); camera.up.set(0, 1, 0); camera.lookAt(look);
    if (shot.roll) camera.rotateZ(typeof shot.roll === 'number' ? shot.roll : lerp(shot.roll[0], shot.roll[1], ease.io(ramp(lt, 0, shot.to - shot.from))));
    camera.fov = cam.fov; camera.near = shot.near ?? Math.min(2.5, Math.max(0.05, tmp.distanceTo(look) * 0.03)); camera.far = shot.far ?? 4000;
    { const co = typeof window !== 'undefined' && window.__camOverride; if (co) { camera.position.set(...co.pos); camera.lookAt(...co.look); camera.fov = co.fov || camera.fov; } }
    camera.updateProjectionMatrix();
    world.update(t, S, camera);
    // ---- numbers: levels over the heads, the dragon's number, streams, bursts, rain ----
    num.begin(camera);
    for (const [key, a] of Object.entries(actors)) { const def = defs[key]; if (!def || def.lv === undefined || !a.root.visible) continue; const v = typeof def.lv === 'function' ? def.lv(lt) : def.lv; if (v === null) continue;
      const s_ = a.root.scale.x, txt = typeof v === 'number' ? 'LV ' + comma(v) : v; a.bones.Head.getWorldPosition(tmp2); const o = { col: def.lvc || (v === 0 ? '#dfe6f0' : '#ffc83a'), glow: (typeof def.lvg === 'function' ? def.lvg(lt) : def.lvg) ?? (v === 0 ? 1.1 : 1.5), a: (typeof def.lva === 'function' ? def.lva(lt) : def.lva) ?? 1 };
      const dC = tmp2.distanceTo(camera.position), big = 0.84 * 2 * dC * Math.tan(camera.fov * PI / 360) * camera.aspect / num.width(txt);   // a label is never wider than the frame
      const sz = Math.min(big, (def.lvs || 1.0) * (0.35 + 0.65 * s_)); num.put(txt, [tmp2.x, tmp2.y + (def.lvy ?? (key === 'boy' ? 2.75 : key === 'voss' ? 2.95 : 2.2)) * s_ + Math.sin(t * 2.4 + (def.idx || 0)) * 0.06, tmp2.z], sz, o); }
    if (chest && S.drag.num) num.put(S.drag.num, chest.p.toArray(), S.drag.numS || chest.R * 0.6, { rot: S.drag.numFlat ? chest.q : undefined, col: S.drag.numC, glow: S.drag.numG ?? 2.0, a: S.drag.numA });
    for (const n of S.nums || []) num.put(n.s, [n.p[0] + setX, n.p[1], n.p[2]], n.size || 1, n);
    fx.numbers(t, S, num, setX, dragon);
    num.end();

    // ---- lights ----
    const L_ = STORY.LIGHT[S.sky] || STORY.LIGHT.day, X0 = SETX[S.set];
    hemi.intensity = L_.hemi * (shot.hemi ?? 1); hemi.color.set(L_.hc); hemi.groundColor.set(L_.hg);
    scene.environmentIntensity = L_.env * (shot.env ?? 1); 
    const fv = v => typeof v === 'function' ? v(lt) : v;
    bloom.strength = (fv(shot.bloom) ?? 0.5) * 0.5;
    bloom.threshold = shot.bloomT ?? L_.bt;
    renderer.toneMappingExposure = fv(shot.exposure) ?? L_.ex;
    scene.fog = fogs[S.sky] || (fogs[S.sky] = new THREE.FogExp2(L_.fog[0], L_.fog[1]));
    const focusKey = shot.focus === undefined ? (shot.actors.boy ? 'boy' : Object.keys(shot.actors)[0]) : shot.focus;
    if (Array.isArray(focusKey)) tmp.set(focusKey[0] + X0, focusKey[1], focusKey[2]);
    else if (focusKey && actors[focusKey] && defs[focusKey]) actors[focusKey].bones.Head.getWorldPosition(tmp); else tmp.copy(look);
    keyL.position.copy(tmp).add(v3(0, 2.5, 0).add(camera.position.clone().sub(tmp).normalize().multiplyScalar(3)));
    keyL.intensity = shot.key ?? (focusKey === 'voss' || focusKey === 'knight' ? 0.3 : 1) * L_.key * (shot.keyK ?? 1);       // polished armour glares in the fill light
    keyL.color.set(L_.kc);
    // the sun: shadow box fixed per shot (snapped to a grid) so shadows never crawl
    { const c = shot.shadow ? sunAt.set(shot.shadow[0] + X0, 0, shot.shadow[1]) : (sunShot !== shot ? sunAt.copy(tmp).setY(0).multiplyScalar(0.25).round().multiplyScalar(4) : sunAt); sunShot = shot; const r = shot.shadowR ?? 26, d = shot.sunD || L_.sunD;
      if (sun.shadow.camera.right !== r) { Object.assign(sun.shadow.camera, { left: -r, right: r, top: r, bottom: -r, near: 1, far: 160 }); sun.shadow.camera.updateProjectionMatrix(); }
      sun.target.position.copy(c); sun.position.copy(c).add(v3(...d).normalize().multiplyScalar(80)); sun.color.set(L_.sunC); sun.intensity = L_.sun * (shot.sun ?? 1); sun.visible = S.set !== 'void' ;
      rim.target.position.copy(c); rim.position.copy(c).add(tmp2.copy(tmp).sub(camera.position).setY(0).normalize().multiplyScalar(30)).add(v3(0, 18, 0)); rim.color.set(L_.rimC); rim.intensity = L_.rim; }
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

    // glow sprites right in front of the lens fade out instead of filling the frame
    const faded = []; for (const sp of glowSprites) { if (!sp.visible) continue; sp.getWorldPosition(tmp2); const d = tmp2.distanceTo(camera.position), sc = sp.getWorldScale(wsTmp).x;
      if (d < sc * 1.5) { faded.push([sp, sp.material.opacity]); sp.material.opacity *= Math.max(0, d / (sc * 1.5)) ** 2; } }
    composer.render();
    for (const [sp, o] of faded) sp.material.opacity = o;
    const gl = renderer.getContext(); gl.finish();
    // motion-blur subframes after the first go through a scratch canvas and are blended into the running average
    const C2 = alpha === 1 ? out : (scratch.width !== outCanvas.width || scratch.height !== outCanvas.height ? (scratch.width = outCanvas.width, scratch.height = outCanvas.height, sctx) : sctx);
    for (let k = 0; k < 4; k++) {
      C2.globalAlpha = 1; C2.fillStyle = '#000'; C2.fillRect(0, 0, outCanvas.width, outCanvas.height); C2.drawImage(glCanvas, 0, 0, outCanvas.width, outCanvas.height);
      const W = outCanvas.width, H = outCanvas.height; let sum = 0;
      for (const [fx_, fy] of [[0.5, 0.2], [0.2, 0.8], [0.8, 0.5], [0.5, 0.95]]) { const p = C2.getImageData(Math.floor(W * fx_), Math.floor(H * fy), 1, 1).data; sum += p[0] + p[1] + p[2]; }
      if (sum > 0) break;
      gl.finish(); composer.render(); gl.finish();
    }
    if (C2 !== out) { out.globalAlpha = alpha; out.drawImage(scratch, 0, 0); out.globalAlpha = 1; }
    if (captions) drawCaption(t);
    out.getImageData(0, 0, 1, 1);   // sync point: the frame is complete before the recorder takes it
  }

  // a frame = 1 render, or 3-5 subframes over half a frame interval (180 degree shutter) where the picture moves fast;
  // subframes never cross a cut, and captions are drawn once on top
  const scratch = document.createElement('canvas'), sctx = scratch.getContext('2d');
  function renderAt(t, { captions = true } = {}) {
    const shot = shotAt(t), plan = shot.steady === false ? null : camPlan(shot);
    const n = plan ? plan.blur(t - shot.from) : (typeof shot.blur === 'number' ? shot.blur : 1);
    if (n <= 1) return drawAt(t, { captions });
    for (let k = 0; k < n; k++) {
      const tk = Math.min(shot.to - 1e-4, Math.max(shot.from, t + (k / (n - 1) - 0.5) * 0.5 / 60));
      drawAt(tk, { captions: false, alpha: 1 / (k + 1) }); }
    if (captions) drawCaption(t);
    out.getImageData(0, 0, 1, 1);
  }
  const blurAt = t => { const shot = shotAt(t); return shot.steady === false ? 1 : camPlan(shot).blur(t - shot.from); };

  return { renderAt, blurAt, setSize, duration: STORY.DURATION, renderer, dbg: { dragon, num, props, scene, camera, world, fx, actors, extras, bloom, bokeh, gtao, renderer, grade, THREE } };
}
