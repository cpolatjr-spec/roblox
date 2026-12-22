// The dragon: a scaled body along a curve, sculpted head, bat wings, clawed arms, back spikes. Everything from one state object:
//   { pts, rad: [..multipliers along the body], r, bel: [belly directions along the body], aim (what it looks at), headS, jaw, ember,
//     wing: { u, s, open, flap, pitch, sweep }, arms: { u, r, feet: [[x,y,z],[x,y,z]] }, num, numU, numS, crack 0..1, dis 0..1 }
import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { rnd, lerp, v3, clamp01, ease, curveOf } from './util.js';
import { dressBeast } from './beast.js';
const PI = Math.PI, NR = 130, NS = 30;

const listAt = (L, u) => { const x = clamp01(u) * (L.length - 1), i = Math.min(L.length - 2, Math.floor(x)), k = ease.sin(x - i); return Array.isArray(L[0]) ? L[i].map((a, j) => lerp(a, L[i + 1][j], k)) : lerp(L[i], L[i + 1], k); };
export const radiusAt = (D, u) => D.r * listAt(D.rad, u);
export const RAD = { rise: [1.1, 1.2, 1.25, 1.28, 1.2, 0.92, 0.64, 0.52], full: [0.03, 0.12, 0.26, 0.5, 0.85, 1.1, 1.15, 0.9, 0.62, 0.52, 0.48] };

// a spot on the dragon's back at u (for running over it): position, heading and slope
export function rideAt(D, u) { const C = curveOf(D.pts), a = C.getPointAt(clamp01(u)), T = C.getTangentAt(clamp01(u)), B = v3(...listAt(D.bel, u)).negate(); B.addScaledVector(T, -B.dot(T)).normalize(); a.addScaledVector(B, radiusAt(D, u) * 1.0); return { p: [a.x, a.y, a.z], ry: Math.atan2(T.x, T.z), rx: -Math.asin(T.y) }; }

