// "The Lighthouse at the End of the World". Shots are tied to narration lines (LINES) and story beats (BEATS) from timeline.js.
// World (see util.js): the lighthouse stands at the origin on a rock (plateau y 6, door toward +z); the gallery is at y 66
// (radius 8.2) around the lantern room (floor y 66.3, radius 4.6); the dock runs along x 7 from z 18 to 44; the sunken ship's
// glow is at SUNK; the stairway set is at INT and the underwater set at UW (sets: 'sea' (default), 'int', 'uw').
// Bone angles [x, y, z]: x < 0 swings a limb forward; LeftArm z > 0 / RightArm z < 0 raise arms sideways; Head x < 0 lifts the chin.
// rotY: 0 faces +z. Times in keys/faces/cam are seconds from shot start. shot.S(S, t, lt) can change the world state per shot.
import { DURATION, LINES, BEATS, CAPTIONS } from './timeline.js';
import { TOWER, DOCK, MOOR, SUNK, INT, UW, SHIPC, STEP_H, STEP_A, groundY, waveH, ease, ramp, lerp, clamp01, bump, v3 } from './util.js';
export { DURATION, CAPTIONS, BEATS, LINES };

const L = i => LINES[i].from, E = i => LINES[i].to, B = k => BEATS[k];
const PI = Math.PI;
const yaw = (a, b) => Math.atan2(b[0] - a[0], b[2] - a[2]);
const GY = TOWER.top, RY = GY + 0.3;

// ---------------- poses ----------------
const idle = { Head: [0, 0, 0], LeftArm: [0, 0, 0.06], RightArm: [0, 0, -0.06] };
const MOOD = {
  idle: { faces: [[0, 'neutral']], keys: [{ t: 0, ...idle }], extra(t, p, i) { p.Head[1] += Math.sin(t * 0.8 + i) * 0.2; } },
  awe: { faces: [[0, 'starry']], keys: [{ t: 0, Head: [-0.35, 0, 0], LeftArm: [-0.15, 0, 0.25], RightArm: [-0.15, 0, -0.25] }], extra(t, p, i) { p.Head[1] += Math.sin(t * 0.6 + i) * 0.3; } },
  scared: { faces: [[0, 'scared']], keys: [{ t: 0, Head: [-0.2, 0, 0], LeftArm: [-1.2, 0, 0.5], RightArm: [-1.2, 0, -0.5], Torso: [-0.08, 0, 0] }], extra(t, p, i) { p.Head[1] += Math.sin(t * 2 + i) * 0.15; } },
};
const run = (rate = 13, amp = 1) => (t, p, i) => { const ph = t * rate + i, s = Math.sin(ph); p.LeftLeg[0] = -s * amp; p.RightLeg[0] = s * amp; p.LeftArm[0] += s * 1.0 * amp; p.RightArm[0] -= s * 1.0 * amp; p.y = Math.abs(Math.cos(ph)) * 0.3; p.Torso[0] = 0.18; };
const climbRun = (rate = 12) => (t, p) => { const ph = t * rate, s = Math.sin(ph); p.LeftLeg[0] = -0.5 - s * 0.7; p.RightLeg[0] = -0.5 + s * 0.7; p.Torso[0] = 0.3; p.y = Math.abs(Math.cos(ph)) * 0.25; };
const S_ = [];
const shot = (from, def) => S_.push({ from, ...def });
const cam = (dur, a, b, fa = 46, fb = fa, extra = {}) => [{ t: 0, pos: a[0], look: a[1], fov: fa, ...extra }, { t: dur, pos: b[0], look: b[1], fov: fb }];
const ground = (x, z, dy = 0) => [x, groundY(x, z) + dy, z];
const onGal = (a, r = 6.4) => [Math.cos(a) * r, GY + 0.3, Math.sin(a) * r];
const outward = a => Math.atan2(Math.cos(a), Math.sin(a));
const SIT = { LeftLeg: [-1.45, 0, 0.12], RightLeg: [-1.45, 0, -0.12], y: -1.55, Torso: [0, 0, 0] };
const rowing = rate => (t, p) => { const s = Math.sin(t * rate); p.LeftArm = [-1.2 - s * 0.5, 0, 0.35]; p.RightArm = [-1.2 - s * 0.5, 0, -0.35]; p.Torso[0] = -s * 0.25; p.Head[0] = s * 0.1; };
const swim = (rate = 7) => (t, p) => { const s = Math.sin(t * rate); p.LeftLeg[0] = s * 0.5; p.RightLeg[0] = -s * 0.5; p.LeftArm = [-2.6 + Math.sin(t * rate * 0.5) * 0.6, 0, 0.3 + Math.cos(t * rate * 0.5) * 0.4]; p.RightArm = [-2.6 - Math.sin(t * rate * 0.5) * 0.6, 0, -0.3 - Math.cos(t * rate * 0.5) * 0.4]; p.Head[0] = -0.5; };
const HOLD2 = { RightArm: [-1.3, 0, 0.3], LeftArm: [-1.3, 0, -0.3], Head: [0.35, 0, 0] };
const stairAt = k => { const a = k * STEP_A; return { a, x: INT.x + Math.cos(a) * 3.5, y: k * STEP_H + 0.15, z: INT.z + Math.sin(a) * 3.5 }; };
const hero = (d) => ({ faces: [[0, 'neutral']], ...d });

// ================= 1. HOOK: the light goes out =================
shot(0, { aperture: 0, wide: true, cam: cam(B('ago'), [[38, 3.5, 70], [0, 42, 0]], [[28, 8, 52], [0, 52, 0]], 50, 44), actors: {},
  S: (S, t) => { S.beamA = 0.4 + t * 0.9; } });
// ================= 2. THREE DAYS AGO =================
shot(L(2), { aperture: 0.0004, cam: cam(L(3) - L(2), [[11, 9, 58], [1, 26, 0]], [[9, 8, 50], [1, 28, 0]], 50, 46),
  actors: { hero: hero({ pos: [7, DOCK.y + 0.1, 44], rotY: PI, path: { p: [7, DOCK.y + 0.1, 30], from: 0, to: 3.6, e: 'lin' }, faces: [[0, 'curious']], walk: { speed: 0, until: 3.6, cadence: 7 }, keys: [{ t: 0, Head: [-0.25, 0, 0] }] }) } });
// ================= 3. THE KEY AND THE RULE =================
const OK = [-1.7, 0, 11.5], HK = [2.0, 0, 14];
shot(L(3), { aperture: 0.0006, focus: 'old', cam: cam(L(4) - L(3), [[-11.0, 9.8, 29.6], [0.15, 8.6, 12.75]], [[-9.8, 9.6, 28.0], [0.15, 8.7, 12.75]], 44, 42),
  actors: { old: { pos: OK, ground: true, rotY: yaw(OK, HK), faces: [[0, 'smug'], [B('paper') - L(3), 'calm']], prop: 'key', propUntil: B('key') - L(3) + 0.9, prop2: 'paper', prop2From: B('paper') - L(3) - 0.6,
      keys: [{ t: 0, RightArm: [-0.2, 0, -0.06], Head: [0.1, 0, 0] }, { t: B('key') - L(3) - 0.2, RightArm: [-1.35, 0, 0.1], Head: [0.15, 0, 0] }, { t: B('key') - L(3) + 0.9, RightArm: [-0.2, 0, -0.06] }, { t: B('paper') - L(3) - 0.4, LeftArm: [-1.3, 0, -0.1] }, { t: B('paper') - L(3) + 0.8, LeftArm: [-1.3, 0, -0.1] }] },
    hero: hero({ pos: HK, ground: true, rotY: yaw(HK, OK), faces: [[0, 'curious'], [B('key') - L(3) + 0.8, 'happy']], prop: 'key', propFrom: B('key') - L(3) + 0.9,
      keys: [{ t: 0, Head: [0.1, 0, 0] }, { t: B('key') - L(3) + 0.1, RightArm: [-1.3, 0, -0.1] }, { t: B('key') - L(3) + 1.2, RightArm: [-0.4, 0, -0.1] }] }) } });
