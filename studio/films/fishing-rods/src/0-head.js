// "In This Town, You Can Fish for ANYTHING". Joined from src/*.js by src/up.sh. Shots are tied to the narration: W(line, 'word', n) is the start of a word.
// The quay (y 3.5) is at z = -62, the pier runs along x = 0 out to z = 42, the sea bed is at y = -16. rotY: 0 faces +z (the sea), PI faces -z (the town).
// Bone angles [x, y, z]: x < 0 swings a limb forward; LeftArm z > 0 / RightArm z < 0 raise arms sideways; Head x < 0 lifts the chin. With the camera looking to +z, +x is screen-left.
import { DURATION, LINES, WORDS, CAPTIONS as CAPS } from './timeline.js';
import { ramp, lerp, bump, clamp01, ease, hash, k01, ss, QY, BED, PIER, DECK, BAKERY, HALL, BELL, BENCH } from './util.js';
import { LIGHT as LT } from './light.js';
const PI = Math.PI, L = i => LINES[i].from, E = i => LINES[i].to;
// the ranks are one big word in their own colour instead of a caption
const COL = { COMMON: '#c8d4dc', RARE: '#4a9cff', EPIC: '#b45cff', LEGENDARY: '#ffc430', MYTHIC: '#ff3a34', SECRET: 'rainbow' };
export const BIG = CAPS.filter(c => c.rank).map(c => { const text = c.text.toUpperCase(); return { text, col: COL[text], from: c.from - 0.02, to: Math.max(c.to, c.from + 0.45) + (text === 'SECRET' ? 0.4 : 0.02), y: 0.665, s: text === 'SECRET' ? 0.95 : 1, shake: text === 'MYTHIC' }; });
export const CAPTIONS = CAPS.filter(c => !c.rank); CAPTIONS[0].from = 0;          // the first word is on screen in the very first frame
export { DURATION, LINES }; export const LIGHT = LT; export const BEATS = {};
const W = (i, w, n = 0) => { const h = WORDS[i].filter(q => q[0] === w)[n]; if (!h) throw new Error(`no word ${w} in line ${i}: ${WORDS[i].map(q => q[0]).join(' ')}`); return h[1] - 0.04; };
export const baseState = t => ({ set: 'town', sky: 'day', flash: 0, tint: [1, 1, 1], fade: 0, seeds: { n: 70 } });
const L3 = (a, b, k) => a.map((v, i) => lerp(v, b[i], k)), add = (a, b) => a.map((v, i) => v + b[i]);
const K = (o = {}) => [{ t: 0, ...o }], KK = (...a) => a;
const both = (...f) => (t, p, i) => f.forEach(q => q(t, p, i));
const jump = (rate = 7, h = 0.9) => (t, p, i) => { p.y += Math.abs(Math.sin(t * rate + i)) * h; };
const flail = (t, p, i = 0) => { p.LeftArm[0] += 0.5 * Math.sin(t * 17 + i); p.RightArm[0] += 0.5 * Math.sin(t * 19 + i); p.LeftLeg[0] += 0.4 * Math.sin(t * 13); p.RightLeg[0] -= 0.4 * Math.sin(t * 13); };
const talk = (t, p) => { p.Head[0] += 0.05 * Math.sin(t * 13); p.Torso[1] += 0.03 * Math.sin(t * 6); };
const strain = (t, p, i = 0) => { p.Torso[0] += 0.05 * Math.sin(t * 9 + i); p.y += 0.06 * Math.sin(t * 9 + i); p.Head[2] += 0.03 * Math.sin(t * 31); };
const dash = (rate = 19) => (t, p) => { const s = Math.sin(t * rate); p.LeftLeg[0] -= s * 1.15; p.RightLeg[0] += s * 1.15; p.LeftArm = [1.0, 0, 0.35]; p.RightArm = [1.0, 0, -0.35]; p.y += Math.abs(Math.cos(t * rate)) * 0.25; p.Torso[0] += 0.42; p.Head[0] -= 0.30; };
// how the king waves, always: left, right, left
const wave = (t, p) => { p.RightArm = [-2.75, 0, -0.20 + 0.42 * Math.sin(t * 6.2)]; p.Head[2] += 0.07 * Math.sin(t * 6.2); p.Torso[2] += 0.05 * Math.sin(t * 6.2 + 0.6); };
const UP = { RightArm: [-2.7, 0, -0.3], LeftArm: [-2.7, 0, 0.3], Head: [-0.25, 0, 0], LeftLeg: [-0.1, 0, 0.12], RightLeg: [0.12, 0, -0.12] };
const SHRUG = { LeftArm: [-0.7, 0, 0.75], RightArm: [-0.7, 0, -0.75], Head: [0, 0, 0.16] }, HIPS = { LeftArm: [-0.2, 0.3, 0.5], RightArm: [-0.2, -0.3, -0.5], LeftLeg: [0, 0, 0.12], RightLeg: [0, 0, -0.12] };
const HOLD = { LeftArm: [-1.25, 0, -0.3], RightArm: [-1.25, 0, 0.3] }, FISTS = { LeftArm: [-0.15, 0, 0.35], RightArm: [-0.15, 0, -0.35], LeftLeg: [-0.1, 0, 0.14], RightLeg: [0.1, 0, -0.14] };
const OPEN = { LeftArm: [-0.5, 0, 1.25], RightArm: [-0.5, 0, -1.25], Head: [-0.2, 0, 0], LeftLeg: [0, 0, 0.12], RightLeg: [0, 0, -0.12] };
const FALL = { LeftArm: [-1.9, 0, 0.6], RightArm: [-1.9, 0, -0.6], LeftLeg: [-0.9, 0, 0.15], RightLeg: [-0.6, 0, -0.15], Torso: [0.35, 0, 0] };
const SIT = { LeftLeg: [-1.5, 0, 0.1], RightLeg: [-1.5, 0, -0.1] }, DANGLE = { LeftLeg: [0.12, 0, 0.06], RightLeg: [-0.10, 0, -0.06], LeftArm: [0.1, 0, 0.18] };
const ROD = { RightArm: [-1.15, 0, 0.05], LeftArm: [-0.95, 0, -0.42], LeftLeg: [-0.18, 0, 0.1], RightLeg: [0.18, 0, -0.1] };                                   // the rod in both hands
const RBACK = { RightArm: [-2.75, 0, -0.10], LeftArm: [-2.1, 0, -0.30], Torso: [-0.22, 0.25, 0], Head: [-0.1, -0.2, 0], LeftLeg: [-0.55, 0, 0.1], RightLeg: [0.45, 0, -0.1] };
const RFWD = { RightArm: [-0.70, 0, 0.05], LeftArm: [-0.65, 0, -0.35], Torso: [0.32, -0.1, 0], Head: [-0.25, 0, 0], LeftLeg: [-0.7, 0, 0.1], RightLeg: [0.6, 0, -0.1], y: -0.25 };
const RPULL = { RightArm: [-1.75, 0, 0.05], LeftArm: [-1.5, 0, -0.38], Torso: [-0.40, 0, 0], Head: [0.05, 0, 0], LeftLeg: [-0.75, 0, 0.12], RightLeg: [0.30, 0, -0.12], y: -0.2 };
const castK = (t0 = 0.12, end = ROD) => KK({ t: 0, ...RBACK }, { t: t0, ...RBACK, Torso: [-0.3, 0.35, 0] }, { t: t0 + 0.15, ...RFWD }, { t: t0 + 0.40, ...RFWD }, { t: t0 + 0.7, ...end });
const PRINCE = { RightArm: [-1.75, 0, -0.18], LeftArm: [-0.15, 0.35, 0.55], Head: [-0.08, 0.35, 0.08], LeftLeg: [0, 0, 0.14], RightLeg: [0, 0, -0.10] };                // one hand on the rod, not even looking
const BROLLY = { RightArm: [-1.70, 0, 0.10], LeftArm: [-1.45, 0, -0.35], Head: [-0.12, 0, 0], y: 0.35 };
const P = (pos, rotY = 0, d = {}) => ({ pos, rotY, blink: true, faces: [[0, 'neutral']], keys: K(), ...d });
const F = (...a) => ({ faces: a }), one = n => F([0, n]);
const mv = (a, b, from, to, e = 'lin', arc) => ({ pos: a, path: { p: b, from, to, e, arc } });
const XM = ['xa', 'xb', 'xc', 'xd'], XW = ['xe', 'xf', 'xg', 'xh', 'xi'], XALL = [...XM, ...XW];
const folk = (spots, f = () => ({}), keys = XALL) => { const o = {}; spots.forEach(([x, z, r, y], i) => { if (i < keys.length) o[keys[i]] = P([x, y ?? QY, z], r, { idx: i, ...one('happy'), ...f(i) }); }); return o; };
const S_ = [];
const shot = (from, to, sky, p0, l0, p1, l1, fov, def = {}) => { const d = to - from, [f0, f1] = Array.isArray(fov) ? fov : [fov, fov], s = def.S; if (!(d > 0.2)) throw new Error('short shot at ' + from.toFixed(2) + ' ' + d);
  S_.push({ actors: {}, aperture: 0, minD: 0, camEase: 'lin', ...def, from, to, set: 'town', cam: [{ t: 0, pos: p0, look: l0, fov: f0 }, { t: d, pos: p1, look: l1, fov: f1 }], S: (S, t, lt) => { S.sky = sky; s?.(S, t, lt, d); } }); };
