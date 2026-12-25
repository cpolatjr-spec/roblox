"""Timeline + soundtrack for "In This Town, Nobody Is Ever SAD".

Places the narration lines with pauses, writes timeline.js (line times, the start of every word, captions) and
renders the score + sound effects + voice mix to audio.wav.
Run: python3 films/nobody-sad/sound.py [master_gain_dB] [--timeline]   (aim for about -14.5 LUFS; it prints the loudness)
Without a voice take the line lengths are estimated, so shots can be planned before the voice exists.
"""
import json
import os
import subprocess
import sys

import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt, fftconvolve

FD = os.path.dirname(os.path.abspath(__file__))
VD = FD
SR = 48000
rng = np.random.default_rng(9)
TXT = [l.strip().split("|", 1)[1] for l in open(f"{FD}/script.txt") if "|" in l and not l.startswith("#")]
weight = lambda x: 0.35 + sum(c.isalpha() for c in x) * 0.11
META = {m["i"]: m for m in json.load(open(f"{FD}/lines.json"))} if os.path.exists(f"{FD}/lines.json") else {}
if len(META) < len(TXT):
    print("NO VOICE YET: estimated line lengths")
    META = {i: {"i": i, "speaker": "H", "text": x, "dur": sum(map(weight, x.split())) * 0.335 + 0.12 * x.count(".")} for i, x in enumerate(TXT, 1)}

# pause after each line (seconds)
_PAUSE = {1: .2, 2: .2, 3: .2, 4: .3, 5: .5, 6: .4, 7: .45, 8: .35, 9: .3, 10: .45, 11: .6, 12: .3, 13: .35, 14: .3, 15: .4, 16: .45, 17: .5, 18: .5, 19: .3, 20: .3, 21: 1.3, 22: .7, 23: .3, 24: .3, 25: .4, 26: .4,
          27: .4, 28: 1.2, 29: .5, 30: .9, 31: .5, 32: 3.7, 33: 1.2, 34: .45, 35: .45, 36: .35, 37: .35, 38: .5, 39: 1.0, 40: 1.0}
SEQ = [("P", 0.05, 0)] + [("L", i, _PAUSE.get(i, 0.2)) for i in range(1, len(TXT) + 1)]

G_, T_, R_, M_, Y_, P_ = "#ffd23f", "#7dffb0", "#ff5a4a", "#c8a0ff", "#ffb050", "#ff9ac8"      # bell gold, turtle, danger, monster, warm, funny
BL, YE, RE, GO = "#5ac8ff", "#ffd84a", "#ff6a5a", "#ffc850"
COLORS = {1: {"nobody": YE, "sad": BL}, 2: {"sad": BL, "bottle": BL, "gone": YE}, 3: {"bottle": BL}, 4: {"smile": YE, "police": YE, "rulers": YE, "sneezing": RE}, 5: {"never": RE}, 6: {"higher": BL, "lovely": YE}, 7: {"salt": BL}, 8: {"grandpa": GO, "bouncy": YE, "castle": YE}, 9: {"joke": GO, "sad": BL, "blue": BL}, 10: {"terrible": GO}, 11: {"bottle": BL, "sad": BL, "mine": GO},
          12: {"tear": BL, "public": RE}, 13: {"fainted": RE, "smiling": YE}, 14: {"smile": YE, "police": YE, "you": RE}, 15: {"dark": RE, "hand": BL}, 16: {"smiling": YE, "knees": RE}, 17: {"bottle": BL, "both": RE}, 18: {"bottles": BL, "giant": RE, "eyes": RE}, 19: {"red": RE, "wet": BL, "salt": BL}, 20: {"cried": BL}, 21: {"rule": RE, "wrong": GO}, 22: {"nobody": BL}, 23: {"kid": GO, "crying": BL}, 24: {"cried": BL, "bigger": RE},
          25: {"water": BL, "under": BL}, 26: {"hand": BL, "mine": GO}, 27: {"no": RE, "mine": GO}, 28: {"cried": BL, "loud": GO}, 29: {"stopped": GO}, 30: {"sad": BL, "whale": GO}, 31: {"laughed": YE, "every": BL, "bottle": BL}, 32: {"sadness": BL}, 33: {"one": YE, "tissue": YE}, 34: {"sandwich": GO, "thursday": YE}, 35: {"boy": GO}, 36: {"olly": BL, "broccoli": "#7ae07a"}, 37: {"sad": BL, "wrong": GO}, 38: {"joke": GO, "terrible": GO}, 39: {"angry": RE}}
_js = lambda p: json.load(open(p)) if os.path.exists(p) else {}
RAWW = _js(f"{FD}/adam-words.json")
WMAP = _js(f"{FD}/voice/wordmap.json")
def rawmap(i, x):
    """raw-take time x (seconds) of a word in narrator line i -> seconds from the start of the processed line"""
    segs = WMAP[str(i)]
    for r0, r1, o in segs:
        if x < r1: return round(o + max(0.0, x - r0) / 1.3 / 1.12, 3)
    return round(segs[-1][2] + (segs[-1][1] - segs[-1][0]) / 1.3 / 1.12, 3)
t = 0.0
lines, beats, caps = {}, {}, []
for kind, v, pause in SEQ:
    if kind == "P":
        t += v
    elif kind == "B":
        beats[v] = round(t, 3)
    else:
        m = META[v]
        lines[v] = {"from": round(t, 3), "to": round(t + m["dur"], 3), "speaker": m["speaker"], "text": m["text"]}
        words = m["text"].replace("...", "\u2026").split()
        w = [weight(x) for x in words]
        s, tt = sum(w), t
        starts = [rawmap(v, x) for x in RAWW[str(v)]] if str(v) in RAWW else None
        for k, word in enumerate(words):
            d = m["dur"] * w[k] / s
            if starts:
                tt = t + starts[k]; d = (starts[k + 1] if k + 1 < len(words) else m["dur"] - 0.3) - starts[k]
            key = "".join(c for c in word.lower() if c.isalpha())
            c = {"from": round(tt, 3), "to": round(tt + d + (0.3 if k == len(words) - 1 else 0), 3), "text": word.replace("'", "\u2019")}
            if key in COLORS.get(v, {}):
                c["color"] = COLORS[v][key]
            if m["speaker"] != "H":
                c["villain"] = True
            caps.append(c)
            tt += d
        t += m["dur"] + pause
DUR = round(t, 2)
print("duration", DUR, "s; beats", beats)
N = int(SR * DUR)
L0 = lambda i: lines[i]["from"]
WORDS = {}
for c in caps:
    pass
_k = 0
for i in sorted(lines, key=L0):
    nw = len(lines[i]["text"].replace("...", "\u2026").split())
    WORDS[i] = [c["from"] for c in caps[_k:_k + nw]]; _k += nw
def W(i, word, n=0):
    """start time of the n-th occurrence of `word` in line i"""
    ws = [("".join(ch for ch in w.lower() if ch.isalpha())) for w in lines[i]["text"].split()]
    hits = [k for k, w in enumerate(ws) if w == word]
    return WORDS[i][hits[n]]
L1 = lambda i: lines[i]["to"]


def load(path):
    sr, a = wavfile.read(path)
    a = a.astype(np.float32)
    if np.abs(a).max() > 2:
        a /= 32768.0
    return a.mean(1) if a.ndim > 1 else a


def lp(x, f, o=2): return sosfilt(butter(o, f, "low", fs=SR, output="sos"), x)
def hp(x, f, o=2): return sosfilt(butter(o, f, "high", fs=SR, output="sos"), x)
def bp(x, a, b, o=2): return sosfilt(butter(o, [a, b], "band", fs=SR, output="sos"), x)


def place(buf, sig, t0, g=1.0):
    i = int(t0 * SR); j = min(N, i + len(sig))
    if 0 <= i < j:
        buf[i:j] += sig[: j - i] * g


def reverb(x, sec=2.2, wet=0.3):
    n = int(sec * SR)
    ir = lp(rng.standard_normal(n).astype(np.float32) * np.exp(-np.linspace(0, 7, n)), 6000)
    y = fftconvolve(x, ir)[: len(x)]
    return x * (1 - wet) + y / (np.abs(y).max() + 1e-9) * wet * np.abs(x).max()


def note(m): return 440.0 * 2 ** ((m - 69) / 12)


def pad(ms, dur, amp=0.08, cut=1400, att=1.0, rel=1.2):
    n = int((dur + rel) * SR); tt = np.arange(n) / SR; out = np.zeros(n, np.float32)
    for m in ms:
        for det in (-0.12, 0, 0.11):
            out += (2 * ((tt * note(m + det) + rng.random()) % 1) - 1).astype(np.float32)
    out = lp(out, cut) / (len(ms) * 3)
    e = np.ones(n, np.float32); na = int(att * SR); e[:na] = np.linspace(0, 1, na) ** 1.5
    nr = int(rel * SR); e[-nr:] = np.linspace(1, 0, nr)
    return out * e * amp


def boom(g=1.0, f0=70, f1=32, ln=1.8):
    n = int(ln * SR); tt = np.arange(n) / SR
    f = f1 + (f0 - f1) * np.exp(-tt * 6)
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 2.2)
    return ((s + lp(rng.standard_normal(n), 900) * np.exp(-tt * 40) * 0.5) * g).astype(np.float32)


def noise_burst(ln, f_hp, decay, g):
    n = int(ln * SR)
    env = np.exp(-np.linspace(0, decay, n)) * np.minimum(1, np.arange(n) / (0.004 * SR))   # 4 ms attack: no hard click at the onset
    return (lp(hp(rng.standard_normal(n), f_hp), 7500) * env * g).astype(np.float32)


