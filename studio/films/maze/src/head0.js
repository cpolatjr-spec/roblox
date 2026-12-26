// "In This Town, the Maze MOVES at Night". Shots are tied to the narration: W(line, 'word', n) is the start of a word.
// Town: the round table at the origin, the gate at z = 120, the maze behind it, the sea behind the maze. Maze: corridors 16 wide, the main one along z at x = 0.
// Bone angles [x, y, z]: x < 0 swings a limb forward; LeftArm z > 0 / RightArm z < 0 raise arms sideways; Head x < 0 lifts the chin.
// rotY: 0 faces +z (the hills), PI faces -z. With the camera looking to +z, +x is screen-left.
import { DURATION, LINES, WORDS, CAPTIONS } from './timeline.js';
import { ramp, lerp, bump, clamp01, ease, hash, k01, ss, groundY, HOUSES, GOAT, GZ, TY } from './util.js';
import { LIGHT as LT } from './light.js';
CAPTIONS[0].from = 0;                                    // the first word is on screen in the very first frame
export { DURATION, CAPTIONS, LINES }; export const LIGHT = LT; export const BEATS = {};
const PI = Math.PI, L = i => LINES[i].from, E = i => LINES[i].to;
const W = (i, w, n = 0) => { const h = WORDS[i].filter(q => q[0] === w)[n]; if (!h) throw new Error(`no word ${w} in line ${i}`); return h[1] - 0.04; };
export const baseState = t => ({ set: 'town', sky: 'day', lamp: 0, fluff: 0.8, flash: 0, tint: [1, 1, 1], fade: 0 });
const L3 = (a, b, k) => a.map((v, i) => lerp(v, b[i], k)), add = (a, b) => a.map((v, i) => v + b[i]);
const K = (o = {}) => [{ t: 0, ...o }], KK = (...a) => a;
const run = (rate = 14, amp = 0.95) => (t, p) => { const s = Math.sin(t * rate); p.LeftLeg[0] -= s * amp; p.RightLeg[0] += s * amp; p.LeftArm[0] += s * amp; p.RightArm[0] -= s * amp; p.y += Math.abs(Math.cos(t * rate)) * 0.3; p.Torso[0] += 0.16; };
const dash = (rate = 19) => (t, p) => { const s = Math.sin(t * rate); p.LeftLeg[0] -= s * 1.15; p.RightLeg[0] += s * 1.15; p.LeftArm = [1.0, 0, 0.35]; p.RightArm = [1.0, 0, -0.35]; p.y += Math.abs(Math.cos(t * rate)) * 0.25; p.Torso[0] += 0.42; p.Head[0] -= 0.30; };   // arms trailing behind, like in an anime
const shake = (a = 0.05) => (t, p) => { p.RightArm[0] += Math.sin(t * 29) * a; p.LeftArm[0] += Math.sin(t * 27) * a; p.Head[2] += Math.sin(t * 23) * a * 0.4; };
const jump = (rate = 7, h = 0.9) => (t, p, i) => { p.y += Math.abs(Math.sin(t * rate + i)) * h; };
const flail = (t, p, i = 0) => { p.LeftArm[0] += 0.5 * Math.sin(t * 17 + i); p.RightArm[0] += 0.5 * Math.sin(t * 19 + i); p.LeftLeg[0] += 0.4 * Math.sin(t * 13); p.RightLeg[0] -= 0.4 * Math.sin(t * 13); };
const wave = (t, p) => { p.RightArm[2] += -0.35 + 0.38 * Math.sin(t * 11); };
const talk = (t, p) => { p.Head[0] += 0.05 * Math.sin(t * 13); p.RightArm[0] += 0.12 * Math.sin(t * 7); };
const both = (...f) => (t, p, i) => f.forEach(q => q(t, p, i));
const UP = { RightArm: [-2.7, 0, -0.3], LeftArm: [-2.7, 0, 0.3], Head: [-0.25, 0, 0], LeftLeg: [-0.1, 0, 0.12], RightLeg: [0.12, 0, -0.12] };
const SHRUG = { LeftArm: [-0.7, 0, 0.75], RightArm: [-0.7, 0, -0.75], Head: [0, 0, 0.16] }, HIPS = { LeftArm: [-0.2, 0.3, 0.5], RightArm: [-0.2, -0.3, -0.5], LeftLeg: [0, 0, 0.12], RightLeg: [0, 0, -0.12] };
const WAVE = { RightArm: [-2.75, 0, -0.35], Head: [-0.18, 0, 0] }, HOLD = { LeftArm: [-1.25, 0, -0.3], RightArm: [-1.25, 0, 0.3] }, POCKET = { LeftArm: [0.25, 0, 0.10], RightArm: [0.25, 0, -0.10], LeftLeg: [0, 0, 0.08], RightLeg: [0.1, 0, -0.08] };
const SIT = { LeftLeg: [-1.5, 0, 0.1], RightLeg: [-1.5, 0, -0.1] }, POINT = { RightArm: [-1.55, 0, 0.05] }, OPEN = { LeftArm: [-0.5, 0, 1.25], RightArm: [-0.5, 0, -1.25], Head: [-0.2, 0, 0], LeftLeg: [0, 0, 0.12], RightLeg: [0, 0, -0.12] };
const STANCE = { LeftArm: [-1.0, 0, -0.2], RightArm: [0.5, 0, -0.35], Torso: [0.12, -0.3, 0], LeftLeg: [-0.55, 0, 0.1], RightLeg: [0.5, 0, -0.1], y: -0.2 }, PUNCH = { RightArm: [-1.62, 0, 0.1], LeftArm: [0.8, 0, 0.4], Torso: [0.35, 0.45, 0], Head: [-0.15, -0.35, 0], LeftLeg: [-0.7, 0, 0.1], RightLeg: [0.9, 0, -0.1] }, WINDUP = { RightArm: [0.9, 0, -0.4], LeftArm: [-1.2, 0, 0], Torso: [0.05, -0.55, 0], Head: [0, 0.45, 0], LeftLeg: [-0.9, 0, 0.1], RightLeg: [0.6, 0, -0.1] };
const FALL = { LeftArm: [-1.9, 0, 0.6], RightArm: [-1.9, 0, -0.6], LeftLeg: [-0.9, 0, 0.15], RightLeg: [-0.6, 0, -0.15], Torso: [0.35, 0, 0] }, HUG = { LeftArm: [-1.45, 0, -0.45], RightArm: [-1.45, 0, 0.45], Torso: [0.10, 0, 0] };
const P = (pos, rotY = 0, d = {}) => ({ pos, rotY, blink: true, faces: [[0, 'neutral']], keys: K(), ...d });
const mv = ([a, b], from, to, e = 'lin', arc) => ({ pos: a, path: { p: b, from, to, e, arc } }), F = (...a) => ({ faces: a }), one = n => F([0, n]);
const XS = ['xa', 'xb', 'xc', 'xd', 'xe', 'xf', 'xg', 'xh'];
const folk = (spots, f = () => ({}), keys = XS) => { const o = {}; spots.forEach(([x, z, r, y], i) => { if (i < keys.length) o[keys[i]] = P([x, y ?? 0, z], r, { idx: i, ...one('happy'), ...f(i) }); }); return o; };
const S_ = [];
const shot = (from, to, set, sky, p0, l0, p1, l1, fov, def = {}) => { const d = to - from, [f0, f1] = Array.isArray(fov) ? fov : [fov, fov], s = def.S; { const q = Math.hypot(...p0.map((v, i) => v - l0[i])), k = def.pull ?? (q < 15 && !def.camF && def.actors ? 1.17 : 1); if (k !== 1) { p0 = p0.map((v, i) => l0[i] + (v - l0[i]) * k); p1 = p1.map((v, i) => l1[i] + (v - l1[i]) * k); } } if (!(d > 0.2)) throw new Error('short shot at ' + from.toFixed(2) + ' ' + d);
  S_.push({ actors: {}, aperture: 0.00018, minD: 0, camEase: 'lin', ...def, from, to, set, cam: [{ t: 0, pos: p0, look: l0, fov: f0, relLive: def.relLive }, { t: d, pos: p1, look: l1, fov: f1, relLive: def.relLive }], S: (S, t, lt) => { S.set = set; S.sky = sky; s?.(S, t, lt, d); } }); };
const flash = (S, lt, t0, col = '#ffffff', k = 0.3, len = 0.16) => { S.flash = Math.max(S.flash, lt > t0 - 0.05 ? k * bump(lt, t0 - 0.05, t0 + len) : 0); S.flashCol = col; };
const ink = (S, lt, t0, len = 0.085, a = '#12060a', b = '#fff0dc') => { if (lt >= t0 && lt < t0 + len) { S.ink = 1; S.inkA = a; S.inkB = b; } };                         // two frames of pure ink, like a manga panel
const it = (S, ...a) => { (S.items ??= []).push(...a); };
const dust = (p, k, s = 6, n = 34, col = '#e8e0d4', up = 0.6) => ({ p, k, s, n, a: 0.9, col, up });
const WIDE = { aperture: 0, shadowR: 130, shadow: [0, 45], focus: [0, 0, 0] }, MID = { aperture: 0, shadowR: 60, focus: [0, 0, 0] };