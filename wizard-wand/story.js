// "The Wand Nobody Wanted". Shots are tied to narration lines (LINES) and story beats (BEATS) from timeline.js.
// Sets (util.js): 'hall' the Great Hall at the origin (stage at -z, the circle at SPOT), 'city' the floating city at x 3000,
// 'arena' the duel arena at x -3000, 'lib' the Forbidden Library at x 6000, 'cave' the crystal caves at x 9000.
// Bone angles [x, y, z]: x < 0 swings a limb forward; LeftArm z > 0 / RightArm z < 0 raise arms sideways; Head x < 0 lifts the chin.
// rotY: 0 faces +z, PI faces -z. Times in keys/faces/paths/cams are seconds from the shot start.
import { DURATION, LINES, BEATS, CAPTIONS } from './timeline.js';
import { ease, ramp, lerp, clamp01, bump, HALL, SPOT, BOX, CITY, TOWER, ARENA, LIB, CAVE } from './util.js';
export { DURATION, CAPTIONS, BEATS, LINES };

const L = i => LINES[i].from, E = i => LINES[i].to, B = k => BEATS[k];
const PI = Math.PI;
const AX = ARENA.x, LX = LIB.x, VX = CAVE.x, CX = CITY.x;

// ---------------- camera helpers ----------------
const oc = (tg, yaw, pitch, d) => [tg[0] + Math.sin(yaw) * Math.cos(pitch) * d, tg[1] + Math.sin(pitch) * d, tg[2] + Math.cos(yaw) * Math.cos(pitch) * d];
const cam = (dur, a, b, fa = 40, fb = fa) => [{ t: 0, pos: a[0], look: a[1], fov: fa }, { t: dur, pos: b[0], look: b[1], fov: fb }];
const orb = (dur, tg, y0, y1, p0, p1, d0, d1, fa = 40, fb = fa, tg2 = tg) => cam(dur, [oc(tg, y0, p0, d0), tg], [oc(tg2, y1, p1, d1), tg2], fa, fb);
const add3 = (a, b) => [a[0] + b[0], a[1] + b[1], a[2] + b[2]];
const yawTo = (from, to) => Math.atan2(to[0] - from[0], to[2] - from[2]);

// ---------------- poses ----------------
const K = (o = {}) => [{ t: 0, ...o }];
const ARMS_UP = { LeftArm: [-0.2, 0, 2.6], RightArm: [-0.2, 0, -2.6], Head: [-0.25, 0, 0] };
const RAISE = { RightArm: [-2.9, 0, -0.15], Head: [-0.35, 0, 0] };
const AIM = { RightArm: [-1.5, 0, 0], Head: [0, 0, 0] };
const BOTH = { RightArm: [-1.45, 0, 0.42], LeftArm: [-1.45, 0, -0.42], Head: [0.05, 0, 0] };
const HUG = { RightArm: [-1.1, 0, 0.5], LeftArm: [-0.9, 0, -0.5], Head: [0.35, 0, 0] };
const GUARD = { RightArm: [-1.9, 0, 0.5], LeftArm: [-1.9, 0, -0.5], Head: [0.2, 0, 0], Torso: [0.15, 0, 0] };
const OVER = { RightArm: [-3.0, 0, 0.1], LeftArm: [-0.3, 0, 0.2], Head: [-0.2, 0, 0], Torso: [-0.1, 0, 0] };
const POINT = { RightArm: [-1.55, 0.2, 0], LeftArm: [-0.4, 0, -0.5], Torso: [0.15, 0, 0] };
const run = (rate = 13, amp = 1) => (t, p) => { const ph = t * rate, s = Math.sin(ph); p.LeftLeg[0] = -s * amp; p.RightLeg[0] = s * amp; p.LeftArm[0] += s * 1.0 * amp; p.RightArm[0] -= s * 1.0 * amp; p.y += Math.abs(Math.cos(ph)) * 0.3; p.Torso[0] += 0.15; };
const idleHead = (amp = 0.15) => (t, p, i) => { p.Head[1] += Math.sin(t * 0.8 + i) * amp; };
const shaking = (amp = 0.04) => (t, p) => { p.RightArm[0] += Math.sin(t * 43) * amp; p.RightArm[2] += Math.cos(t * 37) * amp; p.LeftArm[0] += Math.sin(t * 41) * amp; p.Head[2] += Math.sin(t * 29) * amp * 0.5; };
const clapping = (rate = 9) => (t, p) => { const s = Math.sin(t * rate); p.LeftArm[2] = -0.25 - s * 0.25; p.RightArm[2] = 0.25 + s * 0.25; };
const laughing = (t, p, i) => { p.Torso[0] += Math.abs(Math.sin(t * 10 + i)) * 0.18; p.Head[0] += -0.2 + Math.sin(t * 10 + i) * 0.1; p.y += Math.abs(Math.sin(t * 10 + i)) * 0.15; };
const jumping = (rate = 6) => (t, p, i) => { p.y += Math.abs(Math.sin(t * rate + i)) * 0.9; };
const floatB = (amp = 0.3) => (t, p) => { p.y += Math.sin(t * 2) * amp; p.LeftLeg[0] = 0.15; p.RightLeg[0] = 0.25; };
const fallP = (t, p) => { p.LeftArm[2] = 2.4 + Math.sin(t * 12) * 0.4; p.RightArm[2] = -2.4 - Math.sin(t * 12) * 0.4; p.LeftLeg[0] = Math.sin(t * 9) * 0.6; p.RightLeg[0] = -Math.sin(t * 9) * 0.6; };

const hero = (pos, rotY, d = {}) => ({ pos, rotY, faces: [[0, 'neutral']], keys: K(), ...d });
const heroStick = (pos, rotY, d = {}) => hero(pos, rotY, { prop: 'stick', ...d });
const walkTo = (p0, p1, t0, t1, d = {}) => ({ pos: p0, path: { p: p1, from: t0, to: t1, e: 'lin' }, rotY: yawTo(p0, p1), faces: [[0, 'neutral']], keys: K(), walk: { from: t0, until: t1, cadence: 8 }, ...d });
const runTo = (p0, p1, t0, t1, d = {}) => ({ pos: p0, path: { p: p1, from: t0, to: t1, e: 'lin' }, rotY: yawTo(p0, p1), faces: [[0, 'determined']], keys: K(), extra: (t, p) => { if (t >= t0 && t < t1) run(14, 0.9)(t, p); }, ...d });
const GRIM_S = 1.25;
const grim = (pos, rotY, d = {}) => ({ pos, rotY, scale: GRIM_S, faces: [[0, 'smug']], keys: K({ RightArm: [-0.4, 0, 0.1], LeftArm: [-0.2, 0, 0.1] }), prop: 'grimWand', ...d });

// ---------------- the Great Hall ----------------
const SP = [SPOT[0], 0, SPOT[1]];
const HERO_H = [7, 0, -11];
const STAGE_G = [0, HALL.stageY, -44.5];
const handAt = (p, ry = PI) => [p[0] - Math.cos(ry) * 1.5 * 1 + Math.sin(ry) * 0.3, 6.9, p[2] - Math.sin(ry) * 0 + Math.cos(ry) * 0.3];   // raised right hand of a kid facing ry (PI: hand at +x)
const flyFrom = (p) => [p[0] + 8, 30, p[2] - 10];
const WC = { iceWand: '#a0e8ff', fireWand: '#ffa030', blackWand: '#ff2030', silverWand: '#e0f0ff', wand: '#ffd060', wandB: '#6aff7a', wandC: '#c070ff' };
// the crowd of students lining the aisle (two rows on each side), facing the circle
const hallSlot = i => { const s = i % 2 ? 1 : -1, j = Math.floor(i / 2), row = j % 2, col = Math.floor(j / 2); return [s * (8.5 + row * 3.6 + (col % 2) * 0.8), 0, -34 + col * 4.6]; };
function hallCrowd(mode = 'watch', o = {}) {
  return (t, lt) => Array.from({ length: 20 }, (_, i) => {
    if (o.skip?.includes(i)) return null;
    const pos = hallSlot(i), ry = yawTo(pos, o.look || SP) + Math.sin(i * 3.1) * 0.15;
    const face = { watch: i % 3 ? 'curious' : 'happy', laugh: i % 3 ? 'evillaugh' : 'laughcry', clap: 'happy', gasp: 'shocked', mutter: i % 2 ? 'worried' : 'smug' }[mode];
    if (mode === 'laugh') return { pos, rotY: ry, faces: [[0, face]], keys: K(i % 2 ? POINT : { RightArm: [-0.6, 0, 0.6], LeftArm: [-0.6, 0, -0.6] }), extra: laughing };
    if (mode === 'clap') return { pos, rotY: ry, faces: [[0, face]], keys: K({ RightArm: [-1.3, 0, 0.3], LeftArm: [-1.3, 0, -0.3] }), extra: clapping(10 + i % 3) };
    if (mode === 'gasp') return { pos, rotY: ry, faces: [[0, face]], keys: K({ RightArm: [-2.0, 0, 0.4], LeftArm: [-2.0, 0, -0.4], Head: [-0.1, 0, 0] }) };
    return { pos, rotY: ry, faces: [[0, face]], keys: K({ Head: [-0.15, 0, 0] }), extra: idleHead(0.12), prop: o.wands && i % 3 === 0 ? ['wand', 'wandB', 'wandC'][i % 3] : undefined };
  });
}
// a chosen kid in the circle: walks in, raises a hand, the wand flies down and lands in it at tArr
function chosen(model, d = {}) { return { pos: SP, rotY: PI, faces: [[0, 'curious']], keys: [{ t: 0, Head: [-0.2, 0, 0] }, { t: 0.35, ...RAISE }], ...d }; }
const flyS = (S, kind, p, t0, t1, lt) => { if (lt < t1) S.fly = { kind, from: flyFrom(p), to: handAt(p), k: ramp(lt, t0, t1), col: WC[kind], arc: 2 }; S.spot = 0.4 + 0.6 * ramp(lt, t0, t1); S.spotCol = WC[kind]; };

// ---------------- the arena ----------------
const AH = [AX, 0, 13], AD = [AX, 0, -13], ABOX = [AX, 10.3, 46];
const arenaFront = i => { const a = PI / 2 + 0.45 + (i % 10) * 0.21 + (i >= 10 ? PI : 0), r = ARENA.r + 5.6; return [AX + Math.cos(a) * r, 1.6, Math.sin(a) * r]; };
function arenaCrowd(mode = 'watch', o = {}) {
  return (t, lt) => Array.from({ length: 20 }, (_, i) => { const pos = arenaFront(i), ry = yawTo(pos, [AX, 0, 0]);
    if (mode === 'laugh') return { pos, rotY: ry, faces: [[0, i % 3 ? 'evillaugh' : 'laughcry']], keys: K(i % 2 ? POINT : { RightArm: [-0.6, 0, 0.6], LeftArm: [-0.6, 0, -0.6] }), extra: laughing };
    if (mode === 'cheer') return { pos, rotY: ry, faces: [[0, 'cheer']], keys: K(ARMS_UP), extra: jumping(7) };
    if (mode === 'silent') return { pos, rotY: ry, faces: [[0, 'shocked']], keys: K({ RightArm: [-1.9, 0, 0.4], LeftArm: [-1.9, 0, -0.4] }) };
    return { pos, rotY: ry, faces: [[0, i % 3 ? 'curious' : 'happy']], keys: K(), extra: idleHead(0.15) }; });
}
const PIP_A = [AX + 9.0, 1.6, 30.8];

// ---------------- the library ----------------
// a step of one of the hero's flights (index f 0..4, step i), following the flights' motion (S.libMove = mv)
const FL = [[0, LIB.top - 0.4, -14, 0], [-12, 52, 8, -PI / 2], [-24, 40, -6, PI], [-10, 28, -22, PI / 2], [2, 16, -14, 0]];
const stepAt = (f, i, t, mv = 0, spin = 0) => { const [x, y, z, ry] = FL[f], ph = t * 0.6 + f; const r = ry + spin;
  return [LX + x + Math.sin(ph) * 1.5 * mv + Math.sin(r) * i * 1.5, y + Math.sin(ph * 1.3) * 1.2 * mv - i * 1.0 + 0.4, z + Math.cos(ph * 0.7) * 1.5 * mv + Math.cos(r) * i * 1.5]; };
const onStep = (f, i, t0, mv = 0, spin = 0) => lt => stepAt(f, i, t0 + lt, mv, spin);

// ---------------- the caves ----------------
const VH = [VX, 0, 0], VD = [VX, 0, -27], VG = [VX + 15, 4, -2];
const dragonBase = { p: VD, ry: 0, scale: 4.2, neck: 0.5, wing: 0.15, flap: 0, glow: 1, tail: 0.2, eyes: 1 };

// ---------------- the state of the world (defaults per time; shots can change it with S) ----------------
export function baseState(t) {
  const S = { set: 'hall' };
  S.set = t < B('city') ? 'hall' : t < B('looked') ? 'city' : t < B('morning') ? 'hall' : t < B('night') ? 'arena' : t < B('fall') ? 'lib' : t < B('sky') ? 'cave' : 'city';
  S.morning = t >= B('sky') ? 1 : 0;
  S.spot = 0.25; S.spotCol = '#80b0ff';
  S.stickGlow = t > B('warm') && t < B('morning') ? 0.25 + 0.25 * Math.max(0, Math.sin(t * 5)) ** 6 : 0;
  if (t >= B('scream') && t < B('silence') + 1) S.stickGlow = Math.max(S.stickGlow, ramp(t, B('scream'), B('blast')) * 1.0 * (1 - ramp(t, B('knocked'), B('silence') + 1) * 0.7));
  if (t >= B('match') && t < B('drop')) S.stickGlow = 0.3 + 0.7 * ramp(t, B('matched'), B('matched') + 0.6);
  if (t >= B('lift') && t < B('glow')) S.stickGlow = t > B('owner') ? 0.6 + 0.3 * Math.sin(t * 6) : t > B('bowed') ? 0.4 : 0.15;
  if (t >= B('glow') && t < B('grow')) S.stickGlow = 0.5 + ramp(t, B('glow'), B('roots')) * 1.5;
  S.staffGrow = ramp(t, B('grow'), B('staff') + 0.6); S.staffGlow = t > B('staff') ? 1 + bump(t, B('staff'), B('blazing') + 1.5) * 1.2 : 0.6;
  S.libMove = t >= B('moving') ? ramp(t, B('moving'), B('moving') + 1.2) : 0;
  S.vanish = t >= B('vanish') + 0.5 ? (t >= B('another') ? 3 : 2) : 0;
  S.gbook = t >= B('gbook') ? ramp(t, B('gbook'), B('gbook') + 1) : 0.3; S.gbookOpen = ramp(t, B('gbook') + 0.2, B('gbook') + 1.3);
  S.floorDrop = t >= B('dropw') ? (t - B('dropw')) * 0.9 : 0;
  S.cheer = 0;
  // screen shake and flashes
  S.shake = Math.max(bump(t, B('nothing'), B('nothing') + 0.5) * 0.2, bump(t, B('slam') + 0.1, B('slam') + 0.8) * 1.0, bump(t, B('blast') + 0.15, B('blast') + 1.2) * 0.9,
    bump(t, B('drop'), B('dropw') + 1.0) * 0.7, bump(t, B('landed') + 0.15, B('landed') + 0.7) * 0.8, bump(t, B('roar'), B('roar') + 2.0) * 0.8, bump(t, B('storm'), B('storm') + 2.4) * 0.5,
    bump(t, B('staff'), B('staff') + 0.8) * 0.6, bump(t, B('back'), B('back') + 1.0) * 0.7, bump(t, B('shatter') + 0.15, B('shatter') + 0.8) * 0.6, bump(t, B('locked') + 0.8, B('locked') + 1.3) * 0.4);
  const flashes = [[B('blast') + 0.15, 0.45, '#fff0b0', 0.45], [B('slam') + 0.12, 0.5, '#ff5040', 0.35], [B('staff'), 0.45, '#fff0b0', 0.45], [B('back') + 0.2, 0.5, '#ff6040', 0.4], [B('shatter') + 0.15, 0.4, '#ffffff', 0.3], [B('sky'), 0.4, '#fff8e0', 0.5], [B('lightning'), 0.25, '#ff4040', 0.2]];
  const fl = flashes.find(([x, , , d]) => t > x && t < x + d); S.flash = fl ? fl[1] * (1 - (t - fl[0]) / fl[3]) : 0; S.flashCol = fl ? fl[2] : '#ffffff';
  S.tint = S.set === 'lib' ? [0.92, 0.95, 1.1] : S.set === 'cave' ? [1.0, 0.95, 1.08] : S.set === 'hall' ? [1.02, 0.98, 1.0] : [1, 1, 1];
  S.fade = 0;
  return S;
}

