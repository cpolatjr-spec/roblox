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
// city: summoning plaza at the origin, main street along z, city wall at z = WALLZ, castle hill at z = CASZ, old statue at STAT
// arena: round floor (radius AR), wall AH high, stands above it, the king's balcony on +x, gargoyle with the crown at GARG
// throne: hall along z, big doors at z = -DOORZ, throne at z = +DOORZ - 8      room: the bedroom      void: dark stage for the tiers
export const SETX = { city: 0, arena: 2000, throne: 4000, room: 6000, void: 8000 };
export const WALLZ = -64, WALLH = 15, CASZ = 118, STAT = [0, 0, 30], TOWER = [25, 0, -42];
export const AR = 26, AH = 8, GARG = [-5.2, 8.3, 26.6], BALC = [27, 9.6, 0], HOLE = [9, 24.6];
export const DOORZ = 38, HALLW = 17, HALLH = 30;
export const TIERC = { common: '#b4bfcc', rare: '#2f9dff', epic: '#a94dff', legendary: '#ffa820', forbidden: '#ff1a38' };