def tinkles(buf, t0, count, spread, g=1.0):
    for _ in range(count):
        tt0 = t0 + rng.exponential(spread)
        f = rng.uniform(2500, 9000); n = int(0.25 * SR); tt = np.arange(n) / SR
        place(buf, np.sin(2 * np.pi * f * tt) * np.exp(-tt * rng.uniform(12, 30)) * rng.uniform(0.03, 0.12) * g, tt0)


def shatter(buf, t0, g=1.0):
    place(buf, noise_burst(1.2, 1800, 6, 0.8 * g), t0)
    place(buf, boom(0.8 * g, 90, 40, 1.5), t0)
    tinkles(buf, t0 + 0.02, int(110 * g), 0.45, g)


def cracks(buf, t0, t1, n=60, g=1.0):
    for k in range(n):
        u = (k / n) ** 0.6
        c = noise_burst(0.05, 2500, 12, 1)
        place(buf, c * (0.15 + 0.35 * u) * g, t0 + u * (t1 - t0) + rng.random() * 0.03)


def ting(buf, t0, g=0.12):
    n = int(2.0 * SR); tt = np.arange(n) / SR
    place(buf, sum(np.sin(2 * np.pi * f * tt) * np.exp(-tt * d) for f, d in ((2093, 2.0), (3390, 3.0), (5530, 4.5))) * g, t0)


def whoosh(buf, t0, g=0.12):
    n = int(0.5 * SR); tt = np.linspace(0, 1, n)
    place(buf, bp(rng.standard_normal(n), 400, 3000) * np.sin(np.pi * tt) ** 2 * g, t0 - 0.25)


def sweep(f0, f1, ln, g):
    n = int(ln * SR); tt = np.linspace(0, 1, n)
    return (np.sin(2 * np.pi * np.cumsum(f0 + (f1 - f0) * tt) / SR) * np.sin(np.pi * tt) * g).astype(np.float32)


def steps(buf, t0, t1, every=0.42, g=0.35):
    tt0 = t0
    while tt0 < t1:
        n = int(0.12 * SR)
        place(buf, lp(rng.standard_normal(n), 700) * np.exp(-np.linspace(0, 9, n)) * g, tt0)
        tt0 += every


def crowd(buf, t0, ln, g=0.25):
    n = int(ln * SR); tt = np.linspace(0, 1, n)
    x = bp(rng.standard_normal(n), 300, 2500)
    am = 0.6 + 0.4 * lp(rng.standard_normal(n), 6) * 8
    place(buf, x * np.clip(am, 0, 2) * np.sin(np.pi * np.clip(tt * 1.2, 0, 1)) * g, t0)

def bell(buf, t0, g=0.12):
    n = int(2.5 * SR); tt = np.arange(n) / SR
    place(buf, sum(a * np.sin(2 * np.pi * f * tt) * np.exp(-tt * d) for f, a, d in ((523, 1, 1.4), (1046, .6, 2.2), (1318, .45, 3), (2093, .3, 4), (2790, .2, 6))) * g, t0)


def splash(buf, t0, g=0.3, ln=1.2):
    n = int(ln * SR); tt = np.linspace(0, 1, n)
    place(buf, (bp(rng.standard_normal(n), 300, 5000) * np.exp(-tt * 5) * g + lp(rng.standard_normal(n), 300) * np.exp(-tt * 8) * g).astype(np.float32), t0)


def roar(buf, t0, ln=2.5, g=0.5, f0=220, f1=80):
    n = int(ln * SR); tt = np.linspace(0, 1, n)
    f = f0 + (f1 - f0) * tt + 20 * np.sin(2 * np.pi * 6 * tt * ln)
    s = np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * 0.4 + np.sin(2 * np.pi * np.cumsum(f * 1.5) / SR) * 0.3
    s = lp(s + bp(rng.standard_normal(n), 200, 1500) * 0.6, 1800)
    place(buf, np.tanh(s * 2) * np.sin(np.pi * np.clip(tt * 1.3, 0, 1)) ** 0.5 * g, t0)


def bubbles(buf, t0, ln, count, g=0.06):
    for _ in range(count):
        tt0 = t0 + rng.uniform(0, ln); n = int(0.08 * SR); tt = np.arange(n) / SR
        f = rng.uniform(300, 1100)
        place(buf, np.sin(2 * np.pi * np.cumsum(f + 1800 * tt / 0.08) / SR) * np.exp(-tt * 40) * g * rng.uniform(0.4, 1), tt0)


def gull(buf, t0, g=0.06):
    for k in range(rng.integers(2, 4)):
        n = int(0.22 * SR); tt = np.linspace(0, 1, n)
        f = 2000 - 900 * tt + 60 * np.sin(2 * np.pi * 30 * tt)
        place(buf, np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * tt) * g, t0 + k * 0.27)


def creak(buf, t0, g=0.06):
    n = int(0.6 * SR); tt = np.linspace(0, 1, n)
    f = 180 + 70 * np.sin(np.pi * tt)
    s = np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * (rng.random(n) > 0.3)
    place(buf, bp(s.astype(np.float32), 300, 2000) * np.sin(np.pi * tt) * g, t0)


def wood_crash(buf, t0, g=0.5):
    for k in range(14):
        place(buf, noise_burst(0.12, 500, 10, g * rng.uniform(0.3, 1)), t0 + rng.exponential(0.12))
    place(buf, boom(g, 80, 35, 1.2), t0)


def clicks(buf, t0, t1, rate, g=0.05):
    """crab claws clicking on wood: short bright ticks at a random rate (per second)"""
    tt0 = t0
    while tt0 < t1:
        c = noise_burst(0.025, 2200, 14, 1) * rng.uniform(0.4, 1)
        place(buf, c * g, tt0); tt0 += rng.exponential(1 / rate)


def hiss(buf, t0, ln, g=0.1):
    n = int(ln * SR); tt = np.linspace(0, 1, n)
    place(buf, hp(rng.standard_normal(n), 3500) * np.sin(np.pi * tt) ** 0.7 * g, t0)


def fire(buf, t0, ln, g=0.2):
    n = int(ln * SR); tt = np.linspace(0, 1, n)
    x = lp(rng.standard_normal(n), 700) * 0.6                                                 # soft roar of the flames
    place(buf, x * np.clip(tt * 8, 0, 1) * np.clip((1 - tt) * 6, 0, 1) * g, t0)
    tk = t0 + 0.3                                                                           # gentle wood pops, a few per second
    while tk < t0 + ln - 0.5:
        place(buf, bp(rng.standard_normal(int(0.012 * SR)), 600, 2500) * np.hanning(int(0.012 * SR)) * g * rng.uniform(0.15, 0.4), tk)
        tk += rng.exponential(0.35)


def zap(buf, t0, g=0.08):
    place(buf, sweep(1400, 300, 0.25, g), t0)


def rumble(buf, t0, ln, g=0.3, f=45):
    n = int(ln * SR); tt = np.linspace(0, 1, n)
    x = lp(rng.standard_normal(n), 120) * 6 + np.sin(2 * np.pi * np.cumsum(f + 8 * np.sin(tt * 40)) / SR) * 0.4
    place(buf, x * np.clip(tt * 6, 0, 1) * np.clip((1 - tt) * 4, 0, 1) * g, t0)


def swirl(buf, t0, ln, g=0.25):
    """the whirlpool: a deep roaring wash that swells and swirls"""
    n = int(ln * SR); tt = np.linspace(0, 1, n)
    x = bp(rng.standard_normal(n), 120, 1400) * (0.7 + 0.3 * np.sin(2 * np.pi * tt * ln * 0.7)) + lp(rng.standard_normal(n), 90) * 4
    place(buf, x * np.sin(np.pi * tt) ** 0.6 * g, t0)


def fireball(buf, t0, g=0.25):
    place(buf, boom(g, 90, 35, 1.0), t0); place(buf, sweep(700, 180, 0.9, g * 0.25), t0 + 0.05)
    n = int(0.8 * SR); tt = np.linspace(0, 1, n); place(buf, bp(rng.standard_normal(n), 500, 4000) * np.sin(np.pi * tt) * g * 0.4, t0 + 0.05)


def clatter(buf, t0, count, spread, g=0.2):
    """bones / wood sticks clattering: short hollow knocks"""
    for _ in range(count):
        tk = t0 + rng.exponential(spread); f = rng.uniform(500, 1400); n = int(0.07 * SR); tt = np.arange(n) / SR
        place(buf, (np.sin(2 * np.pi * f * tt) * 0.6 + bp(rng.standard_normal(n), 800, 4000) * 0.5) * np.exp(-tt * 70) * g * rng.uniform(0.4, 1), tk)


def clang(buf, t0, g=0.15):
    n = int(1.4 * SR); tt = np.arange(n) / SR
    place(buf, sum(np.sin(2 * np.pi * f * tt) * np.exp(-tt * d) for f, d in ((620, 3), (1460, 4), (2380, 6), (3910, 8))) * g / 2, t0)
    place(buf, noise_burst(0.05, 2000, 12, g), t0)


def whisper(buf, t0, ln, g=0.06):
    n = int(ln * SR); tt = np.linspace(0, 1, n)
    x = bp(rng.standard_normal(n), 1800, 6000) * np.clip(lp(rng.standard_normal(n), 5) * 12 + 0.3, 0, 1)
    place(buf, x * np.sin(np.pi * tt) * g, t0)


def cheer(buf, t0, ln, g=0.3):
    crowd(buf, t0, ln, g)
    for k in range(6):
        n = int(0.5 * SR); tt = np.linspace(0, 1, n); f = rng.uniform(300, 600) * (1 + 0.3 * tt)
        place(buf, lp(np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)), 2200) * np.sin(np.pi * tt) * g * 0.12, t0 + rng.uniform(0, ln * 0.6))