// ---------------- shots ----------------
const S_ = [];
const shot = (from, def) => S_.push({ from, actors: {}, ...def });

// ===== 1. HOOK: in this world, a wand picks you =====
shot(0, { set: 'hall', cam: cam(1.3, [[5, 8.5, -13], [SP[0] + 0.5, 8, SP[2]]], [[3.5, 7, -16.5], [SP[0] + 0.5, 6.5, SP[2]]], 50, 46), aperture: 0, bloom: 0.8,
  actors: { ice: chosen('ice', { faces: [[0, 'curious']] }) }, extras: hallCrowd('watch'),
  S: (S, t, lt) => { flyS(S, 'wandB', SP, 0, 1.25, lt + 0.15); S.bursts = [{ p: [SP[0] + 1.5, 7, SP[2]], k: ramp(lt, 1.0, 1.8), n: 120, col: '#6aff7a', spread: 4 }]; } });
shot(1.3, { set: 'hall', cam: orb(B('mine') - 1.3, [SP[0], 5.5, SP[2]], PI - 0.5, PI - 0.2, 0.15, 0.05, 11, 8.5, 40, 38), aperture: 0.0008, bloom: 0.9,
  actors: { ice: chosen('ice', { faces: [[0, 'starry']], keys: K(RAISE), prop: 'wandB' }) }, extras: hallCrowd('clap'),
  S: (S, t, lt) => { S.spot = 1; S.spotCol = '#6aff7a'; S.bursts = [{ p: [SP[0] + 1.5, 7, SP[2]], k: ramp(lt, 0, 1.2) + 0.3, n: 140, col: '#6aff7a', spread: 6, up: 2 }]; } });
shot(B('mine'), { set: 'hall', cam: cam(B('mine') + 1.05 - B('mine'), [[HERO_H[0] - 2.4, 5.4, HERO_H[2] - 5.2], [HERO_H[0], 4.3, HERO_H[2]]], [[HERO_H[0] - 1.7, 5.0, HERO_H[2] - 4.0], [HERO_H[0], 4.4, HERO_H[2]]], 38, 34), aperture: 0.0015, focus: 'hero',
  actors: { hero: heroStick(HERO_H, PI + 0.3, { faces: [[0, 'sad']], keys: K(HUG), propRot: [1.0, 0, 0] }) }, extras: hallCrowd('watch') });
shot(B('mine') + 1.05, { set: 'hall', cam: cam(L(2) - B('mine') - 1.05, [[HERO_H[0] - 9, 6, HERO_H[2] - 12], [HERO_H[0] - 2, 3.5, HERO_H[2] - 4]], [[HERO_H[0] - 12, 7, HERO_H[2] - 14], [HERO_H[0] - 2, 3.5, HERO_H[2] - 4]], 46, 50), aperture: 0,
  actors: { hero: heroStick(HERO_H, PI + 0.3, { faces: [[0, 'sad']], keys: K(HUG), propRot: [1.0, 0, 0] }), draven: { pos: [HERO_H[0] - 3, 0, HERO_H[2] - 5], rotY: yawTo([HERO_H[0] - 3, 0, HERO_H[2] - 5], HERO_H), faces: [[0, 'evillaugh']], keys: K(POINT), extra: laughing } },
  extras: hallCrowd('laugh', { look: HERO_H }) });

// ===== 2. the Wand Ceremony, the great hall of Spellhollow Academy =====
shot(L(2), { set: 'hall', cam: cam(B('great') - L(2), [[0, 9, 58], [0, 16, -20]], [[0, 12, 40], [0, 18, -30]], 50, 46), aperture: 0, extras: hallCrowd('watch'),
  actors: { grim: grim(STAGE_G, 0, { prop: null }), hero: hero(HERO_H, PI, { prop: 'stick' }) } });
shot(B('great'), { set: 'hall', cam: cam(L(3) - B('great'), [[-10, 5, -20], [0, 12, -48]], [[-6, 16, -24], [0, 26, -58]], 48, 52), aperture: 0,
  actors: { grim: grim(STAGE_G, 0, { keys: K({ RightArm: [-0.2, 0, -1.2], LeftArm: [-0.2, 0, 1.2], Head: [-0.1, 0, 0] }), prop: null }) }, extras: hallCrowd('watch', { look: STAGE_G }) });

// ===== 3. a thousand wands float above the crowd =====
shot(L(3), { set: 'hall', cam: cam(B('glowing') - L(3), [[12, 2, -4], [4, 26, -26]], [[11, 2.4, -6], [-4, 30, -32]], 54, 58), aperture: 0, bloom: 0.8, extras: hallCrowd('watch', { look: [0, 25, -20] }),
  actors: { pip: { pos: [12, 0, -10], rotY: PI + 0.4, faces: [[0, 'starry']], keys: K({ Head: [-0.6, 0, 0] }) } } });
shot(B('glowing'), { set: 'hall', cam: orb(L(4) - B('glowing'), [0, 24, -18], 0.2, 1.1, 0.0, 0.1, 9, 7, 52, 56), aperture: 0, bloom: 1.0 });

// ===== 4. one by one the kids step forward; a wand flies down into their hand =====
shot(L(4), { set: 'hall', cam: cam(B('flies') - L(4), [[-6, 5, -10], [0, 4, -24]], [[-5, 4.5, -15], [0, 4, -26]], 44, 42), aperture: 0.0006,
  actors: { x0: null }, extras: (t, lt) => hallCrowd('watch', { skip: [4] })(t, lt).map((d, i) => i === 4 ? { ...walkTo([-8, 0, -18], SP, 0, 1.5), faces: [[0, 'curious']] } : d) });
shot(B('flies'), { set: 'hall', cam: cam(L(5) - B('flies'), [[6, 3, -16], [2, 8, -24]], [[5, 3.5, -18], [1.5, 6.5, -24]], 46, 40), aperture: 0, bloom: 0.8,
  extras: (t, lt) => hallCrowd('watch', { skip: [4] })(t, lt).map((d, i) => i === 4 ? chosen('x4', { faces: [[0, 'curious'], [1.3, 'starry']], keys: K(RAISE), prop: 'wandC', propFrom: 1.3 }) : d),
  S: (S, t, lt) => flyS(S, 'wandC', SP, 0, 1.3, lt) });

// ===== 5. a girl with red braids: a wand made of ice, frost over the whole floor =====
shot(L(5), { set: 'hall', cam: orb(B('frost') - L(5), [SP[0], 5.5, SP[2]], PI - 0.35, PI - 0.05, 0.1, 0.05, 8, 6, 38, 36), aperture: 0.001, focus: 'ice', bloom: 0.8,
  actors: { ice: chosen('ice', { faces: [[0, 'curious'], [1.25, 'starry']], prop: 'iceWand', propFrom: 1.25 }) }, extras: hallCrowd('watch'),
  S: (S, t, lt) => { flyS(S, 'iceWand', SP, 0.1, 1.25, lt); S.bursts = [{ p: [SP[0] + 1.5, 7, SP[2]], k: ramp(lt, 1.2, 2.0), n: 120, col: '#bff0ff', spread: 4 }]; } });
shot(B('frost'), { set: 'hall', cam: cam(L(6) - B('frost'), [[SP[0] - 10, 1.0, SP[2] + 10], [SP[0], 2, SP[2]]], [[SP[0] - 13, 4, SP[2] + 13], [SP[0], 2.5, SP[2]]], 44, 50), aperture: 0, bloom: 0.9,
  actors: { ice: chosen('ice', { faces: [[0, 'starry']], keys: K({ RightArm: [-0.6, 0, -0.2], Head: [0.4, 0, 0] }), prop: 'iceWand' }) }, extras: hallCrowd('gasp'),
  S: (S, t, lt) => { S.frost = { p: SP, k: ramp(lt, 0, 1.6) }; S.spot = 0.6; S.spotCol = '#a0e8ff'; S.bursts = [{ p: [SP[0], 0.5, SP[2]], k: (lt * 0.5) % 1, n: 200, col: '#d0f4ff', spread: 9, flat: true, up: 1 }]; } });

// ===== 6. a tiny kid: a wand of pure fire, so big he could barely hold it =====
const fireKid = (d = {}) => chosen('fire', { scale: 0.72, faces: [[0, 'curious']], ...d });
shot(L(6), { set: 'hall', cam: cam(B('fbig') - L(6), [[SP[0] + 4, 2.5, SP[2] - 7], [SP[0] + 1, 5, SP[2]]], [[SP[0] + 3, 2.2, SP[2] - 5.5], [SP[0] + 1, 4.5, SP[2]]], 44, 40), aperture: 0.001, focus: 'fire', bloom: 0.8,
  actors: { fire: fireKid({ faces: [[0, 'curious'], [1.3, 'shocked']], prop: 'fireWand', propFrom: 1.3 }) }, extras: hallCrowd('watch'),
  S: (S, t, lt) => { if (lt < 1.3) S.fly = { kind: 'fireWand', from: flyFrom(SP), to: [SP[0] + 1.1, 5.0, SP[2]], k: ramp(lt, 0, 1.3), col: '#ffa030', arc: 2 }; S.spot = 0.8; S.spotCol = '#ff8a30'; S.fireBig = ramp(lt, 1.3, 1.9); } });
shot(B('fbig'), { set: 'hall', cam: orb(L(7) - B('fbig'), [SP[0], 3.4, SP[2]], PI + 0.3, PI - 0.2, 0.1, 0.25, 6.5, 7.5, 40, 42), aperture: 0.0012, focus: 'fire', bloom: 0.9,
  actors: { fire: fireKid({ faces: [[0, 'scared']], keys: K({ RightArm: [-2.4, 0, 0.3], LeftArm: [-2.3, 0, -0.5], Head: [-0.3, 0, 0] }), prop: 'fireWand', extra: (t, p) => { p.rotY = Math.sin(t * 5) * 0.25; p.x = Math.sin(t * 3.3) * 0.5; p.Torso[2] = Math.sin(t * 5) * 0.15; p.LeftLeg[0] = Math.sin(t * 6) * 0.3; } }) }, extras: hallCrowd('gasp'),
  S: (S, t, lt) => { S.spot = 0.8; S.spotCol = '#ff8a30'; S.fireBig = 1; S.bigBursts = [{ p: [SP[0] - 1, 8, SP[2]], k: (lt * 0.8) % 1, n: 80, col: '#ff9a30', spread: 3, up: 4 }]; } });

// ===== 7. Draven, the Headmaster's favourite: black wand, blood red crystal, lightning =====
const DRAVEN_H = [-8, 0, -14];
shot(L(7), { set: 'hall', cam: cam(B('dwand') - L(7), [[SP[0] - 3, 6, SP[2] - 12], [SP[0] - 2, 4.6, SP[2] + 3]], [[SP[0] - 2, 5.5, SP[2] - 9], [SP[0] - 0.5, 4.6, SP[2] + 1]], 42, 40), aperture: 0.0006,
  actors: { draven: { ...walkTo(DRAVEN_H, [SP[0], 0, SP[2] + 0.5], 0, 1.4), faces: [[0, 'cocky']] }, grim: grim([0, HALL.stageY, -44.5], 0, { faces: [[0, 'proud']], prop: null }) }, extras: hallCrowd('watch', { skip: [5] }) });
shot(B('dwand'), { set: 'hall', cam: cam(B('lightning') - B('dwand'), [[SP[0] + 3.5, 6.5, SP[2] - 3.5], [SP[0] + 1.6, 6.4, SP[2]]], [[SP[0] + 2.4, 5.8, SP[2] - 3.0], [SP[0] + 1.5, 6.8, SP[2]]], 40, 34), aperture: 0.0016, focus: [SP[0] + 1.5, 6.8, SP[2]], bloom: 0.9,
  actors: { draven: chosen('draven', { faces: [[0, 'cocky'], [1.0, 'evil']], prop: 'blackWand', propFrom: 1.0 }) },
  S: (S, t, lt) => { if (lt < 1.0) S.fly = { kind: 'blackWand', from: flyFrom(SP), to: handAt(SP), k: ramp(lt, 0, 1.0), col: '#ff2030', arc: 1 }; S.spot = 0.9; S.spotCol = '#ff2030'; } });
const dravenArcs = (c, n = 6, r = 4) => Array.from({ length: n }, (_, i) => ({ from: [c[0] + 1.5, c[1] + 6.9, c[2]], to: [c[0] + Math.cos(i * 1.1) * r, c[1] + 1 + (i % 3) * 3, c[2] + Math.sin(i * 1.1) * r], seed: i * 11 }));
shot(B('lightning'), { set: 'hall', cam: cam(L(8) - B('lightning'), [[SP[0] - 2, 1.2, SP[2] - 9], [SP[0], 5, SP[2]]], [[SP[0] - 3.5, 1.4, SP[2] - 8], [SP[0], 6, SP[2]]], 46, 50), aperture: 0, bloom: 1.0,
  actors: { draven: chosen('draven', { faces: [[0, 'evil']], keys: K(RAISE), prop: 'blackWand' }) }, extras: hallCrowd('gasp'),
  S: (S, t, lt) => { S.spot = 1; S.spotCol = '#ff2030'; S.arcs = dravenArcs(SP, 8, 5); } });

// ===== 8. Pip: a silver wand that sparkled like stars; everyone clapped =====
shot(L(8), { set: 'hall', cam: orb(B('clap') - L(8) - 1.1, [SP[0], 5.4, SP[2]], PI + 0.4, PI + 0.1, 0.12, 0.08, 7.5, 6, 38, 36), aperture: 0.0012, focus: 'pip', bloom: 0.9,
  actors: { pip: chosen('pip', { faces: [[0, 'happy'], [1.1, 'starry']], prop: 'silverWand', propFrom: 1.1 }) }, extras: hallCrowd('watch'),
  S: (S, t, lt) => { flyS(S, 'silverWand', SP, 0, 1.1, lt); } });
shot(B('clap') - 1.1, { set: 'hall', cam: cam(1.1, [[SP[0] + 4, 9, SP[2] - 6], [SP[0] + 1, 7, SP[2]]], [[SP[0] + 5, 11, SP[2] - 8], [SP[0] + 1, 8, SP[2]]], 44, 48), aperture: 0, bloom: 1.2,
  actors: { pip: chosen('pip', { faces: [[0, 'starry']], keys: K(RAISE), prop: 'silverWand' }) },
  S: (S, t, lt) => { S.spot = 1; S.spotCol = '#e0f0ff'; S.bigBursts = [{ p: [SP[0] + 1.5, 8, SP[2]], k: ramp(lt, -0.1, 1.4), n: 200, col: '#f0f8ff', spread: 9, up: 3 }]; S.bursts = [{ p: [SP[0] + 1.5, 8, SP[2]], k: ramp(lt, 0, 1.1), n: 300, col: '#ffe890', spread: 6 }]; } });
shot(B('clap'), { set: 'hall', cam: cam(L(9) - B('clap'), [[-16, 10, 8], [0, 3, -24]], [[-12, 9, 4], [0, 3, -24]], 50, 46), aperture: 0,
  actors: { pip: chosen('pip', { faces: [[0, 'cheer']], keys: K(ARMS_UP), prop: 'silverWand', extra: jumping(6) }) }, extras: hallCrowd('clap'), S: (S) => { S.spot = 0.8; S.spotCol = '#e0f0ff'; } });

// ===== 9. then it was my turn; I raised my hand; I waited =====
shot(L(9), { set: 'hall', cam: cam(B('raise') - L(9), [[SP[0] - 4, 3, SP[2] - 9], [SP[0], 4, SP[2]]], [[SP[0] - 3, 3.5, SP[2] - 7], [SP[0], 4.5, SP[2]]], 44, 40), aperture: 0.0008,
  actors: { hero: { ...walkTo([HERO_H[0], 0, HERO_H[2] - 4], [SP[0] + 0.5, 0, SP[2] + 0.5], 0, 0.9), faces: [[0, 'worried']], prop: 'stick', propRot: [0.2, 0, 0] } }, extras: hallCrowd('watch') });
