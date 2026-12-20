// "The Domes, part 3: The Edge of the World". Shots are tied to narration lines (LINES) and beats (BEATS) from timeline.js.
// Bone angles [x, y, z]: x < 0 swings a limb forward; LeftArm z > 0 / RightArm z < 0 raise arms sideways;
// Head x < 0 lifts the chin. Root offsets y (up), z (forward), x (side), rotY (turn).
// Times inside `keys`, `faces` and `cam` are seconds from the start of the shot.
import { DURATION, LINES, BEATS, CAPTIONS } from './timeline.js';
export { DURATION, CAPTIONS, BEATS, LINES };

const L = i => LINES[i].from, E = i => LINES[i].to, B = k => BEATS[k];
const PI = Math.PI;

export const WORLD = {
  town: { pos: [0, 0, 0], rotY: 0, dome: [0, 0, -8], r: 60 },
  cityB: { pos: [-130, 0, -330], rotY: 0.3, dome: [-130, 0, -338], r: 60 },
  cityC: { pos: [170, 0, -430], rotY: -0.3, dome: [170, 0, -438], r: 60 },
  townD: { pos: [-80, 0, 360], rotY: 0, dome: [-80, 0, 352], r: 60 },
  townE: { pos: [120, 0, 640], rotY: 0, dome: [120, 0, 632], r: 60 },
  palace: { pos: [60, 0, 1420], rotY: PI, scale: 2.4, dome: [60, 0, 1420], r: 175 },
  wall: { pos: [30, 0, 840], w: 700, h: 440 },
  hall: [3000, 0, 3000],
  platform: [-62, 26, -250],
  cart: [3, 0, 46],
  room: [-3000, 0, 3000],
  hill: [150, 0, -150],
  storm: { x: 60, far: 5600, mid: 4700, near: 4300, stop: 3890, w: 5600, h: 2800 },
  gold: { c: [60, 0, 1420], r: 2400 },
};
export const ROADS = [[0, 55, -10, 330], [-10, 330, 25, 620], [25, 620, 40, 840], [40, 840, 55, 1100], [55, 1100, 60, 1250],
  [-10, 330, -60, 412], [25, 620, 105, 690], [0, -70, -110, -268]];
export const FOCUS = [[5, 70, 60], [-15, 380, 70], [70, 660, 80], [40, 815, 50], [50, 995, 45], [60, 1225, 40], [-6, 210, 40], [150, -150, 45]];

const H = (x, y, z) => [WORLD.hall[0] + x, WORLD.hall[1] + y, WORLD.hall[2] + z];
const EMP_ROT = Math.atan2(-130 - -62, -338 - -250);
const idle = { Head: [0, 0, 0], LeftArm: [0, 0, 0.06], RightArm: [0, 0, -0.06] };
const sitting = { LeftLeg: [-1.45, 0, 0.05], RightLeg: [-1.45, 0, -0.05], LeftArm: [-0.6, 0, 0.25], RightArm: [-0.6, 0, -0.25], y: -0.67 };
const masked = [[0, 'evil']];

