// "Crystal Deep, part 3: The Sky". Shots are tied to narration lines (LINES) and story beats (BEATS) from timeline.js.
// World (see util.js): the egg hatches on the shore of the west lake (HATCH) under its waterfall, with the Baron and his
// golems to the east; Glimmer Hollow is around the origin (market at MARKET); the drill waits at the mine gate (DRILL);
// the Baron's tower stands at TOWER (balcony at y 72, the fight on its +z side, where the floor wedge drops away);
// the dragons break through the ceiling at HOLE; the outside world is the set at SKY (the cave mouth at its centre).
// Bone angles [x, y, z]: x < 0 swings a limb forward; LeftArm z > 0 / RightArm z < 0 raise arms sideways; Head x < 0 lifts the chin.
// rotY: 0 faces +z. Times in keys/faces/cam are seconds from shot start. Dragons: actors 'shard' and 'mother' (see engine.js).
import { DURATION, LINES, BEATS, CAPTIONS } from './timeline.js';
import { TOWER, GATE, MARKET, HATCH, DRILL, HOLE, SKY, WEDGE, groundY, ease } from './util.js';
export { DURATION, CAPTIONS, BEATS, LINES };

const L = i => LINES[i].from, E = i => LINES[i].to, B = k => BEATS[k];
const PI = Math.PI;
const yaw = (a, b) => Math.atan2(b[0] - a[0], b[2] - a[2]);

// ---------------- poses ----------------
const idle = { Head: [0, 0, 0], LeftArm: [0, 0, 0.06], RightArm: [0, 0, -0.06] };
const MOOD = {
  idle: { faces: [[0, 'neutral']], keys: [{ t: 0, ...idle }], extra(t, p, i) { p.Head[1] += Math.sin(t * 0.8 + i) * 0.2; } },
  awe: { faces: [[0, 'curious']], keys: [{ t: 0, Head: [-0.45, 0, 0], LeftArm: [-0.2, 0, 0.3], RightArm: [-0.2, 0, -0.3] }], extra(t, p, i) { p.Head[1] += Math.sin(t * 0.7 + i) * 0.3; } },
  scared: { faces: [[0, 'scared']], keys: [{ t: 0, Head: [-0.2, 0, 0], LeftArm: [-1.2, 0, 0.5], RightArm: [-1.2, 0, -0.5], Torso: [-0.08, 0, 0] }], extra(t, p, i) { p.Head[1] += Math.sin(t * 2 + i) * 0.15; } },
  run: { faces: [[0, 'determined']], keys: [{ t: 0, Torso: [0.18, 0, 0] }],
    extra(t, p, i) { const ph = t * 13 + i, s = Math.sin(ph); p.LeftLeg[0] = -s * 1.0; p.RightLeg[0] = s * 1.0; p.LeftArm[0] = s * 1.1; p.RightArm[0] = -s * 1.1; p.y = Math.abs(Math.cos(ph)) * 0.35; } },
  cheer: { faces: [[0, 'cheer']], keys: [{ t: 0, LeftArm: [-2.8, 0, 0.3], RightArm: [-2.8, 0, -0.3], Head: [-0.3, 0, 0] }], extra(t, p, i) { const s = Math.sin(t * 6 + i * 1.7); p.LeftArm[2] += s * 0.25; p.RightArm[2] -= s * 0.25; p.y = Math.max(0, Math.sin(t * 6 + i)) * 0.3; } },
};
const S = [];
const shot = (from, def) => S.push({ from, ...def });
const cam = (dur, a, b, fa = 46, fb = fa, extra = {}) => [{ t: 0, pos: a[0], look: a[1], fov: fa, ...extra }, { t: dur, pos: b[0], look: b[1], fov: fb }];
const add = (a, b) => a.map((x, i) => x + b[i]);
const ground = (x, z, dy = 0) => [x, groundY(x, z) + dy, z];

// riding a dragon (legs astride, hands on her neck)
const RIDE = { LeftLeg: [-1.25, 0, 0.55], RightLeg: [-1.25, 0, -0.55], LeftArm: [-1.0, 0, 0.25], RightArm: [-1.0, 0, -0.25], Torso: [0.2, 0, 0], Head: [-0.1, 0, 0] };
const rider = (seat, faces, extra = {}, keys) => ({ ride: { d: 'shard', seat }, rotY: 0, faces, keys: keys || [{ t: 0, ...RIDE }], idx: seat, ...extra,
  extra: extra.extra || ((t, p, i) => { p.Head[1] += Math.sin(t * 0.9 + i) * 0.15; p.LeftArm[0] += Math.sin(t * 2 + i) * 0.05; }) });
const riders = (fh = [[0, 'determined']], fn = [[0, 'worried']]) => ({ hero: rider(0, fh), nib: rider(1, fn) });

// the hero holding the egg / the hatchling out in both hands
const HOLD = { RightArm: [-1.25, 0, 0.32], LeftArm: [-1.25, 0, -0.32], Head: [0.3, 0, 0] };
const HS = [HATCH.x, 0, HATCH.z], HY = PI / 2;                                   // the hero faces the Baron (+x)
const heroH = (faces, keys, extra = {}) => ({ pos: HS, ground: true, rotY: HY, faces, keys: keys || [{ t: 0, ...HOLD }], ...extra });
const eggHand = { eggAt: { off: [1.0, -2.25, -0.7] } };
const hatchling = (keys, extra = {}) => ({ inHand: { off: [1.0, -2.25, -0.7], dy: 0.3 }, rotY: -0.05, scale: 0.22, keys, ...extra });

// ---------------- the Baron and his golems on the shore ----------------
const BS = [HATCH.x + 15, 0, HATCH.z - 1], GG = [HATCH.x + 21, 0, HATCH.z - 9];
const golemStand = (k, x, z, ry, extra = {}) => ({ pos: [x, 0, z], ground: true, rotY: ry, faces: [[0, 'neutral']], keys: [{ t: 0, Head: [0.1, 0, 0], LeftArm: [-0.15, 0, 0.12], RightArm: [-0.15, 0, -0.12] }],
  extra: (t, p) => { p.Head[1] = Math.sin(t * 0.6 + k) * 0.12; }, ...extra });
const gStep = (cad = 3.2) => (t, p) => { const s = Math.sin(t * cad); p.LeftLeg[0] = -s * 0.55; p.RightLeg[0] = s * 0.55; p.LeftArm[0] = s * 0.45; p.RightArm[0] = -s * 0.45; p.y = Math.abs(Math.cos(t * cad)) * 0.12; };
const TOWARD = yaw(GG, [TOWER.x, 0, TOWER.z]);
const ARMY = [0, 1, 2, 3, 5, 6, 7];
const army = (moving = 0, t0 = 0) => { const o = {};
  ARMY.forEach((k, i) => { const row = Math.floor(i / 4), c = i % 4, x = HATCH.x + 34 + row * 12 + (c % 2) * 3, z = HATCH.z - 24 + c * 14;
    o['golem' + k] = moving ? { pos: [x, 0, z], ground: true, rotY: TOWARD, faces: [[0, 'neutral']], keys: [{ t: 0, Head: [0.15, 0, 0] }],
      path: { p: [x + Math.sin(TOWARD) * 60, 0, z + Math.cos(TOWARD) * 60], from: t0, to: t0 + 12, e: 'lin' }, extra: (t, p) => gStep(4.2)(t + k, p) }
      : golemStand(k, x, z, -PI / 2 + (z - HATCH.z) * -0.01); });
  return o; };
// the Baron rides on golem 4's right shoulder; Nib is pulled up onto the left one
const onGolem = (side, faces, keys, extra = {}) => ({ attachL: { key: 'golem4', bone: 'Torso', local: [side * 1.45, 1.75, 0.25], yawOf: true }, rotY: 0, faces, keys, ...extra });
const SITK = { LeftLeg: [-1.4, 0, 0.15], RightLeg: [-1.4, 0, -0.15] };
const g4 = (extra = {}) => ({ pos: GG, ground: true, rotY: -PI / 2, faces: [[0, 'neutral']], keys: [{ t: 0, Head: [0.15, 0, 0], LeftArm: [-0.2, 0, 0.1], RightArm: [-0.2, 0, -0.1] }], ...extra });

// ================= 1. THE HATCHING =================
shot(0, { aperture: 0.0024, focus: 'egg', ...eggHand, bloom: 0.5, camRel: 'egg', camEase: 'sin', cam: cam(B('shell') + 0.25, [[4.8, 1.6, 3.2], [-0.5, 0.8, 0]], [[3.8, 1.2, 2.5], [-0.3, 0.6, 0]], 40, 36),
  actors: { hero: heroH([[0, 'shocked']], [{ t: 0, ...HOLD }], { extra(t, p) { p.RightArm[0] += Math.sin(t * 38) * 0.02; } }) } });
shot(B('shell') + 0.25, { aperture: 0.002, focus: 'shard', ...eggHand, bloom: 0.45, camRel: 'egg', camEase: 'sin', cam: cam(L(2) - B('shell') - 0.25, [[4.6, 1.5, -2.8], [-0.2, 0.3, 0]], [[3.8, 1.2, -2.2], [0, 0.3, 0]], 40, 36),
  actors: { hero: heroH([[0, 'shocked'], [B('dragon') - B('shell'), 'happy']]),
    shard: hatchling([{ t: 0, neck: -0.4, head: -0.4, wing: 0, lie: 0.2, glow: 0.6, legsUp: 0.6, bob: -0.6 }, { t: B('dragon') - B('shell') - 0.25, neck: 0.1, head: 0, bob: -0.2, legsUp: 0.2, glow: 0.9 }, { t: B('dragon') - B('shell') + 0.5, neck: 0.6, head: 0.2, lie: 0, bob: 0, legsUp: 0, glow: 1.2 }],
      { extra(t, p) { p.neckYaw = Math.sin(t * 2.5) * 0.3; } }) } });
