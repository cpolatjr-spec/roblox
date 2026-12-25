// Renders the film frame by frame on this machine's GPU and encodes it to MP4 with the hardware video encoder
// (WebCodecs). If `audio` is given (AAC frames parsed from audio.aac), the soundtrack is muxed in too, so the
// file is the finished video. Shared by every film: tools/build_film.mjs copies it into each build.
// Yields through a MessageChannel instead of setTimeout, so the render keeps full speed in a background tab.
export async function recordFilm(app, canvas, { fps = 60, width, height, audio = null, onProgress = () => {} }) {
  const { Muxer, ArrayBufferTarget } = await import('https://cdn.jsdelivr.net/npm/mp4-muxer@5.2.2/build/mp4-muxer.mjs');
  const candidates = ['avc1.640033', 'avc1.4d0033', 'avc1.42003e'];   // High / Main / Baseline, level 5.1
  let config = null;
  for (const hardwareAcceleration of ['prefer-hardware', 'no-preference'])   // GPU encoder first, software as a fallback
    for (const codec of candidates) {
      const c = { codec, width, height, bitrate: 18_000_000, framerate: fps, hardwareAcceleration, avc: { format: 'avc' } };
      if (!config && (await VideoEncoder.isConfigSupported(c)).supported) config = c;
    }
  if (!config) throw new Error('This browser cannot encode H.264 video');
  const muxer = new Muxer({ target: new ArrayBufferTarget(), fastStart: 'in-memory',
    video: { codec: 'avc', width, height, frameRate: fps },
    ...(audio ? { audio: { codec: 'aac', numberOfChannels: audio.channels, sampleRate: audio.sampleRate } } : {}) });
  let failed = null;
  const enc = new VideoEncoder({ output: (chunk, meta) => muxer.addVideoChunk(chunk, meta), error: e => { failed = e; } });
  enc.configure(config);
  const mc = new MessageChannel(); let wake = null;
  mc.port1.onmessage = () => wake && wake();
  const yieldNow = () => new Promise(r => { wake = r; mc.port2.postMessage(0); });
  const dequeued = () => 'ondequeue' in enc ? new Promise(r => enc.addEventListener('dequeue', r, { once: true })) : yieldNow();
  const n = Math.round(app.duration * fps), start = performance.now();
  const aDur = audio ? 1024 / audio.sampleRate : 0;
  let ai = 0;
  const addAudioUntil = t => {
    while (audio && ai < audio.frames.length && ai * aDur < t) {
      muxer.addAudioChunkRaw(audio.frames[ai], 'key', Math.round(ai * aDur * 1e6), Math.round(aDur * 1e6),
        ai === 0 ? { decoderConfig: { codec: 'mp4a.40.2', numberOfChannels: audio.channels, sampleRate: audio.sampleRate, description: audio.description } } : undefined);
      ai++;
    }
  };
  for (let i = 0; i < n; i++) {
    if (failed) throw failed;
    app.renderAt(i / fps);
    const frame = new VideoFrame(canvas, { timestamp: Math.round(i * 1e6 / fps), duration: Math.round(1e6 / fps) });
    enc.encode(frame, { keyFrame: i % fps === 0 });
    frame.close();
    addAudioUntil((i + 1) / fps);
    while (enc.encodeQueueSize > 6) await dequeued();
    if (i % 4 === 0) { onProgress((i + 1) / n, (performance.now() - start) / 1000); await yieldNow(); }
  }
  await enc.flush();
  if (failed) throw failed;
  addAudioUntil(n / fps);
  muxer.finalize();
  onProgress(1, (performance.now() - start) / 1000);
  return new Blob([muxer.target.buffer], { type: 'video/mp4' });
}

// Parse an ADTS .aac file (as written by `ffmpeg -c:a aac -f adts`) into raw AAC frames for the muxer.
// The first frame is ffmpeg's encoder priming (1024 samples), so it is dropped to keep the sound in sync.
export function parseAdts(buf) {
  const b = new Uint8Array(buf), RATES = [96000, 88200, 64000, 48000, 44100, 32000, 24000, 22050, 16000, 12000, 11025, 8000, 7350];
  const frames = []; let p = 0, fi = 3, ch = 2, prof = 2;
  while (p + 7 <= b.length) {
    if (b[p] !== 0xff || (b[p + 1] & 0xf0) !== 0xf0) throw new Error('audio.aac is not ADTS at byte ' + p);
    const head = (b[p + 1] & 1) ? 7 : 9;
    prof = ((b[p + 2] >> 6) & 3) + 1; fi = (b[p + 2] >> 2) & 15; ch = ((b[p + 2] & 1) << 2) | (b[p + 3] >> 6);
    const len = ((b[p + 3] & 3) << 11) | (b[p + 4] << 3) | (b[p + 5] >> 5);
    frames.push(b.subarray(p + head, p + len)); p += len;
  }
  return { sampleRate: RATES[fi], channels: ch, frames: frames.slice(1),
    description: new Uint8Array([(prof << 3) | (fi >> 1), ((fi & 1) << 7) | (ch << 3)]) };
}
