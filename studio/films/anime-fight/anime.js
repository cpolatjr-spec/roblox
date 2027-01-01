// ANIME PASS: two-tone light, ink outlines, brush-stroke power, impact frames, drawings held "on twos". Sits on top of the locked look.
import * as THREE from 'three';
import { ShaderPass } from 'three/addons/postprocessing/ShaderPass.js';
// 1. two-tone light on every lit surface: textures stay, the soft grey between light and shadow goes
// switched on and off per shot through MODE[0] (engine.js sets it from shot.anime), so normal and anime scenes live in one film.
// Characters carry the KEEP define: their own locked look never changes.
export const MODE = new Float32Array(1);   // a typed array is shared by reference between all materials
for (const k of ['standard', 'physical']) THREE.ShaderLib[k].uniforms.uAnime = { value: MODE };
THREE.ShaderChunk.lights_physical_pars_fragment = 'uniform float uAnime[1];\n' + THREE.ShaderChunk.lights_physical_pars_fragment;
THREE.ShaderChunk.opaque_fragment = `
#if defined(STANDARD) && !defined(KEEP)
if (uAnime[0] > .5) { vec3 al = max(material.diffuseColor, vec3(.015)); vec3 di = reflectedLight.directDiffuse / al; float l = dot(di, vec3(.3,.59,.11));
  float b = smoothstep(.15,.19,l) * .72 + smoothstep(.62,.68,l) * .28; vec3 hue = di / max(l, .02); hue = mix(vec3(1.), hue, .8);
  vec3 sp = reflectedLight.directSpecular + reflectedLight.indirectSpecular; float sl = dot(sp, vec3(.3,.59,.11)); sp *= mix(.35, 1.25, smoothstep(.22,.3,sl));
  outgoingLight = al * (reflectedLight.indirectDiffuse / al * .8 + hue * b * .95) + sp + totalEmissiveRadiance; }
#endif
` + THREE.ShaderChunk.opaque_fragment;
const N2 = `float h2(vec2 p){ return fract(sin(dot(p, vec2(127.1,311.7)))*43758.5453); }
 float n2(vec2 p){ vec2 i=floor(p), f=fract(p); f=f*f*(3.-2.*f); return mix(mix(h2(i),h2(i+vec2(1,0)),f.x),mix(h2(i+vec2(0,1)),h2(i+vec2(1,1)),f.x),f.y); }
 float f2(vec2 p){ return .5*n2(p)+.28*n2(p*2.1+3.)+.15*n2(p*4.3+7.)+.07*n2(p*8.7+1.); }`;
