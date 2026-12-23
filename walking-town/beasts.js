// The creatures of "We Can Never STOP": Pebble, the eleven other turtles (which the monster wears as armor), the monster, its tooth and the monkey.
// buildBeasts() makes them once; every pose is set from scratch each frame.
import * as THREE from 'three';
import * as SkeletonUtils from 'three/addons/utils/SkeletonUtils.js';
import { dressBeast } from './beast.js';
import { lerp, clamp01, ss, v3, rnd, hash, RX, RZ, G } from './util.js';
const PI = Math.PI;

// eyeball texture with a round pupil (iris in the middle of the map). ri = iris radius, pr = pupil radius (of 512)
function eyeTex({ iris, dark, white = '#f4ecd8', ri = 200, pr = 110, hl = 1, veins = 0 }) {
  const c = document.createElement('canvas'); c.width = c.height = 1024; const g = c.getContext('2d'), m = 512, r = rnd(5); g.fillStyle = white; g.fillRect(0, 0, 1024, 1024); g.lineCap = 'round';
  for (let i = 0; i < veins; i++) { let a = r() * 7, q = 480; g.strokeStyle = `rgba(190,30,40,${0.3 + 0.5 * r()})`; g.lineWidth = 2 + 4 * r(); g.beginPath(); g.moveTo(m + Math.cos(a) * q, m + Math.sin(a) * q); while (q > ri + 20 + 60 * r()) { q -= 16; a += (r() - 0.5) * 0.14; g.lineTo(m + Math.cos(a) * q, m + Math.sin(a) * q); } g.stroke(); }
  const gr = g.createRadialGradient(m, m + 40, 10, m, m, ri); gr.addColorStop(0, iris); gr.addColorStop(0.6, iris); gr.addColorStop(1, dark); g.fillStyle = gr; g.beginPath(); g.arc(m, m, ri, 0, 7); g.fill();
  for (let i = 0; i < 150; i++) { const a = i / 150 * 6.283; g.strokeStyle = i % 2 ? 'rgba(255,240,190,0.35)' : 'rgba(40,16,4,0.30)'; g.lineWidth = 3; g.beginPath(); g.moveTo(m + Math.cos(a) * (pr + 6), m + Math.sin(a) * (pr + 6)); g.lineTo(m + Math.cos(a + 0.02) * ri * (0.80 + 0.16 * r()), m + Math.sin(a + 0.02) * ri * (0.80 + 0.16 * r())); g.stroke(); }
  g.strokeStyle = 'rgba(20,10,6,0.9)'; g.lineWidth = 12; g.beginPath(); g.arc(m, m, ri, 0, 7); g.stroke(); g.fillStyle = '#080506'; g.beginPath(); g.arc(m, m, pr, 0, 7); g.fill();
  if (hl) { g.fillStyle = 'rgba(255,255,255,0.95)'; g.beginPath(); g.arc(m - ri * 0.34, m - ri * 0.36, ri * 0.22 * hl, 0, 7); g.fill(); g.fillStyle = 'rgba(255,255,255,0.7)'; g.beginPath(); g.arc(m + ri * 0.34, m + ri * 0.32, ri * 0.11 * hl, 0, 7); g.fill(); }
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.flipY = false; t.anisotropy = 8; return t; }

