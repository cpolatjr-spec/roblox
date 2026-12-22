// Level numbers: every digit in the film (over heads, on the dragon's chest, streams, bursts, rain) is one instance of this mesh.
//   put(text, [x, y, z], size, { col, glow, a, rot, spin })   rot = Quaternion (default: faces the camera), a = alpha 0..1
import * as THREE from 'three';

const CH = '0123456789,LV+-?', COLS = 4, CELL = 256;
const ADV = { ',': 0.30, L: 0.50, V: 0.64, 1: 0.44, ' ': 0.24 };
export function buildNumbers(scene, MAX = 5200) {
  const c = document.createElement('canvas'); c.width = c.height = CELL * COLS; const g = c.getContext('2d');
  g.fillStyle = '#000'; g.fillRect(0, 0, c.width, c.height); g.textAlign = 'center'; g.textBaseline = 'alphabetic'; g.lineJoin = 'round'; g.font = '800 212px Poppins, "Arial Black", sans-serif';
  [...CH].forEach((s, i) => { const x = (i % COLS + 0.5) * CELL, y = Math.floor(i / COLS) * CELL + 204; g.strokeStyle = '#0f0'; g.lineWidth = 34; g.strokeText(s, x, y); g.globalCompositeOperation = 'lighter'; g.fillStyle = '#f00'; g.fillText(s, x, y); g.globalCompositeOperation = 'source-over'; });
  const tex = new THREE.CanvasTexture(c); tex.colorSpace = THREE.NoColorSpace; tex.anisotropy = 8; tex.generateMipmaps = true;
  const geo = new THREE.PlaneGeometry(1, 1), A = new THREE.InstancedBufferAttribute(new Float32Array(MAX * 4), 4), C = new THREE.InstancedBufferAttribute(new Float32Array(MAX * 3), 3);   // A: cell x, cell y, alpha, -
  geo.setAttribute('aCell', A); geo.setAttribute('aCol', C);
  const mat = new THREE.ShaderMaterial({ uniforms: { map: { value: tex } }, transparent: true, depthWrite: false, side: THREE.DoubleSide, toneMapped: false,
    vertexShader: 'attribute vec4 aCell; attribute vec3 aCol; varying vec2 u; varying vec3 c; varying float a; varying float y; void main(){ u=vec2((aCell.x+uv.x)/4.,1.-(aCell.y+1.-uv.y)/4.); y=uv.y; c=aCol; a=aCell.z; gl_Position=projectionMatrix*viewMatrix*modelMatrix*instanceMatrix*vec4(position,1.); }',
    fragmentShader: 'uniform sampler2D map; varying vec2 u; varying vec3 c; varying float a; varying float y; void main(){ vec4 t=texture2D(map,u); float f=smoothstep(.3,.7,t.r), o=smoothstep(.3,.7,max(t.g,t.r)); if(o*a<.01) discard; vec3 k=c*(.72+.5*y); gl_FragColor=vec4(mix(vec3(.035,.02,.05),k,f),o*a); }' });
  const mesh = new THREE.InstancedMesh(geo, mat, MAX); mesh.frustumCulled = false; mesh.renderOrder = 6; mesh.castShadow = false; mesh.name = 'numbers'; scene.add(mesh);
  const m = new THREE.Matrix4(), q = new THREE.Quaternion(), q2 = new THREE.Quaternion(), p = new THREE.Vector3(), s = new THREE.Vector3(), r = new THREE.Vector3(), col = new THREE.Color(), Z = new THREE.Vector3(0, 0, 1), cache = {}; let n = 0, cam = q; const eye = new THREE.Vector3();
  const width = t => [...t].reduce((w, x) => w + (ADV[x] ?? 0.60), 0);
  function begin(camera) { n = 0; cam = camera.quaternion; eye.copy(camera.position); }
  function put(text, pos, size, o = {}) { const Q = o.rot || cam; if (o.near) { const dd = Math.hypot(pos[0] - eye.x, pos[1] - eye.y, pos[2] - eye.z); if (dd < o.near) return; o.a = (o.a ?? 1) * Math.min(1, (dd - o.near) / 3); } let W = -width(text) / 2 * size; const k = cache[o.col] || (cache[o.col] = new THREE.Color(o.col || '#ffc83a')); r.set(1, 0, 0).applyQuaternion(Q);
    for (const ch of text) { const a = (ADV[ch] ?? 0.60) * size, i = CH.indexOf(ch); if (i >= 0 && n < MAX) { p.set(...pos).addScaledVector(r, W + a / 2); s.setScalar(size); if (o.spin) q2.copy(Q).multiply(q.setFromAxisAngle(Z, o.spin)); m.compose(p, o.spin ? q2 : Q, s); mesh.setMatrixAt(n, m); A.setXYZW(n, i % COLS, Math.floor(i / COLS), o.a ?? 1, 0); const f = o.glow ?? 1.5; C.setXYZ(n, k.r * f, k.g * f, k.b * f); n++; } W += a; } }
  function end() { mesh.count = Math.max(1, n); mesh.visible = n > 0; mesh.instanceMatrix.needsUpdate = A.needsUpdate = C.needsUpdate = true; }
  return { begin, put, end, mesh, width };
}
