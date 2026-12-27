// Snow warrior vs the black ice bear king: style test of the cast, built on films/anime-fight. Six fight shots, no sound yet.
// Powers: warrior = gold, wolf = red, raven = violet, king = black ice (PAL.ice). +x is screen-left (the camera looks to +z).
import { stream, burst, swirl, ring, snow, rocks, clash, hit, fly, kick } from './power.js';
import { lerp, clamp01, ease } from './util.js';
const PI = Math.PI;
export const CAPTIONS = [], LINES = [], BEATS = {};
export const LIGHT = {
  moonN: { sunD: [0.75, 0.75, -0.35], sunC: '#e8f0ff', sun: 2.1, rimC: '#a8c8ff', rim: 3.4, hemi: 1.15, hc: '#8aa0e0', hg: '#6a78a8', env: 0.34, ex: 1.0, fog: ['#8098c4', 0.0060], key: 4, kc: '#f0f4ff', bt: 2.6 },
  moonG: { sunD: [0.75, 0.75, -0.35], sunC: '#ffd890', sun: 1.8, rimC: '#ffb020', rim: 4.2, hemi: 0.9, hc: '#a06838', hg: '#4a2010', env: 0.28, ex: 1.0, fog: ['#4a1c08', 0.0090], key: 3, kc: '#ffe4b0', bt: 2.6 },
};
LIGHT.dusk = LIGHT.moonN;
export const baseState = () => ({ set: 'field', sky: 'moonN', wind: 1, petals: 1, flash: 0, tint: [1, 1, 1], fade: 0 });
const F = (...a) => ({ faces: a }), K = (o = {}) => [{ t: 0, ...o }], FL = (lt, a) => a[Math.floor(lt * 12 + 1e-6)] ?? 0;
const hero = (pos, rotY, d = {}) => ({ pos, rotY, blink: false, breathAmp: .012, sword: { tier: 'blade', s: .95 }, ...F([0, 'determined']), keys: K(), ...d });
const C = (T, p0, l0, p1, l1, f0, f1, e = 'out') => ({ cam: [{ t: 0, pos: p0, look: l0, fov: f0 }, { t: T, pos: p1, look: l1, fov: f1 ?? f0 }], camEase: e });
const X = a => ({ anime: true, minD: 0, aperture: 0, set: 'field', steady: false, blur: 1, sway: 0, actors: {}, ...a, S: (S, t, lt) => { S.sky = a.sky || 'moonN'; S.ink = 0; S.tails = 1; S.inkSeed = Math.floor(lt * 12 + 1e-6); S.wind = 1.4; a.S(S, t, lt); if (S.sky === 'moonG') S.ink = 1; } });
// ---- poses: x < 0 swings a limb forward ----
const LUNGE = { RightArm: [-1.55, 0, .1], LeftArm: [.7, 0, .5], Torso: [.3, -.35, 0], LeftLeg: [-.95, 0, 0], RightLeg: [.85, 0, 0], y: -.42 };
const CUT = { RightArm: [-.75, -.3, .65], LeftArm: [.5, 0, .6], Torso: [.24, .5, 0], LeftLeg: [-.95, 0, 0], RightLeg: [.85, 0, 0], y: -.42 };
const BRACE = { RightArm: [-1.35, 0, .5], LeftArm: [-1.35, 0, -.5], Torso: [.28, 0, 0], LeftLeg: [-.85, 0, 0], RightLeg: [.75, 0, 0], y: -.36 };
const HIGH = { RightArm: [-1.7, 0, -.28], LeftArm: [-.5, 0, .75], Torso: [-.06, -.35, 0], LeftLeg: [-.6, 0, .05], RightLeg: [.5, 0, -.05], y: -.2 };
const OPEN = { RightArm: [0, 0, -.7], LeftArm: [0, 0, .65], LeftLeg: [0, 0, .12], RightLeg: [0, 0, -.12] };
const leap = k => ({ WLegFL: [-1.25 + k * .5, 0, .1], WLegFR: [-1.0 + k * .4, 0, -.1], WLegBL: [1.1 - k * .5, 0, 0], WLegBR: [.85 - k * .4, 0, 0], WTail: [.3, .2 * Math.sin(k * 6), 0], WHead: [.5, .1, 0], DragonJaw: [.62, 0, 0] });
const run = u => ({ WLegFL: [Math.sin(u) * 1.0, 0, 0], WLegFR: [Math.sin(u + .7) * 1.0, 0, 0], WLegBL: [Math.sin(u + 3.4) * 1.0, 0, 0], WLegBR: [Math.sin(u + 4.1) * 1.0, 0, 0], WTail: [.35, .2, 0], DragonJaw: [.5, 0, 0] });
const fly_ = (a, sweep = 0) => ({ RWingL: [0, -sweep, a], RWingR: [0, sweep, -a], RHead: [.35, 0, 0], DragonJaw: [.5, 0, 0] });
const ROAR = (k = 1) => ({ KArmL: [-.9 * k, 0, .95 * k], KArmR: [-.9 * k, 0, -.95 * k], KHead: [.22 * k, 0, 0], DragonJaw: [.7 * k, 0, 0], KLegL: [0, 0, .1], KLegR: [0, 0, -.1] });
const SMASH = k => ({ KArmL: [lerp(-2.6, -.9, k), 0, .1], KArmR: [lerp(-2.6, -.9, k), 0, -.1], KBody: [lerp(-.15, .3, k), 0, 0], KHead: [.1, 0, 0], DragonJaw: [.7, 0, 0] });
const HURT = { KArmL: [-1.1, 0, 1.1], KArmR: [-1.1, 0, -1.1], KBody: [-.4, 0, 0], KHead: [-.4, 0, 0], DragonJaw: [.8, 0, 0], KLegL: [-.7, 0, 0], KLegR: [-.4, 0, 0] };
const T = [0, .9, 1.7, 2.5, 3.3, 4.2, 5.0, 6.0], SH = [];
const shot = a => { const i = SH.length; SH.push(X({ from: T[i], to: T[i + 1], ...a })); };
// 1. frame 0 is already an attack in flight: the king's black ice meets the warrior's gold
shot({ ...C(.9, [0, 2.6, -19], [0, 7.0, 6], [.5, 2.2, -17.5], [.2, 6.4, 6], 56, 54), actors: { hero: hero([5.0, 0, 3.4], -PI / 2 - .5, { ...F([0, 'fierce']), keys: K(LUNGE) }) },
  S: (S, t, lt) => { S.windD = [1, .2, -.1]; S.beasts = { king: { p: [-5.6, 0, 8.5], rot: [.08, PI / 2 + .75, 0], s: 1.0, pose: SMASH(clamp01(.75 + lt)) } };
    S.pow = clash({ a: [[3.5, 3.0, 2.6], 'gold'], b: [[-3.8, 4.6, 3.8], 'ice'], at: [.6, 3.3, 2.8], lt, t0: -.12, travel: .24, hold: .5, r: 1.5, win: .3 }); S.ink = FL(lt, [0, 1, 0, 1, 0, 1, 0, 1, 1, 1, 1]); S.shake = kick(lt, .12, 1.6) + kick(lt, .62, 4); } });
