// "In This Town, Never Take the LAST Bus". Shots are tied to narration lines (LINES) and story beats (BEATS) in timeline.js.
// Two sets (world.js): 'street' (x ~ 0) and 'ride' (x = RIDE), where the bus stands still and S.env is the place outside it.
// Bus shots (camBus) and passengers (inBus) use the bus's own coordinates: floor y 0, front +z, door on the -x side.
// Bone angles [x, y, z]: x < 0 swings a limb forward; LeftArm z > 0 / RightArm z < 0 raise arms sideways; Head x < 0 lifts the chin.
// rotY: 0 faces +z, PI/2 faces +x. A character facing +z has its left hand at +x. With the camera looking to +z, +x is screen-left.
import { DURATION, LINES, BEATS, CAPTIONS } from './timeline.js';
import { ramp, lerp, bump, clamp01, ease, LANE, WALLX, RIDE, STOPZ, FLOOR, ROWS, SEATX, DOORZ, DRIVER, HOME, KIDS, SEAT } from './util.js';
export { DURATION, CAPTIONS, BEATS, LINES };

const B = k => BEATS[k], PI = Math.PI;
const cam = (dur, p0, l0, p1, l1, f0 = 44, f1 = f0) => [{ t: 0, pos: p0, look: l0, fov: f0 }, { t: dur, pos: p1, look: l1, fov: f1 }];
const RW = (x, y, z) => [RIDE + x, y, z];

// ---------------- poses ----------------
const K = (o = {}) => [{ t: 0, ...o }];
const LEGS = { LeftLeg: [-1.5, 0, 0], RightLeg: [-1.5, 0, 0] };
const SIT = { ...LEGS, LeftArm: [-0.95, 0, -0.08], RightArm: [-0.95, 0, 0.08] };
const DRIVE = { ...LEGS, LeftArm: [-1.2, 0, 0], RightArm: [-1.2, 0, 0] };
const run = (rate = 13, amp = 0.9) => (t, p) => { const s = Math.sin(t * rate); p.LeftLeg[0] = -s * amp; p.RightLeg[0] = s * amp; p.LeftArm[0] += s * amp; p.RightArm[0] -= s * amp; p.y += Math.abs(Math.cos(t * rate)) * 0.3; p.Torso[0] += 0.12; };
const panting = (t, p) => { p.Torso[0] += 0.12 + Math.sin(t * 11) * 0.07; p.Head[0] += Math.sin(t * 11) * 0.05; };
const jumping = (rate = 7) => (t, p, i) => { p.y += Math.abs(Math.sin(t * rate + i)) * 0.9; };
const waveR = (rate = 8, amp = 0.4) => (t, p) => { p.RightArm[2] += Math.sin(t * rate) * amp; };
const shiver = (amp = 0.04) => (t, p) => { p.RightArm[0] += Math.sin(t * 43) * amp; p.LeftArm[0] += Math.sin(t * 39) * amp; p.Head[2] += Math.sin(t * 31) * amp * 0.5; };

// ---------------- characters ----------------
const hero = (pos, rotY, d = {}) => ({ pos, rotY, blink: true, faces: [[0, 'neutral']], keys: K(), ...d });
const heroB = (pos, rotY, d = {}) => hero(pos, rotY, { inBus: true, ...d });
const move = (p0, p1, t0, t1, e = 'lin') => ({ pos: p0, path: { p: p1, from: t0, to: t1, e } });
const driver = (d = {}) => ({ inBus: true, pos: [DRIVER[0], 0.05, DRIVER[2]], rotY: 0, scale: 1.12, faces: [[0, 'baron']], keys: K(DRIVE), breathAmp: 0.01, extra: (t, p) => { const s = Math.sin(t * 0.9) * 0.1; p.LeftArm[0] += s; p.RightArm[0] -= s; }, ...d });
// all twelve passengers in their seats; f(i, kid, lt) changes single ones
const kids = (o = {}) => (t, lt) => { const out = {}; KIDS.forEach((k, i) => { if (o.skip?.includes(i)) return; const [r, s] = SEAT[i];
  const d = { idx: i, inBus: true, pos: [s * SEATX, -0.7, ROWS[r]], rotY: 0, faces: [[0, o.face || 'stare']], keys: K(SIT), grey: o.grey ?? 0.7, breathAmp: 0.004, extra: (tt, p) => { const j = Math.sin(t * 13 + r) * 0.012; p.y += j; p.Head[2] += Math.sin(t * 2.1 + r * 0.8) * 0.025; } };
  out[k.key] = { ...d, ...(o.f ? o.f(i, k, lt, s, r) : {}) }; }); return out; };
// awake again and standing in the row, inner hand on the cord
const standing = (hand = () => 1, face = 'determined') => (i, k, lt, s, r) => { const h = hand(i, lt), u = 1; const inner = s > 0 ? 'RightArm' : 'LeftArm';
  return { pos: [s * 3.35, 0, ROWS[r] + 0.1], grey: 0, blink: true, faces: [[0, face]], keys: K({ [inner]: [-2.9 * h, 0, 0], Head: [-0.15 * h, 0, 0] }), breathAmp: 0.02 }; };

// ---------------- the state of the world ----------------
const STOP_BUS = [LANE - 1.2, FLOOR, STOPZ - 11];         // where the bus waits at the stop (door at the kerb)
const DOORW = [STOP_BUS[0] - 5, STOP_BUS[2] + DOORZ];     // the door in street coordinates (x, z)
export function baseState(t) {
  const S = { set: t < B('locked') || (t >= B('morning') && t < B('very')) || t >= B('night') ? 'street' : 'ride' };
  S.env = t < B('first') ? 'road' : t < B('second') ? 'under' : t < B('third') ? 'play' : t < B('jump') ? 'house' : 'road';
  S.bus = S.set === 'street' ? { p: STOP_BUS } : { p: [RIDE, FLOOR, 0] };
  const parked = S.set === 'street' || S.env !== 'road';
  S.odo = parked ? 0 : t * 34; S.rattle = parked ? 0.15 : 1; S.door = 0; S.lock = 1;
  S.shake = Math.max(bump(t, B('locked') + 0.4, B('locked') + 0.75) * 0.25, bump(t, B('no'), B('no') + 1.2) * 0.25, bump(t, B('pull'), B('pull') + 0.9) * 0.6);
  const fl = [[B('nleo') + 0.35, '#ffe090'], [B('nora') + 0.2, '#ffe090'], [B('sam') + 0.2, '#ffe090'], [B('ruby') + 0.2, '#ffe090'], [B('walter') + 0.1, '#ffe090']].find(([x]) => t > x && t < x + 0.3);
  S.flash = fl ? 0.05 * (1 - (t - fl[0]) / 0.3) : 0; S.flashCol = fl ? fl[1] : '#fff';
  S.tint = S.set === 'ride' && S.env === 'road' ? [0.98, 1.02, 0.98] : [1, 1, 1]; S.fade = 0;
  return S;
}

// ---------------- shots ----------------
const S_ = [];
const shot = (from, def) => S_.push({ from, actors: {}, ...def });
const inside = (from, def) => shot(from, { set: 'ride', camBus: true, minD: 0, near: 0.12, aperture: 0.0003, ...def });
const outside = (from, def) => shot(from, { set: 'street', aperture: 0.0003, ...def });
const drive = (z0, z1, d, o = {}) => (S, t, lt) => { const z = lerp(z0, z1, lt / d); S.bus = { p: [o.x ?? LANE, FLOOR, z] }; S.odo = z; S.rattle = 1; S.exhaust = 1; Object.assign(S, o.S || {}); };
const lookOut = () => ({ keys: K({ ...SIT, Head: [0, -1.15, 0] }) });

