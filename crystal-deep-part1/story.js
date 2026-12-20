// "Crystal Deep, part 1: The Warm Crystal". Shots are tied to narration lines (LINES) and story beats (BEATS) from timeline.js.
// World coordinates (see util.js): the village is around (0, 0, 0), the market plaza at (-10, -12), the Baron's tower at (0, -120)
// with its balcony at y = 72, the mine gate at (-100, -70) facing +z, the lava canal between x = 60 and 76 (lava y = -24) with the
// rope bridge at z = 20, the ledge (y = -12) and crack (z 24.4-26.6) in its far wall; the deep tunnel set sits at x = 3000.
// Bone angles [x, y, z]: x < 0 swings a limb forward; LeftArm z > 0 / RightArm z < 0 raise arms sideways; Head x < 0 lifts the chin.
// rotY: 0 faces +z. Times in keys/faces/cam are seconds from shot start.
import { DURATION, LINES, BEATS, CAPTIONS } from './timeline.js';
import { TUN, TOWER, GATE, MARKET, CANAL, LEDGE, CRACK, LAKES, BRIDGE, riverZ } from './util.js';
export { DURATION, CAPTIONS, BEATS, LINES };

const L = i => LINES[i].from, E = i => LINES[i].to, B = k => BEATS[k];
const PI = Math.PI;
const TX = TUN.x;
const yaw = (a, b) => Math.atan2(b[0] - a[0], b[2] - a[2]);

// ---------------- poses ----------------
const idle = { Head: [0, 0, 0], LeftArm: [0, 0, 0.06], RightArm: [0, 0, -0.06] };
const MOOD = {
  idle: { faces: [[0, 'neutral']], keys: [{ t: 0, ...idle }], extra(t, p, i) { p.Head[1] += Math.sin(t * 0.8 + i) * 0.2; } },
  happy: { faces: [[0, 'happy']], keys: [{ t: 0, ...idle }], extra(t, p, i) { p.Head[1] += Math.sin(t * 0.8 + i) * 0.2; p.Head[0] += Math.sin(t * 1.7 + i) * 0.05; } },
  look: { faces: [[0, 'worried']], keys: [{ t: 0, Head: [0.15, 0, 0], LeftArm: [-0.2, 0, 0.1], RightArm: [-0.2, 0, -0.1] }] },
  lookup: { faces: [[0, 'scared']], keys: [{ t: 0, Head: [-0.55, 0, 0], LeftArm: [-0.4, 0, 0.6], RightArm: [-0.4, 0, -0.6] }], extra(t, p, i) { p.Head[1] += Math.sin(t * 1.5 + i) * 0.25; } },
  awe: { faces: [[0, 'shocked']], keys: [{ t: 0, Head: [-0.45, 0, 0], LeftArm: [-0.2, 0, 0.3], RightArm: [-0.2, 0, -0.3] }] },
  scared: { faces: [[0, 'scared']], keys: [{ t: 0, Head: [-0.2, 0, 0], LeftArm: [-1.2, 0, 0.5], RightArm: [-1.2, 0, -0.5], Torso: [-0.08, 0, 0] }], extra(t, p, i) { p.Head[1] += Math.sin(t * 2 + i) * 0.15; } },
  shoulder: { faces: [[0, 'neutral']], keys: [{ t: 0, Head: [0.1, 0, 0], RightArm: [-2.7, 0, 0.25], LeftArm: [0, 0, 0.06] }] },     // pickaxe on the shoulder
  guard: { faces: [[0, 'determined']], keys: [{ t: 0, Head: [0.1, 0, 0], LeftArm: [-1.0, 0, 0.1], RightArm: [-0.1, 0, -0.08] }], extra(t, p, i) { p.Head[1] += Math.sin(t * 0.9 + i) * 0.3; } },
  run: { faces: [[0, 'scared']], keys: [{ t: 0, Torso: [0.18, 0, 0] }],
    extra(t, p, i) { const ph = t * 13 + i, s = Math.sin(ph); p.LeftLeg[0] = -s * 1.0; p.RightLeg[0] = s * 1.0; p.LeftArm[0] = s * 1.1; p.RightArm[0] = -s * 1.1; p.y = Math.abs(Math.cos(ph)) * 0.35; } },
  pant: { faces: [[0, 'scared']], keys: [{ t: 0, Torso: [0.25, 0, 0], Head: [-0.15, 0, 0], LeftArm: [-0.5, 0, 0.25], RightArm: [-0.5, 0, -0.25] }],
    extra(t, p) { const b = Math.sin(t * 9) * 0.07; p.Torso[0] += b; p.Head[0] -= b; p.LeftArm[2] += b; p.RightArm[2] -= b; } },
  cheerful: { faces: [[0, 'happy']], keys: [{ t: 0, Head: [-0.1, 0, 0], LeftArm: [-0.3, 0, 0.2], RightArm: [-0.4, 0, -0.2] }], extra(t, p, i) { p.Head[2] = Math.sin(t * 2 + i) * 0.08; } },
};
const M = (m, extra = {}) => ({ ...MOOD[m], ...extra });
// villagers
const crowd = (list, start = 0) => { const o = {}; list.forEach(([x, z, r, m, extra], i) => { o['crowd' + (start + i)] = { pos: [x, 0, z], ground: true, rotY: r, ...MOOD[m || 'idle'], idx: start + i, ...(extra || {}) }; }); return o; };
const S = [];
const shot = (from, def) => S.push({ from, ...def });
const cam = (dur, a, b, fa = 46, fb = fa, extra = {}) => [{ t: 0, pos: a[0], look: a[1], fov: fa, ...extra }, { t: dur, pos: b[0], look: b[1], fov: fb }];
// pickaxe swing, two hands; strike at time s (relative)
const swing = (period, ph = 0) => (t, p) => { const u = ((t + ph) % period) / period, k = u < 0.55 ? -Math.sin(u / 0.55 * PI / 2) : -Math.cos((u - 0.55) / 0.45 * PI / 2);
  const a = -2.9 * (u < 0.55 ? u / 0.55 : 1 - (u - 0.55) / 0.45) - 0.6; p.RightArm = [a, 0, 0.35]; p.LeftArm = [a, 0, -0.35]; p.Torso[0] = 0.12 + (u > 0.55 ? 0.25 * (1 - (u - 0.55) / 0.45) : 0); };

