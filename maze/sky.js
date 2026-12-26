// The sky dome, texture-canvas and geometry helpers of "In This Town, the Maze MOVES at Night".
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

// sun = where the disc stands, moon 0..1, stars, cl = how much cloud, aur = milky way, big = size of the sun, blaze = clouds on fire
const D = { top: '#2f7fd0', mid: '#7fc0ea', hor: '#d4ecf4', cloud: '#fff8ea', stars: 0, sun: [-0.42, 0.62, 0.66], sunc: '#ffe49a', cl: 0.55, moon: 0, aur: 0, big: 1.7, blaze: 0 };
export const SKY = {
  day: D,
  late: { ...D, top: '#3a78c0', mid: '#8fb0d4', hor: '#ffb860', cloud: '#ffdca8', sun: [-0.36, 0.50, 0.78], sunc: '#ffdc90', big: 2.1 },
  sunset: { ...D, top: '#2e3a80', mid: '#c0648a', hor: '#ff9a3c', cloud: '#ff8a5a', stars: 0.25, sun: [-0.20, 0.42, 0.88], sunc: '#ffb848', cl: 0.62, aur: 0.1, big: 2.7 },
  night: { ...D, top: '#040822', mid: '#0e1d50', hor: '#264c8a', cloud: '#22407e', stars: 1.3, sun: [-0.1, -0.5, 0.9], sunc: '#ffa040', cl: 0.38, moon: 1, aur: 0.7 },
  mazen: { ...D, top: '#040820', mid: '#0f2050', hor: '#28528a', cloud: '#1c3670', stars: 1.4, sun: [-0.1, -0.5, 0.9], sunc: '#ffa040', cl: 0.30, moon: 1, aur: 0.8 },
  blaze: { ...D, top: '#1a0c24', mid: '#8a2a18', hor: '#ffa030', cloud: '#ff7a1c', stars: 0.4, sun: [0, -0.5, 0.9], sunc: '#ffa040', cl: 1.15, moon: 0, aur: 0, blaze: 1 },
  sea: { ...D, top: '#1f7ad8', mid: '#4aaef0', hor: '#b4e2f0', cloud: '#ffffff', sun: [0.12, 0.34, 0.93], sunc: '#ffe49a', cl: 0.6, big: 1.5 },
  eve: { ...D, top: '#3a4a9a', mid: '#d88aa0', hor: '#ffb45a', cloud: '#ffa880', stars: 0.35, sun: [0.10, 0.13, 0.98], sunc: '#ffc860', cl: 0.55, big: 2.6 },
  void: { ...D, top: '#04050c', mid: '#080b18', hor: '#10142a', cloud: '#0c1020', stars: 0, sun: [0, -1, 0], sunc: '#000000', cl: 0, moon: 0, aur: 0 },
};
export function buildSky(scene) {
  const c = () => ({ value: new THREE.Color() }), U = { top: c(), mid: c(), hor: c(), cloud: c(), sunc: c(), top2: c(), mid2: c(), hor2: c(), cloud2: c(), sun: { value: v3(0, 0, 1) }, stars: { value: 0 }, cl: { value: 0 }, moon: { value: 0 }, aur: { value: 0 }, big: { value: 1 }, blaze: { value: 0 }, wv: { value: 0 }, t: { value: 0 } };
  const m = new THREE.ShaderMaterial({ uniforms: U, side: THREE.BackSide, depthWrite: false, fog: false, toneMapped: false, vertexShader: 'varying vec3 d; void main(){ d = position; vec4 p = projectionMatrix * modelViewMatrix * vec4(position,1.); gl_Position = p.xyww; }',
    fragmentShader: `varying vec3 d; uniform vec3 top, mid, hor, cloud, sunc, sun, top2, mid2, hor2, cloud2; uniform float stars, cl, moon, aur, t, big, blaze, wv;
    float h(vec3 p){ return fract(sin(dot(p, vec3(127.1,311.7,74.7)))*43758.5453); }
    float n3(vec3 p){ vec3 i=floor(p), f=fract(p); f=f*f*(3.-2.*f); return mix(mix(mix(h(i),h(i+vec3(1,0,0)),f.x),mix(h(i+vec3(0,1,0)),h(i+vec3(1,1,0)),f.x),f.y),mix(mix(h(i+vec3(0,0,1)),h(i+vec3(1,0,1)),f.x),mix(h(i+vec3(0,1,1)),h(i+vec3(1,1,1)),f.x),f.y),f.z); }
    float fbm(vec3 p){ float a=0., w=.5; for(int i=0;i<5;i++){ a+=w*n3(p); p=p*2.07+3.; w*=.5; } return a; }
    float star(vec3 v, float s, float th){ vec3 q=v*s, i=floor(q); float r=h(i); if(r<th) return 0.; float dd=length(fract(q)-.5-.25*(vec3(h(i+1.),h(i+2.),h(i+3.))-.5)); return (1.-smoothstep(0.,.22,dd))*(.7+.3*sin(t*2.+r*90.)); }
    vec3 grad(float y, vec3 a, vec3 b, vec3 c){ return y>0. ? mix(mix(c,b,smoothstep(0.,.30,y)),a,smoothstep(.22,.85,y)) : mix(c,b*.45,smoothstep(0.,.35,-y)); }
    void main(){ vec3 v=normalize(d); float y=v.y; float w2 = 0., edge = 0.;
      if (wv > 0.) { float a = acos(clamp(v.y,-1.,1.)) + .16*(fbm(v*5.+t*.4)-.5); float f = wv*2.0-.15; w2 = 1.-smoothstep(f-.12, f, a); edge = smoothstep(f-.30,f-.04,a)*(1.-smoothstep(f-.04,f+.06,a)); }
      vec3 c = mix(grad(y,top,mid,hor), grad(y,top2,mid2,hor2), w2); float nt = 1.-w2;
      c += nt*vec3(.9,.93,1.)*stars*(star(v,75.,.955)+.6*star(v,130.,.965))*smoothstep(-.02,.25,y);
      if(aur>0. && y>-.05){ vec3 ax=normalize(vec3(.62,.50,-.30)); float b=dot(v,ax); float n=fbm(v*4.+7.); float w=exp(-pow(abs(b)*(3.4-n*1.6),2.)); c+=nt*aur*w*(.30+.8*n)*mix(vec3(.24,.40,.85),vec3(.75,.65,.75),(1. - smoothstep(.0, .25,abs(b)))*n)*smoothstep(-.02,.22,y); c+=nt*aur*1.4*w*vec3(.9,.9,1.)*star(v,210.,.90); }
      vec3 sd=normalize(sun); float s=max(dot(v,sd),0.); float R = .0022*big*big; float disc=smoothstep(1.-R, 1.-R*.80, s); c=mix(c, c*vec3(.80,.74,.62), .8*pow(s,40./big)*(1.-disc)); c=mix(c, sunc*vec3(1.25,.98,.50), disc); c+=sunc*vec3(1.,.74,.36)*(disc*.25+.60*pow(s,150./big)+.16*pow(s,14.));
      if (moon>0.) { vec3 md=normalize(vec3(.40,.50,.72)); float q=max(dot(v,md),0.); float a=smoothstep(.9962,.9967,q); float cr=.72+.30*n3(v*30.)*(.6+.8*n3(v*80.)); c=mix(c,vec3(.93,.96,1.)*cr*1.1,a*moon*nt); c+=nt*moon*vec3(.55,.72,1.)*(.30*pow(q,70.)+.12*pow(q,9.))*(1.-a); }
      vec3 q=vec3(v.x,y*2.6,v.z)*2.6+vec3(t*.02,0.,0.); float f=fbm(q+fbm(q*1.7)*.8); float k=smoothstep(.62-.32*cl,.95-.25*cl,f)*smoothstep(-.12,.12,y); vec3 cc=mix(cloud,cloud2,w2)*(.55+.75*fbm(q*1.9+2.));
      if (blaze>0.) { float g=fbm(q*2.6+vec3(0.,-t*.9,t*.3)); cc=mix(cc, mix(vec3(.55,.06,.02),vec3(2.2,1.0,.22),smoothstep(.35,.7,g)), blaze); }
      k*=1.-.85*pow(s,60.); c=mix(c,cc,k*.8); c += edge*vec3(1.5,1.25,.8);
      gl_FragColor=vec4(max(c,0.),1.); }` });
  const o = new THREE.Mesh(new THREE.SphereGeometry(900, 48, 32), m); o.frustumCulled = false; o.renderOrder = -10; o.userData.sky = true; scene.add(o); return { o, U };
}
