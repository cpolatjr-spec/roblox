// "Crystal Deep, part 2: The Lake of Lights". Shots are tied to narration lines (LINES) and story beats (BEATS) from timeline.js.
// World (see util.js): the Baron's tower far away at (230, 330), turned so its balcony faces -z; the Mushroom Forest around
// (-120, 300) with the clearing at (-100, 250) and the biggest mushroom at BIGM; the golems march +x along lanes GL; the lake
// is an ellipse around (0, -110); the boat waits at NEAR (14, 142), stops halfway at fx.BH (-4, -96) and lands at (0, -352);
// the Baron waits at SHORE (0, -385) with his golems behind him. The tunnel set sits at x = 3000.
// Bone angles [x, y, z]: x < 0 swings a limb forward; LeftArm z > 0 / RightArm z < 0 raise arms sideways; Head x < 0 lifts the chin.
// rotY: 0 faces +z. Times in keys/faces/cam are seconds from shot start. inBoat: [x, y, z] in the boat (bow +z), rotY relative to it.
import { DURATION, LINES, BEATS, CAPTIONS } from './timeline.js';
import { TUN, TOWER, CLEAR, BIGM, SHORE, NEAR, GL, GW, GT0, BUMP, groundY } from './util.js';
export { DURATION, CAPTIONS, BEATS, LINES };

const L = i => LINES[i].from, E = i => LINES[i].to, B = k => BEATS[k];
const PI = Math.PI;
const TX = TUN.x;
const yaw = (a, b) => Math.atan2(b[0] - a[0], b[2] - a[2]);

// ---------------- poses ----------------
const idle = { Head: [0, 0, 0], LeftArm: [0, 0, 0.06], RightArm: [0, 0, -0.06] };
const MOOD = {
  idle: { faces: [[0, 'neutral']], keys: [{ t: 0, ...idle }], extra(t, p, i) { p.Head[1] += Math.sin(t * 0.8 + i) * 0.2; } },
  happy: { faces: [[0, 'happy']], keys: [{ t: 0, ...idle }], extra(t, p, i) { p.Head[1] += Math.sin(t * 0.8 + i) * 0.2; p.Head[0] += Math.sin(t * 1.7 + i) * 0.05; } },
  look: { faces: [[0, 'worried']], keys: [{ t: 0, Head: [0.15, 0, 0], LeftArm: [-0.2, 0, 0.1], RightArm: [-0.2, 0, -0.1] }] },
  lookup: { faces: [[0, 'scared']], keys: [{ t: 0, Head: [-0.55, 0, 0], LeftArm: [-0.4, 0, 0.6], RightArm: [-0.4, 0, -0.6] }], extra(t, p, i) { p.Head[1] += Math.sin(t * 1.5 + i) * 0.25; } },
  awe: { faces: [[0, 'curious']], keys: [{ t: 0, Head: [-0.45, 0, 0], LeftArm: [-0.2, 0, 0.3], RightArm: [-0.2, 0, -0.3] }], extra(t, p, i) { p.Head[1] += Math.sin(t * 0.7 + i) * 0.3; } },
  scared: { faces: [[0, 'scared']], keys: [{ t: 0, Head: [-0.2, 0, 0], LeftArm: [-1.2, 0, 0.5], RightArm: [-1.2, 0, -0.5], Torso: [-0.08, 0, 0] }], extra(t, p, i) { p.Head[1] += Math.sin(t * 2 + i) * 0.15; } },
  run: { faces: [[0, 'scared']], keys: [{ t: 0, Torso: [0.18, 0, 0] }],
    extra(t, p, i) { const ph = t * 13 + i, s = Math.sin(ph); p.LeftLeg[0] = -s * 1.0; p.RightLeg[0] = s * 1.0; p.LeftArm[0] = s * 1.1; p.RightArm[0] = -s * 1.1; p.y = Math.abs(Math.cos(ph)) * 0.35; } },
  pant: { faces: [[0, 'worried']], keys: [{ t: 0, Torso: [0.25, 0, 0], Head: [-0.15, 0, 0], LeftArm: [-0.5, 0, 0.25], RightArm: [-0.5, 0, -0.25] }],
    extra(t, p) { const b = Math.sin(t * 9) * 0.07; p.Torso[0] += b; p.Head[0] -= b; p.LeftArm[2] += b; p.RightArm[2] -= b; } },
};
const M = (m, extra = {}) => ({ ...MOOD[m], ...extra });
const S = [];
const shot = (from, def) => S.push({ from, ...def });
const cam = (dur, a, b, fa = 46, fb = fa, extra = {}) => [{ t: 0, pos: a[0], look: a[1], fov: fa, ...extra }, { t: dur, pos: b[0], look: b[1], fov: fb }];
const add = (a, b) => a.map((x, i) => x + b[i]);
const ground = (x, z, dy = 0) => [x, groundY(x, z) + dy, z];

// sitting on a thwart in the boat (the seat top is 0.5 above the waterline)
const SIT = { LeftLeg: [-1.4, 0, 0.1], RightLeg: [-1.4, 0, -0.1], y: -1.05 };
const sitKeys = (extra = {}) => [{ t: 0, ...SIT, ...extra }];
const row = (k = 1, ph = 0) => (t, p) => { const w = Math.sin(t * (k > 1 ? 7 : 4.2) + ph); p.LeftArm = [-1.35 - w * 0.45, 0, 0.25]; p.RightArm = [-1.35 - w * 0.45, 0, -0.25]; p.Torso[0] = 0.05 - w * 0.25 * k; p.Head[0] = -0.05 + w * 0.1; };
const heroRow = (k, faces = [[0, 'determined']]) => ({ inBoat: [0, -0.45, 0.2], rotY: PI, faces, keys: sitKeys(), extra: row(k) });
const nibBow = (faces = [[0, 'worried']], extra) => ({ inBoat: [0, -0.45, 2.55], rotY: 0, faces, keys: sitKeys({ Torso: [0.05, 0, 0], LeftArm: [-0.3, 0, 0.2], RightArm: [-0.3, 0, -0.2] }), ...(extra ? { extra } : {}) });

// ---------------- the golems ----------------
const gX = (k, t) => GL[k][1] + GW * (Math.min(t, B('pop') + 0.3) - GT0);
const gStep = (cad = 3.2) => (t, p) => { const s = Math.sin(t * cad); p.LeftLeg[0] = -s * 0.55; p.RightLeg[0] = s * 0.55; p.LeftArm[0] = s * 0.45; p.RightArm[0] = -s * 0.45; p.y = Math.abs(Math.cos(t * cad)) * 0.12; p.Torso[1] = Math.sin(t * cad) * 0.06; };
const golemMarch = (k, from, to, extra = {}) => { const x0 = gX(k, from), x1 = gX(k, to), z = GL[k][0];
  return { pos: [x0, 0, z], ground: true, rotY: PI / 2, faces: [[0, 'neutral']], keys: [{ t: 0, Head: [0.15, 0, 0] }], path: { p: [x1, 0, z], from: 0, to: to - from, e: 'lin' },
    extra: (t, p) => { if (from + t < B('pop') + 0.3) gStep()(t + k, p); else p.Head[1] = Math.sin(t * 1.3 + k) * 0.5; }, ...extra }; };