// crowd helper: n people in rows around a centre, all facing rotY, posed by mood
const MOOD = {
  sad: { faces: [[0, 'sad']], keys: [{ t: 0, Head: [0.25, 0, 0], LeftArm: [0, 0, 0.04], RightArm: [0, 0, -0.04] }] },
  cry: { faces: [[0, 'crying']], keys: [{ t: 0, Head: [0.35, 0, 0], LeftArm: [-2.2, 0, -0.35], RightArm: [-2.2, 0, 0.35], Torso: [0.12, 0, 0] }] },
  cheer: { faces: [[0, 'cheer']], keys: [{ t: 0, Head: [-0.25, 0, 0], LeftArm: [-0.3, 0, 2.5], RightArm: [-0.3, 0, -2.5] }],
    extra(t, p, i) { p.y += Math.abs(Math.sin(t * 7 + i * 1.7)) * 0.5; p.LeftArm[2] += Math.sin(t * 9 + i) * 0.3; p.RightArm[2] -= Math.sin(t * 9 + i) * 0.3; } },
  lift: { faces: [[0, 'cheer']], keys: [{ t: 0, Head: [-0.4, 0, 0], LeftArm: [-2.9, 0, 0.2], RightArm: [-2.9, 0, -0.2] }],
    extra(t, p, i) { p.y += Math.sin(t * 5 + i) * 0.08; } },
  amazed: { faces: [[0, 'starry']], keys: [{ t: 0, Head: [-0.1, 0, 0], LeftArm: [-0.8, 0, 0.3], RightArm: [-0.8, 0, -0.3] }] },
  shocked: { faces: [[0, 'shocked']], keys: [{ t: 0, Head: [-0.45, 0, 0], LeftArm: [-0.3, 0, 2.2], RightArm: [-0.3, 0, -2.2] }] },
  scared: { faces: [[0, 'scared']], keys: [{ t: 0, Head: [-0.3, 0, 0], LeftArm: [-1.2, 0, 0.5], RightArm: [-1.2, 0, -0.5], Torso: [-0.08, 0, 0] }],
    extra(t, p, i) { p.Head[1] += Math.sin(t * 2 + i) * 0.15; } },
  angry: { faces: [[0, 'fierce']], keys: [{ t: 0, Head: [-0.1, 0, 0], LeftArm: [-0.4, 0, 0.3], RightArm: [-2.5, 0, -0.25] }],
    extra(t, p, i) { p.RightArm[0] += Math.sin(t * 8 + i * 1.3) * 0.25; p.y += Math.abs(Math.sin(t * 4 + i)) * 0.1; } },
  throw: { faces: [[0, 'fierce']], keys: [{ t: 0, Head: [-0.1, 0, 0], LeftArm: [-0.6, 0, 0.3], RightArm: [-1.2, 0, -0.1] }],
    extra(t, p, i) { const ph = ((t + i * 0.37) % 1.4) / 1.4; p.RightArm[0] = ph < 0.6 ? -1.2 - 1.9 * (ph / 0.6) : -3.1 + 2.6 * Math.min(1, (ph - 0.6) / 0.15); p.Torso[0] += ph > 0.6 && ph < 0.85 ? 0.15 : 0; } },
};
function crowd(center, rotY, mood, n = 8, spacing = 3.2, start = 0) {
  const out = {};
  for (let i = 0; i < n; i++) {
    const row = Math.floor(i / 4), col = i % 4;
    const lx = (col - 1.5) * spacing + (row % 2) * spacing * 0.5, lz = -row * 3.2;
    const c = Math.cos(rotY), s = Math.sin(rotY);
    out['crowd' + (start + i)] = { pos: [center[0] + lx * c + lz * s, center[1], center[2] - lx * s + lz * c], rotY: rotY + (((i * 37) % 7) - 3) * 0.06, ...MOOD[mood], idx: i };
  }
  return out;
}

const S = [];
const shot = (from, def) => S.push({ from, ...def });
const R = (x, y, z) => [WORLD.room[0] + x, WORLD.room[1] + y, WORLD.room[2] + z];
const HL = WORLD.hill;
const KNEEL = { Torso: [0.12, 0, 0], LeftLeg: [-1.4, 0, 0.1], RightLeg: [0.3, 0, -0.05], y: -0.85 };
const EK = H(0, 0, -31.7);                          // the Emperor kneels inside the last dome, facing the doors
const press = { LeftArm: [-1.55, 0, 0.12] };       // his hand flat on the glass
const empK = (faces, keys) => ({ emperor: { pos: EK, rotY: 0, scale: 1.35, faces, keys: keys.map(k => ({ ...KNEEL, ...press, ...k })) } });
const HP = H(0.3, 0, -28.4);                        // where the hero stands at the glass
const ON_HILL = { pos: [HL[0], 0, HL[2] + 4], rotY: 0, ground: true };
const HIT = L(27) + 0.95;
export const T = { HIT };

// people fleeing down the road toward the camera
function runners(cx, cz, n, seed = 0, speed = 4.6) {
  const out = {};
  for (let i = 0; i < n; i++) {
    const side = i % 2 ? 1 : -1, lane = 2.2 + ((i * 7 + seed) % 5) * 1.5;
    out['crowd' + i] = { pos: [cx + side * lane, 0, cz + 4 + ((i * 11 + seed * 3) % 9) * 2.6], rotY: PI + side * 0.06, ground: true, idx: i,
      walk: { speed, until: 9 }, faces: [[0, i % 3 ? 'scared' : 'shocked']],
      keys: [{ t: 0, Torso: [0.18, 0, 0], Head: [i % 4 ? -0.1 : 0.1, i % 2 ? 0.5 : -0.3, 0] }],
      extra(t, p, k) { p.LeftLeg[0] *= 1.6; p.RightLeg[0] *= 1.6; p.LeftArm[0] *= 1.4; p.RightArm[0] *= 1.4; } };
  }
  return out;
}

// ---------------- 1. THE DARKNESS ----------------
shot(0, { aperture: 0, cam: [{ t: 0, rel: 'hero', pos: [-1.6, 4.2, -6.5], look: [0, 9, 12], fov: 54 }, { t: 3.6, rel: 'hero', pos: [-1.8, 4.0, -7.5], look: [0, 12, 12], fov: 56 }],
  actors: { hero: { ...ON_HILL, faces: [[0, 'happy']], keys: [{ t: 0, Head: [-0.35, 0, 0] }, { t: 1.6, e: 'io', Head: [-0.6, 0, 0], LeftArm: [-0.2, 0, 0.5], RightArm: [-0.2, 0, -0.5] }] } } });
