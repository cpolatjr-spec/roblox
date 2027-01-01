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
// Part 2: a second, bigger cavern of the Crystal Deep: the Mushroom Forest in the south (+z), the Underground Lake in the
// middle, the far shore in the north (-z) under two waterfalls, the Baron's tower far away in the south-east.
export const CAVE = { c: [0, 0], wallR: 520, wallTop: 115, domeH: 150 };
export const TOWER = { x: 230, z: 330, top: 236, balY: 72, balR: 27 };        // rotated: door and balcony face -z (the lake)
export const LAKE = { x: 0, z: -110, rx: 330, rz: 250, y: -0.9 };
export const FOREST = { x: -120, z: 300, r: 135 };
export const CLEAR = { x: -100, z: 250 };                                        // the clearing where the golems find them
export const BIGM = { x: -148, z: 262, h: 52, r: 24 };                           // the biggest mushroom (Nib's rock)
export const SHORE = { x: 0, z: -385 };
export const BUMP = { x: -168, z: 260 };                                          // where the Baron waits
export const NEAR = { x: 14, z: 142 };                                           // the old boat on the near shore
export const FALLS = [{ fall: [-140, 96, -472], to: [-128, -420] }, { fall: [124, 86, -478], to: [116, -428] }];
// the golems' march through the forest: lane z and start x at line 6, walking +x at GW world units/s until the cap bursts
export const GL = [[236, -214], [250, -219], [270, -214], [282, -219], [224, -214]], GW = 2.9, GT0 = 28.2;
export const TUN = { x: 3000, z: 0 };                       // the tunnel set, far from the cavern
export const fissureX = z => 405 + 22 * Math.sin(z / 70) + 8 * Math.sin(z / 23);
export const lakeD = (x, z) => Math.hypot((x - LAKE.x) / LAKE.rx, (z - LAKE.z) / LAKE.rz);

// floor height of the cavern
export function floorH(x, z) {
  let h = (fbm2(x * 0.012, z * 0.012) - 0.5) * 7 + (noise2(x * 0.08, z * 0.08) - 0.5) * 0.8;
  const r = Math.hypot(x - CAVE.c[0], z - CAVE.c[1]);
  h += Math.max(0, r - 420) ** 1.6 * 0.06;                                   // floor rises into the walls
  h *= 0.35 + 0.65 * THREE.MathUtils.smoothstep(Math.hypot(x - CLEAR.x, z - CLEAR.z), 20, 70);
  h *= 0.3 + 0.7 * THREE.MathUtils.smoothstep(Math.hypot(x - SHORE.x, z - SHORE.z), 25, 80);
  const d = lakeD(x, z);
  h = lerp(h, -12, 1 - THREE.MathUtils.smoothstep(d, 0.93, 1.04));             // the lake basin
  h = lerp(h, Math.min(h, 0.2), 1 - THREE.MathUtils.smoothstep(d, 1.0, 1.12)); // flat beaches
  for (const F of FALLS) { const dd = Math.hypot(x - F.to[0], z - F.to[1]); h = lerp(h, -5, 1 - THREE.MathUtils.smoothstep(dd, 14, 22)); }
  if (Math.abs(z) < 260) { const dF = Math.abs(x - fissureX(z)); h = lerp(h, -30, 1 - THREE.MathUtils.smoothstep(dF, 5, 11)); }
  return h;
}
export const groundY = (x, z) => Math.max(floorH(x, z), -1.2);
