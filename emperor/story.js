// "The Domes": 30-second narrated short. Seven shots, word-by-word captions.
// Bone angles [x, y, z] in each bone's local frame: x < 0 swings a limb forward, LeftArm z > 0 / RightArm z < 0
// raise an arm sideways, Head x < 0 lifts the chin. Root offsets y (up), z (forward), x (side).
// Times inside a shot's `keys`, `faces` and `cam` are local to the shot.

export const DURATION = 30;

// World layout (Three.js coords, y up). The town square is at the origin, shops face +z.
export const WORLD = {
  town: { center: [0, 0, -8], radius: 60 },
  cityB: { pos: [-130, 0, -330], rotY: 0.3, dome: [-130, 0, -338], radius: 60 },
  cityC: { pos: [170, 0, -430], rotY: -0.3, dome: [170, 0, -438], radius: 60 },
  palace: { pos: [70, 0, 640], rotY: Math.PI, scale: 2.4, dome: [70, 0, 640], radius: 175 },
  emperorPlatform: [-62, 26, -250],
};

const EMP_ROT = Math.atan2(-130 - -62, -338 - -250);   // emperor faces city B

const idle = (amp = 1) => ({ Head: [0, 0, 0], LeftArm: [0, 0, 0.06 * amp], RightArm: [0, 0, -0.06 * amp] });

