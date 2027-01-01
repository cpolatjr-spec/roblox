// Olly the giant (and his free hand that comes out of the lake). Every pose is set from scratch each frame.
//   S.gi = { p, ry, s, pose, face: 'sad' | 'oh' | 'laugh', lid 0..1, look: [yaw, pitch], dark 0..1, eye, brow, curl: [L, R] or a number, tears 0..1, sob, shake }
//   S.hand = { p, r, s, curl, dark }   the forearm with the hand alone, p = the wrist
import * as THREE from 'three';
import * as SkeletonUtils from 'three/addons/utils/SkeletonUtils.js';
import { dressBeast } from './beast.js';
import { lerp, clamp01, v3, rnd } from './util.js';
const PI = Math.PI;

function eyeTex() {                                                              // a big wet child's eye, red from crying
  const c = document.createElement('canvas'); c.width = c.height = 1024; const g = c.getContext('2d'), m = 512, r = rnd(5), R = 205, P = 112;
  const w = g.createRadialGradient(m, m, 150, m, m, 400); w.addColorStop(0, '#ffe4de'); w.addColorStop(0.62, '#ff9a92'); w.addColorStop(1, '#f03848'); g.fillStyle = w; g.fillRect(0, 0, 1024, 1024); g.lineCap = 'round';
  for (let i = 0; i < 84; i++) { let a = r() * 7, q = 500; g.strokeStyle = `rgba(220,20,40,${0.35 + 0.5 * r()})`; g.lineWidth = 2 + 5 * r(); g.beginPath(); g.moveTo(m + Math.cos(a) * q, m + Math.sin(a) * q); while (q > R + 6 + 90 * r()) { q -= 16; a += (r() - 0.5) * 0.14; g.lineTo(m + Math.cos(a) * q, m + Math.sin(a) * q); } g.stroke(); }
  const q = g.createRadialGradient(m, m + 70, 20, m, m, R); q.addColorStop(0, '#6ae8ff'); q.addColorStop(0.55, '#2a90f0'); q.addColorStop(1, '#0c2a80'); g.fillStyle = q; g.beginPath(); g.arc(m, m, R, 0, 7); g.fill();
  for (let i = 0; i < 170; i++) { const a = i / 170 * 6.283; g.strokeStyle = i % 2 ? 'rgba(190,245,255,0.4)' : 'rgba(6,20,90,0.35)'; g.lineWidth = 3; g.beginPath(); g.moveTo(m + Math.cos(a) * (P + 6), m + Math.sin(a) * (P + 6)); g.lineTo(m + Math.cos(a + 0.03) * R * (0.78 + 0.18 * r()), m + Math.sin(a + 0.03) * R * (0.78 + 0.18 * r())); g.stroke(); }
  g.strokeStyle = 'rgba(6,14,50,0.95)'; g.lineWidth = 16; g.beginPath(); g.arc(m, m, R, 0, 7); g.stroke(); g.fillStyle = '#040612'; g.beginPath(); g.arc(m, m, P, 0, 7); g.fill();
  g.fillStyle = '#fff'; g.beginPath(); g.ellipse(m - 72, m - 78, 52, 60, 0.4, 0, 7); g.fill(); g.fillStyle = 'rgba(255,255,255,0.85)'; g.beginPath(); g.arc(m + 74, m + 68, 25, 0, 7); g.fill(); g.beginPath(); g.arc(m + 28, m + 126, 13, 0, 7); g.fill();
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.flipY = false; t.anisotropy = 8; return t; }

