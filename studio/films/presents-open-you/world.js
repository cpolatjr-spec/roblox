// The world of "In This Town, Presents Open YOU". Five sets, far apart, one visible at a time (S.set):
//  'town'    - the snowy square on Christmas Eve (bakery, toy shop with a display window, school, post office, big tree)
//  'tunnel'  - the fall through a tube of wrapping paper
//  'factory' - the toy factory as big as a city (candy cane cranes, glitter rivers, marching bears, belt, steel arms, machine)
//  'shelf'   - the hundred-foot shelf of people turned into toys, the Gift Maker's corner with the tiny tree
//  'home'    - the dining room at the end
// Everything animates from t and the state S only (update(t, S, camera)). Static parts are merged per material (Batch).
import * as THREE from 'three';
import { hiddenCrown } from './crown.js';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { rnd, lerp, clamp01, ramp, ease, TREE, BAKERY, TOYSHOP, SCHOOL, POST, BAY, TUN, FAC, BELT, MACHZ, ARMZ, SH, COLS, ROWS, EMPTY, cub, TINY, HM } from './util.js';

const PI = Math.PI;
export function wbox(w, h, d) {
  const g = new THREE.BoxGeometry(w, h, d), uv = g.attributes.uv, dims = [[d, h], [d, h], [w, d], [w, d], [w, h], [w, h]];
  for (let f = 0; f < 6; f++) for (let k = 0; k < 4; k++) { const i = f * 4 + k; uv.setXY(i, uv.getX(i) * dims[f][0], uv.getY(i) * dims[f][1]); }
  return g;
}
export function canvasTex(w, h, draw) {
  const c = document.createElement('canvas'); c.width = w; c.height = h; const g = c.getContext('2d'); draw(g, w, h);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t;
}
const cyl = (r0, r1, h, seg = 16) => new THREE.CylinderGeometry(r0, r1, h, seg);
const sph = (r, a = 18, b = 12) => new THREE.SphereGeometry(r, a, b);
const M4 = (x = 0, y = 0, z = 0, rx = 0, ry = 0, rz = 0, s = 1) => { const m = new THREE.Matrix4(); m.compose(new THREE.Vector3(x, y, z), new THREE.Quaternion().setFromEuler(new THREE.Euler(rx, ry, rz)), Array.isArray(s) ? new THREE.Vector3(...s) : new THREE.Vector3(s, s, s)); return m; };

class Batch {
  constructor(parent) { this.parent = parent; this.map = new Map(); this.base = new THREE.Matrix4(); }
  at(x, y, z, ry = 0, s = 1) { this.base = M4(x, y, z, 0, ry, 0, s); return this; }
  add(g, m, x = 0, y = 0, z = 0, rx = 0, ry = 0, rz = 0, s = 1) {
    g = g.index ? g.toNonIndexed() : g.clone(); g.applyMatrix4(M4(x, y, z, rx, ry, rz, s)); g.applyMatrix4(this.base);
    for (const k of Object.keys(g.attributes)) if (!['position', 'normal', 'uv'].includes(k)) g.deleteAttribute(k);
    if (!this.map.has(m)) this.map.set(m, []); this.map.get(m).push(g); return this; }
  flush(cast = true) { for (const [m, l] of this.map) { const o = new THREE.Mesh(mergeGeometries(l), m); o.castShadow = cast && !m.transparent; o.receiveShadow = true; this.parent.add(o); } this.map.clear(); }
}