// 2. small, purple crystal, gold light through her wings
shot(L(2), { aperture: 0.0022, focus: 'shard', ...eggHand, bloom: 0.5, camRel: 'egg', camEase: 'sin', cam: cam(B('wings') - L(2), [[3.8, 1.0, 3.0], [0, 0.4, 0]], [[3.1, 0.9, 2.5], [0, 0.45, 0]], 36, 32),
  actors: { hero: heroH([[0, 'happy']]), shard: hatchling([{ t: 0, neck: 0.5, head: 0.1, glow: 1.2 }, { t: 1.2, neck: 0.7, head: 0.3 }], { extra(t, p) { p.neckYaw = Math.sin(t * 1.4) * 0.4; } }) } });
shot(B('wings'), { aperture: 0.002, focus: 'shard', ...eggHand, bloom: 0.6, camRel: 'egg', camEase: 'sin', cam: cam(L(3) - B('wings'), [[3.2, 2.6, 3.6], [0, 0.5, 0]], [[2.7, 2.2, 3.1], [0, 0.5, 0]], 40, 36),
  actors: { hero: heroH([[0, 'happy']]), shard: hatchling([{ t: 0, neck: 0.7, wing: 0.1, glow: 1.3 }, { t: 0.8, wing: 1, flap: 0.25, flapRate: 4, glow: 1.6, neck: 0.9, head: 0.3 }]) } });
// 3. she looked at me and chirped; I named her Shard
shot(L(3), { aperture: 0.0016, focus: 'hero', ...eggHand, camEase: 'sin', cam: cam(L(4) - L(3), [[HS[0] + 8.0, 5.0, HS[2] + 4.2], [HS[0] + 0.6, 3.5, HS[2]]], [[HS[0] + 7.0, 4.8, HS[2] + 3.6], [HS[0] + 0.6, 3.6, HS[2]]], 40, 36),
  actors: { hero: heroH([[0, 'curious'], [B('named') - L(3), 'happy']], [{ t: 0, ...HOLD, Head: [0.4, 0, 0] }, { t: B('named') - L(3) + 0.2, ...HOLD, Head: [0.25, 0.2, 0] }]),
    shard: hatchling([{ t: 0, neck: 0.9, head: 0.4, wing: 0.6, glow: 1.3 }, { t: B('chirp') - L(3) - 0.1, neck: 1.0, head: 0.7, jaw: 0 }, { t: B('chirp') - L(3) + 0.1, jaw: 0.6, headRoll: 0.4 }, { t: B('chirp') - L(3) + 0.5, jaw: 0, headRoll: 0.2 }, { t: B('named') - L(3) + 0.4, jaw: 0.5, wing: 1, flap: 0.3, flapRate: 9 }, { t: B('named') - L(3) + 0.8, jaw: 0, flap: 0 }]) } });

// ================= 2. THE BARON TAKES NIB =================
// golems start moving (Nib still dangling from golem 4's fist)
const holdNib = (faces = [[0, 'scared']]) => ({ attach: { key: 'golem4', arm: 'RightArm', off: [0.2, -3.6, 0.9] }, rotY: -PI / 2 + 0.3, faces, keys: [{ t: 0, LeftArm: [-0.6, 0, 0.9], RightArm: [-0.6, 0, -0.9], Head: [0.2, 0, 0] }],
  extra(t, p) { const s = Math.sin(t * 9); p.LeftLeg[0] = s * 0.7; p.RightLeg[0] = -s * 0.7; } });
shot(L(4), { aperture: 0, wide: true, camEase: 'sin', shakeCam: 0.5, cam: cam(B('grabN') - L(4), [[HS[0] - 6, 6, HS[2] + 26], [HS[0] + 26, 9, HS[2] - 8]], [[HS[0] - 4, 7, HS[2] + 30], [HS[0] + 28, 11, HS[2] - 8]], 50, 50), ...eggHand, egg: null,
  actors: { ...army(1, 0.3), golem4: g4({ keys: [{ t: 0, RightArm: [-2.9, 0, 0.1], Head: [-0.2, 0, 0] }] }), nib: holdNib(), baron: { pos: BS, ground: true, rotY: -PI / 2, faces: [[0, 'baronMad']], keys: [{ t: 0, RightArm: [-0.3, 0, -0.1] }, { t: 0.6, RightArm: [-1.6, 0, 0.3], Head: [-0.1, 0, 0] }] },
    hero: heroH([[0, 'shocked']], [{ t: 0, ...HOLD, Head: [0, 0, 0] }]), shard: hatchling([{ t: 0, neck: 0.8, wing: 0.4, glow: 1.2 }]) } });
// the Baron up on golem 4's shoulder pulls Nib up beside him
{ const d = L(5) - B('grabN'), up = 0.9;
  shot(B('grabN'), { aperture: 0, wide: true, focus: 'baron', camEase: 'sin', cam: cam(d, [[GG[0] - 18, 9, GG[2] + 16], [GG[0], 12.5, GG[2] + 1]], [[GG[0] - 16, 10, GG[2] + 15], [GG[0], 13, GG[2] + 1]], 42, 40), shakeCam: 0.3,
    actors: { golem4: g4({ keys: [{ t: 0, RightArm: [-2.9, 0, 0.1], Head: [-0.2, 0, 0] }, { t: up, RightArm: [-2.4, 0, 0.6], Head: [0.1, 0, 0] }] }),
      baron: onGolem(1, [[0, 'baronGrin']], [{ t: 0, ...SITK, RightArm: [-0.6, 0, -0.9], Head: [0.1, -0.5, 0] }, { t: up, ...SITK, RightArm: [-1.8, 0, -0.6], Head: [0.1, -0.2, 0] }, { t: up + 0.5, ...SITK, RightArm: [-1.1, 0, -0.5], Head: [0.05, -0.3, 0] }]),
      nib: { attachL: { key: 'golem4', bone: 'Torso', local: [-1.45, 1.75, 0.25], yawOf: true }, rotY: 0, faces: [[0, 'scared']], keys: [{ t: 0, ...SITK, LeftArm: [-0.5, 0, 0.6], RightArm: [-0.5, 0, -0.6] }],
        extra(t, p) { const s = Math.sin(t * 8); p.LeftLeg[0] += s * 0.3; p.RightLeg[0] -= s * 0.3; } } } }); }
// "Keep the lizard. I have a thousand more."
shot(L(5), { aperture: 0.001, focus: 'baron', camEase: 'sin', cam: cam(L(6) - L(5), [[GG[0] - 9.5, 16.5, GG[2] + 7.5], [GG[0] - 0.7, 14.6, GG[2] + 4]], [[GG[0] - 8.5, 16.3, GG[2] + 7], [GG[0] - 0.7, 14.7, GG[2] + 4]], 38, 34),
  actors: { golem4: g4({ keys: [{ t: 0, RightArm: [-0.4, 0, 0.1], Head: [0.1, 0, 0] }] }), baron: onGolem(1, [[0, 'baronGrin'], [1.4, 'baron']], [{ t: 0, ...SITK, LeftArm: [-1.1, 0, 0.5], RightArm: [-0.4, 0, -0.2], Head: [0.05, -0.25, 0] }, { t: 1.3, ...SITK, LeftArm: [-1.1, 0, 0.5], RightArm: [-1.4, 0, -0.5], Head: [-0.05, -0.1, 0] }]),
    nib: { attachL: { key: 'golem4', bone: 'Torso', local: [-1.45, 1.75, 0.25], yawOf: true }, rotY: 0, faces: [[0, 'scared']], keys: [{ t: 0, ...SITK, LeftArm: [-0.5, 0, 0.6], RightArm: [-0.5, 0, -0.6] }] } } });
// they ran back toward the tower
{ const d = B('after') - L(6), gx = GG[0], gz = GG[2], dx = Math.sin(TOWARD) * 40, dz = Math.cos(TOWARD) * 40;
  shot(L(6), { aperture: 0, wide: true, camEase: 'sin', shakeCam: 0.5, cam: cam(d, [[HS[0] - 3, 5.5, HS[2] - 6], [gx + dx * 0.5, 12, gz + dz * 0.5]], [[HS[0] - 4, 6, HS[2] - 7], [TOWER.x * 0.6 + gx * 0.4, 30, TOWER.z * 0.6 + gz * 0.4]], 46, 40),
    actors: { ...army(1, -4), golem4: g4({ rotY: TOWARD, path: { p: [gx + dx, 0, gz + dz], from: 0, to: d + 0.6, e: 'lin' }, keys: [{ t: 0, Head: [0.1, 0, 0] }], extra: (t, p) => gStep(4.6)(t, p) }),
      baron: onGolem(1, [[0, 'baronGrin']], [{ t: 0, ...SITK }]), nib: { attachL: { key: 'golem4', bone: 'Torso', local: [-1.45, 1.75, 0.25], yawOf: true }, rotY: 0, faces: [[0, 'scared']], keys: [{ t: 0, ...SITK, LeftArm: [-0.5, 0, 0.6] }] },
      hero: heroH([[0, 'fierce']], [{ t: 0, ...HOLD, Head: [0, 0, 0] }], { rotY: HY - 0.2 }), shard: hatchling([{ t: 0, neck: 0.9, head: 0.2, wing: 0.3, glow: 1.2 }]) } }); }

