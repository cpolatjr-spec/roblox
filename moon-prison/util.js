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

// ---------------- layout: sets far apart on the x axis; inside a set, coordinates are relative to its origin ----------------
// town: cobbled square at the origin, street along z, town wall with its gate at z = WALLZ, meadow behind it, the moon at MOON over the meadow
// sky: clouds on the way up      moon: hall of cells (radius HR) at the origin, corridor from z = -HR to -CORR, king's cell behind z = +HR, window at -x
// home: the door frame with the carved numbers
export const SETX = { town: 0, sky: 4000, moon: 8000, home: 12000 };
export const WALLZ = 64, WALLH = 15, TOWER = [-19, 0, 33], BAKERY = [16.5, 0, 17], MEAL = [0, 0, 27], MOON = [0, 330, 620], MR = 150;
export const HR = 27, HH = 27, CORR = 118, CW = 9, KW = 9, KH = 19;
export const CLASSC = { crescent: '#58c8ff', half: '#ff9a30', full: '#ff3040' };

// ---------------- numbers carved by hand (the 2 has a little curl at the end) ----------------
const DIG = { 0: [[0.5, 0], [0.12, 0.3], [0.1, 0.95], [0.5, 1.4], [0.9, 1.0], [0.88, 0.32], [0.5, 0]], 1: [[0.22, 0.34], [0.58, 0.0], [0.56, 0.7], [0.58, 1.4]],
  2: [[0.08, 0.36], [0.26, 0.05], [0.62, 0.0], [0.82, 0.3], [0.6, 0.78], [0.06, 1.32], [0.4, 1.24], [0.82, 1.38], [1.18, 1.26], [1.24, 0.98], [1.04, 0.86], [0.92, 1.02], [1.04, 1.12]],
  3: [[0.12, 0.12], [0.5, 0.0], [0.82, 0.28], [0.44, 0.62], [0.88, 0.95], [0.5, 1.4], [0.08, 1.22]], 4: [[0.62, 1.4], [0.64, 0.7], [0.66, 0.0], [0.34, 0.5], [0.04, 0.94], [0.5, 0.94], [0.98, 0.92]],
  5: [[0.86, 0.02], [0.5, 0.03], [0.22, 0.04], [0.16, 0.6], [0.55, 0.52], [0.9, 0.9], [0.55, 1.38], [0.1, 1.24]], 6: [[0.74, 0.04], [0.3, 0.45], [0.12, 0.98], [0.46, 1.4], [0.84, 1.05], [0.5, 0.72], [0.18, 0.98]],
  7: [[0.08, 0.06], [0.5, 0.06], [0.9, 0.03], [0.6, 0.65], [0.38, 1.4]], 8: [[0.72, 0.16], [0.4, 0.0], [0.2, 0.32], [0.55, 0.66], [0.84, 1.05], [0.48, 1.4], [0.14, 1.05], [0.5, 0.64], [0.78, 0.3], [0.62, 0.06]], 9: [[0.82, 0.36], [0.5, 0.68], [0.16, 0.38], [0.46, 0.0], [0.82, 0.3], [0.78, 0.9], [0.56, 1.4]] };
const SHARP = { 1: 1, 4: 1, 7: 1 };
export function drawNumber(g, text, x, y, h, part = 1) {             // y = top, h = height; strokeStyle and lineWidth are the caller's
  const u = h / 1.4; let cx = x; g.lineCap = g.lineJoin = 'round';
  for (const c of String(text)) { const P = DIG[c].map(p => [cx + p[0] * u, y + p[1] * u]), n = Math.max(2, Math.ceil(P.length * part)); g.beginPath(); g.moveTo(...P[0]);
    if (SHARP[c]) for (let i = 1; i < n; i++) g.lineTo(...P[i]); else { for (let i = 1; i < n - 1; i++) g.quadraticCurveTo(P[i][0], P[i][1], (P[i][0] + P[i + 1][0]) / 2, (P[i][1] + P[i + 1][1]) / 2); g.lineTo(...P[n - 1]); } g.stroke(); cx += u * (c === '1' ? 0.85 : 1.15); }
}
