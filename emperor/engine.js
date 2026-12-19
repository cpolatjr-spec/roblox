// Multi-shot renderer for "The Domes": world, actors, domes, lighting, post-processing, captions.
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
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { loadTextureSets, kindFor, KINDS, starTexture, clockTexture } from './textures.js';
import { Face } from './faces.js';
import { makeDome, makeShards, makeShockwave } from './dome.js';
import * as STORY from './story.js';

const ease = {
  io: t => t < 0.5 ? 4 * t * t * t : 1 - (-2 * t + 2) ** 3 / 2,
  out: t => 1 - (1 - t) ** 3,
  in: t => t * t * t,
  back: t => { const c = 1.9, d = c + 1; return 1 + d * (t - 1) ** 3 + c * (t - 1) ** 2; },
};
const clamp01 = x => Math.min(1, Math.max(0, x));
const BONES = ['Torso', 'Head', 'LeftArm', 'RightArm', 'LeftLeg', 'RightLeg'];
const ROOT = ['x', 'y', 'z', 'rotY'];

function samplePose(keys, t) {
  let i = 0;
  while (i < keys.length - 1 && keys[i + 1].t <= t) i++;
  const a = keys[i], b = keys[Math.min(i + 1, keys.length - 1)];
  const span = b.t - a.t;
  const k = span > 0 ? ease[b.e || 'io'](clamp01((t - a.t) / span)) : 0;
  const out = {};
  for (const n of BONES) { const va = a[n] || [0, 0, 0], vb = b[n] || [0, 0, 0]; out[n] = va.map((v, j) => v + (vb[j] - v) * k); }
  for (const r of ROOT) out[r] = (a[r] || 0) + ((b[r] || 0) - (a[r] || 0)) * k;
  return out;
}

// --- tiny value noise for the terrain ---
function hash(x, y) { let h = (x * 374761393 + y * 668265263) | 0; h = Math.imul(h ^ (h >>> 13), 1274126177); return ((h ^ (h >>> 16)) >>> 0) / 4294967296; }
function vn(x, y) { const xi = Math.floor(x), yi = Math.floor(y), xf = x - xi, yf = y - yi, s = t => t * t * (3 - 2 * t);
  const a = hash(xi, yi), b = hash(xi + 1, yi), c = hash(xi, yi + 1), d = hash(xi + 1, yi + 1), u = s(xf), v = s(yf);
  return a + (b - a) * u + (c - a) * v + (a - b - c + d) * u * v; }
