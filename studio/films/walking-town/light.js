// Light, fog and exposure per mood (S.sky).
const day = { sunD: [0.55, 0.75, -0.45], sunC: '#fff0d2', sun: 3.1, rimC: '#fff0d8', rim: 1.3, hemi: 1.1, hc: '#c8e4ff', hg: '#6a7058', env: 0.34, ex: 0.94, fog: ['#bcdcec', 0.00044], key: 2.6, kc: '#fff4e6', bt: 2.6 };
const night = { sunD: [-0.45, 0.75, -0.40], sunC: '#b8ccff', sun: 1.15, rimC: '#90b8ff', rim: 2.2, hemi: 0.42, hc: '#7a94e0', hg: '#3a4048', env: 0.30, ex: 1.05, fog: ['#1c2c5c', 0.00052], key: 6, kc: '#ffe0b8', bt: 1.8 };
export const LIGHT = {
  day, hook: { ...day, sunC: '#ffe2b4', hc: '#b8e4ec', fog: ['#f2d8b8', 0.00036], ex: 0.98 },
  desert: { ...day, sunC: '#ffe6bc', hg: '#c08a5a', fog: ['#f4d8b0', 0.00044] }, snow: { ...day, sunC: '#fff2e4', hc: '#cfe4ff', hg: '#a8b8d0', fog: ['#dce8f4', 0.00073], ex: 0.88 },
  jungle: { ...day, sunC: '#fff2c0', hc: '#b0e8c8', hg: '#3a6a40', fog: ['#b8e0b8', 0.00068] },
  dawn: { ...day, sunD: [0.7, 0.42, 0.35], sunC: '#ffd0a0', sun: 2.7, hc: '#c8c8f0', hg: '#a07a68', fog: ['#f2ccb4', 0.00049], rimC: '#ffd0a8', rim: 1.8, ex: 1.0, key: 3.4 },
  grey: { ...day, sunD: [0.3, 0.8, -0.5], sunC: '#f0dcc8', sun: 1.9, hc: '#b8c4d0', hg: '#8a7868', fog: ['#c8bcac', 0.00062], ex: 0.98, key: 3 },
  shade: { ...day, sunD: [0.2, 0.7, 0.6], sunC: '#c8b8e0', sun: 0.9, hemi: 0.75, hc: '#8a8cc0', hg: '#5a4850', fog: ['#8a7a90', 0.00057], rimC: '#ffc0a0', rim: 2.4, ex: 1.05, key: 4.5, kc: '#ffe4d0', bt: 2.0 },
  chase: { ...day, sunD: [-0.7, 0.45, 0.4], sunC: '#ffa468', sun: 2.7, hemi: 0.9, hc: '#b89ae0', hg: '#7a4a48', fog: ['#c8807a', 0.00044], rimC: '#ff9a70', rim: 2.4, ex: 1.05, key: 4, bt: 2.1 },
  brink: { ...day, sunD: [-0.6, 0.42, 0.55], sunC: '#ff9468', sun: 2.0, hemi: 0.8, hc: '#8a80d0', hg: '#5a3a4a', fog: ['#6a4a78', 0.00042], rimC: '#ff8a78', rim: 2.8, ex: 1.1, key: 5, kc: '#ffe0cc', bt: 1.9 },
  gold: { ...day, sunD: [-0.55, 0.5, 0.5], sunC: '#ffd08a', sun: 3.2, hemi: 1.0, hc: '#c8b8e8', hg: '#a07850', fog: ['#f4c090', 0.00036], rimC: '#ffd8a0', rim: 2.4, ex: 1.0, key: 3.6, bt: 2.2 },
  dusk: { ...day, sunD: [-0.6, 0.42, -0.35], sunC: '#ffb888', sun: 2.6, hc: '#b8a0e0', hg: '#8a6058', fog: ['#e0a098', 0.00047], rimC: '#ffb090', rim: 2.2, ex: 1.03, key: 3.6, bt: 2.2 }, night,
};
