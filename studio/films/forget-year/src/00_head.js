// "Once a Year, We FORGET Each Other". Shots are tied to the narration: W(line, 'word', n) is the start of a word.   (story.js is joined from src/*.js by src/up.sh)
// Town: the street runs along z (|x| < 8), stairs from z = 62 to 78, the square (y = 9) with the clock tower at z = 100. Field: hero around z = 0, Midnight at z = 34..60.
// Bone angles [x, y, z]: x < 0 swings a limb forward; LeftArm z > 0 / RightArm z < 0 raise arms sideways; Head x < 0 lifts the chin.
// rotY: 0 faces +z, PI faces -z. With the camera looking to +z, +x is screen-left.
import { DURATION, LINES, WORDS, CAPTIONS as CAPS } from './timeline.js';
import { ramp, lerp, bump, clamp01, ease, hash, k01, ss, gy, fieldY, SQ, TW, WELL } from './util.js';
import { LIGHT as LT } from './light.js';
const PI = Math.PI, TAU = PI * 2, L = i => LINES[i].from, E = i => LINES[i].to;
export const CAPTIONS = CAPS.filter(c => !c.rank); CAPTIONS[0].from = 0;          // the first word is on screen in the very first frame; the names of the ranks are only spoken
export { DURATION, LINES }; export const LIGHT = LT; export const BEATS = {};
const W = (i, w, n = 0) => { const h = WORDS[i].filter(q => q[0] === w)[n]; if (!h) throw new Error(`no word ${w} in line ${i}: ${WORDS[i].map(q => q[0]).join(' ')}`); return h[1] - 0.04; };
export const baseState = t => ({ set: 'town', sky: 'night', flash: 0, tint: [1, 1, 1], fade: 0 });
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
const XS = ['xa', 'xb', 'xc', 'xd', 'xe', 'xf', 'xg', 'xh'];
const S_ = [];
const shot = (from, to, set, sky, p0, l0, p1, l1, fov, def = {}) => { const d = to - from, [f0, f1] = Array.isArray(fov) ? fov : [fov, fov], s = def.S; if (!(d > 0.2)) throw new Error('short shot at ' + from.toFixed(2) + ' ' + d);
  S_.push({ actors: {}, aperture: 0, ...(set === 'kitchen' || set === 'belfry' || set === 'room' ? { indoor: true } : {}), minD: 0, camEase: 'lin', ...def, from, to, set, cam: [{ t: 0, pos: p0, look: l0, fov: f0, relLive: def.relLive }, { t: d, pos: p1, look: l1, fov: f1, relLive: def.relLive }], S: (S, t, lt) => { S.set = set; S.sky = sky; if (set === 'kitchen' || set === 'belfry' || set === 'room') S.petals = null; s?.(S, t, lt, d); } }); };
const flash = (S, lt, t0, col = '#ffffff', k = 0.3, len = 0.16) => { const v = lt > t0 - 0.05 ? k * bump(lt, t0 - 0.05, t0 + len) : 0; if (v > (S.flash || 0)) { S.flash = v; S.flashCol = col; } };
const ink = (S, lt, t0, len = 0.085, a = '#0a0612', b = '#fff0dc') => { if (lt >= t0 && lt < t0 + len) { S.ink = 1; S.inkA = a; S.inkB = b; } };
const it = (S, ...a) => { (S.items ??= []).push(...a); };
const dust = (p, k, s = 6, n = 34, col = '#8aa0a4', up = 0.6) => ({ p, k, s, n, a: 0.9, col, up });
const WIDE = { shadowR: 110, shadow: [0, 30], focus: [0, 6, 0] }, MID = { shadowR: 46, focus: [0, 3, 0] };
const RC_ = { grey: '#dfe6f0', blue: '#4a9cff', purple: '#b45cff', gold: '#ffc430', red: '#ff3a2a' };
const quake = (S, lt, a, b, k = 1) => { S.shake = Math.max(S.shake || 0, k * bump(lt, a, b)); };
const boomAt = (S, lt, t0, p, size, col = '#fff4d8', len = 0.45, o = 0.5) => { (S.booms ??= []).push({ p, k: ramp(lt, t0, t0 + len), size, col, o, L: size * 14 }); };
const puff = (S, lt, t0, p, s = 6, n = 30, len = 1.4, col, up) => { (S.mist ??= []).push(dust(p, ramp(lt, t0, t0 + len), s, n, col, up)); };
const rubble = (S, lt, t0, p, o = {}) => { (S.rocks ??= []).push({ p, k: ramp(lt, t0, t0 + (o.T || 1.6)), n: 60, s: 1.0, spread: 10, up: 16, ...o }); };
const ring = (S, lt, t0, p, size, col, len = 0.6, r = [PI / 2, 0]) => { (S.rings ??= []).push({ p, k: ramp(lt, t0, t0 + len), size, col, rx: r[0], ry: r[1] }); };
const burst = (S, lt, t0, p, col, o = {}) => { (S.bursts ??= []).push({ p, k: ramp(lt, t0, t0 + (o.len || 0.8)), n: 60, col, spread: 7, up: 4, ...o }); };
const lines = (S, k = 0.6, a = 0.4, col = '#ffffff', c = [0.5, 0.42]) => { S.lines = { k, a, col, c }; };

