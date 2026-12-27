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
// One set: a round arena with a whole village on its sand (y = 0). North = +z: the Emperor's throne; south = -z: Grandma's chair beside Otto.
// The wall stands at WALL, the seats climb outwards from it, the golden winners stand on low plinths at RING. The plaza in the middle is open (radius PLAZA).
export const SETX = { town: 0 };
export const WALL = 110, RING = 104, PLAZA = 25, TIERS = 13, TH = 3.2, TD = 5.6, WH = 9, GAP = 0.50;        // GAP = half the opening in the seats for the throne (radians)
export const EMP = [0, 0, 174], ES = 16, STOOL = 14, PLINTH = 1.4;                                    // the Emperor's place and size
export const BAKERY = [31, 0, -13], GONG = [-13, 0, 88], CHAIR = [6.2, 0, -97.5], OTTO = [0, PLINTH, -RING], MURAL = [-WALL + 0.9, 0, 18];
export const HOUSES = (() => { const L = [], r = rnd(31); for (const [R, n, o] of [[42, 14, 0.2], [63, 20, 0.13], [85, 27, 0.1]]) for (let i = 0; i < n; i++) { const a = (i + 0.5) / n * Math.PI * 2 + (r() - 0.5) * 0.06, x = Math.sin(a) * (R + (r() - 0.5) * 5), z = Math.cos(a) * (R + (r() - 0.5) * 5);
  if (Math.abs(x) < 13.5 || Math.abs(z) < 10 || Math.hypot(x - BAKERY[0], z - BAKERY[2]) < 19 || (z < -70 && Math.abs(x) < 30) || (z > 72 && Math.abs(x) < 34) || Math.hypot(x, z) > 91 || [[60, 60], [-62, 58]].some(q => Math.hypot(x - q[0], z - q[1]) < 11)) continue; L.push({ p: [x, 0, z], ry: Math.atan2(-x, -z) + (r() - 0.5) * 0.25, k: Math.floor(r() * 5), s: 0.92 + r() * 0.22, c: r() }); } return L; })();
export const TOWERS = [[-20, 0, 30], [21, 0, 33], [-24, 0, -31], [60, 0, 60], [-62, 0, 58]];
export const tierAt = i => [WALL + 2 + i * TD, WH + i * TH];                                             // [radius, height] of a row of seats
