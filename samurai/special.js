// Special materials of the samurai kit (blender/samurai.py): galaxy_* = stars and nebula inside the blade, rainbow_* = shifting colours.
//   const tick = dressSpecial(root);  tick(t)   // t in seconds
import * as THREE from 'three';
const NOISE = `float h(vec3 p){ return fract(sin(dot(p, vec3(127.1,311.7,74.7)))*43758.5453); }
float n3(vec3 p){ vec3 i=floor(p), f=fract(p); f=f*f*(3.-2.*f); return mix(mix(mix(h(i),h(i+vec3(1,0,0)),f.x),mix(h(i+vec3(0,1,0)),h(i+vec3(1,1,0)),f.x),f.y),mix(mix(h(i+vec3(0,0,1)),h(i+vec3(1,0,1)),f.x),mix(h(i+vec3(0,1,1)),h(i+vec3(1,1,1)),f.x),f.y),f.z); }
float fbm(vec3 p){ float a=0., w=.5; for(int i=0;i<4;i++){ a+=w*n3(p); p=p*2.1+3.; w*=.5; } return a; }
vec3 hue(float x){ return .5+.5*cos(6.2832*(x+vec3(0.,.33,.67))); }`;
const vert = `varying vec3 vP, vN, vV; void main(){ vP = position; vec4 m = modelViewMatrix*vec4(position,1.); vN = normalize(normalMatrix*normal); vV = normalize(-m.xyz); gl_Position = projectionMatrix*m; }`;
const galaxy = `uniform float t; varying vec3 vP, vN, vV; ${NOISE}
void main(){ vec3 p = vP + vV*.12; float a = fbm(p*2.1+vec3(0,-t*.12,0)), b = fbm(p*3.4+vec3(4.,t*.08,1.));
  vec3 c = mix(vec3(.012,.008,.06), vec3(.22,.03,.55), smoothstep(.35,.62,a)); c = mix(c, vec3(1.,.13,.55), smoothstep(.52,.74,b)*.75); c += vec3(.03,.45,.95)*smoothstep(.55,.75,fbm(p*2.7+9.));
  for(int k=0;k<3;k++){ float s = 16.+13.*float(k); vec3 q = p*s, i = floor(q); float r = h(i+float(k)*7.); if(r>.90){ float d = length(fract(q)-.5-.22*(vec3(h(i+1.),h(i+2.),h(i+3.))-.5)); c += vec3(.85,.93,1.)*smoothstep(.30,.0,d)*(1.6+1.4*sin(t*4.+r*90.)); } }
  float f = pow(1.-abs(dot(normalize(vN),vV)),2.2); c += hue(vP.y*.35+t*.15)*f*.9; gl_FragColor = vec4(c,1.); }`;
const rainbow = `uniform float t; varying vec3 vP, vN, vV; ${NOISE} void main(){ vec3 c = pow(hue(vP.y*.30+vP.x*.25-t*.25), vec3(1.6)); gl_FragColor = vec4(c*.85+.06,1.); }`;
export function dressSpecial(root) {
  const u = { t: { value: 0 } };
  root.traverse(o => { if (!o.isMesh) return; const k = o.material.name.split('_')[0];
    if (k === 'galaxy' || k === 'rainbow') o.material = new THREE.ShaderMaterial({ name: o.material.name, uniforms: u, vertexShader: vert, fragmentShader: k === 'galaxy' ? galaxy : rainbow, side: THREE.DoubleSide });
    if (k === 'gloss') { const m = o.material; o.material = new THREE.MeshPhysicalMaterial({ name: m.name, color: m.color, roughness: 0.32, metalness: 0.1, clearcoat: 1, clearcoatRoughness: 0.12 }); } });
  return t => { u.t.value = t; };
}