// ---------------- a turtle: neck that bends, jaw, eyelids, four legs, tail ----------------
const NZ = [-4.0, -3.4, -2.8, -2.2, -1.6, -1.0, -0.45], ny = z => -0.35 * clamp01((-0.5 - z) / 3.7);
export const HS = 17, NECK = [0, -20, 54];                                       // size of the head, start of the neck in the shell
const LEGS = [[48, 46, 0], [-48, 46, 0.5], [48, -44, 0.5], [-48, -44, 0]];
export function buildTurtle(model, tex) {
  const src = SkeletonUtils.clone(model), root = new THREE.Group(), d = dressBeast(src, { eye: '#c87a18', ember: 0 }); src.updateMatrixWorld(true);
  src.traverse(o => { if (o.isMesh && o.material.name.startsWith('eye')) { o.material.map = tex; o.material.emissiveMap = tex; o.material.emissive.set('#fff'); o.material.emissiveIntensity = 0.12; } else if (o.isMesh && o.material.name === 'beast_hide') { o.material.clearcoat = 0.06; o.material.roughness = 0.62; } });
  const skull = src.getObjectByName('TurtleSkull'), jaw = src.getObjectByName('DragonJaw'), leg0 = src.getObjectByName('TurtleLeg'), tail = src.getObjectByName('TurtleTail');
  const g = skull.geometry.clone(), p = g.attributes.position, n = p.count, si = new Uint16Array(n * 4), sw = new Float32Array(n * 4);
  for (let i = 0; i < n; i++) { const z = p.getZ(i); let k = 0; while (k < NZ.length - 2 && z > NZ[k + 1]) k++; const u = clamp01((z - NZ[k]) / (NZ[k + 1] - NZ[k])); si.set([k, k + 1, 0, 0], i * 4); sw.set([1 - u, u, 0, 0], i * 4); }
  g.setAttribute('skinIndex', new THREE.BufferAttribute(si, 4)); g.setAttribute('skinWeight', new THREE.BufferAttribute(sw, 4));
  const bones = NZ.map((z, i) => { const b = new THREE.Bone(); b.position.set(0, ny(z) - (i ? ny(NZ[i - 1]) : 0), z - (i ? NZ[i - 1] : 0)); return b; }); for (let i = 1; i < bones.length; i++) bones[i - 1].add(bones[i]);
  const neck = new THREE.Group(), sk = new THREE.SkinnedMesh(g, skull.material); sk.castShadow = sk.receiveShadow = true; sk.frustumCulled = false; neck.add(sk, bones[0]); neck.updateMatrixWorld(true); sk.bind(new THREE.Skeleton(bones));
  const end = bones[bones.length - 1], off = new THREE.Group(); off.position.set(0, -ny(NZ[6]), -NZ[6]); end.add(off); const headKids = [jaw, ...skull.children.filter(c => c !== jaw)]; for (const c of headKids) off.add(c);
  // eyelids: skin-coloured half shells that roll down over the eye
  const rimM = new THREE.MeshStandardMaterial({ color: '#3c7a58', roughness: 0.6 });
  const lids = [1, -1].map(s => { const L = new THREE.Group(); L.position.set(0.63 * s, 0.30, 0.60); const o = new THREE.Mesh(new THREE.SphereGeometry(0.382, 36, 18, 0, PI * 2, 0, PI / 2), new THREE.MeshStandardMaterial({ color: '#427d5c', roughness: 0.6, side: THREE.DoubleSide })); o.castShadow = true; L.rotation.y = 0.72 * s; L.scale.z = 1.10; L.add(o); off.add(L); const rim = new THREE.Mesh(new THREE.TorusGeometry(0.360, 0.074, 14, 40), rimM); rim.position.z = 0.125; rim.castShadow = true; L.add(rim); return o; });
  neck.scale.setScalar(HS); neck.position.set(...NECK).add(v3(0, 0, 4 * HS)); root.add(neck);
  const legs = LEGS.map(([x, z]) => { const L = SkeletonUtils.clone(leg0); L.position.set(x, -29, z); L.scale.set(HS * (x < 0 ? -1 : 1), HS, HS); if (x < 0) L.traverse(o => { if (o.isMesh) { o.material = o.material.clone(); o.material.side = THREE.DoubleSide; } }); L.rotation.order = 'YXZ'; root.add(L); return L; });
  tail.position.set(0, -26, -70); tail.scale.setScalar(HS * 0.9); root.add(tail);
  // yaw > 0 looks towards +x; np lifts the neck, hp the head (radians); pull 0..1 hides the head in the shell; lid 0 open .. 1 shut
  function pose(o = {}) {
    const { yaw = 0, np = 0.25, hp = 0, roll = 0, jaw: jw = 0, lid = 0, wink = 0, pull = 0, phase = null, sw = 0.34, lift = 9, legsOut = 1, tailA = 0, t = 0 } = o;
    bones.forEach((b, i) => { b.rotation.set(0, i < 6 ? yaw / 6 : 0, i === 6 ? roll : 0); if (i < 3) b.rotation.x = -np / 3; if (i > 3) b.rotation.x = (np - hp) / 3; });
    neck.position.set(NECK[0], NECK[1], NECK[2] + 4 * HS - pull * 66); neck.scale.setScalar(HS * (1 - 0.12 * pull)); d.jaw && (d.jaw.rotation.x = jw);
    lids.forEach((l, i) => { l.rotation.x = lerp(-1.05, 1.10, clamp01(Math.max(lid, i ? 0 : wink)) ** 1.25) + PI * 0.12; });
    legs.forEach((L, i) => { const u = phase === null ? null : phase + LEGS[i][2]; const a = u === null ? 0 : Math.cos(u * PI * 2), up = u === null ? 0 : Math.max(0, -Math.sin(u * PI * 2)); L.rotation.x = -a * sw - 0.25 * up; L.position.y = -29 + up * lift; L.scale.set(HS * Math.sign(LEGS[i][0]) * Math.max(0.02, legsOut), HS * Math.max(0.02, legsOut), HS * Math.max(0.02, legsOut)); L.visible = legsOut > 0.03; });
    tail.rotation.set(0.1, tailA + 0.25 * Math.sin(t * 2.2), 0); tail.visible = legsOut > 0.03; }
  const inMouth = (o = v3(0, -0.20, 0.55)) => off.localToWorld(o.clone());
  return { root, neck, pose, inMouth, off, tail, legs };
}

