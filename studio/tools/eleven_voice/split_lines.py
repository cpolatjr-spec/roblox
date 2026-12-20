"""Put an Adam narration (one ElevenLabs take of all narrator lines) into a film, line by line.

Usage: python split_lines.py <film_dir> <work_dir> [--speaker H] [--level old|keep]

<work_dir> holds what make_voice.py made (raw.mp3, voice.mp3, voice.mp3.map.json) and the word timings of
raw.mp3: words.json (ElevenLabs speech-to-text result, list of {text, start, end}) or starts.txt (one row per
narrator line, the start of each word in raw.mp3, in seconds). The word count of each row must match the script.

For each narrator line of <film_dir>/script.txt it
  - maps the raw word starts through the chipmunk step (/1.3) and even_pauses' cuts and tempo,
  - cuts voice.mp3 at the quietest 10 ms just before each line's first word,
  - writes <film_dir>/voice/l<N>.wav (48 kHz) and updates lines.json: dur, words ([start, end, word] in the line),
    and old ([word starts..., dur] of the previous voice, from the film's timeline.js) for retiming shots.
--level old (default) scales the narrator to the loudness of the previous narrator lines, so the mix stays put.
"""
import argparse, json, os, re, subprocess, sys
import numpy as np

SR = 48000


def pcm(path):
    b = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                       capture_output=True, check=True).stdout
    return np.frombuffer(b, np.float32).copy()


def rms(x):
    x = x[np.abs(x) > 0.003] if (np.abs(x) > 0.003).any() else x
    return float(np.sqrt((x ** 2).mean()) + 1e-9)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("film"); ap.add_argument("work"); ap.add_argument("--speaker", default="H")
    ap.add_argument("--level", default="old")
    a = ap.parse_args()
    lines = [l.split("|", 1) for l in open(f"{a.film}/script.txt").read().strip().split("\n") if l.strip()]
    nar = [i for i, (sp, _) in enumerate(lines, 1) if sp == a.speaker]
    # word starts in raw.mp3, one list per narrator line
    if os.path.exists(f"{a.work}/words.json"):
        ws = [w["start"] for w in json.load(open(f"{a.work}/words.json")) if w.get("type", "word") == "word"]
        starts, k = [], 0
        for i in nar:
            n = len(lines[i - 1][1].split()); starts.append(ws[k:k + n]); k += n
        if k != len(ws):
            sys.exit(f"transcript has {len(ws)} words, script {k}")
    else:
        starts = [[float(x) for x in r.split()] for r in open(f"{a.work}/starts.txt").read().strip().split("\n")]
    for i, s in zip(nar, starts):
        if len(s) != len(lines[i - 1][1].split()):
            sys.exit(f"line {i}: {len(s)} starts for {len(lines[i - 1][1].split())} words")
    # raw time -> voice.mp3 time
    m = json.load(open(f"{a.work}/voice.mp3.map.json"))
    keep, tempo = m["keep"], m["tempo"]
    cum = np.cumsum([0] + [k1 - k0 for k0, k1 in keep])

    def T(t_raw):
        s = t_raw / 1.3 * SR
        for j, (k0, k1) in enumerate(keep):
            if s < k1:
                return (cum[j] + max(0, s - k0)) / SR / tempo
        return cum[-1] / SR / tempo
    v = pcm(f"{a.work}/voice.mp3")
    hop = SR // 100
    st = [[T(x) for x in s] for s in starts]
    cuts = [0]
    for s in st[1:]:
        t0 = s[0]; lo = int((t0 - 0.25) * SR) // hop; hi = int((t0 - 0.01) * SR) // hop
        e = [float((v[f * hop:(f + 1) * hop] ** 2).mean()) for f in range(lo, hi)]
        cuts.append((lo + int(np.argmin(e)) + 0.5) * hop / SR)
    cuts.append(len(v) / SR)
    # previous voice: caption word starts per line from timeline.js, and narrator loudness
    old = {}
    tl = open(f"{a.film}/timeline.js").read()
    LN = json.loads(re.search(r"LINES = (\{.*?\});\n", tl).group(1))
    CAP = json.loads(re.search(r"CAPTIONS = (\[.*?\]);\n", tl).group(1))
    for i in nar:
        f0, f1 = LN[str(i)]["from"], LN[str(i)]["to"]
        old[i] = [round(c["from"] - f0, 3) for c in CAP if f0 - 1e-3 <= c["from"] < f1 - 1e-3] + [round(f1 - f0, 3)]
    gain = 1.0
    if a.level == "old" and all(os.path.exists(f"{a.film}/voice/l{i}.wav") for i in nar):
        gain = np.median([rms(pcm(f"{a.film}/voice/l{i}.wav")) for i in nar]) / rms(v)
    meta = json.load(open(f"{a.film}/lines.json"))
    fade = int(0.005 * SR)
    for n, i in enumerate(nar):
        c0, c1 = cuts[n], cuts[n + 1]
        seg = v[int(c0 * SR):int(c1 * SR)] * gain
        seg[:fade] *= np.linspace(0, 1, fade); seg[-fade:] *= np.linspace(1, 0, fade)
        seg = np.clip(seg, -0.98, 0.98)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-",
                        "-c:a", "pcm_s16le", f"{a.film}/voice/l{i}.wav"], input=seg.astype(np.float32).tobytes(), check=True)
        words = lines[i - 1][1].split(); rel = [x - c0 for x in st[n]]
        dur = round(c1 - c0, 3)
        ends = rel[1:] + [dur - 0.25]
        e = meta[i - 1]
        assert e["i"] == i
        e.update(dur=dur, voice="elevenlabs adam", words=[[round(s, 3), round(max(s + 0.08, t), 3), w] for s, t, w in zip(rel, ends, words)],
                 old=old[i])
        e.pop("phonemes", None)
        print(f"{i:2} {dur:5.2f}s (was {old[i][-1]:5.2f}s) {lines[i - 1][1][:60]}")
    json.dump(meta, open(f"{a.film}/lines.json", "w"), indent=1)
    print(f"narrator gain {gain:.2f}; total {sum(m['dur'] for m in meta):.1f}s")


if __name__ == "__main__":
    main()