shot(L(2) - 0.1, { storm: true, aperture: 0, cam: [{ t: 0, pos: [140, 40, -170], look: [60, 300, 5000], fov: 50 }, { t: 2.6, pos: [138, 42, -160], look: [60, 330, 5000], fov: 46 }], actors: {} });
shot(B('dark'), { storm: true, aperture: 0, shake: [{ t: 0.05, dur: 0.9, amp: 0.4 }], cam: [{ t: 0, pos: [330, 40, 1000], look: [260, 800, 4800], fov: 60 }, { t: 5.2, pos: [330, 36, 980], look: [260, 900, 4800], fov: 64 }], actors: {} });
shot(L(4) - 0.1, { storm: true, grey: [0.6, 3.6], aperture: 0, cam: [{ t: 0, pos: [300, 110, 880], look: [220, 600, 4600], fov: 58 }, { t: 4.8, pos: [298, 105, 930], look: [220, 600, 4600], fov: 56 }], actors: {} });
shot(L(5) - 0.1, { storm: true, aperture: 0, cam: [{ t: 0, pos: [-40, 110, -240], look: [40, 40, 1300], fov: 50 }, { t: 2.9, pos: [-36, 104, -215], look: [40, 40, 1300], fov: 48 }], actors: {} });

// ---------------- 2. MOM ----------------
const MOMR = R(-1.5, 0, -1.2), HERR = R(1.5, 0, -1.0);
shot(L(6) - 0.1, { room: true, glowBoost: 1.3, cam: [{ t: 0, pos: R(0.2, 5.6, 7.4), look: R(0, 4.0, -1.1), fov: 40 }, { t: 3.2, pos: R(0.1, 5.4, 6.4), look: R(0, 4.0, -1.1), fov: 40 }],
  actors: { mom: { pos: MOMR, rotY: 1.1, faces: [[0, 'scared'], [1.4, 'determined']], keys: [{ t: 0, LeftArm: [-0.4, 0, 0.1] }, { t: 0.6, e: 'out', LeftArm: [-1.5, 0, -0.35], Head: [0.15, 0, 0] }, { t: 3, LeftArm: [-1.45, 0, -0.35], Head: [0, 0, 0] }] },
    hero: { pos: HERR, rotY: -1.1, faces: [[0, 'worried'], [0.9, 'shocked']], keys: [{ t: 0, RightArm: [-0.9, 0, -0.1] }, { t: 0.8, RightArm: [-1.3, 0, 0.3] }, { t: 3, RightArm: [-1.3, 0, 0.3], Head: [0.1, 0, 0] }] } } });
shot(L(6) + 3.0, { room: true, cam: [{ t: 0, pos: R(-0.4, 4.7, 5.0), look: R(-1.5, 4.2, -1.2), fov: 34 }, { t: 3.4, pos: R(-0.5, 4.7, 4.5), look: R(-1.5, 4.2, -1.2), fov: 34 }],
  actors: { mom: { pos: MOMR, rotY: 0.75, faces: [[0, 'determined'], [2.4, 'worried']], keys: [{ t: 0, LeftArm: [-1.2, 0, -0.2] }, { t: 2.4, LeftArm: [-1.2, 0, -0.2], Head: [0.1, 0, 0.06] }] } } });
shot(L(7) - 0.1, { room: true, cam: [{ t: 0, pos: R(0.3, 4.8, 4.6), look: R(1.5, 4.3, -1.0), fov: 36 }, { t: 2.4, pos: R(0.4, 4.8, 4.2), look: R(1.5, 4.3, -1.0), fov: 36 }],
  actors: { hero: { pos: HERR, rotY: -0.7, faces: [[0, 'worried'], [1.3, 'determined']], keys: [{ t: 0, Head: [0.2, 0, 0] }, { t: 1.3, Head: [-0.05, 0, 0] }] } } });
shot(L(7) + 2.25, { storm: true, cam: [{ t: 0, relLive: 'hero', pos: [-1.6, 4.8, -9], look: [0, 4, 30], fov: 46 }, { t: 2.6, relLive: 'hero', pos: [-1.4, 4.6, -8], look: [0, 6, 30], fov: 46 }],
  actors: { hero: { pos: [44, 0, 900], rotY: 0.05, ground: true, walk: { speed: 2.4, until: 9 }, faces: [[0, 'determined']], keys: [{ t: 0, Torso: [0.1, 0, 0] }] } } });

