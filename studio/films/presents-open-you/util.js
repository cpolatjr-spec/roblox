// Small shared helpers: easing, seeded random, value noise, layout constants of this film's sets.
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

// ---------------- layout (floor y = 0 in every set; sets far apart, one visible at a time) ----------------
// TOWN: the snowy square at the origin. Buildings stand along z = -24 facing +z, the big tree at TREE.
export const TREE = [0, -34], BAKERY = [-24, -24], TOYSHOP = [24, -24], SCHOOL = [-52, -24], POST = [52, -24];
export const BAY = [24, 1.7, -14.4];                // floor of the toy shop's display window (the tin mailman stands here)
// TUNNEL: a tube of wrapping paper along y at x = 12000
export const TUN = { x: 12000 };
// FACTORY at x = 3000: the belt runs along -z (x 0, top y BELT) into the wrapping machine's mouth at z = MACHZ
export const FAC = { x: 3000 }, BELT = 3.2, MACHZ = -62, ARMZ = [26, 12, -2, -16, -30];
// SHELF at x = 6000: the shelf wall stands at z = -16; cubby (column c, row r) floor = cub(c, r)
export const SH = { x: 6000, z: -16 }, COLS = 10, ROWS = 12, EMPTY = [4, 1];
export const cub = (c, r) => [SH.x - 27 + c * 6, 1.4 + r * 8.5, SH.z + 2.2];
export const TINY = [SH.x + 6.5, 0, -8.5];          // the tiny Christmas tree with nothing under it
// HOME at x = 9000: the dining room (table centre at the origin, long side along x, guests behind it face +z)
export const HM = { x: 9000 };
