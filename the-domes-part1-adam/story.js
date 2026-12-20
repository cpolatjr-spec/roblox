// "The Domes", 2-minute version. Shots are tied to narration lines (LINES) and beats (BEATS) from timeline.js.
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

// ---------------- PART 1: THE BUBBLE ----------------
shot(0, { cam: [{ t: 0, pos: [20, 50, 132], look: [-12, 2, -170], fov: 50 }, { t: 4.5, pos: [12, 38, 104], look: [-12, 2, -170], fov: 50 }], aperture: 0, wide: true,
  actors: { baker: { pos: [-1.95, 0, 0], rotY: 0.5, faces: [[0, 'smug']], keys: [{ t: 0, ...idle }] } } });
shot(L(2) - 0.1, { cam: [{ t: 0, pos: [1.4, 4.7, 65.5], look: [0, 4.0, 50], fov: 34 }, { t: 3, pos: [0.8, 4.5, 63], look: [0, 4.0, 50], fov: 34 }],
  actors: {
    baker: { pos: [-1.75, 0, 49.9], rotY: 0.06, faces: [[0, 'worried']], keys: [{ t: 0, Head: [-0.12, 0, 0], LeftArm: [-1.75, 0, 0.1], RightArm: [-1.75, 0, -0.1] }, { t: 2, Head: [-0.1, -0.45, 0.05], LeftArm: [-1.8, 0, 0.1], RightArm: [-1.72, 0, -0.1] }] },
    kid: { pos: [1.8, 0, 49.9], rotY: -0.06, faces: [[0, 'worried'], [1.4, 'scared']], keys: [{ t: 0, Head: [-0.2, 0, 0], LeftArm: [-1.95, 0, 0.12], RightArm: [-1.95, 0, -0.12] }, { t: 2, Head: [-0.25, 0.3, -0.05], LeftArm: [-2.0, 0, 0.12], RightArm: [-1.9, 0, -0.12] }] } } });
shot(L(3) - 0.1, { cam: [{ t: 0, rel: 'emperor', pos: [0.6, 5.0, 10.5], look: [0, 6.0, 0], fov: 44 }, { t: 2.2, rel: 'emperor', pos: [1.4, 5.5, 8.6], look: [0, 6.2, 0], fov: 44 }],
  actors: { emperor: { pos: WORLD.platform, rotY: EMP_ROT, scale: 1.35, mask: true, faces: masked, keys: [
    { t: 0, Head: [0.05, 0, 0], LeftArm: [0, 0, 0.15], RightArm: [-0.3, 0, -0.2] },
    { t: 1.3, e: 'back', Head: [-0.15, 0.1, -0.05], LeftArm: [-0.2, 0, 0.55], RightArm: [-2.75, 0, -0.35], Torso: [-0.06, 0.1, 0] },
    { t: 2.4, Head: [-0.12, 0.1, -0.05], LeftArm: [-0.2, 0, 0.6], RightArm: [-2.8, 0, -0.35], Torso: [-0.06, 0.1, 0] }] } } });
shot(L(4) - 0.15, { slam: true, shake: [{ t: 0.5, dur: 0.6, amp: 0.45 }],
  cam: [{ t: 0, rel: 'emperor', pos: [-2.6, 9.6, -8.5], look: [9, -9, 80], fov: 50 }, { t: 2.5, rel: 'emperor', pos: [-3.2, 10.4, -11.5], look: [9, -8, 80], fov: 52 }],
  actors: { emperor: { pos: WORLD.platform, rotY: EMP_ROT, scale: 1.35, mask: true, faces: masked, keys: [
    { t: 0, Head: [-0.12, 0.1, 0], LeftArm: [-0.2, 0, 0.6], RightArm: [-2.8, 0, -0.35], Torso: [-0.06, 0.1, 0] },
    { t: 0.5, e: 'back', Head: [0.15, 0, 0], LeftArm: [-0.3, 0, 0.4], RightArm: [-1.1, 0, -0.1], Torso: [0.15, 0, 0] },
    { t: 1.4, Head: [-0.4, 0, 0], LeftArm: [-0.4, 0, 1.4], RightArm: [-0.6, 0, -1.4], Torso: [-0.18, 0, 0] }],
    extra(t, p) { if (t > 1.2) { const b = Math.abs(Math.sin((t - 1.2) * 11)) * 0.12; p.Torso[0] -= b; p.Head[0] -= b; } } } } });
shot(L(5) - 0.1, { shake: [{ t: 0.05, dur: 0.5, amp: 0.2 }], cam: [{ t: 0, pos: [0.4, 2.4, 12.5], look: [0, 7.0, -2], fov: 46 }, { t: 2.6, pos: [0.2, 2.2, 11.2], look: [0, 7.4, -2], fov: 46 }],
  actors: { baker: { pos: [-2.1, 0, 0], rotY: 0.25, ...MOOD.shocked }, kid: { pos: [2.2, 0, 0.6], rotY: -0.3, ...MOOD.shocked } } });
