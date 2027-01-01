// Iron chains, drawn as instanced links. Computed from the state S only:
//   S.chains = [{ a, b, via, sag, link, glow, col, hook, coil: { r, turns, n }, half, wave, hs }]
// a / b / via points: [x, y, z] in the shot's set, or a function returning a world position (hands, beasts): engine.js resolves
// { act, h: 'L' | 'R' } and { beast, node, p } before calling update. glow 0..1 lights the links up, pulse 0..1 sends a light along them.
import * as THREE from 'three';
import { v3, lerp, clamp01, SETX } from './util.js';
const PI = Math.PI, MAX = 2600;

export function hookGeometry() {             // a crescent moon with a sharp tip, about 2 studs wide, hanging from its ring at the origin
  const s = new THREE.Shape(), N = 40, A = 2.25; for (let i = 0; i <= N; i++) { const a = -A + 2 * A * i / N, x = Math.sin(a), y = -Math.cos(a); i ? s.lineTo(x, y) : s.moveTo(x, y); } for (let i = N; i >= 0; i--) { const u = i / N, a = -A + 2 * A * u, w = 0.42 * Math.sin(PI * u) ** 0.8 + 0.01; s.lineTo(Math.sin(a) * (1 - w), -Math.cos(a) * (1 - w)); } s.closePath();
  const g = new THREE.ExtrudeGeometry(s, { depth: 0.16, bevelEnabled: true, bevelThickness: 0.09, bevelSize: 0.06, bevelSegments: 2, curveSegments: 12 }).translate(0, 0, -0.08); return g.rotateZ(0.55).translate(0.25, -1.45, 0);
}
export function buildChains({ scene, glowTex }) {
  const G = new THREE.Group(); scene.add(G);
  const lg = new THREE.TorusGeometry(0.30, 0.095, 8, 18).scale(1, 1.62, 1.12);                       // one link, long axis y
  const m = new THREE.MeshStandardMaterial({ color: '#ffffff', metalness: 0.85, roughness: 0.34, emissive: '#20242e', emissiveIntensity: 0.4, fog: false }), im = new THREE.InstancedMesh(lg, m, MAX); im.castShadow = im.receiveShadow = true;
  const gm = new THREE.MeshBasicMaterial({ color: '#ffffff', transparent: true, opacity: 0.85, depthWrite: false, blending: THREE.AdditiveBlending, fog: false }), ig = new THREE.InstancedMesh(new THREE.TorusGeometry(0.30, 0.125, 6, 14).scale(1, 1.62, 1.12), gm, MAX);
  for (const o of [im, ig]) { o.frustumCulled = false; G.add(o); } const c0 = new THREE.Color(); for (let i = 0; i < MAX; i++) { ig.setColorAt(i, c0); im.setColorAt(i, c0); } const iron = new THREE.Color('#8a909e'), goldC = new THREE.Color('#ffc040');
  const hg = hookGeometry(), hooks = Array.from({ length: 5 }, () => { const H = new THREE.Group(), mm = new THREE.MeshStandardMaterial({ color: '#eef4ff', metalness: 0.8, roughness: 0.24, emissive: '#4aa8ff', emissiveIntensity: 0, fog: false }), o = new THREE.Mesh(hg, mm); o.castShadow = true;
    const r = new THREE.Mesh(new THREE.TorusGeometry(0.26, 0.09, 10, 24), mm); r.position.y = -0.12; const sp = new THREE.Sprite(new THREE.SpriteMaterial({ map: glowTex, color: '#58b8ff', transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending, fog: false })); sp.position.y = -1.2; H.add(o, r, sp); H.visible = false; G.add(H); return { H, mm, sp }; });
  const D = new THREE.Object3D(), up = v3(0, 1, 0), p = v3(), q = v3(), tan = v3(), qt = new THREE.Quaternion(), qr = new THREE.Quaternion(), col = new THREE.Color(), M = new THREE.Matrix4();
  function points(c, X) { const P = x => typeof x === 'function' ? x() : v3(x[0] + X, x[1], x[2]); const a = P(c.a), b = P(c.b), L = [a.clone()]; const mid = (c.via || []).map(P);
    if (mid.length) L.push(...mid); else { const n = 6, sag = c.sag ?? 0, w = c.wave || 0; for (let i = 1; i < n; i++) { const u = i / n; p.lerpVectors(a, b, u); p.y -= sag * 4 * u * (1 - u); if (w) { p.x += w * Math.sin(u * 9 + (c.ph || 0)) * Math.sin(PI * u); p.y += w * 0.6 * Math.cos(u * 11 + (c.ph || 0) * 1.3) * Math.sin(PI * u); } L.push(p.clone()); } }
    if (c.coil) { const { r, turns, h = 0.5, k = 1 } = c.coil, n = Math.max(2, Math.ceil(turns * 12 * k)), dir = q.subVectors(L[L.length - 1], b), a0 = Math.atan2(dir.x, dir.z); for (let i = 0; i <= n; i++) { const an = a0 + i / 12 * PI * 2; L.push(v3(b.x + Math.sin(an) * r, b.y + (i / (turns * 12) - 0.5) * h * turns, b.z + Math.cos(an) * r)); } } else L.push(b.clone());
    return L; }
  function update(t, S) { let n = 0; const X = SETX[S.set] || 0; hooks.forEach(h => { h.H.visible = false; }); let hi = 0;
    for (const c of S.chains || []) { const L = points(c, X), C = new THREE.CatmullRomCurve3(L, false, 'centripetal'), len = C.getLength(), s = c.link || 0.62, step = 0.76 * s, N = Math.min(MAX - n, Math.max(1, Math.floor(len / step))), gl = c.glow || 0; C.arcLengthDivisions = Math.min(400, Math.max(60, N)); C.updateArcLengths(); col.set(c.col || '#3a9cff');
      for (let i = 0; i < N; i++, n++) { const u = (i + 0.5) / N; if (c.from !== undefined && (u < c.from || u > (c.to ?? 1))) { M.makeScale(0, 0, 0); im.setMatrixAt(n, M); ig.setMatrixAt(n, M); continue; } C.getPointAt(u, p); C.getTangentAt(u, tan); qt.setFromUnitVectors(up, tan); qr.setFromAxisAngle(up, (i % 2) * PI / 2 + 0.3); D.position.copy(p); D.quaternion.copy(qt).multiply(qr); D.scale.setScalar(s); D.updateMatrix(); im.setMatrixAt(n, D.matrix); im.setColorAt(n, c.gold ? goldC : iron); ig.setMatrixAt(n, D.matrix);
        let k = gl * (0.55 + 0.25 * Math.sin(i * 0.5 - t * 9)); if (c.pulse !== undefined) k = Math.max(k * (u < c.pulse ? 1 : 0.05), 1.7 * Math.exp(-(((u - c.pulse) / 0.05) ** 2))); ig.setColorAt(n, c0.copy(col).multiplyScalar(k)); }
      if (c.hook && hi < hooks.length) { const h = hooks[hi++]; C.getPointAt(1, p); C.getTangentAt(1, tan); h.H.visible = true; h.H.position.copy(p); h.H.quaternion.setFromUnitVectors(v3(0, -1, 0), tan); if (c.spin) h.H.rotateY(c.spin); h.H.scale.setScalar(c.hs || s * 1.5); h.mm.emissiveIntensity = 0.1 + 1.0 * gl; h.sp.material.opacity = 0.4 * gl; h.sp.scale.setScalar(4); } }
    im.count = ig.count = Math.max(1, n); im.visible = n > 0; ig.visible = n > 0 && (S.chains || []).some(c => c.glow > 0.01 || c.pulse !== undefined); if (n) { im.instanceMatrix.needsUpdate = ig.instanceMatrix.needsUpdate = true; ig.instanceColor.needsUpdate = im.instanceColor.needsUpdate = true; } }
  return { update };
}
