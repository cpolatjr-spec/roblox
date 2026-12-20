// The backyard world for "Shrunk in the Backyard": sky, lawn and swaying grass, flowers, pebbles, leaves, the fence,
// Mr. Grubbs's roses, house and garage (with the jar shelves and the map), our house and patio, the ant trail and
// anthill, sprinkler heads, the flood channel, trees, and the kid's room set (the jar on the shelf).
// Everything is built once; update(t, info) animates it from t only.
import * as THREE from 'three';
import { rnd, noise2, fbm2, lerp, ramp, clamp01, v3, NS, FENCE, P0, ROSES, JUNGLE, LADY, HOPPER, WEB, TRAIL, HILL, SPRINK, RIVER, riverX,
  PATIO, CRACKZ, HOUSE, GARAGE, BENCH, SHELF, ROOM, KIDROSE } from './util.js';

const PI = Math.PI;

export function buildWorld({ scene, tm, std, TEX, glowTex, softTex }) {
  const W = new THREE.Group(); scene.add(W);
  const U = { time: { value: 0 }, wind: { value: 1 }, proj: { value: 1500 } };
  const mesh = (g, m, parent = W, x = 0, y = 0, z = 0, cast = true) => { const o = new THREE.Mesh(g, m); o.position.set(x, y, z); o.castShadow = cast; o.receiveShadow = true; parent.add(o); return o; };
  const R = rnd(7);
  const dummy = new THREE.Object3D();
  const inst = (g, m, list, cast = true, parent = W, colors) => {
    const im = new THREE.InstancedMesh(g, m, list.length);
    list.forEach((p, i) => { dummy.position.set(p.x, p.y, p.z); dummy.rotation.set(p.rx || 0, p.ry || 0, p.rz || 0); dummy.scale.set(p.sx ?? p.s ?? 1, p.sy ?? p.s ?? 1, p.sz ?? p.s ?? 1); dummy.updateMatrix(); im.setMatrixAt(i, dummy.matrix);
      if (colors) im.setColorAt(i, colors[i]); });
    im.castShadow = cast; im.receiveShadow = true; im.frustumCulled = false; parent.add(im); return im;
  };
  const canvasTex = (w, h, draw, srgb = true) => { const c = document.createElement('canvas'); c.width = w; c.height = h; draw(c.getContext('2d'), w, h); const t = new THREE.CanvasTexture(c); if (srgb) t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t; };

  // ======================= sky =======================
  const skyU = { top: { value: new THREE.Color('#2f78d8') }, hor: { value: new THREE.Color('#cfe5f6') }, sunDir: { value: v3(-0.45, 0.78, 0.43).normalize() }, sunCol: { value: new THREE.Color('#fff1c8') }, night: { value: 0 } };
  const sky = new THREE.Mesh(new THREE.SphereGeometry(9000, 48, 24), new THREE.ShaderMaterial({
    uniforms: skyU, side: THREE.BackSide, depthWrite: false, fog: false,
    vertexShader: 'varying vec3 vD; void main(){ vD = normalize(position); gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
    fragmentShader: `uniform vec3 top, hor, sunDir, sunCol; uniform float night; varying vec3 vD;
      void main(){ float h = clamp(vD.y, 0.0, 1.0); vec3 c = mix(hor, top, pow(h, 0.55));
        float s = max(dot(vD, sunDir), 0.0); c += sunCol * (pow(s, 900.0) * 30.0 + pow(s, 30.0) * 0.5 + pow(s, 5.0) * 0.12);
        c = mix(c, vec3(0.01, 0.015, 0.05) + vec3(0.02, 0.03, 0.08) * (1.0 - h), night);
        gl_FragColor = vec4(c, 1.0); }`,
  }));
  sky.renderOrder = -10; scene.add(sky);
  // clouds: soft puffy sprites far away, drifting
  const cloudTex = canvasTex(256, 128, (g, w, h) => { for (let i = 0; i < 26; i++) { const x = 40 + R() * 176, y = 50 + R() * 50 - Math.abs(x - 128) * 0.15, r = 22 + R() * 30;
    const gr = g.createRadialGradient(x, y, 0, x, y, r); gr.addColorStop(0, 'rgba(255,255,255,0.95)'); gr.addColorStop(0.6, 'rgba(250,250,255,0.6)'); gr.addColorStop(1, 'rgba(240,244,255,0)'); g.fillStyle = gr; g.fillRect(0, 0, w, h); } });
  const clouds = [];
  for (let i = 0; i < 22; i++) { const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: cloudTex, transparent: true, depthWrite: false, fog: false, opacity: 0.95 }));
    const a = R() * 2 * PI, d = 5000 + R() * 2500; s.position.set(Math.cos(a) * d, 900 + R() * 1600, Math.sin(a) * d); s.scale.set(1800 + R() * 1400, 800 + R() * 500, 1); s.userData = { a, d, w: 0.004 + R() * 0.004 }; scene.add(s); clouds.push(s); }

  // ======================= ground =======================
  const groundM = tm('grass', '#c8e0a0');
  const ground = mesh(new THREE.PlaneGeometry(9000, 9000, 1, 1).rotateX(-PI / 2), groundM, W, 0, 0, 0, false);
  ground.geometry.attributes.uv.array.forEach((_, i, a) => { a[i] *= 9000; });
  // dark soil patches (bare spots) and mossy tones: decals
  const soilM = tm('dirt', '#b89070', { transparent: true, opacity: 0.85, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -1 });
  // the ant highway: a dirt trail across the lawn
  { const g = new THREE.PlaneGeometry(TRAIL.x1 - TRAIL.x0, 26, 120, 6).rotateX(-PI / 2); const p = g.attributes.position;
    for (let i = 0; i < p.count; i++) { const x = p.getX(i), z = p.getZ(i); p.setZ(i, z * (0.8 + 0.4 * noise2(x * 0.05, 3)) + Math.sin(x * 0.02) * 4); p.setY(i, 0.04 + noise2(x * 0.3, z * 0.3) * 0.25); }
    g.computeVertexNormals(); const uv = g.attributes.uv; for (let i = 0; i < uv.count; i++) uv.setXY(i, uv.getX(i) * (TRAIL.x1 - TRAIL.x0), uv.getY(i) * 26);
    const m = mesh(g, soilM, W, (TRAIL.x0 + TRAIL.x1) / 2, 0, TRAIL.z, false); m.renderOrder = 1; }
  const trailZ = x => TRAIL.z + Math.sin((x - (TRAIL.x0 + TRAIL.x1) / 2) * 0.02) * 4;
  // anthill: a mound of soil grains with a dark hole at the top
  { const pts = []; for (let i = 0; i <= 24; i++) { const k = i / 24; pts.push(new THREE.Vector2(HILL.r * (1 - k) + 5 * k, HILL.h * Math.sin(k * PI / 2) ** 0.8 * (1 - 0.15 * k))); }
    pts.push(new THREE.Vector2(0.1, HILL.h - 6));
    const g = new THREE.LatheGeometry(pts, 64); const p = g.attributes.position;
    for (let i = 0; i < p.count; i++) { const x = p.getX(i), y = p.getY(i), z = p.getZ(i); const n = noise2(x * 0.15 + 9, z * 0.15) - 0.5; p.setXYZ(i, x * (1 + n * 0.12), y + n * 3 * (y > 1 ? 1 : 0), z * (1 + n * 0.12)); }
    g.computeVertexNormals(); const uv = g.attributes.uv; for (let i = 0; i < uv.count; i++) uv.setXY(i, uv.getX(i) * 140, uv.getY(i) * 60);
    mesh(g, tm('dirt', '#9a7656'), W, HILL.x, 0, trailZ(HILL.x));
    mesh(new THREE.CircleGeometry(5.5, 24).rotateX(-PI / 2), std('#0c0806', { roughness: 1 }), W, HILL.x, HILL.h - 0.6, trailZ(HILL.x), false);
    const grains = []; for (let i = 0; i < 260; i++) { const a = R() * 2 * PI, d = HILL.r * (0.2 + R() * 1.1), hk = Math.max(0, 1 - d / HILL.r); grains.push({ x: HILL.x + Math.cos(a) * d, y: HILL.h * Math.sin(hk * PI / 2) ** 0.8 * 0.95 + 0.3, z: trailZ(HILL.x) + Math.sin(a) * d, s: 0.6 + R() * 1.4, rx: R() * 3, ry: R() * 3 }); }
    inst(new THREE.DodecahedronGeometry(1, 0), tm('dirt', '#8a6446'), grains); }

  // ======================= grass blades (swaying) =======================
  const bladeG = (() => { const seg = 6, pos = [], uv = [], idx = [];
    for (let i = 0; i <= seg; i++) { const k = i / seg, w = 0.5 * (1 - k * 0.92), bend = k * k * 0.35;
      pos.push(-w, k, bend, w, k, bend, 0, k, bend - 0.06 * (1 - k)); uv.push(0, k, 1, k, 0.5, k); }
    for (let i = 0; i < seg; i++) { const a = i * 3; idx.push(a, a + 1, a + 4, a, a + 4, a + 3, a + 2, a + 3, a + 4); }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); g.setIndex(idx); g.computeVertexNormals(); return g; })();
  const bladeTex = canvasTex(64, 256, (g, w, h) => { const gr = g.createLinearGradient(0, h, 0, 0); gr.addColorStop(0, '#2c4a1a'); gr.addColorStop(0.35, '#5f8a2e'); gr.addColorStop(0.85, '#9cc24a'); gr.addColorStop(1, '#c8d870');
    g.fillStyle = gr; g.fillRect(0, 0, w, h); g.strokeStyle = 'rgba(30,60,10,0.35)'; for (let i = 0; i < 7; i++) { g.lineWidth = 1 + (i === 3 ? 2 : 0); g.beginPath(); g.moveTo(8 + i * 8, h); g.lineTo(28 + i * 1.2, 0); g.stroke(); }
    g.fillStyle = 'rgba(255,255,220,0.25)'; g.fillRect(30, 0, 4, h); });
  const swayGLSL = (sh) => { sh.uniforms.uTime = U.time; sh.uniforms.uWind = U.wind;
    sh.vertexShader = 'uniform float uTime; uniform float uWind;\n' + sh.vertexShader.replace('#include <project_vertex>', `
      vec4 mvPosition = vec4( transformed, 1.0 );
      #ifdef USE_INSTANCING
        mvPosition = instanceMatrix * mvPosition;
        vec3 ip = instanceMatrix[3].xyz; float hh = position.y * position.y;
        float sw = sin(uTime * 1.3 + ip.x * 0.031 + ip.z * 0.022) * 0.65 + sin(uTime * 2.7 + ip.z * 0.09 + ip.x * 0.05) * 0.35;
        float L = length(instanceMatrix[1].xyz);
        mvPosition.x += sw * hh * L * 0.10 * uWind; mvPosition.z += cos(uTime * 1.1 + ip.x * 0.04) * hh * L * 0.05 * uWind;
      #endif
      mvPosition = modelViewMatrix * mvPosition; gl_Position = projectionMatrix * mvPosition;`); };
  const bladeM = new THREE.MeshStandardMaterial({ map: bladeTex, side: THREE.DoubleSide, roughness: 0.55, metalness: 0 });
  bladeM.onBeforeCompile = swayGLSL;
  const inRiver = (x, z) => z > RIVER.z0 - 10 && z < RIVER.z1 + 5 && Math.abs(x - riverX(z)) < RIVER.w / 2;
  const onPatio = (x, z) => x > PATIO.x0 - 2 && x < PATIO.x1 + 2 && z > PATIO.z0 - 2 && z < PATIO.z1 + 2;
  const onTrail = (x, z) => x > TRAIL.x0 - 5 && x < TRAIL.x1 && Math.abs(z - trailZ(x)) < 12;
  const pathX = z => P0[0] + 8 + Math.sin(z / 60) * 6;                               // the hero's way through the jungle
  const clear = (x, z) => (Math.hypot(x - P0[0], z - P0[2]) < 24) || Math.hypot(x - P0[0] - 22, z - P0[2] - 15) < 11 || (z > -10 && z < TRAIL.z && Math.abs(x - pathX(z)) < 12)
    || Math.hypot(x - HOPPER[0], z - HOPPER[2]) < 12 || Math.hypot(x + 112, z - 104) < 9 || (z > 160 && z < 215 && x > -150 && x < 60)
    || Math.hypot(x - 296, z - 304) < 20 || Math.hypot(x - 300, z - 195) < 22 || Math.hypot(x - 250, z - 300) < 20
    || Math.hypot(x - LADY[0], z - LADY[2]) < 22 || Math.hypot(x - WEB.x, z - WEB.z) < 7 || Math.hypot(x - HILL.x, z - trailZ(HILL.x)) < HILL.r + 3
    || Math.hypot(x - KIDROSE[0], z - KIDROSE[2]) < 26 || (Math.abs(z - CRACKZ) < 14 && x < PATIO.x0 + 2 && x > GARAGE.x1 - 5) || x < FENCE.x + 8 && x > FENCE.x - 8;
  const blades = [], bcol = [];
  const addBlade = (x, z, h, w) => { const ry = R() * 2 * PI; if (clear(x + Math.sin(ry) * 0.33 * h, z + Math.cos(ry) * 0.33 * h) || clear(x + Math.sin(ry) * 0.15 * h, z + Math.cos(ry) * 0.15 * h)) return; blades.push({ x, y: 0, z, ry, rx: (R() - 0.5) * 0.25, rz: (R() - 0.5) * 0.25, sx: w, sy: h, sz: h * 0.9 });
    const c = new THREE.Color().setHSL(0.24 + R() * 0.07, 0.45 + R() * 0.25, 0.42 + R() * 0.18); bcol.push(c); };
  // tall jungle (where the shrunk hero walks)
  for (let i = 0; i < 11000; i++) { const x = lerp(JUNGLE.x0, JUNGLE.x1, R()), z = lerp(JUNGLE.z0, JUNGLE.z1, R()); if (clear(x, z) || onTrail(x, z)) continue;
    addBlade(x, z, 20 + R() * 30 * (0.6 + 0.4 * noise2(x * 0.03, z * 0.03)), 1.7 + R() * 1.6); }
  // the lawn on both sides of the fence (shorter); thicker near the house
  for (let i = 0; i < 26000; i++) { const x = lerp(-900, 760, R()), z = lerp(-700, 1260, R());
    if (x > JUNGLE.x0 && x < JUNGLE.x1 && z > JUNGLE.z0 && z < JUNGLE.z1) continue; if (clear(x, z) || onPatio(x, z) || onTrail(x, z) || inRiver(x, z)) continue;
    if (x < GARAGE.x1 + 20 && x > GARAGE.x0 - 20 && z > GARAGE.z0 - 20 && z < GARAGE.z1 + 20) continue;
    addBlade(x, z, 9 + R() * 14 + 10 * noise2(x * 0.01, z * 0.01), 1.4 + R() * 1.4); }
  // river banks: tall grass, and flooded blades poking out of the water
  for (let i = 0; i < 4200; i++) { const z = lerp(RIVER.z0 - 20, RIVER.z1, R()), side = R() < 0.5 ? -1 : 1, d = RIVER.w / 2 + 1 + R() ** 1.6 * 40, x = riverX(z) + side * d; if (onPatio(x, z) || onTrail(x, z)) continue;
    addBlade(x, z, 18 + R() * 28, 1.6 + R() * 1.5); }
  for (let i = 0; i < 380; i++) { const z = lerp(RIVER.z0 + 10, RIVER.z1 - 20, R()), x = riverX(z) + (R() - 0.5) * RIVER.w * 0.92; if (Math.abs(x - riverX(z)) < 7) continue; addBlade(x, z, 6 + R() * 14, 1.4 + R()); }
  const grass = inst(bladeG, bladeM, blades, true, W, bcol);

  // ======================= flowers, clover, pebbles, leaves, twigs, mushrooms =======================
  const scatter = (n, area, keep, make) => { const out = []; for (let i = 0; i < n * 3 && out.length < n; i++) { const x = lerp(area[0], area[1], R()), z = lerp(area[2], area[3], R()); if (keep(x, z)) out.push(make(x, z)); } return out; };
  const lawnOK = (x, z) => !onPatio(x, z) && !onTrail(x, z) && !inRiver(x, z) && !clear(x, z) && !(x < GARAGE.x1 + 10 && x > GARAGE.x0 - 10 && z > GARAGE.z0 - 10 && z < GARAGE.z1 + 10);
  // dandelions + daisies: stem + head
  const flw = scatter(520, [-880, 740, -680, 980], lawnOK, (x, z) => ({ x, z, h: 22 + R() * 30, kind: R() < 0.55 ? 0 : 1, tilt: (R() - 0.5) * 0.3, ry: R() * 6 }));
  for (let i = 0; i < 40; i++) flw.push({ x: lerp(JUNGLE.x0, JUNGLE.x1, R()), z: lerp(JUNGLE.z0, JUNGLE.z1, R()), h: 40 + R() * 25, kind: i % 2, tilt: (R() - 0.5) * 0.2, ry: R() * 6 });
  const flwOK = flw.filter(f => !clear(f.x, f.z) && !onTrail(f.x, f.z));
  inst(new THREE.CylinderGeometry(0.35, 0.5, 1, 6).translate(0, 0.5, 0), std('#4f7a2a', { roughness: 0.6 }), flwOK.map(f => ({ x: f.x, y: 0, z: f.z, rz: f.tilt, ry: f.ry, sx: 1, sy: f.h, sz: 1 })));
  const tipOf = f => ({ x: f.x - Math.sin(f.tilt) * f.h * Math.cos(f.ry) * 0 - Math.sin(f.tilt) * f.h, y: Math.cos(f.tilt) * f.h, z: f.z });
  const petals = new THREE.SphereGeometry(1, 16, 8); petals.scale(1, 0.32, 1);
  const dand = flwOK.filter(f => f.kind === 0), dais = flwOK.filter(f => f.kind === 1);
  // stems lean along local x before ry: compute the tip with the same rotation (ry then rz)
  const tip = f => { const o = new THREE.Object3D(); o.position.set(f.x, 0, f.z); o.rotation.set(0, f.ry, f.tilt); o.updateMatrix(); return v3(0, f.h, 0).applyMatrix4(o.matrix); };
  inst(new THREE.SphereGeometry(1, 14, 10).scale(1, 0.6, 1), std('#f5c518', { roughness: 0.8, emissive: new THREE.Color('#5a4000'), emissiveIntensity: 0.25 }), dand.map(f => { const p = tip(f); return { x: p.x, y: p.y, z: p.z, s: 4 + R() * 1.5 }; }));
  { const dl = dais.map(f => tip(f)); inst(petals, std('#fbfbf4', { roughness: 0.7 }), dl.map(p => ({ x: p.x, y: p.y, z: p.z, s: 4.4, rx: (R() - 0.5) * 0.3 }))); inst(new THREE.SphereGeometry(1, 10, 8), std('#f0b020', { roughness: 0.8 }), dl.map(p => ({ x: p.x, y: p.y + 0.9, z: p.z, s: 1.5 }))); }
  // clover: three hearts on a short stem (leaves only)
  const cloverG = (() => { const sh = new THREE.Shape(); sh.moveTo(0, 0); sh.bezierCurveTo(-1.4, 0.8, -1.2, 2.2, 0, 1.6); sh.bezierCurveTo(1.2, 2.2, 1.4, 0.8, 0, 0); const parts = [];
    for (let k = 0; k < 3; k++) { const g = new THREE.ShapeGeometry(sh, 8); g.rotateX(-PI / 2 + 0.25); g.rotateY(k * 2 * PI / 3); parts.push(g); }
    const g = mergeGeoms(parts); g.translate(0, 1, 0); return g; })();
  inst(cloverG, std('#3e7a2c', { side: THREE.DoubleSide, roughness: 0.6 }), scatter(1400, [-880, 740, -680, 980], lawnOK, (x, z) => ({ x, y: 3 + R() * 6, z, s: 2.2 + R() * 1.6, ry: R() * 6 })), true);
  // pebbles (giant ones on the river banks)
  const rockM = tm('rock', '#b0a898');
  const pebs = scatter(420, [-880, 740, -680, 1000], (x, z) => !onPatio(x, z) && !clear(x, z) && !inRiver(x, z), (x, z) => ({ x, y: 0.3, z, sx: 1 + R() * 3, sy: 0.7 + R() * 1.6, sz: 1 + R() * 3, ry: R() * 6 }));
  for (let i = 0; i < 70; i++) { const z = lerp(RIVER.z0, RIVER.z1 - 30, R()), side = R() < 0.5 ? -1 : 1, x = riverX(z) + side * (RIVER.w / 2 - 2 + R() * 10), s = 6 + R() * 12; pebs.push({ x, y: s * 0.25, z, sx: s, sy: s * (0.55 + R() * 0.3), sz: s * (0.8 + R() * 0.4), ry: R() * 6 }); }
  for (let i = 0; i < 14; i++) { const z = lerp(RIVER.z0 + 40, RIVER.z1 - 60, R()), x = riverX(z) + (R() - 0.5) * RIVER.w * 0.5, s = 5 + R() * 7; if (Math.abs(x - riverX(z)) < 6) continue; pebs.push({ x, y: s * 0.2, z, sx: s, sy: s * 0.7, sz: s, ry: R() * 6 }); }
  inst(new THREE.DodecahedronGeometry(1, 1), rockM, pebs);
  // fallen leaves on the lawn
  const leafG = (() => { const sh = new THREE.Shape(); sh.moveTo(0, -1); sh.bezierCurveTo(0.9, -0.5, 0.8, 0.6, 0, 1.2); sh.bezierCurveTo(-0.8, 0.6, -0.9, -0.5, 0, -1); const g = new THREE.ShapeGeometry(sh, 10); g.rotateX(-PI / 2); return g; })();
  const LCOL = ['#b8862c', '#c86a2a', '#8aa03a', '#d0a040', '#9a5a2a'].map(c => new THREE.Color(c));
  const lvs = scatter(240, [-880, 740, -680, 1250], (x, z) => !inRiver(x, z) && !clear(x, z), (x, z) => ({ x, y: onPatio(x, z) ? PATIO.y + 0.15 : 0.3 + R() * 0.6, z, s: 6 + R() * 9, ry: R() * 6, rx: (R() - 0.5) * 0.3 }));
  inst(leafG, std('#ffffff', { side: THREE.DoubleSide, roughness: 0.8 }), lvs, true, W, lvs.map(() => LCOL[Math.floor(R() * LCOL.length)]));
  inst(new THREE.CylinderGeometry(0.5, 0.7, 1, 6).rotateZ(PI / 2), tm('wood', '#7a5a3a'), scatter(90, [-880, 740, -680, 980], lawnOK, (x, z) => ({ x, y: 0.6, z, sx: 15 + R() * 30, sy: 1, sz: 1, ry: R() * 6 })));
  // mushrooms by the fence
  { const caps = [], stems = []; for (let i = 0; i < 26; i++) { const x = FENCE.x + 14 + R() * 30, z = -200 + R() * 240, h = 4 + R() * 8, r = 3 + R() * 4; stems.push({ x, y: 0, z, sx: 1, sy: h, sz: 1 }); caps.push({ x, y: h, z, sx: r, sy: r * 0.55, sz: r }); }
    inst(new THREE.CylinderGeometry(0.9, 1.2, 1, 10).translate(0, 0.5, 0), std('#efe6d4'), stems); inst(new THREE.SphereGeometry(1, 16, 10, 0, 2 * PI, 0, PI / 2), std('#c0462e', { roughness: 0.5 }), caps); }

  // a fallen grape and its seed next to the spot where the hero is shrunk
  { const gm = new THREE.MeshPhysicalMaterial({ color: '#5a2a6a', roughness: 0.25, clearcoat: 1, clearcoatRoughness: 0.15, sheen: 0.6, sheenColor: new THREE.Color('#c8a0e0') });
    mesh(new THREE.SphereGeometry(9, 32, 24), gm, W, P0[0] + 22, 8.2, P0[2] + 15).scale.set(1, 0.92, 1.05);
    mesh(new THREE.CylinderGeometry(0.6, 0.9, 6, 8), std('#6a5a30'), W, P0[0] + 22, 18, P0[2] + 15).rotation.z = 0.5;
    const sg = new THREE.SphereGeometry(1, 20, 14); const sp = sg.attributes.position; for (let i = 0; i < sp.count; i++) { const y = sp.getY(i); sp.setX(i, sp.getX(i) * (1 - Math.max(0, y) * 0.55)); sp.setZ(i, sp.getZ(i) * (1 - Math.max(0, y) * 0.55)); } sg.computeVertexNormals();
    mesh(sg, std('#c89a5a', { roughness: 0.4 }), W, P0[0] + 5.5, 2.6, P0[2] + 4).scale.set(1.7, 2.6, 1.5); }

  // ======================= the fence =======================
  const woodM = tm('wood', '#c8a479'), woodDk = tm('wood', '#9a7a56');
  { const boards = [], bw = 14, gap = 1.6, cols = []; for (let z = FENCE.z0; z < FENCE.z1; z += bw + gap) { if (Math.abs(z + bw / 2 - FENCE.gapZ) < bw) continue;
      boards.push({ x: FENCE.x, y: FENCE.h / 2 + (R() - 0.5) * 2, z: z + bw / 2, sx: 2.6, sy: FENCE.h + (R() - 0.5) * 3, sz: bw }); cols.push(new THREE.Color().setHSL(0.08, 0.35, 0.6 + R() * 0.12)); }
    inst(new THREE.BoxGeometry(1, 1, 1), tm('wood', '#ffffff'), boards, true, W, cols);
    // pointed tops
    inst(new THREE.CylinderGeometry(0, 7, 6, 4, 1).rotateY(PI / 4).scale(0.19, 1, 1), woodM, boards.map(b => ({ x: b.x, y: b.y + b.sy / 2 + 3, z: b.z })));
    // rails + posts on Mr. Grubbs's side
    for (const y of [22, FENCE.h - 22]) mesh(new THREE.BoxGeometry(4, 9, FENCE.z1 - FENCE.z0), woodDk, W, FENCE.x - 3.3, y, (FENCE.z0 + FENCE.z1) / 2);
    const posts = []; for (let z = FENCE.z0; z <= FENCE.z1; z += 120) posts.push({ x: FENCE.x - 6, y: (FENCE.h + 8) / 2, z, sx: 9, sy: FENCE.h + 8, sz: 9 }); inst(new THREE.BoxGeometry(1, 1, 1), woodDk, posts); }

  // ======================= roses (Mr. Grubbs's bushes + our big one) =======================
  const roseHead = (() => { const parts = []; for (let k = 0; k < 4; k++) { const n = 5 + k; for (let j = 0; j < n; j++) { const g = new THREE.SphereGeometry(1, 10, 6, 0, PI, 0, PI); g.scale(0.55 + k * 0.18, 0.75 + k * 0.1, 0.25);
    g.rotateX(-0.25 - k * 0.32); g.translate(0, 0, 0.18 + k * 0.17); g.rotateY(j / n * 2 * PI + k * 0.5); parts.push(g); } } const g = mergeGeoms(parts); g.translate(0, 0.4, 0); return g; })();
  const leafM = std('#2e5a24', { side: THREE.DoubleSide, roughness: 0.55 });
  function roseBush(x, z, size, n, col, parent = W, big = null) {
    const G = new THREE.Group(); G.position.set(x, 0, z); parent.add(G); const r = rnd(Math.floor(x * 7 + z));
    const stems = [], leaves = [], heads = [];
    for (let i = 0; i < n; i++) { const a = r() * 2 * PI, d = r() * size * 0.4, h = size * (0.55 + r() * 0.55); const top = v3(Math.cos(a) * (d + size * 0.15), h, Math.sin(a) * (d + size * 0.15));
      stems.push({ x: top.x / 2, y: h / 2, z: top.z / 2, sx: 1.2, sy: h, sz: 1.2, rz: -Math.atan2(top.x, h) * 0.9, rx: Math.atan2(top.z, h) * 0.9 });
      heads.push({ x: top.x, y: top.y, z: top.z, s: size * (0.07 + r() * 0.03), ry: r() * 6, rx: (r() - 0.5) * 0.4 });
      for (let k = 0; k < 9; k++) { const f = 0.25 + r() * 0.7; leaves.push({ x: top.x * f + (r() - 0.5) * 6, y: h * f, z: top.z * f + (r() - 0.5) * 6, s: size * 0.06 * (0.7 + r() * 0.6), ry: r() * 6, rx: (r() - 0.5) * 1.2, rz: (r() - 0.5) * 0.8 }); } }
    inst(new THREE.CylinderGeometry(0.5, 0.7, 1, 6), std('#3c5a22'), stems, true, G);
    inst(leafG, leafM, leaves, true, G);
    inst(roseHead, std(col, { roughness: 0.6, side: THREE.DoubleSide }), heads, true, G);
    if (big) { const m = mesh(roseHead, std(big, { roughness: 0.55, side: THREE.DoubleSide, emissive: new THREE.Color(big), emissiveIntensity: 0.08 }), G, 0, size * 1.05, 0); m.scale.setScalar(size * 0.2); G.userData.big = m; mesh(new THREE.CylinderGeometry(1.2, 1.5, size * 1.05, 8).translate(0, size * 0.525, 0), std('#3c5a22'), G); }
    return G;
  }
  for (let z = ROSES.z0; z <= ROSES.z1; z += 60) roseBush(ROSES.x + (R() - 0.5) * 8, z, 70 + R() * 20, 12, z % 120 ? '#d0213a' : '#e8456a');
  const kidRose = roseBush(KIDROSE[0], KIDROSE[2], 80, 10, '#e0405a', W, '#ff2a50');

  // ======================= our house (back wall faces the lawn, -z) =======================
  const sidingTex = canvasTex(256, 256, (g, w, h) => { g.fillStyle = '#e8e2d4'; g.fillRect(0, 0, w, h); for (let y = 0; y < h; y += 32) { g.fillStyle = 'rgba(0,0,0,0.13)'; g.fillRect(0, y + 28, w, 4); g.fillStyle = 'rgba(255,255,255,0.18)'; g.fillRect(0, y, w, 3); } });
  sidingTex.wrapS = sidingTex.wrapT = THREE.RepeatWrapping;
  const sidingM = new THREE.MeshStandardMaterial({ map: sidingTex, color: '#cfe0ea', roughness: 0.8 });
  const HSE = new THREE.Group(); W.add(HSE);
  { const w = HOUSE.x1 - HOUSE.x0, cx = (HOUSE.x0 + HOUSE.x1) / 2, cz = HOUSE.z + HOUSE.depth / 2;
    const g = new THREE.BoxGeometry(w, HOUSE.h, HOUSE.depth); const uv = g.attributes.uv; for (let i = 0; i < uv.count; i++) uv.setXY(i, uv.getX(i) * w / 60, uv.getY(i) * HOUSE.h / 60);
    mesh(g, sidingM, HSE, cx, HOUSE.h / 2, cz);
    // roof: gable along x
    const rs = new THREE.Shape(); rs.moveTo(-HOUSE.depth / 2 - 30, 0); rs.lineTo(0, HOUSE.roof); rs.lineTo(HOUSE.depth / 2 + 30, 0); rs.lineTo(-HOUSE.depth / 2 - 30, 0);
    const rg = new THREE.ExtrudeGeometry(rs, { depth: w + 60, bevelEnabled: false }); rg.rotateY(PI / 2); rg.translate(HOUSE.x0 - 30, HOUSE.h, cz);
    const ruv = rg.attributes.uv; for (let i = 0; i < ruv.count; i++) ruv.setXY(i, ruv.getX(i) * 0.25, ruv.getY(i) * 0.25);
    mesh(rg, tm('tiles', '#7a3a2a'), HSE);
    mesh(new THREE.BoxGeometry(w + 64, 10, 12), std('#f4f4f0'), HSE, cx, HOUSE.h - 4, HOUSE.z - 32);                 // gutter
    mesh(new THREE.CylinderGeometry(4, 4, HOUSE.h, 10), std('#f4f4f0'), HSE, HOUSE.x1 - 10, HOUSE.h / 2, HOUSE.z - 6);  // downpipe
    mesh(new THREE.BoxGeometry(w + 4, 16, 6), std('#f0ece4'), HSE, cx, 10, HOUSE.z - 2);                                // skirting
    // windows with frames, sills, curtains; a back door with steps
    const glassM = new THREE.MeshStandardMaterial({ color: '#2a3c52', roughness: 0.05, metalness: 0.6, envMapIntensity: 1.5 });
    const frameM = std('#ffffff', { roughness: 0.5 }), curtM = tm('canvas', '#e8b04a');
    const win = (x, y, ww, hh) => { mesh(new THREE.BoxGeometry(ww + 12, hh + 12, 6), frameM, HSE, x, y, HOUSE.z - 3); mesh(new THREE.BoxGeometry(ww, hh, 4), glassM, HSE, x, y, HOUSE.z - 7);
      mesh(new THREE.BoxGeometry(4, hh, 4), frameM, HSE, x, y, HOUSE.z - 11); mesh(new THREE.BoxGeometry(ww, 4, 4), frameM, HSE, x, y, HOUSE.z - 11.5);
      mesh(new THREE.BoxGeometry(ww + 24, 6, 14), frameM, HSE, x, y - hh / 2 - 8, HOUSE.z - 7);
      for (const s of [-1, 1]) mesh(new THREE.BoxGeometry(ww * 0.22, hh * 0.9, 2), curtM, HSE, x + s * ww * 0.36, y + 2, HOUSE.z - 3.5); };
    win(-40, 190, 90, 110); win(380, 190, 110, 110); win(80, 340, 80, 80); win(260, 340, 80, 80); win(450, 340, 80, 80);
    mesh(new THREE.BoxGeometry(96, 200, 6), std('#2e5a8a', { roughness: 0.4 }), HSE, 160, 100 + PATIO.y, HOUSE.z - 3);      // back door
    mesh(new THREE.BoxGeometry(110, 212, 4), frameM, HSE, 160, 106 + PATIO.y, HOUSE.z - 1);
    mesh(new THREE.SphereGeometry(4, 12, 8), std('#d8b040', { metalness: 1, roughness: 0.3 }), HSE, 195, 100 + PATIO.y, HOUSE.z - 8);
    mesh(new THREE.BoxGeometry(70, 30, 26), std('#e8e8e0'), HSE, 98, 120 + PATIO.y, HOUSE.z - 12);    // wall lamp box (light below)
    mesh(new THREE.BoxGeometry(80, 70, 60), std('#c8ccd0', { metalness: 0.5, roughness: 0.4 }), HSE, 520, 35, HOUSE.z - 32);   // AC unit
    for (let k = 0; k < 9; k++) mesh(new THREE.BoxGeometry(76, 3, 2), std('#8a9096'), HSE, 520, 10 + k * 6, HOUSE.z - 63);
  }
  // patio: thick stone slabs with cracks between them, moss in the cracks, pots, chairs, a table, a hose reel
  const PAT = new THREE.Group(); W.add(PAT);
  { const sl = [], cols = [], S = PATIO.slab; for (let x = PATIO.x0; x < PATIO.x1 - 5; x += S) for (let z = PATIO.z0; z < PATIO.z1 - 5; z += S) {
      const w = Math.min(S, PATIO.x1 - x) - PATIO.gap, d = Math.min(S, PATIO.z1 - z) - PATIO.gap; sl.push({ x: x + PATIO.gap / 2 + w / 2, y: PATIO.y / 2 + (R() - 0.5) * 0.3, z: z + PATIO.gap / 2 + d / 2, sx: w, sy: PATIO.y, sz: d, ry: (R() - 0.5) * 0.008 });
      cols.push(new THREE.Color().setHSL(0.09, 0.08 + R() * 0.08, 0.62 + R() * 0.12)); }
    inst(new THREE.BoxGeometry(1, 1, 1), tm('slab', '#ffffff'), sl, true, PAT, cols);
    mesh(new THREE.BoxGeometry(PATIO.x1 - PATIO.x0, 0.4, PATIO.z1 - PATIO.z0), tm('dirt', '#4a3a28'), PAT, (PATIO.x0 + PATIO.x1) / 2, 0.2, (PATIO.z0 + PATIO.z1) / 2, false);
    const moss = []; for (let i = 0; i < 900; i++) { const vertical = R() < 0.5, k = Math.floor(R() * 10); const x = vertical ? PATIO.x0 + Math.floor(R() * 10) * S : lerp(PATIO.x0, PATIO.x1, R()), z = vertical ? lerp(PATIO.z0, PATIO.z1, R()) : PATIO.z0 + k * S;
      if (x > PATIO.x1 || z > PATIO.z1) continue; moss.push({ x: x + (R() - 0.5) * 1.6, y: 0.4, z: z + (R() - 0.5) * 1.6, sx: 0.8, sy: 2 + R() * 5, sz: 0.8, ry: R() * 6, rx: (R() - 0.5) * 0.4 }); }
    inst(bladeG, bladeM, moss, false, PAT);
    // pots with plants, garden chairs and a table (giant to the shrunk hero)
    const potM = tm('rock', '#c8643a');
    for (const [x, z, r] of [[-110, 1270, 26], [430, 1265, 30], [440, 1030, 22]]) { mesh(new THREE.CylinderGeometry(r, r * 0.75, r * 1.6, 24).translate(0, r * 0.8 + PATIO.y, 0), potM, PAT, x, 0, z);
      const lv = []; for (let i = 0; i < 40; i++) { const a = R() * 6.3, h = r * 1.6 + PATIO.y + R() * r * 1.8; lv.push({ x: x + Math.cos(a) * r * 0.6 * R(), y: h, z: z + Math.sin(a) * r * 0.6 * R(), s: r * 0.25, ry: a, rx: -0.6 - R() * 0.6 }); } inst(leafG, leafM, lv, true, PAT); }
    const chairM = std('#f2f2ee', { roughness: 0.4 });
    const chair = (x, z, ry) => { const G = new THREE.Group(); G.position.set(x, PATIO.y, z); G.rotation.y = ry; PAT.add(G);
      mesh(new THREE.BoxGeometry(56, 5, 52), chairM, G, 0, 50, 0); mesh(new THREE.BoxGeometry(56, 60, 5), chairM, G, 0, 82, 26);
      for (const [a, b] of [[-25, -23], [25, -23], [-25, 23], [25, 23]]) mesh(new THREE.BoxGeometry(5, 50, 5), chairM, G, a, 25, b); };
    chair(330, 1180, PI * 0.9); chair(240, 1230, PI * 1.1);
    { const G = new THREE.Group(); G.position.set(300, PATIO.y, 1110); PAT.add(G); mesh(new THREE.CylinderGeometry(55, 55, 5, 36), std('#e8e4dc', { roughness: 0.3 }), G, 0, 72, 0); mesh(new THREE.CylinderGeometry(4, 6, 72, 10), std('#666'), G, 0, 36, 0); }
    // hose reel by the wall with the hose snaking across the lawn to the sprinklers
    mesh(new THREE.TorusGeometry(26, 7, 10, 30), std('#2a8a3a', { roughness: 0.5 }), PAT, 450, 40, 1285);
    const hp = [v3(452, 6, 1275), v3(470, 4, 1100), v3(430, 3, 980), v3(SPRINK[2][0] + 40, 3, 700), v3(SPRINK[2][0] + 6, 3, SPRINK[2][1] + 6), v3(SPRINK[0][0] + 30, 3, 420), v3(SPRINK[0][0] + 4, 3, SPRINK[0][1] + 5)];
    mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(hp), 220, 2.6, 10), std('#2a8a3a', { roughness: 0.45 }), W); }

  // ======================= sprinkler heads (pop up on the click) =======================
  const sprinklers = SPRINK.map(([x, z]) => { const G = new THREE.Group(); G.position.set(x, 0, z); W.add(G);
    mesh(new THREE.CylinderGeometry(6, 6.5, 3, 20), std('#1d1d1d', { roughness: 0.4 }), G, 0, 1.5, 0);
    const riser = new THREE.Group(); G.add(riser); mesh(new THREE.CylinderGeometry(2.6, 2.6, 12, 16), std('#2a2a2a', { roughness: 0.35 }), riser, 0, -3, 0);
    const head = new THREE.Group(); head.position.y = 3.3; riser.add(head); mesh(new THREE.CylinderGeometry(3.2, 3.2, 2.4, 16), std('#e0b020', { roughness: 0.4 }), head, 0, 0, 0);
    mesh(new THREE.CylinderGeometry(0.8, 1.1, 5, 8).rotateZ(-1.0), std('#c0c0c0', { metalness: 1, roughness: 0.3 }), head, 2.2, 1.4, 0);
    mesh(new THREE.BoxGeometry(5, 1, 1.2), std('#e0b020'), head, -2.5, 1.2, 0);           // the impact arm
    return { G, riser, head }; });

  // ======================= the flood channel water =======================
  const waterU = { time: U.time, level: { value: -2 }, sunDir: skyU.sunDir, deep: { value: new THREE.Color('#1d5a6a') }, shallow: { value: new THREE.Color('#5fb8c8') }, sky: { value: new THREE.Color('#bfe0f8') }, flow: { value: 1 } };
  const water = (() => { const nz = 260, nx = 12, pos = [], uv = [], idx = [], z0 = RIVER.z0 - 30, z1 = RIVER.z1 + 4;
    for (let j = 0; j <= nz; j++) { const z = lerp(z0, z1, j / nz), cx = riverX(z); for (let i = 0; i <= nx; i++) { const u = i / nx; pos.push(cx + (u - 0.5) * (RIVER.w + 8), 0, z); uv.push(u, z); } }
    for (let j = 0; j < nz; j++) for (let i = 0; i < nx; i++) { const a = j * (nx + 1) + i, b = a + nx + 1; idx.push(a, b, a + 1, a + 1, b, b + 1); }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); g.setIndex(idx);
    const m = new THREE.ShaderMaterial({ uniforms: waterU, transparent: true, depthWrite: false, side: THREE.DoubleSide,
      vertexShader: `uniform float time, level; varying vec2 vUv; varying vec3 vW;
        void main(){ vUv = uv; vec3 p = position; float e = 1.0 - pow(abs(uv.x - 0.5) * 2.0, 3.0);
          p.y = level + (sin(uv.y * 0.35 - time * 7.0 + uv.x * 3.0) * 0.35 + sin(uv.y * 0.9 - time * 11.0) * 0.18) * e;
          vec4 w = modelMatrix * vec4(p, 1.0); vW = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }`,
      fragmentShader: `uniform float time, flow; uniform vec3 deep, shallow, sky, sunDir; varying vec2 vUv; varying vec3 vW;
        float h(vec2 p){ return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
        float n(vec2 p){ vec2 i = floor(p), f = fract(p); f = f*f*(3.0-2.0*f); return mix(mix(h(i), h(i+vec2(1,0)), f.x), mix(h(i+vec2(0,1)), h(i+vec2(1,1)), f.x), f.y); }
        void main(){ vec2 p = vec2(vUv.x * 9.0, vUv.y * 0.22 - time * 2.6 * flow);
          float f = n(p) * 0.5 + n(p * 2.3 + 7.0) * 0.3 + n(p * 5.1 - time) * 0.2;
          float edge = abs(vUv.x - 0.5) * 2.0;
          vec3 c = mix(deep, shallow, 0.35 + 0.4 * f);
          vec3 V = normalize(cameraPosition - vW); float fr = pow(1.0 - max(V.y, 0.0), 3.0);
          c = mix(c, sky, 0.25 + fr * 0.55);
          vec3 N = normalize(vec3((n(p * 3.0) - 0.5) * 0.6, 1.0, (n(p * 3.0 + 3.0) - 0.5) * 0.6));
          float sp = pow(max(dot(reflect(-sunDir, N), V), 0.0), 60.0); c += vec3(1.0, 0.95, 0.85) * sp * 2.5;
          float foam = smoothstep(0.62, 0.8, f + edge * 0.35) + smoothstep(0.86, 1.0, edge);
          c = mix(c, vec3(0.92, 0.97, 1.0), clamp(foam, 0.0, 1.0) * 0.8);
          float a = mix(0.82, 0.96, foam) * smoothstep(1.0, 0.92, edge);
          gl_FragColor = vec4(c, a); }` });
    const o = new THREE.Mesh(g, m); o.renderOrder = 2; o.frustumCulled = false; W.add(o); return o; })();

  // ======================= trees + background houses + the neighbours' fences =======================
  { const trunkM = tm('wood', '#6a4a32'), canM = [std('#3c6a2c'), std('#4a7a30'), std('#2f5a24')];
    const tree = (x, z, s) => { mesh(new THREE.CylinderGeometry(14 * s, 22 * s, 260 * s, 12).translate(0, 130 * s, 0), trunkM, W, x, 0, z);
      const cl = []; for (let i = 0; i < 26; i++) { const a = R() * 6.3, d = R() * 120 * s; cl.push({ x: x + Math.cos(a) * d, y: 250 * s + R() * 140 * s, z: z + Math.sin(a) * d, s: (55 + R() * 45) * s }); }
      inst(new THREE.IcosahedronGeometry(1, 2), canM[Math.floor(R() * 3)], cl); };
    tree(700, 300, 1.4); tree(-560, -380, 1.2); tree(900, -300, 1.6); tree(-1100, 900, 1.5); tree(620, -650, 1.3); tree(1100, 1500, 1.6);
    // Mr. Grubbs's house beyond his lawn, and other houses down the street
    const hcol = ['#d8c8a8', '#b8c8d8', '#e0d0c0', '#c8b8b8', '#d0d8c0'];
    const house = (x, z, w, d, h, c, ry = 0) => { const G = new THREE.Group(); G.position.set(x, 0, z); G.rotation.y = ry; W.add(G);
      const g = new THREE.BoxGeometry(w, h, d); const uv = g.attributes.uv; for (let i = 0; i < uv.count; i++) uv.setXY(i, uv.getX(i) * w / 60, uv.getY(i) * h / 60);
      mesh(g, new THREE.MeshStandardMaterial({ map: sidingTex, color: c, roughness: 0.85 }), G, 0, h / 2, 0);
      const rs = new THREE.Shape(); rs.moveTo(-d / 2 - 25, 0); rs.lineTo(0, h * 0.45); rs.lineTo(d / 2 + 25, 0); rs.lineTo(-d / 2 - 25, 0);
      const rg = new THREE.ExtrudeGeometry(rs, { depth: w + 40, bevelEnabled: false }); rg.rotateY(PI / 2); rg.translate(-w / 2 - 20, h, 0); const ruv = rg.attributes.uv; for (let i = 0; i < ruv.count; i++) ruv.setXY(i, ruv.getX(i) * 0.25, ruv.getY(i) * 0.25);
      mesh(rg, tm('tiles', ['#6a3a2a', '#4a4a52', '#7a4a32'][Math.floor(R() * 3)]), G);
      for (let k = 0; k < 4; k++) { const wx = -w / 2 + w * (k + 0.5) / 4; mesh(new THREE.BoxGeometry(70, 80, 6), std('#2a3c52', { metalness: 0.5, roughness: 0.1 }), G, wx, h * 0.55, -d / 2 - 2); mesh(new THREE.BoxGeometry(80, 90, 3), std('#ffffff'), G, wx, h * 0.55, -d / 2 - 0.5); }
      return G; };
    house(-900, 300, 600, 500, 380, hcol[0], PI / 2);
    for (let i = 0; i < 6; i++) house(-1500 + i * 700, 2600 + (i % 2) * 120, 520, 420, 340 + (i % 3) * 40, hcol[i % 5]);
    for (let i = 0; i < 5; i++) house(-1700 + i * 900, -1700, 520, 420, 360, hcol[(i + 2) % 5], PI);
    for (let i = 0; i < 4; i++) house(1700, -900 + i * 800, 520, 420, 360, hcol[(i + 1) % 5], -PI / 2);
    // back fences of the yard
    const bf = []; for (let x = -1300; x < 1300; x += 15.6) bf.push({ x, y: FENCE.h / 2, z: -720, sx: 14, sy: FENCE.h, sz: 2.6 }); for (let z = -720; z < 1700; z += 15.6) bf.push({ x: 800, y: FENCE.h / 2, z, sx: 2.6, sy: FENCE.h, sz: 14 });
    inst(new THREE.BoxGeometry(1, 1, 1), woodM, bf); }

  // ======================= Mr. Grubbs's garage (door open toward the fence gap) =======================
  const GAR = new THREE.Group(); W.add(GAR);
  const jars = [];                                           // { m: jar mesh group, pos, person: index or -1 }
  const glassM = new THREE.MeshPhysicalMaterial({ color: '#e8f4f0', roughness: 0.05, metalness: 0, transmission: 0.92, thickness: 0.6, ior: 1.45, transparent: true, opacity: 0.55, depthWrite: false, side: THREE.DoubleSide, envMapIntensity: 1.6, clearcoat: 1 });
  const lidM = std('#c8a040', { metalness: 0.9, roughness: 0.35 });
  const jarG = new THREE.CylinderGeometry(5.2, 5.2, 13, 28, 1, true), jarBot = new THREE.CircleGeometry(5.2, 28).rotateX(-PI / 2), lidG = new THREE.CylinderGeometry(5.5, 5.5, 2, 28);
  function makeJar(parent, x, y, z, person) { const G = new THREE.Group(); G.position.set(x, y, z); parent.add(G);
    const m = new THREE.Mesh(jarG, glassM); m.position.y = 6.5; m.renderOrder = 3; G.add(m); mesh(jarBot, glassM, G, 0, 0.1, 0, false);
    mesh(lidG, lidM, G, 0, 14, 0); for (let k = 0; k < 5; k++) mesh(new THREE.CircleGeometry(0.35, 8).rotateX(-PI / 2), std('#1a1a1a'), G, Math.cos(k * 1.3) * 2.5 * (k ? 1 : 0), 15.05, Math.sin(k * 1.3) * 2.5 * (k ? 1 : 0), false);
    // a paper label
    const lab = mesh(new THREE.CylinderGeometry(5.25, 5.25, 3.2, 28, 1, true, -0.6, 1.2), std('#f0e6c8', { side: THREE.DoubleSide }), G, 0, 3.4, 0, false);
    const J = { G, x, y, z, person, lab }; jars.push(J); return J; }
  { const { x0, x1, z0, z1, h } = GARAGE, cx = (x0 + x1) / 2, cz = (z0 + z1) / 2, wallM = tm('plaster', '#d8d0c0'), concrete = tm('slab', '#a8a49c');
    mesh(new THREE.BoxGeometry(x1 - x0, 2, z1 - z0), concrete, GAR, cx, 0.9, cz, false);
    mesh(new THREE.BoxGeometry(10, h, z1 - z0 + 20), wallM, GAR, x0 - 5, h / 2, cz);                                  // back wall
    for (const z of [z0 - 5, z1 + 5]) mesh(new THREE.BoxGeometry(x1 - x0 + 20, h, 10), wallM, GAR, cx, h / 2, z);       // side walls
    mesh(new THREE.BoxGeometry(x1 - x0 + 40, 12, z1 - z0 + 40), tm('tiles', '#5a5a62'), GAR, cx, h + 6, cz);            // flat roof
    const dz0 = z0 + 30, dz1 = z1 - 30;                                                                                    // door opening
    for (const [a, b] of [[z0 - 10, dz0], [dz1, z1 + 10]]) mesh(new THREE.BoxGeometry(10, h, b - a), wallM, GAR, x1 + 5, h / 2, (a + b) / 2);
    mesh(new THREE.BoxGeometry(10, h - 190, dz1 - dz0), wallM, GAR, x1 + 5, 190 + (h - 190) / 2, (dz0 + dz1) / 2);
    mesh(new THREE.CylinderGeometry(12, 12, dz1 - dz0, 16).rotateX(PI / 2), std('#8a8a8a', { metalness: 0.7, roughness: 0.4 }), GAR, x1 - 8, 196, (dz0 + dz1) / 2);   // rolled-up door
    mesh(new THREE.BoxGeometry(70, 12, 280), concrete, W, x1 + 40, 0.5, (dz0 + dz1) / 2, false);                       // driveway apron
    // shelves on the back wall with rows of jars (people in most of them)
    const shelfM = tm('wood', '#a07a50');
    let pIdx = 0;
    SHELF.ys.forEach((y, row) => { mesh(new THREE.BoxGeometry(SHELF.d, 3, SHELF.z1 - SHELF.z0), shelfM, GAR, SHELF.x + SHELF.d / 2 - 12, y - 1.5, (SHELF.z0 + SHELF.z1) / 2);
      for (let z = SHELF.z0 + 9; z < SHELF.z1 - 5; z += 14.5) { const full = (Math.floor((z - SHELF.z0) / 14.5) + row) % 5 !== 3; makeJar(GAR, SHELF.x + 1, y, z, full ? pIdx++ : -1); } });
    for (const z of [SHELF.z0, SHELF.z1]) mesh(new THREE.BoxGeometry(SHELF.d, 120, 3), shelfM, GAR, SHELF.x + SHELF.d / 2 - 12, 110, z);
    // workbench with jars, tools, the map on the wall above it
    const { x0: bx0, x1: bx1, z0: bz0, z1: bz1, y: by } = BENCH;
    mesh(new THREE.BoxGeometry(bx1 - bx0, 5, bz1 - bz0), tm('wood', '#8a6440'), GAR, (bx0 + bx1) / 2, by - 2.5, (bz0 + bz1) / 2);
    for (const x of [bx0 + 6, bx1 - 6]) for (const z of [bz0 + 5, bz1 - 5]) mesh(new THREE.BoxGeometry(5, by - 5, 5), tm('wood', '#6a4a30'), GAR, x, (by - 5) / 2, z);
    for (let k = 0; k < 5; k++) makeJar(GAR, bx0 + 22 + k * 15, by, bz0 + 30 + (k % 2) * 6, k < 3 ? pIdx++ : -1);
    // pegboard with tools
    mesh(new THREE.BoxGeometry(bx1 - bx0, 70, 2), std('#c8a878'), GAR, (bx0 + bx1) / 2, by + 45, z0 + 1);
    for (let k = 0; k < 7; k++) { const x = bx0 + 15 + k * 22; mesh(new THREE.BoxGeometry(2.5, 26, 1.5), std('#3a3a40', { metalness: 0.8, roughness: 0.3 }), GAR, x, by + 50, z0 + 3); mesh(new THREE.BoxGeometry(8, 5, 2), std(['#d03a2a', '#2a6ad0', '#e0b020'][k % 3]), GAR, x, by + 36, z0 + 3); }
    // paint cans, boxes, a rake and a shovel
    for (let k = 0; k < 6; k++) mesh(new THREE.CylinderGeometry(8, 8, 14, 18), std(['#d84a3a', '#3a7ad8', '#e8c040', '#5aa04a'][k % 4], { metalness: 0.4, roughness: 0.4 }), GAR, x1 - 30 - (k % 3) * 18, 8, z0 + 15 + Math.floor(k / 3) * 18);
    for (let k = 0; k < 3; k++) mesh(new THREE.BoxGeometry(40, 30, 34), tm('canvas', '#b89060'), GAR, x0 + 40 + k * 44, 15 + (k === 1 ? 30 : 0), z1 - 25);
    mesh(new THREE.CylinderGeometry(1.5, 1.5, 150, 8).rotateZ(0.12), tm('wood', '#a07a50'), GAR, x1 - 14, 75, z1 - 14);
    mesh(new THREE.BoxGeometry(36, 3, 6), std('#5a5a5a', { metalness: 0.8 }), GAR, x1 - 5, 148, z1 - 14);
    // the map of the neighbourhood: every house crossed out but ours
    const mapTex = canvasTex(1024, 768, (g, w, h) => { g.fillStyle = '#efe4c8'; g.fillRect(0, 0, w, h); g.strokeStyle = '#c8b890'; g.lineWidth = 2; for (let i = 0; i < w; i += 64) { g.beginPath(); g.moveTo(i, 0); g.lineTo(i, h); g.stroke(); } for (let j = 0; j < h; j += 64) { g.beginPath(); g.moveTo(0, j); g.lineTo(w, j); g.stroke(); }
      g.fillStyle = '#9a9a9a'; g.fillRect(0, 340, w, 70); g.fillRect(470, 0, 70, h); g.fillStyle = '#f4f0e0'; for (let i = 0; i < w; i += 60) g.fillRect(i, 372, 30, 6);
      g.font = 'bold 34px sans-serif'; g.fillStyle = '#3a3a3a'; g.fillText('MAPLE STREET', 40, 330); g.fillText('OAK LANE', 560, 60);
      const hs = []; for (let i = 0; i < 6; i++) { hs.push([40 + i * 70 + (i > 5 ? 0 : 0), 230]); hs.push([40 + i * 70, 440]); } for (let i = 0; i < 6; i++) { hs.push([580 + i * 70, 230]); hs.push([580 + i * 70, 440]); }
      hs.forEach(([x, y], i) => { g.fillStyle = ['#d8a070', '#90b0d0', '#c0d090', '#e0c080'][i % 4]; g.fillRect(x, y, 52, 52); g.fillStyle = '#7a4a3a'; g.beginPath(); g.moveTo(x - 4, y); g.lineTo(x + 26, y - 26); g.lineTo(x + 56, y); g.fill();
        if (i !== 17) { g.strokeStyle = '#d0101a'; g.lineWidth = 11; g.lineCap = 'round'; g.beginPath(); g.moveTo(x - 6, y - 26); g.lineTo(x + 58, y + 58); g.moveTo(x + 58, y - 26); g.lineTo(x - 6, y + 58); g.stroke(); }
        else { g.strokeStyle = '#1a6ad0'; g.lineWidth = 5; g.beginPath(); g.arc(x + 26, y + 20, 52, 0, 7); g.stroke(); } });
      g.fillStyle = '#d0101a'; g.font = 'bold 44px sans-serif'; g.fillText('MINE.', 760, 700); });
    const map = mesh(new THREE.PlaneGeometry(112, 84), new THREE.MeshStandardMaterial({ map: mapTex, roughness: 0.9 }), GAR, (bx0 + bx1) / 2 + 6, by + 96, z0 + 2.5, false);
    for (const [dx, dy] of [[-54, 40], [54, 40], [-54, -40], [54, -40]]) mesh(new THREE.SphereGeometry(1.4, 8, 6), std('#d02020'), GAR, (bx0 + bx1) / 2 + 6 + dx, by + 96 + dy, z0 + 3.5, false);
    GAR.userData.map = map;
    // hanging bulb
    mesh(new THREE.CylinderGeometry(0.4, 0.4, 40, 6), std('#222'), GAR, (x0 + x1) / 2 - 30, h - 20, cz, false);
    const bulb = mesh(new THREE.SphereGeometry(5, 16, 12), new THREE.MeshStandardMaterial({ color: '#fff2c0', emissive: new THREE.Color('#ffd890'), emissiveIntensity: 3 }), GAR, (x0 + x1) / 2 - 30, h - 44, cz, false);
    GAR.userData.bulb = bulb; }
  // spare jars + the shelf for the kid's room
  // ======================= the kid's room (the jar on my shelf) =======================
  const ROOMG = new THREE.Group(); ROOMG.position.set(ROOM.x, 0, ROOM.z); W.add(ROOMG);
  const roomWin = {};
  { const wp = canvasTex(256, 256, (g, w, h) => { g.fillStyle = '#7ab0d8'; g.fillRect(0, 0, w, h); for (let x = 0; x < w; x += 32) { g.fillStyle = 'rgba(255,255,255,0.22)'; g.fillRect(x, 0, 12, h); } for (let y = 16; y < h; y += 64) for (let x = 16; x < w; x += 64) { g.fillStyle = '#f4d060'; g.beginPath(); for (let k = 0; k < 10; k++) { const a = k * PI / 5 - PI / 2, r = k % 2 ? 5 : 11; g.lineTo(x + Math.cos(a) * r, y + Math.sin(a) * r); } g.fill(); } });
    wp.wrapS = wp.wrapT = THREE.RepeatWrapping; wp.repeat.set(4, 3);
    mesh(new THREE.PlaneGeometry(600, 400), new THREE.MeshStandardMaterial({ map: wp, roughness: 0.9 }), ROOMG, 0, 200, 60, false).rotation.y = PI;            // back wall (faces -z)
    mesh(new THREE.PlaneGeometry(600, 600).rotateX(-PI / 2), tm('wood', '#b88a5a'), ROOMG, 0, 0, -200, false);
    mesh(new THREE.BoxGeometry(240, 8, 60), tm('wood', '#e8e0d0'), ROOMG, -40, 96, 30);                                        // the shelf
    for (const x of [-140, 60]) mesh(new THREE.BoxGeometry(6, 26, 40), std('#e8e0d0'), ROOMG, x, 84, 40);
    // books, a toy car, a ball, a trophy on the shelf
    for (let k = 0; k < 9; k++) mesh(new THREE.BoxGeometry(7, 34 + (k % 3) * 5, 24), std(['#c83a3a', '#3a6ac8', '#e8b030', '#3a9a5a', '#8a4ac8'][k % 5]), ROOMG, -150 + k * 7.6, 100 + 17 + (k % 3) * 2.5, 34);
    { const car = new THREE.Group(); car.position.set(30, 100, 24); ROOMG.add(car); mesh(new THREE.BoxGeometry(30, 9, 14), std('#e02a2a', { metalness: 0.3, roughness: 0.3 }), car, 0, 7, 0); mesh(new THREE.BoxGeometry(16, 7, 12), std('#e02a2a'), car, -2, 14, 0);
      for (const [a, b] of [[-10, -7], [10, -7], [-10, 7], [10, 7]]) mesh(new THREE.CylinderGeometry(3.5, 3.5, 2, 14).rotateX(PI / 2), std('#1a1a1a'), car, a, 3.5, b); }
    mesh(new THREE.SphereGeometry(11, 24, 16), std('#2a8ad8', { roughness: 0.3 }), ROOMG, -120, 111, 22);
    // window on the left wall with day / night light
    const sky2 = mesh(new THREE.PlaneGeometry(140, 150), new THREE.MeshBasicMaterial({ color: '#a8d4ff' }), ROOMG, 210, 230, 59, false); sky2.rotation.y = PI; roomWin.sky = sky2;
    mesh(new THREE.BoxGeometry(160, 10, 8), std('#ffffff'), ROOMG, 210, 152, 56); mesh(new THREE.BoxGeometry(160, 10, 8), std('#ffffff'), ROOMG, 210, 308, 56);
    for (const x of [130, 210, 290]) mesh(new THREE.BoxGeometry(8, 160, 8), std('#ffffff'), ROOMG, x, 230, 56);
    roomWin.light = new THREE.SpotLight('#fff0d0', 0, 900, 0.7, 0.6, 1.2); roomWin.light.position.set(ROOM.x + 210, 260, ROOM.z - 60); roomWin.light.target.position.set(ROOM.x - 30, 100, ROOM.z + 30); scene.add(roomWin.light, roomWin.light.target);
  }
  const roomJar = makeJar(ROOMG, -60, 100, 30, -2);              // Mr. Grubbs's jar (filled in engine)

  // ======================= dew drops (big as boulders, a tiny rainbow inside) =======================
  const dewM = new THREE.MeshPhysicalMaterial({ color: '#ffffff', roughness: 0.02, metalness: 0, transmission: 1, thickness: 3, ior: 1.33, transparent: true, envMapIntensity: 2.5, clearcoat: 1, clearcoatRoughness: 0.02, specularIntensity: 1 });
  const drops = []; { const r = rnd(99); let n = 0; for (let i = 0; i < blades.length && n < 520; i++) { const b = blades[i]; if (b.sy < 22 || b.x < JUNGLE.x0 || b.x > JUNGLE.x1 || b.z < JUNGLE.z0 || b.z > JUNGLE.z1) continue; if (r() > 0.09) continue;
    const k = 0.5 + r() * 0.4, s = 1.4 + r() * 1.6; drops.push({ x: b.x + Math.sin(b.ry) * b.sz * 0.35 * k * k, y: b.sy * k - s * 0.6, z: b.z + Math.cos(b.ry) * b.sz * 0.35 * k * k, sx: s, sy: s * 1.12, sz: s }); n++; } }
  // the hero drop near his path, with a rainbow
  const heroDrop = { x: pathX(70) + 4.5, y: 9, z: 70 }; drops.push({ x: heroDrop.x, y: heroDrop.y, z: heroDrop.z, sx: 3.2, sy: 3.6, sz: 3.2 });
  const dewIM = inst(new THREE.SphereGeometry(1, 24, 16), dewM, drops, false);
  mesh(new THREE.CylinderGeometry(0.5, 0.9, 1, 6).translate(0, 0.5, 0).scale(1, heroDrop.y + 3.4, 1), std('#5f8a2e'), W, heroDrop.x - 0.3, 0, heroDrop.z + 1.5);
  const rainbowTex = canvasTex(128, 128, (g, w, h) => { const cols = ['#ff3030', '#ff9a20', '#ffee30', '#40e040', '#30a0ff', '#8a40ff']; cols.forEach((c, i) => { g.strokeStyle = c; g.globalAlpha = 0.85; g.lineWidth = 6; g.beginPath(); g.arc(64, 92, 46 - i * 6, PI * 1.05, PI * 1.95); g.stroke(); }); });
  const rainbows = []; for (const d of drops.slice(-60)) { const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: rainbowTex, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, opacity: 0.55 })); s.position.set(d.x, d.y, d.z); s.scale.setScalar(d.sx * 1.4); W.add(s); rainbows.push(s); }

  // ======================= floating pollen / dust in the sunbeams =======================
  const pollen = (() => { const n = 2600, p = new Float32Array(n * 3), seed = new Float32Array(n); const r = rnd(5);
    for (let i = 0; i < n; i++) { const zone = i % 3; const x = zone === 0 ? lerp(JUNGLE.x0, JUNGLE.x1, r()) : zone === 1 ? lerp(-150, 480, r()) : lerp(-640, -330, r()), z = zone === 0 ? lerp(JUNGLE.z0, JUNGLE.z1, r()) : zone === 1 ? lerp(280, 1290, r()) : lerp(985, 1265, r());
      p.set([x, r() * (zone === 2 ? 200 : 60), z], i * 3); seed[i] = r() * 100; }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(p, 3)); g.setAttribute('seed', new THREE.BufferAttribute(seed, 1));
    const m = new THREE.ShaderMaterial({ uniforms: { time: U.time, map: { value: glowTex }, size: { value: 0.22 }, proj: U.proj }, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
      vertexShader: `uniform float time, size, proj; attribute float seed; varying float vA;
        void main(){ vec3 p = position; p.x += sin(time * 0.3 + seed) * 3.0; p.y += sin(time * 0.21 + seed * 1.7) * 2.5 + mod(time * 0.6 + seed, 6.0) - 3.0; p.z += cos(time * 0.27 + seed * 0.7) * 3.0;
          vec4 mv = modelViewMatrix * vec4(p, 1.0); gl_PointSize = min(40.0, proj * size * (0.6 + 0.8 * fract(seed * 3.7)) / -mv.z); vA = 0.6 + 0.4 * sin(time * 2.0 + seed * 5.0); gl_Position = projectionMatrix * mv; }`,
      fragmentShader: 'uniform sampler2D map; varying float vA; void main(){ vec4 c = texture2D(map, gl_PointCoord); gl_FragColor = vec4(vec3(1.0, 0.95, 0.75) * c.a * vA * 0.7, 1.0); }' });
    const o = new THREE.Points(g, m); o.frustumCulled = false; W.add(o); return o; })();

  function update(t, info = {}) {
    U.time.value = t; U.wind.value = info.wind ?? 1;
    for (const c of clouds) { const a = c.userData.a + t * c.userData.w * 0.05; c.position.x = Math.cos(a) * c.userData.d; c.position.z = Math.sin(a) * c.userData.d; }
    // sprinklers: pop up at the click, then the head turns in ticks (ch-ch-ch)
    const pop = info.sprinkPop ?? 0, tick = info.sprinkTick ?? 0;
    sprinklers.forEach((s, i) => { s.riser.position.y = 4.5 * pop; s.head.rotation.y = tick > 0 ? Math.floor(tick * 7 + i) * 0.22 + Math.sin(tick * 44) * 0.03 : 0; });
    waterU.level.value = info.waterLevel ?? -3; water.visible = waterU.level.value > -1;
    pollen.visible = info.pollen !== false;
    rainbows.forEach((s, i) => { s.material.opacity = 0.45 + 0.25 * Math.sin(t * 2 + i); });
    if (info.night !== undefined) { skyU.night.value = info.night; }
  }

  return { group: W, update, U, skyU, waterU, water, grass, sprinklers, jars, makeJar, GAR, ROOMG, roomWin, roomJar, kidRose, heroDrop, trailZ, pathX, dewIM, glassM, roseBush, leafG, mesh };
}

// merge simple non-indexed / indexed geometries (position + normal + uv)
function mergeGeoms(list) {
  const pos = [], nor = [], uv = [];
  for (const g0 of list) { const g = g0.index ? g0.toNonIndexed() : g0; g.computeVertexNormals(); pos.push(...g.attributes.position.array); nor.push(...g.attributes.normal.array); if (g.attributes.uv) uv.push(...g.attributes.uv.array); else uv.push(...new Array(g.attributes.position.count * 2).fill(0)); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(nor, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); return g;
}