shot(L(6) - 0.1, { cart: true, cam: [{ t: 0, pos: [14, 3.0, 62], look: [4, 3.5, 44], fov: 44 }, { t: 1.9, pos: [12, 3.2, 58], look: [3, 3.5, 42], fov: 44 }], actors: {} });
shot(L(6) + (E(6) - L(6)) * 0.5, { posters: true, cam: [{ t: 0, pos: [9.4, 5.4, -3.2], look: [13.2, 5.4, -8.9], fov: 36 }, { t: 1.9, pos: [10.4, 5.4, -4.5], look: [13.2, 5.4, -8.9], fov: 36 }],
  actors: { kid: { pos: [7.6, 0, -2.5], rotY: 2.2, ...MOOD.sad } } });
shot(L(7) - 0.1, { cam: [{ t: 0, pos: [0.5, 5.2, 9], look: [1, 5, 2], fov: 42 }, { t: 4.4, pos: [0.5, 3.8, 9.5], look: [0, 60, -40], fov: 50 }],
  actors: { kid: { pos: [1, 0, 2], rotY: 0.2, faces: [[0, 'sad']], keys: [{ t: 0, Head: [-0.6, 0, 0] }] }, baker: { pos: [-2.6, 0, 1], rotY: 0.4, faces: [[0, 'sad']], keys: [{ t: 0, Head: [-0.5, 0, 0] }] } } });
shot(L(8) - 0.15, { cam: [{ t: 0, pos: [0.8, 4.7, 10.5], look: [0.5, 4.4, 4], fov: 38 }, { t: 1.1, pos: [0.7, 4.6, 9.6], look: [0.5, 4.4, 4], fov: 38 }],
  actors: { hero: { pos: [0.5, 0, 4], rotY: 0, faces: [[0, 'determined']], keys: [{ t: 0, Head: [0.1, 0.5, 0], rotY: -0.6 }, { t: 0.5, e: 'back', Head: [-0.05, 0, 0], rotY: 0 }] } } });
shot(L(9) - 0.1, { glowBoost: 1.6, cam: [{ t: 0, pos: [-2.6, 2.6, 7.4], look: [-1.0, 2.4, 4.6], fov: 30 }, { t: 2, pos: [-2.3, 2.6, 6.8], look: [-1.0, 2.4, 4.6], fov: 28 }],
  actors: { hero: { pos: [0.5, 0, 4], rotY: 0, faces: [[0, 'determined']], keys: [{ t: 0, RightArm: [-0.4, 0, -0.1], Head: [0.4, 0, 0] }, { t: 1.5, RightArm: [-1.1, 0, -0.1], Head: [0.45, -0.2, 0] }] } } });
shot(L(10) - 0.1, { cam: [{ t: 0, pos: [2.0, 4.3, 13], look: [0.5, 3.8, 4], fov: 40 }, { t: E(11) - L(10) + 0.5, pos: [1.4, 4.4, 10.5], look: [0.5, 4.2, 4], fov: 40 }],
  actors: { hero: { pos: [0.5, 0, 4], rotY: 0, faces: [[0, 'worried'], [E(10) - L(10) + 0.2, 'sad']], keys: [
    { t: 0, RightArm: [0.25, 0, 0.12], Head: [0.1, 0.4, 0] }, { t: 1.2, RightArm: [0.25, 0, 0.12], Head: [0.1, -0.4, 0] },
    { t: 2.4, RightArm: [0.25, 0, 0.12], Head: [0.05, 0.2, 0] }, { t: E(10) - L(10) + 0.4, RightArm: [-0.9, 0, -0.1], Head: [0.5, 0, 0] }, { t: 8, RightArm: [-0.9, 0, -0.1], Head: [0.5, 0, 0] }] } } });
// "Then one night, I touched the dome by accident..." -> touch -> "and the glass broke" -> shatter
shot(L(12) - 0.1, { townTouch: true, cam: [{ t: 0, pos: [4.6, 4.9, 57.0], look: [8.1, 4.5, 50.4], fov: 44 }, { t: 3.3, pos: [4.2, 4.7, 58.2], look: [8.1, 4.8, 50.4], fov: 46 }],
  actors: { hero: { pos: [8.2, 0, 49.5], rotY: 0, faces: [[0, 'sad'], [B('touch') - L(12) + 0.1, 'shocked']], keys: [
    { t: 0, Head: [0.3, 0, 0], RightArm: [0, 0, -0.06] }, { t: B('touch') - L(12) - 0.4, Head: [0.25, 0, 0], RightArm: [-0.7, 0, -0.05] },
    { t: B('touch') - L(12), e: 'out', Head: [-0.15, 0, 0], RightArm: [-1.68, 0, -0.08], Torso: [0.06, 0, 0] }, { t: 6, Head: [-0.15, 0, 0], RightArm: [-1.7, 0, -0.08], Torso: [0.08, 0, 0] }] } } });
