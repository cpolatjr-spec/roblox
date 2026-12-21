// "The Perfect Test". Shots are tied to narration lines (LINES) and story beats (BEATS) from timeline.js.
// Sets (util.js): 'class' classroom at the origin (front wall/board at z -24, students face -z), 'hall' corridor at x 300,
// 'ext' the school's front at x -500 (gates at z 56), 'lib' the library at x 700.
// Bone angles [x, y, z]: x < 0 swings a limb forward; LeftArm z > 0 / RightArm z < 0 raise arms sideways; Head x < 0 lifts the chin.
// rotY: 0 faces +z, PI faces -z. Times in keys/faces/paths/cams are seconds from the shot start. +x is screen-left when
// the camera looks toward +z (screen-right when it looks toward -z).
import { DURATION, LINES, BEATS, CAPTIONS } from './timeline.js';
import { ease, ramp, lerp, clamp01, bump, CLASS, COLS, ROWS, HERO_D, MAYA_D, TDESK, SEAT_Y, DESK_Y, DOOR, HALL, EXT, LIB, sitPose } from './util.js';
export { DURATION, CAPTIONS, BEATS, LINES };

const L = i => LINES[i].from, E = i => LINES[i].to, B = k => BEATS[k];
const PI = Math.PI;
const HX = HALL.x, XX = EXT.x, LX = LIB.x;

// ---------------- camera helpers ----------------
// orbit camera: target point, yaw (0 = camera on the +z side looking -z), pitch (up), distance
const oc = (tg, yaw, pitch, d) => [tg[0] + Math.sin(yaw) * Math.cos(pitch) * d, tg[1] + Math.sin(pitch) * d, tg[2] + Math.cos(yaw) * Math.cos(pitch) * d];
const cam = (dur, a, b, fa = 40, fb = fa) => [{ t: 0, pos: a[0], look: a[1], fov: fa }, { t: dur, pos: b[0], look: b[1], fov: fb }];
const orb = (dur, tg, y0, y1, p0, p1, d0, d1, fa = 40, fb = fa, tg2 = tg) => cam(dur, [oc(tg, y0, p0, d0), tg], [oc(tg2, y1, p1, d1), tg2], fa, fb);

// ---------------- poses ----------------
const seatAt = (x, z) => [x, SEAT_Y, z + 1.9];
const HERO_SEAT = seatAt(...HERO_D), MAYA_SEAT = seatAt(...MAYA_D);
const HEAD_SEAT = [HERO_SEAT[0], 4.75, HERO_SEAT[2]], HEAD_MAYA = [MAYA_SEAT[0], 4.75, MAYA_SEAT[2]];
const PAPER = [HERO_D[0] - 0.2, DESK_Y + 0.15, HERO_D[1] + 0.2];
const SIT = { ...sitPose };
const writeArms = { RightArm: [-1.12, 0.25, 0.05], LeftArm: [-1.0, -0.3, -0.05], Head: [0.45, 0, 0] };
const writing = (rate = 9, amp = 0.06) => (t, p) => { p.RightArm[1] += Math.sin(t * rate) * amp * 2; p.RightArm[0] += Math.sin(t * rate * 2.1) * amp; p.Head[1] += Math.sin(t * 0.7) * 0.05; };
const shaking = (amp = 0.04) => (t, p) => { p.RightArm[0] += Math.sin(t * 43) * amp; p.RightArm[2] += Math.cos(t * 37) * amp; p.Head[2] += Math.sin(t * 29) * amp * 0.5; };
const sitK = (o = {}) => [{ t: 0, ...SIT, ...o }];
const run = (rate = 13, amp = 1) => (t, p) => { const ph = t * rate, s = Math.sin(ph); p.LeftLeg[0] = -s * amp; p.RightLeg[0] = s * amp; p.LeftArm[0] += s * 1.0 * amp; p.RightArm[0] -= s * 1.0 * amp; p.y = Math.abs(Math.cos(ph)) * 0.3; p.Torso[0] = 0.15; };
const idleHead = (amp = 0.15) => (t, p, i) => { p.Head[1] += Math.sin(t * 0.8 + i) * amp; };
const sitHero = (d = {}) => ({ pos: HERO_SEAT, rotY: PI, faces: [[0, 'determined']], keys: sitK(writeArms), prop: 'pencil', extra: writing(), ...d });
const sitMaya = (d = {}) => ({ pos: MAYA_SEAT, rotY: PI, faces: [[0, 'neutral']], keys: sitK({ RightArm: [-1.0, 0, 0], LeftArm: [-1.0, 0, 0], Head: [0.3, 0, 0] }), extra: idleHead(0.1), ...d });
const grimAt = (pos, rotY, d = {}) => ({ pos, rotY, scale: 1.2, faces: [[0, 'smug']], keys: [{ t: 0, Head: [0.05, 0, 0], LeftArm: [0, 0, 0.05], RightArm: [0, 0, -0.05] }], ...d });

// ---------------- classmates ----------------
const SEATS = []; for (const x of COLS) for (const z of ROWS) if (!(x === HERO_D[0] && z === HERO_D[1]) && !(x === MAYA_D[0] && z === MAYA_D[1])) SEATS.push([x, z]);
// mix the seats so old men, kids and girls sit spread out
const ORDER = [3, 10, 15, 6, 0, 13, 8, 17, 1, 11, 5, 14, 9, 2, 16, 7, 12, 4];
const seatOf = i => SEATS[ORDER[i]];
function classExtras(mode = 'write', o = {}) {
  return (t, lt) => SEATS.map((_, i) => {
    const [x, z] = seatOf(i), pos = seatAt(x, z);
    if (mode === 'write') return { pos, rotY: PI, faces: [[0, i % 3 ? 'determined' : 'worried']], keys: sitK(writeArms), extra: writing(8 + (i % 4), 0.05) };
    if (mode === 'idle') return { pos, rotY: PI, faces: [[0, i % 4 ? 'neutral' : 'sad']], keys: sitK({ RightArm: [-1.0, 0, 0], LeftArm: [-1.0, 0, 0], Head: [0.05, 0, 0] }), extra: idleHead(0.2) };
    if (mode === 'gasp') { const k = o.at ?? 0; return { pos, rotY: PI, faces: [[0, 'neutral'], [k, 'shocked']], keys: [{ t: 0, ...SIT, RightArm: [-1.0, 0, 0], LeftArm: [-1.0, 0, 0] }, { t: k + 0.25, ...SIT, y: -1.35, RightArm: [-2.2, 0, -0.3], LeftArm: [-2.2, 0, 0.3], Head: [-0.25, 0, 0], Torso: [-0.15, 0, 0] }] }; }
    if (mode === 'look') { const yaw = Math.atan2((o.to?.[0] ?? 0) - pos[0], (o.to?.[2] ?? 4) - pos[2]) - PI; return { pos, rotY: PI, faces: [[0, o.face || 'shocked']], keys: sitK({ RightArm: [-1.0, 0, 0], LeftArm: [-1.0, 0, 0], Head: [-0.05, Math.max(-1.2, Math.min(1.2, -yaw)), 0] }) }; }
    if (mode === 'run') { const t0 = (o.at ?? 0) + (i % 6) * 0.18 + Math.floor(i / 6) * 0.1, d = Math.hypot(pos[0] - DOOR[0], pos[2] - DOOR[1]), dur = d / 11;
      const k = clamp01((lt - t0) / dur); if (lt > t0 + dur) return null;
      const stand = [pos[0], 0, pos[2]];
      const p = lt < t0 ? [pos[0], lerp(SEAT_Y, 0, clamp01((lt - t0 + 0.3) / 0.3)), pos[2]] : [lerp(stand[0], DOOR[0] + 1, k), 0, lerp(stand[2], DOOR[1], k)];
      return { pos: p, rotY: Math.atan2(DOOR[0] - pos[0], DOOR[1] - pos[2]), faces: [[0, 'scared']], keys: lt < t0 ? sitK({ RightArm: [-1.4, 0, 0], LeftArm: [-1.4, 0, 0] }) : [{ t: 0 }], extra: lt < t0 ? undefined : run(14, 0.9) }; }
    if (mode === 'cheer') { const t0 = o.at?.(i) ?? 0, up = lt > t0; return { pos: up ? [pos[0], Math.abs(Math.sin((lt - t0) * 7 + i)) * 0.6, pos[2]] : pos, rotY: PI + (up ? Math.sin(i) * 0.6 : 0), faces: [[0, up ? 'cheer' : 'worried']],
      keys: up ? [{ t: 0, LeftArm: [-0.2, 0, 2.6], RightArm: [-0.2, 0, -2.6], Head: [i < 6 ? 0.2 : -0.3, 0, 0] }] : sitK({ RightArm: [-1.0, 0, 0], LeftArm: [-1.0, 0, 0], Head: [0.3, 0, 0] }), prop: up ? 'paper' : undefined, propRot: [PI, 0, 0] }; }
    if (mode === 'attentive') return { pos, rotY: PI, faces: [[0, i % 3 ? 'curious' : 'happy']], keys: sitK({ RightArm: i % 4 === 0 ? [-2.9, 0, -0.2] : [-1.0, 0, 0], LeftArm: [-1.0, 0, 0], Head: [-0.1, 0, 0] }), extra: idleHead(0.1) };
    return null;
  });
}
const HALL_ORDER = [9, 15, 7, 6, 8, 10, 0, 11, 12, 13, 1, 14, 16, 17, 2, 3, 4, 5], HALL_SLOT = []; HALL_ORDER.forEach((x, k) => { HALL_SLOT[x] = k; });
// hallway crowd: students at the lockers on both sides, some walking
function hallExtras(o = {}) {
  return (t, lt) => SEATS.map((_, j) => { const i = HALL_SLOT[j];
    const side = i % 2 ? 1 : -1, z = -12 - i * 4.2 - (i % 3) * 1.1;
    if (i % 5 === 2) { const z0 = z; return { pos: [HX + side * 2.5, 0, z0], path: { p: [HX + side * 2.5, 0, z0 - 30], from: 0, to: 12, e: 'lin' }, rotY: PI, faces: [[0, 'neutral']], keys: [{ t: 0 }], walk: { cadence: 7 } }; }
    return { pos: [HX + side * 6.3, 0, z], rotY: side > 0 ? -PI / 2 + (i % 3 - 1) * 0.5 : PI / 2 + (i % 3 - 1) * 0.5, faces: [[0, ['neutral', 'sad', 'worried', 'curious'][i % 4]]],
      keys: [{ t: 0, Head: [0.1, 0, 0], RightArm: i % 4 === 0 ? [-1.3, 0, 0.2] : [0, 0, -0.08], LeftArm: [0, 0, 0.08] }], prop: i % 4 === 0 ? 'book' : undefined, extra: idleHead(0.25) };
  });
}

