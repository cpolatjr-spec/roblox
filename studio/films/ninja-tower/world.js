// The world of the ninja tower: town, tower, terrace, four halls, Mom's house, the crowd, the golden dragon, chains, weapons, snow and rain.
import * as THREE from 'three';
import { v3, lerp, clamp01, ss, hash, SETX } from './util.js';
import { buildSky, SKY } from './sky.js';
import { makeKit } from './kit.js';
import { buildTown } from './town.js';
import { buildHalls } from './halls.js';
import { buildCrowd } from './crowd.js';
import { buildDragon } from './dragon.js';
import { buildChains } from './chain.js';
const PI = Math.PI;

export function buildWorld({ scene, tm, std, TEX, glowTex, softTex, loaded, prep }) {
  const K = makeKit({ tm, std, glowTex, softTex }), { M, mesh, cyl, ball, cone, rb, tor, lathe, glow, lampL, Col } = K, sky = buildSky(scene), items = {};
  // ---------------- things people hold ----------------
  const props = loaded.nj_props.scene; prep(props); props.updateMatrixWorld(true);
  const add = (name, o) => { const G = new THREE.Group(); G.add(o); G.visible = false; G.traverse(q => { q.frustumCulled = false; }); scene.add(G); items[name] = G; return G; };
  const node = n => { let r = null; props.traverse(o => { if (!r && (o.name === n || o.name.replace(/[_.]?\d+$/, '') === n)) r = o; }); if (!r) throw new Error('no prop ' + n); const c = r.clone(true); c.position.set(0, 0, 0); return c; };
  for (const [k, n] of [['broom', 'Broom'], ['broomS', 'Broom'], ['umb', 'Umbrella'], ['umbS', 'UmbrellaShut'], ['lan', 'Lantern'], ['sword', 'Sword'], ['stick', 'Stick'], ['half', 'StickHalf'], ['tip', 'StickTip'], ['lunch', 'Lunch'], ['hat', 'Hat'], ['sand', 'Sandals']]) add(k, node(n));
  items.broomS.traverse(o => { if (o.isMesh) o.material = M.gold; });
  const lanSp = glow(items.lan, '#c070ff', 7, 0.6, 0, 0, 0.6), lanLt = lampL(items.lan, '#c080ff', 60, 0, 0, 0.8, 22), swSp = glow(items.sword, '#7ae0ff', 9, 0.45, 0, 1.8, 0), swLt = lampL(items.sword, '#7ad8ff', 40, 0, 2, 0, 16);
  { const P = new THREE.Group(), b = std('#7a8098', { roughness: 0.6 }), n = std('#3a7a6a', { roughness: 0.3, metalness: 0.4 }), w = std('#5a6078'), bk = std('#e8a860'); mesh(ball(0.36, 18, 14).scale(0.85, 0.82, 1.35), b, P, 0, 0.42, 0); mesh(ball(0.24, 16, 12).scale(1, 1.2, 1), n, P, 0, 0.74, 0.32); for (const s of [-1, 1]) { mesh(ball(0.3, 14, 10).scale(0.3, 0.6, 1.25), w, P, s * 0.27, 0.46, -0.08); mesh(ball(0.055, 10, 8), std('#ffb040', { roughness: 0.2 }), P, s * 0.16, 1.02, 0.52); mesh(ball(0.03, 8, 6), M.ink, P, s * 0.19, 1.02, 0.555); mesh(cyl(0.03, 0.25, 6), bk, P, s * 0.12, 0.1, 0); mesh(rb(0.18, 0.04, 0.24, 0.015), bk, P, s * 0.12, 0.02, 0.05); } mesh(rb(0.3, 0.07, 0.7, 0.03), w, P, 0, 0.40, -0.66).rotation.x = 0.25; const H = new THREE.Group(); mesh(ball(0.21, 16, 12), b, H, 0, 1.02, 0.45); mesh(cone(0.06, 0.2, 8).rotateX(PI / 2), M.ink, H, 0, 0.98, 0.72); P.add(H); P.userData.H = H; P.scale.setScalar(1.25); const G = add('pigeon', P); G.userData.H = H; }
  add('bowl', (() => { const C = new Col(); C.add(M.lacq, lathe([[0, 0], [0.35, 0], [0.4, 0.12], [0.72, 0.45], [0.8, 0.8], [0.74, 0.8], [0.6, 0.45], [0, 0.4]], 22)); C.add(M.straw, lathe([[0, 0.62], [0.5, 0.58], [0.7, 0.55]], 18)); C.add(M.leaf, tor(0.2, 0.06, 6, 12).rotateX(PI / 2), 0.2, 0.72, 0.1); C.add(M.cloth, ball(0.2, 10, 8).scale(1, 0.5, 1), -0.24, 0.68, 0); const G = new THREE.Group(); C.build(G); return G; })());
  add('pot', (() => { const C = new Col(); C.add(M.iron, lathe([[0, 0], [0.9, 0], [1.25, 0.4], [1.3, 1.6], [1.4, 1.7], [1.2, 1.7], [1.15, 0.4], [0, 0.2]], 28)); C.add(M.leaf, cyl(1.15, 0.06, 28), 0, 1.45, 0); C.add(M.stoneDk, rb(3.4, 1.8, 3.4, 0.15), 0, -0.95, 0); C.add(M.lamp, rb(1.8, 0.9, 0.2, 0.05), 0, -0.9, -1.7); for (let k = 0; k < 9; k++) C.add(M.leaf, ball(0.3, 8, 6).scale(1, 0.45, 1), Math.sin(k * 2.4) * 0.8, 1.52, Math.cos(k * 2.4) * 0.8); const G = new THREE.Group(); C.build(G); return G; })());
  add('cup', (() => { const G = new THREE.Group(); mesh(lathe([[0, 0], [0.2, 0], [0.32, 0.42], [0.26, 0.42], [0.18, 0.1], [0, 0.08]], 18), M.claB, G); return G; })());

  const town = buildTown(K, { scene, std, tm, glowTex }), halls = buildHalls(K, { scene, std, tm, glowTex, items }), crowd = buildCrowd({ scene });
  const dragon = buildDragon({ scene, headModel: loaded.dragonhead.scene, glowTex }), chains = buildChains({ scene, glowTex });

  // ---------------- snow: soft flakes in a box that travels with the camera ----------------
  const NS = 2600, sG = new THREE.BufferGeometry(); sG.setAttribute('position', new THREE.Float32BufferAttribute(Float32Array.from({ length: NS * 3 }, (_, i) => hash(i, 7)), 3)); const sU = { t: { value: 0 }, map: { value: softTex }, H: { value: 1920 }, o: { value: v3() }, w: { value: v3(1, 1, 1) }, n: { value: 1 }, c: { value: new THREE.Color('#eef4ff') } };
  const snow = new THREE.Points(sG, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, fog: false, uniforms: sU, vertexShader: `uniform float t, H, n; uniform vec3 o, w; varying float a; void main(){ vec3 b = vec3(56., 34., 56.), h = position; vec3 p = h * b + vec3(w.x * t * (3. + 3. * h.z) + 1.2 * sin(t * .9 + h.y * 40.), -t * w.y * (2.2 + 2.2 * h.x), w.z * t * (2. + 2. * h.y) + sin(t * .7 + h.x * 50.)); p = mod(p - o + b * .5, b) - b * .5; vec3 e = abs(p) / (b * .5); vec4 q = viewMatrix * vec4(o + p, 1.); float d = max(.1, -q.z); a = smoothstep(4., 9., d) * (1. - smoothstep(.8, 1., max(e.x, max(e.y, e.z)))) * step(fract(h.x * 91.7 + h.z * 13.1), n); gl_Position = projectionMatrix * q; gl_PointSize = clamp((.13 + .17 * h.z) * H * projectionMatrix[1][1] * .5 / d, 1., H * .02); }`, fragmentShader: 'uniform sampler2D map; uniform vec3 c; varying float a; void main(){ float k = texture2D(map, gl_PointCoord).a; gl_FragColor = vec4(c, k * a * .9); }' })); snow.frustumCulled = false; scene.add(snow);
  // ---------------- rain that turns into needles of ice ----------------
  const NR = 1500, nG = new THREE.ConeGeometry(1, 1, 5).toNonIndexed(), nM = new THREE.MeshPhysicalMaterial({ color: '#bfe6ff', emissive: '#4ab0ff', emissiveIntensity: 0.7, roughness: 0.1, clearcoat: 1, flatShading: true }), needles = new THREE.InstancedMesh(nG, nM, NR); needles.frustumCulled = false; scene.add(needles); const d = new THREE.Object3D(), UP = v3(0, -1, 0), dv = v3();
  // S.rain = { c: centre, b: box, k: 0 drops .. 1 needles, n, dir, sp, T: own clock, stop: y of the floor }
  function updRain(t, S) { const R = S.rain; needles.visible = !!R; if (!R) return; const n = Math.min(NR, R.n || 700), T = R.T ?? t, b = R.b || [30, 18, 36], sp = R.sp ?? 26; dv.set(...(R.dir || [0, -1, 0])).normalize(); d.quaternion.setFromUnitVectors(UP, dv); for (let i = 0; i < n; i++) { const h = [hash(i, 1), hash(i, 2), hash(i, 3)], s = sp * (0.7 + 0.6 * hash(i, 4)); const w = (v, B) => ((v % B) + B) % B - B / 2; const x = w(h[0] * b[0] + dv.x * s * T, b[0]), y = w(h[1] * b[1] + dv.y * s * T, b[1]), z = w(h[2] * b[2] + dv.z * s * T, b[2]); const e = Math.min(1, 6 * (0.5 - Math.abs(y) / b[1]), 6 * (0.5 - Math.abs(x) / b[0]), 6 * (0.5 - Math.abs(z) / b[2])); const k = clamp01((R.k || 0) * 1.6 - 0.6 * hash(i, 5)); d.position.set(R.c[0] + x, R.c[1] + y, R.c[2] + z); if (R.skip && R.skip(d.position)) { d.scale.setScalar(0.0001); } else d.scale.set(lerp(0.022, 0.10, k) * e, Math.max(0.0001, lerp(0.75, 1.5, k) * e), lerp(0.022, 0.10, k) * e); d.updateMatrix(); needles.setMatrixAt(i, d.matrix); } needles.count = n; needles.instanceMatrix.needsUpdate = true; nM.emissiveIntensity = lerp(0.35, 0.8, R.k || 0); }

  // before the actors' camera guards run: which set is shown, where hands and props are
  const tv = v3(); let dragonHead = null;
  function pre(t, S) { town.T.visible = S.set === 'town' || S.set === 'top'; if (town.T.visible) town.update(t, S); halls.update(t, S); dragonHead = dragon.update(t, S.dragon, SETX[S.set] || 0); town.T.updateMatrixWorld(true); }
  function update(t, S, camera) { K.T_.value = t; const k = SKY[S.sky] || SKY.day; sky.o.position.copy(camera.position); for (const n of ['top', 'mid', 'hor', 'cloud', 'sunc']) sky.U[n].value.set(k[n]); sky.U.sun.value.set(...k.sun); for (const n of ['stars', 'cl', 'moon', 'aur']) sky.U[n].value = k[n]; if (S.cl !== undefined) sky.U.cl.value = S.cl; sky.U.t.value = t;
    K.updLan(t); const wn = S.win ?? (['storm', 'night', 'shopN', 'homeN'].includes(S.sky) ? 1.0 : 0.62); M.win.emissiveIntensity = wn; lanLt.intensity = 60 * (S.lanK ?? 1); lanSp.material.opacity = 0.6 * (S.lanK ?? 1); swLt.intensity = 40 * (S.swK ?? 1); swSp.material.opacity = 0.45 * (S.swK ?? 1); void swSp;
    const p = items.pigeon.userData.H; p.rotation.y = 0.5 * Math.round(Math.sin(t * 1.3)) * ss(0, 0.3, Math.abs(Math.sin(t * 1.3))); p.position.z = 0.07 * Math.max(0, Math.sin(t * 7));
    const out = ['town', 'top', 'home'].includes(S.set) || (S.set === 'f1' && S.snow); snow.visible = out && (S.snow ?? 1) > 0; if (snow.visible) { sU.t.value = S.snowT ?? t; sU.o.value.copy(camera.position); sU.H.value = camera.userData.H || 1920; sU.n.value = Math.min(1, 0.55 * (S.snow ?? 1)); sU.w.value.set(...(S.wind || [0.35, 1, -0.15])); }
    crowd.update(t, S); chains.update(t, S); updRain(t, S); void tv; void TEX; }
  return { items, pre, update, town, halls, dragon, K, dragonHead: () => dragonHead, hands: town.hands };
}
