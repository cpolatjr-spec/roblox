// The sky dome, texture-canvas and geometry helpers of "My Magic Sword Is a COWARD".
import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { v3 } from './util.js';
const PI = Math.PI, q0 = new THREE.Quaternion(), e0 = new THREE.Euler(), one = v3(1, 1, 1);
export function canvasTex(w, h, draw) { const c = document.createElement('canvas'); c.width = w; c.height = h; draw(c.getContext('2d'), w, h); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 8; return t; }
// texture coordinates in studs, from the side each face looks at
export function studUV(g, k = 1) { g = g.index ? g.toNonIndexed() : g; g.computeVertexNormals; const p = g.attributes.position, n = g.attributes.normal, uv = new Float32Array(p.count * 2); for (let i = 0; i < p.count; i += 3) { const nx = Math.abs(n.getX(i) + n.getX(i + 1) + n.getX(i + 2)), ny = Math.abs(n.getY(i) + n.getY(i + 1) + n.getY(i + 2)), nz = Math.abs(n.getZ(i) + n.getZ(i + 1) + n.getZ(i + 2)); for (let j = i; j < i + 3; j++) { const x = p.getX(j), y = p.getY(j), z = p.getZ(j); uv.set(ny >= nx && ny >= nz ? [x * k, z * k] : nx > nz ? [z * k, y * k] : [x * k, y * k], j * 2); } } g.setAttribute('uv', new THREE.BufferAttribute(uv, 2)); return g; }
// collects geometry per material, then builds one mesh per material
export class Col {
  constructor() { this.m = new Map(); this.M = new THREE.Matrix4(); }
  at(x, y, z, ry = 0) { this.M.compose(v3(x, y, z), q0.setFromEuler(e0.set(0, ry, 0)), one); return this; }
  add(mat, g, x = 0, y = 0, z = 0, rx = 0, ry = 0, rz = 0) { g = g.index ? g.toNonIndexed() : g.clone(); for (const k of Object.keys(g.attributes)) if (!['position', 'normal', 'uv'].includes(k)) g.deleteAttribute(k);
    g.applyMatrix4(new THREE.Matrix4().compose(v3(x, y, z), new THREE.Quaternion().setFromEuler(new THREE.Euler(rx, ry, rz)), one)).applyMatrix4(this.M); if (!this.m.has(mat)) this.m.set(mat, []); this.m.get(mat).push(g); return this; }
  build(parent, cast = true) { const G = new THREE.Group(); for (const [mat, gs] of this.m) { const o = new THREE.Mesh(mergeGeometries(gs), mat); o.castShadow = cast && !mat.userData.noCast; o.receiveShadow = true; G.add(o); } parent.add(G); return G; }
}

