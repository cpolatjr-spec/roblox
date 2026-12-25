// The giant made of the town: every bathhouse of the terraces is one instance that knows its home on the cliff and its place in the body.
//   S.gi = { p, ry, s, pose, at: [bone, [x, y, z]] (moves him so that this bone is there), asm 0..1 (from the cliff into the body), eye 0..1, star 0..1, jaw 0..1, shake, limp }
//   S.hF = (i, home) => null | { p, r, s }  moves houses that stand at home       S.hs = { a..h: { p, r, s } } eight spare houses for single stunts
import * as THREE from 'three';
import { lerp, clamp01, v3, rnd, ss, hash, TY, ravX } from './util.js';
import { iris } from './irises.js';
const PI = Math.PI;
// arm [x, z]: x < 0 swings forward and up, z > 0 away from the body; ...L / ...R override one side
export const GP = {
  stand: { arm: [0.05, 0.22], fore: [-0.35, 0] },
  rise: { torso: [0.35, 0, 0], head: [0.2, 0, 0], arm: [-0.2, 0.75], fore: [-0.7, 0], thigh: [-0.5, 0.12], shin: 0.8 },
  roar: { torso: [-0.18, 0, 0], head: [-0.25, 0, 0], arm: [-0.35, 1.15], fore: [-1.1, 0.2], thigh: [-0.1, 0.2], shin: 0.2 },
  wind: { torso: [-0.10, -0.55, 0], head: [0.25, 0.45, 0], armR: [0.35, 1.05], foreR: [-2.0, 0], armL: [-0.7, 0.5], foreL: [-0.9, 0], thighL: [-0.45, 0.15], shinL: 0.35, thighR: [0.35, 0.15], shinR: 0.25 },
  punch: { torso: [0.62, 0.42, 0], head: [-0.30, -0.30, 0], armR: [-1.62, 0.10], foreR: [-0.10, 0], armL: [0.45, 0.75], foreL: [-1.2, 0], thighL: [-0.85, 0.15], shinL: 0.75, thighR: [0.45, 0.15], shinR: 0.35 },
  swat: { torso: [0.30, 0.5, 0], head: [0.1, -0.2, 0], armL: [-1.35, 0.9], foreL: [-0.5, -0.2], armR: [-1.45, 0.05], foreR: [-0.35, 0], thighL: [-0.4, 0.15], shinL: 0.4 },
  reach: { torso: [0.15, 0, 0], head: [0.25, 0, 0], armR: [-1.55, 0.35], foreR: [-0.35, 0], armL: [-1.1, 0.7], foreL: [-0.6, 0] },
  open: { torso: [-0.12, 0, 0], head: [-0.05, 0, 0], arm: [-0.2, 1.25], fore: [-0.4, 0.3] },
};
const Z0 = { torso: [0, 0, 0], head: [0, 0, 0], thigh: [0, 0.10], arm: [0, 0.12], fore: [-0.1, 0], hand: [0, 0], shin: 0, foot: 0 }, LR = ['arm', 'fore', 'hand', 'thigh', 'shin', 'foot'];
const full = a => { const o = {}; for (const n in Z0) o[n] = a[n] ?? Z0[n]; for (const n of LR) { o[n + 'L'] = a[n + 'L'] ?? o[n]; o[n + 'R'] = a[n + 'R'] ?? o[n]; } return o; };
export const mixG = (a, b, k) => { const p = full(a), q = full(b), o = {}; for (const n in p) o[n] = Array.isArray(p[n]) ? p[n].map((v, i) => lerp(v, q[n][i], k)) : lerp(p[n], q[n], k); return o; };

