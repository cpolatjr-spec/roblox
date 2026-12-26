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
// town: the square at the origin (y = 0), the tower stands behind it (axis at z = TZ, its foot at y = TY), the frozen river runs in front (z about -80).
// top:  the same world, moved so that the middle of the tower's roof terrace is the origin (town coordinates minus [0, TH, TZ]).
// f1 .. f4: one hall per floor, home: Mom's room. Every hall is centred on the origin; people come in from -z and look to +z.
export const SETX = { town: 0, top: 0, f1: 0, f2: 0, f3: 0, f4: 0, home: 0 };
export const TZ = 88, TY = 6, NT = 8, STEP = 23, TH = TY + NT * STEP;                  // tower: axis, foot, tiers, height of a tier, height of the terrace
export const tierW = i => lerp(25, 15.5, i / (NT - 1));                                // half the width of tier i
export const GATE = [0, TY, TZ - 25.6], OURS = [-31, 6];                               // the gate; Mom's house
export const riverZ = x => -82 + 15 * Math.sin(x * 0.019 + 0.4) + 5 * Math.sin(x * 0.047);
export function groundY(x, z) {
  const ax = Math.abs(x), n = fbm(x * 0.02 + 5, z * 0.02 + 2), r = Math.hypot(x * 0.9, z - 22);
  let h = 62 * ss(66, 260, r) * (0.5 + 0.9 * n) + 7 * ss(44, 80, r) * n;
  h = lerp(h, h * 0.35, ss(-30, -120, z) * 0.6);
  h = Math.max(h, TY * ss(30, 52, z) * (1 - ss(46, 74, ax)));
  h = lerp(h, TY, ss(50, 58, z) * (1 - ss(130, 150, z)) * (1 - ss(34, 48, ax)));
  const d = Math.abs(z - riverZ(x)); return lerp(-7, h, ss(7.5, 24, d)); }
// every house: [x, z, turn, kind]; the front looks along its own +z
export const HOUSES = (() => { const L = [[-21, -14, PI2(1), 0], [-23, 26, PI2(1) + 0.25, 2], [21.5, -20, -PI2(1), 1], [22, 0, -PI2(1), 2], [24, 22, -PI2(1) - 0.2, 0], [OURS[0], OURS[1], PI2(1), 3], [-22, -34, PI2(1) - 0.1, 1], [23, -39, -PI2(1) + 0.1, 3]], r = rnd(91);
  for (let i = 0; i < 1400 && L.length < 58; i++) { const x = (r() - 0.5) * 230, z = -52 + 175 * r(), a = Math.abs(x); if (a < 38 || (a < 58 && z > 48) || z < riverZ(x) + 24 || L.some(q => Math.hypot(q[0] - x, q[1] - z) < 17.5)) continue; L.push([x, z, (x > 0 ? -1 : 1) * PI2(1) + (r() - 0.5) * 0.9 - (z - 10) * 0.006 * Math.sign(x), Math.floor(r() * 3)]); }
  return L; })();
function PI2(k) { return Math.PI / 2 * k; }
export const CHIM = HOUSES.slice(0, 24).map(([x, z, ry]) => { const cx = 2.4, cz = -2.4; return [x + cx * Math.cos(ry) + cz * Math.sin(ry), groundY(x, z) + 15.6, z - cx * Math.sin(ry) + cz * Math.cos(ry)]; });
