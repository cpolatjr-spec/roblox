// "Pirates, part 3: The Skeleton Emperor". Shots are tied to narration lines (LINES) and story beats (BEATS) from timeline.js.
// Two stages: set 'ship' (ship-local coords: deck y = 6, quarterdeck 11.9, bow +z, +x starboard) and set 'island'
// (world coords: the giant skull faces -z, its cranium is centred at (0, 95, 0); the throne-room floor inside is y = 80).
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
const D = 6, QD = 11.9, FY = 80;

// ---------------- the world ----------------
const WC = [172, -3200];
export const WORLD = {
  deck: D, nestY: 50, net: [7, 12.6, 29.5], FY, crackZ: 10, stairs: [0, FY, -40], throne: [0, FY, 52],
  whirl: { c: WC, r: 150, out: 290 },
  skull: { c: [0, 95, 0], r: 75, eyeA: 0.24 },
  ghosts: [{ pos: [70, -1330], yaw: PI, v: 3, brk: 'break1', side: 1 }, { pos: [-75, -1340], yaw: PI, v: 3, brk: 'break2', side: -1 }, { pos: [10, -1245], yaw: PI / 2, v: 2, brk: 'break3', side: 1 }],
  cliffs: [[-58, 16, -112, 22, 24, 16], [60, 14, -110, 22, 23, 16], [-110, 10, -60, 30, 40, 40], [110, 8, -50, 30, 36, 40], [-90, 5, 60, 40, 30, 40], [95, 5, 70, 40, 28, 40],
    [0, 0, 110, 70, 25, 40], [-40, 2, -150, 14, 8, 12], [45, 2, -160, 12, 7, 10], [-75, 4, -90, 18, 22, 18], [78, 4, -86, 18, 20, 18]],
  ledges: [[-56, 40, -112, 26, 14], [58, 38, -110, 26, 14]],
  boats: [[-9, -150, 0.12], [10, -140, -0.1], [0, -168, 0]],
  braziers: [[-22, -10], [22, -10], [-24, 30], [24, 30], [-12, 46], [12, 46]],
  pillars: [[-38, -20], [38, -20], [-42, 22], [42, 22], [-28, 52], [28, 52]],
  banners: [[-62, 6, PI / 2], [62, 6, -PI / 2], [-36, 58, 0.7], [36, 58, -0.7]],
  treasure: [[-32, 44, 5], [33, 42, 4], [-48, 6, 3.5]],
  bonePiles: [[46, 2], [-38, -32], [18, 62], [-18, 63], [50, 34], [-52, 30]],
  fleet: [[-260, -1100, 1], [120, -1300, 1], [420, -1000, 1], [-520, -900, 1], [-80, -1750, 1], [300, -1650, 1], [650, -1400, 1], [-720, -1500, 1], [10, -900, 1], [-360, -1950, 1]],
  lightning: [40.6, 44.7, 49.7, 52.9, 125.5, 127.1, 135.6],
  cryHit: [0, 84.4, 37.6], throwFrom: [-0.4, 85.4, 23.2], pileC: [0, FY, 38],
  skullRest: [0.4, 0.05, 35.4, 0, PI + 0.15, 0], jawRest: [0.45, 0.5, 34.9, 0.2, PI + 0.15, 0], crownRest: [2.4, FY, 34.6], swordRest: [-2.6, FY, 34, 0.5],
};
const W = WORLD;

// ---------------- the Driftwood's path: legs of constant speed and turn rate (jumps happen on cuts) ----------------
const LEGS = [
  { t: -10, x: 0, z: -3200 - 10 * (B('whirl') + 10), yaw: 0, v: 10, w: 0 },
  { t: B('whirl'), x: 0, z: -3200, yaw: 0, v: 18, w: 18 / 172, roll: -0.13, pitch: 0.03 },
  { t: B('fog'), x: 0, z: -1500, yaw: 0, v: 5, w: 0 },
  { t: B('rise'), x: 0, z: -820, yaw: 0, v: 6, w: 0 },
  { t: L(9), x: 0, z: -330, yaw: 0.25, v: 0, w: 0 },
  { t: B('sail'), x: -8, z: -290, yaw: PI, v: 5, w: 0 },
];
function legAt(leg, t) {
  const dt = t - leg.t, yaw = leg.yaw + leg.w * dt;
  if (Math.abs(leg.w) < 1e-6) return { x: leg.x + Math.sin(leg.yaw) * leg.v * dt, z: leg.z + Math.cos(leg.yaw) * leg.v * dt, yaw };
  const r = leg.v / leg.w; return { x: leg.x + r * (Math.cos(leg.yaw) - Math.cos(yaw)), z: leg.z + r * (Math.sin(yaw) - Math.sin(leg.yaw)), yaw };
}
{ const a = LEGS[1], p = legAt(a, B('shoot')); LEGS.splice(2, 0, { t: B('shoot'), x: p.x, z: p.z, yaw: p.yaw, v: 26, w: 0 }); }
export function shipPose(t) {
  let i = 0; while (i < LEGS.length - 1 && LEGS[i + 1].t <= t) i++;
  const leg = LEGS[i], p = legAt(leg, t);
  const inW = t > B('whirl') && t < B('shoot') + 2.5;
  const wk = Math.min(1, Math.max(0, (t - B('whirl')) / 2.5)) * (t < B('shoot') ? 1 : Math.max(0, 1 - (t - B('shoot')) / 2.5));
  return { ...p, v: leg.v, roll: inW ? -0.14 * wk + Math.sin(t * 3.1) * 0.015 * wk : 0, pitch: inW ? 0.035 * wk : 0 };
}

// ---------------- the battle ----------------
export const FIREBALLS = [
  { t0: B('fire1'), g: 0, port: 1, dur: B('sailHit') - B('fire1'), to: [0, 19, 3.5], arc: 6, big: true },
  { t0: B('fire1') + 0.22, g: 1, port: 5, dur: 0.75, to: [-22, 0, 14], arc: 6, splash: true },
  { t0: B('fire1') + 0.44, g: 0, port: 2, dur: 0.7, to: [24, 0, -6], arc: 5, splash: true },
  { t0: B('fire1') + 0.66, g: 2, port: 1, dur: 0.8, to: [6, 0, 55], arc: 8, splash: true },
  { t0: B('fire1') + 0.88, g: 1, port: 6, dur: 0.75, to: [-20, 0, -20], arc: 6, splash: true },
];
const bt = k => B('fireBack') + k * 0.16;
export const BALLS = [
  { t0: bt(0), c: 3, g: 0, dur: B('break1') - bt(0), hit: [-1, 3, 0] }, { t0: bt(1), c: 4, g: 0, dur: B('break1') - bt(1), hit: [1, 4, 6] }, { t0: bt(2), c: 5, g: 0, dur: B('break1') - bt(2), hit: [0, 3, -6] },
  { t0: bt(3), c: 9, g: 1, dur: B('break2') - bt(3), hit: [1, 3, 0] }, { t0: bt(4), c: 10, g: 1, dur: B('break2') - bt(4), hit: [0, 4, 6] }, { t0: bt(5), c: 11, g: 1, dur: B('break2') - bt(5), hit: [0, 3, -6] },
  { t0: bt(6), c: 5, g: 2, dur: B('break3') - bt(6), hit: [0, 3, 4] }, { t0: bt(7), c: 11, g: 2, dur: B('break3') - bt(7), hit: [0, 4, -4] },
];
// ---------------- the guards' spears ----------------
const GL = [[-64, -115], [-58, -114], [-52, -115], [-46, -114]], GR = [[49, -112], [55, -111], [61, -112], [67, -111]];
const GUARDS = [...GL.map(([x, z]) => [x, 40, z, 2.14]), ...GR.map(([x, z]) => [x, 38, z, -2.15])];
export const SPEARS = GUARDS.map(([x, y, z], i) => { const b = W.boats[i % 3], k = i * 1.7;
  return { t0: B('spears') + 0.15 + (i % 4) * 0.33 + (i >= 4 ? 0.16 : 0), dur: 1.0, from: [x, y + 5.5, z], to: [b[0] + Math.sin(k) * 7, 0, b[1] + Math.cos(k) * 6], arc: 6 }; });
