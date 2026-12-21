// Props and effects of "In This Town, Presents Open YOU": the living black box, name tags, ribbons (the Gift Maker's
// arms, wraps and tentacles), the scarf and its bow, wind-up keys, the cracking mask, the falling coat, sparkle bursts.
// Every effect is computed from the state S and t only.
import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { rnd, lerp, clamp01, ease } from './util.js';
import { canvasTex, wbox } from './world.js';
const PI = Math.PI;

export function buildFx({ scene, world, tm, glowTex }) {
  const G = new THREE.Group(); scene.add(G); const R = rnd(5), MAT = world.MAT;
  const mesh = (g, m, p = G, x = 0, y = 0, z = 0, cast = true) => { const o = new THREE.Mesh(g, m); o.position.set(x, y, z); o.castShadow = cast; o.receiveShadow = true; p.add(o); return o; };
  const spr = (c, s, p = G, o = 1) => { const sp = new THREE.Sprite(new THREE.SpriteMaterial({ map: glowTex, color: c, transparent: true, opacity: o, depthWrite: false, blending: THREE.AdditiveBlending, fog: false })); sp.scale.setScalar(s); p.add(sp); return sp; };
  const sph = (r, a = 16, b = 12) => new THREE.SphereGeometry(r, a, b);

  // ======================= name tags =======================
  const wob = (txt, seed) => canvasTex(512, 300, (g, w, h) => { const r = rnd(seed); g.clearRect(0, 0, w, h); g.fillStyle = '#f0dcae'; g.beginPath(); g.moveTo(70, 8); g.lineTo(w - 8, 8); g.lineTo(w - 8, h - 8); g.lineTo(70, h - 8); g.lineTo(8, h - 80); g.lineTo(8, 80); g.closePath(); g.fill();
    for (let k = 0; k < 500; k++) { g.fillStyle = `rgba(140,90,40,${r() * 0.12})`; g.fillRect(12 + r() * (w - 30), 12 + r() * (h - 30), 2 + r() * 10, 1.5); } g.strokeStyle = '#b07a3a'; g.lineWidth = 6; g.stroke(); g.fillStyle = '#4a2a14'; g.beginPath(); g.arc(46, h / 2, 17, 0, 7); g.fill(); g.strokeStyle = '#d8a83c'; g.lineWidth = 7; g.stroke();
    g.textAlign = 'center'; g.textBaseline = 'middle'; const n = txt.length, cs = ['#c8142c', '#1f5fae', '#1c7a44', '#8a2aa8'];                           // crayon letters, all different sizes
    txt.split('').forEach((ch, k) => { g.save(); const x = 76 + (k + 0.5) * (w - 110) / n; g.translate(x, h * 0.46 + (r() - 0.5) * 46); g.rotate((r() - 0.5) * 0.55); g.scale(1, 0.9 + r() * 0.4); g.font = `800 ${Math.min(170, 560 / n) * (0.85 + r() * 0.3)}px "Comic Sans MS", Poppins, sans-serif`; g.strokeStyle = g.fillStyle = cs[(k + seed) % 4]; g.lineWidth = 6; for (let j = 0; j < 4; j++) { g.globalAlpha = 0.55; g.strokeText(ch, (r() - 0.5) * 7, (r() - 0.5) * 7); } g.globalAlpha = 0.85; g.fillText(ch, 0, 0); g.restore(); });
    g.strokeStyle = '#c8142c'; g.lineWidth = 6; g.globalAlpha = 0.8; g.beginPath(); for (let k = 0; k <= 20; k++) g.lineTo(90 + k * 18, h * 0.84 + Math.sin(k * 1.5) * 7 + (r() - 0.5) * 5); g.stroke(); g.globalAlpha = 1; });
  const tagM = {}; const tagFor = n => tagM[n] || (tagM[n] = new THREE.MeshStandardMaterial({ map: wob(n, n.length + n.charCodeAt(0)), roughness: 0.8, side: THREE.DoubleSide, alphaTest: 0.5 }));
  ['YOU', 'MILO', 'NOEL', 'BAKER', 'MR POST', 'MISS JO'].forEach(tagFor);
  const tagG = new THREE.PlaneGeometry(1.7, 1.0);

  // ======================= the black box: a lid that is a jaw, teeth, a ribbon tongue =======================
  const boxT = canvasTex(256, 256, (g, w) => { g.fillStyle = '#1e162c'; g.fillRect(0, 0, w, w); g.strokeStyle = '#5a3f8c'; g.lineWidth = 6; for (let y = 0; y < 5; y++) for (let x = 0; x < 5; x++) { g.beginPath(); for (let k = 0; k < 14; k++) { const a = k * 0.8, r = 2 + k * 1.4; g.lineTo(x * 51 + 26 + Math.cos(a) * r, y * 51 + 26 + Math.sin(a) * r); } g.stroke(); } });
  boxT.wrapS = boxT.wrapT = THREE.RepeatWrapping; boxT.repeat.set(0.62, 0.62);
  const blk = new THREE.MeshStandardMaterial({ map: boxT, roughness: 0.38, metalness: 0.1 }), gumT = canvasTex(512, 512, (g, w) => { const q = g.createRadialGradient(256, 256, 20, 256, 256, 360); q.addColorStop(0, '#3a0418'); q.addColorStop(0.5, '#a01448'); q.addColorStop(1, '#e8487a'); g.fillStyle = q; g.fillRect(0, 0, w, w); for (let k = 0; k < 11; k++) { const y = 20 + k * 46; g.lineWidth = 15; g.strokeStyle = 'rgba(60,0,24,0.55)'; g.beginPath(); g.moveTo(0, y); g.quadraticCurveTo(256, y + 44, w, y); g.stroke(); g.lineWidth = 6; g.strokeStyle = 'rgba(255,150,180,0.6)'; g.beginPath(); g.moveTo(0, y + 14); g.quadraticCurveTo(256, y + 58, w, y + 14); g.stroke(); } g.strokeStyle = 'rgba(120,0,40,0.7)'; g.lineWidth = 12; g.beginPath(); g.moveTo(256, 0); g.lineTo(256, w); g.stroke(); }),
    inner = new THREE.MeshStandardMaterial({ map: gumT, emissiveMap: gumT, emissive: '#ff5090', emissiveIntensity: 0.35, roughness: 0.35, side: THREE.DoubleSide });
  const satin = new THREE.MeshStandardMaterial({ color: '#d0122e', roughness: 0.26, metalness: 0.1, side: THREE.DoubleSide }), ivory = new THREE.MeshStandardMaterial({ color: '#f4e6c0', roughness: 0.3 });
  function bowMesh(p, s = 1, m = satin) { const g = new THREE.Group(); p.add(g); for (const e of [-1, 1]) { const l = mesh(new THREE.TorusGeometry(0.5, 0.2, 10, 22), m, g, e * 0.55, 0.2, 0); l.scale.set(1.15, 0.7, 1.7); l.rotation.set(0.15, 0, e * 0.35); const q = mesh(new THREE.BoxGeometry(0.42, 1.25, 0.06), m, g, e * 0.5, -0.5, 0.12); q.rotation.z = e * 0.42; } mesh(sph(0.27), m, g, 0, 0.1, 0.1).scale.set(1, 1.1, 1.3); g.scale.setScalar(s); return g; }
  function blackBox() {
    const g = new THREE.Group(), W = 4, H = 3.1, body = new THREE.Group(); g.add(body);
    for (const [w, h, d, x, y, z] of [[W, 0.16, W, 0, 0.08, 0], [W, H, 0.16, 0, H / 2, W / 2 - 0.08], [W, H, 0.16, 0, H / 2, -W / 2 + 0.08], [0.16, H, W, W / 2 - 0.08, H / 2, 0], [0.16, H, W, -W / 2 + 0.08, H / 2, 0]]) mesh(wbox(w, h, d), blk, body, x, y, z);
    for (const [w, h, d, x, y, z] of [[W - 0.34, 0.04, W - 0.34, 0, 0.2, 0], [W - 0.34, H - 0.2, 0.04, 0, H / 2, W / 2 - 0.19], [W - 0.34, H - 0.2, 0.04, 0, H / 2, -W / 2 + 0.19], [0.04, H - 0.2, W - 0.34, W / 2 - 0.19, H / 2, 0], [0.04, H - 0.2, W - 0.34, -W / 2 + 0.19, H / 2, 0]]) mesh(new THREE.BoxGeometry(w, h, d), inner, body, x, y, z, false);
    for (const a of [0, PI / 2]) { const s = mesh(new THREE.BoxGeometry(0.62, H, W + 0.05), satin, body, 0, H / 2, 0); s.rotation.y = a; s.scale.z = 1.002; const f = s; f.visible = true; f.geometry = mergeGeometries([new THREE.BoxGeometry(0.62, H, 0.05).translate(0, 0, W / 2 + 0.01), new THREE.BoxGeometry(0.62, H, 0.05).translate(0, 0, -W / 2 - 0.01)]); }
    const lid = new THREE.Group(); lid.position.set(0, H, -W / 2); g.add(lid); const L = W + 0.36;
    mesh(wbox(L, 0.2, L), blk, lid, 0, 0.62, W / 2); for (const [w, d, x, z] of [[L, 0.16, 0, W / 2 + L / 2 - 0.08], [L, 0.16, 0, W / 2 - L / 2 + 0.08], [0.16, L, L / 2 - 0.08, W / 2], [0.16, L, -L / 2 + 0.08, W / 2]]) mesh(wbox(w, 0.75, d), blk, lid, x, 0.3, z);
    mesh(new THREE.BoxGeometry(L - 0.3, 0.05, L - 0.3), inner, lid, 0, 0.5, W / 2, false); mesh(new THREE.BoxGeometry(0.64, 0.05, L + 0.04), satin, lid, 0, 0.74, W / 2); mesh(new THREE.BoxGeometry(L + 0.04, 0.05, 0.64), satin, lid, 0, 0.74, W / 2); for (const e of [-1, 1]) mesh(new THREE.BoxGeometry(0.64, 0.78, 0.05), satin, lid, 0, 0.32, W / 2 + e * (L / 2 + 0.01));
    const bow = bowMesh(lid, 1.35); bow.position.set(0, 1.0, W / 2); bow.rotation.x = -0.5;
    // teeth on both rims: curved, uneven fangs with darker roots
    const teethT = new THREE.Group(), teethB = new THREE.Group(); lid.add(teethT); body.add(teethB); teethB.position.y = H; const r = rnd(8);
    const fang = (p, x, z, up, s) => { const h = (0.62 + r() * 0.5) * s; const c = new THREE.ConeGeometry(0.2 * s, h, 9, 3); const q = c.attributes.position; for (let i = 0; i < q.count; i++) { const u = q.getY(i) / h + 0.5; q.setZ(i, q.getZ(i) + u * u * 0.18); } c.computeVertexNormals(); const m = mesh(c, ivory, p, x, (up ? 1 : -1) * h * 0.42, z); if (!up) m.rotation.x = PI; mesh(sph(0.19 * s, 8, 6), inner, p, x, 0, z, false); };
    for (let k = 0; k < 7; k++) { const x = -1.65 + k * 0.55; fang(teethB, x, W / 2 - 0.25, true, k === 1 || k === 5 ? 1.35 : 0.9); fang(teethT, x + (k < 6 ? 0.27 : -0.05), W - 0.2, false, k === 0 || k === 5 ? 1.4 : 0.95); }
    for (const e of [-1, 1]) for (let k = 0; k < 5; k++) { fang(teethB, e * (W / 2 - 0.25), 1.15 - k * 0.6, true, 0.85); fang(teethT, e * (W / 2 - 0.12), W - 0.85 - k * 0.6, false, 0.9); }
    const eyes = [-1, 1].map(e => { const q = new THREE.Group(); lid.add(q); q.position.set(e * 0.95, 0.42, W + 0.24); const y = mesh(sph(0.36, 20, 14), new THREE.MeshStandardMaterial({ color: '#ffd040', emissive: '#ff9010', emissiveIntensity: 1.6, roughness: 0.2 }), q, 0, 0, 0, false); y.scale.set(1.15, 0.8, 0.45); mesh(sph(0.2, 12, 8), MAT.black, q, 0, 0, 0.1, false).scale.set(0.32, 1.25, 0.5); const b = mesh(new THREE.BoxGeometry(1.0, 0.2, 0.3), blk, q, 0, 0.3, 0.06); b.rotation.z = e * 0.38; return q; });
    const tag = mesh(tagG, tagFor('YOU'), g, 1.35, 1.55, W / 2 + 0.16); const glow = spr('#ff40a0', 5, g, 0); glow.position.set(0, H, 0); const light = new THREE.PointLight('#ff50a0', 0, 16, 1.6); light.position.set(0, H + 0.4, -0.6); g.add(light);
    g.userData = { body, lid, teethT, teethB, eyes, tag, glow, light, bow }; G.add(g); g.visible = false; return g; }
  const box = blackBox();
  function poseBox(g, b, t) { const u = g.userData; g.visible = !!b; if (!b) { u.light.intensity = 0; return; }
    const f = clamp01(b.fold ?? 0), s = b.scale ?? 1; const st = (a, c) => ease.back(clamp01((f - a) / (c - a))); g.position.set(...b.p); g.rotation.set(b.rx ?? 0, b.ry ?? 0, b.rz ?? 0); g.scale.set(s * lerp(1, 0.34, st(0.3, 0.62)), s * lerp(1, 0.4, st(0, 0.32)), s * lerp(1, 0.34, st(0.62, 0.95)));
    const op = b.open ?? 0; u.lid.rotation.x = -op * 1.2; const tk = clamp01((b.teeth ?? op * 3)); u.teethT.scale.setScalar(1); u.teethB.scale.setScalar(1); u.teethT.scale.y = Math.max(0.001, tk); u.teethB.scale.y = Math.max(0.001, tk); u.teethT.visible = u.teethB.visible = tk > 0.02;
    u.eyes.forEach(e => { e.visible = (b.eyes ?? 0) > 0.02; e.scale.set(1, Math.max(0.05, b.eyes ?? 0), 1); }); u.tag.visible = b.tag !== null; if (b.tag !== null) u.tag.material = tagFor(b.tag || 'YOU'); u.tag.rotation.z = Math.sin(t * 2.4) * 0.09 + 0.08; u.glow.material.opacity = op * 0.22 * (b.glow ?? 1); u.light.intensity = clamp01(op) * 14 * (b.glow ?? 1); u.glow.material.color.set(b.gcol || '#ff40a0'); u.light.color.set(b.gcol || '#ff50a0'); u.bow.visible = !(b.nobow); }

  // a big free tag for close-ups (S.tag), and the crayon drawing it
  const bigTag = mesh(new THREE.PlaneGeometry(5.1, 3), tagFor('MILO'), G); bigTag.visible = false; const cordM = MAT.gold; const cord = mesh(new THREE.TorusGeometry(0.42, 0.05, 6, 20, 4.6), cordM, bigTag, -2.35, 0.28, 0);

  // ======================= ribbons =======================
  const ribT = canvasTex(64, 16, (g, w, h) => { g.fillStyle = '#d0122e'; g.fillRect(0, 0, w, h); g.fillStyle = '#ffd070'; g.fillRect(5, 0, 5, h); g.fillRect(w - 10, 0, 5, h); g.fillStyle = 'rgba(255,255,255,0.12)'; g.fillRect(26, 0, 12, h); });
  const ribM = new THREE.MeshStandardMaterial({ map: ribT, roughness: 0.24, metalness: 0.12, side: THREE.DoubleSide, emissive: '#5a0010', emissiveIntensity: 0.35 });
  const NR = 30, NS = 64, ribs = Array.from({ length: NR }, () => { const g = new THREE.BufferGeometry(), uv = new Float32Array(NS * 4), ix = []; for (let k = 0; k < NS; k++) { uv.set([0, k * 0.3, 1, k * 0.3], k * 4); if (k < NS - 1) ix.push(k * 2, k * 2 + 1, k * 2 + 2, k * 2 + 1, k * 2 + 3, k * 2 + 2); }
    g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(NS * 6), 3)); g.setAttribute('normal', new THREE.BufferAttribute(new Float32Array(NS * 6), 3)); g.setAttribute('uv', new THREE.BufferAttribute(uv, 2)); g.setIndex(ix); const o = new THREE.Mesh(g, ribM); o.castShadow = true; o.receiveShadow = true; o.frustumCulled = false; G.add(o); return o; });
  const T = new THREE.Vector3(), Bn = new THREE.Vector3(), Nn = new THREE.Vector3(), up = new THREE.Vector3(0, 1, 0), P0 = new THREE.Vector3();
  // S.ribs = [{ pts: [[x,y,z]..], w, k (0..1 drawn length), twist, flat: [x,y,z] (width axis) }]
  function drawRib(o, r) { o.visible = !!r && (r.k ?? 1) > 0.01; if (!o.visible) return; const c = new THREE.CatmullRomCurve3(r.pts.map(p => new THREE.Vector3(...p)), false, 'centripetal'); const p = o.geometry.attributes.position, n = o.geometry.attributes.normal, K = clamp01(r.k ?? 1);
    for (let i = 0; i < NS; i++) { const u = i / (NS - 1) * K; c.getPoint(u, P0); c.getTangent(u, T); const ref = r.flat ? Bn.set(...r.flat) : (Math.abs(T.y) > 0.9 ? Bn.set(1, 0, 0) : Bn.copy(up)); Nn.crossVectors(T, ref).normalize(); if (r.coil) { Bn.copy(ref).addScaledVector(T, -ref.dot(T)).normalize(); } else Bn.crossVectors(Nn, T).normalize(); const a = (r.twist ?? 0) * u; const w = (r.w ?? 0.35) * (r.taper === false ? 1 : 0.35 + 0.65 * Math.sin(PI * Math.min(1, 0.12 + (1 - u / Math.max(K, 1e-3)) * 0.9 + 0.02)) ** 0.5);
      const ca = Math.cos(a), sa = Math.sin(a), wx = Bn.x * ca + Nn.x * sa, wy = Bn.y * ca + Nn.y * sa, wz = Bn.z * ca + Nn.z * sa, nx = -Nn.x * ca + Bn.x * sa, ny = -Nn.y * ca + Bn.y * sa, nz = -Nn.z * ca + Bn.z * sa;
      p.setXYZ(i * 2, P0.x - wx * w, P0.y - wy * w, P0.z - wz * w); p.setXYZ(i * 2 + 1, P0.x + wx * w, P0.y + wy * w, P0.z + wz * w); n.setXYZ(i * 2, nx, ny, nz); n.setXYZ(i * 2 + 1, nx, ny, nz); }
    p.needsUpdate = n.needsUpdate = true; }

  // ======================= things people wear or hold =======================
  const wool = tm('knit', '#e01830'), woolD = tm('knit', '#b01024');
  const props = {
    scarf() { const g = new THREE.Group(); const a = mesh(new THREE.TorusGeometry(0.66, 0.25, 12, 28), wool, g, 0, 0.02, 0); a.rotation.x = PI / 2; a.scale.set(1.08, 1.0, 1.0); const b = mesh(new THREE.TorusGeometry(0.7, 0.2, 12, 28), woolD, g, 0, -0.2, 0.03); b.rotation.x = PI / 2 + 0.08; b.scale.set(1.12, 1.03, 1);
      for (const [x, l, rz] of [[0.42, 1.5, -0.06], [0.05, 1.15, 0.1]]) { const q = new THREE.Group(); q.position.set(x, -0.1, 0.66); q.rotation.z = rz; g.add(q); mesh(wbox(0.48, l, 0.16), wool, q, 0, -l / 2, 0); for (let k = 0; k < 2; k++) mesh(wbox(0.5, 0.14, 0.18), MAT.white, q, 0, -l + 0.2 + k * 0.28, 0); for (let k = 0; k < 4; k++) mesh(wbox(0.07, 0.24, 0.07), wool, q, -0.17 + k * 0.115, -l - 0.1, 0); } return g; },
    scarfHand() { const g = new THREE.Group(); mesh(wbox(0.5, 2.6, 0.18), wool, g, 0, -1.1, 0.1).rotation.z = 0.08; mesh(wbox(0.5, 2.0, 0.18), woolD, g, 0.25, -0.9, -0.1).rotation.z = -0.14; for (let k = 0; k < 2; k++) mesh(wbox(0.52, 0.14, 0.2), MAT.white, g, -0.08, -2.0 - k * 0.26, 0.1); return g; },
    scarfBow() { const g = new THREE.Group(); const b = bowMesh(g, 1.0, wool); b.position.set(0, -0.35, 0.1); b.rotation.x = 1.3; for (const e of [-1, 1]) for (let k = 0; k < 4; k++) mesh(wbox(0.07, 0.2, 0.07), wool, b, e * 0.78 - 0.15 + k * 0.1, -1.15, 0.12); return g; },
    key() { const g = new THREE.Group(), r = new THREE.Group(); g.add(r); g.rotation.set(0, 0, 0); mesh(new THREE.CylinderGeometry(0.12, 0.12, 0.9, 10).rotateX(PI / 2), MAT.gold, r, 0, 0, -0.4); for (const e of [-1, 1]) mesh(new THREE.TorusGeometry(0.42, 0.13, 10, 20), MAT.gold, r, e * 0.46, 0, -0.95); g.userData.spin = r; return g; },
    gift() { const g = new THREE.Group(); const b = new world.Batch(g); world.present(b, 0, -1.4, 0.4, 1.5, 0, 0, 0.9); b.flush(); return g; },
    cup() { const g = new THREE.Group(); mesh(new THREE.CylinderGeometry(0.28, 0.22, 0.6, 14), MAT.red, g, 0, -0.2, 0.2); return g; },
  };
  // chef's hat left behind in the snow
  const hat = new THREE.Group(); G.add(hat); mesh(new THREE.CylinderGeometry(0.72, 0.7, 0.75, 24), MAT.white, hat, 0, 0.4, 0); mesh(sph(0.95, 20, 14), MAT.white, hat, 0, 1.1, 0).scale.y = 0.62; for (let k = 0; k < 7; k++) mesh(sph(0.42, 12, 8), MAT.white, hat, Math.cos(k * 0.9) * 0.6, 1.3, Math.sin(k * 0.9) * 0.6); hat.visible = false;
  // a present that stays on the table / a tag on it
  const homeGift = new THREE.Group(); G.add(homeGift); { const b = new world.Batch(homeGift); world.present(b, 0, 0, 0, 2.0, 0, 0, 0.8); b.flush(); const q = mesh(tagG, tagFor('NOEL'), homeGift, 0.05, 0.75, 1.12); q.scale.setScalar(0.98); homeGift.userData.tag = q; } homeGift.visible = false;

  // ======================= the Gift Maker coming apart: mask shards, the coat shell, the hat =======================
  const shardM = new THREE.MeshStandardMaterial({ color: '#efe4d4', roughness: 0.25, side: THREE.DoubleSide, flatShading: true }), shardR = new THREE.MeshStandardMaterial({ color: '#b02030', roughness: 0.3, side: THREE.DoubleSide, flatShading: true });
  const shards = Array.from({ length: 34 }, (_, k) => { const s = new THREE.Shape(); const n = 4 + Math.floor(R() * 3); for (let j = 0; j < n; j++) { const a = j / n * PI * 2 + R() * 0.5, r = 0.25 + R() * 0.42; s[j ? 'lineTo' : 'moveTo'](Math.cos(a) * r, Math.sin(a) * r); } const o = mesh(new THREE.ExtrudeGeometry(s, { depth: 0.07, bevelEnabled: false }), k % 5 ? shardM : shardR); o.userData = { v: new THREE.Vector3((R() - 0.5) * 9, 2 + R() * 6, 1.5 + R() * 6), s: new THREE.Vector3(R() * 9, R() * 9, R() * 9), o: [(R() - 0.5) * 2.2, (R() - 0.5) * 3, 0.8 + R() * 0.6] }; o.visible = false; return o; });
  const coatT = canvasTex(1024, 1024, (g, w) => { const r = rnd(4), cs = ['#3c1650', '#3c1650', '#c8142c', '#1c7a4a', '#d89a20', '#7a2a9a', '#1f5fae', '#d8d0c0']; g.fillStyle = '#3c1650'; g.fillRect(0, 0, w, w); for (let y = 0; y < 8; y++) for (let x = 0; x < 8; x++) { if (r() < 0.45) continue; const c = cs[Math.floor(r() * 8)], px = x * 128 + r() * 30, py = y * 128 + r() * 30, s = 74 + r() * 40; g.save(); g.translate(px + s / 2, py + s / 2); g.rotate((r() - 0.5) * 0.4); g.fillStyle = c; g.fillRect(-s / 2, -s / 2, s, s); g.fillStyle = 'rgba(255,255,255,0.25)'; if (r() > 0.5) for (let k = 0; k < 4; k++) g.fillRect(-s / 2, -s / 2 + k * s / 4, s, s / 9); g.strokeStyle = '#f0e0c0'; g.lineWidth = 5; g.setLineDash([13, 9]); g.strokeRect(-s / 2 + 6, -s / 2 + 6, s - 12, s - 12); g.restore(); } g.fillStyle = '#e0b040'; g.fillRect(0, w - 34, w, 34); });
  const coatM = new THREE.MeshStandardMaterial({ map: coatT, roughness: 0.75, side: THREE.DoubleSide }); const coatIn = new THREE.MeshStandardMaterial({ color: '#c89040', roughness: 0.7, side: THREE.BackSide, emissive: '#ff9a40', emissiveIntensity: 0.25 });
  const coat = new THREE.Group(); G.add(coat); coat.visible = false; const halves = [-1, 1].map(s => { const H = new THREE.Group(); coat.add(H); H.position.set(s * 2.2, 0, -1.6); const pr = []; for (let k = 0; k <= 14; k++) { const u = k / 14; pr.push(new THREE.Vector2(lerp(3.0, 1.9, u ** 0.7) - (u > 0.9 ? (u - 0.9) * 9 : 0), u * 8.0)); }
    const g = new THREE.LatheGeometry(pr, 26, s > 0 ? 0 : -PI, PI); const p = g.attributes.position; for (let i = 0; i < p.count; i++) { const a = Math.atan2(p.getZ(i), p.getX(i)), q = 1 + Math.sin(a * 11) * 0.055 * (1 - p.getY(i) / 9); p.setX(i, p.getX(i) * q); p.setZ(i, p.getZ(i) * q); } g.computeVertexNormals(); const I = new THREE.Group(); I.position.set(-s * 2.2, 0, 1.6); H.add(I); mesh(g, coatM, I); mesh(g.clone().scale(0.985, 1, 0.985), coatIn, I, 0, 0, 0, false); return H; });
  const coatL = new THREE.PointLight('#ffcf90', 0, 16, 1.5); coatL.position.set(0, 6, 2.5); coat.add(coatL); const stool = new THREE.Group(); coat.add(stool); { const b = new world.Batch(stool); world.present(b, 0, 0, 0, 2.6, 0, 0.1, 0.62); b.flush(); }
  const tophat = new THREE.Group(); G.add(tophat); tophat.visible = false; mesh(new THREE.CylinderGeometry(2.1, 2.1, 0.18, 36), MAT.black, tophat, 0, 0, 0); mesh(wbox(2.5, 2.6, 2.5), MAT.black, tophat, 0, 1.35, 0); mesh(wbox(0.55, 2.66, 2.56), satin, tophat, 0, 1.35, 0); mesh(wbox(2.56, 2.66, 0.55), satin, tophat, 0, 1.35, 0); bowMesh(tophat, 1.2).position.set(0, 2.9, 0);

  // ======================= sparkle bursts (one shared pool) =======================
  const NP = 3000, pP = new Float32Array(NP * 3), pC = new Float32Array(NP * 3), pG = new THREE.BufferGeometry(); pG.setAttribute('position', new THREE.BufferAttribute(pP, 3)); pG.setAttribute('color', new THREE.BufferAttribute(pC, 3));
  const parts = new THREE.Points(pG, new THREE.PointsMaterial({ size: 0.45, map: glowTex, vertexColors: true, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, fog: false })); G.add(parts); parts.frustumCulled = false; const tc = new THREE.Color();
  function drawBursts(list) { let i = 0;
    for (const b of list) { const r = rnd(b.seed || 7); const k = b.k; if (k <= 0 || k >= 1) continue;
      for (let j = 0; j < (b.n || 60) && i < NP; j++, i++) { tc.set(Array.isArray(b.col) ? b.col[j % b.col.length] : b.col || '#ffffff'); const a = r() * PI * 2, e = b.dome ? r() * PI * 0.5 : (r() - 0.3) * PI * (b.flat ? 0.1 : 1), d = (b.spread || 3) * (0.3 + r() * 0.7) * ease.out(Math.min(1, k * 1.4)) + (b.r0 || 0);
        pP.set([b.p[0] + Math.cos(a) * Math.cos(e) * d, b.p[1] + Math.sin(e) * d + (b.up || 0) * k - (b.grav || 0) * k * k, b.p[2] + Math.sin(a) * Math.cos(e) * d], i * 3); const f = (1 - k) * (0.5 + 0.5 * Math.sin(j + k * 20)) * (b.bright || 1.4); pC.set([tc.r * f, tc.g * f, tc.b * f], i * 3); } }
    for (; i < NP; i++) pP.set([0, -9999, 0], i * 3); pG.attributes.position.needsUpdate = pG.attributes.color.needsUpdate = true; }
  // snow chunks thrown up by the landing box
  const chunks = Array.from({ length: 46 }, () => { const o = mesh(sph(0.2 + R() * 0.42, 8, 6), MAT.snowTop); const a = R() * 6.3, s = 4 + R() * 8; o.userData = { v: [Math.cos(a) * s, 7 + R() * 9, Math.sin(a) * s] }; o.visible = false; return o; });
  const ring = mesh(new THREE.TorusGeometry(1, 0.22, 10, 48).rotateX(PI / 2), MAT.snowTop); ring.visible = false;

  const snowball = mesh(sph(0.42), MAT.snowTop); snowball.visible = false;
  function update(t, S) {
    snowball.visible = !!S.snowball; if (S.snowball) snowball.position.set(...S.snowball);
    poseBox(box, S.box, t);
    bigTag.visible = !!S.tag; if (S.tag) { bigTag.material = tagFor(S.tag.name); bigTag.position.set(...S.tag.p); bigTag.rotation.set(S.tag.rx ?? 0, S.tag.ry ?? 0, (S.tag.rz ?? 0) + Math.sin(t * 2.2) * 0.06); bigTag.scale.setScalar(S.tag.scale ?? 1); }
    ribs.forEach((o, i) => drawRib(o, S.ribs?.[i]));
    hat.visible = !!S.hat; if (S.hat) { hat.position.set(...S.hat.p); hat.rotation.set(...(S.hat.r || [0, 0, 0])); }
    homeGift.visible = !!S.gift; if (S.gift) { homeGift.position.set(...S.gift.p); homeGift.rotation.y = S.gift.ry ?? 0; homeGift.scale.setScalar(S.gift.s ?? 1); }
    const sh = S.shards; shards.forEach(o => { o.visible = !!sh && sh.k > 0 && sh.k < 1.6; if (!o.visible) return; const u = o.userData, k = sh.k; const y = sh.p[1] + u.o[1] + u.v.y * k * 0.5 - 12 * k * k; o.position.set(sh.p[0] + u.o[0] + u.v.x * k, Math.max(0.08, y), sh.p[2] + u.o[2] + u.v.z * k); const m = y < 0.08 ? 0 : k; o.rotation.set(u.s.x * m, u.s.y * m, u.s.z * m); });
    const c = S.coat; coat.visible = !!c; coatL.intensity = 0; if (c) { coat.position.set(...c.p); coat.rotation.y = c.ry ?? 0; const o = c.open, f = c.fall ?? 0; halves.forEach((H, i) => { const s = i ? 1 : -1; H.rotation.y = s * o * 1.75; H.rotation.z = 0; H.position.x = s * (2.2 + f * 1.4); H.scale.set(1 + f * 0.25, Math.max(0.05, 1 - f * 0.95), 1 + f * 0.25); }); coatL.intensity = o * (1 - f) * 7; }
    tophat.visible = !!S.tophat; if (S.tophat) { tophat.position.set(...S.tophat.p); tophat.rotation.set(...(S.tophat.r || [0, 0, 0])); }
    const lk = S.land; chunks.forEach(o => { o.visible = !!lk && lk.k > 0 && lk.k < 1.8; if (!o.visible) return; const v = o.userData.v, k = lk.k; const y = v[1] * k - 14 * k * k; o.position.set(lk.p[0] + v[0] * Math.min(k, 1), Math.max(-0.4, y), lk.p[2] + v[2] * Math.min(k, 1)); }); ring.visible = !!lk && lk.k > 0; if (ring.visible) { ring.position.set(lk.p[0], 0.05, lk.p[2]); const q = 2.7 + ease.out(clamp01(lk.k * 2.5)) * 1.4; ring.scale.set(q, 1.6, q); }
    drawBursts(S.bursts || []);
  }
  return { group: G, update, props, box, ribs };
}
