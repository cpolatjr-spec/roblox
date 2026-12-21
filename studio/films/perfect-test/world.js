// The world of "The Perfect Test": Greystone Academy. Four sets, far apart, one visible at a time (S.set):
//  'class' - the classroom (desks, chalkboard, the stuck wall clock, the countdown timer, tall windows, posters, the fire alarm)
//  'hall'  - the long corridor (lockers, clocks at 3:59, trophy case, banners, the front doors that burst open into sunlight)
//  'ext'   - the front of the school (stone facade with a clock tower, the carved rule, the courtyard, the iron gates)
//  'lib'   - the library atrium at night (ten floors of shelves, balconies, ladders, the flickering lamp, moonlit window)
// Everything animates from t and the state S only (update(t, S, camera)).
import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { rnd, noise2, lerp, clamp01, ramp, v3, CLASS, COLS, ROWS, TDESK, DESK_Y, DOOR, HALL, EXT, LIB } from './util.js';

const PI = Math.PI;

// box / plane geometry with UVs in world units (the texture library tiles per world unit)
export function wbox(w, h, d) {
  const g = new THREE.BoxGeometry(w, h, d), uv = g.attributes.uv;
  const dims = [[d, h], [d, h], [w, d], [w, d], [w, h], [w, h]];
  for (let f = 0; f < 6; f++) for (let k = 0; k < 4; k++) { const i = f * 4 + k; uv.setXY(i, uv.getX(i) * dims[f][0], uv.getY(i) * dims[f][1]); }
  return g;
}
export function wplane(w, h) { const g = new THREE.PlaneGeometry(w, h), uv = g.attributes.uv; for (let i = 0; i < uv.count; i++) uv.setXY(i, uv.getX(i) * w, uv.getY(i) * h); return g; }

// canvas texture helper
export function canvasTex(w, h, draw) {
  const c = document.createElement('canvas'); c.width = w; c.height = h; const g = c.getContext('2d'); draw(g, w, h);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; t.userData = { c, g }; return t;
}
const FONT = (wt, px, fam = 'Poppins, "Arial Black", sans-serif') => `${wt} ${px}px ${fam}`;
const SERIF = 'Georgia, "Times New Roman", serif';

