// "Pirates, part 1: The Kraken". Shots are tied to narration lines (LINES) and story beats (BEATS) from timeline.js.
// Coordinates are ship-local: the deck is at y = 6, the bow points to +z, the kraken comes from the +x side.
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
const D = 6;      // deck height

export const WORLD = { deck: D, nestY: 50, net: [7, 12.6, 29.5] };

// ---------------- the kraken ----------------
const UNDER = (bx, bz, dx = 0, dz = 0) => [[bx, -10, bz], [bx - 1 + dx, -8, bz + dz], [bx - 2 + dx, -7, bz + dz], [bx - 3 + dx, -6.5, bz + dz], [bx - 4 + dx, -6.2, bz + dz]];
const pad = (pts, n) => { const o = pts.slice(); while (o.length < n) o.push(o[o.length - 1].slice()); return o; };
const T0_SLAM = [[30, -10, 34], [22, 2, 34], [14, 8.8, 34], [6, 7.4, 33.6], [-2, 7.0, 33]];
const HELIX = []; for (let k = 0; k < 6; k++) { const a = k * 1.9; HELIX.push([1.9 * Math.cos(a), 22 + k * 3.2, 2 + 1.9 * Math.sin(a), 'm']); }
const T1_UP = [[-28, -10, 4], [-22, 4, 3.5], [-14, 14, 3], [-6, 20, 2.6]];
const PIP_CURL = [[36, -10, 37], [29, 9, 35], [3, -1.2, 0, 'p'], [1.3, 0, 0.2, 'p'], [0, 0.15, 1.25, 'p'], [-1.25, 0.3, 0, 'p'], [0, 0.45, -1.25, 'p'], [1.0, 0.6, -0.3, 'p']];
const BRIDGE = [[27, 0, 28], [21, 9.6, 27.5], [13, 9.4, 24], [7, 7.0, 21], [2, 6.8, 20]];   // passes beside the eye, never in front of it
const SINK = 2.6;
export const KRAKEN = {
  head: { pos: [34, 0, 21], y0: -30, y1: 4 },
  skull: [24, 25, 26],            // the face of bones under the water: x, z, size
  fireTargets: [4, 5],
  tentacles: [
    { ph: 0.0, r: 2.0, keys: [{ t: B('rise') - 0.5, pts: UNDER(30, 34), wig: 0.5 }, { t: B('rise') + 2.8, pts: [[30, -10, 34], [26, 10, 34], [24, 30, 33], [22, 50, 32], [18, 68, 31]], wig: 1.2, e: 'out' },
      { t: B('slam') - 0.55, pts: [[30, -10, 34], [27, 12, 34], [28, 36, 34], [25, 58, 33], [16, 70, 32]], wig: 0.6 }, { t: B('slam'), pts: T0_SLAM, wig: 0.1, e: 'in' },
      { t: B('sink'), pts: T0_SLAM, wig: 0.25 }, { t: B('sink') + SINK, pts: UNDER(30, 34), wig: 0.3 }] },
    { ph: 1.3, r: 1.9, keys: [{ t: B('wrap') - 1.2, pts: [...UNDER(-28, 4, 2), ...Array(5).fill([-24, -9, 4])], wig: 0.3 }, { t: B('wrap') - 0.2, pts: [...T1_UP, [-2, 22, 2.4], [0, 24, 2.2], ...Array(4).fill([2, 26, 2])], wig: 0.8 },
      { t: B('wrap') + 1.3, pts: [...T1_UP, ...HELIX], wig: 0.15 }, { t: B('sink'), pts: [...T1_UP, ...HELIX], wig: 0.15 },
      { t: B('sink') + SINK, pts: [...UNDER(-28, 4, 2), ...Array(5).fill([-24, -9, 4])], wig: 0.2 }] },
    { ph: 2.1, r: 1.6, keys: [{ t: B('pip') - 3.0, pts: pad(UNDER(36, 37), 8), wig: 0.4 }, { t: B('pip') - 1.6, pts: PIP_CURL, wig: 0.5 }, { t: B('drop'), pts: PIP_CURL, wig: 0.5 },
      { t: B('drop') + 0.8, pts: [[36, -10, 37], [29, 8, 35], [23, 16, 31], [19, 24, 29], [18, 30, 30], [19, 33, 30], [21, 34, 30], [23, 33, 30]], wig: 1.5 },
      { t: B('sink'), pts: [[36, -10, 37], [29, 8, 35], [25, 14, 31], [23, 20, 29], [22, 24, 30], [22, 26, 30], [23, 27, 30], [24, 27, 30]], wig: 1.2 },
      { t: B('sink') + SINK, pts: pad(UNDER(36, 37), 8), wig: 0.3 }] },
    { ph: 3.3, r: 2.3, keys: [{ t: B('head') - 0.2, pts: UNDER(28, 23), wig: 0.3 }, { t: B('head') + 1.6, pts: [[27, 0, 28], [23, 14, 28], [16, 21, 26], [10, 19, 22], [5, 15, 20]], wig: 0.6, e: 'out' },
      { t: B('head') + 2.3, pts: BRIDGE, wig: 0.05, e: 'in' }, { t: B('sink'), pts: BRIDGE, wig: 0.05 }, { t: B('sink') + SINK, pts: UNDER(28, 23), wig: 0.3 }] },
    { ph: 4.2, r: 2.0, keys: [{ t: B('slam') - 0.8, pts: UNDER(34, -6), wig: 0.3 }, { t: B('slam') + 2.0, pts: [[34, -10, -6], [31, 6, -6], [30, 20, -5], [28, 32, -4], [25, 40, -3]], wig: 1.6, e: 'out' },
      { t: B('sink'), pts: [[34, -10, -6], [31, 6, -6], [30, 20, -5], [28, 32, -4], [25, 40, -3]], wig: 2.0 }, { t: B('sink') + SINK, pts: UNDER(34, -6), wig: 0.3 }] },
    { ph: 5.0, r: 2.0, keys: [{ t: B('slam') - 0.6, pts: UNDER(-32, 24), wig: 0.3 }, { t: B('slam') + 2.4, pts: [[-32, -10, 24], [-29, 6, 24], [-28, 18, 23], [-25, 28, 22], [-21, 34, 22]], wig: 1.6, e: 'out' },
      { t: B('sink'), pts: [[-32, -10, 24], [-29, 6, 24], [-28, 18, 23], [-25, 28, 22], [-21, 34, 22]], wig: 2.0 }, { t: B('sink') + SINK, pts: UNDER(-32, 24), wig: 0.3 }] },
  ],
};

