// "Shrunk in the Backyard". Shots are tied to narration lines (LINES) and story beats (BEATS) from timeline.js.
// World (util.js): the hero is sprayed at P0 next to the fence; Mr. Grubbs's yard is on the -x side of the fence (x < -160).
// The hero's way home runs +z: jungle (dew, ladybug, grasshopper, web) -> ant trail (z ~205) -> anthill -> sprinklers ->
// the flood river (riverX(z), z 300..990) -> the patio (z 1000..1290, crack at z 1124) -> the garage behind the fence gap.
// Bone angles [x, y, z]: x < 0 swings a limb forward; LeftArm z > 0 / RightArm z < 0 raise arms sideways; Head x < 0 lifts the chin.
// rotY: 0 faces +z. Times in keys/faces/cam are seconds from shot start. Creatures (fx.js) go in shot.cr.
import { DURATION, LINES, BEATS, CAPTIONS } from './timeline.js';
import { P0, NS, riverX, ease, ramp, lerp, clamp01, bump } from './util.js';
export { DURATION, CAPTIONS, BEATS, LINES };

const L = i => LINES[i].from, E = i => LINES[i].to, B = k => BEATS[k];
const PI = Math.PI;
const yaw = (a, b) => Math.atan2(b[0] - a[0], b[2] - a[2]);
const trailZ = x => 205 + Math.sin((x - 135) * 0.02) * 4;
const pathX = z => P0[0] + 8 + Math.sin(z / 60) * 6;
const hillY = (x, z) => { const d = Math.hypot(x - 350, z - trailZ(350)); if (d > 46) return 0; const k = 1 - d / 46; return 30 * Math.sin(k * PI / 2) ** 0.8; };

// ---------------- poses ----------------
const IDLE = { Head: [0, 0, 0], LeftArm: [0, 0, 0.08], RightArm: [0, 0, -0.08] };
const UP = { Head: [-0.6, 0, 0], LeftArm: [-0.15, 0, 0.2], RightArm: [-0.15, 0, -0.2] };
const SCARED = { Head: [-0.15, 0, 0], LeftArm: [-1.3, 0, 0.45], RightArm: [-1.3, 0, -0.45], Torso: [-0.1, 0, 0] };
const CHEER = { LeftArm: [-2.8, 0, 0.35], RightArm: [-2.8, 0, -0.35], Head: [-0.3, 0, 0] };
const SIT = { LeftLeg: [-1.45, 0, 0.12], RightLeg: [-1.45, 0, -0.12], LeftArm: [-0.6, 0, 0.25], RightArm: [-0.6, 0, -0.25] };
const SURF = { LeftLeg: [0, 0, 0.32], RightLeg: [0, 0, -0.32], LeftArm: [0, 0, 1.2], RightArm: [0, 0, -1.2], Torso: [0.12, 0, 0], Head: [0, 0.7, 0] };
const CLING = { LeftArm: [-1.7, 0, -0.3], RightArm: [-1.7, 0, 0.3], Torso: [0.25, 0, 0], LeftLeg: [0.25, 0, 0], RightLeg: [-0.25, 0, 0] };
const PUSH = { LeftArm: [-1.5, 0, -0.15], RightArm: [-1.5, 0, 0.15], Torso: [0.45, 0, 0], LeftLeg: [0.5, 0, 0], RightLeg: [-0.4, 0, 0], Head: [0.1, 0, 0] };
const COVER = { LeftArm: [-2.6, 0, -0.5], RightArm: [-2.6, 0, 0.5], Head: [0.3, 0, 0], Torso: [0.15, 0, 0] };
const SPRAY = { RightArm: [-1.45, 0, 0.05], LeftArm: [0, 0, 0.1], Head: [0.1, 0, 0] };

const sway = (a = 0.2) => (t, p, i) => { p.Head[1] += Math.sin(t * 0.9 + i) * a; };
const runX = (cad = 13) => (t, p, i) => { const ph = t * cad + (i || 0), s = Math.sin(ph); p.LeftLeg[0] = -s * 1.0; p.RightLeg[0] = s * 1.0; p.LeftArm[0] = s * 1.1; p.RightArm[0] = -s * 1.1; p.y = Math.abs(Math.cos(ph)) * 0.3; p.Torso[0] += 0.18; };
const stepX = (cad = 7.5, amp = 0.6) => (t, p) => { const s = Math.sin(t * cad); p.LeftLeg[0] -= s * amp; p.RightLeg[0] += s * amp; p.LeftArm[0] += s * amp * 0.8; p.RightArm[0] -= s * amp * 0.8; p.y += Math.abs(Math.cos(t * cad)) * 0.1; };
const during = (a, b, f) => (t, p, i) => { if (t >= a && t < b) f(t, p, i); };
const all = (...fs) => (t, p, i) => fs.forEach(f => f && f(t, p, i));
const cheerX = (t, p, i) => { const s = Math.sin(t * 6 + (i || 0) * 1.7); p.LeftArm[2] += s * 0.25; p.RightArm[2] -= s * 0.25; p.y = Math.max(0, Math.sin(t * 6 + (i || 0))) * 0.3; };
const shiver = (amp = 0.05) => (t, p) => { p.Torso[2] += Math.sin(t * 40) * amp; p.Head[2] += Math.sin(t * 33) * amp; };

const S = [];
const shot = (from, def) => S.push({ from, ...def });
const cam = (dur, a, b, fa = 46, fb = fa, extra = {}) => [{ t: 0, pos: a[0], look: a[1], fov: fa, ...extra }, { t: dur, pos: b[0], look: b[1], fov: fb }];
const K = (from, keys) => keys.map(k => ({ ...k, t: k.t - from }));     // keys given in absolute time -> shot time
const F = (from, faces) => faces.map(([t, f]) => [t - from, f]);
const hero = (pos, rotY, faces, keys, extra = {}) => ({ pos, rotY, faces, keys: keys || [{ t: 0, ...IDLE }], ...extra });
const big = (o) => ({ scale: NS, ...o });

// ---------------- the jars in the garage (same order as world.js) ----------------
const JARS = [];
for (let row = 0; row < 3; row++) for (let k = 0; k < 16; k++) { const z = 1019 + k * 14.5; JARS.push({ idx: row * 16 + k, row, k, x: -627, y: [92, 124, 156][row], z, full: (k + row) % 5 !== 3 }); }
for (let k = 0; k < 5; k++) JARS.push({ idx: 48 + k, row: -1, k, x: -578 + k * 15, y: 72, z: 1030 + (k % 2) * 6, full: k < 3 });
const ROOMJAR = 53;
const JAR_OF = { n0: 22, n1: 24 };                                  // the mailman and the ice cream lady: eye level, row 1
{ const free = JARS.filter(j => j.full && j.idx !== 22 && j.idx !== 24).sort((a, b) => (a.row === 1 ? -1000 : a.row < 0 ? -500 : 0) + Math.abs(a.z - 1110) - ((b.row === 1 ? -1000 : b.row < 0 ? -500 : 0) + Math.abs(b.z - 1110)));
  for (let i = 2; i < 30; i++) JAR_OF['n' + i] = free[i - 2].idx; }
const jarPos = idx => { const j = JARS[idx]; return [j.x, j.y, j.z]; };
const jarPerson = (key, i, extra = {}) => ({ jar: JAR_OF[key], rotY: PI / 2 + Math.sin(i * 2.1) * 0.25, idx: i, scale: 1,
  faces: [[0, ['scared', 'worried', 'crying', 'shocked'][i % 4]]], keys: [{ t: 0, LeftArm: [-1.5, 0, 0.25], RightArm: [-1.5, 0, -0.25], Head: [-0.1, 0, 0] }],
  extra: (t, p, k) => { const b = Math.max(0, Math.sin(t * (6 + (k % 3)) + k)); p.LeftArm[0] -= b * 0.35; p.RightArm[0] -= Math.max(0, Math.sin(t * (6 + (k % 3)) + k + 1.6)) * 0.35; p.Head[1] += Math.sin(t * 1.3 + k) * 0.2; }, ...extra });
const jarCrowd = (skip = [], extra = {}) => { const o = {}; for (let i = 0; i < 30; i++) { const k = 'n' + i; if (!skip.includes(k)) o[k] = jarPerson(k, i, extra[k]); } return o; };

// ---------------- places ----------------
const HN = [P0[0], 0, P0[2]];                         // the hero at normal size (sprayed here)
const GF = [-180, 0, 0];                              // Mr. Grubbs at the fence
const GR = [-224, 0, 28];                             // Mr. Grubbs spraying a rose bush
const ROSE1 = [-196, 70, 40];
const greenMist = (t0, t1, o = {}) => ({ t0, t1, col: '#7dff6a', speed: 85, spread: 0.2, size: 5, life: 0.6, ...o });
const goldMist = (t0, t1, o = {}) => ({ t0, t1, col: '#ffd040', speed: 85, spread: 0.22, size: 5, life: 0.6, ...o });
const FLASHES = [];

// camera offsets around the bottle's switch plate, written for a holder facing -z (rotY PI); rotated to the holder's yaw
const rotOff = (v, y) => { const d = y - PI, c = Math.cos(d), s2 = Math.sin(d); return [v[0] * c + v[2] * s2, v[1], -v[0] * s2 + v[2] * c]; };
const botCam = (dur, y, a = [[-2, 12, -8], [-1.2, -1, -9.8]], b = [[2, 11.5, -7.5], [1.2, -1, -9.8]], fa = 34, fb = 32) => cam(dur, a.map(v => rotOff(v, y)), b.map(v => rotOff(v, y)), fa, fb);

// ================= 1. THE HOOK =================
shot(0, { aperture: 0, wide: true, span: 220, cam: cam(L(1) + 1.9, [[-10, 150, -330], [-100, 112, 0]], [[-20, 142, -290], [-100, 106, 0]], 50, 46),
  actors: { hero: hero(HN, PI, [[0, 'happy']], [{ t: 0, ...IDLE }, { t: 0.7, LeftArm: [-2.9, 0, 0.3], RightArm: [-2.9, 0, -0.3], Head: [-0.35, 0, 0], Torso: [-0.08, 0, 0] }, { t: 1.7, LeftArm: [-2.9, 0, 0.55], RightArm: [-2.9, 0, -0.55], Head: [-0.4, 0, 0] }, { t: 2.3, ...IDLE }], { scale: NS }) } });
{ const H1 = [pathX(180), 0, 180];
  shot(L(1) + 1.9, { aperture: 0.0016, focus: 'hero', cam: cam(E(1) - L(1) - 1.5, [[H1[0] + 5, 1.2, 170], [H1[0], 6.5, 190]], [[H1[0] + 4, 1.0, 173], [H1[0], 7.2, 190]], 54, 48),
    actors: { hero: hero(H1, 0.05, [[0, 'shocked']], [{ t: 0, ...UP }, { t: 1.0, Head: [-0.7, 0.1, 0], LeftArm: [-0.4, 0, 0.3], RightArm: [-0.4, 0, -0.3], Torso: [-0.1, 0, 0] }]) },
    cr: { antBig: { pos: [H1[0] - 0.5, 0, 191.5], rotY: PI, scale: 1.4, keys: [{ t: 0, headUp: 0.1 }, { t: 1.2, headUp: 0.55, headYaw: 0.2 }] } }, army: { speed: 16 } }); }

// ================= 2. MR. GRUBBS AND HIS ROSES =================
const grubbsRose = (keys, extra = {}) => ({ pos: GR, rotY: yaw(GR, ROSE1), faces: [[0, 'grubbs']], keys, prop: 'bottle', extra: sway(0.15), ...extra });
shot(L(2), { aperture: 0.0006, focus: 'grubbs', cam: cam(2.7, [[-110, 135, 80], [-224, 118, 28]], [[-120, 133, 74], [-224, 120, 28]], 46, 42),
  actors: { grubbs: grubbsRose([{ t: 0, ...SPRAY, Head: [0, 0, 0] }, { t: 0.8, ...SPRAY, Head: [-0.05, 0.5, 0.12] }, { t: 2.2, ...SPRAY, Head: [-0.05, 0.6, 0.15] }]) },
  mist: greenMist(0.2, 2.6, { speed: 60, size: 4 }), squeeze: [0.2, 1.0, 1.8] });
shot(L(2) + 2.7, { aperture: 0.0008, focus: 'bottle', cam: cam(E(2) - L(2) - 2.7 + 0.25, [[-120, 140, 260], [-215, 85, 40]], [[-150, 150, 300], [-220, 80, 30]], 40, 44),
  actors: { grubbs: grubbsRose([{ t: 0, ...SPRAY }, { t: 1.4, ...SPRAY, RightArm: [-1.3, 0.15, 0.05] }]) },
  mist: greenMist(0.1, 3.0, { speed: 60, size: 3.5 }), squeeze: [0.1, 0.7, 1.3, 1.9, 2.5] });

// ================= 3. OVER THE FENCE =================
const LEAN = (k = 0.3) => ({ Torso: [k, 0, 0], Head: [0.15, 0, 0], LeftArm: [-0.9, 0, 0.1] });
const grubbsFence = (keys, faces = [[0, 'grubbs']], extra = {}) => ({ pos: GF, rotY: PI / 2, faces, keys, prop: 'bottle', ...extra });
const heroN = (faces, keys, extra = {}) => hero(HN, -PI / 2, faces, keys, { scale: NS, ...extra });
shot(L(3), { aperture: 0.0005, focus: 'grubbs', cam: cam(L(4) - L(3), [[-20, 150, -260], [-140, 115, 0]], [[-26, 148, -250], [-140, 116, 0]], 44, 42),
  actors: { grubbs: grubbsFence([{ t: 0, ...LEAN(0.1), RightArm: [-0.4, 0, 0] }, { t: 1.2, ...LEAN(0.3), RightArm: [-1.9, 0, 0.3] }, { t: 3.0, ...LEAN(0.32), RightArm: [-2.0, 0.2, 0.3] }], [[0, 'grubbs'], [1.5, 'grubbsSly']], { extra: sway(0.12) }),
    hero: heroN([[0, 'curious']], [{ t: 0, ...IDLE, Head: [0, 0.15, 0] }]) } });