shot(L(13) - 0.05, { shake: [{ t: B('shatter1') - L(13) + 0.05, dur: 0.7, amp: 0.4 }], cam: [{ t: 0, pos: [3.6, 5.0, 61], look: [8, 5.5, 50], fov: 50 }, { t: 2.5, pos: [3.2, 5.2, 63], look: [8, 7, 50], fov: 54 }],
  actors: { hero: { pos: [8.2, 0, 49.5], rotY: 0, faces: [[0, 'shocked']], keys: [{ t: 0, RightArm: [-1.7, 0, -0.08], Head: [-0.15, 0, 0] },
    { t: 0.4, e: 'out', Head: [0.1, 0, 0], RightArm: [-1.1, 0, -0.4], LeftArm: [-0.9, 0, 0.6], Torso: [-0.12, 0, 0], z: -0.4 }, { t: 2.5, Head: [-0.3, 0, 0], RightArm: [-0.5, 0, -0.25], LeftArm: [-0.2, 0, 0.25], z: -0.45 }] } } });
shot(L(14) - 0.1, { cam: [{ t: 0, pos: [7, 4.6, 60], look: [8, 4.6, 46], fov: 44 }, { t: 4, pos: [7.4, 4.8, 58.5], look: [8, 5, 46], fov: 42 }],
  actors: { hero: { pos: [8.2, 0, 50.5], rotY: 0, faces: [[0, 'determined'], [1.6, 'cocky']], keys: [{ t: 0, Head: [0.1, 0.6, 0], LeftArm: [-0.4, 0, 0.1] }, { t: 1.5, Head: [-0.1, 0, 0] }] },
    ...crowd([8, 0, 42], 0, 'amazed', 6, 3.2), kid: { pos: [4, 0, 45], rotY: 0.3, ...MOOD.amazed }, baker: { pos: [12.5, 0, 44], rotY: -0.3, ...MOOD.amazed } } });
shot(L(15) - 0.1, { cam: [{ t: 0, pos: [6.8, 5.2, 41.2], look: [30, 24, 1400], fov: 48 }, { t: 2.6, pos: [6.9, 5.0, 43.2], look: [30, 26, 1400], fov: 46 }],
  actors: { hero: { pos: [8.2, 0, 52.1], rotY: 0, faces: [[0, 'fierce'], [0.9, 'cocky']], keys: [{ t: 0, Head: [-0.2, 0, 0] },
    { t: 0.9, e: 'back', Head: [-0.05, -0.85, -0.05], Torso: [0, -0.35, 0], rotY: -0.85 }, { t: 3, Head: [-0.05, -0.9, -0.05], Torso: [0, -0.38, 0], rotY: -0.9 }] } } });

// ---------------- PART 2: THE ROAD ----------------
const ROAD1 = Math.atan2(-10, 275);
shot(L(16) - 0.2, { cam: [{ t: 0, relLive: 'hero', pos: [6, 3.6, 7], look: [0, 3.6, 0], fov: 44 }, { t: E(17) - L(16), relLive: 'hero', pos: [5, 4.2, 9], look: [0, 3.8, 0], fov: 46 }],
  actors: { hero: { pos: [-5, 0, 190], rotY: ROAD1, ground: true, walk: { speed: 1.7, until: 9 }, faces: [[0, 'determined']], keys: [{ t: 0, Head: [-0.05, 0, 0] }] } } });
shot(L(17) - 0.1, { cam: [{ t: 0, pos: [-4, 7.5, 299], look: [-80, 10, 362], fov: 50 }, { t: 2, pos: [-5, 7.8, 301], look: [-80, 10, 362], fov: 50 }],
  actors: { hero: { pos: [-14.5, 0, 309.5], rotY: -0.9, ground: true, faces: [[0, 'determined']], keys: [{ t: 0, ...idle }] } } });
shot(L(18) - 0.1, { cam: [{ t: 0, pos: [-80, 4.4, 424], look: [-80, 4.2, 404], fov: 40 }, { t: 3.8, pos: [-80, 4.3, 421.5], look: [-80, 4.2, 404], fov: 40 }],
  actors: { ...crowd([-80, 0, 408], 0, 'sad', 8, 3.0) } });
shot(L(19) - 0.1, { touchD: true, cam: [{ t: 0, pos: [-66, 4.6, 421], look: [-73, 4.5, 412], fov: 44 }, { t: 2.5, pos: [-65, 4.8, 422.5], look: [-73, 5.5, 412], fov: 48 }],
  shake: [{ t: L(19) + 0.5 - (L(19) - 0.1), dur: 0.6, amp: 0.3 }],
  actors: { hero: { pos: [-73, 0, 413.6], rotY: PI, faces: [[0, 'fierce']], keys: [{ t: 0, RightArm: [-0.6, 0, -0.05] }, { t: 0.55, e: 'out', RightArm: [-1.7, 0, -0.08], Torso: [0.08, 0, 0] }, { t: 1.2, RightArm: [-1.0, 0, -0.3], z: -0.3, Torso: [-0.1, 0, 0] }] } } });
