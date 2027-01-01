// 2D face decals drawn on a canvas, swapped per expression.
// The decal covers ~1.06 x 0.98 studs of the head front; canvas is 512 x 512 with transparency.
import * as THREE from 'three';
const iris = () => {};

const INK = '#17171a', PI2 = Math.PI * 2;

// an eye with a magic iris; the outline and the white spark stay ours (o.iris = which one, see irises.js)
function magicEye(g, x, y, kind, o) {
  const dark = o.iris === 'moon', s = x < 256 ? 1 : -1; g.save();
  const shape = () => { g.beginPath(); if (kind === 'wide') g.ellipse(x, y, 45, 52, 0, 0, 7); else if (kind === 'open') g.ellipse(x, y, 41, 51, 0, 0, 7); else { g.moveTo(x - 46, y - 18 * s); g.lineTo(x + 46, y + 18 * s); g.quadraticCurveTo(x + 12, y + 54, x - 46, y + 14 - 16 * s); g.closePath(); } };
  shape(); g.fillStyle = dark ? '#2a060c' : o.iris === 'sun' ? '#ffe9a0' : '#fff'; g.fill(); g.clip();
  const r = kind === 'wide' ? 25 : kind === 'open' ? 41 : 28; g.translate(x + (kind === 'wide' ? 4 * s : 0), y + (kind === 'open' || kind === 'wide' ? 2 : 13)); g.scale(r / 118, (kind === 'open' ? 51 : r) / 118); iris(g, o.iris); g.restore();
  g.strokeStyle = INK; g.lineWidth = kind === 'open' ? 11 : 9; shape(); g.stroke();
  if (kind === 'open' || kind === 'wide') { g.fillStyle = '#fff'; g.beginPath(); g.ellipse(x - 10, y - 17, 8, 11, 0, 0, 7); g.fill(); }
  if (kind === 'wide') { g.lineWidth = 9; g.beginPath(); g.arc(x, y - 34, 46, 1.2 * Math.PI, 1.8 * Math.PI); g.stroke(); }
}

