// The grinning giant (blender/build_wall_giant.py). Every pose is set from scratch each frame.
//   S.gi = { p, ry, s, pose, look: [yaw, pitch], roll, jaw 0..1, grin 0..1, lid 0..1, brow (+ worried, - angry), curl: [L, R] or a number, dark 0..1, walk, shake,
//            line 0..1 (the gold cut runs down from the forehead), lineA, tooth (1 = it is gone), marks: { heel, knee, arm, brow } (-1..1: < 0 hidden, 0 pencil, > 0 glows), tilt: [x, z], hide }
// Points: pt('GHead', [side, up, forward]) in sculpt space (units of the model); head(side, up, forward) in head units, as in the Blender script.
import * as THREE from 'three';
import * as SkeletonUtils from 'three/addons/utils/SkeletonUtils.js';
import { dressBeast } from './beast.js';
import { lerp, clamp01, v3, rnd, ss, hash } from './util.js';
import { GPOSE, full } from './poses.js';
import { NOISE } from './fx.js';
const PI = Math.PI, K = 1.9;
export const headAt = (x, y, z) => [x * K, y * K + 4.72, z * K + 0.18];

function eyeTex() {                                                           // pale, wide open, a pinprick of a pupil
  const c = document.createElement('canvas'); c.width = c.height = 1024; const g = c.getContext('2d'), m = 512, r = rnd(5), R = 170, P = 52;
  const w = g.createRadialGradient(m, m, 180, m, m, 470); w.addColorStop(0, '#fdf8f0'); w.addColorStop(0.6, '#ecd6c4'); w.addColorStop(1, '#a85a54'); g.fillStyle = w; g.fillRect(0, 0, 1024, 1024); g.lineCap = 'round';
  for (let i = 0; i < 70; i++) { let a = r() * 7, q = 500; g.strokeStyle = `rgba(190,50,46,${0.2 + 0.35 * r()})`; g.lineWidth = 2 + 3 * r(); g.beginPath(); g.moveTo(m + Math.cos(a) * q, m + Math.sin(a) * q); while (q > R + 40 + 130 * r()) { q -= 16; a += (r() - 0.5) * 0.16; g.lineTo(m + Math.cos(a) * q, m + Math.sin(a) * q); } g.stroke(); }
  const q = g.createRadialGradient(m, m, 20, m, m, R); ['#d8f0e8', '#6aa8b0', '#24505e'].forEach((k, i) => q.addColorStop([0, 0.6, 1][i], k)); g.fillStyle = q; g.beginPath(); g.arc(m, m, R, 0, 7); g.fill();
  for (let i = 0; i < 170; i++) { const a = i / 170 * 6.283; g.strokeStyle = i % 2 ? 'rgba(230,255,250,0.4)' : 'rgba(6,30,40,0.4)'; g.lineWidth = 3; g.beginPath(); g.moveTo(m + Math.cos(a) * (P + 8), m + Math.sin(a) * (P + 8)); g.lineTo(m + Math.cos(a + 0.03) * R * (0.75 + 0.2 * r()), m + Math.sin(a + 0.03) * R * (0.75 + 0.2 * r())); g.stroke(); }
  g.strokeStyle = 'rgba(10,26,32,0.95)'; g.lineWidth = 15; g.beginPath(); g.arc(m, m, R, 0, 7); g.stroke(); g.fillStyle = '#05080a'; g.beginPath(); g.arc(m, m, P, 0, 7); g.fill();
  g.fillStyle = '#fff'; g.beginPath(); g.ellipse(m - 58, m - 64, 36, 42, 0.4, 0, 7); g.fill(); g.fillStyle = 'rgba(255,255,255,0.8)'; g.beginPath(); g.arc(m + 56, m + 54, 16, 0, 7); g.fill();
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.flipY = false; t.anisotropy = 8; return t; }

