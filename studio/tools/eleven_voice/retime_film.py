"""Make a film's sound.py / story.js follow new narration timings (after split_lines.py).

Usage: python retime_film.py <film_dir>
  - captions use the real word timings in lines.json ("words") instead of the letter-count estimate,
  - adds R(i, x): "x seconds into line i" of the previous voice, moved to the same word of the new voice,
    and rewrites every `L0(i) + x` (sound.py) and `L(i) + x` (story.js) to R(i, x), so events and cuts stay on
    the word they were placed on,
  - timeline.js exports RETIME (old and new word starts per line) for story.js.
Safe to run twice.
"""
import re, sys

fd = sys.argv[1]
s = open(f"{fd}/sound.py").read()
if "def R(" not in s:
    s = s.replace("""        words = m["text"].replace("...", "\\u2026").split()
        w = [0.35 + sum(c.isalpha() for c in x) * 0.11 for x in words]
        s, tt = sum(w), t
        for k, word in enumerate(words):
            d = m["dur"] * w[k] / s
""", """        words = m["text"].replace("...", "\\u2026").split()
        w = [0.35 + sum(c.isalpha() for c in x) * 0.11 for x in words]
        s, tt = sum(w), t
        for k, word in enumerate(words):
            d = m["dur"] * w[k] / s
            if "words" in m:                       # real word timings (ElevenLabs narrator)
                tt, d = t + m["words"][k][0], m["words"][k][1] - m["words"][k][0]
""", 1)
    assert "real word timings" in s, "caption loop not found"
    s = s.replace('L1 = lambda i: lines[i]["to"]\n', '''L1 = lambda i: lines[i]["to"]


def R(i, x):
    """x s into line i as placed for the previous voice -> the same word in the new voice."""
    m = META[i]
    if "old" not in m or x < 0:
        return L0(i) + x
    old, new = m["old"], [w[0] for w in m["words"]] + [m["dur"]]
    if x >= old[-1]:
        return L0(i) + new[-1] + (x - old[-1])
    return L0(i) + float(np.interp(x, old, new))


RETIME = {i: [m["old"], [w[0] for w in m["words"]] + [m["dur"]]] for i, m in META.items() if "old" in m}
''', 1)
    s = s.replace('export const BEATS = {json.dumps(beats)};\\n")',
                  'export const BEATS = {json.dumps(beats)};\\nexport const RETIME = {json.dumps(RETIME)};\\n")', 1)
    assert "export const RETIME" in s
    # move offsets inside lines onto the new words (only before the timeline is written and after: all uses)
    head, sep, tail = s.partition('def R(i, x):')
    tail = re.sub(r"\bL0\((\d+)\) \+ ([0-9.]+)", r"R(\1, \2)", tail)
    s = head + sep + tail
    open(f"{fd}/sound.py", "w").write(s)
j = open(f"{fd}/story.js").read()
if "RETIME" not in j:
    j = j.replace("import { DURATION, LINES, BEATS, CAPTIONS } from './timeline.js';",
                  "import { DURATION, LINES, BEATS, CAPTIONS, RETIME } from './timeline.js';", 1)
    j = re.sub(r"(const L = i => LINES\[i\]\.from, E = i => LINES\[i\]\.to, B = k => BEATS\[k\];)", r"""\1
// x s into line i as placed for the previous narrator -> the same word in the new one (RETIME from sound.py)
const R = (i, x) => {
  const r = RETIME[i]; if (!r || x < 0) return L(i) + x;
  const [o, n] = r; if (x >= o[o.length - 1]) return L(i) + n[n.length - 1] + (x - o[o.length - 1]);
  let k = 0; while (x > o[k + 1]) k++;
  const f = o[k + 1] > o[k] ? (x - o[k]) / (o[k + 1] - o[k]) : 0; return L(i) + n[k] + f * (n[k + 1] - n[k]);
};""", j, 1)
    assert "const R = " in j
    j = re.sub(r"\bL\((\d+)\) \+ ([0-9.]+)", r"R(\1, \2)", j)
    open(f"{fd}/story.js", "w").write(j)
print("retimed", fd)