shot(B('raise'), { set: 'hall', cam: cam(B('wait') - B('raise'), [[SP[0] + 1, 2.2, SP[2] - 4.5], [SP[0] + 1, 6, SP[2]]], [[SP[0] + 1, 2.0, SP[2] - 3.6], [SP[0] + 1.3, 6.6, SP[2]]], 50, 46), aperture: 0.001, focus: 'hero',
  actors: { hero: chosen('hero', { faces: [[0, 'worried'], [0.4, 'determined']], keys: [{ t: 0 }, { t: 0.45, ...RAISE }] }) }, S: (S) => { S.spot = 0.6; } });
shot(B('wait'), { set: 'hall', cam: cam(L(10) - B('wait'), [[SP[0] - 1.5, 4.5, SP[2] + 2.5], [SP[0] + 1, 22, SP[2] - 6]], [[SP[0] - 1.2, 4.0, SP[2] + 2.0], [SP[0] + 2, 26, SP[2] - 10]], 52, 56), aperture: 0, bloom: 0.8,
  actors: { hero: chosen('hero', { faces: [[0, 'worried']], keys: K(RAISE) }) }, S: (S) => { S.spot = 0.6; } });

// ===== 10. nothing came. not one wand =====
shot(L(10), { set: 'hall', cam: orb(B('notone') - L(10), [0, 24, -20], 0.4, 0.9, -0.1, -0.05, 14, 16, 54, 56), aperture: 0, bloom: 0.9 });
shot(B('notone'), { set: 'hall', cam: cam(L(11) - B('notone'), [[SP[0] + 0.4, 5.6, SP[2] - 3.2], [SP[0] + 0.2, 4.8, SP[2]]], [[SP[0] + 0.3, 5.2, SP[2] - 2.5], [SP[0] + 0.2, 4.8, SP[2]]], 38, 34), aperture: 0.002, focus: 'hero',
  actors: { hero: chosen('hero', { faces: [[0, 'sad']], keys: [{ t: 0, ...RAISE }, { t: 0.8, RightArm: [-0.4, 0, 0], Head: [0.35, 0, 0] }] }) }, S: (S) => { S.spot = 0.15; } });

// ===== 11. from a dusty box in the corner, a cracked brown stick rolled across the floor and bumped my shoe =====
const BOXP = [BOX[0], 0, BOX[1]], ROLL0 = [BOX[0] + 2.0, 0.15, BOX[1] + 1.6], ROLL1 = [SP[0] - 0.6, 0.15, SP[2] - 0.9];
shot(L(11), { set: 'hall', cam: cam(1.35, [[BOX[0] + 8, 3, BOX[1] + 8], [BOX[0], 2, BOX[1]]], [[BOX[0] + 6, 2.6, BOX[1] + 6], [BOX[0], 1.8, BOX[1]]], 42, 38), aperture: 0.0008, focus: [BOX[0], 2, BOX[1]],
  S: (S, t, lt) => { S.boxOpen = ramp(lt, 0.3, 1.2) * (1 + Math.sin(lt * 30) * 0.03); S.bursts = [{ p: [BOX[0], 2.4, BOX[1]], k: ramp(lt, 0.3, 1.8), n: 100, col: '#d8c8a0', spread: 3, up: 1, bright: 0.6 }]; } });
shot(L(11) + 1.35, { set: 'hall', cam: cam(B('roll') - L(11) - 1.35, [[ROLL0[0] + 2.5, 0.8, ROLL0[2] + 3], [ROLL0[0], 0.6, ROLL0[2]]], [[ROLL0[0] + 2.0, 0.6, ROLL0[2] + 2.4], [ROLL0[0] + 0.5, 0.4, ROLL0[2] + 0.5]], 40, 36), aperture: 0.002, focus: ROLL0,
  S: (S, t, lt) => { S.boxOpen = 1; const k = ramp(lt, 0, 1.0); S.roll = { p: [lerp(BOX[0] + 0.5, ROLL0[0], k), 2.2 - 2.05 * ease.in(k), lerp(BOX[1] + 0.4, ROLL0[2], k)], spin: lt * 8, ry: 0.6 }; } });
shot(B('roll'), { set: 'hall', cam: { length: 0 } && null, camF: (lt) => { const k = ramp(lt, 0, B('bump') - B('roll')); const p = [lerp(ROLL0[0], ROLL1[0], k), 0.15, lerp(ROLL0[2], ROLL1[2], k)]; return { pos: [p[0] + 1.2, 0.7, p[2] + 2.8], look: [p[0], 0.3, p[2]], fov: 40 }; }, aperture: 0.002, focus: null,
  actors: { hero: hero([SP[0] + 0.5, 0, SP[2] + 0.5], PI, { faces: [[0, 'sad']] }) },
  S: (S, t, lt) => { const k = ramp(lt, 0, B('bump') - B('roll')); S.roll = { p: [lerp(ROLL0[0], ROLL1[0], k), 0.15, lerp(ROLL0[2], ROLL1[2], k)], spin: -lt * 12, ry: yawTo(ROLL0, ROLL1) + PI / 2 }; } });
shot(B('bump'), { set: 'hall', cam: cam(L(12) - B('bump'), [[SP[0] - 3, 1.2, SP[2] - 2.5], [SP[0], 0.6, SP[2]]], [[SP[0] - 3.5, 3.5, SP[2] - 3.5], [SP[0] + 0.3, 3.4, SP[2] + 0.3]], 40, 44), aperture: 0.001,
  actors: { hero: hero([SP[0] + 0.5, 0, SP[2] + 0.5], PI, { faces: [[0, 'sad'], [0.5, 'shocked']], keys: [{ t: 0, Head: [0.5, 0, 0] }, { t: 0.5, Head: [0.6, 0, 0], Torso: [0.3, 0, 0] }] }) },
  S: (S, t, lt) => { S.roll = { p: [ROLL1[0] + Math.sin(lt * 9) * 0.05 * (1 - ramp(lt, 0, 0.5)), 0.15, ROLL1[2]], spin: 0, ry: yawTo(ROLL0, ROLL1) + PI / 2 }; } });

// ===== 12. the whole hall exploded with laughter =====
shot(L(12), { set: 'hall', cam: cam(B('exploded') - L(12) + 0.3, [[-2, 14, 4], [0, 2, -24]], [[-3, 18, 10], [0, 2, -24]], 50, 54), aperture: 0,
  actors: { hero: heroStick([SP[0] + 0.5, 0, SP[2] + 0.5], PI, { faces: [[0, 'sad']], keys: K(HUG), propRot: [1.0, 0, 0] }) }, extras: hallCrowd('laugh') });
shot(B('exploded') + 0.3, { set: 'hall', cam: cam(L(13) - B('exploded') - 0.3, [[-6, 5, -16], [-8.5, 4.4, -22]], [[-5, 4.6, -18], [-8.5, 4.6, -24]], 40, 38), aperture: 0.0012, focus: 'draven',
  actors: { draven: { pos: [-8.5, 0, -24], rotY: yawTo([-8.5, 0, -24], SP), faces: [[0, 'evillaugh']], keys: K(POINT), extra: laughing, prop: 'blackWand', propArm: 'LeftArm' } }, extras: hallCrowd('laugh') });

// ===== 13. Spellhollow: a floating city of towers, held up by giant glowing crystals =====
shot(L(13), { set: 'city', cam: cam(B('crystals') - L(13), [[CX + 150, 60, 170], [CX, 20, -20]], [[CX + 100, 45, 120], [CX, 15, -30]], 46, 44), aperture: 0, bloom: 0.8, S: (S) => { S.streetCrowd = false; } });
shot(B('crystals'), { set: 'city', cam: cam(L(14) - B('crystals'), [[CX + 60, -150, 90], [CX, -50, 0]], [[CX + 30, -130, 70], [CX, -40, 0]], 54, 50), aperture: 0, bloom: 0.8 });

// ===== 14. brooms zip between the rooftops; owls carry letters; staircases move =====
shot(L(14), { set: 'city', cam: cam(B('owls') - L(14), [[CX + 50, 38, 20], [CX + 20, 40, -20]], [[CX + 40, 42, 10], [CX - 10, 40, -30]], 50, 54), aperture: 0, bloom: 0.8 });
shot(B('owls'), { set: 'city', camF: (lt) => { const a = (B('owls') + lt) * 0.3 + 0 * 0.7, rr = 50; const p = [CX + Math.cos(-a) * rr, 45 + Math.sin(B('owls') + lt) * 3, Math.sin(-a) * rr]; return { pos: [p[0] + 6, p[1] + 2, p[2] + 9], look: p, fov: 44 }; }, aperture: 0.0008, bloom: 0.8 });
shot(B('stairs'), { set: 'city', cam: cam(L(15) - B('stairs'), [[CX + 70, 30, 60], [CX, 20, -20]], [[CX + 55, 35, 45], [CX - 20, 18, -30]], 46, 44), aperture: 0, bloom: 0.8 });

// ===== 15. the tallest tower: the Headmaster, Grimvale, the most powerful wizard in the world =====
const GT = [TOWER[0], TOWER[2] - 7, TOWER[1] + 11];
shot(L(15), { set: 'city', cam: cam(B('lives') - L(15), [[TOWER[0] + 30, 40, TOWER[1] + 90], [TOWER[0], 70, TOWER[1]]], [[TOWER[0] + 25, 90, TOWER[1] + 75], [TOWER[0], 175, TOWER[1]]], 50, 54), aperture: 0, bloom: 0.8 });
shot(B('lives'), { set: 'city', cam: cam(B('powerful') - B('lives'), [[GT[0] + 6, GT[1] + 2, GT[2] + 26], [GT[0], GT[1] + 5, GT[2]]], [[GT[0] + 4, GT[1] + 3, GT[2] + 18], [GT[0], GT[1] + 6, GT[2]]], 42, 40), aperture: 0, bloom: 0.9,
  actors: { grim: grim([GT[0], TOWER[2] - 7, GT[2]], 0, { faces: [[0, 'smug']], keys: K({ RightArm: [-0.4, 0, 0.1], LeftArm: [-0.3, 0, 0.1], Head: [0.25, 0, 0] }), propRot: [1.3, 0, 0] }) } });
shot(B('powerful'), { set: 'city', cam: orb(L(16) - B('powerful'), [GT[0], GT[1] + 7.2, GT[2]], -0.3, 0.2, -0.15, -0.05, 6.5, 5.2, 38, 34), aperture: 0.0014, focus: 'grim', bloom: 0.9,
  actors: { grim: grim([GT[0], TOWER[2] - 7, GT[2]], 0, { faces: [[0, 'evil']], keys: K({ RightArm: [-1.7, 0, -0.1], Head: [0.1, 0, 0] }) }) },
  S: (S, t, lt) => { S.arcs = [0, 1, 2].map(i => ({ from: add3(GT, [-1.9, 8.2, 2.2]), to: add3(GT, [-1.9 + Math.cos(i * 2 + lt * 3) * 1.6, 8.2 + Math.sin(i * 2 + lt * 3) * 1.6, 2.6]), seed: i, jag: 1 })); } });

// ===== 16-17. back in the hall: he looked at my stick and stopped smiling: "Burn that stick, boy." =====
shot(L(16), { set: 'hall', cam: cam(B('stopsmile') - L(16), [[SP[0] - 2.5, 5.2, SP[2] + 4], [0, 7.5, -44]], [[SP[0] - 2.2, 5.6, SP[2] + 2.6], [0, 8.0, -44]], 34, 28), aperture: 0.001, focus: 'grim',
  actors: { hero: heroStick([SP[0] + 0.5, 0, SP[2] + 0.5], PI, { faces: [[0, 'sad']], keys: K({ RightArm: [-1.0, 0, 0.2] }), propRot: [0.8, 0, 0] }), grim: grim(STAGE_G, 0, { faces: [[0, 'smug']], keys: K({ Head: [0.3, 0, 0] }) }) }, extras: hallCrowd('watch') });
shot(B('stopsmile'), { set: 'hall', cam: cam(L(17) - B('stopsmile'), [[0.6, 8.7, -38.5], [0, 8.3, -44.5]], [[0.5, 8.5, -39.8], [0, 8.4, -44.5]], 36, 32), aperture: 0.0018, focus: 'grim',
  actors: { grim: grim(STAGE_G, 0, { faces: [[0, 'smug'], [0.4, 'fierce']], keys: K({ Head: [0.3, 0, 0] }) }) } });
shot(L(17), { set: 'hall', cam: cam(1.15, [[2.5, 6.5, -35], [0, 8.2, -44.5]], [[2.0, 6.2, -37], [0, 8.0, -44.5]], 40, 36), aperture: 0.0012, focus: 'grim', bloom: 0.9,
  actors: { grim: grim(STAGE_G, 0, { faces: [[0, 'evil']], keys: K({ RightArm: [-1.55, 0.15, 0], Head: [0.15, 0, 0] }) }) },
  S: (S, t, lt) => { S.arcs = [0, 1].map(i => ({ from: [-1.9, 9.2, -40.5], to: [-1.9 + Math.cos(i * 3 + lt * 5), 9.2 + Math.sin(i * 3 + lt * 5), -40], seed: i * 5, jag: 1 })); } });
shot(L(17) + 1.15, { set: 'hall', cam: cam(L(18) - L(17) - 1.15, [[SP[0] + 0.6, 5.3, SP[2] - 3.4], [SP[0] + 0.5, 4.9, SP[2] + 0.5]], [[SP[0] + 0.5, 5.0, SP[2] - 2.6], [SP[0] + 0.5, 4.8, SP[2] + 0.5]], 36, 32), aperture: 0.002, focus: 'hero',
  actors: { hero: heroStick([SP[0] + 0.5, 0, SP[2] + 0.5], PI, { faces: [[0, 'shocked']], keys: K(HUG), propRot: [1.0, 0, 0] }) } });

// ===== 18. but I didn't. it felt warm. like it was alive =====
shot(L(18), { set: 'hall', cam: orb(B('alive') - L(18), [HERO_H[0], 4.6, HERO_H[2] + 20], PI + 0.6, PI + 0.2, 0.05, 0.1, 5.5, 4.4, 36, 34), aperture: 0.0018, focus: 'hero', hemi: 0.6,
  actors: { hero: heroStick([HERO_H[0], 0, HERO_H[2] + 20], PI, { faces: [[0, 'determined'], [1.2, 'curious']], keys: K(HUG), propRot: [1.0, 0, 0] }) }, S: (S) => { S.hallLights = 0.4; } });
shot(B('alive'), { set: 'hall', cam: cam(L(19) - B('alive'), [[HERO_H[0] + 1.2, 5.6, HERO_H[2] + 20 - 5.5], [HERO_H[0] - 0.2, 3.8, HERO_H[2] + 19.8]], [[HERO_H[0] + 0.9, 5.0, HERO_H[2] + 20 - 4.5], [HERO_H[0] - 0.2, 3.8, HERO_H[2] + 19.8]], 40, 36), aperture: 0.0015, focus: 'hero', hemi: 0.6,
  actors: { hero: heroStick([HERO_H[0], 0, HERO_H[2] + 20], PI, { faces: [[0, 'curious']], keys: K(HUG), propRot: [1.0, 0, 0] }) }, S: (S, t, lt) => { S.hallLights = 0.4; S.stickGlow = 0.3 + 0.6 * Math.max(0, Math.sin(lt * 5.5)) ** 4; } });

// ===== 19. the next morning: a duel against Draven =====
shot(L(19), { set: 'arena', cam: cam(B('against') - L(19), [[AX + 70, 50, 80], [AX, 0, 0]], [[AX + 45, 30, 55], [AX, 2, 0]], 46, 44), aperture: 0, bloom: 0.6,
  actors: { hero: heroStick(AH, PI, { faces: [[0, 'worried']] }), draven: { pos: AD, rotY: 0, faces: [[0, 'cocky']], prop: 'blackWand', keys: K() }, grim: grim(ABOX, PI, { faces: [[0, 'smug']] }) }, extras: arenaCrowd('watch') });
shot(B('against'), { set: 'arena', cam: cam(L(20) - B('against'), [[AX - 5, 3.5, -2], [AX, 4.5, -13]], [[AX - 3.5, 4.2, -5], [AX, 5, -13]], 40, 36), aperture: 0.001, focus: 'draven',
  actors: { draven: { pos: AD, rotY: 0, faces: [[0, 'cocky']], prop: 'blackWand', keys: [{ t: 0, RightArm: [-1.2, 0, 0.3] }, { t: 0.4, RightArm: [-1.6, 0.6, 0.3] }, { t: 0.8, RightArm: [-1.2, -0.4, 0.3] }] } }, extras: arenaCrowd('watch') });
