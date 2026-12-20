// "The Domes, part 2: My Father's Kingdom". Shots are tied to narration lines (LINES) and beats (BEATS) from timeline.js.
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
  storm: { x: 150, far: -2400, near: -1600, w: 5200, h: 1700 },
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
const EMP = H(0, 1.8, -41.2);
const emp = (faces, keys, mask = false) => ({ emperor: { pos: EMP, rotY: 0, scale: 1.35, mask, faces, keys: keys.map(k => ({ ...sitting, ...k })) } });
const TOUCH = L(7) + 1.0;

// ---------------- 1. THE OFFER (throne hall) ----------------
shot(0, { hall: true, cam: [{ t: 0, pos: H(3, 7, -8), look: H(0, 5.8, -40), fov: 44 }, { t: E(1) + 0.4, pos: H(2.2, 6.6, -13), look: H(0, 6, -40), fov: 42 }],
  actors: { hero: { pos: H(0, 0, -24.5), rotY: PI, faces: [[0, 'determined']], keys: [{ t: 0, ...idle }] }, ...emp([[0, 'calm']], [{ t: 0 }]) } });
shot(L(2) - 0.1, { hall: true, cam: [{ t: 0, pos: H(1.6, 7.9, -26), look: H(0, 7.6, -41.2), fov: 28 }, { t: 3.6, pos: H(1.2, 7.8, -27.5), look: H(0, 7.6, -41.2), fov: 28 }],
  actors: emp([[0, 'calm'], [1.6, 'smug']], [{ t: 0 }, { t: 1.4, LeftArm: [-0.9, 0, 0.9], Head: [-0.05, 0.1, 0] }, { t: 3.5, LeftArm: [-0.9, 0, 1.0], Head: [-0.05, 0.1, 0] }]) });
shot(L(3) - 0.1, { hall: true, cam: [{ t: 0, pos: H(0.7, 4.7, -29.2), look: H(0, 4.2, -24.5), fov: 44 }, { t: 3.8, pos: H(0.6, 4.6, -28.6), look: H(0, 4.2, -24.5), fov: 42 }],
  actors: { hero: { pos: H(0, 0, -24.5), rotY: PI, faces: [[0, 'determined'], [1.6, 'fierce']], keys: [{ t: 0, Head: [0, 0, 0] }, { t: 0.3, Head: [0, 0.25, 0] }, { t: 0.6, Head: [0, -0.25, 0] }, { t: 0.9, Head: [0, 0.1, 0] }, { t: 1.3, Head: [-0.05, 0, 0] }] } } });
shot(L(4) - 0.1, { hall: true, cam: [{ t: 0, pos: H(2.4, 6.4, -24), look: H(0, 7, -39), fov: 40 }, { t: 3.4, pos: H(1.8, 6.8, -26), look: H(0, 7.3, -39), fov: 38 }],
  actors: emp([[0, 'calm']], [{ t: 0 }, { t: 1.0, Torso: [0.22, 0, 0], Head: [-0.15, 0, 0], RightArm: [-1.0, 0, -0.5], LeftArm: [-0.7, 0, 0.3] }, { t: 3.4, Torso: [0.25, 0, 0], Head: [-0.15, 0, 0], RightArm: [-1.1, 0, -0.4], LeftArm: [-0.7, 0, 0.3] }]) });
shot(L(5) - 0.1, { hall: true, cam: [{ t: 0, pos: H(0.6, 8.0, -27.5), look: H(0, 7.9, -40.5), fov: 30 }, { t: 2.6, pos: H(0.5, 8.0, -28.4), look: H(0, 7.9, -40.5), fov: 28 }],
  actors: emp([[0, 'calm']], [{ t: 0, Torso: [0.25, 0, 0], Head: [-0.15, 0, 0] }, { t: 1.2, Torso: [0.28, 0, 0], Head: [-0.05, 0.15, 0.08] }]) });
