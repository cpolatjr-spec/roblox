// THE LOCKED LOOK (user, 2026-12-27: "lock the texture in"). Every film uses this file unchanged; see STYLE_GUIDE.md, "Locked look".
//   wear(material, name)      dirt, uneven shine and cloth folds on every surface (faces, hair and glow stay clean)
//   skyEnv(scene, pmrem, key) reflections and fill light come from the film's own sky instead of a grey room
//   realLight({...})          one strong light with dark shadows; multiplies whatever the film's LIGHT and shot set for this frame
//   streetGround({...}, o)    3D paving stones, mud, pebbles, petals and weeds, instead of a flat picture of a street
//   litter(...)               the loose bits on their own, for floors that are not paved
// tools/apply_look.py <film> puts the first three into a film's engine.js. The ground is placed per set by hand.
import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
// own copies, so the file works in films without util.js
function rnd(seed) { let s = seed >>> 0 || 1; return () => ((s = Math.imul(s ^ (s >>> 15), 2246822519) + 0x9e3779b9 >>> 0) / 4294967296); }
const mix = (a, b, k) => a + (b - a) * k, hash = (a, b = 0) => { const x = Math.sin(a * 127.1 + b * 311.7) * 43758.5453; return x - Math.floor(x); };
function vnoise(x, y) { const i = Math.floor(x), j = Math.floor(y), f = x - i, g = y - j, u = f * f * (3 - 2 * f), v = g * g * (3 - 2 * g);
  return mix(mix(hash(i, j), hash(i + 1, j), u), mix(hash(i, j + 1), hash(i + 1, j + 1), u), v); }
const fbm = (x, y) => vnoise(x, y) * 0.55 + vnoise(x * 2.1, y * 2.1) * 0.28 + vnoise(x * 4.3, y * 4.3) * 0.17;
const NOISE = `
float wh(vec3 p){ p=fract(p*.3183099+.1); p*=17.; return fract(p.x*p.y*p.z*(p.x+p.y+p.z)); }
float wn(vec3 x){ vec3 i=floor(x), f=fract(x); f=f*f*(3.-2.*f);
 return mix(mix(mix(wh(i),wh(i+vec3(1,0,0)),f.x),mix(wh(i+vec3(0,1,0)),wh(i+vec3(1,1,0)),f.x),f.y),mix(mix(wh(i+vec3(0,0,1)),wh(i+vec3(1,0,1)),f.x),mix(wh(i+vec3(0,1,1)),wh(i+vec3(1,1,1)),f.x),f.y),f.z); }
float wf(vec3 p){ return .5*wn(p)+.27*wn(p*2.1+3.)+.15*wn(p*4.3+7.)+.08*wn(p*8.7+1.); }
float fold(vec3 p){ vec3 q=p; q.xz+=.55*vec2(wn(p*1.1),wn(p*1.1+9.)); q.y=q.y*.55+.55*abs(q.x)+.3*q.z; float a=1.-abs(2.*wn(vec3(q.x*1.5,q.y*2.6,q.z*1.5))-1.); return a*a*.75+.25*wn(p*2.4); }
`;
const CFG = n => { const k = n.split('_')[0];
  if (['face', 'glow', 'hair', 'streak'].includes(k)) return null;
  if (k === 'skin') return { d: 0.03, b: 0.0004, r: 0.06, f: 0, g: 0 };
  if (k === 'cloth' || k === 'canvas') return { d: 0.22, b: 0.010, r: 0.1, f: 0.07, g: 0 };
  if (k === 'metal' || k === 'gloss') return { d: 0.35, b: 0.006, r: 0.45, f: 0, g: 0 };
  if (k === 'set') return { d: 0.55, b: 0.05, r: 0.5, f: 0, g: 1 };
  return { d: 0.4, b: 0.015, r: 0.35, f: 0, g: 0 }; };