export function buildWorld({ scene, tm, std, TEX, glowTex, softTex }) {
  const W = new THREE.Group(); scene.add(W);
  const mesh = (g, m, parent = W, x = 0, y = 0, z = 0, cast = true) => { const o = new THREE.Mesh(g, m); o.position.set(x, y, z); o.castShadow = cast; o.receiveShadow = true; parent.add(o); return o; };
  const glowM = (c, i = 2.5) => new THREE.MeshStandardMaterial({ color: c, emissive: c, emissiveIntensity: i, roughness: 0.4 });
  const basic = (map, o = {}) => new THREE.MeshBasicMaterial({ map, toneMapped: true, ...o });
  const sprite = (c, s, parent = W, p = [0, 0, 0], o = 1) => { const sp = new THREE.Sprite(new THREE.SpriteMaterial({ map: glowTex, color: c, transparent: true, opacity: o, depthWrite: false, blending: THREE.AdditiveBlending, fog: false })); sp.scale.setScalar(s); sp.position.set(...p); parent.add(sp); return sp; };
  const R = rnd(11);

  const MAT = {
    wallCream: tm('plaster', '#d9ccb0'), wallGreen: tm('plaster', '#5e7a64'), wallDark: tm('plaster', '#3e4a44'), ceiling: tm('plaster', '#e8e2d4'),
    floorWood: tm('wood', '#8a5a34'), wood: tm('wood', '#9a6a3c'), woodDk: tm('wood', '#5a3a22'), woodRed: tm('wood', '#6a2a1c'), woodPale: tm('wood', '#c8a070'),
    stone: tm('rock', '#8a8478'), stoneDk: tm('rock', '#5a5650'), slab: tm('slab', '#ffffff'), cobble: tm('cobble', '#ffffff'), grass: tm('grass', '#ffffff'),
    roof: tm('tiles', '#3a3c48'), iron: new THREE.MeshStandardMaterial({ color: '#1c1e22', metalness: 0.8, roughness: 0.4 }),
    brass: new THREE.MeshStandardMaterial({ color: '#c8963a', metalness: 1, roughness: 0.3 }),
    steel: new THREE.MeshStandardMaterial({ color: '#9aa0a8', metalness: 0.9, roughness: 0.35 }),
    locker: new THREE.MeshStandardMaterial({ color: '#2e5a8a', metalness: 0.55, roughness: 0.45 }),
    lockerR: new THREE.MeshStandardMaterial({ color: '#8a2e34', metalness: 0.55, roughness: 0.45 }),
    board: new THREE.MeshStandardMaterial({ color: '#1e3a2c', roughness: 0.9 }), chalkTray: tm('wood', '#7a5030'),
    glass: new THREE.MeshStandardMaterial({ color: '#a8c8e8', transparent: true, opacity: 0.25, roughness: 0.05, metalness: 0.2, depthWrite: false }),
    lamp: glowM('#fff4dc', 2.2), redGlow: glowM('#ff2020', 0), leaf: new THREE.MeshStandardMaterial({ color: '#3a6a34', roughness: 0.8 }),
    leaf2: new THREE.MeshStandardMaterial({ color: '#4e7e3a', roughness: 0.8 }), bark: tm('wood', '#4a3424'), hedge: new THREE.MeshStandardMaterial({ color: '#2e5a2e', roughness: 0.9 }),
    chairM: new THREE.MeshStandardMaterial({ color: '#3a4a6a', metalness: 0.4, roughness: 0.5 }),
  };
  const BOOKC = ['#8a2a2a', '#2a4a8a', '#2a6a3a', '#8a6a2a', '#5a2a6a', '#2a6a6a', '#a04a20', '#3a3a3a', '#c8b070', '#6a1a2a'].map(c => new THREE.MeshStandardMaterial({ color: c, roughness: 0.7 }));

  // ---------------- shared props ----------------
  // a clock face (canvas), hands are meshes so they can tick
  const clockFace = canvasTex(256, 256, (g, w) => {
    g.fillStyle = '#f8f4ea'; g.beginPath(); g.arc(128, 128, 124, 0, PI * 2); g.fill();
    g.strokeStyle = '#1a1a1a'; g.lineWidth = 8; g.stroke();
    g.fillStyle = '#1a1a1a'; g.font = FONT(700, 30, SERIF); g.textAlign = 'center'; g.textBaseline = 'middle';
    for (let k = 1; k <= 12; k++) { const a = k / 12 * PI * 2; g.fillText(String(k), 128 + Math.sin(a) * 92, 128 - Math.cos(a) * 92); }
    for (let k = 0; k < 60; k++) { const a = k / 60 * PI * 2, r0 = k % 5 ? 112 : 104; g.lineWidth = k % 5 ? 2 : 4; g.beginPath(); g.moveTo(128 + Math.sin(a) * r0, 128 - Math.cos(a) * r0); g.lineTo(128 + Math.sin(a) * 118, 128 - Math.cos(a) * 118); g.stroke(); }
    g.font = FONT(700, 14, SERIF); g.fillText('GREYSTONE', 128, 168);
  });
  const clocks = [];
  function makeClock(parent, r, x, y, z, ry = 0) {
    const C = new THREE.Group(); C.position.set(x, y, z); C.rotation.y = ry; parent.add(C);
    mesh(new THREE.CylinderGeometry(r * 1.08, r * 1.08, 0.3, 40).rotateX(PI / 2), MAT.woodDk, C, 0, 0, -0.1);
    mesh(new THREE.CircleGeometry(r, 40), new THREE.MeshStandardMaterial({ map: clockFace, roughness: 0.5 }), C, 0, 0, 0.07, false);
    const hand = (len, wd, col, z) => { const p = new THREE.Group(); p.position.z = z; C.add(p); mesh(new THREE.BoxGeometry(wd, len, 0.04).translate(0, len * 0.4, 0), new THREE.MeshStandardMaterial({ color: col, roughness: 0.4 }), p, 0, 0, 0, false); return p; };
    const hr = hand(r * 0.55, r * 0.09, '#111', 0.11), mn = hand(r * 0.85, r * 0.06, '#111', 0.13), sc = hand(r * 0.9, r * 0.025, '#c01818', 0.15);
    mesh(new THREE.CylinderGeometry(r * 0.06, r * 0.06, 0.1, 12).rotateX(PI / 2), MAT.brass, C, 0, 0, 0.18, false);
    const glassF = mesh(new THREE.CircleGeometry(r, 40), MAT.glass, C, 0, 0, 0.2, false);
    const o = { C, hr, mn, sc, r }; clocks.push(o); return o;
  }
  function setClock(o, hours, minutes, seconds) {
    o.hr.rotation.z = -((hours % 12) + minutes / 60) / 12 * PI * 2;
    o.mn.rotation.z = -(minutes + seconds / 60) / 60 * PI * 2;
    o.sc.rotation.z = -Math.floor(seconds) / 60 * PI * 2 - (seconds % 1 < 0.08 ? (seconds % 1) / 0.08 - 1 : 0) * PI * 2 / 60 * 0.0;
  }
  // books on a shelf row (instanced), returns the instanced mesh
  function bookRow(parent, x0, x1, y, z, dir, depth, seed, hMax = 1.6) {
    const r = rnd(seed), mats = []; const list = [];
    let x = x0;
    while (x < x1 - 0.3) { const w = 0.18 + r() * 0.26, h = hMax * (0.7 + r() * 0.3); list.push([x + w / 2, h, w, Math.floor(r() * BOOKC.length), r() < 0.08 ? (r() - 0.5) * 0.5 : 0]); x += w + 0.02; }
    const byM = {}; list.forEach(b => (byM[b[3]] = byM[b[3]] || []).push(b));
    const m4 = new THREE.Matrix4(), q = new THREE.Quaternion(), s = new THREE.Vector3(), p = new THREE.Vector3();
    for (const [mi, arr] of Object.entries(byM)) {
      const im = new THREE.InstancedMesh(new THREE.BoxGeometry(1, 1, 1), BOOKC[mi], arr.length); im.castShadow = false; im.receiveShadow = true;
      arr.forEach((b, k) => { q.setFromEuler(new THREE.Euler(0, 0, b[4])); s.set(b[2], b[1], depth * (0.85 + (k % 3) * 0.05));
        if (dir === 'x') p.set(b[0], y + b[1] / 2, z); else p.set(z, y + b[1] / 2, b[0]);
        if (dir !== 'x') { q.setFromEuler(new THREE.Euler(b[4], 0, 0)); s.set(depth * 0.9, b[1], b[2]); }
        m4.compose(p, q, s); im.setMatrixAt(k, m4); });
      parent.add(im);
    }
  }

  // ======================= CLASSROOM =======================
  const CL = new THREE.Group(); W.add(CL);
  const { w: CW, d: CD, h: CH } = CLASS, cz = (CLASS.front + CLASS.back) / 2;
  mesh(wbox(CW, 0.4, CD), MAT.floorWood, CL, 0, -0.2, cz);
  mesh(wbox(CW, 0.4, CD), MAT.ceiling, CL, 0, CH + 0.2, cz, false);
  mesh(wbox(CW, CH, 0.5), MAT.wallCream, CL, 0, CH / 2, CLASS.front - 0.25);
  mesh(wbox(CW, CH, 0.5), MAT.wallCream, CL, 0, CH / 2, CLASS.back + 0.25);
  mesh(wbox(0.5, CH, CD), MAT.wallCream, CL, -CW / 2 - 0.25, CH / 2, cz);
  // wainscot panels and skirting
  for (const [x, z, w, d] of [[0, CLASS.front + 0.05, CW, 0.2], [0, CLASS.back - 0.05, CW, 0.2], [-CW / 2 + 0.05, cz, 0.2, CD]]) { mesh(wbox(w, 4.2, d), MAT.woodDk, CL, x, 2.1, z); mesh(wbox(w + (w > 1 ? 0 : 0.1), 0.25, d + (d > 1 ? 0 : 0.1)), MAT.wood, CL, x, 4.3, z); }
  // window wall (+x): piers between tall windows, sills, glass, sky panels outside
  const winZ = [-14, -1, 12, 24 - 3];
  const outsideTex = canvasTex(256, 512, (g, w, h) => { const gr = g.createLinearGradient(0, 0, 0, h); gr.addColorStop(0, '#5a6aa8'); gr.addColorStop(0.55, '#b78ab0'); gr.addColorStop(0.8, '#e8a888'); gr.addColorStop(1, '#4a5a48'); g.fillStyle = gr; g.fillRect(0, 0, w, h);
    g.fillStyle = '#2e3e30'; for (let k = 0; k < 12; k++) { g.beginPath(); g.arc(k * 26 + 10, h * 0.86, 22 + (k % 3) * 8, 0, PI * 2); g.fill(); } });
  const skyWinM = new THREE.MeshBasicMaterial({ map: outsideTex, toneMapped: false, color: '#ffffff' });
  { let zc = CLASS.front; const ww = 7, wz = [-15, -3, 9, 21];
    for (const z of wz) { mesh(wbox(0.6, 3.6, ww), MAT.wallCream, CL, CW / 2 + 0.3, 1.8, z); mesh(wbox(0.8, 0.3, ww + 0.4), MAT.wood, CL, CW / 2 - 0.05, 3.75, z);
      mesh(wbox(0.6, CH - 13.6, ww), MAT.wallCream, CL, CW / 2 + 0.3, 13.6 + (CH - 13.6) / 2, z);
      const sp = mesh(new THREE.PlaneGeometry(ww, 10), skyWinM, CL, CW / 2 + 1.2, 8.8, z, false); sp.rotation.y = -PI / 2;
      mesh(wbox(0.15, 10, 0.18), MAT.woodPale, CL, CW / 2 + 0.2, 8.8, z); mesh(wbox(0.15, 0.18, ww), MAT.woodPale, CL, CW / 2 + 0.2, 8.8, z); }
    const piers = [CLASS.front, -18.5, -11.5, -6.5, 0.5, 5.5, 12.5, 17.5, 24.5, CLASS.back];
    for (let k = 0; k < piers.length - 1; k += 2) { const z0 = piers[k], z1 = piers[k + 1]; mesh(wbox(0.6, CH, z1 - z0), MAT.wallCream, CL, CW / 2 + 0.3, CH / 2, (z0 + z1) / 2); }
  }
  // sun/moon light shafts through the windows (additive planes), strength set per frame
  const shaftM = new THREE.MeshBasicMaterial({ color: '#ffe6b0', transparent: true, opacity: 0.0, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide, map: canvasTex(64, 256, (g, w, h) => { const gr = g.createLinearGradient(0, 0, 0, h); gr.addColorStop(0, 'rgba(255,255,255,0.9)'); gr.addColorStop(1, 'rgba(255,255,255,0)'); g.fillStyle = gr; g.fillRect(0, 0, w, h); }) });
  for (const z of [-15, -3, 9, 21]) { const s = mesh(new THREE.PlaneGeometry(6, 26), shaftM, CL, CW / 2 - 8, 6, z, false); s.rotation.set(0, PI / 2, -0.95); }
  // chalkboard + text canvas
  mesh(wbox(26, 8.4, 0.3), MAT.woodDk, CL, 0, 8.6, CLASS.front + 0.15);
  const boardTex = canvasTex(1024, 320, () => {});
  const boardM = new THREE.MeshStandardMaterial({ map: boardTex, roughness: 0.95 });
  mesh(new THREE.PlaneGeometry(25, 7.6), boardM, CL, 0, 8.6, CLASS.front + 0.32, false);
  mesh(wbox(25, 0.25, 0.6), MAT.chalkTray, CL, 0, 4.7, CLASS.front + 0.5);
  for (let k = 0; k < 5; k++) mesh(new THREE.CylinderGeometry(0.06, 0.06, 0.5, 8).rotateZ(PI / 2), std('#f4f4f0'), CL, -8 + k * 1.1, 4.9, CLASS.front + 0.5, false);
  let boardText = null;
  function drawBoard(lines) {
    const key = lines.join('|'); if (key === boardText) return; boardText = key;
    const g = boardTex.userData.g; g.fillStyle = '#1e3a2c'; g.fillRect(0, 0, 1024, 320);
    for (let k = 0; k < 60; k++) { g.fillStyle = `rgba(255,255,255,${0.02 + R() * 0.03})`; g.fillRect(R() * 1024, R() * 320, 40 + R() * 120, 6 + R() * 18); }
    g.fillStyle = '#f2f0e6'; g.textAlign = 'center'; g.textBaseline = 'middle';
    lines.forEach((l, i) => { g.font = FONT(700, i === 0 ? 86 : 58, '"Comic Sans MS", "Chalkboard SE", Poppins, sans-serif'); g.fillText(l, 512, 90 + i * 110); });
    boardTex.needsUpdate = true;
  }
  drawBoard(['TEST: FRIDAY', 'SCORE 100 = GO HOME']);
  // the big wall clock above the board and the digital countdown timer
  const clockC = makeClock(CL, 2.0, -6.5, 14.4, CLASS.front + 0.4);
  const timerTex = canvasTex(256, 96, () => {});
  const timerM = new THREE.MeshBasicMaterial({ map: timerTex, toneMapped: false });
  mesh(wbox(6.2, 2.4, 0.4), MAT.iron, CL, 6.5, 14.4, CLASS.front + 0.25);
  const timerP = mesh(new THREE.PlaneGeometry(5.8, 2.0), timerM, CL, 6.5, 14.4, CLASS.front + 0.47, false);
  let timerVal = null;
  function drawTimer(sec, red) {
    const s = Math.max(0, Math.ceil(sec)); const key = s + (red ? 'r' : ''); if (key === timerVal) return; timerVal = key;
    const g = timerTex.userData.g; g.fillStyle = '#0a0606'; g.fillRect(0, 0, 256, 96);
    g.font = FONT(800, 78, '"Courier New", monospace'); g.textAlign = 'center'; g.textBaseline = 'middle';
    g.fillStyle = red ? '#ff2a1a' : '#ff8a1a'; g.shadowColor = g.fillStyle; g.shadowBlur = 14;
    g.fillText(`${String(Math.floor(s / 60)).padStart(2, '0')}:${String(s % 60).padStart(2, '0')}`, 128, 52); g.shadowBlur = 0;
    timerTex.needsUpdate = true;
  }
  drawTimer(1800, false);
  // posters (one sets up the rule "never leave your desk")
  const poster = (lines, bg, fg, w, h, x, y, z, ry) => { const t = canvasTex(256, Math.round(256 * h / w), (g, W2, H2) => { g.fillStyle = bg; g.fillRect(0, 0, W2, H2); g.strokeStyle = fg; g.lineWidth = 8; g.strokeRect(10, 10, W2 - 20, H2 - 20);
      g.fillStyle = fg; g.textAlign = 'center'; g.textBaseline = 'middle'; lines.forEach((l, i) => { g.font = FONT(800, l.length > 9 ? 30 : 40); g.fillText(l, W2 / 2, H2 * (0.3 + i * 0.22)); }); });
    const p = mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshStandardMaterial({ map: t, roughness: 0.8 }), CL, x, y, z, false); p.rotation.y = ry; return p; };
  poster(['RULE 1:', 'NEVER LEAVE', 'YOUR DESK'], '#f2e6c8', '#8a1a1a', 4.2, 5.2, -CW / 2 + 0.06, 9, -2, PI / 2);
  poster(['SILENCE', 'IS', 'STUDYING'], '#2a3a5a', '#f0e6c0', 3.6, 4.6, -CW / 2 + 0.06, 9, 8, PI / 2);
  poster(['100', 'OR', 'STAY'], '#7a1a1a', '#ffe0a0', 3.6, 4.6, -CW / 2 + 0.06, 9, 17, PI / 2);
  poster(['GREYSTONE', 'ACADEMY', 'EST. 1956'], '#20283a', '#e0b860', 6, 4, 0, 10, CLASS.back - 0.06, PI);
  // flag-bunting of old test papers on the back wall: all marked 99
  for (let k = 0; k < 9; k++) { const t = canvasTex(64, 84, (g) => { g.fillStyle = '#f4f0e4'; g.fillRect(0, 0, 64, 84); g.fillStyle = '#c01818'; g.font = FONT(800, 26); g.textAlign = 'center'; g.fillText(k % 3 ? '99' : '98', 32, 36); g.fillStyle = '#9a9a9a'; for (let l = 0; l < 5; l++) g.fillRect(8, 48 + l * 6, 48, 2); });
    const p = mesh(new THREE.PlaneGeometry(1.5, 2), new THREE.MeshStandardMaterial({ map: t, roughness: 0.9 }), CL, -12 + k * 3, 6.5 + (k % 2) * 0.3, CLASS.back - 0.08, false); p.rotation.set(0, PI, (k % 2 - 0.5) * 0.12); }
  // the door on the -x wall + exit sign
  mesh(wbox(0.4, 9.4, 5.6), MAT.woodDk, CL, DOOR[0] - 0.1, 4.7, DOOR[1]);
  const door = new THREE.Group(); door.position.set(DOOR[0] + 0.1, 0, DOOR[1] - 2.5); CL.add(door);
  mesh(wbox(0.25, 8.8, 5), MAT.woodRed, door, 0, 4.4, 2.5); mesh(wbox(0.3, 2.4, 1.8), MAT.glass, door, 0, 6.2, 2.5, false); mesh(new THREE.SphereGeometry(0.22, 12, 8), MAT.brass, door, 0.25, 4.3, 4.3);
  const exitT = canvasTex(128, 48, (g) => { g.fillStyle = '#0a5a20'; g.fillRect(0, 0, 128, 48); g.fillStyle = '#e8ffe8'; g.font = FONT(800, 34); g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText('EXIT', 64, 26); });
  const ex = mesh(new THREE.PlaneGeometry(2.2, 0.8), new THREE.MeshBasicMaterial({ map: exitT, toneMapped: false }), CL, DOOR[0] + 0.3, 10.2, DOOR[1], false); ex.rotation.y = PI / 2;
  // fire alarm bell + strobes
  const alarmBell = new THREE.Group(); alarmBell.position.set(-CW / 2 + 0.4, 12.5, -18); CL.add(alarmBell);
  mesh(new THREE.SphereGeometry(0.9, 20, 12, 0, PI * 2, 0, PI / 2).rotateZ(-PI / 2), std('#c81818', { metalness: 0.6, roughness: 0.3 }), alarmBell, 0.1, 0, 0);
  const strobes = [];
  for (const [x, z] of [[-CW / 2 + 0.4, -6], [-CW / 2 + 0.4, 14], [CW / 2 - 0.4, -21], [0, CLASS.back - 0.4]]) {
    const s = new THREE.Group(); s.position.set(x, 13.6, z); CL.add(s);
    mesh(wbox(0.8, 0.8, 0.8), MAT.iron, s, 0, 0, 0);
    const lm = mesh(new THREE.SphereGeometry(0.42, 14, 10), MAT.redGlow, s, 0, -0.3, 0, false);
    const L = new THREE.PointLight('#ff2010', 0, 40, 1.6); s.add(L);
    strobes.push({ s, L, glow: sprite('#ff3020', 4, s, [0, -0.3, 0], 0) });
  }
  // ceiling light panels (go dark when the lights go out)
  const panelM = new THREE.MeshStandardMaterial({ color: '#fffaf0', emissive: '#fff4dc', emissiveIntensity: 1.6, roughness: 0.4 });
  for (const x of [-12, 0, 12]) for (const z of [-14, -2, 10, 20]) { mesh(wbox(6, 0.25, 1.6), MAT.steel, CL, x, CH - 0.15, z, false); mesh(new THREE.PlaneGeometry(5.6, 1.3).rotateX(PI / 2), panelM, CL, x, CH - 0.3, z, false); }
  const roomLights = [];
  for (const [x, z] of [[-11, -10], [11, -10], [-11, 12], [11, 12], [0, 1]]) { const L = new THREE.PointLight('#fff0d8', 60, 60, 1.6); L.position.set(x, CH - 2, z); CL.add(L); roomLights.push(L); }
  const windowL = new THREE.DirectionalLight('#ffe4b8', 1.4); windowL.position.set(60, 40, -10); windowL.target.position.set(0, 0, 2); CL.add(windowL, windowL.target);
  windowL.castShadow = true; windowL.shadow.mapSize.set(2048, 2048); Object.assign(windowL.shadow.camera, { left: -34, right: 34, top: 34, bottom: -34, near: 1, far: 160 }); windowL.shadow.bias = -0.0004; windowL.shadow.normalBias = 0.05;
  // teacher's desk with the red answer-key folder, stamp, inkpad, apple, papers, a bell
  const TD = new THREE.Group(); TD.position.set(TDESK[0], 0, TDESK[1]); CL.add(TD);
  mesh(wbox(9.5, 0.35, 4), MAT.woodRed, TD, 0, 3.6, 0); mesh(wbox(9.1, 3.4, 0.25), MAT.woodRed, TD, 0, 1.75, 1.85); for (const s of [-1, 1]) mesh(wbox(0.3, 3.4, 3.6), MAT.woodRed, TD, s * 4.5, 1.75, 0);
  for (const s of [-1, 1]) mesh(wbox(1.6, 0.3, 0.1), MAT.brass, TD, s * 2.4, 2.6, 1.98);
  const keyFolder = new THREE.Group(); keyFolder.position.set(-2.2, 3.82, 0.2); TD.add(keyFolder);
  const keyCoverT = canvasTex(256, 320, (g) => { g.fillStyle = '#8a1018'; g.fillRect(0, 0, 256, 320); g.strokeStyle = '#e0b040'; g.lineWidth = 8; g.strokeRect(14, 14, 228, 292); g.fillStyle = '#f0d080'; g.textAlign = 'center'; g.font = FONT(800, 38); g.fillText('ANSWER', 128, 120); g.fillText('KEY', 128, 170); g.font = FONT(700, 22); g.fillText('TOP SECRET', 128, 250); });
  const coverM = new THREE.MeshStandardMaterial({ map: keyCoverT, roughness: 0.6 });
  mesh(wbox(2.2, 0.12, 2.8), std('#6a0c12'), keyFolder, 0, 0, 0);
  const cov = mesh(new THREE.PlaneGeometry(2.2, 2.8).rotateX(-PI / 2), coverM, keyFolder, 0, 0.065, 0, false);
  mesh(wbox(0.8, 0.4, 1.2), std('#2a2a30'), TD, 2.4, 3.97, -0.6); mesh(new THREE.CylinderGeometry(0.3, 0.35, 0.6, 14), MAT.woodDk, TD, 3.2, 4.08, 0.6);   // inkpad, stamp
  mesh(new THREE.SphereGeometry(0.42, 16, 12), std('#c8141c', { roughness: 0.3 }), TD, 3.8, 4.2, -1.2); mesh(new THREE.CylinderGeometry(0.03, 0.03, 0.3, 6), MAT.bark, TD, 3.8, 4.68, -1.2);
  for (let k = 0; k < 6; k++) mesh(wbox(1.7, 0.03, 2.2), std('#f2efe6'), TD, 0.4 + (k % 2) * 0.1, 3.8 + k * 0.035, 0.6 - k * 0.02, false);
  mesh(new THREE.SphereGeometry(0.35, 16, 8, 0, PI * 2, 0, PI / 2), MAT.brass, TD, -4, 3.8, -1.2);
  // Grimsby's high-backed chair
  mesh(wbox(3.2, 0.5, 3), MAT.woodDk, TD, 0, 2.4, -3.2); mesh(wbox(3.2, 6, 0.5), std('#4a0c14', { roughness: 0.6 }), TD, 0, 5.5, -4.6);
  // student desks + chairs (one desk mesh merged per kind)
  const deskGeo = [], chairGeo = [], legGeo = [];
  const deskAt = [];
  for (const x of COLS) for (const z of ROWS) {
    deskAt.push([x, z]);
    deskGeo.push(wbox(4.8, 0.25, 2.8).translate(x, DESK_Y, z));
    for (const sx of [-1, 1]) for (const sz of [-1, 1]) legGeo.push(new THREE.CylinderGeometry(0.1, 0.1, DESK_Y, 8).translate(x + sx * 2.1, DESK_Y / 2, z + sz * 1.1));
    legGeo.push(wbox(4.2, 0.6, 0.08).translate(x, DESK_Y - 0.45, z - 1.25));
    chairGeo.push(wbox(3.2, 0.25, 2.4).translate(x, 1.45, z + 3.3)); chairGeo.push(wbox(3.2, 2.8, 0.2).translate(x, 3.0, z + 4.55).rotateX(0));
    for (const sx of [-1, 1]) for (const sz of [-1, 1]) legGeo.push(new THREE.CylinderGeometry(0.08, 0.08, 1.45, 6).translate(x + sx * 1.4, 0.72, z + 3.3 + sz * 1.0));
  }
  mesh(mergeGeometries(deskGeo), MAT.woodPale, CL); mesh(mergeGeometries(legGeo), MAT.steel, CL); mesh(mergeGeometries(chairGeo), MAT.chairM, CL);
  // a tiny desk at the front corner (where Grimsby sits at the very end)
  const tiny = new THREE.Group(); tiny.position.set(-14, 0, -15); CL.add(tiny);
  mesh(wbox(3.2, 0.2, 2.2), MAT.woodPale, tiny, 0, 2.2, 0); for (const sx of [-1, 1]) for (const sz of [-1, 1]) mesh(new THREE.CylinderGeometry(0.08, 0.08, 2.2, 6), MAT.steel, tiny, sx * 1.4, 1.1, sz * 0.9);
  mesh(wbox(2.2, 0.2, 1.8), MAT.chairM, tiny, 0, 1.0, 2.4); for (const sx of [-1, 1]) for (const sz of [-1, 1]) mesh(new THREE.CylinderGeometry(0.06, 0.06, 1.0, 6), MAT.steel, tiny, sx * 0.9, 0.5, 2.4 + sz * 0.7);
  // bookcase + globe + plants on the back wall
  mesh(wbox(10, 9, 2), MAT.woodDk, CL, 14, 4.5, CLASS.back - 1);
  for (let k = 0; k < 4; k++) { mesh(wbox(9.6, 0.2, 1.8), MAT.wood, CL, 14, 0.8 + k * 2.1, CLASS.back - 1.1); bookRow(CL, 9.4, 18.6, 0.9 + k * 2.1, CLASS.back - 1.1, 'x', 1.3, 40 + k, 1.7); }
  mesh(new THREE.SphereGeometry(1.1, 24, 16), std('#3a7ab0', { roughness: 0.5 }), CL, -14, 6.4, CLASS.back - 2); mesh(new THREE.CylinderGeometry(0.15, 0.6, 1.2, 10), MAT.brass, CL, -14, 4.9, CLASS.back - 2);
  mesh(wbox(4, 4.3, 3), MAT.woodDk, CL, -14, 2.15, CLASS.back - 2);
  // dust motes in the window light
  const motesG = new THREE.BufferGeometry(); { const p = []; for (let k = 0; k < 500; k++) p.push(R() * 30 - 8, R() * 14 + 1, R() * 44 - 20); motesG.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); }
  const motes = new THREE.Points(motesG, new THREE.PointsMaterial({ color: '#ffe8c0', size: 0.12, transparent: true, opacity: 0.6, depthWrite: false, blending: THREE.AdditiveBlending, map: glowTex }));
  CL.add(motes);

  // ======================= HALLWAY =======================
  const HL = new THREE.Group(); HL.position.set(HALL.x, 0, 0); W.add(HL);
  const HW = HALL.w, HH = HALL.h, HLEN = HALL.z0 - HALL.z1, hz = (HALL.z0 + HALL.z1) / 2;
  const checkT = canvasTex(256, 256, (g) => { for (let i = 0; i < 4; i++) for (let j = 0; j < 4; j++) { g.fillStyle = (i + j) % 2 ? '#2a2a32' : '#e8e2d2'; g.fillRect(i * 64, j * 64, 64, 64); } });
  checkT.wrapS = checkT.wrapT = THREE.RepeatWrapping; checkT.repeat.set(HW / 6, HLEN / 6);
  mesh(new THREE.PlaneGeometry(HW, HLEN).rotateX(-PI / 2), new THREE.MeshStandardMaterial({ map: checkT, roughness: 0.25, metalness: 0.05 }), HL, 0, 0, hz);
  mesh(wbox(HW, 0.4, HLEN), MAT.ceiling, HL, 0, HH + 0.2, hz, false);
  for (const s of [-1, 1]) { mesh(wbox(0.5, HH, HLEN), MAT.wallGreen, HL, s * (HW / 2 + 0.25), HH / 2, hz); mesh(wbox(0.3, 0.6, HLEN), MAT.woodDk, HL, s * (HW / 2 - 0.05), 0.3, hz); mesh(wbox(0.3, 0.3, HLEN), MAT.wood, HL, s * (HW / 2 - 0.05), 9.6, hz); }
  mesh(wbox(HW, HH, 0.5), MAT.wallGreen, HL, 0, HH / 2, HALL.z1 - 0.25);
  // lockers both sides (two colours, numbered), with vents
  const lockGeo = { b: [], r: [], d: [] };
  for (const s of [-1, 1]) for (let z = -6; z > HALL.z1 + 6; z -= 1.6) {
    if (Math.abs(z + 60) < 4 || Math.abs(z + 105) < 5) continue;                       // gaps for the trophy case and a door
    const k = Math.round(-z / 1.6), col = (k % 7 === 3) ? 'r' : 'b';
    lockGeo[col].push(wbox(1.5, 7.2, 1.6).translate(s * (HW / 2 - 0.8), 3.6 + 0.6, z));
    for (let v = 0; v < 3; v++) lockGeo.d.push(wbox(0.05, 0.08, 1.0).translate(s * (HW / 2 - 1.57), 6.8 + v * 0.22, z));
    lockGeo.d.push(wbox(0.12, 0.5, 0.12).translate(s * (HW / 2 - 1.6), 4.2, z + 0.5 * -s));
  }
  mesh(mergeGeometries(lockGeo.b), MAT.locker, HL); mesh(mergeGeometries(lockGeo.r), MAT.lockerR, HL); mesh(mergeGeometries(lockGeo.d), MAT.steel, HL, 0, 0, 0, false);
  // clocks at 3:59 along the hall + banners + notice boards
  const hallClocks = [];
  for (const [s, z] of [[-1, -20], [1, -48], [-1, -80], [1, -112], [-1, -136]]) { const c = makeClock(HL, 1.1, s * (HW / 2 - 0.05), 11.4, z, s > 0 ? -PI / 2 : PI / 2); hallClocks.push(c); }
  const banner = (text, bg, fg, z) => { const t = canvasTex(512, 96, (g) => { g.fillStyle = bg; g.fillRect(0, 0, 512, 96); g.fillStyle = fg; g.font = FONT(800, 54); g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(text, 256, 52); });
    const b = mesh(new THREE.PlaneGeometry(14, 2.6), new THREE.MeshStandardMaterial({ map: t, roughness: 0.8, side: THREE.DoubleSide }), HL, 0, 12.8, z, false); return b; };
  banner('GREYSTONE ACADEMY', '#5a1a24', '#f0c860', -30); banner('SCORE 100 · GO HOME', '#1a2a4a', '#f0e0b0', -70); banner('NO ONE LEAVES EARLY', '#2a1a2a', '#e8b0b0', -115);
  // trophy case with gold cups (nobody won any since 1956)
  mesh(wbox(1.4, 7, 7), MAT.woodDk, HL, -HW / 2 + 0.7, 4.5, -60); mesh(wbox(0.2, 6, 6.4), MAT.glass, HL, -HW / 2 + 1.45, 4.6, -60, false);
  for (let k = 0; k < 6; k++) { const y = 2.8 + Math.floor(k / 3) * 2.4, z = -62 + (k % 3) * 2; mesh(new THREE.CylinderGeometry(0.4, 0.2, 0.9, 14), MAT.brass, HL, -HW / 2 + 0.8, y + 0.6, z); mesh(wbox(1.2, 0.1, 6.4), MAT.wood, HL, -HW / 2 + 0.8, y, -60); }
  // ceiling lamps (globes) + lights
  const hallLights = [];
  for (let z = -10; z > HALL.z1; z -= 20) { mesh(new THREE.SphereGeometry(0.8, 16, 12), MAT.lamp, HL, 0, HH - 1.4, z, false); mesh(new THREE.CylinderGeometry(0.04, 0.04, 1, 6), MAT.iron, HL, 0, HH - 0.5, z, false);
    const L = new THREE.PointLight('#ffe8c8', 70, 34, 1.5); L.position.set(0, HH - 2, z); HL.add(L); hallLights.push(L); }
  // the front doors (z = 0): two tall doors that swing out, a fanlight; sunlight behind them
  const hallDoors = [];
  for (const s of [-1, 1]) { const piv = new THREE.Group(); piv.position.set(s * 4, 0, 0.2); HL.add(piv); mesh(wbox(4, 10, 0.4), MAT.woodRed, piv, -s * 2, 5, 0); mesh(wbox(2.4, 3, 0.45), MAT.glass, piv, -s * 2, 7, 0, false); mesh(new THREE.SphereGeometry(0.25, 10, 8), MAT.brass, piv, -s * 3.4, 4.6, -0.3); hallDoors.push(piv); }
  const sunBehind = mesh(new THREE.PlaneGeometry(8, 10), new THREE.MeshBasicMaterial({ color: '#fff0c8', toneMapped: false }), HL, 0, 5, 0.9, false); sunBehind.rotation.y = PI;
  const hallSun = new THREE.SpotLight('#ffe2a8', 0, 160, 0.6, 0.6, 1.0); hallSun.position.set(0, 7, 6); hallSun.target.position.set(0, 0, -60); HL.add(hallSun, hallSun.target);
  const hallShaft = mesh(new THREE.PlaneGeometry(9, 70), new THREE.MeshBasicMaterial({ color: '#ffe0a0', transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide, map: shaftM.map }), HL, 0, 4, -30, false);
  hallShaft.rotation.set(-PI / 2 + 0.12, 0, 0);
  // the front wall around the doorway
  for (const s of [-1, 1]) mesh(wbox(HW / 2 - 4, HH, 0.6), MAT.wallGreen, HL, s * (4 + (HW / 2 - 4) / 2), HH / 2, 0.5);
  mesh(wbox(8, HH - 10, 0.6), MAT.wallGreen, HL, 0, 10 + (HH - 10) / 2, 0.5);

  // ======================= EXTERIOR =======================
  const EX = new THREE.Group(); EX.position.set(EXT.x, 0, 0); W.add(EX);
  const skyU = { sun: { value: 0 }, time: { value: 0 } };
  const sky = new THREE.Mesh(new THREE.SphereGeometry(1800, 32, 16), new THREE.ShaderMaterial({ side: THREE.BackSide, depthWrite: false, fog: false, uniforms: skyU,
    vertexShader: 'varying vec3 vp; void main(){ vp = normalize(position); gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.); }',
    fragmentShader: `uniform float sun, time; varying vec3 vp;
      float h(vec2 p){ return fract(sin(dot(p, vec2(127.1,311.7)))*43758.5453); }
      float n(vec2 p){ vec2 i=floor(p), f=fract(p); f=f*f*(3.-2.*f); return mix(mix(h(i),h(i+vec2(1,0)),f.x), mix(h(i+vec2(0,1)),h(i+vec2(1,1)),f.x), f.y); }
      void main(){ float y = vp.y;
        vec3 top = mix(vec3(0.05, 0.05, 0.16), vec3(0.18, 0.42, 0.85), sun), mid = mix(vec3(0.28, 0.16, 0.36), vec3(0.5, 0.72, 0.95), sun), low = mix(vec3(0.85, 0.45, 0.42), vec3(1.0, 0.9, 0.7), sun);
        vec3 c = y < 0.12 ? mix(low, mid, smoothstep(-0.02, 0.12, y)) : mix(mid, top, smoothstep(0.12, 0.7, y));
        vec2 q = vp.xz / max(0.1, y + 0.2) * 1.5 + vec2(time * 0.01, 0.);
        float cl = n(q) * 0.6 + n(q * 2.3) * 0.3 + n(q * 5.1) * 0.1;
        float m = smoothstep(0.55, 0.8, cl) * smoothstep(0.02, 0.25, y);
        c = mix(c, mix(vec3(0.42, 0.28, 0.42), vec3(1.0, 0.98, 0.95), sun), m * 0.7);
        vec3 sd = normalize(vec3(0.3, 0.35, -0.9)); float sdd = max(dot(vp, sd), 0.);
        c += vec3(1.0, 0.85, 0.6) * (pow(sdd, 400.) * 3. + pow(sdd, 12.) * 0.35) * sun;
        gl_FragColor = vec4(c, 1.); }` }));
  sky.renderOrder = -10; scene.add(sky);
  // ground: lawn + cobble courtyard + path out through the gates to a road
  mesh(wbox(600, 0.4, 600), MAT.grass, EX, 0, -0.2, 0);
  mesh(wbox(80, 0.1, 48), MAT.cobble, EX, 0, 0.01, 26);
  mesh(wbox(12, 0.12, 120), MAT.slab, EX, 0, 0.02, 100);
  mesh(wbox(400, 0.12, 14), std('#3a3a40', { roughness: 0.9 }), EX, 0, 0.03, 150);
  // the school building: stone body, wings, roof, windows lit warm, clock tower with a clock stuck at 3:59
  const facade = new THREE.Group(); EX.add(facade);
  mesh(wbox(90, 30, 40), MAT.stone, facade, 0, 15, -20);
  mesh(wbox(92, 1.4, 42), MAT.stoneDk, facade, 0, 30.7, -20);
  const roofG = new THREE.CylinderGeometry(0.01, 30, 16, 4, 1).rotateY(PI / 4).scale(1.55, 1, 0.75); mesh(roofG, MAT.roof, facade, 0, 39.4, -20);
  mesh(wbox(16, 62, 16), MAT.stone, facade, 0, 31, -12); mesh(wbox(17, 1.2, 17), MAT.stoneDk, facade, 0, 62.4, -12);
  mesh(new THREE.ConeGeometry(12, 16, 4).rotateY(PI / 4), MAT.roof, facade, 0, 71, -12);
  const towerClock = makeClock(facade, 5.2, 0, 52, -3.6);
  for (const s of [-1, 1]) { mesh(wbox(6, 40, 6), MAT.stone, facade, s * 45, 20, 0); mesh(new THREE.ConeGeometry(4.8, 8, 4).rotateY(PI / 4), MAT.roof, facade, s * 45, 44, 0); }
  const winLit = new THREE.MeshStandardMaterial({ color: '#ffd28a', emissive: '#ffb860', emissiveIntensity: 1.1, roughness: 0.4 });
  for (const s of [-1, 1]) for (let k = 0; k < 4; k++) for (const y of [8, 20]) {
    const x = s * (13 + k * 8);
    mesh(wbox(4, 6.4, 0.4), winLit, facade, x, y, 0.1, false); mesh(wbox(4.8, 0.5, 0.9), MAT.stoneDk, facade, x, y - 3.4, 0.3); mesh(wbox(0.3, 6.4, 0.5), MAT.stoneDk, facade, x, y, 0.35); mesh(wbox(4, 0.3, 0.5), MAT.stoneDk, facade, x, y + 0.6, 0.35);
    const arch = mesh(new THREE.CylinderGeometry(2.4, 2.4, 0.6, 16, 1, false, -PI / 2, PI).rotateX(PI / 2), MAT.stoneDk, facade, x, y + 3.2, 0.25); }
  // big arched doors (open inward at the end), steps
  for (let k = 0; k < 4; k++) mesh(wbox(20 - k * 2, 0.5, 3 - k * 0.5), MAT.stoneDk, facade, 0, 0.25 + k * 0.5, 4 - k * 0.6);
  mesh(new THREE.CylinderGeometry(6, 6, 1.4, 24, 1, false, -PI / 2, PI).rotateX(PI / 2), MAT.stoneDk, facade, 0, 14, 0.6);
  mesh(wbox(12, 14, 0.4), new THREE.MeshStandardMaterial({ color: '#0e0c0a' }), facade, 0, 7, -0.2, false);
  const extDoors = [];
  for (const s of [-1, 1]) { const piv = new THREE.Group(); piv.position.set(s * 6, 2, 0.4); facade.add(piv); mesh(wbox(6, 12, 0.6), MAT.woodRed, piv, -s * 3, 6, 0); for (let r = 0; r < 4; r++) mesh(wbox(5.8, 0.2, 0.7), MAT.iron, piv, -s * 3, 1.5 + r * 3, 0); extDoors.push(piv); }
  const doorGlow = mesh(new THREE.PlaneGeometry(11, 13), new THREE.MeshBasicMaterial({ color: '#ffd89a', toneMapped: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 }), facade, 0, 8.5, 0.15, false);
  // the carved rule above the doors
  const ruleT = canvasTex(1024, 256, (g) => { g.fillStyle = '#8f897c'; g.fillRect(0, 0, 1024, 256);
    for (let k = 0; k < 400; k++) { g.fillStyle = `rgba(${R() < 0.5 ? '40,36,30' : '200,196,186'},${0.05 + R() * 0.08})`; g.fillRect(R() * 1024, R() * 256, 2 + R() * 18, 2 + R() * 6); }
    g.textAlign = 'center'; g.textBaseline = 'middle'; g.font = FONT(700, 84, SERIF);
    for (const [dx, dy, col] of [[3, 3, 'rgba(255,255,255,0.35)'], [-2, -2, '#2a2620'], [0, 0, '#4a443a']]) { g.fillStyle = col; g.fillText('SCORE 100.', 512 + dx, 78 + dy); g.fillText('THEN YOU MAY GO HOME.', 512 + dx, 180 + dy); }
    g.strokeStyle = '#4a443a'; g.lineWidth = 8; g.strokeRect(12, 12, 1000, 232); });
  const ruleM = new THREE.MeshStandardMaterial({ map: ruleT, roughness: 0.9 });
  mesh(wbox(30, 7.8, 0.8), MAT.stoneDk, facade, 0, 23.6, 0.3);
  const ruleP = mesh(new THREE.PlaneGeometry(29, 7.2), ruleM, facade, 0, 23.6, 0.75, false);
  const ruleGlowM = new THREE.MeshBasicMaterial({ map: ruleT, color: '#000000', transparent: true, opacity: 0, blending: THREE.AdditiveBlending, depthWrite: false });
  const ruleGlow = mesh(new THREE.PlaneGeometry(29, 7.2), ruleGlowM, facade, 0, 23.6, 0.8, false);
  // lamp posts along the path, hedges, trees, flower beds
  const extLamps = [];
  for (const s of [-1, 1]) for (const z of [14, 32, 48]) { mesh(new THREE.CylinderGeometry(0.25, 0.35, 9, 10), MAT.iron, EX, s * 8, 4.5, z); mesh(new THREE.SphereGeometry(0.9, 14, 10), MAT.lamp, EX, s * 8, 9.4, z, false); const sp = sprite('#ffcf80', 6, EX, [s * 8, 9.4, z], 0.5); extLamps.push(sp);
    const L = new THREE.PointLight('#ffcc88', 40, 26, 1.6); L.position.set(s * 8, 9, z); EX.add(L); }
  const hedgeG = [];
  for (const s of [-1, 1]) for (let z = 8; z < 52; z += 2.2) hedgeG.push(new THREE.SphereGeometry(1.6, 10, 8).scale(1.2, 0.9, 1.1).translate(s * (11 + R() * 0.3), 1.4, z));
  mesh(mergeGeometries(hedgeG), MAT.hedge, EX);
  const flowerG = { r: [], y: [], p: [] };
  for (let k = 0; k < 260; k++) { const s = R() < 0.5 ? -1 : 1, x = s * (13 + R() * 26), z = 6 + R() * 46; const c = ['r', 'y', 'p'][k % 3]; flowerG[c].push(new THREE.SphereGeometry(0.28, 6, 5).translate(x, 0.45, z)); }
  mesh(mergeGeometries(flowerG.r), std('#e83a4a'), EX); mesh(mergeGeometries(flowerG.y), std('#f0c830'), EX); mesh(mergeGeometries(flowerG.p), std('#b060e0'), EX);
  const trees = [];
  for (let k = 0; k < 40; k++) { const s = k % 2 ? 1 : -1, x = s * (30 + R() * 140), z = -60 + R() * 260; if (Math.abs(x) < 52 && z < 10) continue; if (z > 140 && z < 160) continue;
    const T = new THREE.Group(); T.position.set(x, 0, z); EX.add(T); const hgt = 10 + R() * 8;
    mesh(new THREE.CylinderGeometry(0.6, 1.0, hgt, 8), MAT.bark, T, 0, hgt / 2, 0);
    for (let b = 0; b < 4; b++) mesh(new THREE.IcosahedronGeometry(4 + R() * 2.5, 1), b % 2 ? MAT.leaf : MAT.leaf2, T, (R() - 0.5) * 5, hgt + (R() - 0.3) * 4, (R() - 0.5) * 5);
    trees.push(T); }
  // the iron gates: stone pillars with lamps, a long fence, two gate leaves that slam shut and burst open
  const gateY = 0, GZ = EXT.gateZ;
  for (const s of [-1, 1]) { mesh(wbox(3.4, 14, 3.4), MAT.stone, EX, s * 9, 7, GZ); mesh(wbox(4, 1, 4), MAT.stoneDk, EX, s * 9, 14.5, GZ); mesh(new THREE.SphereGeometry(1.3, 16, 12), MAT.stoneDk, EX, s * 9, 16.2, GZ);
    const fence = []; for (let x = 11; x < 120; x += 1.2) fence.push(new THREE.CylinderGeometry(0.1, 0.1, 9, 6).translate(s * x, 4.5, GZ), new THREE.ConeGeometry(0.22, 0.7, 6).translate(s * x, 9.3, GZ));
    fence.push(new THREE.BoxGeometry(110, 0.3, 0.3).translate(s * 66, 8, GZ), new THREE.BoxGeometry(110, 0.3, 0.3).translate(s * 66, 1.2, GZ));
    mesh(mergeGeometries(fence), MAT.iron, EX); }
  const gates = [];
  for (const s of [-1, 1]) { const piv = new THREE.Group(); piv.position.set(s * 7.3, 0, GZ); EX.add(piv); const bars = [];
    for (let k = 0; k < 9; k++) { const x = -s * (0.4 + k * 0.8), hgt = 11 + Math.sin((k + 0.5) / 9 * PI) * 2.4 * 0 + (s > 0 ? k : k) * 0.18; bars.push(new THREE.CylinderGeometry(0.12, 0.12, hgt, 6).translate(x, hgt / 2, 0), new THREE.ConeGeometry(0.26, 0.8, 6).translate(x, hgt + 0.4, 0)); }
    for (const y of [1.2, 5.5, 9.8]) bars.push(new THREE.BoxGeometry(7.3, 0.28, 0.28).translate(-s * 3.6, y, 0));
    for (let k = 0; k < 6; k++) bars.push(new THREE.TorusGeometry(0.5, 0.08, 6, 14).translate(-s * (1 + k * 1.1), 7.6, 0));
    mesh(mergeGeometries(bars), MAT.iron, piv); gates.push(piv); }
  // the crest on the gate's arch
  const archG = new THREE.TorusGeometry(9, 0.3, 8, 32, PI); mesh(archG, MAT.iron, EX, 0, 13, GZ);
  const crestT = canvasTex(256, 96, (g) => { g.fillStyle = '#1c1e22'; g.fillRect(0, 0, 256, 96); g.fillStyle = '#d4a640'; g.font = FONT(800, 40, SERIF); g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText('GREYSTONE', 128, 50); });
  mesh(new THREE.PlaneGeometry(9, 3.2), new THREE.MeshStandardMaterial({ map: crestT, metalness: 0.5, roughness: 0.4, side: THREE.DoubleSide }), EX, 0, 18.4, GZ, false);
  // outside the gates: a bus stop and houses far down the road
  for (let k = 0; k < 8; k++) { const x = -110 + k * 32, z = 172 + (k % 2) * 6; mesh(wbox(16, 10, 12), tm('plaster', ['#c8a888', '#a8b8c8', '#d0c0a0', '#b8a0a8'][k % 4]), EX, x, 5, z); mesh(new THREE.ConeGeometry(12, 6, 4).rotateY(PI / 4).scale(1, 1, 0.75), tm('tiles', '#8a3a2a'), EX, x, 13, z); }
  const sunL = new THREE.DirectionalLight('#ffd8a0', 0); sunL.position.set(EXT.x + 60, 120, -200); sunL.target.position.set(EXT.x, 0, 30); scene.add(sunL, sunL.target);
  sunL.castShadow = true; sunL.shadow.mapSize.set(2048, 2048); Object.assign(sunL.shadow.camera, { left: -90, right: 90, top: 90, bottom: -90, near: 10, far: 500 }); sunL.shadow.bias = -0.0005;
  // birds circling in the sunny ending
  const birds = []; for (let k = 0; k < 8; k++) { const b = new THREE.Group(); EX.add(b); mesh(new THREE.ConeGeometry(0.4, 1.4, 4).rotateX(PI / 2), std('#2a2a30'), b, 0, 0, 0, false);
    const wl = mesh(new THREE.BoxGeometry(2.2, 0.06, 0.6), std('#2a2a30'), b, 1.1, 0, 0, false), wr = mesh(new THREE.BoxGeometry(2.2, 0.06, 0.6), std('#2a2a30'), b, -1.1, 0, 0, false); birds.push({ b, wl, wr, k }); }

  // ======================= LIBRARY =======================
  const LB = new THREE.Group(); LB.position.set(LIB.x, 0, LIB.z); W.add(LB);
  const LH_ = LIB.half, FH = LIB.floorH, NF = LIB.floors, TOPY = FH * NF;
  mesh(wbox(LH_ * 2 + 2, 0.4, LH_ * 2 + 2), tm('wood', '#5a3a24'), LB, 0, -0.2, 0);
  const rugT = canvasTex(256, 256, (g) => { g.fillStyle = '#6a1a22'; g.fillRect(0, 0, 256, 256); g.strokeStyle = '#d0a040'; g.lineWidth = 10; g.strokeRect(16, 16, 224, 224); g.lineWidth = 4; g.strokeRect(34, 34, 188, 188); g.beginPath(); g.arc(128, 128, 50, 0, PI * 2); g.stroke(); });
  mesh(new THREE.PlaneGeometry(24, 18).rotateX(-PI / 2), new THREE.MeshStandardMaterial({ map: rugT, roughness: 0.95 }), LB, 0, 0.02, 0, false);
  for (const [x, z, ry] of [[0, -LH_ - 1, 0], [0, LH_ + 1, 0], [-LH_ - 1, 0, PI / 2], [LH_ + 1, 0, PI / 2]]) { const wl = mesh(wbox(LH_ * 2 + 2, TOPY + 8, 1), MAT.wallDark, LB, x, (TOPY + 8) / 2, z); wl.rotation.y = ry; }
  // ten floors of shelves on all four walls; balconies with railings from floor 2 up
  for (let f = 0; f < NF; f++) {
    const y0 = f * FH;
    for (const [side, ry] of [[0, 0], [1, PI / 2], [2, PI], [3, -PI / 2]]) {
      const G = new THREE.Group(); G.rotation.y = ry; LB.add(G);
      const zw = -LH_ + 1.2;                                                        // shelves stand against the wall
      if (side === 0 && f < 6) continue;                                            // the tall window wall (-z) has no shelves on the lower floors
      mesh(wbox(LH_ * 2 - 2, FH - 0.6, 0.3), MAT.woodDk, G, 0, y0 + FH / 2, zw - 1.0);
      for (let r = 0; r < 3; r++) { mesh(wbox(LH_ * 2 - 2, 0.15, 2), MAT.wood, G, 0, y0 + 0.4 + r * 1.75, zw); bookRow(G, -LH_ + 1.2, LH_ - 1.2, y0 + 0.48 + r * 1.75, zw, 'x', 1.5, 1000 + f * 31 + side * 7 + r, 1.55); }
      for (let x = -LH_ + 1; x <= LH_ - 1; x += 6) mesh(wbox(0.3, FH - 0.6, 2.2), MAT.woodDk, G, x, y0 + FH / 2, zw);
      if (f > 0) { mesh(wbox(LH_ * 2 - 2, 0.3, 3.4), MAT.woodDk, G, 0, y0 - 0.1, zw + 1.2); mesh(wbox(LH_ * 2 - 2, 0.15, 0.15), MAT.brass, G, 0, y0 + 2.2, zw + 2.8);
        const posts = []; for (let x = -LH_ + 1; x <= LH_ - 1; x += 1.5) posts.push(new THREE.CylinderGeometry(0.05, 0.05, 2.2, 5).translate(x, y0 + 1.1, zw + 2.8)); mesh(mergeGeometries(posts), MAT.brass, G); }
    }
  }
  // the tall moonlit window on the -z wall, with a window seat
  const moonT = canvasTex(256, 512, (g, w, h) => { const gr = g.createLinearGradient(0, 0, 0, h); gr.addColorStop(0, '#0a1430'); gr.addColorStop(1, '#2a3a6a'); g.fillStyle = gr; g.fillRect(0, 0, w, h);
    for (let k = 0; k < 80; k++) { g.fillStyle = `rgba(255,255,255,${R() * 0.8})`; g.fillRect(R() * w, R() * h * 0.7, 2, 2); } g.fillStyle = '#f4f0dc'; g.beginPath(); g.arc(170, 120, 36, 0, PI * 2); g.fill(); g.fillStyle = '#0a1430'; g.beginPath(); g.arc(186, 110, 32, 0, PI * 2); g.fill(); });
  mesh(new THREE.PlaneGeometry(14, 30), new THREE.MeshBasicMaterial({ map: moonT, toneMapped: false }), LB, 0, 18, -LH_ - 0.4, false);
  for (let k = -2; k <= 2; k++) mesh(wbox(0.4, 30, 0.5), MAT.woodDk, LB, k * 3.5, 18, -LH_ - 0.2); for (let k = 0; k < 7; k++) mesh(wbox(14, 0.35, 0.5), MAT.woodDk, LB, 0, 3 + k * 5, -LH_ - 0.2);
  const moonShaft = mesh(new THREE.PlaneGeometry(14, 44), new THREE.MeshBasicMaterial({ color: '#7a9aff', transparent: true, opacity: 0.12, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide, map: shaftM.map }), LB, 0, 12, -8, false); moonShaft.rotation.set(-0.95, 0, 0);
  const moonL = new THREE.DirectionalLight('#8aa8ff', 0); moonL.position.set(LIB.x, 50, -60); moonL.target.position.set(LIB.x, 0, 6); scene.add(moonL, moonL.target);
  moonL.castShadow = true; moonL.shadow.mapSize.set(2048, 2048); Object.assign(moonL.shadow.camera, { left: -30, right: 30, top: 30, bottom: -30, near: 10, far: 160 }); moonL.shadow.bias = -0.0005;
  // long tables with green banker's lamps (off), chairs, open books, piles
  const libTables = [[-7, 2], [7, 2], [-7, 12], [7, 12]];
  for (const [x, z] of libTables) { mesh(wbox(10, 0.4, 4), MAT.woodRed, LB, x, 3.4, z); for (const sx of [-1, 1]) for (const sz of [-1, 1]) mesh(wbox(0.5, 3.2, 0.5), MAT.woodRed, LB, x + sx * 4.4, 1.6, z + sz * 1.5);
    mesh(new THREE.CylinderGeometry(0.1, 0.1, 1.4, 8), MAT.brass, LB, x, 4.3, z); mesh(new THREE.CylinderGeometry(0.4, 0.8, 0.6, 12, 1, true), std('#1a5a2a', { side: THREE.DoubleSide, metalness: 0.4, roughness: 0.3 }), LB, x, 5.0, z);
    for (const s of [-1, 1]) for (const c of [-3, 0, 3]) { mesh(wbox(1.8, 0.2, 1.8), MAT.woodDk, LB, x + c, 2.0, z + s * 3.2); mesh(wbox(1.8, 2.4, 0.2), MAT.woodDk, LB, x + c, 3.2, z + s * 4.0); } }
  // book piles on the hero's table (they grow over the week)
  const piles = new THREE.Group(); LB.add(piles);
  for (let k = 0; k < 14; k++) { const pk = new THREE.Group(); pk.position.set(-10 + (k % 7) * 1.1 + (R() - 0.5) * 0.3, 3.6, 1 + Math.floor(k / 7) * 2.2); pk.userData.k = k; piles.add(pk);
    for (let b = 0; b < 2 + Math.floor(R() * 5); b++) { const bk = mesh(wbox(1.0, 0.24, 1.4), BOOKC[Math.floor(R() * BOOKC.length)], pk, (R() - 0.5) * 0.15, 0.12 + b * 0.25, 0); bk.rotation.y = (R() - 0.5) * 0.5; } }
  // ladders leaning on the shelves, rolling on rails
  for (const [x, z, ry] of [[-14, -LH_ + 3.6, 0], [10, -LH_ + 3.6, 0], [LH_ - 3.6, -6, -PI / 2], [-LH_ + 3.6, 8, PI / 2], [LH_ - 3.6, 12, -PI / 2]]) {
    const G = new THREE.Group(); G.position.set(x, 0, z); G.rotation.y = ry; LB.add(G);
    const parts = []; for (const s of [-1, 1]) parts.push(new THREE.BoxGeometry(0.2, 14, 0.25).translate(s * 0.9, 7, 0).applyMatrix4(new THREE.Matrix4().makeRotationX(-0.12)));
    for (let r = 0; r < 18; r++) parts.push(new THREE.CylinderGeometry(0.06, 0.06, 1.8, 6).rotateZ(PI / 2).translate(0, 0.6 + r * 0.76, 0).applyMatrix4(new THREE.Matrix4().makeRotationX(-0.12)));
    mesh(mergeGeometries(parts), MAT.woodPale, G); }
  // the one flickering lamp, hanging on a long chain from the top
  const hang = new THREE.Group(); hang.position.set(0, 22, 4); LB.add(hang);
  mesh(new THREE.CylinderGeometry(0.06, 0.06, TOPY - 22, 6), MAT.iron, hang, 0, (TOPY - 22) / 2 + 1, 0, false);
  mesh(new THREE.ConeGeometry(2.2, 1.8, 16, 1, true), std('#2a3a2a', { side: THREE.DoubleSide, metalness: 0.6, roughness: 0.4 }), hang, 0, 0.6, 0);
  const bulbM = glowM('#ffd890', 3); const bulb = mesh(new THREE.SphereGeometry(0.5, 14, 10), bulbM, hang, 0, -0.1, 0, false);
  const lampL = new THREE.PointLight('#ffcf80', 140, 46, 1.4); lampL.position.set(0, -0.6, 0); hang.add(lampL); lampL.castShadow = true; lampL.shadow.mapSize.set(1024, 1024); lampL.shadow.bias = -0.002;
  const lampSp = sprite('#ffc870', 9, hang, [0, -0.2, 0], 0.7);
  const libDust = new THREE.Points(motesG, new THREE.PointsMaterial({ color: '#c8d8ff', size: 0.14, transparent: true, opacity: 0.5, depthWrite: false, blending: THREE.AdditiveBlending, map: glowTex })); libDust.position.set(-8, 0, -14); libDust.scale.set(1.2, 2.5, 1); LB.add(libDust);

  const SETS = { class: CL, hall: HL, ext: EX, lib: LB };

  function update(t, S, camera) {
    for (const [k, g] of Object.entries(SETS)) g.visible = S.set === k;
    sky.visible = S.set === 'ext'; sky.position.copy(camera.position); skyU.time.value = t; skyU.sun.value = S.sunny;
    sunL.intensity = S.set === 'ext' ? lerp(0.25, 3.2, S.sunny) : 0; sunL.color.set(S.sunny > 0.5 ? '#fff0d8' : '#ffb890');
    moonL.intensity = S.set === 'lib' ? 0.7 : 0; windowL.intensity = S.set === 'class' ? S.windowK : 0;
    windowL.color.set(S.night ? '#8aa8ff' : '#ffe2b0');
    skyWinM.color.setScalar(S.night ? 0.25 : 1);
    // clocks: stuck at 3:59 with the second hand twitching, unless the state says otherwise
    const cs = S.clock;   // [h, m, s]
    for (const c of clocks) setClock(c, cs[0], cs[1], cs[2]);
    drawTimer(S.timer, S.timerRed); timerM.color.setScalar(S.timerOn ? 1 : 0.05);
    drawBoard(S.board);
    // classroom lights, alarm
    for (const L of roomLights) L.intensity = 55 * S.roomLights; panelM.emissiveIntensity = 1.6 * S.roomLights; panelM.color.setScalar(0.4 + 0.6 * S.roomLights);
    const strobe = S.alarm ? (Math.sin(t * 14) > 0.2 ? 1 : 0) : 0;
    for (const s of strobes) { s.L.intensity = 120 * strobe; s.glow.material.opacity = strobe * 0.9; } MAT.redGlow.emissiveIntensity = strobe * 4;
    alarmBell.rotation.x = S.alarm ? Math.sin(t * 90) * 0.05 : 0;
    shaftM.opacity = S.shafts; motes.material.opacity = 0.5 * S.shafts + 0.15;
    motes.rotation.y = t * 0.01;
    door.rotation.y = -S.doorOpen * 1.6;
    keyFolder.visible = !S.keyTaken; cov.visible = true;
    // hallway doors + sunlight flood
    hallDoors.forEach((d, i) => { d.rotation.y = (i ? -1 : 1) * S.hallDoors * 1.7; });
    sunBehind.material.color.setScalar(S.hallDoors > 0 ? 0.9 + S.hallSun * 0.8 : 0); sunBehind.visible = S.hallDoors > 0.01;
    hallSun.intensity = S.hallSun * 400; hallShaft.material.opacity = S.hallSun * 0.07;
    for (const L of hallLights) L.intensity = 70 * (1 - S.hallSun * 0.4);
    // exterior: gates, doors, rule glow, lamps, birds
    gates.forEach((g, i) => { g.rotation.y = (i ? 1 : -1) * S.gateOpen * 1.5; });
    extDoors.forEach((d, i) => { d.rotation.y = (i ? -1 : 1) * S.extDoors * 1.4; }); doorGlow.visible = S.extDoors > 0.02;
    ruleGlowM.color.setRGB(S.ruleGlow * 1.2, S.ruleGlow * 0.6, S.ruleGlow * 0.2); ruleGlowM.opacity = S.ruleGlow;
    winLit.emissiveIntensity = lerp(1.1, 0.2, S.sunny);
    for (const sp of extLamps) sp.material.opacity = 0.5 * (1 - S.sunny);
    birds.forEach(({ b, wl, wr, k }) => { const a = t * 0.4 + k * 0.8; b.position.set(Math.cos(a) * (40 + k * 6), 40 + k * 2 + Math.sin(t + k) * 2, 60 + Math.sin(a) * (30 + k * 4)); b.rotation.y = -a; const fl = Math.sin(t * 9 + k) * 0.6; wl.rotation.z = fl; wr.rotation.z = -fl; b.visible = S.sunny > 0.5; });
    for (const tr of trees) tr.rotation.z = Math.sin(t * 0.9 + tr.position.x) * 0.012;
    // library: the flicker, book piles growing over the week
    const fl = S.flicker;
    lampL.intensity = 140 * fl; bulbM.emissiveIntensity = 3 * fl; lampSp.material.opacity = 0.7 * fl;
    hang.rotation.z = Math.sin(t * 0.7) * 0.03; hang.rotation.x = Math.cos(t * 0.5) * 0.02;
    piles.children.forEach(p => { p.visible = p.userData.k < S.piles; });
    libDust.rotation.y = t * 0.02;
  }

  return { group: W, update, SETS, sky, clocks, setClock, clockC, towerClock, hallClocks, gates, extDoors, hallDoors, keyFolder, TD, tiny, door, timerP, boardTex, ruleP, deskAt, libTables, hang };
}