W.stuck = { t: SPEARS[4].t0 + SPEARS[4].dur, p: [W.boats[1][0] + 1.4, 2.6, W.boats[1][1] + 1.5] };
SPEARS[4].to = [W.stuck.p[0], 1.0, W.stuck.p[2]];

// ---------------- helpers ----------------
const idle = { Head: [0, 0, 0], LeftArm: [0, 0, 0.06], RightArm: [0, 0, -0.06] };
function ease(u) { return u < 0.5 ? 2 * u * u : 1 - 2 * (1 - u) * (1 - u); }
const MOOD = {
  idle: { faces: [[0, 'neutral']], keys: [{ t: 0, ...idle }], extra(t, p, i) { p.Head[1] += Math.sin(t * 0.8 + i) * 0.2; } },
  look: { faces: [[0, 'worried']], keys: [{ t: 0, Head: [0.15, 0, 0], LeftArm: [-0.2, 0, 0.1], RightArm: [-0.2, 0, -0.1] }] },
  lookup: { faces: [[0, 'scared']], keys: [{ t: 0, Head: [-0.55, 0, 0], LeftArm: [-0.4, 0, 0.6], RightArm: [-0.4, 0, -0.6] }] },
  awe: { faces: [[0, 'shocked']], keys: [{ t: 0, Head: [-0.45, 0, 0], LeftArm: [-0.2, 0, 0.3], RightArm: [-0.2, 0, -0.3] }] },
  shocked: { faces: [[0, 'shocked']], keys: [{ t: 0, Head: [-0.4, 0, 0], LeftArm: [-0.3, 0, 2.0], RightArm: [-0.3, 0, -2.0] }] },
  scared: { faces: [[0, 'scared']], keys: [{ t: 0, Head: [-0.2, 0, 0], LeftArm: [-1.2, 0, 0.5], RightArm: [-1.2, 0, -0.5], Torso: [-0.08, 0, 0] }], extra(t, p, i) { p.Head[1] += Math.sin(t * 2 + i) * 0.15; } },
  determined: { faces: [[0, 'determined']], keys: [{ t: 0, Head: [0, 0, 0], LeftArm: [-0.25, 0, 0.15], RightArm: [-0.25, 0, -0.15] }] },
  duck: { faces: [[0, 'scared']], keys: [{ t: 0, Head: [-0.1, 0, 0], LeftArm: [-2.4, 0, -0.5], RightArm: [-2.4, 0, 0.5], Torso: [0.45, 0, 0], LeftLeg: [-0.8, 0, 0], RightLeg: [-0.8, 0, 0], y: -0.9 }],
    extra(t, p, i) { p.Torso[2] += Math.sin(t * 9 + i) * 0.03; } },
  sad: { faces: [[0, 'sad']], keys: [{ t: 0, Head: [0.35, 0, 0], LeftArm: [-0.1, 0, 0.05], RightArm: [-0.1, 0, -0.05], Torso: [0.08, 0, 0] }] },
  cheer: { faces: [[0, 'cheer']], keys: [{ t: 0, Head: [-0.25, 0, 0], LeftArm: [-0.2, 0, 2.7], RightArm: [-0.2, 0, -2.7] }],
    extra(t, p, i) { const s = Math.sin(t * 9 + i * 1.3); p.LeftArm[2] += s * 0.25; p.RightArm[2] -= s * 0.25; p.y = Math.max(0, Math.sin(t * 7 + i)) * 0.5; } },
  row: { faces: [[0, 'determined']], keys: [{ t: 0, LeftLeg: [-1.4, 0, 0.1], RightLeg: [-1.4, 0, -0.1], Torso: [0, 0, 0] }],
    extra(t, p, i) { const ph = Math.sin(t * 3 + i * 0.4); p.LeftArm = [-1.2 - ph * 0.5, 0, 0.35]; p.RightArm = [-1.2 - ph * 0.5, 0, -0.35]; p.Torso[0] = ph * 0.25; } },
  rowScared: { faces: [[0, 'scared']], keys: [{ t: 0, LeftLeg: [-1.4, 0, 0.1], RightLeg: [-1.4, 0, -0.1], Head: [-0.4, 0, 0] }],
    extra(t, p, i) { const ph = Math.sin(t * 4 + i * 0.4); p.LeftArm = [-1.3 - ph * 0.5, 0, 0.35]; p.RightArm = [-1.3 - ph * 0.5, 0, -0.35]; p.Torso[0] = ph * 0.25; } },
  climb: { faces: [[0, 'determined']], keys: [{ t: 0, Torso: [0.35, 0, 0] }],
    extra(t, p, i) { const ph = Math.sin(t * 5 + i * 1.1); p.LeftArm = [-2.6 + ph * 0.5, 0, 0.2]; p.RightArm = [-2.6 - ph * 0.5, 0, -0.2]; p.LeftLeg = [-0.9 - ph * 0.5, 0, 0]; p.RightLeg = [-0.9 + ph * 0.5, 0, 0]; p.y = Math.abs(ph) * 0.2; } },
  guard: { faces: [[0, 'neutral']], keys: [{ t: 0, RightArm: [-2.9, 0, -0.2], LeftArm: [-0.6, 0, 0.3], Head: [0.25, 0, 0] }], extra(t, p, i) { p.Head[1] += Math.sin(t * 1.3 + i) * 0.15; } },
  stumble: { faces: [[0, 'scared']], keys: [{ t: 0, Torso: [0.1, 0, 0], LeftArm: [-0.6, 0, 1.2], RightArm: [-0.6, 0, -1.2] }],
    extra(t, p, i) { p.Torso[2] = Math.sin(t * 11 + i) * 0.15; p.LeftArm[2] += Math.sin(t * 13 + i) * 0.3; p.rotZ = Math.sin(t * 7 + i) * 0.06; } },
};
const pose = (m, extra = {}) => ({ ...MOOD[m], ...extra });
function crowdAt(list, mood, start = 0, y = D, extra = {}) {      // list of [x, z, rotY, mood?, yOverride?]
  const out = {};
  list.forEach(([x, z, r, m, yy], i) => { out['crowd' + (start + i)] = { pos: [x, yy ?? y, z], rotY: r, ...MOOD[m || mood], idx: i + start, ...extra }; });
  return out;
}
const shipCrowd = (list, mood, start = 0) => { const o = crowdAt(list, mood, start); for (const k in o) o[k].ground = true; return o; };
function runners(list, start = 0, y = FY, dir = 1) {
  const out = {};
  list.forEach(([x, z, r, sp], i) => { out['crowd' + (start + i)] = { pos: [x, y, z], rotY: r, walk: { speed: sp, until: 99, cadence: 12, swing: 1.0 }, faces: [[0, i % 2 ? 'scared' : 'shocked']],
    keys: [{ t: 0, Torso: [0.2, 0, 0], LeftArm: [-0.4, 0, 0.6], RightArm: [-0.4, 0, -0.6] }], idx: i }; });
  return out;
}
const S = [];
const shot = (from, def) => S.push({ from, ...def });
const at = (from, keysAbs) => keysAbs.map(k => ({ ...k, t: k.t - from }));
const cam = (dur, a, b, fa = 46, fb = fa, extra = {}) => [{ t: 0, pos: a[0], look: a[1], fov: fa, ...extra }, { t: dur, pos: b[0], look: b[1], fov: fb }];
const HAT = { hat: { key: 'hero', at: 'head' } };
const sitKeys = (extra = {}) => [{ t: 0, LeftLeg: [-1.5, 0, 0.06], RightLeg: [-1.5, 0, -0.06], LeftArm: [-0.75, 0, 0.3], RightArm: [-0.75, 0, -0.3], Head: [0, 0, 0], ...extra }];