// 2. the warrior slides out of the blast toward us and cuts upward
shot({ ...C(.8, [-1.9, 1.3, -6.6], [.3, 4.0, 5], [-1.2, 1.7, -5.6], [.2, 4.1, 5], 56, 52), actors: { hero: hero([0, 0, 4], PI + .3, { ...F([0, 'fierce'], [.4, 'determined']), keys: [{ t: 0, ...BRACE }, { t: .1, ...BRACE }, { t: .26, e: 'out', ...HIGH }], posF: lt => [lerp(2.8, .2, ease.out(clamp01(lt / .4))), 0, 4.2] }) },
  S: (S, t, lt) => { S.windD = [1, .25, .1]; S.pow = [stream({ path: [[-6.5, .6, 5.2], [-1.5, 1.0, 7.0], [4.6, 4.0, 7.2], [2.0, 9.6, 7.0], [-3.2, 10.2, 6.5]], k: clamp01((lt + .1) / .32), tail: clamp01((lt - .45) / .4), r: .95, n: 2000, pal: 'gold', seed: 3 }), ...hit({ p: [-5, 2.6, 15], age: lt + .06, pals: ['gold', 'ice'], size: 1.1, seed: 70 }), snow({ p: [1.8, 0, 5], age: lt, dir: [1, .1, .3], n: 60, spd: 7, size: .8 })]; S.ink = FL(lt, [1, 0, 1, 0]); S.shake = kick(lt, 0, 2) + kick(lt, .2, 1.4); } });
