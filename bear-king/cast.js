// The three beasts of the snow warrior film (blender/build_snow_cast.py) and the king's black ice.
// S.beasts = { wolf | raven | king: { p, rot: [x, y, z], s, pose: { PartName: [x, y, z] } } }: a part turns around its own pivot (see build_snow_cast.py).
// S.ice = [{ p, k, r, h, n, seed, dir }]: a cluster of black crystals that shoots out of the ground (k 0..1).
import * as THREE from 'three';
import { dressBeast } from './beast.js';
const H = (i, s) => { const x = Math.sin(i * 127.1 + s * 311.7) * 43758.5453; return x - Math.floor(x); };

function eyeTex(col, king) {
  const c = document.createElement('canvas'); c.width = c.height = 512; const q = c.getContext('2d'), gr = q.createRadialGradient(256, 256, 20, 256, 256, 215);
  (king ? [[0, '#ffffff'], [.35, '#c8f4ff'], [.7, '#4fc4ff'], [1, '#1f8fe0']] : [[0, col], [.5, col], [.62, '#5a2c08'], [.68, '#120a06'], [1, '#120a06']]).forEach(([a, b]) => gr.addColorStop(a, b));
  q.fillStyle = gr; q.fillRect(0, 0, 512, 512); q.fillStyle = '#050608'; q.beginPath(); if (!king) q.ellipse(256, 256, 24, 62, 0, 0, 7); q.fill(); if (!king) { q.fillStyle = '#fff'; q.beginPath(); q.arc(226, 216, 17, 0, 7); q.fill(); }
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.flipY = false; return t;
}

export const NPACK = 12;
export function buildBeasts({ scene, loaded, dress, SETX }) {
  const out = {}, Q = new THREE.Quaternion(), E = new THREE.Euler();
  for (const [key, file, eye] of [['wolf', 'bk_wolf', '#ffa51e'], ['raven', 'bk_raven', '#ffb838'], ['king', 'bk_bear', '#7fdcff'], ['giant', 'bk_giant', '#7fdcff'], ...Array.from({ length: NPACK }, (_, i) => ['p' + i, 'bk_icewolf', '#7fdcff'])]) {
    const king = file !== 'bk_wolf' && file !== 'bk_raven', root = key[0] === 'p' ? loaded[file].scene.clone(true) : loaded[file].scene, G = new THREE.Group(), gear = []; G.add(root); scene.add(G);
    root.traverse(o => { if (o.isMesh && !/^(fur|eye|tooth|horn|beast)/.test(o.material.name)) gear.push([o, o.material.clone()]); });
    const B = dressBeast(root, { eye, emberCol: '#38b8ff', ember: 1.5 });
    for (const [o, m] of gear) { o.material = m; dress(m, null); if (m.name.startsWith('feather')) { m.roughness = .5; m.side = THREE.DoubleSide; } }
    const parts = {}; root.traverse(o => { parts[o.name] = o; if (!o.isMesh) return; const m = o.material, n = m.name; o.frustumCulled = false; o.castShadow = o.receiveShadow = true; o.layers.enable(1);
      if (n.startsWith('fur')) { m.roughness = key === 'raven' ? .55 : .7; m.clearcoat = 0; m.side = THREE.DoubleSide; m.onBeforeCompile = () => {}; }
      if (n === 'beast_ice') { m.roughness = .3; m.clearcoat = .5; m.clearcoatRoughness = .3; m.envMapIntensity = 2; } else if (n.startsWith('beast_') && n !== 'beast_nose') m.clearcoat = 0;
      m.defines = { ...m.defines, KEEP: '' }; m.needsUpdate = true; });      // KEEP: characters keep their own look in anime shots
    const t = eyeTex(eye, king); for (const m of B.eyes) { m.map = m.emissiveMap = t; m.emissiveIntensity = king ? 1.25 : .75; }
    if (key === 'king') { const c = document.createElement('canvas'); c.width = c.height = 128; const q = c.getContext('2d'), gr = q.createRadialGradient(64, 64, 0, 64, 64, 64); [[0, 'rgba(235,252,255,1)'], [.13, 'rgba(225,248,255,1)'], [.24, 'rgba(110,210,255,.7)'], [.5, 'rgba(50,150,255,.2)'], [1, 'rgba(20,80,255,0)']].forEach(a => gr.addColorStop(...a)); q.fillStyle = gr; q.fillRect(0, 0, 128, 128); const tx = new THREE.CanvasTexture(c); tx.colorSpace = THREE.SRGBColorSpace;      // both eyes burn with ice light, from every side
      root.updateMatrixWorld(true); for (const q_ of [1, -1]) { const sp = new THREE.Sprite(new THREE.SpriteMaterial({ map: tx, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, fog: false })); sp.scale.setScalar(1.35); sp.renderOrder = 5; sp.position.set(.56 * q_, 9.0, 4.05); root.add(sp); sp.updateMatrixWorld(true); parts.KHead.attach(sp); } }
    if (key === 'king') {                                       // the sword of the man he once was, frozen into his left paw
      const sw = loaded.bk_blade.scene.clone(true), A = parts.KArmL, M = new THREE.MeshStandardMaterial({ color: '#8fb4d8', roughness: .22, metalness: .55, emissive: '#1c4a78', emissiveIntensity: .5 }); M.defines = { KEEP: '' };
      sw.traverse(o => { if (o.isMesh) { o.material = M; o.castShadow = true; o.layers.enable(1); } }); sw.scale.setScalar(1.05); sw.position.set(.75, -4.55, 2.0); sw.rotation.set(1.15, .25, -.25, 'YXZ'); A.add(sw); parts.PawSword = sw; }
    out[key] = { G, parts, used: new Set(), rest: Object.fromEntries(Object.entries(parts).map(([n, o]) => [n, o.quaternion.clone()])) };
  }
  return (S, t, ox) => { for (const [key, b] of Object.entries(out)) { const d = key[0] === 'p' ? S.pack?.[+key.slice(1)] : S.beasts?.[key]; if (d && key === 'king') { b.parts.PawSword.visible = !!d.sword; if (b.parts.KBell) b.parts.KBell.visible = d.bell !== false; } b.G.visible = !!d; if (!d) continue;
    b.G.position.set(d.p[0] + ox, d.p[1], d.p[2]); b.G.rotation.set(...(d.rot || [0, 0, 0]), 'YXZ'); b.G.scale.setScalar(d.s || 1);
    for (const n of b.used) if (!d.pose?.[n]) b.parts[n].quaternion.copy(b.rest[n]);
    for (const [n, r] of Object.entries(d.pose || {})) { const o = b.parts[n]; b.used.add(n); o.quaternion.copy(b.rest[n]).multiply(Q.setFromEuler(E.set(...r, 'YXZ'))); } } };
}