// ================= 3. AFTER THEM: SHE GROWS WITH EVERY STEP =================
{ const d = B('hollow') - L(7), p0 = [HS[0] + 4, 0, HS[2] + 2], dir = [Math.sin(TOWARD), 0, Math.cos(TOWARD)], p1 = add(p0, dir.map(x => x * 13));
  const steps = 5, t0 = B('step') - L(7);
  const growK = lt => { if (lt < t0) return 0; const k = (lt - t0) / 0.6; const n = Math.floor(k), f = k - n; return Math.min(steps, n + ease.back(Math.min(1, f * 2.2))) / steps; };
  shot(L(7), { aperture: 0, wide: true, focus: 'shard', camEase: 'sin', cam: cam(d, [[p0[0] + 9, 5, p0[2] + 15], [p0[0] + 2, 2.4, p0[2]]], [[p1[0] + 2, 6, p1[2] + 17], [p1[0], 3, p1[2]]], 44, 48),
    actors: { hero: { pos: add(p0, [0, 0, -3.4]), ground: true, rotY: TOWARD, faces: [[0, 'determined'], [t0 + 0.5, 'shocked'], [t0 + 1.6, 'happy']], keys: [{ t: 0, ...idle }], walk: { speed: 0, until: 99, cadence: 6.5, swing: 0.55 }, path: { p: add(p1, [0, 0, -3.4]), from: 0, to: d, e: 'lin' } },
      shard: { pos: p0, ground: true, rotY: TOWARD, path: { p: p1, from: 0, to: d, e: 'lin' }, scaleF: lt => 0.28 + growK(lt) * 0.55, keys: [{ t: 0, neck: 0.5, walk: 9, wing: 0.15, glow: 1.2 }, { t: d, neck: 0.6, walk: 7 }] } } }); }

// ================= 4. GLIMMER HOLLOW =================
const MK = MARKET;
const CROWD = [[MK.x + 6, MK.z + 9, 0], [MK.x + 10, MK.z + 6, 0], [MK.x + 2, MK.z + 11, 0], [MK.x - 6, MK.z + 10, 0], [MK.x + 14, MK.z + 1, 0], [MK.x + 9, MK.z - 8, 0], [MK.x + 3, MK.z - 11, 0],
  [MK.x - 4, MK.z - 10, 0], [MK.x + 16, MK.z + 9, 0], [MK.x - 10, MK.z + 13, 0], [MK.x + 13, MK.z - 12, 0], [MK.x + 19, MK.z - 4, 0]];
const crowdAt = (look, faces = [[0, 'shocked']], pose = 'look', dx = 0) => { const o = {}; CROWD.forEach(([x, z], i) => { const p = [x + dx, 0, z];
  o['crowd' + i] = { pos: p, ground: true, rotY: yaw(p, look), faces: i % 3 === 0 ? [[0, 'curious']] : faces, idx: i,
    keys: pose === 'cheer' ? MOOD.cheer.keys : [{ t: 0, Head: [-0.15, 0, 0], LeftArm: [-0.5 - (i % 2) * 0.6, 0, 0.3], RightArm: [-0.3, 0, -0.2] }],
    extra: pose === 'cheer' ? MOOD.cheer.extra : (t, p, k) => { p.Head[1] += Math.sin(t * 0.9 + k) * 0.15; } }; }); return o; };
{ const d = B('climb') - L(8), p0 = [MK.x - 44, 0, MK.z + 2], p1 = [MK.x - 17, 0, MK.z + 2];
  shot(L(8), { aperture: 0, wide: true, camEase: 'sin', cam: cam(d, [[MK.x - 52, 11, MK.z - 12], [MK.x - 24, 3.5, MK.z + 2]], [[MK.x - 34, 7, MK.z - 7], [MK.x - 17, 4, MK.z + 2]], 46, 42),
    actors: { shard: { pos: p0, ground: true, rotY: PI / 2, path: { p: p1, from: 0, to: d - 0.3, e: 'out' }, scale: 1.0, keys: [{ t: 0, neck: 0.55, walk: 6, wing: 0.15 }, { t: d - 0.4, walk: 6 }, { t: d, walk: 0, neck: 0.8, head: 0.2 }] },
      hero: { pos: add(p0, [0, 0, 3]), ground: true, rotY: PI / 2, faces: [[0, 'happy']], keys: [{ t: 0, ...idle }], walk: { speed: 0, until: d - 0.3, cadence: 6.5, swing: 0.55 }, path: { p: add(p1, [-1, 0, 3]), from: 0, to: d - 0.3, e: 'out' } },
      ...crowdAt([MK.x - 17, 3, MK.z + 2], undefined, 'look', -8) } }); }
// so I climbed on her back
{ const p1 = [MK.x - 17, 0, MK.z + 2], d = L(9) - B('climb');
  shot(B('climb'), { aperture: 0.0008, focus: 'hero', camEase: 'sin', cam: cam(d, [[p1[0] - 17, 8, p1[2] - 8], [p1[0], 4.5, p1[2]]], [[p1[0] - 15, 8.5, p1[2] - 7], [p1[0], 4.8, p1[2]]], 42, 40),
    actors: { shard: { pos: p1, ground: true, rotY: PI / 2, scale: 1.0, keys: [{ t: 0, neck: 0.8, head: 0.2, wing: 0.2 }, { t: 0.8, neck: 0.5, head: -0.1, wing: 0.5, glow: 1.3 }] },
      hero: { ride: { d: 'shard', seat: 0, off: [0, -3, 3] }, rotY: 0, faces: [[0, 'happy']], keys: [{ t: 0, ...idle, LeftArm: [-2.2, 0, 0.2], RightArm: [-2.2, 0, -0.2] }, { t: 0.6, ...RIDE }],
        extra(t, p) {} },
      ...crowdAt([p1[0], 3, p1[2]], [[0, 'happy']], 'look', -8) } });
  const S0 = S[S.length - 1]; S0.actors.hero.ride.offF = lt => { const k = ease.out(Math.min(1, lt / 0.7)); return [0, -3 * (1 - k) + Math.sin(PI * k) * 1.2, 3 * (1 - k)]; }; }

// ================= 5. THE DRILL AT THE GATE =================
const SD = [DRILL.x, 0, DRILL.z0 + 30];                                         // Shard faces the drill (-z)
const shardGate = (keys, extra = {}) => ({ pos: SD, ground: true, rotY: PI, scale: 1.15, keys, ...extra });
shot(L(9), { aperture: 0, wide: true, camEase: 'sin', gtao: false, cam: cam(B('glowD') - L(9), [[DRILL.x + 6, 12, SD[2] + 17], [DRILL.x, 3, DRILL.z0 - 2]], [[DRILL.x + 5, 11, SD[2] + 14], [DRILL.x, 3.5, DRILL.z0]], 46, 44),
  actors: { shard: shardGate([{ t: 0, neck: 0.5, wing: 0.3, glow: 1.1 }]), ...riders([[0, 'shocked']], [[0, 'scared']]) } });
shot(B('glowD'), { aperture: 0.0006, focus: [DRILL.x, 5, DRILL.z0 + 8], camEase: 'sin', exposure: 0.95, cam: cam(L(10) - B('glowD'), [[DRILL.x - 14, 3, DRILL.z0 + 16], [DRILL.x, 4.5, DRILL.z0]], [[DRILL.x - 12, 2.6, DRILL.z0 + 13], [DRILL.x, 4.5, DRILL.z0 - 2]], 44, 40), actors: {} });
// it charged straight at us
shot(L(10), { aperture: 0, wide: true, shakeCam: 0.6, cam: cam(B('mouth') - L(10), [[DRILL.x + 5, 3.2, SD[2] - 3], [DRILL.x, 4.5, DRILL.z0]], [[DRILL.x + 5.5, 3.4, SD[2] - 1], [DRILL.x, 4.5, DRILL.z0]], 52, 56),
  actors: { shard: shardGate([{ t: 0, neck: 0.4, wing: 0.5, glow: 1.1, head: -0.2 }, { t: 1.2, neck: 0.2, head: -0.3, wing: 0.7 }]), ...riders([[0, 'scared']], [[0, 'scared']]) } });
// Shard opened her mouth and breathed
shot(B('mouth'), { aperture: 0.0008, focus: 'shard', camEase: 'sin', cam: cam(B('notfire') - B('mouth'), [[SD[0] - 6, 3.6, SD[2] - 10], [SD[0], 5.2, SD[2] - 2.5]], [[SD[0] - 5.5, 3.8, SD[2] - 9], [SD[0], 5.4, SD[2] - 2.5]], 46, 44),
  actors: { shard: shardGate([{ t: 0, neck: 0.25, head: -0.25, jaw: 0, wing: 0.8, glow: 1.2 }, { t: 0.5, jaw: 0.75, neck: 0.15, head: -0.35, glow: 1.6, breath: 1 }]), ...riders([[0, 'shocked']], [[0, 'scared']]) } });
// not fire. crystal.
shot(B('notfire'), { aperture: 0, wide: true, camEase: 'sin', cam: cam(L(11) - B('notfire'), [[DRILL.x + 8, 17, SD[2] + 12], [DRILL.x, 3, DRILL.z1 - 2]], [[DRILL.x + 7, 15, SD[2] + 10], [DRILL.x, 3, DRILL.z1 - 3]], 50, 48),
  actors: { shard: shardGate([{ t: 0, neck: 0.15, head: -0.35, jaw: 0.8, wing: 0.9, flap: 0.1, glow: 1.6, breath: 1 }]), ...riders([[0, 'fierce']], [[0, 'shocked']]) } });

// ================= 6. FROZEN; SHATTERED =================
shot(L(11), { aperture: 0, wide: true, camEase: 'sin', cam: cam(B('shatter') - L(11), [[DRILL.x - 16, 9, DRILL.z1 + 6], [DRILL.x, 4, DRILL.z1 - 14]], [[DRILL.x - 20, 13, DRILL.z1 - 6], [DRILL.x, 4, DRILL.z1 - 16]], 50, 54),
  actors: { shard: shardGate([{ t: 0, neck: 0.15, head: -0.35, jaw: 0.8, wing: 0.9, glow: 1.6, breath: 1 }, { t: B('froze') - L(11), jaw: 0.1, neck: 0.5, head: 0, breath: 0 }]), ...riders([[0, 'fierce']], [[0, 'shocked']]) } });