// ================= 1. THE ONLY ISLAND =================
const HERO_BOW = [0.2, D, 38];
const heroBow = (faces = [[0, 'determined']]) => ({ pos: HERO_BOW, ground: true, rotY: 0, faces, keys: [{ t: 0, RightArm: [-1.3, 0, -0.05], LeftArm: [-0.2, 0, 0.1], Head: [0.35, 0, 0] }] });
shot(0, { aperture: 0, wide: true, cam: cam(B('compass') - 0.6, [[-150, 80, -200], [0, 12, 40]], [[-110, 58, -140], [0, 12, 50]], 50, 48),
  actors: { hero: heroBow(), ...shipCrowd([[4, 30, 0.3, 'look'], [-4, 32, -0.3, 'look'], [7, -6, PI / 2, 'idle'], [-7, 12, -PI / 2, 'idle']], 'look') }, ...HAT });
shot(B('compass') - 0.6, { aperture: 0.0014, camObj: 'compass', focus: 'compass', cam: cam(L(2) - B('compass') + 0.6, [[0.25, 1.9, -1.6], [0, 0.1, 0.9]], [[0.2, 1.6, -1.3], [0, 0.05, 0.9]], 44, 42),
  actors: { hero: heroBow() }, compass: { key: 'hero', off: [0, 0.4, 0] }, ...HAT });

// ================= 2. THE NEW CAPTAIN =================
const HERO_W = [0, QD, -40.2];
const wheelHands = { LeftArm: [-1.7, 0, -0.3], RightArm: [-1.7, 0, 0.3], Torso: [0.05, 0, 0] };
shot(L(2), { aperture: 0.0008, cam: [{ t: 0, relLive: 'hero', relY: false, pos: [2.8, 2.6, 7.2], look: [0, 4.6, 0], fov: 40 }, { t: L(3) - L(2), pos: [2.2, 2.9, 6.0], look: [0, 4.7, 0], fov: 40 }],
  actors: { hero: { pos: HERO_W, rotY: 0, faces: [[0, 'determined']], keys: [{ t: 0, ...wheelHands }] },
    pip: { pos: [3.4, QD, -41.5], rotY: -0.35, scale: 0.88, faces: [[0, 'worried']], keys: [{ t: 0, Head: [-0.15, 0, 0], LeftArm: [-0.3, 0, 0.2], RightArm: [-0.4, 0, -0.2] }] },
    ...crowdAt([[-4, -42, 0.2, 'look']], 'look', 0, QD) }, ...HAT });

// ================= 3. THE WHIRLPOOL =================
shot(L(3), { aperture: 0, wide: true, cam: cam(B('hole') - L(3), [[-50, 48, -120], [130, -20, 150]], [[-42, 52, -105], [140, -25, 150]], 56, 56), actors: { hero: { pos: HERO_W, rotY: 0, faces: [[0, 'determined']], keys: [{ t: 0, ...wheelHands }] } }, ...HAT });
shot(B('hole'), { aperture: 0, wide: true, worldCam: true, cam: cam(L(4) - B('hole'), [[WC[0] - 60, 520, WC[1] - 40], [WC[0] - 20, 0, WC[1]]], [[WC[0] - 70, 600, WC[1] - 50], [WC[0] - 20, 0, WC[1]]], 64, 64), actors: {} });
const crank = { pos: HERO_W, rotY: 0, faces: [[0, 'fierce']], keys: [{ t: 0, ...wheelHands, Torso: [0.12, 0, 0] }],
  extra(t, p) { const s = Math.sin(t * 10) * 0.55, j = Math.sin(t * 43) * 0.05; p.LeftArm = [-1.7 + s * 0.5 + j, 0, -0.3 + s * 0.3]; p.RightArm = [-1.7 - s * 0.5 + j, 0, 0.3 + s * 0.3]; p.Torso[1] = s * 0.2; p.Head[2] = j; } };
shot(L(4), { aperture: 0.0009, wheelSpin: 2.4, cam: [{ t: 0, relLive: 'hero', pos: [-2.2, 4.6, 3.6], look: [0.2, 4.3, 0.8], fov: 40 }, { t: B('skim') - L(4), pos: [-2.0, 4.7, 3.2], look: [0.2, 4.4, 0.8], fov: 38 }],
  actors: { hero: crank, pip: { pos: [3.6, QD, -42.5], rotY: -0.5, scale: 0.88, ...MOOD.scared } }, ...HAT });
shot(B('skim'), { aperture: 0, wide: true, wheelSpin: 1.5, cam: cam(B('shoot') - B('skim'), [[-75, 62, 20], [130, -35, -10]], [[-72, 60, 10], [130, -38, -20]], 62, 62), actors: { hero: crank }, ...HAT });
shot(B('shoot'), { aperture: 0, wide: true, cam: cam(L(5) - B('shoot'), [[-18, 7, 120], [0, 12, 20]], [[-22, 9, 105], [0, 12, 10]], 54, 54), actors: { hero: crank }, ...HAT });

// ================= 4. THE SKELETON SHIPS =================
shot(L(5), { aperture: 0, cam: cam(B('ghosts') - L(5), [[-7, 12.5, 29], [12, 9, 220]], [[-6.5, 12.3, 31], [12, 9, 220]], 46, 46),
  actors: { hero: { pos: [1.0, D, 36], ground: true, rotY: 0.1, faces: [[0, 'worried']], keys: [{ t: 0, Head: [-0.05, 0, 0], RightArm: [-0.4, 0, -0.1] }] }, ...shipCrowd([[-3.5, 38, -0.1, 'look'], [4.5, 37, 0.3, 'look'], [-6, 30, 0, 'scared']], 'look') }, ...HAT });
shot(B('ghosts'), { aperture: 0, worldCam: true, cam: cam(L(6) - B('ghosts'), [[22, 11, -1402], [70, 12, -1345]], [[30, 10, -1388], [68, 11, -1348]], 40, 38), actors: {} });
// they fire: the sail catches fire
shot(L(6), { aperture: 0, wide: true, cam: cam(B('cut') - 0.55 - L(6), [[0.5, 9, -17], [0, 19, 3]], [[0.3, 8.8, -18], [0, 18, 3]], 60, 60),
  actors: { ...shipCrowd([[-3, -4, 0.2, 'lookup'], [3, -6, -0.4, 'lookup'], [-1, 9, PI, 'scared'], [5, 0, -0.6, 'duck']], 'lookup'),
    hero: { pos: [1, D, -8], ground: true, rotY: 0.3, faces: [[0, 'shocked']], keys: [{ t: 0, Head: [-0.6, 0, 0], LeftArm: [-0.3, 0, 0.5], RightArm: [-0.3, 0, -0.5] }] } }, ...HAT });
const CUTTER = [9.4, D, 3.2];
shot(B('cut') - 0.55, { aperture: 0, cam: cam(B('sailFall') + 0.25 - B('cut') + 0.55, [[14.5, 11.5, -1.5], [9.4, 9.4, 3.4]], [[14.8, 11.6, -0.6], [9.6, 9.6, 3.4]], 54, 54), focus: 'hero',
  actors: { hero: { pos: CUTTER, ground: true, rotY: PI / 2 + 0.35, prop: 'axe', faces: [[0, 'fierce']],
    keys: at(B('cut') - 0.55, [{ t: B('cut') - 0.55, RightArm: [-1.2, 0, -0.2], Torso: [0, 0, 0] }, { t: B('cut') - 0.1, RightArm: [-3.2, 0, -0.1], Torso: [-0.15, 0, 0] },
      { t: B('cut') + 0.05, RightArm: [-0.9, 0, -0.1], Torso: [0.35, 0, 0], e: 'in' }, { t: B('cut') + 0.6, RightArm: [-0.8, 0, -0.3], LeftArm: [-0.6, 0, 0.6], Torso: [0.05, 0, 0], Head: [-0.6, 0, 0] }]) } }, ...HAT });