function eyes(g, kind, o) {
  const L = [190, 215], R = [322, 215];
  g.lineCap = 'round'; g.lineJoin = 'round';
  if (o.iris && ['open', 'wide', 'narrow', 'evil'].includes(kind)) { magicEye(g, ...L, kind, o); magicEye(g, ...R, kind, o); kind = 'done'; }
  for (const [x, y] of [L, R]) {
    if (kind === 'open') {
      g.fillStyle = INK; g.beginPath(); g.ellipse(x, y, 22, 36, 0, 0, 7); g.fill();
      g.fillStyle = '#fff'; g.beginPath(); g.ellipse(x - 7, y - 14, 7, 10, 0, 0, 7); g.fill();
    } else if (kind === 'stare') {           // the passengers: wide, washed out, never blinking
      g.fillStyle = '#dfe6ea'; g.strokeStyle = INK; g.lineWidth = 9;
      g.beginPath(); g.ellipse(x, y, 38, 42, 0, 0, 7); g.fill(); g.stroke();
      g.fillStyle = '#7f98a6'; g.beginPath(); g.arc(x, y, 20, 0, 7); g.fill();
      g.fillStyle = INK; g.beginPath(); g.arc(x, y, 9, 0, 7); g.fill();
      g.strokeStyle = 'rgba(60,60,90,0.55)'; g.lineWidth = 8; g.beginPath(); g.arc(x, y + 14, 46, 0.22 * Math.PI, 0.78 * Math.PI); g.stroke();
    } else if (kind === 'shut') {            // a blink
      g.strokeStyle = INK; g.lineWidth = 13; g.beginPath(); g.moveTo(x - 28, y + 6); g.quadraticCurveTo(x, y + 16, x + 28, y + 6); g.stroke();
    } else if (kind === 'closed') {          // content, closed: lashes curving down
      g.strokeStyle = INK; g.lineWidth = 15;
      g.beginPath(); g.arc(x, y - 6, 32, 0.15 * Math.PI, 0.85 * Math.PI); g.stroke();
      g.lineWidth = 7;
      g.beginPath(); g.moveTo(x + (x < 256 ? -30 : 30), y + 4); g.lineTo(x + (x < 256 ? -42 : 42), y - 4); g.stroke();
    } else if (kind === 'wide') {            // shocked
      g.fillStyle = '#fff'; g.strokeStyle = INK; g.lineWidth = 9;
      g.beginPath(); g.ellipse(x, y, 40, 48, 0, 0, 7); g.fill(); g.stroke();
      g.fillStyle = INK; g.beginPath(); g.arc(x + (x < 256 ? 6 : -6), y + 4, 13, 0, 7); g.fill();
      g.lineWidth = 9; g.beginPath(); g.arc(x, y - 30, 44, 1.2 * Math.PI, 1.8 * Math.PI); g.stroke(); // raised brow
    } else if (kind === 'stars') {           // starry-eyed
      g.fillStyle = '#ffd23f'; g.strokeStyle = INK; g.lineWidth = 7;
      g.beginPath();
      for (let i = 0; i < 10; i++) {
        const a = -Math.PI / 2 + i * Math.PI / 5, r = i % 2 ? 19 : 46;
        g.lineTo(x + Math.cos(a) * r, y + Math.sin(a) * r);
      }
      g.closePath(); g.fill(); g.stroke();
    }
  }
  if (kind === 'evil' || kind === 'narrow') {
    for (const [x, y] of [L, R]) {
      const s = x < 256 ? 1 : -1;
      g.fillStyle = kind === 'evil' ? '#ff2a2a' : '#fff';
      g.strokeStyle = INK; g.lineWidth = 8;
      g.beginPath();                                   // angled almond: flat-ish top slanting to the nose
      g.moveTo(x - 40, y - 14 * s); g.lineTo(x + 40, y + 14 * s);
      g.quadraticCurveTo(x + 10, y + 46, x - 40, y + 10 - 14 * s);
      g.closePath(); g.fill(); g.stroke();
      g.fillStyle = kind === 'evil' ? '#2a0000' : INK;
      g.beginPath(); g.arc(x + 4 * s, y + 14, kind === 'evil' ? 9 : 13, 0, 7); g.fill();
    }
  }
  if (kind === 'silly') {                               // one big eye, one squeezed shut
    g.fillStyle = INK; g.beginPath(); g.ellipse(L[0] + 8, L[1] - 4, 30, 48, 0, 0, 7); g.fill();
    g.fillStyle = '#fff'; g.beginPath(); g.ellipse(L[0] + 14, L[1] - 22, 10, 14, 0, 0, 7); g.fill();
    g.strokeStyle = INK; g.lineWidth = 15; g.beginPath(); g.moveTo(R[0] + 32, R[1] - 24); g.lineTo(R[0] - 22, R[1] + 2); g.lineTo(R[0] + 32, R[1] + 26); g.stroke();
    g.lineWidth = 12; g.beginPath(); g.moveTo(L[0] - 26, L[1] - 78); g.quadraticCurveTo(L[0] + 6, L[1] - 96, L[0] + 38, L[1] - 74); g.stroke();
  }
  if (kind === 'laugh') {                               // squeezed shut ^ ^
    g.strokeStyle = INK; g.lineWidth = 14;
    for (const [x, y] of [L, R]) { g.beginPath(); g.moveTo(x - 32, y + 14); g.lineTo(x, y - 14); g.lineTo(x + 32, y + 14); g.stroke(); }
  }
  if (o.brows === 'angry' || o.brows === 'worried') {
    g.strokeStyle = INK; g.lineWidth = 13; g.lineCap = 'round';
    for (const [x, y] of [L, R]) {
      const s = x < 256 ? 1 : -1, d = o.brows === 'angry' ? 1 : -1;
      g.beginPath(); g.moveTo(x - 38 * s, y - 62 - 12 * d); g.lineTo(x + 30 * s, y - 50 + 14 * d); g.stroke();
    }
  }
  if (o.brows === 'proud') {
    g.strokeStyle = INK; g.lineWidth = 9;
    for (const [x, y] of [L, R]) { g.beginPath(); g.moveTo(x - 28, y - 58 + (x < 256 ? 4 : -4)); g.lineTo(x + 28, y - 58 + (x < 256 ? -4 : 4)); g.stroke(); }
  }
}

