// "The Spark", 30-second test. Shots are tied to narration lines (LINES) and beats (BEATS) from timeline.js.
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
};
export const ROADS = [[0, 55, -10, 330], [-10, 330, 25, 620], [25, 620, 40, 840], [40, 840, 55, 1100], [55, 1100, 60, 1250],
  [-10, 330, -60, 412], [25, 620, 105, 690], [0, -70, -110, -268]];
export const FOCUS = [[5, 70, 60], [-15, 380, 70], [70, 660, 80], [40, 815, 50], [50, 995, 45], [60, 1225, 40], [-6, 210, 40]];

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
const guardsAt = (fleeAt = null) => Object.fromEntries([[-3.5, 1004], [3.5, 1004], [0, 1008]].map(([dx, gz], i) => ['guard' + i, {
  pos: [50 + dx, 0, gz], rotY: PI, ground: true, faces: [[0, 'neutral']],
  keys: fleeAt === null ? [{ t: 0, RightArm: [-0.25, 0, -0.1], LeftArm: [-0.6, 0, 0.3] }]
    : [{ t: 0, RightArm: [-1.4, 0, -0.1], LeftArm: [-0.6, 0, 0.3] }, { t: fleeAt, RightArm: [-1.4, 0, -0.1] }, { t: fleeAt + 0.4, e: 'out', RightArm: [-0.2, 0, -0.6], LeftArm: [-0.3, 0, 1.6], z: -2.5, Torso: [-0.2, 0, 0] }],
}]));

// 1 "In my town, the sky is made of glass."
shot(0, { cam: [{ t: 0, pos: [20, 50, 132], look: [-12, 2, -170], fov: 50 }, { t: 2.6, pos: [14, 41, 110], look: [-12, 2, -170], fov: 50 }], aperture: 0, wide: true, actors: {} });
// 2 "The evil Emperor sealed us in..." raise, then slam a dome down
shot(L(2) - 0.1, { cam: [{ t: 0, rel: 'emperor', pos: [0.6, 5.0, 10.5], look: [0, 6.0, 0], fov: 44 }, { t: 1.5, rel: 'emperor', pos: [1.2, 5.4, 9.0], look: [0, 6.2, 0], fov: 44 }],
  actors: { emperor: { pos: WORLD.platform, rotY: EMP_ROT, scale: 1.35, mask: true, faces: masked, keys: [
    { t: 0, Head: [0.05, 0, 0], LeftArm: [0, 0, 0.15], RightArm: [-0.3, 0, -0.2] },
    { t: 1.0, e: 'back', Head: [-0.15, 0.1, -0.05], LeftArm: [-0.2, 0, 0.55], RightArm: [-2.75, 0, -0.35], Torso: [-0.06, 0.1, 0] },
    { t: 1.6, Head: [-0.12, 0.1, -0.05], LeftArm: [-0.2, 0, 0.6], RightArm: [-2.8, 0, -0.35], Torso: [-0.06, 0.1, 0] }] } } });
shot(L(2) + 1.4, { slam: true, shake: [{ t: 0.5, dur: 0.6, amp: 0.45 }],
  cam: [{ t: 0, rel: 'emperor', pos: [-2.6, 9.6, -8.5], look: [9, -9, 80], fov: 50 }, { t: 1.8, rel: 'emperor', pos: [-3.0, 10.2, -10.5], look: [9, -8, 80], fov: 52 }],
  actors: { emperor: { pos: WORLD.platform, rotY: EMP_ROT, scale: 1.35, mask: true, faces: masked, keys: [
    { t: 0, Head: [-0.12, 0.1, 0], LeftArm: [-0.2, 0, 0.6], RightArm: [-2.8, 0, -0.35], Torso: [-0.06, 0.1, 0] },
    { t: 0.5, e: 'back', Head: [0.15, 0, 0], LeftArm: [-0.3, 0, 0.4], RightArm: [-1.1, 0, -0.1], Torso: [0.15, 0, 0] },
    { t: 1.2, Head: [-0.4, 0, 0], LeftArm: [-0.4, 0, 1.4], RightArm: [-0.6, 0, -1.4], Torso: [-0.18, 0, 0] }] } } });