// ---------------- the state of the world (defaults per time; shots can change it with S) ----------------
export function baseState(t) {
  const S = { set: 'class' };
  S.night = t >= B('night') && t < B('fri2');
  S.clock = t < B('four') - 0.1 ? [3, 59, 58 + (Math.floor(t * 1.0) % 2)] : t < B('four') ? [3, 59, 59] : [4, 0, (t - B('four')) * 1.0];
  // the countdown timer
  const T1 = [B('friday'), B('finished') + 0.6, 1800, 1], T2 = [B('v2') + 1.2, B('zero2') + 0.3, 1200, 0];
  S.timerOn = true; S.timer = 1800;
  if (t < B('week')) S.timer = 3;
  else if (t >= T1[0] && t < B('morning')) S.timer = t < T1[0] + 0.5 ? 1800 : lerp(1800, 1, ease.in(ramp(t, T1[0] + 0.5, T1[1])));
  else if (t >= B('v2') && t < B('picked')) { S.timer = t < T2[0] ? 1200 : lerp(1200, 4, ease.in(ramp(t, T2[0], B('three') - 0.2))); if (t > B('three') - 0.2) S.timer = Math.max(0, 3 - (t - (B('three') - 0.2)) * 3 / (B('zero2') + 0.25 - B('three'))); }
  else S.timerOn = false;
  S.timerRed = S.timer < 10;
  S.board = t < B('week') || (t >= B('v2') && t < B('click')) ? ['FINAL TEST', '100 QUESTIONS · 20 MIN'] : t >= B('friday') && t < B('morning') ? ['FINAL TEST', '50 QUESTIONS · 30 MIN'] : t >= B('month') ? ['HOW TO SCORE 100', 'READ EVERY WORD!'] : ['TEST: FRIDAY', 'SCORE 100 = GO HOME'];
  S.roomLights = t >= B('dark') && t < B('picked') ? 0 : 1;
  if (t >= B('dark') - 0.05 && t < B('dark') + 0.35) S.roomLights = Math.sin(t * 70) > 0 ? 0.6 : 0;
  S.windowK = S.night ? 0.3 : S.roomLights ? 1.5 : 2.6;
  S.shafts = S.night ? 0.1 : S.roomLights ? 0.35 : 0.9;
  S.alarm = t >= B('alarm') + 0.05 && t < B('stop') + 0.3;
  S.doorOpen = Math.max(bump(t, B('walk') - 0.6, B('walk') + 2.8) * 1, (t > B('ran') - 0.2 && t < B('stop') + 0.5) ? 1 : 0, ramp(t, B('ranout') - 0.6, B('ranout')) * (t < B('month') ? 1 : 0));
  S.keyTaken = t > B('tore') - 1.2 && t < B('month');
  S.hallDoors = ease.out(ramp(t, B('burst') + 0.05, B('burst') + 0.5));
  S.hallSun = ramp(t, B('burst') + 0.1, B('sun') + 0.6);
  S.gateOpen = t < B('slam') + 0.05 ? 1 : t < B('burst') + 0.2 ? Math.max(0, 1 - ease.in(ramp(t, B('slam') + 0.05, B('slam') + 0.35)) * 1) : ease.out(ramp(t, B('burst') + 0.2, B('burst') + 1.0));
  S.extDoors = ease.out(ramp(t, B('burst') + 0.1, B('burst') + 0.9));
  S.ruleGlow = bump(t, B('rule') - 0.2, E(5) + 0.3) * 0.8;
  S.sunny = t >= B('burst') ? 1 : 0;
  const fz = Math.sin(t * 23) * Math.sin(t * 7.3) + Math.sin(t * 51) * 0.3;
  S.flicker = fz > 0.85 ? 0.15 : fz > 0.6 ? 0.55 : 1;
  S.piles = t < B('week2') ? 3 : Math.round(lerp(3, 14, ramp(t, B('week2'), B('woke'))));
  S.paper = null; S.sheets = (t >= B('friday') && t < B('morning')) || (t >= B('v2') && t < B('picked'));
  S.snap = t > B('snap') - 0.2 && t < B('sharpen') ? B('snap') + 0.12 : null;
  S.shake = Math.max(bump(t, B('slam') + 0.05, B('slam') + 0.6) * 0.8, bump(t, B('again') - 0.05, B('again') + 0.4) * 0.9, bump(t, B('n98'), B('n98') + 0.5) * 0.5, bump(t, B('zero2') + 0.1, B('zero2') + 0.7) * 0.7,
    bump(t, B('v3'), B('v3') + 0.5) * 0.5, bump(t, B('student'), B('student') + 0.5) * 0.6, bump(t, B('burst') + 0.15, B('burst') + 0.9) * 0.8, bump(t, B('rang'), B('rang') + 1.2) * 0.25);
  const flashes = [[B('again') - 0.02, 0.35, '#ff3020', 0.3], [B('n98'), 0.3, '#ff2010', 0.3], [B('student'), 0.6, '#ffffff', 0.5], [B('burst') + 0.15, 0.6, '#fff0c8', 0.7], [B('zero2') + 0.12, 0.4, '#ffffff', 0.3], [B('rang') + 0.1, 0.3, '#fff4d0', 0.4]];
  const fl = flashes.find(([x, , , d]) => t > x && t < x + d); S.flash = fl ? fl[1] * (1 - (t - fl[0]) / fl[3]) : 0; S.flashCol = fl ? fl[2] : '#ffffff';
  S.fade = ramp(t, B('end') - 0.2, B('end') + 0.7) * 0.0;
  S.tint = S.night ? [0.9, 0.95, 1.08] : t >= B('burst') ? [1.04, 1.0, 0.95] : [1.0, 0.99, 0.98];
  S.confetti = t > B('onebyone') ? B('onebyone') + 0.3 : null; S.confettiSet = 'class'; S.confettiAt = [0, 0, 0];
  S.hundreds = t > B('onebyone') && t < B('together') ? { t0: B('onebyone') + 0.2, set: 'class', at: [0, 6, 4] } : null;
  return S;
}

// ---------------- shots ----------------
const S_ = [];
const shot = (from, def) => S_.push({ from, set: 'class', actors: {}, ...def });
const dur = (a, b) => b - a;

// ===== 1. HOOK: the final test, three seconds left =====
shot(0, { cam: orb(2.0, HEAD_SEAT, PI + 0.25, PI + 0.05, 0.08, 0.02, 9.0, 6.8, 38, 34), aperture: 0.0012,
  actors: { hero: sitHero({ faces: [[0, 'scared']], extra: (t, p) => { writing(14, 0.08)(t, p); shaking(0.05)(t, p); } }), maya: sitMaya({ faces: [[0, 'worried']] }), grim: grimAt([0, 0, -10], 0, { faces: [[0, 'evil']], keys: [{ t: 0, LeftArm: [-1.3, 0.9, 0.4], RightArm: [-1.3, -0.9, -0.4] }] }) },
  extras: classExtras('write'), S: (S) => { S.paper = 'test'; S.paperP = 0.9; } });
shot(2.0, { cam: cam(E(1) - 2.0, [[9, 11, 16], [0, 7, -14]], [[5, 15, 24], [0, 10, -18]], 44, 50), aperture: 0,
  actors: { hero: sitHero({ faces: [[0, 'scared']] }), maya: sitMaya({ faces: [[0, 'worried']] }), grim: grimAt([0, 0, -10], 0, { faces: [[0, 'evil']], keys: [{ t: 0, LeftArm: [-1.3, 0.9, 0.4], RightArm: [-1.3, -0.9, -0.4] }] }) },
  extras: classExtras('write'), S: (S) => { S.paper = 'test'; S.paperP = 0.9; } });
// ===== 2. three seconds left; pencil shaking; one question to go =====
shot(L(2), { cam: cam(B('shake') - L(2), [[6.5, 12.6, -8], [6.5, 14.4, -23.5]], [[6.5, 13.6, -11], [6.5, 14.4, -23.5]], 46, 42), aperture: 0, actors: {} });
shot(B('shake'), { cam: cam(B('onego') - B('shake'), [[2.0, 7.0, 5.0], [-0.1, 3.3, 2.0]], [[1.5, 6.2, 4.2], [-0.1, 3.25, 2.1]], 42, 38), aperture: 0.002, focus: [-0.1, 3.3, 2.0],
  actors: { hero: sitHero({ faces: [[0, 'scared']], extra: (t, p) => { shaking(0.07)(t, p); } }) }, S: (S) => { S.paper = 'q100'; } });
shot(B('onego'), { cam: orb(E(2) - B('onego'), HEAD_SEAT, PI - 0.15, PI + 0.15, 0.08, 0.02, 6.2, 5.0, 36, 32), aperture: 0.0015,
  actors: { hero: sitHero({ faces: [[0, 'scared']], keys: sitK({ ...writeArms, Head: [0.2, 0, 0] }), extra: shaking(0.06) }), maya: sitMaya({ faces: [[0, 'worried']] }) }, extras: classExtras('write'), S: (S) => { S.paper = 'q100'; } });

// ===== 3. ONE WEEK EARLIER: walking through the gates =====
const GZ = EXT.gateZ;
const heroWalk = (p0, p1, t0, t1, d = {}) => ({ pos: p0, path: { p: p1, from: t0, to: t1, e: 'lin' }, rotY: Math.atan2(p1[0] - p0[0], p1[2] - p0[2]), faces: [[0, 'curious']], keys: [{ t: 0, Head: [-0.1, 0, 0] }], walk: { until: t1, cadence: 7.5 }, ...d });
shot(L(3), { set: 'ext', cam: cam(B('greystone') - L(3), [[XX + 6, 3.5, GZ + 22], [XX, 8, GZ - 10]], [[XX + 4, 4.5, GZ + 16], [XX, 12, GZ - 30]], 46, 48), aperture: 0,
  actors: { hero: heroWalk([XX, 0, GZ + 10], [XX, 0, GZ - 6], 0, 4) } });
shot(B('greystone'), { set: 'ext', cam: cam(E(3) - B('greystone'), [[XX - 3.5, 2.2, GZ - 4], [XX, 14, -10]], [[XX - 3, 3.2, GZ - 12], [XX, 26, -10]], 50, 54), aperture: 0,
  actors: { hero: heroWalk([XX, 0, GZ - 4], [XX, 0, GZ - 12], 0, 2.2, { faces: [[0, 'shocked']], keys: [{ t: 0, Head: [-0.4, 0, 0] }] }) } });
// ===== 4. the gates slam; the rule above the doors =====
shot(L(4), { set: 'ext', cam: cam(B('doors') - L(4), [[XX + 5, 5, GZ - 22], [XX, 6, GZ]], [[XX + 3, 4.5, GZ - 18], [XX, 6, GZ]], 44, 40), aperture: 0,
  actors: { hero: { pos: [XX, 0, GZ - 14], rotY: 0.3, faces: [[0, 'curious'], [B('slam') - L(4) + 0.1, 'shocked']], keys: [{ t: 0, Head: [0, 0, 0] }, { t: B('slam') - L(4) + 0.15, Head: [0, 0.5, 0], LeftArm: [-1.4, 0, 0.5], RightArm: [-1.4, 0, -0.5] }] } } });
shot(B('doors'), { set: 'ext', cam: cam(E(4) - B('doors'), [[XX - 4, 3, 44], [XX, 12, 0]], [[XX - 2, 5, 34], [XX, 20, 0]], 50, 48), aperture: 0,
  actors: { hero: { pos: [XX, 0, 14], rotY: PI, faces: [[0, 'shocked']], keys: [{ t: 0, Head: [-0.6, 0, 0] }] } } });
// ===== 5. SCORE ONE HUNDRED. THEN YOU MAY GO HOME. =====
shot(L(5), { set: 'ext', cam: cam(B('home') - L(5), [[XX - 9, 22, 26], [XX - 9, 23.6, 0]], [[XX + 9, 23, 24], [XX + 9, 23.6, 0]], 42, 42), aperture: 0, actors: {} });
shot(B('home'), { set: 'ext', cam: cam(E(5) - B('home') + 0.16, [[XX + 2, 16, 44], [XX, 22, 0]], [[XX, 19, 52], [XX, 22, 0]], 46, 50), aperture: 0, actors: {} });

// ===== 6. the hallway full of students =====
shot(L(6), { set: 'hall', cam: cam(B('kids') - L(6), [[HX - 2, 6, -2], [HX, 4, -60]], [[HX - 1, 6.5, -14], [HX, 4.5, -70]], 50, 46), aperture: 0,
  actors: { hero: heroWalk([HX, 0, -8], [HX, 0, -24], 0, 4.5, { faces: [[0, 'worried']], keys: [{ t: 0, Head: [0, 0.4, 0] }] }) }, extras: hallExtras() });
shot(B('kids'), { set: 'hall', cam: orb(B('teens') - B('kids'), [HX - 6.3, 3.6, -12], PI / 2 + 0.5, PI / 2 + 0.2, 0.1, 0.12, 9, 7.5, 40, 38), aperture: 0.001, focus: [HX - 6.3, 3.6, -12],
  actors: {}, extras: hallExtras() });