// ===== 1-5. The town, the posters, the bus =====
{ const d = 1.05;                                                                       // hook: LAST BUS thunders out of the fog
  outside(0, { cam: cam(d, [-9.4, 2.7, 31], [LANE, 5.6, 8], [-9.8, 3.0, 36], [LANE, 5.4, 16], 46, 44), minD: 0, focus: [LANE, 5, 14], actors: { driver: driver() }, cast: kids(), S: drive(-7, 8, d) }); }
{ const d = B('every') - 1.05;                                                         // the grey kids in its windows all look at us
  outside(1.05, { camBus: true, minD: 0, cam: cam(d, [-13.6, 4.6, 6.5], [-3, 4.2, 5.0], [-12.9, 4.4, 0.5], [-3, 4.1, -1], 44), focus: 'nora', actors: { driver: driver() }, cast: kids({ f: lookOut }), S: drive(-14, 8, d, { S: { noPole: true } }) }); }
outside(B('every'), { cam: cam(1.75, [-10.6, 6.6, -7], [WALLX, 6.6, -5.5], [-11.4, 6.4, 0.5], [WALLX, 6.3, 1.0], 58, 56), minD: 0, focus: [WALLX, 6, 0],
  actors: { hero: hero([-18.6, 0.3, 7.4], -PI / 2, { keys: K({ Head: [-0.3, 0.2, 0] }), faces: [[0, 'sad']] }) }, S: S => { S.noBus = true; S.noPole = true; S.wind = 1.6; } });
{ const t0 = LINES[2].from, d = B('seconds') - t0;                                      // running after the bus before it
  outside(t0, { cam: cam(d, [-17.6, 5.4, -23], [-9, 4.4, 4], [-17.0, 5.0, -8], [-8.4, 4.4, 20], 50), blur: 3, actors: { hero: hero([0, 0, 0], 0.08, { ...move([-14.6, 0.3, -13], [-13.6, 0.3, 2], 0, d), faces: [[0, 'scared']], extra: run(15) }) }, S: drive(8, 34, d, { S: { brake: 0 } }) }); }
{ const t0 = B('seconds'), d = LINES[3].from - t0;
  outside(t0, { cam: cam(d, [-11.2, 4.6, 9.6], [-13.4, 4.4, 2], [-11.8, 4.7, 8.2], [-13.5, 4.5, 2], 40, 38), actors: { hero: hero([-13.6, 0.3, 2], 0.15, { faces: [[0, 'shocked'], [0.65, 'sad']], keys: [{ t: 0, RightArm: [-1.6, 0, 0] }, { t: 0.6, RightArm: [-1.5, 0, 0] }, { t: 1.1, RightArm: [-0.2, 0, 0], Head: [0.2, 0, 0] }], extra: panting }) }, S: S => { S.noBus = true; } }); }
{ const t0 = LINES[3].from, d = B('rolled') - t0;                                       // walking home, headlights growing behind
  outside(t0, { cam: cam(d, [-13.2, 3.4, 11.5], [-14.4, 4.4, 0], [-13.0, 3.6, 12], [-13.6, 4.4, 2], 44), actors: { hero: hero([0, 0, 0], 0, { ...move([-14.8, 0.3, -1], [-14.6, 0.3, 3.2], 0, d + 0.2), faces: [[0, 'sad']], walk: { from: 0, until: 9, cadence: 9 } }), driver: driver() }, cast: kids(), S: drive(-66, -40, d, { S: { noPole: true } }) }); }
{ const t0 = B('rolled'), d = B('leo') - t0;
  outside(t0, { cam: cam(d, [-21, 6.4, -4.5], [-6, 5.4, 2], [-21, 6.0, -2.5], [-6, 5.0, 8], 54), minD: 0, actors: { hero: hero([-16.4, 0.3, 1.5], 0, { rotYF: lt => lerp(2.6, 1.0, ease.io(clamp01(lt / 1.4))), faces: [[0, 'curious'], [0.6, 'shocked']] }), driver: driver() }, cast: kids({ f: lookOut }), S: drive(-24, 10, d, { S: { noPole: true } }) }); }
{ const t0 = B('leo'), d = B('missing') - t0;                                           // Leo in the back window
  outside(t0, { camBus: true, minD: 0, cam: cam(d, [-3.6, 5.4, -25], [0, 4.6, -11], [-0.8, 5.0, -18.6], [0, 4.6, -11], 46, 42), focus: 'leo', cast: kids({ skip: [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11], f: () => ({ pos: [0, 0, -10.75], rotY: PI, grey: 0.35, keys: K({ RightArm: [-1.75, 0, -0.12], LeftArm: [-0.1, 0, 0] }) }) }), S: drive(6, 30, d, { S: { brake: 1 } }) }); }
{ const t0 = B('missing'), d = B('goton') - t0;
  outside(t0, { cam: cam(d, [-14.6, 5.4, -7.6], [WALLX, 4.6, -10.1], [-16.0, 4.9, -8.8], [WALLX, 4.4, -10], 44, 40), minD: 0, focus: [WALLX, 4.4, -10], actors: { hero: hero([-20.2, 0.3, -13.6], -0.5, { faces: [[0, 'sad']], keys: K({ RightArm: [-1.6, 0, 0.1], Head: [0, -0.5, 0] }) }) }, S: S => { S.noBus = true; } }); }
{ const t0 = B('goton'), d = B('locked') - t0;                                          // the doors fold open
  outside(t0, { cam: cam(d, [-19.6, 5.6, 3.2], [-10.6, 4.9, 8.2], [-17.4, 5.2, 5], [-10.4, 5.0, 8.3], 50, 46), minD: 0, actors: { hero: hero([0, 0, 0], PI / 2, { ...move([-15.6, 0.3, DOORW[1]], [-11.9, 1.0, DOORW[1]], 0.3, d), faces: [[0, 'determined']], walk: { from: 0.3, until: 9, cadence: 10 } }), driver: driver({ keys: K({ ...DRIVE, Head: [0, -0.9, 0] }) }) }, cast: kids(), S: (S, t, lt) => { S.door = ease.out(clamp01(lt / 0.4)); S.lock = 0; S.exhaust = 1; S.mist = [{ p: [-10.5, 2, DOORW[1]], k: lt / d, dir: [-1, 0, 0] }]; } }); }

// ===== 6-9. Inside =====
{ const t0 = B('locked'), d = B('turn') - t0;
  inside(t0, { cam: cam(d, [0.9, 5.0, 11.6], [-4.9, 3.6, 13.3], [-0.4, 4.6, 12.4], [-4.9, 3.5, 13.35], 60, 54), focus: [-4.8, 3.5, 13.3], S: (S, t, lt) => { S.door = 1 - ease.in(ramp(lt, 0, 0.32)); S.lock = ramp(lt, 0.42, 0.55); S.lockFlash = bump(lt, 0.5, 1.0); } }); }
{ const t0 = B('turn'), d = B('nobody') - t0;                                          // behind Leo, tapping his shoulder
  inside(t0, { cam: cam(d, [-0.5, 4.6, -4.6], [-2.9, 4.1, -10], [-0.9, 4.5, -5.4], [-2.9, 4.0, -10], 52, 48), focus: 'leo', actors: { hero: heroB([-2.2, 0, -11.55], 0.0, { faces: [[0, 'worried'], [0.6, 'scared']], keys: K({ RightArm: [-1.25, 0, 0], Head: [0.1, -0.35, 0] }), extra: (t, p) => { p.RightArm[0] += Math.max(0, Math.sin(t * 16)) * 0.25; } }) }, cast: kids({ skip: [11, 9] }) }); }
{ const t0 = B('nobody'), d = B('twelve') - t0;
  inside(t0, { cam: cam(d, [0.2, 6.6, -12.0], [0, 3.2, 2], [0.2, 6.2, -11.0], [0, 3.2, 3], 62), focus: [0, 4, 0], actors: { hero: heroB([0, 0, 0], 0, { ...move([0, 0, -5], [0, 0, -2.6], 0, d), walk: { from: 0, until: 9, cadence: 7 }, keys: K({ Head: [0, 0.4, 0] }) }), driver: driver() }, cast: kids() }); }
