// Light, fog and exposure per mood (S.sky).
const day = { sunD: [0.5, 0.75, -0.55], sunC: '#fff0d6', sun: 3.0, rimC: '#fff0e0', rim: 1.3, hemi: 1.05, hc: '#c8e8ff', hg: '#6a6878', env: 0.34, ex: 0.92, fog: ['#c4e2ec', 0.0011], key: 2.6, kc: '#fff4e6', bt: 2.6 };
export const LIGHT = {
  day,
  hook: { ...day, sunD: [0.45, 0.5, -0.7], sunC: '#ffc09a', sun: 2.5, hemi: 0.95, hc: '#c0a0f0', hg: '#5a4668', fog: ['#c880a0', 0.0010], rimC: '#ff9ac0', rim: 2.6, ex: 1.06, key: 5, bt: 1.9 },
  pink: { ...day, sunD: [-0.5, 0.7, -0.5], sunC: '#ffe0d0', hc: '#d8c8f8', hg: '#7a8a78', fog: ['#ecc8d4', 0.0012], rimC: '#ffd8e4', rim: 1.8, ex: 0.94 },
  dawn: { ...day, sunD: [0.6, 0.6, -0.5], sunC: '#ffdcc0', sun: 2.6, hc: '#c4ccf4', hg: '#77707c', fog: ['#d8c4d0', 0.0013], rim: 1.7, ex: 0.96, key: 3.2 },
  storm: { ...day, sunD: [0.3, 0.8, -0.5], sunC: '#a8bce8', sun: 1.2, hemi: 0.62, hc: '#7a90c8', hg: '#3a4258', fog: ['#33486e', 0.0016], rimC: '#8ac0ff', rim: 2.6, ex: 1.12, key: 6, kc: '#ffe8d0', bt: 1.7 },
  night: { ...day, sunD: [-0.4, 0.75, -0.5], sunC: '#a8c4ff', sun: 1.5, hemi: 0.55, hc: '#7a9cf0', hg: '#3a4468', fog: ['#1c3066', 0.0012], rimC: '#8ac8ff', rim: 2.6, ex: 1.15, key: 6, kc: '#ffe4c8', bt: 1.6 },
  moon: { ...day, sunD: [0.5, 0.75, 0.3], sunC: '#c8d8ff', sun: 1.5, hemi: 0.42, hc: '#7a9cf0', hg: '#2a3458', fog: ['#16285a', 0.0010], rimC: '#9ad0ff', rim: 2.6, ex: 0.92, key: 6, kc: '#ffe4c8', bt: 1.7 },
  deep: { ...day, sunD: [0.2, 0.95, -0.35], sunC: '#6ab4ff', sun: 1.7, hemi: 0.75, hc: '#3a86e0', hg: '#1a4a78', env: 0.22, fog: ['#06285c', 0.0052], rimC: '#5ad0ff', rim: 2.8, ex: 1.16, key: 7, kc: '#e8f0ff', bt: 1.5 },
  room: { ...day, sunD: [0.5, 0.75, -0.6], sunC: '#ffc070', sun: 2.6, hemi: 0.75, hc: '#ffd8a0', hg: '#8a5a38', fog: ['#e8b070', 0.0010], rimC: '#ffd090', rim: 2.2, ex: 1.02, key: 5, kc: '#ffe0b0', bt: 1.9 },
  gold: { ...day, sunD: [-0.5, 0.55, -0.5], sunC: '#ffd49a', sun: 3.1, hemi: 0.95, hc: '#c8b8f0', hg: '#8a7060', fog: ['#f0bc98', 0.0010], rimC: '#ffd8a0', rim: 2.4, ex: 0.98, key: 3.6, bt: 2.2 },
  red: { ...day, sunD: [0.2, 0.5, 0.8], sunC: '#ff9a70', sun: 1.9, hemi: 0.7, hc: '#8a70c8', hg: '#5a3448', fog: ['#7a3450', 0.0010], rimC: '#ff7a50', rim: 2.8, ex: 1.1, key: 5, kc: '#ffe4d0', bt: 1.7 },
};