// ================= 1. THE CRYSTAL DEEP =================
shot(0, { aperture: 0, wide: true, camEase: 'sin', cam: cam(B('tour'), [[70, 26, 150], [10, 230, -60]], [[56, 34, 128], [0, 18, -60]], 62, 58), actors: {} });
shot(B('tour'), { aperture: 0, wide: true, camEase: 'sin', cam: cam(B('falls') - B('tour'), [[-140, 205, 20], [-40, 238, -110]], [[-90, 212, -40], [10, 240, -160]], 58, 52), actors: {}, far: 3000 });
{ const [fx, fy, fz] = LAKES[0].fall;
  shot(B('falls'), { aperture: 0, gtao: false, wide: true, camEase: 'sin', cam: cam(B('lava') - B('falls'), [[-262, 9, -178], [fx + 10, 55, fz + 12]], [[-276, 6, -190], [fx + 12, 30, fz + 16]], 56, 54), actors: {} }); }
shot(B('lava'), { aperture: 0, wide: true, camEase: 'sin', cam: cam(B('shrooms') - B('lava'), [[68, 14, -190], [68, -20, -120]], [[68, 10, -160], [68, -22, -90]], 54, 54), actors: {} });
shot(B('shrooms'), { aperture: 0.0006, wide: true, focus: [-140, 8, 58], camEase: 'sin', cam: cam(B('village') - B('shrooms'), [[-95, 10, 20], [-160, 22, 80]], [[-102, 12, 28], [-164, 26, 84]], 50, 48), actors: {} });

// ================= 2. GLIMMER HOLLOW =================
shot(B('village'), { aperture: 0, wide: true, camEase: 'sin', cam: cam(L(7) - B('village'), [[58, 52, 96], [0, 0, 6]], [[30, 30, 70], [-12, 2, -6]], 50, 50),
  actors: crowd([[-14, 2, 0.6, 'happy', { walk: { speed: 1.6, until: 99, cadence: 6 } }], [-6, -24, 2.5, 'idle'], [6, -14, -1.4, 'idle', { walk: { speed: 1.4, until: 99, cadence: 6 } }], [-22, -14, 1.2, 'happy'],
    [14, 18, 0.2, 'idle', { walk: { speed: 1.5, until: 99, cadence: 6 } }], [-30, 22, 2.0, 'idle', { walk: { speed: 1.2, until: 99, cadence: 6 } }], [-4, 30, 1.6, 'happy'], [20, -4, -2.6, 'idle', { walk: { speed: 1.4, until: 99, cadence: 6 } }]]) });
const MK = MARKET;
shot(L(7), { aperture: 0.0008, focus: 'crowd2', camEase: 'sin', cam: cam(B('baron0') - L(7) - 0.1, [[MK.x + 14, 5, MK.z + 4], [MK.x - 2, 3.4, MK.z - 2]], [[MK.x + 12, 4.6, MK.z + 2], [MK.x - 4, 3.6, MK.z - 3]], 48, 46),
  actors: { ...crowd([[MK.x + 4, MK.z + 2, -2.2, 'shoulder', { prop: 'pickaxe', walk: { speed: 2.2, until: 99, cadence: 7 } }], [MK.x + 1, MK.z - 3, 1.0, 'shoulder', { prop: 'pickaxe', walk: { speed: 2.0, until: 99, cadence: 7 } }],
    [MK.x - 1, MK.z + 1, 2.3, 'cheerful'], [MK.x - 3, MK.z - 1.5, -0.8, 'cheerful'], [MK.x + 6, MK.z - 5, 0.4, 'shoulder', { prop: 'pickaxe', walk: { speed: 1.8, until: 99, cadence: 7 } }],
    [MK.x - 7, MK.z + 4, 2.8, 'idle'], [MK.x + 2, MK.z + 7, -2.8, 'shoulder', { prop: 'pickaxe', walk: { speed: 2.1, until: 99, cadence: 7 } }], [MK.x - 5, MK.z - 7, 0.6, 'idle']]) } });
const BAR = [TOWER.x, TOWER.balY, TOWER.z + TOWER.balR - 2.4];
const baron = (faces = [[0, 'baron']], keys = [{ t: 0, Head: [0.1, 0, 0], LeftArm: [-0.2, 0, 0.1], RightArm: [-0.2, 0, -0.1] }], extra) => ({ pos: BAR, rotY: 0, faces, keys, ...(extra ? { extra } : {}) });
shot(B('baron0') - 0.1, { aperture: 0, wide: false, focus: 'baron', towerGlow: 0.4, exposure: 0.75, bloom: 0.3, env: 0.3, cam: cam(B('tower') - B('baron0') + 0.1, [[14, 70, BAR[2] + 24], [0, 76, BAR[2]]], [[10, 73, BAR[2] + 18], [0, 76.2, BAR[2]]], 34, 30), actors: { baron: baron() } });
shot(B('tower'), { aperture: 0, wide: true, camEase: 'sin', cam: cam(L(9) - B('tower'), [[34, 6, -38], [0, 14, -118]], [[30, 12, -46], [0, 190, -120]], 62, 62), actors: { baron: baron() } });

// ================= 3. THE BELL, THE MINE =================
{ const G = GATE, cols = [];
  for (let i = 0; i < 10; i++) cols.push([G.x + (i % 2 ? 2 : -2), G.z + 22 + Math.floor(i / 2) * 3.4, PI, 'shoulder', { prop: 'pickaxe', walk: { speed: 2.6, until: 99, cadence: 7, from: 0.3 + (i % 3) * 0.1 } }]);
  shot(L(9), { aperture: 0, wide: true, cam: cam(B('tunnel') - L(9), [[G.x + 16, 7, G.z + 40], [G.x, 11, G.z]], [[G.x + 13, 6, G.z + 34], [G.x, 9, G.z]], 52, 50),
    actors: { ...crowd(cols), hero: { pos: [G.x - 2, 0, G.z + 39], ground: true, rotY: PI, ...MOOD.shoulder, prop: 'pickaxe', walk: { speed: 2.6, until: 99, cadence: 7 } },
      nib: { pos: [G.x + 2, 0, G.z + 39.5], ground: true, rotY: PI, ...MOOD.shoulder, faces: [[0, 'happy']], prop: 'pickaxe', walk: { speed: 2.6, until: 99, cadence: 7 } } } }); }