// Before I could answer... psssht. Right in my face.
shot(L(4), { aperture: 0, focus: 'hero', wide: true, span: 140, cam: cam(B('spray') - L(4) - 0.25, [[-148, 120, -270], [-135, 100, -4]], [[-146, 120, -255], [-135, 102, -4]], 52, 50),
  actors: { grubbs: grubbsFence([{ t: 0, ...LEAN(0.32), RightArm: [-2.0, 0.2, 0.3] }, { t: 0.6, ...LEAN(0.38), RightArm: [-1.55, 0, 0] }]), hero: heroN([[0, 'curious'], [0.5, 'worried']], [{ t: 0, ...IDLE }, { t: 0.5, ...IDLE, LeftArm: [-0.5, 0, 0.3] }]) } });
shot(B('spray') - 0.25, { aperture: 0.0006, focus: 'hero', cam: cam(L(5) - B('spray') + 0.25, [[-130, 150, 190], [-125, 112, 0]], [[-128, 148, 182], [-125, 112, 0]], 42, 40),
  actors: { grubbs: grubbsFence([{ t: 0, ...LEAN(0.38), RightArm: [-1.55, 0, 0] }]), hero: heroN([[0, 'worried'], [0.3, 'shocked']], [{ t: 0, ...IDLE }, { t: 0.35, Head: [-0.25, 0, 0.1], LeftArm: [-1.6, 0, 0.4], RightArm: [-1.4, 0, -0.5], Torso: [-0.15, 0, 0] }]) },
  mist: greenMist(0.25, 1.1, { dirTo: [-101, 121, 0], speed: 95, size: 6, spread: 0.16 }), squeeze: [0.25] });

// ================= 4. THE WORLD EXPLODED UPWARD =================
FLASHES.push([B('shrink'), 0.55, '#c8ffb0', 0.4]);
shot(L(5), { aperture: 0.0012, focus: 'hero', camEase: 'in', cam: cam(L(6) - L(5), [[2.2, 5.6, -6.5], [0, 3.6, 4]], [[2.0, 5.2, -6.2], [0, 3.8, 4]], 52, 56, { rel: 'hero', relScale: true }),
  actors: { hero: heroN([[0, 'shocked']], [{ t: 0, Head: [-0.25, 0, 0.1], LeftArm: [-1.6, 0, 0.4], RightArm: [-1.4, 0, -0.5] }, { t: B('shrink') - L(5) + 0.6, ...UP, LeftArm: [-0.4, 0, 0.6], RightArm: [-0.4, 0, -0.6] }],
    { scale: [NS, 1, B('shrink') - L(5), B('shrink') - L(5) + 0.75, 'in'], extra: shiver(0.04) }), grubbs: grubbsFence([{ t: 0, ...LEAN(0.38), RightArm: [-1.2, 0, 0] }], [[0, 'grubbsSly']]) },
  sparkle: { on: 'hero', r: 1.2, h: 5, amt: lt => bump(lt, B('shrink') - L(5) - 0.1, B('shrink') - L(5) + 1.0), size: 0.3, col: '#9aff8a' } });
// the fence shot into the sky
const tiny0 = (faces, keys, extra = {}) => hero(HN, -PI / 2, faces, keys, extra);
shot(L(6), { aperture: 0.001, focus: 'hero', camEase: 'sin', cam: cam(B('grass') - L(6), [[-91, 1.6, 7], [-150, 18, -2]], [[-92, 1.8, 8], [-160, 100, -6]], 60, 64),
  actors: { hero: tiny0([[0, 'shocked']], [{ t: 0, ...UP }, { t: 1.0, ...UP, Head: [-0.8, 0, 0] }]) } });
// the grass grew into a forest
shot(B('grass'), { aperture: 0.001, focus: 'hero', camEase: 'sin', wind: 1.5, cam: cam(B('house') - B('grass'), [[-94, 1.8, -9], [-100, 26, 30]], [[-106, 2.2, -8], [-94, 38, 36]], 64, 66),
  actors: { hero: tiny0([[0, 'shocked']], [{ t: 0, ...UP }], { rotY: lt => lerp(-PI / 2, -0.1, ease.io(clamp01(lt / 1.3))), extra: sway(0.4) }) } });
// my own house turned into a mountain
shot(B('house'), { aperture: 0.0006, focus: 'hero', camEase: 'sin', wind: 1.2, cam: cam(L(7) - B('house'), [[-101, 3.2, -9], [-70, 170, 1300]], [[-101.5, 7, -15], [-70, 190, 1300]], 46, 50),
  actors: { hero: tiny0([[0, 'shocked']], [{ t: 0, ...UP, Head: [-0.45, 0, 0], LeftArm: [0, 0, 0.12], RightArm: [0, 0, -0.12] }], { rotY: 0.05 }) } });

// ================= 5. THE SIZE OF A GRAPE SEED =================
{ const HS = [-98.6, 0, 4];
  shot(L(7), { aperture: 0.0016, focus: 'hero', cam: cam(1.65, [[-96.6, 3.2, -9], [-96.6, 2.8, 4]], [[-96.6, 3.0, -7.5], [-96.6, 2.8, 4]], 44, 42),
    actors: { hero: hero(HS, PI - 0.25, [[0, 'worried']], [{ t: 0, ...IDLE, LeftArm: [-0.3, 0, 0.9], Head: [0, 0.5, 0] }, { t: 0.9, ...IDLE, LeftArm: [-0.2, 0, 1.0], Head: [0, 0.6, 0.15] }]) } });
  shot(L(7) + 1.65, { aperture: 0, wide: true, camEase: 'sin', cam: cam(E(7) - L(7) - 1.65 + 0.3, [[-97, 4.5, -10], [-98.6, 2.5, 4]], [[-120, 40, -40], [-98.6, 0, 4]], 42, 50),
    actors: { hero: hero(HS, PI - 0.2, [[0, 'worried']], [{ t: 0, ...UP, Head: [-0.7, 0, 0] }]) } }); }

// ================= 6. HIS GIANT FACE BLOCKING OUT THE SUN =================
const GLEAN = k => ({ Torso: [k, 0, 0], Head: [0.55, 0, 0], LeftArm: [-1.1, 0, 0.2], RightArm: [-0.35, 0, -0.1] });
shot(L(8), { aperture: 0.0005, focus: 'grubbs', camEase: 'sin', bloom: 0.7, sunAt: [-560, 1420, -80], sunSize: 520, lookAt: 'grubbs', lookK: 0.7, cam: cam(L(9) - L(8), [[-95, 2.2, 7], [-130, 100, 0]], [[-94, 2.0, 8], [-125, 104, 0]], 62, 58),
  actors: { grubbs: grubbsFence(K(L(8), [{ t: L(8), ...LEAN(0.2) }, { t: B('lean'), ...GLEAN(0.35) }, { t: B('sun'), ...GLEAN(0.7) }]), [[0, 'grubbs']]),
    hero: tiny0([[0, 'shocked']], [{ t: 0, ...UP, Head: [-0.8, 0, 0] }], { pos: [-100, 0, 0] }) } });
shot(E(8), { aperture: 0.0006, focus: 'grubbs', bloom: 0.6, sunAt: [-560, 1420, -80], sunSize: 520, camRel: 'grubbs', cam: cam(L(10) - E(8), [[44, -58, 14], [0, -4, 0]], [[38, -50, 12], [0, -3, 0]], 40, 36),
  actors: { grubbs: grubbsFence([{ t: 0, ...GLEAN(0.7) }, { t: 1.5, ...GLEAN(0.72), Head: [0.5, 0, 0.18] }], [[0, 'grubbsSly'], [2.4, 'grubbs']], { extra: sway(0.08) }), hero: tiny0([[0, 'scared']], [{ t: 0, ...UP }]) } });

// ================= 7. HE LAUGHED AND WALKED AWAY =================
{ const lt0 = B('walk') - L(10) - 0.05; const away = [-300, 0, -70];
  shot(L(10), { aperture: 0.0008, focus: 'grubbs', camEase: 'sin', cam: cam(L(11) - L(10), [[-91, 3, 9], [-180, 105, -8]], [[-90, 3.2, 10], [-230, 95, -40]], 52, 50),
    actors: { grubbs: grubbsFence(K(L(10), [{ t: L(10), ...GLEAN(0.6) }, { t: B('laugh') + 0.2, Torso: [-0.15, 0, 0], Head: [-0.4, 0, 0], LeftArm: [-0.6, 0, 0.3], RightArm: [-0.8, 0, -0.2] },
      { t: B('walk') + 0.2, Torso: [0, 0, 0], Head: [0, 0, 0], LeftArm: [0, 0, 0.1], RightArm: [-1.5, 0, -0.05] }]), F(L(10), [[L(10), 'grubbsSly'], [B('laugh'), 'evillaugh'], [B('walk') + 0.4, 'grubbs']]),
      { rotY: lt => lerp(PI / 2, -PI / 2 - 0.4, ease.io(ramp(lt, B('walk') - L(10), B('walk') - L(10) + 0.4))), path: { p: away, from: lt0 + 0.3, to: lt0 + 3.6, e: 'lin' },
        extra: all(during(0, B('walk') - L(10), (t, p) => { p.Torso[0] += Math.sin(t * 22) * 0.05; p.Head[0] += Math.sin(t * 22) * 0.08; }), (t, p) => { if (t > lt0 + 0.3) stepX(6, 0.5)(t, p); }) }),
      hero: tiny0([[0, 'scared'], [1.6, 'fierce']], [{ t: 0, ...UP }]) },
    squeeze: [B('clicking') - L(10), B('clicking') - L(10) + 0.05, B('clicking') - L(10) + 0.4, B('clicking') - L(10) + 0.75] }); }

// ================= 8. I HAD TO GET HOME =================
shot(L(11), { aperture: 0.0014, focus: 'hero', camEase: 'sin', cam: cam(2.1, [[-97, 3.4, 15], [-99, 3.2, 0]], [[-97, 3.6, 17], [-98.5, 3.4, 4]], 44, 42),
  actors: { hero: hero([-99, 0, -1], lt => lerp(-PI / 2, 0, ease.io(clamp01(lt / 0.8))), [[0, 'worried'], [0.9, 'determined']], [{ t: 0, ...IDLE, Head: [-0.2, 0, 0] }, { t: 1.0, ...IDLE }],
    { path: { p: [-98, 0, 5], from: 1.1, to: 2.1, e: 'lin' }, extra: during(1.1, 9, stepX(8, 0.6)) }) } });
shot(L(11) + 2.1, { aperture: 0, wide: true, camEase: 'sin', cam: cam(L(12) - L(11) - 2.1, [[-150, 120, -120], [0, 0, 500]], [[-160, 150, -140], [40, 0, 700]], 50, 46),
  actors: { hero: hero([-97, 0, 6], 0.05, [[0, 'determined']], [{ t: 0, ...IDLE }], { path: { p: [-95, 0, 14], from: 0, to: 2, e: 'lin' }, extra: stepX(8, 0.6) }) } });

// ================= 9. THE GRASS JUNGLE =================
shot(L(12), { aperture: 0.0012, focus: 'hero', camEase: 'lin', wind: 1.7, cam: cam(L(13) - L(12), [[pathX(6), 2.6, 6], [pathX(60), 20, 60]], [[pathX(22), 3.2, 22], [pathX(70), 24, 70]], 58, 60),
  actors: { hero: hero([pathX(18), 0, 18], 0, [[0, 'curious']], [{ t: 0, ...IDLE, Head: [-0.4, 0, 0] }], { rotY: lt => Math.sin(lt * 0.8) * 0.15, path: { p: [pathX(36), 0, 36], from: 0, to: L(13) - L(12), e: 'lin' }, extra: all(stepX(8, 0.6), sway(0.5)) }) } });

// ================= 10. DEW DROPS WITH RAINBOWS =================
{ const DX = pathX(70) + 4.5, HD = [pathX(66), 0, 66];
  shot(L(13), { aperture: 0.001, focus: 'hero', camEase: 'sin', wind: 0.9, bloom: 0.5, cam: cam(B('rainbow') - L(13) - 1.0, [[DX - 12, 3, 50], [DX - 2, 14, 82]], [[DX - 11, 3.4, 53], [DX - 1, 13, 82]], 56, 54),
    actors: { hero: hero([pathX(54), 0, 54], 0.3, [[0, 'starry']], [{ t: 0, ...UP }], { path: { p: HD, from: 0, to: 2.2, e: 'io' }, extra: during(0, 2.2, stepX(8, 0.55)) }) } });
  shot(B('rainbow') - 1.0, { aperture: 0.0014, focus: [DX, 9, 70], camEase: 'sin', bloom: 0.7, wind: 0.6, cam: cam(L(14) - B('rainbow') + 1.0, [[DX + 12, 8, 58], [DX - 1, 7, 69]], [[DX + 9, 8.5, 61], [DX - 1, 7.5, 69]], 46, 38),
    actors: { hero: hero(HD, yaw(HD, [DX, 0, 70]), [[0, 'starry']], [{ t: 0, ...UP, RightArm: [-2.4, 0, -0.2] }, { t: 1.4, ...UP, RightArm: [-2.6, 0.2, -0.1] }]) } }); }

// ================= 11. LADYBUG AND GRASSHOPPER =================
{ const HL = [-80, 0, 68];
  shot(L(14), { aperture: 0.001, focus: 'c:ladybug', camEase: 'sin', cam: cam(B('hopper') - L(14), [[-91, 4, 60], [-62, 4, 72]], [[-90, 4.2, 62], [-66, 4, 76]], 48, 46),
    actors: { hero: hero(HL, PI / 2 - 0.2, [[0, 'shocked'], [1.0, 'starry']], [{ t: 0, ...IDLE, Head: [-0.15, 0, 0] }], { rotY: lt => lerp(PI / 2 - 0.2, 0.6, ease.io(clamp01(lt / 2))) }) },
    cr: { ladybug: { pos: [-54, 0, 56], path: { p: [-68, 0, 86], from: 0, to: 2.6, e: 'lin' }, pathYaw: true, keys: [{ t: 0, walk: 1, head: 0.2 }] } } }); }
