// "Pirates, part 2: Night Creatures". Shots are tied to narration lines (LINES) and story beats (BEATS) from timeline.js.
// Coordinates are ship-local: the deck is at y = 6 (quarterdeck 11.9), the bow points to +z, +x is the starboard side.
// Bone angles [x, y, z]: x < 0 swings a limb forward; LeftArm z > 0 / RightArm z < 0 raise arms sideways;
// Head x < 0 lifts the chin. Root offsets y (up), z (forward), x (side), rotY (turn). Times in keys/faces/cam are seconds from shot start.
import { DURATION, LINES, BEATS, CAPTIONS, RETIME } from './timeline.js';
export { DURATION, CAPTIONS, BEATS, LINES };

const L = i => LINES[i].from, E = i => LINES[i].to, B = k => BEATS[k];
// x s into line i as placed for the previous narrator -> the same word in the new one (RETIME from sound.py)
const R = (i, x) => {
  const r = RETIME[i]; if (!r || x < 0) return L(i) + x;
  const [o, n] = r; if (x >= o[o.length - 1]) return L(i) + n[n.length - 1] + (x - o[o.length - 1]);
  let k = 0; while (x > o[k + 1]) k++;
  const f = o[k + 1] > o[k] ? (x - o[k]) / (o[k + 1] - o[k]) : 0; return L(i) + n[k] + f * (n[k + 1] - n[k]);
};
const PI = Math.PI;
const D = 6, QD = 11.9;      // deck, quarterdeck

const LZ = [-26, -19, -12, -5, 2, 9, 16, 23, 30, 37];
export const WORLD = { deck: D, nestY: 50, net: [7, 12.6, 29.5], oil: [9.6, D, 1.2], lanternZ: LZ, crab1Z: 21.5,
  bucket: [-2.2, 26], bucketDir: [-12, 1], sunrise: [-0.97, 0.06, 0.24], hatFloat: [15.5, -34], skull: [34, -6, 46] };

// the hull, the same shape as engine.js
function hullHalfWidth(z) {
  if (z < -40) return 11.6 + (z + 40) * 0.16;
  if (z <= 16) return 12.4 + Math.min(0.6, (z + 40) * 0.03);
  return 13 * Math.sqrt(Math.max(0, 1 - ((z - 16) / 31) ** 2));
}
const railX = z => hullHalfWidth(z) * 0.97;

// ---------------- lanterns going dark: [lantern index, time] (0-9 starboard by LZ, 10-19 port) ----------------
const SNAP = [4, 17, 6, 15, 8, 14, 5, 19];                 // eels during line 10, one by one
const DARK = [3, 7, 9, 13, 16, 18];                        // the rest of the front half during line 11
export const LANTERN_OFF = [...SNAP.map((k, j) => [k, B('snap') + j * 0.5]), ...DARK.map((k, j) => [k, B('dark') + j * 0.18])];
const lanternPos = k => { const s = k < 10 ? 1 : -1, z = LZ[k % 10]; return [s * (railX(z) - 0.05), 9.45, z, s]; };
export const EELS = [
  ...[[1, 4], [1, 20], [1, -6], [1, 12], [1, 28]].map(([s, z0], j) => { const hw = hullHalfWidth(z0);
    return { t: B('eels') + 0.3 + j * 0.55, hit: 2, speed: 15, pts: [[s * (hw + 14), -5, z0 - 12], [s * (hw + 9), -1, z0 - 6], [s * (hw + 7), 6.5, z0], [s * (hw + 9), -1, z0 + 6], [s * (hw + 12), -6, z0 + 12]] }; }),
  ...LANTERN_OFF.map(([k, tk]) => { const [x, y, z, s] = lanternPos(k), hw = railX(z);
    return { t: tk, hit: 2, speed: 24, pts: [[s * (hw + 22), -5, z - 10], [s * (hw + 9), 2.5, z - 5], [x, y, z], [s * (hw + 4), 6, z + 5], [s * (hw + 12), -6, z + 10]] }; }),
];

// ---------------- the sea serpent: tail, two coils around the stern, then the neck and head ----------------
const CO = (dy = 0, sx = 1, sy = 1) => { const P = []; for (let k = 0; k <= 20; k++) { const u = k / 20, a = -PI / 2 + u * 4 * PI, c = Math.cos(a), s = Math.sin(a);
  P.push([16.5 * sx * Math.sign(c) * Math.abs(c) ** 0.6, 3 + dy + 13.5 * sy * Math.sign(s) * Math.abs(s) ** 0.6, -19.5 - u * 11.5]); } return P; };
const TAIL = (dy = 0) => [[-26, -14 + dy, -2], [-12, -13 + dy, -14]];
const NECK_DOWN = [[0, -12, -42], [0, -12, -52], [0, -12, -60], [0, -12, -66], [0, -13, -70], [0, -14, -74], [0, -15, -78]];
const NECK_UP = [[0, -11, -42], [0, -9, -52], [0, -3, -58], [0, 6, -59.5], [0, 15.5, -55.5], [0, 19, -50.5], [0, 18, -45.5]];
const NECK_J1 = NECK_UP.map((p, i) => [p[0] + (i > 2 ? 2.5 : 0), p[1] + (i > 3 ? 1 : 0), p[2]]);
const NECK_J2 = NECK_UP.map((p, i) => [p[0] - (i > 2 ? 2.5 : 0), p[1], p[2]]);
const NECK_HIGH = [[0, -11, -42], [0, -9, -52], [0, -3, -58], [0, 7, -60], [0, 17, -57], [0, 23, -51], [0, 23.5, -46]];
const NECK_SLAM = [[0, -11, -42], [0, -9, -52], [0, -3, -58], [0, 6, -59.5], [0, 15.5, -55.5], [0, 19.5, -47], [0, 17.3, -40.3]];
const NECK_ROLL = [[0, -11, -42], [4, -9, -52], [10, -3, -58], [16, 6, -58], [20, 8, -54], [22, 4, -50], [22, -2, -46]];
const down = (P, dy) => P.map(p => [p[0], p[1] + dy, p[2]]);
const SP = (coil, neck, tail = TAIL()) => [...tail, ...coil, ...neck];
export const SERPENT = { ph: 0.7, jawIdle: true, keys: [
  { t: B('tilt') - 0.6, pts: SP(CO(-28), NECK_DOWN, TAIL(-10)), wig: 0.4 },
  { t: B('wrap') + 2.6, pts: SP(CO(0), NECK_DOWN), wig: 0.35, e: 'out' },
  { t: B('head') - 0.2, pts: SP(CO(0), NECK_DOWN), wig: 0.35 },
  { t: B('head') + 2.4, pts: SP(CO(0), NECK_UP), wig: 0.35, e: 'out' },
  { t: B('stab1'), pts: SP(CO(0), NECK_UP), wig: 0.35 },
  { t: B('stab1') + 0.35, pts: SP(CO(0.5), NECK_J1), wig: 0.6, e: 'out' },
  { t: B('stab2'), pts: SP(CO(0), NECK_UP), wig: 0.6 },
  { t: B('stab2') + 0.35, pts: SP(CO(0.5), NECK_J2), wig: 0.8, e: 'out' },
  { t: B('wheel') - 0.6, pts: SP(CO(0), NECK_HIGH), wig: 0.6 },
  { t: B('wheel'), pts: SP(CO(0), NECK_SLAM), wig: 0.2, e: 'in' },
  { t: B('wheel') + 1.4, pts: SP(CO(0), NECK_UP), wig: 0.4 },
  { t: B('roll'), pts: SP(CO(0), NECK_UP), wig: 0.4 },
  { t: B('roll') + 1.0, pts: SP(CO(-3, 1.05), NECK_ROLL), wig: 0.8, e: 'io' },
  { t: B('under') + 0.6, pts: SP(CO(-30, 1.1), down(NECK_ROLL, -12), TAIL(-12)), wig: 0.5, e: 'in' },
] };

