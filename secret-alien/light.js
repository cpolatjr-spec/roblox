// Light, fog and exposure per mood (S.sky).
const N = { sunD: [-0.45, 0.70, -0.55], sunC: '#c8b8ff', sun: 1.75, rimC: '#ffc8f0', rim: 2.8, hemi: 0.72, hc: '#8a78d8', hg: '#4a3a50', env: 0.20, ex: 1.12, fog: ['#4a2f80', 0.0021], key: 6.5, kc: '#ffe6c8', bt: 1.6 };
const ROOM = { ...N, sunD: [0.5, 0.75, -0.6], sunC: '#ffd0a0', sun: 1.9, hemi: 0.62, hc: '#ffe0c8', hg: '#7a5070', fog: ['#c89080', 0.0010], rimC: '#ffd8a8', rim: 2.0, ex: 1.0, key: 5, bt: 1.8 };
export const LIGHT = {
  night: N,
  dusk: { ...N, sunD: [0.45, 0.42, -0.6], sunC: '#ffcc94', sun: 2.5, hemi: 0.85, hc: '#c0a0e0', hg: '#7a5a58', fog: ['#c88aa8', 0.0022], rimC: '#ffb070', rim: 3.2, ex: 1.0, key: 4, bt: 1.9 },
  early: { ...N, sunD: [0.5, 0.5, -0.6], sunC: '#b8c0ff', sun: 1.7, hemi: 0.75, hc: '#90a0e8', hg: '#5a4a60', fog: ['#8080c0', 0.0026], rimC: '#ffc0b0', rim: 2.6, ex: 1.08, bt: 1.7 },
  doom: { ...N, sunC: '#b090ff', sun: 1.5, hemi: 0.58, hc: '#7a58c0', hg: '#4a2440', fog: ['#2c1450', 0.0026], rimC: '#ff5ac8', rim: 4.2, ex: 1.16, key: 8, bt: 1.5 },
  gold: { ...N, sunD: [0.15, 0.55, -0.75], sunC: '#ffd890', sun: 2.2, hemi: 0.75, hc: '#d0a890', hg: '#8a5a30', fog: ['#a06a50', 0.0022], rimC: '#ffc850', rim: 4.0, ex: 1.05, key: 6, kc: '#ffe8c0', bt: 1.6 },
  power: { ...N, sunD: [0.15, 0.5, -0.75], sunC: '#ffe8b0', sun: 2.0, hemi: 0.75, hc: '#b098e8', hg: '#7a5a40', fog: ['#5a3c80', 0.0020], rimC: '#ffd850', rim: 4.0, ex: 1.08, key: 6, bt: 1.6 },
  room: ROOM,
  bed: { ...ROOM, sunD: [-0.4, 0.7, -0.6], sunC: '#a8a0ff', sun: 1.0, hemi: 0.42, hc: '#8a88e0', hg: '#40304c', env: 0.12, fog: ['#201840', 0.0010], rimC: '#c8b0ff', rim: 1.8, ex: 1.14, key: 3.6, kc: '#e0d8ff', bt: 1.5 },
  black: { ...N, sunD: [0, 1, -0.3], sunC: '#ffe0b0', sun: 0.18, hemi: 0.10, hc: '#6a68b0', hg: '#1a1420', env: 0.04, fog: ['#04040c', 0.004], rimC: '#8a80ff', rim: 1.2, ex: 1.14, key: 7, bt: 1.6 },
  space: { ...N, sunD: [0.6, 0.45, -0.5], sunC: '#fff4e0', sun: 3.0, hemi: 0.35, hc: '#8a90ff', hg: '#5a4a80', env: 0.10, fog: ['#0c0824', 0.0004], rimC: '#8ab0ff', rim: 3.0, ex: 1.0, key: 3, bt: 1.7 },
};
