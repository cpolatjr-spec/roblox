// Creatures and effects for "Shrunk in the Backyard": ladybug, grasshopper, spider + web, the ant army (with crumbs),
// the beetle buddy, dragonflies, the frog (tongue), Mr. Whiskers the cat, the spray bottle (Shrink / Grow switch),
// spray mist, sprinkler jets and falling water, the leaf surfboard, falling jars and glass shards.
// Creatures are placed per shot from shot.cr = { name: { pos, rotY, path, scale, keys: [{ t, ...pose }], ... } }.
import * as THREE from 'three';
import { ease, ramp, lerp, clamp01, bump, v3, rnd, noise2, TRAIL, HILL, WEB, SPRINK, RIVER, riverX } from './util.js';

const PI = Math.PI;

export function buildFx({ scene, world, tm, std, glowTex, softTex }) {
  const FX = new THREE.Group(); scene.add(FX);
  const mesh = (g, m, parent, x = 0, y = 0, z = 0, cast = true) => { const o = new THREE.Mesh(g, m); o.position.set(x, y, z); o.castShadow = cast; o.receiveShadow = true; parent.add(o); return o; };
  const grp = (parent, x = 0, y = 0, z = 0) => { const g = new THREE.Group(); g.position.set(x, y, z); parent.add(g); return g; };
  const canvasTex = (w, h, draw) => { const c = document.createElement('canvas'); c.width = w; c.height = h; draw(c.getContext('2d'), w, h); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t; };
  const gloss = (c, o = {}) => new THREE.MeshPhysicalMaterial({ color: c, roughness: 0.18, metalness: 0.1, clearcoat: 1, clearcoatRoughness: 0.08, ...o });
  // an eye: white ball + dark pupil + highlight, looking along +z
  const eye = (parent, x, y, z, r, iris = '#1a1a1a', white = '#f8f8f0') => { const G = grp(parent, x, y, z); mesh(new THREE.SphereGeometry(r, 18, 14), gloss(white), G, 0, 0, 0, false);
    mesh(new THREE.SphereGeometry(r * 0.55, 14, 10), gloss(iris), G, 0, 0, r * 0.62, false); mesh(new THREE.SphereGeometry(r * 0.16, 8, 6), new THREE.MeshBasicMaterial({ color: '#ffffff' }), G, r * 0.22, r * 0.25, r * 0.98, false); return G; };
  // a two-segment insect leg from `hip` (local), returns { root, knee }
  const legM = gloss('#1a1612', { roughness: 0.35 });
  const leg = (parent, hip, len1, len2, r, m = legM) => { const root = grp(parent, ...hip); const a = new THREE.Mesh(new THREE.CylinderGeometry(r * 0.8, r, len1, 8).translate(0, -len1 / 2, 0), m); root.add(a); a.castShadow = true;
    const knee = grp(root, 0, -len1, 0); const b = new THREE.Mesh(new THREE.CylinderGeometry(r * 0.4, r * 0.8, len2, 8).translate(0, -len2 / 2, 0), m); knee.add(b); b.castShadow = true; return { root, knee }; };
  const sample = (keys, lt, DEF) => { if (!keys || !keys.length) return { ...DEF }; let i = 0; while (i < keys.length - 1 && keys[i + 1].t <= lt) i++; const a = keys[i], b = keys[Math.min(i + 1, keys.length - 1)];
    const k = b.t > a.t ? ease[b.e || 'io'](clamp01((lt - a.t) / (b.t - a.t))) : 0; const o = {}; for (const n in DEF) { const va = a[n] ?? DEF[n], vb = b[n] ?? a[n] ?? DEF[n]; o[n] = va + (vb - va) * k; } return o; };
  const C = {};                                               // all creatures: { G, DEF, pose(p, lt, t, def) }

  // ======================= ladybug =======================
  { const G = grp(FX); const B = grp(G, 0, 3.6, 0);
    const spotTex = canvasTex(512, 256, (g, w, h) => { g.fillStyle = '#d8141a'; g.fillRect(0, 0, w, h); g.fillStyle = '#120c0c'; for (const [x, y, r] of [[90, 80, 34], [200, 150, 40], [330, 90, 36], [420, 170, 30], [140, 200, 24], [260, 50, 22], [460, 60, 22], [40, 170, 22]]) { g.beginPath(); g.arc(x, y, r, 0, 7); g.fill(); }
      g.fillRect(w / 2 - 4, 0, 8, h); });
    const shell = mesh(new THREE.SphereGeometry(1, 40, 24, 0, 2 * PI, 0, PI / 2), gloss('#ffffff', { map: spotTex }), B, 0, 0, 0); shell.scale.set(5.2, 4.2, 6.2);
    mesh(new THREE.SphereGeometry(1, 20, 14), gloss('#141010'), B, 0, -0.2, 0).scale.set(4.8, 1.2, 5.8);
    const head = grp(B, 0, 0.3, 5.6); mesh(new THREE.SphereGeometry(2.4, 20, 14), gloss('#141010'), head).scale.set(1, 0.75, 0.8);
    for (const s of [-1, 1]) { mesh(new THREE.SphereGeometry(0.9, 12, 8), gloss('#f4f0e8'), head, s * 1.7, 0.6, 0.8, false); eye(head, s * 1.1, 0.5, 1.6, 0.55);
      const an = mesh(new THREE.CylinderGeometry(0.1, 0.14, 3.2, 6).translate(0, 1.6, 0), legM, head, s * 0.7, 1.0, 1.2); an.rotation.set(0.9, 0, -s * 0.4); }
    const legs = []; for (const s of [-1, 1]) for (const z of [-2.5, 0.5, 3]) { const L = leg(B, [s * 3.6, -0.6, z], 2.4, 2.6, 0.35); L.root.rotation.z = s * 1.0; L.knee.rotation.z = -s * 1.3; legs.push({ L, s, ph: z * 0.9 + (s > 0 ? PI : 0) }); }
    C.ladybug = { G, DEF: { walk: 0, head: 0 }, pose(p, lt, t) { legs.forEach(({ L, s, ph }) => { const w = Math.sin(t * 11 + ph) * p.walk; L.root.rotation.x = w * 0.5; L.root.rotation.z = s * (1.0 + Math.max(0, -Math.cos(t * 11 + ph)) * 0.3 * p.walk); });
      B.position.y = 3.6 + Math.abs(Math.sin(t * 11)) * 0.15 * p.walk; head.rotation.y = p.head + Math.sin(t * 1.3) * 0.15; } }; }

  // ======================= grasshopper =======================
  { const G = grp(FX); const B = grp(G, 0, 5, 0); const gm = gloss('#6aa83a', { roughness: 0.4 }), gd = gloss('#4a8028', { roughness: 0.45 });
    mesh(new THREE.CapsuleGeometry(2.2, 12, 8, 16).rotateX(PI / 2), gm, B, 0, 0, -2).scale.set(1, 1.15, 1);
    const head = grp(B, 0, 1.2, 6.5); mesh(new THREE.SphereGeometry(2.6, 18, 14), gm, head).scale.set(0.9, 1.15, 1);
    for (const s of [-1, 1]) { eye(head, s * 1.9, 0.9, 0.9, 1.0, '#3a2a10', '#c8b060'); const an = mesh(new THREE.CylinderGeometry(0.08, 0.12, 9, 6).translate(0, 4.5, 0), gd, head, s * 0.6, 1.8, 1.4); an.rotation.set(-0.6, 0, -s * 0.3); }
    const wingM = new THREE.MeshStandardMaterial({ color: '#8ab84a', roughness: 0.6, side: THREE.DoubleSide });
    const wings = []; for (const s of [-1, 1]) { const w = grp(B, s * 0.8, 2.0, 2); mesh(new THREE.PlaneGeometry(2.6, 13).rotateX(-PI / 2).translate(s * 1.0, 0, -6), wingM, w); wings.push({ w, s }); }
    const hind = [], front = [];
    for (const s of [-1, 1]) { const H = leg(B, [s * 2.4, 0.4, -1], 8, 9, 0.7, gd); hind.push({ H, s }); for (const z of [3.5, 5.5]) { const L = leg(B, [s * 1.8, -1.0, z], 3, 3.4, 0.3, gd); L.root.rotation.z = s * 0.6; L.knee.rotation.z = -s * 0.8; front.push(L); } }
    C.hopper = { G, DEF: { jump: 0, wing: 0, head: 0 }, pose(p, lt, t) { hind.forEach(({ H, s }) => { H.root.rotation.set(-2.2 + p.jump * 2.0, 0, s * 0.35); H.knee.rotation.x = 2.6 - p.jump * 2.4; });
      wings.forEach(({ w, s }) => { w.rotation.z = s * p.wing * (0.9 + Math.sin(t * 70) * 0.4); }); head.rotation.y = p.head; } }; }

  // ======================= spider + silver web =======================
  const WEBG = grp(FX, WEB.x, WEB.y, WEB.z);
  { const threadM = new THREE.MeshStandardMaterial({ color: '#f0f4ff', roughness: 0.15, metalness: 0.9, emissive: new THREE.Color('#9ab0d8'), emissiveIntensity: 0.6 });
    const segs = []; const add = (a, b) => segs.push([a, b]); const NR = 18, Rw = WEB.r;
    const rad = a => Rw * (0.85 + 0.15 * Math.sin(a * 3 + 1));
    for (let i = 0; i < NR; i++) { const a = i / NR * 2 * PI; add(v3(0, 0, 0), v3(Math.cos(a) * rad(a), Math.sin(a) * rad(a), 0)); }
    for (let r = 1.6; r < Rw * 0.98; r += 1.0) for (let i = 0; i < NR; i++) { const a0 = i / NR * 2 * PI, a1 = (i + 1) / NR * 2 * PI; const r0 = r + i / NR * 1.0, r1 = r + (i + 1) / NR * 1.0; if (r1 > rad(a1) * 0.97 || r0 > rad(a0) * 0.97) continue; add(v3(Math.cos(a0) * r0, Math.sin(a0) * r0, 0), v3(Math.cos(a1) * r1 - 0.0, Math.sin(a1) * r1 + 0.25, 0)); }
    // anchor lines to the two grass blades and the ground
    add(v3(-Rw, 2, 0), v3(-Rw - 6, 12, 0)); add(v3(Rw, 3, 0), v3(Rw + 6, 14, 0)); add(v3(-2, -Rw, 0), v3(-4, -WEB.y, 0)); add(v3(3, -Rw, 0), v3(6, -WEB.y, 0));
    const im = new THREE.InstancedMesh(new THREE.CylinderGeometry(0.045, 0.045, 1, 4), threadM, segs.length); const d = new THREE.Object3D(), up = v3(0, 1, 0);
    segs.forEach(([a, b], i) => { const m = a.clone().add(b).multiplyScalar(0.5), dir = b.clone().sub(a); d.position.copy(m); d.quaternion.setFromUnitVectors(up, dir.clone().normalize()); d.scale.set(1, dir.length(), 1); d.updateMatrix(); im.setMatrixAt(i, d.matrix); });
    WEBG.add(im);
    // dew beads on the web catch the light
    const beadM = new THREE.MeshPhysicalMaterial({ color: '#ffffff', roughness: 0, transmission: 1, thickness: 0.4, ior: 1.33, transparent: true, envMapIntensity: 3 }); const r = rnd(3);
    const beads = new THREE.InstancedMesh(new THREE.SphereGeometry(0.22, 10, 8), beadM, 160); for (let i = 0; i < 160; i++) { const [a, b] = segs[Math.floor(r() * segs.length)], k = r(); d.position.copy(a).lerp(b, k); d.quaternion.identity(); d.scale.setScalar(0.6 + r()); d.updateMatrix(); beads.setMatrixAt(i, d.matrix); } WEBG.add(beads);
    // blades holding the web
    for (const s of [-1, 1]) mesh(new THREE.BoxGeometry(2.2, 46, 0.6).translate(0, 23, 0), std('#5f8a2e'), FX, WEB.x + s * (WEB.r + 6.5), 0, WEB.z).rotation.z = -s * 0.08; }
  { const G = grp(FX); const B = grp(G); const sm = gloss('#1c1410', { roughness: 0.3 }), hair = std('#3a2a20', { roughness: 0.9 });
    mesh(new THREE.SphereGeometry(2.4, 20, 16), sm, B, 0, 1.6, 0).scale.set(1, 1.25, 0.8);                                  // abdomen (up)
    const ab = new THREE.Mesh(new THREE.SphereGeometry(0.8, 10, 8), std('#c87a20', { roughness: 0.5 })); ab.position.set(0, 2.2, -1.85); ab.scale.set(1.6, 0.7, 0.3); B.add(ab);
    const ceph = grp(B, 0, -1.6, 0.6); mesh(new THREE.SphereGeometry(1.6, 18, 14), sm, ceph).scale.set(1, 0.9, 0.9);
    const eyeM = gloss('#050505', { roughness: 0.05 }); const eyes = [[-0.5, 0.3, 1.3, 0.42], [0.5, 0.3, 1.3, 0.42], [-1.0, 0.5, 1.0, 0.25], [1.0, 0.5, 1.0, 0.25], [-0.35, 0.85, 1.2, 0.2], [0.35, 0.85, 1.2, 0.2], [-1.15, 0.05, 0.85, 0.18], [1.15, 0.05, 0.85, 0.18]];
    for (const [x, y, z, r] of eyes) { mesh(new THREE.SphereGeometry(r, 14, 10), eyeM, ceph, x, y, z, false); mesh(new THREE.SphereGeometry(r * 0.25, 6, 4), new THREE.MeshBasicMaterial({ color: '#ffffff' }), ceph, x + r * 0.3, y + r * 0.35, z + r * 0.85, false); }
    for (const s of [-1, 1]) mesh(new THREE.ConeGeometry(0.3, 1.2, 6).rotateX(PI), sm, ceph, s * 0.4, -0.9, 1.1);
    const legs = []; for (const s of [-1, 1]) for (let k = 0; k < 4; k++) { const L = leg(ceph, [s * 1.1, 0, 0.6 - k * 0.45], 5.5, 6.5, 0.22, hair); legs.push({ L, s, k }); }
    C.spider = { G, DEF: { twitch: 0, lean: 0 }, pose(p, lt, t) { legs.forEach(({ L, s, k }) => { const phi = [0.95, 0.35, -0.3, -0.9][k] + (k === 0 ? Math.sin(t * 9) * p.twitch * 0.25 : 0) + Math.sin(t * 3 + k) * 0.03;
        L.root.rotation.set(0.3, 0, s * (PI / 2 + phi)); L.knee.rotation.set(0, 0, -s * (0.9 + 0.1 * k)); }); B.position.z = p.lean; } }; }

  // ======================= ants (one big line of them, with crumbs) =======================
  const antM = gloss('#3a1a10', { roughness: 0.25 }), antDk = gloss('#22100a', { roughness: 0.3 });
  const crumbG = (() => { const g = new THREE.IcosahedronGeometry(1, 3); const p = g.attributes.position; for (let i = 0; i < p.count; i++) { const x = p.getX(i), y = p.getY(i), z = p.getZ(i); const n = 1 + (noise2(x * 2 + 3, y * 2 + z) - 0.5) * 0.5; p.setXYZ(i, x * n * 1.1, y * n * 0.8, z * n); } g.computeVertexNormals(); return g; })();
  const crumbM = [tm('bread', '#e8c088'), tm('bread', '#d8a868'), tm('bread', '#f0d0a0')];
  function makeAnt(parent, seed) {
    const G = grp(parent); const B = grp(G, 0, 4.2, 0); const r = rnd(seed);
    mesh(new THREE.SphereGeometry(1, 20, 14), antM, B, 0, 0.6, -5.2).scale.set(2.6, 2.3, 3.4);          // gaster
    mesh(new THREE.SphereGeometry(0.6, 10, 8), antM, B, 0, 0.0, -2.2);                                    // petiole
    mesh(new THREE.CapsuleGeometry(1.2, 2.6, 6, 12).rotateX(PI / 2 - 0.3), antM, B, 0, 0.4, 0.2);       // thorax
    const head = grp(B, 0, 1.3, 2.7); mesh(new THREE.SphereGeometry(1.8, 18, 14), antM, head, 0, 0, 0.6).scale.set(1, 0.9, 1.05);
    for (const s of [-1, 1]) { mesh(new THREE.SphereGeometry(0.55, 12, 8), gloss('#080404', { roughness: 0.05 }), head, s * 1.35, 0.4, 1.2, false);
      const an = grp(head, s * 0.6, 1.2, 1.4); mesh(new THREE.CylinderGeometry(0.1, 0.13, 3.2, 6).translate(0, 1.6, 0), antDk, an).rotation.x = -0.2; const an2 = grp(an, 0, 3.1, 0); mesh(new THREE.CylinderGeometry(0.08, 0.1, 3, 6).translate(0, 1.5, 0), antDk, an2); an2.rotation.x = 1.4; an.rotation.set(0.2, 0, -s * 0.5); an.userData.an2 = an2;
      const md = grp(head, s * 0.6, -0.6, 2.2); mesh(new THREE.ConeGeometry(0.35, 1.8, 6).rotateX(PI / 2).translate(0, 0, 0.9), antDk, md); md.rotation.y = -s * 0.4; head.userData['md' + s] = md; head.userData['an' + s] = an; }
    const legs = []; for (const s of [-1, 1]) for (const [k, z] of [[0, 1.2], [1, 0.3], [2, -0.7]]) { const L = leg(B, [s * 0.9, -0.3, z], 3.4, 4.2, 0.22, antDk); legs.push({ L, s, k }); }
    const crumb = mesh(crumbG, crumbM[Math.floor(r() * 3)], G, 0, 0, 0); const cs = 3.6 + r() * 2.2; crumb.scale.set(cs * (0.9 + r() * 0.3), cs * 0.8, cs); crumb.rotation.set(r(), r() * 6, r());
    crumb.position.set(0, 4.2 + 1.3 + 0.6 + cs * 0.75, 2.7 + 3.0);
    const ctop = grp(G, 0, crumb.position.y + cs * 0.78, crumb.position.z);
    return { G, B, head, legs, crumb, ctop, ph: r() * 6 };
  }
  function poseAnt(a, walk, t, headUp = 0, headYaw = 0) {
    a.legs.forEach(({ L, s, k }) => { const ph = t * 13 + a.ph + (k % 2 === 0 ? 0 : PI) + (s > 0 ? PI : 0); const w = Math.sin(ph) * walk;
      L.root.rotation.set(0, 0, 0); L.root.rotation.y = s * ((k - 1) * -0.55); L.root.rotation.z = s * (1.15 + Math.max(0, Math.cos(ph)) * 0.25 * walk); L.root.rotation.x = w * 0.45; L.knee.rotation.z = -s * 1.55; });
    a.B.position.y = 4.2 + Math.abs(Math.sin(t * 13 + a.ph)) * 0.18 * walk; a.head.rotation.set(-headUp, headYaw, 0);
    for (const s of [-1, 1]) { const an = a.head.userData['an' + s]; an.rotation.x = 0.2 + Math.sin(t * 5 + a.ph + s) * 0.25; }
  }
  const ANTS = []; const ARMY = grp(FX); for (let i = 0; i < 46; i++) ANTS.push(makeAnt(ARMY, 100 + i));
  const hillY = (x, z) => { const d = Math.hypot(x - HILL.x, z - world.trailZ(HILL.x)); if (d > HILL.r) return 0; const k = 1 - d / HILL.r; return HILL.h * Math.sin(k * PI / 2) ** 0.8; };
  // the hero ant (the one that stops, turns, sniffs and carries him)
  const A0 = makeAnt(FX, 7);
  C.ant0 = { G: A0.G, DEF: { walk: 0, headUp: 0, headYaw: 0, jaw: 0, crumb: 1 }, pose(p, lt, t) { poseAnt(A0, p.walk, t, p.headUp, p.headYaw); for (const s of [-1, 1]) A0.head.userData['md' + s].rotation.y = -s * (0.4 - p.jaw * 0.5); A0.crumb.visible = p.crumb > 0.5; }, A: A0 };
  // another big ant, towering over the hero in the first shot
  const A1 = makeAnt(FX, 31); A1.crumb.visible = false;
  C.antBig = { G: A1.G, DEF: { walk: 0, headUp: 0, headYaw: 0 }, pose(p, lt, t) { poseAnt(A1, p.walk, t, p.headUp, p.headYaw); } };

  // ======================= the beetle buddy =======================
  const BTL = (() => { const G = grp(FX); const B = grp(G, 0, 4.4, 0); const sh = gloss('#1a6a5a', { metalness: 0.75, roughness: 0.2, iridescence: 1, iridescenceIOR: 1.6, iridescenceThicknessRange: [200, 600], clearcoat: 1 });
    mesh(new THREE.SphereGeometry(1, 24, 16), gloss('#151a18'), B, 0, -0.6, -1).scale.set(4.2, 2.2, 6);                 // belly
    const elytra = []; for (const s of [-1, 1]) { const piv = grp(B, s * 0.1, 0.6, 2.2); const e = mesh(new THREE.SphereGeometry(1, 24, 16, s > 0 ? 0 : PI, PI, 0, PI / 2), sh, piv, 0, 0, -3.4); e.scale.set(4.3, 3.2, 6.2); e.rotation.y = s > 0 ? -PI / 2 : -PI / 2; elytra.push({ piv, s }); }
    // the hind wings (under the shell) flap when he flies
    const wingM = new THREE.MeshPhysicalMaterial({ color: '#d8e8f0', roughness: 0.1, transmission: 0.6, transparent: true, opacity: 0.45, side: THREE.DoubleSide, iridescence: 1, depthWrite: false });
    const wings = []; for (const s of [-1, 1]) { const w = grp(B, s * 1.2, 1.6, 1); const g = new THREE.CircleGeometry(1, 20); g.scale(4, 9, 1); g.rotateX(-PI / 2); g.translate(s * 3.8, 0, -4); const m = new THREE.Mesh(g, wingM); m.renderOrder = 4; w.add(m); w.visible = false; wings.push({ w, s }); }
    const pron = mesh(new THREE.SphereGeometry(1, 20, 14), sh, B, 0, 0.3, 2.9); pron.scale.set(3.2, 2.2, 2.0);            // pronotum (the hero sits here)
    const head = grp(B, 0, 0.2, 4.6); mesh(new THREE.SphereGeometry(1.8, 18, 14), sh, head).scale.set(1, 0.85, 1);
    const horn = mesh(new THREE.ConeGeometry(0.55, 3.6, 10).rotateX(-0.6).translate(0, 1.6, 1.4), sh, head);
    for (const s of [-1, 1]) { eye(head, s * 1.15, 0.55, 1.15, 0.75); const an = mesh(new THREE.CylinderGeometry(0.08, 0.12, 2.8, 6).translate(0, 1.4, 0), legM, head, s * 0.8, 0.6, 1.5); an.rotation.set(0.8, 0, -s * 0.6); }
    const legs = []; for (const s of [-1, 1]) for (const [k, z] of [[0, 2.6], [1, 0.4], [2, -2.2]]) { const L = leg(B, [s * 2.4, -1.2, z], 3.0, 3.4, 0.32); legs.push({ L, s, k }); }
    return { G, B, elytra, wings, legs, head, pron }; })();
  C.beetle = { G: BTL.G, DEF: { open: 0, flap: 0, walk: 0, flail: 0, tilt: 0, head: 0 }, B: BTL, pose(p, lt, t) {
    BTL.elytra.forEach(({ piv, s }) => { piv.rotation.set(-p.open * 0.5, 0, s * p.open * 1.1); });
    BTL.wings.forEach(({ w, s }) => { w.visible = p.open > 0.3; w.rotation.z = s * (Math.sin(t * 95 + s) * 0.7 * p.flap + 0.15); w.rotation.y = -s * 0.25 * p.open; });
    BTL.legs.forEach(({ L, s, k }) => { const ph = t * 12 + k * 2.1 + (s > 0 ? PI : 0); L.root.rotation.set(Math.sin(ph) * 0.4 * p.walk + Math.sin(t * 17 + k * 1.3 + s) * 0.7 * p.flail, (k - 1) * -0.5 * s, s * (1.0 + 0.6 * p.flail * Math.sin(t * 13 + k))); L.knee.rotation.z = -s * (1.2 - 0.5 * p.flail); });
    BTL.B.rotation.x = p.tilt; BTL.head.rotation.y = p.head + Math.sin(t * 1.4) * 0.1; } };

  // ======================= dragonflies =======================
  const DFLY = []; for (let i = 0; i < 4; i++) { const G = grp(FX); const col = ['#2a7ad8', '#1aa8b8', '#3a5ae0', '#20b070'][i]; const bm = gloss(col, { metalness: 0.5, roughness: 0.2 });
    mesh(new THREE.CapsuleGeometry(1.1, 3.5, 6, 12).rotateX(PI / 2), bm, G, 0, 0, 0.5);
    for (let k = 0; k < 8; k++) mesh(new THREE.CylinderGeometry(0.55 - k * 0.03, 0.6 - k * 0.03, 2.2, 8).rotateX(PI / 2), k % 2 ? bm : gloss('#101820'), G, 0, 0, -2.6 - k * 2.0);
    const head = grp(G, 0, 0.2, 3.3); for (const s of [-1, 1]) mesh(new THREE.SphereGeometry(1.3, 16, 12), gloss('#3ad060', { metalness: 0.3, roughness: 0.1 }), head, s * 0.9, 0.2, 0.2);
    const wm = new THREE.MeshPhysicalMaterial({ color: '#e8f4ff', roughness: 0.1, transparent: true, opacity: 0.35, side: THREE.DoubleSide, iridescence: 1, depthWrite: false, metalness: 0.2 });
    const wings = []; for (const s of [-1, 1]) for (const z of [1.2, -0.8]) { const w = grp(G, s * 0.6, 0.8, z); const g = new THREE.CircleGeometry(1, 16); g.scale(9, 1.6, 1); g.rotateX(-PI / 2); g.translate(s * 9, 0, 0); const m = new THREE.Mesh(g, wm); m.renderOrder = 4; w.add(m); wings.push({ w, s, z }); }
    for (const s of [-1, 1]) for (const z of [1.5, 0.5, -0.5]) { const L = leg(G, [s * 0.5, -0.8, z], 1.6, 1.8, 0.12); L.root.rotation.z = s * 0.4; L.knee.rotation.z = -s * 0.8; }
    C['dfly' + i] = { G, DEF: { flap: 1 }, pose(p, lt, t) { wings.forEach(({ w, s, z }) => { w.rotation.z = s * Math.sin(t * 80 + z * 2 + i) * 0.5 * p.flap; }); } }; DFLY.push(G); }

  // ======================= the frog =======================
  const FRG = (() => { const G = grp(FX); const B = grp(G, 0, 0, 0);
    const skin = canvasTex(512, 256, (g, w, h) => { g.fillStyle = '#4e9a2e'; g.fillRect(0, 0, w, h); const r = rnd(4); for (let i = 0; i < 60; i++) { g.fillStyle = r() < 0.5 ? '#2e6a1c' : '#6ab83a'; g.beginPath(); g.ellipse(r() * w, r() * h, 8 + r() * 20, 6 + r() * 14, r() * 3, 0, 7); g.fill(); } });
    const fm = new THREE.MeshPhysicalMaterial({ map: skin, roughness: 0.3, clearcoat: 0.8, clearcoatRoughness: 0.2 }), belly = std('#e8e0a8', { roughness: 0.5 });
    const body = mesh(new THREE.SphereGeometry(1, 32, 22), fm, B, 0, 14, -6); body.scale.set(17, 13, 20);
    mesh(new THREE.SphereGeometry(1, 24, 16), belly, B, 0, 9, -2).scale.set(14, 8, 15);
    // upper head (moves with the open mouth) and lower jaw
    const up = grp(B, 0, 16, 6); const hd = mesh(new THREE.SphereGeometry(1, 32, 18, 0, 2 * PI, 0, PI / 2), fm, up, 0, 0, 2); hd.scale.set(15, 8, 14);
    mesh(new THREE.CircleGeometry(1, 28).rotateX(PI / 2), std('#c84a5a', { side: THREE.DoubleSide }), up, 0, -0.1, 2).scale.set(14, 1, 13);
    for (const s of [-1, 1]) { const E = grp(up, s * 8.5, 7, 4); mesh(new THREE.SphereGeometry(4.6, 24, 18), fm, E); eye(E, 0, 1.2, 1.6, 3.6, '#101010', '#e8b830').rotation.y = s * 0.35; }
    const jaw = grp(B, 0, 15.5, 6); const lj = mesh(new THREE.SphereGeometry(1, 32, 18, 0, 2 * PI, PI / 2, PI / 2), belly, jaw, 0, 0, 2); lj.scale.set(14.5, 6, 13.5);
    mesh(new THREE.CircleGeometry(1, 28).rotateX(-PI / 2), std('#a83040', { side: THREE.DoubleSide }), jaw, 0, 0.1, 2).scale.set(13.5, 1, 12.5);
    // dark mouth cavity between the jaws (else the green body shows through the open mouth)
    mesh(new THREE.SphereGeometry(1, 28, 18), std('#4a0c18', { roughness: 0.7 }), B, 0, 15.6, 7).scale.set(12.5, 5.5, 11);
    // tongue: a pink tube from the mouth to a target, with a sticky tip
    const tongueM = new THREE.MeshPhysicalMaterial({ color: '#f06a8a', roughness: 0.25, clearcoat: 1 });
    const tongue = new THREE.Mesh(new THREE.CylinderGeometry(1.5, 2.6, 1, 14, 1).translate(0, 0.5, 0).rotateX(PI / 2), tongueM); tongue.castShadow = true; FX.add(tongue);
    const tip = mesh(new THREE.SphereGeometry(3.6, 18, 12), tongueM, FX); tip.scale.set(1.2, 0.8, 1.2);
    for (const s of [-1, 1]) { const L = leg(B, [s * 13, 8, 8], 9, 8, 1.6, fm); L.root.rotation.set(-0.6, 0, s * 0.3); L.knee.rotation.x = 0.8; const H = leg(B, [s * 14, 10, -16], 12, 13, 2.2, fm); H.root.rotation.set(-2.4, 0, s * 0.5); H.knee.rotation.x = 2.6; }
    return { G, B, up, jaw, tongue, tip }; })();
  C.frog = { G: FRG.G, DEF: { jaw: 0, tongue: 0, rise: 1, throat: 0 }, pose(p, lt, t, def) {
    FRG.up.rotation.x = -p.jaw * 0.55; FRG.jaw.rotation.x = p.jaw * 0.35; FRG.B.position.y = -32 * (1 - p.rise);
    const on = p.tongue > 0.01; FRG.tongue.visible = FRG.tip.visible = on;
    if (on) { FRG.G.updateMatrixWorld(true); const a = FRG.jaw.localToWorld(v3(0, 1, 8)); const b = def.tongueTo ? v3(...def.tongueTo) : FRG.G.localToWorld(v3(0, 16, 60)); const end = a.clone().lerp(b, p.tongue);
      FRG.tongue.position.copy(a); FRG.tongue.lookAt(end); FRG.tongue.scale.set(1, 1, a.distanceTo(end)); FRG.tip.position.copy(end); FRG.tip.lookAt(a); } } };

  // ======================= Mr. Whiskers (orange tabby) =======================
  const CAT = (() => { const G = grp(FX); const B = grp(G, 0, 0, 0);
    const fur = canvasTex(1024, 512, (g, w, h) => { g.fillStyle = '#e89440'; g.fillRect(0, 0, w, h); const gr = g.createLinearGradient(0, 0, 0, h); gr.addColorStop(0, 'rgba(255,230,190,0.0)'); gr.addColorStop(1, 'rgba(255,240,215,0.55)'); g.fillStyle = gr; g.fillRect(0, 0, w, h);
      g.fillStyle = '#a8501c'; for (let i = 0; i < 26; i++) { const x = i * 40 + 10; g.beginPath(); g.moveTo(x, 0); for (let y = 0; y <= h * 0.72; y += 20) g.lineTo(x + Math.sin(y * 0.03 + i) * 10 + (y / h) * 18, y); for (let y = h * 0.72; y >= 0; y -= 20) g.lineTo(x + 14 - (y / h) * 8 + Math.sin(y * 0.03 + i) * 10, y); g.fill(); }
      for (let i = 0; i < 9000; i++) { g.fillStyle = `rgba(${Math.random() < 0.5 ? '255,200,140' : '150,70,20'},0.18)`; g.fillRect(Math.random() * w, Math.random() * h, 1.5, 6); } });
    const furM = new THREE.MeshStandardMaterial({ map: fur, roughness: 0.92 }), white = std('#fbf2e4', { roughness: 0.95 }), pink = std('#f0a0a8', { roughness: 0.6 });
    const hips = grp(B, 0, 32, -24), chest = grp(B, 0, 34, 16);
    const torso = mesh(new THREE.CapsuleGeometry(17, 36, 10, 24).rotateX(PI / 2), furM, B, 0, 34, -4); torso.scale.set(1, 0.95, 1);
    mesh(new THREE.SphereGeometry(14, 20, 14), white, chest, 0, -2, 8).scale.set(1, 1.1, 0.7);
    const neck = grp(chest, 0, 10, 12); const head = grp(neck, 0, 8, 6);
    mesh(new THREE.SphereGeometry(16, 32, 24), furM, head).scale.set(1.12, 0.95, 0.95);
    mesh(new THREE.SphereGeometry(8, 20, 14), white, head, 0, -5, 11).scale.set(1.15, 0.75, 0.8);      // muzzle
    mesh(new THREE.SphereGeometry(2.0, 14, 10), pink, head, 0, -1.5, 16.2).scale.set(1.3, 0.8, 0.8);    // nose
    for (const s of [-1, 1]) { const ear = grp(head, s * 9, 12, -1); mesh(new THREE.ConeGeometry(6.5, 13, 4).rotateY(PI / 4), furM, ear).scale.set(1, 1, 0.5); mesh(new THREE.ConeGeometry(4.5, 9, 4).rotateY(PI / 4), pink, ear, 0, -0.5, 1.6).scale.set(1, 1, 0.3); ear.rotation.z = -s * 0.25; }
    // the eyes: two green moons with slit pupils
    const eyeTex = canvasTex(256, 256, (g, w, h) => { const gr = g.createRadialGradient(128, 128, 10, 128, 128, 128); gr.addColorStop(0, '#d8ff70'); gr.addColorStop(0.6, '#5ad830'); gr.addColorStop(0.95, '#2a8a18'); gr.addColorStop(1, '#183a10'); g.fillStyle = gr; g.fillRect(0, 0, w, h);
      g.fillStyle = '#050805'; g.beginPath(); g.ellipse(128, 128, 18, 100, 0, 0, 7); g.fill(); g.fillStyle = 'rgba(255,255,255,0.9)'; g.beginPath(); g.arc(170, 80, 16, 0, 7); g.fill(); });
    const eyeM = new THREE.MeshPhysicalMaterial({ map: eyeTex, emissive: new THREE.Color('#5ad830'), emissiveMap: eyeTex, emissiveIntensity: 0.6, roughness: 0.05, clearcoat: 1 });
    const lids = []; for (const s of [-1, 1]) { const g = new THREE.SphereGeometry(4.2, 24, 18); g.rotateX(PI / 2); const e = mesh(g, eyeM, head, s * 6.6, 3, 12.6, false); e.rotation.y = s * 0.28; e.scale.set(1, 1, 0.55);
      const lid = mesh(new THREE.SphereGeometry(4.5, 20, 14, 0, 2 * PI, 0, PI / 2), furM, head, s * 6.6, 3, 12.4, false); lid.rotation.x = -1.6; lids.push(lid); }
    for (const s of [-1, 1]) for (let k = 0; k < 3; k++) { const w = mesh(new THREE.CylinderGeometry(0.12, 0.2, 22, 4).rotateZ(PI / 2).translate(s * 11, 0, 0), std('#ffffff'), head, s * 4, -4 + k * 1.3, 14); w.rotation.set(0, -s * 0.2, s * (k - 1) * 0.15); }
    // legs: shoulder/hip -> elbow -> paw (with claws)
    const mkLeg = (parent, x, y, z, front) => { const root = grp(parent, x, y, z); mesh(new THREE.CapsuleGeometry(5.5, 14, 6, 12).translate(0, -9, 0), furM, root); const knee = grp(root, 0, -18, 0); mesh(new THREE.CapsuleGeometry(4.2, 12, 6, 12).translate(0, -7, 0), front ? white : furM, knee);
      const paw = grp(knee, 0, -15, 1.5); mesh(new THREE.SphereGeometry(5.5, 16, 12), white, paw).scale.set(1, 0.6, 1.25); const claws = []; for (let k = -1; k <= 1; k++) { const c = mesh(new THREE.ConeGeometry(0.7, 4.5, 8).rotateX(PI / 2 + 0.5), std('#f8f4ec', { roughness: 0.3 }), paw, k * 2.2, -1, 5.5); c.visible = false; claws.push(c); }
      return { root, knee, paw, claws }; };
    const FL = mkLeg(chest, 9, -2, 6, true), FR = mkLeg(chest, -9, -2, 6, true), HL = mkLeg(hips, 10, 2, 0, false), HR = mkLeg(hips, -10, 2, 0, false);
    const tail = []; let par = grp(hips, 0, 6, -14); for (let k = 0; k < 12; k++) { const s = grp(par, 0, 0, k ? -5.2 : 0); mesh(new THREE.SphereGeometry(4.2 - k * 0.12, 12, 10), furM, s).scale.set(1, 1, 1.5); tail.push(s); par = s; }
    return { G, B, head, neck, chest, hips, FL, FR, HL, HR, tail, lids }; })();
  C.cat = { G: CAT.G, DEF: { crouch: 0, head: 0, headYaw: 0, tail: 0.3, twitch: 0, wiggle: 0, paw: 0, slam: 0, claws: 0, scrape: 0, blink: 0, sit: 0, walk: 0 }, pose(p, lt, t) {
    const c = CAT; c.B.position.y = -12 * p.crouch - 10 * p.sit; c.B.rotation.x = -0.18 * p.crouch + p.sit * -0.5;
    c.neck.rotation.x = 0.55 * p.head - 0.1; c.neck.rotation.y = p.headYaw; c.head.rotation.x = -0.35 * p.head;
    c.hips.position.x = Math.sin(t * 9) * 3.2 * p.wiggle; c.hips.rotation.z = Math.sin(t * 9) * 0.12 * p.wiggle; c.hips.position.y = 32 + 5 * p.wiggle - 8 * p.sit;
    // front right paw: raise (paw) then slam down (slam); scrape drags it back with claws out
    const raise = p.paw * (1 - p.slam);
    c.FR.root.rotation.x = -1.9 * raise + 0.35 * p.crouch - 0.6 * p.slam + p.scrape * 0.4; c.FR.knee.rotation.x = 1.6 * raise + 0.1 * p.slam; c.FR.root.position.z = 6 + p.slam * 4;
    c.FL.root.rotation.x = 0.35 * p.crouch; c.FL.knee.rotation.x = -0.1 * p.crouch;
    for (const L of [c.HL, c.HR]) { L.root.rotation.x = -0.6 * p.crouch - p.sit * 1.2; L.knee.rotation.x = 1.1 * p.crouch + p.sit * 1.6; }
    if (p.walk > 0) { const s = Math.sin(t * 6); c.FL.root.rotation.x += s * 0.4 * p.walk; c.FR.root.rotation.x -= s * 0.4 * p.walk; c.HL.root.rotation.x -= s * 0.4 * p.walk; c.HR.root.rotation.x += s * 0.4 * p.walk; }
    c.FR.claws.forEach(k => { k.visible = p.claws > 0.5; }); c.FL.claws.forEach(k => { k.visible = p.claws > 0.5; });
    c.tail.forEach((s, k) => { const u = k / 11; s.rotation.x = 0.16 + (p.tail - 0.3) * 0.1 - u * 0.05; s.rotation.y = Math.sin(t * 2.2 - k * 0.5) * 0.08 + Math.sin(t * 13 - k * 0.8) * 0.12 * p.twitch * u; });
    c.tail[0].rotation.x = -0.7 + (1 - p.tail) * 0.6;
    const bl = Math.max(p.blink, bump((t % 3.7), 0, 0.18)); c.lids.forEach(l => { l.rotation.x = -1.6 + bl * 1.5; }); } };

  // ======================= the leaf surfboard =======================
  const LEAF = (() => { const G = grp(FX); const tex = canvasTex(256, 512, (g, w, h) => { g.fillStyle = '#4a9a2e'; g.fillRect(0, 0, w, h); g.strokeStyle = '#9ad860'; g.lineWidth = 7; g.beginPath(); g.moveTo(w / 2, h); g.lineTo(w / 2, 0); g.stroke();
      g.lineWidth = 3; for (let y = 40; y < h - 20; y += 38) for (const s of [-1, 1]) { g.beginPath(); g.moveTo(w / 2, y + 30); g.quadraticCurveTo(w / 2 + s * 60, y + 10, w / 2 + s * 120, y - 20); g.stroke(); } });
    const sh = new THREE.Shape(); sh.moveTo(0, -1); sh.bezierCurveTo(0.75, -0.6, 0.75, 0.6, 0, 1.25); sh.bezierCurveTo(-0.75, 0.6, -0.75, -0.6, 0, -1);
    const g = new THREE.ShapeGeometry(sh, 24); const uv = g.attributes.uv, p = g.attributes.position; for (let i = 0; i < p.count; i++) { uv.setXY(i, p.getX(i) / 1.5 + 0.5, (p.getY(i) + 1) / 2.25); p.setZ(i, (p.getX(i) ** 2) * 0.25); }
    g.rotateX(-PI / 2); g.computeVertexNormals(); const m = mesh(g, new THREE.MeshStandardMaterial({ map: tex, side: THREE.DoubleSide, roughness: 0.45 }), G); m.scale.set(9, 9, 11); m.rotation.x = 0;
    return { G, m }; })();
  C.leaf = { G: LEAF.G, DEF: { bob: 1, roll: 0, spin: 0 }, pose(p, lt, t) { LEAF.m.position.y = Math.sin(t * 3.1) * 0.35 * p.bob; LEAF.m.rotation.z = Math.sin(t * 2.3) * 0.08 * p.bob + p.roll; LEAF.m.rotation.x = Math.sin(t * 1.7) * 0.05 * p.bob; LEAF.m.rotation.y = p.spin; } };

  // ======================= the spray bottle (hand prop and close-up) =======================
  const labelTex = canvasTex(512, 160, (g, w, h) => { g.fillStyle = '#20242a'; g.fillRect(0, 0, w, h); g.font = 'bold 66px Poppins, Arial Black, sans-serif'; g.textAlign = 'center'; g.textBaseline = 'middle';
    g.fillStyle = '#ff4a3d'; g.fillText('SHRINK', 128, 82); g.fillStyle = '#ffd23f'; g.fillText('GROW', 384, 82); g.fillStyle = '#ffffff'; g.fillRect(w / 2 - 2, 20, 4, h - 40); });
  const bottleLabel = canvasTex(256, 256, (g, w, h) => { g.fillStyle = '#f4f0d8'; g.fillRect(0, 0, w, h); g.fillStyle = '#2a7a2a'; g.font = 'bold 40px Poppins, Arial Black, sans-serif'; g.textAlign = 'center'; g.fillText('MIRACLE', 128, 80); g.fillText('PLANT', 128, 125); g.fillText('SPRAY', 128, 170);
    g.fillStyle = '#d8b030'; g.beginPath(); for (let k = 0; k < 10; k++) { const a = k * PI / 5 - PI / 2, r = k % 2 ? 10 : 22; g.lineTo(128 + Math.cos(a) * r, 222 + Math.sin(a) * r); } g.fill(); });
  const bottleMats = { body: new THREE.MeshPhysicalMaterial({ color: '#3ad85a', roughness: 0.08, transmission: 0.55, thickness: 1, transparent: true, opacity: 0.85, clearcoat: 1, emissive: new THREE.Color('#0a4010'), emissiveIntensity: 0.4 }),
    liquid: new THREE.MeshStandardMaterial({ color: '#6aff8a', emissive: new THREE.Color('#2ad84a'), emissiveIntensity: 0.5, roughness: 0.2, transparent: true, opacity: 0.8 }),
    head: gloss('#f4f4f4', { roughness: 0.25 }), dark: gloss('#2a2a30'), label: new THREE.MeshStandardMaterial({ map: bottleLabel, roughness: 0.6 }), sw: new THREE.MeshStandardMaterial({ map: labelTex, roughness: 0.5 }) };
  // In arm-bone space (hand at the origin): the bottle hangs below the fist (-z of the arm = down when the arm points forward),
  // the nozzle points along -y (out of the fist). Units: R6 local units (the body is about 1.3 tall).
  function makeBottle() {
    const G = new THREE.Group(); const M = bottleMats;
    const body = mesh(new THREE.CylinderGeometry(0.34, 0.38, 1.1, 24).rotateX(PI / 2), M.body, G, 0, 0.05, -0.95); body.renderOrder = 3;
    mesh(new THREE.CylinderGeometry(0.3, 0.34, 0.8, 20).rotateX(PI / 2), M.liquid, G, 0, 0.05, -1.05, false);
    mesh(new THREE.CylinderGeometry(0.355, 0.355, 0.5, 24, 1, true, -1.0, 2.0).rotateX(PI / 2), M.label, G, 0, 0.05, -0.95, false).rotation.y = 0;
    mesh(new THREE.CylinderGeometry(0.22, 0.3, 0.22, 16).rotateX(PI / 2), M.head, G, 0, 0.05, -0.32);
    const hd = mesh(new THREE.BoxGeometry(0.42, 0.7, 0.36), M.head, G, 0, -0.18, -0.1);                         // trigger head
    mesh(new THREE.CylinderGeometry(0.08, 0.11, 0.3, 12).rotateX(PI / 2).rotateX(PI / 2), M.dark, G, 0, -0.62, -0.08);   // nozzle (along -y)
    const trig = grp(G, 0, -0.32, -0.3); mesh(new THREE.BoxGeometry(0.16, 0.12, 0.5).translate(0, 0, -0.25), M.dark, trig); G.userData.trig = trig;
    // the switch on top of the nozzle head: a lever and its label plate
    const plate = mesh(new THREE.PlaneGeometry(0.4, 0.125), M.sw, G, 0, -0.2, 0.081 + 0.0, false); plate.rotation.set(0, 0, PI); plate.position.set(0, -0.32, 0.085);
    const lever = grp(G, 0, -0.32, 0.09); mesh(new THREE.BoxGeometry(0.07, 0.05, 0.12).translate(0, 0, 0.06), gloss('#e0302a'), lever); G.userData.lever = lever;
    G.userData.setSwitch = k => { lever.rotation.y = lerp(0.6, -0.6, k); lever.position.x = lerp(0.09, -0.09, k); };
    G.userData.squeeze = k => { trig.rotation.x = -0.5 * k; };
    G.userData.nozzle = v3(0, -0.8, -0.08); G.userData.setSwitch(0);
    G.traverse(o => { if (o.isMesh) o.castShadow = true; });
    return G;
  }

  // ======================= spray mist (shrink green / grow gold) =======================
  const mist = (() => { const n = 1400, seed = new Float32Array(n), dummy = new Float32Array(n * 3); for (let i = 0; i < n; i++) seed[i] = i / n;
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(dummy, 3)); g.setAttribute('seed', new THREE.BufferAttribute(seed, 1));
    const u = { proj: world.U.proj, time: { value: 0 }, t0: { value: 0 }, t1: { value: 0 }, origin: { value: v3(0, 0, 0) }, dir: { value: v3(0, 0, 1) }, speed: { value: 30 }, spread: { value: 0.25 }, size: { value: 2 }, col: { value: new THREE.Color('#7aff7a') }, map: { value: softTex }, life: { value: 0.8 } };
    const m = new THREE.ShaderMaterial({ uniforms: u, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
      vertexShader: `uniform float time, t0, t1, speed, spread, size, life, proj; uniform vec3 origin, dir; attribute float seed; varying float vA;
        float h(float x){ return fract(sin(x * 91.7) * 43758.5); }
        void main(){ float birth = t0 + seed * (t1 - t0 + life) - life * 0.0; float age = time - birth; float ok = step(0.0, age) * step(age, life) * step(birth, t1);
          vec3 side = normalize(cross(dir, vec3(0.0, 1.0, 0.01))); vec3 up = normalize(cross(side, dir));
          float a = h(seed) * 6.2832, r = sqrt(h(seed + 3.1)) * spread;
          vec3 v = normalize(dir + side * cos(a) * r + up * sin(a) * r) * speed * (0.7 + 0.6 * h(seed + 7.7));
          vec3 p = origin + v * age * (1.0 - age / life * 0.45) + vec3(0.0, -2.0, 0.0) * age * age * (speed * 0.05);
          vec4 mv = modelViewMatrix * vec4(p, 1.0); gl_PointSize = ok * proj * size * (0.3 + age / life * 1.4) / -mv.z; vA = ok * (1.0 - age / life) * 0.9; gl_Position = projectionMatrix * mv; }`,
      fragmentShader: 'uniform sampler2D map; uniform vec3 col; varying float vA; void main(){ vec4 c = texture2D(map, gl_PointCoord); gl_FragColor = vec4(col * c.a * vA, 1.0); }' });
    const o = new THREE.Points(g, m); o.frustumCulled = false; FX.add(o); return { o, u }; })();
  const sparkle = (() => { const n = 500, seed = new Float32Array(n); for (let i = 0; i < n; i++) seed[i] = i / n; const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(n * 3), 3)); g.setAttribute('seed', new THREE.BufferAttribute(seed, 1));
    const u = { proj: world.U.proj, time: { value: 0 }, center: { value: v3() }, radius: { value: 5 }, height: { value: 5 }, amt: { value: 0 }, col: { value: new THREE.Color('#ffe070') }, map: { value: glowTex }, size: { value: 0.4 } };
    const m = new THREE.ShaderMaterial({ uniforms: u, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
      vertexShader: `uniform float time, radius, height, amt, size, proj; uniform vec3 center; attribute float seed; varying float vA; float h(float x){ return fract(sin(x * 91.7) * 43758.5); }
        void main(){ float a = h(seed) * 6.2832 + time * (1.0 + h(seed + 1.0) * 2.0), y = fract(h(seed + 2.0) + time * (0.3 + h(seed + 4.0) * 0.5)); float r = radius * (0.5 + 0.7 * h(seed + 3.0)) * (1.0 - y * 0.3);
          vec3 p = center + vec3(cos(a) * r, y * height, sin(a) * r); vec4 mv = modelViewMatrix * vec4(p, 1.0); gl_PointSize = proj * size * (0.4 + h(seed + 5.0)) / -mv.z * step(0.001, amt); vA = amt * sin(3.1416 * y); gl_Position = projectionMatrix * mv; }`,
      fragmentShader: 'uniform sampler2D map; uniform vec3 col; varying float vA; void main(){ vec4 c = texture2D(map, gl_PointCoord); gl_FragColor = vec4(col * c.a * vA, 1.0); }' });
    const o = new THREE.Points(g, m); o.frustumCulled = false; FX.add(o); return { o, u }; })();

  // ======================= sprinkler jets + falling water =======================
  const jets = (() => { const n = 5200, seed = new Float32Array(n); for (let i = 0; i < n; i++) seed[i] = i / n; const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(n * 3), 3)); g.setAttribute('seed', new THREE.BufferAttribute(seed, 1));
    const u = { time: { value: 0 }, on: { value: 0 }, map: { value: softTex }, s0: { value: v3(...[SPRINK[0][0], 9, SPRINK[0][1]]) }, s1: { value: v3(SPRINK[1][0], 9, SPRINK[1][1]) }, s2: { value: v3(SPRINK[2][0], 9, SPRINK[2][1]) }, size: { value: 2.4 }, proj: world.U.proj };
    const m = new THREE.ShaderMaterial({ uniforms: u, transparent: true, depthWrite: false,
      vertexShader: `uniform float time, on, size, proj; uniform vec3 s0, s1, s2; attribute float seed; varying float vA; float h(float x){ return fract(sin(x * 91.7) * 43758.5); }
        void main(){ float k = floor(seed * 3.0); vec3 o = k < 0.5 ? s0 : (k < 1.5 ? s1 : s2); float life = 2.4; float age = mod(time + h(seed) * life, life);
          float yaw = floor((time - age) * 7.0 + k) * 0.22 + (h(seed + 1.0) - 0.5) * 0.25; float sp = 60.0 + h(seed + 2.0) * 50.0, el = 0.75 + (h(seed + 3.0) - 0.5) * 0.25;
          vec3 v = vec3(sin(yaw) * cos(el), sin(el), cos(yaw) * cos(el)) * sp; vec3 p = o + v * age + vec3(0.0, -52.0, 0.0) * age * age;
          float ok = on * step(0.0, p.y); vec4 mv = modelViewMatrix * vec4(p, 1.0); gl_PointSize = ok * proj * size * (0.6 + h(seed + 4.0)) / -mv.z; vA = ok * 0.8; gl_Position = projectionMatrix * mv; }`,
      fragmentShader: 'uniform sampler2D map; varying float vA; void main(){ vec4 c = texture2D(map, gl_PointCoord); gl_FragColor = vec4(vec3(0.85, 0.95, 1.0), c.a * vA); }' });
    const o = new THREE.Points(g, m); o.frustumCulled = false; FX.add(o); return { o, u }; })();
  // big falling drops (the waterfall) around a point; streaks stretched along their fall
  const rainN = 700; const rain = new THREE.InstancedMesh(new THREE.SphereGeometry(1, 10, 8), new THREE.MeshPhysicalMaterial({ color: '#e8f6ff', roughness: 0.02, transmission: 0.9, thickness: 1, ior: 1.33, transparent: true, opacity: 0.85, envMapIntensity: 2.5 }), rainN);
  rain.frustumCulled = false; FX.add(rain); const rainSeed = Array.from({ length: rainN }, (_, i) => { const r = rnd(500 + i); return [r(), r(), r(), r()]; });
  const dmy = new THREE.Object3D();
  function updateRain(t, def) { rain.visible = !!def; if (!def) return; const [cx, cy, cz] = def.c, R = def.r ?? 40, H = def.h ?? 80, sp = def.speed ?? 90, amt = def.amt ?? 1;
    rainSeed.forEach(([a, b, c, d], i) => { const on = i / rainN < amt; const y = cy + H - ((t * sp * (0.8 + d * 0.4) + c * H) % H); const ang = a * 2 * PI, rr = Math.sqrt(b) * R; dmy.position.set(cx + Math.cos(ang) * rr, y, cz + Math.sin(ang) * rr);
      const s = on ? (0.35 + d * 0.45) * (def.size ?? 1) : 0; dmy.scale.set(s, s * 3.2, s); dmy.rotation.set(0, 0, 0); dmy.updateMatrix(); rain.setMatrixAt(i, dmy.matrix); }); rain.instanceMatrix.needsUpdate = true; }

  // ======================= glass shards (jars breaking) =======================
  const shardN = 900; const shards = new THREE.InstancedMesh(new THREE.TetrahedronGeometry(1, 0), new THREE.MeshPhysicalMaterial({ color: '#f0faff', roughness: 0.05, metalness: 0.2, transmission: 0.7, transparent: true, opacity: 0.8, envMapIntensity: 3, side: THREE.DoubleSide }), shardN);
  shards.frustumCulled = false; FX.add(shards); const shardSeed = Array.from({ length: shardN }, (_, i) => { const r = rnd(900 + i); return [r(), r(), r(), r(), r()]; });
  // bursts: [{ t0, p: [x,y,z], s: size, floor: y }]
  function updateShards(t, bursts) { let n = 0; for (const b of bursts) { const age = t - b.t0; if (age < 0 || age > 2.5) continue; const per = b.n ?? 40;
      for (let k = 0; k < per && n < shardN; k++, n++) { const [a, c, d, e, f] = shardSeed[n]; const ang = a * 2 * PI, sp = (8 + c * 22) * (b.s ?? 1), up = (6 + d * 18) * (b.s ?? 1);
        let x = b.p[0] + Math.cos(ang) * sp * age * 0.6, z = b.p[2] + Math.sin(ang) * sp * age * 0.6, y = b.p[1] + up * age - 45 * (b.s ?? 1) * age * age; const fl = b.floor ?? 0;
        if (y < fl) { y = fl + 0.2; } dmy.position.set(x, y, z); dmy.rotation.set(age * 9 * e, age * 7 * f, age * 5); dmy.scale.setScalar((0.3 + e * 0.8) * (b.s ?? 1)); dmy.updateMatrix(); shards.setMatrixAt(n, dmy.matrix); } }
    for (; n < shardN; n++) { dmy.scale.setScalar(0); dmy.updateMatrix(); shards.setMatrixAt(n, dmy.matrix); } shards.instanceMatrix.needsUpdate = true; }

  // dust puffs (ground shake / paw slam / landing): soft sprites expanding
  const puffs = []; for (let i = 0; i < 60; i++) { const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: softTex, color: '#c8b08a', transparent: true, depthWrite: false, opacity: 0 })); s.visible = false; FX.add(s); puffs.push(s); }
  function updatePuffs(t, list) { let n = 0; for (const b of list) { const age = t - b.t0; if (age < 0 || age > 1.6) continue; const per = b.n ?? 10;
      for (let k = 0; k < per && n < puffs.length; k++, n++) { const s = puffs[n], a = k / per * 2 * PI + b.t0; const r = (b.r ?? 6) * (0.4 + age * 1.4); s.visible = true; s.position.set(b.p[0] + Math.cos(a) * r, b.p[1] + 1 + age * (b.rise ?? 3), b.p[2] + Math.sin(a) * r);
        s.scale.setScalar((b.size ?? 6) * (0.6 + age)); s.material.opacity = 0.55 * (1 - age / 1.6); s.material.color.set(b.col || '#c8b08a'); } }
    for (; n < puffs.length; n++) puffs[n].visible = false; }

  // ======================= falling jars (empty ones knocked off the shelves) =======================
  const fallers = world.jars.filter(j => j.person < 0 && j.y > 100).slice(0, 4);

  // ======================= placement =======================
  function placeCreature(name, def, lt, t) {
    const c = C[name]; c.G.visible = !!def; if (!def) return;
    let p = (def.pos || [0, 0, 0]).slice(), ry = def.rotY ?? 0;
    if (def.path) { const k = ease[def.path.e || 'io'](ramp(lt, def.path.from ?? 0, def.path.to)); const q = def.path.p; p = p.map((x, i) => lerp(x, q[i], k)); if (def.path.arc) p[1] += Math.sin(PI * k) * def.path.arc;
      if (def.pathYaw) { const dx = q[0] - def.pos[0], dz = q[2] - def.pos[2]; ry = Math.atan2(dx, dz) + (def.rotY ?? 0); } }
    if (def.fn) { const o = def.fn(lt, t); if (o.pos) p = o.pos; if (o.rotY !== undefined) ry = o.rotY; }
    if (def.hover) { p[1] += Math.sin(t * 2.1 + (def.ph || 0)) * def.hover; p[0] += Math.sin(t * 1.3 + (def.ph || 0)) * def.hover * 0.6; }
    c.G.position.set(...p); c.G.rotation.set(def.rotX ?? 0, ry, def.rotZ ?? 0, 'YXZ');
    let sc = def.scale ?? 1; if (Array.isArray(sc)) sc = lerp(sc[0], sc[1], ease[sc[4] || 'io'](ramp(lt, sc[2], sc[3]))); c.G.scale.setScalar(sc);
    const pp = sample(def.keys, lt, c.DEF); def.extra?.(lt, pp, t); c.pose(pp, lt, t, def); c.G.updateMatrixWorld(true);
  }
  // the ant army: ants walk +x along the trail; spacing ~17; they climb the anthill and vanish into it
  function updateArmy(t, def) { ARMY.visible = !!def; if (!def) return; const sp = def.speed ?? 16, gap = 17, L = HILL.x - TRAIL.x0 + 10, stopAt = def.stop;
    ANTS.forEach((a, i) => { let x = TRAIL.x0 + ((i * gap + (t - (def.t0 ?? 0)) * sp) % L + L) % L; if (i * gap >= L || (def.only && !def.only(i, x))) { a.G.visible = false; return; }
      const z = world.trailZ(x) + Math.sin(i * 2.3) * 3.5; const y = hillY(x, z); a.G.visible = !(x > HILL.x - 3);
      a.G.position.set(x, y, z); a.G.rotation.set(-Math.atan2(hillY(x + 2, z) - hillY(x - 2, z), 4) * 0.9, PI / 2 + Math.sin(t * 2 + i) * 0.06, 0, 'YXZ'); poseAnt(a, 1, t); a.G.updateMatrixWorld(true); }); }

  function update(t, shot, lt, info) {
    for (const name of Object.keys(C)) placeCreature(name, shot.cr?.[name], lt, t);
    updateArmy(t, shot.army);
    mist.o.visible = !!info.mist; if (info.mist) { const M = info.mist; Object.assign(mist.u.t0, { value: M.t0 }); mist.u.t1.value = M.t1; mist.u.time.value = t; mist.u.origin.value.copy(M.origin); mist.u.dir.value.copy(M.dir).normalize();
      mist.u.speed.value = M.speed ?? 30; mist.u.spread.value = M.spread ?? 0.25; mist.u.size.value = M.size ?? 2; mist.u.life.value = M.life ?? 0.8; mist.u.col.value.set(M.col || '#8aff8a'); }
    sparkle.o.visible = !!info.sparkle; if (info.sparkle) { const S = info.sparkle; sparkle.u.time.value = t; sparkle.u.center.value.copy(S.c); sparkle.u.radius.value = S.r; sparkle.u.height.value = S.h; sparkle.u.amt.value = S.amt ?? 1; sparkle.u.size.value = S.size ?? 0.4; sparkle.u.col.value.set(S.col || '#ffe070'); }
    jets.o.visible = (info.jets ?? 0) > 0; jets.u.on.value = info.jets ?? 0; jets.u.time.value = t;
    updateRain(t, shot.rain);
    updateShards(t, info.bursts || []);
    updatePuffs(t, info.puffs || []);
    // knocked-off jars
    fallers.forEach((j, k) => { const t0 = info.knock !== undefined ? info.knock + k * 0.35 : 1e9, age = t - t0; if (age < 0) { j.G.position.set(j.x, j.y, j.z); j.G.rotation.set(0, 0, 0); j.G.visible = true; return; }
      const fallT = Math.sqrt(2 * j.y / 300); const k2 = Math.min(age, fallT); j.G.position.set(j.x + 18 + k2 * 40, j.y - 150 * k2 * k2, j.z + (k - 1.5) * 4); j.G.rotation.set(k2 * 4, 0, -k2 * 5); j.G.visible = age < fallT; });
  }
  const fallBursts = knock => fallers.map((j, k) => ({ t0: knock + k * 0.35 + Math.sqrt(2 * j.y / 300), p: [j.x + 18 + Math.sqrt(2 * j.y / 300) * 40, 1.5, j.z + (k - 1.5) * 4], s: 1.2, n: 45, floor: 1.5 }));

  const parts = { head: A0.head, crumb: A0.crumb, crumbTop: A0.ctop, beetleG: BTL.G, antB: A0.B, pron: BTL.pron, beetleB: BTL.B, leaf: LEAF.m, paw: CAT.FR.paw, catHead: CAT.head };
  return { C, parts, update, makeBottle, ANTS, A0, BTL, CAT, FRG, LEAF, WEBG, fallBursts, hillY };
}