const PV = 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.); }';
// 2. ink lines from depth + normals, and full-screen impact frames
export function inkPass(gtao, camera) {
  const p = new ShaderPass({ uniforms: { tDiffuse: { value: null }, tN: { value: null }, tD: { value: null }, tM: { value: null }, tx: { value: new THREE.Vector2() }, nf: { value: new THREE.Vector2() }, ink: { value: 1 }, iseed: { value: 0 }, imp: { value: 0 }, ic: { value: new THREE.Vector2(.5, .5) }, seed: { value: 0 }, cA: { value: new THREE.Color() }, cB: { value: new THREE.Color() }, cP: { value: new THREE.Color() }, asp: { value: .5625 }, spd: { value: 0 }, sa: { value: 0 } },
    vertexShader: PV, fragmentShader: `varying vec2 vUv; uniform sampler2D tDiffuse, tN, tD, tM; uniform vec2 tx, nf, ic; uniform float iseed, ink, imp, seed, asp, spd, sa; uniform vec3 cA, cB, cP; ${N2}
    float z(vec2 u){ float d = texture2D(tD,u).x; return nf.x*nf.y/(nf.y-(nf.y-nf.x)*d); }
    vec3 nn(vec2 u){ return texture2D(tN,u).xyz*2.-1.; }
    void main(){ vec3 c = texture2D(tDiffuse,vUv).rgb; float z0=z(vUv);
      vec2 o = tx * mix(2.7,1.3,smoothstep(12.,45.,z0)) * (.75+.6*n2(vUv*vec2(asp,1.)*22.+iseed*5.3)); float e=0.; vec3 n0=nn(vUv);
      float lap = z(vUv+vec2(o.x,0.))+z(vUv-vec2(o.x,0.))+z(vUv+vec2(0.,o.y))+z(vUv-vec2(0.,o.y))-4.*z0; e = smoothstep(.012,.028,abs(lap)/z0);
      float nd=0.; for(int i=0;i<2;i++){ vec2 q = i==0?o:vec2(o.x,-o.y); nd=max(nd,length(nn(vUv+q*.7)-nn(vUv-q*.7))); }
      e = max(e, smoothstep(.6,.95,nd)*.85*(1.-smoothstep(14.,30.,z0))); e *= step(z0, 420.) * ink; float mk=texture2D(tM,vUv).a; for(int i=0;i<4;i++){ vec2 w=(i==0?vec2(1.,0.):i==1?vec2(-1.,0.):i==2?vec2(0.,1.):vec2(0.,-1.))*o*1.6; mk=max(mk,texture2D(tM,vUv+w).a); } e*=1.-step(.5,mk);
      c = mix(c, vec3(.035,.02,.05), clamp(e,0.,1.)*.92);
      if(spd>0.){ vec2 q=(vUv-.5)*vec2(asp,1.); float ca=cos(sa), s=sin(sa); vec2 r=vec2(q.x*ca+q.y*s, -q.x*s+q.y*ca); float k=f2(vec2(r.x*1.2+seed*3.1, r.y*46.+seed*9.)); float edge=smoothstep(.05,.42,abs(r.y)); c=mix(c,cP,step(.70-.14*spd*edge,k)*edge*spd); }
      if(imp>0.){ vec2 q=(vUv-ic)*vec2(asp,1.); float r=length(q), a=atan(q.y,q.x); vec2 rr=vec2(cos(a),sin(a));
        float s1=f2(vec2(0.)+rr*13.+vec2(r*1.6-seed*2.,seed*7.)), s2=f2(rr*30.+vec2(seed*5.,r*2.2)); float core=smoothstep(.0,.6,r);
        vec3 w=cP; w=mix(w,cA,step(.60-.20*core,s1)); w=mix(w,cB,step(.62-.10*core,s2)*step(.05,r)); float hole=step(r,.05+.05*n2(rr*5.+seed)); w=mix(w,cP,hole);
        c=mix(c,w,step(h2(floor(vec2(a*20.,seed)))*.0+.5,imp)); }
      gl_FragColor=vec4(c,1.); }` });
  let rt = null; const flat = new THREE.MeshBasicMaterial({ color: '#fff', side: THREE.DoubleSide, fog: false }), cc = new THREE.Color();
  p.mask = (R, scene, cam, w, h) => { if (!rt || rt.width !== w || rt.height !== h) rt = new THREE.WebGLRenderTarget(w, h);
    const m0 = cam.layers.mask, bg = scene.background, ov = scene.overrideMaterial, au = R.shadowMap.autoUpdate; R.getClearColor(cc); const ca = R.getClearAlpha(); cam.layers.set(1); scene.background = null; scene.overrideMaterial = flat; R.shadowMap.autoUpdate = false; R.setClearColor('#000', 0); R.setRenderTarget(rt); R.clear(); R.render(scene, cam); if (p.cover) { const ac = R.autoClear; R.autoClear = false; scene.overrideMaterial = null; cam.layers.set(2); BR.forEach(o => { o.material.uniforms.mk.value = 1; }); R.render(scene, cam); BR.forEach(o => { o.material.uniforms.mk.value = 0; }); R.autoClear = ac; } R.setRenderTarget(null); R.setClearColor(cc, ca); cam.layers.mask = m0; scene.background = bg; scene.overrideMaterial = ov; R.shadowMap.autoUpdate = au; p.uniforms.tM.value = rt.texture; };
  p.sync = (w, h, S) => { const u = p.uniforms, I = S.impact; u.tN.value = gtao.normalRenderTarget.texture; u.tD.value = gtao.normalRenderTarget.depthTexture; u.tx.value.set(1 / w, 1 / h).multiplyScalar(w / 720); u.nf.value.set(camera.near, camera.far); u.asp.value = w / h;
    u.imp.value = I ? 1 : 0; u.ink.value = S.ink ?? 0; u.iseed.value = S.inkSeed || 0; u.spd.value = S.speed?.k || 0; u.sa.value = S.speed?.a || 0; u.seed.value = (I || S.speed || {}).seed || 0; const C = I || S.speed; if (C) { u.cA.value.set(C.a_ || '#000'); u.cB.value.set(C.b_ || '#fff'); u.cP.value.set(C.p_ || '#fff'); } if (I) u.ic.value.set(...(I.c || [.5, .5])); };
  return p;
}
const BR = []; // brush strokes also hide the ink lines behind them (p.cover)
// 3. power as flat brush strokes along a path; ribbons = the hero's headband tails
export function buildBrush(scene, SETX) {
  const MAX = 10, pool = [];
  const mat = () => new THREE.ShaderMaterial({ side: THREE.DoubleSide, uniforms: { a: { value: new THREE.Color() }, b: { value: new THREE.Color() }, s: { value: 0 }, cut: { value: 0 }, len: { value: 5 }, fl: { value: .5 }, mk: { value: 0 } }, vertexShader: PV,
    fragmentShader: `varying vec2 vUv; uniform vec3 a,b; uniform float s,cut,len,fl,mk; ${N2}
      void main(){ float y=abs(vUv.y-.5)*2.; float n=f2(vec2(vUv.x*len*.9-s*2.3, vUv.y*7.+s)); float tip=smoothstep(0.,.18,vUv.x)*smoothstep(1.,.86,vUv.x);
        if(n + (1.-y)*.75*tip < .62+cut) discard; float g=f2(vec2(vUv.x*len*1.3-s*3., vUv.y*24.+s*5.)); vec3 c=mix(a,b,step(1.-fl,g+.12*(1.-y))); if(mk>.5){ gl_FragColor=vec4(1.); return; } gl_FragColor=vec4(c,1.); 
        #include <colorspace_fragment>
      }` });
  for (let i = 0; i < MAX; i++) { const g = new THREE.PlaneGeometry(1, 1, 48, 6), o = new THREE.Mesh(g, mat()); o.frustumCulled = false; o.visible = false; o.layers.enable(2); scene.add(o); pool.push(o); BR.push(o); }
  const T = new THREE.Vector3(), V = new THREE.Vector3(), Sd = new THREE.Vector3(), P = new THREE.Vector3();
  const rib = [0, 1].map(() => { const o = new THREE.Mesh(new THREE.PlaneGeometry(1, 1, 24, 1), new THREE.MeshStandardMaterial({ color: '#b01626', roughness: .9, side: THREE.DoubleSide })); o.frustumCulled = false; o.castShadow = true; scene.add(o); return o; });
  return (t, S, camera, actors) => { const X = SETX[S.set];
    pool.forEach((o, i) => { const b = S.brush?.[i]; o.visible = !!b; if (!b) return; const C = new THREE.CatmullRomCurve3(b.path.map(p => new THREE.Vector3(p[0] + X, p[1], p[2]))), p = o.geometry.attributes.position, u = o.geometry.attributes.uv;
      for (let j = 0; j < p.count; j++) { const x = u.getX(j), k = (b.u0 ?? 0) + ((b.u1 ?? 1) - (b.u0 ?? 0)) * x; C.getPoint(k, P); C.getTangent(k, T); V.copy(camera.position).sub(P); Sd.crossVectors(T, V).normalize(); const w = (b.w0 ?? b.w) + (b.w - (b.w0 ?? b.w)) * x; P.addScaledVector(Sd, (u.getY(j) - .5) * w); p.setXYZ(j, P.x, P.y, P.z); }
      p.needsUpdate = true; const m = o.material.uniforms; m.a.value.set(b.a); m.b.value.set(b.b); m.s.value = b.s ?? Math.floor(t * 12) * 1.37; m.cut.value = b.cut || 0; m.len.value = b.len || 6; m.fl.value = b.fl ?? .45; });
    const h = actors[S.tailsOn || 'hero']; rib.forEach((o, i) => { o.visible = !!h && h.root.visible && !!S.tails; if (!o.visible) return; const B = h.bones.Head; const at = B.localToWorld(new THREE.Vector3(i ? .12 : -.12, .75, -.66)); const wd = S.windD || [1, .15, .35], L = S.tailL || 3.4, p = o.geometry.attributes.position, u = o.geometry.attributes.uv;
      for (let j = 0; j < p.count; j++) { const x = u.getX(j), f = Math.sin(x * 6 - t * 7 + i * 1.6) * .34 * x + Math.sin(x * 11 - t * 11 + i) * .1 * x; const dr = .5 * x * x * (S.droop ?? 1); p.setXYZ(j, at.x + wd[0] * x * L, at.y + wd[1] * x * L + f - dr - i * .25 * x + (u.getY(j) - .5) * (.3 - .1 * x), at.z + wd[2] * x * L + f * .5); }
      p.needsUpdate = true; o.geometry.computeVertexNormals(); }); };
}