// the Baron's balcony (the tower is turned: he faces -z)
const BAR = [TOWER.x, TOWER.balY, TOWER.z - TOWER.balR + 2.4];
const balc = { towerGlow: 0.4, exposure: 0.75, bloom: 0.3, env: 0.3 };
// the far shore
const HS = [1.6, 0, -366], NS = [-2.2, 0, -365.5], BS = [SHORE.x, 0, SHORE.z];
const baronS = (faces, keys, extra) => ({ pos: BS, ground: true, rotY: 0, faces, keys: keys || [{ t: 0, Head: [0.05, 0, 0], LeftArm: [-0.1, 0, 0.15], RightArm: [-0.1, 0, -0.15] }], ...(typeof extra === 'function' ? { extra } : extra || {}) });
const ARMY = [0, 1, 2, 3, ...Array.from({ length: 15 }, (_, i) => i + 5)];
const army = (pose = 'stand') => { const o = {};
  ARMY.forEach((k, i) => { const row = Math.floor(i / 5), c = i % 5, x = (c - 2) * 15 + (row % 2 ? 7.5 : 0) + (row === 3 ? 0 : 0), z = SHORE.z - 14 - row * 11;
    o['golem' + k] = { pos: [x, 0, z], ground: true, rotY: Math.atan2(-x * 0.12, 1), faces: [[0, 'neutral']],
      keys: [{ t: 0, Head: [0.1, 0, 0], LeftArm: [-0.15, 0, 0.12], RightArm: [-0.15, 0, -0.12] }],
      extra: pose === 'cover' ? (t, p) => { const c = Math.min(1, t / 0.35); p.LeftArm = [-2.0 * c, 0, -0.55 * c]; p.RightArm = [-2.0 * c, 0, 0.55 * c]; p.Head = [0.35 * c, 0, 0]; p.Torso[0] = 0.15 * c; }
        : (t, p) => { p.Head[1] = Math.sin(t * 0.6 + k) * 0.12; p.Torso[0] = Math.sin(t * 1.2 + k) * 0.02; } }; });
  return o; };
// the golem that grabs Nib
const GG = [-9.5, 0, -367.5];
const holdNib = (armX, faces = [[0, 'scared']]) => ({ attach: { key: 'golem4', arm: 'RightArm', off: [0.2, -3.6, 0.9] }, rotY: 0.3, faces, keys: [{ t: 0, LeftArm: [-0.6, 0, 0.9], RightArm: [-0.6, 0, -0.9], Head: [0.2, 0, 0] }],
  extra(t, p) { const s = Math.sin(t * 9); p.LeftLeg[0] = s * 0.7; p.RightLeg[0] = -s * 0.7; p.LeftArm[2] += s * 0.2; p.RightArm[2] -= s * 0.2; } });
const grabber = (keys, extra = {}) => ({ pos: GG, ground: true, rotY: 1.35, faces: [[0, 'neutral']], keys, ...extra });
// the hero holding the egg out in both hands
const HOLD = { RightArm: [-1.25, 0, 0.32], LeftArm: [-1.25, 0, -0.32], Head: [0.3, 0, 0] };
const eggHand = { eggAt: { off: [1.0, -2.25, -0.7] } };
const heroS = (faces, keys, extra = {}) => ({ pos: HS, ground: true, rotY: PI + 0.08, faces, keys, ...extra });

// ================= 1. THE HUNT =================
shot(0, { ...balc, aperture: 0.0009, focus: 'baron', camEase: 'sin', cam: cam(B('hunt'), [[BAR[0] - 3.4, 75.4, BAR[2] - 13], [BAR[0], 76.4, BAR[2]]], [[BAR[0] - 2.2, 76.2, BAR[2] - 8.5], [BAR[0], 76.6, BAR[2]]], 34, 30),
  actors: { baron: { pos: BAR, rotY: PI, faces: [[0, 'baronMad'], [1.4, 'baronGrin']], keys: [{ t: 0, Head: [0.05, 0, 0], LeftArm: [-0.2, 0, 0.1], RightArm: [-0.2, 0, -0.1] }, { t: 1.2, RightArm: [-1.5, 0, -0.2], LeftArm: [-0.2, 0, 0.15], Head: [-0.05, 0.15, 0] }] } } });
{ const dz = TOWER.z - 18, gs = {};
  for (let k = 0; k < 8; k++) { const x = TOWER.x + (k % 2 ? 6 : -6), z = dz - 8 - Math.floor(k / 2) * 11; gs['golem' + (k + 5)] = { pos: [x, 0, z], ground: true, rotY: PI, beam: true, faces: [[0, 'neutral']], keys: [{ t: 0, Head: [0.15, 0, 0] }],
    path: { p: [x, 0, z - 9], from: 0, to: 3, e: 'lin' }, extra: (t, p) => { gStep(3.4)(t + k * 0.7, p); p.Head[1] = Math.sin(t * 0.9 + k) * 0.4; } }; }
  shot(B('hunt'), { aperture: 0, wide: true, camEase: 'sin', cam: cam(L(2) - B('hunt'), [[TOWER.x + 30, 3.5, dz - 70], [TOWER.x, 14, dz - 20]], [[TOWER.x + 26, 5, dz - 62], [TOWER.x, 20, dz - 20]], 50, 52), actors: gs }); }

// ================= 2. THREE DAYS IN THE TUNNELS =================
const tunRun = (x, z0, z1, dur, i, extra = {}) => ({ pos: [x, 0, z0], rotY: 0, ...MOOD.run, path: { p: [x, 0, z1], from: 0, to: dur, e: 'lin' }, idx: i, ...extra });
shot(L(2), { set: 'tunnel', aperture: 0, cam: cam(3.2, [[TX + 0.5, 3.4, 16], [TX, 3, -10]], [[TX + 0.3, 3.6, 18], [TX, 3, -6]], 50, 50),
  actors: { hero: tunRun(TX - 1.1, -26, 4, 3.2, 0, { faces: [[0, 'determined']] }), nib: tunRun(TX + 1.3, -30, 0, 3.2, 1, { faces: [[0, 'worried']] }) } });
shot(L(2) + 3.2, { set: 'tunnel', aperture: 0.0012, focus: 'hero', cam: cam(B('heavier') - L(2) - 3.2 + 0.4, [[TX + 1.6, 4.2, 1], [TX - 1, 3, -8]], [[TX + 1.4, 4.0, -2], [TX - 1, 2.8, -12]], 46, 44),
  actors: { hero: { pos: [TX - 1, 0, -6], rotY: 0.15, faces: [[0, 'worried']], keys: [{ t: 0, Torso: [0.3, 0, 0], RightArm: [-0.5, 0, 0.6], LeftArm: [-0.3, 0, 0.2], Head: [0.3, -0.4, 0] }],
      path: { p: [TX - 1, 0, -10], from: 0, to: 2.6, e: 'lin' }, walk: { speed: 0, until: 9, cadence: 6, swing: 0.5 }, breath: 8, breathAmp: 0.06 },
    nib: { pos: [TX + 1.6, 0, -12], rotY: PI - 0.3, ...MOOD.look, keys: [{ t: 0, Head: [0.2, 0, 0], LeftArm: [-0.6, 0, 0.2], RightArm: [-0.2, 0, -0.1] }] } } });
shot(B('heavier') + 0.4, { set: 'tunnel', aperture: 0.002, focus: 'bag', camRel: 'bag', camEase: 'sin', cam: cam(L(3) - B('heavier') - 0.4, [[-3.2, 1.3, 4.2], [0, 0, 0]], [[-2.6, 1.1, 3.4], [0, 0, 0]], 40, 34), bagGlow: 1.4,
  actors: { hero: { pos: [TX - 1, 0, -10], rotY: 0.15, faces: [[0, 'worried']], keys: [{ t: 0, Torso: [0.3, 0, 0], RightArm: [-0.5, 0, 0.6], LeftArm: [-0.3, 0, 0.2], Head: [0.45, -0.6, 0] }], breath: 8, breathAmp: 0.06 } } });

// ================= 3. THE MUSHROOM FOREST =================
shot(L(3), { aperture: 0, wide: true, camEase: 'sin', gtao: false, cam: cam(B('giant') - L(3), [[-14, 4, 318], [-60, 8, 290]], [[-6, 30, 330], [-110, 22, 270]], 56, 58),
  actors: { hero: { pos: [-30, 0, 304], ground: true, rotY: yaw([-30, 0, 304], [-80, 0, 280]), ...MOOD.awe, walk: { speed: 1.4, until: 9, cadence: 6, swing: 0.5 } },
    nib: { pos: [-27, 0, 308], ground: true, rotY: yaw([-27, 0, 308], [-80, 0, 284]), ...MOOD.awe, idx: 1, walk: { speed: 1.3, until: 9, cadence: 6, swing: 0.5 } } } });
