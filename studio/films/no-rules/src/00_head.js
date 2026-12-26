// "In This Town, Tonight Has NO Rules". Shots are tied to the narration: W(line, 'word', n) is the start of a word.   (story.js is joined from src/*.js by src/up.sh)
// The street climbs to +z; the landing (|z| < 14) lies in front of the hero's house (x = -12) and the furniture shop (x = +12); the clock tower stands at z = 138. gy(z) = the height of the street.
// Bone angles [x, y, z]: x < 0 swings a limb forward; LeftArm z > 0 / RightArm z < 0 raise arms sideways; Head x < 0 lifts the chin.
// rotY: 0 faces +z, PI faces -z. With the camera looking to +z, +x is screen-left.
import { DURATION, LINES, WORDS, CAPTIONS as CAPS } from './timeline.js';
import { ramp, lerp, bump, clamp01, ease, hash, k01, ss, gy, HW, TOWER, SHOP, MAYOR, BOOK, TREE, LOFT } from './util.js';
import { LIGHT as LT } from './light.js';
const PI = Math.PI, TAU = PI * 2, L = i => LINES[i].from, E = i => LINES[i].to;
// the ranks are one big word in their own colour instead of a caption
const RANK = [[4, 'COMMON', '#c8ccd4'], [5, 'RARE', '#4a9cff'], [6, 'EPIC', '#b45cff'], [7, 'LEGENDARY', '#ffc430'], [8, 'MYTHIC', '#ff2a2a'], [30, 'SECRET', 'rainbow'], [39, 'COMMON', '#c8ccd4']];
export const BIG = RANK.map(([i, text, col]) => { const c = CAPS.find(c => c.rank && c.from > L(i) - 0.2 && c.from < E(i)); return { text, col, from: (c?.from ?? L(i)) - 0.02, to: c.to + (i === 39 ? 0.55 : 0.02), y: 0.665, s: i === 30 ? 0.62 : 1, shake: i === 8 }; });
export const CAPTIONS = CAPS.filter(c => !c.rank); CAPTIONS[0].from = 0;          // the first word is on screen in the very first frame
export { DURATION, LINES }; export const LIGHT = LT; export const BEATS = {};
const W = (i, w, n = 0) => { const h = WORDS[i].filter(q => q[0] === w)[n]; if (!h) throw new Error(`no word ${w} in line ${i}: ${WORDS[i].map(q => q[0]).join(' ')}`); return h[1] - 0.04; };
export const baseState = t => ({ set: 'street', sky: 'night', flash: 0, tint: [1, 1, 1], fade: 0 });
const L3 = (a, b, k) => a.map((v, i) => lerp(v, b[i], k)), add = (a, b) => a.map((v, i) => v + b[i]);
const K = (o = {}) => [{ t: 0, ...o }], KK = (...a) => a;
const run = (rate = 14, amp = 0.95) => (t, p) => { const s = Math.sin(t * rate); p.LeftLeg[0] -= s * amp; p.RightLeg[0] += s * amp; p.LeftArm[0] += s * amp; p.RightArm[0] -= s * amp; p.y += Math.abs(Math.cos(t * rate)) * 0.3; p.Torso[0] += 0.16; };
const walkS = (rate = 4.2, amp = 0.5) => (t, p) => { const s = Math.sin(t * rate); p.LeftLeg[0] -= s * amp; p.RightLeg[0] += s * amp; p.LeftArm[0] += s * amp * 0.6; p.RightArm[0] -= s * amp * 0.6; p.y += Math.abs(Math.cos(t * rate)) * 0.10; p.Torso[1] += 0.06 * s; };
const shake = (a = 0.05) => (t, p) => { p.RightArm[0] += Math.sin(t * 29) * a; p.LeftArm[0] += Math.sin(t * 27) * a; p.Head[2] += Math.sin(t * 23) * a * 0.4; };
const jump = (rate = 7, h = 0.9) => (t, p, i) => { p.y += Math.abs(Math.sin(t * rate + i)) * h; };
const flail = (t, p, i = 0) => { p.LeftArm[0] += 0.5 * Math.sin(t * 17 + i); p.RightArm[0] += 0.5 * Math.sin(t * 19 + i); p.LeftLeg[0] += 0.4 * Math.sin(t * 13); p.RightLeg[0] -= 0.4 * Math.sin(t * 13); };
const talk = (t, p) => { p.Head[0] += 0.05 * Math.sin(t * 13); p.RightArm[0] += 0.12 * Math.sin(t * 7); };
const float = (t, p, i = 0) => { p.y += 0.22 * Math.sin(t * 2.2 + i); p.LeftLeg[0] += 0.22 * Math.sin(t * 2.6); p.RightLeg[0] -= 0.22 * Math.sin(t * 2.6); p.rotZ += 0.06 * Math.sin(t * 1.7); };
const both = (...f) => (t, p, i) => f.forEach(q => q(t, p, i));
const UP = { RightArm: [-2.7, 0, -0.3], LeftArm: [-2.7, 0, 0.3], Head: [-0.25, 0, 0], LeftLeg: [-0.1, 0, 0.12], RightLeg: [0.12, 0, -0.12] };
const SHRUG = { LeftArm: [-0.7, 0, 0.75], RightArm: [-0.7, 0, -0.75], Head: [0, 0, 0.16] }, HIPS = { LeftArm: [-0.2, 0.3, 0.5], RightArm: [-0.2, -0.3, -0.5], LeftLeg: [0, 0, 0.12], RightLeg: [0, 0, -0.12] };
const HOLD = { LeftArm: [-1.25, 0, -0.3], RightArm: [-1.25, 0, 0.3] }, OPEN = { LeftArm: [-0.5, 0, 1.25], RightArm: [-0.5, 0, -1.25], Head: [-0.2, 0, 0], LeftLeg: [0, 0, 0.12], RightLeg: [0, 0, -0.12] }, FISTS = { LeftArm: [-0.15, 0, 0.35], RightArm: [-0.15, 0, -0.35], LeftLeg: [-0.1, 0, 0.14], RightLeg: [0.1, 0, -0.14] };
const NEAT = { LeftArm: [0, 0, 0.05], RightArm: [0, 0, -0.05] }, FLY = { Torso: [0.45, 0, 0], Head: [-0.55, 0, 0], LeftArm: [0.9, 0, 0.75], RightArm: [0.9, 0, -0.75], LeftLeg: [0.55, 0, 0.10], RightLeg: [-0.35, 0, -0.1] }, SUPER = { Torso: [0.10, 0, 0], Head: [-0.75, 0, 0], LeftArm: [-2.95, 0, 0.12], RightArm: [0.35, 0, -0.35], LeftLeg: [0.25, 0, 0.05], RightLeg: [0.10, 0, -0.05] };
const SIT = { LeftLeg: [-1.5, 0, 0.1], RightLeg: [-1.5, 0, -0.1] }, FALL = { LeftArm: [-1.9, 0, 0.6], RightArm: [-1.9, 0, -0.6], LeftLeg: [-0.9, 0, 0.15], RightLeg: [-0.6, 0, -0.15], Torso: [0.35, 0, 0] }, COOL = { RightArm: [-0.35, 0, 0.25], LeftArm: [-0.2, 0.3, 0.42], Torso: [-0.08, 0.16, 0.05], Head: [-0.10, -0.18, -0.08], RightLeg: [-0.42, 0, 0.18], LeftLeg: [0.05, 0, 0] };
const P = (pos, rotY = 0, d = {}) => ({ pos, rotY, blink: true, faces: [[0, 'neutral']], keys: K(), ...d });
const mv = ([a, b], from, to, e = 'lin', arc) => ({ pos: a, path: { p: b, from, to, e, arc } }), F = (...a) => ({ faces: a }), one = n => F([0, n]);
const XS = ['xa', 'xb', 'xc', 'xd', 'xe', 'xf', 'xg', 'xh'], MASKS = ['tinA', 'pot', 'fishbowl', 'tinB', 'lampshade', 'tinC'];
const mask = (kind, o = [0, 0.62, 0], r = [0, 0, 0], s = 1) => ({ kind, bone: 'Head', o, rot: r, s });
const folk = (spots, f = () => ({}), masks = true, keys = XS) => { const o = {}; spots.forEach(([x, z, r, y], i) => { if (i < keys.length) o[keys[i]] = P([x, y ?? gy(z), z], r, { idx: i, ...one('happy'), ...(masks && MASKS[i] ? { att: [mask(MASKS[i])] } : {}), ...f(i) }); }); return o; };
const S_ = [];
const shot = (from, to, set, sky, p0, l0, p1, l1, fov, def = {}) => { const d = to - from, [f0, f1] = Array.isArray(fov) ? fov : [fov, fov], s = def.S; if (!(d > 0.2)) throw new Error('short shot at ' + from.toFixed(2) + ' ' + d);
  S_.push({ actors: {}, aperture: 0, minD: 0, camEase: 'lin', ...def, from, to, set, cam: [{ t: 0, pos: p0, look: l0, fov: f0, relLive: def.relLive }, { t: d, pos: p1, look: l1, fov: f1, relLive: def.relLive }], S: (S, t, lt) => { S.set = set; S.sky = sky; s?.(S, t, lt, d); } }); };