// ================= 4. THE DEEPEST TUNNEL =================
const HERO_T = [TX - 1.9, 0, -8.3];
const heroMine = (extra = {}) => ({ pos: HERO_T, rotY: -PI / 2, faces: [[0, 'determined']], keys: [{ t: 0, Torso: [0.12, 0, 0] }], prop: 'pickaxe', propRot: [PI / 2, 0, 0], ...extra });
const nibMine = (extra = {}) => ({ pos: [TX + 2.2, 0, -2.5], rotY: PI / 2 + 0.3, faces: [[0, 'determined']], keys: [{ t: 0, Torso: [0.12, 0, 0] }], prop: 'pickaxe', propRot: [PI / 2, 0, 0], extra: swing(1.3, 0.4), ...extra });
shot(B('tunnel'), { set: 'tunnel', aperture: 0.0008, camEase: 'sin', cam: cam(L(11) - B('tunnel'), [[TX + 2.6, 3.6, 6], [TX - 1, 3, -7]], [[TX + 1.6, 3.4, 2], [TX - 1.2, 3, -8]], 48, 46),
  actors: { hero: heroMine({ extra: (t, p) => { if (t < 3.6) swing(1.5)(t, p); else { const k = Math.min(1, (t - 3.6) * 2); p.RightArm = [-2.4 * k, 0, -0.1]; p.LeftArm = [-0.2, 0, 0.1]; p.Head = [0.25 * k, 0, 0]; p.Torso[0] = 0.05; } }, faces: [[0, 'determined'], [3.6, 'worried']] }),
    nib: nibMine({ faces: [[0, 'determined'], [3.9, 'worried']], extra: (t, p) => { if (t < 3.9) swing(1.3, 0.4)(t, p); else { p.RightArm = [-0.4, 0, -0.1]; p.LeftArm = [-1.6, 0, 0.6]; p.Head = [-0.1, 0, 0.1]; } } }) } });
shot(L(11), { set: 'tunnel', aperture: 0.0012, focus: 'egg', egg: 'wall', cam: cam(L(12) - L(11), [[TX - 1.0, 3.8, -2.2], [TX - 3.5, 3.0, -8.2]], [[TX - 1.1, 3.7, -2.7], [TX - 3.5, 3.0, -8.2]], 58, 56),
  actors: { hero: heroMine({ extra: (t, p) => { const hit = B('hit') - L(11) - 0.1; const u = t < hit - 0.7 ? 0 : t < hit ? (t - hit + 0.7) / 0.7 : 1;
    const a = t < hit - 0.7 ? -0.6 - 2.3 * Math.min(1, t / 0.6) : t < hit ? -2.9 + 2.5 * ((t - hit + 0.7) / 0.7) ** 2 : -0.4 - Math.max(0, 0.3 - (t - hit)) ; p.RightArm = [a, 0, 0.35]; p.LeftArm = [a, 0, -0.35]; p.Torso[0] = 0.1 + u * 0.2; }, faces: [[0, 'determined'], [B('hit') - L(11) + 0.2, 'shocked']] }) } });
shot(L(12), { set: 'tunnel', aperture: 0.002, focus: 'egg', egg: 'wall', camEase: 'sin', cam: cam(L(13) - L(12), [[TX + 0.2, 3.2, -6], [TX - 4.3, 2.5, -8]], [[TX - 0.6, 3.0, -6.6], [TX - 4.3, 2.5, -8]], 36, 32), actors: {} });
const reach = { RightArm: [-1.25, 0, 0.12], LeftArm: [-0.2, 0, 0.1], Torso: [0.15, 0, 0], Head: [0.2, 0, 0] };
shot(L(13), { set: 'tunnel', aperture: 0.0016, focus: 'egg', egg: 'wall', cam: cam(L(14) - L(13), [[TX - 1.3, 4.0, -2.3], [TX - 3.7, 3.0, -8.6]], [[TX - 1.4, 3.9, -2.8], [TX - 3.7, 3.0, -8.6]], 56, 54),
  actors: { hero: { pos: [TX - 1.9, 0, -9.4], rotY: -PI / 2, faces: [[0, 'curious'], [B('warm') - L(13), 'shocked']], keys: [{ t: 0, RightArm: [-0.3, 0, 0], Torso: [0.05, 0, 0] }, { t: 0.7, ...reach }] } } });
shot(L(14), { set: 'tunnel', aperture: 0.0014, focus: 'hero', egg: 'wall', cam: cam(L(15) - L(14), [[TX - 3.5, 4.0, -3.5], [TX - 2.0, 3.8, -9.4]], [[TX - 3.4, 4.0, -3.9], [TX - 2.0, 3.8, -9.4]], 50, 46),
  actors: { hero: { pos: [TX - 1.9, 0, -9.4], rotY: -PI / 2, faces: [[0, 'shocked']], keys: [{ t: 0, ...reach }],
    extra(t, p) { for (const b of [B('thump1'), B('thump2')]) { const d = t - (b - L(14)); if (d > 0 && d < 0.3) p.Torso[0] -= Math.sin(d / 0.3 * PI) * 0.06; } } } } });
