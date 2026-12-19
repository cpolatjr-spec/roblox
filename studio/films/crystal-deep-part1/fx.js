// Props and effects for "Crystal Deep, part 1": the drill machine (an iron worm with a spinning drill for a head),
// the rope bridge over the lava canal, the warm crystal (egg), the hero's bag, pickaxes, the knife, the house that
// splits in half, and deterministic particle pools (rocks, crystal shards, planks, sparks, lava blobs, steam, pebbles).
import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { rnd, noise3, lerp, clamp01, ramp, ease, v3, CANAL, BRIDGE, TOWER } from './util.js';

const PI = Math.PI, up = new THREE.Vector3(0, 1, 0);

export function buildFx({ scene, world, tm, std, glowTex, softTex, BT }) {
  const G = new THREE.Group(); scene.add(G);
  const mesh = (g, m, parent = G, x = 0, y = 0, z = 0, cast = true) => { const o = new THREE.Mesh(g, m); o.position.set(x, y, z); o.castShadow = cast; o.receiveShadow = true; parent.add(o); return o; };

  // ======================= the drill machine =======================
  const heat = { value: 0 };
  const ironM = tm('rock', '#5a5a64'); ironM.metalness = 0.85; ironM.roughness = 0.5; ironM.normalScale.setScalar(0.35);
  const ironDk = std('#2a2a30', { metalness: 0.9, roughness: 0.45 });
  const brassM = std('#b8862e', { metalness: 1, roughness: 0.3 });
  const hotM = [ironM, ironDk, brassM];
  hotM.forEach(m => { m.emissive = new THREE.Color('#ff2a00'); m.emissiveIntensity = 0; });
  const ventM = new THREE.MeshBasicMaterial({ color: new THREE.Color('#ff7a1a').multiplyScalar(2.2), toneMapped: false });
  const lampM = new THREE.MeshBasicMaterial({ color: new THREE.Color('#fff2c0').multiplyScalar(3), toneMapped: false });
  const SEG = 5.4, NSEG = 12, RAD = 4.3;
  const drill = new THREE.Group(); G.add(drill);
  const segs = [];
  for (let i = 0; i < NSEG; i++) {
    const g = new THREE.Group(); drill.add(g); const r = RAD * (i < NSEG - 3 ? 1 : 1 - (i - NSEG + 4) * 0.16);
    const body = new THREE.CylinderGeometry(r, r, SEG * 0.78, 24, 1); body.rotateX(PI / 2); mesh(body, ironM, g);
    for (const z of [-SEG * 0.39, SEG * 0.39]) { const ring = new THREE.TorusGeometry(r + 0.05, 0.32, 6, 28); mesh(ring, ironDk, g, 0, 0, z, false);
      for (let k = 0; k < 16; k++) { const a = k / 16 * 2 * PI; mesh(new THREE.SphereGeometry(0.16, 6, 4), brassM, g, Math.cos(a) * (r + 0.32), Math.sin(a) * (r + 0.32), z, false); } }
    const joint = new THREE.CylinderGeometry(r * 0.82, r * 0.82, SEG * 0.3, 18, 1, true); joint.rotateX(PI / 2); mesh(joint, ironDk, g, 0, 0, -SEG * 0.5, false);
    for (let k = 0; k < 5; k++) { const a = PI / 2 + (k - 2) * 0.42; const pl = mesh(new THREE.BoxGeometry(2.0, 0.35, SEG * 0.6), ironM, g, Math.cos(a) * (r + 0.15), Math.sin(a) * (r + 0.15), 0); pl.rotation.z = a - PI / 2; }
    for (const s of [-1, 1]) { const v = mesh(new THREE.BoxGeometry(0.2, 1.4, 2.6), ventM, g, s * (r + 0.02), -0.4, 0, false); v.userData.vent = true;
      for (let k = 0; k < 3; k++) mesh(new THREE.BoxGeometry(0.28, 0.18, 2.8), ironDk, g, s * (r + 0.06), -0.95 + k * 0.5, 0, false); }
    if (i === 1 || i === 3) for (const s of [-1, 1]) { mesh(new THREE.CylinderGeometry(0.45, 0.55, 2.6, 10), ironDk, g, s * 1.6, r + 1.0, 0.6); mesh(new THREE.TorusGeometry(0.5, 0.12, 5, 12).rotateX(PI / 2), brassM, g, s * 1.6, r + 2.3, 0.6, false); }
    // stubby iron legs along the belly that paddle as it moves
    const legs = []; for (const s of [-1, 1]) { const lg = new THREE.Group(); lg.position.set(s * r * 0.85, -r * 0.55, 0); g.add(lg); mesh(new THREE.BoxGeometry(0.7, 2.6, 0.9), ironDk, lg, s * 0.3, -1.2, 0); mesh(new THREE.BoxGeometry(1.1, 0.4, 1.5), ironM, lg, s * 0.4, -2.5, 0.2); legs.push(lg); }
    g.userData = { legs, r }; segs.push(g);
  }
  // the head: a collar with teeth, two lamps, and the spinning drill
  const head = new THREE.Group(); drill.add(head);
  { const col = new THREE.CylinderGeometry(RAD + 0.6, RAD + 0.2, 2.4, 28); col.rotateX(PI / 2); mesh(col, ironM, head, 0, 0, 0.6);
    for (let k = 0; k < 20; k++) { const a = k / 20 * 2 * PI; const tooth = mesh(new THREE.ConeGeometry(0.45, 1.4, 4), ironDk, head, Math.cos(a) * (RAD + 0.7), Math.sin(a) * (RAD + 0.7), 1.0, false); tooth.rotation.set(PI / 2, 0, 0); tooth.position.z = 1.6; }
    for (const s of [-1, 1]) { mesh(new THREE.CylinderGeometry(0.75, 0.75, 0.6, 16).rotateX(PI / 2), brassM, head, s * 2.6, 2.4, 1.9, false); mesh(new THREE.CircleGeometry(0.6, 16), lampM, head, s * 2.6, 2.4, 2.22, false); } }
  const bit = new THREE.Group(); bit.position.z = 2.0; head.add(bit);
  { const cone = new THREE.ConeGeometry(RAD, 8, 24, 6); cone.rotateX(PI / 2); cone.translate(0, 0, 4); mesh(cone, ironM, bit);
    const pts = []; for (let i = 0; i <= 120; i++) { const u = i / 120, a = u * 2 * PI * 4.5, rr = RAD * (1 - u) + 0.25; pts.push(v3(Math.cos(a) * rr, Math.sin(a) * rr, u * 8)); }
    for (const ph of [0, PI]) { const pp = pts.map(p => p.clone().applyAxisAngle(v3(0, 0, 1), ph)); mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pp), 160, 0.42, 6), brassM, bit, 0, 0, 0, false); }
    mesh(new THREE.ConeGeometry(0.6, 1.6, 8).rotateX(PI / 2), ironDk, bit, 0, 0, 8.4, false); }
  const drillLamp = new THREE.SpotLight('#fff0c8', 0, 120, 0.5, 0.5, 1.2); drillLamp.position.set(0, 7, -1); head.add(drillLamp); const lampTgt = new THREE.Object3D(); lampTgt.position.set(0, 0, 40); head.add(lampTgt); drillLamp.target = lampTgt;
  const drillGlow = new THREE.PointLight('#ff6a20', 0, 40, 1.5); drillGlow.position.set(0, 0, 4); head.add(drillGlow);
  // the path the drill follows, and its head's arc length over time
  const DP = new THREE.CatmullRomCurve3([v3(0, -40, -128), v3(0, -12, -120), v3(0, 4.4, -104), v3(-2, 4.4, -70), v3(-3, 4.4, -32), v3(-2, 4.4, -12), v3(4, 4.4, 8),
    v3(16, 4.4, 26), v3(26, 4.4, 37), v3(40, 4.4, 30), v3(52, 4.4, 22), v3(58, 3, 20), v3(63, -16, 20), v3(66, -36, 22), v3(65.5, -24, 25.2), v3(66, -11, 25.5), v3(68.5, -7.2, 25.5)], false, 'centripetal', 0.5);
  const DL = DP.getLength(), DPN = 1200, dpPts = DP.getSpacedPoints(DPN);
  const sOf = p => { let best = 0, bd = 1e9; dpPts.forEach((q, i) => { const d = q.distanceToSquared(p); if (d < bd) { bd = d; best = i; } }); return best / DPN * DL; };
  const S = { door: sOf(v3(0, 4.4, -101)), market: sOf(v3(-2, 4.4, -12)), house: sOf(v3(12, 4.4, 20)) + 4, river: sOf(v3(24, 4.4, 35)), behind: sOf(v3(36, 4.4, 33)), cutP: sOf(v3(46, 4.4, 26)), near: sOf(v3(52, 4.4, 22)),
    edge: sOf(v3(58, 3, 20)), lava: sOf(v3(63, -22, 20)), bottom: sOf(v3(66, -36, 22)), surf: sOf(v3(65.5, -24, 25.2)), up: sOf(v3(66, -11, 25.5)), end: DL };
  const DK = [[-1, 0], [BT.burst - 0.6, S.door - 9], [BT.burst + 0.5, S.door + 1], [BT.tore + 0.2, S.market], [BT.split, S.house], [BT.fish, S.river], [BT.behind, S.behind],
    [BT.cut, S.cutP], [BT.plunge, S.near], [BT.smash, S.lava + 1], [BT.smash + 2.2, S.bottom + 4], [BT.spin - 0.2, S.bottom + 4], [BT.climb, S.up], [BT.drillHit - 0.7, S.up + 0.6],
    [BT.drillHit, S.end - 0.6], [BT.follow + 0.8, S.end - 0.6], [BT.follow + 2.6, S.up + 0.4], [999, S.up + 0.4]];
  const headS = t => { let i = 0; while (i < DK.length - 2 && DK[i + 1][0] <= t) i++; const [t0, s0] = DK[i], [t1, s1] = DK[i + 1]; const k = clamp01((t - t0) / (t1 - t0)); return lerp(s0, s1, k); };
  const headV = t => (headS(t + 0.05) - headS(t - 0.05)) / 0.1;
  const _m = new THREE.Matrix4(), _p = new THREE.Vector3(), _t = new THREE.Vector3(), _q = new THREE.Quaternion();
  function placeAlong(obj, s, roll = 0) {
    const u = clamp01(s / DL); DP.getPointAt(u, _p); DP.getTangentAt(u, _t);
    if (s > DL) _p.addScaledVector(_t, s - DL);
    obj.position.copy(_p);
    const upHint = Math.abs(_t.y) > 0.95 ? v3(1, 0, 0) : up;
    _m.lookAt(v3(0, 0, 0), _t.clone().negate(), upHint); obj.quaternion.setFromRotationMatrix(_m);
    if (roll) obj.rotateZ(roll);
    return _p;
  }
  function updateDrill(t, show) {
    const s = headS(t), v = headV(t);
    drill.visible = show && t > BT.burst - 0.8;
    if (!drill.visible) return;
    const wob = Math.sin(t * 2.2) * 0.04;
    placeAlong(head, s, wob);
    head.visible = true;
    segs.forEach((g, i) => { const si = s - 1.2 - (i + 0.5) * SEG; placeAlong(g, si, Math.sin(t * 2.2 - i * 0.5) * 0.05); g.visible = si > S.door - 30;
      for (const [k, lg] of g.userData.legs.entries()) lg.rotation.x = Math.sin(t * 9 + i * 0.9 + k * PI) * 0.5 * Math.min(1, Math.abs(v) / 6); });
    const spin = t < BT.smash ? 1 : t < BT.spin ? 0.05 : 1.2;
    bit.rotation.z = t * 14 * spin;
    const hot = clamp01(ramp(t, BT.smash + 0.5, BT.spin) * 1.0) * (1 - 0.35 * ramp(t, BT.follow, BT.follow + 8));
    hotM.forEach(m => m.emissiveIntensity = hot * 1.4);
    heat.value = hot;
    drillLamp.intensity = t > BT.smash && t < BT.spin ? 0 : 400; drillGlow.intensity = hot * 300;
  }
  const headTip = (out = v3()) => { bit.updateWorldMatrix(true, false); return bit.localToWorld(out.set(0, 0, 8.6)); };

  // ======================= the rope bridge (pivots at the far wall when it is cut) =======================
  const PIV = v3(CANAL.x1 - 0.5, 0.15, BRIDGE.z), BL = PIV.x - (CANAL.x0 - 1.2);
  const bridge = new THREE.Group(); bridge.position.copy(PIV); G.add(bridge);
  const woodM = tm('wood', '#9a6a3e'), ropeM = std('#6e5638', { roughness: 0.9 });
  const planks = [];
  { const r = rnd(5); const n = Math.round(BL / 0.72);
    for (let i = 0; i < n; i++) { const d = (i + 0.5) / n * BL, o = mesh(new THREE.BoxGeometry(0.62, 0.14, BRIDGE.w), woodM, bridge, -d, -0.35 * Math.sin(PI * d / BL), 0); o.rotation.set((r() - 0.5) * 0.05, (r() - 0.5) * 0.08, 0); planks.push(o); }
    for (const s of [-1, 1]) for (const hgt of [0, 1.15]) { const pts = []; for (let i = 0; i <= 16; i++) { const d = i / 16 * BL; pts.push(v3(-d, hgt - (hgt ? 0.25 : 0.38) * Math.sin(PI * d / BL), s * (BRIDGE.w / 2 + 0.05))); }
      mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), 24, hgt ? 0.07 : 0.09, 5), ropeM, bridge, 0, 0, 0, false); }
    for (let i = 0; i <= 10; i++) for (const s of [-1, 1]) { const d = i / 10 * BL; mesh(new THREE.CylinderGeometry(0.03, 0.03, 1.15, 4), ropeM, bridge, -d, 0.55 - 0.3 * Math.sin(PI * d / BL), s * (BRIDGE.w / 2 + 0.05), false); } }
  // the cut rope ends at the near posts (short stubs that drop when cut)
  const stubs = []; for (const s of [-1, 1]) for (const hgt of [0, 1.15]) { const o = mesh(new THREE.CylinderGeometry(0.07, 0.07, 1.2, 5).rotateZ(PI / 2), ropeM, G, CANAL.x0 - 1.0 + 0.6, hgt + 0.2, BRIDGE.z + s * (BRIDGE.w / 2 + 0.05), false); stubs.push(o); }
  function bridgeAngle(t) {
    if (t < BT.drop) return 0;
    const fall = ramp(t, BT.drop, BT.slam);
    if (t < BT.slam) return PI / 2 * ease.in(fall) * 0.98;
    const d = t - BT.slam; return PI / 2 * 0.98 - Math.abs(Math.sin(d * 7)) * Math.exp(-d * 4) * 0.18;
  }
  function updateBridge(t) {
    const a = bridgeAngle(t); bridge.rotation.z = a;
    const cutK = ramp(t, BT.cut - 0.05, BT.cut + 0.1);
    stubs.forEach((s, i) => { s.rotation.z = cutK * (1.3 + i * 0.1); s.position.y = (i % 2 ? 1.35 : 0.2) - cutK * 0.4; });
    // planks rattle while it falls
    if (t > BT.drop && t < BT.slam + 1.2) planks.forEach((p, i) => { p.rotation.x = Math.sin(t * 30 + i) * 0.06; });
  }
  // grip point on the bridge (side s = -1/1, distance d from the pivot) in world coordinates
  const gripAt = (d, s, out = v3()) => { bridge.updateWorldMatrix(true, false); return bridge.localToWorld(out.set(-d, 1.15, s * (BRIDGE.w / 2 - 0.1))); };
  const deckAt = (d, out = v3()) => { bridge.updateWorldMatrix(true, false); return bridge.localToWorld(out.set(-d, 0.1 - 0.35 * Math.sin(PI * d / BL), 0)); };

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
          c *= (0.8 + beat * 1.4) * glow; gl_FragColor = vec4(c, 1.); }` }));
    core.renderOrder = 4; egg.add(core);
    // small facets / growths
    const r = rnd(33); for (let k = 0; k < 7; k++) { const a = r() * 6.28, e = (r() - 0.5) * 1.6; const c = mesh(new THREE.OctahedronGeometry(0.22 + r() * 0.12, 0), eggShellM, egg, Math.cos(a) * Math.cos(e) * 0.95, Math.sin(e) * 1.2, Math.sin(a) * Math.cos(e) * 0.95, false); c.scale.y = 1.8; c.lookAt(c.position.clone().multiplyScalar(3)); } }
  const eggHalo = new THREE.Sprite(new THREE.SpriteMaterial({ map: glowTex, color: '#c070ff', transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, opacity: 0.8 })); eggHalo.scale.setScalar(5); egg.add(eggHalo);
  const eggLight = new THREE.PointLight('#c070ff', 0, 18, 1.6); egg.add(eggLight);
  egg.scale.setScalar(0.78);
  const beatAt = (t, beats) => beats.reduce((m, b) => Math.max(m, Math.exp(-Math.max(0, t - b) * 7) * (t >= b ? 1 : 0)), 0);
  // the rock niche the egg sits in (in the tunnel wall)
  const niche = new THREE.Group(); G.add(niche);
  { const r = rnd(61), rm = tm('rock', '#9a7a6a'); const E = world.egglet;
    for (let k = 0; k < 14; k++) { const a = k / 14 * 2 * PI, o = mesh(new THREE.DodecahedronGeometry(0.5 + r() * 0.5, 1), rm, niche, E.x - 0.6 - r() * 0.3, E.y + Math.sin(a) * 1.25, E.z + Math.cos(a) * 1.15); o.scale.set(0.8, 1, 1); o.rotation.set(r() * 3, r() * 3, 0); }
    const back = mesh(new THREE.SphereGeometry(1.6, 16, 12), rm, niche, E.x - 1.4, E.y, E.z); back.scale.set(0.6, 1.1, 1.1); }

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

  // ======================= the house that splits in half =======================
  const SH = { r: 4.4, h: 11 };
  { const u = sOf(v3(12, 4.4, 20)) / DL, p = DP.getPointAt(u), tg = DP.getTangentAt(u); SH.x = p.x; SH.z = p.z; SH.ry = Math.atan2(tg.x, tg.z); }
  const split = new THREE.Group(); split.position.set(SH.x, 0, SH.z); split.rotation.y = SH.ry; G.add(split);
  const halves = [];
  { const plasterM = tm('plaster', '#efe2cc'), capM = new THREE.MeshStandardMaterial({ color: '#ff5fd2', roughness: 0.5, emissive: '#ff5fd2', emissiveIntensity: 0.18 });
    const inM = new THREE.MeshStandardMaterial({ color: '#7a5a40', roughness: 0.9 }), winM = new THREE.MeshBasicMaterial({ color: new THREE.Color('#ffc46a').multiplyScalar(1.7) });
    const darkWood = tm('wood', '#5a3a22');
    for (const s of [-1, 1]) { const hg = new THREE.Group(); split.add(hg);
      const piv = new THREE.Group(); piv.position.x = s * SH.r * 1.05; hg.add(piv);    // pivot at the outer base edge
      const inner = new THREE.Group(); inner.position.x = -s * SH.r * 1.05; piv.add(inner);
      const b = new THREE.CylinderGeometry(SH.r * 0.92, SH.r * 1.05, SH.h, 24, 4, true, s > 0 ? -PI / 2 + PI : -PI / 2, PI); b.translate(0, SH.h / 2, 0);
      { const p = b.attributes.position, uv = b.attributes.uv; for (let i = 0; i < p.count; i++) { const a = Math.atan2(p.getZ(i), p.getX(i)); uv.setXY(i, a * SH.r, p.getY(i)); } }
      mesh(b, plasterM, inner); mesh(b.clone(), new THREE.MeshStandardMaterial({ color: '#8a6a50', side: THREE.BackSide }), inner);
      const cut = new THREE.PlaneGeometry(SH.r * 2, SH.h); cut.translate(0, SH.h / 2, 0); const co = mesh(cut, inM, inner, 0, 0, 0); co.rotation.y = PI / 2; co.scale.x = 0.001;  // hidden; edges read as plaster
      for (let k = 0; k < 3; k++) mesh(new THREE.BoxGeometry(SH.r * 1.8, 0.3, 0.12), darkWood, inner, s * 0.05, 3 + k * 3, 0).scale.x = 0.5;
      const cp = []; for (let i = 0; i <= 16; i++) { const a = i / 16 * PI / 2; cp.push(new THREE.Vector2(Math.max(0.01, SH.r * 1.75 * Math.cos(a)), SH.r * 1.2 * Math.sin(a) - 0.4)); }
      const cap = new THREE.LatheGeometry(cp, 16, s > 0 ? 0 : PI, PI); mesh(cap, new THREE.MeshStandardMaterial({ color: '#ff5fd2', roughness: 0.5, emissive: '#ff5fd2', emissiveIntensity: 0.18, side: THREE.DoubleSide }), inner, 0, SH.h, 0);
      for (let k = 0; k < 2; k++) { const a = (s > 0 ? 0.2 : PI - 0.2) + k * 0.7 * s, wi = mesh(new THREE.CircleGeometry(0.6, 14), winM, inner, Math.cos(a) * SH.r * 1.0, 4 + k * 3, Math.sin(a) * SH.r * 1.0, false); wi.rotation.y = PI / 2 - a; }
      halves.push({ hg, piv, s }); } }
  function updateSplit(t) { const k = ease.out(ramp(t, BT.split - 0.15, BT.split + 1.3)); halves.forEach(({ piv, s }) => { piv.rotation.z = -s * k * 1.15; piv.position.y = 0; }); }

  // ======================= particles =======================
  const R = rnd(808);
  function pool(geom, mat, cap, cast = false) { const m = new THREE.InstancedMesh(geom, mat, cap); m.count = 0; m.frustumCulled = false; m.castShadow = cast; m.userData.list = []; G.add(m); return m; }
  const rockG = new THREE.DodecahedronGeometry(1, 0);
  const rocks = pool(rockG, tm('rock', '#7a6a70'), 900, true);
  const shardM = new THREE.MeshBasicMaterial({ color: new THREE.Color('#c080ff').multiplyScalar(1.8) });
  const shards = pool(new THREE.OctahedronGeometry(1, 0), shardM, 400);
  const wood = pool(new THREE.BoxGeometry(1, 1, 1), tm('wood', '#9a6a3e'), 500, true);
  const sparkM = new THREE.MeshBasicMaterial({ color: new THREE.Color('#ffc060').multiplyScalar(3), toneMapped: false });
  const sparks = pool(new THREE.BoxGeometry(0.05, 0.05, 1), sparkM, 1400);
  const blobM = new THREE.MeshBasicMaterial({ color: new THREE.Color('#ff7a1a').multiplyScalar(2.6), toneMapped: false });
  const blobs = pool(new THREE.SphereGeometry(1, 8, 6), blobM, 500);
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

  // ---- the scripted bursts ----
  const doorW = v3(TOWER.x, 6, TOWER.z + world.doorZ + 1);
  burst(rocks, BT.burst, [doorW.x, 5, doorW.z], 70, { sp: 16, up: 14, s: [0.4, 1.4], floor: 0.3, life: 8 });
  burst(shards, BT.burst, [doorW.x, 6, doorW.z], 140, { sp: 18, up: 16, s: [0.2, 0.6], floor: 0.2, life: 6 });
  puff(BT.burst, [doorW.x, 4, doorW.z + 4], 22, { size: [6, 14], rise: 5, spread: 14, life: 4, col: '#b8a8c8', op: 0.55 });
  // the pickaxe strikes the warm crystal: sparks and rock dust in the tunnel
  { const E = world.egglet; burst(sparks, BT.hit, [E.x + 0.8, E.y, E.z], 120, { sp: 8, up: 4, s: [0.03, 0.05], life: 0.9, g: 20, stretch: true, dir: [5, 3, 0] });
    burst(rocks, BT.hit, [E.x + 0.6, E.y, E.z], 22, { sp: 3, up: 3, s: [0.05, 0.16], floor: 0.05, life: 3, dir: [2.5, 2, 0] }); puff(BT.hit, [E.x + 1, E.y, E.z], 6, { size: [1, 2.5], rise: 0.6, spread: 1.4, life: 2.4, col: '#b89888', op: 0.5 }); }
  // market stalls / crates fly when the drill passes
  { const sm = headS; const near = (x, z) => { for (let tt = BT.burst; tt < BT.behind; tt += 0.05) { const s = headS(tt), u = clamp01(s / DL), p = DP.getPointAt(u); if (Math.hypot(p.x - x, p.z - z) < 7) return tt; } return null; };
    world.STALLS.forEach(st => { const th = near(st.x, st.z); if (th === null) return; st.hitT = th; burst(wood, th, [st.x, 1.5, st.z], 16, { sp: 10, up: 12, s: [0.3, 0.9], floor: 0.3, life: 6 }); burst(shards, th, [st.x, 1.5, st.z], 12, { sp: 8, up: 9, s: [0.12, 0.25], floor: 0.15, life: 5 });
      puff(th, [st.x, 1, st.z], 5, { size: [3, 6], rise: 3, spread: 5, life: 2.5 });
      const dx = st.x - 0, away = v3(st.x - DP.getPointAt(clamp01(headS(th) / DL)).x, 0, st.z - DP.getPointAt(clamp01(headS(th) / DL)).z).normalize(); st.vel.set(away.x * 10, 11, away.z * 10); });
  }
  burst(rocks, BT.split, [SH.x, 2, SH.z], 24, { sp: 9, up: 8, s: [0.3, 0.8], floor: 0.3, life: 6 }); burst(wood, BT.split, [SH.x, 5, SH.z], 18, { sp: 9, up: 10, s: [0.2, 0.7], floor: 0.3, life: 6 });
  puff(BT.split, [SH.x, 2, SH.z], 10, { size: [5, 10], rise: 4, spread: 8, life: 3 });
  // the river crossing: splash
  { const P = DP.getPointAt(clamp01(S.river / DL)); burst(blobs, BT.fish - 0.2, [P.x, 0, P.z], 0, {});
    for (let k = 0; k < 26; k++) world.addJump(BT.fish - 0.4 + R() * 1.2, P.x + (R() - 0.5) * 18, P.z + (R() - 0.5) * 5, 3 + R() * 5, R() * 6.28, 1 + R() * 0.8); }
  const waterSpray = pool(new THREE.IcosahedronGeometry(1, 0), new THREE.MeshBasicMaterial({ color: new THREE.Color('#8fe6ff').multiplyScalar(1.6), transparent: true, opacity: 0.8 }), 300);
  { const P = DP.getPointAt(clamp01(S.river / DL)); burst(waterSpray, BT.fish - 0.5, [P.x, -0.5, P.z], 160, { sp: 8, up: 12, s: [0.12, 0.35], life: 2, floor: -1.2 }); }
  // lava: the plunge splash, steam explosion, sparks
  const LP = [65, CANAL.lavaY, 20];
  burst(blobs, BT.smash, LP, 220, { sp: 14, up: 26, s: [0.2, 0.8], floor: CANAL.lavaY, life: 4.5 });
  burst(sparks, BT.sparks - 0.3, [65, CANAL.lavaY + 2, 20], 420, { sp: 30, up: 30, s: [0.05, 0.09], life: 2.2, g: 10, stretch: true });
  puff(BT.smash + 0.3, [66, CANAL.lavaY + 6, 21], 70, { size: [10, 22], rise: 14, spread: 16, life: 6, col: '#e8e0ea', op: 0.6 });
  // the drill climbing out: lava drips off it
  burst(blobs, BT.spin, [66, CANAL.lavaY, 25], 90, { sp: 6, up: 14, s: [0.15, 0.5], floor: CANAL.lavaY, life: 3 });
  puff(BT.spin, [66, CANAL.lavaY + 4, 25], 18, { size: [6, 12], rise: 10, spread: 8, life: 4, col: '#d8d0dc', op: 0.45 });
  // the drill hits the rock: sparks + rocks + pebbles raining in the crack
  burst(sparks, BT.drillHit, [CANAL.x1 - 0.6, -7, 25.5], 520, { sp: 22, up: 6, s: [0.05, 0.08], life: 1.6, g: 14, stretch: true, dir: [-14, 4, 0] });
  for (let k = 1; k < 10; k++) burst(sparks, BT.drillHit + k * 0.45, [CANAL.x1 - 0.6, -7, 25.5], 60, { sp: 18, up: 6, s: [0.05, 0.08], life: 1.2, g: 14, stretch: true, dir: [-12, 3, 0] });
  burst(rocks, BT.drillHit, [CANAL.x1 - 1, -6, 25.5], 40, { sp: 10, up: 6, s: [0.3, 0.8], life: 4, dir: [-8, 4, 0] });
  { for (let k = 0; k < 140; k++) add(pebbles, { t0: BT.pebbles - 0.4 + R() * 3.5, p: v3(CANAL.x1 + 0.6 + R() * 6, -1.8, 24.6 + R() * 1.8), v: v3(0, -R() * 2, 0), s: 0.04 + R() * 0.09, life: 2, floor: -12 + 0.05, g: 30, spin: v3(R() * 9, R() * 9, 0) }); }
  puff(BT.drillHit, [CANAL.x1 + 2, -6, 25.5], 12, { size: [1.5, 3.5], rise: 0.5, spread: 2, life: 3, col: '#a89aa0', op: 0.4 });
  // the ground shakes: dust falling from the ceiling, a few stones
  for (let k = 0; k < 8; k++) puff(BT.shake + k * 0.35, [(R() - 0.5) * 80, 30 + R() * 40, (R() - 0.5) * 80], 2, { size: [10, 20], rise: -6, spread: 10, life: 4, col: '#9a8ea0', op: 0.25 });

  function update(t, { show = true, set = 'cave' } = {}) {
    eggU.time.value = t;
    updateDrill(t, show && set === 'cave');
    updateBridge(t); updateSplit(t);
    for (const m of [rocks, shards, wood, sparks, blobs, pebbles, waterSpray]) updatePool(m, t);
    updatePuffs(t);
    // stalls tumble away
    world.STALLS.forEach(st => { const dt = t - st.hitT; if (dt <= 0) { st.g.position.set(st.x, 0, st.z); st.g.rotation.set(0, st.yaw, 0); return; }
      const d = Math.min(dt, 1.4); st.g.position.set(st.x + st.vel.x * d, Math.max(0, st.vel.y * d - 15 * d * d), st.z + st.vel.z * d); st.g.rotation.set(st.spin.x * d, st.yaw + st.spin.y * d, st.spin.z * d); });
  }
  return { update, drill, head, bit, headTip, headS, DP, DL, S, bridge, gripAt, deckAt, BL, egg, eggU, eggLight, eggHalo, eggShellM, beatAt, niche, bag, bagM, bagGlow, bagLight, bulge, strap,
    pickaxe, knife, handLantern, split, SH, heat };
}