// ================= 4. THE NOTE =================
shot(L(4), { aperture: 0.0012, focus: [1.5, 10.4, 16], cam: cam(L(5) - L(4), [[-0.8, 11.9, 12.8], [1.5, 10.4, 16]], [[-0.6, 11.7, 13.2], [1.5, 10.4, 16]], 44, 40),
  actors: { hero: hero({ pos: HK, ground: true, rotY: 0, faces: [[0, 'curious']], keys: [{ t: 0, RightArm: [-1.4, 0, 0.35], LeftArm: [-1.4, 0, -0.35], Head: [0.3, 0, 0] }] }) },
  S: (S, t, lt) => { S.note = { p: [1.5, 10.75 + Math.sin(lt * 2) * 0.03, 16], roll: Math.sin(lt * 1.3) * 0.04 }; } });
// ================= 5. HE ROWED AWAY =================
shot(L(5), { aperture: 0.0005, focus: 'old', cam: cam(L(6) - L(5), [[2.5, 14, 26], [18, 1, 60]], [[2.8, 13, 28], [24, 1, 74]], 44, 40),
  boats: { black: { pos: [12, 47], path: { p: [34, 96], from: 0.6, to: 6, e: 'in' }, ry: yaw([12, 0, 47], [34, 0, 96]), rowRate: 2.4 } },
  actors: { hero: hero({ pos: [6.2, DOCK.y + 0.1, 37], rotY: 0.35, faces: [[0, 'worried']], keys: [{ t: 0, Head: [-0.1, 0, 0] }] }),
    old: { boat: 'black', seat: [0, 0.55, -0.3], rotY: 0, faces: [[0, 'neutral']], keys: [{ t: 0, ...SIT }], extra: (t, p) => { Object.assign(p, { y: -1.55 }); p.LeftLeg = [-1.45, 0, 0.12]; p.RightLeg = [-1.45, 0, -0.12]; rowing(2.4)(t, p); } } } });
// ================= 6. A ROCK IN A GLOWING OCEAN =================
shot(L(6), { aperture: 0, wide: true, camEase: 'sin', cam: cam(L(7) - L(6), [[95, 70, 120], [0, 22, 0]], [[60, 52, 118], [0, 26, 0]], 44, 42), actors: {} });
// ================= 7. THE WATER LIT UP; SCHOOLS OF SILVER FISH =================
shot(L(7), { aperture: 0, cam: cam(B('fish') - L(7), [[42, 9, 62], [30, -2, 34]], [[38, 7, 56], [28, -2, 30]], 48, 46), actors: {},
  S: (S, t, lt) => { S.glow = ramp(lt, 0.2, 2.2); S.fishK = ramp(lt, 1.0, 2.6); } });
shot(B('fish'), { aperture: 0, sway: 2, cam: cam(L(8) - B('fish'), [[-30, 5.5, 44], [-44, -2.5, 24]], [[-16, 5.0, 48], [-30, -2.5, 26]], 50, 50), actors: {} });
// ================= 8. JELLYFISH, PINK AND GOLD =================
const J0 = [40 * Math.cos(0.3), 40 * Math.sin(0.3)];
shot(L(8), { aperture: 0, cam: cam(L(9) - L(8), [[J0[0] + 14, 3.2, J0[1] + 13], [J0[0], -2.2, J0[1]]], [[J0[0] + 9, 2.4, J0[1] + 10], [J0[0] - 1, -2.4, J0[1] - 1]], 46, 44), actors: {} });
// ================= 9. THE GREAT LAMP SPUN ITS GOLDEN BEAM =================
const GA = 0.9;
shot(L(9), { aperture: 0.0004, cam: cam(L(10) - L(9), [[15, 63, 17], [0, 71, 0]], [[11, 67, 18], [0, 71, 0]], 50, 48), focus: [0, 70, 0],
  actors: { hero: hero({ pos: onGal(GA), rotY: outward(GA) + 0.9, faces: [[0, 'happy']], keys: [{ t: 0, Head: [-0.4, 0.5, 0] }] }) } });
// ================= 10. THE MOST BEAUTIFUL PLACE =================
shot(L(10), { aperture: 0.0004, cam: cam(L(11) - L(10), [[Math.cos(GA + 0.3) * 22, 73, Math.sin(GA + 0.3) * 22], [Math.cos(GA) * 7, 68.5, Math.sin(GA) * 7]], [[Math.cos(GA + 0.4) * 30, 78, Math.sin(GA + 0.4) * 30], [Math.cos(GA) * 7, 66, Math.sin(GA) * 7]], 44, 46),
  actors: { hero: hero({ pos: onGal(GA, 7.0), rotY: outward(GA), faces: [[0, 'happy']], keys: [{ t: 0, LeftArm: [-1.1, 0, 0.2], RightArm: [-1.1, 0, -0.2], Head: [0.1, 0, 0] }] }) } });
// ================= 11. THE THIRD NIGHT: THE STORM =================
shot(L(11), { aperture: 0, wide: true, cam: cam(L(12) - L(11), [[80, 12, 130], [0, 40, 0]], [[70, 16, 118], [0, 44, 0]], 46, 44), actors: {} });
// ================= 12. PURPLE SKY, WAVES HIGHER THAN THE ROCKS =================
shot(L(12), { aperture: 0, cam: cam(L(13) - L(12), [[30, 9, 38], [10, 6, 12]], [[32, 10, 34], [8, 9, 10]], 54, 52), actors: {} });
// ================= 13. LIGHTNING; THE LAMP SHATTERED =================
shot(L(13), { aperture: 0, wide: true, cam: cam(B('shatter') - L(13), [[46, 22, 58], [0, 52, 0]], [[40, 26, 52], [0, 58, 0]], 52, 48), actors: {} });
shot(B('shatter') - 0.15, { aperture: 0, cam: cam(L(14) - B('shatter') + 0.15, [[17, 74, 15], [0, 70, 0]], [[21, 76, 19], [0, 70, 0]], 46, 50), actors: {} });
// ================= 14. THE LIGHT WENT OUT =================
shot(L(14), { aperture: 0, wide: true, cam: cam(L(15) - L(14), [[48, 30, 70], [0, 44, 0]], [[52, 30, 76], [0, 44, 0]], 48, 48), actors: {} });
// ================= 15. THE OCEAN WENT BLACK; EVERY FISH, GONE =================
shot(L(15), { aperture: 0, cam: cam(L(16) - L(15), [[-30, 5.5, 44], [-44, -2.5, 24]], [[-26, 7, 46], [-40, -2.5, 24]], 50, 50), actors: {} });
// ================= 16. SHADOWS ROSE OUT OF THE WATER =================
shot(L(16), { aperture: 0, cam: cam(B('hundreds') - L(16), [[30, 3.5, 105], [12, 6, 60]], [[28, 5, 96], [10, 7, 55]], 52, 50), actors: {} });
shot(B('hundreds'), { aperture: 0, wide: true, camEase: 'out', cam: cam(L(17) - B('hundreds'), [[60, 40, 160], [0, 2, 20]], [[80, 90, 210], [0, 0, 0]], 50, 56), actors: {} });
// ================= 17. THEY ALL TURNED TOWARD THE LIGHTHOUSE =================
shot(L(17), { aperture: 0, cam: cam(L(18) - L(17), [[-58, 7, 98], [0, 26, 0]], [[-52, 8, 90], [0, 30, 0]], 44, 42), actors: {} });
// ================= 18. THREE HUNDRED STEPS UP =================
shot(L(18), { set: 'int', aperture: 0, camF: (lt) => ({ pos: [INT.x + 0.05, 1.2, INT.z + 0.05], look: [INT.x + Math.cos(lt * 0.25) * 2, 120, INT.z + Math.sin(lt * 0.25) * 2], fov: 64 - lt * 2 }), actors: {} });
// ================= 19. I GRABBED MY LANTERN AND RAN =================
shot(L(19), { set: 'int', aperture: 0.0006, camF: (lt) => { const s = stairAt(lerp(-2, 6, clamp01((lt - (B('ran') - L(19))) / (E(19) - B('ran') + 0.6)))); const c = stairAt(9); return { pos: [INT.x + Math.cos(c.a) * 5.6, c.y + 4.2, INT.z + Math.sin(c.a) * 5.6], look: [s.x, s.y + 2.4, s.z], fov: 50 }; },
  actors: { hero: hero({ stair: { from: -2, to: 6, t0: B('ran') - L(19), t1: E(19) - L(19) + 0.6 }, rotY: 0, faces: [[0, 'determined']], prop2: 'lantern', prop2From: 0.35,
    keys: [{ t: 0, LeftArm: [-2.4, 0, 0.1] }, { t: 0.5, LeftArm: [-1.0, 0, 0.1] }], extra: (t, p) => { if (t > B('ran') - L(19)) run(13, 0.9)(t, p, 0); } }) } });
