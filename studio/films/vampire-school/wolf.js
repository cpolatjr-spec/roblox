// The king's smoke wolf: a sculpted head, jaw and two paws; the body, neck and tail are smoke.
// S.wolf = { p, ry, s, jaw 0..1, head: [rx, ry, rz], paws: [[x, y, z, rx], ...] (local), body(u) -> [x, y, z, r] local spine, k: 0..1 how solid it is, burst 0..1 }
import * as THREE from 'three';
import { dressBeast } from './beast.js';
import { hash, SETX, v3 } from './util.js';
export function buildWolf(scene, src) {
  const G = new THREE.Group(), R = new THREE.Group(); scene.add(G); G.add(R); const root = src.scene, B = dressBeast(root, { eye: '#ff2414', emberCol: '#ff1c18', ember: 1.6 }), n = {}; root.traverse(o => { n[o.name] = o; if (o.isMesh) { o.frustumCulled = false; if (o.material.name.startsWith('beast_hide') || o.material.name.startsWith('horn')) { o.material.color.set('#8a8098'); o.material.roughness = 0.6; } if (o.material.name.startsWith('eye')) o.material.emissiveIntensity = 4.5; } });
  const head = n.Head, jaw = n.Jaw, paw = n.Paw; R.add(head); const paws = [paw, paw.clone(true)]; paws.forEach(p => R.add(p)); G.visible = false;
  const L = new THREE.PointLight('#ff2a20', 0, 50, 1.3); R.add(L); L.position.set(0, 2.2, 2.4);
  return { G, head, update(t, S) { const w = S.wolf; G.visible = !!w; L.intensity = 0; if (!w) return; const s = w.s || 6; R.position.set(w.p[0] + SETX[S.set], w.p[1], w.p[2]); R.rotation.set(w.rx || 0, w.ry || 0, 0, 'YXZ'); R.scale.setScalar(s); head.rotation.set(...(w.head || [0, 0, 0]), 'YXZ'); head.position.set(...(w.hp || [0, 0, 0])); jaw.rotation.x = 0.75 * (w.jaw ?? 0.3); head.visible = !(w.burst > 0); L.intensity = head.visible ? 60 : 0;
    paws.forEach((p, i) => { const q = w.paws?.[i]; p.visible = !!q && head.visible; if (q) { p.position.set(q[0], q[1], q[2]); p.rotation.set(q[3] || 0, 0, 0); p.scale.setScalar(q[4] || 0.8); } }); R.updateMatrixWorld(true);
    const at = (x, y, z) => { const q = R.localToWorld(v3(x, y, z)); return [q.x - SETX[S.set], q.y, q.z]; }, body = w.body || (u => [0.5 * Math.sin(u * 5 + t * 5) * u, -0.1 - 0.9 * u + 0.2 * Math.sin(u * 7 - t * 7), -0.5 - 5.0 * u, 1.25 * (1 - 0.5 * u)]), b = w.burst || 0, K = w.k ?? 1;
    (S.smokes ??= []).push({ n: 620, col: '#0b0910', f: j => { const h = hash(j, 1), u = (hash(j, 2) + t * 0.10) % 1, a = hash(j, 3) * 6.28 + t * (0.6 + h), [x, y, z, r] = body(u), q = r * Math.sqrt(0.35 + 0.65 * hash(j, 6)) * (1 + 4 * b); const p = at(x + Math.cos(a) * q, y + Math.sin(a) * q * 0.95 + b * 1.5 * h, z + (h - 0.5) * 0.7 * (1 + 5 * b)); return [...p, s * r * (0.42 + 0.35 * h) * (1 + 0.9 * b), 0.62 * K * (1 - b)]; } });
    S.smokes.push({ n: 170, add: true, col: '#7a0a10', f: j => { const h = hash(j, 11), u = (hash(j, 12) + t * 0.16) % 1, a = hash(j, 13) * 6.28 - t * (0.9 + h), [x, y, z, r] = body(u), p = at(x + Math.cos(a) * r * (0.95 + 3 * b), y + Math.sin(a) * r * (0.95 + 3 * b), z); return [...p, s * r * (0.16 + 0.2 * h), 0.30 * K * (1 - b)]; } }); } };
}
