// Neon-battle look (models: blender/neon.py). See STYLE_GUIDE.md "Neon battle look".
//   const n = dressNeon(root, { rimA: '#39c8ff', rimB: '#6a3cff' });  n.tick(t)   // materials by name: toon, lava, cape, glow, aura ...
//   map: name => [kind, color] puts the style on any existing character, e.g. metal_e8b040 -> ['edge', '#ff8a08']
//   const s = starburst({ color: '#3aa0ff' });  s.position.set(..); s.tick(t)      // white core, broken ring, four needles, lightning halo
//   const b = beam({ color }); b.set(p0, p1, width); b.tick(t)                     // two hard edges with electricity in between
import * as THREE from 'three';
const NOISE = `float nh(vec3 p){ p=fract(p*.3183099+.1); p*=17.; return fract(p.x*p.y*p.z*(p.x+p.y+p.z)); }
float nn(vec3 p){ vec3 i=floor(p), f=fract(p); f=f*f*(3.-2.*f); return mix(mix(mix(nh(i),nh(i+vec3(1,0,0)),f.x),mix(nh(i+vec3(0,1,0)),nh(i+vec3(1,1,0)),f.x),f.y),mix(mix(nh(i+vec3(0,0,1)),nh(i+vec3(1,0,1)),f.x),mix(nh(i+vec3(0,1,1)),nh(i+vec3(1,1,1)),f.x),f.y),f.z); }
float bolt(vec3 p){ return 1.-abs(2.*(nn(p)*.65+nn(p*2.3+5.)*.35)-1.); }
vec2 cells(vec3 p){ vec3 i=floor(p), f=fract(p); float a=9., b=9.; for(int x=-1;x<2;x++) for(int y=-1;y<2;y++) for(int z=-1;z<2;z++){ vec3 o=vec3(x,y,z), q=i+o; vec3 r=o+vec3(nh(q),nh(q+17.3),nh(q+31.7))-f; float d=length(r); if(d<a){ b=a; a=d; } else if(d<b) b=d; } return vec2(a,b); }`;
const WIND = `vec3 wind(vec3 p){ float k = smoothstep(4.1, .4, p.y) * smoothstep(-.45, -.75, p.z); return vec3(.16*sin(uT*5.2+p.y*2.1), .05*sin(uT*7.+p.x*3.), .20*sin(uT*6.1+p.y*2.6+p.x*1.7)) * k; }
vec3 flutter(vec3 p){ float k = smoothstep(.5, 3.8, abs(p.x)); return vec3(0., .20*sin(uT*8.-abs(p.x)*3.1), .22*sin(uT*7.-abs(p.x)*2.6+1.)) * k; }`;

