// "The Obby That Never Ends". Shots are tied to narration lines (LINES), story beats (BEATS) and single words (Wd).
// World (util.js): START pad at y 60 -> laser bridge (stage 1, z 16-74) -> CP1 -> glass stairs over the lava basin (stage 2) -> CP2
// -> the storm path with hammers (stage 3) -> CP3 (the cage flag) -> the tower with its rainbow spiral, master flag at the top.
// The bedroom is at ROOM, the inside of the flag (cage + statues) at CAGE.
// Bone angles [x, y, z]: x < 0 swings a limb forward; LeftArm z > 0 / RightArm z < 0 raise arms sideways; Head x < 0 lifts the chin.
// rotY: 0 faces +z. Times in keys/faces/cam/track are seconds from shot start. track: [[t, x, y, z, ease|arcHeight], ...].
import { DURATION, LINES, BEATS, CAPTIONS } from './timeline.js';
import { START, BR1, LASERS, CP1, LAVA, GLASS, CP2, PATH3, HAMMERS, CP3, TOWER, STEP0, ROOM, CAGE, spiralAt, ease, ramp, bump, clamp01, lerp } from './util.js';
export { DURATION, CAPTIONS, BEATS, LINES };

const L = i => LINES[i].from, E = i => LINES[i].to, B = k => BEATS[k];
const PI = Math.PI;
const yaw = (a, b) => Math.atan2(b[0] - a[0], b[2] - a[2]);
const norm = w => w.toLowerCase().replace(/[^a-z]/g, '');
function Wd(i, word, n = 0) { const c = CAPTIONS.filter(c => c.from >= LINES[i].from - 0.01 && c.from < LINES[i].to + 0.01 && norm(c.text) === word); return c[n].from; }

// ---------------- poses ----------------
const idle = { Head: [0, 0, 0], LeftArm: [0, 0, 0.06], RightArm: [0, 0, -0.06] };
const look = (t, p, i) => { p.Head[1] += Math.sin(t * 0.8 + i) * 0.18; };
const runX = (rate = 13, amp = 1) => (t, p, i) => { const ph = t * rate + i, s = Math.sin(ph); p.LeftLeg[0] = -s * 1.0 * amp; p.RightLeg[0] = s * 1.0 * amp; p.LeftArm[0] = s * 1.1 * amp; p.RightArm[0] = -s * 1.1 * amp; p.Torso[0] += 0.15 * amp; p.y += Math.abs(Math.cos(ph)) * 0.35 * amp; };
const walkX = (rate = 7.5) => (t, p, i) => { const s = Math.sin(t * rate + i); p.LeftLeg[0] = -s * 0.6; p.RightLeg[0] = s * 0.6; p.LeftArm[0] = s * 0.5; p.RightArm[0] = -s * 0.5; p.y += Math.abs(Math.cos(t * rate + i)) * 0.1; };
const AWE = { Head: [-0.45, 0, 0], LeftArm: [-0.2, 0, 0.3], RightArm: [-0.2, 0, -0.3] };
const SCARED = { Head: [-0.2, 0, 0], LeftArm: [-1.2, 0, 0.5], RightArm: [-1.2, 0, -0.5], Torso: [-0.08, 0, 0] };
const CHEER = { LeftArm: [-2.8, 0, 0.3], RightArm: [-2.8, 0, -0.3], Head: [-0.3, 0, 0] };
const cheerX = (t, p, i) => { const s = Math.sin(t * 6 + i * 1.7); p.LeftArm[2] += s * 0.25; p.RightArm[2] -= s * 0.25; p.y += Math.max(0, Math.sin(t * 6 + i)) * 0.4; };
const CROUCH = { LeftLeg: [-1.0, 0, 0.1], RightLeg: [-1.0, 0, -0.1], Torso: [0.35, 0, 0], LeftArm: [-0.6, 0, 0.3], RightArm: [-0.6, 0, -0.3], y: -0.9, Head: [-0.3, 0, 0] };
const TUCK = { LeftLeg: [-1.3, 0, 0.1], RightLeg: [-0.7, 0, -0.1], LeftArm: [-2.4, 0, 0.4], RightArm: [-2.4, 0, -0.4], Torso: [0.2, 0, 0] };
const SIT = { LeftLeg: [-1.5, 0, 0.08], RightLeg: [-1.5, 0, -0.08], y: 1.2 - 0 };
const SLIDE = { rotX: -1.25, y: -1.6, LeftLeg: [0.1, 0, 0.1], RightLeg: [-0.3, 0, -0.1], LeftArm: [-2.6, 0, 0.3], RightArm: [-2.6, 0, -0.3], Head: [0.6, 0, 0] };
const PRONE = { rotX: 1.45, y: -1.55, LeftArm: [-1.6, 0, 0.2], RightArm: [-1.5, 0, -0.1], Head: [-1.0, 0, 0], LeftLeg: [0.05, 0, 0.05], RightLeg: [0.05, 0, -0.05] };
const HANG = { LeftArm: [-2.9, 0, 0.15], RightArm: [-2.9, 0, -0.15], LeftLeg: [0.25, 0, 0.1], RightLeg: [-0.2, 0, -0.1], Head: [-0.5, 0, 0] };
const POINTUP = { RightArm: [-2.9, 0, -0.25], Head: [-0.5, 0, 0], LeftArm: [-0.3, 0, 0.2] };
const FALL = { LeftArm: [-2.6, 0, 0.9], RightArm: [-2.6, 0, -0.9], LeftLeg: [-0.4, 0, 0.3], RightLeg: [0.3, 0, -0.3], Head: [-0.4, 0, 0] };
const swing = (t, p, i) => { p.LeftArm[2] += Math.sin(t * 11 + i) * 0.4; p.RightArm[2] -= Math.cos(t * 13 + i) * 0.4; p.LeftLeg[0] += Math.sin(t * 9 + i) * 0.4; p.RightLeg[0] -= Math.sin(t * 9 + i) * 0.4; };

const S = [];
const shot = (from, def) => S.push({ from, ...def });
const cam = (dur, a, b, fa = 44, fb = fa, extra = {}) => [{ t: 0, pos: a[0], look: a[1], fov: fa, ...extra }, { t: dur, pos: b[0], look: b[1], fov: fb }];
const add = (a, b) => a.map((x, i) => x + b[i]);
const A = (pos, rotY, keys, faces = [[0, 'neutral']], extra = {}) => ({ pos, rotY, keys: Array.isArray(keys) ? keys : [{ t: 0, ...keys }], faces, ...extra });

// ---------------- places ----------------
const H0 = [0.5, START.y, 3.5];                         // the hero lands here
const F0 = [-4.5, START.y, -2.5];                       // start flag (cp0)
const K0 = [-2.8, START.y, 0.4];                        // the Keeper pops out here
const P0 = [3.6, START.y, 7.4];                         // Pip behind the hero
const toK = yaw(H0, K0), kToH = yaw(K0, H0), pToH = yaw(P0, H0);
const F1 = [CP1.x - 3.5, CP1.y, CP1.z + 2], F2 = [CP2.x - 3.5, CP2.y, CP2.z + 1.5], F3 = [CP3.x - 3.5, CP3.y, CP3.z + 2];
const RM = [ROOM.x, ROOM.y, ROOM.z];
const R = (x, y, z) => [ROOM.x + x, ROOM.y + y, ROOM.z + z];
const C = (x, y, z) => [CAGE.x + x, CAGE.y + y, CAGE.z + z];
const CHAIR = R(2, 0, 4.5);
const G = GLASS.map(g => [g.x, g.y, g.z]);

// ================= 1. HOOK =================
shot(0, { aperture: 0, wide: true, camEase: 'sin', cam: cam(Wd(1, 'and'), [[62, 150, 262], [0, 205, 330]], [[46, 186, 262], [0, 255, 330]], 52, 50), bloom: 0.55, actors: {} });
{ const t0 = Wd(1, 'and'), tf = Wd(1, 'fall') - t0, P = [0.2, BR1.y, 40];
  shot(t0, { frame: { on: 'crowd3', yaw: 0.8, pitch: [0.15, 0.6], pad: 2.5, fov: 50, min: 13 }, aperture: 0, camEase: 'sin', cam: cam(L(2) - t0, [[12, 82, 30], [1.5, 60, 42]], [[11, 80, 31], [3, 30, 44]], 50, 54),
    actors: { crowd3: A(P, 0.3, [{ t: 0, ...idle }, { t: tf, ...SCARED }, { t: tf + 0.5, ...FALL }], [[0, 'neutral'], [tf - 0.2, 'shocked'], [tf + 0.3, 'scared']],
      { track: [[0, ...P], [tf - 0.1, 0.4, BR1.y, 41.5], [tf + 0.35, 3.2, BR1.y + 0.6, 42.2], [L(2) - t0, 6.5, BR1.y - 34, 44, 'in']], extra(t, p, i) { if (t > tf) { p.rotZ = (t - tf) * 2.2; p.rotX = (t - tf) * 1.1; swing(t, p, i); } else walkX()(t, p, i); } }) } }); }

// ================= 2. THE INVITE =================
const heroSit = (faces, keys, extra = {}) => A([CHAIR[0], CHAIR[1], CHAIR[2]], 0, keys || [{ t: 0, ...SIT, RightArm: [-1.2, 0, 0.05], LeftArm: [-1.1, 0, -0.1], Head: [-0.15, 0, 0] }], faces, extra);
shot(L(2), { set: 'room', screen: 'invite', screenT0: B('click') - 0.5, aperture: 0.0016, focus: R(2, 7, 9.6), camEase: 'sin', cam: cam(Wd(2, 'no') - L(2), [R(4.4, 10.2, 0.0), R(2, 7.0, 9.6)], [R(3.6, 9.4, 2.0), R(2, 7.0, 9.6)], 42, 38),
  actors: { hero: heroSit([[0, 'neutral']]) } });
shot(Wd(2, 'no'), { set: 'room', screen: 'invite', screenT0: B('click') - 0.5, aperture: 0, camEase: 'sin', cam: cam(L(3) - Wd(2, 'no'), [R(3.7, 7.1, 5.6), R(3.7, 7.1, 9.8)], [R(1.3, 7.0, 5.4), R(1.3, 7.0, 9.8)], 40, 40), actors: {} });

// ================= 3. THE FLOOR TURNS INTO SKY =================
shot(L(3), { frame: { on: 'hero', yaw: [1.25, 1.0], pitch: 0.15, pad: 1.1, fov: 40 }, set: 'room', screen: 'invite', screenT0: B('click') - 0.5, aperture: 0.0016, camEase: 'sin', cam: cam(Wd(3, 'and') - L(3), [R(-2.6, 7.6, 4.8), R(2, 6.2, 7.5)], [R(-2.0, 7.4, 5.4), R(2, 6.2, 7.5)], 40, 36),
  actors: { hero: heroSit([[0, 'curious'], [B('click') - L(3) + 0.1, 'happy']], [{ t: 0, ...SIT, RightArm: [-1.25, 0, 0.05], LeftArm: [-1.1, 0, -0.1], Head: [-0.1, 0, 0] }, { t: B('click') - L(3) - 0.05, ...SIT, RightArm: [-1.25, 0, 0.05], LeftArm: [-1.1, 0, -0.1] }, { t: B('click') - L(3) + 0.05, ...SIT, RightArm: [-1.12, 0, 0.05], LeftArm: [-1.1, 0, -0.1] }, { t: B('click') - L(3) + 0.25, ...SIT, RightArm: [-1.25, 0, 0.05], LeftArm: [-1.1, 0, -0.1] }]) } });
{ const t0 = Wd(3, 'and'), tf = B('floor') - t0 + 0.6;
  shot(t0, { set: 'room', screen: 'invite', screenT0: B('click') - 0.5, aperture: 0, wide: true, shakeAmp: 1, camEase: 'sin', cam: cam(L(4) - t0, [R(9.8, 11, 8.2), R(0.5, 1, 2)], [R(9.8, 11.2, 8.0), R(1, -8, 2)], 64, 66),
    actors: { hero: A(CHAIR, 0, [{ t: 0, ...SIT }, { t: tf, ...SIT }, { t: tf + 0.4, ...FALL }], [[0, 'happy'], [B('floor') - t0, 'shocked'], [tf + 0.2, 'scared']],
      { track: [[0, ...CHAIR], [tf, ...CHAIR], [L(4) - t0, CHAIR[0], CHAIR[1] - 30, CHAIR[2], 'in']], extra(t, p, i) { if (t > tf) { swing(t, p, i); p.rotX = -(t - tf) * 0.6; } } }) } }); }

