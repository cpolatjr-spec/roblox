// Small shared helpers: easing, seeded random, value noise, ground height and the backyard layout.
// Scale: the shrunk hero is 5 units tall (scale 1). Normal-size people use scale NS (30), so 1 unit is about 1.2 cm.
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

const hash2 = (x, y) => { const s = Math.sin(x * 127.1 + y * 311.7) * 43758.5453; return s - Math.floor(s); };
const sm = t => t * t * (3 - 2 * t);
export function noise2(x, y) {
  const xi = Math.floor(x), yi = Math.floor(y), xf = sm(x - xi), yf = sm(y - yi);
  const a = hash2(xi, yi), b = hash2(xi + 1, yi), c = hash2(xi, yi + 1), d = hash2(xi + 1, yi + 1);
  return lerp(lerp(a, b, xf), lerp(c, d, xf), yf);
}
export const fbm2 = (x, y) => noise2(x, y) * 0.5 + noise2(x * 2.1, y * 2.1) * 0.27 + noise2(x * 4.3, y * 4.3) * 0.15 + noise2(x * 9.1, y * 9.1) * 0.08;

// ---------------- layout ----------------
export const NS = 30;                                         // normal-size scale for people
export const FENCE = { x: -160, z0: -700, z1: 1700, h: 100, gapZ: 1124 };   // fence between our yard (+x) and Mr. Grubbs's (-x)
export const P0 = [-100, 0, 0];                               // where the hero stands when he is sprayed
export const GR0 = [-196, 0, 0];                              // Mr. Grubbs behind the fence
export const ROSES = { x: -196, z0: -140, z1: 160 };          // his rose bushes along the fence
export const JUNGLE = { x0: -150, x1: 170, z0: -70, z1: 260 };
export const LADY = [-60, 0, 70], HOPPER = [-130, 0, 100], WEB = { x: -95, z: 150, y: 16, r: 15 };
export const TRAIL = { z: 205, x0: -150, x1: 420 };           // the ant highway (ants walk +x)
export const HILL = { x: 350, z: 205, r: 46, h: 30 };          // the anthill
export const SPRINK = [[250, 300], [400, 380], [230, 560]];   // sprinkler heads
export const RIVER = { x: 300, z0: 300, z1: 990, w: 34, y: 1.2 };   // the flood channel along +z (centre line riverX(z))
export const riverX = z => RIVER.x + 18 * Math.sin((z - RIVER.z0) / 110) + 8 * Math.sin(z / 37);
export const FROG = [riverX(800) - 6, 0, 800];
export const PATIO = { x0: -140, x1: 470, z0: 1000, z1: 1290, y: 6, slab: 62, gap: 5 };
export const CRACKZ = 1124;                                   // the crack the hero dives into (between slab rows)
export const HOUSE = { x0: -150, x1: 560, z: 1300, depth: 520, h: 430, roof: 190 };
export const GARAGE = { x0: -640, x1: -330, z0: 985, z1: 1265, h: 230 };   // door on the +x side, facing the fence gap
export const BENCH = { x0: -600, x1: -440, z0: 1000, z1: 1045, y: 72 };      // workbench along the -z wall... (top at y 72)
export const SHELF = { x: -628, z0: 1010, z1: 1245, ys: [92, 124, 156], d: 26 }; // shelves on the back wall (x = -628)
export const ROOM = { x: 4000, z: 0 };                        // the kid's room set (the jar on the shelf)
export const KIDROSE = [500, 0, 930];                         // our rose bush, near the patio

export function groundY(x, z) {
  if (x > PATIO.x0 && x < PATIO.x1 && z > PATIO.z0 && z < PATIO.z1) return PATIO.y;
  return 0;
}
