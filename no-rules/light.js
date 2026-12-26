// Light, fog and exposure per mood (S.sky): deep teal night, red siren light, warm windows.
const night = { sunD: [0.42, 0.62, -0.55], sunC: '#9fd8dc', sun: 1.5, rimC: '#8ff0e8', rim: 2.6, hemi: 0.62, hc: '#4aa0a8', hg: '#24383c', env: 0.16, ex: 1.12, fog: ['#0e343a', 0.0042], key: 7, kc: '#ffe0bc', bt: 1.5 };
export const LIGHT = {
  night,
  red: { ...night, sunD: [-0.45, 0.55, -0.55], sunC: '#ff8a68', sun: 1.35, rimC: '#ff5a38', rim: 4.2, hemi: 0.60, hc: '#4a98a0', hg: '#5a2024', fog: ['#4a1a20', 0.0036], ex: 1.14 },
  frozen: { ...night, sunC: '#d8f2ff', sun: 2.0, rimC: '#d8f6ff', rim: 3.0, hemi: 0.85, hc: '#9ccbe0', hg: '#4a5a6a', fog: ['#5a8ca0', 0.0034], kc: '#eef8ff', ex: 1.08 },
  secret: { ...night, sunC: '#ffd89a', sun: 1.8, rimC: '#ffd070', rim: 4.6, hemi: 0.70, hc: '#8a88e0', hg: '#7a5030', fog: ['#3a2a50', 0.0032], ex: 1.10 },
  silver: { ...night, sunC: '#d8e8ff', sun: 2.2, rimC: '#e8f2ff', rim: 4.0, hemi: 0.85, hc: '#8ab0f0', hg: '#3a4a68', fog: ['#2a4a78', 0.0026], ex: 1.10 },
  morning: { ...night, sunD: [0.45, 0.50, -0.62], sunC: '#ffd090', sun: 3.4, rimC: '#ffe0a0', rim: 2.6, hemi: 0.95, hc: '#a8d0e0', hg: '#8a7048', env: 0.30, ex: 0.98, fog: ['#f0d0a0', 0.0024], key: 3.4, kc: '#fff0dc', bt: 2.2 },
  home: { ...night, sunD: [-0.5, 0.72, -0.5], sunC: '#ffc890', sun: 1.5, rimC: '#ffb870', rim: 1.6, hemi: 0.58, hc: '#ffd8a8', hg: '#6a4030', env: 0.14, fog: ['#3a2a20', 0.0010], key: 7, ex: 1.08, bt: 1.6 },
  homeRed: { ...night, sunD: [-0.5, 0.72, -0.5], sunC: '#8ab8d8', sun: 0.8, rimC: '#ff5030', rim: 3.6, hemi: 0.44, hc: '#6aa0b0', hg: '#4a2420', env: 0.10, fog: ['#30181a', 0.0030], key: 8, ex: 1.16, bt: 1.5 },
  homeDay: { ...night, sunD: [-0.55, 0.62, -0.5], sunC: '#ffd8a0', sun: 3.0, rimC: '#ffe8b8', rim: 1.8, hemi: 0.95, hc: '#ffe8cc', hg: '#a07850', env: 0.26, fog: ['#ffe0b0', 0.0008], key: 4, ex: 0.98, bt: 2.1 },
  school: { ...night, sunD: [-0.4, 0.75, -0.55], sunC: '#fff0d0', sun: 2.6, rimC: '#ffe8c0', rim: 1.8, hemi: 0.90, hc: '#e8f0ec', hg: '#7a7a60', env: 0.26, fog: ['#d8dcc8', 0.0010], key: 4, ex: 0.98, bt: 2.0 },
};
