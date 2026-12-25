// Light, fog and exposure per mood (S.sky).
const day = { sunD: [0.55, 0.66, -0.62], sunC: '#fff0d2', sun: 2.9, rimC: '#ffe8c8', rim: 1.5, hemi: 0.95, hc: '#bcdcf4', hg: '#8a7a6a', env: 0.32, ex: 0.92, fog: ['#cfe0ea', 0.0022], key: 2.8, kc: '#fff2e2', bt: 2.4 };
export const LIGHT = {
  day,
  morning: { ...day, sunD: [-0.6, 0.5, -0.6], sunC: '#ffe8c0', sun: 2.9, hc: '#c8e0f2', fog: ['#e6e0d8', 0.0026], ex: 0.94 },
  sunset: { ...day, sunD: [0.35, 0.36, 0.55], sunC: '#ffb070', sun: 2.7, hemi: 0.80, hc: '#a0a8d8', hg: '#7a5458', fog: ['#e09a78', 0.0022], rimC: '#ffc080', rim: 3.0, ex: 1.02, key: 5, kc: '#ffe2c8', bt: 1.9 },
  storm: { ...day, sunD: [-0.5, 0.5, -0.5], sunC: '#ffc0a0', sun: 2.1, hemi: 0.75, hc: '#9a9ad0', hg: '#6a4a58', fog: ['#7a5a78', 0.0026], rimC: '#ff9a80', rim: 2.6, ex: 1.04, key: 5, kc: '#ffe4d8', bt: 1.9 },
  red: { ...day, sunD: [0.25, 0.5, -0.65], sunC: '#aab8ff', sun: 1.55, hemi: 0.62, hc: '#7a78c0', hg: '#6a2a3a', fog: ['#3a1a34', 0.0028], rimC: '#ff4a48', rim: 4.2, ex: 1.12, key: 7, kc: '#ffe6dc', bt: 1.6 },
  gold: { ...day, sunD: [0.15, 0.45, -0.75], sunC: '#ffd890', sun: 2.0, hemi: 0.70, hc: '#a090c0', hg: '#8a5a30', fog: ['#5a3a40', 0.0022], rimC: '#ffb840', rim: 4.0, ex: 1.08, key: 6, kc: '#ffe8c0', bt: 1.6 },
  dawn: { ...day, sunD: [0.4, 0.42, -0.6], sunC: '#ffdcb8', sun: 2.3, hemi: 0.90, hc: '#b8c0e8', hg: '#8a6a68', fog: ['#e0c0b8', 0.0024], rimC: '#ffd8a8', rim: 3.0, ex: 0.98, key: 5, bt: 2.0 },
  dream: { ...day, sunD: [0.3, 0.8, -0.55], sunC: '#fff4dc', sun: 3.2, hemi: 1.25, hc: '#ffe8f4', hg: '#d8b890', fog: ['#ffeef0', 0.0038], rimC: '#ffffff', rim: 2.0, ex: 0.98, key: 3.4, bt: 1.9 },
  night: { ...day, sunD: [-0.4, 0.75, -0.5], sunC: '#a8c4f0', sun: 1.4, hemi: 0.55, hc: '#6a90d0', hg: '#3a405c', fog: ['#1c2c50', 0.0022], rimC: '#8ac0f0', rim: 2.4, ex: 1.12, key: 5, kc: '#ffe8d0', bt: 1.6 },
  room: { ...day, sunD: [0.5, 0.75, -0.6], sunC: '#ffd0a0', sun: 2.2, hemi: 0.75, hc: '#ffe0c0', hg: '#8a6048', fog: ['#e8b888', 0.0010], rimC: '#ffd8a8', rim: 2.0, ex: 0.98, key: 5, kc: '#ffe8cc', bt: 1.9 },
  class: { ...day, sunD: [-0.6, 0.7, -0.5], sunC: '#fff0d0', sun: 2.6, hemi: 0.95, hc: '#d8e8f4', hg: '#a08868', fog: ['#f0e4d0', 0.0010], rim: 1.6, ex: 0.94, key: 3.6, bt: 2.1 },
  bed: { ...day, sunD: [-0.3, 0.7, -0.6], sunC: '#8ab0f0', sun: 0.75, hemi: 0.30, hc: '#6a88d0', hg: '#30304c', env: 0.12, fog: ['#141c38', 0.0010], rimC: '#8ab8ff', rim: 1.6, ex: 1.12, key: 3.0, kc: '#c8d4ff', bt: 1.5 },
  dark: { ...day, sunD: [0, 1, -0.4], sunC: '#8a90c0', sun: 0.30, hemi: 0.16, hc: '#6a78b0', hg: '#1a1c30', env: 0.05, fog: ['#04060e', 0.004], rimC: '#ffb040', rim: 1.4, ex: 1.12, key: 6, kc: '#ffd8a0', bt: 1.4 },
  cu: { ...day, sun: 1, hemi: 0.6, env: 0.1, ex: 1.0, fog: ['#000000', 0], bt: 1.05 },
};