export function buildWorld({ scene, tm, std, glowTex }) {
  const W = new THREE.Group(); scene.add(W);
  const R = rnd(11), dm = new THREE.Object3D();
  const mesh = (g, m, p = W, x = 0, y = 0, z = 0, cast = true) => { const o = new THREE.Mesh(g, m); o.position.set(x, y, z); o.castShadow = cast; o.receiveShadow = true; p.add(o); return o; };
  const glowM = (c, i = 2.2) => new THREE.MeshStandardMaterial({ color: c, emissive: c, emissiveIntensity: i, roughness: 0.4 });
  const sprite = (c, s, parent, p = [0, 0, 0], o = 1) => { const sp = new THREE.Sprite(new THREE.SpriteMaterial({ map: glowTex, color: c, transparent: true, opacity: o, depthWrite: false, blending: THREE.AdditiveBlending, fog: false })); sp.scale.setScalar(s); sp.position.set(...p); parent.add(sp); return sp; };
  const plight = (c, i, d, parent, p) => { const l = new THREE.PointLight(c, i, d, 1.6); l.position.set(...p); parent.add(l); return l; };
  const inst = (g, m, n, parent, cast = false) => { const o = new THREE.InstancedMesh(g, m, n); o.frustumCulled = false; o.castShadow = cast; o.receiveShadow = true; parent.add(o); return o; };
  const put = (o, k, x, y, z, rx = 0, ry = 0, rz = 0, s = 1) => { dm.position.set(x, y, z); dm.rotation.set(rx, ry, rz); Array.isArray(s) ? dm.scale.set(...s) : dm.scale.setScalar(s); dm.updateMatrix(); o.setMatrixAt(k, dm.matrix); };
  const FONT = (wt, px) => `${wt} ${px}px Poppins, "Arial Black", sans-serif`;

  // candy stripes (red / white, diagonal), used on canes, poles and borders
  const stripeT = (a, b) => { const t = canvasTex(128, 128, (g, w) => { g.fillStyle = b; g.fillRect(0, 0, w, w); g.fillStyle = a; for (let k = -1; k < 3; k++) { g.beginPath(); g.moveTo(k * 64, 0); g.lineTo(k * 64 + 32, 0); g.lineTo(k * 64 + 96, 128); g.lineTo(k * 64 + 64, 128); g.fill(); } }); t.wrapS = t.wrapT = THREE.RepeatWrapping; return t; };
  const paperT = (bg, fg, kind) => { const t = canvasTex(256, 256, (g, w) => { g.fillStyle = bg; g.fillRect(0, 0, w, w); g.fillStyle = g.strokeStyle = fg;
    if (kind === 0) for (let y = 0; y < 4; y++) for (let x = 0; x < 4; x++) { g.beginPath(); g.arc(x * 64 + (y % 2 ? 32 : 0), y * 64 + 32, 13, 0, 7); g.fill(); }
    if (kind === 1) for (let k = 0; k < 8; k++) g.fillRect(k * 32, 0, 13, w);
    if (kind === 2) for (let y = 0; y < 3; y++) for (let x = 0; x < 3; x++) { const cx = x * 85 + 43, cy = y * 85 + 43; g.beginPath(); for (let k = 0; k < 10; k++) { const a = -PI / 2 + k * PI / 5, r = k % 2 ? 10 : 25; g.lineTo(cx + Math.cos(a) * r, cy + Math.sin(a) * r); } g.fill(); }
    if (kind === 3) { g.lineWidth = 9; for (let k = 0; k < 4; k++) { g.beginPath(); for (let x = 0; x <= 256; x += 32) g.lineTo(x, k * 64 + ((x / 32) % 2 ? 44 : 16)); g.stroke(); } } }); t.wrapS = t.wrapT = THREE.RepeatWrapping; return t; };
  const papers = [['#c8142c', '#ffe9c0', 0], ['#1c7a44', '#f0f0e0', 1], ['#e0a020', '#c8142c', 2], ['#3a56c0', '#ffffff', 3], ['#8a2aa8', '#ffd860', 2], ['#e8e4dc', '#c8142c', 1], ['#18a0a8', '#fff2b0', 0], ['#e85a90', '#ffffff', 3]]
    .map(([a, b, k]) => { const m = new THREE.MeshStandardMaterial({ map: paperT(a, b, k), roughness: 0.32 }); m.map.repeat.set(0.25, 0.25); return m; });
  const caneT = stripeT('#d8142c', '#fff6f0'); caneT.repeat.set(2, 1);
  const caneW = stripeT('#d8142c', '#fff6f0'); caneW.repeat.set(0.35, 0.35);
  const checkT = (a, b, n = 2) => { const t = canvasTex(512, 512, (g, w) => { for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) { g.fillStyle = (x + y) % 2 ? a : b; g.fillRect(x * w / n, y * w / n, w / n, w / n); g.strokeStyle = 'rgba(0,0,0,0.35)'; g.lineWidth = 5; g.strokeRect(x * w / n, y * w / n, w / n, w / n); g.fillStyle = 'rgba(255,255,255,0.06)'; for (let k = 0; k < 14; k++) g.fillRect(x * w / n + R() * w / n, y * w / n + R() * w / n, 30 * R(), 2); } }); t.wrapS = t.wrapT = THREE.RepeatWrapping; return t; };
  const MAT = {
    snow: tm('plaster', '#eef4ff', { roughness: 0.92 }), snowTop: new THREE.MeshStandardMaterial({ color: '#f4f8ff', roughness: 0.85 }), cobble: tm('cobble', '#c8ccd8'),
    brick: tm('tiles', '#a8503c'), brickD: tm('tiles', '#6a3a48'), plCream: tm('plaster', '#f0dcb0'), plBlue: tm('plaster', '#9ab8d8'), plPink: tm('plaster', '#e8b0a8'), plGreen: tm('plaster', '#a8c8a0'),
    wood: tm('wood', '#8a5a34'), woodDk: tm('wood', '#4a2c1a'), woodLt: tm('wood', '#c89a64'), woodRed: tm('wood', '#a82430'), woodGrn: tm('wood', '#1f6a44'), woodBlu: tm('wood', '#2a4a8a'), woodWhite: tm('wood', '#f0ece4'),
    roofR: tm('tiles', '#8a3038'), roofB: tm('tiles', '#3a4a78'), roofG: tm('tiles', '#3a5a50'), rock: tm('rock', '#6a7490'),
    gold: new THREE.MeshStandardMaterial({ color: '#e0b040', metalness: 1, roughness: 0.28 }), iron: new THREE.MeshStandardMaterial({ color: '#2a2c34', metalness: 0.8, roughness: 0.4 }), steel: new THREE.MeshStandardMaterial({ color: '#aab4c4', metalness: 0.95, roughness: 0.28 }),
    copper: new THREE.MeshStandardMaterial({ color: '#c87a4a', metalness: 0.95, roughness: 0.3 }), black: std('#101014', { roughness: 0.5 }), white: std('#f4f0e8', { roughness: 0.6 }), red: std('#c8142c', { roughness: 0.45 }), green: std('#1c7a44', { roughness: 0.6 }),
    pine: std('#1f5a3a', { roughness: 0.85 }), pine2: std('#2c7448', { roughness: 0.85 }), leaf: std('#2a7a3e', { roughness: 0.7 }), warm: glowM('#ffc060', 1.7), cane: new THREE.MeshStandardMaterial({ map: caneT, roughness: 0.18 }), caneW: new THREE.MeshStandardMaterial({ map: caneW, roughness: 0.25 }),
    ice: new THREE.MeshStandardMaterial({ color: '#cfeaff', roughness: 0.08, metalness: 0.1, transparent: true, opacity: 0.75 }),
    glass: new THREE.MeshStandardMaterial({ color: '#bfe0ff', roughness: 0.05, metalness: 0.2, transparent: true, opacity: 0.035, depthWrite: false }),
  };
  const BULB = ['#ff3a3a', '#ffd040', '#3aff70', '#40a0ff', '#ff60d0'], bulbM = BULB.map(c => glowM(c, 2.0)), bulbG = sph(0.17, 8, 6);
  // window: a lit room seen through curtains
  const winT = canvasTex(256, 320, (g, w, h) => { const gr = g.createLinearGradient(0, 0, 0, h); gr.addColorStop(0, '#ffdc90'); gr.addColorStop(1, '#ff9a40'); g.fillStyle = gr; g.fillRect(0, 0, w, h);
    g.fillStyle = 'rgba(120,50,20,0.55)'; g.fillRect(40, 210, 80, 110); g.beginPath(); g.arc(80, 190, 30, 0, 7); g.fill(); g.beginPath(); g.moveTo(180, 120); g.lineTo(225, 290); g.lineTo(135, 290); g.fill();
    g.fillStyle = '#b02838'; for (const s of [0, 1]) { g.beginPath(); g.moveTo(s * w, 0); g.lineTo(s ? w - 90 : 90, 0); g.quadraticCurveTo(s ? w - 70 : 70, 120, s ? w - 14 : 14, 190); g.lineTo(s * w, h); g.fill(); } });
  const winM = new THREE.MeshBasicMaterial({ map: winT, color: new THREE.Color(1.05, 1.0, 0.95) });
  const sign = (txt, bg, fg, w = 512, h = 128) => new THREE.MeshStandardMaterial({ map: canvasTex(w, h, g => { g.fillStyle = bg; g.fillRect(0, 0, w, h); g.strokeStyle = fg; g.lineWidth = 8; g.strokeRect(10, 10, w - 20, h - 20); g.fillStyle = fg; g.font = FONT(800, h * 0.52); g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(txt, w / 2, h / 2 + 4); }), roughness: 0.6, emissive: '#ffffff', emissiveIntensity: 0.0 });

  // ---------- detailed pieces shared by the sets ----------
  function door(b, m, x, y, z, w = 3.4, h = 6.4, { ry = 0, wreath = true } = {}) {     // panelled door with frame, hinges, knob, knocker, kick plate, fanlight
    const D = new Batch(null); const a = (g, mt, X, Y, Z, rx, r2, rz, s) => { const p = new THREE.Vector3(X, Y, Z).applyAxisAngle(new THREE.Vector3(0, 1, 0), ry); b.add(g, mt, x + p.x, y + p.y, z + p.z, rx || 0, (r2 || 0) + ry, rz || 0, s || 1); };
    a(wbox(w, h, 0.25), m, 0, h / 2, 0);
    for (const s of [-1, 1]) { a(wbox(0.42, h + 0.4, 0.6), MAT.woodWhite, s * (w / 2 + 0.2), h / 2 + 0.2, 0.05); a(wbox(0.6, 0.5, 0.75), MAT.woodWhite, s * (w / 2 + 0.2), 0.25, 0.08);
      for (const [py, ph] of [[0.17, 0.2], [0.44, 0.24], [0.76, 0.28]]) { a(wbox(w * 0.36, h * ph, 0.1), m, s * w * 0.23, h * py, 0.16); a(wbox(w * 0.27, h * ph - 0.35, 0.1), MAT.woodDk, s * w * 0.23, h * py, 0.175); a(wbox(w * 0.23, h * ph - 0.5, 0.1), m, s * w * 0.23, h * py, 0.2); } }
    a(wbox(w + 1.2, 0.5, 0.75), MAT.woodWhite, 0, h + 0.3, 0.08); a(wbox(w + 1.7, 0.18, 0.95), MAT.woodWhite, 0, h + 0.62, 0.12);
    a(wbox(w * 0.9, 0.5, 0.06), MAT.gold, 0, 0.35, 0.16); for (const hy of [0.2, 0.5, 0.82]) a(wbox(0.8, 0.14, 0.08), MAT.iron, -w / 2 + 0.4, h * hy, 0.18);
    a(sph(0.17), MAT.gold, w * 0.4, h * 0.46, 0.38); a(cyl(0.22, 0.22, 0.06), MAT.gold, w * 0.4, h * 0.46, 0.2, PI / 2); a(wbox(0.12, 0.4, 0.05), MAT.gold, w * 0.4, h * 0.38, 0.18);
    a(wbox(w + 1.4, 0.3, 1.6), MAT.rock, 0, 0.0, 0.7);
    if (wreath) { for (let k = 0; k < 18; k++) { const q = k / 18 * PI * 2; a(sph(0.24, 7, 5), k % 2 ? MAT.pine : MAT.pine2, Math.cos(q) * 0.72, h * 0.72 + Math.sin(q) * 0.72, 0.4); if (k % 3 === 0) a(sph(0.11, 8, 6), MAT.red, Math.cos(q) * 0.75, h * 0.72 + Math.sin(q) * 0.75, 0.62); }
      for (const s of [-1, 1]) a(sph(0.3, 10, 8), MAT.red, s * 0.3, h * 0.72 - 0.72, 0.6, 0, 0, s * 0.5, [1.1, 0.6, 0.5]); } }
  function windowP(b, x, y, z, w = 2.6, h = 3.4, { shut = null, snow = true } = {}) {   // framed window with mullions, sill, shutters, snow on the sill
    b.add(new THREE.PlaneGeometry(w, h), winM, x, y, z + 0.06);
    for (const s of [-1, 1]) { b.add(wbox(0.24, h + 0.5, 0.3), MAT.woodWhite, x + s * (w / 2 + 0.1), y, z + 0.1); b.add(wbox(w + 0.5, 0.24, 0.3), MAT.woodWhite, x, y + s * (h / 2 + 0.1), z + 0.1);
      if (shut) { b.add(wbox(w * 0.45, h + 0.3, 0.14), shut, x + s * (w * 0.76 + 0.2), y, z + 0.1); for (let k = 0; k < 7; k++) b.add(wbox(w * 0.36, 0.14, 0.1), MAT.woodDk, x + s * (w * 0.76 + 0.2), y - h * 0.42 + k * h * 0.14, z + 0.17); } }
    b.add(wbox(0.1, h, 0.12), MAT.woodWhite, x, y, z + 0.12); for (const q of [-0.17, 0.17]) b.add(wbox(w, 0.1, 0.12), MAT.woodWhite, x, y + h * q, z + 0.12);
    b.add(wbox(w + 0.9, 0.22, 0.7), MAT.woodWhite, x, y - h / 2 - 0.3, z + 0.3); if (snow) b.add(sph(1, 14, 8), MAT.snowTop, x, y - h / 2 - 0.2, z + 0.32, 0, 0, 0, [w / 2 + 0.35, 0.22, 0.36]); }
  const prism = (w, h, d) => { const s = new THREE.Shape(); s.moveTo(-w / 2, 0); s.lineTo(w / 2, 0); s.lineTo(0, h); s.lineTo(-w / 2, 0); const g = new THREE.ExtrudeGeometry(s, { depth: d, bevelEnabled: false }); g.translate(0, 0, -d / 2); return g; };
  function present(b, x, y, z, s, k, ry = 0, sy = 1) { const q = s * 1.02, h = s * sy; const p = (g, m, X, Y, Z, rx = 0, r2 = 0, rz = 0, sc = 1) => { const v = new THREE.Vector3(X, 0, Z).applyAxisAngle(new THREE.Vector3(0, 1, 0), ry); b.add(g, m, x + v.x, y + Y, z + v.z, rx, ry + r2, rz, sc); };
    const rb = [MAT.gold, MAT.red, MAT.white, MAT.green][(k * 7 + 1) % 4];
    p(wbox(s, h, s), papers[k % 8], 0, h / 2, 0); p(wbox(s * 1.05, h * 0.2, s * 1.05), papers[k % 8], 0, h * 0.92, 0); p(wbox(s * 0.16, h * 1.03, s * 1.07), rb, 0, h * 0.515, 0); p(wbox(s * 1.07, h * 1.03, s * 0.16), rb, 0, h * 0.515, 0);
    for (const e of [-1, 1]) { p(new THREE.TorusGeometry(s * 0.17, s * 0.055, 6, 12), rb, e * s * 0.17, h * 1.03 + s * 0.12, 0, 0.3, 0, 0, [1, 0.75, 1.4]); } p(sph(s * 0.08, 8, 6), rb, 0, h * 1.03 + s * 0.1, 0); }

  // ---------- sky, snowfall ----------
  const skyU = { time: { value: 0 }, day: { value: 0 } };
  const sky = new THREE.Mesh(new THREE.SphereGeometry(2400, 48, 24), new THREE.ShaderMaterial({ uniforms: skyU, side: THREE.BackSide, depthWrite: false, fog: false,
    vertexShader: 'varying vec3 vD; void main(){ vD = normalize(position); gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.); }',
    fragmentShader: `uniform float time, day; varying vec3 vD; float h(vec3 p){ return fract(sin(dot(p, vec3(127.1,311.7,74.7)))*43758.5453); }
      void main(){ float y = vD.y; vec3 nTop = vec3(0.012,0.02,0.085), nMid = vec3(0.05,0.05,0.2), nLow = vec3(0.32,0.16,0.34); vec3 dTop = vec3(0.12,0.32,0.75), dMid = vec3(0.42,0.62,0.92), dLow = vec3(1.0,0.72,0.55);
        vec3 a = mix(nTop,dTop,day), b = mix(nMid,dMid,day), c0 = mix(nLow,dLow,day); vec3 c = y > 0.16 ? mix(b,a,smoothstep(0.16,0.7,y)) : mix(c0,b,smoothstep(-0.05,0.16,y));
        float an = atan(vD.x, vD.z); float w = sin(an*5.+time*0.25)*0.05 + sin(an*11.-time*0.4)*0.02; float au = exp(-pow((y-0.36-w)*9.,2.)) * (0.55+0.45*sin(an*46.+sin(an*9.+time)*3.+time*1.4));
        c += (1.-day) * au * mix(vec3(0.05,0.5,0.32), vec3(0.35,0.14,0.6), smoothstep(0.3,0.5,y));
        vec3 q = floor(vD*420.); c += vec3(step(0.9965,h(q))*smoothstep(0.08,0.4,y)*(1.-day)*(0.6+0.4*sin(time*3.+h(q)*40.)));
        vec3 md = normalize(vec3(-0.35,0.42,-0.84)); float m = dot(vD,md); c += (1.-day)*(smoothstep(0.9985,0.9989,m)*vec3(1.3,1.25,1.1) + pow(max(m,0.),60.)*vec3(0.18,0.2,0.32));
        gl_FragColor = vec4(c,1.); }` }));
  sky.renderOrder = -10; scene.add(sky);
  const NSn = 2600, snP = new Float32Array(NSn * 3), snD = Array.from({ length: NSn }, () => [R(), R(), R(), 0.6 + R() * 0.9, R() * 6]);
  const snG = new THREE.BufferGeometry(); snG.setAttribute('position', new THREE.BufferAttribute(snP, 3));
  const snowPts = new THREE.Points(snG, new THREE.PointsMaterial({ color: '#dfe9ff', size: 0.26, map: glowTex, transparent: true, depthWrite: false, opacity: 0.9, fog: false })); snowPts.frustumCulled = false; scene.add(snowPts);
  const sun = new THREE.DirectionalLight('#9db4ff', 0); sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048); Object.assign(sun.shadow.camera, { left: -45, right: 45, top: 45, bottom: -45, near: 1, far: 260 }); sun.shadow.bias = -0.0006; sun.shadow.normalBias = 0.05; scene.add(sun, sun.target);

  // =====================================================================================================  TOWN
  const TN = new THREE.Group(); W.add(TN); const tb = new Batch(TN);
  { const g = new THREE.PlaneGeometry(700, 700, 140, 140).rotateX(-PI / 2), p = g.attributes.position; for (let i = 0; i < p.count; i++) { const x = p.getX(i), z = p.getZ(i), d = Math.hypot(x, z + 5); p.setY(i, d > 72 ? (Math.sin(x * 0.05) * Math.cos(z * 0.06) + 1) * Math.min(7, (d - 72) * 0.09) : 0); } const uv = g.attributes.uv; for (let i = 0; i < uv.count; i++) uv.setXY(i, p.getX(i), p.getZ(i)); g.computeVertexNormals(); mesh(g, MAT.snow, TN, 0, 0, 0, false); }
  for (let k = 0; k < 60; k++) { const a = R() * 6.3, d = 17 + R() * 60; const x = Math.cos(a) * d, z = Math.sin(a) * d; if (z < -10 && z > -42) continue; tb.add(sph(1, 14, 8), MAT.snowTop, x, -0.1, z, 0, a, 0, [2 + R() * 4, 0.3 + R() * 0.7, 1.5 + R() * 3]); }
  // bulbs strung along lines (three groups twinkle)
  const bulbs = []; const addBulbs = (ps) => ps.forEach(p => bulbs.push(p));
  const smokeSp = [];
  function house(x, z, ry, wall, roof, dm_, { w = 15, h = 12, d = 13, signM = null, shut = MAT.woodGrn, bay = false, dx = 0 } = {}) {
    tb.at(x, 0, z, ry); const F = d / 2;
    tb.add(wbox(w, h, d), wall, 0, h / 2, 0); tb.add(wbox(w + 0.5, 1.2, d + 0.5), MAT.rock, 0, 0.6, 0);
    for (const s of [-1, 1]) { tb.add(wbox(0.7, h, 0.35), MAT.woodDk, s * (w / 2 - 0.2), h / 2, F + 0.05); for (let k = 0; k < 6; k++) tb.add(wbox(k % 2 ? 1.1 : 0.8, 0.8, 0.5), MAT.rock, s * (w / 2 - 0.3), 1.8 + k * 0.85, F + 0.05); }
    tb.add(wbox(w, 0.5, 0.35), MAT.woodDk, 0, 7.4, F + 0.05); tb.add(wbox(w, 0.5, 0.35), MAT.woodDk, 0, h - 0.2, F + 0.05);
    for (const s of [-1, 1]) tb.add(wbox(0.4, 4.6, 0.3), MAT.woodDk, s * w * 0.41, 9.7, F + 0.04, 0, 0, s * 0.55);
    // roof, a thick snow blanket, barge boards, icicles, chimney
    const rh = w * 0.52; tb.add(prism(w + 2.4, rh, d + 2.2), roof, 0, h, 0); tb.add(prism(w - 0.6, rh - 1.2, 0.2), wall, 0, h, F + 1.1);
    const sl = Math.hypot(w / 2 + 1.2, rh), an = Math.atan2(rh, w / 2 + 1.2);
    for (const s of [-1, 1]) { tb.add(wbox(sl * 0.97, 0.7, d + 2.5), MAT.snowTop, s * (w / 4 + 0.6 + 0.25), h + rh / 2 + 0.45, 0, 0, 0, -s * an); tb.add(wbox(sl, 0.7, 0.3), MAT.woodWhite, s * (w / 4 + 0.6), h + rh / 2 - 0.1, F + 1.25, 0, 0, -s * an);
      for (let k = 0; k < 13; k++) { const u = k / 12; const px = s * lerp(w / 2 + 1.1, 0.3, u), py = h + rh * u - 0.55; addBulbs([new THREE.Vector3(px, py - 0.1, F + 1.5).applyMatrix4(tb.base)]); if (k % 2) tb.add(new THREE.ConeGeometry(0.13, 0.9 + R() * 1.1, 6), MAT.ice, px, py - 0.55, F + 1.25, PI); } }
    tb.add(wbox(2, 6, 2), MAT.brick, w * 0.28, h + rh * 0.7, -1.5); tb.add(wbox(2.5, 0.5, 2.5), MAT.rock, w * 0.28, h + rh * 0.7 + 3, -1.5); tb.add(sph(1.3, 12, 8), MAT.snowTop, w * 0.28, h + rh * 0.7 + 3.25, -1.5, 0, 0, 0, [1, 0.35, 1]);
    const ch = new THREE.Vector3(w * 0.28, h + rh * 0.7 + 4, -1.5).applyMatrix4(tb.base); smokeSp.push(ch);
    door(tb, dm_, dx, 0.15, F + 0.15); tb.add(sph(1, 14, 8), MAT.snowTop, dx, 7.05, F + 0.4, 0, 0, 0, [2.4, 0.28, 0.6]);
    for (const s of [-1, 1]) { if (!(bay && s * dx < 0)) if (Math.abs(s * w * 0.32 - dx) > 3) windowP(tb, s * w * 0.32, 4.3, F, 2.5, 3.2, { shut }); windowP(tb, s * w * 0.26, 9.9, F, 2.2, 2.8, { shut }); }
    { const lx = dx + 2.75; tb.add(wbox(0.1, 0.1, 0.9), MAT.iron, lx, 5.9, F + 0.5); tb.add(wbox(0.5, 0.75, 0.5), MAT.warm, lx, 5.2, F + 0.9); tb.add(new THREE.ConeGeometry(0.5, 0.4, 4), MAT.iron, lx, 5.75, F + 0.9, 0, PI / 4); const lp = new THREE.Vector3(lx, 5.2, F + 1.1).applyMatrix4(tb.base); lampSp.push(sprite('#ffb860', 3.4, TN, lp.toArray(), 0.5)); }
    if (signM) { tb.add(wbox(8.4, 1.9, 0.4), MAT.woodDk, 0, 7.9, F + 0.45); tb.add(new THREE.PlaneGeometry(8, 1.6), signM, 0, 7.9, F + 0.68); tb.add(sph(1, 14, 8), MAT.snowTop, 0, 8.9, F + 0.45, 0, 0, 0, [4.2, 0.26, 0.35]); }
    tb.at(0, 0, 0); }
  const lampSp = [];
  house(BAKERY[0], BAKERY[1], 0, MAT.plCream, MAT.roofR, MAT.woodRed, { signM: sign('BAKERY', '#5a2a18', '#ffe0a0'), shut: MAT.woodRed });
  house(TOYSHOP[0], TOYSHOP[1], 0, MAT.plBlue, MAT.roofB, MAT.woodGrn, { w: 19, signM: sign('TOY SHOP', '#8a1424', '#ffe9c0'), bay: true, dx: 6.2 });
  house(SCHOOL[0], SCHOOL[1], 0, MAT.brick, MAT.roofG, MAT.woodBlu, { w: 18, h: 13, signM: sign('SCHOOL', '#1c3a2c', '#f0f0e0'), shut: MAT.woodWhite });
  house(POST[0], POST[1], 0, MAT.plPink, MAT.roofR, MAT.woodBlu, { signM: sign('POST', '#1c2f6a', '#ffe0a0'), shut: MAT.woodBlu });
  const wl = [MAT.plGreen, MAT.plCream, MAT.brick, MAT.plBlue, MAT.plPink], rf = [MAT.roofB, MAT.roofR, MAT.roofG], dr = [MAT.woodRed, MAT.woodBlu, MAT.woodGrn];
  for (let k = 0; k < 7; k++) house(-66 + k * 22, 44, PI, wl[k % 5], rf[k % 3], dr[k % 3]);
  for (let k = 0; k < 7; k++) house(-72 + k * 24, -52, 0, wl[(k + 2) % 5], rf[(k + 1) % 3], dr[k % 3], { h: 15 });
  for (const s of [-1, 1]) for (let k = 0; k < 2; k++) house(s * 78, 2 + k * 22, -s * PI / 2, wl[(k + 1 + (s > 0)) % 5], rf[k], dr[k]);
  // the bay window of the toy shop: a lit glass case with toys
  { const [bx, by, bz] = BAY; const x = bx - 2.4, w = 9.6, z0 = TOYSHOP[1] + 6.5, z1 = z0 + 4.6, zc = (z0 + z1) / 2, H = 7.0;
    tb.add(wbox(w, by, z1 - z0), MAT.woodGrn, x, by / 2, zc); for (let k = 0; k < 4; k++) { tb.add(wbox(1.9, 1.0, 0.12), MAT.woodDk, x - 3.45 + k * 2.3, 0.85, z1 + 0.03); tb.add(wbox(1.6, 0.72, 0.14), MAT.woodGrn, x - 3.45 + k * 2.3, 0.85, z1 + 0.06); }
    tb.add(wbox(w + 0.6, 0.22, z1 - z0 + 0.5), MAT.woodWhite, x, by, zc); tb.add(wbox(w + 0.8, 0.7, z1 - z0 + 0.6), MAT.woodGrn, x, by + H, zc); tb.add(wbox(w + 0.5, 0.35, z1 - z0 + 0.4), MAT.snowTop, x, by + H + 0.45, zc);
    for (const s of [-1, 1]) tb.add(wbox(0.35, H, 0.35), MAT.woodWhite, x + s * w / 2, by + H / 2, z1); tb.add(wbox(w, H, 0.2), papers[0], x, by + H / 2, z0 + 0.15);
    const gl = mesh(new THREE.PlaneGeometry(w, H), MAT.glass, TN, x, by + H / 2, z1 + 0.05, false); for (const s of [-1, 1]) { const g2 = mesh(new THREE.PlaneGeometry(z1 - z0, H), MAT.glass, TN, x + s * w / 2, by + H / 2, zc, false); g2.rotation.y = PI / 2; }
    for (let k = 0; k < 3; k++) present(tb, x - 3.6 + k * 0.9, by + 0.1 + (k === 1 ? 1.35 : 0), z1 - 1.6 - (k % 2) * 0.6, 1.3, k + 1, 0.3 * k); present(tb, x + 0.2, by + 0.1, z0 + 1.2, 1.6, 4); 
    tb.add(sph(0.7), papers[3], x + 0.6, by + 0.8, z1 - 1.0); tb.add(cyl(0.8, 0.8, 1.0, 20), papers[2], x - 1.2, by + 0.6, z1 - 1.1); tb.add(new THREE.TorusGeometry(0.8, 0.06, 6, 20), MAT.gold, x - 1.2, by + 1.1, z1 - 1.1, PI / 2);
    for (let k = 0; k < 15; k++) addBulbs([new THREE.Vector3(x - w / 2 + k * w / 14, by + H - 0.55 - Math.sin(k * 1.35) * 0.2, z1 + 0.2)]);
    TN.userData.bayL = plight('#ffd890', 16, 18, TN, [x + 1, by + H - 1.2, z1 - 1]); }
  // the big tree in the middle of the square
  { const [x, z] = TREE; tb.add(cyl(1.3, 1.7, 5), MAT.woodDk, x, 2.5, z);
    for (let k = 0; k < 7; k++) { const r = 11 - k * 1.45, y = 6 + k * 4.0; const g = new THREE.ConeGeometry(r, 7.2, 22, 3), p = g.attributes.position; for (let i = 0; i < p.count; i++) { const a = Math.atan2(p.getZ(i), p.getX(i)); const q = 1 + 0.13 * Math.sin(a * 9 + k) * (p.getY(i) < 0 ? 1 : 0.3); p.setX(i, p.getX(i) * q); p.setZ(i, p.getZ(i) * q); } g.computeVertexNormals();
      tb.add(g, k % 2 ? MAT.pine : MAT.pine2, x, y + 1, z); for (let j = 0; j < 8; j++) { const a = j / 8 * PI * 2 + k * 0.6; tb.add(sph(1, 10, 6), MAT.snowTop, x + Math.cos(a) * r * 0.8, y - 1.0, z + Math.sin(a) * r * 0.8, 0, -a, -0.5, [1.5, 0.35, 1.2]); }
      for (let j = 0; j < 15; j++) { const a = j / 15 * PI * 2 + k * 0.35; addBulbs([new THREE.Vector3(x + Math.cos(a) * r * 0.97, y - 2.2 + Math.sin(j) * 0.3, z + Math.sin(a) * r * 0.97)]); if (j % 2) tb.add(sph(0.55, 12, 8), [MAT.red, MAT.gold, papers[3]][j % 3], x + Math.cos(a) * r * 0.86, y - 1.2, z + Math.sin(a) * r * 0.86); } }
    const sh = new THREE.Shape(); for (let k = 0; k < 10; k++) { const a = PI / 2 + k * PI / 5, r = k % 2 ? 1.0 : 2.5; sh[k ? 'lineTo' : 'moveTo'](Math.cos(a) * r, Math.sin(a) * r); } mesh(new THREE.ExtrudeGeometry(sh, { depth: 0.6, bevelSize: 0.15, bevelThickness: 0.15 }), glowM('#ffd050', 2.0), TN, x, 37.2, z, false); sprite('#ffd070', 12, TN, [x, 37.2, z], 0.6);
    for (let k = 0; k < 16; k++) { const a = k / 16 * PI * 2; present(tb, x + Math.cos(a) * (8 + (k % 3)), 0, z + Math.sin(a) * (8 + (k % 3)), 1.6 + (k % 4) * 0.5, k, a, 0.7 + (k % 3) * 0.3); } }
  // lamp posts with snow caps and garlands, benches, snowmen, sledges, a fence, pines, mountains
  for (const [x, z] of [[-12, -13], [12, -13], [-38, -11], [38, -11], [-14, 22], [14, 22], [-40, 24], [40, 24], [-62, -8], [62, -8]]) { tb.add(cyl(0.18, 0.3, 9, 10), MAT.iron, x, 4.5, z); tb.add(cyl(0.6, 0.75, 0.9, 10), MAT.iron, x, 0.45, z); tb.add(wbox(1, 1.5, 1), MAT.warm, x, 9.7, z); for (const a of [0.5, 2.07, 3.64, 5.21]) tb.add(wbox(0.12, 1.7, 0.12), MAT.iron, x + Math.cos(a + 0.28) * 0.7, 9.7, z + Math.sin(a + 0.28) * 0.7); tb.add(new THREE.ConeGeometry(1.0, 0.8, 4), MAT.iron, x, 10.85, z, 0, PI / 4); tb.add(sph(0.8, 12, 8), MAT.snowTop, x, 11.05, z, 0, 0, 0, [1, 0.45, 1]);
    lampSp.push(sprite('#ffb860', 6, TN, [x, 9.7, z], 0.6)); for (let k = 0; k < 14; k++) tb.add(sph(0.22, 6, 5), k % 2 ? MAT.pine : MAT.pine2, x + Math.cos(k * 1.1) * 0.3, 1.4 + k * 0.5, z + Math.sin(k * 1.1) * 0.3); for (const s of [-1, 1]) tb.add(sph(0.36, 10, 8), MAT.red, x + s * 0.36, 7.8, z + 0.35, 0, 0, s * 0.5, [1.1, 0.6, 0.5]); }
  for (const [x, z, s, ry] of [[-9.5, -7, 1.0, 0.4], [33, 3, 1.15, -0.5], [-34, 6, 0.9, 0.6]]) { tb.at(x, 0, z, ry, s); for (const [y, r] of [[1.4, 1.6], [3.6, 1.15], [5.3, 0.8]]) tb.add(sph(r, 24, 16), MAT.snowTop, 0, y, 0); tb.add(new THREE.ConeGeometry(0.15, 0.9, 10), std('#ff8a20'), 0, 5.3, 1.1, PI / 2); for (const e of [-1, 1]) { tb.add(sph(0.1, 8, 6), MAT.black, e * 0.27, 5.6, 0.72); tb.add(cyl(0.06, 0.08, 2.4, 6), MAT.woodDk, e * 1.9, 4.2, 0, 0, 0, -e * 1.1); }
    for (let k = -2; k <= 2; k++) tb.add(sph(0.07, 6, 5), MAT.black, k * 0.13, 4.95 + k * k * 0.03, 0.73); for (let k = 0; k < 3; k++) tb.add(sph(0.12, 8, 6), MAT.black, 0, 3.2 + k * 0.4, 1.12); tb.add(cyl(1.0, 1.0, 0.1, 20), MAT.black, 0, 5.95, 0); tb.add(cyl(0.62, 0.66, 1.1, 20), MAT.black, 0, 6.5, 0); tb.add(cyl(0.68, 0.68, 0.22, 20), MAT.red, 0, 6.15, 0); tb.add(new THREE.TorusGeometry(0.85, 0.2, 8, 20), papers[1], 0, 4.55, 0, PI / 2); tb.at(0, 0, 0); }
  for (let k = 0; k < 34; k++) { const x = -68 + k * 4.1; if (Math.abs(x) < 6 ) continue; tb.add(wbox(0.35, 1.7, 0.25), MAT.woodWhite, x, 0.85, 27); tb.add(wbox(4.1, 0.22, 0.14), MAT.woodWhite, x, 1.2, 27); tb.add(wbox(4.1, 0.22, 0.14), MAT.woodWhite, x, 0.6, 27); tb.add(sph(0.3, 8, 6), MAT.snowTop, x, 1.75, 27, 0, 0, 0, [1, 0.5, 0.8]); }
  for (let k = 0; k < 90; k++) { const a = k / 90 * PI * 2 + R() * 0.05, d = 96 + R() * 70, s = 1.2 + R() * 1.5; const x = Math.cos(a) * d, z = Math.sin(a) * d; tb.at(x, 0, z, a, s); tb.add(cyl(0.5, 0.7, 3, 7), MAT.woodDk, 0, 1.5, 0); for (let j = 0; j < 4; j++) { tb.add(new THREE.ConeGeometry(4 - j * 0.8, 4.4, 9), MAT.pine, 0, 4 + j * 2.4, 0, 0, j); tb.add(new THREE.ConeGeometry(3.0 - j * 0.65, 2.3, 9), MAT.snowTop, 0, 5.15 + j * 2.4, 0, 0, j); } tb.at(0, 0, 0); }
  for (let k = 0; k < 22; k++) { const a = k / 22 * PI * 2, d = 520 + R() * 160, h = 130 + R() * 150; const x = Math.cos(a) * d, z = Math.sin(a) * d; tb.add(new THREE.ConeGeometry(120, h, 7), MAT.rock, x, h / 2 - 8, z, 0, R() * 3); tb.add(new THREE.ConeGeometry(120 * 0.52, h * 0.52, 7), MAT.snowTop, x, h * 0.75 - 5, z, 0, R() * 3); }
  const townL = [[-24, 6, -12, '#ffb060'], [24, 9, -8, '#ffd080'], [-52, 6, -12, '#ffb060'], [0, 12, -18, '#ffc070'], [0, 10, 24, '#ffa860']].map(([x, y, z, c]) => plight(c, 130, 42, TN, [x, y, z]));
  // bulbs
  const bulbI = bulbM.map((m, g) => { const l = bulbs.filter((_, i) => i % 5 === g); const o = inst(bulbG, m, l.length, TN); l.forEach((p, k) => put(o, k, p.x, p.y, p.z, 0, 0, 0, Math.hypot(p.x - TREE[0], p.z - TREE[1]) < 14 ? 1.9 : 1.15)); return o; });
  tb.flush();
  const smokes = []; for (const p of smokeSp.slice(0, 12)) for (let k = 0; k < 5; k++) { const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: glowTex, color: '#8a90b0', transparent: true, opacity: 0.3, depthWrite: false })); s.userData = { p, k }; TN.add(s); smokes.push(s); }

  // =====================================================================================================  TUNNEL
  const TU = new THREE.Group(); W.add(TU);
  const tunT = canvasTex(1024, 1024, (g, w) => { const cs = ['#c8142c', '#fff2e0', '#1c7a44', '#fff2e0']; for (let k = 0; k < 8; k++) { g.fillStyle = cs[k % 4]; g.beginPath(); g.moveTo(k * 128, 0); g.lineTo(k * 128 + 128, 0); g.lineTo(k * 128 + 128 + 1024, w); g.lineTo(k * 128 + 1024, w); g.fill(); g.beginPath(); g.moveTo(k * 128 - 1024, 0); g.lineTo(k * 128 - 896, 0); g.lineTo(k * 128 + 128, w); g.lineTo(k * 128, w); g.fill(); }
    for (let k = 0; k < 70; k++) { const x = R() * w, y = R() * w, r = 14 + R() * 18; g.fillStyle = '#ffd860'; g.beginPath(); for (let j = 0; j < 10; j++) { const a = j * PI / 5, q = j % 2 ? r * 0.4 : r; g.lineTo(x + Math.cos(a) * q, y + Math.sin(a) * q); } g.fill(); } });
  tunT.wrapS = tunT.wrapT = THREE.RepeatWrapping; tunT.repeat.set(1, 5);
  const tun = mesh(new THREE.CylinderGeometry(9, 9, 260, 40, 1, true), new THREE.MeshStandardMaterial({ map: tunT, side: THREE.BackSide, roughness: 0.45, emissive: '#ffffff', emissiveMap: tunT, emissiveIntensity: 0.22 }), TU, TUN.x, 0, 0, false);
  const tunB = new Batch(TU); const tunP = []; for (let k = 0; k < 26; k++) { const g = new THREE.Group(); TU.add(g); const b = new Batch(g); present(b, 0, -0.6, 0, 1 + R(), k); b.flush(false); g.userData = { a: R() * 6.3, r: 4.5 + R() * 3, y: R(), k }; tunP.push(g); }
  const tunL = plight('#ffe0b0', 110, 60, TU, [TUN.x, 6, 0]);

  // =====================================================================================================  FACTORY
  const FC = new THREE.Group(); W.add(FC); const fb = new Batch(FC); const FX = FAC.x;
  const [winWall, winWall2] = ['#7a8cff', '#ffb070'].map(c => new THREE.MeshBasicMaterial({ color: new THREE.Color(c).multiplyScalar(0.75), map: canvasTex(64, 128, (g, w, h) => { const q = g.createLinearGradient(0, 0, 0, h); q.addColorStop(0, '#ffffff'); q.addColorStop(1, '#888888'); g.fillStyle = q; g.fillRect(0, 0, w, h); }) }));
  const FW = 110, FZ0 = -110, FZ1 = 120, FH = 96;
  { const m = new THREE.MeshStandardMaterial({ map: checkT('#7a1424', '#e8d8c0'), roughness: 0.28 }); m.map.repeat.set(0.09, 0.09); fb.at(FX, 0, 0);
    for (const [x0, x1] of [[-FW, -29], [-17, 17], [29, FW]]) fb.add(wbox(x1 - x0, 1, FZ1 - FZ0), m, (x0 + x1) / 2, -0.5, (FZ0 + FZ1) / 2); }
  for (const s of [-1, 1]) { fb.add(wbox(2, FH, FZ1 - FZ0), MAT.brickD, s * (FW + 1), FH / 2, (FZ0 + FZ1) / 2); for (let k = 0; k < 9; k++) { const z = FZ0 + 14 + k * 25; fb.add(wbox(4, FH, 4), MAT.iron, s * (FW - 1), FH / 2, z); fb.add(new THREE.PlaneGeometry(14, 26), [winWall, winWall2][k % 2], s * (FW - 0.1), 50, z + 12, 0, -s * PI / 2); for (const q of [-1, 0, 1]) fb.add(wbox(0.6, 26, 0.6), MAT.iron, s * (FW - 0.4), 50, z + 12 + q * 4.6); for (const q of [-1, 0, 1]) fb.add(wbox(0.6, 0.6, 14), MAT.iron, s * (FW - 0.4), 50 + q * 8, z + 12); } }
  fb.add(wbox(FW * 2, FH, 2), MAT.brickD, 0, FH / 2, FZ0 - 1); fb.add(wbox(FW * 2, FH, 2), MAT.brickD, 0, FH / 2, FZ1 + 1); fb.add(wbox(FW * 2, 1, FZ1 - FZ0), MAT.black, 0, FH + 0.5, 5);
  for (let k = 0; k < 10; k++) { const z = FZ0 + 10 + k * 24; fb.add(wbox(FW * 2, 2.2, 1.4), MAT.iron, 0, FH - 4, z); fb.add(wbox(FW * 2, 1, 1), MAT.iron, 0, FH - 12, z); for (let j = -9; j <= 9; j++) fb.add(wbox(0.8, 11, 0.8), MAT.iron, j * 11, FH - 8, z, 0, 0, (j % 2 ? 1 : -1) * 0.75); }
  // toy-block skyscrapers on both sides: the factory is a city
  const letT = 'TOYSGIFT'.split('').map((c, k) => { const cs = ['#d8283c', '#2a7ad0', '#28a050', '#f0a820']; return new THREE.MeshStandardMaterial({ roughness: 0.4, map: canvasTex(256, 256, g => { g.fillStyle = '#f4e4c4'; g.fillRect(0, 0, 256, 256); g.strokeStyle = cs[k % 4]; g.lineWidth = 26; g.strokeRect(20, 20, 216, 216); g.fillStyle = cs[k % 4]; g.font = FONT(800, 150); g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(c, 128, 138); }) }); });
  const towerWin = [], dru = [papers[0], papers[3], papers[2], papers[4]];
  for (const s of [-1, 1]) for (let k = 0; k < 16; k++) { const x = s * (44 + (k % 3) * 20 + R() * 5), z = FZ0 + 18 + k * 13.5, n = 2 + Math.floor(R() * 5); let y = 0; const w = 9 + R() * 4;
    for (let j = 0; j < n; j++) { const h = w * (0.8 + R() * 0.3), ry = (R() - 0.5) * 0.4; if (R() < 0.62) fb.add(new THREE.BoxGeometry(w, h, w), letT[Math.floor(R() * 8)], x, y + h / 2, z, 0, ry); else { fb.add(cyl(w * 0.55, w * 0.55, h, 26), dru[j % 4], x, y + h / 2, z); for (const q of [0.04, 0.96]) fb.add(cyl(w * 0.58, w * 0.58, h * 0.08, 26), MAT.gold, x, y + h * q, z); }
      for (let q = 0; q < 5; q++) towerWin.push([x + (q - 2) * w * 0.17, y + h * (0.12 + R() * 0.76), z + w * 0.56 + 0.2]); y += h; }
    if (k % 2) fb.add(new THREE.ConeGeometry(w * 0.66, w * 1.1, 24), [papers[5], papers[6], papers[7]][k % 3], x, y + w * 0.55, z); else { fb.add(sph(w * 0.4), MAT.red, x, y + w * 0.35, z); } }
  { const o = inst(new THREE.BoxGeometry(0.9, 1.1, 0.12), glowM('#ffcf70', 1.6), towerWin.length, FC); towerWin.forEach((p, k) => put(o, k, FX + p[0], p[1], p[2])); }
  // rivers of glitter
  const rivU = { time: { value: 0 } };
  const rivM = new THREE.ShaderMaterial({ uniforms: rivU, vertexShader: 'varying vec2 vU; void main(){ vU = vec2(position.x, position.z); gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.); }',
    fragmentShader: `uniform float time; varying vec2 vU; float h(vec2 p){ return fract(sin(dot(p, vec2(127.1,311.7)))*43758.5453); } float n(vec2 p){ vec2 i=floor(p), f=fract(p); f=f*f*(3.-2.*f); return mix(mix(h(i),h(i+vec2(1,0)),f.x), mix(h(i+vec2(0,1)),h(i+vec2(1,1)),f.x), f.y); }
      void main(){ vec2 p = vU + vec2(sin(vU.y*0.3+time)*0.5, -time*7.); float a = n(p*vec2(0.5,0.16)), b = n(p*vec2(1.3,0.4)+4.);
        vec3 c = mix(vec3(0.35,0.03,0.32), vec3(0.75,0.22,0.55), a); c = mix(c, vec3(0.95,0.6,0.25), smoothstep(0.55,0.85,b)*0.7);
        vec2 q = floor(p*6.); float s = step(0.86,h(q))*pow(0.5+0.5*sin(time*9.+h(q+3.)*50.),4.); vec3 sc = 0.6+0.6*cos(6.28*(h(q+7.)+vec3(0.,.33,.67))); c += sc*s*1.7; gl_FragColor = vec4(c,1.); }` });
  for (const s of [-1, 1]) { mesh(new THREE.PlaneGeometry(12, FZ1 - FZ0, 1, 1).rotateX(-PI / 2), rivM, FC, FX + s * 23, -0.7, 5, false); for (const e of [-1, 1]) fb.add(wbox(0.9, 0.8, FZ1 - FZ0), MAT.gold, s * 23 + e * 6.2, 0.15, 5); for (let k = 0; k < 24; k++) fb.add(sph(0.5, 10, 8), MAT.red, s * 23 + 6.2, 0.8, FZ0 + 5 + k * 9.5); }
  const NG = 700, gP = new Float32Array(NG * 3), gC = new Float32Array(NG * 3), gD = Array.from({ length: NG }, () => [(R() > 0.5 ? 1 : -1) * (23 + (R() - 0.5) * 11), R(), R(), R() * 6]); const cc = new THREE.Color();
  for (let k = 0; k < NG; k++) { cc.setHSL(R(), 0.8, 0.65); gC.set([cc.r, cc.g, cc.b], k * 3); } const gG = new THREE.BufferGeometry(); gG.setAttribute('position', new THREE.BufferAttribute(gP, 3)); gG.setAttribute('color', new THREE.BufferAttribute(gC, 3));
  const glit = new THREE.Points(gG, new THREE.PointsMaterial({ size: 0.55, map: glowTex, vertexColors: true, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending })); glit.frustumCulled = false; FC.add(glit);
  // the conveyor belt: frame, rollers, moving slats, warning stripes, legs
  const beltT = canvasTex(128, 256, (g, w, h) => { g.fillStyle = '#26262e'; g.fillRect(0, 0, w, h); g.fillStyle = '#3c3c48'; for (let k = 0; k < 4; k++) g.fillRect(0, k * 64 + 4, w, 42); g.fillStyle = '#e8b020'; for (let k = 0; k < 4; k++) { g.beginPath(); g.moveTo(44, k * 64 + 34); g.lineTo(64, k * 64 + 14); g.lineTo(84, k * 64 + 34); g.fill(); } }); beltT.wrapS = beltT.wrapT = THREE.RepeatWrapping; beltT.repeat.set(1, 26);
  const BZ0 = MACHZ, BZ1 = 70, BL = BZ1 - BZ0; mesh(new THREE.PlaneGeometry(8, BL).rotateX(-PI / 2), new THREE.MeshStandardMaterial({ map: beltT, roughness: 0.55 }), FC, FX, BELT, (BZ0 + BZ1) / 2);
  fb.add(wbox(7.6, 1.2, BL), MAT.iron, 0, BELT - 0.75, (BZ0 + BZ1) / 2); for (const s of [-1, 1]) { fb.add(wbox(0.6, 1.5, BL), MAT.red, s * 4.35, BELT - 0.5, (BZ0 + BZ1) / 2); fb.add(wbox(0.14, 0.4, BL), MAT.gold, s * 4.7, BELT - 0.4, (BZ0 + BZ1) / 2); for (let k = 0; k < 17; k++) { const z = BZ0 + 3 + k * 8; fb.add(wbox(0.8, BELT, 0.8), MAT.steel, s * 4.1, BELT / 2, z); for (let j = 0; j < 3; j++) fb.add(sph(0.12, 8, 6), MAT.steel, s * 4.7, BELT - 0.95, z + j * 2.4); } }
  const rolls = []; for (let k = 0; k < 26; k++) { const o = mesh(cyl(0.45, 0.45, 9.2, 12).rotateZ(PI / 2), MAT.steel, FC, FX, BELT - 0.62, BZ0 + 2 + k * 5); rolls.push(o); }
  const beltP = []; for (let k = 0; k < 9; k++) { const g = new THREE.Group(); FC.add(g); const b = new Batch(g); present(b, 0, 0, 0, 2.0 + (k % 3) * 0.7, k, 0.2 * k, 0.8 + (k % 2) * 0.4); b.flush(); beltP.push(g); }
  // steel arms: a gantry over the belt with a riveted piston and a gift-stamp head
  const armO = ARMZ.map((z, k) => { for (const s of [-1, 1]) { fb.add(wbox(1.8, 26, 1.8), MAT.iron, s * 7.4, 13, z); fb.add(wbox(2.8, 1.2, 2.8), MAT.steel, s * 7.4, 0.6, z); for (let j = 0; j < 8; j++) fb.add(sph(0.18, 8, 6), MAT.gold, s * 7.4, 2 + j * 3, z + 0.95); fb.add(cyl(0.35, 0.35, 22, 10), MAT.copper, s * 8.9, 12, z); }
    fb.add(wbox(18, 3, 3.4), MAT.iron, 0, 26, z); fb.add(new THREE.PlaneGeometry(16.6, 1.6), MAT.caneW, 0, 26, z + 1.72); fb.add(cyl(2.4, 2.4, 5, 20), MAT.copper, 0, 28.5, z); for (let j = 0; j < 8; j++) fb.add(sph(0.22, 8, 6), MAT.gold, Math.cos(j * PI / 4) * 2.45, 29, z + Math.sin(j * PI / 4) * 2.45);
    const G = new THREE.Group(); G.position.set(FX, 0, z); FC.add(G); const b = new Batch(G); b.add(cyl(0.9, 0.9, 24, 16), MAT.steel, 0, 15, 0); for (let j = 0; j < 5; j++) b.add(cyl(1.15, 1.15, 0.5, 16), MAT.iron, 0, 5 + j * 1.6, 0); b.add(wbox(7.4, 2.2, 4.4), MAT.steel, 0, 2.6, 0); b.add(wbox(7.8, 0.7, 4.8), MAT.red, 0, 1.3, 0); b.add(wbox(7.2, 0.9, 4.2), MAT.iron, 0, 0.5, 0);
    for (const s of [-1, 1]) for (let j = 0; j < 4; j++) b.add(sph(0.24, 8, 6), MAT.gold, -2.7 + j * 1.8, 2.6 + s * 0.6, 2.25); b.add(new THREE.PlaneGeometry(7.0, 0.7), MAT.caneW, 0, 1.3, 2.42); b.flush(); return G; });
  // the wrapping machine: a giant hungry face with a mouth at belt level
  { const z = MACHZ - 9; fb.add(wbox(13, 44, 18), MAT.woodRed, -12, 22, z); fb.add(wbox(13, 44, 18), MAT.woodRed, 12, 22, z); fb.add(wbox(12, 29, 18), MAT.woodRed, 0, 29.5, z); fb.add(wbox(12, BELT - 0.4, 18), MAT.iron, 0, BELT / 2 - 0.2, z);
    fb.add(wbox(39, 1.6, 20), MAT.gold, 0, 44.6, z); fb.add(wbox(39, 1.6, 20), MAT.gold, 0, 0.8, z - 0.6); for (const s of [-1, 1]) { fb.add(wbox(1.4, 44, 1), MAT.gold, s * 18, 22, z + 9.2); for (let k = 0; k < 12; k++) fb.add(sph(0.35, 10, 8), MAT.gold, s * 16.2, 3 + k * 3.5, z + 9.1);
      fb.add(new THREE.TorusGeometry(4.6, 0.9, 12, 32), MAT.gold, s * 8.6, 29, z + 9.2); fb.add(wbox(9.6, 1.6, 1.4), MAT.iron, s * 8.6, 35, z + 10, 0, 0, s * 0.35); fb.add(cyl(1.4, 1.7, 26, 14), MAT.copper, s * 14, 57, z - 4); fb.add(cyl(2.2, 2.2, 1.4, 14), MAT.gold, s * 14, 70, z - 4);
      for (let k = 0; k < 4; k++) fb.add(new THREE.TorusGeometry(1.5, 0.3, 8, 18), MAT.gold, s * 14, 48 + k * 6, z - 4, PI / 2); fb.add(cyl(0.6, 0.6, 30, 10), MAT.copper, s * 20.5, 18, z + 5); }
    fb.add(wbox(1.4, 16, 1.6), MAT.steel, -6.6, 9.5, z + 9.2); fb.add(wbox(1.4, 16, 1.6), MAT.steel, 6.6, 9.5, z + 9.2); fb.add(wbox(14.6, 1.8, 1.6), MAT.steel, 0, 16.4, z + 9.2); fb.add(wbox(11.8, 12.6, 0.4), MAT.black, 0, 9.4, z - 8.4);
    for (const e of [-1, 1]) for (let k = 0; k < 2; k++) { fb.add(sph(3.2, 18, 12), MAT.red, e * (4.8 + k * 0.2), 49.5, z, 0, 0, e * 0.45, [1.7, 0.95, 0.75]); } fb.add(sph(2.0), MAT.gold, 0, 48.6, z + 1); for (const e of [-1, 1]) fb.add(wbox(2.8, 9, 0.6), MAT.red, e * 4, 43, z + 9.6, 0, 0, e * 0.35); }
  const machEye = glowM('#ffb020', 1.8), machIn = new THREE.MeshBasicMaterial({ color: new THREE.Color(1.5, 0.28, 0.08) }); const mEyes = [-1, 1].map(s => { const g = new THREE.Group(); g.position.set(FX + s * 8.6, 29, MACHZ + 0.5); FC.add(g); mesh(new THREE.CircleGeometry(4.4, 32), machEye, g, 0, 0, -0.3, false); const p = mesh(new THREE.CircleGeometry(1.7, 24), MAT.black, g, 0, 0, 0.1, false); g.userData.p = p; return g; });
  mesh(new THREE.PlaneGeometry(11.6, 12), machIn, FC, FX, 9.4, MACHZ - 12, false); const machL = plight('#ff5a20', 160, 46, FC, [FX, 9, MACHZ + 4]);
  const teethG = (() => { const l = []; for (let k = 0; k < 5; k++) l.push(new THREE.ConeGeometry(1.15, 4.4, 4).rotateY(PI / 4).rotateX(PI).translate(-4.7 + k * 2.35, 0, 0).toNonIndexed()); return mergeGeometries(l); })();
  const mTeeth = mesh(teethG, MAT.steel, FC, FX, 14, MACHZ + 0.6), mTeeth2 = mesh(teethG.clone().rotateZ(PI), MAT.steel, FC, FX, 4.6, MACHZ + 0.6); const paperRoll = [-1, 1].map(s => { const o = mesh(cyl(3.6, 3.6, 9, 28), papers[s > 0 ? 0 : 6], FC, FX + s * 23.5, 12, MACHZ - 4); fb.add(cyl(0.6, 0.6, 14, 10), MAT.steel, s * 23.5, 12, MACHZ - 4); return o; });
  // gears on the machine and walls
  const gearG = (r, n, d) => { const s = new THREE.Shape(); for (let k = 0; k < n * 4; k++) { const a = k / (n * 4) * PI * 2, q = k % 4 < 2 ? r : r * 0.82; s[k ? 'lineTo' : 'moveTo'](Math.cos(a) * q, Math.sin(a) * q); } for (let j = 0; j < 5; j++) { const h = new THREE.Path(); h.absarc(Math.cos(j * 1.2566) * r * 0.48, Math.sin(j * 1.2566) * r * 0.48, r * 0.17, 0, PI * 2); s.holes.push(h); } return new THREE.ExtrudeGeometry(s, { depth: d, bevelEnabled: true, bevelSize: 0.1, bevelThickness: 0.1, bevelSegments: 1 }); };
  const gears = []; for (const [x, y, z, r, m, v] of [[-21, 30, MACHZ + 0.5, 5, MAT.gold, 1], [-27.6, 25.5, MACHZ + 0.5, 3.4, MAT.copper, -1.45], [21, 31, MACHZ + 0.5, 5, MAT.copper, -1], [28, 28, MACHZ + 0.5, 3.6, MAT.gold, 1.4], [0, 38, MACHZ + 0.4, 3.0, MAT.gold, 1.2], [-60, 66, FZ0 + 1, 16, MAT.copper, 0.3], [-36, 54, FZ0 + 1, 11, MAT.gold, -0.45], [58, 64, FZ0 + 1, 17, MAT.gold, 0.3], [32, 52, FZ0 + 1, 11, MAT.copper, -0.45]]) { const o = mesh(gearG(r, Math.round(r * 2 + 6), 0.9), m, FC, FX + x, y, z); o.userData.v = v; gears.push(o); }
  // candy cane cranes: a striped hooked mast that swings a present on a chain
  const cranes = []; const caneCurve = (() => { const p = [new THREE.Vector3(0, 0, 0), new THREE.Vector3(0, 12, 0), new THREE.Vector3(0, 24, 0), new THREE.Vector3(0, 31, 0)]; for (let k = 1; k <= 8; k++) { const a = k / 8 * PI; p.push(new THREE.Vector3(7 - Math.cos(a) * 7, 31 + Math.sin(a) * 7, 0)); } p.push(new THREE.Vector3(14, 27, 0)); return new THREE.CatmullRomCurve3(p); })();
  const caneT2 = caneT.clone(); caneT2.repeat.set(9, 1); const caneG = new THREE.TubeGeometry(caneCurve, 90, 1.35, 18), caneMT = new THREE.MeshStandardMaterial({ map: caneT2, roughness: 0.16 });
  for (const [x, z, s, ph] of [[-15.5, 52, 0.95, 0], [15.5, 38, 1.0, 1.6], [-15.6, 5, 1.0, 3], [15.6, -10, 1.05, 4.4], [-15.6, -38, 1.0, 5.2], [36, 60, 1.5, 2], [-37, 34, 1.6, 0.8], [38, 0, 1.7, 3.5], [-40, -30, 1.8, 2.7]]) { const G = new THREE.Group(); G.position.set(FX + x, 0, z); G.scale.setScalar(s); FC.add(G); mesh(caneG, caneMT, G); const b = new Batch(G); b.add(cyl(3.0, 3.6, 2.2, 24), MAT.gold, 0, 1.1, 0); b.add(cyl(2.4, 2.4, 1, 24), MAT.iron, 0, 2.6, 0); for (let j = 0; j < 10; j++) b.add(sph(0.3, 8, 6), MAT.red, Math.cos(j * 0.628) * 3.2, 1.5, Math.sin(j * 0.628) * 3.2); b.add(sph(1.7), MAT.gold, 14, 26.6, 0); b.flush();
    const C = new THREE.Group(); C.position.set(14, 26, 0); G.add(C); const c = new Batch(C); for (let j = 0; j < 12; j++) c.add(new THREE.TorusGeometry(0.42, 0.13, 6, 12), MAT.steel, 0, -0.5 - j * 0.72, 0, 0, j % 2 ? PI / 2 : 0, 0, [0.75, 1.1, 1]); c.add(new THREE.TorusGeometry(0.8, 0.2, 8, 16, 4.4), MAT.iron, 0, -9.6, 0); present(c, 0, -15.2, 0, 4.4, Math.floor(ph * 3), 0.3); c.flush(); cranes.push({ G, C, ph, x: x < 0 ? 0 : PI }); }
  // hanging lamps, catwalks, heaps of presents (the soft landing), drums, crates
  const lampsF = []; for (let k = 0; k < 8; k++) for (const s of [-1, 1]) { const z = -50 + k * 20; fb.add(cyl(0.12, 0.12, 40, 6), MAT.iron, s * 11, 64, z); fb.add(new THREE.ConeGeometry(3.2, 2.6, 20, 1, true), MAT.green, s * 11, 43.6, z); fb.add(sph(1.2), MAT.warm, s * 11, 42.7, z); if (k % 2 === 0) lampsF.push(sprite('#ffc070', 10, FC, [FX + s * 11, 42.4, z], 0.4)); }
  for (const s of [-1, 1]) { fb.add(wbox(6, 0.6, FZ1 - FZ0), MAT.iron, s * 36, 34, 5); for (const e of [-1, 1]) { fb.add(wbox(0.2, 0.2, FZ1 - FZ0), MAT.gold, s * 36 + e * 2.9, 37, 5); for (let k = 0; k < 46; k++) fb.add(wbox(0.16, 3, 0.16), MAT.iron, s * 36 + e * 2.9, 35.5, FZ0 + 3 + k * 5); } for (let k = 0; k < 8; k++) fb.add(wbox(1, 34, 1), MAT.iron, s * 38.5, 17, FZ0 + 15 + k * 28); }
  for (let k = 0; k < 46; k++) { const a = R() * 6.3, d = Math.sqrt(R()) * 8; const y = Math.max(0, 4.4 - d * 0.62); present(fb, -9 + Math.cos(a) * d * 0.55 - 1, y * R(), 64 + Math.sin(a) * d, 1.8 + R() * 1.6, k, R() * 3, 0.7 + R() * 0.4); }
  for (let k = 0; k < 40; k++) { const s = k % 2 ? 1 : -1; present(fb, s * (31 + R() * 6), 0, FZ0 + 10 + R() * 210, 2 + R() * 2.6, k + 3, R() * 3, 0.6 + R() * 0.6); }
  fb.at(0, 0, 0);
  // marching teddy bears with giant scissors (instanced parts)
  const bearF = tm('knit', '#a86a38'), bearT = tm('knit', '#e0b888'), NBR = 22; bearF.normalScale.setScalar(1.6); const tr = (g, x, y, z, s) => { g = g.toNonIndexed(); if (s) g.scale(...s); return g.translate(x, y, z); }; const uvS = (g, k) => { const u = g.attributes.uv; for (let i = 0; i < u.count; i++) u.setXY(i, u.getX(i) * k, u.getY(i) * k * 0.6); return g; };
  const furG = uvS(mergeGeometries([tr(sph(1.9, 28, 20), 0, 3.6, 0, [1, 1.1, 0.88]), tr(sph(1.55, 28, 20), 0, 6.7, 0.1, [1.08, 0.98, 0.95]), tr(sph(0.62, 16, 12), -1.25, 7.9, 0, [1, 1, 0.55]), tr(sph(0.62, 16, 12), 1.25, 7.9, 0, [1, 1, 0.55]), tr(sph(0.5, 12, 8), 0, 2.6, -1.8)]), 9);
  const tanG = uvS(mergeGeometries([tr(sph(1.3, 22, 14), 0, 3.6, 0.72, [1, 1.1, 0.8]), tr(sph(0.74, 20, 14), 0, 6.35, 1.3, [1.12, 0.82, 0.9]), tr(sph(0.4, 12, 8), -1.25, 7.88, 0.2, [1, 1, 0.55]), tr(sph(0.4, 12, 8), 1.25, 7.88, 0.2, [1, 1, 0.55])]), 6);
  const blkG = mergeGeometries([tr(sph(0.25, 12, 8), -0.58, 7.05, 1.42), tr(sph(0.25, 12, 8), 0.58, 7.05, 1.42), tr(sph(0.27, 12, 8), 0, 6.62, 1.94, [1.25, 0.8, 0.7]), tr(new THREE.BoxGeometry(0.06, 0.4, 0.06), 0, 6.3, 1.94), tr(new THREE.BoxGeometry(0.06, 1.5, 0.05), 0, 4.0, 1.66), ...[0, 1, 2, 3].map(k => tr(new THREE.BoxGeometry(0.36, 0.05, 0.06), 0, 3.5 + k * 0.33, 1.7)), tr(new THREE.BoxGeometry(0.75, 0.13, 0.1).rotateZ(-0.35), -0.6, 7.5, 1.36), tr(new THREE.BoxGeometry(0.75, 0.13, 0.1).rotateZ(0.35), 0.6, 7.5, 1.36)]);
  const bowG = mergeGeometries([tr(sph(0.55, 14, 10), -0.6, 5.25, 1.35, [1.2, 0.75, 0.5]), tr(sph(0.55, 14, 10), 0.6, 5.25, 1.35, [1.2, 0.75, 0.5]), tr(sph(0.27, 10, 8), 0, 5.25, 1.55)]);
  const legB = uvS(mergeGeometries([tr(sph(0.85, 18, 12), 0, -1.0, 0.1, [0.95, 1.4, 1]), tr(sph(0.8, 18, 12), 0, -1.95, 0.45, [1, 0.62, 1.35])]), 6), armB = uvS(tr(sph(0.66, 16, 12), 0, -1.1, 0, [0.95, 1.9, 0.95]), 6);
  const blade = (sg) => { const s = new THREE.Shape(); s.moveTo(-0.32, 0); s.lineTo(0.32, 0); s.lineTo(sg * 0.32, 5.2); s.lineTo(-0.32, 0); return new THREE.ExtrudeGeometry(s, { depth: 0.12, bevelEnabled: false }); };
  const handleG = mergeGeometries([new THREE.TorusGeometry(0.75, 0.17, 8, 20).translate(0, -1.4, 0.06).toNonIndexed()]);
  const bearsI = { fur: inst(furG, bearF, NBR, FC, true), tan: inst(tanG, bearT, NBR, FC), blk: inst(blkG, MAT.black, NBR, FC), bow: inst(bowG, MAT.red, NBR, FC), leg: inst(legB, bearF, NBR * 2, FC, true), arm: inst(armB, bearF, NBR * 2, FC, true), bl: inst(blade(-1), MAT.steel, NBR, FC, true), br: inst(blade(1), MAT.steel, NBR, FC, true), hl: inst(handleG, MAT.red, NBR, FC), hr: inst(handleG, MAT.red, NBR, FC) };
  const bm = new THREE.Matrix4(), toyMx = new THREE.Matrix4(); const pj = (o, k, base, x, y, z, rx = 0, ry = 0, rz = 0) => { bm.multiplyMatrices(base, M4(x, y, z, rx, ry, rz)); o.setMatrixAt(k, bm); };
  const facL = [[0, 38, 50, '#ffd0a0', 700], [0, 38, 5, '#ffc890', 700], [-28, 30, -30, '#ff9ad0', 420], [28, 30, 20, '#a0c8ff', 420], [0, 24, -45, '#ffb070', 420]].map(([x, y, z, c, i]) => plight(c, i, 120, FC, [FX + x, y, z]));
  fb.flush();

  // =====================================================================================================  SHELF
  const SF = new THREE.Group(); W.add(SF); const sb = new Batch(SF); const SX = SH.x, SZ = SH.z;
  { const m = new THREE.MeshStandardMaterial({ map: checkT('#3a1030', '#8a6a78'), roughness: 0.5 }); m.map.repeat.set(0.1, 0.1); sb.at(SX, 0, 0); sb.add(wbox(90, 1, 90), m, 0, -0.5, 20);
    const rug = new THREE.MeshStandardMaterial({ roughness: 0.95, map: canvasTex(512, 512, (g, w) => { const c = w / 2; for (let k = 9; k > 0; k--) { g.fillStyle = ['#8a1424', '#e0b040', '#1c4a34', '#f0e0c0'][k % 4]; g.beginPath(); g.arc(c, c, k * 28, 0, 7); g.fill(); } g.fillStyle = '#8a1424'; for (let k = 0; k < 24; k++) { g.beginPath(); g.arc(c + Math.cos(k * 0.2618) * 210, c + Math.sin(k * 0.2618) * 210, 9, 0, 7); g.fill(); } }) }); sb.add(new THREE.CircleGeometry(11, 48), rug, 0, 0.04, 3, -PI / 2);
    // side walls with panelling, pillars and a huge ornate double door
    for (const s of [-1, 1]) { sb.add(wbox(2, 120, 90), MAT.brickD, s * 40, 60, 20); for (let k = 0; k < 7; k++) { sb.add(wbox(2.2, 120, 2.2), MAT.woodDk, s * 38.4, 60, -14 + k * 12); if (k < 6) { sb.add(wbox(0.5, 9, 9), MAT.wood, s * 38.8, 5.4, -8 + k * 12); sb.add(wbox(0.6, 6.6, 6.6), MAT.woodDk, s * 38.7, 5.4, -8 + k * 12); sb.add(wbox(0.7, 5.6, 5.6), MAT.wood, s * 38.6, 5.4, -8 + k * 12); } } sb.add(wbox(1, 1, 90), MAT.gold, s * 38.4, 10.6, 20); }
    for (const s of [-1, 1]) door(sb, MAT.woodRed, -37.6, 0, 16 + s * 3.6, 7, 17, { ry: PI / 2, wreath: s > 0 }); sb.add(wbox(90, 120, 2), MAT.brickD, 0, 60, 66); }
  // the shelf: uprights, boards with moulding, back panels of wrapping paper, plaques, lamps
  const rowL = Array.from({ length: ROWS }, () => glowM('#ffc070', 1.2)); const plaque = new THREE.MeshStandardMaterial({ color: '#e8c46a', metalness: 0.6, roughness: 0.35 });
  const SWd = COLS * 6, SHt = 1.4 + ROWS * 8.5;
  for (let c = 0; c <= COLS; c++) { const x = -30 + c * 6; sb.add(wbox(0.7, SHt, 6), MAT.wood, x, SHt / 2, SZ + 1); sb.add(cyl(0.34, 0.34, SHt, 10), MAT.caneW, x, SHt / 2, SZ + 4.1); for (let r = 0; r <= ROWS; r++) sb.add(sph(0.52, 12, 8), MAT.gold, x, 1.4 + r * 8.5 - 0.4, SZ + 4.3); }
  for (let r = 0; r <= ROWS; r++) { const y = 1.4 + r * 8.5; sb.add(wbox(SWd + 1.2, 0.8, 6.4), MAT.woodDk, 0, y - 0.4, SZ + 1.1); sb.add(wbox(SWd + 1.2, 0.22, 0.3), MAT.gold, 0, y - 0.05, SZ + 4.4); if (r < ROWS) sb.add(wbox(SWd - 0.6, 0.16, 0.3), rowL[r], 0, y + 7.5, SZ + 3.4); }
  sb.add(wbox(SWd + 1.2, 1.4, 6.6), MAT.woodDk, 0, 0.6, SZ + 1); for (let c = 0; c < COLS; c++) for (let r = 0; r < ROWS; r++) { sb.add(new THREE.PlaneGeometry(5.3, 7.7), papers[(c * 3 + r * 5) % 8], -27 + c * 6, 1.4 + r * 8.5 + 3.85, SZ - 1.6); if (!(c === EMPTY[0] && r === EMPTY[1])) sb.add(wbox(2.6, 0.55, 0.12), plaque, -27 + c * 6, 1.4 + r * 8.5 - 0.42, SZ + 4.36); }
  sb.add(prism(SWd + 6, 10, 7), MAT.woodDk, 0, SHt, SZ + 1); sb.add(sph(3, 20, 14), MAT.gold, 0, SHt + 11, SZ + 2);
  const samT = new THREE.MeshStandardMaterial({ roughness: 0.4, emissive: '#ffffff', emissiveIntensity: 0.25, map: canvasTex(512, 160, (g, w, h) => { g.fillStyle = '#ffe9b0'; g.fillRect(0, 0, w, h); g.strokeStyle = '#8a1424'; g.lineWidth = 12; g.strokeRect(8, 8, w - 16, h - 16); g.fillStyle = '#8a1424'; g.font = FONT(800, 110); g.textAlign = 'center'; g.textBaseline = 'middle'; 'SAM'.split('').forEach((ch, k) => { g.save(); g.translate(145 + k * 110, 86 + (k % 2 ? 8 : -5)); g.rotate((k - 1) * 0.12 + 0.06); g.fillText(ch, 0, 0); g.restore(); }); }) }); samT.emissiveMap = samT.map;
  { const [x, y, z] = cub(...EMPTY); mesh(wbox(4.4, 1.5, 0.2), MAT.woodDk, SF, x, y - 0.5, SZ + 4.5); mesh(new THREE.PlaneGeometry(4.2, 1.3), samT, SF, x, y - 0.5, SZ + 4.62, false); }
  const emptyL = plight('#fff0c0', 0, 12, SF, [cub(...EMPTY)[0], cub(...EMPTY)[1] + 6.4, SZ + 3]);
  // a rolling candy ladder, heaps of presents, the workbench with doll parts, tools and a clock, hanging ribbons and stars
  for (const s of [-1, 1]) sb.add(cyl(0.3, 0.3, 46, 10), MAT.caneW, 19 + s * 1.5, 22.4, SZ + 9, -0.2); for (let k = 0; k < 20; k++) sb.add(cyl(0.16, 0.16, 3, 8), MAT.gold, 19, 2 + k * 2.2, SZ + 13 - k * 0.44, 0, 0, PI / 2);
  for (let k = 0; k < 44; k++) { const s = k % 2 ? 1 : -1; const d = R(); present(sb, s * (22 + d * 13), 0, -6 + R() * 40, 1.6 + R() * 2.8, k, R() * 3, 0.7 + R() * 0.5); }
  { const X = 26, Z = 6; sb.add(wbox(12, 0.7, 5), MAT.woodLt, X, 4, Z, 0, -0.5); for (const [a, b] of [[-5, -2], [5, -2], [-5, 2], [5, 2]]) sb.add(cyl(0.35, 0.25, 4, 10), MAT.wood, X + a * 0.88 + b * -0.48, 2, Z + b * 0.88 + a * 0.48); for (let k = 0; k < 7; k++) sb.add(sph(0.45, 14, 10), k % 2 ? MAT.white : MAT.woodLt, X - 3 + k, 4.8, Z - 1.5 + k * 0.5); sb.add(cyl(0.9, 0.9, 1.4, 14), papers[2], X + 2, 5, Z); for (let k = 0; k < 5; k++) sb.add(cyl(0.06, 0.06, 1.6, 6), MAT.steel, X + 1.7 + k * 0.15, 6, Z, 0.2 * (k - 2), 0, 0.15 * k); }
  for (let k = 0; k < 46; k++) { const x = (R() - 0.5) * 66, z = -8 + R() * 46, l = 16 + R() * 50; sb.add(cyl(0.05, 0.05, l, 5), MAT.gold, x, 118 - l / 2, z); sb.add(sph(1.1 + R() * 0.8, 14, 10), [MAT.red, MAT.gold, papers[6], papers[4]][k % 4], x, 118 - l, z); }
  // the tiny, sad Christmas tree: a crooked twig with three balls in a tin can, on a little stool; a dusty empty square under it
  { const [x, , z] = TINY; sb.at(x, 0, z, -0.3); sb.add(cyl(1.0, 1.0, 0.25, 20), MAT.wood, 0, 1.3, 0); for (const a of [0, 2.1, 4.2]) sb.add(cyl(0.12, 0.1, 1.3, 8), MAT.woodDk, Math.cos(a) * 0.7, 0.65, Math.sin(a) * 0.7); sb.add(cyl(0.42, 0.36, 0.75, 18), MAT.steel, 0, 1.8, 0); sb.add(cyl(0.44, 0.44, 0.3, 18), MAT.red, 0, 1.8, 0); sb.add(cyl(0.05, 0.08, 2.4, 6), MAT.woodDk, 0.1, 3.1, 0, 0, 0, -0.09);
    for (let k = 0; k < 6; k++) for (let j = 0; j < 7; j++) { const a = j * 0.9 + k * 0.5, l = 0.95 - k * 0.14; sb.add(new THREE.ConeGeometry(0.13, l, 5), j % 2 ? MAT.pine : MAT.pine2, 0.06 + k * 0.035 + Math.cos(a) * l * 0.42, 2.5 + k * 0.32, Math.sin(a) * l * 0.42, 0, -a, -1.9); }
    sb.add(sph(0.16), MAT.red, 0.6, 2.7, 0.35); sb.add(sph(0.15), MAT.gold, -0.4, 3.1, 0.35); sb.add(sph(0.13), papers[3], 0.35, 3.6, 0.2); sb.add(new THREE.OctahedronGeometry(0.22), MAT.gold, 0.25, 4.4, 0, 0, 0, 0.3); sb.at(SX, 0, 0); }
  const tinyL = plight('#ffe0a0', 30, 16, SF, [TINY[0] - 1, 6.5, TINY[2] + 3]); const tinyG = sprite('#ffd890', 4, SF, [TINY[0], 3.2, TINY[2]], 0.18);
  const dustT = canvasTex(256, 256, (g, w) => { const gr = g.createRadialGradient(128, 128, 20, 128, 128, 128); gr.addColorStop(0, 'rgba(200,190,180,0.55)'); gr.addColorStop(1, 'rgba(200,190,180,0)'); g.fillStyle = gr; g.fillRect(0, 0, w, w); g.clearRect(84, 92, 60, 60); }); { const o = mesh(new THREE.PlaneGeometry(6, 6).rotateX(-PI / 2), new THREE.MeshStandardMaterial({ map: dustT, transparent: true, depthWrite: false, roughness: 1 }), SF, TINY[0], 0.07, TINY[2] + 1, false); o.receiveShadow = true; }
  const shelfL = [[0, 24, 16, '#ffc890', 420], [-20, 50, 14, '#b080ff', 420], [20, 80, 14, '#ff90b0', 420], [0, 18, 26, '#ffd8b0', 160]].map(([x, y, z, c, i]) => plight(c, i, 80, SF, [SX + x, y, z])); sb.at(0, 0, 0); sb.flush();
  // the people on the shelf: blocky toys with glossy skin, painted smiles, wind-up keys and eyes that follow
  const faceT = canvasTex(256, 256, (g, w) => { g.fillStyle = '#ffffff'; g.fillRect(0, 0, w, w); g.strokeStyle = '#201418'; g.lineCap = 'round'; g.lineWidth = 9; g.beginPath(); g.arc(128, 150, 44, 0.12 * PI, 0.88 * PI); g.stroke(); g.fillStyle = 'rgba(235,80,90,0.75)'; for (const x of [52, 204]) { g.beginPath(); g.arc(x, 165, 20, 0, 7); g.fill(); } g.lineWidth = 8; for (const x of [84, 172]) { g.beginPath(); g.arc(x, 76, 26, 1.2 * PI, 1.8 * PI); g.stroke(); } });
  const boxUV = (geo, front) => { const uv = geo.attributes.uv; for (let i = 0; i < uv.count; i++) { if (Math.floor(i / 4) === 4 && front) continue; uv.setXY(i, 0.02, 0.98); } return geo; }, cB = (w, h, d, x, y, z, f = false) => boxUV(new THREE.BoxGeometry(w, h, d), f).translate(x, y, z);
  const coatG = mergeGeometries([cB(1.95, 2.0, 1.02, 0, 3.0, 0), cB(0.95, 1.7, 0.95, -1.47, 3.15, 0), cB(0.95, 1.7, 0.95, 1.47, 3.15, 0), cB(2.05, 0.3, 1.1, 0, 2.6, 0), cB(2.05, 0.3, 1.1, 0, 3.3, 0)]), lgG = mergeGeometries([cB(0.92, 2.0, 0.94, -0.49, 1.0, 0), cB(0.92, 2.0, 0.94, 0.49, 1.0, 0), cB(1.0, 0.45, 1.2, -0.49, 0.22, 0.06), cB(1.0, 0.45, 1.2, 0.49, 0.22, 0.06)]), skG = mergeGeometries([cB(1.28, 1.22, 1.18, 0, 4.62, 0, true), cB(0.85, 0.45, 0.88, -1.47, 2.08, 0), cB(0.85, 0.45, 0.88, 1.47, 2.08, 0)]), hrG = mergeGeometries([cB(1.42, 0.46, 1.32, 0, 5.32, -0.02), cB(1.42, 0.85, 0.32, 0, 4.95, -0.54), cB(0.2, 0.6, 0.9, -0.68, 5.0, -0.2), cB(0.2, 0.6, 0.9, 0.68, 5.0, -0.2), cB(1.3, 0.22, 0.2, 0, 5.2, 0.6)]);
  const NT = COLS * ROWS - 1, slots = []; for (let r = 0; r < ROWS; r++) for (let c = 0; c < COLS; c++) if (!(c === EMPTY[0] && r === EMPTY[1])) slots.push([c, r]);
  const toyM = []; const toys = [[coatG, ['#c83848', '#2f6fd0', '#2a9a5a', '#e0a020', '#8a4ab8', '#e87030', '#1a9aa0', '#d85a98'], null], [lgG, ['#2a3a6a', '#4a2a2a', '#2a4a3a', '#4a4a5a'], null], [skG, ['#f4cfa8', '#c89070', '#8a5a3a', '#e8b898', '#f8d8b8'], faceT], [hrG, ['#2a1a10', '#6a3a18', '#d8a040', '#1a1a1a', '#9a2a1a', '#e8d080', '#b8b0b0'], null]]
    .map(([g, cols, map]) => { const m = new THREE.MeshStandardMaterial({ roughness: 0.16, map }); toyM.push(m); const o = inst(g, m, NT, SF, true); for (let k = 0; k < NT; k++) o.setColorAt(k, new THREE.Color(cols[Math.floor(R() * cols.length)])); return o; });
  const eyeW = inst(sph(0.25, 16, 12), std('#ffffff', { roughness: 0.1 }), NT * 2, SF), eyeB = inst(sph(0.125, 12, 8), std('#0a0a0e', { roughness: 0.1 }), NT * 2, SF), keyG = mergeGeometries([new THREE.TorusGeometry(0.34, 0.1, 8, 16).translate(-0.36, 0, 0), new THREE.TorusGeometry(0.34, 0.1, 8, 16).translate(0.36, 0, 0)]), keyI = inst(keyG, MAT.gold, NT, SF);

  // =====================================================================================================  HOME
  const HO = new THREE.Group(); W.add(HO); const hb = new Batch(HO); const HX = HM.x; hb.at(HX, 0, 0);
  { const wall = new THREE.MeshStandardMaterial({ roughness: 0.85, map: canvasTex(256, 256, (g, w) => { g.fillStyle = '#2f6a58'; g.fillRect(0, 0, w, w); g.fillStyle = '#3a7a66'; for (let k = 0; k < 4; k++) g.fillRect(k * 64, 0, 28, w); g.fillStyle = '#e0c070'; for (let y = 0; y < 2; y++) for (let x = 0; x < 4; x++) { g.save(); g.translate(x * 64 + 46, y * 128 + (x % 2 ? 96 : 32)); for (let k = 0; k < 3; k++) { g.rotate(PI / 3); g.fillRect(-9, -1.5, 18, 3); } g.restore(); } }) }); wall.map.wrapS = wall.map.wrapT = THREE.RepeatWrapping; wall.map.repeat.set(0.16, 0.16);
    const RW = 17, RZ0 = -11, RZ1 = 26, RH = 15; hb.add(wbox(RW * 2, 0.5, RZ1 - RZ0), MAT.woodLt, 0, -0.25, 7.5); hb.add(wbox(RW * 2, RH, 0.5), wall, 0, RH / 2, RZ0); hb.add(wbox(RW * 2, 0.5, RZ1 - RZ0), MAT.woodWhite, 0, RH + 0.25, 7.5); hb.add(wbox(RW * 2, RH, 0.5), wall, 0, RH / 2, RZ1); for (const s of [-1, 1]) hb.add(wbox(0.5, RH, RZ1 - RZ0), wall, s * RW, RH / 2, 7.5);
    for (let k = 0; k < 6; k++) hb.add(wbox(RW * 2, 0.7, 0.8), MAT.woodDk, 0, RH - 0.4, -8 + k * 6);
    for (let k = 0; k < 11; k++) { const x = -15.4 + k * 3.08; hb.add(wbox(3.0, 3.6, 0.2), MAT.woodWhite, x, 2.0, RZ0 + 0.32); hb.add(wbox(2.3, 2.7, 0.12), MAT.plCream, x, 2.0, RZ0 + 0.42); hb.add(wbox(1.9, 2.3, 0.14), MAT.woodWhite, x, 2.0, RZ0 + 0.46); } hb.add(wbox(RW * 2, 0.35, 0.6), MAT.woodWhite, 0, 4.0, RZ0 + 0.4); hb.add(wbox(RW * 2, 0.6, 0.5), MAT.woodWhite, 0, 0.3, RZ0 + 0.45); hb.add(wbox(RW * 2, 0.5, 0.7), MAT.woodWhite, 0, RH - 0.9, RZ0 + 0.4);
    // fireplace with mantel, stockings, clock, candles
    hb.add(wbox(8.6, 8, 2), MAT.brick, 0, 4, RZ0 + 1.1); hb.add(wbox(5, 4.6, 0.4), MAT.black, 0, 2.8, RZ0 + 2.0); hb.add(wbox(9.6, 0.6, 2.9), MAT.woodWhite, 0, 8.2, RZ0 + 1.4); hb.add(wbox(9.0, 0.4, 2.5), MAT.woodWhite, 0, 7.75, RZ0 + 1.3); for (const s of [-1, 1]) { hb.add(wbox(1.3, 7.6, 0.6), MAT.woodWhite, s * 3.6, 3.8, RZ0 + 2.2); hb.add(wbox(0.8, 5.6, 0.2), MAT.plCream, s * 3.6, 4, RZ0 + 2.55); } hb.add(wbox(6, 7, 1.4), MAT.brick, 0, 12, RZ0 + 0.8); hb.add(wbox(9, 0.3, 3.4), MAT.rock, 0, 0.15, RZ0 + 2.8);
    for (let k = 0; k < 4; k++) hb.add(cyl(0.3, 0.3, 3.2, 10), MAT.woodDk, 0, 0.7 + (k > 2 ? 0.5 : 0), RZ0 + 2.0 + (k % 3) * 0.3, 0, 0.2 * k, PI / 2);
    for (let k = 0; k < 5; k++) { const x = -2.8 + k * 1.4; hb.add(wbox(0.6, 1.5, 0.35), k % 2 ? MAT.green : MAT.red, x, 6.7, RZ0 + 2.95); hb.add(wbox(0.95, 0.5, 0.4), k % 2 ? MAT.green : MAT.red, x + 0.2, 5.95, RZ0 + 2.95); hb.add(wbox(0.75, 0.4, 0.45), MAT.white, x, 7.4, RZ0 + 2.95); }
    for (const x of [-3.6, -2.9, 2.9, 3.6]) { hb.add(cyl(0.16, 0.16, 1.1, 10), MAT.white, x, 9.05, RZ0 + 1.6); hb.add(sph(0.12, 8, 6), MAT.warm, x, 9.75, RZ0 + 1.6, 0, 0, 0, [1, 1.7, 1]); } hb.add(cyl(1.1, 1.1, 0.4, 24), MAT.gold, 0, 9.8, RZ0 + 1.7, PI / 2); hb.add(cyl(0.95, 0.95, 0.45, 24), MAT.woodLt, 0, 9.8, RZ0 + 1.71, PI / 2); hb.add(wbox(0.08, 0.7, 0.05), MAT.black, 0, 10.1, RZ0 + 1.97); hb.add(wbox(0.5, 0.08, 0.05), MAT.black, 0.2, 9.8, RZ0 + 1.97); hb.add(wbox(2.8, 0.5, 1), MAT.woodDk, 0, 8.7, RZ0 + 1.6);
    // window on the left with the snowy town behind it, bookshelf, door on the right, pictures
    windowP(hb, -11, 8, RZ0 + 0.3, 5, 5.6, { snow: false }); for (const s of [-1, 1]) for (let k = 0; k < 4; k++) hb.add(cyl(0.34, 0.42, 8, 8), MAT.red, -11 + s * (2.5 + k * 0.45), 7.8, RZ0 + 0.9); hb.add(cyl(0.14, 0.14, 8.6, 8), MAT.gold, -11, 11.8, RZ0 + 0.95, 0, 0, PI / 2);
    door(hb, MAT.woodRed, 11, 0, RZ0 + 0.45, 4.4, 8.6); for (const [x, y, k] of [[6.4, 11, 2], [15, 10.6, 5]]) { hb.add(wbox(2.4, 3, 0.2), MAT.gold, x, y, RZ0 + 0.4); hb.add(new THREE.PlaneGeometry(1.9, 2.5), papers[k], x, y, RZ0 + 0.52); }
    // the table: cloth, runner, plates, roast, pie, candles, cups, crackers; chairs behind it
    hb.add(wbox(20, 0.4, 5), MAT.woodDk, 0, 3.3, 0.4); hb.add(wbox(20.4, 0.12, 5.4), MAT.white, 0, 3.55, 0.4); hb.add(wbox(20.4, 1.5, 0.1), MAT.white, 0, 2.85, 3.1); hb.add(wbox(20.6, 0.14, 1.7), MAT.red, 0, 3.6, 0.9); for (let k = 0; k < 41; k++) { const x = -10 + k * 0.5, y = 3.3 - Math.abs(Math.sin(k * Math.PI / 8)) * 0.55; hb.add(sph(0.2, 8, 6), k % 2 ? MAT.pine : MAT.pine2, x, y, 3.2); if (k % 4 === 0) hb.add(sph(0.2, 10, 8), k % 8 ? MAT.gold : MAT.red, x, y - 0.05, 3.34); } for (const [x, z] of [[-9, -1.5], [9, -1.5], [-9, 2.4], [9, 2.4]]) hb.add(cyl(0.45, 0.3, 3.2, 12), MAT.woodDk, x, 1.6, z);
    for (let k = 0; k < 5; k++) { const x = -8 + k * 4; hb.add(cyl(0.9, 0.7, 0.14, 24), MAT.white, x, 3.72, -1.1); hb.add(new THREE.TorusGeometry(0.85, 0.05, 6, 24), MAT.gold, x, 3.79, -1.1, PI / 2); if (k !== 2) { hb.add(sph(0.34, 10, 8), std('#c8853a'), x - 0.2, 3.95, -1.1); hb.add(sph(0.26, 10, 8), MAT.leaf, x + 0.3, 3.9, -0.95); } hb.add(cyl(0.3, 0.22, 0.8, 14), k % 2 ? MAT.red : MAT.green, x + 1.35, 4.05, -0.7); hb.add(wbox(0.08, 0.05, 1.0), MAT.steel, x - 1.15, 3.7, -1.0);
      hb.add(wbox(2.6, 0.35, 2.2), MAT.wood, x, 1.75, -4.0); hb.add(wbox(2.6, 0.5, 0.3), MAT.wood, x, 5.0, -5.2); for (const s of [-1, 0, 1]) hb.add(wbox(0.3, 3.4, 0.25), MAT.wood, x + s * 1.1, 3.4, -5.2); for (const s of [-1, 1]) for (const z of [-3.1, -5.1]) hb.add(cyl(0.16, 0.13, 1.7, 8), MAT.wood, x + s * 1.1, 0.85, z); }
    { const x = -5.4, z = 1.2; hb.add(cyl(1.7, 1.4, 0.2, 28), MAT.steel, x, 3.8, z); const ro = std('#b8662a', { roughness: 0.3 }); hb.add(sph(1.05, 22, 16), ro, x, 4.6, z, 0, 0, 0, [1.25, 0.85, 1]); for (const s of [-1, 1]) { hb.add(sph(0.42, 14, 10), ro, x + 0.8, 4.65, z + s * 0.8, 0, 0, 0.7, [1.5, 0.9, 0.9]); hb.add(cyl(0.1, 0.1, 0.7, 8), MAT.white, x + 1.65, 5.05, z + s * 0.85, 0, 0, -0.9); } for (let k = 0; k < 9; k++) hb.add(sph(0.24, 8, 6), k % 2 ? MAT.leaf : MAT.red, x + Math.cos(k * 0.7) * 1.45, 4.0, z + Math.sin(k * 0.7) * 1.45); }
    { const x = 5.6, z = 1.2; hb.add(cyl(1.25, 1.0, 0.5, 26), std('#d89a50'), x, 4.0, z); hb.add(cyl(1.1, 1.1, 0.12, 26), std('#8a1424', { roughness: 0.3 }), x, 4.26, z); for (let k = -2; k <= 2; k++) { hb.add(wbox(2.2, 0.08, 0.16), std('#e0a860'), x, 4.34, z + k * 0.4); hb.add(wbox(0.16, 0.08, 2.2), std('#e0a860'), x + k * 0.4, 4.36, z); } }
    for (const x of [-2.6, 2.6, 8.6, -8.8]) { hb.add(cyl(0.35, 0.5, 0.3, 14), MAT.gold, x, 3.8, 1.2); hb.add(cyl(0.17, 0.17, 1.5, 12), MAT.red, x, 4.6, 1.2); hb.add(sph(0.13, 8, 6), MAT.warm, x, 5.5, 1.2, 0, 0, 0, [1, 1.8, 1]); }
    // tree in the corner
    const tx = 13.4, tz = -5.2; hb.add(cyl(0.5, 0.6, 2), MAT.woodDk, tx, 1, tz); for (let k = 0; k < 5; k++) { const r = 3.6 - k * 0.68; hb.add(new THREE.ConeGeometry(r, 3.4, 18), k % 2 ? MAT.pine : MAT.pine2, tx, 3.1 + k * 1.75, tz); for (let j = 0; j < 9; j++) { const a = j * 0.7 + k; hb.add(sph(0.24, 10, 8), [MAT.red, MAT.gold, papers[3]][j % 3], tx + Math.cos(a) * r * 0.86, 1.9 + k * 1.75, tz + Math.sin(a) * r * 0.86); hb.add(sph(0.11, 8, 6), bulbM[(j + k) % 5], tx + Math.cos(a + 0.35) * r * 0.92, 1.75 + k * 1.75, tz + Math.sin(a + 0.35) * r * 0.92); } } hb.add(new THREE.OctahedronGeometry(0.6), MAT.warm, tx, 12.3, tz);
    for (let k = 0; k < 9; k++) present(hb, tx - 3 + (k % 5) * 1.1 - (k > 4 ? 0.6 : 0), 0, tz + 2.4 + (k > 4 ? 1.7 : 0), 1.3 + (k % 3) * 0.3, k, k * 0.5, 0.8);
    for (let k = 0; k < 40; k++) { const x = -16 + k * 0.82, y = 13.3 - Math.abs(Math.sin(k * 0.196)) * 1.1; hb.add(sph(0.32, 7, 5), k % 2 ? MAT.pine : MAT.pine2, x, y, RZ0 + 0.9); if (k % 2) hb.add(sph(0.15, 8, 6), bulbM[k % 5], x, y - 0.3, RZ0 + 1.15); }
    const bk = -15.2; hb.add(wbox(3, 9, 6), MAT.woodDk, bk, 4.5, 2); for (let r = 0; r < 4; r++) for (let k = 0; k < 12; k++) hb.add(wbox(0.7, 1.4 + (k * 7 % 3) * 0.15, 0.36), [MAT.red, MAT.green, papers[3], MAT.woodLt, MAT.gold][(k * 3 + r) % 5], bk + 1.3, 1.5 + r * 2.15, -0.5 + k * 0.44); }
  { const c = hiddenCrown(0.62); c.position.set(HX + 1.95, 8.5, -8.6); HO.add(c); }                              // the hidden gold crown of every film: on the mantel
  const fireS = Array.from({ length: 9 }, (_, k) => { const s = sprite(['#ff7a20', '#ffb030', '#ff4a10'][k % 3], 2, HO, [HX, 1.5, -8.6], 0.7); s.userData.k = k; return s; });
  const homeL = [[0, 3.2, -7.4, '#ff8a40', 40], [0, 12.5, 8, '#ffe0b0', 95], [13, 7, 0, '#ffc080', 25], [-10, 9, 2, '#ffd0a0', 35]].map(([x, y, z, c, i]) => plight(c, i, 40, HO, [HX + x, y, z])); hb.at(0, 0, 0); hb.flush();

  const SETS = { town: TN, tunnel: TU, factory: FC, shelf: SF, home: HO };
  const tgt = new THREE.Vector3(), ev = new THREE.Vector3();
  function update(t, S, camera) {
    const cp = camera ? camera.position : new THREE.Vector3();
    for (const [k, g] of Object.entries(SETS)) g.visible = S.set === k;
    const day = S.day ?? 0; sky.visible = S.set === 'town'; sky.position.copy(cp); skyU.time.value = t; skyU.day.value = day;
    // one shadow light, moved to the set in use
    const c0 = S.sunAt || { town: [0, 0, -4], tunnel: [TUN.x, 0, 0], factory: [FX, 0, 10], shelf: [SX, 0, 0], home: [HX, 0, 0] }[S.set];
    const od = { town: day > 0.5 ? [-34, 40, 40] : [-30, 60, 38], tunnel: [0, 40, 10], factory: [25, 80, 45], shelf: [-16, 46, 50], home: [-6, 13, 18] }[S.set]; sun.target.position.set(...c0); sun.position.set(c0[0] + od[0], c0[1] + od[1], c0[2] + od[2]);
    sun.intensity = { town: lerp(1.5, 3.0, day), tunnel: 1.2, factory: 1.3, shelf: 1.0 * (S.dim ?? 1), home: 0.8 }[S.set]; sun.color.set(S.set === 'town' ? (day > 0.5 ? '#ffe2c0' : '#a8bcff') : S.set === 'shelf' ? '#d8c0ff' : '#ffe8d0');
    snowPts.visible = S.set === 'town' && (S.snow ?? 1) > 0;
    if (snowPts.visible) { const B = 46; for (let k = 0; k < NSn; k++) { const d = snD[k]; const wx = d[0] * B + Math.sin(t * 0.7 + d[4]) * 1.2 + t * 0.9, wy = d[1] * B - t * d[3] * 4.2, wz = d[2] * B + Math.cos(t * 0.6 + d[4]);
      const m = (v, c) => ((v - c) % B + B * 1.5) % B - B / 2 + c; const x = m(wx, cp.x), y = m(wy, cp.y), z = m(wz, cp.z); const near = Math.hypot(x - cp.x, y - cp.y, z - cp.z) < 2.6; snP[k * 3] = x; snP[k * 3 + 1] = near || y < 0 ? -999 : y; snP[k * 3 + 2] = z; } snG.attributes.position.needsUpdate = true; }
    bulbM.forEach((m, i) => { m.emissiveIntensity = 1.2 + 1.1 * (0.5 + 0.5 * Math.sin(t * 4 + i * 1.26)); });
    if (S.set === 'town') {
      for (const L of townL) L.intensity = 130 * (1 - day * 0.8); for (const s of lampSp) s.material.opacity = 0.5 * (1 - day * 0.8);
      for (const s of smokes) { const { p, k } = s.userData, u = (t * 0.16 + k / 5) % 1; s.position.set(p.x + u * 5 + Math.sin(t + k) * 0.5, p.y + u * 11, p.z); s.scale.setScalar(2 + u * 6); s.material.opacity = 0.32 * Math.sin(PI * u); } }
    if (S.set === 'tunnel') { tunT.offset.set(-t * 0.12, -t * 1.5); for (const g of tunP) { const d = g.userData; const y = ((d.y + t * 0.75) % 1) * 110 - 70; g.position.set(TUN.x + Math.cos(d.a + t * 0.5) * d.r, y, Math.sin(d.a + t * 0.5) * d.r); g.rotation.set(t * 2 + d.k, t * 1.4, d.k); g.visible = g.position.distanceTo(cp) > 6; } }
    if (S.set === 'factory') {
      const bt = S.beltT ?? t; rivU.time.value = t; beltT.offset.y = -bt * 2.0; for (const o of rolls) o.rotation.x = -bt * 9;
      for (let k = 0; k < NG; k++) { const d = gD[k], u = (d[2] + t * (0.25 + d[1] * 0.3)) % 1; gP.set([FX + d[0] + Math.sin(t + d[3]) * 0.8, -0.4 + u * 7 * (0.3 + d[1]), ((d[1] * 230 - t * 7) % 230 + 230) % 230 - 110], k * 3); } gG.attributes.position.needsUpdate = true;
      beltP.forEach((g, k) => { const z = 68 - ((k * 14.5 + bt * 8.0) % 128); g.position.set(FX + Math.sin(k * 2.3) * 1.2, BELT, z); g.visible = !(S.beltClear && Math.abs(z - S.beltClear[0]) < S.beltClear[1]); });
      armO.forEach((G, k) => { const u = S.arms?.[k] ?? (() => { const p = (t * 0.55 + k * 0.23) % 1; return p < 0.08 ? p / 0.08 : p < 0.3 ? 1 : Math.max(0, 1 - (p - 0.3) / 0.4); })(); G.position.y = S.clearView ? 40 : lerp(17, BELT, clamp01(u)); });
      const ch = 0.5 + 0.5 * Math.sin(t * 5.2); mTeeth.position.y = lerp(14.6, 11.8, ch); mTeeth2.position.y = lerp(4.6, 5.8, ch); machIn.color.setRGB(1.3 + ch * 0.6, 0.26 + ch * 0.1, 0.08); machL.intensity = 130 + ch * 110; machEye.emissiveIntensity = 1.4 + ch * 0.8; mEyes.forEach((g, i) => { g.userData.p.position.set(Math.sin(t * 1.3) * 1.5, -1.4, 0.1); });
      paperRoll.forEach((o, i) => { o.rotation.y = t * 3 * (i ? 1 : -1); }); gears.forEach(o => { o.rotation.z = t * o.userData.v; });
      cranes.forEach((c, i) => { c.C.visible = !(S.clearView && [2, 3, 4].includes(i)); c.G.rotation.y = c.x + Math.sin(t * 0.55 + c.ph) * 0.9; c.C.rotation.set(Math.sin(t * 1.5 + c.ph) * 0.1, 0, Math.cos(t * 1.2 + c.ph) * 0.12); });
      for (let k = 0; k < NBR; k++) { const s = k % 2 ? 1 : -1, ph = t * 7.2 + (s > 0 ? 0 : 0.4); const z = (((k >> 1) * 11.5 + t * 6.0) % 126 + 126) % 126; const x = FX + s * 11.8, zz = 66 - z; const base = M4(x, Math.abs(Math.sin(ph)) * 0.35, zz, 0, PI, Math.sin(ph) * 0.07, S.bearS ?? 0.95);
        const B_ = bearsI; for (const n of ['fur', 'tan', 'blk', 'bow']) pj(B_[n], k, base, 0, 0, 0); pj(B_.leg, k * 2, base, -0.95, 2.6, 0, Math.sin(ph) * 0.75); pj(B_.leg, k * 2 + 1, base, 0.95, 2.6, 0, -Math.sin(ph) * 0.75);
        const sn = 0.12 + 0.3 * Math.abs(Math.sin(t * 7.5 + k)); pj(B_.arm, k * 2, base, -1.75, 4.9, 0.3, -1.15, 0, 0.45); pj(B_.arm, k * 2 + 1, base, 1.75, 4.9, 0.3, -1.15, 0, -0.45); pj(B_.bl, k, base, 0, 5.3, 2.7, 0.18, 0, sn); pj(B_.br, k, base, 0, 5.3, 2.85, 0.18, 0, -sn); pj(B_.hl, k, base, 0, 5.3, 2.7, 0.18, 0, sn + 0.45); pj(B_.hr, k, base, 0, 5.3, 2.85, 0.18, 0, -sn - 0.45); }
      for (const o of Object.values(bearsI)) o.instanceMatrix.needsUpdate = true; }
    if (S.set === 'shelf') {
      const alive = S.alive ?? 0, br = S.breath ?? -1, fl = S.toysUp ?? 0; tgt.set(...(S.eyesAt || [SX, 5, 10]));
      for (const m of toyM) m.roughness = lerp(0.16, 0.7, alive);
      slots.forEach(([c, r], k) => { const [x, y, z] = cub(c, r); const w = br < 0 ? 0 : Math.max(0, Math.sin(clamp01((br - r * 0.06) / 0.7) * PI)); const f = fl > 0 ? Math.max(0, fl - ((k * 7) % 11) * 0.06) : 0;
        const px = x + (f ? Math.sin(k * 2.4 + f * 3) * f * 3 : 0), py = y + 0.02 + f * f * 40 + (alive > 0.5 && !f ? Math.abs(Math.sin(t * 7 + k)) * 0.35 : 0), pz = z + f * 9 + (f ? Math.cos(k * 1.7 + f * 3) * f * 3 : 0); const ry = Math.sin(k * 3.7) * 0.14 + f * 2; const s = 1.16, sy = s * (1 + w * 0.07);
        dm.position.set(px, py, pz); dm.rotation.set(0, ry, 0); dm.scale.set(s * (1 + w * 0.06), sy, s * (1 + w * 0.1)); dm.updateMatrix(); toyMx.copy(dm.matrix); for (const o of toys) o.setMatrixAt(k, toyMx);
        for (let e = 0; e < 2; e++) { ev.set((e ? 1 : -1) * 0.3, 4.72, 0.52).applyMatrix4(toyMx); put(eyeW, k * 2 + e, ev.x, ev.y, ev.z, 0, 0, 0, [s, s * (alive > 0.5 ? 1 : 1.05), s * 0.7]); const d = tgt.clone().sub(ev).normalize(); put(eyeB, k * 2 + e, ev.x + d.x * 0.2 * s, ev.y + d.y * 0.2 * s, ev.z + 0.1 + Math.max(0.05, d.z) * 0.1 * s, 0, 0, 0, 1.05); }
        put(keyI, k, px + 1.35, py + 5.0 * s, pz - 0.9, 0, 0, t * 2 + k, alive > 0.5 ? 0.001 : 0.9); });
      for (const o of [...toys, eyeW, eyeB, keyI]) o.instanceMatrix.needsUpdate = true;
      rowL.forEach((m, r) => { const w = br < 0 ? 0 : Math.max(0, Math.sin(clamp01((br - r * 0.06) / 0.7) * PI)); m.emissiveIntensity = (S.dim ?? 1) * 1.1 + w * 2.2 + alive * 0.5; });
      shelfL.forEach((L, i) => { L.intensity = [420, 420, 420, 160][i] * (S.dim ?? 1) * (1 + alive * 0.4); }); emptyL.intensity = (S.emptyL ?? 0.35) * 14; samT.emissiveIntensity = 0.2 + (S.emptyL ?? 0.35) * 0.4; tinyL.intensity = 11 * (S.tiny ?? 1); tinyG.material.opacity = 0.18 * (S.tiny ?? 1); }
    if (S.set === 'home') { fireS.forEach(s => { const k = s.userData.k, u = (t * 1.3 + k / 9) % 1; s.position.set(HX + Math.sin(k * 2.3) * 1.3 * (1 - u * 0.5), 1.1 + u * 2.3, -8.5); s.scale.setScalar(1.8 * (1 - u * 0.7)); s.material.opacity = 0.75 * (1 - u); }); homeL[0].intensity = 40 * (0.85 + Math.sin(t * 13) * 0.08 + Math.sin(t * 21) * 0.06); }
  }
  return { group: W, update, SETS, sky, sun, papers, MAT, present, Batch, canvasTex };
}