// ================= 20. SHADOWS CLIMBING THE OUTSIDE WALLS =================
shot(L(20), { aperture: 0, cam: cam(B('faster') - L(20), [[22, 14, 22], [0, 30, 0]], [[20, 20, 22], [0, 38, 0]], 54, 52), actors: {},
  S: (S, t, lt) => { S.climbK = 1; S.climbT = lt + 2; } });
const stairCam = (k, dx = 2.4, dy = 2.6, ahead = 6) => { const s = stairAt(k), a = stairAt(k + ahead); const r = 1.1; return { pos: [INT.x + Math.cos(a.a + 0.3) * 5.4, a.y + dy, INT.z + Math.sin(a.a + 0.3) * 5.4], look: [s.x, s.y + 3.2, s.z] }; };
shot(B('faster'), { set: 'int', aperture: 0.0005, aperture: 0, camF: (lt) => { const k = 60 + lt * 9, c = stairCam(k, 0, 3.2, 10); return { ...c, fov: 52 }; },
  actors: { hero: hero({ stair: { from: 60, to: 60 + 9 * (L(21) - B('faster')), t0: 0, t1: L(21) - B('faster') }, faces: [[0, 'scared']], prop2: 'lantern', keys: [{ t: 0, LeftArm: [-1.0, 0, 0.1] }], extra: run(13, 0.9) }) },
  S: (S, t, lt) => { S.winShadow = (step, i) => step >= 60 && step < 130 ? ramp(lt, (step - 64) / 12, (step - 64) / 12 + 0.4) : 0; } });
// ================= 21. STEP ONE HUNDRED: FINGERS TAPPING ON THE GLASS =================
shot(L(21), { set: 'int', aperture: 0.0006, aperture: 0, camF: (lt) => { const wa = 103 * STEP_A + 0.6, ca = wa + 0.8 + lt * 0.03, r = 2.2; return { pos: [INT.x + Math.cos(ca) * r, ca / STEP_A * STEP_H + 1.2, INT.z + Math.sin(ca) * r], look: [INT.x + Math.cos(wa) * 6.2, 103 * STEP_H + 3.0, INT.z + Math.sin(wa) * 6.2], fov: 48 }; },
  actors: { hero: hero({ stair: { from: 93, to: 104, t0: 0, t1: L(22) - L(21) }, faces: [[0, 'scared']], prop2: 'lantern', keys: [{ t: 0, LeftArm: [-1.0, 0, 0.1], Head: [0, -0.6, 0] }], extra: run(11, 0.8) }) },
  S: (S, t, lt) => { S.winShadow = (step) => (step >= 80 && step < 130 ? 1 : 0); } });
// ================= 22. STEP TWO HUNDRED: A WINDOW CRACKED =================
shot(L(22), { set: 'int', aperture: 0, camF: (lt) => { const wa = 198 * STEP_A + 0.6, ca = wa + 0.95 + lt * 0.04, r = 2.0 - lt * 0.1; return { pos: [INT.x + Math.cos(ca) * r, ca / STEP_A * STEP_H + 3.0, INT.z + Math.sin(ca) * r], look: [INT.x + Math.cos(wa) * 6.2, 198 * STEP_H + 2.6, INT.z + Math.sin(wa) * 6.2], fov: 50 }; },
  actors: { hero: hero({ stair: { from: 192, to: 202, t0: 0, t1: L(23) - L(22) }, faces: [[0, 'scared'], [B('crack') - L(22), 'shocked']], prop2: 'lantern', keys: [{ t: 0, LeftArm: [-1.0, 0, 0.1] }, { t: B('crack') - L(22) + 0.1, RightArm: [-1.6, 0, -0.6], Head: [0, 0.6, 0] }], extra: (t, p) => { run(11, 0.8)(t, p, 0); if (t > B('wind') - L(22)) { p.Torso[0] -= 0.25; p.Torso[2] = Math.sin(t * 17) * 0.04; } } }) },
  S: (S, t, lt) => { S.winShadow = (step) => (step >= 170 && step < 230 ? 1 : 0); S.winBreak = { i: 10, t0: B('crack') }; } });
// ================= 23. THE TOP: HATCH SLAMMED, THE SPARE LAMP =================
const HX = -1.6, HZ = 2.2;
shot(L(23), { aperture: 0, exposure: 1.3, hemi: 1.6, cam: cam(B('pulled') - 0.6 - L(23), [[2.9, RY + 7.2, 3.0], [-1.4, RY + 0.5, 1.2]], [[2.9, RY + 7.0, 2.8], [-1.2, RY + 1.0, 1.0]], 75, 72),
  actors: { hero: hero({ pos: [HX, RY - 4.6, HZ - 0.9], path: { p: [HX + 0.2, RY + 0.05, HZ - 0.9], from: 0, to: B('slam') - L(23) - 0.1, e: 'out' }, rotY: -2.4, faces: [[0, 'determined']], prop2: 'lantern',
    keys: [{ t: 0, LeftArm: [-1.0, 0, 0.1] }, { t: B('slam') - L(23), RightArm: [-1.0, 0, -0.2], Torso: [0.4, 0, 0] }, { t: B('slam') - L(23) + 0.4, RightArm: [-0.4, 0, -0.1], Torso: [0, 0, 0] }, { t: B('pulled') - L(23), RightArm: [-1.3, 0, 0.2], Torso: [0.3, 0, 0] }],
    rotYF: lt => lt < B('slam') - L(23) + 0.4 ? -2.4 : lerp(-2.4, -0.6 - PI, ramp(lt, B('slam') - L(23) + 0.4, B('pulled') - L(23))) }) },
  S: (S, t, lt) => { S.hatchOpen = t < B('slam') ? 1 : 1 - ease.in(ramp(t, B('slam'), B('slam') + 0.2)); S.boxOpen = ramp(t, B('pulled') - 0.5, B('pulled')); S.spareLampPos = [0, lerp(0.2, 1.4, ease.out(ramp(t, B('pulled'), B('pulled') + 1.2))), 0]; S.needleK = 1; } });
shot(B('pulled') - 0.6, { aperture: 0, exposure: 1.3, hemi: 1.6, cam: cam(L(24) - B('pulled') + 0.6, [[-0.9, RY + 6.0, -3.6], [2.4, RY + 1.2, -0.6]], [[-0.7, RY + 5.6, -3.4], [2.4, RY + 1.8, -0.8]], 72, 66),
  actors: { hero: hero({ pos: [2.6, RY + 0.05, 1.4], rotY: -3.03, faces: [[0, 'determined'], [0.9, 'happy']], prop2: 'lantern', keys: [{ t: 0, LeftArm: [-0.6, 0, 0.1], RightArm: [-1.3, 0, 0.2], Torso: [0.3, 0, 0] }, { t: 1.0, RightArm: [-1.0, 0, 0.1], Torso: [0, 0, 0] }] }) },
  S: (S, t, lt) => { S.boxOpen = ramp(t, B('pulled') - 0.5, B('pulled')); S.spareLampPos = [0, lerp(0.2, 1.4, ease.out(ramp(t, B('pulled'), B('pulled') + 1.2))), 0]; S.needleK = 1; } });
// ================= 24. PERFECT. BRAND NEW. THE FUEL TANK WAS EMPTY =================
shot(L(24), { aperture: 0.002, focus: [2.4 - Math.sin(0.6) * 0.5, RY + 2.0, -1.2 + Math.cos(0.6) * 0.5], exposure: 1.35, hemi: 1.6,
  cam: cam(L(25) - L(24), [[2.4 + Math.sin(-0.6) * 3.2, RY + 2.6, -1.2 + Math.cos(-0.6) * 3.2], [2.4, RY + 2.0, -1.2]], [[2.4 + Math.sin(-0.6) * 1.9, RY + 2.15, -1.2 + Math.cos(-0.6) * 1.9], [2.4, RY + 1.95, -1.2]], 44, 40),
  actors: {}, S: (S) => { S.boxOpen = 1; S.spareLampPos = [0, 1.4, 0]; } });