shot(L(6) - 0.1, { hall: true, cam: [{ t: 0, pos: H(0.6, 4.7, -29.0), look: H(0, 4.4, -24.5), fov: 34 }, { t: 2.2, pos: H(0.5, 4.6, -28.5), look: H(0, 4.4, -24.5), fov: 34 }],
  actors: { hero: { pos: H(0, 0, -24.5), rotY: PI, faces: [[0, 'cocky']], keys: [{ t: 0, Head: [0.05, 0.15, 0.08] }, { t: 1.5, Head: [0.0, -0.1, 0] }] } } });
shot(L(6) + 2.0, { hall: true, maskOn: true, cam: [{ t: 0, pos: H(0.6, 7.6, -28.0), look: H(0, 7.8, -40.5), fov: 32 }, { t: 3, pos: H(0.5, 7.7, -29.0), look: H(0, 7.8, -40.5), fov: 32 }],
  actors: emp([[0, 'calm']], [{ t: 0, Torso: [0.15, 0, 0] }, { t: 0.5, e: 'io', LeftArm: [-2.6, 0, -0.35], Torso: [0.15, 0, 0] }, { t: 1.4, e: 'io', LeftArm: [-0.9, 0, 0.5], Torso: [0.15, 0, 0] }], true) });
shot(L(7) - 0.1, { hall: true, glowBoost: 1.3, cam: [{ t: 0, pos: H(-7, 5.5, -21), look: H(0, 5, -31), fov: 46 }, { t: 2.8, pos: H(-7.5, 5.8, -20), look: H(0, 5, -31), fov: 48 }],
  actors: { hero: { pos: H(0, 0, -27.0), rotY: PI, walk: { speed: 1.6, until: 0.8 }, faces: [[0, 'fierce'], [TOUCH - L(7) + 0.2, 'shocked']],
    keys: [{ t: 0, ...idle }, { t: TOUCH - L(7) - 0.3, RightArm: [-0.8, 0, -0.05] }, { t: TOUCH - L(7) + 0.1, e: 'out', RightArm: [-1.7, 0, -0.08], Torso: [0.06, 0, 0] }, { t: 4, RightArm: [-1.68, 0, -0.08], Torso: [0.06, 0, 0] }] },
    ...emp([[0, 'evil']], [{ t: 0 }], true) } });
shot(B('quake'), { hall: true, shake: [{ t: 0.02, dur: 1.2, amp: 0.7 }], cam: [{ t: 0, pos: H(10, 14, -6), look: H(0, 6, -34), fov: 58 }, { t: 1.0, pos: H(10.5, 14.5, -5), look: H(0, 6, -34), fov: 60 }],
  actors: { hero: { pos: H(0, 0, -28.3), rotY: PI, faces: [[0, 'shocked']], keys: [{ t: 0, RightArm: [-1.6, 0, -0.1] }, { t: 0.35, e: 'out', z: -2.2, RightArm: [-0.6, 0, -0.7], LeftArm: [-0.6, 0, 0.7], Torso: [-0.25, 0, 0] }, { t: 1.2, z: -2.4, RightArm: [-0.4, 0, -0.4], LeftArm: [-0.4, 0, 0.4], Torso: [-0.1, 0, 0] }] },
    ...emp([[0, 'evil']], [{ t: 0 }], true) } });

// ---------------- 2. THE HALL SEALS ----------------
shot(L(8) - 0.1, { hall: true, cam: [{ t: 0, pos: H(0, 11, -16), look: H(0, 8, 48), fov: 60 }, { t: 3.8, pos: H(0, 11.5, -12), look: H(0, 8, 48), fov: 60 }],
  actors: { hero: { pos: H(0, 0, -22), rotY: 0, faces: [[0, 'shocked']], keys: [{ t: 0, Head: [0, 0.4, 0], rotY: 0.6 }, { t: 0.6, Head: [0, 0, 0], rotY: 0 }, { t: 2.2, Head: [-0.1, 0.5, 0] }] } } });
