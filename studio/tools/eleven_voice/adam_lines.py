"""Split one ElevenLabs Adam narration (all narrator lines in one take) into per-line clips for a film.

Usage: python adam_lines.py <film_dir> <raw.mp3> <bounds.json> [tempo=1.12] [cap=0.1116]
bounds.json: {"<line no>": [start_s, end_s], ...} in raw.mp3 time (first/last word of each narrator line, e.g. from
an ElevenLabs Scribe transcript). Each line is cut at the quietest 10 ms between neighbouring lines, then gets the
user's recipe: chipmunk (asetrate x1.3 -> 48 kHz, pitch goes up) and even_pauses (1.12x tempo, pauses ~0.11 s,
starts on the first sound, ends 0.3 s after the last word). One loudness gain for the whole narration, so lines
keep their natural levels. Writes <film_dir>/voice/l<N>.wav and updates "dur" in <film_dir>/lines.json.
Villain lines are left alone (run narrate.py first for them).
"""
import json, os, subprocess, sys
import numpy as np

SR = 48000


def pcm(src, af=None):
    cmd = ['ffmpeg', '-v', 'error', '-i', src] + (['-af', af] if af else []) + ['-ac', '1', '-ar', str(SR), '-f', 'f32le', '-']
    return np.frombuffer(subprocess.run(cmd, capture_output=True, check=True).stdout, np.float32).copy()


def even(a, speech_db, tempo, cap):
    """even_pauses.py's algorithm on an array (no loudnorm), returns the cut signal before the tempo change."""
    hop = int(.01 * SR); n = len(a) // hop
    db = 20 * np.log10(np.sqrt((a[:n * hop].reshape(n, hop) ** 2).mean(1)) + 1e-9)
    q = db < speech_db - 28
    runs, s = [], None
    for i, x in enumerate(q):
        if x and s is None: s = i
        if not x and s is not None: runs.append((s, i)); s = None
    if s is not None: runs.append((s, n))
    first = runs[0][1] if runs and runs[0][0] == 0 else 0
    last = runs[-1][0] if runs and runs[-1][1] == n else n
    keep, pos = [], max(0, first * hop - int(.01 * SR))
    f = int(.004 * SR); target = int(cap * tempo * SR)
    for r0, r1 in runs:
        if r0 <= first or r1 >= last: continue
        i0, i1 = r0 * hop, r1 * hop
        if i1 - i0 <= target: continue
        keep.append((pos, i0 + target // 2)); pos = i1 - target // 2
    keep.append((pos, min(len(a), last * hop + int(.3 * tempo * SR))))
    ps = []
    for k0, k1 in keep:
        p = a[k0:k1].copy(); p[:f] *= np.linspace(0, 1, f); p[-f:] *= np.linspace(1, 0, f); ps.append(p)
    even.keep = keep
    return np.concatenate(ps)


def main(fd, raw, bounds, tempo=1.12, cap=0.1116, caps='{}'):
    caps = {int(k): v for k, v in json.loads(caps).items()}               # longer pauses inside some lines, e.g. '{"8": 0.3}'
    tempo, cap = float(tempo), float(cap)
    rate = int(subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'a:0', '-show_entries', 'stream=sample_rate',
                               '-of', 'default=nw=1:nk=1', raw], capture_output=True, text=True).stdout.split()[0])
    a = pcm(raw, f'asetrate={round(rate * 1.3)},aresample={SR}')       # chipmunk: 1.3x faster AND higher
    b = {int(k): (v[0] / 1.3, v[1] / 1.3) for k, v in json.load(open(bounds)).items()}
    hop = int(.01 * SR); n = len(a) // hop
    env = np.sqrt((a[:n * hop].reshape(n, hop) ** 2).mean(1))
    db = 20 * np.log10(env + 1e-9); speech = np.median(db[db > -60])
    ks = sorted(b)
    cuts = [0]
    for x, y in zip(ks, ks[1:]):
        e, s = b[x][1], b[y][0]
        lo, hi = int((min(e, s) - .06) * 100), int((max(e, s) + .04) * 100) + 1
        cuts.append((lo + int(np.argmin(env[lo:hi]))) * hop)
    cuts.append(len(a))
    os.makedirs(f'{fd}/voice', exist_ok=True)
    clips, wmap = {}, {}
    for k, c0, c1 in zip(ks, cuts, cuts[1:]):
        y = even(a[c0:c1], speech, tempo, caps.get(k, cap))
        o, segs = 0, []                                    # raw-time -> line-time map (for word timings)
        for k0, k1 in even.keep:
            segs.append([round((c0 + k0) / SR * 1.3, 4), round((c0 + k1) / SR * 1.3, 4), round(o / SR / tempo, 4)]); o += k1 - k0
        wmap[k] = segs
        tmp = f'{fd}/voice/_tmp.wav'
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-af', f'atempo={tempo}', tmp],
                       input=y.tobytes(), check=True)
        clips[k] = pcm(tmp); os.remove(tmp)
    allv = np.concatenate(list(clips.values()))
    lufs = subprocess.run(['ffmpeg', '-v', 'info', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-af', 'ebur128', '-f', 'null', '-'],
                          input=allv.tobytes(), capture_output=True).stderr.decode()
    i_lufs = float([l for l in lufs.splitlines() if 'I:' in l][-1].split()[1])
    g = 10 ** ((-14 - i_lufs) / 20); g = min(g, 0.95 / np.abs(allv).max())
    from scipy.io import wavfile
    meta = json.load(open(f'{fd}/lines.json'))
    for m in meta:
        if m['i'] in clips:
            wavfile.write(f'{fd}/voice/l{m["i"]}.wav', SR, (clips[m['i']] * g).astype(np.float32))
            m['dur'] = round(len(clips[m['i']]) / SR, 3); m['voice'] = 'elevenlabs-adam'
    json.dump(meta, open(f'{fd}/lines.json', 'w'), indent=1)
    json.dump(wmap, open(f'{fd}/voice/wordmap.json', 'w'))
    tot = sum(len(c) for c in clips.values()) / SR
    print(f'{len(clips)} narrator lines, {tot:.1f}s (raw {len(a) * 1.3 / SR:.1f}s, x{len(a) * 1.3 / SR / tot:.2f}), gain {20 * np.log10(g):+.1f} dB')


if __name__ == '__main__':
    main(*sys.argv[1:])