json_words = {i: [[("".join(ch for ch in w.lower() if ch.isalpha())), round(x, 3)] for w, x in zip(lines[i]["text"].split(), WORDS[i])] for i in lines}
with open(f"{FD}/timeline.js", "w") as f:
    f.write("// Generated by sound.py: narration line times, word start times and word captions.\n")
    f.write(f"export const DURATION = {DUR};\nexport const LINES = {json.dumps(lines)};\nexport const WORDS = {json.dumps(json_words)};\n")
    f.write(f"export const CAPTIONS = {json.dumps(caps)};\n")
if "--timeline" in sys.argv:            # only write timeline.js (quick, before the voice or the mix is ready)
    sys.exit()

# ---------------- score: a music-box waltz in F that smiles a little too hard; harp, low choir and slow bells under water; the same tune comes back warm when the laugh breaks the lake ----------------
T_ = {"hook": 0.0, "nob": W(1, "nobody"), "whis": L0(2), "throw": W(2, "and"), "gone": W(2, "gone"), "ice": L0(3), "pol": L0(4), "gran": W(4, "grandma"), "rule": L0(5), "never": W(5, "never"), "high": L0(6), "mayor": W(6, "mayor"), "salt": L0(7), "weird": W(7, "which"), "gpa": L0(8), "castle": W(8, "they"), "joke": L0(9), "whale": W(9, "what"), "blue": W(9, "blue"), "terr": L0(10), "bot": L0(11), "but": W(11, "but"), "mine": W(11, "but", 1), "morn": L0(12), "tear": W(12, "one"), "pub": W(12, "in"),
      "faint": L0(13), "chase": L0(14), "may2": W(14, "the", 2), "thr2": W(14, "or"), "dark": L0(15), "hand": W(15, "and"), "knees": L0(16), "reach": L0(17), "took": W(17, "so"), "sank": L0(18), "eyes": W(18, "two"), "red": L0(19), "cried": L0(20), "ask": L0(21), "quiet": L1(21), "tiny": L0(22), "kid": L0(23), "else": W(23, "so"), "every": L0(24), "bigger": W(24, "every", 1), "water": L0(25), "more": W(25, "one"), "held": L0(26), "no": L0(27), "open": L0(28), "loud": W(28, "out"), "stopped": L0(29), "tell": L0(30), "wait": L1(30),
      "laugh": L0(31), "burst": W(31, "so"), "ride": W(31, "every"), "rain": L0(32), "all": W(32, "and"), "tissue": L0(33), "sand": L0(34), "thu": W(34, "he"), "shrink": L0(35), "boy": W(35, "until"), "olly": L0(36), "brocc": W(36, "he", 1), "now": L0(37), "sits": W(37, "and"), "tells": L0(38), "still": W(38, "its"), "next": L0(39), "angry": W(39, "nobody")}
music = np.zeros(N, np.float32)
F_, BB, C7, DM, AM = [41, 53, 57, 60, 65], [46, 53, 58, 62, 65], [48, 52, 58, 60, 64], [38, 50, 53, 57, 62], [45, 52, 57, 60, 64]
DEEPA, DEEPB, FEAR, FEAR2 = [38, 45, 50, 53, 57], [34, 46, 50, 53, 58], [36, 42, 48, 51, 54], [37, 43, 49, 52, 55]
BIG, BIGB = [41, 48, 53, 57, 60, 65, 69], [46, 53, 58, 62, 65, 70, 74]
cues = [("hook", "nob", FEAR, .12, 1300), ("nob", "whis", FEAR2, .13, 1500), ("whis", "ice", F_, .10, 2200), ("ice", "pol", BB, .10, 2200), ("pol", "gran", C7, .10, 2000), ("gran", "rule", F_, .10, 2200), ("rule", "high", FEAR, .11, 900), ("high", "salt", C7, .09, 2000), ("salt", "gpa", DM, .10, 1500), ("gpa", "castle", DM, .11, 1200), ("castle", "joke", F_, .10, 2400), ("joke", "whale", BB, .11, 1800), ("whale", "blue", C7, .10, 1800), ("blue", "bot", F_, .11, 2000), ("bot", "but", DM, .11, 1300), ("but", "mine", BB, .11, 1400), ("mine", "morn", AM, .11, 1500),
        ("morn", "tear", F_, .08, 1800), ("tear", "pub", DM, .10, 1000), ("faint", "chase", C7, .07, 1500), ("chase", "may2", FEAR2, .13, 1900), ("may2", "thr2", C7, .10, 1500), ("thr2", "dark", FEAR, .13, 1700), ("dark", "hand", FEAR, .12, 700), ("hand", "knees", FEAR2, .17, 1800), ("knees", "reach", FEAR, .09, 900), ("reach", "took", FEAR2, .14, 1500), ("took", "sank", FEAR, .17, 2000), ("sank", "eyes", DEEPA, .13, 1000), ("eyes", "red", FEAR, .16, 1300), ("red", "cried", DEEPA, .13, 1100), ("cried", "ask", DEEPB, .14, 1300), ("ask", "quiet", AM, .09, 900),
        ("tiny", "kid", DEEPB, .09, 900), ("kid", "else", BB, .12, 1500), ("else", "every", DM, .12, 1400), ("every", "bigger", DEEPA, .13, 1400), ("bigger", "water", FEAR, .16, 1900), ("water", "more", FEAR2, .15, 1900), ("more", "held", FEAR, .12, 1200), ("held", "no", DEEPB, .13, 1500), ("no", "open", AM, .10, 1300), ("open", "loud", DM, .12, 1500), ("loud", "stopped", BB, .15, 2200), ("stopped", "tell", C7, .11, 1500), ("tell", "wait", F_, .08, 1600),
        ("laugh", "burst", C7, .13, 2600), ("burst", "ride", BIGB, .18, 3400), ("ride", "rain", BIG, .20, 3800), ("rain", "all", BIGB, .14, 2600), ("all", "tissue", DM, .13, 2200), ("tissue", "sand", BB, .10, 2000), ("sand", "shrink", C7, .10, 2000), ("shrink", "boy", BIG, .14, 2800), ("boy", "olly", BB, .13, 2200), ("olly", "brocc", F_, .10, 2200), ("brocc", "now", C7, .09, 2000), ("now", "sits", DM, .11, 1700), ("sits", "tells", BB, .12, 2100), ("tells", "still", F_, .12, 2300), ("still", "next", BIG, .13, 2500), ("next", "angry", FEAR, .13, 1300), ("angry", None, FEAR2, .18, 2000)]
at = lambda k: DUR if k is None else T_[k] if isinstance(k, str) else k
for t0, t1, ns, amp, cut in cues:
    place(music, pad(ns, max(0.5, at(t1) - at(t0)), amp, cut), at(t0))
def flute(m, ln, g):
    """bamboo flute: breathy, scoops up into the note, slow vibrato at the end"""
    n = int(ln * SR); u = np.linspace(0, 1, n); tt = np.arange(n) / SR
    f = note(m) * (1 - .055 * np.exp(-tt * 14) + .007 * np.sin(2 * np.pi * 5.2 * tt) * np.clip(u * 2 - .5, 0, 1)); ph = 2 * np.pi * np.cumsum(f) / SR; a = np.clip(tt / .05, 0, 1) * np.clip((1 - u) * 5, 0, 1)
    br = bp(rng.standard_normal(n), 1200, 5200) * (.25 * np.exp(-tt * 12) + .05)
    return ((np.sin(ph) + .28 * np.sin(2 * ph) + .10 * np.sin(3 * ph) + br) * a * g).astype(np.float32)
def choir(ns, t0, ln, g):
    """an 'ooh' choir: detuned voices through two vowel bands"""
    n = int(ln * SR); tt = np.arange(n) / SR; x = np.zeros(n, np.float32)
    for m in ns:
        for det in (-.09, .02, .1):
            f = note(m + det) * (1 + .004 * np.sin(2 * np.pi * (4.6 + det * 3) * tt)); x += (2 * ((np.cumsum(f) / SR + rng.random()) % 1) - 1).astype(np.float32)
    x = bp(x, 300, 700) + .4 * bp(x, 900, 1300); e = np.clip(tt / .35, 0, 1) * np.clip((ln - tt) / .5, 0, 1)
    place(music, (x * e / len(ns) * g).astype(np.float32), t0)
def horn(m, ln, g):
    """a warm brass note that opens up"""
    n = int(ln * SR); u = np.linspace(0, 1, n); tt = np.arange(n) / SR; f = note(m) * (1 + .003 * np.sin(2 * np.pi * 5 * tt) * u); ph = 2 * np.pi * np.cumsum(f) / SR; a = np.clip(u * 7, 0, 1) * np.clip((1 - u) * 5, 0, 1)
    return (sum(np.sin(k * ph) / k ** (1.9 - .6 * a) for k in range(1, 8)) * a * g).astype(np.float32)
def harp(f, g):
    n = int(1.8 * SR); tt = np.arange(n) / SR; e = np.exp(-tt * 3.0) * np.minimum(1, np.arange(n) / (0.003 * SR)); bend = 1 + .012 * np.exp(-tt * 18)
    ph = 2 * np.pi * np.cumsum(f * bend) / SR
    return ((np.sin(ph) + .5 * np.sin(2 * ph) * np.exp(-tt * 4) + .3 * np.sin(3 * ph) * np.exp(-tt * 7) + .15 * np.sin(5 * ph) * np.exp(-tt * 12)) * e * g).astype(np.float32)
def taiko(t0, g=.3, hi=False):
    place(music, boom(g, 150 if hi else 95, 62 if hi else 44, .7), t0)
