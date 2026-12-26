// "In This Town, You Can Turn Into a GIANT". Shots are tied to the narration: W(line, 'word', n) is the start of a word.
// The square is at the origin, the main street runs to +z with the footbridge at z = 72, the clock tower next to it, the white wall all round at radius 130.
// Bone angles [x, y, z]: x < 0 swings a limb forward; LeftArm z > 0 / RightArm z < 0 raise arms sideways; Head x < 0 lifts the chin.
// rotY: 0 faces +z, PI faces -z. With the camera looking to +z, +x is screen-left.
import { DURATION, LINES, WORDS, CAPTIONS as CAPS } from './timeline.js';
import { ramp, lerp, bump, clamp01, ease, hash, k01, ss, WR, WH, WT, TOWER, STATUE, BAKERY, CRATE, MOUNT } from './util.js';
import { LIGHT as LT } from './light.js';
import { GPOSE as GP, mixG, tweakG } from './poses.js';
import { Vector3 as V3 } from 'three';
const PI = Math.PI, L = i => LINES[i].from, E = i => LINES[i].to;
// the ranks are one big word in their own colour instead of a caption
const RANK = [[3, 'COMMON', '#c8ccd4'], [4, 'RARE', '#4a9cff'], [5, 'EPIC', '#b45cff'], [6, 'LEGENDARY', '#ffc430'], [12, 'MYTHIC', '#ff2a2a'], [29, 'SECRET', 'rainbow']];
export const BIG = RANK.map(([i, text, col]) => { const c = CAPS.find(c => c.rank && Math.abs(c.from - L(i)) < 0.5); return { text, col, from: (c?.from ?? L(i)) - 0.02, to: i === 12 ? L(13) - 0.05 : i === 29 ? c.to + 0.02 : c.to + 0.02, y: 0.665, s: i === 29 ? 0.42 : 1, shake: i === 12 }; });
export const CAPTIONS = CAPS.filter(c => !c.rank); CAPTIONS[0].from = 0;          // the first word is on screen in the very first frame
export { DURATION, LINES }; export const LIGHT = LT; export const BEATS = {};
const W = (i, w, n = 0) => { const h = WORDS[i].filter(q => q[0] === w)[n]; if (!h) throw new Error(`no word ${w} in line ${i}: ${WORDS[i].map(q => q[0]).join(' ')}`); return h[1] - 0.04; };
export const baseState = t => ({ set: 'town', sky: 'day', flash: 0, tint: [1, 1, 1], fade: 0 });
const L3 = (a, b, k) => a.map((v, i) => lerp(v, b[i], k)), add = (a, b) => a.map((v, i) => v + b[i]), mul = (a, k) => a.map(v => v * k);
const K = (o = {}) => [{ t: 0, ...o }], KK = (...a) => a;
const run = (rate = 14, amp = 0.95) => (t, p) => { const s = Math.sin(t * rate); p.LeftLeg[0] -= s * amp; p.RightLeg[0] += s * amp; p.LeftArm[0] += s * amp; p.RightArm[0] -= s * amp; p.y += Math.abs(Math.cos(t * rate)) * 0.3; p.Torso[0] += 0.16; };
const dash = (rate = 19) => (t, p) => { const s = Math.sin(t * rate); p.LeftLeg[0] -= s * 1.15; p.RightLeg[0] += s * 1.15; p.LeftArm = [1.0, 0, 0.35]; p.RightArm = [1.0, 0, -0.35]; p.y += Math.abs(Math.cos(t * rate)) * 0.25; p.Torso[0] += 0.42; p.Head[0] -= 0.30; };
const shake = (a = 0.05) => (t, p) => { p.RightArm[0] += Math.sin(t * 29) * a; p.LeftArm[0] += Math.sin(t * 27) * a; p.Head[2] += Math.sin(t * 23) * a * 0.4; };
const jump = (rate = 7, h = 0.9) => (t, p, i) => { p.y += Math.abs(Math.sin(t * rate + i)) * h; };
const flail = (t, p, i = 0) => { p.LeftArm[0] += 0.5 * Math.sin(t * 17 + i); p.RightArm[0] += 0.5 * Math.sin(t * 19 + i); p.LeftLeg[0] += 0.4 * Math.sin(t * 13); p.RightLeg[0] -= 0.4 * Math.sin(t * 13); };
const talk = (t, p) => { p.Head[0] += 0.05 * Math.sin(t * 13); p.RightArm[0] += 0.12 * Math.sin(t * 7); };
const both = (...f) => (t, p, i) => f.forEach(q => q(t, p, i));
const UP = { RightArm: [-2.7, 0, -0.3], LeftArm: [-2.7, 0, 0.3], Head: [-0.25, 0, 0], LeftLeg: [-0.1, 0, 0.12], RightLeg: [0.12, 0, -0.12] };
const SHRUG = { LeftArm: [-0.7, 0, 0.75], RightArm: [-0.7, 0, -0.75], Head: [0, 0, 0.16] }, HIPS = { LeftArm: [-0.2, 0.3, 0.5], RightArm: [-0.2, -0.3, -0.5], LeftLeg: [0, 0, 0.12], RightLeg: [0, 0, -0.12] };
const HOLD = { LeftArm: [-1.25, 0, -0.3], RightArm: [-1.25, 0, 0.3] }, OPEN = { LeftArm: [-0.5, 0, 1.25], RightArm: [-0.5, 0, -1.25], Head: [-0.2, 0, 0], LeftLeg: [0, 0, 0.12], RightLeg: [0, 0, -0.12] }, FISTS = { LeftArm: [-0.15, 0, 0.35], RightArm: [-0.15, 0, -0.35], LeftLeg: [-0.1, 0, 0.14], RightLeg: [0.1, 0, -0.14] };
const FLY = { Torso: [0.45, 0, 0], Head: [-0.55, 0, 0], LeftArm: [0.9, 0, 0.75], RightArm: [0.9, 0, -0.75], LeftLeg: [0.55, 0, 0.10], RightLeg: [-0.35, 0, -0.1] }, SLASH0 = { Torso: [0.1, -0.7, 0], Head: [-0.2, 0.5, 0], RightArm: [-2.6, 0, -0.5], LeftArm: [0.7, 0, 0.7], LeftLeg: [0.7, 0, 0.1], RightLeg: [-0.8, 0, -0.1] }, SLASH1 = { Torso: [0.5, 0.75, 0], Head: [-0.35, -0.5, 0], RightArm: [-0.6, 0, 0.7], LeftArm: [1.1, 0, 0.8], LeftLeg: [0.9, 0, 0.1], RightLeg: [-0.5, 0, -0.1] };
const SIT = { LeftLeg: [-1.5, 0, 0.1], RightLeg: [-1.5, 0, -0.1] }, SALUTE = { RightArm: [-2.35, 0, 0.62], LeftArm: [0, 0, 0.06], Torso: [-0.05, 0, 0] };
const PUNCH = { RightArm: [-1.62, 0, 0.1], LeftArm: [0.8, 0, 0.4], Torso: [0.35, 0.45, 0], Head: [-0.15, -0.35, 0], LeftLeg: [-0.7, 0, 0.1], RightLeg: [0.9, 0, -0.1] }, WINDUP = { RightArm: [0.9, 0, -0.4], LeftArm: [-1.2, 0, 0], Torso: [0.05, -0.55, 0], Head: [0, 0.45, 0], LeftLeg: [-0.5, 0, 0.1], RightLeg: [0.5, 0, -0.1] };
const STANCE_ = { LeftArm: [-1.0, 0, -0.2], RightArm: [0.5, 0, -0.35], Torso: [0.12, -0.3, 0], LeftLeg: [-0.55, 0, 0.1], RightLeg: [0.5, 0, -0.1], y: -0.2 };
const FALL = { LeftArm: [-1.9, 0, 0.6], RightArm: [-1.9, 0, -0.6], LeftLeg: [-0.9, 0, 0.15], RightLeg: [-0.6, 0, -0.15], Torso: [0.35, 0, 0] }, HANG = { LeftArm: [-3.0, 0, 0.1], RightArm: [-3.0, 0, -0.1], Head: [-0.1, 0, 0], LeftLeg: [0.15, 0, 0.05], RightLeg: [-0.15, 0, -0.05] };
const P = (pos, rotY = 0, d = {}) => ({ pos, rotY, blink: true, faces: [[0, 'neutral']], keys: K(), ...d });
const mv = ([a, b], from, to, e = 'lin', arc) => ({ pos: a, path: { p: b, from, to, e, arc } }), F = (...a) => ({ faces: a }), one = n => F([0, n]);
const XS = ['xe', 'xf', 'xg', 'xh', 'xa', 'xb', 'xc', 'xd'], XF = ['xa', 'xb', 'xc', 'xd'];
const folk = (spots, f = () => ({}), keys = XS) => { const o = {}; spots.forEach(([x, z, r, y], i) => { if (i < keys.length) o[keys[i]] = P([x, y ?? 0, z], r, { idx: i, ...one('happy'), ...f(i) }); }); return o; };
const S_ = [];
const shot = (from, to, set, sky, p0, l0, p1, l1, fov, def = {}) => { const d = to - from, [f0, f1] = Array.isArray(fov) ? fov : [fov, fov], s = def.S; if (!(d > 0.2)) throw new Error('short shot at ' + from.toFixed(2) + ' ' + d);
  S_.push({ actors: {}, aperture: 0, minD: 0, camEase: 'lin', ...def, from, to, set, cam: [{ t: 0, pos: p0, look: l0, fov: f0, relLive: def.relLive }, { t: d, pos: p1, look: l1, fov: f1, relLive: def.relLive }], S: (S, t, lt) => { S.set = set; S.sky = sky; s?.(S, t, lt, d); } }); };