export function dressNeon(root, { rimA = '#39c8ff', rimB = '#7a3cff', dirA = [1, 0.35, -0.2], dirB = [-1, 0.2, -0.3], rim = 1.1, glow = 3.0, edge = 0.85, lava = 2.0, face = null, map = null } = {}) {
  const u = { uT: { value: 0 }, uLava: { value: lava }, uRim: { value: rim }, uA: { value: new THREE.Color(rimA) }, uB: { value: new THREE.Color(rimB) }, uDA: { value: new THREE.Vector3(...dirA).normalize() }, uDB: { value: new THREE.Vector3(...dirB).normalize() } };
  root.traverse(o => {
    if (!o.isMesh) return;
    const old = o.material.clone(), n = old.name, to = map && map(n), k = to ? to[0] : n.split('_')[0]; if (to && to[1]) old.color.set(to[1]);
    o.frustumCulled = false; o.castShadow = !['glow', 'edge', 'capeglow', 'aura', 'face'].includes(k); o.receiveShadow = o.castShadow;
    if (k === 'aura') { o.material = new THREE.ShaderMaterial({ name: n, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.FrontSide, uniforms: { ...u, uC: { value: old.color.clone() } },
      vertexShader: `uniform float uT; varying vec3 vP, vN, vV; ${NOISE} void main(){ vP=position; vec3 q=position+normal*(.16*nn(position*3.+vec3(0,-uT*6.,uT))-.04); vec4 m=modelViewMatrix*vec4(q,1.); vN=normalize(normalMatrix*normal); vV=normalize(-m.xyz); gl_Position=projectionMatrix*m; }`,
      fragmentShader: `uniform float uT; uniform vec3 uC; varying vec3 vP, vN, vV; ${NOISE} void main(){ float f=1.-abs(dot(normalize(vN),vV)); float b=smoothstep(.86,1.,bolt(vP*vec3(4.,2.2,4.)+vec3(0,-uT*5.,uT*1.4))); float e=smoothstep(.55,1.,f); vec3 c=uC*(.05+1.6*e*e)+mix(uC,vec3(1.),.25)*b*1.1; gl_FragColor=vec4(c,1.); }` }); return; }
    if (k === 'glow') {
      const m = o.material = new THREE.MeshBasicMaterial({ name: n, color: old.color.clone().multiplyScalar(glow), side: THREE.DoubleSide });
      return;
    }
    const m = o.material = new THREE.MeshStandardMaterial({ name: n, color: old.color.clone(), roughness: { toon: 0.42, toonmetal: 0.3, lava: 0.6, hair: 0.34, streak: 0.34 }[k] ?? 0.75, metalness: k === 'toonmetal' ? 0.25 : 0, vertexColors: k === 'hair' || k === 'streak', flatShading: k === 'hair' || k === 'streak', side: k === 'capeglow' || k === 'cape' || k === 'scarf' || k === 'lava' ? THREE.DoubleSide : THREE.FrontSide });
    if (n === 'face') { if (face) { m.map = face.texture; m.color.set('#fff'); m.emissive.set('#fff'); m.emissiveMap = face.glow; m.emissiveIntensity = 2.2; } m.transparent = true; m.alphaTest = 0.4; m.polygonOffset = true; m.polygonOffsetFactor = -2; return; }
    const isEdge = k === 'edge' || k === 'capeglow';
    if (isEdge) { m.emissive.copy(old.color).multiplyScalar(edge * 0.8); m.color.multiplyScalar(0.35); }
    m.customProgramCacheKey = () => 'neon_' + k;
    m.onBeforeCompile = s => {
      Object.assign(s.uniforms, u);
      const move = k === 'cape' || k === 'capeglow' ? 'position + wind(position)' : k === 'scarf' ? 'position + flutter(position)' : 'position';
      s.vertexShader = s.vertexShader.replace('#include <common>', `#include <common>\nuniform float uT; varying vec3 vOP; ${WIND}`).replace('#include <begin_vertex>', `vOP = position; vec3 transformed = ${move};`);
      s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\nuniform float uT, uRim, uLava; uniform vec3 uA, uB, uDA, uDB; varying vec3 vOP; ${NOISE}`)
        // cloth: broad brush strokes instead of a weave
        .replace('#include <color_fragment>', `#include <color_fragment>\n${k === 'cape' ? 'float br = nn(vec3(vOP.x*5.+vOP.y*.9, vOP.y*.75, 1.)); br = smoothstep(.56,.74, br*.75 + .25*nn(vec3(vOP.x*17., vOP.y*1.6, 4.))); diffuseColor.rgb = mix(diffuseColor.rgb, vec3(.105,.11,.235), br);' : k === 'scarf' ? 'diffuseColor.rgb *= .55 + .6*smoothstep(.4,.6, nn(vec3(vOP.x*1.4, vOP.y*9., 2.)));' : ''}`)
        // light in three flat steps, then a hard coloured rim on both sides
        .replace('#include <lights_fragment_end>', `#include <lights_fragment_end>
          { vec3 d = reflectedLight.directDiffuse; float l = max(max(d.r,d.g),d.b) / max(.004, max(max(diffuseColor.r,diffuseColor.g),diffuseColor.b)); float q = .10*l + .34*smoothstep(.10,.16,l) + .56*smoothstep(.42,.52,l) + .5*smoothstep(1.1,1.3,l); reflectedLight.directDiffuse = d * (l > .001 ? min(q / l, 3.) : 1.); }
          { vec3 v = normalize(vViewPosition); float f = 1.-abs(dot(normal, v)); float e = smoothstep(${k === 'hair' || k === 'streak' ? '.52,.74' : '.50,.80'}, f); float sa = smoothstep(.15,.65,dot(normal,uDA)), sb = smoothstep(.15,.65,dot(normal,uDB)); ${isEdge ? 'totalEmissiveRadiance *= .75 + 1.5*(sa+sb); totalEmissiveRadiance += (uA*sa+uB*sb)*.10 + .06*(sa+sb);' : 'totalEmissiveRadiance += uRim * e * (uA*sa + uB*sb);'} }
          ${k === 'lava' ? `{ vec3 p = vOP*1.55 + .35*vec3(nn(vOP*2.3),nn(vOP*2.3+7.),nn(vOP*2.3+13.)); vec2 c = cells(p); float d = c.y-c.x, area = smoothstep(.36,.60, nn(vOP*.75+3.)); float w = .015+.10*area; float hot = smoothstep(w, w*.15, d) * smoothstep(.02,.30,area); float pulse = .75+.25*sin(uT*3.2 - length(vOP)*1.6); vec3 col = mix(vec3(1.,.015,.02), vec3(1.,.13,.03), smoothstep(.45,1.,hot)); totalEmissiveRadiance += col*hot*uLava*pulse + vec3(.35,.0,.01)*smoothstep(.32,.0,d)*area*.5; }` : ''}`);
    };
  });
  return { uniforms: u, tick: t => { u.uT.value = t; } };
}

