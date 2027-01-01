// "The Obby That Never Ends": the sky (sunset dome with stars, storm mode), the cloud sea and drifting cloud puffs,
// the black void, floating islands with lava waterfalls, balloons, floating obby junk, coins, signs, the course itself
// (start pad, laser bridge, lava basin + glass stairs, storm path + hammers, the tower with its rainbow spiral and the
// master flag), checkpoint flags, the bedroom set and the cage set. Everything animates from t only.
import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { rnd, noise2, fbm2, lerp, clamp01, ramp, ease, v3, START, BR1, LASERS, CP1, LAVA, GLASS, CP2, PATH3, HAMMERS, CP3, TOWER, STEP0, ROOM, CAGE, spiralAt } from './util.js';

const PI = Math.PI;
const lin = h => new THREE.Color(h);                 // THREE.Color(hex) is already converted to linear
const GL_HEAD = `
  vec3 hash3(vec3 p){ p = fract(p * vec3(.1031, .1030, .0973)); p += dot(p, p.yxz + 33.33); return fract((p.xxy + p.yxx) * p.zyx); }
  float h21(vec2 p){ return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
  float vn(vec2 p){ vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f);
    return mix(mix(h21(i), h21(i + vec2(1, 0)), f.x), mix(h21(i + vec2(0, 1)), h21(i + vec2(1, 1)), f.x), f.y); }
  float fbm(vec2 p){ float a = .5, s = 0.; for (int i = 0; i < 5; i++){ s += a * vn(p); p = p * 2.03 + 17.1; a *= .5; } return s; }`;
const OUT_TAIL = `
#include <tonemapping_fragment>
#include <colorspace_fragment>
`;