// ---------------- the monster ----------------
const J = ['MTorso', 'MHead', 'DragonJaw', 'MArmL', 'MArmR', 'MForeL', 'MForeR', 'MThighL', 'MThighR', 'MShinL', 'MShinR'];
export const MS = 60;                                                           // its size when it wears the towns
// where the eleven shells sit: joint, place, outward direction, which way the head end points (in the model's rest pose)
const SLOTS = [['MTorso', [0, 3.0, -0.75], [0, 0.45, -1], [0, 1, 0.4]], ['MTorso', [0, 1.7, -0.95], [0.1, 0.05, -1], [1, 0.3, 0]], ['MTorso', [0, 0.2, -0.75], [0, -0.35, -1], [-1, 0.2, 0]], ['MTorso', [0, 1.7, 0.75], [0, 0.1, 1], [0, 1, 0]], ['MHead', [0, 5.15, 0.0], [0, 1, -0.30], [0, 0.25, 1]],
  ['MArmL', [1.55, 2.6, 0], [1, 0.55, 0], [0, 0.3, 1]], ['MArmR', [-1.55, 2.6, 0], [-1, 0.55, 0], [0, 0.3, 1]], ['MForeL', [1.65, -0.3, 0], [1, 0.05, 0.15], [0, 1, 0]], ['MForeR', [-1.65, -0.3, 0], [-1, 0.05, 0.15], [0, 1, 0]], ['MThighL', [0.80, -0.9, 0.25], [0.6, 0.1, 1], [0, -1, 0.2]], ['MThighR', [-0.80, -0.9, 0.25], [-0.6, 0.1, 1], [0, -1, 0.2]]];