const HOPA = [-112, 0, 104], HOPB = [-52, 0, 78];
const hopper = from => ({ pos: HOPA, rotY: yaw(HOPA, HOPB), path: { p: HOPB, from: B('launch') - from, to: B('launch') - from + 1.05, e: 'lin', arc: 24 },
  rotX: 0, keys: K(from, [{ t: from, jump: 0, wing: 0, head: 0.2 }, { t: B('launch') - 0.05, jump: 0 }, { t: B('launch') + 0.1, jump: 1, wing: 1 }, { t: B('launch') + 0.9, jump: 0.6, wing: 1 }]) });
{ const HH = [pathX(92), 0, 92];
  shot(B('hopper'), { aperture: 0.001, focus: 'c:hopper', cam: cam(0.55, [[HH[0] + 6, 4.5, 86], [-112, 6, 104]], [[HH[0] + 6, 4.5, 87], [-110, 7, 103]], 44, 42),
    actors: { hero: hero(HH, -1.0, [[0, 'curious']], [{ t: 0, ...IDLE }]) }, cr: { hopper: hopper(B('hopper')) } });
  shot(B('hopper') + 0.55, { aperture: 0, lookAt: 'c:hopper', lookK: 0.85, cam: cam(L(15) - B('hopper') - 0.55, [[HH[0] + 1.5, 1.5, 88], [HH[0], 25, 92]], [[HH[0] + 1.5, 1.6, 88.5], [HH[0], 25, 92]], 72, 72),
    actors: { hero: hero(HH, -1.0, [[0, 'shocked']], [{ t: 0, ...UP, Head: [-0.9, 0, 0] }], { rotY: lt => lerp(-1.0, 2.0, ease.io(clamp01(lt / 1.2))) }) }, cr: { hopper: hopper(B('hopper') + 0.55) } }); }

// ================= 12. THE SPIDER WEB =================
const WEBC = [-95, 16, 150];
const spider = (keys) => ({ pos: [WEBC[0], WEBC[1], WEBC[2] + 0.4], rotY: PI, keys });
shot(L(15), { aperture: 0.0008, focus: 'hero', camEase: 'sin', bloom: 0.55, cam: cam(B('middle') - L(15), [[pathX(116) + 2.5, 5, 116], [-95, 14, 150]], [[pathX(128) + 2.2, 6, 128], [-95, 15, 150]], 50, 46),
  actors: { hero: hero([pathX(126), 0, 126], 0, [[0, 'curious'], [B('web') - L(15) + 0.3, 'shocked']], [{ t: 0, ...IDLE }, { t: B('web') - L(15) + 0.2, ...IDLE }, { t: B('web') - L(15) + 0.5, ...SCARED, Torso: [-0.25, 0, 0] }],
    { path: { p: [pathX(144), 0, 144], from: 0, to: B('web') - L(15) + 0.4, e: 'out' }, extra: during(0, B('web') - L(15) + 0.4, stepX(8, 0.6)) }) },
  cr: { spider: spider([{ t: 0, twitch: 0 }]) } });
shot(B('middle'), { aperture: 0.0016, focus: 'c:spider', camEase: 'sin', cam: cam(L(16) - B('middle'), [[-86.5, 5.4, 138], [-95, 14, 150]], [[-92, 12, 145.3], [-95, 14.3, 150]], 46, 34),
  actors: { hero: hero([pathX(144), 0, 144], -0.2, [[0, 'scared']], [{ t: 0, ...SCARED, Head: [-0.5, 0, 0] }]) },
  cr: { spider: spider([{ t: 0, twitch: 0 }, { t: B('eyes') - B('middle'), twitch: 1, lean: -0.6 }]) } });
shot(L(16), { aperture: 0.0012, focus: 'hero', camEase: 'sin', cam: cam(L(17) - L(16), [[-91, 7, 158], [-88, 4, 141]], [[-91, 7, 158.5], [-88, 4, 137]], 44, 44),
  actors: { hero: hero([pathX(144), 0, 144], 0, [[0, 'scared']], [{ t: 0, ...SCARED }], { path: { p: [pathX(144), 0, 136], from: 0.1, to: 2.2, e: 'lin' }, extra: (t, p) => { const s = Math.sin(t * 4); p.LeftLeg[0] += s * 0.4; p.RightLeg[0] -= s * 0.4; } }) },
  cr: { spider: spider([{ t: 0, twitch: 0.6 }]) } });

// ================= 13. BOOM. BOOM. BOOM. =================
{ const HB = [pathX(170), 0, 170]; const bt = [B('b1'), B('b2'), B('b3')];
  shot(L(17), { aperture: 0.0012, focus: 'hero', cam: cam(L(18) - L(17), [[HB[0] + 1, 4.2, 182], [HB[0], 3.6, 170]], [[HB[0] + 1, 4.0, 180], [HB[0], 3.6, 170]], 46, 42),
    shake: [[B('shake') - L(17), B('b3') - L(17) + 0.6, 0.35], ...bt.map(b => [b - L(17), b - L(17) + 0.35, 1.2])], shakeCam: 0.25, wind: 1.4,
    puffs: bt.map((b, k) => ({ t0: b, p: [HB[0], 0, 170], r: 4, size: 3, n: 10, rise: 2 })),
    actors: { hero: hero(HB, 0, [[0, 'curious'], [B('shake') - L(17), 'worried'], [B('b1') - L(17), 'scared']], [{ t: 0, ...IDLE }, { t: B('b1') - L(17), ...SCARED }],
      { extra: (t, p) => { p.Head[1] += Math.sin(t * 2.5) * 0.4; p.y = bt.reduce((m, b) => Math.max(m, bump(t, b - L(17), b - L(17) + 0.25) * 0.35), 0); } }) } }); }

// ================= 14. THE ANT ARMY =================
const HA = [pathX(193), 0, 193];
shot(L(18), { aperture: 0.0004, focus: [-60, 5, 205], camEase: 'sin', cam: cam(B('crumbs') - L(18), [[40, 10, 191], [-120, 4, 206]], [[28, 9, 194], [-120, 5, 207]], 44, 42),
  army: { speed: 16 }, actors: { hero: hero(HA, 0.4, [[0, 'shocked']], [{ t: 0, ...IDLE, Head: [-0.1, 0.4, 0] }]) } });
shot(B('crumbs'), { aperture: 0.0012, focus: [-75, 8, 206], camEase: 'sin', cam: cam(L(19) - B('crumbs'), [[-80, 5, 192], [-78, 8, 206]], [[-77, 5, 193], [-72, 9, 206]], 46, 44),
  army: { speed: 16 }, actors: { hero: hero(HA, 0.2, [[0, 'starry']], [{ t: 0, ...UP, Head: [-0.4, 0, 0] }]) } });

// ================= 15. ONE ANT STOPPED, TURNED, LOOKED =================
const AX = -88, AZ = trailZ(-88);
const ant0 = (from, keys, fn, extra = {}) => ({ fn: fn || ((lt, t) => ({ pos: [t < B('stopA') ? AX - 16 * (B('stopA') - t) : AX, 0, AZ], rotY: PI / 2 + (PI / 2) * ease.io(ramp(t, B('turnA'), B('turnA') + 0.45)) })), keys: K(from, keys), ...extra });
const notNear = x0 => (i, x) => Math.abs(x - x0) > 15;
shot(L(19), { aperture: 0.0012, focus: 'c:ant0', cam: cam(L(20) - L(19), [[-101, 7, 182], [-89, 6, 205]], [[-100.5, 7, 183], [-89, 6, 205]], 50, 46),
  army: { speed: 16, only: notNear(AX) }, actors: { hero: hero(HA, 0.1, [[0, 'curious'], [B('lookA') - L(19), 'shocked']], [{ t: 0, ...IDLE }, { t: B('lookA') - L(19), ...IDLE, Head: [-0.15, 0, 0], LeftArm: [-0.2, 0, 0.3], RightArm: [-0.2, 0, -0.3] }]) },
  cr: { ant0: ant0(L(19), [{ t: L(19), walk: 1, headUp: 0 }, { t: B('stopA'), walk: 1 }, { t: B('stopA') + 0.15, walk: 0 }, { t: B('turnA'), walk: 0.5 }, { t: B('turnA') + 0.45, walk: 0, headUp: 0 }, { t: B('lookA'), headUp: 0.25, headYaw: 0.15 }]) } });
// I froze; it sniffed my shoe; lifted me up onto its crumb
const antFace = (lt, t) => ({ pos: [AX, 0, lerp(AZ, AZ - 4.8, ease.io(ramp(t, L(20), B('sniff'))))], rotY: PI });
shot(L(20), { aperture: 0.0014, focus: 'hero', cam: cam(B('lift') - L(20), [[-83, 3.5, 187], [-90, 3, 197]], [[-84, 3.3, 188], [-90, 3, 197]], 50, 46),
  army: { speed: 16, only: notNear(AX) }, actors: { hero: hero(HA, 0.1, [[0, 'scared']], [{ t: 0, ...SCARED }], { extra: shiver(0.03) }) },
  cr: { ant0: ant0(L(20), [{ t: L(20), headUp: 0.1 }, { t: B('sniff'), headUp: -0.45, walk: 0 }, { t: B('sniff') + 0.25, headUp: -0.35, headYaw: 0.15 }, { t: B('sniff') + 0.5, headUp: -0.45, headYaw: -0.15 }, { t: B('lift') - 0.1, headUp: -0.4, jaw: 1 }], antFace) } });
shot(B('lift'), { aperture: 0.001, focus: 'hero', camEase: 'sin', cam: cam(B('put') - B('lift'), [[-80, 7, 184], [-88, 7, 199]], [[-80, 9, 184], [-88, 10, 200]], 50, 48),
  army: { speed: 16, only: notNear(AX) }, actors: { hero: { onC: { part: 'head', c: 'ant0', off: [0, -2.7, 4.3], yaw: PI }, rotY: 0, faces: [[0, 'shocked']], keys: [{ t: 0, ...SCARED, LeftLeg: [-0.3, 0, 0], RightLeg: [0.3, 0, 0] }], extra: (t, p) => { p.LeftLeg[0] += Math.sin(t * 14) * 0.5; p.RightLeg[0] -= Math.sin(t * 14) * 0.5; } } },
  cr: { ant0: ant0(B('lift'), [{ t: B('lift'), headUp: -0.4, jaw: 1 }, { t: B('put'), headUp: 0.9, jaw: 1 }], antFace) } });
shot(B('put'), { aperture: 0.001, focus: 'hero', camEase: 'sin', cam: cam(L(21) - B('put'), [[-80, 10, 184], [-88, 11, 203]], [[-79, 11, 184], [-88, 12, 203]], 50, 48),
  army: { speed: 16, only: notNear(AX) }, actors: { hero: { onC: { part: 'crumbTop', c: 'ant0', off: [0, -1.9, 0], yaw: 0 }, rotY: 0, faces: [[0, 'shocked'], [1.2, 'worried']], keys: [{ t: 0, ...SIT, Head: [-0.2, 0, 0] }, { t: 1.5, ...SIT, Head: [-0.1, 0.4, 0] }] } },
  cr: { ant0: ant0(B('put'), [{ t: B('put'), headUp: 0.4, jaw: 0 }, { t: B('put') + 0.6, headUp: 0, walk: 0 }, { t: L(21) - 0.3, walk: 1 }],
    (lt, t) => ({ pos: [AX, 0, AZ - 4.8], rotY: PI - (PI / 2) * ease.io(ramp(t, B('put') + 0.8, L(21) - 0.2)) })) } });

// ================= 16. RIDING THE ANT HIGHWAY =================
const rider = (faces, keys, extra = {}) => ({ onC: { part: 'crumbTop', c: 'ant0', off: [0, -1.9, 0], yaw: 0 }, rotY: 0, faces, keys: keys || [{ t: 0, ...SIT }], ...extra });
const rideFn = (x0, v) => (lt, t) => { const x = x0 + v * lt, z = trailZ(x) - 1; return { pos: [x, hillY(x, z), z], rotY: PI / 2 }; };
shot(L(21), { aperture: 0.0008, focus: 'hero', camRel: 'c:ant0', cam: cam(1.4, [[-6, 17, -16], [3, 12, 0]], [[-3, 16, -15], [4, 12.5, 0]], 50, 48),
  army: { speed: 40, t0: L(21) }, actors: { hero: rider([[0, 'happy']], [{ t: 0, ...SIT, LeftArm: [-2.6, 0, 0.4], Head: [-0.2, 0.3, 0] }], { extra: (t, p) => { p.LeftArm[2] += Math.sin(t * 7) * 0.2; } }) },
  cr: { ant0: { fn: rideFn(-60, 40), keys: [{ t: 0, walk: 1 }] } } });
shot(L(21) + 1.4, { aperture: 0, wide: true, camEase: 'sin', cam: cam(B('jumpoff') - L(21) - 1.4, [[120, 70, 120], [220, 0, 210]], [[140, 72, 122], [250, 0, 210]], 46, 44),
  army: { speed: 40, t0: L(21) }, actors: { hero: rider([[0, 'happy']]) }, cr: { ant0: { fn: rideFn(190, 40), keys: [{ t: 0, walk: 1 }] } } });
{ const jx = 290, j0 = [jx + 5, 13.5, trailZ(jx) - 1], j1 = [jx + 10, 0, trailZ(jx) - 13];
  shot(B('jumpoff'), { aperture: 0.0008, focus: 'hero', cam: cam(B('anthill') - B('jumpoff'), [[jx + 14, 6, j1[2] - 14], [jx + 6, 7, j1[2] + 3]], [[jx + 14, 5, j1[2] - 15], [jx + 8, 4, j1[2]]], 52, 50),
    army: { speed: 40, t0: L(21) }, actors: { hero: hero(j0, -2.6, [[0, 'determined']], [{ t: 0, ...CHEER, LeftLeg: [-0.6, 0, 0], RightLeg: [0.4, 0, 0] }, { t: 0.55, ...IDLE }], { path: { p: j1, from: 0, to: 0.6, e: 'lin', arc: 4 } }) },
    cr: { ant0: { fn: rideFn(jx - 5, 30), keys: [{ t: 0, walk: 1 }] } } });
  shot(B('anthill'), { aperture: 0, wide: true, camEase: 'sin', cam: cam(L(22) - B('anthill'), [[jx - 10, 12, 170], [350, 16, 200]], [[jx - 12, 13, 166], [350, 20, 200]], 50, 48),
    army: { speed: 40, t0: L(21) }, actors: { hero: hero(j1, 1.2, [[0, 'shocked'], [0.9, 'happy']], [{ t: 0, ...IDLE, Head: [-0.2, 0, 0] }]) },
    cr: { ant0: { fn: rideFn(jx + 22, 30), scale: [1, 0.001, 1.15, 1.2], keys: [{ t: 0, walk: 1 }] } } }); }