shot(B('teens'), { set: 'hall', cam: orb(B('men') - B('teens'), [HX + 6.3, 4.6, -24.6], -PI / 2 - 0.4, -PI / 2 - 0.1, 0.1, 0.05, 9.5, 8, 40, 38), aperture: 0.001, focus: [HX + 6.3, 4.6, -24.6],
  actors: {}, extras: hallExtras() });
shot(B('men'), { cam: orb(B('squeezed') - B('men'), [-16, 4.9, ROWS[3] + 1.9], PI - 0.5, PI - 0.25, 0.12, 0.1, 8, 6.5, 44, 40), aperture: 0.001, focus: [-16, 4.9, ROWS[3] + 1.9],
  actors: {}, extras: classExtras('idle') });
shot(B('squeezed'), { cam: orb(E(6) - B('squeezed'), [0, 4.4, ROWS[3] + 1.6], PI + 0.35, PI + 0.05, 0.2, 0.12, 8, 6.2, 44, 42), aperture: 0, actors: {}, extras: classExtras('idle') });

// ===== 7. every clock stuck on 3:59 =====
shot(L(7), { set: 'hall', cam: cam(B('minute') - L(7), [[HX - 2, 11, -24], [HX - 8.9, 11.4, -20]], [[HX - 4.5, 11.4, -21.5], [HX - 8.9, 11.4, -20]], 40, 34), aperture: 0, actors: {}, extras: hallExtras() });
shot(B('minute'), { cam: cam(E(7) - B('minute'), [[-6.5, 12.8, -10], [-6.5, 14.4, -23.6]], [[-6.5, 13.8, -13], [-6.5, 14.4, -23.6]], 46, 42), aperture: 0, actors: {} });

// ===== 8. Maya =====
shot(L(8), { cam: orb(B('twelve') - L(8), [4, 4.5, 3.9], PI - 0.7, PI - 0.5, 0.45, 0.4, 12, 10, 46, 44), aperture: 0.0008, focus: [4, 4.7, 3.9],
  actors: { hero: sitHero({ faces: [[0, 'curious']], keys: sitK({ RightArm: [-1.0, 0, 0], LeftArm: [-1.0, 0, 0], Head: [0, -0.6, 0] }), extra: undefined, prop: undefined }),
    maya: sitMaya({ faces: [[0, 'happy']], keys: [{ t: 0, ...SIT, RightArm: [-1.0, 0, 0], LeftArm: [-1.0, 0, 0], Head: [0, 0.6, 0] }, { t: 0.6, ...SIT, RightArm: [-1.0, 0, 0], LeftArm: [-0.4, 0, 2.6], Head: [0, 0.6, 0] }, { t: 1.4, ...SIT, RightArm: [-1.0, 0, 0], LeftArm: [-0.6, 0, 2.2], Head: [0, 0.6, 0] }] }) }, extras: classExtras('idle') });
shot(B('twelve'), { cam: orb(E(8) - B('twelve') + 0.04, HEAD_MAYA, PI + 0.4, PI + 0.1, 0.1, 0.06, 7.2, 5.8, 36, 32), aperture: 0.0016, focus: 'maya',
  actors: { maya: sitMaya({ faces: [[0, 'sad']], keys: sitK({ RightArm: [-1.0, 0, 0], LeftArm: [-1.0, 0, 0], Head: [0.25, 0.3, 0] }) }), hero: sitHero({ prop: undefined, extra: undefined, keys: sitK({ RightArm: [-1.0, 0, 0], LeftArm: [-1.0, 0, 0], Head: [0, -0.6, 0] }) }) }, extras: classExtras('idle') });
// ===== 9. she whispered; Principal Grimsby =====
shot(L(9), { cam: orb(B('grimsby') - L(9), [4, 4.9, 3.9], PI + 0.05, PI - 0.05, 0.04, 0.02, 6, 4.6, 36, 32), aperture: 0.0012, focus: [4, 4.9, 3.9],
  actors: { maya: sitMaya({ faces: [[0, 'worried']], keys: sitK({ RightArm: [-1.0, 0, 0], LeftArm: [-2.3, 0.3, 0.6], Head: [0, 0.7, 0.25], Torso: [0, 0.25, 0.15] }) }),
    hero: sitHero({ faces: [[0, 'shocked']], prop: undefined, extra: undefined, keys: sitK({ RightArm: [-1.0, 0, 0], LeftArm: [-1.0, 0, 0], Head: [0, -0.35, -0.15], Torso: [0, -0.1, -0.1] }) }) }, extras: classExtras('idle') });
shot(B('grimsby'), { cam: cam(E(9) - B('grimsby'), [[-12, 6, -2], [DOOR[0], 6, DOOR[1]]], [[-14, 6.5, -5], [DOOR[0], 7, DOOR[1]]], 40, 36), aperture: 0, actors: {}, extras: classExtras('look', { to: [DOOR[0], 0, DOOR[1]], face: 'scared' }),
  S: (S) => { S.doorOpen = 0.25; } });
// ===== 10. he walked in: tall, thin, red pen, tiny badge =====
const GW0 = [DOOR[0] + 1, 0, DOOR[1]], GW1 = [-4, 0, -10];
shot(L(10), { cam: cam(B('tall') - L(10), [[-15, 2, -19], [-21, 5.5, -12]], [[-15.5, 1.6, -18], [-18, 6, -11]], 50, 48), aperture: 0,
  actors: { grim: grimAt(GW0, Math.atan2(GW1[0] - GW0[0], GW1[2] - GW0[2]), { path: { p: GW1, from: 0.2, to: 3.4, e: 'lin' }, walk: { from: 0.2, until: 3.4, cadence: 5, swing: 0.5 }, faces: [[0, 'smug']] }) },
  extras: classExtras('look', { to: [DOOR[0], 0, DOOR[1]], face: 'scared' }), S: (S) => { S.doorOpen = 1; } });
shot(B('tall'), { cam: cam(B('pen') - B('tall'), [[-4.5, 1.0, 0], [-4, 5.5, -10]], [[-4.6, 0.8, -1.5], [-4, 6.2, -10]], 56, 60), aperture: 0,
  actors: { grim: grimAt(GW1, 0.5, { faces: [[0, 'smug']], keys: [{ t: 0, Head: [-0.15, 0, 0] }] }) }, extras: classExtras('idle') });
shot(B('pen'), { cam: cam(B('badge') - B('pen'), [[-2.6, 4.5, -6.0], [-4.28, 3.95, -9.12]], [[-3.08, 4.2, -6.9], [-4.28, 3.95, -9.12]], 36, 32), aperture: 0.002, focus: [-4.28, 3.95, -9.12],
  actors: { grim: grimAt(GW1, 0.5, { keys: [{ t: 0, Head: [0.1, 0, 0] }] }) } });
shot(B('badge'), { cam: cam(E(10) - B('badge'), [[-1.68, 4.3, -7.1], [-3.12, 3.95, -9.76]], [[-2.16, 4.1, -8.0], [-3.12, 3.95, -9.76]], 34, 30), aperture: 0.002, focus: [-3.12, 3.95, -9.76],
  actors: { grim: grimAt(GW1, 0.5, { keys: [{ t: 0, Head: [0.1, 0, 0] }] }) } });
// ===== 11. GRIMSBY: One test every Friday... =====
const GF = [0, 0, -10];
shot(L(11), { cam: cam((E(11) - L(11)) * 0.45, [[3.5, 3.0, -3.5], [0, 6.0, -10]], [[2.8, 3.6, -5.5], [0, 6.0, -10]], 44, 40), aperture: 0.0012, focus: 'grim',
  actors: { grim: grimAt(GF, 0, { faces: [[0, 'evil']], keys: [{ t: 0, RightArm: [-2.6, 0, -0.1], Head: [0.05, 0, 0] }, { t: 1.2, RightArm: [-2.5, 0, -0.1] }, { t: 2.2, RightArm: [-1.5, 0, -0.3] }] }) }, extras: classExtras('idle') });
shot(L(11) + (E(11) - L(11)) * 0.45, { cam: cam((E(11) - L(11)) * 0.3, [[8, 13, 20], [0, 4, -6]], [[6, 11, 14], [0, 4, -6]], 44, 44), aperture: 0,
  actors: { grim: grimAt(GF, 0, { faces: [[0, 'evil']], keys: [{ t: 0, LeftArm: [-0.4, 0, 1.6], RightArm: [-0.4, 0, -1.6] }] }), hero: sitHero({ faces: [[0, 'worried']], prop: undefined, extra: undefined, keys: sitK({ RightArm: [-1.0, 0, 0], LeftArm: [-1.0, 0, 0] }) }), maya: sitMaya() }, extras: classExtras('idle') });
shot(L(11) + (E(11) - L(11)) * 0.75, { cam: orb((E(11) - L(11)) * 0.25 + 0.14, [0, 6.0, -10], 0.15, -0.1, -0.02, 0.0, 7.0, 5.8, 38, 34), aperture: 0.0016, focus: 'grim',
  actors: { grim: grimAt(GF, 0, { faces: [[0, 'evillaugh']], keys: [{ t: 0, Head: [0.15, 0, 0], Torso: [0.15, 0, 0] }] }) } });

// ===== 12. FRIDAY: fifty questions, thirty minutes =====
shot(L(12), { cam: cam(B('thirty') - L(12), [[-4.5, 7.5, -1], [0.5, 3.4, 1.5]], [[-3.8, 6.5, 0.2], [0.5, 3.4, 2]], 46, 42), aperture: 0,
  actors: { grim: grimAt([2.6, 0, -0.5], -PI / 2, { faces: [[0, 'smug']], keys: [{ t: 0, RightArm: [-1.4, 0, 0] }, { t: 0.5, RightArm: [-1.0, 0, 0] }] }), hero: sitHero({ faces: [[0, 'worried']], extra: undefined, keys: sitK({ RightArm: [-1.0, 0, 0], LeftArm: [-1.0, 0, 0] }) }) },
  extras: classExtras('idle'), S: (S) => { S.paper = 'test'; S.paperP = 0; } });
shot(B('thirty'), { cam: cam(E(12) - B('thirty'), [[3, 10, -3], [0, 11.5, -23.5]], [[1.5, 10.8, -6], [0, 11.5, -23.5]], 52, 48), aperture: 0, actors: {} });
// ===== 13. the clock ticked so loud =====
shot(L(13), { cam: cam(B('teeth') - L(13), [[-6.5, 13.2, -12], [-6.5, 14.4, -23.6]], [[-6.5, 13.8, -14.5], [-6.5, 14.4, -23.6]], 44, 40), aperture: 0, actors: {} });
shot(B('teeth'), { cam: orb(E(13) - B('teeth'), HEAD_SEAT, PI + 0.05, PI - 0.05, 0.04, 0.02, 4.6, 3.5, 32, 28), aperture: 0.002,
  actors: { hero: sitHero({ faces: [[0, 'fierce']], extra: shaking(0.02) }) }, S: (S) => { S.paper = 'test'; S.paperP = 0.1; } });
// ===== 14. question ten easy, thirty harder, forty: snap =====
shot(L(14), { cam: cam(B('q30') - L(14), [[2.2, 6.6, 4.4], [-0.2, 3.2, 2.2]], [[1.7, 5.8, 3.6], [-0.2, 3.2, 2.0]], 40, 36), aperture: 0.002, focus: PAPER,
  actors: { hero: sitHero({ faces: [[0, 'happy']], extra: writing(16, 0.08) }) }, S: (S, t, lt) => { S.paper = 'test'; S.paperP = lerp(0.1, 0.4, lt / 2.4); } });
