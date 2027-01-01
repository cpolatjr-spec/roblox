// The Stone Emperor (blender/build_emperor.py): marble as big as a hill, with light moving in his cracks. Every pose is set from scratch each frame.
//   S.emp = { p, ry, s, pose, look: [yaw, pitch], roll, jaw 0..1, grin -1..1, lid 0..1, brow (+ worried, - angry), curl: [L, R] or a number, thumb: [L, R] (0 = sticks out, 1 = folded),
//             bend (how far the right thumb is bent back), glow 0..3 (light in the cracks), gc: [colour, colour, colour], walk, shake, tilt: [x, z], at: { n, o, p }, face: false }
// Points: pt('GHead', [side, up, forward]) in sculpt space (units of the model).
import * as THREE from 'three';
import * as SkeletonUtils from 'three/addons/utils/SkeletonUtils.js';
import { dressBeast } from './beast.js';
import { lerp, clamp01, v3, rnd, ss, EMP, ES } from './util.js';
import { GPOSE, full } from './poses.js';
import { NOISE } from './fx.js';
const PI = Math.PI, K = 1.9;
export const headAt = (x, y, z) => [x * K, y * K + 4.72, z * K + 0.18];

function eyeTex(glow) {                                                       // a dark hollow with a burning golden ring
  const c = document.createElement('canvas'); c.width = c.height = 1024; const g = c.getContext('2d'), m = 512, r = rnd(5), R = 190, P = 58;
  g.fillStyle = glow ? '#000' : '#2a2624'; g.fillRect(0, 0, 1024, 1024); g.lineCap = 'round';
  const q = g.createRadialGradient(m, m, P, m, m, R + 40); q.addColorStop(0, '#fff2b0'); q.addColorStop(0.35, '#ffc23a'); q.addColorStop(0.75, '#d8701a'); q.addColorStop(1, glow ? '#000' : '#2a2624'); g.fillStyle = q; g.beginPath(); g.arc(m, m, R + 40, 0, 7); g.fill();
  for (let i = 0; i < 180; i++) { const a = i / 180 * 6.283 + r() * 0.03; g.strokeStyle = r() < 0.5 ? 'rgba(255,244,190,.55)' : 'rgba(120,50,10,.6)'; g.lineWidth = 2 + 3 * r(); g.beginPath(); g.moveTo(m + Math.cos(a) * (P + 8), m + Math.sin(a) * (P + 8)); g.lineTo(m + Math.cos(a) * (R - 60 * r()), m + Math.sin(a) * (R - 60 * r())); g.stroke(); }
  g.fillStyle = '#0c0604'; g.beginPath(); g.arc(m, m, P, 0, 7); g.fill(); if (!glow) { g.fillStyle = 'rgba(255,255,255,.9)'; g.beginPath(); g.arc(m - 60, m - 70, 24, 0, 7); g.fill(); }
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.flipY = false; t.anisotropy = 8; return t;
}

