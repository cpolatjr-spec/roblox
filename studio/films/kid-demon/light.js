// Light, fog and exposure per mood (S.sky): one strong low sun over the sand, darker when the Emperor is angry.
const day = { sunD: [-0.80, 0.46, 0.16], sunC: '#ffc98a', sun: 3.4, rimC: '#ffe2b0', rim: 1.6, hemi: 0.95, hc: '#a8bce8', hg: '#c08a54', env: 0.26, ex: 0.92, fog: ['#f0d8b4', 0.0010], key: 2.8, kc: '#fff0dc', bt: 2.7 };
export const LIGHT = {
  day,                                                                                              // the low golden sun over the arena
  noon: { ...day, sunD: [-0.62, 0.66, -0.20], sunC: '#ffdcaa', sun: 3.4, hc: '#8ab8f0', fog: ['#dfe2d4', 0.0010] },      // the day of the battle
  sunp: { ...day, sunD: [0.10, 0.9, 0.25], sunC: '#ffa040', sun: 3.6, hemi: 0.8, hc: '#ffb070', hg: '#c0602a', fog: ['#ffb050', 0.0018], rimC: '#ffd070', rim: 3.2, key: 4.2, kc: '#ffe0b0' },   // Rico has the sun
  dark: { ...day, sunD: [-0.70, 0.55, 0.25], sunC: '#cfc4f0', sun: 1.7, hemi: 0.70, hc: '#8f94d0', hg: '#5a4e66', fog: ['#5a4664', 0.0022], rimC: '#ff9a70', rim: 3.0, ex: 1.02, key: 4.8, kc: '#fff0e8', bt: 1.7 },        // the Emperor's rage
  hush: { ...day, sunD: [-0.78, 0.34, -0.30], sunC: '#ffb060', sun: 3.0, hemi: 0.60, hc: '#8a8ad0', hg: '#a06a44', fog: ['#d8a070', 0.0016], rimC: '#ffd890', rim: 3.4, ex: 0.98, key: 3.8, kc: '#ffe8cc', bt: 2.0 },      // Grandma stands up
  late: { ...day, sunD: [-0.75, 0.30, 0.42], sunC: '#ffae5e', sun: 3.4, hemi: 0.78, hc: '#a8a0e0', hg: '#b87a4c', fog: ['#f4bc84', 0.0014], rimC: '#ffd8a0', rim: 2.6, ex: 0.95, key: 3.6 },
};