shot(L(15), { set: 'tunnel', aperture: 0.0009, focus: 'nib', cam: cam(L(16) - L(15), [[TX - 0.2, 4.6, -15], [TX + 1.2, 3.4, -4]], [[TX - 0.1, 4.6, -14.5], [TX + 1.2, 3.5, -3.6]], 40, 38),
  egg: 'hand', eggAt: { off: [1.0, -2.25, -0.7] },
  actors: { hero: { pos: [TX - 1.9, 0, -9.4], rotY: -PI / 2 + 0.6, faces: [[0, 'shocked']], keys: [{ t: 0, RightArm: [-1.25, 0, 0.32], LeftArm: [-1.25, 0, -0.32], Head: [0.3, 0, 0] }] },
    nib: { pos: [TX + 1.2, 0, -5.5], rotY: PI + 0.5, faces: [[0, 'scared'], [1.6, 'worried']], path: { p: [TX + 2.2, 0, -1.8], from: 0, to: 1.8 },
      keys: [{ t: 0, LeftArm: [-1.6, 0, 0.5], RightArm: [-1.6, 0, -0.5], Head: [0.1, 0, 0] }, { t: 1.8, LeftArm: [-1.2, 0, 0.3], RightArm: [-1.9, 0, -0.2] }, { t: 2.6, LeftArm: [-1.0, 0, 0.6], RightArm: [-1.3, 0, -0.6] }],
      extra(t, p) { if (t < 1.8) { const s = Math.sin(t * 9); p.LeftLeg[0] = s * 0.6; p.RightLeg[0] = -s * 0.6; } else p.RightArm[0] += Math.sin(t * 7) * 0.15; } } } });
shot(L(16), { set: 'tunnel', aperture: 0.0012, focus: 'hero', bag: true, eggAt: { off: [1.0, -2.25, -0.7] }, cam: cam(E(16) + 0.8 - L(16), [[TX + 0.4, 4.4, -2.6], [TX - 1.9, 3.2, -9.4]], [[TX + 0.2, 4.3, -3.2], [TX - 1.9, 3.0, -9.4]], 52, 50),
  actors: { hero: { pos: [TX - 1.9, 0, -9.4], rotY: -PI / 2 + 1.3, faces: [[0, 'determined']], keys: [{ t: 0, RightArm: [-1.25, 0, 0.32], LeftArm: [-1.25, 0, -0.32], Head: [0.35, 0, 0] }, { t: B('hid') - L(16), RightArm: [-0.6, 0, 0.5], LeftArm: [-0.5, 0, -0.1], Head: [0.45, 0, 0.2] }, { t: B('hid') - L(16) + 0.6, RightArm: [-0.2, 0, -0.1], LeftArm: [-0.1, 0, 0.1], Head: [0.2, 0, 0] }] },
    nib: { pos: [TX + 3.2, 0, -6.0], rotY: -2.16, ...MOOD.look } } });

// ================= 5. THE MINE GATE =================
{ const G = GATE, line = [];
  for (let i = 0; i < 6; i++) line.push([G.x + 3, G.z + 3 + i * 2.6, 0.05, 'idle', { faces: [[0, 'worried']] }]);
  const guardCheck = (x, z, r, i) => ({ pos: [x, 0, z], ground: true, rotY: r, faces: [[0, 'determined']], keys: [{ t: 0, Head: [0.3, 0, 0], RightArm: [-0.9, 0, -0.1], LeftArm: [-0.3, 0, 0.1] }], prop2: 'lantern',
    extra(t, p) { p.RightArm[0] += Math.sin(t * 3 + i) * 0.3; p.Head[1] = Math.sin(t * 1.2 + i) * 0.3; } });
  shot(L(17), { aperture: 0, wide: false, focus: 'hero', cam: cam(B('glow') - 0.4 - L(17), [[G.x + 16, 6.5, G.z + 30], [G.x + 3, 3, G.z + 10]], [[G.x + 13, 5.5, G.z + 25], [G.x + 3, 3, G.z + 9]], 46, 44),
    actors: { ...crowd(line), hero: { pos: [G.x + 3, 0, G.z + 21], ground: true, rotY: PI, ...MOOD.look, walk: { speed: 0.6, until: 99, cadence: 6, swing: 0.4 } },
      nib: { pos: [G.x + 3.2, 0, G.z + 24], ground: true, rotY: PI, ...MOOD.look }, guard0: guardCheck(G.x + 5.5, G.z + 5.5, -1.6, 0), guard1: guardCheck(G.x + 0.5, G.z + 5.5, 1.6, 1) } });
  shot(B('glow') - 0.4, { aperture: 0.0016, focus: 'bag', cam: cam(L(18) - B('glow') + 0.4, [[G.x + 8.5, 4.6, G.z + 13], [G.x + 3.8, 3.2, G.z + 8]], [[G.x + 8.0, 4.4, G.z + 12.2], [G.x + 3.8, 3.1, G.z + 8]], 44, 40),
    actors: { hero: { pos: [G.x + 3, 0, G.z + 8], ground: true, rotY: PI - 0.4, ...MOOD.look, faces: [[0, 'worried']] }, guard0: guardCheck(G.x + 5.5, G.z + 5.5, -1.0, 0) } });
  // the guard grabs the hero's arm
  shot(L(18), { aperture: 0.0008, focus: 'hero', cam: cam(B('boom') - L(18), [[G.x + 11, 5.6, G.z + 17], [G.x + 4.1, 3.8, G.z + 7.2]], [[G.x + 10.6, 5.4, G.z + 16.3], [G.x + 4.1, 3.9, G.z + 7.2]], 48, 46),
    actors: { hero: { pos: [G.x + 3, 0, G.z + 8], ground: true, rotY: PI - 0.4, faces: [[0, 'worried'], [B('grab') - L(18), 'scared']], keys: [{ t: 0, LeftArm: [-0.2, 0, 0.1], RightArm: [-0.2, 0, -0.1] }, { t: B('grab') - L(18) + 0.15, LeftArm: [-0.4, 0, 0.6], RightArm: [-0.3, 0, -0.2], Torso: [-0.1, 0, 0] }] },
      guard0: { pos: [G.x + 5.2, 0, G.z + 6.4], ground: true, rotY: -1.2, faces: [[0, 'determined'], [B('grab') - L(18), 'fierce']], 
        keys: [{ t: 0, RightArm: [-0.5, 0, -0.1], LeftArm: [-0.3, 0, 0.1] }, { t: B('grab') - L(18), RightArm: [-1.5, 0.2, 0.25], LeftArm: [-0.3, 0, 0.1], Torso: [0.15, 0, 0] }] },
      nib: { pos: [G.x + 2.2, 0, G.z + 12], ground: true, rotY: PI - 0.2, ...MOOD.scared } } });
  // the voice booms from the top of the tower: everyone looks up
  shot(B('boom'), { aperture: 0, wide: true, focus: [0, 74, -95], cam: cam(L(19) - B('boom'), [[G.x + 8, 3.0, G.z + 16], [G.x + 50, 40, G.z - 20]], [[G.x + 8, 2.6, G.z + 16], [0, 70, -96]], 40, 30),
    actors: { hero: { pos: [G.x + 3, 0, G.z + 8], ground: true, rotY: 2.1, ...MOOD.lookup }, guard0: { pos: [G.x + 5.2, 0, G.z + 6.4], ground: true, rotY: 1.9, ...MOOD.lookup, prop2: 'lantern' },
      nib: { pos: [G.x + 2.2, 0, G.z + 12], ground: true, rotY: 2.2, ...MOOD.lookup }, baron: baron([[0, 'baronMad']]) } }); }