export function buildIce(scene) {
  const N = 900, g = new THREE.ConeGeometry(1, 1, 5, 1).translate(0, .5, 0), D = new THREE.Object3D(), c = new THREE.Color(), V = new THREE.Vector3(), UP = new THREE.Vector3(0, 1, 0);
  const o = new THREE.InstancedMesh(g, new THREE.MeshStandardMaterial({ roughness: .2, metalness: .1, flatShading: true }), N); o.setColorAt(0, c); o.castShadow = o.receiveShadow = true; o.frustumCulled = false; o.userData.ink = true; scene.add(o);
  return (S, ox) => { let n = 0; for (const e of S.ice || []) for (let i = 0; i < (e.n || 16) && n < N; i++) { const a = H(i, e.seed || 1) * 6.283, q = i ? Math.sqrt(H(i, 2 + (e.seed || 1))) : 0, k = Math.min(1, Math.max(0, e.k * 1.6 - q * .6)); if (k <= 0) continue; const len = e.h * (i ? .35 + .5 * H(i, 5) * (1.2 - q * .5) : 1) * k;
    V.set(Math.cos(a) * q * .8 + (e.dir?.[0] || 0), 1, Math.sin(a) * q * .8 + (e.dir?.[2] || 0)).normalize(); D.quaternion.setFromUnitVectors(UP, V); D.position.set(e.p[0] + ox + Math.cos(a) * q * e.r, e.p[1] - .3, e.p[2] + Math.sin(a) * q * e.r); const w = e.h * (.07 + .06 * H(i, 7)) * Math.min(1, k * 1.5); D.scale.set(w, len, w); D.updateMatrix(); o.setMatrixAt(n, D.matrix); o.setColorAt(n++, c.set((e.cols || ['#0b1630', '#101f42', '#0b1630', '#3f86c8'])[i % 4])); }
    o.count = n; o.visible = n > 0; o.instanceMatrix.needsUpdate = true; o.instanceColor.needsUpdate = true; };
}

