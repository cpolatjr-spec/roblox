// Materials for the sculpted beasts (blender/sculpt.py, build_beasts.py): dressBeast(root) after loading the model.
import * as THREE from 'three';

// Eyeball: veined white, layered iris with fibres, dark rim, slit or round pupil. Returns the colour and the glow map.
export function eyeTextures(color = '#ff3020', { slit = false, glow = 1 } = {}) {
  const N = 1024, m = N / 2, mk = () => { const c = document.createElement('canvas'); c.width = c.height = N; return c; };
  let sd = 11; const R = () => ((sd = (sd * 16807) % 2147483647) / 2147483647);
  const a = mk(), g = a.getContext('2d'), b = mk(), e = b.getContext('2d'), col = new THREE.Color(color), css = (k, w = 0) => `#${col.clone().multiplyScalar(k).lerp(new THREE.Color('#fff'), w).getHexString()}`;
  g.fillStyle = '#a89078'; g.fillRect(0, 0, N, N); e.fillStyle = '#000'; e.fillRect(0, 0, N, N);
  const sh = g.createRadialGradient(m, m, 90, m, m, 330); sh.addColorStop(0, 'rgba(120,40,30,0)'); sh.addColorStop(1, 'rgba(120,40,30,0.75)'); g.fillStyle = sh; g.fillRect(0, 0, N, N);
  g.lineCap = 'round';
  for (let i = 0; i < 70; i++) { let an = R() * 7, r = 330; g.strokeStyle = `rgba(170,30,25,${0.25 + 0.4 * R()})`; g.lineWidth = 1 + 2.5 * R(); g.beginPath(); g.moveTo(m + Math.cos(an) * r, m + Math.sin(an) * r);
    while (r > 190 + 60 * R()) { r -= 14; an += (R() - 0.5) * 0.09; g.lineTo(m + Math.cos(an) * r, m + Math.sin(an) * r); } g.stroke(); }
  const RI = 172;                                                     // iris radius (texture pixels)
  for (const [c, k] of [[g, 1], [e, glow]]) {
    const gr = c.createRadialGradient(m, m, 0, m, m, RI); gr.addColorStop(0, css(0.25 * k)); gr.addColorStop(0.45, css(0.95 * k, 0.06 * k)); gr.addColorStop(0.75, css(0.75 * k)); gr.addColorStop(1, css(0.12 * k));
    c.fillStyle = gr; c.beginPath(); c.arc(m, m, RI, 0, 7); c.fill();
    for (let i = 0; i < 260; i++) { const an = i / 260 * 6.283 + R() * 0.02, r0 = 62 + R() * 18, r1 = 108 + R() * 58; c.strokeStyle = R() < 0.5 ? css(1.1 * k, 0.22 * k) : css(0.2 * k); c.globalAlpha = 0.5; c.lineWidth = 1.5 + R() * 1.5;
      c.beginPath(); c.moveTo(m + Math.cos(an) * r0, m + Math.sin(an) * r0); c.lineTo(m + Math.cos(an) * r1, m + Math.sin(an) * r1); c.stroke(); }
    c.globalAlpha = 1; c.fillStyle = '#050203'; c.beginPath(); c.ellipse(m, m, slit ? 22 : 58, slit ? 124 : 58, 0, 0, 7); c.fill();
  }
  g.strokeStyle = 'rgba(20,5,5,0.9)'; g.lineWidth = 12; g.beginPath(); g.arc(m, m, RI, 0, 7); g.stroke();
  const T = c => { const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.flipY = false; t.anisotropy = 8; return t; };
  return { map: T(a), glow: T(b) };
}

// Hide / horns / teeth / tongue use the baked vertex colours; the colour alpha marks the cracks that glow like embers.
// Returns { ember, eyes, jaw }: ember.value = glow strength (breathe it with the story), jaw.rotation.x > 0 opens the mouth.
export function dressBeast(root, { eye = '#ffa818', emberCol = '#ff5a10', ember = 3 } = {}) {
  const out = { ember: { value: ember }, eyes: [], jaw: null }, col = { value: new THREE.Color(emberCol) };
  root.traverse(o => {
    if (o.name === 'DragonJaw') out.jaw = o;
    if (!o.isMesh) return;
    const n = o.material.name, m = o.material = new THREE.MeshPhysicalMaterial({ name: n, vertexColors: !!o.geometry.attributes.color });
    o.castShadow = o.receiveShadow = true;
    if (n.startsWith('eye')) {
      const t = eyeTextures(eye, { slit: true }); Object.assign(m, { map: t.map, emissiveMap: t.glow, emissiveIntensity: 1.6, roughness: 0.05, clearcoat: 1 }); m.emissive.set('#fff'); out.eyes.push(m); return;
    }
    if (n.startsWith('tooth')) { m.roughness = 0.22; m.clearcoat = 0.6; }
    else if (n.startsWith('horn')) { m.roughness = 0.38; }
    else if (n.startsWith('beast_flesh')) { m.roughness = 0.25; m.clearcoat = 0.8; }
    else {
      m.roughness = 0.46; m.clearcoat = 0.25; m.clearcoatRoughness = 0.35;
      m.onBeforeCompile = sh => { sh.uniforms.uEmber = out.ember; sh.uniforms.uEmberCol = col;
        sh.fragmentShader = sh.fragmentShader.replace('void main() {', 'uniform float uEmber; uniform vec3 uEmberCol;\nvoid main() {')
          .replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\n#ifdef USE_COLOR_ALPHA\n float eb = 1.0 - vColor.a; totalEmissiveRadiance += uEmberCol * uEmber * eb * eb;\n#endif'); };
    }
  });
  return out;
}