// ================= 25. ONE OTHER LIGHT SOURCE =================
const LA = Math.atan2(SUNK.z, SUNK.x);
shot(L(25), { aperture: 0.0008, focus: 'hero', cam: cam(L(26) - L(25), [[Math.cos(LA + 0.12) * 13, GY + 5.2, Math.sin(LA + 0.12) * 13], [Math.cos(LA) * 7, GY + 4.4, Math.sin(LA) * 7]], [[Math.cos(LA + 0.1) * 11.5, GY + 5.0, Math.sin(LA + 0.1) * 11.5], [Math.cos(LA) * 7, GY + 4.6, Math.sin(LA) * 7]], 40, 36),
  actors: { hero: hero({ pos: onGal(LA, 7.0), rotY: outward(LA), faces: [[0, 'determined']], keys: [{ t: 0, Head: [0.15, 0, 0], RightArm: [-0.3, 0, -0.1] }] }) },
  S: (S) => { S.boxOpen = 1; S.spareLampPos = [0, 1.4, 0]; } });
// ================= 26. A SUNKEN SHIP; A GLOWING SEA CRYSTAL =================
shot(L(26), { aperture: 0, cam: cam(B('glowC') - L(26), [[SUNK.x - 20, 42, SUNK.z - 34], [SUNK.x, -2, SUNK.z]], [[SUNK.x - 12, 30, SUNK.z - 22], [SUNK.x, -2, SUNK.z]], 46, 44), actors: {} });
shot(B('glowC'), { set: 'uw', aperture: 0.0006, focus: [UW.x, UW.floor + 4, UW.z], cam: cam(L(27) - B('glowC'), [[UW.x + 14, UW.floor + 14, UW.z + 20], [UW.x, UW.floor + 4, UW.z]], [[UW.x + 9, UW.floor + 10, UW.z + 14], [UW.x, UW.floor + 4, UW.z]], 50, 46), actors: {},
  S: (S, t) => { S.holdLight = 300; S.bigCrystal = { p: holdP(), light: 200, glow: 4 }; } });
// ================= 27. INTO THE ROWBOAT, INTO THE STORM =================
const BOATP = (lt0, lt1, a, b) => ({ pos: a, path: { p: b, from: lt0, to: lt1, e: 'lin' }, ry: yaw([a[0], 0, a[1]], [b[0], 0, b[1]]), rowRate: 4.5 });
shot(L(27), { aperture: 0.0005, focus: 'hero', boatCam: true, cam: cam(L(28) - L(27), [[27, 10, 33], [9, 3, 37.5]], [[28, 11, 40], [15, 2, 46]], 52, 48),
  boats: { row: BOATP(0.9, 6, [12.5, 38], [20, 52]) },
  actors: { hero: hero({ pos: [8.4, DOCK.y + 0.1, 38], rotY: PI / 2, path: { p: [12.5, 0.6, 38], from: 0.05, to: 0.75, arc: 2.2 }, faces: [[0, 'determined']], keys: [{ t: 0, LeftArm: [-2.6, 0, 0.3], RightArm: [-2.6, 0, -0.3], LeftLeg: [-0.6, 0, 0], RightLeg: [0.4, 0, 0] }, { t: 0.7, LeftArm: [0, 0, 0.1], RightArm: [0, 0, -0.1] }],
      ...{} }), }, after: undefined });
// the hero seated and rowing (switch to the boat after the jump)
S_[S_.length - 1].actors.hero = { boat: 'row', seat: [0, 0.55, -0.3], rotY: PI, faces: [[0, 'determined']], keys: [{ t: 0, ...SIT }], extra: (t, p) => { Object.assign(p, { y: -1.55 }); p.LeftLeg = [-1.45, 0, 0.12]; p.RightLeg = [-1.45, 0, -0.12]; rowing(4.5)(t, p); } };
const ROWER = (faces = [[0, 'determined']], rate = 4.5, extra) => ({ boat: 'row', seat: [0, 0.55, -0.3], rotY: PI, faces, keys: [{ t: 0, ...SIT }], extra: extra || ((t, p) => { p.y = -1.55; p.LeftLeg = [-1.45, 0, 0.12]; p.RightLeg = [-1.45, 0, -0.12]; rowing(rate)(t, p); }) });
S_[S_.length - 1].actors.hero = ROWER();
// ================= 28. THE SHADOWS FOLLOWED; THEY JUST WATCHED =================
const RW0 = [20, 52], RW1 = [SUNK.x - 4, SUNK.z - 6];
shot(L(28), { aperture: 0, wide: true, boatCam: true, cam: cam(L(29) - L(28), [[RW0[0] - 26, 26, RW0[1] - 30], [RW0[0] + 6, 0, RW0[1] + 8]], [[RW1[0] - 30, 30, RW1[1] - 36], [RW1[0], 0, RW1[1]]], 48, 46),
  boats: { row: BOATP(0, L(29) - L(28), RW0, RW1) }, actors: { hero: ROWER() },
  S: (S, t, lt, c) => { const k = lt / (L(29) - L(28)); S.follow = { x: lerp(RW0[0], RW1[0], k), z: lerp(RW0[1], RW1[1], k) }; } });
// ================= 29. A DEEP BREATH, AND I DOVE =================
const DIVE = [RW1[0] + 3.5, RW1[1] + 2];
shot(L(29), { aperture: 0.0006, boatCam: true, cam: cam(L(30) - L(29), [[RW1[0] - 9, 5.5, RW1[1] + 4], [RW1[0], 3, RW1[1]]], [[RW1[0] - 10, 6, RW1[1] + 5], [RW1[0] + 2, 2, RW1[1] + 1]], 50, 50),
  boats: { row: { pos: RW1, ry: -2.48, oarsIn: true } },
  actors: { hero: hero({ pos: [RW1[0], 0.9, RW1[1]], rotY: yaw([RW1[0], 0, RW1[1]], [DIVE[0], 0, DIVE[1]]), path: { p: [DIVE[0], -3, DIVE[1]], from: B('dove') - L(29) - 0.15, to: B('dove') - L(29) + 0.55, arc: 3, ground: false }, faces: [[0, 'determined'], [0.6, 'calm']],
    keys: [{ t: 0, Head: [-0.1, 0, 0] }, { t: 0.8, Torso: [-0.12, 0, 0], Head: [-0.3, 0, 0], LeftArm: [-0.3, 0, 0.5], RightArm: [-0.3, 0, -0.5] }, { t: B('dove') - L(29) - 0.15, Torso: [0.2, 0, 0], LeftArm: [-2.9, 0, 0.1], RightArm: [-2.9, 0, -0.1], rotX: 0 }, { t: B('dove') - L(29) + 0.5, LeftArm: [-3.0, 0, 0.05], RightArm: [-3.0, 0, -0.05], rotX: 1.3 }] }) },
  S: (S) => { S.splashes = [{ t0: B('dove') + 0.45, x: DIVE[0], z: DIVE[1], n: 60, p: 1.2 }]; } });
// ================= 30. THE WRECK, COVERED IN CORAL; THE CRYSTAL LIKE A TINY SUN =================
const holdP = () => { const p = v3(0, 0.3, 2), a = v3(0, 0, 0); const e = new (v3(0, 0, 0).constructor)(); return wreckLocal([0, -0.6, 2]); };
function wreckLocal(l) { // the wreck group: position (0, floor+3, 0) rotation (0, 0.5, 1.15) in the UW set ('YXZ' not needed: default XYZ)
  const [x, y, z] = l, rz = 1.15, ry = 0.5; let X = x * Math.cos(rz) - y * Math.sin(rz), Y = x * Math.sin(rz) + y * Math.cos(rz), Z = z;
  const X2 = X * Math.cos(ry) + Z * Math.sin(ry), Z2 = -X * Math.sin(ry) + Z * Math.cos(ry); return v3(UW.x + X2, UW.floor + 3 + Y, UW.z + Z2); }