// ===== 20. he had never lost a duel =====
shot(L(20), { set: 'arena', cam: orb(L(21) - L(20), [AX, 5.2, -13], -0.5, 0.2, 0.05, 0.1, 6, 5, 38, 36), aperture: 0.0014, focus: 'draven', bloom: 0.8,
  actors: { draven: { pos: AD, rotY: 0, faces: [[0, 'cocky']], prop: 'blackWand', keys: K({ RightArm: [-1.3, 0, 0.6], Head: [-0.1, 0, 0] }) } },
  S: (S, t, lt) => { S.arcs = [0, 1, 2].map(i => ({ from: [AX + 0.3, 3.9, -11.2], to: [AX + Math.cos(i * 2.1 + lt * 4) * 2, 4 + Math.sin(i * 2.1 + lt * 4) * 2, -11], seed: i * 3, jag: 1 })); } });

// ===== 21. he fired first: a ball of red lightning the size of a car =====
const ballAt = k => [AX + 1.5, lerp(6.5, 4.2, k), lerp(-11, AH[2] - 0.5, k)];
shot(L(21), { set: 'arena', cam: cam(B('ball') - L(21), [[AX + 4, 3, -5], [AX, 5, -13]], [[AX + 3, 2.6, -7], [AX, 5.5, -13]], 44, 40), aperture: 0,
  actors: { draven: { pos: AD, rotY: 0, faces: [[0, 'evil']], prop: 'blackWand', keys: [{ t: 0, ...OVER }, { t: 0.7, ...AIM, e: 'back' }] } }, extras: arenaCrowd('watch'),
  S: (S, t, lt) => { S.bolts = [{ p: [AX + 1.5, lerp(8.5, 6.5, ramp(lt, 0.5, 0.8)), lerp(-13, -11, ramp(lt, 0.5, 0.8))], size: 0.2 + ramp(lt, 0, 0.8) * 1.4, col: '#ff2828' }]; } });
shot(B('ball'), { set: 'arena', cam: cam(L(22) - B('ball'), [[AX - 6, 3, 20], [AX, 5, -6]], [[AX - 5, 3.5, 18], [AX, 5, 4]], 46, 42), aperture: 0, bloom: 1.0,
  actors: { hero: heroStick(AH, PI, { faces: [[0, 'scared']], keys: K(GUARD), propRot: [1.9, 0, 0] }), draven: { pos: AD, rotY: 0, faces: [[0, 'evil']], prop: 'blackWand', keys: K(AIM) } }, extras: arenaCrowd('watch'),
  S: (S, t, lt) => { const k = ramp(lt, 0, 3.2) * 0.25; S.bolts = [{ p: ballAt(k), size: 1.6 + Math.sin(lt * 20) * 0.1, col: '#ff2828' }]; S.arcs = [0, 1, 2, 3].map(i => ({ from: ballAt(k), to: add3(ballAt(k), [Math.cos(i * 1.6 + lt * 7) * 4, Math.sin(i * 1.6 + lt * 7) * 4, 0]), seed: i * 7, jag: 1.2 })); } });

// ===== 22. I waved my stick: one tiny spark. the crowd laughed again =====
shot(L(22), { set: 'arena', cam: cam(B('spark') - L(22), [[AX - 2, 5.2, 7.5], [AX + 0.5, 4.5, 13]], [[AX - 1.5, 5.0, 8.6], [AX + 0.6, 4.6, 13]], 38, 34), aperture: 0.0016, focus: 'hero',
  actors: { hero: heroStick(AH, PI, { faces: [[0, 'determined']], keys: [{ t: 0, RightArm: [-1.0, 0, 0.3] }, { t: 0.35, RightArm: [-1.7, 0.5, 0.0] }, { t: 0.7, RightArm: [-1.4, -0.5, 0.1] }] }) },
  S: (S, t, lt) => { const k = 0.25 + lt * 0.02; S.bolts = [{ p: ballAt(k), size: 1.6, col: '#ff2828' }]; } });
shot(B('spark'), { set: 'arena', cam: cam(B('laughed') - B('spark'), [[AX - 0.5, 4.6, 9.6], [AX + 1.5, 4.0, 11]], [[AX - 0.3, 4.4, 10.0], [AX + 1.5, 4.0, 11]], 32, 28), aperture: 0.003, focus: [AX + 1.5, 4.0, 11],
  actors: { hero: heroStick(AH, PI, { faces: [[0, 'worried']], keys: K({ RightArm: [-1.55, 0, 0.0] }) }) },
  S: (S, t, lt) => { S.bursts = [{ p: [AX + 1.5, 4.0, 10.6], k: ramp(lt, 0.15, 0.9), n: 6, col: '#ffd060', spread: 0.5, grav: 1.2, bright: 1.5 }]; } });
shot(B('laughed'), { set: 'arena', cam: cam(L(23) - B('laughed'), [[AX + 10, 6, 14], [AX + 2, 10, 46]], [[AX + 8, 7, 20], [AX, 11, 46]], 46, 40), aperture: 0,
  actors: { grim: grim(ABOX, PI, { faces: [[0, 'evillaugh']], keys: K({ LeftArm: [-0.6, 0, -0.6], RightArm: [-0.6, 0, 0.6] }), extra: laughing }) }, extras: arenaCrowd('laugh'), S: (S) => { S.cheer = 0.3; } });

// ===== 23. the blast slammed into me and threw me across the arena =====
shot(L(23), { set: 'arena', cam: cam(B('threw') - L(23), [[AX - 7, 3, 6], [AX, 4, 12]], [[AX - 8, 3.5, 4], [AX, 4, 14]], 44, 50), aperture: 0, bloom: 1.0,
  actors: { hero: heroStick(AH, PI, { faces: [[0, 'scared']], keys: K(GUARD), propRot: [1.9, 0, 0] }) },
  S: (S, t, lt) => { const k = lerp(0.3, 1, ramp(lt, 0, 0.2)); if (lt < 0.2) S.bolts = [{ p: ballAt(k), size: 1.6, col: '#ff2828' }]; S.booms = [{ p: [AX, 4.5, AH[2] - 0.5], k: ramp(lt, 0.15, 1.2), size: 9, col: '#ff5040' }];
    S.bigBursts = [{ p: [AX, 4.5, AH[2] - 0.5], k: ramp(lt, 0.15, 1.3), n: 200, col: '#ff5040', spread: 10 }]; } });
shot(B('threw'), { set: 'arena', cam: cam(L(24) - B('threw'), [[AX + 14, 4, 12], [AX, 4, 18]], [[AX + 13, 3, 16], [AX, 2, 23]], 50, 46), aperture: 0,
  actors: { hero: { pos: AH, path: { p: [AX, 0, 24.5], from: 0, to: 0.9, e: 'out', arc: 5 }, rotY: PI, faces: [[0, 'scared']], prop: 'stick', keys: [{ t: 0, Torso: [-0.6, 0, 0], RightArm: [-2.5, 0, -0.6], LeftArm: [-2.5, 0, 0.6], LeftLeg: [-1, 0, 0], RightLeg: [-0.6, 0, 0], rotX: -0.6 }, { t: 0.9, rotX: -1.45, y: 0.6, Torso: [0, 0, 0], RightArm: [-2.8, 0, -0.4], LeftArm: [-2.8, 0, 0.4], e: 'out' }, { t: 1.3, rotX: -1.5, y: 0.6, RightArm: [-2.9, 0, -0.5], LeftArm: [-2.9, 0, 0.5] }] } },
  extras: arenaCrowd('watch'), S: (S, t, lt) => { S.bursts = [{ p: [AX, 0.5, 24.5], k: ramp(lt, 0.9, 1.7), n: 120, col: '#c8b8a0', spread: 4, up: 1, bright: 0.5 }]; } });

// ===== 24. Draven raised his wand for the final blast =====
shot(L(24), { set: 'arena', cam: cam(B('raise2') + 1.0 - L(24), [[AX + 5, 2.5, -1], [AX, 8, -9]], [[AX + 6, 2.8, 0], [AX, 10, -9]], 50, 54), aperture: 0, bloom: 1.0,
  actors: { draven: { pos: [AX, 0, -9], rotY: 0, faces: [[0, 'evil']], prop: 'blackWand', keys: [{ t: 0, ...AIM }, { t: 0.6, ...OVER }] } },
  S: (S, t, lt) => { const tip = [AX - 0.2, 11.5, -9.2]; S.arcs = Array.from({ length: 8 }, (_, i) => ({ from: tip, to: add3(tip, [Math.cos(i * 0.8 + lt * 3) * 5, Math.sin(i * 1.3) * 3, Math.sin(i * 0.8 + lt * 3) * 5]), seed: i * 3, jag: 1 })); S.bolts = [{ p: tip, size: 0.3 + ramp(lt, 0.4, 2.0) * 1.5, col: '#ff2828' }]; } });
shot(L(24) + 1.0, { set: 'arena', cam: cam(L(25) - L(24) - 1.0, [[AX + 7, 7, 19], [AX, 0.8, 25]], [[AX + 6, 6, 20], [AX, 0.8, 25]], 42, 38), aperture: 0.0014, focus: 'hero',
  actors: { hero: { pos: [AX, 0.6, 25], rotY: PI, faces: [[0, 'scared']], prop: 'stick', keys: K({ rotX: -1.5, RightArm: [-2.9, 0, -0.5], LeftArm: [-2.9, 0, 0.5], Head: [0.9, 0, 0] }) } } });

// ===== 25. I grabbed my stick with both hands and screamed: a blast of golden light knocked Draven out of the arena =====
const HB = [AX, 0, 22];
shot(L(25), { set: 'arena', cam: cam(B('scream') - L(25), [[AX + 2.5, 2.6, 17.6], [AX, 3.6, 22]], [[AX + 2.0, 3.0, 18.6], [AX, 4.0, 22]], 40, 36), aperture: 0.0014, focus: 'hero',
  actors: { hero: heroStick(HB, PI, { faces: [[0, 'determined']], keys: [{ t: 0, y: -2.2, Torso: [0.6, 0, 0], LeftLeg: [-1.2, 0, 0], RightLeg: [0.3, 0, 0], ...BOTH }, { t: 0.9, ...BOTH }] }) } });
shot(B('scream'), { set: 'arena', cam: cam(B('blast') + 0.95 - B('scream'), [[AX + 0.5, 5.0, 18.6], [AX, 4.8, 22]], [[AX + 0.3, 4.9, 19.4], [AX, 4.8, 22]], 36, 32), aperture: 0.002, focus: 'hero', bloom: 1.1,
  actors: { hero: heroStick(HB, PI, { faces: [[0, 'fierce']], keys: K({ ...BOTH, Head: [-0.15, 0, 0] }), extra: shaking(0.03) }) },
  S: (S, t, lt) => { S.bursts = [{ p: [AX, 3.4, 19.6], k: (lt * 0.9) % 1, n: 160, col: '#ffd060', spread: 3 }]; S.arcs = [0, 1, 2, 3].map(i => ({ from: [AX, 3.4, 19.6], to: [AX + Math.cos(i * 1.6 + lt * 6) * 2.5, 3.4 + Math.sin(i * 1.6 + lt * 6) * 2.5, 19.6], col: '#ffd060', seed: i, jag: 1 })); } });
shot(B('blast') + 0.95, { set: 'arena', cam: cam(B('knocked') - B('blast') - 0.95, [[AX + 18, 6, 4], [AX, 4, 0]], [[AX + 22, 8, 0], [AX, 4, -4]], 56, 60), aperture: 0, bloom: 0.6,
  actors: { hero: heroStick(HB, PI, { faces: [[0, 'fierce']], keys: K(BOTH) }), draven: { pos: AD, rotY: 0, faces: [[0, 'shocked']], prop: 'blackWand', keys: K(AIM) } }, extras: arenaCrowd('silent'),
  S: (S, t, lt) => { S.beams = [{ from: [AX, 3.4, 19.4], to: [AX + 1.5, 5, -11], width: 1.2, col: '#ffcf50', k: ramp(lt, 0, 0.3) }, { from: [AX + 1.5, 5, -11], to: [AX + 0.5, 4, lerp(-11, 5, ramp(lt, 0, 1.2))], width: 1.2, col: '#ff3030', k: 1, o: 1 - ramp(lt, 0.6, 1.2) }];
    S.booms = [{ p: [AX + 0.8, 4.5, lerp(-2, -10, ramp(lt, 0, 1.2))], k: (lt * 2) % 1, size: 4, col: '#ffcf50' }]; S.bursts = [{ p: [AX + 0.8, 4.5, -5], k: (lt * 1.3) % 1, n: 110, col: '#ffe080', spread: 6 }]; } });
shot(B('knocked'), { set: 'arena', cam: cam(L(26) - B('knocked'), [[AX + 26, 10, -6], [AX, 6, -16]], [[AX + 30, 14, -14], [AX, 12, -38]], 50, 54), aperture: 0, bloom: 1.0,
  actors: { draven: { pos: AD, path: { p: [AX, 6, -58], from: 0, to: 1.4, e: 'out', arc: 14 }, rotY: 0, faces: [[0, 'shocked']], prop: 'blackWand', keys: K({ rotX: 0.9, RightArm: [-2.6, 0, -0.6], LeftArm: [-2.6, 0, 0.6], LeftLeg: [-0.8, 0, 0], Torso: [0.4, 0, 0] }), extra: (t, p) => { p.rotX += t * 3; } } },
  extras: arenaCrowd('silent'), S: (S, t, lt) => { S.beams = [{ from: [AX, 3.4, 19.4], to: [AX, 5, -14 - lt * 20], width: 2.2 * (1 - ramp(lt, 0.4, 1.2)), col: '#ffcf50', k: 1, o: 1 - ramp(lt, 0.4, 1.2) }]; S.bigBursts = [{ p: [AX, 5, -13], k: ramp(lt, 0, 1.4), n: 200, col: '#ffd060', spread: 12 }]; } });

// ===== 26. total silence; Pip started cheering; then everyone did =====
shot(L(26), { set: 'arena', cam: cam(B('pipcheer') - L(26), [[AX + 4, 7, 6], [AX + 2, 10, 46]], [[AX + 3, 7.5, 9], [AX + 1, 11, 46]], 40, 36), aperture: 0,
  actors: { grim: grim(ABOX, PI, { faces: [[0, 'shocked']], keys: K({ RightArm: [-1.8, 0, 0.3], LeftArm: [-1.8, 0, -0.3] }) }) }, extras: arenaCrowd('silent') });
shot(B('pipcheer'), { set: 'arena', cam: cam(B('everyone') - B('pipcheer'), [[PIP_A[0] - 2, 6.5, PIP_A[2] - 6], [PIP_A[0], 6.2, PIP_A[2]]], [[PIP_A[0] - 1.6, 6.3, PIP_A[2] - 4.6], [PIP_A[0], 6.4, PIP_A[2]]], 40, 36), aperture: 0.0015, focus: 'pip',
  actors: { pip: { pos: PIP_A, rotY: yawTo(PIP_A, [AX, 0, 0]), faces: [[0, 'cheer']], keys: K(ARMS_UP), prop: 'silverWand', extra: jumping(7) } }, extras: arenaCrowd('silent'),
  S: (S, t, lt) => { S.bursts = [{ p: add3(PIP_A, [-1.5, 8, 0]), k: (lt * 0.8) % 1, n: 100, col: '#e0f0ff', spread: 3 }]; } });
shot(B('everyone'), { set: 'arena', cam: orb(L(27) - B('everyone'), [AX, 4.5, 22], PI + 0.7, PI - 0.4, 0.05, 0.25, 8, 13, 46, 52), aperture: 0, bloom: 0.9,
  actors: { hero: heroStick(HB, PI, { faces: [[0, 'starry']], keys: K({ RightArm: [-0.2, 0, -2.6], LeftArm: [-0.3, 0, 0.4], Head: [-0.25, 0, 0] }), propRot: [0, 0, 0] }), pip: { pos: PIP_A, rotY: yawTo(PIP_A, HB), faces: [[0, 'cheer']], keys: K(ARMS_UP), prop: 'silverWand', extra: jumping(7) } },
  extras: arenaCrowd('cheer'), S: (S, t, lt) => { S.cheer = 1; S.bursts = [{ p: [AX, 9, 22], k: (lt * 0.7) % 1, n: 200, col: '#ffd060', spread: 6, up: 2 }]; } });

