"""Put an ElevenLabs narrator take (made with make_voice.py) into a line-based film.

Usage: python split_lines.py <film_dir> <voice_dir> <bounds.json>
  <film_dir>   studio/films/<film>, already narrated with tools/narrate.py (gives the villain lines + lines.json)
  <voice_dir>  has voice.mp3 and voice.mp3.map.json from make_voice.py
  bounds.json  {"<line number>": [first word start, last word end], ...} in seconds of raw.mp3
               (from ElevenLabs speech-to-text word times of the raw take)
Writes voice/l<N>.wav for each narrator line, updates lines.json durations, and matches the loudness of the
other (villain) lines to the narrator so the mix stays even.
"""
import json, subprocess, sys
import numpy as np
from scipy.io import wavfile

SR = 48000
film, vd, bf = sys.argv[1:4]
mp = json.load(open(f"{vd}/voice.mp3.map.json"))
keep, tempo = mp["keep"], mp["tempo"]
pcm = subprocess.run(["ffmpeg", "-v", "error", "-i", f"{vd}/voice.mp3", "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                     capture_output=True, check=True).stdout
v = np.frombuffer(pcm, np.float32)
bounds = {int(k): b for k, b in json.load(open(bf)).items()}


def to_out(t_raw):
    """raw.mp3 seconds -> voice.mp3 seconds (chipmunk 1.3x, then pause cuts, then tempo)."""
    ps = t_raw / 1.3 * SR
    acc = 0
    for k0, k1 in keep:
        if ps < k0:
            return acc / SR / tempo
        if ps <= k1:
            return (acc + ps - k0) / SR / tempo
        acc += k1 - k0
    return acc / SR / tempo


order = sorted(bounds)
meta = json.load(open(f"{film}/lines.json"))
byi = {m["i"]: m for m in meta}
rms = lambda x: float(np.sqrt(np.mean(x[np.abs(x) > 0.02] ** 2))) if np.any(np.abs(x) > 0.02) else 0.0
hr = []
for n, i in enumerate(order):
    s, e = bounds[i]
    lo = (bounds[order[n - 1]][1] + s) / 2 if n else s - 0.3
    hi = (e + bounds[order[n + 1]][0]) / 2 if n + 1 < len(order) else e + 0.4
    a, b = max(to_out(lo), to_out(s) - 0.06), min(to_out(hi), to_out(e) + 0.12)
    seg = v[int(max(0, a) * SR):int(b * SR)].copy()
    f = int(0.006 * SR)
    seg[:f] *= np.linspace(0, 1, f); seg[-f:] *= np.linspace(1, 0, f)
    wavfile.write(f"{film}/voice/l{i}.wav", SR, seg.astype(np.float32))
    byi[i]["dur"] = round(len(seg) / SR, 3)
    hr.append(rms(seg))
    print(f"{i:2} {byi[i]['dur']:5.2f}s {byi[i]['text']}")
target = float(np.median(hr))
for m in meta:
    if m["i"] in bounds:
        continue
    p = f"{film}/voice/l{m['i']}.wav"
    sr, x = wavfile.read(p)
    x = x.astype(np.float32) / (32768.0 if x.dtype == np.int16 else 1.0)
    g = target / max(rms(x), 1e-6)
    y = x * g
    if np.abs(y).max() > 0.98:
        y *= 0.98 / np.abs(y).max()
    wavfile.write(p, sr, y.astype(np.float32))
    print(f"{m['i']:2} {m['speaker']} gain x{g:.2f}")
json.dump(meta, open(f"{film}/lines.json", "w"), indent=1)
print("narrator lines", len(order), "total speech", round(sum(m["dur"] for m in meta), 1), "s")