// ================= 17. THE SPRINKLERS =================
const HS2 = [296, 0, 304];
shot(L(22), { aperture: 0.0014, focus: 'hero', cam: cam(B('click') - L(22), [[300, 4.2, 296], [296, 4, 304]], [[300.5, 4.1, 297], [296, 4, 304]], 44, 40),
  actors: { hero: hero(HS2, PI - 0.4, [[0, 'happy'], [B('hiss') - L(22), 'worried']], [{ t: 0, ...IDLE }], { extra: (t, p) => { p.Head[1] += t > B('hiss') - L(22) ? Math.sin((t - 0.49) * 5) * 0.7 : 0; } }) } });
shot(B('click'), { aperture: 0.0012, focus: [250, 7, 300], cam: cam(L(23) - B('click'), [[262, 14, 288], [250, 8, 300]], [[261, 13.5, 289], [250, 8, 300]], 50, 46), jets: lt => lt > B('chch') - B('click') + 0.4 ? 1 : 0 });
shot(L(23), { aperture: 0, wide: true, cam: cam(L(24) - L(23), [[300, 45, 280], [250, 20, 320]], [[302, 46, 278], [250, 22, 322]], 62, 64), jets: 1,
  actors: { hero: hero(HS2, PI + 0.9 - PI, [[0, 'shocked']], [{ t: 0, ...UP, Head: [-0.7, 0, 0] }], { rotY: yaw(HS2, [250, 0, 300]) }) } });
// water came down like a waterfall, flooding the grass into a roaring river
const splash = (t0, p, n = 6) => ({ t0, p, r: 1.5, size: 1.2, n, rise: 3, col: '#e8f6ff' });
shot(L(24), { aperture: 0.0012, focus: 'hero', cam: cam(B('flood') - L(24), [[302, 3.2, 296], [296, 4.5, 305]], [[302.5, 3.0, 295], [296, 5, 305]], 52, 54), jets: 1,
  rain: { c: [296, 0, 304], r: 22, h: 50, speed: 120, size: 0.4, amt: 1 }, water: lt => lerp(-1, 0.4, ramp(lt, 0.4, 1.4)),
  puffs: [0, 0.25, 0.5, 0.8, 1.0, 1.25].map((d, k) => splash(L(24) + d, [296 + Math.sin(k * 2.3) * 6, 0.3, 304 + Math.cos(k * 1.7) * 6])),
  actors: { hero: hero(HS2, PI - 0.3, [[0, 'scared']], [{ t: 0, ...COVER }], { extra: shiver(0.04) }) } });
shot(B('flood'), { aperture: 0.0008, focus: 'hero', camEase: 'sin', cam: cam(L(25) - B('flood'), [[300, 9, 288], [300, 3, 312]], [[299, 10, 286], [300, 3, 314]], 52, 52), jets: 1,
  rain: { c: [296, 0, 304], r: 28, h: 60, speed: 120, size: 0.4, amt: 1 }, water: lt => lerp(0.4, 3.2, ease.out(ramp(lt, 0, 1.6))),
  actors: { hero: hero(HS2, PI - 0.3, [[0, 'scared']], [{ t: 0, ...COVER }, { t: 0.8, ...SCARED, LeftArm: [-2.4, 0, 0.6], RightArm: [-2.2, 0, -0.7] }], { path: { p: [300, 0, 316], from: 0.3, to: 1.8, e: 'io' }, extra: shiver(0.05) }) } });

// ================= 18. THE LEAF SURFBOARD =================
const W0 = 3.2;
const leafZ = t => t < B('jumpleaf') ? 318 : 318 + 382 * ease.sin(clamp01((t - B('jumpleaf')) / 12.05));
const leafAt = t => { if (t < B('jumpleaf')) { const k = ease.out(ramp(t, B('jumpleaf') - 1.55, B('jumpleaf') - 0.1)); return [304 + Math.sin(t * 4) * 3 * (1 - k), lerp(40, W0 + 0.2, k), 318]; }
  const z = leafZ(t); return [riverX(z), W0 + 0.2, z]; };
const leafYaw = t => { const z = leafZ(t); return Math.atan2(18 / 110 * Math.cos((z - 300) / 110) + 8 / 37 * Math.cos(z / 37), 1); };
const leafDef = (keys = [{ t: 0, bob: 1 }], extra = {}) => ({ fn: (lt, t) => ({ pos: leafAt(t), rotY: leafYaw(t) }), keys, ...extra });
const onLeaf = (faces, keys, off = [0, 0.3, 0], yawOff = PI / 2, extra = {}) => ({ onC: { c: 'leaf', off, yaw: yawOff }, rotY: 0, faces, keys, ...extra });
const floodShot = (extra = {}) => ({ water: W0, jets: 1, ...extra });
shot(L(25), { aperture: 0.001, focus: 'hero', ...floodShot(), rain: { c: [300, 0, 316], r: 26, h: 60, speed: 120, size: 0.4, amt: 0.8 }, cam: cam(B('jumpleaf') - L(25), [[303, 6, 302], [302, 10, 318]], [[303, 6.5, 301], [302, 7, 318]], 52, 50),
  actors: { hero: hero([300, 0, 318], PI / 2, [[0, 'scared'], [B('grab') - L(25) + 0.2, 'determined']], [{ t: 0, ...SCARED }, { t: B('grab') - L(25) + 0.3, ...SCARED, RightArm: [-2.6, 0, -0.2], LeftArm: [-1.4, 0, 0.3] }]) },
  cr: { leaf: leafDef([{ t: 0, bob: 0.3, roll: 0.3 }, { t: 0.9, bob: 1, roll: 0 }]) } });
shot(B('jumpleaf'), { aperture: 0.001, focus: 'hero', ...floodShot(), cam: cam(B('surf') - B('jumpleaf'), [[303, 8, 300], [302, 4, 320]], [[303, 8, 302], [302, 4, 322]], 52, 52),
  actors: { hero: onLeaf([[0, 'determined']], [{ t: 0, ...CHEER, LeftLeg: [-0.8, 0, 0], RightLeg: [0.4, 0, 0] }, { t: 0.45, ...SURF }], lt => [lerp(-4.5, 0, ramp(lt, 0, 0.45)), lerp(-3.3, 0.3, ramp(lt, 0, 0.45)) + Math.sin(PI * ramp(lt, 0, 0.45)) * 3, 0]) },
  cr: { leaf: leafDef() } });
shot(B('surf'), { aperture: 0.0008, focus: 'hero', ...floodShot(), camRel: 'c:leaf', camEase: 'sin', cam: cam(L(26) - B('surf'), [[-11, 6, -12], [0, 3, 4]], [[-9, 5, -13], [0, 3.5, 5]], 50, 48),
  puffs: [0, 0.4, 0.8, 1.2].map(d => splash(B('surf') + d, [0, 0, 0])), actors: { hero: onLeaf([[0, 'cheer']], [{ t: 0, ...SURF }], undefined, PI / 2, { extra: (t, p) => { p.Torso[2] += Math.sin(t * 3) * 0.08; p.LeftArm[2] += Math.sin(t * 3) * 0.15; p.RightArm[2] += Math.sin(t * 3) * 0.15; } }) },
  cr: { leaf: leafDef() } });

// ================= 19. PEBBLES, DRAGONFLIES, THE DROWNING BEETLE =================
const surfer = (faces = [[0, 'happy']], extra = {}) => onLeaf(faces, [{ t: 0, ...SURF }], undefined, PI / 2, { extra: (t, p) => { p.Torso[2] += Math.sin(t * 3) * 0.08; }, ...extra });
shot(L(26), { aperture: 0.0008, focus: 'hero', ...floodShot(), camRel: 'c:leaf', camEase: 'sin', cam: cam(B('dfly') - L(26), [[0, 6, 17], [0, 2.5, 0]], [[-1, 6, 15], [0, 2.5, 0]], 52, 50),
  actors: { hero: surfer() }, cr: { leaf: leafDef() } });
const dfly = (i, ox, oy, oz) => ({ fn: (lt, t) => { const p = leafAt(t); return { pos: [p[0] + ox + Math.sin(t * 1.3 + i) * 2, oy + Math.sin(t * 2.1 + i * 2) * 1.5, p[2] + oz + Math.cos(t * 1.1 + i) * 2], rotY: leafYaw(t) + Math.sin(t * 0.7 + i) * 0.4 }; }, keys: [{ t: 0, flap: 1 }] });
const DF = { dfly0: dfly(0, -6, 14, 6), dfly1: dfly(1, 9, 19, 14), dfly2: dfly(2, -12, 23, 24), dfly3: dfly(3, 5, 12, -4) };
shot(B('dfly'), { aperture: 0.0006, focus: 'c:dfly0', ...floodShot(), camRel: 'c:leaf', cam: cam(B('drown') - B('dfly'), [[-16, 8, 2], [0, 15, 10]], [[-15, 8, 4], [0, 16, 12]], 56, 54),
  actors: { hero: surfer([[0, 'starry']], { keys: [{ t: 0, ...SURF, Head: [-0.6, 0.4, 0] }] }) }, cr: { leaf: leafDef(), ...DF } });
const BZ = 551, BW = [riverX(BZ) + 4, W0 - 1.8, BZ + 2];
const beetleOnLeaf = (t, lz = -7) => { const p = leafAt(t), a = leafYaw(t); return [p[0] + Math.sin(a) * lz, p[1] + 0.2, p[2] + Math.cos(a) * lz]; };
const beetle = (keys, from, extra = {}) => ({ scale: 0.7, fn: (lt, t) => {
  if (t < B('pull')) return { pos: BW, rotY: 2.4 + Math.sin(t * 2) * 0.3 };
  const k = ease.io(ramp(t, B('pull'), B('pull') + 0.7)), q = beetleOnLeaf(t); return { pos: [lerp(BW[0], q[0], k), lerp(BW[1], q[1], k) + Math.sin(PI * k) * 2, lerp(BW[2], q[2], k)], rotY: lerp(2.4, leafYaw(t) + PI, k) }; },
  keys: K(from, keys), ...extra });
const BKEYS = [{ t: 0, flail: 1, tilt: 0.5 }, { t: B('pull') + 0.4, flail: 1, tilt: 0.3 }, { t: B('pull') + 0.8, flail: 0, tilt: 0, walk: 0 }];
shot(B('drown'), { aperture: 0.0008, focus: 'c:beetle', ...floodShot(), camRel: 'c:leaf', camEase: 'sin', cam: cam(B('pull') - B('drown'), [[0, 14, -10], [3, 2, 14]], [[0, 13, -7], [3, 2, 14]], 46, 42),
  puffs: [0, 0.3, 0.6, 0.9].map(d => splash(B('drown') + d, BW, 4)),
  actors: { hero: surfer([[0, 'shocked'], [0.6, 'determined']]) }, cr: { leaf: leafDef(), beetle: beetle(BKEYS, B('drown')), dfly1: DF.dfly1 } });
shot(B('pull'), { aperture: 0.001, focus: 'hero', ...floodShot(), camRel: 'c:leaf', camEase: 'sin', cam: cam(L(27) - B('pull'), [[9, 5, 2], [0, 2.5, -3]], [[8.5, 5.5, 0], [0, 2.5, -4]], 48, 46),
  actors: { hero: onLeaf([[0, 'determined'], [0.9, 'happy']], [{ t: 0, ...PUSH, Torso: [0.7, 0, 0], LeftArm: [-1.2, 0, 0], RightArm: [-1.2, 0, 0] }, { t: 0.7, ...IDLE, Torso: [0.2, 0, 0], LeftArm: [-0.8, 0, 0], RightArm: [-0.8, 0, 0] }, { t: 1.0, ...IDLE }], [0, 0.3, -1], PI) },
  cr: { leaf: leafDef(), beetle: beetle(BKEYS, B('pull')) } });

// ================= 20. THE FROG =================
const FZ = 745, FROGP = [riverX(FZ), -1, FZ], LSTOP = leafAt(B('slap'));
const frog = (from, extra = {}) => ({ pos: FROGP, rotY: PI, tongueTo: [LSTOP[0], LSTOP[1] + 0.8, LSTOP[2]],
  keys: K(from, [{ t: from, rise: 0, jaw: 0, tongue: 0 }, { t: B('rise'), rise: 0 }, { t: B('rise') + 1.1, rise: 1, e: 'out' }, { t: B('mouth'), jaw: 0 }, { t: B('mouth') + 0.5, jaw: 1 }, { t: B('tongue'), tongue: 0 },
    { t: B('slap') - 2.407, tongue: 0.72, e: 'out' }, { t: B('slap') - 0.3, tongue: 0.8 }, { t: B('slap'), tongue: 1, e: 'in' }, { t: B('slap') + 0.6, tongue: 1 }, { t: B('slap') + 1.1, tongue: 0, jaw: 0.2 }]), ...extra });
const BOARD = (keys) => ({ ...beetle([{ t: 0, flail: 0 }], 0), fn: (lt, t) => ({ pos: beetleOnLeaf(t), rotY: leafYaw(t) + PI }), keys });
shot(L(27), { aperture: 0.0006, focus: 'hero', ...floodShot(), camRel: 'c:leaf', camEase: 'sin', cam: cam(B('rise') - L(27), [[-10, 7, -9], [0, 8, 30]], [[-10, 7, -8], [0, 9, 30]], 48, 46),
  puffs: [0, 0.15, 0.3].map(d => ({ t0: B('frog') + d, p: [FROGP[0], W0, FZ - 10], r: 8, size: 6, n: 8, rise: 4, col: '#e8f6ff' })),
  actors: { hero: surfer([[0, 'happy'], [B('frog') - L(27), 'worried']]) }, cr: { leaf: leafDef(), beetle: BOARD([{ t: 0 }]), frog: frog(L(27)) } });
shot(B('rise'), { aperture: 0.0004, focus: 'c:frog', ...floodShot(), camRel: 'c:leaf', camEase: 'sin', cam: cam(B('mouth') - B('rise'), [[-10, 7, -9], [0, 12, 40]], [[-11, 7, -10], [0, 16, 40]], 46, 44),
  rain: { c: [FROGP[0], 0, FZ - 8], r: 14, h: 26, speed: 40, amt: 0.35, size: 0.7 },
  actors: { hero: surfer([[0, 'shocked']]) }, cr: { leaf: leafDef(), beetle: BOARD([{ t: 0 }]), frog: frog(B('rise')) } });