// ================= 4. LANDING ON THE GREEN PAD =================
{ const tl = B('land') - L(4) + 0.3;
  shot(L(4), { aperture: 0.001, camEase: 'sin', bloom: 0.6, cam: cam(Wd(4, 'floating') - L(4), [[5.5, 61.6, 15], [0.5, 66, 3]], [[4.6, 61.8, 13.5], [0.5, 63.4, 3.5]], 52, 46),
    actors: { hero: A(H0, 0, [{ t: 0, ...FALL }, { t: tl - 0.05, ...FALL }, { t: tl + 0.05, ...CROUCH }, { t: tl + 0.6, ...CROUCH }, { t: tl + 1.2, ...AWE }], [[0, 'scared'], [tl, 'shocked'], [tl + 0.9, 'curious']],
      { track: [[0, H0[0], H0[1] + 45, H0[2]], [tl, ...H0, 'in']], extra(t, p, i) { if (t < tl) swing(t, p, i); else look(t, p, i); } }) } });
  shot(Wd(4, 'floating'), { aperture: 0, wide: true, camEase: 'sin', cam: cam(L(5) - Wd(4, 'floating'), [[36, 50, -28], [0, 58, 6]], [[44, 57, -34], [0, 60, 8]], 46, 48),
    actors: { hero: A(H0, 0.4, AWE, [[0, 'curious']], { extra: look }) } }); }

// ================= 5. THE COURSE GOES UP INTO THE STARS =================
shot(L(5), { aperture: 0, camEase: 'sin', cam: cam(B('upup') - L(5), [[2.6, 63.4, -6], [0, 64.5, 30]], [[2.2, 62.6, -7], [0, 110, 200]], 50, 54),
  actors: { hero: A(H0, 0.05, [{ t: 0, ...idle }, { t: 0.9, ...AWE, Head: [-0.75, 0, 0] }], [[0, 'curious'], [1, 'shocked']]) } });
shot(B('upup'), { aperture: 0, wide: true, bloom: 0.6, camEase: 'sin', cam: cam(L(6) - B('upup'), [[52, 140, 296], [0, 150, 330]], [[38, 262, 298], [0, 330, 330]], 56, 58), actors: {} });

// ================= 6. LAVA FALLS, COINS, THE GOLDEN FLAG =================
shot(L(6), { lava: true, aperture: 0, wide: true, bloom: 0.7, camEase: 'sin', cam: cam(B('coins') - L(6), [[86, 56, 70], [10, 32, 132]], [[80, 50, 82], [0, 26, 140]], 50, 48), actors: {} });
shot(B('coins'), { aperture: 0.002, focus: [0, BR1.y + 3.2, 20], bloom: 0.6, camEase: 'sin', cam: cam(B('flagG') - B('coins'), [[1.6, BR1.y + 3.6, 13], [0, BR1.y + 3.2, 22]], [[1.2, BR1.y + 3.5, 15], [0, BR1.y + 3.2, 24]], 36, 34), actors: {} });
shot(B('flagG'), { aperture: 0, bloom: 0.9, camEase: 'sin', cam: cam(L(7) - B('flagG'), [[30, 314, 298], [0, 307, 330]], [[25, 313, 303], [0, 307, 330]], 42, 38), actors: {} });

// ================= 7. THE KEEPER POPS OUT =================
const keeper = (pos, rotY, keys, faces, extra = {}) => A(pos, rotY, keys, faces, { prop: 'cane', propRot: [0, 0, 0], ...extra });
{ const tp = B('pop') - L(7);
  shot(L(7), { aperture: 0.0014, focus: [F0[0], F0[1] + 6, F0[2]], camEase: 'sin', cam: cam(tp - 0.25, [[7, 67, 12], [-3.5, 63.5, -2]], [[6.4, 66.6, 11], [-3.5, 63.2, -2]], 44, 40),
    actors: { hero: A(H0, toK, [{ t: 0, ...idle }, { t: 0.8, ...idle, Head: [0.1, 0.2, 0] }], [[0, 'curious']]) } });
  shot(B('pop') - 0.25, { aperture: 0.0012, focus: 'keeper', bloom: 0.7, camEase: 'sin', cam: cam(L(8) - B('pop') + 0.25, [[2.2, 63.0, 5.6], [-2.8, 62.6, 0.4]], [[1.6, 63.2, 5.0], [-2.8, 63.4, 0.4]], 42, 38),
    actors: { keeper: keeper(K0, kToH, [{ t: 0, ...idle, LeftArm: [-2.8, 0, 0.5], RightArm: [-2.8, 0, -0.5] }, { t: 0.7, ...idle, LeftArm: [-2.8, 0, 0.6], RightArm: [-2.8, 0, -0.6] }, { t: 1.2, ...idle, LeftArm: [-0.4, 0, 0.9], RightArm: [-1.0, 0, -0.3] }], [[0, 'happy'], [0.6, 'cheer']],
      { track: [[0, K0[0], K0[1] - 5, K0[2]], [0.25, K0[0], K0[1] - 4.5, K0[2]], [0.6, K0[0], K0[1] + 2.4, K0[2], 'out'], [0.95, ...K0, 'in']], scale: (lt) => 0.82 * (lt < 0.6 ? 1.15 - 0.15 * ramp(lt, 0.4, 0.6) : 1) }) } }); }

// ================= 8. "WELCOME, WELCOME!" =================
const kWave = (t, p) => { p.Head[2] = Math.sin(t * 4) * 0.12; p.Torso[2] = Math.sin(t * 4) * 0.05; };
shot(L(8), { frame: { on: 'keeper', yaw: 0.75, pad: 1.3, fov: 38 }, aperture: 0.0016, focus: 'keeper', camEase: 'sin', cam: cam(Wd(8, 'reach') - L(8), [[2.0, 64.0, 6.6], [-2.8, 63.6, 0.4]], [[1.2, 63.8, 5.6], [-2.8, 63.6, 0.4]], 38, 34),
  actors: { hero: A(H0, toK, idle, [[0, 'curious']]),
    keeper: keeper(K0, kToH, [{ t: 0, LeftArm: [-0.6, 0, 1.2], RightArm: [-0.8, 0, -1.0], Head: [-0.2, 0, 0] }, { t: 0.7, LeftArm: [-0.3, 0, 1.5], RightArm: [-0.5, 0, -1.3], Torso: [0.4, 0, 0], Head: [0.3, 0, 0] }, { t: 1.4, LeftArm: [-0.6, 0, 1.2], RightArm: [-0.9, 0, -1.0], Torso: [0, 0, 0] },
      { t: 2.4, LeftArm: [-0.2, 0, 0.5], RightArm: [-1.6, 0, -0.4], Head: [-0.1, 0, 0] }], [[0, 'cheer'], [1.6, 'proud'], [2.6, 'happy']], { extra: kWave }) } });
shot(Wd(8, 'reach'), { aperture: 0.0012, focus: 'keeper', camEase: 'sin', cam: cam(L(9) - Wd(8, 'reach'), [[-9.5, 61.4, 6.5], [-2.4, 66, 1]], [[-8.5, 61.6, 5.5], [-2.4, 66.5, 1]], 46, 44),
  actors: { hero: A(H0, toK, idle, [[0, 'curious']]),
    keeper: keeper(K0, kToH + 0.3, [{ t: 0, RightArm: [-2.9, 0, -0.2], LeftArm: [-0.3, 0, 0.4], Head: [-0.4, 0, 0] }, { t: 1.6, RightArm: [-3.0, 0, -0.1], LeftArm: [-0.6, 0, 1.4], Head: [-0.5, 0, 0] }], [[0, 'cheer']], { propRot: [0.0, 0, 0] }) } });

// ================= 9-10. PIP =================
shot(L(9), { frame: { on: ['pip', 'hero'], yaw: 0.5, pad: 1.2, fov: 40 }, aperture: 0.0016, focus: 'pip', camEase: 'sin', cam: cam(L(10) - L(9), [[-2.0, 64.6, 9.6], [2.0, 63.8, 5.4]], [[-1.4, 64.4, 9.0], [2.0, 63.8, 5.4]], 40, 36),
  actors: { hero: A(H0, toK, [{ t: 0, ...idle }, { t: 0.9, ...idle, Head: [0, -1.0, 0] }], [[0, 'curious'], [1, 'worried']]),
    pip: A([2.0, START.y, 5.4], pToH, [{ t: 0, ...idle, Torso: [0.25, 0, 0], Head: [0.1, 0, 0], RightArm: [-1.3, 0, -0.3] }], [[0, 'worried'], [B('trust') - L(9), 'scared']], { extra: look }),
    keeper: keeper(K0, kToH, idle, [[0, 'happy']]) } });
shot(L(10), { frame: { on: 'pip', yaw: 0.9, pad: 1.0, fov: 36 }, aperture: 0.002, focus: 'pip', camEase: 'sin', cam: cam(L(11) - L(10), [[-0.8, 64.3, 2.0], [2.0, 64.0, 5.4]], [[-0.4, 64.2, 2.5], [2.0, 64.1, 5.4]], 36, 32),
  actors: { pip: A([2.0, START.y, 5.4], pToH, [{ t: 0, ...idle, Head: [0.35, 0, 0], LeftArm: [-0.1, 0, 0.0], RightArm: [-0.1, 0, 0.0] }], [[0, 'sad']], { extra: look }), hero: A(H0, toK, idle, [[0, 'worried']]) } });

// ================= 11. STAGE 1: THE LASER BRIDGE =================
const HB = [0.4, BR1.y, 17.5], PB = [-0.6, BR1.y, 15.5];
shot(L(11), { frame: { on: ['hero', 'pip'], side: false, yaw: PI + 0.45, pitch: 0.3, pad: 5, fov: 50, bias: 0.3 }, aperture: 0, wide: true, bloom: 0.7, camEase: 'sin', cam: cam(B('void') - L(11), [[-15, 74, 4], [0, 67, 38]], [[-12, 73, 8], [0, 67, 42]], 50, 48),
  actors: { hero: A(HB, 0, idle, [[0, 'determined']]), pip: A(PB, 0.2, idle, [[0, 'worried']]) } });
shot(B('void'), { aperture: 0, bloom: 0.7, camEase: 'sin', cam: cam(L(12) - B('void'), [[3, 75, 38], [0.5, 52, 60]], [[2.6, 74, 40], [0.5, 48, 62]], 55, 55), actors: {} });