// ===== 27. that night, Grimvale called me to the Forbidden Library. alone =====
const TOP = [LX, LIB.top, -20];
shot(L(27), { set: 'lib', cam: cam(B('alone') - L(27), [[LX + 8, LIB.top + 4, -4], [LX, LIB.top + 4, -22]], [[LX + 5, LIB.top + 4.5, -8], [LX, LIB.top + 5, -22]], 44, 40), aperture: 0,
  actors: { hero: { ...walkTo([LX, LIB.top, -23], [LX, LIB.top, -17], 0, 2.0), faces: [[0, 'worried']], prop: 'stick', propRot: [0.2, 0, 0] } }, S: (S) => { S.libMove = 0; } });
shot(B('alone'), { set: 'lib', cam: cam(L(28) - B('alone'), [[LX + 1.5, LIB.top + 4.9, -13.2], [LX, LIB.top + 4.7, -16.6]], [[LX + 1.3, LIB.top + 4.8, -13.9], [LX, LIB.top + 4.7, -16.6]], 36, 32), aperture: 0.002, focus: 'hero',
  actors: { hero: heroStick([LX, LIB.top, -16.6], 0, { faces: [[0, 'scared']], keys: K(HUG), propRot: [1.0, 0, 0] }) } });

// ===== 28. a maze of floating staircases above a bottomless pit of darkness =====
shot(L(28), { set: 'lib', cam: cam(B('pit') - L(28), [[LX + 34, LIB.top + 16, 30], [LX - 6, 36, -8]], [[LX + 26, LIB.top + 4, 22], [LX - 8, 28, -10]], 52, 56), aperture: 0, bloom: 0.8 });
shot(B('pit'), { set: 'lib', cam: cam(L(29) - B('pit'), [[LX + 0.5, LIB.top + 10, -7], [LX - 4, 0, -2]], [[LX + 0.4, LIB.top + 4, -7], [LX - 4, -20, -2]], 60, 70), aperture: 0, bloom: 0.8 });

// ===== 29. the second I stepped in, the stairs started moving =====
shot(L(29), { set: 'lib', cam: cam(B('moving') - L(29), [[LX + 4, LIB.top + 2.5, -10], [LX, LIB.top, -15]], [[LX + 3.5, LIB.top + 2.0, -11], [LX, LIB.top - 0.5, -14]], 44, 40), aperture: 0.001, focus: 'hero',
  actors: { hero: { ...walkTo([LX, LIB.top, -17], stepAt(0, 0, 0), 0, 0.7), faces: [[0, 'worried']], prop: 'stick', propRot: [0.2, 0, 0] } } });
shot(B('moving'), { set: 'lib', cam: cam(L(30) - B('moving'), [[LX + 22, LIB.top + 6, 14], [LX - 4, 50, -4]], [[LX + 26, LIB.top + 2, 8], [LX - 6, 46, -6]], 50, 52), aperture: 0, bloom: 0.8,
  actors: { hero: { posF: onStep(0, 0, B('moving'), 1), rotY: 0, faces: [[0, 'scared']], prop: 'stick', keys: K({ RightArm: [-0.4, 0, -0.9], LeftArm: [-0.4, 0, 0.9] }) } } });

// ===== 30. one step vanished under my foot. then another. I jumped from staircase to staircase as they spun and flipped =====
shot(L(30), { set: 'lib', camF: (lt) => { const p = stepAt(0, 2, B('vanish') + lt, 1); return { pos: [p[0] + 3.2, p[1] + 1.6, p[2] + 2.5], look: [p[0], p[1] + 0.4, p[2] - 0.3], fov: 44 }; }, aperture: 0.0012,
  actors: { hero: { posF: (lt) => { const p = stepAt(0, 2, B('vanish') + lt, 1); if (lt > 0.5) p[1] -= ease.in(ramp(lt, 0.5, 0.75)) * 0.6; return p; }, rotY: 0, faces: [[0, 'neutral'], [0.5, 'shocked']], prop: 'stick', keys: [{ t: 0 }, { t: 0.55, LeftLeg: [-0.9, 0, 0], RightArm: [-0.4, 0, -1.6], LeftArm: [-0.4, 0, 1.6], Torso: [0.3, 0, 0] }] } },
  S: (S, t, lt) => { S.vanish = lt < 0.5 ? 1 : 2; S.bursts = [{ p: stepAt(0, 1, t, 1), k: ramp(lt, 0.5, 1.2), n: 60, col: '#c8a8ff', spread: 2, grav: 4 }]; } });
shot(B('another'), { set: 'lib', camF: (lt) => { const p = stepAt(0, 3, B('another') + lt, 1); return { pos: [p[0] - 4, p[1] - 1.5, p[2] + 1], look: [p[0], p[1] + 1.5, p[2]], fov: 46 }; }, aperture: 0,
  actors: { hero: { posF: onStep(0, 3, B('another'), 1), rotY: 0, faces: [[0, 'scared']], prop: 'stick', keys: K({ RightArm: [-0.4, 0, -1.6], LeftArm: [-0.4, 0, 1.6] }) } },
  S: (S, t, lt) => { S.vanish = 3; S.bursts = [{ p: stepAt(0, 2, t, 1), k: ramp(lt, 0, 0.6), n: 60, col: '#c8a8ff', spread: 2, grav: 4 }]; } });
const jumpF = (f0, i0, f1, i1, t0, dur, arc = 4) => lt => { const k = ease.io(ramp(lt, 0, dur)); const a = stepAt(f0, i0, t0 + lt, 1), b = stepAt(f1, i1, t0 + lt, 1); return [lerp(a[0], b[0], k), lerp(a[1], b[1], k) + Math.sin(PI * k) * arc, lerp(a[2], b[2], k)]; };
shot(B('jump'), { set: 'lib', cam: cam(B('spun') - B('jump'), [[LX + 12, 66, 18], [LX - 6, 58, 2]], [[LX + 6, 62, 22], [LX - 12, 54, 6]], 50, 50), aperture: 0,
  actors: { hero: { posF: jumpF(0, 6, 1, 1, B('jump'), 1.1, 5), rotY: -PI / 2 - 0.6, faces: [[0, 'fierce']], prop: 'stick', keys: [{ t: 0, LeftLeg: [-1.2, 0, 0], RightLeg: [0.6, 0, 0], RightArm: [-2.2, 0, -0.5], LeftArm: [0.5, 0, 0.5] }, { t: 1.1, LeftLeg: [-0.3, 0, 0], RightLeg: [0.2, 0, 0], RightArm: [-0.4, 0, -1.2], LeftArm: [-0.4, 0, 1.2] }] } },
  S: (S) => { S.vanish = 3; } });
shot(B('spun'), { set: 'lib', camF: (lt) => { const p = stepAt(2, 2, B('spun') + lt, 1, Math.min(lt, 0.9) * 2.0); return { pos: [p[0] + 9, p[1] + 3, p[2] + 6], look: [p[0], p[1] + 1, p[2]], fov: 48 }; }, aperture: 0, roll: [0, 0.25],
  actors: { hero: { posF: jumpF(1, 4, 2, 2, B('spun'), 0.8, 3), rotY: PI, faces: [[0, 'scared']], prop: 'stick', keys: K({ LeftLeg: [-1.0, 0, 0], RightArm: [-2.0, 0, -0.6], LeftArm: [-0.4, 0, 1.4] }) } },
  S: (S, t, lt) => { S.vanish = 3; S.libSpin = [0, Math.sin(lt * 3) * 0.6, lt * 2.0, 0, 0]; S.libFlip = [0, 0, Math.sin(lt * 2) * 0.4, 0, 0]; } });

// ===== 31. books flew off the shelves and snapped at me like angry birds =====
shot(L(31), { set: 'lib', camF: (lt) => { const p = stepAt(3, 2, L(31) + lt, 1); return { pos: [p[0] - 7, p[1] + 3, p[2] + 7], look: [p[0], p[1] + 3, p[2]], fov: 50 }; }, aperture: 0,
  actors: { hero: { posF: onStep(3, 2, L(31), 1), rotY: PI / 2, faces: [[0, 'shocked']], prop: 'stick', keys: K(GUARD) } },
  S: (S, t, lt) => { const p = stepAt(3, 2, t, 1); S.books = { c: [lerp(p[0] - 20, p[0], ramp(lt, 0, 1.0)), p[1] + 4, lerp(p[2] + 20, p[2], ramp(lt, 0, 1.0))], target: [p[0], p[1] + 4, p[2]], attack: lt > 0.9 }; S.vanish = 3; } });
shot(B('bsnap'), { set: 'lib', camF: (lt) => { const k = ramp(lt, 0, L(32) - B('bsnap')); const p = stepAt(3, Math.round(lerp(3, 8, k)), B('bsnap') + lt, 1); return { pos: [p[0] + 5, p[1] + 3, p[2] + 5], look: [p[0], p[1] + 3.5, p[2]], fov: 46 }; }, aperture: 0.0008, focus: 'hero',
  actors: { hero: { posF: (lt) => { const k = ramp(lt, 0, L(32) - B('bsnap')); const a = stepAt(3, 3, B('bsnap') + lt, 1), b = stepAt(3, 8, B('bsnap') + lt, 1); return [lerp(a[0], b[0], k), lerp(a[1], b[1], k), lerp(a[2], b[2], k)]; }, rotY: PI / 2, faces: [[0, 'scared']], prop: 'stick', keys: K({ ...GUARD }), extra: run(14, 0.8) } },
  S: (S, t, lt) => { const k = ramp(lt, 0, L(32) - B('bsnap')); const a = stepAt(3, 3, t, 1), b = stepAt(3, 8, t, 1); const p = [lerp(a[0], b[0], k), lerp(a[1], b[1], k) + 4, lerp(a[2], b[2], k)]; S.books = { c: p, target: p, attack: true }; S.vanish = 3; } });

// ===== 32. at the very bottom of the maze, a glowing book lay open on a stone table =====
shot(L(32), { set: 'lib', key: 2.5, exposure: 0.95, cam: cam(B('gbook') - L(32), [[LX + 8, 3, 14], [LX + 2, 4, 1]], [[LX + 6, 3.5, 12], [LX + 1, 3, 2]], 46, 44), aperture: 0, bloom: 0.8,
  actors: { hero: { pos: stepAt(4, 9, 0), path: { p: [LX + 1.5, 0, 4.5], from: 0, to: 0.7, e: 'in', arc: 2 }, rotY: PI, faces: [[0, 'determined']], prop: 'stick', keys: [{ t: 0, RightArm: [-0.4, 0, -1.4], LeftArm: [-0.4, 0, 1.4] }, { t: 0.75, y: -1.6, Torso: [0.5, 0, 0], LeftLeg: [-1.2, 0, 0], RightLeg: [-0.4, 0, 0] }, { t: 1.3, y: 0 }] } },
  S: (S, t, lt) => { S.bursts = [{ p: [LX + 1.5, 0.3, 4.5], k: ramp(lt, 0.7, 1.3), n: 80, col: '#c8b8a0', spread: 3, flat: true, bright: 0.5 }]; } });
shot(B('gbook'), { set: 'lib', key: 2.5, exposure: 0.95, cam: cam(L(33) - B('gbook'), [[LX, 8, 6], [LX, 4.3, 0]], [[LX, 7.2, 3.8], [LX, 4.3, 0]], 44, 40), aperture: 0.001, focus: [LX, 4.3, 0], bloom: 1.0,
  S: (S, t, lt) => { S.bursts = [{ p: [LX, 4.6, 0], k: (lt * 0.5) % 1, n: 120, col: '#ffe090', spread: 3, up: 2 }]; } });

// ===== 33. a picture of a staff made of living oak, full of light: the First Wand =====
shot(L(33), { set: 'lib', key: 2.5, exposure: 0.95, cam: cam(B('firstwand') - L(33), [[LX + 2.6, 7.4, 5.0], [LX - 0.5, 4.3, 0]], [[LX + 2.0, 6.8, 3.6], [LX - 0.9, 4.3, 0]], 42, 38), aperture: 0.001, focus: [LX - 0.9, 4.3, 0], bloom: 0.9,
  actors: { hero: heroStick([LX + 1.5, 0, 3.2], PI + 0.5, { faces: [[0, 'curious']], keys: K({ ...HUG, Head: [0.5, 0, 0] }), propRot: [1.0, 0, 0] }) } });
shot(B('firstwand'), { set: 'lib', key: 2.5, exposure: 0.95, cam: cam(L(34) - B('firstwand'), [[LX - 1.05, 6.6, 0.6], [LX - 1.05, 4.3, 0]], [[LX - 1.05, 6.0, 0.4], [LX - 1.05, 4.3, -0.1]], 40, 36), aperture: 0, bloom: 1.0 });

// ===== 34. under it, in big letters: snapped and lost, one hundred years ago =====
shot(L(34), { set: 'lib', cam: cam(B('snapped') - L(34), [[LX + 1.6, 6.2, 0.7], [LX + 1.0, 4.3, 0]], [[LX + 0.6, 6.2, 0.6], [LX + 1.0, 4.3, -0.1]], 40, 38), aperture: 0, bloom: 0.9 });
shot(B('snapped'), { set: 'lib', cam: cam(L(35) - B('snapped'), [[LX + 0.8, 6.4, -1.6], [LX + 1.5, 5.6, 3.2]], [[LX + 1.1, 6.1, -0.8], [LX + 1.5, 5.4, 3.2]], 36, 32), aperture: 0.0018, focus: 'hero', bloom: 0.8,
  actors: { hero: heroStick([LX + 1.5, 0, 3.2], PI, { faces: [[0, 'shocked']], keys: K({ ...HUG, Head: [0.3, 0, 0] }), propRot: [1.0, 0, 0] }) } });

// ===== 35. the crack on my stick matched the drawing perfectly =====
shot(L(35), { set: 'lib', cam: cam(B('matched') - L(35), [[LX + 1.8, 7.6, 2.6], [LX, 4.4, 0]], [[LX + 1.4, 7.0, 2.0], [LX - 0.2, 4.4, 0]], 44, 40), aperture: 0.0008, focus: [LX, 4.4, 0], bloom: 0.9,
  actors: { hero: heroStick([LX + 1.5, 0, 3.0], PI, { faces: [[0, 'curious']], keys: K({ RightArm: [-1.2, 0, 0.3], Head: [0.5, 0, 0] }), propRot: [0, 0, 0] }) } });
shot(B('matched'), { set: 'lib', cam: orb(L(36) - B('matched'), [LX + 0.6, 4.6, 1.0], 0.3, -0.3, 0.6, 0.55, 3.0, 2.4, 40, 36), aperture: 0.002, focus: [LX + 0.6, 4.6, 1.0], bloom: 1.1,
  actors: { hero: heroStick([LX + 1.5, 0, 3.0], PI, { faces: [[0, 'shocked']], keys: K({ RightArm: [-1.2, 0, 0.3], Head: [0.5, 0, 0] }), propRot: [0, 0, 0] }) },
  S: (S, t, lt) => { S.bursts = [{ p: [LX + 0.6, 4.6, 1.0], k: (lt * 0.8) % 1, n: 80, col: '#ffd060', spread: 1.5 }]; } });

// ===== 36. before I could run, the floor dropped away =====
shot(L(36), { set: 'lib', cam: cam(B('dropw') - L(36), [[LX + 6, 4, 10], [LX + 1.5, 3, 3]], [[LX + 7, 5, 12], [LX + 1.5, 2, 3]], 46, 50), aperture: 0,
  actors: { hero: heroStick([LX + 1.5, 0, 3.2], PI, { faces: [[0, 'scared']], keys: K({ RightArm: [-0.4, 0, -1.4], LeftArm: [-0.4, 0, 1.4], Head: [0.6, 0, 0] }), extra: shaking(0.05) }) },
  S: (S, t, lt) => { S.bursts = [{ p: [LX, 0.4, 0], k: (lt * 1.5) % 1, n: 160, col: '#a8a0b0', spread: 14, flat: true, up: 2, bright: 0.5 }]; } });
shot(B('dropw'), { set: 'lib', cam: cam(L(37) - B('dropw'), [[LX + 2, -14, 6], [LX + 1.5, 2, 3]], [[LX + 2, -30, 6], [LX + 1.5, -6, 3]], 56, 60), aperture: 0,
  actors: { hero: { pos: [LX + 1.5, 0, 3.2], posF: (lt) => [LX + 1.5, -ease.in(ramp(lt, 0.1, 1.2)) * 20, 3.2], rotY: PI, faces: [[0, 'scared']], prop: 'stick', keys: K({ RightArm: [-0.2, 0, -2.4], LeftArm: [-0.2, 0, 2.4] }), extra: fallP } } });

