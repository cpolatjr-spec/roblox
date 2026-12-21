// The hidden gold crown: one in every film (see "Fingerprints" in STYLE_GUIDE.md). Always this same model.
//   const crown = hiddenCrown(0.35); crown.position.set(x, y, z); set.add(crown);     // size = width in studs, stands on y
import * as THREE from 'three';

export function hiddenCrown(size = 0.35) {
  const G = new THREE.Group(), add = (g, m, x = 0, y = 0, z = 0) => { const o = new THREE.Mesh(g, m); o.position.set(x, y, z); o.castShadow = o.receiveShadow = true; G.add(o); return o; };
  const gold = new THREE.MeshStandardMaterial({ name: 'metal_crown', color: '#ffc23a', metalness: 1, roughness: 0.24, emissive: '#7a4a00', emissiveIntensity: 0.35, side: THREE.DoubleSide });
  const gem = new THREE.MeshPhysicalMaterial({ name: 'gem_crown', color: '#e01030', roughness: 0.08, clearcoat: 1, emissive: '#a00018', emissiveIntensity: 0.5 });
  const N = 5, seg = 80, pos = [], idx = [];                         // the wall: five points, slightly flared, with thickness
  for (const [r0, r1] of [[0.44, 0.52], [0.40, 0.48]]) { const b = pos.length / 3;
    for (let i = 0; i <= seg; i++) { const a = i / seg * Math.PI * 2, k = Math.abs(((i / seg * N) % 1) - 0.5) * 2, h = 0.26 + 0.40 * k ** 1.25;
      const r = r0 + (r1 - r0) * h / 0.66; pos.push(Math.sin(a) * r0, 0, Math.cos(a) * r0, Math.sin(a) * r, h, Math.cos(a) * r); }
    for (let i = 0; i < seg; i++) { const q = b + i * 2; idx.push(q, q + 2, q + 1, q + 1, q + 2, q + 3); } }
  const M = (seg + 1) * 2; for (let i = 0; i < seg; i++) { const a = i * 2 + 1, c = M + a; idx.push(a, a + 2, c, c, a + 2, c + 2); }
  const w = new THREE.BufferGeometry(); w.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); w.setIndex(idx); w.computeVertexNormals(); add(w, gold);
  for (const [y, r, t] of [[0.03, 0.45, 0.045], [0.20, 0.47, 0.028]]) add(new THREE.TorusGeometry(r, t, 12, 60), gold, 0, y, 0).rotation.x = Math.PI / 2;
  for (let i = 0; i < N; i++) { const a = i / N * Math.PI * 2, b = a + Math.PI / N;
    add(new THREE.SphereGeometry(0.065, 16, 12), gold, Math.sin(a) * 0.52, 0.70, Math.cos(a) * 0.52);
    const g = add(new THREE.SphereGeometry(0.06, 16, 12), gem, Math.sin(b) * 0.465, 0.115, Math.cos(b) * 0.465); g.scale.set(1, 1, 0.5); g.rotation.y = b; }
  G.scale.setScalar(size); G.rotation.y = 0.3; G.name = 'hiddenCrown'; return G;
}
