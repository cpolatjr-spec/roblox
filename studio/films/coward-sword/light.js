// Light, fog and exposure per mood (S.sky).
const day = { sunD: [0.55, 0.62, -0.60], sunC: '#ffe2b0', sun: 3.0, rimC: '#ffdca0', rim: 1.6, hemi: 0.95, hc: '#bfe0e8', hg: '#8a6a44', env: 0.32, ex: 0.94, fog: ['#e8d2a8', 0.0015], key: 2.8, kc: '#fff0dc', bt: 2.4 };
export const LIGHT = {
  day,
  hook: { ...day, sunD: [-0.55, 0.42, -0.72], sunC: '#ffcf90', sun: 3.2, hemi: 1.0, hc: '#a8d4dc', hg: '#a07848', fog: ['#e8b880', 0.0014], rimC: '#ffc880', rim: 2.6, ex: 1.02, key: 5, bt: 2.1 },
  morning: { ...day, sunD: [-0.6, 0.5, -0.6], sunC: '#fff0cc', sun: 2.8, hc: '#c4e8e8', hg: '#8a7a50', fog: ['#e6e2c0', 0.0017], ex: 0.95 },
  forest: { ...day, sunD: [0.4, 0.8, -0.4], sunC: '#ffd890', sun: 2.6, hemi: 0.75, hc: '#c8d8a0', hg: '#7a4a2a', fog: ['#c88a48', 0.0058], rimC: '#ffd070', rim: 2.6, ex: 0.98, key: 4.4, bt: 2.0 },
  dusk: { ...day, sunD: [-0.5, 0.34, 0.75], sunC: '#ffb070', sun: 2.6, hemi: 0.78, hc: '#8ab8c8', hg: '#7a5248', fog: ['#d88a5a', 0.0016], rimC: '#ffb070', rim: 2.8, ex: 1.05, key: 5, kc: '#ffe6cc', bt: 1.9 },
  gold: { ...day, sunD: [-0.55, 0.36, -0.70], sunC: '#ffc870', sun: 3.4, hemi: 0.95, hc: '#b8d8d8', hg: '#a87848', fog: ['#ffcf88', 0.0016], rimC: '#ffd890', rim: 2.8, ex: 1.0, key: 4, bt: 2.0 },
  night: { ...day, sunD: [-0.4, 0.75, -0.5], sunC: '#a8d0e8', sun: 1.5, hemi: 0.55, hc: '#6aa8c8', hg: '#3a4a58', fog: ['#1c4454', 0.0016], rimC: '#8ad8e8', rim: 2.4, ex: 1.12, key: 5, kc: '#ffe4c0', bt: 1.6 },
  mouth: { ...day, sunD: [-0.25, 0.42, 0.86], sunC: '#ffdca8', sun: 2.7, hemi: 0.95, hc: '#ffe0c0', hg: '#a05a4a', fog: ['#ffcf88', 0.0010], rimC: '#ffd8a0', rim: 1.4, ex: 0.98, key: 4, bt: 2.2 },
  memory: { ...day, sunD: [0.5, 0.7, 0.5], sunC: '#ffd890', sun: 2.9, hemi: 1.1, hc: '#ffe8c0', hg: '#b08050', fog: ['#ffe0a8', 0.0040], rimC: '#fff0c0', rim: 2.6, ex: 1.04, key: 4, bt: 1.8 },
  room: { ...day, sunD: [0.5, 0.75, -0.6], sunC: '#ffc070', sun: 2.4, hemi: 0.75, hc: '#ffd8a0', hg: '#8a5a38', fog: ['#e8b070', 0.0010], rimC: '#ffd090', rim: 2.2, ex: 1.0, key: 5, kc: '#ffe0b0', bt: 1.9 },
};