shot(B('montage'), { aperture: 0, cam: [{ t: 0, pos: [40, 42, 560], look: [120, 18, 640], fov: 46 }, { t: 1.5, pos: [44, 40, 566], look: [120, 18, 640], fov: 46 }], actors: {} });
shot(L(20) - 0.1, { cam: [{ t: 0, pos: [-80, 4.4, 413], look: [-80, 4.0, 402], fov: 40 }, { t: 1.6, pos: [-80, 4.3, 411.5], look: [-80, 4.0, 402], fov: 40 }],
  actors: { ...crowd([-80, 0, 404], 0, 'cry', 8, 3.0) } });
shot(L(20) + (E(20) - L(20)) * 0.48, { confetti: true, cam: [{ t: 0, pos: [120, 5.2, 690], look: [120, 4.5, 672], fov: 46 }, { t: 1.6, pos: [120, 5.6, 688], look: [120, 4.8, 672], fov: 48 }],
  actors: { ...crowd([120, 0, 676], 0, 'cheer', 12, 3.0) } });
shot(L(21) - 0.1, { confetti: true, cam: [{ t: 0, pos: [122, 2.0, 686], look: [120, 6.5, 673], fov: 50 }, { t: 2.6, pos: [121, 2.2, 684], look: [120, 7, 673], fov: 50 }],
  actors: { hero: { pos: [120, 3.6, 673], rotY: 0, faces: [[0, 'cheer']], keys: [{ t: 0, LeftArm: [-0.2, 0, 2.3], RightArm: [-0.3, 0, -2.6], Head: [-0.2, 0, 0] }], extra(t, p) { p.y += Math.sin(t * 5) * 0.15; } },
    ...crowd([120, 0, 674], 0, 'lift', 8, 2.2) } });
shot(L(22) - 0.1, { aperture: 0, cam: [{ t: 0, pos: [-60, 120, 470], look: [55, 30, 1380], fov: 50 }, { t: 5.5, pos: [-30, 135, 560], look: [58, 35, 1400], fov: 48 }], actors: {} });
shot(L(23) - 0.1, { hall: true, cam: [{ t: 0, pos: H(1.4, 7.6, -31.5), look: H(0, 7.2, -41.2), fov: 38 }, { t: 2, pos: H(1.0, 7.6, -33), look: H(0, 7.2, -41.2), fov: 36 }],
  actors: { emperor: { pos: H(0, 1.8, -41.2), rotY: 0, scale: 1.35, mask: true, faces: masked, keys: [{ t: 0, ...sitting, Head: [0.1, -0.4, 0] }, { t: 1.2, e: 'io', ...sitting, Head: [-0.05, 0, 0] }] } } });

// ---------------- PART 3: THE OBSTACLES ----------------
shot(L(24) - 0.1, { cam: [{ t: 0, pos: [36, 2.6, 783], look: [40, 40, 840], fov: 56 }, { t: 5, pos: [36.5, 2.2, 787], look: [40, 90, 840], fov: 60 }],
  actors: { hero: { pos: [39, 0, 806], rotY: 0.05, ground: true, faces: [[0, 'fierce']], keys: [{ t: 0, Head: [-0.4, 0, 0] }] } } });
shot(L(25) - 0.1, { wallCrack: true, cam: [{ t: 0, pos: [33, 4.8, 832], look: [40, 4.6, 840], fov: 46 }, { t: 3, pos: [32.5, 5.0, 831], look: [40, 5.2, 840], fov: 48 }],
  actors: { hero: { pos: [40, 0, 838], rotY: 0, ground: true, faces: [[0, 'determined'], [1.6, 'shocked']], keys: [{ t: 0, RightArm: [-0.5, 0, -0.05] }, { t: 0.4, RightArm: [-1.7, 0, -0.08] }, { t: 1.6, RightArm: [-1.5, 0, -0.1], Head: [-0.2, 0.2, 0] }] } } });
shot(L(26) - 0.1, { wallSmash: true, shake: [{ t: B('wallHit') - L(26) + 0.1, dur: 0.8, amp: 0.5 }],
  cam: [{ t: 0, pos: [27, 6, 821], look: [40, 9, 840], fov: 52 }, { t: B('wallHit') - L(26) + 1.5, pos: [25, 7, 816], look: [40, 14, 840], fov: 58 }],
  actors: { hero: { pos: [40, 0, 837.6], rotY: 0, ground: true, faces: [[0, 'fierce']], keys: [
    { t: 0, RightArm: [0.2, 0, -0.1], LeftArm: [0.2, 0, 0.1] }, { t: B('wallHit') - L(26) - 0.35, e: 'io', RightArm: [1.0, 0, -0.2], LeftArm: [1.0, 0, 0.2], Torso: [-0.2, 0, 0], z: -0.4 },
    { t: B('wallHit') - L(26) + 0.05, e: 'out', RightArm: [-1.75, 0, 0.05], LeftArm: [-1.75, 0, -0.05], Torso: [0.15, 0, 0], z: 0.2 },
    { t: B('wallHit') - L(26) + 1.4, RightArm: [-1.3, 0, -0.2], LeftArm: [-1.3, 0, 0.2], Torso: [0.05, 0, 0], z: 0.2 }] } } });