shot(B('q30'), { cam: orb(B('q40') - B('q30'), HEAD_SEAT, PI + 0.5, PI + 0.3, 0.1, 0.06, 5, 4, 36, 34), aperture: 0.0014,
  actors: { hero: sitHero({ faces: [[0, 'worried']], extra: writing(10, 0.05) }), maya: sitMaya({ faces: [[0, 'determined']], keys: sitK(writeArms), extra: writing(9, 0.05), prop: 'pencil' }) }, extras: classExtras('write'), S: (S) => { S.paper = 'test'; S.paperP = 0.6; } });
shot(B('q40'), { cam: cam(E(14) - B('q40'), [[-1.5, 5.4, -0.2], [0.3, 3.6, 2.3]], [[-1.1, 4.8, 0.6], [0.3, 3.5, 2.3]], 44, 46), aperture: 0.0016, focus: PAPER,
  actors: { hero: sitHero({ faces: [[0, 'determined'], [B('snap') - B('q40'), 'shocked']], extra: (t, p) => { if (t < B('snap') - B('q40')) writing(18, 0.1)(t, p); else { p.RightArm[0] = -1.5; p.Head[0] = 0; } }, propUntil: B('snap') - B('q40') + 0.12 }) },
  S: (S) => { S.paper = 'test'; S.paperP = 0.8; } });
// ===== 15. sharpened it with my fingernails; finished with one second left =====
shot(L(15), { cam: orb(B('finished') - L(15), [0.1, 4.0, 2.4], PI - 0.4, PI - 0.1, 0.25, 0.15, 3.4, 2.6, 34, 30), aperture: 0.002, focus: [0.1, 4.0, 2.4],
  actors: { hero: sitHero({ faces: [[0, 'fierce']], prop: 'stub', keys: sitK({ RightArm: [-1.5, 0.3, 0.4], LeftArm: [-1.5, -0.3, -0.4], Head: [0.5, 0, 0] }), extra: (t, p) => { p.LeftArm[1] += Math.sin(t * 30) * 0.12; p.LeftArm[0] += Math.cos(t * 30) * 0.05; } }) } });
shot(B('finished'), { cam: cam(E(15) - B('finished'), [[6.5, 13.4, -16], [6.5, 14.4, -23.5]], [[4, 9, 0], [0, 6.5, 0]], 36, 46), aperture: 0,
  actors: { hero: sitHero({ faces: [[0, 'determined'], [1.0, 'happy']], prop: 'stub', keys: [{ t: 0, ...SIT, ...writeArms }, { t: 0.9, ...SIT, RightArm: [-0.3, 0, -2.4], LeftArm: [-1.0, 0, 0], Head: [-0.2, 0, 0] }], extra: undefined }), maya: sitMaya({ keys: sitK(writeArms), extra: writing(), prop: 'pencil' }) }, extras: classExtras('write'),
  S: (S) => { S.paper = 'test'; S.paperP = 1; } });

// ===== 16. the next morning: covered in red ink =====
shot(L(16), { cam: cam(B('redink') - L(16), [[7, 10, 12], [0, 4, 2]], [[5, 8, 8], [0, 4, 2]], 44, 42), aperture: 0,
  actors: { hero: heroWalk([0, 0, 10], [0.5, 0, 5.4], 0, 1.4, { faces: [[0, 'curious']], keys: [{ t: 0, Head: [0.3, 0, 0] }] }) }, extras: classExtras('idle'), S: (S) => { S.paper = '98'; } });
shot(B('redink'), { cam: cam(E(16) - B('redink'), [[0.6, 7.2, 4.6], [-0.2, 3.2, 2.2]], [[0.2, 5.6, 3.4], [-0.2, 3.2, 2.2]], 40, 34), aperture: 0, actors: {}, S: (S) => { S.paper = '98'; } });
// ===== 17. NINETY-EIGHT =====
shot(L(17), { cam: cam(E(17) - L(17), [[0.0, 5.2, 2.4], [0.25, 3.2, 1.45]], [[0.1, 4.3, 1.9], [0.25, 3.2, 1.45]], 34, 26), aperture: 0, actors: {}, S: (S) => { S.paper = '98'; } });
// ===== 18. GRIMSBY: so close =====
shot(L(18), { cam: orb(E(18) - L(18), [1.3, 5.0, 1.0], 0.7, 0.5, 0.08, 0.04, 7.5, 6.2, 40, 38), aperture: 0.0016, focus: 'grim',
  actors: { grim: grimAt([1.3, 0, 0.0], 0.0, { faces: [[0, 'evillaugh']], keys: [{ t: 0, Torso: [0.4, 0, 0], Head: [0.3, 0, 0], RightArm: [-0.9, 0, 0] }] }), hero: sitHero({ faces: [[0, 'sad']], prop: undefined, extra: undefined, keys: sitK({ RightArm: [-1.0, 0, 0], LeftArm: [-1.0, 0, 0], Head: [-0.4, 0, 0] }) }) }, S: (S) => { S.paper = '98'; } });
// ===== 19. he stamped one word: AGAIN =====
const SL = B('again') - L(19);
shot(L(19), { cam: cam(SL - 0.05, [[4.6, 8.6, 6.4], [0, 4.4, 1.6]], [[3.8, 7.8, 5.8], [0, 4.2, 1.8]], 40, 38), aperture: 0,
  actors: { grim: grimAt([1.8, 0, -0.2], -0.5, { faces: [[0, 'evil']], prop: 'stamp', keys: [{ t: 0, RightArm: [-1.1, 0, 0] }, { t: SL - 0.4, RightArm: [-2.6, 0.5, 0.2] }, { t: SL - 0.08, RightArm: [-0.9, 0.5, 0.25], e: 'in' }] }),
    hero: sitHero({ faces: [[0, 'scared']], prop: undefined, extra: undefined, keys: sitK({ RightArm: [-0.4, 0, -0.4], LeftArm: [-0.4, 0, 0.4], Head: [-0.1, 0, 0], Torso: [-0.2, 0, 0] }) }) }, S: (S) => { S.paper = '98'; } });
shot(B('again') - 0.05, { cam: cam(E(19) - B('again') + 0.25, [[0.5, 6.6, 4.0], [-0.2, 3.2, 2.0]], [[0.3, 5.6, 3.2], [-0.2, 3.2, 2.1]], 38, 32), aperture: 0, actors: {}, S: (S) => { S.paper = 'again'; } });

// ===== 20. THAT NIGHT: sneaking into the library =====
const HT = [LX - 7, 0, 2], LT = (x, z) => [LX + x, 0, z];
shot(L(20), { set: 'lib', cam: cam(B('library') - L(20), [[LX + 12, 20, 19], [LX - 2, 2, 8]], [[LX + 10, 15, 17], [LX - 2, 2, 7]], 52, 48), aperture: 0,
  actors: { hero: heroWalk(LT(10, 22), LT(-2, 9), 0, 3.2, { faces: [[0, 'worried']], prop: 'flashlight', keys: [{ t: 0, RightArm: [-1.4, 0, 0], Head: [0.05, 0, 0] }], walk: { until: 3.2, cadence: 6, arms: 0.2 } }),
    maya: heroWalk(LT(12, 25), LT(0, 12), 0, 3.2, { faces: [[0, 'worried']], keys: [{ t: 0, Head: [0.05, 0, 0] }], walk: { until: 3.2, cadence: 6 } }) } });
shot(B('library'), { set: 'lib', cam: orb(E(20) - B('library') + 0.04, [LX + 2, 4.8, 11], 0.6, 0.9, 0.1, 0.15, 7, 5.5, 40, 36), aperture: 0.001, focus: 'hero',
  actors: { hero: heroWalk(LT(1, 13), LT(-1, 10), 0, 1.2, { faces: [[0, 'curious']], prop: 'flashlight', keys: [{ t: 0, RightArm: [-1.4, 0, 0], Head: [-0.4, 0, 0] }] }), maya: heroWalk(LT(4, 15), LT(2.5, 12.5), 0, 1.2, { faces: [[0, 'shocked']], keys: [{ t: 0, Head: [-0.5, 0, 0] }] }) } });
// ===== 21. ten floors of books, dusty ladders, one flickering lamp =====
shot(L(21), { set: 'lib', cam: cam(B('floors') - L(21), [[LX, 1.5, 8], [LX, 60, -2]], [[LX + 2, 2, 6], [LX + 2, 60, 2]], 70, 64), aperture: 0, roll: [0, 0.6], actors: {} });
shot(B('floors'), { set: 'lib', cam: cam(B('ladders') - B('floors'), [[LX - 14, 30, 14], [LX + 18, 26, -18]], [[LX - 10, 22, 14], [LX + 18, 18, -18]], 50, 46), aperture: 0, actors: {} });
shot(B('ladders'), { set: 'lib', cam: cam(B('lamp') - B('ladders'), [[LX - 6, 3, -12], [LX - 14, 9, -19]], [[LX - 8, 6, -13], [LX - 14, 12, -19]], 40, 40), aperture: 0, actors: {} });
shot(B('lamp'), { set: 'lib', cam: cam(E(21) - B('lamp'), [[LX + 9, 15, 15], [LX, 21, 4]], [[LX + 7.5, 16.5, 12.5], [LX, 21.5, 4]], 46, 42), aperture: 0, actors: {} });
// ===== 22. studying by flashlight: math, history, science, spelling =====
const HSEAT = [LX - 7, 2.15, 5.2], MSEAT = [LX - 4, 2.15, 5.2];
const libHero = (d = {}) => ({ pos: HSEAT, rotY: PI, faces: [[0, 'determined']], keys: sitK({ RightArm: [-1.25, 0.2, 0], LeftArm: [-1.1, -0.2, 0], Head: [0.35, 0, 0] }), prop: 'flashlight', prop2: 'book', ...d });
const libMaya = (d = {}) => ({ pos: MSEAT, rotY: PI, faces: [[0, 'determined']], keys: sitK({ RightArm: [-1.1, 0.2, 0], LeftArm: [-1.1, -0.2, 0], Head: [0.35, 0, 0] }), prop: 'book', ...d });
shot(L(22), { set: 'lib', cam: orb(B('math') - L(22), [LX - 5.5, 4.8, 5.2], PI - 0.4, PI - 0.15, 0.3, 0.25, 9, 7.5, 44, 42), aperture: 0.001, focus: 'hero',
  actors: { hero: libHero(), maya: libMaya() } });
const subj = (from, to, who, yaw) => shot(from, { set: 'lib', cam: orb(to - from, who === 'hero' ? [HSEAT[0], 4.6, HSEAT[2] - 0.2] : [MSEAT[0], 4.6, MSEAT[2] - 0.2], PI + yaw, PI + yaw * 0.6, 0.2, 0.15, 4.6, 3.8, 36, 32), aperture: 0.002, focus: who,
  actors: { hero: libHero({ faces: [[0, who === 'hero' ? 'starry' : 'determined']] }), maya: libMaya({ faces: [[0, who === 'maya' ? 'happy' : 'determined']] }) } });
subj(B('math'), B('history'), 'hero', 0.5); subj(B('history'), B('science'), 'maya', -0.5); subj(B('science'), B('spelling'), 'hero', -0.4); subj(B('spelling'), B('carry'), 'maya', 0.4);
shot(B('carry'), { set: 'lib', cam: orb(E(22) - B('carry'), [LX - 5.5, 4.5, 4], PI - 0.2, PI + 0.3, 0.3, 0.45, 8, 7, 40, 40), aperture: 0,
  actors: { hero: libHero({ prop2: 'books', faces: [[0, 'cheer']] }), maya: libMaya({ prop: 'books', faces: [[0, 'happy']] }) }, S: (S) => { S.piles = 7; } });