shot(B('giant'), { aperture: 0, wide: true, camEase: 'sin', cam: cam(L(4) - B('giant'), [[-72, 2, 276], [-100, 18, 256]], [[-74, 2.5, 272], [-108, 42, 252]], 58, 62),
  actors: { hero: { pos: [-84, 0, 268], ground: true, rotY: -2.1, ...MOOD.awe }, nib: { pos: [-82, 0, 271], ground: true, rotY: -2.3, ...MOOD.awe, idx: 1 } } });
shot(L(4), { aperture: 0.0014, focus: 'hero', camEase: 'sin', cam: cam(B('bugs') - L(4), [[-96.5, 3.6, 260], [-98.5, 5.2, 250]], [[-96.2, 3.8, 258.4], [-98.5, 5.4, 250]], 46, 42),
  actors: { hero: { pos: [-98.5, 0, 250.5], ground: true, rotY: 0.35, ...MOOD.awe, keys: [{ t: 0, Head: [-0.4, 0, 0], LeftArm: [-0.7, 0, 0.3], RightArm: [-0.2, 0, -0.2] }, { t: 1.6, Head: [-0.5, 0.2, 0], LeftArm: [-1.3, 0, 0.2], RightArm: [-0.2, 0, -0.2] }], faces: [[0, 'curious'], [1.4, 'happy']] },
    nib: { pos: [-101.5, 0, 248.5], ground: true, rotY: 0.6, ...MOOD.awe, idx: 1 } } });
shot(B('bugs'), { aperture: 0.0006, focus: [-112, 12, 262], camEase: 'sin', cam: cam(L(5) - B('bugs'), [[-92, 9, 244], [-112, 12, 262]], [[-96, 12, 242], [-120, 14, 266]], 44, 40), actors: {} });
shot(L(5), { aperture: 0.001, focus: 'hero', cam: cam(B('stomp') - L(5), [[-95, 4.2, 258], [-99.5, 3.6, 249.5]], [[-95.5, 4.0, 256.8], [-99.5, 3.7, 249.5]], 40, 38),
  actors: { hero: { pos: [-98.5, 0, 250.5], ground: true, rotY: 0.35, faces: [[0, 'happy']], keys: [{ t: 0, ...idle, Head: [-0.15, 0, 0] }] }, nib: { pos: [-101, 0, 249.5], ground: true, rotY: 0.8, faces: [[0, 'happy']], keys: [{ t: 0, ...idle }] } } });
shot(B('stomp'), { aperture: 0.0008, focus: 'nib', shakeCam: 0.5, cam: cam(L(6) - B('stomp'), [[-93.5, 4.2, 256], [-100, 3.5, 249.5]], [[-93.8, 4.1, 255.4], [-100, 3.5, 249.5]], 44, 42),
  actors: { hero: { pos: [-98.5, 0, 250.5], ground: true, rotY: -1.3, faces: [[0, 'shocked']], keys: [{ t: 0, rotY: 1.6, Head: [0.1, 0, 0] }, { t: 0.4, rotY: 0, LeftArm: [-0.6, 0, 0.5], RightArm: [-0.6, 0, -0.5] }] },
    nib: { pos: [-101, 0, 249.5], ground: true, rotY: -1.5, faces: [[0, 'scared']], keys: [{ t: 0, rotY: 2.0 }, { t: 0.35, rotY: 0, LeftArm: [-1.2, 0, 0.5], RightArm: [-1.2, 0, -0.5] }] } } });

// ================= 4. THE GOLEMS =================
{ const g0 = (t) => [gX(0, t), 0, GL[0][0]];
  shot(L(6), { aperture: 0, wide: true, cam: cam(B('backs') - L(6), [[g0(L(6))[0] + 24, 2.2, 230], [g0(L(6))[0] + 2, 10, 236]], [[g0(L(6))[0] + 22, 2.8, 229], [g0(B('backs'))[0], 14, 236]], 52, 50), shakeCam: 0.5,
    actors: { golem0: golemMarch(0, L(6), B('backs')), golem1: golemMarch(1, L(6), B('backs')), golem4: golemMarch(4, L(6), B('backs')) } });
  // crystals growing out of its back
  shot(B('backs'), { aperture: 0.0008, focus: [gX(0, B('backs') + 1.5) , 12, 236], camEase: 'sin', cam: cam(2.8, [[gX(0, B('backs')) - 12, 18, 243], [gX(0, B('backs')) + 1, 11, 236]], [[gX(0, B('backs') + 2.8) - 12, 17.5, 241], [gX(0, B('backs') + 2.8) + 1, 11, 236]], 46, 44),
    actors: { golem0: golemMarch(0, B('backs'), B('backs') + 2.8), golem1: golemMarch(1, B('backs'), B('backs') + 2.8) } });
  // three times taller than us: one passes right behind the mushroom they hide behind
  const t0 = B('backs') + 2.8, d = L(7) - t0;
  shot(t0, { aperture: 0.0006, focus: 'hero', cam: cam(d, [[-93, 2.4, 262], [-112, 8, 246]], [[-93.5, 2.2, 261], [-112, 10, 246]], 50, 50), shakeCam: 0.6,
    actors: { hero: { pos: [-100.5, 0, 254], ground: true, rotY: -2.2, ...MOOD.scared, keys: [{ t: 0, Head: [-0.35, 0, 0], LeftArm: [-1.2, 0, 0.5], RightArm: [-1.2, 0, -0.5], Torso: [0.15, 0, 0], y: -0.4 }] },
      nib: { pos: [-98, 0, 255], ground: true, rotY: -2.4, ...MOOD.scared, idx: 1, keys: [{ t: 0, Head: [-0.4, 0, 0], LeftArm: [-1.4, 0, 0.6], RightArm: [-1.0, 0, -0.5], y: -0.5, Torso: [0.15, 0, 0] }] },
      golem2: { pos: [-122, 0, 238], ground: true, rotY: PI / 2 + 0.3, faces: [[0, 'neutral']], keys: [{ t: 0, Head: [0.2, 0, 0] }], path: { p: [-114, 0, 243], from: 0, to: d, e: 'lin' }, extra: gStep(3.2) } } });
  // five of them, smashing mushrooms out of the way
  const five = {}; for (let k = 0; k < 5; k++) five['golem' + k] = golemMarch(k, L(7), B('smash'));
  shot(L(7), { aperture: 0, wide: true, camEase: 'sin', cam: cam(B('smash') - L(7), [[-150, 36, 214], [-200, 6, 256]], [[-152, 32, 220], [-196, 8, 256]], 52, 52), shakeCam: 0.4, actors: five });
  const fiveB = {}; for (let k = 0; k < 5; k++) { fiveB['golem' + k] = golemMarch(k, B('smash'), L(8));
    const hit = B('smash') + k * 0.42 - B('smash'); fiveB['golem' + k].keys = [{ t: 0, Head: [0.15, 0, 0] }, { t: Math.max(0.01, hit - 0.35), RightArm: [-2.0, 0, -0.6] }, { t: hit + 0.1, RightArm: [-0.4, 0, 0.3], Torso: [0.2, -0.3, 0] }, { t: hit + 0.7, RightArm: [-0.2, 0, 0], Torso: [0, 0, 0] }];
    fiveB['golem' + k].extra = (t, p) => { const s = Math.sin((t + k) * 3.2); p.LeftLeg[0] = -s * 0.55; p.RightLeg[0] = s * 0.55; p.LeftArm[0] = s * 0.45; }; }
  shot(B('smash'), { aperture: 0, wide: true, cam: cam(L(8) - B('smash'), [[-150, 9, 252], [-182, 10, 252]], [[-152, 9.5, 254], [-180, 11, 252]], 58, 58), shakeCam: 0.6, actors: fiveB });
}