function fbm(x, y, o = 4) { let v = 0, a = 0.5, f = 1; for (let i = 0; i < o; i++) { v += a * vn(x * f, y * f); a *= 0.5; f *= 2; } return v; }
const W = STORY.WORLD;
const FLAT = [[W.town.center, 84], [W.cityB.dome, 80], [W.cityC.dome, 80], [W.palace.pos, 160]];
function terrainHeight(x, z) {
  let m = 1;
  for (const [c, r] of FLAT) { const d = Math.hypot(x - c[0], z - c[2]); m = Math.min(m, clamp01((d - r) / 90)); }
  m = m * m * (3 - 2 * m);
  const hills = fbm(x / 260, z / 260) * 46 - 14 + fbm(x / 55, z / 55) * 5;
  const far = Math.hypot(x, z - 150);
  const mountains = clamp01((far - 900) / 500) ** 1.5 * (fbm(x / 300 + 9, z / 300) * 520);
  return -0.25 + m * (Math.max(0, hills) + mountains);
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
  const camera = new THREE.PerspectiveCamera(44, width / height, 0.1, 6000);

  // --- Purple dusk sky + haze ---
  const sky = new THREE.Mesh(new THREE.SphereGeometry(5000, 48, 24), new THREE.ShaderMaterial({
    side: THREE.BackSide, depthWrite: false, fog: false,
    uniforms: { top: { value: new THREE.Color('#1d1438') }, mid: { value: new THREE.Color('#6a45a0') }, low: { value: new THREE.Color('#f09aa8') } },
    vertexShader: 'varying vec3 vp; void main(){ vp = normalize(position); gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.); }',
    fragmentShader: `uniform vec3 top, mid, low; varying vec3 vp;
      float h(vec2 p){ return fract(sin(dot(p, vec2(127.1,311.7)))*43758.5453); }
      float n(vec2 p){ vec2 i=floor(p), f=fract(p); f=f*f*(3.-2.*f);
        return mix(mix(h(i),h(i+vec2(1,0)),f.x), mix(h(i+vec2(0,1)),h(i+vec2(1,1)),f.x), f.y); }
      void main(){ float y = vp.y;
        vec3 c = y < 0.14 ? mix(low, mid, smoothstep(-0.05, 0.14, y)) : mix(mid, top, smoothstep(0.14, 0.65, y));
        vec2 q = vp.xz / max(0.12, vp.y + 0.25) * 1.4;
        float cl = n(q) * 0.55 + n(q * 2.3) * 0.3 + n(q * 5.1) * 0.15;
        cl = smoothstep(0.52, 0.8, cl) * smoothstep(0.03, 0.3, y);
        c = mix(c, vec3(0.98, 0.7, 0.8), cl * 0.45);
        float st = step(0.997, h(floor(vp.xz / max(0.2, vp.y) * 220.0))) * smoothstep(0.35, 0.8, y);
        c += st * 0.8;
        gl_FragColor = vec4(c, 1.); }`,
  }));
  scene.add(sky);
  scene.fog = new THREE.Fog('#8a64a8', 90, 1900);

  const pmrem = new THREE.PMREMGenerator(renderer);
  scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
  scene.environmentIntensity = 0.25;
  scene.add(new THREE.HemisphereLight('#9a7ad8', '#4a3a40', 0.85));
  const sun = new THREE.DirectionalLight('#ffb48c', 2.4);
  sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048);
  sun.shadow.bias = -0.0004; sun.shadow.normalBias = 0.04;
  scene.add(sun, sun.target);
  const rim = new THREE.DirectionalLight('#b9a2ff', 1.2); rim.position.set(9, 9, -14); scene.add(rim);
  const fill = new THREE.DirectionalLight('#ffe0f0', 0.35); fill.position.set(4, 5, 18); scene.add(fill);
  for (const [x, y, z, c, i, d] of [
    [-2.5, 4.2, -5.6, '#ffb05a', 16, 14], [5.7, 5.2, -8.6, '#ffc27a', 8, 8], [-10.5, 10.3, -7.2, '#ffd08a', 45, 22],
    [-7.8, 11, -8.6, '#ffc27a', 6, 7], [7.8, 11, -8.6, '#ffc27a', 6, 7], [-17, 4, -8.2, '#ffb05a', 14, 12], [17, 4, -8.2, '#ffb05a', 14, 12]]) {
    const p = new THREE.PointLight(c, i, d, 2); p.position.set(x, y, z); scene.add(p);
  }

  // --- Assets ---
  const loader = new GLTFLoader();
  const files = ['street.json', 'palace.json', 'baker.json', 'kid.json', 'hero.json', 'emperor.json'];
  const loaded = {}; let done = 0; const total = files.length + 1;
  const texP = loadTextureSets(Object.keys(KINDS), renderer.capabilities.getMaxAnisotropy()).then(t => { onProgress(++done / total); return t; });
  await Promise.all(files.map(f => new Promise((res, rej) => loader.load('./' + f, g => { loaded[f] = g; onProgress(++done / total); res(); }, undefined, rej))));
  const TEX = await texP;
  const clockTex = clockTexture(11, 58); clockTex.flipY = false;

  function dress(m, face) {
    const name = m.name || '', kind = name.split('_')[0], tk = kindFor(name);
    if (tk) {
      const t = TEX[tk];
      m.map = t.map; m.normalMap = t.normalMap; m.roughnessMap = t.roughnessMap;
      m.normalScale.setScalar(KINDS[tk].normal); m.roughness = 1; m.metalness = 0;
      if (KINDS[tk].colored) m.color.set('#ffffff');
    }
    if (kind === 'skin') { m.roughness = 0.6; m.metalness = 0; }
    if (kind === 'hair') { m.roughness = 0.4; m.metalness = 0; }
    if (kind === 'rock') { m.roughness = 0.9; m.metalness = 0; }
    if (kind === 'metal') {
      m.metalness = name.includes('gold') ? 1 : name.includes('matte') ? 0.5 : 0.85;
      m.roughness = name.includes('gold') ? 0.3 : name.includes('matte') ? 0.55 : 0.32;
    }
    if (kind === 'glow') {
      m.emissive.copy(m.color);
      m.emissiveIntensity = name.includes('lamp') ? 2.2 : name.includes('dim') ? 0.35 : name.includes('shop') ? 0.3
        : name.includes('purple') ? 3.5 : name.includes('cyan') ? 4 : name.includes('red') ? 2.5 : 0.75;
    }
    if (kind === 'glass') { m.transparent = true; m.opacity = 0.16; m.roughness = 0.05; m.depthWrite = false; m.metalness = 0; }
    if (name === 'clock_face') { m.map = clockTex; m.color.set('#ffffff'); }
    if (name === 'face') {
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
      const n = o.material.name;
      o.castShadow = !n.startsWith('glass') && n !== 'face';
      o.receiveShadow = true;
      o.frustumCulled = !o.isSkinnedMesh;
    });
  }

  // Town + two more domed cities (clones of the same street)
  const street = loaded['street.json'].scene; prep(street); scene.add(street);
  for (const c of [W.cityB, W.cityC]) {
    const s = street.clone(); s.position.set(...c.pos); s.rotation.y = c.rotY; scene.add(s);
  }
  const palace = loaded['palace.json'].scene; prep(palace);
  palace.position.set(...W.palace.pos); palace.rotation.y = W.palace.rotY; palace.scale.setScalar(W.palace.scale);
  scene.add(palace);

  // Terrain
  const tg = new THREE.PlaneGeometry(4200, 4200, 280, 280); tg.rotateX(-Math.PI / 2);
  const tp = tg.attributes.position;
  for (let i = 0; i < tp.count; i++) tp.setY(i, terrainHeight(tp.getX(i), tp.getZ(i)));
  tg.computeVertexNormals();
  const gmap = TEX.grass.map.clone(), gn = TEX.grass.normalMap.clone(), gr = TEX.grass.roughnessMap.clone();
  for (const t of [gmap, gn, gr]) { t.repeat.set(4200 / 14, 4200 / 14); t.needsUpdate = true; }
  const terrain = new THREE.Mesh(tg, new THREE.MeshStandardMaterial({ map: gmap, normalMap: gn, roughnessMap: gr, roughness: 1 }));
  terrain.receiveShadow = true; scene.add(terrain);

  // Pine forest (instanced)
  const trunk = new THREE.CylinderGeometry(0.35, 0.5, 3, 6).translate(0, 1.5, 0);
  const cones = [[4.2, 6, 4.5], [3.3, 5, 7.6], [2.2, 4, 10.4]].map(([r, h, y]) => new THREE.ConeGeometry(r, h, 7).translate(0, y, 0));
  const paint = (g, c) => { const col = new THREE.Color(c), a = new Float32Array(g.attributes.position.count * 3); for (let i = 0; i < a.length; i += 3) col.toArray(a, i); g.setAttribute('color', new THREE.BufferAttribute(a, 3)); return g; };
  const pineGeo = mergeGeometries([paint(trunk, '#4a3324'), ...cones.map(g => paint(g, '#2f5a3a'))].map(g => g.toNonIndexed()));
  const pines = new THREE.InstancedMesh(pineGeo, new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.9, flatShading: true }), 700);
  const dummy = new THREE.Object3D(); let pc = 0;
  for (let i = 0; i < 4000 && pc < 700; i++) {
    const x = (hash(i, 7) - 0.5) * 2600, z = (hash(i, 13) - 0.5) * 2600 + 150;
    let ok = true; for (const [c, r] of FLAT) if (Math.hypot(x - c[0], z - c[2]) < r + 12) ok = false;
    if (Math.abs(x) < 40 && z > 30 && z < 640) ok = false;           // keep the view to the palace open
    if (!ok) continue;
    const s = 0.7 + hash(i, 3) * 1.1;
    dummy.position.set(x, terrainHeight(x, z) - 0.3, z); dummy.rotation.y = hash(i, 5) * 6; dummy.scale.set(s, s * (0.9 + hash(i, 9) * 0.4), s);
    dummy.updateMatrix(); pines.setMatrixAt(pc++, dummy.matrix);
  }
  pines.count = pc; pines.castShadow = true; pines.receiveShadow = true; scene.add(pines);

  // Domes
  const domeT = makeDome({ radius: W.town.radius }); domeT.position.set(...W.town.center); scene.add(domeT);
  const domeB = makeDome({ radius: W.cityB.radius }); domeB.position.set(...W.cityB.dome); scene.add(domeB);
  const domeC = makeDome({ radius: W.cityC.radius }); domeC.position.set(...W.cityC.dome); scene.add(domeC);
  const domeP = makeDome({ radius: W.palace.radius, tint: '#3a0f4a', rim: '#ff3d6e', opacity: 0.06 }); domeP.position.set(...W.palace.dome); scene.add(domeP);
  const shards = makeShards(W.town.radius); shards.position.set(...W.town.center); scene.add(shards);
  const shock = makeShockwave(); shock.position.set(W.cityB.dome[0], 0.4, W.cityB.dome[2]); scene.add(shock);
  const flashLight = new THREE.PointLight('#c77dff', 0, 220, 1.5); flashLight.position.set(W.cityB.dome[0], 30, W.cityB.dome[2]); scene.add(flashLight);

  // Actors
  const actors = {};
  for (const [key, file, opts] of [['baker', 'baker.json', { moustache: true }], ['kid', 'kid.json', {}], ['hero', 'hero.json', {}], ['emperor', 'emperor.json', {}]]) {
    const root = loaded[file].scene, face = new Face(opts);
    prep(root, face); scene.add(root);
    if (key === 'baker') root.traverse(o => { if (o.isMesh && o.material.name.startsWith('bread')) o.visible = false; });   // no loaf in this film
    const bones = {}; root.traverse(o => { if (o.isBone) bones[o.name] = o; });
    const rest = {}; for (const [n, b] of Object.entries(bones)) rest[n] = { q: b.quaternion.clone(), p: b.position.clone() };
    actors[key] = { root, bones, rest, face };
  }
  const platform = new THREE.Group();
  const pm = new THREE.Mesh(new THREE.CylinderGeometry(3.4, 2.4, 0.9, 32), new THREE.MeshStandardMaterial({ color: '#1b1922', metalness: 0.8, roughness: 0.35 }));
  pm.position.y = -0.45; pm.castShadow = true;
  const ring = new THREE.Mesh(new THREE.TorusGeometry(3.0, 0.14, 8, 48), new THREE.MeshBasicMaterial({ color: new THREE.Color('#b04dff').multiplyScalar(5) }));
  ring.rotation.x = Math.PI / 2; ring.position.y = -0.95;
  const orbLight = new THREE.PointLight('#b04dff', 40, 30, 2);
  platform.add(pm, ring); scene.add(platform, orbLight);
  const handLight = new THREE.PointLight('#5ff3ff', 10, 12, 2); scene.add(handLight);
  const starTex = starTexture();
  const handGlow = new THREE.Sprite(new THREE.SpriteMaterial({ map: starTex, color: new THREE.Color(0.8, 2.6, 3), blending: THREE.AdditiveBlending, depthWrite: false, transparent: true }));
  handGlow.userData.fx = true; scene.add(handGlow);

  // --- Post ---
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
  const bloom = new UnrealBloomPass(new THREE.Vector2(width, height), 0.38, 0.5, 1.0); composer.addPass(bloom);
  composer.addPass(new OutputPass());
  const grade = new ShaderPass({
    uniforms: { tDiffuse: { value: null }, amount: { value: 0.45 }, aspect: { value: width / height }, texel: { value: new THREE.Vector2(1 / width, 1 / height) }, sharpen: { value: 0.45 }, flash: { value: 0 } },
    vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.); }',
    fragmentShader: `uniform sampler2D tDiffuse; uniform float amount, aspect, sharpen, flash; uniform vec2 texel; varying vec2 vUv;
      void main(){ vec4 c = texture2D(tDiffuse, vUv);
        vec3 blur = (texture2D(tDiffuse, vUv + vec2(texel.x, 0.)).rgb + texture2D(tDiffuse, vUv - vec2(texel.x, 0.)).rgb
                   + texture2D(tDiffuse, vUv + vec2(0., texel.y)).rgb + texture2D(tDiffuse, vUv - vec2(0., texel.y)).rgb) * 0.25;
        c.rgb = clamp(c.rgb + (c.rgb - blur) * sharpen, 0., 1.);
        c.rgb = mix(c.rgb, c.rgb * c.rgb * (3. - 2. * c.rgb), 0.22);
        vec2 d = (vUv - 0.5) * vec2(aspect, 1.0) * 1.35;
        c.rgb *= mix(1.0 - amount, 1.0, smoothstep(0.95, 0.25, length(d)));
        c.rgb = mix(vec3(dot(c.rgb, vec3(0.299,0.587,0.114))), c.rgb, 1.1);
        c.rgb = mix(c.rgb, vec3(1.0), flash);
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
  const look = new THREE.Vector3(), tmp = new THREE.Vector3();

  function poseActor(a, def, t) {
    const pose = samplePose(def.keys, t);
    if (def.walk) {
      const wt = Math.min(t, def.walk.until), moving = t < def.walk.until ? 1 : clamp01(1 - (t - def.walk.until) * 3);
      pose.z += def.walk.speed * wt;
      const p = t * 7.5, s = Math.sin(p) * 0.7 * moving;
      pose.LeftLeg[0] -= s; pose.RightLeg[0] += s; pose.LeftArm[0] += s * 0.8; pose.RightArm[0] -= s * 0.8;
      pose.y += Math.abs(Math.cos(p)) * 0.12 * moving; pose.Torso[1] += Math.sin(p) * 0.05 * moving;
    }
    def.extra?.(t, pose);
    const br = Math.sin(t * 2.4 + def.pos[0]) * 0.025;
    pose.Torso[0] += br * 0.4; pose.LeftArm[2] += br; pose.RightArm[2] -= br;
    for (const n of BONES) a.bones[n].quaternion.copy(a.rest[n].q).multiply(q.setFromEuler(e.set(...pose[n], 'YXZ')));
    const r = a.bones.Root;
    r.quaternion.copy(a.rest.Root.q).multiply(qy.setFromAxisAngle(up, pose.rotY));
    r.position.copy(a.rest.Root.p); r.position.x += pose.x; r.position.y += pose.y; r.position.z += pose.z;
    a.face.set(def.faces.reduce((f, [ft, n]) => (t >= ft ? n : f), def.faces[0][1]));
  }

  function camAt(shot, lt) {
    const ks = shot.cam, a = ks[0], b = ks[ks.length - 1];
    const k = ease.io(clamp01((lt - a.t) / (b.t - a.t)));
    const L = (x, y) => x.map((vv, j) => vv + (y[j] - vv) * k);
    let pos = L(a.pos, b.pos), lk = L(a.look, b.look);
    if (a.rel) {   // offsets in an actor's local frame
      const def = shot.actors[a.rel], cy = Math.cos(def.rotY), sy = Math.sin(def.rotY);
      const tr = p => [def.pos[0] + p[0] * cy + p[2] * sy, def.pos[1] + p[1], def.pos[2] - p[0] * sy + p[2] * cy];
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
    out.lineWidth = size * 0.2; out.strokeStyle = '#000'; out.strokeText(c.text, x, y);
    out.shadowColor = 'transparent'; out.fillStyle = c.color || '#fff'; out.fillText(c.text, x, y);
    out.restore();
  }

  function renderAt(t, { captions = true } = {}) {
    const shot = STORY.SHOTS.find(s => t >= s.from && t < s.to) || STORY.SHOTS[STORY.SHOTS.length - 1];
    const lt = t - shot.from;

    // actors
    for (const [key, a] of Object.entries(actors)) {
      const def = shot.actors[key];
      a.root.visible = !!def;
      if (!def) continue;
      a.root.position.set(...def.pos); a.root.rotation.y = def.rotY; a.root.scale.setScalar(def.scale || 1);
      poseActor(a, def, lt);
    }
    const emp = shot.actors.emperor;
    platform.visible = !!emp; orbLight.visible = !!emp;
    if (emp) platform.position.set(...emp.pos);
    const hero = shot.actors.hero;
    handLight.visible = handGlow.visible = !!hero;
    scene.updateMatrixWorld(true);
    if (emp) actors.emperor.bones.RightArm.localToWorld(orbLight.position.set(0, -2.1, 0));
    if (hero) {
      actors.hero.bones.RightArm.localToWorld(handLight.position.set(0, -1.6, 0));
      handGlow.position.copy(handLight.position);
      const pulse = 1 + Math.sin(t * 9) * 0.1;
      handGlow.scale.setScalar(1.3 * pulse);
    }

    // dome states (global time)
    const tc = STORY.SHOTS.find(s => s.touch), touch = tc.touch;
    const tTouch = tc.from + touch.touch, tShatter = tc.from + touch.shatter;
    const u = domeT.material.uniforms;
    u.impact.value.set(...touch.at);
    u.ripple.value = t > tTouch ? (t - tTouch) : 0;
    u.crack.value = clamp01((t - tTouch - 0.2) / (touch.crackEnd - touch.touch - 0.2));
    u.hole.value = t > tShatter ? (t - tShatter) * 30 : 0;
    u.pulse.value = t > tTouch && t < tShatter ? 0.3 + 0.3 * Math.sin(t * 30) : 0;
    shards.visible = t > tShatter && t < tShatter + 4.5;
    shards.material.uniforms.t.value = t - tShatter;
    shards.material.uniforms.impactLocal.value.set(touch.at[0] - W.town.center[0], touch.at[1], touch.at[2] - W.town.center[2]);
    domeT.visible = u.hole.value < 170;
    handLight.intensity = hero ? (t > tTouch && t < tShatter ? 22 : 10) : 0;

    // dome B slam (shot 3b)
    const s3 = STORY.SHOTS.find(s => s.domeSlam), slam = s3.domeSlam;
    const tS = s3.from + slam.start, tI = s3.from + slam.impact;
    let drop = 0;
    if (t >= s3.from && t < tI) drop = 110 * (1 - ease.in(clamp01((t - tS) / (tI - tS))));
    else if (t >= STORY.SHOTS[2].from && t < s3.from) drop = 110;
    domeB.position.y = W.cityB.dome[1] + drop;
    const since = t - tI;
    domeB.material.uniforms.pulse.value = since > 0 && since < 1.5 ? (1 - since / 1.5) * 0.6 : 0;
    shock.visible = since > 0 && since < 1.4;
    if (shock.visible) { const s = W.cityB.radius + since * 110; shock.scale.setScalar(s); shock.material.opacity = 1 - since / 1.4; }
    flashLight.intensity = since > 0 && since < 0.8 ? (1 - since / 0.8) * 1500 : 0;
    domeP.material.uniforms.pulse.value = 0.25 + 0.2 * Math.sin(t * 2.2) + (Math.sin(t * 13) > 0.97 ? 0.6 : 0);

    // camera
    const cam = camAt(shot, lt);
    camera.position.set(...cam.pos); look.set(...cam.look); camera.lookAt(look);
    camera.fov = cam.fov; camera.updateProjectionMatrix();
    const focusOn = hero ? actors.hero.root.position : emp ? actors.emperor.root.position : (shot.actors.baker ? actors.baker.root.position : look);
    const fd = camera.position.distanceTo(tmp.copy(focusOn).add(v.set(0, 4, 0)));
    bokeh.enabled = shot.aperture !== 0;
    bokeh.uniforms.focus.value = fd;
    bokeh.uniforms.aperture.value = shot.aperture ?? 0.0008;

    // sun + shadows follow the shot
    const fc = shot.aperture === 0 ? new THREE.Vector3(0, 0, -8) : tmp.copy(focusOn);
    const span = shot.aperture === 0 ? 70 : 24;
    sun.target.position.copy(fc);
    sun.position.copy(fc).add(v.set(-30, 40, 34));
    Object.assign(sun.shadow.camera, { left: -span, right: span, top: span, bottom: -span, near: 1, far: 160 });
    sun.shadow.camera.updateProjectionMatrix();

    grade.uniforms.flash.value = t > tShatter && t < tShatter + 0.25 ? 0.55 * (1 - (t - tShatter) / 0.25) : (since > 0 && since < 0.15 ? 0.4 * (1 - since / 0.15) : 0);

    composer.render();
    out.drawImage(glCanvas, 0, 0, outCanvas.width, outCanvas.height);
    if (captions) drawCaption(t);
  }

  return { renderAt, setSize, duration: STORY.DURATION, renderer };
}
