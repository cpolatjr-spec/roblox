// Light, fog and exposure per mood (S.sky): sunny turquoise by day, deep blue and silver in the finale.
const day = { sunD: [0.50, 0.72, -0.58], sunC: '#ffd9a4', sun: 3.3, rimC: '#ffe2b0', rim: 1.6, hemi: 0.92, hc: '#8fc4f4', hg: '#b88a64', env: 0.28, ex: 0.92, fog: ['#bfe6ee', 0.0011], key: 2.6, kc: '#fff0dc', bt: 2.6 };
export const LIGHT = {
  day,
  evening: { ...day, sunD: [-0.55, 0.42, -0.50], sunC: '#ffa060', sun: 2.8, hemi: 0.72, hc: '#8a8ad8', hg: '#a05a48', fog: ['#e8a890', 0.0016], rimC: '#ffc080', rim: 3.0, ex: 1.0, key: 4.4, kc: '#ffe4cc', bt: 1.9 },
  dusk: { ...day, sunD: [-0.45, 0.6, -0.55], sunC: '#a890e0', sun: 1.3, hemi: 0.55, hc: '#5a70c8', hg: '#4a3a58', fog: ['#3a3a70', 0.0030], rimC: '#ff9a88', rim: 2.6, ex: 1.05, key: 5, kc: '#ffdcb8', bt: 1.6 },
  storm: { ...day, sunD: [0.3, 0.8, -0.5], sunC: '#a8bce8', sun: 1.3, hemi: 0.60, hc: '#6a84b8', hg: '#4a4a58', fog: ['#3e4c66', 0.0050], rimC: '#b8d8ff', rim: 2.8, ex: 1.05, key: 5, kc: '#e4ecff', bt: 1.6 },
  night: { ...day, sunD: [-0.35, 0.80, -0.48], sunC: '#a8c4ff', sun: 1.9, hemi: 0.58, hc: '#4a78d8', hg: '#3a4468', fog: ['#12264e', 0.0026], rimC: '#9ad0ff', rim: 3.0, ex: 1.0, key: 5, kc: '#ffe0c0', bt: 1.6 },
  deep: { ...day, sunD: [-0.2, 0.9, -0.4], sunC: '#4aa0e0', sun: 1.2, hemi: 0.5, hc: '#2a78b8', hg: '#0c2440', env: 0.12, fog: ['#07223c', 0.011], rimC: '#4ae0ff', rim: 2.4, ex: 1.05, key: 4, kc: '#a8e8ff', bt: 1.5 },
  morning: { ...day, sunD: [0.55, 0.50, -0.55], sunC: '#ffd8a0', sun: 3.0, hemi: 0.90, hc: '#a0c8f4', hg: '#b89070', fog: ['#e4ecec', 0.0014], rimC: '#fff0c8', rim: 2.6, ex: 0.95 },
};