shot(L(9) - 0.1, { hall: true, cam: [{ t: 0, pos: H(7, 20, 20), look: H(0, 5, -28), fov: 62 }, { t: 3.6, pos: H(6, 19, 17), look: H(0, 5, -28), fov: 60 }],
  actors: { hero: { pos: H(0, 0, -20), rotY: 0, faces: [[0, 'scared']], keys: [{ t: 0, Head: [-0.3, 0, 0], LeftArm: [-0.3, 0, 0.6], RightArm: [-0.3, 0, -0.6] }, { t: 2, Head: [-0.2, 0.4, 0], LeftArm: [-0.3, 0, 0.6], RightArm: [-0.3, 0, -0.6] }] },
    ...emp([[0, 'evil']], [{ t: 0 }], true) } });
const SEAL_T = 1.3;
shot(L(10) - 0.1, { hall: true, glowBoost: 1.5, cam: [{ t: 0, pos: H(-2.5, 5.6, 4), look: H(0, 4.4, -12), fov: 46 }, { t: 4.4, pos: H(-2, 5.4, 2), look: H(0, 4.4, -12), fov: 44 }],
  actors: { hero: { pos: H(0, 0, -14.6), rotY: 0, walk: { speed: 2.6, until: 1.0 }, faces: [[0, 'determined'], [2.2, 'fierce']],
    keys: [{ t: 0, ...idle }, { t: SEAL_T - 0.3, RightArm: [-0.9, 0, -0.05] }, { t: SEAL_T, e: 'out', RightArm: [-1.7, 0, -0.08], Torso: [0.08, 0, 0] }, { t: 5, RightArm: [-1.72, 0, -0.06], LeftArm: [-0.3, 0, 0.2], Torso: [0.12, 0, 0] }] } } });
shot(B('open'), { hall: true, glowBoost: 1.5, shake: [{ t: 0.02, dur: 0.4, amp: 0.2 }], cam: [{ t: 0, pos: H(2.2, 4.4, 3), look: H(0, 4, -10), fov: 46 }, { t: 2.6, pos: H(2.6, 4.4, 5), look: H(0, 4, -8), fov: 46 }],
  actors: { hero: { pos: H(0, 0, -12.0), rotY: 0, walk: { speed: 2.6, until: 2.1 }, faces: [[0, 'fierce'], [1.6, 'cocky']], keys: [{ t: 0, RightArm: [-1.7, 0, -0.08], Torso: [0.2, 0, 0], Head: [0.1, 0, 0] }, { t: 0.6, ...idle }] } } });

// ---------------- 3. THE GUARDS ----------------
const G4 = [[54, 1216], [58, 1214], [62, 1214], [66, 1216]];
const guards = (rest, raiseAt = null) => Object.fromEntries(G4.map(([x, z], i) => ['guard' + i, { pos: [x, 0, z], rotY: 0, ground: true, faces: [[0, 'neutral']],
  keys: raiseAt === null ? [{ t: 0, RightArm: [-0.25, 0, -0.1] }] : [{ t: 0, RightArm: [-0.25, 0, -0.1] }, { t: raiseAt + i * 0.12, RightArm: [-0.25, 0, -0.1] }, { t: raiseAt + 0.35 + i * 0.12, e: 'back', RightArm: [-1.45, 0, -0.1] }] }]));
shot(L(12) - 0.1, { noP: true, cam: [{ t: 0, pos: [62.5, 5.5, 1243], look: [60, 4, 1214], fov: 46 }, { t: 4, pos: [62, 5.4, 1241], look: [60, 4, 1214], fov: 46 }],
  actors: { hero: { pos: [60, 0, 1237], rotY: PI, ground: true, walk: { speed: 1.6, until: 2.0 }, faces: [[0, 'determined']], keys: [{ t: 0, ...idle }] }, ...guards() } });
