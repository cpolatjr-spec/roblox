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
// town: the square at the origin (radius 19, y = 0), hills full of lemon terraces behind (+z) and beside it, a valley in front (-z). The bakery stands at BAKE,
// Mom's garden (where he fell from the sky) at GAR. The Collector stands behind the hills, looking at the camera.
// room: one big room, the bed at x = -22, the kitchen with the pickle shelf at x = 0. dark: the interrogation. moon: the moon.
export const SETX = { town: 0, room: 0, dark: 0, moon: 0 };
export const GAR = [-40, 9, 12], BAKE = [18.5, 0, 12];
export function groundY(x, z) {
  const ax = Math.abs(x), n = fbm(x * 0.018 + 5, z * 0.018 + 2), r = Math.hypot(x, z - 1);
  let h = 70 * ss(14, 165, z + 0.18 * ax) + 46 * ss(16, 130, ax - 0.25 * z) + 16 * (n - 0.4) * ss(24, 70, r);
  h += 90 * ss(170, 420, r) * fbm(x * 0.006 + 9, z * 0.006 + 4) - 46 * ss(26, 150, -z) * (1 - ss(150, 330, r));
  const q = h / 5.5, f = q - Math.floor(q); h = lerp(h, 5.5 * (Math.floor(q) + ss(0.62, 1.0, f)), 0.55 * ss(28, 44, r) * (1 - ss(150, 230, r)));      // lemon terraces
  h = lerp(0, h, ss(20, 31, r)); const g = Math.hypot(x - GAR[0], z - GAR[2]); return lerp(GAR[1], h, ss(11.5, 19, g)); }
// every house: [x, z, turn, kind]; the front looks along its own +z
export const HOUSES = (() => { const L = [[-19, 21.5, Math.PI - 0.55, 1], [-6.5, 25.5, Math.PI - 0.12, 2], [7.5, 25.5, Math.PI + 0.1, 0], [-27, 8, Math.PI / 2 + 0.1, 0], [27, -4, -Math.PI / 2, 1], [-27.5, -9, Math.PI / 2, 2], [-47.5, 27.5, Math.PI - 0.35, 0]], r = rnd(77);
  for (let i = 0; i < 900 && L.length < 62; i++) { const x = (r() - 0.5) * 230, z = 24 + 125 * r() - 30 * (r() < 0.3), R = Math.hypot(x, z); if (R < 38 || Math.hypot(x - GAR[0], z - GAR[2]) < 21 || L.some(q => Math.hypot(q[0] - x, q[1] - z) < 14.5)) continue; L.push([x, z, Math.atan2(-x, -z) + (r() - 0.5) * 0.5, Math.floor(r() * 3)]); }
  return L; })();
export const CHIM = HOUSES.slice(0, 26).map(([x, z, ry]) => { const cx = 2.6, cz = -1.2; return [x + cx * Math.cos(ry) + cz * Math.sin(ry), groundY(x, z) + 14.6, z - cx * Math.sin(ry) + cz * Math.cos(ry)]; });