export function buildDragon({ scene, headModel, wingModel, glowTex }) {
  const G = new THREE.Group(); scene.add(G); G.visible = false;
  const U = { crack: { value: 0 }, dis: { value: 0 }, dark: { value: 0 }, time: { value: 0 }, neon: { value: 0 } };
  // hide shader extras: red cracks that race over the skin, and burning away into golden light
  function patch(m, scale, eye) { const prev = m.onBeforeCompile; m.onBeforeCompile = (sh, r) => { prev?.call(m, sh, r); Object.assign(sh.uniforms, { uCrack: U.crack, uDis: U.dis, uNeon: U.neon, uDark: eye ? { value: 0 } : U.dark });
      sh.vertexShader = sh.vertexShader.replace('void main() {', 'varying vec3 vP0;\nvoid main() { vP0 = position * ' + scale.toFixed(3) + ';');
      sh.fragmentShader = sh.fragmentShader.replace('void main() {', `varying vec3 vP0; uniform float uCrack, uDis, uNeon, uDark;
        float dh(vec3 p){ return fract(sin(dot(p, vec3(127.1,311.7,74.7)))*43758.5453); }
        float dn(vec3 p){ vec3 i=floor(p), f=fract(p); f=f*f*(3.-2.*f); return mix(mix(mix(dh(i),dh(i+vec3(1,0,0)),f.x),mix(dh(i+vec3(0,1,0)),dh(i+vec3(1,1,0)),f.x),f.y),mix(mix(dh(i+vec3(0,0,1)),dh(i+vec3(1,0,1)),f.x),mix(dh(i+vec3(0,1,1)),dh(i+vec3(1,1,1)),f.x),f.y),f.z); }
        void main() {`).replace('#include <opaque_fragment>', `
        outgoingLight *= 1. - uDark;
        if (uNeon > 0.) outgoingLight = mix(outgoingLight, min(outgoingLight * .35, vec3(.5)), uNeon);
        if (uCrack > 0.) { vec3 q = vP0 * .9 + vec3(dn(vP0 * 1.7), dn(vP0 * 1.7 + 9.), dn(vP0 * 1.7 + 21.)) * 1.1; float a = abs(dn(q) - .5), b = abs(dn(q * 1.9 + 5.) - .5); float w = .003 + .013 * uCrack; float l = smoothstep(w * 1.6, w * .4, a) + .7 * smoothstep(w, w * .3, b) * step(.45, uCrack); float on = smoothstep(uCrack * 1.25, uCrack * 1.25 - .25, dn(vP0 * .35 + 3.)); outgoingLight += vec3(2.4, .05, .05) * l * on; }
        if (uDis > 0.) { float n = dn(vP0 * 2.2) * .65 + dn(vP0 * 6.) * .35, e = uDis * 1.25 - .1; if (n < e) discard; outgoingLight += vec3(2.2, 1.35, .35) * smoothstep(e + .14, e, n); }
        #include <opaque_fragment>`); }; m.customProgramCacheKey = () => m.name + scale + !!eye; return m; }

  // hide: violet scales on the back, golden plates on the belly (the middle of the texture)
  const N = 1024, cv = document.createElement('canvas'); cv.width = N; cv.height = N; { const g = cv.getContext('2d'), r = rnd(5); g.fillStyle = '#120c26'; g.fillRect(0, 0, N, N); const cw = 64, rh = 42.67;
    for (let y = 25; y >= -1; y--) for (let x = -1; x < 17; x++) { const X = x * cw + (((y % 2) + 2) % 2 ? cw / 2 : 0), Y = y * rh, k = 0.75 + r() * 0.5, gr = g.createRadialGradient(X, Y - 8, 3, X, Y, 40); const c = (a, b, d) => `rgb(${a * k | 0},${b * k | 0},${d * k | 0})`; gr.addColorStop(0, c(120, 84, 196)); gr.addColorStop(0.5, c(70, 48, 136)); gr.addColorStop(1, c(24, 16, 54)); g.fillStyle = gr; g.beginPath(); g.moveTo(X - 33, Y - 26); g.quadraticCurveTo(X - 34, Y + 20, X, Y + 36); g.quadraticCurveTo(X + 34, Y + 20, X + 33, Y - 26); g.fill(); g.strokeStyle = 'rgba(150,120,230,0.55)'; g.lineWidth = 2.5; g.stroke(); }
    for (let y = -1; y < 8; y++) { const Y = y * 128, gr = g.createLinearGradient(0, Y, 0, Y + 134); gr.addColorStop(0, '#5a3410'); gr.addColorStop(0.16, '#c8923c'); gr.addColorStop(0.7, '#e8b858'); gr.addColorStop(0.95, '#f6d88a'); gr.addColorStop(1, '#7a4a18'); g.fillStyle = gr; g.beginPath(); g.moveTo(352, Y); g.quadraticCurveTo(N / 2, Y + 34, 672, Y); g.lineTo(690, Y + 112); g.quadraticCurveTo(N / 2, Y + 156, 334, Y + 112); g.closePath(); g.fill(); g.strokeStyle = '#3a200c'; g.lineWidth = 5; g.stroke(); for (let k = 0; k < 26; k++) { g.strokeStyle = `rgba(90,50,16,${r() * 0.3})`; g.lineWidth = 1.5; const x = 360 + r() * 300; g.beginPath(); g.moveTo(x, Y + 24); g.lineTo(x + (r() - 0.5) * 20, Y + 60 + r() * 60); g.stroke(); } } }
  const map = new THREE.CanvasTexture(cv); map.colorSpace = THREE.SRGBColorSpace; map.wrapS = map.wrapT = THREE.RepeatWrapping; map.anisotropy = 8;
  const bodyM = patch(new THREE.MeshPhysicalMaterial({ name: 'dbody', map, bumpMap: map, bumpScale: 4, roughness: 0.42, clearcoat: 0.35, clearcoatRoughness: 0.4, side: THREE.DoubleSide }), 0.35);
  const geo = new THREE.BufferGeometry(), P = new Float32Array((NR + 1) * (NS + 1) * 3), Uv = new Float32Array((NR + 1) * (NS + 1) * 2), idx = []; for (let i = 0; i < NR; i++) for (let j = 0; j < NS; j++) { const a = i * (NS + 1) + j, b = a + NS + 1; idx.push(a, a + 1, b, b, a + 1, b + 1); }
  geo.setAttribute('position', new THREE.BufferAttribute(P, 3)); geo.setAttribute('normal', new THREE.BufferAttribute(new Float32Array(P.length), 3)); geo.setAttribute('uv', new THREE.BufferAttribute(Uv, 2)); geo.setIndex(idx);
  const body = new THREE.Mesh(geo, bodyM); body.frustumCulled = false; body.castShadow = body.receiveShadow = true; G.add(body);
  const hornM = patch(new THREE.MeshStandardMaterial({ name: 'dhorn', color: '#d8a648', roughness: 0.4 }), 1.0), NF = 58;
  const spikes = new THREE.InstancedMesh(new THREE.ConeGeometry(0.30, 1.5, 6).scale(0.42, 1, 1).rotateX(-0.65).translate(0, 0.45, -0.2), hornM, NF); spikes.frustumCulled = false; spikes.castShadow = true; G.add(spikes);
  // head
  const head = new THREE.Group(); head.add(headModel); G.add(head); const B = dressBeast(headModel, { eye: '#ffc020', emberCol: '#ffb020', ember: 3 }); headModel.traverse(o => { if (o.isMesh) { o.frustumCulled = false; if (o.material.name.startsWith('beast_flesh')) { o.material.roughness = 0.62; o.material.clearcoat = 0.1; } o.material.name = 'h' + o.material.name; patch(o.material, 2.6, B.eyes.includes(o.material)); } });
  // the eyes sit deep under the brow: bigger, further out, with a glow that shows in the dark
  const eyeGl = []; headModel.traverse(o => { if (!o.isMesh || !B.eyes.includes(o.material)) return; o.geometry.computeBoundingBox(); const e = o.geometry.boundingBox.getCenter(new THREE.Vector3()), s = Math.sign(e.x), k = 1.12, to = new THREE.Vector3(e.x + s * 0.03, e.y + 0.05, e.z + 0.09); o.scale.setScalar(k); o.position.copy(to).addScaledVector(e, -k);
    const sp = new THREE.Sprite(new THREE.SpriteMaterial({ map: glowTex, color: '#ffb020', blending: THREE.AdditiveBlending, transparent: true, depthWrite: false, depthTest: false, fog: false, opacity: 0 })); sp.position.copy(to); sp.scale.setScalar(0.8); sp.visible = false; head.add(sp); eyeGl.push(sp); });
  // wings: skin with veins, see-through against the light
  const wm = document.createElement('canvas'); wm.width = wm.height = 512; { const g = wm.getContext('2d'), r = rnd(9); const gr = g.createLinearGradient(0, 0, 512, 512); gr.addColorStop(0, '#3a1f6a'); gr.addColorStop(0.5, '#6a2f92'); gr.addColorStop(1, '#b04a7a'); g.fillStyle = gr; g.fillRect(0, 0, 512, 512); for (let k = 0; k < 90; k++) { let x = r() * 512, y = r() * 512, a = r() * 6; g.strokeStyle = `rgba(${r() < 0.5 ? '30,10,50' : '230,140,170'},${0.15 + r() * 0.25})`; g.lineWidth = 1 + r() * 2.5; g.beginPath(); g.moveTo(x, y); for (let i = 0; i < 16; i++) { a += (r() - 0.5) * 0.9; x += Math.cos(a) * 14; y += Math.sin(a) * 14; g.lineTo(x, y); } g.stroke(); } }
  const wt = new THREE.CanvasTexture(wm); wt.colorSpace = THREE.SRGBColorSpace; wt.wrapS = wt.wrapT = THREE.RepeatWrapping;
  const wmat = { membrane: new THREE.MeshStandardMaterial({ name: 'wmem', map: wt, roughness: 0.7, side: THREE.DoubleSide, emissive: '#ffffff', emissiveMap: wt, emissiveIntensity: 0.22 }), wingbone: new THREE.MeshStandardMaterial({ name: 'wbone', color: '#4a3490', roughness: 0.45 }), wingtip: new THREE.MeshStandardMaterial({ name: 'wtip', color: '#e0b050', roughness: 0.4 }), wingedge: new THREE.MeshStandardMaterial({ name: 'wedge', color: '#9a78e0', roughness: 0.5, emissive: '#5a30a0', emissiveIntensity: 0.4 }) }; for (const m of Object.values(wmat)) patch(m, 0.9);
  const wings = [1, -1].map(s => { const piv = new THREE.Group(), w = wingModel.clone(true); w.traverse(o => { if (!o.isMesh) return; const g = o.geometry = o.geometry.clone(), p = g.attributes.position, uv = new Float32Array(p.count * 2); for (let i = 0; i < p.count; i++) { uv[i * 2] = p.getX(i) * 0.22; uv[i * 2 + 1] = p.getY(i) * 0.22; } g.setAttribute('uv', new THREE.BufferAttribute(uv, 2)); o.material = wmat[o.material.name] || wmat[o.material.name.split('_')[0]] || wmat.wingbone; o.frustumCulled = false; o.castShadow = true; }); piv.add(w); piv.userData.s = s; G.add(piv); return piv; });
  // arms: two scaled limbs and a hand with four claws
  const limb = (r0, r1) => { const pts = []; for (let i = 0; i <= 14; i++) { const u = i / 14; pts.push(new THREE.Vector2((lerp(r0, r1, u) + 0.22 * r0 * Math.sin(PI * Math.min(1, u * 1.6)) ** 2) * (i === 0 || i === 14 ? 0.6 : 1), u)); } return new THREE.LatheGeometry(pts, 18); };
  const armM = patch(new THREE.MeshPhysicalMaterial({ name: 'darm', map: map.clone(), bumpMap: map, bumpScale: 3, roughness: 0.45, clearcoat: 0.3 }), 0.8); armM.map.repeat.set(0.3, 0.6); armM.map.needsUpdate = true;
  const handG = (() => { const g = [new THREE.SphereGeometry(0.62, 18, 12).scale(1.15, 0.6, 1.1)]; for (let k = 0; k < 4; k++) { const a = (k - 1.5) * 0.42; g.push(new THREE.CapsuleGeometry(0.22, 0.75, 5, 10).rotateX(PI / 2 - 0.12).translate(0, -0.08, 0.85).rotateY(a)); } return mergeGeometries(g.map(x => x.index ? x.toNonIndexed() : x)); })();
  const clawG = (() => { const g = []; for (let k = 0; k < 4; k++) { const a = (k - 1.5) * 0.42; g.push(new THREE.ConeGeometry(0.19, 0.95, 9).rotateX(PI / 2 + 0.45).translate(0, -0.18, 1.75).rotateY(a)); } return mergeGeometries(g); })();
  const arms = [1, -1].map(s => { const o = { s, a: new THREE.Mesh(limb(0.62, 0.42), armM), b: new THREE.Mesh(limb(0.50, 0.30), armM), h: new THREE.Group() }; o.h.add(new THREE.Mesh(handG, armM), new THREE.Mesh(clawG, hornM)); G.add(o.a, o.b, o.h); for (const m of [o.a, o.b, ...o.h.children]) { m.castShadow = true; m.frustumCulled = false; } return o; });

  const T = v3(), S_ = v3(), Bk = v3(), a = v3(), b = v3(), c = v3(), q = new THREE.Quaternion(), q2 = new THREE.Quaternion(), d = new THREE.Object3D(), M = new THREE.Matrix4(), UP = v3(0, 1, 0);
  // frame at u: centre, tangent T (towards the head), side S_ (its left), back Bk (away from the belly)
  function frame(D, C, u) { C.getPointAt(clamp01(u), a); C.getTangentAt(clamp01(u), T); Bk.set(...listAt(D.bel, u)).negate(); Bk.addScaledVector(T, -Bk.dot(T)).normalize(); S_.crossVectors(Bk, T).normalize(); return a; }
  function stretch(o, p0, p1, w) { o.position.copy(p0); b.copy(p1).sub(p0); const L = b.length(); o.quaternion.setFromUnitVectors(UP, b.normalize()); o.scale.set(w, L, w); }

  function update(t, D, X) { G.visible = !!D; if (!D) return null; G.position.x = X; U.time.value = t; U.crack.value = D.crack || 0; U.dis.value = D.dis || 0; U.neon.value = D.neon || 0; U.dark.value = D.dark || 0;
    const C = curveOf(D.pts); C.arcLengthDivisions = 160; const L = C.getLength(), vk = L / (D.r * 7.5);
    for (let i = 0; i <= NR; i++) { const u = i / NR; frame(D, C, u); const br = 1 + 0.02 * Math.sin(t * 2.2 - u * 9), R = radiusAt(D, u) * br; for (let j = 0; j <= NS; j++) { const an = j / NS * PI * 2, cs = Math.cos(an), sn = Math.sin(an), k = (i * (NS + 1) + j) * 3, bl = 1 - 0.10 * Math.max(0, -cs); P[k] = a.x + (Bk.x * cs * bl + S_.x * sn) * R; P[k + 1] = a.y + (Bk.y * cs * bl + S_.y * sn) * R; P[k + 2] = a.z + (Bk.z * cs * bl + S_.z * sn) * R; const w = k / 3 * 2; Uv[w] = j / NS; Uv[w + 1] = u * vk; } }
    geo.attributes.position.needsUpdate = geo.attributes.uv.needsUpdate = true; geo.computeVertexNormals();
    { const n = geo.attributes.normal; for (let i = 0; i <= NR; i++) { const p = i * (NS + 1), e = p + NS; const x = n.getX(p) + n.getX(e), y = n.getY(p) + n.getY(e), z = n.getZ(p) + n.getZ(e), l = Math.hypot(x, y, z) || 1; n.setXYZ(p, x / l, y / l, z / l); n.setXYZ(e, x / l, y / l, z / l); } }
    for (let i = 0; i < NF; i++) { const u = 0.02 + 0.93 * i / (NF - 1); frame(D, C, u); const R = radiusAt(D, u); d.position.copy(a).addScaledVector(Bk, R * 0.96); M.makeBasis(S_, Bk, T); d.quaternion.setFromRotationMatrix(M); d.scale.setScalar(R * (i % 2 ? 0.62 : 0.46)); d.updateMatrix(); spikes.setMatrixAt(i, d.matrix); } spikes.instanceMatrix.needsUpdate = true;
    // head
    { frame(D, C, 1); const R = radiusAt(D, 1), s = R / 0.60 * (D.headS || 1); head.position.copy(a); head.scale.setScalar(s); if (D.aim) { b.set(...D.aim).sub(a).normalize(); } else b.copy(T); S_.crossVectors(UP, b).normalize(); c.crossVectors(b, S_); M.makeBasis(S_, c, b); head.quaternion.setFromRotationMatrix(M); if (D.nod) head.rotateX(D.nod); if (D.tilt) head.rotateZ(D.tilt); head.position.addScaledVector(b, s * 0.95); B.jaw.rotation.x = D.jaw ?? 0.12; B.ember.value = D.ember ?? 3; B.eyes.forEach(m => { m.emissiveIntensity = D.eyes ?? 2.6; }); for (const sp of eyeGl) { sp.visible = (D.eyeGlow || 0) > 0.01; sp.material.opacity = D.eyeGlow || 0; } }
    // wings
    const W = D.wing; wings.forEach(w => { w.visible = !!W && W.open > 0.01; if (!w.visible) return; const s = w.userData.s; frame(D, C, W.u); const R = radiusAt(D, W.u); w.position.copy(a).addScaledVector(S_, s * R * 0.72).addScaledVector(Bk, R * 0.55); const sc = (W.s || 1) * D.r, o = W.open;
      // wing plane: x = outwards, y = up along the body (pitch lays it back), z = towards the belly
      M.makeBasis(S_, T, c.copy(Bk).negate()); if (S_.dot(c.crossVectors(T, c.copy(Bk).negate())) < 0) M.makeBasis(S_, T, Bk); w.quaternion.setFromRotationMatrix(M); w.rotateX(W.pitch || 0); w.rotateY(s * ((W.sweep || 0) + (1 - o) * 1.15)); w.rotateZ(s * ((W.flap || 0) - (1 - o) * 0.9)); w.scale.set(s * sc * (0.45 + 0.55 * o), sc * (0.6 + 0.4 * o), sc); });
    // arms
    const A = D.arms; arms.forEach((o, i) => { const on = !!A; o.a.visible = o.b.visible = o.h.visible = on; if (!on) return; frame(D, C, A.u); const R = radiusAt(D, A.u), w = (A.r || 0.5) * D.r; const sh = v3().copy(a).addScaledVector(S_, o.s * R * 0.78).addScaledVector(Bk, -R * 0.15), ft = v3(...A.feet[1 - i]), mid = v3().addVectors(sh, ft).multiplyScalar(0.5); const dist = sh.distanceTo(ft); mid.addScaledVector(S_, o.s * dist * 0.22).addScaledVector(UP, dist * (A.knee ?? 0.16)).addScaledVector(Bk, dist * 0.10); stretch(o.a, sh, mid, w * 1.35); stretch(o.b, mid, ft, w * 1.3); o.h.position.copy(ft); o.h.scale.setScalar(w * 1.25); o.h.rotation.set(A.tip ?? 0, Math.atan2(-Bk.x, -Bk.z) + o.s * 0.15, 0, 'YXZ'); });
    // where the number sits: on the chest, facing away from the belly
    frame(D, C, D.numU ?? 0.6); const R = radiusAt(D, D.numU ?? 0.6); const n = { p: v3().copy(a).addScaledVector(Bk, -R * 1.06), q: new THREE.Quaternion(), R }; c.copy(Bk).negate(); b.copy(T); S_.crossVectors(b, c).normalize(); M.makeBasis(S_, b, c); n.q.setFromRotationMatrix(M); n.p.x += X; return n; }
  // a point on the skin (for the burst into numbers)
  function skin(i) { const k = Math.floor((Math.sin(i * 78.233) * 43758.5453 % 1 + 1) % 1 * (NR + 1) * (NS + 1)) * 3; return [P[k], P[k + 1], P[k + 2]]; }
  return { update, skin, U, G, B };
}
