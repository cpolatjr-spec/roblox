// "In This Town, Your Sword Makes You FORGET". Shots are tied to story beats (BEATS) in timeline.js.
// Sets (world.js): town, hill, house, bridge, void. All positions (actors, cameras, effects) are in the coordinates of the shot's set.
// Bone angles [x, y, z]: x < 0 swings a limb forward; LeftArm z > 0 / RightArm z < 0 raise arms sideways; Head x < 0 lifts the chin.
// rotY: 0 faces +z, PI faces -z. A character facing +z has its left hand at +x. With the camera looking to +z, +x is screen-left.
// A held sword points forward while the arm hangs, and up when the arm reaches forward (arm x = -PI / 2); arm x = -PI points it backwards over the head.
import { LINES, BEATS } from './timeline.js';
import { stream, burst, swirl, ring, snow, rocks, clash, hit, fly, kick } from './power.js';
import { ramp, lerp, bump, clamp01, ease, GATEZ, TOWER, EDGE, TIERC } from './util.js';
export const DURATION = 7; export const CAPTIONS = []; export { BEATS, LINES };

const B = k => BEATS[k], PI = Math.PI;
export const LIGHT = {     // per sky: sun, sky fill, environment, exposure, fog
  dusk: { sunD: [-0.6, 0.75, -0.7], sunC: '#ffc896', sun: 2.0, rimC: '#ff9ac0', rim: 1.8, hemi: 1.0, hc: '#b8a8f0', hg: '#5a3a34', env: 0.32, ex: 1.08, fog: ['#a8688c', 0.0050], key: 5, kc: '#ffe8d0', bt: 2.0 },
  hook: { sunD: [-0.6, 0.75, -0.7], sunC: '#ffcfa0', sun: 2.3, rimC: '#ffa0c0', rim: 2.2, hemi: 1.15, hc: '#c0b0f4', hg: '#5a3a34', env: 0.36, ex: 1.12, fog: ['#a8688c', 0.0045], key: 6, kc: '#ffe8d0', bt: 2.0 },
  day: { sunD: [-0.5, 0.9, -0.55], sunC: '#fff0d0', sun: 2.9, rimC: '#ffffff', rim: 1.0, hemi: 1.2, hc: '#c0dcff', hg: '#6a6a48', env: 0.34, ex: 0.98, fog: ['#c8dcea', 0.0030], key: 3, kc: '#fff4e4', bt: 2.6 },
  sea: { sunD: [-0.6, 0.85, -0.5], sunC: '#e8f4ff', sun: 2.7, rimC: '#8ad8ff', rim: 1.6, hemi: 1.15, hc: '#a0d0ff', hg: '#4a6a5a', env: 0.34, ex: 1.0, fog: ['#9ac8dc', 0.0034], key: 3, kc: '#f0f8ff', bt: 2.6 },
  storm: { sunD: [-0.5, 0.8, -0.6], sunC: '#b8a0ff', sun: 1.5, rimC: '#b060ff', rim: 2.6, hemi: 0.95, hc: '#9080e0', hg: '#2c2440', env: 0.28, ex: 1.15, fog: ['#3a2860', 0.0060], key: 5, kc: '#f0e4ff', bt: 2.0 },
  fire: { sunD: [-0.6, 0.7, -0.6], sunC: '#ffb070', sun: 1.7, rimC: '#ff8030', rim: 2.8, hemi: 0.9, hc: '#d09080', hg: '#5a2818', env: 0.28, ex: 1.08, fog: ['#5a2828', 0.0065], key: 5, kc: '#ffe0b8', bt: 2.0 },
  blood: { sunD: [-0.5, 0.8, -0.6], sunC: '#ff8a7a', sun: 1.5, rimC: '#ff2030', rim: 3.0, hemi: 0.95, hc: '#c06070', hg: '#3a1018', env: 0.28, ex: 1.15, fog: ['#4a0a14', 0.0075], key: 5, kc: '#ffd8cc', bt: 2.0 },
  night: { sunD: [-0.5, 0.85, -0.5], sunC: '#b8c8ff', sun: 1.7, rimC: '#8aa8ff', rim: 1.8, hemi: 1.05, hc: '#90a4e8', hg: '#4a3428', env: 0.3, ex: 1.15, fog: ['#26305c', 0.0055], key: 5.5, kc: '#ffe4c4', bt: 2.0 },
  army: { sunD: [-0.5, 0.8, -0.6], sunC: '#ffa078', sun: 1.7, rimC: '#ff5a30', rim: 2.8, hemi: 0.9, hc: '#b87890', hg: '#40201c', env: 0.28, ex: 1.12, fog: ['#5a2230', 0.0080], key: 5.5, kc: '#ffe0cc', bt: 2.0 },
  gorge: { sunD: [-0.7, 0.75, -0.5], sunC: '#ffd8a8', sun: 2.3, rimC: '#ffb890', rim: 1.8, hemi: 1.1, hc: '#b0b4f0', hg: '#5a4440', env: 0.33, ex: 1.05, fog: ['#a08ab0', 0.0040], key: 4.5, kc: '#ffeedc', bt: 2.2 },
  duel: { sunD: [-0.6, 0.75, -0.6], sunC: '#ffb488', sun: 1.9, rimC: '#ff6a48', rim: 2.8, hemi: 1.0, hc: '#c090b0', hg: '#4a2a28', env: 0.3, ex: 1.1, fog: ['#6a3048', 0.0052], key: 5.5, kc: '#ffe4d0', bt: 2.0 },
  dawn: { sunD: [-0.6, 0.8, -0.55], sunC: '#fff0d0', sun: 2.6, rimC: '#ffd0e0', rim: 1.6, hemi: 1.25, hc: '#d8d0ff', hg: '#7a6450', env: 0.36, ex: 1.0, fog: ['#f0c8c8', 0.0036], key: 3.5, kc: '#fff0e0', bt: 2.5 },
  stars: { sunD: [-0.5, 0.85, -0.5], sunC: '#c0b8ff', sun: 1.7, rimC: '#c8a0ff', rim: 2.0, hemi: 1.05, hc: '#a0a0f0', hg: '#3a3040', env: 0.3, ex: 1.12, fog: ['#2c2a68', 0.0050], key: 5.5, kc: '#ffe8dc', bt: 2.0 },
  galaxy: { sunD: [-0.5, 0.85, -0.5], sunC: '#e0c0ff', sun: 1.9, rimC: '#ff90e0', rim: 2.6, hemi: 1.05, hc: '#b090ff', hg: '#40304a', env: 0.36, ex: 1.1, fog: ['#3a1a64', 0.0050], key: 5, kc: '#fff0f8', bt: 2.0 },
};
LIGHT.void = { ...LIGHT.stars, env: 0.42, fog: ['#0a0a1e', 0.002] };
export const baseState = () => ({ set: 'town', sky: 'dusk', wind: 1, lan: 1, petals: 1, flash: 0, tint: [1, 1, 1], fade: 0 });