function mouth(g, kind) {
  const x = 256, y = 345;
  g.lineCap = 'round'; g.lineJoin = 'round'; g.strokeStyle = INK;
  if (kind === 'smile') {
    g.lineWidth = 11; g.beginPath(); g.arc(x, y - 40, 48, 0.2 * Math.PI, 0.8 * Math.PI); g.stroke();
  } else if (kind === 'smirk') {
    g.lineWidth = 14; g.beginPath(); g.moveTo(x - 46, y - 2); g.quadraticCurveTo(x + 10, y + 14, x + 52, y - 18); g.stroke();
  } else if (kind === 'grin' || kind === 'O') {
    const tall = kind === 'O';
    g.save();
    g.beginPath();
    if (tall) g.ellipse(x, y + 8, 34, 52, 0, 0, 7);
    else { g.moveTo(x - 68, y - 22); g.quadraticCurveTo(x, y - 8, x + 68, y - 22); g.quadraticCurveTo(x + 58, y + 62, x, y + 64); g.quadraticCurveTo(x - 58, y + 62, x - 68, y - 22); }
    g.fillStyle = '#2a0f12'; g.fill();
    g.clip();
    g.fillStyle = '#e6484f'; g.beginPath(); g.ellipse(x, y + (tall ? 58 : 60), 46, 30, 0, 0, 7); g.fill();
    g.fillStyle = '#fff'; g.fillRect(x - 70, y - (tall ? 50 : 30), 140, tall ? 22 : 22);
    g.restore();
    g.lineWidth = 8; g.beginPath();
    if (tall) g.ellipse(x, y + 8, 34, 52, 0, 0, 7);
    else { g.moveTo(x - 68, y - 22); g.quadraticCurveTo(x, y - 8, x + 68, y - 22); g.quadraticCurveTo(x + 58, y + 62, x, y + 64); g.quadraticCurveTo(x - 58, y + 62, x - 68, y - 22); }
    g.stroke();
  } else if (kind === 'evilgrin') {                   // wide sharp-toothed grin
    g.save(); g.beginPath();
    g.moveTo(x - 92, y - 40); g.quadraticCurveTo(x, y - 10, x + 92, y - 40); g.quadraticCurveTo(x + 40, y + 58, x, y + 60); g.quadraticCurveTo(x - 40, y + 58, x - 92, y - 40);
    g.fillStyle = '#1a0306'; g.fill(); g.clip();
    g.fillStyle = '#fff';
    for (let i = -4; i < 4; i++) { g.beginPath(); g.moveTo(x + i * 24, y - 40); g.lineTo(x + i * 24 + 24, y - 40); g.lineTo(x + i * 24 + 12, y - 2); g.fill(); }
    for (let i = -3; i < 3; i++) { g.beginPath(); g.moveTo(x + i * 22, y + 62); g.lineTo(x + i * 22 + 22, y + 62); g.lineTo(x + i * 22 + 11, y + 30); g.fill(); }
    g.restore();
    g.lineWidth = 8; g.beginPath(); g.moveTo(x - 92, y - 40); g.quadraticCurveTo(x, y - 10, x + 92, y - 40); g.quadraticCurveTo(x + 40, y + 58, x, y + 60); g.quadraticCurveTo(x - 40, y + 58, x - 92, y - 40); g.stroke();
  } else if (kind === 'tongue') {                      // crooked grin with the tongue hanging out
    g.fillStyle = '#2a0f12'; g.lineWidth = 10; g.beginPath(); g.moveTo(x - 66, y - 34); g.quadraticCurveTo(x, y - 14, x + 72, y - 44); g.quadraticCurveTo(x + 50, y + 26, x, y + 24); g.quadraticCurveTo(x - 46, y + 22, x - 66, y - 34); g.closePath(); g.fill(); g.stroke();
    g.fillStyle = '#f0606c'; g.lineWidth = 8; g.beginPath(); g.moveTo(x - 6, y - 4); g.lineTo(x - 2, y + 48); g.quadraticCurveTo(x + 24, y + 84, x + 48, y + 46); g.lineTo(x + 44, y - 8); g.closePath(); g.fill(); g.stroke();
    g.strokeStyle = '#a82c3c'; g.lineWidth = 5; g.beginPath(); g.moveTo(x + 20, y + 2); g.lineTo(x + 22, y + 42); g.stroke();
  } else if (kind === 'toothy') {                     // the town's smile: ear to ear, all teeth, a little too much
    const p = () => { g.beginPath(); g.moveTo(x - 104, y - 44); g.quadraticCurveTo(x, y - 14, x + 104, y - 44); g.quadraticCurveTo(x + 84, y + 50, x, y + 54); g.quadraticCurveTo(x - 84, y + 50, x - 104, y - 44); };
    g.save(); p(); g.fillStyle = '#fff'; g.fill(); g.clip(); g.strokeStyle = 'rgba(60,50,60,0.55)'; g.lineWidth = 5; for (let i = -4; i <= 4; i++) { g.beginPath(); g.moveTo(x + i * 23, y - 50); g.lineTo(x + i * 21, y + 60); g.stroke(); } g.beginPath(); g.moveTo(x - 104, y - 6); g.quadraticCurveTo(x, y + 26, x + 104, y - 6); g.stroke(); g.restore();
    g.strokeStyle = INK; g.lineWidth = 9; p(); g.stroke(); for (const s of [-1, 1]) { g.lineWidth = 8; g.beginPath(); g.arc(x + s * 104, y - 44, 14, s > 0 ? -0.9 : PI2 - 2.2, s > 0 ? 1.0 : PI2 - 4.2, s < 0); g.stroke(); }
  } else if (kind === 'wobble') {
    g.lineWidth = 10; g.beginPath(); g.moveTo(x - 46, y + 6);
    for (let i = 1; i <= 6; i++) g.lineTo(x - 46 + i * 15.3, y + (i % 2 ? -8 : 8));
    g.stroke();
  } else if (kind === 'frown') {
    g.lineWidth = 11; g.beginPath(); g.arc(x, y + 40, 40, 1.2 * Math.PI, 1.8 * Math.PI); g.stroke();
  } else {
    g.lineWidth = 10; g.beginPath(); g.moveTo(x - 26, y); g.lineTo(x + 26, y); g.stroke();
  }
}

