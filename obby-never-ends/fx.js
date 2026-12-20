// Effects for "The Obby That Never Ends": confetti, sparkle puffs, lightning, glass shards, lava bubbles and spits,
// fireworks of freed players (mini players + glowing parachutes), the Keeper's monster parts (back flags, claws, split
// hat halves), props (cane, master flag, parachute, paper flag). Everything is computed from t (deterministic).
import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { rnd, lerp, clamp01, ramp, ease, bump, v3, LAVA, GLASS, CP1, CP2, CP3, START, TOWER, spiralAt, STEP0 } from './util.js';

const PI = Math.PI;

export function buildFx({ scene, world, tm, std, glowTex, softTex, BT }) {
  const G = new THREE.Group(); scene.add(G);
  const R = rnd(31);
  const dummy = new THREE.Object3D();
  const RB = world.RAINBOW;

  // ---------------- confetti ----------------
  const CONF_N = 260;
  const BURSTS = [];                                       // { t0, p: [x,y,z], n, k (pool index) }
  const confG = new THREE.PlaneGeometry(0.28, 0.5);
  const confM = new THREE.MeshStandardMaterial({ side: THREE.DoubleSide, roughness: 0.5, metalness: 0.5, emissive: '#ffffff', emissiveIntensity: 0.25 });
  const conf = new THREE.InstancedMesh(confG, confM, CONF_N * 4); conf.castShadow = false; conf.frustumCulled = false; G.add(conf);
  const confS = Array.from({ length: CONF_N * 4 }, (_, i) => { const r = rnd(500 + i); return { vx: (r() - 0.5) * 14, vy: 6 + r() * 12, vz: (r() - 0.5) * 14, sp: r() * 10, ph: r() * 6, gold: r() < 0.55 }; });
  confS.forEach((s, i) => conf.setColorAt(i, new THREE.Color(s.gold ? '#ffcc33' : RB[i % 8])));
  function confetti(t0, p, slot) { BURSTS[slot] = { t0, p }; }

  // ---------------- sparkle points (pop puffs, impact sparks) ----------------
  const SPK_N = 3000; const spkP = new Float32Array(SPK_N * 3), spkC = new Float32Array(SPK_N * 3);
  const spkG = new THREE.BufferGeometry(); spkG.setAttribute('position', new THREE.BufferAttribute(spkP, 3)); spkG.setAttribute('color', new THREE.BufferAttribute(spkC, 3));
  const spk = new THREE.Points(spkG, new THREE.PointsMaterial({ size: 0.9, map: glowTex, vertexColors: true, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending })); spk.frustumCulled = false; G.add(spk);
  const PUFFS = [];                                        // { t0, p, n, col, speed, life, grav }
  const puff = (t0, p, n, col, speed = 6, life = 1.2, grav = 2) => PUFFS.push({ t0, p, n, col: new THREE.Color(col), speed, life, grav, seed: PUFFS.length * 97 });
  const STREAMS = [];                                      // colour sucked from A into B: { t0, t1, a, b, n }
  const stream = (t0, t1, a, b, n = 120, cols = RB) => STREAMS.push({ t0, t1, a: v3(...a), b: v3(...b), n, cols: cols.map(c => new THREE.Color(c)), seed: 4000 + STREAMS.length * 31 });

  // ---------------- lightning ----------------
  const BOLTS = [];
  const boltM = new THREE.MeshBasicMaterial({ color: new THREE.Color(3, 3.4, 5), transparent: true, opacity: 1, blending: THREE.AdditiveBlending, depthWrite: false });
  const boltGlowM = new THREE.MeshBasicMaterial({ color: '#6a8aff', transparent: true, opacity: 0.4, blending: THREE.AdditiveBlending, depthWrite: false });
  function bolt(t0, from, to, seed = 1) { const r = rnd(seed); const pts = []; const n = 14;
    for (let i = 0; i <= n; i++) { const k = i / n; pts.push(v3(lerp(from[0], to[0], k) + (i && i < n ? (r() - 0.5) * 6 : 0), lerp(from[1], to[1], k), lerp(from[2], to[2], k) + (i && i < n ? (r() - 0.5) * 6 : 0))); }
    const g = new THREE.Group(); const c = new THREE.CatmullRomCurve3(pts, false, 'catmullrom', 0.1);
    g.add(new THREE.Mesh(new THREE.TubeGeometry(c, 60, 0.18, 5), boltM)); g.add(new THREE.Mesh(new THREE.TubeGeometry(c, 60, 0.9, 6), boltGlowM));
    for (let b = 0; b < 3; b++) { const i0 = 3 + Math.floor(r() * 8), p0 = pts[i0]; const bp = [p0]; let q = p0.clone(); for (let s = 0; s < 4; s++) { q = q.clone().add(v3((r() - 0.5) * 7, -4 - r() * 3, (r() - 0.5) * 7)); bp.push(q); }
      g.add(new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(bp), 16, 0.09, 4), boltM)); }
    g.visible = false; G.add(g); BOLTS.push({ t0, g, to }); return g; }

  // ---------------- glass shards ----------------
  const SH_N = 26; const shG = new THREE.TetrahedronGeometry(0.45, 0); shG.scale(1, 0.3, 1.4);
  const sh = new THREE.InstancedMesh(shG, new THREE.MeshStandardMaterial({ color: '#c8f4ff', transparent: true, opacity: 0.6, roughness: 0.05, emissive: '#5ac8ff', emissiveIntensity: 0.6 }), SH_N * GLASS.length);
  sh.frustumCulled = false; G.add(sh);
  const shS = Array.from({ length: SH_N * GLASS.length }, (_, i) => { const r = rnd(900 + i); return { x: (r() - 0.5) * 4.4, z: (r() - 0.5) * 4.4, vx: (r() - 0.5) * 6, vy: 1 + r() * 5, vz: (r() - 0.5) * 6, s: r() * 6 }; });

  // ---------------- lava bubbles + spits ----------------
  const BUB_N = 60; const bub = new THREE.InstancedMesh(new THREE.SphereGeometry(1, 12, 8), new THREE.MeshBasicMaterial({ color: new THREE.Color(3.5, 1.2, 0.1) }), BUB_N); G.add(bub); bub.frustumCulled = false;
  const bubS = Array.from({ length: BUB_N }, (_, i) => { const r = rnd(1300 + i); const a = r() * 2 * PI, d = Math.sqrt(r()) * (LAVA.r - 6); return { x: LAVA.c[0] + Math.cos(a) * d, z: LAVA.c[1] + Math.sin(a) * d, per: 1.4 + r() * 2.2, ph: r() * 5, s: 0.6 + r() * 1.6 }; });
  const SPIT_N = 90; const spitP = new Float32Array(SPIT_N * 3); const spitG = new THREE.BufferGeometry(); spitG.setAttribute('position', new THREE.BufferAttribute(spitP, 3));
  const spits = new THREE.Points(spitG, new THREE.PointsMaterial({ size: 1.6, map: glowTex, color: new THREE.Color(1, 0.45, 0.1), transparent: true, depthWrite: false, blending: THREE.AdditiveBlending })); spits.frustumCulled = false; G.add(spits);
  const spitS = Array.from({ length: SPIT_N }, (_, i) => { const r = rnd(1700 + i); const gi = Math.floor(r() * GLASS.length), gp = GLASS[gi]; return { x: gp.x + (r() - 0.5) * 16, z: gp.z + (r() - 0.5) * 10, per: 1.2 + r() * 1.6, ph: r() * 4, vy: 10 + r() * 12, vx: (r() - 0.5) * 3 }; });

  // ---------------- fireworks: freed players shoot out of every cage, burst, then float down on glowing parachutes ----------------
  const sources = world.FLAGS.map(F => { F.g.updateMatrixWorld(true); const p = new THREE.Vector3(); F.cloth.getWorldPosition(p); return p; });
  const RK_N = 160;
  const ROCKETS = Array.from({ length: RK_N }, (_, i) => { const r = rnd(2100 + i); const s = sources[i % sources.length].clone();
    const a = r() * 2 * PI, out = 10 + r() * 30; return { s, d: v3(Math.cos(a) * out, 25 + r() * 35, Math.sin(a) * out), dl: r() * 1.6, up: 1.1 + r() * 0.6, col: new THREE.Color(RB[i % 8]), drift: v3((r() - 0.5) * 4, 0, (r() - 0.5) * 4), fall: 2.2 + r() * 1.6, sw: r() * 6 }; });
  // mini player: torso, head, legs, arms
  const miniG = mergeGeometries([new THREE.BoxGeometry(1, 1, 0.5).translate(0, 1.5, 0), new THREE.BoxGeometry(0.9, 0.9, 0.9).translate(0, 2.45, 0),
    new THREE.BoxGeometry(0.45, 1, 0.5).translate(0.25, 0.5, 0), new THREE.BoxGeometry(0.45, 1, 0.5).translate(-0.25, 0.5, 0),
    new THREE.BoxGeometry(0.4, 1, 0.45).translate(0.72, 1.9, 0).rotateZ(0), new THREE.BoxGeometry(0.4, 1, 0.45).translate(-0.72, 1.9, 0)]);
  const minis = new THREE.InstancedMesh(miniG, new THREE.MeshStandardMaterial({ roughness: 0.6, emissive: '#ffffff', emissiveIntensity: 0.15 }), RK_N); minis.frustumCulled = false; G.add(minis);
  ROCKETS.forEach((rk, i) => minis.setColorAt(i, rk.col));
  const chuteG = new THREE.SphereGeometry(2.6, 16, 6, 0, 2 * PI, 0, PI / 2.4); chuteG.scale(1, 0.55, 1);
  const chuteM = new THREE.MeshStandardMaterial({ side: THREE.DoubleSide, emissive: '#ffffff', emissiveIntensity: 0.9, roughness: 0.6 });
  const chutes = new THREE.InstancedMesh(chuteG, chuteM, RK_N); chutes.frustumCulled = false; G.add(chutes);
  ROCKETS.forEach((rk, i) => chutes.setColorAt(i, new THREE.Color(RB[(i + 3) % 8])));
  const trailN = 10; const FW_N = RK_N * (trailN + 30);
  const fwP = new Float32Array(FW_N * 3), fwC = new Float32Array(FW_N * 3);
  const fwG = new THREE.BufferGeometry(); fwG.setAttribute('position', new THREE.BufferAttribute(fwP, 3)); fwG.setAttribute('color', new THREE.BufferAttribute(fwC, 3));
  const fw = new THREE.Points(fwG, new THREE.PointsMaterial({ size: 1.4, map: glowTex, vertexColors: true, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending })); fw.frustumCulled = false; G.add(fw);
  const rkPos = (rk, u) => { const k = ease.out(clamp01(u)); return v3(rk.s.x + rk.d.x * k, rk.s.y + rk.d.y * k, rk.s.z + rk.d.z * k); };

  // ---------------- parachute prop (for actors) ----------------
  function parachute(color = '#4ad8ff', color2 = '#ffffff') { const g = new THREE.Group();
    const cv = document.createElement('canvas'); cv.width = 256; cv.height = 64; const c = cv.getContext('2d'); for (let i = 0; i < 8; i++) { c.fillStyle = i % 2 ? color : color2; c.fillRect(i * 32, 0, 32, 64); }
    const tx = new THREE.CanvasTexture(cv); tx.colorSpace = THREE.SRGBColorSpace;
    const cg = new THREE.SphereGeometry(4.2, 24, 8, 0, 2 * PI, 0, PI / 2.3); cg.scale(1, 0.6, 1);
    const can = new THREE.Mesh(cg, new THREE.MeshStandardMaterial({ map: tx, emissiveMap: tx, emissive: '#ffffff', emissiveIntensity: 0.7, side: THREE.DoubleSide, roughness: 0.7 })); can.position.y = 6.5; g.add(can);
    const lm = new THREE.LineBasicMaterial({ color: '#f0f0f0' }); const lp = [];
    for (let i = 0; i < 8; i++) { const a = i / 8 * 2 * PI; lp.push(0, 1.8, 0, Math.cos(a) * 3.8, 6.9, Math.sin(a) * 3.8); }
    const lg = new THREE.BufferGeometry(); lg.setAttribute('position', new THREE.Float32BufferAttribute(lp, 3)); g.add(new THREE.LineSegments(lg, lm));
    const gl = new THREE.Sprite(new THREE.SpriteMaterial({ map: glowTex, color, transparent: true, opacity: 0.35, depthWrite: false, blending: THREE.AdditiveBlending })); gl.position.y = 7.5; gl.scale.setScalar(14); g.add(gl);
    return g; }

  // ---------------- the Keeper's parts ----------------
  const caneProp = () => { const g = new THREE.Group(); const m = new THREE.MeshStandardMaterial({ color: '#141418', roughness: 0.25, metalness: 0.4 });
    const s = new THREE.Mesh(new THREE.CylinderGeometry(0.09, 0.09, 4.2, 8), m); s.position.y = -1.5; g.add(s);
    const top = new THREE.Mesh(new THREE.SphereGeometry(0.26, 14, 10), world.goldM); top.position.y = 0.65; g.add(top);
    const tip = new THREE.Mesh(new THREE.SphereGeometry(0.16, 10, 8), new THREE.MeshStandardMaterial({ color: '#55ff88', emissive: '#55ff88', emissiveIntensity: 3 })); tip.position.y = -3.6; g.add(tip); return g; };
  const flagsBack = () => { const g = new THREE.Group(); const r = rnd(77); const pole = new THREE.MeshStandardMaterial({ color: '#d0d0d8', metalness: 1, roughness: 0.3 });
    const cloths = [new THREE.MeshStandardMaterial({ map: world.flagTex, emissiveMap: world.flagTex, emissive: '#40ff80', emissiveIntensity: 1.2, side: THREE.DoubleSide })];
    for (let k = 0; k < 70; k++) { const f = new THREE.Group(); const L = 0.9 + r() * 1.6; const p = new THREE.Mesh(new THREE.CylinderGeometry(0.03, 0.03, L, 4), pole); p.position.y = L / 2; f.add(p);
      const c = new THREE.Mesh(new THREE.PlaneGeometry(0.6, 0.38).translate(0.3, 0, 0), cloths[0]); c.position.y = L - 0.2; f.add(c); f.userData.c = c; f.userData.ph = r() * 6;
      f.position.set((r() - 0.5) * 1.8, 0.3 + r() * 1.7, -0.5); f.rotation.set(-0.5 - r() * 1.0, (r() - 0.5) * 0.8, (r() - 0.5) * 1.6); g.add(f); }
    return g; };
  const claws = () => { const g = new THREE.Group(); const m = new THREE.MeshStandardMaterial({ color: '#e8e8ec', roughness: 0.4 }); const dark = new THREE.MeshStandardMaterial({ color: '#2a1a2a', roughness: 0.4 });
    for (let f = 0; f < 4; f++) { let par = g; const x = (f - 1.5) * 0.22; for (let s = 0; s < 3; s++) { const seg = new THREE.Group(); seg.position.set(s ? 0 : x, s ? -0.85 : -0.1, 0); seg.rotation.x = s ? -0.45 : -0.15; seg.rotation.z = (f - 1.5) * 0.12;
        const b = new THREE.Mesh(new THREE.CylinderGeometry(0.07, 0.09, 0.9, 6), s === 2 ? dark : m); b.position.y = -0.45; seg.add(b); par.add(seg); par = seg; } }
    return g; };
  const hatHalf = (side) => { const g = new THREE.Group(); const cv = document.createElement('canvas'); cv.width = 128; cv.height = 64; const c = cv.getContext('2d'); for (let y = 0; y < 4; y++) for (let x = 0; x < 8; x++) { c.fillStyle = (x + y) % 2 ? '#141418' : '#f4f4f4'; c.fillRect(x * 16, y * 16, 16, 16); }
    const tx = new THREE.CanvasTexture(cv); tx.colorSpace = THREE.SRGBColorSpace;
    const cyl = new THREE.Mesh(new THREE.CylinderGeometry(0.66, 0.66, 1.5, 20, 1, false, side > 0 ? 0 : PI, PI), new THREE.MeshStandardMaterial({ map: tx, side: THREE.DoubleSide, roughness: 0.4 })); cyl.position.y = 0.75; g.add(cyl);
    const brim = new THREE.Mesh(new THREE.CylinderGeometry(1.0, 1.0, 0.1, 20, 1, false, side > 0 ? 0 : PI, PI), new THREE.MeshStandardMaterial({ color: '#141418' })); g.add(brim); return g; };
  const masterFlagProp = () => { const g = new THREE.Group(); const pole = new THREE.Mesh(new THREE.CylinderGeometry(0.22, 0.26, 11, 10), world.goldM); pole.position.y = 1.5; g.add(pole);
    const cg = new THREE.PlaneGeometry(5.5, 3.3, 12, 6); cg.translate(2.75, 0, 0); const cl = new THREE.Mesh(cg, world.mfM); cl.position.set(0.2, 5.2, 0); cl.userData.base = cg.attributes.position.array.slice(); g.add(cl); g.userData.cloth = cl;
    const gl = new THREE.Sprite(new THREE.SpriteMaterial({ map: glowTex, color: '#ffd060', transparent: true, opacity: 0.7, depthWrite: false, blending: THREE.AdditiveBlending })); gl.position.set(2, 5, 0); gl.scale.setScalar(14); g.add(gl); return g; };
  const paperFlag = () => { const g = new THREE.Group(); const st = new THREE.Mesh(new THREE.CylinderGeometry(0.03, 0.03, 1.2, 5), new THREE.MeshStandardMaterial({ color: '#c8a070' })); st.position.y = 0.6; g.add(st);
    const pc = new THREE.Mesh(new THREE.PlaneGeometry(0.8, 0.5).translate(0.4, 0, 0), new THREE.MeshStandardMaterial({ map: world.flagTex, side: THREE.DoubleSide, roughness: 0.9 })); pc.position.y = 1.0; g.add(pc); return g; };
  const paper = paperFlag(); G.add(paper); paper.visible = false;

  // ---------------- update ----------------
  const tmpC = new THREE.Color();
  function update(t, info) {
    // confetti
    for (let b = 0; b < 4; b++) { const B = BURSTS[b];
      for (let j = 0; j < CONF_N; j++) { const i = b * CONF_N + j, s = confS[i];
        const u = B ? t - B.t0 : -1;
        if (!B || u < 0 || u > 5) { dummy.scale.setScalar(0); dummy.updateMatrix(); conf.setMatrixAt(i, dummy.matrix); continue; }
        const dr = Math.min(u, 0.8) + Math.max(0, u - 0.8) * 0.25;           // fast burst, then slow drifting fall
        dummy.position.set(B.p[0] + s.vx * dr + Math.sin(t * 3 + s.ph) * 0.6 * Math.min(1, u), B.p[1] + s.vy * dr - 3.2 * Math.max(0, u - 0.4) ** 1.3, B.p[2] + s.vz * dr);
        dummy.rotation.set(t * s.sp, t * s.sp * 0.7 + s.ph, s.ph); dummy.scale.setScalar(u > 4.2 ? (5 - u) / 0.8 : 1); dummy.updateMatrix(); conf.setMatrixAt(i, dummy.matrix); } }
    conf.instanceMatrix.needsUpdate = true;
    // sparkle puffs
    let n = 0;
    for (const P of PUFFS) { const u = t - P.t0; if (u < 0 || u > P.life) continue; const r = rnd(P.seed); const fade = 1 - u / P.life;
      for (let k = 0; k < P.n && n < SPK_N; k++, n++) { const dx = r() - 0.5, dy = r() - 0.5, dz = r() - 0.5, l = Math.hypot(dx, dy, dz) + 1e-3, sp = P.speed * (0.4 + r() * 0.6), e = 1 - Math.exp(-u * 4);
        spkP.set([P.p[0] + dx / l * sp * e, P.p[1] + dy / l * sp * e - P.grav * u * u, P.p[2] + dz / l * sp * e], n * 3);
        tmpC.copy(P.col).multiplyScalar(fade * (0.6 + 0.4 * Math.sin(t * 30 + k))); spkC.set([tmpC.r, tmpC.g, tmpC.b], n * 3); } }
    for (const S of STREAMS) { if (t < S.t0 || t > S.t1 + 1) continue; const r = rnd(S.seed); const fade = 1 - ramp(t, S.t1, S.t1 + 1);
      for (let k = 0; k < S.n && n < SPK_N; k++, n++) { const ph = r(), sp = 0.5 + r() * 0.5, u = ((t - S.t0) * sp + ph) % 1, ox = (r() - 0.5) * 1.6, oy = (r() - 0.5) * 1.6, oz = (r() - 0.5) * 1.6;
        const w = Math.sin(PI * u); spkP.set([lerp(S.a.x, S.b.x, u) + ox * w, lerp(S.a.y, S.b.y, u) + oy * w + Math.sin(u * 9 + ph * 6) * 0.3, lerp(S.a.z, S.b.z, u) + oz * w], n * 3);
        tmpC.copy(S.cols[k % S.cols.length]).multiplyScalar(1.4 * fade * Math.min(1, (t - S.t0) * 2)); spkC.set([tmpC.r, tmpC.g, tmpC.b], n * 3); } }
    for (let k = n; k < SPK_N; k++) spkP[k * 3 + 1] = -9999;
    spkG.attributes.position.needsUpdate = true; spkG.attributes.color.needsUpdate = true; spkG.setDrawRange(0, Math.max(1, n));
    // lightning
    for (const B of BOLTS) { const u = t - B.t0; B.g.visible = u >= 0 && u < 0.35 && (u < 0.08 || (u > 0.13 && u < 0.2) || u > 0.26); }
    // glass shards
    world.GL.forEach((P, gi) => { const u = t - P.tBreak;
      for (let j = 0; j < SH_N; j++) { const i = gi * SH_N + j, s = shS[i];
        if (u < 0 || u > 3.5) { dummy.scale.setScalar(0); } else { dummy.position.set(P.p.x + s.x + s.vx * u, P.p.y + s.vy * u - 9 * u * u, P.p.z + s.z + s.vz * u); dummy.rotation.set(u * s.s * 2, u * s.s, 0); dummy.scale.setScalar(1); }
        dummy.updateMatrix(); sh.setMatrixAt(i, dummy.matrix); }
      const cr = ramp(t, P.tCrack, P.tCrack + 0.15); P.cm.opacity = cr; P.g.visible = u < 0; P.slab.material = world.GL[0].slab.material; });
    sh.instanceMatrix.needsUpdate = true;
    // lava bubbles + spits (only near the basin)
    const nearLava = info.lava;
    bub.visible = spits.visible = nearLava;
    if (nearLava) { bubS.forEach((b, i) => { const u = ((t + b.ph) % b.per) / b.per; const s = u < 0.85 ? ease.out(u / 0.85) * b.s : 0; dummy.position.set(b.x, LAVA.y + 0.6 + s * 0.3, b.z); dummy.scale.set(s, s * 0.6, s); dummy.rotation.set(0, 0, 0); dummy.updateMatrix(); bub.setMatrixAt(i, dummy.matrix); });
      bub.instanceMatrix.needsUpdate = true;
      spitS.forEach((s, i) => { const u = (t + s.ph) % s.per; spitP.set([s.x + s.vx * u, LAVA.y + 1 + s.vy * u - 9.8 * u * u, s.z], i * 3); }); spitG.attributes.position.needsUpdate = true; }
    // fireworks of freed players
    const tb = info.burst ?? 1e9; fw.visible = minis.visible = chutes.visible = t > tb - 0.1;
    if (fw.visible) { let m = 0;
      ROCKETS.forEach((rk, i) => { const u = t - tb - rk.dl;
        if (u < 0) { dummy.scale.setScalar(0); dummy.updateMatrix(); minis.setMatrixAt(i, dummy.matrix); chutes.setMatrixAt(i, dummy.matrix); for (let k = 0; k < trailN + 30; k++, m++) fwP[m * 3 + 1] = -9999; return; }
        const k = u / rk.up; const apex = rkPos(rk, 1);
        let p; if (k < 1) p = rkPos(rk, k); else { const f = u - rk.up; p = apex.clone().add(rk.drift.clone().multiplyScalar(f)); p.y -= rk.fall * f; p.x += Math.sin(f * 0.8 + rk.sw) * 1.5; }
        dummy.position.copy(p); dummy.rotation.set(k < 1 ? 0 : Math.sin(u * 2 + rk.sw) * 0.15, u * (k < 1 ? 8 : 0.4), 0); dummy.scale.setScalar(1); dummy.updateMatrix(); minis.setMatrixAt(i, dummy.matrix);
        const co = clamp01((u - rk.up - 0.2) / 0.6); dummy.position.y += 3.2; dummy.scale.set(co, co, co); dummy.updateMatrix(); chutes.setMatrixAt(i, dummy.matrix);
        for (let q = 0; q < trailN; q++, m++) { const kk = k - q * 0.04; if (kk < 0 || k > 1.3) { fwP[m * 3 + 1] = -9999; continue; } const tp = rkPos(rk, Math.min(1, kk)); fwP.set([tp.x, tp.y, tp.z], m * 3); tmpC.copy(rk.col).multiplyScalar((1 - q / trailN) * 1.6 * (k < 1 ? 1 : 1 - (k - 1) / 0.3)); fwC.set([tmpC.r, tmpC.g, tmpC.b], m * 3); }
        const bu = u - rk.up; const r = rnd(3000 + i);
        for (let q = 0; q < 30; q++, m++) { if (bu < 0 || bu > 1.6) { fwP[m * 3 + 1] = -9999; continue; } const a = r() * 2 * PI, b2 = Math.acos(2 * r() - 1), sp = 7 + r() * 5, e = 1 - Math.exp(-bu * 3.5);
          fwP.set([apex.x + Math.sin(b2) * Math.cos(a) * sp * e, apex.y + Math.cos(b2) * sp * e - 2.5 * bu * bu, apex.z + Math.sin(b2) * Math.sin(a) * sp * e], m * 3);
          tmpC.copy(rk.col).lerp(new THREE.Color('#ffffff'), 0.3).multiplyScalar(2.2 * (1 - bu / 1.6) * (0.7 + 0.3 * Math.sin(t * 40 + q))); fwC.set([tmpC.r, tmpC.g, tmpC.b], m * 3); } });
      minis.instanceMatrix.needsUpdate = true; chutes.instanceMatrix.needsUpdate = true; fwG.attributes.position.needsUpdate = true; fwG.attributes.color.needsUpdate = true; }
    // the paper flag blowing away
    paper.visible = !!info.paper;
    if (info.paper) { const { from, t0 } = info.paper, u = Math.max(0, t - t0); paper.position.set(from[0] + u * 4 + Math.sin(u * 3) * 1.2, from[1] + u * 2.2 + Math.sin(u * 4) * 0.6, from[2] - u * 1.5); paper.rotation.set(Math.sin(u * 5) * 0.8, u * 3, Math.cos(u * 4) * 0.7); paper.scale.setScalar(1.6); }
  }

  return { update, confetti, puff, stream, bolt, parachute, caneProp, flagsBack, claws, hatHalf, masterFlagProp, paperFlag, paper, sources, ROCKETS };
}