// ---------------- poses ----------------
const K = (o = {}) => [{ t: 0, ...o }];
const SIT = { LeftLeg: [-1.5, 0.12, 0], RightLeg: [-1.5, -0.12, 0] };
const EAT = { ...SIT, LeftArm: [-1.05, 0, -0.1], RightArm: [-1.05, 0, 0.1] };
const run = (rate = 14, amp = 0.95) => (t, p) => { const s = Math.sin(t * rate); p.LeftLeg[0] -= s * amp; p.RightLeg[0] += s * amp; p.LeftArm[0] += s * amp; p.RightArm[0] -= s * amp; p.y += Math.abs(Math.cos(t * rate)) * 0.32; p.Torso[0] += 0.14; };
const pant = (a = 0.05) => (t, p) => { p.Torso[0] += 0.06 + Math.sin(t * 9) * a; };
const shake = (a = 0.05) => (t, p) => { p.RightArm[0] += Math.sin(t * 29) * a; p.LeftArm[0] += Math.sin(t * 27) * a; p.Head[2] += Math.sin(t * 23) * a * 0.4; };
const jump = (rate = 7, h = 0.9) => (t, p, i) => { p.y += Math.abs(Math.sin(t * rate + i)) * h; };
const both = (...f) => (t, p, i) => f.forEach(g => g(t, p, i));
// sword strokes: ready over the shoulder, then a fast cut at t0
const SLASH = (t0 = 0.3, d = 0.16) => [{ t: 0, RightArm: [-2.7, 0.2, -0.35], LeftArm: [-1.2, 0, -0.5], Torso: [0, -0.35, 0], LeftLeg: [-0.35, 0, 0], RightLeg: [0.35, 0, 0] }, { t: t0, RightArm: [-2.95, 0.25, -0.45], LeftArm: [-1.4, 0, -0.5], Torso: [-0.08, -0.5, 0], LeftLeg: [-0.3, 0, 0], RightLeg: [0.35, 0, 0] },
  { t: t0 + d, e: 'out', RightArm: [-0.75, -0.3, 0.65], LeftArm: [0.5, 0, 0.5], Torso: [0.16, 0.5, 0], LeftLeg: [-0.7, 0, 0], RightLeg: [0.6, 0, 0], y: -0.25 }, { t: t0 + d + 1.2, RightArm: [-0.6, -0.3, 0.7], LeftArm: [0.6, 0, 0.55], Torso: [0.2, 0.55, 0], LeftLeg: [-0.75, 0, 0], RightLeg: [0.62, 0, 0], y: -0.28 }];
