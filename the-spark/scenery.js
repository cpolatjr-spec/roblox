// Natural landscape: blended ground (grass / meadow / dirt / rock, no visible tiling), dirt roads,
// mixed forests (oak-like, pine, birch), bushes, rocks, grass clumps and flowers. All instanced.
import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';

function hash(x, y) { let h = (x * 374761393 + y * 668265263) | 0; h = Math.imul(h ^ (h >>> 13), 1274126177); return ((h ^ (h >>> 16)) >>> 0) / 4294967296; }
function vn(x, y) { const xi = Math.floor(x), yi = Math.floor(y), xf = x - xi, yf = y - yi, s = t => t * t * (3 - 2 * t);
  const a = hash(xi, yi), b = hash(xi + 1, yi), c = hash(xi, yi + 1), d = hash(xi + 1, yi + 1), u = s(xf), v = s(yf);
  return a + (b - a) * u + (c - a) * v + (a - b - c + d) * u * v; }
export function fbm(x, y, o = 4) { let v = 0, a = 0.5, f = 1; for (let i = 0; i < o; i++) { v += a * vn(x * f, y * f); a *= 0.5; f *= 2; } return v; }

export function distToRoads(x, z, roads) {
  let best = 1e9;
  for (const [x1, z1, x2, z2] of roads) {
    const dx = x2 - x1, dz = z2 - z1, l2 = dx * dx + dz * dz;
    const t = Math.max(0, Math.min(1, ((x - x1) * dx + (z - z1) * dz) / l2));
    best = Math.min(best, Math.hypot(x - (x1 + t * dx), z - (z1 + t * dz)));
  }
  return best;
}

const GROUND_FRAG = `
  uniform sampler2D grassMap, dirtMap, rockMap; uniform vec4 roads[12]; uniform int roadCount;
  varying vec3 vWPos; varying vec3 vWNorm;
  float h21(vec2 p){ return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
  float vnoise(vec2 p){ vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f);
    return mix(mix(h21(i), h21(i + vec2(1, 0)), f.x), mix(h21(i + vec2(0, 1)), h21(i + vec2(1, 1)), f.x), f.y); }
  float fbm2(vec2 p){ return vnoise(p) * .5 + vnoise(p * 2.03) * .25 + vnoise(p * 4.1) * .125 + vnoise(p * 8.3) * .0625; }
  float roadDist(vec2 p){ float d = 1e9;
    for (int i = 0; i < 12; i++) { if (i >= roadCount) break; vec2 a = roads[i].xy, b = roads[i].zw, ab = b - a;
      float t = clamp(dot(p - a, ab) / dot(ab, ab), 0., 1.); d = min(d, length(p - a - ab * t)); }
    return d; }
`;