// ================= 12. JUMP. DUCK. JUMP. =================
{ const t0 = L(12), j1 = B('j1') - t0, du = B('duck') - t0, j2 = B('j2') - t0;
  shot(t0, { frame: { on: 'hero', yaw: 0.6, pad: 1.4, fov: 40 }, aperture: 0.0014, focus: 'hero', bloom: 0.7, camEase: 'sin', cam: cam(j1 - 0.3, [[-5.2, 68.6, 15.5], [0.5, 67.4, 22]], [[-4.6, 68.3, 16.3], [0.5, 67.2, 22]], 42, 38),
    actors: { hero: A([0.3, BR1.y, 20], 0, [{ t: 0, ...CROUCH }], [[0, 'determined']], { extra(t, p) { p.Head[1] = Math.sin(t * 2.2) * 0.25; } }), pip: A([-0.5, BR1.y, 17.5], 0.1, idle, [[0, 'worried']]) } });
  const T = j1 - 0.3, tk = [[0, 0.3, BR1.y, 20.5], [j1 - T, 0.3, BR1.y, 24, 2.8], [du - T, 0.3, BR1.y, 28], [j2 - T, 0.3, BR1.y, 32, 2.8], [L(13) - t0 - T, 0.3, BR1.y, 37]];
  shot(t0 + T, { frame: { on: 'hero', yawW: -PI / 2 + 0.25, pitch: 0.15, pad: 3, fov: 46 }, aperture: 0, bloom: 0.7, camEase: 'lin', cam: cam(L(13) - t0 - T, [[-10, 70.5, 22], [0, 67, 25]], [[-10, 70.5, 33], [0, 67, 36]], 46, 46),
    actors: { hero: A([0, 0, 0], 0, [{ t: 0, ...idle }, { t: j1 - T - 0.2, ...TUCK }, { t: j1 - T + 0.15, ...TUCK }, { t: du - T - 0.12, ...CROUCH, Torso: [0.9, 0, 0], y: -1.6 }, { t: du - T + 0.12, ...CROUCH, Torso: [0.9, 0, 0], y: -1.6 }, { t: j2 - T - 0.15, ...TUCK }, { t: j2 - T + 0.2, ...TUCK }, { t: j2 - T + 0.5, ...idle }],
      [[0, 'determined']], { track: tk, extra(t, p, i) { if (t < j1 - T - 0.3 || (t > j1 - T + 0.25 && t < du - T - 0.2) || (t > du - T + 0.2 && t < j2 - T - 0.25) || t > j2 - T + 0.3) runX(15, 0.8)(t, p, i); } }) } }); }

// ================= 13. PIP SLIPS =================
{ const t0 = L(13), te = B('edge') - t0, ts = B('slip') - t0;
  shot(t0, { frame: { on: 'pip', yaw: -0.7, pad: 2, fov: 44 }, aperture: 0, bloom: 0.6, camEase: 'sin', cam: cam(te - 0.1, [[-7, 71, 33], [0, 67, 44]], [[-6, 70.5, 35], [0.5, 67, 46]], 46, 44),
    actors: { hero: A([0.2, BR1.y, 49], PI - 0.3, idle, [[0, 'worried']]), pip: A([0, 0, 0], 0, idle, [[0, 'determined']], { track: [[0, 0, BR1.y, 36], [te - 0.1, 0.6, BR1.y, 43.5]], extra: runX(14, 0.9) }) } });
  shot(t0 + te - 0.1, { frame: { on: 'pip', yaw: 1.2, pitch: 0.25, pad: 1.6, fov: 44 }, aperture: 0.0016, focus: 'pip', bloom: 0.6, camEase: 'sin', shakeAmp: 0.5, cam: cam(L(14) - t0 - te + 0.1, [[4.2, 66.8, 40.5], [0.8, 66.5, 44.5]], [[4.6, 65.5, 41.5], [1.6, 64.5, 45]], 42, 44),
    actors: { pip: A([0, 0, 0], 0.4, [{ t: 0, ...idle }, { t: 0.25, ...SCARED, Torso: [0.5, 0, 0] }, { t: ts - te + 0.1, ...HANG }], [[0, 'determined'], [0.15, 'shocked'], [ts - te, 'scared']],
      { track: [[0, 0.6, BR1.y, 43.5], [0.3, 1.0, BR1.y, 44.3], [ts - te + 0.1, 1.9, BR1.y - 1.2, 45], [ts - te + 0.5, 2.0, BR1.y - 6.0, 45.2, 'in'], [5, 2.0, BR1.y - 6.4, 45.2]], extra(t, p) { if (t < 0.3) runX(14, 0.9)(t, p, 0); else p.rotZ = -Math.min(0.5, (t - 0.3) * 1.2); } }) } }); }

// ================= 14. THE GRAB =================
{ const t0 = L(14), tg = B('grab') - t0, ty = B('yank') - t0, tsl = B('slice') - t0;
  const HP = [0.9, BR1.y, 45.3];
  const heroDive = (extra = {}) => A(HP, PI / 2, [{ t: 0, ...CROUCH }, { t: 0.25, ...PRONE, RightArm: [-1.0, 0, -0.1] }, { t: tg - 0.1, ...PRONE, RightArm: [-1.45, 0, 0.1] }, { t: ty + 0.1, ...PRONE, RightArm: [-1.45, 0, 0.1] }, { t: ty + 0.6, ...PRONE, RightArm: [-2.9, 0, 0.1], Head: [-1.1, 0, 0] }],
    [[0, 'determined'], [tg, 'fierce']], extra);
  const pipHang = () => A([0, 0, 0], -PI / 2, [{ t: 0, ...HANG }], [[0, 'scared']], { attach: { key: 'hero', arm: 'RightArm', off: [0, -4.6, 0] }, extra: (t, p) => { p.LeftLeg[0] += Math.sin(t * 6) * 0.3; p.RightLeg[0] -= Math.sin(t * 6) * 0.3; } });
  shot(t0, { frame: { on: ['hero', 'pip'], yawW: 1.45, side: false, pitch: 0.1, pad: 1.5, fov: 45 }, aperture: 0, bloom: 0.6, camEase: 'lin', cam: cam(tg, [[10, 63.5, 50], [1.6, 63.5, 45.3]], [[9.6, 63.1, 49.6], [1.6, 63.3, 45.3]], 46, 45),
    actors: { hero: heroDive(), pip: { ...A([2.0, BR1.y - 6.2, 45.2], PI, HANG, [[0, 'scared']]), track: [[0, 2.0, BR1.y - 6.2, 45.2], [tg, 2.0, BR1.y - 6.6, 45.2]] } } });
  shot(t0 + tg, { frame: { on: ['hero', 'pip'], yawW: 1.45, side: false, pitch: 0.1, pad: 1.5, fov: 45 }, aperture: 0, bloom: 0.6, camEase: 'lin', cam: cam(ty - 0.1 - tg, [[9.6, 63.1, 49.6], [1.6, 63.3, 45.3]], [[9, 62.5, 49], [1.6, 63.0, 45.3]], 45, 44),
    actors: { hero: { ...heroDive(), keys: heroDive().keys.map(k => ({ ...k, t: k.t - tg })) }, pip: pipHang() } });
  shot(t0 + ty - 0.1, { frame: { on: ['hero', 'pip'], yawW: -0.58, side: false, pitch: 0.2, pad: 1.6, fov: 44 }, aperture: 0, bloom: 0.8, camEase: 'sin', shakeAmp: 0.4, cam: cam(L(15) - t0 - ty + 0.1, [[-3.6, 67.2, 52.5], [1, 66.6, 45.5]], [[-3.2, 67.0, 52], [1, 66.4, 45.5]], 44, 42),
    actors: { hero: { ...heroDive(), keys: heroDive().keys.map(k => ({ ...k, t: k.t - ty + 0.1 })) }, pip: A([0, 0, 0], PI / 2 + 0.3, [{ t: 0, ...HANG }, { t: 0.5, ...PRONE, Head: [-0.8, 0, 0] }], [[0, 'scared'], [0.8, 'shocked']], { track: [[0, 2.1, BR1.y - 5.0, 45.6], [0.45, 0.2, BR1.y + 0.4, 45.9, 'out'], [3, -0.3, BR1.y, 46.2]] }) } }); }

// ================= 15-17. CHECKPOINT 1 =================
const PF1 = [F1[0] + 1.3, CP1.y, F1[2] - 1.3], HF1 = [1.4, CP1.y, 80.5];
{ const t0 = L(15), td = B('ding1') - t0;
  shot(t0, { frame: { on: ['hero', 'pip'], pad: 2.0, fov: 44 }, aperture: 0, bloom: 0.8, camEase: 'sin', cam: cam(L(16) - t0, [[7, 70, 92], [-1, 69, 82]], [[6, 69.5, 91], [-1, 69, 82]], 46, 44),
    actors: { hero: A(HF1, yaw(HF1, F1), [{ t: 0, ...idle }, { t: 0.5, ...CHEER }], [[0, 'happy'], [0.5, 'cheer']], { extra: (t, p, i) => { if (t > 0.5) cheerX(t, p, i); } }),
      pip: A(PF1, yaw(PF1, F1), [{ t: 0, ...idle }, { t: 0.2, ...idle, RightArm: [-1.5, 0.2, 0.2] }], [[0, 'happy']]) } }); }
const kStand1 = [F1[0] - 2.4, CP1.y, F1[2] + 2.0];
shot(L(16), { frame: { on: 'keeper', yaw: -0.6, pad: 1.3, fov: 38 }, aperture: 0.0016, focus: 'keeper', camEase: 'sin', cam: cam(L(17) - L(16), [[0.4, 69.6, 79.5], [-5.5, 68.6, 86]], [[-0.4, 69.3, 80.5], [-5.5, 68.6, 86]], 38, 34),
  actors: { keeper: keeper(kStand1, yaw(kStand1, HF1), [{ t: 0, LeftArm: [-1.3, 0.6, 0.4], RightArm: [-1.3, -0.6, -0.4] }, { t: 0.25, LeftArm: [-1.3, -0.3, 0.2], RightArm: [-1.3, 0.3, -0.2] }, { t: 0.5, LeftArm: [-1.3, 0.6, 0.4], RightArm: [-1.3, -0.6, -0.4] }, { t: 0.75, LeftArm: [-1.3, -0.3, 0.2], RightArm: [-1.3, 0.3, -0.2] }, { t: 1.2, LeftArm: [-0.4, 0, 1.2], RightArm: [-0.4, 0, -1.2] }],
      [[0, 'cheer'], [1.2, 'proud']], { propUntil: 0, extra: kWave }), hero: A(HF1, yaw(HF1, kStand1), idle, [[0, 'happy']]), pip: A(PF1, yaw(PF1, kStand1), idle, [[0, 'neutral']]) } });
shot(L(17), { frame: { on: 'hero', yaw: 0.4, pad: 1.1, fov: 36 }, aperture: 0.0018, focus: 'hero', camEase: 'sin', cam: cam(B('touch1') - L(17), [[-2.4, 70.0, 79.2], [HF1[0], 69.6, HF1[2]]], [[-2.0, 69.9, 79.6], [HF1[0], 69.6, HF1[2]]], 36, 32),
  actors: { hero: A(HF1, yaw(HF1, PF1), [{ t: 0, ...idle, Head: [0.1, -0.3, 0] }], [[0, 'worried']]), pip: A(PF1, yaw(PF1, F1), idle, [[0, 'happy']]) } });
shot(B('touch1'), { frame: { on: 'pip', yaw: -0.9, pad: 2.5, fov: 42, bias: 0.7 }, aperture: 0.0016, focus: [F1[0], F1[1] + 6, F1[2]], bloom: 1.0, camEase: 'sin', cam: cam(B('pale1') - 0.3 - B('touch1'), [[1.6, 70.5, 79.5], [-2.4, 71.2, 84]], [[1.0, 71.0, 80.2], [-2.6, 72.2, 84]], 42, 38),
  actors: { pip: A(PF1, yaw(PF1, F1), [{ t: 0, ...idle }, { t: 0.3, ...idle, RightArm: [-1.55, 0.3, 0.25] }], [[0, 'happy']]) } });
shot(B('pale1') - 0.3, { aperture: 0.002, focus: 'pip', camEase: 'sin', cam: cam(L(18) - B('pale1') + 0.3, [[PF1[0] + 3.2, 70.0, PF1[2] - 4.2], [PF1[0], 69.8, PF1[2]]], [[PF1[0] + 2.7, 69.9, PF1[2] - 3.6], [PF1[0], 69.8, PF1[2]]], 34, 30),
  actors: { pip: A(PF1, yaw(PF1, HF1), [{ t: 0, ...idle, Head: [0.15, 0, 0] }], [[0, 'neutral'], [0.6, 'sad']], { extra: look }) } });

// ================= 18-24. STAGE 2: GLASS OVER LAVA =================
const onG = (i, dy = 0) => [G[i][0], G[i][1] + dy, G[i][2]];
const CPE1 = [0.8, CP1.y, CP1.z + 9];
shot(L(18), { lava: true, aperture: 0, wide: true, bloom: 0.8, camEase: 'sin', cam: cam(L(19) - L(18), [[-34, 98, 66], [0, 74, 124]], [[-28, 94, 72], [0, 76, 128]], 52, 50),
  actors: { hero: A(CPE1, 0, AWE, [[0, 'shocked']]), pip: A([-1.0, CP1.y, CP1.z + 8], 0.1, AWE, [[0, 'scared']]) } });