shot(B('mouth'), { aperture: 0.0005, focus: 'c:frog', ...floodShot(), camEase: 'sin', cam: cam(B('tongue') - B('mouth'), [[FROGP[0] + 14, 12, FZ - 62], [FROGP[0], 18, FZ]], [[FROGP[0] + 12, 11, FZ - 56], [FROGP[0], 18, FZ]], 46, 42),
  actors: { hero: surfer([[0, 'scared']]) }, cr: { leaf: leafDef(), beetle: BOARD([{ t: 0 }]), frog: frog(B('mouth')) } });
shot(B('tongue'), { aperture: 0.001, focus: 'hero', ...floodShot(), camRel: 'c:leaf', camEase: 'sin', cam: cam(B('buzz') - B('tongue'), [[5, 4.5, -3], [-1, 5, 22]], [[5.5, 4.5, -4], [-1, 5, 18]], 50, 46),
  actors: { hero: surfer([[0, 'scared']], { keys: [{ t: 0, ...SCARED, ...{ LeftLeg: [0, 0, 0.3], RightLeg: [0, 0, -0.3] } }] }) }, cr: { leaf: leafDef(), beetle: BOARD([{ t: 0 }]), frog: frog(B('tongue')) } });

// ================= 21. THE BEETLE LIFTS US UP; THE TONGUE SLAPS THE EMPTY LEAF =================
const LAND = [176, 6, 1050];
const flyPath = t => { const s = beetleOnLeaf(t), a = ramp(t, B('liftoff'), B('liftoff') + 0.9), b = ease.io(ramp(t, B('liftoff') + 0.7, B('land')));
  const up = [s[0] + 2 * a, s[1] + 30 * ease.out(a), s[2] - 8 * a]; return [lerp(up[0], LAND[0], b), lerp(up[1], LAND[1], ease.in(b)) + Math.sin(PI * b) * 40, lerp(up[2], LAND[2], b)]; };
const flyYaw = t => t < B('liftoff') + 0.6 ? leafYaw(t) + PI - PI * ease.io(ramp(t, B('liftoff'), B('liftoff') + 0.6)) * 0.5 : lerp(leafYaw(t) + PI / 2, yaw(LSTOP, LAND), ramp(t, B('liftoff') + 0.6, B('liftoff') + 1.2));
const flyer = (keys, extra = {}) => ({ scale: 0.7, fn: (lt, t) => ({ pos: t < B('liftoff') ? beetleOnLeaf(t) : flyPath(t), rotY: t < B('liftoff') ? leafYaw(t) + PI : flyYaw(t) }), keys, ...extra });
const FLYK = from => K(from, [{ t: from, open: 0, flap: 0 }, { t: B('buzz'), open: 0 }, { t: B('buzz') + 0.3, open: 1, flap: 1 }]);
const ridingBeetle = (faces, keys, extra = {}) => ({ onC: { c: 'beetle', off: [0, 7.6, 2.4], yaw: 0 }, rotY: 0, faces, keys: keys || [{ t: 0, ...CLING, LeftLeg: [-1.3, 0, 0.4], RightLeg: [-1.3, 0, -0.4] }], ...extra });
shot(L(28), { aperture: 0.001, focus: 'hero', ...floodShot(), camRel: 'c:beetle', camEase: 'sin', cam: cam(B('liftoff') - L(28), [[11, 10, -9], [0, 6, 0]], [[10, 10, -8], [0, 6.5, 0]], 48, 46),
  actors: { hero: ridingBeetle([[0, 'scared'], [B('buzz') - L(28), 'determined']]) }, cr: { leaf: leafDef(), beetle: flyer(FLYK(L(28))), frog: frog(L(28)) } });
shot(B('liftoff'), { aperture: 0, wide: true, ...floodShot(), camEase: 'sin', lookAt: 'c:beetle', lookK: 0.55, cam: cam(B('slap') - B('liftoff'), [[LSTOP[0] - 3, 7, 668], [LSTOP[0], 12, 704]], [[LSTOP[0] - 3, 8, 664], [LSTOP[0], 16, 704]], 56, 58),
  actors: { hero: ridingBeetle([[0, 'cheer']]) }, cr: { leaf: leafDef(), beetle: flyer(FLYK(B('liftoff'))), frog: frog(B('liftoff')) } });
shot(B('slap'), { aperture: 0, wide: true, ...floodShot(), camEase: 'sin', shake: [[0, 0.4, 0.6]], cam: cam(L(29) - B('slap'), [[LSTOP[0] - 4, 16, 662], [LSTOP[0], 4, 706]], [[LSTOP[0] - 4, 17, 658], [LSTOP[0], 5, 706]], 54, 54),
  puffs: [{ t0: B('slap'), p: LSTOP, r: 5, size: 5, n: 14, rise: 6, col: '#e8f6ff' }],
  actors: { hero: ridingBeetle([[0, 'cheer']]) }, cr: { leaf: leafDef([{ t: 0, bob: 1, roll: 0 }, { t: 0.15, roll: 0.9, bob: 2 }, { t: 0.6, roll: 0.3, bob: 1 }]), beetle: flyer(FLYK(B('slap'))), frog: frog(B('slap')) } });

// ================= 22. WE LANDED ON THE PATIO =================
const HP = [171, 0, 1043];                       // the hero on the patio (ground: true adds the patio height)
const drips = (p) => ({ c: [p[0], 6, p[2]], r: 2.2, h: 5, speed: 14, amt: 0.22, size: 0.22 });
shot(L(29), { aperture: 0.0008, focus: 'hero', camEase: 'sin', cam: cam(B('soak') - L(29), [[148, 11, 1018], [176, 9, 1050]], [[150, 10, 1022], [174, 8, 1048]], 50, 48),
  puffs: [{ t0: B('land'), p: LAND, r: 4, size: 3, n: 10, rise: 2, col: '#d8d0c0' }],
  actors: { hero: hero([LAND[0], 4.9, LAND[2] - 1.8], 0, [[0, 'shocked'], [0.6, 'wet']], [{ t: 0, ...CLING }, { t: 0.5, ...IDLE }], { ground: true, path: { p: [HP[0], 0, HP[2]], from: 0.45, to: 0.95, arc: 3 } }) },
  cr: { beetle: { scale: 0.7, fn: (lt, t) => ({ pos: t < B('land') ? flyPath(t) : LAND, rotY: t < B('land') ? flyYaw(t) : lerp(flyYaw(B('land')), PI, ramp(t, B('land'), B('land') + 0.4)) }), keys: K(L(29), [{ t: L(29), open: 1, flap: 1 }, { t: B('land'), open: 1, flap: 1 }, { t: B('land') + 0.4, open: 0, flap: 0 }]) } } });
shot(B('soak'), { aperture: 0.0014, focus: 'hero', cam: cam(L(30) - B('soak'), [[165, 10.5, 1035.5], [171, 9.5, 1043]], [[166, 10.2, 1037], [171, 9.6, 1043]], 44, 40),
  actors: { hero: hero(HP, yaw(HP, [165, 0, 1036]), [[0, 'wet'], [B('alive') - B('soak'), 'happy']], [{ t: 0, ...IDLE, Head: [0.2, 0, 0] }, { t: B('alive') - B('soak'), ...CHEER }, { t: B('alive') - B('soak') + 0.8, ...IDLE, LeftArm: [0, 0, 0.5], RightArm: [0, 0, -0.5], Head: [-0.4, 0, 0] }],
    { ground: true, extra: during(0, 0.6, shiver(0.12)) }), },
  cr: { beetle: { pos: LAND, rotY: PI, scale: 0.7, keys: [{ t: 0, head: 0.3 }] } } });

// ================= 23. THE CAT =================
const CAT2 = [255, 6, 1003], CY = yaw(CAT2, HP);
const catDef = (keys, extra = {}) => ({ pos: CAT2, rotY: CY, keys, ...extra });
const SITK = { sit: 1, head: -0.1, tail: 0.6 };
shot(L(30), { aperture: 0.0012, focus: 'hero', cam: cam(B('cat') - L(30), [[166, 10, 1036], [171, 9.6, 1043]], [[166.5, 10, 1037], [171, 9.6, 1043]], 40, 38),
  actors: { hero: hero(HP, yaw(HP, [165, 0, 1036]), [[0, 'happy'], [0.8, 'curious']], [{ t: 0, ...IDLE }], { ground: true, rotY: lt => lerp(yaw(HP, [165, 0, 1036]), CY + PI, ease.io(ramp(lt, 0.5, 1.0))) }) },
  cr: { beetle: { pos: LAND, rotY: PI, scale: 0.7, keys: [{ t: 0 }] } } });
shot(B('cat'), { aperture: 0.0006, focus: 'c:cat', cam: cam(L(31) - B('cat'), [[HP[0] - 4, 9, HP[2] - 9], [CAT2[0], 50, CAT2[2]]], [[HP[0] - 3.5, 9, HP[2] - 8], [CAT2[0], 52, CAT2[2]]], 52, 48),
  actors: { hero: hero(HP, CY + PI, [[0, 'shocked']], [{ t: 0, ...IDLE, Head: [-0.3, 0, 0] }], { ground: true }) }, cr: { cat: catDef([{ t: 0, ...SITK }]) } });
// Mr. Whiskers. My family's cat. Fluffy and lazy.
shot(L(31), { aperture: 0, wide: true, camEase: 'sin', cam: cam(B('fluffy') - L(31), [[CAT2[0] - 70, 60, CAT2[2] - 70], [CAT2[0], 42, CAT2[2]]], [[CAT2[0] - 64, 58, CAT2[2] - 76], [CAT2[0], 44, CAT2[2]]], 44, 42),
  cr: { cat: catDef([{ t: 0, ...SITK, headYaw: 0.4 }, { t: 1.0, headYaw: -0.1, blink: 0.8 }, { t: 1.3, blink: 0 }]) } });
shot(B('fluffy'), { aperture: 0.0006, focus: 'p:catHead', camRel: 'p:catHead', camEase: 'sin', cam: cam(L(32) - B('fluffy'), [[Math.sin(CY) * 75 + 20, 10, Math.cos(CY) * 75 + 10], [0, 0, 0]], [[Math.sin(CY) * 68 + 18, 8, Math.cos(CY) * 68 + 9], [0, 0, 0]], 40, 38),
  cr: { cat: catDef([{ t: 0, ...SITK, head: 0.2, headYaw: -0.3 }, { t: 0.4, blink: 1 }, { t: 0.9, blink: 1 }, { t: 1.3, blink: 0.3, headYaw: 0.1 }]) } });
// a striped monster with eyes like two green moons
shot(L(32), { aperture: 0.0005, focus: 'c:cat', camEase: 'sin', bloom: 0.6, cam: cam(B('eyesC') - L(32), [[HP[0] + 2, 7.5, HP[2] - 3], [CAT2[0], 60, CAT2[2]]], [[HP[0] + 3, 7.2, HP[2] - 2], [CAT2[0], 58, CAT2[2]]], 62, 56),
  actors: { hero: hero(HP, CY + PI, [[0, 'scared']], [{ t: 0, ...SCARED, Head: [-0.4, 0, 0] }], { ground: true }) }, cr: { cat: catDef([{ t: 0, ...SITK, head: 0.3 }]) } });
{ const fx = Math.sin(CY), fz = Math.cos(CY);
  shot(B('eyesC'), { aperture: 0.0008, focus: 'p:catHead', camRel: 'p:catHead', camEase: 'sin', bloom: 0.35, exposure: 0.75, cam: cam(L(33) - B('eyesC'), [[fx * 70, 12, fz * 70], [fx * 12, 11, fz * 12]], [[fx * 60, 12, fz * 60], [fx * 12, 11, fz * 12]], 36, 32),
    cr: { cat: catDef([{ t: 0, ...SITK, head: 0.35 }, { t: 1.2, head: 0.4 }]) } });
  // he lowered his head; his tail twitched; his butt wiggled
  shot(L(33), { aperture: 0.0005, focus: 'p:catHead', camEase: 'sin', cam: cam(B('tail') - L(33), [[HP[0] + 2, 4, HP[2] - 2], [CAT2[0], 50, CAT2[2]]], [[HP[0] + 2, 4, HP[2] - 2], [CAT2[0], 34, CAT2[2]]], 64, 62),
    actors: { hero: hero(HP, CY + PI, [[0, 'scared']], [{ t: 0, ...SCARED }], { ground: true }) }, cr: { cat: catDef([{ t: 0, ...SITK, head: 0.35 }, { t: 0.7, sit: 0, crouch: 1, head: 1, tail: 0.5 }]) } });
  const tb = [CAT2[0] - fx * 38, 50, CAT2[2] - fz * 38], sx = fz, sz = -fx;
  shot(B('tail'), { aperture: 0.0005, focus: tb, camEase: 'sin', cam: cam(B('butt') - B('tail'), [[tb[0] - sx * 60 - fx * 40, 80, tb[2] - sz * 60 - fz * 40], [tb[0] - fx * 25, 30, tb[2] - fz * 25]], [[tb[0] - sx * 56 - fx * 40, 78, tb[2] - sz * 56 - fz * 40], [tb[0] - fx * 25, 32, tb[2] - fz * 25]], 50, 48),
    cr: { cat: catDef([{ t: 0, crouch: 1, head: 1, tail: 0.5, twitch: 1 }]) } });
  shot(B('butt'), { aperture: 0, wide: true, camEase: 'sin', cam: cam(L(34) - B('butt'), [[CAT2[0] - sx * 140, 45, CAT2[2] - sz * 140], [CAT2[0], 28, CAT2[2]]], [[CAT2[0] - sx * 130, 42, CAT2[2] - sz * 130], [CAT2[0], 26, CAT2[2]]], 46, 46),
    actors: { hero: hero(HP, CY + PI, [[0, 'scared']], [{ t: 0, ...SCARED }], { ground: true }) }, cr: { cat: catDef([{ t: 0, crouch: 1, head: 1, tail: 0.5, twitch: 1, wiggle: 1 }]) } }); }