shot(L(13) - 0.1, { noP: true, cam: [{ t: 0, pos: [59.6, 5.2, 1222], look: [58, 4.8, 1214], fov: 36 }, { t: 2.9, pos: [59.4, 5.1, 1221], look: [58, 4.9, 1214], fov: 36 }],
  actors: guards(null, 1.3) });
const RUN = -PI / 2;
shot(L(14) - 0.1, { cam: [{ t: 0, relLive: 'hero', pos: [1.6, 4.4, 10], look: [0, 3.8, 0], fov: 46 }, { t: 2.6, relLive: 'hero', pos: [1.4, 4.3, 9], look: [0, 3.8, 0], fov: 46 }],
  actors: { hero: { pos: [136, 0, 651], rotY: RUN, ground: true, walk: { speed: 5.5, until: 5 }, faces: [[0, 'scared']], keys: [{ t: 0, Head: [0, 0.3, 0], Torso: [0.15, 0, 0] }, { t: 1.2, Head: [0, -0.2, 0], Torso: [0.15, 0, 0] }] },
    ...Object.fromEntries([[150, 648], [152, 654], [156, 651]].map(([x, z], i) => ['guard' + i, { pos: [x, 0, z], rotY: RUN, ground: true, walk: { speed: 5.5, until: 5 }, faces: [[0, 'neutral']], keys: [{ t: 0, RightArm: [-1.45, 0, -0.1], Torso: [0.15, 0, 0] }] }])) } });
const TRAP = [112, 652];
shot(L(15) - 0.1, { trapAt: TRAP, cam: [{ t: 0, pos: [118, 6.5, 666], look: [112, 4, 652], fov: 52 }, { t: 3.9, pos: [118.6, 6.7, 667], look: [112, 4.2, 652], fov: 54 }],
  actors: { hero: { pos: [TRAP[0], 0, TRAP[1]], rotY: PI / 2, ground: true, faces: [[0, 'determined'], [1.5, 'cocky'], [2.6, 'shocked']],
    keys: [{ t: 0, ...idle }, { t: 1.2, RightArm: [-1.0, 0, -0.1] }, { t: 1.5, e: 'out', RightArm: [-1.75, 0, -0.1] }, { t: 2.4, RightArm: [-0.4, 0, -0.2], Head: [0, 0.4, 0] }, { t: 3.2, RightArm: [-0.4, 0, -0.2], Head: [0, -0.3, 0] }] },
    ...Object.fromEntries([[124, 646], [124, 658], [127, 652]].map(([x, z], i) => ['guard' + i, { pos: [x, 0, z], rotY: -PI / 2, ground: true, faces: [[0, 'neutral']],
      keys: [{ t: 0, RightArm: [-1.45, 0, -0.1] }, { t: 2.3 + i * 0.3, RightArm: [-1.45, 0, -0.1] }, { t: 2.5 + i * 0.3, e: 'out', RightArm: [-2.2, 0, -0.1], z: 0.6 }, { t: 4, RightArm: [-1.6, 0, -0.1], z: 0.8 }] }])) } });
const CART = { from: [60, 1.4, 1238], speed: 7, rotY: PI };
shot(L(16) - 0.1, { noP: true, cart: CART, cam: [{ t: 0, pos: [70, 5, 1198], look: [60, 3.2, 1234], fov: 40 }, { t: 4.3, pos: [69.5, 5, 1199], look: [60, 3.2, 1208], fov: 40 }],
  actors: { hero: { pos: [60, 3.25, 1238], rotY: PI, slide: 7, faces: [[0, 'cocky']], keys: [{ t: 0, ...sitting, Head: [-0.1, 0.4, 0] }, { t: 1.5, ...sitting, Head: [-0.1, -0.2, 0], LeftArm: [-0.5, 0, 1.2] }, { t: 3, ...sitting, Head: [-0.05, 0, 0], LeftArm: [-0.5, 0, 0.6] }] } } });

