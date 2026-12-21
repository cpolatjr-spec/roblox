// Still test of the samurai kit: t = i (0-5) katana per tier, t = 10 + i outfit, t = 20 + i outfit close-up, t = 30 + i katana close-up.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { GTAOPass } from 'three/addons/postprocessing/GTAOPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';
import { loadTextureSets, kindFor, KINDS } from './textures.js';
import { Face } from './faces.js';
import { dressSpecial } from './special.js';

const TIERS = [['common', '#8d97a5', '#2b2f36'], ['rare', '#2f9dff', '#0a2340'], ['epic', '#a94dff', '#1f0b3a'], ['legendary', '#ffb52e', '#3a2206'], ['mythic', '#ff2a34', '#2e0609'], ['secret', '#b7a4ff', '#0b0a26']];
const OUTFITS = [['wanderer', 'neutral'], ['tide', 'happy'], ['storm', 'cocky'], ['ronin', 'curious'], ['shogun', 'baronMad'], ['hana', 'cheer']];

export async function createTest(gl, out, W, H) {
  const R = new THREE.WebGLRenderer({ canvas: gl, preserveDrawingBuffer: true }); R.setSize(W, H, false);
  R.toneMapping = THREE.ACESFilmicToneMapping; R.shadowMap.enabled = true; R.shadowMap.type = THREE.PCFSoftShadowMap;
  out.width = W; out.height = H; const g = out.getContext('2d');
  const TEX = await loadTextureSets(Object.keys(KINDS), 8), loader = new GLTFLoader();
  const load = f => new Promise((res, rej) => loader.load(`./${f}.json`, x => res(x.scene), undefined, rej));
  const env = new THREE.PMREMGenerator(R).fromScene(new RoomEnvironment(), 0.04).texture;
  const cam = new THREE.PerspectiveCamera(30, W / H, 0.1, 400);
  function dress(root, face) {
    root.traverse(o => { if (!o.isMesh) return; const m = o.material = o.material.clone(), n = m.name, k = n.split('_')[0], tk = kindFor(n);
      o.castShadow = n !== 'face' && k !== 'glow'; o.receiveShadow = true; o.frustumCulled = false;
      if (tk) { const t = TEX[tk]; m.map = t.map; m.normalMap = t.normalMap; m.roughnessMap = t.roughnessMap; m.normalScale.setScalar(KINDS[tk].normal); m.roughness = 1; m.metalness = 0; }
      if (k === 'skin') m.roughness = 0.6; if (k === 'hair' || k === 'streak') m.roughness = 0.42;
      if (k === 'metal') m.metalness = 1;
      if (k === 'glow') { m.emissive = m.color.clone(); m.color.set('#000'); m.roughness = 1; m.emissiveIntensity = 1.5; }
      if (n === 'face' && face) { m.map = face.texture; m.transparent = true; m.alphaTest = 0.4; m.color.set('#fff'); m.polygonOffset = true; m.polygonOffsetFactor = -2; } });
    return root;
  }
  const spot = (S, col, i, p, to, ang = 0.6) => { const l = new THREE.SpotLight(col, i, 0, ang, 0.6, 1.6); l.position.set(...p); l.target.position.set(...to); l.castShadow = true; l.shadow.mapSize.set(2048, 2048); l.shadow.bias = -0.0006; l.shadow.normalBias = 0.03; S.add(l, l.target); return l; };
  const point = (S, col, i, p, d = 30) => { const l = new THREE.PointLight(col, i, d, 1.7); l.position.set(...p); S.add(l); return l; };
  const dot = (() => { const c = document.createElement('canvas'); c.width = c.height = 128; const q = c.getContext('2d'), gr = q.createRadialGradient(64, 64, 0, 64, 64, 64); gr.addColorStop(0, 'rgba(255,255,255,1)'); gr.addColorStop(0.4, 'rgba(255,255,255,.35)'); gr.addColorStop(1, 'rgba(255,255,255,0)'); q.fillStyle = gr; q.fillRect(0, 0, 128, 128); return new THREE.CanvasTexture(c); })();
  const glowDot = (S, col, k, s, p, o = 1) => { const e = new THREE.Sprite(new THREE.SpriteMaterial({ map: dot, color: new THREE.Color(col).multiplyScalar(k), blending: THREE.AdditiveBlending, depthWrite: false, opacity: o })); e.position.set(...p); e.scale.setScalar(s); S.add(e); };

  async function katanaScene([tier, col, bg]) {
    const S = new THREE.Scene(); S.environment = env; S.environmentIntensity = 0.55; S.background = new THREE.Color(bg);
    let sd = 9; const rn = () => ((sd = (sd * 16807) % 2147483647) / 2147483647);
    glowDot(S, col, 0.5, 11, [0, 0.3, -3], 0.55);
    const G = new THREE.Group(); S.add(G); G.rotation.z = -0.20;
    const K = dress(await load('katana_' + tier)), Y = dress(await load('saya_' + tier)); const ticks = [dressSpecial(K), dressSpecial(Y)];
    K.position.set(0.35, -2.0, 0.3); G.add(K); K.rotation.y = 0.22;
    Y.position.set(-1.05, 2.5, -0.5); Y.rotation.set(0, 0.25, -0.10); Y.scale.setScalar(0.98); G.add(Y);
    if (tier !== 'common') for (let i = 0; i < 46; i++) glowDot(S, tier === 'secret' ? ['#ff8ad8', '#8ad8ff', '#fff2b0', '#b9ffd8'][i % 4] : col, 2.4, 0.04 + rn() * 0.09, [(rn() - 0.5) * 4.4, (rn() - 0.5) * 7.6, rn() * 2 - 1.2]);
    if (tier === 'secret') [['#ff3aa8', -1.4, 2.4], ['#3a8aff', 1.6, 1.2], ['#8a3aff', 0.2, -0.4], ['#2ae0c0', 1.2, -2.6], ['#ffb040', -1.2, -2.4]].forEach(([c, x, y]) => glowDot(S, c, 0.42, 5.5, [x, y, -2.4], 0.6));
    spot(S, '#fff0dc', 26, [-4, 5, 8], [0, 0, 0]); spot(S, col, 60, [5, 3, -5], [0, 0, 0]); point(S, '#ffffff', 5, [3, -1, 6]); point(S, col, 5, [-3, -3, 3]);
    return { S, ticks, cam: { p: [-0.1, -0.15, 14.6], l: [-0.1, -0.15, 0], f: 30 }, close: { p: [0.8, -0.75, 6.6], l: [-0.12, -0.75, 0], f: 28 } };
  }
  async function outfitScene([name, exp]) {
    const S = new THREE.Scene(); S.environment = env; S.environmentIntensity = 0.5; S.background = new THREE.Color('#4a2f3c');
    const face = new Face({ lashes: ['hana', 'tide'].includes(name) }); face.set(exp);
    const k = dress(await load('outfit_' + name), face), ticks = [dressSpecial(k)]; S.add(k); k.rotation.y = -0.5;
    k.traverse(o => { const p = { LeftArm: [-0.15, 0, 0.12], RightArm: [0.12, 0, -0.12], LeftLeg: [0.10, 0, 0], RightLeg: [-0.10, 0, 0] }[o.name]; if (o.isBone && p) o.quaternion.multiply(new THREE.Quaternion().setFromEuler(new THREE.Euler(...p))); });
    if (name === 'shogun') k.traverse(o => { if (/^(Hair|Streak)/.test(o.name)) o.visible = false; });      // the hair shows once the helmet is off
    const fl = new THREE.Mesh(new THREE.CircleGeometry(30, 48), new THREE.MeshStandardMaterial({ color: '#4a2f3c', roughness: 0.85 })); fl.rotation.x = -Math.PI / 2; fl.receiveShadow = true; S.add(fl);
    spot(S, '#ffe6c8', 62, [-5, 9, 8], [0, 3, 0], 0.55); spot(S, '#ffb0c8', 46, [5.5, 8, -5], [0, 3.2, 0], 0.6); point(S, '#ffd0a0', 7, [4, 3, 6], 16);
    return { S, ticks, cam: { p: [0, 3.9, 16], l: [0, 3.3, 0], f: 29 }, close: { p: [0, 4.6, 9.5], l: [0, 4.1, 0], f: 29 } };
  }
  const only = (new URLSearchParams(location.search).get('only') || window.__only || 'ko'), cache = {}, skip = x => { console.error(String(x)); };
  if (only.includes('k')) for (let i = 0; i < 6; i++) try { cache['k' + i] = await katanaScene(TIERS[i]); } catch (e) { skip(e); }
  if (only.includes('o')) for (let i = 0; i < 6; i++) try { cache['o' + i] = await outfitScene(OUTFITS[i]); } catch (e) { skip(e); }
  return { duration: 40, frame(t) {
    const d = Math.floor(t / 10), sc = cache[(d === 1 || d === 2 ? 'o' : 'k') + Math.floor(t % 10)], c = d >= 2 ? sc.close : sc.cam;
    sc.ticks.forEach(f => f(1.3)); cam.position.set(...c.p); cam.fov = c.f; cam.lookAt(...c.l); cam.updateProjectionMatrix();
    const comp = new EffectComposer(R, new THREE.WebGLRenderTarget(W, H, { type: THREE.HalfFloatType, samples: 4 }));
    comp.addPass(new RenderPass(sc.S, cam)); if (d === 1 || d === 2) { const ao = new GTAOPass(sc.S, cam, W, H); ao.updateGtaoMaterial({ radius: 0.5, samples: 12 }); ao.blendIntensity = 0.7; comp.addPass(ao); }
    comp.addPass(new UnrealBloomPass(new THREE.Vector2(W, H), 0.28, 0.45, 1.0)); comp.addPass(new OutputPass());
    comp.render(); g.drawImage(gl, 0, 0); comp.dispose(); return out.toDataURL('image/jpeg', 0.94).split(',')[1]; } };
}