const guardsAt = (z, fleeAt = null) => Object.fromEntries([[-3.5, 1004], [3.5, 1004], [0, 1008]].map(([dx, gz], i) => ['guard' + i, {
  pos: [50 + dx, 0, gz + (z || 0)], rotY: PI, ground: true, faces: [[0, 'neutral']],
  keys: fleeAt === null ? [{ t: 0, RightArm: [-0.25, 0, -0.1], LeftArm: [-0.6, 0, 0.3] }]
    : [{ t: 0, RightArm: [-1.4, 0, -0.1], LeftArm: [-0.6, 0, 0.3] }, { t: fleeAt, RightArm: [-1.4, 0, -0.1] }, { t: fleeAt + 0.4, e: 'out', RightArm: [-0.2, 0, -0.6], LeftArm: [-0.3, 0, 1.6], z: -2.5, Torso: [-0.2, 0, 0] }],
}]));
shot(L(27) - 0.1, { cam: [{ t: 0, pos: [52.6, 5.2, 981], look: [50, 4.6, 1004], fov: 44 }, { t: 4, pos: [52.2, 5.0, 983], look: [50, 4.6, 1004], fov: 42 }],
  actors: { hero: { pos: [50, 0, 990], rotY: 0, ground: true, faces: [[0, 'determined']], keys: [{ t: 0, ...idle }] },
    ...Object.fromEntries(Object.entries(guardsAt(0)).map(([k, v]) => [k, { ...v, keys: [{ t: 0, RightArm: [-0.25, 0, -0.1] }, { t: 2.4, e: 'back', RightArm: [-1.45, 0, -0.1] }] }])) } });
shot(L(28) - 0.1, { trap: true, cam: [{ t: 0, pos: [50.6, 4.5, 999], look: [50, 4.2, 990], fov: 44 }, { t: 3.8, pos: [50.4, 4.4, 997.5], look: [50, 4.2, 990], fov: 44 }],
  actors: { hero: { pos: [50, 0, 990], rotY: 0, ground: true, faces: [[0, 'determined'], [0.5, 'shocked'], [1.8, 'fierce']], keys: [{ t: 0, ...idle }, { t: 0.6, e: 'out', Head: [-0.3, 0.3, 0], LeftArm: [-0.5, 0, 0.5], RightArm: [-0.5, 0, -0.5] }, { t: 1.8, Head: [0, 0, 0], LeftArm: [-0.2, 0, 0.2], RightArm: [-0.2, 0, -0.2] }] } } });
shot(L(29) - 0.1, { trap: true, shake: [{ t: B('trapBreak') - L(29) + 0.1, dur: 0.4, amp: 0.2 }], cam: [{ t: 0, pos: [56, 6, 976], look: [50, 4, 1000], fov: 54 }, { t: 3, pos: [56.5, 6.4, 974], look: [50, 4, 1001], fov: 56 }],
  actors: { hero: { pos: [50, 0, 990], rotY: 0, ground: true, faces: [[0, 'cocky']], keys: [{ t: 0, RightArm: [-0.3, 0, -0.1] }, { t: B('trapBreak') - L(29) - 0.3, RightArm: [-1.2, 0, -0.1] }, { t: B('trapBreak') - L(29), e: 'out', RightArm: [-1.75, 0, -0.1] }, { t: 4, RightArm: [-0.4, 0, -0.2] }] },
    ...guardsAt(0, B('trapBreak') - L(29) + 0.1) } });
shot(L(30) - 0.1, { cam: [{ t: 0, pos: [61.5, 2.0, 1208], look: [60, 20, 1260], fov: 54 }, { t: 5.5, pos: [61, 2.2, 1214], look: [60, 70, 1260], fov: 60 }],
  actors: { hero: { pos: [60, 0, 1224], rotY: 0, ground: true, walk: { speed: 2.0, until: 5.5 }, faces: [[0, 'determined']], keys: [{ t: 0, Head: [-0.3, 0, 0] }] } } });