// ===== 23. keys jingling: the hall monitor =====
shot(L(23), { set: 'lib', cam: cam(B('monitor') - L(23), [[LX + 15, 2.5, 11], [LX + 12, 2.5, 16.5]], [[LX + 14.6, 2.3, 12], [LX + 11.8, 2.5, 15.8]], 44, 40), aperture: 0.002, focus: [LX + 11.8, 2.5, 15.8],
  actors: { monitor: { pos: LT(12.5, 19), path: { p: LT(11.8, 15.8), from: 0, to: 2, e: 'lin' }, rotY: PI, faces: [[0, 'neutral']], keys: [{ t: 0 }], walk: { until: 2, cadence: 5 } } } });
shot(B('monitor'), { set: 'lib', cam: cam(E(23) - B('monitor'), [[LX + 10, 4, 10], [LX + 16, 5.5, 19]], [[LX + 11, 3.5, 11], [LX + 16, 6, 18]], 40, 36), aperture: 0.001, focus: 'monitor',
  actors: { monitor: { pos: LT(16, 19), path: { p: LT(15, 16), from: 0, to: 1.6, e: 'lin' }, rotY: PI + 0.3, faces: [[0, 'fierce']], keys: [{ t: 0 }], walk: { until: 1.6, cadence: 5 } },
    hero: libHero({ faces: [[0, 'shocked']], keys: sitK({ RightArm: [-1.25, 0.2, 0], LeftArm: [-1.1, -0.2, 0], Head: [0, -1.1, 0] }) }), maya: libMaya({ faces: [[0, 'scared']], keys: sitK({ RightArm: [-1.1, 0, 0], LeftArm: [-1.1, 0, 0], Head: [0, -1.0, 0] }) }) } });
// ===== 24. we dove under a table; his shoes stopped in front of my face =====
const PRONE = { rotX: PI / 2, y: -1.1, LeftArm: [-2.6, 0, 0.3], RightArm: [-2.6, 0, -0.3], Head: [-1.1, 0, 0] };
shot(L(24), { set: 'lib', cam: cam(B('shoes') - L(24), [[LX, 1.6, 6.5], [LX - 8, 1.0, 3]], [[LX - 0.5, 1.4, 6], [LX - 7.5, 0.8, 2.8]], 50, 48), aperture: 0, exposure: 1.7,
  actors: { hero: { pos: [LX - 8.5, 0, 6.5], path: { p: [LX - 8.5, 0, 2.8], from: 0, to: 0.6, arc: 1.2 }, rotY: PI, faces: [[0, 'scared']], keys: [{ t: 0, Torso: [0.3, 0, 0] }, { t: 0.6, ...PRONE }] },
    maya: { pos: [LX - 5.5, 0, 6.5], path: { p: [LX - 5.5, 0, 2.8], from: 0.1, to: 0.7, arc: 1.2 }, rotY: PI, faces: [[0, 'scared']], keys: [{ t: 0, Torso: [0.3, 0, 0] }, { t: 0.7, ...PRONE }] } } });
shot(B('shoes'), { set: 'lib', cam: cam(E(24) - B('shoes'), [[LX - 5.6, 0.7, -6.5], [LX - 8.5, 0.8, 0.2]], [[LX - 6.0, 0.6, -6.0], [LX - 8.5, 0.8, 0.2]], 50, 46), aperture: 0.002, exposure: 1.7, focus: [LX - 8.5, 0.8, -1.5],
  actors: { hero: { pos: [LX - 8.5, 0, 2.8], rotY: PI, faces: [[0, 'scared']], keys: [{ t: 0, ...PRONE }] },
    monitor: { pos: LT(-12, -6), path: { p: LT(-8.5, -2.6), from: 0, to: 1.2, e: 'out' }, rotY: 0, faces: [[0, 'fierce']], keys: [{ t: 0 }], walk: { until: 1.2, cadence: 5 } } } });
// ===== 25. he sniffed the air... and walked away =====
shot(L(25), { set: 'lib', cam: orb(B('away') - L(25), [LX - 8.5, 5.8, -2.6], 0.5, 0.3, 0.02, 0.0, 6, 5, 36, 32), aperture: 0.0014, focus: 'monitor',
  actors: { monitor: { pos: LT(-8.5, -2.6), rotY: 0, faces: [[0, 'curious']], keys: [{ t: 0, Head: [-0.3, -0.4, 0] }, { t: 0.8, Head: [-0.4, 0.4, 0] }, { t: 1.3, Head: [-0.3, 0, 0] }] } } });
shot(B('away'), { set: 'lib', cam: cam(E(25) - B('away') + 0.04, [[LX - 2, 6, -10], [LX - 10, 2.5, -4]], [[LX - 3, 5.5, -9], [LX - 12, 2.5, -4]], 50, 50), aperture: 0.002, exposure: 1.7,
  actors: { hero: { pos: [LX - 8.5, 0, 2.8], rotY: PI, faces: [[0, 'worried']], keys: [{ t: 0, ...PRONE }] },
    monitor: { pos: LT(-8.5, -2.6), path: { p: LT(-16, -4), from: 0, to: 2, e: 'in' }, rotY: PI + 0.4, faces: [[0, 'neutral']], keys: [{ t: 0 }], walk: { until: 2, cadence: 5 } } } });

// ===== 26. every night for a week; asleep on books; words stuck to my face =====
shot(L(26), { set: 'lib', cam: cam(B('asleep') - L(26), [[LX - 1, 9, 14], [LX - 6, 3.5, 3]], [[LX - 3, 11, 16], [LX - 6, 3.5, 3]], 40, 44), aperture: 0,
  actors: { hero: libHero({ faces: [[0, 'determined']], extra: writing(6, 0.04) }), maya: libMaya({ extra: idleHead(0.1) }) } });
shot(B('asleep'), { set: 'lib', cam: orb(B('woke') - B('asleep'), [LX - 7, 4.3, 4.2], PI - 0.9, PI - 0.6, 0.5, 0.42, 5.5, 4.5, 38, 34), aperture: 0.002, focus: 'hero',
  actors: { hero: libHero({ faces: [[0, 'smug']], prop: undefined, prop2: undefined, keys: sitK({ RightArm: [-1.5, 0, 0.6], LeftArm: [-1.5, 0, -0.6], Head: [0.7, 0, 0.5], Torso: [0.6, 0, 0] }) }) } });
shot(B('woke'), { set: 'lib', cam: orb(E(26) - B('woke'), [LX - 7, 5.3, 5.2], PI - 0.25, PI - 0.05, 0.28, 0.22, 4.6, 3.8, 36, 32), aperture: 0.002, focus: 'hero',
  actors: { hero: libHero({ faces: [[0, 'shocked']], prop: undefined, prop2: undefined, keys: sitK({ RightArm: [-1.0, 0, 0], LeftArm: [-1.0, 0, 0], Head: [0, 0, 0] }) }), maya: libMaya({ faces: [[0, 'cheer']], prop: undefined }) }, S: (S) => { S.faceNote = true; S.piles = 7; } });
// ===== 27. Maya: one more thing. Grimsby grades with his red pen. Nobody's seen him open the answer key =====
shot(L(27), { set: 'lib', cam: orb(B('grades') - L(27), [MSEAT[0], 5.3, MSEAT[2]], PI + 0.3, PI + 0.1, 0.06, 0.04, 5.4, 4.5, 36, 32), aperture: 0.0016, focus: 'maya',
  actors: { maya: libMaya({ faces: [[0, 'determined']], prop: undefined, keys: sitK({ RightArm: [-1.6, 0.3, 0.3], LeftArm: [-1.0, 0, 0], Head: [0, 0.5, 0] }) }), hero: libHero({ prop: undefined, prop2: undefined, faces: [[0, 'curious']], keys: sitK({ RightArm: [-1.0, 0, 0], LeftArm: [-1.0, 0, 0], Head: [0, -0.5, 0] }) }) } });
shot(B('grades'), { cam: orb(B('keyO') - B('grades'), [0, 4.6, -18.6], -0.4, 0.2, 0.04, 0.0, 6.5, 5.2, 38, 34), aperture: 0.0012, focus: 'grim', S: (S) => { S.sheets = false; },
  actors: { grim: grimAt([0, 0.2, -18.6], 0, { faces: [[0, 'smug']], prop: 'redpen', keys: [{ t: 0, ...SIT, y: -1.2, RightArm: [-1.25, 0.3, 0], LeftArm: [-1.1, -0.2, 0], Head: [0.45, 0, 0] }], extra: writing(14, 0.1) }) } });
shot(B('keyO'), { cam: cam(E(27) - B('keyO'), [[-2.2, 7.4, -11.4], [-2.2, 3.85, -15.3]], [[-2.2, 6.4, -12.4], [-2.2, 3.85, -15.3]], 38, 34), aperture: 0.002, focus: [-2.2, 3.85, -15.3], actors: {} });

// ===== 28. FRIDAY AGAIN: Grimsby had a surprise =====
shot(L(28), { cam: cam(B('surprise') - L(28), [[-18, 10, 22], [0, 4, -4]], [[-14, 8, 16], [0, 4, -6]], 44, 42), aperture: 0,
  actors: { hero: sitHero({ faces: [[0, 'determined']], extra: undefined, keys: sitK({ RightArm: [-1.0, 0, 0], LeftArm: [-1.0, 0, 0] }) }), maya: sitMaya(), grim: grimAt(GF, 0, { faces: [[0, 'smug']] }) }, extras: classExtras('idle') });
shot(B('surprise'), { cam: orb(E(28) - B('surprise'), [0, 6.0, -10], 0.4, -0.2, -0.02, 0.0, 6.5, 5.0, 38, 34), aperture: 0.0015, focus: 'grim',
  actors: { grim: grimAt(GF, 0, { faces: [[0, 'evillaugh']], keys: [{ t: 0, LeftArm: [-1.2, 0.9, 0.3], RightArm: [-1.2, -0.9, -0.3], Head: [0.1, 0, 0] }] }) } });
// ===== 29. GRIMSBY: one hundred questions, every subject, twenty minutes =====
shot(L(29), { cam: cam((E(29) - L(29)) * 0.5, [[-3, 9.5, -4], [0, 9.5, -23.6]], [[-1.5, 9.5, -7], [0, 9.5, -23.6]], 52, 48), aperture: 0,
  actors: { grim: grimAt([-8, 0, -19], 0.7, { faces: [[0, 'evil']], keys: [{ t: 0, RightArm: [-2.2, 1.0, 0.2], Head: [0, 0.6, 0] }] }) } });
shot(L(29) + (E(29) - L(29)) * 0.5, { cam: cam((E(29) - L(29)) * 0.5 + 0.11, [[6.5, 12.6, -8], [6.5, 14.4, -23.5]], [[6.5, 13.6, -11], [6.5, 14.4, -23.5]], 46, 42), aperture: 0, actors: {} });
// ===== 30. the class gasped; I just picked up my pencil =====
shot(L(30), { cam: cam(B('pick') - L(30), [[-8, 7, -14], [-4, 4.5, 8]], [[-6, 6, -12], [-4, 4.5, 8]], 44, 42), aperture: 0,
  actors: { hero: sitHero({ faces: [[0, 'determined']], extra: undefined, prop: undefined, keys: sitK({ RightArm: [-1.0, 0, 0], LeftArm: [-1.0, 0, 0] }) }), maya: sitMaya({ faces: [[0, 'shocked']] }) }, extras: classExtras('gasp', { at: 0.3 }) });
shot(B('pick'), { cam: orb(E(30) - B('pick'), HEAD_SEAT, PI - 0.3, PI + 0.1, 0.06, 0.08, 5.2, 4.2, 34, 30), aperture: 0.002,
  actors: { hero: sitHero({ faces: [[0, 'determined']], keys: [{ t: 0, ...SIT, RightArm: [-0.6, 0, 0], LeftArm: [-1.0, 0, 0] }, { t: 0.5, ...SIT, RightArm: [-1.7, 0, 0.2], LeftArm: [-1.0, 0, 0], Head: [0.2, 0, 0] }], extra: undefined }) }, S: (S) => { S.paper = 'test'; S.paperP = 0; } });
