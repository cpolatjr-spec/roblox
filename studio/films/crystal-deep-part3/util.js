// Small shared helpers: easing, seeded random, value noise, the cave floor height, layout constants.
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

// value noise (2D / 3D), smooth, deterministic
const hash2 = (x, y) => { const s = Math.sin(x * 127.1 + y * 311.7) * 43758.5453; return s - Math.floor(s); };
const hash3 = (x, y, z) => { const s = Math.sin(x * 127.1 + y * 311.7 + z * 74.7) * 43758.5453; return s - Math.floor(s); };
const sm = t => t * t * (3 - 2 * t);
export function noise2(x, y) {
  const xi = Math.floor(x), yi = Math.floor(y), xf = sm(x - xi), yf = sm(y - yi);
  const a = hash2(xi, yi), b = hash2(xi + 1, yi), c = hash2(xi, yi + 1), d = hash2(xi + 1, yi + 1);
  return lerp(lerp(a, b, xf), lerp(c, d, xf), yf);
}
export function noise3(x, y, z) {
  const xi = Math.floor(x), yi = Math.floor(y), zi = Math.floor(z), xf = sm(x - xi), yf = sm(y - yi), zf = sm(z - zi);
  const l = (dz) => lerp(lerp(hash3(xi, yi, zi + dz), hash3(xi + 1, yi, zi + dz), xf), lerp(hash3(xi, yi + 1, zi + dz), hash3(xi + 1, yi + 1, zi + dz), xf), yf);
  return lerp(l(0), l(1), zf);
}
export const fbm2 = (x, y) => noise2(x, y) * 0.5 + noise2(x * 2.1, y * 2.1) * 0.27 + noise2(x * 4.3, y * 4.3) * 0.15 + noise2(x * 9.1, y * 9.1) * 0.08;
export const fbm3 = (x, y, z) => noise3(x, y, z) * 0.55 + noise3(x * 2.2, y * 2.2, z * 2.2) * 0.28 + noise3(x * 4.7, y * 4.7, z * 4.7) * 0.17;

// ---------------- layout (world coordinates; floor around y = 0) ----------------
export const CAVE = { c: [0, -60], wallR: 425, wallTop: 115, domeH: 140 };
export const TOWER = { x: 0, z: -120, top: 236, balY: 72, balR: 27, doorZ: -105 };
export const CANAL = { x0: 60, x1: 76, lavaY: -24, floorY: -40, z0: -470, z1: 410 };
export const BRIDGE = { z: 20, y: 0, w: 3.0 };
export const LEDGE = { y: -12, x0: 72.6, z0: 22.6, z1: 29.5 };
export const CRACK = { z0: 24.2, z1: 27.0, y0: -12, y1: -1.5, depth: 15 };
export const GATE = { x: -100, z: -70 };
export const MARKET = { x: -10, z: -12, r: 11 };
export const TUN = { x: 3000, z: 0 };                       // the deep tunnel set, far from the cavern
export const riverZ = x => 30 + 6 * Math.sin(x / 40) + 3 * Math.sin(x / 13 + 1);
export const fissureX = z => 205 + 32 * Math.sin(z / 70) + 10 * Math.sin(z / 23);
export const LAKES = [{ x: -330, z: -230, r: 52, fall: [-372, 100, -268] }, { x: 345, z: -175, r: 44, fall: [392, 86, -196] }];

// floor height of the cavern (no trench walls; the canal walls are separate meshes)
export function floorH(x, z) {
  let h = (fbm2(x * 0.012, z * 0.012) - 0.5) * 7 + (noise2(x * 0.08, z * 0.08) - 0.5) * 0.8;
  const dx = x - CAVE.c[0], dz = z - CAVE.c[1], r = Math.hypot(dx, dz);
  h += Math.max(0, r - 330) ** 1.6 * 0.06;                                   // floor rises into the walls
  const dv = Math.hypot(x, z); h *= THREE.MathUtils.smoothstep(dv, 25, 90);        // the village sits on a flat floor
  const dT = Math.hypot(x - TOWER.x, z - TOWER.z); h *= THREE.MathUtils.smoothstep(dT, 30, 60);
  const dR = Math.abs(z - riverZ(x)); if (x < CANAL.x0) h -= 2.6 * (1 - THREE.MathUtils.smoothstep(dR, 3.5, 7.5));   // river bed
  for (const L of LAKES) { const d = Math.hypot(x - L.x, z - L.z); h = lerp(h, -6, 1 - THREE.MathUtils.smoothstep(d, L.r - 6, L.r + 4)); }
  const dF = Math.abs(x - fissureX(z)); h = lerp(h, -30, 1 - THREE.MathUtils.smoothstep(dF, 5, 11));    // the lava fissure
  if (x > CANAL.x0 - 0.5 && x < CANAL.x1 + 0.5) h = CANAL.floorY;
  return h;
}
export const groundY = (x, z) => (x > CANAL.x0 - 1 && x < CANAL.x1 + 1) ? 0 : Math.max(floorH(x, z), -1.2);

// ---------------- part 3 ----------------
export const HATCH = { x: -268, z: -226 };                  // the shore where the egg hatches (lake 0, under its waterfall)
export const DRILL = { x: -100, z0: -50, z1: -37 };          // the drill waits at the mine gate, head toward +z, and charges
export const HOLE = { x: 40, y: 232, z: -50, r: 26 };         // where the dragons break through the cave ceiling
export const SKY = { x: 9000, z: 0 };                         // the outside world (the cave mouth is at its centre)
export const WEDGE = { a: 0.42, r0: 18.5 };                   // the part of the balcony floor that drops away (around +z)