shot(L(31) - 0.1, { burn: true, shake: [{ t: 0.6, dur: 0.5, amp: 0.3 }], cam: [{ t: 0, pos: [52, 4.6, 1237], look: [60, 4.4, 1243.5], fov: 44 }, { t: 4, pos: [52.5, 3.8, 1236], look: [60, 3.4, 1242.5], fov: 44 }],
  actors: { hero: { pos: [60, 0, 1243], rotY: 0, ground: true, faces: [[0, 'fierce'], [0.6, 'shocked'], [2.2, 'worried']], keys: [
    { t: 0, RightArm: [-1.68, 0, -0.08], Torso: [0.06, 0, 0] }, { t: 0.55, RightArm: [-1.7, 0, -0.08] },
    { t: 0.9, e: 'out', RightArm: [-0.6, 0, -0.6], LeftArm: [-0.5, 0, 0.6], Torso: [-0.25, 0, 0], z: -1.8 },
    { t: 1.8, e: 'io', RightArm: [-0.3, 0, -0.2], LeftArm: [-0.2, 0, 0.2], Torso: [0.35, 0, 0], Head: [0.3, 0, 0], LeftLeg: [-1.4, 0, 0.1], RightLeg: [0.3, 0, -0.05], z: -1.8, y: -0.85 },
    { t: 5, RightArm: [-0.3, 0, -0.2], LeftArm: [-0.2, 0, 0.2], Torso: [0.35, 0, 0], Head: [0.3, 0, 0], LeftLeg: [-1.4, 0, 0.1], RightLeg: [0.3, 0, -0.05], z: -1.8, y: -0.85 }] } } });
const KNEEL = { Torso: [0.3, 0, 0], LeftLeg: [-1.4, 0, 0.1], RightLeg: [0.3, 0, -0.05], z: -1.8, y: -0.85 };
shot(L(32) - 0.1, { dark: true, cam: [{ t: 0, pos: [63.8, 2.4, 1236.5], look: [60, 2.8, 1241.3], fov: 40 }, { t: 3.5, pos: [63.2, 2.6, 1237.4], look: [60, 2.9, 1241.3], fov: 38 }],
  actors: { hero: { pos: [60, 0, 1243], rotY: 0, ground: true, faces: [[0, 'worried'], [1.8, 'determined']], keys: [{ t: 0, ...KNEEL, Head: [0.35, 0, 0], RightArm: [-0.3, 0, -0.2] }, { t: 2.5, ...KNEEL, Head: [-0.25, 0, 0], RightArm: [-0.5, 0, -0.2] }] } } });
shot(B('push'), { push: true, shake: [{ t: 1.1, dur: 1.0, amp: 0.25 }], cam: [{ t: 0, pos: [61.2, 4.6, 1233.5], look: [60, 5, 1250], fov: 48 }, { t: E(33) - B('push') + 1, pos: [61, 4.8, 1232.5], look: [60, 6, 1250], fov: 52 }],
  actors: { hero: { pos: [60, 0, 1243], rotY: 0, ground: true, faces: [[0, 'fierce']], keys: [
    { t: 0, ...KNEEL, Head: [-0.2, 0, 0], RightArm: [-0.5, 0, -0.2] }, { t: 0.6, e: 'io', z: -0.1, RightArm: [-1.7, 0, 0.05], LeftArm: [-1.7, 0, -0.05], Torso: [0.12, 0, 0] },
    { t: 3, z: 0.1, RightArm: [-1.75, 0, 0.05], LeftArm: [-1.75, 0, -0.05], Torso: [0.18, 0, 0] }] } } });
shot(L(34) - 0.1, { doorOpen: true, cam: [{ t: 0, relLive: 'hero', pos: [1.0, 4.8, -7.5], look: [0, 4.2, 6], fov: 48 }, { t: 3.6, relLive: 'hero', pos: [1.0, 4.8, -7.5], look: [0, 4.2, 6], fov: 48 }],
  actors: { hero: { pos: [60, 0, 1243], rotY: 0, ground: true, walk: { speed: 2.2, until: 4 }, faces: [[0, 'determined']], keys: [{ t: 0, ...idle }] } } });

// ---------------- PART 4: THE PALACE ----------------
const COURT = [[54, 1253], [66, 1253], [54, 1260], [66, 1260]];
shot(L(35) - 0.1, { doorOpen: true, cam: [{ t: 0, pos: [61.5, 5.0, 1238], look: [60, 6, 1280], fov: 48 }, { t: 3.4, pos: [61.2, 5.0, 1243], look: [60, 6, 1280], fov: 48 }],
  actors: { hero: { pos: [60, 0, 1248], rotY: 0, ground: true, walk: { speed: 2.0, until: 4 }, faces: [[0, 'determined']], keys: [{ t: 0, ...idle }] },
    ...Object.fromEntries(COURT.map(([x, z], i) => ['guard' + i, { pos: [x, 0, z], rotY: x < 60 ? PI / 2 : -PI / 2, ground: true, faces: [[0, 'neutral']],
      keys: [{ t: 0, RightArm: [-0.25, 0, -0.1] }, { t: 1.0 + i * 0.25, RightArm: [-0.25, 0, -0.1] }, { t: 1.6 + i * 0.25, e: 'io', z: -2.2, rotY: x < 60 ? -0.6 : 0.6, RightArm: [-0.25, 0, -0.1] }] }])) } });