// ---- the scarves: the colour is the rank ----
const C = { w: '#e8ecf4', b: '#3f94ff', p: '#b04cff', g: '#ffc024', mom: '#ff9a3c' }, sc = (c, o = {}) => ({ col: C[c] || c || null, glow: c ? 1 : 0, len: { w: 2.6, b: 5, p: 8, g: 16 }[c] ?? 2.8, ...o }), dark = (o = {}) => ({ col: '#6a6874', glow: 0, len: 2.4, ...o });
const RB = (o = {}) => ({ col: 'rainbow', glow: 1, len: 24, w: 0.9, ...o });
const HS = 0.82, BS = 0.44;
const onBack = { kind: 'brush', bone: 'Torso', o: [0.1, 0.9, -0.72], rot: [0, 0, 0.5], s: 0.9 };
const H = (pos, rotY = PI, d = {}) => P(pos, rotY, { scale: HS, scarf: sc(null), ...(d.item || d.noBrush ? {} : { att: [onBack] }), ...d });
const BY = (pos, rotY = PI, d = {}) => P(pos, rotY, { scale: BS, headS: 1.35, ...one('happy'), scarf: sc('b', { len: 3.4, w: 0.8 }), ...d });
const MOM = (pos, rotY = PI, d = {}) => P(pos, rotY, { scale: 0.97, ...one('happy'), scarf: sc('w'), ...d }), PR = (pos, rotY = PI, d = {}) => P(pos, rotY, { ...one('smug'), scarf: sc('g'), ...d });
const crowdOf = (n, f) => Array.from({ length: n }, (_, i) => f(i)), CC = ['#e8ecf4', '#e8ecf4', '#3f94ff', '#b04cff', '#3f94ff'];
const people = (n, x, z, pose, r = PI, o = {}) => crowdOf(n, i => { const a = hash(i, 3 + (o.seed || 0)), b = hash(i, 7 + (o.seed || 0)); return { pose: typeof pose === 'function' ? pose(i) : pose, p: [lerp(x[0], x[1], a), o.y ?? 0, lerp(z[0], z[1], b)], r: [0, r + 0.5 * (hash(i, 9) - 0.5), 0], c: CC[i % 5], ...o.d }; });
const sides = (z0, z1, dz, pose, r, o = {}) => { const l = []; for (let z = z0, i = 0; z < z1; z += dz, i++) for (const s of [-1, 1]) l.push({ pose: typeof pose === 'function' ? pose(i) : pose, p: [s * (4.6 + 1.6 * hash(i, s + 5)), 0, z + 1.2 * hash(i, 4)], r: [0, r ?? (s > 0 ? -PI / 2 : PI / 2), 0], c: CC[(i * 2 + (s > 0)) % 5], ...o }); return l; };
// ---- Midnight ----
const FACE = PI, mid = (S, o) => { S.mid = { ry: FACE, up: 1, spread: 0.45, open: 1, face: 'angry', aL: [-0.25, 0, 0.35], aR: [-0.25, 0, -0.35], eL: -0.4, eR: -0.4, ...o }; };
const pose = (a, b, k) => { const o = {}; for (const n of new Set([...Object.keys(a), ...Object.keys(b)])) { const x = a[n] ?? b[n], y = b[n] ?? a[n]; o[n] = Array.isArray(x) ? x.map((v, i) => lerp(v, y[i], k)) : typeof x === 'number' ? lerp(x, y, k) : k < 0.5 ? x : y; } return o; };
const ROCK = { cols: ['#9a8a84', '#6e6068', '#b9553a', '#8a6a50'] };
const bells = (S, lt, t0, o = {}) => { S.bellK = bump(lt, t0, t0 + 1.4); (S.rings ??= []).push({ p: o.p || [0, SQ + 50, 100], k: ramp(lt, t0, t0 + (o.len || 1.1)), size: o.size || 46, col: '#ffd070', rx: PI / 2, a: 0.8 }, { p: o.p || [0, SQ + 50, 100], k: ramp(lt, t0 + 0.18, t0 + 0.18 + (o.len || 1.1)), size: (o.size || 46) * 0.8, col: '#fff0c0', rx: PI / 2, a: 0.6 }); };
const FY = (x, z) => fieldY(x, z);
const folk = (spots, f = () => ({}), keys = XS) => { const o = {}; spots.forEach(([x, z, r, y], i) => { if (i < keys.length) o[keys[i]] = P([x, y ?? gy(z), z], r, { idx: i, ...one('happy'), scarf: sc(['w', 'b'][i % 2]), ...f(i) }); }); return o; };
// a thing that points from one place to another (its +y axis)
const aim = (kind, a, b, s = 1, spin = 0) => { const v = b.map((x, i) => x - a[i]), l = Math.hypot(...v) || 1; return { kind, p: a, rot: [Math.acos(v[1] / l), Math.atan2(v[0], v[2]), 0], s }; };