// "Bring me that crystal."
shot(L(19), { aperture: 0.0009, focus: 'baron', towerGlow: 0.4, exposure: 0.75, bloom: 0.3, env: 0.3, cam: cam(L(20) - L(19), [[3.5, 76.2, BAR[2] + 10], [0, 76.2, BAR[2]]], [[2.8, 76.0, BAR[2] + 8.5], [0, 76.3, BAR[2]]], 34, 32),
  actors: { baron: baron([[0, 'baronMad']], [{ t: 0, RightArm: [-0.2, 0, -0.1], LeftArm: [-0.2, 0, 0.1] }, { t: 0.45, RightArm: [-1.6, 0.0, 0.05], LeftArm: [-0.2, 0, 0.1], Head: [0.05, 0, 0] }]) } });
// the Crystal Baron: gold armour, crystal coat, eyes like lamps
shot(L(20), { aperture: 0.0008, focus: 'baron', towerGlow: 0.4, exposure: 0.75, bloom: 0.3, env: 0.3, camEase: 'sin', cam: cam(2.9, [[4.2, 73.2, BAR[2] + 7], [0, 73.6, BAR[2]]], [[-3.2, 75.0, BAR[2] + 6.8], [0, 75.4, BAR[2]]], 36, 36), actors: { baron: baron([[0, 'baron']], [{ t: 0, Head: [0.05, 0, 0], LeftArm: [-0.15, 0, 0.25], RightArm: [-0.15, 0, -0.25] }], (t, p) => { p.LeftArm[2] += Math.sin(t * 1.4) * 0.05; }) } });
shot(L(20) + 2.9, { aperture: 0.0012, focus: 'baron', towerGlow: 0.4, exposure: 0.75, bloom: 0.3, env: 0.3, camEase: 'sin', cam: cam(L(21) - L(20) - 2.9, [[1.4, 76.4, BAR[2] + 5.4], [0, 76.6, BAR[2]]], [[0.8, 76.5, BAR[2] + 4.2], [0, 76.7, BAR[2]]], 32, 28),
  actors: { baron: baron([[0, 'baron'], [2.4, 'baronGrin']], [{ t: 0, Head: [0.1, 0, 0] }, { t: 2.0, Head: [-0.05, 0.1, 0] }]) } });

// ================= 6. RUN =================
{ const G = GATE;
  shot(L(21), { aperture: 0, focus: 'hero', cam: cam(L(22) - L(21), [[G.x + 6, 4.6, G.z + 30], [G.x + 3.5, 3.2, G.z + 10]], [[G.x + 6, 4.4, G.z + 31], [G.x + 3.5, 3.2, G.z + 18]], 44, 44),
    actors: { hero: { pos: [G.x + 3, 0, G.z + 8], ground: true, rotY: 0.05, faces: [[0, 'fierce'], [0.6, 'scared']], keys: [{ t: 0, LeftArm: [-0.4, 0, 0.6], Torso: [-0.1, 0, 0], rotY: PI - 0.45 }, { t: 0.5, LeftArm: [0.3, 0, 0.3], Torso: [0.1, 0, 0], rotY: 0 }],
        path: { p: [G.x + 3.5, 0, G.z + 26], from: 0.55, to: 2.4, e: 'lin' }, extra(t, p) { if (t > 0.55) MOOD.run.extra(t, p, 0); } },
      guard0: { pos: [G.x + 5.2, 0, G.z + 6.4], ground: true, rotY: -1.2, faces: [[0, 'fierce'], [0.4, 'shocked']], prop2: 'lantern', keys: [{ t: 0, RightArm: [-1.5, 0.2, 0.25], Torso: [0.15, 0, 0] }, { t: 0.5, RightArm: [-0.4, 0, -0.6], Torso: [-0.2, 0, 0.25], rotZ: 0.25, x: 0.6 }] },
      nib: { pos: [G.x + 2.2, 0, G.z + 12], ground: true, rotY: 0.1, ...MOOD.run, path: { p: [G.x + 2, 0, G.z + 28], from: 0.4, to: 2.4, e: 'lin' } } } });
}
// the ground shakes: villagers in the market stumble and look around
shot(L(22), { aperture: 0, wide: true, focus: 'hero', cam: cam(L(23) - L(22), [[MK.x + 20, 5, MK.z + 20], [MK.x, 4, MK.z - 6]], [[MK.x + 19, 5.4, MK.z + 18], [MK.x, 5, MK.z - 8]], 50, 50), shakeCam: 0.5,
  actors: { hero: { pos: [MK.x + 8, 0, MK.z + 9], ground: true, rotY: PI + 0.6, ...MOOD.lookup, keys: [{ t: 0, Head: [-0.3, 0, 0], LeftArm: [-0.5, 0, 0.9], RightArm: [-0.5, 0, -0.9] }] }, nib: { pos: [MK.x + 10, 0, MK.z + 7], ground: true, rotY: PI + 0.9, ...MOOD.scared },
    ...crowd([[MK.x + 2, MK.z + 1, 2.3, 'lookup'], [MK.x - 3, MK.z - 2, -0.8, 'scared'], [MK.x - 6, MK.z + 5, 2.8, 'lookup'], [MK.x + 4, MK.z - 6, 0.4, 'scared'], [MK.x - 1, MK.z - 8, 0.2, 'lookup'], [MK.x + 7, MK.z - 2, -1.8, 'scared']].map(c => { c[4] = { shudder: 0.04 }; return c; })) } });

