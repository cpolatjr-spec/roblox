// Small shared helpers: easing, seeded random, value noise, and the layout of the film's sets.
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
export const mix3 = (a, b, k) => a.map((x, i) => x + (b[i] - x) * k);
export const bump = (t, a, b) => Math.sin(Math.PI * clamp01((t - a) / (b - a)));
export const v3 = (a, b, c) => new THREE.Vector3(a, b, c);
export function rnd(seed) { let s = seed >>> 0 || 1; return () => ((s = Math.imul(s ^ (s >>> 15), 2246822519) + 0x9e3779b9 >>> 0) / 4294967296); }
export const hash = (a, b = 0) => { const x = Math.sin(a * 127.1 + b * 311.7) * 43758.5453; return x - Math.floor(x); };
export function vnoise(x, y) { const i = Math.floor(x), j = Math.floor(y), f = x - i, g = y - j, u = f * f * (3 - 2 * f), v = g * g * (3 - 2 * g);
  return lerp(lerp(hash(i, j), hash(i + 1, j), u), lerp(hash(i, j + 1), hash(i + 1, j + 1), u), v); }
export const fbm = (x, y) => vnoise(x, y) * 0.55 + vnoise(x * 2.1, y * 2.1) * 0.28 + vnoise(x * 4.3, y * 4.3) * 0.17;

export function curveOf(P) { return new THREE.CatmullRomCurve3(P.map(p => v3(...p)), false, 'centripetal'); }
export const k01 = (lt, a, b, e = 'io') => ease[e](clamp01((lt - a) / (b - a)));
export const ss = (a, b, x) => { const t = clamp01((x - a) / (b - a)); return t * t * (3 - 2 * t); };

// ---------------- layout ----------------
// town: a street along z (|x| < 8), flat until z = 62, then crooked stairs up to the square of the clock tower (z = 100, y = 9). Midnight sleeps there.
// field: hills of purple flowers with the split mountain at z = 420. school: the yard. kitchen, belfry (behind the clock), wedding, room (the last morning), book (on the open book).
export const SETX = { town: 0, field: 3000, school: 6000, kitchen: 7000, belfry: 8000, wedding: 9000, room: 10000, book: 11000 };
export const SQ = 9, TW = [0, SQ, 100], WELL = [0, 0, -30];
export const gy = z => z < 62 ? 0 : z > 78 ? SQ : SQ * (z - 62) / 16;
// the ground of the flower fields (a flat bowl in the middle, hills around it)
export const fieldY = (x, z) => { const r = Math.hypot(x, z * 0.8), k = clamp01((r - 26) / 60); return k * k * (3 - 2 * k) * (7 + 9 * Math.sin(x * 0.021 + 1.2) * Math.cos(z * 0.018 + 0.4) + 4 * Math.sin(x * 0.05 + z * 0.037)) + 0.35 * Math.sin(x * 0.23) * Math.cos(z * 0.19); };