// ---------------- helpers ----------------
const idle = { Head: [0, 0, 0], LeftArm: [0, 0, 0.06], RightArm: [0, 0, -0.06] };
const MOOD = {
  idle: { faces: [[0, 'neutral']], keys: [{ t: 0, ...idle }], extra(t, p, i) { p.Head[1] += Math.sin(t * 0.8 + i) * 0.2; } },
  look: { faces: [[0, 'worried']], keys: [{ t: 0, Head: [0.15, 0, 0], LeftArm: [-0.2, 0, 0.1], RightArm: [-0.2, 0, -0.1] }] },
  lookup: { faces: [[0, 'scared']], keys: [{ t: 0, Head: [-0.55, 0, 0], LeftArm: [-0.4, 0, 0.6], RightArm: [-0.4, 0, -0.6] }] },
  shocked: { faces: [[0, 'shocked']], keys: [{ t: 0, Head: [-0.4, 0, 0], LeftArm: [-0.3, 0, 2.0], RightArm: [-0.3, 0, -2.0] }] },
  scared: { faces: [[0, 'scared']], keys: [{ t: 0, Head: [-0.2, 0, 0], LeftArm: [-1.2, 0, 0.5], RightArm: [-1.2, 0, -0.5], Torso: [-0.08, 0, 0] }], extra(t, p, i) { p.Head[1] += Math.sin(t * 2 + i) * 0.15; } },
  duck: { faces: [[0, 'scared']], keys: [{ t: 0, Head: [-0.1, 0, 0], LeftArm: [-2.4, 0, -0.5], RightArm: [-2.4, 0, 0.5], Torso: [0.45, 0, 0], LeftLeg: [-0.8, 0, 0], RightLeg: [-0.8, 0, 0], y: -0.9 }],
    extra(t, p, i) { p.Torso[2] += Math.sin(t * 9 + i) * 0.03; } },
  sad: { faces: [[0, 'sad']], keys: [{ t: 0, Head: [0.35, 0, 0], LeftArm: [-0.1, 0, 0.05], RightArm: [-0.1, 0, -0.05], Torso: [0.08, 0, 0] }] },
  swing: { faces: [[0, 'fierce']], keys: [{ t: 0, Torso: [0.15, 0, 0], LeftArm: [-0.8, 0, 0.4] }],
    extra(t, p, i) { const ph = (t * 1.5 + i * 0.37) % 1;
      p.RightArm = [ph < 0.6 ? -0.6 - 2.4 * ease(ph / 0.6) : -3.0 + 2.6 * ease(Math.min(1, (ph - 0.6) / 0.15)), 0, -0.25]; p.Torso[0] = ph > 0.6 ? 0.3 : 0.05; } },
};
function ease(u) { return u < 0.5 ? 2 * u * u : 1 - 2 * (1 - u) * (1 - u); }
function crowd(list, mood, start = 0, extra = {}) {      // list of [x, z, rotY, mood?, y?]
  const out = {};
  list.forEach(([x, z, r, m, y], i) => { out['crowd' + (start + i)] = { pos: [x, y ?? D, z], ground: y === undefined, rotY: r, ...MOOD[m || mood], idx: i + start, ...extra }; });
  return out;
}
function kids(list, mood, extra = {}) {
  const out = {};
  list.forEach(([x, z, r, m], i) => { out['kid' + i] = { pos: [x, QD, z], rotY: r, scale: 0.62, ...MOOD[m || mood], idx: 20 + i, ...extra }; });
  return out;
}
function runners(list, start = 0) {
  const out = {};
  list.forEach(([x, z, r, sp], i) => { out['crowd' + (start + i)] = { pos: [x, D, z], ground: true, rotY: r, walk: { speed: sp, until: 99, cadence: 12, swing: 1.0 }, faces: [[0, i % 2 ? 'scared' : 'shocked']],
    keys: [{ t: 0, Torso: [0.2, 0, 0], LeftArm: [-0.4, 0, 0.6], RightArm: [-0.4, 0, -0.6] }], idx: i }; });
  return out;
}
const S = [];
const shot = (from, def) => S.push({ from, ...def });
const NEST = { pos: [0.3, 50, 3.5], rotY: 0 };
const at = (from, keysAbs) => keysAbs.map(k => ({ ...k, t: k.t - from }));
const CAP_ON = { prop: undefined };

// ================= 1. NIGHT =================
shot(0, { aperture: 0, wide: true, cam: [{ t: 0, pos: [-90, 40, -120], look: [0, 10, 30], fov: 46 }, { t: L(2), pos: [-70, 34, -95], look: [0, 10, 20], fov: 46 }],
  actors: crowd([[1.2, -6, PI, 'idle'], [-1.5, 6, 0, 'idle'], [0.5, 18, PI, 'idle']], 'idle') });
shot(L(2), { aperture: 0, wide: true, cam: [{ t: 0, pos: [30, 70, -60], look: [0, 0, 10], fov: 58 }, { t: E(2) - R(2, 0.5), pos: [36, 110, -80], look: [0, 0, 10], fov: 62 }], actors: {} });

// ================= 2. THE LANTERNS =================
const HANG = [[10.2, -25.6, PI / 2], [10.3, -21.5, PI / 2], [10.4, -18.6, PI / 2 - 0.2]];
const hangKeys = (i) => [{ t: 0, Head: [-0.2, 0, 0], RightArm: [-1.4, 0, -0.2], LeftArm: [-0.3, 0, 0.2] }, { t: 0.5 + i * 0.6, Head: [-0.25, 0, 0], RightArm: [-2.3, 0, -0.1], LeftArm: [-0.3, 0, 0.2] },
  { t: 1.0 + i * 0.6, Head: [-0.1, 0, 0], RightArm: [-1.8, 0, -0.1], LeftArm: [-0.3, 0, 0.2] }];