export function buildGround({ size = 4200, segs = 320, height, roads, tex }) {
  const g = new THREE.PlaneGeometry(size, size, segs, segs); g.rotateX(-Math.PI / 2);
  const p = g.attributes.position;
  for (let i = 0; i < p.count; i++) p.setY(i, height(p.getX(i), p.getZ(i)));
  g.computeVertexNormals();
  const mat = new THREE.MeshStandardMaterial({ roughness: 0.95, normalMap: tex.grass.normalMap.clone(), normalScale: new THREE.Vector2(0.6, 0.6) });
  mat.normalMap.repeat.set(size / 14, size / 14);
  const uniforms = {
    grassMap: { value: tex.grass.map }, dirtMap: { value: tex.dirt.map }, rockMap: { value: tex.rock.map },
    roads: { value: roads.map(r => new THREE.Vector4(...r)).concat(Array(12 - roads.length).fill(new THREE.Vector4())) }, roadCount: { value: roads.length },
  };
  mat.onBeforeCompile = sh => {
    Object.assign(sh.uniforms, uniforms);
    sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vWPos; varying vec3 vWNorm;')
      .replace('#include <worldpos_vertex>', '#include <worldpos_vertex>\nvWPos = (modelMatrix * vec4(transformed, 1.0)).xyz; vWNorm = normalize(mat3(modelMatrix) * objectNormal);');
    sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\n' + GROUND_FRAG)
      .replace('#include <map_fragment>', `
        vec2 wp = vWPos.xz;
        float ang = 0.7; mat2 R = mat2(cos(ang), -sin(ang), sin(ang), cos(ang));
        vec3 g1 = texture2D(grassMap, wp / 13.0).rgb, g2 = texture2D(grassMap, R * wp / 47.0).rgb;
        vec3 grass = mix(g1, g2, 0.42 + 0.3 * (fbm2(wp / 30.0) - 0.5));
        float macro = fbm2(wp / 160.0), meadow = smoothstep(0.52, 0.72, fbm2(wp / 95.0 + 7.0));
        grass *= mix(vec3(0.78, 0.86, 0.72), vec3(1.12, 1.08, 0.92), macro);
        grass = mix(grass, grass * vec3(1.22, 1.1, 0.62), meadow * 0.7);                 // dry yellow meadows
        grass *= 0.82 + 0.3 * fbm2(wp / 6.0);                                             // clumpy small-scale shading
        vec3 dirt = texture2D(dirtMap, wp / 6.0).rgb * (0.9 + 0.2 * fbm2(wp / 20.0));
        vec3 rock = texture2D(rockMap, wp / 11.0).rgb * vec3(0.62, 0.58, 0.66);
        float wob = (fbm2(wp / 25.0) - 0.5) * 3.0;
        float road = smoothstep(4.2, 2.4, roadDist(wp) + wob);
        float edge = smoothstep(6.5, 3.5, roadDist(wp) + wob) * (1.0 - road);
        float patches = smoothstep(0.74, 0.82, fbm2(wp / 38.0 + 3.0)) * 0.85;
        float slope = 1.0 - clamp(vWNorm.y, 0.0, 1.0);
        float rk = smoothstep(0.22, 0.4, slope + (fbm2(wp / 18.0) - 0.5) * 0.25);
        vec3 col = mix(grass, dirt, max(road, patches));
        col = mix(col, mix(grass, dirt, 0.5) * 0.85, edge * 0.6);
        col = mix(col, rock, rk);
        diffuseColor.rgb *= col;`);
  };
  const mesh = new THREE.Mesh(g, mat); mesh.receiveShadow = true;
  return mesh;
}

// ---------- vegetation geometry ----------
function painted(geo, top, bottom) {   // vertical colour gradient baked into vertex colours
  const p = geo.attributes.position, c = new Float32Array(p.count * 3), a = new THREE.Color(top), b = new THREE.Color(bottom), t = new THREE.Color();
  geo.computeBoundingBox(); const y0 = geo.boundingBox.min.y, y1 = geo.boundingBox.max.y;
  for (let i = 0; i < p.count; i++) { t.copy(b).lerp(a, (p.getY(i) - y0) / Math.max(1e-3, y1 - y0)); t.toArray(c, i * 3); }
  geo.setAttribute('color', new THREE.BufferAttribute(c, 3)); return geo;
}
function lumpy(geo, amp, seed) {
  const p = geo.attributes.position, v = new THREE.Vector3();
  for (let i = 0; i < p.count; i++) { v.fromBufferAttribute(p, i); const n = vn(v.x * 1.7 + seed, v.y * 1.7 + v.z * 1.3) - 0.5; v.multiplyScalar(1 + n * amp); p.setXYZ(i, v.x, v.y, v.z); }
  geo.computeVertexNormals(); return geo;
}
const ni = g => g.index ? g.toNonIndexed() : g;

