// GLB -> glTF JSON with an embedded buffer (the artifact/CDN hosts don't need .glb support).
import fs from 'node:fs';

export function glbToGltfJson(file) {
  const b = fs.readFileSync(file);
  let off = 12, json = null, bin = null;
  while (off < b.length) {
    const len = b.readUInt32LE(off), type = b.readUInt32LE(off + 4), chunk = b.subarray(off + 8, off + 8 + len);
    if (type === 0x4e4f534a) json = JSON.parse(chunk.toString('utf8')); else if (type === 0x004e4942) bin = chunk;
    off += 8 + len;
  }
  if (bin && b.length > 2e7) bin = slim(json, bin);      // very large sculpted models: normals and colours in bytes (raw.githack is unreliable above ~28 MB)
  if (bin) json.buffers[0].uri = 'data:application/octet-stream;base64,' + bin.toString('base64');
  return JSON.stringify(json);
}

// Normals float -> signed byte, colours float/short -> byte (KHR_mesh_quantization, read by three.js as it is).
function slim(json, bin) {
  const nor = new Set(), col = new Set(); for (const m of json.meshes) for (const p of m.primitives) { if (p.attributes.NORMAL != null) nor.add(p.attributes.NORMAL); if (p.attributes.COLOR_0 != null) col.add(p.attributes.COLOR_0); }
  const views = new Map(); json.accessors.forEach((a, i) => { if (!views.has(a.bufferView)) views.set(a.bufferView, []); views.get(a.bufferView).push(i); });
  const out = []; let off = 0;
  json.bufferViews.forEach((v, vi) => { let d = bin.subarray(v.byteOffset || 0, (v.byteOffset || 0) + v.byteLength); const as = views.get(vi) || [], i = as[0], a = json.accessors[i];
    if (as.length === 1 && !v.byteStride && !a.byteOffset && ((nor.has(i) && a.componentType === 5126) || (col.has(i) && (a.componentType === 5126 || a.componentType === 5123)))) { const n = nor.has(i), c = n ? 3 : +a.type.slice(3), fl = a.componentType === 5126, sz = fl ? 4 : 2, q = Buffer.alloc(a.count * 4); for (let k = 0; k < a.count; k++) for (let j = 0; j < c; j++) { const x = fl ? d.readFloatLE((k * c + j) * sz) : d.readUInt16LE((k * c + j) * sz) / 65535; if (n) q.writeInt8(Math.round(Math.max(-1, Math.min(1, x)) * 127), k * 4 + j); else q[k * 4 + j] = Math.round(Math.max(0, Math.min(1, x)) * 255); }
      a.componentType = n ? 5120 : 5121; a.normalized = true; delete a.min; delete a.max; v.byteStride = 4; d = q; }
    v.byteOffset = off; v.byteLength = d.length; out.push(d); off += d.length; const pad = (4 - off % 4) % 4; if (pad) { out.push(Buffer.alloc(pad)); off += pad; } });
  json.extensionsUsed = [...new Set([...(json.extensionsUsed || []), 'KHR_mesh_quantization'])]; json.extensionsRequired = [...new Set([...(json.extensionsRequired || []), 'KHR_mesh_quantization'])]; json.buffers[0].byteLength = off; return Buffer.concat(out);
}