const GUARD = { RightArm: [-1.25, 0, 0.35], LeftArm: [-1.25, 0, -0.35], LeftLeg: [-0.3, 0, 0], RightLeg: [0.3, 0, 0] };
const RAISE = { RightArm: [-2.35, 0, -0.1], LeftArm: [0.1, 0, 0.3], Head: [-0.15, 0, 0], LeftLeg: [-0.2, 0, 0.05], RightLeg: [0.2, 0, -0.05] };
const GRIPHIP = { LeftArm: [0.05, 0, 0.1], RightArm: [-0.75, 0, 0.95], LeftLeg: [-0.3, 0, 0], RightLeg: [0.3, 0, 0] };
const LOOKUP = { Head: [-0.5, 0, 0] };

// ---------------- characters ----------------
const P = (pos, rotY = 0, d = {}) => ({ pos, rotY, blink: true, faces: [[0, 'neutral']], keys: K(), ...d });
const mv = (p, from, to, e = 'lin', arc) => ({ path: { p, from, to, e, arc } });
const walk = (cadence = 8) => ({ walk: { from: 0, until: 99, cadence } });
const SW = (tier, o = {}) => ({ sword: { tier, ...o } });
const F = (...a) => ({ faces: a });
const BLANK = { faces: [[0, 'neutral']], keys: [{ t: 0, Head: [0, 0, 0] }, { t: 0.5, Head: [0, 0.15, 0.2] }] };
const greyIn = (a, b) => lt => ramp(lt, a, b);
const shogun = (pos, rotY, d = {}) => P(pos, rotY, { faces: [[0, 'baron']], blink: false, scale: 1.12, breathAmp: 0.012, ...SW('mythic'), ...d });
const oniA = (pos, rotY, d = {}) => P(pos, rotY, { scale: 1.75, blink: false, breathAmp: 0.05, ...d });
const XS = ['xa', 'xb', 'xc', 'xd', 'xe', 'xf', 'xg', 'xh'];
// a crowd of townspeople: spots = [[x, z, rotY]], f(i) adds to each
const crowd = (spots, f = () => ({}), keys = XS) => { const o = {}; spots.forEach(([x, z, r], i) => { if (i < keys.length) o[keys[i]] = P([x, 0, z], r, { idx: i, ...f(i) }); }); return o; };
// round the dinner table (seat height -1.5): Grandpa at the back, Hana and the hero at the sides, the fourth place in front
const TABLE = (o = {}) => { const s = { grandpa: P([0, -1.38, 4.2], PI, { keys: K(EAT) }), hana: P([3.5, -1.5, 0.4], -PI / 2 - 0.25, { scale: 0.92, keys: K(EAT) }), hero: P([-3.5, -1.38, 1.3], PI / 2 + 0.25, { saya: false, keys: K(EAT) }) }; for (const [k, v] of Object.entries(o)) s[k] = { ...(s[k] || {}), ...v }; return s; };

