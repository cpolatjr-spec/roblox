#!/usr/bin/env python3
"""One-frame glitch scan of a finished render (runs on the Mac's VM, ~35 s for a 3-minute 60 fps film).
A "pop" is a frame where part of the picture differs from BOTH neighbours while the neighbours match each other:
a camera snap, an object flashing in/out, z-fighting, a ghost frame. Cuts and smooth motion do not count.
Baseline (Dec 2026): Domes/pirates/Crystal Deep 1 = 6-10 pops/min; glitchy films 30-70/min. Aim for <= 12/min.
Usage: python3 pop_scan.py <video.mp4> [strip.jpg]   (strip: prev|pop|next frames of the 6 worst moments)"""
import sys, subprocess, numpy as np
v = sys.argv[1]; strip = sys.argv[2] if len(sys.argv) > 2 else None
W, H = 72, 128
p = subprocess.Popen(['ffmpeg', '-nostdin', '-v', 'error', '-threads', '2', '-i', v, '-an', '-vf',
                      f'scale={W}:{H}:flags=area,format=gray', '-f', 'rawvideo', '-'], stdout=subprocess.PIPE)
fr = []
while True:
    b = p.stdout.read(W * H)
    if len(b) < W * H: break
    fr.append(np.frombuffer(b, np.uint8).reshape(H, W))
F = np.stack(fr).astype(np.int16); n = len(F)
fps = 60.0
def blk(x): return x.reshape(H // 8, 8, W // 8, 8).mean(axis=(1, 3))
score = np.zeros(n)
for i in range(1, n - 1):
    a = blk(np.abs(F[i] - F[i - 1])); b = blk(np.abs(F[i] - F[i + 1])); c = blk(np.abs(F[i - 1] - F[i + 1]))
    score[i] = (np.minimum(a, b) - c).max()
pops = np.where(score > 40)[0]
mins = n / fps / 60
print(f"pops: {len(pops)} ({len(pops) / mins:.1f}/min; old clean films 6-10/min, aim <= 12/min)")
secs = {}
for i in pops: secs.setdefault(int(i / fps), []).append(i)
worst = sorted(secs.items(), key=lambda kv: -len(kv[1]))[:12]
print("worst seconds (s: pops):", ' '.join(f"{s // 60}:{s % 60:02d}({len(v)})" for s, v in sorted(worst)))
if strip and worst:
    import os, tempfile
    tiles = []
    td = tempfile.mkdtemp()
    for k, (s, idx) in enumerate(worst[:6]):
        i = max(idx, key=lambda j: score[j]); t = (i - 1) / fps
        out = f"{td}/{k}.jpg"
        subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-y', '-ss', f'{max(0, t - 0.001):.3f}', '-i', v, '-an', '-vf',
                        f"scale=200:356,drawtext=text='{s // 60}\\:{s % 60:02d}':x=4:y=4:fontsize=20:fontcolor=yellow:borderw=2,tile=3x1",
                        '-frames:v', '1', out], check=False)
        if os.path.exists(out): tiles.append(out)
    if tiles:
        args = sum([['-i', t] for t in tiles], [])
        subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-y', *args, '-filter_complex',
                        ''.join(f'[{i}:v]' for i in range(len(tiles))) + f'vstack=inputs={len(tiles)}' if len(tiles) > 1 else 'null',
                        '-q:v', '4', strip], check=False)
        print("strip:", strip, "(each row: frame before | glitch frame | frame after)")