// 3. the wolf comes over the camera line: red
shot({ ...C(.8, [2.6, .9, -8.5], [0, 4.4, 5], [1.6, 1.2, -9.6], [-.2, 3.6, 4], 58, 56), S: (S, t, lt) => { const k = clamp01(lt / .5), z = lerp(8, 2.4, ease.out(k)), y = 3.4 * Math.sin(PI * lerp(.34, 1, k)), ld = lt >= .5;
    S.beasts = { wolf: { p: [lerp(1.6, -.6, k), Math.max(0, y), z], rot: [ld ? .12 : lerp(-.22, .25, k), PI - .55, 0], s: 1, pose: ld ? { ...run(0), WLegFL: [-.5, 0, .12], WLegFR: [-.3, 0, -.12], WLegBL: [.45, 0, 0], WLegBR: [.3, 0, 0] } : leap(k) } };
    S.pow = [stream({ path: [[7.5, .8, 14], [3.8, 5.2, 11.5], [lerp(1.6, -.6, k) + 1.0, y + 2.4, z + 3.2]], k: 1, tail: clamp01((lt - .1) / .6), r: 1.35, n: 2000, pal: 'red', seed: 4 }), ...(ld ? [snow({ p: [-.6, 0, 1.6], age: lt - .5, n: 110, spd: 11 }), rocks({ p: [-.6, .3, 1.6], age: lt - .5, n: 26, spd: 10 }), burst({ p: [-.6, .5, 2.6], age: lt - .5, n: 420, pal: 'red', spd: 20 }), ring({ p: [-.6, .2, 2], age: lt - .5, r: 13, flat: true })] : []), snow({ p: [4, 0, 9], age: lt + .1, n: 70, spd: 9 })]; S.ink = FL(lt, [1, 0, 1, 0, 0, 0, 1, 1, 0, 1]); S.shake = kick(lt, .5, 3.4); } });
// 4. the raven dives out of the moon, the violet storm behind it
shot({ ...C(.8, [-.8, 2.2, -9], [0, 8.6, 8], [.2, 1.8, -10], [0, 6.2, 6], 58, 58), S: (S, t, lt) => { const k = clamp01(lt / .8), q = ease.io(k), p = [lerp(-1.2, 1.0, q), lerp(9.6, 5.2, q), lerp(8, .5, q)];
    S.beasts = { raven: { p, rot: [lerp(.45, .1, q), PI + lerp(-.35, .3, q), lerp(.2, -.12, q)], s: 1.75, pose: fly_(lerp(.75, -.05, clamp01((lt % .4) / .3)), .15) } };
    S.pow = [...[-1, 1].map(s => stream({ path: [[p[0] + s * 7, p[1] + 9, p[2] + 14], [p[0] + s * 6.2, p[1] + 5, p[2] + 8], [p[0] + s * 3.6, p[1] + 2.6, p[2] + 5], [p[0] + s * .8, p[1] + .4, p[2] + 5.2]], k: 1, tail: .1, r: 1.0, n: 1900, pal: 'violet', seed: 6 + s })), burst({ p: [p[0], p[1] + 1, p[2] + 2.5], age: lt + .08, n: 420, pal: 'violet', spd: 24, grav: 6, seed: 12 }), snow({ p: [1, 0, 6], age: lt - .35, n: 90, spd: 11 })]; S.ink = FL(lt, [0, 1, 0, 0, 1, 0, 1, 0]); S.shake = kick(lt, .35, 2); } });
// 5. the king answers: he hits the ground and black ice breaks out all around him
shot({ ...C(.9, [1.6, 1.0, -13], [0, 7.4, 8], [.6, 1.3, -14.5], [0, 7.6, 8], 60, 58), S: (S, t, lt) => { const k = clamp01(lt / .16), r = clamp01((lt - .22) / .16);
    S.beasts = { king: { p: [0, 0, 8], rot: [0, PI - .16, 0], s: 1.12, pose: r > 0 ? { ...ROAR(1), KBody: [lerp(.3, -.06, r), 0, 0], KArmL: [lerp(-.9, -.75, r), 0, .95 * r], KArmR: [lerp(-.9, -.75, r), 0, -.95 * r] } : SMASH(k) } };
    const g = clamp01((lt - .1) / .22); S.ice = [[5.6, 6.5, 7.5, 2], [-5.8, 6.8, 8.5, 5], [8.4, 11, 11.5, 7], [-8.8, 11.5, 12, 9], [3.6, .8, 3.4, 11], [-3.8, .4, 3.8, 13]].map(([x, z, h, s], i) => ({ p: [x, 0, z], k: clamp01(g * 1.4 - i * .05), h, r: h * .2, n: 15, seed: s, dir: [x * .05, 0, -.12] }));
    S.pow = [...hit({ p: [0, 1.2, 4.4], age: lt - .1, pals: ['ice'], size: .95, seed: 21 }), ...[-1, 1].map(s => stream({ path: [[s * 4.5, 0, 9.5], [s * 8.5, 7, 11.5], [s * 5.5, 14.5, 12], [s * 1.5, 18, 12]], k: clamp01((lt - .12) / .3), r: 1.5, n: 1500, pal: 'ice', seed: 30 + s }))]; S.ink = FL(lt, [0, 1, 1, 0, 1, 0, 1, 0, 0]); S.shake = kick(lt, .1, 5); } });