inside(B('twelve'), { cam: cam(0.95, [-0.2, 6.0, 11.4], [0, 3.0, -2], [-0.2, 5.3, 9.0], [0, 3.0, -3], 72, 68), focus: [0, 4, 2], cast: kids() });
{ const t0 = B('twelve') + 0.95, d = B('staring') - t0;                                // hands on their knees
  inside(t0, { cam: cam(d, [0.9, 5.3, 11.2], [-3.0, 1.9, 6.4], [0.8, 5.0, 10.2], [-3.0, 1.9, 5.2], 50), focus: [-3, 2, 7], cast: kids() }); }
{ const t0 = B('staring'), d = B('blinked') - t0;
  inside(t0, { cam: cam(d, [0.5, 4.8, 7.8], [3.1, 3.8, 2.6], [0.45, 4.7, 6.6], [3.1, 3.8, 0.9], 46), focus: [3, 4, 3], cast: kids() }); }
{ const t0 = B('blinked'), d = B('driver') - t0;                                       // waving a hand in front of Nora's face
  inside(t0, { cam: cam(d, [-0.9, 5.0, 14.6], [-1.7, 3.9, 8], [-1.1, 4.8, 13.9], [-1.75, 3.9, 8], 56, 52), focus: 'nora', actors: { hero: heroB([-0.1, 0, 8.5], -1.45, { faces: [[0, 'worried'], [0.7, 'scared']], keys: K({ RightArm: [-1.65, 0, 0], Head: [0.05, 0.1, 0] }), extra: waveR(17, 0.3) }) }, cast: kids() }); }
{ const t0 = B('driver'), d = B('mirror') - t0;
  inside(t0, { cam: cam(d, [0.0, 4.6, 16.4], [2.6, 4.9, 12.9], [0.7, 5.1, 16.0], [2.8, 5.2, 12.9], 56, 48), focus: 'driver', actors: { driver: driver() }, cast: kids() }); }
{ const t0 = B('mirror'), d = B('empty') - t0;                                         // he is here, but not in the mirror
  inside(t0, { cam: cam(d, [0.8, 5.0, 10.4], [2.1, 5.7, 16], [1.0, 5.4, 11.0], [2.0, 5.9, 16], 60, 54), focus: [1.7, 6.2, 16], actors: { driver: driver() }, cast: kids(), S: S => { S.mirror = 1; } }); }
{ const t0 = B('empty'), d = B('sit') - t0;
  inside(t0, { cam: cam(d, [1.45, 6.0, 12.4], [1.7, 6.22, 16], [1.55, 6.1, 13.2], [1.7, 6.24, 16], 42, 40), focus: [1.7, 6.2, 16], actors: { driver: driver() }, cast: kids(), S: S => { S.mirror = 1; } }); }
inside(B('sit'), { cam: cam(0.95, [0.6, 3.9, 16.2], [2.8, 5.2, 12.9], [1.0, 4.2, 15.8], [2.8, 5.3, 12.9], 50, 46), focus: 'driver', actors: { driver: driver({ faces: [[0, 'baronGrin']], keys: [{ t: 0, ...DRIVE, Head: [0, 0.2, 0] }, { t: 0.4, ...DRIVE, Head: [0.05, -0.75, 0] }] }) }, cast: kids(), S: (S, t, lt) => { S.mist = [{ bus: true, p: [2.3, 4.9, 13.9], k: lt / 1.4, dir: [-0.5, 0, 0.8] }]; } });
{ const t0 = B('sit') + 0.95, d = B('first') - t0;
  inside(t0, { cam: cam(d, [1.0, 5.3, 16.0], [-0.9, 4.2, 10.6], [0.6, 5.0, 15.0], [-0.9, 4.2, 10.6], 46, 42), focus: 'hero', actors: { hero: heroB([-0.8, 0, 10.4], 0.35, { faces: [[0, 'scared']], keys: K({ LeftArm: [-0.8, 0, -0.6], RightArm: [-0.8, 0, 0.6] }), extra: shiver(0.06) }), driver: driver({ keys: K({ ...DRIVE, Head: [0, -0.75, 0] }), faces: [[0, 'baronGrin']] }) }, cast: kids(), S: (S, t, lt) => { S.mist = [{ bus: true, p: [0.6, 4.6, 13], k: lt / 1.3, dir: [-0.6, 0, -0.9] }, { bus: true, p: [-0.7, 4.0, 11.4], k: ramp(lt, 0.3, 1.3), dir: [0.2, 0.1, 0.6] }]; } }); }

// ===== 10-12. The three stops =====
{ const t0 = B('first'), d = B('deep') - t0;
  inside(t0, { cam: cam(d, [2.2, 5.6, 4.2], [-8, 5.2, 7.2], [1.0, 5.4, 4.8], [-8, 5.3, 7.4], 58, 54), focus: [-20, 5, 9], actors: { hero: heroB([-0.9, 0, 8.6], -1.7, { faces: [[0, 'shocked']], keys: K({ RightArm: [-1.2, 0, 0.2] }) }) }, cast: kids({ skip: [5] }) }); }
{ const t0 = B('deep'), d = B('lights') - t0;
  shot(t0, { cam: cam(d, RW(18, 6, 52), RW(-14, 7.5, 9), RW(15, 8, 50), RW(-15, 8, 9), 52), minD: 0, focus: [RIDE - 20, 7, 13], aperture: 0, actors: { driver: driver() }, cast: kids() }); }
{ const t0 = B('lights'), d = B('second') - t0;
  shot(t0, { cam: cam(d, RW(-18, 5, 31), RW(-50, 10.5, 12), RW(-22, 7.5, 25), RW(-50, 10.5, 12), 52, 48), minD: 0, focus: [RIDE - 45, 9, 12], aperture: 0 }); }
{ const t0 = B('second'), d = B('swings') - t0;
  shot(t0, { cam: cam(d, RW(-45, 7, -7), RW(-14, 5, 12), RW(-41, 6, -4), RW(-14, 5, 13), 54, 50), minD: 0, focus: [RIDE - 25, 5, 10], aperture: 0, actors: { driver: driver() }, cast: kids({ f: lookOut }) }); }
{ const t0 = B('swings'), d = 0.95;
  shot(t0, { cam: cam(d, RW(-15.5, 4.2, 0.5), RW(-26, 4.6, 12), RW(-17, 3.2, 2), RW(-26, 4.6, 13), 52, 48), minD: 0, focus: [RIDE - 25, 4, 10], aperture: 0 }); }
{ const t0 = B('swings') + 0.95, d = B('third') - t0;
  shot(t0, { cam: cam(d, RW(-11.6, 6.4, 8.8), RW(-3.6, 6.1, 10), RW(-10.2, 6.3, 9.2), RW(-3.6, 6.2, 10), 44, 42), minD: 0, focus: 'hero', actors: { hero: heroB([-3.75, 0, 9.95], -PI / 2, { faces: [[0, 'scared']], keys: K({ RightArm: [-1.1, 0, 0], LeftArm: [-0.6, 0, 0] }), extra: shiver(0.03) }) }, cast: kids({ f: lookOut }), S: S => { S.wind = 1; } }); }
{ const t0 = B('third'), d = B('window') - t0;
  shot(t0, { cam: cam(d, RW(-7.6, 6.6, 36), RW(-32, 7.4, 13), RW(-10, 6.2, 31), RW(-33, 7.0, 14), 54, 50), minD: 0, focus: [RIDE - 30, 6, 14], aperture: 0, actors: { me: { pos: [RIDE - 36.6, 1.0, 19.5], rotY: PI / 2, faces: [[0, 'stareSmile']], keys: K() } } }); }