// 3 "Everyone told me to hide my glowing hand."
shot(L(3) - 0.1, { cam: [{ t: 0, pos: [-1.2, 3.9, 13], look: [-0.6, 3.0, 4], fov: 44 }, { t: 2.5, pos: [-1.0, 3.8, 11.5], look: [-0.6, 2.9, 4], fov: 44 }],
  actors: { hero: { pos: [0.5, 0, 4], rotY: 0, faces: [[0, 'worried']], keys: [{ t: 0, RightArm: [-0.4, 0, -0.1], Head: [0.4, 0, 0] }, { t: 1.5, RightArm: [-1.1, 0, -0.1], Head: [0.45, -0.2, 0] }] } } });
// 4 "Then one night, I touched the dome..." -> touch
shot(L(4) - 0.1, { townTouch: true, cam: [{ t: 0, pos: [4.6, 4.9, 57.0], look: [8.1, 4.5, 50.4], fov: 44 }, { t: 2.8, pos: [4.2, 4.7, 58.2], look: [8.1, 4.8, 50.4], fov: 46 }],
  actors: { hero: { pos: [8.2, 0, 49.5], rotY: 0, faces: [[0, 'sad'], [B('touch') - L(4) + 0.1, 'shocked']], keys: [
    { t: 0, Head: [0.3, 0, 0], RightArm: [0, 0, -0.06] }, { t: B('touch') - L(4) - 0.4, Head: [0.25, 0, 0], RightArm: [-0.7, 0, -0.05] },
    { t: B('touch') - L(4), e: 'out', Head: [-0.15, 0, 0], RightArm: [-1.68, 0, -0.08], Torso: [0.06, 0, 0] }, { t: 6, Head: [-0.15, 0, 0], RightArm: [-1.7, 0, -0.08], Torso: [0.08, 0, 0] }] } } });
// 5 "and the glass broke." -> shatter
shot(L(5) - 0.05, { shake: [{ t: B('shatter1') - L(5) + 0.05, dur: 0.7, amp: 0.4 }], cam: [{ t: 0, pos: [3.6, 5.0, 61], look: [8, 5.5, 50], fov: 50 }, { t: 2.3, pos: [3.2, 5.2, 63], look: [8, 7, 50], fov: 54 }],
  actors: { hero: { pos: [8.2, 0, 49.5], rotY: 0, faces: [[0, 'shocked']], keys: [{ t: 0, RightArm: [-1.7, 0, -0.08], Head: [-0.15, 0, 0] },
    { t: B('shatter1') - L(5) + 0.05, RightArm: [-1.7, 0, -0.08], Head: [-0.15, 0, 0] },
    { t: B('shatter1') - L(5) + 0.4, e: 'out', Head: [0.1, 0, 0], RightArm: [-1.1, 0, -0.4], LeftArm: [-0.9, 0, 0.6], Torso: [-0.12, 0, 0], z: -0.4 }, { t: 3, Head: [-0.3, 0, 0], RightArm: [-0.5, 0, -0.25], LeftArm: [-0.2, 0, 0.25], z: -0.45 }] } } });
// 6 "By morning, his Dome Guards had found me."
shot(L(6) - 0.1, { cam: [{ t: 0, pos: [52.6, 5.2, 981], look: [50, 4.6, 1004], fov: 44 }, { t: 2.5, pos: [52.2, 5.0, 983], look: [50, 4.6, 1004], fov: 42 }],
  actors: { hero: { pos: [50, 0, 990], rotY: 0, ground: true, faces: [[0, 'determined']], keys: [{ t: 0, ...idle }] },
    ...Object.fromEntries(Object.entries(guardsAt()).map(([k, v]) => [k, { ...v, keys: [{ t: 0, RightArm: [-0.25, 0, -0.1] }, { t: 1.2, e: 'back', RightArm: [-1.45, 0, -0.1] }] }])) } });