const HOLDW = () => wreckLocal([0, -0.6, 2]);
const DK = v3(-0.80, 0.41, 0.44), DP = v3(0.48, 0, 0.88); // the wreck's open deck side, and a sideways direction
const wcam = (c, d, side, up) => [c.x + DK.x * d + DP.x * side, c.y + DK.y * d + up, c.z + DK.z * d + DP.z * side];
const SWIM0 = [UW.x - 14, UW.floor + 26, UW.z + 18];
shot(L(30), { set: 'uw', aperture: 0, cam: cam(B('inside') - L(30), [[UW.x - 22, UW.floor + 30, UW.z + 32], [UW.x - 6, UW.floor + 12, UW.z + 6]], [[UW.x - 20, UW.floor + 22, UW.z + 30], [UW.x - 3, UW.floor + 6, UW.z + 3]], 54, 52),
  actors: { hero: hero({ pos: SWIM0, path: { p: [UW.x - 6, UW.floor + 12, UW.z + 8], from: 0, to: B('inside') - L(30) + 1, e: 'out' }, rotY: yaw(SWIM0, [UW.x, 0, UW.z]), faces: [[0, 'determined']], keys: [{ t: 0, rotX: 1.1 }], extra: swim(5) }) },
  S: (S) => { S.holdLight = 260; S.bigCrystal = { p: HOLDW(), light: 160, glow: 4 }; S.bubbles = null; } });
shot(B('inside'), { set: 'uw', aperture: 0.0012, focus: 'hero', camF: (lt) => { const h = HOLDW(); return { pos: [h.x + 3 - lt * 0.2, h.y + 9 - lt * 0.3, h.z + 20 - lt * 0.6], look: [h.x - 1.5, h.y + 1.2, h.z + 2], fov: 42 }; },
  actors: { hero: hero({ posF: (lt) => { const h = HOLDW(); return [h.x - 2.8 + Math.sin(lt) * 0.2, h.y + 1.2 + Math.sin(lt * 1.3) * 0.2, h.z + 3.2]; }, rotY: yaw([0, 0, 3.2], [2.8, 0, 0]), faces: [[0, 'starry']], keys: [{ t: 0, rotX: 0.6, Head: [-0.3, 0, 0], LeftArm: [-1.6, 0, 0.4], RightArm: [-1.6, 0, -0.4], LeftLeg: [0.3, 0, 0], RightLeg: [-0.2, 0, 0] }], extra: (t, p) => { p.LeftLeg[0] += Math.sin(t * 4) * 0.3; p.RightLeg[0] -= Math.sin(t * 4) * 0.3; } }) },
  S: (S) => { S.holdLight = 420; S.bigCrystal = { p: HOLDW(), light: 260, glow: 5 }; } });
// ================= 31. I GRABBED IT. A GIANT EEL BURST OUT OF THE CABIN =================
// the eel's spine: from deep inside the cabin out through the door, toward the hero; jaws snapping
function eelSpine(head, lunge, wig = 1) { return (u, t) => { const c = wreckLocal([0, 2, -7]); const dir = head.clone().sub(c); const len = dir.length(); dir.normalize(); const side = v3(-dir.z, 0, dir.x).normalize();
  const tail = c.clone().addScaledVector(dir, -18 * (1 - lunge)); const p = tail.clone().lerp(head, u); const w = Math.sin(u * 9 - t * 9) * 1.6 * wig * Math.sin(u * PI) ; p.addScaledVector(side, w); p.y += Math.sin(u * 6 - t * 6) * 0.6 * wig; return p; }; }
const snap = (t) => Math.max(0, Math.sin(t * 9)) * 1.0;
shot(L(31), { set: 'uw', aperture: 0.001, focus: 'hero', camF: (lt) => { const h = HOLDW(); return { pos: [h.x - 9, h.y + 7, h.z + 18], look: [h.x - 1.5, h.y + 1, h.z + 2], fov: 46 }; },
  actors: { hero: hero({ posF: (lt) => { const h = HOLDW(); const k = ramp(lt, 0.0, 0.5); return [h.x - 2.8 + k * 1.3, h.y + 1.2 - k * 0.6, h.z + 3.2 - k * 1.3]; }, rotY: yaw([0, 0, 3.2], [2.8, 0, 0]), faces: [[0, 'determined'], [0.6, 'happy'], [B('eel') - L(31), 'shocked']], prop: 'crystal', propFrom: 0.45,
      keys: [{ t: 0, rotX: 0.6, RightArm: [-1.6, 0, -0.4] }, { t: 0.45, rotX: 0.8, RightArm: [-2.0, 0, -0.2] }, { t: 1.0, RightArm: [-0.8, 0, -0.3], rotX: 0.4 }] }) },
  S: (S, t, lt) => { S.holdLight = t < B('grabC') + 0.45 ? 420 : 80; S.bigCrystal = t < B('grabC') + 0.45 ? { p: HOLDW(), light: 260, glow: 5 } : null; S.cabinOpen = 0; } });
const HERO_E = () => { const h = HOLDW(); return v3(h.x - 1.5, h.y + 0.6, h.z + 1.9); };
shot(B('eel'), { set: 'uw', aperture: 0, shakeAmp: 1.4, camF: (lt) => { const h = HOLDW(), c = wreckLocal([0, 2, -7]), m = h.clone().lerp(c, 0.35); return { pos: [h.x - 17.5 - lt * 0.5, h.y + 6, h.z + 4.5 + lt * 0.8], look: [h.x - 1, h.y + 2, h.z + 1.5], fov: 58 }; },
  actors: { hero: hero({ posF: (lt) => { const h = HERO_E(); const k = ease.out(ramp(lt, 0.2, 1.6)); return [h.x + k * 3, h.y + k * 2, h.z + k * 6]; }, rotYF: lt => lt < 0.6 ? 2.6 : 0.4, faces: [[0, 'shocked']], prop: 'crystal',
    keys: [{ t: 0, rotX: 0.2, LeftArm: [-1.5, 0, 0.7], RightArm: [-1.2, 0, -0.7] }, { t: 0.7, rotX: 1.2 }], extra: (t, p) => { if (t > 0.7) swim(8)(t, p, 0); } }) },
  S: (S, t, lt) => { S.cabinOpen = ease.out(ramp(lt, 0, 0.3)); const head = HERO_E().add(v3(lerp(-6, 1, ease.out(ramp(lt, 0, 0.9))), lerp(-4, 0.5, ease.out(ramp(lt, 0, 0.9))), lerp(-8, 2, ease.out(ramp(lt, 0, 0.9)))));
    S.eel = { spine: eelSpine(head, ease.out(ramp(lt, 0, 0.9))), jaw: tt => 0.3 + snap(tt) }; S.bubbles = { p: wreckLocal([0, 2, -4]), k: ramp(lt, 0, 0.5) * (1 - ramp(lt, 2, 3)), spread: 6, h: 18 }; } });
// ================= 32. SWAM FOR MY LIFE, KICKED ITS NOSE, SHOT UP TO THE SURFACE =================
const CH0 = () => HOLDW().add(v3(4, 6, 12));
shot(L(32), { set: 'uw', aperture: 0, camF: (lt) => { const c = CH0(); return { pos: [c.x + 10 + lt * 1.5, c.y + 3 + lt * 2.2, c.z + 14 + lt * 2.5], look: [c.x + lt * 1.5, c.y + lt * 2.2, c.z + lt * 2.5], fov: 54 }; },
  actors: { hero: hero({ posF: (lt) => { const c = CH0(); return [c.x + lt * 2.2, c.y + lt * 2.6, c.z + lt * 3.0]; }, rotY: 0.6, faces: [[0, 'scared']], prop: 'crystal', keys: [{ t: 0, rotX: 1.0 }], extra: swim(10) }) },
  S: (S, t, lt) => { const c = CH0(); const head = v3(c.x + lt * 2.2 - 1.5, c.y + lt * 2.6 - 2.5, c.z + lt * 3.0 - 4.5 + Math.max(0, 1 - lt) * -3); S.eel = { spine: (u, tt) => { const tail = wreckLocal([0, 2, -7]); const p = tail.clone().lerp(head, u); p.x += Math.sin(u * 9 - tt * 10) * 1.8 * Math.sin(u * PI); p.y += Math.sin(u * 5 - tt * 8) * 0.8 * Math.sin(u * PI); return p; }, jaw: tt => 0.3 + snap(tt) }; } });
