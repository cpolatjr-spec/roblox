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
export const bump = (t, a, b) => Math.sin(Math.PI * clamp01((t - a) / (b - a)));
export const v3 = (a, b, c) => new THREE.Vector3(a, b, c);
export function rnd(seed) { let s = seed >>> 0 || 1; return () => ((s = Math.imul(s ^ (s >>> 15), 2246822519) + 0x9e3779b9 >>> 0) / 4294967296); }

export const hash = (a, b = 0) => { const x = Math.sin(a * 127.1 + b * 311.7) * 43758.5453; return x - Math.floor(x); };
export function vnoise(x, y) { const i = Math.floor(x), j = Math.floor(y), f = x - i, g = y - j, u = f * f * (3 - 2 * f), v = g * g * (3 - 2 * g);
  return lerp(lerp(hash(i, j), hash(i + 1, j), u), lerp(hash(i, j + 1), hash(i + 1, j + 1), u), v); }
export const fbm = (x, y) => vnoise(x, y) * 0.55 + vnoise(x * 2.1, y * 2.1) * 0.28 + vnoise(x * 4.3, y * 4.3) * 0.17;
export const comma = n => String(Math.round(n)).replace(/\B(?=(\d{3})+(?!\d))/g, ',');

const curves = new Map();                                     // Catmull-Rom curves by their list of points (lists that are built per frame are not kept)
export function curveOf(P, keep = false) { if (keep && curves.has(P)) return curves.get(P); const c = new THREE.CatmullRomCurve3(P.map(p => v3(...p)), false, 'centripetal'); if (keep) curves.set(P, c); return c; }

// ---------------- layout: three sets far apart on the x axis; inside a set, coordinates are relative to its origin ----------------
// town: round market square (radius PLAZA) with the golden well at the origin; houses in a ring; castle at z = CASTLE; mountain behind it
// field: the meadow outside the town gate. Town wall and gate at z = GATEZ (behind the heroes), river at z = RIVER, the attackers come from +z
// void: nothing but sky
export const SETX = { town: 0, field: 1500, void: 4000 };
export const PLAZA = 27, PIT = 10, CASTLE = 128, GATEZ = -30, RIVER = 27;