// ===== 31. question twenty; the fire alarm; everyone ran =====
shot(L(31), { cam: cam(B('alarm') - L(31), [[2.0, 6.3, 4.4], [-0.2, 3.2, 2.2]], [[1.6, 5.7, 3.7], [-0.2, 3.2, 2.1]], 40, 36), aperture: 0.002, focus: PAPER,
  actors: { hero: sitHero({ extra: writing(16, 0.08) }) }, S: (S) => { S.paper = 'test'; S.paperP = 0.3; } });
shot(B('alarm'), { cam: cam(B('ran') - B('alarm'), [[-18, 11, -12], [-22, 12.5, -18]], [[-16, 10, -9], [-22, 12.5, -18]], 40, 46), aperture: 0, actors: {}, extras: classExtras('write') });
shot(B('ran'), { cam: cam(E(31) - B('ran'), [[12, 13, 24], [-8, 3, -4]], [[10, 11, 18], [-10, 3, -6]], 46, 46), aperture: 0,
  actors: { hero: sitHero({ faces: [[0, 'shocked']], extra: undefined, keys: sitK({ RightArm: [-1.1, 0, 0], LeftArm: [-1.0, 0, 0], Head: [0, 0.8, 0] }) }), maya: sitMaya({ faces: [[0, 'scared']], keys: sitK({ RightArm: [-1.0, 0, 0], LeftArm: [-1.0, 0, 0], Head: [0, 0.7, 0] }) }) },
  extras: classExtras('run', { at: 0.0 }) });
// ===== 32. never leave your desk; I stayed; a trick; zeros =====
shot(L(32), { cam: cam(B('stayed') - L(32), [[-12, 9.5, -1], [-23, 9, -2]], [[-14, 9.2, -1.6], [-23, 9, -2]], 44, 40), aperture: 0, actors: {} });
shot(B('stayed'), { cam: orb(B('trick') - B('stayed'), HEAD_SEAT, PI + 0.2, PI - 0.15, 0.08, 0.05, 5.8, 4.6, 36, 32), aperture: 0.0016,
  actors: { hero: sitHero({ faces: [[0, 'fierce']], extra: writing(12, 0.06) }) }, extras: () => [], S: (S) => { S.paper = 'test'; S.paperP = 0.4; } });
shot(B('trick'), { cam: orb(B('stop') - B('trick'), [-20, 5.9, -10], PI / 2 + 0.3, PI / 2 + 0.1, 0.0, 0.05, 6.5, 5.2, 38, 34), aperture: 0.0014, focus: 'grim',
  actors: { grim: grimAt([-20, 0, -10], PI / 2 + 0.3, { faces: [[0, 'evillaugh']], keys: [{ t: 0, RightArm: [-2.7, 0, -0.3], Head: [0.1, 0, 0] }] }) } });
shot(B('stop'), { cam: cam(E(32) - B('stop'), [[-12, 7, 20], [6, 3, -4]], [[-10, 9, 12], [6, 3, -4]], 44, 46), aperture: 0,
  actors: { hero: sitHero({ faces: [[0, 'determined']], extra: writing(12, 0.06) }) }, S: (S) => { S.paper = 'test'; S.paperP = 0.45; S.zeros = true; } });
// ===== 33. question sixty; the lights went out; writing by the window light =====
shot(L(33), { cam: cam(B('dark') - L(33), [[8, 15, -10], [0, 3, 6]], [[8, 14, -8], [0, 3, 6]], 44, 44), aperture: 0,
  actors: { hero: sitHero({ extra: writing(16, 0.08) }) } });
shot(B('dark'), { cam: orb(B('wrote') - B('dark'), HEAD_SEAT, PI + 0.9, PI + 1.1, 0.15, 0.1, 6, 5, 40, 38), aperture: 0.001,
  actors: { hero: sitHero({ faces: [[0, 'scared']], extra: undefined, keys: sitK({ ...writeArms, Head: [-0.4, 0.3, 0] }) }) }, S: (S) => { S.paper = 'test'; S.paperP = 0.6; } });
shot(B('wrote'), { cam: orb(E(33) - B('wrote'), HEAD_SEAT, PI - 0.6, PI - 0.4, 0.12, 0.08, 5.6, 4.6, 36, 34), aperture: 0.0015,
  actors: { hero: sitHero({ faces: [[0, 'fierce']], extra: writing(18, 0.09) }) }, S: (S) => { S.paper = 'test'; S.paperP = 0.75; } });
// ===== 34. question ninety-nine; done; three seconds left =====
shot(L(34), { cam: cam(B('three') - L(34), [[1.8, 6.0, 4.2], [-0.2, 3.2, 2.1]], [[1.3, 5.2, 3.4], [-0.2, 3.2, 2.1]], 40, 36), aperture: 0.002, focus: PAPER,
  actors: { hero: sitHero({ faces: [[0, 'fierce']], extra: writing(20, 0.1) }) }, S: (S) => { S.paper = 'test'; S.paperP = 0.95; } });
shot(B('three'), { cam: cam(E(34) - B('three'), [[6.5, 12.6, -8], [6.5, 14.4, -23.5]], [[6.5, 13.6, -11], [6.5, 14.4, -23.5]], 46, 42), aperture: 0, actors: {} });
// ===== 35. question one hundred =====
shot(L(35), { cam: cam(B('how') - L(35), [[0.6, 6.6, 4.4], [-0.2, 3.2, 2.0]], [[0.4, 5.6, 3.6], [-0.2, 3.2, 1.6]], 36, 32), aperture: 0, actors: {}, S: (S) => { S.paper = 'q100'; } });
shot(B('how'), { cam: cam(E(35) - B('how'), [[0.2, 5.6, 3.2], [-0.2, 3.2, 1.35]], [[0.1, 5.0, 2.7], [-0.2, 3.2, 1.35]], 34, 30), aperture: 0, actors: {}, S: (S) => { S.paper = 'q100'; } });
// ===== 36. I wrote: all of them. And the clock hit zero =====
shot(L(36), { cam: orb(B('zero2') - L(36), HEAD_SEAT, PI + 0.3, PI + 0.0, 0.06, 0.03, 5.2, 4.2, 34, 30), aperture: 0.002,
  actors: { hero: sitHero({ faces: [[0, 'fierce']], extra: writing(22, 0.12) }) }, S: (S) => { S.paper = 'all'; } });
shot(B('zero2'), { cam: cam(E(36) - B('zero2') + 0.14, [[6.5, 12.6, -8], [6.5, 14.4, -23.5]], [[6.5, 13.6, -11], [6.5, 14.4, -23.5]], 46, 42), aperture: 0, actors: {} });

// ===== 37. Grimsby picked up my paper; red pen moved fast =====
shot(L(37), { cam: orb(B('redpen') - L(37), [0.8, 5.6, 0.4], 0.7, 0.4, 0.05, 0.08, 7.5, 6.0, 40, 36), aperture: 0.0012, focus: 'grim',
  actors: { grim: grimAt([1.2, 0, -0.2], -0.3, { faces: [[0, 'smug']], prop: 'paper', propArm: 'LeftArm', keys: [{ t: 0, LeftArm: [-0.9, 0, 0] }, { t: 0.8, LeftArm: [-1.5, 0, -0.2], Head: [0.3, 0, 0] }] }),
    hero: sitHero({ faces: [[0, 'worried']], prop: undefined, extra: undefined, keys: sitK({ RightArm: [-1.0, 0, 0], LeftArm: [-1.0, 0, 0], Head: [-0.4, 0, 0] }) }), maya: sitMaya({ faces: [[0, 'worried']] }) }, S: (S) => { S.heldPaper = 'all'; } });
shot(B('redpen'), { cam: cam(E(37) - B('redpen'), [[3.0, 7.5, 3.2], [0.9, 4.4, 0.9]], [[2.6, 7.0, 2.8], [0.9, 4.4, 0.9]], 40, 36), aperture: 0.0015, focus: [0.9, 4.4, 0.9],
  actors: { grim: grimAt([1.2, 0, -0.2], -0.3, { faces: [[0, 'evil']], prop: 'redpen', prop2: 'paper', keys: [{ t: 0, LeftArm: [-1.5, 0.3, -0.2], RightArm: [-1.5, -0.3, 0.2], Head: [0.45, 0, 0] }], extra: writing(26, 0.14) }) }, S: (S) => { S.heldPaper = 'all'; } });
// ===== 38. GRIMSBY: Wrong. Ninety-nine. You stay. =====
shot(L(38), { cam: orb(E(38) - L(38) + 0.16, [1.2, 5.9, -0.2], PI - 0.3, PI - 0.1, -0.02, -0.04, 6.2, 5.0, 38, 34), aperture: 0.0012, focus: 'grim',
  actors: { grim: grimAt([1.2, 0, -0.2], -0.3 + PI, { faces: [[0, 'evil']], prop2: 'paper', keys: [{ t: 0, LeftArm: [-2.0, 0, 0.1], Head: [0.1, 0, 0] }] }) }, S: (S) => { S.heldPaper = '99'; } });
// ===== 39. my heart dropped; then I remembered Maya =====
shot(L(39), { cam: orb(B('remember') - L(39), HEAD_SEAT, PI, PI, 0.3, 0.0, 4.6, 5.4, 34, 40), aperture: 0.0016,
  actors: { hero: sitHero({ faces: [[0, 'crying']], prop: undefined, extra: undefined, keys: sitK({ RightArm: [-0.3, 0, -0.1], LeftArm: [-0.3, 0, 0.1], Head: [0.4, 0, 0], Torso: [0.2, 0, 0] }) }) } });
shot(B('remember'), { set: 'lib', cam: orb(E(39) - B('remember'), [MSEAT[0], 5.3, MSEAT[2]], PI - 0.2, PI + 0.1, 0.05, 0.03, 5.4, 4.5, 34, 32), aperture: 0.0016, focus: 'maya',
  actors: { maya: libMaya({ faces: [[0, 'determined']], prop: undefined, keys: sitK({ RightArm: [-1.6, 0.3, 0.3], LeftArm: [-1.0, 0, 0], Head: [0, 0.4, 0] }) }) }, S: (S) => { S.night = true; S.tint = [0.95, 0.9, 1.1]; S.sat = 0.7; } });
// ===== 40. "Open the answer key," I said. Right now. In front of everyone. =====
const HSTAND = [0.8, 0, 5.8];
shot(L(40), { cam: orb(B('now') - L(40), [0.8, 5.0, 5.8], PI + 0.35, PI + 0.15, -0.1, -0.05, 5.5, 4.4, 38, 34), aperture: 0.0012, focus: 'hero',
  actors: { hero: { pos: HSTAND, rotY: PI - 0.15, faces: [[0, 'fierce']], keys: [{ t: 0, RightArm: [-1.6, 0, 0], Head: [-0.05, 0, 0] }] } }, extras: classExtras('look', { to: [0, 0, 6] }) });
shot(B('now'), { cam: cam(B('front') - B('now'), [[1.5, 8, 0.0], [0.5, 6.8, -12]], [[1.3, 7.6, 1.6], [0.5, 6.8, -12]], 40, 36), aperture: 0.0012, focus: 'grim',
  actors: { hero: { pos: HSTAND, rotY: PI - 0.15, faces: [[0, 'fierce']], keys: [{ t: 0, RightArm: [-1.6, 0, 0] }] }, grim: grimAt([0.5, 0, -12], 0, { faces: [[0, 'shocked']], keys: [{ t: 0, Head: [0, 0, 0] }, { t: 0.4, Head: [0.1, 0, 0], Torso: [-0.1, 0, 0] }] }) } });