shot(L(3), { cam: [{ t: 0, pos: [1.0, 10.5, -14.5], look: [10, 8.6, -23], fov: 50 }, { t: 2.9, pos: [1.6, 10.3, -15.5], look: [10, 8.6, -23.5], fov: 50 }], focus: 'crowd1', deckLight: 1.4,
  actors: { ...Object.fromEntries(HANG.map(([x, z, r], i) => ['crowd' + i, { pos: [x, D, z], ground: true, rotY: r, faces: [[0, 'worried']], keys: hangKeys(i), idx: i }])),
    captain: { pos: [2.6, D, -27.5], ground: true, rotY: PI / 2 + 0.6, faces: [[0, 'determined']], keys: [{ t: 0, RightArm: [-1.6, 0, -0.5], Head: [-0.1, 0, 0] }, { t: 1.5, RightArm: [-1.7, 0, -0.9], Head: [-0.1, 0.2, 0] }] } } });
for (const [k] of HANG.entries()) S[S.length - 1].actors['crowd' + k].prop = 'lantern';
shot(R(3, 2.9), { noSword: true, cam: [{ t: 0, relLive: 'captain', pos: [1.6, 5.4, 9], look: [0, 4.4, 0], fov: 40 }, { t: 2.6, relLive: 'captain', pos: [1.4, 5.3, 8], look: [0, 4.4, 0], fov: 40 }], focus: 'captain', deckLight: 1.4,
  actors: { captain: { pos: [2.6, D, -27.5], ground: true, rotY: 0.9, faces: [[0, 'determined'], [1.2, 'calm']], keys: [{ t: 0, RightArm: [-0.4, 0, -0.1] }, { t: 0.6, RightArm: [-2.5, 0, -0.1], Head: [-0.1, 0, 0] }, { t: 2.6, RightArm: [-2.6, 0, -0.1], Head: [-0.1, 0, 0] }] },
    ...crowd([[8.4, -22, -PI / 2, 'look']], 'look', 0, { prop: 'lantern' }) } });

// ================= 3. MIDNIGHT IN THE CROW'S NEST =================
shot(L(4), { aperture: 0, cam: [{ t: 0, pos: [8, 57, 15], look: [0, 52, 2], fov: 42 }, { t: B('move') - L(4) - 0.2, pos: [7, 56, 13], look: [0, 52.5, 2], fov: 40 }],
  actors: { hero: { ...NEST, faces: [[0, 'worried'], [2.0, 'shocked']], keys: [{ t: 0, ...idle, LeftArm: [-1.2, 0, 0.4], RightArm: [-1.2, 0, -0.4], Head: [0.3, 0, 0] }, { t: 2.0, Head: [0.5, 0.2, 0], LeftArm: [-1.3, 0, 0.4], RightArm: [-1.3, 0, -0.4] }] } } });
shot(B('move') - 0.2, { aperture: 0, wide: true, cam: [{ t: 0, pos: [1, 54, 6], look: [30, 0, 60], fov: 56 }, { t: L(5) - B('move') + 0.2, pos: [1, 54, 6], look: [26, 0, 50], fov: 56 }], actors: {} });
shot(L(5), { aperture: 0, wide: true, cam: [{ t: 0, pos: [70, 120, -50], look: [0, 0, 0], fov: 56 }, { t: L(6) - L(5), pos: [55, 90, -40], look: [0, 0, 0], fov: 54 }], actors: {} });

// ================= 4. THE CRABS =================
const C0 = railX(21.5);
shot(L(6), { aperture: 0, cam: [{ t: 0, pos: [5.5, 8.6, 27.5], look: [C0, 8.6, 21.5], fov: 44 }, { t: 3.0, pos: [5.8, 8.4, 27], look: [C0 - 1, 7.8, 21.5], fov: 42 }], deckLight: 1.5,
  actors: {} });
shot(R(6, 3.0), { aperture: 0, cam: [{ t: 0, pos: [4.0, 8.0, 25.8], look: [8, 6.6, 20.5], fov: 42 }, { t: L(7) - L(6) - 3.0, pos: [4.4, 7.8, 25.2], look: [8, 6.6, 20.5], fov: 40 }], deckLight: 1.6,
  actors: crowd([[2.5, 21.5, PI / 2, 'scared']], 'scared') });
shot(L(7), { aperture: 0, wide: true, cam: [{ t: 0, pos: [32, 7, -6], look: [12, 5, 16], fov: 56 }, { t: 2.4, pos: [30, 7.5, -3], look: [12, 5, 18], fov: 56 }], greenBoost: 1.6, actors: {} });
shot(R(7, 2.4), { aperture: 0, wide: true, cam: [{ t: 0, pos: [-22, 30, -18], look: [2, 4, 12], fov: 54 }, { t: L(8) - L(7) - 2.4, pos: [-20, 27, -15], look: [2, 4, 14], fov: 54 }], deckLight: 1.4,
  actors: crowd([[-1, 8, 0, 'scared'], [1.5, 4, 0, 'scared'], [-2.2, 0, 0.3, 'shocked'], [2.4, 12, -0.4, 'scared']], 'scared') });

// ================= 5. THE FIGHT =================
const FIGHT = [[2.4, 31.5, PI * 0.85, 'broom'], [-4.8, 33.5, PI * 1.15, 'oar'], [5.6, 37.0, PI * 1.05, 'pan'], [-1, 36.5, PI * 0.95, 'broom']];
const fighters = () => Object.fromEntries(FIGHT.map(([x, z, r, pr], i) => ['crowd' + i, { pos: [x, D, z], ground: true, rotY: r, ...MOOD.swing, prop: pr, idx: i }]));
shot(L(8), { aperture: 0, cam: [{ t: 0, pos: [-6.5, 11, 22], look: [1.5, 7, 34], fov: 50 }, { t: 2.6, pos: [-6.2, 10.5, 23.5], look: [1.5, 7, 35], fov: 48 }], deckLight: 1.5,
  actors: fighters() });
const PIP_B = [0.3, D, 26.4];
const pipSwing = from => ({ pos: PIP_B, ground: true, rotY: -PI / 2, scale: 0.88, prop: 'bucket', faces: [[0, 'fierce'], [B('bucket') + 0.4 - from, 'cheer']],
  keys: at(from, [{ t: B('bucket') - 1.4, Torso: [0, 0, 0], RightArm: [-0.4, 0, -0.3] }, { t: B('bucket') - 0.35, Torso: [-0.15, 0.4, 0], RightArm: [-2.2, 0.6, -1.4], LeftArm: [-0.6, 0, 0.5] },
    { t: B('bucket'), Torso: [0.2, -0.6, 0], RightArm: [-1.3, -0.6, 0.1], LeftArm: [-0.3, 0, 0.6], e: 'in' }, { t: B('bucket') + 0.8, Torso: [0.1, -0.5, 0], RightArm: [-1.0, -0.4, 0], LeftArm: [-0.3, 0, 1.6] }]) });