inside(B('window'), { cam: cam(0.75, [-7.9, 4.7, 11.4], [-3.4, 4.6, 10.0], [-7.4, 4.7, 11.0], [-3.5, 4.6, 10.0], 48, 44), focus: 'hero', actors: { hero: heroB([-3.75, 0, 9.95], -1.45, { faces: [[0, 'curious'], [0.3, 'shocked']], keys: K({ RightArm: [-1.1, 0, 0] }) }) }, cast: kids() });
{ const t0 = B('window') + 0.75, d = B('yourstop') - t0;
  shot(t0, { cam: cam(d, RW(-20, 6.4, 21.4), RW(-36, 5.9, 19.5), RW(-25.6, 6.2, 20.4), RW(-36, 5.8, 19.5), 46, 42), minD: 0, focus: 'me', actors: { me: { pos: [RIDE - 36.1, 1.0, 19.5], rotY: PI / 2, faces: [[0, 'stareSmile']], keys: K({ RightArm: [-2.7, 0, -0.35] }), extra: waveR(7, 0.4) } } }); }
{ const t0 = B('yourstop'), d = B('home') - t0;
  inside(t0, { cam: cam(d, [0.4, 5.2, 16.2], [2.7, 5.2, 12.9], [0.9, 5.3, 15.8], [2.8, 5.3, 12.9], 48, 44), focus: 'driver', actors: { driver: driver({ faces: [[0, 'baronGrin']], keys: [{ t: 0, ...DRIVE, Head: [0, -0.6, 0] }, { t: 0.5, ...DRIVE, Head: [0.05, -0.8, 0.12], RightArm: [-1.0, 0, -0.7] }] }) }, cast: kids() }); }
{ const t0 = B('home'), d = B('foot') - t0;                                            // the doors open onto home
  inside(t0, { cam: cam(d, [1.6, 5.8, 10.0], [-7, 4.4, 14.6], [0.9, 5.4, 10.9], [-7, 4.5, 14.8], 58, 54), focus: [-12, 5, 14], actors: { hero: heroB([-1.6, 0, 13.0], -1.45, { faces: [[0, 'curious']], ...move([-1.2, 0, 13.0], [-2.3, 0, 13.2], 0.5, d), walk: { from: 0.5, until: d, cadence: 6 } }), me: { pos: [RIDE - 36.1, 1.0, 19.5], rotY: PI / 2, faces: [[0, 'stareSmile']], keys: K({ RightArm: [-2.7, 0, -0.35] }), extra: waveR(7, 0.4) } }, cast: kids(), S: (S, t, lt) => { S.door = ease.io(ramp(lt, 0.1, 0.65)); S.lock = 0; } }); }

// ===== 14-16. The other me, the cord, the sign =====
const doorOpen = S => { S.door = 1; S.lock = 0; };
{ const t0 = B('foot'), d = B('noticed') - t0;
  inside(t0, { cam: cam(d, [-9.4, 0.9, 15.8], [-3.6, 0.9, 13.2], [-8.6, 0.6, 15.4], [-3.8, 0.7, 13.2], 44, 40), focus: [-3.6, 0.5, 13.3], actors: { hero: heroB([-2.9, 0, 13.25], -PI / 2, { faces: [[0, 'curious']], keys: [{ t: 0, RightLeg: [0.1, 0, 0] }, { t: 0.7, RightLeg: [-0.75, 0, 0], Torso: [0.06, 0, 0] }], extra: (t, p) => { if (t > 0.7) p.RightLeg[0] += Math.sin(t * 14) * 0.05; } }) }, cast: kids(), S: doorOpen }); }
{ const t0 = B('noticed'), d = B('other') - t0;
  inside(t0, { cam: cam(d, [-8.8, 4.9, 14.2], [-2.9, 4.6, 13.2], [-8.0, 4.8, 13.9], [-2.9, 4.65, 13.2], 42, 38), focus: 'hero', actors: { hero: heroB([-2.9, 0, 13.25], -PI / 2, { faces: [[0, 'curious'], [0.3, 'shocked']] }) }, cast: kids(), S: S => { doorOpen(S); S.homeOut = 0.25; S.busLight = 0.55; } }); }
{ const t0 = B('other'), d = B('jump') - t0;
  shot(t0, { cam: cam(d, RW(-28.4, 6.6, 20.6), RW(-36, 5.9, 19.5), RW(-31.0, 6.3, 19.8), RW(-36, 5.95, 19.5), 40, 36), minD: 0, focus: 'me', actors: { me: { pos: [RIDE - 36.0, 1.0, 19.5], rotY: PI / 2, faces: [[0, 'stareSmile'], [0.85, 'stare']], keys: [{ t: 0, RightArm: [-2.7, 0, -0.35] }, { t: 0.85, RightArm: [-2.7, 0, -0.35] }, { t: 1.1, RightArm: [-2.7, 0, -0.35], Head: [0, 0, 0.35] }], extra: (t, p) => { if (t < 0.85) p.RightArm[2] += Math.sin(t * 7) * 0.4; } } }, S: (S, t, lt) => { S.homeLight = lt > 0.85 ? 0.55 + 0.25 * Math.sin(t * 40) : 1; } }); }
{ const t0 = B('jump'), d = B('pull1') - t0;
  inside(t0, { cam: cam(d, [1.5, 5.4, 8.2], [-2.6, 3.4, 13.2], [1.4, 5.2, 7.4], [-1.4, 3.6, 12.6], 58), focus: 'hero', actors: { hero: heroB([-2.9, 0, 13.2], -PI / 2, { path: { p: [-0.3, 0, 11.4], from: 0, to: 0.5, e: 'out', arc: 0.7 }, faces: [[0, 'scared']], keys: K({ LeftArm: [-1.2, 0, 0.7], RightArm: [-1.2, 0, -0.7], Torso: [-0.2, 0, 0] }) }) }, cast: kids(), S: (S, t, lt) => { S.env = 'house'; S.odo = 0; S.door = 1 - ease.in(ramp(lt, 0.15, 0.5)); S.lock = ramp(lt, 0.5, 0.6); } }); }
const puller = (d = {}) => heroB([0.45, 0, 6.4], 0, { faces: [[0, 'determined']], ...d });
{ const t0 = B('pull1'), d = B('pull2') - t0;
  inside(t0, { cam: cam(d, [-1.3, 4.6, 11.8], [1.0, 4.9, 6.4], [-1.0, 4.7, 11.0], [1.0, 5.0, 6.4], 50, 46), focus: 'hero', actors: { hero: puller({ faces: [[0, 'determined'], [0.83, 'worried']], keys: [{ t: 0, LeftArm: [-2.4, 0, 0] }, { t: 0.2, LeftArm: [-3.0, 0, 0] }, { t: 0.4, LeftArm: [-2.75, 0, 0], Torso: [0.1, 0, 0], y: -0.25 }, { t: 0.9, LeftArm: [-3.0, 0, 0], Head: [-0.25, 0, 0] }] }) }, cast: kids({ skip: [2] }), S: (S, t, lt) => { S.cord = bump(lt, 0.2, 0.8); S.cordZ = 6.5; } }); }
{ const t0 = B('pull2'), d = B('sign') - t0;
  inside(t0, { cam: cam(d, [-1.2, 3.2, 10.6], [1.1, 5.2, 6.4], [-0.9, 3.0, 9.9], [1.1, 5.3, 6.4], 54, 50), focus: 'hero', actors: { hero: puller({ faces: [[0, 'fierce'], [0.75, 'shocked']], keys: [{ t: 0, LeftArm: [-3.0, 0, 0], RightArm: [-2.7, 0, 0.75] }, { t: 0.25, LeftArm: [-2.7, 0, 0], RightArm: [-2.5, 0, 0.75], Torso: [0.15, 0, 0], y: -0.45 }, { t: 0.55, LeftArm: [-2.7, 0, 0], RightArm: [-2.5, 0, 0.75], y: -0.45 }, { t: 0.85, LeftArm: [-3.0, 0, 0], RightArm: [-2.7, 0, 0.75], Head: [-0.2, 0, 0] }] }) }, cast: kids({ skip: [2] }), S: (S, t, lt) => { S.cord = bump(lt, 0, 0.85) * 1.7; S.cordZ = 6.5; } }); }
{ const t0 = B('sign'), d = B('all') - t0;
  inside(t0, { cam: cam(d, [-1.2, 6.9, 10.2], [1.0, 5.2, 6.4], [-0.9, 6.6, 9.4], [1.2, 5.6, 6.5], 50, 46), focus: 'hero', actors: { hero: puller({ rotY: 0.35, faces: [[0, 'worried'], [0.7, 'curious']], keys: [{ t: 0, LeftArm: [-2.9, 0, 0] }, { t: 0.6, LeftArm: [-1.0, 0, 0], Head: [-0.5, 0.3, 0] }] }) }, cast: kids({ skip: [2] }) }); }
{ const t0 = B('all'), d = B('print') - t0;
  inside(t0, { cam: cam(d, [-1.35, 6.3, 5.9], [1.84, 6.5, 6.85], [-0.75, 6.55, 6.7], [1.84, 6.6, 6.9], 50, 44), focus: [1.84, 6.6, 6.9], key: 5, cast: kids({ skip: [2] }) }); }