shot(B('front'), { cam: cam(E(40) - B('front') + 0.04, [[16, 14, 26], [0, 3, -2]], [[13, 13, 22], [0, 3, -4]], 46, 44), aperture: 0,
  actors: { hero: { pos: HSTAND, rotY: PI - 0.15, faces: [[0, 'fierce']], keys: [{ t: 0, RightArm: [-1.6, 0, 0] }] }, maya: sitMaya({ faces: [[0, 'determined']] }), grim: grimAt([0.5, 0, -12], 0, { faces: [[0, 'shocked']] }) }, extras: classExtras('look', { to: [0, 0, -12] }) });
// ===== 41. silent; Grimsby's hand started shaking =====
shot(L(41), { cam: cam(B('shaking') - L(41), [[-10, 4.6, -4], [6, 4.6, 12]], [[-9, 4.8, -1], [8, 4.6, 14]], 40, 40), aperture: 0, actors: { maya: sitMaya({ faces: [[0, 'shocked']] }) }, extras: classExtras('look', { to: [0, 0, -12], face: 'shocked' }) });
shot(B('shaking'), { cam: orb(E(41) - B('shaking'), [0.5, 4.5, -12], 0.3, 0.1, 0.05, 0.05, 6, 5, 40, 38), aperture: 0.0012, focus: 'grim',
  actors: { grim: grimAt([0.5, 0, -12], 0, { faces: [[0, 'scared']], keys: [{ t: 0, RightArm: [-0.9, 0, -0.1], LeftArm: [-0.4, 0, 0.1] }], extra: (t, p) => { p.RightArm[0] += Math.sin(t * 55) * 0.07; p.RightArm[2] += Math.cos(t * 47) * 0.06; } }) } });
// ===== 42. Maya grabbed the answer key and tore it open =====
shot(L(42), { cam: cam(B('tore') - L(42), [[-12, 11, -20], [-1, 3, -8]], [[-11, 10, -18], [-1, 3, -9]], 48, 46), aperture: 0, focus: 'maya',
  actors: { maya: heroWalk([MAYA_D[0] - 1, 0, 4], [-2.2, 0, -12.6], 0, 1.4, { faces: [[0, 'fierce']], keys: [{ t: 0 }, { t: 1.3, RightArm: [-1.6, 0, 0], LeftArm: [-1.6, 0, 0] }], prop: 'folder', propFrom: 1.4, walk: { until: 1.3, cadence: 11 } }), grim: grimAt([0.5, 0, -12], -0.6, { faces: [[0, 'scared']] }) } });
shot(B('tore'), { cam: orb(E(42) - B('tore') + 0.04, [-2.2, 5.0, -12.6], 0.5, 0.2, 0.0, 0.05, 5, 3.8, 38, 34), aperture: 0.0014, focus: 'maya',
  actors: { maya: { pos: [-2.2, 0, -12.6], rotY: 0.3, faces: [[0, 'fierce']], prop: 'key', keys: [{ t: 0, RightArm: [-1.5, 0, 0.3], LeftArm: [-1.5, 0, -0.3] }, { t: 0.3, RightArm: [-1.6, 0, -0.5], LeftArm: [-1.6, 0, 0.5] }] } } });
// ===== 43. every single answer matched mine =====
shot(L(43), { cam: cam(E(43) - L(43) - 0.9, [[-2.2, 5.0, -6.5], [-2.2, 3.6, -11.6]], [[-2.2, 4.8, -7.5], [-2.2, 3.6, -11.6]], 46, 42), aperture: 0, sway: 0.4,
  actors: { maya: { pos: [-2.2, 0, -12.6], rotY: 0, faces: [[0, 'fierce']], prop: 'key', keys: [{ t: 0, RightArm: [-1.6, 0, -0.5], LeftArm: [-1.6, 0, 0.5], Head: [0.3, 0, 0] }] } },
  after: (S, t, lt, { fx }) => { S.keyP = lt / (E(43) - L(43) - 1.0); } });
shot(E(43) - 0.9, { cam: orb(0.9 + 0.04, [0, 4.5, 2], PI + 0.6, PI + 0.9, 0.3, 0.35, 16, 14, 44, 44), aperture: 0,
  actors: { hero: { pos: HSTAND, rotY: PI - 0.15, faces: [[0, 'cheer']], keys: [{ t: 0, RightArm: [-0.2, 0, -2.6], LeftArm: [-0.2, 0, 2.6] }] }, maya: { pos: [-2.2, 0, -12.6], rotY: 0.2, faces: [[0, 'cheer']], prop: 'key', keys: [{ t: 0, RightArm: [-2.6, 0, -0.3], LeftArm: [-2.6, 0, 0.3] }] } }, extras: classExtras('look', { to: [0, 0, -12], face: 'happy' }) });
// ===== 44. the badge: STUDENT No. 1 =====
shot(L(44), { cam: orb(B('student') - L(44), [0.5, 5.6, -12], 0.15, 0.05, 0.05, 0.05, 6.0, 4.4, 38, 34), aperture: 0.0016, focus: 'grim',
  actors: { grim: grimAt([0.5, 0, -12], 0, { faces: [[0, 'scared']], keys: [{ t: 0, Head: [0.15, 0.2, 0] }] }) } });
shot(B('student'), { cam: cam(E(44) - B('student') + 0.04, [[1.5, 4.15, -9.2], [1.16, 3.95, -11.36]], [[1.35, 4.05, -9.9], [1.16, 3.95, -11.36]], 34, 30), aperture: 0, near: 0.02,
  actors: { grim: grimAt([0.5, 0, -12], 0, { faces: [[0, 'scared']], breathAmp: 0.005 }) } });
// ===== 45. he wasn't a principal; the first kid who never passed =====
shot(L(45), { cam: orb(B('first') - L(45), [0.5, 5.9, -12], 0.05, -0.05, -0.02, -0.04, 5.0, 6.0, 34, 36), aperture: 0.0016, focus: 'grim',
  actors: { grim: grimAt([0.5, 0, -12], 0, { faces: [[0, 'sad']], keys: [{ t: 0, Head: [0.25, 0, 0], RightArm: [-0.3, 0, 0], LeftArm: [-0.3, 0, 0] }] }) } });
shot(B('first'), { cam: cam(B('never') - B('first'), [[-8, 7, -8], [-14, 2.5, -15]], [[-9, 6, -10], [-14, 2.5, -15]], 40, 38), aperture: 0.0012, focus: [-14, 3, -15], actors: {},
  S: (S) => { S.tint = [1.05, 0.95, 0.85]; S.sat = 0.55; } });
shot(B('never'), { cam: cam(E(45) - B('never'), [[-6, 3.5, -2], [0.5, 7.3, -12]], [[-4.5, 3.0, -4.5], [0.5, 7.5, -12]], 40, 40), aperture: 0.001, focus: 'grim',
  actors: { grim: grimAt([0.5, 0, -12], -0.6, { faces: [[0, 'fierce']], keys: [{ t: 0, LeftArm: [-1.2, 0.9, 0.4], RightArm: [-1.2, -0.9, -0.4] }] }) }, extras: classExtras('look', { to: [0, 0, -12], face: 'sad' }) });

// ===== 46. the clock on the wall clicked: 3:59... 4:00 =====
shot(L(46), { cam: cam(B('four') - L(46), [[-6.5, 13, -11], [-6.5, 14.4, -23.6]], [[-6.5, 13.6, -13], [-6.5, 14.4, -23.6]], 44, 40), aperture: 0, actors: {} });
shot(B('four'), { cam: cam(E(46) - B('four'), [[-6.5, 14.0, -15], [-6.5, 14.4, -23.6]], [[-6.5, 13.0, -9], [-6.5, 14.0, -23.6]], 40, 50), aperture: 0, actors: {} });
// ===== 47. for the first time in seventy years, the final bell rang =====
shot(L(47), { cam: cam(B('rang') - L(47), [[-13, 10, -10], [-22, 12.5, -18]], [[-15, 10.8, -12.5], [-22, 12.5, -18]], 42, 38), aperture: 0, actors: {}, S: (S) => { S.alarm = false; } });
shot(B('rang'), { cam: cam(E(47) - B('rang'), [[14, 12, 22], [0, 3, -2]], [[10, 9, 16], [0, 4, -2]], 46, 46), aperture: 0,
  actors: { hero: { pos: HSTAND, rotY: PI, faces: [[0, 'cheer']], keys: [{ t: 0, RightArm: [-0.2, 0, -2.6], LeftArm: [-0.2, 0, 2.6], Head: [-0.3, 0, 0] }], extra: (t, p) => { p.y = Math.abs(Math.sin(t * 7)) * 0.7; } }, maya: { pos: [-2.2, 0, -12.6], rotY: 0.4, faces: [[0, 'cheer']], keys: [{ t: 0, RightArm: [-0.2, 0, -2.6], LeftArm: [-0.2, 0, 2.6] }], extra: (t, p) => { p.y = Math.abs(Math.sin(t * 7 + 1)) * 0.7; } } },
  extras: classExtras('cheer', { at: i => (i % 6) * 0.1 }) });
// ===== 48. GRIMSBY: No! Stop! Sit down! =====
shot(L(48), { cam: orb(E(48) - L(48) + 0.09, [0.5, 5.9, -12], 0.25, -0.2, -0.06, -0.08, 6.5, 5.0, 40, 36), aperture: 0.0014, focus: 'grim', shakeCam: 0.5,
  actors: { grim: grimAt([0.5, 0, -12], 0, { faces: [[0, 'fierce']], keys: [{ t: 0, LeftArm: [-0.3, 0, 2.6], RightArm: [-0.3, 0, -2.6], Head: [-0.2, 0, 0] }], shudder: 0.04 }) }, S: (S) => { S.shake = 0.4; } });

// ===== 49. the gates burst open; sunlight flooded the hallway =====
shot(L(49), { set: 'hall', cam: cam(B('sun') - L(49), [[HX + 2, 5, -30], [HX, 6, 0]], [[HX + 1, 5, -24], [HX, 6, 0]], 46, 44), aperture: 0, exposure: 0.8, bloomT: 2.6, actors: {}, extras: hallExtras() });
shot(B('sun'), { set: 'hall', cam: cam(E(49) - B('sun') + 0.04, [[HX - 4, 4, -46], [HX, 5, -2]], [[HX - 3, 4.5, -40], [HX, 5, -2]], 50, 46), aperture: 0, exposure: 0.8, bloomT: 2.6,
  actors: { hero: heroWalk([HX, 0, -26], [HX, 0, -12], 0, 2.4, { faces: [[0, 'starry']], keys: [{ t: 0 }], walk: { until: 2.4, cadence: 12 }, extra: run(12, 0.8) }) },
  extras: (t, lt) => hallExtras()(t, lt).map((d, i) => d && ({ ...d, rotY: 0, faces: [[0, 'cheer']], keys: [{ t: 0, RightArm: [-0.3, 0, -2.4], LeftArm: [-0.3, 0, 2.4] }] })) });
// ===== 50. I ran outside; the sun on my face; I was free =====
shot(L(50), { set: 'ext', cam: cam(B('felt') - L(50), [[XX + 6, 3, 30], [XX, 4, 8]], [[XX + 4, 3.5, 34], [XX, 4.5, 16]], 46, 42), aperture: 0,
  actors: { hero: heroWalk([XX, 0, 4], [XX, 0, 26], 0, 1.8, { faces: [[0, 'cheer']], extra: run(12, 0.9) }) } });
shot(B('felt'), { set: 'ext', cam: orb(B('free') - B('felt'), [XX, 5.4, 28], 0.3, 0.1, 0.1, 0.05, 5.6, 4.5, 36, 32), aperture: 0.0014, focus: 'hero',
  actors: { hero: { pos: [XX, 0, 28], rotY: 0.2, faces: [[0, 'smug']], keys: [{ t: 0, Head: [-0.4, 0, 0], LeftArm: [0, 0, 0.3], RightArm: [0, 0, -0.3] }] } } });