export const MPOSE = {
  stand: {}, // a mountain: it sits with its arms round its knees and its head down
  hill: { torso: [0.72, 0, 0], head: [1.25, 0, 0], thigh: [-1.95, 0.10], shin: 2.35, arm: [-1.0, 0.18], fore: [-1.25, -0.25], y: 0.95 },
  sit: { torso: [0.62, 0, 0], head: [0.55, 0, 0], thigh: [-1.95, 0.10], shin: 2.35, arm: [-1.0, 0.18], fore: [-1.25, -0.25], y: 0.95 },
  loom: { torso: [0.42, 0, 0], head: [-0.15, 0, 0], thigh: [-0.75, 0.16], shin: 0.95, arm: [-0.75, 0.42], fore: [-0.95, -0.2], y: 3.1 },
  reach: { torso: [0.70, 0, 0], head: [-0.42, 0, 0], thigh: [-0.85, 0.16], shin: 1.05, arm: [-1.9, 0.35], fore: [-0.5, -0.1], y: 3.0 },
  scream: { torso: [-0.10, 0, 0], head: [-0.35, 0, 0], thigh: [-0.35, 0.2], shin: 0.5, arm: [-2.55, 0.55], fore: [-1.5, -0.4], y: 3.4 },
  hug: { torso: [0.30, 0, 0], head: [0.10, 0, 0], thigh: [-0.45, -0.10], shin: 0.75, arm: [-0.55, 0.06], fore: [-1.25, -1.25], y: 3.4 },
  run: { torso: [0.30, 0, 0], head: [-0.2, 0, 0], thigh: [0, 0.05], shin: 0.7, arm: [-2.6, 0.5], fore: [-0.6, 0], y: 3.6 },
};
export const mixPose = (a, b, k) => { const o = {}; for (const n of ['torso', 'head', 'thigh', 'shin', 'arm', 'fore', 'y']) { const z = { torso: [0, 0, 0], head: [0, 0, 0], thigh: [0, 0], arm: [0, 0], fore: [0, 0], shin: 0, y: 3.73 }[n], p = a[n] ?? z, q = b[n] ?? z; o[n] = Array.isArray(p) ? p.map((v, i) => lerp(v, q[i], k)) : lerp(p, q, k); } return o; };
export function buildMonster(model, tex) {
  const src = SkeletonUtils.clone(model), root = new THREE.Group(); dressBeast(src, { eye: '#ff3020', ember: 0 }); const N = {}, eyes = []; src.traverse(o => { if (J.includes(o.name)) N[o.name] = o; if (o.isMesh) { o.frustumCulled = false; const n = o.material.name; if (n.startsWith('eye')) { Object.assign(o.material, { map: tex, emissiveMap: tex }); o.material.emissive.set('#fff'); eyes.push(o.material); } if (n === 'beast_skin') { o.material.clearcoat = 0.35; o.material.roughness = 0.5; } if (n === 'ragcloth') { o.material.side = THREE.DoubleSide; o.material.roughness = 1; o.material.clearcoat = 0; } } });
  const inner = new THREE.Group(); inner.add(src); root.add(inner); root.updateMatrixWorld(true);
  const J0 = v3(0, 4.15, 0.35), lids = [1, -1].map(s => { const L = new THREE.Group(); L.position.set(0.50 * s, 0.18, 0.80).add(J0); L.rotation.y = 0.16 * s; const o = new THREE.Mesh(new THREE.SphereGeometry(0.335, 28, 14, 0, PI * 2, 0, PI / 2), new THREE.MeshStandardMaterial({ color: '#8a7896', roughness: 0.55, side: THREE.DoubleSide })); L.add(o); root.add(L); L.updateMatrixWorld(true); N.MHead.attach(L); return o; });
  const slots = SLOTS.map(([j, p, n, f]) => { const S = new THREE.Group(), y = v3(...n).normalize(), z = v3(...f).addScaledVector(y, -v3(...f).dot(y)).normalize(), x = y.clone().cross(z); S.matrix.makeBasis(x, y, z).setPosition(...p); S.matrix.decompose(S.position, S.quaternion, S.scale); root.add(S); S.updateMatrixWorld(true); N[j].attach(S); S.scale.setScalar(1 / MS); return S; });
  // the shells on the arms always turn their dome outwards and a little forwards, whatever the arm does
  const OUT = { 5: [0.72, 0.42, 0.55], 6: [-0.72, 0.42, 0.55], 7: [0.62, 0.05, 0.78], 8: [-0.62, 0.05, 0.78] }, qp = new THREE.Quaternion(), qr = new THREE.Quaternion(), mb = new THREE.Matrix4();
  for (const i in OUT) { const y = v3(...OUT[i]).normalize(), z = v3(0, 1, 0).addScaledVector(y, -y.y).normalize(); OUT[i] = new THREE.Quaternion().setFromRotationMatrix(mb.makeBasis(y.clone().cross(z), y, z)); }
  const turnShells = () => { root.updateMatrixWorld(true); root.getWorldQuaternion(qr); for (const i in OUT) slots[i].quaternion.copy(slots[i].parent.getWorldQuaternion(qp).invert()).multiply(qr).multiply(OUT[i]); };
  const rest = {}; for (const [k, o] of Object.entries(N)) rest[k] = o.quaternion.clone(); const e = new THREE.Euler(), q = new THREE.Quaternion(); const set = (n, x, y = 0, z = 0) => N[n]?.quaternion.copy(rest[n]).multiply(q.setFromEuler(e.set(x, y, z, 'YXZ')));
  // o: { p, ry, s, pose, jaw, lid, look: [yaw, pitch], run: phase, shiver, eye }
  function pose(o, t) {
    root.position.set(...o.p); root.rotation.set(0, o.ry || 0, 0); root.scale.setScalar(o.s || 42); const P = mixPose(o.pose || MPOSE.stand, MPOSE.stand, 0), r = o.run, br = Math.sin(t * 1.4) * 0.02, sh = (o.shiver || 0) * Math.sin(t * 58), a = r === undefined ? 0 : Math.sin(r * PI * 2);
    inner.position.set(sh * 0.03, P.y + (r === undefined ? 0 : Math.abs(Math.cos(r * PI * 2)) * 0.25), 0); set('MTorso', P.torso[0] + br, P.torso[1] + a * 0.12, P.torso[2]); const L = o.look || [0, 0]; set('MHead', P.head[0] - br - L[1], P.head[1] + L[0], P.head[2] + sh * 0.05); set('DragonJaw', (o.jaw || 0) + (o.shiver ? Math.abs(Math.sin(t * 34)) * 0.10 : 0));
    for (const [s, k] of [['L', 1], ['R', -1]]) { set('MThigh' + s, P.thigh[0] - a * 0.85 * k, 0, P.thigh[1] * k); set('MShin' + s, P.shin + (r === undefined ? 0 : 0.7 * Math.max(0, a * k)), 0, 0); const w = o.wave ? o.wave * Math.sin(t * 13 + k) * 0.3 : 0; set('MArm' + s, P.arm[0] + (r === undefined ? 0 : 0.35 * Math.sin(t * 17 + k)) + sh * 0.03 + w, 0, P.arm[1] * k); set('MFore' + s, P.fore[0], 0, P.fore[1] * k); }
    lids.forEach(l => { l.rotation.x = lerp(-1.15, 0.80, clamp01(o.lid || 0)) + PI * 0.1; l.visible = true; }); eyes.forEach(m => { m.emissiveIntensity = o.eye ?? 0.7; }); turnShells(); }
  return { root, N, slots, pose, mouth: () => N.MHead.localToWorld(v3(0, 0.4, 1.2)) };
}