const add = (o) => new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide, ...o });

export function starburst({ color = '#3a6cff', size = 1, needles = 1, turn = 0, seed = 0 } = {}) {
  const u = { uT: { value: 0 }, uC: { value: new THREE.Color(color) }, uS: { value: size }, uN: { value: needles }, uR: { value: turn }, uK: { value: 1 }, uSeed: { value: seed } };
  const mesh = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), add({ uniforms: u,
    vertexShader: `uniform float uS; varying vec2 vP; void main(){ vP = position.xy*4.; vec4 m = modelViewMatrix*vec4(0.,0.,0.,1.); m.xy += position.xy*4.*uS; m.z += .6*uS; gl_Position = projectionMatrix*m; }`,
    fragmentShader: `uniform float uT,uN,uR,uK,uSeed; uniform vec3 uC; varying vec2 vP; ${NOISE}
      void main(){ float r = length(vP), a = atan(vP.y,vP.x); float cr=cos(uR), sr=sin(uR); vec2 q = mat2(cr,-sr,sr,cr)*vP; vec2 aq = abs(q);
        float core = smoothstep(.36,.31,r); float seg = smoothstep(.05,.075, min(aq.x,aq.y)); float ring = smoothstep(.50,.525,r)*smoothstep(.68,.655,r)*seg; float thin = smoothstep(.02,.0,abs(r-.88))*.5*step(.35, nn(vec3(a*2.,uT*2.,uSeed)));
        float nx = smoothstep(.055*(1.-aq.x/(3.4*uN)),.0,aq.y)*step(aq.x,3.4*uN), ny = smoothstep(.055*(1.-aq.y/(2.7*uN)),.0,aq.x)*step(aq.y,2.7*uN);
        vec2 dv = vP/max(r,.001); float web = smoothstep(.84,1.,bolt(vec3(dv*2.4, r*2.2-uT*1.5+uSeed)))*smoothstep(1.55,.65,r)*smoothstep(.45,.7,r);
        float halo = exp(-r*3.)*.75*smoothstep(4.,1.,r); float w = core+ring+nx+ny;
        vec3 c = uC*(halo + web*1.9 + thin + w*.9) + vec3(1.)*(w*1.15 + web*.25); gl_FragColor = vec4(c*uK, 1.); }` }));
  mesh.frustumCulled = false; mesh.uniforms = u; mesh.tick = t => { u.uT.value = t; }; return mesh;
}

export function beam({ color = '#3a6cff', width = 0.3 } = {}) {
  const u = { uT: { value: 0 }, uC: { value: new THREE.Color(color) }, uP: { value: new THREE.Vector3() }, uQ: { value: new THREE.Vector3() }, uW: { value: width }, uK: { value: 1 } };
  const mesh = new THREE.Mesh(new THREE.PlaneGeometry(2, 1, 1, 1), add({ uniforms: u,
    vertexShader: `uniform vec3 uP,uQ; uniform float uW; varying vec2 vP; varying float vL; void main(){ vec3 a=(viewMatrix*vec4(uP,1.)).xyz, b=(viewMatrix*vec4(uQ,1.)).xyz; float t=position.y+.5; vec3 c=mix(a,b,t); vec3 s=normalize(cross(b-a, c)); vL=length(b-a); vP=vec2(position.x*1.6, t*vL); gl_Position=projectionMatrix*vec4(c+s*position.x*1.6*uW,1.); }`,
    fragmentShader: `uniform float uT,uK; uniform vec3 uC; varying vec2 vP; varying float vL; ${NOISE} void main(){ float x=abs(vP.x); float edge=smoothstep(.13,.0,abs(x-.62)); float in_=step(x,.62); float web=smoothstep(.80,1.,bolt(vec3(vP.x*1.5, vP.y*1.7-uT*7., uT*1.2)))*in_; float glow=smoothstep(1.6,.4,x); vec3 c=uC*(glow*.16+edge+web*1.6)+vec3(1.)*(edge*1.1+web*.35); gl_FragColor=vec4(c*uK,1.); }` }));
  mesh.frustumCulled = false; mesh.uniforms = u; mesh.set = (a, b, w) => { u.uP.value.copy(a); u.uQ.value.copy(b); if (w) u.uW.value = w; }; mesh.tick = t => { u.uT.value = t; }; return mesh;
}