export const SHOTS = [
  { // 1. Establishing: the domed town at dusk, more domes in the distance
    from: 0, to: 4.4,
    cam: [{ t: 0, pos: [20, 50, 132], look: [-12, 2, -170], fov: 50 }, { t: 4.4, pos: [12, 38, 104], look: [-12, 2, -170], fov: 50 }],
    focus: 'auto', aperture: 0.0,
    actors: {
      baker: { pos: [-1.95, 0, 0], rotY: 0.5, faces: [[0, 'smug']], keys: [{ t: 0, ...idle() }] },
      kid: { pos: [2.15, 0, 0.3], rotY: -0.5, faces: [[0, 'curious']], keys: [{ t: 0, ...idle() }] },
    },
  },
  { // 2. Baker and kid press their hands against the inside of the glass
    from: 4.4, to: 7.6,
    cam: [{ t: 0, pos: [1.4, 4.7, 65.5], look: [0, 4.0, 50.0], fov: 34 }, { t: 3.2, pos: [0.8, 4.5, 63.0], look: [0, 4.0, 50.0], fov: 34 }],
    actors: {
      baker: { pos: [-1.75, 0, 49.9], rotY: 0.06, faces: [[0, 'worried']], keys: [
        { t: 0, Head: [-0.12, 0, 0], LeftArm: [-1.75, 0, 0.1], RightArm: [-1.75, 0, -0.1], Torso: [0.05, 0, 0] },
        { t: 1.6, e: 'io', Head: [-0.1, -0.45, 0.05], LeftArm: [-1.8, 0, 0.1], RightArm: [-1.72, 0, -0.1], Torso: [0.05, -0.05, 0] },
        { t: 3.2, e: 'io', Head: [-0.1, -0.5, 0.05], LeftArm: [-1.8, 0, 0.1], RightArm: [-1.72, 0, -0.1], Torso: [0.05, -0.05, 0] }] },
      kid: { pos: [1.8, 0, 49.9], rotY: -0.06, faces: [[0, 'worried'], [1.8, 'scared']], keys: [
        { t: 0, Head: [-0.2, 0, 0], LeftArm: [-1.95, 0, 0.12], RightArm: [-1.95, 0, -0.12] },
        { t: 1.8, e: 'io', Head: [-0.25, 0.3, -0.05], LeftArm: [-2.0, 0, 0.12], RightArm: [-1.9, 0, -0.12] },
        { t: 3.2, e: 'io', Head: [-0.25, 0.35, -0.05], LeftArm: [-2.0, 0, 0.12], RightArm: [-1.9, 0, -0.12] }] },
    },
  },
  { // 3a. The evil Emperor, close: raises the orb, grins
    from: 7.6, to: 9.7,
    cam: [{ t: 0, rel: 'emperor', pos: [0.6, 5.0, 10.5], look: [0, 6.0, 0], fov: 44 }, { t: 2.1, rel: 'emperor', pos: [1.4, 5.5, 8.6], look: [0, 6.2, 0], fov: 44 }],
    actors: {
      emperor: { pos: WORLD.emperorPlatform, rotY: EMP_ROT, scale: 1.35, faces: [[0, 'evil']], keys: [
        { t: 0, Head: [0.05, 0, 0], LeftArm: [0, 0, 0.15], RightArm: [-0.3, 0, -0.2], Torso: [0, 0, 0] },
        { t: 1.2, e: 'back', Head: [-0.15, 0.1, -0.05], LeftArm: [-0.2, 0, 0.55], RightArm: [-2.75, 0, -0.35], Torso: [-0.06, 0.1, 0] },
        { t: 2.1, e: 'io', Head: [-0.12, 0.1, -0.05], LeftArm: [-0.2, 0, 0.6], RightArm: [-2.8, 0, -0.35], Torso: [-0.06, 0.1, 0] }] },
    },
  },
  { // 3b. Over his shoulder: a dome slams down on the city, he laughs
    from: 9.7, to: 13.6,
    cam: [{ t: 0, rel: 'emperor', pos: [-2.6, 9.6, -8.5], look: [9, -9, 80], fov: 50 }, { t: 3.9, rel: 'emperor', pos: [-3.2, 10.4, -11.5], look: [9, -8, 80], fov: 52 }],
    shake: [{ t: 0.65, dur: 0.6, amp: 0.45 }],
    domeSlam: { city: 'cityB', start: 0.1, impact: 0.65 },
    actors: {
      emperor: { pos: WORLD.emperorPlatform, rotY: EMP_ROT, scale: 1.35, faces: [[0, 'evil'], [1.2, 'evillaugh']], keys: [
        { t: 0, Head: [-0.12, 0.1, 0], LeftArm: [-0.2, 0, 0.6], RightArm: [-2.8, 0, -0.35], Torso: [-0.06, 0.1, 0] },
        { t: 0.6, e: 'back', Head: [0.15, 0, 0], LeftArm: [-0.3, 0, 0.4], RightArm: [-1.1, 0, -0.1], Torso: [0.15, 0, 0] },
        { t: 1.4, e: 'io', Head: [-0.4, 0, 0], LeftArm: [-0.4, 0, 1.4], RightArm: [-0.6, 0, -1.4], Torso: [-0.18, 0, 0] },
        { t: 3.9, e: 'io', Head: [-0.45, 0, 0], LeftArm: [-0.4, 0, 1.5], RightArm: [-0.6, 0, -1.5], Torso: [-0.2, 0, 0] }],
        extra(t, p) { if (t > 1.3) { const b = Math.abs(Math.sin((t - 1.3) * 11)) * 0.12; p.Torso[0] -= b; p.Head[0] -= b; p.y += b * 0.4; } } },
    },
  },
  { // 4. Back in town: everyone looks up, terrified
    from: 13.6, to: 16.6,
    cam: [{ t: 0, pos: [0.4, 2.4, 12.5], look: [0, 7.0, -2], fov: 46 }, { t: 3.0, pos: [0.2, 2.2, 11.2], look: [0, 7.4, -2], fov: 46 }],
    shake: [{ t: 0.05, dur: 0.5, amp: 0.2 }],
    actors: {
      baker: { pos: [-2.1, 0, 0], rotY: 0.25, faces: [[0, 'shocked']], keys: [
        { t: 0, Head: [-0.45, 0, 0], LeftArm: [-2.7, 0, 0.45], RightArm: [-2.7, 0, -0.45], Torso: [-0.1, 0, 0], y: 0.2 },
        { t: 0.35, e: 'out', Head: [-0.5, 0, 0], LeftArm: [-2.8, 0, 0.5], RightArm: [-2.8, 0, -0.5], Torso: [-0.12, 0, 0] },
        { t: 3, e: 'io', Head: [-0.5, 0.1, 0], LeftArm: [-2.8, 0, 0.5], RightArm: [-2.8, 0, -0.5], Torso: [-0.12, 0, 0] }] },
      kid: { pos: [2.2, 0, 0.6], rotY: -0.3, faces: [[0, 'scared']], keys: [
        { t: 0, Head: [-0.5, 0, 0], LeftArm: [-0.3, 0, 2.3], RightArm: [-0.3, 0, -2.3], Torso: [-0.15, 0, 0], z: -0.3 },
        { t: 3, e: 'io', Head: [-0.55, -0.15, 0], LeftArm: [-0.35, 0, 2.4], RightArm: [-0.35, 0, -2.4], Torso: [-0.15, 0, 0], z: -0.5 }],
        extra(t, p) { p.y += Math.abs(Math.sin(t * 16)) * 0.05; } },
    },
  },
  { // 5. "Except me." The hero walks up the street
    from: 16.6, to: 20.0,
    cam: [{ t: 0, pos: [0.9, 4.7, 15.5], look: [0.5, 4.3, 1.5], fov: 42 }, { t: 3.4, pos: [0.9, 4.6, 19.2], look: [0.5, 4.3, 6.4], fov: 42 }],
    actors: {
      hero: { pos: [0.5, 0, 1.0], rotY: 0, walk: { speed: 1.6, until: 3.0 }, faces: [[0, 'determined'], [2.2, 'fierce']], keys: [
        { t: 0, Head: [-0.05, 0, 0] }, { t: 3.4, e: 'io', Head: [-0.1, 0, 0] }] },
      baker: { pos: [-4.6, 0, -3.5], rotY: 0.5, faces: [[0, 'shocked']], keys: [{ t: 0, Head: [0, 0.3, 0], LeftArm: [-0.3, 0, 0.2], RightArm: [-0.3, 0, -0.2] }] },
      kid: { pos: [4.6, 0, -3.0], rotY: -0.5, faces: [[0, 'starry']], keys: [{ t: 0, Head: [0, -0.3, 0], LeftArm: [-0.9, 0, 0.3], RightArm: [-0.9, 0, -0.3] }] },
    },
  },
  { // 6. He touches the dome: ripple, cracks, shatter
    from: 20.0, to: 25.0,
    cam: [{ t: 0, pos: [4.6, 4.9, 57.0], look: [8.1, 4.5, 50.4], fov: 44 }, { t: 5, pos: [4.0, 4.6, 59.0], look: [8.1, 5.2, 50.4], fov: 48 }],
    shake: [{ t: 3.1, dur: 0.7, amp: 0.35 }],
    touch: { at: [8.2, 4.1, 51.3], touch: 1.4, crackEnd: 3.0, shatter: 3.1 },
    actors: {
      hero: { pos: [8.2, 0, 49.5], rotY: 0, faces: [[0, 'determined'], [3.1, 'fierce']], keys: [
        { t: 0, Head: [-0.05, 0, 0], RightArm: [0, 0, -0.06], LeftArm: [0, 0, 0.06] },
        { t: 1.3, e: 'io', Head: [-0.15, 0, 0], RightArm: [-1.68, 0, -0.08], LeftArm: [0.1, 0, 0.12], Torso: [0.06, 0, 0] },
        { t: 3.0, e: 'io', Head: [-0.15, 0, 0], RightArm: [-1.7, 0, -0.08], LeftArm: [0.15, 0, 0.16], Torso: [0.1, 0, 0] },
        { t: 3.35, e: 'out', Head: [0.1, 0, 0], RightArm: [-1.1, 0, -0.4], LeftArm: [-0.9, 0, 0.6], Torso: [-0.12, 0, 0], z: -0.4 },
        { t: 5.0, e: 'io', Head: [-0.25, 0, 0], RightArm: [-0.5, 0, -0.25], LeftArm: [-0.2, 0, 0.25], Torso: [-0.04, 0, 0], z: -0.45 }] },
    },
  },
  { // 7. Through the broken dome: the Emperor's palace on the horizon. He looks back and smirks.
    from: 25.0, to: 30.0,
    cam: [{ t: 0, pos: [6.8, 5.2, 38.2], look: [30, 24, 640], fov: 48 }, { t: 5, pos: [6.9, 5.0, 40.2], look: [30, 26, 640], fov: 46 }],
    actors: {
      hero: { pos: [8.2, 0, 49.1], rotY: 0, faces: [[0, 'fierce'], [2.6, 'cocky']], keys: [
        { t: 0, Head: [-0.2, 0, 0], RightArm: [-0.4, 0, -0.2], LeftArm: [-0.15, 0, 0.2] },
        { t: 1.8, e: 'io', Head: [-0.25, 0, 0], RightArm: [-0.1, 0, -0.1], LeftArm: [0, 0, 0.1], rotY: 0 },
        { t: 2.7, e: 'back', Head: [-0.05, -0.85, -0.05], RightArm: [0, 0, -0.08], LeftArm: [0, 0, 0.08], Torso: [0, -0.35, 0], rotY: -0.85 },
        { t: 5, e: 'io', Head: [-0.05, -0.9, -0.05], RightArm: [0, 0, -0.08], LeftArm: [0, 0, 0.08], Torso: [0, -0.38, 0], rotY: -0.9 }] },
    },
  },
];

