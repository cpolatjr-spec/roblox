// Light, fog and exposure per mood (S.sky): orange light, deep blue shadows.
const day = { sunD: [0.60, 0.62, -0.55], sunC: '#ffc684', sun: 3.4, rimC: '#ffd49a', rim: 1.7, hemi: 0.80, hc: '#7f9fe6', hg: '#a06a48', env: 0.26, ex: 0.94, fog: ['#f0c8a0', 0.0013], key: 2.6, kc: '#fff0dc', bt: 2.4 };
export const LIGHT = {
  day,
  street: { ...day, sunD: [0.30, 0.86, -0.42] },
  shade: { ...day, sun: 0.55, sunC: '#7a8ed8', hemi: 0.62, hc: '#5a78c8', hg: '#5a4a5c', fog: ['#7a86b0', 0.0022], rimC: '#ff9a58', rim: 3.4, ex: 1.05, key: 4.6, bt: 1.9 },
  fight: { ...day, sunD: [-0.55, 0.42, -0.62], sunC: '#ff9a58', sun: 2.9, hemi: 0.62, hc: '#6a78d0', hg: '#8a4a38', fog: ['#c87858', 0.0016], rimC: '#ffb060', rim: 3.4, ex: 1.02, key: 5, kc: '#ffe4cc', bt: 1.9 },
  sunset: { ...day, sunD: [0.40, 0.30, -0.62], sunC: '#ff9c58', sun: 3.0, hemi: 0.72, hc: '#7a86d8', hg: '#8a5448', fog: ['#e8a078', 0.0017], rimC: '#ffc080', rim: 2.8, ex: 1.0, key: 4.4, kc: '#ffe4cc', bt: 1.9 },
  gold: { ...day, sunD: [0.35, 0.45, -0.60], sunC: '#ffd070', sun: 3.2, hemi: 0.85, hc: '#a8b0e8', hg: '#d8a060', fog: ['#ffd8a0', 0.0008], rimC: '#fff0b8', rim: 4.0, ex: 0.98, key: 4, kc: '#fff0d0', bt: 1.8 },
  night: { ...day, sunD: [-0.4, 0.75, -0.5], sunC: '#9ab8f0', sun: 1.3, hemi: 0.50, hc: '#5a80d0', hg: '#3a3850', fog: ['#1c2848', 0.0020], rimC: '#8ab8f0', rim: 2.4, ex: 0.92, key: 5, kc: '#ffdcb8', bt: 1.6 },
  room: { ...day, sunD: [-0.62, 0.62, -0.45], sunC: '#ffc080', sun: 2.6, hemi: 0.78, hc: '#ffdcb8', hg: '#8a5a40', fog: ['#e8b888', 0.0008], rimC: '#ffd8a8', rim: 1.8, ex: 0.98, key: 5, kc: '#ffe8cc', bt: 1.9 },
  roomNight: { ...day, sunD: [-0.5, 0.7, -0.5], sunC: '#7aa0f0', sun: 0.9, hemi: 0.34, hc: '#5a78c8', hg: '#3c3040', env: 0.12, fog: ['#141c38', 0.0010], rimC: '#8ab8ff', rim: 1.5, ex: 1.14, key: 6, kc: '#ffd0a0', bt: 1.5 },
  under: { ...day, sunD: [0.35, 0.9, -0.40], sunC: '#ffc070', sun: 1.8, hemi: 0.46, hc: '#8a88c8', hg: '#7a4a28', env: 0.16, fog: ['#4a3040', 0.0060], rimC: '#ffb050', rim: 2.6, ex: 1.08, key: 6, kc: '#ffdcae', bt: 1.6 },
  dark: { ...day, sunD: [0, 1, -0.4], sunC: '#8a90c0', sun: 0.12, hemi: 0.07, hc: '#6a78b0', hg: '#1a1c30', env: 0.03, fog: ['#04040a', 0.02], rimC: '#ffb040', rim: 0.7, ex: 1.12, key: 7, kc: '#ffc070', bt: 1.4 },
  legend: { ...day, sunD: [-0.45, 0.42, -0.62], sunC: '#ffd890', sun: 3.3, hemi: 1.0, hc: '#a8c4ff', hg: '#ffd8b0', env: 0.4, fog: ['#ffe6c4', 0.0010], rimC: '#fff4c8', rim: 4.0, ex: 0.94, key: 3, bt: 1.9 },
};