// ---------------- shots ----------------
const S_ = [];
const shot = (from, to, set, sky, p0, l0, p1, l1, fov, def = {}) => { const d = to - from, [f0, f1] = Array.isArray(fov) ? fov : [fov, fov], s = def.S;
  S_.push({ actors: {}, aperture: 0.00025, ...def, from, set, cam: [{ t: 0, pos: p0, look: l0, fov: f0 }, { t: d, pos: p1, look: l1, fov: f1 }], S: (S, t, lt) => { S.set = set; S.sky = sky; s?.(S, t, lt, d); } }); };
const FREE = { minD: 0 };
// the beauty shot of one tier: the sword turns slowly in front of coloured rays
const beauty = (from, to, tier, o = {}) => shot(from, to, 'void', 'void', o.p0 || [1.6, -1.6, -12.4], o.l0 || [0, -0.3, 0], o.p1 || [-0.6, 0.5, -9.4], o.l1 || [0, 0.5, 0], o.fov || 44, { ...FREE, aperture: 0, key: 9, focus: [0, 1, 0], bloom: 0.7, S: (S, t, lt, d) => { S.voidC = TIERC[tier]; S.petals = 0; const k = ease.out(clamp01(lt / 0.55)); S.swords = [{ tier, p: [0, lerp(-7, -0.8, k), 0], rot: [0.12, lerp(-2.6, 0.35, k) + lt * 0.35, -0.42], s: 1.15 }];
  S.bursts = [{ p: [0, 0.6, 0.4], k: (lt - 0.12) / 1.3, n: 110, col: TIERC[tier], spread: 6, grav: 1.5, seed: 3 }]; S.booms = [{ p: [0, 0.8, 2], k: (lt - 0.1) / 0.9, size: 9, col: TIERC[tier], o: 0.4 }]; o.S?.(S, t, lt, d); } });
const Qk = (p, t0, s) => (S, lt) => { (S.q = S.q || []).push({ p, k: clamp01((lt - t0) / 0.25), s }); };


