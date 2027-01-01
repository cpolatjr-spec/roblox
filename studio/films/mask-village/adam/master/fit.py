"""The Mask Master's lines in the narrator's voice (user, 2026-12-23), fitted to the captions already in the rendered picture.
Each phrase: chipmunk like the rest of the narration, then a tempo so its first and last word land on their captions.
Writes voice/l<N>.wav (same length as before, so nothing else moves). Run from the film folder."""
import json, re, subprocess, numpy as np
from scipy.io import wavfile
SR = 48000; RAW = 'adam/master/raw.mp3'
# line: [(phrase start, last word's start, phrase end, index of the first word, index of the last word), ...] in raw.mp3 seconds
P = {17: [(0, .88, 1.62, 0, 4)], 32: [(1.84, 3.76, 4.60, 0, 8)], 35: [(4.68, 5.28, 6.20, 0, 3), (6.40, 7.52, 7.92, 4, 9), (8.08, 10.32, 10.88, 10, 19)],
     38: [(11.04, 12.80, 13.40, 0, 8), (13.44, 15.52, 16.26, 9, 15)], 46: [(16.40, None, 16.88, 0, 0), (16.96, 17.52, 18.2, 1, 4)]}
T = open('timeline.js').read(); pick = lambda n, o, c: json.loads(re.search(rf'{n} = (\{o}.*?\{c});', T, re.S).group(1))
L, C = pick('LINES', '{', '}'), pick('CAPTIONS', '[', ']')
rate = int(subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'a:0', '-show_entries', 'stream=sample_rate', '-of', 'default=nw=1:nk=1', RAW], capture_output=True, text=True).stdout.split()[0])
def ff(args, inp=None): return np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', *args, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], input=inp, capture_output=True, check=True).stdout, np.float32).copy()
a = ff(['-i', RAW, '-af', f'asetrate={round(rate * 1.3)},aresample={SR}'])
env = lambda s: np.sqrt((a[max(0, s - 240):s + 240] ** 2).mean() + 1e-12)
def quiet(t):      # quietest 10 ms within 60 ms of a cut, so no word is clipped
    s = [int((t + d) / 1.3 * SR) for d in np.arange(-.06, .061, .01)]; s = [min(max(x, 0), len(a)) for x in s]; return min(s, key=env)
out = {}
for i, ps in P.items():
    ln = L[str(i)]; cs = [c for c in C if ln['from'] - .001 <= c['from'] < ln['to']]; y = np.zeros(int(round((ln['to'] - ln['from']) * SR)), np.float32)
    for s, lw, e, w0, w1 in ps:
        c0, c1 = quiet(max(0, s - .03)), quiet(e); t0, t1 = cs[w0]['from'], cs[w1]['from']
        k = (lw - s) / 1.3 / (t1 - t0) if lw else 0.8
        end = (cs[w1 + 1]['from'] if w1 + 1 < len(cs) else ln['to']) - ln['from']; tp = min(1.15, max(0.7, k))
        x = ff(['-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-af', f'rubberband=tempo={tp:.4f}:transients=crisp:pitchq=quality'], a[c0:c1].tobytes())
        f = 240; x[:f] *= np.linspace(0, 1, f); x[-f:] *= np.linspace(1, 0, f)
        o = max(0, int((t0 - ln['from'] - (s / 1.3 - c0 / SR) / tp) * SR)); m = min(len(x), len(y) - o); y[o:o + m] += x[:m]
        print(i, w0, f'tempo {tp:.2f} (asked {k:.2f}) ends {(o + len(x)) / SR:.2f} / next {end:.2f} / line {len(y) / SR:.2f}')
    out[i] = y
v = np.concatenate(list(out.values()))
e = subprocess.run(['ffmpeg', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-af', 'ebur128', '-f', 'null', '-'], input=v.tobytes(), capture_output=True).stderr.decode()
g = min(10 ** ((-14 - float([l for l in e.splitlines() if 'I:' in l][-1].split()[1])) / 20), .95 / np.abs(v).max())
for i, y in out.items(): wavfile.write(f'voice/l{i}.wav', SR, (y * g).astype(np.float32))
print('gain', round(20 * np.log10(g), 1), 'dB')