shot(R(8, 2.6), { aperture: 0, cam: [{ t: 0, pos: [5.5, 10.5, 36], look: [-3.5, 7.0, 25.5], fov: 52 }, { t: L(9) - L(8) - 2.6, pos: [5.8, 11, 35.5], look: [-7.5, 8.0, 25.5], fov: 54 }], focus: 'pip', deckLight: 1.6,
  actors: { pip: pipSwing(R(8, 2.6)), ...crowd([[3.2, 22.5, -0.6, 'swing']], 'swing', 1, { prop: 'oar' }) } });

// ================= 6. THE EELS =================
shot(L(9), { aperture: 0, wide: true, cam: [{ t: 0, pos: [38, 9, 36], look: [14, 3, 6], fov: 56 }, { t: L(10) - L(9), pos: [36, 9.5, 32], look: [14, 3, 4], fov: 56 }], greenBoost: 1.3, actors: {} });
shot(L(10), { aperture: 0, cam: [{ t: 0, pos: [1.0, 10.2, 2.2], look: [12.4, 9.4, 2], fov: 48 }, { t: 1.6, pos: [1.5, 10.2, 2.2], look: [12.4, 9.5, 2], fov: 48 }], deckLight: 1.3, actors: {} });
shot(R(10, 1.6), { aperture: 0, wide: true, cam: [{ t: 0, pos: [-20, 30, -26], look: [2, 6, 14], fov: 54 }, { t: L(11) - L(10) - 1.6, pos: [-18, 28, -23], look: [2, 6, 16], fov: 54 }], deckLight: 1.2,
  actors: crowd([[0, 10, PI, 'duck'], [-2.5, 20, PI, 'scared'], [2, 26, PI, 'duck'], [-1, 2, PI, 'scared']], 'scared') });
// darkness: only the eyes and the claws
shot(L(11), { aperture: 0, cam: [{ t: 0, pos: [-1, 8, 8], look: [0, 7, 24], fov: 52 }, { t: 1.6, pos: [-1, 7.8, 9], look: [0, 7, 24], fov: 52 }], exposure: 0.9,
  actors: crowd([[-2.6, 12.5, 0.2, 'scared'], [2.3, 13.2, -0.3, 'scared']], 'scared') });
shot(R(11, 1.6), { aperture: 0, cam: [{ t: 0, pos: [3.5, 7.6, 31], look: [0, 6.6, 24], fov: 44 }, { t: L(12) - L(11) - 1.6, pos: [3.2, 7.4, 30], look: [0, 6.6, 24], fov: 44 }], exposure: 0.9, actors: {} });

// ================= 7. FIRE =================
const slide = from => ({ pos: [0.3, 50, 1.6], rotY: PI, faces: [[0, 'fierce']], keys: at(from, [{ t: B('climb') - 0.2, y: 0, LeftArm: [-2.8, 0, 0.3], RightArm: [-2.8, 0, -0.3], LeftLeg: [-0.4, 0, 0.2], RightLeg: [-0.3, 0, -0.2] },
  { t: B('climb') + 1.6, y: -44, LeftArm: [-2.8, 0, 0.3], RightArm: [-2.8, 0, -0.3], LeftLeg: [-0.4, 0, 0.2], RightLeg: [-0.3, 0, -0.2], e: 'in' }, { t: B('climb') + 1.9, y: -44, LeftArm: [-0.4, 0, 0.5], RightArm: [-0.4, 0, -0.5], Torso: [0.3, 0, 0], e: 'out' }]) });
shot(L(12), { aperture: 0, cam: [{ t: 0, pos: [-14, 36, -9], look: [0, 40, 1.6], fov: 60 }, { t: 1.9, pos: [-14, 14, -9], look: [0, 9, 1.6], fov: 60 }], camEase: 'in', exposure: 1.1,
  actors: { hero: slide(L(12)) } });
const HERO_OIL = [7.0, D, 3.4];
shot(R(12, 1.9), { cam: [{ t: 0, pos: [-1.5, 11.5, 0.2], look: [9.2, 7.0, 1.6], fov: 52 }, { t: L(13) - L(12) - 1.9, pos: [-2.0, 11.8, 0.2], look: [9.2, 8.0, 1.6], fov: 54 }], focus: 'hero', fireBoost: 1.0,
  actors: { hero: { pos: HERO_OIL, ground: true, rotY: 2.2, prop: 'lantern', walk: { from: 0, speed: 2.5, until: 0.3 }, faces: [[0, 'determined'], [B('light') - L(12) - 1.9 + 0.2, 'fierce']],
    keys: at(R(12, 1.9), [{ t: R(12, 1.9), RightArm: [-0.5, 0, -0.1] }, { t: B('light') - 0.4, RightArm: [-3.0, 0, -0.1], Torso: [-0.15, 0, 0] }, { t: B('light'), RightArm: [-1.1, 0, -0.1], Torso: [0.35, 0, 0], e: 'in' },
      { t: B('light') + 0.6, RightArm: [-0.6, 0, -0.6], LeftArm: [-1.0, 0, 0.9], Torso: [-0.1, 0, 0], z: -1.2 }]) } } });
// the lantern leaves the hand when it smashes on the barrel
S[S.length - 1].actors.hero.propUntil = B('light');
shot(L(13), { aperture: 0, cam: [{ t: 0, pos: [-2.5, 14, 0.0], look: [9, 6.4, 1.6], fov: 58 }, { t: L(14) - L(13), pos: [-3, 14.5, 0.0], look: [9, 6.4, 1.6], fov: 60 }], fireBoost: 1.0,
  actors: { hero: { pos: [6.6, D, 3.6], ground: true, rotY: 2.3, faces: [[0, 'fierce']], keys: [{ t: 0, RightArm: [-0.6, 0, -0.6], LeftArm: [-1.0, 0, 0.9], Torso: [-0.1, 0, 0] }] } } });

// ================= 8. THE SERPENT =================
shot(L(14), { aperture: 0, wide: true, lurch: true, shake: [{ t: B('tilt') - L(14), dur: 1.4, amp: 0.6 }], cam: [{ t: 0, pos: [70, 14, 10], look: [0, 6, -8], fov: 50 }, { t: L(15) - L(14), pos: [68, 13, 8], look: [0, 4, -10], fov: 50 }], fireBoost: 0.8, actors: {} });
shot(L(15), { aperture: 0, wide: true, cam: [{ t: 0, pos: [52, 34, -66], look: [0, 2, -24], fov: 52 }, { t: 2.9, pos: [48, 30, -60], look: [0, 4, -24], fov: 52 }], actors: {} });
shot(R(15, 2.9), { aperture: 0, cam: [{ t: 0, pos: [-2, 8.5, -1], look: [0, 15, -25], fov: 62 }, { t: L(16) - L(15) - 2.9, pos: [-2, 8.5, -3], look: [0, 16, -25], fov: 62 }], fireBoost: 0.8,
  actors: crowd([[-2.5, -16, PI, 'lookup'], [2.2, -18, PI + 0.2, 'lookup'], [0.5, -20.5, PI, 'shocked']], 'lookup') });