// ---------------- 3. THE CROWD ----------------
const HR = [48, 0, 968];
shot(L(8) - 0.1, { storm: true, throng: true, cam: [{ t: 0, relLive: 'hero', pos: [-1.8, 5.2, -9], look: [0, 4.6, 26], fov: 48 }, { t: 3.6, relLive: 'hero', pos: [-1.6, 5.0, -8.4], look: [0, 4.8, 26], fov: 48 }],
  actors: { hero: { pos: HR, rotY: 0, ground: true, walk: { speed: 1.1, until: 9 }, faces: [[0, 'determined']], keys: [{ t: 0, Torso: [0.22, 0, 0], LeftArm: [-0.6, 0, 0.5], RightArm: [-0.6, 0, -0.5] }] }, ...runners(HR[0], HR[2] + 14, 16, 0) } });
shot(L(9) - 0.1, { storm: true, throng: true, aperture: 0, cam: [{ t: 0, pos: [92, 38, 930], look: [50, 4, 1060], fov: 44 }, { t: 2.8, pos: [90, 36, 940], look: [50, 4, 1070], fov: 44 }],
  actors: { hero: { pos: [48, 0, 972], rotY: 0, ground: true, walk: { speed: 1.1, until: 9 }, faces: [[0, 'determined']], keys: [{ t: 0, Torso: [0.22, 0, 0] }] }, ...runners(48, 990, 16, 2, 4) } });
shot(L(10) - 0.1, { storm: true, throng: true, glowBoost: 0.6, cam: [{ t: 0, relLive: 'hero', pos: [0.8, 4.9, 6.4], look: [0, 4.2, 0], fov: 40 }, { t: 3.2, relLive: 'hero', pos: [0.7, 4.8, 5.9], look: [0, 4.2, 0], fov: 40 }],
  actors: { hero: { pos: [48, 0, 976], rotY: 0, ground: true, walk: { speed: 0.9, until: 9 }, faces: [[0, 'fierce']], keys: [{ t: 0, Torso: [0.3, 0, 0], Head: [-0.15, 0, 0], LeftArm: [-0.5, 0, 0.7], RightArm: [-0.5, 0, -0.7] }],
    extra(t, p) { p.Torso[0] += Math.sin(t * 5) * 0.05; } }, ...runners(48, 960, 16, 5, 4.4) } });
shot(L(10) + 3.0, { storm: true, throng: true, aperture: 0, cam: [{ t: 0, pos: [20, 12, 990], look: [900, 700, 4400], fov: 56 }, { t: 3.6, pos: [20, 12.5, 996], look: [900, 740, 4400], fov: 54 }],
  actors: runners(48, 1000, 16, 7, 4.6) });

// ---------------- 4. THE GATE ----------------
const GZ = 1236.5, GX = [53.5, 57.8, 62.2, 66.5];
const guards = (raise = null, lower = null, aside = null) => Object.fromEntries(GX.map((x, i) => {
  const up = { RightArm: [-1.45, 0, -0.1] }, down = { RightArm: [-0.25, 0, -0.1] }, side = i < 2 ? 1 : -1;
  const keys = [{ t: 0, ...(raise === null ? up : down) }];
  if (raise !== null) keys.push({ t: raise + i * 0.12, ...down }, { t: raise + 0.35 + i * 0.12, e: 'back', ...up });
  if (lower !== null) keys.push({ t: lower + i * 0.45, ...up }, { t: lower + 0.5 + i * 0.45, e: 'io', ...down, Head: [0.15, 0, 0] });
  if (aside !== null) keys.push({ t: aside, ...down, Head: [0.15, 0, 0] }, { t: aside + 0.9, e: 'io', ...down, x: -side * 2.6, rotY: side * 0.5 });
  return ['guard' + i, { pos: [x, 0, GZ], rotY: PI, ground: true, faces: [[0, 'neutral'], ...(lower !== null ? [[lower + 0.4 + i * 0.45, 'calm']] : [])], keys }];
}));
shot(L(11) - 0.1, { gloom: true, cam: [{ t: 0, pos: [61.6, 5.6, 1206], look: [60, 4.6, 1238], fov: 44 }, { t: 2.8, pos: [61.4, 5.5, 1209], look: [60, 4.6, 1238], fov: 44 }],
  actors: { hero: { pos: [60, 0, 1214], rotY: 0, ground: true, walk: { speed: 2.2, until: 2.4 }, faces: [[0, 'determined']], keys: [{ t: 0, ...idle }] }, ...guards(1.1) } });
shot(L(11) + 2.6, { gloom: true, cam: [{ t: 0, pos: [59.6, 5.5, 1225], look: [58.5, 4.6, GZ], fov: 40 }, { t: 2.6, pos: [59.4, 5.4, 1226.5], look: [58.5, 4.6, GZ], fov: 40 }],
  actors: guards() });