const flash = (S, lt, t0, col = '#ffffff', k = 0.3, len = 0.16) => { const v = lt > t0 - 0.05 ? k * bump(lt, t0 - 0.05, t0 + len) : 0; if (v > (S.flash || 0)) { S.flash = v; S.flashCol = col; } };
const ink = (S, lt, t0, len = 0.085, a = '#0a0612', b = '#fff0dc') => { if (lt >= t0 && lt < t0 + len) { S.ink = 1; S.inkA = a; S.inkB = b; } };
const it = (S, ...a) => { (S.items ??= []).push(...a); };
const dust = (p, k, s = 6, n = 34, col = '#8aa0a4', up = 0.6) => ({ p, k, s, n, a: 0.9, col, up });
const WIDE = { shadowR: 110, shadow: [0, 30], focus: [0, 6, 0] }, MID = { shadowR: 46, focus: [0, 3, 0] };
const RC = { grey: '#dfe6f0', blue: '#4a9cff', purple: '#b45cff', gold: '#ffc430', red: '#ff3a2a' };
const quake = (S, lt, a, b, k = 1) => { S.shake = Math.max(S.shake || 0, k * bump(lt, a, b)); };
const boomAt = (S, lt, t0, p, size, col = '#fff4d8', len = 0.45, o = 0.5) => { (S.booms ??= []).push({ p, k: ramp(lt, t0, t0 + len), size, col, o, L: size * 14 }); };
const puff = (S, lt, t0, p, s = 6, n = 30, len = 1.4, col, up) => { (S.mist ??= []).push(dust(p, ramp(lt, t0, t0 + len), s, n, col, up)); };
const rubble = (S, lt, t0, p, o = {}) => { (S.rocks ??= []).push({ p, k: ramp(lt, t0, t0 + (o.T || 1.6)), n: 60, s: 1.0, spread: 10, up: 16, ...o }); };
const ring = (S, lt, t0, p, size, col, len = 0.6, r = [PI / 2, 0]) => { (S.rings ??= []).push({ p, k: ramp(lt, t0, t0 + len), size, col, rx: r[0], ry: r[1] }); };
const burst = (S, lt, t0, p, col, o = {}) => { (S.bursts ??= []).push({ p, k: ramp(lt, t0, t0 + (o.len || 0.8)), n: 60, col, spread: 7, up: 4, ...o }); };
const lines = (S, k = 0.6, a = 0.4, col = '#ffffff', c = [0.5, 0.42]) => { S.lines = { k, a, col, c }; };
const red = (S, k = 1, z = 0) => { S.siren = k; S.shut = 1; S.sirenZ = z; };
const crowdRow = (n, x0, dx, z, pose, r = PI) => Array.from({ length: n }, (_, i) => ({ pose: typeof pose === 'function' ? pose(i) : pose, p: [x0 + i * dx, gy(z + 0.7 * (i % 2)) + (Math.abs(x0 + i * dx) > 8.6 ? 0.32 : 0), z + 0.7 * (i % 2)], r: [0, r + 0.2 * Math.sin(i * 2.4), 0] }));
const crowdSides = (z0, z1, dz, pose) => { const o = []; for (let z = z0, i = 0; z < z1; z += dz, i++) for (const s of [-1, 1]) o.push({ pose: typeof pose === 'function' ? pose(i) : pose, p: [s * (10.2 + 0.7 * (i % 2)), gy(z) + 0.32, z], r: [0, s > 0 ? -PI / 2 : PI / 2, 0] }); return o; };
// the Taker always wears his brass hands; tw = [right, left] twist of the wrists
const TK = (pos, rotY, d = {}, tw = [0, 0]) => { const { att = [], ...o } = d; return P(pos, rotY, { ...one('taker'), blink: false, scale: 1.75, ...o, att: [{ kind: 'handR', bone: 'RightArm', o: [0, -1.68, 0], rot: [0, tw[0], 0] }, { kind: 'handL', bone: 'LeftArm', o: [0, -1.68, 0], rot: [0, tw[1], 0] }, ...att] }); };
const REACH = { RightArm: [-1.55, 0, 0.05], LeftArm: [0.1, 0, 0.22], Torso: [0.22, 0.15, 0], Head: [0.05, -0.15, 0] }, LOOM = { LeftArm: [-0.25, 0, 0.42], RightArm: [-0.25, 0, -0.42], Torso: [0.16, 0, 0], Head: [0.10, 0, 0] };
const G = 12, GZ = 78;                                                                                 // how big the giant is, and where he stands
const GI = (o = {}, tw) => TK([0, -10, GZ], PI, { scale: G, ...o }, tw);
const CR = [[0, 84, 17], [0, 72, 14]];                                                                     // the houses he stands in
const GSET = (S, k = 1) => { S.crush = CR; S.tower = undefined; };
const BR = [{ kind: 'toothbrush', bone: 'RightArm', o: [0, -1.72, 0.45], rot: [0.5, 0, 0], s: 1.1 }];
const book = (S, r = 0) => it(S, { kind: 'book', p: [BOOK[0] + 0.1, 3.85, BOOK[2] - 0.1], rot: [-0.42, PI + 0.5 - PI, 0], s: 0.86 });
const HS = 0.82, TS = 0.60, DOOR = -3.9;                                                                 // hero, Tess; z of the hero's front door in the street
const H = (pos, rotY = PI, d = {}) => P(pos, rotY, { scale: HS, ...d }), T_ = (pos, rotY = PI, d = {}) => P(pos, rotY, { scale: TS, ...one('happy'), ...d });
const DR = { d: 0 }, BEND = { Torso: [0.95, 0, 0], Head: [-0.35, 0, 0], RightArm: [-1.55, 0, 0.1], LeftArm: [-0.5, 0, 0.7] };
const turn = (S, lt, t0, thing, key, col = '#e8f0ff', size = 6) => { if (lt < t0) { if (thing) it(S, thing); } else it(S, key); boomAt(S, lt, t0, key.p, size, col, 0.4, 0.5); burst(S, lt, t0, key.p, col, { n: 60, spread: size * 0.6, len: 0.6 }); };      // a thing becomes a key
const flap = (p, t) => ({ kind: 'pigeon', p, rot: [0, t, 0.10 * Math.sin(t * 3)] });
const chase = (S, t, zs) => { S.crowd = [...(S.crowd || []), ...zs]; };
const tkKey = (a = 1) => ({ kind: 'keyT', bone: 'Torso', o: [0.42, 1.15, 1.02], rot: [0, 0, 0.05], s: 0.42 * a });
const RAINBOW = ['#ff5a5a', '#ffc43a', '#5aff8a', '#4ac0ff', '#c07aff'], rb = t => RAINBOW[Math.floor(t * 6) % 5];