// hero track over the glass: list of [time, glass index]
const HG = [[L(19) + 0.1, -1], [B('cracked') - 0.3, 0], [B('vanish') - 0.25, 1], [L(21) + 0.1, 2], [B('cA'), 3], [B('cB'), 4], [B('cC'), 5], [B('glassX') + 0.1, 6], [B('spit') + 0.2, 7]];
const PG = [[L(19) + 0.1, -1], [B('vanish') + 0.2, 0], [L(20) + 0.6, 1], [B('ran') + 0.1, 2], [B('cA') + 0.3, 3], [B('cB') + 0.3, 4], [B('cC') + 0.3, 5], [B('glassX') + 0.25, 6], [B('spit') - 0.3, 7], [B('lastJ') - 0.5, 8], [B('lastJ') + 0.35, 9]];
function glassTrack(list, t0, startPos, endPos) { const tr = []; let prev = startPos;
  list.forEach(([t, i]) => { const p = i < 0 ? startPos : i === 9 ? endPos : onG(i); tr.push([t - t0, ...p, i < 0 ? undefined : 2.4]); prev = p; }); return tr.filter(x => x[0] > -5); }
const P_END = [0.6, CP2.y, CP2.z - 5.2];
const heroG = (t0, extra = {}) => A([0, 0, 0], 0, [{ t: 0, ...idle }], [[0, 'determined']], { track: glassTrack(HG, t0, CPE1, null), extra: runX(14, 0.7), ...extra });
const pipG = (t0, extra = {}) => A([0, 0, 0], 0, [{ t: 0, ...idle }], [[0, 'scared']], { track: glassTrack(PG, t0, [-1.0, CP1.y, CP1.z + 8], P_END), extra: runX(14, 0.7), ...extra });
shot(L(19), { frame: { on: ['hero', 'pip'], yawW: -1.2, side: false, pitch: 0.35, pad: 3, fov: 46 }, lava: true, aperture: 0, bloom: 0.8, camEase: 'sin', cam: cam(L(20) - L(19), [[-13, 75, 88], [0, 69, 94]], [[-12, 76, 92], [0, 70.5, 97]], 46, 44), actors: { hero: heroG(L(19)), pip: pipG(L(19)) } });
shot(L(20), { frame: { on: 'hero', yaw: 0.5, pitch: 0.4, pad: 2, fov: 42 }, lava: true, aperture: 0.0014, focus: 'hero', bloom: 0.8, camEase: 'sin', cam: cam(L(21) - L(20), [[0.5, 74.5, 108], [1.5, 73.5, 99]], [[0.5, 75.5, 110], [1.0, 75.5, 102]], 40, 40), actors: { hero: heroG(L(20)), pip: pipG(L(20)) } });
shot(L(21), { frame: { on: ['hero', 'pip'], yawW: -1.3, side: false, pitch: 0.3, pad: 3, fov: 46 }, lava: true, aperture: 0, bloom: 0.9, camEase: 'lin', cam: cam(L(22) - L(21), [[-13, 80, 100], [0, 74, 105]], [[-13, 92, 132], [0, 88, 136]], 46, 46), actors: { hero: heroG(L(21)), pip: pipG(L(21)) } });
{ const t0 = L(22), tj = B('lastJ') - t0, tg = B('gone') - t0, tf = B('fell') - t0;
  const heroFall = A([0, 0, 0], 0, [{ t: 0, ...idle }, { t: tj, ...TUCK }, { t: tg + 0.1, ...SCARED }, { t: tf, ...FALL }], [[0, 'determined'], [tg, 'shocked'], [tf, 'scared']],
    { track: [[0, ...onG(7)], [tj, ...onG(7)], [tg + 0.2, 1.8, G[8][1] + 3.6, 143.6, 'out'], [tf, 1.6, G[8][1] - 0.5, 146.2, 'in'], [B('caught') - t0, 1.4, CP2.y - 7.6, 147.0]], extra(t, p, i) { if (t < tj) runX(14, 0.6)(t, p, i); if (t > tf) swing(t, p, i); } });
  shot(t0, { frame: { on: 'hero', yawW: -1.2, pitch: 0.3, pad: 3, fov: 46 }, lava: true, aperture: 0, bloom: 0.9, camEase: 'sin', cam: cam(tg + 0.6, [[-12, 100, 132], [0, 96, 143]], [[-11, 99, 134], [1, 95, 145]], 46, 46),
    actors: { hero: heroFall, pip: A(P_END, PI, [{ t: 0, ...idle }, { t: tg + 0.2, ...SCARED }], [[0, 'happy'], [tg + 0.1, 'shocked']]) } });
  shot(t0 + tg + 0.6, { frame: { on: ['hero', 'pip'], yawW: 1.3, side: false, pitch: 0.15, pad: 2, fov: 48 }, lava: true, aperture: 0, bloom: 0.9, camEase: 'sin', shakeAmp: 0.4, cam: cam(B('catch') - t0 - tg - 0.6, [[5.5, 99.5, 140], [1.5, 96, 146]], [[5.5, 96, 140], [1.5, 93, 146]], 48, 52),
    actors: { hero: heroFall, pip: A([1.2, CP2.y, CP2.z - 5.6], PI, [{ t: 0, ...PRONE, RightArm: [-1.4, 0, 0] }], [[0, 'scared']]) } }); }
{ const t0 = B('catch'), PL = [1.2, CP2.y, CP2.z - 5.4];
  shot(t0, { frame: { on: ['pip', 'hero'], yawW: 1.35, side: false, pitch: 0.0, pad: 1.6, fov: 44 }, lava: true, aperture: 0, bloom: 0.8, camEase: 'sin', cam: cam(L(24) - t0, [[6.5, 97, 141], [1.3, 96.5, 147.5]], [[6.0, 97.5, 142], [1.3, 97.0, 147.5]], 44, 42),
    actors: { pip: A(PL, PI, [{ t: 0, ...PRONE, RightArm: [-1.1, 0, -0.1] }, { t: B('caught') - t0, ...PRONE, RightArm: [-1.45, 0, 0.05] }], [[0, 'fierce'], [B('even') - t0, 'happy']]),
      hero: A([0, 0, 0], 0.2, [{ t: 0, ...FALL }, { t: B('caught') - t0, ...HANG, LeftArm: [-1.0, 0, 0.6] }], [[0, 'scared'], [B('caught') - t0 + 0.2, 'shocked'], [B('even') - t0, 'happy']],
        { track: [[0, 1.4, CP2.y - 6.8, 147.0], [B('caught') - t0, 1.4, CP2.y - 7.6, 147.0]], extra: (t, p) => { if (t > B('caught') - t0) { p.rotZ = Math.sin(t * 2.5) * 0.08; } } }) } }); }
const HF2 = [1.4, CP2.y, CP2.z - 2.5], PF2 = [F2[0] + 1.3, CP2.y, F2[2] - 1.3];
shot(L(24), { frame: { on: ['hero', 'pip'], pad: 2, fov: 44 }, aperture: 0, bloom: 0.9, camEase: 'sin', cam: cam(B('pale2') - L(24), [[7, 104, 162], [-1, 103, 153]], [[6, 103.5, 161], [-1, 103, 153]], 46, 44),
  actors: { hero: A(HF2, yaw(HF2, F2), [{ t: 0, ...CHEER }], [[0, 'cheer']], { extra: cheerX }), pip: A(PF2, yaw(PF2, F2), [{ t: 0, ...idle, RightArm: [-1.55, 0.3, 0.25] }], [[0, 'happy']]) } });
shot(B('pale2'), { frame: { on: 'pip', yaw: 0.6, pad: 1.1, fov: 36 }, aperture: 0.0018, focus: 'pip', bloom: 0.5, camEase: 'sin', cam: cam(L(25) - B('pale2'), [[PF2[0] + 3.6, 104.0, PF2[2] - 3.4], [PF2[0] - 0.5, 103.8, PF2[2] + 0.4]], [[PF2[0] + 3.0, 103.9, PF2[2] - 2.9], [PF2[0] - 0.5, 103.9, PF2[2] + 0.4]], 38, 34),
  actors: { pip: A(PF2, yaw(PF2, F2), [{ t: 0, ...idle, RightArm: [-1.55, 0.3, 0.25] }, { t: 1.6, ...idle, RightArm: [-1.4, 0.3, 0.25], Head: [0.25, 0, 0] }], [[0, 'neutral'], [0.8, 'sad']], { extra: look }) } });

// ================= 25-30. STAGE 3: THE STORM =================
const HS = [0.3, PATH3.y, 172], PS = [-0.5, PATH3.y, 170];
shot(L(25), { frame: { on: ['hero', 'pip'], side: false, yaw: PI + 0.35, pitch: 0.25, pad: 5, fov: 50, bias: 0.3 }, set: 'storm', aperture: 0, wide: true, bloom: 0.7, camEase: 'sin', cam: cam(L(26) - L(25), [[7, 109, 158], [0, 104, 205]], [[5, 108, 162], [0, 104, 208]], 52, 50),
  actors: { hero: A(HS, 0, AWE, [[0, 'shocked']]), pip: A(PS, 0, SCARED, [[0, 'scared']]) } });
shot(L(26), { set: 'storm', aperture: 0, bloom: 0.7, camEase: 'sin', cam: cam(B('boltA') - L(26), [[-11, 104, 191], [0, 108, 201]], [[-10, 103, 195], [0, 107, 206]], 50, 50), actors: {} });
shot(B('boltA'), { frame: { on: ['hero', 'pip'], side: false, yaw: PI - 0.6, pitch: 0.3, pad: 7, fov: 52 }, set: 'storm', aperture: 0, wide: true, bloom: 0.9, camEase: 'sin', cam: cam(L(27) - B('boltA'), [[26, 114, 176], [0, 102, 214]], [[24, 113, 180], [0, 102, 216]], 52, 52), actors: { hero: A(HS, 0, SCARED, [[0, 'scared']]), pip: A(PS, 0, SCARED, [[0, 'scared']]) } });
shot(L(27), { frame: { on: ['hero', 'pip'], yawW: -1.9, side: false, pitch: 0.2, pad: 4, fov: 46 }, set: 'storm', aperture: 0, bloom: 0.7, camEase: 'sin', cam: cam(L(28) - L(27), [[-6.5, 103, 166], [0, 104, 177]], [[-6, 102.6, 167], [0, 103, 177]], 50, 50),
  actors: { hero: A(HS, 0, [{ t: 0, ...idle }, { t: B('smash') - L(27) + 0.1, ...SCARED }], [[0, 'determined'], [B('smash') - L(27), 'shocked']], { track: [[0, ...HS], [B('smash') - L(27), HS[0], HS[1], 174], [B('smash') - L(27) + 0.5, HS[0], HS[1], 172.5]] }),
    pip: A(PS, 0, [{ t: 0, ...idle }, { t: B('smash') - L(27) + 0.1, ...SCARED }], [[0, 'worried'], [B('smash') - L(27), 'scared']]) } });