export function buildBeasts({ parent, monsterParent, loaded, shellLo, spots }) {
  const pt = eyeTex({ iris: '#a8581c', dark: '#3a1808', ri: 300, pr: 178, hl: 1 }), mt = eyeTex({ iris: '#ff5a30', dark: '#7a0c08', white: '#f0dcb8', ri: 150, pr: 46, hl: 0.8, veins: 60 });
  const pebble = buildTurtle(loaded.tw_turtle.scene, pt); parent.add(pebble.root);
  const others = Array.from({ length: 11 }, (_, i) => { const T = buildTurtle(loaded.tw_turtlelo.scene, pt), s = shellLo(i); T.root.add(s.g); T.shell = s; monsterParent.add(T.root); return T; });
  const mon = buildMonster(loaded.tw_monster.scene, mt); monsterParent.add(mon.root);
  const tooth = new THREE.Group(); { const s = SkeletonUtils.clone(loaded.tw_tooth.scene); dressBeast(s, { ember: 0 }); s.traverse(o => { if (o.isMesh) { o.material.clearcoat = 0.2; o.material.roughness = Math.max(0.6, o.material.roughness); o.material.color.multiplyScalar(0.8); } }); s.scale.setScalar(5.4); tooth.add(s); monsterParent.add(tooth); }
  const monkey = new THREE.Group(); { const s = SkeletonUtils.clone(loaded.tw_monkey.scene); const kt = eyeTex({ iris: '#6a3a14', dark: '#200c04', ri: 210, pr: 120, hl: 1 }); dressBeast(s, { eye: '#6a3a10', ember: 0 }); s.traverse(o => { if (o.isMesh && o.material.name.startsWith('eye')) { o.material.map = kt; o.material.emissiveIntensity = 0; } else if (o.isMesh) { o.material.clearcoat = 0; o.material.roughness = 0.9; } }); monkey.add(s); monkey.userData.arm = s.getObjectByName('MkArm'); monkey.userData.head = s.getObjectByName('MkHead'); monkey.scale.setScalar(1.55); monsterParent.add(monkey); }
  function update(t, S) {
    const P = S.peb || {}; pebble.root.visible = S.set === 'town' && !P.hide; if (pebble.root.visible) { pebble.pose({ t, ...P }); }
    const M = S.mon; mon.root.visible = !!M; if (M) { mon.pose(M, t); mon.root.updateMatrixWorld(true); if (M.mouthAt) { const m = mon.mouth(); mon.root.position.add(v3(...M.mouthAt).sub(m)); mon.root.updateMatrixWorld(true); } }
    others.forEach((T, i) => { const o = S.others?.[i], w = !o && M && (M.worn === undefined ? 1 : typeof M.worn === 'function' ? M.worn(i) : M.worn); T.root.visible = !!(o || w); if (!T.root.visible) return;
      if (o) { if (T.root.parent !== monsterParent) monsterParent.add(T.root); T.root.position.set(...o.p); T.root.rotation.set(o.rx || 0, o.ry || 0, o.rz || 0, 'YXZ'); T.root.scale.setScalar(o.s || 1); T.pose({ t: t + i, legsOut: 1, ...o }); T.shell.lit(o.lit ?? 0); }
      else { const sl = mon.slots[i]; if (T.root.parent !== sl) sl.add(T.root); const u = M.out ? clamp01(M.out(i)) : 0, y = (M.lift ? M.lift(i) : 0); T.root.position.set(0, y + 6 * u, 0); T.root.rotation.set(u * 0.10 * Math.sin(t * 9 + i), 0, u * 0.08 * Math.sin(t * 7 + i * 2)); T.root.scale.setScalar(1.12); T.pose({ t: t + i, legsOut: u, pull: 1 - u, np: 0.7 * u, hp: 0.35 * u, phase: u > 0.4 ? t * 0.8 + i * 0.3 : null, sw: 0.3 * u }); T.neck.visible = u > 0.02; T.shell.lit(M.lit ? M.lit(i) : 0); return; } T.neck.visible = true; });
    const q = S.tooth; tooth.visible = !!q; if (q) { tooth.position.set(...q.p); tooth.rotation.set(...(q.r || [0, 0, 0]), 'YXZ'); tooth.scale.setScalar(q.s || 1); }
    const m = S.monkey; monkey.visible = !!m; if (m) { monkey.position.set(...m.p); monkey.rotation.set(0, m.ry || 0, 0); monkey.userData.arm.rotation.x = (m.arm || 0) + 0.12 * Math.sin(t * 9); monkey.userData.head.rotation.set(0.06 * Math.sin(t * 5), 0.10 * Math.sin(t * 2.3), 0); } }
  return { pebble, others, mon, tooth, monkey, update };
}
