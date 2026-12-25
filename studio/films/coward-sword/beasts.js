// The giant, the troll and the three-headed wolf. Every pose is set from scratch each frame.
//   S.gi / S.tr = { p, ry, s, pose, headAt, look: [yaw, pitch], jaw 0..1, smile 0..1, lid 0..1, happy 0..1, brow (+ worried, - angry), twitch, curl: [L, R] or a number, dark 0..1, shake, bell }
//   S.wolf = { p, ry, s, walk, jaw: [a, b, c], look: [a, b, c], sit 0..1 }
//   the bell between the giant's teeth: S.gi.bell = 0..1 how far it has come loose
import * as THREE from 'three';
import * as SkeletonUtils from 'three/addons/utils/SkeletonUtils.js';
import { dressBeast } from './beast.js';
import { lerp, clamp01, v3, rnd, ss } from './util.js';
import { GPOSE, full } from './poses.js';
const PI = Math.PI;

function eyeTex(iris) {                                                       // a kind, tired, very old eye
  const c = document.createElement('canvas'); c.width = c.height = 1024; const g = c.getContext('2d'), m = 512, r = rnd(5), R = 215, P = 98;
  const w = g.createRadialGradient(m, m, 180, m, m, 470); w.addColorStop(0, '#fffaf0'); w.addColorStop(0.6, '#f4dcc0'); w.addColorStop(1, '#c87858'); g.fillStyle = w; g.fillRect(0, 0, 1024, 1024); g.lineCap = 'round';
  for (let i = 0; i < 46; i++) { let a = r() * 7, q = 500; g.strokeStyle = `rgba(200,70,50,${0.18 + 0.3 * r()})`; g.lineWidth = 2 + 3 * r(); g.beginPath(); g.moveTo(m + Math.cos(a) * q, m + Math.sin(a) * q); while (q > R + 40 + 120 * r()) { q -= 16; a += (r() - 0.5) * 0.14; g.lineTo(m + Math.cos(a) * q, m + Math.sin(a) * q); } g.stroke(); }
  const q = g.createRadialGradient(m, m + 70, 20, m, m, R); iris.forEach((k, i) => q.addColorStop([0, 0.55, 1][i], k)); g.fillStyle = q; g.beginPath(); g.arc(m, m, R, 0, 7); g.fill();
  for (let i = 0; i < 190; i++) { const a = i / 190 * 6.283; g.strokeStyle = i % 2 ? 'rgba(255,230,150,0.35)' : 'rgba(50,20,0,0.35)'; g.lineWidth = 3; g.beginPath(); g.moveTo(m + Math.cos(a) * (P + 6), m + Math.sin(a) * (P + 6)); g.lineTo(m + Math.cos(a + 0.03) * R * (0.78 + 0.18 * r()), m + Math.sin(a + 0.03) * R * (0.78 + 0.18 * r())); g.stroke(); }
  g.strokeStyle = 'rgba(40,16,4,0.95)'; g.lineWidth = 16; g.beginPath(); g.arc(m, m, R, 0, 7); g.stroke(); g.fillStyle = '#0a0604'; g.beginPath(); g.arc(m, m, P, 0, 7); g.fill();
  g.fillStyle = '#fff'; g.beginPath(); g.ellipse(m - 66, m - 74, 46, 54, 0.4, 0, 7); g.fill(); g.fillStyle = 'rgba(255,255,255,0.8)'; g.beginPath(); g.arc(m + 70, m + 64, 22, 0, 7); g.fill();
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.flipY = false; t.anisotropy = 8; return t; }

const K = 1.9, NK = v3(0, 3.70, 0.02), at = (x, y, z) => v3(x * K, y * K + 4.72, z * K + 0.18).sub(NK);          // a point of the head: side, up, forward -> head space
const PIV = v3(0, -0.16 * K + 4.72, -0.05 * K + 0.18);