export function wear(m, name) {
  const c = CFG(name); if (!c || m.userData.worn) return m; m.userData.worn = true;
  m.onBeforeCompile = sh => {
    sh.vertexShader = 'varying vec3 vRest; varying float vWy;\n' + sh.vertexShader.replace('#include <begin_vertex>', `#include <begin_vertex>
      { vec4 rp = vec4(position,1.);                 // rest position: the pattern sticks to things that move
      #ifdef USE_INSTANCING
        rp = instanceMatrix*rp;
      #endif
      vRest = rp.xyz; vWy = (modelMatrix*rp).y; }`);
    sh.fragmentShader = 'varying vec3 vRest; varying float vWy;\nfloat wA, wF;\n' + NOISE + `
      vec3 bumpN(vec3 N, float h){ vec3 P=-vViewPosition, X=dFdx(P), Y=dFdy(P); vec3 R1=cross(Y,N), R2=cross(N,X); float det=dot(X,R1); if(abs(det)<1e-9) return N; vec3 g=sign(det)*(dFdx(h)*R1+dFdy(h)*R2); return normalize(abs(det)*N-g); }
      ` .replace('vec3 bumpN', '//BUMP\nvec3 bumpN') + sh.fragmentShader;
    // bumpN needs vViewPosition, which is declared later: move it behind the declarations
    const i = sh.fragmentShader.indexOf('//BUMP'), j = sh.fragmentShader.indexOf('\n', sh.fragmentShader.indexOf('return normalize(abs(det)')) + 1, fn = sh.fragmentShader.slice(i, j);
    sh.fragmentShader = sh.fragmentShader.slice(0, i) + sh.fragmentShader.slice(j);
    sh.fragmentShader = sh.fragmentShader.replace('void main() {', fn + '\nvoid main() {')
      .replace('#include <map_fragment>', `#include <map_fragment>
        float px = max(length(dFdx(vRest)),length(dFdy(vRest))); float near1 = 1.-smoothstep(.04,.16,px);   // fine bumps fade out far away, so they never shimmer
        wA = wf(vRest*${c.g ? '0.9' : '2.2'}); wF = ${c.f ? 'fold(vRest)' : '0.5'};
        diffuseColor.rgb *= mix(1., smoothstep(.2,.72,wA)*1.0+.42, ${c.d.toFixed(2)});
        ${c.f ? 'diffuseColor.rgb *= mix(.80,1.08,smoothstep(.05,.9,wF));' : ''}
        ${c.g ? 'float gr = smoothstep(3.2,0.,vWy+1.6*wA)*step(-.5,vWy); diffuseColor.rgb = mix(diffuseColor.rgb, diffuseColor.rgb*vec3(.5,.42,.36), gr*.6);' : ''}`)
      .replace('#include <roughnessmap_fragment>', `#include <roughnessmap_fragment>
        roughnessFactor = clamp(roughnessFactor + near1*(wf(vRest*3.1+11.)-.5)*${(c.r * 1.6).toFixed(2)}, .08, 1.);`)
      .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
        normal = bumpN(normal, near1*${c.b.toFixed(4)}*wf(vRest*${c.g ? '2.6' : '6.0'})*2. + ${c.f.toFixed(3)}*wF);`);
  };
  m.customProgramCacheKey = () => 'wear' + JSON.stringify(c); return m;
}
// parent: the set's group. o: { half: half width of the paving, z0, z1, stone: [hue, saturation, lightness], petals: colours or null, weeds: colours or null, pebbles: colours or null }
export function streetGround({ parent, tm }, o = {}) {
  o = { half: 7.4, z0: -9, z1: 48, seed: 77, stone: [0.06, 0.03, 0.27], mud: '#8a7460', petals: ['#f4b0c4', '#ffd4e0', '#e88aa8', '#fbe4ea'], weeds: ['#5c7a34', '#7a8a40', '#48602c'], pebbles: ['#8a7a6c', '#6a6058', '#a08c78'], ...o };
  const LEN = o.z1 - o.z0, r = rnd(o.seed), G = new THREE.Group(); parent.add(G); const D = new THREE.Object3D(), col = new THREE.Color();
  // mud between and beside the stones
  const g = new THREE.PlaneGeometry(o.half * 2 + 11, LEN + 3, 260, 600).rotateX(-Math.PI / 2), p = g.attributes.position, uv = g.attributes.uv;
  for (let i = 0; i < p.count; i++) { const x = p.getX(i), z = p.getZ(i); p.setY(i, 0.02 + 0.10 * fbm(x * 0.9 + 40, z * 0.9 + 40) + 0.05 * fbm(x * 4 + 9, z * 4 + 90)); uv.setXY(i, x, z); }
  g.computeVertexNormals(); const mud = tm('dirt', o.mud); const gm = new THREE.Mesh(g, mud); gm.position.z = (o.z0 + o.z1) / 2; gm.receiveShadow = true; G.add(gm);
  // stones: four worn shapes, each set at its own height and tilt
  const L = [[], [], [], []]; let z = o.z0;
  while (z < o.z1) { const h = 0.85 + r() * 0.35; let x = -o.half - 0.2 - r() * 0.9; while (x < o.half) { const w = 1.0 + r() * 0.95; if (r() > 0.025) L[Math.floor(r() * 4)].push([x + w / 2, z + h / 2, w - 0.12, h - 0.12]); x += w; } z += h; }
  L.forEach((list, k) => {
    const s = new RoundedBoxGeometry(1, 0.42, 1, 6, 0.12), q = s.attributes.position;
    for (let i = 0; i < q.count; i++) { const x = q.getX(i), y = q.getY(i), zz = q.getZ(i), n = fbm(x * 3 + k * 13 + 50, zz * 3 + y * 2 + 50) - 0.5; q.setXYZ(i, x * (1 + n * 0.12), y + (y > 0 ? n * 0.13 : 0), zz * (1 + n * 0.12)); }
    s.computeVertexNormals(); const m = tm('rock', '#ffffff'); m.normalScale.setScalar(1.3);
    const im = new THREE.InstancedMesh(s, m, list.length); im.castShadow = im.receiveShadow = true;
    list.forEach(([x, zz, w, h], i) => { D.position.set(x, -0.04 + r() * 0.07, zz); D.rotation.set((r() - 0.5) * 0.05, (r() - 0.5) * 0.06, (r() - 0.5) * 0.05); D.scale.set(w, 1, h); D.updateMatrix(); im.setMatrixAt(i, D.matrix); im.setColorAt(i, col.setHSL(o.stone[0] + r() * 0.05, o.stone[1] + r() * 0.07, o.stone[2] + r() * 0.20)); });
    G.add(im); });
  litter({ parent: G, r }, { ...o, y: 0.17 }); return G;
}
// loose bits lying on a floor at height y
export function litter({ parent, r = rnd(5) }, o) {
  const D = new THREE.Object3D(), col = new THREE.Color(), W = o.half * 2 + 1.6, L = o.z1 - o.z0 - 10, k = W * L / 780, z = () => o.z0 + 1 + r() * L, y = o.y ?? 0.02;
  const scatter = (geo, mat, n, f, cs) => { const im = new THREE.InstancedMesh(geo, mat, n); im.receiveShadow = im.castShadow = true; for (let i = 0; i < n; i++) { f(i); D.updateMatrix(); im.setMatrixAt(i, D.matrix); im.setColorAt(i, col.set(cs[Math.floor(r() * cs.length)]).multiplyScalar(0.75 + r() * 0.4)); } parent.add(im); };
  const peb = new THREE.IcosahedronGeometry(1, 2); { const q = peb.attributes.position; for (let i = 0; i < q.count; i++) { const n = 0.8 + 0.4 * fbm(q.getX(i) * 2 + 9, q.getY(i) * 2 + q.getZ(i) + 9); q.setXYZ(i, q.getX(i) * n, q.getY(i) * n * 0.65, q.getZ(i) * n); } peb.computeVertexNormals(); }
  const pm = new THREE.MeshStandardMaterial({ roughness: 0.85 }); wear(pm, 'pebble');
  if (o.pebbles) scatter(peb, pm, Math.round(900 * k), () => { const s = 0.03 + r() ** 3 * 0.16; D.position.set((r() - 0.5) * W, y + s * 0.3, z()); D.rotation.set(r() * 6, r() * 6, r() * 6); D.scale.setScalar(s); }, o.pebbles);
  // fallen blossom: curled petals lying on the stones
  const pet = new THREE.PlaneGeometry(0.26, 0.18, 6, 4).rotateX(-Math.PI / 2); { const q = pet.attributes.position; for (let i = 0; i < q.count; i++) { const x = q.getX(i), zz = q.getZ(i); q.setY(i, x * x * 2.6 + zz * zz * 2.2); q.setZ(i, zz * (1 - Math.abs(x) * 3)); } pet.computeVertexNormals(); }
  const ptm = new THREE.MeshStandardMaterial({ roughness: 0.7, side: THREE.DoubleSide });
  if (o.petals) scatter(pet, ptm, Math.round(1500 * k), () => { D.position.set((r() - 0.5) * W, y + 0.04 + r() * 0.04, z()); D.rotation.set((r() - 0.5) * 0.8, r() * 6, (r() - 0.5) * 0.8); D.scale.setScalar(0.6 + r() * 0.7); }, o.petals);
  const gm2 = new THREE.MeshStandardMaterial({ roughness: 0.8, side: THREE.DoubleSide });      // weeds in the joints
  const bl = new THREE.ConeGeometry(0.022, 0.5, 3).translate(0, 0.24, 0);
  if (o.weeds) scatter(bl, gm2, Math.round(2600 * k), i => { const e = i % 13 === 0 || i === 0; if (e) scatter.c = [(r() < 0.75 ? (r() < 0.5 ? -1 : 1) * (o.half * 0.76 + r() * 2.6) : (r() - 0.5) * o.half * 1.5), z()]; D.position.set(scatter.c[0] + (r() - 0.5) * 0.3, y - 0.09, scatter.c[1] + (r() - 0.5) * 0.3); D.rotation.set((r() - 0.5) * 1.1, r() * 6, (r() - 0.5) * 1.1); D.scale.setScalar(0.6 + r() * 0.8); }, o.weeds);
}
const envs = {};
export function skyEnv(scene, pmrem, key) {
  if (envs[key] === undefined) { let sky; scene.traverse(o => { if (o.userData.sky) sky = o; });
    if (!sky) { console.warn('look.js: no mesh with userData.sky, the old grey light stays'); envs[key] = null; }
    else { const par = sky.parent, p = sky.position.clone(), s = new THREE.Scene(); sky.position.set(0, 0, 0); s.add(sky); envs[key] = pmrem.fromScene(s, 0.02, 0.1, 2000).texture; sky.position.copy(p); par.add(sky); } }
  return envs[key];
}
// Call right before composer.render(), after the engine has set this frame's lights. outside = false: rooms and dark stages (no sun).
// a little more haze than the film's own fog, so far things go softer
const thicken = f => { if (f.density !== f.lk) f.base = f.density; f.density = f.lk = f.base * 1.5; };      // some engines set the fog once, others every frame
// how much darker this sky is than the dusk the look was approved in (1 = as bright or brighter, up to 4): faces stay readable at night
const lum = c => c.r * 0.21 + c.g * 0.72 + c.b * 0.07;
function darkness(scene) { let u; scene.traverse(o => { if (o.userData.sky) u = o.material?.uniforms; }); if (!u?.mid || !u.hor || !u.top) return 1;
  return Math.min(4, Math.max(1, 0.18 / Math.max(0.01, lum(u.top.value) * 0.25 + lum(u.mid.value) * 0.5 + lum(u.hor.value) * 0.25))); }
let room = null; const white = new THREE.Color('#fff');
export function realLight({ scene, pmrem, sky, outside, hemi, sun, rim, keyL, gtao, grade, renderer, bloom }) {
  room ??= scene.environment;
  gtao.enabled = true; gtao.blendIntensity = 0.95; const u = grade.uniforms; u.sat.value *= 0.95; u.amount.value *= 0.7; u.sharpen.value = 0.25;
  const env = outside ? skyEnv(scene, pmrem, sky) : null; scene.environment = env || room;
  if (!outside) { hemi.intensity *= 0.6; rim.intensity *= 1.1; return; }
  const dk = darkness(scene), n = (dk - 1) / 3, key = keyL.intensity;
  hemi.intensity *= 0.42 + 0.4 * n; hemi.color.lerp(white, 0.4); if (env) scene.environmentIntensity *= 3 * dk;
  sun.intensity *= 2.2; sun.color.lerp(white, 0.35); rim.intensity *= 1.1; keyL.intensity = Math.max(key * (0.56 + 0.7 * n), Math.min(key, 2.8));
  thicken(scene.fog); renderer.toneMappingExposure *= 0.88; bloom.threshold *= 0.6;
}
