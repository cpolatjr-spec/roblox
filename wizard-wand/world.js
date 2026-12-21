// The world of "The Wand Nobody Wanted": Spellhollow. Five sets, far apart, one visible at a time (S.set):
//  'hall'  - the Great Hall (magic night ceiling, a thousand floating wands, floating candles, banners, the stage, the
//            glowing circle where a wand picks you, the dusty box in the corner)
//  'city'  - the floating city (sky islands, towers with coloured roofs, giant glowing crystals under the islands, brooms,
//            owls, moving staircases, Grimvale's tallest tower; dusk or morning)
//  'arena' - the duel arena on its own floating rock (stands full of students, banners, braziers, Grimvale's box)
//  'lib'   - the Forbidden Library (floating staircases above a dark pit, drifting shelves, the stone table at the bottom)
//  'cave'  - the crystal caves (crystal clusters, stalactites, the hole in the roof, glowing pools)
// Everything animates from t and the state S only (update(t, S, camera)).
import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { rnd, noise2, lerp, clamp01, ramp, v3, HALL, SPOT, BOX, CITY, TOWER, ARENA, LIB, CAVE } from './util.js';

const PI = Math.PI;

// box / plane geometry with UVs in world units (the texture library tiles per world unit)
export function wbox(w, h, d) {
  const g = new THREE.BoxGeometry(w, h, d), uv = g.attributes.uv;
  const dims = [[d, h], [d, h], [w, d], [w, d], [w, h], [w, h]];
  for (let f = 0; f < 6; f++) for (let k = 0; k < 4; k++) { const i = f * 4 + k; uv.setXY(i, uv.getX(i) * dims[f][0], uv.getY(i) * dims[f][1]); }
  return g;
}
export function wplane(w, h) { const g = new THREE.PlaneGeometry(w, h), uv = g.attributes.uv; for (let i = 0; i < uv.count; i++) uv.setXY(i, uv.getX(i) * w, uv.getY(i) * h); return g; }
// cylinder with UVs in world units around and along
function wcyl(r0, r1, h, seg = 24, open = false) { const g = new THREE.CylinderGeometry(r0, r1, h, seg, 1, open), uv = g.attributes.uv; const c = PI * (r0 + r1); for (let i = 0; i < uv.count; i++) uv.setXY(i, uv.getX(i) * c, uv.getY(i) * h); return g; }
export function canvasTex(w, h, draw) {
  const c = document.createElement('canvas'); c.width = w; c.height = h; const g = c.getContext('2d'); draw(g, w, h);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; t.userData = { c, g }; return t;
}
const FONT = (wt, px, fam = 'Poppins, "Arial Black", sans-serif') => `${wt} ${px}px ${fam}`;

