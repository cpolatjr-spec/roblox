// Poses of the giant from over the wall (same skeleton as blender/build_wall_giant.py).
import { lerp } from './util.js';
// arm [x, z]: x < 0 swings forward and up, z > 0 away from the body; fore the same; both sides mirrored; ...L / ...R override one side
export const GPOSE = {
  stand: { arm: [0.05, 0.10], fore: [-0.25, 0] },
  walk: { arm: [0.05, 0.16], fore: [-0.45, 0], torso: [0.10, 0, 0] },
  cheek: { armR: [-1.25, 0.28], foreR: [-2.05, -0.55], handR: [-0.1, 0], arm: [0.10, 0.45], fore: [-0.7, 0], torso: [-0.10, 0, 0.04], head: [-0.16, 0, -0.12] },
  stomp: { thighR: [-1.55, 0.10], shinR: 1.30, footR: 0.10, arm: [-0.15, 0.75], fore: [-0.7, 0], torso: [0.20, 0, 0], head: [0.42, 0, 0] },
  kick: { thighR: [-1.25, 0.05], shinR: 0.15, footR: -0.2, arm: [-0.1, 0.9], fore: [-0.5, 0], torso: [-0.24, 0, 0], head: [0.30, 0, 0] },
  windup: { thighR: [0.75, 0.05], shinR: 0.9, footR: 0.3, arm: [-0.1, 0.8], fore: [-0.6, 0], torso: [0.20, 0, 0], head: [0.05, 0, 0] },
  bend: { torso: [1.02, 0, 0], head: [-0.10, 0, 0], thigh: [-0.95, 0.20], shin: 1.15, foot: -0.2, arm: [-0.35, 0.45], fore: [-1.0, 0.1], y: 2.35 },
  kneel: { torso: [0.62, 0, 0], head: [-0.25, 0, 0], thigh: [-1.75, 0.22], shin: 2.35, foot: 0.6, arm: [-0.35, 0.35], fore: [-0.9, 0.1], y: 1.30 },
  offer: { torso: [0.62, 0, 0], head: [-0.05, 0, 0], thigh: [-1.75, 0.22], shin: 2.35, foot: 0.6, arm: [-0.35, 0.35], fore: [-0.9, 0.1], armR: [-1.05, 0.0], foreR: [-0.10, 0], handR: [0.05, 0], y: 1.30 },
  point: { torso: [0.30, 0, 0], head: [-0.20, 0, 0], thigh: [-1.75, 0.22], shin: 2.35, foot: 0.6, arm: [-0.35, 0.35], fore: [-0.9, 0.1], armR: [-1.10, 0.30], foreR: [-2.15, -0.55], handR: [-0.2, 0], y: 1.30 },
  lie: { torso: [1.40, 0, 0], head: [-1.22, 0, 0], thigh: [1.42, 0.14], shin: 0.10, foot: 0.7, arm: [-2.35, 0.75], fore: [-0.75, 0.2], hand: [0.1, 0], y: 1.15 },
  lieOffer: { torso: [1.40, 0, 0], head: [-1.22, 0, 0], thigh: [1.42, 0.14], shin: 0.10, foot: 0.7, arm: [-2.35, 0.75], fore: [-0.75, 0.2], hand: [0.1, 0], armR: [-2.45, 0.25], foreR: [-0.35, 0], handR: [0, 0], y: 1.15 },
  joy: { torso: [-0.10, 0, 0], head: [-0.12, 0, 0], arm: [-2.4, 0.55], fore: [-0.5, 0], thigh: [-1.75, 0.22], shin: 2.35, foot: 0.6, y: 1.30 },
  carry: { arm: [-1.25, 0.05], fore: [-0.55, -0.15], hand: [0.2, 0], torso: [-0.05, 0, 0], head: [0.25, 0, 0] },
  hips: { arm: [0.25, 0.75], fore: [-1.35, -0.9], hand: [0, 0], torso: [0, 0, 0], head: [0.15, 0, 0] },
  // over the wall: both arms up and forward, the hands hang over the edge
  peek: { arm: [-2.05, 0.30], fore: [-0.10, -0.05], hand: [1.15, 0], torso: [0.10, 0, 0], head: [0.02, 0, 0] },
  climb: { arm: [-1.55, 0.45], fore: [-0.9, -0.1], hand: [0.8, 0], torso: [0.42, 0, 0], head: [-0.20, 0, 0], thighR: [-1.6, 0.25], shinR: 1.2, thighL: [0.1, 0.1] },
  grab: { armL: [-1.15, -0.05], foreL: [-0.45, 0], handL: [0.1, 0], arm: [0.1, 0.45], fore: [-0.8, 0], torso: [0.30, 0.10, 0], head: [0.20, 0.10, 0] },
  lift: { armL: [-1.55, 0.10], foreL: [-1.05, -0.30], handL: [0.0, 0], arm: [0.1, 0.5], fore: [-0.9, 0], torso: [-0.08, 0, 0], head: [-0.05, 0, 0] },
  eat: { armL: [-1.95, 0.05], foreL: [-1.35, -0.42], handL: [-0.35, 0], arm: [0.1, 0.5], fore: [-1.0, 0], torso: [-0.16, 0, 0], head: [-0.38, 0, 0] },
  roll: { armR: [-1.45, 0.15], foreR: [-1.15, -0.35], handR: [0, 0], armL: [-1.25, 0.35], foreL: [-1.35, -0.35], torso: [0, 0, 0], head: [0.10, 0, 0] },
  hit: { arm: [-0.9, 0.95], fore: [-0.5, 0], torso: [-0.45, 0.25, 0.10], head: [-0.45, 0.35, 0.15], thighL: [-0.55, 0.2], shinL: 0.5, thighR: [0.15, 0.15], shinR: 0.2 },
  fly: { arm: [-1.35, 0.80], fore: [-0.5, 0], torso: [0.30, 0, 0], head: [0.20, 0, 0], thigh: [-0.95, 0.25], shin: 0.7, foot: 0.3 },
  swat: { armR: [-2.55, 0.35], foreR: [-0.9, -0.2], handR: [-0.2, 0], armL: [0.2, 0.6], foreL: [-0.8, 0], torso: [0.05, -0.15, 0], head: [0.25, 0.1, 0] },
  smack: { armR: [-1.35, 0.02], foreR: [-2.05, -0.30], handR: [-0.2, 0], armL: [0.2, 0.6], foreL: [-0.8, 0], torso: [0.05, 0.1, 0], head: [0.05, 0, 0.18] },
  spread: { arm: [-0.35, 1.25], fore: [-0.35, 0], hand: [0, 0], torso: [-0.18, 0, 0], head: [-0.35, 0, 0], thigh: [0, 0.16] },
};
const Z0 = { torso: [0, 0, 0], head: [0, 0, 0], thigh: [0, 0.05], arm: [0, 0.05], fore: [-0.08, 0], hand: [0, 0], shin: 0, foot: 0, y: 2.80 }, LR = ['arm', 'fore', 'hand', 'thigh', 'shin', 'foot'];
export const full = a => { const o = {}; for (const n in Z0) o[n] = a[n] ?? Z0[n]; for (const n of LR) { o[n + 'L'] = a[n + 'L'] ?? o[n]; o[n + 'R'] = a[n + 'R'] ?? o[n]; } return o; };
export const mixG = (a, b, k) => { const p = full(a), q = full(b), o = {}; for (const n in p) o[n] = Array.isArray(p[n]) ? p[n].map((v, i) => lerp(v, q[n][i], k)) : lerp(p[n], q[n], k); return o; };
export const tweakG = (a, d) => { const p = full(a); for (const n in d) p[n] = Array.isArray(d[n]) ? p[n].map((v, i) => v + (d[n][i] || 0)) : p[n] + d[n]; return p; };