// place in the body: [bone, x, y, z, rx, ry, rz, scale]; limbs hang along -y
const B_ = []; const put = (...a) => B_.push(a);
for (const s of ['L', 'R']) { const k = s === 'L' ? 1 : -1;
  put('arm' + s, 1.5 * k, 2, 0, 0, k * 1.4, k * -0.25, 1.35); put('arm' + s, 0, -7, 1, 0.3, k * 0.5, 0.1, 1.05); put('arm' + s, 1 * k, -13, -1.5, 2.9, k, 0.2, 1.0);
  put('fore' + s, 0, -3, 1.5, 0.2, k * 0.8, 0.2, 1.05); put('fore' + s, 2 * k, -10, 0, 3.0, k * 0.3, 0.1, 1.15); put('fore' + s, -2 * k, -11, 1, 0.25, k * 2, -0.2, 1.05); put('fore' + s, 0, -16, 0, 2.7, k * 1.2, 0, 1.1);
  put('hand' + s, 0, -5, 0, PI, 0, 0, 1.3); put('hand' + s, 4.5, -8, 3, 2.2, 0.2, 0.3, 0.9); put('hand' + s, -4.5, -8, 3, 2.2, -0.2, -0.3, 0.9); put('hand' + s, 0, -8, 4.5, 2.0, 0, 0, 0.95); put('hand' + s, 0, -9, -3.5, 3.6, 0.4, 0, 0.9);
  put('thigh' + s, 0, -4, 2, 0.2, k * 0.6, 0.1, 1.3); put('thigh' + s, 2.5 * k, -11, 0, 0.1, k * 1.6, 0.15, 1.2); put('thigh' + s, -2 * k, -13, 1.5, 2.9, 0.4, 0, 1.15);
  put('shin' + s, 0, -4, 1.5, 0.3, k * 0.2, 0, 1.15); put('shin' + s, 1.5 * k, -12, 0, 0.1, k * 1.2, 0, 1.3); put('shin' + s, -1.5 * k, -13, -1.5, 0, k * 2.4, 0.1, 1.2); put('foot' + s, 0, -3.5, 5, 0, 0, 0, 1.25); put('foot' + s, 0, -3.8, -3, 0, PI, 0, 1.1); }
for (const [x, y, z, rx, ry, rz, s] of [[-9, 25, 5, 0.1, -0.35, 0.12, 1.45], [9, 25, 5, 0.1, 0.35, -0.12, 1.45], [-12, 14, 4, -0.1, -0.7, 0.2, 1.25], [12, 14, 4, -0.1, 0.7, -0.2, 1.25], [0, 27, -5, -0.2, PI, 0, 1.5], [-8, 16, -6, 0, PI, 0.1, 1.4], [8, 16, -6, 0, PI, -0.1, 1.4], [0, 3, 5, 0.1, 0, 0, 1.45], [-7, 5, 0, 0, -1.2, 0.1, 1.25], [7, 5, 0, 0, 1.2, -0.1, 1.25], [0, 5, -5, 0, PI, 0, 1.3], [-6, -4, 2, 0.1, -0.5, 0.1, 1.2], [6, -4, 2, 0.1, 0.5, -0.1, 1.2]]) put('torso', x, y, z, rx, ry, rz, s);