def uke(m, g):
    """a small nylon string: round, short"""
    n = int(.8 * SR); tt = np.arange(n) / SR; ph = 2 * np.pi * np.cumsum(note(m) * (1 + .006 * np.exp(-tt * 40))) / SR
    return ((sum(np.sin(k * ph) / k ** 1.7 * np.exp(-tt * (4.5 + 2.2 * k)) for k in range(1, 6)) + lp(rng.standard_normal(n), 1400) * np.exp(-tt * 120) * .5) * np.minimum(1, tt / .003) * g).astype(np.float32)
def box(m, ln, g):
    """a squeeze box: two reeds that beat against each other"""
    n = int(ln * SR); u = np.linspace(0, 1, n); tt = np.arange(n) / SR; o = np.zeros(n)
    for d in (-.07, .07):
        ph = 2 * np.pi * note(m + d) * tt; o += sum(np.sin(k * ph) / k ** 1.15 for k in (1, 2, 3, 4, 5, 6, 8))
    return (lp(o, 2600) * np.clip(tt / .05, 0, 1) * np.clip((1 - u) * 7, 0, 1) * (.85 + .15 * np.sin(2 * np.pi * 5 * tt)) * g * .5).astype(np.float32)
def glock(m, g):
    n = int(1.4 * SR); tt = np.arange(n) / SR; f = note(m); return ((np.sin(2 * np.pi * f * tt) * np.exp(-tt * 4) + .35 * np.sin(2 * np.pi * f * 2.76 * tt) * np.exp(-tt * 11)) * np.minimum(1, tt / .002) * g).astype(np.float32)
def kick(t0, g=.3): place(music, boom(g, 105, 50, .4), t0)
def clop(t0, g=.2):
    n = int(.07 * SR); tt = np.arange(n) / SR; place(music, ((np.sin(2 * np.pi * 820 * tt) + .5 * np.sin(2 * np.pi * 1330 * tt)) * np.exp(-tt * 75) * g * .5).astype(np.float32), t0)
def brush(t0, g=.08):
    n = int(.11 * SR); tt = np.arange(n) / SR; place(music, (bp(rng.standard_normal(n), 2600, 9000) * np.exp(-tt * 38) * g).astype(np.float32), t0)
# arpeggios: music box (g), nylon string (u), harp (h)
WF, WB, WC, WD, WA = [77, 81, 84], [77, 82, 86], [76, 82, 84], [74, 77, 81], [72, 76, 81]
for a0, a1, arp, step, g, v in (("hook", "nob", [77, 81, 84, 81], .19, .045, "g"), ("nob", "whis", [78, 81, 84, 81], .19, .045, "g"), ("whis", "ice", WF, .19, .06, "g"), ("ice", "pol", WB, .19, .055, "g"), ("pol", "gran", [60, 64, 67, 70], .16, .11, "u"), ("gran", "rule", WF, .17, .05, "g"), ("rule", "never", [74, 73, 69], .42, .04, "g"), ("high", "salt", WC, .19, .055, "g"), ("salt", "gpa", [62, 65, 69, 74, 69, 65], .2, .09, "u"), ("gpa", "castle", WD, .4, .05, "g"), ("castle", "joke", [65, 69, 72, 77, 72, 69], .115, .12, "u"),
                                ("joke", "whale", [58, 62, 65, 70, 65, 62], .19, .09, "u"), ("whale", "blue", [60, 64, 67], .27, .07, "u"), ("terr", "bot", WF, .24, .05, "g"), ("bot", "but", [50, 57, 62, 65, 69, 65], .24, .09, "h"), ("but", "mine", [46, 53, 58, 62, 65, 62], .22, .09, "h"), ("mine", "morn", [45, 52, 57, 60, 64, 69], .19, .10, "h"), ("morn", "tear", WF, .19, .05, "g"), ("chase", "may2", [62, 65, 68, 71, 68, 65], .085, .13, "u"), ("dark", "hand", [77, 76, 74, 73, 71, 69, 67], .15, .045, "g"),
                                ("sank", "eyes", [50, 57, 62, 65, 69, 74, 69, 65], .17, .09, "h"), ("red", "cried", [50, 57, 62, 65], .3, .08, "h"), ("cried", "ask", [46, 53, 58, 62, 65, 70], .22, .09, "h"), ("tiny", "kid", WB, .42, .05, "g"), ("kid", "else", [58, 62, 65, 70, 74, 70], .16, .10, "h"), ("else", "every", [50, 57, 62, 65, 69, 65], .2, .09, "h"), ("every", "bigger", [50, 53, 57, 62], .13, .10, "h"), ("held", "no", [46, 53, 58, 65], .27, .09, "h"), ("open", "loud", [50, 57, 62, 69, 74, 69], .16, .10, "h"),
                                ("loud", "stopped", [58, 65, 70, 74, 77, 82, 77, 74], .125, .11, "h"), ("stopped", "tell", [60, 64, 70, 76], .24, .08, "h"), ("tell", "wait", [60, 65, 69], .27, .08, "u"), ("burst", "ride", [70, 74, 77, 82, 86, 82], .095, .06, "g"), ("ride", "rain", [77, 81, 84, 89, 93, 89, 84, 81], .11, .07, "g"), ("ride", "rain", [53, 60, 65, 69, 72, 77], .11, .12, "h"), ("rain", "all", [82, 86, 89, 94], .13, .05, "g"), ("all", "tissue", [50, 57, 62, 65, 69, 65], .17, .09, "h"), ("tissue", "sand", [58, 62, 65], .22, .09, "u"), ("sand", "shrink", [60, 64, 67, 70], .18, .09, "u"),
                                ("shrink", "boy", [77, 81, 84, 89], .11, .05, "g"), ("boy", "olly", [58, 62, 65, 70, 74, 70], .2, .09, "h"), ("olly", "brocc", [65, 69, 72, 77, 72, 69], .15, .11, "u"), ("brocc", "now", [60, 64, 67], .2, .09, "u"), ("now", "sits", [50, 57, 62, 65, 69, 65], .25, .09, "h"), ("sits", "tells", [58, 62, 65, 70, 74, 70], .21, .09, "h"), ("tells", "still", WF, .19, .055, "g"), ("still", "next", [65, 69, 72, 77, 81, 77], .16, .10, "h"), ("next", "angry", [77, 76, 73, 70], .16, .045, "g")):
    tt0, k = at(a0), 0
    while tt0 < at(a1) - .05:
        m = arp[k % len(arp)]; gg = g * (1 if k % 3 == 0 else .72); place(music, uke(m, gg) if v == "u" else harp(note(m), gg) if v == "h" else glock(m, gg), tt0); k += 1; tt0 += step
# the tune: music box in the smiling town, flute when it is sad, both when the lake bursts
TUNE = [(72, .38), (77, .38), (81, .57), (79, .19), (77, .38), (76, .38), (77, .8)]
for a0, seq, g, v in (("whis", TUNE, .07, "b"), ("gran", [(84, .3), (81, .3), (77, .6)], .05, "x"), ("high", TUNE[:4] + [(82, .7)], .06, "b"), ("castle", [(77, .23), (81, .23), (84, .23), (81, .23), (89, .5)], .05, "x"), ("joke", [(70, .4), (74, .4), (77, .9)], .05, "f"), ("bot", [(69, .5), (74, .5), (77, 1.0)], .05, "f"), ("mine", [(72, .4), (76, .4), (81, 1.0)], .055, "f"), ("red", [(74, .7), (77, .6), (76, 1.1)], .05, "f"), ("cried", [(70, .6), (74, .5), (77, 1.0)], .055, "f"), ("else", [(77, .5), (74, .5), (69, .8)], .05, "f"),
                      ("no", [(69, .5), (72, .4), (76, .8)], .05, "f"), ("loud", [(77, .4), (82, .4), (86, 1.0)], .06, "f"), ("ride", [(72, .2), (77, .2), (81, .4), (79, .15), (77, .25), (84, 1.4)], .075, "f"), ("ride", [(84, .2), (89, .2), (93, .4), (91, .15), (89, .25), (96, 1.2)], .07, "b"), ("all", [(74, .4), (77, .4), (81, .8)], .055, "f"), ("boy", TUNE, .05, "f"), ("olly", TUNE[:5], .05, "x"), ("sits", [(70, .5), (74, .5), (77, .9)], .05, "f"), ("tells", TUNE, .065, "b"), ("next", [(72, .2), (77, .2), (80, .5)], .06, "b")):
    x = at(a0)
    for m, ln in seq: place(music, flute(m, ln + .12, g) if v == "f" else box(m, ln + .08, g) if v == "x" else glock(m + (0 if m > 82 else 12), g), x); x += ln
for a0, seq, g in (("hook", [(36, .74), (42, .8)], .11), ("rule", [(36, 1.0), (37, 1.0)], .08), ("chase", [(37, .4), (43, .4), (49, .7)], .09), ("hand", [(36, .45), (37, .45), (42, 1.1)], .13), ("reach", [(37, .8), (36, .8)], .10), ("took", [(36, .3), (42, .9)], .12), ("eyes", [(36, .7), (37, 1.0)], .12), ("bigger", [(38, .3), (42, .3), (48, .7)], .12), ("water", [(37, .7), (43, .7), (49, .7)], .11), ("burst", [(46, .3), (53, .4)], .13), ("ride", [(53, .4), (57, .4), (60, .5), (65, 1.2)], .11), ("shrink", [(53, .3), (57, .3), (60, .5)], .07), ("angry", [(36, .6), (37, 1.4)], .13)):
    x = at(a0)
    for m, ln in seq: place(music, horn(m, ln + .25, g), x); place(music, horn(m - 12, ln + .25, g * .6), x); x += ln
