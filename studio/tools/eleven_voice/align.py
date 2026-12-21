"""Line up an ElevenLabs transcript of the one-take Adam narration with the film's script.

Usage: python3 tools/eleven_voice/align.py <film_dir> <transcript>
<transcript>: what creative_transcribe_audio (Scribe) returned, saved as any of:
  - JSON {"words": [{"text": "The", "start": 0.0, "end": 0.21, "type": "word"}, ...]}  (spacing entries are ignored)
  - JSON [[start, end, "word"], ...]  or  [[start, "word"], ...]
  - text, one word per line: "start end word"  or  "start word"
Writes <film_dir>/adam-words.json ({line: [raw start of every caption word]}) and <film_dir>/adam-bounds.json
({line: [first word start, last word end]}) for adam_lines.py and sound.py. Words are matched by spelling; anything
Scribe heard differently is listed, because a word the voice said wrong usually shows up there (a free audio check).
"""
import difflib, json, os, re, sys


def key(w):
    return re.sub(r"[^a-z0-9]", "", w.lower())


def read_transcript(p):
    raw = open(p).read().strip()
    out = []
    try:
        d = json.loads(raw)
        items = d.get("words", d) if isinstance(d, dict) else d
        for w in items:
            if isinstance(w, dict):
                if w.get("type", "word") != "word": continue
                out.append((float(w["start"]), float(w.get("end", w["start"])), w["text"]))
            elif len(w) >= 3: out.append((float(w[0]), float(w[1]), str(w[2])))
            else: out.append((float(w[0]), float(w[0]), str(w[1])))
    except json.JSONDecodeError:
        for l in raw.splitlines():
            p_ = l.split()
            if not p_: continue
            if len(p_) >= 3 and re.fullmatch(r"[\d.]+", p_[1]): out.append((float(p_[0]), float(p_[1]), " ".join(p_[2:])))
            else: out.append((float(p_[0]), float(p_[0]), " ".join(p_[1:])))
    res = []
    for s, e, t in out:     # Scribe sometimes puts two words in one entry
        parts = t.split()
        for k, x in enumerate(parts):
            res.append((s + (e - s) * k / len(parts), s + (e - s) * (k + 1) / len(parts), x))
    return [w for w in res if key(w[2])]


def main(fd, tpath):
    cfg = json.load(open(os.path.join(fd, "voices.json")))
    lines = [l.split("|", 1) for l in open(os.path.join(fd, "script.txt")).read().strip().split("\n") if l.strip() and not l.lstrip().startswith("#")]
    nar = [(i, t) for i, (sp, t) in enumerate(lines, 1) if cfg.get(sp, {}).get("engine") == "elevenlabs"]
    sw = [(i, w) for i, t in nar for w in t.replace("...", "\u2026").split()]
    tw = read_transcript(tpath)
    sm = difflib.SequenceMatcher(None, [key(w) for _, w in sw], [key(w[2]) for w in tw], autojunk=False)
    start, end = [None] * len(sw), [None] * len(sw)
    diffs = []
    for op, a0, a1, b0, b1 in sm.get_opcodes():
        if op == "equal":
            for k in range(a1 - a0): start[a0 + k], end[a0 + k] = tw[b0 + k][0], tw[b0 + k][1]
        else:
            if a1 > a0 and b1 > b0 and op == "replace":     # same spot, different words: spread them evenly
                s0, e0 = tw[b0][0], tw[b1 - 1][1]
                for k in range(a1 - a0):
                    start[a0 + k] = s0 + (e0 - s0) * k / (a1 - a0); end[a0 + k] = s0 + (e0 - s0) * (k + 1) / (a1 - a0)
            diffs.append((sw[a0][0] if a0 < len(sw) else sw[-1][0], " ".join(w for _, w in sw[a0:a1]) or "-", " ".join(w[2] for w in tw[b0:b1]) or "-"))
    known = [k for k in range(len(sw)) if start[k] is not None]
    if not known: sys.exit("No words matched: is this the right transcript?")
    for k in range(len(sw)):                                  # words Scribe skipped: interpolate
        if start[k] is None:
            lo = max([j for j in known if j < k], default=None); hi = min([j for j in known if j > k], default=None)
            if lo is None: start[k] = end[k] = start[hi]
            elif hi is None: start[k] = end[k] = end[lo]
            else:
                f = (k - lo) / (hi - lo); start[k] = end[lo] + (start[hi] - end[lo]) * f; end[k] = start[k]
    words, bounds = {}, {}
    for k, (i, _) in enumerate(sw):
        words.setdefault(str(i), []).append(round(start[k], 3))
        b = bounds.setdefault(str(i), [start[k], end[k]]); b[1] = max(b[1], end[k])
    json.dump(words, open(os.path.join(fd, "adam-words.json"), "w"))
    json.dump({k: [round(a, 3), round(b, 3)] for k, (a, b) in bounds.items()}, open(os.path.join(fd, "adam-bounds.json"), "w"))
    print(f"{len(nar)} narrator lines, {len(sw)} script words, {len(tw)} transcript words, {len(known)} placed")
    for i, a, b in diffs:
        print(f"  line {i}: script \"{a}\"  heard \"{b}\"")
    if not diffs: print("  Scribe heard every word as written.")


if __name__ == "__main__":
    main(*sys.argv[1:])
