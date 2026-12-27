// "My Village Is a Battle ARENA". Joined from src/*.js by src/up.sh. Shots are tied to the narration: W(line, 'word', n) is the start of a word.
// The sand is y = 0. North = +z: the Emperor's throne (feet on the footstool at z = 146); south = -z: Grandma's chair next to golden Otto (z = -104). rotY: 0 faces +z, PI faces -z.
// Bone angles [x, y, z]: x < 0 swings a limb forward; LeftArm z > 0 / RightArm z < 0 raise arms sideways; Head x < 0 lifts the chin. With the camera looking to +z, +x is screen-left.
import { DURATION, LINES, WORDS, CAPTIONS as CAPS } from './timeline.js';
import { ramp, lerp, bump, clamp01, ease, hash, k01, ss, fbm, WALL, RING, WH, GAP, EMP, ES, STOOL, PLINTH, BAKERY, GONG, CHAIR, OTTO, MURAL, HOUSES, TOWERS, tierAt } from './util.js';
import { GPOSE, mixG, tweakG } from './poses.js';
import { LIGHT as LT } from './light.js';
const PI = Math.PI, L = i => LINES[i].from, E = i => LINES[i].to;
export const BIG = [];                                                                              // the ranks are never written, only the narrator says them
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
const UP = { RightArm: [-2.7, 0, -0.3], LeftArm: [-2.7, 0, 0.3], Head: [-0.25, 0, 0], LeftLeg: [-0.1, 0, 0.12], RightLeg: [0.12, 0, -0.12] };
const SHRUG = { LeftArm: [-0.7, 0, 0.75], RightArm: [-0.7, 0, -0.75], Head: [0, 0, 0.16] }, HIPS = { LeftArm: [-0.2, 0.3, 0.5], RightArm: [-0.2, -0.3, -0.5], LeftLeg: [0, 0, 0.12], RightLeg: [0, 0, -0.12] };
const HOLD = { LeftArm: [-1.25, 0, -0.3], RightArm: [-1.25, 0, 0.3] }, FISTS = { LeftArm: [-0.15, 0, 0.35], RightArm: [-0.15, 0, -0.35], LeftLeg: [-0.1, 0, 0.14], RightLeg: [0.1, 0, -0.14] };
const OPEN = { LeftArm: [-0.5, 0, 1.25], RightArm: [-0.5, 0, -1.25], Head: [-0.2, 0, 0], LeftLeg: [0, 0, 0.12], RightLeg: [0, 0, -0.12] };
const FALL = { LeftArm: [-1.9, 0, 0.6], RightArm: [-1.9, 0, -0.6], LeftLeg: [-0.9, 0, 0.15], RightLeg: [-0.6, 0, -0.15], Torso: [0.35, 0, 0] };
const SIT = { LeftLeg: [-1.5, 0, 0.1], RightLeg: [-1.5, 0, -0.1] }, FLOOR = { ...SIT, y: -1.55, LeftArm: [-0.35, 0, 0.12], RightArm: [-0.35, 0, -0.12] };
const P = (pos, rotY = 0, d = {}) => ({ pos, rotY, blink: true, faces: [[0, 'neutral']], keys: K(), ...d });
const F = (...a) => ({ faces: a }), one = n => F([0, n]);
const mv = (a, b, from, to, e = 'lin', arc) => ({ pos: a, path: { p: b, from, to, e, arc } });
const S_ = [];
const shot = (from, to, sky, p0, l0, p1, l1, fov, def = {}) => { const d = to - from, [f0, f1] = Array.isArray(fov) ? fov : [fov, fov], s = def.S; if (!(d > 0.2)) throw new Error('short shot at ' + from.toFixed(2) + ' ' + d);
  S_.push({ actors: {}, aperture: 0, minD: 0, camEase: 'lin', ...def, from, to, set: 'town', cam: [{ t: 0, pos: p0, look: l0, fov: f0 }, { t: d, pos: p1, look: l1, fov: f1 }], S: (S, t, lt) => { S.sky = sky; s?.(S, t, lt, d); } }); };
// the camera round a point: [angle, distance, height, height it looks at]; angle 0 = seen from +z, PI = seen from the town
const orb = (from, to, sky, p, a, b, fov, def) => { const c = ([q, d, h]) => [p[0] + Math.sin(q) * d, p[1] + h, p[2] + Math.cos(q) * d], l = ([, , , h, x = 0]) => [p[0] + x, p[1] + h, p[2]]; shot(from, to, sky, c(a), l(a), c(b), l(b), fov, def); };
const flash = (S, lt, t0, col = '#ffffff', k = 0.3, len = 0.16) => { const v = lt > t0 - 0.05 ? k * bump(lt, t0 - 0.05, t0 + len) : 0; if (v > (S.flash || 0)) { S.flash = v; S.flashCol = col; } };
const ink = (S, lt, t0, len = 0.085, a = '#04101a', b = '#e8fff8') => { if (lt >= t0 && lt < t0 + len) { S.ink = 1; S.inkA = a; S.inkB = b; } };
const push = (S, k, ...a) => { (S[k] ??= []).push(...a); }, it = (S, ...a) => push(S, 'items', ...a), fl = (S, ...a) => push(S, 'fl', ...a);
const quake = (S, lt, a, b, k = 1) => { S.shake = Math.max(S.shake || 0, k * bump(lt, a, b)); };
const boomAt = (S, lt, t0, p, size, col = '#fff4d8', len = 0.45, o = 0.5) => push(S, 'booms', { p, k: ramp(lt, t0, t0 + len), size, col, o, L: size * 14 });
const puff = (S, lt, t0, p, s = 6, n = 30, len = 1.4, col = '#e8f6f6', up = 0.6) => push(S, 'mist', { p, k: ramp(lt, t0, t0 + len), s, n, a: 0.9, col, up });
const spark = (S, lt, t0, p, col = '#ffd24a', o = {}) => push(S, 'bursts', { p, k: ramp(lt, t0, t0 + (o.T || 0.7)), n: 60, col, spread: 5, up: 4, grav: 5, ...o });

