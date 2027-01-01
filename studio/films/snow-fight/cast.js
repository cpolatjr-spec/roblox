// The three beasts of the snow warrior film (blender/build_snow_cast.py) and the king's black ice.
// S.beasts = { wolf | raven | king: { p, rot: [x, y, z], s, pose: { PartName: [x, y, z] } } }: a part turns around its own pivot (see build_snow_cast.py).
// S.ice = [{ p, k, r, h, n, seed, dir }]: a cluster of black crystals that shoots out of the ground (k 0..1).
import * as THREE from 'three';
import { dressBeast } from './beast.js';
const H = (i, s) => { const x = Math.sin(i * 127.1 + s * 311.7) * 43758.5453; return x - Math.floor(x); };

function eyeTex(col, king) {
  const c = document.createElement('canvas'); c.width = c.height = 512; const q = c.getContext('2d'), gr = q.createRadialGradient(256, 256, 20, 256, 256, 215);
  (king ? [[0, '#e8fbff'], [.3, '#6fdcff'], [.62, '#1f8fe0'], [1, '#062a60']] : [[0, col], [.5, col], [.62, '#5a2c08'], [.68, '#120a06'], [1, '#120a06']]).forEach(([a, b]) => gr.addColorStop(a, b));
  q.fillStyle = gr; q.fillRect(0, 0, 512, 512); q.fillStyle = '#050608'; q.beginPath(); q.arc(256, 256, king ? 34 : 52, 0, 7); q.fill(); if (!king) { q.fillStyle = '#fff'; q.beginPath(); q.arc(226, 216, 17, 0, 7); q.fill(); }
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.flipY = false; return t;
}

export function buildBeasts({ scene, loaded, dress, SETX }) {
  const out = {}, Q = new THREE.Quaternion(), E = new THREE.Euler();
  for (const [key, file, eye] of [['wolf', 'sw_wolf', '#ffb030'], ['raven', 'sw_raven', '#ffb838'], ['king', 'sw_bear', '#7fdcff']]) {
    const king = key === 'king', root = loaded[file].scene, G = new THREE.Group(), gear = []; G.add(root); scene.add(G);
    root.traverse(o => { if (o.isMesh && !/^(fur|eye|tooth|horn|beast)/.test(o.material.name)) gear.push([o, o.material.clone()]); });
    const B = dressBeast(root, { eye, emberCol: '#38b8ff', ember: 1.5 });
    for (const [o, m] of gear) { o.material = m; dress(m, null); if (m.name.startsWith('feather')) { m.roughness = .5; m.side = THREE.DoubleSide; } }
    const parts = {}; root.traverse(o => { parts[o.name] = o; if (!o.isMesh) return; const m = o.material, n = m.name; o.frustumCulled = false; o.castShadow = o.receiveShadow = true; o.layers.enable(1);
      if (n.startsWith('fur')) { m.roughness = key === 'raven' ? .55 : .7; m.clearcoat = 0; m.side = THREE.DoubleSide; m.onBeforeCompile = () => {}; }
      if (n === 'beast_ice') { m.roughness = .3; m.clearcoat = .5; m.clearcoatRoughness = .3; m.envMapIntensity = 2; } else if (n.startsWith('beast_') && n !== 'beast_nose') m.clearcoat = 0;
      m.defines = { ...m.defines, KEEP: '' }; m.needsUpdate = true; });      // KEEP: characters keep their own look in anime shots
    const t = eyeTex(eye, king); for (const m of B.eyes) { m.map = m.emissiveMap = t; m.emissiveIntensity = king ? 2.2 : .6; }
    out[key] = { G, parts, used: new Set(), rest: Object.fromEntries(Object.entries(parts).map(([n, o]) => [n, o.quaternion.clone()])) };
  }
  return (S, t, ox) => { for (const [key, b] of Object.entries(out)) { const d = S.beasts?.[key]; b.G.visible = !!d; if (!d) continue;
    b.G.position.set(d.p[0] + ox, d.p[1], d.p[2]); b.G.rotation.set(...(d.rot || [0, 0, 0]), 'YXZ'); b.G.scale.setScalar(d.s || 1);
    for (const n of b.used) if (!d.pose?.[n]) b.parts[n].quaternion.copy(b.rest[n]);
    for (const [n, r] of Object.entries(d.pose || {})) { const o = b.parts[n]; b.used.add(n); o.quaternion.copy(b.rest[n]).multiply(Q.setFromEuler(E.set(...r, 'YXZ'))); } } };
}

export function buildIce(scene) {
  const N = 260, g = new THREE.ConeGeometry(1, 1, 5, 1).translate(0, .5, 0), D = new THREE.Object3D(), c = new THREE.Color(), V = new THREE.Vector3(), UP = new THREE.Vector3(0, 1, 0);
  const o = new THREE.InstancedMesh(g, new THREE.MeshStandardMaterial({ roughness: .2, metalness: .1, flatShading: true }), N); o.setColorAt(0, c); o.castShadow = o.receiveShadow = true; o.frustumCulled = false; o.userData.ink = true; scene.add(o);
  return (S, ox) => { let n = 0; for (const e of S.ice || []) for (let i = 0; i < (e.n || 16) && n < N; i++) { const a = H(i, e.seed || 1) * 6.283, q = i ? Math.sqrt(H(i, 2 + (e.seed || 1))) : 0, k = Math.min(1, Math.max(0, e.k * 1.6 - q * .6)); if (k <= 0) continue; const len = e.h * (i ? .35 + .5 * H(i, 5) * (1.2 - q * .5) : 1) * k;
    V.set(Math.cos(a) * q * .8 + (e.dir?.[0] || 0), 1, Math.sin(a) * q * .8 + (e.dir?.[2] || 0)).normalize(); D.quaternion.setFromUnitVectors(UP, V); D.position.set(e.p[0] + ox + Math.cos(a) * q * e.r, e.p[1] - .3, e.p[2] + Math.sin(a) * q * e.r); const w = e.h * (.07 + .06 * H(i, 7)) * Math.min(1, k * 1.5); D.scale.set(w, len, w); D.updateMatrix(); o.setMatrixAt(n, D.matrix); o.setColorAt(n++, c.set(['#0b1630', '#101f42', '#0b1630', '#3f86c8'][i % 4])); }
    o.count = n; o.visible = n > 0; o.instanceMatrix.needsUpdate = true; o.instanceColor.needsUpdate = true; };
}