// ================= 24. I RAN. THE BEETLE FLEW. THE PAW SLAMMED =================
const DIVE0 = [124, 0, 1116], RUNY = yaw(HP, DIVE0);
const runner = (from, faces, extra = {}) => ({ pos: [HP[0], 0, HP[2]], ground: true, rotY: RUNY, faces, keys: [{ t: 0, ...IDLE }], path: { p: DIVE0, from: B('ran') - from, to: B('dove') - from - 0.05, e: 'lin' }, extra: (t, p, i) => { if (t > B('ran') - from) runX(15)(t, p, i); }, ...extra });
const SLAMP = [151, 6, 1073];
const catLunge = (from, extra = {}) => ({ fn: (lt, t) => { const k = ease.out(ramp(t, B('paw'), B('slam'))); const tgt = [SLAMP[0] + 40.5, 6, SLAMP[2] + 6.2]; return { pos: [lerp(CAT2[0], tgt[0], k), 6, lerp(CAT2[2], tgt[2], k)], rotY: lerp(CY, -1.5, k) }; },
  keys: K(from, [{ t: from, crouch: 1, head: 1, tail: 0.5, wiggle: 1 }, { t: B('ran') + 0.3, wiggle: 0.3 }, { t: B('paw'), crouch: 0.7, paw: 0, slam: 0 }, { t: B('paw') + 0.35, paw: 1, crouch: 0.5 }, { t: B('slam') - 0.08, paw: 1, slam: 0 }, { t: B('slam'), paw: 1, slam: 1, e: 'in' }, { t: B('slam') + 0.8, paw: 1, slam: 1, claws: 1 }]), ...extra });
const beetleAway = { scale: 0.7, fn: (lt, t) => { const k = ramp(t, B('flew'), B('flew') + 2.5); return { pos: [lerp(LAND[0], 500, k), LAND[1] + 60 * ease.out(k), lerp(LAND[2], 930, k)], rotY: yaw(LAND, [500, 0, 930]) }; },
  keys: [{ t: 0, open: 1, flap: 1 }] };
shot(L(34), { aperture: 0.0008, focus: 'hero', camEase: 'sin', cam: cam(B('flew') - L(34), [[150, 7, 1075], [HP[0], 8, HP[2]]], [[148, 7, 1078], [HP[0] - 8, 8, HP[2] + 12]], 50, 52),
  actors: { hero: runner(L(34), [[0, 'scared'], [0.2, 'determined']]) }, cr: { cat: catLunge(L(34)), beetle: { pos: LAND, rotY: PI, scale: 0.7, keys: [{ t: 0, open: 0 }, { t: 0.5, open: 1, flap: 1 }] } } });
shot(B('flew'), { aperture: 0, wide: true, lookAt: 'c:beetle', lookK: 0.8, cam: cam(B('paw') - B('flew'), [[LAND[0] + 2, 4, LAND[2] - 8], [LAND[0], 30, LAND[2]]], [[LAND[0] + 2, 4, LAND[2] - 8], [LAND[0], 30, LAND[2]]], 66, 66),
  actors: { hero: runner(B('flew'), [[0, 'determined']]) }, cr: { cat: catLunge(B('flew')), beetle: beetleAway } });
shot(B('paw'), { aperture: 0, wide: true, camEase: 'sin', shake: [[B('slam') - B('paw'), B('slam') - B('paw') + 0.5, 1.4]], shakeCam: 0.5, cam: cam(L(35) - B('paw'), [[112, 18, 1128], [160, 16, 1070]], [[114, 17, 1126], [148, 12, 1078]], 60, 58),
  puffs: [{ t0: B('slam'), p: SLAMP, r: 8, size: 7, n: 16, rise: 4 }], actors: { hero: runner(B('paw'), [[0, 'determined'], [B('slam') - B('paw'), 'scared']]) }, cr: { cat: catLunge(B('paw')) } });

// ================= 25. INTO THE CRACK; CLAWS SCRAPE =================
const CRK = [118, 0.4, 1124];
const crackHero = (faces, keys, extra = {}) => ({ pos: CRK, rotY: -PI / 2, faces, keys, ...extra });
const PAWOVER = [122, 6, 1121];
const catScrape = (from) => ({ fn: (lt, t) => { const s = [SLAMP[0] + 40.5, 6, SLAMP[2] + 6.2], e = [PAWOVER[0] + 31.5, 6, PAWOVER[2] + 9.5], k = ease.io(ramp(t, B('dove') + 0.4, B('claws'))), r = ease.io(ramp(t, B('scrape'), B('scrape') + 0.9));
  return { pos: [lerp(s[0], e[0], k) + 6 * r, 6, lerp(s[2], e[2], k)], rotY: -1.5 }; },
  keys: K(from, [{ t: from, paw: 1, slam: 1, claws: 1 }, { t: B('dove') + 0.4, paw: 1, slam: 0.2 }, { t: B('claws'), paw: 1, slam: 1, claws: 1, scrape: 0 }, { t: B('scrape') + 0.9, scrape: 1 }]) });
shot(L(35), { aperture: 0.0008, focus: 'hero', camEase: 'sin', cam: cam(B('claws') - L(35), [[108, 16, 1106], [121, 4, 1120]], [[110, 14, 1110], [118, 1, 1124]], 50, 48),
  actors: { hero: { pos: [DIVE0[0], 6, DIVE0[2]], rotY: RUNY, faces: [[0, 'determined']], keys: [{ t: 0, ...IDLE }, { t: B('dove') - L(35), ...CHEER, Torso: [0.9, 0, 0] }, { t: B('dove') - L(35) + 0.6, ...SCARED, Torso: [0, 0, 0] }],
    path: { p: CRK, from: B('dove') - L(35), to: B('dove') - L(35) + 0.55, e: 'in', arc: 3 }, rotYfn: 0 } }, cr: { cat: catScrape(L(35)) } });
S[S.length - 1].actors.hero.rotY = lt => lt < B('dove') - L(35) + 0.3 ? RUNY : -PI / 2;
shot(B('claws'), { aperture: 0.0012, focus: 'hero', bloom: 0.4, shake: [[B('scrape') - B('claws'), B('scrape') - B('claws') + 0.9, 0.5]], shakeCam: 0.08, near: 0.05, cam: cam(L(36) - B('claws'), [[113.5, 3.6, 1124], [118, 5.5, 1124]], [[114, 3.4, 1124], [118, 6, 1124]], 64, 62),
  puffs: [{ t0: B('scrape'), p: [PAWOVER[0] - 2, 6, PAWOVER[2] + 1], r: 2, size: 1.5, n: 8, rise: 1, col: '#b8b0a0' }],
  actors: { hero: crackHero([[0, 'scared']], [{ t: 0, ...COVER, Head: [-0.4, 0, 0] }], { extra: shiver(0.05) }) }, cr: { cat: catScrape(B('claws')) } });

// ================= 26. THROUGH THE CRACK: THE GARAGE =================
shot(L(36), { aperture: 0.0014, focus: 'hero', near: 0.05, cam: cam(B('garage') - L(36), [[113.5, 4.8, 1123.6], [118, 4.6, 1124]], [[114, 4.8, 1123.4], [118, 4.7, 1124]], 46, 42),
  actors: { hero: crackHero([[0, 'scared'], [0.3, 'curious']], [{ t: 0, ...IDLE, Head: [0, 0.6, 0] }, { t: 0.8, ...IDLE, Head: [0, 0, 0] }]) } });
shot(B('garage'), { aperture: 0, near: 0.05, camEase: 'sin', fogFar: 30000, cam: cam(L(37) - B('garage'), [[113, 5.6, 1124], [-335, 70, 1124]], [[113, 5.6, 1124], [-335, 80, 1124]], 16, 6),
  actors: { hero: crackHero([[0, 'shocked']], [{ t: 0, ...IDLE }]) } });

// ================= 27. JARS. ROWS AND ROWS OF JARS =================
const GSHOT = (o) => ({ set: 'garage', ...o });
shot(L(37), GSHOT({ aperture: 0, wide: true, camEase: 'sin', cam: cam(B('jars') - L(37), [[-345, 70, 1130], [-628, 110, 1130]], [[-370, 72, 1130], [-628, 115, 1130]], 52, 50), actors: jarCrowd() }));
shot(B('jars'), GSHOT({ aperture: 0.0004, focus: [-627, 128, 1110], camEase: 'lin', cam: cam(L(38) - B('jars'), [[-585, 130, 1030], [-627, 126, 1070]], [[-585, 130, 1180], [-627, 126, 1225]], 42, 42), actors: jarCrowd() }));
// a tiny person in every jar; the mailman; the ice cream lady
const jz = k => jarPos(JAR_OF[k]);
shot(L(38), GSHOT({ aperture: 0.0005, focus: [-627, 128, 1100], camEase: 'sin', cam: cam(B('person') - L(38), [[-596, 128, 1070], [-627, 128, 1105]], [[-598, 129, 1078], [-627, 128, 1108]], 42, 40), actors: jarCrowd() }));
shot(B('person'), GSHOT({ aperture: 0.0012, focus: [-627, 129, jz('n2')[2]], camEase: 'sin', cam: cam(B('mailman') - B('person'), [[-607, 131, jz('n2')[2] - 3], [-627, 130, jz('n2')[2]]], [[-610, 131, jz('n2')[2] - 2], [-627, 130, jz('n2')[2]]], 40, 36), actors: jarCrowd() }));
shot(B('mailman'), GSHOT({ aperture: 0.0012, focus: [-627, 129, jz('n0')[2]], camEase: 'sin', cam: cam(B('icecream') - B('mailman'), [[-608, 130.5, jz('n0')[2] + 3], [-627, 129.5, jz('n0')[2]]], [[-610, 130.5, jz('n0')[2] + 2], [-627, 129.5, jz('n0')[2]]], 38, 35),
  actors: jarCrowd([], { n0: { faces: [[0, 'shocked']], keys: [{ t: 0, LeftArm: [-1.5, 0, 0.25], RightArm: [-2.8, 0, -0.2] }], extra: (t, p) => { p.RightArm[2] -= Math.sin(t * 9) * 0.3; } } }) }));
shot(B('icecream'), GSHOT({ aperture: 0.0012, focus: [-627, 129, jz('n1')[2]], camEase: 'sin', cam: cam(L(39) - B('icecream'), [[-608, 130.5, jz('n1')[2] - 3], [-627, 129.5, jz('n1')[2]]], [[-610, 130.5, jz('n1')[2] - 2], [-627, 129.5, jz('n1')[2]]], 38, 35),
  actors: jarCrowd([], { n1: { faces: [[0, 'crying']] } }) }));
// the whole street, shrunk (the hero has climbed onto the workbench)
const HW = [-505, 72, 1032];
shot(L(39), GSHOT({ aperture: 0.0004, focus: [-627, 124, 1110], camEase: 'sin', cam: cam(L(40) - L(39), [[-488, 82, 1046], [-627, 120, 1110]], [[-492, 86, 1050], [-627, 122, 1110]], 50, 52),
  actors: { ...jarCrowd(), hero: hero(HW, yaw(HW, [-627, 0, 1110]), [[0, 'sad']], [{ t: 0, ...IDLE, Head: [-0.25, 0, 0] }]) } }));

// ================= 28. THE MAP WITH THE RED X'S =================
const MAP = [-514, 168, 987.5], HOME = [-488.4, 161.9, 987.5];
shot(L(40), GSHOT({ aperture: 0, exposure: 0.6, bloom: 0.1, camEase: 'sin', cam: cam(B('redx') - L(40), [[-514, 140, 1090], MAP], [[-514, 160, 1035], MAP], 40, 38), actors: jarCrowd() }));
shot(B('redx'), GSHOT({ aperture: 0, exposure: 0.6, bloom: 0.1, camEase: 'sin', cam: cam(L(41) - B('redx'), [[-530, 172, 1018], [-526, 170, 987.5]], [[-520, 171, 1016], [-516, 170, 987.5]], 34, 32) }));
shot(L(41), GSHOT({ aperture: 0, exposure: 0.6, bloom: 0.1, camEase: 'sin', cam: cam(E(41) + 0.3 - L(41), [[HOME[0], 162, 1010], HOME], [[HOME[0], 162, 1004], HOME], 30, 26) }));

// ================= 29. "EVERY HOUSE ON THIS STREET WILL BE MINE." =================
const GB = [-500, 0, 1082];
const GBEND = k => ({ Torso: [k, 0, 0], Head: [0.4, 0, 0], LeftArm: [-0.5, 0, 0.3], RightArm: [-0.5, 0, -0.3] });
const grubbsBench = (faces, keys, extra = {}) => ({ pos: GB, rotY: PI, faces, keys, ...extra });
shot(E(41) + 0.3, GSHOT({ aperture: 0.0008, focus: 'grubbs', camEase: 'sin', cam: cam(L(42) + 2.853 - E(41) - 0.3, [[-510, 76, 1017], [-500, 128, 1060]], [[-511, 75.5, 1016], [-500, 132, 1060]], 62, 60),
  actors: { ...jarCrowd(), hero: hero(HW, 0, [[0, 'shocked']], [{ t: 0, ...UP }]), grubbs: grubbsBench([[0, 'grubbsEvil']], [{ t: 0, ...GBEND(0.2) }, { t: 1.2, ...GBEND(0.45), LeftArm: [-1.2, 0, 1.0], RightArm: [-1.2, 0, -1.0] }], { extra: sway(0.1) }) } }));
shot(L(42) + 2.853, GSHOT({ aperture: 0.0008, focus: 'grubbs', camRel: 'grubbs', camEase: 'sin', cam: cam(L(43) - L(42) - 2.853, [[8, -20, -62], [0, 12, 0]], [[6, -16, -56], [0, 12, 0]], 44, 40),
  actors: { ...jarCrowd(), hero: hero(HW, 0, [[0, 'scared']], [{ t: 0, ...SCARED }]), grubbs: grubbsBench([[0, 'grubbsSly'], [1.6, 'grubbsEvil']], [{ t: 0, ...GBEND(0.45) }, { t: 1.4, ...GBEND(0.5), RightArm: [-1.4, 0, 0.1] }], { extra: sway(0.06) }) } }));