export function buildBeasts({ parent, loaded, bell }) {
  const dkCol = { value: new THREE.Color('#2a4a50') };
  function make(name, iris, lidCol) {
    const src = SkeletonUtils.clone(loaded[name].scene), root = new THREE.Group(), inner = new THREE.Group(); inner.add(src); root.add(inner); parent.add(root); dressBeast(src, { ember: 0 }); const N = {}, D = { value: 0 }, tex = eyeTex(iris), eyes = [];
    src.traverse(o => { o.name && (N[o.name] = o); if (!o.isMesh) return; o.frustumCulled = false; const m = o.material, n = m.name;
      if (n.startsWith('eye')) { Object.assign(m, { map: tex, emissiveMap: tex, roughness: 0.03, clearcoat: 1 }); m.emissive.set('#fff'); m.emissiveIntensity = 0.12; eyes.push(m); return; }
      if (n === 'beast_cloth') { m.roughness = 0.95; m.clearcoat = 0; } else if (n === 'beast_hide') { m.roughness = 0.62; m.clearcoat = 0.12; } else if (n === 'hair_giant') { m.roughness = 0.5; m.clearcoat = 0.25; } else if (n === 'beast_weed') m.roughness = 0.8;
      const prev = m.onBeforeCompile; m.onBeforeCompile = sh => { prev?.(sh); sh.uniforms.uDk = D; sh.uniforms.uDkC = dkCol; sh.fragmentShader = sh.fragmentShader.replace('void main() {', 'uniform float uDk; uniform vec3 uDkC;\nvoid main() {').replace('#include <opaque_fragment>', 'outgoingLight = mix(outgoingLight, uDkC + outgoingLight * .10, uDk);\n#include <opaque_fragment>'); }; m.customProgramCacheKey = () => name + n + (m.vertexColors ? 'c' : ''); });
    root.updateMatrixWorld(true);
    // the smile: the corners of the mouth travel up and out (a morph target, computed in head space)
    const morphs = []; for (const n of ['GHead', 'GJaw', 'GTeethU', 'GTeethUG', 'GTeethL', 'GTeethLG', 'GTusk']) { const o = N[n]; if (!o) continue; const org = n === 'GHead' || n.startsWith('GTeethU') ? NK : PIV, p = o.geometry.attributes.position, d = new Float32Array(p.count * 3);
      for (let i = 0; i < p.count; i++) { const x = (p.getX(i) + org.x) / K, y = (p.getY(i) + org.y - 4.72) / K, z = (p.getZ(i) + org.z - 0.18) / K, ax = Math.abs(x), g = Math.exp(-(((y + 0.21) / 0.20) ** 2)) * ss(-0.05, 0.25, z), k = ss(0.10, 0.50, ax) * g; d.set([Math.sign(x) * 0.030 * k * K, 0.150 * k * K, -0.01 * k * K], i * 3); }
      o.geometry = o.geometry.clone(); o.geometry.morphAttributes.position = [new THREE.BufferAttribute(d, 3)]; o.geometry.morphTargetsRelative = true; o.updateMorphTargets(); morphs.push(o); }
    const head = N.GHead, lidM = new THREE.MeshStandardMaterial({ color: lidCol, roughness: 0.65, side: THREE.DoubleSide }), ink = new THREE.MeshStandardMaterial({ color: '#2a1008', roughness: 0.7 }); lidM.onBeforeCompile = ink.onBeforeCompile = sh => { sh.uniforms.uDk = D; sh.uniforms.uDkC = dkCol; sh.fragmentShader = sh.fragmentShader.replace('void main() {', 'uniform float uDk; uniform vec3 uDkC;\nvoid main() {').replace('#include <opaque_fragment>', 'outgoingLight = mix(outgoingLight, uDkC + outgoingLight * .10, uDk);\n#include <opaque_fragment>'); };
    const lids = [1, -1].map(s => { const L = new THREE.Group(); L.position.copy(at(0.255 * s, 0.17, 0.50)); L.rotation.set(0, 0.12 * s, -0.10 * s); head.add(L); const mk = () => { const o = new THREE.Mesh(new THREE.SphereGeometry(0.145 * K * 1.13, 36, 18, 0, PI * 2, 0, PI / 2), lidM), e = new THREE.Mesh(new THREE.TorusGeometry(0.145 * K * 1.135, 0.022, 8, 36, PI), ink); e.rotation.set(PI / 2, 0, 0); o.add(e); L.add(o); return o; }; return { up: mk(), lo: mk() }; });
    const base = {}; for (const n of ['GBrowL', 'GBrowR', 'GNose', 'GMouL', 'GMouR']) if (N[n]) base[n] = N[n].position.clone();
    return { root, inner, N, D, morphs, lids, base, eyes, head };
  }
  const A = { gi: make('cs_giant', ['#ffd070', '#c87a2a', '#5a2c10'], '#c88460'), tr: make('cs_troll', ['#fff08a', '#e8b830', '#7a5a10'], '#6a8a4e') };
  A.gi.head.add(bell); bell.scale.setScalar(1 / 16);                                                               // the town bell, stuck between two teeth
  const e = new THREE.Euler(), set = (M, n, x, y = 0, z = 0) => { const o = M[n]; if (o) o.quaternion.setFromEuler(e.set(x, y, z, 'YXZ')); };
  const curlUp = (N, s, c, t, wob = 0, pt = false) => { for (let k = 0; k < 4; k++) { const w = wob * Math.sin(t * 2.6 + k * 0.7), cc = pt && k === (s === 'R' ? 2 : 1) ? 0.02 : c; set(N, `GF${s}${k}A`, -cc * 1.35 + w, 0, (k - 1.5) * 0.09 * (1 - cc)); set(N, `GF${s}${k}B`, -cc * 1.55 + w * 0.6); } const z = s === 'L' ? 1 : -1; set(N, `GF${s}4A`, -c * 0.75 + wob * Math.sin(t * 2.2), 0.4 * c * z, -0.50 * c * z); set(N, `GF${s}4B`, -c * 0.9, 0, -0.3 * c * z); };
  function pose(B, o, t, dflt) { const { root, inner, N, D, base } = B, P = full(o.pose || GPOSE.stand), s = o.s || dflt, br = Math.sin(t * 1.4) * 0.016, sh = (o.shake || 0) * Math.sin(t * 31), stp = o.walk ? Math.sin(o.walk) : 0, ju = clamp01(o.jaw || 0) * 0.62, sm = o.smile || 0;
    root.position.set(...o.p || [0, 0, 0]); root.rotation.set(0, o.ry || 0, 0); root.scale.setScalar(s); inner.position.set(0, P.y + (o.walk ? 0.10 * Math.abs(Math.cos(o.walk)) : 0), 0);
    set(N, 'GTorso', P.torso[0] + br, P.torso[1] + 0.08 * stp, P.torso[2] + 0.04 * stp); const L = o.look || [0, 0]; set(N, 'GHead', P.head[0] - L[1] - br + sh * 0.03, P.head[1] + L[0], P.head[2] + (o.roll || 0) + sh * 0.03);
    for (const [n, k] of [['L', 1], ['R', -1]]) { const a = P['arm' + n], f = P['fore' + n], h = P['hand' + n], th = P['thigh' + n], w = stp * k; set(N, 'GThigh' + n, th[0] - 0.55 * w, 0, th[1] * k); set(N, 'GShin' + n, P['shin' + n] + (o.walk ? 0.5 * Math.max(0, -Math.cos(o.walk) * k) : 0)); set(N, 'GFoot' + n, P['foot' + n] - P.torso[0] * 0); set(N, 'GArm' + n, a[0] + 0.35 * w, 0, a[1] * k); set(N, 'GFore' + n, f[0], 0, f[1] * k); set(N, 'GHand' + n, h[0], (h[2] || 0) * k, (h[1] || 0) * k); curlUp(N, n, Array.isArray(o.curl) ? o.curl[n === 'L' ? 0 : 1] : o.curl ?? 0.35, t, 0.03, o.pointing && n === 'R'); }
    if (P.torso[0]) for (const n of ['L', 'R']) N['GThigh' + n].quaternion.premultiply(new THREE.Quaternion().setFromAxisAngle(v3(1, 0, 0), -P.torso[0]));          // the torso leans, the legs stay
    N.GJaw.rotation.set(ju, 0, 0); if (N.GBeard) N.GBeard.rotation.set(-ju * 0.80 + 0.03 * Math.sin(t * 1.7) - (P.head[0] - L[1]) * 0.45 + (o.beard || 0), 0, 0.03 * Math.sin(t * 1.3)); if (N.GTongue) N.GTongue.position.z = -PIV.z * 0 + (N.GTongue.userData.z0 ??= N.GTongue.position.z);
    B.morphs.forEach(m => { m.morphTargetInfluences[0] = sm; });
    for (const [n, k] of [['L', 1], ['R', -1]]) { const b = N['GBrow' + n], w = o.brow ?? 0; b.position.copy(base['GBrow' + n]); b.position.y += 0.05 * w + (o.up || 0) * 0.12; b.rotation.set(0, 0, -0.42 * w * k); const u = N['GMou' + n]; if (u) { u.position.copy(base['GMou' + n]); u.position.y += 0.05 * sm; u.rotation.set(0, 0, (0.38 * sm - 0.10) * k); } }
    const tw = (o.twitch || 0) * Math.sin(t * 38); N.GNose.position.copy(base.GNose); N.GNose.rotation.set(-0.16 * (o.twitch || 0) + 0.05 * tw, 0, 0.16 * tw); N.GNose.scale.set(1 + 0.10 * (o.twitch || 0) + 0.05 * tw, 1, 1);
    const hp = o.happy ?? sm * 0.6, lid = clamp01(Math.max(o.lid ?? 0.15, t % 4.2 < 0.17 && !o.stare ? 1 : 0)); B.lids.forEach(l => { l.up.rotation.x = lerp(-0.75, 0.95, lid) + hp * 0.10; l.lo.rotation.x = PI + lerp(0.66, -0.40, Math.max(lid * 0.3, hp * 0.75)); }); D.value = o.dark || 0;
    if (o.footAt) { root.updateMatrixWorld(true); const f = N['GFoot' + (o.foot || 'R')].localToWorld(v3(0, 0, 0)); root.position.add(v3(...o.footAt).sub(f)); }
    if (o.headAt) { root.updateMatrixWorld(true); root.position.add(v3(...o.headAt).sub(B.head.localToWorld(at(0, 0, 0)))); }
  }
  // ---- the wolf with three heads ----
  const W = new THREE.Group(); parent.add(W); const wm = SkeletonUtils.clone(loaded.wolf.scene), wi = new THREE.Group(); wi.add(wm); W.add(wi); dressBeast(wm, { eye: '#ffb030', ember: 0 }); const wn = {}; wm.traverse(o => { if (o.name) wn[o.name] = o; if (o.isMesh) { o.frustumCulled = false; const n = o.material.name; if (n.startsWith('metal')) Object.assign(o.material, { metalness: 0, roughness: 0.3, vertexColors: false, color: new THREE.Color('#fff2d0') }); else if (n.startsWith('eye')) o.material.emissiveIntensity = 0.7; else if (o.material.vertexColors) { o.material.color.set('#ffffff').multiplyScalar(2.6); o.material.roughness = 0.85; o.material.clearcoat = 0; } } });
  const heads = [0, 1, 2].map(i => { const h = i ? wn.Head.clone(true) : wn.Head; if (i) wn.Head.parent.add(h); const jaw = h.getObjectByName('Jaw'); const s = [0, 1, -1][i]; return { h, jaw, p: wn.Head.position.clone().add(v3(0.86 * s, i ? -0.22 : 0.22, i ? -0.30 : 0.12)), yaw: 0.42 * s, s }; }), wr = {}; for (const n of ['LegFL', 'LegFR', 'LegBL', 'LegBR', 'Tail1', 'Body']) wr[n] = wn[n]?.position.clone();
  // two extra necks, so that the side heads grow out of the shoulders
  { const mt = wn.Body.material; for (const s of [1, -1]) { const g = new THREE.CapsuleGeometry(0.50, 1.3, 8, 20); const n = g.attributes.position.count, C = new Float32Array(n * 3).fill(0).map((_, i) => [0.16, 0.18, 0.21][i % 3]); g.setAttribute('color', new THREE.BufferAttribute(C, 3)); const m = mt.clone(); m.color.set('#ffffff').multiplyScalar(2.6); const o = new THREE.Mesh(g, m); o.castShadow = true; const b = wn.Body.position; o.position.set(0.55 * s, 2.75 - b.y, 1.15 - b.z); o.rotation.set(0.85, 0, -0.42 * s); wn.Body.add(o); } }
  function wolf(o, t) { W.position.set(...o.p); W.rotation.set(0, o.ry || 0, 0); W.scale.setScalar(o.s || 2.4); const w = o.walk ?? 0, k = o.walk === undefined ? 0 : 1, si = o.sit || 0; wi.position.y = k * 0.06 * Math.abs(Math.sin(w * 2)); wi.rotation.x = -0.35 * si; [['LegFL', 0], ['LegBR', 0.4], ['LegFR', PI], ['LegBL', PI + 0.4]].forEach(([n, p]) => { if (wn[n]) wn[n].rotation.x = 0.62 * k * Math.sin(w + p); }); if (wn.Tail1) wn.Tail1.rotation.set(0.2 * Math.sin(t * 2), 0.35 * Math.sin(t * (o.wag ?? 2.6)), 0);
    heads.forEach((h, i) => { h.h.position.copy(h.p); const l = o.look?.[i] || [0, 0]; h.h.rotation.set(-l[1] + 0.05 * Math.sin(t * 2.1 + i * 2), h.yaw + l[0] + 0.05 * Math.sin(t * 1.6 + i), (l[2] || 0) + 0.04 * Math.sin(t * 1.9 + i * 1.3), 'YXZ'); if (h.jaw) h.jaw.rotation.x = (o.jaw?.[i] ?? 0.1) * 0.9 + 0.03 * Math.sin(t * 7 + i); }); }

  function update(t, S) { for (const [k, B] of Object.entries(A)) { const o = S[k]; B.root.visible = !!o; if (o) pose(B, o, t, k === 'gi' ? 16 : 1.15); } W.visible = !!S.wolf; if (S.wolf) wolf(S.wolf, t);
    const b = S.gi?.bell; bell.visible = b !== undefined; if (b !== undefined) { bell.position.copy(at(0, -0.345, 0.655 + 0.10 * b)); bell.rotation.set(0.10 + 0.5 * b, 0, 0.16 * (1 - b) + 0.05 * Math.sin(t * 40) * (S.gi.rattle || 0)); }
    parent.updateMatrixWorld(true); }
  // a point of a beast in the world. part: 'head' | 'jaw' use head coordinates (side, up, forward); 'palmL' / 'palmR' = on the palm; 'beard' = u from 0 (chin) to 1 (tip)
  function anchor(part, off = [0, 0, 0], who = 'gi') { const B = A[who], N = B.N; B.root.updateMatrixWorld(true);
    if (part === 'head') return B.head.localToWorld(at(...off)); if (part === 'jaw') return N.GJaw.localToWorld(at(...off).add(NK).sub(PIV));
    if (part === 'beard') { const u = off[0], g = off[1] || 0, w = 0.50 * (1 - u ** 2.2) ** 0.7, dp = 0.26 * (1 - u * u) ** 0.6, f = 0.52 + 0.16 * Math.sin(u * 2.6) + dp * Math.sqrt(1 - g * g) + (off[2] || 0); return N.GBeard.localToWorld(at(g * w, -0.42 - 1.55 * u, f).add(NK).sub(v3(0, -0.42 * K + 4.72, 0.45 * K + 0.18))); }
    const o = N['GHand' + part.slice(-1)]; return o.localToWorld(v3(...off)); }
  return { A, W, update, anchor, bell };
}
