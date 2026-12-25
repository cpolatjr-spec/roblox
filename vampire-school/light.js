// Light, fog and exposure per mood (S.sky). *In = indoors.
const day = { sunD: [-0.45, 0.62, -0.62], sunC: '#fff0d2', sun: 2.9, rimC: '#ffe8c8', rim: 1.6, hemi: 0.95, hc: '#bcdcf4', hg: '#8a7a6a', env: 0.32, ex: 0.92, fog: ['#cfe4f0', 0.0014], key: 3.0, kc: '#fff2e2', bt: 2.4 };
const night = { ...day, sunD: [-0.45, 0.70, -0.55], sunC: '#a8bcf4', sun: 1.7, hemi: 0.72, hc: '#7a90e0', hg: '#3c3a5c', env: 0.34, fog: ['#1c2a58', 0.0022], rimC: '#9ab8ff', rim: 3.0, ex: 1.16, key: 4, kc: '#ffe6cc', bt: 1.5 };
export const LIGHT = {
  night, nightB: night,
  smoke: { ...night, sunC: '#c8a8d8', hc: '#7a6ab0', hg: '#4a2434', fog: ['#1c1430', 0.0026], rimC: '#ff5a60', rim: 3.6 },
  predawn: { ...night, sunC: '#c8b0e0', sun: 1.7, hemi: 0.80, hc: '#9a98d8', hg: '#6a4a5c', fog: ['#7a6488', 0.0022], rimC: '#ffb090', rim: 3.6, ex: 1.10, key: 6, bt: 1.7 },
  sunrise: { ...day, sunD: [0.12, 0.42, 0.85], sunC: '#ffd090', sun: 2.8, hemi: 0.95, hc: '#c0b8e8', hg: '#a87868', fog: ['#f0b898', 0.0018], rimC: '#ffd890', rim: 4.2, ex: 1.00, key: 7, kc: '#ffe8d0', bt: 1.9 },
  morning: { ...day }, beach: { ...day, sun: 3.2, hemi: 1.05, fog: ['#c8ecf4', 0.0012], ex: 0.92 },
  hallN: { ...night, sunD: [0.30, 0.85, -0.45], sunC: '#c8d0ff', sun: 1.35, hemi: 0.62, hc: '#8c98e0', hg: '#4a3448', fog: ['#1a1c3c', 0.0050], rimC: '#8ab0ff', rim: 2.4, ex: 1.14, key: 3.6, bt: 1.5 },
  hallK: { ...night, sunD: [0.30, 0.80, -0.55], sunC: '#a8b4ff', sun: 1.35, hemi: 0.46, hc: '#6a78d0', hg: '#4a1c30', fog: ['#141230', 0.0050], rimC: '#ff4a58', rim: 4.4, ex: 1.20, key: 4.5, kc: '#ffe4d4', bt: 1.5 },
  hallD: { ...day, sunD: [0.35, 0.70, 0.55], sunC: '#ffdca0', sun: 2.6, hemi: 0.95, hc: '#ffe8d0', hg: '#8a6a60', fog: ['#f4d8b8', 0.0034], rimC: '#fff0c8', rim: 2.6, ex: 0.96, key: 5, bt: 2.0 },
};
