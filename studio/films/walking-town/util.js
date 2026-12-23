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
// town: Pebble the turtle stands (or walks) at the origin and faces +z; the bell tower is at the origin, y = 0 is the plaza on his shell, the ground
//       lies at y = G. While he walks, the landscape runs towards -z (S.gz). The tail, the last street and the mountain are at -z.
// room: the bell keeper's bedroom, with the same landscape outside the window
export const SETX = { town: 0, room: 0 };
export const G = -80, RX = 62, RZ = 78, TIP = [0, -14, 122];
export const domeY = (x, z) => { const d = (x / RX) ** 2 + (z / RZ) ** 2; return -26 * (1 - Math.sqrt(Math.max(0, 1 - d))); };
export const hOf = (x, z) => domeY(x, z) * ss(13, 22, Math.hypot(x, z));          // the shell's surface: flat in the middle
export const GARDEN = [30, 14], ROPE = [57, 6];                                  // vegetable garden, and where the bell rope goes over the edge
