// Small shared helpers: easing, seeded random, value noise, the sea's wave height, layout constants.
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

// ---------------- layout (world coordinates; sea level y = 0) ----------------
export const TOWER = { x: 0, z: 0, base: 6, top: 66, r0: 7.6, r1: 5.4, galR: 8.2, roomR: 4.6, roomH: 8, lampY: 70 };
export const DOCK = { x: 7, z0: 18, z1: 44, y: 2.4 };
export const MOOR = [12.5, 0, 38];                                   // the rowboat, tied to the dock
export const COTTAGE = { x: -12.5, z: 4, w: 11, d: 9, h: 6.5 };
export const SUNK = { x: 48, z: 70 };                                // the sunken ship's glow under the surface
export const SHIP0 = [300, 380], SHIP1 = [150, 205], SHIPC = [72, 98];   // the black ship comes in from far out (x, z), then chases to SHIPC
export const INT = { x: 3000, z: 0 };                                // the stairway set (inside the tower)
export const UW = { x: -3000, z: 0, floor: -42 };                    // the underwater set (surface at y = 0)
export const STEP_H = 0.42, STEP_A = 0.21;                           // spiral stairs: rise and turn per step

// the sea's swell (the same 4 waves as the sea shader), x/z in world units
const WV = [[0.8, 0.6, 0.045, 0.55], [-0.4, 0.9, 0.07, 0.32], [0.95, -0.3, 0.11, 0.2], [-0.7, -0.7, 0.03, 0.7]];
export function waveH(x, z, t, swell) {
  let h = 0;
  for (const [dx0, dz0, k, a] of WV) { const l = Math.hypot(dx0, dz0), dx = dx0 / l, dz = dz0 / l; h += a * swell * Math.sin((dx * x + dz * z) * k + t * Math.sqrt(9.8 * k)); }
  return h;
}
// rock height of the island around the tower (for placing actors and props)
export function rockY(x, z) {
  const r = Math.hypot(x - TOWER.x, z - TOWER.z);
  const n = fbm2(x * 0.09 + 3, z * 0.09 - 1);
  if (r < 15) return TOWER.base + (n - 0.5) * 0.4;
  return TOWER.base - Math.pow(Math.max(0, r - 15) / 14, 1.6) * 8 + (n - 0.5) * 1.6;
}
export const groundY = (x, z) => rockY(x, z);