// ---------------- 4. THE TOWN TURNS ----------------
shot(L(17) - 0.1, { cam: [{ t: 0, pos: [5, 4.2, 48], look: [0, 4, 16], fov: 44 }, { t: 3.2, pos: [4.5, 4.4, 44], look: [0, 4, 14], fov: 44 }],
  actors: { hero: { pos: [0, 0, 34], rotY: PI, ground: true, walk: { speed: 1.5, until: 6 }, faces: [[0, 'worried']], keys: [{ t: 0, Head: [0, 0.3, 0] }, { t: 1.6, Head: [0, -0.3, 0] }] } } });
shot(L(18) - 0.1, { emptyShelves: true, cam: [{ t: 0, pos: [-0.2, 4.6, 5], look: [-1.6, 4.2, -9], fov: 46 }, { t: 3.2, pos: [-0.4, 4.5, 3.8], look: [-1.6, 4.2, -9], fov: 46 }],
  actors: { baker: { pos: [-1.2, 0, -6.4], rotY: 0.1, ...MOOD.sad } } });
const MOM = [0, 0, 13.2];
const angryCrowd = (mood, withMom) => ({ ...crowd([0, 0, 15], PI, mood, 10, 3.2), ...(withMom ? { mom: { pos: MOM, rotY: PI, faces: [[0, 'sad']], keys: [{ t: 0, Head: [0.1, 0, 0], LeftArm: [-0.3, 0, 0.1], RightArm: [-0.3, 0, -0.1] }] } } : {}) });
shot(L(19) - 0.1, { cam: [{ t: 0, pos: [4, 5.8, -3.5], look: [0, 5.0, 15], fov: 44 }, { t: 3.8, pos: [3.6, 5.7, -2.5], look: [0, 5.0, 15], fov: 44 }],
  actors: { hero: { pos: [0, 0, 3], rotY: 0, faces: [[0, 'worried']], keys: [{ t: 0, ...idle }] }, ...angryCrowd('angry', false) } });
shot(L(20) - 0.1, { stones: true, cam: [{ t: 0, pos: [4.5, 5.4, -4.5], look: [0, 4.6, 11], fov: 50 }, { t: 4.6, pos: [4.0, 5.3, -3.8], look: [0, 4.6, 11], fov: 50 }],
  actors: { hero: { pos: [0, 0, 3], rotY: 0, faces: [[0, 'scared']], keys: [{ t: 0, ...idle }, { t: 0.8, e: 'out', Head: [0.35, 0, 0], LeftArm: [-2.3, 0, -0.5], RightArm: [-2.3, 0, 0.5], Torso: [0.1, 0, 0], z: -0.6 }, { t: 5, Head: [0.4, 0, 0], LeftArm: [-2.4, 0, -0.5], RightArm: [-2.3, 0, 0.5], Torso: [0.15, 0, 0], z: -1.4 }],
    extra(t, p) { if (t > 0.9) { const k = Math.abs(Math.sin(t * 9)) * 0.06; p.Torso[0] += k; } } }, ...angryCrowd('throw', true) } });
shot(L(21) - 0.1, { stones: true, cam: [{ t: 0, pos: [0.5, 5.2, 5], look: [0, 4.8, 13.2], fov: 38 }, { t: 2.9, pos: [0.4, 5.1, 7], look: [0, 4.9, 13.2], fov: 36 }],
  actors: angryCrowd('throw', true) });
shot(L(22) - 0.1, { stones: true, cam: [{ t: 0, pos: [0.35, 5.15, 9.4], look: [0, 5.0, 13.2], fov: 30 }, { t: 1.6, pos: [0.3, 5.15, 10.0], look: [0, 5.0, 13.2], fov: 30 }],
  actors: { ...angryCrowd('throw', true), mom: { pos: MOM, rotY: PI, faces: [[0, 'worried']], keys: [{ t: 0, Head: [0.05, 0, 0] }, { t: 1.2, Head: [0, 0, 0.06] }] } } });

