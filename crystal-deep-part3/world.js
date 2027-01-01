// The Crystal Deep: the cavern shell with its crystal "sky", waterfalls and glowing lakes, lava canal and fissure,
// giant mushrooms, moths and spores, the village Glimmer Hollow (mushroom houses, rope bridges, market, river, fish,
// waterwheel), the Crystal Baron's tower, the mine gate and the deep tunnel set. Everything animates from t only.
import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { rnd, noise2, noise3, fbm2, fbm3, lerp, clamp01, ramp, v3, CAVE, TOWER, CANAL, BRIDGE, LEDGE, CRACK, GATE, MARKET, TUN, LAKES, WEDGE, SKY,
  riverZ, fissureX, floorH, groundY } from './util.js';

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
  const FS = 1000, FN = 250;
  const floorG = new THREE.PlaneGeometry(FS, FS, FN, FN); floorG.rotateX(-PI / 2); floorG.translate(CX, 0, CZ);
  { const p = floorG.attributes.position, col = [];
    for (let i = 0; i < p.count; i++) { const x = p.getX(i), z = p.getZ(i), h = floorH(x, z); p.setY(i, h);
      const m = noise2(x * 0.05, z * 0.05), wet = h < -0.8 ? 0.6 : 1;
      col.push((0.5 + 0.3 * m) * wet, (0.45 + 0.25 * m) * wet, (0.55 + 0.3 * m) * wet); }
    floorG.setAttribute('color', new THREE.Float32BufferAttribute(col, 3)); floorG.computeVertexNormals();
    const uv = floorG.attributes.uv; for (let i = 0; i < p.count; i++) uv.setXY(i, p.getX(i), p.getZ(i));
    // cut the canal out of the floor so its slopes don't cover the canal walls or the crack: drop band triangles, snap the next columns to the walls
    const inBand = i => p.getX(i) > CANAL.x0 - 0.5 && p.getX(i) < CANAL.x1 + 0.5;
    const idx = floorG.index.array, keep = [];
    for (let k = 0; k < idx.length; k += 3) if (!(inBand(idx[k]) || inBand(idx[k + 1]) || inBand(idx[k + 2]))) keep.push(idx[k], idx[k + 1], idx[k + 2]);
    floorG.setIndex(keep);
    for (let i = 0; i < p.count; i++) { const x = p.getX(i); const near = (x > CANAL.x1 + 0.5 && x < CANAL.x1 + 4.5) || (x < CANAL.x0 - 0.5 && x > CANAL.x0 - 4.5); if (near) { p.setX(i, x > CANAL.x1 ? CANAL.x1 : CANAL.x0); p.setY(i, Math.min(p.getY(i), 0.3)); } }
    floorG.computeVertexNormals(); }
  const floorM = tm('dirt', '#8a7a8e', { vertexColors: true });
  mesh(floorG, floorM, W, 0, 0, 0, false);

  // village plaza and paths: cobble discs
  const cobM = tm('cobble', '#b8a8b8');
  { const g = new THREE.CircleGeometry(MARKET.r + 3, 48); g.rotateX(-PI / 2); const uv = g.attributes.uv, p = g.attributes.position; for (let i = 0; i < p.count; i++) uv.setXY(i, p.getX(i), p.getZ(i));
    mesh(g, cobM, W, MARKET.x, 0.04, MARKET.z, false); }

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
  for (let i = 0; i < 260; i++) {
    const a = R() * 2 * PI, d = 90 + R() * 300, x = CX + Math.cos(a) * d, z = CZ + Math.sin(a) * d;
    if (Math.abs(z - riverZ(x)) < 9 || (x > CANAL.x0 - 6 && x < CANAL.x1 + 6) || Math.abs(x - fissureX(z)) < 14) continue;
    if (LAKES.some(L => Math.hypot(x - L.x, z - L.z) < L.r + 4)) continue;
    const y = floorH(x, z), n = 3 + Math.floor(R() * 6), col = pick(R), s = 0.5 + R() * 1.4;
    for (let j = 0; j < n; j++) { const t = v3((R() - 0.5) * 1.2, 1, (R() - 0.5) * 1.2).normalize(); const len = (2 + R() * 6) * s * (j ? 0.6 : 1);
      floorCry.push({ p: [x + (R() - 0.5) * 2 * s, y - 0.3, z + (R() - 0.5) * 2 * s], n: [t.x, t.y, t.z], len, w: len * 0.3, col: col.clone().multiplyScalar(0.7 + R() * 0.4), spin: R() * 6 }); }
  }
  // crystal clusters along the rims of the lava canal (north of the bridge) and the fissure: steam drifts past them
  { const r = rnd(37); for (let z = -230; z < -20; z += 9 + r() * 8) for (const x of [CANAL.x0 - 2.5 - r() * 3, CANAL.x1 + 2.5 + r() * 3]) { const col = pick(r), n = 3 + Math.floor(r() * 4), sc = 0.8 + r() * 1.2;
      for (let j = 0; j < n; j++) { const t = v3((x < CANAL.x0 ? 0.6 : -0.6) + (r() - 0.5), 1, (r() - 0.5)).normalize(); const len = (2.5 + r() * 5) * sc * (j ? 0.6 : 1);
        floorCry.push({ p: [x + (r() - 0.5) * 2, groundY(x, z) - 0.2, z + (r() - 0.5) * 3], n: [t.x, t.y, t.z], len, w: len * 0.3, col: col.clone().multiplyScalar(0.8 + r() * 0.4), spin: r() * 6 }); } }
    for (let z = -300; z < 300; z += 14 + r() * 10) for (const s of [-1, 1]) { const x = fissureX(z) + s * (13 + r() * 4), col = pick(r), n = 3 + Math.floor(r() * 4);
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
  // the canal: lava strip + two rock walls (the far wall has the crack and the ledge)
  { const g = new THREE.PlaneGeometry(CANAL.x1 - CANAL.x0 + 4, CANAL.z1 - CANAL.z0, 8, 200); g.rotateX(-PI / 2);
    mesh(g, lavaMat, W, (CANAL.x0 + CANAL.x1) / 2, CANAL.lavaY, (CANAL.z0 + CANAL.z1) / 2, false); }
  const wallM = tm('rock', '#7a6a70');
  const canalWallM = tm('rock', '#8a6a62');
  function wallPlane(x, z0, z1, y0, y1, face, seed) {   // vertical rock face at x, facing +x (face = 1) or -x (face = -1)
    const nz = Math.max(2, Math.round((z1 - z0) / 1.6)), ny = Math.max(2, Math.round((y1 - y0) / 1.4));
    const g = new THREE.PlaneGeometry(z1 - z0, y1 - y0, nz, ny), p = g.attributes.position, uv = g.attributes.uv;
    for (let i = 0; i < p.count; i++) { const zz = p.getX(i) + (z0 + z1) / 2, yy = p.getY(i) + (y0 + y1) / 2;
      const d = (fbm3(x * 0.1 + seed, yy * 0.12, zz * 0.12) - 0.5) * 3.2 + (noise3(zz * 0.6, yy * 0.6, seed) - 0.5) * 0.5;
      const edge = Math.min(1, (yy - y0) / 3, (y1 - yy) / 1.5);
      p.setXYZ(i, x - face * Math.max(0, d) * clamp01(edge), yy, zz); uv.setXY(i, zz / 1, yy / 1); }
    // rebuild so the plane lies in YZ: we already wrote world positions; fix winding by face
    if (face < 0) { const idx = g.index.array; for (let i = 0; i < idx.length; i += 3) { const t = idx[i]; idx[i] = idx[i + 1]; idx[i + 1] = t; } }
    g.computeVertexNormals(); return mesh(g, canalWallM, W, 0, 0, 0, false);
  }
  // note: PlaneGeometry's default normal is +z; after writing (x, y, z) we flip winding for -x facing walls
  wallPlane(CANAL.x0, CANAL.z0, CANAL.z1, CANAL.floorY, 0.4, -1, 1);                           // near wall (village side), faces +x
  wallPlane(CANAL.x1, CANAL.z0, CRACK.z0, CANAL.floorY, 0.4, 1, 2);                            // far wall pieces, face -x
  wallPlane(CANAL.x1, CRACK.z1, CANAL.z1, CANAL.floorY, 0.4, 1, 3);
  wallPlane(CANAL.x1, CRACK.z0 - 0.3, CRACK.z1 + 0.3, CRACK.y1, 0.4, 1, 4);
  wallPlane(CANAL.x1, CRACK.z0 - 0.3, CRACK.z1 + 0.3, CANAL.floorY, CRACK.y0 + 0.2, 1, 5);
  // the crack: a narrow slit going into the rock (+x), dark inside
  const crackM = tm('rock', '#3a3038');
  const crack = new THREE.Group(); W.add(crack);
  { const D = CRACK.depth, cy = (CRACK.y0 + CRACK.y1) / 2, hgt = CRACK.y1 - CRACK.y0;
    for (const [z, f] of [[CRACK.z0, 1], [CRACK.z1, -1]]) { const g = new THREE.PlaneGeometry(D, hgt + 1, 20, 12), p = g.attributes.position;
      for (let i = 0; i < p.count; i++) { const xx = p.getX(i), yy = p.getY(i); p.setZ(i, (noise3(xx * 0.5, yy * 0.5, z) - 0.5) * 0.5 * f); } g.computeVertexNormals();
      const o = mesh(g, crackM, crack, CANAL.x1 + D / 2, cy, z, false); o.rotation.y = f > 0 ? 0 : PI; }
    const fl = new THREE.PlaneGeometry(D, CRACK.z1 - CRACK.z0 + 0.6); fl.rotateX(-PI / 2); mesh(fl, crackM, crack, CANAL.x1 + D / 2, CRACK.y0, (CRACK.z0 + CRACK.z1) / 2, false);
    const ce = new THREE.PlaneGeometry(D, CRACK.z1 - CRACK.z0 + 0.6); ce.rotateX(PI / 2); mesh(ce, crackM, crack, CANAL.x1 + D / 2, CRACK.y1, (CRACK.z0 + CRACK.z1) / 2, false);
    const en = new THREE.PlaneGeometry(CRACK.z1 - CRACK.z0 + 0.6, hgt + 1); en.rotateY(-PI / 2); mesh(en, crackM, crack, CANAL.x1 + D, cy, (CRACK.z0 + CRACK.z1) / 2, false);
    // a few faint crystals deep in the crack
    crystalField([0, 1, 2, 3].map(k => ({ p: [CANAL.x1 + 6 + k * 2, CRACK.y0, CRACK.z0 + 0.4 + (k % 2) * 1.2], n: [0, 1, (k % 2 ? -0.4 : 0.4)], len: 0.6 + k * 0.15, w: 0.25, col: PAL.violet.clone().multiplyScalar(0.5), spin: k })), crystalMat({ glow: 0.6, twinkle: 0.2 }), crack); }
  // the ledge beside the crack (a rock shelf the heroes land on)
  { const g = new THREE.BoxGeometry(CANAL.x1 - LEDGE.x0 + 1.2, 1.4, LEDGE.z1 - LEDGE.z0, 6, 2, 8), p = g.attributes.position;
    for (let i = 0; i < p.count; i++) { const x = p.getX(i), y = p.getY(i), z = p.getZ(i); p.setXYZ(i, x + (noise3(x, y, z) - 0.5) * 0.3, y + (y < 0 ? (noise3(x * 2, 0, z * 2) - 0.5) * 0.8 : 0), z); }
    g.computeVertexNormals(); const uv = g.attributes.uv; for (let i = 0; i < p.count; i++) uv.setXY(i, p.getX(i) + p.getZ(i), p.getY(i));
    mesh(g, canalWallM, W, (CANAL.x1 + LEDGE.x0) / 2 - 0.3, LEDGE.y - 0.7, (LEDGE.z0 + LEDGE.z1) / 2); }
  // the lava fissure (a second, winding river of lava far away)
  { const segs = 160, pos = [], idx = [], uv = [];
    for (let i = 0; i <= segs; i++) { const z = -440 + i * 820 / segs, x = fissureX(z);
      for (const s of [-1, 1]) { pos.push(x + s * 9, -20, z); uv.push(s, z); } }
    for (let i = 0; i < segs; i++) { const a = i * 2; idx.push(a, a + 2, a + 1, a + 1, a + 2, a + 3); }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); g.setIndex(idx); g.computeVertexNormals();
    mesh(g, lavaMat, W, 0, 0, 0, false); }
  // lava lights
  const lavaLights = [];
  for (const [x, y, z, I] of [[68, -14, -70, 900], [68, -14, -10, 900], [68, -12, 32, 1100], [68, -14, 90, 900], [fissureX(-120), -8, -120, 1500], [fissureX(60), -8, 60, 1500]]) {
    const L = new THREE.PointLight('#ff6a1c', I, 120, 1.7); L.position.set(x, y, z); W.add(L); lavaLights.push(L); L.userData.I = I; }
  // steam puffs + embers over the lava
  const steamM = [];
  { const r = rnd(41); for (let i = 0; i < 90; i++) { const sp = new THREE.Sprite(new THREE.SpriteMaterial({ map: softTex, color: '#d8c8d8', transparent: true, depthWrite: false, opacity: 0, fog: true }));
      const onFis = i % 3 === 0, z = onFis ? -300 + r() * 600 : -200 + r() * 360, x = onFis ? fissureX(z) + (r() - 0.5) * 12 : CANAL.x0 + 1 + r() * (CANAL.x1 - CANAL.x0 - 2);
      sp.userData = { x, z, y0: onFis ? -20 : CANAL.lavaY, ph: r(), sp: 0.12 + r() * 0.1, s: 6 + r() * 10, dr: (r() - 0.5) * 6 }; W.add(sp); steamM.push(sp); } }
  const emberG = new THREE.BufferGeometry(); const NE = 1400; const emberSeed = new Float32Array(NE * 4);
  { const r = rnd(43); for (let i = 0; i < NE; i++) { const onFis = i % 3 === 0, z = onFis ? -300 + r() * 600 : -200 + r() * 360; emberSeed.set([onFis ? fissureX(z) + (r() - 0.5) * 14 : CANAL.x0 + r() * 16, z, r(), onFis ? -20 : CANAL.lavaY], i * 4); } }
  emberG.setAttribute('position', new THREE.Float32BufferAttribute(new Float32Array(NE * 3), 3)); emberG.setAttribute('seed', new THREE.BufferAttribute(emberSeed, 4));
  const emberMat = new THREE.ShaderMaterial({ uniforms: { ...U, map: { value: glowTex }, amt: { value: 1 } }, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
    vertexShader: `attribute vec4 seed; uniform float time; varying float vA;
      void main(){ float u = fract(time * (0.08 + seed.z * 0.08) + seed.z * 7.); vec3 p = vec3(seed.x + sin(time * 0.7 + seed.z * 40.) * 2. * u, seed.w + u * 45., seed.y + cos(time * 0.5 + seed.z * 30.) * 2. * u);
        vA = sin(3.14159 * u) * (0.5 + 0.5 * sin(time * 9. + seed.z * 100.)); vec4 mv = modelViewMatrix * vec4(p, 1.); gl_PointSize = clamp(90. / -mv.z, 1.5, 8.); gl_Position = projectionMatrix * mv; }`,
    fragmentShader: `uniform sampler2D map; uniform float amt; varying float vA; void main(){ vec4 s = texture2D(map, gl_PointCoord); gl_FragColor = vec4(vec3(1.0, 0.55, 0.15) * s.rgb * 2.0, s.a * vA * amt); }` });
  const embers = new THREE.Points(emberG, emberMat); embers.frustumCulled = false; W.add(embers);

  // ======================= water: waterfalls, lakes, the river, fish =======================
  const waterU = { ...U, deep: { value: new THREE.Color('#031a2e') }, glowC: { value: new THREE.Color('#1fb8ff') }, ring: { value: new THREE.Vector3() }, splashes: { value: [new THREE.Vector4(0, 0, -99, 0), new THREE.Vector4(0, 0, -99, 0), new THREE.Vector4(0, 0, -99, 0)] } };
  const waterMat = new THREE.ShaderMaterial({ uniforms: waterU, transparent: true, depthWrite: false,
    vertexShader: `varying vec3 vW; void main(){ vec4 w = modelMatrix * vec4(position, 1.); vW = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }`,
    fragmentShader: `uniform float time, fogNear, fogFar; uniform vec3 fogCol, deep, glowC; uniform vec4 splashes[3]; varying vec3 vW;
      float h(vec2 p){ return fract(sin(dot(p, vec2(127.1,311.7)))*43758.5453); }
      float n(vec2 p){ vec2 i=floor(p), f=fract(p); f=f*f*(3.-2.*f); return mix(mix(h(i),h(i+vec2(1,0)),f.x), mix(h(i+vec2(0,1)),h(i+vec2(1,1)),f.x), f.y); }
      ${fogGLSL}
      void main(){ vec2 p = vW.xz * 0.15;
        float c1 = n(p * 1.3 + vec2(time * 0.12, time * 0.07)), c2 = n(p * 2.1 - vec2(time * 0.09, -time * 0.11));
        float caust = pow(1. - abs(c1 - c2), 6.);
        vec3 V = normalize(cameraPosition - vW); float fr = pow(1. - max(V.y, 0.), 3.);
        vec3 c = deep + glowC * (0.35 + caust * 0.9);
        float rip = 0.;
        for (int i = 0; i < 3; i++) { vec4 s = splashes[i]; float age = time - s.z; if (age > 0. && age < 3.) { float d = length(vW.xz - s.xy); rip += s.w * sin(d * 1.4 - age * 9.) * smoothstep(age * 6. + 3., age * 6., d) * smoothstep(0., age * 6., d) * (1. - age / 3.); } }
        c += glowC * rip * 0.6 + vec3(0.7, 0.9, 1.) * fr * 0.25;
        c = mix(c, fogCol, fogK(vW) * 0.6);
        gl_FragColor = vec4(c, 0.9); }` });
  for (const L of LAKES) { const g = new THREE.CircleGeometry(L.r + 6, 64); g.rotateX(-PI / 2); mesh(g, waterMat, W, L.x, -0.9, L.z, false).renderOrder = 2; }
  // the river: a strip along riverZ(x), from the far west wall to the lava canal
  const RX0 = -430, RX1 = CANAL.x0 + 1;
  { const segs = 220, pos = [], idx = [];
    for (let i = 0; i <= segs; i++) { const x = RX0 + i * (RX1 - RX0) / segs, z = riverZ(x); pos.push(x, -1.1, z - 6, x, -1.1, z + 6); }
    for (let i = 0; i < segs; i++) { const a = i * 2; idx.push(a, a + 1, a + 2, a + 1, a + 3, a + 2); }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setIndex(idx); g.computeVertexNormals();
    const riverMat = waterMat.clone(); riverMat.uniforms = { ...waterU, time: U.time };
    riverMat.fragmentShader = waterMat.fragmentShader.replace('vec2 p = vW.xz * 0.15;', 'vec2 p = vW.xz * 0.15; p.x -= time * 0.5;');
    mesh(g, riverMat, W, 0, 0, 0, false).renderOrder = 2; }
  // waterfalls: curved ribbons from the wall lips into the lakes, with mist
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
  LAKES.forEach((L, li) => {
    const [fx, fy, fz] = L.fall, dir = v3(L.x - fx, 0, L.z - fz).normalize(), side = v3(-dir.z, 0, dir.x), wid = li ? 14 : 20;
    const segs = 40, pos = [], uv = [], idx = [];
    for (let i = 0; i <= segs; i++) { const u = i / segs, out = 4 + 18 * Math.sqrt(u), y = fy - (fy + 0.8) * u * u * 0.4 - (fy + 0.8) * 0.6 * u;
      for (const s of [-1, 1]) { const w = wid * (1 + u * 0.35); pos.push(fx + dir.x * out + side.x * s * w / 2, y, fz + dir.z * out + side.z * s * w / 2); uv.push((s + 1) / 2, 1 - u); } }
    for (let i = 0; i < segs; i++) { const a = i * 2; idx.push(a, a + 1, a + 2, a + 1, a + 3, a + 2); }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); g.setIndex(idx);
    mesh(g, fallMat, W, 0, 0, 0, false).renderOrder = 3;
    // rock spout under the lip
    const sp = new THREE.Mesh(new THREE.IcosahedronGeometry(1, 2), tm('rock', '#7a6c90')); sp.scale.set(wid * 0.8, 8, 14); sp.position.set(fx - dir.x * 4, fy - 5, fz - dir.z * 4); W.add(sp);
    { const fl = new THREE.PointLight('#6ad0ff', 2500, 140, 1.5); fl.position.set(L.x - dir.x * 12, 40, L.z - dir.z * 12); fl.intensity = 5000; fl.distance = 220; W.add(fl);
      const lip = new THREE.PointLight('#8ad8ff', 900, 60, 1.6); lip.position.set(fx + dir.x * 12, fy - 2, fz + dir.z * 12); W.add(lip);
      crystalField(Array.from({ length: 14 }, (_, k) => { const ss = (k / 13 - 0.5) * wid * 1.3, t = v3(dir.x * 0.6, 0.8, dir.z * 0.6).normalize();
        return { p: [fx + side.x * ss + dir.x * 2, fy - 1 - (k % 3) * 2.5, fz + side.z * ss + dir.z * 2], n: [t.x + (k % 2 ? 0.3 : -0.3), t.y, t.z], len: 3 + (k % 4) * 1.6, w: 1.4, col: PAL.blue.clone().multiplyScalar(1.2), spin: k }; }), lowMat, W); }
    const base = v3(fx + dir.x * 22, -0.5, fz + dir.z * 22);
    for (let k = 0; k < 18; k++) { const m = new THREE.Sprite(new THREE.SpriteMaterial({ map: softTex, color: '#bfe6ff', transparent: true, depthWrite: false, opacity: 0 }));
      m.userData = { base, side, k, ph: k / 18, wid }; W.add(m); mists.push(m); }
    const lL = new THREE.PointLight('#38c8ff', 2500, 160, 1.6); lL.position.set(L.x, 12, L.z); W.add(lL);
  });
  // glowing fish: in the lakes (circling) and the river (swimming both ways); some jump
  const fishG = (() => { const b = new THREE.SphereGeometry(0.5, 10, 6); b.scale(0.45, 0.35, 1.2); const t = new THREE.ConeGeometry(0.35, 0.6, 4); t.rotateX(-PI / 2); t.translate(0, 0, -0.75); t.scale(0.2, 1, 1);
    return mergeGeometries([b.toNonIndexed(), t.toNonIndexed()]); })();
  const fishMat = new THREE.MeshBasicMaterial({ color: new THREE.Color('#5ee8ff').multiplyScalar(2.2), toneMapped: false });
  const FISH = [];
  { const r = rnd(77);
    LAKES.forEach(L => { for (let i = 0; i < 70; i++) FISH.push({ kind: 'lake', c: [L.x, L.z], rad: 6 + r() * (L.r - 10), w: (0.08 + r() * 0.12) * (r() < 0.5 ? 1 : -1), ph: r() * 6.28, y: -1.6 - r() * 1.5, s: 0.9 + r() * 1.6 }); });
    for (let i = 0; i < 160; i++) FISH.push({ kind: 'river', x0: RX0 + r() * (RX1 - RX0 - 20), v: (1.5 + r() * 3) * (r() < 0.5 ? 1 : -1), off: (r() - 0.5) * 7, ph: r() * 6.28, y: -1.5 - r() * 0.6, s: 0.6 + r() * 0.9 });
  }
  const fishM = new THREE.InstancedMesh(fishG, fishMat, FISH.length); fishM.frustumCulled = false; W.add(fishM);
  const jumps = [];                               // {t0, x, z, dir, h, s}: fish leaping out of the river
  const addJump = (t0, x, z, h = 2.5, dir = 0, s = 1) => jumps.push({ t0, x, z, h, dir, s });
  { const r = rnd(78); for (let t0 = 2; t0 < 200; t0 += 0.6 + r() * 1.2) { const x = -360 + r() * 400; addJump(t0, x, riverZ(x) + (r() - 0.5) * 6, 1.5 + r() * 2, r() * 6.28, 0.8 + r() * 0.8); } }
  const jumpM = new THREE.InstancedMesh(fishG, fishMat, 220); jumpM.frustumCulled = false; W.add(jumpM);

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
  const shrooms = [];
  { const r = rnd(91);
    for (let i = 0; i < 70; i++) {
      const a = r() * 6.28, d = 95 + r() * 290, x = CX + Math.cos(a) * d, z = CZ + Math.sin(a) * d;
      if (Math.abs(z - riverZ(x)) < 12 || (x > CANAL.x0 - 12 && x < CANAL.x1 + 12) || Math.abs(x - fissureX(z)) < 20 || Math.hypot(x - TOWER.x, z - TOWER.z) < 50 || Math.hypot(x - GATE.x, z - GATE.z) < 45) continue;
      if (LAKES.some(L => Math.hypot(x - L.x, z - L.z) < L.r + 8) || Math.hypot(x + 130, z - 50) < 45) continue;
      const h = 18 + r() * 45; shrooms.push(mushroom(W, x, z, h, h * (0.35 + r() * 0.25), i, 300 + i));
    }
    // the mushroom grove used for the close "moths" shot (west of the village)
    for (const [x, z, h, cr, ci] of [[-150, 60, 34, 14, 0], [-168, 82, 48, 19, 2], [-132, 96, 26, 11, 1], [-178, 46, 22, 9, 3], [-195, 70, 38, 15, 5], [-120, 70, 12, 6, 1]])
      shrooms.push(mushroom(W, x, z, h, cr, ci, 900 + x));
  }
  // small glowing mushrooms in clumps (instanced): stems + caps
  { const r = rnd(95), N = 1600, stemI = new THREE.InstancedMesh(new THREE.CylinderGeometry(0.08, 0.12, 1, 6), new THREE.MeshStandardMaterial({ color: '#e8e0d8', roughness: 0.6 }), N);
    const capG = new THREE.SphereGeometry(0.5, 12, 6, 0, PI * 2, 0, PI / 2); const capI = new THREE.InstancedMesh(capG, new THREE.MeshBasicMaterial({ color: '#ffffff' }), N);
    const M = new THREE.Matrix4(); let n = 0;
    const clumps = []; for (let i = 0; i < 260; i++) { const a = r() * 6.28, d = 20 + r() * 360; clumps.push([CX * 0 + Math.cos(a) * d, CZ * 0.5 + Math.sin(a) * d]); }
    for (const [x0, z0] of [[-150, 66], [-140, 80], [-160, 56], [-128, 62], ...clumps]) {
      const col = new THREE.Color(capCols[Math.floor(r() * 6)]).multiplyScalar(1.6), k = 4 + Math.floor(r() * 8);
      for (let j = 0; j < k && n < N; j++) { const x = x0 + (r() - 0.5) * 5, z = z0 + (r() - 0.5) * 5;
        if (Math.abs(z - riverZ(x)) < 6 || (x > CANAL.x0 - 2 && x < CANAL.x1 + 2) || Math.abs(x - fissureX(z)) < 12 || Math.hypot(x - MARKET.x, z - MARKET.z) < MARKET.r + 3) continue;
        const y = groundY(x, z), h = 0.4 + r() * 1.6, cr = h * (0.45 + r() * 0.3);
        M.makeScale(1 + h * 0.4, h, 1 + h * 0.4).setPosition(x, y + h / 2, z); stemI.setMatrixAt(n, M);
        M.makeScale(cr * 2, cr * 1.1, cr * 2).setPosition(x, y + h - 0.05, z); capI.setMatrixAt(n, M); capI.setColorAt(n, col); n++; } }
    stemI.count = capI.count = n; W.add(stemI, capI); }
  // moths: two instanced wing meshes flapping about the body axis
  const wingG = (() => { const s = new THREE.Shape(); s.moveTo(0, 0); s.bezierCurveTo(0.3, 0.5, 0.9, 0.55, 1.0, 0.1); s.bezierCurveTo(0.95, -0.3, 0.4, -0.5, 0, -0.15); const g = new THREE.ShapeGeometry(s, 6); g.rotateX(-PI / 2); return g; })();
  const mothMat = new THREE.MeshBasicMaterial({ color: new THREE.Color('#ffe98a').multiplyScalar(2.4), side: THREE.DoubleSide, transparent: true, opacity: 0.95, toneMapped: false });
  const MOTHS = [];
  const addMoths = (cx, cy, cz, n, spread, seed, size = 0.35) => { const r = rnd(seed); for (let i = 0; i < n; i++) MOTHS.push({ c: [cx + (r() - 0.5) * spread, cy + r() * spread * 0.35, cz + (r() - 0.5) * spread], a: [3 + r() * 6, 1 + r() * 2.5, 3 + r() * 6], f: [0.2 + r() * 0.3, 0.3 + r() * 0.4, 0.2 + r() * 0.3], ph: r() * 6.28, s: size * (0.6 + r() * 0.8), flap: 14 + r() * 10, hue: r() }); };
  addMoths(-150, 4, 66, 140, 60, 501, 0.4);                 // the grove
  addMoths(0, 6, 0, 160, 150, 502, 0.32);                   // the village
  addMoths(-100, 4, -55, 40, 40, 503, 0.3);                 // the mine gate
  addMoths(30, 40, -60, 200, 500, 504, 0.5);                // everywhere, higher up
  addMoths(-330, 8, -200, 40, 80, 505, 0.4);                // the lake
  const wingL = new THREE.InstancedMesh(wingG, mothMat, MOTHS.length), wingR = new THREE.InstancedMesh(wingG, mothMat, MOTHS.length);
  wingL.frustumCulled = wingR.frustumCulled = false; W.add(wingL, wingR);
  { const cA = new THREE.Color('#ffe98a').multiplyScalar(2.4), cB = new THREE.Color('#8affe0').multiplyScalar(2.2), cC = new THREE.Color('#ff9ae8').multiplyScalar(2.2);
    MOTHS.forEach((m, i) => { const c = m.hue < 0.55 ? cA : m.hue < 0.8 ? cB : cC; wingL.setColorAt(i, c); wingR.setColorAt(i, c); }); }
  // spores drifting up from the mushroom forest
  const NSP = 5000, spSeed = new Float32Array(NSP * 4);
  { const r = rnd(97); for (let i = 0; i < NSP; i++) { const a = r() * 6.28, d = r() < 0.3 ? r() * 70 : 60 + r() * 330; spSeed.set([CX + Math.cos(a) * d, CZ + 40 + Math.sin(a) * d, r(), r()], i * 4); } }
  const spG = new THREE.BufferGeometry(); spG.setAttribute('position', new THREE.Float32BufferAttribute(new Float32Array(NSP * 3), 3)); spG.setAttribute('seed', new THREE.BufferAttribute(spSeed, 4));
  const spMat = new THREE.ShaderMaterial({ uniforms: { ...U, map: { value: glowTex } }, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
    vertexShader: `attribute vec4 seed; uniform float time; varying float vA; varying vec3 vC;
      void main(){ float u = fract(time * 0.012 * (0.5 + seed.z) + seed.w); vec3 p = vec3(seed.x + sin(time * 0.3 + seed.z * 50.) * 3., 1. + u * 70., seed.y + cos(time * 0.27 + seed.w * 50.) * 3.);
        vA = sin(3.14159 * u) * (0.5 + 0.5 * sin(time * 2. + seed.z * 90.)); vC = mix(vec3(1.0, 0.45, 0.9), vec3(0.4, 1.0, 0.9), step(0.5, seed.w));
        vec4 mv = modelViewMatrix * vec4(p, 1.); gl_PointSize = clamp(60. / -mv.z, 1., 6.); gl_Position = projectionMatrix * mv; }`,
    fragmentShader: `uniform sampler2D map; varying float vA; varying vec3 vC; void main(){ vec4 s = texture2D(map, gl_PointCoord); gl_FragColor = vec4(vC * s.rgb * 1.6, s.a * vA * 0.8); }` });
  const spores = new THREE.Points(spG, spMat); spores.frustumCulled = false; W.add(spores);

  // ======================= the village: mushroom houses, balconies, rope bridges, lanterns =======================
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
  function house(x, z, r, h, ci, seed, rotY) {
    const g = new THREE.Group(); g.position.set(x, groundY(x, z), z); g.rotation.y = rotY; village.add(g); g.updateMatrixWorld(true);
    const rr = rnd(seed);
    const body = new THREE.CylinderGeometry(r * 0.92, r * 1.05, h, 24, 4); body.translate(0, h / 2, 0);
    { const p = body.attributes.position, uv = body.attributes.uv; for (let i = 0; i < p.count; i++) { const a = Math.atan2(p.getZ(i), p.getX(i)); uv.setXY(i, a * r, p.getY(i)); } }
    const bodyO = mesh(body, plasterM, g);
    // door (front = +z), frame, step, round windows with wooden rims, a lamp by the door
    mesh(new THREE.BoxGeometry(1.8, 3.2, 0.3), darkWood, g, 0, 1.6, r * 1.0);
    mesh(new THREE.BoxGeometry(2.3, 0.3, 0.5), woodM, g, 0, 3.3, r * 1.0);
    for (const s of [-1, 1]) mesh(new THREE.BoxGeometry(0.25, 3.3, 0.45), woodM, g, s * 1.02, 1.65, r * 1.0);
    mesh(new THREE.CylinderGeometry(0.09, 0.09, 0.1, 8), std('#c89a40', { metalness: 1, roughness: 0.3 }), g, 0.6, 1.6, r * 1.0 + 0.2).rotation.x = PI / 2;
    mesh(new THREE.BoxGeometry(2.4, 0.25, 1.2), tm('rock', '#8a8088'), g, 0, 0.12, r * 1.05 + 0.4);
    const nW = 2 + Math.floor(rr() * 3);
    for (let k = 0; k < nW; k++) { const a = PI / 2 + (k + 1) * (2 * PI) / (nW + 1), wy = 2.2 + rr() * (h - 4.2);
      const wx = Math.cos(a) * r * 0.98, wz = Math.sin(a) * r * 0.98;
      const wi = mesh(new THREE.CircleGeometry(0.62, 16), winM, g, wx * 1.005, wy, wz * 1.005, false); wi.lookAt(g.localToWorld(v3(wx * 3, wy, wz * 3)));
      const rim = mesh(new THREE.TorusGeometry(0.7, 0.12, 6, 16), woodM, g, wx * 1.01, wy, wz * 1.01, false); rim.lookAt(g.localToWorld(v3(wx * 3, wy, wz * 3)));
      const bar = mesh(new THREE.BoxGeometry(0.08, 1.3, 0.08), woodM, g, wx * 1.015, wy, wz * 1.015, false); bar.lookAt(g.localToWorld(v3(wx * 3, wy, wz * 3))); }
    lantern(g, 1.6, 3.6, r * 1.05 + 0.3, 0.5);
    // the mushroom cap roof
    const capR = r * (1.65 + rr() * 0.3), col = new THREE.Color(capCols[ci % capCols.length]);
    const cp = []; for (let i = 0; i <= 18; i++) { const a = i / 18 * PI / 2; cp.push(new THREE.Vector2(Math.max(0.01, capR * Math.cos(a)), capR * 0.7 * Math.sin(a) ** 0.85 - capR * 0.08)); }
    cp.unshift(new THREE.Vector2(capR * 0.97, -capR * 0.18)); cp.unshift(new THREE.Vector2(r * 0.8, -capR * 0.12));
    const roof = new THREE.Group(); roof.position.y = h; g.add(roof); roof.updateMatrixWorld(true);
    const capM = new THREE.MeshStandardMaterial({ color: col, roughness: 0.5, emissive: col, emissiveIntensity: 0.18 });
    mesh(new THREE.LatheGeometry(cp, 32), capM, roof);
    const spotM = new THREE.MeshBasicMaterial({ color: new THREE.Color('#fff2dc').multiplyScalar(1.25) });
    for (let k = 0; k < 14; k++) { const a = rr() * 6.28, e = 0.25 + rr() * 1.0; const s = mesh(new THREE.SphereGeometry(capR * (0.05 + rr() * 0.05), 8, 5), spotM, roof,
      Math.cos(a) * Math.cos(e) * capR * 0.97, capR * 0.7 * Math.sin(e) ** 0.85 - capR * 0.08, Math.sin(a) * Math.cos(e) * capR * 0.97, false); s.lookAt(roof.localToWorld(v3(Math.cos(a) * 9, 9, Math.sin(a) * 9))); s.scale.z = 0.35; }
    const gl = new THREE.RingGeometry(r * 0.9, capR * 0.96, 40); gl.rotateX(PI / 2);
    mesh(gl, new THREE.MeshBasicMaterial({ color: col.clone().multiplyScalar(0.9), side: THREE.DoubleSide }), roof, 0, -capR * 0.13, 0, false);
    // chimney pipe with smoke
    let smoke = null;
    if (rr() < 0.7) { const cx = capR * 0.35, cz = -capR * 0.2; mesh(new THREE.CylinderGeometry(0.35, 0.4, capR * 0.9, 8), std('#3a3a40', { metalness: 0.6, roughness: 0.5 }), roof, cx, capR * 0.45, cz);
      smoke = { p: g.localToWorld(v3(cx, h + capR * 0.9, cz)), ph: rr() }; }
    // a balcony ring with posts and a rail
    let bal = null;
    if (h > 9) { const by = h * 0.6; const ring = new THREE.RingGeometry(r * 0.95, r + 1.6, 28); ring.rotateX(-PI / 2); mesh(ring, woodM, g, 0, by, 0); mesh(new THREE.CylinderGeometry(r + 1.6, r + 1.6, 0.25, 28, 1, true), darkWood, g, 0, by - 0.12, 0);
      for (let k = 0; k < 14; k++) { const a = k / 14 * 2 * PI; mesh(new THREE.CylinderGeometry(0.08, 0.08, 1.2, 5), darkWood, g, Math.cos(a) * (r + 1.45), by + 0.6, Math.sin(a) * (r + 1.45)); }
      const rail = new THREE.TorusGeometry(r + 1.45, 0.07, 5, 40); rail.rotateX(PI / 2); mesh(rail, darkWood, g, 0, by + 1.2, 0, false);
      bal = by; }
    const H = { g, x, z, r, h, bal, smoke, rotY, capR, body: bodyO, roof };
    HOUSES.push(H); return H;
  }
  // house layout (kept clear of the river, the plaza, the drill's path and the canal)
  const HLIST = [[-30, -30, 4.5, 11, 0, 0.5], [12, -36, 5, 13, 1, -0.3], [-42, -6, 4, 9, 2, 1.2], [30, -14, 4.6, 12, 3, -1.0], [-20, 12, 3.8, 9, 4, 2.4],
    [36, 8, 4.2, 10, 5, -1.6], [-56, -28, 5.4, 14, 1, 0.9], [48, -40, 5, 12, 0, -0.6], [-64, 8, 4, 10, 3, 1.7], [-8, 50, 4.5, 11, 2, 3.0],
    [22, 52, 4, 10, 5, 2.8], [-40, 50, 5, 13, 0, 3.4], [-78, -44, 4.2, 10, 4, 0.8], [58, -12, 3.6, 9, 2, -1.3], [-28, 72, 4, 10, 1, 3.1],
    [8, 74, 5.2, 14, 3, 3.0], [-90, 20, 5, 12, 5, 1.6], [-72, 46, 4, 9, 0, 2.2], [40, 70, 4.4, 11, 4, 2.6], [-50, -58, 4, 10, 2, 0.4],
    [10, -60, 4.6, 12, 4, 0.1], [-110, -10, 4.4, 11, 1, 1.4], [-24, -84, 4, 10, 5, 0.0], [26, -78, 3.8, 9, 3, -0.2]];
  HLIST.forEach(([x, z, r, h, ci, ry], i) => house(x, z, r, h, ci, 600 + i, ry));
  // rope bridges between balconies of neighbouring houses (planks hang in a catenary, two hand ropes)
  const plankG = new THREE.BoxGeometry(1, 0.12, 2.2);
  function ropeBridge(A, B, sag = 1.2) {
    const a = A.g.position.clone(), b = B.g.position.clone(); a.y += A.bal; b.y += B.bal;
    const d = b.clone().sub(a); d.y = 0; const L = d.length(), dir = d.clone().normalize();
    const p0 = a.clone().addScaledVector(dir, A.r + 1.5), p1 = b.clone().addScaledVector(dir, -(B.r + 1.5)), n = Math.max(4, Math.round(p0.distanceTo(p1) / 0.75));
    const g = new THREE.Group(); village.add(g); const yaw = Math.atan2(dir.x, dir.z);
    for (let i = 0; i <= n; i++) { const u = i / n, P = p0.clone().lerp(p1, u); P.y -= sag * 4 * u * (1 - u); const o = mesh(plankG, woodM, g, P.x, P.y, P.z); o.rotation.y = yaw + PI / 2; o.scale.x = 0.62; o.rotation.z = (i % 3 - 1) * 0.04; }
    const side = v3(dir.z, 0, -dir.x);
    for (const s of [-1, 1]) { const q0 = p0.clone().addScaledVector(side, s * 1.1), q1 = p1.clone().addScaledVector(side, s * 1.1);
      rope(g, [q0.x, q0.y + 1.1, q0.z], [q1.x, q1.y + 1.1, q1.z], 0.06, ropeM, sag * 0.8); rope(g, [q0.x, q0.y, q0.z], [q1.x, q1.y, q1.z], 0.05, ropeM, sag); }
    // little lanterns along the rope
    for (let k = 1; k < 4; k++) { const u = k / 4, P = p0.clone().lerp(p1, u); P.y += 1.1 - sag * 0.8 * 4 * u * (1 - u); P.addScaledVector(side, 1.1); lantern(village, P.x, P.y, P.z, 0.4, ['#ffd27a', '#ff8ae0', '#7fe9ff'][k % 3]); }
  }
  const byXZ = (x, z) => HOUSES.find(H => H.x === x && H.z === z);
  for (const [a, b] of [[[-30, -30], [-56, -28]], [[12, -36], [48, -40]], [[-56, -28], [-78, -44]], [[-40, 50], [-8, 50]], [[-8, 50], [8, 74]], [[-8, 50], [22, 52]], [[-90, 20], [-72, 46]], [[10, -60], [12, -36]], [[-110, -10], [-90, 20]], [[-64, 8], [-90, 20]]]) {
    const A = byXZ(...a), B = byXZ(...b); if (A && B && A.bal && B.bal) ropeBridge(A, B, 0.9 + Math.random() * 0 + 0.6); }
  // strings of lanterns across the plaza
  for (let k = 0; k < 6; k++) { const a0 = k / 6 * PI, A = [MARKET.x + Math.cos(a0) * 13, 7.5, MARKET.z + Math.sin(a0) * 13], B = [MARKET.x - Math.cos(a0) * 13, 7.5, MARKET.z - Math.sin(a0) * 13];
    rope(village, A, B, 0.04, ropeM, 1.4);
    for (let j = 1; j < 8; j++) { const u = j / 8; lantern(village, lerp(A[0], B[0], u), 7.5 - 1.4 * 4 * u * (1 - u), lerp(A[2], B[2], u), 0.25, ['#ffd27a', '#ff8ae0', '#7fe9ff', '#b6ff8a'][(j + k) % 4]); } }
  // poles holding the lantern strings
  for (let k = 0; k < 12; k++) { const a = k / 12 * 2 * PI; if (Math.cos(a) > 0.6) continue; mesh(new THREE.CylinderGeometry(0.15, 0.2, 8, 6), darkWood, village, MARKET.x + Math.cos(a) * 13, 4, MARKET.z + Math.sin(a) * 13); }
  // village lights (warm)
  const vLights = [];
  for (const [x, y, z, I] of [[MARKET.x, 9, MARKET.z, 900], [-30, 7, -20, 500], [24, 7, -26, 500], [-24, 7, 40, 500], [20, 7, 40, 500], [-60, 7, 0, 450], [0, 6, -60, 400]]) {
    const L = new THREE.PointLight('#ffb86a', I, 70, 1.6); L.position.set(x, y, z); village.add(L); vLights.push(L); }

  // ---------------- the market: stalls with striped awnings, goods, crates, barrels ----------------
  const stripeTex = (a, b) => { const c = document.createElement('canvas'); c.width = 64; c.height = 8; const g = c.getContext('2d'); for (let i = 0; i < 8; i++) { g.fillStyle = i % 2 ? a : b; g.fillRect(i * 8, 0, 8, 8); } const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t; };
  const awn = [['#c0392b', '#f4e6c8'], ['#2e86c1', '#f4e6c8'], ['#8e44ad', '#f4e6c8'], ['#229954', '#f4e6c8'], ['#d4a017', '#5a2a10'], ['#e84393', '#fff0f8']];
  const STALLS = [];
  const crateM = tm('wood', '#a8743e'), barrelM = tm('wood', '#7a4a28'), ironBand = std('#3a3a40', { metalness: 0.7, roughness: 0.4 });
  const goodsCry = new THREE.MeshBasicMaterial({ color: new THREE.Color('#c98cff').multiplyScalar(1.8) });
  function stall(x, z, yaw, k) {
    const g = new THREE.Group(); g.position.set(x, 0, z); g.rotation.y = yaw; village.add(g);
    for (const [sx, sz] of [[-1.8, -1], [1.8, -1], [-1.8, 1], [1.8, 1]]) mesh(new THREE.CylinderGeometry(0.1, 0.1, sz < 0 ? 3.6 : 3.0, 6), darkWood, g, sx, sz < 0 ? 1.8 : 1.5, sz);
    mesh(new THREE.BoxGeometry(3.9, 1.1, 1.4), crateM, g, 0, 0.55, 0.9);
    const aw = new THREE.PlaneGeometry(4.4, 2.6, 8, 2); aw.rotateX(-PI / 2 + 0.25);
    const awM = new THREE.MeshStandardMaterial({ map: stripeTex(...awn[k % awn.length]), side: THREE.DoubleSide, roughness: 0.8 });
    const awO = mesh(aw, awM, g, 0, 3.3, 0);
    // goods on the counter: glowing crystals / mushrooms / fish
    const r = rnd(700 + k);
    for (let j = 0; j < 7; j++) { const gx = -1.5 + j * 0.5, gz = 0.9 + (r() - 0.5) * 0.6;
      if (k % 3 === 0) { const c = mesh(new THREE.OctahedronGeometry(0.18 + r() * 0.12), goodsCry, g, gx, 1.25, gz, false); c.scale.y = 1.8; }
      else if (k % 3 === 1) { const c = mesh(new THREE.SphereGeometry(0.22, 8, 5, 0, PI * 2, 0, PI / 2), new THREE.MeshBasicMaterial({ color: new THREE.Color(capCols[j % 6]).multiplyScalar(1.4) }), g, gx, 1.15, gz, false); }
      else { const c = new THREE.Mesh(fishG, fishMat); c.scale.setScalar(0.45); c.position.set(gx, 1.18, gz); c.rotation.y = 0.3 * j; g.add(c); } }
    for (let j = 0; j < 3; j++) { const c = mesh(new THREE.BoxGeometry(0.9, 0.9, 0.9), crateM, g, -2.6 + r() * 0.4, 0.45 + (j === 2 ? 0.9 : 0), -0.4 + j * 0.6 * (j < 2 ? 1 : 0)); c.rotation.y = r(); }
    const b = mesh(new THREE.CylinderGeometry(0.5, 0.45, 1.2, 12), barrelM, g, 2.6, 0.6, 0.3); mesh(new THREE.TorusGeometry(0.5, 0.04, 4, 16), ironBand, b, 0, 0.3, 0, false).rotation.x = PI / 2;
    lantern(g, 1.7, 3.5, 1.0, 0.3);
    const S = { g, x, z, yaw, awO, hitT: 1e9, spin: v3(r() * 4 - 2, r() * 4 - 2, r() * 4 - 2), vel: v3(0, 0, 0) }; STALLS.push(S); return S;
  }
  for (let k = 0; k < 9; k++) { const a = k / 9 * 2 * PI + 0.2; stall(MARKET.x + Math.cos(a) * MARKET.r, MARKET.z + Math.sin(a) * MARKET.r, -a - PI / 2, k); }
  // a well with a crank in the plaza centre
  { const g = new THREE.Group(); g.position.set(MARKET.x, 0, MARKET.z); village.add(g);
    const wl = new THREE.CylinderGeometry(1.6, 1.7, 1.2, 20, 1, true); mesh(wl, tm('cobble', '#a89aa8', { side: THREE.DoubleSide }), g, 0, 0.6, 0);
    mesh(new THREE.CircleGeometry(1.5, 20).rotateX(-PI / 2), new THREE.MeshBasicMaterial({ color: new THREE.Color('#1fb8ff').multiplyScalar(0.8) }), g, 0, 0.9, 0, false);
    for (const s of [-1, 1]) mesh(new THREE.BoxGeometry(0.2, 2.6, 0.2), darkWood, g, s * 1.5, 1.9, 0);
    mesh(new THREE.CylinderGeometry(0.12, 0.12, 3.2, 6), darkWood, g, 0, 3.0, 0).rotation.z = PI / 2;
    const roof = new THREE.ConeGeometry(2.4, 1.4, 4); mesh(roof, tm('wood', '#6a3a22'), g, 0, 3.9, 0).rotation.y = PI / 4; }

  // ---------------- footbridges over the river, a waterwheel ----------------
  for (const x of [-46, 8]) { const z = riverZ(x), g = new THREE.Group(); g.position.set(x, 0, z); village.add(g);
    for (let i = -6; i <= 6; i++) { const yy = 0.9 * Math.cos(i / 6 * PI / 2); const o = mesh(new THREE.BoxGeometry(2.6, 0.18, 0.95), woodM, g, 0, yy, i * 1.0); o.rotation.x = -Math.sin(i / 6 * PI / 2) * 0.25; }
    for (const s of [-1, 1]) { for (let i = -6; i <= 6; i += 3) mesh(new THREE.CylinderGeometry(0.07, 0.07, 1.1, 5), darkWood, g, s * 1.25, 0.9 * Math.cos(i / 6 * PI / 2) + 0.55, i);
      const pts = []; for (let i = -6; i <= 6; i++) pts.push(v3(s * 1.25, 0.9 * Math.cos(i / 6 * PI / 2) + 1.1, i)); mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), 20, 0.06, 5), darkWood, g, 0, 0, 0, false); } }
  const wheel = new THREE.Group();
  { const x = -22, z = riverZ(-22) - 4.3; wheel.position.set(x, 2.4, z); village.add(wheel);
    for (const s of [-0.9, 0.9]) { const rim = new THREE.TorusGeometry(3.4, 0.14, 6, 28); mesh(rim, darkWood, wheel, 0, 0, s, false); }
    for (let k = 0; k < 12; k++) { const a = k / 12 * 2 * PI; const sp = mesh(new THREE.BoxGeometry(0.15, 6.6, 0.15), darkWood, wheel, 0, 0, 0, false); sp.rotation.z = a;
      const pd = mesh(new THREE.BoxGeometry(0.9, 0.12, 2.0), woodM, wheel, Math.cos(a) * 3.4, Math.sin(a) * 3.4, 0, false); pd.rotation.z = a; }
    mesh(new THREE.CylinderGeometry(0.3, 0.3, 2.6, 8), darkWood, wheel, 0, 0, 0, false).rotation.x = PI / 2;
    const hut = byXZ(-20, 12); }
  const wheelSplash = v3(-22, -0.8, riverZ(-22) - 4.3);

  // ======================= the Crystal Baron's tower =======================
  const tower = new THREE.Group(); tower.position.set(TOWER.x, 0, TOWER.z); W.add(tower);
  const towerR = y => 6 + 15 * (1 - y / TOWER.top) ** 1.3;
  { const pts = []; for (let i = 0; i <= 30; i++) { const y = i / 30 * TOWER.top; pts.push(new THREE.Vector2(towerR(y) * 0.92, y)); }
    const core = new THREE.LatheGeometry(pts, 40); const coreM = new THREE.MeshStandardMaterial({ color: '#2a1440', roughness: 0.15, metalness: 0.3, emissive: '#5a1aa0', emissiveIntensity: 0.35 }); mesh(core, coreM, tower); }
  const towerList = [], r2 = rnd(131);
  for (let y = 2; y < TOWER.top - 4; y += 2.4) { const rr = towerR(y), n = Math.round(rr * 1.3);
    for (let k = 0; k < n; k++) { const a = k / n * 2 * PI + r2() * 0.3 + y * 0.13;
      if (y < 13 && Math.abs(((a % (2 * PI)) + 2 * PI) % (2 * PI) - PI / 2) < 0.45) continue;            // the door opening (+z)
      if (Math.abs(y - TOWER.balY) < 9) continue;
      { const da = Math.abs(((a - PI * 0.92) % (2 * PI) + 3 * PI) % (2 * PI) - PI); if (y > 33 && y < 69 && da < 0.5) continue; }   // the egg patch (fx.js eggWall)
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
    // the floor: a ring with a wedge (around +z, where the fight happens) that can drop away
    const slabM = tm('slab', '#c8b8d8'), A = WEDGE.a, inW = a => { const d = Math.atan2(Math.sin(a - PI / 2), Math.cos(a - PI / 2)); return Math.abs(d) < A; };
    mesh(new THREE.CylinderGeometry(R0, R0 - 2, 1.4, 48, 1, false, A, 2 * PI - 2 * A), slabM, tower, 0, by - 0.7, 0);
    mesh(new THREE.CylinderGeometry(WEDGE.r0, WEDGE.r0, 1.4, 12, 1, false, -A, 2 * A), slabM, tower, 0, by - 0.7, 0);
    const arc = (R, tube, a0, len, y) => { const o = mesh(new THREE.TorusGeometry(R, tube, 6, 60, len).rotateX(PI / 2), goldM, tower, 0, y, 0, false); o.rotation.y = -a0; return o; };
    arc(R0, 0.4, PI / 2 + A, 2 * PI - 2 * A, by - 0.1); arc(R0 - 0.5, 0.18, PI / 2 + A, 2 * PI - 2 * A, by + 2.2);
    for (let k = 0; k < 36; k++) { const a = k / 36 * 2 * PI; if (inW(a)) continue; mesh(new THREE.CylinderGeometry(0.16, 0.16, 2.2, 6), goldM, tower, Math.cos(a) * (R0 - 0.5), by + 1.1, Math.sin(a) * (R0 - 0.5), false); }
    // the wedge: its own group, pivoting on its inner edge
    const wedge = new THREE.Group(); wedge.position.set(0, by, WEDGE.r0); tower.add(wedge);
    { const sh = new THREE.Shape(); const N = 16; sh.moveTo(WEDGE.r0 * Math.sin(-A), WEDGE.r0 * Math.cos(-A));
      for (let i = 0; i <= N; i++) { const a = -A + 2 * A * i / N; sh.lineTo(R0 * Math.sin(a), R0 * Math.cos(a)); }
      for (let i = N; i >= 0; i--) { const a = -A + 2 * A * i / N; sh.lineTo(WEDGE.r0 * Math.sin(a), WEDGE.r0 * Math.cos(a)); }
      const g = new THREE.ExtrudeGeometry(sh, { depth: 1.4, bevelEnabled: false }); g.rotateX(PI / 2); g.translate(0, 0, -WEDGE.r0);
      const uv = g.attributes.uv, p = g.attributes.position; for (let i = 0; i < p.count; i++) uv.setXY(i, p.getX(i) * 0.25, p.getZ(i) * 0.25);
      mesh(g, slabM, wedge, 0, 0, 0); 
      const ar = (R, tube, y) => { const o = mesh(new THREE.TorusGeometry(R, tube, 6, 20, 2 * A).rotateX(PI / 2), goldM, wedge, 0, y, -WEDGE.r0, false); o.rotation.y = -(PI / 2 - A); };
      ar(R0, 0.4, -0.1); ar(R0 - 0.5, 0.18, 2.2);
      for (let k = 0; k < 36; k++) { const a = k / 36 * 2 * PI; if (!inW(a)) continue; mesh(new THREE.CylinderGeometry(0.16, 0.16, 2.2, 6), goldM, wedge, Math.cos(a) * (R0 - 0.5), 1.1, Math.sin(a) * (R0 - 0.5) - WEDGE.r0, false); } }
    tower.userData.wedge = wedge;
    // brackets under the balcony
    for (let k = 0; k < 12; k++) { const a = k / 12 * 2 * PI; if (inW(a)) continue; const b = mesh(new THREE.BoxGeometry(0.8, 6, 0.8), goldM, tower, Math.cos(a) * (R0 - 4), by - 3.5, Math.sin(a) * (R0 - 4), false); b.rotation.set(0, -a, 0.6); }
    // banners hanging from the balcony
    const banTex = (() => { const c = document.createElement('canvas'); c.width = 64; c.height = 160; const g = c.getContext('2d'); g.fillStyle = '#3a1060'; g.fillRect(0, 0, 64, 160); g.fillStyle = '#e0b040'; g.fillRect(0, 0, 64, 6); g.fillRect(0, 154, 64, 6);
      g.beginPath(); g.moveTo(32, 40); g.lineTo(46, 80); g.lineTo(32, 120); g.lineTo(18, 80); g.closePath(); g.fill(); g.fillStyle = '#c98cff'; g.beginPath(); g.moveTo(32, 52); g.lineTo(40, 80); g.lineTo(32, 108); g.lineTo(24, 80); g.closePath(); g.fill();
      const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t; })();
    const banners = [];
    for (let k = 0; k < 8; k++) { if (k === 3 || k === 4) continue; const a = PI / 2 + (k - 3.5) * 0.4, g = new THREE.PlaneGeometry(3, 10, 2, 10); g.translate(0, -5, 0);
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
  const towerLight = new THREE.PointLight('#b070ff', 1200, 260, 1.5); towerLight.position.set(TOWER.x, 140, TOWER.z + 60); W.add(towerLight);
  const balLight = new THREE.PointLight('#ffd890', 40, 40, 1.6); balLight.position.set(TOWER.x + 9, TOWER.balY + 13, TOWER.z + TOWER.balR + 6); W.add(balLight);
  // a ring of small lamps spiralling up the tower
  { const pts = []; for (let k = 0; k < 160; k++) { const y = 4 + k * 1.4, a = k * 0.55; const rr = towerR(y) + 0.4; pts.push(TOWER.x + Math.cos(a) * rr, y, TOWER.z + Math.sin(a) * rr); }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pts, 3));
    W.add(new THREE.Points(g, new THREE.PointsMaterial({ map: glowTex, color: '#ffd27a', size: 2.4, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending }))); }

  // ======================= the mine gate (in a rock outcrop), the bell, rails, carts, the checkpoint =======================
  const gate = new THREE.Group(); gate.position.set(GATE.x, 0, GATE.z); W.add(gate);
  { const g = new THREE.IcosahedronGeometry(1, 5), p = g.attributes.position;
    for (let i = 0; i < p.count; i++) { const v = v3(p.getX(i), p.getY(i), p.getZ(i)); const n = fbm3(v.x * 1.7 + 9, v.y * 1.7, v.z * 1.7); v.multiplyScalar(0.75 + n * 0.55); if (v.z > 0) v.z *= 0.5; p.setXYZ(i, v.x, v.y, v.z); }
    g.computeVertexNormals(); const uv = g.attributes.uv; for (let i = 0; i < p.count; i++) uv.setXY(i, p.getX(i) * 4 + p.getZ(i) * 4, p.getY(i) * 4);
    const rock = mesh(g, tm('rock', '#7a6a78'), gate, 0, 4, -20.5); rock.scale.set(46, 34, 30); }
  // tunnel mouth: a dark opening with a faint warm glow deep inside
  { const back = new THREE.CircleGeometry(5.7, 24, 0, PI); mesh(back, new THREE.MeshBasicMaterial({ color: '#040205' }), gate, 0, 0, 0.25, false);
    const glow = new THREE.CircleGeometry(2.2, 20, 0, PI); mesh(glow, new THREE.MeshBasicMaterial({ color: '#3a1a08', transparent: true, opacity: 0.8 }), gate, 0, 0, 0.3, false);
    const fl = new THREE.PlaneGeometry(11.4, 3).rotateX(-PI / 2); mesh(fl, tm('dirt', '#5a4a48'), gate, 0, 0.03, 1.2, false); }
  const timberM = tm('wood', '#6a4428');
  for (const s of [-1, 1]) { mesh(new THREE.BoxGeometry(1.4, 12, 1.4), timberM, gate, s * 6.4, 6, 0.6); const br = mesh(new THREE.BoxGeometry(0.7, 5, 0.7), timberM, gate, s * 4.8, 9.6, 0.9); br.rotation.z = s * 0.75; }
  mesh(new THREE.BoxGeometry(16, 1.6, 1.8), timberM, gate, 0, 12.4, 0.6);
  // sign above the gate
  { const c = document.createElement('canvas'); c.width = 512; c.height = 128; const g = c.getContext('2d'); g.fillStyle = '#3a2414'; g.fillRect(0, 0, 512, 128); g.strokeStyle = '#c89a40'; g.lineWidth = 8; g.strokeRect(6, 6, 500, 116);
    g.fillStyle = '#ffd27a'; g.font = 'bold 64px Georgia, serif'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText('BARON MINE No. 1', 256, 68);
    const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; mesh(new THREE.BoxGeometry(9, 2.2, 0.3), new THREE.MeshStandardMaterial({ map: t, roughness: 0.7 }), gate, 0, 10.2, 1.6, false); }
  // the bell in a frame on top of the gate
  const bell = new THREE.Group();
  { const bf = new THREE.Group(); bf.position.set(0, 13.2, 0.6); gate.add(bf);
    for (const s of [-1, 1]) mesh(new THREE.BoxGeometry(0.5, 6, 0.5), timberM, bf, s * 2.2, 3, 0);
    mesh(new THREE.BoxGeometry(5.4, 0.6, 0.7), timberM, bf, 0, 6.1, 0); mesh(new THREE.ConeGeometry(3.4, 1.6, 4).rotateY(PI / 4), tm('wood', '#5a3420'), bf, 0, 7.2, 0);
    bell.position.set(0, 5.8, 0); bf.add(bell);
    const pts = [[0.05, 0], [0.9, -0.1], [1.05, -0.6], [1.05, -1.4], [1.45, -2.3], [1.55, -2.5], [0.05, -2.5]].map(([x, y]) => new THREE.Vector2(x, y));
    mesh(new THREE.LatheGeometry(pts, 24), std('#c89a40', { metalness: 1, roughness: 0.25, side: THREE.DoubleSide }), bell, 0, -0.2, 0);
    mesh(new THREE.SphereGeometry(0.3, 10, 8), std('#3a3a40', { metalness: 0.8 }), bell, 0, -2.4, 0); }
  // rails out of the gate toward the village, with sleepers; mine carts full of crystals
  const railM = std('#5a5a62', { metalness: 0.9, roughness: 0.35 });
  const railPath = new THREE.CatmullRomCurve3([v3(GATE.x, 0.25, GATE.z - 24), v3(GATE.x, 0.25, GATE.z + 6), v3(GATE.x + 12, 0.25, GATE.z + 30), v3(-48, 0.25, -36), v3(-26, 0.25, -40), v3(-6, 0.25, -66), v3(-4, 0.25, -98)]);
  { const n = 180; for (const s of [-0.75, 0.75]) { const pts = []; for (let i = 0; i <= n; i++) { const u = i / n, p = railPath.getPointAt(u), tg = railPath.getTangentAt(u); pts.push(p.clone().add(v3(tg.z * s, 0, -tg.x * s))); }
      mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), n * 2, 0.09, 4), railM, W, 0, 0, 0, false); }
    const L = railPath.getLength(); for (let d = 0; d < L; d += 1.3) { const u = d / L, p = railPath.getPointAt(u), tg = railPath.getTangentAt(u); const o = mesh(new THREE.BoxGeometry(2.4, 0.18, 0.5), darkWood, W, p.x, 0.1, p.z, false); o.rotation.y = Math.atan2(tg.x, tg.z); } }
  const carts = [];
  function cart() { const g = new THREE.Group(); W.add(g);
    const tub = new THREE.CylinderGeometry(1.4, 1.1, 1.4, 4, 1, true); tub.rotateY(PI / 4); tub.scale(1, 1, 1.5); mesh(tub, std('#5a4a40', { metalness: 0.6, roughness: 0.5, side: THREE.DoubleSide }), g, 0, 1.3, 0);
    mesh(new THREE.BoxGeometry(1.6, 0.15, 2.6), std('#3a3a40', { metalness: 0.7 }), g, 0, 0.62, 0);
    for (const [x, z] of [[-0.8, -0.9], [0.8, -0.9], [-0.8, 0.9], [0.8, 0.9]]) mesh(new THREE.CylinderGeometry(0.35, 0.35, 0.18, 12).rotateZ(PI / 2), std('#2a2a30', { metalness: 0.8 }), g, x, 0.45, z, false);
    crystalField(Array.from({ length: 9 }, (_, k) => ({ p: [(k % 3 - 1) * 0.5, 1.7, (Math.floor(k / 3) - 1) * 0.7], n: [(k % 3 - 1) * 0.4, 1, (k % 2 - 0.5) * 0.4], len: 0.8 + (k % 4) * 0.25, w: 0.4, col: (k % 4 ? PAL.purple : PAL.blue).clone(), spin: k })), lowMat, g);
    carts.push(g); return g; }
  for (let k = 0; k < 4; k++) cart();
  // the checkpoint: a table with a ledger, lantern posts, crates of crystals
  { const g = new THREE.Group(); g.position.set(GATE.x + 8, 0, GATE.z + 9); g.rotation.y = -0.4; W.add(g);
    mesh(new THREE.BoxGeometry(3.4, 0.2, 1.6), woodM, g, 0, 1.6, 0); for (const [x, z] of [[-1.5, -0.6], [1.5, -0.6], [-1.5, 0.6], [1.5, 0.6]]) mesh(new THREE.BoxGeometry(0.18, 1.6, 0.18), darkWood, g, x, 0.8, z);
    mesh(new THREE.BoxGeometry(1.0, 0.12, 0.7), std('#d8c8a0'), g, -0.6, 1.76, 0); mesh(new THREE.BoxGeometry(0.6, 0.5, 0.6), crateM, g, 1.0, 1.95, 0);
    for (const [x, z] of [[-3, 2], [3.6, -1], [4.4, 1.5]]) { const c = mesh(new THREE.BoxGeometry(1.3, 1.1, 1.3), crateM, g, x, 0.55, z); crystalField([0, 1, 2].map(k => ({ p: [(k - 1) * 0.35, 1.1, 0], n: [(k - 1) * 0.3, 1, 0.1], len: 0.7, w: 0.35, col: PAL.purple.clone(), spin: k })), lowMat, c); c.position.y = 0.55; } }
  for (const s of [-1, 1]) { const x = GATE.x + s * 10, z = GATE.z + 4; mesh(new THREE.CylinderGeometry(0.2, 0.25, 7, 6), darkWood, W, x, 3.5, z); mesh(new THREE.BoxGeometry(1.6, 0.2, 0.2), darkWood, W, x + 0.6 * s, 6.8, z); lantern(W, x + 1.2 * s, 6.8, z, 0.4); }
  const gateLight = new THREE.PointLight('#ffb070', 700, 50, 1.6); gateLight.position.set(GATE.x, 8, GATE.z + 8); W.add(gateLight);

  // ======================= the rope bridge over the canal (built in fx.js; anchors here) =======================
  for (const x of [CANAL.x0 - 1, CANAL.x1 + 1]) for (const s of [-1, 1]) { mesh(new THREE.CylinderGeometry(0.28, 0.32, 3.2, 8), darkWood, W, x, 1.4, BRIDGE.z + s * (BRIDGE.w / 2 + 0.2)); }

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

  // ======================= the outside world (set 'sky'): blue sky, sun, clouds, hills, mountains, the cave mouth =======================
  const OUT = new THREE.Group(); OUT.position.set(SKY.x, 0, SKY.z); W.add(OUT);
  const outH = (x, z) => { const r = Math.hypot(x, z); let h = (fbm2(x * 0.004 + 3, z * 0.004) - 0.45) * 60 + (noise2(x * 0.03, z * 0.03) - 0.5) * 3;
    h *= THREE.MathUtils.smoothstep(r, 40, 220); h = Math.max(h, -4); h += THREE.MathUtils.smoothstep(r, 800, 1600) * 70; return h; };
  { // sky dome: deep blue at the top, pale at the horizon, warm toward the sun
    const g = new THREE.SphereGeometry(2600, 48, 24);
    const m = new THREE.ShaderMaterial({ side: THREE.BackSide, depthWrite: false, fog: false, uniforms: { sunDir: { value: v3(-0.35, 0.42, -0.84).normalize() } },
      vertexShader: 'varying vec3 vD; void main(){ vD = normalize(position); gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
      fragmentShader: `uniform vec3 sunDir; varying vec3 vD; void main(){ float h = clamp(vD.y, -0.1, 1.);
        vec3 top = vec3(0.05, 0.18, 0.6), mid = vec3(0.16, 0.42, 0.9), hor = vec3(0.62, 0.78, 0.95);
        vec3 c = mix(hor, mid, smoothstep(0.0, 0.25, h)); c = mix(c, top, smoothstep(0.2, 0.8, h));
        float s = max(dot(vD, sunDir), 0.); c += vec3(1.0, 0.8, 0.5) * (pow(s, 8.) * 0.12 + pow(s, 64.) * 0.15);
        gl_FragColor = vec4(c, 1.); }` });
    const dome = new THREE.Mesh(g, m); dome.renderOrder = -10; dome.frustumCulled = false; OUT.add(dome); OUT.userData.dome = dome; }
  // the sun
  const sunP = v3(-0.35, 0.42, -0.84).normalize().multiplyScalar(2300);
  { const discTex = (() => { const c = document.createElement('canvas'); c.width = c.height = 256; const g = c.getContext('2d'); const gr = g.createRadialGradient(128, 128, 0, 128, 128, 128);
      gr.addColorStop(0, 'rgba(255,255,255,1)'); gr.addColorStop(0.42, 'rgba(255,250,225,1)'); gr.addColorStop(0.5, 'rgba(255,220,150,0.55)'); gr.addColorStop(0.7, 'rgba(255,200,120,0.12)'); gr.addColorStop(1, 'rgba(255,200,120,0)');
      g.fillStyle = gr; g.fillRect(0, 0, 256, 256); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t; })();
    const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: discTex, color: new THREE.Color('#fff6e0').multiplyScalar(2.2), transparent: true, depthWrite: false, fog: false, blending: THREE.AdditiveBlending, toneMapped: false }));
    s.position.copy(sunP); s.scale.setScalar(300); OUT.add(s);
    const s2 = new THREE.Sprite(new THREE.SpriteMaterial({ map: glowTex, color: '#ffd890', transparent: true, depthWrite: false, fog: false, blending: THREE.AdditiveBlending, opacity: 0.3 })); s2.position.copy(sunP); s2.scale.setScalar(1100); OUT.add(s2); }
  // rolling hills (grass), a ring of mountains with snow
  { const N = 260, S = 4400; const g = new THREE.PlaneGeometry(S, S, N, N); g.rotateX(-PI / 2); const p = g.attributes.position, col = [];
    for (let i = 0; i < p.count; i++) { const x = p.getX(i), z = p.getZ(i), h = outH(x, z); p.setY(i, h); const n = noise2(x * 0.02, z * 0.02), rock = THREE.MathUtils.smoothstep(h, 30, 90), snow = THREE.MathUtils.smoothstep(h, 150, 210);
      let c = [0.42 + 0.15 * n, 0.62 + 0.12 * n, 0.26]; c = c.map((v, k) => lerp(v, [0.55, 0.5, 0.48][k], rock)); c = c.map(v => lerp(v, 1.6, snow)); col.push(...c); }
    g.setAttribute('color', new THREE.Float32BufferAttribute(col, 3)); g.computeVertexNormals();
    const uv = g.attributes.uv; for (let i = 0; i < p.count; i++) uv.setXY(i, p.getX(i) * 0.5, p.getZ(i) * 0.5);
    mesh(g, tm('grass', '#9ac070', { vertexColors: true }), OUT, 0, 0, 0, false); }
  { const r = rnd(4401); for (let k = 0; k < 26; k++) { const a = k / 26 * 2 * PI + r() * 0.2, d = 1100 + r() * 500, h = 260 + r() * 360;
      const g = new THREE.ConeGeometry(220 + r() * 220, h, 9, 6); const p = g.attributes.position, col = [];
      for (let i = 0; i < p.count; i++) { const y = p.getY(i) + h / 2, n = fbm3(p.getX(i) * 0.01 + k, y * 0.01, p.getZ(i) * 0.01); const s = 1 + (n - 0.5) * 0.5; p.setX(i, p.getX(i) * s); p.setZ(i, p.getZ(i) * s);
        const snow = THREE.MathUtils.smoothstep(y / h, 0.62, 0.72); col.push(lerp(0.42, 1.5, snow), lerp(0.42, 1.55, snow), lerp(0.48, 1.65, snow)); }
      g.setAttribute('color', new THREE.Float32BufferAttribute(col, 3)); g.computeVertexNormals();
      mesh(g, std('#a8a4b0', { vertexColors: true, flatShading: true, roughness: 0.9 }), OUT, Math.cos(a) * d, h / 2 + 10, Math.sin(a) * d, false); } }
  // pine forests on the hills (instanced trunks + cones)
  { const r = rnd(4402), list = []; for (let i = 0; i < 2600 && list.length < 1600; i++) { const a = r() * 2 * PI, d = 110 + r() * 950, x = Math.cos(a) * d, z = Math.sin(a) * d, h = outH(x, z);
      if (h > 80 || noise2(x * 0.008, z * 0.008) < 0.45) continue; list.push([x, h, z, 0.7 + r() * 0.9, r()]); }
    const cone = new THREE.ConeGeometry(3.2, 11, 7), trunk = new THREE.CylinderGeometry(0.4, 0.5, 3, 5);
    const cm = new THREE.InstancedMesh(cone, std('#2f5a32', { flatShading: true, roughness: 0.9 }), list.length), tmh = new THREE.InstancedMesh(trunk, std('#5a3a22'), list.length);
    const M = new THREE.Matrix4(), Q = new THREE.Quaternion(), S = new THREE.Vector3(), P = new THREE.Vector3();
    list.forEach(([x, h, z, s, c], i) => { M.compose(P.set(x, h + 8 * s, z), Q, S.setScalar(s)); cm.setMatrixAt(i, M); cm.setColorAt(i, new THREE.Color().setHSL(0.3 + c * 0.06, 0.45, 0.22 + c * 0.1)); M.compose(P.set(x, h + 1.5 * s, z), Q, S.setScalar(s)); tmh.setMatrixAt(i, M); });
    OUT.add(cm, tmh); cm.castShadow = true; }
  // flowers and grass tufts near the cave mouth
  { const r = rnd(4403), n = 3000; const g = new THREE.ConeGeometry(0.25, 1.2, 3); const m = new THREE.InstancedMesh(g, std('#5a9a40'), n);
    const M = new THREE.Matrix4(), Q = new THREE.Quaternion(), S = new THREE.Vector3(), P = new THREE.Vector3(), E = new THREE.Euler();
    for (let i = 0; i < n; i++) { const a = r() * 2 * PI, d = 30 + r() * 140, x = Math.cos(a) * d, z = Math.sin(a) * d; E.set((r() - 0.5) * 0.4, r() * 6, (r() - 0.5) * 0.4); Q.setFromEuler(E);
      M.compose(P.set(x, outH(x, z) + 0.4, z), Q, S.setScalar(0.6 + r())); m.setMatrixAt(i, M); const f = r(); m.setColorAt(i, new THREE.Color(f < 0.75 ? '#4f8f3a' : f < 0.85 ? '#ffd23f' : f < 0.93 ? '#ff7aa8' : '#ffffff')); }
    OUT.add(m); }
  // the cave mouth: a ragged pit ringed with broken rock and crystals
  { const g = new THREE.CircleGeometry(30, 40).rotateX(-PI / 2); mesh(g, new THREE.MeshBasicMaterial({ color: '#06040a' }), OUT, 0, -0.5, 0, false);
    const r = rnd(4404); for (let k = 0; k < 46; k++) { const a = k / 46 * 2 * PI + r() * 0.1, d = 30 + r() * 10; const o = mesh(new THREE.DodecahedronGeometry(3 + r() * 5, 0), tm('rock', '#8a8078'), OUT, Math.cos(a) * d, r() * 2, Math.sin(a) * d); o.rotation.set(r() * 3, r() * 3, r() * 3); o.scale.y = 0.6 + r() * 0.8; }
    crystalField(Array.from({ length: 60 }, () => { const a = r() * 2 * PI, d = 28 + r() * 8, t = v3(Math.cos(a) * 0.4 + (r() - 0.5) * 0.4, 1, Math.sin(a) * 0.4).normalize(); return { p: [Math.cos(a) * d, 0, Math.sin(a) * d], n: [t.x, t.y, t.z], len: 3 + r() * 6, w: 1.4, col: PAL[r() < 0.6 ? 'purple' : 'cyan'].clone(), spin: r() * 6 }; }), lowMat, OUT); }
  // clouds: big soft sprites drifting slowly
  const clouds = [];
  { const r = rnd(4405); for (let k = 0; k < 90; k++) { const a = r() * 2 * PI, d = 260 + r() * 1500, y = 160 + r() * 380; const grp = new THREE.Group(); grp.position.set(Math.cos(a) * d, y, Math.sin(a) * d); OUT.add(grp);
      for (let j = 0; j < 6; j++) { const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: softTex, color: j < 2 ? '#ffffff' : '#e8eef8', transparent: true, depthWrite: false, opacity: 0.85, fog: false }));
        s.position.set((r() - 0.5) * 120, (r() - 0.5) * 22, (r() - 0.5) * 60); s.scale.set(90 + r() * 90, 45 + r() * 40, 1); grp.add(s); }
      grp.userData = { a, d, w: 0.002 + r() * 0.004 }; clouds.push(grp); } }
  OUT.userData.outH = outH;

  // ======================= per-frame animation =======================
  const M4 = new THREE.Matrix4(), Q = new THREE.Quaternion(), E = new THREE.Euler(), S = new THREE.Vector3(), P = new THREE.Vector3();
  const smokeS = [];
  HOUSES.filter(H => H.smoke).forEach((H, i) => { for (let k = 0; k < 5; k++) { const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: softTex, color: '#a898a8', transparent: true, depthWrite: false, opacity: 0 })); s.userData = { H, k, ph: H.smoke.ph }; W.add(s); smokeS.push(s); } });
  const dripG = new THREE.BufferGeometry(); dripG.setAttribute('position', new THREE.Float32BufferAttribute(new Float32Array(dripSrc.length * 3), 3));
  const drips = new THREE.Points(dripG, new THREE.PointsMaterial({ map: glowTex, color: '#9fe0ff', size: 1.4, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending })); drips.frustumCulled = false; W.add(drips);

  function update(t, info = {}) {
    U.time.value = t;
    // moths
    MOTHS.forEach((m, i) => { const x = m.c[0] + Math.sin(t * m.f[0] + m.ph) * m.a[0], y = m.c[1] + Math.sin(t * m.f[1] * 1.3 + m.ph * 2) * m.a[1], z = m.c[2] + Math.cos(t * m.f[2] + m.ph * 1.7) * m.a[2];
      const vx = Math.cos(t * m.f[0] + m.ph) * m.a[0] * m.f[0], vz = -Math.sin(t * m.f[2] + m.ph * 1.7) * m.a[2] * m.f[2], yaw = Math.atan2(vx, vz);
      const fl = Math.sin(t * m.flap + m.ph * 10) * 0.9;
      for (const [wm, s] of [[wingL, 1], [wingR, -1]]) { E.set(0, yaw + (s > 0 ? -PI / 2 : PI / 2), s * fl, 'YXZ'); Q.setFromEuler(E); M4.compose(P.set(x, y, z), Q, S.set(m.s, m.s, m.s * (s > 0 ? 1 : -1))); wm.setMatrixAt(i, M4); } });
    wingL.instanceMatrix.needsUpdate = wingR.instanceMatrix.needsUpdate = true;
    // fish
    FISH.forEach((f, i) => { let x, z, yaw;
      if (f.kind === 'lake') { const a = f.ph + t * f.w; x = f.c[0] + Math.cos(a) * f.rad; z = f.c[1] + Math.sin(a) * f.rad; yaw = Math.atan2(-Math.sin(a) * f.w, Math.cos(a) * f.w); }
      else { let xx = f.x0 + f.v * t; const span = RX1 - RX0 - 6; xx = RX0 + 3 + (((xx - RX0 - 3) % span) + span) % span; x = xx; z = riverZ(x) + f.off + Math.sin(t * 2 + f.ph) * 0.4; yaw = f.v > 0 ? PI / 2 : -PI / 2; }
      yaw += Math.sin(t * 8 + f.ph) * 0.15;
      E.set(0, yaw, 0); Q.setFromEuler(E); M4.compose(P.set(x, f.y + Math.sin(t * 1.3 + f.ph) * 0.15, z), Q, S.setScalar(f.s)); fishM.setMatrixAt(i, M4); });
    fishM.instanceMatrix.needsUpdate = true;
    let nj = 0;
    for (const j of jumps) { const dt = t - j.t0; if (dt < 0 || dt > 1.1 || nj >= 220) continue; const u = dt / 1.1;
      const x = j.x + Math.sin(j.dir) * u * 3, z = j.z + Math.cos(j.dir) * u * 3, y = -1 + j.h * 4 * u * (1 - u);
      E.set((u - 0.5) * 2.2, j.dir, 0, 'YXZ'); Q.setFromEuler(E); M4.compose(P.set(x, y, z), Q, S.setScalar(j.s)); jumpM.setMatrixAt(nj++, M4); }
    jumpM.count = nj; jumpM.instanceMatrix.needsUpdate = true;
    // mushrooms breathe and sway
    for (const g of shrooms) { const d = g.userData; d.cap.rotation.set(Math.sin(t * 0.5 + d.ph) * d.sway, 0, Math.cos(t * 0.4 + d.ph) * d.sway); d.cap.scale.setScalar(1 + Math.sin(t * 0.9 + d.ph) * 0.012); }
    // lanterns sway
    for (const l of swayLamps) l.piv.rotation.set(Math.sin(t * 1.1 + l.ph) * 0.12 + (info.shake || 0) * Math.sin(t * 23 + l.ph) * 0.3, 0, Math.cos(t * 0.9 + l.ph) * 0.1);
    // steam over lava
    for (const s of steamM) { const d = s.userData, u = (t * d.sp + d.ph) % 1; s.position.set(d.x + d.dr * u, d.y0 + 1 + u * 40, d.z + Math.sin(t * 0.3 + d.ph * 9) * 3); s.scale.setScalar(d.s * (0.5 + u * 1.6)); s.material.opacity = Math.sin(PI * u) * 0.22 * (info.steamAmt ?? 1); }
    // waterfall mist
    for (const m of mists) { const d = m.userData, u = (t * 0.25 + d.ph) % 1, a = d.k * 2.4; m.position.set(d.base.x + d.side.x * Math.sin(a) * d.wid * 0.5 + Math.cos(a) * 4 * u, d.base.y + u * 18, d.base.z + d.side.z * Math.sin(a) * d.wid * 0.5 + Math.sin(a) * 4 * u);
      m.scale.setScalar(10 + u * 22); m.material.opacity = Math.sin(PI * u) * 0.28; }
    // chimney smoke
    for (const s of smokeS) { const d = s.userData, u = (t * 0.18 + d.k / 5 + d.ph) % 1; s.position.set(d.H.smoke.p.x + Math.sin(t * 0.4 + d.k) * u * 2, d.H.smoke.p.y + u * 10, d.H.smoke.p.z + u * 2.5); s.scale.setScalar(1.2 + u * 4); s.material.opacity = Math.sin(PI * u) * 0.35; }
    // waterwheel turns
    wheel.rotation.z = -t * 0.9;
    for (const c of clouds) { const d = c.userData, a = d.a + t * d.w; c.position.x = Math.cos(a) * d.d; c.position.z = Math.sin(a) * d.d; }
    // drips from stalactites
    { const p = dripG.attributes.position; dripSrc.forEach(([x, y, z, ph], i) => { const u = ((t + ph) % 6) / 6, fall = Math.max(0, u - 0.6) / 0.4; p.setXYZ(i, x, y - 0.5 - fall * fall * (y + 2), z); }); p.needsUpdate = true; }
    // mine carts ride the rails (from the gate toward the tower, looping)
    carts.forEach((c, k) => { const u = ((t * 0.012 + k / carts.length) % 1), p = railPath.getPointAt(u), tg = railPath.getTangentAt(u); c.position.set(p.x, 0.05, p.z); c.rotation.y = Math.atan2(tg.x, tg.z); });
    // banners ripple
    for (const b of tower.userData.banners) { const p = b.geometry.attributes.position, base = b.userData.base; for (let i = 0; i < p.count; i++) { const y = base[i * 3 + 1]; p.setZ(i, Math.sin(-y * 0.5 + t * 1.6) * (-y) * 0.04); } p.needsUpdate = true; }
    // the bell swings when it rings
    const bk = info.bellK ?? 0; bell.rotation.x = Math.sin(t * 5.5) * 0.45 * bk;
    // lava heat/flicker on its lights
    for (const L of lavaLights) L.intensity = L.userData.I * (0.85 + 0.15 * Math.sin(t * 3.1 + L.position.z)) * (info.lavaK ?? 1);
    for (const L of tunLights) L.intensity = 60 * (0.9 + 0.1 * Math.sin(t * 13 + L.position.z));
  }

  return { group: W, OUT, outH, update, U, lavaU, waterU, ceilMat, glintMat, towerMat, lowMat, crystalMat, crystalField, crystalG, PAL, HOUSES, STALLS, tower, towerR, doorM, doorShards, doorZ, gate, bell, village,
    shell, tun, egglet, addJump, wheelSplash, fishMat, fishG, lantern, rope, mushroom, vLights, towerLight, balLight, gateLight, tunLights, lavaLights, crack, woodM, darkWood, ropeM, timberM, goldM };
}
