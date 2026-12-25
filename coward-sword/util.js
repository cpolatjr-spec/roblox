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
// town: the square at the origin (radius 27, y = 0), houses in rings round it, a broad lane to +z where the giant comes from; the bell tower at TOWER, the windmill at MILL,
// the river runs along z near x = 92 with the bridge at z = 0, the sword meadow at MEAD, the forest road at FOREST, Grandma's garden at GARDEN. room: the family's round room.
export const SETX = { town: 0, room: 0 };
export const TOWER = [-38, 0, -42], MILL = [-46, 0, 66], MEAD = [0, 0, -100], FOREST = [-104, 0, -8], GARDEN = [52, 0, -66], RIVER = 92;
export const riverX = z => RIVER + 12 * Math.sin(z * 0.021) * ss(14, 60, Math.abs(z));
const ZONES = [[0, 0, 48], [MEAD[0], MEAD[2], 28], [FOREST[0], FOREST[2], 24], [GARDEN[0], GARDEN[2], 16], [RIVER, 0, 26], [MILL[0], MILL[2], 9], [TOWER[0], TOWER[2], 10], [0, 80, 30]];
export function groundY(x, z) { const r = Math.hypot(x, z * 0.92); let m = 1; for (const [a, b, R] of ZONES) m = Math.min(m, ss(R, R + 18, Math.hypot(x - a, z - b)));
  const h = ss(130, 380, r) * (16 + 120 * fbm(x * 0.0075 + 3, z * 0.0075 + 7)) + m * 5.5 * (fbm(x * 0.028 + 9, z * 0.028 + 2) - 0.35);
  const d = Math.abs(x - riverX(z)); return h * ss(12, 60, d) - 7 * (1 - ss(7, 15, d)); }