const HG = [60, 0, 1226];
shot(L(12) - 0.1, { gloom: true, glowBoost: 1.0, cam: [{ t: 0, pos: [60.7, 5.0, 1233], look: [60, 4.6, HG[2]], fov: 40 }, { t: 4.2, pos: [60.6, 5.2, 1232], look: [60, 5.4, HG[2]], fov: 42 }],
  glowRamp: [1.5, 2.4, 1, 2.6],
  actors: { hero: { pos: HG, rotY: 0, ground: true, faces: [[0, 'determined'], [1.6, 'calm']], keys: [{ t: 0, ...idle }, { t: 1.2, RightArm: [-0.5, 0, -0.1] }, { t: 2.3, e: 'io', RightArm: [-2.75, 0, -0.15], Head: [-0.15, 0, 0] }] } } });
shot(L(13) - 0.1, { gloom: true, glowRamp: [0, 0, 2.6, 2.6], cam: [{ t: 0, pos: [63.6, 6.9, 1240.5], look: [60, 4.6, 1224], fov: 46 }, { t: 2.5, pos: [63.3, 6.8, 1239.8], look: [60, 4.8, 1224], fov: 44 }],
  actors: { hero: { pos: HG, rotY: 0, ground: true, faces: [[0, 'calm']], keys: [{ t: 0, RightArm: [-2.75, 0, -0.15], Head: [-0.15, 0, 0] }] }, ...guards() } });
shot(L(14) - 0.1, { gloom: true, glowRamp: [0, 0, 2.6, 2.6], cam: [{ t: 0, pos: [61.8, 5.8, 1212], look: [60, 4.8, 1245], fov: 46 }, { t: 4.0, pos: [61.4, 5.6, 1216], look: [60, 5.2, 1245], fov: 46 }],
  actors: { hero: { pos: [60, 0, 1222], rotY: 0, ground: true, walk: { speed: 1.6, until: 99, from: B('gate') - L(14) + 0.3 }, faces: [[0, 'calm']], keys: [{ t: 0, RightArm: [-2.75, 0, -0.15] }, { t: 2.6, RightArm: [-2.75, 0, -0.15] }, { t: 3.4, e: 'io', ...idle }] },
    ...guards(null, 0.2, B('gate') - L(14) - 0.6) } });

// ---------------- 5. THE THRONE HALL ----------------
shot(L(15) - 0.1, { hall: true, dim: true, cam: [{ t: 0, pos: H(3.5, 8, -6), look: H(0, 4.5, -36), fov: 46 }, { t: 3.6, pos: H(3, 7.5, -10), look: H(0, 4.5, -36), fov: 44 }],
  actors: { hero: { pos: H(0, 0, -12), rotY: PI, walk: { speed: 1.4, until: 9 }, faces: [[0, 'worried']], keys: [{ t: 0, ...idle }] }, ...empK([[0, 'sad']], [{ t: 0 }]) } });
shot(L(16) - 0.1, { hall: true, dim: true, cam: [{ t: 0, pos: H(-7.8, 5.6, -24.2), look: H(0, 3.6, -31), fov: 44 }, { t: 4.6, pos: H(-7.2, 5.4, -25.0), look: H(0, 3.6, -31), fov: 42 }],
  actors: empK([[0, 'sad']], [{ t: 0, Head: [0.25, 0, 0] }, { t: 2.5, Head: [0.3, 0, 0.08] }]) });
shot(L(17) - 0.1, { hall: true, dim: true, cam: [{ t: 0, pos: H(0.6, 5.0, -25.6), look: H(0, 4.5, -31.7), fov: 38 }, { t: 1.4, pos: H(0.55, 5.0, -26.0), look: H(0, 4.5, -31.7), fov: 38 }],
  actors: empK([[0, 'sad']], [{ t: 0, Head: [0.2, 0, 0] }, { t: 0.5, e: 'io', Head: [-0.15, 0, 0] }]) });
shot(L(18) - 0.1, { hall: true, dim: true, cam: [{ t: 0, pos: H(3.4, 5.4, -35.5), look: H(0.3, 4.2, -25), fov: 42 }, { t: 2.9, pos: H(3.2, 5.2, -35.0), look: H(0.3, 4.2, -25), fov: 42 }],
  actors: { hero: { pos: H(0.3, 0, -23.4), rotY: PI, walk: { speed: 1.4, until: 2.6 }, faces: [[0, 'worried']], keys: [{ t: 0, ...idle }] }, ...empK([[0, 'sad']], [{ t: 0, Head: [0.1, 0, 0] }]) } });