// ================= 5. NIB'S ROCK, THE SPORE CLOUD =================
const NIB_F = [-97.5, 0, 248.5], NIB_Y = yaw(NIB_F, [BIGM.x, 0, BIGM.z]);
const throwT = B('throw') + 0.35 - L(8);
shot(L(8), { aperture: 0.0012, focus: 'nib', cam: cam(B('throw') + 0.9 - L(8), [[-93, 3.8, 243], [-98.5, 4.5, 248.8]], [[-93.4, 3.9, 243.6], [-98.5, 4.8, 248.8]], 44, 42),
  actors: { nib: { pos: NIB_F, ground: true, rotY: NIB_Y, faces: [[0, 'determined'], [throwT, 'fierce']], prop: 'rock',
      keys: [{ t: 0, RightArm: [-0.4, 0, -0.1], Head: [-0.3, 0, 0] }, { t: throwT - 0.35, RightArm: [-2.9, 0, -0.3], LeftArm: [-1.0, 0, 0.3], Torso: [-0.12, 0.4, 0], Head: [-0.45, 0, 0] }, { t: throwT, RightArm: [-1.4, 0, -0.1], LeftArm: [-0.2, 0, 0.3], Torso: [0.15, -0.35, 0], Head: [-0.5, 0, 0] }, { t: throwT + 0.4, RightArm: [-0.8, 0, -0.1], Torso: [0.1, -0.2, 0], Head: [-0.55, 0, 0] }],
      extra(t, p) { if (t > throwT) p.RightArm[1] = 0; } },
    hero: { pos: [-100.5, 0, 253], ground: true, rotY: NIB_Y + 0.3, ...MOOD.scared, keys: [{ t: 0, Head: [-0.4, 0, 0], LeftArm: [-1.0, 0, 0.4], RightArm: [-0.8, 0, -0.4] }] } } });
S[S.length - 1].actors.nib.propUntil = throwT;
shot(B('throw') + 0.9, { aperture: 0, wide: true, camEase: 'sin', cam: cam(B('pop') - B('throw') - 0.9, [[-110, 8, 236], [-130, 32, 256]], [[-112, 9, 236], [BIGM.x + 4, BIGM.h - 4, BIGM.z - 3]], 50, 44),
  actors: { golem0: golemMarch(0, B('throw') + 0.9, B('pop')), golem1: golemMarch(1, B('throw') + 0.9, B('pop')), golem2: golemMarch(2, B('throw') + 0.9, B('pop')) } });
{ const cloudGolems = {}; for (let k = 0; k < 5; k++) { cloudGolems['golem' + k] = golemMarch(k, B('pop'), L(9));
    cloudGolems['golem' + k].keys = [{ t: 0, Head: [0.15, 0, 0] }, { t: 0.5, Head: [-0.4, 0, 0], LeftArm: [-0.5, 0, 0.5], RightArm: [-0.5, 0, -0.5] }]; }
  shot(B('pop'), { aperture: 0, wide: true, camEase: 'sin', cam: cam(L(9) - B('pop'), [[-104, 12, 222], [-150, 38, 262]], [[-98, 16, 214], [-156, 16, 262]], 54, 58), shakeCam: 0.4,
    actors: { ...cloudGolems, hero: { pos: [-100.5, 0, 253], ground: true, rotY: NIB_Y, ...MOOD.lookup }, nib: { pos: NIB_F, ground: true, rotY: NIB_Y, faces: [[0, 'happy']], keys: [{ t: 0, RightArm: [-0.8, 0, -0.1], Head: [-0.5, 0, 0] }, { t: 0.6, RightArm: [-2.6, 0, -0.6], LeftArm: [-0.2, 0, 0.2], Head: [-0.3, 0, 0] }] } } }); }
// blind golems groping in the pink cloud
const blind = (k, x, z, r, ph) => ({ pos: [x, 0, z], ground: true, rotY: r, faces: [[0, 'neutral']], keys: [{ t: 0, Head: [0.1, 0, 0] }],
  extra(t, p) { const s = Math.sin(t * 2.2 + ph); p.LeftArm = [-1.5 + s * 0.4, 0, 0.3 + s * 0.2]; p.RightArm = [-1.5 - s * 0.4, 0, -0.3 + s * 0.2]; p.Head[1] = Math.sin(t * 1.4 + ph) * 0.6; p.Torso[1] = Math.sin(t * 1.1 + ph) * 0.2; } });
shot(L(9), { aperture: 0.0004, focus: 'golem1', fogNear: 20, fogFar: 300, cam: cam(B('swung') - L(9), [[-160, 9, 238], [-170, 11, 250]], [[-162, 9.5, 239], [-171, 12, 251]], 50, 48),
  actors: { golem1: blind(1, -170, 250, 0.4, 0), golem0: blind(0, -176, 238, 0.9, 1.5), golem3: blind(3, -182, 272, 2.6, 3) } });
// they swing at the cloud and smash into each other
{ const dt = B('bump') - B('swung'), gA = [BUMP.x - 1, 0, BUMP.z - 9], gB = [BUMP.x + 1, 0, BUMP.z + 9];
  const swinger = (p0, p1, ry, ph, fallDir) => ({ pos: p0, ground: true, rotY: ry, faces: [[0, 'neutral']], path: { p: p1, from: 0.3, to: dt, e: 'in' },
    keys: [{ t: 0, Head: [0.1, 0, 0] }, { t: 0.35, RightArm: [-2.6, 0, -0.9], LeftArm: [-0.6, 0, 0.4], Torso: [-0.1, 0.4, 0] }, { t: 0.75, RightArm: [-0.6, 0, 0.6], LeftArm: [-0.4, 0, 0.3], Torso: [0.25, -0.5, 0] },
      { t: dt - 0.4, RightArm: [-2.4, 0, -0.8], Torso: [-0.1, 0.4, 0] }, { t: dt, RightArm: [-0.5, 0, 0.5], Torso: [0.2, -0.4, 0] }, { t: dt + 0.5, RightArm: [-1.2, 0, -1.0], LeftArm: [-1.2, 0, 1.0], Torso: [-0.2, 0, 0], rotX: -0.35 * fallDir, x: 0 }, { t: dt + 1.3, rotX: -0.5 * fallDir, RightArm: [-1.6, 0, -1.3], LeftArm: [-1.6, 0, 1.3] }],
    extra(t, p) { if (t < dt) { const s = Math.sin(t * 4 + ph); p.LeftLeg[0] = -s * 0.5; p.RightLeg[0] = s * 0.5; } } });
  shot(B('swung'), { aperture: 0, fogNear: 30, fogFar: 380, cam: cam(L(10) - B('swung'), [[BUMP.x - 34, 12, BUMP.z - 6], [BUMP.x, 8, BUMP.z]], [[BUMP.x - 31, 13, BUMP.z - 5], [BUMP.x, 9, BUMP.z]], 52, 52), shakeCam: 0.5,
    actors: { golem1: swinger(gA, [BUMP.x - 0.5, 0, BUMP.z - 3.2], 0, 0, 1), golem2: swinger(gB, [BUMP.x + 0.5, 0, BUMP.z + 3.2], PI, 1, 1), golem0: blind(0, BUMP.x - 12, BUMP.z - 22, 0.3, 2) } }); }

// ================= 6. TO THE LAKE =================
shot(L(10), { aperture: 0, focus: 'hero', cam: cam(B('lakeRev') - L(10), [[-48, 4, 196], [-62, 3, 214]], [[-46, 4, 192], [-50, 3, 200]], 48, 48),
  actors: { hero: { pos: [-72, 0, 226], ground: true, rotY: yaw([-72, 0, 226], [-48, 0, 196]), ...MOOD.run, path: { p: [-52, 0, 201], from: 0, to: 1.6, e: 'lin' } },
    nib: { pos: [-76, 0, 228], ground: true, rotY: yaw([-76, 0, 228], [-52, 0, 197]), ...MOOD.run, idx: 1, path: { p: [-55, 0, 203], from: 0, to: 1.6, e: 'lin' } } } });