function moustache(g, col) {
  g.fillStyle = typeof col === 'string' ? col : '#5a321b';
  for (const s of [-1, 1]) {
    g.beginPath();
    g.moveTo(256, 300);
    g.bezierCurveTo(256 + s * 30, 276, 256 + s * 80, 280, 256 + s * 96, 306);
    g.bezierCurveTo(256 + s * 76, 300, 256 + s * 52, 318, 256 + s * 22, 318);
    g.closePath(); g.fill();
  }
}

// the plastic fangs everybody wears: two pointed teeth on a pink strip (mode 1), or slipping out of the mouth (mode 2)
function fangs(g, kind, mode) {
  const y0 = { grin: 322, O: 306, evilgrin: 312, tongue: 316, toothy: 316, smile: 352, wobble: 346, frown: 344 }[kind] ?? 344, y = y0 + (mode === 2 ? 26 : 0);
  g.save(); g.translate(256, y); if (mode === 2) g.rotate(0.24);
  g.strokeStyle = INK; g.lineWidth = 5; g.lineJoin = 'round';
  if (mode === 2) { g.fillStyle = '#ff9ab4'; g.beginPath(); g.roundRect(-46, -12, 92, 18, 8); g.fill(); g.stroke(); }
  for (const s of [-1, 1]) { g.fillStyle = '#ffffff'; g.beginPath(); g.moveTo(s * 14, 0); g.lineTo(s * 42, 0); g.quadraticCurveTo(s * 36, 22, s * 27, 40); g.quadraticCurveTo(s * 18, 22, s * 14, 0); g.closePath(); g.fill(); g.stroke(); }
  g.restore();
}