// ===== 37. I fell deep into the crystal caves under the city, and landed right in front of a dragon =====
shot(L(37), { set: 'cave', cam: cam(B('landed') - L(37), [[VX + 26, 14, 30], [VX, 30, 0]], [[VX + 20, 10, 24], [VX, 8, -4]], 52, 50), aperture: 0, bloom: 0.9,
  actors: { hero: { pos: [VX, 60, 0], posF: (lt) => [VX, Math.max(0.2, 60 - ease.in(ramp(lt, 0, B('landed') - L(37) + 0.2)) * 60), 0], rotY: 0.3, faces: [[0, 'scared']], prop: 'stick', keys: K({ RightArm: [-0.2, 0, -2.4], LeftArm: [-0.2, 0, 2.4] }), extra: fallP } },
  S: (S, t, lt) => { S.dragon = { ...dragonBase, neck: 0.2, eyes: 0, glow: 0.5, crouch: 0.6 }; S.debris = lt; } });
shot(B('landed'), { set: 'cave', cam: cam(B('dragon') - B('landed'), [[VX + 3, 1.4, 6], [VX, 1.5, 0]], [[VX + 2.6, 1.8, 5], [VX, 2.0, 0]], 46, 42), aperture: 0.001, focus: 'hero',
  actors: { hero: heroStick([VX, 0, 0], PI + 0.3, { faces: [[0, 'scared']], keys: [{ t: 0, y: -2.2, Torso: [0.6, 0, 0], LeftLeg: [-1.4, 0, 0], RightLeg: [0.4, 0, 0], RightArm: [-0.5, 0, -0.6], LeftArm: [-0.5, 0, 0.6] }, { t: 1.0, y: -1.8, Torso: [0.4, 0, 0], LeftLeg: [-1.2, 0, 0], RightLeg: [0.3, 0, 0], RightArm: [-0.5, 0, -0.6], LeftArm: [-0.5, 0, 0.6], Head: [-0.3, 0, 0] }] }) },
  S: (S, t, lt) => { S.dragon = { ...dragonBase, neck: 0.2, eyes: 0, glow: 0.5, crouch: 0.6 }; S.bursts = [{ p: [VX, 0.3, 0], k: ramp(lt, 0, 0.9), n: 100, col: '#b0a0c0', spread: 4, flat: true, bright: 0.5 }]; } });
shot(B('dragon'), { set: 'cave', cam: cam(L(38) - B('dragon'), [[VX - 4, 3, 5], [VX, 10, -27]], [[VX - 4.5, 2.6, 6], [VX, 14, -27]], 50, 54), aperture: 0, bloom: 0.9,
  actors: { hero: heroStick([VX, 0, 0], PI, { faces: [[0, 'shocked']], keys: K({ Head: [-0.4, 0, 0] }) }) }, S: (S) => { S.dragon = { ...dragonBase, neck: 0.4, eyes: 0.2, glow: 0.7 }; } });

// ===== 38. it was huge. purple scales. eyes like burning gold. smoke pouring from its nose =====
shot(L(38), { set: 'cave', cam: cam(B('eyes') - L(38), [[VX + 10, 1.0, 14], [VX, 14, -20]], [[VX + 14, 1.5, 12], [VX, 18, -22]], 58, 56), aperture: 0, bloom: 0.9,
  actors: { hero: heroStick([VX, 0, 0], PI, { faces: [[0, 'scared']], keys: K({ Head: [-0.5, 0, 0] }) }) }, S: (S, t, lt) => { S.dragon = { ...dragonBase, neck: 0.5 + lt * 0.05, eyes: 0.3, glow: 0.9, wing: 0.3 + lt * 0.1 }; } });
const dHead = (n = 0.5) => [VX, 25, -15];
shot(B('eyes'), { set: 'cave', cam: cam(B('smoke') - B('eyes'), [[VX + 5, 26, -2], [VX, 26, -14]], [[VX + 4, 26, -4], [VX, 26, -14]], 40, 36), aperture: 0, bloom: 0.9, bloomT: 1.0,
  S: (S, t, lt) => { S.dragon = { ...dragonBase, neck: 0.55, eyes: ramp(lt, 0.1, 0.8), glow: 1 }; } });
shot(B('smoke'), { set: 'cave', cam: cam(L(39) - B('smoke'), [[VX - 7, 22, -2], [VX, 25, -12]], [[VX - 6, 23, 0], [VX, 27, -12]], 44, 46), aperture: 0, bloom: 0.9,
  S: (S, t, lt) => { S.dragon = { ...dragonBase, neck: 0.55, eyes: 1, glow: 1 }; S.smoke = 1; } });

// ===== 39. it roared so loud the crystals cracked =====
shot(L(39), { set: 'cave', cam: cam(B('ccrack') - L(39), [[VX + 4, 18, 8], [VX, 24, -12]], [[VX + 6, 16, 12], [VX, 24, -12]], 50, 56), aperture: 0, bloom: 1.0,
  actors: { hero: heroStick([VX, 0, 0], PI, { faces: [[0, 'scared']], keys: K(GUARD), propRot: [1.9, 0, 0] }) },
  S: (S, t, lt) => { S.dragon = { ...dragonBase, neck: 0.75, head: 0.4, jaw: 0.75 * ramp(lt, 0, 0.3), eyes: 1, glow: 1.2, wing: 0.9, flap: 0.1 }; S.smoke = 0.6; } });
shot(B('ccrack'), { set: 'cave', cam: cam(L(40) - B('ccrack'), [[VX - 18, 6, 6], [VX - 28, 6, -12]], [[VX - 16, 5, 9], [VX - 30, 4, -14]], 50, 46), aperture: 0, bloom: 0.9,
  S: (S, t, lt) => { S.dragon = { ...dragonBase, neck: 0.75, jaw: 0.6, eyes: 1, glow: 1.2, wing: 0.9 }; S.cryFlash = bump(lt, 0, 0.6); S.bigBursts = [{ p: [VX - 28, 6, -12], k: ramp(lt, 0, 1.2), n: 300, col: '#c080ff', spread: 14, grav: 6 }, { p: [VX + 30, 6, -14], k: ramp(lt, 0.1, 1.3), n: 200, col: '#60d0ff', spread: 12, grav: 6, seed: 9 }]; } });

// ===== 40. I lifted my stick. my hand was shaking =====
shot(L(40), { set: 'cave', cam: cam(B('shake') - L(40), [[VX + 1.4, 6.5, 8], [VX + 0.4, 10, -20]], [[VX + 1.1, 6.0, 6.5], [VX + 0.3, 11, -20]], 50, 46), aperture: 0.0008, focus: 'hero',
  actors: { hero: heroStick([VX, 0, 0], PI, { faces: [[0, 'scared']], keys: [{ t: 0, RightArm: [-0.5, 0, 0] }, { t: 0.7, RightArm: [-1.9, 0, 0], Head: [-0.4, 0, 0] }] }) }, S: (S) => { S.dragon = { ...dragonBase, neck: 0.6, eyes: 1, glow: 1 }; } });
shot(B('shake'), { set: 'cave', cam: cam(L(41) - B('shake'), [[VX - 3.2, 6.2, 3.6], [VX - 1.2, 5.6, -1.2]], [[VX - 2.7, 6.0, 3.0], [VX - 1.2, 5.8, -1.2]], 44, 40), aperture: 0.0015, focus: 'hero', minD: 0,
  actors: { hero: heroStick([VX, 0, 0], PI, { faces: [[0, 'scared']], keys: K({ RightArm: [-1.9, 0, 0], Head: [-0.4, 0, 0] }), extra: shaking(0.06) }) }, S: (S) => { S.dragon = { ...dragonBase, neck: 0.6, eyes: 1, glow: 1 }; } });

// ===== 41. but the dragon didn't attack. it bowed. its huge head right in front of me =====
shot(L(41), { set: 'cave', cam: cam(B('bowed') - L(41), [[VX + 8, 4, 10], [VX, 10, -14]], [[VX + 9, 3, 11], [VX, 6, -10]], 50, 48), aperture: 0,
  actors: { hero: heroStick([VX, 0, 0], PI, { faces: [[0, 'scared']], keys: K({ RightArm: [-1.9, 0, 0], Head: [-0.3, 0, 0] }), extra: shaking(0.04) }) },
  S: (S, t, lt) => { const k = ease.io(ramp(lt, 0, 1.3)); S.dragon = { ...dragonBase, neck: lerp(0.6, -0.9, k), head: lerp(0, -0.6, k), crouch: k * 0.6, eyes: 1, glow: 1 }; } });
shot(B('bowed'), { set: 'cave', cam: cam(L(42) - B('bowed'), [[VX + 16, 3, -6], [VX, 3, -8]], [[VX + 15, 5, -2], [VX, 3, -8]], 50, 52), aperture: 0, bloom: 0.9,
  actors: { hero: heroStick([VX, 0, 0], PI, { faces: [[0, 'shocked']], keys: K({ RightArm: [-1.5, 0, 0] }) }) }, S: (S) => { S.dragon = { ...dragonBase, neck: -0.9, head: -0.6, crouch: 0.6, eyes: 1, glow: 1.1, wing: 0.4 }; } });

// ===== 42. the Grand Dragon only bows to one thing: the true owner of the First Wand =====
shot(L(42), { set: 'cave', cam: cam(B('owner') - L(42), [[VX - 1.0, 5.0, 4.0], [VX, 4.7, 0]], [[VX - 0.8, 4.9, 3.0], [VX, 4.7, 0]], 38, 34), aperture: 0.002, focus: 'hero', bloom: 0.9,
  actors: { hero: heroStick([VX, 0, 0], PI, { faces: [[0, 'starry']], keys: K({ RightArm: [-1.2, 0, 0.1], Head: [-0.1, 0, 0] }) }) }, S: (S) => { S.dragon = { ...dragonBase, neck: -0.9, head: -0.6, crouch: 0.6, eyes: 1, glow: 1.2 }; } });
shot(B('owner'), { set: 'cave', cam: orb(L(43) - B('owner'), [VX, 4, -3], 1.2, 1.9, 0.15, 0.25, 12, 11, 46, 46), aperture: 0, bloom: 0.9,
  actors: { hero: heroStick([VX, 0, 0], PI, { faces: [[0, 'starry']], keys: K({ RightArm: [-1.6, 0, 0.1] }) }) },
  S: (S, t, lt) => { S.dragon = { ...dragonBase, neck: -0.9, head: -0.6, crouch: 0.6, eyes: 1, glow: 1.4 }; S.bursts = [{ p: [VX - 1.5, 5, -2.5], k: (lt * 0.6) % 1, n: 120, col: '#ffd060', spread: 4 }]; } });

// ===== 43. then slow clapping echoed through the cave =====
shot(L(43), { set: 'cave', cam: cam(1.2, [[VX - 4, 4.5, 6], [VX + 6, 14, -6]], [[VX - 3.5, 4.2, 5], [VX + 10, 20, -6]], 46, 50), aperture: 0,
  actors: { hero: heroStick([VX, 0, 0], PI, { faces: [[0, 'shocked']], keys: [{ t: 0, Head: [0, 0, 0] }, { t: 0.6, Head: [-0.5, -0.8, 0] }] }) }, S: (S) => { S.dragon = { ...dragonBase, neck: -0.6, head: -0.4, crouch: 0.5, eyes: 1, glow: 1 }; } });
shot(L(43) + 1.2, { set: 'cave', cam: cam(L(44) - L(43) - 1.2, [[VX + 2, 6, 8], [VX, 18, -18]], [[VX + 3, 5, 10], [VX + 4, 22, -16]], 52, 54), aperture: 0,
  S: (S, t, lt) => { const k = ease.io(ramp(lt, 0, 1.0)); S.dragon = { ...dragonBase, neck: lerp(-0.6, 0.6, k), neckYaw: k * 0.5, head: 0, jaw: 0.25, crouch: 0.5 - k * 0.5, eyes: 1, glow: 1 }; S.smoke = 0.8; } });

// ===== 44. Grimvale floated down from the darkness, his eyes glowing red =====
shot(L(44), { set: 'cave', cam: cam(B('redeyes') - L(44), [[VX + 6, 6, 12], [VG[0], 20, VG[2]]], [[VX + 5, 4, 10], [VG[0], 9, VG[2]]], 50, 46), aperture: 0, bloom: 0.9,
  actors: { grim: grim([VG[0], 30, VG[2]], -PI / 2, { path: { p: VG, from: 0, to: 1.7, e: 'out' }, faces: [[0, 'evil']], prop: null, keys: K({ RightArm: [-1.3, 0, 0.3], LeftArm: [-1.3, 0, -0.3] }), extra: (t, p) => { clapping(4)(t, p); floatB(0.2)(t, p); } }), hero: heroStick(VH, PI / 2, { faces: [[0, 'scared']] }) },
  S: (S) => { S.dragon = { ...dragonBase, neck: 0.6, neckYaw: 0.5, eyes: 1, glow: 1, jaw: 0.3 }; } });
shot(B('redeyes'), { set: 'cave', cam: cam(L(45) - B('redeyes'), [[VG[0] - 4.8, VG[1] + 6.0, VG[2] + 0.6], [VG[0], VG[1] + 5.8, VG[2]]], [[VG[0] - 4.0, VG[1] + 5.8, VG[2] + 0.4], [VG[0], VG[1] + 5.8, VG[2]]], 34, 30), aperture: 0.002, focus: 'grim', bloom: 1.0,
  actors: { grim: grim(VG, -PI / 2, { faces: [[0, 'evil']], prop: null, keys: K({ RightArm: [-0.3, 0, 0.2], LeftArm: [-0.3, 0, -0.2] }), extra: floatB(0.15) }) } });

// ===== 45. "One hundred years ago, I snapped that wand, so no one could ever be stronger than me." =====
shot(L(45), { set: 'cave', cam: orb(B('isnap') - L(45), [VG[0], VG[1] + 5.2, VG[2]], -PI / 2 - 0.5, -PI / 2 - 0.2, 0.1, 0.05, 10, 8, 40, 38), aperture: 0.001, focus: 'grim',
  actors: { grim: grim(VG, -PI / 2, { faces: [[0, 'smug']], keys: K({ RightArm: [-0.6, 0, 0.3], Head: [-0.1, 0, 0] }), extra: floatB(0.15) }) } });
shot(B('isnap'), { set: 'cave', cam: cam(B('isnap') + 1.9 - B('isnap'), [[VG[0] - 7, VG[1] + 5.6, VG[2] + 3], [VG[0], VG[1] + 5.2, VG[2]]], [[VG[0] - 6, VG[1] + 5.4, VG[2] + 2], [VG[0], VG[1] + 5.2, VG[2]]], 40, 38), aperture: 0.001, focus: 'grim', bloom: 1.0,
  actors: { grim: grim(VG, -PI / 2, { faces: [[0, 'evil']], prop: null, keys: [{ t: 0, RightArm: [-1.6, 0, 0.5], LeftArm: [-1.6, 0, -0.5] }, { t: 0.6, RightArm: [-1.6, 0, 0.5], LeftArm: [-1.6, 0, -0.5] }, { t: 0.8, RightArm: [-1.3, 0, -0.2], LeftArm: [-1.3, 0, 0.2], e: 'back' }], extra: floatB(0.15) }) },
  S: (S, t, lt) => { S.bursts = [{ p: [VG[0] - 2.5, VG[1] + 4.5, VG[2]], k: ramp(lt, 0.7, 1.6), n: 120, col: '#ff3030', spread: 3 }]; S.arcs = lt > 0.7 && lt < 1.3 ? [0, 1, 2].map(i => ({ from: [VG[0] - 2.5, VG[1] + 4.5, VG[2]], to: [VG[0] - 2.5 + Math.cos(i * 2) * 2, VG[1] + 4.5 + Math.sin(i * 2) * 2, VG[2] + 1], seed: i })) : []; } });
shot(B('isnap') + 1.9, { set: 'cave', cam: cam(L(46) - B('isnap') - 1.9, [[VX + 2.6, 5.0, 1.0], [VX, 4.8, 0]], [[VX + 2.2, 4.9, 0.8], [VX, 4.8, 0]], 36, 32), aperture: 0.002, focus: 'hero',
  actors: { hero: heroStick(VH, PI / 2, { faces: [[0, 'shocked']], keys: K(HUG), propRot: [1.0, 0, 0] }) } });

