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
// town: a deck on stilts (top at y = 0) at the origin; the lake lies towards +z with its middle at LAKE; the pier runs from the deck to z = 104. S.water = height of the water.
// hill: the funeral on a green hilltop. room: Grandpa's parlour. deep: the bottom of the lake, Olly sits at z = 74.
export const SETX = { town: 0, hill: 0, room: 0, deep: 0 };
export const LAKE = [0, 130], LR = 180, PLAY = [0, 128];                         // middle and radius of the lake, the old playground on its floor
export const bedY = (x, z) => { const r = Math.hypot(x - LAKE[0], z - LAKE[1]) + 9 * (fbm(x * 0.03, z * 0.03) - 0.5); const h = ss(LR + 4, 420, r);
  return -27 * (1 - ss(96, LR - 8, r)) - 1.5 + (r < LR ? 1.4 * (fbm(x * 0.09, z * 0.09) - 0.5) * ss(20, 40, Math.hypot(x - PLAY[0], z - PLAY[1])) : 0) + h * (24 + 96 * fbm(x * 0.008 + 3, z * 0.008 + 7)); };
export const deepY = (x, z) => 3.2 * (fbm(x * 0.05 + 4, z * 0.05 + 9) - 0.5) * ss(5, 16, Math.hypot(x, z)) + 26 * ss(70, 170, Math.hypot(x, (z - 40) * 0.8)) * (0.4 + fbm(x * 0.02, z * 0.02));
