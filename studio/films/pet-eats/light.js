// Light, fog and exposure per mood (S.sky).
const day = { sunD: [0.55, 0.75, -0.55], sunC: '#ffeccc', sun: 3.0, rimC: '#fff0d8', rim: 1.4, hemi: 1.0, hc: '#c4dcf4', hg: '#8a7468', env: 0.34, ex: 0.95, fog: ['#e4dccc', 0.0016], key: 3, kc: '#fff4e6', bt: 2.6 };
const night = { sunD: [0.40, 0.75, -0.55], sunC: '#b8ccff', sun: 1.5, rimC: '#a0c0ff', rim: 2.4, hemi: 0.62, hc: '#8ca4ec', hg: '#544a5c', env: 0.34, ex: 1.18, fog: ['#33467e', 0.0024], key: 9, kc: '#ffe0b8', bt: 1.7 };
const inside = { ...day, sunD: [0.3, 0.8, 0.7], sun: 1.6, hemi: 1.0, hc: '#ffe8cc', hg: '#6a4c40', fog: ['#c8b8a8', 0.0006], key: 10, ex: 1.0, bt: 2.2 };
export const LIGHT = {
  day, hook: { ...day, sunD: [-0.55, 0.62, -0.60], sunC: '#ffdca8', sun: 3.3, fog: ['#f4d4a8', 0.0018], rimC: '#ffe0a8', rim: 2.2, ex: 1.02, key: 4 },
  summer: { ...day, sunC: '#fff2c8', sun: 3.3, fog: ['#f0ecd0', 0.0012] }, winter: { ...day, sunC: '#fff0e4', sun: 2.3, hc: '#ccdcff', hg: '#a8b0c8', fog: ['#dce2f0', 0.0042], ex: 0.90 },
  dusk: { ...day, sunD: [-0.5, 0.5, -0.6], sunC: '#ffb078', sun: 2.8, hemi: 0.85, hc: '#a898e0', hg: '#7a5058', fog: ['#c8889a', 0.0021], rimC: '#ffb088', rim: 2.4, ex: 1.05, key: 4, bt: 2.1 },
  night, dread: { ...night, sunC: '#d0b0ff', sun: 1.35, hc: '#8a74c8', fog: ['#4a2c58', 0.0030], rimC: '#ff8a70', rim: 2.8, ex: 1.16 },
  inside, warm: { ...inside, sunC: '#ffdca8', ex: 1.03 }, shopin: { ...inside, sunD: [0.1, 1, 0.45], sunC: '#ffc070', sun: 1.5, hemi: 0.45, hc: '#c08ab0', hg: '#5a2c38', env: 0.22, fog: ['#3a1830', 0.012], rimC: '#ff9a60', rim: 1.6, key: 16, kc: '#ffd8a0', bt: 1.8, ex: 1.05 },
  pets: { ...day, sunD: [0.5, 0.8, 0.45], sunC: '#fff2cc', sun: 3.3, hc: '#c4e8ff', hg: '#7aa060', fog: ['#c8ecf4', 0.00062], ex: 0.95, bt: 2.8 },
};
