// Glass city domes: fresnel rim + hex lattice + touch ripple + spreading cracks, and a shatter effect.
import * as THREE from 'three';

const VERT = `
  varying vec3 vWorld, vNormal, vLocal;
  void main() {
    vLocal = position;
    vec4 w = modelMatrix * vec4(position, 1.0);
    vWorld = w.xyz;
    vNormal = normalize(mat3(modelMatrix) * normal);
    gl_Position = projectionMatrix * viewMatrix * w;
  }`;

const FRAG = `
  uniform vec3 tint, rim, impact, door;
  uniform float opacity, ripple, crack, hole, radius, pulse, flatMode;
  varying vec3 vWorld, vNormal, vLocal;
  vec2 hash2(vec2 p) { p = vec2(dot(p, vec2(127.1, 311.7)), dot(p, vec2(269.5, 183.3))); return fract(sin(p) * 43758.5453); }
  float hexLine(vec2 uv) {                   // distance to hexagon edges (0 on the edge)
    vec2 r = vec2(1.0, 1.7320508), h = r * 0.5;
    vec2 a = mod(uv, r) - h, b = mod(uv - h, r) - h;
    vec2 g = dot(a, a) < dot(b, b) ? a : b;
    g = abs(g);
    float d = max(dot(g, normalize(r)), g.x);
    return 0.5 - d;
  }
  float voronoiEdge(vec2 p) {
    vec2 i = floor(p), f = fract(p); float d1 = 8.0, d2 = 8.0;
    for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) {
      vec2 o = vec2(x, y), r = o + hash2(i + o) - f; float d = dot(r, r);
      if (d < d1) { d2 = d1; d1 = d; } else if (d < d2) d2 = d;
    }
    return sqrt(d2) - sqrt(d1);
  }
  void main() {
    vec3 V = normalize(cameraPosition - vWorld);
    vec3 N = normalize(vNormal);
    float fres = pow(1.0 - abs(dot(N, V)), 3.0);
    vec3 dir = normalize(vLocal);
    vec2 sph = flatMode > 0.5 ? vLocal.xy * 0.45 : vec2(atan(dir.x, dir.z) * radius * 0.45, asin(clamp(dir.y, -1.0, 1.0)) * radius * 0.45);
    float hx = smoothstep(0.03, 0.0, hexLine(sph));
    float d = distance(vWorld, impact);
    if (d < hole) discard;                                         // shattered region
    if (door.z > 0.0 && length(vWorld.xz - impact.xz) < door.x * 0.5 * door.z && vWorld.y < door.y * door.z && d < 40.0) discard;  // opened doorway
    float ring = ripple > 0.0 ? exp(-pow((d - ripple * 14.0) * 0.9, 2.0)) * max(0.0, 1.0 - ripple * 0.45) : 0.0;
    float cr = 0.0;
    if (crack > 0.0) {
      vec2 cp = flatMode > 0.5 ? vLocal.xy * 0.9 : vec2(atan(dir.x, dir.z), dir.y) * radius * 0.9;
      float e = voronoiEdge(cp + 3.0) ;
      float reach = crack * radius * 0.9;
      cr = smoothstep(0.035, 0.0, e) * smoothstep(reach, reach * 0.6, d) * smoothstep(0.0, 1.5, d);
    }
    float a = opacity + 0.04 + fres * 0.55 + hx * (0.12 + fres * 0.18) + ring * 0.7 + cr * 0.85 + pulse * 0.12;
    vec3 c = tint * 0.6 + rim * (fres * 1.6 + hx * 0.6 + ring * 3.0 + cr * 2.2 + pulse);
    gl_FragColor = vec4(c, clamp(a, 0.0, 1.0));
    #include <tonemapping_fragment>
    #include <colorspace_fragment>
  }`;

export function makeDome({ radius = 48, tint = '#9fd8ff', rim = '#8fe6ff', opacity = 0.05, geometry = null } = {}) {
  const mat = new THREE.ShaderMaterial({
    vertexShader: VERT, fragmentShader: FRAG, transparent: true, depthWrite: false, side: THREE.DoubleSide,
    uniforms: {
      tint: { value: new THREE.Color(tint) }, rim: { value: new THREE.Color(rim) }, impact: { value: new THREE.Vector3(0, -999, 0) },
      opacity: { value: opacity }, ripple: { value: 0 }, crack: { value: 0 }, hole: { value: 0 }, radius: { value: radius }, pulse: { value: 0 },
      flatMode: { value: 0 }, door: { value: new THREE.Vector3(0, 0, 0) },
    },
  });
  const mesh = new THREE.Mesh(geometry || new THREE.SphereGeometry(radius, 128, 48, 0, Math.PI * 2, 0, Math.PI / 2), mat);
  if (geometry) mat.uniforms.flatMode.value = 1;
  mesh.renderOrder = 10;
  mesh.userData.fx = true;
  return mesh;
}