shot(B('shatter'), { aperture: 0, wide: true, shakeCam: 0.5, camEase: 'sin', cam: cam(L(12) - B('shatter'), [[DRILL.x + 6, 4, SD[2] + 8], [DRILL.x, 5, DRILL.z1 - 6]], [[DRILL.x + 8, 5, SD[2] + 12], [DRILL.x, 6, DRILL.z1 - 6]], 56, 58),
  actors: { shard: shardGate([{ t: 0, neck: 0.6, head: 0.1, wing: 0.9, glow: 1.4 }, { t: 0.8, wing: 1, flap: 0.3 }]), ...riders([[0, 'happy']], [[0, 'cheer']]) } });

// ================= 7. UP THE SIDE OF THE TOWER =================
const FLY = (extra = {}) => ({ scale: 1.15, keys: [{ t: 0, neck: 0.45, head: 0.05, wing: 1, flap: 0.75, flapRate: 7, legsUp: 1, glow: 1.3 }], ...extra });
{ const d = L(13) - L(12);
  shot(L(12), { aperture: 0, wide: true, camEase: 'sin', cam: cam(d, [[TOWER.x - 60, 6, TOWER.z + 52], [TOWER.x - 30, 30, TOWER.z + 30]], [[TOWER.x - 62, 8, TOWER.z + 50], [TOWER.x - 34, 60, TOWER.z + 6]], 54, 58), lookAt: 'shard', lookK: 0.85,
    actors: { shard: FLY({ orbit: { c: [TOWER.x, 0, TOWER.z], r: 36, a0: PI * 0.62, w: -0.42, y0: 8, climb: 18 }, bank: 0.25 }), ...riders([[0, 'determined']], [[0, 'shocked']]) } }); }
// up close: every crystal in the walls was an egg
{ const a = PI * 0.92, rr = 27, c = [TOWER.x + Math.cos(a) * 24, 0, TOWER.z + Math.sin(a) * 24];
  shot(L(13), { aperture: 0, camEase: 'sin', cam: cam(B('eggs') - L(13), [[TOWER.x - 58, 50, TOWER.z + 26], [TOWER.x - 16, 50, TOWER.z + 2]], [[TOWER.x - 50, 52, TOWER.z + 18], [TOWER.x - 15, 52, TOWER.z - 4]], 50, 46),
    actors: { shard: FLY({ orbit: { c: [TOWER.x, 0, TOWER.z], r: rr, a0: a - 0.12, w: 0.12, y0: 47, climb: 0.8, bobA: 0.6 }, bank: -0.15, keys: [{ t: 0, neck: 0.4, head: -0.1, neckYaw: -0.5, wing: 1, flap: 0.5, flapRate: 6, legsUp: 1, glow: 1.3 }] }), ...riders([[0, 'shocked']], [[0, 'shocked']]) } });
  // macro: a baby curled up inside, its heart beating
  const e = [TOWER.x + Math.cos(a) * 15.6, 50, TOWER.z + Math.sin(a) * 15.6];
  shot(B('eggs'), { aperture: 0, bloom: 0.5, camEase: 'sin', cam: cam(B('thousands') - B('eggs'), [[TOWER.x - 34, 49, TOWER.z + 9], [TOWER.x - 15.9, 46.5, TOWER.z + 3.1]], [[TOWER.x - 29, 48, TOWER.z + 7.5], [TOWER.x - 15.9, 46.5, TOWER.z + 3.1]], 40, 34), actors: {} });
  shot(B('thousands'), { aperture: 0, wide: true, gtao: false, camEase: 'sin', towerGlow: 1.3, cam: cam(L(14) - B('thousands'), [[TOWER.x - 70, 40, TOWER.z + 60], [TOWER.x, 80, TOWER.z]], [[TOWER.x - 95, 30, TOWER.z + 85], [TOWER.x, 100, TOWER.z]], 56, 60),
    actors: { shard: FLY({ orbit: { c: [TOWER.x, 0, TOWER.z], r: 34, a0: a + 0.4, w: 0.35, y0: 58, climb: 4 }, bank: -0.25 }), ...riders([[0, 'shocked']], [[0, 'shocked']]) } }); }

// ================= 8. THE TOP: THE BARON, NIB, THE SWORD =================
const BY = TOWER.balY, TZ = TOWER.z;
const BAR = [0, BY, TZ + 24], NIBP = [-10, BY, TZ + 17.2], SHL = [9.5, BY, TZ + 18.5], SHY = yaw(SHL, BAR);
const deck = { exposure: 0.95 };
const baronD = (faces, keys, extra = {}) => ({ pos: BAR, rotY: yaw(BAR, SHL), faces, keys, prop: 'sword', propRot: [-0.15, 0, 0], ...extra });
const SWORD_UP = { RightArm: [-1.3, 0, 0.1], Head: [0.05, 0, 0] };
const nibTied = (faces = [[0, 'scared']], extra = {}) => ({ pos: NIBP, rotY: yaw(NIBP, BAR), faces, keys: [{ t: 0, LeftArm: [0.3, 0, -0.25], RightArm: [0.3, 0, 0.25], Head: [0.1, 0, 0] }], prop2: null, ...extra });
const shardDeck = (keys, extra = {}) => ({ pos: SHL, rotY: SHY, scale: 1.15, keys, ...extra });
shot(L(14), { ...deck, aperture: 0, wide: true, camEase: 'sin', cam: cam(B('sword') - L(14), [[34, BY + 18, TZ + 46], [2, BY + 2, TZ + 20]], [[24, BY + 9, TZ + 40], [2, BY + 3, TZ + 20]], 52, 50),
  actors: { shard: shardDeck([{ t: 0, neck: 0.4, wing: 1, flap: 0.5, legsUp: 0.6, bob: 2.2 }, { t: 1.2, wing: 0.6, flap: 0.1, legsUp: 0, bob: 0 }, { t: 2.0, wing: 0.2, flap: 0 }]),
    ...riders([[0, 'fierce']], [[0, 'worried']]), baron: baronD([[0, 'baronGrin']], [{ t: 0, RightArm: [-0.4, 0, -0.1] }]), nib: nibTied() } });
{ const S0 = S[S.length - 1]; delete S0.actors.nib; S0.actors.nib = nibTied(); S0.actors.hero = rider(0, [[0, 'fierce']]); }
shot(B('sword'), { ...deck, aperture: 0.0008, focus: 'baron', camEase: 'sin', cam: cam(L(15) - B('sword'), [[BAR[0] + 7, BY + 3.8, BAR[2] + 1.5], [BAR[0], BY + 3.2, BAR[2]]], [[BAR[0] + 6, BY + 3.9, BAR[2] + 1.2], [BAR[0], BY + 3.4, BAR[2]]], 46, 42),
  actors: { baron: baronD([[0, 'baron']], [{ t: 0, RightArm: [-0.4, 0, -0.1] }, { t: 0.7, ...SWORD_UP }]), nib: nibTied([[0, 'worried']]) } });
// "Do you know why my armor glows? Why I never grow old?"
shot(L(15), { ...deck, aperture: 0.0012, focus: 'baron', armorGlow: 0.6, camEase: 'sin', cam: cam(L(16) - L(15), [[BAR[0] + 5.2, BY + 5.0, BAR[2] - 1.2], [BAR[0], BY + 4.4, BAR[2]]], [[BAR[0] + 4.3, BY + 4.9, BAR[2] - 0.8], [BAR[0], BY + 4.5, BAR[2]]], 38, 34),
  actors: { baron: baronD([[0, 'baron'], [1.8, 'baronGrin']], [{ t: 0, ...SWORD_UP, LeftArm: [-0.8, 0, 0.6] }, { t: 1.8, ...SWORD_UP, LeftArm: [-0.3, 0, 0.2], Head: [-0.1, 0.1, 0] }]) } });
// "I drink their light. One egg at a time."
shot(L(16), { ...deck, aperture: 0, wide: true, drinkGlow: 1, armorGlow: 1.2, bloom: 0.55, camEase: 'sin', cam: cam(B('swing') - 0.35 - L(16), [[BAR[0] + 12, BY + 3, BAR[2] + 4], [BAR[0] - 2, BY + 8, BAR[2] - 5]], [[BAR[0] + 9, BY + 3.5, BAR[2] + 3], [BAR[0] - 1, BY + 6, BAR[2] - 4]], 54, 50),
  actors: { baron: baronD([[0, 'baronGrin']], [{ t: 0, ...SWORD_UP, LeftArm: [-1.0, 0, 0.5] }, { t: 0.8, ...SWORD_UP, LeftArm: [-2.9, 0, 0.4], Head: [-0.35, 0, 0] }], { extra(t, p) { p.LeftArm[2] += Math.sin(t * 3) * 0.1; } }) } });

// ================= 9. THE SWORD HITS SHARD =================
{ const dS = B('hit') - B('swing') + 0.35;
  shot(B('swing') - 0.35, { ...deck, aperture: 0, focus: 'baron', shakeCam: 0.3, cam: cam(B('fell') - B('swing') + 0.35, [[(BAR[0] + SHL[0]) / 2 + 12, BY + 6, (BAR[2] + SHL[2]) / 2 + 21], [(BAR[0] + SHL[0]) / 2, BY + 3.5, (BAR[2] + SHL[2]) / 2]], [[(BAR[0] + SHL[0]) / 2 + 12.5, BY + 6.5, (BAR[2] + SHL[2]) / 2 + 22], [(BAR[0] + SHL[0]) / 2, BY + 3.5, (BAR[2] + SHL[2]) / 2]], 48, 50),
    actors: { baron: baronD([[0, 'baronMad']], [{ t: 0, RightArm: [-3.0, 0, -0.4], Torso: [-0.1, -0.4, 0] }, { t: dS - 0.1, RightArm: [-3.0, 0, -0.6], Torso: [-0.12, -0.5, 0] }, { t: dS + 0.05, RightArm: [-1.0, 0, 0.6], Torso: [0.25, 0.5, 0] }]),
      shard: shardDeck([{ t: 0, neck: 0.8, head: 0.3, wing: 1, flap: 0.3, glow: 1.3 }, { t: dS, neck: 0.9, jaw: 0.6, headRoll: 0.6 }, { t: dS + 0.25, lie: 0.3, neck: 0.3 }]), ...riders([[0, 'fierce']], [[0, 'scared']]) } });
  { const S0 = S[S.length - 1]; delete S0.actors.nib; S0.actors.nib = nibTied([[0, 'shocked']]); } }