// Narration as captions: [start, end, text, colour?]
export const CAPTIONS = [
  ...words(0.15, 4.3, 'In this world, every city lives inside a bubble.', { bubble: '#7fe9ff' }),
  ...words(4.5, 7.5, 'Not to keep us safe…'),
  ...words(7.7, 10.4, 'but because the evil Emperor put us here.', { evil: '#c77dff', emperor: '#c77dff' }),
  ...words(10.5, 13.5, 'One by one, he sealed them shut.'),
  ...words(13.7, 16.5, 'No one gets in. No one gets out.'),
  ...words(16.7, 17.9, 'Except me.', { except: '#ffd23f', me: '#ffd23f' }),
  ...words(18.0, 19.9, 'Because I\u2019m the only one…'),
  ...words(20.1, 22.4, 'whose touch can break them.', { break: '#7fe9ff', them: '#7fe9ff' }),
  ...words(25.2, 26.8, 'And tonight…'),
  ...words(27.0, 29.7, 'I\u2019m coming for his.', { his: '#ff4a3d' }),
];

function words(from, to, line, colors = {}) {
  const w = line.split(' '), n = w.length;
  const weights = w.map(x => 0.6 + x.replace(/[^\w]/g, '').length * 0.12);
  const total = weights.reduce((a, b) => a + b, 0);
  let t = from;
  return w.map((word, i) => {
    const d = (to - from) * weights[i] / total, start = t; t += d;
    const key = word.toLowerCase().replace(/[^a-z]/g, '');
    return { from: start, to: start + d, text: word, color: colors[key] };
  });
}
