// Building blocks for the sets: canvas textures, texture coordinates in studs, and Col, which merges geometry per material.
import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
import { v3, hash } from './util.js';
export const PI = Math.PI;
export function canvasTex(w, h, draw) { const c = document.createElement('canvas'); c.width = w; c.height = h; draw(c.getContext('2d'), w, h); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 8; return t; }
export function studUV(g, k = 1) { g = g.index ? g.toNonIndexed() : g; const p = g.attributes.position, n = g.attributes.normal, uv = new Float32Array(p.count * 2); for (let i = 0; i < p.count; i += 3) { const nx = Math.abs(n.getX(i) + n.getX(i + 1) + n.getX(i + 2)), ny = Math.abs(n.getY(i) + n.getY(i + 1) + n.getY(i + 2)), nz = Math.abs(n.getZ(i) + n.getZ(i + 1) + n.getZ(i + 2)); for (let j = i; j < i + 3; j++) { const x = p.getX(j), y = p.getY(j), z = p.getZ(j); uv.set(ny >= nx && ny >= nz ? [x * k, z * k] : nx > nz ? [z * k, y * k] : [x * k, y * k], j * 2); } } g.setAttribute('uv', new THREE.BufferAttribute(uv, 2)); return g; }
export const rb = (w, h, d, r = 0.15, s = 2) => studUV(new RoundedBoxGeometry(w, h, d, s, Math.min(r, w / 2.01, h / 2.01, d / 2.01))), box = (w, h, d) => studUV(new THREE.BoxGeometry(w, h, d)), cyl = (r, h, s = 12, r2 = r) => new THREE.CylinderGeometry(r2, r, h, s), ball = (r, a = 14, b = 10) => new THREE.SphereGeometry(r, a, b), tor = (R, r, a = 6, b = 24, arc) => new THREE.TorusGeometry(R, r, a, b, arc);
export const tube = (pts, r, seg = 20, rs = 8) => new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts.map(p => v3(...p))), seg, r, rs);
export const arch = (w, h, d) => { const s = new THREE.Shape(); s.moveTo(-w / 2, 0); s.lineTo(w / 2, 0); s.lineTo(w / 2, h - w / 2); s.absarc(0, h - w / 2, w / 2, 0, PI); s.lineTo(-w / 2, 0); return studUV(new THREE.ExtrudeGeometry(s, { depth: d, bevelEnabled: false, curveSegments: 18 }).translate(0, 0, -d / 2)); };
const one = v3(1, 1, 1);
// local frame = at(); a frame can tilt, so every storey of a crooked house leans its own way
export class Col {
  constructor() { this.m = new Map(); this.M = new THREE.Matrix4(); }
  at(x, y, z, ry = 0, rz = 0, rx = 0, s = 1) { this.M.compose(v3(x, y, z), new THREE.Quaternion().setFromEuler(new THREE.Euler(rx, ry, rz, 'YXZ')), v3(s, s, s)); return this; }
  add(mat, g, x = 0, y = 0, z = 0, rx = 0, ry = 0, rz = 0) { g = g.index ? g.toNonIndexed() : g.clone(); for (const k of Object.keys(g.attributes)) if (!['position', 'normal', 'uv'].includes(k)) g.deleteAttribute(k);
    g.applyMatrix4(new THREE.Matrix4().compose(v3(x, y, z), new THREE.Quaternion().setFromEuler(new THREE.Euler(rx, ry, rz)), one)).applyMatrix4(this.M); if (!this.m.has(mat)) this.m.set(mat, []); this.m.get(mat).push(g); return this; }
  build(parent, cast = true) { const G = new THREE.Group(); for (const [mat, gs] of this.m) { const o = new THREE.Mesh(mergeGeometries(gs), mat); o.castShadow = cast && !mat.userData.noCast; o.receiveShadow = true; G.add(o); } parent.add(G); return G; }
}
// a steep roof with a bent tip and rows of shingles. w, d at the eaves, h high; the ridge runs along x
export function roofGeo(w, d, h, bend = 0, seed = 0) { const out = []; const rows = Math.max(5, Math.round(h / 0.75)); for (const s of [1, -1]) for (let r = 0; r < rows; r++) { const u0 = r / rows, u1 = (r + 1.25) / rows, n = Math.max(3, Math.round(w / 1.05)), prof = u => [h * (u + 0.10 * Math.sin(u * PI)), d / 2 * (1 - u) * (1 - 0.16 * Math.sin(u * PI))]; const [ya, za] = prof(u0), [yb, zb] = prof(Math.min(1.04, u1)); const L = Math.hypot(yb - ya, zb - za), a = Math.atan2(yb - ya, za - zb);
      for (let i = 0; i < n; i++) { const k = hash(i + r * 31 + seed * 7, s), ww = w / n, x = -w / 2 + (i + 0.5 + (r % 2 ? 0.25 : -0.25)) * ww, lean = bend * u0 * u0; const g = new THREE.BoxGeometry(ww * 0.95, L, 0.16 + 0.07 * k); g.rotateX(-(PI / 2 - a) * s * 1); g.translate(x + lean, (ya + yb) / 2 + 0.05 + 0.05 * k, s * ((za + zb) / 2 + 0.06)); out.push(studUV(g, 1)); } }
  return mergeGeometries(out); }
export const gable = (w, d, h) => { const s = new THREE.Shape(); s.moveTo(-d / 2, 0); s.quadraticCurveTo(-d * 0.20, h * 0.60, 0, h); s.quadraticCurveTo(d * 0.20, h * 0.60, d / 2, 0); return studUV(new THREE.ExtrudeGeometry(s, { depth: w, bevelEnabled: false, curveSegments: 8 }).translate(0, 0, -w / 2).rotateY(PI / 2)); };
