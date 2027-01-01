// The neon-battle STYLE on characters of our own (samurai film): no new models, only dressNeon({ map }). 0 = both, 1 = hero, 2 = villain.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';
import { Face } from './faces.js';
import { dressNeon } from './neon.js';

const HERO = { cloth_cfc8b8: ['toon', '#8f8ca0'], cloth_d8d2c2: ['toon', '#8f8ca0'], cloth_1c2a4c: ['toon', '#151b36'], cloth_b3221f: ['toon', '#8e1420'], cloth_861a17: ['toon', '#5a0c14'], gloss_7a1518: ['toon', '#5a0c14'], gloss_7a1216: ['toon', '#5a0c14'],
  metal_e8b040: ['edge', '#ff9a10'], cloth_e8b040: ['edge', '#ff9a10'], cloth_e8902c: ['edge', '#ff7a08'], metal_ffc244: ['edge', '#ff9a10'], glow_ffb030: ['glow', '#ff8a10'] };
const EVIL = { metal_26232b: ['toon', '#17141d'], metal_34303a: ['toon', '#1c1822'], metal_6a6470: ['toon', '#3a3546'], metal_5c5660: ['toon', '#4a4458'], metal_a88444: ['edge', '#8a10ff'], cloth_a01420: ['edge', '#d00838'], cloth_a8231f: ['edge', '#d00838'],
  cloth_5a0c14: ['toon', '#3a0820'], canvas_16080c: ['toon', '#0c0612'], glow_ff1a24: ['glow', '#ff1030'] };
const SWORD = c => n => /^glow/.test(n) ? ['glow', c] : /^metal/.test(n) ? ['toonmetal', null] : null;