shot(B('lakeRev'), { aperture: 0, wide: true, camEase: 'sin', cam: cam(L(11) - B('lakeRev'), [[-20, 5, 182], [-10, 3, 160]], [[-24, 16, 196], [0, 0, 40]], 52, 58),
  actors: { hero: { pos: [-14, 0, 164], ground: true, rotY: PI - 0.2, ...MOOD.awe, keys: [{ t: 0, Head: [-0.1, 0, 0], LeftArm: [-0.2, 0, 0.3], RightArm: [-0.2, 0, -0.3] }], faces: [[0, 'shocked']] },
    nib: { pos: [-10, 0, 166], ground: true, rotY: PI + 0.2, ...MOOD.awe, idx: 1, faces: [[0, 'shocked']] } } });
shot(L(11), { aperture: 0, wide: true, camEase: 'sin', cam: cam(B('fish') - L(11), [[10, 2.0, 128], [0, 1, -200]], [[4, 2.4, 112], [0, 2, -220]], 50, 46), actors: {} });
shot(B('fish'), { aperture: 0, wide: true, camEase: 'sin', cam: cam(L(12) - B('fish'), [[24, 16, 122], [12, -2, 100]], [[8, 14, 118], [-6, -2, 102]], 50, 50), actors: {} });

// ================= 7. THE OLD BOAT =================
shot(L(12), { aperture: 0, focus: 'hero', cam: cam(B('push') - 1.4 - L(12), [[26, 4, 150], [12, 1.5, 142]], [[25, 4.5, 152], [12, 2, 142]], 46, 46),
  actors: { hero: { pos: [-2, 0, 166], ground: true, rotY: yaw([-2, 0, 166], [11, 0, 146]), ...MOOD.run, path: { p: [10, 0, 147.5], from: 0, to: 1.4, e: 'lin' } },
    nib: { pos: [-6, 0, 168], ground: true, rotY: yaw([-6, 0, 168], [16, 0, 149]), ...MOOD.run, idx: 1, path: { p: [15, 0, 149], from: 0.1, to: 1.5, e: 'lin' } } } });
shot(B('push') - 1.4, { aperture: 0, focus: 'nib', cam: cam(B('half') - B('push') + 1.4, [[32, 5, 132], [14, 1, 142]], [[30, 5, 128], [14, 1, 134]], 48, 48),
  actors: { hero: heroRow(0.6, [[0, 'determined']]), nib: { inBoat: [0, -0.45, -2.6], rotY: PI, faces: [[0, 'determined'], [1.6, 'happy']], keys: sitKeys({ LeftArm: [-1.4, 0, 0.2], RightArm: [-1.4, 0, -0.2], Torso: [0.3, 0, 0] }) } } });

// ================= 8. HALFWAY: THE FISH FLEE, THE LURE =================
shot(L(13), { aperture: 0, wide: true, camEase: 'sin', cam: cam(B('flee') - L(13), [[60, 70, -40], [-4, -1, -96]], [[46, 60, -56], [-4, -1, -96]], 42, 38), actors: { hero: heroRow(0.6), nib: nibBow() } });
shot(B('flee'), { aperture: 0, wide: true, cam: cam(L(14) - B('flee'), [[-2, 46, -88], [-4, -1, -100]], [[-2, 50, -86], [-4, -1, -100]], 50, 52), actors: { hero: heroRow(0, [[0, 'worried']]), nib: nibBow([[0, 'scared']]) } });
shot(L(14), { aperture: 0, camBoat: true, cam: cam(B('ball') - L(14), [[2.2, 5.5, -5], [0, 0.5, 14]], [[2.0, 5.3, -4.2], [0, 1.2, 14]], 50, 46),
  actors: { hero: { inBoat: [0, -0.45, 0.2], rotY: 0, faces: [[0, 'worried']], keys: sitKeys({ Head: [0.2, 0, 0], LeftArm: [-0.3, 0, 0.1], RightArm: [-0.3, 0, -0.1] }) }, nib: nibBow([[0, 'scared']]) } });
shot(B('ball'), { bloom: 0.25, aperture: 0.0008, focus: 'lure', camBoat: true, lookAt: 'lure', lookK: 0.7, cam: cam(L(15) - B('ball'), [[3.5, 2.6, 0.5], [0, 5, 8]], [[3.2, 2.4, 1.2], [0, 5, 8]], 48, 44),
  actors: { hero: { inBoat: [0, -0.45, 0.2], rotY: 0.1, faces: [[0, 'shocked']], keys: sitKeys({ Head: [-0.35, 0, 0], LeftArm: [-0.5, 0, 0.3], RightArm: [-0.5, 0, -0.3] }) }, nib: { ...nibBow([[0, 'shocked']]), keys: sitKeys({ Head: [-0.45, 0, 0], LeftArm: [-1.2, 0, 0.4], RightArm: [-1.2, 0, -0.4], Torso: [-0.15, 0, 0] }) } } });

// ================= 9. THE GIANT FISH =================
shot(L(15), { bloom: 0.2, aperture: 0, wide: true, camBoat: true, lookAt: 'fish', lookK: 0.35, shakeCam: 0.5, cam: cam(B('teeth') - L(15), [[-2.4, 2.2, -5.5], [0, 7, 20]], [[-2.8, 1.8, -7], [0, 8, 20]], 56, 60),
  actors: { hero: { inBoat: [0, -0.45, 0.2], rotY: 0, faces: [[0, 'scared']], keys: sitKeys({ Head: [-0.4, 0, 0], LeftArm: [-1.2, 0, 0.5], RightArm: [-1.2, 0, -0.5], Torso: [-0.2, 0, 0] }) },
    nib: { ...nibBow([[0, 'scared']]), keys: sitKeys({ Head: [-0.5, 0, 0], LeftArm: [-1.5, 0, 0.6], RightArm: [-1.5, 0, -0.6], Torso: [-0.25, 0, 0] }) } } });
shot(B('teeth'), { bloom: 0.2, aperture: 0.0008, focus: [0, 0, -112], cam: cam(L(16) - B('teeth'), [[9, 3.2, -99], [0, 0.5, -113]], [[7.5, 2.6, -101], [0, 0.3, -114]], 42, 36), actors: {} });
shot(L(16), { aperture: 0, wide: true, camEase: 'sin', cam: cam(B('bagGlow') - L(16), [[34, 6, -104], [-2, 3, -104]], [[32, 7, -98], [-2, 3, -104]], 46, 44),
  actors: { hero: { inBoat: [0, -0.45, 0.2], rotY: 0, faces: [[0, 'scared']], keys: sitKeys({ Head: [-0.3, 0, 0], LeftArm: [-1.0, 0, 0.5], RightArm: [-1.0, 0, -0.5], Torso: [-0.2, 0, 0] }) }, nib: { ...nibBow([[0, 'scared']]), keys: sitKeys({ Torso: [-0.3, 0, 0], LeftArm: [-1.2, 0, 0.5], RightArm: [-1.2, 0, -0.5], Head: [-0.4, 0, 0] }) } } });
shot(B('bagGlow'), { aperture: 0.0018, focus: 'bag', bagGlow: 1.3, bagWater: 1, camRel: 'bag', cam: cam(L(17) - B('bagGlow'), [[-2.4, 1.6, 2.2], [0, 0, 0]], [[-2.0, 1.4, 1.8], [0, 0, 0]], 44, 38),
  actors: { hero: { inBoat: [0, -0.45, 0.2], rotY: 0, faces: [[0, 'shocked']], keys: sitKeys({ Head: [0.45, -0.5, 0], LeftArm: [-0.3, 0, 0.4], RightArm: [-0.3, 0, -0.3] }) } } });