// ---------------- 5. MOM'S TRUTH ----------------
shot(L(23) - 0.1, { room: true, cam: [{ t: 0, pos: R(-4, 5.2, 6.5), look: R(2.8, 4.2, -3.5), fov: 46 }, { t: 4.8, pos: R(-3.5, 5.2, 5.5), look: R(2.5, 4.2, -3), fov: 46 }],
  actors: { mom: { pos: R(4.4, 0, -4.4), rotY: PI, faces: [[0, 'worried']], keys: [{ t: 0, RightArm: [-0.4, 0, -0.1] }, { t: 1.4, RightArm: [-1.65, 0, -0.1] }, { t: 2.0, RightArm: [-1.65, 0, -0.1] }, { t: 2.8, e: 'io', rotY: -PI * 0.85, RightArm: [-0.2, 0, -0.1] }] },
    hero: { pos: R(-0.6, 0, -0.4), rotY: 2.24, faces: [[0, 'worried']], keys: [{ t: 0, ...idle }, { t: 2.8, ...idle, rotY: 0.6 }] } } });
shot(L(24) - 0.1, { aperture: 0, cam: [{ t: 0, pos: [-60, 110, 1000], look: [60, 30, 1420], fov: 46 }, { t: 1.8, pos: [-50, 107, 1020], look: [60, 30, 1420], fov: 46 }], actors: {} });
shot(L(25) - 0.1, { night: true, flashback: true, cam: [{ t: 0, relLive: 'mom', pos: [1.6, 4.6, 8.5], look: [0, 3.8, 0], fov: 44 }, { t: 4.8, relLive: 'mom', pos: [1.4, 4.4, 7.5], look: [0, 3.8, 0], fov: 44 }],
  actors: { mom: { pos: [60, 0, 1238], rotY: PI, ground: true, walk: { speed: 2.4, until: 6 }, bundle: true, faces: [[0, 'scared']], keys: [{ t: 0, LeftArm: [-1.3, 0, -0.35], RightArm: [-1.3, 0, 0.35], Head: [0.15, 0, 0] }, { t: 2.0, LeftArm: [-1.3, 0, -0.35], RightArm: [-1.3, 0, 0.35], Head: [0, 0.6, 0] }, { t: 2.8, LeftArm: [-1.3, 0, -0.35], RightArm: [-1.3, 0, 0.35], Head: [0.1, 0, 0] }] } } });
shot(L(26) - 0.1, { room: true, glowBoost: 1.4, cam: [{ t: 0, pos: R(-0.6, 4.9, 6.5), look: R(1.0, 3.9, -1), fov: 34 }, { t: 3, pos: R(-0.4, 4.8, 6.0), look: R(1.0, 3.9, -1), fov: 34 }],
  actors: { hero: { pos: R(1.2, 0, -1), rotY: -0.25, faces: [[0, 'worried'], [1.6, 'shocked']], keys: [{ t: 0, RightArm: [-0.3, 0, -0.1], Head: [0.1, 0, 0] }, { t: 1.0, e: 'io', RightArm: [-1.35, 0, 0.35], Head: [0.35, 0.2, 0] }, { t: 3, RightArm: [-1.4, 0, 0.35], Head: [0.35, 0.2, 0] }] } } });
shot(L(27) - 0.1, { room: true, cam: [{ t: 0, pos: R(-0.9, 5.2, 4.6), look: R(-1.8, 4.95, -1.2), fov: 34 }, { t: 3.4, pos: R(-1.0, 5.2, 4.2), look: R(-1.8, 4.95, -1.2), fov: 34 }],
  actors: { mom: { pos: R(-1.8, 0, -1.2), rotY: 0.35, faces: [[0, 'worried'], [1.6, 'scared']], keys: [{ t: 0, Head: [0.15, 0, 0], LeftArm: [-0.4, 0, 0.1], RightArm: [-0.4, 0, -0.1] }, { t: 1.5, Head: [-0.05, 0.1, 0], LeftArm: [-0.9, 0, 0.3], RightArm: [-0.9, 0, -0.3] }] } } });