// Black ice that climbs the hero's sword arm: k 0..1 = hand, elbow (.35), shoulder (.6), throat (.9). Crystals hang on his bones.
export function buildArmIce(a) {
  a.root.updateMatrixWorld(true); const g = new THREE.ConeGeometry(1, 1, 5, 1).translate(0, .42, 0), mats = ['#0a1530', '#0e1d40', '#3f86c8'].map(c => { const m = new THREE.MeshStandardMaterial({ color: c, roughness: .16, metalness: .1, flatShading: true, emissive: '#1a5ea0', emissiveIntensity: c === '#3f86c8' ? .5 : .06 }); m.defines = { KEEP: '' }; return m; }), L = [], UP = new THREE.Vector3(0, 1, 0), V = new THREE.Vector3();
  const add = (bone, p, d, h, r, at, i) => { const o = new THREE.Mesh(g, mats[i % 3]); o.position.set(...p); o.quaternion.setFromUnitVectors(UP, V.set(...d).normalize()); o.userData.s = [r, h, r]; o.userData.at = at; o.castShadow = true; o.layers.enable(1); a.root.parent.add(o); o.updateMatrixWorld(true); a.bones[bone].attach(o); L.push(o); };
  for (let i = 0; i < 74; i++) { const u = i / 73, an = H(i, 1) * 6.283, c = Math.cos(an), s = Math.sin(an), q = 1 / Math.max(Math.abs(c), Math.abs(s)) * .53; add('RightArm', [-1.5 + c * q, 2.1 + 1.95 * u, s * q], [c, .55 + .5 * H(i, 2), s], .34 + .5 * H(i, 3) + .25 * u, .11 + .09 * H(i, 4), .04 + .56 * u, i); }
  for (let i = 0; i < 40; i++) { const u = i / 39, an = H(i, 5) * 6.283; add('Torso', [-1.25 + 1.0 * u, 3.9 + .22 * u + .2 * H(i, 6), .15 + .62 * (H(i, 7) - .25)], [-.5 + .3 * H(i, 9), .9, .8 * (H(i, 8) - .3)], .35 + .4 * H(i, 9), .12 + .07 * H(i, 2), .6 + .26 * u, i); }
  for (let i = 0; i < 26; i++) { const u = i / 25, an = -2.3 + 3.2 * u; add('Head', [Math.sin(an) * .66, 3.98 + .12 * H(i, 3), Math.cos(an) * .66], [Math.sin(an) * .5, 1, Math.cos(an) * .35], .26 + .3 * H(i, 4), .09, .84 + .14 * u, i); }
  return k => { for (const o of L) { const q = Math.min(1, Math.max(0, (k - o.userData.at) / .05)); o.visible = q > 0; if (q > 0) o.scale.set(...o.userData.s.map(x => x * q)); } };
}
// Living cape: hangs from the shoulders and blows along S.windD. S.cape = false: none. S.capes = { old: {} }: somebody else wears it. S.capeK: how hard the wind pulls.
export function buildCape(scene, tm, actors) {
  const NX = 14, NY = 22, tex = (() => { const c = document.createElement('canvas'); c.width = 256; c.height = 512; const q = c.getContext('2d'); q.fillStyle = '#fff'; q.beginPath(); q.moveTo(0, 0); q.lineTo(256, 0); q.lineTo(256, 430); for (let x = 256; x >= 0; x -= 16) q.lineTo(x, 430 + H(x, 3) * 80 * (x % 32 ? 1 : .2)); q.fill(); const t = new THREE.CanvasTexture(c); return t; })();
  const mk = () => { const m = tm('canvas', '#2a3a58', { side: THREE.DoubleSide }); m.alphaMap = tex; m.alphaTest = .5; m.defines = { ...m.defines, KEEP: '' }; const o = new THREE.Mesh(new THREE.PlaneGeometry(1, 1, NX, NY), m); o.frustumCulled = false; o.castShadow = o.receiveShadow = true; o.layers.enable(1); scene.add(o); return o; }, pool = [mk(), mk()];
  const A = new THREE.Vector3(), W = new THREE.Vector3(), B = new THREE.Vector3(), R = new THREE.Vector3(), P = new THREE.Vector3(), Q = new THREE.Quaternion();
  return (t, S) => { const who = S.capes || (S.cape === false ? {} : { hero: {} }); let i = 0;
    for (const [k, c] of Object.entries(who)) { const a = actors[k]; if (!a?.root.visible || i > 1) continue; const o = pool[i++], T = a.bones.Torso, s = a.root.scale.x; T.getWorldQuaternion(Q); B.set(0, 0, -1).applyQuaternion(Q); R.set(1, 0, 0).applyQuaternion(Q); W.set(...(S.windD || [.5, .1, .4])).normalize(); const pull = c.pull ?? S.capeK ?? .8, p = o.geometry.attributes.position, u = o.geometry.attributes.uv, len = (c.len ?? 4.7) * s;
      if (W.dot(B) < .25) W.addScaledVector(B, .25 - W.dot(B)); A.set(0, 0, 0).applyMatrix4(T.matrixWorld); const top = T.worldToLocal(new THREE.Vector3()).clone(); void top;
      for (let j = 0; j < p.count; j++) { const x = u.getX(j) - .5, v = 1 - u.getY(j), wv = Math.sin(v * 5.2 - t * 8.5 + x * 2.4) * .26 * v * pull + Math.sin(v * 9 - t * 12 + x * 6) * .07 * v; P.copy(A).addScaledVector(R, x * (2.1 + 1.0 * v) * s); P.y += (1.98 - .14 * Math.abs(x) * 2) * s; P.addScaledVector(B, (.68 + .16 * v) * s);
        const g = pull * (.35 + .65 * v); P.addScaledVector(W, len * v * g * .46); P.y -= len * v * (1 - .30 * g * v); P.addScaledVector(B, (.18 * Math.sin(x * 9) * (.3 + v) * .4 + wv) * s); P.y += wv * .35 * s; if (P.y < .06) P.y = .06 + .02 * v; p.setXYZ(j, P.x, P.y, P.z); }
      p.needsUpdate = true; o.geometry.computeVertexNormals(); o.visible = true; }
    for (; i < 2; i++) pool[i].visible = false; };
}