for ns, a, b, g in (([48, 54, 60], "hook", "whis", .55), ([48, 54, 60], "never", "high", .4), ([50, 57, 62], "bot", "morn", .28), ([36, 42, 48, 51], "dark", "knees", .7), ([37, 43, 49], "reach", "sank", .6), ([50, 57, 62, 65], "sank", "eyes", .5), ([36, 42, 48, 54], "eyes", "red", .8), ([50, 57, 62], "red", "cried", .5), ([46, 53, 58, 62], "cried", "ask", .6), ([46, 53, 58, 62], "kid", "else", .55), ([50, 53, 57], "else", "bigger", .4), ([36, 42, 48, 51], "bigger", "held", .7), ([46, 53, 58, 65], "held", "no", .5),
                    ([58, 62, 65, 70], "loud", "stopped", .6), ([53, 60, 65, 69, 72], "burst", "rain", .95), ([58, 62, 65], "rain", "tissue", .5), ([58, 62, 65, 70], "boy", "olly", .45), ([53, 57, 60], "sits", "tells", .4), ([36, 42, 48, 51], "next", None, .8)):
    choir(ns, at(a), at(b) - at(a), g * .28)
# the beat, in three: K = low drum, c = wooden clop, b = brush, T = big drum
for t0, t1, bpm, g, pat in (("hook", "whis", 80, .42, "T..T.."), ("whis", "pol", 158, .24, "K.c.c."), ("pol", "gran", 112, .30, "KcKc"), ("gran", "rule", 158, .22, "K.c.c."), ("high", "salt", 158, .24, "K.c.c."), ("salt", "gpa", 100, .16, "K..c.."), ("castle", "joke", 168, .34, "KbcbKbcc"), ("morn", "tear", 158, .18, "K.c.c."), ("chase", "may2", 176, .38, "TbKbKbKb"), ("may2", "thr2", 112, .28, "K.c."), ("hand", "knees", 66, .46, "T.T."), ("reach", "sank", 84, .40, "T.T.TK"), ("every", "bigger", 100, .26, "K.K."), ("bigger", "water", 140, .40, "TKTK"), ("water", "more", 132, .36, "T.KKT.K."),
                            ("burst", "ride", 170, .42, "TKTK"), ("ride", "rain", 85, .46, "T.K.T.KK"), ("shrink", "boy", 150, .22, "K.c.c."), ("olly", "now", 120, .26, "K.cbK.cc"), ("tells", "next", 158, .22, "K.c.c."), ("next", None, 72, .46, "T.T.")):
    tt0, k = at(t0), 0
    while tt0 < at(t1) - .08:
        c = pat[k % len(pat)]; h = rng.uniform(.85, 1.05)
        if c == "K": kick(tt0, g * h)
        elif c == "T": taiko(tt0, g * h)
        elif c == "c": clop(tt0, g * .6 * h)
        elif c == "b": brush(tt0, g * .4 * h)
        k += 1; tt0 += 30 / bpm
RISE = [(at(k) - ln, at(k)) for k, ln in (("nob", .6), ("rule", .5), ("chase", .4), ("hand", .8), ("took", .6), ("eyes", .6), ("bigger", .7), ("water", .5), ("loud", .7), ("burst", .5), ("ride", .7), ("angry", .7))]
for t0, t1 in RISE:
    n = int(max(.2, t1 - t0) * SR); tt = np.linspace(0, 1, n)
    place(music, (lp(rng.standard_normal(n), 3500) * tt ** 3 * .08 + np.sin(2 * np.pi * np.cumsum(180 + 620 * tt ** 2) / SR) * tt ** 2 * .04).astype(np.float32), t0)
_tt = np.arange(N) / SR
q = at
_q = [(0, 1), (q("pub"), 1), (q("pub") + .12, 0), (q("faint"), 0), (q("faint") + .1, .7), (q("chase"), 1), (q("ask"), .9), (q("quiet") - .1, .5), (q("quiet") + .1, .05), (q("tiny"), .15), (q("tiny") + .4, .7), (q("kid"), 1), (q("tell"), .9), (q("wait") - .05, .8), (q("wait") + .05, 0), (q("laugh") - .02, 0), (q("laugh"), 1), (q("ride"), 1.15), (q("rain"), 1), (DUR, 1)]
music *= np.interp(_tt, [a for a, _ in _q], [b for _, b in _q]).astype(np.float32)
i = int((DUR - .35) * SR); music[i:] *= np.linspace(1, 0, N - i).clip(0, 1)
music = reverb(music, 2.4, 0.28)
sfx = np.zeros(N, np.float32)
def thump(t0, g=.5):
    place(sfx, boom(g, 110, 45, .5), t0); place(sfx, noise_burst(.06, 400, 14, g * .5), t0)
def shimmer(t0, ln=1.2, g=.3, n=30):
    tinkles(sfx, t0, n, ln / 3, g)
def magic(t0, g=.06, f0=300, f1=1800, ln=.6):
    place(sfx, sweep(f0, f1, ln, g), t0); tinkles(sfx, t0 + ln * .5, 12, .15, g * 4)
def crackle(t0, ln, g=.12):
    x = t0
    while x < t0 + ln:
        place(sfx, noise_burst(.03, 2500, 16, g * rng.uniform(.3, 1)), x); x += rng.exponential(.04)
def lightning_hit(t0, g=.6):
    crackle(t0 - .25, .35, g * .3); place(sfx, noise_burst(.5, 800, 7, g * .7), t0); place(sfx, boom(g, 90, 30, 1.6), t0)
def frost(t0, g=.15):
    n = int(1.2 * SR); u = np.linspace(0, 1, n); place(sfx, hp(rng.standard_normal(n), 4000) * np.sin(np.pi * u) * g, t0); tinkles(sfx, t0, 25, .3, .5)
def flap(t0, ln, rate=5, g=.08):
    x = t0
    while x < t0 + ln:
        place(sfx, noise_burst(.08, 300, 10, g * rng.uniform(.6, 1)), x); x += 1 / rate
def laughs(t0, ln, g=.25):
    crowd(sfx, t0, ln, g)
    for k in range(10):
        n = int(.18 * SR); u = np.linspace(0, 1, n); f = rng.uniform(220, 520)
        for r in range(3): place(sfx, lp(np.sign(np.sin(2 * np.pi * f * np.arange(n) / SR)), 1800) * np.sin(np.pi * u) * g * .05, t0 + rng.uniform(0, ln * .7) + r * .2)
def wind(t0, ln, g=.06):
    n = int(ln * SR); u = np.linspace(0, 1, n); x = bp(rng.standard_normal(n), 200, 1200) * (0.6 + 0.4 * np.sin(2 * np.pi * u * ln * .3))
    place(sfx, x * np.clip(u * 5, 0, 1) * np.clip((1 - u) * 5, 0, 1) * g, t0)
def hoot(t0, g=.05):
    for k in range(2):
        n = int(.3 * SR); u = np.linspace(0, 1, n); place(sfx, np.sin(2 * np.pi * np.cumsum(420 - 60 * u) / SR) * np.sin(np.pi * u) * g, t0 + k * .4)
room = lp(rng.standard_normal(N).astype(np.float32), 300) * 0.035
place(sfx, room, 0)
def heart(t0, g=.3):
    thump(t0, g); thump(t0 + .18, g * .7)
def birds(t0, ln, g=.03):
    x = t0
    while x < t0 + ln:
        n = int(.09 * SR); u = np.linspace(0, 1, n); f = rng.uniform(2600, 4200)
        for r in range(rng.integers(2, 5)): place(sfx, np.sin(2 * np.pi * np.cumsum(f + 700 * np.sin(np.pi * u)) / SR) * np.sin(np.pi * u) * g, x + r * .12)
        x += rng.exponential(.5) + .25
def blade(t0, g=.12, ln=.7):
    """a sword leaving its sheath: a bright metal scrape that rings out"""
    n = int(ln * SR); u = np.linspace(0, 1, n); tt = np.arange(n) / SR
    place(sfx, (bp(rng.standard_normal(n), 2600, 8000) * np.sin(np.pi * np.clip(u * 1.6, 0, 1)) * .5 + sum(np.sin(2 * np.pi * f * tt) * np.exp(-tt * d) for f, d in ((3150, 4), (4720, 6), (6300, 8))) * np.clip(u * 5, 0, 1) * .22) * g, t0)
def cut(t0, g=.2):
    whoosh(sfx, t0 + .1, g); blade(t0 + .05, g * .6, .5); thump(t0 + .12, g * 1.4)
def petals(t0, g=.3):
    shimmer(t0, 1.6, g, 34); n = int(1.3 * SR); u = np.linspace(0, 1, n); place(sfx, bp(rng.standard_normal(n), 900, 4200) * np.sin(np.pi * u) ** 2 * g * .22, t0)
def templebell(t0, g=.2):
    n = int(3.2 * SR); tt = np.arange(n) / SR
    place(sfx, sum(a * np.sin(2 * np.pi * f * tt + b) * np.exp(-tt * d) for f, a, d, b in ((146, 1, .9, 0), (293, .7, 1.3, 1), (351, .5, 1.6, 2), (587, .35, 2.4, 0), (880, .2, 3.2, 1))) * np.minimum(1, tt / .004) * g, t0)
def sob(t0, g=.05):
    for k in range(3):
        n = int(.2 * SR); u = np.linspace(0, 1, n); place(sfx, lp(np.sign(np.sin(2 * np.pi * np.cumsum(330 - 70 * u) / SR)), 1200) * np.sin(np.pi * u) * g, t0 + k * .3)
def bowl(t0, g=.1):
    n = int(.6 * SR); tt = np.arange(n) / SR; place(sfx, sum(np.sin(2 * np.pi * f * tt) * np.exp(-tt * d) for f, d in ((880, 9), (2210, 14), (3950, 22))) * g / 2, t0); place(sfx, noise_burst(.04, 500, 12, g), t0)