shot(B('sailFall') + 0.25, { aperture: 0, wide: true, cam: cam(L(7) - B('sailFall') - 0.25, [[-12, 46, -42], [9, 6, 6]], [[-10, 44, -36], [10, 5, 6]], 56, 56),
  actors: { hero: { pos: CUTTER, ground: true, rotY: PI / 2, faces: [[0, 'fierce']], keys: [{ t: 0, Head: [-0.3, 0, 0] }] }, ...shipCrowd([[6, -4, PI / 2, 'lookup'], [5, 12, PI / 2, 'lookup']], 'lookup') }, ...HAT });
// we fire back; they fall apart
shot(L(7), { aperture: 0, cam: cam(B('break1') - 0.3 - L(7), [[10, 17, -34], [22, 5, 30]], [[10.5, 16.5, -31], [22, 5, 32]], 54, 54),
  actors: { hero: { pos: [3.5, D, -14], ground: true, rotY: PI / 2 - 0.3, faces: [[0, 'fierce']], keys: [{ t: 0, RightArm: [-2.6, 0, -0.4], Head: [-0.1, 0, 0] }] }, ...shipCrowd([[7.6, -21, PI / 2, 'determined'], [7.8, 1, PI / 2, 'determined'], [7.6, 12, PI / 2, 'determined']], 'determined') }, ...HAT });
shot(B('break1') - 0.3, { aperture: 0, wide: true, worldCam: true, cam: cam(L(8) - B('break1') + 0.3, [[-30, 48, -1535], [10, 6, -1330]], [[-26, 44, -1515], [10, 6, -1320]], 60, 58), actors: {} });

// ================= 5. SKULL ISLAND =================
shot(L(8), { aperture: 0, wide: true, cam: cam(B('eyes') - 0.8 - L(8), [[-7, 14, 42], [0, 34, 700]], [[-6, 16, 48], [0, 40, 700]], 44, 42),
  actors: { hero: { pos: [-1.5, D, 38], ground: true, rotY: 0.05, faces: [[0, 'worried']], keys: [{ t: 0, Head: [-0.2, 0, 0] }] }, ...shipCrowd([[2.5, 36, -0.1, 'awe'], [-5, 33, 0.1, 'awe'], [5.5, 31, -0.2, 'awe']], 'awe'),
    pip: { pos: [1.2, D, 39.5], ground: true, rotY: -0.1, scale: 0.88, ...MOOD.awe } }, ...HAT });
shot(B('eyes') - 0.8, { set: 'island', aperture: 0, wide: true, worldCam: true, eyeBoost: 1, cam: cam(L(9) - B('eyes') + 0.8, [[0, 26, -440], [0, 72, 0]], [[0, 24, -395], [0, 74, 0]], 40, 40), actors: {} });
const guards = (mood = 'guard', extra = {}) => Object.fromEntries(GUARDS.map(([x, y, z, r], i) => ['guard' + i, { pos: [x, y, z], rotY: r, scale: 1.05, ...MOOD[mood], idx: i, ...extra }]));
const throwKeys = i => { const t0 = SPEARS[i].t0; return [{ t: 0, RightArm: [-2.9, 0, -0.2], LeftArm: [-0.6, 0, 0.3] }, { t: t0 - 0.35, RightArm: [-3.3, 0, -0.1], LeftArm: [-1.0, 0, 0.4], Torso: [-0.2, 0, 0] },
  { t: t0, RightArm: [-1.0, 0, -0.1], LeftArm: [-0.3, 0, 0.4], Torso: [0.35, 0, 0], e: 'in' }, { t: t0 + 1.2, RightArm: [-0.5, 0, -0.2], Torso: [0.1, 0, 0] }]; };
const guardsThrow = from => Object.fromEntries(GUARDS.map(([x, y, z, r], i) => ['guard' + i, { pos: [x, y, z], rotY: r, scale: 1.05, faces: [[0, 'neutral']], idx: i, keys: at(from, throwKeys(i).map(k => ({ ...k, t: k.t === 0 ? from : k.t }))) }]));
shot(L(9), { set: 'island', aperture: 0, worldCam: true, cam: cam(B('spears') - L(9), [[-26, 34, -152], [-56, 45, -113]], [[-28, 35, -148], [-56, 45, -113]], 42, 40), actors: guardsThrow(L(9)) });
const BOATERS = () => { const o = {}; let n = 0; W.boats.forEach(([bx, bz, br], b) => { for (const [ox, oz] of [[-0.9, -3], [0.9, 0], [-0.9, 3]]) { if (n >= 9) break;
  o['crowd' + n] = { pos: [bx + ox, -0.6, bz + oz], rotY: br, ...MOOD[n % 2 ? 'rowScared' : 'row'], idx: n }; n++; } }); return o; };
shot(B('spears'), { set: 'island', aperture: 0, worldCam: true, wide: true, cam: cam(L(10) - B('spears'), [[16, 7, -192], [-18, 22, -126]], [[14, 7.5, -186], [-18, 24, -126]], 56, 56),
  actors: { ...guardsThrow(B('spears')), ...BOATERS(), hero: { pos: [-9.9, -0.6, -150], rotY: 0.12, ...MOOD.row, faces: [[0, 'fierce']], idx: 3 }, pip: { pos: [10.9, -0.6, -143], rotY: -0.1, scale: 0.88, ...MOOD.rowScared, idx: 5 } }, ...HAT });
// the climb into the jaw
const stepY = z => Math.max(-0.8, Math.min(16, -1 + (z + 112) / 4.2 * 1.9));
const climber = (x, z0, z1, i, from, to) => ({ pos: [x, stepY(z0), z0], rotY: 0, ...MOOD.climb, idx: i, path: { from: 0, to: to - from, p: [x, stepY(z1), z1], e: 'lin' } });
{ const f = L(10), t1 = B('jaw'); const cl = {};
  [[-3, -104, -90], [3, -100, -86], [-1, -96, -82], [5, -108, -94], [-5, -110, -98], [1, -112, -100]].forEach(([x, z0, z1], i) => { cl['crowd' + i] = climber(x, z0, z1, i, f, t1); });
  shot(f, { set: 'island', aperture: 0, worldCam: true, wide: true, cam: cam(t1 - f, [[18, 9, -132], [0, 16, -82]], [[15, 11, -124], [0, 18, -80]], 50, 52),
    actors: { ...cl, hero: climber(0.5, -92, -80, 7, f, t1), pip: { ...climber(2.5, -97, -85, 8, f, t1), scale: 0.88 } }, ...HAT }); }
{ const f = B('jaw'), t1 = L(11); const cl = {};
  [[-3, -86, -76], [3, -84, -74], [-1, -82, -72], [5, -90, -80], [-5, -92, -82]].forEach(([x, z0, z1], i) => { cl['crowd' + i] = climber(x, z0, z1, i, f, t1); });
  shot(f, { set: 'island', aperture: 0, worldCam: true, wide: true, cam: cam(t1 - f, [[1, 8, -104], [0, 30, -72]], [[1, 7, -100], [0, 32, -70]], 62, 62),
    actors: { ...cl, hero: climber(0.5, -80, -73, 7, f, t1), pip: { ...climber(2.5, -84, -76, 8, f, t1), scale: 0.88 } }, ...HAT }); }

// ================= 6. THE THRONE OF BONES =================
const TH = W.throne, SB_SIT = [0, FY + 2.6, TH[2] + 2.4], SB_F = [0, FY, 38];
const IN = { set: 'island', inside: true };
const sbSit = (extra = {}) => ({ pos: SB_SIT, rotY: PI, scale: 1.35, faces: [[0, 'neutral']], keys: sitKeys({ LeftArm: [-0.7, 0, 0.25], RightArm: [-0.7, 0, -0.25], ...extra }) });
const ENTRY = [[-4, -30, 0.1, 'awe'], [4.5, -31, -0.1, 'awe'], [-7, -35, 0.2, 'scared'], [7.5, -36, -0.2, 'scared'], [-2, -37, 0, 'awe'], [2.5, -39, 0, 'look']];
shot(L(11), { ...IN, aperture: 0, wide: true, cam: cam(L(12) - L(11), [[0, FY + 8, -50], [0, FY + 8, 50]], [[0, FY + 7.4, -40], [0, FY + 7.5, 50]], 48, 44),
  actors: { saltbone: sbSit(), ...crowdAt(ENTRY, 'awe', 0, FY), hero: { pos: [0.5, FY, -26], rotY: 0, faces: [[0, 'worried']], keys: [{ t: 0, Head: [-0.1, 0, 0], RightArm: [-0.4, 0, -0.1] }] },
    pip: { pos: [2.6, FY, -28], rotY: -0.1, scale: 0.88, ...MOOD.scared } }, harpoon: 'hand', ...HAT });