// she fell onto the roof (the hero thrown off)
const HD = [12, BY, TZ + 14];
shot(B('fell'), { ...deck, aperture: 0, wide: true, shakeCam: 0.4, cam: cam(L(18) - B('fell'), [[SHL[0] + 14, BY + 9, SHL[2] + 12], [SHL[0], BY + 1.5, SHL[2] - 1]], [[SHL[0] + 12, BY + 8, SHL[2] + 10], [SHL[0], BY + 1.5, SHL[2] - 1]], 48, 46),
  actors: { shard: shardDeck([{ t: 0, lie: 0.3, neck: 0.3, wing: 0.8, glow: 1.0 }, { t: 0.4, lie: 1, neck: -0.3, head: -0.2, wing: 0.5, glow: 0.8, e: 'in' }]),
    hero: { pos: add(SHL, [0, 3, 0]), rotY: SHY, faces: [[0, 'shocked']], keys: [{ t: 0, LeftArm: [-2.4, 0, 0.6], RightArm: [-2.4, 0, -0.6], Torso: [-0.3, 0, 0] }, { t: 0.5, Torso: [0.4, 0, 0], LeftArm: [-1.2, 0, 0.5], RightArm: [-1.2, 0, -0.5], y: -1.2, LeftLeg: [-0.8, 0, 0], RightLeg: [-0.6, 0, 0] }, { t: 1.0, y: 0, Torso: [0.15, 0, 0] }], path: { p: HD, from: 0, to: 0.5, e: 'in', arc: 1.5 } },
    nib: { pos: add(SHL, [-1, 3, -1.5]), rotY: SHY, faces: [[0, 'scared']], keys: [{ t: 0, LeftArm: [-2.4, 0, 0.6], RightArm: [-2.4, 0, -0.6] }, { t: 0.5, y: -1.0, Torso: [0.4, 0, 0] }, { t: 1.0, y: 0 }], path: { p: NIBP, from: 0, to: 0.6, e: 'in', arc: 2 } },
    baron: baronD([[0, 'baronGrin']], [{ t: 0, RightArm: [-1.0, 0, 0.6], Torso: [0.25, 0.5, 0] }, { t: 0.8, ...SWORD_UP }]) } });
// her light started fading
const SHARD_DOWN = (g0 = 0.7, g1 = 0.25) => shardDeck([{ t: 0, lie: 1, neck: -0.3, head: -0.2, wing: 0.5, glow: g0 }, { t: 2.2, glow: g1 }]);
shot(L(18), { ...deck, aperture: 0.0012, focus: 'shard', camEase: 'sin', cam: cam(B('raise') - L(18), [[SHL[0] - 4, BY + 7, SHL[2] + 5], [SHL[0], BY + 1, SHL[2]]], [[SHL[0] - 3.6, BY + 6.4, SHL[2] + 4.6], [SHL[0], BY + 1, SHL[2]]], 52, 48),
  actors: { shard: SHARD_DOWN(0.7, 0.35), hero: { pos: HD, rotY: yaw(HD, SHL), faces: [[0, 'sad']], keys: [{ t: 0, Torso: [0.4, 0, 0], LeftArm: [-1.2, 0, 0.2], RightArm: [-1.0, 0, -0.2], y: -0.9, LeftLeg: [-1.4, 0, 0], RightLeg: [-0.3, 0, 0] }] } } });
// the Baron raised his sword again
shot(B('raise'), { ...deck, aperture: 0, focus: 'baron', camEase: 'sin', cam: cam(L(19) - B('raise'), [[SHL[0] + 0.5, BY + 1.2, SHL[2] + 3.5], [BAR[0] + 3.5, BY + 4.5, BAR[2] - 2]], [[SHL[0] + 0.3, BY + 1.1, SHL[2] + 3.2], [BAR[0] + 3.5, BY + 5.5, BAR[2] - 2]], 54, 58),
  actors: { shard: SHARD_DOWN(0.35, 0.25), baron: { ...baronD([[0, 'baronGrin']], [{ t: 0, ...SWORD_UP }, { t: 0.9, RightArm: [-3.1, 0, 0.2], LeftArm: [-2.9, 0, -0.2], Head: [-0.3, 0, 0], Torso: [-0.12, 0, 0] }]), pos: add(BAR, [3.5, 0, -2]) } } });

// ================= 10. NIB IS FREE; THE COAT =================
const BAR2 = add(BAR, [3.5, 0, -2]);
const baronRaised = (faces, keys, extra) => ({ ...baronD(faces || [[0, 'baronGrin']], keys || [{ t: 0, RightArm: [-3.1, 0, 0.2], LeftArm: [-2.9, 0, -0.2], Head: [-0.3, 0, 0], Torso: [-0.12, 0, 0] }]), pos: BAR2, ...extra });
shot(L(19), { ...deck, aperture: 0.001, focus: 'nib', cam: cam(B('kick') - L(19), [[NIBP[0] + 6.5, BY + 4, NIBP[2] + 6], [NIBP[0], BY + 2.6, NIBP[2]]], [[NIBP[0] + 5.8, BY + 3.8, NIBP[2] + 5.3], [NIBP[0], BY + 2.6, NIBP[2]]], 44, 42),
  actors: { nib: { pos: NIBP, rotY: yaw(NIBP, BAR2), faces: [[0, 'fierce']], keys: [{ t: 0, LeftArm: [0.3, 0, -0.25], RightArm: [0.3, 0, 0.25] }, { t: 0.5, LeftArm: [-0.4, 0, 0.9], RightArm: [-0.4, 0, -0.9] }, { t: 0.9, LeftArm: [-0.2, 0, 0.2], RightArm: [-0.2, 0, -0.2] }] } } });
{ const nk = [BAR2[0] - 1.8, BY, BAR2[2] - 1.2];
  shot(B('kick'), { ...deck, aperture: 0, focus: 'baron', shakeCam: 0.3, cam: cam(B('ranC') - B('kick'), [[BAR2[0] + 2, BY + 3.4, BAR2[2] - 6.5], [BAR2[0] - 1, BY + 2.4, BAR2[2]]], [[BAR2[0] + 1.8, BY + 3.2, BAR2[2] - 6], [BAR2[0] - 1, BY + 2.4, BAR2[2]]], 50, 48),
    actors: { nib: { pos: NIBP, rotY: yaw(NIBP, nk), faces: [[0, 'fierce']], path: { p: nk, from: 0, to: 0.35, e: 'out' }, keys: [{ t: 0, ...idle }, { t: 0.3, RightLeg: [-1.5, 0, 0], Torso: [-0.2, 0, 0], LeftArm: [0.5, 0, 0.5] }, { t: 0.6, RightLeg: [0, 0, 0], Torso: [0, 0, 0] }], extra: MOOD.run.extra },
      baron: baronRaised([[0, 'baronGrin'], [0.35, 'baronScared']], [{ t: 0, RightArm: [-3.1, 0, 0.2], LeftArm: [-2.9, 0, -0.2], Head: [-0.3, 0, 0] }, { t: 0.4, rotZ: -0.3, RightArm: [-2.0, 0, -1.2], LeftArm: [-1.0, 0, 1.4], Head: [0.1, 0, 0], y: -0.5, LeftLeg: [-0.6, 0, 0] }, { t: 1.0, rotZ: -0.15, y: -0.2 }]) } });
  const S0 = S[S.length - 1]; S0.actors.nib.extra = (t, p) => { if (t < 0.3) MOOD.run.extra(t, p, 1); }; }
// I ran straight at his chest
shot(B('ranC'), { ...deck, aperture: 0, focus: 'hero', cam: cam(B('rip') - B('ranC'), [[HD[0] + 3.5, BY + 6.5, HD[2] - 1.5], [BAR2[0], BY + 2.5, BAR2[2]]], [[HD[0] + 3, BY + 6, HD[2] - 1], [BAR2[0], BY + 2.8, BAR2[2]]], 48, 46),
  actors: { hero: { pos: HD, rotY: yaw(HD, BAR2), ...MOOD.run, faces: [[0, 'fierce']], path: { p: add(BAR2, [1.2, 0, -1.1]), from: 0, to: B('rip') - B('ranC'), e: 'in' } },
    baron: baronRaised([[0, 'baronScared']], [{ t: 0, rotZ: -0.15, RightArm: [-2.4, 0, -0.8], LeftArm: [-1.0, 0, 1.0], Head: [0.1, 0, 0] }]) } });
// I ripped the crystal coat right off him
{ const d = L(21) - B('rip'), hp = add(BAR2, [1.2, 0, -1.1]);
  shot(B('rip'), { ...deck, aperture: 0, focus: 'baron', shakeCam: 0.3, cam: cam(d, [[BAR2[0] - 4.8, BY + 4, BAR2[2] - 5.1], [BAR2[0] + 0.6, BY + 3.4, BAR2[2] - 0.5]], [[BAR2[0] - 5.4, BY + 4.4, BAR2[2] - 5.8], [BAR2[0] + 0.6, BY + 3.4, BAR2[2] - 0.5]], 46, 48),
    coatFly: { t0: 0.25, t1: d, from: add(BAR2, [0.3, 3.8, 0.6]), to: add(BAR2, [9, 1, 14]), arc: 4 },
    actors: { hero: { pos: hp, rotY: yaw(hp, BAR2), faces: [[0, 'fierce']], keys: [{ t: 0, RightArm: [-1.8, 0, 0.2], LeftArm: [-1.8, 0, -0.2], Torso: [-0.1, 0, 0] }, { t: 0.25, RightArm: [-0.6, 0, -0.9], LeftArm: [-0.6, 0, 0.9], Torso: [0.15, -0.6, 0] }] },
      baron: baronRaised([[0, 'baronScared']], [{ t: 0, RightArm: [-2.4, 0, -0.8], LeftArm: [-1.0, 0, 1.0] }, { t: 0.3, rotY: -0.5, RightArm: [-1.2, 0, -1.2], LeftArm: [-1.2, 0, 1.2], Torso: [-0.15, 0, 0] }]) } }); }