shot(B('free'), { set: 'ext', cam: cam(E(50) - B('free'), [[XX + 2, 2, 40], [XX, 6, 28]], [[XX + 8, 7, 48], [XX, 6, 26]], 44, 50), aperture: 0,
  actors: { hero: { pos: [XX, 0, 28], rotY: 0.1, faces: [[0, 'cheer']], keys: [{ t: 0, LeftArm: [-0.2, 0, 2.7], RightArm: [-0.2, 0, -2.7], Head: [-0.4, 0, 0] }], extra: (t, p) => { p.y = Math.abs(Math.sin(t * 6)) * 0.8; } } } });
// ===== 51. but I didn't go home; I turned around =====
shot(L(51), { set: 'ext', cam: cam(B('turned') - L(51), [[XX + 4, 4, GZ + 14], [XX, 5, GZ - 4]], [[XX + 3, 4.5, GZ + 10], [XX, 5, GZ - 4]], 42, 38), aperture: 0.0008, focus: 'hero',
  actors: { hero: { pos: [XX, 0, GZ - 2], rotY: 0, faces: [[0, 'neutral'], [0.6, 'sad']], keys: [{ t: 0, Head: [0, 0, 0] }, { t: 0.7, Head: [0, 0.7, 0] }] } } });
shot(B('turned'), { set: 'ext', cam: cam(E(51) - B('turned'), [[XX - 3, 3.5, GZ + 6], [XX, 6, 0]], [[XX - 2, 4, GZ + 2], [XX, 10, 0]], 46, 46), aperture: 0,
  actors: { hero: heroWalk([XX, 0, GZ - 4], [XX, 0, GZ - 16], 0, 2.4, { faces: [[0, 'determined']], walk: { until: 2.4, cadence: 8 } }) } });
// ===== 52. Maya was still in there =====
shot(L(52), { cam: orb(E(52) - L(52) + 0.14, HEAD_MAYA, PI + 0.6, PI + 0.4, 0.08, 0.05, 6.6, 5.4, 36, 34), aperture: 0.0016, focus: 'maya',
  actors: { maya: sitMaya({ faces: [[0, 'sad']], keys: sitK({ RightArm: [-1.0, 0, 0], LeftArm: [-1.0, 0, 0], Head: [0.1, -0.8, 0] }) }) }, S: (S) => { S.shafts = 0.9; } });
// ===== 53. for the next month, I taught every student =====
shot(L(53), { cam: cam(B('trick2') - L(53), [[-10, 7, 6], [0, 6, -22]], [[-8, 7, 2], [0, 6.5, -22]], 44, 42), aperture: 0,
  actors: { hero: { pos: [-4, 0, -21], rotY: 0.3, faces: [[0, 'happy']], keys: [{ t: 0, RightArm: [-2.5, 0.6, 0.3], Head: [0, 0.3, 0] }, { t: 1.0, RightArm: [-2.2, -0.4, 0.3] }, { t: 2, RightArm: [-2.5, 0.6, 0.3] }] }, maya: sitMaya({ faces: [[0, 'curious']] }) }, extras: classExtras('attentive') });
shot(B('trick2'), { cam: orb(B('lib2') - B('trick2'), [3, 4.6, 8], PI - 0.8, PI - 0.4, 0.2, 0.15, 12, 10, 42, 40), aperture: 0, actors: { maya: sitMaya({ faces: [[0, 'happy']], keys: sitK(writeArms), extra: writing(), prop: 'pencil' }) }, extras: classExtras('attentive') });
shot(B('lib2'), { set: 'lib', cam: cam(E(53) - B('lib2'), [[LX - 2, 9, 16], [LX, 3, 6]], [[LX + 2, 10, 15], [LX, 3, 6]], 48, 46), aperture: 0,
  actors: { hero: { pos: [LX, 0, 8], rotY: 0, faces: [[0, 'happy']], prop: 'book', keys: [{ t: 0, RightArm: [-1.4, 0, 0], LeftArm: [-2.4, 0, 0.3] }] }, maya: libMaya({ prop: 'book', faces: [[0, 'happy']] }) },
  extras: (t, lt) => SEATS.map((_, i) => i < 10 ? { pos: [LX - 9 + (i % 5) * 4.5, 0, 14 + Math.floor(i / 5) * 3.5], rotY: PI + (i % 5 - 2) * 0.15, faces: [[0, i % 2 ? 'curious' : 'happy']], keys: [{ t: 0, RightArm: [-1.2, 0, 0], LeftArm: [-1.2, 0, 0], Head: [0.1, 0, 0] }], prop: 'book', extra: idleHead(0.15) } : null) });
// ===== 54. one by one, they all scored one hundred: the old men, the teens, Maya last =====
const C54 = (i) => i < 6 ? B('old') - L(54) : i < 12 ? B('teens2') - L(54) : B('teens2') - L(54) + 0.6;
shot(L(54), { cam: cam(B('old') - L(54), [[0.0, 8, -18], [0, 3.6, 8]], [[0, 7, -14], [0, 3.6, 8]], 46, 44), aperture: 0, actors: { maya: sitMaya({ faces: [[0, 'worried']] }) }, extras: classExtras('cheer', { at: i => C54(i) + 0.4 + (i % 6) * 0.25 }) });
shot(B('old'), { cam: cam(B('teens2') - B('old'), [[4, 6.2, 12.6], [8, 5.2, ROWS[3] + 1.9]], [[4, 6.0, 13.4], [0, 5.2, ROWS[3] + 1.9]], 52, 52), aperture: 0, focus: [0, 5.5, ROWS[3] + 1.9],
  actors: {}, extras: (t, lt) => classExtras('cheer', { at: i => C54(i) - (B('old') - L(54)) })(t, lt).map((d, i) => i < 6 ? { pos: seatAt(...seatOf(i)), rotY: PI, faces: [[0, 'cheer']], keys: sitK({ LeftArm: [-0.4, 0, 2.5], RightArm: [-0.4, 0, -2.5], Head: [0, 0, 0] }), extra: (tt, p) => { p.LeftArm[2] += Math.sin(tt * 9 + i) * 0.25; p.RightArm[2] -= Math.sin(tt * 9 + i) * 0.25; } } : d) });
shot(B('teens2'), { cam: cam(B('mayaL') - B('teens2'), [[14, 10, 22], [0, 4, 4]], [[12, 9, 18], [0, 4, 4]], 44, 42), aperture: 0,
  actors: { maya: sitMaya({ faces: [[0, 'worried']] }) }, extras: (t, lt) => classExtras('cheer', { at: i => C54(i) - (B('teens2') - L(54)) })(t, lt) });
shot(B('mayaL'), { cam: orb(E(54) - B('mayaL'), [MAYA_SEAT[0], 5.5, MAYA_SEAT[2]], PI + 0.3, PI - 0.2, 0.15, 0.05, 5.5, 4.2, 38, 34), aperture: 0.0014, focus: 'maya',
  actors: { maya: { pos: [MAYA_SEAT[0], 0, MAYA_SEAT[2]], rotY: PI, faces: [[0, 'laughcry']], prop: 'paper', propRot: [PI, 0, 0], keys: [{ t: 0, RightArm: [-2.9, 0, -0.1], LeftArm: [-0.2, 0, 2.4], Head: [-0.3, 0, 0] }], extra: (t, p) => { p.y = Math.abs(Math.sin(t * 6)) * 0.8; } },
    hero: { pos: HSTAND, rotY: PI + 0.9, faces: [[0, 'cheer']], keys: [{ t: 0, RightArm: [-0.2, 0, -2.6], LeftArm: [-0.2, 0, 2.6] }], extra: (t, p) => { p.y = Math.abs(Math.sin(t * 6 + 1)) * 0.6; } } }, S: (S) => { S.heldPaper = '100'; } });
// ===== 55. we walked out of those gates together =====
const walkOut = (t, lt) => SEATS.map((_, i) => { const x = XX + ((i % 6) - 2.5) * 3.2, z = 10 + Math.floor(i / 6) * 4; return { pos: [x, 0, z], path: { p: [x, 0, z + 18], from: 0, to: 6, e: 'lin' }, rotY: 0, faces: [[0, i % 2 ? 'cheer' : 'happy']], keys: [{ t: 0, RightArm: i % 3 ? [0, 0, -0.1] : [-0.2, 0, -2.4] }], walk: { cadence: 7 } }; });
shot(L(55), { set: 'ext', cam: cam(E(55) - L(55) + 0.14, [[XX + 3, 4, GZ + 26], [XX, 5, GZ - 14]], [[XX + 2, 5, GZ + 18], [XX, 5, GZ - 10]], 46, 44), aperture: 0,
  actors: { hero: heroWalk([XX - 1.5, 0, GZ - 10], [XX - 1.5, 0, GZ + 6], 0, 6, { faces: [[0, 'cheer']], walk: { cadence: 7 } }), maya: heroWalk([XX + 1.5, 0, GZ - 10], [XX + 1.5, 0, GZ + 6], 0, 6, { faces: [[0, 'laughcry']], walk: { cadence: 7 } }) },
  extras: (t, lt) => walkOut(t, lt + 4) });
// ===== 56. Grimsby alone at a tiny desk, picks up a pencil, starts studying =====
const TINY = [-14, 0.1, -15 + 2.4];
const grimTiny = (d = {}) => ({ pos: TINY, rotY: PI, scale: 1.2, faces: [[0, 'sad']], keys: [{ t: 0, ...SIT, y: -1.75, LeftLeg: [-1.2, 0, 0.3], RightLeg: [-1.2, 0, -0.3], RightArm: [-0.9, 0, 0], LeftArm: [-0.9, 0, 0], Head: [0.3, 0, 0] }], ...d });
shot(L(56), { cam: cam(B('sat') - L(56), [[10, 13, 22], [-12, 3, -12]], [[6, 11, 16], [-12, 3, -12]], 44, 40), aperture: 0, actors: { grim: grimTiny() }, S: (S) => { S.shafts = 0.9; } });
shot(B('sat'), { cam: orb(B('pencil2') - B('sat'), [-14, 4.5, -12.6], PI - 0.6, PI - 0.3, 0.12, 0.08, 9, 7, 40, 38), aperture: 0.001, focus: 'grim', actors: { grim: grimTiny() }, S: (S) => { S.shafts = 0.9; } });
shot(B('pencil2'), { cam: orb(B('study') - B('pencil2'), [-14, 4.2, -13.4], PI + 0.5, PI + 0.3, 0.25, 0.2, 6.0, 5.0, 36, 34), aperture: 0.0016, focus: 'grim',
  actors: { grim: grimTiny({ prop: 'pencil', faces: [[0, 'curious']], keys: [{ t: 0, ...SIT, y: -1.75, LeftLeg: [-1.2, 0, 0.3], RightLeg: [-1.2, 0, -0.3], RightArm: [-0.9, 0, 0], LeftArm: [-0.9, 0, 0], Head: [0.3, 0, 0] }, { t: 0.7, ...SIT, y: -1.75, LeftLeg: [-1.2, 0, 0.3], RightLeg: [-1.2, 0, -0.3], RightArm: [-1.8, 0, 0.2], LeftArm: [-0.9, 0, 0], Head: [0.1, 0, 0] }] }) }, S: (S) => { S.shafts = 0.9; } });
shot(B('study'), { cam: cam(DURATION - B('study'), [[-9, 7, -4], [-14, 3.5, -13]], [[-2, 13, 10], [-12, 3, -12]], 40, 46), aperture: 0,
  actors: { grim: grimTiny({ prop: 'pencil', faces: [[0, 'determined']], keys: [{ t: 0, ...SIT, y: -1.75, LeftLeg: [-1.2, 0, 0.3], RightLeg: [-1.2, 0, -0.3], ...writeArms }], extra: writing(10, 0.06) }) }, S: (S) => { S.shafts = 0.9; } });

S_.sort((a, b) => a.from - b.from);
S_.forEach((s, i) => { s.to = i + 1 < S_.length ? S_[i + 1].from : DURATION + 1; });
export const SHOTS = S_;
