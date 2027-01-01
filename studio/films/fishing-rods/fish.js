// The two giants of "In This Town, You Can Fish for ANYTHING": the monster (S.mon) and the biggest catch of the contest (S.bf).
//   S.mon / S.bf = { p, r: [x, y, z], s, jaw 0..1, look: [yaw, pitch], wag, wagV, fins, glow, blink 0..1, bend }   r default [0, PI, 0] = facing -z (the town)
// pt(part, [x, y, z]) = a point of the body in the world, in the sculpt's own coordinates (x, up, forward).
import * as THREE from 'three';
import { eyeTextures } from './beast.js';
import { NOISE } from './fx.js';
import { v3, clamp01, lerp } from './util.js';

export function buildFish({ parent, gltf, eye, slit = false, glass = false, hinge, jawMax = 0.75, F0 = 0.4, wagK = 0.05 }) {
  const root = new THREE.Group(); root.visible = false; parent.add(root); const src = gltf.scene; root.add(src); 
  src.traverse(o => { if (o.isMesh && o.material.name.startsWith('eye')) { o.geometry = o.geometry.clone(); o.geometry.computeBoundingSphere(); const c = o.geometry.boundingSphere.center.clone(); o.geometry.translate(-c.x, -c.y, -c.z); o.position.add(c); } });   // eyes turn round their own middle
  src.updateMatrixWorld(true);
  const U = { wT: { value: 0 }, wA: { value: 0 }, wB: { value: 0 }, glow: { value: 1 }, wet: { value: 0.2 } }, N = {}, ORG = {}, eyes = [];
  src.traverse(o => { if (o.name) { N[o.name] = o; ORG[o.name] = o.getWorldPosition(v3()); } });
  // the body bends like a fish: a wave that grows towards the tail (-z = behind)
  const BEND = `uniform float wT, wA, wB; uniform vec3 uO; vec3 bendF(vec3 p){ vec3 q = p + uO; float k = max(0., -q.z - ${F0.toFixed(2)}); float w = wA * k * k * ${wagK.toFixed(3)} * sin(wT + q.z * .62) + wB * k * k * .055; q.x += w; return q - uO; }`;
  const patch = (m, org, frag) => { m.onBeforeCompile = sh => { Object.assign(sh.uniforms, U, { uO: { value: org } }); sh.vertexShader = sh.vertexShader.replace('void main() {', BEND + 'varying vec3 vR;\nvoid main() { vR = position + uO;').replace('#include <begin_vertex>', 'vec3 transformed = bendF(position);'); if (frag) sh.fragmentShader = frag(sh.fragmentShader); }; m.customProgramCacheKey = () => 'fish' + m.name + F0 + glass; };
  const tex = eyeTextures(eye, { slit, glow: 0.9 });
  src.traverse(o => { if (!o.isMesh) return; const n = o.material.name, m = o.material = new THREE.MeshPhysicalMaterial({ name: n, vertexColors: !!o.geometry.attributes.color }); o.castShadow = o.receiveShadow = true; o.frustumCulled = false;
    let host = o; while (host && !(host.name in ORG)) host = host.parent; const org = ORG[host?.name] || v3();
    if (n.startsWith('eye')) { Object.assign(m, { map: tex.map, emissiveMap: tex.glow, emissiveIntensity: 1.2, roughness: 0.04, clearcoat: 1 }); m.emissive.set('#fff'); eyes.push({ o: host, m }); return; }
    if (n.startsWith('glass')) { Object.assign(m, { roughness: 0.06, clearcoat: 1, transparent: true, opacity: 0.93 }); m.emissive.set('#fff');
      // stained glass: panes of colour between lead lines, lit from inside
      patch(m, org, f => f.replace('void main() {', `uniform float glow; varying vec3 vR; ${NOISE}\nvec3 cell(vec3 p){ float d1 = 9., d2 = 9., id = 0.; vec3 ip = floor(p); for (int x = -1; x <= 1; x++) for (int y = -1; y <= 1; y++) for (int z = -1; z <= 1; z++) { vec3 g = ip + vec3(x, y, z); vec3 s = g + .5 + .38 * (vec3(nh(g), nh(g + 17.), nh(g + 31.)) * 2. - 1.); float d = distance(p, s); if (d < d1) { d2 = d1; d1 = d; id = nh(g + 5.); } else if (d < d2) d2 = d; } return vec3(d2 - d1, id, d1); }\nvec3 pal(float h){ return h < .17 ? vec3(1., .16, .10) : h < .34 ? vec3(1., .62, .08) : h < .5 ? vec3(.05, .72, .42) : h < .68 ? vec3(.06, .36, 1.) : h < .84 ? vec3(.55, .16, .95) : vec3(1., .28, .58); }\nvoid main() {`)
        .replace('#include <color_fragment>', '#include <color_fragment>\nvec3 cl = cell(vR * vec3(6.5, 4.6, 6.5)); float lead = 1. - smoothstep(.05, .11, cl.x); vec3 pc = pal(cl.y) * (.75 + .5 * n3(vR * 9.)); diffuseColor.rgb = mix(pc, vec3(.03, .035, .05), lead); diffuseColor.a = mix(diffuseColor.a, 1., lead);')
        .replace('#include <emissivemap_fragment>', 'totalEmissiveRadiance = mix(pc, vec3(0.), lead) * glow * (.55 + .45 * (1.-smoothstep(0.,.6,cl.z)));')); return; }
    if (n.startsWith('fin')) { m.side = THREE.DoubleSide; m.roughness = 0.5; m.transparent = true; m.opacity = 0.93; m.emissive.set(glass ? '#1a8a88' : '#ff7a2a'); m.emissiveIntensity = glass ? 0.16 : 0.12; patch(m, org); }
    else { m.roughness = n.startsWith('horn_moss') || n.startsWith('horn_growth') ? 0.85 : n.startsWith('tooth') ? 0.2 : 0.40; m.clearcoat = n.startsWith('beast') ? (glass ? 0.22 : 0.5) : 0.1; m.clearcoatRoughness = 0.22; if (n.startsWith('beast')) { m.iridescence = glass ? 0.25 : 0.55; m.iridescenceIOR = 1.5; } patch(m, org); }
    const dm = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking }); dm.name = m.name; patch(dm, org); o.customDepthMaterial = dm; });
  // eyelids: a half sphere in the colour of the skin
  const lidM = new THREE.MeshStandardMaterial({ color: glass ? '#1f5a68' : '#e0582a', roughness: 0.5 });
  const lids = eyes.map(({ o }) => { o.geometry?.computeBoundingSphere(); const g = o.isMesh ? o : o.children[0]; g.geometry.computeBoundingSphere(); const R = g.geometry.boundingSphere.radius * 1.045, L = new THREE.Group(); L.position.copy(o.position); o.parent.add(L); const h = new THREE.Mesh(new THREE.SphereGeometry(R, 32, 16, 0, Math.PI * 2, 0, Math.PI / 2), lidM); h.castShadow = true; L.add(h); L.rotation.y = Math.sign(o.position.x) * 0.55; return h; });
  const q0 = eyes.map(({ o }) => o.quaternion.clone()), e = new THREE.Euler(), q = new THREE.Quaternion(), jaw = N.DragonJaw, fL = N.FinL, fR = N.FinR;
  function update(t, o, X = 0) { root.visible = !!o; if (!o) return; root.position.set((o.p?.[0] || 0) + X, o.p?.[1] || 0, o.p?.[2] || 0); root.rotation.set(o.r?.[0] || 0, o.r?.[1] ?? Math.PI, o.r?.[2] || 0, 'YXZ'); root.scale.setScalar(o.s || 10); if (o.shake) root.position.x += o.shake * (o.s || 10) * 0.02 * Math.sin(t * 47);
    U.wT.value = t * (o.wagV ?? 2.2) % (Math.PI * 2000); U.wA.value = o.wag ?? 1; U.wB.value = o.bend || 0; U.glow.value = o.glow ?? 0.7;
    if (jaw) jaw.rotation.x = clamp01(o.jaw ?? 0.05) * jawMax; const L = o.look || [0, 0]; eyes.forEach(({ o: b, m }, i) => { b.quaternion.setFromEuler(e.set(L[1], L[0], 0, 'YXZ')).multiply(q0[i]); m.emissiveIntensity = o.eye ?? 1.0; });
    const bl = clamp01(Math.max(o.blink ?? 0, t % 4.7 < 0.14 && !o.stare ? 1 : 0)); lids.forEach(h => { h.rotation.x = lerp(-0.95 + (o.brow || 0) * 0.55, 1.0, bl); });
    const f = Math.sin(t * (o.finV ?? 1.7)) * (o.fins ?? 1); if (fL) fL.rotation.set(0.18 * f, 0, 0.28 * f + (o.finUp || 0)); if (fR) fR.rotation.set(0.18 * f, 0, -0.28 * f - (o.finUp || 0)); root.updateMatrixWorld(true); }
  const pt = (n, p) => (N[n] || root).localToWorld(v3(...p).sub(ORG[n] || v3()));
  return { root, N, ORG, U, update, pt };
}
