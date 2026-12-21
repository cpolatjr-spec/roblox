// Creatures and effects: fish schools, leaping fish, jellyfish, the shadows (crowd on the waves, climbers on the tower,
// the one in the boat), the giant eel, the black ship with sails of darkness (they burn away), cannon balls of darkness,
// lightning, lamp shards, rain, spray, bubbles, the stolen light pouring out of the lantern, and the hand props.
// Everything is computed from t (and the state S from the engine), never from the previous frame.
import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { rnd, noise2, fbm2, lerp, clamp01, ramp, bump, ease, v3, TOWER, SUNK, INT, UW, STEP_H, STEP_A, waveH } from './util.js';

const PI = Math.PI;
const NOISE = `float h(vec2 p){ return fract(sin(dot(p, vec2(127.1,311.7)))*43758.5453); }
  float n(vec2 p){ vec2 i=floor(p), f=fract(p); f=f*f*(3.-2.*f); return mix(mix(h(i),h(i+vec2(1,0)),f.x), mix(h(i+vec2(0,1)),h(i+vec2(1,1)),f.x), f.y); }
  float fb(vec2 p){ return n(p) * .5 + n(p * 2.1) * .25 + n(p * 4.3) * .125 + n(p * 8.7) * .0625; }`;
const HUES = ['#3ab8ff', '#3dff8a', '#ff5ad0', '#ffc83a'];             // blue, green, pink, gold