// the jacket
shot(L(17), { aperture: 0.0012, focus: 'hero', bagWater: 1, camBoat: true, cam: cam(B('shine') - L(17), [[-3.8, 3.4, -3.2], [-0.2, 2.1, 0.6]], [[-3.4, 3.2, -2.8], [-0.2, 1.9, 0.6]], 46, 42),
  actors: { hero: { inBoat: [0, -0.45, 0.2], rotY: 0, faces: [[0, 'determined']], keys: [{ t: 0, ...SIT, Head: [0.4, -0.4, 0], LeftArm: [-0.4, 0, 0.3], RightArm: [-0.4, 0, -0.2] }, { t: 0.6, ...SIT, Head: [0.45, -0.5, 0], RightArm: [-0.7, 0, 0.9], LeftArm: [-0.9, 0, -0.2], Torso: [0.2, 0, 0] }, { t: 1.2, ...SIT, Head: [0.4, -0.6, 0], RightArm: [-0.5, 0, 0.8], LeftArm: [-0.6, 0, 0.3], Torso: [0.25, 0, 0] }] },
    nib: { ...nibBow([[0, 'scared']]), keys: sitKeys({ Torso: [-0.3, 0, 0], LeftArm: [-1.2, 0, 0.5], RightArm: [-1.2, 0, -0.5], Head: [-0.4, 0, 0] }) } } });
shot(B('shine'), { aperture: 0, wide: true, bagWater: 1, camBoat: true, cam: cam(L(18) - B('shine'), [[3.4, 2.0, -3.2], [-0.8, 2.0, 0.4]], [[3.6, 1.8, -3.8], [-0.8, 2.2, 0.4]], 54, 56),
  actors: { hero: { inBoat: [0, -0.45, 0.2], rotY: 0, faces: [[0, 'scared']], keys: sitKeys({ Head: [-0.4, 0, 0], RightArm: [-0.5, 0, 0.8], LeftArm: [-0.6, 0, 0.3], Torso: [0.1, 0, 0] }) }, nib: nibBow([[0, 'scared']]) } });

// ================= 10. THE LANTERN =================
{ const gT = B('grabL') - L(18), tT = B('throwL') - L(18);
  shot(L(18), { aperture: 0.0008, focus: 'nib', camBoat: true, cam: cam(B('throwL') + 0.25 - L(18), [[9.5, 5.2, -1.5], [0, 4.0, 2.4]], [[10, 5.4, -2.0], [-0.5, 4.4, 2.4]], 50, 52),
    actors: { hero: { inBoat: [0, -0.45, 0.2], rotY: 0, faces: [[0, 'scared']], keys: sitKeys({ Head: [-0.3, 0, 0], RightArm: [-0.5, 0, 0.8], LeftArm: [-0.6, 0, 0.3] }) },
      nib: { inBoat: [0, -0.45, 2.55], rotY: 0, faces: [[0, 'determined'], [tT - 0.4, 'fierce']], prop2From: gT, prop2: 'lantern',
        keys: [{ t: 0, ...SIT }, { t: gT - 0.3, y: 0, LeftLeg: [0, 0, 0], RightLeg: [0, 0, 0], LeftArm: [-2.6, 0, 0.2], Head: [-0.4, 0, 0] }, { t: gT + 0.3, y: 0, LeftArm: [-2.2, 0, 0.1], Head: [-0.3, 0, 0], rotY: 0 },
          { t: tT - 0.3, y: 0, LeftArm: [-3.0, 0, 0.4], RightArm: [-0.8, 0, -0.3], Torso: [-0.15, -0.5, 0], rotY: 0.9 }, { t: tT + 0.05, y: 0, LeftArm: [-1.1, 0, 0.1], Torso: [0.25, 0.4, 0], rotY: 0.9 }] } } });
}
shot(B('throwL') + 0.25, { aperture: 0, wide: true, camEase: 'sin', cam: cam(L(19) - B('throwL') - 0.25, [[14, 7, -82], [-14, 10, -100]], [[12, 8, -84], [-34, 2, -102]], 56, 50),
  actors: { hero: { inBoat: [0, -0.45, 0.2], rotY: 0.6, faces: [[0, 'shocked']], keys: sitKeys({ Head: [-0.2, 0.8, 0] }) }, nib: { inBoat: [0, -0.45, 2.55], rotY: 0.9, faces: [[0, 'fierce']], keys: [{ t: 0, y: 0, LeftArm: [-1.0, 0, 0.1], Torso: [0.2, 0.3, 0] }, { t: 1.2, y: 0, LeftArm: [-0.4, 0, 0.2], Head: [0, 0.3, 0] }] } } });
// it turns and swallows the lantern in one bite, then sinks
shot(L(19), { aperture: 0, wide: true, lookAt: 'fish', lookK: 0.3, camEase: 'sin', cam: cam(B('bite') - 0.9 - L(19), [[-10, 18, -70], [-18, 0, -108]], [[-16, 16, -72], [-26, 0, -106]], 52, 52), actors: { hero: heroRow(0, [[0, 'scared']]), nib: { inBoat: [0, -0.45, 2.55], rotY: 1.2, faces: [[0, 'scared']], keys: [{ t: 0, y: 0, Head: [0.1, 0.4, 0], LeftArm: [-0.6, 0, 0.4] }] } } });
shot(B('bite') - 0.9, { aperture: 0, shakeCam: 0.6, cam: cam(1.4, [[-27, 3.2, -88], [-38, 1.2, -102]], [[-27.5, 2.6, -89], [-38, 1.0, -102]], 50, 54), actors: {} });
shot(B('bite') + 0.5, { aperture: 0, wide: true, camEase: 'sin', cam: cam(L(20) - B('bite') - 0.5, [[2, 4.5, -86], [-30, 0, -102]], [[3, 6, -84], [-34, -1, -102]], 46, 46),
  actors: { hero: { inBoat: [0, -0.45, 0.2], rotY: 0.9, faces: [[0, 'shocked']], keys: sitKeys({ Head: [0.1, 0.4, 0], LeftArm: [-0.4, 0, 0.3] }) }, nib: { inBoat: [0, -0.45, 2.55], rotY: 1.2, faces: [[0, 'shocked']], keys: sitKeys({ Head: [0.1, 0.4, 0], LeftArm: [-0.5, 0, 0.5], RightArm: [-0.5, 0, -0.5] }) } } });

// ================= 11. ROWING TO THE FAR SHORE =================
shot(L(20), { aperture: 0.001, focus: 'hero', camBoat: true, cam: cam(L(21) - L(20), [[1.6, 3.4, -3.8], [0, 2.8, 0.2]], [[1.2, 3.2, -3.2], [0, 2.8, 0.2]], 48, 44), shakeCam: 0.15,
  actors: { hero: heroRow(1.6, [[0, 'fierce']]), nib: { inBoat: [0, -0.45, 2.55], rotY: 0, faces: [[0, 'determined']], keys: sitKeys({ Torso: [0.2, 0, 0], LeftArm: [-1.0, 0, 0.3], RightArm: [-1.0, 0, -0.3] }) } } });

// ================= 12. THE BARON IS WAITING =================
shot(L(21), { aperture: 0, wide: true, camEase: 'sin', cam: cam(B('twenty') - L(21), [[4, 6, -330], [0, 4, -380]], [[3, 7, -340], [0, 6, -384]], 44, 36),
  actors: { hero: { inBoat: [0, -0.45, 0.2], rotY: 0.2, faces: [[0, 'scared']], keys: sitKeys({ Head: [0, 0.6, 0] }) }, nib: { inBoat: [0, -0.45, 2.55], rotY: 0, faces: [[0, 'scared']], keys: sitKeys() },
    baron: baronS([[0, 'baron']], [{ t: 0, Head: [0.05, 0, 0], LeftArm: [-0.1, 0, 0.15], RightArm: [-0.1, 0, -0.15] }, { t: 1.6, Head: [-0.05, 0.1, 0], LeftArm: [-0.1, 0, 0.3], RightArm: [-0.1, 0, -0.3] }]) } });
shot(B('twenty'), { aperture: 0, wide: true, camEase: 'sin', cam: cam(L(22) - B('twenty'), [[36, 34, -346], [0, 8, -405]], [[48, 42, -350], [0, 6, -410]], 52, 56), actors: { ...army(), baron: baronS([[0, 'baron']]), golem4: grabber([{ t: 0, Head: [0.1, 0, 0] }]),
  hero: { pos: HS, ground: true, rotY: PI, ...MOOD.scared }, nib: { pos: NS, ground: true, rotY: PI, ...MOOD.scared, idx: 1 } } });