export const EXPRESSIONS = {
  hiss: { eyes: 'narrow', mouth: 'grin', brows: 'angry' },
  king: { eyes: 'evil', mouth: 'smirk', brows: 'angry', glow: true },
  kingMad: { eyes: 'evil', mouth: 'frown', brows: 'angry', glow: true },
  kingStare: { eyes: 'evil', mouth: 'line', brows: 'angry', glow: true },
  kingYell: { eyes: 'evil', mouth: 'O', brows: 'angry', glow: true },
  redSmile: { eyes: 'evil', mouth: 'smile', glow: true },
  smirkOld: { eyes: 'narrow', mouth: 'smirk' },
  bored: { eyes: 'narrow', mouth: 'line' },
  asleep: { eyes: 'closed', mouth: 'smile', blush: true },                  // the dream: everybody smiles
  shutCalm: { eyes: 'shut', mouth: 'line' },
  shutFierce: { eyes: 'closed', mouth: 'line', brows: 'angry' },
  shutYell: { eyes: 'closed', mouth: 'O', brows: 'angry' },
  shutSmile: { eyes: 'closed', mouth: 'smirk', brows: 'angry' },
  shutSoft: { eyes: 'closed', mouth: 'smile' },
  yell: { eyes: 'narrow', mouth: 'grin', brows: 'angry' },
  coolSad: { eyes: 'open', mouth: 'frown', brows: 'worried' },
  cryOpen: { eyes: 'open', mouth: 'wobble', brows: 'worried', tears: true },
  hold: { eyes: 'open', mouth: 'wobble' },
  town: { eyes: 'open', mouth: 'toothy', blush: true },                    // how everybody looks, always
  townShut: { eyes: 'laugh', mouth: 'toothy', blush: true },
  townScared: { eyes: 'wide', mouth: 'toothy' },
  townCry: { eyes: 'closed', mouth: 'toothy', brows: 'worried', tears: true },
  townMean: { eyes: 'narrow', mouth: 'toothy', brows: 'angry' },
  sour: { eyes: 'laugh', mouth: 'wobble', brows: 'worried' },
  bawl: { eyes: 'closed', mouth: 'O', brows: 'worried', tears: true },
  onetear: { eyes: 'open', mouth: 'frown', brows: 'worried', tear1: true },
  smiletear: { eyes: 'laugh', mouth: 'grin', tear1: true, blush: true },
  stare: { eyes: 'wide', mouth: 'line' },
  stareSmile: { eyes: 'stare', mouth: 'smile' },
  blink: { eyes: 'shut', mouth: 'line' },
  sleep: { eyes: 'shut', mouth: 'line' },
  silly: { eyes: 'silly', mouth: 'tongue', blush: true },
  tearful: { eyes: 'open', mouth: 'wobble', brows: 'worried', tears: true },
  tearjoy: { eyes: 'open', mouth: 'grin', brows: 'worried', tears: true },
  shout: { eyes: 'narrow', mouth: 'O', brows: 'angry' },
  baronShout: { eyes: 'evil', mouth: 'O', brows: 'angry', glow: true, gold: true },
  neutral: { eyes: 'open', mouth: 'line' },
  curious: { eyes: 'open', mouth: 'smile' },
  smug: { eyes: 'closed', mouth: 'smirk', brows: 'proud' },
  proud: { eyes: 'closed', mouth: 'grin', brows: 'proud' },
  happy: { eyes: 'open', mouth: 'grin' },
  shocked: { eyes: 'wide', mouth: 'O' },
  starry: { eyes: 'stars', mouth: 'grin', blush: true },
  evil: { eyes: 'evil', mouth: 'evilgrin', brows: 'angry', glow: true },
  emperor: { eyes: 'evil', mouth: 'smirk', brows: 'angry', glow: true, green: true },
  baron: { eyes: 'evil', mouth: 'smirk', brows: 'angry', glow: true, gold: true },
  baronGrin: { eyes: 'evil', mouth: 'evilgrin', brows: 'angry', glow: true, gold: true },
  baronScared: { eyes: 'wide', mouth: 'O', brows: 'worried' },
  baronMad: { eyes: 'evil', mouth: 'frown', brows: 'angry', glow: true, gold: true },
  evillaugh: { eyes: 'laugh', mouth: 'evilgrin', brows: 'angry' },
  worried: { eyes: 'open', mouth: 'wobble', brows: 'worried' },
  scared: { eyes: 'wide', mouth: 'wobble' },
  determined: { eyes: 'narrow', mouth: 'line', brows: 'angry' },
  fierce: { eyes: 'narrow', mouth: 'frown', brows: 'angry' },
  cocky: { eyes: 'narrow', mouth: 'smirk', brows: 'angry' },
  crying: { eyes: 'closed', mouth: 'wobble', brows: 'worried', tears: true },
  sad: { eyes: 'open', mouth: 'frown', brows: 'worried' },
  calm: { eyes: 'narrow', mouth: 'smirk' },
  cheer: { eyes: 'laugh', mouth: 'grin' },
  laughcry: { eyes: 'laugh', mouth: 'grin', tears: true, blush: true },
};