export async function createTest(gl, out, W, H) {
  const R = new THREE.WebGLRenderer({ canvas: gl, preserveDrawingBuffer: true }); R.setSize(W, H, false);
  R.toneMapping = THREE.ACESFilmicToneMapping; R.shadowMap.enabled = true; R.shadowMap.type = THREE.PCFSoftShadowMap;
  out.width = W; out.height = H; const g = out.getContext('2d'), loader = new GLTFLoader(), V = (...a) => new THREE.Vector3(...a);
  const load = f => new Promise((res, rej) => loader.load(`./${f}.json`, x => res(x.scene), undefined, rej));
  const S = new THREE.Scene(), cam = new THREE.PerspectiveCamera(34, W / H, 0.1, 300); S.background = new THREE.Color('#020208');
  const [hero, evil, k1, k2] = await Promise.all(['outfit_ronin', 'outfit_shogun', 'katana_legendary', 'katana_mythic'].map(load));
  const f1 = new Face({}), f2 = new Face({}); f1.set('determined'); f2.set('evil');
  const ticks = [dressNeon(hero, { map: n => HERO[n], rimA: '#ffb030', rimB: '#2a60ff', face: f1 }), dressNeon(evil, { map: n => EVIL[n], rimA: '#ff1438', rimB: '#8a20ff', rim: 1.2, face: f2 }),
    dressNeon(k1, { map: SWORD('#ff9a18'), rimA: '#ffb030', rimB: '#ffb030', glow: 1.25, rim: 0.6 }), dressNeon(k2, { map: SWORD('#ff1030'), rimA: '#ff1438', rimB: '#ff1438' })];
  const bone = (r, n) => { let b; r.traverse(o => { if (o.isBone && o.name === n) b = o; }); return b; };
  const hold = (r, k) => { r.updateWorldMatrix(true, true); const b = bone(r, 'RightArm'); k.position.copy(b.worldToLocal(V(-1.5, 2.1, 0.1))); k.rotation.set(Math.PI / 2 - 0.2, 0, 0); k.scale.setScalar(0.95); b.add(k); };
  hold(hero, k1); hold(evil, k2);
  const pose = (r, p) => r.traverse(o => { if (o.isBone && p[o.name]) o.quaternion.multiply(new THREE.Quaternion().setFromEuler(new THREE.Euler(...p[o.name]))); });
  pose(hero, { RightArm: [-0.75, 0, -0.55], LeftArm: [0.3, 0, 0.4], LeftLeg: [-0.3, 0, 0.12], RightLeg: [0.3, 0, -0.12], Torso: [0.08, 0.15, 0], Head: [0, -0.2, 0] });
  pose(evil, { RightArm: [-1.5, 0, -0.75], LeftArm: [-0.3, 0, 0.8], Head: [0.12, 0, 0] }); S.add(hero, evil); evil.traverse(o => { if (/^(Hair|Streak)/.test(o.name)) o.visible = false; });
  const dir = (c, i, p) => { const l = new THREE.DirectionalLight(c, i); l.position.set(...p); S.add(l); return l; };
  const key = dir('#e0dcff', 1.7, [-4, 8, 8]); dir('#6a50ff', 2, [3, 6, -8]); S.add(new THREE.AmbientLight('#8a80ff', 0.12));
  key.castShadow = true; key.shadow.mapSize.set(2048, 2048); Object.assign(key.shadow.camera, { left: -12, right: 12, top: 14, bottom: -6 }); key.shadow.bias = -0.0008; key.shadow.normalBias = 0.04;
  const N = 110, em = new THREE.InstancedMesh(new THREE.OctahedronGeometry(0.04), new THREE.MeshBasicMaterial({ color: '#fff' }), N), rn = (i, k) => { const x = Math.sin(i * 127.1 + k * 311.7) * 43758.5453; return x - Math.floor(x); }; em.frustumCulled = false; S.add(em);
  for (let i = 0; i < N; i++) em.setColorAt(i, new THREE.Color(i % 2 ? '#ff8a10' : '#ff1438').multiplyScalar(3));
  const SHOTS = [{ p: [0, 2.8, 20], l: [-0.1, 6.5, 0], f: 44 }, { who: hero, r: 0.35, p: [0, 3.9, 12.5], l: [-0.3, 3.5, 0], f: 36 }, { who: evil, r: -0.3, p: [0, 3.6, 15.5], l: [-0.3, 4.1, 0], f: 38 }];
  return { duration: 3, frame(T) {
    const c = SHOTS[Math.floor(T)], t = (T % 1) * 2; ticks.forEach(x => x.tick(t)); hero.visible = !c.who || c.who === hero; evil.visible = !c.who || c.who === evil;
    hero.position.set(c.who ? 0 : 1.0, 0, c.who ? 0 : 4); hero.rotation.y = c.r ?? 0.25; evil.position.set(0, c.who ? 0 : 1.2, c.who ? 0 : -5); evil.scale.setScalar(c.who ? 1 : 2.1); evil.rotation.y = c.r ?? -0.1;
    const m = new THREE.Matrix4(); for (let i = 0; i < N; i++) { const s = 0.4 + rn(i, 4); m.compose(V((rn(i, 1) - 0.5) * 11, (rn(i, 2) * 14 + t * 1.2) % 14 - 1, (rn(i, 3) - 0.6) * 8), new THREE.Quaternion(), V(s, s * 1.8, s)); em.setMatrixAt(i, m); } em.instanceMatrix.needsUpdate = true;
    cam.position.set(...c.p); cam.fov = c.f; cam.lookAt(...c.l); cam.updateProjectionMatrix();
    const comp = new EffectComposer(R, new THREE.WebGLRenderTarget(W, H, { type: THREE.HalfFloatType, samples: 4 }));
    comp.addPass(new RenderPass(S, cam)); comp.addPass(new UnrealBloomPass(new THREE.Vector2(W, H), 0.3, 0.4, 0.62)); comp.addPass(new OutputPass()); comp.render(); g.drawImage(gl, 0, 0); comp.dispose(); return out.toDataURL('image/jpeg', 0.94).split(',')[1]; } };
}