shot(L(22), { aperture: 0.001, focus: 'baron', cam: cam(L(23) - L(22), [[2.6, 5.0, SHORE.z + 9], [0, 4.7, SHORE.z]], [[1.9, 4.9, SHORE.z + 7.2], [0, 4.8, SHORE.z]], 38, 34),
  actors: { baron: baronS([[0, 'baron'], [1.2, 'baronGrin']], [{ t: 0, Head: [0.05, 0, 0], LeftArm: [-0.2, 0, 0.1], RightArm: [-0.2, 0, -0.1] }, { t: 1.0, LeftArm: [-1.0, 0, 0.8], RightArm: [-1.0, 0, -0.8], Head: [-0.05, 0, 0] }, { t: 2.4, LeftArm: [-0.6, 0, 1.0], RightArm: [-0.6, 0, -1.0], Head: [0.05, 0.1, 0] }]), ...army() } });

// ================= 13. NIB IS TAKEN =================
{ const gT = B('grab') - L(23), lT = B('lift') - L(23);
  shot(L(23), { aperture: 0, focus: 'nib', cam: cam(lT, [[10, 5, -352], [-5, 5, -366]], [[9, 5.5, -353], [-5, 6, -366]], 50, 50), shakeCam: 0.4,
    actors: { golem4: grabber([{ t: 0, Head: [0.25, 0, 0], RightArm: [-0.2, 0, -0.1] }, { t: gT, RightArm: [-1.2, 0, 0.2], Torso: [0.35, 0, 0], Head: [0.4, 0, 0] }], { path: { p: [GG[0] + 1.5, 0, GG[2] + 0.4], from: 0, to: gT, e: 'out' } }),
      nib: { pos: NS, ground: true, rotY: -1.6, ...MOOD.scared, idx: 1 }, hero: { pos: HS, ground: true, rotY: -1.2, ...MOOD.scared } } });
  { const nibS = S[S.length - 1].actors; nibS.nibB = null; }
  // after the grab: Nib dangles from the golem's fist as it lifts him up
  shot(B('lift'), { aperture: 0, wide: true, camEase: 'sin', cam: cam(L(24) - B('lift'), [[6, 2.2, -350], [-6, 10, -368]], [[5, 2.4, -351], [-7, 16, -368]], 54, 56), shakeCam: 0.3,
    actors: { golem4: grabber([{ t: 0, RightArm: [-1.2, 0, 0.2], Torso: [0.35, 0, 0], Head: [0.4, 0, 0] }, { t: 1.3, RightArm: [-2.9, 0, 0.1], Torso: [-0.05, 0, 0], Head: [-0.3, 0, 0] }], { pos: [GG[0] + 1.5, 0, GG[2] + 0.4] }),
      nib: holdNib(), hero: { pos: HS, ground: true, rotY: -1.0, ...MOOD.lookup }, baron: baronS([[0, 'baronGrin']]) } }); }
const golemHold = (extra = {}) => grabber([{ t: 0, RightArm: [-2.9, 0, 0.1], Torso: [-0.05, 0, 0], Head: [-0.2, 0, 0] }], { pos: [GG[0] + 1.5, 0, GG[2] + 0.4], ...extra });

// ================= 14. THE TRADE =================
shot(L(24), { aperture: 0.0008, focus: 'baron', cam: cam(B('take') - L(24), [[-3.4, 5.6, SHORE.z + 10], [0, 4.6, SHORE.z]], [[-3.0, 5.4, SHORE.z + 8.6], [0, 4.5, SHORE.z]], 42, 38),
  actors: { baron: baronS([[0, 'baronGrin']], [{ t: 0, RightArm: [-0.3, 0, -0.1] }, { t: 0.6, RightArm: [-1.5, 0, 0.1], LeftArm: [-0.1, 0, 0.15], Head: [0.1, 0, 0] }]), golem4: golemHold(), nib: holdNib(), ...army() } });
shot(B('take'), { aperture: 0.0012, focus: 'hero', cam: cam(B('shaking') - B('take'), [[HS[0] - 3.2, 4.4, HS[2] - 5.4], [HS[0], 3.4, HS[2]]], [[HS[0] - 3.0, 4.2, HS[2] - 4.8], [HS[0], 3.2, HS[2]]], 44, 40),
  actors: { hero: heroS([[0, 'worried']], [{ t: 0, RightArm: [-0.4, 0, 0.6], LeftArm: [-0.2, 0, 0.1], Head: [0.4, 0.3, 0], Torso: [0.15, 0, 0] }, { t: 0.55, RightArm: [-0.6, 0, 0.7], Head: [0.45, 0.35, 0] }, { t: 0.9, ...HOLD }]), ...{} }, ...eggHand, egg: null });
{ const S0 = S[S.length - 1]; S0.egg = undefined; }
shot(B('shaking'), { aperture: 0.002, focus: 'egg', ...eggHand, camRel: 'egg', cam: cam(L(26) - B('shaking'), [[3.22, 3.22, -8.28], [0, -0.2, 0]], [[2.76, 2.76, -6.90], [0, -0.2, 0]], 40, 36),
  actors: { hero: heroS([[0, 'scared']], [{ t: 0, ...HOLD }], { extra(t, p) { p.RightArm[0] += Math.sin(t * 38) * 0.03; p.LeftArm[0] += Math.cos(t * 41) * 0.03; } }) } });

// ================= 15. IT CRACKS =================
shot(L(26), { aperture: 0.0026, focus: 'egg', ...eggHand, camRel: 'egg', camEase: 'sin', cam: cam(L(27) - L(26), [[1.15, 1.38, -5.98], [0, 0, 0]], [[0.69, 0.69, -4.37], [0, 0, 0]], 36, 30), bloom: 0.45,
  actors: { hero: heroS([[0, 'scared'], [B('crack') - L(26), 'shocked']], [{ t: 0, ...HOLD }], { extra(t, p) { p.RightArm[0] += Math.sin(t * 38) * 0.02; } }) } });
shot(L(27), { aperture: 0.001, focus: 'baron', camEase: 'sin', cam: cam(L(28) - L(27), [[1.2, 5.0, SHORE.z + 7.6], [0, 4.8, SHORE.z]], [[0.8, 4.9, SHORE.z + 6.0], [0, 4.85, SHORE.z]], 34, 30),
  actors: { baron: baronS([[0, 'baronGrin'], [B('scared') - L(27), 'baronScared']], [{ t: 0, RightArm: [-1.5, 0, 0.1], Head: [0.1, 0, 0] }, { t: B('scared') - L(27), RightArm: [-0.6, 0, -0.2], Head: [0.05, 0, 0] }, { t: B('scared') - L(27) + 0.8, RightArm: [-0.4, 0, -0.3], LeftArm: [-0.4, 0, 0.3], Head: [-0.05, 0, 0], Torso: [-0.1, 0, 0] }]) } });
shot(L(28), { aperture: 0, focus: 'baron', cam: cam(L(29) - L(28), [[5, 5.5, SHORE.z + 15], [0, 4.4, SHORE.z]], [[4.6, 5.4, SHORE.z + 14], [0, 4.4, SHORE.z - 1]], 40, 40),
  actors: { baron: baronS([[0, 'baronScared']], [{ t: 0, RightArm: [-1.2, 0, -0.2], LeftArm: [-0.4, 0, 0.3], Torso: [-0.1, 0, 0] }, { t: 1.0, RightArm: [-1.5, 0, -0.1], LeftArm: [-0.5, 0, 0.4], Torso: [-0.15, 0, 0] }], { path: { p: [SHORE.x, 0, SHORE.z - 2.2], from: 0.2, to: 1.5 } }),
    hero: heroS([[0, 'shocked']], [{ t: 0, ...HOLD }]), golem4: golemHold(), nib: holdNib(), ...army() }, ...eggHand });