// ================= 7. THE DRILL MACHINE =================
shot(L(23), { aperture: 0, wide: true, lookAt: 'drill', lookK: 0.35, cam: cam(B('worm') - 0.2 - L(23), [[-10, 7, -46], [0, 9, -101]], [[-11, 6, -50], [0, 7, -96]], 48, 50), shakeCam: 0.4,
  actors: crowd([[-6, -56, PI - 0.3, 'scared', { path: { p: [-12, 0, -40], from: 1.4, to: 3.4, e: 'lin' }, ...MOOD.run, rotY: 0.2 }], [4, -58, PI + 0.2, 'scared', { path: { p: [10, 0, -42], from: 1.5, to: 3.4, e: 'lin' }, ...MOOD.run, rotY: -0.1 }]]) });
shot(B('worm') - 0.2, { aperture: 0.0002, exposure: 0.8, focus: 'drill', camFollow: 'drill', lookAt: 'drill', lookK: 1, cam: cam(L(24) - B('worm') + 0.2, [[-9, 3.5, 18], [0, 0, 0]], [[-11, 4.5, 14], [0, 0, 0]], 46, 50), shakeCam: 0.4, actors: {} });
shot(L(24), { aperture: 0, exposure: 0.85, wide: true, lookAt: 'drill', lookK: 0.4, cam: cam(B('split') - 0.3 - L(24), [[MK.x + 24, 9, MK.z + 22], [MK.x, 3, MK.z - 4]], [[MK.x + 27, 10, MK.z + 26], [MK.x + 6, 3, MK.z + 2]], 54, 54), shakeCam: 0.5,
  actors: crowd([[MK.x - 3, MK.z + 6, 2.6, 'run', { path: { p: [MK.x - 14, 0, MK.z + 14], from: 0, to: 2.4, e: 'lin' } }], [MK.x - 7, MK.z - 2, -2.0, 'run', { path: { p: [MK.x - 20, 0, MK.z - 8], from: 0, to: 2.4, e: 'lin' } }],
    [MK.x - 1, MK.z - 9, -2.6, 'run', { path: { p: [MK.x - 10, 0, MK.z - 22], from: 0, to: 2.4, e: 'lin' } }], [MK.x - 9, MK.z + 3, -1.5, 'run', { path: { p: [MK.x - 22, 0, MK.z + 4], from: 0, to: 2.4, e: 'lin' } }]]) });
shot(B('split') - 0.3, { aperture: 0, wide: true, cam: cam(B('fish') - 0.15 - B('split') + 0.3, [[-18, 10, 44], [12, 5, 19]], [[-20, 11, 46], [12, 6, 19]], 52, 52), shakeCam: 0.4, actors: {} });
{ const rx = 24, rz = riverZ(24);
  shot(B('fish') - 0.15, { aperture: 0, wide: true, cam: cam(L(25) - B('fish') + 0.15, [[rx - 26, 4, rz + 14], [rx, 2, rz]], [[rx - 28, 4.5, rz + 16], [rx + 3, 2, rz - 2]], 50, 50), shakeCam: 0.3, actors: {} }); }

// ================= 8. THE ROPE BRIDGE =================
const BZ = BRIDGE.z;
shot(L(25), { aperture: 0, wide: true, focus: 'hero', cam: cam(B('behind') - L(25) - 0.3, [[CANAL.x0 - 2, 5.5, BZ - 14], [40, 3, 26]], [[CANAL.x0 - 1, 5.0, BZ - 12], [50, 3, 22]], 50, 50),
  actors: { hero: { pos: [44, 0, 24], ground: true, rotY: yaw([44, 0, 24], [58, 0, 20]), ...MOOD.run, path: { p: [56, 0, 20.5], from: 0, to: B('behind') - L(25) - 0.3, e: 'lin' } },
    nib: { pos: [46.5, 0, 23], ground: true, rotY: yaw([46.5, 0, 23], [58, 0, 19.5]), ...MOOD.run, idx: 1, path: { p: [57.5, 0, 19.4], from: 0, to: B('behind') - L(25) - 0.3, e: 'lin' } } } });
shot(B('behind') - 0.3, { aperture: 0, wide: true, focus: 'hero', cam: cam(L(26) - B('behind') + 0.3, [[CANAL.x1 + 3, 5, BZ + 5], [CANAL.x0, 3, BZ]], [[CANAL.x1 + 3.5, 5.4, BZ + 6], [CANAL.x0 - 6, 3.5, BZ + 2]], 50, 50),
  actors: { hero: { bridge: { d: [16.2, 13.2, 0, 1.4], s: 0, hang: 0 }, rotY: PI / 2, ...MOOD.run, faces: [[0, 'scared']] }, nib: { bridge: { d: [16.8, 14.6, 0.1, 1.5], s: 0, hang: 0 }, rotY: PI / 2, ...MOOD.run, idx: 1 } } });
{ const S0 = S[S.length - 1]; S0.actors.hero.extra = (t, p) => { if (t < 1.4) MOOD.run.extra(t, p, 0); else { p.Head = [0, PI * 0.6, 0]; } }; S0.actors.nib.extra = (t, p) => { if (t < 1.5) MOOD.run.extra(t, p, 1); else { p.Head = [0, PI * 0.6, 0]; } }; }
// Nib cuts the ropes
shot(L(26), { aperture: 0.0012, focus: 'nib', cam: cam(L(27) - L(26), [[57, 4.6, 27.5], [60.3, 3.0, 20]], [[57.3, 4.4, 27.0], [60.3, 3.0, 20]], 48, 46),
  actors: { nib: { bridge: { d: 15.2, s: 0 }, rotY: -PI / 2 + 0.5, faces: [[0, 'fierce']], prop: 'knife', propRot: [-PI / 2, 0, 0],
      keys: [{ t: 0, RightArm: [-0.6, 0, 0], Torso: [0.1, 0, 0] }, { t: B('cut') - L(26) - 0.35, RightArm: [-2.4, 0, -0.5], Torso: [0.15, 0.3, 0] }, { t: B('cut') - L(26), RightArm: [-0.9, 0, 0.6], Torso: [0.35, -0.3, 0] }, { t: B('cut') - L(26) + 0.4, RightArm: [-2.2, 0, -0.4], Torso: [0.3, 0.2, 0] }, { t: B('cut') - L(26) + 0.75, RightArm: [-0.9, 0, 0.6], Torso: [0.35, -0.3, 0] }] },
    hero: { bridge: { d: 12, s: 0 }, rotY: -PI / 2, faces: [[0, 'scared']], keys: [{ t: 0, LeftArm: [-1.2, 0, 0.6], RightArm: [-0.6, 0, -0.9], Head: [-0.1, 0, 0] }] } } });