const KIDS = [[-2.8, -39.6, PI, 'duck'], [2.6, -39.4, PI, 'duck'], [0.2, -39.0, PI, 'duck']];
shot(L(16), { aperture: 0, cam: [{ t: 0, pos: [6, 15.5, -30.5], look: [0, 15, -46], fov: 52 }, { t: 2.6, pos: [6.5, 15.8, -31], look: [0, 17, -46], fov: 52 }], focus: 'kid0',
  actors: kids(KIDS, 'duck') });
shot(R(16, 2.6), { aperture: 0, cam: [{ t: 0, pos: [-7.5, 14, -33], look: [0, 15.5, -42.5], fov: 46 }, { t: L(17) - L(16) - 2.6, pos: [-7, 14.2, -33.6], look: [0, 15.5, -42.5], fov: 46 }],
  actors: kids(KIDS.map(([x, z, r]) => [x, z, r - 0.3 * Math.sign(x), 'duck']), 'duck') });

// ================= 9. CAPTAIN ROOK =================
shot(L(17), { cam: [{ t: 0, pos: [-1.2, 10.2, -27], look: [-4, 8.5, -14], fov: 50 }, { t: B('jump') - L(17) - 0.5, pos: [-1, 10.4, -27.5], look: [-3, 8.5, -16], fov: 50 }],
  actors: { hero: { pos: [-5.5, D, -19.5], ground: true, rotY: PI - 0.3, faces: [[0, 'shocked']], keys: [{ t: 0, Head: [-0.3, 0, 0], LeftArm: [-0.4, 0, 0.4], RightArm: [-0.4, 0, -0.4] }, { t: 1.0, Head: [-0.3, -0.6, 0], LeftArm: [-0.4, 0, 0.4], RightArm: [-0.4, 0, -0.4] }] },
    captain: { pos: [-2.6, D, -8], ground: true, rotY: PI, walk: { speed: 7, until: 2.0, cadence: 12, swing: 1.0 }, faces: [[0, 'fierce']], keys: [{ t: 0, RightArm: [-2.6, 0, -0.2], Torso: [0.15, 0, 0] }] } } });
const JUMP_FROM = [3.4, QD, -42.4];
const capRide = (from, extra = {}) => ({ pos: JUMP_FROM, rotY: PI, faces: [[0, 'fierce']], ride: { back: 11, from: B('jump') - from, to: B('jump') - from + 0.75, arc: 3.2 },
  keys: at(from, [{ t: B('jump') - 0.8, RightArm: [-2.8, 0, -0.2], LeftArm: [-0.8, 0, 0.6], Torso: [0.2, 0, 0] }, { t: B('jump'), RightArm: [-3.0, 0, -0.3], LeftArm: [-1.4, 0, 1.2], LeftLeg: [-1.0, 0, 0], RightLeg: [-0.2, 0, 0] },
    { t: B('jump') + 0.8, rotY: PI, RightArm: [-2.6, 0, -0.4], LeftArm: [-0.8, 0, 1.0], LeftLeg: [-1.3, 0, 0.5], RightLeg: [-1.3, 0, -0.5], Torso: [0.25, 0, 0] },
    ...(extra.keys || [])]), ...extra.def });
shot(B('jump') - 0.5, { aperture: 0, cam: [{ t: 0, pos: [17, 19, -60], look: [1, 15.5, -48], fov: 56 }, { t: L(18) - B('jump') + 0.5, pos: [17.5, 19.5, -61], look: [0.5, 16, -50], fov: 56 }],
  actors: { captain: capRide(B('jump') - 0.5) } });
const STAB = [{ t: B('stab1') - 0.45, RightArm: [-3.0, 0, -0.2], Torso: [-0.1, 0, 0] }, { t: B('stab1'), RightArm: [-1.0, 0, -0.1], Torso: [0.4, 0, 0], e: 'in' },
  { t: B('stab2') - 0.35, RightArm: [-3.0, 0, -0.2], Torso: [-0.1, 0, 0] }, { t: B('stab2'), RightArm: [-1.0, 0, -0.1], Torso: [0.45, 0, 0], e: 'in' },
  { t: B('stab2') + 0.9, RightArm: [-2.0, 0, -0.5], LeftArm: [-1.6, 0, 0.9], Torso: [0.2, 0, 0] }];
const RIDE_POSE = { LeftLeg: [-1.3, 0, 0.5], RightLeg: [-1.3, 0, -0.5] };
const capOn = (from, keysAbs, faces = [[0, 'fierce']]) => ({ pos: JUMP_FROM, rotY: PI, faces, ride: { back: 11, from: -99, to: -98 },
  keys: at(from, keysAbs.map(k => ({ rotY: PI, ...RIDE_POSE, ...k }))) });
shot(L(18), { aperture: 0, shake: [{ t: B('stab1') - L(18), dur: 0.5, amp: 0.12 }, { t: B('stab2') - L(18), dur: 0.6, amp: 0.15 }],
  cam: [{ t: 0, pos: [12, 21.5, -63], look: [0, 18.5, -54], fov: 48 }, { t: B('wheel') - 1.3 - L(18), pos: [12.5, 22, -64], look: [0, 18.5, -54], fov: 50 }], focus: 'captain',
  actors: { captain: capOn(L(18), [{ t: L(18), RightArm: [-2.6, 0, -0.4], LeftArm: [-0.8, 0, 1.0], Torso: [0.25, 0, 0] }, ...STAB]) } });
shot(B('wheel') - 1.3, { aperture: 0, wide: true, shake: [{ t: 1.3, dur: 1.0, amp: 0.5 }], cam: [{ t: 0, pos: [14, 21, -27], look: [0, 15, -41], fov: 54 }, { t: L(19) - B('wheel') + 1.3, pos: [15, 22, -26], look: [0, 15, -41], fov: 54 }],
  actors: { captain: capOn(B('wheel') - 1.3, [{ t: B('wheel') - 1.3, RightArm: [-2.0, 0, -0.5], LeftArm: [-1.6, 0, 0.9], Torso: [0.2, 0, 0] }], [[0, 'scared']]) } });

