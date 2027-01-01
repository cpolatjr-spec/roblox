// Character mockups of the snow warrior film. t = view number: see VIEWS.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { GTAOPass } from 'three/addons/postprocessing/GTAOPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';
import { loadTextureSets, kindFor, KINDS } from './textures.js';
import { Face, EXPRESSIONS } from './faces.js';
import { dressBeast } from './beast.js';
import { wear, skyEnv } from './look.js';
EXPRESSIONS.resolve = { eyes: 'open', mouth: 'line', brows: 'angry' };
const rn = s => () => ((s = (s * 16807) % 2147483647) / 2147483647);
const hash = (a, b) => { const x = Math.sin(a * 127.1 + b * 311.7) * 43758.5453; return x - Math.floor(x); };
const vn = (x, y) => { const i = Math.floor(x), j = Math.floor(y), f = x - i, g = y - j, u = f * f * (3 - 2 * f), v = g * g * (3 - 2 * g), m = (a, b, k) => a + (b - a) * k; return m(m(hash(i, j), hash(i + 1, j), u), m(hash(i, j + 1), hash(i + 1, j + 1), u), v); };
const fbm = (x, y) => vn(x, y) * .5 + vn(x * 2.1, y * 2.1) * .27 + vn(x * 4.3, y * 4.3) * .15 + vn(x * 8.7, y * 8.7) * .08;
const groundY = (x, z) => (fbm(x * .16 + 9, z * .16 + 4) - .5) * 1.3 * Math.min(1, Math.max(0, (Math.hypot(x, z) - 5) / 9)) + (fbm(x * 1.3, z * 1.3) - .5) * .16;

