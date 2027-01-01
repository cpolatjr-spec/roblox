// The Bull and the goat. Every pose is set from scratch each frame, from t and S only.
//   S.bull = { p, ry, s = 6.2, run 0..1 (gallop), walk 0..1, rate, head: [yaw, pitch, roll], neck: pitch, jaw 0..1, rear (radians), pitch, roll, crouch, fire = horn flames, ember, stone 0..1 (sunlight
//              has turned him to stone up to here, front to back), kick: [FL, FR, BL, BR] extra leg angles, eye = strength of the eyes, irons = glow of the horseshoes }
//   S.goat = { p, ry, s = 1.2, walk, look: [yaw, pitch, roll], chew 0..1, crazy 0..1 (each eye goes its own way), hop }
import * as THREE from 'three';
import * as SkeletonUtils from 'three/addons/utils/SkeletonUtils.js';
import { dressBeast } from './beast.js';
import { NOISE } from './fx.js';
import { hash, lerp } from './util.js';
const PI = Math.PI;

export function buildBeasts({ parent, loaded, glowTex }) {
  const grab = o => { const m = {}; o.traverse(q => { if (q.name) { m[q.name] = q; q.userData.q0 = q.quaternion.clone(); q.userData.p0 = q.position.clone(); } }); return m; };
  const E = new THREE.Euler(), Q = new THREE.Quaternion(), turn = (o, x = 0, y = 0, z = 0) => o && o.quaternion.copy(o.userData.q0).multiply(Q.setFromEuler(E.set(x, y, z, 'YXZ')));

  // ---------------- the Bull ----------------
  const src = SkeletonUtils.clone(loaded.mz_bull.scene), B = grab(src), root = new THREE.Group(), piv = new THREE.Group(); src.position.z = 1.5; piv.position.z = -1.5; piv.add(src); root.add(piv); parent.add(root);
  const D = dressBeast(src, { eye: '#ff3a10', emberCol: '#ff5a14', ember: 3 });
  const uSt = { value: 0 }, uInv = { value: new THREE.Matrix4() }, uT = { value: 0 }, irons = [], eyes = [];
  src.traverse(o => { if (!o.isMesh) return; o.frustumCulled = false; const m = o.material, n = m.name;
    if (n === 'iron_shoe') { m.color.set('#5a0a04'); m.vertexColors = false; m.emissive.set('#ff1c04'); m.emissiveIntensity = 2.6; m.roughness = 0.4; irons.push(m); }
    if (n === 'beast_fur') { m.roughness = 0.62; m.clearcoat = 0.18; m.clearcoatRoughness = 0.5; }
    if (n === 'metal_ring') { m.metalness = 1; m.roughness = 0.35; m.color.set('#9a9098'); m.vertexColors = false; }
    if (n.startsWith('eye')) eyes.push(m);
    if (n === 'horn_bull') m.color.set('#7a6458');
    const horn = n === 'horn_bull', prev = m.onBeforeCompile;
    m.onBeforeCompile = sh => { prev?.call(m, sh); Object.assign(sh.uniforms, { uSt, uInv, uTT: uT });
      sh.vertexShader = sh.vertexShader.replace('void main() {', 'uniform mat4 uInv; varying vec3 vBp; varying float vHy;\nvoid main() {').replace('#include <project_vertex>', '#include <project_vertex>\n vBp = (uInv * modelMatrix * vec4(transformed, 1.)).xyz; vHy = position.y;');
      sh.fragmentShader = sh.fragmentShader.replace('void main() {', `uniform float uSt, uTT; varying vec3 vBp; varying float vHy; ${NOISE}\nvoid main() {`)
        .replace('#include <color_fragment>', `#include <color_fragment>\n float sf = uSt * 7.4 - 3.4; float sn = n3(vBp * 2.1) * .7 + n3(vBp * 7.) * .3; float stK = uSt <= 0. ? 0. : 1. - smoothstep(sf - .18, sf, 3.9 - vBp.z - 1.2 + (sn - .5) * .9);\n vec3 stC = vec3(.40, .385, .37) * (.62 + .60 * sn) * (.70 + .55 * smoothstep(.0, .10, dot(diffuseColor.rgb, vec3(.33)))); diffuseColor.rgb = mix(diffuseColor.rgb, stC, stK);`)
        .replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\n roughnessFactor = mix(roughnessFactor, .95, stK);')
        .replace('#include <lights_physical_fragment>', '#include <lights_physical_fragment>\n #ifdef USE_CLEARCOAT\n material.clearcoat *= 1. - stK;\n #endif')
        .replace('#include <lights_fragment_begin>', `${horn ? ' { float hk = smoothstep(.75, 1.75, vHy + .25 * (n3(vBp * 6. + vec3(0., -uTT * 3., 0.)) - .5)); totalEmissiveRadiance += vec3(1.9, .42, .05) * hk; }\n' : ''} totalEmissiveRadiance *= 1. - stK; if (uSt > 0. && uSt < 1.) { float rd = 3.9 - vBp.z - 1.2 + (sn - .5) * .9 - sf; totalEmissiveRadiance += vec3(3.2, 2.3, 1.0) * (1. - smoothstep(0., .16, abs(rd))); }\n#include <lights_fragment_begin>`); };
    m.customProgramCacheKey = () => 'bull' + n; m.needsUpdate = true; });
  const spr = (c, s) => { const o = new THREE.Sprite(new THREE.SpriteMaterial({ map: glowTex, color: c, transparent: true, opacity: 0.6, depthWrite: false, blending: THREE.AdditiveBlending, fog: false })); o.scale.setScalar(s); return o; };
  const eyeG = [1, -1].map(s => { const o = spr('#ff4a18', 0.8); o.position.set(0.47 * s, 0.20, 0.92); B.BullHead.add(o); return o; });
  const TIP = [[1.86, 1.72, 1.02, 1], [1.92, 1.30, 0.76, 0.85], [1.72, 0.92, 0.50, 0.6]], hornL = new THREE.PointLight('#ff7a28', 0, 90, 1.3); parent.add(hornL);
  const ironG = ['FL', 'FR', 'BL', 'BR'].map(k => { const o = spr('#ff3a10', 1.5); const h = B['BullIron' + k]; o.position.copy(h.position).add(new THREE.Vector3(0, 0, 0)); h.add(o); o.position.set(0, 0, 0); return o; });
  const w3 = new THREE.Vector3();
  function bull(t, S) {
    const o = S.bull; root.visible = !!o; hornL.intensity = 0; if (!o) return;
    const s = o.s || 6.2, run = o.run || 0, wk = o.walk || 0, stone = o.stone || 0, live = 1 - Math.min(1, stone * 1.2), T = stone > 0 ? (o.tS ?? t) : t, r = (o.rate || (run ? 11 : 4.2)) * T, br = Math.sin(T * 2.1) * live;
    const hd = o.head || [0, 0, 0], bob = run * (0.20 * Math.sin(r * 1 + 0.6)) + wk * 0.05 * Math.abs(Math.sin(r));
    root.position.set(o.p[0], o.p[1] + (bob - (o.crouch || 0) * 0.45) * s, o.p[2]); root.rotation.set(0, o.ry || 0, o.roll || 0, 'YXZ'); root.scale.setScalar(s);
    piv.rotation.set(-(o.rear || 0) + (o.pitch || 0) + run * 0.10 * Math.sin(r), 0, 0);
    turn(B.BullNeck, (o.neck || 0) + run * 0.16 * Math.sin(r + 1.2) + br * 0.02 + wk * 0.05 * Math.sin(r * 2), hd[0] * 0.5, 0); turn(B.BullHead, hd[1] - run * 0.08 * Math.sin(r + 1.2) + br * 0.02, hd[0] * 0.6, hd[2] || 0); turn(B.BullJaw, 0.55 * (o.jaw || 0));
    B.BullTail.visible = stone < 0.5; turn(B.BullTail, -0.15 - run * 0.9 + 0.12 * Math.sin(T * 3), 0, 0.35 * Math.sin(T * 2.6) * live);
    const K = o.kick || [0, 0, 0, 0], cr = o.crouch || 0, gait = [[0, 0.5], [0.9, 0.5], [3.3, 0.45], [4.1, 0.45]], wg = [0, PI, PI * 1.5, PI * 0.5];
    ['FL', 'FR', 'BL', 'BR'].forEach((k, i) => { const ph = r + gait[i][0], f = i < 2, a = run * 0.85 * Math.sin(ph) + wk * 0.38 * Math.sin(r + wg[i]) + K[i] - cr * (f ? 0.55 : -0.25), lift = run * Math.max(0, Math.cos(ph)) * 1.25 + wk * Math.max(0, Math.cos(r + wg[i])) * 0.8 + Math.max(0, -K[i]) * 0.9 + cr * (f ? 1.1 : -0.4); turn(B['BullLeg' + k], a); turn(B['BullShin' + k], f ? lift : lift * 0.85); });
    uT.value = t; uSt.value = stone; D.ember.value = (o.ember ?? 2.4) * (0.85 + 0.25 * Math.sin(t * 3)) ; irons.forEach(m => { m.emissiveIntensity = 1.25 * (o.irons ?? 1) * live; }); eyes.forEach(m => { m.emissiveIntensity = 2.6 * (o.eye ?? 1) * live; });
    eyeG.forEach(e => { e.material.opacity = 0.7 * (o.eye ?? 1) * live; }); ironG.forEach(e => { e.material.opacity = 0.28 * (o.irons ?? 1) * live; e.scale.setScalar(1.1); });
    root.updateMatrixWorld(true); uInv.value.copy(root.matrixWorld).invert();
    const F = (o.fire ?? 1) * live; if (F > 0.02) { S.burn ??= []; for (const [x, y, z, k] of TIP) for (const q of [1, -1]) { B.BullHead.localToWorld(w3.set(x * q, y, z)); S.burn.push({ p: w3.toArray(), s: 0.24 * s * k * F, h: 0.95 * s * k * F, n: Math.round(26 * k) }); }
      B.BullHead.localToWorld(w3.set(0, 1.9, 1.0)); hornL.position.copy(w3); hornL.intensity = 170 * F * (s / 6) * (0.9 + 0.1 * Math.sin(t * 21)); }
  }

  // ---------------- the goat: gold eyes with a flat bar for a pupil ----------------
  const gs = SkeletonUtils.clone(loaded.mz_goat.scene), G = grab(gs), gr = new THREE.Group(); gr.add(gs); parent.add(gr); dressBeast(gs, { ember: 0 });
  const cv = document.createElement('canvas'); cv.width = cv.height = 512; { const g = cv.getContext('2d'); g.fillStyle = '#f6efe2'; g.fillRect(0, 0, 512, 512); const q = g.createRadialGradient(256, 256, 30, 256, 256, 150); q.addColorStop(0, '#ffd860'); q.addColorStop(0.8, '#d8942a'); q.addColorStop(1, '#6a3a10'); g.fillStyle = q; g.beginPath(); g.arc(256, 256, 146, 0, 7); g.fill(); g.fillStyle = '#0c0808'; g.beginPath(); g.roundRect(150, 222, 212, 68, 30); g.fill(); g.fillStyle = '#fff'; g.beginPath(); g.ellipse(212, 196, 28, 32, 0, 0, 7); g.fill(); }
  const gt = new THREE.CanvasTexture(cv); gt.colorSpace = THREE.SRGBColorSpace; gt.flipY = false;
  gs.traverse(o => { if (!o.isMesh) return; o.frustumCulled = false; const n = o.material.name; if (n.startsWith('eye')) o.material = new THREE.MeshPhysicalMaterial({ map: gt, roughness: 0.05, clearcoat: 1 }); else if (n === 'beast_fur') { o.material.roughness = 0.88; o.material.clearcoat = 0; } else if (n === 'metal_bell') { o.material.metalness = 1; o.material.roughness = 0.3; o.material.color.set('#e8b04a'); o.material.vertexColors = false; } });
  function goat(t, S) {
    const o = S.goat; gr.visible = !!o; if (!o) return; const w = o.walk || 0, r = t * 9, lk = o.look || [0, 0, 0]; gr.position.set(o.p[0], (o.p[1] || 0) + (o.hop || 0) + 0.06 * w * Math.abs(Math.sin(r)), o.p[2]); gr.rotation.set(0, o.ry || 0, 0); gr.scale.setScalar(o.s || 1.2);
    turn(G.GoatHead, lk[1] + 0.04 * Math.sin(t * 1.7), lk[0], (lk[2] || 0)); turn(G.GoatJaw, 0.16 * (o.chew ?? 1) * (0.5 + 0.5 * Math.sin(t * 9)), 0.12 * (o.chew ?? 1) * Math.sin(t * 4.5), 0); turn(G.GoatBell, 0.2 * Math.sin(t * 5) * (0.3 + w));
    [['FL', 0], ['FR', PI], ['BL', PI], ['BR', 0]].forEach(([k, p]) => turn(G['GoatLeg' + k], 0.55 * w * Math.sin(r + p) + (o.legs ? o.legs * (k[0] === 'F' ? -1 : 1) : 0)));
    const c = o.crazy || 0; for (const e of [G.GoatEyeL, G.GoatEyeR]) if (!e.userData.c) { const m = e.isMesh ? e : e.children.find(q => q.isMesh); m.geometry.computeBoundingBox(); e.userData.c = m.geometry.boundingBox.getCenter(new THREE.Vector3()); e.userData.p0 = e.position.clone(); } turn(G.GoatEyeL, c * (0.15 + 0.4 * Math.sin(t * 2.3)), -c * 0.45, 0); turn(G.GoatEyeR, c * (-0.15 - 0.4 * Math.cos(t * 1.7)), c * 0.35, 0); for (const e of [G.GoatEyeL, G.GoatEyeR]) e.position.copy(e.userData.p0).add(e.userData.c).sub(w3.copy(e.userData.c).applyQuaternion(e.quaternion));
  }
  void hash; void lerp;
  return { update(t, S) { bull(t, S); goat(t, S); }, bullHead: B.BullHead, bullRoot: root };
}