const H3 = [0.3, PATH3.y, 181.5];
shot(L(28), { frame: { on: 'hero', yaw: 0.5, pitch: 0.15, pad: 1.4, fov: 38 }, bloomT: 4, set: 'storm', aperture: 0.0018, focus: 'hero', bloom: 0.6, camEase: 'sin', cam: cam(B('go') - L(28), [[-2.6, 104.6, 183.6], [0.3, 104.4, 181.5]], [[-2.2, 104.5, 183.2], [0.3, 104.5, 181.5]], 36, 30),
  actors: { hero: A(H3, 0, [{ t: 0, ...CROUCH, Head: [-0.4, 0, 0] }], [[0, 'determined']], { extra(t, p) { p.Head[1] = Math.sin(t * 1.9 * 1) * 0.3; } }), pip: A([-0.6, PATH3.y, 179.5], 0, CROUCH, [[0, 'scared']]) } });
{ const t0 = B('go'), ts = B('slid') - t0, tj = B('jumped') - t0, tm = B('missed') - t0;
  const tr = [[0, ...H3], [ts - 0.2, 0.3, PATH3.y, 184], [ts + 0.4, 0.3, PATH3.y, 189], [tj - 0.25, 0.3, PATH3.y, 197], [tj + 0.35, 0.3, PATH3.y, 203, 4.6], [tm, 0.3, PATH3.y, 214], [L(30) - t0, 0.3, PATH3.y, 220], [L(31) - t0, 0.3, PATH3.y, 228]];
  const hero3 = A([0, 0, 0], 0, [{ t: 0, ...idle }, { t: ts - 0.2, ...SLIDE }, { t: ts + 0.4, ...SLIDE }, { t: ts + 0.65, ...idle }, { t: tj - 0.2, ...TUCK }, { t: tj + 0.3, ...TUCK }, { t: tj + 0.5, ...idle }, { t: tm - 0.15, ...idle, Torso: [0.35, 0, 0] }, { t: tm + 0.2, ...idle, Torso: [0.3, 0, 0] }],
    [[0, 'determined'], [tm - 0.1, 'shocked'], [tm + 0.5, 'determined']], { track: tr, extra(t, p, i) { if ((t > 0.1 && t < ts - 0.25) || (t > ts + 0.6 && t < tj - 0.25) || t > tj + 0.5) runX(14, 0.75)(t, p, i); } });
  const pip3 = A([0, 0, 0], 0, [{ t: 0, ...idle }, { t: ts, ...SLIDE }, { t: ts + 0.6, ...SLIDE }, { t: ts + 0.85, ...idle }, { t: tj + 0.1, ...TUCK }, { t: tj + 0.6, ...TUCK }, { t: tj + 0.8, ...idle }], [[0, 'scared']],
    { track: tr.map(([t, x, y, z, e]) => [t + 0.25, x - 0.9, y, z - 2.2, e]), extra(t, p, i) { if ((t > 0.3 && t < ts) || (t > ts + 0.85 && t < tj + 0.05) || t > tj + 0.8) runX(14, 0.75)(t, p, i + 1); } });
  shot(t0, { frame: { on: ['hero', 'pip'], side: false, yaw: PI + 0.25, pitch: 0.75, pad: 4, fov: 46 }, set: 'storm', aperture: 0, bloom: 0.7, camEase: 'lin', cam: cam(tj - 0.3, [[-11, 103.5, 181], [0, 102.5, 185]], [[-11, 104, 193], [0, 102.5, 196]], 46, 46), actors: { hero: hero3, pip: pip3 } });
  shot(t0 + tj - 0.3, { frame: { on: 'hero', yaw: 0.35, pitch: 0.25, pad: 3, fov: 46 }, set: 'storm', aperture: 0, bloom: 0.7, camEase: 'lin', cam: cam(tm - tj - 0.2, [[11, 104, 196], [0, 103, 201]], [[11, 104, 207], [0, 103, 211]], 46, 46), actors: { hero: hero3, pip: pip3 } });
  shot(t0 + tm - 0.5, { frame: { on: 'hero', yaw: -0.4, pitch: 0.15, pad: 2.5, fov: 44 }, set: 'storm', aperture: 0.0016, focus: 'hero', bloom: 0.7, camEase: 'sin', cam: cam(L(30) - t0 - tm + 0.5, [[-1.6, 102.4, 219.5], [0.3, 104.6, 213.5]], [[-1.8, 102.6, 221], [0.3, 104.4, 215]], 46, 44), actors: { hero: hero3, pip: pip3 } });
  shot(L(30), { frame: { on: ['hero', 'pip'], side: false, yaw: 0.3, pitch: 0.15, pad: 3, fov: 48 }, set: 'storm', aperture: 0, bloom: 1.0, camEase: 'sin', shakeAmp: 1, cam: cam(L(31) - L(30), [[2.6, 104.5, 236], [0, 103, 215]], [[2.4, 104.2, 237], [0, 103, 215]], 50, 50), actors: { hero: hero3, pip: pip3 } }); }

// ================= 31-34. THE LAST CHECKPOINT: A CAGE =================
const HC = [0.8, CP3.y, 243.0], PC = [-1.6, CP3.y, 242.0];
shot(L(31), { frame: { on: ['hero', 'pip'], side: false, yaw: PI + 0.5, pitch: 0.25, pad: 2.5, fov: 44, bias: 0.8 }, aperture: 0.0014, focus: [F3[0], F3[1] + 9, F3[2]], bloom: 0.8, camEase: 'sin', cam: cam(L(32) - L(31), [[3.2, 104.5, 236.5], [-2.0, 108.6, 248]], [[2.2, 105.6, 239.5], [-2.6, 109.0, 248]], 42, 38),
  actors: { hero: A(HC, yaw(HC, F3), [{ t: 0, ...idle }, { t: 0.6, ...idle, RightArm: [-1.6, 0, -0.1] }, { t: 1.2, ...idle, RightArm: [-1.3, 0, -0.1], Head: [-0.55, 0, 0] }, { t: 2.0, ...AWE, Head: [-0.7, 0, 0] }], [[0, 'curious'], [1.6, 'shocked']]),
    pip: A(PC, yaw(PC, F3), [{ t: 0, ...idle, Head: [-0.4, 0, 0] }], [[0, 'worried']]) } });
shot(L(32), { aperture: 0, bloom: 0.5, camEase: 'in', cam: cam(B('cage') - L(32) - 0.05, [[0.6, 108.2, 241.5], [-2.0, 109.0, 248]], [[-1.5, 109.0, 247.4], [-2.2, 109.0, 248.6]], 40, 30), actors: {} });
shot(B('cage') - 0.05, { set: 'cage', aperture: 0, bloom: 0.9, fadeIn: 0.35, camEase: 'sin', cam: cam(L(33) - B('cage') + 0.05, [C(26, 11, 10), C(0, 6, 0)], [C(23, 9, 8), C(0, 6, 0)], 46, 44), actors: {} });
shot(L(33), { set: 'cage', aperture: 0.0016, focus: C(9.5, 5, -3), bloom: 0.9, camEase: 'sin', cam: cam(B('everyP') - L(33), [C(17.5, 6.8, -9), C(9, 5, -2)], [C(17.0, 6.0, -4), C(9.5, 4.6, 2)], 40, 38), actors: {} });
shot(B('everyP'), { set: 'cage', aperture: 0, bloom: 0.9, camEase: 'sin', cam: cam(L(34) - B('everyP'), [C(8, 12, 10), C(0, 3, 0)], [C(6, 13, 8), C(0, 3, 0)], 60, 58), actors: {} });
shot(L(34), { set: 'cage', aperture: 0.0016, focus: C(5, 6, 0), bloom: 1.1, camEase: 'sin', cam: cam(B('feeding') - L(34), [C(11, 4.5, -4), C(4.6, 7, 0)], [C(10, 7, -3), C(4.6, 14, 0)], 44, 46), actors: {} });
shot(B('feeding'), { frame: { on: ['hero', 'pip'], pad: 1.6, fov: 40 }, aperture: 0.0016, focus: 'pip', bloom: 0.7, camEase: 'sin', cam: cam(L(35) - B('feeding'), [[HC[0] - 6.0, 104.0, HC[2] + 5.0], [-0.4, 103.4, 242.5]], [[HC[0] - 5.2, 103.8, HC[2] + 4.4], [-0.4, 103.2, 242.5]], 40, 36),
  actors: { hero: A(HC, -2.3, [{ t: 0, ...idle, LeftArm: [-1.4, 0, -0.2], RightArm: [-1.4, 0, 0.2], Head: [0.5, 0, 0] }], [[0, 'shocked']]),
    pip: A(PC, -2.5, [{ t: 0, ...idle, LeftArm: [-1.5, 0, -0.3], RightArm: [-1.5, 0, 0.3], Head: [0.55, 0, 0] }], [[0, 'scared']]) } });

// ================= 35-37. THE KEEPER'S TRUE FORM =================
const KC = [3.4, CP3.y, 236.5], kToKids = yaw(KC, [-0.4, 0, 242.5]);
shot(L(35), { aperture: 0.0016, focus: 'keeper', camEase: 'sin', cam: cam(L(36) - L(35), [[1.2, 104.0, 242.4], [3.4, 103.0, 236.5]], [[1.5, 103.8, 241.6], [3.4, 103.1, 236.5]], 36, 32),
  actors: { keeper: keeper(KC, kToKids, [{ t: 0, LeftArm: [-0.3, 0, 0.5], RightArm: [-0.6, 0, -0.3] }, { t: 1.6, LeftArm: [0, 0, 0.1], RightArm: [-0.4, 0, -0.1], Head: [0.25, 0, 0] }], [[0, 'happy'], [B('stopS') - L(35) + 0.2, 'neutral'], [B('stopS') - L(35) + 1.2, 'keeperGrin']]) } });
shot(L(36), { aperture: 0.0014, focus: 'keeper', bloom: 0.8, camEase: 'sin', cam: cam(B('fuel') - L(36), [[2.0, 101.8, 240.8], [3.6, 103.2, 236.8]], [[2.4, 101.6, 240.0], [3.6, 103.4, 236.8]], 40, 36),
  actors: { keeper: keeper(KC, kToKids, [{ t: 0, RightArm: [-0.4, 0, -0.1], Head: [0.2, 0, 0] }, { t: 1.5, RightArm: [-1.2, 0, 0.2], Head: [0.1, 0.2, 0] }, { t: 3.0, RightArm: [-1.5, 0, -0.1], LeftArm: [-0.2, 0, 0.6], Head: [-0.1, 0, 0] }], [[0, 'keeperGrin'], [2.5, 'emperor']], { extra: (t, p) => { p.Head[2] = Math.sin(t * 2) * 0.08; } }) } });
shot(B('fuel'), { frame: { on: ['keeper', 'hero', 'pip'], pad: 1.5, fov: 44 }, aperture: 0.0012, focus: 'keeper', bloom: 0.8, camEase: 'sin', cam: cam(L(37) - B('fuel'), [[-2.6, 102.5, 245.5], [2.6, 103.6, 237.5]], [[-2.2, 102.3, 244.8], [2.8, 103.8, 237.5]], 44, 42),
  actors: { hero: A(HC, yaw(HC, KC), SCARED, [[0, 'scared']]), pip: A(PC, yaw(PC, KC), SCARED, [[0, 'scared']]),
    keeper: keeper(KC, kToKids, [{ t: 0, LeftArm: [-0.5, 0, 1.0], RightArm: [-1.5, 0, -0.1] }, { t: 1.0, LeftArm: [-0.5, 0, 1.2], RightArm: [-1.8, 0, -0.2], Torso: [0.15, 0, 0] }], [[0, 'keeperGrin']], { track: [[0, ...KC], [1.2, KC[0] - 0.6, KC[1], KC[2] + 0.8]] }) } });
const stretchSc = (t0) => (lt) => { const k = ease.back(clamp01((lt - t0) / 1.1)); return [0.82 * (1 - 0.32 * k), 0.82 * (1 + 1.4 * k), 0.82 * (1 - 0.32 * k)]; };
const MON = { LeftArm: [-1.0, 0, 0.9], RightArm: [-1.6, 0, -0.4], Head: [0.2, 0, 0], Torso: [0.15, 0, 0] };
shot(L(37), { aperture: 0.0012, focus: 'keeper', bloom: 1.0, camEase: 'sin', shakeAmp: 0.4, cam: cam(B('stretch') - L(37), [[1.0, 104.6, 240.2], [2.8, 104.8, 237.2]], [[0.8, 104.2, 241.0], [2.8, 105.4, 237.2]], 36, 40),
  actors: { keeper: keeper([KC[0] - 0.6, KC[1], KC[2] + 0.8], kToKids, [{ t: 0, RightArm: [-1.6, 0, -0.1], LeftArm: [-0.4, 0, 0.6] }, { t: 1.0, ...MON }], [[0, 'keeperGrin'], [B('split') - L(37) + 0.1, 'emperor']], { hatSplit: B('split') - L(37) }) } });