// ================= 11. HE FADES =================
const BAR3 = BAR2;
const baronBare = (faces, keys, extra = {}) => ({ pos: BAR3, rotY: yaw(BAR3, SHL) - 0.5, faces, keys: keys || [{ t: 0, RightArm: [-0.4, 0, -0.2], LeftArm: [-0.4, 0, 0.2], Head: [0.05, 0, 0] }], prop: 'sword', ...extra });
shot(L(21), { ...deck, aperture: 0.001, focus: 'baron', camEase: 'sin', cam: cam(B('grey') - L(21), [[BAR3[0] + 6.4, BY + 3.6, BAR3[2] + 1], [BAR3[0], BY + 2.8, BAR3[2]]], [[BAR3[0] + 5.6, BY + 3.5, BAR3[2] + 0.8], [BAR3[0], BY + 2.9, BAR3[2]]], 46, 42),
  actors: { baron: baronBare([[0, 'baronScared']], [{ t: 0, RightArm: [-0.6, 0, -0.2], LeftArm: [-1.3, 0, 0.2], Head: [0.45, 0, 0] }]) } });
shot(B('grey'), { ...deck, aperture: 0.0014, focus: 'baron', camEase: 'sin', cam: cam(L(22) - B('grey'), [[BAR3[0] + 2.6, BY + 4.9, BAR3[2] - 3.4], [BAR3[0], BY + 4.6, BAR3[2]]], [[BAR3[0] + 2.0, BY + 4.8, BAR3[2] - 2.7], [BAR3[0], BY + 4.7, BAR3[2]]], 36, 32),
  actors: { baron: baronBare([[0, 'baronScared']], [{ t: 0, RightArm: [-0.5, 0, -0.2], LeftArm: [-0.5, 0, 0.2], Head: [0, 0, 0] }], { rotY: yaw(BAR3, SHL) + 0.4 }) } });

// ================= 12. SHARD ROARS; THE EGGS ANSWER =================
shot(L(22), { ...deck, aperture: 0, wide: true, bloom: 0.55, shakeCam: 0.6, camEase: 'sin', cam: cam(L(23) - L(22), [[SHL[0] - 6, BY + 1.2, SHL[2] - 3], [SHL[0], BY + 4, SHL[2] + 1]], [[SHL[0] - 6.3, BY + 0.9, SHL[2] - 3.4], [SHL[0], BY + 7, SHL[2] + 1]], 54, 60),
  actors: { shard: shardDeck([{ t: 0, lie: 1, neck: -0.3, glow: 0.3, wing: 0.5 }, { t: B('up') - L(22) + 0.5, lie: 0, neck: 0.5, glow: 0.9, wing: 0.6 }, { t: B('roar') - L(22) + 0.1, neck: 1.1, head: 0.7, jaw: 0.9, wing: 1, glow: 2.0, flap: 0.15 }, { t: L(23) - L(22), neck: 1.1, jaw: 0.8, glow: 2.0 }]),
    hero: { pos: HD, rotY: yaw(HD, SHL), faces: [[0, 'sad'], [B('roar') - L(22), 'shocked']], keys: [{ t: 0, Torso: [0.3, 0, 0], y: -0.6 }, { t: 0.8, Torso: [0, 0, 0], y: 0, Head: [-0.3, 0, 0] }] },
    baron: baronBare([[0, 'baronScared']], [{ t: 0, RightArm: [-1.8, 0, -0.6], LeftArm: [-1.8, 0, 0.6], Head: [-0.2, 0, 0], Torso: [-0.1, 0, 0] }]) } });
shot(L(23), { aperture: 0, wide: true, gtao: false, towerGlow: 1.4, camEase: 'sin', cam: cam(B('crackE') - L(23), [[TOWER.x + 120, 75, TOWER.z + 150], [TOWER.x, 110, TOWER.z]], [[TOWER.x + 105, 78, TOWER.z + 130], [TOWER.x, 105, TOWER.z]], 54, 52), actors: {} });

// ================= 13. THOUSANDS HATCH; THE TOWER FALLS APART =================
shot(B('crackE'), { aperture: 0, wide: true, gtao: false, bloom: 0.5, shakeCam: 0.5, camEase: 'sin', cam: cam(B('collapse') - B('crackE'), [[TOWER.x - 60, BY + 10, TOWER.z + 60], [TOWER.x, BY + 30, TOWER.z]], [[TOWER.x - 80, BY + 4, TOWER.z + 80], [TOWER.x, BY + 40, TOWER.z]], 58, 64),
  actors: { shard: shardDeck([{ t: 0, neck: 1.0, head: 0.5, jaw: 0.3, wing: 1, glow: 1.8 }]), hero: { pos: HD, rotY: 0.6, ...MOOD.awe }, nib: { pos: NIBP, rotY: 0.2, ...MOOD.awe, idx: 1 } } });
shot(B('collapse'), { aperture: 0, wide: true, gtao: false, shakeCam: 0.5, camEase: 'sin', cam: cam(L(25) - B('collapse'), [[TOWER.x + 150, 20, TOWER.z + 110], [TOWER.x, 120, TOWER.z]], [[TOWER.x + 170, 14, TOWER.z + 130], [TOWER.x, 110, TOWER.z]], 56, 54), actors: {} });

// ================= 14. THE FLOOR DROPS; THE BARON HANGS; HE FALLS =================
const EDGE = [0, BY, TZ + WEDGE.r0], HANG = [0, BY - 7.4, TZ + WEDGE.r0 + 0.9];
const hangK = [{ t: 0, LeftArm: [-3.05, 0, 0.12], RightArm: [-3.05, 0, -0.12], Head: [-0.4, 0, 0], LeftLeg: [-0.2, 0, 0], RightLeg: [0.15, 0, 0] }];
const hangX = (t, p) => { const s = Math.sin(t * 7); p.LeftLeg[0] += s * 0.4; p.RightLeg[0] -= s * 0.4; p.Torso[1] = Math.sin(t * 2) * 0.1; };
shot(L(25), { ...deck, aperture: 0, wide: true, shakeCam: 0.6, cam: cam(B('drop') - L(25) + 0.6, [[14, BY + 6, TZ + 40], [0, BY + 1, TZ + 22]], [[12, BY + 4, TZ + 38], [0, BY - 2, TZ + 22]], 50, 54),
  actors: { baron: { ...baronBare([[0, 'baronScared']], [{ t: 0, RightArm: [-1.8, 0, -0.9], LeftArm: [-1.8, 0, 0.9], Head: [0.2, 0, 0] }, { t: B('drop') - L(25), RightArm: [-2.6, 0, -0.3], LeftArm: [-2.6, 0, 0.3], Torso: [-0.2, 0, 0] }]), prop: null,
      pos: [0, BY, TZ + 24], rotY: 0, path: { p: HANG, from: B('drop') - L(25), to: B('drop') - L(25) + 0.45, e: 'in' } },
    hero: { pos: [4, BY, TZ + 16.4], rotY: 0.3, ...MOOD.scared }, nib: { pos: [-4, BY, TZ + 16.4], rotY: -0.2, ...MOOD.scared, idx: 1 }, shard: shardDeck([{ t: 0, neck: 0.8, wing: 0.8, glow: 1.4 }], { pos: [12, BY, TZ + 12], rotY: -0.6 }) } });
{ const S0 = S[S.length - 1]; S0.actors.baron.extra = (t, p) => { if (t > B('drop') - L(25) + 0.4) { p.LeftArm = [-3.05, 0, 0.12]; p.RightArm = [-3.05, 0, -0.12]; hangX(t, p); } }; }
// "You don't know what's up there!"
shot(B('drop') + 0.6, { ...deck, aperture: 0.001, focus: 'baron', cam: cam(B('fall') - B('drop') - 0.6, [[3.4, BY - 3.6, TZ + WEDGE.r0 + 6.5], [0, BY - 2.4, TZ + WEDGE.r0]], [[2.6, BY - 3.8, TZ + WEDGE.r0 + 5.4], [0, BY - 2.2, TZ + WEDGE.r0]], 44, 40),
  actors: { baron: { pos: HANG, rotY: 0, faces: [[0, 'baronScared'], [L(26) - B('drop') - 0.6, 'baronMad']], keys: hangK, extra: hangX } } });
// he fell into the dust
shot(L(27), { aperture: 0, wide: true, gtao: false, camEase: 'sin', cam: cam(B('jump') - L(27), [[3, BY + 4, TZ + WEDGE.r0 + 13], [0, BY - 14, TZ + WEDGE.r0 + 2]], [[3, BY + 4, TZ + WEDGE.r0 + 13], [0, 10, TZ + WEDGE.r0 + 5]], 52, 52),
  actors: { baron: { pos: HANG, rotY: 0, faces: [[0, 'baronScared']], keys: [{ t: 0, ...hangK[0] }, { t: 0.4, LeftArm: [-2.6, 0, 1.2], RightArm: [-2.6, 0, -1.2], Head: [-0.5, 0, 0], rotX: 0.5 }, { t: 1.0, rotX: 1.4 }], path: { p: [0, 2, TZ + WEDGE.r0 + 6], from: 0.15, to: 1.25, e: 'in' } } } });
