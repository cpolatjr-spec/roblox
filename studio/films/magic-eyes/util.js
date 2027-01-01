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
// town: the square at the origin (radius 27, y = 0). Behind it (+z) the cliff rises in four terraces full of bathhouses. A ravine cuts it at x = RAV: the hot spring lies in it, the rope
// bridge crosses it at z = 0. The town gate stands at GATE, west. In front (-z) the land falls into a sea of clouds. The giant stands on the empty terraces.
// room: Mom's kitchen. bed: the bedroom. class: the classroom. void: what he sees with his eyes closed. party: four roofs and a birthday. cu: extreme close-ups of eyes.
export const SETX = { town: 0, room: 0, bed: 0, class: 0, void: 0, party: 0, cu: 0 };
export const TZ = [29, 57, 87, 119], TY = [0, 14, 30, 48, 68], RAV = 57, RAVY = -11, GATE = [-78, 0, 0];
export const terr = z => { let y = 0; TZ.forEach((q, i) => { y += (TY[i + 1] - TY[i]) * ss(q - 0.4, q + 0.6, z); }); return y; };
export const ravX = z => RAV + 4 * Math.sin(z * 0.05);
export function groundY(x, z) { const n = fbm(x * 0.012 + 3, z * 0.012 + 7), ax = Math.abs(x); let h = terr(z) + ss(150, 330, z) * (170 * n + 10) + ss(128, 250, ax) * (150 * fbm(x * 0.01 + 9, z * 0.01) + 6);
  const r = Math.abs(x - ravX(z)), w = 1 - ss(12, 16, r + 1.5 * fbm(x * 0.2, z * 0.2)); if (z < 78) h = lerp(h, RAVY, w * (1 - ss(66, 76, z)));
  const edge = -36 + 5 * Math.sin(x * 0.07) + 3 * Math.sin(x * 0.19); h -= 95 * ss(0, 26, edge - z); return h; }
export const bridgeY = x => -2.4 * Math.max(0, 1 - ((x - 57.5) / 15) ** 2);
export const LION = [48.2, -9.6, -13];                                                   // the stone lion that wears the crown, under the bridge
export const STEAM = (() => { const L = []; for (let z = -26; z <= 60; z += 7) L.push([ravX(z) + 5 * Math.sin(z), RAVY + 1.4, z, 3.2]); for (const [x, z] of [[-17, 25], [17, 25], [-34, 26], [30, 24], [-68, 24], [90, 24]]) L.push([x, 9, z, 2.0]); for (const [x, y, z] of [[-30, 15, 40], [22, 15, 38], [-60, 15, 42], [0, 31, 66], [-40, 31, 70], [34, 31, 66], [-20, 49, 97], [60, 49, 98], [-80, 31, 72]]) L.push([x, y, z, 2.8]); return L; })();