shot(L(35) + (E(35) - L(35)) * 0.6, { hall: true, hallDoors: true, cam: [{ t: 0, pos: H(1.5, 6, 14), look: H(0, 8, 48.5), fov: 46 }, { t: 3.2, pos: H(1.2, 6, 18), look: H(0, 7, 48.5), fov: 46 }],
  actors: { hero: { pos: H(0, 0, 54), rotY: PI, walk: { speed: 1.8, until: 6 }, faces: [[0, 'determined']], keys: [{ t: 0, ...idle }] } } });
shot(L(36) - 0.1, { hall: true, cam: [{ t: 0, relLive: 'hero', pos: [1.6, 3.6, -6], look: [0, 5, 60], fov: 46 }, { t: 2, relLive: 'hero', pos: [1.6, 3.6, -6], look: [0, 5, 60], fov: 46 }],
  actors: { hero: { pos: H(0, 0, 40), rotY: PI, walk: { speed: 1.8, until: 6 }, faces: [[0, 'determined']], keys: [{ t: 0, ...idle }] },
    emperor: { pos: H(0, 1.8, -41.2), rotY: 0, scale: 1.35, mask: true, faces: masked, keys: [{ t: 0, ...sitting }] } } });
shot(L(37) - 0.1, { hall: true, cam: [{ t: 0, pos: H(0, 6.5, -8), look: H(0, 5.5, -41), fov: 40 }, { t: 2.4, pos: H(0, 6.5, -18), look: H(0, 6, -41), fov: 38 }],
  actors: { emperor: { pos: H(0, 1.8, -41.2), rotY: 0, scale: 1.35, mask: true, faces: masked, keys: [{ t: 0, ...sitting }] } } });
shot(L(38) - 0.1, { hall: true, cam: [{ t: 0, pos: H(1.3, 7.3, -32.5), look: H(0, 7.1, -41.2), fov: 38 }, { t: 2, pos: H(1.0, 7.3, -33.5), look: H(0, 7.1, -41.2), fov: 36 }],
  actors: { emperor: { pos: H(0, 1.8, -41.2), rotY: 0, scale: 1.35, mask: true, faces: masked, keys: [{ t: 0, ...sitting, Head: [0.05, 0, 0.1] }, { t: 1.2, ...sitting, Head: [-0.1, 0, -0.1] }] } } });
shot(L(39) - 0.1, { hall: true, glowBoost: 1.4, cam: [{ t: 0, pos: H(-2.4, 3.0, -18.5), look: H(0, 5.5, -40), fov: 44 }, { t: 4.8, pos: H(-2.0, 3.2, -20), look: H(0, 6, -40), fov: 42 }],
  actors: { hero: { pos: H(0, 0, -24.5), rotY: PI, faces: [[0, 'fierce']], keys: [{ t: 0, RightArm: [-0.3, 0, -0.1] }, { t: 1.0, e: 'io', RightArm: [-1.75, 0, -0.05] }] },
    emperor: { pos: H(0, 1.8, -41.2), rotY: 0, scale: 1.35, mask: true, faces: masked, keys: [{ t: 0, ...sitting }] } } });
shot(L(40) - 0.1, { hall: true, cam: [{ t: 0, pos: H(2.5, 6.2, -24), look: H(0, 7, -38), fov: 46 }, { t: E(41) - L(40), pos: H(2.0, 6.6, -26), look: H(0, 7.4, -38), fov: 44 }],
  actors: { emperor: { pos: H(0, 1.8, -41.2), rotY: 0, scale: 1.35, mask: true, faces: masked, keys: [
    { t: 0, ...sitting }, { t: 1.3, e: 'io', z: 2.5, LeftArm: [-0.3, 0, 0.3], RightArm: [-0.3, 0, -0.3] }, { t: 2.6, z: 3.2, LeftArm: [-1.2, 0, 0.9], RightArm: [-0.2, 0, -0.2] }, { t: 6, z: 3.2, LeftArm: [-1.0, 0, 0.8], RightArm: [-0.2, 0, -0.2] }] } } });
shot(L(42) - 0.1, { hall: true, cam: [{ t: 0, pos: H(0.9, 7.2, -31), look: H(0, 7.9, -38), fov: 40 }, { t: 2.4, pos: H(0.7, 7.4, -32.4), look: H(0, 7.9, -38), fov: 38 }],
  actors: { emperor: { pos: H(0, 1.8, -38), rotY: 0, scale: 1.35, mask: true, faces: masked, keys: [{ t: 0, Torso: [0.12, 0, 0], Head: [0.08, 0, 0], LeftArm: [-1.0, 0, 0.3] }, { t: 1.5, Torso: [0.22, 0, 0], Head: [-0.05, 0, 0.05], LeftArm: [-1.5, 0, 0.1] }] } } });
shot(L(43) - 0.1, { hall: true, glowBoost: 0.6, cam: [{ t: 0, pos: H(0.8, 4.6, -31.5), look: H(0, 4.4, -24.5), fov: 38 }, { t: 1.6, pos: H(0.7, 4.6, -30.8), look: H(0, 4.4, -24.5), fov: 36 }],
  actors: { hero: { pos: H(0, 0, -24.5), rotY: PI, faces: [[0, 'worried']], keys: [{ t: 0, RightArm: [-1.6, 0, -0.05], Head: [0, 0, 0] }, { t: 1.6, RightArm: [-1.0, 0, -0.1], Head: [0.15, 0, 0] }] } } });