// ===== 46. "I hid the pieces where no one would find them. And then a wand box rolled it right to you." =====
shot(L(46), { set: 'cave', cam: cam(B('rolledto') - L(46), [[VX + 5, 8, 26], [VX + 5, 4.5, 0]], [[VX + 5.5, 7, 22], [VX + 5, 4.5, 0]], 46, 46), aperture: 0,
  actors: { hero: heroStick(VH, PI / 2, { faces: [[0, 'worried']], keys: K(HUG), propRot: [1.0, 0, 0] }),
    grim: grim([VX + 10, 3, 0], -PI / 2, { posF: (lt) => { const a = -PI / 2 + lt * 0.35; return [VX + Math.cos(a + PI / 2) * 10 * 0 + 10 - lt * 0.6, 3 + Math.sin(lt * 2) * 0.3, Math.sin(lt * 0.8) * 3]; }, faces: [[0, 'smug']], keys: K({ RightArm: [-0.8, 0, 0.2] }) }) } });
shot(B('rolledto'), { set: 'cave', cam: cam(L(47) - B('rolledto'), [[VX + 1.0, 6.4, 6.5], [VX + 4.5, 5.6, 0]], [[VX + 1.6, 6.2, 5.4], [VX + 5.0, 6.2, 0]], 42, 40), aperture: 0.0015, focus: 'grim',
  actors: { grim: grim([VX + 6.5, 1.5, 0], -PI / 2, { faces: [[0, 'fierce']], keys: K({ RightArm: [-1.5, 0, 0], Torso: [0.35, 0, 0], Head: [0.15, 0, 0] }) }), hero: heroStick(VH, PI / 2, { faces: [[0, 'scared']], keys: K(HUG), propRot: [1.0, 0, 0] }) } });

// ===== 47. the cracked stick never picked me by accident; it waited for someone brave enough to keep it =====
shot(L(47), { set: 'cave', cam: cam(B('brave') - L(47), [[VX + 4, 5.5, 4], [VX + 0.3, 3.8, 0]], [[VX + 3.4, 5.2, 3.4], [VX + 0.3, 3.8, 0]], 40, 36), aperture: 0.0015, focus: 'hero',
  actors: { hero: heroStick(VH, PI / 2, { faces: [[0, 'curious']], keys: K({ ...HUG, Head: [0.45, 0, 0] }), propRot: [1.0, 0, 0] }) }, S: (S, t, lt) => { S.stickGlow = 0.3 + 0.5 * Math.max(0, Math.sin(lt * 5)) ** 3; } });
shot(B('brave'), { set: 'cave', cam: cam(L(48) - B('brave'), [[VX + 4.2, 5.0, 0.6], [VX, 4.8, 0]], [[VX + 3.0, 4.9, 0.4], [VX, 4.8, 0]], 38, 32), aperture: 0.002, focus: 'hero',
  actors: { hero: heroStick(VH, PI / 2, { faces: [[0, 'determined']], keys: K({ RightArm: [-1.0, 0, 0.2] }), propRot: [0.8, 0, 0] }) }, S: (S) => { S.stickGlow = 0.5; } });

// ===== 48. "Now give it to me!" =====
shot(L(48), { set: 'cave', cam: cam(L(49) - L(48), [[VG[0] - 6, VG[1] + 4, VG[2] + 4], [VG[0], VG[1] + 5.6, VG[2]]], [[VG[0] - 4.5, VG[1] + 4.5, VG[2] + 3], [VG[0], VG[1] + 5.9, VG[2]]], 42, 36), aperture: 0.001, focus: 'grim', bloom: 1.0,
  actors: { grim: grim(VG, -PI / 2, { faces: [[0, 'evil']], keys: K({ ...OVER }), extra: floatB(0.1) }) },
  S: (S, t, lt) => { const tip = [VG[0] - 0.2, VG[1] + 12.5, VG[2] - 1.9]; S.arcs = Array.from({ length: 5 }, (_, i) => ({ from: tip, to: add3(tip, [Math.cos(i * 1.3 + lt * 4) * 3, Math.sin(i) * 2, Math.sin(i * 1.3 + lt * 4) * 3]), seed: i })); } });

// ===== 49. Grimvale blasted a storm of red lightning straight at me =====
const GTIP = [VG[0] - 3.2, VG[1] + 6.6, VG[2] - 1.9];
const storm = (lt, to, n = 8, spread = 2.5) => Array.from({ length: n }, (_, i) => ({ from: GTIP, to: add3(to, [Math.sin(i * 2.3 + lt * 9) * spread, Math.cos(i * 1.7 + lt * 7) * spread, Math.sin(i * 1.1) * spread]), seed: i * 13, jag: 0.8 }));
shot(L(49), { set: 'cave', cam: cam(1.2, [[VX + 7, 2, 14], [VX + 8, 6, 0]], [[VX + 7.5, 2.6, 12], [VX + 8, 6, 0]], 52, 48), aperture: 0, bloom: 0.9,
  actors: { grim: grim(VG, -PI / 2, { faces: [[0, 'evil']], keys: K(AIM), extra: floatB(0.1) }), hero: heroStick(VH, PI / 2, { faces: [[0, 'scared']], keys: K(GUARD), propRot: [1.9, 0, 0] }) },
  S: (S, t, lt) => { S.arcs = storm(lt, [VX + 1, 5, 0], 10, 3 - lt); S.bolts = [{ p: GTIP, size: 0.8, col: '#ff2828' }]; } });
shot(L(49) + 1.2, { set: 'cave', cam: cam(L(50) - L(49) - 1.2, [[VX - 4, 5.5, 3], [VX + 8, 5.5, 0]], [[VX - 3.4, 5.3, 2.4], [VX + 8, 5.5, 0]], 46, 44), aperture: 0, bloom: 0.9,
  actors: { hero: heroStick(VH, PI / 2, { faces: [[0, 'scared']], keys: K(GUARD), propRot: [1.9, 0, 0] }), grim: grim(VG, -PI / 2, { faces: [[0, 'evil']], keys: K(AIM), extra: floatB(0.1) }) },
  S: (S, t, lt) => { S.arcs = storm(lt, [VX + 1.2, 5, 0], 10, 1.5); S.booms = [{ p: [VX + 1.5, 5, 0], k: (lt * 2) % 1, size: 5, col: '#ff3030' }]; } });

// ===== 50. I held up my stick. and for the first time, I wasn't scared =====
const SHIELD = [VX + 2.2, 6.6, -0.5];
shot(L(50), { set: 'cave', cam: cam(B('notscared') - L(50), [[VX - 3, 3, -5], [VX + 2, 6, 0]], [[VX - 2.4, 3.4, -4], [VX + 2, 6.5, 0]], 46, 42), aperture: 0, bloom: 0.9,
  actors: { hero: heroStick(VH, PI / 2, { faces: [[0, 'scared'], [0.4, 'determined']], keys: [{ t: 0, ...GUARD }, { t: 0.4, RightArm: [-2.3, 0, 0], LeftArm: [-0.3, 0, 0.3] }] }) },
  S: (S, t, lt) => { S.arcs = storm(lt, SHIELD, 10, 0.8); S.booms = [{ p: SHIELD, k: (lt * 3) % 1, size: 3, col: '#ffcf50', face: [VX + 15, 6.6, 0] }]; } });
shot(B('notscared'), { set: 'cave', cam: cam(L(51) - B('notscared'), [[VX + 2.6, 5.1, 2.2], [VX, 4.9, 0]], [[VX + 2.2, 5.0, 1.7], [VX, 4.9, 0]], 36, 32), aperture: 0.002, focus: 'hero', bloom: 0.9,
  actors: { hero: heroStick(VH, PI / 2, { faces: [[0, 'determined'], [0.9, 'calm']], keys: K({ RightArm: [-2.3, 0, 0], LeftArm: [-0.3, 0, 0.3] }) }) },
  S: (S, t, lt) => { S.arcs = storm(lt, SHIELD, 6, 0.6); } });

// ===== 51. the crack began to glow; roots and leaves burst out of the wood =====
shot(L(51), { set: 'cave', cam: cam(B('roots') - L(51), [[VX + 5, 5.5, 8], [VX + 0.5, 5.8, 0]], [[VX + 4.2, 6, 7], [VX + 0.5, 6.2, 0]], 48, 44), aperture: 0.001, focus: 'hero', bloom: 0.9,
  actors: { hero: heroStick(VH, PI / 2, { faces: [[0, 'determined']], keys: K({ RightArm: [-2.3, 0, 0] }) }) } });
shot(B('roots'), { set: 'cave', cam: cam(L(52) - B('roots'), [[VX + 4, 9, 3], [VX + 1.5, 7, 0]], [[VX + 3.5, 8.4, 4], [VX + 1.5, 6.5, 0]], 42, 44), aperture: 0, bloom: 0.9,
  actors: { hero: heroStick(VH, PI / 2, { faces: [[0, 'determined']], keys: K({ RightArm: [-2.3, 0, 0] }) }) },
  S: (S, t, lt) => { S.bigBursts = [{ p: [VX + 1.6, 7.4, -0.5], k: (lt * 0.8) % 1, n: 120, col: '#7aff6a', spread: 3, grav: 2 }, { p: [VX + 1.6, 7.4, -0.5], k: (lt * 0.8 + 0.5) % 1, n: 80, col: '#ffd060', spread: 4, seed: 4 }]; } });

// ===== 52. the stick grew into a tall staff of living oak, blazing with golden light =====
shot(L(52), { set: 'cave', cam: cam(B('staff') - L(52), [[VX + 4, 1.0, 4], [VX, 7, 0]], [[VX + 5, 1.2, 5], [VX, 9, 0]], 50, 54), aperture: 0, bloom: 0.9,
  actors: { hero: hero(VH, PI / 2, { prop: 'staff', faces: [[0, 'determined']], keys: K({ RightArm: [-2.6, 0, 0.1], Head: [-0.3, 0, 0] }), propRot: [0, 0, 0] }) },
  S: (S, t, lt) => { S.staffGrow = ramp(lt, 0, 1.3); S.staffGlow = 0.6 + ramp(lt, 0.8, 1.3); } });
shot(B('staff'), { set: 'cave', cam: cam(B('blazing') - B('staff'), [[VX + 16, 5, 12], [VX, 7, 0]], [[VX + 20, 6, 15], [VX, 8, 0]], 50, 54), aperture: 0, bloom: 0.9,
  actors: { hero: hero(VH, PI / 2, { prop: 'staff', faces: [[0, 'fierce']], keys: K({ RightArm: [-2.6, 0, 0.1], LeftArm: [-0.2, 0, 1.0], Head: [-0.3, 0, 0] }) }) },
  S: (S, t, lt) => { S.booms = [{ p: [VX + 2, 10, 0], k: ramp(lt, 0, 1.2), size: 14, col: '#ffd060' }]; S.bigBursts = [{ p: [VX + 2, 10, 0], k: ramp(lt, 0, 1.5), n: 300, col: '#ffe080', spread: 18 }]; S.dragon = { ...dragonBase, neck: 0.7, eyes: 1, glow: 1.4, wing: 0.8 }; } });
shot(B('blazing'), { set: 'cave', cam: orb(L(53) - B('blazing'), [VX, 6.5, 0], PI / 2 + 0.8, PI / 2 - 0.3, 0.05, 0.2, 9, 8, 46, 44), aperture: 0, bloom: 0.9,
  actors: { hero: hero(VH, PI / 2, { prop: 'staff', faces: [[0, 'fierce']], keys: K({ RightArm: [-2.6, 0, 0.1], LeftArm: [-0.2, 0, 1.0] }) }) },
  S: (S, t, lt) => { S.bursts = [{ p: [VX + 2, 10, 0], k: (lt * 0.6) % 1, n: 200, col: '#ffd060', spread: 6, up: 2 }]; } });

// ===== 53. the red lightning hit it and bounced straight back at Grimvale =====
const STIP = [VX + 2.2, 10.4, -0.5];
shot(L(53), { set: 'cave', cam: cam(B('back') - L(53), [[VX - 3, 9, 5], [VX + 3, 9.5, -0.5]], [[VX - 2.4, 9.4, 4], [VX + 3, 10, -0.5]], 46, 42), aperture: 0, bloom: 0.9,
  actors: { hero: hero(VH, PI / 2, { prop: 'staff', faces: [[0, 'fierce']], keys: K({ RightArm: [-2.3, 0, 0.1] }) }), grim: grim(VG, -PI / 2, { faces: [[0, 'evil']], keys: K(AIM), extra: floatB(0.1) }) },
  S: (S, t, lt) => { S.arcs = storm(lt, STIP, 10, 0.4); S.booms = [{ p: STIP, k: (lt * 2.5) % 1, size: 6, col: '#ffcf50' }]; } });
shot(B('back'), { set: 'cave', cam: cam(L(54) - B('back'), [[VX + 8, 3, 13], [VX + 10, 7, 0]], [[VX + 10, 3.5, 15], [VX + 12, 7, 0]], 50, 52), aperture: 0, bloom: 0.9,
  actors: { hero: hero(VH, PI / 2, { prop: 'staff', faces: [[0, 'fierce']], keys: K({ RightArm: [-2.3, 0, 0.1] }) }), grim: grim(VG, -PI / 2, { faces: [[0, 'evil'], [0.4, 'shocked']], keys: [{ t: 0, ...AIM }, { t: 0.5, ...GUARD, Torso: [-0.3, 0, 0] }], path: { p: add3(VG, [4, 0, 0]), from: 0.3, to: 1.2, e: 'out' }, extra: floatB(0.1) }) },
  S: (S, t, lt) => { S.beams = [{ from: STIP, to: GTIP, width: 0.8, col: '#ff5030', k: ramp(lt, 0, 0.3), o: 1 - ramp(lt, 0.9, 1.4) }]; S.booms = [{ p: add3(VG, [lt > 0.3 ? 2 : 0, 6, 0]), k: ramp(lt, 0.3, 1.3), size: 10, col: '#ff6040' }]; } });

// ===== 54. the dragon roared and blasted fire; Pip and Draven ran in, wands out, fighting on my side =====
const VD2 = [VX - 6, 0, -20];
shot(L(54), { set: 'cave', cam: cam(B('friends') - L(54), [[VX - 14, 8, 22], [VX + 4, 12, -6]], [[VX - 18, 10, 26], [VX + 6, 12, -6]], 54, 56), aperture: 0, bloom: 0.9,
  actors: { hero: hero(VH, PI / 2, { prop: 'staff', faces: [[0, 'fierce']], keys: K({ RightArm: [-2.3, 0, 0.1] }) }), grim: grim(add3(VG, [4, 0, 0]), -PI / 2, { faces: [[0, 'scared']], keys: K(GUARD), extra: floatB(0.1) }) },
  S: (S, t, lt) => { S.dragon = { p: VD2, ry: yawTo(VD2, [VG[0] + 4, 0, VG[2]]), scale: 4.2, neck: 0.4, head: -0.2, jaw: 0.8, breath: ramp(lt, 0.4, 0.9), eyes: 1, glow: 1.3, wing: 0.9, flap: 0.15 }; } });
shot(B('friends'), { set: 'cave', cam: cam(1.5, [[VX - 6, 3, 14], [VX - 2, 4, 0]], [[VX - 4, 3.5, 12], [VX, 4.5, 0]], 46, 44), aperture: 0, bloom: 1.0,
  actors: { pip: { ...runTo([VX - 16, 0, 12], [VX - 2.5, 0, 4], 0, 1.2), faces: [[0, 'determined']], prop: 'silverWand', keys: K({ RightArm: [-1.5, 0, 0] }) }, draven: { ...runTo([VX - 16, 0, -10], [VX - 2.5, 0, -4], 0.1, 1.3), faces: [[0, 'fierce']], prop: 'blackWand', keys: K({ RightArm: [-1.5, 0, 0] }) },
    hero: hero(VH, PI / 2, { prop: 'staff', faces: [[0, 'fierce']], keys: K({ RightArm: [-2.3, 0, 0.1] }) }) },
  S: (S, t, lt) => { S.dragon = { p: VD2, ry: yawTo(VD2, [VG[0] + 4, 0, VG[2]]), scale: 4.2, neck: 0.4, head: -0.2, jaw: 0.8, breath: 1, eyes: 1, glow: 1.3, wing: 0.9, flap: 0.15 }; } });