// ===== 17-19. My own poster =====
const pr = (a, b) => (S, t) => { S.printing = 1; S.print = lerp(a, b, ramp(t, B('print') + 0.5, B('myface'))); };
{ const t0 = B('print'), d = B('sheet') - 0.35 - t0;
  inside(t0, { cam: cam(d, [0.5, 5.6, 4.6], [2.6, 5.0, 10.4], [0.7, 5.3, 5.8], [2.7, 4.8, 10.4], 52, 48), focus: [2.75, 5, 10.4], cast: kids(), S: pr(0, 1) }); }
{ const t0 = B('sheet') - 0.35, d = B('myface') - t0;
  inside(t0, { cam: cam(d, [0.5, 4.5, 6.7], [2.7, 4.1, 10], [0.7, 4.2, 7.1], [2.7, 3.7, 10], 50, 48), focus: [2.75, 3.8, 10], cast: kids(), S: pr(0, 1) }); }
{ const t0 = B('myface'), d = B('grey') - t0;
  inside(t0, { cam: cam(d, [0.8, 4.8, 2.6], [1.25, 4.1, 10], [0.9, 4.6, 3.4], [1.35, 4.0, 10], 48, 46), focus: 'hero', actors: { hero: heroB([-0.35, 0, 8.6], PI - 0.15, { faces: [[0, 'shocked']], keys: [{ t: 0, Head: [0, -0.7, 0] }, { t: 0.5, Head: [0, 0, 0] }] }) }, cast: kids({ skip: [2] }), S: S => { S.print = 1; } }); }
{ const t0 = B('grey'), d = B('eyes') - t0;
  inside(t0, { cam: cam(d, [0.4, 6.0, 9.8], [0, 3.6, 4.2], [0.3, 5.8, 9.0], [0, 3.7, 4.2], 50, 46), focus: [0, 3.8, 5.6], actors: { hero: heroB([0, 0, 3.4], 0, { grey: lt => 0.9 * ramp(lt, 0.15, 0.95), faces: [[0, 'scared']], keys: K({ LeftArm: [-1.9, 0, -0.6], RightArm: [-1.9, 0, 0.6], Head: [0.2, 0, 0] }), extra: shiver(0.05) }) }, cast: kids() }); }
{ const t0 = B('eyes'), d = B('v3') - t0;
  inside(t0, { cam: cam(d, [0.3, 4.8, 9.4], [0, 4.5, 3.4], [0.1, 4.7, 7.6], [0, 4.6, 3.4], 42, 38), focus: 'hero', actors: { hero: heroB([0, 0, 3.4], 0, { blink: false, grey: 0.9, faces: [[0, 'scared'], [0.35, 'stare']], keys: K({ Head: [0, 0, 0.05] }), extra: shiver(0.03) }) }, cast: kids() }); }
const stand = (pos, rotY, d = {}) => driver({ pos, rotY, keys: K({ LeftArm: [-0.1, 0, 0.12], RightArm: [-0.1, 0, -0.12] }), extra: undefined, ...d });
{ const t0 = B('v3'), d = B('soon') - t0;                                               // he gets up and walks down the aisle
  inside(t0, { cam: cam(d, [0.6, 2.3, 1.2], [0, 4.6, 9], [0.5, 2.6, 0.6], [0, 4.7, 8], 56, 52), focus: 'driver', actors: { driver: stand([0, 0, 10.4], PI, { path: { p: [0, 0, 7.8], from: 0, to: d, e: 'lin' }, walk: { from: 0, until: 9, cadence: 5, swing: 0.4 } }) }, cast: kids() }); }
inside(B('soon'), { cam: cam(1.0, [0.8, 4.0, 1.6], [0, 5.1, 7.4], [0.5, 4.3, 2.4], [0, 5.2, 7.4], 44, 40), focus: 'driver', actors: { driver: stand([0, 0, 7.4], PI, { faces: [[0, 'baronGrin']], keys: [{ t: 0 }, { t: 0.4, RightArm: [-1.5, 0, 0.2], Head: [0.12, 0, 0] }] }) }, cast: kids() });
{ const t0 = B('soon') + 1.0, d = B('wrong') - t0;
  inside(t0, { cam: cam(d, [-1.3, 6.4, 10.4], [-0.1, 3.7, 2.4], [-1.2, 6.2, 9.9], [-0.1, 3.7, 2.4], 48, 46), focus: 'hero', actors: { hero: heroB([-0.2, -0.5, 2.4], 0.05, { grey: 0.9, blink: false, faces: [[0, 'stare']], keys: K({ Head: [-0.3, 0, 0], LeftLeg: [0.3, 0, 0], RightLeg: [-0.35, 0, 0] }), extra: shiver(0.03) }), driver: stand([0.75, 0, 7.4], PI, { keys: K({ RightArm: [-1.45, 0, 0.1] }) }) }, cast: kids() }); }

// ===== 20-25. The names =====
{ const t0 = B('wrong'), d = B('walk') - t0;
  inside(t0, { cam: cam(d, [0.9, 4.4, 8.4], [-0.1, 4.5, 2.4], [0.5, 4.5, 7.4], [-0.1, 4.6, 2.4], 40, 36), focus: 'hero', actors: { hero: heroB([-0.1, 0, 2.4], 0.1, { blink: false, grey: lt => 0.9 - 0.3 * ramp(lt, 0.2, 0.7), faces: [[0, 'stare'], [0.35, 'determined']], keys: [{ t: 0, Head: [0.25, 0, 0] }, { t: 0.4, Head: [-0.05, 0, 0] }] }) }, cast: kids() }); }
const dayS = S => { S.noBus = true; S.noPole = true; S.dawn = 1; S.wind = 1.4; };
{ const t0 = B('walk'), d = 0.95;
  outside(t0, { cam: cam(d, [-10.4, 5.8, -4], [-21, 5.4, -4.4], [-10.6, 5.6, 1.6], [-21, 5.4, 1.4], 52), minD: 0, actors: { hero: hero([0, 0, 0], 0, { ...move([-19.2, 0.3, -5], [-19.2, 0.3, 0.8], 0, d), faces: [[0, 'sad']], keys: K({ RightArm: [-0.5, 0, -1.2], Head: [-0.1, -0.7, 0] }), walk: { from: 0, until: 9, cadence: 9, arms: 0.2 } }) }, S: dayS }); }
{ const t0 = B('walk') + 0.95, d = B('know') - t0;
  outside(t0, { cam: cam(d, [-16.2, 4.9, 11.6], [-19.6, 4.6, 3], [-16.6, 4.8, 11.2], [-19.8, 4.6, 4.4], 42, 40), actors: { hero: hero([0, 0, 0], 0.1, { ...move([-19.6, 0.3, 1.5], [-19.6, 0.3, 4.2], 0, d), faces: [[0, 'sad'], [0.5, 'determined']], keys: K({ Head: [-0.1, -0.3, 0] }), walk: { from: 0, until: 9, cadence: 9 } }) }, S: dayS }); }
const heroCall = { faces: [[0, 'shout']], grey: 0.3 };
{ const t0 = B('know'), d = B('nleo') - t0;
  inside(t0, { cam: cam(d, [0.7, 3.2, 7.7], [-0.1, 4.4, 2.6], [0.4, 3.3, 7.0], [-0.1, 4.6, 2.8], 48, 44), focus: 'hero', actors: { hero: heroB([-0.1, 0, 2.2], 0.1, { path: { p: [-0.1, 0, 2.9], from: 0.1, to: 0.6 }, grey: lt => 0.6 - 0.45 * ramp(lt, 0, d), faces: [[0, 'determined'], [0.7, 'shout']], keys: [{ t: 0 }, { t: 0.6, LeftArm: [-0.4, 0, 0.5], RightArm: [-0.4, 0, -0.5], Torso: [-0.08, 0, 0] }] }) }, cast: kids(), S: (S, t, lt) => { S.busCol = '#ffeab8'; } }); }