shot(L(12), { ...IN, aperture: 0.0012, focus: 'saltbone', cam: cam(L(13) - L(12), [[-2.4, FY + 8.2, 40.5], [0, FY + 8.0, 55]], [[-2.0, FY + 8.2, 42], [0, FY + 8.0, 55]], 38, 36),
  actors: { saltbone: sbSit({ Head: [0.12, 0.1, 0] }) } });
// he rises from the throne at the end of the description
const SB_STAND = [0, FY + 3.2, TH[2] - 1.0];
shot(L(13), { ...IN, aperture: 0.0008, focus: 'saltbone', cam: cam(E(13) - L(13), [[3, FY + 5.6, 41], [0, FY + 8.6, 54.5]], [[1.4, FY + 6.0, 46.5], [0, FY + 6.6, 54.2]], 42, 34),
  actors: { saltbone: sbSit() } });
shot(E(13), { ...IN, aperture: 0, cam: cam(B('swing') - E(13), [[-10, FY + 7, 30], [0, FY + 6, 48]], [[-10.5, FY + 6.5, 30], [0, FY + 5, 44]], 48, 48),
  actors: { saltbone: { pos: SB_SIT, rotY: PI, scale: 1.35, faces: [[0, 'neutral']], path: { from: 0.2, to: B('swing') - E(13) - 0.1, p: SB_F }, keys: [...sitKeys(), { t: 0.5, Torso: [0.2, 0, 0], LeftArm: [-0.4, 0, 0.3], RightArm: [-1.2, 0, -0.3] }, { t: 1.2, RightArm: [-0.6, 0, -0.4], LeftArm: [-0.2, 0, 0.2] }] },
    hero: { pos: [0, FY, 31.5], rotY: 0, faces: [[0, 'fierce']], keys: [{ t: 0, RightArm: [-0.9, 0, -0.1] }] } }, harpoon: 'hand', ...HAT });
// the swing: knocked across the floor
const HERO_LAND = [0.8, FY, 20.5];
const knocked = from => ({ pos: [0, FY, 31.5], rotY: 0, faces: [[0, 'fierce'], [B('knock') - from, 'shocked']],
  path: { from: B('knock') - from, to: B('land') - from, p: HERO_LAND, e: 'out', arc: 1.6 },
  keys: at(from, [{ t: from, RightArm: [-0.9, 0, -0.1] }, { t: B('knock'), RightArm: [-0.6, 0, -0.9], LeftArm: [-0.4, 0, 1.4], Torso: [-0.4, 0, 0], Head: [-0.4, 0, 0] },
    { t: B('knock') + 0.4, rotX: -1.3, y: 0.5, RightArm: [-2.4, 0, -0.5], LeftArm: [-2.4, 0, 0.5], LeftLeg: [-0.4, 0, 0], RightLeg: [-0.2, 0, 0] },
    { t: B('land'), rotX: -1.45, y: 0.3, RightArm: [-2.8, 0, -0.6], LeftArm: [-2.8, 0, 0.6] }, { t: B('land') + 0.8, rotX: -1.2, y: 0.35, RightArm: [-2.6, 0, -0.9], LeftArm: [-2.2, 0, 0.5], Head: [-0.6, 0, 0] }]) });
const swingKeys = from => at(from, [{ t: from, RightArm: [-0.6, 0, -0.4] }, { t: B('swing') + 0.3, RightArm: [-2.6, 0, -1.3], Torso: [-0.1, 0.5, 0] },
  { t: B('knock'), RightArm: [-1.4, 0, 0.6], Torso: [0.2, -0.6, 0], e: 'in' }, { t: B('knock') + 0.7, RightArm: [-0.8, 0, 0.2], Torso: [0.1, -0.3, 0] }, { t: B('knock') + 2.2, RightArm: [-0.6, 0, -0.3], Torso: [0, 0, 0] }]);
shot(B('swing'), { ...IN, aperture: 0, cam: cam(L(15) - B('swing'), [[-9, FY + 5.5, 23], [0, FY + 4, 32]], [[-9.5, FY + 5.5, 22], [0, FY + 3.5, 30]], 56, 56),
  actors: { saltbone: { pos: SB_F, rotY: PI, scale: 1.35, faces: [[0, 'neutral']], keys: swingKeys(B('swing')) }, hero: knocked(B('swing')) }, harpoon: 'hand', ...HAT });
// on the floor: every green light runs to the crystal
const heroDown = from => ({ pos: HERO_LAND, rotY: 0, faces: [[0, 'scared'], [B('see') - from, 'shocked']], keys: at(from, [{ t: from, rotX: -1.2, y: 0.35, RightArm: [-2.6, 0, -0.9], LeftArm: [-2.2, 0, 0.5], Head: [-0.6, 0, 0] },
  { t: B('see'), rotX: -0.6, y: 0.1, Torso: [0.3, 0, 0], RightArm: [-1.2, 0, -0.4], LeftArm: [0.4, 0, 0.6], LeftLeg: [-1.2, 0, 0], RightLeg: [-1.3, 0, 0], Head: [-0.3, 0, 0] }]) });
const sbIdle = { pos: SB_F, rotY: PI, scale: 1.35, faces: [[0, 'neutral']], keys: [{ t: 0, RightArm: [-0.6, 0, -0.3], LeftArm: [-0.2, 0, 0.3] }], extra(t, p) { p.Head[1] += Math.sin(t * 0.7) * 0.15; p.Torso[0] += Math.sin(t * 1.1) * 0.03; } };
shot(L(15), { ...IN, aperture: 0.001, focus: 'saltbone', cam: cam(B('streams') + 0.7 - L(15), [[-5, FY + 2.4, 15.5], [0, FY + 5, 38]], [[-4.6, FY + 2.6, 17], [0, FY + 5, 38]], 46, 44),
  actors: { saltbone: sbIdle, hero: heroDown(L(15)) }, harpoon: 'hand', streams: true, ...HAT });
shot(B('streams') + 0.7, { ...IN, aperture: 0, wide: true, streams: true, cam: cam(L(16) - B('streams') - 0.7, [[-34, FY + 32, -8], [0, FY + 6, 34]], [[-30, FY + 28, -2], [0, FY + 6, 35]], 56, 54),
  actors: { saltbone: sbIdle, hero: heroDown(B('streams') + 0.7 - 3) }, harpoon: 'hand', ...HAT });
// the throw
const aimer = from => ({ pos: [0.6, FY, 21.5], rotY: 0.02, faces: [[0, 'fierce']], keys: at(from, [{ t: from, Torso: [0.4, 0, 0], RightArm: [-1.0, 0, -0.2], LeftLeg: [-0.6, 0, 0], RightLeg: [-0.9, 0, 0], y: -0.6 },
  { t: from + 0.9, Torso: [0, 0, 0], RightArm: [-2.9, 0, -0.25], LeftArm: [-1.2, 0, 0.4], y: 0 }, { t: B('throw') - 0.1, Torso: [-0.15, 0.3, 0], RightArm: [-3.3, 0, -0.2], LeftArm: [-1.4, 0, 0.5] },
  { t: B('throw') + 0.25, Torso: [0.3, -0.3, 0], RightArm: [-1.2, 0, -0.1], LeftArm: [-0.4, 0, 0.6], e: 'in' }, { t: B('throw') + 1.4, Torso: [0.15, 0, 0], RightArm: [-0.8, 0, -0.2], LeftArm: [-0.3, 0, 0.4] }]) });