function oakGeo(seed) {
  const parts = [painted(new THREE.CylinderGeometry(0.28, 0.55, 6, 7).translate(0, 3, 0), '#5a4130', '#3b2a1e')];
  for (const [x, z, r] of [[0.9, 0.2, 0.1], [-0.8, -0.3, -0.2]])
    parts.push(painted(new THREE.CylinderGeometry(0.1, 0.18, 2.6, 5).rotateZ(r * 6 + 0.6 * Math.sign(x)).translate(x, 5.2, z), '#5a4130', '#4a3424'));
  const blobs = [[0, 7.6, 0, 2.6], [1.7, 6.9, 0.4, 1.9], [-1.6, 7.0, -0.4, 2.0], [0.3, 6.8, 1.6, 1.8], [-0.4, 6.7, -1.6, 1.8], [0.2, 9.0, 0.1, 1.8]];
  blobs.forEach(([x, y, z, r], k) => parts.push(painted(lumpy(new THREE.IcosahedronGeometry(r, 2), 0.35, seed * 7 + k), '#6f9a45', '#2f5326').translate(x, y, z)));
  return mergeGeometries(parts.map(ni));
}
function pineGeo(seed) {
  const parts = [painted(new THREE.CylinderGeometry(0.22, 0.4, 3.5, 6).translate(0, 1.75, 0), '#4a3324', '#3a281b')];
  const layers = 6;
  for (let k = 0; k < layers; k++) {
    const r = 3.6 * (1 - k / (layers + 0.6)), h = 3.2, y = 2.4 + k * 1.75;
    const cone = new THREE.ConeGeometry(r, h, 9, 1, true).translate(0, y + h / 2, 0).rotateY(k * 0.9 + seed);
    parts.push(painted(lumpy(cone, 0.12, seed + k), '#3f6b44', '#1d3a26'));
  }
  return mergeGeometries(parts.map(ni));
}
function birchGeo(seed) {
  const parts = [painted(new THREE.CylinderGeometry(0.18, 0.3, 8, 7).translate(0, 4, 0), '#e8e4da', '#cfc8ba')];
  [[0, 8.4, 0, 1.7], [0.9, 7.2, 0.3, 1.3], [-0.8, 7.4, -0.2, 1.3], [0.2, 9.6, 0, 1.2]].forEach(([x, y, z, r], k) =>
    parts.push(painted(lumpy(new THREE.IcosahedronGeometry(r, 2), 0.4, seed + k), '#9cbc55', '#4d7a2e').translate(x, y, z)));
  return mergeGeometries(parts.map(ni));
}
function bushGeo(seed) {
  const parts = [[0, 0.7, 0, 1.0], [0.8, 0.55, 0.2, 0.75], [-0.7, 0.55, -0.1, 0.8], [0.1, 0.5, 0.8, 0.7]].map(([x, y, z, r], k) =>
    painted(lumpy(new THREE.IcosahedronGeometry(r, 1), 0.3, seed + k), '#5f8a3c', '#2c4a22').translate(x, y, z));
  return mergeGeometries(parts.map(ni));
}
function rockGeo(seed) {
  const g = lumpy(new THREE.DodecahedronGeometry(1, 1), 0.5, seed).scale(1, 0.6, 0.9);
  return painted(g, '#8d8494', '#5c5562');
}
function grassClumpGeo() {
  const parts = [];
  for (let k = 0; k < 7; k++) {
    const a = k / 7 * Math.PI * 2, h = 0.5 + hash(k, 3) * 0.5;
    const blade = new THREE.BufferGeometry();
    blade.setAttribute('position', new THREE.Float32BufferAttribute([-0.05, 0, 0, 0.05, 0, 0, 0.18 * Math.cos(a), h, 0.18 * Math.sin(a)], 3));
    blade.rotateY(a); blade.computeVertexNormals();
    parts.push(painted(blade, '#9cc25a', '#3f6a2a'));
  }
  return mergeGeometries(parts);
}
function flowerGeo(color) {
  const stem = painted(new THREE.CylinderGeometry(0.02, 0.02, 0.5, 4).translate(0, 0.25, 0), '#4f7a33', '#3f6a2a');
  const head = painted(new THREE.IcosahedronGeometry(0.09, 0), color, color).translate(0, 0.52, 0);
  return mergeGeometries([ni(stem), ni(head)]);
}

function scatter({ count, tries, area, height, keep, scale = [1, 1], tilt = 0, seed = 1 }) {
  const m = []; const d = new THREE.Object3D();
  for (let i = 0; i < tries && m.length < count; i++) {
    const x = area.x + (hash(i, seed) - 0.5) * area.w, z = area.z + (hash(i, seed + 101) - 0.5) * area.d;
    if (!keep(x, z, i)) continue;
    const s = scale[0] + hash(i, seed + 7) * (scale[1] - scale[0]);
    d.position.set(x, height(x, z) - 0.15, z);
    d.rotation.set((hash(i, seed + 3) - 0.5) * tilt, hash(i, seed + 5) * 6.28, (hash(i, seed + 9) - 0.5) * tilt);
    d.scale.set(s, s * (0.85 + hash(i, seed + 11) * 0.35), s);
    d.updateMatrix(); m.push(d.matrix.clone());
  }
  return m;
}
function instanced(geo, matrices, { shadow = true, tint = 0.18, seed = 1, rough = 0.9 } = {}) {
  const mesh = new THREE.InstancedMesh(geo, new THREE.MeshStandardMaterial({ vertexColors: true, roughness: rough, side: THREE.DoubleSide }), Math.max(1, matrices.length));
  const c = new THREE.Color();
  matrices.forEach((mx, i) => { mesh.setMatrixAt(i, mx); const v = 1 - tint / 2 + hash(i, seed) * tint; c.setRGB(v, v * (0.97 + hash(i, seed + 1) * 0.06), v); mesh.setColorAt(i, c); });
  mesh.count = matrices.length; mesh.castShadow = shadow; mesh.receiveShadow = true;
  return mesh;
}