shot(L(44) - 0.1, { hall: true, cam: [{ t: 0, pos: H(-1.0, 7.0, -30.5), look: H(0, 7.6, -38), fov: 42 }, { t: 3.6, pos: H(-0.8, 7.2, -32), look: H(0, 7.8, -38), fov: 40 }],
  actors: { emperor: { pos: H(0, 1.8, -38), rotY: 0, scale: 1.35, mask: true, faces: masked, keys: [{ t: 0, Torso: [0.05, 0, 0], LeftArm: [-0.4, 0, 1.2], RightArm: [-0.4, 0, -1.2] }, { t: 2, Torso: [0, 0, 0], LeftArm: [-0.3, 0, 1.5], RightArm: [-0.3, 0, -1.5], Head: [-0.1, 0, 0] }] } } });
shot(B('mask'), { hall: true, maskOff: true, cam: [{ t: 0, pos: H(0.6, 7.6, -29.5), look: H(0, 7.8, -38), fov: 40 }, { t: B('reveal') - B('mask'), pos: H(0.5, 7.8, -31), look: H(0, 7.9, -38), fov: 38 }],
  actors: { emperor: { pos: H(0, 1.8, -38), rotY: 0, scale: 1.35, mask: true, faces: [[0, 'calm']], stubble: true, keys: [
    { t: 0, LeftArm: [-0.3, 0, 0.3], RightArm: [-0.2, 0, -0.2] }, { t: 0.6, e: 'io', LeftArm: [-2.6, 0, -0.35], Head: [0.08, 0, 0] },
    { t: 1.3, e: 'io', LeftArm: [-1.2, 0, 0.6], Head: [-0.05, 0, 0] }, { t: 3, LeftArm: [-0.8, 0, 0.7], Head: [-0.05, 0, 0] }] } } });
shot(B('reveal'), { hall: true, cam: [{ t: 0, pos: H(0.3, 7.95, -33.0), look: H(0, 7.95, -38), fov: 36 }, { t: E(47) - B('reveal') + 0.6, pos: H(0.2, 7.95, -34.2), look: H(0, 7.95, -38), fov: 34 }],
  actors: { emperor: { pos: H(0, 1.8, -38), rotY: 0, scale: 1.35, faces: [[0, 'calm']], keys: [{ t: 0, Head: [-0.05, 0, 0], LeftArm: [-0.8, 0, 0.7] }] } } });
shot(L(48) - 0.1, { hall: true, glowFlicker: true, cam: [{ t: 0, pos: H(0.6, 4.6, -30.6), look: H(0, 4.5, -24.5), fov: 36 }, { t: 3.8, pos: H(0.5, 4.6, -29.6), look: H(0, 4.5, -24.5), fov: 32 }],
  actors: { hero: { pos: H(0, 0, -24.5), rotY: PI, faces: [[0, 'shocked'], [1.6, 'scared']], keys: [{ t: 0, RightArm: [-0.9, 0, -0.1], Head: [-0.05, 0, 0] }, { t: 2.2, e: 'io', RightArm: [-0.2, 0, -0.1], Head: [0.1, 0, 0], z: -0.3 }] } } });
shot(L(49) - 0.15, { hall: true, cam: [{ t: 0, pos: H(0.25, 8.0, -33.6), look: H(0, 7.95, -38), fov: 34 }, { t: 4, pos: H(0.15, 8.0, -34.6), look: H(0, 7.95, -38), fov: 30 }],
  actors: { emperor: { pos: H(0, 1.8, -38), rotY: 0, scale: 1.35, faces: [[0, 'calm']], keys: [{ t: 0, Head: [0, 0, 0], LeftArm: [-0.8, 0, 0.7] }, { t: 1, Head: [-0.05, 0, 0.08], LeftArm: [-1.3, 0, 0.4] }] } } });

for (let i = 0; i < S.length; i++) S[i].to = i + 1 < S.length ? S[i + 1].from : DURATION + 0.01;
// Adam narrator re-voice: lines are faster now, so squeeze each shot's camera moves, poses and faces to fit
// its new length (shot lengths of the original Kokoro cut). Shots holding a story beat keep beat-synced timing.
const OLD_DUR = [3.235,1.336,2.378,2.001,2.674,1.844,1.993,4.557,1.162,2.077,5.671,3.29,2.42,3.993,2.496,1.945,2,3.845,1.991,1.3,1.507,1.674,2.804,5.48,2.256,5.006,3.168,4.771,4.219,4.004,2.851,5.543,4.173,3.49,1.691,3.811,3.695,2.546,1.476,2.382,1.957,5.045,4.232,2.904,1.705,3.9,2.439,3.301,4.036,4.696];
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