shot(L(16), { ...IN, aperture: 0.0008, focus: 'saltbone', cam: [{ t: 0, rel: 'hero', pos: [-1.8, 5.6, -4.6], look: [0.3, 4.5, 12], fov: 42 }, { t: B('throw') + 0.25 - L(16), pos: [-1.6, 5.4, -4.0], look: [0.3, 4.5, 12], fov: 40 }],
  actors: { saltbone: sbIdle, hero: aimer(L(16)) }, harpoon: 'aim', ...HAT });
S[S.length - 1].harpoonFlyAt = B('throw') + 0.25;
shot(B('throw') + 0.25, { ...IN, aperture: 0, cam: cam(B('hit') + 0.3 - B('throw') - 0.25, [[-11, FY + 5.6, 26], [0, FY + 4.6, 31]], [[-10, FY + 5.4, 31], [0, FY + 4.4, 36]], 50, 46), camEase: 'lin',
  actors: { saltbone: sbIdle, hero: aimer(L(16)) }, harpoon: 'fly', ...HAT });
// the crystal cracks; his eyes flicker; the sword drops; he cracks and falls apart
const hitKeys = from => at(from, [{ t: from, Torso: [-0.25, 0, 0], RightArm: [-0.6, 0, -0.3], LeftArm: [-0.4, 0, 0.6], Head: [-0.2, 0, 0] }, { t: from + 0.6, Torso: [0.15, 0, 0], LeftArm: [-0.9, 0, 0.3], RightArm: [-0.7, 0, -0.35], Head: [0.2, 0, 0] }]);
shot(B('hit') + 0.3, { ...IN, aperture: 0.0012, focus: 'crystal', cam: cam(L(18) - B('hit') - 0.3, [[4.5, FY + 6.0, 27.5], [0, FY + 5.0, 37.6]], [[4.0, FY + 5.8, 28.5], [0, FY + 5.0, 37.6]], 46, 44),
  actors: { saltbone: { ...sbIdle, shudder: 0.04, keys: hitKeys(B('hit') + 0.3) } } });
const sbHurt = from => ({ pos: SB_F, rotY: PI, scale: 1.35, faces: [[0, 'neutral']], shudder: 0.03,
  keys: at(from, [{ t: from, Torso: [0.15, 0, 0], LeftArm: [-0.9, 0, 0.3], RightArm: [-0.7, 0, -0.35], Head: [0.2, 0, 0] },
    { t: B('drop'), Torso: [0.2, 0, 0], RightArm: [-0.7, 0, -0.35], LeftArm: [-0.9, 0, 0.3], Head: [0.25, 0, 0] }, { t: B('drop') + 0.4, RightArm: [0.1, 0, -0.05], LeftArm: [-0.6, 0, 0.25], Torso: [0.25, 0, 0], Head: [0.3, 0, 0], e: 'in' },
    { t: B('cracking'), RightArm: [0.1, 0, -0.1], LeftArm: [-0.3, 0, 0.2], Torso: [0.3, 0.1, 0], Head: [0.35, 0.2, 0] },
    { t: B('knees') - 0.3, RightArm: [0.1, 0, -0.15], LeftArm: [-0.2, 0, 0.2], Torso: [0.3, -0.1, 0.05], Head: [0.45, -0.2, 0.1] },
    { t: B('knees') + 0.35, y: -1.45, LeftLeg: [-1.57, 0, 0.1], RightLeg: [-1.57, 0, -0.1], z: 0.3, Torso: [0.45, 0, 0.08], RightArm: [0.3, 0, -0.2], LeftArm: [0.2, 0, 0.25], Head: [0.55, 0.2, 0.15], e: 'in' },
    { t: B('apart'), y: -1.5, LeftLeg: [-1.57, 0, 0.1], RightLeg: [-1.57, 0, -0.1], z: 0.3, Torso: [0.55, 0, 0.1], RightArm: [0.35, 0, -0.25], LeftArm: [0.25, 0, 0.3], Head: [0.6, 0.25, 0.2] }]) });
shot(L(18), { ...IN, aperture: 0.0012, focus: 'saltbone', cam: cam(B('drop') - 0.3 - L(18), [[2.6, FY + 7.0, 29.6], [0, FY + 6.2, 38]], [[2.2, FY + 6.9, 30.6], [0, FY + 6.2, 38]], 42, 40),
  actors: { saltbone: sbHurt(L(18)) } });
shot(B('drop') - 0.3, { ...IN, aperture: 0, cam: cam(L(19) - B('drop') + 0.3, [[-7.5, FY + 3.2, 30.5], [-1.8, FY + 2.6, 35.5]], [[-7.2, FY + 2.8, 31], [-2.2, FY + 1.6, 34.8]], 48, 48),
  actors: { saltbone: sbHurt(B('drop') - 0.3) } });
shot(L(19), { ...IN, aperture: 0.0006, focus: 'saltbone', cam: cam(L(20) - L(19), [[4.0, FY + 6.2, 26.5], [0, FY + 5, 38]], [[3.0, FY + 4.8, 28.5], [0, FY + 3.4, 38]], 44, 44),
  actors: { saltbone: sbHurt(L(19)) } });
shot(L(20), { ...IN, aperture: 0, wide: true, cam: cam(L(21) - L(20), [[-11, FY + 5.5, 24], [0, FY + 2.5, 38]], [[-9.5, FY + 4.0, 27], [0, FY + 1.2, 38]], 50, 48),
  actors: { saltbone: sbHurt(L(19)), hero: { pos: [0.6, FY, 21.5], rotY: 0, faces: [[0, 'shocked']], keys: [{ t: 0, RightArm: [-0.4, 0, -0.2], LeftArm: [-0.3, 0, 0.2], Head: [0.1, 0, 0] }] } }, ...HAT });

// ================= 7. THE CROWN =================
const CREW_FRONT = [[-4, 1, PI], [3.5, 2.5, PI], [-7.5, -1.5, PI + 0.2], [7, -1, PI - 0.2], [-1, -3, PI], [5, -5, PI - 0.3]];
shot(L(21), { ...IN, aperture: 0.0006, focus: 'crowd1', cam: cam(B('walk') - L(21), [[5, FY + 10, 30], [0, FY + 2, 0]], [[4.6, FY + 9.6, 28.5], [0, FY + 2, 0]], 46, 46),
  actors: { ...crowdAt(CREW_FRONT, 'cheer', 0, FY), pip: { pos: [1, FY, 4], rotY: PI, scale: 0.88, ...MOOD.cheer, idx: 7 }, hero: { pos: [0.6, FY, 21.5], rotY: PI, faces: [[0, 'happy']], keys: [{ t: 0, LeftArm: [-0.3, 0, 0.6], RightArm: [-0.3, 0, -0.6] }] } }, ...HAT });
const CROWN_STAND = [2.6, FY, 32.2];
const picker = from => ({ pos: [0.6, FY, 21.5], rotY: 0.05, walk: { from: 0, speed: 0, until: 0 }, path: { from: B('walk') - from, to: B('pick') - from - 0.5, p: CROWN_STAND, e: 'io' }, faces: [[0, 'curious']],
  keys: at(from, [{ t: from, Head: [0.1, 0, 0] }, { t: B('pick') - 0.5, Head: [0.3, 0, 0] }, { t: B('pick'), Torso: [0.75, 0, 0], LeftArm: [-1.9, 0, 0.1], Head: [0.3, 0, 0], LeftLeg: [-0.5, 0, 0], RightLeg: [-0.3, 0, 0], y: -0.4 },
    { t: B('pick') + 0.8, Torso: [0, 0, 0], LeftArm: [-1.3, 0, -0.25], Head: [0.45, 0, 0], y: 0 }]) });
const walkCycle = (t, p, a, b) => { if (t > a && t < b) { const s = Math.sin(t * 8) * 0.6; p.LeftLeg[0] -= s; p.RightLeg[0] += s; p.RightArm[0] -= s * 0.6; p.y += Math.abs(Math.cos(t * 8)) * 0.1; } };
shot(B('walk'), { ...IN, aperture: 0, cam: cam(L(22) - B('walk'), [[-7.5, FY + 4.5, 27], [2, FY + 2, 33]], [[-7, FY + 4, 28], [2.5, FY + 1.8, 33.5]], 46, 44),
  actors: { hero: { ...picker(B('walk')), extra(t, p) { walkCycle(t, p, 0, B('pick') - B('walk') - 0.5); } }, ...crowdAt(CREW_FRONT.slice(0, 3), 'cheer', 0, FY) }, ...HAT });