shot(L(28) - 0.1, { room: true, cam: [{ t: 0, pos: R(0, 5, 9), look: R(0, 4.5, -1), fov: 40 }, { t: 3.5, pos: R(0, 4.9, 7.5), look: R(0, 4.5, -1), fov: 40 }],
  actors: { mom: { pos: R(-1.8, 0, -1.2), rotY: 0.7, faces: [[0, 'scared']], keys: [{ t: 0, LeftArm: [-1.1, 0, 0.3], RightArm: [-1.1, 0, -0.3] }, { t: 0.8, LeftArm: [-1.5, 0, -0.1], RightArm: [-1.5, 0, 0.1] }] },
    hero: { pos: R(1.4, 0, -1), rotY: -0.7, faces: [[0, 'worried'], [1.2, 'shocked']], keys: [{ t: 0, ...idle }, { t: 1.2, e: 'out', Head: [-0.15, 0, 0], z: -0.3, LeftArm: [-0.3, 0, 0.4], RightArm: [-0.3, 0, -0.4] }] } } });

// ---------------- 6. THE HILL ----------------
shot(L(29) - 0.1, { night: true, cam: [{ t: 0, relLive: 'hero', pos: [1.4, 4.6, 8], look: [0, 3.5, -20], fov: 46 }, { t: 2.8, relLive: 'hero', pos: [1.2, 4.8, 7.5], look: [0, 3.5, -20], fov: 46 }],
  actors: { hero: { pos: [HL[0], 0, HL[2] + 8], rotY: PI, ground: true, walk: { speed: 1.6, until: 2.6 }, faces: [[0, 'determined']], keys: [{ t: 0, Torso: [0.15, 0, 0], Head: [-0.1, 0, 0] }] } } });
const ON_HILL = { pos: [HL[0], 0, HL[2] + 4], rotY: PI, ground: true };
shot(L(30) - 0.1, { night: true, aperture: 0, cam: [{ t: 0, rel: 'hero', pos: [1.0, 2.4, -5.0], look: [0, 16, 10], fov: 58 }, { t: 4.4, rel: 'hero', pos: [1.1, 2.2, -5.6], look: [0, 18, 10], fov: 60 }],
  actors: { hero: { ...ON_HILL, faces: [[0, 'happy']], keys: [{ t: 0, Head: [-0.2, 0, 0] }, { t: 1.5, e: 'io', Head: [-0.65, 0, 0], LeftArm: [-0.2, 0, 0.6], RightArm: [-0.2, 0, -0.6] }] } } });
shot(L(31) - 0.1, { night: true, storm: true, aperture: 0, cam: [{ t: 0, rel: 'hero', pos: [0.9, 6.0, -6.0], look: [0, 200, 600], fov: 48 }, { t: 3.4, rel: 'hero', pos: [1.0, 6.2, -7.2], look: [0, 210, 600], fov: 48 }],
  actors: { hero: { ...ON_HILL, faces: [[0, 'worried']], keys: [{ t: 0, Head: [-0.2, 0, 0] }, { t: 1.5, Head: [0, 0, 0] }] } } });