// Nib and I jumped onto Shard's back
{ const SJ = [10, BY, TZ + 13], d = L(28) - B('jump');
  shot(B('jump'), { ...deck, aperture: 0, focus: 'hero', camEase: 'sin', shakeCam: 0.4, cam: cam(d, [[SJ[0] + 12, BY + 6.5, SJ[2] + 8], [SJ[0], BY + 3.5, SJ[2]]], [[SJ[0] + 11.5, BY + 7, SJ[2] + 7.5], [SJ[0], BY + 4.2, SJ[2]]], 48, 48),
    actors: { shard: { pos: SJ, rotY: -0.6, scale: 1.15, keys: [{ t: 0, neck: 0.6, wing: 0.9, glow: 1.5 }, { t: d, wing: 1, flap: 0.4, bob: 0.8 }] },
      hero: { ride: { d: 'shard', seat: 0 }, rotY: 0, faces: [[0, 'determined']], keys: [{ t: 0, LeftArm: [-2.6, 0, 0.3], RightArm: [-2.6, 0, -0.3] }, { t: 0.5, ...RIDE }] },
      nib: { ride: { d: 'shard', seat: 1 }, rotY: 0, faces: [[0, 'scared']], keys: [{ t: 0, LeftArm: [-2.6, 0, 0.3], RightArm: [-2.6, 0, -0.3] }, { t: 0.6, ...RIDE }], idx: 1 } } });
  const S0 = S[S.length - 1];
  S0.actors.hero.ride.offF = lt => { const k = ease.out(Math.min(1, lt / 0.55)); return [-4 * (1 - k), -2.5 * (1 - k) + Math.sin(PI * k) * 2, 3 * (1 - k)]; };
  S0.actors.nib.ride.offF = lt => { const k = ease.out(Math.min(1, Math.max(0, lt - 0.15) / 0.55)); return [-5 * (1 - k), -2.5 * (1 - k) + Math.sin(PI * k) * 2, 2 * (1 - k)]; }; }

// ================= 15. UP: THE CEILING =================
{ const d = B('hitC') - L(28);
  shot(L(28), { aperture: 0, wide: true, gtao: false, camEase: 'sin', cam: cam(d, [[TOWER.x + 30, BY + 30, TOWER.z + 70], [TOWER.x + 20, BY + 80, TOWER.z + 30]], [[TOWER.x + 34, BY + 80, TOWER.z + 76], [HOLE.x, HOLE.y, HOLE.z]], 60, 62),
    actors: { shard: FLY({ pos: [TOWER.x + 12, BY + 4, TOWER.z + 18], path: { p: [HOLE.x - 10, HOLE.y - 40, HOLE.z + 10], from: 0, to: d + 1.5, e: 'in' }, rotY: 0.6, keys: [{ t: 0, pitch: -0.9, neck: 0.9, head: 0.4, wing: 1, flap: 0.8, legsUp: 1, glow: 1.6 }] }), ...riders([[0, 'fierce']], [[0, 'scared']]) } }); }
shot(B('hitC'), { aperture: 0, wide: true, gtao: false, shakeCam: 0.6, camEase: 'sin', cam: cam(L(29) - B('hitC'), [[HOLE.x + 120, 120, HOLE.z + 150], [HOLE.x, HOLE.y - 10, HOLE.z]], [[HOLE.x + 110, 110, HOLE.z + 140], [HOLE.x, HOLE.y - 14, HOLE.z]], 50, 50), actors: {} });

// ================= 16. ROCK EXPLODED; LIGHT POURS IN =================
shot(L(29), { aperture: 0, wide: true, gtao: false, shakeCam: 0.6, camEase: 'sin', cam: cam(B('light') - L(29), [[HOLE.x + 60, HOLE.y - 70, HOLE.z + 80], [HOLE.x, HOLE.y, HOLE.z]], [[HOLE.x + 56, HOLE.y - 76, HOLE.z + 76], [HOLE.x, HOLE.y, HOLE.z]], 54, 56), actors: {} });
shot(B('light'), { aperture: 0, wide: true, gtao: false, bloom: 0.6, camEase: 'sin', cam: cam(B('real') - B('light'), [[-60, 12, 90], [HOLE.x, 120, HOLE.z]], [[-70, 10, 100], [HOLE.x, 140, HOLE.z]], 62, 62), actors: { ...crowdAt([HOLE.x, 200, HOLE.z], [[0, 'shocked']]) } });
{ const S0 = S[S.length - 1]; for (const [k, a] of Object.entries(S0.actors)) { a.pos = [a.pos[0] - 10, 0, a.pos[2] + 26]; a.rotY = yaw(a.pos, [HOLE.x, 0, HOLE.z]); a.keys = [{ t: 0, Head: [-0.7, 0, 0], LeftArm: [-0.6, 0, 0.3], RightArm: [-0.5, 0, -0.3] }]; } }
shot(B('real'), { aperture: 0.001, focus: 'hero', bloom: 0.4, exposure: 0.55, camRel: 'shard', camRelRot: true, cam: cam(L(30) - B('real'), [[0.8, 10, -9], [0, 6, 2]], [[0.6, 9.6, -8], [0, 6.2, 2]], 46, 42),
  actors: { shard: FLY({ pos: [HOLE.x - 6, HOLE.y - 60, HOLE.z + 6], rotY: 0.6, flyBob: 0.6, keys: [{ t: 0, pitch: -0.5, neck: 0.8, head: 0.3, wing: 1, flap: 0.7, legsUp: 1, glow: 1.6 }] }), ...riders([[0, 'shocked']], [[0, 'shocked']]) } });

// ================= 17. THROUGH THE HOLE, OUT INTO THE OPEN =================
shot(L(30), { aperture: 0, wide: true, gtao: false, bloom: 0.45, exposure: 0.55, camEase: 'in', cam: cam(B('open') - L(30), [[HOLE.x + 8, HOLE.y - 70, HOLE.z + 20], [HOLE.x, HOLE.y, HOLE.z]], [[HOLE.x + 6, HOLE.y - 30, HOLE.z + 12], [HOLE.x, HOLE.y + 20, HOLE.z]], 56, 62),
  actors: { shard: FLY({ pos: [HOLE.x + 2, HOLE.y - 56, HOLE.z + 8], path: { p: [HOLE.x, HOLE.y + 6, HOLE.z], from: 0, to: B('open') - L(30), e: 'in' }, rotY: 0.6, keys: [{ t: 0, pitch: -1.2, neck: 1.0, head: 0.5, wing: 1, flap: 0.9, legsUp: 1, glow: 1.6 }] }), ...riders([[0, 'fierce']], [[0, 'shocked']]) } });
const SX = SKY.x, SZ = SKY.z;
shot(B('open'), { set: 'sky', aperture: 0, wide: true, camEase: 'sin', fadeIn: 0.5, cam: cam(L(31) - B('open'), [[SX + 60, 8, SZ + 90], [SX, 20, SZ]], [[SX + 70, 10, SZ + 100], [SX, 50, SZ]], 56, 58), lookAt: 'shard', lookK: 0.6,
  actors: { shard: FLY({ pos: [SX, -10, SZ], path: { p: [SX + 6, 60, SZ - 8], from: 0, to: L(31) - B('open') + 0.8, e: 'out' }, rotY: 0.5, keys: [{ t: 0, pitch: -1.1, neck: 1.0, head: 0.5, wing: 1, flap: 0.9, legsUp: 1, glow: 1.4 }, { t: 1.4, pitch: -0.5 }] }), ...riders([[0, 'shocked']], [[0, 'shocked']]) } });

// ================= 18. BLUE. EVERYWHERE. =================
const SKYFLY = (extra = {}) => FLY({ orbit: { c: [SX, 0, SZ], r: 70, a0: 0.4, w: 0.16, y0: 70, climb: 1.2 }, bank: -0.2, flyBob: 0, keys: [{ t: 0, neck: 0.5, head: 0.1, wing: 1, flap: 0.55, flapRate: 4.5, legsUp: 1, glow: 1.2 }], ...extra });
const OFF = (t0) => ({ orbit: { c: [SX, 0, SZ], r: 70, a0: 0.4 + 0.16 * (t0 - B('blue')), w: 0.16, y0: 70 + 1.2 * (t0 - B('blue')), climb: 1.2 } });
shot(L(31), { set: 'sky', aperture: 0, wide: true, camRel: 'shard', camRelRot: true, cam: cam(B('clouds') - L(31), [[-2.5, 4.6, -6], [-2, 30, 40]], [[-2.8, 4.4, -6.5], [-8, 44, 40]], 66, 70),
  actors: { shard: SKYFLY(), ...riders([[0, 'shocked']], [[0, 'shocked']]) } });
{ const S0 = S[S.length - 1]; S0.actors.hero.keys = [{ t: 0, ...RIDE, Head: [-0.6, 0.3, 0] }]; S0.actors.nib.keys = [{ t: 0, ...RIDE, Head: [-0.6, -0.4, 0] }]; }
shot(B('clouds'), { set: 'sky', aperture: 0, wide: true, camEase: 'sin', cam: cam(B('air') - B('clouds'), [[SX - 160, 230, SZ + 60], [SX - 260, 260, SZ - 200]], [[SX - 175, 236, SZ + 40], [SX - 270, 262, SZ - 210]], 56, 56),
  actors: { shard: FLY({ pos: [SX - 150, 228, SZ + 30], path: { p: [SX - 210, 240, SZ - 80], from: 0, to: 2, e: 'lin' }, rotY: yaw([SX - 150, 0, SZ + 30], [SX - 210, 0, SZ - 80]), bank: 0.15, keys: [{ t: 0, neck: 0.5, wing: 1, flap: 0.6, flapRate: 5, legsUp: 1 }] }), ...riders([[0, 'happy']], [[0, 'happy']]) } });
