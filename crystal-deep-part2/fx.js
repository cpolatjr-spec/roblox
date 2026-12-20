// Props and effects for "Crystal Deep, part 2": the warm crystal (egg) with its gold crack and crystal claw, the hero's
// bag and the jacket wrapped round it, the old rowboat with oars and a bow lantern, the thrown lantern, the giant
// anglerfish with its glowing lure, Nib's rock and the pink spore cloud, and deterministic particle pools.
import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { rnd, noise3, lerp, clamp01, ramp, ease, v3, LAKE, CLEAR, BIGM, BUMP, groundY } from './util.js';

const PI = Math.PI, up = new THREE.Vector3(0, 1, 0);

export function buildFx({ scene, world, tm, std, glowTex, softTex, BT }) {
  const G = new THREE.Group(); scene.add(G);
  const mesh = (g, m, parent = G, x = 0, y = 0, z = 0, cast = true) => { const o = new THREE.Mesh(g, m); o.position.set(x, y, z); o.castShadow = cast; o.receiveShadow = true; parent.add(o); return o; };
  const onEgg = v => v.multiplyScalar(1.02 / Math.hypot(v.x, v.y / 1.32, v.z));
  const streakTex = (() => { const c = document.createElement('canvas'); c.width = 32; c.height = 256; const g = c.getContext('2d'); const gr = g.createLinearGradient(0, 0, 0, 256);
    gr.addColorStop(0, 'rgba(255,255,255,0)'); gr.addColorStop(0.5, 'rgba(255,255,255,1)'); gr.addColorStop(1, 'rgba(255,255,255,0)'); g.fillStyle = gr; g.fillRect(0, 0, 32, 256);
    const g2 = g.createLinearGradient(0, 0, 32, 0); g2.addColorStop(0, 'rgba(0,0,0,1)'); g2.addColorStop(0.5, 'rgba(0,0,0,0)'); g2.addColorStop(1, 'rgba(0,0,0,1)'); g.globalCompositeOperation = 'destination-out'; g.fillStyle = g2; g.fillRect(0, 0, 32, 256);
    const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t; })();
  // ======================= the warm crystal (the egg) =======================
  const egg = new THREE.Group(); G.add(egg);
  const eggU = { time: { value: 0 }, beat: { value: 0 }, glow: { value: 1 } };
  const eggShellM = new THREE.MeshPhysicalMaterial({ color: '#9a50e8', emissive: '#7a2ad0', emissiveIntensity: 0.6, roughness: 0.08, metalness: 0.05, transmission: 0, transparent: true, opacity: 0.62, flatShading: true, side: THREE.DoubleSide, depthWrite: false });
  { const g = new THREE.IcosahedronGeometry(1, 1), p = g.attributes.position; for (let i = 0; i < p.count; i++) { p.setY(i, p.getY(i) * 1.32); } g.computeVertexNormals();
    const sh = mesh(g, eggShellM, egg, 0, 0, 0, false); sh.renderOrder = 5;
    const core = new THREE.Mesh(new THREE.SphereGeometry(0.78, 32, 24), new THREE.ShaderMaterial({ uniforms: eggU, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
      vertexShader: 'varying vec3 vP; varying vec3 vN; varying vec3 vV; void main(){ vP = position; vN = normalize(normalMatrix * normal); vec4 mv = modelViewMatrix * vec4(position,1.); vV = normalize(-mv.xyz); gl_Position = projectionMatrix * mv; }',
      fragmentShader: `uniform float time, beat, glow; varying vec3 vP; varying vec3 vN; varying vec3 vV;
        float h(vec3 p){ return fract(sin(dot(p, vec3(127.1,311.7,74.7)))*43758.5453); }
        float n(vec3 p){ vec3 i=floor(p), f=fract(p); f=f*f*(3.-2.*f); return mix(mix(mix(h(i),h(i+vec3(1,0,0)),f.x), mix(h(i+vec3(0,1,0)),h(i+vec3(1,1,0)),f.x), f.y), mix(mix(h(i+vec3(0,0,1)),h(i+vec3(1,0,1)),f.x), mix(h(i+vec3(0,1,1)),h(i+vec3(1,1,1)),f.x), f.y), f.z); }
        void main(){ float a = atan(vP.z, vP.x) + time * 0.8 + vP.y * 2.5; vec3 q = vec3(cos(a) * length(vP.xz), vP.y, sin(a) * length(vP.xz)) * 2.6;
          float s = n(q + time * 0.3) * 0.6 + n(q * 2.1 - time * 0.2) * 0.4; float sw = smoothstep(0.45, 0.8, s);
          float rim = pow(max(dot(vN, vV), 0.), 1.5);
          vec3 c = mix(vec3(0.55, 0.15, 0.9), vec3(1.0, 0.75, 0.25), sw) * (0.5 + sw * 1.6) * rim;
          c *= (0.7 + beat * 0.8) * glow; gl_FragColor = vec4(c, 1.); }` }));
    core.renderOrder = 4; egg.add(core);
    // small facets / growths
    const r = rnd(33); for (let k = 0; k < 7; k++) { const a = r() * 6.28, e = (r() - 0.5) * 1.6; const c = mesh(new THREE.OctahedronGeometry(0.22 + r() * 0.12, 0), eggShellM, egg, Math.cos(a) * Math.cos(e) * 0.95, Math.sin(e) * 1.2, Math.sin(a) * Math.cos(e) * 0.95, false); c.scale.y = 1.8; c.lookAt(c.position.clone().multiplyScalar(3)); } }
  const eggHalo = new THREE.Sprite(new THREE.SpriteMaterial({ map: glowTex, color: '#c070ff', transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, opacity: 0.8 })); eggHalo.scale.setScalar(5); egg.add(eggHalo);
  const eggLight = new THREE.PointLight('#c070ff', 0, 18, 1.6); egg.add(eggLight);
  egg.scale.setScalar(0.78);
  const beatAt = (t, beats) => beats.reduce((m, b) => Math.max(m, Math.exp(-Math.max(0, t - b) * 7) * (t >= b ? 1 : 0)), 0);
  const niche = new THREE.Group(); G.add(niche);

  // ======================= the bag (on the hero's hip), pickaxes, knife, lanterns =======================
  const bag = new THREE.Group();
  const bagM = tm('canvas', '#8a6a44'); bagM.emissive = new THREE.Color('#a040ff'); bagM.emissiveIntensity = 0;
  const bagG = new THREE.BoxGeometry(1.2, 1.1, 0.55, 4, 4, 2); { const p = bagG.attributes.position; for (let i = 0; i < p.count; i++) { const x = p.getX(i), y = p.getY(i), z = p.getZ(i); p.setZ(i, z * (1 - 0.35 * (x * x + y * y))); } bagG.computeVertexNormals(); }
  mesh(bagG, bagM, bag, 0, 0, 0);
  const flap = mesh(new THREE.BoxGeometry(1.24, 0.5, 0.6), tm('leather', '#5a3a22'), bag, 0, 0.38, 0.03); flap.rotation.x = 0.06;
  mesh(new THREE.BoxGeometry(0.16, 0.16, 0.06), std('#c89a40', { metalness: 1, roughness: 0.3 }), bag, 0, 0.18, 0.33, false);
  const bulge = mesh(new THREE.SphereGeometry(0.42, 14, 10), bagM, bag, 0, -0.05, 0.05); bulge.scale.set(1, 1, 0.6);
  const bagGlow = new THREE.Sprite(new THREE.SpriteMaterial({ map: glowTex, color: '#b060ff', transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, opacity: 0 })); bagGlow.scale.setScalar(3.2); bagGlow.position.z = 0.4; bag.add(bagGlow);
  const bagLight = new THREE.PointLight('#b060ff', 0, 12, 1.6); bagLight.position.z = 0.8; bag.add(bagLight);
  const strap = new THREE.Mesh(new THREE.BoxGeometry(0.22, 3.2, 0.08), tm('leather', '#5a3a22'));
  function pickaxe() { const g = new THREE.Group(); mesh(new THREE.CylinderGeometry(0.09, 0.11, 3.2, 8), tm('wood', '#8a5a30'), g, 0, -1.2, 0);
    const hd = new THREE.Group(); hd.position.y = -2.7; g.add(hd);
    const sh = new THREE.Shape(); sh.moveTo(-1.3, 0.1); sh.quadraticCurveTo(0, 0.5, 1.3, 0.1); sh.lineTo(1.2, -0.12); sh.quadraticCurveTo(0, 0.2, -1.2, -0.12); sh.closePath();
    const hg = new THREE.ExtrudeGeometry(sh, { depth: 0.22, bevelEnabled: true, bevelSize: 0.03, bevelThickness: 0.03, bevelSegments: 1 }); hg.translate(0, 0, -0.11); hg.rotateY(PI / 2);
    mesh(hg, std('#6a6a72', { metalness: 0.9, roughness: 0.35 }), hd, 0, 0, 0); mesh(new THREE.BoxGeometry(0.3, 0.45, 0.3), std('#3a3a40', { metalness: 0.8 }), hd, 0, 0, 0); return g; }
  function knife() { const g = new THREE.Group(); mesh(new THREE.BoxGeometry(0.16, 0.6, 0.2), tm('wood', '#5a3a22'), g, 0, -0.1, 0); mesh(new THREE.BoxGeometry(0.3, 0.08, 0.32), std('#c89a40', { metalness: 1 }), g, 0, -0.42, 0);
    const bl = new THREE.Shape(); bl.moveTo(0, 0); bl.lineTo(0.13, 0); bl.lineTo(0.1, -1.0); bl.lineTo(0, -1.2); bl.closePath(); const bg = new THREE.ExtrudeGeometry(bl, { depth: 0.03, bevelEnabled: false }); bg.translate(-0.06, -0.45, -0.015);
    mesh(bg, std('#e0e4ea', { metalness: 1, roughness: 0.15 }), g, 0, 0, 0, false); return g; }
  function handLantern() { const g = new THREE.Group(); mesh(new THREE.TorusGeometry(0.22, 0.03, 4, 10, PI), std('#3a3a40', { metalness: 0.8 }), g, 0, -0.2, 0, false);
    mesh(new THREE.CylinderGeometry(0.25, 0.3, 0.12, 8), std('#3a3a40', { metalness: 0.8 }), g, 0, -0.45, 0, false);
    mesh(new THREE.CylinderGeometry(0.22, 0.22, 0.6, 8), new THREE.MeshBasicMaterial({ color: new THREE.Color('#ffc870').multiplyScalar(2.2), toneMapped: false }), g, 0, -0.8, 0, false);
    mesh(new THREE.CylinderGeometry(0.3, 0.25, 0.12, 8), std('#3a3a40', { metalness: 0.8 }), g, 0, -1.15, 0, false); return g; }

  // ======================= particles =======================
  const R = rnd(808);
  function pool(geom, mat, cap, cast = false) { const m = new THREE.InstancedMesh(geom, mat, cap); m.count = 0; m.frustumCulled = false; m.castShadow = cast; m.userData.list = []; G.add(m); return m; }
  const rockG = new THREE.DodecahedronGeometry(1, 0);
  const rocks = pool(rockG, tm('rock', '#7a6a70'), 900, true);
  const shardM = new THREE.MeshBasicMaterial({ color: new THREE.Color('#c080ff').multiplyScalar(1.8) });
  const shards = pool(new THREE.OctahedronGeometry(1, 0), shardM, 400);
    const sparkM = new THREE.MeshBasicMaterial({ color: new THREE.Color('#ffc060').multiplyScalar(3), toneMapped: false });
  const sparks = pool(new THREE.BoxGeometry(0.05, 0.05, 1), sparkM, 1400);
    const pebbles = pool(new THREE.DodecahedronGeometry(1, 0), tm('rock', '#8a7a80'), 400);
  const dustL = [], steamL = [];
  const puffs = [];
  for (let i = 0; i < 160; i++) { const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: softTex, color: '#cfc4d4', transparent: true, depthWrite: false, opacity: 0 })); s.visible = false; G.add(s); puffs.push(s); }
  const add = (m, p) => { m.userData.list.push(p); };
  function burst(m, t0, c, n, { sp = 8, up = 8, s = [0.2, 0.6], life = 4, floor = null, g = 30, cone = null, spin = 6, dir = null, stretch = false } = {}) {
    for (let i = 0; i < n; i++) { let v;
      if (dir) { v = v3(dir[0] + (R() - 0.5) * sp, dir[1] + (R() - 0.5) * sp, dir[2] + (R() - 0.5) * sp); }
      else { const a = R() * 2 * PI, r = R() * sp; v = v3(Math.cos(a) * r, up * (0.4 + R() * 0.8), Math.sin(a) * r); }
      add(m, { t0: t0 + R() * 0.12, p: v3(c[0] + (R() - 0.5) * 1.5, c[1] + (R() - 0.5) * 1.5, c[2] + (R() - 0.5) * 1.5), v, s: s[0] + R() * (s[1] - s[0]), life, floor, g, spin: v3(R() * spin, R() * spin, R() * spin), stretch }); } }
  const M4 = new THREE.Matrix4(), Q = new THREE.Quaternion(), E = new THREE.Euler(), SV = new THREE.Vector3(), TV = new THREE.Vector3(), DV = new THREE.Vector3();
  function updatePool(m, t) { const L = m.userData.list; let n = 0;
    for (const p of L) { const dt = t - p.t0; if (dt < 0 || dt > p.life || n >= m.instanceMatrix.count) continue;
      TV.copy(p.p).addScaledVector(p.v, dt); TV.y -= 0.5 * p.g * dt * dt; let landed = false;
      if (p.floor !== null && TV.y < p.floor) { TV.y = p.floor; landed = true; }
      if (p.stretch) { DV.copy(p.v); DV.y -= p.g * dt; const sp = DV.length(); Q.setFromUnitVectors(v3(0, 0, 1), DV.normalize()); SV.set(p.s, p.s, Math.min(2.5, sp * 0.04) * (1 - dt / p.life)); }
      else { const k = landed ? 0.3 : dt; E.set(p.spin.x * k, p.spin.y * k, p.spin.z * k); Q.setFromEuler(E); const fade = p.shrink ? 1 - dt / p.life : 1; SV.setScalar(p.s * fade); }
      M4.compose(TV, Q, SV); m.setMatrixAt(n++, M4); }
    m.count = n; m.instanceMatrix.needsUpdate = true; }
  const puffL = [];
  function puff(t0, c, n, { size = [3, 8], rise = 6, spread = 4, life = 3, col = '#cfc4d4', op = 0.5 } = {}) { for (let i = 0; i < n; i++) puffL.push({ t0: t0 + R() * 0.3, c: v3(c[0] + (R() - 0.5) * spread, c[1] + (R() - 0.5) * spread * 0.4, c[2] + (R() - 0.5) * spread), v: v3((R() - 0.5) * spread, rise * (0.5 + R()), (R() - 0.5) * spread), s: size[0] + R() * (size[1] - size[0]), life: life * (0.7 + R() * 0.6), col: new THREE.Color(col), op }); }
  function updatePuffs(t) { let n = 0;
    for (const p of puffL) { const dt = t - p.t0; if (dt < 0 || dt > p.life || n >= puffs.length) continue; const u = dt / p.life, s = puffs[n++];
      s.visible = true; s.position.copy(p.c).addScaledVector(p.v, Math.sqrt(dt) * 1.2); s.scale.setScalar(p.s * (0.5 + u * 1.5)); s.material.opacity = Math.sin(PI * Math.min(1, u * 1.4)) * p.op * (1 - u); s.material.color.copy(p.col); }
    for (let i = n; i < puffs.length; i++) puffs[i].visible = false; }

  // ======================= the old rowboat (bow +z, origin at the waterline) =======================
  const boat = new THREE.Group(); G.add(boat);
  const boatWood = tm('wood', '#7a5434'), boatDark = tm('wood', '#4a3020'), boatPale = tm('wood', '#9a7450');
  const BLEN = 9.2, bw = z => 1.75 * Math.sqrt(Math.max(0.0, 1 - (Math.max(0, z) / 4.7) ** 2.2)) * (z < 0 ? 1 - (-z / 4.9) ** 4 * 0.45 : 1), bd = z => 0.95 + 0.1 * (z / 4.6) ** 2;
  { const NZ = 36, NA = 18, pos = [], uv = [], idx = [];
    for (let i = 0; i <= NZ; i++) { const z = -4.5 + i / NZ * BLEN; const w = bw(z) + 0.02, d = bd(z), sheer = 1.15 + 0.35 * (z / 4.6) ** 2;
      for (let j = 0; j <= NA; j++) { const a = -PI / 2 + j / NA * PI; const x = Math.sin(a) * w, y = sheer - (sheer + d) * Math.cos(a) ** 0.7; pos.push(x, y, z); uv.push(z * 1.2, j / NA * 4); } }
    for (let i = 0; i < NZ; i++) for (let j = 0; j < NA; j++) { const a = i * (NA + 1) + j, b = a + NA + 1; idx.push(a, b, a + 1, a + 1, b, b + 1); }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); g.setIndex(idx); g.computeVertexNormals();
    const hm = boatWood.clone(); hm.side = THREE.DoubleSide; mesh(g, hm, boat, 0, 0, 0);
    // planks: dark seams along the hull; gunwale rails; stern board; ribs; floorboards; three thwarts
    for (let k = 1; k < 5; k++) { const pts = []; for (let i = 0; i <= 24; i++) { const z = -4.45 + i / 24 * BLEN * 0.985, w = bw(z) + 0.04, d = bd(z), sh = 1.15 + 0.35 * (z / 4.6) ** 2, a = -PI / 2 + k / 10 * PI; for (const s of [1]) pts.push(v3(Math.sin(a) * w * s, sh - (sh + d) * Math.cos(a) ** 0.7, z)); }
      for (const s of [1, -1]) { const c = new THREE.CatmullRomCurve3(pts.map(p => v3(p.x * s, p.y, p.z))); mesh(new THREE.TubeGeometry(c, 24, 0.035, 4), boatDark, boat, 0, 0, 0, false); } }
    for (const s of [1, -1]) { const pts = []; for (let i = 0; i <= 24; i++) { const z = -4.5 + i / 24 * BLEN * 0.99; pts.push(v3(s * (bw(z) + 0.05), 1.17 + 0.35 * (z / 4.6) ** 2, z)); } mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), 30, 0.11, 6), boatDark, boat, 0, 0, 0); }
    mesh(new THREE.BoxGeometry(2.7, 1.8, 0.16), boatDark, boat, 0, 0.45, -4.5);
    for (let k = 0; k < 7; k++) { const z = -3.6 + k * 1.15, w = bw(z); const r = mesh(new THREE.TorusGeometry(w * 0.97, 0.07, 4, 16, PI), boatPale, boat, 0, 1.0, z, false); r.rotation.z = PI; r.scale.y = 1.6; }
    for (let k = 0; k < 4; k++) mesh(new THREE.BoxGeometry(0.36, 0.06, 6.6), boatPale, boat, -0.6 + k * 0.4, -0.55, -0.4, false);
    for (const z of [-2.6, 0, 2.5]) mesh(new THREE.BoxGeometry(bw(z) * 2 - 0.1, 0.16, 0.9), boatWood, boat, 0, 0.42, z);
    // oarlocks, a coil of rope, a bucket, a patched leak
    for (const s of [1, -1]) mesh(new THREE.TorusGeometry(0.16, 0.04, 6, 10), std('#4a4a50', { metalness: 0.9, roughness: 0.4 }), boat, s * (bw(0.4) + 0.05), 1.35, 0.4, false);
    mesh(new THREE.TorusGeometry(0.4, 0.12, 6, 14).rotateX(PI / 2), world.ropeM, boat, 0.7, -0.4, -3.4, false);
    mesh(new THREE.CylinderGeometry(0.35, 0.28, 0.6, 10, 1, true), boatDark, boat, -0.75, -0.25, -3.5, false);
    mesh(new THREE.BoxGeometry(0.7, 0.5, 0.04), tm('canvas', '#8a7a5a'), boat, bw(-1.5) - 0.02, 0.2, -1.5, false).rotation.y = PI / 2; }
  // oars on pivots at the oarlocks
  const oars = [1, -1].map(s => { const piv = new THREE.Group(); piv.position.set(s * (bw(0.4) + 0.05), 1.35, 0.4); boat.add(piv);
    const o = new THREE.Group(); piv.add(o); mesh(new THREE.CylinderGeometry(0.07, 0.08, 7.2, 8).rotateZ(PI / 2), boatPale, o, s * 1.6, 0, 0);
    mesh(new THREE.BoxGeometry(1.5, 0.08, 0.55), boatPale, o, s * 4.9, 0, 0); mesh(new THREE.CylinderGeometry(0.09, 0.09, 0.9, 8).rotateZ(PI / 2), boatDark, o, -s * 1.5, 0, 0); return { piv, s }; });
  // the bow pole with the hanging lantern (Nib throws it)
  mesh(new THREE.CylinderGeometry(0.08, 0.1, 4.4, 8), boatDark, boat, 0, 2.6, 4.1);
  { const arm = mesh(new THREE.CylinderGeometry(0.06, 0.06, 1.3, 6), boatDark, boat, 0, 4.7, 4.6); arm.rotation.x = PI / 2; }
  const boatLantern = handLantern(); boatLantern.position.set(0, 4.7, 5.2); boat.add(boatLantern);
  const lanternLight = new THREE.PointLight('#ffb060', 60, 30, 1.6); boat.add(lanternLight);
  // where the boat is (piecewise in story time; cuts hide the jumps between legs of the trip)
  const BH = v3(-4, 0, -96);
  function boatAt(t) {
    let x, z, yaw = PI, roll = 0, pitch = 0, beached = 0;
    if (t < BT.push - 0.3) { x = 14; z = 142.5; beached = 1; }
    else if (t < BT.half) { const k = t - BT.push + 0.3; x = 14 - Math.sin(Math.min(k, 3) * 0.3) * 1.5; z = 142.5 - k * 2.4 - Math.max(0, 0.8 - k) * 0; }
    else if (t < BT.row) { x = BH.x; z = BH.z - (t - BT.half) * 0.35; }
    else if (t < BT.shore) { x = 6; z = -200 - (t - BT.row) * 7; }
    else { x = 0; z = -352.5; beached = 1; }
    roll = Math.sin(t * 1.1) * 0.03 * (1 - beached) + (beached ? 0.06 : 0); pitch = Math.sin(t * 0.8 + 1) * 0.025 * (1 - beached);
    const y = LAKE.y + 0.15 + Math.sin(t * 1.3) * 0.08 * (1 - beached) + beached * 0.5;
    return { x, y, z, yaw, roll, pitch };
  }
  function rowK(t) { return t > BT.push + 0.6 && t < BT.half + 2.2 ? 0.6 : t > BT.row - 0.3 && t < BT.shore - 0.6 ? 1.6 : 0; }   // rowing speed
  function updateBoat(t) { const b = boatAt(t); boat.position.set(b.x, b.y, b.z); boat.rotation.set(b.pitch, b.yaw, b.roll, 'YXZ');
    const rk = rowK(t), ph = t * (rk > 1 ? 7 : 4.2);
    for (const o of oars) { if (rk) { o.piv.rotation.set(0, -o.s * Math.sin(ph) * 0.55, o.s * (0.25 + Math.cos(ph) * 0.18)); } else o.piv.rotation.set(0, o.s * 0.25, o.s * 0.35); }
    boatLantern.visible = t < BT.grabL + 0.1; lanternLight.position.set(0, 3.6, 5.2); lanternLight.intensity = boatLantern.visible ? 60 : 0;
    boatLantern.rotation.set(Math.sin(t * 1.7) * 0.15, 0, Math.cos(t * 1.3) * 0.12);
  }
  const boatPhase = t => t * (rowK(t) > 1 ? 7 : 4.2);

  // ======================= the thrown lantern =======================
  const flyLantern = handLantern(); flyLantern.scale.setScalar(1.3); G.add(flyLantern);
  const flyLight = new THREE.PointLight('#ffb060', 0, 40, 1.6); G.add(flyLight);
  const flyHalo = new THREE.Sprite(new THREE.SpriteMaterial({ map: glowTex, color: '#ffc070', transparent: true, depthWrite: false, blending: THREE.AdditiveBlending })); flyHalo.scale.setScalar(5); G.add(flyHalo);
  const LANT0 = v3(BH.x + 0.4, LAKE.y + 5.4, BH.z - 2.4), LANT1 = v3(BH.x - 34, LAKE.y + 0.1, BH.z - 6);
  function lanternAt(t) { const dt = t - BT.throwL; if (dt < 0) return null; const k = Math.min(1, dt / 1.2); const p = LANT0.clone().lerp(LANT1, k); p.y += Math.sin(PI * k) * 12;
    if (k >= 1) p.y = LANT1.y + Math.sin((dt - 1.2) * 2.2) * 0.12; return { p, k, landed: k >= 1 }; }

  // ======================= the giant anglerfish =======================
  const fish = new THREE.Group(); G.add(fish);
  const fishBody = new THREE.Group(); fish.add(fishBody);
  const skinM = new THREE.MeshStandardMaterial({ color: '#3e2c58', roughness: 0.8, metalness: 0, emissive: '#2a1648' });
  const bellyM = new THREE.MeshStandardMaterial({ color: '#7a6488', roughness: 0.6 });
  const toothM = new THREE.MeshStandardMaterial({ color: '#e8eef8', roughness: 0.5, emissive: '#8090b0', emissiveIntensity: 0.35 });
  const mawM = new THREE.MeshBasicMaterial({ color: '#4a0a1c' });
  const spotM = new THREE.MeshBasicMaterial({ color: new THREE.Color('#5ff0ff').multiplyScalar(2.2), toneMapped: false });
  { // body: a lumpy egg, wide head, tapering to the tail (+z is forward, the mouth)
    const g = new THREE.SphereGeometry(1, 48, 32), p = g.attributes.position;
    for (let i = 0; i < p.count; i++) { let x = p.getX(i), y = p.getY(i), z = p.getZ(i); const head = THREE.MathUtils.smoothstep(z, -0.6, 0.6);
      const sx = 6.4 * (0.45 + 0.55 * head), sy = 5.2 * (0.5 + 0.5 * head), n = noise3(x * 2.5, y * 2.5, z * 2.5);
      x *= sx * (0.95 + n * 0.12); y *= sy * (0.95 + n * 0.12); z *= 9.5; if (y < 0 && z > 2) y *= 0.35;       // flat under the mouth (the jaw hangs there)
      p.setXYZ(i, x, y, z); }
    g.computeVertexNormals(); mesh(g, skinM, fishBody, 0, 0, 0);
    // spots and lines of light along the flanks
    const r = rnd(515); for (let k = 0; k < 60; k++) { const zz = -7 + r() * 13, s = r() < 0.5 ? -1 : 1, yy = (r() - 0.3) * 3; const head = THREE.MathUtils.smoothstep(zz / 9.5, -0.6, 0.6);
      const xx = s * 6.4 * (0.45 + 0.55 * head) * Math.sqrt(Math.max(0.05, 1 - (zz / 9.5) ** 2 - (yy / 5.2) ** 2)) * 0.98; mesh(new THREE.SphereGeometry(0.12 + r() * 0.14, 6, 4), spotM, fishBody, xx, yy, zz, false); }
    // eyes: small, pale, glowing, high on the head
    for (const s of [-1, 1]) { mesh(new THREE.SphereGeometry(0.75, 16, 12), new THREE.MeshBasicMaterial({ color: new THREE.Color('#d8f4ff').multiplyScalar(1.6), toneMapped: false }), fishBody, s * 4.2, 3.2, 5.2, false);
      mesh(new THREE.SphereGeometry(0.38, 12, 8), new THREE.MeshBasicMaterial({ color: '#05030a' }), fishBody, s * 4.55, 3.3, 5.6, false); }
    // tail fin and side fins (they ripple)
    const finM = new THREE.MeshStandardMaterial({ color: '#3a2a50', roughness: 0.5, side: THREE.DoubleSide, transparent: true, opacity: 0.92, emissive: '#1a0a30' });
    const finShape = (w, h) => { const s = new THREE.Shape(); s.moveTo(0, 0); s.bezierCurveTo(w * 0.4, h * 0.6, w, h * 0.7, w, h); s.lineTo(w * 0.85, h * 0.2); s.lineTo(w, -h * 0.4); s.bezierCurveTo(w * 0.6, -h * 0.3, w * 0.3, -h * 0.2, 0, 0); return new THREE.ShapeGeometry(s, 8); };
    fish.userData.tail = new THREE.Group(); fish.userData.tail.position.set(0, 0, -9); fishBody.add(fish.userData.tail);
    { const t = mesh(finShape(6, 4), finM, fish.userData.tail, 0, 0, 0, false); t.rotation.set(0, PI / 2, 0); }
    fish.userData.fins = [-1, 1].map(s => { const f = new THREE.Group(); f.position.set(s * 5.4, -1.2, 1); fishBody.add(f); const m = mesh(finShape(4, 2.4), finM, f, 0, 0, 0, false); m.rotation.set(0, s > 0 ? 0 : PI, -0.3); return f; });
    { const d = mesh(finShape(3, 2), finM, fishBody, 0, 4.6, -3, false); d.rotation.set(0, PI / 2, PI / 2 + 0.3); }
    // the maw: a dark gullet, the upper rim of needle teeth, and the lower jaw on a hinge
    // the maw: a wide dark mouth on the front of the head, rimmed with long needle teeth
    const r2 = rnd(517), MY = -0.9, MZ = 9.55, MW = 4.3, MH = 2.1;
    { const gul = mesh(new THREE.CircleGeometry(1, 40).scale(MW, MH, 1), mawM, fishBody, 0, MY, MZ, false); gul.rotation.x = -0.12; }
    for (let k = 0; k < 18; k++) { const a = PI * 0.08 + k / 17 * PI * 0.84, ln = 0.9 + r2() * 0.9 * (0.5 + Math.sin(a) * 0.6);
      const c = mesh(new THREE.ConeGeometry(0.22, ln, 6), toothM, fishBody, Math.cos(a) * MW * 0.95, MY + Math.sin(a) * MH * 0.92 - ln * 0.4, MZ + 0.15, false); c.rotation.set(PI + (r2() - 0.5) * 0.2, 0, (r2() - 0.5) * 0.3); }
    const jaw = new THREE.Group(); jaw.position.set(0, -1.6, -1); fishBody.add(jaw); fish.userData.jaw = jaw;
    for (let k = 0; k < 16; k++) { const a = PI * 1.1 + k / 15 * PI * 0.8, ln = 0.8 + r2() * 0.8;
      mesh(new THREE.ConeGeometry(0.22, ln, 6), toothM, jaw, Math.cos(a) * MW * 0.95, MY + Math.sin(a) * MH * 0.92 + ln * 0.4 + 1.6, MZ + 1.15, false); }
    { const jg = new THREE.SphereGeometry(1, 32, 16, 0, PI * 2, PI / 2, PI / 2), jp = jg.attributes.position; for (let i = 0; i < jp.count; i++) jp.setXYZ(i, jp.getX(i) * 6.0, jp.getY(i) * 2.6, jp.getZ(i) * 8.4); jg.computeVertexNormals();
      const j = mesh(jg, skinM, jaw, 0, 0, 7.8, false); j.material = skinM.clone(); j.material.side = THREE.DoubleSide;
      const jin = mesh(new THREE.CircleGeometry(1, 32).rotateX(-PI / 2).scale(5.6, 1, 8.0), mawM, jaw, 0, 0.02, 7.8, false);
      for (let k = 0; k < 34; k++) { const a = PI * 0.06 + k / 33 * PI * 0.88, ln = 1.2 + r2() * 1.8;
        const c = mesh(new THREE.ConeGeometry(0.3, ln, 6), toothM, jaw, Math.cos(a) * 5.7, ln * 0.4, 7.8 + Math.sin(a) * 8.0, false); c.rotation.set((r2() - 0.5) * 0.4 + 0.2, 0, (r2() - 0.5) * 0.4); } }
    // the lure: a long stalk from the forehead, bending forward, with a glowing ball
    const stalk = new THREE.Group(); stalk.position.set(0, 4.6, 4); fishBody.add(stalk); fish.userData.stalk = stalk;
    const curve = new THREE.CatmullRomCurve3([v3(0, 0, 0), v3(0, 4, 1), v3(0, 7.5, 4), v3(0, 8.4, 8.5), v3(0, 6.6, 12), v3(0, 4.6, 13.2)]);
    mesh(new THREE.TubeGeometry(curve, 40, 0.18, 8), skinM, stalk, 0, 0, 0, false);
    const ball = new THREE.Group(); ball.position.copy(curve.getPoint(1)); stalk.add(ball); fish.userData.ball = ball;
    mesh(new THREE.SphereGeometry(0.75, 20, 14), new THREE.MeshBasicMaterial({ color: new THREE.Color('#fff2b0').multiplyScalar(3), toneMapped: false }), ball, 0, -0.6, 0, false);
    const halo = new THREE.Sprite(new THREE.SpriteMaterial({ map: glowTex, color: '#ffe080', transparent: true, depthWrite: false, blending: THREE.AdditiveBlending })); halo.scale.setScalar(9); halo.position.y = -0.6; ball.add(halo); fish.userData.halo = halo;
    const L = new THREE.PointLight('#ffe0a0', 0, 40, 1.6); L.position.y = -0.6; ball.add(L); fish.userData.lureLight = L; }
  fish.scale.setScalar(1.05);
  // where the fish is (world), relative to the boat's halfway spot BH; the boat faces -z, so "in front" is -z
  const FB = v3(BH.x + 4, 0, BH.z - 26);          // it surfaces here, facing the boat (+z)
  function fishAt(t) {
    const o = { x: FB.x, y: -40, z: FB.z, yaw: 0, jaw: 0.1, lure: 0, vis: false, stalkY: 0, sway: 0 };
    if (t < BT.lure - 0.5 || t > BT.sank + 5) return o;
    o.vis = true;
    // the lure rises first: the body stays deep (only the stalk reaches the surface)
    const rise = ease.out(ramp(t, BT.lure, BT.ball + 0.6));
    o.lure = ramp(t, BT.lure - 0.3, BT.lure + 1.2);
    o.y = lerp(-30, -6.8, rise);
    // then the head breaks the surface behind it, mouth open
    const surf = ease.out(ramp(t, BT.mouth - 0.2, BT.mouth + 1.4)); o.y = lerp(o.y, 0.9, surf); o.pitch = -0.2 * surf;
    o.jaw = 0.12 + surf * 0.55 + Math.sin(t * 1.4) * 0.05 * surf;
    // it creeps toward the boat, eyes on the glowing bag
    const creep = ease.io(ramp(t, BT.after, BT.grabL + 0.5)); o.z = lerp(FB.z, FB.z + 9, creep);
    // it turns toward the lantern, swims to it and snaps it up
    const L1 = LANT1, turn = ease.io(ramp(t, BT.turn - 0.2, BT.turn + 1.0)), yawTo = Math.atan2(L1.x - o.x, L1.z - o.z);
    o.yaw = lerp(0, yawTo, turn);
    const lunge = ease.in(ramp(t, BT.turn + 0.8, BT.bite)); const dx = L1.x - o.x, dz = L1.z - o.z, dd = Math.hypot(dx, dz), reach = dd - 13;
    o.x += dx / dd * reach * lunge; o.z += dz / dd * reach * lunge; o.y += Math.sin(PI * lunge) * 1.2; o.pitch = (o.pitch || 0) * (1 - lunge * 0.6);
    const snap = ramp(t, BT.bite - 0.12, BT.bite); o.jaw = lerp(o.jaw, 0.85, ramp(t, BT.turn + 0.8, BT.bite - 0.3)) * (1 - snap) + snap * 0.02;
    // then it sinks back into the dark
    const sink = ease.in(ramp(t, BT.sank + 0.2, BT.sank + 3.2)); o.y -= sink * 30; o.lure *= 1 - ramp(t, BT.bite - 0.1, BT.bite + 0.1) * 0.0;
    o.sway = Math.sin(t * 1.7) * 0.08;
    return o;
  }
  function updateFish(t) { const o = fishAt(t); fish.visible = o.vis; if (!o.vis) { fish.userData.lureLight.intensity = 0; return o; }
    fish.position.set(o.x, o.y, o.z); fish.rotation.set((o.pitch || 0) + 0.05 * Math.sin(t * 0.9), o.yaw + o.sway * 0.3, 0);
    fish.userData.jaw.rotation.x = o.jaw * 0.3; fish.userData.tail.rotation.y = Math.sin(t * 2.4) * 0.35; fish.userData.fins.forEach((f, i) => f.rotation.z = Math.sin(t * 3 + i * PI) * 0.4);
    fish.userData.stalk.rotation.set(Math.sin(t * 1.3) * 0.06 - 0.05, Math.sin(t * 0.9) * 0.08, 0);
    const lk = o.lure * (0.85 + 0.15 * Math.sin(t * 5));
    fish.userData.halo.material.opacity = lk; fish.userData.halo.scale.setScalar(4 + lk * 2); fish.userData.lureLight.intensity = lk * 8;
    return o; }

  // ======================= the jacket wrapped around the bag (light shines through) =======================
  const wrap = new THREE.Group();
  const wrapM = tm('canvas', '#6a4a30'); wrapM.emissive = new THREE.Color('#b060ff'); wrapM.emissiveIntensity = 0;
  { const g = new THREE.IcosahedronGeometry(0.85, 3), p = g.attributes.position; for (let i = 0; i < p.count; i++) { const v = v3(p.getX(i), p.getY(i), p.getZ(i)); const n = noise3(v.x * 3, v.y * 3, v.z * 3); v.multiplyScalar(0.85 + n * 0.35); v.z *= 0.7; p.setXYZ(i, v.x, v.y, v.z); } g.computeVertexNormals();
    mesh(g, wrapM, wrap, 0, 0, 0.05); const sl = mesh(new THREE.CylinderGeometry(0.16, 0.2, 1.6, 8), wrapM, wrap, 0.4, -0.5, 0.45); sl.rotation.z = 1.1; const sl2 = mesh(new THREE.CylinderGeometry(0.16, 0.2, 1.4, 8), wrapM, wrap, -0.5, -0.4, 0.4); sl2.rotation.z = -0.9; }
  const wrapRays = [];
  for (let k = 0; k < 6; k++) { const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: glowTex, color: '#c080ff', transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, opacity: 0 })); const a = k / 6 * PI * 2;
    s.position.set(Math.cos(a) * 0.55, Math.sin(a) * 0.55, 0.55); s.scale.set(0.7, 0.7, 1); wrap.add(s); wrapRays.push(s); }

  // ======================= the egg cracks: a line of gold light, then a crystal claw =======================
  const crackM = new THREE.MeshBasicMaterial({ color: new THREE.Color('#ffd27a').multiplyScalar(3), toneMapped: false, transparent: true });
  const crackLine = new THREE.Group(); egg.add(crackLine);
  { const pts = []; const r = rnd(66); for (let i = 0; i <= 14; i++) { const y = 1.3 - i / 14 * 2.6, a = PI / 2 + (i % 2 ? 0.16 : -0.16) * (0.6 + r() * 0.8); const rr = Math.sqrt(Math.max(0.02, 1 - (y / 1.32) ** 2)) * 1.02; pts.push(v3(Math.cos(a) * rr, y, Math.sin(a) * rr)); }
    mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts, false, 'catmullrom', 0), 60, 0.05, 5), crackM, crackLine, 0, 0, 0, false);
    for (let k = 0; k < 4; k++) { const i0 = 3 + k * 3, b = pts[i0], dir = v3(Math.cos(PI / 2 + (k % 2 ? 0.7 : -0.7)), (k % 2 ? 0.2 : -0.25), 0).normalize(); const c = [b.clone(), onEgg(b.clone().addScaledVector(dir, 0.3)), onEgg(b.clone().addScaledVector(dir, 0.55))];
      mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(c), 8, 0.03, 4), crackM, crackLine, 0, 0, 0, false); } }
  const crackGlow = new THREE.Sprite(new THREE.SpriteMaterial({ map: glowTex, color: '#ffd27a', transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, opacity: 0 })); crackGlow.position.set(0, 0, 1.1); crackGlow.scale.set(2.2, 4, 1); egg.add(crackGlow);
  const claw = new THREE.Group(); claw.position.set(0, 0.1, 0.95); egg.add(claw);
  { const cm = new THREE.MeshPhysicalMaterial({ color: '#c8a0ff', emissive: '#9a50ff', emissiveIntensity: 1.6, roughness: 0.1, flatShading: true });
    for (let k = 0; k < 3; k++) { const tal = new THREE.Group(); tal.position.set((k - 1) * 0.22, 0, 0); tal.rotation.set(0.25, 0, (k - 1) * 0.3); claw.add(tal);
      const pts = [v3(0, 0, 0), v3(0, 0.2, 0.35), v3(0, 0.15, 0.7), v3(0, -0.15, 0.95)];
      const g = new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), 10, 0.09, 6), p = g.attributes.position;
      for (let i = 0; i < p.count; i++) { const u = clamp01((p.getZ(i)) / 1.0); const c = pts[0].clone(); p.setX(i, p.getX(i) * (1 - u * 0.85)); p.setY(i, p.getY(i) * (1 - u * 0.5) + 0 * c.y); }
      g.computeVertexNormals(); mesh(g, cm, tal, 0, 0, 0, false); } }

  // ======================= Nib's rock, the spore cloud, golem dust =======================
  const throwRock = mesh(new THREE.DodecahedronGeometry(0.45, 0), tm('rock', '#8a7a70'), G, 0, -99, 0);
  const ROCK0 = v3(CLEAR.x + 3.0, 4.6, CLEAR.z - 2.5), ROCK1 = v3(BIGM.x + 6, BIGM.h - 1, BIGM.z - 4);
  function updateRock(t) { const k = ramp(t, BT.throw + 0.35, BT.pop); if (k <= 0 || k >= 1) { throwRock.visible = false; return; } throwRock.visible = true;
    throwRock.position.copy(ROCK0).lerp(ROCK1, k); throwRock.position.y += Math.sin(PI * k) * 14; throwRock.rotation.set(t * 9, t * 7, 0); }
  // the spore cloud: big pink puffs that swell out of the burst cap and sink over the golems
  const cloud = [];
  { const r = rnd(919); for (let i = 0; i < 140; i++) { const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: softTex, color: new THREE.Color(r() < 0.75 ? '#c8489e' : '#d87ab8'), transparent: true, depthWrite: false, opacity: 0, fog: true }));
      const a = r() * 6.28, e = (r() - 0.3) * 1.4, sp = 6 + r() * 22; s.userData = { d: v3(Math.cos(a) * Math.cos(e) * sp * 1.2, Math.sin(e) * sp * 0.6 - 4, Math.sin(a) * Math.cos(e) * sp), s: 8 + r() * 14, ph: r() * 6.28, dl: r() * 0.4 };
      s.visible = false; G.add(s); cloud.push(s); } }
  const cloudC = v3(BIGM.x, BIGM.h - 4, BIGM.z);
  function updateCloud(t) { const dt = t - BT.pop; for (const s of cloud) { const d = s.userData, tt = dt - d.dl; if (tt < 0 || dt > 40) { s.visible = false; continue; } s.visible = true;
      const k = 1 - Math.exp(-tt * 1.4), sink = Math.min(1, tt / 7);
      s.position.set(cloudC.x + d.d.x * k + Math.sin(t * 0.3 + d.ph) * 2, Math.max(3, cloudC.y + d.d.y * k - sink * 30), cloudC.z + d.d.z * k + Math.cos(t * 0.25 + d.ph) * 2);
      s.scale.setScalar(d.s * (0.4 + k * 1.1)); s.material.opacity = Math.min(1, tt * 3) * 0.3 * (1 - ramp(dt, 10, 22)); } }
  // light rays bursting from the egg (screen-space streak sprites)
  const rays = [];
  for (let k = 0; k < 14; k++) { const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: streakTex, color: k % 3 ? '#ffe6a0' : '#e0b0ff', transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, opacity: 0, depthTest: false }));
    s.material.rotation = k / 14 * PI * 2 + (k % 2) * 0.1; s.userData = { len: 9 + (k * 37 % 7) * 2.2, ph: k * 1.3 }; s.renderOrder = 9; egg.add(s); rays.push(s); }

  // ---- the scripted bursts ----
  const pinkM = new THREE.MeshStandardMaterial({ color: '#ff5fd2', emissive: '#ff5fd2', emissiveIntensity: 0.4, roughness: 0.5 });
  const capChunks = pool(new THREE.DodecahedronGeometry(1, 0), pinkM, 200, true);
  world.SMASH.forEach(s => { const t0 = BT.smash + s.k * 0.42, p = s.g.position; const h = s.g.userData.cap.position.y;
    puff(t0, [p.x, 1, p.z], 6, { size: [4, 8], rise: 2, spread: 6, life: 2.5, col: '#b8a0b8', op: 0.5 });
    puff(t0 + 0.7, [p.x + s.axis.z * h * 0.8, 2, p.z - s.axis.x * h * 0.8], 8, { size: [5, 10], rise: 2, spread: 8, life: 3, col: '#e8a0e0', op: 0.45 });
    burst(rocks, t0, [p.x, 1.5, p.z], 10, { sp: 6, up: 6, s: [0.3, 0.7], floor: groundY(p.x, p.z) + 0.2, life: 4 }); });
  burst(capChunks, BT.pop, [BIGM.x, BIGM.h, BIGM.z], 70, { sp: 16, up: 10, s: [0.4, 1.6], floor: groundY(BIGM.x, BIGM.z) + 0.3, life: 6, g: 18 });
  burst(shards, BT.pop, [BIGM.x, BIGM.h, BIGM.z], 60, { sp: 20, up: 12, s: [0.15, 0.4], life: 3, g: 6 });
  { const bp = v3(BUMP.x, 9, BUMP.z); burst(rocks, BT.bump, [bp.x, bp.y, bp.z], 40, { sp: 12, up: 10, s: [0.3, 1.0], floor: groundY(bp.x, bp.z) + 0.2, life: 4 }); burst(shards, BT.bump, [bp.x, bp.y + 3, bp.z], 40, { sp: 14, up: 10, s: [0.15, 0.4], life: 3, g: 20 });
    puff(BT.bump, [bp.x, 4, bp.z], 12, { size: [6, 12], rise: 3, spread: 10, life: 3, col: '#c0a8c8', op: 0.5 }); }
  const spray = pool(new THREE.IcosahedronGeometry(1, 0), new THREE.MeshBasicMaterial({ color: new THREE.Color('#8fe6ff').multiplyScalar(1.6), transparent: true, opacity: 0.8 }), 900);
  const ripples = [];
  const splashAt = (t0, x, z, n, { sp = 6, up = 8, s = [0.1, 0.3], amp = 1 } = {}) => { burst(spray, t0, [x, LAKE.y, z], n, { sp, up, s, life: 2.2, floor: LAKE.y - 0.3, g: 26 }); ripples.push([x, z, t0, amp]); };
  { const b = boatAt(BT.push); splashAt(BT.push, b.x, b.z + 3, 40, { sp: 4, up: 5 }); }
  for (let t0 = BT.push + 0.8; t0 < BT.half + 2.2; t0 += 2 * PI / 4.2) for (const s of [-1, 1]) { const b = boatAt(t0); splashAt(t0, b.x + s * 6.4, b.z + 0.4, 6, { sp: 2, up: 3, s: [0.06, 0.16], amp: 0.4 }); }
  for (let t0 = BT.row; t0 < BT.shore - 0.6; t0 += 2 * PI / 7) for (const s of [-1, 1]) { const b = boatAt(t0); splashAt(t0, b.x + s * 6.4, b.z + 0.4, 10, { sp: 3, up: 4, s: [0.06, 0.18], amp: 0.5 }); }
  { const f = fishAt(BT.ball); const bp = v3(f.x, 0, f.z + 13.2 * 1.05); splashAt(BT.ball - 0.4, bp.x, bp.z, 30, { sp: 3, up: 6, amp: 0.6 }); }
  splashAt(BT.mouth + 0.2, FB.x, FB.z + 6, 220, { sp: 14, up: 18, s: [0.15, 0.5], amp: 2 });
  splashAt(BT.mouth + 0.6, FB.x - 6, FB.z, 80, { sp: 10, up: 10, s: [0.12, 0.4], amp: 1 });
  splashAt(BT.throwL + 1.2, LANT1.x, LANT1.z, 40, { sp: 4, up: 6, amp: 0.8 });
  splashAt(BT.bite, LANT1.x, LANT1.z, 260, { sp: 16, up: 20, s: [0.15, 0.55], amp: 2 });
  splashAt(BT.sank + 0.6, LANT1.x, LANT1.z, 60, { sp: 8, up: 6, amp: 1 });
  // the giant fish surfacing throws water up its sides
  const bubbleL = []; for (let k = 0; k < 80; k++) bubbleL.push({ t0: BT.sank + R() * 3, x: LANT1.x + (R() - 0.5) * 14, z: LANT1.z + (R() - 0.5) * 14 });
  puff(BT.mouth + 0.2, [FB.x, LAKE.y + 2, FB.z + 4], 14, { size: [6, 12], rise: 4, spread: 12, life: 3, col: '#bfe6ff', op: 0.35 });
  puff(BT.bite, [LANT1.x, LAKE.y + 2, LANT1.z], 14, { size: [6, 12], rise: 4, spread: 12, life: 3, col: '#bfe6ff', op: 0.35 });

  function update(t, { set = 'cave' } = {}) {
    eggU.time.value = t;
    updateBoat(t); const fo = updateFish(t); updateRock(t); updateCloud(t);
    for (const m of [rocks, shards, sparks, pebbles, capChunks, spray]) updatePool(m, t);
    updatePuffs(t);
    // the thrown lantern
    const la = lanternAt(t), gone = t > BT.bite - 0.05;
    flyLantern.visible = !!la && !gone; flyHalo.visible = flyLantern.visible; flyLight.intensity = flyLantern.visible ? 160 : 0;
    if (la && !gone) { flyLantern.position.copy(la.p).add(v3(0, 1.4, 0)); flyLantern.rotation.set(la.landed ? Math.sin(t * 2) * 0.1 : t * 6, 0, la.landed ? Math.cos(t * 1.7) * 0.1 : t * 4); flyHalo.position.copy(la.p).add(v3(0, 0.3, 0)); flyLight.position.copy(la.p).add(v3(0, 2, 0)); }
    // ripples on the lake: the 8 newest
    const live = ripples.filter(r => t - r[2] > 0 && t - r[2] < 3).slice(-8);
    world.waterU.splashes.value.forEach((v, i) => { const r = live[i]; if (r) v.set(r[0], r[1], r[2], r[3]); else v.set(0, 0, -99, 0); });
    if (fo.vis) { fish.userData.ball.getWorldPosition(TV); world.waterU.lureP.value.copy(TV); world.waterU.lureK.value = fo.lure * clamp01(1 - Math.abs(TV.y - LAKE.y) / 25); } else world.waterU.lureK.value = 0;
    // light rays from the egg
    const rk = ramp(t, BT.bright - 0.2, BT.bright + 0.6) * (1 - ramp(t, BT.look - 0.5, BT.look + 0.3) * 0.75);
    rays.forEach((s, i) => { const d = s.userData, w = 0.6 + 0.4 * Math.sin(t * 3 + d.ph); s.material.opacity = rk * w * 0.8; s.scale.set(0.5 + rk * 0.4, d.len * (0.3 + rk) * w, 1); s.position.set(0, 0, 0.5); s.material.rotation += 0; });
    crackLine.visible = t > BT.crack; const ck = ramp(t, BT.crack, BT.crack + 0.25); crackLine.scale.setScalar(0.4 + ck * 0.6); crackM.opacity = ck;
    crackGlow.material.opacity = ck * (0.6 + 0.4 * Math.sin(t * 6)) * (1 + ramp(t, BT.push2, BT.bright) * 1.5);
    const cl = ease.out(ramp(t, BT.push2 + 0.3, BT.claw + 0.4)); claw.visible = cl > 0.01; claw.scale.setScalar(Math.max(0.01, cl)); claw.position.z = 0.75 + cl * 0.35;
    claw.rotation.x = Math.sin(t * 7) * 0.08 * cl;
  }
  return { update, egg, eggU, eggLight, eggHalo, eggShellM, beatAt, niche, bag, bagM, bagGlow, bagLight, bulge, strap, pickaxe, knife, handLantern,
    boat, boatAt, boatPhase, rowK, oars, fish, fishAt, BH, FB, LANT0, LANT1, wrap, wrapM, wrapRays, crackLine, claw, cloud, onEgg, flyLantern, flyLight, flyHalo };
}
