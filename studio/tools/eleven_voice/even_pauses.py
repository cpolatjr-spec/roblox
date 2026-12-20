"""Make every pause in a voice short and even, judged from the sound itself, not from word timings.
Usage: python even_pauses.py IN.wav OUT.mp3 [tempo=1.12] [cap=0.17]
Any stretch quieter than the speech by 45 dB and longer than cap is cut down to cap, keeping 60 ms at each end so breaths and word
tails stay. Ends with the voice's first sound at 0 and 0.3 s after the last.
"""
import subprocess, sys
import numpy as np
SR = 48000
def main(src, out, tempo=1.12, cap=0.17):
    tempo, cap = float(tempo), float(cap)
    pcm = subprocess.run(['ffmpeg', '-v', 'error', '-i', src, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout
    a = np.frombuffer(pcm, np.float32).copy()
    hop = int(.01 * SR)
    n = len(a) // hop
    db = 20 * np.log10(np.sqrt((a[:n * hop].reshape(n, hop) ** 2).mean(1)) + 1e-9)
    speech = np.median(db[db > -60])
    q = db < speech - 28          # the recording app silences its own pauses, so the drop is sharp
    runs, s = [], None
    for i, x in enumerate(q):
        if x and s is None: s = i
        if not x and s is not None: runs.append((s, i)); s = None
    if s is not None: runs.append((s, n))
    first = runs[0][1] if runs and runs[0][0] == 0 else 0
    last = runs[-1][0] if runs and runs[-1][1] == n else n
    keep, pos, cuts = [], max(0, first * hop - int(.01 * SR)), 0
    f = int(.004 * SR)
    target = int(cap * tempo * SR)     # the pause length is measured after the speed-up
    for r0, r1 in runs:
        if r0 <= first or r1 >= last: continue
        i0, i1 = r0 * hop, r1 * hop
        if i1 - i0 <= target: continue
        c0 = i0 + target // 2
        c1 = i1 - target // 2
        keep.append((pos, c0)); pos = c1; cuts += 1
    keep.append((pos, min(len(a), last * hop + int(.3 * SR))))
    import json; json.dump({'sr': SR, 'tempo': tempo, 'keep': keep}, open(out + '.map.json', 'w'))  # pitched-sample segments kept, for word-time mapping
    ps = []
    for k0, k1 in keep:
        p = a[k0:k1].copy()
        p[:f] *= np.linspace(0, 1, f); p[-f:] *= np.linspace(1, 0, f)
        ps.append(p)
    y = np.concatenate(ps)
    tmp = out + '.tmp.wav'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', tmp], input=y.tobytes(), check=True)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', tmp, '-af', f'atempo={tempo},loudnorm=I=-14:TP=-1.0:LRA=9', '-ar', '48000', '-b:a', '192k', out], check=True)
    import os; os.remove(tmp)
    print(f'{len(a) / SR:.1f}s -> {len(y) / SR / tempo:.2f}s, {cuts} pauses shortened')
if __name__ == '__main__':
    main(*sys.argv[1:])