export function buildFx({ scene, world, tm, std, glowTex, softTex, BT }) {
  const FX = new THREE.Group(); scene.add(FX);
  const { mesh, glowM } = world;
  const M = new THREE.Matrix4(), Q = new THREE.Quaternion(), E = new THREE.Euler(), P = new THREE.Vector3(), Sc = new THREE.Vector3(), C = new THREE.Color();
  const hide = (im, i) => { M.makeScale(0, 0, 0); im.setMatrixAt(i, M); };
  const put = (im, i, x, y, z, rx, ry, rz, s, sy = s, sz = s) => { Q.setFromEuler(E.set(rx, ry, rz, 'YXZ')); M.compose(P.set(x, y, z), Q, Sc.set(s, sy, sz)); im.setMatrixAt(i, M); };
  const R = rnd(31);

  // ======================= fish =======================
  const fishG = (() => { const b = new THREE.SphereGeometry(0.5, 10, 6); b.scale(0.32, 0.42, 1.0); const t = new THREE.ConeGeometry(0.32, 0.55, 4); t.rotateX(-PI / 2); t.scale(0.25, 1, 1); t.translate(0, 0, -0.68); return mergeGeometries([b.toNonIndexed(), t.toNonIndexed()]); })();
  const NF = 900;
  const fish = new THREE.InstancedMesh(fishG, new THREE.MeshBasicMaterial({ color: '#ffffff', transparent: true, depthWrite: false, fog: false }), NF);
  fish.instanceColor = new THREE.InstancedBufferAttribute(new Float32Array(NF * 3), 3); fish.frustumCulled = false; fish.renderOrder = 2; FX.add(fish);
  const schools = []; for (let s = 0; s < 14; s++) schools.push({ r: 30 + R() * 55, y: -1.0 - R() * 3.5, w: (0.15 + R() * 0.2) * (s % 2 ? 1 : -1), a0: R() * 6, rad: 3 + R() * 5, cx: (R() - 0.5) * 30, cz: (R() - 0.5) * 30 });
  const fishD = Array.from({ length: NF }, (_, i) => ({ s: i % schools.length, ph: R() * 2 * PI, off: R() * 1.2, ry: R(), rr: R(), hue: R(), sz: 0.6 + R() * 0.7 }));
  // leaping fish: arcs out of the water with a spark trail
  const NL = 26, leapers = new THREE.InstancedMesh(fishG, new THREE.MeshBasicMaterial({ color: '#ffffff', fog: false }), NL); leapers.instanceColor = new THREE.InstancedBufferAttribute(new Float32Array(NL * 3), 3); leapers.frustumCulled = false; FX.add(leapers);
  const leapD = Array.from({ length: NL }, () => ({ a: R() * 2 * PI, r: 26 + R() * 50, per: 3 + R() * 4, ph: R() * 10, len: 6 + R() * 6, hgt: 2 + R() * 3, hue: R() }));
  const sparkN = 400, sparks = new THREE.InstancedMesh(new THREE.SphereGeometry(0.08, 5, 4), new THREE.MeshBasicMaterial({ color: '#ffffff', transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, fog: false }), sparkN);
  sparks.instanceColor = new THREE.InstancedBufferAttribute(new Float32Array(sparkN * 3), 3); sparks.frustumCulled = false; FX.add(sparks);

  // ======================= jellyfish =======================
  const bellG = (() => { const pts = []; for (let k = 0; k <= 12; k++) { const a = k / 12 * PI / 2; pts.push(new THREE.Vector2(Math.sin(a) * 1.0 * (1 + 0.1 * Math.sin(a * 6)), Math.cos(a) * 0.85)); } pts.push(new THREE.Vector2(0.85, -0.05)); return new THREE.LatheGeometry(pts, 20); })();
  const tentG = (() => { const parts = []; for (let k = 0; k < 7; k++) { const a = k / 7 * 2 * PI, c = new THREE.CylinderGeometry(0.03, 0.01, 3.2, 4); c.translate(Math.cos(a) * 0.55, -1.6, Math.sin(a) * 0.55); parts.push(c.toNonIndexed()); }
    const o = new THREE.CylinderGeometry(0.12, 0.05, 2.2, 6); o.translate(0, -1.1, 0); parts.push(o.toNonIndexed()); return mergeGeometries(parts); })();
  const NJ = 80;
  const jellyMat = new THREE.MeshBasicMaterial({ color: '#ffffff', transparent: true, opacity: 0.75, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide, fog: false });
  const bells = new THREE.InstancedMesh(bellG, jellyMat, NJ), tents = new THREE.InstancedMesh(tentG, jellyMat, NJ);
  for (const im of [bells, tents]) { im.instanceColor = new THREE.InstancedBufferAttribute(new Float32Array(NJ * 3), 3); im.frustumCulled = false; im.renderOrder = 3; FX.add(im); }
  // jellyfish drift in swarms (swarm 0 at JELLY0, where the jellyfish shot looks)
  const JC = Array.from({ length: 8 }, (_, c) => { const a = c * 0.785 + 0.3, r = c ? 34 + (c % 3) * 14 : 40; return [Math.cos(a) * r, Math.sin(a) * r]; });
  const jellyD = Array.from({ length: NJ }, (_, i) => { const c = JC[i % 8], a = R() * 2 * PI, r = Math.sqrt(R()) * 9; return { x: c[0] + Math.cos(a) * r, z: c[1] + Math.sin(a) * r, a: Math.atan2(c[1], c[0]), r: Math.hypot(...c), y: -0.8 - R() * 4.5, s: 0.7 + R() * 1.2, ph: R() * 6, gold: i % 3 === 0, drift: (R() - 0.5) * 0.4 }; });
  // a few close-up jellyfish for the hero shots are placed by the shot (S.jellyNear)

  // ======================= the shadows =======================
  const shadowU = { time: { value: 0 }, flash: { value: 0 } };
  function shadowMat(instanced) {
    return new THREE.ShaderMaterial({ uniforms: shadowU, transparent: true, depthWrite: true, side: THREE.FrontSide,
      vertexShader: `attribute vec4 glowc; varying vec3 vN, vV, vP; varying vec4 vG; ${instanced ? '' : 'uniform vec4 glowU;'}
        void main(){ ${instanced ? 'mat4 im = instanceMatrix; vG = glowc;' : 'mat4 im = mat4(1.); vG = glowU;'} vec4 w = modelMatrix * im * vec4(position, 1.); vP = position;
          vN = normalize(mat3(modelMatrix * im) * normal); vV = normalize(cameraPosition - w.xyz); gl_Position = projectionMatrix * viewMatrix * w; }`,
      fragmentShader: `uniform float time, flash; varying vec3 vN, vV, vP; varying vec4 vG; ${NOISE}
        void main(){ float rim = pow(clamp(1. - dot(normalize(vN), vV), 0., 1.), 2.5);
          float smoke = fb(vP.xy * 1.4 + vec2(0., -time * 0.8)) ;
          vec3 c = vec3(0.006, 0.004, 0.012) + vec3(0.25, 0.12, 0.45) * rim * (0.6 + flash * 2.) + vec3(0.04, 0.02, 0.08) * smoke;
          c = mix(c, vG.rgb * (0.6 + rim * 1.5 + smoke * 0.8), vG.a);
          float a = smoothstep(0.0, 1.2, vP.y + 0.6 + smoke * 0.8);
          gl_FragColor = vec4(c, a); }` });
  }
  if (!THREE.ShaderMaterial.prototype._shadowFix) THREE.ShaderMaterial.prototype._shadowFix = true;
  const shadowG = (() => { const parts = [];
    const add = (g, x, y, z, rx = 0, rz = 0) => { g.rotateX(rx); g.rotateZ(rz); g.translate(x, y, z); parts.push(g.toNonIndexed()); };
    add(new THREE.CapsuleGeometry(0.55, 3.6, 6, 10), 0, 4.6, 0);                       // long thin body
    add(new THREE.SphereGeometry(0.62, 14, 10), 0, 7.4, 0);                              // head
    add(new THREE.CapsuleGeometry(0.16, 3.6, 4, 6), 0.78, 4.3, 0, 0, 0.08);              // arms hanging down
    add(new THREE.CapsuleGeometry(0.16, 3.6, 4, 6), -0.78, 4.3, 0, 0, -0.08);
    add(new THREE.CapsuleGeometry(0.2, 2.2, 4, 6), 0.3, 1.4, 0); add(new THREE.CapsuleGeometry(0.2, 2.2, 4, 6), -0.3, 1.4, 0);
    const g = mergeGeometries(parts); g.deleteAttribute('uv'); return g; })();
  const eyeG = (() => { const a = new THREE.SphereGeometry(0.13, 8, 6); a.scale(1, 0.75, 0.5); a.translate(0.24, 7.5, 0.55); const b = a.clone(); b.translate(-0.48, 0, 0); return mergeGeometries([a, b]); })();
  const NS = 300;
  const shadows = new THREE.InstancedMesh(shadowG, shadowMat(true), NS); shadows.frustumCulled = false; FX.add(shadows);
  const glowA = new THREE.InstancedBufferAttribute(new Float32Array(NS * 4), 4); shadows.geometry = shadowG.clone(); shadows.geometry.setAttribute('glowc', glowA);
  const eyeMat = new THREE.MeshBasicMaterial({ color: '#ffffff', fog: false }); const eyes = new THREE.InstancedMesh(eyeG, eyeMat, NS); eyes.frustumCulled = false; FX.add(eyes);
  eyes.instanceColor = new THREE.InstancedBufferAttribute(new Float32Array(NS * 3), 3);
  const shD = Array.from({ length: NS }, (_, i) => { const a = R() * 2 * PI, r = 34 + Math.pow(R(), 0.7) * 170; return { a, r, x: Math.cos(a) * r, z: Math.sin(a) * r, ry0: R() * 6, rise: R() * 2.5, s: 0.85 + R() * 0.4, ph: R() * 6, hue: i % 4, delay: R() }; });
  // climbers on the tower wall
  const NC = 46, climbers = new THREE.InstancedMesh(shadowG, shadowMat(true), NC), cEyes = new THREE.InstancedMesh(eyeG, eyeMat, NC);
  climbers.geometry = shadowG.clone(); climbers.geometry.setAttribute('glowc', new THREE.InstancedBufferAttribute(new Float32Array(NC * 4), 4));
  cEyes.instanceColor = new THREE.InstancedBufferAttribute(new Float32Array(NC * 3).fill(2.2), 3);
  for (const im of [climbers, cEyes]) { im.frustumCulled = false; FX.add(im); }
  const clD = Array.from({ length: NC }, () => ({ a: R() * 2 * PI, y0: TOWER.base - 6 - R() * 10, sp: 1.6 + R() * 1.4, ph: R() * 6 }));
  // shadow figures behind the stairway windows (the INT set): hands on the glass
  const NW = 16, winSh = new THREE.InstancedMesh(shadowG, shadowMat(true), NW), wEyes = new THREE.InstancedMesh(eyeG, eyeMat, NW);
  winSh.geometry = shadowG.clone(); winSh.geometry.setAttribute('glowc', new THREE.InstancedBufferAttribute(new Float32Array(NW * 4), 4));
  wEyes.instanceColor = new THREE.InstancedBufferAttribute(new Float32Array(NW * 3).fill(2.2), 3);
  for (const im of [winSh, wEyes]) { im.frustumCulled = false; FX.add(im); }
  // the one shadow that sits in the boat and points (articulated)
  const SB = new THREE.Group(); FX.add(SB); const sbMat = shadowMat(false); sbMat.uniforms = { ...shadowU, glowU: { value: new THREE.Vector4(0, 0, 0, 0) } };
  const sbBody = new THREE.Mesh((() => { const g = new THREE.CapsuleGeometry(0.55, 3.0, 6, 10); g.translate(0, 2.2, 0); return g; })(), sbMat); SB.add(sbBody);
  const sbHead = new THREE.Mesh(new THREE.SphereGeometry(0.62, 14, 10), sbMat); sbHead.position.y = 4.9; SB.add(sbHead);
  const sbEyes = new THREE.Mesh(eyeG.clone().translate(0, -7.5 + 4.95, 0), new THREE.MeshBasicMaterial({ color: new THREE.Color(2.2, 2.2, 2.4) })); SB.add(sbEyes);
  const sbArms = []; for (const s of [1, -1]) { const piv = new THREE.Group(); piv.position.set(s * 0.75, 3.6, 0); SB.add(piv); const a = new THREE.Mesh((() => { const g = new THREE.CapsuleGeometry(0.15, 3.2, 4, 6); g.translate(0, -1.7, 0); return g; })(), sbMat); piv.add(a); sbArms.push(piv); }
  for (const s of [1, -1]) { const l = new THREE.Mesh((() => { const g = new THREE.CapsuleGeometry(0.18, 2.0, 4, 6); g.translate(0, -1.0, 0); return g; })(), sbMat); l.position.set(s * 0.3, 0.8, 0); l.rotation.x = -1.4; SB.add(l); }

  // ======================= the giant eel (underwater set) =======================
  const EEL = new THREE.Group(); FX.add(EEL);
  const EN = 60, ERAD = 14;
  const eelG = new THREE.CylinderGeometry(1, 1, 1, ERAD, EN - 1, true); const eelBase = eelG.attributes.position.array.slice();
  const eelM = new THREE.MeshStandardMaterial({ color: '#7a9a60', roughness: 0.45, metalness: 0.1, emissive: '#1c3418', map: (() => { const c = document.createElement('canvas'); c.width = 64; c.height = 256; const g = c.getContext('2d'); g.fillStyle = '#6a7a50'; g.fillRect(0, 0, 64, 256); for (let k = 0; k < 90; k++) { g.fillStyle = k % 3 ? '#2a3424' : '#a8b070'; g.beginPath(); g.arc(R() * 64, R() * 256, 2 + R() * 5, 0, 7); g.fill(); } g.fillStyle = '#c8c890'; g.fillRect(0, 0, 14, 256); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(1, 4); return t; })() });
  const eelBody = new THREE.Mesh(eelG, eelM); eelBody.frustumCulled = false; EEL.add(eelBody);
  const eelHead = new THREE.Group(); EEL.add(eelHead);
  mesh(new THREE.SphereGeometry(1.5, 16, 12), eelM, eelHead, 0, 0.2, 0.6).scale.set(1, 0.8, 1.6);
  const jawU = new THREE.Group(); jawU.position.set(0, 0.2, 1.4); eelHead.add(jawU); const jawL = new THREE.Group(); jawL.position.set(0, -0.3, 1.2); eelHead.add(jawL);
  mesh(new THREE.BoxGeometry(2.2, 0.7, 3.2), eelM, jawU, 0, 0.1, 1.5); mesh(new THREE.BoxGeometry(2.0, 0.6, 3.0), eelM, jawL, 0, -0.2, 1.4);
  const toothM = std('#f0ecd8', { roughness: 0.3 });
  for (let k = 0; k < 9; k++) { for (const s of [-1, 1]) { const tU = mesh(new THREE.ConeGeometry(0.12, 0.6, 5), toothM, jawU, s * 0.95, -0.45, 0.3 + k * 0.32); tU.rotation.x = PI; mesh(new THREE.ConeGeometry(0.12, 0.55, 5), toothM, jawL, s * 0.85, 0.32, 0.3 + k * 0.3); } }
  const mouthIn = mesh(new THREE.BoxGeometry(1.8, 0.5, 2.6), std('#5a1a1a'), jawL, 0, 0.05, 1.3);
  for (const s of [-1, 1]) { mesh(new THREE.SphereGeometry(0.32, 10, 8), glowM('#ffe040', 4), eelHead, s * 1.05, 0.75, 1.5, false); mesh(new THREE.SphereGeometry(0.14, 8, 6), std('#000'), eelHead, s * 1.2, 0.8, 1.72, false); }
  const eelSpine = (u, t, S) => S.eelSpine(u, t);       // provided by the engine/story (path of the eel)

  // ======================= the black ship =======================
  const SHIP = new THREE.Group(); FX.add(SHIP);
  const shipStage = new THREE.Group(); SHIP.add(shipStage);   // rolls/pitches; the keeper stands on it (deck y = 6, bow +z)
  const blackW = tm('wood', '#1a1a1e'), blackW2 = tm('wood', '#26262c'), iron = std('#1a1a1c', { metalness: 0.8, roughness: 0.4 });
  { const s = new THREE.Shape(); s.moveTo(0, 26); s.bezierCurveTo(6.5, 16, 7, 2, 6.2, -20); s.lineTo(-6.2, -20); s.bezierCurveTo(-7, 2, -6.5, 16, 0, 26);
    const g = new THREE.ExtrudeGeometry(s, { depth: 8, bevelEnabled: false, curveSegments: 20 }); g.rotateX(PI / 2); g.translate(0, 6.5, 0);
    const p = g.attributes.position; for (let i = 0; i < p.count; i++) { const y = p.getY(i), k = clamp01((y + 1.5) / 8); p.setX(i, p.getX(i) * (0.35 + 0.65 * Math.pow(k, 0.6))); p.setY(i, y + Math.pow(p.getZ(i) / 26, 2) * 2.5); }
    g.computeVertexNormals(); mesh(g, blackW, shipStage, 0, -0.5, 0); }
  mesh(new THREE.BoxGeometry(11.5, 0.3, 40), blackW2, shipStage, 0, 6, 1);
  mesh(new THREE.BoxGeometry(12.5, 5, 9), blackW, shipStage, 0, 8.5, -16);                                     // stern castle
  for (const s of [-1, 1]) for (let z = -18; z < 22; z += 2.2) mesh(new THREE.BoxGeometry(0.25, 1.4, 0.25), blackW2, shipStage, s * 5.8 * (1 - Math.max(0, z - 12) / 20), 6.9, z);
  mesh(new THREE.CylinderGeometry(0.3, 0.5, 18, 8), blackW, shipStage, 0, 9, 30).rotation.x = 1.25;           // bowsprit
  const shipLights = []; for (const [x, y, z] of [[5.5, 11.5, -20], [-5.5, 11.5, -20], [0, 8, 26]]) { const l = mesh(new THREE.SphereGeometry(0.4, 8, 6), glowM('#a060ff', 3), shipStage, x, y, z, false); shipLights.push(l, world.sprite('#9050ff', 6, shipStage, [x, y, z], 0.6)); }
  // cannons along both sides
  const cannonP = []; for (const s of [-1, 1]) for (let k = 0; k < 5; k++) { const z = -10 + k * 5, c = mesh(new THREE.CylinderGeometry(0.4, 0.5, 2.6, 10), iron, shipStage, s * 6.6, 4.2, z); c.rotation.z = s * PI / 2; cannonP.push([s * 7.8, 4.2, z]); }
  // masts, yards and the sails of darkness (they burn away)
  const sailU = { time: { value: 0 }, burn: { value: 0 }, flash: { value: 0 } };
  const sailM = new THREE.ShaderMaterial({ uniforms: sailU, transparent: true, side: THREE.DoubleSide, depthWrite: false,
    vertexShader: 'varying vec2 vUv; uniform float time; void main(){ vUv = uv; vec3 p = position; p.z += sin(uv.y * 3.1416) * (1.6 + 0.4 * sin(time * 1.3 + uv.x * 3.)) * (0.5 + 0.5 * sin(uv.x * 3.1416)); gl_Position = projectionMatrix * modelViewMatrix * vec4(p, 1.); }',
    fragmentShader: `uniform float time, burn, flash; varying vec2 vUv; ${NOISE}
      void main(){ vec2 q = vUv * vec2(3., 4.);
        float sm = fb(q + vec2(time * 0.15, -time * 0.4)) + fb(q * 2.3 - vec2(0., time * 0.6)) * 0.5;
        float edge = min(min(vUv.x, 1. - vUv.x), min(vUv.y, 1. - vUv.y));
        float a = smoothstep(0.0, 0.12 + 0.1 * fb(q * 1.7 + time * 0.3), edge + (sm - 0.7) * 0.12);
        vec3 c = vec3(0.004, 0.002, 0.01) + vec3(0.12, 0.03, 0.22) * pow(max(sm * 0.66, 0.), 3.) * 1.6;
        float bn = fb(vUv * 5. + 3.) * 0.8 + (1. - vUv.y) * 0.25;
        float th = burn * 1.35 - 0.1;
        float hole = smoothstep(th - 0.02, th, bn);
        float rim = smoothstep(th - 0.12, th - 0.02, bn) * (1. - smoothstep(th - 0.02, th + 0.03, bn)) * step(0.001, burn);
        c += vec3(2.4, 1.2, 0.3) * rim * 2.5 + vec3(1., 0.8, 0.5) * flash * 0.2;
        a *= mix(1., hole, step(0.001, burn)); a = max(a * 0.96, rim);
        gl_FragColor = vec4(c, a); }` });
  for (const [z, hgt, w] of [[10, 30, 15], [-2, 36, 18], [-13, 26, 13]]) {
    mesh(new THREE.CylinderGeometry(0.4, 0.6, hgt, 10), blackW, shipStage, 0, 6 + hgt / 2, z);
    for (const [y, sw, sh] of [[6 + hgt * 0.42, w, hgt * 0.34], [6 + hgt * 0.78, w * 0.75, hgt * 0.26]]) {
      mesh(new THREE.CylinderGeometry(0.2, 0.2, sw + 1, 6), blackW, shipStage, 0, y + sh / 2, z).rotation.z = PI / 2;
      const s = new THREE.Mesh(new THREE.PlaneGeometry(sw, sh, 12, 10), sailM); s.position.set(0, y, z + 0.3); shipStage.add(s); s.renderOrder = 6; }
    const flag = new THREE.Mesh(new THREE.PlaneGeometry(3, 1.4, 6, 2), sailM); flag.position.set(1.5, 6 + hgt + 0.8, z); shipStage.add(flag); }
  // wisps of darkness trailing from the sails
  const wispN = 60, wisps = []; for (let k = 0; k < wispN; k++) { const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: softTex, color: '#0a0610', transparent: true, opacity: 0.5, depthWrite: false })); shipStage.add(s); wisps.push({ s, x: (R() - 0.5) * 16, y: 14 + R() * 24, z: -14 + R() * 26, ph: R() }); }

  // cannon balls of darkness: black orbs with purple smoke trails, splashing dark water
  const NB = 12, balls = new THREE.InstancedMesh(new THREE.SphereGeometry(0.9, 12, 8), new THREE.MeshBasicMaterial({ color: '#05020a' }), NB); balls.frustumCulled = false; FX.add(balls);
  const trailN = 240, trails = new THREE.InstancedMesh(new THREE.SphereGeometry(0.5, 6, 4), new THREE.MeshBasicMaterial({ color: '#2a0a4a', transparent: true, opacity: 0.6, depthWrite: false }), trailN); trails.frustumCulled = false; FX.add(trails);

  // ======================= lightning, shards, rain, spray, bubbles =======================
  const boltM = new THREE.MeshBasicMaterial({ color: new THREE.Color(4, 4, 6), fog: false });
  function boltMesh(from, to, seed, branches = 3) {
    const r = rnd(seed), pts = [], n = 18; for (let k = 0; k <= n; k++) { const p = from.clone().lerp(to, k / n); if (k && k < n) p.add(v3((r() - 0.5) * 9, (r() - 0.5) * 3, (r() - 0.5) * 9)); pts.push(p); }
    const parts = [new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts, false, 'catmullrom', 0.1), 80, 0.35, 4)];
    for (let b = 0; b < branches; b++) { const i = 2 + Math.floor(r() * (n - 6)), p0 = pts[i], bp = [p0]; for (let k = 1; k < 6; k++) bp.push(bp[k - 1].clone().add(v3((r() - 0.5) * 12, -6 - r() * 6, (r() - 0.5) * 12))); parts.push(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(bp), 24, 0.18, 3)); }
    const m = new THREE.Mesh(mergeGeometries(parts), boltM); m.visible = false; FX.add(m); return m; }
  const RY = world.RY;
  const mainBolt = boltMesh(v3(30, 420, -60), v3(0, RY + 11, 0), 5, 4);
  const farBolts = [[-260, -380, 11], [320, -300, 12], [-150, 420, 13], [400, 200, 14], [-420, 60, 15]].map(([x, z, s]) => boltMesh(v3(x * 0.8, 500, z * 0.8), v3(x, 0, z), s, 3));
  const boltLight = new THREE.PointLight('#c8c0ff', 0, 400, 1.2); boltLight.position.set(10, 150, -20); FX.add(boltLight);
  const NSH = 260, shards = new THREE.InstancedMesh((() => { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute([0, 0.35, 0, -0.25, -0.2, 0, 0.3, -0.15, 0], 3)); g.computeVertexNormals(); return g; })(),
    new THREE.MeshStandardMaterial({ color: '#fff0d0', emissive: '#ffb050', emissiveIntensity: 2, roughness: 0.05, metalness: 0.2, side: THREE.DoubleSide }), NSH); shards.frustumCulled = false; FX.add(shards);
  const shardD = Array.from({ length: NSH }, () => { const a = R() * 2 * PI, e = (R() - 0.3) * 1.2, sp = 8 + R() * 22; return { v: v3(Math.cos(a) * Math.cos(e) * sp, Math.sin(e) * sp + 6, Math.sin(a) * Math.cos(e) * sp), rot: v3(R() * 9, R() * 9, R() * 9), s: 0.5 + R() * 1.4 }; });
  const NR = 2600, rain = new THREE.InstancedMesh(new THREE.BoxGeometry(0.03, 1.6, 0.03), new THREE.MeshBasicMaterial({ color: '#a8b0d8', transparent: true, opacity: 0.35, depthWrite: false }), NR); rain.frustumCulled = false; FX.add(rain);
  const rainD = Array.from({ length: NR }, () => [R() * 2 - 1, R(), R() * 2 - 1, R()]);
  const NSP = 500, spray = new THREE.InstancedMesh(new THREE.SphereGeometry(0.3, 6, 4), new THREE.MeshStandardMaterial({ color: '#c8d4f0', emissive: '#2a3050', roughness: 0.2, transparent: true, opacity: 0.8 }), NSP); spray.frustumCulled = false; FX.add(spray);
  const NBB = 400, bubbles = new THREE.InstancedMesh(new THREE.SphereGeometry(0.12, 8, 6), new THREE.MeshStandardMaterial({ color: '#d8f4ff', emissive: '#4a8aa0', roughness: 0.05, transparent: true, opacity: 0.6, depthWrite: false }), NBB); bubbles.frustumCulled = false; FX.add(bubbles);
  const bubD = Array.from({ length: NBB }, () => [R(), R(), R(), R()]);

  // glass bits from the stairway window that cracks
  const glassBits = new THREE.InstancedMesh(new THREE.TetrahedronGeometry(0.12, 0), new THREE.MeshStandardMaterial({ color: '#d0e0ff', roughness: 0.05, metalness: 0.3, emissive: '#304060' }), 80); glassBits.frustumCulled = false; FX.add(glassBits);
  const gbD = Array.from({ length: 80 }, () => [R() - 0.5, R(), R() - 0.5, R() * 9]);
  const crackTex = (() => { const c = document.createElement('canvas'); c.width = c.height = 256; const g = c.getContext('2d'); g.strokeStyle = 'rgba(230,240,255,0.95)'; g.lineWidth = 2;
    const r = rnd(4); for (let k = 0; k < 16; k++) { let x = 128, y = 128; const a = k / 16 * 2 * PI + r() * 0.3; g.beginPath(); g.moveTo(x, y); for (let j = 0; j < 7; j++) { x += Math.cos(a + (r() - 0.5) * 0.8) * 20; y += Math.sin(a + (r() - 0.5) * 0.8) * 20; g.lineTo(x, y); } g.stroke(); }
    for (let k = 1; k < 5; k++) { g.beginPath(); for (let j = 0; j <= 16; j++) { const a = j / 16 * 2 * PI, rr = k * 26 + r() * 8; g.lineTo(128 + Math.cos(a) * rr, 128 + Math.sin(a) * rr); } g.stroke(); }
    const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t; })();
  const crackM = new THREE.Mesh(new THREE.PlaneGeometry(1.4, 2.2), new THREE.MeshBasicMaterial({ map: crackTex, transparent: true, depthWrite: false })); crackM.visible = false; FX.add(crackM);

  // ======================= the stolen light: the old keeper's lantern and its streams =======================
  const NLS = 700, lights = new THREE.InstancedMesh(new THREE.SphereGeometry(0.22, 6, 5), new THREE.MeshBasicMaterial({ color: '#ffffff', transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, fog: false }), NLS);
  lights.instanceColor = new THREE.InstancedBufferAttribute(new Float32Array(NLS * 3), 3); lights.frustumCulled = false; FX.add(lights);
  const lightD = Array.from({ length: NLS }, (_, i) => ({ to: Math.floor(R() * NS), d: R() * 1.6, dur: 1.4 + R() * 1.2, arc: 6 + R() * 18, hue: i % 4 }));
  function keeperLantern() {
    const g = new THREE.Group(); const brass = std('#7a6a40', { metalness: 0.9, roughness: 0.35 });
    mesh(new THREE.TorusGeometry(0.35, 0.05, 6, 16), brass, g, 0, 0.35, 0).rotation.x = 0;
    mesh(new THREE.CylinderGeometry(0.45, 0.5, 0.2, 10), brass, g, 0, -1.3, 0); mesh(new THREE.ConeGeometry(0.55, 0.5, 10), brass, g, 0, 0.0, 0);
    const glassL = mesh(new THREE.CylinderGeometry(0.42, 0.42, 1.0, 10, 1, true), new THREE.MeshPhysicalMaterial({ color: '#e0f0ff', roughness: 0.05, transparent: true, opacity: 0.3, side: THREE.DoubleSide, depthWrite: false }), g, 0, -0.75, 0, false);
    for (let k = 0; k < 4; k++) { const a = k / 4 * 2 * PI; mesh(new THREE.BoxGeometry(0.06, 1.0, 0.06), brass, g, Math.cos(a) * 0.43, -0.75, Math.sin(a) * 0.43, false); }
    const swirl = []; for (let k = 0; k < 18; k++) { const m = mesh(new THREE.SphereGeometry(0.08, 6, 4), new THREE.MeshBasicMaterial({ color: new THREE.Color(HUES[k % 4]).multiplyScalar(3), fog: false }), g, 0, -0.75, 0, false); swirl.push(m); }
    const halo = world.sprite('#ffffff', 3, g, [0, -0.75, 0], 0.8);
    const pl = new THREE.PointLight('#c8a0ff', 60, 20, 1.5); pl.position.y = -0.75; g.add(pl);
    g.userData = { swirl, halo, glassL, pl }; return g;
  }
  const kLantern = keeperLantern();
  const lanternShards = new THREE.InstancedMesh(shards.geometry, new THREE.MeshStandardMaterial({ color: '#e0f0ff', emissive: '#a0c0ff', emissiveIntensity: 1, side: THREE.DoubleSide }), 30); lanternShards.frustumCulled = false; FX.add(lanternShards);

  // ======================= hand props =======================
  function heroLantern() { const g = new THREE.Group(); const iron2 = std('#2a2a2e', { metalness: 0.8, roughness: 0.4 });
    mesh(new THREE.TorusGeometry(0.3, 0.04, 6, 14), iron2, g, 0, 0.3, 0); mesh(new THREE.CylinderGeometry(0.4, 0.45, 0.15, 10), iron2, g, 0, -1.25, 0); mesh(new THREE.ConeGeometry(0.48, 0.45, 10), iron2, g, 0, -0.05, 0);
    mesh(new THREE.CylinderGeometry(0.36, 0.36, 0.9, 10, 1, true), new THREE.MeshPhysicalMaterial({ color: '#fff0d0', roughness: 0.05, transparent: true, opacity: 0.25, side: THREE.DoubleSide, depthWrite: false }), g, 0, -0.75, 0, false);
    const fl = mesh(new THREE.SphereGeometry(0.16, 8, 6), glowM('#ffb040', 8), g, 0, -0.75, 0, false); fl.scale.set(1, 1.6, 1);
    const halo = world.sprite('#ffa040', 3.2, g, [0, -0.75, 0], 0.9); const pl = new THREE.PointLight('#ffa040', 70, 22, 1.5); pl.position.y = -0.75; g.add(pl); g.userData = { fl, halo, pl }; return g; }
  function crystal(size = 0.5) { const g = new THREE.Group(); const m = new THREE.MeshStandardMaterial({ color: '#a0f4ff', emissive: '#50e0ff', emissiveIntensity: 3, roughness: 0.1, metalness: 0.1, transparent: true, opacity: 0.92 });
    const c = mesh(new THREE.OctahedronGeometry(size, 0), m, g, 0, 0, 0, false); c.scale.set(0.8, 1.5, 0.8); for (let k = 0; k < 3; k++) { const s = mesh(new THREE.OctahedronGeometry(size * 0.5, 0), m, g, Math.cos(k * 2.1) * size * 0.6, -size * 0.4, Math.sin(k * 2.1) * size * 0.6, false); s.scale.set(0.7, 1.4, 0.7); s.rotation.z = Math.cos(k * 2.1) * 0.6; }
    const halo = world.sprite('#60e8ff', size * 9, g, [0, 0, 0], 0.9); const pl = new THREE.PointLight('#60e8ff', 120, 30, 1.4); g.add(pl); g.userData = { c, halo, pl, m }; return g; }
  function keyProp() { const g = new THREE.Group(); const rust = std('#8a4a2a', { metalness: 0.6, roughness: 0.7 }); mesh(new THREE.TorusGeometry(0.22, 0.06, 6, 14), rust, g, 0, -0.2, 0.2);
    mesh(new THREE.CylinderGeometry(0.05, 0.05, 1.0, 6), rust, g, 0, -0.2, 0.85).rotation.x = PI / 2; mesh(new THREE.BoxGeometry(0.05, 0.25, 0.2), rust, g, 0, -0.32, 1.25); return g; }
  function paperProp() { const g = new THREE.Group(); const c = document.createElement('canvas'); c.width = 512; c.height = 640; const x = c.getContext('2d');
    x.fillStyle = '#efe2c0'; x.fillRect(0, 0, 512, 640); for (let k = 0; k < 400; k++) { x.fillStyle = `rgba(120,90,40,${Math.random() * 0.06})`; x.fillRect(Math.random() * 512, Math.random() * 640, 6, 6); }
    x.fillStyle = '#2a1a0a'; x.font = 'italic 700 52px Georgia, serif'; x.textAlign = 'center';
    ['Keep the light', 'burning.', '', 'No matter what', 'you see in', 'the water.'].forEach((l, i) => x.fillText(l, 256, 130 + i * 72));
    x.strokeStyle = 'rgba(90,60,20,0.5)'; x.lineWidth = 6; x.strokeRect(14, 14, 484, 612);
    const t = new THREE.CanvasTexture(c); t.flipY = false; t.colorSpace = THREE.SRGBColorSpace; const pg = new THREE.PlaneGeometry(1.6, 2.0, 6, 6); const p = pg.attributes.position; for (let i = 0; i < p.count; i++) p.setZ(i, Math.sin(p.getX(i) * 2.2) * 0.06);
    const m = mesh(pg, new THREE.MeshStandardMaterial({ map: t, side: THREE.DoubleSide, roughness: 0.9, emissive: '#30281a', emissiveMap: t, emissiveIntensity: 0.6 }), g, 0, -0.4, 0.6, false); m.rotation.set(0.5, Math.PI, 0); return g; }
  const bigCrystal = crystal(1.0); FX.add(bigCrystal);
  // the note as an insert shot: a flat sheet that always faces the camera, upright
  const noteMesh = (() => { const src = paperProp().children[0].material.map.image; const t = new THREE.CanvasTexture(src); t.colorSpace = THREE.SRGBColorSpace;
    const m = new THREE.Mesh(new THREE.PlaneGeometry(1.6, 2.0), new THREE.MeshStandardMaterial({ map: t, roughness: 0.9, emissive: '#ffffff', emissiveMap: t, emissiveIntensity: 0.35, side: THREE.DoubleSide })); m.visible = false; FX.add(m); return m; })();   // the crystal in the wreck's hold and, later, in the lamp

  // ======================= update =======================
  const tmpV = new THREE.Vector3(), tmp2 = new THREE.Vector3();
  function hueCol(k, mul = 1) { return C.set(HUES[k]).multiplyScalar(mul); }
  function update(t, S) {
    shadowU.time.value = t; shadowU.flash.value = S.flash; sailU.time.value = t; sailU.burn.value = S.burn; sailU.flash.value = S.flash;
    const sea = S.set === 'sea';
    // ---- fish ----
    fish.visible = sea && (S.fishK > 0.001 || S.fireworks > 0);
    if (fish.visible) {
      for (let i = 0; i < NF; i++) { const d = fishD[i], sc = schools[d.s];
        const a = sc.a0 + sc.w * t + d.ph * 0.12, rr = sc.r + Math.sin(d.ph * 3 + t * 0.7) * sc.rad * d.off;
        let x = sc.cx + Math.cos(a) * rr, z = sc.cz + Math.sin(a) * rr, y = sc.y + Math.sin(d.ph * 5 + t * 1.3) * 1.2 * d.off;
        let ry = Math.atan2(-Math.sin(a) * Math.sign(sc.w), Math.cos(a) * Math.sign(sc.w)) * -1 + PI / 2 + Math.sin(t * 9 + d.ph) * 0.15;
        let s = d.sz * clamp01(S.fishK * 1.6 - d.rr * 0.6);
        let col = C.setRGB(0.9, 1.25, 1.5).lerp(new THREE.Color(0.4, 1.2, 1.6), d.hue * 0.5);
        if (S.fireworks > 0) { const sh = shD[i % NS], k = ease.out(clamp01((S.fireworks - d.rr * 0.25) * 1.4));
          const fa = t * (0.5 + d.ry) * (i % 2 ? 1 : -1) + d.ph, fr = 20 + d.off * 50 + Math.sin(t + d.ph) * 6;
          const fx = Math.cos(fa) * fr, fz = Math.sin(fa) * fr, fy = -1.0 - d.off * 2 + Math.sin(t * 2 + d.ph) * 0.8;
          x = lerp(sh.x, fx, k); z = lerp(sh.z, fz, k); y = lerp(3, fy, k); ry = Math.atan2(-Math.sin(fa), Math.cos(fa)) * -1 + PI / 2 * (i % 2 ? 1 : -1);
          s = d.sz * Math.min(1, S.fireworks * 3) * 1.2; hueCol(i % 4, 2.2); col = C; }
        put(fish, i, x, y, z, 0, ry, Math.sin(t * 7 + d.ph) * 0.1, s); fish.setColorAt(i, col);
      }
      fish.instanceMatrix.needsUpdate = true; fish.instanceColor.needsUpdate = true;
    }
    leapers.visible = sparks.visible = sea && (S.fishK > 0.5 || S.fireworks > 0.2);
    if (leapers.visible) { let sp = 0;
      for (let i = 0; i < NL; i++) { const d = leapD[i], u = ((t + d.ph) % d.per) / d.per * 2.2;
        if (u > 1) { hide(leapers, i); continue; }
        const a = d.a + Math.floor((t + d.ph) / d.per) * 0.7, dir = v3(-Math.sin(a), 0, Math.cos(a)), base = v3(Math.cos(a) * d.r, 0, Math.sin(a) * d.r);
        const p = base.clone().addScaledVector(dir, (u - 0.5) * d.len); p.y = Math.sin(u * PI) * d.hgt - 0.3;
        const pitch = -Math.cos(u * PI) * 1.0;
        put(leapers, i, p.x, p.y, p.z, pitch, Math.atan2(dir.x, dir.z), 0, 1.3);
        leapers.setColorAt(i, S.fireworks > 0 ? hueCol(i % 4, 2.5) : C.setRGB(1.2, 1.5, 1.8));
        for (let k = 0; k < 14 && sp < sparkN; k++, sp++) { const uu = u - k * 0.03; if (uu < 0) { hide(sparks, sp); continue; } const q = base.clone().addScaledVector(dir, (uu - 0.5) * d.len); q.y = Math.sin(uu * PI) * d.hgt - 0.3 - k * 0.04;
          put(sparks, sp, q.x, q.y, q.z, 0, 0, 0, (1 - k / 14) * 1.2); sparks.setColorAt(sp, S.fireworks > 0 ? hueCol((i + k) % 4, 3) : C.setRGB(0.6, 1.6, 2.0)); } }
      for (; sp < sparkN; sp++) hide(sparks, sp);
      for (const im of [leapers, sparks]) { im.instanceMatrix.needsUpdate = true; im.instanceColor.needsUpdate = true; } }
    // ---- jellyfish ----
    bells.visible = tents.visible = sea && (S.jellyK > 0.001 || S.fireworks > 0);
    if (bells.visible) for (let i = 0; i < NJ; i++) { const d = jellyD[i];
      const pul = Math.sin(t * 2.4 + d.ph);
      let x = d.x + Math.sin(t * 0.13 + d.ph) * 1.5 + t * d.drift * 0.1, z = d.z + Math.cos(t * 0.11 + d.ph) * 1.5, y = d.y + Math.sin(t * 0.6 + d.ph) * 0.6 + Math.max(0, pul) * 0.2;
      let s = d.s * clamp01(S.jellyK * 1.5 - (d.ph / 6) * 0.5); let col = d.gold ? C.setRGB(2.0, 1.4, 0.4) : C.setRGB(2.0, 0.6, 1.4);
      if (S.fireworks > 0) { const sh = shD[(i * 3) % NS], k = ease.out(clamp01(S.fireworks * 1.3 - (i % 5) * 0.08)); const fa = d.a + t * 0.25, fr = 18 + (i % 7) * 7;
        x = lerp(sh.x, Math.cos(fa) * fr, k); z = lerp(sh.z, Math.sin(fa) * fr, k); y = lerp(3, -1.5 - (i % 3) * 1.2 + Math.sin(t + i) * 0.6, k); s = d.s * Math.min(1, S.fireworks * 3) * 1.2; col = hueCol((i + 2) % 4, 2.2); }
      put(bells, i, x, y, z, 0, d.ph, 0, s * (1 + pul * 0.12), s * (1 - pul * 0.15), s * (1 + pul * 0.12)); bells.setColorAt(i, col);
      put(tents, i, x, y, z, Math.sin(t * 1.2 + d.ph) * 0.1, d.ph, Math.cos(t + d.ph) * 0.1, s, s * (1 + pul * 0.1), s); tents.setColorAt(i, col.clone().multiplyScalar(0.6)); }
    if (bells.visible) for (const im of [bells, tents]) { im.instanceMatrix.needsUpdate = true; im.instanceColor.needsUpdate = true; }
    // ---- shadows on the waves ----
    shadows.visible = eyes.visible = sea && S.shadowsK > 0;
    if (shadows.visible) {
      for (let i = 0; i < NS; i++) { const d = shD[i];
        const riseK = ease.out(clamp01((S.shadowsK - d.rise * 0.25) * 1.6));
        const wy = waveH(d.x, d.z, t, S.swell);
        const faceL = Math.atan2(-d.x, -d.z), ry = lerp(d.ry0, faceL, S.turnK) + Math.sin(t * 0.5 + d.ph) * 0.06;
        let x = d.x, z = d.z; if (S.gather > 0) { const k = ease.io(clamp01(S.gather - d.delay * 0.3)); const rr = lerp(d.r, 30 + (d.r - 34) * 0.18, k); x = Math.cos(d.a) * rr; z = Math.sin(d.a) * rr; }
        if (S.follow) { const f = S.follow; const k = (i % 9); const ang = d.a, rr = 9 + (i % 23) * 1.6; x = f.x + Math.cos(ang) * rr; z = f.z + Math.sin(ang) * rr; }
        let s = d.s * (S.shrink ? 1 - ease.in(clamp01(S.shrink * 1.4 - d.delay * 0.4)) : 1);
        { const dx = x - S.camPos.x, dz = z - S.camPos.z, dd = Math.sqrt(dx * dx + dz * dz); s *= clamp01((dd - 9) / 5); } // never right in front of the lens
        put(shadows, i, x, wy - 9.5 * (1 - riseK) - 0.4, z, Math.sin(t * 0.9 + d.ph) * 0.04, ry, 0, s * (0.9 + 0.1 * riseK), s * riseK > 0 ? s : 0.0001, s);
        put(eyes, i, x, wy - 9.5 * (1 - riseK) - 0.4, z, Math.sin(t * 0.9 + d.ph) * 0.04, ry, 0, s, s, s);
        // lit up by the stolen light coming home: each shadow takes its colour at its beat
        const lk = S.litK ? S.litK(i, d.hue) : 0;
        hueCol(d.hue, 1.6); glowA.setXYZW(i, C.r, C.g, C.b, lk);
        eyes.setColorAt(i, lk > 0 ? hueCol(d.hue, 3) : C.setRGB(2.2, 2.2, 2.5));
      }
      shadows.instanceMatrix.needsUpdate = true; eyes.instanceMatrix.needsUpdate = true; glowA.needsUpdate = true; eyes.instanceColor.needsUpdate = true;
    }
    // ---- climbers on the tower ----
    climbers.visible = cEyes.visible = sea && S.climbK > 0;
    if (climbers.visible) for (let i = 0; i < NC; i++) { const d = clD[i]; const y = d.y0 + (S.climbT ?? 0) * d.sp * 3.2; const r = world.rAt(Math.min(TOWER.top, Math.max(TOWER.base, y))) + 0.7;
      if (y > TOWER.top - 9 || y < -3) { hide(climbers, i); hide(cEyes, i); continue; }
      const a = d.a + Math.sin(t * 0.3 + d.ph) * 0.02, x = Math.cos(a) * r, z = Math.sin(a) * r, ry = Math.atan2(x, z) + PI;
      put(climbers, i, x, y - 4, z, 0.08, ry, Math.sin(t * 6 + d.ph) * 0.15, 0.9); put(cEyes, i, x, y - 4, z, 0.08, ry, Math.sin(t * 6 + d.ph) * 0.15, 0.9); }
    if (climbers.visible) { climbers.instanceMatrix.needsUpdate = true; cEyes.instanceMatrix.needsUpdate = true; }
    // ---- shadows at the stairway windows ----
    winSh.visible = wEyes.visible = S.set === 'int';
    if (winSh.visible) { world.stWins.forEach((w, i) => { if (i >= NW) return; const k = S.winShadow ? S.winShadow(w.step, i) : 0; if (k <= 0) { hide(winSh, i); hide(wEyes, i); return; }
      const out = 0.9 + (1 - k) * 4; const x = INT.x + Math.cos(w.a) * (6.4 + out), z = INT.z + Math.sin(w.a) * (6.4 + out), ry = Math.atan2(-Math.cos(w.a), -Math.sin(w.a));
      put(winSh, i, x, w.y - 6.6, z, 0, ry, Math.sin(t * 3 + i) * 0.05, 0.95); put(wEyes, i, x, w.y - 6.6, z, 0, ry, Math.sin(t * 3 + i) * 0.05, 0.95); });
      winSh.instanceMatrix.needsUpdate = true; wEyes.instanceMatrix.needsUpdate = true; }
    // ---- the shadow in the boat ----
    SB.visible = !!S.boatShadow;
    if (SB.visible) { const b = S.boatShadow; SB.position.copy(b.pos); SB.rotation.set(0, b.ry, 0); sbArms[1].rotation.set(-(b.point ?? 0) * 1.6, 0, -(b.point ?? 0) * 0.3); sbArms[0].rotation.set(0, 0, 0.1);
      sbHead.rotation.y = b.head ?? 0; sbEyes.rotation.y = b.head ?? 0; sbMat.uniforms.glowU.value.set(...(b.glow || [0, 0, 0, 0])); }
    // ---- the eel ----
    EEL.visible = S.set === 'uw' && !!S.eel;
    if (EEL.visible) { const p = eelG.attributes.position, nrm = new THREE.Vector3(), side = new THREE.Vector3(), upv = v3(0, 1, 0);
      for (let j = 0; j < EN; j++) { const u = j / (EN - 1); const c = S.eel.spine(u, t), c2 = S.eel.spine(Math.min(1, u + 0.01), t); const tan = c2.clone().sub(c).normalize(); if (tan.lengthSq() < 0.5) tan.set(0, 0, 1);
        side.crossVectors(tan, upv).normalize(); nrm.crossVectors(side, tan).normalize(); const rad = 1.3 * Math.min(1, Math.sin(Math.min(1, u * 1.15) * PI * 0.5 + 0.12) * 1.1) * (1 - Math.pow(u, 6) * 0.2);
        for (let k = 0; k <= ERAD; k++) { const i = (EN - 1 - j) * (ERAD + 1) + k; const a = k / ERAD * 2 * PI; p.setXYZ(i, c.x + (side.x * Math.cos(a) + nrm.x * Math.sin(a)) * rad, c.y + (side.y * Math.cos(a) + nrm.y * Math.sin(a)) * rad, c.z + (side.z * Math.cos(a) + nrm.z * Math.sin(a)) * rad); } }
      p.needsUpdate = true; eelG.computeVertexNormals();
      const h0 = S.eel.spine(1, t), h1 = S.eel.spine(0.985, t); eelHead.position.copy(h0); eelHead.lookAt(h0.clone().add(h0.clone().sub(h1)));
      const jaw = S.eel.jaw(t); jawU.rotation.x = -jaw * 0.5; jawL.rotation.x = jaw * 0.6; }
    // ---- the black ship ----
    SHIP.visible = sea && !!S.ship;
    if (SHIP.visible) { const sh = S.ship; SHIP.position.copy(sh.pos); SHIP.rotation.set(0, sh.ry, 0);
      shipStage.rotation.set(sh.pitch ?? Math.sin(t * 0.8) * 0.03 * (1 + S.storm * 2), 0, sh.roll ?? Math.sin(t * 0.6) * 0.05 * (1 + S.storm * 2)); shipStage.position.y = sh.dy ?? 0;
      wisps.forEach((w, k) => { const a = ((t * 0.25 + w.ph) % 1); w.s.position.set(w.x + a * 6, w.y + a * 4, w.z - a * 14); w.s.scale.setScalar(3 + a * 6); w.s.material.opacity = 0.4 * Math.sin(a * PI) * (1 - S.burn); });
      shipLights.forEach(l => { if (l.isSprite) l.material.opacity = 0.6 * (1 - S.burn); }); }
    // ---- cannon balls of darkness ----
    balls.visible = trails.visible = sea && !!S.shots;
    if (balls.visible) { let ti = 0; S.shots.forEach((s, i) => { const u = clamp01((t - s.t0) / s.dur); if (t < s.t0 || u >= 1) { hide(balls, i); return; }
        const p = s.a.clone().lerp(s.b, u); p.y += Math.sin(u * PI) * s.arc; put(balls, i, p.x, p.y, p.z, 0, 0, 0, 1);
        for (let k = 0; k < 20 && ti < trailN; k++, ti++) { const uu = u - k * 0.012; if (uu < 0) { hide(trails, ti); continue; } const q = s.a.clone().lerp(s.b, uu); q.y += Math.sin(uu * PI) * s.arc; put(trails, ti, q.x + Math.sin(k * 3) * 0.3, q.y, q.z, 0, 0, 0, 1.3 + k * 0.08); } });
      for (let i = S.shots.length; i < NB; i++) hide(balls, i); for (; ti < trailN; ti++) hide(trails, ti); balls.instanceMatrix.needsUpdate = true; trails.instanceMatrix.needsUpdate = true; }
    // ---- lightning ----
    mainBolt.visible = S.mainBolt > 0; farBolts.forEach((b, k) => { b.visible = S.farBolt === k; });
    boltLight.intensity = S.flash * 4e3 * (S.set === 'sea' ? 1 : 0);
    // ---- lamp shards ----
    shards.visible = S.set === 'sea' && t > BT.shatter - 0.05 && t < BT.shatter + 4;
    if (shards.visible) { const dt = t - BT.shatter; for (let i = 0; i < NSH; i++) { const d = shardD[i]; const y = RY + 4 + d.v.y * dt - 9.8 * 1.2 * dt * dt; if (y < -1) { hide(shards, i); continue; }
      put(shards, i, d.v.x * dt * 0.9, y, d.v.z * dt * 0.9, d.rot.x * dt, d.rot.y * dt, d.rot.z * dt, d.s); } shards.instanceMatrix.needsUpdate = true;
      shards.material.emissiveIntensity = 2 * Math.exp(-dt * 2); }
    // ---- rain (around the camera) ----
    rain.visible = S.rain > 0.01 && S.set !== 'uw' && S.set !== 'int';
    if (rain.visible) { const cp = S.camPos; for (let i = 0; i < NR; i++) { const d = rainD[i]; const fall = ((d[1] - t * 1.6 - d[3]) % 1 + 1) % 1; if (d[3] > S.rain) { hide(rain, i); continue; }
      put(rain, i, cp.x + d[0] * 40 + (1 - fall) * 5, cp.y - 20 + fall * 50, cp.z + d[2] * 40, 0.25, 0, 0.12, 1); } rain.instanceMatrix.needsUpdate = true; }
    // ---- spray where the storm waves break on the rocks, and splashes ----
    spray.visible = sea && (S.storm > 0.3 || (S.splashes && S.splashes.length > 0));
    if (spray.visible) { let si = 0;
      if (S.storm > 0.3) for (let w = 0; w < 10; w++) { const per = 2.2 + (w % 3) * 0.5, u = ((t + w * 0.77) % per) / per, a = w * 0.63 + Math.floor((t + w * 0.77) / per) * 1.3, r0 = 24 + (w % 4) * 2;
        for (let k = 0; k < 30 && si < NSP; k++, si++) { const aa = a + (noise2(w, k) - 0.5) * 0.5, sp = 0.5 + noise2(k, w) * 1.0, h = (8 + noise2(k * 3, w) * 14) * S.storm;
          const dd = u * 1.6; const y = h * dd - 9.8 * dd * dd * 1.3; if (y < -1) { hide(spray, si); continue; }
          put(spray, si, Math.cos(aa) * (r0 + dd * 6 * sp), y, Math.sin(aa) * (r0 + dd * 6 * sp), 0, 0, 0, (0.6 + sp) * (1 - u * 0.5)); } }
      for (const sp0 of (S.splashes || [])) { const dt = t - sp0.t0; if (dt < 0 || dt > 2) continue;
        for (let k = 0; k < (sp0.n || 40) && si < NSP; k++, si++) { const a = k * 2.4, sp = 0.4 + noise2(k, sp0.t0) * 1.2; const vy = (5 + noise2(k * 2, sp0.t0) * 10) * (sp0.p || 1); const y = (sp0.y || 0) + vy * dt - 9.8 * dt * dt * 1.4; if (y < -0.5) { hide(spray, si); continue; }
          put(spray, si, sp0.x + Math.cos(a) * sp * dt * 5 * (sp0.p || 1), y, sp0.z + Math.sin(a) * sp * dt * 5 * (sp0.p || 1), 0, 0, 0, (0.4 + sp * 0.5) * (sp0.p || 1) * (sp0.dark ? 1.3 : 1)); } }
      for (; si < NSP; si++) hide(spray, si); spray.instanceMatrix.needsUpdate = true;
      spray.material.color.set(S.darkSplash ? '#2a1a40' : '#c8d4f0'); }
    // ---- bubbles ----
    bubbles.visible = !!S.bubbles;
    if (bubbles.visible) { const b = S.bubbles; for (let i = 0; i < NBB; i++) { const d = bubD[i]; if (d[3] > b.k) { hide(bubbles, i); continue; } const age = ((t * 0.6 + d[0]) % 1);
      put(bubbles, i, b.p.x + (d[1] - 0.5) * b.spread + Math.sin(t * 3 + i) * 0.3, b.p.y + age * b.h, b.p.z + (d[2] - 0.5) * b.spread, 0, 0, 0, 0.5 + d[2] * 1.5); } bubbles.instanceMatrix.needsUpdate = true; }
    // ---- the stairway window that cracks ----
    crackM.visible = glassBits.visible = S.set === 'int' && !!S.winBreak;
    if (crackM.visible) { const w = world.stWins[S.winBreak.i], g = w.g; g.updateMatrixWorld(true); crackM.position.copy(g.localToWorld(tmpV.set(0, 0, 0.18))); crackM.quaternion.copy(g.getWorldQuaternion(Q)); crackM.material.opacity = ramp(t, S.winBreak.t0, S.winBreak.t0 + 0.1);
      const dt = t - S.winBreak.t0 - 0.35; for (let i = 0; i < 80; i++) { const d = gbD[i]; if (dt < 0) { hide(glassBits, i); continue; } const p = g.localToWorld(tmp2.set(d[0] * 1.3 + d[0] * dt * 6, d[1] * 2 - 1 - 9.8 * dt * dt * 0.5, 0.2 + dt * (6 + d[1] * 8)));
        put(glassBits, i, p.x, p.y, p.z, d[3] * dt, d[3] * dt * 0.7, 0, 1 + d[1]); } glassBits.instanceMatrix.needsUpdate = true; }
    // ---- the keeper's lantern of stolen light ----
    const ud = kLantern.userData; ud.swirl.forEach((m, k) => { const a = t * (2 + k * 0.15) + k, r = 0.18 + 0.12 * Math.sin(t * 3 + k); m.position.set(Math.cos(a) * r, -0.75 + Math.sin(t * 2.6 + k * 1.3) * 0.35, Math.sin(a) * r); m.visible = !S.lanternBroken; });
    ud.glassL.visible = !S.lanternBroken; ud.halo.material.opacity = S.lanternBroken ? 0 : 0.8; ud.halo.material.color.set(HUES[Math.floor(t * 3) % 4]); ud.pl.intensity = S.lanternBroken ? 0 : 60;
    lanternShards.visible = !!S.lanternBroken && S.lanternShardsAt;
    if (lanternShards.visible) { const dt = t - S.lanternShardsAt.t0, o = S.lanternShardsAt.p; for (let i = 0; i < 30; i++) { const d = shardD[i]; const y = o.y + d.v.y * 0.25 * dt - 9.8 * dt * dt; put(lanternShards, i, o.x + d.v.x * 0.2 * dt, y, o.z + d.v.z * 0.2 * dt, d.rot.x * dt, d.rot.y * dt, d.rot.z * dt, d.s * 0.4); } lanternShards.instanceMatrix.needsUpdate = true; }
    // ---- streams of stolen light flying home to the shadows ----
    lights.visible = sea && !!S.streams;
    if (lights.visible) { const st = S.streams; for (let i = 0; i < NLS; i++) { const d = lightD[i]; const u = clamp01((t - st.t0 - d.d) / d.dur); if (t < st.t0 + d.d || u >= 1) { hide(lights, i); continue; }
      const sh = shD[d.to], to = tmpV.set(sh.x, waveH(sh.x, sh.z, t, S.swell) + 5, sh.z), from = st.from; const p = tmp2.copy(from).lerp(to, ease.io(u)); p.y += Math.sin(u * PI) * d.arc;
      const cd = p.distanceTo(S.camPos); if (cd < 3) { hide(lights, i); continue; } // a ball flying through the lens fills the frame for one frame
      put(lights, i, p.x, p.y, p.z, 0, 0, 0, (1 + Math.sin(u * PI)) * clamp01((cd - 3) / 4)); lights.setColorAt(i, hueCol(sh.hue, 3)); } lights.instanceMatrix.needsUpdate = true; lights.instanceColor.needsUpdate = true; }
    // ---- the big crystal (wreck hold / lamp) ----
    noteMesh.visible = !!S.note; if (S.note) { noteMesh.position.set(...S.note.p); noteMesh.lookAt(S.camPos); noteMesh.rotateZ(S.note.roll || 0); }
    bigCrystal.visible = !!S.bigCrystal; if (bigCrystal.visible) { bigCrystal.position.copy(S.bigCrystal.p); bigCrystal.rotation.y = t * 0.6; bigCrystal.scale.setScalar(S.bigCrystal.s ?? 1); bigCrystal.userData.pl.intensity = S.bigCrystal.light ?? 120; bigCrystal.userData.m.emissiveIntensity = S.bigCrystal.glow ?? 3; }
  }

  return { JC, schools, update, heroLantern, crystal, keyProp, paperProp, kLantern, bigCrystal, SHIP, shipStage, cannonP, shD, NS, EEL, SB, HUES };
}