export const GPOSE = {
  stand: { y: 2.77 },
  hug: { torso: [0.20, 0, 0], head: [0.26, 0, 0], thigh: [-2.45, 0.16], shin: 2.55, arm: [-0.50, 0.04], fore: [-0.34, -0.50], hand: [0.25, -0.1], y: 0.24 },
  sit: { torso: [0.06, 0, 0], head: [0.10, 0, 0], thigh: [-2.35, 0.26], shin: 2.45, arm: [-0.42, 0.14], fore: [-0.45, -0.30], hand: [0.2, 0], y: 0.24 },
  offer: { torso: [0.34, 0, 0], head: [0.05, 0, 0], thigh: [-2.35, 0.30], shin: 2.45, arm: [-0.55, 0.14], fore: [-0.45, -0.30], armR: [-1.22, 0.02], foreR: [-0.30, -0.10], handR: [-0.10, 0], hand: [0.1, 0], y: 0.24 },
  wade: { torso: [0.16, 0, 0], head: [0.10, 0, 0], arm: [-0.25, 0.20], fore: [-0.5, -0.1], y: 2.77 },
  joy: { torso: [-0.22, 0, 0], head: [-0.34, 0, 0], arm: [-0.5, 0.75], fore: [-1.1, 0.1], armR: [-2.35, 0.32], foreR: [-0.30, 0.1], handR: [1.5, 0], y: 2.77 },
  point: { torso: [0.06, 0, 0], head: [0.34, 0, 0], thigh: [-2.35, 0.26], shin: 2.45, arm: [-0.62, 0.12], fore: [-1.10, -0.40], hand: [0.2, 0], y: 0.24 },
};
const Z0 = { torso: [0, 0, 0], head: [0, 0, 0], thigh: [0, 0], arm: [0, 0.05], fore: [-0.08, 0], hand: [0, 0], shin: 0, y: 2.77 };
const full = a => { const o = {}; for (const n in Z0) o[n] = a[n] ?? Z0[n]; for (const n of ['arm', 'fore', 'hand']) { o[n + 'L'] = a[n + 'L'] ?? o[n]; o[n + 'R'] = a[n + 'R'] ?? o[n]; } return o; };
export const mixG = (a, b, k) => { const p = full(a), q = full(b), o = {}; for (const n in p) o[n] = Array.isArray(p[n]) ? p[n].map((v, i) => lerp(v, q[n][i], k)) : lerp(p[n], q[n], k); return o; };