export function buildWorld({ scene, tm, std, TEX, glowTex, softTex }) {
  const W = new THREE.Group(); scene.add(W);
  const U = { time: { value: 0 }, storm: { value: 0 }, fogCol: { value: new THREE.Color('#e8b8d0') }, fogNear: { value: 300 }, fogFar: { value: 3000 } };
  const anim = [];                                   // per-frame updaters f(t, info)
  const mesh = (g, m, parent = W, x = 0, y = 0, z = 0, cast = true) => { const o = new THREE.Mesh(g, m); o.position.set(x, y, z); o.castShadow = cast; o.receiveShadow = true; parent.add(o); return o; };
  const R = rnd(7);

  // ---------- canvas textures ----------
  const canvasTex = (w, h, draw, srgb = true) => { const c = document.createElement('canvas'); c.width = w; c.height = h; draw(c.getContext('2d'), w, h); const t = new THREE.CanvasTexture(c); if (srgb) t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t; };
  // Roblox studs: a tileable grey stud pattern multiplied with each part's colour
  const studTex = canvasTex(128, 128, (g, w) => { g.fillStyle = '#d8d8d8'; g.fillRect(0, 0, w, w);
    for (const [x, y] of [[32, 32], [96, 32], [32, 96], [96, 96]]) { const gr = g.createRadialGradient(x - 6, y - 6, 2, x, y, 20); gr.addColorStop(0, '#ffffff'); gr.addColorStop(0.7, '#e4e4e4'); gr.addColorStop(1, '#b0b0b0');
      g.fillStyle = gr; g.beginPath(); g.arc(x, y, 18, 0, 2 * PI); g.fill(); g.strokeStyle = 'rgba(0,0,0,0.25)'; g.lineWidth = 2; g.stroke(); }
    g.strokeStyle = 'rgba(0,0,0,0.12)'; g.lineWidth = 2; g.strokeRect(1, 1, w - 2, w - 2); });
  studTex.wrapS = studTex.wrapT = THREE.RepeatWrapping;
  const studM = (color, o = {}) => { const m = new THREE.MeshStandardMaterial({ color, map: studTex, roughness: 0.45, metalness: 0, ...o }); m.onBeforeCompile = sh => {
      sh.vertexShader = sh.vertexShader.replace('#include <uv_vertex>', '#include <uv_vertex>\n vec3 wp0 = (modelMatrix * vec4(position, 1.)).xyz; vec3 wn0 = normalize(mat3(modelMatrix) * normal);\n vec2 tp = abs(wn0.y) > .6 ? wp0.xz : (abs(wn0.x) > .6 ? wp0.zy : wp0.xy);\n vMapUv = tp * 0.5;'); };
    m.customProgramCacheKey = () => 'stud'; return m; };
  const neon = (color, k = 2.5) => new THREE.MeshStandardMaterial({ color, emissive: color, emissiveIntensity: k, roughness: 0.4 });
  const basic = (color, o = {}) => new THREE.MeshBasicMaterial({ color, ...o });
  const addGlow = (parent, x, y, z, s, color, op = 0.6) => { const sp = new THREE.Sprite(new THREE.SpriteMaterial({ map: glowTex, color, transparent: true, opacity: op, depthWrite: false, blending: THREE.AdditiveBlending }));
    sp.position.set(x, y, z); sp.scale.setScalar(s); parent.add(sp); return sp; };
  const RAINBOW = ['#ff3b3b', '#ff8c2a', '#ffd52a', '#4ee04e', '#2ac8ff', '#4a6cff', '#b04aff', '#ff4ad2'];

  // ======================= sky dome (follows the camera) =======================
  const skyU = { ...U, sunDir: { value: v3(-0.35, 0.08, 0.93).normalize() } };
  const skyM = new THREE.ShaderMaterial({ uniforms: skyU, side: THREE.BackSide, depthWrite: false, fog: false,
    vertexShader: 'varying vec3 vD; void main(){ vD = normalize(position); gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
    fragmentShader: `uniform float time, storm; uniform vec3 sunDir; varying vec3 vD; ${GL_HEAD}
      void main(){ vec3 d = normalize(vD); float y = d.y;
        vec3 hor = vec3(1.0, 0.42, 0.42), mid = vec3(0.45, 0.22, 0.62), top = vec3(0.025, 0.02, 0.12), low = vec3(0.9, 0.55, 0.62);
        vec3 c = y > 0. ? mix(mix(hor, mid, smoothstep(0.0, 0.25, y)), top, smoothstep(0.2, 0.75, y)) : mix(hor, low, smoothstep(0., -0.3, y));
        float s = max(dot(d, sunDir), 0.); c += vec3(1.0, 0.55, 0.25) * (pow(s, 6.) * 0.6 + pow(s, 80.) * 2.5) + vec3(1., .9, .7) * smoothstep(.9985, .9995, s) * 6.;
        // stars (twinkling) high up
        vec3 g = floor(d * 260.); vec3 r = hash3(g); float st = step(0.985, r.x) * smoothstep(0.08, 0.4, y);
        vec3 f = fract(d * 260.) - .5; st *= smoothstep(.25, 0., length(f)) * (0.6 + 0.4 * sin(time * (2. + r.y * 4.) + r.z * 30.));
        c += vec3(1., .95, .85) * st * 3.;
        float neb = fbm(d.xz / (d.y + 1.2) * 3. + time * .01); c += vec3(0.25, 0.05, 0.4) * neb * smoothstep(0.15, 0.7, y) * 0.35;
        vec3 sc = mix(vec3(0.05, 0.05, 0.08), vec3(0.12, 0.1, 0.18), smoothstep(-0.2, 0.5, y));
        c = mix(c, sc, storm);
        gl_FragColor = vec4(c, 1.); ${OUT_TAIL} }` });
  const dome = new THREE.Mesh(new THREE.SphereGeometry(5000, 48, 32), skyM); dome.renderOrder = -10; dome.frustumCulled = false; scene.add(dome);

  // rainbow arc in the distance
  { const g = new THREE.TorusGeometry(1400, 90, 8, 96, PI); const m = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, fog: false, uniforms: { storm: U.storm },
      vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.); }',
      fragmentShader: `uniform float storm; varying vec2 vUv; vec3 hsv(float h){ return clamp(abs(mod(h * 6. + vec3(0, 4, 2), 6.) - 3.) - 1., 0., 1.); }
        void main(){ float v = vUv.y; float a = smoothstep(0.0, 0.25, v) * smoothstep(0.5, 0.25, v); gl_FragColor = vec4(hsv(v * 1.6) * 0.18 * a * (1. - storm), 1.); }` });
    const rb = new THREE.Mesh(g, m); rb.position.set(-900, -150, 2600); rb.rotation.y = 0.35; W.add(rb); }

  // ======================= cloud sea =======================
  const cloudU = { ...U };
  const cloudM = new THREE.ShaderMaterial({ uniforms: cloudU, fog: false, transparent: false,
    vertexShader: 'varying vec3 vW; void main(){ vec4 w = modelMatrix * vec4(position, 1.); vW = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }',
    fragmentShader: `uniform float time, storm, fogNear, fogFar; uniform vec3 fogCol; varying vec3 vW; ${GL_HEAD}
      void main(){ vec2 p = vW.xz * 0.004 + vec2(time * 0.006, time * 0.002); float n = fbm(p) * 0.65 + fbm(p * 3.1 - time * 0.01) * 0.35;
        vec3 shade = mix(vec3(0.55, 0.32, 0.5), vec3(1.0, 0.78, 0.8), smoothstep(0.35, 0.75, n)); shade += vec3(0.4, 0.2, 0.1) * smoothstep(0.7, 0.95, n);
        shade = mix(shade, vec3(0.06, 0.06, 0.09), storm);
        float d = length(vW - cameraPosition); shade = mix(shade, fogCol, smoothstep(fogNear * 1.5, fogFar * 1.6, d));
        gl_FragColor = vec4(shade, 1.); ${OUT_TAIL} }` });
  const sea = new THREE.Mesh(new THREE.PlaneGeometry(12000, 12000, 1, 1).rotateX(-PI / 2), cloudM); sea.frustumCulled = false; W.add(sea);

  // drifting cloud puffs (instanced spheres in clumps)
  const puffG = new THREE.IcosahedronGeometry(1, 2);
  const puffM = new THREE.MeshStandardMaterial({ color: '#fff4f6', roughness: 1, emissive: '#ffb0c8', emissiveIntensity: 0.12 });
  const PUFFS = [];
  for (let c = 0; c < 170; c++) { const a = R() * 2 * PI, d = 90 + Math.pow(R(), 0.7) * 900, cx = Math.cos(a) * d, cz = 180 + Math.sin(a) * d;
    if (Math.abs(cx) < 30 && cz > -20 && cz < 380) continue;
    const cy = R() < 0.75 ? 2 + R() * 18 : 60 + R() * 220, s = 6 + R() * 16, n = 5 + Math.floor(R() * 6);
    for (let k = 0; k < n; k++) PUFFS.push({ x: cx + (R() - 0.5) * s * 2.4, y: cy + R() * s * 0.5, z: cz + (R() - 0.5) * s * 1.6, s: s * (0.5 + R() * 0.6), ph: R() * 6, dr: 0.6 + R() * 1.2 }); }
  const puffs = new THREE.InstancedMesh(puffG, puffM, PUFFS.length); puffs.castShadow = false; puffs.receiveShadow = true; W.add(puffs);
  const dummy = new THREE.Object3D();
  anim.push((t) => { PUFFS.forEach((p, i) => { dummy.position.set(p.x + ((t * p.dr + p.ph * 50) % 200) - 100, p.y + Math.sin(t * 0.3 + p.ph) * 0.8, p.z); dummy.scale.set(p.s * 1.25, p.s * 0.72, p.s); dummy.rotation.set(0, p.ph, 0); dummy.updateMatrix(); puffs.setMatrixAt(i, dummy.matrix); }); puffs.instanceMatrix.needsUpdate = true; });

  // ======================= the black void under the laser bridge =======================
  { const m = new THREE.ShaderMaterial({ uniforms: U, transparent: true, depthWrite: false, fog: false,
      vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.); }',
      fragmentShader: `uniform float time; varying vec2 vUv; ${GL_HEAD}
        void main(){ vec2 p = vUv - .5; float r = length(p) * 2., a = atan(p.y, p.x);
          float sw = fbm(vec2(a * 2. + r * 6. - time * 0.6, r * 3. - time * 0.2));
          vec3 c = mix(vec3(0.0), vec3(0.22, 0.03, 0.3), smoothstep(0.25, 0.9, r) * sw * 1.4);
          c += vec3(0.6, 0.1, 0.5) * smoothstep(0.75, 0.95, r) * smoothstep(1.0, 0.92, r) * 0.7;
          float al = smoothstep(1.0, 0.85, r);
          gl_FragColor = vec4(c, al); ${OUT_TAIL} }` });
    const v = new THREE.Mesh(new THREE.CircleGeometry(150, 64).rotateX(-PI / 2), m); v.position.set(0, 3, 45); v.renderOrder = 1; W.add(v); }

  // ======================= floating islands with lava waterfalls =======================
  const rockM = tm('rock', '#7a6070');
  const grassM = tm('grass', '#5ec85a');
  const lavaFallU = { ...U };
  const lavaFallM = new THREE.ShaderMaterial({ uniforms: lavaFallU, transparent: true, depthWrite: false, side: THREE.DoubleSide, fog: false,
    vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.); }',
    fragmentShader: `uniform float time; varying vec2 vUv; ${GL_HEAD}
      void main(){ float n = fbm(vec2(vUv.x * 6., vUv.y * 3. + time * 1.4)); float e = smoothstep(0., .25, vUv.x) * smoothstep(1., .75, vUv.x);
        vec3 c = mix(vec3(1.6, 0.25, 0.02), vec3(3.0, 1.5, 0.3), smoothstep(0.45, 0.8, n));
        gl_FragColor = vec4(c, e * smoothstep(0., .15, vUv.y) * (0.75 + 0.25 * n)); ${OUT_TAIL} }` });
  const lavaFall = (parent, x, y, z, w, h, ry = 0) => { const g = new THREE.PlaneGeometry(w, h, 1, 8); g.translate(0, -h / 2, 0); const p = g.attributes.position;
    for (let i = 0; i < p.count; i++) { const yy = -p.getY(i) / h; p.setZ(i, yy * yy * h * 0.18); }
    const o = new THREE.Mesh(g, lavaFallM); o.position.set(x, y, z); o.rotation.y = ry; parent.add(o); addGlow(parent, x, y - h * 0.9, z, w * 4, '#ff7020', 0.35); return o; };
  const islands = [];
  const island = (x, y, z, r, opt = {}) => { const g = new THREE.Group(); g.position.set(x, y, z); W.add(g);
    const pts = []; for (let k = 0; k <= 10; k++) { const u = k / 10; pts.push(new THREE.Vector2(r * (1 - Math.pow(u, 1.6)) * (0.9 + 0.1 * Math.sin(k * 3)), -u * r * 1.4)); }
    const bot = new THREE.LatheGeometry(pts, 14); { const p = bot.attributes.position; for (let i = 0; i < p.count; i++) { const n = noise2(p.getX(i) * 0.2 + x, p.getZ(i) * 0.2 + p.getY(i) * 0.1); p.setX(i, p.getX(i) * (0.85 + n * 0.3)); p.setZ(i, p.getZ(i) * (0.85 + n * 0.3)); } bot.computeVertexNormals(); }
    mesh(bot, rockM, g); const top = mesh(new THREE.CylinderGeometry(r, r * 0.98, 1.2, 18), grassM, g, 0, 0.3, 0);
    const rr = rnd(Math.floor(x * 7 + z));
    for (let k = 0; k < Math.floor(r / 3); k++) { const a = rr() * 2 * PI, d = rr() * r * 0.75, tx = Math.cos(a) * d, tz = Math.sin(a) * d, h = 3 + rr() * 5;
      mesh(new THREE.CylinderGeometry(0.35, 0.5, h, 6), std('#6a4428'), g, tx, h / 2 + 0.9, tz);
      const cone = mesh(new THREE.IcosahedronGeometry(2 + rr() * 1.6, 0), std(rr() < 0.5 ? '#3eb54a' : '#7ad048', { flatShading: true }), g, tx, h + 1.8, tz); cone.scale.y = 1.2; }
    if (opt.lava) for (const a of opt.lava) lavaFall(g, Math.cos(a) * r * 0.95, 0.5, Math.sin(a) * r * 0.95, Math.max(3, r * 0.28), r * 4 + 60, -a + PI / 2);
    if (opt.house) { const hc = RAINBOW[Math.floor(rr() * 8)]; mesh(new THREE.BoxGeometry(5, 4, 5), studM(hc), g, 0, 2.9, 0); const roof = mesh(new THREE.ConeGeometry(4.4, 3, 4), studM('#f4f0e8'), g, 0, 6.4, 0); roof.rotation.y = PI / 4; }
    islands.push({ g, y, ph: rr() * 6 }); return g; };
  island(-70, 40, 40, 16, { lava: [0.2, 2.6] }); island(85, 75, 10, 12, { lava: [PI], house: true }); island(-120, 120, 180, 22, { lava: [-0.3, 0.6] });
  island(110, 55, 150, 14, { lava: [PI + 0.3] }); island(-60, 160, 330, 18, { lava: [0.1], house: true }); island(95, 190, 300, 15, { lava: [PI - 0.2] });
  island(-200, 90, -60, 26, { lava: [0.5, 1.4] }); island(230, 140, 60, 24, { lava: [3.0, 3.8], house: true }); island(40, 30, -90, 13, { lava: [4.4] });
  island(-150, 230, 480, 30, { lava: [0.3, 1.0] }); island(180, 260, 470, 26, { house: true }); island(-30, 45, 205, 9, {}); island(60, 120, 250, 10, { lava: [2.2] });
  anim.push(t => islands.forEach(s => { s.g.position.y = s.y + Math.sin(t * 0.25 + s.ph) * 1.2; }));

  // hot-air balloons drifting up
  const balloons = [];
  for (let k = 0; k < 9; k++) { const g = new THREE.Group(); const c = RAINBOW[k % 8];
    mesh(new THREE.SphereGeometry(6, 16, 12), studM(c), g, 0, 9, 0).scale.set(1, 1.15, 1);
    for (let s = 0; s < 4; s++) { const st = mesh(new THREE.CylinderGeometry(0.06, 0.06, 5, 4), std('#3a2a1a'), g, Math.cos(s * PI / 2) * 1.6, 3, Math.sin(s * PI / 2) * 1.6); st.rotation.z = 0.1; }
    mesh(new THREE.BoxGeometry(2.6, 1.8, 2.6), tm('wood', '#a07040'), g, 0, 0, 0);
    const a = R() * 2 * PI, d = 140 + R() * 400; balloons.push({ g, x: Math.cos(a) * d, z: 150 + Math.sin(a) * d, y0: 20 + R() * 250, sp: 0.6 + R() * 0.8, ph: R() * 6 }); W.add(g); }
  anim.push(t => balloons.forEach(b => { b.g.position.set(b.x + Math.sin(t * 0.1 + b.ph) * 8, b.y0 + t * b.sp * 0.6, b.z); b.g.rotation.y = t * 0.05 + b.ph; }));

  // floating obby junk: spinning neon blocks, kill bricks, trusses
  const JUNK = []; const junkG = new THREE.BoxGeometry(1, 1, 1);
  const junk = new THREE.InstancedMesh(junkG, studM('#ffffff', { emissive: '#ffffff', emissiveIntensity: 0.0 }), 260); W.add(junk); junk.castShadow = false;
  for (let k = 0; k < 260; k++) { const a = R() * 2 * PI, d = 60 + Math.pow(R(), 0.6) * 600;
    const x = Math.cos(a) * d, z = 170 + Math.sin(a) * d; if (Math.abs(x) < 22 && z > -15 && z < 360) continue;
    JUNK.push({ i: k, x, y: 30 + R() * 360, z, sx: 2 + R() * 8, sy: 0.8 + R() * 2, sz: 2 + R() * 8, w: (R() - 0.5) * 0.6, ph: R() * 6 }); junk.setColorAt(k, new THREE.Color(RAINBOW[k % 8])); }
  junk.count = 260;
  anim.push(t => { for (let k = 0; k < 260; k++) { const j = JUNK.find(o => o.i === k); if (!j) { dummy.scale.setScalar(0); dummy.updateMatrix(); junk.setMatrixAt(k, dummy.matrix); continue; }
      dummy.position.set(j.x, j.y + Math.sin(t * 0.5 + j.ph) * 2, j.z); dummy.rotation.set(0, j.ph + t * j.w, Math.sin(t * 0.3 + j.ph) * 0.15); dummy.scale.set(j.sx, j.sy, j.sz); dummy.updateMatrix(); junk.setMatrixAt(k, dummy.matrix); }
    junk.instanceMatrix.needsUpdate = true; });

  // ======================= coins (spinning) =======================
  const COINS = [];
  const coinAt = (x, y, z) => COINS.push([x, y, z]);
  for (let z = BR1.z0 + 3; z < BR1.z1; z += 4) coinAt(0, BR1.y + 3.2 + Math.sin(z) * 0.5, z);
  GLASS.forEach(g => coinAt(g.x, g.y + 3.2, g.z));
  for (let z = PATH3.z0 + 3; z < PATH3.z1; z += 5) coinAt(0, PATH3.y + 3.2, z);
  for (let y = STEP0 + 2; y < TOWER.top; y += 2.6) { const [x, yy, z] = spiralAt(y); coinAt(x, yy + 3, z); }
  const coinG = new THREE.CylinderGeometry(0.9, 0.9, 0.18, 20).rotateX(PI / 2);
  const coinM = new THREE.MeshStandardMaterial({ color: '#ffcc33', metalness: 1, roughness: 0.25, emissive: '#ffaa00', emissiveIntensity: 0.55 });
  const coins = new THREE.InstancedMesh(coinG, coinM, COINS.length); coins.castShadow = true; W.add(coins);
  const coinTaken = new Float32Array(COINS.length).fill(1e9);                  // time a coin is collected (set by fx)
  anim.push(t => { COINS.forEach((c, i) => { const k = ramp(t, coinTaken[i], coinTaken[i] + 0.35); dummy.position.set(c[0], c[1] + Math.sin(t * 2 + i) * 0.25 + k * 2, c[2]); dummy.rotation.set(0, t * 2.6 + i * 0.7, 0); const dc = dummy.position.distanceTo(camP); dummy.scale.setScalar((1 - k) * Math.min(1, Math.max(0, (dc - 8) / 5))); dummy.updateMatrix(); coins.setMatrixAt(i, dummy.matrix); }); coins.instanceMatrix.needsUpdate = true; });

  // ======================= the course =======================
  const COURSE = new THREE.Group(); W.add(COURSE);
  const fallers = [];                                                       // parts that fall when the obby collapses: { o, y0, t0 }
  const part = (g, m, x, y, z, parent = COURSE) => { const o = mesh(g, m, parent, x, y, z); return o; };

  // --- start pad (glowing green spawn) ---
  { const g = new THREE.Group(); g.position.set(START.x, START.y, START.z); COURSE.add(g);
    mesh(new THREE.CylinderGeometry(START.r, START.r * 0.92, 2, 40), studM('#3fe06a'), g, 0, -1, 0);
    const ring = mesh(new THREE.TorusGeometry(START.r, 0.22, 8, 64), neon('#7dff9a', 3), g, 0, 0.05, 0); ring.rotation.x = PI / 2;
    const ring2 = mesh(new THREE.TorusGeometry(START.r * 0.6, 0.12, 8, 48), neon('#7dff9a', 2), g, 0, 0.05, 0); ring2.rotation.x = PI / 2;
    const bottomG = new THREE.ConeGeometry(START.r * 0.92, 8, 24, 1, true); bottomG.rotateX(PI); mesh(bottomG, rockM, g, 0, -6, 0);
    const spawn = mesh(new THREE.BoxGeometry(5, 0.3, 5), neon('#c8ffd0', 1.2), g, 0, 0.1, 3); spawn.userData.spawn = true;
    fallers.push({ o: g, t0: 0.4 }); }

  // --- checkpoint flags ---
  const flagTex = canvasTex(256, 128, (g, w, h) => { const s = 32; for (let y = 0; y < h / s; y++) for (let x = 0; x < w / s; x++) { g.fillStyle = (x + y) % 2 ? '#1a1a1a' : '#f4f4f4'; g.fillRect(x * s, y * s, s, s); }
    g.fillStyle = 'rgba(60,255,120,0.55)'; g.fillRect(0, 0, w, h); });
  const FLAGS = [];
  const flag = (x, y, z, size = 1, opt = {}) => { const g = new THREE.Group(); g.position.set(x, y, z); (opt.parent || COURSE).add(g);
    const H = 9 * size; mesh(new THREE.CylinderGeometry(0.16 * size, 0.2 * size, H, 10), new THREE.MeshStandardMaterial({ color: '#d8d8e0', metalness: 1, roughness: 0.25 }), g, 0, H / 2, 0);
    mesh(new THREE.SphereGeometry(0.4 * size, 14, 10), new THREE.MeshStandardMaterial({ color: '#ffd040', metalness: 1, roughness: 0.2, emissive: '#ffaa00', emissiveIntensity: 0.6 }), g, 0, H + 0.2, 0);
    const pad = mesh(new THREE.CylinderGeometry(2.6 * size, 2.8 * size, 0.5, 32), studM('#3a3a44'), g, 0, 0.25, 0);
    const padGlowM = neon('#55ff88', 2); const pr = mesh(new THREE.TorusGeometry(2.4 * size, 0.14 * size, 8, 40), padGlowM, g, 0, 0.52, 0); pr.rotation.x = PI / 2;
    const fw = 5 * size, fh = 3.2 * size; const cg = new THREE.PlaneGeometry(fw, fh, 16, 8); cg.translate(fw / 2, 0, 0);
    const cm = new THREE.MeshStandardMaterial({ map: flagTex, side: THREE.DoubleSide, roughness: 0.8, emissive: '#30ff70', emissiveIntensity: 0.3, emissiveMap: flagTex, transparent: true });
    const cloth = mesh(cg, cm, g, 0.15 * size, H - fh / 2 - 0.3 * size, 0); cloth.userData.base = cg.attributes.position.array.slice();
    const glow = addGlow(g, fw * 0.4, H - fh / 2, 0, fw * 1.6, '#55ff88', 0.0);
    const F = { g, cloth, cm, padGlowM, glow, size, H, fw, fh, bright: 0, open: 0, ph: R() * 6 }; FLAGS.push(F); return F; };
  const CPF = { cp0: flag(START.x - 4.5, START.y, START.z - 2.5, 1.0), cp1: flag(CP1.x - 3.5, CP1.y, CP1.z + 2, 1.0), cp2: flag(CP2.x - 3.5, CP2.y, CP2.z + 1.5, 1.0), cp3: flag(CP3.x - 3.5, CP3.y, CP3.z + 2, 1.3) };
  anim.push(t => FLAGS.forEach(F => { const p = F.cloth.geometry.attributes.position, b = F.cloth.userData.base;
    for (let i = 0; i < p.count; i++) { const x = b[i * 3], y = b[i * 3 + 1], k = x / F.fw; p.setZ(i, Math.sin(x * 1.1 - t * 5 + F.ph + y * 0.3) * 0.5 * k * F.size + Math.sin(x * 2.3 - t * 7.3) * 0.12 * k); p.setY(i, y - k * k * 0.3); }
    p.needsUpdate = true; F.cloth.geometry.computeVertexNormals();
    F.cm.emissiveIntensity = 0.3 + F.bright * 1.2; F.padGlowM.emissiveIntensity = 2 + F.bright * 3; F.glow.material.opacity = F.bright * 0.25; F.cm.opacity = 1 - F.open * 0.7; }));

  // --- stage 1: the laser bridge over the void ---
  const deckM = studM('#5a5f72'), edgeM = neon('#3fd0ff', 2.2), postM = new THREE.MeshStandardMaterial({ color: '#2a2a34', metalness: 0.8, roughness: 0.35 });
  { const L = BR1.z1 - BR1.z0; const d = part(new THREE.BoxGeometry(BR1.w, 1, L), deckM, 0, BR1.y - 0.5, (BR1.z0 + BR1.z1) / 2);
    for (const s of [-1, 1]) part(new THREE.BoxGeometry(0.16, 0.16, L), edgeM, s * BR1.w / 2, BR1.y + 0.02, (BR1.z0 + BR1.z1) / 2);
    for (let z = BR1.z0; z < BR1.z1; z += 3) part(new THREE.BoxGeometry(BR1.w + 0.3, 0.4, 0.3), postM, 0, BR1.y - 1.1, z);
    part(new THREE.BoxGeometry(BR1.w, 1, START.r + 2), deckM, 0, BR1.y - 0.5, BR1.z0 - (START.r + 2) / 2 + 0.4);   // link from the start pad
    // the step up from the pad (60) to the bridge (66): a short stair
    for (let k = 0; k < 6; k++) part(new THREE.BoxGeometry(BR1.w, 1, 1.6), deckM, 0, START.y + k + 0.5 - 1, START.z + START.r - 1 + k * 1.4);
    const cp = part(new THREE.CylinderGeometry(6, 5.5, 1, 32), studM('#4a4f62'), CP1.x, CP1.y - 0.5, CP1.z);
    part(new THREE.TorusGeometry(6, 0.16, 8, 48), edgeM, CP1.x, CP1.y + 0.02, CP1.z).rotation.x = PI / 2; }
  const LZ = LASERS.map(z => z);
  const laserCoreM = new THREE.MeshBasicMaterial({ color: new THREE.Color(4, 0.3, 0.25), toneMapped: true });
  const laserGlowM = new THREE.MeshBasicMaterial({ color: '#ff2020', transparent: true, opacity: 0.35, blending: THREE.AdditiveBlending, depthWrite: false });
  const LASER = LZ.map((z, i) => { const side = i % 2 ? -1 : 1, h = [0.9, 3.9, 0.9, 1.6, 3.7][i];
    const post = new THREE.Group(); post.position.set(side * 5.5, BR1.y, z); COURSE.add(post);
    mesh(new THREE.CylinderGeometry(0.5, 0.7, 6, 12), postM, post, 0, -1, 0);
    mesh(new THREE.CylinderGeometry(0.75, 0.75, 0.5, 16), neon('#ff3030', 2), post, 0, h, 0);
    const rotor = new THREE.Group(); rotor.position.set(0, h, 0); post.add(rotor);
    const core = mesh(new THREE.CylinderGeometry(0.11, 0.11, 18, 8).rotateZ(PI / 2), laserCoreM, rotor, 0, 0, 0, false);
    const glow = mesh(new THREE.CylinderGeometry(0.45, 0.45, 18, 10).rotateZ(PI / 2), laserGlowM, rotor, 0, 0, 0, false);
    addGlow(post, 0, h, 0, 4, '#ff3030', 0.8);
    return { post, rotor, z, h, side, tc: i * 0.9, w: 2.2 }; });
  // a beam is across the bridge when the rotor angle is 0 (mod PI). fx/story set tc (crossing time) per rotor.
  anim.push(t => LASER.forEach(L => { L.rotor.rotation.y = L.w * (t - L.tc); }));

  // --- stage 2: lava basin + glass stairs ---
  const lavaU = { ...U };
  const lavaM = new THREE.ShaderMaterial({ uniforms: lavaU, fog: false,
    vertexShader: 'varying vec3 vW; void main(){ vec4 w = modelMatrix * vec4(position,1.); vW = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }',
    fragmentShader: `uniform float time; varying vec3 vW; ${GL_HEAD}
      void main(){ vec2 p = vW.xz * 0.06; float n = fbm(p + vec2(time * 0.05, -time * 0.03)); float c2 = fbm(p * 2.3 - time * 0.08);
        float crust = smoothstep(0.45, 0.62, n) * smoothstep(0.5, 0.35, c2);
        vec3 hot = mix(vec3(2.2, 0.45, 0.04), vec3(3.4, 1.5, 0.25), smoothstep(0.5, 0.9, c2));
        vec3 c = mix(hot, vec3(0.25, 0.04, 0.02), crust * 0.85);
        gl_FragColor = vec4(c, 1.); ${OUT_TAIL} }` });
  const basin = new THREE.Group(); basin.position.set(LAVA.c[0], LAVA.y, LAVA.c[1]); COURSE.add(basin);
  { const pts = []; for (let k = 0; k <= 14; k++) { const u = k / 14; pts.push(new THREE.Vector2(LAVA.r * (1.06 - Math.pow(u, 1.8)), 3 - u * 55)); }
    const bg = new THREE.LatheGeometry(pts, 40); { const p = bg.attributes.position; for (let i = 0; i < p.count; i++) { const n = noise2(p.getX(i) * 0.08, p.getZ(i) * 0.08 + p.getY(i) * 0.05); p.setX(i, p.getX(i) * (0.88 + n * 0.24)); p.setZ(i, p.getZ(i) * (0.88 + n * 0.24)); } bg.computeVertexNormals(); }
    mesh(bg, rockM, basin);
    const rim = mesh(new THREE.TorusGeometry(LAVA.r, 3.2, 8, 48), rockM, basin, 0, 1.5, 0); rim.rotation.x = PI / 2; rim.scale.z = 0.6;
    mesh(new THREE.CircleGeometry(LAVA.r, 64).rotateX(-PI / 2), lavaM, basin, 0, 0.6, 0, false).receiveShadow = false;
    for (const a of [0.3, 1.2, 2.2, 3.4, 4.2, 5.3]) lavaFall(basin, Math.cos(a) * LAVA.r * 1.03, 1.6, Math.sin(a) * LAVA.r * 1.03, 8, 120, -a + PI / 2);
    const pl = new THREE.PointLight('#ff6a20', 450, 200, 2); pl.position.set(0, 18, 0); basin.add(pl);
    // rocks poking out of the lava
    for (let k = 0; k < 14; k++) { const a = R() * 2 * PI, d = 20 + R() * 40; const r = mesh(new THREE.DodecahedronGeometry(2 + R() * 3, 0), std('#2a1a18', { flatShading: true }), basin, Math.cos(a) * d, 0.5, Math.sin(a) * d); r.rotation.set(R(), R(), R()); }
    fallers.push({ o: basin, t0: 1.2 }); }
  // glass platforms (fx breaks them)
  const glassM = new THREE.MeshStandardMaterial({ color: '#9fe8ff', transparent: true, opacity: 0.42, roughness: 0.05, metalness: 0.2, emissive: '#3fb8ff', emissiveIntensity: 0.25 });
  const glassEdgeM = new THREE.LineBasicMaterial({ color: '#d8f6ff' });
  const crackTex = canvasTex(256, 256, (g, w) => { g.clearRect(0, 0, w, w); g.strokeStyle = 'rgba(255,255,255,0.95)'; g.lineWidth = 2.5; const r = rnd(3);
    for (let k = 0; k < 14; k++) { let x = w / 2, y = w / 2, a = k / 14 * 2 * PI + r() * 0.3; g.beginPath(); g.moveTo(x, y); for (let s = 0; s < 6; s++) { a += (r() - 0.5) * 0.7; x += Math.cos(a) * 22; y += Math.sin(a) * 22; g.lineTo(x, y); } g.stroke(); }
    for (let k = 1; k < 4; k++) { g.beginPath(); for (let s = 0; s <= 14; s++) { const a = s / 14 * 2 * PI, rr = k * 30 + r() * 10; g.lineTo(w / 2 + Math.cos(a) * rr, w / 2 + Math.sin(a) * rr); } g.stroke(); } });
  const GL = GLASS.map((p, i) => { const g = new THREE.Group(); g.position.set(p.x, p.y, p.z); COURSE.add(g);
    const slab = mesh(new THREE.BoxGeometry(4.6, 0.5, 4.6), glassM, g, 0, -0.25, 0); slab.castShadow = false;
    const edges = new THREE.LineSegments(new THREE.EdgesGeometry(new THREE.BoxGeometry(4.6, 0.5, 4.6)), glassEdgeM); edges.position.y = -0.25; g.add(edges);
    const cm = new THREE.MeshBasicMaterial({ map: crackTex, transparent: true, opacity: 0, depthWrite: false });
    const crack = mesh(new THREE.PlaneGeometry(4.6, 4.6).rotateX(-PI / 2), cm, g, 0, 0.02, 0, false);
    return { g, slab, edges, cm, p, tCrack: 1e9, tBreak: 1e9 }; });
  { const cp = part(new THREE.CylinderGeometry(6, 5.5, 1, 32), studM('#4a4f62'), CP2.x, CP2.y - 0.5, CP2.z);
    part(new THREE.TorusGeometry(6, 0.16, 8, 48), edgeM, CP2.x, CP2.y + 0.02, CP2.z).rotation.x = PI / 2;
    part(new THREE.BoxGeometry(5, 1, 6), studM('#4a4f62'), 0, CP1.y - 0.5, CP1.z + 7); }

  // --- stage 3: the storm path, hammers ---
  const pathM = studM('#6a5a4a');
  { const L = PATH3.z1 - PATH3.z0; part(new THREE.BoxGeometry(PATH3.w, 1, L), pathM, 0, PATH3.y - 0.5, (PATH3.z0 + PATH3.z1) / 2);
    for (const s of [-1, 1]) part(new THREE.BoxGeometry(0.14, 0.14, L), neon('#ffd040', 1.8), s * PATH3.w / 2, PATH3.y + 0.02, (PATH3.z0 + PATH3.z1) / 2);
    for (let z = PATH3.z0; z < PATH3.z1; z += 4) part(new THREE.BoxGeometry(PATH3.w + 0.6, 0.6, 0.4), postM, 0, PATH3.y - 1.2, z);
    part(new THREE.BoxGeometry(PATH3.w, 1, PATH3.z0 - CP2.z - 4), pathM, 0, PATH3.y - 0.5, (PATH3.z0 + CP2.z + 4) / 2);
    const cp = part(new THREE.CylinderGeometry(7, 6.5, 1, 32), studM('#4a4f62'), CP3.x, CP3.y - 0.5, CP3.z);
    part(new THREE.TorusGeometry(7, 0.18, 8, 48), neon('#ffd040', 2), CP3.x, CP3.y + 0.02, CP3.z).rotation.x = PI / 2; }
  const goldM = new THREE.MeshStandardMaterial({ color: '#ffc93a', metalness: 1, roughness: 0.22, emissive: '#7a4a00', emissiveIntensity: 0.25 });
  const HAM = [{ z: 178, bottom: 0, slam: true }, ...HAMMERS.map((z, i) => ({ z, bottom: [2.7, -0.2, 5.4][i] }))].map((h, i) => {
    const pivotY = PATH3.y + 22, len = 22 - h.bottom - 1.8;
    const frame = new THREE.Group(); frame.position.set(0, 0, h.z); COURSE.add(frame);
    for (const s of [-1, 1]) mesh(new THREE.BoxGeometry(1.2, 24, 1.2), goldM, frame, s * 10, PATH3.y + 10, 0);
    mesh(new THREE.BoxGeometry(21.2, 1.4, 1.4), goldM, frame, 0, pivotY + 0.6, 0);
    const arm = new THREE.Group(); arm.position.set(0, pivotY, 0); frame.add(arm);
    mesh(new THREE.CylinderGeometry(0.35, 0.35, len, 10), goldM, arm, 0, -len / 2, 0);
    const head = mesh(new THREE.BoxGeometry(6.5, 3.6, 3.6), goldM, arm, 0, -len - 1.8, 0);
    for (const s of [-1, 1]) mesh(new THREE.BoxGeometry(0.5, 3.9, 3.9), neon('#fff0a0', 1.2), arm, s * 3.4, -len - 1.8, 0);
    return { ...h, frame, arm, head, len, pivotY, tc: 0, A: 1.1, w: 1.9 }; });
  // swing angle: A*sin(w*(t - tc)) about z (across the path); slam hammer: raised until it drops at tSlam
  anim.push(t => HAM.forEach(h => { if (h.slam) { const k = ease.in(ramp(t, h.tSlam ?? 1e9, (h.tSlam ?? 1e9) + 0.28)); h.arm.rotation.set(-1.5 * (1 - k), 0, 0); return; }
    h.arm.rotation.z = h.A * Math.sin(h.w * (t - h.tc)); }));
  // storm clouds over stage 3 (dark, low), only visible in storm shots
  const stormG = new THREE.Group(); W.add(stormG);
  { const m = new THREE.MeshStandardMaterial({ color: '#3a3448', roughness: 1, emissive: '#100c18', emissiveIntensity: 0.5 });
    const n = 140, im = new THREE.InstancedMesh(puffG, m, n); stormG.add(im);
    for (let k = 0; k < n; k++) { const a = R() * 2 * PI, d = R() * 160; dummy.position.set(Math.cos(a) * d, PATH3.y + 34 + R() * 22, 210 + Math.sin(a) * d * 0.9); const s = 12 + R() * 16; dummy.scale.set(s * 1.3, s * 0.6, s); dummy.rotation.set(0, R() * 6, 0); dummy.updateMatrix(); im.setMatrixAt(k, dummy.matrix); } }
  // rain
  const RAIN_N = 2400; const rainPos = new Float32Array(RAIN_N * 6); const rainSeed = Array.from({ length: RAIN_N }, () => [R(), R(), R()]);
  const rainG = new THREE.BufferGeometry(); rainG.setAttribute('position', new THREE.BufferAttribute(rainPos, 3));
  const rain = new THREE.LineSegments(rainG, new THREE.LineBasicMaterial({ color: '#a8b8e0', transparent: true, opacity: 0.45 })); rain.frustumCulled = false; W.add(rain);

  // --- the tower and the rainbow spiral ---
  const TW = new THREE.Group(); W.add(TW);
  { const bandH = 12; for (let y = -40; y < TOWER.top; y += bandH) { const c = RAINBOW[Math.floor((y + 40) / bandH) % 8];
      const s = mesh(new THREE.CylinderGeometry(TOWER.r, TOWER.r, bandH, 32), studM(c, { emissive: c, emissiveIntensity: 0.08 }), TW, TOWER.x, y + bandH / 2, TOWER.z);
      const ring = mesh(new THREE.TorusGeometry(TOWER.r + 0.15, 0.2, 6, 48), neon('#ffffff', 1.6), TW, TOWER.x, y, TOWER.z); ring.rotation.x = PI / 2; }
    const top = mesh(new THREE.CylinderGeometry(14, 11, 2, 40), studM('#ffd040', { metalness: 0.6, roughness: 0.3 }), TW, TOWER.x, TOWER.top - 1, TOWER.z);
    const tr = mesh(new THREE.TorusGeometry(14, 0.3, 8, 64), neon('#fff0a0', 3), TW, TOWER.x, TOWER.top + 0.05, TOWER.z); tr.rotation.x = PI / 2; }
  const STEPS = []; const stepG = new THREE.BoxGeometry(7, 0.9, 4.2);
  for (let y = STEP0, i = 0; y <= TOWER.top - 1; y += 1.0, i++) { const [x, yy, z, a] = spiralAt(y); const c = RAINBOW[Math.floor(i / 3) % 8];
    const o = mesh(stepG, studM(c, { emissive: c, emissiveIntensity: 0.15 }), TW, x, yy - 0.45, z); o.rotation.y = -a; STEPS.push({ o, y: yy, i, x, z, a, tFall: 1e9 }); }
  // mini checkpoint flags all the way up ("a million checkpoints")
  for (let y = STEP0 + 6; y < TOWER.top - 6; y += 14) { const [x, yy, z, a] = spiralAt(y); const F = flag(TOWER.x + Math.cos(a) * (TOWER.stepR + 2.6), yy, TOWER.z + Math.sin(a) * (TOWER.stepR + 2.6), 0.55, { parent: TW }); }
  // the link from the last checkpoint to the first step
  part(new THREE.BoxGeometry(3, 1, 64), pathM, 0, PATH3.y + 1.5, (CP3.z + spiralAt(STEP0)[2]) / 2 + 6).rotation.x = -0.05;
  // the master flag on top (golden)
  const MF = new THREE.Group(); MF.position.set(TOWER.x, TOWER.top, TOWER.z); W.add(MF);
  const mfPole = mesh(new THREE.CylinderGeometry(0.28, 0.32, 14, 12), goldM, MF, 0, 7, 0);
  mesh(new THREE.SphereGeometry(0.7, 16, 12), neon('#fff0a0', 3), mfPole, 0, 7.3, 0);
  const goldFlagTex = canvasTex(256, 128, (g, w, h) => { const gr = g.createLinearGradient(0, 0, w, h); gr.addColorStop(0, '#fff2a0'); gr.addColorStop(0.5, '#ffc020'); gr.addColorStop(1, '#ffe070'); g.fillStyle = gr; g.fillRect(0, 0, w, h);
    g.fillStyle = 'rgba(255,255,255,0.8)'; g.font = 'bold 70px sans-serif'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText('\u2605', w / 2, h / 2); });
  const mfG = new THREE.PlaneGeometry(7, 4.2, 16, 8); mfG.translate(3.5, 0, 0);
  const mfM = new THREE.MeshStandardMaterial({ map: goldFlagTex, emissiveMap: goldFlagTex, emissive: '#ffffff', emissiveIntensity: 0.9, side: THREE.DoubleSide, metalness: 0.3, roughness: 0.4 });
  const mfCloth = mesh(mfG, mfM, mfPole, 0.2, 4.6, 0); mfCloth.userData.base = mfG.attributes.position.array.slice();
  const mfGlow = addGlow(MF, 2, 11, 0, 10, '#ffd060', 0.12);
  const mfLight = new THREE.PointLight('#ffd070', 120, 60, 2); mfLight.position.set(0, 12, 0); MF.add(mfLight);
  anim.push(t => { const p = mfCloth.geometry.attributes.position, b = mfCloth.userData.base; for (let i = 0; i < p.count; i++) { const x = b[i * 3], k = x / 7; p.setZ(i, Math.sin(x * 1.0 - t * 4.5) * 0.7 * k); } p.needsUpdate = true; mfCloth.geometry.computeVertexNormals(); });

  // stage signs (glowing billboards)
  const sign = (text, color, x, y, z, ry = 0, s = 1) => { const tex = canvasTex(512, 160, (g, w, h) => { g.fillStyle = '#16121f'; g.fillRect(0, 0, w, h); g.strokeStyle = color; g.lineWidth = 12; g.strokeRect(8, 8, w - 16, h - 16);
      g.fillStyle = color; g.font = '900 92px Poppins, Arial Black, sans-serif'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(text, w / 2, h / 2 + 4); });
    const m = new THREE.MeshStandardMaterial({ map: tex, emissiveMap: tex, emissive: '#ffffff', emissiveIntensity: 1.4 }); const o = mesh(new THREE.PlaneGeometry(9 * s, 2.8 * s), m, COURSE, x, y, z); o.rotation.y = ry;
    for (const sx of [-1, 1]) mesh(new THREE.CylinderGeometry(0.15, 0.15, y - (y - 6)), postM, COURSE, x + sx * 3.8 * s * Math.cos(ry), y - 3, z - sx * 3.8 * s * Math.sin(ry)); return o; };
  sign('STAGE 1', '#ff4a4a', -6.5, BR1.y + 6, BR1.z0 - 2, PI);
  sign('STAGE 2', '#3fd0ff', -7, CP1.y + 6, CP1.z + 6, PI);
  sign('STAGE 3', '#ffd040', -6, PATH3.y + 6, PATH3.z0 - 3, PI);
  sign('THE TOP \u2191', '#ff6ad0', 7, PATH3.y + 7, CP3.z + 8, PI);

  // sparkle motes floating everywhere on the course
  const MOTES = 900; const moteP = new Float32Array(MOTES * 3); const moteC = new Float32Array(MOTES * 3); const moteS = Array.from({ length: MOTES }, () => [R(), R(), R(), R()]);
  const moteG = new THREE.BufferGeometry(); moteG.setAttribute('position', new THREE.BufferAttribute(moteP, 3)); moteG.setAttribute('color', new THREE.BufferAttribute(moteC, 3));
  moteS.forEach((s, i) => { const c = new THREE.Color(RAINBOW[Math.floor(s[3] * 8)]); moteC.set([c.r, c.g, c.b], i * 3); });
  const motes = new THREE.Points(moteG, new THREE.PointsMaterial({ size: 0.5, map: glowTex, vertexColors: true, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, sizeAttenuation: true }));
  motes.frustumCulled = false; W.add(motes);

  // ======================= the bedroom set =======================
  const ROOMG = new THREE.Group(); ROOMG.position.set(ROOM.x, ROOM.y, ROOM.z); W.add(ROOMG);
  const RW = 22, RD = 22, RH = 12;
  const wallM = tm('plaster', '#4a3a6a'), floorM = tm('wood', '#8a6040');
  { mesh(new THREE.BoxGeometry(RW, RH, 0.5), wallM, ROOMG, 0, RH / 2, RD / 2);                          // back wall (+z)
    mesh(new THREE.BoxGeometry(0.5, RH, RD), wallM, ROOMG, RW / 2, RH / 2, 0); mesh(new THREE.BoxGeometry(0.5, RH, RD), wallM, ROOMG, -RW / 2, RH / 2, 0);
    mesh(new THREE.BoxGeometry(RW, 0.5, RD), wallM, ROOMG, 0, RH, 0);
    for (const [x, z, ry, c] of [[0, RD / 2 - 0.3, 0, '#b04aff'], [RW / 2 - 0.3, 0, PI / 2, '#2ac8ff'], [-RW / 2 + 0.3, 0, PI / 2, '#ff4ad2']]) { const s = mesh(new THREE.BoxGeometry(RW - 1, 0.2, 0.2), neon(c, 3), ROOMG, x, RH - 0.5, z); s.rotation.y = ry; } }
  const TILES = [];
  for (let i = 0; i < 6; i++) for (let j = 0; j < 6; j++) { const o = mesh(new THREE.BoxGeometry(RW / 6 - 0.04, 0.5, RD / 6 - 0.04), floorM, ROOMG, -RW / 2 + (i + 0.5) * RW / 6, -0.25, -RD / 2 + (j + 0.5) * RD / 6); TILES.push({ o, i, j, r: R(), x0: o.position.x, z0: o.position.z }); }
  // desk, monitor, keyboard, chair
  const deskM = tm('wood', '#3a2a22');
  mesh(new THREE.BoxGeometry(9, 0.5, 3.6), deskM, ROOMG, 2, 4, RD / 2 - 2.2);
  for (const [x, z] of [[-2.2, RD / 2 - 3.8], [6.2, RD / 2 - 3.8], [-2.2, RD / 2 - 0.6], [6.2, RD / 2 - 0.6]]) mesh(new THREE.BoxGeometry(0.4, 4, 0.4), deskM, ROOMG, x, 2, z);
  const screenCan = document.createElement('canvas'); screenCan.width = 640; screenCan.height = 400; const screenTex = new THREE.CanvasTexture(screenCan); screenTex.colorSpace = THREE.SRGBColorSpace;
  const screenM = new THREE.MeshBasicMaterial({ map: screenTex });
  mesh(new THREE.BoxGeometry(6.6, 4.2, 0.3), new THREE.MeshStandardMaterial({ color: '#111116', roughness: 0.4 }), ROOMG, 2, 7.0, RD / 2 - 1.2);
  const screen = mesh(new THREE.PlaneGeometry(6.2, 3.85), screenM, ROOMG, 2, 7.0, RD / 2 - 1.36, false); screen.rotation.y = PI;
  mesh(new THREE.BoxGeometry(0.5, 1.6, 0.5), std('#111116'), ROOMG, 2, 4.9, RD / 2 - 1.2);
  const screenLight = new THREE.PointLight('#7ac8ff', 20, 18, 2); screenLight.position.set(2, 7, RD / 2 - 3.5); ROOMG.add(screenLight);
  { const kb = mesh(new THREE.BoxGeometry(3.4, 0.2, 1.1), std('#1a1a22'), ROOMG, 2, 4.35, RD / 2 - 3.1); for (let k = 0; k < 8; k++) mesh(new THREE.BoxGeometry(0.36, 0.08, 0.9), neon(RAINBOW[k], 2), ROOMG, 0.5 + k * 0.42, 4.47, RD / 2 - 3.1);
    mesh(new THREE.BoxGeometry(0.6, 0.25, 0.9), neon('#ff4ad2', 1.2), ROOMG, 4.5, 4.38, RD / 2 - 3.1); }
  const chair = new THREE.Group(); chair.position.set(2, 0, RD / 2 - 6.5); ROOMG.add(chair);
  { const cM = std('#c02030'), bM = std('#16161c'); mesh(new THREE.BoxGeometry(3.4, 0.7, 3.2), cM, chair, 0, 2.8, 0); mesh(new THREE.BoxGeometry(3.4, 3.0, 0.7), cM, chair, 0, 4.6, -1.6);
    mesh(new THREE.BoxGeometry(2.2, 2.0, 0.75), bM, chair, 0, 4.6, -1.62); mesh(new THREE.CylinderGeometry(0.25, 0.25, 2.2, 8), bM, chair, 0, 1.4, 0);
    for (let k = 0; k < 5; k++) { const a = k / 5 * 2 * PI; const l = mesh(new THREE.BoxGeometry(0.3, 0.25, 2), bM, chair, Math.cos(a), 0.4, Math.sin(a)); l.rotation.y = -a + PI / 2; } }
  // bed, blanket, pillow
  mesh(new THREE.BoxGeometry(7, 1.8, 11), tm('wood', '#5a3a2a'), ROOMG, -7, 0.9, 3); mesh(new THREE.BoxGeometry(6.6, 1, 10.4), tm('canvas', '#3060c0'), ROOMG, -7, 2.2, 2.6);
  mesh(new THREE.BoxGeometry(4, 0.9, 2), tm('canvas', '#f0f0f0'), ROOMG, -7, 2.9, 7.6);
  // posters, window, shelf with figures, lamp
  const poster = (txt, c1, c2, x, y, z, ry) => { const tex = canvasTex(256, 360, (g, w, h) => { const gr = g.createLinearGradient(0, 0, 0, h); gr.addColorStop(0, c1); gr.addColorStop(1, c2); g.fillStyle = gr; g.fillRect(0, 0, w, h);
      g.fillStyle = '#fff'; g.font = '900 54px Poppins, Arial Black, sans-serif'; g.textAlign = 'center'; txt.split(' ').forEach((s, k) => g.fillText(s, w / 2, 120 + k * 70)); });
    const o = mesh(new THREE.PlaneGeometry(3.2, 4.5), new THREE.MeshStandardMaterial({ map: tex, roughness: 0.8 }), ROOMG, x, y, z); o.rotation.y = ry; };
  poster('LEVEL UP', '#ff4a6a', '#6a1ab0', -RW / 2 + 0.3, 7, -2, PI / 2); poster('GG EZ', '#2ac8ff', '#1a2a8a', -RW / 2 + 0.3, 7, 4.5, PI / 2); poster('OBBY KING', '#ffd040', '#c04010', 8, 8, RD / 2 - 0.3, PI);
  { const win = mesh(new THREE.PlaneGeometry(6, 5), new THREE.MeshBasicMaterial({ color: '#2a2a6a' }), ROOMG, RW / 2 - 0.3, 6.6, -3); win.rotation.y = -PI / 2;
    for (let k = 0; k < 18; k++) { const s = mesh(new THREE.PlaneGeometry(0.12, 0.12), new THREE.MeshBasicMaterial({ color: '#ffffff' }), ROOMG, RW / 2 - 0.32, 4.4 + R() * 4.6, -5.8 + R() * 5.6, false); s.rotation.y = -PI / 2; }
    const moon = mesh(new THREE.CircleGeometry(0.6, 20), new THREE.MeshBasicMaterial({ color: '#fff4d0' }), ROOMG, RW / 2 - 0.33, 8, -1.5, false); moon.rotation.y = -PI / 2;
    for (const [y, z, w, h] of [[6.6, -3, 0.3, 5.3], [6.6, -3, 6.3, 0.3], [4.1, -3, 6.3, 0.3], [9.1, -3, 6.3, 0.3], [6.6, -6, 0.3, 5.3], [6.6, 0, 0.3, 5.3]]) { const f = mesh(new THREE.PlaneGeometry(w, h), std('#f0ece4'), ROOMG, RW / 2 - 0.35, y, z); f.rotation.y = -PI / 2; } }
  mesh(new THREE.BoxGeometry(6, 0.3, 1.4), deskM, ROOMG, -6, 8.5, RD / 2 - 0.9);
  for (let k = 0; k < 4; k++) { const c = RAINBOW[k * 2]; mesh(new THREE.BoxGeometry(0.7, 1.2, 0.7), studM(c), ROOMG, -8 + k * 1.4, 9.25, RD / 2 - 0.9); mesh(new THREE.BoxGeometry(0.6, 0.6, 0.6), std('#f0c8a0'), ROOMG, -8 + k * 1.4, 10.1, RD / 2 - 0.9); }
  const lamp = new THREE.PointLight('#ffb070', 40, 30, 2); lamp.position.set(-7, 9, 0); ROOMG.add(lamp);
  const roomFill = new THREE.PointLight('#b080ff', 30, 40, 2); roomFill.position.set(0, 10, -6); ROOMG.add(roomFill);
  // the sky under the floor (seen when the tiles fall): a pink cloud sea far below
  // (the main cloud sea follows the camera, so nothing else is needed)

  function drawScreen(mode, t) {
    const g = screenCan.getContext('2d'), w = 640, h = 400;
    g.fillStyle = '#141826'; g.fillRect(0, 0, w, h);
    g.fillStyle = '#1e2436'; g.fillRect(0, 0, w, 44); g.fillStyle = '#e8ecf4'; g.font = 'bold 24px sans-serif'; g.textAlign = 'left'; g.fillText('\u25A0 BLOX GAMES', 16, 30);
    if (mode === 'invite') {
      g.fillStyle = '#232a40'; g.fillRect(70, 80, 500, 270); g.strokeStyle = '#3a4a70'; g.lineWidth = 3; g.strokeRect(70, 80, 500, 270);
      g.fillStyle = '#8a94b0'; g.font = 'bold 22px sans-serif'; g.fillText('SERVER INVITE', 100, 118);
      g.fillStyle = '#05060a'; g.fillRect(100, 140, 96, 96); g.fillStyle = '#3a3a48'; g.font = 'bold 60px sans-serif'; g.textAlign = 'center'; g.fillText('?', 148, 210);
      g.textAlign = 'left'; g.fillStyle = '#5a6480'; g.font = 'italic 24px sans-serif'; g.fillText('(no name)', 220, 175);
      g.fillStyle = '#ffffff'; g.font = 'bold 34px sans-serif'; g.fillText('"Can you beat it?"', 220, 220);
      const pressed = t > 0.5 ? 0.85 : 1;
      g.fillStyle = `rgb(${40 * pressed},${200 * pressed},${90 * pressed})`; g.fillRect(220, 260, 200, 60); g.fillStyle = '#fff'; g.font = 'bold 32px sans-serif'; g.textAlign = 'center'; g.fillText('JOIN', 320, 302);
      const cx = lerp(520, 330, ease.out(clamp01(t / 0.45))), cy = lerp(380, 292, ease.out(clamp01(t / 0.45)));
      g.fillStyle = '#ffffff'; g.beginPath(); g.moveTo(cx, cy); g.lineTo(cx, cy + 30); g.lineTo(cx + 8, cy + 22); g.lineTo(cx + 15, cy + 36); g.lineTo(cx + 20, cy + 33); g.lineTo(cx + 13, cy + 20); g.lineTo(cx + 23, cy + 20); g.closePath(); g.fill(); g.strokeStyle = '#000'; g.lineWidth = 2; g.stroke();
      if (t > 0.5) { g.fillStyle = `rgba(255,255,255,${0.6 * clamp01(1 - (t - 0.5) * 2)})`; g.fillRect(0, 0, w, h); }
    } else if (mode === 'victory') {
      const gr = g.createRadialGradient(w / 2, h / 2, 10, w / 2, h / 2, 320); gr.addColorStop(0, '#6a3a10'); gr.addColorStop(1, '#141826'); g.fillStyle = gr; g.fillRect(0, 44, w, h - 44);
      const r = rnd(9); for (let k = 0; k < 90; k++) { g.fillStyle = ['#ffd040', '#ff4a6a', '#3fd0ff', '#4ee04e'][k % 4]; g.fillRect(r() * w, (r() * h + t * 120 * (0.5 + r())) % h, 8, 14); }
      const s = 1 + 0.06 * Math.sin(t * 6); g.save(); g.translate(w / 2, h / 2 + 20); g.scale(s, s); g.fillStyle = '#ffd040'; g.font = '900 96px Poppins, Arial Black, sans-serif'; g.textAlign = 'center';
      g.shadowColor = '#ffb000'; g.shadowBlur = 30; g.fillText('VICTORY', 0, 30); g.restore();
    } else if (mode === 'gone') {
      g.fillStyle = '#232a40'; g.fillRect(70, 110, 500, 200); g.fillStyle = '#ff6a6a'; g.font = 'bold 30px sans-serif'; g.textAlign = 'center'; g.fillText('This server no longer exists.', 320, 190);
      g.fillStyle = '#8a94b0'; g.font = '24px sans-serif'; g.fillText('Invite expired', 320, 240);
    } else { g.fillStyle = '#0a0c14'; g.fillRect(0, 44, w, h); }
    screenTex.needsUpdate = true;
  }

  // ======================= the cage set (inside the flag) =======================
  const CAGEG = new THREE.Group(); CAGEG.position.set(CAGE.x, CAGE.y, CAGE.z); W.add(CAGEG);
  { const barM = new THREE.MeshStandardMaterial({ color: '#ffd040', metalness: 1, roughness: 0.25, emissive: '#806000', emissiveIntensity: 0.5 });
    for (let k = 0; k < 40; k++) { const a = k / 40 * 2 * PI; mesh(new THREE.CylinderGeometry(0.22, 0.22, 26, 8), barM, CAGEG, Math.cos(a) * CAGE.r, 13, Math.sin(a) * CAGE.r); }
    for (const y of [0.4, 13, 25.6]) { const r = mesh(new THREE.TorusGeometry(CAGE.r, 0.4, 8, 64), barM, CAGEG, 0, y, 0); r.rotation.x = PI / 2; }
    mesh(new THREE.CylinderGeometry(CAGE.r + 1, CAGE.r + 1, 0.8, 48), neon('#1a6a3a', 0.6), CAGEG, 0, -0.4, 0);
    mesh(new THREE.CylinderGeometry(CAGE.r + 1, CAGE.r + 1, 0.8, 48), barM, CAGEG, 0, 26.4, 0);
    const fl = mesh(new THREE.CircleGeometry(60, 48).rotateX(-PI / 2), new THREE.MeshStandardMaterial({ color: '#0a1a10', emissive: '#0a3a1a', emissiveIntensity: 0.6, roughness: 0.6 }), CAGEG, 0, -0.8, 0);
    // the walls: we are inside the flag (giant checker cloth, glowing green), rippling
    const wg = new THREE.CylinderGeometry(55, 55, 90, 64, 12, true); const wm = new THREE.MeshStandardMaterial({ map: flagTex.clone(), side: THREE.BackSide, emissive: '#2aff6a', emissiveIntensity: 0.35, emissiveMap: flagTex, roughness: 0.9 });
    wm.map.wrapS = wm.map.wrapT = THREE.RepeatWrapping; wm.map.repeat.set(8, 3); wm.emissiveMap = wm.map;
    const wall = mesh(wg, wm, CAGEG, 0, 30, 0, false); wall.userData.base = wg.attributes.position.array.slice();
    anim.push((t, info) => { if (info.set !== 'cage') return; const p = wg.attributes.position, b = wall.userData.base; for (let i = 0; i < p.count; i++) { const x = b[i * 3], y = b[i * 3 + 1], z = b[i * 3 + 2]; const s = 1 + Math.sin(Math.atan2(z, x) * 5 + y * 0.08 - t * 1.6) * 0.04; p.setX(i, x * s); p.setZ(i, z * s); } p.needsUpdate = true; });
    const cl = new THREE.PointLight('#7aff9a', 160, 80, 2); cl.position.set(0, 20, 0); CAGEG.add(cl); }