const flash = (S, lt, t0, col = '#ffffff', k = 0.3, len = 0.16) => { const v = lt > t0 - 0.05 ? k * bump(lt, t0 - 0.05, t0 + len) : 0; if (v > (S.flash || 0)) { S.flash = v; S.flashCol = col; } };
const ink = (S, lt, t0, len = 0.085, a = '#12060a', b = '#fff0dc') => { if (lt >= t0 && lt < t0 + len) { S.ink = 1; S.inkA = a; S.inkB = b; } };
const it = (S, ...a) => { (S.items ??= []).push(...a); };
const dust = (p, k, s = 6, n = 34, col = '#e8d8c8', up = 0.6) => ({ p, k, s, n, a: 0.9, col, up });
const scarf = (S, who, d, o = {}) => { (S.scarf ??= {})[who] = { d, len: 5.5, amp: 0.45, ...o }; };
const cables = (S, on, a, b, k = 1, o = {}) => { (S.cables ??= []).push({ on, to: [a, b], k, ...o }); };
const G = (S, o) => { S.gi = { p: [0, 0, 158], ry: PI, s: 16, pose: GP.stand, look: [0, 0], ...o }; };
const WIDE = { shadowR: 150, shadow: [0, 40], focus: [0, 0, 0] }, MID = { shadowR: 60, focus: [0, 0, 0] };
const SW = [{ kind: 'swordR', bone: 'RightArm', o: [0, -1.68, 0.05], rot: [0, 0, 0] }, { kind: 'swordL', bone: 'LeftArm', o: [0, -1.68, 0.05], rot: [0, 0, 0] }], ND = [{ ...SW[0], kind: 'needleR' }, { ...SW[1], kind: 'needleL' }], ND1 = [{ ...SW[0], kind: 'needleR' }];
// the big word flashes when a body shoots up
const grow = (lt, t0, s0, s1, len = 0.42) => s0 + (s1 - s0) * k01(lt, t0, t0 + len, 'back');
