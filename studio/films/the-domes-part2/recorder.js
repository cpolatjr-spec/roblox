// Renders the film frame by frame on this machine's GPU and encodes it to MP4 with the
// hardware video encoder (WebCodecs), then downloads it. Used by index.html#render.
export async function recordFilm(app, canvas, { fps = 60, width, height, onProgress = () => {} }) {
  const { Muxer, ArrayBufferTarget } = await import('https://cdn.jsdelivr.net/npm/mp4-muxer@5.2.2/build/mp4-muxer.mjs');
  const candidates = ['avc1.640033', 'avc1.4d0033', 'avc1.42003e'];   // High / Main / Baseline, level 5.1
  let config = null;
  for (const codec of candidates) {
    const c = { codec, width, height, bitrate: 18_000_000, framerate: fps, hardwareAcceleration: 'prefer-hardware', avc: { format: 'avc' } };
    if ((await VideoEncoder.isConfigSupported(c)).supported) { config = c; break; }
  }
  if (!config) throw new Error('This browser cannot encode H.264 video');
  const muxer = new Muxer({ target: new ArrayBufferTarget(), video: { codec: 'avc', width, height, frameRate: fps }, fastStart: 'in-memory' });
  let failed = null;
  const enc = new VideoEncoder({ output: (chunk, meta) => muxer.addVideoChunk(chunk, meta), error: e => { failed = e; } });
  enc.configure(config);
  const n = Math.round(app.duration * fps), start = performance.now();
  for (let i = 0; i < n; i++) {
    if (failed) throw failed;
    app.renderAt(i / fps);
    const frame = new VideoFrame(canvas, { timestamp: Math.round(i * 1e6 / fps), duration: Math.round(1e6 / fps) });
    enc.encode(frame, { keyFrame: i % fps === 0 });
    frame.close();
    while (enc.encodeQueueSize > 6) await new Promise(r => setTimeout(r, 1));
    if (i % 4 === 0) { onProgress((i + 1) / n, (performance.now() - start) / 1000); await new Promise(r => setTimeout(r, 0)); }
  }
  await enc.flush();
  muxer.finalize();
  onProgress(1, (performance.now() - start) / 1000);
  return new Blob([muxer.target.buffer], { type: 'video/mp4' });
}