// 6. the sky turns: all three stand against him while the gold climbs out of the ground
shot({ sky: 'moonG', ...C(.8, [0, 1.9, -14], [0, 7.2, 20], [0, 1.7, -10.5], [0, 7.0, 20], 58, 60, 'lin'), actors: { hero: hero([-1.0, 0, 4.4], 0, { keys: K(OPEN) }) },
  S: (S, t, lt) => { S.windD = [1, .5, 0]; const k = ease.out(clamp01((lt + .14) / .5)); S.beasts = { king: { p: [0, 0, 24], rot: [0, PI, 0], s: 1.35, pose: ROAR(1) }, wolf: { p: [2.1, 0, 3.4], rot: [0, -.3, 0], s: .8, pose: { WLegFL: [-.2, 0, .08], WLegBR: [.2, 0, 0], WTail: [.3, .2 * Math.sin(t * 9), 0], DragonJaw: [.5, 0, 0] } }, raven: { p: [2.5, 6.3, 5.4], rot: [-.25, -.2, 0], s: 1.1, pose: fly_(.5 * Math.sin(t * 14) + .25) } };
    S.pow = [swirl({ p: [0, 0, 5.4], k, r: 6.0, h: 15, n: 3000, pal: 'gold' }), ring({ p: [0, .2, 5], age: lt, r: 18, flat: true, col: '#ffcf50' }), snow({ p: [0, 0, 8.5], age: lt, n: 80, spd: 12 }), rocks({ p: [0, .3, 6.5], age: lt, n: 40, spd: 13 })]; S.shake = 1.2; } });
// 7. all of them at once: gold, red and violet run through the black ice and the king is thrown back
shot({ sky: 'moonG', ...C(1, [.8, 2.4, -18], [0, 6.6, 6], [-1.0, 2.0, -16.5], [-.8, 6.6, 6], 56, 56, 'lin'), actors: { hero: hero([5.0, 0, 3.4], -PI / 2 - .5, { ...F([0, 'fierce']), keys: K(CUT) }) },
  S: (S, t, lt) => { S.windD = [1, .2, 0]; const h = .46, u = clamp01((lt + .05) / .5), kp = fly(lt, h, [-4.6, 0, 9], [-9.5, 0, 20], 5, .8);
    S.beasts = { king: { p: kp, rot: [lt > h ? -.35 * clamp01((lt - h) / .2) : .05, PI / 2 + .75, 0], s: 1.05, pose: lt > h ? HURT : SMASH(.8) }, wolf: { p: [lerp(6.5, -1.2, ease.in(u)), 2.2 * Math.sin(PI * u * .8), lerp(9.5, 8.6, u)], rot: [-.1, -PI / 2 - .15, 0], s: .9, pose: leap(u) }, raven: { p: [lerp(4, -2.2, ease.in(u)), lerp(13, 9.2, u), 7.5], rot: [.35, -PI / 2 - .4, .3], s: 1.4, pose: fly_(.35 * Math.sin(t * 16), .3) } };
    const c = clash({ a: [[4.0, 3.2, 3.2], 'gold'], b: [[-3.4, 6.0, 5.2], 'ice'], at: [-.6, 4.0, 3.6], lt, t0: -.14, travel: .22, hold: .3, r: 1.7, win: .7, seed: 40 });
    S.pow = [...c, ...(lt > .36 && lt < .85 ? [stream({ path: [[4.5, 3, 3.4], [-3, 4.4, 4.0], [-14, 6.4, 9]], k: clamp01((lt - .34) / .12), tail: clamp01((lt - .55) / .28), r: 2.1, n: 1900, pal: 'gold', seed: 50 })] : []), ...hit({ p: [-4.6, 5, 7], age: lt - h, pals: ['gold', 'red', 'violet'], dir: [-.8, .3, .2], size: 1.2, seed: 60 })].slice(0, 14); S.shake = kick(lt, .08, 2) + kick(lt, h, 6); } });
export const SHOTS = SH, DURATION = T[7];
