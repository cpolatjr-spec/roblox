// Props and effects for "Crystal Deep, part 3: The Sky": the warm crystal that hatches, the crystal dragons (Shard, who
// grows from a hatchling to a mount, and their giant mother), thousands of baby dragons, the drill machine that is frozen
// in crystal and shatters, the Baron's crystal sword and coat, the egg wall of the tower, the floor that drops away,
// the hole in the cave ceiling and deterministic particle pools. Everything is computed from t only.
import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { rnd, noise3, lerp, clamp01, ramp, ease, bump, v3, TOWER, GATE, SKY, HOLE, DRILL, HATCH, groundY } from './util.js';

const PI = Math.PI, up = new THREE.Vector3(0, 1, 0);

export function buildFx({ scene, world, tm, std, glowTex, softTex, BT }) {
  const G = new THREE.Group(); scene.add(G);
  const mesh = (g, m, parent = G, x = 0, y = 0, z = 0, cast = true) => { const o = new THREE.Mesh(g, m); o.position.set(x, y, z); o.castShadow = cast; o.receiveShadow = true; parent.add(o); return o; };
  const facet = (g) => { g = g.toNonIndexed(); g.computeVertexNormals(); return g; };
  const beatAt = (t, beats) => beats.reduce((m, b) => Math.max(m, Math.exp(-Math.max(0, t - b) * 7) * (t >= b ? 1 : 0)), 0);

  // ======================= the warm crystal (the egg) =======================
  const egg = new THREE.Group(); G.add(egg);
  const eggU = { time: { value: 0 }, beat: { value: 0 }, glow: { value: 1.6 } };
  const eggShellM = new THREE.MeshPhysicalMaterial({ color: '#9a50e8', emissive: '#7a2ad0', emissiveIntensity: 0.8, roughness: 0.08, metalness: 0.05, transparent: true, opacity: 0.62, flatShading: true, side: THREE.DoubleSide, depthWrite: false });
  const eggCore = new THREE.Mesh(new THREE.SphereGeometry(0.78, 32, 24), new THREE.ShaderMaterial({ uniforms: eggU, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
    vertexShader: 'varying vec3 vP; varying vec3 vN; varying vec3 vV; void main(){ vP = position; vN = normalize(normalMatrix * normal); vec4 mv = modelViewMatrix * vec4(position,1.); vV = normalize(-mv.xyz); gl_Position = projectionMatrix * mv; }',
    fragmentShader: `uniform float time, beat, glow; varying vec3 vP; varying vec3 vN; varying vec3 vV;
      float h(vec3 p){ return fract(sin(dot(p, vec3(127.1,311.7,74.7)))*43758.5453); }
      float n(vec3 p){ vec3 i=floor(p), f=fract(p); f=f*f*(3.-2.*f); return mix(mix(mix(h(i),h(i+vec3(1,0,0)),f.x), mix(h(i+vec3(0,1,0)),h(i+vec3(1,1,0)),f.x), f.y), mix(mix(h(i+vec3(0,0,1)),h(i+vec3(1,0,1)),f.x), mix(h(i+vec3(0,1,1)),h(i+vec3(1,1,1)),f.x), f.y), f.z); }
      void main(){ float a = atan(vP.z, vP.x) + time * 0.8 + vP.y * 2.5; vec3 q = vec3(cos(a) * length(vP.xz), vP.y, sin(a) * length(vP.xz)) * 2.6;
        float s = n(q + time * 0.3) * 0.6 + n(q * 2.1 - time * 0.2) * 0.4; float sw = smoothstep(0.45, 0.8, s);
        float rim = pow(max(dot(vN, vV), 0.), 1.5);
        vec3 c = mix(vec3(0.55, 0.15, 0.9), vec3(1.0, 0.75, 0.25), sw) * (0.5 + sw * 1.6) * rim;
        c *= (0.7 + beat * 0.8) * glow; gl_FragColor = vec4(c, 1.); }` }));
  eggCore.renderOrder = 4; egg.add(eggCore);
  // the shell is built from 14 curved pieces (so it can fall apart)
  const shellPieces = [];
  { const r = rnd(33), NA = 7, NB = 2;
    for (let i = 0; i < NA; i++) for (let j = 0; j < NB; j++) {
      const a0 = i / NA * 2 * PI, a1 = (i + 1) / NA * 2 * PI, e0 = -PI / 2 + j * PI / NB, e1 = -PI / 2 + (j + 1) * PI / NB;
      const g = new THREE.SphereGeometry(1, 5, 4, a0, a1 - a0, PI / 2 - e1, e1 - e0); const p = g.attributes.position;
      for (let k = 0; k < p.count; k++) p.setY(k, p.getY(k) * 1.32);
      const gg = facet(g); const c = new THREE.Vector3(); gg.computeBoundingBox(); gg.boundingBox.getCenter(c); gg.translate(-c.x, -c.y, -c.z);
      const o = mesh(gg, eggShellM, egg, c.x, c.y, c.z, false); o.renderOrder = 5; o.userData = { c: c.clone(), spin: v3(r() - 0.5, r() - 0.5, r() - 0.5).multiplyScalar(8), v: c.clone().normalize().multiplyScalar(2 + r() * 2) }; shellPieces.push(o);
    }
    for (let k = 0; k < 7; k++) { const a = r() * 6.28, e = (r() - 0.5) * 1.6; const c = mesh(new THREE.OctahedronGeometry(0.22 + r() * 0.12, 0), eggShellM, egg, Math.cos(a) * Math.cos(e) * 0.95, Math.sin(e) * 1.2, Math.sin(a) * Math.cos(e) * 0.95, false); c.scale.y = 1.8; c.lookAt(c.position.clone().multiplyScalar(3)); c.userData = { c: c.position.clone(), spin: v3(3, 2, 1), v: c.position.clone().normalize().multiplyScalar(3) }; shellPieces.push(c); } }
  const crackM = new THREE.MeshBasicMaterial({ color: new THREE.Color('#ffd27a').multiplyScalar(3), toneMapped: false, transparent: true });
  { const pts = []; for (let i = 0; i <= 14; i++) { const y = 1.3 - i / 14 * 2.6, a = PI / 2 + (i % 2 ? 0.16 : -0.16); const rr = Math.sqrt(Math.max(0.02, 1 - (y / 1.32) ** 2)) * 1.02; pts.push(v3(Math.cos(a) * rr, y, Math.sin(a) * rr)); }
    const cl = mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts, false, 'catmullrom', 0), 60, 0.05, 5), crackM, egg, 0, 0, 0, false); egg.userData.crack = cl; }
  const eggHalo = new THREE.Sprite(new THREE.SpriteMaterial({ map: glowTex, color: '#c070ff', transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, opacity: 0.8 })); eggHalo.scale.setScalar(5); egg.add(eggHalo);
  const eggLight = new THREE.PointLight('#c070ff', 0, 18, 1.6); egg.add(eggLight);
  egg.scale.setScalar(0.78);
  function updateEgg(t) {
    const k = t - BT.shell;                              // the shell falls apart
    shellPieces.forEach(o => { const d = o.userData; if (k <= 0) { o.position.copy(d.c); o.rotation.set(0, 0, 0); o.visible = true; o.scale.setScalar(1); return; }
      const kk = Math.min(k, 1.6); o.position.copy(d.c).addScaledVector(d.v, kk * 0.9); o.position.y -= 4.5 * kk * kk; o.rotation.set(d.spin.x * kk, d.spin.y * kk, d.spin.z * kk); o.visible = k < 1.6; o.scale.setScalar(1 - kk / 2); });
    eggCore.visible = k < 0.35; eggCore.scale.setScalar(1 + ramp(k, 0, 0.35) * 0.4); egg.userData.crack.visible = k < 0.1;
    eggHalo.material.opacity = 0.8 * (1 - ramp(k, 0.1, 1.0));
  }

  // ======================= crystal dragons =======================
  // A dragon is a hierarchy of faceted crystal parts; +z is forward, scale 1 = the size of a horse (back at y ~ 3.3).
  const dragons = {};
  function makeDragon(name, { body = '#8c4ce0', glowCol = '#5a1aa8', wingCol = '#ffc860', eye = '#ffe27a', scale = 1 } = {}) {
    const D = new THREE.Group(); G.add(D);
    const bodyM = new THREE.MeshStandardMaterial({ color: body, emissive: glowCol, emissiveIntensity: 0.6, roughness: 0.22, metalness: 0.15, flatShading: true });
    const darkM = new THREE.MeshStandardMaterial({ color: new THREE.Color(body).multiplyScalar(0.55), emissive: glowCol, emissiveIntensity: 0.3, roughness: 0.3, metalness: 0.2, flatShading: true });
    const spikeM = new THREE.MeshStandardMaterial({ color: '#d6b0ff', emissive: '#a060ff', emissiveIntensity: 1.2, roughness: 0.1, flatShading: true });
    const eyeM = new THREE.MeshBasicMaterial({ color: new THREE.Color(eye).multiplyScalar(2.5), toneMapped: false });
    const veinM = new THREE.MeshBasicMaterial({ color: new THREE.Color(wingCol).multiplyScalar(0.9) });
    // wing membrane: gold light through purple crystal (a gradient with glowing veins)
    const wingTex = (() => { const c = document.createElement('canvas'); c.width = 256; c.height = 128; const g = c.getContext('2d');
      const gr = g.createLinearGradient(0, 0, 256, 0); gr.addColorStop(0, '#ffd070'); gr.addColorStop(0.45, '#ffb050'); gr.addColorStop(1, '#b060ff'); g.fillStyle = gr; g.fillRect(0, 0, 256, 128);
      g.strokeStyle = 'rgba(255,245,200,0.9)'; g.lineWidth = 3; for (let k = 0; k < 6; k++) { g.beginPath(); g.moveTo(0, 64); g.quadraticCurveTo(100, 64 + (k - 2.5) * 10, 256, (k + 0.5) * 21); g.stroke(); }
      const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t; })();
    const wingM = new THREE.MeshBasicMaterial({ map: wingTex, transparent: true, opacity: 0.82, side: THREE.DoubleSide, depthWrite: false, color: new THREE.Color(1.25, 1.15, 1.1) });
    const root = new THREE.Group(); D.add(root);                      // pose root (bob, roll, lying down)
    // torso: chest + belly + hips
    const torso = mesh(facet(new THREE.IcosahedronGeometry(1, 1)), bodyM, root, 0, 2.7, 0); torso.scale.set(1.15, 1.05, 2.3);
    const chest = mesh(facet(new THREE.IcosahedronGeometry(1, 1)), bodyM, root, 0, 2.95, 1.4); chest.scale.set(1.05, 1.1, 1.1);
    const belly = mesh(facet(new THREE.IcosahedronGeometry(1, 1)), darkM, root, 0, 2.2, 0.2); belly.scale.set(0.9, 0.7, 1.9);
    // spine spikes
    for (let k = 0; k < 7; k++) { const z = 1.6 - k * 0.6, s = 0.55 - Math.abs(k - 2.5) * 0.06; const sp = mesh(facet(new THREE.ConeGeometry(0.18 * s * 2, 0.8 * s * 2, 5)), spikeM, root, 0, 3.55 + Math.sin(k * 0.6) * 0.1, z, false); sp.rotation.x = -0.35; }
    // neck chain (4 links) + head
    const neck = []; let par = root, at = [0, 3.25, 2.1];
    for (let k = 0; k < 4; k++) { const j = new THREE.Group(); j.position.set(...at); par.add(j); const r0 = 0.55 - k * 0.06;
      const seg = mesh(facet(new THREE.CylinderGeometry(r0 * 0.85, r0, 0.8, 7)), bodyM, j, 0, 0.35, 0); seg.rotation.x = 0;
      mesh(facet(new THREE.ConeGeometry(0.14, 0.5, 5)), spikeM, j, 0, 0.4, -r0 * 0.75, false).rotation.x = -0.9;
      neck.push(j); par = j; at = [0, 0.72, 0]; }
    const head = new THREE.Group(); head.position.set(0, 0.75, 0); par.add(head);
    const skull = mesh(facet(new THREE.IcosahedronGeometry(0.62, 1)), bodyM, head, 0, 0.1, 0.15); skull.scale.set(1, 0.85, 1.15);
    const snout = mesh(facet(new THREE.BoxGeometry(0.7, 0.42, 1.1)), bodyM, head, 0, 0.02, 0.95);
    const nose = mesh(facet(new THREE.ConeGeometry(0.3, 0.5, 5)), bodyM, head, 0, 0.02, 1.6, false); nose.rotation.x = PI / 2;
    const jaw = new THREE.Group(); jaw.position.set(0, -0.22, 0.3); head.add(jaw);
    mesh(facet(new THREE.BoxGeometry(0.6, 0.2, 1.2)), darkM, jaw, 0, -0.05, 0.55);
    const mouthGlow = mesh(new THREE.BoxGeometry(0.42, 0.04, 0.9), new THREE.MeshBasicMaterial({ color: new THREE.Color('#ffd0ff').multiplyScalar(2), toneMapped: false }), head, 0, -0.18, 0.85, false);
    for (const s of [-1, 1]) {
      const e = mesh(new THREE.SphereGeometry(0.12, 10, 8), eyeM, head, s * 0.36, 0.25, 0.55, false); e.scale.set(0.8, 0.6, 1);
      const hornA = mesh(facet(new THREE.ConeGeometry(0.13, 1.1, 5)), spikeM, head, s * 0.3, 0.55, -0.25, false); hornA.rotation.set(-1.1, 0, -s * 0.25);
      const hornB = mesh(facet(new THREE.ConeGeometry(0.08, 0.6, 5)), spikeM, head, s * 0.5, 0.35, -0.05, false); hornB.rotation.set(-1.2, 0, -s * 0.7);
      mesh(facet(new THREE.ConeGeometry(0.07, 0.3, 4)), spikeM, head, s * 0.22, -0.15, 1.45, false).rotation.x = PI;
    }
    // tail chain (6 links) with a crystal spade
    const tail = []; par = root; at = [0, 2.75, -2.1];
    for (let k = 0; k < 6; k++) { const j = new THREE.Group(); j.position.set(...at); par.add(j); const r0 = 0.5 - k * 0.07;
      const seg = mesh(facet(new THREE.CylinderGeometry(r0 * 0.8, r0, 0.95, 6)), bodyM, j, 0, 0, -0.45); seg.rotation.x = PI / 2;
      if (k % 2 === 0) mesh(facet(new THREE.ConeGeometry(0.12, 0.45, 5)), spikeM, j, 0, r0 * 0.8, -0.4, false).rotation.x = -0.5;
      tail.push(j); par = j; at = [0, 0, -0.9]; }
    { const sp = mesh(facet(new THREE.OctahedronGeometry(0.5, 0)), spikeM, par, 0, 0, -0.5, false); sp.scale.set(1.0, 0.25, 1.4); }
    // legs: shoulder/hip pivots (thigh -> shin -> foot)
    const legs = [];
    for (const [x, z, front] of [[0.75, 1.3, 1], [-0.75, 1.3, 1], [0.8, -1.2, 0], [-0.8, -1.2, 0]]) {
      const hip = new THREE.Group(); hip.position.set(x, 2.5, z); root.add(hip);
      mesh(facet(new THREE.CylinderGeometry(0.32, 0.42, 1.3, 6)), bodyM, hip, 0, -0.55, 0);
      const knee = new THREE.Group(); knee.position.set(0, -1.2, 0); hip.add(knee);
      mesh(facet(new THREE.CylinderGeometry(0.2, 0.28, 1.1, 6)), darkM, knee, 0, -0.5, 0);
      const foot = mesh(facet(new THREE.BoxGeometry(0.42, 0.22, 0.65)), darkM, knee, 0, -1.08, 0.15);
      for (const c of [-0.13, 0, 0.13]) mesh(facet(new THREE.ConeGeometry(0.05, 0.22, 4)), spikeM, foot, c, -0.02, 0.36, false).rotation.x = PI / 2;
      legs.push({ hip, knee, front, side: Math.sign(x) }); }
    // wings: shoulder pivot -> arm (rib) + membrane; a fold (0) tucks them along the back
    const wings = [];
    for (const s of [1, -1]) {
      const sh = new THREE.Group(); sh.position.set(s * 0.75, 3.35, 0.9); root.add(sh);
      const arm = new THREE.Group(); sh.add(arm);
      const ribs = [[0, 0, 0], [s * 2.2, 0.9, 0.2], [s * 4.6, 0.3, -0.5], [s * 6.2, -0.4, -1.8]];
      for (let k = 0; k < 3; k++) { const a = v3(...ribs[k]), b = v3(...ribs[k + 1]); const L = a.distanceTo(b); const c = mesh(facet(new THREE.CylinderGeometry(0.09, 0.14, L, 5)), spikeM, arm, (a.x + b.x) / 2, (a.y + b.y) / 2, (a.z + b.z) / 2, false);
        c.quaternion.setFromUnitVectors(up, b.clone().sub(a).normalize()); }
      // membrane: a fan from the arm down to the body
      const tips = [[s * 6.2, -0.4, -1.8], [s * 5.2, -0.5, -3.0], [s * 3.6, -0.3, -3.4], [s * 2.0, -0.2, -3.0], [s * 0.6, -0.1, -2.6], [0, 0, -1.8]];
      const pos = [], uv = [], idx = [];
      const top = [[0, 0, 0], [s * 2.2, 0.9, 0.2], [s * 4.6, 0.3, -0.5], [s * 6.2, -0.4, -1.8]];
      const ring = [...top, ...tips.slice(1)];
      pos.push(s * 1.6, 0.1, -1.2); uv.push(0.25, 0.5);
      ring.forEach(([x, y, z]) => { pos.push(x, y, z); uv.push(Math.abs(x) / 6.2, 0.5 + z / 7); });
      for (let k = 1; k < ring.length; k++) idx.push(0, k, k + 1);
      const mg = new THREE.BufferGeometry(); mg.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); mg.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); mg.setIndex(idx); mg.computeVertexNormals();
      const mem = mesh(mg, wingM, arm, 0, 0, 0, false); mem.renderOrder = 6;
      // glowing veins on the membrane
      for (const tp of tips.slice(1, 5)) { const a = v3(s * 2.2, 0.9, 0.2), b = v3(...tp); const L = a.distanceTo(b); const c = mesh(new THREE.CylinderGeometry(0.025, 0.04, L, 4), veinM, arm, (a.x + b.x) / 2, (a.y + b.y) / 2, (a.z + b.z) / 2, false); c.quaternion.setFromUnitVectors(up, b.clone().sub(a).normalize()); }
      wings.push({ sh, arm, s, mem }); }
    // glow: a soft halo and a light that follows the dragon
    const halo = new THREE.Sprite(new THREE.SpriteMaterial({ map: glowTex, color: '#b070ff', transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, opacity: 0.35 })); halo.position.set(0, 3, 0.5); halo.scale.setScalar(9); root.add(halo);
    const light = new THREE.PointLight('#c080ff', 0, 30, 1.6); light.position.set(0, 5, 2); root.add(light);
    // riders sit in a saddle on the back (seat 0 front, seat 1 behind)
    const seats = [v3(0, 3.55, 0.75), v3(0, 3.5, -0.75)].map(p => { const o = new THREE.Object3D(); o.position.copy(p); root.add(o); return o; });
    const mouth = new THREE.Object3D(); mouth.position.set(0, -0.05, 1.8); head.add(mouth);
    D.scale.setScalar(scale);
    const d = { name, D, root, neck, head, jaw, tail, legs, wings, halo, light, seats, mouth, mouthGlow, bodyM, darkM, spikeM, wingM, eyeM, veinM, base: { body: new THREE.Color(body) } };
    dragons[name] = d; return d;
  }
  const shard = makeDragon('shard');
  const mother = makeDragon('mother', { body: '#4a2a7a', glowCol: '#2a0a50', wingCol: '#ff9a40', eye: '#ff5030' });
  mother.wingM.color.setRGB(0.55, 0.35, 0.45); mother.halo.material.opacity = 0;
  mother.D.traverse(o => { o.castShadow = false; });

  // pose a dragon: p = { neck (pitch, + looks up), neckYaw, head, jaw, wing (0 folded .. 1 spread), flap (amplitude), flapT,
  //   walk (phase speed), legsUp (tucked for flight), tail, glow, lie (0..1 lying on its side), bob }
  function poseDragon(d, p, t) {
    const n = p.neck ?? 0.3, ny = p.neckYaw ?? 0, k = d.neck.length;
    d.neck.forEach((j, i) => { j.rotation.set(-(0.9 - n) * (i === 0 ? 1.0 : 0.25) + (i === 0 ? 0.25 : 0), ny / k, 0); });
    d.neck[0].rotation.x = 1.05 - n * 0.85; d.neck[1].rotation.x = 0.18 - n * 0.12; d.neck[2].rotation.x = 0.02 - n * 0.12; d.neck[3].rotation.x = -0.2 - n * 0.15;
    const S = d.neck.reduce((a, j) => a + j.rotation.x, 0);
    d.head.rotation.set(-S + 0.12 - (p.head ?? 0), 0, p.headRoll ?? 0); d.head.rotation.y = 0;
    d.jaw.rotation.x = p.jaw ?? 0; d.mouthGlow.material.color.setScalar(0); d.mouthGlow.visible = (p.jaw ?? 0) > 0.15;
    if (d.mouthGlow.visible) d.mouthGlow.material.color.set('#ffd0ff').multiplyScalar(2 + (p.breath ?? 0) * 4);
    const tl = p.tail ?? 0; d.tail.forEach((j, i) => { j.rotation.set(-0.12 + (p.tailUp ?? 0) * 0.1, Math.sin(t * 1.6 - i * 0.6) * 0.12 * (1 + tl) + tl * 0.05, 0); });
    // wings
    const sp = p.wing ?? 0, amp = p.flap ?? 0, ph = (p.flapT ?? t) * (p.flapRate ?? 7);
    for (const w of d.wings) { const f = Math.sin(ph) * amp;
      w.sh.rotation.set(0, 0, 0); w.arm.rotation.set(0, 0, 0);
      // folded: swept back along the body and tilted down; spread: out to the side, flapping about z
      w.arm.rotation.y = -w.s * (1 - sp) * 1.25; w.arm.rotation.z = w.s * ((1 - sp) * -0.55 + f * 0.9 + sp * 0.15);
      w.arm.scale.set(0.35 + 0.65 * sp, 1, 0.55 + 0.45 * sp); }
    // legs: walking cycle, or tucked up in flight
    const wk = p.walk ?? 0, lu = p.legsUp ?? 0;
    d.legs.forEach((L, i) => { const phase = (p.walkT ?? t) * wk + (i % 2 ? PI : 0) + (L.front ? 0 : PI / 2); const s = wk ? Math.sin(phase) : 0;
      L.hip.rotation.set(s * 0.55 - lu * (L.front ? -0.9 : 1.1), 0, 0); L.knee.rotation.set(Math.max(0, -Math.cos(phase)) * 0.6 * (wk ? 1 : 0) + lu * (L.front ? -1.2 : 1.4) * (L.front ? -1 : 1), 0, 0); });
    const lie = p.lie ?? 0, bob = p.bob ?? 0;
    d.root.position.set(0, lie * 0.5 + (wk ? Math.abs(Math.sin((p.walkT ?? t) * wk)) * 0.1 : 0) + bob, 0);
    d.root.rotation.set((p.pitch ?? 0), 0, lie * 1.35 + (p.roll ?? 0));
    const g = p.glow ?? 1;
    d.bodyM.emissiveIntensity = 0.6 * g; d.darkM.emissiveIntensity = 0.3 * g; d.spikeM.emissiveIntensity = 1.2 * g;
    d.bodyM.color.copy(d.base.body).multiplyScalar(0.55 + 0.45 * Math.min(1, g));
    d.wingM.opacity = 0.82 * Math.min(1, 0.35 + 0.65 * g); d.veinM.color.set('#ffe0a0').multiplyScalar(0.35 + 0.45 * g);
    d.eyeM.color.set(d.name === 'mother' ? '#ff5030' : '#ffe27a').multiplyScalar(0.6 + 2 * Math.min(1, g));
    if (d.name !== 'mother') { const sc = Math.min(1, d.D.scale.x); d.halo.material.opacity = 0.32 * g * Math.min(1, sc * 1.5); d.light.intensity = (p.lightI ?? 25) * g * sc * sc; }
  }

  // ======================= baby dragons (instanced) =======================
  const babyBodyG = (() => { const parts = [];
    const add = (g, x, y, z, sx = 1, sy = 1, sz = 1, rx = 0) => { g = facet(g); g.scale(sx, sy, sz); g.rotateX(rx); g.translate(x, y, z); parts.push(g); };
    add(new THREE.IcosahedronGeometry(0.5, 0), 0, 0, 0, 0.9, 0.8, 1.6);
    add(new THREE.CylinderGeometry(0.15, 0.22, 0.7, 5), 0, 0.3, 0.75, 1, 1, 1, 0.8);
    add(new THREE.IcosahedronGeometry(0.3, 0), 0, 0.55, 1.15, 1, 0.8, 1.3);
    add(new THREE.ConeGeometry(0.15, 0.4, 4), 0, 0.5, 1.55, 1, 1, 1, PI / 2);
    add(new THREE.ConeGeometry(0.18, 1.4, 5), 0, 0, -1.2, 1, 1, 1, -PI / 2);
    add(new THREE.ConeGeometry(0.06, 0.35, 4), 0.12, 0.8, 1.0, 1, 1, 1, -0.9); add(new THREE.ConeGeometry(0.06, 0.35, 4), -0.12, 0.8, 1.0, 1, 1, 1, -0.9);
    return mergeGeometries(parts.map(g => { g.deleteAttribute('uv'); return g; })); })();
  const babyWingG = (() => { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute([0, 0, 0.4, 1.6, 0.2, 0, 1.2, 0, -0.6, 0, 0, -0.5], 3)); g.setIndex([0, 1, 2, 0, 2, 3]); g.computeVertexNormals(); return g; })();
  const NB = 900;
  const babyM = new THREE.MeshStandardMaterial({ color: '#a060f0', emissive: '#6a2ad0', emissiveIntensity: 0.9, roughness: 0.25, flatShading: true });
  const babyWM = new THREE.MeshBasicMaterial({ color: new THREE.Color('#ffc070').multiplyScalar(1.3), side: THREE.DoubleSide, transparent: true, opacity: 0.85, depthWrite: false });
  const babies = new THREE.InstancedMesh(babyBodyG, babyM, NB), bwL = new THREE.InstancedMesh(babyWingG, babyWM, NB), bwR = new THREE.InstancedMesh(babyWingG, babyWM, NB);
  for (const m of [babies, bwL, bwR]) { m.frustumCulled = false; m.count = 0; G.add(m); }
  babies.castShadow = false;
  { const cols = ['#a060f0', '#7a5cff', '#c070ff', '#5aa8ff', '#e080ff', '#ffb060']; for (let i = 0; i < NB; i++) babies.setColorAt(i, new THREE.Color(cols[i % 6])); }
  const BR = rnd(4242);
  // each baby: its egg on the tower wall (angle, height), a personal orbit, speed and phase
  const BABY = Array.from({ length: NB }, (_, i) => { const y = 8 + BR() * (TOWER.top - 30); const r = world.towerR(y) * 0.95; const a = BR() * 2 * PI;
    return { a, y, r, s: 0.55 + BR() * 0.6, orb: 35 + BR() * 110, w: (0.25 + BR() * 0.35) * (BR() < 0.5 ? 1 : -1), ph: BR() * 6.28, rise: BR(), dl: BR() * 0.8, sx: BR(), sz: BR(), flap: 9 + BR() * 6 }; });
  const _M = new THREE.Matrix4(), _Q = new THREE.Quaternion(), _E = new THREE.Euler(), _S = new THREE.Vector3(), _P = new THREE.Vector3(), _P2 = new THREE.Vector3();
  function babyPos(b, t, set, out) {
    if (set === 'sky') {                       // outside: a huge flock wheeling over the hole and climbing into the sky
      const tt = t - BT.open + 3, a = b.ph + tt * b.w * 0.6, R0 = 30 + b.orb * 1.4;
      return out.set(SKY.x + Math.cos(a) * R0, 25 + b.rise * 160 + tt * (4 + b.rise * 6) + Math.sin(tt * 0.8 + b.ph) * 6, SKY.z + Math.sin(a) * R0);
    }
    const t0 = BT.crackE + 0.6 + b.dl, dt = t - t0;
    const home = _P2.set(TOWER.x + Math.cos(b.a) * b.r, b.y, TOWER.z + Math.sin(b.a) * b.r);
    if (dt < 0) return out.copy(home);
    const a = b.a + dt * b.w, R0 = b.r + Math.min(1, dt / 2.5) * b.orb * 0.7;
    out.set(TOWER.x + Math.cos(a) * R0, b.y + Math.sin(dt * 1.3 + b.ph) * 6 + ease.out(clamp01(dt / 3)) * 10, TOWER.z + Math.sin(a) * R0);
    const k = ease.in(ramp(t, BT.up2 - 0.3 + b.rise * 0.6, BT.hitC + 0.2 + b.rise * 0.4));      // everyone streams up at the ceiling hole
    if (k > 0) { const tgt = _P.set(HOLE.x + (b.sx - 0.5) * 70, HOLE.y - 6 + b.rise * 8, HOLE.z + (b.sz - 0.5) * 70); out.lerp(tgt, k); }
    return out;
  }
  const _prev = new THREE.Vector3(), _dir = new THREE.Vector3();
  function updateBabies(t, set) {
    const on = set === 'sky' ? t > BT.hole : t > BT.crackE + 0.5 && t < BT.hole + 0.5;
    if (!on) { babies.count = bwL.count = bwR.count = 0; return; }
    let n = 0;
    for (const b of BABY) {
      babyPos(b, t, set, _P); babyPos(b, t - 0.05, set, _prev); _dir.copy(_P).sub(_prev); if (_dir.lengthSq() < 1e-6) _dir.set(0, 1, 0.01);
      const yaw = Math.atan2(_dir.x, _dir.z), pitch = -Math.atan2(_dir.y, Math.hypot(_dir.x, _dir.z)) * 0.7;
      const s = b.s * (set === 'sky' ? 1.3 : 1) * (t < BT.crackE + 0.6 + b.dl + 0.4 ? ramp(t, BT.crackE + 0.6 + b.dl, BT.crackE + 1.0 + b.dl) : 1);
      if (s <= 0.01) continue;
      _E.set(pitch, yaw, Math.sin(t * 2 + b.ph) * 0.3, 'YXZ'); _Q.setFromEuler(_E); _M.compose(_P, _Q, _S.setScalar(s)); babies.setMatrixAt(n, _M);
      const fl = Math.sin(t * b.flap + b.ph) * 0.9;
      _M.compose(_P, _Q.clone().multiply(new THREE.Quaternion().setFromAxisAngle(v3(0, 0, 1), fl)), _S.set(s, s, s)); bwL.setMatrixAt(n, _M);
      _M.compose(_P, _Q.clone().multiply(new THREE.Quaternion().setFromAxisAngle(v3(0, 0, 1), -fl)), _S.set(-s, s, s)); bwR.setMatrixAt(n, _M);
      n++; }
    babies.count = bwL.count = bwR.count = n; for (const m of [babies, bwL, bwR]) m.instanceMatrix.needsUpdate = true;
  }

  // ======================= the hero eggs on the tower wall (close-up: a baby curled up inside each) =======================
  const eggWall = new THREE.Group(); G.add(eggWall);
  const EW = [];   // {o, inner, ph}
  { const r = rnd(515); const shellM = new THREE.MeshPhysicalMaterial({ color: '#b070ff', emissive: '#7a30e0', emissiveIntensity: 0.15, roughness: 0.05, transparent: true, opacity: 0.3, flatShading: true, depthWrite: false, side: THREE.DoubleSide });
    const innerM = new THREE.MeshStandardMaterial({ color: '#3a1060', emissive: '#c070ff', emissiveIntensity: 0.4, roughness: 0.4, flatShading: true });
    const eggG = (() => { const g = new THREE.IcosahedronGeometry(1, 1), p = g.attributes.position; for (let i = 0; i < p.count; i++) { const y = p.getY(i); p.setY(i, y * 1.45); p.setX(i, p.getX(i) * (1 - y * 0.12)); p.setZ(i, p.getZ(i) * (1 - y * 0.12)); } return facet(g); })();
    const curled = babyBodyG.clone(); curled.rotateX(-0.6); curled.scale(0.55, 0.55, 0.55);
    // a patch of the tower wall the camera flies past during line 13 (on the -x side of the tower, y 40..64)
    for (let i = 0; i < 70; i++) { const y = 35 + r() * 32, a = PI * 0.92 + (r() - 0.5) * 0.9, rr = world.towerR(y) * 0.9 + 0.6;
      const o = new THREE.Group(); o.position.set(TOWER.x + Math.cos(a) * rr, y, TOWER.z + Math.sin(a) * rr); eggWall.add(o);
      const out = v3(Math.cos(a), 0.6 + r() * 0.5, Math.sin(a)).normalize(); o.quaternion.setFromUnitVectors(up, out); const sc = 1.1 + r() * 1.0; o.scale.setScalar(sc);
      const sh = mesh(eggG, shellM, o, 0, 1.2, 0, false); sh.renderOrder = 5;
      const inner = mesh(curled, innerM, o, 0, 1.1, 0, false); inner.rotation.y = r() * 6;
      const gl = new THREE.Sprite(new THREE.SpriteMaterial({ map: glowTex, color: '#d090ff', transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, opacity: 0.5 })); gl.position.set(0, 1.2, 0); gl.scale.setScalar(2.2); o.add(gl);
      EW.push({ o, inner, gl, ph: r() * 0.3, sc }); }
    eggWall.userData = { shellM, innerM }; }

  // ======================= the drill machine (waiting at the mine gate; charges; is frozen in crystal; shatters) =======================
  const ironM = tm('rock', '#5a5a64'); ironM.metalness = 0.85; ironM.roughness = 0.5; ironM.normalScale.setScalar(0.35);
  const ironDk = std('#2a2a30', { metalness: 0.9, roughness: 0.45 });
  const brassM = std('#b8862e', { metalness: 1, roughness: 0.3 });
  const hotM = [ironM, ironDk, brassM];
  hotM.forEach(m => { m.emissive = new THREE.Color('#ff2a00'); m.emissiveIntensity = 0; });
  const ventM = new THREE.MeshBasicMaterial({ color: new THREE.Color('#ff7a1a').multiplyScalar(2.2), toneMapped: false });
  const lampM = new THREE.MeshBasicMaterial({ color: new THREE.Color('#fff2c0').multiplyScalar(3), toneMapped: false });
  const SEG = 5.4, NSEG = 10, RAD = 4.3;
  const drill = new THREE.Group(); G.add(drill);
  const segs = [];
  for (let i = 0; i < NSEG; i++) {
    const g = new THREE.Group(); drill.add(g); const r = RAD * (i < NSEG - 3 ? 1 : 1 - (i - NSEG + 4) * 0.16);
    const body = new THREE.CylinderGeometry(r, r, SEG * 0.78, 24, 1); body.rotateX(PI / 2); mesh(body, ironM, g);
    for (const z of [-SEG * 0.39, SEG * 0.39]) { mesh(new THREE.TorusGeometry(r + 0.05, 0.32, 6, 28), ironDk, g, 0, 0, z, false);
      for (let k = 0; k < 16; k++) { const a = k / 16 * 2 * PI; mesh(new THREE.SphereGeometry(0.16, 6, 4), brassM, g, Math.cos(a) * (r + 0.32), Math.sin(a) * (r + 0.32), z, false); } }
    const joint = new THREE.CylinderGeometry(r * 0.82, r * 0.82, SEG * 0.3, 18, 1, true); joint.rotateX(PI / 2); mesh(joint, ironDk, g, 0, 0, -SEG * 0.5, false);
    for (let k = 0; k < 5; k++) { const a = PI / 2 + (k - 2) * 0.42; const pl = mesh(new THREE.BoxGeometry(2.0, 0.35, SEG * 0.6), ironM, g, Math.cos(a) * (r + 0.15), Math.sin(a) * (r + 0.15), 0); pl.rotation.z = a - PI / 2; }
    for (const s of [-1, 1]) { mesh(new THREE.BoxGeometry(0.2, 1.4, 2.6), ventM, g, s * (r + 0.02), -0.4, 0, false);
      for (let k = 0; k < 3; k++) mesh(new THREE.BoxGeometry(0.28, 0.18, 2.8), ironDk, g, s * (r + 0.06), -0.95 + k * 0.5, 0, false); }
    if (i === 1 || i === 3) for (const s of [-1, 1]) { mesh(new THREE.CylinderGeometry(0.45, 0.55, 2.6, 10), ironDk, g, s * 1.6, r + 1.0, 0.6); mesh(new THREE.TorusGeometry(0.5, 0.12, 5, 12).rotateX(PI / 2), brassM, g, s * 1.6, r + 2.3, 0.6, false); }
    const legs = []; for (const s of [-1, 1]) { const lg = new THREE.Group(); lg.position.set(s * r * 0.85, -r * 0.55, 0); g.add(lg); mesh(new THREE.BoxGeometry(0.7, 2.6, 0.9), ironDk, lg, s * 0.3, -1.2, 0); mesh(new THREE.BoxGeometry(1.1, 0.4, 1.5), ironM, lg, s * 0.4, -2.5, 0.2); legs.push(lg); }
    g.userData = { legs, r }; segs.push(g);
  }
  const head = new THREE.Group(); drill.add(head);
  { const col = new THREE.CylinderGeometry(RAD + 0.6, RAD + 0.2, 2.4, 28); col.rotateX(PI / 2); mesh(col, ironM, head, 0, 0, 0.6);
    for (let k = 0; k < 20; k++) { const a = k / 20 * 2 * PI; const tooth = mesh(new THREE.ConeGeometry(0.45, 1.4, 4), ironDk, head, Math.cos(a) * (RAD + 0.7), Math.sin(a) * (RAD + 0.7), 1.6, false); tooth.rotation.set(PI / 2, 0, 0); }
    for (const s of [-1, 1]) { mesh(new THREE.CylinderGeometry(0.75, 0.75, 0.6, 16).rotateX(PI / 2), brassM, head, s * 2.6, 2.4, 1.9, false); mesh(new THREE.CircleGeometry(0.6, 16), lampM, head, s * 2.6, 2.4, 2.22, false); } }
  const bit = new THREE.Group(); bit.position.z = 2.0; head.add(bit);
  { const cone = new THREE.ConeGeometry(RAD, 8, 24, 6); cone.rotateX(PI / 2); cone.translate(0, 0, 4); mesh(cone, ironM, bit);
    const pts = []; for (let i = 0; i <= 120; i++) { const u = i / 120, a = u * 2 * PI * 4.5, rr = RAD * (1 - u) + 0.25; pts.push(v3(Math.cos(a) * rr, Math.sin(a) * rr, u * 8)); }
    for (const ph of [0, PI]) { const pp = pts.map(p => p.clone().applyAxisAngle(v3(0, 0, 1), ph)); mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pp), 160, 0.42, 6), brassM, bit, 0, 0, 0, false); }
    mesh(new THREE.ConeGeometry(0.6, 1.6, 8).rotateX(PI / 2), ironDk, bit, 0, 0, 8.4, false); }
  const drillLamp = new THREE.SpotLight('#fff0c8', 0, 120, 0.5, 0.5, 1.2); drillLamp.position.set(0, 7, -1); head.add(drillLamp); const lampTgt = new THREE.Object3D(); lampTgt.position.set(0, 0, 40); head.add(lampTgt); drillLamp.target = lampTgt;
  const drillGlow = new THREE.PointLight('#ff6a20', 0, 40, 1.5); drillGlow.position.set(0, 0, 4); head.add(drillGlow);
  // the drill's line: the tail curls back into the mine gate, the head points at the village (+z)
  const DY = RAD + 0.2;
  const headZ = t => DRILL.z0 + (DRILL.z1 - DRILL.z0) * ease.in(ramp(t, BT.charge + 0.2, BT.breath + 0.4)) + bump(t, BT.charge - 0.4, BT.charge + 0.3) * -1.2;
  const drillPt = (s) => { // s = distance back from the head along the body
    const z = s; if (z < 22) return v3(DRILL.x, DY, -z); const k = (z - 22); return v3(DRILL.x + Math.sin(k / 14) * 6, DY, -22 - k * 0.9); };
  // crystal crust that grows over the drill from the head back (instanced crystals spread over the body)
  const crustList = [];
  { const r = rnd(919); for (let i = 0; i < 700; i++) { const s = r() * (NSEG * SEG + 6) - 6, a = r() * 2 * PI; const rr = s < 0 ? RAD * (1 + s / 8) : RAD; const out = v3(Math.cos(a), Math.sin(a) + 0.3, (r() - 0.5) * 0.6).normalize();
      crustList.push({ s, a, rr, out, len: 1.2 + r() * 3.2, w: 0.5 + r() * 0.5, col: world.PAL[r() < 0.6 ? 'purple' : r() < 0.6 ? 'violet' : 'cyan'].clone().multiplyScalar(0.8 + r() * 0.5), spin: r() * 6 }); } }
  const crustMat = world.crystalMat({ fogAmt: 0.3, glow: 1.4, twinkle: 0.3 });
  const crust = new THREE.InstancedMesh(world.crystalG, crustMat, crustList.length); crust.frustumCulled = false;
  { const ic = new Float32Array(crustList.length * 3); crustList.forEach((c, i) => ic.set([c.col.r, c.col.g, c.col.b], i * 3)); crust.geometry = world.crystalG.clone(); crust.geometry.setAttribute('icol', new THREE.InstancedBufferAttribute(ic, 3)); }
  G.add(crust);
  const frostM = new THREE.MeshStandardMaterial({ color: '#c8a0ff', emissive: '#8040ff', emissiveIntensity: 0.6, roughness: 0.05, metalness: 0.1, transparent: true, opacity: 0, flatShading: true });
  const frost = []; for (let i = 0; i < NSEG + 1; i++) { const g = facet(new THREE.IcosahedronGeometry(1, 1)); const o = mesh(g, frostM, G, 0, -99, 0, false); frost.push(o); }
  function updateDrill(t, set) {
    const show = set === 'cave' && t > BT.gate - 1.5 && t < BT.shatter + 0.12;
    drill.visible = show; crust.visible = show; frost.forEach(o => o.visible = show && t > BT.spread);
    if (!show) { drillGlow.intensity = 0; drillLamp.intensity = 0; return; }
    const hz = headZ(t), v = (headZ(t + 0.05) - headZ(t - 0.05)) / 0.1, frozen = ramp(t, BT.spread, BT.froze + 0.3);
    const jit = t > BT.froze ? 0 : Math.sin(t * 2.2) * 0.04;
    head.position.set(DRILL.x, DY, hz); head.rotation.set(0, 0, jit);
    segs.forEach((g, i) => { const s = 1.2 + (i + 0.5) * SEG; const p = drillPt(s), q = drillPt(s + 0.5); p.z += hz; q.z += hz; g.position.copy(p); g.lookAt(p.clone().multiplyScalar(2).sub(q)); g.rotateZ(Math.sin(t * 2.2 - i * 0.5) * 0.05 * (1 - frozen));
      for (const [k, lg] of g.userData.legs.entries()) lg.rotation.x = Math.sin(t * 11 + i * 0.9 + k * PI) * 0.5 * Math.min(1, Math.abs(v) / 6) * (1 - frozen); });
    bit.rotation.z = (t < BT.froze ? t : BT.froze) * 14 * (t < BT.charge ? 0.3 : 1);
    const hot = (0.75 + 0.25 * Math.sin(t * 3)) * (1 - frozen);
    hotM.forEach(m => m.emissiveIntensity = hot * 1.1); ventM.color.set('#ff7a1a').multiplyScalar(2.2 * (0.2 + 0.8 * (1 - frozen)));
    drillGlow.intensity = hot * 260; drillLamp.intensity = 300 * (1 - frozen);
    // the crust grows from the head toward the tail
    const front = (ramp(t, BT.spread - 0.4, BT.froze + 0.2)) * (NSEG * SEG + 10) - 6;
    crustList.forEach((c, i) => { const g = clamp01((front - c.s) / 4); const sc = g > 0 ? ease.back(g) : 0.0001;
      const p = c.s < 0 ? v3(DRILL.x, DY, hz + 2 - c.s) : drillPt(c.s).add(v3(0, 0, hz));
      p.x += Math.cos(c.a) * c.rr * 0.95; p.y += Math.sin(c.a) * c.rr * 0.95;
      _Q.setFromUnitVectors(up, c.out); _Q.multiply(new THREE.Quaternion().setFromAxisAngle(up, c.spin)); _M.compose(p, _Q, _S.set(c.w * sc, c.len * sc, c.w * sc)); crust.setMatrixAt(i, _M); });
    crust.instanceMatrix.needsUpdate = true;
    frostM.opacity = frozen * 0.38;
    frost.forEach((o, i) => { const p = i === 0 ? v3(DRILL.x, DY, hz + 4) : drillPt(1.2 + (i - 0.5) * SEG).add(v3(0, 0, hz)); o.position.copy(p); const sc = (i === 0 ? 5.6 : RAD + 1) * clamp01((front - (i - 1) * SEG) / 6); o.scale.set(sc, sc, i === 0 ? 7 : SEG * 0.62); });
  }

  // ======================= Shard's crystal breath =======================
  const breathM = new THREE.MeshBasicMaterial({ color: new THREE.Color('#d8a8ff').multiplyScalar(1.6), transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide });
  const breathCone = new THREE.Mesh(new THREE.ConeGeometry(1, 1, 24, 1, true).translate(0, -0.5, 0).rotateX(-PI / 2), breathM); breathCone.renderOrder = 8; G.add(breathCone);
  const breathCore = new THREE.Mesh(new THREE.ConeGeometry(1, 1, 16, 1, true).translate(0, -0.5, 0).rotateX(-PI / 2), new THREE.MeshBasicMaterial({ color: new THREE.Color('#ffffff').multiplyScalar(2), transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending })); breathCore.renderOrder = 8; G.add(breathCore);
  const breathOn = t => ramp(t, BT.breath - 0.15, BT.breath + 0.15) * (1 - ramp(t, BT.froze - 0.3, BT.froze + 0.2));

  // ======================= the Baron's sword, the coat, the rope on Nib =======================
  function sword() { const g = new THREE.Group();
    mesh(new THREE.CylinderGeometry(0.1, 0.12, 0.7, 8), std('#3a2a20'), g, 0, -0.05, 0);
    mesh(new THREE.BoxGeometry(1.1, 0.16, 0.24), std('#e0b040', { metalness: 1, roughness: 0.25 }), g, 0, -0.45, 0);
    const bl = mesh(facet(new THREE.CylinderGeometry(0.05, 0.2, 4.2, 6)), new THREE.MeshStandardMaterial({ color: '#d0a0ff', emissive: '#a050ff', emissiveIntensity: 1.6, roughness: 0.05, flatShading: true }), g, 0, -2.6, 0, false);
    bl.rotation.x = PI; bl.scale.z = 0.35;
    const gl = new THREE.Sprite(new THREE.SpriteMaterial({ map: glowTex, color: '#c080ff', transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, opacity: 0.5 })); gl.position.set(0, -2.6, 0); gl.scale.set(1.4, 4.8, 1); g.add(gl);
    g.rotation.x = 0; return g; }
  const coatM = new THREE.MeshStandardMaterial({ color: '#3a1a5a', roughness: 0.7, side: THREE.DoubleSide });
  function coatProp() { const g = new THREE.Group();
    const cg = new THREE.PlaneGeometry(2.4, 3.6, 6, 8); const o = mesh(cg, coatM, g, 0, -1.6, 0); o.userData.base = Float32Array.from(cg.attributes.position.array); g.userData.cloth = o;
    const cm = world.crystalMat({ glow: 1.4, twinkle: 0.3, fogAmt: 0.1 }); const r = rnd(77);
    world.crystalField(Array.from({ length: 22 }, () => ({ p: [(r() - 0.5) * 2.1, -0.2 - r() * 3.2, 0.05], n: [(r() - 0.5) * 0.6, (r() - 0.5) * 0.6, 1], len: 0.4 + r() * 0.5, w: 0.18, col: world.PAL.purple.clone(), spin: r() * 6 })), cm, g);
    return g; }
  const coat = coatProp(); G.add(coat); coat.visible = false;
  const rope = new THREE.Group(); { const rm = std('#a08860', { roughness: 0.9 }); for (let k = 0; k < 3; k++) mesh(new THREE.TorusGeometry(0.62, 0.07, 5, 16), rm, rope, 0, k * 0.25 - 0.25, 0).rotation.x = PI / 2; } G.add(rope); rope.visible = false;

  // light drained from the eggs into the Baron (glowing motes flying along curves)
  const motes = new THREE.InstancedMesh(new THREE.SphereGeometry(0.18, 6, 4), new THREE.MeshBasicMaterial({ color: new THREE.Color('#ffd890').multiplyScalar(2.4), toneMapped: false }), 240); motes.frustumCulled = false; motes.count = 0; G.add(motes);
  const MOTE = Array.from({ length: 240 }, (_, i) => { const r = rnd(1000 + i); const y = TOWER.balY - 30 + r() * 70, a = PI / 2 + (r() - 0.5) * 2.4, rr = world.towerR(y) * 0.95; return { p: v3(TOWER.x + Math.cos(a) * rr, y, TOWER.z + Math.sin(a) * rr), dl: r() * 2.6, sp: 0.8 + r() * 0.6, w: (r() - 0.5) * 6 }; });
  function updateMotes(t, target) {
    const t0 = BT.drink, t1 = BT.swing - 0.4; if (t < t0 || t > t1 || !target) { motes.count = 0; return; }
    let n = 0; for (const m of MOTE) { const u = ((t - t0) * m.sp * 0.6 + m.dl) % 1.4; if (u > 1) continue; const k = ease.in(u);
      _P.copy(m.p).lerp(target, k); _P.x += Math.sin(PI * k) * m.w; _P.y += Math.sin(PI * k) * 6; _M.compose(_P, _Q.identity(), _S.setScalar(0.6 + (1 - k) * 0.8)); motes.setMatrixAt(n++, _M); }
    motes.count = n; motes.instanceMatrix.needsUpdate = true; }

  // ======================= particles =======================
  const R = rnd(808);
  function pool(geom, mat, cap, cast = false) { const m = new THREE.InstancedMesh(geom, mat, cap); m.count = 0; m.frustumCulled = false; m.castShadow = cast; m.userData.list = []; G.add(m); return m; }
  const rocks = pool(new THREE.DodecahedronGeometry(1, 0), tm('rock', '#7a6a70'), 1400, true);
  const shardM = new THREE.MeshStandardMaterial({ color: '#c8a0ff', emissive: '#9050ff', emissiveIntensity: 1.2, roughness: 0.05, flatShading: true });
  const shards = pool(new THREE.OctahedronGeometry(1, 0), shardM, 1600);
  const iron = pool(new THREE.BoxGeometry(1, 0.5, 1.4), ironM, 260, true);
  const deckBits = pool(new THREE.BoxGeometry(1, 0.4, 1.2), tm('slab', '#c8b8d8'), 300, true);
  const glints = pool(new THREE.OctahedronGeometry(1, 0), new THREE.MeshBasicMaterial({ color: new THREE.Color('#e8d0ff').multiplyScalar(2.2), toneMapped: false }), 900);
  const add = (m, p) => { m.userData.list.push(p); };
  function burst(m, t0, c, n, { sp = 8, up = 8, s = [0.2, 0.6], life = 4, floor = null, g = 30, spin = 6, dir = null, box = 1.5, dl = 0.12 } = {}) {
    for (let i = 0; i < n; i++) { let v;
      if (dir) { v = v3(dir[0] + (R() - 0.5) * sp, dir[1] + (R() - 0.5) * sp, dir[2] + (R() - 0.5) * sp); }
      else { const a = R() * 2 * PI, r = R() * sp; v = v3(Math.cos(a) * r, up * (0.4 + R() * 0.8), Math.sin(a) * r); }
      add(m, { t0: t0 + R() * dl, p: v3(c[0] + (R() - 0.5) * box, c[1] + (R() - 0.5) * box, c[2] + (R() - 0.5) * box), v, s: s[0] + R() * (s[1] - s[0]), life, floor, g, spin: v3(R() * spin, R() * spin, R() * spin) }); } }
  const M4 = new THREE.Matrix4(), Q = new THREE.Quaternion(), E = new THREE.Euler(), SV = new THREE.Vector3(), TV = new THREE.Vector3();
  function updatePool(m, t, set) { const L = m.userData.list; let n = 0;
    for (const p of L) { const dt = t - p.t0; if (dt < 0 || dt > p.life || n >= m.instanceMatrix.count) continue; if ((p.set || 'cave') !== set) continue;
      TV.copy(p.p).addScaledVector(p.v, dt); TV.y -= 0.5 * p.g * dt * dt; let landed = false;
      if (p.floor !== null && TV.y < p.floor) { TV.y = p.floor; landed = true; }
      const k = landed ? 0.3 : dt; E.set(p.spin.x * k, p.spin.y * k, p.spin.z * k); Q.setFromEuler(E); SV.setScalar(p.s * (p.shrink ? 1 - dt / p.life : 1));
      M4.compose(TV, Q, SV); m.setMatrixAt(n++, M4); }
    m.count = n; m.instanceMatrix.needsUpdate = true; }
  const puffs = [];
  for (let i = 0; i < 220; i++) { const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: softTex, color: '#cfc4d4', transparent: true, depthWrite: false, opacity: 0 })); s.visible = false; G.add(s); puffs.push(s); }
  const puffL = [];
  function puff(t0, c, n, { size = [3, 8], rise = 6, spread = 4, life = 3, col = '#cfc4d4', op = 0.5, set = 'cave' } = {}) { for (let i = 0; i < n; i++) puffL.push({ t0: t0 + R() * 0.3, c: v3(c[0] + (R() - 0.5) * spread, c[1] + (R() - 0.5) * spread * 0.4, c[2] + (R() - 0.5) * spread), v: v3((R() - 0.5) * spread, rise * (0.5 + R()), (R() - 0.5) * spread), s: size[0] + R() * (size[1] - size[0]), life: life * (0.7 + R() * 0.6), col: new THREE.Color(col), op, set }); }
  function updatePuffs(t, set) { let n = 0;
    for (const p of puffL) { const dt = t - p.t0; if (dt < 0 || dt > p.life || n >= puffs.length || p.set !== set) continue; const u = dt / p.life, s = puffs[n++];
      s.visible = true; s.position.copy(p.c).addScaledVector(p.v, Math.sqrt(dt) * 1.2); s.scale.setScalar(p.s * (0.5 + u * 1.5)); s.material.opacity = Math.sin(PI * Math.min(1, u * 1.4)) * p.op * (1 - u); s.material.color.copy(p.col); }
    for (let i = n; i < puffs.length; i++) puffs[i].visible = false; }

  // ---- the scripted bursts ----
  // the drill shatters like glass
  { const t0 = BT.shatter + 0.12;
    for (let i = 0; i <= NSEG; i++) { const p = i === 0 ? v3(DRILL.x, DY, DRILL.z1 + 4) : drillPt(1.2 + (i - 0.5) * SEG).add(v3(0, 0, DRILL.z1));
      burst(shards, t0 + i * 0.03, [p.x, p.y, p.z], 70, { sp: 16, up: 12, s: [0.2, 0.9], life: 5, floor: 0.2, g: 24, box: 7 });
      burst(iron, t0 + i * 0.03, [p.x, p.y, p.z], 14, { sp: 10, up: 9, s: [0.5, 1.3], life: 5, floor: 0.3, g: 26, box: 6 });
      burst(glints, t0 + i * 0.03, [p.x, p.y, p.z], 40, { sp: 22, up: 14, s: [0.05, 0.14], life: 2.5, g: 8, box: 6 }); }
    puff(t0, [DRILL.x, 3, DRILL.z1 - 20], 26, { size: [6, 14], rise: 3, spread: 40, life: 3, col: '#d8c0f0', op: 0.4 }); }
  // the egg hatches: shell shards (handled by the shell pieces) + glints
  // the sword hits Shard: crystal chips
  // the coat rip: shards fly off it
  // the eggs crack: every egg on the tower throws shards
  { const t0 = BT.crackE + 0.15; for (let k = 0; k < 40; k++) { const y = 10 + R() * (TOWER.top - 40), a = R() * 2 * PI, rr = world.towerR(y) + 1; burst(shards, t0 + R() * 0.5, [TOWER.x + Math.cos(a) * rr, y, TOWER.z + Math.sin(a) * rr], 14, { sp: 10, up: 4, s: [0.3, 1.0], life: 6, floor: 0.3, g: 18, box: 4 }); }
    for (const e of EW) { const p = e.o.position; burst(shards, t0 + e.ph, [p.x, p.y, p.z], 6, { sp: 6, up: 3, s: [0.2, 0.6], life: 4, g: 14, box: 2 }); } }
  // the tower falls apart: chunks and dust down its sides
  for (let k = 0; k < 70; k++) { const t0 = BT.collapse - 0.3 + R() * (BT.up2 - BT.collapse + 2), y = 20 + R() * (TOWER.top - 30), a = R() * 2 * PI, rr = world.towerR(y);
    const c = [TOWER.x + Math.cos(a) * rr, y, TOWER.z + Math.sin(a) * rr];
    burst(rocks, t0, c, 6, { dir: [Math.cos(a) * 4, 0, Math.sin(a) * 4], sp: 4, s: [0.8, 2.4], life: 7, floor: 0.4, g: 22, box: 3 });
    burst(shards, t0, c, 8, { dir: [Math.cos(a) * 5, 1, Math.sin(a) * 5], sp: 5, s: [0.4, 1.2], life: 7, floor: 0.3, g: 22, box: 3 });
    puff(t0, c, 2, { size: [8, 14], rise: -2, spread: 6, life: 4, col: '#b8a8c8', op: 0.35 }); }
  puff(BT.fall + 1.0, [TOWER.x, 2, TOWER.z + 30], 30, { size: [10, 22], rise: 4, spread: 40, life: 5, col: '#c8b8d0', op: 0.5 });
  burst(deckBits, BT.drop, [0, TOWER.balY - 0.5, TOWER.z + 23], 30, { sp: 6, up: 2, s: [0.6, 1.6], life: 6, floor: 0.4, g: 20, box: 6 });
  // the ceiling explodes
  { const H = HOLE; burst(rocks, BT.hitC + 0.1, [H.x, H.y, H.z], 260, { sp: 30, up: -6, s: [0.8, 3.5], life: 8, floor: 0.4, g: 26, box: 26 });
    burst(rocks, BT.boom, [H.x, H.y, H.z], 300, { sp: 36, up: -10, s: [0.6, 4.5], life: 8, floor: 0.4, g: 28, box: 34 });
    burst(shards, BT.boom, [H.x, H.y, H.z], 260, { sp: 40, up: -8, s: [0.4, 1.6], life: 7, g: 20, box: 30 });
    puff(BT.hitC + 0.1, [H.x, H.y - 4, H.z], 30, { size: [14, 30], rise: -3, spread: 50, life: 5, col: '#c8b8d0', op: 0.45 });
    puff(BT.boom, [H.x, H.y - 6, H.z], 30, { size: [16, 34], rise: -4, spread: 60, life: 6, col: '#e8dcc8', op: 0.4 }); }
  // outside: the hole in the ground throws rocks and dust as the dragons burst out
  { const c = [SKY.x, 2, SKY.z]; const L = rocks.userData.list.length; burst(rocks, BT.hole - 0.2, c, 160, { sp: 26, up: 28, s: [0.6, 2.8], life: 6, floor: 0.6, g: 22, box: 20 }); for (let i = L; i < rocks.userData.list.length; i++) rocks.userData.list[i].set = 'sky';
    puff(BT.hole - 0.3, [SKY.x, 4, SKY.z], 40, { size: [14, 30], rise: 10, spread: 50, life: 6, col: '#e8e0d4', op: 0.45, set: 'sky' }); }
  // the mother's roar: dust rises from the mountains, the ground shakes
  puff(BT.shook, [SKY.x - 40, 2, SKY.z - 260], 30, { size: [20, 40], rise: 6, spread: 300, life: 6, col: '#d8d0c4', op: 0.35, set: 'sky' });

  // ======================= the hole in the cave ceiling (light pours in) =======================
  const holeG = new THREE.Group(); holeG.position.set(HOLE.x, HOLE.y, HOLE.z); G.add(holeG);
  const holeSky = mesh(new THREE.CircleGeometry(HOLE.r, 40).rotateX(PI / 2), new THREE.MeshBasicMaterial({ color: new THREE.Color('#bfe4ff').multiplyScalar(2.6), toneMapped: false }), holeG, 0, 2, 0, false);
  { const g = new THREE.TorusGeometry(HOLE.r + 2, 5, 8, 40), p = g.attributes.position; for (let i = 0; i < p.count; i++) { const n = noise3(p.getX(i) * 0.1, p.getY(i) * 0.1, p.getZ(i) * 0.1); p.setXYZ(i, p.getX(i) * (1 + (n - 0.5) * 0.4), p.getY(i) * (1 + n), p.getZ(i) * (1 + (n - 0.5) * 0.4)); } g.computeVertexNormals();
    const rim = mesh(g, tm('rock', '#6a5c78'), holeG, 0, 0, 0, false); rim.rotation.x = PI / 2; }
  const rayM = new THREE.MeshBasicMaterial({ color: '#fff0c8', transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide });
  const rays = []; { const r = rnd(9191); for (let k = 0; k < 7; k++) { const g = new THREE.CylinderGeometry(HOLE.r * (0.25 + r() * 0.35), HOLE.r * (0.6 + r() * 0.7), 260, 20, 1, true); g.translate(0, -130, 0);
      const o = new THREE.Mesh(g, rayM); o.position.set((r() - 0.5) * HOLE.r, 0, (r() - 0.5) * HOLE.r); o.rotation.set((r() - 0.5) * 0.25, 0, 0.1 + (r() - 0.5) * 0.25); o.renderOrder = 7; holeG.add(o); rays.push(o); } }
  const holeLight = new THREE.SpotLight('#fff2d8', 0, 600, 0.55, 0.6, 1.0); holeLight.position.set(HOLE.x, HOLE.y - 2, HOLE.z); const holeT = new THREE.Object3D(); holeT.position.set(TOWER.x, 0, TOWER.z); G.add(holeLight, holeT); holeLight.target = holeT;

  // ======================= update =======================
  function update(t, { set = 'cave', baronChest = null } = {}) {
    eggU.time.value = t; updateEgg(t);
    updateBabies(t, set); updateDrill(t, set); updateMotes(t, set === 'cave' ? baronChest : null);
    for (const m of [rocks, shards, iron, deckBits, glints]) updatePool(m, t, set);
    updatePuffs(t, set);
    // the egg wall pulses with heartbeats; dims while the Baron drinks; cracks open at the end
    const eb = [BT.eggs, BT.eggs + 0.8, BT.eggs + 1.6, BT.eggs + 2.4, BT.hb, BT.hb + 0.9, BT.thumpA, BT.thumpB];
    const beat = beatAt(t, eb), drained = ramp(t, BT.drink, BT.drink + 2) * (1 - ramp(t, BT.answer - 0.5, BT.answer + 0.5));
    const cracked = t > BT.crackE + 0.15;
    EW.forEach(e => { const bb = beatAt(t, eb.map(x => x + e.ph)); e.o.visible = set === 'cave' && !cracked; e.o.scale.setScalar(e.sc * (1 + bb * 0.06)); e.gl.material.opacity = (0.35 + bb * 0.6) * (1 - drained * 0.7); e.inner.rotation.z = Math.sin(t * 2 + e.ph * 20) * 0.08; });
    eggWall.userData.shellM.emissiveIntensity = (0.1 + beat * 0.3) * (1 - drained * 0.6); eggWall.userData.innerM.emissiveIntensity = (0.7 + beat * 1.2) * (1 - drained * 0.5);
    world.towerMat.uniforms.pulse.value = beat * 0.5 * (t > BT.close - 1 ? 1 : 0); world.towerMat.uniforms.pulseCol.value.set('#ffd0a0');
    // breath
    const bo = breathOn(t); breathCone.visible = breathCore.visible = bo > 0 && set === 'cave';
    if (bo > 0) { shard.mouth.getWorldPosition(TV); const tgt = v3(DRILL.x, DY, headZ(t) + 6); const L = TV.distanceTo(tgt);
      for (const [c, w, op] of [[breathCone, 3.2, 0.5], [breathCore, 1.1, 0.7]]) { c.position.copy(TV); c.lookAt(tgt); c.scale.set(w * (0.6 + bo * 0.4), w * (0.6 + bo * 0.4), L * ease.out(ramp(t, BT.breath - 0.15, BT.breath + 0.35))); c.material.opacity = op * bo * (0.85 + 0.15 * Math.sin(t * 40)); } }
    // the ceiling hole and its light
    const hk = ramp(t, BT.boom - 0.1, BT.boom + 0.4), lk = ramp(t, BT.light - 0.3, BT.real + 0.5);
    holeG.visible = set === 'cave' && t > BT.hitC; holeSky.scale.setScalar(Math.max(0.01, hk));
    rayM.opacity = lk * 0.07; rays.forEach((r, i) => { r.scale.x = r.scale.z = 1 + 0.08 * Math.sin(t * 0.7 + i); });
    holeLight.intensity = set === 'cave' ? lk * 9000 : 0;
  }
  return { update, coatProp, egg, eggU, eggLight, eggHalo, eggShellM, beatAt, dragons, shard, mother, poseDragon, babies, sword, coat, coatM, rope, drill, head, headZ, drillPt, DY, eggWall, EW,
    holeG, holeLight, rays, burst, puff, shards, rocks, glints, breathOn };
}