// Shards: every triangle of a coarse hemisphere becomes a flying piece, animated in the vertex shader.
export function makeShards(radius, rim = '#8fe6ff', geometry = null) {
  const src = (geometry || new THREE.SphereGeometry(radius, 56, 20, 0, Math.PI * 2, 0, Math.PI / 2)).toNonIndexed();
  const p = src.attributes.position, n = p.count;
  const center = new Float32Array(n * 3), seed = new Float32Array(n);
  for (let i = 0; i < n; i += 3) {
    const cx = (p.getX(i) + p.getX(i + 1) + p.getX(i + 2)) / 3, cy = (p.getY(i) + p.getY(i + 1) + p.getY(i + 2)) / 3, cz = (p.getZ(i) + p.getZ(i + 1) + p.getZ(i + 2)) / 3;
    const r = Math.random();
    for (let k = 0; k < 3; k++) { center.set([cx, cy, cz], (i + k) * 3); seed[i + k] = r; }
  }
  src.setAttribute('center', new THREE.BufferAttribute(center, 3));
  src.setAttribute('seed', new THREE.BufferAttribute(seed, 1));
  const mat = new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, side: THREE.DoubleSide,
    uniforms: { t: { value: -1 }, impactLocal: { value: new THREE.Vector3() }, rim: { value: new THREE.Color(rim) }, speed: { value: 30 },
                push: { value: new THREE.Vector3() }, radial: { value: geometry ? 0 : 1 } },
    vertexShader: `
      attribute vec3 center; attribute float seed;
      uniform float t, speed, radial; uniform vec3 impactLocal, push;
      varying float vA, vF;
      mat3 rot(vec3 a, float ang) { a = normalize(a); float s = sin(ang), c = cos(ang), o = 1.0 - c;
        return mat3(o*a.x*a.x+c, o*a.x*a.y+a.z*s, o*a.z*a.x-a.y*s, o*a.x*a.y-a.z*s, o*a.y*a.y+c, o*a.y*a.z+a.x*s, o*a.z*a.x+a.y*s, o*a.y*a.z-a.x*s, o*a.z*a.z+c); }
      void main() {
        float dist = distance(center, impactLocal);
        float lt = t - dist / speed;                    // the break travels outward from the touch
        vec3 local = position - center;
        vec3 pos = position;
        vA = 0.0;
        if (lt > 0.0) {
          vec3 outward = normalize(center - impactLocal + (radial > 0.5 ? normalize(center) : push) * 6.0);
          float sp = (9.0 + seed * 10.0) * (1.0 + 18.0 / (dist + 6.0));
          vec3 vel = outward * sp + vec3(0.0, 4.0 + seed * 6.0, 0.0);
          local = rot(vec3(seed, 1.0 - seed, 0.5), lt * (2.0 + seed * 6.0)) * local * (1.0 - min(1.0, lt * 0.25));
          pos = center + vel * lt + vec3(0.0, -14.0, 0.0) * lt * lt + local;
          vA = clamp(1.0 - lt * 0.45, 0.0, 1.0);
        }
        vec4 mv = modelViewMatrix * vec4(pos, 1.0);
        vF = abs(normalize(normalMatrix * normal).z);
        gl_Position = projectionMatrix * mv;
      }`,
    fragmentShader: `
      uniform vec3 rim; varying float vA, vF;
      void main() {
        if (vA <= 0.001) discard;
        float f = pow(1.0 - vF, 2.0);
        gl_FragColor = vec4(rim * (0.6 + 2.5 * f), vA * (0.35 + 0.5 * f));
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }`,
  });
  const mesh = new THREE.Mesh(src, mat);
  mesh.frustumCulled = false;
  mesh.renderOrder = 11;
  mesh.userData.fx = true;
  return mesh;
}

// Expanding glowing ring on the ground when a dome slams down.
export function makeShockwave(color = '#c77dff') {
  const m = new THREE.Mesh(new THREE.TorusGeometry(1, 0.06, 8, 96), new THREE.MeshBasicMaterial({ color: new THREE.Color(color).multiplyScalar(4), transparent: true, depthWrite: false }));
  m.rotation.x = Math.PI / 2;
  m.userData.fx = true;
  return m;
}
