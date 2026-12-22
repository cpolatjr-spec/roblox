"""Cut one ElevenLabs villain take (all villain lines in one take) into per-line clips that match the narrator.

Usage: python3 tools/eleven_voice/villain_lines.py <film_dir>
voices.json speaker: {"engine": "elevenlabs-take", "voice": "...", "wps": 3.0, "max_tempo": 1.35, "cap": 0.18, "echo": true}
Needs <film_dir>/villain/raw.mp3 and <film_dir>/villain/transcript.json (Scribe words, formats as in align.py).
Pitch is never changed: long pauses are shortened and the line is sped up (atempo) towards `wps` words per second.
Every line is levelled to -14 LUFS like the narrator. Writes voice/l<N>.wav, "dur" in lines.json and
villain-words.json ({line: [start of every caption word in the finished line]}) for sound.py.
"""
import difflib, json, os, subprocess, sys
import numpy as np
from scipy.io import wavfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from adam_lines import SR, even, pcm
from align import key, read_transcript


def lufs(x):
    x = np.concatenate([x] * (1 + int(3 * SR / len(x))))           # ebur128 needs a few seconds of signal
    e = subprocess.run(['ffmpeg', '-v', 'info', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-af', 'ebur128', '-f', 'null', '-'], input=x.tobytes(), capture_output=True).stderr.decode()
    return float([l for l in e.splitlines() if 'I:' in l][-1].split()[1])


def ff(x, af):
    r = subprocess.run(['ffmpeg', '-v', 'error', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-af', af, '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-'],
                       input=x.astype(np.float32).tobytes(), capture_output=True, check=True)
    return np.frombuffer(r.stdout, np.float32).copy()


def level(z, target=-14.0):
    """Level to `target` LUFS. A deep acted voice has quiet lines with sharp peaks: compress and limit those instead of leaving them quiet."""
    z = z * 10 ** ((target - lufs(z)) / 20)
    if np.abs(z).max() <= .95: return z
    n = len(z); z = ff(z, 'acompressor=threshold=-18dB:ratio=3:attack=4:release=120:knee=6')
    for _ in range(4):
        d = target - lufs(z)
        if abs(d) < .3: break
        z = ff(z * 10 ** (d / 20), 'alimiter=limit=0.95:attack=3:release=60:level=false:latency=true')
    return np.pad(z, (0, max(0, n - len(z))))[:n]


def main(fd):
    cfg = json.load(open(f'{fd}/voices.json')); meta = json.load(open(f'{fd}/lines.json'))
    mine = [m for m in meta if cfg[m['speaker']].get('engine') == 'elevenlabs-take']
    v = cfg[mine[0]['speaker']]
    a = pcm(f'{fd}/villain/raw.mp3'); tw = read_transcript(f'{fd}/villain/transcript.json')
    sw = [(m['i'], w) for m in mine for w in m['text'].replace('...', '\u2026').split()]
    heard = [key(w[2]) for w in tw]
    if [key(w) for _, w in sw] != heard:
        d = [o for o in difflib.SequenceMatcher(None, [key(w) for _, w in sw], heard).get_opcodes() if o[0] != 'equal']
        sys.exit(f'The transcript does not match the villain lines: {[(o[0], [w for _, w in sw[o[1]:o[2]]], heard[o[3]:o[4]]) for o in d]}')
    hop = int(.01 * SR); n = len(a) // hop; env = np.sqrt((a[:n * hop].reshape(n, hop) ** 2).mean(1))
    db = 20 * np.log10(env + 1e-9)
    by = {}
    for (i, _), t in zip(sw, tw): by.setdefault(i, []).append(t)
    ks = [m['i'] for m in mine]; cuts = [0]
    for x, y in zip(ks, ks[1:]):                                       # cut at the quietest 10 ms between two lines
        lo, hi = int(by[x][-1][1] * 100), max(int(by[x][-1][1] * 100) + 2, int(by[y][0][0] * 100))
        cuts.append((lo + int(np.argmin(env[lo:hi]))) * hop)
    cuts.append(len(a)); words = {}
    os.makedirs(f'{fd}/voice', exist_ok=True)
    for m, c0, c1 in zip(mine, cuts, cuts[1:]):
        ws = by[m['i']]; seg = db[c0 // hop:c1 // hop]; speech = np.median(seg[seg > -55])
        y = even(a[c0:c1], speech, 1.0, v.get('cap', .18)); keep = list(even.keep)
        talk = len(y) / SR - .3
        tempo = float(np.clip(v.get('wps', 3.0) * talk / len(ws), 1.0, v.get('max_tempo', 1.35)))
        af = f'atempo={tempo:.4f}' + (',apad=pad_dur=0.12,aecho=0.9:0.5:75|150:0.12|0.06' if v.get('echo') else '')
        tmp = f'{fd}/voice/_v.wav'
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-af', af, tmp], input=y.astype(np.float32).tobytes(), check=True)
        z = pcm(tmp); os.remove(tmp)
        z = level(z)
        wavfile.write(f'{fd}/voice/l{m["i"]}.wav', SR, z.astype(np.float32))
        st = []
        for w in ws:                                                   # raw time -> time in the finished line
            p, o = w[0] * SR - c0, 0
            for k0, k1 in keep:
                if p < k1: o += max(0, p - k0); break
                o += k1 - k0
            st.append(round(o / SR / tempo, 3))
        words[str(m['i'])] = st; m['dur'] = round(len(z) / SR, 3); m['voice'] = v['voice']
        print(f"line {m['i']}: {m['dur']} s, tempo x{tempo:.2f}, {lufs(z):.1f} LUFS, {m['text']}")
    json.dump(meta, open(f'{fd}/lines.json', 'w'), indent=1); json.dump(words, open(f'{fd}/villain-words.json', 'w'))


if __name__ == '__main__':
    main(sys.argv[1])