COURSE.children.forEach(o => { o.userData.dl = o.position.z > 238 ? 4.5 : Math.max(0, o.position.z) / 240 * 2.0 + R() * 0.4; });

  // ======================= update =======================
  const camP = new THREE.Vector3();
  function update(t, info) {
    U.time.value = t;
    camP.copy(info.camPos || camP);
    dome.position.copy(camP);
    sea.position.set(camP.x, 0, camP.z);
    for (const f of anim) f(t, info);
    // rain + storm clouds only around the storm
    const storm = U.storm.value; stormG.visible = storm > 0.01; rain.visible = storm > 0.01;
    if (rain.visible) { for (let i = 0; i < RAIN_N; i++) { const s = rainSeed[i]; const x = camP.x + (s[0] - 0.5) * 70, z = camP.z + (s[1] - 0.5) * 70 + 10;
        const y = camP.y + 30 - ((t * 60 + s[2] * 80) % 80); rainPos.set([x, y, z, x - 0.3, y - 2.2, z + 0.4], i * 6); } rainG.attributes.position.needsUpdate = true; }
    // motes drift near the camera
    for (let i = 0; i < MOTES; i++) { const s = moteS[i]; moteP[i * 3] = camP.x + ((s[0] * 120 + Math.sin(t * 0.2 + i) * 3) % 120) - 60; moteP[i * 3 + 1] = camP.y - 30 + ((s[1] * 80 + t * (0.6 + s[2])) % 80); moteP[i * 3 + 2] = camP.z + ((s[2] * 120 + t * 0.5) % 120) - 50; }
    moteG.attributes.position.needsUpdate = true; motes.visible = info.set !== 'room';
    // the course falls apart (collapse)
    const tc = info.collapse ?? 1e9, ta = info.apart ?? 1e9;
    COURSE.children.forEach((o, i) => { if (o.userData.y0f === undefined) { o.userData.y0f = o.position.y; o.userData.r0 = o.rotation.z; }
      const k = Math.max(0, t - ta - (o.userData.dl ?? (i % 17) * 0.25)); o.position.y = o.userData.y0f - 9.8 * k * k * 1.2; if (k > 0) o.rotation.z = o.userData.r0 + k * ((i % 3) - 1) * 0.6; });
    STEPS.forEach(s => { const k = Math.max(0, t - Math.min(s.tFall, tc + 0.6 + (s.i % 23) * 0.08)); s.o.position.y = s.y - 0.45 - 9.8 * k * k * 1.3; s.o.rotation.x = k * ((s.i % 2) ? 0.9 : -0.7); s.o.rotation.z = k * 0.5; s.o.visible = k < 6; });
    { const k = Math.max(0, t - tc - 1.5); TW.position.y = -9.8 * k * k * 0.6; TW.rotation.z = k * 0.03; MF.visible = !info.flagTaken; }
  }
  return { group: W, U, update, studM, neon, addGlow, canvasTex, flagTex, FLAGS, CPF, LASER, GL, HAM, STEPS, COINS, coinTaken, TILES, ROOMG, CAGEG, MF, mfPole, mfM, goldFlagTex, goldM, chair, drawScreen, dome, skyU, lamp, RAINBOW, COURSE, TW };
}
