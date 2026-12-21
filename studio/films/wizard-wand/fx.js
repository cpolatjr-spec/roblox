// Props and effects of "The Wand Nobody Wanted": hand props (the cracked stick, the living-oak staff, the ice / fire /
// black / silver / Grimvale wands, generic wands), the wand that flies down from the swirl, the stick that rolls out of
// the box, frost, fire, crackling lightning arcs, sparkles, spell bolts and beams, explosions, flying snapping books, the
// glowing book with the drawing of the First Wand, the library floor that drops away, the Grand Dragon (crystal-dragon
// rig from Crystal Deep) with smoke and fire breath, wand shards. Everything is computed from t and S only.
import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { canvasTex, wbox } from './world.js';
import { rnd, lerp, clamp01, ramp, ease, v3, LIB, CAVE } from './util.js';

const PI = Math.PI, up = new THREE.Vector3(0, 1, 0);
const FONT = (wt, px, fam = 'Georgia, "Times New Roman", serif') => `${wt} ${px}px ${fam}`;

export function buildFx({ scene, world, tm, std, glowTex }) {
  const G = new THREE.Group(); scene.add(G);
  const mesh = (g, m, parent = G, x = 0, y = 0, z = 0, cast = true) => { const o = new THREE.Mesh(g, m); o.position.set(x, y, z); o.castShadow = cast; parent.add(o); return o; };
  const add = (c, o = 1) => new THREE.MeshBasicMaterial({ color: c, transparent: true, opacity: o, depthWrite: false, blending: THREE.AdditiveBlending, toneMapped: false, fog: false });
  const spr = (c, s, parent = G, o = 1) => { const sp = new THREE.Sprite(new THREE.SpriteMaterial({ map: glowTex, color: c, transparent: true, opacity: o, depthWrite: false, blending: THREE.AdditiveBlending, fog: false })); sp.scale.setScalar(s); parent.add(sp); return sp; };
  const facet = g => { g = g.toNonIndexed(); g.computeVertexNormals(); return g; };
  const R = rnd(5);

  // ======================= hand props =======================
  // A prop hangs from the hand along local -y (the direction the arm points); userData.tip marks the end.
  const barkM = tm('wood', '#6a4426'), barkDk = tm('wood', '#4a2c18');
  function tipOn(g, y) { const t = new THREE.Object3D(); t.position.set(0, y, 0); g.add(t); g.userData.tip = t; return t; }
  function stick() {
    const g = new THREE.Group();
    const parts = [new THREE.CylinderGeometry(0.07, 0.11, 2.4, 6).translate(0, -1.0, 0), new THREE.CylinderGeometry(0.035, 0.06, 0.6, 5).rotateZ(0.7).translate(0.18, -1.3, 0), new THREE.ConeGeometry(0.06, 0.25, 5).rotateZ(PI).translate(0, -2.3, 0)];
    mesh(mergeGeometries(parts.map(p => p.toNonIndexed())), barkM, g, 0, 0.2, 0);
    const crackM = add('#ffc850', 0); const crack = mesh(new THREE.BoxGeometry(0.03, 1.4, 0.13), crackM, g, 0.05, -0.9, 0.06, false); crack.rotation.z = 0.05;
    const glow = spr('#ffc850', 1.2, g, 0); glow.position.set(0, -1.0, 0);
    g.userData.crack = crackM; g.userData.glow = glow; tipOn(g, -2.3);
    return g;
  }
  function staff() {
    const g = new THREE.Group();
    const pts = []; for (let k = 0; k <= 10; k++) { const y = 1.4 - k * 0.75; pts.push(v3(Math.sin(k * 1.3) * 0.12, y, Math.cos(k * 1.1) * 0.1)); }
    mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), 40, 0.16, 7), barkM, g);
    // the knotted crown at the top: twisting branches around a glowing gold heart, with leaves
    const crown = new THREE.Group(); crown.position.set(0, 1.5, 0); g.add(crown);
    for (let k = 0; k < 5; k++) { const a = k / 5 * PI * 2; const c = []; for (let j = 0; j <= 6; j++) { const u = j / 6; c.push(v3(Math.cos(a + u * 2) * 0.5 * Math.sin(u * PI) , u * 1.6, Math.sin(a + u * 2) * 0.5 * Math.sin(u * PI))); }
      mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(c), 16, 0.06, 5), barkDk, crown); }
    const leafM = new THREE.MeshStandardMaterial({ color: '#5ac84a', emissive: '#2a8a2a', emissiveIntensity: 0.6, side: THREE.DoubleSide, roughness: 0.6 });
    const leafG = new THREE.CircleGeometry(0.22, 6); leafG.scale(0.6, 1.2, 1);
    const leaves = []; for (let k = 0; k < 26; k++) { const y = 1.8 - R() * 7.5, a = R() * PI * 2; const l = mesh(leafG, leafM, g, Math.cos(a) * 0.22, y, Math.sin(a) * 0.22, false); l.rotation.set(R() * 2, a, R() * 2); leaves.push(l); }
    const heart = mesh(new THREE.OctahedronGeometry(0.32, 1), new THREE.MeshBasicMaterial({ color: new THREE.Color('#ffd060').multiplyScalar(3), toneMapped: false }), crown, 0, 0.8, 0, false);
    const halo = spr('#ffcf60', 3.2, crown, 0.9); halo.position.set(0, 0.8, 0);
    const vines = []; for (let k = 0; k < 4; k++) { const c = []; for (let j = 0; j <= 12; j++) { const y = 1.2 - j * 0.6, a = k * 1.6 + j * 0.9; c.push(v3(Math.cos(a) * 0.2, y, Math.sin(a) * 0.2)); }
      vines.push(mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(c), 40, 0.035, 4), new THREE.MeshBasicMaterial({ color: new THREE.Color('#ffd060').multiplyScalar(2), toneMapped: false }), g, 0, 0, 0, false)); }
    g.userData = { leaves, halo, heart, crown, vines }; tipOn(g, 2.3);
    return g;
  }
  function wandOf({ len = 1.8, r0 = 0.06, r1 = 0.035, m = barkDk, gem = null, gemS = 0.12, glowC = null, twist = 0 } = {}) {
    const g = new THREE.Group();
    const handle = mesh(new THREE.CylinderGeometry(r0 * 1.4, r0 * 1.3, 0.5, 8), m, g, 0, -0.1, 0);
    if (twist) { const pts = []; for (let k = 0; k <= 8; k++) pts.push(v3(Math.sin(k * 1.7) * 0.05, -0.3 - k / 8 * len, Math.cos(k * 1.7) * 0.05)); mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), 24, r0, 6), m, g); }
    else mesh(new THREE.CylinderGeometry(r1, r0, len, 8), m, g, 0, -0.3 - len / 2, 0);
    if (gem) { mesh(new THREE.OctahedronGeometry(gemS, 0), new THREE.MeshBasicMaterial({ color: new THREE.Color(gem).multiplyScalar(2.5), toneMapped: false }), g, 0, -0.35 - len, 0, false); }
    const glow = spr(glowC || gem || '#ffffff', 0.9, g, glowC || gem ? 0.8 : 0); glow.position.set(0, -0.35 - len, 0);
    g.userData.glow = glow; tipOn(g, -0.4 - len);
    return g;
  }
  const iceM = new THREE.MeshStandardMaterial({ color: '#c8f0ff', emissive: '#60c8ff', emissiveIntensity: 0.8, roughness: 0.05, metalness: 0.1, transparent: true, opacity: 0.85, flatShading: true });
  const fireWM = new THREE.MeshStandardMaterial({ color: '#ff6a1a', emissive: '#ff4a00', emissiveIntensity: 1.6, roughness: 0.4 });
  const silverM = new THREE.MeshStandardMaterial({ color: '#e8eef8', metalness: 1, roughness: 0.15 });
  const blackM = new THREE.MeshStandardMaterial({ color: '#141218', metalness: 0.6, roughness: 0.25 });
  const grimM = new THREE.MeshStandardMaterial({ color: '#2a1420', metalness: 0.3, roughness: 0.4 });
  function fireWand() { const g = wandOf({ len: 3.6, r0: 0.14, r1: 0.08, m: fireWM, gem: '#ffb020', gemS: 0.3 }); const fl = []; for (let k = 0; k < 6; k++) { const s = spr(['#ff6a1a', '#ffb020', '#ff3a10'][k % 3], 1.2, g, 0.8); s.position.set(0, -1.0 - k * 0.55, 0); fl.push(s); } g.userData.flames = fl; return g; }
  const props = {
    stick, staff, fireWand,
    iceWand: () => wandOf({ len: 1.9, r0: 0.07, r1: 0.03, m: iceM, gem: '#a0e8ff' }),
    blackWand: () => wandOf({ len: 2.0, r0: 0.07, r1: 0.04, m: blackM, gem: '#ff1020', gemS: 0.16 }),
    silverWand: () => wandOf({ len: 1.9, r0: 0.06, r1: 0.03, m: silverM, gem: '#c8e8ff', glowC: '#e0f0ff' }),
    grimWand: () => wandOf({ len: 2.4, r0: 0.08, m: grimM, gem: '#ff2030', gemS: 0.18, twist: 1 }),
    wand: () => wandOf({ len: 1.7, m: barkM }),
    wandB: () => wandOf({ len: 1.7, m: tm('wood', '#c8a070'), gem: '#6aff7a', gemS: 0.08 }),
    wandC: () => wandOf({ len: 1.7, m: blackM, gem: '#c070ff', gemS: 0.08 }),
  };

  // ======================= particle pool (sparkles, frost, embers, debris) =======================
  // A burst = { p (centre), k (0..1 progress), n, col, spread, up, size, seed }; drawn from a shared pool each frame.
  const NP = 3000, pP = new Float32Array(NP * 3), pC = new Float32Array(NP * 3);
  const pG = new THREE.BufferGeometry(); pG.setAttribute('position', new THREE.BufferAttribute(pP, 3)); pG.setAttribute('color', new THREE.BufferAttribute(pC, 3));
  const parts = new THREE.Points(pG, new THREE.PointsMaterial({ size: 0.45, map: glowTex, vertexColors: true, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, fog: false })); G.add(parts); parts.frustumCulled = false;
  const pBig = new THREE.Points(new THREE.BufferGeometry(), parts.material.clone()); pBig.material.size = 1.4;
  const NPB = 600, pbP = new Float32Array(NPB * 3), pbC = new Float32Array(NPB * 3); pBig.geometry.setAttribute('position', new THREE.BufferAttribute(pbP, 3)); pBig.geometry.setAttribute('color', new THREE.BufferAttribute(pbC, 3)); G.add(pBig); pBig.frustumCulled = false;
  const tc = new THREE.Color();
  function drawBursts(list, P, C, N) {
    let i = 0;
    for (const b of list) { const r = rnd(b.seed || 7); tc.set(b.col || '#ffffff'); const k = b.k;
      for (let j = 0; j < (b.n || 60) && i < N; j++, i++) { const a = r() * PI * 2, e = (r() - 0.3) * PI * (b.flat ? 0.1 : 1), sp = (b.spread || 3) * (0.3 + r() * 0.7);
        const d = sp * ease.out(Math.min(1, k * 1.4)); const x = b.p[0] + Math.cos(a) * Math.cos(e) * d, z = b.p[2] + Math.sin(a) * Math.cos(e) * d;
        const y = b.p[1] + Math.sin(e) * d + (b.up || 0) * k - (b.grav || 0) * k * k;
        P.set([x, y, z], i * 3); const f = Math.max(0, 1 - k) * (0.5 + 0.5 * Math.sin(j + k * 20)) * (b.bright || 1.6); C.set([tc.r * f, tc.g * f, tc.b * f], i * 3); } }
    for (; i < N; i++) { P.set([0, -9999, 0], i * 3); }
  }

  // ======================= the flying wand (from the swirl to a hand) + the rolling stick =======================
  const flyer = new THREE.Group(); G.add(flyer); let flyerKind = null; const flyTrail = spr('#ffffff', 3, G, 0);
  const rollStick = stick(); G.add(rollStick); rollStick.visible = false;

  // ======================= frost disk, fire ring =======================
  const frostT = canvasTex(512, 512, (g, w) => { const c = w / 2; for (let k = 0; k < 90; k++) { const a = R() * PI * 2, l = 60 + R() * 190; g.strokeStyle = `rgba(220,245,255,${0.3 + R() * 0.6})`; g.lineWidth = 2 + R() * 4; g.beginPath(); g.moveTo(c, c);
      let x = c, y = c; for (let s = 0; s < 6; s++) { x += Math.cos(a + (R() - 0.5) * 0.6) * l / 6; y += Math.sin(a + (R() - 0.5) * 0.6) * l / 6; g.lineTo(x, y); } g.stroke(); }
    const gr = g.createRadialGradient(c, c, 0, c, c, c); gr.addColorStop(0, 'rgba(230,250,255,0.9)'); gr.addColorStop(0.5, 'rgba(200,240,255,0.5)'); gr.addColorStop(1, 'rgba(200,240,255,0)'); g.fillStyle = gr; g.fillRect(0, 0, w, w); });
  const frost = mesh(new THREE.PlaneGeometry(1, 1), new THREE.MeshStandardMaterial({ map: frostT, transparent: true, depthWrite: false, color: '#e8f8ff', emissive: '#6ac8ff', emissiveIntensity: 0.6, roughness: 0.05, metalness: 0.3 }), G, 0, 0.1, 0, false); frost.rotation.x = -PI / 2; frost.receiveShadow = true;
  const iceSpikes = new THREE.Group(); G.add(iceSpikes); for (let k = 0; k < 16; k++) { const a = k / 16 * PI * 2 + R() * 0.3, d = 2.5 + R() * 3; const hh = 1 + R() * 1.6; const s = mesh(facet(new THREE.ConeGeometry(0.25 + R() * 0.2, hh, 5)), iceM, iceSpikes, Math.cos(a) * d, 0, Math.sin(a) * d, false); s.rotation.set((R() - 0.5) * 0.6, 0, (R() - 0.5) * 0.6); s.userData.h = hh; }

  // ======================= lightning arcs (jagged lines), bolts, beams, explosions =======================
  const NA = 24, arcs = [];
  for (let k = 0; k < NA; k++) { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(14 * 3), 3));
    const l = new THREE.Line(g, new THREE.LineBasicMaterial({ color: '#ff4040', transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, toneMapped: false, fog: false })); l.frustumCulled = false; G.add(l);
    const g2 = g.clone(); const l2 = new THREE.Line(g2, l.material.clone()); l2.frustumCulled = false; G.add(l2); arcs.push({ l, l2 }); }
  const a0 = new THREE.Vector3(), a1 = new THREE.Vector3(), tmp = new THREE.Vector3();
  function drawArc(i, from, to, col, t, seed, jag = 0.5) {
    const A = arcs[i]; if (!A) return; const p = A.l.geometry.attributes.position, p2 = A.l2.geometry.attributes.position; const r = rnd(seed + Math.floor(t * 24) * 13);
    a0.set(...from); a1.set(...to); const L = a0.distanceTo(a1);
    for (let k = 0; k < 14; k++) { const u = k / 13; tmp.lerpVectors(a0, a1, u); const j = (k === 0 || k === 13) ? 0 : jag * L * 0.12; p.setXYZ(k, tmp.x + (r() - 0.5) * j, tmp.y + (r() - 0.5) * j, tmp.z + (r() - 0.5) * j); p2.setXYZ(k, p.getX(k) + 0.04, p.getY(k) + 0.04, p.getZ(k)); }
    p.needsUpdate = p2.needsUpdate = true; A.l.visible = A.l2.visible = true; A.l.material.color.set(col).multiplyScalar(3); A.l2.material.color.set('#ffffff').multiplyScalar(2);
  }
  const NB = 4, bolts = [];
  for (let k = 0; k < NB; k++) { const g = new THREE.Group(); G.add(g); const core = mesh(new THREE.SphereGeometry(1, 20, 14), add('#ffffff'), g, 0, 0, 0, false); const s1 = spr('#ff3030', 5, g, 0.8), s2 = spr('#ff3030', 12, g, 0.3);
    const L = new THREE.PointLight('#ff3030', 0, 40, 1.4); g.add(L); bolts.push({ g, core, s1, s2, L }); }
  const NBm = 3, beams = [];
  for (let k = 0; k < NBm; k++) { const g = new THREE.Group(); G.add(g); const c1 = mesh(new THREE.CylinderGeometry(1, 1, 1, 16, 1, true).translate(0, 0.5, 0).rotateX(PI / 2), add('#ffffff'), g, 0, 0, 0, false); const c2 = mesh(new THREE.CylinderGeometry(1, 1, 1, 16, 1, true).translate(0, 0.5, 0).rotateX(PI / 2), add('#ffcf50', 0.5), g, 0, 0, 0, false);
    c1.material.side = c2.material.side = THREE.DoubleSide; const L = new THREE.PointLight('#ffcf50', 0, 60, 1.3); g.add(L); beams.push({ g, c1, c2, L }); }
  const NX = 5, booms = [];
  for (let k = 0; k < NX; k++) { const s = spr('#ffffff', 1, G, 0); const ring = mesh(new THREE.RingGeometry(0.8, 1, 48), add('#ffffff'), G, 0, 0, 0, false); ring.material.side = THREE.DoubleSide; const L = new THREE.PointLight('#ffffff', 0, 60, 1.3); G.add(L); booms.push({ s, ring, L }); }

  // ======================= flying books =======================
  const coverMs = ['#8a2a2a', '#2a4a8a', '#2a6a3a', '#5a2a6a', '#8a6a2a', '#3a3a3a'].map(c => new THREE.MeshStandardMaterial({ color: c, roughness: 0.7, side: THREE.DoubleSide }));
  const pageM = new THREE.MeshStandardMaterial({ color: '#f0e6cc', roughness: 0.9, side: THREE.DoubleSide });
  const books = [];
  for (let k = 0; k < 14; k++) { const B = new THREE.Group(); G.add(B); const m = coverMs[k % coverMs.length];
    const spine = mesh(wbox(0.3, 1.6, 0.4), m, B, 0, 0, 0); const cl = new THREE.Group(), cr = new THREE.Group(); B.add(cl, cr);
    mesh(new THREE.BoxGeometry(1.2, 1.6, 0.06).translate(0.6, 0, 0), m, cl); mesh(new THREE.BoxGeometry(1.15, 1.5, 0.18).translate(0.58, 0, 0.1), pageM, cl);
    mesh(new THREE.BoxGeometry(1.2, 1.6, 0.06).translate(-0.6, 0, 0), m, cr); mesh(new THREE.BoxGeometry(1.15, 1.5, 0.18).translate(-0.58, 0, 0.1), pageM, cr);
    for (let j = 0; j < 5; j++) { const tooth = mesh(new THREE.ConeGeometry(0.06, 0.22, 4), new THREE.MeshStandardMaterial({ color: '#f8f4ea' }), cl, 1.1, -0.6 + j * 0.3, 0.12, false); tooth.rotation.z = PI / 2; }
    B.userData = { cl, cr, k }; books.push(B); }

  // ======================= the glowing book on the stone table (the drawing of the First Wand) =======================
  const pageT = canvasTex(1024, 640, (g, w, h) => {
    g.fillStyle = '#efe2c0'; g.fillRect(0, 0, w, h); for (let k = 0; k < 400; k++) { g.fillStyle = `rgba(120,90,50,${R() * 0.06})`; g.fillRect(R() * w, R() * h, 20 + R() * 60, 2 + R() * 8); }
    g.fillStyle = 'rgba(80,50,20,0.25)'; g.fillRect(w / 2 - 6, 0, 12, h);
    // left page: the drawing of the staff
    g.save(); g.translate(256, 300); g.strokeStyle = '#3a2410'; g.lineWidth = 9; g.lineCap = 'round';
    g.beginPath(); for (let k = 0; k <= 20; k++) { const y = 230 - k * 22; g.lineTo(Math.sin(k * 0.9) * 10, y); } g.stroke();
    g.lineWidth = 4; for (let k = 0; k < 5; k++) { const a = -PI / 2 + (k - 2) * 0.45; g.beginPath(); g.moveTo(0, -210); g.quadraticCurveTo(Math.cos(a) * 60, -230 + Math.sin(a) * 30, Math.cos(a) * 30, -280); g.stroke(); }
    g.fillStyle = '#d8a020'; g.beginPath(); g.arc(0, -255, 18, 0, 7); g.fill(); g.strokeStyle = 'rgba(216,160,32,0.6)'; g.lineWidth = 3; for (let k = 0; k < 12; k++) { const a = k / 12 * PI * 2; g.beginPath(); g.moveTo(Math.cos(a) * 28, -255 + Math.sin(a) * 28); g.lineTo(Math.cos(a) * 60, -255 + Math.sin(a) * 60); g.stroke(); }
    g.fillStyle = '#3a7a2a'; for (let k = 0; k < 18; k++) { const y = 180 - k * 24, s = k % 2 ? 1 : -1; g.beginPath(); g.ellipse(s * 20, y, 12, 6, s * 0.6, 0, 7); g.fill(); }
    g.strokeStyle = '#3a2410'; g.lineWidth = 5; g.beginPath(); g.moveTo(-14, 40); g.lineTo(6, 10); g.lineTo(-8, -20); g.lineTo(10, -50); g.stroke();   // the crack
    g.restore();
    g.fillStyle = '#3a2410'; g.font = FONT('italic 700', 40); g.textAlign = 'center'; g.fillText('The First Wand', 256, 70);
    // right page: the words
    g.font = FONT(700, 44); g.fillStyle = '#5a1a10'; g.fillText('SNAPPED', 768, 200); g.fillText('AND LOST', 768, 260);
    g.font = FONT('italic 400', 32); g.fillStyle = '#3a2410'; g.fillText('one hundred years ago', 768, 330);
    g.strokeStyle = '#5a1a10'; g.lineWidth = 3; g.beginPath(); g.moveTo(620, 370); g.lineTo(916, 370); g.stroke();
    g.font = FONT(400, 22); for (let k = 0; k < 6; k++) { g.fillStyle = 'rgba(60,36,16,0.55)'; g.fillRect(600, 410 + k * 30, 336 - (k % 3) * 40, 10); }
  });
  const gbook = new THREE.Group(); gbook.position.set(LIB.x, 4.25, 0); G.add(gbook);
  const gbL = new THREE.Group(), gbR = new THREE.Group(); gbook.add(gbL, gbR);
  const gCover = new THREE.MeshStandardMaterial({ color: '#4a1a2a', roughness: 0.6 });
  mesh(new THREE.BoxGeometry(2.1, 0.08, 2.7).translate(-1.05, 0, 0), gCover, gbL); mesh(new THREE.BoxGeometry(2.1, 0.08, 2.7).translate(1.05, 0, 0), gCover, gbR);
  const pgL = new THREE.PlaneGeometry(2, 2.6); pgL.translate(-1, 0, 0); const uvL = pgL.attributes.uv; for (let i = 0; i < uvL.count; i++) uvL.setX(i, uvL.getX(i) * 0.5);
  const pgR = new THREE.PlaneGeometry(2, 2.6); pgR.translate(1, 0, 0); const uvR = pgR.attributes.uv; for (let i = 0; i < uvR.count; i++) uvR.setX(i, 0.5 + uvR.getX(i) * 0.5);
  const pageMat = new THREE.MeshStandardMaterial({ map: pageT, roughness: 0.9, emissive: '#ffd080', emissiveMap: pageT, emissiveIntensity: 0.5 });
  mesh(pgL, pageMat, gbL, 0, 0.06, 0, false).rotation.x = -PI / 2; mesh(pgR, pageMat, gbR, 0, 0.06, 0, false).rotation.x = -PI / 2;
  const gbGlow = spr('#ffd070', 3.5, gbook, 0.3); gbGlow.position.set(0, 1, 0); const gbLight = new THREE.PointLight('#ffd070', 0, 18, 1.5); gbLight.position.set(0, 2, 0); gbook.add(gbLight);
  const pageMotes = { p: [LIB.x, 5, 0] };

  // ======================= the library floor that drops away =======================
  const floorPieces = [];
  { const sM = tm('rock', '#6a6070'); for (let k = 0; k < 10; k++) { const a0_ = k / 10 * PI * 2, a1_ = (k + 1) / 10 * PI * 2; for (const [r0, r1] of [[0, 8], [8, 18]]) {
      const g = new THREE.CylinderGeometry(r1, r1, 1.6, 6, 1, false, a0_, a1_ - a0_); if (r0) { /* outer ring piece approximated by a wedge */ }
      const o = mesh(g, sM, G, LIB.x, -0.8, 0); o.userData = { r: (r0 + r1) / 2, a: (a0_ + a1_) / 2, spin: v3(R() - 0.5, R() - 0.5, R() - 0.5).multiplyScalar(3), d: R() * 0.4 }; floorPieces.push(o); } } }

  // ======================= the Grand Dragon (crystal-dragon rig) =======================
  const dragons = {};
  function makeDragon(name, { body = '#8c4ce0', glowCol = '#5a1aa8', wingCol = '#ffc860', eye = '#ffe27a', scale = 1 } = {}) {
    const D = new THREE.Group(); G.add(D);
    const bodyM = new THREE.MeshStandardMaterial({ color: body, emissive: glowCol, emissiveIntensity: 0.6, roughness: 0.22, metalness: 0.15, flatShading: true });
    const darkM = new THREE.MeshStandardMaterial({ color: new THREE.Color(body).multiplyScalar(0.55), emissive: glowCol, emissiveIntensity: 0.3, roughness: 0.3, metalness: 0.2, flatShading: true });
    const spikeM = new THREE.MeshStandardMaterial({ color: '#ffd890', emissive: '#d08a20', emissiveIntensity: 1.0, roughness: 0.1, flatShading: true });
    const eyeM = new THREE.MeshBasicMaterial({ color: new THREE.Color(eye).multiplyScalar(2.5), toneMapped: false });
    const veinM = new THREE.MeshBasicMaterial({ color: new THREE.Color(wingCol).multiplyScalar(0.9) });
    const wingTex = canvasTex(256, 128, (g) => { const gr = g.createLinearGradient(0, 0, 256, 0); gr.addColorStop(0, '#ffb050'); gr.addColorStop(0.45, '#c060ff'); gr.addColorStop(1, '#6020b0'); g.fillStyle = gr; g.fillRect(0, 0, 256, 128);
      g.strokeStyle = 'rgba(255,230,160,0.9)'; g.lineWidth = 3; for (let k = 0; k < 6; k++) { g.beginPath(); g.moveTo(0, 64); g.quadraticCurveTo(100, 64 + (k - 2.5) * 10, 256, (k + 0.5) * 21); g.stroke(); } });
    const wingM = new THREE.MeshBasicMaterial({ map: wingTex, transparent: true, opacity: 0.85, side: THREE.DoubleSide, depthWrite: false, color: new THREE.Color(1.1, 1.05, 1.1) });
    const root = new THREE.Group(); D.add(root);
    const torso = mesh(facet(new THREE.IcosahedronGeometry(1, 1)), bodyM, root, 0, 2.7, 0); torso.scale.set(1.15, 1.05, 2.3);
    const chest = mesh(facet(new THREE.IcosahedronGeometry(1, 1)), bodyM, root, 0, 2.95, 1.4); chest.scale.set(1.05, 1.1, 1.1);
    const belly = mesh(facet(new THREE.IcosahedronGeometry(1, 1)), darkM, root, 0, 2.2, 0.2); belly.scale.set(0.9, 0.7, 1.9);
    for (let k = 0; k < 7; k++) { const z = 1.6 - k * 0.6, s = 0.55 - Math.abs(k - 2.5) * 0.06; const sp = mesh(facet(new THREE.ConeGeometry(0.18 * s * 2, 0.8 * s * 2, 5)), spikeM, root, 0, 3.55 + Math.sin(k * 0.6) * 0.1, z, false); sp.rotation.x = -0.35; }
    const neck = []; let par = root, at = [0, 3.25, 2.1];
    for (let k = 0; k < 4; k++) { const j = new THREE.Group(); j.position.set(...at); par.add(j); const r0 = 0.55 - k * 0.06;
      mesh(facet(new THREE.CylinderGeometry(r0 * 0.85, r0, 0.8, 7)), bodyM, j, 0, 0.35, 0);
      mesh(facet(new THREE.ConeGeometry(0.14, 0.5, 5)), spikeM, j, 0, 0.4, -r0 * 0.75, false).rotation.x = -0.9;
      neck.push(j); par = j; at = [0, 0.72, 0]; }
    const head = new THREE.Group(); head.position.set(0, 0.75, 0); par.add(head);
    const skull = mesh(facet(new THREE.IcosahedronGeometry(0.62, 1)), bodyM, head, 0, 0.1, 0.15); skull.scale.set(1, 0.85, 1.15);
    mesh(facet(new THREE.BoxGeometry(0.7, 0.42, 1.1)), bodyM, head, 0, 0.02, 0.95);
    const nose = mesh(facet(new THREE.ConeGeometry(0.3, 0.5, 5)), bodyM, head, 0, 0.02, 1.6, false); nose.rotation.x = PI / 2;
    const jaw = new THREE.Group(); jaw.position.set(0, -0.22, 0.3); head.add(jaw);
    mesh(facet(new THREE.BoxGeometry(0.6, 0.2, 1.2)), darkM, jaw, 0, -0.05, 0.55);
    for (let k = 0; k < 4; k++) for (const s of [-1, 1]) mesh(new THREE.ConeGeometry(0.04, 0.16, 4), new THREE.MeshStandardMaterial({ color: '#fff8e8' }), jaw, s * 0.24, 0.12, 0.3 + k * 0.22, false);
    const mouthGlow = mesh(new THREE.BoxGeometry(0.42, 0.04, 0.9), new THREE.MeshBasicMaterial({ color: new THREE.Color('#ffb040').multiplyScalar(2), toneMapped: false }), head, 0, -0.18, 0.85, false);
    for (const s of [-1, 1]) {
      const e = mesh(new THREE.SphereGeometry(0.13, 10, 8), eyeM, head, s * 0.36, 0.25, 0.55, false); e.scale.set(0.8, 0.6, 1);
      const hornA = mesh(facet(new THREE.ConeGeometry(0.13, 1.1, 5)), spikeM, head, s * 0.3, 0.55, -0.25, false); hornA.rotation.set(-1.1, 0, -s * 0.25);
      const hornB = mesh(facet(new THREE.ConeGeometry(0.08, 0.6, 5)), spikeM, head, s * 0.5, 0.35, -0.05, false); hornB.rotation.set(-1.2, 0, -s * 0.7);
    }
    const eyeGlow = [-1, 1].map(s => { const sp = spr(eye, 0.9, head, 0.9); sp.position.set(s * 0.38, 0.25, 0.62); return sp; });
    const tail = []; par = root; at = [0, 2.75, -2.1];
    for (let k = 0; k < 6; k++) { const j = new THREE.Group(); j.position.set(...at); par.add(j); const r0 = 0.5 - k * 0.07;
      const seg = mesh(facet(new THREE.CylinderGeometry(r0 * 0.8, r0, 0.95, 6)), bodyM, j, 0, 0, -0.45); seg.rotation.x = PI / 2;
      if (k % 2 === 0) mesh(facet(new THREE.ConeGeometry(0.12, 0.45, 5)), spikeM, j, 0, r0 * 0.8, -0.4, false).rotation.x = -0.5;
      tail.push(j); par = j; at = [0, 0, -0.9]; }
    { const sp = mesh(facet(new THREE.OctahedronGeometry(0.5, 0)), spikeM, par, 0, 0, -0.5, false); sp.scale.set(1.0, 0.25, 1.4); }
    const legs = [];
    for (const [x, z, front] of [[0.75, 1.3, 1], [-0.75, 1.3, 1], [0.8, -1.2, 0], [-0.8, -1.2, 0]]) {
      const hip = new THREE.Group(); hip.position.set(x, 2.5, z); root.add(hip);
      mesh(facet(new THREE.CylinderGeometry(0.32, 0.42, 1.3, 6)), bodyM, hip, 0, -0.55, 0);
      const knee = new THREE.Group(); knee.position.set(0, -1.2, 0); hip.add(knee);
      mesh(facet(new THREE.CylinderGeometry(0.2, 0.28, 1.1, 6)), darkM, knee, 0, -0.5, 0);
      const foot = mesh(facet(new THREE.BoxGeometry(0.42, 0.22, 0.65)), darkM, knee, 0, -1.08, 0.15);
      for (const c of [-0.13, 0, 0.13]) mesh(facet(new THREE.ConeGeometry(0.05, 0.22, 4)), spikeM, foot, c, -0.02, 0.36, false).rotation.x = PI / 2;
      legs.push({ hip, knee, front, side: Math.sign(x) }); }
    const wings = [];
    for (const s of [1, -1]) {
      const sh = new THREE.Group(); sh.position.set(s * 0.75, 3.35, 0.9); root.add(sh);
      const arm = new THREE.Group(); sh.add(arm);
      const ribs = [[0, 0, 0], [s * 2.2, 0.9, 0.2], [s * 4.6, 0.3, -0.5], [s * 6.2, -0.4, -1.8]];
      for (let k = 0; k < 3; k++) { const a = v3(...ribs[k]), b = v3(...ribs[k + 1]); const L = a.distanceTo(b); const c = mesh(facet(new THREE.CylinderGeometry(0.09, 0.14, L, 5)), spikeM, arm, (a.x + b.x) / 2, (a.y + b.y) / 2, (a.z + b.z) / 2, false);
        c.quaternion.setFromUnitVectors(up, b.clone().sub(a).normalize()); }
      const tips = [[s * 6.2, -0.4, -1.8], [s * 5.2, -0.5, -3.0], [s * 3.6, -0.3, -3.4], [s * 2.0, -0.2, -3.0], [s * 0.6, -0.1, -2.6], [0, 0, -1.8]];
      const pos = [], uv = [], idx = [];
      const ring = [[0, 0, 0], [s * 2.2, 0.9, 0.2], [s * 4.6, 0.3, -0.5], [s * 6.2, -0.4, -1.8], ...tips.slice(1)];
      pos.push(s * 1.6, 0.1, -1.2); uv.push(0.25, 0.5);
      ring.forEach(([x, y, z]) => { pos.push(x, y, z); uv.push(Math.abs(x) / 6.2, 0.5 + z / 7); });
      for (let k = 1; k < ring.length; k++) idx.push(0, k, k + 1);
      const mg = new THREE.BufferGeometry(); mg.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); mg.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); mg.setIndex(idx); mg.computeVertexNormals();
      const mem = mesh(mg, wingM, arm, 0, 0, 0, false); mem.renderOrder = 6;
      for (const tp of tips.slice(1, 5)) { const a = v3(s * 2.2, 0.9, 0.2), b = v3(...tp); const L = a.distanceTo(b); const c = mesh(new THREE.CylinderGeometry(0.025, 0.04, L, 4), veinM, arm, (a.x + b.x) / 2, (a.y + b.y) / 2, (a.z + b.z) / 2, false); c.quaternion.setFromUnitVectors(up, b.clone().sub(a).normalize()); }
      wings.push({ sh, arm, s, mem }); }
    const halo = spr('#b070ff', 9, root, 0.3); halo.position.set(0, 3, 0.5);
    const light = new THREE.PointLight('#c080ff', 0, 30, 1.6); light.position.set(0, 5, 2); root.add(light);
    const seats = [v3(0, 3.55, 0.75), v3(0, 3.5, -0.4), v3(0, 3.45, -1.4)].map(p => { const o = new THREE.Object3D(); o.position.copy(p); root.add(o); return o; });
    const mouth = new THREE.Object3D(); mouth.position.set(0, -0.05, 1.8); head.add(mouth);
    const nostril = new THREE.Object3D(); nostril.position.set(0, 0.15, 1.75); head.add(nostril);
    D.scale.setScalar(scale);
    const d = { name, D, root, neck, head, jaw, tail, legs, wings, halo, light, seats, mouth, nostril, mouthGlow, bodyM, darkM, spikeM, wingM, eyeM, veinM, eyeGlow, base: { body: new THREE.Color(body) }, eye };
    dragons[name] = d; return d;
  }
  const dragon = makeDragon('grand', { body: '#7a3ad0', glowCol: '#3a0a70', wingCol: '#ffc060', eye: '#ffc020', scale: 4.2 });
  function poseDragon(d, p, t) {
    const n = p.neck ?? 0.3, ny = p.neckYaw ?? 0, k = d.neck.length;
    d.neck.forEach((j, i) => { j.rotation.set(0, ny / k, 0); });
    d.neck[0].rotation.x = 1.05 - n * 0.85; d.neck[1].rotation.x = 0.18 - n * 0.12; d.neck[2].rotation.x = 0.02 - n * 0.12; d.neck[3].rotation.x = -0.2 - n * 0.15;
    const S = d.neck.reduce((a, j) => a + j.rotation.x, 0);
    d.head.rotation.set(-S + 0.12 - (p.head ?? 0), 0, p.headRoll ?? 0);
    d.jaw.rotation.x = p.jaw ?? 0; d.mouthGlow.visible = (p.jaw ?? 0) > 0.15;
    if (d.mouthGlow.visible) d.mouthGlow.material.color.set('#ffb040').multiplyScalar(2 + (p.breath ?? 0) * 4);
    const tl = p.tail ?? 0; d.tail.forEach((j, i) => { j.rotation.set(-0.12 + (p.tailUp ?? 0) * 0.1, Math.sin(t * 1.6 - i * 0.6) * 0.12 * (1 + tl) + tl * 0.05, 0); });
    const sp = p.wing ?? 0, amp = p.flap ?? 0, ph = (p.flapT ?? t) * (p.flapRate ?? 5);
    for (const w of d.wings) { const f = Math.sin(ph) * amp; w.sh.rotation.set(0, 0, 0); w.arm.rotation.set(0, 0, 0);
      w.arm.rotation.y = -w.s * (1 - sp) * 1.25; w.arm.rotation.z = w.s * ((1 - sp) * -0.55 + f * 0.9 + sp * 0.15); w.arm.scale.set(0.35 + 0.65 * sp, 1, 0.55 + 0.45 * sp); }
    const wk = p.walk ?? 0, lu = p.legsUp ?? 0, crouch = p.crouch ?? 0;
    d.legs.forEach((L, i) => { const phase = (p.walkT ?? t) * wk + (i % 2 ? PI : 0) + (L.front ? 0 : PI / 2); const s = wk ? Math.sin(phase) : 0;
      L.hip.rotation.set(s * 0.55 - lu * (L.front ? -0.9 : 1.1) - crouch * (L.front ? 0.9 : -0.9), 0, 0); L.knee.rotation.set(Math.max(0, -Math.cos(phase)) * 0.6 * (wk ? 1 : 0) + lu * (L.front ? 1.2 : 1.4) + crouch * (L.front ? 1.6 : -1.6), 0, 0); });
    const bob = p.bob ?? 0;
    d.root.position.set(0, -crouch * 1.0 + bob + Math.sin(t * 1.2) * 0.04, 0);
    d.root.rotation.set((p.pitch ?? 0), 0, (p.roll ?? 0));
    const g = p.glow ?? 1;
    d.bodyM.emissiveIntensity = 0.6 * g; d.darkM.emissiveIntensity = 0.3 * g; d.spikeM.emissiveIntensity = 1.0 * g;
    d.eyeM.color.set(d.eye).multiplyScalar(0.6 + 2 * Math.min(1, p.eyes ?? 1)); d.eyeGlow.forEach(s => { s.material.opacity = 0.9 * (p.eyes ?? 1); });
    d.halo.material.opacity = 0.25 * g; d.light.intensity = (p.lightI ?? 60) * g;
  }
  // smoke from the nose, fire breath (sprite pools in world space)
  const NS = 40, smoke = [], NF = 70, fire = [];
  const smokeT = canvasTex(64, 64, (g) => { const gr = g.createRadialGradient(32, 32, 0, 32, 32, 32); gr.addColorStop(0, 'rgba(255,255,255,0.6)'); gr.addColorStop(1, 'rgba(255,255,255,0)'); g.fillStyle = gr; g.fillRect(0, 0, 64, 64); });
  for (let k = 0; k < NS; k++) { const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: smokeT, color: '#8a8090', transparent: true, depthWrite: false, opacity: 0 })); G.add(s); smoke.push(s); }
  for (let k = 0; k < NF; k++) { const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: glowTex, color: k % 3 ? '#ff8a20' : '#ffd040', transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, opacity: 0 })); G.add(s); fire.push(s); }
  const fireL = new THREE.PointLight('#ff8a30', 0, 80, 1.3); G.add(fireL);
  // wand shards (Grimvale's wand shatters)
  const shards = []; for (let k = 0; k < 16; k++) { const s = mesh(facet(new THREE.TetrahedronGeometry(0.15 + R() * 0.15)), grimM, G, 0, 0, 0, false); s.userData = { v: v3(R() - 0.5, R() * 0.8, R() - 0.5).normalize().multiplyScalar(4 + R() * 6), spin: v3(R(), R(), R()).multiplyScalar(14) }; shards.push(s); }
  const redShards = []; for (let k = 0; k < 10; k++) { const s = mesh(new THREE.OctahedronGeometry(0.1 + R() * 0.08), new THREE.MeshBasicMaterial({ color: new THREE.Color('#ff2030').multiplyScalar(2.5), toneMapped: false }), G, 0, 0, 0, false); s.userData = { v: v3(R() - 0.5, R() * 0.9, R() - 0.5).normalize().multiplyScalar(3 + R() * 5) }; redShards.push(s); }
  // falling debris in the cave (the hole in the roof)
  const debris = []; for (let k = 0; k < 24; k++) { const s = mesh(facet(new THREE.DodecahedronGeometry(0.3 + R() * 0.7, 0)), tm('rock', '#6a6070'), G, 0, 0, 0, false); s.userData = { x: (R() - 0.5) * 10, z: (R() - 0.5) * 10, d: R() * 0.6, spin: R() * 6 }; debris.push(s); }

  // ======================= per-frame update =======================
  const bursts = [], bigBursts = [];
  const tipW = (a) => { const o = a.userData?.tip; return o ? o.getWorldPosition(new THREE.Vector3()).toArray() : null; };
  function update(t, S, { actors }) {
    // flying wand
    flyer.visible = !!S.fly; flyTrail.material.opacity = 0;
    if (S.fly) { if (flyerKind !== S.fly.kind) { flyer.clear(); flyer.add(props[S.fly.kind]()); flyerKind = S.fly.kind; }
      const k = ease.io(clamp01(S.fly.k)); const p = S.fly.from.map((x, i) => lerp(x, S.fly.to[i], k)); p[1] += Math.sin(PI * k) * (S.fly.arc ?? 3);
      flyer.position.set(...p); flyer.rotation.set(t * 9 * (1 - k), t * 4, PI / 2 * (1 - k)); flyTrail.position.set(...p); flyTrail.material.color.set(S.fly.col || '#ffffff'); flyTrail.material.opacity = 0.8 * (1 - k * 0.6); flyTrail.scale.setScalar(4); }
    // the rolling stick
    rollStick.visible = !!S.roll;
    if (S.roll) { rollStick.position.set(...S.roll.p); rollStick.rotation.set(S.roll.spin ?? 0, S.roll.ry ?? 0, PI / 2); rollStick.userData.crack.opacity = S.roll.glow ?? 0; rollStick.userData.glow.material.opacity = (S.roll.glow ?? 0) * 0.8; }
    // frost
    frost.visible = iceSpikes.visible = !!S.frost;
    if (S.frost) { const k = ease.out(clamp01(S.frost.k)); frost.position.set(S.frost.p[0], 0.09, S.frost.p[2]); frost.scale.setScalar(1 + k * 16); frost.material.opacity = Math.min(1, k * 2);
      iceSpikes.position.set(S.frost.p[0], 0, S.frost.p[2]); iceSpikes.children.forEach((s, i) => { const kk = ease.back(clamp01(S.frost.k * 2 - i * 0.05)); s.scale.set(1, Math.max(0.01, kk), 1); s.position.y = s.userData.h * 0.5 * kk; }); }
    // arcs (lightning) — S.arcs = [{ from, to, col, seed, jag }]
    arcs.forEach((A, i) => { A.l.visible = A.l2.visible = false; });
    (S.arcs || []).forEach((a, i) => drawArc(i, a.from, a.to, a.col || '#ff3030', t, a.seed ?? i * 7, a.jag ?? 0.6));
    // bolts — S.bolts = [{ p, size, col }]
    bolts.forEach((B, i) => { const b = S.bolts?.[i]; B.g.visible = !!b; if (!b) { B.L.intensity = 0; return; }
      B.g.position.set(...b.p); const s = b.size ?? 1; const fl = 1 + Math.sin(t * 40 + i) * 0.12; B.core.scale.setScalar(s * 0.5 * fl); B.core.material.color.set('#ffffff').multiplyScalar(2);
      B.s1.material.color.set(b.col || '#ff3030'); B.s1.scale.setScalar(s * 3 * fl); B.s2.material.color.set(b.col || '#ff3030'); B.s2.scale.setScalar(s * 6); B.L.color.set(b.col || '#ff3030'); B.L.intensity = 80 * s; });
    // beams — S.beams = [{ from, to, width, col, k }]
    beams.forEach((B, i) => { const b = S.beams?.[i]; B.g.visible = !!b; if (!b) { B.L.intensity = 0; return; }
      a0.set(...b.from); a1.set(...b.to); const L = a0.distanceTo(a1) * clamp01(b.k ?? 1); B.g.position.copy(a0); B.g.lookAt(a1);
      const w = (b.width ?? 0.5) * (1 + Math.sin(t * 50) * 0.08); B.c1.scale.set(w * 0.4, w * 0.4, L); B.c2.scale.set(w, w, L); B.c1.material.color.set('#ffffff').multiplyScalar(1.4); B.c2.material.color.set(b.col || '#ffcf50').multiplyScalar(1.0);
      B.c2.material.opacity = 0.55 * (b.o ?? 1); B.c1.material.opacity = b.o ?? 1; B.L.position.set(0, 0, L * 0.5); B.L.color.set(b.col || '#ffcf50'); B.L.intensity = 120 * (b.o ?? 1); });
    // booms — S.booms = [{ p, k, size, col }]
    booms.forEach((B, i) => { const b = S.booms?.[i]; B.s.visible = B.ring.visible = !!b && b.k >= 0 && b.k < 1; if (!B.s.visible) { B.L.intensity = 0; return; }
      const k = b.k, s = b.size ?? 6; B.s.position.set(...b.p); B.s.scale.setScalar(s * (0.4 + ease.out(k) * 1.6)); B.s.material.color.set(b.col || '#ffffff'); B.s.material.opacity = (1 - k) * 0.4;
      B.ring.position.set(...b.p); B.ring.scale.setScalar(s * ease.out(k) * 1.6); B.ring.material.color.set(b.col || '#ffffff').multiplyScalar(2); B.ring.material.opacity = (1 - k) * 0.8; if (b.face) B.ring.lookAt(...b.face); else B.ring.rotation.set(-PI / 2, 0, 0);
      B.L.position.set(...b.p); B.L.color.set(b.col || '#ffffff'); B.L.intensity = 400 * (1 - k) * (s / 6); });
    // flying books — S.books = { c (centre), k (0 on shelf..1 swarming), target, attack }
    books.forEach((B, i) => { B.visible = !!S.books; if (!S.books) return; const d = B.userData, b = S.books; const a = t * (1.6 + (i % 4) * 0.2) + i * 0.9, rr = 3.5 + (i % 3) * 1.5;
      const ph = i / books.length; const att = b.attack ? Math.max(0, Math.sin(t * 3 + i * 1.3)) : 0;
      B.position.set(b.c[0] + Math.cos(a) * rr * (1 - att * 0.6), b.c[1] + Math.sin(t * 2.3 + i) * 1.5 + (i % 3 - 1) * 1.6, b.c[2] + Math.sin(a) * rr * (1 - att * 0.6));
      B.lookAt(b.target ? v3(...b.target) : v3(...b.c)); const flap = 0.5 + 0.5 * Math.sin(t * 16 + i * 2); d.cl.rotation.y = -0.2 - flap * 1.0; d.cr.rotation.y = 0.2 + flap * 1.0; });
    // the glowing book
    const gb = S.gbook ?? 0; gbook.visible = S.set === 'lib' || S.set === 'cave' ? S.set === 'lib' : false;
    gbL.rotation.z = lerp(1.45, 0.06, ease.io(clamp01(S.gbookOpen ?? 1))); gbR.rotation.z = -lerp(1.45, 0.06, ease.io(clamp01(S.gbookOpen ?? 1)));
    pageMat.emissiveIntensity = 0.12 + gb * 0.22; gbGlow.material.opacity = 0.3 * gb; gbLight.intensity = 20 * gb; gbook.position.y = 4.25 - (S.floorDrop ? ease.in(clamp01(S.floorDrop)) * 60 : 0);
    // floor pieces
    floorPieces.forEach(o => { o.visible = S.set === 'lib'; const d = o.userData; const k = Math.max(0, (S.floorDrop ?? 0) - d.d); o.position.set(LIB.x, -0.8 - k * k * 40, 0); o.rotation.set(d.spin.x * k, d.spin.y * k, d.spin.z * k); });
    // dragon
    dragon.D.visible = !!S.dragon;
    if (S.dragon) { const dd = S.dragon; dragon.D.position.set(...dd.p); dragon.D.rotation.set(dd.rx ?? 0, dd.ry ?? 0, dd.rz ?? 0); dragon.D.scale.setScalar(dd.scale ?? 4.2); poseDragon(dragon, dd, t); }
    dragon.D.updateMatrixWorld(true);
    // smoke from the nose (S.smoke 0..1), fire breath (S.breath 0..1 + target dir)
    const nos = dragon.nostril.getWorldPosition(new THREE.Vector3()), mouthW = dragon.mouth.getWorldPosition(new THREE.Vector3());
    const hq = dragon.head.getWorldQuaternion(new THREE.Quaternion()), fwd = v3(0, 0, 1).applyQuaternion(hq);
    smoke.forEach((s, i) => { const on = (S.smoke ?? 0) > 0 && !!S.dragon; s.visible = on; if (!on) return; const u = ((t * 0.5 + i / NS) % 1); const side = i % 2 ? 1 : -1;
      s.position.copy(nos).addScaledVector(fwd, u * 6).add(v3(side * 0.8 * (1 + u * 3), u * 10, 0)); s.scale.setScalar(2 + u * 10); s.material.opacity = S.smoke * 0.5 * Math.sin(PI * u); });
    const br = S.dragon ? (S.breath ?? 0) : 0; fireL.intensity = br * 500; fireL.position.copy(mouthW).addScaledVector(fwd, 10);
    fire.forEach((s, i) => { s.visible = br > 0; if (!br) return; const u = ((t * 1.8 + i / NF) % 1); const r = rnd(i * 31); const spread = u * 5;
      s.position.copy(mouthW).addScaledVector(fwd, u * 38 * br).add(v3((r() - 0.5) * spread, (r() - 0.5) * spread + u * 2, (r() - 0.5) * spread)); s.scale.setScalar(2 + u * 6); s.material.opacity = br * (1 - u) * 0.3; });
    // shards
    shards.forEach((s, i) => { const sh = S.shatter; s.visible = !!sh && sh.k < 1.2; if (!s.visible) return; const k = sh.k; s.position.set(sh.p[0] + s.userData.v.x * k, sh.p[1] + s.userData.v.y * k - 9 * k * k, sh.p[2] + s.userData.v.z * k); s.rotation.set(s.userData.spin.x * k, s.userData.spin.y * k, s.userData.spin.z * k); });
    redShards.forEach(s => { const sh = S.shatter; s.visible = !!sh && sh.k < 1.0; if (!s.visible) return; const k = sh.k; s.position.set(sh.p[0] + s.userData.v.x * k, sh.p[1] + s.userData.v.y * k - 6 * k * k, sh.p[2] + s.userData.v.z * k); });
    debris.forEach(s => { const db = S.debris; s.visible = db !== undefined && db - s.userData.d > 0 && db - s.userData.d < 1.5; if (!s.visible) return; const k = db - s.userData.d; s.position.set(CAVE.x + s.userData.x, 64 - k * k * 30, CAVE.z + s.userData.z); s.rotation.set(k * s.userData.spin, k * 2, 0); });
    // bursts
    drawBursts(S.bursts || [], pP, pC, NP); pG.attributes.position.needsUpdate = pG.attributes.color.needsUpdate = true;
    drawBursts(S.bigBursts || [], pbP, pbC, NPB); pBig.geometry.attributes.position.needsUpdate = pBig.geometry.attributes.color.needsUpdate = true;
  }

  return { update, props, dragon, poseDragon, tipW, books, gbook, rollStick };
}