// a name flies to its kid as a golden light, and the colour comes back
function wake(beat, end, i, c0, c1, look, from) { const t0 = B(beat), d = B(end) - t0, [r, s] = SEAT[i], hd = [s * SEATX, 3.95, ROWS[r]], hit = beat === 'nleo' ? 0.38 : 0.2, turn = beat === 'sam' ? -0.7 : 0;
  inside(t0, { cam: cam(d, c0, look, c1, look, 46, 40), focus: KIDS[i].key, cast: kids({ f: (j, k, lt) => { const done = j < i ? 1 : j > i ? 0 : ramp(lt, hit, hit + 0.25); return { grey: 0.7 * (1 - done), ...(done ? { blink: j < i, faces: j < i ? [[0, 'happy']] : [[0, 'stare'], [hit, 'blink'], [hit + 0.13, 'curious'], [hit + 0.28, 'happy']] } : {}), ...(j === i ? { keys: [{ t: 0, ...SIT, Head: [0, turn, 0] }, { t: hit, ...SIT, Head: [0, turn, 0] }, { t: hit + 0.2, ...SIT, Head: [-0.15, turn - s * 0.4 * (turn ? 0.3 : 1), 0] }] } : {}) }; } }),
    S: (S, t, lt) => { S.busCol = '#ffeab8'; S.orbs = [{ bus: true, a: from, b: [hd[0], hd[1] - 0.7, hd[2] + 1.3], k: ramp(lt, 0, hit + 0.02) * 0.999 }]; S.bursts = [{ bus: true, p: hd, k: ramp(lt, hit, hit + 0.9), n: 60, spread: 2.4, up: 0.8, col: '#ffc850' }]; S.booms = [{ bus: true, p: [hd[0], hd[1] + 1, hd[2] + 2.4], k: ramp(lt, hit, hit + 0.5), size: 3 }]; } }); }
wake('nleo', 'nora', 0, [-0.7, 4.5, -5.0], [-1.0, 4.4, -5.7], [-3.0, 3.7, -9.5], [0, 4.6, -2]);
wake('nora', 'sam', 1, [-1.0, 4.4, 13.0], [-1.2, 4.3, 12.4], [-3.0, 3.7, 8], [0, 4.6, 5]);
wake('sam', 'ruby', 2, [-0.7, 4.9, 11.0], [-0.4, 4.8, 10.6], [3.0, 3.8, 8], [0, 4.6, 5]);
wake('ruby', 'color', 3, [-0.6, 4.5, 9.4], [-0.9, 4.4, 8.7], [-3.0, 3.7, 4.5], [0, 4.6, 1]);
const waveGrey = (at, sp) => (i, k, lt, s, r) => { const u = i < 4 ? 1 : ramp(lt, at + (5 - r) * sp, at + (5 - r) * sp + 0.25); return { grey: 0.7 * (1 - u), blink: u === 1, faces: [[0, u > 0.5 ? (i % 2 ? 'happy' : 'cheer') : 'stare']], keys: K({ ...SIT, Head: [0, u * -s * 0.3, 0] }) }; };
const waveFx = (at, sp) => (S, t, lt) => { S.busCol = '#ffe8b0'; S.bursts = [0, 1, 2, 3, 4].flatMap(r => [-1, 1].map(s => ({ bus: true, p: [s * SEATX, 4, ROWS[r]], k: ramp(lt, at + (5 - r) * sp, at + (5 - r) * sp + 0.8), n: 50, spread: 2.2, up: 0.8, seed: r * 2 + s + 4 }))); };
inside(B('color'), { cam: cam(1.15, [-0.2, 6.2, 11.6], [0, 3.2, 0], [-0.2, 5.4, 9.4], [0, 3.2, -2], 70, 66), focus: [0, 4, 2], cast: kids({ f: waveGrey(0.05, 0.16) }), S: waveFx(0.05, 0.16) });
{ const t0 = B('color') + 1.15, d = B('names') - t0;
  shot(t0, { camBus: true, minD: 0, cam: cam(d, [-13.4, 4.5, 0], [-3, 4.1, -0.5], [-12.8, 4.4, 4.5], [-3, 4.0, 4.5], 46), focus: 'leo', actors: { driver: driver({ faces: [[0, 'baronMad']] }) }, cast: kids({ f: (i, k, lt, s) => ({ grey: 0, blink: true, faces: [[0, i % 2 ? 'happy' : 'cheer']], keys: K({ ...SIT, Head: [0, -1.1, 0], ...(i % 3 === 0 ? { RightArm: [-2.6, 0, -0.2] } : {}) }), ...(i % 3 === 0 ? { extra: waveR(10, 0.35) } : {}) }) }), S: S => { S.busCol = '#ffe8b0'; } }); }
{ const t0 = B('names'), d = B('hands') - t0;                                          // twelve kids stand up
  inside(t0, { cam: cam(d, [1.3, 4.4, 11.4], [-1.6, 3.2, 3], [1.1, 4.7, 10.6], [-1.6, 3.9, 3], 62, 58), focus: [0, 4, 4], cast: kids({ f: (i, k, lt, s, r) => ({ ...move([s * SEATX, -0.7, ROWS[r]], [s * 3.35, 0, ROWS[r] + 0.1], 0.05 + (i % 4) * 0.06, 0.4 + (i % 4) * 0.06, 'out'), grey: 0, blink: true, faces: [[0, 'determined']], keys: [{ t: 0.05, ...SIT }, { t: 0.45, LeftLeg: [0, 0, 0], RightLeg: [0, 0, 0] }] }) }), S: S => { S.busCol = '#ffe8b0'; } }); }
{ const t0 = B('hands'), d = B('mine') - t0;
  inside(t0, { cam: cam(d, [1.2, 4.6, 11.0], [-1.7, 4.8, 3], [0.9, 4.9, 9.8], [-1.7, 5.0, 2], 58, 54), focus: [1.9, 5.5, 5], cast: kids({ f: standing((i, lt) => ease.out(ramp(lt, 0.05 + (i % 6) * 0.1, 0.35 + (i % 6) * 0.1))) }), S: (S, t, lt) => { S.busCol = '#ffe8b0'; S.cordAll = 0.25 * ramp(lt, 0.3, 1.0); } }); }
{ const t0 = B('mine'), d = B('no') - t0;
  inside(t0, { cam: cam(d, [-1.3, 4.9, 11.6], [0.8, 5.0, 6.4], [-0.9, 5.1, 10.6], [1.0, 5.2, 6.4], 48, 42), focus: 'hero', actors: { hero: puller({ keys: [{ t: 0, LeftArm: [-1.4, 0, 0] }, { t: 0.4, LeftArm: [-3.0, 0, 0] }], faces: [[0, 'determined'], [0.45, 'happy']] }) }, cast: kids({ f: standing() }), S: (S, t, lt) => { S.busCol = '#ffe8b0'; S.cordAll = 0.25; } }); }
{ const t0 = B('no'), d = B('pull') - t0;
  inside(t0, { cam: cam(d, [0.7, 3.8, 4.4], [0, 5.0, 11.5], [0.4, 4.0, 5.2], [0, 5.1, 10.4], 52, 48), focus: 'driver', actors: { driver: stand([0, 0, 13], PI, { path: { p: [0, 0, 10], from: 0, to: 0.9, e: 'out' }, faces: [[0, 'baronMad'], [0.5, 'baronShout']], keys: [{ t: 0 }, { t: 0.35, LeftArm: [-1.5, 0, 0.35], RightArm: [-1.5, 0, -0.35], Torso: [0.15, 0, 0] }], extra: shiver(0.06) }) }, cast: kids({ f: standing() }), S: (S, t) => { S.cordAll = 0.25; S.busLight = 0.75 + 0.25 * Math.sin(t * 40); } }); }