export function buildWorld({ scene, tm, std, TEX, glowTex, softTex }) {
  const W = new THREE.Group(); scene.add(W);
  const mesh = (g, m, parent = W, x = 0, y = 0, z = 0, cast = true) => { const o = new THREE.Mesh(g, m); o.position.set(x, y, z); o.castShadow = cast; o.receiveShadow = true; parent.add(o); return o; };
  const glowM = (c, i = 2.5) => new THREE.MeshStandardMaterial({ color: c, emissive: c, emissiveIntensity: i, roughness: 0.4 });
  const add = (c) => new THREE.MeshBasicMaterial({ color: c, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, fog: false, toneMapped: false });
  const sprite = (c, s, parent = W, p = [0, 0, 0], o = 1) => { const sp = new THREE.Sprite(new THREE.SpriteMaterial({ map: glowTex, color: c, transparent: true, opacity: o, depthWrite: false, blending: THREE.AdditiveBlending, fog: false })); sp.scale.setScalar(s); sp.position.set(...p); parent.add(sp); return sp; };
  const R = rnd(11);
  const MAT = {
    stone: tm('rock', '#8a8278'), stoneDk: tm('rock', '#4e4a50'), stoneP: tm('rock', '#6a6078'), slab: tm('slab', '#ffffff'), cobble: tm('cobble', '#ffffff'),
    plaster: tm('plaster', '#d8ccb4'), plasterB: tm('plaster', '#b8c4d8'), wood: tm('wood', '#8a5a34'), woodDk: tm('wood', '#4a2e1c'), woodP: tm('wood', '#c8a070'),
    roofB: tm('tiles', '#3a5ab0'), roofP: tm('tiles', '#6a3aa8'), roofR: tm('tiles', '#a8343a'), roofT: tm('tiles', '#2a8a8a'), roofG: tm('tiles', '#3a3c48'),
    grass: tm('grass', '#ffffff'), dirt: tm('dirt', '#ffffff'), carpet: tm('canvas', '#8a1a2a'), cloth: tm('canvas', '#4a2a7a'),
    gold: new THREE.MeshStandardMaterial({ color: '#d8a83c', metalness: 1, roughness: 0.3 }), iron: new THREE.MeshStandardMaterial({ color: '#22242a', metalness: 0.8, roughness: 0.4 }),
    leaf: new THREE.MeshStandardMaterial({ color: '#3a7a34', roughness: 0.8 }), leaf2: new THREE.MeshStandardMaterial({ color: '#5a9a3a', roughness: 0.8 }), bark: tm('wood', '#4a3424'),
    winWarm: glowM('#ffc870', 2.2), winBlue: glowM('#7ab0ff', 1.4),
  };
  const BOOKC = ['#8a2a2a', '#2a4a8a', '#2a6a3a', '#8a6a2a', '#5a2a6a', '#2a6a6a', '#a04a20', '#3a3a3a', '#c8b070', '#6a1a2a'].map(c => new THREE.MeshStandardMaterial({ color: c, roughness: 0.7 }));

  // ---------------- shared: the sky dome (dusk / day / morning), clouds ----------------
  const skyU = { time: { value: 0 }, mode: { value: 0 } };   // mode 0 dusk, 1 bright day/morning
  const sky = new THREE.Mesh(new THREE.SphereGeometry(2500, 48, 24), new THREE.ShaderMaterial({ uniforms: skyU, side: THREE.BackSide, depthWrite: false, fog: false,
    vertexShader: 'varying vec3 vD; void main(){ vD = normalize(position); gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.); }',
    fragmentShader: `uniform float time, mode; varying vec3 vD;
      float h(vec3 p){ return fract(sin(dot(p, vec3(127.1,311.7,74.7)))*43758.5453); }
      void main(){ float y = vD.y;
        vec3 duskTop = vec3(0.035, 0.02, 0.09), duskMid = vec3(0.16, 0.05, 0.22), duskLow = vec3(0.9, 0.32, 0.22);
        vec3 dayTop = vec3(0.12, 0.3, 0.75), dayMid = vec3(0.4, 0.62, 0.95), dayLow = vec3(1.0, 0.78, 0.5);
        vec3 top = mix(duskTop, dayTop, mode), mid = mix(duskMid, dayMid, mode), low = mix(duskLow, dayLow, mode);
        vec3 c = y > 0.15 ? mix(mid, top, smoothstep(0.15, 0.7, y)) : mix(low, mid, smoothstep(-0.25, 0.15, y));
        c = mix(c, low * 0.5, smoothstep(-0.1, -0.6, y));
        // sun glow near the horizon
        vec3 sd = normalize(vec3(-0.6, 0.12, -0.8)); float s = max(dot(vD, sd), 0.); c += mix(vec3(1.0, 0.45, 0.2), vec3(1.0, 0.85, 0.55), mode) * (pow(s, 40.) * 2.0 + pow(s, 6.) * 0.35);
        // stars at dusk
        vec3 q = floor(vD * 420.); float st = step(0.9965, h(q)) * smoothstep(0.1, 0.5, y) * (1. - mode) * (0.6 + 0.4 * sin(time * 3. + h(q) * 40.));
        c += vec3(st);
        gl_FragColor = vec4(c, 1.); }` }));
  sky.renderOrder = -10; scene.add(sky);
  const cloudT = canvasTex(256, 128, (g, w, h) => { for (let k = 0; k < 26; k++) { const x = 30 + R() * 196, y = 50 + R() * 40, r = 18 + R() * 34; const gr = g.createRadialGradient(x, y, 0, x, y, r); gr.addColorStop(0, 'rgba(255,255,255,0.55)'); gr.addColorStop(1, 'rgba(255,255,255,0)'); g.fillStyle = gr; g.fillRect(0, 0, w, h); } });
  function clouds(parent, cx, cz, n, y0, y1, rad, seed) {
    const r = rnd(seed), list = [];
    for (let k = 0; k < n; k++) { const a = r() * PI * 2, d = rad * (0.35 + r() * 0.65); const sp = new THREE.Sprite(new THREE.SpriteMaterial({ map: cloudT, color: '#ffffff', transparent: true, opacity: 0.8, depthWrite: false, fog: false }));
      const s = 60 + r() * 140; sp.scale.set(s * 2, s, 1); sp.position.set(cx + Math.cos(a) * d, lerp(y0, y1, r()), cz + Math.sin(a) * d); sp.userData = { a, d, sp: 0.004 + r() * 0.006, y: sp.position.y, cx, cz }; parent.add(sp); list.push(sp); }
    return list;
  }

  // ---------------- shared: floating rock (an island underside with hanging crystals) ----------------
  const CRY = ['#a060ff', '#50d0ff', '#ff70d0', '#7af0ff'];
  const cryM = CRY.map(c => new THREE.MeshStandardMaterial({ color: c, emissive: c, emissiveIntensity: 1.6, roughness: 0.15, metalness: 0.1, flatShading: true, transparent: true, opacity: 0.92 }));
  const facet = g => { g = g.toNonIndexed(); g.computeVertexNormals(); return g; };
  function crystal(parent, x, y, z, s, ci, down = false, tilt = 0.25, r = R) {
    const g = new THREE.Group(); g.position.set(x, y, z); parent.add(g);
    const n = 3 + Math.floor(r() * 4);
    for (let k = 0; k < n; k++) { const h = s * (0.6 + r() * 1.0) * (k === 0 ? 1.5 : 1), w = s * (0.18 + r() * 0.12);
      const c = mesh(facet(new THREE.CylinderGeometry(0, w, h * 0.35, 6).translate(0, h * 0.5 + h * 0.175, 0)), cryM[ci], g, 0, 0, 0, false);
      const b = mesh(facet(new THREE.CylinderGeometry(w, w * 0.9, h, 6).translate(0, h * 0.5, 0)), cryM[ci], g, 0, 0, 0, false);
      const rx = (k === 0 ? 0 : (r() - 0.5) * 2 * (tilt + 0.4)), rz = (k === 0 ? 0 : (r() - 0.5) * 2 * (tilt + 0.4));
      for (const o of [c, b]) { o.rotation.set(rx + (down ? PI : 0), r() * 6, rz); } }
    return g;
  }
  function rockIsland(parent, x, y, z, rad, depth, seed, { top = MAT.grass, crystals = 4, ci = 0, grassTop = true } = {}) {
    const r = rnd(seed), G = new THREE.Group(); G.position.set(x, y, z); parent.add(G);
    const g = new THREE.ConeGeometry(rad * 0.99, depth, 18, 6, true); g.rotateX(PI); g.translate(0, -depth / 2 - 1.0, 0);
    const p = g.attributes.position;
    for (let i = 0; i < p.count; i++) { const px = p.getX(i), py = p.getY(i), pz = p.getZ(i); const n = noise2(px * 0.08 + seed, pz * 0.08 + py * 0.05) - 0.5; const k = py > -0.5 ? 0 : 1; p.setXYZ(i, px * (1 + n * 0.35 * k), py * (1 + n * 0.25), pz * (1 + n * 0.35 * k)); }
    g.computeVertexNormals(); mesh(g, MAT.stoneP, G);
    mesh(new THREE.CylinderGeometry(rad, rad * 0.98, 1.2, 28).translate(0, -0.6, 0), grassTop ? top : MAT.cobble, G);
    for (let k = 0; k < crystals; k++) { const a = r() * PI * 2, d = rad * 0.5 * r(); crystal(G, Math.cos(a) * d, -depth * (0.45 + r() * 0.4), Math.sin(a) * d, rad * 0.25 * (0.6 + r() * 0.6), (ci + k) % 4, true, 0.3, r); }
    const gl = sprite(CRY[ci], rad * 2.2, G, [0, -depth * 0.7, 0], 0.35); G.userData.glow = gl;
    return G;
  }
  function tree(parent, x, y, z, s = 1, r = R) {
    const T = new THREE.Group(); T.position.set(x, y, z); T.scale.setScalar(s); parent.add(T);
    mesh(new THREE.CylinderGeometry(0.5, 0.8, 7, 8).translate(0, 3.5, 0), MAT.bark, T);
    for (let k = 0; k < 4; k++) mesh(new THREE.IcosahedronGeometry(2.6 + r() * 1.2, 1), r() > 0.5 ? MAT.leaf : MAT.leaf2, T, (r() - 0.5) * 3, 7.5 + r() * 2.5, (r() - 0.5) * 3);
    return T;
  }
  // a wizard tower: round stone body, coloured cone roof, glowing windows, a little balcony and a flag
  const flags = [];
  function tower(parent, x, y, z, rad, h, roof, seed, { balcony = true, flag = true, win = 6 } = {}) {
    const r = rnd(seed), T = new THREE.Group(); T.position.set(x, y, z); parent.add(T);
    mesh(wcyl(rad, rad * 1.08, h, 20), r() > 0.4 ? MAT.stone : MAT.plaster, T, 0, h / 2, 0);
    mesh(new THREE.CylinderGeometry(rad * 1.2, rad * 1.2, 1.2, 20), MAT.stoneDk, T, 0, h + 0.6, 0);
    for (let k = 0; k < 10; k++) { const a = k / 10 * PI * 2; mesh(wbox(1.2, 1.4, 1.2), MAT.stoneDk, T, Math.cos(a) * rad * 1.15, h + 1.9, Math.sin(a) * rad * 1.15); }
    const rh = rad * 2.6; mesh(new THREE.ConeGeometry(rad * 1.35, rh, 20), roof, T, 0, h + 1.2 + rh / 2, 0);
    mesh(new THREE.ConeGeometry(rad * 0.1, rad * 0.9, 6), MAT.gold, T, 0, h + 1.2 + rh + rad * 0.4, 0);
    for (let k = 0; k < win; k++) { const a = r() * PI * 2, wy = h * (0.25 + 0.65 * r()); const wm = mesh(new THREE.PlaneGeometry(rad * 0.32, rad * 0.55), r() > 0.25 ? MAT.winWarm : MAT.winBlue, T, Math.cos(a) * (rad * (1.08 - 0.08 * wy / h) + 0.15), wy, Math.sin(a) * (rad * (1.08 - 0.08 * wy / h) + 0.15), false); wm.lookAt(T.position.x + Math.cos(a) * rad * 10, y + wy, T.position.z + Math.sin(a) * rad * 10); }
    if (balcony) { const by = h * 0.7; mesh(new THREE.CylinderGeometry(rad * 1.35, rad * 1.2, 0.6, 20, 1, false, 0, PI), MAT.stoneDk, T, 0, by, 0); }
    if (flag) { const pole = mesh(new THREE.CylinderGeometry(0.08, 0.08, rad * 1.5, 5), MAT.iron, T, 0, h + 1.2 + rh + rad * 0.9, 0);
      const fl = mesh(new THREE.PlaneGeometry(rad * 0.9, rad * 0.45, 8, 1).translate(rad * 0.45, 0, 0), new THREE.MeshStandardMaterial({ color: ['#c83a3a', '#3a5ac8', '#d8a83c', '#7a3ac8'][Math.floor(r() * 4)], side: THREE.DoubleSide, roughness: 0.8 }), T, 0, h + 1.2 + rh + rad * 1.4, 0, false);
      fl.userData.base = fl.geometry.attributes.position.array.slice(); flags.push(fl); }
    return T;
  }

  // =====================================================================================================
  // HALL
  // =====================================================================================================
  const HL = new THREE.Group(); W.add(HL);
  const HW = HALL.w / 2, HZ0 = -65, HZ1 = 65, HH = HALL.h;
  mesh(wbox(HALL.w, 1, 130).translate(0, -0.5, 0), MAT.slab, HL);
  mesh(wbox(6, 0.06, 100).translate(0, 0.03, 8), MAT.carpet, HL, 0, 0, 0, false);
  for (const s of [-1, 1]) mesh(wbox(0.25, 0.07, 100).translate(s * 3.1, 0.035, 8), MAT.gold, HL, 0, 0, 0, false);
  // side walls with tall arched windows and pillars
  const winT = canvasTex(128, 256, (g, w, h) => { const gr = g.createLinearGradient(0, 0, 0, h); gr.addColorStop(0, '#2a3a8a'); gr.addColorStop(1, '#0a1030'); g.fillStyle = gr; g.fillRect(0, 0, w, h);
    for (let k = 0; k < 40; k++) { g.fillStyle = `rgba(255,255,255,${R()})`; g.fillRect(R() * w, R() * h * 0.6, 2, 2); }
    g.fillStyle = '#e8e0c8'; g.beginPath(); g.arc(90, 50, 16, 0, 7); g.fill();
    g.strokeStyle = '#1a1420'; g.lineWidth = 6; g.strokeRect(3, 3, w - 6, h - 6); g.beginPath(); g.moveTo(w / 2, 0); g.lineTo(w / 2, h); for (let y = 40; y < h; y += 50) { g.moveTo(0, y); g.lineTo(w, y); } g.stroke(); });
  const winM = new THREE.MeshBasicMaterial({ map: winT, toneMapped: true, color: new THREE.Color(1.3, 1.3, 1.6) });
  for (const s of [-1, 1]) {
    mesh(wbox(2, HH, 130), MAT.stone, HL, s * (HW + 1), HH / 2, 0);
    for (let z = -54; z <= 54; z += 12) {
      mesh(wbox(3.2, HH, 3.2), MAT.stoneDk, HL, s * (HW - 0.6), HH / 2, z);
      mesh(wbox(3.8, 1.2, 3.8), MAT.stoneDk, HL, s * (HW - 0.6), 0.6, z);
      const wn = mesh(new THREE.PlaneGeometry(6, 18), winM, HL, s * (HW - 0.05), 22, z + 6, false); wn.rotation.y = -s * PI / 2;
      const arch = mesh(new THREE.CircleGeometry(3, 16, 0, PI), winM, HL, s * (HW - 0.05), 31, z + 6, false); arch.rotation.y = -s * PI / 2;
    }
  }
  // back wall (doors) and front wall behind the stage with a giant crest window
  mesh(wbox(HALL.w, HH, 2), MAT.stone, HL, 0, HH / 2, HZ1 + 1); mesh(wbox(HALL.w, HH, 2), MAT.stone, HL, 0, HH / 2, HZ0 - 1);
  for (const s of [-1, 1]) mesh(wbox(5, 14, 0.5), MAT.woodDk, HL, s * 2.6, 7, HZ1 - 0.2);
  const roseT = canvasTex(512, 512, (g, w) => { const c = w / 2; g.fillStyle = '#0a0612'; g.fillRect(0, 0, w, w);
    for (let k = 0; k < 16; k++) { g.fillStyle = ['#7a3ac8', '#3a5ac8', '#d8a83c', '#c83a5a'][k % 4]; g.beginPath(); g.moveTo(c, c); g.arc(c, c, 240, k / 16 * PI * 2, (k + 1) / 16 * PI * 2); g.fill(); }
    g.strokeStyle = '#100a14'; g.lineWidth = 10; for (let k = 0; k < 16; k++) { g.beginPath(); g.moveTo(c, c); g.lineTo(c + Math.cos(k / 16 * PI * 2) * 250, c + Math.sin(k / 16 * PI * 2) * 250); g.stroke(); }
    for (const rr of [80, 160, 240]) { g.beginPath(); g.arc(c, c, rr, 0, 7); g.stroke(); }
    g.fillStyle = '#ffe080'; g.beginPath(); for (let k = 0; k < 10; k++) { const a = -PI / 2 + k * PI / 5, rr = k % 2 ? 30 : 70; g.lineTo(c + Math.cos(a) * rr, c + Math.sin(a) * rr); } g.fill(); });
  const rose = mesh(new THREE.CircleGeometry(11, 48), new THREE.MeshBasicMaterial({ map: roseT, color: new THREE.Color(1.6, 1.6, 1.6) }), HL, 0, 30, HZ0 + 0.05, false);
  // the enchanted ceiling: a night sky with drifting clouds of light
  const ceilU = { time: { value: 0 } };
  const ceil = mesh(new THREE.PlaneGeometry(HALL.w + 4, 134), new THREE.ShaderMaterial({ uniforms: ceilU, side: THREE.DoubleSide,
    vertexShader: 'varying vec2 vU; void main(){ vU = uv * vec2(1., 2.4); gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.); }',
    fragmentShader: `uniform float time; varying vec2 vU; float h(vec2 p){ return fract(sin(dot(p, vec2(127.1,311.7)))*43758.5453); }
      float n(vec2 p){ vec2 i=floor(p), f=fract(p); f=f*f*(3.-2.*f); return mix(mix(h(i),h(i+vec2(1,0)),f.x), mix(h(i+vec2(0,1)),h(i+vec2(1,1)),f.x), f.y); }
      void main(){ vec3 c = mix(vec3(0.02,0.015,0.06), vec3(0.06,0.03,0.12), n(vU*3.+time*0.05));
        float cl = n(vU*6. + vec2(time*0.08, 0.)) * n(vU*2.3 - time*0.03); c += vec3(0.25,0.15,0.45) * smoothstep(0.35, 0.7, cl) * 0.6;
        vec2 q = floor(vU * 160.); float s = step(0.992, h(q)) * (0.5 + 0.5 * sin(time * 2. + h(q) * 30.)); c += vec3(s) * 1.4;
        gl_FragColor = vec4(c, 1.); }` }), HL, 0, HH, 0, false);
  ceil.rotation.x = PI / 2;
  // banners between the windows
  const bannerT = (col) => canvasTex(128, 320, (g, w, h) => { g.fillStyle = col; g.fillRect(0, 0, w, h); g.fillStyle = '#d8a83c'; g.fillRect(0, 0, w, 14); g.fillRect(0, h - 40, w, 6);
    g.beginPath(); g.moveTo(0, h - 30); g.lineTo(w / 2, h); g.lineTo(w, h - 30); g.lineTo(w, h); g.lineTo(0, h); g.fill();
    g.fillStyle = '#ffe080'; g.beginPath(); for (let k = 0; k < 10; k++) { const a = -PI / 2 + k * PI / 5, rr = k % 2 ? 16 : 38; g.lineTo(64 + Math.cos(a) * rr, 120 + Math.sin(a) * rr); } g.fill();
    g.strokeStyle = '#ffe080'; g.lineWidth = 5; g.beginPath(); g.moveTo(30, 200); g.lineTo(98, 200); g.stroke(); });
  const banners = [];
  const bT = ['#5a1a7a', '#1a3a8a', '#8a1a2a', '#1a6a5a'].map(bannerT);
  for (const s of [-1, 1]) for (let k = 0; k < 9; k++) { const z = -48 + k * 12;
    const b = mesh(new THREE.PlaneGeometry(4, 10, 1, 8), new THREE.MeshStandardMaterial({ map: bT[(k + (s > 0 ? 1 : 0)) % 4], side: THREE.DoubleSide, roughness: 0.85 }), HL, s * (HW - 2.3), 30, z, false);
    b.rotation.y = -s * PI / 2; b.userData.base = b.geometry.attributes.position.array.slice(); banners.push(b); }
  // the stage: steps, Grimvale's tall chair, the lectern, two braziers
  const SZ = HALL.stageZ, SY = HALL.stageY;
  mesh(wbox(40, SY, 16), MAT.stoneDk, HL, 0, SY / 2, SZ - 4);
  for (let k = 0; k < 3; k++) mesh(wbox(16, SY / 3 * (k + 1), 1.6), MAT.stone, HL, 0, SY / 6 * (k + 1), SZ + 4.8 - k * 1.6 + 1.6);
  mesh(wbox(40, 0.3, 16), MAT.carpet, HL, 0, SY + 0.15, SZ - 4, false);
  { const ch = new THREE.Group(); ch.position.set(0, SY, SZ - 8); HL.add(ch);
    mesh(wbox(5, 3, 4), MAT.woodDk, ch, 0, 1.5, 0); mesh(wbox(5, 13, 1), MAT.woodDk, ch, 0, 6.5, -1.6); mesh(new THREE.ConeGeometry(2.6, 3, 4), MAT.woodDk, ch, 0, 14.5, -1.6).rotation.y = PI / 4;
    mesh(new THREE.OctahedronGeometry(0.8, 0), glowM('#ff2030', 3), ch, 0, 11, -1.05, false); for (const s of [-1, 1]) mesh(wbox(0.8, 4, 4), MAT.gold, ch, s * 2.6, 2.4, 0); }
  { const lec = new THREE.Group(); lec.position.set(0, SY, SZ + 1); HL.add(lec); mesh(new THREE.CylinderGeometry(0.6, 1, 4, 8), MAT.woodDk, lec, 0, 2, 0); const top = mesh(wbox(3, 0.3, 2), MAT.woodDk, lec, 0, 4.1, 0); top.rotation.x = 0.3;
    mesh(new THREE.OctahedronGeometry(0.4, 0), glowM('#a060ff', 2), lec, 0, 4.8, 0, false); }
  const braziers = [];
  for (const s of [-1, 1]) { const b = new THREE.Group(); b.position.set(s * 12, SY, SZ + 3); HL.add(b);
    mesh(new THREE.CylinderGeometry(0.4, 0.8, 5, 8), MAT.iron, b, 0, 2.5, 0); mesh(new THREE.CylinderGeometry(2, 1.2, 1.4, 12), MAT.iron, b, 0, 5.4, 0);
    const L = new THREE.PointLight('#ff9a40', 260, 60, 1.6); L.position.set(0, 8, 0); b.add(L); const sp = sprite('#ff8a30', 8, b, [0, 7, 0], 0.7); braziers.push({ L, sp }); }
  // wall torches
  const torches = [];
  for (const s of [-1, 1]) for (let z = -42; z <= 42; z += 24) { const p = [s * (HW - 2.4), 11, z];
    mesh(wbox(0.6, 2.4, 0.6), MAT.iron, HL, p[0], p[1] - 1.4, p[2]); const sp = sprite('#ff9a40', 4, HL, p, 0.8); torches.push(sp);
    if (Math.abs(z) < 30) { const L = new THREE.PointLight('#ff9a50', 90, 40, 1.6); L.position.set(p[0] - s * 1.5, p[1], p[2]); HL.add(L); } }
  // floating candles (instanced) with flame points
  const NC = 180, candleM = new THREE.MeshStandardMaterial({ color: '#f4ecd8', roughness: 0.6, emissive: '#806040', emissiveIntensity: 0.2 });
  const candles = new THREE.InstancedMesh(new THREE.CylinderGeometry(0.22, 0.22, 1.6, 8), candleM, NC); candles.castShadow = false; HL.add(candles);
  const cData = []; const flameP = new Float32Array(NC * 3);
  for (let k = 0; k < NC; k++) cData.push([(R() - 0.5) * (HALL.w - 8), 14 + R() * 18, -55 + R() * 110, R() * 6]);
  const flameG = new THREE.BufferGeometry(); flameG.setAttribute('position', new THREE.BufferAttribute(flameP, 3));
  const flames = new THREE.Points(flameG, new THREE.PointsMaterial({ color: '#ffb050', size: 1.3, map: glowTex, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, sizeAttenuation: true })); HL.add(flames);
  const candleL = []; for (let k = 0; k < 4; k++) { const L = new THREE.PointLight('#ffb060', 120, 50, 1.4); L.position.set((k % 2 ? 1 : -1) * 10, 22, -30 + k * 20); HL.add(L); candleL.push(L); }
  // the thousand floating wands: a slow swirl of glowing sticks above the crowd (instanced, per-instance colour)
  const NW = 1000, wandG = new THREE.CylinderGeometry(0.05, 0.08, 1.4, 5); wandG.rotateZ(PI / 2);
  const wandsI = new THREE.InstancedMesh(wandG, new THREE.MeshBasicMaterial({ color: '#ffffff', toneMapped: false }), NW); HL.add(wandsI); wandsI.frustumCulled = false;
  const WCOL = ['#ff5a5a', '#ffb040', '#ffe060', '#6aff7a', '#50d0ff', '#7a8aff', '#c070ff', '#ff70d0', '#ffffff'];
  const wData = [], wGlowP = new Float32Array(NW * 3), wGlowC = new Float32Array(NW * 3);
  for (let k = 0; k < NW; k++) { const c = new THREE.Color(WCOL[k % WCOL.length]).multiplyScalar(2.2); wandsI.setColorAt(k, c); wGlowC.set([c.r * 0.35, c.g * 0.35, c.b * 0.35], k * 3);
    wData.push({ a: R() * PI * 2, rr: 2 + R() * 22, y: 15 + R() * 22, z: -52 + R() * 100, sp: (0.05 + R() * 0.12) * (R() > 0.5 ? 1 : -1), ph: R() * 6, spin: R() * 6 }); }
  const wGlowG = new THREE.BufferGeometry(); wGlowG.setAttribute('position', new THREE.BufferAttribute(wGlowP, 3)); wGlowG.setAttribute('color', new THREE.BufferAttribute(wGlowC, 3));
  const wGlow = new THREE.Points(wGlowG, new THREE.PointsMaterial({ size: 2.2, map: glowTex, vertexColors: true, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending })); HL.add(wGlow); wGlow.frustumCulled = false;
  const dm = new THREE.Object3D();
  // the glowing circle on the floor where the kids stand to be chosen
  const runeT = canvasTex(512, 512, (g, w) => { const c = w / 2; g.strokeStyle = '#fff'; g.lineWidth = 8; for (const rr of [240, 210, 120]) { g.beginPath(); g.arc(c, c, rr, 0, 7); g.stroke(); }
    g.lineWidth = 5; for (let k = 0; k < 6; k++) { const a = k / 6 * PI * 2; g.beginPath(); g.moveTo(c + Math.cos(a) * 210, c + Math.sin(a) * 210); g.lineTo(c + Math.cos(a + 2.09) * 210, c + Math.sin(a + 2.09) * 210); g.stroke(); }
    g.font = FONT(700, 30, 'Georgia, serif'); g.fillStyle = '#fff'; g.textAlign = 'center'; for (let k = 0; k < 24; k++) { const a = k / 24 * PI * 2; g.save(); g.translate(c + Math.cos(a) * 226, c + Math.sin(a) * 226); g.rotate(a + PI / 2); g.fillText('ᚠᚢᚦᚨᚱᚲᚷᚹ'[k % 8], 0, 10); g.restore(); } });
  const runeM = add('#80b0ff'); runeM.map = runeT; runeM.opacity = 0.8;
  const rune = mesh(new THREE.PlaneGeometry(9, 9), runeM, HL, SPOT[0], 0.08, SPOT[1], false); rune.rotation.x = -PI / 2;
  const runeL = new THREE.PointLight('#80b0ff', 0, 20, 1.5); runeL.position.set(SPOT[0], 3, SPOT[1]); HL.add(runeL);
  const runeBeam = mesh(new THREE.CylinderGeometry(2.4, 3.0, 30, 24, 1, true), add("#80b0ff"), HL, SPOT[0], 15, SPOT[1], false); runeBeam.material.opacity = 0.0; runeBeam.material.side = THREE.DoubleSide;
  // the dusty box in the corner, cobwebs, a few old crates
  const boxG = new THREE.Group(); boxG.position.set(BOX[0], 0, BOX[1]); boxG.rotation.y = 0.5; HL.add(boxG);
  const dustyM = tm('wood', '#6a5440');
  mesh(wbox(3, 2, 2.2), dustyM, boxG, 0, 1, 0); const lid = mesh(wbox(3.1, 0.25, 2.3), dustyM, boxG, 0, 2.15, -1.1); lid.geometry.translate(0, 0, 1.15); lid.rotation.x = -0.6;
  for (const [x, z, s] of [[3.2, 0.5, 1.4], [-2.6, 1.6, 1.1], [0.5, -2.6, 1.6]]) { const c = mesh(wbox(2 * s, 2 * s, 2 * s), dustyM, boxG, x, s, z); c.rotation.y = R(); }
  const webT = canvasTex(256, 256, (g, w) => { g.strokeStyle = 'rgba(255,255,255,0.7)'; g.lineWidth = 1.5; for (let k = 0; k < 9; k++) { g.beginPath(); g.moveTo(0, 0); const a = k / 8 * PI / 2; g.lineTo(Math.cos(a) * 256, Math.sin(a) * 256); g.stroke(); }
    for (let rr = 30; rr < 256; rr += 30) { g.beginPath(); for (let k = 0; k <= 8; k++) { const a = k / 8 * PI / 2; g.lineTo(Math.cos(a) * rr * (0.9 + 0.1 * Math.sin(k * 3)), Math.sin(a) * rr); } g.stroke(); } });
  const web = mesh(new THREE.PlaneGeometry(5, 5), new THREE.MeshBasicMaterial({ map: webT, transparent: true, opacity: 0.6, depthWrite: false, side: THREE.DoubleSide }), boxG, -1.5, 3.5, -1.3, false); web.rotation.set(0, 0.3, PI);
  const dustP = new Float32Array(120 * 3); for (let k = 0; k < 120; k++) dustP.set([(R() - 0.5) * 7, R() * 6, (R() - 0.5) * 7], k * 3);
  const dustG = new THREE.BufferGeometry(); dustG.setAttribute('position', new THREE.BufferAttribute(dustP, 3));
  const boxDust = new THREE.Points(dustG, new THREE.PointsMaterial({ color: '#e8d8b0', size: 0.12, map: glowTex, transparent: true, opacity: 0.7, depthWrite: false, blending: THREE.AdditiveBlending })); boxG.add(boxDust);
  const boxL = new THREE.PointLight('#ffd890', 30, 14, 1.6); boxL.position.set(0, 4, 2); boxG.add(boxL);

  // =====================================================================================================
  // CITY (and the sky around the arena)
  // =====================================================================================================
  const CT = new THREE.Group(); W.add(CT);
  const CX = CITY.x, CZ = CITY.z;
  // the plaza island: cobbled top, fountain, lanterns, stalls
  const plaza = rockIsland(CT, CX, 0, CZ, 70, 90, 3, { top: MAT.cobble, crystals: 9, ci: 0, grassTop: false });
  mesh(new THREE.CylinderGeometry(6, 7, 1.6, 24), MAT.stone, CT, CX, 0.8, CZ + 10); mesh(new THREE.CylinderGeometry(5.4, 5.4, 0.3, 24), new THREE.MeshStandardMaterial({ color: '#3a8ac8', roughness: 0.05, metalness: 0.2, emissive: '#1a4a8a', emissiveIntensity: 0.6 }), CT, CX, 1.5, CZ + 10, false);
  crystal(CT, CX, 1.6, CZ + 10, 3, 1);
  const lanterns = [];
  for (let k = 0; k < 14; k++) { const a = k / 14 * PI * 2, d = 40 + (k % 2) * 14; const x = CX + Math.cos(a) * d, z = CZ + Math.sin(a) * d;
    mesh(new THREE.CylinderGeometry(0.2, 0.3, 8, 6), MAT.iron, CT, x, 4, z); mesh(wbox(1.2, 1.6, 1.2), MAT.winWarm, CT, x, 8.6, z, false); lanterns.push(sprite('#ffb860', 5, CT, [x, 8.6, z], 0.6)); }
  // towers: around the plaza and on smaller islands; Grimvale's tower at TOWER
  const roofs = [MAT.roofB, MAT.roofP, MAT.roofR, MAT.roofT];
  const cityTowers = [];
  for (let k = 0; k < 9; k++) { const a = k / 9 * PI * 2 + 0.3, d = 52 + (k % 3) * 6; const x = CX + Math.cos(a) * d, z = CZ + Math.sin(a) * d - 10;
    if (z < CZ - 50 && Math.abs(x - CX) < 25) continue;
    cityTowers.push(tower(CT, x, 0, z, 5 + (k % 3) * 1.5, 30 + (k * 13) % 34, roofs[k % 4], 20 + k)); }
  // houses with pointed roofs along the plaza edge
  for (let k = 0; k < 14; k++) { const a = k / 14 * PI * 2 + 0.12, d = 30; const x = CX + Math.cos(a) * d, z = CZ + Math.sin(a) * d;
    if (Math.abs(a - PI * 1.5) < 0.5) continue;
    const H = new THREE.Group(); H.position.set(x, 0, z); H.rotation.y = -a + PI / 2; CT.add(H);
    mesh(wbox(8, 9, 7), R() > 0.5 ? MAT.plaster : MAT.plasterB, H, 0, 4.5, 0); const rf = mesh(new THREE.ConeGeometry(6.4, 6, 4), roofs[k % 4], H, 0, 12, 0); rf.rotation.y = PI / 4; rf.scale.set(1, 1, 0.85);
    for (const s of [-1, 1]) mesh(new THREE.PlaneGeometry(1.4, 2), MAT.winWarm, H, s * 2, 5.5, 3.6, false);
    mesh(new THREE.PlaneGeometry(2, 3.4), MAT.woodDk, H, 0, 1.7, 3.6, false); }
  // Grimvale's tower: the tallest, dark with a red-lit window and a balcony at the top
  const GT = new THREE.Group(); GT.position.set(TOWER[0], 0, TOWER[1]); CT.add(GT);
  rockIsland(CT, TOWER[0], 0, TOWER[1], 26, 60, 9, { crystals: 5, ci: 2 });
  mesh(wcyl(9, 12, TOWER[2], 24), MAT.stoneDk, GT, 0, TOWER[2] / 2, 0);
  for (let k = 0; k < 6; k++) mesh(new THREE.CylinderGeometry(12.6 - k * 0.5, 12.6 - k * 0.5, 1, 24), MAT.stone, GT, 0, 20 + k * 26, 0);
  mesh(new THREE.CylinderGeometry(14, 12, 2, 24), MAT.stone, GT, 0, TOWER[2] - 8, 0);                            // the top balcony
  for (let k = 0; k < 24; k++) { const a = k / 24 * PI * 2; mesh(new THREE.CylinderGeometry(0.2, 0.2, 1.3, 5), MAT.iron, GT, Math.cos(a) * 13.6, TOWER[2] - 6.35, Math.sin(a) * 13.6); }
  mesh(new THREE.TorusGeometry(13.6, 0.18, 6, 48).rotateX(PI / 2), MAT.iron, GT, 0, TOWER[2] - 5.7, 0);
  mesh(new THREE.ConeGeometry(12, 40, 24), MAT.roofG, GT, 0, TOWER[2] + 20, 0); mesh(new THREE.ConeGeometry(1, 8, 6), MAT.gold, GT, 0, TOWER[2] + 43, 0);
  const gWinM = glowM('#ff3a30', 2.4); const gWin = mesh(new THREE.PlaneGeometry(4, 7), gWinM, GT, 0, TOWER[2] - 3.5, 9.06, false);
  mesh(new THREE.CircleGeometry(2, 12, 0, PI), gWinM, GT, 0, TOWER[2], 9.06, false);
  const bars = new THREE.Group(); GT.add(bars); for (let k = -3; k <= 3; k++) mesh(new THREE.CylinderGeometry(0.15, 0.15, 7.5, 5), MAT.iron, bars, k * 0.8, TOWER[2] - 3.5, 11.2); for (const y of [-6.5, -0.5]) mesh(wbox(5.6, 0.25, 0.25), MAT.iron, bars, 0, TOWER[2] + y, 11.2); bars.visible = false;
  const gWinL = new THREE.PointLight('#ff3a30', 0, 40, 1.4); gWinL.position.set(0, TOWER[2] - 3, 14); GT.add(gWinL);
  // more islands around with trees, crystals and towers
  const isles = [];
  for (const [dx, dy, dz, rad, seed, t] of [[-150, -20, -60, 30, 40, 1], [160, 10, -40, 26, 41, 1], [-120, 30, 120, 22, 42, 0], [140, -40, 110, 34, 43, 1], [-40, -70, -220, 40, 44, 1], [220, 40, -200, 28, 45, 0], [-240, 20, -180, 30, 46, 1], [60, 60, 260, 20, 47, 0]]) {
    const I = rockIsland(CT, CX + dx, dy, CZ + dz, rad, rad * 1.6, seed, { crystals: 4, ci: seed % 4 }); isles.push({ I, y: dy, ph: seed });
    const r = rnd(seed); for (let k = 0; k < 4; k++) { const a = r() * 6.3, d = r() * rad * 0.7; tree(I, Math.cos(a) * d, 0, Math.sin(a) * d, 0.8 + r() * 0.6, r); }
    if (t) tower(I, 0, 0, 0, 5 + r() * 3, 26 + r() * 30, roofs[seed % 4], seed + 7); }
  // giant crystals holding the city up: huge glowing clusters under the plaza (beyond the small ones)
  const bigCry = [crystal(CT, CX - 20, -60, CZ - 10, 26, 0, true, 0.2), crystal(CT, CX + 25, -55, CZ + 15, 22, 1, true, 0.2), crystal(CT, CX + 5, -80, CZ - 30, 30, 3, true, 0.2)];
  const cryL = new THREE.PointLight('#a070ff', 0, 300, 1.2); cryL.position.set(CX, -50, CZ); CT.add(cryL);
  const cityClouds = clouds(CT, CX, CZ, 46, -160, 40, 600, 7);
  // moving staircases: flights of steps floating between the towers, sliding and turning
  function flight(parent, n, w = 4, step = [0, 1, 1.4], mat = MAT.stone) {
    const parts = []; for (let k = 0; k < n; k++) parts.push(wbox(w, 0.7, step[2] + 0.1).translate(0, k * step[1], k * step[2]));
    const g = mergeGeometries(parts); const o = mesh(g, mat, parent); return o;
  }
  const cityStairs = [];
  for (let k = 0; k < 6; k++) { const o = flight(CT, 14, 4, [0, 1, 1.4], k % 2 ? MAT.stone : MAT.woodP); o.userData = { p: [CX + (k - 2.5) * 22, 10 + (k % 3) * 14, CZ - 30 + (k % 2) * 50], ph: k * 1.7 }; cityStairs.push(o); }
  // broom riders (simple figures) and owls with letters
  const robeCols = ['#5a2a8a', '#2a4a9a', '#8a2a3a', '#2a7a6a', '#a06a1a', '#3a3a5a'];
  // blocky Roblox-style crowd (R6 proportions like the cast): instanced robe (torso + arms), legs, skin (head with a face + hands), hair
  const faceT = canvasTex(256, 256, (g, w, h) => { g.fillStyle = '#ffffff'; g.fillRect(0, 0, w, h);
    g.fillStyle = '#1a1414'; for (const ex of [88, 168]) { g.beginPath(); g.ellipse(ex, 112, 13, 19, 0, 0, PI * 2); g.fill(); }
    g.fillStyle = '#ffffff'; for (const ex of [92, 172]) { g.beginPath(); g.arc(ex, 104, 5, 0, PI * 2); g.fill(); }
    g.strokeStyle = '#1a1414'; g.lineWidth = 9; g.lineCap = 'round'; g.beginPath(); g.arc(128, 150, 34, 0.2 * PI, 0.8 * PI); g.stroke(); });
  const boxUV = (geo, front) => { const uv = geo.attributes.uv; for (let i = 0; i < uv.count; i++) { const face = Math.floor(i / 4); if (face === 4 && front) continue; uv.setXY(i, 0.02, 0.98); } return geo; };
  const cB = (w, hh, d, x, y, z, front = false) => boxUV(new THREE.BoxGeometry(w, hh, d), front).translate(x, y, z);
  const robeGeo = mergeGeometries([cB(1.9, 2.0, 1.0, 0, 3.0, 0), cB(0.85, 1.7, 0.9, -1.4, 3.15, 0), cB(0.85, 1.7, 0.9, 1.4, 3.15, 0), cB(2.0, 0.5, 1.05, 0, 2.15, 0)]);
  const legGeo = mergeGeometries([cB(0.9, 2.0, 0.92, -0.48, 1.0, 0), cB(0.9, 2.0, 0.92, 0.48, 1.0, 0)]);
  const skinGeo = mergeGeometries([cB(1.25, 1.2, 1.15, 0, 4.62, 0, true), cB(0.8, 0.45, 0.85, -1.4, 2.08, 0), cB(0.8, 0.45, 0.85, 1.4, 2.08, 0)]);
  const hairGeo = mergeGeometries([cB(1.38, 0.42, 1.28, 0, 5.3, -0.02), cB(1.38, 0.8, 0.3, 0, 4.95, -0.52)]);
  const skinCols = ['#f0c8a0', '#c89070', '#8a5a3a', '#e0b090', '#f8d8b8'], hairCols = ['#2a1a10', '#5a3418', '#c88a3a', '#1a1a1a', '#8a2a1a', '#e0c070'], legCols = ['#2a2a3a', '#3a2a1a', '#1a2a4a', '#4a4a4a'];
  function blockCrowd(parent, N, seed) {
    const r = rnd(seed), ms = [[robeGeo, robeCols, 0.8, null], [legGeo, legCols, 0.85, null], [skinGeo, skinCols, 0.6, faceT], [hairGeo, hairCols, 0.7, null]].map(([g, cols, ro, map]) => {
      const m = new THREE.InstancedMesh(g, new THREE.MeshStandardMaterial({ roughness: ro, map }), N); m.frustumCulled = false; parent.add(m);
      for (let k = 0; k < N; k++) m.setColorAt(k, new THREE.Color(cols[Math.floor(r() * cols.length)])); return m; });
    return { meshes: ms, set(k, mtx) { for (const m of ms) m.setMatrixAt(k, mtx); }, done() { for (const m of ms) m.instanceMatrix.needsUpdate = true; }, set visible(v) { for (const m of ms) m.visible = v; } };
  }
  function broomRider(parent, col, seed) {
    const r = rnd(seed), B = new THREE.Group(); parent.add(B);
    mesh(new THREE.CylinderGeometry(0.12, 0.12, 6, 6).rotateX(PI / 2), MAT.wood, B, 0, 0, 0);
    mesh(new THREE.ConeGeometry(0.6, 2, 10).rotateX(-PI / 2), tm('wood', '#c8a050'), B, 0, 0, -3.6);
    const rob = std(col); mesh(wbox(1.6, 2, 1), rob, B, 0, 1.6, -0.3); for (const s of [-1, 1]) mesh(wbox(0.6, 1.6, 0.7), rob, B, s * 0.5, 0.4, 0.2).rotation.x = -1.2;
    mesh(new THREE.SphereGeometry(0.62, 14, 10), std(['#f0c8a0', '#c89070', '#8a5a3a'][Math.floor(r() * 3)]), B, 0, 3.2, -0.3);
    if (r() > 0.4) mesh(new THREE.ConeGeometry(0.75, 1.8, 10), rob, B, 0, 4.4, -0.4).rotation.x = -0.3;
    const sc = mesh(new THREE.PlaneGeometry(0.5, 3, 1, 6).translate(0, -1.5, 0), std(['#ffd040', '#d03030', '#3070d0'][seed % 3], { side: THREE.DoubleSide }), B, 0, 3.0, -0.6, false); sc.rotation.x = 1.2;
    const tr = sprite(col, 2.5, B, [0, 0, -4.4], 0.5);
    return B;
  }
  const riders = []; for (let k = 0; k < 8; k++) { const B = broomRider(CT, robeCols[k % 6], 70 + k); B.userData = { k }; riders.push(B); }
  const owlM = std('#8a6a4a'), owlW = std('#c8a880'), envM = std('#f4ecd8');
  const owls = [];
  for (let k = 0; k < 9; k++) { const O = new THREE.Group(); CT.add(O);
    mesh(new THREE.SphereGeometry(0.9, 10, 8), owlM, O, 0, 0, 0).scale.set(1, 1.2, 1); mesh(new THREE.SphereGeometry(0.7, 10, 8), owlW, O, 0, 1.1, 0.2);
    for (const s of [-1, 1]) { mesh(new THREE.SphereGeometry(0.18, 8, 6), glowM('#ffcc30', 1.5), O, s * 0.28, 1.2, 0.8, false); }
    const wl = new THREE.Group(), wr = new THREE.Group(); O.add(wl, wr);
    mesh(new THREE.PlaneGeometry(2.4, 1.1).translate(1.2, 0, 0), new THREE.MeshStandardMaterial({ color: '#7a5a3a', side: THREE.DoubleSide }), wl, 0, 0, 0, false); mesh(new THREE.PlaneGeometry(2.4, 1.1).translate(-1.2, 0, 0), new THREE.MeshStandardMaterial({ color: '#7a5a3a', side: THREE.DoubleSide }), wr, 0, 0, 0, false);
    wl.rotation.x = wr.rotation.x = PI / 2; mesh(wbox(1.0, 0.1, 0.7), envM, O, 0, -1.0, 0.3, false);
    O.userData = { wl, wr, k }; owls.push(O); }
  // the street crowd for the ending (instanced simple figures, coloured robes)
  const NCR = 260, crowdG = mergeGeometries([new THREE.BoxGeometry(1.6, 2.2, 1).translate(0, 2.2, 0), new THREE.BoxGeometry(1.5, 1.4, 1).translate(0, 0.7, 0)]);
  const crowdHG = new THREE.SphereGeometry(0.62, 10, 8).translate(0, 3.9, 0);
  const crowdX = blockCrowd(CT, NCR, 81);
  const cdat = [];
  { const r = rnd(81); let n = 0; while (n < NCR) { const a = r() * PI * 2, d = 10 + r() * 46; const x = Math.cos(a) * d, z = Math.sin(a) * d + 18; if (Math.hypot(x, z + 12) < 17 || (Math.abs(x) < 6 && z > -12 && z < 40) || Math.hypot(x, z - 10) < 9) continue;
    cdat.push({ x: CX + x, z: CZ + z, ph: r() * 6, ry: Math.atan2(-x, -z + 10) }); n++; } }
  const confettiN = 600, confP = new Float32Array(confettiN * 3), confC = new Float32Array(confettiN * 3);
  for (let k = 0; k < confettiN; k++) { const c = new THREE.Color(['#ff5a5a', '#ffd040', '#50d0ff', '#6aff7a', '#ff70d0', '#c070ff'][k % 6]); confC.set([c.r, c.g, c.b], k * 3); }
  const confG = new THREE.BufferGeometry(); confG.setAttribute('position', new THREE.BufferAttribute(confP, 3)); confG.setAttribute('color', new THREE.BufferAttribute(confC, 3));
  const confetti = new THREE.Points(confG, new THREE.PointsMaterial({ size: 0.5, vertexColors: true, transparent: true, depthWrite: false })); CT.add(confetti); confetti.frustumCulled = false;
  const sunL = new THREE.DirectionalLight('#ffe0c0', 0); sunL.position.set(CX - 300, 260, CZ - 380); sunL.target.position.set(CX, 0, CZ); scene.add(sunL, sunL.target);
  sunL.castShadow = true; sunL.shadow.mapSize.set(2048, 2048); Object.assign(sunL.shadow.camera, { left: -120, right: 120, top: 120, bottom: -120, near: 100, far: 900 }); sunL.shadow.bias = -0.0006;

  // =====================================================================================================
  // ARENA
  // =====================================================================================================
  const AR = new THREE.Group(); W.add(AR);
  const AX = ARENA.x, AZ = ARENA.z, AR_ = ARENA.r;
  rockIsland(AR, AX, 0, AZ, 62, 80, 17, { top: MAT.slab, crystals: 8, ci: 1, grassTop: false });
  const arenaT = canvasTex(1024, 1024, (g, w) => { const c = w / 2; g.fillStyle = '#9a9488'; g.fillRect(0, 0, w, w);
    for (let k = 0; k < 900; k++) { g.fillStyle = `rgba(${60 + R() * 60},${60 + R() * 50},${50 + R() * 50},0.25)`; g.fillRect(R() * w, R() * w, 6 + R() * 30, 6 + R() * 30); }
    g.strokeStyle = 'rgba(40,30,30,0.5)'; g.lineWidth = 4; for (let rr = 60; rr < 512; rr += 70) { g.beginPath(); g.arc(c, c, rr, 0, 7); g.stroke(); }
    for (let k = 0; k < 24; k++) { const a = k / 24 * PI * 2; g.beginPath(); g.moveTo(c + Math.cos(a) * 60, c + Math.sin(a) * 60); g.lineTo(c + Math.cos(a) * 512, c + Math.sin(a) * 512); g.stroke(); }
    g.strokeStyle = '#d8a83c'; g.lineWidth = 14; g.beginPath(); g.arc(c, c, 470, 0, 7); g.stroke(); g.beginPath(); g.moveTo(c, 120); g.lineTo(c, w - 120); g.stroke();
    g.fillStyle = '#d8a83c'; g.beginPath(); for (let k = 0; k < 10; k++) { const a = -PI / 2 + k * PI / 5, rr = k % 2 ? 26 : 60; g.lineTo(c + Math.cos(a) * rr, c + Math.sin(a) * rr); } g.fill(); });
  const arenaFloor = mesh(new THREE.CircleGeometry(AR_, 64), new THREE.MeshStandardMaterial({ map: arenaT, roughness: 0.85 }), AR, AX, 0.12, AZ, false); arenaFloor.rotation.x = -PI / 2; arenaFloor.receiveShadow = true;
  mesh(new THREE.TorusGeometry(AR_ + 0.5, 0.6, 8, 64).rotateX(PI / 2), MAT.stone, AR, AX, 0.6, AZ);
  // stands: tiers of stone benches in a ring, with an opening on each side (for the duelists)
  const tierG = []; for (let k = 0; k < 6; k++) { const r0 = AR_ + 4 + k * 3; tierG.push(new THREE.CylinderGeometry(r0 + 3, r0 + 3, 1.6 + k * 1.6, 48, 1, true, 0.25, PI - 0.5).translate(0, (1.6 + k * 1.6) / 2, 0)); tierG.push(new THREE.CylinderGeometry(r0 + 3, r0 + 3, 1.6 + k * 1.6, 48, 1, true, PI + 0.25, PI - 0.5).translate(0, (1.6 + k * 1.6) / 2, 0)); }
  for (let k = 0; k < 6; k++) { const r0 = AR_ + 4 + k * 3; for (const a0 of [0.25, PI + 0.25]) { const ring = new THREE.RingGeometry(r0, r0 + 3, 48, 1, a0, PI - 0.5); ring.rotateX(-PI / 2); ring.translate(0, 1.6 + k * 1.6, 0); tierG.push(ring); } }
  const stands = mesh(mergeGeometries(tierG.map(g => g.toNonIndexed())), new THREE.MeshStandardMaterial({ map: TEX.rock?.map, color: '#8a8478', roughness: 0.9, side: THREE.DoubleSide }), AR, AX, 0, AZ);
  stands.material.map = MAT.stone.map; stands.material.normalMap = MAT.stone.normalMap;
  // the crowd in the stands (instanced figures), Grimvale's box with a canopy
  const NS = 420, standX = blockCrowd(AR, NS, 91);
  const sdat = [];
  { const r = rnd(91); let n = 0; while (n < NS) { const k = Math.floor(r() * 6), a0 = r() > 0.5 ? 0.3 : PI + 0.3, a = a0 + r() * (PI - 0.6); const rr = AR_ + 5.5 + k * 3;
    sdat.push({ x: AX + Math.cos(a) * rr, y: 1.6 + k * 1.6, z: AZ + Math.sin(a) * rr, ph: r() * 6, ry: Math.atan2(-Math.cos(a), -Math.sin(a)) });
    n++; } }
  const boxA = PI / 2, gbox = new THREE.Group(); gbox.position.set(AX + Math.cos(boxA) * (AR_ + 20), 10, AZ + Math.sin(boxA) * (AR_ + 20)); gbox.rotation.y = PI; AR.add(gbox);
  mesh(wbox(14, 10, 8), MAT.stoneDk, gbox, 0, -5, 0); mesh(wbox(14, 0.6, 8), MAT.carpet, gbox, 0, 0.3, 0); mesh(wbox(15, 0.6, 9), new THREE.MeshStandardMaterial({ color: '#5a1a7a', roughness: 0.8, side: THREE.DoubleSide }), gbox, 0, 9, 0);
  for (const s of [-1, 1]) for (const z of [-1, 1]) mesh(new THREE.CylinderGeometry(0.3, 0.3, 9, 8), MAT.gold, gbox, s * 6.6, 4.5, z * 3.6);
  // banners on poles and braziers around the ring
  const aBanners = [], aFires = [];
  for (let k = 0; k < 12; k++) { const a = k / 12 * PI * 2 + PI / 12, rr = AR_ + 2.2; const x = AX + Math.cos(a) * rr, z = AZ + Math.sin(a) * rr;
    if (k % 2) { mesh(new THREE.CylinderGeometry(0.2, 0.2, 14, 6), MAT.iron, AR, x, 7, z); const b = mesh(new THREE.PlaneGeometry(2.6, 6, 1, 8), new THREE.MeshStandardMaterial({ map: bT[k % 4], side: THREE.DoubleSide, roughness: 0.85 }), AR, x, 10, z, false); b.rotation.y = -a + PI / 2; b.userData.base = b.geometry.attributes.position.array.slice(); aBanners.push(b); }
    else { mesh(new THREE.CylinderGeometry(0.4, 0.8, 4, 8), MAT.iron, AR, x, 2, z); mesh(new THREE.CylinderGeometry(1.4, 0.9, 1, 10), MAT.iron, AR, x, 4.4, z); aFires.push(sprite('#ff9a40', 6, AR, [x, 6, z], 0.7)); } }
  const arenaClouds = clouds(AR, AX, AZ, 40, -140, 60, 600, 9);
  const aSun = new THREE.DirectionalLight('#fff0d8', 0); aSun.position.set(AX - 200, 300, AZ - 160); aSun.target.position.set(AX, 0, AZ); scene.add(aSun, aSun.target);
  aSun.castShadow = true; aSun.shadow.mapSize.set(2048, 2048); Object.assign(aSun.shadow.camera, { left: -60, right: 60, top: 60, bottom: -60, near: 100, far: 700 }); aSun.shadow.bias = -0.0005;
  for (const [dx, dy, dz, rad, seed] of [[-180, -10, -90, 28, 50], [170, 20, -130, 22, 51], [-90, -50, 200, 34, 52], [210, -30, 120, 26, 53]]) {
    const I = rockIsland(AR, AX + dx, dy, AZ + dz, rad, rad * 1.6, seed, { crystals: 3, ci: seed % 4 }); const r = rnd(seed); for (let k = 0; k < 3; k++) tree(I, (r() - 0.5) * rad, 0, (r() - 0.5) * rad, 0.9, r); tower(I, 0, 0, 0, 5, 30, roofs[seed % 4], seed); }

  // =====================================================================================================
  // LIB: the Forbidden Library
  // =====================================================================================================
  const LB = new THREE.Group(); W.add(LB);
  const LX = LIB.x;
  const libStairs = [];   // { o, p, ry, n, dyn }
  const stoneSt = tm('rock', '#6a6070'), woodSt = tm('wood', '#5a3a22');
  function libFlight(x, y, z, ry, n, mat, dyn) { const G = new THREE.Group(); G.position.set(LX + x, y, z); G.rotation.y = ry; LB.add(G);
    const steps = []; for (let k = 0; k < n; k++) { const s = mesh(wbox(4.4, 0.8, 1.6), mat, G, 0, -k * 1.0, k * 1.5); steps.push(s);
      if (k % 3 === 0) for (const sx of [-1, 1]) { mesh(new THREE.CylinderGeometry(0.1, 0.1, 2.6, 5), MAT.iron, s, sx * 2.0, 1.4, 0, false); } }
    const L = { G, steps, p: [LX + x, y, z], ry, n, dyn }; libStairs.push(L); return L; }
  // the hero's path (index 0..4): a top landing with the door, then flights down
  const topLand = new THREE.Group(); topLand.position.set(LX, LIB.top, -20); LB.add(topLand);
  mesh(wbox(14, 1.2, 10), stoneSt, topLand, 0, -0.6, 0); mesh(wbox(8, 14, 1), MAT.woodDk, topLand, 0, 7, -5.2); mesh(wbox(10, 1.2, 1.4), MAT.stoneDk, topLand, 0, 14.4, -5);
  mesh(new THREE.PlaneGeometry(6, 12), new THREE.MeshBasicMaterial({ color: '#ffb060' }), topLand, 0, 6, -4.6, false);
  const P1 = libFlight(0, LIB.top - 0.4, -14, 0, 10, stoneSt, 0);     // steps go down toward +z
  const P2 = libFlight(-12, 52, 8, -PI / 2, 9, woodSt, 1);
  const P3 = libFlight(-24, 40, -6, PI, 9, stoneSt, 2);
  const P4 = libFlight(-10, 28, -22, PI / 2, 10, woodSt, 3);
  const P5 = libFlight(2, 16, -14, 0, 10, stoneSt, 4);
  const r9 = rnd(19);
  for (let k = 0; k < 16; k++) { const a = r9() * PI * 2, d = 26 + r9() * 40; libFlight(Math.cos(a) * d, 10 + r9() * 80, Math.sin(a) * d, r9() * PI * 2, 6 + Math.floor(r9() * 8), r9() > 0.5 ? stoneSt : woodSt, 10 + k); }
  // drifting bookshelf towers around the void
  const shelfM = tm('wood', '#4a2e1c'); const shelves = [];
  for (let k = 0; k < 14; k++) { const a = k / 14 * PI * 2 + r9() * 0.3, d = 58 + r9() * 30, h = 26 + r9() * 30; const S = new THREE.Group(); S.position.set(LX + Math.cos(a) * d, 10 + r9() * 40, Math.sin(a) * d); S.rotation.y = -a - PI / 2; LB.add(S);
    mesh(wbox(10, h, 3), shelfM, S, 0, 0, 0); const rows = Math.floor(h / 3.2);
    for (let rI = 0; rI < rows; rI++) { const y = -h / 2 + 1.6 + rI * 3.2; mesh(wbox(9.4, 0.25, 0.4), shelfM, S, 0, y - 1.4, 1.5, false);
      let x = -4.4; while (x < 4.2) { const bw = 0.3 + r9() * 0.35, bh = 1.8 + r9() * 0.9; mesh(new THREE.BoxGeometry(bw, bh, 1.6), BOOKC[Math.floor(r9() * BOOKC.length)], S, x + bw / 2, y - 1.3 + bh / 2, 1.1, false); x += bw + 0.04; } }
    S.userData = { y: S.position.y, ph: k }; shelves.push(S); }
  // the bottom: a round stone floor, the stone table, pillars, candles
  const runeL2 = add('#ffd070'); runeL2.map = runeT; runeL2.opacity = 0.35; const bRune = mesh(new THREE.PlaneGeometry(26, 26), runeL2, LB, LX, 0.06, 0, false); bRune.rotation.x = -PI / 2;
  const table = new THREE.Group(); table.position.set(LX, 0, 0); LB.add(table);
  mesh(new THREE.CylinderGeometry(1.4, 2.2, 3.4, 8), MAT.stone, table, 0, 1.7, 0); mesh(wbox(6, 0.8, 4), MAT.stone, table, 0, 3.8, 0);
  for (const [x, z] of [[-9, -9], [9, -9], [-9, 9], [9, 9]]) { mesh(new THREE.CylinderGeometry(1, 1.2, 14, 10), stoneSt, LB, LX + x, 7, z); mesh(new THREE.CylinderGeometry(0.3, 0.3, 1.2, 8), new THREE.MeshStandardMaterial({ color: '#f4ecd8' }), LB, LX + x, 14.6, z); sprite('#ffb050', 3, LB, [LX + x, 15.6, z], 0.9); }
  const libL = new THREE.PointLight('#ffd080', 120, 50, 1.5); libL.position.set(LX, 10, 4); LB.add(libL);
  const libTopL = new THREE.PointLight('#ffb060', 80, 40, 1.5); libTopL.position.set(LX, LIB.top + 8, -16); LB.add(libTopL);
  // floating candles + dust in the void
  const NLc = 120, lcP = new Float32Array(NLc * 3), lcD = []; for (let k = 0; k < NLc; k++) lcD.push([LX + (r9() - 0.5) * 120, r9() * 90, (r9() - 0.5) * 120, r9() * 6]);
  const lcG = new THREE.BufferGeometry(); lcG.setAttribute('position', new THREE.BufferAttribute(lcP, 3));
  const libCandles = new THREE.Points(lcG, new THREE.PointsMaterial({ color: '#ffb050', size: 1.4, map: glowTex, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending })); LB.add(libCandles); libCandles.frustumCulled = false;
  const pitM = new THREE.MeshBasicMaterial({ color: '#000000' }); mesh(new THREE.CylinderGeometry(300, 300, 2, 24), pitM, LB, LX, -60, 0, false);

  // =====================================================================================================
  // CAVE: the crystal caves
  // =====================================================================================================
  const CV = new THREE.Group(); W.add(CV);
  const VX = CAVE.x, VZ = CAVE.z;
  { const g = new THREE.PlaneGeometry(220, 220, 80, 80); g.rotateX(-PI / 2); const p = g.attributes.position;
    for (let i = 0; i < p.count; i++) { const x = p.getX(i), z = p.getZ(i); const d = Math.hypot(x, z + 15); p.setY(i, (noise2(x * 0.06, z * 0.06) - 0.5) * 2.5 * clamp01((d - 14) / 20) + Math.max(0, d - 60) * 0.5); }
    g.computeVertexNormals(); const uv = g.attributes.uv; for (let i = 0; i < uv.count; i++) uv.setXY(i, uv.getX(i) * 220, uv.getY(i) * 220); mesh(g, tm('rock', '#4a4058'), CV, VX, 0, VZ, false).receiveShadow = true; }
  { const g = new THREE.SphereGeometry(95, 64, 40, 0, PI * 2, 0, PI * 0.62); const p = g.attributes.position;
    for (let i = 0; i < p.count; i++) { const v = v3(p.getX(i), p.getY(i), p.getZ(i)); const n = noise2(v.x * 0.05 + v.y * 0.03, v.z * 0.05) - 0.5; v.multiplyScalar(1 + n * 0.4); p.setXYZ(i, v.x, v.y * 0.8, v.z); }
    g.computeVertexNormals(); const uv = g.attributes.uv; for (let i = 0; i < uv.count; i++) uv.setXY(i, uv.getX(i) * 400, uv.getY(i) * 160);
    const dome = mesh(g, new THREE.MeshStandardMaterial({ color: '#3a3248', side: THREE.BackSide, roughness: 0.95, map: MAT.stoneDk.map, normalMap: MAT.stoneDk.normalMap }), CV, VX, -6, VZ - 15, false); }
  // stalactites
  { const parts = []; const r = rnd(61); for (let k = 0; k < 90; k++) { const a = r() * PI * 2, d = 10 + r() * 70; const h = 4 + r() * 14; parts.push(new THREE.ConeGeometry(0.8 + r() * 1.6, h, 6).rotateX(PI).translate(Math.cos(a) * d, 64 - d * 0.35 - h / 2 + r() * 4, Math.sin(a) * d - 15)); }
    mesh(mergeGeometries(parts), MAT.stoneDk, CV, VX, 0, VZ, false); }
  // crystal clusters everywhere, some huge, with lights
  const caveCry = [], r6 = rnd(62);
  for (let k = 0; k < 46; k++) { const a = r6() * PI * 2, d = 16 + r6() * 62; const x = Math.cos(a) * d, z = Math.sin(a) * d - 15; if (Math.abs(x) < 12 && z > -8) continue;
    caveCry.push(crystal(CV, VX + x, 0, VZ + z, 2 + r6() * (d > 40 ? 9 : 4), k % 4, false, 0.25, r6)); }
  for (let k = 0; k < 18; k++) { const a = r6() * PI * 2, d = 20 + r6() * 50; crystal(CV, VX + Math.cos(a) * d, 52 - d * 0.3, VZ + Math.sin(a) * d - 15, 2 + r6() * 3, k % 4, true, 0.3, r6); }
  const caveL = CRY.map((c, k) => { const L = new THREE.PointLight(c, 300, 90, 1.3); L.position.set(VX + [-30, 30, -20, 25][k], 10, VZ + [-30, -35, 10, 8][k]); CV.add(L); return L; });
  // glowing pools
  for (const [x, z, s] of [[-26, 6, 8], [30, -6, 6], [-8, -56, 10]]) { const pm = mesh(new THREE.CircleGeometry(s, 32), new THREE.MeshStandardMaterial({ color: '#1a6aa8', emissive: '#2a8ad8', emissiveIntensity: 1.2, roughness: 0.05, metalness: 0.3 }), CV, VX + x, 0.25, VZ + z, false); pm.rotation.x = -PI / 2; }
  // the hole in the roof where the hero falls in, with a shaft of light
  const holeShaft = mesh(new THREE.CylinderGeometry(5, 9, 70, 20, 1, true), add('#c8b8ff'), CV, VX, 35, VZ, false); holeShaft.material.opacity = 0.12; holeShaft.material.side = THREE.DoubleSide;
  mesh(new THREE.CircleGeometry(5, 20), new THREE.MeshBasicMaterial({ color: '#ffe0a0' }), CV, VX, 66, VZ, false).rotation.x = PI / 2;
  const caveMotes = (() => { const n = 400, p = new Float32Array(n * 3); for (let k = 0; k < n; k++) p.set([VX + (r6() - 0.5) * 140, r6() * 60, VZ - 15 + (r6() - 0.5) * 140], k * 3);
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(p, 3)); const o = new THREE.Points(g, new THREE.PointsMaterial({ color: '#d0b0ff', size: 0.35, map: glowTex, transparent: true, opacity: 0.7, depthWrite: false, blending: THREE.AdditiveBlending })); CV.add(o); return o; })();
  // the morning exit: an opening in the far wall with daylight (the dragon flies out)
  const exitM = new THREE.MeshBasicMaterial({ color: new THREE.Color(2.2, 1.9, 1.4) }); const exitO = mesh(new THREE.CircleGeometry(16, 32), exitM, CV, VX, 40, VZ - 102, false);

  const SETS = { hall: HL, city: CT, arena: AR, lib: LB, cave: CV };

  function waveCloth(list, t, amp = 0.3) {
    for (const b of list) { const p = b.geometry.attributes.position, base = b.userData.base;
      for (let i = 0; i < p.count; i++) { const x = base[i * 3], y = base[i * 3 + 1]; p.setZ(i, base[i * 3 + 2] + Math.sin(t * 2.2 + y * 0.6 + x * 0.4 + b.position.z * 0.1) * amp * (0.3 + Math.abs(x) * 0.2 + (5 - y) * 0.06)); }
      p.needsUpdate = true; }
  }

  function update(t, S, camera) {
    const cpos = camera ? camera.position : null; const camNear = (x, y, z, a0, a1) => { if (!cpos) return 1; const d = Math.hypot(x - cpos.x, y - cpos.y, z - cpos.z); return Math.min(1, Math.max(0.001, (d - a0) / (a1 - a0))); };
    for (const [k, g] of Object.entries(SETS)) g.visible = S.set === k;
    const outside = S.set === 'city' || S.set === 'arena';
    sky.visible = outside; sky.position.copy(camera.position); skyU.time.value = t; skyU.mode.value = S.morning ?? 0;
    ceilU.time.value = t;
    sunL.intensity = S.set === 'city' ? lerp(1.0, 3.0, S.morning ?? 0) : 0; sunL.color.set((S.morning ?? 0) > 0.5 ? '#fff0d8' : '#ffb080');
    aSun.intensity = S.set === 'arena' ? 2.8 : 0;
    if (S.set === 'hall') {
      // the wands swirl; the circle glows when a wand is chosen
      for (let k = 0; k < NW; k++) { const d = wData[k], a = d.a + t * d.sp; const x = Math.cos(a) * d.rr, z = d.z + Math.sin(a) * d.rr * 0.5, y = d.y + Math.sin(t * 0.8 + d.ph) * 0.8;
        dm.position.set(x, y, z); dm.rotation.set(Math.sin(t * 0.5 + d.ph) * 0.4, a + d.spin, Math.sin(t * 0.7 + d.spin) * 0.3); dm.scale.setScalar(camNear(x, y, z, 3, 7)); dm.updateMatrix(); wandsI.setMatrixAt(k, dm.matrix); wGlowP.set([x, y, z], k * 3); }
      wandsI.instanceMatrix.needsUpdate = true; wGlowG.attributes.position.needsUpdate = true; wGlow.material.opacity = 0.9;
      for (let k = 0; k < NC; k++) { const c = cData[k]; const y = c[1] + Math.sin(t * 0.9 + c[3]) * 0.4; dm.position.set(c[0], y, c[2]); dm.rotation.set(0, 0, 0); dm.scale.setScalar(camNear(c[0], y, c[2], 5, 12)); dm.updateMatrix(); candles.setMatrixAt(k, dm.matrix); dm.scale.setScalar(1); flameP.set([c[0], y + 1.1 + Math.sin(t * 13 + c[3]) * 0.03, c[2]], k * 3); }
      candles.instanceMatrix.needsUpdate = true; flameG.attributes.position.needsUpdate = true;
      for (const L of candleL) L.intensity = 120 * (S.hallLights ?? 1);
      for (const b of braziers) { const f = 0.85 + Math.sin(t * 11 + b.L.position.x) * 0.08 + Math.sin(t * 23) * 0.05; b.L.intensity = 260 * f; b.sp.scale.setScalar(8 * f); }
      for (const sp of torches) sp.scale.setScalar(4 * (0.9 + Math.sin(t * 13 + sp.position.z) * 0.1));
      waveCloth(banners, t, 0.25);
      const sg = S.spot ?? 0; runeM.opacity = 0.25 + 0.75 * sg; runeM.color.set(S.spotCol || '#80b0ff'); runeL.intensity = 22 * sg; runeL.color.set(S.spotCol || '#80b0ff');
      runeBeam.material.opacity = 0; runeBeam.visible = false; runeBeam.material.color.set(S.spotCol || '#80b0ff'); rune.rotation.z = t * 0.3;
      boxDust.rotation.y = t * 0.05; lid.rotation.x = -0.6 - (S.boxOpen ?? 0) * 0.9;
    }
    if (S.set === 'city') {
      waveCloth(flags, t, 0.5);
      for (const o of cityStairs) { const d = o.userData; const k = t * 0.25 + d.ph; o.position.set(d.p[0] + Math.sin(k) * 10, d.p[1] + Math.sin(k * 1.3) * 3, d.p[2] + Math.cos(k * 0.8) * 8); o.rotation.y = k * 0.6; }
      riders.forEach(B => { const k = B.userData.k, a = t * (0.35 + k * 0.03) + k * 0.8, rr = 38 + (k % 4) * 12; const y = 30 + (k % 3) * 12 + Math.sin(t * 1.3 + k) * 3;
        B.position.set(CX + Math.cos(a) * rr, y, CZ + Math.sin(a) * rr); B.rotation.set(0, -a + (k % 2 ? 0 : PI), Math.sin(t * 2 + k) * 0.2); if (k % 2 === 0) B.rotation.y = -a + PI; else B.rotation.y = -a; B.visible = !S.noRiders; });
      owls.forEach(O => { const d = O.userData, a = t * 0.3 + d.k * 0.7, rr = 50 + d.k * 8; O.position.set(CX + Math.cos(-a) * rr, 45 + d.k * 3 + Math.sin(t + d.k) * 3, CZ + Math.sin(-a) * rr); O.rotation.y = a; const f = Math.sin(t * 9 + d.k) * 0.7; d.wl.rotation.y = f; d.wr.rotation.y = -f; });
      for (const c of cityClouds) { const d = c.userData, a = d.a + t * d.sp; c.position.set(d.cx + Math.cos(a) * d.d, d.y, d.cz + Math.sin(a) * d.d); c.material.color.set((S.morning ?? 0) > 0.5 ? '#ffffff' : '#ffb0c8'); c.material.opacity = (S.morning ?? 0) > 0.5 ? 0.85 : 0.55; }
      for (const I of isles) I.I.position.y = I.y + Math.sin(t * 0.4 + I.ph) * 1.5;
      cryL.intensity = 900 * (1 - 0.5 * (S.morning ?? 0));
      gWinM.emissiveIntensity = 2.4 * (1 + Math.sin(t * 3) * 0.2); gWinL.intensity = S.grimWin ?? 50; bars.visible = !!S.bars;
      const crowdOn = !!S.streetCrowd; crowdX.visible = crowdOn;
      if (crowdOn) { for (let k = 0; k < NCR; k++) { const d = cdat[k], j = Math.max(0, Math.sin(t * 8 + d.ph)) * (S.cheer ?? 0) * 0.8; dm.position.set(d.x, j, d.z); dm.rotation.set(0, d.ry, 0); dm.updateMatrix(); crowdX.set(k, dm.matrix); }
        crowdX.done(); }
      confetti.visible = (S.confetti ?? 0) > 0;
      if (confetti.visible) { const k0 = S.confetti; for (let k = 0; k < confettiN; k++) { const ph = k * 0.618, x = ((ph * 97) % 1 - 0.5) * 70, z = ((ph * 61) % 1 - 0.5) * 70 + 15; const fall = (k0 * (2 + (k % 5) * 0.4) + (k % 37)) % 40;
        confP.set([CX + x + Math.sin(t * 2 + k) * 1.5, 40 - fall, CZ + z + Math.cos(t * 1.7 + k) * 1.5], k * 3); } confG.attributes.position.needsUpdate = true; }
      for (const sp of lanterns) sp.material.opacity = 0.6 * (1 - (S.morning ?? 0) * 0.7);
    }
    if (S.set === 'arena') {
      waveCloth(aBanners, t, 0.4);
      for (let k = 0; k < NS; k++) { const d = sdat[k], j = Math.max(0, Math.sin(t * 9 + d.ph)) * (S.cheer ?? 0) * 0.7; dm.position.set(d.x, d.y + j, d.z); dm.rotation.set(0, d.ry, 0); dm.updateMatrix(); standX.set(k, dm.matrix); }
      standX.done();
      for (const sp of aFires) sp.scale.setScalar(6 * (0.9 + Math.sin(t * 12 + sp.position.x) * 0.1));
      for (const c of arenaClouds) { const d = c.userData, a = d.a + t * d.sp; c.position.set(d.cx + Math.cos(a) * d.d, d.y, d.cz + Math.sin(a) * d.d); c.material.color.set('#ffffff'); c.material.opacity = 0.85; }
    }
    if (S.set === 'lib') {
      // the hero's flights move (S.libMove 0..1 ramps them into motion); the steps vanish one by one (S.vanish = count)
      const mv = S.libMove ?? 0;
      for (const L of libStairs) { const k = L.dyn, ph = t * 0.6 + k;
        if (k >= 10) { L.G.position.set(L.p[0] + Math.sin(ph * 0.4) * 3, L.p[1] + Math.sin(ph * 0.5) * 2, L.p[2] + Math.cos(ph * 0.3) * 3); L.G.rotation.set(Math.sin(ph * 0.2) * 0.3, L.ry + t * 0.08 * (k % 2 ? 1 : -1), Math.sin(ph * 0.3) * 0.2); continue; }
        L.G.position.set(L.p[0] + Math.sin(ph) * 1.5 * mv, L.p[1] + Math.sin(ph * 1.3) * 1.2 * mv, L.p[2] + Math.cos(ph * 0.7) * 1.5 * mv);
        L.G.rotation.set(0, L.ry + (S.libSpin?.[k] ?? 0), (S.libFlip?.[k] ?? 0));
        L.steps.forEach((s, i) => { s.visible = !(k === 0 && i < (S.vanish ?? 0)); }); }
      for (const Sh of shelves) { Sh.position.y = Sh.userData.y + Math.sin(t * 0.3 + Sh.userData.ph) * 2; Sh.rotation.z = Math.sin(t * 0.2 + Sh.userData.ph) * 0.03; }
      for (let k = 0; k < NLc; k++) { const c = lcD[k]; lcP.set([c[0], c[1] + Math.sin(t * 0.8 + c[3]) * 0.6, c[2]], k * 3); } lcG.attributes.position.needsUpdate = true;
      libL.intensity = 30 * (S.bookGlow ?? 1); const dr = S.floorDrop ?? 0; table.position.y = -dr * dr * 40; bRune.visible = dr <= 0;
    }
    if (S.set === 'cave') {
      caveMotes.rotation.y = t * 0.01; holeShaft.material.opacity = 0.12 * (S.holeLight ?? 1);
      for (const [k, L] of caveL.entries()) L.intensity = 110 * (S.caveGlow ?? 1) * (0.9 + Math.sin(t * 1.3 + k) * 0.1);
      for (const m of cryM) m.emissiveIntensity = 1.6 * (S.caveGlow ?? 1) * (1 + (S.cryFlash ?? 0) * 2);
      exitO.visible = (S.exit ?? 0) > 0; exitM.color.setRGB(2.2 * (S.exit ?? 0), 1.9 * (S.exit ?? 0), 1.4 * (S.exit ?? 0));
    } else for (const m of cryM) m.emissiveIntensity = 1.6;
  }

  return { group: W, update, SETS, sky, sunL, aSun, libStairs, P: [P1, P2, P3, P4, P5], topLand, table, caveCry, GT, gbox, boxG, cryM, crystal, CRY };
}