// the bridge drops and swings across to the far wall
const hangK = [{ t: 0, LeftArm: [-PI + 0.15, 0, 0.1], RightArm: [-PI + 0.15, 0, -0.1], LeftLeg: [-0.3, 0, 0], RightLeg: [0.2, 0, 0] }];
shot(L(27), { aperture: 0, wide: true, focus: 'hero', cam: cam(L(28) - L(27), [[68, -2, BZ - 30], [70, -6, BZ]], [[68, -4, BZ - 27], [72, -8, BZ]], 52, 52), shakeCam: 0.3,
  actors: { hero: { bridge: { d: 10.5, s: 1, hang: 1 }, rotY: PI / 2, faces: [[0, 'scared']], keys: hangK, extra(t, p) { p.LeftLeg[0] += Math.sin(t * 6) * 0.4; p.RightLeg[0] -= Math.sin(t * 6) * 0.4; } },
    nib: { bridge: { d: 16.0, s: -1, hang: 1 }, rotY: PI / 2, faces: [[0, 'scared']], keys: hangK, extra(t, p) { p.LeftLeg[0] += Math.sin(t * 7 + 1) * 0.4; p.RightLeg[0] -= Math.sin(t * 7 + 1) * 0.4; } } } });

// ================= 9. LAVA =================
const hanging = (d, s, i) => ({ bridge: { d, s, hang: 1 }, rotY: PI / 2, faces: [[0, 'scared']], keys: hangK, idx: i });
shot(L(28), { aperture: 0, wide: true, lookAt: 'drill', lookK: 0.5, cam: cam(B('steam') - L(28), [[73, -4, -8], [62, -10, 20]], [[73, -5, -7], [63, -14, 20]], 56, 56), shakeCam: 0.4,
  actors: { hero: hanging(10.5, 1, 0), nib: hanging(16.0, -1, 1) } });
shot(B('steam'), { aperture: 0, wide: true, cam: cam(L(30) - B('steam'), [[92, 26, -20], [66, -18, 22]], [[90, 24, -17], [66, -20, 22]], 54, 52), shakeCam: 0.2,
  actors: { hero: hanging(10.5, 1, 0), nib: hanging(16.0, -1, 1) } });
shot(L(30), { aperture: 0, wide: true, lookAt: 'drill', lookK: 0.6, cam: cam(L(31) - L(30), [[72, -19, 0], [66, -12, 25]], [[72.5, -18.5, 2], [66, -9, 25]], 54, 56), shakeCam: 0.3,
  actors: { hero: hanging(10.5, 1, 0), nib: hanging(16.0, -1, 1) } });

// ================= 10. THE CRACK =================
const LY = LEDGE.y, CZm = (CRACK.z0 + CRACK.z1) / 2;
shot(L(31), { aperture: 0, focus: 'hero', cam: cam(L(32) - L(31), [[66.5, -7.0, 37], [75, -9, 24.5]], [[67.5, -7.5, 36], [77.5, -9, 25.5]], 46, 44),
  actors: { nib: { pos: [74.4, LY, 24.6], rotY: 0, faces: [[0, 'fierce']], keys: [{ t: 0, rotY: PI - 0.5, LeftArm: [-1.5, 0, 0.3], RightArm: [-1.7, 0, -0.2], Torso: [0.25, 0, 0] }, { t: 1.2, rotY: PI - 0.5, LeftArm: [-0.8, 0, 0.6], RightArm: [-1.0, 0, -0.1], Torso: [-0.05, 0, 0] }, { t: 2.0, rotY: 0, LeftArm: [-0.1, 0, 1.3], RightArm: [-0.1, 0, -1.3], Torso: [0, 0, 0] }],
      path: { p: [CANAL.x1 + 4.6, LY, CZm - 0.1], from: 2.0, to: 4.6, e: 'lin' }, extra(t, p) { if (t > 2.0) { p.LeftLeg[2] = Math.sin(t * 6) * 0.25; p.RightLeg[2] = -Math.sin(t * 6) * 0.25; p.Head[1] = -0.9; } } },
    hero: { pos: [74.3, LY - 2.2, 23.0], rotY: 0, faces: [[0, 'scared'], [1.2, 'determined']], keys: [{ t: 0, rotY: PI / 2, LeftArm: [-PI + 0.3, 0, 0.1], RightArm: [-2.4, 0, -0.3] }, { t: 1.2, rotY: PI / 2, LeftArm: [-0.5, 0, 0.4], RightArm: [-1.3, 0, -0.2], y: 2.2 }, { t: 2.2, rotY: 0, y: 2.2, LeftArm: [-0.1, 0, 1.3], RightArm: [-0.1, 0, -1.3] }],
      path: { p: [CANAL.x1 + 1.6, LY - 2.2, CZm + 0.2], from: 2.2, to: 4.7, e: 'lin' }, extra(t, p) { if (t > 2.2) { p.LeftLeg[2] = Math.sin(t * 6 + 1) * 0.25; p.RightLeg[2] = -Math.sin(t * 6 + 1) * 0.25; p.Head[1] = -0.9; } } } } });