def pop(t0, g=.09):
    place(sfx, sweep(500, 900, .12, g), t0)
def growl(t0, ln=1.2, g=.3, f=70):
    roar(sfx, t0, ln, g, f * 1.5, f)
def mew(t0, g=.05):
    """tiny Grim: a short high growl that turns up at the end"""
    n = int(.34 * SR); u = np.linspace(0, 1, n); f = 420 + 260 * np.sin(np.pi * u) ** 2 + 30 * np.sin(2 * np.pi * 28 * u)
    place(sfx, lp(np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)), 1700) * np.sin(np.pi * u) * g, t0)
def screech(t0, g=.08, ln=.8):
    n = int(ln * SR); u = np.linspace(0, 1, n); f = 1500 - 700 * u + 90 * np.sin(2 * np.pi * 34 * u)
    place(sfx, (np.sin(2 * np.pi * np.cumsum(f) / SR) * .6 + bp(rng.standard_normal(n), 1200, 3600) * .5) * np.sin(np.pi * np.clip(u * 1.2, 0, 1)) * g, t0)
def stomp(t0, g=.8):
    place(sfx, boom(g, 75, 26, 1.5), t0); place(sfx, noise_burst(.5, 120, 8, g * .35), t0); clatter(sfx, t0 + .1, 7, .12, g * .12)
def scream(t0, ln, g=.3):
    crowd(sfx, t0, ln, g)
    for k in range(9):
        n = int(.7 * SR); u = np.linspace(0, 1, n); f = rng.uniform(520, 980) * (1 + .25 * np.sin(np.pi * u))
        place(sfx, lp(np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)), 2600) * np.sin(np.pi * u) * g * .07, t0 + rng.uniform(0, max(.1, ln * .6)))
def beamsnd(t0, ln, g=.2):
    n = int(ln * SR); u = np.linspace(0, 1, n); tt = np.arange(n) / SR
    place(sfx, (np.sin(2 * np.pi * 110 * tt + 3 * np.sin(2 * np.pi * 55 * tt)) * .5 + np.sin(2 * np.pi * 660 * tt + 2 * np.sin(2 * np.pi * 9 * tt)) * .18 + bp(rng.standard_normal(n), 900, 5000) * .35) * np.clip(u * 12, 0, 1) * np.clip((1 - u) * 8, 0, 1) * g, t0)
def chain(t0, ln=.8, g=.16, rate=22):
    """a chain running out: many small bright metal ticks, denser in the middle"""
    x = t0
    while x < t0 + ln:
        f = rng.uniform(1900, 4600); n = int(.09 * SR); tt = np.arange(n) / SR
        place(sfx, (np.sin(2 * np.pi * f * tt) * .5 + np.sin(2 * np.pi * f * 1.51 * tt) * .3 + bp(rng.standard_normal(n), 1500, 6000) * .35) * np.exp(-tt * 55) * np.minimum(1, tt / .002) * g * rng.uniform(.35, 1), x); x += rng.exponential(1 / rate)
def spin(t0, ln, g=.2, r0=2.5, r1=4.5):
    x = t0
    while x < t0 + ln:
        whoosh(sfx, x + .25, g); x += 1 / (r0 + (r1 - r0) * (x - t0) / ln)
def bars(t0, g=.5):
    """a heavy iron cell door falling shut"""
    place(sfx, boom(g, 95, 34, 1.6), t0); clang(sfx, t0, g * .5); clang(sfx, t0 + .035, g * .35); place(sfx, noise_burst(.25, 500, 9, g * .6), t0)
    n = int(2.6 * SR); tt = np.arange(n) / SR; place(sfx, sum(np.sin(2 * np.pi * f * tt) * np.exp(-tt * d) for f, d in ((98, 1.6), (196, 2), (311, 2.6), (523, 3.4))) * g * .16, t0)
def heavy(t0, t1, every=.55, g=.5):
    while t0 < t1: stomp(t0, g); t0 += every
def munch(t0, k=4, g=.25):
    for i in range(k): place(sfx, noise_burst(.07, 500, 9, g), t0 + i * .19); place(sfx, boom(g * .5, 160, 90, .15), t0 + i * .19)
def baa(t0, g=.06):
    n = int(.6 * SR); u = np.linspace(0, 1, n); f = 430 - 60 * u + 30 * np.sin(2 * np.pi * 9 * u * .6)
    place(sfx, bp(np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)).astype(np.float32), 500, 2600) * np.sin(np.pi * u) ** .6 * (.7 + .3 * np.sin(2 * np.pi * 14 * u)) * g, t0)
def tok(t0, g=.5, f=950):
    """two fingers on a forehead / on wood: a warm hollow knock"""
    n = int(.16 * SR); tt = np.arange(n) / SR; place(sfx, ((np.sin(2 * np.pi * f * tt) + .6 * np.sin(2 * np.pi * f * 1.52 * tt)) * np.exp(-tt * 46) * g * .5).astype(np.float32), t0); place(sfx, noise_burst(.03, 600, 16, g * .35), t0)
def clack(t0, g=.8):
    """two masks hit: hard dry wood, then a deep ring"""
    for d, f in ((0, 1250), (.012, 1720)): tok(t0 + d, g, f)
    place(sfx, noise_burst(.12, 900, 12, g * .7), t0); place(sfx, boom(g, 120, 38, 1.6), t0); ting(sfx, t0 + .02, g * .18); shimmer(t0 + .03, 1.2, g * .5, 34)
def rattle(t0, ln, g=.12, rate=26):
    """wooden masks shaking on their pegs"""
    x = t0
    while x < t0 + ln: tok(x, g * rng.uniform(.3, 1), rng.uniform(520, 1500)); x += rng.exponential(1 / rate)
def suckin(t0, ln, g=.3):
    n = int(ln * SR); u = np.linspace(0, 1, n); place(sfx, (bp(rng.standard_normal(n), 300, 2600) * u ** 1.6 * g + np.sin(2 * np.pi * np.cumsum(160 + 900 * u ** 2.2) / SR) * u ** 1.4 * g * .28).astype(np.float32) * np.clip((1 - u) * 30, 0, 1), t0); thump(t0 + ln, g * 1.6)
def snowstep(t0, t1, every=.3, g=.2):
    while t0 < t1: place(sfx, bp(rng.standard_normal(int(.13 * SR)), 900, 3600) * np.hanning(int(.13 * SR)) * g, t0); t0 += every
def clap_(t0, g=.35):
    place(sfx, noise_burst(.09, 700, 11, g), t0); place(sfx, noise_burst(.4, 900, 9, g * .16), t0 + .03)
def crickets(t0, n):
    """an awkward silence"""
    tt = np.arange(int(.05 * SR)) / SR
    for k in range(n):
        for j in range(3): place(sfx, np.sin(2 * np.pi * 4300 * tt) * np.sin(np.pi * tt / .05) * .05, t0 + k * .42 + j * .062)
def shh(t0, ln, g=.2, lo=1500, hi=7000):
    """sand running: soft hiss that swells and dies"""
    n = int(max(.1, ln) * SR); u = np.linspace(0, 1, n); x = bp(rng.standard_normal(n), lo, hi) * (.8 + .2 * lp(rng.standard_normal(n), 14) * 12)
    place(sfx, (x * np.clip(u * 6, 0, 1) * np.clip((1 - u) * 3, 0, 1) * g).astype(np.float32), t0)
def snake(t0, ln=.9, g=.22):
    """a snake hisses, with a rattle in it"""
    n = int(ln * SR); u = np.linspace(0, 1, n); tt = np.arange(n) / SR
    place(sfx, (bp(rng.standard_normal(n), 3000, 9500) * (.75 + .25 * np.sin(2 * np.pi * 27 * tt)) * np.sin(np.pi * np.clip(u * 1.15, 0, 1)) ** .7 * g).astype(np.float32), t0)
def drip(t0, g=.5):
    n = int(.5 * SR); tt = np.arange(n) / SR; f = 900 + 900 * np.clip(tt / .05, 0, 1) ** 2
    place(sfx, (np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 22) * np.minimum(1, tt / .003) * g).astype(np.float32), t0)
    for k in (1, 2, 3): place(sfx, (np.sin(2 * np.pi * np.cumsum(f * .98) / SR) * np.exp(-tt * 26) * np.minimum(1, tt / .003) * g * .4 ** k).astype(np.float32), t0 + k * .17)
def gulp(t0, g=.3):
    for k in range(3): place(sfx, sweep(260, 120, .11, g), t0 + k * .22); place(sfx, noise_burst(.05, 300, 14, g * .3), t0 + k * .22)
def spray(t0, ln, g=.2): shh(t0, ln, g, 700, 6000)
def stone(t0, ln, g=.3):
    rumble(sfx, t0, ln, g); clatter(sfx, t0, int(12 * ln), ln / 3, g * .35)
def slither(t0, ln, g=.16):
    n = int(ln * SR); u = np.linspace(0, 1, n); tt = np.arange(n) / SR
    place(sfx, (bp(rng.standard_normal(n), 500, 3200) * (.55 + .45 * np.sin(2 * np.pi * 7 * tt)) * np.sin(np.pi * u) ** .5 * g).astype(np.float32), t0)
def crackle_wall(t0, t1, g=.5): cracks(sfx, t0, t1, 46, g)
e = at
def bigbell(t0, g=.3, f=1.0, ln=4.0):
    """Pebble's bell: a deep strike note with a slow beating hum under it"""
    n = int(ln * SR); tt = np.arange(n) / SR
    x = sum(a * np.sin(2 * np.pi * h * f * tt + b) * np.exp(-tt * d) for h, a, d, b in ((98, .55, .45, 0), (98.7, .45, .5, 1), (196, 1, .8, 0), (233, .6, 1.1, 2), (294, .5, 1.4, 1), (392, .6, 1.8, 0), (523, .3, 2.6, 2), (784, .22, 3.6, 1), (1046, .12, 5, 0)))
    place(sfx, (x * np.minimum(1, tt / .003) * np.clip((ln - tt) / .4, 0, 1) * g * .55).astype(np.float32), t0); place(sfx, noise_burst(.05, 1200, 12, g * .4), t0)
