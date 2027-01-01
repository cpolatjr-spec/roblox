// Stills of the neon-battle look (blender/neon.py + shared/neon.js). Whole seconds pick the shot, the fraction is the animation clock:
//   0 the duel, 1 hero front, 2 hero back, 3 villain front, 4 villain close, 5 hero full body on grey, 6 villain full body on grey
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';
import { Face } from './faces.js';
import { dressNeon, starburst, beam } from './neon.js';

export async function createTest(gl, out, W, H) {
  const R = new THREE.WebGLRenderer({ canvas: gl, preserveDrawingBuffer: true }); R.setSize(W, H, false);
  R.toneMapping = THREE.ACESFilmicToneMapping; R.shadowMap.enabled = true; R.shadowMap.type = THREE.PCFSoftShadowMap;
  out.width = W; out.height = H; const g = out.getContext('2d'), loader = new GLTFLoader();
  const load = f => new Promise((res, rej) => loader.load(`./${f}.json`, x => res(x.scene), undefined, rej));
  const V = (...a) => new THREE.Vector3(...a), S = new THREE.Scene(), cam = new THREE.PerspectiveCamera(34, W / H, 0.1, 300), ticks = [];
  const bone = (r, n) => { let b; r.traverse(o => { if (o.isBone && o.name === n) b = o; }); return b; };
  const attach = (root, name, obj, p, rot) => { root.updateWorldMatrix(true, true); const b = bone(root, name); obj.position.copy(b.worldToLocal(root.localToWorld(V(...p)))); obj.rotation.set(...rot); b.add(obj); };

  const heroFace = new Face({}); heroFace.set('fierce'); const badFace = new Face({}); badFace.set('evil');
  const hero = await load('neon_hero'), bad = await load('neon_villain'), wing = await load('neon_wing'), blade = await load('neon_blade');
  const cold = { rimA: '#2f8cff', rimB: '#5a2cff' }, hot = { rimA: '#ff1a30', rimB: '#3a5cff' };
  ticks.push(dressNeon(hero, { ...cold, face: heroFace }), dressNeon(blade, { ...cold, glow: 1.8 }), dressNeon(bad, { ...hot, face: badFace, rim: 1.0 }), dressNeon(wing, { ...hot, rim: 0.7 }));
  attach(hero, 'RightArm', blade, [-1.5, 2.12, 0], [Math.PI / 2 - 0.25, 0, 0]); attach(bad, 'Torso', wing, [0.55, 3.55, -0.62], [0, 0.28, 0]);
  const rest = new Map(); for (const r of [hero, bad]) r.traverse(o => { if (o.isBone) rest.set(o, o.quaternion.clone()); });
  const pose = (r, p) => r.traverse(o => { if (o.isBone) { o.quaternion.copy(rest.get(o)); if (p[o.name]) o.quaternion.multiply(new THREE.Quaternion().setFromEuler(new THREE.Euler(...p[o.name]))); } });
  S.add(hero, bad);

  const sky = new THREE.Mesh(new THREE.SphereGeometry(120, 32, 24), new THREE.ShaderMaterial({ side: THREE.BackSide, depthWrite: false, uniforms: { k: { value: 1 } }, vertexShader: 'varying vec3 d; void main(){ d = position; gl_Position = projectionMatrix*modelViewMatrix*vec4(position,1.); }', fragmentShader: 'varying vec3 d; uniform float k; void main(){ vec3 n = normalize(d); gl_FragColor = vec4(k*mix(vec3(.0015,.0012,.004), vec3(.004,.006,.022), smoothstep(-.3,.5,n.y)) + (1.-k)*vec3(.05,.055,.07), 1.); }' })); S.add(sky);
  const dir = (c, i, p, to = [0, 3, 0]) => { const l = new THREE.DirectionalLight(c, i); l.position.set(...p); l.target.position.set(...to); S.add(l, l.target); return l; };
  const key = dir('#cfd8ff', 1.5, [4, 7, 7]), back = dir('#4f7dff', 3, [0, 5, -8]); S.add(new THREE.AmbientLight('#8a90ff', 0.10));
  const flash = new THREE.PointLight('#3d9bff', 45, 40, 1.7); S.add(flash);
  key.castShadow = true; key.shadow.mapSize.set(2048, 2048); Object.assign(key.shadow.camera, { left: -9, right: 9, top: 9, bottom: -9 }); key.shadow.bias = -0.0008; key.shadow.normalBias = 0.04;

  const C = '#1238ff', bursts = [starburst({ color: C, size: 0.95, seed: 1 }), starburst({ color: C, size: 0.55, seed: 5, turn: 0.22 }), starburst({ color: C, size: 0.75, seed: 9, turn: -0.12 })], beams = [0, 1].map(() => beam({ color: C, width: 0.24 }));
  bursts.forEach(b => { S.add(b); ticks.push(b); }); beams.forEach(b => { S.add(b); ticks.push(b); });
  const N = 90, sp = new THREE.InstancedMesh(new THREE.OctahedronGeometry(0.035), new THREE.MeshBasicMaterial({ color: new THREE.Color('#6a8cff').multiplyScalar(3) }), N); sp.frustumCulled = false; S.add(sp);
  const rn = (i, k) => { const x = Math.sin(i * 127.1 + k * 311.7) * 43758.5453; return x - Math.floor(x); };

  const heroGuard = { RightArm: [-2.45, 0, -0.25], LeftArm: [0.25, 0, 0.42], LeftLeg: [-0.42, 0, 0.10], RightLeg: [0.36, 0, -0.10], Torso: [0.06, 0.10, 0], Head: [-0.12, 0, 0] };
  const badPose = { RightArm: [-1.15, 0, -0.55], LeftArm: [0.25, 0, 0.5], LeftLeg: [-0.18, 0, 0.12], RightLeg: [0.25, 0, -0.12], Torso: [0.04, 0.12, 0], Head: [0.10, -0.12, 0] };
  const SHOTS = [
    { both: 1, p: [0.7, 2.2, 17.5], l: [0.2, 6.35, 0], f: 45 },
    { who: hero, rot: 0.42, p: [0, 4.4, 9.8], l: [0.1, 4.0, 0], f: 34 }, { who: hero, rot: Math.PI + 0.35, p: [0.2, 3.4, 12.8], l: [0.35, 3.3, 0], f: 34 },
    { who: bad, rot: -0.12, p: [0.4, 2.4, 20], l: [0.45, 4.7, 0], f: 42 }, { who: bad, rot: 0.2, p: [-0.1, 4.2, 7.6], l: [0.1, 4.5, 0], f: 34 },
    { who: hero, rot: 0.5, p: [0, 3.5, 15], l: [0, 3.3, 0], f: 30, grey: 1 }, { who: bad, rot: -0.3, p: [1, 3.5, 17], l: [1, 4.3, 0], f: 34, grey: 1 }];
  return { duration: SHOTS.length, frame(T) {
    const c = SHOTS[Math.floor(T)], t = (T % 1) * 2 + 0.4; ticks.forEach(x => x.tick(t));
    pose(hero, heroGuard); pose(bad, badPose); wing.rotation.y = 0.28 + 0.12 * Math.sin(t * 2);
    hero.visible = c.both || c.who === hero; bad.visible = c.both || c.who === bad; sky.material.uniforms.k.value = c.grey ? 0 : 1; key.intensity = c.grey ? 3 : 1.5;
    hero.position.set(0, 0, 0); bad.position.set(0, 0, 0); hero.rotation.y = bad.rotation.y = c.rot ?? 0;
    if (c.both) { hero.position.set(0.7, 0, 3.4); hero.rotation.y = Math.PI + 0.12; bad.position.set(-0.5, 8.9, -6.5); bad.rotation.y = -0.05; }
    S.updateMatrixWorld(true);
    const fx = !!c.both; [...bursts, ...beams].forEach(o => { o.visible = fx; });
    const tip = blade.localToWorld(V(0, 4.3, 0));
    if (fx) { const P = [tip, V(-2.4, 7.2, 0), bad.localToWorld(V(0, 2.95, 1.2))]; bursts[0].position.copy(P[1]); bursts[1].position.copy(P[0]); bursts[2].position.copy(P[2]);
      for (let i = 0; i < 2; i++) beams[i].set(P[i], P[i + 1]); flash.position.set(-1.5, 6.8, 0.5); } else flash.position.set(3.5, 6, -3.5);
    flash.intensity = c.who === bad ? 0 : 42; back.color.set(c.who === bad ? '#ff3038' : '#4f7dff');
    const mx = new THREE.Matrix4(); for (let i = 0; i < N; i++) { const q = fx ? bursts[i % 3].position : tip, a = rn(i, 1) * 6.28, r = 0.6 + 2.3 * rn(i, 2) ** 1.6 + 0.25 * t, s = (0.3 + rn(i, 3)) * (c.who === bad ? 0 : 1); mx.compose(V(q.x + Math.cos(a) * r, q.y + Math.sin(a) * r, q.z + rn(i, 4) - 0.5), new THREE.Quaternion().setFromEuler(new THREE.Euler(a, r, 0)), V(s, s * 2, s)); sp.setMatrixAt(i, mx); } sp.instanceMatrix.needsUpdate = true;
    cam.position.set(...c.p); cam.fov = c.f; cam.lookAt(...c.l); cam.updateProjectionMatrix();
    const comp = new EffectComposer(R, new THREE.WebGLRenderTarget(W, H, { type: THREE.HalfFloatType, samples: 4 }));
    comp.addPass(new RenderPass(S, cam)); comp.addPass(new UnrealBloomPass(new THREE.Vector2(W, H), c.both ? 0.2 : 0.34, 0.4, 0.62)); comp.addPass(new OutputPass());
    comp.render(); g.drawImage(gl, 0, 0); comp.dispose(); return out.toDataURL('image/jpeg', 0.94).split(',')[1]; } };
}