// the drill hits the rock behind them (inside the crack, looking out)
shot(L(32), { set: 'crack', aperture: 0.0006, focus: 'hero', cam: cam(B('follow') + 0.4 - L(32), [[89, -4.6, CZm + 0.5], [72, -7.5, CZm]], [[88.6, -4.8, CZm + 0.5], [72, -7.6, CZm]], 50, 48), shakeCam: 0.25, hemi: 3, skyI: 0,
  actors: { hero: { pos: [CANAL.x1 + 3.4, LY, CZm + 0.1], rotY: 0, faces: [[0, 'scared']], keys: [{ t: 0, Torso: [0.05, 0, 0], LeftArm: [-0.1, 0, 0.15], RightArm: [-0.1, 0, -0.15], Head: [0, -1.0, 0] }], extra(t, p) { p.Head[1] = -1.0 + Math.sin(t * 2) * 0.1; } },
    nib: { pos: [CANAL.x1 + 6.2, LY, CZm - 0.1], rotY: 0, faces: [[0, 'scared']], keys: [{ t: 0, LeftArm: [-0.1, 0, 0.15], RightArm: [-0.1, 0, -0.15], Head: [0, -1.1, 0] }] } } });
shot(B('follow') + 0.4, { set: 'crack', aperture: 0.0012, focus: 'hero', cam: cam(L(34) - B('follow') - 0.4, [[73.5, -8.5, 26.2], [82.5, -9.8, 25.0]], [[74.2, -8.7, 26.1], [82.5, -9.8, 25.0]], 50, 46), hemi: 2, skyI: 0,
  actors: { hero: { pos: [CANAL.x1 + 5.6, LY, CRACK.z0 + 0.55], rotY: 0, ...MOOD.pant, keys: [{ t: 0, LeftLeg: [-1.4, 0, 0.1], RightLeg: [-1.4, 0, -0.1], y: -1.05, Torso: [0.2, 0, 0], LeftArm: [-0.8, 0, 0.3], RightArm: [-0.8, 0, -0.3], Head: [-0.2, -0.8, 0] }], breath: 9, breathAmp: 0.06 },
    nib: { pos: [CANAL.x1 + 8.6, LY, CRACK.z0 + 0.55], rotY: 0, ...MOOD.pant, keys: [{ t: 0, LeftLeg: [-1.4, 0, 0.1], RightLeg: [-1.4, 0, -0.1], y: -1.05, Torso: [0.25, 0, 0], LeftArm: [-0.8, 0, 0.3], RightArm: [-0.8, 0, -0.3], Head: [-0.1, -0.9, 0] }], breath: 8, breathAmp: 0.06 } } });
const sitHero = (faces) => ({ pos: [CANAL.x1 + 5.6, LY, CRACK.z0 + 0.55], rotY: 0, faces, keys: [{ t: 0, LeftLeg: [-1.4, 0, 0.1], RightLeg: [-1.4, 0, -0.1], y: -1.05, Torso: [0.15, 0, 0], LeftArm: [-0.8, 0, 0.3], RightArm: [-0.6, 0, -0.3], Head: [0.35, -0.6, 0] }], breath: 6, breathAmp: 0.04 });
shot(L(34), { set: 'crack', aperture: 0.0018, focus: 'bag', cam: cam(L(35) - L(34), [[75.6, -9.4, 26.3], [80.6, -10.6, 24.9]], [[76.0, -9.5, 26.2], [80.6, -10.6, 24.9]], 46, 40), hemi: 1,
  actors: { hero: sitHero([[0, 'shocked']]), nib: { pos: [CANAL.x1 + 8.6, LY, CRACK.z0 + 0.55], rotY: 0, faces: [[0, 'scared']], keys: [{ t: 0, LeftLeg: [-1.4, 0, 0.1], RightLeg: [-1.4, 0, -0.1], y: -1.05, Torso: [0.1, 0, 0], Head: [0.3, -0.9, 0] }] } } });

// ================= 11. THE BARON'S VOICE =================
shot(L(35), { aperture: 0, wide: true, camEase: 'sin', cam: cam(L(36) - L(35), [[60, 20, 0], [0, 60, -118]], [[54, 24, -10], [0, 70, -118]], 46, 42), actors: { baron: baron([[0, 'baronMad']], [{ t: 0, LeftArm: [-0.4, 0, 0.8], RightArm: [-0.4, 0, -0.8], Head: [-0.15, 0, 0] }]) } });
shot(L(36), { aperture: 0.0012, focus: 'baron', towerGlow: 0.4, exposure: 0.75, bloom: 0.3, env: 0.3, cam: cam(L(37) - L(36), [[2.2, 76.6, BAR[2] + 6.2], [0, 76.7, BAR[2]]], [[1.6, 76.6, BAR[2] + 5.0], [0, 76.8, BAR[2]]], 32, 30), actors: { baron: baron([[0, 'baron']], [{ t: 0, Head: [0.15, 0.1, 0] }, { t: 1.5, Head: [0.05, -0.1, 0] }]) } });
shot(L(37), { aperture: 0.0006, focus: 'baron', towerGlow: 0.4, exposure: 0.75, bloom: 0.3, env: 0.3, cam: cam(L(38) - 1.0 - L(37), [[5, 72.5, BAR[2] + 11], [0, 78, BAR[2]]], [[6, 71.5, BAR[2] + 13], [0, 82, BAR[2]]], 44, 52), shakeCam: 0.2,
  actors: { baron: baron([[0, 'baronMad'], [B('bringDown') - L(37), 'baronGrin']], [{ t: 0, RightArm: [-0.3, 0, -0.1], LeftArm: [-0.3, 0, 0.1] }, { t: B('bringDown') - L(37) + 0.2, RightArm: [-PI + 0.3, 0, 0.2], LeftArm: [-0.4, 0, 0.6], Head: [-0.25, 0, 0] }]) } });
shot(L(38) - 1.0, { set: 'crack', aperture: 0.0022, focus: 'bag', cam: cam(DURATION - L(38) + 1, [[75.4, -9.3, 26.3], [80.6, -10.6, 24.9]], [[76.2, -9.6, 26.1], [80.6, -10.6, 24.9]], 40, 34), hemi: 1,
  actors: { hero: sitHero([[0, 'scared'], [B('moved') - L(38) + 1, 'shocked']]) } });

// ---------------- finish ----------------
S.forEach((s, i) => { s.to = i + 1 < S.length ? S[i + 1].from : DURATION + 1; for (const d of Object.values(s.actors)) { d.faces = d.faces || [[0, 'neutral']]; d.keys = d.keys || [{ t: 0 }]; d.pos = d.pos || [0, 0, 0]; } });
export const SHOTS = S;