def far(t0, g=.12, f=1.3):
    """another town's bell, far away"""
    bigbell(t0, g, f, 3.2); bigbell(t0 + .11, g * .35, f, 2.4)
def walk(t0, t1, g=.5, b=.14, f=.42, ph=0.0):
    """Pebble's steps: two per walk cycle, in time with the picture; the bell answers each one"""
    k = int(np.ceil((t0 * f + ph) * 2 - 1e-6))
    while (k / 2 - ph) / f < t1:
        x = (k / 2 - ph) / f; k += 1
        if x < t0: continue
        if g: place(sfx, boom(g, 62, 27, 1.1), x); place(sfx, noise_burst(.25, 200, 9, g * .16), x)
        if b: bigbell(x + .10, b, 1.0 if k % 2 else 1.122, 2.0)
def dash(t0, t1, g=.55):
    walk(t0, t1, g, 0, 1.15)
    x = t0
    while x < t1: clatter(sfx, x, 4, .1, .05); x += .435
def snore(t0, g=.3):
    n = int(.9 * SR); u = np.linspace(0, 1, n); place(sfx, (lp(np.sign(np.sin(2 * np.pi * np.cumsum(52 + 14 * u) / SR)), 420) * (.6 + .4 * np.sin(2 * np.pi * 23 * u)) * np.sin(np.pi * u) * g).astype(np.float32), t0); shh(t0 + .95, .7, g * .35, 400, 2600)
def under(t0, ln, g=.12):
    """the deep: a low moving hum with bubbles"""
    n = int(ln * SR); u = np.linspace(0, 1, n); tt = np.arange(n) / SR
    x = lp(rng.standard_normal(n), 260) * (.7 + .3 * np.sin(2 * np.pi * .4 * tt)) * 2 + .25 * np.sin(2 * np.pi * 55 * tt + 2 * np.sin(2 * np.pi * .3 * tt))
    place(sfx, (x * np.clip(u * ln * 4, 0, 1) * np.clip((1 - u) * ln * 4, 0, 1) * g).astype(np.float32), t0); bubbles(sfx, t0, ln, int(ln * 6), .05)
def waves(t0, ln, g=.05):
    n = int(ln * SR); tt = np.arange(n) / SR; u = np.linspace(0, 1, n); place(sfx, (bp(rng.standard_normal(n), 250, 2200) * (.45 + .55 * np.sin(2 * np.pi * .45 * tt) ** 2) * np.clip(u * 12, 0, 1) * np.clip((1 - u) * 12, 0, 1) * g).astype(np.float32), t0)
def giggle(t0, ln, f=520, g=.08, rate=7.5):
    """a hearty laugh: short 'ha' puffs with a vowel, that fall and start again"""
    x, k = t0, 0
    while x < t0 + ln:
        n = int(.6 / rate * SR); u = np.linspace(0, 1, n); f0 = f * (1.12 - .05 * (k % 6)) * (1 - .10 * u); ph = np.cumsum(f0) / SR
        s = 2 * (ph % 1) - 1; s = bp(s, 600, 1300) + .6 * bp(s, 220, 640) + .15 * bp(rng.standard_normal(n), 900, 3000); place(sfx, (s * np.sin(np.pi * u) ** .7 * g).astype(np.float32), x); x += 1 / rate; k += 1
def wail(t0, ln, f=420, g=.05):
    n = int(ln * SR); u = np.linspace(0, 1, n); tt = np.arange(n) / SR; ph = np.cumsum(f * (1 + .12 * np.sin(np.pi * u) + .02 * np.sin(2 * np.pi * 6.5 * tt))) / SR; s = 2 * (ph % 1) - 1
    place(sfx, ((bp(s, 500, 1200) + .5 * bp(s, 220, 500)) * np.sin(np.pi * u) ** .6 * g).astype(np.float32), t0)
def clink(t0, g=.12, f=2100):
    n = int(.5 * SR); tt = np.arange(n) / SR; place(sfx, (sum(np.sin(2 * np.pi * f * r * tt) * np.exp(-tt * d) for r, d in ((1, 12), (1.51, 18), (2.32, 26))) * g).astype(np.float32), t0)
def boing(t0, g=.12, f=150):
    n = int(.34 * SR); u = np.linspace(0, 1, n); place(sfx, (np.sin(2 * np.pi * np.cumsum(f * (1 + .9 * np.sin(np.pi * u) + .05 * np.sin(60 * u))) / SR) * np.exp(-u * 3) * g).astype(np.float32), t0)
def big_splash(t0, g=.7): splash(sfx, t0, g, 2.0); place(sfx, boom(g, 70, 28, 1.6), t0); bubbles(sfx, t0 + .3, 1.2, 14, .05)
Wt = lambda i, w, n=0: W(i, w, n)