inside(B('pull'), { cam: cam(0.42, [0.0, 4.6, 11.6], [0.3, 4.8, 2], [0.0, 4.3, 10.8], [0.3, 4.6, 2], 66, 62), focus: 'hero', actors: { hero: puller({ keys: [{ t: 0, LeftArm: [-3.0, 0, 0] }, { t: 0.2, LeftArm: [-2.7, 0, 0], y: -0.5, Torso: [0.15, 0, 0] }], faces: [[0, 'shout']] }) }, cast: kids({ f: (i, k, lt, s, r) => { const a = standing(() => 1, 'shout')(i, k, lt, s, r), y = -0.5 * ramp(lt, 0, 0.18); return { ...a, pos: [a.pos[0], y, a.pos[2]] }; } }), S: (S, t, lt) => { S.busCol = '#ffe8b0'; S.cordAll = 0.25 + ramp(lt, 0, 0.18); S.bell = 1; S.lurch = ramp(lt, 0.15, 0.4); } });
{ const t0 = B('pull') + 0.42, d = B('off') - t0;                                       // the bus skids to a stop
  outside(t0, { cam: cam(d, [-16.5, 3.4, 27], [-6, 4.6, 0], [-16.2, 3.2, 25], [-7, 4.6, 4], 54, 50), minD: 0, blur: 3, focus: [-6, 4, 8], actors: { driver: driver({ faces: [[0, 'baronScared']] }) }, cast: kids({ f: standing() }), S: (S, t, lt) => { const k = ease.out(clamp01(lt / d)); S.bus = { p: [STOP_BUS[0], FLOOR, lerp(-22, STOP_BUS[2], k)], ry: 0.12 * k + bump(lt, 0, d) * 0.12, rz: Math.sin(lt * 9) * 0.03 }; S.odo = 0; S.brake = 1; S.exhaust = 1; S.bursts = [0, 1, 2].map(j => ({ p: [-9.5 + j * 4, 0.4, lerp(-12, 4, k)], k: ((lt * 2.2 + j * 0.3) % 1), n: 60, col: '#ffa040', spread: 3.5, up: 1.4, grav: 2, seed: j + 3 })); } }); }
const SKID = S => { S.bus = { p: STOP_BUS, ry: 0.12 }; S.odo = 0; S.lock = 0; };
{ const t0 = B('off'), d = 0.95;                                                        // everybody pours out of the doors
  outside(t0, { cam: cam(d, [-19.4, 4.4, 21], [-10.6, 3.9, 8.6], [-19.0, 4.8, 22], [-12, 3.9, 9.6], 52, 54), minD: 0, blur: 3, focus: 'leo', cast: (t, lt) => { const o = {}; KIDS.forEach((k, i) => { const s0 = i * 0.075 - 0.25, p1 = [-15.2 - (i % 3) * 1.9, 0.3, 11.5 + Math.floor(i / 3) * 2.2]; o[k.key] = { idx: i, blink: true, ...move([-8.2, 1.7, 8.7], p1, s0, s0 + 0.85), rotY: Math.atan2(p1[0] + 8.2, p1[2] - 8.7), faces: [[0, 'cheer']], keys: K(i % 2 ? { LeftArm: [-2.8, 0, 0.3], RightArm: [-2.8, 0, -0.3] } : {}), extra: run(16) }; }); return o; }, S: (S, t, lt) => { SKID(S); S.door = ease.out(clamp01(lt / 0.15)); S.bursts = [{ p: [-11, 4, 8.8], k: ramp(lt, 0, 0.8), n: 160, spread: 5, up: 1, grav: 2 }]; } }); }
{ const t0 = B('off') + 0.95, d = B('morning') - t0;
  outside(t0, { cam: cam(d, [-13.4, 5.2, 29], [-16.6, 4.4, 14], [-14.4, 4.8, 26.6], [-16.8, 4.3, 14], 52, 48), minD: 0, focus: 'hero', actors: { hero: hero([-15.9, 0.3, 16.6], 0.25, { faces: [[0, 'cheer']], keys: K({ RightArm: [-2.8, 0, -0.3], LeftArm: [-0.4, 0, 1.5] }), extra: jumping(8) }) }, cast: (t, lt) => { const o = {}; KIDS.forEach((k, i) => { const p = i === 0 ? [-13.6, 0.3, 16.6] : [-13.2 - ((i - 1) % 4) * 2.35, 0.3, 13.6 - Math.floor((i - 1) / 4) * 2.6]; o[k.key] = { idx: i, blink: true, pos: p, rotY: 0.15, faces: [[0, i % 2 ? 'cheer' : 'happy']], keys: K(i === 0 ? { LeftArm: [-2.8, 0, 0.3], RightArm: [-0.4, 0, -1.5] } : { LeftArm: [-2.8, 0, 0.3], RightArm: [-2.8, 0, -0.3] }), extra: jumping(6 + i % 3) }; }); return o; }, S: (S, t, lt) => { SKID(S); S.door = 1; S.bursts = [{ p: [-16, 9, 14], k: ramp(lt, 0, 0.9), n: 200, spread: 7, grav: 3, col: '#ffe080' }]; } }); }

// ===== 26-30. Morning, Walter =====
const mornS = f => (S, t, lt) => { S.noPole = true; S.noBus = true; S.dawn = 1; S.blank = 1; S.showOld = false; f?.(S, t, lt); };
const pair = { hero: hero([-17.6, 0.3, 1.6], -PI / 2 + 0.2, { faces: [[0, 'curious']], keys: K({ Head: [-0.2, 0, 0] }) }), leo: hero([-17.6, 0.3, -1.4], -PI / 2 - 0.1, { faces: [[0, 'happy']], keys: K({ Head: [-0.2, 0, 0] }) }) };
{ const t0 = B('morning'), d = B('except') - t0;
  outside(t0, { cam: cam(d, [-6.4, 7.4, 8], [WALLX, 6.2, -2.6], [-8.6, 6.8, 5], [WALLX, 6.0, -3], 54, 50), minD: 0, focus: [WALLX, 6, -2], aperture: 0, actors: pair, S: mornS((S, t, lt) => { S.blank = i => ramp(lt, 0.05 + i * 0.05, 0.3 + i * 0.05); }) }); }
{ const t0 = B('except'), d = B('oldest') - t0 + 0.25;
  outside(t0, { cam: cam(d, [-15.6, 5.4, 3.4], [WALLX, 4.5, -1.8], [-16.4, 5.0, 2.0], [WALLX, 4.4, -2], 46, 42), minD: 0, focus: [WALLX, 4.4, -2], aperture: 0, S: mornS((S, t, lt) => { S.peel = ease.in(ramp(lt, 0.2, 1.1)); }) }); }
{ const t0 = B('oldest') + 0.25, d = B('boy') - t0;
  outside(t0, { cam: cam(d, [-15.4, 4.9, -0.2], [WALLX, 4.3, -2], [-17.0, 4.5, -1.6], [WALLX, 4.3, -2], 42, 38), minD: 0, focus: [WALLX, 4.3, -2], aperture: 0, actors: { hero: hero([-20.4, 0.3, -5.4], -0.9, { faces: [[0, 'shocked']], keys: K({ Head: [0, -0.2, 0], RightArm: [-1.5, 0, 0.1] }) }) }, S: mornS(S => { S.peel = 1; }) }); }
{ const t0 = B('boy'), d = B('very') - t0;
  outside(t0, { cam: cam(d, [-18.4, 4.1, -2.3], [WALLX, 4.2, -2], [-19.0, 4.8, -2.0], [WALLX, 4.75, -2], 44, 36), minD: 0, focus: [WALLX, 4.6, -2], aperture: 0, S: mornS(S => { S.peel = 1; }) }); }
{ const t0 = B('very'), d = 1.05;                                                        // the driver ... and who he really is
  inside(t0, { cam: cam(d, [0.8, 5.0, 16.4], [2.8, 5.1, 12.9], [1.2, 5.2, 16.0], [2.8, 5.2, 12.9], 48, 44), focus: 'driver', actors: { driver: driver({ keys: K({ ...DRIVE, Head: [0.05, -0.3, 0] }) }) }, S: (S, t, lt) => { S.busLight = lt > 0.8 ? 0.3 + 0.5 * Math.abs(Math.sin(t * 50)) : 1; } });
  const t1 = t0 + 1.05, d1 = B('night') - t1;
  inside(t1, { cam: cam(d1, [0.6, 5.2, 16.4], [2.8, 4.9, 12.9], [0.9, 5.2, 16.0], [2.8, 5.0, 12.9], 46, 42), focus: 'walter', actors: { walter: driver({ scale: 0.85, pos: [DRIVER[0], 1.15, DRIVER[2] - 0.2], grey: 0.7, faces: [[0, 'sad']], keys: K({ ...DRIVE, Head: [0.08, -0.35, 0] }) }) }, S: (S, t, lt) => { S.busLight = lt < 0.15 ? 0.3 : 0.9; S.busCol = '#c8dcff'; } }); }
{ const t0 = B('night'), d = B('came') - t0;
  outside(t0, { cam: cam(d, [-9.6, 5.2, 19], [-15.2, 5.0, 7], [-10.4, 4.8, 17], [-15.0, 5.0, 7.4], 50, 46), actors: { hero: hero([-15.6, 0.3, 8.0], 0.5, { faces: [[0, 'determined']], keys: [{ t: 0, Head: [0, 0.2, 0] }, { t: 1.0, Head: [0, 0.2, 0] }, { t: 1.4, Head: [0, 0.8, 0] }] }) }, S: S => { S.noBus = true; S.wind = 1.4; } }); }
{ const t0 = B('came'), d = B('said') - t0;
  outside(t0, { cam: cam(d, [-17.8, 5.6, 19], [-8, 4.6, -6], [-17.6, 5.4, 18], [-8, 4.6, -4], 50, 48), focus: [-6, 4, 0], actors: { hero: hero([-15.2, 0.3, 9.4], 2.4, { faces: [[0, 'determined']] }), driver: driver() }, S: drive(-44, -20, d, { x: STOP_BUS[0] }) }); }
{ const t0 = B('said'), d = B('walter') - t0;
  outside(t0, { cam: cam(d, [-12.6, 4.7, 15.6], [-15.2, 4.6, 8.4], [-12.7, 4.7, 14.6], [-15.1, 4.7, 8.4], 42, 38), actors: { hero: hero([-15.2, 0.3, DOORW[1]], PI / 2 - 0.5, { faces: [[0, 'neutral'], [0.4, 'sad']], keys: [{ t: 0, Head: [0, 0, 0] }, { t: 0.7, Head: [-0.15, 0, 0], RightArm: [-0.9, 0, 0] }] }) }, S: (S, t, lt) => { S.exhaust = 0.5; S.mist = [{ p: [-14.3, 4.6, 9], k: ramp(lt, 0.2, 1), dir: [0.6, 0.1, 0.5] }]; } }); }
{ const t0 = B('walter'), d = B('quiet') - t0;
  inside(t0, { set: 'street', cam: cam(d, [0.5, 5.0, 16.4], [2.8, 5.1, 12.9], [1.0, 5.2, 16.0], [2.8, 5.2, 12.9], 48, 42), focus: 'driver', actors: { driver: driver({ faces: [[0, 'baron'], [0.3, 'baronScared']], keys: [{ t: 0, ...DRIVE }, { t: 0.4, ...DRIVE, Head: [-0.05, -0.8, 0], RightArm: [-0.7, 0, 0] }], grey: 0 }) }, S: (S, t, lt) => { S.orbs = [{ bus: true, a: [-5, 4.2, 13.6], b: [2.6, 5.2, 13.8], k: ramp(lt, 0, 0.32) * 0.999 }]; S.bursts = [{ bus: true, p: [2.8, 5.0, 13.4], k: ramp(lt, 0.3, 1.2), n: 110, spread: 2.6, up: 1 }]; } }); }