// ---- pencil: capital letters as strokes on a 4 x 6 grid, with a shaky hand ----
const ABC = { A: '00 26 40|13 33', B: '00 06 26 35 24 03|24 33 41 30 00', C: '45 26 16 04 02 10 30 41', D: '00 06 26 44 42 20 00', E: '40 00 06 46|03 33', F: '00 06 46|03 33', G: '45 26 16 04 02 10 30 42 43 23', H: '00 06|40 46|03 43', I: '20 26', J: '01 10 20 31 36', K: '00 06|46 03 40', L: '06 00 40', M: '00 06 23 46 40', N: '00 06 40 46', O: '10 02 04 16 36 44 42 30 10', P: '00 06 36 45 34 03', Q: '10 02 04 16 36 44 42 30 10|22 40', R: '00 06 36 45 34 03|23 40', S: '01 10 30 41 32 14 05 16 36 45', T: '20 26|06 46', U: '06 01 10 30 41 46', V: '06 20 46', W: '06 10 23 30 46', X: '00 46|06 40', Y: '20 23 06|23 46', Z: '06 46 00 40', "'": '26 24' };
export function pencil(g, text, x, y, h, col, w = h * 0.09, seed = 1) { const r = rnd(seed * 91 + 7), u = h / 6; g.strokeStyle = col; g.lineCap = g.lineJoin = 'round'; for (const ch of text) { const L = ABC[ch]; if (L) for (const st of L.split('|')) for (let k = 0; k < 2; k++) { g.lineWidth = w * (0.6 + 0.6 * r()); g.globalAlpha = k ? 0.55 : 0.95; g.beginPath(); st.split(' ').forEach((p, i) => { const px = x + (+p[0] + (r() - 0.5) * 0.35) * u * 0.92, py = y - (+p[1] + (r() - 0.5) * 0.35) * u; i ? g.lineTo(px, py) : g.moveTo(px, py); }); g.stroke(); } x += (ch === ' ' ? 3 : ch === 'I' ? 3.6 : 5.4) * u * 0.92; } g.globalAlpha = 1; return x; }
export function pencilLine(g, x0, x1, y, w, col, seed = 1) { const r = rnd(seed * 37 + 3); for (let k = 0; k < 3; k++) { g.strokeStyle = col; g.lineWidth = w * (0.5 + 0.6 * r()); g.globalAlpha = 0.9 - k * 0.22; g.lineCap = 'round'; g.beginPath(); const a = y + (r() - 0.5) * w * 1.6; g.moveTo(x0, a); for (let i = 1; i <= 8; i++) g.lineTo(lerp(x0, x1, i / 8), a + (r() - 0.5) * w * 1.3); g.stroke(); } g.globalAlpha = 1; }
const markTex = (w, h, draw) => { const c = document.createElement('canvas'); c.width = w; c.height = h; draw(c.getContext('2d'), w, h); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 16; return t; };
const POOL = ['TOM', 'ANNA', 'MILO', 'ROSA', 'FINN', 'OLD PIT', 'NORA', 'THE SMITH', 'IVY', 'HUGO', 'AUNT MAY', 'LEO', 'THE COOK', 'JONAS', 'ELLA', 'BIG SAM', 'WILLA', 'OTTO'];

