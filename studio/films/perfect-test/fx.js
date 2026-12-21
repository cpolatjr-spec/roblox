// Props and effects of "The Perfect Test": hand props (pencil, pencil stub, red pen, stamp, flashlight, book, the opened
// answer key, the hero's test paper), the test paper on the hero's desk with all its states, the flying pencil halves,
// the "words stuck to my face" note, the badge plate on Grimsby's jacket, confetti and floating 100s.
import * as THREE from 'three';
import { canvasTex, wbox } from './world.js';
import { rnd, lerp, clamp01, ramp, ease, HERO_D, DESK_Y } from './util.js';

const PI = Math.PI;
const FONT = (wt, px, fam = 'Poppins, "Arial Black", sans-serif') => `${wt} ${px}px ${fam}`;
const HAND = '"Comic Sans MS", "Segoe Print", "Bradley Hand", cursive';

// the test paper: 512 x 660 canvas; mode decides what is drawn
function drawPaper(g, mode, p = 1) {
  const W = 512, H = 660;
  g.fillStyle = '#fbf8ef'; g.fillRect(0, 0, W, H);
  g.strokeStyle = '#c8d8f0'; g.lineWidth = 2; for (let y = 120; y < H; y += 34) { g.beginPath(); g.moveTo(20, y); g.lineTo(W - 20, y); g.stroke(); }
  g.strokeStyle = '#f0a0a0'; g.beginPath(); g.moveTo(70, 0); g.lineTo(70, H); g.stroke();
  g.fillStyle = '#1a1a2a'; g.textAlign = 'left'; g.textBaseline = 'alphabetic';
  if (mode === 'zero') { g.fillStyle = '#d01818'; g.save(); g.translate(256, 330); g.rotate(-0.2); g.font = FONT(800, 300, HAND); g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText('0', 0, 0); g.lineWidth = 14; g.strokeStyle = '#d01818'; g.beginPath(); g.ellipse(0, 0, 170, 200, 0, 0, PI * 2); g.stroke(); g.restore(); return; }
  if (mode === 'key') {
    g.font = FONT(800, 34); g.fillText('ANSWER KEY', 90, 70); g.font = FONT(600, 18); g.fillText('GREYSTONE FINAL TEST', 92, 100);
    for (let k = 0; k < 15; k++) { const y = 150 + k * 34; g.font = FONT(600, 20); g.fillStyle = '#1a1a2a'; g.fillText(`${86 + k}.`, 80, y); g.font = FONT(700, 22, HAND); g.fillText(['B', 'TRUE', '144', 'C', 'PARIS', '7', 'A', 'OXYGEN', '1066', 'D', '12', 'B', 'FALSE', '9', 'ALL OF THEM'][k], 140, y);
      if (p > k / 15) { g.strokeStyle = '#18a038'; g.lineWidth = 6; g.beginPath(); g.moveTo(380, y - 10); g.lineTo(396, y + 2); g.lineTo(430, y - 24); g.stroke(); } }
    if (p >= 1) { g.save(); g.translate(256, 380); g.rotate(-0.25); g.strokeStyle = '#18a038'; g.lineWidth = 10; g.strokeRect(-200, -60, 400, 120); g.fillStyle = '#18a038'; g.font = FONT(800, 72); g.textAlign = 'center'; g.fillText('MATCH', 0, 26); g.restore(); }
    return;
  }
  g.font = FONT(800, 30); g.fillText('FINAL TEST', 90, 60); g.font = FONT(600, 17); g.fillText('Name:', 92, 96); g.font = FONT(700, 24, HAND); g.fillStyle = '#2a2a6a'; g.fillText('New Kid', 160, 96);
  const qStart = mode === 'q100' || mode === 'all' || mode === '99' || mode === '100' ? 86 : 1;
  const nAns = mode === 'test' ? Math.floor(p * 15) : 15;
  for (let k = 0; k < 15; k++) {
    const y = 150 + k * 34, q = qStart + k;
    if (mode === 'q100' || mode === 'all' || mode === '99' || mode === '100') { if (k > 13) break; }
    g.fillStyle = '#1a1a2a'; g.font = FONT(600, 18); g.fillText(`${q}. ${['7 x 8 =', 'Capital of France?', 'H2O is...', 'Spell "necessary"', '1066 was...', 'Square root of 81', 'Largest planet?', '12 x 12 ='][k % 8]}`, 80, y);
    if (k < nAns) { g.fillStyle = '#2a2a6a'; g.font = FONT(700, 22, HAND); g.fillText(['56', 'Paris', 'water', 'necessary', 'Hastings', '9', 'Jupiter', '144'][k % 8], 330, y); }
  }
  if (mode === 'q100' || mode === 'all' || mode === '99' || mode === '100') {
    const y = 150 + 14 * 34 - 6;
    g.fillStyle = '#fff3b0'; g.fillRect(74, y - 30, 420, 76);
    g.fillStyle = '#1a1a2a'; g.font = FONT(800, 19); g.fillText('100. How many questions on this', 80, y - 6); g.fillText('test did you get right?', 106, y + 18);
    if (mode !== 'q100') { g.fillStyle = '#2a2a6a'; g.font = FONT(800, 30, HAND); g.fillText('ALL OF THEM', 220, y + 46); }
  }
  if (mode === '98' || mode === 'again') {
    g.strokeStyle = '#d01818'; g.lineWidth = 5;
    for (const k of [3, 11]) { const y = 150 + k * 34; g.beginPath(); g.moveTo(320, y - 18); g.lineTo(460, y + 4); g.moveTo(460, y - 18); g.lineTo(320, y + 4); g.stroke(); }
    for (const k of [0, 1, 2, 4, 5, 6, 7, 8]) { const y = 150 + k * 34; g.beginPath(); g.moveTo(462, y - 8); g.lineTo(472, y + 2); g.lineTo(492, y - 20); g.stroke(); }
    g.save(); g.translate(400, 74); g.rotate(-0.15); g.lineWidth = 7; g.beginPath(); g.ellipse(0, 0, 84, 54, 0, 0, PI * 2); g.stroke(); g.fillStyle = '#d01818'; g.font = FONT(800, 66, HAND); g.textAlign = 'center'; g.fillText('98', 0, 24); g.restore();
    g.fillStyle = 'rgba(208,24,24,0.8)'; g.font = FONT(700, 22, HAND); g.fillText('So close.', 300, 640);
  }
  if (mode === 'again') {
    g.save(); g.translate(256, 300); g.rotate(-0.22); g.globalAlpha = 0.88; g.strokeStyle = '#c80a14'; g.lineWidth = 12; g.strokeRect(-220, -78, 440, 156); g.lineWidth = 4; g.strokeRect(-204, -62, 408, 124);
    g.fillStyle = '#c80a14'; g.font = FONT(800, 110); g.textAlign = 'center'; g.fillText('AGAIN', 0, 38); g.restore();
  }
  if (mode === '99') {
    g.strokeStyle = '#d01818'; g.lineWidth = 6; const y = 150 + 13 * 34 + 40; g.beginPath(); g.moveTo(200, y - 40); g.lineTo(480, y + 10); g.moveTo(480, y - 40); g.lineTo(200, y + 10); g.stroke();
    g.save(); g.translate(400, 74); g.rotate(-0.12); g.lineWidth = 7; g.beginPath(); g.ellipse(0, 0, 84, 54, 0, 0, PI * 2); g.stroke(); g.fillStyle = '#d01818'; g.font = FONT(800, 66, HAND); g.textAlign = 'center'; g.fillText('99', 0, 24); g.restore();
  }
  if (mode === '100') {
    g.save(); g.translate(390, 80); g.rotate(-0.12); g.fillStyle = '#18a038'; g.strokeStyle = '#18a038'; g.lineWidth = 8; g.beginPath(); g.ellipse(0, 0, 100, 60, 0, 0, PI * 2); g.stroke(); g.font = FONT(800, 72, HAND); g.textAlign = 'center'; g.fillText('100', 0, 26); g.restore();
    g.fillStyle = '#e8b818'; g.beginPath(); for (let k = 0; k < 10; k++) { const a = k / 10 * PI * 2 - PI / 2, r = k % 2 ? 22 : 50; g.lineTo(120 + Math.cos(a) * r, 600 + Math.sin(a) * r); } g.fill();
  }
}

