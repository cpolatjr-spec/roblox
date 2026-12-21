// Small shared helpers: easing, seeded random, value noise, layout constants of the school's sets.
import * as THREE from 'three';

export const ease = {
  io: t => t < 0.5 ? 4 * t * t * t : 1 - (-2 * t + 2) ** 3 / 2,
  out: t => 1 - (1 - t) ** 3, in: t => t * t * t, lin: t => t,
  sin: t => 0.5 - 0.5 * Math.cos(Math.PI * t),
  back: t => { const c = 1.9, d = c + 1; return 1 + d * (t - 1) ** 3 + c * (t - 1) ** 2; },
};
export const clamp01 = x => Math.min(1, Math.max(0, x));
export const ramp = (t, a, b) => clamp01((t - a) / (b - a));
export const lerp = (a, b, k) => a + (b - a) * k;
export const bump = (t, a, b) => Math.sin(Math.PI * clamp01((t - a) / (b - a)));
export const v3 = (a, b, c) => new THREE.Vector3(a, b, c);
export function rnd(seed) { let s = seed >>> 0 || 1; return () => ((s = Math.imul(s ^ (s >>> 15), 2246822519) + 0x9e3779b9 >>> 0) / 4294967296); }
const hash2 = (x, y) => { const s = Math.sin(x * 127.1 + y * 311.7) * 43758.5453; return s - Math.floor(s); };
const sm = t => t * t * (3 - 2 * t);
export function noise2(x, y) {
  const xi = Math.floor(x), yi = Math.floor(y), xf = sm(x - xi), yf = sm(y - yi);
  const a = hash2(xi, yi), b = hash2(xi + 1, yi), c = hash2(xi, yi + 1), d = hash2(xi + 1, yi + 1);
  return lerp(lerp(a, b, xf), lerp(c, d, xf), yf);
}

// ---------------- layout (world coordinates, floor y = 0 in every set) ----------------
// CLASS: the classroom at the origin. Front wall (chalkboard, clock, timer) at z = -24, back wall z = 26, windows on +x wall.
export const CLASS = { x: 0, z: 0, w: 46, d: 50, h: 17, front: -24, back: 26, win: 23 };
export const COLS = [-16, -8, 0, 8, 16], ROWS = [-6, 2, 10, 18];          // student desks (desk centre; the chair is +2.3 z behind it)
export const HERO_D = [0, 2], MAYA_D = [8, 2];                            // hero and Maya: second row, next to each other
export const TDESK = [0, -15.5];                                           // Grimsby's desk
export const SEAT_Y = 1.62, DESK_Y = 3.05;                                 // a seated actor's root y; desk top
export const DOOR = [-23, -12];                                            // the classroom door (on the -x wall)
// HALL: the corridor at x = 300 running along -z from the front doors (z = 0) to z = -150.
export const HALL = { x: 300, w: 18, h: 15, z0: 0, z1: -150 };
// EXT: the front of the school at x = -500: facade at z = 0 (doors face +z), the courtyard path, the iron gates at z = 56.
export const EXT = { x: -500, gateZ: 56, doorZ: 0.5 };
// LIB: the library atrium at x = 700: 44 x 44, ten floors of shelves (6.2 each), tables in the middle.
export const LIB = { x: 700, z: 0, half: 22, floorH: 6.2, floors: 10 };
export const sitPose = { LeftLeg: [-1.5, 0, 0.08], RightLeg: [-1.5, 0, -0.08], y: -1.55 };
