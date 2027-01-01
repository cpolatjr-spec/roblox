"""Cut one ElevenLabs take into lines WITHOUT touching a single word ending, for films made at their final speed.

Usage: python smooth_lines.py <film_dir> <raw.mp3> <bounds.json> [tempo=1.18] [cap=0.26]
- Cuts are made only inside true silence (near the noise floor, 50 dB or more under the speech), never at a level where a word still rings.
- Long silences are shortened from their middle; 120 ms after a word and 50 ms before the next one always stay.
- One single time stretch in high quality (Rubber Band R3), the pitch stays. Never speed the result up again afterwards.
Writes voice/l<N>.wav (final speed), lines.json "dur" and voice/wordmap.json (raw time -> line time, already at final speed)."""
import json, subprocess, sys
import numpy as np
from pedalboard import time_stretch
from scipy.io import wavfile
SR = 48000; HOP = 240


def main(fd, raw, bounds, tempo=1.18, cap=0.26):
    tempo, cap = float(tempo), float(cap)
    a = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', raw, '-af', 'highpass=f=45', '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout, np.float32).copy()
    n = len(a) // HOP; db = 20 * np.log10(np.sqrt((a[:n * HOP].reshape(n, HOP) ** 2).mean(1)) + 1e-9)
    speech = np.median(db[db > -60]); sil = db < speech - 50
    b = {int(k): v for k, v in json.load(open(bounds)).items()}; ks = sorted(b); T = HOP / SR
    runs, s = [], None
    for i, q in enumerate(np.append(sil, False)):
        if q and s is None: s = i
        if not q and s is not None: runs.append((s, i)); s = None
    cuts = [0]
    for x, y in zip(ks, ks[1:]):                            # the longest true silence around the line change
        lo, hi = (b[x][1] - .35) / T, (b[y][0] + .25) / T; c = [(min(r1, hi) - max(r0, lo), r0, r1) for r0, r1 in runs if r1 > lo and r0 < hi]
        if not c or max(c)[0] * T < .03: raise SystemExit(f'no silence between line {x} and {y}')
        _, r0, r1 = max(c); cuts.append(int((r0 + (r1 - r0) * .72) * HOP))
    cuts.append(len(a)); f = int(.012 * SR); clips, wmap, worst = {}, {}, -200
    for k, c0, c1 in zip(ks, cuts, cuts[1:]):
        loud = np.nonzero(~sil[c0 // HOP:c1 // HOP])[0]; p0 = max(c0, (c0 // HOP + loud[0]) * HOP - int(.05 * SR)); p1 = min(c1, (c0 // HOP + loud[-1] + 1) * HOP + int(.12 * SR))
        keep, pos = [], p0
        for r0, r1 in runs:
            i0, i1 = r0 * HOP, r1 * HOP
            if i0 <= p0 or i1 >= p1 or (i1 - i0) <= cap * tempo * SR: continue
            e, st = i0 + int((cap * tempo - .05) * SR), i1 - int(.05 * SR); keep.append((pos, e)); pos = st
            worst = max(worst, db[e // HOP:st // HOP].max() - speech)
        keep.append((pos, p1)); ps, segs, o = [], [], 0
        for k0, k1 in keep:
            p = a[k0:k1].copy(); p[:f] *= np.linspace(0, 1, f); p[-f:] *= np.linspace(1, 0, f); ps.append(p)
            segs.append([round(k0 / SR, 4), round(k1 / SR, 4), round(o / SR / tempo, 4)]); o += k1 - k0
        x = np.concatenate([np.zeros(4800, np.float32)] + ps + [np.zeros(4800, np.float32)])
        y = time_stretch(x[None], SR, stretch_factor=tempo, high_quality=True, transient_mode='smooth', preserve_formants=True)[0]
        clips[k] = y[int(4800 / tempo):int((len(x) - 4800) / tempo)]; wmap[k] = segs
    allv = np.concatenate(list(clips.values()))
    err = subprocess.run(['ffmpeg', '-v', 'info', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-af', 'ebur128', '-f', 'null', '-'], input=allv.astype(np.float32).tobytes(), capture_output=True).stderr.decode()
    i_l = float([l for l in err.splitlines() if 'I:' in l][-1].split()[1]); g = 10 ** ((-16 - i_l) / 20)
    meta = json.load(open(f'{fd}/lines.json'))
    for m in meta:
        y = clips[m['i']] * g; wavfile.write(f'{fd}/voice/l{m["i"]}.wav', SR, y.astype(np.float32)); m['dur'] = round(len(y) / SR, 3)
    json.dump(meta, open(f'{fd}/lines.json', 'w'), indent=1); json.dump(wmap, open(f'{fd}/voice/wordmap.json', 'w'))
    print(f'{len(clips)} lines, {len(allv) / SR:.1f}s, loudest thing removed: {worst:.0f} dB under speech, peak {np.abs(allv * g).max():.2f}')


if __name__ == '__main__': main(*sys.argv[1:])
