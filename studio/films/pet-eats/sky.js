// The sky dome: colours per mood, clouds, stars, moon.
import * as THREE from 'three';
import { v3 } from './util.js';
// ---------------- sky ----------------
export const SKY = {
  day: { top: '#2c7fb8', mid: '#86c6d4', hor: '#ffe6c0', cloud: '#fff6ea', stars: 0, sun: [0.45, 0.42, -0.8], sunc: '#fff0cc', cl: 0.5, moon: 0, aur: 0 },
  hook: { top: '#2a6a98', mid: '#7cb4c0', hor: '#ffcf9a', cloud: '#ffe8d0', stars: 0, sun: [-0.6, 0.30, 0.8], sunc: '#fff0cc', cl: 0.5, moon: 0, aur: 0 },
  summer: { top: '#1f86c4', mid: '#74c8dc', hor: '#fff0c4', cloud: '#ffffff', stars: 0, sun: [0.5, 0.6, 0.6], sunc: '#fff6d8', cl: 0.35, moon: 0, aur: 0 },
  winter: { top: '#5a80b0', mid: '#a4bcd4', hor: '#f0dce0', cloud: '#f4f4fa', stars: 0, sun: [0.5, 0.25, 0.6], sunc: '#fff0e0', cl: 0.8, moon: 0, aur: 0 },
  dusk: { top: '#2c3a78', mid: '#a0688c', hor: '#ffb47c', cloud: '#e8909a', stars: 0.3, sun: [-0.5, 0.12, -0.8], sunc: '#ffe0b0', cl: 0.55, moon: 0, aur: 0 },
  night: { top: '#0a1440', mid: '#1f3c7c', hor: '#6a78b0', cloud: '#3a5698', stars: 1.2, sun: [0.34, 0.40, -0.85], sunc: '#f8ecd0', cl: 0.35, moon: 1, aur: 0.8 },
  dread: { top: '#120a30', mid: '#38225c', hor: '#a04a5c', cloud: '#40284e', stars: 0.6, sun: [0.34, 0.40, -0.85], sunc: '#ffc8a8', cl: 0.8, moon: 1, aur: 0.3 },
  pets: { top: '#2a90d8', mid: '#84d0ec', hor: '#fff4d0', cloud: '#ffffff', stars: 0, sun: [0.55, 0.55, 0.6], sunc: '#fff6d8', cl: 0.3, moon: 0, aur: 0 },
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



