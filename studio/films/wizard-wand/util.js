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

// ---------------- layout (world coordinates, floor y = 0 in every set; sets far apart, one visible at a time) ----------------
// HALL: the Great Hall of Spellhollow Academy at the origin. Long axis z (doors at z +60, stage at z -46, 3 high).
//   Students stand in rows on both sides (|x| 8..22), the chosen kid steps into the circle at SPOT.
export const HALL = { x: 0, z: 0, w: 56, len: 130, h: 46, stageZ: -46, stageY: 3 };
export const SPOT = [0, -24];                       // the glowing circle where a wand picks you
export const BOX = [-19, -36];                      // the dusty box in the corner
export const HERO_ROW = [9, -12];                   // where the hero waits in the crowd (front row, right side of the aisle)
// CITY: the floating city at x = 3000: the plaza island top at y 0, towers all around, Grimvale's tower at TOWER.
export const CITY = { x: 3000, z: 0 };
export const TOWER = [3000, -110, 170];            // x, z, height of the tallest tower (balcony at the top)
// ARENA: the duel arena at x = -3000 on its own floating rock; floor radius 26, stands from r 31 up.
export const ARENA = { x: -3000, z: 0, r: 26 };
// LIB: the Forbidden Library at x = 6000: floating staircases above a dark pit, the stone table at the bottom (y 0).
export const LIB = { x: 6000, z: 0, top: 70 };
// CAVE: the crystal caves at x = 9000: the hero lands at the origin of the cave, the Grand Dragon lies at z -26.
export const CAVE = { x: 9000, z: 0, dragonZ: -30 };