export function buildTitan({ parent, loaded }) {
  const D = { value: 0 }, line = { value: -1 }, lineA = { value: 0 }, dkCol = { value: new THREE.Color('#1c2440') }, src = SkeletonUtils.clone(loaded.gw_titan.scene), root = new THREE.Group(), inner = new THREE.Group(); inner.add(src); root.add(inner); parent.add(root); dressBeast(src, { ember: 0 });
  const N = {}, ORG = {}, tex = eyeTex(); src.traverse(o => { if (o.name && o.name.startsWith('G') && !N[o.name]) N[o.name] = o; }); root.updateMatrixWorld(true); const wp = v3(), meshes = [];
  for (const n in N) ORG[n] = N[n].getWorldPosition(v3());
  src.traverse(o => { if (!o.isMesh) return; o.frustumCulled = false; let host = o; while (!(host.name in ORG)) host = host.parent; o.userData.host = host.name; meshes.push(o); const m = o.material, n = m.name;
    if (n.startsWith('eye')) { Object.assign(m, { map: tex, emissiveMap: tex, roughness: 0.03, clearcoat: 1 }); m.emissive.set('#fff'); m.emissiveIntensity = 0.22; return; }
    if (n === 'beast_brass') { m.metalness = 0.9; m.roughness = 0.35; } else if (n === 'beast_cloth') { m.roughness = 0.95; m.clearcoat = 0; m.side = THREE.DoubleSide; } else if (n === 'beast_hide' || n === 'beast_skin') { m.roughness = 0.60; m.clearcoat = 0.10; } else if (n === 'hair_giant') { m.roughness = 0.42; m.clearcoat = 0.4; }
    const kind = n === 'beast_cloth' ? 2 : n === 'beast_hide' || n === 'beast_skin' ? 1 : 0, org = ORG[host.name];
    m.onBeforeCompile = sh => { Object.assign(sh.uniforms, { uDk: D, uDkC: dkCol, uLn: line, uLa: lineA, uOrg: { value: org } });
      sh.vertexShader = sh.vertexShader.replace('void main() {', 'uniform vec3 uOrg; varying vec3 vR; varying vec3 vRn;\nvoid main() { vR = position + uOrg; vRn = normal;');
      sh.fragmentShader = sh.fragmentShader.replace('void main() {', `uniform float uDk, uLn, uLa; uniform vec3 uDkC; varying vec3 vR, vRn;\n${NOISE}\nfloat fdT; const mat3 RT = mat3(.36, .48, -.80, -.80, .60, 0., .48, .64, .60); float oc(vec3 p, float f){ float w = 1. - smoothstep(.25, .8, fdT * f); return w > 0. ? mix(.5, n3(p * f), w) : .5; }\nfloat dt(vec3 p){ vec3 r = RT * p, r2 = RT * r; return ${kind === 2 ? '.16*(.5+.5*sin((p.x+p.y)*330.)*sin((p.y-p.x+p.z)*330.)*(1.-smoothstep(.12,.5,fdT*330.)))+.34*oc(r,9.)+.26*oc(r2,37.)+.24*oc(r,150.)' : 'oc(r,11.)*.34+oc(r2,41.)*.26+oc(r,133.)*.20+oc(r2,420.)*.20'}; }\nvoid main() {`)
        .replace('#include <color_fragment>', `#include <color_fragment>\n${kind ? `{ fdT = max(length(dFdx(vR)), length(dFdy(vR))); float q = dt(vR); diffuseColor.rgb *= ${kind === 2 ? '.72 + .5 * q' : '.80 + .38 * q'}; }` : ''}`)
        .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>\n${kind ? `{ float e = .006, b0 = dt(vR); vec3 g = vec3(dt(vR + vec3(e, 0., 0.)) - b0, dt(vR + vec3(0., e, 0.)) - b0, dt(vR + vec3(0., 0., e)) - b0) / e; g = (viewMatrix * vec4(g, 0.)).xyz; normal = normalize(normal - (g - normal * dot(g, normal)) * ${kind === 2 ? '.012' : '.020'}); }` : ''}`)
        .replace('#include <opaque_fragment>', `outgoingLight = mix(outgoingLight, uDkC + outgoingLight * .10, uDk);
          if (uLa > 0.) { float y = vR.y; float x0 = .05 * sin(y * 4.3) + .03 * sin(y * 11.) - .66 * (1. - smoothstep(-.3, 1.0, y)); float reach = mix(5.95, -3.0, uLn); float on = smoothstep(reach - .02, reach + .02, y) * step(y, 5.92) * smoothstep(-.35, .05, vRn.z + .25); float d = abs(vR.x - x0); float w = .016 + .020 * n3(vec3(y * 9., 2., 1.)); outgoingLight += uLa * on * (vec3(9., 6.2, 1.8) * (1. - smoothstep(w * .6, w, d)) + vec3(1.6, .8, .14) * exp(-d * 9.)); outgoingLight += uLa * vec3(3., 1.7, .3) * exp(-abs(y - reach) * 14.) * exp(-d * 3.) * step(.001, uLn) * step(uLn, .999); }
          #include <opaque_fragment>`); }; m.customProgramCacheKey = () => 'titan' + n + kind + (m.vertexColors ? 'c' : ''); });
  const node = n => N[n], pt = (n, p) => node(n).localToWorld(v3(...p).sub(ORG[n]));
  // the grin: the corners of the mouth travel up and out (a morph target, computed in head space)
  const morphs = []; for (const n of ['GHead', 'GJaw', 'GTeethU', 'GTeethUG', 'GTeethL', 'GTeethLG']) { const o = N[n]; if (!o) continue; const m = o.isMesh ? o : o.children.find(c => c.isMesh), org = ORG[n], p = m.geometry.attributes.position, d = new Float32Array(p.count * 3);
    for (let i = 0; i < p.count; i++) { const x = (p.getX(i) + org.x) / K, y = (p.getY(i) + org.y - 4.72) / K, z = (p.getZ(i) + org.z - 0.18) / K, ax = Math.abs(x), g = Math.exp(-(((y + 0.21) / 0.20) ** 2)) * ss(-0.05, 0.25, z), k = ss(0.10, 0.50, ax) * g; d.set([Math.sign(x) * 0.045 * k * K, 0.185 * k * K, -0.01 * k * K], i * 3); }
    m.geometry = m.geometry.clone(); m.geometry.morphAttributes.position = [new THREE.BufferAttribute(d, 3)]; m.geometry.morphTargetsRelative = true; m.updateMorphTargets(); morphs.push(m); }
  const head = N.GHead, hl = (x, y, z) => v3(...headAt(x, y, z)).sub(ORG.GHead);
  const dkMat = (c, r) => { const m = new THREE.MeshStandardMaterial({ color: c, roughness: r, side: THREE.DoubleSide }); m.onBeforeCompile = sh => { sh.uniforms.uDk = D; sh.uniforms.uDkC = dkCol; sh.fragmentShader = sh.fragmentShader.replace('void main() {', 'uniform float uDk; uniform vec3 uDkC;\nvoid main() {').replace('#include <opaque_fragment>', 'outgoingLight = mix(outgoingLight, uDkC + outgoingLight * .10, uDk);\n#include <opaque_fragment>'); }; return m; };
  const lidM = dkMat('#b89a90', 0.65), ink = dkMat('#2a1418', 0.7);
  const lids = [1, -1].map(s => { const L = new THREE.Group(); L.position.copy(hl(0.255 * s, 0.17, 0.50)); L.rotation.set(0, 0.12 * s, -0.10 * s); head.add(L); const mk = () => { const o = new THREE.Mesh(new THREE.SphereGeometry(0.145 * K * 1.13, 36, 18, 0, PI * 2, 0, PI / 2), lidM), e = new THREE.Mesh(new THREE.TorusGeometry(0.145 * K * 1.135, 0.024, 8, 36, PI), ink); e.rotation.set(PI / 2, 0, 0); o.add(e); L.add(o); return o; }; return { up: mk(), lo: mk() }; });
  const base = {}; for (const n of ['GBrowL', 'GBrowR', 'GNose']) base[n] = N[n].position.clone();
  const gap = new THREE.Mesh(new THREE.SphereGeometry(0.13, 16, 12).scale(1, 1.5, 0.7), new THREE.MeshStandardMaterial({ color: '#1c0508', roughness: 0.6 })); gap.position.copy(hl(0.13, -0.235, 0.715)); head.add(gap);

  // ---- marks: pencil lines that lie on the skin (a grid projected onto the model in its rest pose) ----
  const ray = new THREE.Raycaster();
  // only the triangles near the mark: casting rays at the whole body takes half a minute
  const crop = (m, c, r) => { const g = m.geometry, p = g.attributes.position, ix = g.index, C = m.worldToLocal(v3(...c)), I = [], a = v3(); for (let i = 0; i < (ix ? ix.count : p.count); i += 3) { const t = [0, 1, 2].map(k => ix ? ix.getX(i + k) : i + k); if (a.fromBufferAttribute(p, t[0]).distanceToSquared(C) < r * r) I.push(...t); } const q = new THREE.BufferGeometry(); q.setAttribute('position', p); q.setIndex(I); const o = new THREE.Mesh(q, new THREE.MeshBasicMaterial({ side: THREE.DoubleSide })); o.matrixWorld.copy(m.matrixWorld); o.matrixAutoUpdate = false; return o; };
  function mark(n, c, dir, up, w, h, tw, th, draw, nu = 26, nv = 26) { const host = N[n], tgt = meshes.filter(m => m.userData.host === n).map(m => crop(m, c, Math.hypot(w, h) * 0.75 + 0.3)), z = v3(...dir).normalize(), x = v3(...up).cross(z).normalize(), y = z.clone().cross(x), C = v3(...c), P = [], U = [], I = [], hit = [];
    for (let j = 0; j <= nv; j++) for (let i = 0; i <= nu; i++) { const u = i / nu, v = j / nv, o = C.clone().addScaledVector(x, (u - 0.5) * w).addScaledVector(y, (v - 0.5) * h).addScaledVector(z, 2); ray.set(o, z.clone().negate()); ray.far = 4; const q = ray.intersectObjects(tgt, false)[0]; hit.push(!!q); const p = (q ? q.point : C).clone().addScaledVector(z, 0.006); if (q) p.addScaledVector(q.face.normal, 0.006); p.sub(ORG[n]); P.push(p.x, p.y, p.z); U.push(u, v); }
    for (let j = 0; j < nv; j++) for (let i = 0; i < nu; i++) { const a = j * (nu + 1) + i, b = a + 1, d = a + nu + 1, e = d + 1; if (hit[a] && hit[b] && hit[d] && hit[e]) I.push(a, b, e, a, e, d); }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(U, 2)); g.setIndex(I); g.computeVertexNormals();
    const mk = (d, col) => { const o = new THREE.Mesh(g, new THREE.MeshStandardMaterial({ map: markTex(tw, th, d), transparent: true, depthWrite: false, roughness: 0.8, polygonOffset: true, polygonOffsetFactor: -3, polygonOffsetUnits: -3 })); if (col) { o.material.emissive.set(col); o.material.emissiveMap = o.material.map; } o.frustumCulled = false; host.add(o); return o; };
    const o = mk((g_, W, H) => draw(g_, W, H, '#2a2630')), gl = mk((g_, W, H) => { g_.shadowColor = '#ffb020'; g_.shadowBlur = 26; draw(g_, W, H, '#ffe9a0'); draw(g_, W, H, '#ffffff'); }, '#ffb838'); gl.renderOrder = 2; return { o, gl }; }
  const many = (names, x0 = 0.06, seed = 1) => (g, W, H, col) => names.forEach((n, i) => { const y = H * (0.93 - 0.78 * i / Math.max(1, names.length - 1)), h = H * 0.42 / Math.max(3, names.length); pencilLine(g, W * x0, W * 0.94, y, h * 0.16, col, i + seed); pencil(g, n, W * (x0 + 0.04), y - h * 0.30, h, col, h * 0.13, i + seed); });
  const root0 = () => { root.position.set(0, 0, 0); root.rotation.set(0, 0, 0); root.scale.setScalar(1); inner.position.set(0, 0, 0); root.updateMatrixWorld(true); };
  root0();
  const HX = -0.76, marks = {                                                                              // the right heel; the knee; the forearm; between the eyes
    heel: mark('GFootR', [HX, -2.42, -0.5], [0, 0.06, -1], [0, 1, 0], 0.56, 0.56, 1024, 1024, many(['UNCLE BO', 'THE BAKER', 'THE GENERAL', 'JUNO'], 0.06, 4)),
    mine: mark('GFootR', [HX, -2.05, -0.5], [0, 0.06, -1], [0, 1, 0], 0.50, 0.13, 1024, 256, (g, W, H, col) => { pencilLine(g, W * 0.06, W * 0.94, H * 0.86, H * 0.05, col, 9); pencil(g, 'ME', W * 0.12, H * 0.76, H * 0.52, col, H * 0.07, 9); }),
    shin: mark('GShinR', [HX, -1.55, -0.4], [0, 0, -1], [0, 1, 0], 0.55, 0.62, 1024, 1024, many(POOL.slice(0, 5), 0.06, 2)),
    knee: mark('GShinR', [HX, -1.50, 0.4], [0, 0, 1], [0, 1, 0], 0.60, 0.62, 1024, 1024, many(POOL.slice(5, 10), 0.06, 3)),
    arm: mark('GForeR', [-1.78, 1.18, 0.0], [0, 0, 1], [0, 1, 0], 0.60, 0.56, 1024, 1024, many(POOL.slice(10, 14), 0.06, 5)),
    cheek: mark('GHead', headAt(-0.40, -0.02, 0.45), [-0.45, 0.05, 1], [0, 1, 0], 0.60, 0.32, 1024, 512, many(POOL.slice(14, 16), 0.06, 6)),
    juno: mark('GHead', headAt(-0.05, 0.49, 0.48), [0, 0.22, 1], [0, 1, 0], 0.62, 0.20, 1024, 384, (g, W, H, col) => { pencilLine(g, W * 0.06, W * 0.94, H * 0.86, H * 0.04, col, 6); pencil(g, 'JUNO', W * 0.12, H * 0.76, H * 0.56, col, H * 0.07, 6); }),
    brow: mark('GHead', headAt(0, 0.33, 0.55), [0, 0.12, 1], [0, 1, 0], 0.44, 0.15, 1024, 320, (g, W, H, col) => { pencilLine(g, W * 0.06, W * 0.94, H * 0.86, H * 0.05, col, 8); pencil(g, 'ME', W * 0.36, H * 0.76, H * 0.60, col, H * 0.09, 8); }) };
  // points on the skin, for the storm of seeds he turns into
  const PTS = (() => { const r = rnd(17), L = [], big = meshes.filter(m => /beast_|hair/.test(m.material.name)), tot = big.reduce((a, m) => a + m.geometry.attributes.position.count, 0); for (const m of big) { const p = m.geometry.attributes.position, n = Math.round(5200 * p.count / tot); for (let i = 0; i < n; i++) { const j = Math.floor(r() * p.count); L.push([m, v3(p.getX(j), p.getY(j), p.getZ(j))]); } } return L; })();

  const e = new THREE.Euler(), set = (n, x, y = 0, z = 0) => { const o = N[n]; if (o) o.quaternion.setFromEuler(e.set(x, y, z, 'YXZ')); }, q1 = new THREE.Quaternion();
  const curlUp = (s, c, t, wob) => { for (let k = 0; k < 4; k++) { const w = wob * Math.sin(t * 2.6 + k * 0.7); set(`GF${s}${k}A`, -c * 1.35 + w, 0, (k - 1.5) * 0.09 * (1 - c)); set(`GF${s}${k}B`, -c * 1.55 + w * 0.6); } const z = s === 'L' ? 1 : -1; set(`GF${s}4A`, -c * 0.75 + wob * Math.sin(t * 2.2), 0.4 * c * z, -0.50 * c * z); set(`GF${s}4B`, -c * 0.9, 0, -0.3 * c * z); };
  function update(t, S) { const o = S.gi; root.visible = !!o && !o.hide; if (!o) return; const P = full(o.pose || GPOSE.stand), s = o.s || 16, br = Math.sin(t * 1.3) * 0.014, stp = o.walk !== undefined ? Math.sin(o.walk) : 0, ju = clamp01(o.jaw ?? 0.10) * 0.66, sm = o.grin ?? 1;
    root.position.set(...o.p || [0, 0, 0]); root.rotation.set(o.tilt?.[0] || 0, o.ry ?? PI, o.tilt?.[1] || 0, 'YXZ'); root.scale.setScalar(s); inner.position.set(0, P.y + (o.walk !== undefined ? 0.08 * Math.abs(Math.cos(o.walk)) : 0), 0);
    if (o.shake) root.position.x += o.shake * s * 0.02 * Math.sin(t * 43);
    set('GTorso', P.torso[0] + br, P.torso[1] + 0.08 * stp, P.torso[2] + 0.04 * stp); const L = o.look || [0, 0]; set('GHead', P.head[0] - L[1] - br, P.head[1] + L[0], P.head[2] + (o.roll || 0));
    for (const [n, k] of [['L', 1], ['R', -1]]) { const a = P['arm' + n], f = P['fore' + n], h = P['hand' + n], th = P['thigh' + n], w = stp * k; set('GThigh' + n, th[0] - 0.55 * w, 0, th[1] * k); set('GShin' + n, P['shin' + n] + (o.walk !== undefined ? 0.5 * Math.max(0, -Math.cos(o.walk) * k) : 0)); set('GFoot' + n, P['foot' + n]); set('GArm' + n, a[0] + 0.35 * w, 0, a[1] * k); set('GFore' + n, f[0], 0, f[1] * k); set('GHand' + n, h[0], (h[2] || 0) * k, (h[1] || 0) * k); curlUp(n, Array.isArray(o.curl) ? o.curl[n === 'L' ? 0 : 1] : o.curl ?? 0.35, t, 0.03); }
    if (P.torso[0] && !o.free) for (const n of ['L', 'R']) N['GThigh' + n].quaternion.premultiply(q1.setFromAxisAngle(v3(1, 0, 0), -P.torso[0]));
    N.GJaw.rotation.set(ju, 0, 0); morphs.forEach(m => { m.morphTargetInfluences[0] = sm; }); gap.visible = !!o.tooth;
    for (const [n, k] of [['L', 1], ['R', -1]]) { const b = N['GBrow' + n], w = o.brow ?? -0.3; b.position.copy(base['GBrow' + n]); b.position.y += 0.05 * w + (o.up || 0) * 0.12; b.rotation.set(0, 0, -0.42 * w * k); }
    const lid = clamp01(Math.max(o.lid ?? 0.0, t % 5.3 < 0.13 && !o.stare ? 1 : 0)); lids.forEach(l => { l.up.rotation.x = lerp(-0.80, 0.95, lid); l.lo.rotation.x = PI + lerp(0.62, -0.40, Math.max(lid * 0.3, sm * 0.22)); }); D.value = o.dark || 0; line.value = o.line ?? 0; lineA.value = o.line > 0 ? o.lineA ?? 1 : 0;
    const M = o.marks || {}; for (const k in marks) { const v = M[k] ?? (k === 'mine' || k === 'brow' ? -1 : 0); marks[k].o.visible = v > -1 && v < 0.98; marks[k].o.material.opacity = v < 0 ? 1 + v : 1; marks[k].gl.visible = v > 0; marks[k].gl.material.opacity = clamp01(v); marks[k].gl.material.emissiveIntensity = 2.6 * clamp01(v); }
    root.updateMatrixWorld(true);
    // glue a point of the body to a place in the world
    if (o.at) { const w = pt(o.at.n, o.at.o || ORG[o.at.n].toArray()); root.position.add(v3(...o.at.p).sub(w)); root.updateMatrixWorld(true); }
  }
  return { root, N, ORG, pt, update, PTS, marks };
}
