// The hundred ninjas as one crowd: small blocky people, instanced. S.crowd = [{ pose: 'fly' | 'stand' | 'cheer', list: [[x, y, z, scale, rx, ry, rz, colour 0..5]] }]
import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
const PI = Math.PI, CAP = 230;
export const NCOL = ['#4a5078', '#8a3a2a', '#2f6a5a', '#7a5a9a', '#b8863a', '#39424e'].map(c => new THREE.Color(c));
const POSE = { stand: { la: [0.1, 0.12], ra: [-0.1, -0.12], ll: 0, rl: 0 }, cheer: { la: [-2.8, 0.25], ra: [-2.8, -0.25], ll: 0.1, rl: -0.1 }, fly: { la: [-2.3, 0.9], ra: [-1.7, -1.1], ll: 0.8, rl: -0.6 } };
export function buildCrowd({ scene, T }) {
  const G = new THREE.Group(); scene.add(G); const rb = (w, h, d, r = 0.12) => new RoundedBoxGeometry(w, h, d, 2, r), out = {};
  const white = g => { const n = g.attributes.position.count; g.setAttribute('color', new THREE.BufferAttribute(new Float32Array(n * 3).fill(1), 3)); return g; }, tint = (g, c) => { const q = new THREE.Color(c), n = g.attributes.position.count, A = new Float32Array(n * 3); for (let i = 0; i < n; i++) A.set([q.r, q.g, q.b], i * 3); g.setAttribute('color', new THREE.BufferAttribute(A, 3)); return g; };
  for (const [name, p] of Object.entries(POSE)) { const cl = [], dt = [], limb = (g, x, y, rx, rz) => g.applyMatrix4(new THREE.Matrix4().makeRotationFromEuler(new THREE.Euler(rx, 0, rz, 'YXZ'))).translate(x, y, 0);
    cl.push(white(rb(1.9, 1.9, 1.05).translate(0, 2.95, 0)), white(new THREE.SphereGeometry(0.86, 18, 14).scale(1.02, 0.98, 1).toNonIndexed().translate(0, 4.72, 0)));
    for (const [k, s] of [['la', 1], ['ra', -1]]) { cl.push(white(limb(rb(0.82, 1.35, 0.85).translate(0, -0.55, 0), s * 1.38, 3.75, p[k][0], p[k][1]))); dt.push(tint(limb(rb(0.74, 0.5, 0.78).translate(0, -1.35, 0), s * 1.38, 3.75, p[k][0], p[k][1]), '#15131a'), tint(limb(rb(0.62, 0.36, 0.66).translate(0, -1.72, 0), s * 1.38, 3.75, p[k][0], p[k][1]), '#dca47c')); }
    for (const [k, s] of [['ll', 1], ['rl', -1]]) { cl.push(white(limb(rb(0.9, 1.2, 0.95).translate(0, -0.6, 0), s * 0.5, 2.05, p[k], 0))); dt.push(tint(limb(rb(0.86, 0.95, 0.92).translate(0, -1.55, 0), s * 0.5, 2.05, p[k], 0), '#1a171f')); }
    dt.push(tint(rb(1.98, 0.36, 1.14, 0.08).translate(0, 2.16, 0), '#c8b088'), tint(rb(1.3, 0.42, 0.3, 0.1).translate(0, 4.82, 0.72), '#e0b08c'), tint(rb(2.0, 0.16, 1.12, 0.05).translate(0, 3.55, 0), '#100e14'), tint(rb(1.86, 0.24, 1.8, 0.1).translate(0, 5.22, 0), '#c83a28')); for (const s of [-1, 1]) dt.push(tint(new THREE.SphereGeometry(0.13, 8, 8).scale(1, 1.4, 0.6).toNonIndexed().translate(s * 0.3, 4.83, 0.87), '#0a0810')); dt.push(tint(rb(0.2, 3.4, 0.2, 0.05).rotateZ(0.7).translate(0, 3.4, -0.72), '#1c1a22'), tint(rb(0.24, 0.8, 0.24, 0.05).rotateZ(0.7).translate(-1.3, 4.95, -0.72), '#d8a040'), tint(rb(0.5, 0.9, 0.12, 0.05).rotateX(0.4).translate(0.4, 5.0, -1.0), '#c83a28'));
    const mk = (g, m) => { const o = new THREE.InstancedMesh(mergeGeometries(g.map(q => { for (const k of Object.keys(q.attributes)) if (!['position', 'normal', 'color'].includes(k)) q.deleteAttribute(k); return q; })), m, CAP); o.castShadow = o.receiveShadow = true; o.frustumCulled = false; G.add(o); return o; };
    const a = mk(cl, new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.85 })), b = mk(dt, new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.7 })); for (let i = 0; i < CAP; i++) a.setColorAt(i, NCOL[i % 6]); out[name] = { a, b }; }
  const d = new THREE.Object3D();
  function update(t, S) { const n = { stand: 0, cheer: 0, fly: 0 }; for (const c of S.crowd || []) { const o = out[c.pose]; for (const [x, y, z, s = 1, rx = 0, ry = 0, rz = 0, k = 0] of c.list) { const i = n[c.pose]; if (i >= CAP) break; n[c.pose]++; d.position.set(x, y, z); d.rotation.set(rx, ry, rz, 'YXZ'); d.scale.setScalar(s); d.updateMatrix(); o.a.setMatrixAt(i, d.matrix); o.b.setMatrixAt(i, d.matrix); o.a.setColorAt(i, NCOL[k % 6]); } }
    for (const k in out) for (const o of [out[k].a, out[k].b]) { o.count = Math.max(1, n[k]); o.visible = n[k] > 0; if (n[k]) { o.instanceMatrix.needsUpdate = true; if (o.instanceColor) o.instanceColor.needsUpdate = true; } } }
  void PI; void T; return { update };
}
// one neat pile of 99 sleepers, laid like logs: rows of 14, 13, 12 ... 4. Returns [x, y] of ninja i.
export const pileAt = i => { let k = i, n = 14, j = 0; while (k >= n) { k -= n; n--; j++; } return [(k - (n - 1) / 2) * 2.0, j * 1.5 + 0.7]; };
