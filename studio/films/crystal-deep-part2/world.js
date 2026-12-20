// The Crystal Deep, part 2: a second, bigger cavern: the crystal "sky", the Mushroom Forest, the Underground Lake (black
// water full of glowing fish and plankton), two waterfalls over the far shore, a lava fissure far east, the Baron's tower
// far away in the south-east and the tunnel set. Everything animates from t only.
import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { rnd, noise2, noise3, fbm2, fbm3, lerp, clamp01, ramp, v3, CAVE, TOWER, LAKE, FOREST, CLEAR, BIGM, SHORE, NEAR, FALLS, TUN, fissureX, lakeD, floorH, groundY } from './util.js';
import { SHOTS } from './story.js';
const PI = Math.PI;
const up = new THREE.Vector3(0, 1, 0);

export function buildWorld({ scene, tm, std, TEX, glowTex, softTex }) {
  const W = new THREE.Group(); scene.add(W);
  const U = { time: { value: 0 }, fogCol: { value: new THREE.Color('#1b1530') }, fogNear: { value: 80 }, fogFar: { value: 900 } };
  const anim = [];                                  // per-frame updaters f(t, info)
  const fogGLSL = `float fogK(vec3 w){ float d = length(w - cameraPosition); return smoothstep(fogNear, fogFar, d); }`;
  const mesh = (g, m, parent = W, x = 0, y = 0, z = 0, cast = true) => { const o = new THREE.Mesh(g, m); o.position.set(x, y, z); o.castShadow = cast; o.receiveShadow = true; parent.add(o); return o; };

  // ======================= the cavern shell =======================
  const R = rnd(11);
  const [CX, CZ] = CAVE.c;
  const profile = [];                               // (r, y) up the wall and over the dome
  for (let y = -30; y <= CAVE.wallTop; y += 7) profile.push([CAVE.wallR + 30 * Math.max(0, -y) / 30 - (y / CAVE.wallTop) * 6, y]);
  for (let a = 4; a <= 90; a += 3) { const k = a * PI / 180; profile.push([(CAVE.wallR - 6) * Math.cos(k), CAVE.wallTop + CAVE.domeH * Math.sin(k)]); }
  const NS = 200, NP = profile.length;
  const shellPos = [], shellCol = [], shellUV = [], shellIdx = [];
  for (let j = 0; j < NP; j++) for (let i = 0; i <= NS; i++) {
    const th = i / NS * 2 * PI, [r, y] = profile[j];
    let x = CX + Math.cos(th) * r, z = CZ + Math.sin(th) * r;
    const n = fbm3(x * 0.006, y * 0.008, z * 0.006), n2 = noise3(x * 0.03, y * 0.03, z * 0.03);
    const dRad = (n - 0.5) * 70 + (n2 - 0.5) * 14, dome = y > CAVE.wallTop;
    const nx = Math.cos(th), nz = Math.sin(th);
    if (!dome) { x += nx * dRad; z += nz * dRad; }
    const yy = dome ? y + dRad * 0.6 : y + (n2 - 0.5) * 6;
    if (dome) { const s = 1 + dRad * 0.0015; x = CX + (x - CX) * s; z = CZ + (z - CZ) * s; }
    shellPos.push(x, yy, z);
    const dk = 0.42 + 0.35 * n2 + 0.25 * n;
    const tint = noise3(x * 0.01 + 5, yy * 0.01, z * 0.01);
    shellCol.push(dk * (0.85 + 0.25 * tint), dk * 0.82, dk * (1.0 + 0.3 * (1 - tint)));
    shellUV.push(th * r * 0.5, yy * 0.5);
  }
  for (let j = 0; j < NP - 1; j++) for (let i = 0; i < NS; i++) { const a = j * (NS + 1) + i, b = a + NS + 1; shellIdx.push(a, a + 1, b, a + 1, b + 1, b); }
  const shellG = new THREE.BufferGeometry();
  shellG.setAttribute('position', new THREE.Float32BufferAttribute(shellPos, 3)); shellG.setAttribute('color', new THREE.Float32BufferAttribute(shellCol, 3));
  shellG.setAttribute('uv', new THREE.Float32BufferAttribute(shellUV, 2)); shellG.setIndex(shellIdx); shellG.computeVertexNormals();
  const rockM = tm('rock', '#6a5c78', { vertexColors: true, side: THREE.BackSide });
  const shell = mesh(shellG, rockM, W, 0, 0, 0, false);
  // inward normals of the shell (BackSide), used for crystals, stalactites and glints
  const shellN = shellG.attributes.normal.array;
  const shellAt = k => [shellPos[k * 3], shellPos[k * 3 + 1], shellPos[k * 3 + 2], -shellN[k * 3], -shellN[k * 3 + 1], -shellN[k * 3 + 2]];
  const NV = shellPos.length / 3;

  // ======================= the floor =======================
  const FS = 1100, FN = 300;
  const floorG = new THREE.PlaneGeometry(FS, FS, FN, FN); floorG.rotateX(-PI / 2); floorG.translate(CX, 0, CZ);
  { const p = floorG.attributes.position, col = [];
    for (let i = 0; i < p.count; i++) { const x = p.getX(i), z = p.getZ(i), h = floorH(x, z); p.setY(i, h);
      const m = noise2(x * 0.05, z * 0.05), wet = h < -0.8 ? 0.45 : 1, moss = clamp01(1 - Math.hypot(x - FOREST.x, z - FOREST.z) / (FOREST.r + 30));
      col.push((0.5 + 0.3 * m) * wet * (1 - moss * 0.25), (0.45 + 0.25 * m) * wet * (1 + moss * 0.15), (0.55 + 0.3 * m) * wet * (1 + moss * 0.1)); }
    floorG.setAttribute('color', new THREE.Float32BufferAttribute(col, 3)); floorG.computeVertexNormals();
    const uv = floorG.attributes.uv; for (let i = 0; i < p.count; i++) uv.setXY(i, p.getX(i), p.getZ(i)); }
  const floorM = tm('dirt', '#8a7a8e', { vertexColors: true });
  mesh(floorG, floorM, W, 0, 0, 0, false);
  // ======================= crystal material (unlit glow, faceted, twinkling) =======================
  function crystalMat({ fogAmt = 0.5, glow = 1, twinkle = 0.35, pulse = null } = {}) {
    return new THREE.ShaderMaterial({
      uniforms: { ...U, glow: { value: glow }, tw: { value: twinkle }, pulse: { value: 0 }, pulseCol: { value: new THREE.Color(1, 1, 1) }, fogAmt: { value: fogAmt } },
      vertexShader: `attribute vec3 icol; varying vec3 vN; varying vec3 vW; varying vec3 vC; varying float vPh; varying float vH;
        void main(){ vec4 w = modelMatrix * instanceMatrix * vec4(position, 1.); vW = w.xyz; vN = normalize(mat3(modelMatrix * instanceMatrix) * normal);
          vC = icol; vPh = float(gl_InstanceID) * 1.618; vH = position.y; gl_Position = projectionMatrix * viewMatrix * w; }`,
      fragmentShader: `uniform float time, glow, tw, pulse, fogAmt, fogNear, fogFar; uniform vec3 fogCol, pulseCol; varying vec3 vN; varying vec3 vW; varying vec3 vC; varying float vPh; varying float vH;
        ${fogGLSL}
        void main(){ vec3 V = normalize(cameraPosition - vW); vec3 N = normalize(vN);
          float facet = 0.55 + 0.45 * abs(dot(N, normalize(vec3(0.3, 0.8, 0.5)))) ;
          float fr = pow(1. - abs(dot(N, V)), 2.5);
          float tw1 = 1. - tw + tw * (0.5 + 0.5 * sin(time * (0.6 + fract(vPh) * 1.4) + vPh * 6.28));
          float tip = smoothstep(0.4, 1.0, vH);
          vec3 c = vC * (facet * 0.75 + fr * 1.4 + tip * 0.9) * tw1 * glow;
          c = mix(c, pulseCol * (1. + fr), pulse * 0.6);
          c = mix(c, fogCol, fogK(vW) * fogAmt);
          gl_FragColor = vec4(c, 1.); }`,
    });
  }
  // one crystal: a hexagonal prism with a pointed tip, base at the origin, pointing +y, unit size
  const crystalG = (() => { const a = new THREE.CylinderGeometry(0.5, 0.42, 0.75, 6, 1, true); a.translate(0, 0.375, 0);
    const b = new THREE.ConeGeometry(0.5, 0.35, 6, 1, true); b.translate(0, 0.75 + 0.175, 0);
    const g = mergeGeometries([a.toNonIndexed(), b.toNonIndexed()]); g.computeVertexNormals(); return g; })();
  const PAL = { purple: new THREE.Color('#b86bff'), violet: new THREE.Color('#8a4dff'), blue: new THREE.Color('#4dc3ff'), cyan: new THREE.Color('#6ff7ff'),
    gold: new THREE.Color('#ffc04d'), pink: new THREE.Color('#ff6bd5') };
  function crystalField(list, mat, parent = W) {   // list of {p:[x,y,z], n:[nx,ny,nz], len, w, col, spin}
    const m = new THREE.InstancedMesh(crystalG, mat, list.length), icol = new Float32Array(list.length * 3);
    const M = new THREE.Matrix4(), Q = new THREE.Quaternion(), Qs = new THREE.Quaternion(), S = new THREE.Vector3(), P = new THREE.Vector3(), N = new THREE.Vector3();
    list.forEach((c, i) => { N.set(...c.n).normalize(); Q.setFromUnitVectors(up, N); Qs.setFromAxisAngle(up, c.spin || 0); Q.multiply(Qs);
      M.compose(P.set(...c.p), Q, S.set(c.w, c.len, c.w)); m.setMatrixAt(i, M); icol.set([c.col.r, c.col.g, c.col.b], i * 3); });
    m.geometry = crystalG.clone(); m.geometry.setAttribute('icol', new THREE.InstancedBufferAttribute(icol, 3));
    m.frustumCulled = false; m.castShadow = false; parent.add(m); return m;
  }

  // ======================= the crystal sky: clusters on the ceiling, glints, stalactites =======================
  const ceilList = [], stalList = [], glints = [], dripSrc = [];
  const pick = r => { const x = r(); return x < 0.45 ? PAL.purple : x < 0.7 ? PAL.blue : x < 0.82 ? PAL.cyan : x < 0.94 ? PAL.gold : PAL.pink; };
  for (let tries = 0; tries < 40000 && ceilList.length < 3400; tries++) {
    const k = Math.floor(R() * NV), [x, y, z, nx, ny, nz] = shellAt(k);
    if (y < 70 || ny > -0.15) continue;
    const big = R() < 0.12, n = 2 + Math.floor(R() * 5), col = pick(R);
    for (let j = 0; j < n; j++) {
      const t = v3(nx + (R() - 0.5) * 0.9, ny + (R() - 0.5) * 0.5, nz + (R() - 0.5) * 0.9).normalize();
      const len = (big ? 12 + R() * 18 : 3 + R() * 8) * (j === 0 ? 1 : 0.45 + R() * 0.5);
      ceilList.push({ p: [x + (R() - 0.5) * 3, y + 2, z + (R() - 0.5) * 3], n: [t.x, t.y, t.z], len, w: len * (0.22 + R() * 0.12), col: col.clone().multiplyScalar(0.7 + R() * 0.6), spin: R() * 6 });
    }
  }
  const ceilMat = crystalMat({ fogAmt: 0.25, glow: 1.25, twinkle: 0.4 });
  crystalField(ceilList, ceilMat);
  // the wall crystals lower down (fewer, larger), and crystal clusters on the floor
  const wallList = [];
  for (let tries = 0; tries < 20000 && wallList.length < 900; tries++) {
    const k = Math.floor(R() * NV), [x, y, z, nx, ny, nz] = shellAt(k);
    if (y > 110 || y < 2) continue;
    const n = 3 + Math.floor(R() * 4), col = pick(R);
    for (let j = 0; j < n; j++) { const t = v3(nx + (R() - 0.5), ny + 0.6 + R() * 0.4, nz + (R() - 0.5)).normalize(); const len = 4 + R() * 12;
      wallList.push({ p: [x, y, z], n: [t.x, t.y, t.z], len, w: len * 0.28, col: col.clone().multiplyScalar(0.6 + R() * 0.5), spin: R() * 6 }); }
  }
  const floorCry = [];
  const clearOf = (x, z, pad = 0) => lakeD(x, z) > 1.06 + pad && Math.hypot(x - CLEAR.x, z - CLEAR.z) > 30 && Math.hypot(x - SHORE.x, z - SHORE.z) > 55 && Math.abs(x - fissureX(z)) > 14 &&
    Math.hypot(x - TOWER.x, z - TOWER.z) > 45 && Math.hypot(x - NEAR.x, z - NEAR.z) > 25 && !(x > -60 && x < 40 && z > 130 && z < 230);
  for (let i = 0; i < 420; i++) {
    const a = R() * 2 * PI, d = 60 + R() * 400, x = CX + Math.cos(a) * d, z = CZ + Math.sin(a) * d;
    if (!clearOf(x, z)) continue;
    const y = floorH(x, z), n = 3 + Math.floor(R() * 6), col = pick(R), s = 0.5 + R() * 1.4;
    for (let j = 0; j < n; j++) { const t = v3((R() - 0.5) * 1.2, 1, (R() - 0.5) * 1.2).normalize(); const len = (2 + R() * 6) * s * (j ? 0.6 : 1);
      floorCry.push({ p: [x + (R() - 0.5) * 2 * s, y - 0.3, z + (R() - 0.5) * 2 * s], n: [t.x, t.y, t.z], len, w: len * 0.3, col: col.clone().multiplyScalar(0.7 + R() * 0.4), spin: R() * 6 }); }
  }
  // crystal clusters along the lake shore (they glow in the black water) and the fissure
  { const r = rnd(37); for (let k = 0; k < 150; k++) { const a = r() * 2 * PI, d = 1.02 + r() * 0.06, x = LAKE.x + Math.cos(a) * LAKE.rx * d, z = LAKE.z + Math.sin(a) * LAKE.rz * d;
      if (Math.hypot(x - SHORE.x, z - SHORE.z) < 50 || Math.hypot(x - NEAR.x, z - NEAR.z) < 30 || (x > -60 && x < 40 && z > 120)) continue;
      const col = pick(r), n = 3 + Math.floor(r() * 4), sc = 0.8 + r() * 1.4;
      for (let j = 0; j < n; j++) { const t = v3(-Math.cos(a) * 0.4 + (r() - 0.5), 1, -Math.sin(a) * 0.4 + (r() - 0.5)).normalize(); const len = (2.5 + r() * 5) * sc * (j ? 0.6 : 1);
        floorCry.push({ p: [x + (r() - 0.5) * 3, groundY(x, z) - 0.3, z + (r() - 0.5) * 3], n: [t.x, t.y, t.z], len, w: len * 0.3, col: col.clone().multiplyScalar(0.8 + r() * 0.4), spin: r() * 6 }); } }
    for (let z = -240; z < 240; z += 14 + r() * 10) for (const s of [-1, 1]) { const x = fissureX(z) + s * (13 + r() * 4), col = pick(r), n = 3 + Math.floor(r() * 4);
      for (let j = 0; j < n; j++) { const t = v3(-s * 0.5 + (r() - 0.5), 1, (r() - 0.5)).normalize(); const len = 3 + r() * 7; floorCry.push({ p: [x + (r() - 0.5) * 2, floorH(x, z) - 0.2, z + (r() - 0.5) * 3], n: [t.x, t.y, t.z], len, w: len * 0.3, col: col.clone(), spin: r() * 6 }); } } }
  const lowMat = crystalMat({ fogAmt: 0.55, glow: 1.0, twinkle: 0.25 });
  crystalField([...wallList, ...floorCry], lowMat);
  const floorCryPts = floorCry;
  // glints: thousands of tiny twinkling stars on the ceiling
  for (let tries = 0; tries < 60000 && glints.length < 9000 * 3; tries++) {
    const j0 = Math.floor(R() * (NP - 1)), i0 = Math.floor(R() * NS), u = R(), w = R(), k = j0 * (NS + 1) + i0;
    const A = shellAt(k), Bq = shellAt(k + 1), Cq = shellAt(k + NS + 1), Dq = shellAt(k + NS + 2);
    const q = n => (A[n] * (1 - u) + Bq[n] * u) * (1 - w) + (Cq[n] * (1 - u) + Dq[n] * u) * w;
    const x = q(0), y = q(1), z = q(2), off = 1 + R() * 3;
    if (y < 60) continue;
    glints.push(x + q(3) * off, y + q(4) * off, z + q(5) * off);
  }
  const glintG = new THREE.BufferGeometry(); glintG.setAttribute('position', new THREE.Float32BufferAttribute(glints, 3));
  { const n = glints.length / 3, c = new Float32Array(n * 3), ph = new Float32Array(n);
    for (let i = 0; i < n; i++) { const col = pick(R); c.set([col.r, col.g, col.b], i * 3); ph[i] = R() * 100; }
    glintG.setAttribute('gcol', new THREE.BufferAttribute(c, 3)); glintG.setAttribute('ph', new THREE.BufferAttribute(ph, 1)); }
  const glintMat = new THREE.ShaderMaterial({ uniforms: { ...U, starMap: { value: glowTex }, scale: { value: 900 }, amt: { value: 1 } }, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
    vertexShader: `attribute vec3 gcol; attribute float ph; uniform float time, scale; varying vec3 vC; varying float vA;
      void main(){ vec4 mv = modelViewMatrix * vec4(position, 1.); float tw = 0.5 + 0.5 * sin(time * (0.8 + fract(ph) * 2.5) + ph);
        vA = 0.25 + 0.75 * tw * tw; vC = gcol; gl_PointSize = clamp(scale * (0.6 + tw) / -mv.z, 1.0, 26.0); gl_Position = projectionMatrix * mv; }`,
    fragmentShader: `uniform sampler2D starMap; uniform float amt; varying vec3 vC; varying float vA; void main(){ vec4 s = texture2D(starMap, gl_PointCoord); gl_FragColor = vec4(vC * s.rgb * vA * 1.6 * amt, s.a * vA * amt); }` });
  const glintPts = new THREE.Points(glintG, glintMat); glintPts.frustumCulled = false; W.add(glintPts);
  // stalactites (rock cones) and drips
  const stalG = new THREE.ConeGeometry(1, 1, 7, 3); stalG.translate(0, -0.5, 0);
  { const p = stalG.attributes.position; for (let i = 0; i < p.count; i++) { const y = p.getY(i); const n = noise3(p.getX(i) * 3, y * 5, p.getZ(i) * 3); p.setX(i, p.getX(i) * (0.8 + n * 0.5)); p.setZ(i, p.getZ(i) * (0.8 + n * 0.5)); } stalG.computeVertexNormals(); }
  for (let tries = 0; tries < 30000 && stalList.length < 700; tries++) {
    const k = Math.floor(R() * NV), [x, y, z, nx, ny, nz] = shellAt(k);
    if (y < 80 || ny > -0.6) continue;
    const len = 6 + R() ** 2 * 40; stalList.push([x, y + 3, z, len, len * (0.12 + R() * 0.1)]);
    if (R() < 0.15) dripSrc.push([x, y + 3 - len, z, R() * 10]);
  }
  { const m = new THREE.InstancedMesh(stalG, tm('rock', '#5a4e66'), stalList.length), M = new THREE.Matrix4();
    stalList.forEach(([x, y, z, len, w], i) => { M.makeScale(w, len, w).setPosition(x, y, z); m.setMatrixAt(i, M); }); m.receiveShadow = true; W.add(m); }

  // ======================= lava: the canal, the fissure, steam and embers =======================
  const lavaU = { ...U, heat: { value: 1 }, flow: { value: 0.6 }, splashC: { value: new THREE.Vector3(68, -24, 20) }, splash: { value: 0 }, dark: { value: 0 } };
  const lavaMat = new THREE.ShaderMaterial({ uniforms: lavaU,
    vertexShader: `varying vec3 vW; varying vec2 vUv; void main(){ vec4 w = modelMatrix * vec4(position, 1.); vW = w.xyz; vUv = uv; gl_Position = projectionMatrix * viewMatrix * w; }`,
    fragmentShader: `uniform float time, heat, flow, splash, dark, fogNear, fogFar; uniform vec3 fogCol, splashC; varying vec3 vW; varying vec2 vUv;
      float h(vec2 p){ return fract(sin(dot(p, vec2(127.1,311.7)))*43758.5453); }
      float n(vec2 p){ vec2 i=floor(p), f=fract(p); f=f*f*(3.-2.*f); return mix(mix(h(i),h(i+vec2(1,0)),f.x), mix(h(i+vec2(0,1)),h(i+vec2(1,1)),f.x), f.y); }
      float fb(vec2 p){ return n(p)*0.5 + n(p*2.03+3.1)*0.27 + n(p*4.1+7.7)*0.15 + n(p*8.3)*0.08; }
      ${fogGLSL}
      void main(){ vec2 p = vW.xz * 0.12; p.y -= time * flow * 0.35;
        float a = fb(p + vec2(fb(p * 0.7 + time * 0.05), fb(p * 0.6 - time * 0.04)) * 1.6);
        float crust = smoothstep(0.42, 0.62, a);
        float veins = 1. - smoothstep(0.0, 0.06, abs(a - 0.5));
        vec3 hot = mix(vec3(1.0, 0.33, 0.04), vec3(1.0, 0.85, 0.35), smoothstep(0.25, 0.0, a) + veins * 0.6);
        vec3 c = mix(hot * 1.3, vec3(0.09, 0.03, 0.02), crust * 0.9);
        c += vec3(1.0, 0.5, 0.1) * veins * 1.4 * crust;
        float pul = 0.85 + 0.15 * sin(time * 1.3 + vW.z * 0.05);
        float sd = length(vW.xz - splashC.xz); c += vec3(1.0, 0.7, 0.3) * splash * smoothstep(14., 0., sd) * (0.6 + 0.4 * sin(sd * 2. - time * 9.));
        c *= heat * pul * (1. - dark);
        c = mix(c, fogCol * 1.4, fogK(vW) * 0.5);
        gl_FragColor = vec4(c, 1.); }` });
  const village = new THREE.Group(); W.add(village);
  const plasterM = tm('plaster', '#efe2cc'), woodM = tm('wood', '#8a5a36'), darkWood = tm('wood', '#5a3a22'), ropeM = std('#6e5638', { roughness: 0.9 });
  const winM = new THREE.MeshBasicMaterial({ color: new THREE.Color('#ffc46a').multiplyScalar(1.7), toneMapped: true });
  const lampM = new THREE.MeshBasicMaterial({ color: new THREE.Color('#ffd27a').multiplyScalar(2.5), toneMapped: false });
  function rope(parent, a, b, r = 0.07, m = ropeM, sag = 0) {
    const A = v3(...a), B = v3(...b);
    if (!sag) { const o = new THREE.Mesh(new THREE.CylinderGeometry(r, r, A.distanceTo(B), 5, 1, true), m); o.position.copy(A).add(B).multiplyScalar(0.5); o.quaternion.setFromUnitVectors(up, B.clone().sub(A).normalize()); parent.add(o); return o; }
    const pts = []; for (let i = 0; i <= 12; i++) { const u = i / 12, P = A.clone().lerp(B, u); P.y -= sag * 4 * u * (1 - u); pts.push(P); }
    const o = new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), 16, r, 5), m); parent.add(o); return o;
  }
  const HOUSES = [];
  const swayLamps = [];
  function lantern(parent, x, y, z, hang = 0.8, col = null) {
    const g = new THREE.Group(); g.position.set(x, y, z); parent.add(g);
    const piv = new THREE.Group(); g.add(piv);
    rope(piv, [0, 0, 0], [0, -hang, 0], 0.03, ropeM);
    mesh(new THREE.CylinderGeometry(0.22, 0.28, 0.12, 8), darkWood, piv, 0, -hang - 0.05, 0, false);
    const m = col ? new THREE.MeshBasicMaterial({ color: new THREE.Color(col).multiplyScalar(2.4), toneMapped: false }) : lampM;
    mesh(new THREE.SphereGeometry(0.26, 10, 8), m, piv, 0, -hang - 0.35, 0, false);
    mesh(new THREE.CylinderGeometry(0.28, 0.22, 0.12, 8), darkWood, piv, 0, -hang - 0.65, 0, false);
    swayLamps.push({ piv, ph: x * 0.3 + z * 0.17 });
    return g;
  }
  // the lava fissure (a winding river of lava far away in the east): warm light and embers behind the lake
  { const segs = 120, pos = [], idx = [], uv = [];
    for (let i = 0; i <= segs; i++) { const z = -250 + i * 500 / segs, x = fissureX(z);
      for (const s of [-1, 1]) { pos.push(x + s * 9, -20, z); uv.push(s, z); } }
    for (let i = 0; i < segs; i++) { const a = i * 2; idx.push(a, a + 2, a + 1, a + 1, a + 2, a + 3); }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); g.setIndex(idx); g.computeVertexNormals();
    mesh(g, lavaMat, W, 0, 0, 0, false); }
  const lavaLights = [];
  for (const z of [-160, -40, 80, 190]) { const L = new THREE.PointLight('#ff6a1c', 1500, 130, 1.7); L.position.set(fissureX(z), -8, z); W.add(L); lavaLights.push(L); L.userData.I = 1500; }
  const steamM = [];
  { const r = rnd(41); for (let i = 0; i < 40; i++) { const sp = new THREE.Sprite(new THREE.SpriteMaterial({ map: softTex, color: '#d8c8d8', transparent: true, depthWrite: false, opacity: 0, fog: true }));
      const z = -240 + r() * 480; sp.userData = { x: fissureX(z) + (r() - 0.5) * 12, z, y0: -20, ph: r(), sp: 0.12 + r() * 0.1, s: 6 + r() * 10, dr: (r() - 0.5) * 6 }; W.add(sp); steamM.push(sp); } }
  const emberG = new THREE.BufferGeometry(); const NE = 700; const emberSeed = new Float32Array(NE * 4);
  { const r = rnd(43); for (let i = 0; i < NE; i++) { const z = -240 + r() * 480; emberSeed.set([fissureX(z) + (r() - 0.5) * 14, z, r(), -20], i * 4); } }
  emberG.setAttribute('position', new THREE.Float32BufferAttribute(new Float32Array(NE * 3), 3)); emberG.setAttribute('seed', new THREE.BufferAttribute(emberSeed, 4));
  const emberMat = new THREE.ShaderMaterial({ uniforms: { ...U, map: { value: glowTex }, amt: { value: 1 } }, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
    vertexShader: `attribute vec4 seed; uniform float time; varying float vA;
      void main(){ float u = fract(time * (0.08 + seed.z * 0.08) + seed.z * 7.); vec3 p = vec3(seed.x + sin(time * 0.7 + seed.z * 40.) * 2. * u, seed.w + u * 45., seed.y + cos(time * 0.5 + seed.z * 30.) * 2. * u);
        vA = sin(3.14159 * u) * (0.5 + 0.5 * sin(time * 9. + seed.z * 100.)); vec4 mv = modelViewMatrix * vec4(p, 1.); gl_PointSize = clamp(90. / -mv.z, 1.5, 8.); gl_Position = projectionMatrix * mv; }`,
    fragmentShader: `uniform sampler2D map; uniform float amt; varying float vA; void main(){ vec4 s = texture2D(map, gl_PointCoord); gl_FragColor = vec4(vec3(1.0, 0.55, 0.15) * s.rgb * 2.0, s.a * vA * amt); }` });
  const embers = new THREE.Points(emberG, emberMat); embers.frustumCulled = false; W.add(embers);

  // ======================= the Underground Lake: black water, glowing fish, plankton, waterfalls =======================
  const NSPL = 8;
  const waterU = { ...U, deep: { value: new THREE.Color('#010610') }, glowC: { value: new THREE.Color('#0d4f7a') }, splashes: { value: Array.from({ length: NSPL }, () => new THREE.Vector4(0, 0, -99, 0)) },
    lureP: { value: new THREE.Vector3(0, -50, 0) }, lureK: { value: 0 }, bagP: { value: new THREE.Vector3(0, -50, 0) }, bagK: { value: 0 } };
  const waterMat = new THREE.ShaderMaterial({ uniforms: waterU, transparent: true, depthWrite: false,
    vertexShader: `varying vec3 vW; void main(){ vec4 w = modelMatrix * vec4(position, 1.); vW = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }`,
    fragmentShader: `uniform float time, fogNear, fogFar, lureK, bagK; uniform vec3 fogCol, deep, glowC, lureP, bagP; uniform vec4 splashes[${NSPL}]; varying vec3 vW;
      float h(vec2 p){ return fract(sin(dot(p, vec2(127.1,311.7)))*43758.5453); }
      float n(vec2 p){ vec2 i=floor(p), f=fract(p); f=f*f*(3.-2.*f); return mix(mix(h(i),h(i+vec2(1,0)),f.x), mix(h(i+vec2(0,1)),h(i+vec2(1,1)),f.x), f.y); }
      ${fogGLSL}
      void main(){ vec2 p = vW.xz * 0.15;
        float c1 = n(p * 1.3 + vec2(time * 0.12, time * 0.07)), c2 = n(p * 2.1 - vec2(time * 0.09, -time * 0.11));
        float caust = pow(1. - abs(c1 - c2), 7.);
        vec3 V = normalize(cameraPosition - vW); float fr = pow(1. - max(V.y, 0.), 4.);
        float sparkle = pow(n(vW.xz * 1.7 + vec2(time * 0.6, -time * 0.4)) * n(vW.xz * 2.3 - vec2(time * 0.5, time * 0.3)), 5.) * 6.;
        vec3 c = deep + glowC * (0.18 + caust * 0.55) + vec3(0.6, 0.85, 1.0) * sparkle * 0.25;
        float rip = 0.;
        for (int i = 0; i < ${NSPL}; i++) { vec4 s = splashes[i]; float age = time - s.z; if (age > 0. && age < 3.) { float d = length(vW.xz - s.xy); rip += s.w * sin(d * 1.4 - age * 9.) * smoothstep(age * 6. + 3., age * 6., d) * smoothstep(0., age * 6., d) * (1. - age / 3.); } }
        c += vec3(0.5, 0.85, 1.0) * rip * 0.5 + vec3(0.55, 0.6, 0.9) * fr * 0.22;
        c += vec3(1.0, 0.85, 0.45) * lureK * smoothstep(16., 0., length(vW.xz - lureP.xz)) * 0.22;
        c += vec3(0.75, 0.35, 1.0) * bagK * smoothstep(16., 0., length(vW.xz - bagP.xz)) * 0.6;
        c = mix(c, fogCol, fogK(vW) * 0.6);
        gl_FragColor = vec4(c, 0.88); }` });
  { const g = new THREE.CircleGeometry(1, 128); g.rotateX(-PI / 2); g.scale(LAKE.rx * 1.12, 1, LAKE.rz * 1.12); mesh(g, waterMat, W, LAKE.x, LAKE.y, LAKE.z, false).renderOrder = 2; }
  // waterfalls from the north wall (behind the far shore) into two pools that spill into the lake
  const fallMat = new THREE.ShaderMaterial({ uniforms: { ...U }, transparent: true, depthWrite: false, side: THREE.DoubleSide,
    vertexShader: `varying vec2 vUv; varying vec3 vW; void main(){ vUv = uv; vec4 w = modelMatrix * vec4(position, 1.); vW = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }`,
    fragmentShader: `uniform float time, fogNear, fogFar; uniform vec3 fogCol; varying vec2 vUv; varying vec3 vW;
      float h(vec2 p){ return fract(sin(dot(p, vec2(127.1,311.7)))*43758.5453); }
      float n(vec2 p){ vec2 i=floor(p), f=fract(p); f=f*f*(3.-2.*f); return mix(mix(h(i),h(i+vec2(1,0)),f.x), mix(h(i+vec2(0,1)),h(i+vec2(1,1)),f.x), f.y); }
      ${fogGLSL}
      void main(){ float s = n(vec2(vUv.x * 22., vUv.y * 3. + time * 2.6)) * 0.6 + n(vec2(vUv.x * 50., vUv.y * 7. + time * 4.1)) * 0.4;
        float edge = smoothstep(0., 0.12, vUv.x) * smoothstep(1., 0.88, vUv.x);
        float a = (0.35 + 0.65 * smoothstep(0.35, 0.8, s)) * edge * (0.6 + 0.4 * smoothstep(0., 0.2, vUv.y));
        vec3 c = mix(vec3(0.2, 0.65, 1.0), vec3(0.85, 0.97, 1.0), smoothstep(0.5, 0.85, s)) * 1.25;
        c = mix(c, fogCol, fogK(vW) * 0.5);
        gl_FragColor = vec4(c, a * 0.92); }` });
  const mists = [];
  FALLS.forEach((F, li) => {
    const [fx, fy, fz] = F.fall, dir = v3(F.to[0] - fx, 0, F.to[1] - fz).normalize(), side = v3(-dir.z, 0, dir.x), wid = li ? 16 : 22;
    const reach = Math.hypot(F.to[0] - fx, F.to[1] - fz), segs = 40, pos = [], uv = [], idx = [];
    for (let i = 0; i <= segs; i++) { const u = i / segs, out = 3 + (reach - 3) * Math.sqrt(u) * 0.55, y = fy - (fy + 5) * (u * u * 0.4 + 0.6 * u);
      for (const s of [-1, 1]) { const w = wid * (1 + u * 0.35); pos.push(fx + dir.x * out + side.x * s * w / 2, y, fz + dir.z * out + side.z * s * w / 2); uv.push((s + 1) / 2, 1 - u); } }
    for (let i = 0; i < segs; i++) { const a = i * 2; idx.push(a, a + 1, a + 2, a + 1, a + 3, a + 2); }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); g.setIndex(idx);
    mesh(g, fallMat, W, 0, 0, 0, false).renderOrder = 3;
    const sp = new THREE.Mesh(new THREE.IcosahedronGeometry(1, 2), tm('rock', '#7a6c90')); sp.scale.set(wid * 0.8, 8, 14); sp.position.set(fx - dir.x * 5, fy - 5, fz - dir.z * 5); W.add(sp);
    const land = v3(fx + dir.x * (3 + (reach - 3) * 0.55), -1, fz + dir.z * (3 + (reach - 3) * 0.55));
    { const pg = new THREE.CircleGeometry(24, 48); pg.rotateX(-PI / 2); mesh(pg, waterMat, W, land.x, -1.0, land.z, false).renderOrder = 2; }
    const fl = new THREE.PointLight('#6ad0ff', 4000, 200, 1.5); fl.position.set(land.x + dir.x * 10, 30, land.z + dir.z * 10); W.add(fl);
    crystalField(Array.from({ length: 14 }, (_, k) => { const ss = (k / 13 - 0.5) * wid * 1.3, t = v3(dir.x * 0.6, 0.8, dir.z * 0.6).normalize();
      return { p: [fx + side.x * ss + dir.x * 2, fy - 1 - (k % 3) * 2.5, fz + side.z * ss + dir.z * 2], n: [t.x + (k % 2 ? 0.3 : -0.3), t.y, t.z], len: 3 + (k % 4) * 1.6, w: 1.4, col: PAL.blue.clone().multiplyScalar(1.2), spin: k }; }), lowMat, W);
    for (let k = 0; k < 16; k++) { const m = new THREE.Sprite(new THREE.SpriteMaterial({ map: softTex, color: '#bfe6ff', transparent: true, depthWrite: false, opacity: 0 }));
      m.userData = { base: land, side, k, ph: k / 16, wid }; W.add(m); mists.push(m); }
  });
  // blue light glowing up out of the lake
  for (const [x, z] of [[34, -70], [-170, -60], [170, -150], [-90, -260], [110, 20], [-60, 60], [200, -270]]) { const L = new THREE.PointLight('#2fb8ff', 2600, 170, 1.6); L.position.set(x, 6, z); W.add(L); }
  // glowing fish: schools all over the lake (they scatter when the giant fish comes), plus fish in the pools
  const fishG = (() => { const b = new THREE.SphereGeometry(0.5, 10, 6); b.scale(0.45, 0.35, 1.2); const t = new THREE.ConeGeometry(0.35, 0.6, 4); t.rotateX(-PI / 2); t.translate(0, 0, -0.75); t.scale(0.2, 1, 1);
    return mergeGeometries([b.toNonIndexed(), t.toNonIndexed()]); })();
  const fishMat = new THREE.MeshBasicMaterial({ color: '#ffffff', toneMapped: false, transparent: true, depthWrite: false });
  const FISH = [], fishCols = [new THREE.Color('#5ee8ff'), new THREE.Color('#7affc8'), new THREE.Color('#ffd86a'), new THREE.Color('#ff8ae0'), new THREE.Color('#9a8aff')];
  { const r = rnd(77);
    for (const [cx, cz, ci] of [[18, 98, 0], [-14, 110, 2], [30, 116, 3], [-30, 92, 1], [-4, -82, 0], [10, -100, 2], [-20, -110, 4], [12, -125, 1], [-10, -135, 3], [6, -150, 0], [-36, -96, 1], [30, -90, 3]]) {
      const n = 40, rad = 8, w = 0.2 * (ci % 2 ? 1 : -1); for (let i = 0; i < n; i++) FISH.push({ c: [cx, cz], rad: rad * (0.4 + r() * 0.8), w: w * (0.9 + r() * 0.2), ph: r() * 6.28, y: -1.4 - r() * 2.5, s: 0.9 + r() * 1.3, col: fishCols[ci], wob: r() * 6.28 }); }
    for (let s = 0; s < 70; s++) { let cx, cz; do { cx = LAKE.x + (r() - 0.5) * 2 * LAKE.rx * 0.9; cz = LAKE.z + (r() - 0.5) * 2 * LAKE.rz * 0.9; } while (lakeD(cx, cz) > 0.88);
      const col = fishCols[Math.floor(r() * fishCols.length)], n = 25 + Math.floor(r() * 30), rad = 6 + r() * 14, w = (0.12 + r() * 0.15) * (r() < 0.5 ? 1 : -1);
      for (let i = 0; i < n; i++) FISH.push({ c: [cx, cz], rad: rad * (0.4 + r() * 0.8), w: w * (0.9 + r() * 0.2), ph: r() * 6.28, y: -1.5 - r() * 3.5, s: 0.9 + r() * 1.3, col, wob: r() * 6.28 }); }
  }
  const fishM = new THREE.InstancedMesh(fishG, fishMat, FISH.length); fishM.frustumCulled = false; fishM.renderOrder = 3; W.add(fishM);
  FISH.forEach((f, i) => fishM.setColorAt(i, f.col.clone().multiplyScalar(2.4 * (1.2 - (-f.y - 1.5) / 5)))); fishM.instanceColor.needsUpdate = true;
  const fishGlowG = new THREE.BufferGeometry(); fishGlowG.setAttribute('position', new THREE.Float32BufferAttribute(new Float32Array(FISH.length * 3), 3));
  fishGlowG.setAttribute('color', new THREE.Float32BufferAttribute(FISH.flatMap(f => [f.col.r, f.col.g, f.col.b]), 3));
  const fishGlow = new THREE.Points(fishGlowG, new THREE.PointsMaterial({ map: glowTex, size: 5, vertexColors: true, transparent: true, opacity: 0.55, depthWrite: false, blending: THREE.AdditiveBlending }));
  fishGlow.frustumCulled = false; fishGlow.renderOrder = 3; W.add(fishGlow);
  // plankton: a galaxy of tiny lights drifting just under the surface
  const NPL = 14000, plSeed = new Float32Array(NPL * 4);
  { const r = rnd(83); for (let i = 0; i < NPL; i++) { let x, z; do { x = LAKE.x + (r() - 0.5) * 2 * LAKE.rx; z = LAKE.z + (r() - 0.5) * 2 * LAKE.rz; } while (lakeD(x, z) > 0.97); plSeed.set([x, z, r(), r()], i * 4); } }
  const plG = new THREE.BufferGeometry(); plG.setAttribute('position', new THREE.Float32BufferAttribute(new Float32Array(NPL * 3), 3)); plG.setAttribute('seed', new THREE.BufferAttribute(plSeed, 4));
  const plMat = new THREE.ShaderMaterial({ uniforms: { ...U, map: { value: glowTex }, amt: { value: 1 } }, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
    vertexShader: `attribute vec4 seed; uniform float time; varying float vA; varying vec3 vC;
      void main(){ vec3 p = vec3(seed.x + sin(time * 0.2 + seed.z * 40.) * 2., -1.15 - seed.w * 1.5, seed.y + cos(time * 0.17 + seed.w * 40.) * 2.);
        float tw = 0.5 + 0.5 * sin(time * (1. + seed.z * 2.) + seed.w * 60.); vA = 0.25 + 0.75 * tw;
        vC = mix(vec3(0.35, 0.9, 1.0), vec3(0.6, 1.0, 0.8), step(0.7, seed.z)); if (seed.w > 0.93) vC = vec3(1.0, 0.6, 0.95);
        vec4 mv = modelViewMatrix * vec4(p, 1.); gl_PointSize = clamp(70. / -mv.z, 1., 5.); gl_Position = projectionMatrix * mv; }`,
    fragmentShader: `uniform sampler2D map; uniform float amt; varying float vA; varying vec3 vC; void main(){ vec4 s = texture2D(map, gl_PointCoord); gl_FragColor = vec4(vC * s.rgb * 1.4, s.a * vA * 0.7 * amt); }` });
  const plankton = new THREE.Points(plG, plMat); plankton.frustumCulled = false; plankton.renderOrder = 3; W.add(plankton);
  // ======================= giant mushrooms, glowing small mushrooms, moths, spores =======================
  const capCols = ['#ff5fd2', '#59d8ff', '#a56bff', '#4dffb8', '#ff9a4d', '#ff6b8a'];
  function mushroom(parent, x, z, h, capR, ci, seed, opts = {}) {
    const r = rnd(seed), g = new THREE.Group(); g.position.set(x, opts.y ?? groundY(x, z), z); parent.add(g); g.updateMatrixWorld(true);
    const col = new THREE.Color(capCols[ci % capCols.length]), bend = (r() - 0.5) * h * 0.25, bd = r() * 6.28;
    const pts = []; for (let i = 0; i <= 12; i++) { const u = i / 12; pts.push(new THREE.Vector2(capR * 0.16 * (1.25 - 0.35 * u + 0.35 * (1 - u) ** 4), u * h)); }
    const sg = new THREE.LatheGeometry(pts, 14), sp = sg.attributes.position;
    for (let i = 0; i < sp.count; i++) { const u = sp.getY(i) / h; sp.setX(i, sp.getX(i) + Math.cos(bd) * bend * u * u); sp.setZ(i, sp.getZ(i) + Math.sin(bd) * bend * u * u); }
    sg.computeVertexNormals();
    const stemM = new THREE.MeshStandardMaterial({ color: '#e8dcd0', roughness: 0.6, emissive: col.clone().multiplyScalar(0.06) });
    mesh(sg, stemM, g);
    const cap = new THREE.Group(); cap.position.set(Math.cos(bd) * bend, h, Math.sin(bd) * bend); g.add(cap);
    const cp = []; for (let i = 0; i <= 16; i++) { const a = i / 16 * PI / 2; cp.push(new THREE.Vector2(Math.max(0.01, capR * Math.cos(a) * (1 + 0.08 * Math.sin(a * 3))), capR * 0.55 * Math.sin(a) - capR * 0.12)); }
    cp.unshift(new THREE.Vector2(capR * 0.95, -capR * 0.2));
    const capM = new THREE.MeshStandardMaterial({ color: col, roughness: 0.45, emissive: col, emissiveIntensity: 0.28 });
    mesh(new THREE.LatheGeometry(cp, 28), capM, cap);
    const gills = new THREE.RingGeometry(capR * 0.18, capR * 0.96, 40, 1); gills.rotateX(PI / 2);
    mesh(gills, new THREE.MeshBasicMaterial({ color: col.clone().multiplyScalar(1.4), side: THREE.DoubleSide, toneMapped: true }), cap, 0, -capR * 0.15, 0, false);
    const spotM = new THREE.MeshBasicMaterial({ color: new THREE.Color('#fff6e0').lerp(col, 0.3).multiplyScalar(1.6) });
    for (let k = 0; k < 10 + capR * 1.2; k++) { const a = r() * 6.28, e = 0.25 + r() * 1.1; const s = mesh(new THREE.SphereGeometry(capR * (0.04 + r() * 0.05), 8, 5), spotM, cap,
      Math.cos(a) * Math.cos(e) * capR * 0.98, Math.sin(e) * capR * 0.55 - capR * 0.12, Math.sin(a) * Math.cos(e) * capR * 0.98, false); cap.updateMatrixWorld(true); s.lookAt(cap.localToWorld(v3(Math.cos(a) * 9, 9, Math.sin(a) * 9))); s.scale.z = 0.4; }
    g.userData = { cap, ph: r() * 6.28, sway: opts.sway ?? 0.025 };
    return g;
  }
  // keep the giant mushrooms out of every camera, its line of sight and every actor's spot
  const KEEP = [];
  for (const s of SHOTS) { if (s.camBoat || s.camRel || s.set === 'tunnel') continue;
    const a = s.cam[0], b = s.cam[s.cam.length - 1];
    for (const k of [0, 0.5, 1]) { const P = a.pos.map((x, i) => x + (b.pos[i] - x) * k), Lk = a.look.map((x, i) => x + (b.look[i] - x) * k); const d = Math.hypot(Lk[0] - P[0], Lk[1] - P[1], Lk[2] - P[2]);
      for (let u = 0; u <= Math.min(d, 40); u += 2.5) KEEP.push([P[0] + (Lk[0] - P[0]) * u / d, P[1] + (Lk[1] - P[1]) * u / d, P[2] + (Lk[2] - P[2]) * u / d, 1.5]); }
    for (const d of Object.values(s.actors)) { if (!d || d.inBoat || d.attach || !d.pos) continue; KEEP.push([d.pos[0], 3, d.pos[2], 4]); if (d.path) KEEP.push([d.path.p[0], 3, d.path.p[2], 4]); } }
  const blocked = (x, z, h, cr) => KEEP.some(([px, py, pz, pad]) => { const d = Math.hypot(px - x, pz - z); return (d < 3.5 + pad && py < h) || (d < cr + 2 + pad && py > h - cr * 0.45 && py < h + cr * 0.75); });
  const shrooms = [];
  const SMASH = [];                                                    // mushrooms the golems knock over: {g, t0, axis}
  { const r = rnd(91), inPath = (x, z) => (x > -60 && x < 40 && z > 120 && z < 235) || (x > -232 && x < -150 && z > 214 && z < 292);
    // the Mushroom Forest: a dense wood of giant mushrooms around the clearing
    for (let i = 0, tries = 0; i < 130 && tries < 3000; tries++) {
      const a = r() * 6.28, d = Math.sqrt(r()) * FOREST.r, x = FOREST.x + Math.cos(a) * d, z = FOREST.z + Math.sin(a) * d;
      if (Math.hypot(x - CLEAR.x, z - CLEAR.z) < 24 || Math.hypot(x - BIGM.x, z - BIGM.z) < 16 || inPath(x, z) || lakeD(x, z) < 1.08) continue;
      if (shrooms.some(g => Math.hypot(g.position.x - x, g.position.z - z) < 9)) continue;
      const h = 16 + r() * 40; if (blocked(x, z, h, h * 0.6)) continue; shrooms.push(mushroom(W, x, z, h, h * (0.35 + r() * 0.25), i, 300 + i)); i++;
    }
    // more giants scattered around the cavern (never in the lake)
    for (let i = 0; i < 45; i++) { const a = r() * 6.28, d = 120 + r() * 330, x = Math.cos(a) * d, z = Math.sin(a) * d;
      if (lakeD(x, z) < 1.12 || Math.abs(x - fissureX(z)) < 22 || Math.hypot(x - TOWER.x, z - TOWER.z) < 50 || Math.hypot(x - SHORE.x, z - SHORE.z) < 70 || inPath(x, z)) continue;
      const h = 18 + r() * 40; if (blocked(x, z, h, h * 0.6)) continue; shrooms.push(mushroom(W, x, z, h, h * (0.35 + r() * 0.25), i + 3, 700 + i)); }
    // the biggest mushroom of all
    shrooms.push(mushroom(W, BIGM.x, BIGM.z, BIGM.h, BIGM.r, 0, 4242, { sway: 0.015 }));
    // the five the golems smash on their way in (their stems snap and they fall away from the golems)
    [[-177, 236, 14, 0], [-180, 250, 12, 1], [-174, 270, 16, 2], [-178, 282, 11, 3], [-172, 224, 13, 5]].forEach(([x, z, h, ci], k) => {
      const g = mushroom(W, x, z, h, h * 0.55, ci, 1100 + k); shrooms.push(g); SMASH.push({ g, k, axis: v3((k - 2) * 0.15, 0, -1).normalize() }); });
  }
  const BIG = shrooms[shrooms.length - 6];
  // small glowing mushrooms in clumps (instanced): stems + caps
  { const r = rnd(95), N = 2600, stemI = new THREE.InstancedMesh(new THREE.CylinderGeometry(0.08, 0.12, 1, 6), new THREE.MeshStandardMaterial({ color: '#e8e0d8', roughness: 0.6 }), N);
    const capG = new THREE.SphereGeometry(0.5, 12, 6, 0, PI * 2, 0, PI / 2); const capI = new THREE.InstancedMesh(capG, new THREE.MeshBasicMaterial({ color: '#ffffff' }), N);
    const M = new THREE.Matrix4(); let n = 0;
    const clumps = [];
    for (let i = 0; i < 260; i++) { const a = r() * 6.28, d = Math.sqrt(r()) * (FOREST.r + 20); clumps.push([FOREST.x + Math.cos(a) * d, FOREST.z + Math.sin(a) * d]); }
    for (let i = 0; i < 200; i++) { const a = r() * 6.28, d = 1.03 + r() * 0.2; clumps.push([LAKE.x + Math.cos(a) * LAKE.rx * d, LAKE.z + Math.sin(a) * LAKE.rz * d]); }
    for (let i = 0; i < 160; i++) { const a = r() * 6.28, d = 50 + r() * 400; clumps.push([Math.cos(a) * d, Math.sin(a) * d]); }
    for (const [x0, z0] of [[CLEAR.x + 14, CLEAR.z + 6], [CLEAR.x - 12, CLEAR.z - 10], [CLEAR.x + 6, CLEAR.z - 16], [NEAR.x - 10, NEAR.z + 8], [SHORE.x + 24, SHORE.z - 6], [SHORE.x - 26, SHORE.z - 4], ...clumps]) {
      const col = new THREE.Color(capCols[Math.floor(r() * 6)]).multiplyScalar(1.6), k = 4 + Math.floor(r() * 8);
      for (let j = 0; j < k && n < N; j++) { const x = x0 + (r() - 0.5) * 5, z = z0 + (r() - 0.5) * 5;
        if (lakeD(x, z) < 1.02 || Math.abs(x - fissureX(z)) < 12) continue;
        const y = groundY(x, z), h = 0.4 + r() * 1.6, cr = h * (0.45 + r() * 0.3);
        M.makeScale(1 + h * 0.4, h, 1 + h * 0.4).setPosition(x, y + h / 2, z); stemI.setMatrixAt(n, M);
        M.makeScale(cr * 2, cr * 1.1, cr * 2).setPosition(x, y + h - 0.05, z); capI.setMatrixAt(n, M); capI.setColorAt(n, col); n++; } }
    stemI.count = capI.count = n; W.add(stemI, capI); }
  // forest lights: pink and blue glow under the caps
  for (const [x, z, c] of [[-120, 300, '#ff5fd2'], [-60, 260, '#59d8ff'], [-170, 230, '#a56bff'], [-150, 340, '#4dffb8'], [-80, 350, '#ff6b8a'], [-100, 250, '#ffb0e8']]) {
    const L = new THREE.PointLight(c, 1400, 90, 1.6); L.position.set(x, 14, z); W.add(L); }
  // moths / glowing bugs: two instanced wing meshes flapping about the body axis
  const wingG = (() => { const s = new THREE.Shape(); s.moveTo(0, 0); s.bezierCurveTo(0.3, 0.5, 0.9, 0.55, 1.0, 0.1); s.bezierCurveTo(0.95, -0.3, 0.4, -0.5, 0, -0.15); const g = new THREE.ShapeGeometry(s, 6); g.rotateX(-PI / 2); return g; })();
  const mothMat = new THREE.MeshBasicMaterial({ color: new THREE.Color('#ffe98a').multiplyScalar(2.4), side: THREE.DoubleSide, transparent: true, opacity: 0.95, toneMapped: false });
  const MOTHS = [];
  const addMoths = (cx, cy, cz, n, spread, seed, size = 0.35) => { const r = rnd(seed); for (let i = 0; i < n; i++) MOTHS.push({ c: [cx + (r() - 0.5) * spread, cy + r() * spread * 0.35, cz + (r() - 0.5) * spread], a: [3 + r() * 6, 1 + r() * 2.5, 3 + r() * 6], f: [0.2 + r() * 0.3, 0.3 + r() * 0.4, 0.2 + r() * 0.3], ph: r() * 6.28, s: size * (0.6 + r() * 0.8), flap: 14 + r() * 10, hue: r() }); };
  addMoths(CLEAR.x, 4, CLEAR.z, 160, 60, 501, 0.36);       // the clearing
  addMoths(FOREST.x, 8, FOREST.z, 220, 230, 502, 0.42);    // the forest
  addMoths(NEAR.x, 3, NEAR.z, 50, 50, 503, 0.32);           // the near shore
  addMoths(0, 6, -110, 160, 420, 504, 0.5);                 // over the lake
  addMoths(SHORE.x, 4, SHORE.z - 10, 60, 90, 505, 0.36);    // the far shore
  const wingL = new THREE.InstancedMesh(wingG, mothMat, MOTHS.length), wingR = new THREE.InstancedMesh(wingG, mothMat, MOTHS.length);
  wingL.frustumCulled = wingR.frustumCulled = false; W.add(wingL, wingR);
  { const cA = new THREE.Color('#ffe98a').multiplyScalar(2.4), cB = new THREE.Color('#8affe0').multiplyScalar(2.2), cC = new THREE.Color('#ff9ae8').multiplyScalar(2.2);
    MOTHS.forEach((m, i) => { const c = m.hue < 0.55 ? cA : m.hue < 0.8 ? cB : cC; wingL.setColorAt(i, c); wingR.setColorAt(i, c); }); }
  // spores: in the forest they drift DOWN like snow; elsewhere a few rise
  const NSP = 9000, spSeed = new Float32Array(NSP * 4);
  { const r = rnd(97); for (let i = 0; i < NSP; i++) { const inF = i < 7000, a = r() * 6.28, d = inF ? Math.sqrt(r()) * (FOREST.r + 20) : 60 + r() * 400;
      spSeed.set([(inF ? FOREST.x : 0) + Math.cos(a) * d, (inF ? FOREST.z : 0) + Math.sin(a) * d, r(), inF ? r() * 0.5 : 0.5 + r() * 0.5], i * 4); } }
  const spG = new THREE.BufferGeometry(); spG.setAttribute('position', new THREE.Float32BufferAttribute(new Float32Array(NSP * 3), 3)); spG.setAttribute('seed', new THREE.BufferAttribute(spSeed, 4));
  const spMat = new THREE.ShaderMaterial({ uniforms: { ...U, map: { value: glowTex } }, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
    vertexShader: `attribute vec4 seed; uniform float time; varying float vA; varying vec3 vC;
      void main(){ float snow = step(seed.w, 0.5); float u = fract(time * (0.012 + snow * 0.02) * (0.5 + seed.z) + seed.w * 1.7 + seed.z * 3.1);
        float y = mix(1. + u * 70., 46. - u * 46., snow);
        vec3 p = vec3(seed.x + sin(time * 0.3 + seed.z * 50.) * 3., y, seed.y + cos(time * 0.27 + seed.w * 50.) * 3.);
        vA = sin(3.14159 * u) * (0.6 + 0.4 * sin(time * 2. + seed.z * 90.)); vC = mix(vec3(1.0, 0.5, 0.9), vec3(0.5, 0.95, 1.0), step(0.55, fract(seed.z * 7.)));
        vec4 mv = modelViewMatrix * vec4(p, 1.); gl_PointSize = clamp(90. / -mv.z, 1., 9.); gl_Position = projectionMatrix * mv; }`,
    fragmentShader: `uniform sampler2D map; varying float vA; varying vec3 vC; void main(){ vec4 s = texture2D(map, gl_PointCoord); gl_FragColor = vec4(vC * s.rgb * 1.6, s.a * vA * 0.85); }` });
  const spores = new THREE.Points(spG, spMat); spores.frustumCulled = false; W.add(spores);
  // ======================= the Crystal Baron's tower =======================
  const tower = new THREE.Group(); tower.position.set(TOWER.x, 0, TOWER.z); tower.rotation.y = PI; W.add(tower);
  const towerR = y => 6 + 15 * (1 - y / TOWER.top) ** 1.3;
  { const pts = []; for (let i = 0; i <= 30; i++) { const y = i / 30 * TOWER.top; pts.push(new THREE.Vector2(towerR(y) * 0.92, y)); }
    const core = new THREE.LatheGeometry(pts, 40); const coreM = new THREE.MeshStandardMaterial({ color: '#2a1440', roughness: 0.15, metalness: 0.3, emissive: '#5a1aa0', emissiveIntensity: 0.35 }); mesh(core, coreM, tower); }
  const towerList = [], r2 = rnd(131);
  for (let y = 2; y < TOWER.top - 4; y += 2.4) { const rr = towerR(y), n = Math.round(rr * 1.3);
    for (let k = 0; k < n; k++) { const a = k / n * 2 * PI + r2() * 0.3 + y * 0.13;
      if (y < 13 && Math.abs(((a % (2 * PI)) + 2 * PI) % (2 * PI) - PI / 2) < 0.45) continue;            // the door opening (+z)
      if (Math.abs(y - TOWER.balY) < 9) continue;
      const out = v3(Math.cos(a), 0.55 + r2() * 0.8, Math.sin(a)).normalize(), len = 3 + r2() * 7 * (1 - y / 400);
      const col = r2() < 0.72 ? PAL.purple : r2() < 0.6 ? PAL.violet : r2() < 0.6 ? PAL.blue : PAL.gold;
      towerList.push({ p: [Math.cos(a) * rr * 0.85, y, Math.sin(a) * rr * 0.85], n: [out.x, out.y, out.z], len, w: len * (0.3 + r2() * 0.12), col: col.clone().multiplyScalar(0.75 + r2() * 0.5), spin: r2() * 6 }); } }
  const towerMat = crystalMat({ fogAmt: 0.35, glow: 1.15, twinkle: 0.15 });
  const towerCry = crystalField(towerList, towerMat, tower);
  // the crown at the top: a burst of big crystals meeting the ceiling
  crystalField(Array.from({ length: 26 }, (_, k) => { const a = k / 26 * 2 * PI, t = v3(Math.cos(a) * 0.8, 0.9 + (k % 3) * 0.3, Math.sin(a) * 0.8).normalize(); return { p: [Math.cos(a) * 4, TOWER.top - 8, Math.sin(a) * 4], n: [t.x, t.y, t.z], len: 14 + (k % 4) * 5, w: 3.5, col: (k % 4 ? PAL.purple : PAL.gold).clone(), spin: k }; }), towerMat, tower);
  const goldM = std('#e0b040', { metalness: 1, roughness: 0.28 });
  for (const y of [14, 36, 58, 98, 128, 160, 190, 214]) { const t = new THREE.TorusGeometry(towerR(y) * 0.98, 0.55, 8, 60); t.rotateX(PI / 2); mesh(t, goldM, tower, 0, y, 0, false); }
  // the balcony where the Baron stands
  { const by = TOWER.balY, R0 = TOWER.balR;
    const deck = new THREE.CylinderGeometry(R0, R0 - 2, 1.4, 48); mesh(deck, tm('slab', '#c8b8d8'), tower, 0, by - 0.7, 0);
    mesh(new THREE.TorusGeometry(R0, 0.4, 8, 60).rotateX(PI / 2), goldM, tower, 0, by - 0.1, 0, false);
    for (let k = 0; k < 36; k++) { const a = k / 36 * 2 * PI; mesh(new THREE.CylinderGeometry(0.16, 0.16, 2.2, 6), goldM, tower, Math.cos(a) * (R0 - 0.5), by + 1.1, Math.sin(a) * (R0 - 0.5), false); }
    mesh(new THREE.TorusGeometry(R0 - 0.5, 0.18, 6, 60).rotateX(PI / 2), goldM, tower, 0, by + 2.2, 0, false);
    // brackets under the balcony
    for (let k = 0; k < 12; k++) { const a = k / 12 * 2 * PI, b = mesh(new THREE.BoxGeometry(0.8, 6, 0.8), goldM, tower, Math.cos(a) * (R0 - 4), by - 3.5, Math.sin(a) * (R0 - 4), false); b.rotation.set(0, -a, 0.6); b.rotateZ(0); }
    // banners hanging from the balcony
    const banTex = (() => { const c = document.createElement('canvas'); c.width = 64; c.height = 160; const g = c.getContext('2d'); g.fillStyle = '#3a1060'; g.fillRect(0, 0, 64, 160); g.fillStyle = '#e0b040'; g.fillRect(0, 0, 64, 6); g.fillRect(0, 154, 64, 6);
      g.beginPath(); g.moveTo(32, 40); g.lineTo(46, 80); g.lineTo(32, 120); g.lineTo(18, 80); g.closePath(); g.fill(); g.fillStyle = '#c98cff'; g.beginPath(); g.moveTo(32, 52); g.lineTo(40, 80); g.lineTo(32, 108); g.lineTo(24, 80); g.closePath(); g.fill();
      const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t; })();
    const banners = [];
    for (let k = 0; k < 8; k++) { const a = PI / 2 + (k - 3.5) * 0.4, g = new THREE.PlaneGeometry(3, 10, 2, 10); g.translate(0, -5, 0);
      const o = mesh(g, new THREE.MeshStandardMaterial({ map: banTex, side: THREE.DoubleSide, roughness: 0.8 }), tower, Math.cos(a) * (R0 + 0.1), by - 1.2, Math.sin(a) * (R0 + 0.1), false); o.rotation.y = PI / 2 - a; o.userData.base = Float32Array.from(g.attributes.position.array); banners.push(o); }
    tower.userData.banners = banners; }
  // the door: a big arch of gold and a wall of crystal that bursts
  const doorZ = towerR(6) * 0.9;
  { const arch = new THREE.TorusGeometry(6, 0.9, 10, 30, PI); mesh(arch, goldM, tower, 0, 9, doorZ, false);
    for (const s of [-1, 1]) mesh(new THREE.BoxGeometry(1.8, 9, 1.8), goldM, tower, s * 6, 4.5, doorZ, false);
    const steps = new THREE.BoxGeometry(16, 0.6, 6); for (let k = 0; k < 3; k++) mesh(steps, tm('slab', '#b8a8c8'), tower, 0, 0.3 + k * 0.6 - 0.6, doorZ + 4 - k * 1.5); }
  const doorShards = [];
  { const r = rnd(141); for (let i = 0; i < 46; i++) { const x = (r() - 0.5) * 10.5, y = 0.6 + r() * 13, inArch = Math.abs(x) < 6 && (y < 9 || Math.hypot(x, y - 9) < 6); if (!inArch) continue;
      const len = 2 + r() * 3; doorShards.push({ p: [x, y, doorZ - 0.4], n: [(r() - 0.5) * 0.6, 1, (r() - 0.3) * 0.6], len, w: len * 0.6, col: PAL.violet.clone().multiplyScalar(0.8 + r() * 0.5), spin: r() * 6 }); } }
  const doorM = crystalField(doorShards, crystalMat({ glow: 1.2, twinkle: 0.2 }), tower);
  const towerLight = new THREE.PointLight('#b070ff', 1200, 260, 1.5); towerLight.position.set(TOWER.x, 140, TOWER.z - 60); W.add(towerLight);
  const balLight = new THREE.PointLight('#ffd890', 40, 40, 1.6); balLight.position.set(TOWER.x - 9, TOWER.balY + 13, TOWER.z - TOWER.balR - 6); W.add(balLight);
  // a ring of small lamps spiralling up the tower
  { const pts = []; for (let k = 0; k < 160; k++) { const y = 4 + k * 1.4, a = k * 0.55; const rr = towerR(y) + 0.4; pts.push(TOWER.x + Math.cos(a) * rr, y, TOWER.z + Math.sin(a) * rr); }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pts, 3));
    W.add(new THREE.Points(g, new THREE.PointsMaterial({ map: glowTex, color: '#ffd27a', size: 2.4, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending }))); }

  const timberM = tm('wood', '#6a4428');
  const railM = std('#5a5a62', { metalness: 0.9, roughness: 0.35 });
  // ======================= the far shore: the Baron's landing (crystal pillars, gold braziers, boulders) =======================
  const shore = new THREE.Group(); W.add(shore);
  const fires = [];
  { const r = rnd(211), rockM = tm('rock', '#7a6c84');
    for (let i = 0; i < 70; i++) { const a = r() * PI + PI, d = 70 + r() * 70, x = SHORE.x + Math.cos(a) * d * 1.6, z = SHORE.z + Math.sin(a) * d * 0.6 - 20;
      if (lakeD(x, z) < 1.05) continue; const s = 2 + r() * 7, o = mesh(new THREE.DodecahedronGeometry(s, 1), rockM, shore, x, groundY(x, z) + s * 0.3, z); o.scale.y = 0.6 + r() * 0.5; o.rotation.set(r(), r() * 3, r()); }
    // two rows of crystal pillars leading up from the water to where the Baron stands
    const pil = []; for (let k = 0; k < 6; k++) for (const s of [-1, 1]) { const x = SHORE.x + s * (14 + k * 2), z = SHORE.z + 26 - k * 9, col = k % 2 ? PAL.purple : PAL.gold;
      pil.push({ p: [x, groundY(x, z) - 0.5, z], n: [s * 0.12, 1, 0.05], len: 10 + k * 2.4, w: 3.2, col: col.clone().multiplyScalar(0.9), spin: k });
      pil.push({ p: [x + s * 1.6, groundY(x, z) - 0.5, z + 1], n: [s * 0.5, 1, 0.2], len: 5 + k, w: 1.8, col: PAL.blue.clone(), spin: k + 1 }); }
    crystalField(pil, lowMat, shore);
    // gold braziers with purple crystal fire
    for (const s of [-1, 1]) { const x = SHORE.x + s * 9, z = SHORE.z + 4, y = groundY(x, z);
      mesh(new THREE.CylinderGeometry(0.5, 0.8, 5, 10), goldM, shore, x, y + 2.5, z); const bowl = mesh(new THREE.SphereGeometry(1.6, 16, 8, 0, PI * 2, PI / 2, PI / 2), goldM, shore, x, y + 5.8, z);
      const f = new THREE.Sprite(new THREE.SpriteMaterial({ map: glowTex, color: '#c46bff', transparent: true, depthWrite: false, blending: THREE.AdditiveBlending })); f.position.set(x, y + 7, z); f.scale.setScalar(5); shore.add(f);
      const L = new THREE.PointLight('#c070ff', 300, 40, 1.6); L.position.set(x, y + 8, z); shore.add(L); fires.push({ f, L, ph: s }); }
    // the near shore: an old jetty of rotten posts
    for (let k = 0; k < 6; k++) { const x = NEAR.x - 6 + (k % 2) * 4.5, z = NEAR.z - 2 - Math.floor(k / 2) * 5; const o = mesh(new THREE.CylinderGeometry(0.3, 0.35, 5, 8), darkWood, W, x, -0.5, z); o.rotation.z = (r() - 0.5) * 0.25; }
    for (let k = 0; k < 4; k++) { const o = mesh(new THREE.BoxGeometry(5.5, 0.25, 1.1), woodM, W, NEAR.x - 3.75, 1.2, NEAR.z - 1 - k * 1.5); o.rotation.set((r() - 0.5) * 0.15, (r() - 0.5) * 0.1, (r() - 0.5) * 0.2); if (k === 3) o.rotation.z = 0.5; }
    // tunnel mouths in the walls (where the heroes came in)
    for (const [x, z, ry] of [[-300, 380, 2.4], [-420, 180, 1.8]]) { const g = new THREE.CircleGeometry(9, 24, 0, PI); const o = mesh(g, new THREE.MeshBasicMaterial({ color: '#040205' }), W, x, groundY(x, z), z, false); o.rotation.y = ry; }
  }
  // ======================= the deep tunnel set =======================
  const tun = new THREE.Group(); tun.position.set(TUN.x, 0, TUN.z); W.add(tun);
  const TL = 90;
  { const g = new THREE.CylinderGeometry(6.2, 6.2, TL, 36, 60, true); g.rotateX(PI / 2); const p = g.attributes.position, col = [];
    for (let i = 0; i < p.count; i++) { const x = p.getX(i), y = p.getY(i), z = p.getZ(i); const n = fbm3(x * 0.25 + 3, y * 0.25, z * 0.12), n2 = noise3(x * 1.2, y * 1.2, z * 1.2);
      const k = 0.78 + n * 0.45 + n2 * 0.08; let yy = y * k + 2.5, xx = x * k * 0.9; if (yy < 0.05) yy = -0.05 + n2 * 0.08; p.setXYZ(i, xx, yy, z); const w = 0.6 + n * 0.5; col.push(w * 1.05, w * 0.82, w * 0.7); }
    g.setAttribute('color', new THREE.Float32BufferAttribute(col, 3)); g.computeVertexNormals();
    const uv = g.attributes.uv; for (let i = 0; i < p.count; i++) uv.setXY(i, p.getZ(i) / 3 + p.getX(i) / 6, p.getY(i) / 3);
    mesh(g, tm('rock', '#a07a68', { vertexColors: true, side: THREE.BackSide }), tun, 0, 0, -TL / 2 + 25, false);
    const fl = new THREE.PlaneGeometry(9, TL, 10, 60).rotateX(-PI / 2); const fp = fl.attributes.position; for (let i = 0; i < fp.count; i++) fp.setY(i, (noise2(fp.getX(i), fp.getZ(i) * 0.5) - 0.5) * 0.15);
    fl.computeVertexNormals(); const fuv = fl.attributes.uv; for (let i = 0; i < fp.count; i++) fuv.setXY(i, fp.getX(i), fp.getZ(i));
    mesh(fl, tm('dirt', '#7a5a48'), tun, 0, 0, -TL / 2 + 25, false); }
  for (const [z, ry] of [[24.5, PI], [-64.5, 0]]) { const c = new THREE.CircleGeometry(8, 24); const o = mesh(c, tm('rock', '#4a3a34'), tun, 0, 2.5, z, false); o.rotation.y = ry; }
  for (let z = 20; z > -TL + 25; z -= 7) { for (const s of [-1, 1]) mesh(new THREE.BoxGeometry(0.6, 6.4, 0.6), timberM, tun, s * 4.2, 3.2, z); mesh(new THREE.BoxGeometry(9.2, 0.7, 0.7), timberM, tun, 0, 6.6, z);
    for (const s of [-1, 1]) { const b = mesh(new THREE.BoxGeometry(0.4, 2.2, 0.4), timberM, tun, s * 3.5, 5.8, z); b.rotation.z = s * 0.75; } }
  for (const s of [-0.7, 0.7]) mesh(new THREE.BoxGeometry(0.12, 0.14, TL), railM, tun, s, 0.1, -TL / 2 + 25, false);
  for (let z = 20; z > -TL + 25; z -= 1.2) mesh(new THREE.BoxGeometry(2.2, 0.12, 0.45), darkWood, tun, 0, 0.04, z, false);
  const tunLights = [];
  for (let k = 0; k < 6; k++) { const z = 14 - k * 9; lantern(tun, (k % 2 ? 2.2 : -2.2), 6.2, z, 0.5);
    if (k < 4) { const L = new THREE.PointLight('#ffa860', 60, 22, 1.6); L.position.set((k % 2 ? 2.2 : -2.2), 5, z); tun.add(L); tunLights.push(L); } }
  const tunHeat = new THREE.PointLight('#ff5a10', 220, 60, 1.4); tunHeat.position.set(0, 2, -50); tun.add(tunHeat);
  // crystal veins in the tunnel walls
  { const list = [], r = rnd(171); for (let i = 0; i < 70; i++) { const z = 18 - r() * 70, s = r() < 0.5 ? -1 : 1, y = 0.8 + r() * 5, x = s * (4.6 + r() * 0.6), col = r() < 0.6 ? PAL.purple : r() < 0.5 ? PAL.blue : PAL.gold;
      for (let j = 0; j < 3; j++) list.push({ p: [x, y + (r() - 0.5), z + (r() - 0.5)], n: [-s * (0.6 + r() * 0.4), (r() - 0.3), (r() - 0.5) * 0.6], len: 0.5 + r() * 1.2, w: 0.25 + r() * 0.2, col: col.clone(), spin: r() * 6 }); }
    crystalField(list, crystalMat({ glow: 0.9, twinkle: 0.3, fogAmt: 0.2 }), tun); }
  // rubble and a broken cart in the tunnel
  { const r = rnd(181); for (let i = 0; i < 40; i++) { const o = mesh(new THREE.DodecahedronGeometry(0.2 + r() * 0.45, 0), tm('rock', '#8a6a58'), tun, (r() < 0.5 ? -1 : 1) * (2.8 + r() * 1.2), 0.15, 18 - r() * 60); o.rotation.set(r() * 3, r() * 3, 0); } }
  const egglet = v3(TUN.x - 4.3, 2.5, TUN.z - 8);         // where the warm crystal sits in the wall

  // ======================= per-frame animation =======================
  const M4 = new THREE.Matrix4(), Q = new THREE.Quaternion(), E = new THREE.Euler(), S = new THREE.Vector3(), P = new THREE.Vector3();
  const dripG = new THREE.BufferGeometry(); dripG.setAttribute('position', new THREE.Float32BufferAttribute(new Float32Array(dripSrc.length * 3), 3));
  const drips = new THREE.Points(dripG, new THREE.PointsMaterial({ map: glowTex, color: '#9fe0ff', size: 1.4, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending })); drips.frustumCulled = false; W.add(drips);
  const Qa = new THREE.Quaternion();

  function update(t, info = {}) {
    U.time.value = t;
    // moths
    MOTHS.forEach((m, i) => { const x = m.c[0] + Math.sin(t * m.f[0] + m.ph) * m.a[0], y = m.c[1] + Math.sin(t * m.f[1] * 1.3 + m.ph * 2) * m.a[1], z = m.c[2] + Math.cos(t * m.f[2] + m.ph * 1.7) * m.a[2];
      const vx = Math.cos(t * m.f[0] + m.ph) * m.a[0] * m.f[0], vz = -Math.sin(t * m.f[2] + m.ph * 1.7) * m.a[2] * m.f[2], yaw = Math.atan2(vx, vz);
      const fl = Math.sin(t * m.flap + m.ph * 10) * 0.9;
      for (const [wm, s] of [[wingL, 1], [wingR, -1]]) { E.set(0, yaw + (s > 0 ? -PI / 2 : PI / 2), s * fl, 'YXZ'); Q.setFromEuler(E); M4.compose(P.set(x, y, z), Q, S.set(m.s, m.s, m.s * (s > 0 ? 1 : -1))); wm.setMatrixAt(i, M4); } });
    wingL.instanceMatrix.needsUpdate = wingR.instanceMatrix.needsUpdate = true;
    // fish: schools circling; at info.flee = {t0, x, z} every fish darts away from that point and dives
    const fl = info.flee, gp = fishGlowG.attributes.position;
    FISH.forEach((f, i) => { const a = f.ph + t * f.w; let x = f.c[0] + Math.cos(a) * f.rad, z = f.c[1] + Math.sin(a) * f.rad, y = f.y + Math.sin(t * 1.3 + f.ph) * 0.15;
      let yaw = Math.atan2(-Math.sin(a) * f.w, Math.cos(a) * f.w) + Math.sin(t * 8 + f.wob) * 0.15, s = f.s;
      if (fl && t > fl.t0) { const dt = t - fl.t0 - (f.wob % 1) * 0.25; if (dt > 0) { const fx = fl.x, fz = fl.z; const dx = f.c[0] - fx, dz = f.c[1] - fz, dd = Math.hypot(dx, dz) + 1;
          const dist = 26 * (1 - Math.exp(-dt * 1.6)) * 4 + dt * 6; x += dx / dd * dist; z += dz / dd * dist; y -= Math.min(6, dt * 2.5); yaw = Math.atan2(dx, dz); s *= Math.max(0, 1 - dt * 0.12); } }
      if (fl && fl.back && t > fl.back) { const k = clamp01((t - fl.back) / 6); s = f.s * k; y = f.y - 4 * (1 - k); }
      E.set(0, yaw, 0); Q.setFromEuler(E); M4.compose(P.set(x, y, z), Q, S.setScalar(s)); fishM.setMatrixAt(i, M4); gp.setXYZ(i, x, s > 0.05 ? y + 0.4 : -99, z); });
    fishM.instanceMatrix.needsUpdate = true; gp.needsUpdate = true;
    // mushrooms breathe and sway; the five in the golems' way snap and fall
    for (const g of shrooms) { const d = g.userData; d.cap.rotation.set(Math.sin(t * 0.5 + d.ph) * d.sway, 0, Math.cos(t * 0.4 + d.ph) * d.sway); d.cap.scale.setScalar(1 + Math.sin(t * 0.9 + d.ph) * 0.012); }
    const st = info.smashT ?? 1e9;
    for (const s of SMASH) { const dt = t - (st + s.k * 0.42); const k = dt <= 0 ? 0 : Math.min(1, (dt / 0.9) ** 2), bounce = dt > 0.9 ? Math.sin(Math.min(dt - 0.9, 0.5) * 12) * 0.05 * Math.exp(-(dt - 0.9) * 5) : 0;
      Qa.setFromAxisAngle(s.axis, k * 1.48 + bounce); s.g.quaternion.copy(Qa); }
    // the biggest cap shivers when the rock hits, then bursts (scale pops)
    if (info.popT !== undefined) { const dt = t - info.popT; BIG.userData.cap.visible = dt < 0.12; if (dt > -0.05 && dt < 0.12) BIG.userData.cap.scale.setScalar(1 + Math.max(0, dt + 0.05) * 3); }
    // lanterns sway
    for (const l of swayLamps) l.piv.rotation.set(Math.sin(t * 1.1 + l.ph) * 0.12 + (info.shake || 0) * Math.sin(t * 23 + l.ph) * 0.3, 0, Math.cos(t * 0.9 + l.ph) * 0.1);
    for (const s of steamM) { const d = s.userData, u = (t * d.sp + d.ph) % 1; s.position.set(d.x + d.dr * u, d.y0 + 1 + u * 40, d.z + Math.sin(t * 0.3 + d.ph * 9) * 3); s.scale.setScalar(d.s * (0.5 + u * 1.6)); s.material.opacity = Math.sin(PI * u) * 0.22; }
    for (const m of mists) { const d = m.userData, u = (t * 0.25 + d.ph) % 1, a = d.k * 2.4; m.position.set(d.base.x + d.side.x * Math.sin(a) * d.wid * 0.5 + Math.cos(a) * 4 * u, d.base.y + u * 18, d.base.z + d.side.z * Math.sin(a) * d.wid * 0.5 + Math.sin(a) * 4 * u);
      m.scale.setScalar(10 + u * 22); m.material.opacity = Math.sin(PI * u) * 0.28; }
    { const p = dripG.attributes.position; dripSrc.forEach(([x, y, z, ph], i) => { const u = ((t + ph) % 6) / 6, fall = Math.max(0, u - 0.6) / 0.4; p.setXYZ(i, x, y - 0.5 - fall * fall * (y + 2), z); }); p.needsUpdate = true; }
    for (const b of tower.userData.banners) { const p = b.geometry.attributes.position, base = b.userData.base; for (let i = 0; i < p.count; i++) { const y = base[i * 3 + 1]; p.setZ(i, Math.sin(-y * 0.5 + t * 1.6) * (-y) * 0.04); } p.needsUpdate = true; }
    for (const L of lavaLights) L.intensity = L.userData.I * (0.85 + 0.15 * Math.sin(t * 3.1 + L.position.z));
    for (const L of tunLights) L.intensity = 60 * (0.9 + 0.1 * Math.sin(t * 13 + L.position.z));
    for (const f of fires) { const k = 0.85 + 0.15 * Math.sin(t * 9 + f.ph) * Math.sin(t * 5.3 + f.ph * 2); f.f.scale.setScalar(5 * k); f.L.intensity = 300 * k; }
  }

  return { group: W, update, U, waterU, ceilMat, glintMat, towerMat, lowMat, crystalMat, crystalField, crystalG, PAL, tower, towerR, doorZ, shell, tun, fishMat, fishG, lantern, rope, mushroom,
    towerLight, balLight, tunLights, lavaLights, woodM, darkWood, ropeM, timberM, goldM, shrooms, BIG, SMASH, plMat, glints: glintPts, fires };
}
