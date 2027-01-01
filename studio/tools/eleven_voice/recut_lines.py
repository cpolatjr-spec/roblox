"""Recut the narrator lines of a film made with split_lines.py on the quietest point between lines.

Usage: python recut_lines.py <film_dir> <voice_dir> <bounds.json>
split_lines.py cut each line a fixed margin around ElevenLabs speech-to-text word times, which are coarse,
so some cuts landed inside the first or last word (clicks, clipped words). This cuts every boundary at the
quietest 5 ms of the gap between two lines instead, so the whole take is used and no cut is inside a word.
The film's timing does not change: lines.json keeps each line's old "dur" (so timeline.js, captions and
shots stay the same) and gets "off", the shift of the new cut against the old one, which sound.py adds
when it places the line.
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
order = sorted(bounds)


def to_out(t_raw):
    ps = t_raw / 1.3 * SR
    acc = 0
    for k0, k1 in keep:
        if ps < k0:
            return acc / SR / tempo
        if ps <= k1:
            return (acc + ps - k0) / SR / tempo
        acc += k1 - k0
    return acc / SR / tempo


def old_start(n):  # where split_lines.py started line n (seconds in voice.mp3)
    s, e = bounds[order[n]]
    lo = (bounds[order[n - 1]][1] + s) / 2 if n else s - 0.3
    return max(0.0, max(to_out(lo), to_out(s) - 0.06))


hop = int(0.005 * SR)
env = np.sqrt(np.convolve(v ** 2, np.ones(hop) / hop, mode="same"))


def quietest(t0, t1):
    i0, i1 = int(max(0, t0) * SR), int(min(len(v) / SR, t1) * SR)
    return (i0 + int(np.argmin(env[i0:i1]))) / SR


db = 20 * np.log10(env + 1e-9)
quiet = db < -50  # the processed take has true digital silence between sentences


def gap_near(mid, reach=0.45):
    """Centre of the silent run (>= 30 ms) nearest to mid, or the quietest point if none is in reach."""
    i0, i1 = int(max(0, mid - reach) * SR), int(min(len(v) / SR, mid + reach) * SR)
    q = quiet[i0:i1].astype(np.int8)
    d = np.diff(np.concatenate([[0], q, [0]]))
    runs = [((i0 + (x + y) / 2) / SR, y - x) for x, y in zip(np.where(d == 1)[0], np.where(d == -1)[0])
            if y - x >= int(0.03 * SR)]
    if not runs:
        return quietest(mid - 0.12, mid + 0.12), None
    c, ln = min(runs, key=lambda r: abs(r[0] - mid))
    return c, round(c - mid, 3)


cuts, miss = [0.0], []
for n in range(len(order) - 1):
    e = to_out(bounds[order[n]][1]); s = to_out(bounds[order[n + 1]][0])
    c, dist = gap_near((e + s) / 2)
    cuts.append(c); miss.append(dist)
    if dist is None or abs(dist) > 0.2:
        print(f"CHECK boundary {order[n]}/{order[n + 1]}: silent gap {dist}s from expected")
cuts.append(len(v) / SR)

meta = json.load(open(f"{film}/lines.json"))
byi = {m["i"]: m for m in meta}
f = int(0.003 * SR)
for n, i in enumerate(order):
    a, b = int(cuts[n] * SR), int(cuts[n + 1] * SR)
    seg = v[a:b].copy()
    seg[:f] *= np.linspace(0, 1, f); seg[-f:] *= np.linspace(1, 0, f)
    wavfile.write(f"{film}/voice/l{i}.wav", SR, seg.astype(np.float32))
    byi[i]["off"] = round(cuts[n] - old_start(n), 4)
    lvl = lambda x: 20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-9)
    print(f"{i:2} cut {cuts[n]:7.3f}s off {byi[i]['off']:+.3f}  edge dB {lvl(seg[f:4*f]) - lvl(seg):+.0f}/{lvl(seg[-4*f:-f]) - lvl(seg):+.0f}  {byi[i]['text'][:40]}")
json.dump(meta, open(f"{film}/lines.json", "w"), indent=1)