// ================= 10. THE COMPASS =================
const HERO_Q = [-3.4, QD, -41.6];
const reachKeys = [{ t: 0, Head: [-0.25, 0, 0], RightArm: [-2.3, 0, -0.1], LeftArm: [-0.4, 0, 0.3], Torso: [0.1, 0, 0] }, { t: 1.0, Head: [-0.3, 0, 0], RightArm: [-2.5, 0, -0.05], LeftArm: [-0.4, 0, 0.3], Torso: [0.2, 0, 0], z: 0.4 }];
const heroQ = (faces, keys = reachKeys, extra = {}) => ({ pos: HERO_Q, rotY: PI + 0.35, faces, keys, ...extra });
shot(L(19), { aperture: 0, cam: [{ t: 0, relLive: 'hero', pos: [2.4, 7.6, -5.5], look: [-0.5, 5.5, 10], fov: 52 }, { t: B('throw') - L(19), relLive: 'hero', pos: [2.3, 7.4, -5.0], look: [-0.5, 5.6, 10], fov: 52 }], focus: 'captain',
  actors: { hero: heroQ([[0, 'scared'], [1.0, 'determined']]), captain: capOn(L(19), [{ t: L(19), RightArm: [-2.0, 0, -0.5], LeftArm: [-0.6, 0, 0.6] }, { t: B('throw') - 0.5, LeftArm: [-2.8, 0, 0.5], RightArm: [-2.0, 0, -0.5] }]) , }, compass: { key: 'captain', arm: 'LeftArm', off: [0, -0.2, 0] } });
const throwKeys = [{ t: B('throw') - 0.5, LeftArm: [-2.8, 0, 0.5], RightArm: [-2.0, 0, -0.5] }, { t: B('throw'), LeftArm: [-1.2, 0, 0.3], RightArm: [-2.0, 0, -0.5], e: 'in' }, { t: B('throw') + 1, LeftArm: [-0.9, 0, 0.6], RightArm: [-2.2, 0, -0.5] }];
shot(B('throw') - 0.25, { aperture: 0, cam: [{ t: 0, pos: [14, 17.5, -40], look: [-1.5, 15, -48], fov: 56 }, { t: B('catch') - B('throw') + 0.6, pos: [14.5, 17.2, -40.5], look: [-1.8, 15, -47], fov: 56 }],
  actors: { hero: heroQ([[0, 'determined']], [{ t: 0, RightArm: [-2.4, 0, -0.1], LeftArm: [-0.4, 0, 0.3], Torso: [0.2, 0, 0], z: 0.4 }, { t: B('catch') - B('throw') + 0.25, RightArm: [-1.6, 0, -0.1], LeftArm: [-1.2, 0, 0.3], Torso: [0.1, 0, 0], z: 0.4 }]),
    captain: capOn(B('throw') - 0.25, throwKeys) }, compass: 'fly' });
S[S.length - 1].compassUntil = true;
shot(B('catch') + 0.35, { aperture: 0.0012, camObj: 'compass', cam: [{ t: 0, pos: [0.2, 2.8, 0.8], look: [0, 0, 0], fov: 42 }, { t: L(20) - B('catch') - 0.35, pos: [0.18, 2.5, 0.7], look: [0, 0, 0], fov: 42 }], focus: 'compass',
  actors: { hero: heroQ([[0, 'shocked']], [{ t: 0, RightArm: [-1.5, 0, -0.1], LeftArm: [-1.2, 0, 0.3], Head: [0.3, 0, 0], z: 0.4 }]) }, compass: { key: 'hero', off: [0, 0.45, 0] } });
shot(L(20), { aperture: 0, greenBoost: 1, cam: [{ t: 0, pos: [9.5, 21, -55.5], look: [0, 19.8, -55], fov: 42 }, { t: L(21) - L(20), pos: [8.8, 20.9, -55.5], look: [0, 19.8, -55], fov: 40 }], focus: 'captain',
  actors: { captain: capOn(L(20), [{ t: L(20), rotY: PI + PI / 2 - 0.3, RightArm: [-2.9, 0, -0.3], LeftArm: [-1.0, 0, 0.8], Head: [-0.15, 0, 0] }, { t: R(20, 1.5), rotY: PI + PI / 2 - 0.3, RightArm: [-2.2, 0, -0.9], LeftArm: [-1.0, 0, 0.8], Head: [-0.2, 0, 0] }], [[0, 'fierce'], [1.6, 'determined']]) } });

// ================= 11. UNDER =================
shot(L(21), { aperture: 0, wide: true, shake: [{ t: B('roll') - L(21), dur: 2.4, amp: 0.4 }], cam: [{ t: 0, pos: [46, 32, -18], look: [8, 6, -48], fov: 52 }, { t: L(22) - L(21), pos: [44, 28, -16], look: [12, 0, -48], fov: 52 }],
  actors: { captain: capOn(L(21), [{ t: L(21), RightArm: [-2.6, 0, -0.4], LeftArm: [-1.2, 0, 1.4] }], [[0, 'shocked']]),
    hero: { pos: [7, QD, -42], rotY: PI / 2 + 0.6, faces: [[0, 'shocked']], keys: [{ t: 0, RightArm: [-2.4, 0, -0.1], LeftArm: [-0.5, 0, 0.5], Torso: [0.2, 0, 0] }] } } });
shot(L(22), { aperture: 0, wide: true, exposure: 1.4, cam: [{ t: 0, pos: [44, 3, -6], look: [10, 2, -40], fov: 50 }, { t: L(23) - L(22), pos: [42, 3.2, -10], look: [10, 2, -40], fov: 50 }], actors: {}, hat: 'water' });
shot(L(23), { aperture: 0.0015, exposure: 1.6, camObj: 'hat', focus: 'hat', cam: [{ t: 0, pos: [5, 3.2, -6], look: [0, 1, 0], fov: 40 }, { t: L(24) - L(23), pos: [3.8, 2.6, -4.6], look: [0, 1, 0], fov: 38 }], actors: {}, hat: 'water' });

// ================= 12. THE HAT =================
const HOOKER = [10.6, D, -27.5];
shot(L(24), { aperture: 0, exposure: 1.3, cam: [{ t: 0, pos: [22, 3, -16], look: [13, 6, -27], fov: 54 }, { t: 1.8, pos: [21.5, 3.5, -16.5], look: [13, 8, -27], fov: 54 }],
  actors: { crowd0: { pos: HOOKER, ground: true, rotY: PI / 2 + 0.25, prop: 'hook', faces: [[0, 'sad']], keys: [{ t: 0, Torso: [0.5, 0, 0], RightArm: [-0.9, 0, -0.2], Head: [0.4, 0, 0] }, { t: 1.6, Torso: [0.2, 0, 0], RightArm: [-1.9, 0, -0.2], Head: [0.2, 0, 0] }] },
    ...crowd([[9.4, -24.5, PI / 2, 'sad'], [9.6, -30.5, PI / 2 + 0.3, 'sad']], 'sad', 1) }, hat: { key: 'crowd0', at: 'tip', wet: true } });