// 7 "One flash, and I was trapped in a bubble."
shot(L(7) - 0.1, { trap: true, cam: [{ t: 0, pos: [50.6, 4.5, 999], look: [50, 4.2, 990], fov: 44 }, { t: 2.4, pos: [50.4, 4.4, 997.5], look: [50, 4.2, 990], fov: 44 }],
  actors: { hero: { pos: [50, 0, 990], rotY: 0, ground: true, faces: [[0, 'determined'], [0.5, 'shocked'], [1.6, 'fierce']], keys: [{ t: 0, ...idle }, { t: 0.6, e: 'out', Head: [-0.3, 0.3, 0], LeftArm: [-0.5, 0, 0.5], RightArm: [-0.5, 0, -0.5] }, { t: 1.6, Head: [0, 0, 0], LeftArm: [-0.2, 0, 0.2], RightArm: [-0.2, 0, -0.2] }] } } });
// 8 "Which, for me... is just a door." -> trapBreak
shot(L(8) - 0.1, { trap: true, shake: [{ t: B('trapBreak') - L(8) + 0.1, dur: 0.4, amp: 0.2 }], cam: [{ t: 0, pos: [56, 6, 976], look: [50, 4, 1000], fov: 54 }, { t: 2.8, pos: [56.5, 6.4, 974], look: [50, 4, 1001], fov: 56 }],
  actors: { hero: { pos: [50, 0, 990], rotY: 0, ground: true, faces: [[0, 'cocky']], keys: [{ t: 0, RightArm: [-0.3, 0, -0.1] }, { t: B('trapBreak') - L(8) - 0.3, RightArm: [-1.2, 0, -0.1] }, { t: B('trapBreak') - L(8), e: 'out', RightArm: [-1.75, 0, -0.1] }, { t: 4, RightArm: [-0.4, 0, -0.2] }] },
    ...guardsAt(B('trapBreak') - L(8) + 0.1) } });
// 9 "Run all you like, little spark."
shot(L(9) - 0.1, { hall: true, cam: [{ t: 0, pos: H(1.3, 7.3, -32.5), look: H(0, 7.1, -41.2), fov: 38 }, { t: 2.4, pos: H(1.0, 7.3, -33.5), look: H(0, 7.1, -41.2), fov: 36 }],
  actors: { emperor: { pos: H(0, 1.8, -41.2), rotY: 0, scale: 1.35, mask: true, faces: masked, keys: [{ t: 0, ...sitting, Head: [0.05, 0, 0.1] }, { t: 1.2, ...sitting, Head: [-0.1, 0, -0.1] }] } } });
// 10 "Every dome you break leads you straight to me."
shot(L(10) - 0.1, { hall: true, cam: [{ t: 0, pos: H(2.5, 6.2, -24), look: H(0, 7, -38), fov: 46 }, { t: E(10) - L(10) + 0.5, pos: H(2.0, 6.6, -26), look: H(0, 7.4, -38), fov: 44 }],
  actors: { emperor: { pos: H(0, 1.8, -41.2), rotY: 0, scale: 1.35, mask: true, faces: masked, keys: [
    { t: 0, ...sitting }, { t: 1.0, e: 'io', z: 2.5, LeftArm: [-0.3, 0, 0.3], RightArm: [-0.3, 0, -0.3] }, { t: 2.0, z: 3.2, LeftArm: [-1.2, 0, 0.9], RightArm: [-0.2, 0, -0.2] }, { t: 6, z: 3.2, LeftArm: [-1.0, 0, 0.8], RightArm: [-0.2, 0, -0.2] }] } } });
// 11 "Good. Because I'm coming for his." -> TO BE CONTINUED
shot(L(11) - 0.1, { cam: [{ t: 0, pos: [6.8, 5.2, 41.2], look: [30, 24, 1400], fov: 48 }, { t: 3.5, pos: [6.9, 5.0, 43.2], look: [30, 26, 1400], fov: 46 }],
  actors: { hero: { pos: [8.2, 0, 52.1], rotY: 0, faces: [[0, 'fierce'], [0.9, 'cocky']], keys: [{ t: 0, Head: [-0.2, 0, 0] },
    { t: 0.9, e: 'back', Head: [-0.05, -0.85, -0.05], Torso: [0, -0.35, 0], rotY: -0.85 }, { t: 3, Head: [-0.05, -0.9, -0.05], Torso: [0, -0.38, 0], rotY: -0.9 }] } } });

for (let i = 0; i < S.length; i++) S[i].to = i + 1 < S.length ? S[i + 1].from : DURATION + 0.01;
export const SHOTS = S;