shot(B('huge'), { night: true, storm: true, aperture: 0, shake: [{ t: 0.05, dur: 0.8, amp: 0.3 }], cam: [{ t: 0, pos: [HL[0], 32, HL[2] - 6], look: [HL[0], 420, -2400], fov: 18 }, { t: 2.0, pos: [HL[0], 32, HL[2] - 6], look: [HL[0], 430, -2400], fov: 15 }], actors: {} });
shot(L(33) - 0.1, { hall: true, weak: true, cam: [{ t: 0, pos: H(1.2, 6.2, -31), look: H(0, 6.9, -41.2), fov: 38 }, { t: 2.8, pos: H(0.9, 6.1, -32.5), look: H(0, 6.9, -41.2), fov: 36 }],
  actors: emp([[0, 'sad']], [{ t: 0, Torso: [0.25, 0, 0.05], Head: [0.15, 0, 0.1], LeftArm: [-0.3, 0, 0.1], RightArm: [-0.3, 0, -0.1] }, { t: 1.6, Torso: [0.3, 0, 0.08], Head: [0.22, 0, 0.12], LeftArm: [-0.2, 0, 0.05], RightArm: [-0.2, 0, -0.05] }]) });
shot(L(34) - 0.1, { night: true, storm: true, stormMove: true, aperture: 0, cam: [{ t: 0, pos: [100, 52, -170], look: [-60, 90, -1100], fov: 50 }, { t: 3.2, pos: [96, 53, -176], look: [-60, 95, -1100], fov: 48 }], actors: {} });
shot(L(35) - 0.1, { night: true, cam: [{ t: 0, pos: [9.4, 5.4, -3.2], look: [13.2, 5.4, -8.9], fov: 36 }, { t: 2.8, pos: [10.2, 5.4, -4.3], look: [13.2, 5.4, -8.9], fov: 36 }], actors: {} });

// ---------------- 7. THE VOICE ----------------
shot(L(36) - 0.1, { night: true, shake: [{ t: 0.1, dur: 0.3, amp: 0.05 }], cam: [{ t: 0, pos: [11.6, 5.5, -5.2], look: [13.2, 5.5, -9.5], fov: 32 }, { t: 2.3, pos: [12.4, 5.5, -6.8], look: [13.2, 5.5, -9.5], fov: 30 }], actors: {} });
shot(L(37) - 0.1, { night: true, cam: [{ t: 0, pos: [11, 5.5, -5], look: [4, 4.6, 4], fov: 44 }, { t: 2.0, pos: [10.6, 5.4, -4.4], look: [4, 4.6, 4], fov: 44 }],
  actors: { ...crowd([4, 0, 3], 2.48, 'scared', 8, 3.0), baker: { pos: [7.5, 0, 0.5], rotY: 2.48, ...MOOD.scared } } });
shot(L(38) - 0.1, { night: true, storm: true, aperture: 0, cam: [{ t: 0, rel: 'hero', pos: [1.4, 6, -12], look: [0, 150, 600], fov: 50 }, { t: 4.5, rel: 'hero', pos: [1.6, 6.5, -15], look: [0, 160, 600], fov: 52 }],
  actors: { hero: { ...ON_HILL, faces: [[0, 'fierce']], keys: [{ t: 0, Head: [0, 0.5, 0], rotY: 0.4 }, { t: 0.8, Head: [-0.05, 0, 0], rotY: 0 }, { t: 3, Head: [-0.1, 0, 0], RightArm: [-0.5, 0, -0.2] }] } } });

for (let i = 0; i < S.length; i++) S[i].to = i + 1 < S.length ? S[i + 1].from : DURATION + 0.01;
// Adam narrator re-voice: lines are faster now, so squeeze each shot's camera moves, poses and faces to fit
// its new length (shot lengths of the original Kokoro cut). Shots holding a story beat keep beat-synced timing.
const OLD_DUR = [4.314,3.77,4.094,3.446,2.828,2.1,2.458,2.767,0.8,4.138,3.941,4.735,2.732,4.249,2.95,2.567,4.038,4.322,3.248,3.19,3.883,4.877,2.877,1.421,4.849,1.726,4.721,3.017,3.371,3.531,2.402,4.47,3.552,1.923,2.602,3.144,2.709,2.347,2.047,4.874];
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