const KP = () => CH0().add(v3((B('kick') - L(32)) * 2.2, (B('kick') - L(32)) * 2.6, (B('kick') - L(32)) * 3.0));
shot(B('kick'), { set: 'uw', aperture: 0, shakeAmp: 1, camF: (lt, t, { actors }) => { const p = actors.hero.root.position; return { pos: [p.x + 14, p.y - 1.5, p.z - 2], look: [p.x, p.y - 2.6, p.z - 1.2], fov: 58 }; },
  actors: { hero: hero({ posF: (lt) => { const k = KP(); const u = ease.out(ramp(lt, 0.15, 0.9)); return [k.x, k.y + u * 4, k.z + u * 2]; }, rotY: 0.2, faces: [[0, 'fierce']], prop: 'crystal',
    keys: [{ t: 0, rotX: 0.4, LeftLeg: [0.6, 0, 0], RightLeg: [0.3, 0, 0] }, { t: 0.15, RightLeg: [1.4, 0, 0], LeftLeg: [0.2, 0, 0], rotX: 0.6 }, { t: 0.5, RightLeg: [-0.2, 0, 0], rotX: 1.3 }], extra: (t, p) => { if (t > 0.6) swim(10)(t, p, 0); } }) },
  S: (S, t, lt) => { const k = KP(); const recoil = ease.out(ramp(lt, 0.15, 0.6)); const head = v3(k.x - 0.2, k.y - 3.2 - recoil * 4, k.z - 3.5 - recoil * 3); S.eel = { spine: (u, tt) => { const tail = wreckLocal([0, 2, -7]); const p = tail.clone().lerp(head, u); p.x += Math.sin(u * 8 - tt * 9) * 1.5 * Math.sin(u * PI); return p; }, jaw: tt => lt < 0.15 ? 0.9 : 0.1 + recoil * 0.2 };
    S.bubbles = { p: head.clone(), k: bump(lt, 0.1, 0.8) * 0.5, spread: 2, h: 5 }; } });
shot(B('shot'), { set: 'uw', aperture: 0, camF: (lt) => ({ pos: [UW.x + 30, UW.floor + 14, UW.z + 26], look: [UW.x + 30, -2, UW.z + 30], fov: 62 }),
  actors: { hero: hero({ pos: [UW.x + 30, UW.floor + 20, UW.z + 30], path: { p: [UW.x + 30, -2, UW.z + 30], from: 0, to: B('surface') - B('shot'), e: 'in', ground: false }, rotY: 0, faces: [[0, 'determined']], prop: 'crystal', keys: [{ t: 0, rotX: 1.6, LeftArm: [-3.0, 0, 0.1], RightArm: [-3.0, 0, -0.1] }], extra: (t, p) => { p.LeftLeg[0] = Math.sin(t * 12) * 0.5; p.RightLeg[0] = -Math.sin(t * 12) * 0.5; } }) },
  S: (S, t, lt) => { S.bubbles = { p: v3(UW.x + 30, UW.floor + 18 + lt * 18, UW.z + 30), k: 0.8, spread: 2.5, h: 10 }; } });
const SURF = [DIVE[0] + 2, DIVE[1] + 3];
shot(B('surface'), { aperture: 0.0008, focus: 'hero', boatCam: true, cam: cam(L(33) - B('surface'), [[SURF[0] + 10, 3, SURF[1] + 8.5], [SURF[0], 2.4, SURF[1]]], [[SURF[0] + 9, 3.4, SURF[1] + 7.6], [SURF[0], 2.8, SURF[1]]], 46, 44),
  boats: { row: { pos: RW1, ry: -2.48, oarsIn: true } },
  actors: { hero: hero({ posF: (lt, t) => [SURF[0], waveH(SURF[0], SURF[1], B('surface') + lt, 2.3) - 4.2 + ease.out(ramp(lt, 0, 0.5)) * 1.2, SURF[1]], rotY: 0.7, faces: [[0, 'shocked'], [0.6, 'determined']], prop: 'crystal',
    keys: [{ t: 0, RightArm: [-3.0, 0, -0.2], LeftArm: [-1.2, 0, 0.6], Head: [-0.3, 0, 0] }], extra: (t, p) => { p.Torso[0] += Math.sin(t * 8) * 0.06; } }) },
  S: (S) => { S.splashes = [{ t0: B('surface') - 0.05, x: SURF[0], z: SURF[1], n: 50, p: 0.9 }]; } });
// ================= 33. A SHADOW WAS SITTING IN THE BOAT =================
const BRY = -2.48;          // after the dive the boat has turned: its stern points at the black ship
const boatAt = (x, y, z) => { const c = Math.cos(BRY), s = Math.sin(BRY); return [RW1[0] + x * c + z * s, y, RW1[1] - x * s + z * c]; };
const BOATSH = (S, t, point = 0, head = 0) => { const p = boatAt(0, 0, 2.0); S.boatShadow = { pos: v3(p[0], waveH(p[0], p[2], t, S.swell) - 0.6, p[2]), ry: BRY + PI, point, head }; };
shot(L(33), { aperture: 0.0006, focus: 'hero', boatCam: true, cam: cam(L(34) - L(33), [[...boatAt(7, 7, -10)], [...boatAt(0, 2.8, 1.0)]], [[...boatAt(6.2, 6.4, -9)], [...boatAt(0, 3.4, 1.4)]], 50, 48),
  boats: { row: { pos: RW1, ry: BRY, oarsIn: true } },
  actors: { hero: hero({ boat: 'row', seat: [1.6, -0.6, -1.0], rotY: PI * 0, faces: [[0, 'determined'], [B('sitting') - L(33), 'shocked']], prop: 'crystal', path: undefined,
    keys: [{ t: 0, y: -2.2, RightArm: [-2.6, 0, -0.3], LeftArm: [-2.6, 0, 0.3], Torso: [0.6, 0, 0] }, { t: 1.0, y: -0.8, Torso: [0.2, 0, 0], RightArm: [-1.0, 0, -0.3], LeftArm: [-1.0, 0, 0.3] }, { t: B('sitting') - L(33) + 0.3, y: -0.6, Torso: [-0.15, 0, 0], RightArm: [-1.3, 0, -0.6], LeftArm: [-1.5, 0, 0.6], Head: [-0.1, 0, 0] }] }) },
  S: (S, t) => BOATSH(S, t) });
// ================= 34. I SCREAMED. IT POINTED. BEHIND ME =================
shot(L(34), { aperture: 0.0008, focus: [...boatAt(0, 4.5, 2.0)], boatCam: true, cam: cam(L(35) - L(34), [[...boatAt(-8, 6.5, -3.5)], [...boatAt(0, 3.6, 0.4)]], [[...boatAt(-7.4, 6.2, -3.0)], [...boatAt(0, 4.0, 0.6)]], 46, 42),
  boats: { row: { pos: RW1, ry: BRY, oarsIn: true } },
  actors: { hero: hero({ boat: 'row', seat: [0.3, 0.55, -1.2], rotY: 0, faces: [[0, 'scared'], [B('behind') - L(34), 'shocked']], prop: 'crystal', keys: [{ t: 0, ...SIT, LeftArm: [-1.8, 0, 0.6], RightArm: [-1.6, 0, -0.6], Torso: [-0.2, 0, 0] }, { t: B('behind') - L(34), Head: [0, 1.4, 0] }, { t: B('behind') - L(34) + 0.5, Head: [0, 1.6, 0], Torso: [0, 0.6, 0] }] }) },
  S: (S, t) => BOATSH(S, t, ease.out(ramp(t, B('pointed'), B('pointed') + 0.5)), Math.sin(t * 2) * 0.1) });
