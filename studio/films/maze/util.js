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
// town: the round stone table at the origin (radius TR, top at y = TY), a meadow village around it, the gate of the maze at z = GZ, seven rings of black
//       wall (RINGS), and behind the last ring a beach and the sea (shore at radius SHORE, water at y = SEA). The camera mostly looks to +z.
// maze: inside: blocks of black stone on a grid (pitch 36, corridors 16 wide). The main corridor runs along z at x = 0, cross corridors at z = 18 + 36 j.
// void: the stage for the shoes.
export const SETX = { town: 0, maze: 0, void: 0 };
export const TR = 10, TY = 2.6, GZ = 120, WH = 72, RT = 12, SHORE = 412, SEA = -8, GOAT = [-15, 0, -30];
export const GW = 13;                                       // half the width of the gate and of the corridor behind it
// each ring: radius of the inner face, gaps (angles), radial walls to the next ring (angles). The carving on the table shows exactly this.
export const RINGS = [[120, [0], [1.1, 2.6, 4.2]], [154, [0, 2.0, 4.6], [0.7, 3.3, 5.2]], [188, [0, 1.3, 3.8], [2.4, 4.9]], [222, [0, 2.9, 5.3], [0.9, 3.7, 5.9]], [256, [0.8, 3.4], [1.9, 4.4]], [290, [2.2, 5.0], [0.4, 3.0, 5.6]], [324, [3.9], []]];
export function groundY(x, z) { const r = Math.hypot(x, z); if (r < 336) return r < 26 ? 0 : 0.5 * ss(26, 50, r) * (1 - ss(96, 112, r)) * (fbm(x * 0.05 + 4, z * 0.05) - 0.4) * 2.2 * ss(9, 18, Math.abs(x) + 60 * ss(6, -6, z));
  return -22 * ss(336, 520, r) + 1.6 * (fbm(x * 0.03, z * 0.03) - 0.5) * ss(340, 365, r) * (1 - ss(380, 404, r)); }
// every house: [x, z, turn, kind, size]; the front looks along its own +z, towards the table
export const HOUSES = (() => { const L = [[-21, 38, 0, 0, 1], [22, 36, 0, 1, 1], [-38, 20, 0, 2, 1], [39, 14, 0, 0, 1.05], [-30, 60, 0, 1, 1.05], [31, 62, 0, 2, 1], [-44, -8, 0, 1, 1], [43, -16, 0, 2, 0.95]], r = rnd(41);
  for (let i = 0; i < 1500 && L.length < 34; i++) { const a = r() * 6.283, R = 46 + 60 * Math.sqrt(r()), x = Math.sin(a) * R, z = Math.cos(a) * R; if (R > 104 || (Math.abs(x) < 17 && z > 0) || (Math.abs(x + 8) < 26 && z < -10 && z > -64) || L.some(q => Math.hypot(q[0] - x, q[1] - z) < 19)) continue; L.push([x, z, 0, Math.floor(r() * 3), 0.9 + 0.25 * r()]); }
  L.forEach(h => { h[2] = Math.atan2(-h[0], -h[1]) + (hash(h[0], h[1]) - 0.5) * 0.5; }); return L; })();
export const CHIM = HOUSES.slice(0, 22).map(([x, z, ry, k, s]) => { const [cx, cy, cz] = [[2.6, 11.6, -1.4], [-2.4, 14.6, -1.0], [2.2, 10.6, -1.6]][k]; return [x + s * (cx * Math.cos(ry) + cz * Math.sin(ry)), groundY(x, z) + cy * s, z + s * (-cx * Math.sin(ry) + cz * Math.cos(ry))]; });
// blend of two rows of a table (light, sky): numbers, colours '#rrggbb' and arrays
const hx = c => [1, 3, 5].map(i => parseInt(c.slice(i, i + 2), 16)), px = a => '#' + a.map(v => Math.round(Math.min(255, Math.max(0, v))).toString(16).padStart(2, '0')).join('');
export function blend(a, b, k) { if (k <= 0) return a; if (k >= 1) return b; const o = {}; for (const q in a) { const x = a[q], y = b[q] ?? x; o[q] = typeof x === 'number' ? lerp(x, y, k) : typeof x === 'string' ? px(hx(x).map((v, i) => lerp(v, hx(y)[i], k))) : Array.isArray(x) ? x.map((v, i) => typeof v === 'number' ? lerp(v, y[i], k) : blend({ v }, { v: y[i] }, k).v) : x; } return o; }
export const moodOf = (T, S) => S.mix ? blend(T[S.mix[0]], T[S.mix[1]], clamp01(S.mix[2])) : T[S.sky] || Object.values(T)[0];
