// Light, fog and exposure per mood (S.sky, or S.mix = [from, to, 0..1]). S.sd = direction of the sun (the disc in the sky and its shadows).
const D = { sunD: [-0.42, 0.62, 0.35], sunC: '#ffe2ac', sun: 3.3, rimC: '#fff0c8', rim: 1.5, hemi: 0.95, hc: '#bfe0ff', hg: '#8a9a50', env: 0.28, ex: 0.98, fog: ['#cfe0d8', 0.0012], key: 2.2, kc: '#fff0d8', bt: 2.1 };
const N = { ...D, sunD: [0.40, 0.60, -0.45], sunC: '#8fb4ff', sun: 1.35, rimC: '#ffa050', rim: 2.6, hemi: 0.66, hc: '#4a78d0', hg: '#5a4030', env: 0.12, ex: 1.18, fog: ['#132a5c', 0.0030], key: 7, kc: '#ffdcb0', bt: 1.5 };
export const LIGHT = {
  day: D,
  late: { ...D, sunD: [-0.6, 0.42, 0.40], sunC: '#ffcc80', sun: 3.2, hemi: 0.85, hc: '#c8d0e8', fog: ['#e8c898', 0.0016], rimC: '#ffd890', rim: 2.2 },
  sunset: { ...D, sunD: [-0.5, 0.26, 0.60], sunC: '#ff9a48', sun: 3.0, hemi: 0.70, hc: '#a08ad0', hg: '#8a5a38', env: 0.20, fog: ['#c87a58', 0.0022], rimC: '#ff9a48', rim: 3.4, ex: 1.02, key: 4, bt: 1.8 },
  night: N,
  mazen: { ...N, sun: 1.25, hemi: 0.60, hc: '#3f70d0', hg: '#6a4020', env: 0.10, ex: 1.24, fog: ['#0e2450', 0.0085], rimC: '#ff9a40', rim: 3.0, key: 8 },
  blaze: { ...N, sunC: '#ffb060', sunD: [0.1, 0.8, 0.3], sun: 2.4, hemi: 0.80, hc: '#ff9a50', hg: '#7a3a20', fog: ['#7a3418', 0.0030], rimC: '#ffc060', rim: 3.6, ex: 1.05, bt: 1.6 },
  sea: { ...D, sunD: [0.30, 0.62, 0.55], sunC: '#fff0cc', sun: 3.4, hc: '#c8ecff', hg: '#d8c090', fog: ['#b8dcea', 0.0005], hemi: 0.85, ex: 0.88 },
  eve: { ...D, sunD: [0.25, 0.30, 0.70], sunC: '#ffb060', sun: 2.9, hemi: 0.78, hc: '#c0a0e0', hg: '#b08a60', env: 0.2, fog: ['#f0b088', 0.0008], rimC: '#ffc070', rim: 3.0, key: 4, bt: 1.9 },
  void: { ...N, sunD: [0.35, 0.8, -0.5], sunC: '#fff0dc', sun: 1.5, hemi: 0.40, hc: '#a0b0e0', hg: '#40302c', env: 0.35, fog: ['#04050c', 0.03], rimC: '#c8d8ff', rim: 2.6, ex: 1.12, key: 6, bt: 1.7 },
};