export const SKY = {
  hook: { top: '#2f8a98', mid: '#a8ccb8', hor: '#ffcf8a', cloud: '#fff0d4', stars: 0, sun: [-0.5, 0.22, 0.85], sunc: '#fff0c0', cl: 0.6, moon: 0, aur: 0 },
  day: { top: '#3a98a8', mid: '#a4d8d4', hor: '#ffe6bc', cloud: '#fff8ea', stars: 0, sun: [0.55, 0.45, -0.7], sunc: '#fff4d8', cl: 0.55, moon: 0, aur: 0 },
  morning: { top: '#4aa8b4', mid: '#b8e4dc', hor: '#fff0cc', cloud: '#ffffff', stars: 0, sun: [-0.6, 0.35, -0.6], sunc: '#fff8e0', cl: 0.5, moon: 0, aur: 0 },
  forest: { top: '#5a8a80', mid: '#d8b070', hor: '#e8a050', cloud: '#ffe0a0', stars: 0, sun: [0.3, 0.6, 0.6], sunc: '#fff0c0', cl: 0.4, moon: 0, aur: 0 },
  dusk: { top: '#1c5a70', mid: '#c89880', hor: '#ff9a50', cloud: '#ffb890', stars: 0.1, sun: [-0.5, 0.10, 0.8], sunc: '#ffe0a0', cl: 0.75, moon: 0, aur: 0 },
  gold: { top: '#3a8a98', mid: '#ecc890', hor: '#ffc050', cloud: '#fff0c4', stars: 0, sun: [-0.42, 0.17, 0.85], sunc: '#fff4c8', cl: 0.6, moon: 0, aur: 0 },
  night: { top: '#06202e', mid: '#14505e', hor: '#4a9098', cloud: '#1f5a68', stars: 1.2, sun: [0.18, 0.55, 0.9], sunc: '#f8f0d0', cl: 0.35, moon: 1, aur: 0.5 },
  mouth: { top: '#3a8a98', mid: '#ecc890', hor: '#ffc050', cloud: '#fff0c4', stars: 0, sun: [0.4, 0.3, -0.85], sunc: '#fff4c8', cl: 0.6, moon: 0, aur: 0 },
  memory: { top: '#d8a860', mid: '#ffd890', hor: '#fff0c8', cloud: '#fff8e0', stars: 0, sun: [0.4, 0.5, 0.7], sunc: '#fff8e0', cl: 0.5, moon: 0, aur: 0 },
};
export function buildSky(scene) {
  const U = { top: { value: new THREE.Color() }, mid: { value: new THREE.Color() }, hor: { value: new THREE.Color() }, cloud: { value: new THREE.Color() }, sunc: { value: new THREE.Color() }, sun: { value: v3(0, 0, 1) }, stars: { value: 0 }, cl: { value: 0 }, moon: { value: 0 }, aur: { value: 0 }, t: { value: 0 } };
  const m = new THREE.ShaderMaterial({ uniforms: U, side: THREE.BackSide, depthWrite: false, fog: false, toneMapped: false, vertexShader: 'varying vec3 d; void main(){ d = position; vec4 p = projectionMatrix * modelViewMatrix * vec4(position,1.); gl_Position = p.xyww; }',
    fragmentShader: `varying vec3 d; uniform vec3 top, mid, hor, cloud, sunc, sun; uniform float stars, cl, moon, aur, t;
    float h(vec3 p){ return fract(sin(dot(p, vec3(127.1,311.7,74.7)))*43758.5453); }
    float n3(vec3 p){ vec3 i=floor(p), f=fract(p); f=f*f*(3.-2.*f); return mix(mix(mix(h(i),h(i+vec3(1,0,0)),f.x),mix(h(i+vec3(0,1,0)),h(i+vec3(1,1,0)),f.x),f.y),mix(mix(h(i+vec3(0,0,1)),h(i+vec3(1,0,1)),f.x),mix(h(i+vec3(0,1,1)),h(i+vec3(1,1,1)),f.x),f.y),f.z); }
    float fbm(vec3 p){ float a=0., w=.5; for(int i=0;i<5;i++){ a+=w*n3(p); p=p*2.07+3.; w*=.5; } return a; }
    float star(vec3 v, float s, float th){ vec3 q=v*s, i=floor(q); float r=h(i); if(r<th) return 0.; float dd=length(fract(q)-.5-.25*(vec3(h(i+1.),h(i+2.),h(i+3.))-.5)); return (1.-smoothstep(0.,.22,dd))*(.7+.3*sin(t*2.+r*90.)); }
    void main(){ vec3 v=normalize(d); float y=v.y; vec3 c = y>0. ? mix(mix(hor,mid,smoothstep(0.,.28,y)),top,smoothstep(.2,.8,y)) : mix(hor,mid*.45,smoothstep(0.,.35,-y));
      c += vec3(.9,.93,1.)*stars*(star(v,75.,.955)+.6*star(v,130.,.965))*smoothstep(-.02,.25,y);
      if(aur>0. && y>-.05){ vec3 ax=normalize(vec3(.62,.50,-.30)); float b=dot(v,ax); float n=fbm(v*4.+7.); float w=exp(-pow(abs(b)*(3.4-n*1.6),2.)); float dust=smoothstep(.35,.62,fbm(v*7.+vec3(2.,9.,4.))); c+=aur*w*(.35+.9*n)*mix(vec3(.34,.40,.78),vec3(.95,.62,.50),(1. - smoothstep(.0, .25,abs(b)))*n)*(1.-.75*dust*(1. - smoothstep(.0, .22,abs(b))))*smoothstep(-.02,.22,y); c+=aur*1.4*w*vec3(.9,.9,1.)*star(v,210.,.90); }
      vec3 sd=normalize(sun); float s=max(dot(v,sd),0.); if(moon>.5){ float a=smoothstep(.9900,.9908,s); float cr=.80+.20*n3(v*38.)*(.6+.8*n3(v*90.)); c=mix(c,sunc*cr*1.05,a); c+=sunc*.30*pow(s,50.)*(1.-a)+sunc*.10*pow(s,9.); } else { c+=sunc*(smoothstep(.9975,.9985,s)*1.1+.45*pow(s,40.)+.2*pow(s,6.)); }
      vec3 q=vec3(v.x,y*2.6,v.z)*2.6+vec3(t*.02,0.,0.); float f=fbm(q+fbm(q*1.7)*.8); float k=smoothstep(.62-.32*cl,.95-.25*cl,f)*smoothstep(-.12,.12,y); c=mix(c,cloud*(.55+.75*fbm(q*1.9+2.)),k*.8);
      gl_FragColor=vec4(max(c,0.),1.); }` });
  const o = new THREE.Mesh(new THREE.SphereGeometry(900, 48, 32), m); o.frustumCulled = false; o.renderOrder = -10; o.userData.sky = true; scene.add(o); return { o, U };
}
