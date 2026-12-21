// The world of "The Lighthouse at the End of the World": the night sky (stars, moon, storm clouds, dawn), the glowing sea
// (translucent, so the fish and jellyfish under it show), the seabed, the rock island with the striped lighthouse, the
// keeper's cottage, the dock and boats; the stairway set inside the tower and the underwater set with the sunken ship.
// Everything animates from t only (update(t, S) with the state S the engine computes per frame).
import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { rnd, noise2, noise3, fbm2, fbm3, lerp, clamp01, ramp, v3, TOWER, DOCK, MOOR, COTTAGE, SUNK, INT, UW, STEP_H, STEP_A, rockY } from './util.js';

const PI = Math.PI;
const NOISE = `float h(vec2 p){ return fract(sin(dot(p, vec2(127.1,311.7)))*43758.5453); }
  float n(vec2 p){ vec2 i=floor(p), f=fract(p); f=f*f*(3.-2.*f); return mix(mix(h(i),h(i+vec2(1,0)),f.x), mix(h(i+vec2(0,1)),h(i+vec2(1,1)),f.x), f.y); }
  float fb(vec2 p){ return n(p) * .5 + n(p * 2.1) * .25 + n(p * 4.3) * .125 + n(p * 8.7) * .0625; }`;

export function buildWorld({ scene, tm, std, TEX, glowTex, softTex }) {
  const W = new THREE.Group(); scene.add(W);
  const anim = [];
  const mesh = (g, m, parent = W, x = 0, y = 0, z = 0, cast = true) => { const o = new THREE.Mesh(g, m); o.position.set(x, y, z); o.castShadow = cast; o.receiveShadow = true; parent.add(o); return o; };
  const glowM = (c, i = 2.5) => new THREE.MeshStandardMaterial({ color: c, emissive: c, emissiveIntensity: i, roughness: 0.4 });
  const addM = (c, o = 1) => new THREE.MeshBasicMaterial({ color: c, transparent: true, opacity: o, depthWrite: false, blending: THREE.AdditiveBlending, fog: false });
  const sprite = (c, s, parent = W, p = [0, 0, 0], o = 1) => { const sp = new THREE.Sprite(new THREE.SpriteMaterial({ map: glowTex, color: c, transparent: true, opacity: o, depthWrite: false, blending: THREE.AdditiveBlending, fog: false })); sp.scale.setScalar(s); sp.position.set(...p); parent.add(sp); return sp; };

  const MAT = {
    rock: tm('rock', '#5a5660'), rockDk: tm('rock', '#3c3a44'), rockWet: tm('rock', '#2e3340', { roughness: 0.55 }),
    white: tm('plaster', '#f0ece4'), red: tm('plaster', '#c22a2a'), stone: tm('rock', '#8a8478'),
    wood: tm('wood', '#8a6038'), woodDk: tm('wood', '#4a3220'), woodPale: tm('wood', '#b89060'), roof: tm('tiles', '#7a2820'),
    iron: new THREE.MeshStandardMaterial({ color: '#2a2c30', metalness: 0.8, roughness: 0.45 }),
    brass: new THREE.MeshStandardMaterial({ color: '#c8963a', metalness: 1, roughness: 0.3 }),
    black: tm('wood', '#141418'), rope: tm('canvas', '#c9a870'), canvas: tm('canvas', '#d8ccb0'),
    glassWarm: glowM('#ffb860', 1.6), weed: new THREE.MeshStandardMaterial({ color: '#2a5a3a', roughness: 0.8, side: THREE.DoubleSide }),
  };

  // ======================= sky: stars, moon, clouds, storm, dawn =======================
  const skyU = { time: { value: 0 }, storm: { value: 0 }, flash: { value: 0 }, dawn: { value: 0 }, gold: { value: 0 }, moonDir: { value: v3(-0.35, 0.42, 0.84).normalize() } };
  const sky = new THREE.Mesh(new THREE.SphereGeometry(5000, 48, 24), new THREE.ShaderMaterial({
    side: THREE.BackSide, depthWrite: false, fog: false, uniforms: skyU,
    vertexShader: 'varying vec3 vp; void main(){ vp = normalize(position); gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.); }',
    fragmentShader: `uniform float time, storm, flash, dawn, gold; uniform vec3 moonDir; varying vec3 vp; ${NOISE}
      void main(){ float y = vp.y;
        vec3 top = mix(vec3(0.004, 0.008, 0.03), vec3(0.018, 0.004, 0.04), storm);
        vec3 mid = mix(vec3(0.02, 0.05, 0.12), vec3(0.06, 0.012, 0.1), storm);
        vec3 low = mix(vec3(0.05, 0.12, 0.2), vec3(0.1, 0.03, 0.14), storm);
        top = mix(top, vec3(0.05, 0.1, 0.25), dawn); mid = mix(mid, vec3(0.35, 0.3, 0.45), dawn); low = mix(low, vec3(1.0, 0.55, 0.3), dawn);
        vec3 c = y < 0.1 ? mix(low, mid, smoothstep(-0.05, 0.1, y)) : mix(mid, top, smoothstep(0.1, 0.65, y));
        // stars + milky band
        vec2 sp = vp.xz / (vp.y + 1.0) * 220.; vec2 ci = floor(sp); float st = step(0.985, h(ci)) * smoothstep(0.35, 0.0, length(fract(sp) - 0.5)) * (0.6 + 0.4 * sin(time * 3. + h(ci + 7.) * 40.));
        float band = smoothstep(0.25, 0.0, abs(vp.x * 0.7 + vp.z * 0.3 - 0.1)) * fb(vp.xz * 6.);
        c += (vec3(0.9, 0.95, 1.0) * st + vec3(0.12, 0.14, 0.3) * band * 0.25) * smoothstep(0.02, 0.2, y) * (1. - storm) * (1. - dawn * 0.9);
        // moon
        float md = dot(vp, moonDir);
        c += vec3(1.0, 0.96, 0.85) * smoothstep(0.9996, 0.9998, md) * (1. - storm) * 2.5 + vec3(0.3, 0.4, 0.6) * pow(max(md, 0.), 60.) * 0.35 * (1. - storm);
        // clouds
        vec2 q = vp.xz / max(0.08, vp.y + 0.15) * 1.3 + vec2(time * (0.006 + storm * 0.05), time * storm * 0.02);
        float cl = fb(q) + fb(q * 2.3 + time * storm * 0.03) * 0.5;
        float cover = 0.35 + storm * 0.6;
        float m = smoothstep(1.25 - cover, 1.45 - cover * 0.5, cl) * smoothstep(0.0, 0.2, y);
        vec3 cc = mix(vec3(0.05, 0.07, 0.12), vec3(0.16, 0.05, 0.22), storm) * (0.7 + 0.5 * fb(q * 3.));
        cc += vec3(0.6, 0.55, 0.9) * flash * (0.4 + fb(q * 2.)) ;
        cc += vec3(0.2, 0.28, 0.4) * pow(max(md, 0.), 8.) * (1. - storm) * 0.6;
        cc = mix(cc, vec3(1.0, 0.6, 0.45) * (0.6 + 0.4 * fb(q * 3.)), dawn * 0.8);
        c = mix(c, cc, m * 0.92);
        c += vec3(0.5, 0.45, 0.8) * flash * 0.25 * smoothstep(-0.1, 0.5, y);
        c += vec3(1.0, 0.75, 0.3) * gold * 0.15 * smoothstep(0.4, -0.05, y);
        gl_FragColor = vec4(c, 1.); }`,
  }));
  sky.renderOrder = -10; scene.add(sky);

  // ======================= the sea =======================
  const seaU = {
    time: { value: 0 }, swell: { value: 0.5 }, glow: { value: 1 }, black: { value: 0 }, rainbow: { value: 0 }, flash: { value: 0 }, dawn: { value: 0 },
    beamA: { value: 0 }, beamOn: { value: 1 }, sunk: { value: 1 }, sunkC: { value: new THREE.Vector2(SUNK.x, SUNK.z) }, alpha: { value: 0.6 },
    fogCol: { value: new THREE.Color('#0a1424') }, fogNear: { value: 200 }, fogFar: { value: 2600 }, storm: { value: 0 },
    shipP: { value: new THREE.Vector3(0, 0, -9999) },
  };
  const seaG = new THREE.PlaneGeometry(6000, 6000, 500, 500); seaG.rotateX(-PI / 2);
  const sea = new THREE.Mesh(seaG, new THREE.ShaderMaterial({
    uniforms: seaU, fog: false, transparent: true,
    vertexShader: `uniform float time, swell; varying vec3 vW; varying vec3 vN;
      vec3 wave(vec2 p){ vec3 r = vec3(0.);
        vec4 W[4]; W[0] = vec4(0.8, 0.6, 0.045, 0.55); W[1] = vec4(-0.4, 0.9, 0.07, 0.32); W[2] = vec4(0.95, -0.3, 0.11, 0.2); W[3] = vec4(-0.7, -0.7, 0.03, 0.7);
        for (int i = 0; i < 4; i++) { vec2 d = normalize(W[i].xy); float k = W[i].z, a = W[i].w * swell, ph = dot(d, p) * k + time * sqrt(9.8 * k);
          r.x += a * sin(ph); r.y += a * k * cos(ph) * d.x; r.z += a * k * cos(ph) * d.y; }
        return r; }
      void main(){ vec4 w = modelMatrix * vec4(position, 1.);
        float fade = 1. - smoothstep(500., 2200., length(w.xz - cameraPosition.xz));
        vec3 hh = wave(w.xz) * fade; w.y += hh.x; vN = normalize(vec3(-hh.y, 1., -hh.z)); vW = w.xyz;
        gl_Position = projectionMatrix * viewMatrix * w; }`,
    fragmentShader: `uniform float time, glow, black, rainbow, flash, dawn, beamA, beamOn, sunk, alpha, fogNear, fogFar, storm, swell; uniform vec2 sunkC; uniform vec3 fogCol, shipP;
      varying vec3 vW; varying vec3 vN; ${NOISE}
      void main(){
        vec3 V = normalize(cameraPosition - vW); float dist = length(cameraPosition - vW);
        float det = 1. - smoothstep(40., 600., dist);
        vec2 p = vW.xz; float tt = time * (1. + storm);
        float a1 = fb(p * 0.3 + vec2(tt * 0.25, tt * 0.15)), a2 = fb(p * 0.3 + vec2(0.25, 0.) + vec2(tt * 0.25, tt * 0.15)), a3 = fb(p * 0.3 + vec2(0., 0.25) + vec2(tt * 0.25, tt * 0.15));
        float b1 = fb(p * 1.2 - vec2(tt * 0.4, tt * 0.2)), b2 = fb(p * 1.2 + vec2(0.25, 0.) - vec2(tt * 0.4, tt * 0.2)), b3 = fb(p * 1.2 + vec2(0., 0.25) - vec2(tt * 0.4, tt * 0.2));
        vec3 N = normalize(vN + vec3((a1 - a2) * 1.3 + (b1 - b2) * 0.7, 0., (a1 - a3) * 1.3 + (b1 - b3) * 0.7) * det * (1. + storm));
        float fres = 0.04 + 0.96 * pow(clamp(1. - dot(N, V), 0., 1.), 5.);
        vec3 R = reflect(-V, N);
        vec3 skyc = mix(mix(vec3(0.03, 0.07, 0.14), vec3(0.1, 0.03, 0.14), storm), vec3(0.9, 0.55, 0.4), dawn * smoothstep(0.3, 0.0, R.y));
        skyc += vec3(0.5, 0.45, 0.8) * flash;
        vec3 body = mix(vec3(0.004, 0.02, 0.045), vec3(0.01, 0.05, 0.08), a1 * det);
        body = mix(body, vec3(0.03, 0.015, 0.05), storm * 0.6);
        vec3 c = mix(body, skyc, fres);
        // moon glitter
        vec3 md = normalize(vec3(-0.35, 0.42, 0.84));
        c += vec3(0.9, 0.9, 1.0) * pow(max(dot(R, md), 0.), 300.) * 3. * (1. - storm) * (1. - black);
        // bioluminescence: bands of blue-green light and sparkling dots, brightest near the island
        float rI = length(p);
        float near = 0.35 + 0.65 * smoothstep(260., 30., rI);
        float bands = smoothstep(0.42, 0.78, fb(p * 0.035 + vec2(time * 0.02, -time * 0.015))) * 0.7 + smoothstep(0.55, 0.85, fb(p * 0.11 - time * 0.04)) * 0.5;
        vec3 bio = mix(vec3(0.0, 0.55, 0.9), vec3(0.05, 0.95, 0.55), fb(p * 0.02 + 3.));
        vec2 gq = p / 2.2; vec2 ip = floor(gq); vec2 fp = fract(gq) - 0.5 - 0.3 * vec2(h(ip) - 0.5, h(ip + 3.) - 0.5);
        float dots = step(0.8, h(ip + 11.)) * smoothstep(0.12, 0.0, length(fp)) * (0.5 + 0.5 * sin(time * 3. + h(ip) * 30.));
        float foamR = smoothstep(4., 0., abs(rI - 27. - (fb(p * 0.1 + time * 0.2) - 0.5) * 8.)) * smoothstep(0.3, 0.7, fb(p * 0.6 + time * 0.5));
        c += bio * (bands * 0.45 + 0.05 + dots * 1.6 * det) * glow * near;
        c += vec3(0.3, 1.0, 0.9) * foamR * glow * 0.6;
        // rainbow light at the end: every colour of sea creature
        float hue = fb(p * 0.02 + time * 0.03) * 6.28 + time * 0.2;
        vec3 rb = 0.5 + 0.5 * cos(vec3(0., 2.1, 4.2) + hue);
        c += rb * (smoothstep(0.45, 0.8, fb(p * 0.05 - time * 0.05)) * 0.8 + dots * 2. * det + 0.08) * rainbow * near;
        // foam on wave crests and around the rocks (storm)
        float crest = smoothstep(0.55, 1.0, (vW.y / max(0.3, swell * 1.5)) * 0.5 + 0.5) * smoothstep(0.4, 0.75, fb(p * 0.5 + time * 0.3));
        float rockFoam = smoothstep(6., 0., abs(rI - 26. - (fb(p * 0.12 + time * 0.4) - 0.5) * 10.));
        c = mix(c, vec3(0.75, 0.7, 0.85) * (0.4 + flash), clamp(crest * storm * 0.8 + rockFoam * storm * 0.7, 0., 1.) * (1. - black * 0.4));
        // the lighthouse beam on the water: a golden path where it points
        float ang = atan(p.x, p.y); float da = abs(mod(ang - beamA + 3.14159, 6.28318) - 3.14159); float da2 = abs(mod(ang - beamA, 6.28318) - 3.14159);
        float bm = (exp(-da * da * 140.) + exp(-da2 * da2 * 140.)) * smoothstep(20., 60., rI) * smoothstep(900., 150., rI);
        c += vec3(1.0, 0.75, 0.35) * bm * beamOn * (0.15 + 0.35 * fres + 0.4 * dots);
        // ink: the light leaves the sea
        c = mix(c, vec3(0.002, 0.003, 0.008) + skyc * fres * 0.4, black);
        // the glow of the sunken ship's crystal under the water (it shines even when the sea goes black)
        float sd = length(p - sunkC);
        c += vec3(0.3, 0.9, 1.0) * sunk * (smoothstep(22., 0., sd) * 0.5 + smoothstep(6., 0., sd) * 0.8 + dots * smoothstep(30., 0., sd) * 1.5) * (0.75 + 0.25 * sin(time * 2.));
        // a ring of dark water around the black ship
        c *= 1. - 0.6 * smoothstep(40., 8., length(p - shipP.xz)) * (1. - rainbow);
        float fg = smoothstep(fogNear, fogFar, dist);
        float al = mix(alpha, 0.97, max(fres, max(black, storm * 0.85)));
        al = mix(al, 1., smoothstep(60., 220., dist));
        gl_FragColor = vec4(mix(c, fogCol, fg), al);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }`,
  }));
  sea.renderOrder = 10; scene.add(sea);

  // the seabed under the translucent sea: dark sand with glowing specks and coral near the island
  const bedU = { time: { value: 0 }, glow: { value: 1 }, rainbow: { value: 0 }, black: { value: 0 } };
  const bedG = new THREE.PlaneGeometry(900, 900, 120, 120); bedG.rotateX(-PI / 2);
  { const p = bedG.attributes.position; for (let i = 0; i < p.count; i++) { const x = p.getX(i), z = p.getZ(i), r = Math.hypot(x, z); p.setY(i, -18 + Math.min(10, Math.max(0, 34 - r) * 0.5) + (fbm2(x * 0.03, z * 0.03) - 0.5) * 6); } bedG.computeVertexNormals(); }
  const bed = new THREE.Mesh(bedG, new THREE.ShaderMaterial({ uniforms: bedU, fog: false,
    vertexShader: 'varying vec3 vW; varying vec3 vN; void main(){ vec4 w = modelMatrix * vec4(position,1.); vW = w.xyz; vN = normal; gl_Position = projectionMatrix * viewMatrix * w; }',
    fragmentShader: `uniform float time, glow, rainbow, black; varying vec3 vW; varying vec3 vN; ${NOISE}
      void main(){ vec2 p = vW.xz; float s = fb(p * 0.15);
        vec3 c = mix(vec3(0.01, 0.025, 0.04), vec3(0.03, 0.06, 0.07), s) * (0.6 + 0.4 * vN.y);
        vec2 gq = p / 1.4; vec2 ip = floor(gq); float d = length(fract(gq) - 0.5);
        float sp = step(0.86, h(ip)) * smoothstep(0.2, 0.0, d) * (0.5 + 0.5 * sin(time * 2. + h(ip + 2.) * 20.));
        vec3 col = mix(vec3(0.1, 0.8, 1.0), vec3(0.2, 1.0, 0.5), h(ip + 5.));
        vec3 rb = 0.5 + 0.5 * cos(vec3(0., 2.1, 4.2) + h(ip + 9.) * 6.28);
        c += (col * glow + rb * rainbow * 1.5) * sp * 1.2 + vec3(0.0, 0.2, 0.3) * glow * smoothstep(0.5, 0.8, fb(p * 0.05 + time * 0.03)) * 0.2;
        c *= 1. - black * 0.9;
        float fg = smoothstep(30., 400., length(cameraPosition - vW));
        gl_FragColor = vec4(mix(c, vec3(0.005, 0.015, 0.03), fg), 1.);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }` }));
  W.add(bed);

  // ======================= the rock island =======================
  const ISL = new THREE.Group(); W.add(ISL);
  const R = rnd(7);
  function blob(x, y, z, sx, sy, sz, seed, m = MAT.rock, parent = ISL, det = 3) {
    const g = new THREE.IcosahedronGeometry(1, det); const p = g.attributes.position;
    for (let i = 0; i < p.count; i++) { const v = v3(p.getX(i), p.getY(i), p.getZ(i)); const k = 0.75 + fbm3(v.x * 1.6 + seed, v.y * 1.6, v.z * 1.6 - seed) * 0.5 + noise3(v.x * 5 + seed, v.y * 5, v.z * 5) * 0.08; v.multiplyScalar(k); p.setXYZ(i, v.x, v.y, v.z); }
    g.computeVertexNormals(); const o = mesh(g, m, parent, x, y, z); o.scale.set(sx, sy, sz); o.rotation.y = seed; return o;
  }
  // the main rock: a wide plateau under the tower, falling away into the sea in broken ledges
  { const g = new THREE.CylinderGeometry(15.5, 26, 22, 64, 10); const p = g.attributes.position;
    for (let i = 0; i < p.count; i++) { const x = p.getX(i), y = p.getY(i), z = p.getZ(i); const a = Math.atan2(z, x), r = Math.hypot(x, z);
      const k = 1 + (fbm2(Math.cos(a) * 2 + 4, Math.sin(a) * 2 + y * 0.12) - 0.5) * 0.45 + (noise2(a * 8, y * 0.5) - 0.5) * 0.12;
      p.setXYZ(i, x * (y > 10.9 ? 1 : k), y, z * (y > 10.9 ? 1 : k)); }
    g.computeVertexNormals(); mesh(g, MAT.rock, ISL, 0, TOWER.base - 11, 0); }
  mesh(new THREE.CylinderGeometry(15.6, 15.6, 0.4, 64), tm('rock', '#6a6460'), ISL, 0, TOWER.base - 0.1, 0);
  for (let k = 0; k < 34; k++) { const a = k / 34 * 2 * PI + R() * 0.2, d = 18 + R() * 12, s = 2.5 + R() * 5;
    blob(Math.cos(a) * d, -1 + R() * 3 - Math.max(0, d - 24) * 0.4, Math.sin(a) * d, s * (1 + R() * 0.6), s * (0.6 + R() * 0.8), s, k * 1.7, k % 3 ? MAT.rockWet : MAT.rockDk); }
  for (let k = 0; k < 26; k++) { const a = R() * 2 * PI, d = 32 + R() * 70, s = 1 + R() * 4;   // rocks sticking out of the sea around the island
    if (Math.abs(Math.sin(a) * d - 30) < 14 && Math.abs(Math.cos(a) * d - 8) < 10) continue;
    blob(Math.cos(a) * d, -0.5 - R() * 1.5, Math.sin(a) * d, s, s * (0.8 + R()), s * (0.8 + R() * 0.6), 40 + k, MAT.rockWet); }
  // seaweed strands and barnacles on the wet rocks; a few small crabs; tide-pool glow worms
  const weedG = new THREE.PlaneGeometry(0.5, 3, 1, 6); weedG.translate(0, 1.5, 0);
  const weeds = new THREE.InstancedMesh(weedG, MAT.weed, 120); weeds.castShadow = false; ISL.add(weeds);
  const weedBase = []; for (let k = 0; k < 120; k++) { const a = R() * 2 * PI, d = 22 + R() * 8; weedBase.push([Math.cos(a) * d, -1.8 + R() * 1.4, Math.sin(a) * d, R() * 6, 0.6 + R() * 0.8]); }
  const crabs = new THREE.Group(); ISL.add(crabs);
  const crabM = std('#d84a2a', { roughness: 0.5 });
  for (let k = 0; k < 7; k++) { const c = new THREE.Group(); const a = 0.3 + k * 0.85, d = 15.2 + (k % 3) * 0.6; c.position.set(Math.cos(a) * d, TOWER.base, Math.sin(a) * d); c.rotation.y = R() * 6;
    mesh(new THREE.SphereGeometry(0.35, 10, 6), crabM, c, 0, 0.18, 0).scale.set(1.3, 0.5, 1);
    for (const s of [-1, 1]) { mesh(new THREE.SphereGeometry(0.14, 8, 6), crabM, c, s * 0.45, 0.25, 0.25); for (let l = 0; l < 3; l++) mesh(new THREE.BoxGeometry(0.4, 0.05, 0.05), crabM, c, s * 0.42, 0.1, -0.15 + l * 0.15).rotation.z = s * 0.5; }
    for (const s of [-1, 1]) mesh(new THREE.SphereGeometry(0.05, 6, 4), std('#111'), c, s * 0.1, 0.38, 0.28);
    crabs.add(c); }
  const glowPools = []; for (let k = 0; k < 14; k++) { const a = R() * 2 * PI, d = 16 + R() * 6; glowPools.push(sprite(k % 2 ? '#40e0ff' : '#50ff90', 1.5 + R() * 2, ISL, [Math.cos(a) * d, rockY(Math.cos(a) * d, Math.sin(a) * d) - 0.6, Math.sin(a) * d], 0.6)); }

  // ======================= the lighthouse =======================
  const LH = new THREE.Group(); W.add(LH);
  const T = TOWER, H = T.top - T.base;
  const rAt = y => lerp(T.r0, T.r1, (y - T.base) / H);
  const bands = 5;
  for (let b = 0; b < bands; b++) { const y0 = T.base + b * H / bands, y1 = y0 + H / bands;
    const g = new THREE.CylinderGeometry(rAt(y1), rAt(y0), y1 - y0, 48, 1, true); mesh(g, b % 2 ? MAT.red : MAT.white, LH, T.x, (y0 + y1) / 2, T.z); }
  mesh(new THREE.CylinderGeometry(T.r0 + 0.6, T.r0 + 0.9, 1.6, 48), MAT.stone, LH, T.x, T.base + 0.8, T.z);         // plinth
  // door (+z) with a little porch roof and a lamp
  const doorZ = T.r0 - 0.05;
  mesh(new THREE.BoxGeometry(2.6, 4.2, 0.5), MAT.woodDk, LH, 0, T.base + 2.3, doorZ);
  mesh(new THREE.BoxGeometry(3.2, 0.4, 1.6), MAT.stone, LH, 0, T.base + 4.6, doorZ + 0.5);
  mesh(new THREE.TorusGeometry(0.25, 0.05, 6, 12), MAT.brass, LH, 0.8, T.base + 2.2, doorZ + 0.3);
  const doorLamp = mesh(new THREE.SphereGeometry(0.3, 10, 8), glowM('#ffc070', 3), LH, 1.8, T.base + 3.6, doorZ + 0.4, false);
  const doorLight = new THREE.PointLight('#ffb060', 30, 18, 1.6); doorLight.position.set(1.8, T.base + 3.4, doorZ + 1.2); LH.add(doorLight);
  // little windows spiralling up (warm light inside)
  const winM = glowM('#ffb860', 1.4), winDk = std('#101420', { roughness: 0.2, metalness: 0.3 });
  const towerWins = [];
  for (let k = 0; k < 9; k++) { const y = T.base + 9 + k * 5.8, a = PI / 2 + k * 2.1, r = rAt(y);
    const g = new THREE.Group(); g.position.set(Math.cos(a) * (r - 0.05), y, Math.sin(a) * (r - 0.05)); g.rotation.y = -a + PI / 2; LH.add(g);
    mesh(new THREE.BoxGeometry(1.5, 2.2, 0.5), MAT.stone, g, 0, 0, 0); const w = mesh(new THREE.BoxGeometry(1.0, 1.7, 0.4), winM, g, 0, 0, 0.12, false); towerWins.push(w);
    mesh(new THREE.BoxGeometry(0.08, 1.7, 0.42), MAT.iron, g, 0, 0, 0.14); mesh(new THREE.BoxGeometry(1.0, 0.08, 0.42), MAT.iron, g, 0, 0, 0.14); }
  // gallery: corbels, deck, railing
  const GY = T.top;
  mesh(new THREE.CylinderGeometry(T.galR, T.r1 + 0.2, 1.4, 48), MAT.white, LH, 0, GY - 0.7, 0);
  for (let k = 0; k < 24; k++) { const a = k / 24 * 2 * PI; const c = mesh(new THREE.BoxGeometry(0.5, 2.2, 1.6), MAT.stone, LH, Math.cos(a) * (T.r1 + 0.9), GY - 2.2, Math.sin(a) * (T.r1 + 0.9)); c.rotation.y = -a; }
  mesh(new THREE.CylinderGeometry(T.galR, T.galR, 0.3, 48), MAT.iron, LH, 0, GY + 0.15, 0);
  for (let k = 0; k < 40; k++) { const a = k / 40 * 2 * PI; mesh(new THREE.CylinderGeometry(0.06, 0.06, 2.4, 6), MAT.iron, LH, Math.cos(a) * (T.galR - 0.15), GY + 1.4, Math.sin(a) * (T.galR - 0.15)); }
  for (const y of [GY + 1.3, GY + 2.6]) mesh(new THREE.TorusGeometry(T.galR - 0.15, 0.07, 6, 64), MAT.iron, LH, 0, y, 0).rotation.x = PI / 2;
  // lantern room: low wall, glass with iron mullions, red roof, ventilator ball, vane, lightning rod
  const RY = GY + 0.3;
  mesh(new THREE.CylinderGeometry(T.roomR, T.roomR, 1.6, 32), MAT.red, LH, 0, RY + 0.8, 0);
  const glassM = new THREE.MeshPhysicalMaterial({ color: '#cfe6ff', roughness: 0.05, metalness: 0, transparent: true, opacity: 0.18, side: THREE.DoubleSide, depthWrite: false });
  const glass = mesh(new THREE.CylinderGeometry(T.roomR - 0.05, T.roomR - 0.05, 5.4, 12, 1, true), glassM, LH, 0, RY + 4.3, 0, false);
  for (let k = 0; k < 12; k++) { const a = k / 12 * 2 * PI + PI / 12; mesh(new THREE.BoxGeometry(0.16, 5.4, 0.16), MAT.iron, LH, Math.cos(a) * T.roomR, RY + 4.3, Math.sin(a) * T.roomR); }
  for (const y of [RY + 1.6, RY + 4.3, RY + 7.0]) mesh(new THREE.TorusGeometry(T.roomR, 0.1, 6, 48), MAT.iron, LH, 0, y, 0).rotation.x = PI / 2;
  const roof = mesh(new THREE.ConeGeometry(T.roomR + 0.8, 3.4, 32), MAT.red, LH, 0, RY + 8.7, 0);
  mesh(new THREE.SphereGeometry(0.7, 16, 10), MAT.iron, LH, 0, RY + 10.6, 0);
  mesh(new THREE.CylinderGeometry(0.05, 0.08, 4, 6), MAT.iron, LH, 0, RY + 12.6, 0);
  const vane = new THREE.Group(); vane.position.set(0, RY + 11.8, 0); LH.add(vane);
  mesh(new THREE.BoxGeometry(2.2, 0.05, 0.05), MAT.iron, vane); mesh(new THREE.ConeGeometry(0.2, 0.5, 4), MAT.iron, vane, 1.2, 0, 0).rotation.z = -PI / 2; mesh(new THREE.BoxGeometry(0.5, 0.4, 0.03), MAT.iron, vane, -1.0, 0, 0);
  // the great lamp: a fresnel lens of glass rings around a burner; it can break into shards (fx) and be rebuilt
  const LAMP = new THREE.Group(); LAMP.position.set(0, RY + 1.6, 0); LH.add(LAMP);
  mesh(new THREE.CylinderGeometry(1.0, 1.4, 1.4, 16), MAT.brass, LAMP, 0, 0.7, 0);
  const lens = new THREE.Group(); lens.position.y = 2.8; LAMP.add(lens);
  const lensM = new THREE.MeshPhysicalMaterial({ color: '#fff4d8', emissive: '#ffcc66', emissiveIntensity: 0.4, roughness: 0.05, transparent: true, opacity: 0.55, side: THREE.DoubleSide, depthWrite: false });
  for (let k = 0; k < 9; k++) { const y = -1.2 + k * 0.3, r = 1.25 * Math.sqrt(1 - Math.pow((y) / 1.5, 2)); mesh(new THREE.TorusGeometry(Math.max(0.3, r), 0.11, 6, 24), lensM, lens, 0, y, 0, false).rotation.x = PI / 2; }
  for (let k = 0; k < 8; k++) { const a = k / 8 * 2 * PI; mesh(new THREE.BoxGeometry(0.06, 2.8, 0.06), MAT.brass, lens, Math.cos(a) * 1.25, 0, Math.sin(a) * 1.25, false); }
  const coreM = glowM('#ffd27a', 6); const core = mesh(new THREE.SphereGeometry(0.55, 16, 12), coreM, lens, 0, 0, 0, false);
  const lampGlow = sprite('#ffcc66', 14, lens, [0, 0, 0], 0.9);
  const lampLight = new THREE.PointLight('#ffc060', 900, 90, 1.5); lampLight.position.set(0, RY + 4.5, 0); LH.add(lampLight);
  // the rotating beam: two long soft cones
  const beamU = { k: { value: 1 }, col: { value: new THREE.Color('#ffd27a') } };
  const beamMat = new THREE.ShaderMaterial({ uniforms: beamU, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide, fog: false,
    vertexShader: 'varying vec2 vUv; varying vec3 vN, vV; void main(){ vUv = uv; vN = normalize(normalMatrix * normal); vec4 mv = modelViewMatrix * vec4(position,1.); vV = normalize(-mv.xyz); gl_Position = projectionMatrix * mv; }',
    fragmentShader: 'uniform float k; uniform vec3 col; varying vec2 vUv; varying vec3 vN, vV; void main(){ float along = clamp(vUv.y, 0., 1.); float edge = pow(clamp(abs(dot(vN, vV)), 0., 1.), 1.5); float a = k * edge * pow(along, 2.2) * 0.55; gl_FragColor = vec4(col * a, a); }' });
  const BEAM = new THREE.Group(); BEAM.position.set(0, RY + 4.4, 0); LH.add(BEAM);
  for (const s of [1, -1]) { const g = new THREE.CylinderGeometry(1.0, 16, 320, 32, 1, true); g.translate(0, -160, 0); const m = new THREE.Mesh(g, beamMat); m.rotation.z = s * (PI / 2 + 0.015); BEAM.add(m); m.renderOrder = 12; }
  // a tiny hatch in the lantern room floor (open/close) and the spare lamp box
  const hatch = new THREE.Group(); hatch.position.set(-1.6, RY + 0.02, 2.2); LH.add(hatch);
  const hatchLid = new THREE.Group(); hatch.add(hatchLid);
  mesh(new THREE.BoxGeometry(1.8, 0.15, 1.8), MAT.woodDk, hatchLid, 0, 0.08, -0.9);
  mesh(new THREE.BoxGeometry(0.6, 0.1, 0.12), MAT.iron, hatchLid, 0, 0.2, -1.6);
  mesh(new THREE.BoxGeometry(2.0, 0.05, 2.0), std('#06060a'), hatch, 0, 0.01, -0.9);
  const spare = new THREE.Group(); spare.position.set(2.4, RY, -1.2); spare.rotation.y = -0.6; LH.add(spare);
  const box = new THREE.Group(); spare.add(box);
  mesh(new THREE.BoxGeometry(2.0, 1.2, 1.4), MAT.woodPale, box, 0, 0.6, 0);
  const lid = new THREE.Group(); lid.position.set(0, 1.2, -0.7); box.add(lid); mesh(new THREE.BoxGeometry(2.05, 0.12, 1.45), MAT.woodPale, lid, 0, 0, 0.72);
  mesh(new THREE.BoxGeometry(2.06, 0.15, 0.15), MAT.wood, box, 0, 0.9, 0.71); mesh(new THREE.BoxGeometry(2.06, 0.15, 0.15), MAT.wood, box, 0, 0.3, 0.71);
  // the spare lamp: brass base, glass chimney, a glass fuel tank with a red needle on EMPTY
  const SL = new THREE.Group(); spare.add(SL);
  mesh(new THREE.CylinderGeometry(0.45, 0.55, 0.3, 16), MAT.brass, SL, 0, 0.15, 0);
  const tankM = new THREE.MeshPhysicalMaterial({ color: '#d8f0ff', roughness: 0.05, transparent: true, opacity: 0.35, depthWrite: false });
  mesh(new THREE.SphereGeometry(0.45, 16, 12), tankM, SL, 0, 0.6, 0, false);
  mesh(new THREE.CylinderGeometry(0.2, 0.25, 0.25, 12), MAT.brass, SL, 0, 1.05, 0);
  const chimney = mesh(new THREE.CylinderGeometry(0.22, 0.3, 0.9, 16, 1, true), tankM, SL, 0, 1.6, 0, false);
  mesh(new THREE.TorusGeometry(0.4, 0.04, 6, 16), MAT.brass, SL, 0, 0.6, 0).rotation.x = PI / 2;
  const gauge = new THREE.Group(); gauge.position.set(0, 0.62, 0.46); SL.add(gauge);
  { const c = document.createElement('canvas'); c.width = c.height = 128; const g = c.getContext('2d'); g.fillStyle = '#f4ead0'; g.beginPath(); g.arc(64, 64, 62, 0, PI * 2); g.fill();
    g.strokeStyle = '#222'; g.lineWidth = 4; g.stroke(); g.fillStyle = '#c01818'; g.font = 'bold 26px sans-serif'; g.textAlign = 'center'; g.fillText('E', 26, 74); g.fillStyle = '#222'; g.fillText('F', 104, 74); g.font = 'bold 14px sans-serif'; g.fillText('FUEL', 64, 104);
    const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; mesh(new THREE.CircleGeometry(0.22, 24), new THREE.MeshBasicMaterial({ map: t }), gauge, 0, 0, 0, false); }
  const needle = new THREE.Group(); needle.position.z = 0.01; gauge.add(needle); mesh(new THREE.BoxGeometry(0.02, 0.17, 0.01), std('#d01010'), needle, 0, 0.08, 0, false);

  // ======================= the keeper's cottage =======================
  const CT = new THREE.Group(); CT.position.set(COTTAGE.x, T.base, COTTAGE.z); CT.rotation.y = 0.25; W.add(CT);
  const { w: cw, d: cd, h: ch } = COTTAGE;
  mesh(new THREE.BoxGeometry(cw, ch, cd), MAT.white, CT, 0, ch / 2, 0);
  mesh(new THREE.BoxGeometry(cw + 0.3, 0.8, cd + 0.3), MAT.stone, CT, 0, 0.4, 0);
  { const s = new THREE.Shape(); s.moveTo(-cd / 2 - 0.8, 0); s.lineTo(0, 3.6); s.lineTo(cd / 2 + 0.8, 0); s.lineTo(-cd / 2 - 0.8, 0);
    const g = new THREE.ExtrudeGeometry(s, { depth: cw + 1.2, bevelEnabled: false }); g.translate(0, 0, -(cw + 1.2) / 2); g.rotateY(PI / 2); mesh(g, MAT.roof, CT, 0, ch, 0); }
  mesh(new THREE.BoxGeometry(1.4, 4, 1.4), MAT.stone, CT, cw / 2 - 2, ch + 2.5, -1);
  const cwins = [];
  for (const [x, z, ry] of [[-2.5, cd / 2 + 0.05, 0], [2.6, cd / 2 + 0.05, 0], [cw / 2 + 0.05, 0, PI / 2], [-cw / 2 - 0.05, 0, -PI / 2]]) {
    const g = new THREE.Group(); g.position.set(x, 3.4, z); g.rotation.y = ry; CT.add(g);
    cwins.push(mesh(new THREE.BoxGeometry(1.8, 1.6, 0.2), MAT.glassWarm, g, 0, 0, 0, false)); mesh(new THREE.BoxGeometry(2.2, 0.2, 0.4), MAT.woodDk, g, 0, -0.9, 0.1);
    mesh(new THREE.BoxGeometry(0.1, 1.6, 0.25), MAT.woodDk, g, 0, 0, 0.05); mesh(new THREE.BoxGeometry(1.8, 0.1, 0.25), MAT.woodDk, g, 0, 0, 0.05);
    for (const s of [-1, 1]) mesh(new THREE.BoxGeometry(0.7, 1.8, 0.1), tm('wood', '#2a5a7a'), g, s * 1.3, 0, 0.1);
    const fb = mesh(new THREE.BoxGeometry(2.0, 0.4, 0.45), MAT.wood, g, 0, -1.1, 0.3); for (let f = 0; f < 5; f++) mesh(new THREE.SphereGeometry(0.15, 6, 4), std(['#e84a6a', '#f0d040', '#e86a30', '#c050d0', '#f0f0f0'][f]), g, -0.8 + f * 0.4, -0.8, 0.3, false); }
  const cdoor = mesh(new THREE.BoxGeometry(1.8, 3.4, 0.2), MAT.woodDk, CT, 0, 1.9, cd / 2 + 0.05);
  mesh(new THREE.TorusGeometry(0.9, 0.12, 8, 20), std('#e8e0d0'), CT, -cw / 2 + 1.4, 3.8, cd / 2 + 0.2);                      // life ring
  for (let k = 0; k < 4; k++) mesh(new THREE.BoxGeometry(0.5, 0.2, 0.15), std('#c82020'), CT, -cw / 2 + 1.4 + [0.9, -0.9, 0, 0][k], 3.8 + [0, 0, 0.9, -0.9][k], cd / 2 + 0.25);
  const smokeL = []; for (let k = 0; k < 10; k++) { const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: softTex, color: '#8a8a96', transparent: true, opacity: 0.25, depthWrite: false })); CT.add(s); smokeL.push(s); }
  // barrels, crates, rope coils, a fishing net, oil cans, the lantern hook by the tower door
  const props = new THREE.Group(); W.add(props);
  const barrel = (x, z, s = 1, m = MAT.wood) => { const g = new THREE.Group(); g.position.set(x, rockY(x, z), z); g.scale.setScalar(s); props.add(g); mesh(new THREE.CylinderGeometry(0.7, 0.7, 1.7, 14), m, g, 0, 0.85, 0); for (const y of [0.3, 1.4]) mesh(new THREE.TorusGeometry(0.72, 0.05, 6, 20), MAT.iron, g, 0, y, 0).rotation.x = PI / 2; return g; };
  const crate = (x, z, s = 1, ry = 0) => { const o = mesh(new THREE.BoxGeometry(1.4 * s, 1.4 * s, 1.4 * s), MAT.woodPale, props, x, rockY(x, z) + 0.7 * s, z); o.rotation.y = ry; return o; };
  barrel(-5.6, 9.5); barrel(-4.4, 10.6, 0.85); crate(-7, 11.2, 1, 0.3); crate(-6.8, 11.2, 0.7, 0.6).position.y += 1.4; barrel(9.5, 6, 1, tm('wood', '#5a3a28')); crate(10.6, 8, 0.9, -0.4);
  for (const [x, z] of [[4.5, 11.5], [-9.5, -8]]) { const c = mesh(new THREE.TorusGeometry(0.6, 0.22, 8, 20), MAT.rope, props, x, rockY(x, z) + 0.2, z); c.rotation.x = PI / 2; mesh(new THREE.TorusGeometry(0.35, 0.2, 8, 16), MAT.rope, props, x, rockY(x, z) + 0.5, z).rotation.x = PI / 2; }
  { const g = new THREE.PlaneGeometry(4, 2.6, 12, 8); const p = g.attributes.position; for (let i = 0; i < p.count; i++) p.setZ(i, Math.sin(p.getX(i) * 2) * 0.2 + Math.cos(p.getY(i) * 3) * 0.1);
    const netTex = (() => { const c = document.createElement('canvas'); c.width = c.height = 64; const x = c.getContext('2d'); x.strokeStyle = '#d8c89a'; x.lineWidth = 3; for (let i = 0; i <= 64; i += 16) { x.beginPath(); x.moveTo(i, 0); x.lineTo(i, 64); x.stroke(); x.beginPath(); x.moveTo(0, i); x.lineTo(64, i); x.stroke(); } const t = new THREE.CanvasTexture(c); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(6, 4); return t; })();
    const net = mesh(g, new THREE.MeshStandardMaterial({ map: netTex, transparent: true, alphaTest: 0.3, side: THREE.DoubleSide }), CT, cw / 2 + 0.3, 3, -1, false); net.rotation.y = PI / 2; }
  // path lanterns on posts around the rock
  const postLights = [];
  for (const [x, z] of [[4, 14], [-4, 13.5], [12.5, 9], [-13, 11], [9, -11]]) { const y = rockY(x, z);
    mesh(new THREE.CylinderGeometry(0.12, 0.15, 3, 8), MAT.iron, props, x, y + 1.5, z); mesh(new THREE.BoxGeometry(0.6, 0.8, 0.6), MAT.iron, props, x, y + 3.2, z);
    postLights.push(mesh(new THREE.BoxGeometry(0.45, 0.6, 0.45), glowM('#ffc070', 3), props, x, y + 3.2, z, false)); postLights.push(sprite('#ffb060', 3, props, [x, y + 3.2, z], 0.6)); }

  // ======================= the dock and the boats =======================
  const DK = new THREE.Group(); W.add(DK);
  for (let z = DOCK.z0; z <= DOCK.z1; z += 1.05) { const pl = mesh(new THREE.BoxGeometry(4.2, 0.22, 0.95), z % 3 < 1 ? MAT.wood : MAT.woodPale, DK, DOCK.x + (noise2(z, 1) - 0.5) * 0.15, DOCK.y, z); pl.rotation.y = (noise2(z, 3) - 0.5) * 0.04; }
  for (let z = DOCK.z0 + 1; z <= DOCK.z1; z += 4.5) for (const s of [-1, 1]) { mesh(new THREE.CylinderGeometry(0.28, 0.3, 8, 8), MAT.woodDk, DK, DOCK.x + s * 2.2, DOCK.y - 3, z); mesh(new THREE.CylinderGeometry(0.3, 0.3, 1.2, 8), MAT.woodDk, DK, DOCK.x + s * 2.2, DOCK.y + 0.6, z); }
  for (const s of [-1, 1]) for (let z = DOCK.z0 + 1; z < DOCK.z1 - 4; z += 4.5) { const a = v3(DOCK.x + s * 2.2, DOCK.y + 1.1, z), b = v3(DOCK.x + s * 2.2, DOCK.y + 1.1, z + 4.5);
    const c = new THREE.CatmullRomCurve3([a, a.clone().lerp(b, 0.5).add(v3(0, -0.4, 0)), b]); mesh(new THREE.TubeGeometry(c, 8, 0.06, 5), MAT.rope, DK, 0, 0, 0, false); }
  for (let k = 0; k < 12; k++) { const y = DOCK.y + 0.1 + k * 0.32; mesh(new THREE.BoxGeometry(3.2, 0.25, 0.9), MAT.stone, DK, DOCK.x, Math.min(y, T.base - 0.1), DOCK.z0 - 0.3 - k * 0.6); }
  const dockLamp = mesh(new THREE.SphereGeometry(0.3, 10, 8), glowM('#ffc070', 3), DK, DOCK.x + 2.2, DOCK.y + 2.0, DOCK.z1 - 0.5, false);
  mesh(new THREE.CylinderGeometry(0.1, 0.1, 1.6, 6), MAT.iron, DK, DOCK.x + 2.2, DOCK.y + 1.2, DOCK.z1 - 0.5);
  const dockGlow = sprite('#ffb060', 4, DK, [DOCK.x + 2.2, DOCK.y + 2.0, DOCK.z1 - 0.5], 0.7);
  const dockLight = new THREE.PointLight('#ffb060', 40, 22, 1.6); dockLight.position.set(DOCK.x + 2.2, DOCK.y + 2.8, DOCK.z1 - 0.5); DK.add(dockLight);
  // bell buoys offshore, blinking
  const buoys = []; for (const [x, z, c] of [[60, 120, '#ff4030'], [-80, 90, '#40ff60'], [110, -40, '#ff4030']]) { const b = new THREE.Group(); b.position.set(x, 0, z); W.add(b);
    mesh(new THREE.CylinderGeometry(1.0, 1.4, 1.6, 12), std(c === '#ff4030' ? '#b02020' : '#208040'), b, 0, 0.3, 0); mesh(new THREE.CylinderGeometry(0.1, 0.1, 3, 6), MAT.iron, b, 0, 2.2, 0);
    const l = mesh(new THREE.SphereGeometry(0.3, 8, 6), glowM(c, 4), b, 0, 3.8, 0, false); const s = sprite(c, 6, b, [0, 3.8, 0], 0.8); buoys.push({ b, l, s, ph: x * 0.1 }); }

  function makeBoat(color, black = false) {
    const B = new THREE.Group(); const hullM = black ? MAT.black : tm('wood', color), trim = black ? tm('wood', '#24242a') : tm('wood', '#e8e0d0');
    const s = new THREE.Shape(); s.moveTo(0, 3.6); s.quadraticCurveTo(1.7, 1.5, 1.55, -2.2); s.lineTo(-1.55, -2.2); s.quadraticCurveTo(-1.7, 1.5, 0, 3.6);
    const outer = new THREE.ExtrudeGeometry(s, { depth: 1.1, bevelEnabled: true, bevelSize: 0.15, bevelThickness: 0.15, bevelSegments: 2, curveSegments: 16 }); outer.rotateX(PI / 2); outer.translate(0, 1.1, 0);
    { const p = outer.attributes.position; for (let i = 0; i < p.count; i++) { const y = p.getY(i); if (y < 0.2) { p.setX(i, p.getX(i) * 0.55); } } outer.computeVertexNormals(); }
    mesh(outer, hullM, B, 0, -0.35, 0);
    const inner = new THREE.Shape(); inner.moveTo(0, 3.2); inner.quadraticCurveTo(1.45, 1.4, 1.3, -1.95); inner.lineTo(-1.3, -1.95); inner.quadraticCurveTo(-1.45, 1.4, 0, 3.2);
    const ig = new THREE.ShapeGeometry(inner); ig.rotateX(-PI / 2); ig.scale(1, 1, -1); mesh(ig, tm('wood', black ? '#18181c' : '#a07848', { side: THREE.DoubleSide }), B, 0, 0.25, 0, false);
    mesh(new THREE.TorusGeometry(1, 0.08, 6, 30), trim, B, 0, 0.78, 0.5, false).scale.set(1.55, 2.6, 1);
    for (const z of [-1.2, 0.4]) mesh(new THREE.BoxGeometry(2.7, 0.14, 0.6), trim, B, 0, 0.55, z);
    const oars = [];
    for (const sd of [-1, 1]) { const piv = new THREE.Group(); piv.position.set(sd * 1.55, 0.85, -0.1); B.add(piv); const o = new THREE.Group(); piv.add(o);
      mesh(new THREE.CylinderGeometry(0.06, 0.06, 4.6, 6), MAT.woodPale, o, sd * 1.4, -0.4, 0).rotation.z = sd * 1.25;
      mesh(new THREE.BoxGeometry(0.1, 1.1, 0.42), MAT.woodPale, o, sd * 3.1, -1.15, 0).rotation.z = sd * 1.25; oars.push(piv); }
    if (!black) { const lan = mesh(new THREE.CylinderGeometry(0.06, 0.06, 1.2, 6), MAT.iron, B, 0, 1.0, 3.0); }
    B.userData.oars = oars; return B;
  }
  const rowboat = makeBoat('#3a6a8a'); W.add(rowboat);
  const blackBoat = makeBoat('#141418', true); W.add(blackBoat);

  // ======================= the stairway set (inside the tower) =======================
  const ST = new THREE.Group(); ST.position.set(INT.x, 0, INT.z); W.add(ST);
  const SR = 6.4, SH = 140;
  mesh(new THREE.CylinderGeometry(0.55, 0.55, SH, 12), MAT.iron, ST, 0, SH / 2 - 2, 0);
  const NSTEP = 300;
  const stepG = new THREE.BoxGeometry(SR - 0.8, 0.28, 1.5); stepG.translate((SR - 0.8) / 2 + 0.5, 0, 0);
  const steps = new THREE.InstancedMesh(stepG, MAT.stone, NSTEP); steps.castShadow = true; steps.receiveShadow = true; ST.add(steps);
  const railG = new THREE.CylinderGeometry(0.05, 0.05, 2.2, 5); const rails = new THREE.InstancedMesh(railG, MAT.iron, NSTEP); ST.add(rails);
  { const m = new THREE.Matrix4(), q = new THREE.Quaternion(); for (let k = 0; k < NSTEP; k++) { const a = k * STEP_A, y = k * STEP_H; q.setFromAxisAngle(v3(0, 1, 0), -a);
      m.compose(v3(0, y, 0), q, v3(1, 1, 1)); steps.setMatrixAt(k, m); m.compose(v3(Math.cos(a) * 1.1, y + 1.2, Math.sin(a) * 1.1), q, v3(1, 1, 1)); rails.setMatrixAt(k, m); } }
  // a handrail along the inner edge
  { const pts = []; for (let k = 0; k <= NSTEP; k += 2) { const a = k * STEP_A; pts.push(v3(Math.cos(a) * 1.1, k * STEP_H + 2.3, Math.sin(a) * 1.1)); }
    mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), 600, 0.08, 5), MAT.woodDk, ST, 0, 0, 0, false); }
  // windows (with storm outside), wall lamps, painted step numbers
  const stWins = [], stLamps = [];
  const stormTex = (() => { const c = document.createElement('canvas'); c.width = 64; c.height = 128; const g = c.getContext('2d'); const gr = g.createLinearGradient(0, 0, 0, 128); gr.addColorStop(0, '#5a3a8a'); gr.addColorStop(0.5, '#7a4aa8'); gr.addColorStop(1, '#4a2a70'); g.fillStyle = gr; g.fillRect(0, 0, 64, 128); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t; })();
  const paneM = new THREE.MeshBasicMaterial({ color: '#8090c0', transparent: true, opacity: 0.12, depthWrite: false });
  { const bd = new THREE.Mesh(new THREE.CylinderGeometry(SR + 9, SR + 9, SH, 32, 1, true), new THREE.MeshBasicMaterial({ map: stormTex, side: THREE.BackSide, fog: false })); bd.position.y = SH / 2 - 2; ST.add(bd); }
  // the tower's outer wall seen through the windows (shadows climb on it)
  mesh(new THREE.CylinderGeometry(SR + 0.6, SR + 0.6, SH, 48, 1, true), tm('plaster', '#b8b0a4'), ST, 0, SH / 2 - 2, 0).material.side = THREE.FrontSide;
  for (let k = 0; k < 16; k++) { const step = 8 + k * 19, a = step * STEP_A + 0.6, y = step * STEP_H + 2.8;
    const g = new THREE.Group(); g.position.set(Math.cos(a) * (SR - 0.02), y, Math.sin(a) * (SR - 0.02)); g.lookAt(0, y, 0); ST.add(g);
    for (const [w, h, x, y] of [[2.0, 0.3, 0, 1.25], [2.0, 0.3, 0, -1.25], [0.3, 2.8, 0.85, 0], [0.3, 2.8, -0.85, 0]]) mesh(new THREE.BoxGeometry(w, h, 0.3), MAT.stone, g, x, y, 0.05);
    const pane = mesh(new THREE.PlaneGeometry(1.4, 2.2), paneM, g, 0, 0, 0.12, false);
    mesh(new THREE.BoxGeometry(0.08, 2.2, 0.08), MAT.iron, g, 0, 0, 0.16); mesh(new THREE.BoxGeometry(1.4, 0.08, 0.08), MAT.iron, g, 0, 0, 0.16);
    stWins.push({ g, step, pane, y, a }); }
  { const c = document.createElement('canvas'); c.width = 1024; c.height = 4096; const g = c.getContext('2d'); g.fillStyle = '#fff'; g.fillRect(0, 0, 1024, 4096); g.fillStyle = '#000';
    for (const w of stWins) { const th = ((Math.atan2(Math.cos(w.a), Math.sin(w.a)) % (2 * PI)) + 2 * PI) % (2 * PI), u = th / (2 * PI), v = (w.y + 2) / SH;
      const ww = 1.36 / (2 * PI * SR) * 1024, hh = 2.15 / SH * 4096; g.fillRect(u * 1024 - ww / 2, (1 - v) * 4096 - hh / 2, ww, hh); }
    const at = new THREE.CanvasTexture(c); const m = tm('plaster', '#cfc6b4', { side: THREE.BackSide, alphaMap: at, alphaTest: 0.5 }); mesh(new THREE.CylinderGeometry(SR, SR, SH, 96, 1, true), m, ST, 0, SH / 2 - 2, 0); }
  for (let k = 0; k < 14; k++) { const step = 18 + k * 20, a = step * STEP_A - 0.9, y = step * STEP_H + 3.2;
    const p = v3(Math.cos(a) * (SR - 0.4), y, Math.sin(a) * (SR - 0.4)); const l = mesh(new THREE.SphereGeometry(0.22, 8, 6), glowM('#ffb860', 3), ST, p.x, p.y, p.z, false); const s = sprite('#ffa850', 3, ST, [p.x, p.y, p.z], 0.6); stLamps.push(l, s); }
  for (const [num, step] of [[100, 100], [200, 200], [300, 299]]) { const c = document.createElement('canvas'); c.width = 256; c.height = 128; const g = c.getContext('2d'); g.fillStyle = '#7a1818'; g.font = 'bold 96px Poppins, Arial Black, sans-serif'; g.textAlign = 'center'; g.fillText(String(num), 128, 100);
    const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; const a = step * STEP_A - 0.5, y = step * STEP_H + 2.4;
    const m = mesh(new THREE.PlaneGeometry(2.4, 1.2), new THREE.MeshStandardMaterial({ map: t, transparent: true, roughness: 0.9 }), ST, Math.cos(a) * (SR - 0.05), y, Math.sin(a) * (SR - 0.05), false); m.lookAt(0, y, 0); }
  const stTop = new THREE.Group(); stTop.position.y = NSTEP * STEP_H + 3; ST.add(stTop);
  mesh(new THREE.CylinderGeometry(SR, SR, 0.5, 48), MAT.woodDk, stTop, 0, 0, 0);
  const stHatch = new THREE.Group(); stHatch.position.set(Math.cos(NSTEP * STEP_A) * 3.2, -0.1, Math.sin(NSTEP * STEP_A) * 3.2); stTop.add(stHatch);
  mesh(new THREE.BoxGeometry(2.2, 0.6, 2.2), std('#020204'), stHatch, 0, 0, 0);
  const stLight = new THREE.PointLight('#ffb060', 0, 26, 1.4); ST.add(stLight);
  const stFill = new THREE.HemisphereLight('#6a5a8a', '#201810', 0); ST.add(stFill);

  // ======================= the underwater set: the sunken ship =======================
  const UWG = new THREE.Group(); UWG.position.set(UW.x, 0, UW.z); W.add(UWG);
  const FL = UW.floor;
  { const g = new THREE.PlaneGeometry(400, 400, 100, 100); g.rotateX(-PI / 2); const p = g.attributes.position;
    for (let i = 0; i < p.count; i++) { const x = p.getX(i), z = p.getZ(i); p.setY(i, FL + (fbm2(x * 0.04, z * 0.04) - 0.5) * 6 + Math.sin(x * 0.6 + z * 0.2) * 0.15); } g.computeVertexNormals();
    mesh(g, tm('dirt', '#4a5a5a'), UWG, 0, 0, 0); }
  // the wreck: a hull lying on its side, ribs showing at the stern, a broken mast, a cabin door at the deck
  const WR = new THREE.Group(); WR.position.set(0, FL + 3, 0); WR.rotation.set(0, 0.5, 1.15); UWG.add(WR);
  { const s = new THREE.Shape(); s.moveTo(-4, 0); s.quadraticCurveTo(-4.4, -4, 0, -5.2); s.quadraticCurveTo(4.4, -4, 4, 0); s.lineTo(-4, 0);
    const g = new THREE.ExtrudeGeometry(s, { depth: 26, bevelEnabled: false, curveSegments: 12 }); g.translate(0, 0, -13); const p = g.attributes.position;
    for (let i = 0; i < p.count; i++) { const z = p.getZ(i), k = 1 - Math.pow(Math.max(0, z - 6) / 7.5, 2); p.setX(i, p.getX(i) * Math.max(0.05, k)); } g.computeVertexNormals();
    mesh(g, tm('wood', '#3a3a34'), WR, 0, 0, 0); }
  mesh(new THREE.BoxGeometry(8, 0.4, 22), tm('wood', '#4a4a40'), WR, 0, 0, -1);
  const cabin = new THREE.Group(); cabin.position.set(0, 2, -7); WR.add(cabin);
  mesh(new THREE.BoxGeometry(6, 4, 6), tm('wood', '#403a30'), cabin, 0, 0, 0);
  const cabDoor = new THREE.Group(); cabDoor.position.set(-1, -1, 3.05); cabin.add(cabDoor); mesh(new THREE.BoxGeometry(2, 3, 0.2), tm('wood', '#2a2620'), cabDoor, 1, 1.4, 0);
  mesh(new THREE.BoxGeometry(2.2, 3.2, 0.1), std('#020405'), cabin, 0, 0.4, 3.0);
  const mast = mesh(new THREE.CylinderGeometry(0.4, 0.5, 18, 10), tm('wood', '#3a3a34'), WR, 0, 9, 3); mast.rotation.x = 0.3;
  for (let k = 0; k < 6; k++) mesh(new THREE.TorusGeometry(4, 0.25, 6, 12, PI), tm('wood', '#3a3a34'), WR, 0, 0, 7 + k * 1.1).rotation.z = PI;
  // the hold hatch, opening onto the crystal glow
  const HOLD = new THREE.Group(); HOLD.position.set(0, 0.3, 2); WR.add(HOLD);
  mesh(new THREE.BoxGeometry(3, 0.2, 3), std('#010203'), HOLD, 0, 0, 0);
  const holdLight = new THREE.PointLight('#60e8ff', 0, 40, 1.4); UWG.add(holdLight);
  // coral and kelp everywhere, colourful and swaying
  const corals = new THREE.Group(); UWG.add(corals); const CR = rnd(21);
  const coralCols = ['#ff5a8a', '#ffb040', '#a060ff', '#40e0d0', '#ff7040', '#f0e050'];
  for (let k = 0; k < 120; k++) { const a = CR() * 2 * PI, d = 4 + CR() * 60, x = Math.cos(a) * d, z = Math.sin(a) * d, c = coralCols[k % 6];
    const y = FL + (fbm2(x * 0.04, z * 0.04) - 0.5) * 6;
    if (k % 3 === 0) { const g = new THREE.Group(); g.position.set(x, y, z); corals.add(g); for (let b = 0; b < 5; b++) { const br = mesh(new THREE.CylinderGeometry(0.12, 0.22, 1.5 + CR() * 1.5, 6), glowM(c, 0.5), g, (CR() - 0.5) * 0.8, 0.8, (CR() - 0.5) * 0.8); br.rotation.set((CR() - 0.5) * 0.9, 0, (CR() - 0.5) * 0.9); } }
    else if (k % 3 === 1) { const f = mesh(new THREE.CircleGeometry(1 + CR(), 12, 0, PI), new THREE.MeshStandardMaterial({ color: c, emissive: c, emissiveIntensity: 0.4, side: THREE.DoubleSide }), corals, x, y, z, false); f.rotation.y = CR() * 6; }
    else mesh(new THREE.SphereGeometry(0.6 + CR() * 0.8, 10, 6, 0, 2 * PI, 0, PI / 2), glowM(c, 0.45), corals, x, y - 0.1, z); }
  // coral growing over the wreck
  for (let k = 0; k < 30; k++) { const c = coralCols[k % 6]; mesh(new THREE.SphereGeometry(0.4 + CR() * 0.6, 8, 6), glowM(c, 0.5), WR, (CR() - 0.5) * 8, (CR() - 0.5) * 3 + 0.5, -12 + CR() * 22, false); }
  const kelpG = new THREE.PlaneGeometry(0.8, 12, 1, 10); kelpG.translate(0, 6, 0);
  const kelp = new THREE.InstancedMesh(kelpG, new THREE.MeshStandardMaterial({ color: '#2f7a3a', emissive: '#0a3010', roughness: 0.7, side: THREE.DoubleSide }), 90); UWG.add(kelp);
  const kelpBase = []; for (let k = 0; k < 90; k++) { const a = CR() * 2 * PI, d = 10 + CR() * 60; kelpBase.push([Math.cos(a) * d, FL - 1, Math.sin(a) * d, CR() * 6, 0.6 + CR() * 0.8]); }
  // light rays from the surface and the surface seen from below
  const rayM = new THREE.MeshBasicMaterial({ color: '#4aa0c0', transparent: true, opacity: 0.06, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide });
  const rays = []; for (let k = 0; k < 12; k++) { const r = mesh(new THREE.PlaneGeometry(3 + CR() * 4, 70), rayM, UWG, (CR() - 0.5) * 60, -20, (CR() - 0.5) * 60, false); r.rotation.set(0.2, CR() * 6, 0.15); rays.push(r); }
  const surfU = { time: { value: 0 } };
  const surf = mesh(new THREE.PlaneGeometry(600, 600, 1, 1), new THREE.ShaderMaterial({ uniforms: surfU, side: THREE.DoubleSide, fog: false,
    vertexShader: 'varying vec3 vW; void main(){ vec4 w = modelMatrix * vec4(position,1.); vW = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }',
    fragmentShader: `uniform float time; varying vec3 vW; ${NOISE} void main(){ vec2 p = vW.xz * 0.15; float c = fb(p + time * 0.2) ; float ca = smoothstep(0.45, 0.6, fb(p * 2. - time * 0.3));
      vec3 col = vec3(0.02, 0.08, 0.14) + vec3(0.1, 0.3, 0.4) * ca * 0.6 + vec3(0.05, 0.1, 0.16) * c; float fg = smoothstep(20., 160., length(cameraPosition - vW)); gl_FragColor = vec4(mix(col, vec3(0.0, 0.04, 0.07), fg), 1.);
      #include <tonemapping_fragment>
      #include <colorspace_fragment>
      }` }), UWG, 0, -0.5, 0, false); surf.rotation.x = PI / 2;
  const motes = new THREE.Points((() => { const g = new THREE.BufferGeometry(), P = []; for (let k = 0; k < 1500; k++) P.push((CR() - 0.5) * 120, FL + CR() * 44, (CR() - 0.5) * 120); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); return g; })(),
    new THREE.PointsMaterial({ color: '#9fd8e8', size: 0.18, transparent: true, opacity: 0.5, depthWrite: false })); UWG.add(motes);
  const uwHemi = new THREE.HemisphereLight('#3a8ab0', '#0a1418', 0); scene.add(uwHemi);

  // ======================= per frame =======================
  const tmpM = new THREE.Matrix4(), tmpQ = new THREE.Quaternion(), tmpE = new THREE.Euler();
  function update(t, S, camera) {
    skyU.time.value = t; seaU.time.value = t; bedU.time.value = t; surfU.time.value = t;
    sky.position.copy(camera.position);
    sea.position.set(Math.round(camera.position.x / 50) * 50, 0, Math.round(camera.position.z / 50) * 50);
    const set = S.set;
    sea.visible = set === 'sea'; bed.visible = set === 'sea'; ISL.visible = LH.visible = CT.visible = props.visible = DK.visible = set !== 'uw';
    ST.visible = set === 'int'; UWG.visible = set === 'uw'; sky.visible = set !== 'uw';
    Object.assign(skyU.storm, { value: S.storm }); skyU.flash.value = S.flash; skyU.dawn.value = S.dawn; skyU.gold.value = S.gold;
    seaU.swell.value = S.swell; seaU.glow.value = S.glow; seaU.black.value = S.black; seaU.rainbow.value = S.rainbow; seaU.flash.value = S.flash; seaU.dawn.value = S.dawn;
    seaU.storm.value = S.storm; seaU.beamA.value = S.beamA; seaU.beamOn.value = S.beamK; seaU.sunk.value = S.sunk; seaU.alpha.value = S.seaAlpha ?? 0.55;
    seaU.fogCol.value.copy(S.fogCol); seaU.shipP.value.copy(S.shipP);
    bedU.glow.value = S.glow; bedU.rainbow.value = S.rainbow; bedU.black.value = S.black;
    // seaweed sways with the swell
    weedBase.forEach(([x, y, z, ph, s], k) => { tmpQ.setFromEuler(tmpE.set(Math.sin(t * 1.3 + ph) * 0.35 * (1 + S.storm), ph, Math.cos(t * 1.1 + ph) * 0.3)); tmpM.compose(v3(x, y, z), tmpQ, v3(s, s * 1.2, s)); weeds.setMatrixAt(k, tmpM); }); weeds.instanceMatrix.needsUpdate = true;
    crabs.children.forEach((c, k) => { c.position.x += 0; c.rotation.y = k + Math.sin(t * 0.7 + k) * 0.6; c.children[0].position.y = 0.18 + Math.abs(Math.sin(t * 6 + k)) * 0.03; c.visible = S.storm < 0.5; });
    glowPools.forEach((s, k) => { s.material.opacity = (0.35 + 0.25 * Math.sin(t * 2 + k)) * S.glow + S.rainbow * 0.6; });
    // the lamp, the beam, the windows
    const on = S.lampOn;
    // the flare must not white out the whole frame when the camera is inside the lantern room
    const camD = S.camPos ? Math.hypot(S.camPos.x, S.camPos.y - (RY + 4.4), S.camPos.z) : 99, nearK = Math.min(1, Math.max(0, (camD - 8) / 30)), fl = S.flare * (0.2 + 0.8 * nearK), lk = 0.12 + 0.88 * nearK;
    coreM.emissiveIntensity = (6 * on + fl * 40) * (0.3 + 0.7 * nearK); lampGlow.material.opacity = Math.min(1, 0.9 * on + fl) * (0.25 + 0.75 * nearK); lampGlow.scale.setScalar((14 + fl * 60) * (0.5 + 0.5 * nearK));
    lampLight.intensity = (900 * on * (1 - S.dawn * 0.8) + fl * 1500) * lk; lens.rotation.y = S.beamA; lensM.emissiveIntensity = 0.4 * on + S.flare * 3;
    BEAM.rotation.y = S.beamA; BEAM.visible = S.beamK > 0.01; beamU.k.value = S.beamK; beamU.col.value.set(S.beamCol || '#ffd27a');
    lens.visible = !S.lensBroken; LAMP.children[0].visible = true;
    const winOn = S.winOn ?? 1; winM.emissiveIntensity = 1.4 * winOn; MAT.glassWarm.emissiveIntensity = 1.6 * winOn;
    for (const w of towerWins) w.material = winOn > 0.05 ? winM : winDk;
    doorLight.intensity = 30 * winOn; dockLight.intensity = 40 * winOn; dockGlow.material.opacity = 0.7 * winOn; postLights.forEach(p => { if (p.isSprite) p.material.opacity = 0.6 * winOn; });
    vane.rotation.y = Math.sin(t * 0.4) * 0.3 + S.storm * Math.sin(t * 5) * 0.6;
    buoys.forEach(({ b, l, s, ph }) => { const k = Math.max(0, Math.sin(t * 2.2 + ph)) ** 6; s.material.opacity = 0.2 + 0.8 * k; b.position.y = Math.sin(t * 1.2 + ph) * 0.4 * (1 + S.storm * 2); b.rotation.z = Math.sin(t * 1.4 + ph) * 0.1 * (1 + S.storm * 3); });
    smokeL.forEach((s, k) => { const a = ((t * 0.35 + k / 10) % 1); s.position.set(cw / 2 - 2 + a * 4 * (1 + S.storm * 3), ch + 4.5 + a * 7, -1 + Math.sin(a * 6 + k) * 0.6); s.scale.setScalar(1 + a * 3.5); s.material.opacity = 0.22 * (1 - a) * (1 - S.storm * 0.7); });
    // hatch and spare-lamp box
    hatchLid.rotation.x = -(S.hatchOpen ?? 0) * 1.7; lid.rotation.x = -(S.boxOpen ?? 0) * 1.9;
    SL.position.set(...(S.spareLampPos || [0, 0.2, 0])); SL.visible = S.spareVisible !== false; needle.rotation.z = lerp(1.1, 1.25, Math.sin(t * 9) * 0.5 + 0.5) * (S.needleK ?? 1) + (1 - (S.needleK ?? 1)) * -1.1;
    // stairway: lamps flicker, rain and shadow silhouettes on the windows are fx
    stLight.intensity = set === 'int' ? 40 : 0; if (camera) stLight.position.set(camera.position.x - ST.position.x, camera.position.y + 3, camera.position.z - ST.position.z); stFill.intensity = set === 'int' ? 1.3 : 0;
    stLamps.forEach((l, k) => { if (l.isSprite) l.material.opacity = 0.5 + 0.2 * Math.sin(t * 13 + k * 3); });
    // underwater
    uwHemi.intensity = set === 'uw' ? 1.2 : 0; holdLight.intensity = set === 'uw' ? S.holdLight : 0;
    kelpBase.forEach(([x, y, z, ph, s], k) => { tmpQ.setFromEuler(tmpE.set(Math.sin(t * 0.8 + ph) * 0.18, ph, Math.cos(t * 0.7 + ph) * 0.15)); tmpM.compose(v3(x, y, z), tmpQ, v3(s, s, s)); kelp.setMatrixAt(k, tmpM); }); kelp.instanceMatrix.needsUpdate = true;
    rays.forEach((r, k) => { r.material.opacity = 0.05 + 0.03 * Math.sin(t * 0.7 + k); });
    cabDoor.rotation.y = -(S.cabinOpen ?? 0) * 1.6;
    motes.rotation.y = t * 0.01;
    anim.forEach(f => f(t, S));
  }

  return { group: W, update, sky, sea, seaU, bed, ISL, LH, LAMP, lens, lensM, BEAM, hatch, hatchLid, spare, SL, box, glass, CT, DK, rowboat, blackBoat, makeBoat, ST, stWins, stTop, stHatch, stLight,
    UWG, WR, HOLD, cabin, cabDoor, holdLight, MAT, mesh, sprite, glowM, addM, RY, GY, rAt, steps: NSTEP };
}