shot(L(19) - 0.1, { hall: true, dim: true, flicker: true, cam: [{ t: 0, pos: H(-0.7, 5.0, -25.8), look: H(0, 4.5, -31.7), fov: 36 }, { t: 2.4, pos: H(-0.6, 5.0, -26.3), look: H(0, 4.5, -31.7), fov: 36 }],
  actors: empK([[0, 'sad']], [{ t: 0, Head: [0.1, 0, 0.1] }, { t: 1.6, Head: [-0.05, 0, 0] }]) });
shot(L(20) - 0.1, { hall: true, dim: true, cam: [{ t: 0, pos: H(2.4, 5.0, -31.4), look: H(0.3, 4.3, -28.4), fov: 42 }, { t: 1.9, pos: H(2.5, 5.0, -31.6), look: H(0.3, 4.3, -28.4), fov: 42 }],
  actors: { hero: { pos: HP, rotY: PI, faces: [[0, 'determined']], keys: [{ t: 0, ...idle }, { t: 0.5, Head: [0.1, 0, 0] }] } } });

// ---------------- 6. TOGETHER ----------------
const TT = B('touch') - L(21) + 0.1;
const heroPress = { RightArm: [-1.62, 0, 0.08] };
shot(L(21) - 0.1, { hall: true, dim: true, cam: [{ t: 0, pos: H(-10.5, 6.0, -23.5), look: H(0, 4.2, -30), fov: 50 }, { t: 2.0, pos: H(-10.0, 5.8, -24.2), look: H(0, 4.2, -30), fov: 48 }],
  actors: { hero: { pos: HP, rotY: PI, faces: [[0, 'determined']], keys: [{ t: 0, ...idle }, { t: TT - 0.5, RightArm: [-0.9, 0, 0] }, { t: TT, e: 'out', ...heroPress }] }, ...empK([[0, 'sad'], [TT + 0.3, 'shocked']], [{ t: 0 }]) } });
shot(L(22) - 0.1, { hall: true, dim: true, cam: [{ t: 0, pos: H(-5.0, 5.0, -26.6), look: H(0, 4.0, -30), fov: 42 }, { t: 3.4, pos: H(-4.6, 4.9, -27.2), look: H(0, 4.0, -30), fov: 40 }],
  actors: { hero: { pos: HP, rotY: PI, faces: [[0, 'fierce']], keys: [{ t: 0, ...heroPress }] }, ...empK([[0, 'shocked'], [B('gold') - L(22), 'happy']], [{ t: 0, Head: [-0.1, 0, 0] }]) } });
shot(L(23) - 0.1, { hall: true, cam: [{ t: 0, pos: H(5, 12, -5), look: H(0, 6, -32), fov: 58 }, { t: 3.0, pos: H(6, 15, -1), look: H(0, 8, -32), fov: 64 }],
  actors: { hero: { pos: HP, rotY: PI, faces: [[0, 'starry']], keys: [{ t: 0, ...heroPress }, { t: 1.5, ...heroPress, Head: [-0.4, 0, 0] }] }, ...empK([[0, 'starry']], [{ t: 0 }, { t: 1.5, Head: [-0.4, 0, 0] }]) } });

// the dome grows out over the kingdom
shot(L(24) - 0.1, { gold: true, storm: true, aperture: 0, cam: [{ t: 0, pos: [300, 170, 1100], look: [60, 40, 1420], fov: 50 }, { t: 1.0, pos: [310, 180, 1080], look: [60, 40, 1420], fov: 54 }], actors: {} });
shot(L(24) + 0.85, { gold: true, storm: true, aperture: 0, cam: [{ t: 0, pos: [40, 60, -120], look: [10, 10, 60], fov: 54 }, { t: 0.9, pos: [40, 64, -126], look: [10, 14, 60], fov: 56 }], actors: {} });
shot(L(24) + 1.7, { gold: true, storm: true, aperture: 0, cam: [{ t: 0, pos: [220, 60, -420], look: [150, 20, -150], fov: 52 }, { t: 1.4, pos: [226, 70, -440], look: [150, 30, -150], fov: 54 }], actors: {} });
shot(L(25) - 0.1, { gold: true, farFog: true, storm: true, aperture: 0, cam: [{ t: 0, pos: [-2600, 2300, -2400], look: [60, 300, 1420], fov: 48 }, { t: 2.2, pos: [-2700, 2500, -2600], look: [60, 300, 1420], fov: 50 }], actors: {} });
shot(L(26) - 0.1, { gold: true, storm: true, aperture: 0, cam: [{ t: 0, pos: [-60, 150, 250], look: [20, 20, -300], fov: 52 }, { t: 2.4, pos: [-50, 160, 270], look: [20, 20, -300], fov: 52 }], actors: {} });
shot(L(26) + 2.3, { gold: true, goldPulse: 0.35, farFog: true, storm: true, aperture: 0, cam: [{ t: 0, pos: [60, 2300, -3000], look: [60, 700, 3000], fov: 62 }, { t: 2.4, pos: [60, 2250, -2800], look: [60, 700, 3000], fov: 62 }], actors: {} });
shot(L(27) - 0.1, { gold: true, goldPulse: 0.35, farFog: true, storm: true, aperture: 0, shake: [{ t: HIT - L(27) + 0.1, dur: 1.4, amp: 25 }], cam: [{ t: 0, pos: [60, 1600, -1300], look: [60, 800, 3800], fov: 58 }, { t: 2.8, pos: [60, 1580, -1150], look: [60, 800, 3800], fov: 58 }], actors: {} });

