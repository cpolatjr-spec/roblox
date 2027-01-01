// Light, fog and exposure per mood (S.sky).
const night = { sunD: [-0.42, 0.75, -0.35], sunC: '#c8d4ff', sun: 2.2, rimC: '#8ab0ff', rim: 2.4, hemi: 0.95, hc: '#8a9ce8', hg: '#5a4038', env: 0.34, ex: 1.18, fog: ['#3a3f74', 0.0042], key: 7, kc: '#ffe0bc', bt: 1.9 };
const under = { ...night, sun: 0.9, sunC: '#ffd8a0', sunD: [0.2, 0.9, -0.5], hemi: 0.55, hc: '#ffc890', hg: '#5a2c10', env: 0.42, rimC: '#ffb060', rim: 2.2, ex: 1.15, fog: ['#2a1608', 0.0060], bt: 1.9, key: 5.5 };
export const LIGHT = {
  night, hook: { ...night, hemi: 1.05, hc: '#a89cf0', hg: '#7a4a44', fog: ['#7a4a70', 0.0034], rimC: '#ffb090', rim: 3.0 },
  day: { sunD: [0.5, 0.8, -0.35], sunC: '#ffe8c0', sun: 3.2, rimC: '#ffe0b0', rim: 1.4, hemi: 1.05, hc: '#bcd8ff', hg: '#c08a58', env: 0.34, ex: 0.95, fog: ['#f0d4a8', 0.0026], key: 3, kc: '#fff0e0', bt: 2.6 },
  dusk: { sunD: [-0.6, 0.45, -0.25], sunC: '#ffb070', sun: 2.8, rimC: '#ff9a70', rim: 2.4, hemi: 0.95, hc: '#c89ad8', hg: '#a05a40', env: 0.34, ex: 1.05, fog: ['#d88a70', 0.0032], key: 4, kc: '#ffe4cc', bt: 2.3 },
  sea: { sunD: [0.4, 0.8, -0.45], sunC: '#fff0d0', sun: 3.0, rimC: '#ffe8c8', rim: 1.5, hemi: 1.15, hc: '#c8e6ff', hg: '#9ab0a0', env: 0.38, ex: 0.98, fog: ['#cfe6ee', 0.0012], key: 3, kc: '#fff4e8', bt: 2.6 },
  under: { ...under, fog: ['#3a1e0a', 0.0030], hemi: 0.7, sun: 0.7 }, bronze: { ...under, fog: ['#3a1c08', 0.0085] },
  silver: { ...under, sunC: '#b8d0ff', hc: '#8ab0ff', hg: '#141c40', rimC: '#a0c8ff', rim: 3.0, fog: ['#0c1636', 0.0085], kc: '#e8f0ff', env: 0.5 },
  belly: { ...under, sun: 0, hemi: 0.20, hc: '#c06a80', hg: '#200810', env: 0.12, rimC: '#4ab0ff', rim: 0.8, fog: ['#14040a', 0.03], key: 2, kc: '#a8d8ff' },
  hall: { ...under, sunC: '#e0f0c0', hc: '#7ae0a8', hg: '#3a2408', rimC: '#60ffb0', rim: 2.6, fog: ['#06201a', 0.0048], env: 0.5 },
  flood: { ...under, sunC: '#a0e0ff', sun: 1.4, hc: '#6ac0ff', hg: '#0c3040', rimC: '#60d0ff', rim: 3.0, hemi: 0.9, fog: ['#0a3a5a', 0.0050], env: 0.5, bt: 2.0 },
};
