// Effects of "Never Take the Last Bus": sparkle bursts, light pulses, the names flying to the kids as golden lights, cold
// breath, sparks from the skidding wheels. Everything is computed from t and S only.
//   S.bursts = [{ p, k, n, col, spread, up, grav, seed }]   S.booms = [{ p, k, size, col }]
//   S.orbs = [{ a, b, k, col }] a name on its way from a to b   S.mist = [{ p, k, dir }]   (bus: true = bus coordinates)
import * as THREE from 'three';
import { rnd, lerp, ease, v3 } from './util.js';
const PI = Math.PI;

export function buildFx({ scene, glowTex, softTex }) {
  const G = new THREE.Group(); scene.add(G);
  const spr = (c, s, o = 1) => { const sp = new THREE.Sprite(new THREE.SpriteMaterial({ map: glowTex, color: c, transparent: true, opacity: o, depthWrite: false, blending: THREE.AdditiveBlending, fog: false })); sp.scale.setScalar(s); sp.visible = false; G.add(sp); return sp; };
  const NP = 1600, pP = new Float32Array(NP * 3), pC = new Float32Array(NP * 3), pG = new THREE.BufferGeometry();
  pG.setAttribute('position', new THREE.BufferAttribute(pP, 3)); pG.setAttribute('color', new THREE.BufferAttribute(pC, 3));
  const parts = new THREE.Points(pG, new THREE.PointsMaterial({ size: 0.2, map: glowTex, vertexColors: true, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, fog: false })); parts.frustumCulled = false; G.add(parts);
  const booms = Array.from({ length: 4 }, () => { const s = spr('#ffffff', 1), L = new THREE.PointLight('#ffffff', 0, 30, 1.5); G.add(L); return { s, L }; });
  const orbs = Array.from({ length: 4 }, () => { const L = new THREE.PointLight('#ffd060', 0, 16, 1.5); G.add(L); return { L, dots: Array.from({ length: 12 }, (_, i) => spr('#ffd060', 0.62 - i * 0.045)) }; });
  const mists = Array.from({ length: 16 }, () => { const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: softTex, color: '#c8e4ff', transparent: true, opacity: 0, depthWrite: false })); G.add(s); return s; });
  const tc = new THREE.Color(), q = new THREE.Vector3();

  function update(t, S, { world }) {
    const at = o => (p => o.bus ? world.BUS.localToWorld(q.set(...p)).toArray() : p);
    let i = 0;
    for (const b of S.bursts || []) { if (b.k <= 0 || b.k >= 1) continue; const r = rnd(b.seed || 7), k = b.k, c = at(b)(b.p); tc.set(b.col || '#ffd060');
      for (let j = 0; j < (b.n || 60) && i < NP; j++, i++) { const a = r() * PI * 2, e = (r() - 0.35) * PI, d = (b.spread || 3) * (0.3 + r() * 0.7) * (0.45 + 0.55 * ease.out(Math.min(1, k * 1.3))), f = (1 - k) * Math.min(1, k * 6) * (0.55 + 0.45 * Math.sin(j + k * 18)) * 1.5;
        pP.set([c[0] + Math.cos(a) * Math.cos(e) * d, c[1] + Math.sin(e) * d + (b.up || 0) * k - (b.grav || 0) * k * k, c[2] + Math.sin(a) * Math.cos(e) * d], i * 3); pC.set([tc.r * f, tc.g * f, tc.b * f], i * 3); } }
    for (; i < NP; i++) pP.set([0, -9999, 0], i * 3);
    pG.attributes.position.needsUpdate = pG.attributes.color.needsUpdate = true;
    booms.forEach((B, n) => { const b = S.booms?.[n], on = !!b && b.k > 0 && b.k < 1; B.s.visible = on; B.L.intensity = 0; if (!on) return; const p = at(b)(b.p); B.s.position.set(...p); B.s.scale.setScalar((b.size ?? 5) * 0.5 * (0.5 + ease.out(b.k))); B.s.material.color.set(b.col || '#ffd060'); B.s.material.opacity = (1 - b.k) * 0.14; B.L.position.set(...p); B.L.color.set(b.col || '#ffd060'); B.L.intensity = 9 * (1 - b.k); });
    orbs.forEach((O, n) => { const o = S.orbs?.[n], on = !!o && o.k > 0 && o.k < 1; O.L.intensity = 0; O.dots.forEach((d, j) => { const k = on ? o.k - j * 0.035 : -1; d.visible = k > 0; if (!d.visible) return; const e = ease.sin(k), f = at(o); const a = o.a, b = o.b;
        const p = f([lerp(a[0], b[0], e) + Math.sin(k * 9 + n) * 0.3 * Math.sin(PI * k), lerp(a[1], b[1], e) + Math.sin(PI * k) * 1.1, lerp(a[2], b[2], e)]); d.position.set(...p); d.material.opacity = 0.9 * (1 - j / 13); if (j === 0) { O.L.position.set(...p); O.L.intensity = 2; } }); });
    mists.forEach((s, n) => { const list = S.mist || [], m = list[n % Math.max(1, list.length)], u = m ? m.k * 1.5 - (n / 16) * 0.5 : -1; s.visible = !!m && u > 0 && u < 1; if (!s.visible) return; const r = rnd(n + 3), d = m.dir || [0, 0, 1]; const p = at(m)(m.p.map((x, j) => x + d[j] * u * 3 + (r() - 0.5) * u * 1.6)); s.position.set(...p); s.scale.setScalar(0.4 + u * 1.6); s.material.opacity = 0.09 * Math.sin(PI * u); });
  }
  return { update };
}