export function buildEmperor({ parent, loaded }) {
  const U = { uGl: { value: 0 }, uT: { value: 0 }, uC1: { value: new THREE.Color('#ffb52a') }, uC2: { value: new THREE.Color('#5ab8ff') }, uC3: { value: new THREE.Color('#ff5a1a') } };
  const src = SkeletonUtils.clone(loaded.ar_emperor.scene), root = new THREE.Group(), inner = new THREE.Group(); inner.add(src); root.add(inner); parent.add(root); dressBeast(src, { ember: 0 });
  const N = {}, ORG = {}, tex = eyeTex(false), texG = eyeTex(true); src.traverse(o => { if (o.name && o.name.startsWith('G') && !N[o.name]) N[o.name] = o; }); root.updateMatrixWorld(true);
  for (const n in N) ORG[n] = N[n].getWorldPosition(v3());
  const eyes = [];
  src.traverse(o => { if (!o.isMesh) return; o.frustumCulled = false; o.castShadow = o.receiveShadow = true; let host = o; while (!(host.name in ORG)) host = host.parent; const m = o.material, n = m.name;
    if (n.startsWith('eye')) { Object.assign(m, { map: tex, emissiveMap: texG, roughness: 0.05, clearcoat: 1 }); m.emissive.set('#fff'); m.emissiveIntensity = 1.6; eyes.push(m); return; }
    m.metalness = 0; m.clearcoat = n === 'beast_hide' ? 0.12 : 0; m.roughness = n === 'beast_hide' || n === 'tooth' ? 0.58 : 0.78; if (n === 'beast_cloth') m.side = THREE.DoubleSide;
    const kind = n === 'beast_weed' ? 0 : n === 'beast_cloth' ? 2 : n === 'hair_giant' ? 3 : 1, org = ORG[host.name];
    m.onBeforeCompile = sh => { Object.assign(sh.uniforms, U, { uOrg: { value: org } });
      sh.vertexShader = sh.vertexShader.replace('void main() {', 'uniform vec3 uOrg; varying vec3 vR;\nvoid main() { vR = position + uOrg;');
      sh.fragmentShader = sh.fragmentShader.replace('void main() {', `uniform float uGl, uT; uniform vec3 uC1, uC2, uC3; varying vec3 vR;\n${NOISE}\nfloat fdT; const mat3 RT = mat3(.36, .48, -.80, -.80, .60, 0., .48, .64, .60); float oc(vec3 p, float f){ float w = 1. - smoothstep(.25, .8, fdT * f); return w > 0. ? mix(.5, n3(p * f), w) : .5; }
        float fb(vec3 p){ return n3(p) * .55 + n3(RT * p * 2.1) * .28 + n3(RT * p * 4.4 + 3.) * .17; }
        float vr(vec3 p){ vec3 q = p * 1.1 + 1.5 * (vec3(fb(p * .9), fb(p * .9 + 7.), fb(p * .9 + 19.)) - .5); return abs(fb(q * 1.5) - .5); }                // veins: thin lines where the noise crosses its middle
        float ck(vec3 p){ vec3 f = p * 1.15 + .35 * (vec3(n3(p * 2.), n3(p * 2. + 5.), n3(p * 2. + 9.)) - .5), ip = floor(f); float d1 = 9., d2 = 9.; for (int x = -1; x <= 1; x++) for (int y = -1; y <= 1; y++) for (int z = -1; z <= 1; z++) { vec3 g = ip + vec3(x, y, z), s = g + .15 + .7 * vec3(nh(g), nh(g + 17.), nh(g + 31.)); float d = distance(f, s); if (d < d1) { d2 = d1; d1 = d; } else if (d < d2) d2 = d; } return d2 - d1; }
        float dt(vec3 p){ vec3 r = RT * p, r2 = RT * r; return oc(r, 9.) * .34 + oc(r2, 37.) * .30 + oc(r, 140.) * .36; } float gV, gC;\nvoid main() {`)
        .replace('#include <color_fragment>', `#include <color_fragment>\n${kind ? `{ fdT = max(length(dFdx(vR)), length(dFdy(vR))); float q = dt(vR); gV = vr(vR); gC = ck(vR); float keep = smoothstep(.38, .60, n3(vR * .8 + 11.)); gC = mix(1., gC, keep);
          diffuseColor.rgb *= .82 + .34 * q; diffuseColor.rgb = mix(diffuseColor.rgb, vec3(.93, .90, .85), ${kind === 1 ? '.34' : kind === 3 ? '.10' : '.18'});
          diffuseColor.rgb *= mix(vec3(.42, .44, .50), vec3(1.), smoothstep(.0, .035, gV) * .75 + .25); diffuseColor.rgb = mix(diffuseColor.rgb, vec3(.72, .56, .36), (1. - smoothstep(.0, .012, abs(gV - .11))) * .30);
          diffuseColor.rgb *= mix(.16, 1., smoothstep(.012, .05, gC)); }` : ''}`)
        .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>\n${kind ? `{ float e = .006, b0 = dt(vR); vec3 g = vec3(dt(vR + vec3(e, 0., 0.)) - b0, dt(vR + vec3(0., e, 0.)) - b0, dt(vR + vec3(0., 0., e)) - b0) / e; g = (viewMatrix * vec4(g, 0.)).xyz; normal = normalize(normal - (g - normal * dot(g, normal)) * .013); }` : ''}`)
        .replace('#include <opaque_fragment>', `${kind ? `if (uGl > 0.) { float w = n3(vR * .55 + vec3(0., -uT * .7, uT * .3)), w2 = n3(vR * .7 + vec3(uT * .5, 8., -uT * .4)); vec3 c = mix(uC1, uC2, smoothstep(.45, .62, w)); c = mix(c, uC3, smoothstep(.55, .70, w2)); float pu = .55 + .45 * sin(uT * 3. + vR.y * 2.5 + w * 6.); outgoingLight += c * uGl * pu * (4.2 * (1. - smoothstep(.02, .055, gC)) + .55 * exp(-gC * 9.)); }` : ''}\n#include <opaque_fragment>`); }; m.customProgramCacheKey = () => 'emp' + kind + (m.vertexColors ? 'c' : ''); });
  const node = n => N[n], pt = (n, p) => node(n).localToWorld(v3(...p).sub(ORG[n]));
  // the corners of the mouth: a morph target in head space, up for a smile, down for a frown
  const morphs = []; for (const n of ['GHead', 'GJaw', 'GTeethU', 'GTeethUG', 'GTeethL', 'GTeethLG', 'GBeard', 'GMouL', 'GMouR']) { const o = N[n]; if (!o) continue; const m = o.isMesh ? o : o.children.find(c => c.isMesh); if (!m) continue; const org = ORG[n], p = m.geometry.attributes.position, d = new Float32Array(p.count * 3);
    for (let i = 0; i < p.count; i++) { const x = (p.getX(i) + org.x) / K, y = (p.getY(i) + org.y - 4.72) / K, z = (p.getZ(i) + org.z - 0.18) / K, ax = Math.abs(x), g = Math.exp(-(((y + 0.21) / 0.20) ** 2)) * ss(-0.05, 0.25, z), k = ss(0.10, 0.50, ax) * g; d.set([Math.sign(x) * 0.045 * k * K, 0.185 * k * K, -0.01 * k * K], i * 3); }
    m.geometry = m.geometry.clone(); m.geometry.morphAttributes.position = [new THREE.BufferAttribute(d, 3)]; m.geometry.morphTargetsRelative = true; m.updateMorphTargets(); morphs.push(m); }
  const base = {}; for (const n of ['GBrowL', 'GBrowR']) if (N[n]) base[n] = N[n].position.clone();
  const lidM = new THREE.MeshStandardMaterial({ color: '#b8b0a4', roughness: 0.7, side: THREE.DoubleSide });
  const lids = [1, -1].map(s => { const L = new THREE.Group(); L.position.copy(v3(...headAt(0.245 * s, 0.15, 0.47)).sub(ORG.GHead)); L.rotation.set(0, 0.12 * s, -0.06 * s); N.GHead.add(L); const mk = () => { const o = new THREE.Mesh(new THREE.SphereGeometry(0.125 * K * 1.13, 36, 18, 0, PI * 2, 0, PI / 2), lidM); o.castShadow = false; L.add(o); return o; }; return { up: mk(), lo: mk() }; });
  const e = new THREE.Euler(), set = (n, x, y = 0, z = 0) => { const o = N[n]; if (o) o.quaternion.setFromEuler(e.set(x, y, z, 'YXZ')); }, q1 = new THREE.Quaternion();
  const curlUp = (s, c, th, bend, t, wob) => { for (let k = 0; k < 4; k++) { const w = wob * Math.sin(t * 2.6 + k * 0.7); set(`GF${s}${k}A`, -c * 1.40 + w, 0, (k - 1.5) * 0.09 * (1 - c)); set(`GF${s}${k}B`, -c * 1.65 + w * 0.6); } const z = s === 'L' ? 1 : -1; set(`GF${s}4A`, -th * 0.75 + bend * 0.9, 0.4 * th * z, (-0.50 * th + 0.18 * (1 - th)) * z); set(`GF${s}4B`, -th * 0.9 + bend * 0.7, 0, -0.3 * th * z); };
  function update(t, S) { const o = S.emp; root.visible = !!o; if (!o) return; const P = full(o.pose || GPOSE.sit), s = o.s || ES, br = Math.sin(t * 1.3) * 0.012, stp = o.walk !== undefined ? Math.sin(o.walk) : 0, ju = clamp01(o.jaw ?? 0.03) * 0.66, sm = o.grin ?? -0.45;
    root.position.set(...o.p || EMP); root.rotation.set(o.tilt?.[0] || 0, o.ry ?? PI, o.tilt?.[1] || 0, 'YXZ'); root.scale.setScalar(s); inner.position.set(0, P.y, 0);
    if (o.shake) root.position.x += o.shake * s * 0.02 * Math.sin(t * 43);
    set('GTorso', P.torso[0] + br, P.torso[1] + 0.08 * stp, P.torso[2]); const L = o.look || [0, 0]; set('GHead', P.head[0] - L[1] - br, P.head[1] + L[0], P.head[2] + (o.roll || 0));
    const cu = Array.isArray(o.curl) ? o.curl : [o.curl ?? 0.35, o.curl ?? 0.35], th = Array.isArray(o.thumb) ? o.thumb : [o.thumb ?? cu[0], o.thumb ?? cu[1]];
    for (const [n, k] of [['L', 1], ['R', -1]]) { const a = P['arm' + n], f = P['fore' + n], h = P['hand' + n], q = P['thigh' + n], w = stp * k, i = n === 'L' ? 0 : 1; set('GThigh' + n, q[0] - 0.55 * w, 0, q[1] * k); set('GShin' + n, P['shin' + n]); set('GFoot' + n, P['foot' + n]); set('GArm' + n, a[0] + 0.35 * w, 0, a[1] * k); set('GFore' + n, f[0], 0, f[1] * k); set('GHand' + n, h[0], (h[2] || 0) * k, (h[1] || 0) * k); curlUp(n, cu[i], th[i], i ? o.bend || 0 : 0, t, 0.02); }
    if (P.torso[0] && !o.free) for (const n of ['L', 'R']) N['GThigh' + n].quaternion.premultiply(q1.setFromAxisAngle(v3(1, 0, 0), -P.torso[0]));
    N.GJaw.rotation.set(ju, 0, 0); morphs.forEach(m => { m.morphTargetInfluences[0] = sm; });
    for (const [n, k] of [['L', 1], ['R', -1]]) { const b = N['GBrow' + n]; if (!b) continue; const w = o.brow ?? -1.0; b.position.copy(base['GBrow' + n]); b.position.y += 0.05 * w + (o.up || 0) * 0.12; b.rotation.set(0, 0, -0.42 * w * k); }
    const lid = clamp01(Math.max(o.lid ?? 0.34, t > 1 && t % 5.3 < 0.13 && !o.stare ? 1 : 0)); lids.forEach(l => { l.up.rotation.x = lerp(-0.80, 0.95, lid); l.lo.rotation.x = PI + lerp(0.62, -0.30, lid * 0.3); });
    U.uGl.value = o.glow ?? 0; U.uT.value = t; const gc = o.gc || ['#ffb52a', '#5ab8ff', '#ff5a1a']; U.uC1.value.set(gc[0]); U.uC2.value.set(gc[1]); U.uC3.value.set(gc[2]); eyes.forEach(m => { m.emissiveIntensity = 0.9 + 1.2 * (o.eyes ?? 0.5); });
    root.updateMatrixWorld(true);
    if (o.at) { const w = pt(o.at.n, o.at.o || ORG[o.at.n].toArray()); root.position.add(v3(...o.at.p).sub(w)); root.updateMatrixWorld(true); }          // glue a point of the body to a place in the world
  }
  return { root, N, ORG, pt, update };
}
