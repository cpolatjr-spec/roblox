// Small shared helpers: easing, seeded random, value noise, the cave floor height, layout constants.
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

// value noise (2D / 3D), smooth, deterministic
const hash2 = (x, y) => { const s = Math.sin(x * 127.1 + y * 311.7) * 43758.5453; return s - Math.floor(s); };
const hash3 = (x, y, z) => { const s = Math.sin(x * 127.1 + y * 311.7 + z * 74.7) * 43758.5453; return s - Math.floor(s); };
const sm = t => t * t * (3 - 2 * t);
export function noise2(x, y) {
  const xi = Math.floor(x), yi = Math.floor(y), xf = sm(x - xi), yf = sm(y - yi);
  const a = hash2(xi, yi), b = hash2(xi + 1, yi), c = hash2(xi, yi + 1), d = hash2(xi + 1, yi + 1);
  return lerp(lerp(a, b, xf), lerp(c, d, xf), yf);
}
export function noise3(x, y, z) {
  const xi = Math.floor(x), yi = Math.floor(y), zi = Math.floor(z), xf = sm(x - xi), yf = sm(y - yi), zf = sm(z - zi);
  const l = (dz) => lerp(lerp(hash3(xi, yi, zi + dz), hash3(xi + 1, yi, zi + dz), xf), lerp(hash3(xi, yi + 1, zi + dz), hash3(xi + 1, yi + 1, zi + dz), xf), yf);
  return lerp(l(0), l(1), zf);
}
export const fbm2 = (x, y) => noise2(x, y) * 0.5 + noise2(x * 2.1, y * 2.1) * 0.27 + noise2(x * 4.3, y * 4.3) * 0.15 + noise2(x * 9.1, y * 9.1) * 0.08;
export const fbm3 = (x, y, z) => noise3(x, y, z) * 0.55 + noise3(x * 2.2, y * 2.2, z * 2.2) * 0.28 + noise3(x * 4.7, y * 4.7, z * 4.7) * 0.17;

// ---------------- layout (world coordinates, y up; the cloud sea is at y = 0) ----------------
// The course runs along +z: START platform -> laser bridge (stage 1) -> glass stairs over the lava basin (stage 2)
// -> the storm path with the hammers (stage 3, last checkpoint) -> the final tower wrapped in the rainbow spiral.
export const START = { x: 0, y: 60, z: 0, r: 9 };
export const BR1 = { y: 66, z0: 16, z1: 74, w: 3.2 };                 // laser bridge (deck top at y)
export const LASERS = [24, 28, 32, 46, 60];                           // z of the spinning laser rotors
export const CP1 = { x: 0, y: 66, z: 82 };                            // checkpoint 1 (platform top)
export const LAVA = { y: 40, c: [0, 128], r: 70 };                    // lava basin under the glass stairs
export const GLASS = Array.from({ length: 9 }, (_, i) => ({ x: (i % 2 ? 2.2 : -2.2), y: 68 + i * 3.4, z: 92 + i * 6.6 }));
export const CP2 = { x: 0, y: 100, z: 153 };                          // checkpoint 2
export const PATH3 = { y: 100, z0: 170, z1: 236, w: 2.6 };            // the narrow storm path
export const HAMMERS = [186, 200, 214];                               // z of the three hammer pivots
export const CP3 = { x: 0, y: 100, z: 246 };                          // the last checkpoint (the cage)
export const TOWER = { x: 0, z: 330, r: 10, top: 300, stepR: 17 };    // the last tower; master flag at its top
export const STEP0 = 104;                                             // first spiral step height
export const ROOM = { x: 4000, y: 600, z: 0 };                          // the bedroom set (far away)
export const CAGE = { x: -4000, y: 0, z: 0, r: 15 };                  // inside the flag: the cage set
export const groundY = () => 0;
export function spiralAt(y) { const a = (y - STEP0) * 0.22; return [TOWER.x + Math.cos(a) * TOWER.stepR, y, TOWER.z + Math.sin(a) * TOWER.stepR, a]; }