export class Face {
  constructor({ moustache: hasM = false, stubble = false, lashes = false } = {}) {
    this.stubble = stubble; this.lashes = lashes;
    this.canvas = document.createElement('canvas');
    this.canvas.width = this.canvas.height = 512;
    this.g = this.canvas.getContext('2d');
    this.hasM = hasM;
    this.texture = new THREE.CanvasTexture(this.canvas);
    this.texture.colorSpace = THREE.SRGBColorSpace;
    this.texture.flipY = false;
    this.texture.anisotropy = 8;
    this.glowCanvas = document.createElement('canvas');
    this.glowCanvas.width = this.glowCanvas.height = 512;
    this.glow = new THREE.CanvasTexture(this.glowCanvas);
    this.glow.colorSpace = THREE.SRGBColorSpace; this.glow.flipY = false;
    this.current = null;
    this.set('neutral');
  }
  set(name, blink = false, ir = null, glow = 0, lid = false, fang = 0) {
    const base = EXPRESSIONS[name]; blink = blink && ['open', 'wide', 'narrow'].includes(base.eyes);
    glow = Math.round(glow * 10) / 10; const id = name + (blink ? '+shut' : '') + ir + glow + lid + fang; if (id === this.current) return;
    this.current = id;
    const e = { ...base, iris: ir }, g = this.g; if (blink) e.eyes = 'shut'; if (ir) e.glow = false;
    g.clearRect(0, 0, 512, 512);
    if (e.blush) {
      g.fillStyle = 'rgba(240,110,110,0.45)';
      for (const x of [150, 362]) { g.beginPath(); g.ellipse(x, 300, 40, 20, 0, 0, 7); g.fill(); }
    }
    if (this.stubble) {                               // the older Emperor: stubble + lines under the eyes
      g.fillStyle = 'rgba(70,60,60,0.35)';
      let sd = 7; const rnd = () => ((sd = (sd * 16807) % 2147483647) / 2147483647);
      for (let i = 0; i < 420; i++) { const a = rnd() * Math.PI, r = 120 + rnd() * 40; const x = 256 + Math.cos(a) * r * 1.05, y = 300 + Math.sin(a) * r * 0.75; g.fillRect(x, y, 3, 3); }
      g.strokeStyle = 'rgba(60,40,40,0.5)'; g.lineWidth = 4;
      for (const x of [190, 322]) { g.beginPath(); g.arc(x, 236, 34, 0.25 * Math.PI, 0.75 * Math.PI); g.stroke(); }
    }
    eyes(g, e.eyes, e);
    if (this.lashes && e.eyes !== 'stars') {         // Mom: three lashes at the outer corner of each eye
      g.strokeStyle = INK; g.lineWidth = 7; g.lineCap = 'round';
      for (const [x, s] of [[190, -1], [322, 1]]) for (let k = 0; k < 3; k++) {
        const a = -Math.PI / 2 + s * (0.55 + k * 0.32), x0 = x + Math.cos(a) * 30, y0 = 215 + Math.sin(a) * 40;
        g.beginPath(); g.moveTo(x0, y0); g.lineTo(x0 + Math.cos(a) * 20, y0 + Math.sin(a) * 20); g.stroke();
      }
    }
    if (e.tear1) { g.fillStyle = 'rgba(110,200,255,0.95)'; g.strokeStyle = 'rgba(255,255,255,0.9)'; g.lineWidth = 5; g.beginPath(); g.moveTo(330, 250); g.quadraticCurveTo(306, 306, 330, 322); g.quadraticCurveTo(354, 306, 330, 250); g.fill(); g.stroke(); }
    if (e.tears) {
      g.fillStyle = 'rgba(120,200,255,0.85)';
      for (const x of [178, 334]) { g.beginPath(); g.moveTo(x, 240); g.quadraticCurveTo(x - 14, 300, x, 330); g.quadraticCurveTo(x + 14, 300, x, 240); g.fill(); }
    }
    mouth(g, e.mouth); if (fang) fangs(g, e.mouth, fang); if (this.hasM) moustache(g, this.hasM);
    this.texture.needsUpdate = true;
    const gg = this.glowCanvas.getContext('2d');
    gg.fillStyle = '#000'; gg.fillRect(0, 0, 512, 512);
    if (ir && glow > 0 && ['open', 'wide', 'narrow', 'evil'].includes(e.eyes)) {                 // the iris lights up
      gg.save(); gg.globalAlpha = 1; for (const x of [190, 322]) { gg.save(); const y = 215; gg.beginPath(); const kd = e.eyes, s_ = x < 256 ? 1 : -1; if (kd === 'open' || kd === 'wide') gg.ellipse(x, y, 38, 48, 0, 0, 7); else { gg.moveTo(x - 42, y - 14 * s_); gg.lineTo(x + 42, y + 18 * s_); gg.quadraticCurveTo(x + 12, y + 50, x - 42, y + 12 - 14 * s_); gg.closePath(); } gg.clip(); const r = kd === 'open' ? 41 : kd === 'wide' ? 25 : 28; gg.translate(x + (kd === 'wide' ? 4 * s_ : 0), y + (kd === 'open' || kd === 'wide' ? 2 : 13)); gg.scale(r / 118, (kd === 'open' ? 51 : r) / 118); iris(gg, ir); gg.restore(); }
      gg.globalCompositeOperation = 'multiply'; const c = Math.round(255 * Math.min(1, glow)); gg.fillStyle = `rgb(${c},${c},${c})`; gg.fillRect(0, 0, 512, 512); gg.restore();
    }
    if (lid) {                                                                                    // gold light shines through closed eyelids
      for (const c of [g, gg]) { c.save(); c.lineCap = 'round'; for (const x of [190, 322]) { const q = c.createRadialGradient(x, 216, 4, x, 216, 62); const f = c === gg ? 0.75 : 0.95; q.addColorStop(0, `rgba(255,214,90,${f})`); q.addColorStop(0.55, `rgba(255,170,40,${f * 0.55})`); q.addColorStop(1, 'rgba(255,150,20,0)'); c.fillStyle = q; c.beginPath(); c.ellipse(x, 216, 62, 50, 0, 0, 7); c.fill(); c.strokeStyle = c === gg ? '#fff0b0' : '#fff6cc'; c.lineWidth = 13; c.beginPath(); c.arc(x, 209, 32, 0.12 * Math.PI, 0.88 * Math.PI); c.stroke(); } c.restore(); }
    }
    if (e.glow) {                                     // only the red irises glow
      const d = g.getImageData(0, 0, 512, 512), o = gg.getImageData(0, 0, 512, 512);
      for (let i = 0; i < d.data.length; i += 4) if (d.data[i] > 200 && d.data[i + 1] < 90 && d.data[i + 3] > 200) { o.data[i] = 255; o.data[i + 1] = 40; o.data[i + 2] = 30; }
      gg.putImageData(o, 0, 0);
      if (e.green || e.gold) {                                  // the new emperor: green fire for eyes
        const o2 = gg.getImageData(0, 0, 512, 512); for (let i = 0; i < o2.data.length; i += 4) if (o2.data[i] > 200) { if (e.gold) { o2.data[i] = 255; o2.data[i + 1] = 200; o2.data[i + 2] = 70; } else { o2.data[i] = 60; o2.data[i + 1] = 255; o2.data[i + 2] = 120; } } gg.putImageData(o2, 0, 0);
        for (let i = 0; i < d.data.length; i += 4) if (d.data[i] > 200 && d.data[i + 1] < 90 && d.data[i + 3] > 200) { if (e.gold) { d.data[i] = 255; d.data[i + 1] = 214; d.data[i + 2] = 90; } else { d.data[i] = 70; d.data[i + 1] = 255; d.data[i + 2] = 130; } }
        g.putImageData(d, 0, 0); this.texture.needsUpdate = true;
      }
    }
    this.glow.needsUpdate = true;
  }
}