// ================= 35. A HUGE BLACK SHIP; SAILS MADE OF DARKNESS =================
shot(L(35), { aperture: 0, boatCam: true, lookAt: 'ship', lookK: 0.85, cam: cam(B('sails') - L(35), [[...boatAt(1.5, 5.5, -4)], [150, 20, 205]], [[...boatAt(1.2, 5.2, -3)], [150, 20, 205]], 34, 30),
  boats: { row: { pos: RW1, ry: BRY, oarsIn: true } }, actors: { hero: hero({ boat: 'row', seat: [0.3, 0.55, -1.2], rotY: PI, faces: [[0, 'shocked']], prop: 'crystal', keys: [{ t: 0, ...SIT, LeftArm: [-0.6, 0, 0.3] }] }) },
  S: (S, t) => BOATSH(S, t, 0.8) });
shot(B('sails'), { aperture: 0, wide: true, camF: (lt, t, { fx }) => { const sp = fx.shipStage; sp.updateMatrixWorld(true); const a = sp.localToWorld(v3(26, 16, 22)), b = sp.localToWorld(v3(0, 22, -2)); return { pos: [a.x, a.y + lt * 0.5, a.z], look: [b.x, b.y, b.z], fov: 58 }; }, actors: {} });
// ================= 36. HOLDING A LANTERN FULL OF STOLEN LIGHT... THE OLD KEEPER =================
const OLDSHIP = (faces, keys, extra = {}) => ({ onShip: [0, 6.2, 19], rotY: 0, faces, prop: 'klantern', propArm: 'RightArm', keys, ...extra });
const shipCam = (lp, ll, fov) => (lt, t, { fx }) => { const sp = fx.shipStage; sp.updateMatrixWorld(true); const a = sp.localToWorld(v3(...(typeof lp === 'function' ? lp(lt) : lp))), b = sp.localToWorld(v3(...(typeof ll === 'function' ? ll(lt) : ll))); return { pos: [a.x, a.y, a.z], look: [b.x, b.y, b.z], fov }; };
shot(L(36), { aperture: 0.0012, focus: 'old', camF: shipCam(lt => [-1.2, lerp(9.6, 10.8, ease.io(ramp(lt, 0, 3.6))), 28], lt => [-1.0, lerp(8.9, 10.2, ease.io(ramp(lt, B('keeperR') - L(36) - 1.2, B('keeperR') - L(36) + 0.3))), 19.5], 44),
  actors: { old: OLDSHIP([[0, 'evil']], [{ t: 0, RightArm: [-1.5, 0, -0.1], Head: [0.1, 0, 0] }], { idx: 1 }) } });
// ================= 37. "YOU WERE NEVER SUPPOSED TO KEEP THE LIGHT ON, BOY." =================
shot(L(37), { aperture: 0.0014, focus: 'old', camF: shipCam(lt => [-2.2 + lt * 0.1, 10.6, 25.5 - lt * 0.15], [0, 10.6, 19], 40),
  actors: { old: OLDSHIP([[0, 'evil'], [2.2, 'evillaugh'], [3.4, 'evil']], [{ t: 0, RightArm: [-1.5, 0, -0.1] }, { t: 1.2, LeftArm: [-1.0, 0, 0.5], Head: [0.1, -0.2, 0] }, { t: 2.6, LeftArm: [-0.3, 0, 0.2], Head: [-0.15, 0.1, 0] }]) } });
// ================= 38. THEY WERE THE SEA CREATURES; HE HAD STOLEN THEIR LIGHT =================
shot(L(38), { aperture: 0.001, focus: [...boatAt(0, 4.6, 2.0)], boatCam: true, cam: cam(B('stolen') - L(38), [[...boatAt(5, 6, -7)], [...boatAt(0, 3.8, 2.0)]], [[...boatAt(4.2, 5.6, -6)], [...boatAt(0, 4.0, 2.0)]], 44, 40),
  boats: { row: { pos: RW1, ry: BRY, oarsIn: true } }, actors: {},
  S: (S, t, lt) => { BOATSH(S, t, 0, Math.sin(t) * 0.15); const k = 0.5 + 0.5 * Math.sin(lt * 3); const h = Math.floor(lt * 1.4) % 4; const C = [[0.23, 0.72, 1], [0.24, 1, 0.54], [1, 0.35, 0.82], [1, 0.78, 0.23]][h]; S.boatShadow.glow = [C[0], C[1], C[2], 0.25 * k * ramp(lt, 0.8, 1.6)]; } });
shot(B('stolen'), { aperture: 0.002, focus: 'old', camF: shipCam(lt => [-3.6, 10.6, 25.8 - lt * 0.2], [-1.9, 9.6, 20.8], 36),
  actors: { old: OLDSHIP([[0, 'smug']], [{ t: 0, RightArm: [-1.5, 0, -0.1] }]) } });
// ================= 39. NOT COMING TO ATTACK, RUNNING TO IT; FOR HELP =================
shot(L(39), { aperture: 0, wide: true, cam: cam(B('running') - L(39), [[-70, 60, 110], [0, 6, 0]], [[-60, 48, 96], [0, 8, 0]], 50, 48), actors: {} });
shot(B('running'), { aperture: 0, cam: cam(L(40) - B('running'), [[22, 5, 44], [0, 18, 0]], [[20, 6, 40], [0, 22, 0]], 54, 52), actors: {} });
// ================= 40. ROWING BACK; CANNONS FIRING DARKNESS =================
const RB0 = [SUNK.x - 2, SUNK.z - 4], RB1 = [14, 40];
const RBpos = lt => { const k = clamp01((lt) / (L(41) - L(40) + 0.5)); return [lerp(RB0[0], RB1[0], k), lerp(RB0[1], RB1[1], k)]; };
const RBRY = yaw([RB0[0], 0, RB0[1]], [RB1[0], 0, RB1[1]]);
const cannonShots = (t) => { const out = []; for (let k = 0; k < 8; k++) { const t0 = B('cannons') - 0.3 + k * 0.45; const lt = t - L(40); const p = RBpos(Math.max(0, t0 - L(40) + 1.4));
  const off = [[-8, 6], [7, -4], [-4, -9], [10, 8], [-12, 2], [5, 10], [-6, -5], [9, -8]][k]; out.push({ t0, dur: 1.4, a: v3(SHIPC[0] + 10 + (k % 2) * 6, 12, SHIPC[1] + 20 + (k % 3) * 4), b: v3(p[0] + off[0], 0, p[1] + off[1]), arc: 18 }); } return out; };
const cannonSplash = (t) => cannonShots(t).map(s => ({ t0: s.t0 + s.dur, x: s.b.x, z: s.b.z, n: 40, p: 1.3, dark: true }));
shot(L(40), { aperture: 0, boatCam: true, camF: (lt) => { const p = RBpos(lt); const d = v3(Math.sin(RBRY), 0, Math.cos(RBRY)); return { pos: [p[0] + d.x * 9 + 2.5, 4.6, p[1] + d.z * 9], look: [p[0] - d.x * 20, 3.0, p[1] - d.z * 20], fov: 54 }; },
  boats: { row: { posF: (lt) => RBpos(lt), ry: RBRY, rowRate: 7, pos: RB0 } }, actors: { hero: ROWER([[0, 'scared']], 7) },
  cannon: cannonShots, splashes: cannonSplash });
// ================= 41. ALL THREE HUNDRED STEPS, LEGS BURNING =================
shot(L(41), { set: 'int', aperture: 0, camF: (lt) => { const k = 120 + lt * 60; const s = stairAt(k + 14); return { pos: [INT.x, s.y + 6, INT.z], look: [stairAt(k).x, stairAt(k).y + 2, stairAt(k).z], fov: 62 }; },
  actors: { hero: hero({ stair: { from: 120, to: 120 + 60 * (L(42) - L(41)), t0: 0, t1: L(42) - L(41) }, faces: [[0, 'fierce']], prop: 'crystal', keys: [{ t: 0 }], extra: run(16, 1.0) }) } });