const SILENT = [[-2.6, -22.5, 0.25], [2.8, -22.8, -0.3], [-4.6, -19.5, 0.7], [4.6, -19.8, -0.7], [-0.6, -24.2, 0.05], [1.4, -25, -0.1], [-3.2, -25.5, 0.3]];
const pipHat = { pos: [0.6, D, -21.2], ground: true, rotY: 0, scale: 0.88, faces: [[0, 'sad']], keys: [{ t: 0, Head: [0.45, 0, 0], LeftArm: [-1.1, 0, -0.35], RightArm: [-1.1, 0, 0.35] }] };
shot(R(24, 1.8), { aperture: 0, cam: [{ t: 0, pos: [3.5, 12.5, -10.5], look: [0.5, 8, -22], fov: 52 }, { t: L(25) - L(24) - 1.8, pos: [3.2, 12.2, -11.5], look: [0.5, 8, -22], fov: 52 }], focus: 'pip',
  actors: { pip: pipHat, ...crowd(SILENT.map(([x, z, r]) => [x, z, r, 'sad']), 'sad') }, hat: { key: 'pip', at: 'hands', off: [0, -0.9, 0.3], wet: true } });
shot(L(25), { aperture: 0.0014, cam: [{ t: 0, relLive: 'pip', pos: [0.5, 3.6, 3.6], look: [0, 2.4, 0], fov: 38 }, { t: L(26) - L(25), relLive: 'pip', pos: [0.45, 3.5, 3.3], look: [0, 2.4, 0], fov: 38 }], focus: 'pip',
  actors: { pip: { ...pipHat, extra(t, p) { const s = Math.sin(t * 38) * 0.05 + Math.sin(t * 23) * 0.03; p.LeftArm[0] += s; p.RightArm[0] -= s; p.LeftArm[2] += s; } } }, hat: { key: 'pip', at: 'hands', off: [0, -0.9, 0.3], wet: true } });

// ================= 13. THE VOICE =================
shot(L(26), { aperture: 0, wide: true, cam: [{ t: 0, pos: [-60, 70, -90], look: [10, 0, 0], fov: 56 }, { t: B('face') - R(26, 0.4), pos: [-50, 90, -80], look: [14, 0, 0], fov: 58 }], actors: {} });
shot(B('face') + 0.4, { aperture: 0, cam: [{ t: 0, pos: [2, 18, -24], look: [36, 0, -2], fov: 56 }, { t: L(27) - B('face') - 0.4, pos: [2, 19, -25], look: [36, 0, -2], fov: 56 }],
  actors: crowd([[9.8, -18, PI / 2, 'shocked'], [10.0, -21, PI / 2 - 0.2, 'scared'], [9.8, -24, PI / 2, 'scared']], 'scared') });
shot(L(27), { aperture: 0, cam: [{ t: 0, pos: [14, 82, -40], look: [30, 0, -6], fov: 50 }, { t: E(27) - R(27, 0.5), pos: [16, 76, -38], look: [30, 0, -6], fov: 50 }], actors: {} });
const CREW = [[-2.4, -16.5, PI / 2], [-0.4, -17.4, PI / 2], [1.8, -16.2, PI / 2], [3.6, -18.0, PI / 2], [-1.6, -19.6, PI / 2], [0.8, -20.2, PI / 2], [2.8, -21.0, PI / 2], [-3.4, -21.5, PI / 2]];
shot(E(27) + 0.5, { aperture: 0, greenBoost: 1.3, cam: [{ t: 0, pos: [-1, 12, -6], look: [1.5, 8.5, -19], fov: 48 }, { t: L(29) - E(27) - 0.5, pos: [-1.2, 11.8, -7], look: [1.5, 8.5, -19], fov: 48 }],
  actors: { ...crowd(CREW.map(([x, z, r], i) => [x, z, r, i % 2 ? 'scared' : 'shocked']), 'scared'), pip: { ...pipHat, pos: [0.4, D, -15], rotY: PI / 2, faces: [[0, 'scared']] } }, hat: { key: 'pip', at: 'hands', off: [0, -0.9, 0.3], wet: true } });

// ================= 14. THE CREW TURNS =================
const HERO_M = [0.2, D, -8.2];
const turnCrew = from => Object.fromEntries(CREW.map(([x, z, r], i) => ['crowd' + i, { pos: [x, D, z], ground: true, rotY: r, idx: i, faces: [[0, 'scared'], [B('turn') - from + 0.6, 'worried']],
  keys: at(from, [{ t: B('turn') + i * 0.08, rotY: 0, Head: [0.1, 0, 0], LeftArm: [-0.2, 0, 0.1], RightArm: [-0.2, 0, -0.1] }, { t: B('turn') + 0.7 + i * 0.08, rotY: Math.atan2(HERO_M[0] - x, HERO_M[2] - z) - PI / 2, Head: [0.05, 0, 0], LeftArm: [-0.2, 0, 0.1], RightArm: [-0.2, 0, -0.1] }]) }]));
shot(L(29), { aperture: 0, cam: [{ t: 0, relLive: 'hero', pos: [2.4, 7.6, -6], look: [0, 4, 9], fov: 48 }, { t: L(30) - L(29), relLive: 'hero', pos: [2.2, 7.4, -5.5], look: [0, 4, 9], fov: 48 }], focus: 'crowd1',
  actors: { hero: { pos: HERO_M, ground: true, rotY: PI, faces: [[0, 'worried']], keys: [{ t: 0, ...idle }] }, ...turnCrew(L(29)),
    pip: { ...pipHat, pos: [0.4, D, -15], rotY: 0, faces: [[0, 'sad']] } }, hat: { key: 'pip', at: 'hands', off: [0, -0.9, 0.3], wet: true } });
shot(R(29, 1.0), { aperture: 0, cam: [{ t: 0, relLive: 'hero', pos: [0.3, 4.7, 4.6], look: [0, 4.7, 0], fov: 38 }, { t: L(30) - L(29) - 1.0, relLive: 'hero', pos: [0.3, 4.7, 4.2], look: [0, 4.7, 0], fov: 38 }], focus: 'hero',
  actors: { hero: { pos: HERO_M, ground: true, rotY: PI, faces: [[0, 'worried']], keys: [{ t: 0, ...idle, Head: [0.1, 0, 0] }] } } });
const pipGive = from => ({ pos: [0.4, D, -15], ground: true, rotY: 0, scale: 0.88, walk: { from: L(30) - from + 0.1, speed: 2.4, until: B('give') - from - 0.6, cadence: 6 }, faces: [[0, 'sad'], [B('give') - from, 'worried']],
  keys: [{ t: -9, Head: [0.3, 0, 0], LeftArm: [-1.1, 0, -0.35], RightArm: [-1.1, 0, 0.35] }, { t: B('give') - from - 0.5, Head: [0.1, 0, 0], LeftArm: [-1.1, 0, -0.35], RightArm: [-1.1, 0, 0.35] },
    { t: B('give') - from, Head: [0, 0, 0], LeftArm: [-1.45, 0, -0.3], RightArm: [-1.45, 0, 0.3] }, { t: B('give') - from + 0.8, Head: [0.2, 0, 0], LeftArm: [-0.3, 0, 0.1], RightArm: [-0.3, 0, -0.1] }] });