const dying = lt => { const k = clamp01(1 - lt / 0.7); return k * (0.6 + 0.4 * Math.abs(Math.sin(lt * 45))); };
{ const t0 = B('quiet'), d = B('opened') - t0;
  outside(t0, { cam: cam(d, [-13.2, 4.6, 27.5], [-7.2, 5.0, 12], [-13.8, 4.6, 26], [-7.6, 5.0, 12], 50, 46), minD: 0, focus: [-6, 5, 12], actors: { hero: hero([-15.2, 0.3, DOORW[1]], PI / 2, { faces: [[0, 'curious']] }) }, S: (S, t, lt) => { const k = dying(lt); S.head = k; S.dest = k; S.busLight = 0.12 + 0.88 * k; S.exhaust = k; } }); }
const warm = (S, k = 1) => { S.head = 0; S.dest = 0; S.busLight = 0.9 * k; S.busCol = '#ffd890'; S.lock = 0; };
{ const t0 = B('opened'), d = B('little') - t0;
  outside(t0, { cam: cam(d, [-19.6, 5.0, 14.4], [-10.6, 4.4, 8.3], [-18.2, 4.8, 13], [-10.8, 4.3, 8.3], 50, 46), minD: 0, actors: { hero: hero([-16.6, 0.3, 6.2], PI / 2 - 0.3, { faces: [[0, 'curious']] }), walter: { inBus: true, scale: 0.85, pos: [-2.4, 0, DOORZ], rotY: -PI / 2, blink: true, faces: [[0, 'worried']], keys: K() } }, S: (S, t, lt) => { warm(S, ramp(lt, 0, 0.4)); S.door = ease.io(ramp(lt, 0.1, 0.6)); S.mist = [{ p: [-10.5, 2, DOORW[1]], k: ramp(lt, 0.1, 1), dir: [-1, 0, 0] }]; } }); }
{ const t0 = B('little'), d = B('wayhome') - t0;
  outside(t0, { cam: cam(d, [-19.6, 3.4, 11.6], [-11.4, 3.6, 8.3], [-19.8, 3.4, 11.4], [-13.6, 3.2, 8.3], 44, 42), minD: 0, focus: 'walter', actors: { walter: { scale: 0.85, blink: true, ...move([-10.4, 1.7, DOORW[1]], [-14.2, 0.3, DOORW[1]], 0, d), rotY: -PI / 2 + 0.2, faces: [[0, 'curious']], keys: K(), walk: { from: 0, until: d, cadence: 9 } } }, S: S => { warm(S); S.door = 1; } }); }
{ const t0 = B('wayhome'), d = 0.95;
  outside(t0, { cam: cam(d, [-15.0, 4.2, 19.6], [-15.8, 3.6, 8.2], [-15.2, 4.1, 18.4], [-15.8, 3.7, 8.2], 44, 42), minD: 0, focus: 'walter', actors: { hero: hero([-17.2, 0.3, 8.3], PI / 2 - 0.35, { faces: [[0, 'happy']], keys: [{ t: 0, Head: [0.15, 0, 0] }, { t: 0.7, Head: [0.15, 0, 0], LeftArm: [-1.1, 0, 0] }] }), walter: { scale: 0.85, blink: true, pos: [-14.2, 0.3, 8.3], rotY: -PI / 2 + 0.35, faces: [[0, 'curious'], [0.5, 'happy']], keys: K({ Head: [-0.25, 0, 0] }) } }, S: S => { warm(S); S.door = 1; } });
  const t1 = t0 + 0.95, d1 = DURATION - t1;
  outside(t1, { cam: cam(d1, [-15.8, 4.6, 1.8], [-15.4, 4.4, 14], [-16.0, 7.4, 0.2], [-15.3, 5.2, 16], 50, 54), minD: 0, focus: 'hero', actors: { hero: hero([0, 0, 0], 0, { ...move([-16.9, 0.3, 11.6], [-16.4, 0.3, 14.2], 0, d1), walk: { from: 0, until: 9, cadence: 7, arms: 0.4 }, faces: [[0, 'happy']], keys: K({ LeftArm: [-0.1, 0, 0.35], Head: [0, 0.35, 0] }) }), walter: { idx: 1, scale: 0.85, ...move([-14.3, 0.3, 11.6], [-13.8, 0.3, 14.2], 0, d1), rotY: 0, walk: { from: 0, until: 9, cadence: 8, arms: 0.4 }, faces: [[0, 'happy']], keys: K({ RightArm: [-0.1, 0, -0.45], Head: [0, -0.35, 0] }) } }, S: S => { warm(S); S.door = 1; } }); }

S_.forEach((s, i) => { s.to = i + 1 < S_.length ? S_[i + 1].from : DURATION + 1; });
export const SHOTS = S_;
