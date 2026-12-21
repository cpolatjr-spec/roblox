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

// ---------------- layout ----------------
// STREET (x = 0): the road runs along z; the bus lane is at x = LANE, the pavement at x -12..-22, the poster wall at x = WALLX
// (facing +x). RIDE (x = 3000): the bus stands still at the origin of the set and the world outside changes (S.env).
export const LANE = -5.2, WALLX = -23, RIDE = 3000, STOPZ = 6;
// BUS local coordinates: floor y = 0 (FLOOR above the ground), front +z, the door on the -x side (the kerb), driver at +x.
export const FLOOR = 1.7;
export const ROWS = [-9.5, -6, -2.5, 1, 4.5, 8];      // seat rows (z), one kid per bench at x = +-SEATX
export const SEATX = 3.1;
export const DOORZ = 13.3;                            // centre of the door (z 11.2 .. 15.4)
export const DRIVER = [2.9, 0.15, 12.9];
export const CORDX = 1.9, CORDY = 5.75;
// The home stop: the lit window with "me" in it (world x offset from RIDE)
export const HOME = { x: -34, z: 13, win: [-35.6, 1.0, 19.5] };
// the kids on the posters, in poster order (4 named models + 8 recoloured extras)
export const KIDS = [
  { key: 'leo', hs: 'wolf', name: 'LEO', skin: '#9a6844', hair: '#2a201c', top: '#2f9e5a', cap: '#f07a1e' },
  { key: 'nora', hs: 'tails', name: 'NORA', skin: '#f2ceb0', hair: '#7a4420', top: '#7a4ab4', plaits: 1 },
  { key: 'sam', hs: 'curtain', name: 'SAM', skin: '#f6d4b4', hair: '#e0b54e', top: '#2c56a8', glasses: 1 },
  { key: 'ruby', hs: 'bob', name: 'RUBY', skin: '#f8dcc8', hair: '#d2481c', top: '#1a9aa0', curls: 1 },
  { key: 'x0', hs: 'wolf', name: 'MAX', model: 'leo', skin: '#f0c8a0', hair: '#8a5a2a', top: '#d8443a', cap: '#2a5ac0' },
  { key: 'x1', hs: 'tails', name: 'IVY', model: 'nora', skin: '#8a5a3a', hair: '#1a1210', top: '#2f9e7a', plaits: 1, main: '#f4f0e0' },
  { key: 'x2', hs: 'curtain', name: 'BEN', model: 'sam', skin: '#c89070', hair: '#2a1a10', top: '#c8641e' , glasses: 1 },
  { key: 'x3', hs: 'bob', name: 'ZOE', model: 'ruby', skin: '#6a4430', hair: '#120e0c', top: '#e8508a', curls: 1 },
  { key: 'x4', hs: 'wolf', name: 'FINN', model: 'leo', skin: '#f6d4b4', hair: '#d2581c', top: '#6a4ab8', cap: '#e8c030' },
  { key: 'x5', hs: 'tails', name: 'MIA', model: 'nora', skin: '#e8b890', hair: '#e0b850', top: '#d84a4a', plaits: 1, main: '#d8ecff' },
  { key: 'x6', hs: 'curtain', name: 'JACK', model: 'sam', skin: '#7a4e34', hair: '#141010', top: '#2a7a3a', glasses: 1 },
  { key: 'x7', hs: 'bob', name: 'LILY', model: 'ruby', skin: '#f2c8a4', hair: '#5a2c14', top: '#f0a020', curls: 1 },
];
// seat of kid i: Leo at the back on the kerb side, the others filling the bus
export const SEAT = [[0, -1], [5, -1], [5, 1], [4, -1], [4, 1], [3, -1], [3, 1], [2, -1], [2, 1], [1, -1], [1, 1], [0, 1]];