const heroTake = from => ({ pos: HERO_M, ground: true, rotY: PI, faces: [[0, 'worried'], [B('give') - from + 0.3, 'sad']],
  keys: [{ t: -9, ...idle }, { t: B('give') - from - 0.5, ...idle }, { t: B('give') - from, LeftArm: [-1.2, 0, -0.3], RightArm: [-1.2, 0, 0.3], Head: [0.3, 0, 0] }, { t: B('give') - from + 1, LeftArm: [-1.1, 0, -0.3], RightArm: [-1.1, 0, 0.3], Head: [0.35, 0, 0] }] });
const HAT_SWAP = from => ({ hatSwap: B('give') - from });
shot(L(30), { aperture: 0, cam: [{ t: 0, pos: [-1.8, 15.5, -0.5], look: [0.3, 7.2, -11.5], fov: 50 }, { t: B('give') - R(30, 0.5), pos: [-1.7, 15, -1.2], look: [0.3, 7.2, -10.5], fov: 48 }], focus: 'pip',
  actors: { pip: pipGive(L(30)), hero: heroTake(L(30)), ...crowd(CREW.slice(0, 5).map(([x, z]) => [x, z, Math.atan2(HERO_M[0] - x, HERO_M[2] - z), 'sad']), 'sad') },
  hat: { key: 'pip', at: 'hands', off: [0, -0.9, 0.3], wet: true }, ...HAT_SWAP(L(30)) });
shot(B('give') + 0.5, { aperture: 0.001, cam: [{ t: 0, relLive: 'hero', pos: [-2.2, 5.2, 3.6], look: [0, 3.4, 0.8], fov: 42 }, { t: L(31) - B('give') - 0.5, relLive: 'hero', pos: [-2.0, 5.0, 3.3], look: [0, 3.4, 0.8], fov: 42 }], focus: 'hero',
  actors: { hero: heroTake(B('give') + 0.5) }, hat: { key: 'hero', at: 'hands', off: [0, -0.9, 0.3], wet: true } });

// ================= 15. THE COMPASS POINTS =================
shot(L(31), { aperture: 0.0014, camObj: 'compass', focus: 'compass', cam: [{ t: 0, pos: [0.05, 2.3, -0.5], look: [0, 0, 0], fov: 38 }, { t: L(32) - L(31), pos: [0.04, 2.0, -0.45], look: [0, 0, 0], fov: 36 }],
  actors: { hero: { pos: HERO_M, ground: true, rotY: PI, faces: [[0, 'worried']], keys: [{ t: 0, RightArm: [-1.3, 0, -0.05], LeftArm: [-0.2, 0, 0.1], Head: [0.45, 0, 0] }] } }, compass: { key: 'hero', off: [0, 0.5, 0] } });
// the sunrise: the hero at the port rail, the sun on the horizon
const HERO_P = [-10.2, D, -20];
shot(L(32), { aperture: 0, cam: [{ t: 0, pos: [2, 12.5, -24], look: [-100, 8, 2], fov: 50 }, { t: L(33) - L(32), pos: [1, 12, -24.2], look: [-100, 8.5, 2], fov: 48 }], focus: 'hero',
  actors: { hero: { pos: HERO_P, ground: true, rotY: -PI / 2 + 0.2, faces: [[0, 'determined']], keys: [{ t: 0, RightArm: [-1.3, 0, -0.05], LeftArm: [-1.0, 0, -0.2], Head: [-0.05, 0, 0] }] } },
  compass: { key: 'hero', off: [0, 0.05, 0.1] }, hat: { key: 'hero', at: 'hand', arm: 'LeftArm', off: [0, -1.0, 0.2] } });
const hatOnKeys = from => at(from, [{ t: L(33) - 0.2, LeftArm: [-1.0, 0, -0.3], RightArm: [-1.0, 0, 0.3], Head: [0.1, 0, 0] }, { t: B('hatOn') + 0.5, LeftArm: [-2.9, 0, -0.2], RightArm: [-2.9, 0, 0.2], Head: [0, 0, 0] },
  { t: B('hatOn') + 1.1, LeftArm: [-0.2, 0, 0.1], RightArm: [-0.2, 0, -0.1], Head: [-0.1, 0, 0] }]);
shot(L(33), { aperture: 0.0008, cam: [{ t: 0, relLive: 'hero', pos: [0.8, 5.4, 6.4], look: [0, 5.0, 0], fov: 40 }, { t: L(34) - L(33), relLive: 'hero', pos: [0.6, 5.3, 5.6], look: [0, 5.1, 0], fov: 40 }], focus: 'hero',
  actors: { hero: { pos: HERO_P, ground: true, rotY: PI / 2 - 0.5, faces: [[0, 'determined']], keys: hatOnKeys(L(33)) } }, hat: { key: 'hero', at: 'hands', off: [0, -0.7, 0.4] }, hatHead: B('hatOn') + 0.5 - L(33) });
// at the broken wheel
const HERO_W = [0, QD, -40.2];
shot(L(34), { aperture: 0, cam: [{ t: 0, pos: [3.2, 16.8, -33.5], look: [0, 15, -40], fov: 46 }, { t: 1.7, pos: [3.6, 17.2, -34.2], look: [0, 15.2, -40], fov: 46 }], focus: 'hero',
  actors: { hero: { pos: HERO_W, rotY: 0, faces: [[0, 'determined']], keys: [{ t: 0, LeftArm: [-1.7, 0, -0.3], RightArm: [-1.7, 0, 0.3], Torso: [0.05, 0, 0] }, { t: 1.7, LeftArm: [-1.9, 0, -0.1], RightArm: [-1.4, 0, 0.5], Torso: [0.05, -0.2, 0] }] } }, hat: { key: 'hero', at: 'head' } });
shot(R(34, 1.7), { aperture: 0, wide: true, worldCam: true, cam: [{ t: 0, pos: [70, 40, -100], look: [-20, 8, 0], fov: 52 }, { t: DURATION - L(34) - 1.7, pos: [80, 48, -120], look: [-30, 8, 10], fov: 54 }],
  actors: { hero: { pos: HERO_W, rotY: 0, faces: [[0, 'determined']], keys: [{ t: 0, LeftArm: [-1.9, 0, -0.1], RightArm: [-1.4, 0, 0.5], Torso: [0.05, -0.2, 0] }] } }, hat: { key: 'hero', at: 'head' } });

for (let i = 0; i < S.length; i++) S[i].to = i + 1 < S.length ? S[i + 1].from : DURATION + 0.01;
export const SHOTS = S;