// Build the whole landscape. `clear(x, z, margin)` says whether a spot is free of towns/sets.
export function buildScenery({ scene, height, roads, clear, focus = [], tex }) {
  scene.add(buildGround({ height, roads, tex }));
  const forest = (x, z) => fbm(x / 140 + 3, z / 140) > 0.42;
  const offRoad = (x, z, m) => distToRoads(x, z, roads) > m;
  const big = { x: 0, z: 400, w: 3000, d: 3400 };
  const oaks = [0, 1, 2].map(k => oakGeo(k + 1)), pines = [0, 1].map(k => pineGeo(k + 3)), birch = birchGeo(9);
  const keepTree = (x, z, i) => clear(x, z, 14) && offRoad(x, z, 9) && (forest(x, z) ? hash(i, 77) < 0.97 : hash(i, 78) < 0.2);
  oaks.forEach((g, k) => scene.add(instanced(g, scatter({ count: 2200, tries: 80000, area: big, height, keep: keepTree, scale: [0.8, 1.5], tilt: 0.08, seed: 10 + k }), { seed: k })));
  pines.forEach((g, k) => scene.add(instanced(g, scatter({ count: 2600, tries: 80000, area: big, height, keep: (x, z, i) => keepTree(x, z, i) && fbm(x / 300, z / 300 + 5) > 0.42, scale: [0.8, 1.7], tilt: 0.05, seed: 20 + k }), { seed: 5 + k })));
  scene.add(instanced(birch, scatter({ count: 1200, tries: 50000, area: big, height, keep: keepTree, scale: [0.8, 1.2], tilt: 0.1, seed: 31 }), { seed: 9 }));
  scene.add(instanced(bushGeo(4), scatter({ count: 7000, tries: 90000, area: big, height, keep: (x, z) => clear(x, z, 4) && offRoad(x, z, 4.5) && (forest(x, z) || fbm(x / 40, z / 40) > 0.55), scale: [0.6, 1.6], tilt: 0.1, seed: 41 }), { seed: 12 }));
  scene.add(instanced(rockGeo(5), scatter({ count: 1500, tries: 30000, area: big, height, keep: (x, z) => clear(x, z, 3) && offRoad(x, z, 3.5), scale: [0.3, 2.2], tilt: 0.6, seed: 51 }), { seed: 13, rough: 0.85 }));
  // grass clumps + flowers: dense near the places the camera goes, sparse elsewhere
  const near = (x, z) => focus.some(([fx, fz, r]) => Math.hypot(x - fx, z - fz) < r);
  const clump = grassClumpGeo();
  const gm = []; focus.forEach(([fx, fz, r], k) => gm.push(...scatter({ count: 5000, tries: 9000, area: { x: fx, z: fz, w: r * 2, d: r * 2 }, height, keep: (x, z) => clear(x, z, 1) && offRoad(x, z, 3.2), scale: [0.7, 1.6], tilt: 0.3, seed: 61 + k })));
  scene.add(instanced(clump, gm, { shadow: false, tint: 0.35, seed: 21 }));
  const fm = []; const cols = ['#f4f1e6', '#f6d24a', '#c77dff', '#ff7aa2'];
  cols.forEach((c, k) => {
    const mats = []; focus.forEach(([fx, fz, r], j) => mats.push(...scatter({ count: 700, tries: 6000, area: { x: fx, z: fz, w: r * 2, d: r * 2 }, height, keep: (x, z) => clear(x, z, 1) && offRoad(x, z, 3.5) && fbm(x / 12 + k, z / 12) > 0.56, scale: [0.8, 1.3], tilt: 0.2, seed: 71 + k * 5 + j })));
    scene.add(instanced(flowerGeo(c), mats, { shadow: false, tint: 0.1, seed: 31 + k }));
  });
}