const holdCrown = from => ({ pos: CROWN_STAND, rotY: 0.05, faces: [[0, 'curious'], [1.2, 'proud']], keys: [{ t: 0, LeftArm: [-1.3, 0, -0.25], Head: [0.45, 0, 0] }, { t: 1.2, LeftArm: [-1.45, 0, -0.3], Head: [0.35, 0, 0] }] });
shot(L(22), { ...IN, aperture: 0.0012, cam: [{ t: 0, rel: 'hero', pos: [1.6, 5.2, 5.6], look: [0, 3.8, 0], fov: 44 }, { t: B('grab') - 0.4 - L(22), pos: [1.3, 4.9, 4.8], look: [0, 3.8, 0], fov: 42 }],
  actors: { hero: holdCrown(L(22)) }, ...HAT });
// a skeleton hand shoots out and grabs his wrist
const grabbed = from => ({ pos: CROWN_STAND, rotY: 0.05, faces: [[0, 'proud'], [B('grab') - from, 'shocked'], [B('grabbed') - from + 0.3, 'scared']],
  keys: at(from, [{ t: from, LeftArm: [-1.45, 0, -0.3], RightArm: [-0.3, 0, -0.15], Head: [0.35, 0, 0] }, { t: B('grabbed'), LeftArm: [-1.2, 0, -0.1], RightArm: [-0.7, 0, -0.1], Head: [0.45, 0.25, 0], Torso: [0.1, 0, 0] },
    { t: B('grabbed') + 0.4, LeftArm: [-1.0, 0, 0.3], RightArm: [-0.85, 0, 0.0], Head: [0.5, 0.2, 0], Torso: [0.25, -0.15, 0] }]),
  extra(t, p) { if (t > B('grabbed') - from) { const j = Math.sin(t * 31) * 0.05; p.RightArm[0] += j; p.Torso[2] += j * 0.5; } } });
shot(B('grab') - 0.4, { ...IN, aperture: 0, cam: cam(L(24) - B('grab') + 0.4, [[-8.5, FY + 5.0, 27], [2.4, FY + 3.0, 33]], [[-7.8, FY + 4.8, 28], [2.4, FY + 3.0, 33]], 46, 44),
  actors: { hero: grabbed(B('grab') - 0.4) }, ...HAT });
const heldHero = from => ({ ...grabbed(L(23)), keys: [{ t: 0, LeftArm: [-1.0, 0, 0.3], RightArm: [-0.85, 0, 0.0], Head: [0.5, 0.2, 0], Torso: [0.25, -0.15, 0] }], faces: [[0, 'scared']],
  extra(t, p) { const j = Math.sin(t * 31) * 0.05; p.RightArm[0] += j; p.Torso[2] += j * 0.5; } });
shot(L(24), { ...IN, aperture: 0.0014, focus: undefined, cam: cam(L(25) - L(24), [[-2.2, FY + 1.5, 31.0], [0.5, FY + 0.6, 35]], [[-1.8, FY + 1.4, 31.8], [0.5, FY + 0.6, 35]], 40, 38),
  actors: { hero: heldHero(L(24)) }, ...HAT });
S[S.length - 1].focus = 'crowd0';
// green fire up the arm; fingers turn to bone one by one
shot(L(25), { ...IN, aperture: 0.0008, cam: cam(B('fingers') - 0.4 - L(25), [[-5.4, FY + 5.6, 27.4], [2.4, FY + 4.0, 33]], [[-4.8, FY + 5.3, 28.4], [2.4, FY + 3.9, 33]], 44, 42),
  actors: { hero: { ...heldHero(L(25)), faces: [[0, 'scared'], [1.5, 'shocked']] } }, ...HAT });
shot(B('fingers') - 0.4, { ...IN, aperture: 0.0016, focus: 'hand', camObj: 'hand', cam: cam(L(26) - B('fingers') + 0.4, [[-1.6, 0.9, 1.4], [0, -0.1, 0]], [[-1.3, 0.75, 1.15], [0, -0.1, 0]], 36, 34),
  actors: { hero: heldHero(B('fingers') - 0.4) }, ...HAT });
// Pip runs to me; the floor cracks open between us
const PIP_EDGE = [0.6, FY, 12.5];
const heroYell = from => ({ pos: CROWN_STAND, rotY: PI - 0.15, faces: [[0, 'shocked']], keys: [{ t: 0, LeftArm: [-1.2, 0, 0.3], RightArm: [-1.5, 0, -0.1], Head: [-0.2, 0, 0], Torso: [-0.1, 0, 0] }],
  extra(t, p) { p.Head[0] += Math.sin(t * 6) * 0.05; } });
const pipRun = from => ({ pos: [0.5, FY, 2], rotY: 0, scale: 0.88, faces: [[0, 'scared']], walk: { from: B('pipRun') - from, speed: 9, until: B('split') - from, cadence: 13, swing: 1.0 },
  keys: at(from, [{ t: from, Torso: [0.1, 0, 0], LeftArm: [-0.5, 0, 0.3], RightArm: [-0.5, 0, -0.3] }, { t: B('split') + 0.2, Torso: [-0.3, 0, 0], LeftArm: [-0.8, 0, 1.2], RightArm: [-0.8, 0, -1.2], z: -0.4 }]),
  extra(t, p) { const gap = Math.min(1, Math.max(0, t - (B('split') - from))); p.z -= 4.5 * (1 - (1 - gap) ** 3); } });
shot(L(26), { ...IN, aperture: 0.0006, focus: 'pip', cam: cam(B('split') - 0.4 - L(26), [[-2.8, FY + 6.0, 39], [0, FY + 3, 8]], [[-2.4, FY + 5.6, 38], [0, FY + 3, 8]], 42, 40),
  actors: { hero: heroYell(L(26)), pip: pipRun(L(26)), ...crowdAt([[-4, -2, 0, 'scared'], [4, -3, 0, 'scared'], [-1, -7, 0, 'shocked']], 'scared', 0, FY) }, ...HAT });
shot(B('split') - 0.4, { ...IN, aperture: 0, wide: true, cam: cam(L(27) - B('split') + 0.4, [[-30, FY + 9, 14], [0, FY - 1, 12]], [[-28, FY + 10, 13], [0, FY - 1, 12]], 50, 50),
  actors: { hero: heroYell(B('split') - 0.4), pip: pipRun(B('split') - 0.4), ...crowdAt([[-4, -2, 0, 'scared'], [4, -3, 0, 'scared'], [-1, -7, 0, 'shocked']], 'scared', 0, FY) }, ...HAT });
// the island shakes
shot(L(27), { set: 'island', aperture: 0, wide: true, worldCam: true, shakeAmp: 1.6, exposure: 0.55, cam: cam(1.6, [[90, 32, -250], [0, 62, 0]], [[86, 30, -240], [0, 62, 0]], 52, 52), actors: {} });
shot(R(27, 1.6), { ...IN, aperture: 0, wide: true, shakeAmp: 0.5, cam: cam(L(28) - L(27) - 1.6, [[9, FY + 11, 34], [0, FY + 2, -10]], [[8, FY + 11, 32], [0, FY + 2, -12]], 54, 54),
  actors: { hero: { ...heroYell(0), faces: [[0, 'scared']] }, pip: { pos: [0.6, FY, 8], rotY: 0, scale: 0.88, ...MOOD.stumble, idx: 9 }, ...crowdAt([[-4, -2, 0.3, 'stumble'], [4, -3, -0.3, 'stumble'], [-1, -7, 0, 'stumble'], [6, 2, 0.4, 'stumble']], 'stumble', 0, FY) }, ...HAT });