// the camera round a point: [angle, distance, height, height it looks at]; angle 0 = seen from +z, PI = seen from the town
const clearBoats = (S, x, z, r) => { S.boats = (i, q) => Math.hypot(q.p[0] - x, q.p[2] - z) < r ? null : q; };                        // no moored boat between the camera and the scene
const orb = (from, to, sky, p, a, b, fov, def) => { const c = ([q, d, h]) => [p[0] + Math.sin(q) * d, p[1] + h, p[2] + Math.cos(q) * d], l = ([, , , h, x = 0]) => [p[0] + x, p[1] + h, p[2]]; shot(from, to, sky, c(a), l(a), c(b), l(b), fov, def); };
const flash = (S, lt, t0, col = '#ffffff', k = 0.3, len = 0.16) => { const v = lt > t0 - 0.05 ? k * bump(lt, t0 - 0.05, t0 + len) : 0; if (v > (S.flash || 0)) { S.flash = v; S.flashCol = col; } };
const ink = (S, lt, t0, len = 0.085, a = '#04101a', b = '#e8fff8') => { if (lt >= t0 && lt < t0 + len) { S.ink = 1; S.inkA = a; S.inkB = b; } };
const push = (S, k, ...a) => { (S[k] ??= []).push(...a); }, it = (S, ...a) => push(S, 'items', ...a), fl = (S, ...a) => push(S, 'fl', ...a);
const quake = (S, lt, a, b, k = 1) => { S.shake = Math.max(S.shake || 0, k * bump(lt, a, b)); };
const boomAt = (S, lt, t0, p, size, col = '#fff4d8', len = 0.45, o = 0.5) => push(S, 'booms', { p, k: ramp(lt, t0, t0 + len), size, col, o, L: size * 14 });
const puff = (S, lt, t0, p, s = 6, n = 30, len = 1.4, col = '#e8f6f6', up = 0.6) => push(S, 'mist', { p, k: ramp(lt, t0, t0 + len), s, n, a: 0.9, col, up });
const spray = (S, lt, t0, p, o = {}) => { const T = o.T || 1.2; push(S, 'splash', { p, k: ramp(lt, t0, t0 + T), T, n: 70, s: 0.3, spread: 7, up: 16, ...o }); puff(S, lt, t0, p, o.m || 5, 26, 0.9, '#e4f8fa', 1.0); };
const spark = (S, lt, t0, p, col = '#ffd24a', o = {}) => push(S, 'bursts', { p, k: ramp(lt, t0, t0 + (o.T || 0.7)), n: 60, col, spread: 5, up: 4, grav: 5, ...o });
const RC = { rod1: '#dfe6ea', rod2: '#7accff', rod3: '#c07aff', rod4: '#ffcf5a', rod5: '#ff4a3a' };
const line = (S, rod, to, o = {}) => fl(S, { rod, to, col: RC[rod], glow: rod !== 'rod1', r: 0.045, sag: 0.4, ...o });
const bend = (S, rod, b, g) => { (S.bend ??= {})[rod] = b; if (g !== undefined) (S.rodGlow ??= {})[rod] = g; };
const reel = (S, rod, a) => { (S.reel ??= {})[rod] = a; };
const R4 = 'rod4';
// a seagull that flies from a to b and drops something at t0; it lands at q (a point, or a place on somebody) after `fall` seconds
const bomber = (S, lt, a, b, T, t0, q, from, o = {}) => { const k = lt / T, p = L3(a, b, k); push(S, 'gulls', { p, ry: Math.atan2(b[0] - a[0], b[2] - a[2]), s: o.gs || 1, v: 9 }); const f = 0.32, u = (lt - t0) / f; if (u > 0 && u < 1 && from) { const s = L3(a, b, t0 / T); push(S, 'splat', { p: [lerp(s[0], from[0], u), lerp(s[1] - 0.6, from[1], u * u), lerp(s[2], from[2], u)], k: 0.5, s: 0.22 * (o.s || 1), r: [0, t0, 0] }); } push(S, 'splat', { ...q, k: ramp(lt, t0 + f, t0 + f + 0.14) }); return u >= 1; };
const birds = (S, t, c, R, n, o = {}) => { for (let i = 0; i < n; i++) { const a = t * (0.5 + 0.2 * hash(i, 3)) + i * 2.4, r = R * (0.6 + 0.6 * hash(i, 1)); push(S, 'gulls', { p: [c[0] + Math.cos(a) * r, c[1] + 4 * hash(i, 2), c[2] + Math.sin(a) * r], ry: -a, rz: 0.25, s: o.s || 1, v: 5 + i % 3, flap: 0.35 }); } };
// people on the quay: n of them, in rows, away from the bench and the bell
const QUAY = (() => { const o = []; for (let i = 0; i < 400 && o.length < 150; i++) { const x = (hash(i, 1) - 0.5) * 96, zE = Math.abs(x) < 18 ? -62 : -62 + (Math.abs(x) - 18) ** 2 * 0.0055, z = zE - 2 - 11 * hash(i, 2); if (Math.hypot(x - BELL[0], z - BELL[2]) < 5 || Math.hypot(x - BENCH[0], z - BENCH[2]) < 5.5 || o.some(q => Math.hypot(q[0] - x, q[2] - z) < 2.5) || (Math.abs(x + 34) < 13 && z < -76) || (x > 26 && x < 47 && z < -73)) continue; o.push([x, QY, z]); } return o; })();
const quay = (S, poses, o = {}) => { const ps = [].concat(poses); QUAY.forEach((p, i) => { if (i >= (o.n || 90) || (o.skip && o.skip(p)) ) return; const pose = ps[i % ps.length], hop = o.hop ? Math.abs(Math.sin(S.t * o.hop + i)) * 0.9 : 0, ry = o.at ? Math.atan2(o.at[0] - p[0], o.at[2] - p[2]) : 0; push(S, 'crowd', { pose, p: [p[0], p[1] + hop, p[2]], r: [0, ry + 0.3 * (hash(i, 9) - 0.5), 0] }); }); };
const WIDE = { shadowR: 95, shadow: [0, -20], focus: [0, 0, 0] }, MID = { shadowR: 45 };
const COLK = '#4ad0ff';                                                                               // the king's line