// ---------------- 7. AFTER ----------------
const EST = H(-1.4, 0, -31.2), HST = H(1.2, 0, -28.6);
shot(L(28) - 0.6, { hall: true, warm: true, cam: [{ t: 0, pos: H(-0.8, 5.0, -25.0), look: H(0, 4.4, -31.7), fov: 40 }, { t: 3.2, pos: H(-0.7, 5.0, -25.6), look: H(0, 4.4, -31.7), fov: 40 }],
  actors: empK([[0, 'happy']], [{ t: 0, LeftArm: [-0.4, 0, 0.1] }, { t: 1.5, LeftArm: [-0.3, 0, 0.1], Head: [-0.1, 0, 0] }]) });
shot(L(29) - 0.1, { hall: true, warm: true, cam: [{ t: 0, pos: H(0.8, 6.4, -18.5), look: H(-0.1, 4.8, -30), fov: 42 }, { t: 4.2, pos: H(0.6, 6.2, -19.5), look: H(-0.1, 4.8, -30), fov: 42 }],
  actors: { emperor: { pos: EST, rotY: 0.6, scale: 1.35, faces: [[0, 'calm']], keys: [{ t: 0, Head: [0.15, 0, 0] }, { t: 2.0, Head: [0.05, -0.1, 0], LeftArm: [-0.4, 0, 0.2] }] },
    hero: { pos: HST, rotY: -2.4, faces: [[0, 'curious']], keys: [{ t: 0, ...idle, Head: [-0.2, 0, 0] }] } } });
shot(L(30) - 0.1, { hall: true, warm: true, cam: [{ t: 0, pos: H(0.6, 6.4, -23.4), look: H(-1.4, 5.7, -31.2), fov: 40 }, { t: 2.3, pos: H(0.5, 6.4, -24.0), look: H(-1.4, 5.7, -31.2), fov: 40 }],
  actors: { emperor: { pos: EST, rotY: 0.6, scale: 1.35, faces: [[0, 'happy']], keys: [{ t: 0, Head: [0.05, 0, 0] }, { t: 0.8, RightArm: [-1.2, 0, -0.4], Head: [0.1, 0, 0.05] }] } } });
shot(L(31) - 0.1, { hall: true, warm: true, cam: [{ t: 0, pos: H(1.4, 6.5, -27), look: H(0, 4.5, -4), fov: 44 }, { t: 3.6, pos: H(1.2, 6.3, -25), look: H(0, 4.5, -10), fov: 44 }],
  actors: { mom: { pos: H(0, 0, -6), rotY: PI, walk: { speed: 2.4, until: 3.4 }, faces: [[0, 'worried'], [2.2, 'happy']], keys: [{ t: 0, Head: [-0.15, 0.2, 0] }, { t: 1.5, Head: [-0.2, -0.2, 0] }, { t: 2.6, Head: [0, 0, 0] }] },
    hero: { pos: HST, rotY: 0.2, faces: [[0, 'happy']], keys: [{ t: 0, ...idle }] } } });
shot(L(32) - 0.1, { hall: true, warm: true, aperture: 0.0006, cam: [{ t: 0, pos: H(0.4, 6.6, -11.0), look: H(-0.5, 5.0, -28.8), fov: 50 }, { t: 2.6, pos: H(0.1, 6.4, -13.0), look: H(-0.5, 5.0, -28.8), fov: 48 }],
  actors: { emperor: { pos: H(-2.9, 0, -29.0), rotY: 0.2, scale: 1.35, faces: [[0, 'happy']], keys: [{ t: 0, RightArm: [-0.3, 0, -0.9] }] },
    hero: { pos: H(0, 0, -28.4), rotY: 0, faces: [[0, 'happy']], keys: [{ t: 0, LeftArm: [-0.2, 0, 0.9], RightArm: [-0.2, 0, -0.9] }] },
    mom: { pos: H(2.6, 0, -28.8), rotY: -0.15, faces: [[0, 'happy']], keys: [{ t: 0, LeftArm: [-0.3, 0, 0.9] }] } } });