const KIDS = ['xh', 'xi', 'xj', 'xk', 'xl', 'xm'], MEN = ['xa', 'xb', 'xc', 'xd'], WOM = ['xe', 'xf', 'xg'], ADULT = [...MEN, ...WOM], KS = 0.86;                    // KS = the size of a child
// villagers on given spots [x, z, rotY, y]
const folk = (spots, f = () => ({}), keys = ADULT) => { const o = {}; spots.forEach(([x, z, r, y], i) => { if (i < keys.length) o[keys[i]] = P([x, y ?? 0, z], r, { idx: i, scale: KIDS.includes(keys[i]) ? KS : 1, ...one('happy'), ...f(i) }); }); return o; };
const small = (S, poses, spots, o = {}) => { const ps = [].concat(poses); spots.forEach(([x, z, r = 0, y = 0], i) => { const hop = o.hop ? Math.abs(Math.sin(S.t * o.hop + i)) * 0.8 : 0, ry = o.at ? Math.atan2(o.at[0] - x, o.at[1] - z) : r; push(S, 'crowd', { pose: ps[i % ps.length], p: [x, y + hop, z], r: [0, ry + 0.3 * (hash(i, 9) - 0.5), 0], s: o.s || 0.92, c: i + (o.c || 0) }); }); };
const emp = (S, pose, o = {}) => { S.emp = { pose, ...o }; };
// the seats: everybody sits; a few cheer
const seated = S => { S.tiers = (i, q) => ({ st: 0, y: 0 }); };
const lively = (S, k = 0.25, hop = 7) => { S.tiers = (i, q) => { const on = hash(i, 11) < k; return { st: 0, y: on ? 0.5 * Math.abs(Math.sin(S.t * hop + i)) : 0 }; }; };
const allup = (S, hop = 6, h = 0.6) => { S.tiers = i => ({ st: 1, y: h * Math.abs(Math.sin(S.t * hop + i * 1.7)) }); };
const WIDE = { shadowR: 130, shadow: [0, 0], focus: [0, 0, 0] }, MID = { shadowR: 45 };
// the ring of winners south of the village: place n (0 = Otto, + = towards -x)
const plinth = n => { const a = PI + n * PI * 2 / 96; return [Math.sin(a) * RING, PLINTH, Math.cos(a) * RING]; }, plR = n => n * PI * 2 / 96;
const GH = { LeftArm: [-0.2, 0.3, 0.55], RightArm: [-2.8, 0, -0.15], Head: [-0.15, 0, 0], LeftLeg: [-0.15, 0, 0.14], RightLeg: [0.12, 0, -0.14] };       // a winner's pose, one fist up
const OTTOP = { RightArm: [-0.12, 0, 0.02], LeftArm: [-0.12, 0, -0.02], Head: [-0.06, 0, 0] };
const gold = (n, keys, face, d = {}) => P(plinth(n), plR(n), { keys: K(keys), blink: false, breathAmp: 0, scale: KS, goldH: 9, ...one(face), ...d });
const OTTOG = d => ({ otto: gold(0, OTTOP, 'stare', { scale: 0.9, ...d }) });
const ringG = () => ({ ...OTTOG(), zap: gold(2, GH, 'cocky'), wyn: gold(3, UP, 'happy'), xh: gold(-3, HIPS, 'proud'), xj: gold(-2, UP, 'cheer'), xk: gold(4, GH, 'happy') });
const scarfs = S => it(S, { kind: 'scarves', p: [0, 3.36, -RING], s: [1.30, 1.28, 1.25], rot: [0, 0.1, 0] });
// Grandma in her rocking chair with the wool basket; GSP = where the chair stands
const GSP = [6.2, 0, -97.5], BSK = [9.3, 0, -96.6], rock = (t, a = 0.06) => a * Math.sin(t * 2.2), GSIT = { ...SIT, y: 1.02, z: -0.10, LeftArm: [-1.02, 0, -0.34], RightArm: [-1.02, 0, 0.34], Head: [0.14, 0, 0] };
const knit = (t, p) => { p.LeftArm[0] += 0.10 * Math.sin(t * 9); p.RightArm[0] -= 0.10 * Math.sin(t * 9); p.LeftArm[2] += 0.05 * Math.cos(t * 9); p.Head[2] += 0.02 * Math.sin(t * 2); };
const gran = (face = 'happy', d = {}, a = 0.06) => P(d.pos || GSP, d.ry ?? 0, { scale: 0.8, keys: K(GSIT), tilt: lt => [rock(lt, a), 0], extra: knit, att: [{ kind: 'scarf', bone: 'Torso', o: [0, 1.35, 1.75], rot: [-0.25, 0, 0], s: 0.9 }], ...one(face), ...d });
const chairS = (S, lt, pos = GSP, ry = 0, a = 0.06) => it(S, { kind: 'chair', p: pos, rot: [rock(lt, a), ry, 0], s: 0.95 });
const nook = (S, lt, a) => { chairS(S, lt, GSP, 0, a); it(S, { kind: 'basket', p: BSK, s: 1 }); scarfs(S); };
const kidsAt = (n, f) => Array.from({ length: n }, (_, i) => f(i));
const lean = (S, o = {}) => emp(S, GPOSE.lean, { curl: 1, thumb: 0, ...o }), sitting = (S, o = {}) => emp(S, GPOSE.sit, o);
const STBOX = (S, p) => it(S, { kind: 'crate', p, rot: [0, 0.2, 0] });