shot(B('stretch'), { frame: { on: ['keeper', 'hero', 'pip'], pad: 2, fov: 48, bias: 0.7 }, aperture: 0, bloom: 1.0, camEase: 'sin', shakeAmp: 0.6, cam: cam(L(38) - B('stretch'), [[-3.6, 101.2, 247.5], [2.6, 106, 237.5]], [[-4.6, 101.0, 249.5], [2.6, 108, 237.5]], 50, 56),
  actors: { hero: A(HC, yaw(HC, KC), SCARED, [[0, 'scared']]), pip: A(PC, yaw(PC, KC), SCARED, [[0, 'scared']]),
    keeper: keeper([KC[0] - 0.6, KC[1], KC[2] + 0.8], kToKids, [{ t: 0, ...MON }, { t: 1.5, ...MON, LeftArm: [-1.4, 0, 1.2], RightArm: [-2.0, 0, -0.6] }], [[0, 'emperor']], { hatSplit: -5, scale: stretchSc(0), flags: B('flagsB') - B('stretch'), claws: true }) } });

// ================= 38-39. THE COURSE FALLS APART =================
const KM = [KC[0] - 0.6, KC[1], KC[2] + 0.8];
const monster = (extra = {}) => keeper(KM, kToKids, [{ t: 0, ...MON }], [[0, 'emperor']], { hatSplit: -5, scale: () => [0.82 * 0.68, 0.82 * 2.4, 0.82 * 0.68], flags: -5, claws: true, ...extra });
shot(L(38), { frame: { on: 'keeper', yaw: -0.6, pitch: 0.25, pad: 3.5, fov: 50, bias: 0.6 }, aperture: 0, bloom: 1.0, camEase: 'sin', shakeAmp: 0.8, cam: cam(B('apart') - L(38), [[12, 104, 248], [2, 110, 238]], [[11, 105, 250], [2, 110, 238]], 52, 52),
  actors: { keeper: monster({ keys: [{ t: 0, ...MON, RightArm: [-2.9, 0, -0.6] }, { t: 0.4, ...MON, RightArm: [-2.9, 0, -0.9] }, { t: 0.75, ...MON, RightArm: [-0.4, 0, 0.9], Torso: [0.3, 0.4, 0] }, { t: 2, ...MON, RightArm: [-0.6, 0, 0.8] }] }),
    hero: A(HC, yaw(HC, KC), SCARED, [[0, 'scared']]), pip: A(PC, yaw(PC, KC), SCARED, [[0, 'scared']]) } });
shot(B('apart'), { aperture: 0, wide: true, bloom: 0.8, camEase: 'sin', shakeAmp: 1, cam: cam(L(39) - B('apart'), [[30, 132, 236], [0, 88, 130]], [[28, 128, 242], [0, 80, 120]], 56, 58), actors: { keeper: monster(), hero: A(HC, PI, SCARED, [[0, 'scared']]), pip: A(PC, PI, SCARED, [[0, 'scared']]) } });
shot(L(39), { frame: { on: ['pip', 'hero'], pad: 1.5, fov: 40 }, aperture: 0.0016, focus: 'pip', bloom: 0.8, camEase: 'sin', shakeAmp: 0.6, cam: cam(L(40) - L(39), [[-1.6, 104.0, 247.6], [-1.6, 104.2, 242]], [[-1.6, 103.4, 247.0], [-1.6, 104.6, 242]], 38, 36),
  actors: { pip: A(PC, 0, [{ t: 0, ...SCARED }, { t: 0.4, ...POINTUP }], [[0, 'scared']], { extra: (t, p) => { p.Head[1] = Math.sin(t * 9) * 0.06; } }), hero: A(HC, 0.3, SCARED, [[0, 'shocked']]) } });

// ================= 40-43. UP THE LAST TOWER =================
// runners climb the spiral; steps crumble right behind them (setup)
const climb = (t0, y0, rate, lag = 0) => { const tr = []; for (let k = 0; k <= 36; k++) { const dt = k * 0.25, y = y0 + (dt - lag) * rate; const [x, yy, z] = spiralAt(Math.max(STEP0, y)); tr.push([t0 + dt, x, yy, z]); } return tr; };
const tangent = (y) => { const a = (y - STEP0) * 0.22; return Math.atan2(-Math.sin(a), Math.cos(a)) + 0; };
const runner = (tr, faces, extra = {}) => A([0, 0, 0], (lt) => { const p0 = sampleT(tr, lt), p1 = sampleT(tr, lt + 0.1); return Math.atan2(p1[0] - p0[0], p1[2] - p0[2]); }, [{ t: 0, ...idle }], faces, { track: tr, extra: runX(15, 0.85), ...extra });
function sampleT(tr, t) { if (t <= tr[0][0]) return tr[0].slice(1); for (let i = 1; i < tr.length; i++) if (t <= tr[i][0]) { const u = (t - tr[i - 1][0]) / (tr[i][0] - tr[i - 1][0]); return tr[i].slice(1, 4).map((v, j) => lerp(tr[i - 1][j + 1], v, u)); } return tr[tr.length - 1].slice(1); }
const Y40 = 262, RATE = 3.3;
const heroClimb = (t0) => climb(L(40) - t0, Y40 + 4, RATE), pipClimb = (t0) => climb(L(40) - t0, Y40 + 1.5, RATE);
export const CLIMB = { t0: L(40), y0: Y40, rate: RATE };
{ const yA = Y40 + 7, [cx, cy, cz, ca] = spiralAt(yA);
  shot(L(40), { aperture: 0, bloom: 0.8, camEase: 'sin', shakeAmp: 0.4, cam: cam(L(41) - L(40), [[TOWER.x + Math.cos(ca + 0.5) * 34, cy + 3, TOWER.z + Math.sin(ca + 0.5) * 34], [TOWER.x + Math.cos(ca) * 15, cy - 1, TOWER.z + Math.sin(ca) * 15]],
    [[TOWER.x + Math.cos(ca + 0.9) * 32, cy + 8, TOWER.z + Math.sin(ca + 0.9) * 32], [TOWER.x + Math.cos(ca + 0.5) * 15, cy + 4, TOWER.z + Math.sin(ca + 0.5) * 15]], 50, 50),
    actors: { hero: runner(heroClimb(L(40)), [[0, 'determined']]), pip: runner(pipClimb(L(40)), [[0, 'scared']]) } }); }
{ const t0 = L(41), yB = Y40 + 4 + (t0 - L(40)) * RATE + 5, [cx, cy, cz, ca] = spiralAt(yB);
  const kTr = climb(L(40) - t0, Y40 - 2.5, RATE).map(([t, x, y, z]) => [t, x, y + 1.5, z]);
  shot(t0, { aperture: 0, bloom: 0.9, camEase: 'sin', shakeAmp: 0.5, cam: cam(L(42) - t0, [[TOWER.x + Math.cos(ca + 0.25) * 26, cy + 6, TOWER.z + Math.sin(ca + 0.25) * 26], [TOWER.x + Math.cos(ca - 0.45) * 17, cy - 5, TOWER.z + Math.sin(ca - 0.45) * 17]],
    [[TOWER.x + Math.cos(ca + 0.45) * 25, cy + 9, TOWER.z + Math.sin(ca + 0.45) * 25], [TOWER.x + Math.cos(ca - 0.2) * 17, cy - 2, TOWER.z + Math.sin(ca - 0.2) * 17]], 50, 50),
    actors: { hero: runner(heroClimb(t0), [[0, 'scared']]), pip: runner(pipClimb(t0), [[0, 'scared']]),
      keeper: { ...monster(), track: kTr, rotY: (lt) => { const p0 = sampleT(kTr, lt), p1 = sampleT(kTr, lt + 0.1); return Math.atan2(p1[0] - p0[0], p1[2] - p0[2]); }, keys: [{ t: 0, ...MON, LeftArm: [-1.8, 0, 0.3], RightArm: [-1.8, 0, -0.3] }],
        extra: (t, p) => { p.LeftArm[0] += Math.sin(t * 5) * 0.4; p.RightArm[0] -= Math.sin(t * 5) * 0.4; walkX(6)(t, p, 0); } } } }); }