export function buildGiant({ parent, variants, core, glowTex, glowM, mesh, M }) {
  // homes: rows on the terraces, never in the ravine and never on the stairs
  const homes = []; { const r = rnd(12); [[43, 1, 14.0], [71, 2, 14.6], [102, 3, 15.4], [135, 4, 16.4]].forEach(([z, k, dx]) => { for (let j = -8; j <= 8; j++) { const x = j * dx + (k % 2 ? 0 : 7.5) + (r() - 0.5) * 2.5; if (Math.abs(x) < 9.5 || (z < 80 && Math.abs(x - ravX(z)) < 20) || Math.abs(x) > 122) continue; homes.push([x, TY[k], z + (r() - 0.5) * 3, PI + (r() - 0.5) * 0.35, Math.floor(r() * 3), 0.95 + 0.2 * r()]); } }); }
  homes.sort((a, b) => Math.hypot(a[0], a[2] - 60) - Math.hypot(b[0], b[2] - 60));
  const SP = 'abcdefgh'.split(''), HS = homes.map((h, i) => ({ i, home: { p: v3(h[0], h[1], h[2]), q: new THREE.Quaternion().setFromAxisAngle(v3(0, 1, 0), h[3]), s: h[5] }, v: h[4], body: B_[i] || null })); SP.forEach((n, j) => HS.push({ i: HS.length, spare: n, v: j % 3 }));
  if (homes.length < B_.length) console.warn('too few houses', homes.length, B_.length);
  // one instanced mesh per house type and material
  const sets = variants.map((V, v) => { const L = HS.filter(h => h.v === v); L.forEach((h, k) => { h.k = k; }); const ms = V.map(({ geo, mat }) => { const o = new THREE.InstancedMesh(geo, mat, L.length); o.castShadow = !mat.userData.noCast; o.receiveShadow = true; o.frustumCulled = false; parent.add(o); return o; }); return { L, ms }; });
  // the skeleton
  const N = {}, root = new THREE.Group(), node = (n, p, x, y, z) => { const o = new THREE.Group(); o.position.set(x, y, z); p.add(o); N[n] = o; return o; }; parent.add(root); const hips = node('hips', root, 0, 44, 0), torso = node('torso', hips, 0, 0, 0); node('head', torso, 0, 34, 2);
  for (const [s, k] of [['L', 1], ['R', -1]]) { const a = node('arm' + s, torso, 20 * k, 27, 0), f = node('fore' + s, a, 0, -19, 0); node('hand' + s, f, 0, -19, 0); const t = node('thigh' + s, hips, 9 * k, -2, 0), sh = node('shin' + s, t, 0, -19, 0); node('foot' + s, sh, 0, -19, 0); }
  // rock and beams between the houses, so that nobody looks through him
  const cores = []; const cr = (b, r, h, x, y, z) => { const o = mesh(core(r, h, cores.length), M.coreRock, N[b], x, y, z); cores.push(o); const g = mesh(core(r * 0.93, h * 0.96, cores.length + 40), M.ember, N[b], x, y, z, false); g.rotation.y = 0.5; cores.push(g); }; for (const s of ['L', 'R']) { cr('arm' + s, 4.6, 17, 0, -8, 0); cr('fore' + s, 4.6, 17, 0, -9, 0); cr('hand' + s, 5.4, 9, 0, -7, 0); cr('thigh' + s, 5.6, 18, 0, -9, 0); cr('shin' + s, 5.2, 18, 0, -10, 0); } cr('torso', 11, 32, 0, 14, 0); cr('torso', 9, 14, 0, 0, 0);
  const ropes = []; for (const [b, y, r] of [['armL', -10, 7.4], ['armR', -10, 7.4], ['foreL', -14, 7.6], ['foreR', -14, 7.6], ['thighL', -8, 8.6], ['thighR', -8, 8.6]]) { const o = mesh(new THREE.TorusGeometry(r, 0.45, 8, 40).rotateX(PI / 2), M.rope, N[b], 0, y, 0); o.rotation.z = 0.12; ropes.push(o); }
  // the head: the biggest bathhouse, a helmet of roof, two round windows for eyes, a balcony for a jaw
  const H = new THREE.Group(); N.head.add(H); const jaw = new THREE.Group(); const eyes = []; { const V = variants.head; V.build(H); jaw.position.set(0, 1.2, 3.0); H.add(jaw); V.jaw(jaw); }
  const ec = document.createElement('canvas'); ec.width = ec.height = 512; { const g = ec.getContext('2d'); g.translate(256, 256); g.scale(2.1, 2.1); iris(g, 'moon', 0, 1); } const et = new THREE.CanvasTexture(ec); et.colorSpace = THREE.SRGBColorSpace; const em = new THREE.MeshStandardMaterial({ color: '#000', map: et, emissive: '#fff', emissiveMap: et, emissiveIntensity: 2.0, roughness: 0.3 });
  for (const s of [1, -1]) { const o = mesh(new THREE.CircleGeometry(2.7, 44), em, H, 4.3 * s, 8.4, 7.05, false); o.rotation.y = 0.08 * s; eyes.push(o); }
  // the star in his chest
  const st = new THREE.Group(); st.position.set(0, 17.5, 11.5); torso.add(st); const sm = glowM('#ff2430', 2.2), sg = mesh((() => { const S = new THREE.Shape(); for (let i = 0; i < 14; i++) { const a = i * PI / 7 + PI / 2, r = i % 2 ? 2.7 : 7.4 - (i % 4) * 0.5; i ? S.lineTo(Math.cos(a) * r, Math.sin(a) * r) : S.moveTo(Math.cos(a) * r, Math.sin(a) * r); } return new THREE.ExtrudeGeometry(S, { depth: 1.2, bevelEnabled: true, bevelSize: 0.5, bevelThickness: 0.5, bevelSegments: 1 }); })(), sm, st, 0, 0, -0.6, false), sh = new THREE.Sprite(new THREE.SpriteMaterial({ map: glowTex, color: '#ff2a30', transparent: true, opacity: 0.5, depthWrite: false, blending: THREE.AdditiveBlending, fog: false })); sh.scale.setScalar(34); st.add(sh); mesh(new THREE.TorusGeometry(8.6, 1.0, 10, 44), M.woodDk, st, 0, 0, -0.8); const sl = new THREE.PointLight('#ff3038', 0, 120, 1.2); sl.position.z = 8; st.add(sl);

  const e = new THREE.Euler(), O = new THREE.Matrix4(), P = v3(), Q = new THREE.Quaternion(), P2 = v3(), Q2 = new THREE.Quaternion(), S3 = v3(), hid = new THREE.Matrix4().makeScale(0, 0, 0).setPosition(0, -9999, 0);
  const rot = (n, x, y = 0, z = 0) => N[n].quaternion.setFromEuler(e.set(x, y, z, 'YXZ'));
  function update(t, S) { const o = S.gi, asm = o ? o.asm ?? 1 : 0; root.visible = !!o && asm > 0.02;
    if (o) { const p = full(o.pose || GP.stand), br = 0.012 * Math.sin(t * 1.5), sk = (o.shake || 0) * 0.02 * Math.sin(t * 33), lm = o.limp || 0; root.position.set(...(o.p || [0, 0, 78])); root.rotation.set(0, o.ry ?? PI, 0); root.scale.setScalar(o.s || 1); hips.position.y = 44 + (o.y || 0) - 4 * lm;
      rot('torso', p.torso[0] + br + 0.35 * lm, p.torso[1] + sk, p.torso[2]); rot('head', p.head[0] - br + 0.4 * lm + (o.look?.[1] || 0), p.head[1] + (o.look?.[0] || 0), p.head[2] + sk);
      for (const [s, k] of [['L', 1], ['R', -1]]) { const a = p['arm' + s], f = p['fore' + s], h = p['hand' + s], th = p['thigh' + s]; rot('arm' + s, lerp(a[0], 0.1, lm), 0, lerp(a[1], 0.12, lm) * k); rot('fore' + s, f[0] * (1 - lm * 0.7), 0, f[1] * k); rot('hand' + s, h[0], 0, h[1] * k); rot('thigh' + s, th[0], 0, th[1] * k); rot('shin' + s, p['shin' + s]); rot('foot' + s, -th[0] - p['shin' + s] + (p['foot' + s] || 0)); }
      root.updateMatrixWorld(true); if (o.at) { P.set(...(o.at[2] || [0, 0, 0])); N[o.at[0]].localToWorld(P); root.position.add(v3(...o.at[1]).sub(P)); root.updateMatrixWorld(true); }
      const ck = ss(0.45, 0.95, asm); cores.forEach(c => { c.scale.setScalar(Math.max(0.001, ck)); }); ropes.forEach(c => { c.visible = asm > 0.97; }); H.scale.setScalar(Math.max(0.001, ss(0.62, 0.92, asm)) * 1.25); H.position.y = 40 * (1 - ss(0.62, 0.92, asm)); const ek = o.eye ?? 1; em.emissiveIntensity = 2.0 * ek; jaw.rotation.x = 0.5 * (o.jaw || 0); const sk_ = o.star ?? 1; st.scale.setScalar(Math.max(0.001, ss(0.5, 0.7, asm))); sm.emissiveIntensity = 2.4 * sk_ * (0.85 + 0.15 * Math.sin(t * 5)); sg.rotation.z = t * 0.15; sh.material.opacity = 0.42 * sk_; sl.intensity = 900 * sk_ * ck; M.ember.emissiveIntensity = 1.1 * (o.ember ?? 1) * (0.8 + 0.2 * Math.sin(t * 3)); } else sl.intensity = 0;
    for (const { L, ms } of sets) { for (const h of L) { let m = hid;
        if (h.spare) { const w = S.hs?.[h.spare]; if (w) m = O.compose(P.set(...w.p), Q.setFromEuler(e.set(...(w.r || [0, 0, 0]), 'YXZ')), S3.setScalar(w.s || 1)); }
        else if (S.gone && !asm) m = hid;
        else { const H_ = h.home; let w = null; if (S.hF) w = S.hF(h.i, H_.p.toArray(), H_.s); if (w) { P.set(...w.p); Q.setFromEuler(e.set(...(w.r || [0, 0, 0]), 'YXZ')); if (w.rel) Q.premultiply(H_.q); S3.setScalar((w.s ?? 1) * H_.s); } else { P.copy(H_.p); Q.copy(H_.q); S3.setScalar(H_.s); }
          if (asm > 0) { if (h.body) { const b = h.body, d = hash(h.i, 5) * 0.55, k = ss(d, d + 0.42, asm); if (k > 0) { P2.set(b[1], b[2], b[3]); N[b[0]].localToWorld(P2); Q2.setFromEuler(e.set(b[4], b[5], b[6], 'YXZ')); N[b[0]].getWorldQuaternion(Qw); Q2.premultiply(Qw); const u = Math.sin(PI * k); P.lerp(P2, k); P.y += 16 * u; P.x += 14 * u * Math.sin(h.i * 2.1); P.z -= 10 * u * (0.5 + hash(h.i, 9)); Q.slerp(Q2, k); S3.setScalar(lerp(S3.x, b[7] * (S.gi.s || 1), k)); } } else if (S.gone) { const k = ss(0.1, 0.5, asm); S3.setScalar(S3.x * (1 - k) + 0.0001); } }
          m = O.compose(P, Q, S3); }
        for (const q of ms) q.setMatrixAt(h.k, m); } for (const q of ms) q.instanceMatrix.needsUpdate = true; } }
  const Qw = new THREE.Quaternion();
  const anchor = (b, o = [0, 0, 0]) => N[b].localToWorld(v3(...o)); return { update, anchor, homes: HS, N };
}