# 1. the town
waves(0, e("joke"), .035); place(sfx, boom(1.3, 62, 24, 2.6), 0); rumble(sfx, 0, 2.6, .45); splash(sfx, .1, .25, 2.4); growl(.5, 1.6, .16, 46); cheer(sfx, 0, 1.2, .10); birds(0.2, 1.0, .02)
whisper(sfx, Wt(2, "whisper"), .75, .16); magic(Wt(2, "whisper") + .3, .03, 700, 1500, .5); pop(Wt(2, "and") - .06, .10); whoosh(sfx, Wt(2, "throw") + .1, .22); splash(sfx, e("throw") + .62, .35); drip(e("throw") + .7, .25); ting(sfx, e("gone") + .05, .16); boing(e("gone") + .05, .07, 240)
sfx_t = e("ice"); pop(sfx_t + .1, .1); thump(sfx_t + .36, .45); splash(sfx, sfx_t + .36, .14, .3); wail(sfx_t + .5, .4, 560, .05); magic(W(3, "bottle"), .03, 1500, 600, .3); clink(W(3, "bottle") + .40, .14)
snowstep(e("pol"), W(4, "rulers"), .21, .5); tok(W(4, "rulers"), .5, 1250); tok(W(4, "rulers") + .16, .4, 1500); shh(W(4, "grandma") + .02, .3, .12, 900, 5000); place(sfx, noise_burst(.22, 900, 9, .6), W(4, "grandma") + .33); pop(W(4, "ticket") + .1, .12); shh(W(4, "sneezing"), .22, .14, 2500, 9000)
wind(e("rule"), 2.8, .10); creak(sfx, e("rule") + .4, .06); heart(e("never") - .02, .35); heart(e("never") + .62, .35); bubbles(sfx, W(5, "whats"), 1.4, 16, .08); growl(W(5, "down"), .8, .10, 44)
splash(sfx, e("high"), .16, 1.4); bubbles(sfx, e("high"), 1.6, 14, .05); drip(W(6, "water") + .2, .3); splash(sfx, e("mayor"), .2, .8); drip(e("mayor") + .3, .3); splash(sfx, W(6, "lovely") + .1, .22, .5); splash(sfx, W(6, "lovely") + .84, .22, .5); boing(W(6, "lovely") + .1, .06, 300)
drip(e("salt") + .15, .4); gulp(W(7, "tastes") - .05, .12); tok(W(7, "weird"), .25, 700); gull(sfx, W(7, "nowhere"), .06); wind(W(7, "were"), 1.5, .10)
# 2. grandpa
bell(sfx, e("gpa"), .12); wind(e("gpa"), 1.3, .08)
for k in range(5): boing(e("castle") + .03 + k * .30, .13, 120 + 14 * (k % 3)); shh(e("castle") + .2 + k * .30, .18, .06, 300, 1800)
cheer(sfx, e("castle"), 1.4, .10); fire(sfx, e("joke"), e("bot") - e("joke") - 1.6, .035); creak(sfx, e("joke") + .2, .04)
giggle(e("blue") + .12, 1.0, 215, .13, 6.0); giggle(e("blue") + .2, .9, 480, .06, 7.5); creak(sfx, e("blue") + .5, .10); thump(e("terr") - .02, .9); clatter(sfx, e("terr"), 6, .12, .2); giggle(e("terr") + .25, .8, 220, .10, 6.0)
shimmer(W(10, "anything") + .2, 1.6, .5, 40); magic(W(10, "anything") + .1, .05, 500, 2200, 1.0); bowl(W(10, "again"), .05)
crickets(e("bot"), 9); waves(e("bot"), e("morn") - e("bot"), .04); magic(e("bot") + .1, .035, 900, 400, .7); clink(W(11, "bottle"), .10); whoosh(sfx, e("but") + .05, .12); heart(W(11, "sad"), .28); heart(e("mine"), .34); shimmer(e("mine"), 1.0, .28, 16)
# 3. one tear in public
birds(e("morn"), .8, .025); crowd(sfx, e("morn"), .8, .12); drip(W(12, "rolled"), .22); drip(e("pub") - .06, .5); shh(e("pub") + .06, .4, .18, 700, 4000); crickets(e("pub") + .3, 2)
shh(e("faint"), .3, .14, 900, 5000); whoosh(sfx, e("faint") + .35, .16); thump(e("faint") + .76, .9); ting(sfx, W(13, "smiling") + .05, .14)
snowstep(e("chase"), e("may2") - .05, .10, .7); clang(sfx, e("chase"), .05)
for k in range(3): place(sfx, sweep(2500, 2700, .16, .06), e("chase") + .05 + k * .24)
wind(e("chase"), 4.2, .12); waves(e("chase"), 4.2, .08); snowstep(e("may2"), W(14, "said"), .2, .4); growl(e("thr2") - .02, .5, .08, 90); heart(e("thr2") + .1, .4); heart(e("thr2") + .7, .4)
# 4. the hand
for k in range(9): tok(e("dark") + .10 + k * .095, .3, 700 - 40 * k)
place(sfx, sweep(240, 60, .9, .14), e("dark") + .1); big_splash(e("hand"), .9); rumble(sfx, e("hand") - .1, 2.4, .55); growl(e("hand") + .2, 1.6, .22, 40); splash(sfx, W(15, "as"), .4, 1.6)
heart(e("knees"), .4); heart(e("knees") + .6, .4); rattle(W(16, "but"), .95, .16, 17); clatter(sfx, W(16, "his"), 10, .2, .18)
rumble(sfx, e("reach"), 1.8, .35); creak(sfx, e("reach") + .3, .10); swirl(sfx, e("reach"), 1.4, .14); heart(W(17, "didnt"), .4); whoosh(sfx, e("took") - .02, .35); thump(e("took") + .40, 1.0); big_splash(e("took") + .72, 1.0)
# 5. the deep
under(e("sank"), e("water") - e("sank"), .15); bubbles(sfx, e("sank"), 1.8, 46, .10)
for k in range(8): clink(e("sank") + .15 + k * .21, .05, 1500 + 260 * (k * 5 % 7))
thump(W(18, "bottom"), .7); growl(e("eyes") - .1, 1.4, .26, 38); place(sfx, boom(1.3, 58, 22, 2.6), W(18, "eyes")); heart(e("red") + .1, .4); drip(W(19, "wet"), .5); shimmer(W(19, "understood"), .8, .22, 14)
wail(e("cried"), 1.7, 105, .11); drip(W(20, "somebody") + .9, .6); place(sfx, boom(.8, 80, 30, 1.2), W(20, "somebody") + 1.0); wail(W(20, "somebody"), 1.1, 118, .09)
heart(e("ask"), .3); bowl(W(21, "wrong"), .05); growl(e("quiet") + .35, .5, .07, 95); drip(e("quiet") + .62, .28); wail(e("tiny") + .1, .5, 300, .035); wail(W(22, "nobody") + .8, .6, 110, .06)
shimmer(e("kid"), 1.4, .55, 44); magic(e("kid"), .06, 260, 1500, .7); wail(W(23, "a", 1), 1.5, 640, .05); sob(W(23, "couldnt"), .05); crowd(sfx, e("else"), 1.0, .14); snowstep(W(23, "somewhere"), e("every"), .24, .35)
for k in range(7): clink(e("every") + .1 + k * .17, .07, 1400 + 300 * (k * 3 % 5))
pop(W(24, "opened"), .16); wail(e("every") + 1.95, .9, 420, .07)
for k, f in enumerate((210, 160, 110)): place(sfx, sweep(f * .6, f * 1.8, .3, .14), e("bigger") + .02 + k * .42); place(sfx, boom(.9 + .2 * k, 100 - 20 * k, 30, 1.0), e("bigger") + .1 + k * .42)
wail(W(24, "bigger"), .6, 95, .12)
# 6. one more bottle
waves(e("water"), 2.0, .16); rumble(sfx, e("water"), 2.0, .4); bell(sfx, e("water"), .10); bell(sfx, e("water") + .5, .10); shatter(sfx, W(25, "was"), .35); shh(W(25, "was"), 1.2, .5, 300, 5000); splash(sfx, W(25, "was"), .5, 1.3); heart(e("more"), .4); swirl(sfx, W(25, "and"), 1.4, .25); splash(sfx, W(25, "and"), .4, 1.6)
under(e("held") - .1, e("laugh") - e("held"), .13); rumble(sfx, e("held"), 1.2, .28); creak(sfx, e("held") + .2, .07); heart(W(27, "no"), .34); heart(W(27, "mine"), .34); shimmer(W(27, "this"), .8, .2, 12)
pop(W(28, "opened") + .26, .22); magic(W(28, "opened") + .26, .09, 400, 2400, .9); shimmer(W(28, "opened") + .3, 1.2, .5, 36); wail(W(28, "cried"), .7, 470, .05); wail(e("loud"), .9, 500, .06); giggle(W(28, "loud") + .42, 1.4, 215, .07, 6.0); shimmer(e("loud"), 1.8, .5, 40)
wail(e("stopped"), .8, 108, .05); drip(e("stopped") + 1.9, .6); place(sfx, boom(.5, 80, 32, 1.0), e("stopped") + 1.9); bowl(W(30, "what"), .04); creak(sfx, e("wait") + .1, .05); crickets(e("wait") + .1, 2); place(sfx, noise_burst(.16, 250, 10, .35), e("wait") + .66)
# 7. the laugh
giggle(e("laugh"), 2.4, 135, .30, 5.6); giggle(e("laugh"), 2.4, 270, .12, 5.6); rumble(sfx, e("laugh"), 1.6, .5); place(sfx, boom(1.6, 90, 24, 3.2), e("burst")); big_splash(e("burst"), 1.2); splash(sfx, e("burst") + .15, .7, 2.6); shatter(sfx, e("burst") + .1, .3)
for k in range(26): clink(e("burst") + .2 + k * .09, .06, 1300 + 240 * (k * 7 % 11))
shimmer(e("ride"), 2.0, .7, 60); whoosh(sfx, e("ride") + .1, .25); whoosh(sfx, e("ride") + .8, .22); cheer(sfx, e("ride") + .1, 1.5, .14)
# 8. everybody gets it back
for k in range(16): clink(e("rain") + .05 + k * .12, .08, 1200 + 260 * (k * 5 % 9)); 
for k in range(6): pop(e("rain") + .4 + k * .2, .07)
for k, f in enumerate((430, 520, 360, 610)): wail(e("all") + .1 + k * .28, .9, f, .05)
sob(e("all") + .3, .05); wail(e("tissue") + .05, .7, 380, .06); wail(e("tissue") + .3, .6, 460, .05); place(sfx, sweep(300, 700, .3, .10), W(33, "tissue") + .35); place(sfx, noise_burst(.2, 700, 7, .25), W(33, "tissue") + .35)
whoosh(sfx, e("sand") + .1, .16); clink(e("sand") + .40, .22); pop(e("sand") + .42, .12); munch(W(34, "ate"), 4, .3); giggle(W(34, "in"), .5, 560, .05, 8)
for k in range(3): wail(e("thu") + .02 + k * .42, .40, 400 - 20 * k, .085)
for k in range(4): tok(e("thu") + k * .34, .3, 1100)
# 9. olly
place(sfx, sweep(900, 180, .95, .12), e("shrink")); shimmer(e("shrink"), 1.0, .5, 36); swirl(sfx, e("shrink"), 1.0, .2); pop(e("boy") - .05, .2); drip(e("boy") + .2, .3); drip(e("boy") + .5, .25); shh(W(35, "in"), 1.1, .24, 300, 2500); bubbles(sfx, W(35, "in"), 1.0, 12, .05); creak(sfx, W(35, "wet"), .10); creak(sfx, W(35, "wet") + .6, .08)
birds(e("olly"), 1.4, .03); ting(sfx, W(36, "olly"), .12); fire(sfx, W(36, "he"), 2.7, .03); pop(W(36, "hundred"), .08); boing(e("brocc") + .32, .09, 170); tok(W(36, "broccoli") + .1, .3, 600)
birds(e("now"), 6.5, .02); creak(sfx, e("now") + .2, .04); snowstep(e("sits"), e("sits") + .5, .16, .45); creak(sfx, W(37, "down") + .05, .08); thump(W(37, "down") + .1, .25); bowl(W(37, "wrong"), .05)
giggle(W(38, "joke") + .05, 1.7, 540, .07, 7.5); giggle(W(38, "every") + .2, 1.5, 460, .07, 7.0); creak(sfx, e("still") + .3, .05)
wind(e("next"), 3.0, .14); rumble(sfx, e("next"), 3.0, .45); growl(e("angry") - .02, 1.0, .2, 42); place(sfx, boom(1.6, 64, 22, 2.4), e("angry") + .74); roar(sfx, e("angry") + .78, 1.3, .5, 120, 60); fire(sfx, e("angry"), 2.0, .14)
voice = np.zeros(N, np.float32)
takes = {i: load(f"{FD}/voice/l{i}.wav") for i in lines}
for i, ln in lines.items():
    place(voice, takes[i], ln["from"])

gain = float(sys.argv[1]) if len(sys.argv) > 1 else 0.0
norm = lambda x, p: x / (np.abs(x).max() + 1e-9) * p
for name, x, pk in (("voice", voice, .9), ("music", music, .5), ("sfx", sfx, .8)):
    wavfile.write(f"{FD}/voice/stem_{name}.wav", SR, norm(x, pk).astype(np.float32))
subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-y", "-i", f"{FD}/voice/stem_music.wav", "-i", f"{FD}/voice/stem_voice.wav", "-i", f"{FD}/voice/stem_sfx.wav",
                "-filter_complex", "[1]asplit=2[v][vk];[0][vk]sidechaincompress=threshold=0.04:ratio=6:attack=20:release=350[m];"
                f"[m]volume=0.55[mm];[2]volume=0.8[s];[v]volume=1.25[vv];[mm][s][vv]amix=inputs=3:normalize=0,volume={gain}dB,alimiter=limit=0.89:level=false[o]",
                "-map", "[o]", "-ar", "48000", "-ac", "2", f"{FD}/audio.wav"], check=True)
out = subprocess.run(["ffmpeg", "-nostdin", "-i", f"{FD}/audio.wav", "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr
print("loudness", [l for l in out.splitlines() if "I:" in l][-1].strip())

