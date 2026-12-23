// The cup: blue glass in a golden snake setting, with a ring for every sip. The water glows, so you can always count what is left.
//   setCup(cup, sips, t, glow)   sips 0..3 (may be fractional while pouring)
import * as THREE from 'three';
const PI = Math.PI;
export function makeCup(glowTex) {
  const G = new THREE.Group(), gold = new THREE.MeshStandardMaterial({ color: '#f0b440', metalness: 1, roughness: 0.24 }), gem = new THREE.MeshPhysicalMaterial({ color: '#e0402c', roughness: 0.1, clearcoat: 1, emissive: '#8a1408', emissiveIntensity: 0.5 });
  const glass = new THREE.MeshPhysicalMaterial({ color: '#8fe0f0', transparent: true, opacity: 0.26, roughness: 0.06, clearcoat: 1, side: THREE.DoubleSide, depthWrite: false, emissive: '#1a5a7a', emissiveIntensity: 0.25 });
  const rad = y => 0.27 + 0.17 * Math.min(1, y / 0.95) ** 0.7, Y0 = 0.16, H = 0.92, add = (g, m, y = 0) => { const o = new THREE.Mesh(g, m); o.position.y = y; o.castShadow = m !== glass; G.add(o); return o; };
  const pts = []; for (let i = 0; i <= 16; i++) { const y = i / 16 * H; pts.push(new THREE.Vector2(rad(y), y)); } const gl = add(new THREE.LatheGeometry(pts, 40), glass, Y0); gl.renderOrder = 4;
  add(new THREE.CylinderGeometry(0.29, 0.36, 0.10, 32), gold, 0.05); add(new THREE.CylinderGeometry(0.27, 0.22, 0.10, 32), gold, 0.13); add(new THREE.TorusGeometry(0.33, 0.035, 10, 40).rotateX(PI / 2), gold, 0.05);
  for (let k = 1; k <= 3; k++) { const y = 0.04 + k * 0.27; add(new THREE.TorusGeometry(rad(y) + 0.012, 0.020, 8, 44).rotateX(PI / 2), gold, Y0 + y); for (let i = 0; i < 3; i++) { const a = i * 2 * PI / 3 + k * 0.5, g = add(new THREE.SphereGeometry(0.035, 10, 8), gem, Y0 + y); g.position.x = Math.sin(a) * (rad(y) + 0.03); g.position.z = Math.cos(a) * (rad(y) + 0.03); } }
  add(new THREE.TorusGeometry(rad(H), 0.032, 10, 44).rotateX(PI / 2), gold, Y0 + H);
  const sp = []; for (let i = 0; i <= 80; i++) { const u = i / 80, a = u * PI * 2 * 1.6 + 0.6, y = 0.05 + u * 0.86; sp.push(new THREE.Vector3(Math.sin(a) * (rad(y) + 0.045), Y0 + y, Math.cos(a) * (rad(y) + 0.045))); } add(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(sp), 110, 0.030, 8), gold); { const e = sp[80], h = add(new THREE.SphereGeometry(0.075, 14, 10).scale(1, 0.75, 1.5), gold); h.position.copy(e); h.lookAt(e.x * 3, e.y + 0.1, e.z * 3); for (const s of [-1, 1]) { const q = new THREE.Mesh(new THREE.SphereGeometry(0.018, 8, 6), gem); q.position.set(s * 0.045, 0.035, 0.06); h.add(q); } }       // a little golden snake winds around it
  const water = new THREE.MeshStandardMaterial({ color: '#0a5aa8', emissive: '#18a0ff', emissiveIntensity: 1.6, roughness: 0.1 }), top = new THREE.MeshStandardMaterial({ color: '#2a9ae8', emissive: '#6ad0ff', emissiveIntensity: 1.8, roughness: 0.05 });
  const NW = 12, wg = new THREE.LatheGeometry(Array.from({ length: NW + 1 }, (_, i) => new THREE.Vector2(0.25, i / NW)), 32), w = add(wg, water, Y0 + 0.03); w.castShadow = false; const lid = add(new THREE.CircleGeometry(1, 32).rotateX(-PI / 2), top); lid.castShadow = false;
  const halo = new THREE.Sprite(new THREE.SpriteMaterial({ map: glowTex, color: '#3ab0ff', transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, fog: false })); G.add(halo);
  const L = new THREE.PointLight('#4ab8ff', 0, 14, 1.6); G.add(L); L.position.y = 1.4; G.userData = { w, lid, water, top, halo, L, rad, Y0 }; return G;
}
export function setCup(G, sips, t = 0, glow = 1) {
  const { w, lid, water, top, halo, L, rad, Y0 } = G.userData, h = Math.max(0, sips) * 0.27, on = sips > 0.02; w.visible = lid.visible = on; halo.visible = on; L.intensity = on ? (1.4 + 0.8 * sips) * glow : 0; if (!on) return;
  const p = w.geometry.attributes.position; for (let i = 0; i < p.count; i++) { const u = (i % 13) / 12, y = u * h, a = Math.floor(i / 13) / 32 * PI * 2, r = rad(y + 0.03) - 0.022; p.setXYZ(i, Math.sin(a) * r, y, Math.cos(a) * r); } p.needsUpdate = true; w.geometry.computeVertexNormals();
  lid.position.y = Y0 + 0.03 + h + 0.006 * Math.sin(t * 5); lid.scale.setScalar(rad(h + 0.03) - 0.022); const b = glow * (0.9 + 0.1 * Math.sin(t * 4)); water.emissiveIntensity = 0.95 * b; top.emissiveIntensity = 1.15 * b; halo.position.y = Y0 + h * 0.6; halo.scale.setScalar(1.6 + 0.35 * sips); halo.material.opacity = 0.30 * b;
}