shot(B('friends') + 1.5, { set: 'cave', cam: cam(L(55) - B('friends') - 1.5, [[VX + 9, 2.5, 10], [VX - 2, 5, 0]], [[VX + 10, 3, 13], [VX - 3, 6, 0]], 54, 58), aperture: 0, bloom: 0.9,
  actors: { pip: { pos: [VX - 1.5, 0, 4], rotY: PI / 2, faces: [[0, 'fierce']], prop: 'silverWand', keys: K(AIM) }, draven: { pos: [VX - 1.5, 0, -4], rotY: PI / 2, faces: [[0, 'fierce']], prop: 'blackWand', keys: K(AIM) },
    hero: hero(VH, PI / 2, { prop: 'staff', faces: [[0, 'fierce']], keys: K({ RightArm: [-2.3, 0, 0.1] }) }) },
  S: (S, t, lt) => { S.dragon = { p: VD2, ry: yawTo(VD2, [VG[0] + 4, 0, VG[2]]), scale: 4.2, neck: 0.4, head: -0.2, jaw: 0.8, breath: 1, eyes: 1, glow: 1.3, wing: 0.9, flap: 0.15 };
    S.beams = [{ from: [VX - 1.5 + 4.0, 4.2, 4 + 1.5], to: [VG[0] + 4, 7, VG[2]], width: 0.6, col: '#e0f0ff', k: 1 }, { from: [VX - 1.5 + 4.0, 4.2, -4 + 1.5], to: [VG[0] + 4, 6, VG[2]], width: 0.6, col: '#ff2030', k: 1 }, { from: STIP, to: [VG[0] + 4, 7, VG[2]], width: 1.2, col: '#ffcf50', k: 1 }]; } });

// ===== 55. Grimvale's wand shattered. his red eyes went dark. he shrank into a tiny, harmless old man =====
const VG2 = add3(VG, [4, -4, 0]);
shot(L(55), { set: 'cave', cam: cam(B('dark') - L(55), [[VG2[0] - 5, VG2[1] + 5.6, VG2[2] + 3], [VG2[0] - 2, VG2[1] + 6, VG2[2] - 1.5]], [[VG2[0] - 4, VG2[1] + 6.5, VG2[2] + 2.4], [VG2[0] - 2, VG2[1] + 6, VG2[2] - 1.5]], 42, 38), aperture: 0.001, focus: 'grim', bloom: 0.9,
  actors: { grim: grim(VG2, -PI / 2, { faces: [[0, 'shocked']], keys: K(AIM), propUntil: 0.2 }) },
  S: (S, t, lt) => { S.shatter = { p: [VG2[0] - 3.2, VG2[1] + 6.6, VG2[2] - 1.9], k: Math.max(0, lt - 0.15) }; S.booms = [{ p: [VG2[0] - 3.2, VG2[1] + 6.6, VG2[2] - 1.9], k: ramp(lt, 0.15, 0.9), size: 5, col: '#ffffff' }]; } });
shot(B('dark'), { set: 'cave', cam: cam(B('shrank') - B('dark'), [[VG2[0] - 4.6, VG2[1] + 5.8, VG2[2] + 0.4], [VG2[0], VG2[1] + 5.8, VG2[2]]], [[VG2[0] - 3.9, VG2[1] + 5.8, VG2[2] + 0.3], [VG2[0], VG2[1] + 5.8, VG2[2]]], 34, 30), aperture: 0.002, focus: 'grim',
  actors: { grim: grim(VG2, -PI / 2, { prop: null, faces: [[0, 'evil'], [0.4, 'baronScared']], keys: K({ RightArm: [-0.5, 0, 0.3], LeftArm: [-0.5, 0, -0.3] }) }) } });
shot(B('shrank'), { set: 'cave', cam: cam(L(56) - B('shrank'), [[VX + 1, 6, 6], [VX + 8, 1.5, 0]], [[VX - 1, 5, 7], [VX + 7, 0.8, 0]], 46, 44), aperture: 0,
  actors: { grim: { pos: [VX + 8, 0, 0], rotY: -PI / 2, scale: 1.25, posF: (lt) => [VX + 8, Math.max(0, 1.5 - lt * 3), 0], faces: [[0, 'baronScared'], [1.2, 'sad']], keys: K({ RightArm: [-0.4, 0, 0.3], LeftArm: [-0.4, 0, -0.3], Head: [-0.3, 0, 0] }), extra: (t, p) => {} , scaleF: (lt) => lerp(1.25, 0.42, ease.io(ramp(lt, 0.1, 1.4))) },
    hero: hero(VH, PI / 2, { prop: 'staff', faces: [[0, 'calm']], keys: K({ RightArm: [-0.9, 0, 0.1], Head: [0.35, 0, 0] }), propRot: [0.9, 0, 0] }), pip: { pos: [VX - 1.5, 0, 4], rotY: PI / 2 - 0.3, faces: [[0, 'happy']], prop: 'silverWand', keys: K({ Head: [0.3, 0, 0] }) }, draven: { pos: [VX - 1.5, 0, -4], rotY: PI / 2 + 0.3, faces: [[0, 'cocky']], prop: 'blackWand', keys: K({ Head: [0.3, 0, 0] }) } },
  S: (S, t, lt) => { S.bursts = [{ p: [VX + 8, 3, 0], k: ramp(lt, 0, 1.5), n: 160, col: '#ff6060', spread: 4, up: 3 }]; } });

// ===== 56. the dragon flew us up through the caves and out into the morning sky =====
const ride = (seat) => ({ rotY: 0, faces: [[0, 'cheer']], keys: K({ LeftLeg: [-1.4, 0, 0.5], RightLeg: [-1.4, 0, -0.5], y: -1.6, RightArm: [-2.6, 0, -0.4], LeftArm: [-0.8, 0, 0.6] }), seat });
shot(L(56), { set: 'cave', cam: cam(B('sky') - L(56), [[VX + 30, 8, 26], [VX, 20, -20]], [[VX + 26, 22, 20], [VX, 50, -40]], 54, 56), aperture: 0, bloom: 0.9,
  actors: { hero: { ...ride(0), prop: 'staff', propRot: [2.6, 0, 0] }, pip: { ...ride(1), prop: 'silverWand' }, draven: { ...ride(2), prop: 'blackWand' } },
  S: (S, t, lt) => { const k = ease.in(ramp(lt, 0.1, 1.55)); S.dragon = { p: [VX, k * 50, -20 - k * 40], ry: 0, rx: -0.5 * k, scale: 4.2, neck: 0.7, head: 0.2, eyes: 1, glow: 1.3, wing: 1, flap: 0.9, flapRate: 6, legsUp: k, jaw: 0.3 }; S.exit = 1; } });
const SKYD = (lt) => { const k = ramp(lt, 0, 1.3); return [CX + 95 - k * 15, -35 + k * 65, 20 - k * 10]; };
shot(B('sky'), { set: 'city', camF: (lt) => { const d = SKYD(lt); return { pos: [d[0] + 40, 22 + lt * 6, d[2] + 46], look: [d[0], d[1] + 12, d[2]], fov: 50 }; }, aperture: 0, bloom: 0.9,
  actors: { hero: { ...ride(0), prop: 'staff', propRot: [2.6, 0, 0] }, pip: { ...ride(1), prop: 'silverWand' }, draven: { ...ride(2), prop: 'blackWand' } },
  S: (S, t, lt) => { const k = ramp(lt, 0, 1.3); S.dragon = { p: SKYD(lt), ry: -0.6, rx: -0.6 + k * 0.6, scale: 4.2, neck: 0.8, head: 0.2, eyes: 1, glow: 1.2, wing: 1, flap: 0.9, flapRate: 6, legsUp: 1 }; S.streetCrowd = true; S.cheer = 0.5; } });

// ===== 57. the whole city of Spellhollow was waiting in the streets below =====
shot(L(57), { set: 'city', cam: cam(1.3, [[CX + 25, 45, 75], [CX, 0, 10]], [[CX + 15, 35, 60], [CX, 0, 8]], 50, 48), aperture: 0, bloom: 0.8,
  extras: (t, lt) => Array.from({ length: 20 }, (_, i) => ({ pos: [CX + (i % 2 ? 1 : -1) * (7 + (i % 5) * 2.5), 0, -8 + Math.floor(i / 2) * 3.2], rotY: (i % 2 ? -1 : 1) * 0.9 + PI, faces: [[0, 'cheer']], keys: K(ARMS_UP), extra: jumping(7) })),
  S: (S, t, lt) => { S.streetCrowd = true; S.cheer = 1; S.confetti = lt + 2; } });
shot(L(57) + 1.3, { set: 'city', cam: cam(L(58) - L(57) - 1.3, [[CX + 3, 10, 34], [CX, 14, -20]], [[CX + 2, 9, 28], [CX, 10, -20]], 50, 48), aperture: 0, bloom: 0.8,
  actors: { hero: { ...ride(0), prop: 'staff', propRot: [2.6, 0, 0] }, pip: { ...ride(1), prop: 'silverWand' }, draven: { ...ride(2), prop: 'blackWand' } },
  extras: (t, lt) => Array.from({ length: 20 }, (_, i) => ({ pos: [CX + (i % 2 ? 1 : -1) * (7 + (i % 5) * 2.5), 0, -8 + Math.floor(i / 2) * 3.2], rotY: (i % 2 ? -1 : 1) * 0.9 + PI, faces: [[0, 'cheer']], keys: K(ARMS_UP), extra: jumping(7) })),
  S: (S, t, lt) => { const k = ease.out(ramp(lt, 0, 1.2)); S.dragon = { p: [CX, lerp(16, 0, k), lerp(-40, -22, k)], ry: 0, scale: 4.2, neck: 0.7, eyes: 1, glow: 1, wing: lerp(1, 0.4, k), flap: lerp(0.9, 0, k), flapRate: 6, legsUp: 1 - k }; S.streetCrowd = true; S.cheer = 1; S.confetti = lt + 3.3; } });

// ===== 58. Grimvale was locked away in his own tower, forever =====
const GW = [TOWER[0], TOWER[2] - 7, TOWER[1] + 9.6];
shot(L(58), { set: 'city', cam: cam(1.3, [[GW[0] + 20, GW[1] + 4, GW[2] + 40], [GW[0], GW[1] + 4, GW[2]]], [[GW[0] + 12, GW[1] + 3, GW[2] + 24], [GW[0], GW[1] + 3, GW[2]]], 46, 42), aperture: 0,
  actors: { grim: { pos: GW, rotY: 0, scale: 0.42, faces: [[0, 'sad']], keys: K({ RightArm: [-2.6, 0, -0.3], LeftArm: [-2.6, 0, 0.3] }) } },
  S: (S, t, lt) => { S.bars = lt > 0.8; S.grimWin = 50; } });
shot(L(58) + 1.3, { set: 'city', cam: cam(L(59) - L(58) - 1.3, [[GW[0] + 0.5, GW[1] + 2.2, GW[2] + 4.6], [GW[0] + 0.4, GW[1] + 2.0, GW[2]]], [[GW[0] + 0.4, GW[1] + 2.1, GW[2] + 4.0], [GW[0] + 0.4, GW[1] + 2.0, GW[2]]], 36, 32), aperture: 0.002, focus: 'grim',
  actors: { grim: { pos: [GW[0] + 0.4, GW[1], GW[2]], rotY: 0, scale: 0.42, faces: [[0, 'crying']], keys: K({ RightArm: [-2.4, 0, -0.3], LeftArm: [-2.4, 0, 0.3] }) } }, S: (S) => { S.bars = true; S.grimWin = 35; } });

// ===== 59. the academy got a new protector: the kid with the wand nobody wanted =====
const HP = [CX, 0, -4];
const plazaCrowd = (t, lt) => Array.from({ length: 20 }, (_, i) => { const a = -PI / 2 + (i - 9.5) * 0.16, r = 11 + (i % 3) * 2.4; const pos = [CX + Math.cos(a + PI) * 0 + Math.sin((i - 9.5) * 0.16) * r, 0, -4 + Math.cos((i - 9.5) * 0.16) * r]; return { pos, rotY: yawTo(pos, HP), faces: [[0, 'cheer']], keys: K(ARMS_UP), extra: jumping(7) }; });
shot(L(59), { set: 'city', cam: cam(B('kid') - L(59), [[CX + 4, 1.5, 6], [CX, 9, -4]], [[CX + 5, 1.8, 7.5], [CX, 11, -4]], 50, 54), aperture: 0, bloom: 1.1,
  actors: { hero: hero(HP, 0, { prop: 'staff', faces: [[0, 'proud']], keys: K({ RightArm: [-2.7, 0, 0.1], Head: [-0.2, 0, 0] }) }) }, extras: plazaCrowd,
  S: (S, t, lt) => { S.streetCrowd = true; S.cheer = 1; S.confetti = lt + 6; S.staffGlow = 1.8; S.dragon = { p: [CX, 0, -22], ry: 0, scale: 4.2, neck: 0.8, eyes: 1, glow: 1, wing: 0.6, jaw: 0.2 }; S.bursts = [{ p: [CX - 0.6, 12, -4.3], k: (lt * 0.7) % 1, n: 200, col: '#ffd060', spread: 6, up: 2 }]; } });
shot(B('kid'), { set: 'city', cam: orb(L(60) - B('kid'), [CX, 5, -4], 0.5, -0.4, 0.42, 0.36, 22, 19, 50, 48), aperture: 0, bloom: 1.0,
  actors: { hero: hero(HP, 0, { prop: 'staff', faces: [[0, 'cheer']], keys: K({ RightArm: [-2.7, 0, 0.1] }) }), pip: { pos: [CX + 3, 0, -5], rotY: 0.2, faces: [[0, 'cheer']], prop: 'silverWand', keys: K(ARMS_UP), extra: jumping(6) }, draven: { pos: [CX - 3, 0, -5], rotY: -0.2, faces: [[0, 'happy']], prop: 'blackWand', keys: K({ RightArm: [-0.2, 0, -2.5] }) } }, extras: plazaCrowd,
  S: (S, t, lt) => { S.streetCrowd = true; S.cheer = 1; S.confetti = lt + 8; S.staffGlow = 1.6; S.dragon = { p: [CX, 0, -22], ry: 0, scale: 4.2, neck: 0.8, eyes: 1, glow: 1, wing: 0.7, jaw: 0.3 }; } });

// ===== 60. the best wand doesn't pick the strongest wizard. it picks the bravest one =====
shot(L(60), { set: 'city', cam: cam(B('bravest') - L(60), [[CX - 0.6, 5.2, -0.6], [CX, 4.9, -4]], [[CX - 0.4, 5.0, -1.4], [CX, 4.9, -4]], 36, 32), aperture: 0.002, focus: 'hero', bloom: 1.0,
  actors: { hero: hero(HP, 0, { prop: 'staff', faces: [[0, 'happy']], keys: K({ RightArm: [-0.9, 0, 0.1] }), propRot: [0.9, 0, 0] }) },
  S: (S, t, lt) => { S.streetCrowd = true; S.cheer = 1; S.confetti = lt + 11; S.staffGlow = 1.4; S.dragon = { p: [CX, 0, -22], ry: 0, scale: 4.2, neck: 0.8, eyes: 1, glow: 1 }; } });
shot(B('bravest'), { set: 'city', cam: cam(DURATION - B('bravest') + 0.5, [[CX + 8, 8, 18], [CX, 6, -6]], [[CX + 50, 70, 120], [CX, 20, -30]], 46, 50), aperture: 0, bloom: 0.9,
  actors: { hero: hero(HP, 0, { prop: 'staff', faces: [[0, 'cheer']], keys: K({ RightArm: [-2.7, 0, 0.1] }) }), pip: { pos: [CX + 3, 0, -5], rotY: 0.2, faces: [[0, 'cheer']], prop: 'silverWand', keys: K(ARMS_UP), extra: jumping(6) }, draven: { pos: [CX - 3, 0, -5], rotY: -0.2, faces: [[0, 'happy']], prop: 'blackWand', keys: K({ RightArm: [-0.2, 0, -2.5] }) } }, extras: plazaCrowd,
  S: (S, t, lt) => { S.streetCrowd = true; S.cheer = 1; S.confetti = lt + 14; S.staffGlow = 1.6; const k = ease.io(ramp(lt, 0.2, 2.2)); S.dragon = { p: [CX + Math.sin(k * 2) * 30, k * 40, -22 - k * 30], ry: k * 1.5, rx: -0.3 * k, scale: 4.2, neck: 0.8, eyes: 1, glow: 1, wing: lerp(0.6, 1, k), flap: k * 0.9, flapRate: 5, legsUp: k }; } });

S_.forEach(s => { if (s.cam === null) delete s.cam; });
S_.sort((a, b) => a.from - b.from);
S_.forEach((s, i) => { s.to = i + 1 < S_.length ? S_[i + 1].from : DURATION + 1; });
export const SHOTS = S_;