export async function createTest(gl, out, W, H) {
  const R = new THREE.WebGLRenderer({ canvas: gl, preserveDrawingBuffer: true }); R.setSize(W, H, false);
  R.toneMapping = THREE.ACESFilmicToneMapping; R.toneMappingExposure = 0.95; R.shadowMap.enabled = true; R.shadowMap.type = THREE.PCFSoftShadowMap;
  out.width = W; out.height = H; const g = out.getContext('2d');
  const TEX = await loadTextureSets(Object.keys(KINDS), 8), loader = new GLTFLoader();
  const load = f => new Promise((res, rej) => loader.load(`./${f}.json`, x => res(x.scene), undefined, rej));
  const S = new THREE.Scene(), pm = new THREE.PMREMGenerator(R), cam = new THREE.PerspectiveCamera(30, W / H, .1, 2000);
  // ---- sky ----
  const U = { top: { value: new THREE.Color('#0c1a34') }, mid: { value: new THREE.Color('#34598a') }, hor: { value: new THREE.Color('#c79a92') } };
  const sky = new THREE.Mesh(new THREE.SphereGeometry(900, 48, 32), new THREE.ShaderMaterial({ side: THREE.BackSide, depthWrite: false, fog: false, uniforms: U, vertexShader: 'varying vec3 d; void main(){ d=position; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }',
    fragmentShader: `varying vec3 d; uniform vec3 top,mid,hor; float h(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);} float n(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h(i),h(i+vec2(1,0)),f.x),mix(h(i+vec2(0,1)),h(i+vec2(1,1)),f.x),f.y);} float f2(vec2 p){return .5*n(p)+.27*n(p*2.1)+.15*n(p*4.3)+.08*n(p*8.7);}
      void main(){ vec3 q=normalize(d); float y=q.y; vec3 c=mix(hor,mid,smoothstep(-.02,.20,y)); c=mix(c,top,smoothstep(.15,.62,y)); float a=atan(q.x,-q.z); float k=f2(vec2(a*3.2,y*11.+a)); float w=smoothstep(.50,.53,k)*smoothstep(.02,.1,y)*smoothstep(.55,.25,y); c=mix(c,mix(vec3(.80,.66,.66),vec3(.24,.34,.52),smoothstep(.55,.66,k)),w*.65); gl_FragColor=vec4(c,1.); 
      #include <tonemapping_fragment>
      }` })); sky.userData.sky = true; sky.renderOrder = -10; S.add(sky);
  S.fog = new THREE.FogExp2('#5d7ba3', .0062);
  S.environment = pm.fromScene(new RoomEnvironment(), .04).texture; const env = skyEnv(S, pm, 'day'); if (env) S.environment = env; S.environmentIntensity = 1.25;
  const sun = new THREE.DirectionalLight('#ffe2c4', 3.0); sun.castShadow = true; sun.shadow.mapSize.set(4096, 4096); sun.shadow.bias = -.0004; sun.shadow.normalBias = .05; Object.assign(sun.shadow.camera, { left: -20, right: 20, top: 22, bottom: -12, near: 1, far: 120 }); S.add(sun, sun.target);
  const rim = new THREE.DirectionalLight('#8cc4ff', 3.0); S.add(rim, rim.target); const fill = new THREE.PointLight('#ffe6cc', 0, 60, 1.4); S.add(fill);
  // ---- snow, mountains, pines, rocks ----
  const snowM = new THREE.MeshStandardMaterial({ color: '#b9c8de', roughness: .8 });
  { const G = new THREE.PlaneGeometry(260, 260, 520, 520).rotateX(-Math.PI / 2), p = G.attributes.position; for (let i = 0; i < p.count; i++) p.setY(i, groundY(p.getX(i), p.getZ(i) - 60)); G.computeVertexNormals(); const o = new THREE.Mesh(G, snowM); o.position.z = -60; o.receiveShadow = true; S.add(o); }
  { const G = new THREE.PlaneGeometry(900, 260, 420, 130).rotateX(-Math.PI / 2), p = G.attributes.position; for (let i = 0; i < p.count; i++) { const x = p.getX(i), z = p.getZ(i), r = 1 - Math.abs(2 * fbm(x * .013 + 3, z * .017 + 8) - 1), e = Math.min(1, Math.max(0, (118 - z) / 90)); p.setY(i, (r ** 2.4 * 92 + fbm(x * .06, z * .06) * 16) * e * (.55 + .45 * Math.min(1, Math.abs(x) / 160)) - 8); } G.computeVertexNormals(); const n = G.attributes.normal, c = new Float32Array(p.count * 3), a = new THREE.Color('#a9bcd8'), b = new THREE.Color('#2c3b56'), q = new THREE.Color();
    for (let i = 0; i < p.count; i++) { q.copy(b).lerp(a, Math.min(1, Math.max(0, (n.getY(i) - .52 + .3 * fbm(p.getX(i) * .1, p.getZ(i) * .1)) * 5))); q.toArray(c, i * 3); } G.setAttribute('color', new THREE.BufferAttribute(c, 3)); const o = new THREE.Mesh(G, new THREE.MeshStandardMaterial({ vertexColors: true, roughness: .9 })); o.position.set(0, 0, -300); S.add(o); }
  { const r = rn(77), D = new THREE.Object3D(), N = 190, geos = []; for (let k = 0; k < 7; k++) { const C = new THREE.ConeGeometry(1.75 - k * .21, 1.7, 22, 5, true).translate(0, 1.6 + k * .92, 0), p = C.attributes.position; for (let i = 0; i < p.count; i++) { const x = p.getX(i), z = p.getZ(i), a = Math.atan2(z, x), rr = Math.hypot(x, z); const j = 1 + .20 * Math.sin(a * 9 + k * 2) + .10 * Math.sin(a * 17 + k); p.setX(i, x * j); p.setZ(i, z * j); p.setY(i, p.getY(i) - rr * .16 * (1 + Math.sin(a * 9 + k * 2))); } geos.push(C); }
    const pts = []; for (let i = 0; i < N; i++) { const s = r() < .5 ? -1 : 1, z = -14 - r() * 95, x = s * (9 + r() * 55 - z * .10); pts.push([x, z, .9 + r() * 1.3, r() * 6]); }
    const mk = (geo, m) => { const im = new THREE.InstancedMesh(geo, m, N); im.castShadow = im.receiveShadow = true; pts.forEach(([x, z, s, a], i) => { D.position.set(x, groundY(x, z) - .1, z); D.rotation.set(0, a, 0); D.scale.set(s, s * 1.25, s); D.updateMatrix(); im.setMatrixAt(i, D.matrix); }); S.add(im); };
    const pine = new THREE.MeshStandardMaterial({ color: '#1d3b38', roughness: .9, side: THREE.DoubleSide }); pine.onBeforeCompile = s => { s.vertexShader = 'varying float sy; varying vec3 sp;\n' + s.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\n sp=position; float rd=length(position.xz); sy=fract((position.y-.9)/.92)-rd*.1;'); s.fragmentShader = 'varying float sy; varying vec3 sp;\n' + s.fragmentShader.replace('#include <color_fragment>', '#include <color_fragment>\n float sn=smoothstep(.0,.12, sin(atan(sp.z,sp.x)*9.)*.25+sin(sp.y*7.+sp.x*3.)*.25+.12); diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.55,.64,.78),sn*.9);'); };
    geos.forEach(q => { q.computeVertexNormals(); mk(q, pine); }); mk(new THREE.CylinderGeometry(.2, .3, 2, 10).translate(0, .8, 0), new THREE.MeshStandardMaterial({ color: '#3a2a22', roughness: .9 }));
    const rg = new THREE.IcosahedronGeometry(1, 5), p = rg.attributes.position; for (let i = 0; i < p.count; i++) { const x = p.getX(i), y = p.getY(i), z = p.getZ(i), n = .75 + .5 * fbm(x * 1.6 + 5, y * 1.6 + z * 1.3 + 7); p.setXYZ(i, x * n, y * n * .7, z * n); } rg.computeVertexNormals(); const rm = new THREE.MeshStandardMaterial({ color: '#4c5768', roughness: .9 });
    rm.onBeforeCompile = s => { s.vertexShader = 'varying vec3 wn_;\n' + s.vertexShader.replace('#include <beginnormal_vertex>', '#include <beginnormal_vertex>\n wn_=mat3(instanceMatrix)*objectNormal;'); s.fragmentShader = 'varying vec3 wn_;\n' + s.fragmentShader.replace('#include <color_fragment>', '#include <color_fragment>\n diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.55,.64,.78),smoothstep(.35,.55,normalize(wn_).y));'); };
    const im = new THREE.InstancedMesh(rg, rm, 60); im.castShadow = im.receiveShadow = true; for (let i = 0; i < 60; i++) { const x = (r() < .5 ? -1 : 1) * (4.5 + r() * 22), z = 2 - r() * 34, s = .3 + r() ** 2 * 1.7; D.position.set(x, groundY(x, z), z); D.rotation.set(0, r() * 6, 0); D.scale.setScalar(s); D.updateMatrix(); im.setMatrixAt(i, D.matrix); } S.add(im); }
  { const r = rn(5), n = 900, p = new Float32Array(n * 3); for (let i = 0; i < n; i++) { p[i * 3] = (r() - .5) * 50; p[i * 3 + 1] = r() * 26; p[i * 3 + 2] = 8 - r() * 45; } const c = document.createElement('canvas'); c.width = c.height = 64; const q = c.getContext('2d'), gr = q.createRadialGradient(32, 32, 0, 32, 32, 32); gr.addColorStop(0, 'rgba(255,255,255,1)'); gr.addColorStop(.5, 'rgba(255,255,255,.7)'); gr.addColorStop(1, 'rgba(255,255,255,0)'); q.fillStyle = gr; q.fillRect(0, 0, 64, 64);
    const G = new THREE.BufferGeometry(); G.setAttribute('position', new THREE.BufferAttribute(p, 3)); S.add(new THREE.Points(G, new THREE.PointsMaterial({ size: .13, map: new THREE.CanvasTexture(c), transparent: true, depthWrite: false, opacity: .9 }))); }
  // ---- actors ----
  function dress(root, face) { root.traverse(o => { if (!o.isMesh) return; const m = o.material = o.material.clone(), n = m.name, k = n.split('_')[0], tk = kindFor(n); o.castShadow = n !== 'face' && k !== 'glow'; o.receiveShadow = true; o.frustumCulled = false;
    if (tk) { const t = TEX[tk]; m.map = t.map; m.normalMap = t.normalMap; m.roughnessMap = t.roughnessMap; m.normalScale.setScalar(KINDS[tk].normal); m.roughness = 1; m.metalness = 0; }
    if (k === 'skin') m.roughness = .6; if (k === 'hair') m.roughness = .5; if (k === 'metal') { m.metalness = 1; m.roughness = .32; } if (k === 'feather') { m.roughness = .55; m.side = THREE.DoubleSide; } if (k === 'glow') { m.emissive = m.color.clone(); m.color.set('#000'); m.emissiveIntensity = 2; }
    if (n === 'face' && face) { m.map = face.texture; m.transparent = true; m.alphaTest = .4; m.color.set('#fff'); m.polygonOffset = true; m.polygonOffsetFactor = -2; } wear(m, n); }); return root; }
  function beast(root, eye, slit, glow) { const list = []; root.traverse(o => { if (o.isMesh && !/^(fur|eye|tooth|horn|beast)/.test(o.material.name)) list.push([o, o.material]); });
    const B = dressBeast(root, { eye, emberCol: '#38b8ff', ember: 1.5 }); for (const [o, m] of list) o.material = m; root.traverse(o => { if (!o.isMesh) return; o.frustumCulled = false; o.castShadow = o.receiveShadow = true; const m = o.material, n = m.name; if (n.startsWith('fur')) { m.roughness = n === 'fur_raven' ? .6 : .72; m.clearcoat = 0; m.sheen = 0; m.sheenColor?.set('#5a7cb0'); m.side = THREE.DoubleSide; m.onBeforeCompile = () => {}; } if (n === 'beast_ice') { m.roughness = .42; m.clearcoat = .35; m.clearcoatRoughness = .35; m.envMapIntensity = 1.5; } if (n.startsWith('beast_') && n !== 'beast_ice' && n !== 'beast_nose') m.clearcoat = 0; });
    const c = document.createElement('canvas'); c.width = c.height = 512; const q = c.getContext('2d'), gr = q.createRadialGradient(256, 256, 20, 256, 256, 215); (glow ? [[0, '#e8fbff'], [.3, '#6fdcff'], [.62, '#1f8fe0'], [1, '#062a60']] : [[0, eye], [.5, eye], [.62, '#5a2c08'], [.68, '#120a06'], [1, '#120a06']]).forEach(([a, b]) => gr.addColorStop(a, b)); q.fillStyle = gr; q.fillRect(0, 0, 512, 512); q.fillStyle = '#050608'; q.beginPath(); q.arc(256, 256, glow ? 34 : 52, 0, 7); q.fill(); if (!glow) { q.fillStyle = '#fff'; q.beginPath(); q.arc(226, 216, 17, 0, 7); q.fill(); } const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.flipY = false;
    for (const m of B.eyes) { m.map = m.emissiveMap = t; m.emissiveIntensity = glow ? 1.5 : .35; } dressKeep(list); return B; }
  const dressKeep = list => { for (const [o] of list) { const w = new THREE.Group(); const par = o.parent; w.add(o.clone()); const d = dress(w).children[0]; o.material = d.material; o.parent = par; } };
  const warrior = new THREE.Group(), face = new Face({}); face.set('resolve'); const wr = dress(await load('sw_warrior'), face); warrior.add(wr); S.add(warrior); const bones = {}; wr.traverse(o => { if (o.isBone) { bones[o.name] = o; o.userData.q = o.quaternion.clone(); } });
  { const q = face.g; q.fillStyle = 'rgba(150,24,30,.92)'; for (const s of [-1, 1]) for (const k of [0, 1]) { q.beginPath(); q.moveTo(256 + s * 78, 282 + k * 26); q.lineTo(256 + s * 158, 270 + k * 26); q.lineTo(256 + s * 158, 283 + k * 26); q.lineTo(256 + s * 78, 291 + k * 26); q.fill(); } face.texture.needsUpdate = true; }
  const bladeO = dress(await load('sw_blade')); const pose = o => { for (const [n, b] of Object.entries(bones)) b.quaternion.copy(b.userData.q).multiply(new THREE.Quaternion().setFromEuler(new THREE.Euler(...(o[n] || [0, 0, 0]), 'YXZ'))); };
  warrior.add(bladeO); bladeO.scale.setScalar(.82); bladeO.rotation.set(Math.PI + .05, 0, .07); bladeO.position.set(-2.18, 3.62, 1.42);
  const wolfO = await load('sw_wolf'), ravenO = await load('sw_raven'), bearO = await load('sw_bear'); const Bw = beast(wolfO, '#ffb030'), Br = beast(ravenO, '#ffb838'), Bk = beast(bearO, '#7fdcff', true, true); const wolf = new THREE.Group(), raven = new THREE.Group(), bear = new THREE.Group(); wolf.add(wolfO); raven.add(ravenO); bear.add(bearO); S.add(wolf, raven, bear);
  const nm = root => { const n = {}; root.traverse(o => { n[o.name] = o; }); return n; }, nw = nm(wolfO), nr = nm(ravenO), nk = nm(bearO);
  const put = (o, x, z, ry, s = 1, y) => { o.visible = true; o.position.set(x, y ?? groundY(x, z), z); o.rotation.set(0, ry, 0); o.scale.setScalar(s); };
  const stand = { LeftArm: [-.12, 0, .16], RightArm: [-1.36, -.45, 0], LeftLeg: [.10, 0, .05], RightLeg: [-.14, 0, -.05], Head: [0, .10, 0] };
  const light = (x, y, z, tx = 0, ty = 3, f = 40) => { sun.position.set(x, y, z); sun.target.position.set(tx, ty, 0); rim.position.set(-x * .8, y * .7, -z); rim.target.position.set(tx, ty, 0); fill.position.set(tx + 2, ty + 1, 12); fill.intensity = f * .55; };
  const calm = { ...stand, RightArm: [.12, 0, -.16] };
  const wolfPose = () => { nw.WHead.rotation.set(-.02, .15, 0); nw.DragonJaw.rotation.x = .10; nw.WTail.rotation.set(-.35, .15, 0); nw.WLegFL.rotation.x = -.16; nw.WLegFR.rotation.x = .14; nw.WLegBL.rotation.x = .14; nw.WLegBR.rotation.x = -.16; };
  const flap = (a, tw = 0) => { nr.RWingL.rotation.set(tw, 0, a); nr.RWingR.rotation.set(tw, 0, -a); nr.DragonJaw.rotation.x = .28; nr.RHead.rotation.set(.5, 0, 0); };
  const kingPose = () => { nk.KArmL.rotation.set(-.55, 0, .30); nk.KArmR.rotation.set(-.15, 0, -.22); nk.KHead.rotation.set(.12, -.05, 0); nk.DragonJaw.rotation.x = .42; nk.KLegL.rotation.x = -.10; nk.KLegR.rotation.x = .10; };
  const VIEWS = [
    () => { put(warrior, 0, 0, .42); pose(stand); light(-9, 14, 13); return [[0, 3.2, 15.5], [0, 2.95, 0], 28]; },
    () => { put(warrior, 0, 0, .25); pose(calm); bladeO.visible = false; light(-9, 14, 13); return [[0, 4.7, 8.2], [0, 4.15, 0], 28]; },
    () => { put(wolf, -.9, 0, .80); wolfPose(); light(-9, 14, 13, 0, 2.5); return [[0, 3.2, 16], [.2, 2.65, 0], 30]; },
    () => { put(wolf, -1.2, -1.6, .42); wolfPose(); light(-9, 14, 13, 0, 3); return [[0, 4.6, 8.6], [0, 4.0, 0], 27]; },
    () => { put(raven, 0, 0, .35, 1.55, 3.2); raven.rotation.x = -.55; flap(.12); light(-9, 14, 13, 0, 4); return [[0, 5.1, 15], [0, 5.0, 0], 28]; },
    () => { put(raven, -1.0, 0, .70, 2.2, 1.6); flap(.5); nr.RHead.rotation.set(.12, -.1, 0); light(-9, 14, 13, 0, 4); return [[0, 5.0, 8.4], [0.1, 4.35, 0], 27]; },
    () => { put(bear, 0, 0, .30); kingPose(); light(-11, 18, 15, 0, 6, 90); return [[0, 4.2, 31], [0, 6.0, 0], 28]; },
    () => { put(bear, 0, 0, .28); kingPose(); light(-11, 18, 15, 0, 8, 90); return [[0, 8.3, 15], [0, 9.15, 0], 27]; },
    () => { put(bear, 1.4, -9, -.05, 1.25); kingPose(); put(warrior, -1.5, 2.6, .28, .92); pose(stand); put(wolf, 2.6, 1.8, -.35, .92); wolfPose(); put(raven, -3.3, 1.6, .45, 1.15, 8.0); raven.rotation.x = -.55; flap(.15); light(-11, 17, 15, 0, 5, 60); return [[0, 3.0, 23], [0, 6.0, 0], 38]; },
  ];
  return { duration: 40, frame(t) { for (const o of [warrior, wolf, raven, bear]) o.visible = false; bladeO.visible = true; const [p, l, f] = VIEWS[Math.round(t)](); cam.position.set(...p); cam.fov = f; cam.aspect = W / H; cam.lookAt(...l); cam.updateProjectionMatrix();
    const comp = new EffectComposer(R, new THREE.WebGLRenderTarget(W, H, { type: THREE.HalfFloatType, samples: 4 })); comp.addPass(new RenderPass(S, cam)); const ao = new GTAOPass(S, cam, W, H); ao.updateGtaoMaterial({ radius: .6, samples: 12 }); ao.blendIntensity = .8; comp.addPass(ao); const r0 = ao.render.bind(ao); ao.render = (...a) => { const h = []; S.traverse(o => { if (o.visible && (o.isPoints || o === sky)) { o.visible = false; h.push(o); } }); r0(...a); h.forEach(o => { o.visible = true; }); };
    comp.addPass(new UnrealBloomPass(new THREE.Vector2(W, H), .30, .5, 1.15)); comp.addPass(new OutputPass()); comp.render(); g.drawImage(gl, 0, 0); comp.dispose(); return out.toDataURL('image/jpeg', .94).split(',')[1]; } };
}