// 42: the jump to the top
const TOP = [TOWER.x, TOWER.top, TOWER.z], POLE = [TOWER.x - 0.9, TOWER.top, TOWER.z - 0.4];
{ const t0 = L(42), tj = B('jumpF') - t0, tw = B('wrap') - t0, tp = B('pull') - t0;
  const yStart = Y40 + 4 + (t0 - L(40)) * RATE, s0 = spiralAt(Math.min(TOWER.top - 2, yStart));
  const heroTop = A([0, 0, 0], yaw(s0, POLE), [{ t: 0, ...idle }, { t: tj, ...TUCK }, { t: tw - 0.05, ...idle, LeftArm: [-1.6, 0, -0.35], RightArm: [-1.6, 0, 0.35] }, { t: tp, ...idle, LeftArm: [-1.65, 0, -0.35], RightArm: [-1.65, 0, 0.35], Torso: [-0.1, 0, 0] },
    { t: tp + 0.5, ...idle, LeftArm: [-3.0, 0, -0.2], RightArm: [-3.0, 0, 0.2], Torso: [-0.25, 0, 0], Head: [-0.4, 0, 0] }], [[0, 'determined'], [tw, 'fierce'], [tp + 0.3, 'cheer']],
    { track: [[0, ...s0], [tj, ...s0], [tj + 0.9, POLE[0], POLE[1], POLE[2] + 1.6, 3.5], [10, POLE[0], POLE[1], POLE[2] + 1.6]], extra(t, p, i) { if (t < tj - 0.1) runX(15, 0.8)(t, p, i); } });
  const heroTop2 = { ...heroTop, rotY: PI, prop: 'mflag', propFrom: tp + 0.12, propArm: 'RightArm', propRot: [0, 0, 0] };
  shot(t0, { frame: { on: 'hero', yawW: 2.4, pitch: 0.35, pad: 4, fov: 48 }, bloomT: 4, aperture: 0, bloom: 1.1, camEase: 'sin', cam: cam(tw - 0.2, [[TOWER.x + 16, TOWER.top + 5, TOWER.z - 18], [TOWER.x, TOWER.top + 4, TOWER.z]], [[TOWER.x + 13, TOWER.top + 6, TOWER.z - 15], [TOWER.x, TOWER.top + 5, TOWER.z]], 50, 48),
    actors: { hero: { ...heroTop, rotY: (lt) => lt < tj ? yaw(s0, POLE) : PI } } });
  shot(t0 + tw - 0.2, { frame: { on: 'hero', yaw: 0.6, pitch: 0.35, pad: 1.8, fov: 42 }, bloomT: 4, aperture: 0.0016, focus: 'hero', bloom: 1.2, camEase: 'sin', cam: cam(tp - tw + 0.2, [[POLE[0] + 1.8, POLE[1] + 4.6, POLE[2] - 3.8], [POLE[0], POLE[1] + 4.6, POLE[2] + 1]], [[POLE[0] + 1.6, POLE[1] + 4.2, POLE[2] - 3.4], [POLE[0], POLE[1] + 4.4, POLE[2] + 1]], 40, 36),
    actors: { hero: { ...heroTop, rotY: PI, keys: heroTop.keys.map(k => ({ ...k, t: k.t - tw + 0.2 })), faces: heroTop.faces.map(([t, f]) => [t - tw + 0.2, f]), track: heroTop.track.map(([t, ...r]) => [t - tw + 0.2, ...r]) } } });
  shot(t0 + tp, { aperture: 0, bloom: 1.4, camEase: 'sin', shakeAmp: 0.6, cam: cam(L(43) - t0 - tp, [[POLE[0] + 3.5, POLE[1] + 1.2, POLE[2] - 7.5], [POLE[0], POLE[1] + 6, POLE[2] + 1.6]], [[POLE[0] + 4, POLE[1] + 0.8, POLE[2] - 8.5], [POLE[0], POLE[1] + 7, POLE[2] + 1.6]], 50, 52),
    actors: { hero: { ...heroTop2, keys: heroTop.keys.map(k => ({ ...k, t: k.t - tp })), faces: [[0, 'fierce'], [0.3, 'cheer']], propFrom: 0.12, track: [[0, POLE[0], POLE[1], POLE[2] + 1.6]] } } });
  const heroHold = { ...heroTop2, track: [[0, POLE[0], POLE[1], POLE[2] + 1.6]], keys: [{ t: 0, ...idle, LeftArm: [-3.0, 0, -0.2], RightArm: [-3.0, 0, 0.2], Torso: [-0.2, 0, 0], Head: [-0.3, 0, 0] }], faces: [[0, 'cheer']], propFrom: 0, extra: cheerX };
  // 43: "No! Not the master flag!"
  const KT = [TOWER.x + 6, TOWER.top, TOWER.z + 6.5];
  shot(L(43), { aperture: 0.0012, focus: 'keeper', bloom: 1.1, camEase: 'sin', shakeAmp: 0.5, cam: cam(L(44) - L(43), [[TOWER.x - 2, TOWER.top + 6, TOWER.z - 4], [KT[0], KT[1] + 8, KT[2]]], [[TOWER.x - 1.4, TOWER.top + 6.5, TOWER.z - 3], [KT[0], KT[1] + 8.5, KT[2]]], 44, 40),
    actors: { keeper: monster({ pos: KT, rotY: yaw(KT, POLE), keys: [{ t: 0, ...MON, LeftArm: [-2.2, 0, 0.6], RightArm: [-2.2, 0, -0.6], Head: [-0.2, 0, 0] }], faces: [[0, 'keeperMad']], shudder: 0.05 }), hero: { ...heroHold } } });
  // ================= 44-46. EVERY CAGE BURSTS =================
  shot(L(44), { aperture: 0, wide: true, bloom: 1.2, camEase: 'sin', shakeAmp: 0.6, cam: cam(L(45) - L(44), [[72, 238, 262], [0, 225, 330]], [[66, 250, 258], [0, 240, 330]], 56, 58), actors: {} });
  const crowdFly = (k, from, to, t0f, dur, faces = [[0, 'cheer']]) => A(from, yaw(from, to) + PI, [{ t: 0, ...CHEER }], faces, { idx: k, track: [[0, ...from], [t0f, ...from], [t0f + dur, ...to, 'out']], extra: (t, p, i) => { cheerX(t, p, i); p.rotZ = Math.sin(t * 3 + i) * 0.3; } });
  const fly = {}; for (let k = 0; k < 8; k++) { const a = k / 8 * 2 * PI, r = 9 + (k % 3) * 2.5; const from = [TOP[0] + Math.cos(a) * 18, TOP[1] - 30 - k * 2, TOP[2] + Math.sin(a) * 18], to = [TOP[0] + Math.cos(a + 0.5) * r, TOP[1] + 8 + (k % 4) * 3, TOP[2] + Math.sin(a + 0.5) * r];
    fly['crowd' + k] = crowdFly(k, from, to, 0.1 * k, 1.6); }
  shot(L(45), { aperture: 0, wide: true, bloom: 1.3, camEase: 'sin', cam: cam(B('colors') - L(45), [[TOWER.x + 40, TOWER.top + 10, TOWER.z - 40], [TOWER.x, TOWER.top + 18, TOWER.z]], [[TOWER.x + 34, TOWER.top + 14, TOWER.z - 34], [TOWER.x, TOWER.top + 22, TOWER.z]], 56, 56), actors: { ...fly, hero: { ...heroHold } } });
  const near = {}; for (let k = 8; k < 14; k++) { const a = PI * 1.3 + (k - 8) * 0.35; const from = [TOP[0] + Math.cos(a) * 12, TOP[1] - 16, TOP[2] + Math.sin(a) * 12], to = [TOP[0] + Math.cos(a) * 9, TOP[1] + 5 + (k % 3) * 2, TOP[2] + Math.sin(a) * 9];
    near['crowd' + k] = crowdFly(k, from, to, (k - 8) * 0.12, 1.2, [[0, 'laughcry'], [1.2, 'cheer']]); }
  shot(B('colors'), { frame: { on: ['crowd9', 'crowd10', 'crowd11'], pad: 2, fov: 48 }, aperture: 0.0012, focus: 'crowd9', bloom: 1.1, camEase: 'sin', cam: cam(L(46) - B('colors'), [[TOP[0] + 3, TOP[1] + 9, TOP[2] - 14], [TOP[0] - 4, TOP[1] + 6, TOP[2] - 5]], [[TOP[0] + 2, TOP[1] + 9.5, TOP[2] - 12], [TOP[0] - 4, TOP[1] + 7, TOP[2] - 5]], 50, 48), actors: { ...near } });
  // 46: the Keeper shrinks to a paper flag
  const tsA = B('shrink') - L(46), tpp = B('paper') - L(46);
  shot(L(46), { aperture: 0.0012, focus: 'keeper', bloom: 1.0, camEase: 'sin', paper: { from: [KT[0], KT[1] + 0.2, KT[2]], t0: B('paper') + 0.35 }, cam: cam(L(47) - L(46), [[KT[0] - 7, KT[1] + 4.5, KT[2] - 7], [KT[0], KT[1] + 3, KT[2]]], [[KT[0] - 5, KT[1] + 2.2, KT[2] - 5], [KT[0] + 2, KT[1] + 3, KT[2] - 1]], 44, 44),
    actors: { keeper: monster({ pos: KT, rotY: yaw(KT, [KT[0] - 7, 0, KT[2] - 7]), keys: [{ t: 0, ...MON, LeftArm: [-2.2, 0, 0.6], RightArm: [-2.2, 0, -0.6] }], faces: [[0, 'keeperMad'], [tsA, 'scared']], shudder: 0.04,
      scale: (lt) => { const k = ease.io(clamp01((lt - tsA + 0.2) / (tpp + 0.4 - tsA))); const s = lerp(1, 0.001, k); return [0.82 * 0.68 * s, 0.82 * 2.4 * s * lerp(1, 0.4, k), 0.82 * 0.68 * s]; } }) } });
  // ================= 47-48. THE OBBY COLLAPSES, PARACHUTES =================
  shot(L(47), { aperture: 0, wide: true, bloom: 1.0, camEase: 'sin', shakeAmp: 0.4, cam: cam(B('chute') - L(47), [[150, 180, 180], [0, 200, 330]], [[160, 170, 170], [0, 140, 330]], 56, 58), actors: {} });
  const chuteDrift = (k, base, extra = {}) => A(base, 0.3 * k, [{ t: 0, ...idle, LeftArm: [-2.7, 0, 0.35], RightArm: [-2.7, 0, -0.35], LeftLeg: [-0.2, 0, 0.05], RightLeg: [0.15, 0, -0.05] }], [[0, k % 2 ? 'cheer' : 'happy']],
    { idx: k, chute: { from: 0 }, track: [[0, ...base], [10, base[0] + 2, base[1] - 12, base[2] + 3]], extra: (t, p, i) => { p.LeftLeg[0] += Math.sin(t * 2 + i) * 0.3; p.RightLeg[0] -= Math.sin(t * 2 + i) * 0.3; p.rotZ = Math.sin(t * 1.2 + i) * 0.1; }, ...extra });
  const CH = [40, 190, 280];
  const chuters = {}; for (let k = 0; k < 9; k++) chuters['crowd' + k] = chuteDrift(k, [CH[0] + (k % 3 - 1) * 14 + (k * 7 % 5), CH[1] + Math.floor(k / 3) * 9 - (k % 2) * 4, CH[2] + (Math.floor(k / 3) - 1) * 12 + (k % 3) * 2]);
  shot(B('chute'), { aperture: 0, bloom: 1.0, camEase: 'sin', cam: cam(L(48) - B('chute'), [[CH[0] - 30, CH[1] + 6, CH[2] - 22], [CH[0], CH[1] + 2, CH[2]]], [[CH[0] - 28, CH[1] + 2, CH[2] - 20], [CH[0], CH[1] - 2, CH[2]]], 54, 54), actors: { ...chuters } });
  const HP2 = [CH[0] - 20, CH[1] - 10, CH[2] - 12], PP2 = [HP2[0] + 4.5, HP2[1] + 0.8, HP2[2] + 1.5];
  shot(L(48), { aperture: 0.0012, focus: 'pip', bloom: 1.0, camEase: 'sin', cam: cam(L(49) - L(48), [[HP2[0] - 3, HP2[1] + 5.5, HP2[2] - 13], [HP2[0] + 2.4, HP2[1] + 4.5, HP2[2]]], [[HP2[0] - 2, HP2[1] + 2.5, HP2[2] - 12], [HP2[0] + 2.4, HP2[1] + 1.5, HP2[2]]], 46, 46),
    actors: { hero: chuteDrift(0, HP2, { rotY: -0.2, faces: [[0, 'happy']], track: [[0, ...HP2], [4, HP2[0], HP2[1] - 3.2, HP2[2]]] }),
      pip: chuteDrift(1, PP2, { rotY: -0.5, pale: 0, faces: [[0, 'cheer'], [B('grin') - L(48), 'laughcry']], keys: [{ t: 0, ...idle, LeftArm: [-2.7, 0, 0.35], RightArm: [-2.7, 0, -0.35] }, { t: B('grin') - L(48), ...idle, LeftArm: [-2.7, 0, 0.35], RightArm: [-1.0, 0, -1.2] }], track: [[0, ...PP2], [4, PP2[0], PP2[1] - 3.2, PP2[2]]] }) } }); }