// the claw
shot(L(29), { aperture: 0.003, focus: 'egg', ...eggHand, bloom: 0.45, camEase: 'sin', camRel: 'egg', cam: cam(B('claw') - L(29), [[0.46, 0.92, -5.52], [0, 0, 0]], [[0.34, 0.57, -4.14], [0, 0, 0]], 32, 28),
  actors: { hero: heroS([[0, 'shocked']], [{ t: 0, ...HOLD }]) } });
shot(B('claw'), { aperture: 0.0024, focus: 'egg', ...eggHand, bloom: 0.45, camEase: 'sin', camRel: 'egg', cam: cam(L(30) - B('claw'), [[-2.76, 1.15, -5.06], [0, 0, 0]], [[-2.07, 0.80, -4.14], [0, 0, 0]], 34, 30),
  actors: { hero: heroS([[0, 'shocked']], [{ t: 0, ...HOLD }]) } });

// ================= 16. THE LIGHT =================
shot(L(30), { aperture: 0, wide: true, camEase: 'sin', cam: cam(B('froze') - L(30), [[14, 7, -352], [0, 8, -388]], [[16, 9, -350], [0, 9, -390]], 54, 56), shakeCam: 0.3,
  actors: { hero: heroS([[0, 'shocked']], [{ t: 0, ...HOLD }]), baron: baronS([[0, 'baronScared']], [{ t: 0, RightArm: [-2.0, 0, 0.5], LeftArm: [-2.0, 0, -0.5], Head: [0.35, 0, 0], Torso: [0.1, 0, 0] }], undefined), golem4: golemHold({ extra: (t, p) => { const c = Math.min(1, t / 0.35); p.LeftArm = [-2.0 * c, 0, -0.55 * c]; p.Head = [0.35 * c, 0, 0]; } }), nib: holdNib(), ...army('cover') }, ...eggHand });
{ const S0 = S[S.length - 1]; S0.actors.baron.pos = [SHORE.x, 0, SHORE.z - 2.2]; }
shot(B('froze'), { aperture: 0, wide: true, camEase: 'sin', cam: cam(L(31) - B('froze'), [[-30, 20, -360], [0, 10, -400]], [[-34, 24, -364], [0, 10, -402]], 50, 50),
  actors: { hero: heroS([[0, 'shocked']], [{ t: 0, ...HOLD }]), baron: baronS([[0, 'baronScared']], [{ t: 0, RightArm: [-2.0, 0, 0.5], LeftArm: [-2.0, 0, -0.5], Head: [0.35, 0, 0], Torso: [0.1, 0, 0] }]), golem4: golemHold({ extra: (t, p) => { p.LeftArm = [-2.0, 0, -0.55]; p.Head = [0.35, 0, 0]; } }), nib: holdNib([[0, 'shocked']]), ...army('cover') }, ...eggHand });
{ const S0 = S[S.length - 1]; S0.actors.baron.pos = [SHORE.x, 0, SHORE.z - 2.2]; for (const [k, d] of Object.entries(S0.actors)) if (k.startsWith('golem') && k !== 'golem4') { const ex = d.extra; d.extra = (t, p) => ex(t + 2, p); } }

// ================= 17. THE TOWER =================
shot(L(31), { aperture: 0.001, focus: 'hero', ...eggHand, cam: cam(B('tower') - L(31), [[HS[0] - 2.5, 5, HS[2] - 6], [HS[0], 4.4, HS[2]]], [[HS[0] - 2.2, 5.1, HS[2] - 5.2], [HS[0], 4.4, HS[2]]], 40, 38),
  actors: { hero: heroS([[0, 'shocked'], [0.9, 'worried']], [{ t: 0, ...HOLD }, { t: 0.9, ...HOLD, Head: [0.1, 2.4, 0], Torso: [0, 0.4, 0] }]) } });
{ const look = [TOWER.x, 120, TOWER.z], from = [HS[0] + 1.2, 6.2, HS[2] - 3.5];
  const dir = look.map((x, i) => x - from[i]), n = Math.hypot(...dir), aim = (k) => add(from, dir.map(x => x / n * k));
  shot(B('tower'), { aperture: 0.0004, focus: 'hero', far: 4000, fogNear: 400, fogFar: 2600, ...eggHand, camEase: 'sin', cam: cam(L(32) - B('tower'), [from, look], [aim(-2.2).map((x, i) => x + (i === 1 ? 0.4 : 0)), look], 26, 20),
    actors: { hero: heroS([[0, 'worried']], [{ t: 0, ...HOLD, Head: [0.0, 2.6, 0], Torso: [0, 0.5, 0] }], { rotY: 0.2 }) } });
  shot(L(32), { aperture: 0, far: 4000, fogNear: 500, fogFar: 3000, skyPulse: 1, towerGlow: 1.2, camEase: 'sin', cam: cam(B('sync') + 1.0 - L(32), [aim(240), [TOWER.x, 110, TOWER.z]], [aim(330), [TOWER.x, 110, TOWER.z]], 34, 30), actors: {} });
  shot(B('sync') + 1.0, { aperture: 0.0028, focus: 'egg', ...eggHand, bloom: 0.45, camRel: 'egg', cam: cam(L(33) - B('sync') - 1.0, [[-1.15, 0.92, -5.52], [0, 0, 0]], [[-0.92, 0.69, -4.60], [0, 0, 0]], 36, 32),
    actors: { hero: heroS([[0, 'shocked']], [{ t: 0, ...HOLD }]) } });
  shot(L(33), { aperture: 0.0028, focus: 'egg', ...eggHand, bloom: 0.25, camRel: 'egg', cam: cam(L(34) - L(33), [[-1.4, 0.8, -6.2], [0, 0, 0]], [[-1.2, 0.6, -5.4], [0, 0, 0]], 36, 34),
    actors: { hero: heroS([[0, 'shocked']], [{ t: 0, ...HOLD }]) } });
  shot(L(34), { aperture: 0, far: 4000, fogNear: 500, fogFar: 3000, skyPulse: 1, towerGlow: 1.3, cam: cam(L(35) - L(34), [aim(420), [TOWER.x, 120, TOWER.z]], [aim(440), [TOWER.x, 120, TOWER.z]], 22, 21), actors: {} });
  // they all had a heartbeat: pull back from the hero holding the egg, the tower beating far away
  shot(L(35), { aperture: 0, wide: true, far: 4000, fogNear: 400, fogFar: 2600, skyPulse: 1, ...eggHand, camEase: 'sin', cam: cam(DURATION - L(35), [[HS[0] + 2, 4.2, HS[2] - 7], [TOWER.x * 0.1, 8, HS[2] + 60]], [[HS[0] + 6, 14, HS[2] - 26], [TOWER.x * 0.3, 30, HS[2] + 200]], 44, 50),
    actors: { hero: heroS([[0, 'worried']], [{ t: 0, ...HOLD, Head: [0, 2.6, 0], Torso: [0, 0.5, 0] }], { rotY: 0.2 }), golem4: golemHold({ extra: (t, p) => { p.LeftArm = [-2.0, 0, -0.55]; p.Head = [0.35, 0, 0]; } }), nib: holdNib([[0, 'shocked']]),
      baron: baronS([[0, 'baronScared']], [{ t: 0, RightArm: [-1.5, 0, -0.1], LeftArm: [-0.5, 0, 0.4], Torso: [-0.15, 0, 0] }]), ...army('cover') } });
  { const S0 = S[S.length - 1]; S0.actors.baron.pos = [SHORE.x, 0, SHORE.z - 2.2]; for (const [k, d] of Object.entries(S0.actors)) if (k.startsWith('golem') && k !== 'golem4') { const ex = d.extra; d.extra = (t, p) => ex(t + 9, p); } }
}

// ---------------- finish ----------------
S.forEach((s, i) => { s.to = i + 1 < S.length ? S[i + 1].from : DURATION + 1; for (const d of Object.values(s.actors)) { if (!d) continue; d.faces = d.faces || [[0, 'neutral']]; d.keys = d.keys || [{ t: 0 }]; d.pos = d.pos || [0, 0, 0]; } });
S.forEach(s => { for (const k of Object.keys(s.actors)) if (!s.actors[k]) delete s.actors[k]; });
export const SHOTS = S;