// ================= 30. THE SPRAY BOTTLE: SHRINK ... AND GROW =================
const AIM = { RightArm: [-1.5, 0, 0.05] };
shot(L(43), GSHOT({ aperture: 0, camEase: 'sin', cam: cam(B('switch') - L(43), [[-345, 140, 1010], [-490, 95, 1050]], [[-347, 140, 1012], [-490, 97, 1050]], 56, 54),
  actors: { ...jarCrowd(), hero: hero(HW, 0, [[0, 'scared']], [{ t: 0, ...SCARED }]), grubbs: grubbsBench([[0, 'grubbsSly']], K(L(43), [{ t: L(43), ...GBEND(0.45) }, { t: B('pick'), ...GBEND(0.55), RightArm: [-0.9, 0, 0.2] }, { t: B('pick') + 0.4, ...GBEND(0.55), RightArm: [-0.9, 0, 0.2] }, { t: B('pick') + 1.2, ...GBEND(0.3), ...AIM }]),
    { prop: 'bottle', propFrom: B('pick') - L(43) + 0.4 }) } }));
shot(B('switch'), GSHOT({ aperture: 0.001, bloom: 0.1, exposure: 0.85, focus: 'bottle', camRel: 'bottle', camEase: 'sin', cam: botCam(L(44) - B('switch'), PI, [[-2, 18, -3], [-1.2, -1, -9.8]], [[2, 17.5, -2.5], [1.2, -1, -9.8]], 50, 48),
  actors: { ...jarCrowd(), grubbs: grubbsBench([[0, 'grubbsSly']], [{ t: 0, ...GBEND(0.3), ...AIM }], { prop: 'bottle' }) }, sw: 0 }));

// ================= 31. UP HIS SLEEVE TO HIS SHOULDER =================
const REACH = { LeftArm: [-1.25, 0.25, -0.15] };
shot(L(44), GSHOT({ aperture: 0.0008, focus: 'hero', camEase: 'sin', cam: cam(B('runup') - L(44), [[-508, 76, 1020], [-500, 92, 1050]], [[-509, 76, 1019], [-502, 86, 1045]], 58, 56),
  actors: { ...jarCrowd(), hero: hero(HW, 0, [[0, 'scared'], [B('runup') - L(44) - 0.4, 'determined']], [{ t: 0, ...SCARED }]),
    grubbs: grubbsBench([[0, 'grubbsEvil']], K(L(44), [{ t: L(44), ...GBEND(0.3), ...AIM }, { t: B('reach'), ...GBEND(0.35), ...AIM }, { t: B('runup') - 0.1, ...GBEND(0.5), ...AIM, ...REACH }]), { prop: 'bottle' }) } }));
const armRun = (from) => ({ attachL: { key: 'grubbs', bone: 'LeftArm', local: lt => [0, lerp(-1.75, -0.15, ramp(lt + from, B('runup'), B('shoulder'))), 0.53], yawOf: true }, rotY: PI, faces: [[0, 'determined']], keys: [{ t: 0, ...IDLE }], extra: runX(16) });
shot(B('runup'), GSHOT({ aperture: 0.0006, focus: 'hero', camEase: 'sin', cam: cam(B('shoulder') - B('runup'), [[-600, 118, 992], [-545, 90, 1020]], [[-602, 122, 995], [-535, 105, 1060]], 58, 56),
  actors: { ...jarCrowd(), hero: armRun(0), grubbs: grubbsBench([[0, 'grubbsMad']], [{ t: 0, ...GBEND(0.5), ...AIM, ...REACH }, { t: 1.2, ...GBEND(0.2), ...AIM, ...REACH, Head: [0, 0.6, 0] }], { prop: 'bottle' }) } }));
const SHOULDER = [0.75, 2.0, 0];
const onShoulder = (faces, keys, extra = {}) => ({ attachL: { key: 'grubbs', bone: 'Torso', local: SHOULDER, yawOf: true }, rotY: PI, faces, keys: keys || [{ t: 0, ...CLING }], ...extra });
shot(B('shoulder'), GSHOT({ aperture: 0.001, focus: 'hero', camEase: 'sin', cam: cam(L(45) - B('shoulder'), [[-575, 150, 1010], [-521, 122, 1078]], [[-566, 141, 1032], [-521, 122, 1078]], 30, 30),
  actors: { ...jarCrowd(), hero: onShoulder([[0, 'determined']], [{ t: 0, ...IDLE, Head: [0, -0.6, 0] }]), grubbs: grubbsBench([[0, 'grubbsMad']], [{ t: 0, ...GBEND(0.1), ...AIM, Head: [0, 0.7, 0] }], { prop: 'bottle' }) } }));

// ================= 32. HE SPUN AROUND, SLAPPING; JARS FALL =================
const GS = [-568, 0, 1110];
const spinYaw = (from) => lt => { const t = lt + from; return PI + (2 * PI + PI / 2 + PI) * ease.io(ramp(t, B('spin'), B('jumpB') - 0.2)); };
const SLAP = { LeftArm: [-2.7, 0, -0.9] };
const grubbsSpin = (from, extra = {}) => ({ pos: GB, rotY: spinYaw(from), path: { p: GS, from: B('spin') - from, to: B('knock') - from, e: 'io' }, faces: [[0, 'grubbsMad']],
  keys: K(from, [{ t: from, ...GBEND(0.1), ...AIM }, { t: B('slapN'), ...AIM, Head: [0, -0.4, 0.3], ...SLAP }, { t: B('slapN') + 0.25, ...AIM, LeftArm: [-1.6, 0, 0.3] }, { t: B('slapN') + 0.5, ...AIM, ...SLAP }, { t: B('slapN') + 0.8, ...AIM, LeftArm: [-1.6, 0, 0.3] }, { t: B('slapN') + 1.1, ...AIM, ...SLAP }, { t: B('slapN') + 1.4, ...AIM, LeftArm: [-0.4, 0, 0.3] }]),
  extra: stepX(9, 0.3), prop: 'bottle', ...extra });
shot(L(45), GSHOT({ aperture: 0, wide: true, camEase: 'sin', cam: cam(B('knock') - L(45), [[-390, 150, 1215], [-540, 110, 1100]], [[-400, 148, 1210], [-570, 110, 1105]], 50, 50),
  actors: { ...jarCrowd(), hero: onShoulder([[0, 'scared']]), grubbs: grubbsSpin(L(45)) } }));
shot(B('knock'), GSHOT({ aperture: 0, wide: true, knock: B('knock'), camEase: 'sin', cam: cam(L(46) - B('knock'), [[-480, 60, 1240], [-610, 70, 1120]], [[-482, 56, 1238], [-610, 50, 1120]], 58, 58),
  actors: { ...jarCrowd(), hero: onShoulder([[0, 'scared']]), grubbs: grubbsSpin(B('knock')) } }));

// ================= 33. ONTO THE BOTTLE: PUSH THE SWITCH =================
const GHOLD = { ...AIM, LeftArm: [-0.3, 0, 0.3], Torso: [0, 0, 0], Head: [0.35, 0, 0] };
const GSY = PI + 2 * PI + PI / 2 + PI;                     // where the spin ends
const grubbsHold = (faces, keys, extra = {}) => ({ pos: GS, rotY: GSY, faces, keys: keys || [{ t: 0, ...GHOLD }], prop: 'bottle', ...extra });
const BOT = [0.13, -0.2, 0.085];                             // standing on top of the trigger head, beside the switch
const onBot = (faces, keys, off = BOT, extra = {}) => ({ onBottle: { of: 'grubbs', off }, rotY: 0, faces, keys, ...extra });
shot(L(46), GSHOT({ aperture: 0.0008, bloom: 0.1, exposure: 0.85, focus: 'hero', knock: B('knock'), camRel: 'bottle', camEase: 'sin', cam: botCam(B('wrap') - L(46), GSY, [[-14, 18, -2], [0, 0, -9]], [[-12, 15, -3], [0, -1, -9]], 46, 42),
  actors: { ...jarCrowd(), grubbs: grubbsHold([[0, 'grubbsMad']]), hero: onBot([[0, 'determined']], [{ t: 0, ...CHEER, LeftLeg: [-0.7, 0, 0] }, { t: 0.6, ...IDLE }], lt => { const k = ease.in(ramp(lt, 0.1, 0.65)); return [BOT[0], BOT[1], BOT[2] + (1 - k) * 1.2]; }) } }));
shot(B('wrap'), GSHOT({ aperture: 0.0012, bloom: 0.1, exposure: 0.85, focus: 'hero', knock: B('knock'), camRel: 'bottle', camEase: 'sin', sw: [0, 1, B('push') - B('wrap'), B('clickG') - B('wrap')], cam: botCam(L(47) - B('wrap'), GSY, [[-9, 14, -3], [0, -0.5, -9.8]], [[-8, 13, -4], [0, -0.5, -9.8]], 40, 36),
  actors: { ...jarCrowd(), grubbs: grubbsHold([[0, 'grubbsMad']]), hero: onBot([[0, 'determined'], [B('push') - B('wrap'), 'fierce']], [{ t: 0, ...CLING }, { t: B('push') - B('wrap'), ...PUSH }], BOT, { extra: during(B('push') - B('wrap'), 9, shiver(0.06)) }) } }));
FLASHES.push([B('clickG'), 0.25, '#ffe080', 0.25]);
shot(L(47), GSHOT({ aperture: 0.0014, focus: 'bottle', knock: B('knock'), camRel: 'bottle', camEase: 'sin', sw: 1, bloom: 0.15, exposure: 0.85, cam: botCam(L(48) - L(47), GSY, [[0, 11, -6], [0, -1, -9.8]], [[0, 10, -6.5], [0, -1, -9.8]], 30, 26),
  actors: { ...jarCrowd(), grubbs: grubbsHold([[0, 'grubbsMad']]), hero: onBot([[0, 'cheer']], [{ t: 0, ...CHEER }], [BOT[0] + 0.05, BOT[1] + 0.05, BOT[2]], { extra: cheerX }) } }));

// ================= 34. SQUEEZE: THE GOLD SPRAY HITS ME =================
const GB2 = [-505, 0, 1082];
const grubbsAim = (faces, keys, extra = {}) => ({ pos: GB2, rotY: PI, faces, keys, prop: 'bottle', ...extra });
const AIMD = { Torso: [0.3, 0, 0], RightArm: [-1.15, 0, 0.05], LeftArm: [-0.3, 0, 0.3], Head: [0.45, 0, 0] };
shot(L(48), GSHOT({ aperture: 0.0006, focus: 'grubbs', knock: B('knock'), sw: 1, camEase: 'sin', squeeze: [B('squeeze') - L(48)], cam: cam(B('hit') - L(48), [[-560, 95, 1000], [-490, 85, 1050]], [[-558, 95, 1002], [-490, 85, 1050]], 62, 60),
  mist: goldMist(B('squeeze') - L(48), 3.0, { dirTo: [-505, 75, 1032], speed: 70, size: 4 }),
  actors: { ...jarCrowd(), hero: hero(HW, 0, [[0, 'scared']], [{ t: 0, ...SCARED }]), grubbs: grubbsAim([[0, 'grubbsEvil']], [{ t: 0, ...GBEND(0.3), ...AIM }, { t: 0.5, ...AIMD }]) } }));
shot(B('hit'), GSHOT({ aperture: 0.0012, focus: 'hero', knock: B('knock'), sw: 1, camEase: 'sin', bloom: 0.8, squeeze: [0], cam: cam(L(49) - B('hit'), [[-497, 76.5, 1041], [-505, 74.6, 1032]], [[-498, 76.2, 1040], [-505, 74.6, 1032]], 44, 40),
  mist: goldMist(0, 1.4, { dirTo: [-505, 75, 1032], speed: 70, size: 4 }), sparkle: { on: 'hero', r: 1.8, h: 6, amt: 1, size: 0.35, col: '#ffd860' },
  actors: { ...jarCrowd(), hero: hero(HW, 0, [[0, 'shocked']], [{ t: 0, ...COVER }, { t: 1.0, ...IDLE, LeftArm: [0, 0, 0.6], RightArm: [0, 0, -0.6] }], { extra: shiver(0.05) }), grubbs: grubbsAim([[0, 'grubbsEvil']], [{ t: 0, ...AIMD }]) } }));

// ================= 35. BIGGER. BIGGER. NORMAL SIZE. =================
FLASHES.push([B('rocket'), 0.35, '#fff0b0', 0.35]);
const GH = [-480, 0, 1072], GG = [-480, 0, 1155];
const growS = lt => { const t = lt + B('rocket'); const st = [[B('rocket'), 1, 6], [B('bigger1'), 6, 14], [B('bigger2'), 14, 22], [B('normal'), 22, 30]]; let s = 1;
  for (const [b, a, c] of st) if (t >= b) s = lerp(a, c, ease.back(clamp01((t - b) / 0.35))); return s; };
shot(L(49), GSHOT({ aperture: 0, wide: true, knock: B('knock'), sw: 1, camEase: 'sin', span: 120, cam: cam(L(50) - L(49), [[-590, 130, 998], [-500, 75, 1080]], [[-592, 150, 996], [-480, 95, 1100]], 60, 64),
  shake: [B('rocket'), B('bigger1'), B('bigger2'), B('normal')].map(b => [b - L(49), b - L(49) + 0.4, 1]), shakeCam: 1.2,
  sparkle: { on: 'hero', r: 1.6, h: 5.5, amt: lt => 1 - ramp(lt, 2.4, 3.2), size: 0.35, col: '#ffd860' },
  actors: { ...jarCrowd(), hero: hero(HW, 0, [[0, 'shocked'], [B('normal') - L(49), 'proud']], [{ t: 0, ...CHEER }, { t: 2.0, ...IDLE }], { scale: growS, path: { p: GH, from: 0.3, to: 1.4, e: 'io' } }),
    grubbs: grubbsAim([[0, 'shocked']], [{ t: 0, ...AIMD }, { t: 1, ...IDLE, Torso: [-0.15, 0, 0], RightArm: [-1.0, 0, 0] }], { path: { p: GG, from: 0.6, to: 2.6, e: 'io' }, extra: during(0.6, 2.6, stepX(6, 0.4)) }) } }));

