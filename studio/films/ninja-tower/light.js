// Light, fog and exposure per mood (S.sky). sunD points at the sun; the camera mostly looks to +z, so light from -z falls on the faces.
const N = { sunD: [-0.55, 0.62, -0.55], sunC: '#ffeccc', sun: 2.5, rimC: '#c8dcff', rim: 1.8, hemi: 0.72, hc: '#a8c4f0', hg: '#8088a0', env: 0.22, ex: 0.92, fog: ['#b4c8de', 0.0016], key: 3.5, kc: '#fff0dc', bt: 1.9 };
const ROOM = { ...N, sunD: [0.7, 0.62, -0.35], sun: 1.2, env: 0.14, bt: 1.7 };
export const LIGHT = {
  day: N,
  storm: { ...N, sunD: [0.4, 0.7, -0.5], sunC: '#90aef0', sun: 1.3, hemi: 0.5, hc: '#5a78c0', hg: '#2a3048', env: 0.12, ex: 1.12, fog: ['#223152', 0.0042], rimC: '#a0c0ff', rim: 2.6, key: 6, kc: '#ffd8b0', bt: 1.6 },
  dawn: { ...N, sunD: [-0.45, 0.34, -0.82], sunC: '#ffb068', sun: 3.0, hemi: 0.62, hc: '#b088c0', hg: '#a06a58', env: 0.20, ex: 0.98, fog: ['#e0906a', 0.0010], rimC: '#ff9a6a', rim: 2.4, key: 3.5, bt: 1.8 },
  fight: { ...N, sunD: [-0.5, 0.36, -0.78], sunC: '#ff9450', sun: 2.7, hemi: 0.48, hc: '#6a6ab0', hg: '#6a3430', env: 0.16, ex: 1.0, fog: ['#a04a38', 0.0014], rimC: '#58a8ff', rim: 3.4, key: 4.5, bt: 1.7 },
  clear: { ...N, sunD: [-0.45, 0.60, -0.62], sunC: '#fff0cc', sun: 2.9, hemi: 0.8, hc: '#a8d0ff', hg: '#c0a080', env: 0.24, ex: 0.92, fog: ['#cfe0ea', 0.00045], rimC: '#ffe8b0', rim: 2.2, key: 3, bt: 1.9 },
  night: { ...N, sunD: [0.4, 0.65, -0.5], sunC: '#a0b8f0', sun: 1.1, hemi: 0.42, hc: '#5a78c0', hg: '#343a54', env: 0.12, ex: 1.1, fog: ['#1a2a50', 0.0032], rimC: '#a0c0ff', rim: 2.4, key: 4, bt: 1.6 },
  f1: { ...ROOM, sunC: '#d8e4ff', sun: 1.1, hemi: 0.46, hc: '#9ab0d8', hg: '#5a5650', ex: 1.02, fog: ['#8494ac', 0.004], rimC: '#d0e0ff', rim: 2.4, key: 4.5 },
  shop: { ...ROOM, sunC: '#ffe0b0', sun: 1.2, hemi: 0.5, hc: '#e0c0a0', hg: '#6a4a38', ex: 0.98, fog: ['#a08468', 0.002], rimC: '#ffc890', rim: 2.0, key: 3.5 },
  shopN: { ...ROOM, sunC: '#8aa8f0', sun: 0.8, hemi: 0.26, hc: '#5a78c0', hg: '#2a2632', env: 0.08, ex: 1.12, fog: ['#141c34', 0.004], rimC: '#8ab0ff', rim: 1.8, key: 2 },
  f2: { ...ROOM, sunD: [-0.3, 0.9, -0.4], sunC: '#8ac0ff', sun: 1.0, hemi: 0.5, hc: '#5a98e0', hg: '#1c3a60', env: 0.3, ex: 1.05, fog: ['#123e70', 0.010], rimC: '#70c8ff', rim: 1.3, key: 5 },
  f3: { ...ROOM, sunD: [0.3, 0.85, -0.5], sunC: '#c898ff', sun: 0.9, hemi: 0.42, hc: '#8a5ad0', hg: '#38204a', env: 0.14, ex: 1.08, fog: ['#2c1444', 0.009], rimC: '#c88aff', rim: 3.2, key: 5.5 },
  f3d: { ...ROOM, sunD: [0.3, 0.85, -0.5], sunC: '#7a88d0', sun: 0.35, hemi: 0.13, hc: '#4a4a90', hg: '#181224', env: 0.04, ex: 1.1, fog: ['#0a0614', 0.02], rimC: '#8a90ff', rim: 1.4, key: 5, bt: 1.6 },
  f4: { ...ROOM, sunD: [-0.4, 0.8, -0.5], sunC: '#ffd890', sun: 1.7, hemi: 0.5, hc: '#e0a860', hg: '#6a2a18', env: 0.42, ex: 0.94, fog: ['#6a3414', 0.006], rimC: '#ffb850', rim: 1.2, key: 4.5, bt: 1.7 },
  homeN: { ...ROOM, sunD: [0.4, 0.7, -0.5], sunC: '#90aef0', sun: 0.9, hemi: 0.34, hc: '#5a78c0', hg: '#3a2c34', env: 0.1, ex: 1.12, fog: ['#223152', 0.005], rimC: '#ffc080', rim: 1.6, key: 4 },
  homeM: { ...ROOM, sunD: [-0.5, 0.55, -0.6], sunC: '#ffe0b0', sun: 2.3, hemi: 0.7, hc: '#b0c4ec', hg: '#8a8494', env: 0.18, ex: 0.94, fog: ['#c8d0dc', 0.002], key: 3 },
  homeE: { ...ROOM, sunD: [-0.5, 0.35, -0.7], sunC: '#ffb878', sun: 2.4, hemi: 0.6, hc: '#c0a0c8', hg: '#8a6a68', env: 0.18, ex: 0.98, fog: ['#e0a880', 0.002], key: 3 },
};