export function buildFx({ scene, world, tm, std, glowTex }) {
  const G = new THREE.Group(); scene.add(G);
  const mesh = (g, m, parent = G, x = 0, y = 0, z = 0) => { const o = new THREE.Mesh(g, m); o.position.set(x, y, z); o.castShadow = true; parent.add(o); return o; };
  const R = rnd(5);

  // ---- paper canvases, one per mode, drawn lazily ----
  const paperTex = {};
  const paperT = (mode, p = 1) => { const key = mode + (mode === 'test' || mode === 'key' ? Math.round(p * 15) : ''); if (!paperTex[key]) paperTex[key] = canvasTex(512, 660, g => drawPaper(g, mode, p)); return paperTex[key]; };
  const paperM = () => new THREE.MeshStandardMaterial({ roughness: 0.85, side: THREE.DoubleSide });
  // the paper on the hero's desk
  const deskPaper = mesh(new THREE.PlaneGeometry(1.75, 2.25).rotateX(-PI / 2), paperM(), G, HERO_D[0] - 0.2, DESK_Y + 0.14, HERO_D[1] + 0.2); deskPaper.castShadow = false; deskPaper.receiveShadow = true;
  // a stack of other papers on the other desks (exam in progress)
  const deskSheets = new THREE.Group(); G.add(deskSheets);
  for (const [x, z] of world.deskAt) { if (x === HERO_D[0] && z === HERO_D[1]) continue; const s = mesh(new THREE.PlaneGeometry(1.7, 2.2).rotateX(-PI / 2), new THREE.MeshStandardMaterial({ map: paperT('test', 0.5 + R() * 0.4), roughness: 0.9 }), deskSheets, x + (R() - 0.5) * 0.3, DESK_Y + 0.14, z + 0.2); s.rotation.y = (R() - 0.5) * 0.3; s.castShadow = false; }

  // ---- hand props ----
  const yellow = std('#f2c030', { roughness: 0.5 }), pink = std('#f08a9a'), lead = std('#2a2a2a'), wood = std('#e8c890');
  function pencil(len = 1.5) { const p = new THREE.Group(); mesh(new THREE.CylinderGeometry(0.07, 0.07, len, 6), yellow, p, 0, 0, 0); mesh(new THREE.ConeGeometry(0.07, 0.22, 6).rotateX(PI), wood, p, 0, -len / 2 - 0.11, 0); mesh(new THREE.ConeGeometry(0.025, 0.07, 6).rotateX(PI), lead, p, 0, -len / 2 - 0.2, 0);
    mesh(new THREE.CylinderGeometry(0.075, 0.075, 0.12, 6), std('#b0b0b8', { metalness: 0.8, roughness: 0.3 }), p, 0, len / 2 + 0.06, 0); mesh(new THREE.CylinderGeometry(0.07, 0.07, 0.12, 6), pink, p, 0, len / 2 + 0.17, 0); return p; }
  const props = {
    pencil: () => { const p = new THREE.Group(); const k = pencil(1.6); k.rotation.x = PI / 2 - 0.3; k.position.set(0, -0.1, 0.4); p.add(k); return p; },
    stub: () => { const p = new THREE.Group(); const k = pencil(0.6); k.rotation.x = PI / 2 - 0.3; k.position.set(0, -0.1, 0.3); p.add(k); return p; },
    redpen: () => { const p = new THREE.Group(); const k = new THREE.Group(); mesh(new THREE.CylinderGeometry(0.07, 0.07, 1.3, 8), std('#e0141c', { roughness: 0.3 }), k); mesh(new THREE.ConeGeometry(0.07, 0.25, 8).rotateX(PI), std('#e0e0e0', { metalness: 0.8 }), k, 0, -0.77, 0); k.rotation.x = PI / 2 - 0.3; k.position.set(0, -0.1, 0.35); p.add(k); return p; },
    stamp: () => { const p = new THREE.Group(); mesh(new THREE.CylinderGeometry(0.22, 0.28, 0.9, 12), std('#5a3a22'), p, 0, -0.1, 0); mesh(new THREE.SphereGeometry(0.32, 12, 8), std('#5a3a22'), p, 0, 0.4, 0); mesh(wbox(0.9, 0.18, 0.6), std('#2a2a2a'), p, 0, -0.62, 0); mesh(wbox(0.85, 0.06, 0.55), std('#c80a14'), p, 0, -0.74, 0); return p; },
    flashlight: () => { const p = new THREE.Group(); const k = new THREE.Group(); k.rotation.x = PI / 2; k.position.set(0, -0.2, 0.3); p.add(k);
      mesh(new THREE.CylinderGeometry(0.16, 0.16, 1.2, 12), std('#2a2a30', { metalness: 0.6, roughness: 0.4 }), k, 0, 0, 0); mesh(new THREE.CylinderGeometry(0.26, 0.16, 0.35, 14), std('#2a2a30', { metalness: 0.6 }), k, 0, -0.75, 0);
      mesh(new THREE.CircleGeometry(0.24, 14).rotateX(PI / 2), new THREE.MeshBasicMaterial({ color: '#fff6d8', toneMapped: false }), k, 0, -0.93, 0);
      const sl = new THREE.SpotLight('#fff0c8', 260, 60, 0.42, 0.5, 1.3); sl.position.set(0, -0.95, 0); const tg = new THREE.Object3D(); tg.position.set(0, -10, 0); k.add(sl, tg); sl.target = tg; sl.castShadow = true; sl.shadow.mapSize.set(1024, 1024); sl.shadow.bias = -0.001;
      const cone = new THREE.Mesh(new THREE.ConeGeometry(2.6, 12, 24, 1, true).translate(0, -6, 0), new THREE.MeshBasicMaterial({ color: '#fff0c0', transparent: true, opacity: 0.07, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide })); cone.rotation.x = 0; cone.position.y = -0.95; k.add(cone);
      const sp = new THREE.Sprite(new THREE.SpriteMaterial({ map: glowTex, color: '#fff0c8', transparent: true, opacity: 0.8, depthWrite: false, blending: THREE.AdditiveBlending })); sp.scale.setScalar(1.4); sp.position.y = -0.98; k.add(sp); return p; },
    book: () => { const p = new THREE.Group(); const b = mesh(wbox(1.4, 0.35, 1.9), std('#2a4a8a'), p, 0, -0.2, 0.3); mesh(wbox(1.3, 0.3, 1.8), std('#f4efe0'), p, 0.05, -0.2, 0.3); return p; },
    books: () => { const p = new THREE.Group(); for (let k = 0; k < 5; k++) { const b = mesh(wbox(1.4, 0.3, 1.9), std(['#8a2a2a', '#2a6a3a', '#8a6a2a', '#5a2a6a', '#2a4a8a'][k]), p, (k % 2) * 0.1, -0.1 + k * 0.32, 0.6); b.rotation.y = (k - 2) * 0.1; } return p; },
    key: () => { const p = new THREE.Group(); const k = new THREE.Group(); k.position.set(0, -0.15, 0.8); k.rotation.x = -0.1; p.add(k);
      const pm = paperM(); pm.map = paperT('key', 1); const sheet = mesh(new THREE.PlaneGeometry(2.0, 2.6), pm, k, 0, 0, 0); sheet.rotation.set(-PI / 2, 0, PI); p.userData.km = pm; return p; },
    paper: () => { const p = new THREE.Group(); const pm = paperM(); pm.map = paperT('99'); const s = mesh(new THREE.PlaneGeometry(1.8, 2.3), pm, p, 0, -0.1, 0.9); s.rotation.set(-PI / 2 + 0.2, 0, 0); p.userData.m = pm; return p; },
    folder: () => { const p = new THREE.Group(); mesh(wbox(2.0, 2.6, 0.12), std('#8a1018'), p, 0, -0.2, 0.5); return p; },
  };

  // ---- the snapped pencil halves ----
  const halves = [pencil(0.8), pencil(0.8)]; halves.forEach(h => G.add(h));
  // ---- the note stuck on the face (child of the hero's head bone, placed by the engine) ----
  const noteT = canvasTex(256, 160, (g) => { g.fillStyle = '#fbf6e4'; g.fillRect(0, 0, 256, 160); g.fillStyle = '#1a1a2a'; g.font = FONT(700, 30, 'Georgia, serif'); g.textAlign = 'center';
    g.save(); g.scale(-1, 1); g.fillText('HISTORY', -128, 60); g.fillText('1066  1492', -128, 110); g.restore(); });
  const faceNote = new THREE.Mesh(new THREE.PlaneGeometry(0.75, 0.48), new THREE.MeshStandardMaterial({ map: noteT, roughness: 0.9, side: THREE.DoubleSide, polygonOffset: true, polygonOffsetFactor: -4 }));
  // ---- the badge plate (child of Grimsby's torso bone) ----
  const badgeT = canvasTex(256, 128, (g) => { const gr = g.createLinearGradient(0, 0, 0, 128); gr.addColorStop(0, '#f0d080'); gr.addColorStop(1, '#a07020'); g.fillStyle = gr; g.fillRect(0, 0, 256, 128);
    g.strokeStyle = '#6a4a10'; g.lineWidth = 6; g.strokeRect(6, 6, 244, 116); g.fillStyle = '#3a2808'; g.textAlign = 'center'; g.font = FONT(800, 34); g.fillText('STUDENT', 128, 54); g.font = FONT(800, 40); g.fillText('No. 1', 128, 102); });
  const badge = new THREE.Mesh(new THREE.PlaneGeometry(0.34, 0.17), new THREE.MeshStandardMaterial({ map: badgeT, metalness: 0.6, roughness: 0.3, emissive: '#3a2a08', emissiveMap: badgeT, emissiveIntensity: 0.6, polygonOffset: true, polygonOffsetFactor: -4 }));
  // ---- confetti and floating gold 100s ----
  const CN = 400, conf = new THREE.InstancedMesh(new THREE.PlaneGeometry(0.25, 0.4), new THREE.MeshBasicMaterial({ side: THREE.DoubleSide, toneMapped: true }), CN); conf.frustumCulled = false; G.add(conf);
  const confD = []; const cols = ['#ff4a5a', '#ffd23f', '#4dff7a', '#7fe9ff', '#ff8ad8', '#ffffff'].map(c => new THREE.Color(c));
  for (let k = 0; k < CN; k++) { confD.push({ x: (R() - 0.5) * 40, z: (R() - 0.5) * 34, y0: 18 + R() * 10, v: 1.5 + R() * 2.5, sp: R() * 6, ph: R() * 6 }); conf.setColorAt(k, cols[k % cols.length]); }
  const m4 = new THREE.Matrix4(), q = new THREE.Quaternion(), e = new THREE.Euler(), sc = new THREE.Vector3(1, 1, 1), ps = new THREE.Vector3();
  const goldT = canvasTex(256, 128, (g) => { g.fillStyle = '#ffd23f'; g.strokeStyle = '#7a4a00'; g.lineWidth = 10; g.font = FONT(800, 110); g.textAlign = 'center'; g.textBaseline = 'middle'; g.strokeText('100', 128, 68); g.fillText('100', 128, 68); });
  const hundreds = []; for (let k = 0; k < 10; k++) { const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: goldT, transparent: true, depthWrite: false })); s.scale.set(3, 1.5, 1); G.add(s); hundreds.push(s); }

  function update(t, S, { actors, origin }) {
    // desk paper
    deskPaper.visible = !!S.paper && S.set === 'class'; if (S.paper) { const pm = deskPaper.material; const tx = paperT(S.paper, S.paperP ?? 1); if (pm.map !== tx) { pm.map = tx; pm.needsUpdate = true; } }
    deskSheets.visible = S.set === 'class' && (S.sheets || S.zeros);
    const zt = S.zeros ? paperT('zero') : null; deskSheets.children.forEach((c, i) => { if (!c.userData.m0) c.userData.m0 = c.material.map; const want = zt || c.userData.m0; if (c.material.map !== want) { c.material.map = want; c.material.needsUpdate = true; } });
    // snapped halves fly from the hero's hand
    halves.forEach((h, i) => { h.visible = S.snap != null && t > S.snap && t < S.snap + 1.4 && S.set === 'class'; if (!h.visible) return; const k = t - S.snap, o = S.snapAt;
      h.position.set(o.x + (i ? 1 : -1) * k * 2.2, o.y + k * 3.2 - k * k * 6, o.z + k * 1.2); h.rotation.set(k * 9 * (i ? 1 : -1), k * 4, k * 7); });
    // confetti
    conf.visible = S.confetti != null && t > S.confetti && S.set === S.confettiSet;
    if (conf.visible) { const k0 = t - S.confetti; for (let k = 0; k < CN; k++) { const d = confD[k]; const y = d.y0 - k0 * d.v; ps.set(S.confettiAt[0] + d.x + Math.sin(k0 * 2 + d.ph) * 0.8, y < 0.05 ? 0.05 : y, S.confettiAt[2] + d.z); e.set(k0 * d.sp, k0 * d.sp * 0.7, d.ph); q.setFromEuler(e); m4.compose(ps, q, sc); conf.setMatrixAt(k, m4); } conf.instanceMatrix.needsUpdate = true; }
    hundreds.forEach((s, i) => { s.visible = !!S.hundreds && S.set === S.hundreds.set; if (!s.visible) return; const k0 = t - S.hundreds.t0 - i * 0.35; s.visible = k0 > 0; const c = S.hundreds.at;
      s.position.set(c[0] + Math.sin(i * 2.4) * 8, c[1] + k0 * 2.2, c[2] + Math.cos(i * 2.4) * 5); s.material.opacity = clamp01(1 - k0 / 4) * clamp01(k0 * 4); const sc2 = 1 + Math.sin(k0 * 6) * 0.05; s.scale.set(3 * sc2, 1.5 * sc2, 1); });
  }

  return { group: G, update, props, deskPaper, paperT, faceNote, badge, halves };
}
