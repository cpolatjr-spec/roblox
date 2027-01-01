// Light, fog and exposure per mood (S.sky): violet dusk, the night of the bell, the fight, a soft gold morning, a teal memory, warm rooms.
const base = { sunD: [-0.55, 0.62, -0.50], sunC: '#ffc890', sun: 2.1, rimC: '#ffb0d8', rim: 2.4, hemi: 0.80, hc: '#b890e0', hg: '#6a4458', env: 0.26, ex: 0.94, fog: ['#a0608c', 0.0024], key: 5, kc: '#ffe4c8', bt: 2.6 };
export const LIGHT = {
  eve: base,
  night: { ...base, sunD: [0.50, 0.66, -0.50], sunC: '#ffd9a0', sun: 1.9, rimC: '#ffd070', rim: 3.4, hemi: 0.80, hc: '#8a7ae0', hg: '#5a3a60', env: 0.18, ex: 0.96, fog: ['#4a2c78', 0.0024], key: 7, bt: 2.4 },
  fight: { ...base, sunD: [-0.50, 0.60, -0.55], sunC: '#ffcf98', sun: 2.0, rimC: '#ffb860', rim: 4.2, hemi: 0.84, hc: '#9a78e0', hg: '#6a3a58', env: 0.19, ex: 0.98, fog: ['#5a2c70', 0.0018], key: 7, bt: 2.4 },
  day: { ...base, sunD: [0.50, 0.60, -0.56], sunC: '#ffe0a8', sun: 2.5, rimC: '#fff0c8', rim: 2.0, hemi: 0.95, hc: '#c0d8f4', hg: '#a08060', env: 0.24, ex: 0.98, fog: ['#ffe8c8', 0.0020], key: 3.4, kc: '#fff2e0', bt: 2.2 },
  mem: { ...base, sunC: '#d8f0e8', sun: 1.8, rimC: '#d8fff0', rim: 3.0, hc: '#9ad0d0', hg: '#4a6058', fog: ['#5a8a8c', 0.0034], ex: 1.10, key: 6, kc: '#f0fff4' },
  kitchen: { ...base, sunD: [-0.62, 0.55, -0.42], sunC: '#ffd8a0', sun: 3.0, rimC: '#ffe0b0', rim: 1.8, hemi: 1.15, hc: '#ffecd0', hg: '#a87850', env: 0.42, ex: 1.05, fog: ['#ffe0b0', 0.0006], key: 5, kc: '#fff0dc', bt: 2.0 },
  kitchenN: { ...base, sunD: [-0.62, 0.55, -0.42], sunC: '#ffc080', sun: 1.7, rimC: '#c8a0ff', rim: 2.6, hemi: 0.95, hc: '#ffd0a0', hg: '#6a4450', env: 0.30, ex: 1.10, fog: ['#4a3050', 0.0006], key: 7, bt: 1.6 },
  belfry: { ...base, sunD: [0.15, 0.45, 0.88], sunC: '#ffc860', sun: 1.6, rimC: '#ffc860', rim: 3.2, hemi: 0.85, hc: '#ffd8a0', hg: '#5a3a50', env: 0.24, ex: 0.9, fog: ['#7a4a40', 0.0016], key: 6, bt: 2.4 },
  room: { ...base, sunD: [0.30, 0.55, 0.78], sunC: '#ffdca0', sun: 3.0, rimC: '#fff0d0', rim: 2.2, hemi: 1.9, hc: '#fff0dc', hg: '#b08a68', env: 0.75, ex: 1.12, fog: ['#ffe8c8', 0.0010], key: 7, kc: '#fff2e0', bt: 2.6 },
};