// they run; I can't
shot(L(28), { ...IN, aperture: 0, shakeAmp: 0.35, cam: cam(B('stuck') - L(28), [[-8, FY + 4.5, 22], [0, FY + 3, -20]], [[-7.5, FY + 4.5, 20], [0, FY + 3, -24]], 50, 50),
  actors: { ...runners([[-3, -4, PI + 0.1, 7], [3, -3, PI - 0.1, 7.5], [-6, 0, PI, 6.5], [6, 1, PI - 0.15, 7], [0, -7, PI, 7]], 0),
    pip: { pos: [0.6, FY, 6], rotY: PI - 0.3, scale: 0.88, walk: { from: 0.9, speed: 6, until: 9, cadence: 13 }, faces: [[0, 'crying']], keys: [{ t: 0, Head: [0, PI * 0.6, 0], LeftArm: [-1.2, 0, 0.2], RightArm: [-0.5, 0, -0.3] }] },
    hero: { pos: CROWN_STAND, rotY: PI - 0.15, faces: [[0, 'scared']], keys: [{ t: 0, RightArm: [-1.6, 0, -0.2], LeftArm: [-1.2, 0, 0.3] }] } }, ...HAT });
const stuckHero = from => ({ pos: CROWN_STAND, rotY: PI - 0.15, faces: [[0, 'scared'], [B('feet') - from + 0.4, 'shocked']], keys: [{ t: 0, RightArm: [-1.4, 0, -0.2], LeftArm: [-1.0, 0, 0.3], Torso: [-0.15, 0, 0] }],
  extra(t, p) { const k = Math.sin(t * 5); p.Torso[0] = 0.25 + k * 0.15; p.LeftLeg[0] = -0.15 + k * 0.06; p.RightLeg[0] = 0.1 - k * 0.06; p.LeftArm[0] = -1.6 - k * 0.5; p.RightArm[0] = -1.6 + k * 0.5; p.Head[0] = t > 3 ? 0.55 : 0.1; } });
shot(B('stuck'), { ...IN, aperture: 0.0008, shakeAmp: 0.2, cam: cam(L(29) - B('stuck'), [[-4.6, FY + 4.4, 25.6], [2.6, FY + 2.6, 32.2]], [[-3.4, FY + 2.6, 28.0], [2.6, FY + 0.8, 32.2]], 46, 42),
  actors: { hero: stuckHero(B('stuck')) }, ...HAT });

// ================= 8. PIP SAILS AWAY =================
shot(L(29), { set: 'island', aperture: 0, wide: true, worldCam: true, showShip: true, noEyeFire: true, cam: cam(2.1, [[-25, 93, -62], [-12, 30, -320]], [[-25, 93, -61], [-14, 30, -330]], 34, 34), actors: {}, fogTo: { from: 0, to: 2.1, near: 60, far: 700 } });
shot(R(29, 2.1), { aperture: 0.0010, focus: 'pip', cam: cam(B('night') - L(29) - 2.1, [[2.6, 15.2, -57], [0, 15, -44]], [[3, 17, -76], [0, 15, -44]], 40, 42),
  actors: { pip: { pos: [0.6, QD, -44.6], rotY: PI, scale: 0.88, faces: [[0, 'crying']], keys: [{ t: 0, Head: [-0.25, 0, 0], LeftArm: [-1.4, 0, 0.1], RightArm: [-1.4, 0, -0.1] }, { t: 2.5, Head: [-0.3, 0, 0], LeftArm: [-2.6, 0, 0.6], RightArm: [-1.3, 0, -0.1] }] } },
  fogTo: { from: 0.6, to: B('night') - L(29) - 2.4, near: 2, far: 28 }, fogNear: 50, fogFar: 600 });

// ================= 9. THE NEW SKELETON EMPEROR =================
const HERO_SIT = [0, FY + 3.3, TH[2] + 2.6];
const NIGHT = { ...IN, crown: 'head', hat: 'peg', fist: true };
const emperor = (faces = [[0, 'calm']], extra = {}) => ({ pos: HERO_SIT, rotY: PI, faces, keys: sitKeys({ LeftArm: [-0.75, 0, 0.32], RightArm: [-0.75, 0, -0.32], ...extra }) });
shot(B('night'), { ...NIGHT, aperture: 0.0006, cam: cam(B('whisper') - 0.3 - B('night'), [[0, FY + 6, 30], [0, FY + 7.5, 54]], [[0, FY + 7.2, 41], [0, FY + 8.2, 54]], 42, 38),
  actors: { hero: emperor([[0, 'calm']]) }, brazier: 0.8 });
shot(B('whisper') - 0.3, { ...NIGHT, aperture: 0.0014, cam: cam(L(32) - B('whisper') + 0.3, [[1.0, FY + 9.0, 45.8], [0, FY + 8.9, 55]], [[0.8, FY + 8.9, 47.0], [0, FY + 8.9, 55]], 36, 34),
  actors: { hero: emperor([[0, 'calm'], [1.2, 'worried']], { Head: [0.05, 0.25, 0] }) }, brazier: 0.6 });
const SPY = [-25.5, FY, -61];
shot(L(32), { ...NIGHT, aperture: 0, cam: cam(B('village') - 0.4 - L(32), [[-21.5, FY + 7.2, -47], [-30, FY + 8, -160]], [[-22, FY + 7.0, -50], [-30, FY + 8, -160]], 50, 48),
  actors: { hero: { pos: SPY, rotY: PI, prop: 'spyglass', faces: [[0, 'calm']], keys: [{ t: 0, RightArm: [-2.2, 0, -0.55], LeftArm: [-1.8, 0, 0.6], Head: [-0.05, 0, 0] }] } }, fogFar: 5000, fogNear: 300 });
const EYE = [-26, 93, -68];
shot(B('village') - 0.4, { ...NIGHT, set: 'island', inside: false, spy: true, aperture: 0, worldCam: true, cam: cam(B('flags') - 0.1 - B('village') + 0.4, [EYE, [-240, 14, -1100]], [EYE, [110, 14, -1290]], 7, 7), actors: {}, fogFar: 6000, fogNear: 500, exposure: 1.4 });
shot(B('flags') - 0.1, { ...NIGHT, set: 'island', inside: false, spy: true, aperture: 0, worldCam: true, cam: cam(B('toward') - B('flags') + 0.1, [EYE, [12, 26, -900]], [EYE, [10, 18, -890]], 9, 9), actors: {}, fogFar: 6000, fogNear: 500, exposure: 1.4 });
shot(B('toward'), { ...NIGHT, set: 'island', inside: false, spy: true, aperture: 0, worldCam: true, cam: cam(L(34) - B('toward'), [EYE, [-120, 10, -1250]], [EYE, [-60, 10, -1200]], 15, 14), actors: {}, fogFar: 6000, fogNear: 500, exposure: 1.4 });
shot(L(34), { set: 'island', aperture: 0, wide: true, worldCam: true, cam: cam(B('come') - 0.2 - L(34), [[320, 170, -760], [0, 60, -60]], [[270, 140, -640], [0, 66, -40]], 52, 50), actors: {}, fogFar: 6000, fogNear: 600, exposure: 1.25 });
shot(B('come') - 0.2, { ...NIGHT, aperture: 0.0016, cam: cam(B('card') - B('come') + 0.2, [[0.4, FY + 9.2, 47.0], [0, FY + 9.0, 55]], [[0.3, FY + 9.1, 48.6], [0, FY + 9.0, 55]], 34, 30),
  actors: { hero: emperor([[0, 'calm'], [B('eyesOn') - B('come') + 0.2, 'emperor']]) }, brazier: 0.7 });
shot(B('card'), { set: 'island', aperture: 0, wide: true, worldCam: true, cam: cam(DURATION - B('card'), [[0, 60, -330], [0, 85, 0]], [[0, 70, -440], [0, 85, 0]], 44, 46), actors: {}, fogFar: 6000, fogNear: 600, exposure: 1.2 });

for (let i = 0; i < S.length; i++) S[i].to = i + 1 < S.length ? S[i + 1].from : DURATION + 0.01;
export const SHOTS = S;