LIGHT.moonN = { sunD: [0.75, 0.75, -0.35], sunC: '#e8f0ff', sun: 1.9, rimC: '#a8c8ff', rim: 2.4, hemi: 1.1, hc: '#8aa0e0', hg: '#6a78a8', env: 0.30, ex: 1.0, fog: ['#8098c4', 0.0060], key: 3, kc: '#f0f4ff', bt: 2.6 };
LIGHT.moonG = { sunD: [0.75, 0.75, -0.35], sunC: '#ffd890', sun: 1.7, rimC: '#ffb020', rim: 3.4, hemi: 0.8, hc: '#a06838', hg: '#4a2010', env: 0.24, ex: 1.0, fog: ['#4a1c08', 0.0090], key: 3, kc: '#ffe4b0', bt: 2.6 };
const GOLD = '#ffb81e', INK = '#0b0610', RED = '#c4122c', PALE = '#f4f6ff';
const st = lt => Math.floor(lt * 12) * 1.37;
// anime: true = drawn on twos (12 drawings a second), two-tone world, ink and powers. Leave it out for normal scenes.
const X2 = (a) => ({ anime: true, minD: 0, aperture: 0, set: 'field', steady: false, blur: 1, sway: 0, ...a, S: (S, t, lt) => { S.set = 'field'; S.sky = a.sky || 'moonN'; S.ink = 0; S.tails = 1; S.inkSeed = Math.floor(lt * 12 + 1e-6); S.petals = 0.35; S.wind = 1.4; a.S?.(S, t, lt); if (S.sky === 'moonG') S.ink = 1; } });
const FL = (lt, a) => a[Math.floor(lt * 12 + 1e-6)] ?? 0; // ink lines per drawing
const H0 = [3.5, 0, 5], V0 = [-3.3, 0, 6.5], fH = -PI / 2 - 0.85, fV = PI / 2 + 0.75;
const hero = (pos, r, d = {}) => P(pos, r, { ...SW('legendary'), saya: true, blink: false, breathAmp: 0.012, ...F([0, 'determined']), keys: K(GUARD), ...d });
const vil = (pos, r, d = {}) => shogun(pos, r, { breathAmp: 0.008, keys: K({ RightArm: [0.1, 0, -0.35], LeftArm: [0.05, 0, 0.2] }), ...d });
const cam = (p0, l0, p1, l1, f0, f1 = f0, e = ease.out) => (lt, _, d) => 0;
const C = (T, p0, l0, p1, l1, f0, f1, e = 'out') => ({ cam: [{ t: 0, pos: p0, look: l0, fov: f0 }, { t: T, pos: p1, look: l1, fov: f1 ?? f0 }], camEase: e });
const HIT = { RightArm: [-0.75, -0.3, 0.65], LeftArm: [0.5, 0, 0.6], Torso: [0.24, 0.5, 0], LeftLeg: [-0.95, 0, 0], RightLeg: [0.85, 0, 0], y: -0.42 };
const BRACE = { RightArm: [-1.35, 0, 0.5], LeftArm: [-1.35, 0, -0.5], Torso: [0.28, 0, 0], Head: [0.05, 0, 0], LeftLeg: [-0.85, 0, 0], RightLeg: [0.75, 0, 0], y: -0.36 };
const LUNGE = { RightArm: [-1.55, 0, 0.1], LeftArm: [0.7, 0, 0.5], Torso: [0.3, -0.35, 0], LeftLeg: [-0.95, 0, 0], RightLeg: [0.85, 0, 0], y: -0.42 };
const CAST = { RightArm: [-1.5, 0, 0], LeftArm: [-1.5, 0, 0.1], Torso: [0.2, 0, 0], LeftLeg: [-0.6, 0, 0], RightLeg: [0.6, 0, 0], y: -0.2 };
const HURT = { RightArm: [-1.1, 0, -1.0], LeftArm: [-1.1, 0, 1.0], Torso: [-0.5, 0, 0], Head: [-0.35, 0, 0], LeftLeg: [-1.0, 0, 0.2], RightLeg: [-0.6, 0, -0.2] };
const L3 = -PI / 2, R3 = PI / 2;   // facing screen-right / screen-left (camera looks to +z)
export const SHOTS = [
  // 1. frame 0 is already a hit coming: his red wave crosses the picture and meets the hero's gold one
  X2({ from: 0, to: 1.0, ...C(1, [0, 3.0, -17], [0, 6.0, 6], [.5, 2.4, -15], [.3, 5.4, 6], 56, 54), actors: { hero: hero([5.3, 0, 4], L3 - .5, { ...F([0, 'fierce']), keys: K(LUNGE) }), shogun: vil([-5.3, 0, 4], R3 + .5, { helm: false, ...F([0, 'baronGrin']), keys: K(CAST) }) },
    S: (S, t, lt) => { S.windD = [1, .2, -.1]; S.pow = clash({ a: [[3.7, 3.0, 3.0], 'gold'], b: [[-3.7, 3.3, 3.0], 'red'], at: [.3, 3.5, 3.2], lt, t0: -.12, travel: .24, hold: .55, r: 1.35, win: -.35 }); S.ink = FL(lt, [0, 1, 0, 1, 0, 1, 0, 1, 1, 1, 1, 1]); S.shake = kick(lt, .12, 1.6) + kick(lt, .67, 4); } }),
  // 2. thrown back: the body leaves first, the camera chases it, a stone lantern breaks on the way
  X2({ from: 1.0, to: 1.75, ...C(.75, [1, 2.2, -8.5], [1, 3.6, 5], [6.5, 2.0, -8], [8.5, 3.2, 6], 60, 56), actors: { hero: hero([0, 0, 4], L3, { ...F([0, 'shocked'], [.4, 'fierce']), keys: [{ t: 0, ...HURT }, { t: .38, ...HURT }, { t: .55, e: 'out', ...BRACE }], posF: lt => fly(lt, -.04, [-1, 1.2, 4], [7.6, 0, 5], 1.4, .6) }) },
    S: (S, t, lt) => { S.windD = [-1, .15, 0]; S.pow = [...hit({ p: [-1.4, 3, 4], age: lt + .05, pals: ['red'], dir: [1, .15, 0] }), ...hit({ p: [5.4, 2, 7.2], age: lt - .13, pals: [], dir: [.8, .3, -.2], size: .8, seed: 5 }), snow({ p: [6.2, 0, 4.4], age: lt - .22, dir: [1, .1, 0], n: 60, spd: 8, seed: 9 }), burst({ p: [6.6, .4, 4], age: lt - .2, dir: [-1, .4, 0], pal: 'gold', n: 200, spd: 14 })]; S.ink = FL(lt, [1, 0, 1, 0, 1, 0]); S.shake = kick(lt, 0, 3) + kick(lt, .13, 3); } }),
  // 3. no rest: his red column falls from the sky where the hero stands
  X2({ from: 1.75, to: 2.5, ...C(.75, [-2.6, 1.0, -8], [1.2, 6.2, 6], [-2.0, 1.4, -10], [1.0, 5.2, 6], 64, 60), actors: { hero: hero([3.2, 0, 5], PI + .4, { ...F([0, 'shocked']), keys: K(BRACE), posF: lt => lt > .24 ? [-30, 0, 5] : [2.2, 0, 5] }) },
    S: (S, t, lt) => { S.pow = [...(lt < .62 ? [stream({ path: [[-3.5, 19, 9], [.2, 10, 6.5], [2.2, .3, 5]], k: clamp01(lt / .22), tail: clamp01((lt - .4) / .25), r: 2.3, n: 1700, pal: 'red', flare: 1 })] : []), ...hit({ p: [2.2, .8, 5], age: lt - .2, pals: ['red'], size: 1.15, seed: 21 })]; S.ink = FL(lt, [0, 0, 1, 0, 1, 1, 0, 1, 0]); S.shake = kick(lt, .2, 5); } }),
  // 4. the hero is already past him: two fast gold cuts, the villain's body jerks on each
  X2({ from: 2.5, to: 3.25, ...C(.75, [2.4, 2.4, -8], [-.4, 4.4, 5], [-2.4, 2.0, -7.4], [-.4, 4.2, 5], 56), actors: { shogun: vil([-.6, 0, 5], PI - .3, { helm: false, ...F([0, 'baronScared']), keys: [{ t: 0, Torso: [0, 0, 0] }, { t: .12, Torso: [.05, .7, .25], RightArm: [-.4, 0, -1.1], LeftArm: [-.3, 0, .9] }, { t: .34, Torso: [.05, .5, .15] }, { t: .42, Torso: [-.4, -.7, -.3], Head: [-.4, 0, 0], RightArm: [-1, 0, -.9], LeftArm: [-1, 0, 1.2], y: .5 }] }), hero: hero([0, 0, 3], 0, { ...F([0, 'fierce']), keys: K(HIT), posF: lt => lt < .3 ? [lerp(-7, 4.6, ease.out(clamp01(lt / .14))), .2, 3.2] : [lerp(4.6, -5.4, ease.out(clamp01((lt - .3) / .14))), .6, 3.2], rotYF: lt => lt < .3 ? R3 : L3 }) },
    S: (S, t, lt) => { S.windD = [lt < .3 ? -1 : 1, .1, 0]; S.pow = [stream({ path: [[-8, 1.2, 3.4], [-1, 2.6, 2.4], [4.8, 3.4, 3.4]], k: clamp01((lt + .06) / .16), tail: clamp01((lt - .08) / .2), r: .42, n: 600, pal: 'gold', seed: 3 }), stream({ path: [[5.4, 6, 3.4], [0, 3.0, 2.4], [-6.4, 1.2, 3.4]], k: clamp01((lt - .28) / .14), tail: clamp01((lt - .42) / .22), r: .48, n: 600, pal: 'gold', seed: 8 }), ...hit({ p: [-.6, 2.6, 5.6], age: lt - .1, pals: ['gold'], size: .6, seed: 4 }), ...hit({ p: [-.6, 3, 5.8], age: lt - .36, pals: ['gold', 'red'], size: .8, seed: 6 })].filter(e => !(e.kind === 'stream' && (e.tail >= 1 || e.k <= 0))); S.ink = FL(lt, [1, 1, 0, 0, 1, 1, 0, 1, 0]); S.shake = kick(lt, .1, 2) + kick(lt, .36, 3.4); } }),
  // 5. the sky turns: the hero's power climbs out of the ground while the camera keeps driving in
  X2({ from: 3.25, to: 4.1, sky: 'moonG', ...C(.85, [0, 1.8, -15], [0, 7.6, 20], [0, 1.6, -10.5], [0, 7.4, 20], 58, 60, 'lin'), actors: { hero: hero([0, 0, 6], 0, { keys: K({ RightArm: [0, 0, -.6], LeftArm: [0, 0, .55], LeftLeg: [0, 0, .12], RightLeg: [0, 0, -.12] }) }) },
    S: (S, t, lt) => { S.windD = [1, .5, 0]; S.petals = 0; const k = ease.out(clamp01((lt + .12) / .5)); S.pow = [swirl({ p: [0, 0, 6.5], k, r: 5.2, h: 15, n: 3000, pal: 'gold' }), ring({ p: [0, .2, 6.5], age: lt, r: 18, flat: true, col: '#ffcf50' }), snow({ p: [0, 0, 8.5], age: lt, n: 90, spd: 13 }), rocks({ p: [0, .3, 6.5], age: lt, n: 40, spd: 13 })]; S.shake = 1.2; } }),
  // 6. the finish: the gold wave runs through the red one and through him
  X2({ from: 4.1, to: 5.0, sky: 'moonG', ...C(.9, [.8, 2.6, -16], [0, 5.8, 6], [-1.4, 2.2, -14.5], [-1.2, 5.6, 6], 56, 56, 'lin'), actors: { hero: hero([5.2, 0, 4], L3 - .5, { ...F([0, 'fierce']), keys: K(HIT) }), shogun: vil([-5, 0, 4], R3 + .5, { helm: false, ...F([0, 'baronScared']), keys: [{ t: 0, ...CAST }, { t: .4, ...CAST }, { t: .5, ...HURT }], posF: lt => fly(lt, .46, [-5, 0, 4], [-13, 0, 9], 4, .7) }) },
    S: (S, t, lt) => { S.petals = 0; S.windD = [1, .2, 0]; const c = clash({ a: [[4.8, 3.2, 3.6], 'gold'], b: [[-3.8, 3.4, 3.6], 'red'], at: [-.6, 3.6, 3.4], lt, t0: -.14, travel: .22, hold: .3, r: 1.9, win: .7, seed: 40 }); S.pow = [...c, ...(lt > .38 && lt < .8 ? [stream({ path: [[5, 3, 3.6], [-3, 3.8, 3.4], [-15, 4.6, 5]], k: clamp01((lt - .34) / .12), tail: clamp01((lt - .5) / .28), r: 2.6, n: 2200, pal: 'gold', seed: 50 })] : []), ...hit({ p: [-5, 3, 4], age: lt - .46, pals: ['gold', 'red'], dir: [-.8, .3, .2], size: 1.2, seed: 60 })]; S.shake = kick(lt, .08, 2) + kick(lt, .46, 6); } }),
  // 7. still moving: the hero skids to a stop toward us, dust and shards rain down, the next story line starts over this picture
  X2({ from: 5.0, to: 6.0, sunD: [-0.55, 0.62, -0.75], ...C(1, [-2.2, 1.2, -6], [.6, 3.8, 5], [-1.0, 2.0, -4.6], [.4, 4.3, 5], 56, 50), actors: { hero: hero([0, 0, 4], PI + .35, { ...F([0, 'fierce'], [.5, 'determined']), keys: [{ t: 0, ...BRACE }, { t: .5, ...BRACE }, { t: .9, e: 'io', ...GUARD }], posF: lt => [lerp(3.2, .3, ease.out(clamp01(lt / .45))), 0, 4.4] }) },
    S: (S, t, lt) => { S.windD = [1, .25, .1]; S.pow = [...hit({ p: [-7, 3, 16], age: lt + .06, pals: ['gold', 'red'], size: 1.2, seed: 70 }), snow({ p: [2.2, 0, 5.4], age: lt, dir: [1, .1, .3], n: 60, spd: 7, size: .8 }), burst({ p: [0, 12, 8], age: lt * .8 + .2, n: 300, pal: 'gold', spd: 26, seed: 71 })]; S.ink = FL(lt, [1, 0, 1, 0]); S.shake = kick(lt, 0, 2); } }),
  // 8. normal scene again (no `anime`): soft light, smooth 60 fps, no ink
  { from: 6.0, to: 7.0, set: 'field', minD: 0, aperture: 0, ...C(1, [0, 2.3, -16], [0, 6.4, 14], [0, 2.0, -14], [0, 6.4, 14], 56), actors: { hero: hero([1.6, 0, 5], PI - .1, { keys: K(GUARD) }) }, S: (S) => { S.set = 'field'; S.sky = 'moonN'; S.petals = .5; } },
];