// ---------------- 8. MORNING ----------------
shot(L(33) - 0.1, { morning: true, cart: { from: [3, 1.4, 66], speed: 5 }, cam: [{ t: 0, pos: [8.5, 4.8, 42], look: [2, 3.4, 60], fov: 44 }, { t: 2.2, pos: [8.2, 4.8, 43], look: [2, 3.4, 54], fov: 44 }],
  actors: { baker: { pos: [-1.2, 0, 50], rotY: PI * 0.8, ground: true, ...MOOD.cheer } } });
shot(L(33) + 2.1, { morning: true, posterFall: true, cam: [{ t: 0, pos: [11.4, 5.4, -4.6], look: [13.2, 5.0, -9.5], fov: 36 }, { t: 1.6, pos: [11.8, 5.4, -5.4], look: [13.2, 4.6, -9.5], fov: 36 }], actors: {} });
shot(L(34) - 0.1, { morning: true, cam: [{ t: 0, pos: [3.5, 6.2, -4.5], look: [0, 4.6, 15], fov: 46 }, { t: 2.0, pos: [3.0, 6.0, -3.0], look: [0, 4.6, 15], fov: 46 }],
  actors: { ...crowd([0, 0, 15], PI, 'cheer', 12, 3.2), baker: { pos: [-6.5, 0, 10.5], rotY: PI * 0.92, ...MOOD.cheer } } });
shot(L(35) - 0.1, { morning: true, glowRamp: [0, 0, 1.6, 1.6], cam: [{ t: 0, relLive: 'hero', pos: [1.2, 5.0, 7.0], look: [0, 4.0, 0], fov: 40 }, { t: 1.8, relLive: 'hero', pos: [1.1, 4.9, 6.4], look: [0, 4.0, 0], fov: 40 }],
  actors: { hero: { pos: [0, 0, 6], rotY: PI, faces: [[0, 'happy']], keys: [{ t: 0, RightArm: [-1.3, 0, 0.35], Head: [0.3, 0.2, 0] }] } } });
shot(L(36) - 0.1, { morning: true, cam: [{ t: 0, pos: [1.0, 5.4, -1.0], look: [0.3, 4.4, 9], fov: 44 }, { t: 1.8, pos: [0.9, 5.3, 0.0], look: [0.3, 4.4, 9], fov: 44 }],
  actors: { hero: { pos: [0, 0, 6], rotY: PI, faces: [[0, 'cocky']], keys: [{ t: 0, ...idle }] }, ...crowd([0, 0, 14], PI, 'lift', 8, 3.2) } });
shot(L(37) - 0.3, { morning: true, gold: true, aperture: 0, glowRamp: [0, 1.0, 1.4, 3.2], cam: [{ t: 0, rel: 'hero', pos: [2.0, 3.6, -9.0], look: [0, 7.5, 6], fov: 54 }, { t: 4.5, rel: 'hero', pos: [2.8, 3.2, -13.0], look: [0, 24, 12], fov: 60 }],
  actors: { hero: { ...ON_HILL, faces: [[0, 'happy']], keys: [{ t: 0, ...idle, Head: [-0.3, 0, 0] }, { t: 0.7, e: 'io', RightArm: [-3.0, 0, -0.1], LeftArm: [-0.1, 0, 0.3], Head: [-0.45, 0, 0] }] } } });

for (let i = 0; i < S.length; i++) S[i].to = i + 1 < S.length ? S[i + 1].from : DURATION + 0.01;
// Adam narrator re-voice: lines are faster now, so squeeze each shot's camera moves, poses and faces to fit
// its new length (shot lengths of the original Kokoro cut). Shots holding a story beat keep beat-synced timing.
const OLD_DUR = [3.792,2.478,5.537,5.033,3.427,3.1,3.63,2.35,2.785,3.738,2.817,3.1,3.625,2.7,2.785,4.603,2.626,3.993,3.637,5.114,1.463,2.909,2.73,2.209,2.101,3.597,2.53,0.95,0.85,1.055,2.298,2.4,2.32,2.194,3.44,4.342,2.271,3.858,2.541,2.2,1.573,2.07,1.845,1.732,4.722];
const BEAT_T = Object.values(BEATS);
S.forEach((s, i) => {
  if (BEAT_T.some(b => b >= s.from - 0.01 && b < s.to)) return;
  const f = Math.min(1, (s.to - s.from) / OLD_DUR[i]);
  if (f > 0.98) return;
  (s.cam || []).forEach(k => { k.t *= f; });
  Object.values(s.actors || {}).forEach(a => {
    (a.keys || []).forEach(k => { k.t *= f; });
    (a.faces || []).forEach(x => { x[0] *= f; });
    if (a.walk && a.walk.until) { a.walk = { ...a.walk, until: a.walk.until * f, speed: a.walk.speed / Math.max(f, 0.75) }; }
  });
});
export const SHOTS = S;