shot(B('air'), { set: 'sky', aperture: 0.001, focus: 'hero', camRel: 'shard', camRelRot: true, cam: cam(B('sun') - B('air'), [[7.5, 9.5, 4.8], [0, 6, 0]], [[7.0, 9.3, 4.3], [0, 6.1, 0]], 48, 44),
  actors: { shard: SKYFLY(OFF(B('air'))), hero: rider(0, [[0, 'happy']], {}, [{ t: 0, ...RIDE, Head: [-0.35, 0.2, 0], LeftArm: [-2.6, 0, 0.6], RightArm: [-1.0, 0, -0.25] }]), nib: rider(1, [[0, 'happy']]) } });
shot(B('sun'), { set: 'sky', aperture: 0, wide: true, camEase: 'sin', bloom: 0.35, exposure: 0.75, cam: cam(L(32) - B('sun'), [[SX + 30, 40, SZ + 120], [SX - 600, 900, SZ - 1700]], [[SX + 34, 36, SZ + 126], [SX - 640, 920, SZ - 1700]], 50, 46),
  actors: { shard: SKYFLY(OFF(B('sun'))), ...riders([[0, 'happy']], [[0, 'happy']]) } });

// ================= 19. NIB CRIED; I LAUGHED; THE VILLAGE CLIMBS OUT =================
shot(L(32), { set: 'sky', aperture: 0.0012, focus: 'nib', camRel: 'shard', camRelRot: true, cam: cam(B('laugh') - L(32), [[-1.8, 8.8, 6.6], [0, 5.8, -0.86]], [[-1.5, 8.6, 6.0], [0, 5.9, -0.86]], 38, 34),
  actors: { shard: SKYFLY(OFF(L(32))), hero: rider(0, [[0, 'happy']]), nib: rider(1, [[0, 'laughcry']], {}, [{ t: 0, ...RIDE, Head: [-0.2, 0, 0], LeftArm: [-1.6, 0, 0.3] }]) } });
shot(B('laugh'), { set: 'sky', aperture: 0.0012, focus: 'hero', camRel: 'shard', camRelRot: true, cam: cam(B('village') - B('laugh'), [[1.8, 9.0, 7.0], [0, 6.0, 0.86]], [[1.5, 8.8, 6.4], [0, 6.1, 0.86]], 38, 34),
  actors: { shard: SKYFLY(OFF(B('laugh'))), hero: rider(0, [[0, 'cheer']], { extra(t, p) { p.Head[0] = -0.4 + Math.sin(t * 9) * 0.08; p.Torso[0] = 0.1 + Math.sin(t * 9) * 0.05; } }, [{ t: 0, ...RIDE, LeftArm: [-2.7, 0, 0.5], RightArm: [-2.7, 0, -0.5] }]), nib: rider(1, [[0, 'laughcry']]) } });
{ const vil = {}; const rimP = (i) => { const a = 2.2 + i * 0.16, d = 31 + (i % 3) * 2.2; return [SX + Math.cos(a) * d, 0, SZ + Math.sin(a) * d]; };
  for (let i = 0; i < 14; i++) { const p = rimP(i), climb = i % 3 === 0;
    vil['crowd' + i] = { pos: climb ? [p[0] + (SX - p[0]) * 0.08, -4.2, p[2] + (SZ - p[2]) * 0.08] : p, ground: false, rotY: yaw([SX, 0, SZ], p), idx: i, faces: [[0, i % 2 ? 'cheer' : 'shocked']],
      ...(climb ? { path: { p: [p[0], 0.4, p[2]], from: 0.3 + (i % 4) * 0.3, to: 1.6 + (i % 4) * 0.3 }, keys: [{ t: 0, LeftArm: [-2.9, 0, 0.2], RightArm: [-2.9, 0, -0.2], Head: [-0.3, 0, 0] }, { t: 2.0, ...MOOD.cheer.keys[0] }] }
        : { keys: MOOD.cheer.keys, extra: MOOD.cheer.extra }) };
    if (!climb) vil['crowd' + i].pos[1] = 0.5; }
  shot(B('village'), { set: 'sky', aperture: 0, wide: true, camEase: 'sin', cam: cam(L(33) - B('village'), [[SX - 30, 7, SZ + 56], [SX - 4, 3, SZ + 14]], [[SX - 36, 10, SZ + 62], [SX - 4, 5, SZ + 14]], 50, 54), actors: vil }); }

// ================= 20. SO MUCH BIGGER THAN THE CAVE =================
shot(L(33), { set: 'sky', aperture: 0, wide: true, camEase: 'sin', cam: cam(L(34) - L(33), [[SX + 40, 90, SZ + 70], [SX - 40, 70, SZ - 120]], [[SX + 120, 200, SZ + 240], [SX - 120, 60, SZ - 300]], 50, 62),
  actors: { shard: SKYFLY(OFF(L(33))), ...riders([[0, 'happy']], [[0, 'happy']]) } });

// ================= 21. SOMETHING ROARED BACK =================
const MOM = [SX - 300, 0, SZ - 1900];
const mother = (keys, extra = {}) => ({ pos: MOM, rotY: 0.16, scale: 110, keys, ...extra });
shot(L(34), { set: 'sky', aperture: 0, wide: true, camEase: 'sin', cam: cam(B('roarM') - L(34), [[SX - 40, 110, SZ - 60], [MOM[0], 380, MOM[2]]], [[SX - 44, 112, SZ - 70], [MOM[0], 400, MOM[2]]], 40, 36),
  actors: { mother: mother([{ t: 0, neck: 0.8, wing: 0.2 }], { pos: [MOM[0], -640, MOM[2]], path: { p: [MOM[0], -560, MOM[2]], from: 0, to: 3, e: 'io' } }) } });
shot(B('roarM'), { set: 'sky', aperture: 0, wide: true, shakeCam: 0.8, camEase: 'sin', cam: cam(L(35) - B('roarM'), [[SX - 44, 112, SZ - 70], [MOM[0], 400, MOM[2]]], [[SX - 48, 110, SZ - 76], [MOM[0], 520, MOM[2]]], 40, 38),
  actors: { mother: mother([{ t: 0, neck: 1.0, head: 0.6, jaw: 0.9, wing: 0.3 }], { pos: [MOM[0], -560, MOM[2]], path: { p: [MOM[0], -330, MOM[2]], from: 0, to: 1.4, e: 'out' } }) } });
// the ground shook; bigger than all of the dragons together
shot(L(35), { set: 'sky', aperture: 0, wide: true, shakeCam: 0.9, camEase: 'sin', cam: cam(L(36) - L(35), [[SX - 10, 12, SZ + 40], [SX - 160, 420, SZ - 1100]], [[SX - 6, 6, SZ + 50], [SX - 180, 520, SZ - 1200]], 58, 54),
  actors: { mother: mother([{ t: 0, neck: 1.0, head: 0.5, jaw: 0.5, wing: 0.6, flap: 0.1, flapRate: 1.2 }, { t: 3, wing: 1, flap: 0.2 }], { pos: [MOM[0], -330, MOM[2]], path: { p: [MOM[0], 0, MOM[2] + 200], from: 0, to: 4, e: 'io' } }),
    shard: SKYFLY({ ...OFF(L(35)), keys: [{ t: 0, neck: 0.6, wing: 1, flap: 0.4, flapRate: 4, legsUp: 1, glow: 1.2 }] }), ...riders([[0, 'shocked']], [[0, 'scared']]) } });

// ================= 22. SHARD KNEW THAT VOICE =================
shot(L(36), { set: 'sky', aperture: 0.001, focus: 'shard', camRel: 'shard', camRelRot: true, cam: cam(L(37) - L(36), [[9, 9, 15], [0, 7.2, 3.6]], [[8.2, 8.8, 13.8], [0, 7.4, 3.6]], 44, 40),
  actors: { shard: SKYFLY({ ...OFF(L(36)), keys: [{ t: 0, neck: 0.6, head: 0.1, wing: 1, flap: 0.4, flapRate: 4, legsUp: 1, glow: 1.3 }, { t: 0.6, neck: 1.0, head: 0.6, neckYaw: 0.4 }, { t: B('chirp2') - L(36) + 0.05, jaw: 0.6, headRoll: 0.4 }, { t: B('chirp2') - L(36) + 0.5, jaw: 0.1, headRoll: 0.2 }] }),
    ...riders([[0, 'shocked']], [[0, 'worried']]) } });

// ================= 23. THEIR MOTHER WAS COMING =================
shot(L(37), { set: 'sky', aperture: 0, wide: true, far: 6000, camEase: 'sin', cam: cam(DURATION - L(37), [[SX - 20, 60, SZ - 20], [MOM[0] + 20, 480, MOM[2] + 300]], [[SX - 10, 52, SZ - 6], [MOM[0] + 80, 520, MOM[2] + 800]], 58, 64),
  actors: { mother: mother([{ t: 0, neck: 0.6, head: 0.2, wing: 1, flap: 0.5, flapRate: 1.6 }], { pos: [MOM[0], -200, MOM[2] + 300], path: { p: [MOM[0] + 150, -40, MOM[2] + 1200], from: 0, to: DURATION - L(37) + 2, e: 'lin' } }),
    shard: SKYFLY({ ...OFF(L(37)), keys: [{ t: 0, neck: 1.0, head: 0.6, wing: 1, flap: 0.4, flapRate: 4, legsUp: 1, glow: 1.3 }] }), ...riders([[0, 'shocked']], [[0, 'shocked']]) } });

// ---------------- finish ----------------
S.forEach((s, i) => { s.to = i + 1 < S.length ? S[i + 1].from : DURATION + 1; for (const d of Object.values(s.actors)) { if (!d) continue; d.faces = d.faces || [[0, 'neutral']]; d.keys = d.keys || [{ t: 0 }]; d.pos = d.pos || [0, 0, 0]; } });
S.forEach(s => { for (const k of Object.keys(s.actors)) if (!s.actors[k]) delete s.actors[k]; });
export const SHOTS = S;