// ================= 42. THE CRYSTAL INTO THE LAMP; I TURNED THE KEY =================
const KEYP = [-1.4, RY + 0.05, -1.4];
shot(L(42), { aperture: 0.0008, exposure: (lt) => 1.0 - 0.72 * ramp(lt, B('turnK') - L(42), B('turnK') - L(42) + 0.25), bloom: (lt) => 0.5 - 0.35 * ramp(lt, B('turnK') - L(42), B('turnK') - L(42) + 0.25), hemi: 1.3, focus: [0, RY + 4.4, 0], cam: cam(L(43) - L(42), [[-3.2, RY + 5.8, 2.6], [0, RY + 3.6, 0]], [[-2.8, RY + 5.2, 2.4], [0, RY + 3.8, 0]], 56, 52),
  actors: { hero: hero({ pos: KEYP, rotY: yaw(KEYP, [0, 0, 0]), faces: [[0, 'determined'], [B('turnK') - L(42), 'fierce']], prop: 'crystal', propUntil: B('push') - L(42) + 1.0, prop2: 'key', prop2From: 1.4,
    keys: [{ t: 0, RightArm: [-1.0, 0, -0.1] }, { t: 1.0, RightArm: [-2.1, 0, 0.1], Torso: [0.25, 0, 0] }, { t: 1.5, RightArm: [-0.6, 0, -0.1], Torso: [0, 0, 0], LeftArm: [-1.5, 0, 0.1] }, { t: B('turnK') - L(42), LeftArm: [-1.5, 0.8, 0.1] }] }) },
  S: (S, t, lt) => { S.boxOpen = 1; S.spareLampPos = [0, 1.4, 0]; if (lt > 1.0) S.bigCrystal = { p: v3(0, RY + 4.4, 0), s: 0.6, light: t > B('turnK') ? 150 : 40, glow: t > B('turnK') ? 2.5 : 1.2 }; } });
// ================= 43. "NO! STOP!" =================
shot(L(43), { aperture: 0.0014, focus: 'old', camF: shipCam([2.0, 10.4, 26], [0, 10.6, 19], 40), shakeAmp: 0.6,
  actors: { old: OLDSHIP([[0, 'fierce']], [{ t: 0, RightArm: [-1.5, 0, -0.1], LeftArm: [-2.0, 0, 0.6], Head: [-0.2, 0, 0] }], { shudder: 0.02 }) } });
// ================= 44. THE LIGHTHOUSE EXPLODED WITH LIGHT =================
shot(L(44), { aperture: 0, wide: true, bloom: 0.9, cam: cam(L(45) - L(44), [[-46, 18, 110], [0, 50, 0]], [[-54, 20, 124], [0, 52, 0]], 50, 52), actors: {} });
// ================= 45. THE BEAM SWEPT; THE SAILS BURNED AWAY LIKE SMOKE =================
shot(L(45), { aperture: 0, wide: true, bloom: 0.8, cam: cam(B('hitS') - L(45), [[-14, 80, -18], [40, 20, 70]], [[-15, 81, -20], [SHIPC[0], 8, SHIPC[1]]], 56, 54), actors: {} });
shot(B('hitS'), { aperture: 0, wide: true, bloom: 0.8, camF: (lt, t, { fx }) => { const sp = fx.shipStage; sp.updateMatrixWorld(true); const a = sp.localToWorld(v3(-34, 18 + lt, 30)), b = sp.localToWorld(v3(0, 22, 0)); return { pos: [a.x, a.y, a.z], look: [b.x, b.y, b.z], fov: 60 }; }, actors: { old: OLDSHIP([[0, 'shocked']], [{ t: 0, RightArm: [-1.5, 0, -0.1], LeftArm: [-1.6, 0, 0.6] }]) } });
// ================= 46. THE LANTERN CRACKED; THE STOLEN LIGHT CAME POURING OUT =================
shot(L(46), { aperture: 0.001, focus: 'old', bloom: 0.8, camF: shipCam(lt => [3.2 + lt * 0.4, 10.2 + lt * 0.5, 27 + lt * 0.8], [0, 10.0, 19.5], 46),
  actors: { old: OLDSHIP([[0, 'shocked'], [B('crackL') - L(46), 'scared']], [{ t: 0, RightArm: [-1.5, 0, -0.1] }, { t: B('crackL') - L(46) + 0.3, RightArm: [-2.2, 0, -0.5], LeftArm: [-1.8, 0, 0.8], Head: [-0.5, 0, 0], Torso: [-0.2, 0, 0] }]) } });
// ================= 47. EVERY SHADOW LIT UP: BLUE, GREEN, PINK, GOLD =================
shot(L(47), { aperture: 0, wide: true, camEase: 'sin', cam: cam(L(48) - L(47), [[70, 30, 80], [0, 4, 0]], [[86, 40, 30], [0, 4, 0]], 54, 56), actors: {} });
// ================= 48. THOUSANDS OF FISH AND JELLYFISH, LIKE FIREWORKS =================
shot(L(48), { aperture: 0, bloom: 0.8, camEase: 'sin', sway: 2, cam: cam(L(49) - L(48), [[52, 10, 40], [10, -2, 6]], [[40, 13, 54], [4, -1, 10]], 58, 56), actors: {} });
// ================= 49. THE BLACK SHIP SANK. NOBODY EVER SAW HIM AGAIN =================
shot(L(49), { aperture: 0, wide: true, lookAt: 'ship', lookK: 0.6, cam: cam(B('nobody') - L(49), [[30, 14, 40], [SHIPC[0], 6, SHIPC[1]]], [[28, 14, 36], [SHIPC[0], 2, SHIPC[1]]], 44, 42), actors: { old: OLDSHIP([[0, 'scared']], [{ t: 0, RightArm: [-2.6, 0, -0.3], LeftArm: [-2.6, 0, 0.3] }]) } });
shot(B('nobody'), { aperture: 0, cam: cam(L(50) - B('nobody'), [[SHIPC[0] - 34, 8, SHIPC[1] - 46], [SHIPC[0], 0, SHIPC[1]]], [[SHIPC[0] - 36, 9, SHIPC[1] - 49], [SHIPC[0], 0, SHIPC[1]]], 44, 42), actors: {},
  S: (S, t) => { S.splashes = [{ t0: B('nobody') - 0.2, x: SHIPC[0], z: SHIPC[1], n: 30, p: 0.7 }]; } });
// ================= 50. I'M STILL THE KEEPER =================
const EA = 1.1;
shot(L(50), { aperture: 0.0008, focus: 'hero', exposure: 0.65, bloom: 0.3, cam: cam(L(51) - L(50), [[Math.cos(EA) * 13 + 2, GY + 6, Math.sin(EA) * 13 + 2], [Math.cos(EA) * 6.4, GY + 4.4, Math.sin(EA) * 6.4]], [[Math.cos(EA) * 11 + 1, GY + 5.4, Math.sin(EA) * 11 + 1.5], [Math.cos(EA) * 6.4, GY + 4.6, Math.sin(EA) * 6.4]], 40, 38),
  actors: { hero: hero({ pos: onGal(EA, 6.6), rotY: outward(EA) - 0.3, faces: [[0, 'happy']], prop: 'key', keys: [{ t: 0, RightArm: [-0.9, 0, -0.2], Head: [-0.1, 0, 0] }] }) } });
// ================= 51. IT'S THERE TO GUIDE THEM HOME =================
shot(L(51), { aperture: 0, wide: true, camEase: 'io', cam: cam(DURATION - L(51), [[Math.cos(EA + 0.1) * 17, GY + 6, Math.sin(EA + 0.1) * 17], [Math.cos(EA) * 6.6, GY + 4, Math.sin(EA) * 6.6]], [[120, 60, 190], [0, 30, 0]], 44, 52),
  actors: { hero: hero({ pos: onGal(EA, 6.6), rotY: outward(EA), faces: [[0, 'happy']], keys: [{ t: 0, RightArm: [-2.6, 0, -0.4], Head: [-0.2, 0, 0] }], extra: (t, p) => { p.RightArm[2] += Math.sin(t * 5) * 0.25; } }) } });

// ---------------- finish ----------------
S_.sort((a, b) => a.from - b.from);
S_.forEach((s, i) => { s.to = i + 1 < S_.length ? S_[i + 1].from : DURATION + 1; for (const d of Object.values(s.actors)) { if (!d) continue; d.faces = d.faces || [[0, 'neutral']]; d.keys = d.keys || [{ t: 0 }]; d.pos = d.pos || [0, 0, 0]; } });
S_.forEach(s => { for (const k of Object.keys(s.actors)) if (!s.actors[k]) delete s.actors[k]; });
export const SHOTS = S_;