// ================= 36. I GRABBED THE BOTTLE; FLIPPED IT TO SHRINK; ONE SPRAY =================
const heroBig = (faces, keys, extra = {}) => hero(GH, 0, faces, keys, { scale: NS, ...extra });
const grubbsGG = (faces, keys, extra = {}) => ({ pos: GG, rotY: PI, faces, keys, ...extra });
const gr = B('grabB') - L(50);
shot(L(50), GSHOT({ aperture: 0, wide: true, knock: B('knock'), camEase: 'sin', sw: 1, bottleOf: 'hero', span: 120, cam: cam(B('flip') - L(50), [[-340, 130, 1112], [-480, 105, 1112]], [[-342, 130, 1112], [-480, 107, 1112]], 66, 64),
  actors: { ...jarCrowd(), hero: heroBig([[0, 'fierce']], [{ t: 0, ...IDLE }, { t: gr, RightArm: [-1.6, 0, 0], LeftArm: [0, 0, 0.1] }, { t: gr + 0.5, RightArm: [-0.9, 0, 0.1] }], { prop: 'bottle', propFrom: gr + 0.25 }),
    grubbs: grubbsGG([[0, 'shocked'], [gr + 0.3, 'grubbsMad']], [{ t: 0, ...AIM }, { t: gr + 0.25, ...AIM }, { t: gr + 0.6, LeftArm: [-2.5, 0, 0.6], RightArm: [-2.5, 0, -0.6] }], { prop: 'bottle', propUntil: gr + 0.25 }) } }));
shot(B('flip'), GSHOT({ aperture: 0.001, focus: 'bottle', knock: B('knock'), camRel: 'bottle', bottleOf: 'hero', sw: [1, 0, 0.1, 0.35], cam: cam(B('gave') - B('flip'), [[-25, 20, -10], [0, 0, 5]], [[-22, 18, -8], [0, 0, 5]], 50, 48),
  actors: { ...jarCrowd(), hero: heroBig([[0, 'fierce']], [{ t: 0, RightArm: [-1.5, 0, 0], LeftArm: [-1.3, 0, -0.5] }], { prop: 'bottle' }), grubbs: grubbsGG([[0, 'grubbsMad']], [{ t: 0, LeftArm: [-2.5, 0, 0.6], RightArm: [-2.5, 0, -0.6] }]) } }));
shot(B('gave'), GSHOT({ aperture: 0.0004, focus: 'grubbs', knock: B('knock'), bottleOf: 'hero', sw: 0, squeeze: [0.05], cam: cam(L(51) - B('gave'), [[-420, 175, 1010], [-490, 125, 1155]], [[-422, 173, 1014], [-490, 125, 1155]], 44, 42),
  mist: greenMist(0.05, 0.9, { speed: 110, size: 6, spread: 0.16 }),
  actors: { ...jarCrowd(), hero: heroBig([[0, 'fierce']], [{ t: 0, RightArm: [-1.55, 0, 0] }], { prop: 'bottle' }), grubbs: grubbsGG([[0, 'grubbsMad']], [{ t: 0, LeftArm: [-2.5, 0, 0.6], RightArm: [-2.5, 0, -0.6] }]) } }));
shot(L(51), GSHOT({ aperture: 0.0006, focus: 'grubbs', knock: B('knock'), bottleOf: 'hero', sw: 0, camRel: 'grubbs', cam: cam(L(52) - L(51), [[14, 16, -72], [0, 14, 0]], [[12, 16, -66], [0, 14, 0]], 46, 44),
  mist: greenMist(-0.3, 0.6, { speed: 110, size: 6, spread: 0.16 }),
  actors: { ...jarCrowd(), hero: heroBig([[0, 'fierce']], [{ t: 0, RightArm: [-1.55, 0, 0] }], { prop: 'bottle' }), grubbs: grubbsGG([[0, 'shocked']], [{ t: 0, LeftArm: [-2.0, 0, 0.3], RightArm: [-2.0, 0, -0.3], Head: [-0.25, 0, 0] }]) } }));

// ================= 37. MR. GRUBBS, THE SIZE OF A GRAPE SEED =================
FLASHES.push([B('tinyG'), 0.4, '#c8ffb0', 0.35]);
const GT = [GG[0], 1, GG[2] - 10];
shot(L(52), GSHOT({ aperture: 0, wide: true, knock: B('knock'), bottleOf: 'hero', sw: 0, camEase: 'sin', span: 100, cam: cam(1.7, [[-430, 70, 1190], [-480, 40, 1150]], [[-445, 22, 1172], [-480, 4, 1146]], 52, 48),
  actors: { ...jarCrowd(), hero: heroBig([[0, 'fierce']], [{ t: 0, RightArm: [-1.0, 0, 0] }], { prop: 'bottle', path: { p: [-480, 0, 1110], from: 0.8, to: 1.7, e: 'io' }, extra: during(0.8, 1.7, stepX(6, 0.4)) }),
    grubbs: grubbsGG([[0, 'shocked']], [{ t: 0, LeftArm: [-2.0, 0, 0.3], RightArm: [-2.0, 0, -0.3] }], { scale: [NS, 1, 0.05, 0.75, 'in'], path: { p: GT, from: 0.4, to: 0.8 } }),
    }, sparkle: { on: 'grubbs', r: 1.2, h: 5, amt: lt => bump(lt, 0, 1.2), size: 0.3, col: '#9aff8a' } }));
shot(L(52) + 1.7, GSHOT({ aperture: 0.0016, focus: 'grubbs', knock: B('knock'), camEase: 'sin', near: 0.05, cam: cam(L(53) - L(52) - 1.7, [[GT[0] + 2, 2.6, GT[2] - 11], [GT[0], 4.2, GT[2]]], [[GT[0] + 1, 2.6, GT[2] - 7], [GT[0], 4.4, GT[2]]], 46, 40),
  actors: { ...jarCrowd(), hero: heroBig([[0, 'proud']], [{ t: 0, ...IDLE }], { pos: [-480, 0, 1110] }),
    grubbs: grubbsGG([[0, 'grubbsMad']], [{ t: 0, LeftArm: [-2.8, 0, 0.4], RightArm: [-2.8, 0, -0.4], Head: [-0.4, 0, 0] }], { pos: GT, scale: 1, extra: (t, p) => { const s = Math.sin(t * 11); p.LeftArm[2] += s * 0.4; p.RightArm[2] -= s * 0.4; p.y = Math.max(0, Math.sin(t * 11)) * 0.35; } }) } }));

// ================= 38. GROW ON EVERY JAR: THE STREET POPS BACK =================
const HJ = [-540, 0, 1050];
const POPS = ['n2', 'n3', 'n4', 'n5', 'n6', 'n0', 'n1', 'n7'];
const popT = i => B('pop1') + i * 0.22;
const popSpot = i => [-585 + (i % 2) * 18, 0, 1040 + i * 22];
shot(L(53), GSHOT({ aperture: 0, wide: true, knock: B('knock'), bottleOf: 'hero', sw: 1, camEase: 'sin', span: 120, squeeze: [0.1, 0.4, 0.7, 1.0], cam: cam(B('pop1') - L(53), [[-470, 190, 1235], [-615, 110, 1100]], [[-474, 188, 1232], [-618, 110, 1100]], 52, 52),
  mist: goldMist(0.05, 1.3, { dirTo: [-627, 125, 1110], speed: 120, size: 7, spread: 0.3 }),
  actors: { ...jarCrowd(), hero: hero(HJ, -PI / 2 + 0.1, [[0, 'fierce']], [{ t: 0, RightArm: [-1.55, 0, 0] }], { scale: NS, prop: 'bottle', extra: (t, p) => { p.RightArm[1] = Math.sin(t * 3) * 0.3; } }) } }));
{ const crowd = jarCrowd(POPS); POPS.forEach((k, i) => { const t0 = popT(i) - B('pop1'); crowd[k] = { pos: jarPos(JAR_OF[k]).map((v, j) => j === 1 ? v + 0.25 : v), rotY: PI / 2, idx: i, faces: [[0, 'scared'], [t0 + 0.3, 'cheer']],
    scale: [1, NS, t0, t0 + 0.45, 'out'], path: { p: popSpot(i), from: t0, to: t0 + 0.45, e: 'out' }, keys: [{ t: 0, LeftArm: [-1.5, 0, 0.25], RightArm: [-1.5, 0, -0.25] }, { t: t0 + 0.4, ...CHEER }], extra: (t, p, k2) => { if (t > t0 + 0.4) cheerX(t, p, k2); } }; });
  shot(B('pop1'), GSHOT({ aperture: 0, wide: true, knock: B('knock'), bottleOf: 'hero', sw: 1, camEase: 'sin', span: 160, cam: cam(B('cheer') - B('pop1'), [[-420, 170, 1242], [-600, 90, 1100]], [[-418, 174, 1244], [-600, 95, 1100]], 62, 62),
    hideJars: t => POPS.filter((k, i) => t > popT(i)).map(k => JAR_OF[k]),
    bursts: POPS.map((k, i) => ({ t0: popT(i), p: jarPos(JAR_OF[k]).map((v, j) => j === 1 ? v + 7 : v), s: 0.8, n: 30, floor: 1.5 })),
    actors: { ...crowd, hero: hero([-420, 0, 1060], -PI / 2, [[0, 'happy']], [{ t: 0, ...IDLE, RightArm: [-1.2, 0, 0] }], { scale: NS, prop: 'bottle' }) },
    sparkle: { on: [-600, 0, 1110], r: 40, h: 150, amt: 0.8, size: 1.5, col: '#ffe070' } })); }
// cheering outside the garage
{ const o = {}; for (let i = 0; i < 14; i++) { const a = i / 14 * 2 * PI, r = 55 + (i % 3) * 22; o['n' + i] = { pos: [-250 + Math.cos(a) * r, 0, 1125 + Math.sin(a) * r * 0.8], rotY: yaw([-250 + Math.cos(a) * r, 0, 1125 + Math.sin(a) * r], [-250, 0, 1125]), big: true, idx: i, faces: [[0, i % 3 ? 'cheer' : 'happy']], keys: [{ t: 0, ...CHEER }], extra: cheerX }; }
  shot(B('cheer'), { aperture: 0, wide: true, span: 200, camEase: 'sin', cam: cam(L(54) - B('cheer'), [[-60, 330, 760], [-260, 90, 1130]], [[-66, 340, 750], [-262, 90, 1130]], 66, 68),
    actors: { ...o, hero: hero([-250, 0, 1125], -0.9, [[0, 'cheer']], [{ t: 0, ...CHEER, RightArm: [-2.9, 0, -0.1] }], { scale: NS, prop: 'bottle', extra: cheerX }) }, sparkle: { on: [-250, 0, 1125], r: 120, h: 220, amt: 0.6, size: 2, col: '#ffe8a0' } }); }

// ================= 39. HE LIVES IN A JAR ON MY SHELF =================
const RJ = [3940, 100, 30];
const grubbsJar = (faces, extra = {}) => ({ jar: ROOMJAR, rotY: PI, scale: 1, faces, keys: [{ t: 0, LeftArm: [-1.6, 0, 0.3], RightArm: [-1.6, 0, -0.3] }], extra: (t, p) => { p.LeftArm[0] -= Math.max(0, Math.sin(t * 7)) * 0.4; p.RightArm[0] -= Math.max(0, Math.sin(t * 7 + 1.5)) * 0.4; p.y = Math.max(0, Math.sin(t * 5)) * 0.2; }, ...extra });
shot(L(54), { set: 'room', aperture: 0.0008, focus: 'grubbs', camEase: 'sin', cam: cam(L(55) - L(54), [[RJ[0] + 6, 112, -12], [RJ[0], 107, RJ[2]]], [[RJ[0] + 3, 109, 6], [RJ[0], 107, RJ[2]]], 42, 38),
  actors: { grubbs: grubbsJar([[0, 'grubbsMad']]) } });
// Mr. Whiskers watches him every single day
shot(L(55), { set: 'room', aperture: 0, wide: true, camEase: 'sin', winNight: lt => 0.5 - 0.5 * Math.cos(lt * 2 * PI / 1.1), cam: cam(L(56) - L(55), [[3965, 140, -150], [3965, 108, 30]], [[3965, 138, -140], [3965, 108, 30]], 26, 24),
  actors: { grubbs: grubbsJar([[0, 'grubbsMad']]) }, cr: { cat: { pos: [3990, 100, 30], rotY: -PI / 2, scale: 0.4, keys: [{ t: 0, sit: 1, head: 0.25, tail: 0.6 }] } } });

// ================= 40. THE BEETLE'S ROSE. THE END =================
const ROSEP = [500, 101, 930];
shot(L(56), { aperture: 0.0008, focus: 'c:beetle', camEase: 'sin', bloom: 0.45, cam: cam(B('rose') - L(56), [[565, 130, 865], [500, 100, 930]], [[560, 128, 870], [500, 101, 930]], 34, 30),
  actors: { hero: hero([475, 0, 972], yaw([475, 0, 972], [500, 0, 930]), [[0, 'happy']], [{ t: 0, ...IDLE, Head: [0.45, 0, 0] }], { scale: NS }) },
  cr: { beetle: { pos: ROSEP, rotY: -2.4, scale: 0.7, keys: [{ t: 0, open: 0, head: 0.3 }, { t: 1.2, open: 0.4, flap: 0.6 }, { t: 1.6, open: 0, flap: 0 }], extra: (lt, p) => { p.head = Math.sin(lt * 1.2) * 0.4; } } } });
shot(B('rose'), { aperture: 0, wide: true, camEase: 'sin', span: 200, cam: cam(DURATION + 1 - B('rose'), [[565, 130, 865], [500, 101, 930]], [[640, 280, 690], [420, 60, 1050]], 40, 52),
  actors: { hero: hero([475, 0, 972], yaw([475, 0, 972], [500, 0, 930]), [[0, 'happy']], [{ t: 0, ...IDLE, Head: [0.3, 0, 0] }, { t: 0.8, RightArm: [-2.9, 0, -0.3], Head: [-0.2, 0, 0] }], { scale: NS, extra: (t, p) => { if (t > 0.8) p.RightArm[2] -= Math.sin(t * 7) * 0.35; } }) },
  cr: { beetle: { pos: ROSEP, rotY: -2.4, scale: 0.7, keys: [{ t: 0, open: 0 }, { t: 1.0, open: 1, flap: 1 }, { t: 2.2, open: 1, flap: 1 }, { t: 2.6, open: 0, flap: 0 }] } } });

// ---------------- finish ----------------
S.sort((a, b) => a.from - b.from);
S.forEach((s, i) => { s.to = i + 1 < S.length ? S[i + 1].from : DURATION + 1; s.actors = s.actors || {};
  for (const d of Object.values(s.actors)) { if (!d) continue; d.faces = d.faces || [[0, 'neutral']]; d.keys = d.keys || [{ t: 0 }]; d.pos = d.pos || [0, 0, 0]; } });
export const SHOTS = S;
export { FLASHES };