export function buildBeasts({ parent, loaded }) {
  const tex = eyeTex(), DK = { value: 0 }, DKH = { value: 0 }, T = { value: 0 }, dkCol = { value: new THREE.Color('#0a1230') };
  function make(src, D) {
    const d = dressBeast(src, { ember: 1.5, emberCol: '#38d0ff' }); const N = {}, eyes = [];
    src.traverse(o => { o.name && (N[o.name] = o); if (!o.isMesh) return; o.frustumCulled = false; const m = o.material, n = m.name;
      if (n.startsWith('eye')) { Object.assign(m, { map: tex, emissiveMap: tex, roughness: 0.03, clearcoat: 1 }); m.emissive.set('#fff'); m.emissiveIntensity = 0.3; eyes.push(m); return; }
      if (n === 'beast_cloth') { m.roughness = 0.85; m.clearcoat = 0.05; } else if (n === 'beast_skin') { m.roughness = 0.42; m.clearcoat = 0.4; } else if (n === 'hair_giant') { m.roughness = 0.35; m.clearcoat = 0.5; }
      const prev = m.onBeforeCompile; m.onBeforeCompile = sh => { prev?.(sh); sh.uniforms.uDk = D; sh.uniforms.uDkC = dkCol; sh.fragmentShader = sh.fragmentShader.replace('void main() {', 'uniform float uDk; uniform vec3 uDkC;\nvoid main() {').replace('#include <opaque_fragment>', 'outgoingLight = mix(outgoingLight, uDkC + outgoingLight * .06, uDk);\n#include <opaque_fragment>'); }; m.customProgramCacheKey = () => 'giant' + n + (D === DKH ? 'h' : '') + (m.vertexColors ? 'c' : ''); });
    return { N, eyes, ember: d.ember }; }
  // ---- the whole boy ----
  const src = SkeletonUtils.clone(loaded.ns_giant.scene), root = new THREE.Group(), inner = new THREE.Group(); inner.add(src); root.add(inner); parent.add(root); const A = make(src, DK), N = A.N; root.updateMatrixWorld(true);
  const faces = { sad: N.GFaceSad, oh: N.GFaceOh, laugh: N.GFaceLaugh }, H = N.GFaceSad;
  // the sad face carries hair, eyes and brows: move them to a neutral head node, so only the face itself is swapped
  const head = new THREE.Group(); head.position.copy(H.position); H.parent.add(head); head.updateMatrixWorld(true); for (const f of Object.values(faces)) head.attach(f); for (const c of [...H.children]) head.attach(c);
  const K = 1.9, HC = v3(0, 4.72, 0.05), at = (x, y, z) => v3(x * K, y * K, z * K).add(HC).sub(v3(0, 3.55, -0.05));
  const lidM = new THREE.MeshStandardMaterial({ color: '#5a9cec', roughness: 0.5, side: THREE.DoubleSide }), ink = new THREE.MeshStandardMaterial({ color: '#0c1a48', roughness: 0.6 });
  for (const m of [lidM, ink]) m.onBeforeCompile = sh => { sh.uniforms.uDk = DK; sh.uniforms.uDkC = dkCol; sh.fragmentShader = sh.fragmentShader.replace('void main() {', 'uniform float uDk; uniform vec3 uDkC;\nvoid main() {').replace('#include <opaque_fragment>', 'outgoingLight = mix(outgoingLight, uDkC + outgoingLight * .06, uDk);\n#include <opaque_fragment>'); };
  const lids = [1, -1].map(s => { const L = new THREE.Group(); L.position.copy(at(0.265 * s, 0.10, 0.47)); L.rotation.set(0, 0.20 * s, -0.24 * s); head.add(L); const mk = lo => { const o = new THREE.Mesh(new THREE.SphereGeometry(0.205 * K * 1.055, 40, 20, 0, PI * 2, 0, PI / 2), lidM); const e = new THREE.Mesh(new THREE.TorusGeometry(0.205 * K * 1.06, 0.028, 8, 40, PI), ink); e.rotation.set(PI / 2, 0, 0); o.add(e); L.add(o); return o; };
    const up = mk(), lo = mk(); const smile = new THREE.Mesh(new THREE.TorusGeometry(0.27, 0.045, 10, 30, PI * 0.86), ink); smile.position.set(0, -0.10, 0.205 * K * 1.02); smile.rotation.z = PI * 0.07; L.add(smile); return { up, lo, smile }; });
  // tears that keep running down the cheeks
  const tearM = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, uniforms: { t: T, o: { value: 0 } }, vertexShader: 'varying vec2 u; void main(){ u = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }', fragmentShader: 'varying vec2 u; uniform float t, o; float h(float n){ return fract(sin(n)*43758.5); } void main(){ float e = pow(sin(3.14159 * clamp(u.y, 0., 1.)), .6); float s = fract(u.x * 2.4 - t * .8); float a = (.45 + .55 * smoothstep(.0, .25, s) * (1. - smoothstep(.5, 1., s))) * smoothstep(0., .05, u.x) * (1. - smoothstep(.82, 1., u.x)); gl_FragColor = vec4(mix(vec3(.12,.50,.95), vec3(.55,.88,1.), pow(e, 4.) * .6 * s) * .62, a * o * (.35 + .6 * e)); }' });
  const tears = [1, -1].flatMap(s => [[0.20, 0], [0.33, 1]].map(([x, k]) => { const c = new THREE.CatmullRomCurve3([[x, -0.075, 0.655 - 0.02 * k], [x + 0.03 + 0.05 * k, -0.16, 0.665 - 0.03 * k], [x + 0.05 + 0.06 * k, -0.28, 0.63 - 0.07 * k], [x + 0.04 + 0.05 * k, -0.42, 0.56 - 0.07 * k], [x + 0.03 + 0.04 * k, -0.60, 0.46 - 0.05 * k]].map(q => at(q[0] * s, q[1], q[2]))); const o = new THREE.Mesh(new THREE.TubeGeometry(c, 40, 0.055, 8), tearM); o.renderOrder = 3; head.add(o); return o; }));
  // ---- the hand on its own ----
  const hs = SkeletonUtils.clone(loaded.ns_giant.scene), B = make(hs, DKH), HG = new THREE.Group(); hs.updateMatrixWorld(true); { const f = B.N.GForeR, w = v3(-1.60, 0.40, 0.06); HG.attach(f); f.position.sub(w); } parent.add(HG);
  const rest = {}, e = new THREE.Euler(), q = new THREE.Quaternion(); const set = (M, n, x, y = 0, z = 0) => { const o = M[n]; if (o) o.quaternion.setFromEuler(e.set(x, y, z, 'YXZ')); };
  const curlUp = (M, s, c, t, wob = 0) => { for (let k = 0; k < 4; k++) { const w = wob * Math.sin(t * 2.6 + k * 0.7); set(M, `GF${s}${k}A`, -c * 1.35 + w, 0, (k - 1.5) * 0.09 * (1 - c)); set(M, `GF${s}${k}B`, -c * 1.55 + w * 0.6); } const z = s === 'L' ? 1 : -1; set(M, `GF${s}4A`, -c * 0.75 + wob * Math.sin(t * 2.2), 0.4 * c * z, -0.50 * c * z); set(M, `GF${s}4B`, -c * 0.9, 0, -0.3 * c * z); };
  function pose(o, t) {
    const P = full(o.pose || GPOSE.stand), s = o.s || 26, br = Math.sin(t * 1.5) * 0.018, so = (o.sob || 0) * Math.max(0, Math.sin(t * 5.5)) ** 3, sh = (o.shake || 0) * Math.sin(t * 23);
    root.position.set(...o.p); root.rotation.set(0, o.ry || 0, 0); root.scale.setScalar(s); inner.position.set(0, P.y + so * 0.10 + Math.abs(sh) * 0.10, 0);
    set(N, 'GTorso', P.torso[0] + br - so * 0.05 + sh * 0.05, P.torso[1], P.torso[2] + sh * 0.02); const L = o.look || [0, 0]; head.quaternion.setFromEuler(e.set(P.head[0] - L[1] - br + so * 0.05 + sh * 0.06, P.head[1] + L[0], P.head[2] + (o.roll || 0), 'YXZ'));
    for (const [n, k] of [['L', 1], ['R', -1]]) { const a = P['arm' + n], f = P['fore' + n], h = P['hand' + n]; set(N, 'GThigh' + n, P.thigh[0], 0, P.thigh[1] * k); set(N, 'GShin' + n, P.shin); set(N, 'GArm' + n, a[0] + so * 0.03, 0, a[1] * k); set(N, 'GFore' + n, f[0], 0, f[1] * k); set(N, 'GHand' + n, h[0], 0, (h[1] || 0) * k); const c = Array.isArray(o.curl) ? o.curl[n === 'L' ? 0 : 1] : o.curl ?? 0.35; curlUp(N, n, c, t, 0.03); }
    const F = o.face || 'sad'; for (const [k, f] of Object.entries(faces)) f.visible = k === F; const lid = F === 'laugh' ? 1 : clamp01(Math.max(o.lid ?? 0.16, t % 4.2 < 0.2 && !o.stare ? 1 : 0));
    lids.forEach(l => { l.up.rotation.x = lerp(-0.70, 0.95, lid); l.lo.rotation.x = PI + lerp(0.62, -0.62, F === 'laugh' ? 1 : lid * 0.25); l.smile.visible = F === 'laugh'; if (F === 'laugh') { l.up.rotation.x = 0; l.lo.rotation.x = PI; } l.up.children[0].visible = l.lo.children[0].visible = F !== 'laugh'; }); for (const n of ['GEyeL', 'GEyeR']) if (N[n]) N[n].visible = F !== 'laugh';
    const bw = o.brow ?? (F === 'sad' ? 0.45 : F === 'oh' ? 0.25 : -0.05); for (const [n, k] of [['L', 1], ['R', -1]]) { const b = N['GBrow' + n]; b.rotation.set(0, 0, -bw * k); b.position.y = b.userData.y0 ??= b.position.y; b.position.y = b.userData.y0 + (F === 'oh' ? 0.10 : F === 'laugh' ? 0.10 : 0.0); }
    tearM.uniforms.o.value = o.tears ?? 0; tears.forEach(x => { x.visible = (o.tears ?? 0) > 0.01; }); DK.value = o.dark || 0; A.eyes.forEach(m => { m.emissiveIntensity = o.eye ?? 0.30; }); A.ember.value = o.freckle ?? 1.5; }
  // where the boy stands on a palm: a little in front of its middle. side 'L' / 'R' / 'hand'
  const palm = (side = 'R', off = [0, -0.55, 0.30]) => { const o = side === 'hand' ? B.N.GHandR : N['GHand' + side]; o.updateWorldMatrix(true, false); return o.localToWorld(v3(...off)); };
  const headAt = (off = [0, 0, 0]) => { head.updateWorldMatrix(true, false); return head.localToWorld(at(...off)); };
  function update(t, S) { T.value = t; const g = S.gi; root.visible = !!g; if (g) { pose(g, t); if (g.headAt) { root.updateMatrixWorld(true); root.position.add(v3(...g.headAt).sub(headAt())); } }
    const h = S.hand; HG.visible = !!h; if (h) { HG.position.set(...h.p); HG.rotation.set(...(h.r || [0, 0, 0]), 'YXZ'); HG.scale.setScalar(h.s || 26); set(B.N, 'GHandR', h.wr ? h.wr[0] : 0, 0, h.wr ? h.wr[1] : 0); curlUp(B.N, 'R', h.curl ?? 0.2, t, h.wob ?? 0.05); DKH.value = h.dark || 0; B.ember.value = 1.8; } root.updateMatrixWorld(true); HG.updateMatrixWorld(true); }
  return { root, HG, update, palm, headAt, N };
}