// ================= 49-51. BACK IN THE BEDROOM =================
const BED = R(-7, 3.1, 3);
{ const t0 = L(49), tl = 0.6;
  shot(t0, { set: 'room', tilesBack: true, screen: 'off', aperture: 0, camEase: 'sin', shakeAmp: 0.4, cam: cam(Wd(49, 'my') - t0, [R(3.8, 7.8, 8.6), R(-1.5, 4.5, 3.5)], [R(3.4, 7.6, 8.4), R(-1.5, 4.6, 3.5)], 60, 58),
    actors: { hero: A(CHAIR, PI * 0, [{ t: 0, ...FALL }, { t: tl, ...SIT }, { t: tl + 0.8, ...SIT, LeftArm: [-0.6, 0, 0.5], RightArm: [-0.6, 0, -0.5] }], [[0, 'shocked'], [tl + 0.3, 'happy']], { track: [[0, CHAIR[0], CHAIR[1] + 11, CHAIR[2]], [tl, ...CHAIR, 'in']] }),
      pip: A(BED, -0.8, [{ t: 0, ...FALL }, { t: tl + 0.15, ...SIT, LeftArm: [-0.2, 0, 0.6], RightArm: [-0.2, 0, -0.6] }], [[0, 'shocked'], [tl + 0.4, 'laughcry']], { pale: 0, track: [[0, BED[0], BED[1] + 9, BED[2]], [tl + 0.15, BED[0], BED[1] - 0.6, BED[2], 'in'], [tl + 0.45, BED[0], BED[1] + 0.3, BED[2], 'out'], [tl + 0.75, BED[0], BED[1] - 0.6, BED[2], 'in']] }) } });
  shot(Wd(49, 'my'), { set: 'room', tilesBack: true, screen: 'victory', screenT0: Wd(49, 'one'), aperture: 0.0016, focus: R(2, 7, 9.6), camEase: 'sin', cam: cam(L(50) - Wd(49, 'my'), [R(4.6, 10.2, -0.5), R(2, 7.0, 9.6)], [R(3.8, 9.4, 1.5), R(2, 7.0, 9.6)], 42, 38),
    actors: { hero: A(CHAIR, 0, [{ t: 0, ...SIT, Head: [-0.15, 0, 0], LeftArm: [-0.4, 0, 0.3], RightArm: [-0.4, 0, -0.3] }], [[0, 'shocked']]), pip: A(R(-0.8, 0, 3.5), 0.4, idle, [[0, 'happy']], { pale: 0 }) } });
  shot(L(50), { set: 'room', tilesBack: true, screen: 'victory', screenT0: Wd(49, 'one'), aperture: 0, bloom: 1.0, camEase: 'sin', cam: cam(L(51) - L(50), [R(2, 7.0, 2.4), R(2, 7.0, 9.8)], [R(2, 7.0, 3.2), R(2, 7.0, 9.8)], 46, 46), actors: {} });
  shot(L(51), { set: 'room', tilesBack: true, screen: 'victory', screenT0: Wd(49, 'one'), aperture: 0.0016, focus: R(2, 7, 9.6), camEase: 'sin', cam: cam(B('goneI') - L(51), [R(4.4, 10.0, 0.5), R(2, 7.0, 9.6)], [R(3.8, 9.4, 2.0), R(2, 7.0, 9.6)], 40, 38),
    actors: { hero: A(CHAIR, 0, [{ t: 0, ...SIT, LeftArm: [-0.4, 0, 0.3], RightArm: [-0.4, 0, -0.3] }], [[0, 'happy']]), pip: A(R(-0.8, 0, 3.5), 0.4, idle, [[0, 'happy']], { pale: 0 }) } });
  shot(B('goneI'), { frame: { on: ['hero', 'pip'], yawW: PI, side: false, pad: 1.8, fov: 48, pitch: 0.12 }, exposure: 1.5, set: 'room', tilesBack: true, screen: 'gone', aperture: 0.0012, focus: 'hero', camEase: 'sin', cam: cam(DURATION - B('goneI'), [R(-1.0, 8.0, 12.5 - 4.5), R(1.0, 5.6, 4.0)], [R(-3.5, 10.5, 9.0 - 2), R(0.6, 5.0, 3.2)], 50, 56),
    actors: { hero: A(R(4.4, 0, 1.6), PI + 0.25, [{ t: 0, ...idle }, { t: 0.6, ...idle, RightArm: [-2.6, 0, -0.6] }, { t: 0.9, ...idle, RightArm: [-2.2, 0.6, -0.2] }, { t: 1.4, ...CHEER }], [[0, 'happy'], [0.9, 'cheer']], { extra: (t, p, i) => { if (t > 1.4) cheerX(t, p, i); } }),
      pip: A(R(-0.6, 0, 1.6), PI - 0.25, [{ t: 0, ...idle }, { t: 0.6, ...idle, LeftArm: [-2.6, 0, 0.6] }, { t: 0.9, ...idle, LeftArm: [-2.2, -0.6, 0.2] }, { t: 1.4, ...CHEER }], [[0, 'happy'], [0.9, 'laughcry']], { pale: 0, extra: (t, p, i) => { if (t > 1.4) cheerX(t, p, i + 1); } }) } }); }

// ---------------- timing for the world and effects ----------------
export function palePip(t) {
  return Math.min(0.75, 0.3 * ramp(t, B('touch1') + 0.4, B('pale1') + 0.4) + 0.45 * ramp(t, B('pale2') - 0.2, B('drain') + 0.6)) * (1 - ramp(t, B('colors') - 0.4, B('colors') + 1.0));
}
export function flagState(t, world) {
  const F = world.CPF;
  F.cp0.bright = bump(t, B('pop') - 0.2, B('pop') + 1.2) * 0.8;
  F.cp1.bright = Math.max(bump(t, B('ding1') - 0.1, B('ding1') + 1.2) * 0.6, ramp(t, B('touch1') + 0.2, B('bright') + 0.2) * 1.0);
  F.cp2.bright = Math.max(bump(t, B('ding2') - 0.1, B('ding2') + 1.2) * 0.6, ramp(t, B('pale2'), B('drain') + 0.4) * 1.2);
  F.cp3.bright = ramp(t, B('looked') - 0.3, B('looked') + 0.4) * 0.8; F.cp3.open = ramp(t, B('looked') - 0.2, B('looked') + 0.6);
  // every flag (the mini flags on the tower too) blazes when the cages burst
  const bk = bump(t, B('burst') - 0.1, B('burst') + 0.9); if (bk > 0) world.FLAGS.forEach(f => { f.bright = Math.max(f.bright, bk * 2); });
}
export function setup(world, fx) {
  const LZ = world.LASER;
  LZ[0].tc = B('j1'); LZ[1].tc = B('duck'); LZ[2].tc = B('j2'); LZ[3].tc = B('slice'); LZ[4].tc = 3.1;
  LZ.forEach(l => { l.w = 2.2; });
  // glass: hero lands -> it cracks -> it shatters (both kids use it, so the later one counts)
  const land = {}; for (const [t, i] of HG) if (i >= 0 && i < 9) land[i] = Math.max(land[i] ?? 0, t + 0.3);
  for (const [t, i] of PG) if (i >= 0 && i < 9) land[i] = Math.max(land[i] ?? 0, t + 0.3);
  world.GL.forEach((g, i) => { const tl = land[i] ?? 1e9; g.tCrack = tl + 0.05; g.tBreak = tl + 0.75; });
  world.GL[0].tCrack = B('cracked') - 0.05; world.GL[0].tBreak = B('vanish');
  world.GL[8].tCrack = B('gone') - 0.35; world.GL[8].tBreak = B('gone');
  // hammers: the slam, then three swings timed to the slide, the jump and the near miss
  const HM = world.HAM; HM[0].tSlam = B('smash') - 0.22;
  HM[1].tc = B('slid') + 0.05; HM[2].tc = B('jumped') + 0.25; HM[3].tc = B('missed') - 0.02;
  HM.forEach((h, i) => { if (!h.slam) { h.w = 2.0; h.A = 1.15; } });
  // lightning: ambient bolts all through the storm + the two in the script
  const bolts = []; for (let t = L(25) + 0.6, k = 0; t < L(31); t += 2.3 + (k % 3) * 0.6, k++) { const a = k * 2.1; bolts.push([t, [Math.cos(a) * 60, 160, 205 + Math.sin(a) * 60], [Math.cos(a) * 40, 20, 205 + Math.sin(a) * 50], k + 3]); }
  bolts.push([B('boltA'), [8, 160, 230], [0, PATH3.y, 222], 101]); bolts.push([B('boltB') + 0.1, [-6, 160, 205], [0, PATH3.y, 214], 102]);
  bolts.forEach(([t, a, b, s]) => fx.bolt(t, a, b, s));
  BOLT_T.push(...bolts.map(b => [b[0], b[3] > 100 ? 1 : 0.35]));
  fx.puff(B('boltB') + 0.12, [0, PATH3.y + 0.5, 214], 220, '#bcd0ff', 9, 1.4, 4); fx.puff(B('boltA') + 0.02, [0, PATH3.y + 0.5, 222], 160, '#bcd0ff', 8, 1.2, 4);
  // confetti + sparkles
  fx.confetti(B('ding1') - 0.02, [F1[0], F1[1] + 9, F1[2]], 0); fx.confetti(B('ding2') - 0.02, [F2[0], F2[1] + 9, F2[2]], 1);
  fx.puff(B('pop') - 0.05, [K0[0], K0[1] + 2.5, K0[2]], 260, '#7dff9a', 6, 1.3, 1.5); fx.puff(B('pop') + 0.05, [K0[0], K0[1] + 2.5, K0[2]], 140, '#ffd040', 4, 1.1, 1);
  fx.puff(B('land') + 0.3, [H0[0], H0[1] + 0.3, H0[2]], 220, '#7dff9a', 7, 1.0, -0.5);
  fx.puff(B('split') + 0.02, [KC[0] - 0.6, KC[1] + 5.6, KC[2] + 0.8], 200, '#7dff9a', 5, 1.2, 1);
  fx.puff(B('smash') + 0.05, [0, PATH3.y + 0.5, 178], 200, '#ffd040', 8, 1.2, 6);
  fx.puff(B('pull') + 0.1, [POLE[0], POLE[1] + 7, POLE[2]], 400, '#ffe08a', 12, 1.8, 0);
  fx.puff(B('paper') + 0.2, [TOWER.x + 6, TOWER.top + 2, TOWER.z + 6.5], 160, '#7dff9a', 5, 1.2, 0.5);
  fx.sources.forEach((p, i) => fx.puff(B('burst') + (i % 5) * 0.05, [p.x, p.y, p.z], 60, ['#ffd040', '#7dff9a', '#ffffff'][i % 3], 7, 1.4, 1));
  // the colour drains out of Pip into the flags
  fx.stream(B('touch1') + 0.2, B('pale1') + 0.5, [PF1[0], PF1[1] + 4, PF1[2]], [F1[0], F1[1] + 7, F1[2]], 70);
  fx.stream(B('pale2') - 0.1, B('drain') + 0.8, [PF2[0], PF2[1] + 4, PF2[2]], [F2[0], F2[1] + 7, F2[2]], 140);
  fx.stream(L(34), B('feeding'), C(5, 5, 0), C(0, 24, 0), 260, ['#7ad8ff', '#a8f0ff', '#ffffff']);
  // spiral steps crumble right behind the runners
  world.STEPS.forEach(s => { const tPass = CLIMB.t0 + (s.y - (CLIMB.y0 + 1.5)) / CLIMB.rate; if (s.y < CLIMB.y0 + 1.5) s.tFall = CLIMB.t0 + (s.y - CLIMB.y0) * 0.05 - 0.6; else if (tPass < L(42) + 1) s.tFall = tPass + 0.5; });
  // coins the hero runs through
  world.COINS.forEach((c, i) => { if (c[2] > 18 && c[2] < 40 && Math.abs(c[0]) < 1) world.coinTaken[i] = L(12) + (c[2] - 20.5) / 16.5 * (L(13) - L(12)) + 0.3; });
}
const BOLT_T = [];
export function boltFlash(t) { let m = 0; for (const [b, s] of BOLT_T) if (t > b && t < b + 0.35) m = Math.max(m, s * (1 - (t - b) / 0.35)); return m; }
export function shake(t) {
  return Math.max(bump(t, B('floor'), B('floor') + 1.4) * 0.5, bump(t, B('land') + 0.25, B('land') + 0.8) * 0.8, bump(t, B('smash') + 0.05, B('smash') + 1.0) * 1.2, bump(t, B('shook'), B('shook') + 0.8) * 0.6,
    bump(t, B('boltB') + 0.1, B('boltB') + 0.8) * 0.9, bump(t, B('apart'), L(40)) * 0.5, bump(t, B('stretch'), B('stretch') + 1.2) * 0.4, bump(t, B('pull'), B('pull') + 0.8) * 0.6,
    bump(t, B('burst') - 0.1, B('burst') + 1.2) * 0.6, bump(t, B('collapse'), B('collapse') + 3) * 0.6, bump(t, L(49) + 0.55, L(49) + 1.0) * 0.6);
}
export const FLASHES = [[B('click') + 0.02, 0.35, '#ffffff', 0.3], [B('land') + 0.3, 0.25, '#c8ffd0', 0.3], [B('pop') - 0.05, 0.3, '#c8ffd0', 0.35], [B('ding1'), 0.2, '#fff0a0', 0.3], [B('ding2'), 0.2, '#fff0a0', 0.3],
  [B('boltA'), 0.6, '#e0e8ff', 0.3], [B('boltB') + 0.1, 0.8, '#e0e8ff', 0.4], [B('cage') - 0.1, 0.9, '#c8ffd0', 0.45], [B('split'), 0.3, '#7dff9a', 0.3], [B('pull') + 0.1, 0.7, '#fff0c0', 0.5], [B('burst'), 0.6, '#ffffff', 0.5], [L(49), 0.5, '#ffffff', 0.35]];

// ---------------- finish ----------------
S.forEach((s, i) => { s.to = i + 1 < S.length ? S[i + 1].from : DURATION + 1; for (const d of Object.values(s.actors)) { if (!d) continue; d.faces = d.faces || [[0, 'neutral']]; d.keys = d.keys || [{ t: 0 }]; d.pos = d.pos || [0, 0, 0]; } });
S.forEach(s => { for (const k of Object.keys(s.actors)) if (!s.actors[k]) delete s.actors[k]; });
export const SHOTS = S;