// ---------------- helpers ----------------
const idle = { Head: [0, 0, 0], LeftArm: [0, 0, 0.06], RightArm: [0, 0, -0.06] };
const MOOD = {
  idle: { faces: [[0, 'happy']], keys: [{ t: 0, ...idle }], extra(t, p, i) { p.Head[1] += Math.sin(t * 0.8 + i) * 0.25; } },
  chat: { faces: [[0, 'curious']], keys: [{ t: 0, ...idle }], extra(t, p, i) { p.RightArm[0] = -0.5 - Math.abs(Math.sin(t * 2 + i)) * 0.5; p.Head[1] += Math.sin(t * 1.3 + i) * 0.2; } },
  cheer: { faces: [[0, 'cheer']], keys: [{ t: 0, Head: [-0.25, 0, 0], LeftArm: [-0.3, 0, 2.5], RightArm: [-0.3, 0, -2.5] }],
    extra(t, p, i) { p.y += Math.abs(Math.sin(t * 7 + i * 1.7)) * 0.5; p.LeftArm[2] += Math.sin(t * 9 + i) * 0.3; p.RightArm[2] -= Math.sin(t * 9 + i) * 0.3; } },
  lift: { faces: [[0, 'cheer']], keys: [{ t: 0, Head: [-0.4, 0, 0], LeftArm: [-2.9, 0, 0.2], RightArm: [-2.9, 0, -0.2] }], extra(t, p, i) { p.y += Math.sin(t * 5 + i) * 0.08; } },
  shocked: { faces: [[0, 'shocked']], keys: [{ t: 0, Head: [-0.45, 0, 0], LeftArm: [-0.3, 0, 2.2], RightArm: [-0.3, 0, -2.2] }] },
  scared: { faces: [[0, 'scared']], keys: [{ t: 0, Head: [-0.3, 0, 0], LeftArm: [-1.2, 0, 0.5], RightArm: [-1.2, 0, -0.5], Torso: [-0.08, 0, 0] }],
    extra(t, p, i) { p.Head[1] += Math.sin(t * 2 + i) * 0.15; } },
  duck: { faces: [[0, 'scared']], keys: [{ t: 0, Head: [0.4, 0, 0], LeftArm: [-2.6, 0, -0.6], RightArm: [-2.6, 0, 0.6], Torso: [0.5, 0, 0], y: -0.6 }] },
  still: { faces: [[0, 'shocked']], keys: [{ t: 0, Head: [-0.1, 0, 0], LeftArm: [-0.15, 0, 0.1], RightArm: [-0.15, 0, -0.1] }] },
  look: { faces: [[0, 'worried']], keys: [{ t: 0, Head: [0.2, 0, 0], LeftArm: [-0.2, 0, 0.1], RightArm: [-0.2, 0, -0.1] }] },
};
function crowd(list, mood, start = 0) {      // list of [x, z, rotY]
  const out = {};
  list.forEach(([x, z, r, m], i) => { out['crowd' + (start + i)] = { pos: [x, D, z], ground: true, rotY: r, ...MOOD[m || mood], idx: i }; });
  return out;
}
function walkers(list, start = 0) {           // [x, z, rotY, speed]
  const out = {};
  list.forEach(([x, z, r, sp], i) => { out['crowd' + (start + i)] = { pos: [x, D, z], ground: true, rotY: r, walk: { speed: sp, until: 99 }, faces: [[0, i % 2 ? 'happy' : 'curious']], keys: [{ t: 0, ...idle }], idx: i }; });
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
const NEST = { pos: [0.3, 50, 3.5], rotY: 0, mast: true };
const at = (from, keysAbs) => keysAbs.map(k => ({ ...k, t: k.t - from }));   // keys in film time -> shot time

// Pip, before / while held / falling into the net (film time, positions in ship space)
const HOLD = [16, 17.5, 28];
function pip(from, extra = {}) {
  const P0 = [10.5, D, 26.5];
  const fall = B('net') - B('drop'), dz = WORLD.net[2] - HOLD[2], dx = WORLD.net[0] - HOLD[0], dy = WORLD.net[1] + 0.2 - HOLD[1];
  const keys = [{ t: 0, ...idle }, { t: B('pip') - 2.2, ...idle },
    { t: B('pip') - 0.3, x: 0, y: HOLD[1] - D, z: 0, rotX: 0.2 },
  ];
  // in film time; root offsets relative to P0 projected into Pip's frame (rotY = -PI/2 faces -x towards the ship's middle)
  const off = ([x, y, z]) => ({ x: (z - P0[2]) / 0.88, y: (y - P0[1]) / 0.88, z: -(x - P0[0]) / 0.88 });
  const hold = off(HOLD);
  const K = [{ t: -10, ...idle, LeftArm: [-0.4, 0, 0.3], RightArm: [-0.4, 0, -0.3] }, { t: B('pip') - 1.7, ...idle },
    { t: B('pip') - 0.2, ...hold, LeftArm: [-0.6, 0, 1.6], RightArm: [-0.6, 0, -1.6], LeftLeg: [-0.5, 0, 0.2], RightLeg: [0.3, 0, -0.2], e: 'io' },
    { t: B('drop'), ...hold, LeftArm: [-0.6, 0, 1.9], RightArm: [-0.6, 0, -1.9], LeftLeg: [-0.4, 0, 0.2], RightLeg: [0.3, 0, -0.2] }];
  for (let k = 1; k <= 6; k++) { const u = k / 6, p = [HOLD[0] + dx * u, HOLD[1] + dy * u + 4 * Math.sin(PI * u), HOLD[2] + dz * u];
    K.push({ t: B('drop') + fall * u, ...off(p), LeftArm: [-0.4, 0, 2.6], RightArm: [-0.4, 0, -2.6], LeftLeg: [-0.6, 0, 0.3], RightLeg: [-0.6, 0, -0.3], rotX: -u * 0.6, e: 'lin' }); }
  const lay = off([WORLD.net[0] - 1.5, WORLD.net[1] - 1.6, WORLD.net[2]]);
  K.push({ t: B('net') + 0.3, ...lay, LeftArm: [-0.2, 0, 1.2], RightArm: [-0.2, 0, -1.2], LeftLeg: [-0.3, 0, 0.3], RightLeg: [-0.3, 0, -0.3], rotX: -1.45 });
  K.push({ t: B('net') + 3, ...lay, LeftArm: [-0.2, 0, 1.2], RightArm: [-0.2, 0, -1.2], rotX: -1.45 });
  return { pip: { pos: P0, ground: true, rotY: -PI / 2, scale: 0.88, faces: [[-99, 'happy'], [B('pip') - 1.7 - from, 'scared'], [B('net') + 0.4 - from, 'shocked'], [B('net') + 1.6 - from, 'happy']],
    keys: at(from, K), extra(t, p) { const ft = t + from; if (ft > B('pip') - 0.3 && ft < B('drop')) { p.LeftLeg[0] += Math.sin(ft * 14) * 0.5; p.RightLeg[0] -= Math.sin(ft * 14) * 0.5; } }, ...extra } };
}

// ================= 1. THE DRIFTWOOD =================
const VILLAGE_WALK = [[-1.5, -14, 0, 1.2], [1.6, -2, PI, 1.0], [-0.8, 6, 0, 0.9], [2.0, 12, PI, 1.1], [-2.2, -24, 0, 1.3], [0.9, 18, PI, 0.8]];
const MARKET = [[-4.5, 29.5, PI * 0.95, 'chat'], [-7.8, 30.5, PI * 0.8, 'idle'], [4.2, 35, -0.2 + PI, 'chat'], [7.6, 34.6, PI * 1.1, 'idle'], [-2.5, 38.5, PI * 0.9, 'chat'], [-6.8, 38.5, PI * 0.6, 'idle'], [1, 32, PI, 'idle']];
shot(0, { aperture: 0, wide: true, cam: [{ t: 0, pos: [-70, 80, -150], look: [0, 6, 60], fov: 50 }, { t: 5.6, pos: [-52, 58, -110], look: [0, 8, 40], fov: 48 }],
  actors: { ...walkers(VILLAGE_WALK), ...crowd(MARKET, 'idle', 6) } });
shot(L(2), { aperture: 0, wide: true, cam: [{ t: 0, pos: [46, 24, 86], look: [0, 12, 0], fov: 46 }, { t: 3.2, pos: [40, 20, 70], look: [0, 12, -4], fov: 46 }],
  actors: { ...walkers(VILLAGE_WALK), ...crowd(MARKET, 'idle', 6) } });
shot(R(2, 3.2), { cam: [{ t: 0, pos: [17, 26, 32], look: [0, 7, 4], fov: 50 }, { t: 3.0, pos: [16, 24, 28], look: [0, 7, 2], fov: 50 }],
  actors: { ...walkers([[-1.4, 14, PI, 1.0], [1.5, 2, 0, 1.1], [-0.6, -6, PI, 0.9], [1.0, 20, PI, 1.2], [2.2, -14, 0, 1.0], [-2.0, 8, 0, 0.9]]), ...crowd([[3.5, 21, -PI / 2, 'chat'], [3.5, 19.5, -PI / 2, 'idle'], [-3.6, 4, PI / 2, 'chat'], [-3.6, 5.5, PI / 2, 'idle']], 'chat', 6) } });
shot(L(3), { cam: [{ t: 0, pos: [1.6, 7.6, 22.5], look: [-4, 13, 4], fov: 52 }, { t: 2.0, pos: [1.2, 7.4, 20.5], look: [-4, 13, 2], fov: 52 }],
  actors: { ...walkers([[1.4, 10, PI, 0.9], [-1.2, 4, 0, 1.0], [0.5, -4, 0, 1.1]]), ...crowd([[-3.7, 16, PI / 2, 'chat'], [-3.8, 8.5, PI / 2, 'idle']], 'chat', 3) } });
shot(R(3, 2.0), { cam: [{ t: 0, pos: [9.2, 9.6, 21.5], look: [-1, 7, 34], fov: 48 }, { t: 1.8, pos: [8.6, 9.4, 23], look: [-1, 7, 35], fov: 48 }],
  actors: crowd(MARKET, 'chat') });
shot(R(3, 3.8), { aperture: 0.0012, cam: [{ t: 0, pos: [-1.5, 7.4, 4.2], look: [1.6, 6.6, 10.6], fov: 40 }, { t: 1.8, pos: [-1.4, 7.3, 4.8], look: [1.6, 6.6, 10.6], fov: 40 }], focus: null,
  actors: {} });
// the crow's nest
shot(L(4), { aperture: 0, cam: [{ t: 0, pos: [8, 59, 19], look: [0, 52, 2], fov: 40 }, { t: 2.6, pos: [7, 57.5, 16], look: [0, 52.5, 2], fov: 40 }],
  actors: { hero: { ...NEST, faces: [[0, 'happy']], keys: [{ t: 0, ...idle, LeftArm: [-1.2, 0, 0.4], RightArm: [-1.2, 0, -0.4] }, { t: 2, Head: [-0.15, 0.3, 0], LeftArm: [-1.2, 0, 0.4], RightArm: [-1.2, 0, -0.4] }] } } });
shot(R(4, 2.6), { cam: [{ t: 0, pos: [6.5, 55.5, 13.5], look: [0.8, 53, 3], fov: 40 }, { t: 2.4, pos: [6, 55.3, 12.5], look: [0.8, 53, 3], fov: 40 }],
  actors: { hero: { ...NEST, faces: [[0, 'proud']], keys: [{ t: 0, ...idle }, { t: 0.9, LeftArm: [-1.0, 0, 1.6], Head: [-0.25, 0, 0.1] }, { t: 2.3, LeftArm: [-1.0, 0, 1.7], Head: [-0.2, 0.2, 0] }] } } });

// ================= 2. THE SEA GOES FLAT =================
shot(L(5), { aperture: 0, cam: [{ t: 0, pos: [11.8, 10.8, 2], look: [60, 3, 40], fov: 48 }, { t: 1.8, pos: [11.8, 10.6, 3], look: [60, 3, 44], fov: 48 }],
  actors: crowd([[10.4, 4, PI / 2, 'look'], [10.6, 6.5, PI / 2 - 0.3, 'look']], 'look') });
shot(B('gulls') - 0.15, { aperture: 0, cam: [{ t: 0, pos: [-6, 22, -16], look: [2, 44, 12], fov: 58 }, { t: 2.4, pos: [-6, 21, -18], look: [4, 48, 12], fov: 60 }], actors: {} });
shot(L(6), { aperture: 0, wide: true, cam: [{ t: 0, pos: [44, 95, -60], look: [10, 0, 20], fov: 50 }, { t: 2.1, pos: [44, 110, -70], look: [10, 0, 20], fov: 52 }], actors: {} });
// the bell
const yank = (t0, n, per = 0.33) => { const k = []; for (let i = 0; i < n; i++) { k.push({ t: t0 + i * per, LeftArm: [-1.3, 0, 2.3], RightArm: [-1.6, 0, -0.4], Torso: [-0.05, 0, 0], Head: [-0.3, 0, 0] }, { t: t0 + i * per + per * 0.5, LeftArm: [-0.8, 0, 1.2], RightArm: [-0.9, 0, -0.5], Torso: [0.12, 0, 0], Head: [-0.15, 0, 0], e: 'out' }); } return k; };
shot(L(7), { cam: [{ t: 0, pos: [-4.5, 55.5, 13], look: [0.8, 53, 3], fov: 42 }, { t: 2.8, pos: [-4, 55.3, 12], look: [0.8, 53, 3], fov: 40 }], shake: [{ t: 0.2, dur: 2.6, amp: 0.05 }],
  actors: { hero: { ...NEST, rotY: 0.35, faces: [[0, 'scared'], [1.2, 'fierce']], keys: [{ t: 0, ...idle }, ...yank(0.1, 9)] } } });

// ================= 3. THE KRAKEN RISES =================
shot(L(8), { aperture: 0, wide: true, cam: [{ t: 0, pos: [62, 12, 78], look: [8, 34, 18], fov: 58 }, { t: 3.9, pos: [58, 14, 72], look: [8, 40, 18], fov: 60 }],
  actors: { hero: { ...NEST, faces: [[0, 'shocked']], keys: [{ t: 0, Head: [-0.4, 0.4, 0], LeftArm: [-0.5, 0, 0.9], RightArm: [-0.5, 0, -0.9] }] } } });
shot(L(9), { wide: true, aperture: 0, shake: [{ t: B('slam') - L(9), dur: 1.2, amp: 0.7 }], lurch: true,
  cam: [{ t: 0, pos: [-10, 24, 12], look: [2, 8, 33], fov: 56 }, { t: 2.4, pos: [-9, 22, 14], look: [2, 7, 33], fov: 56 }],
  actors: { ...crowd(MARKET.slice(0, 5), 'chat'), ...runners([[-2, 26, PI, 3.5], [2, 30, PI, 3.0]], 5) } });
shot(R(9, 2.4), { aperture: 0.001, cam: [{ t: 0, pos: [2.5, 7.4, 26], look: [0, 6.4, 36], fov: 46 }, { t: 2.4, pos: [2.4, 7.3, 26.5], look: [0, 6.4, 36], fov: 46 }], focus: null,
  actors: { ...runners([[-2.5, 27, PI, 4.5], [2.5, 29, PI, 4.0], [0.5, 31, PI, 4.8]]) } });
// the captain
shot(L(10), { cam: [{ t: 0, pos: [3, 9.5, -16], look: [0, 8.5, -28], fov: 46 }, { t: 2.4, pos: [2.5, 9.2, -17.5], look: [0, 8.5, -24], fov: 46 }],
  actors: { captain: { pos: [2.0, D, -29.6], ground: true, rotY: 0, walk: { speed: 4.2, until: 2.0, cadence: 11, swing: 0.9 }, faces: [[0, 'fierce']],
    keys: [{ t: 0, RightArm: [-0.4, 0, -0.1] }, { t: 0.6, RightArm: [-3.0, 0, -0.15], Head: [-0.1, 0, 0] }, { t: 2.4, RightArm: [-3.0, 0, -0.15], Head: [-0.2, 0, 0] }] },
    ...runners([[-2, -20, 0, 3.0], [2.2, -14, 0, 3.4]]) } });
shot(R(10, 2.4), { cam: [{ t: 0, relLive: 'captain', pos: [1.2, 5.6, 6.2], look: [0, 5.2, 0], fov: 40 }, { t: 2.0, relLive: 'captain', pos: [1.0, 5.4, 5.4], look: [0, 5.3, 0], fov: 40 }], shake: [{ t: 0.6, dur: 0.5, amp: 0.05 }],
  actors: { captain: { pos: [2.6, D, -21.2], ground: true, rotY: 0, faces: [[0, 'fierce']], keys: [{ t: 0, RightArm: [-3.0, 0, -0.15], Head: [-0.2, 0, 0] }, { t: 0.6, RightArm: [-2.5, 0, -0.6], Head: [-0.35, 0, 0], Torso: [-0.1, 0, 0] }, { t: 2.0, RightArm: [-2.7, 0, -0.5], Head: [-0.3, 0, 0] }] } } });
// cannons
shot(L(11), { aperture: 0, cam: [{ t: 0, pos: [32, 10, -44], look: [11, 8.5, -4], fov: 46 }, { t: 1.0, pos: [32, 10.2, -43], look: [11, 8.7, -4], fov: 46 }], shake: [{ t: 0.25, dur: 1.0, amp: 0.25 }],
  actors: { ...crowd([[6.6, -21, PI / 2, 'duck'], [6.4, -11, PI / 2, 'duck']], 'duck') } });
shot(R(11, 1.0), { aperture: 0, cam: [{ t: 0, pos: [12, 12, -16], look: [30, 17, -5], fov: 50 }, { t: 3.4, pos: [12, 12.5, -15], look: [30, 19, -5], fov: 52 }], actors: {} });
shot(R(11, 4.4) - 0.4, { aperture: 0, cam: [{ t: 0, pos: [-13, 9, -2], look: [-28, 20, 22], fov: 48 }, { t: 0.9, pos: [-13, 9, -1.5], look: [-28, 20, 22], fov: 48 }], actors: {} });

// ================= 4. THE MAST =================
shot(L(12), { aperture: 0, wide: true, cam: [{ t: 0, pos: [-34, 22, -22], look: [-4, 28, 2], fov: 54 }, { t: 2.5, pos: [-32, 24, -20], look: [-2, 30, 2], fov: 54 }],
  actors: { hero: { ...NEST, faces: [[0, 'scared']], keys: [{ t: 0, Head: [0.4, 0, 0], LeftArm: [-1.3, 0, 0.4], RightArm: [-1.3, 0, -0.4] }] } } });
shot(L(13), { aperture: 0, wide: true, shake: [{ t: 0.3, dur: 1.6, amp: 0.4 }], cam: [{ t: 0, pos: [8, 40, 72], look: [-8, 36, 2], fov: 50 }, { t: 1.9, pos: [8, 38, 66], look: [-14, 36, 2], fov: 52 }],
  actors: { hero: { ...NEST, faces: [[0, 'scared']], keys: [{ t: 0, LeftArm: [-1.5, 0, 0.4], RightArm: [-1.5, 0, -0.4] }] } } });
shot(R(13, 1.9), { aperture: 0, worldCam: false, cam: [{ t: 0, pos: [-31, 48, 13], look: [-25, 42.6, 3.4], fov: 44 }, { t: 1.9, pos: [-31.5, 47.5, 12], look: [-25, 42.4, 3.4], fov: 44 }],
  actors: { hero: { ...NEST, faces: [[0, 'scared']], keys: [{ t: 0, Head: [0.35, 0, 0], LeftArm: [-1.6, 0, 0.3], RightArm: [-1.6, 0, -0.3], Torso: [0.1, 0, 0] }],
    extra(t, p) { p.Head[1] += Math.sin(t * 3) * 0.3; } } } });
// the swing: from the tipped nest across the deck into the foresail (a pendulum from the foremast top)
const ANCHOR = [0, 56, 24.4];
function swing(u) {
  const S0 = [-25.6, 41.8, 3.4], S1 = [-1.6, 20.6, 23.4];
  const a = S0.map((v, i) => v - ANCHOR[i]), b = S1.map((v, i) => v - ANCHOR[i]), ra = Math.hypot(...a), rb = Math.hypot(...b);
  const na = a.map(v => v / ra), nb = b.map(v => v / rb), om = Math.acos(na.reduce((s, v, i) => s + v * nb[i], 0));
  const k1 = Math.sin((1 - u) * om) / Math.sin(om), k2 = Math.sin(u * om) / Math.sin(om), r = ra + (rb - ra) * u;
  return na.map((v, i) => ANCHOR[i] + (v * k1 + nb[i] * k2) * r - (i === 1 ? 2.3 : 0));   // hands on the rope, body below
}
const SW0 = swing(0), SWT = B('sail') - B('jump');
const swingKeys = (from) => { const K = [{ t: 0, LeftArm: [-3.0, 0, 0.1], RightArm: [-3.0, 0, -0.1], LeftLeg: [-0.4, 0, 0], RightLeg: [-0.2, 0, 0] }];
  for (let k = 0; k <= 8; k++) { const u = k / 8, p = swing(ease3(u)); K.push({ t: B('jump') + SWT * u - from, ...loc(p[0] - SW0[0], p[2] - SW0[2], 0.85), y: p[1] - SW0[1], LeftArm: [-3.0, 0, 0.1], RightArm: [-3.0, 0, -0.1], LeftLeg: [-0.9 * Math.sin(PI * u), 0, 0], RightLeg: [-1.2 * Math.sin(PI * u), 0, 0], e: 'lin' }); }
  const last = swing(1); K.push({ t: B('sail') + 0.5 - from, ...loc(last[0] - SW0[0], last[2] - SW0[2] - 0.4, 0.85), y: last[1] - SW0[1] - 1, LeftArm: [-2.6, 0, 0.6], RightArm: [-2.6, 0, -0.6] });
  K.push({ t: B('sail') + 1.3 - from, ...loc(last[0] - SW0[0] - 0.3, last[2] - SW0[2] - 1.0, 0.85), y: D - SW0[1], LeftArm: [-0.5, 0, 0.8], RightArm: [-0.5, 0, -0.8], Torso: [0.3, 0, 0], e: 'in' });
  return K; };
const loc = (dx, dz, r) => ({ x: dx * Math.cos(r) - dz * Math.sin(r), z: dx * Math.sin(r) + dz * Math.cos(r) });
function ease3(u) { return u < 0.5 ? 2 * u * u : 1 - 2 * (1 - u) * (1 - u); }
shot(L(14), { aperture: 0, swingRope: ANCHOR, cam: [{ t: 0, relLive: 'hero', relY: true, pos: [-7, 2.5, 7], look: [0, 2, 0], fov: 52 }, { t: B('sail') - L(14), relLive: 'hero', relY: true, pos: [-8, 3, 6], look: [0, 1.5, 0], fov: 54 }],
  actors: { hero: { pos: SW0, rotY: 0.85, faces: [[0, 'scared'], [B('jump') - L(14) - 0.3, 'fierce']], keys: [{ t: 0, LeftArm: [-1.6, 0, 0.3], RightArm: [-1.6, 0, -0.3] }, { t: B('jump') - L(14) - 0.4, LeftArm: [-3.0, 0, 0.1], RightArm: [-2.8, 0, -0.2] }, ...swingKeys(L(14)).slice(1)] } } });
shot(B('sail') - 0.5, { aperture: 0, swingRope: ANCHOR, shake: [{ t: 0.5, dur: 0.6, amp: 0.3 }], cam: [{ t: 0, pos: [-9, 19, 12], look: [-1.5, 18, 23.5], fov: 54 }, { t: 2.0, pos: [-9, 15, 13], look: [-1.5, 12, 23.5], fov: 54 }],
  actors: { hero: { pos: SW0, rotY: 0.85, faces: [[0, 'fierce'], [0.6, 'shocked']], keys: swingKeys(B('sail') - 0.5) } } });
// Pip
const HD = [-1.9, D, 22.2];
shot(L(15), { cam: [{ t: 0, relLive: 'hero', pos: [1.0, 3.2, 5.5], look: [0, 4.8, 0], fov: 40 }, { t: 2.6, relLive: 'hero', pos: [0.9, 3.0, 4.8], look: [0, 5.0, 0], fov: 40 }],
  actors: { hero: { pos: HD, ground: true, rotY: 1.15, faces: [[0, 'shocked']], keys: [{ t: 0, Head: [0.3, 0, 0], Torso: [0.3, 0, 0], LeftArm: [-0.6, 0, 0.6], RightArm: [-0.6, 0, -0.6] }, { t: 1.0, Head: [-0.5, -0.2, 0], Torso: [0, 0, 0], LeftArm: [-0.3, 0, 0.5], RightArm: [-0.3, 0, -0.5] }] }, ...pip(L(15)) } });
shot(R(15, 2.6), { aperture: 0.0008, cam: [{ t: 0, pos: [3, 11, 20], look: [16, 18.5, 28], fov: 46 }, { t: 2.9, pos: [4, 11.5, 21], look: [16, 19, 28], fov: 44 }], focus: 'pip',
  actors: { ...pip(R(15, 2.6)) } });

// ================= 5. THE EYE =================
shot(L(16), { aperture: 0, wide: true, shake: [{ t: 0.2, dur: 2.4, amp: 0.3 }], cam: [{ t: 0, pos: [-10, 26, 52], look: [30, 4, 21], fov: 56 }, { t: 1.7, pos: [-8, 24, 50], look: [30, 6, 21], fov: 56 }],
  actors: { ...pip(L(16)) } });
shot(R(16, 1.7), { aperture: 0, cam: [{ t: 0, pos: [11.5, 10.5, 12], look: [22, 7.8, 21], fov: 50 }, { t: 1.8, pos: [11.8, 10.3, 12.6], look: [22, 7.8, 21], fov: 48 }],
  actors: { hero: { pos: [9.2, D, 24.4], ground: true, rotY: PI / 2 - 0.3, faces: [[0, 'shocked']], keys: [{ t: 0, Head: [-0.1, 0, 0], LeftArm: [-0.2, 0, 0.3], RightArm: [-0.2, 0, -0.3] }] } } });
shot(L(17), { aperture: 0, cam: [{ t: 0, pos: [15, 8.6, 15.5], look: [23, 7.6, 21], fov: 42 }, { t: 3.6, pos: [16.8, 8.2, 16.6], look: [23, 7.6, 21], fov: 38 }], actors: {} });
shot(L(18), { cam: [{ t: 0, relLive: 'hero', pos: [1.6, 4.9, 4.8], look: [0, 4.9, 0], fov: 38 }, { t: 1.6, relLive: 'hero', pos: [1.4, 4.9, 4.4], look: [0, 4.9, 0], fov: 38 }], greenBoost: 0.5,
  actors: { hero: { pos: [9.2, D, 24.4], ground: true, rotY: PI / 2 - 0.3, faces: [[0, 'worried'], [0.9, 'determined']], keys: [{ t: 0, Head: [0.1, 0, 0] }, { t: 0.9, Head: [-0.05, 0, 0] }] } } });

// ================= 6. THE HARPOON =================
shot(L(19), { cam: [{ t: 0, pos: [11, 10, -21], look: [3.4, 8.2, -29], fov: 44 }, { t: 2.4, pos: [10.6, 9.9, -21.5], look: [3.2, 8.2, -29], fov: 44 }],
  actors: { hero: { pos: [3.6, D, -24.4], ground: true, rotY: PI, walk: { speed: 3.2, until: 0.9, cadence: 11, swing: 0.9 }, faces: [[0, 'determined']],
    keys: [{ t: 0, ...idle }, { t: 0.55, ...idle }, { t: B('grab') - L(19), RightArm: [-2.3, 0, 0.1], LeftArm: [-2.0, 0, -0.1] }, { t: B('grab') - R(19, 0.5), RightArm: [-1.1, 0, -0.1], LeftArm: [-1.0, 0, 0.2], rotY: 0 },
      { t: 2.2, RightArm: [-1.1, 0, -0.1], LeftArm: [-1.0, 0, 0.2], rotY: PI }] } } });
// up the tentacle
const RUN0 = [3, 7.7, 20.3], PATH = [[0, 0, 0], [5, 0.9, -1.2], [10, 3.2, -3.7], [14, 3.7, -5.5], [16, 3.6, -6.4]];
const runKeys = from => PATH.map(([dz, dy, dx], i) => ({ t: B('run') + i * 0.85 - from, z: dz, y: dy, x: dx, Torso: [0.25, 0, 0], RightArm: [-1.4, 0, -0.1], LeftArm: [-0.8, 0, 0.6 + (i % 2) * 0.6], rotZ: i === 2 ? 0.15 : i === 3 ? -0.12 : 0, e: 'lin' }));
const runDef = from => ({ pos: RUN0, rotY: PI / 2, walk: { speed: 0, until: B('run') + 3.4 - from, cadence: 12, swing: 0.9 }, faces: [[0, 'fierce'], [B('run') + 1.7 - from, 'scared'], [B('run') + 2.2 - from, 'fierce']],
  keys: [{ t: -5, Torso: [0.25, 0, 0], RightArm: [-1.4, 0, -0.1] }, ...runKeys(from)] });
shot(L(20), { cam: [{ t: 0, pos: [-6, 13, 16], look: [12, 10, 23.5], fov: 50 }, { t: 1.9, pos: [0, 14, 16.5], look: [17, 11, 25.5], fov: 50 }], actors: { hero: runDef(L(20)) } });
shot(R(20, 1.9), { aperture: 0, cam: [{ t: 0, pos: [9, 16, 11], look: [16, 10.5, 25], fov: 52 }, { t: 1.6, pos: [10, 16, 12], look: [18, 10.5, 25.5], fov: 52 }], actors: { hero: runDef(R(20, 1.9)) } });
// the stab
const TOP = [19, 11.3, 26.7], STAB_ROT = 2.48;   // standing on the tentacle beside the eye, facing it
shot(L(21), { aperture: 0, cam: [{ t: 0, pos: [12, 11.5, 8.5], look: [22.3, 10.2, 25], fov: 54 }, { t: B('stab') - L(21), pos: [12.6, 11.3, 9.3], look: [22.3, 10, 24.6], fov: 52 }],
  shake: [{ t: B('stab') - L(21), dur: 0.5, amp: 0.15 }],
  actors: { hero: { pos: TOP, rotY: STAB_ROT, faces: [[0, 'fierce']], keys: [{ t: 0, Torso: [0.1, 0, 0], RightArm: [-1.3, 0, -0.1], LeftArm: [-0.6, 0, 0.5] },
    { t: 1.1, Torso: [-0.15, 0, 0], RightArm: [-3.0, 0, 0.2], LeftArm: [-2.4, 0, -0.3], Head: [-0.15, 0, 0] },
    { t: B('stab') - L(21), Torso: [0.45, 0, 0], RightArm: [-1.1, 0, 0.1], LeftArm: [-1.2, 0, -0.2], Head: [0.1, 0, 0], z: 0.8, y: -0.3, e: 'in' }] } } });
shot(B('stab') + 0.3, { aperture: 0, shake: [{ t: 0, dur: 0.8, amp: 0.25 }], cam: [{ t: 0, pos: [9, 14, 15], look: [22, 8.5, 23], fov: 50 }, { t: 1.4, pos: [8.5, 14.5, 14.5], look: [22, 8.5, 23], fov: 52 }],
  actors: { hero: { pos: TOP, rotY: STAB_ROT, faces: [[0, 'fierce']], keys: [{ t: 0, Torso: [0.3, 0, 0], RightArm: [-1.2, 0, 0.1], LeftArm: [-1.2, 0, -0.2], z: 0.8, y: -0.3 }, { t: 0.8, Torso: [0.1, 0, 0], RightArm: [-0.4, 0, -0.3], LeftArm: [-0.4, 0, 0.3], z: -0.6, y: -0.3 }] } } });

// ================= 7. THE SCREAM =================
shot(L(22), { aperture: 0, wide: true, shake: [{ t: 0.1, dur: 2.0, amp: 0.6 }], cam: [{ t: 0, pos: [-30, 30, -22], look: [24, 8, 21], fov: 50 }, { t: 1.9, pos: [-28, 28, -18], look: [24, 8, 21], fov: 50 }],
  actors: { ...pip(L(22)) } });
shot(B('windows') - 0.25, { aperture: 0, shake: [{ t: 0.2, dur: 1.0, amp: 0.3 }], cam: [{ t: 0, pos: [1.9, 8.4, 3.5], look: [0, 9.2, 16], fov: 60 }, { t: 1.3, pos: [1.9, 8.2, 4.3], look: [0, 9.2, 16], fov: 60 }],
  actors: crowd([[-2, 10, PI, 'duck'], [1.8, 13, PI, 'duck'], [-1, 17, PI, 'duck']], 'duck') });
shot(L(23), { aperture: 0, cam: [{ t: 0, pos: [-5, 17, 40], look: [10, 15, 28.5], fov: 52 }, { t: B('net') + 1.0 - L(23), pos: [-4, 17, 40], look: [7, 13, 29.5], fov: 48 }], focus: 'pip',
  actors: { ...pip(L(23)) } });
shot(B('net') + 0.7, { cam: [{ t: 0, pos: [1, 17, 38.5], look: [7, 11.5, 29.5], fov: 44 }, { t: 1.6, pos: [1.3, 16.8, 38], look: [7.5, 11.5, 29.5], fov: 44 }], focus: 'pip',
  actors: { ...pip(B('net') + 0.7) } });
shot(L(24), { aperture: 0, wide: true, cam: [{ t: 0, pos: [52, 30, -18], look: [28, 0, 21], fov: 50 }, { t: 3.6, pos: [50, 27, -14], look: [28, -2, 21], fov: 50 }],
  actors: { ...pip(L(24)) } });

// ================= 8. THE CHEER =================
const DECK_CROWD = [[-2.4, 12.6, 0.4], [2.6, 12.4, -0.3], [-0.8, 10.8, 0.1], [1.6, 10.2, -0.2], [-3.0, 8.6, 0.5], [0.4, 8.2, 0], [-3.2, 15.2, 0.9], [3.4, 15.0, -0.9]];
const HERO_C = [0.6, D, 14.5];
shot(L(25), { cam: [{ t: 0, pos: [1.8, 10, 23], look: [0, 8, 10], fov: 46 }, { t: B('cheer') - L(25), pos: [1.8, 9.9, 22.6], look: [0, 8, 10], fov: 46 }],
  actors: { hero: { pos: HERO_C, ground: true, rotY: 0, faces: [[0, 'shocked']], keys: [{ t: 0, ...idle }] }, ...crowd(DECK_CROWD.map(([x, z, r]) => [x, z, r, 'still']), 'still') } });
shot(B('cheer'), { aperture: 0, cam: [{ t: 0, pos: [1.8, 10.4, 23], look: [0, 8.4, 10], fov: 50 }, { t: L(26) - B('cheer'), pos: [1.8, 10.8, 23.3], look: [0, 8.6, 10], fov: 52 }],
  actors: { hero: { pos: HERO_C, ground: true, rotY: 0, ...MOOD.cheer }, ...crowd(DECK_CROWD.map(([x, z, r]) => [x, z, r, 'cheer']), 'cheer') } });
const LIFT = [[-1.1, 13.4, 0, 'lift'], [1.1, 13.4, 0, 'lift'], [0, 12.2, 0, 'lift'], [-2.8, 11.2, 0.5, 'cheer'], [2.8, 11.2, -0.5, 'cheer'], [-1.6, 10, 0.2, 'cheer'], [1.8, 9.6, -0.2, 'cheer'], [-3.0, 12, 0.6, 'cheer']];
shot(L(26), { aperture: 0, cam: [{ t: 0, pos: [2, 8, 25], look: [0, 10.5, 13], fov: 50 }, { t: 2.8, pos: [2.2, 7.8, 24.4], look: [0, 11, 13], fov: 50 }],
  actors: { hero: { pos: [0, D + 5.3, 13.2], rotY: 0, faces: [[0, 'starry']], keys: [{ t: 0, LeftLeg: [-1.5, 0, 0.3], RightLeg: [-1.5, 0, -0.3], LeftArm: [-0.3, 0, 2.6], RightArm: [-0.3, 0, -2.6], Head: [-0.3, 0, 0] }],
    extra(t, p) { p.y += Math.sin(t * 5) * 0.15; p.LeftArm[2] += Math.sin(t * 6) * 0.2; p.RightArm[2] -= Math.sin(t * 6) * 0.2; } }, ...crowd(LIFT, 'cheer') } });
shot(R(26, 2.8), { cam: [{ t: 0, relLive: 'pip', pos: [0.4, 4.9, 4.6], look: [0, 4.4, 0], fov: 38 }, { t: 2.2, relLive: 'pip', pos: [0.35, 4.8, 4.2], look: [0, 4.4, 0], fov: 38 }], focus: 'pip',
  actors: { pip: { pos: [2.2, D, 22], ground: true, rotY: PI * 0.85, scale: 0.88, faces: [[0, 'laughcry']], keys: [{ t: 0, Torso: [0.15, 0, 0], LeftArm: [-1.2, 0, 0.6], RightArm: [-0.4, 0, -0.5] }],
    extra(t, p) { p.Torso[0] += Math.abs(Math.sin(t * 9)) * 0.1; p.y += Math.abs(Math.sin(t * 9)) * 0.08; } }, ...crowd([[0, 15, 0.3, 'cheer'], [-2, 14, 0.5, 'cheer']], 'cheer') } });

// ================= 9. THE CAPTAIN =================
const CAP = [10.3, D, 20.2];
shot(L(27), { cam: [{ t: 0, pos: [21, 9.6, 18.5], look: [8, 9.2, 19.5], fov: 42 }, { t: 2.4, pos: [20, 9.6, 18.7], look: [8, 9.2, 19.5], fov: 40 }], focus: 'captain', noSword: true,
  actors: { captain: { pos: CAP, ground: true, rotY: PI / 2 + 0.1, faces: [[0, 'sad']], keys: [{ t: 0, Head: [0.2, 0, 0], LeftArm: [-0.9, 0, 0.1], RightArm: [-0.9, 0, -0.1], Torso: [0.15, 0, 0] }] },
    ...crowd([[1.2, 16, 0.8, 'cheer'], [-1.4, 18.5, 1.2, 'cheer'], [0.4, 13, 0.4, 'cheer']], 'cheer') } });
shot(R(27, 2.4), { aperture: 0.0008, noSword: true, cam: [{ t: 0, pos: [4, 12.5, 24.5], look: [24, 2, 17], fov: 48 }, { t: 2.6, pos: [4.4, 12.3, 24.3], look: [24, 1, 17], fov: 48 }], focus: 'captain',
  actors: { captain: { pos: CAP, ground: true, rotY: PI / 2 + 0.1, faces: [[0, 'sad']], keys: [{ t: 0, Head: [0.25, 0, 0], LeftArm: [-0.9, 0, 0.1], RightArm: [-0.9, 0, -0.1], Torso: [0.15, 0, 0] }] } } });
const HERO_R = [10.0, D, 23.0];
const pairCap = { captain: { pos: CAP, ground: true, rotY: PI / 2 + 0.1, faces: [[0, 'sad']], keys: [{ t: 0, Head: [0.3, 0, 0], LeftArm: [-0.9, 0, 0.1], RightArm: [-0.9, 0, -0.1], Torso: [0.15, 0, 0] }] } };
shot(L(28), { noSword: true, cam: [{ t: 0, pos: [26, 9.6, 21.4], look: [9, 9.2, 21.6], fov: 42 }, { t: 2.4, pos: [25, 9.4, 21.5], look: [9, 9.2, 21.6], fov: 42 }],
  actors: { ...pairCap, hero: { pos: [5.4, D, 23.2], ground: true, rotY: PI / 2, walk: { speed: 2.2, until: 2.0 }, faces: [[0, 'worried']], keys: [{ t: 0, ...idle }, { t: 2.0, ...idle }] } } });
// the water
shot(L(29), { aperture: 0, wide: true, cam: [{ t: 0, pos: [12, 34, 8], look: [26, 0, 24], fov: 52 }, { t: 3.4, pos: [12, 32, 9], look: [26, 0, 24], fov: 52 }], actors: {} });
shot(R(29, 2.6), { aperture: 0, cam: [{ t: 0, pos: [14, 13, 16], look: [26, -2, 26], fov: 48 }, { t: 2.1, pos: [14.5, 12.5, 16.5], look: [26, -2, 26], fov: 48 }], actors: {} });
shot(L(30), { noSword: true, greenBoost: 0.8, cam: [{ t: 0, relLive: 'captain', pos: [1.3, 4.5, 4.4], look: [0, 4.0, 0], fov: 38 }, { t: 2.9, relLive: 'captain', pos: [1.1, 4.4, 3.8], look: [0, 4.0, 0], fov: 38 }], focus: 'captain',
  actors: { captain: { pos: CAP, ground: true, rotY: PI / 2 + 0.1, faces: [[0, 'sad'], [1.0, 'scared']], keys: [{ t: 0, Head: [0.3, 0, 0], Torso: [0.15, 0, 0], LeftArm: [-0.9, 0, 0.1], RightArm: [-0.9, 0, -0.1] }, { t: 1.2, Head: [0.15, 0, 0], Torso: [0.1, 0, 0], LeftArm: [-0.9, 0, 0.1], RightArm: [-0.9, 0, -0.1] }] } } });
// the face of bones
const PAIR = (cf, hf, k = {}) => ({ captain: { pos: CAP, ground: true, rotY: PI / 2 + 0.1, faces: cf, keys: [{ t: 0, Head: [0.3, 0, 0], Torso: [0.15, 0, 0], LeftArm: [-0.9, 0, 0.1], RightArm: [-0.9, 0, -0.1] }] },
  hero: { pos: HERO_R, ground: true, rotY: PI / 2 - 0.1, faces: hf, keys: [{ t: 0, Head: [0.3, 0, 0], Torso: [0.12, 0, 0], LeftArm: [-0.8, 0, 0.1], RightArm: [-0.8, 0, -0.1], ...k }] } });
shot(L(31), { noSword: true, aperture: 0, cam: [{ t: 0, pos: [3, 15, 25], look: [22, 0, 24], fov: 50 }, { t: 2.9, pos: [4, 13.5, 25], look: [22, 0, 24], fov: 50 }],
  actors: PAIR([[0, 'scared']], [[0, 'worried']]) });
shot(L(32), { noSword: true, aperture: 0, cam: [{ t: 0, pos: [16, 17, 16], look: [24, 0, 25], fov: 50 }, { t: B('face') + 1.4 - L(32), pos: [17, 15, 17], look: [24, 0, 25], fov: 50 }], actors: {} });
shot(B('face') + 1.4, { noSword: true, greenBoost: 0.6, cam: [{ t: 0, pos: [21, 8.8, 21.6], look: [10.2, 9.4, 21.6], fov: 40 }, { t: L(33) - B('face') - 1.4, pos: [20, 8.9, 21.6], look: [10.2, 9.4, 21.6], fov: 40 }],
  actors: PAIR([[0, 'scared']], [[0, 'shocked']]) });
shot(L(33), { aperture: 0, cam: [{ t: 0, pos: [22, 40, 17], look: [24, 0, 25], fov: 48 }, { t: 2.9, pos: [22.5, 36, 18], look: [24, 0, 25], fov: 48 }], actors: {} });
shot(L(34), { noSword: true, greenBoost: 0.5, cam: [{ t: 0, relLive: 'hero', pos: [0.8, 4.4, 4.2], look: [0, 3.9, 0], fov: 38 }, { t: 2.9, relLive: 'hero', pos: [0.7, 4.3, 3.7], look: [0, 3.9, 0], fov: 38 }],
  actors: PAIR([[0, 'scared']], [[0, 'scared'], [1.8, 'determined']]) });
shot(L(35), { aperture: 0, cam: [{ t: 0, pos: [13, 18, 13], look: [24, 0, 25], fov: 50 }, { t: 2.8, pos: [14, 16, 14], look: [24, 0, 25], fov: 48 }], actors: {} });
shot(L(36), { aperture: 0, camEase: 'in', cam: [{ t: 0, pos: [22.5, 30, 19], look: [24, 0, 25], fov: 50 }, { t: B('out') - L(36), pos: [23.5, 12, 22.5], look: [24, 0, 25.4], fov: 46 }], actors: {} });
shot(B('out'), { aperture: 0, wide: true, cam: [{ t: 0, pos: [-46, 26, 70], look: [0, 10, 0], fov: 52 }, { t: 6.5, pos: [-52, 30, 80], look: [0, 12, 0], fov: 52 }], noSword: true,
  actors: PAIR([[0, 'scared']], [[0, 'determined']]) });

for (let i = 0; i < S.length; i++) S[i].to = i + 1 < S.length ? S[i + 1].from : DURATION + 0.01;
export const SHOTS = S;
