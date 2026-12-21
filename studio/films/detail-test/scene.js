// Still test of the detail kits: t < 10 the sculpted dragon, t >= 10 the detailed door and room (blender/build_interior.py).
// Same picture chain as the films: ACES, ambient occlusion, bloom, vignette, sharpening.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { GTAOPass } from 'three/addons/postprocessing/GTAOPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';
import { ShaderPass } from 'three/addons/postprocessing/ShaderPass.js';
import { loadTextureSets, kindFor, KINDS } from './textures.js';
import { Face } from './faces.js';
import { dressBeast } from './beast.js';
import { hiddenCrown } from './crown.js';

export async function createTest(gl, out, W, H) {
  const R = new THREE.WebGLRenderer({ canvas: gl, preserveDrawingBuffer: true }); R.setSize(W, H, false);
  R.toneMapping = THREE.ACESFilmicToneMapping; R.shadowMap.enabled = true; R.shadowMap.type = THREE.PCFSoftShadowMap;
  out.width = W; out.height = H; const g = out.getContext('2d');
  const TEX = await loadTextureSets(Object.keys(KINDS), 8), loader = new GLTFLoader();
  const load = f => new Promise((res, rej) => loader.load(`./${f}.json`, x => res(x.scene), undefined, rej));
  const env = new THREE.PMREMGenerator(R).fromScene(new RoomEnvironment(), 0.04).texture;
  const cam = new THREE.PerspectiveCamera(40, W / H, 0.1, 400);
  const tm = (k, color, o = {}) => { const t = TEX[k]; const m = new THREE.MeshStandardMaterial({ color, map: t.map, normalMap: t.normalMap, roughnessMap: t.roughnessMap, ...o }); m.normalScale.setScalar(KINDS[k].normal); return m; };
  function dress(root, face) {
    root.traverse(o => { if (!o.isMesh) return; const m = o.material = o.material.clone(), n = m.name, k = n.split('_')[0], tk = kindFor(n);
      o.castShadow = n !== 'face' && k !== 'glow'; o.receiveShadow = true; o.frustumCulled = false;
      if (tk) { const t = TEX[tk]; m.map = t.map; m.normalMap = t.normalMap; m.roughnessMap = t.roughnessMap; m.normalScale.setScalar(KINDS[tk].normal); m.roughness = 1; m.metalness = 0; if (KINDS[tk].colored) m.color.set('#fff'); }
      if (k === 'skin') m.roughness = 0.6; if (k === 'hair') m.roughness = 0.4;
      if (k === 'metal') { m.metalness = 1; }
      if (k === 'glow') { m.emissive = m.color.clone(); m.emissiveIntensity = 2.4; }
      if (n === 'face' && face) { m.map = face.texture; m.transparent = true; m.alphaTest = 0.4; m.color.set('#fff'); m.polygonOffset = true; m.polygonOffsetFactor = -2; } });
    return root;
  }
  async function kid(scene, pos, rotY, s, exp, pose = {}) {
    const face = new Face({}); face.set(exp); const k = dress(await load('wiz'), face); k.position.set(...pos); k.rotation.y = rotY; k.scale.setScalar(s); scene.add(k);
    k.traverse(o => { if (o.isBone && pose[o.name]) o.quaternion.multiply(new THREE.Quaternion().setFromEuler(new THREE.Euler(...pose[o.name]))); }); return k;
  }
  const spot = (S, col, i, p, to, ang = 0.6) => { const l = new THREE.SpotLight(col, i, 0, ang, 0.6, 1.6); l.position.set(...p); l.target.position.set(...to); l.castShadow = true; l.shadow.mapSize.set(2048, 2048); l.shadow.bias = -0.0006; l.shadow.normalBias = 0.03; S.add(l, l.target); return l; };
  const point = (S, col, i, p, d = 30) => { const l = new THREE.PointLight(col, i, d, 1.7); l.position.set(...p); S.add(l); return l; };

  // ---- the dragon in its cave ----
  async function dragonScene() {
    const S = new THREE.Scene(); S.environment = env; S.environmentIntensity = 0.28; S.background = new THREE.Color('#120a10'); S.fog = new THREE.Fog('#1c0f16', 14, 60);
    const rock = tm('rock', '#5a4a52'), geo = new THREE.IcosahedronGeometry(1, 5), pa = geo.attributes.position, v = new THREE.Vector3();
    for (let i = 0; i < pa.count; i++) { v.fromBufferAttribute(pa, i); const n = 1 + 0.16 * Math.sin(v.x * 5 + v.y * 3) + 0.1 * Math.sin(v.z * 9 + v.x * 4) + 0.06 * Math.sin(v.y * 17); v.multiplyScalar(n); pa.setXYZ(i, v.x, v.y, v.z); }
    geo.computeVertexNormals(); { const uv = geo.attributes.uv; for (let i = 0; i < uv.count; i++) uv.setXY(i, uv.getX(i) * 40, uv.getY(i) * 20); }
    let sd = 4; const rn = () => ((sd = (sd * 16807) % 2147483647) / 2147483647);
    const put = (x, y, z, sx, sy, sz) => { const m = new THREE.Mesh(geo, rock); m.position.set(x, y, z); m.scale.set(sx, sy, sz); m.rotation.set(rn() * 6, rn() * 6, rn() * 6); m.castShadow = m.receiveShadow = true; S.add(m); };
    for (let i = 0; i < 46; i++) { const a = i * 2.4, r = 15 + rn() * 9; if (Math.cos(a) * r > 9) continue; put(Math.sin(a) * r, rn() * 22 - 2, Math.cos(a) * r - 4, 4 + rn() * 3, 4 + rn() * 4, 4); }
    for (let i = 0; i < 40; i++) put((rn() - 0.5) * 16, -0.1, rn() * 12 - 4, 0.3 + rn() * 0.5, 0.2 + rn() * 0.4, 0.3 + rn() * 0.5);
    const fl = new THREE.Mesh(new THREE.PlaneGeometry(80, 80), tm('dirt', '#fff')); { const uv = fl.geometry.attributes.uv; for (let i = 0; i < uv.count; i++) uv.setXY(i, uv.getX(i) * 80, uv.getY(i) * 80); } fl.rotation.x = -Math.PI / 2; fl.receiveShadow = true; S.add(fl);
    const D = await load('dragonhead'); const b = dressBeast(D, { ember: 2.6 }); S.add(D);
    D.scale.setScalar(2.5); D.position.set(-1.5, 5.6, -1.6); D.rotation.set(0.14, 0.82, 0.05); b.jaw.rotation.x = 0.34;
    const th = point(S, '#ff5a18', 9, [0, 0, 0], 12); D.add(th); th.position.set(0, -0.2, 0.55);
    await kid(S, [2.0, 0, 4.4], Math.PI + 0.55, 0.52, 'shocked', { LeftArm: [-0.4, 0, 0.7], RightArm: [-0.4, 0, -0.7] });
    spot(S, '#ffd9b0', 330, [7, 13, 11], [0, 5, 0]); spot(S, '#7a8cff', 260, [-10, 13, -8], [0, 5.5, -1]); point(S, '#ff7a30', 30, [-4.5, 1.5, 5], 20);
    // embers in the air + breath
    const c = document.createElement('canvas'); c.width = c.height = 64; const q = c.getContext('2d'), gr = q.createRadialGradient(32, 32, 0, 32, 32, 32); gr.addColorStop(0, 'rgba(255,255,255,1)'); gr.addColorStop(1, 'rgba(255,255,255,0)'); q.fillStyle = gr; q.fillRect(0, 0, 64, 64); const dot = new THREE.CanvasTexture(c);
    for (let i = 0; i < 60; i++) { const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: dot, color: new THREE.Color('#ff8a30').multiplyScalar(3), blending: THREE.AdditiveBlending, depthWrite: false })); s.position.set((rn() - 0.5) * 10, rn() * 11, rn() * 6 - 1); s.scale.setScalar(0.04 + rn() * 0.07); S.add(s); }
    return { S, cams: [{ p: [4.6, 4.0, 14.0], l: [0.2, 5.0, 0], f: 41 }, { p: [6.4, 6.6, 7.0], l: [0.4, 6.1, 0], f: 40 }, { p: [9, 5.4, 4.5], l: [0, 5.4, 0], f: 44 }] };
  }

  // ---- the room ----
  async function roomScene() {
    const S = new THREE.Scene(); S.environment = env; S.environmentIntensity = 0.4; S.background = new THREE.Color('#0c0a12');
    S.add(dress(await load('interior')));
    const crown = hiddenCrown(0.36); crown.position.set(-4.72, 2.92, -4.22); S.add(crown);                       // on the third shelf
    await kid(S, [0.75, 0, -1.7], Math.PI + 0.25, 0.72, 'worried', {});
    spot(S, '#ffcf96', 420, [5.5, 11, 9], [0, 3.5, -3], 0.75); spot(S, '#8fa8ff', 420, [-9, 9, 3], [2, 1, -3], 0.5);
    point(S, '#ffa850', 34, [-3.35, 6.6, -3.6], 14); point(S, '#ffa850', 34, [3.35, 6.6, -3.6], 14); point(S, '#ffb060', 14, [4.35, 4.4, -2.7], 9); point(S, '#8dff9a', 3, [0, 0.35, -3.6], 5);
    return { S, cams: [{ p: [1.0, 5.4, 9.5], l: [0.1, 4.7, -4], f: 58 }, { p: [2.6, 5.0, 5.2], l: [-2.3, 4.0, -5], f: 58 }, { p: [-3.4, 3.7, -1.6], l: [-4.75, 3.15, -4.4], f: 34 }] };
  }

  // ---- hairstyles (blender/hair.py): t = 20 + i shows person i; the first three are the current hair ----
  const PEOPLE = [['kid', null, '#6a3a1c'], ['maya', null, '#1c1418', null, -1.0], ['icegirl', null, '#b8301c'], ['kid', 'messy', '#8a4a22'], ['maya', 'ponytail', '#3a2a34', null, -1.0], ['icegirl', 'braids', '#d0401e'],
    ['wiz', 'curtain', '#d8a24a'], ['kid', 'spiky', '#30405e'], ['maya', 'wavy', '#a8602c'], ['wiz', 'curly', '#4a2a1a', '#8a5638'], ['pip', 'puffs', '#38221c', '#a06a44'], ['maya', 'ponytail', '#c89048', null, 2.4],
    ['kid', 'anime_hero', '#f0b030'], ['wiz', 'anime_wolf', '#e8eef8'], ['kid', 'anime_villain', '#5a2a9a'], ['maya', 'anime_twintails', '#ff7ab8'], ['icegirl', 'anime_hime', '#3a3a68'], ['maya', 'anime_bob', '#38b8c8'],
    ['kid', 'anime_shadow', '#3a3858', null, -0.75, '#d02840'], ['wiz', 'anime_storm', '#58b0f0', null, -0.7, '#f4fbff'], ['maya', 'anime_topknot', '#c83a24', null, null, '#ffb040']];
  async function hairScene(i) {
    const [model, style, col, skin, turn, col2] = PEOPLE[i], S = new THREE.Scene(); S.environment = env; S.environmentIntensity = 0.35; S.background = new THREE.Color(style ? '#33506a' : '#4a4650');
    const face = new Face({ lashes: ['maya', 'icegirl', 'pip'].includes(model) }); face.set(i % 2 ? 'happy' : 'curious');
    const k = dress(await load(model), face); S.add(k); k.rotation.y = turn ?? (style ? -0.45 : -0.45); let head = null;
    k.traverse(o => { if (o.isBone && o.name === 'Head') head = o; if (o.isMesh && skin && o.material.name === 'skin') o.material.color.set(skin);
      if (o.isMesh && style && (o.material.name.startsWith('hair') || /band|ribbon|tie_|trimwhite/.test(o.material.name) && model !== 'wiz')) o.visible = false; });
    if (style) { const h = dress(await load('hair_' + style)); head.add(h); h.position.set(0, 0.62, 0); h.traverse(o => { if (o.isMesh && /^(hair|streak)/.test(o.material.name)) { o.material.color.set(o.material.name.startsWith('streak') ? col2 : col); o.material.vertexColors = true; o.material.roughness = 0.42; } }); }
    spot(S, '#ffe6c8', 48, [-4.5, 8.5, 7], [0, 4.4, 0], 0.5); spot(S, '#9cc0ff', 70, [5, 7.5, -5], [0, 4.6, 0], 0.5); point(S, '#ffd0a0', 3, [3.5, 4, 5], 14);
    return { S, cams: [style?.startsWith('anime') ? { p: [0, 4.9, 8.6], l: [0, 4.45, 0], f: 29 } : { p: [0, 4.85, 8.2], l: [0, 4.35, 0], f: 26 }] };
  }

  // ---- outfits (blender/clothes.py): t = 60 + i ----
  const OUTFITS = ['hoodie', 'raincoat', 'varsity', 'sweater', 'toggle_coat', 'toy_soldier',
    'ranger', 'elf', 'knight', 'dwarf', 'dark_lord', 'sorceress'];                      // t = 66-71: blender/fantasy.py
  async function outfitScene(i) {
    const S = new THREE.Scene(); S.environment = env; S.environmentIntensity = 0.42; S.background = new THREE.Color('#33506a');
    const face = new Face({ lashes: ['sweater', 'elf', 'sorceress'].includes(OUTFITS[i]) }); face.set(['happy', 'neutral', 'cocky', 'cheer', 'curious', 'determined', 'determined', 'happy', 'cheer', 'determined', 'cocky', 'happy'][i]);
    const k = dress(await load('outfit_' + OUTFITS[i]), face); S.add(k); k.rotation.y = -0.5;
    k.traverse(o => { if (o.isMesh && o.material.name.startsWith('vinyl')) { o.material.roughness = 0.2; o.material.envMapIntensity = 1.6; }
      const p = { LeftArm: [-0.15, 0, 0.12], RightArm: [0.12, 0, -0.12], LeftLeg: [0.10, 0, 0], RightLeg: [-0.10, 0, 0] }[o.name]; if (o.isBone && p) o.quaternion.multiply(new THREE.Quaternion().setFromEuler(new THREE.Euler(...p))); });
    const fl = new THREE.Mesh(new THREE.CircleGeometry(30, 48), std2('#2c465e')); fl.rotation.x = -Math.PI / 2; fl.receiveShadow = true; S.add(fl);
    spot(S, '#ffe6c8', 78, [-5, 9, 8], [0, 3, 0], 0.55); spot(S, '#9cc0ff', 70, [5.5, 8, -5], [0, 3.2, 0], 0.6); point(S, '#ffd0a0', 5, [4, 3, 6], 16);
    return { S, cams: [i < 6 ? { p: [0, 3.7, 13.2], l: [0, 2.95, 0], f: 29 } : { p: [0, 3.7, 14.2], l: [0, 3.15, 0], f: 29 }] };
  }
  const std2 = c => new THREE.MeshStandardMaterial({ color: c, roughness: 0.85 });

  const cache = {};
  const app = { duration: 20, async prepare() { for (let i = 0; i < OUTFITS.length; i++) try { cache['o' + i] = await outfitScene(i); } catch (e) { console.log('outfit ' + i + ': ' + e); }
    for (let i = +(new URLSearchParams(location.search).get('from') || 0); i < PEOPLE.length; i++) try { cache['h' + i] = await hairScene(i); } catch (e) { console.log('hair ' + i + ': ' + e); } if (!cache.h3) console.log('no hair models'); try { cache.d ||= await dragonScene(); } catch (e) { console.log('dragon: ' + e); } try { cache.r ||= await roomScene(); } catch (e) { console.log('room: ' + e); } }, frame(t) {
    const sc = t >= 60 ? cache['o' + Math.floor(t - 60)] : t >= 20 ? cache['h' + Math.floor(t - 20)] : t < 10 ? cache.d : cache.r, c = (t < 20 && sc.cams[Math.floor(t % 10)]) || sc.cams[0];
    cam.position.set(...c.p); cam.fov = c.f; cam.lookAt(...c.l); cam.updateProjectionMatrix();
    const comp = new EffectComposer(R, new THREE.WebGLRenderTarget(W, H, { type: THREE.HalfFloatType, samples: 4 }));
    comp.addPass(new RenderPass(sc.S, cam)); const ao = new GTAOPass(sc.S, cam, W, H); ao.updateGtaoMaterial({ radius: 0.7, samples: 16 }); ao.blendIntensity = 0.7; comp.addPass(ao);
    comp.addPass(new UnrealBloomPass(new THREE.Vector2(W, H), 0.4, 0.5, 0.9)); comp.addPass(new OutputPass());
    comp.addPass(new ShaderPass({ uniforms: { tDiffuse: { value: null }, tx: { value: new THREE.Vector2(1 / W, 1 / H) } }, vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.); }',
      fragmentShader: `uniform sampler2D tDiffuse; uniform vec2 tx; varying vec2 vUv; void main(){ vec3 c = texture2D(tDiffuse, vUv).rgb; vec3 b = (texture2D(tDiffuse, vUv+vec2(tx.x,0.)).rgb+texture2D(tDiffuse, vUv-vec2(tx.x,0.)).rgb+texture2D(tDiffuse, vUv+vec2(0.,tx.y)).rgb+texture2D(tDiffuse, vUv-vec2(0.,tx.y)).rgb)*.25;
        c = clamp(c + (c-b)*.35, 0., 1.); c *= mix(.6, 1., smoothstep(.95, .3, length((vUv-.5)*vec2(.76, 1.35)))); gl_FragColor = vec4(c, 1.); }` }));
    comp.render(); g.drawImage(gl, 0, 0); comp.dispose(); return out.toDataURL('image/jpeg', 0.94).split(',')[1]; } };
  await app.prepare(); return app;
}
