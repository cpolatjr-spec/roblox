"""Timeline + soundtrack for "I'm the Only HUMAN at Vampire School".

Places the narration lines with pauses, writes timeline.js (line times, the start of every word, captions) and
renders the score + sound effects + voice mix to audio.wav.
Run: python3 films/vampire-school/sound.py [master_gain_dB] [--timeline]   (aim for about -14.5 LUFS; it prints the loudness)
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
_PAUSE = {1: 0.15, 2: 0.15, 3: 0.2, 4: 0.3, 5: 0.2, 6: 0.35, 7: 0.5, 8: 0.35, 9: 0.3, 10: 0.35, 11: 0.2, 12: 0.6, 13: 0.9, 14: 0.2, 15: 0.4, 16: 0.55, 17: 0.5, 18: 0.35, 19: 5.0, 20: 2.6, 21: 0.25, 22: 0.3, 23: 5.6, 24: 0.25, 25: 1.0, 26: 0.15, 27: 0.3, 28: 0.2, 29: 0.3, 30: 1.7}
SEQ = [("P", 0.05, 0)] + [("L", i, _PAUSE.get(i, 0.2)) for i in range(1, len(TXT) + 1)]

YE, RE, GR, BL, PU, WH = "#ffd84a", "#ff5a50", "#7ce85a", "#62c8ff", "#c79bff", "#dbe8ff"      # gold and one colour per rank
COLORS = {1: {"vampire": RE, "me": YE}, 2: {"lunch": RE, "plastic": YE, "fangs": YE}, 3: {"tomato": RE, "sun": YE, "bad": YE}, 4: {"human": YE, "nobody": RE}, 5: {"lucky": YE, "flying": BL, "years": YE}, 6: {"mirrors": BL, "garlic": YE}, 7: {"candles": YE, "king": RE, "real": RE}, 8: {"human": RE}, 9: {"fangs": YE, "birthday": PU}, 10: {"stopped": RE, "smallest": YE}, 11: {"quiet": BL}, 12: {"forward": YE, "human": YE}, 13: {"click": YE}, 14: {"fangs": YE}, 15: {"glued": YE}, 16: {"three": YE, "hundred": YE, "human": YE}, 17: {"buffet": RE}, 18: {"forgot": YE, "everything": YE}, 19: {"garlic": YE, "bread": YE}, 20: {"mirror": BL}, 21: {"king": RE, "afraid": RE}, 22: {"six": YE, "good": YE}, 23: {"sun": YE}, 24: {"rose": RE, "petals": RE}, 25: {"flying": BL}, 26: {"morning": YE}, 27: {"beach": BL, "tan": YE}, 28: {"fangs": YE}, 29: {"janitor": RE}, 30: {"off": RE}}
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

# ---------------- score: an organ, a harpsichord waltz and a choir for the castle; big drums, brass and a driving low string for the fight; a nylon string for the beach ----------------
T_ = {"hook": 0.0, "except": W(1, "except"), "lunch": L0(2), "so": W(2, "so"), "school": W(2, "and"), "juice": L0(3), "hiss": W(3, "i", 1), "coffin": W(3, "i", 2), "back": W(3, "its"), "caught": L0(4), "saw": W(4, "nobody"),
      "lucky": L0(5), "was": W(5, "was"), "every": W(5, "every"), "mirrors": L0(6), "bread": W(6, "and"), "never": W(6, "i"), "one": L0(7), "out": W(7, "went"), "king": W(7, "and"), "come": W(7, "the", 2), "real": W(7, "the", 3),
      "smell": L0(8), "human": W(8, "i"), "fangs": L0(9), "party": W(9, "they"), "past": L0(10), "stop": W(10, "and"), "cry": W(10, "she"), "quiet": L0(11), "good": W(11, "i", 1), "step": L0(12), "took": W(12, "i", 1), "itsme": W(12, "its"), "only": W(12, "only"),
      "heard": L0(13), "click": 45.5, "girl": L0(14), "friend": W(14, "then"), "row": W(14, "then", 1), "prin": L0(15), "glued": W(15, "his"), "snap": 52.65, "three": L0(16), "single": W(16, "and"), "they": W(16, "they"),
      "smile": L0(17), "oh": W(17, "oh"), "cape": 59.0, "forgot": L0(18), "wed": W(18, "wed"), "knew": W(18, "we"), "lady": L0(19), "opened": 66.1, "fight": L1(19), "leap": 67.89, "spin": 68.79, "bite": 69.92, "burst": 70.47, "yell": 71.3,
      "grab": L0(20), "run": 73.1, "tower": 73.6, "climb": 73.95, "top": L0(21), "why": W(21, "why"), "said": L0(22), "really": W(22, "im"), "sun": L0(23), "jump": 85.4, "beam": 86.3, "hall": 86.9, "hitk": 89.3,
      "petals": L0(24), "furious": W(24, "the"), "first": L0(25), "land": 95.0, "now": L0(26), "morning": W(26, "we"), "hates": W(26, "everybody"), "man": L0(27), "beach": W(27, "he"), "tan": W(27, "hes"),
      "box": L0(28), "kids": W(28, "the"), "teach": W(28, "the", 1), "even": W(28, "even"), "kept": L0(29), "says": L0(30), "grin": 109.5, "red": 110.05}
music = np.zeros(N, np.float32)
DM, BB, CC, GM, AA, FF, DD, GG = [38, 50, 57, 62, 65], [46, 53, 58, 62, 65], [48, 55, 60, 64, 67], [43, 55, 58, 62, 67], [45, 52, 57, 61, 64], [41, 53, 57, 60, 65], [50, 57, 62, 66, 69], [43, 50, 55, 59, 62]
FEAR, FEAR2 = [38, 44, 50, 53, 56], [39, 45, 51, 54, 57]
BIG, BIGB, BIGC = [38, 50, 57, 62, 65, 69, 74], [34, 46, 53, 58, 65, 70, 74], [36, 48, 55, 60, 67, 72, 76]
SEC = [("hook", DM, .16, 1900), ("except", FEAR, .09, 1200), ("lunch", GM, .08, 1500), ("so", BB, .08, 1600), ("school", DM, .13, 2200), ("juice", GM, .07, 1500), ("hiss", AA, .08, 1700), ("coffin", BB, .07, 1500), ("back", DM, .05, 1100),
       ("caught", FEAR, .13, 1300), ("saw", FEAR2, .11, 1000), ("lucky", FF, .08, 1900), ("was", BB, .08, 1700), ("every", GM, .08, 1600), ("mirrors", DM, .08, 1500), ("bread", BB, .08, 1700), ("never", AA, .06, 1300),
       ("one", DM, .09, 1000), ("out", FEAR, .12, 900), ("king", DM, .16, 1700), ("come", BB, .16, 1900), ("real", FEAR2, .17, 1900), ("smell", FEAR, .13, 1200), ("fangs", GM, .08, 1100), ("party", CC, .07, 2000), ("past", DM, .11, 1000), ("stop", FEAR, .13, 1100), ("cry", GM, .08, 1100),
       ("quiet", BB, .06, 900), ("good", GM, .07, 1000), ("step", DM, .10, 1500), ("took", BB, .11, 1800), ("itsme", FF, .12, 2100), ("only", AA, .13, 2200), ("heard", DM, .03, 500), ("click", DM, .02, 400), ("girl", BB, .08, 1600), ("friend", FF, .10, 2000), ("row", CC, .12, 2500),
       ("prin", GM, .07, 1500), ("glued", DM, .06, 1300), ("three", BB, .11, 2200), ("single", CC, .12, 2500), ("they", DD, .12, 2800), ("smile", FEAR, .12, 1200), ("oh", FEAR2, .11, 1000), ("cape", FEAR, .18, 2200),
       ("forgot", DM, .12, 1600), ("wed", BB, .11, 1900), ("knew", CC, .13, 2300), ("lady", AA, .12, 2200), ("fight", BIG, .16, 2800), ("leap", BIGB, .16, 2800), ("spin", BIGC, .15, 2800), ("bite", FEAR, .15, 2200), ("burst", BIG, .17, 3200), ("yell", FEAR2, .16, 2200),
       ("grab", BIG, .13, 2200), ("run", BIGB, .14, 2400), ("climb", BIGC, .16, 2700), ("top", FEAR, .16, 1700), ("why", FEAR2, .11, 1100), ("said", BB, .10, 1500), ("really", FF, .11, 1900), ("sun", DD, .13, 2800), ("jump", GG, .15, 3200), ("beam", DD, .18, 3600), ("hall", BIGC, .17, 3400), ("hitk", BIG, .19, 3600),
       ("petals", DD, .13, 2600), ("furious", CC, .06, 1600), ("first", GG, .12, 2800), ("land", DD, .12, 2800), ("now", GG, .09, 2200), ("morning", CC, .09, 2200), ("hates", GM, .05, 1400), ("man", GM, .07, 1300), ("beach", GG, .09, 2300), ("tan", CC, .09, 2300),
       ("box", BB, .09, 1900), ("kids", FF, .09, 2000), ("teach", CC, .09, 2000), ("even", DD, .10, 2300), ("kept", GM, .08, 1200), ("says", FEAR, .07, 900), ("grin", FEAR, .10, 1000), ("red", FEAR2, .17, 1900)]
cues = [(k, SEC[i + 1][0] if i + 1 < len(SEC) else None, ch, a, c) for i, (k, ch, a, c) in enumerate(SEC)]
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
def koto(m, g, ln=1.4):
    """a silk string: bright pluck that bends down into the note and rings"""
    n = int(ln * SR); tt = np.arange(n) / SR; ph = 2 * np.pi * np.cumsum(note(m) * (1 + .018 * np.exp(-tt * 30))) / SR
    return ((sum(np.sin(k * ph + k) / k ** 1.25 * np.exp(-tt * (2.4 + 1.5 * k)) for k in range(1, 9)) + bp(rng.standard_normal(n), 900, 3800) * np.exp(-tt * 160) * .5) * np.minimum(1, tt / .002) * g * .8).astype(np.float32)
def low(m, g, ln=.2):
    """the low driving string of the fight: a dark, slightly broken saw, short"""
    n = int((ln + .05) * SR); tt = np.arange(n) / SR; x = sum(2 * ((tt * note(m + d)) % 1) - 1 for d in (-.08, .08, -11.95))
    return (lp(np.tanh(x * 1.6), 1500) * np.minimum(1, tt / .004) * np.exp(-tt * 6) * np.clip((ln + .05 - tt) / .04, 0, 1) * g).astype(np.float32)
def organ(ns, t0, ln, g):
    """a church organ chord: pipes at the octave, the fifth and two octaves up, with a little wind at the start"""
    n = int(ln * SR); tt = np.arange(n) / SR; x = np.zeros(n)
    for m in ns:
        for k, a in ((.5, .5), (1, 1), (2, .6), (3, .28), (4, .3), (6, .10), (8, .12)): x += a * np.sin(2 * np.pi * note(m) * k * tt * (1 + .0006 * (k % 3)) + k)
    x += bp(rng.standard_normal(n), 900, 3000) * np.exp(-tt * 18) * 1.2
    place(music, (x * np.clip(tt / .035, 0, 1) * np.clip((ln - tt) / .12, 0, 1) * g / len(ns)).astype(np.float32), t0)
def cemb(m, g):
    """a harpsichord string: a hard bright pluck with the octave string next to it"""
    n = int(.9 * SR); tt = np.arange(n) / SR; f = note(m)
    x = sum(np.sin(2 * np.pi * f * k * tt) / k ** .75 * np.exp(-tt * (3 + 1.1 * k)) for k in range(1, 11)) + .5 * sum(np.sin(4 * np.pi * f * 1.001 * k * tt) / k * np.exp(-tt * (5 + 2 * k)) for k in range(1, 5))
    return ((x + bp(rng.standard_normal(n), 2000, 7000) * np.exp(-tt * 260) * .7) * np.minimum(1, tt / .0015) * g * .55).astype(np.float32)
# running figures: harpsichord (c), harp (h), music box (g), nylon string (u)
PM, PB, PG, PC, PF, PA, PD_, PGM = [62, 69, 74, 77, 74, 69], [58, 65, 70, 74, 70, 65], [55, 62, 67, 71, 67, 62], [60, 64, 67, 72, 67, 64], [57, 60, 65, 69, 65, 60], [57, 64, 69, 73, 69, 64], [62, 69, 74, 78, 74, 69], [55, 62, 67, 70, 67, 62]
CREEP = [62, 65, 68, 71, 74, 71, 68, 65]
hi = lambda p: [m + 12 for m in p]
for a0, a1, arp, step, g, v in (("lunch", "so", PGM, .16, .08, "c"), ("so", "school", PB, .16, .08, "c"), ("school", "juice", hi(PM), .11, .09, "c"), ("juice", "hiss", PGM, .16, .09, "c"), ("hiss", "coffin", PA, .16, .09, "c"), ("coffin", "back", PB, .20, .08, "c"),
                                ("caught", "lucky", hi(CREEP), .22, .05, "g"), ("lucky", "was", PF, .15, .09, "c"), ("was", "every", PB, .15, .09, "c"), ("every", "mirrors", PGM, .12, .09, "c"), ("mirrors", "bread", PM, .16, .09, "c"), ("bread", "never", PB, .16, .09, "c"), ("never", "one", PA, .24, .07, "c"),
                                ("one", "out", hi(PM), .24, .05, "g"), ("king", "real", PM, .125, .08, "c"), ("smell", "human", CREEP, .25, .05, "h"), ("fangs", "party", hi(CREEP), .11, .05, "c"), ("party", "past", hi(PC), .15, .07, "g"), ("cry", "quiet", hi(PGM), .30, .05, "g"),
                                ("quiet", "good", PB, .30, .05, "h"), ("good", "step", PGM, .30, .06, "h"), ("step", "took", PM, .15, .07, "h"), ("took", "itsme", PB, .13, .08, "h"), ("itsme", "heard", PF, .11, .09, "h"),
                                ("girl", "friend", hi(PB), .20, .07, "g"), ("friend", "row", hi(PF), .13, .08, "h"), ("row", "prin", hi(PC), .10, .09, "h"), ("prin", "snap", PGM, .20, .08, "c"), ("three", "single", hi(PB), .12, .09, "h"), ("single", "they", hi(PC), .11, .09, "h"), ("they", "smile", hi(PD_), .09, .09, "h"),
                                ("forgot", "wed", CREEP, .13, .08, "c"), ("wed", "knew", PB, .11, .09, "c"), ("knew", "lady", PC, .10, .10, "c"), ("lady", "opened", PA, .10, .10, "c"),
                                ("fight", "leap", PM, .0872, .11, "c"), ("leap", "spin", PB, .0872, .11, "c"), ("spin", "bite", PC, .0872, .11, "c"), ("grab", "run", PM, .0872, .10, "c"), ("run", "climb", PB, .0872, .10, "c"), ("climb", "top", PC, .0872, .11, "c"),
                                ("said", "really", PB, .20, .06, "h"), ("really", "sun", PF, .18, .07, "h"), ("sun", "jump", hi(PD_), .11, .09, "h"), ("jump", "beam", hi(PG), .08, .10, "h"), ("beam", "hall", hi(PD_), .07, .10, "h"), ("hall", "hitk", hi(PC), .075, .11, "h"),
                                ("petals", "furious", hi(PD_), .10, .08, "h"), ("first", "land", hi(PG), .10, .10, "h"), ("land", "now", hi(PD_), .12, .09, "h"), ("now", "morning", PG, .15, .09, "u"), ("morning", "hates", PC, .15, .09, "u"), ("man", "beach", PGM, .16, .08, "c"), ("beach", "tan", PG, .16, .11, "u"), ("tan", "box", PC, .16, .11, "u"),
                                ("box", "kids", PB, .15, .09, "c"), ("kids", "teach", PF, .15, .09, "c"), ("teach", "even", PC, .15, .09, "c"), ("even", "kept", hi(PD_), .12, .08, "c"), ("kept", "says", PGM, .22, .07, "c"), ("says", "red", hi(CREEP), .26, .05, "g")):
    tt0, k = at(a0), 0
    while tt0 < at(a1) - .05:
        m = arp[k % len(arp)]; gg = g * (1 if k % 3 == 0 else .72); place(music, uke(m, gg) if v == "u" else harp(note(m), gg) if v == "h" else cemb(m, gg) if v == "c" else glock(m, gg), tt0); k += 1; tt0 += step
# the school's tune: a crooked little waltz; on the organ for the king, on brass when the school fights back
HT = [(74, .32), (77, .16), (76, .16), (74, .32), (73, .32), (76, .16), (69, .55)]
HT2 = [(70, .32), (74, .16), (77, .16), (82, .48), (81, .16), (79, .16), (77, .60)]
up = lambda s, k=12: [(m + k, l) for m, l in s]
slow = lambda s, k: [(m, l * k) for m, l in s]
for a0, seq, g, v in (("so", HT[:4], .06, "f"), ("school", HT2, .07, "c"), ("juice", HT, .06, "f"), ("coffin", slow(HT2[:5], 1.1), .05, "f"), ("lucky", HT2, .06, "f"), ("every", HT, .06, "f"), ("mirrors", HT, .06, "c"), ("bread", HT2, .06, "f"), ("party", up([(72, .17), (72, .1), (74, .25), (72, .25), (77, .3), (76, .5)], 0), .06, "g"),
                      ("cry", slow(HT[:4], 1.4), .05, "f"), ("good", slow(HT2[:4], 1.5), .05, "f"), ("girl", slow(HT2[:4], 1.1), .06, "f"), ("row", HT2, .07, "f"), ("prin", HT, .05, "f"), ("three", slow(HT2, 1.2), .07, "f"), ("they", [(78, .25), (81, .25), (86, .7)], .06, "f"),
                      ("said", slow(HT2[:5], 1.3), .06, "f"), ("really", slow(HT2[3:], 1.1), .06, "f"), ("petals", [(86, .2), (81, .2), (78, .5)], .06, "g"), ("first", up(HT2[:5], 1), .08, "f"), ("now", [(74, .2), (79, .2), (83, .4), (81, .2), (79, .5)], .06, "f"), ("beach", [(79, .3), (83, .15), (81, .15), (79, .3), (74, .5)], .07, "f"), ("tan", [(76, .2), (79, .2), (84, .6)], .07, "f"),
                      ("box", HT2, .06, "f"), ("teach", HT, .06, "f"), ("kept", HT[:4], .05, "f")):
    x = at(a0)
    for m, ln in seq: place(music, flute(m, ln + .12, g) if v == "f" else cemb(m, g * 1.5) if v == "c" else glock(m, g), x); x += ln
for a0, seq, g in (("caught", [(50, .35), (56, .7)], .08), ("king", [(38, .5), (45, .4), (50, .8)], .11), ("real", [(39, .5), (45, .4), (51, .9)], .14), ("itsme", [(65, .3), (69, .3), (72, .7)], .09), ("row", [(60, .3), (64, .3), (67, .7)], .08), ("they", [(62, .3), (66, .3), (69, .8)], .10), ("cape", [(38, .4), (44, .9)], .14), ("knew", [(60, .25), (64, .25), (67, .25), (72, .7)], .10),
                   ("fight", [(m - 12, l * 1.05) for m, l in HT + HT2], .15), ("burst", [(50, .3), (57, .3), (62, .6)], .14), ("climb", [(m - 12, l * 1.05) for m, l in HT2], .15), ("top", [(38, .4), (44, .9)], .13), ("sun", [(62, .25), (66, .25), (69, .8)], .12), ("jump", [(67, .3), (71, .3), (74, .4)], .15), ("beam", [(74, .6)], .15), ("hall", [(m - 12, l) for m, l in HT2], .16), ("hitk", [(62, .3), (69, .3), (74, .9)], .17), ("land", [(62, .2), (66, .2), (74, .6)], .10), ("red", [(39, .3), (45, .6)], .13)):
    x = at(a0)
    for m, ln in seq: place(music, horn(m, ln + .25, g), x); place(music, horn(m - 12, ln + .25, g * .6), x); x += ln
for ns, a0, ln, g in (([38, 50, 57, 62, 65, 69], "hook", .9, .34), ([38, 50, 57, 62, 65], "school", .8, .20), ([38, 50, 53, 57, 62], "king", .8, .24), ([46, 53, 58, 62, 65], "come", .8, .26), ([39, 51, 54, 57, 60, 63], "real", 1.5, .34), ([38, 50, 56, 59, 62], "human", .9, .22), ([57, 61, 64, 69], "only", .8, .24), ([39, 51, 54, 57, 63], "cape", 1.3, .34),
                      ([38, 50, 57, 62, 65], "fight", .7, .26), ([46, 53, 58, 65], "leap", .7, .24), ([48, 55, 60, 67], "spin", .7, .24), ([38, 50, 57, 65, 69], "burst", .7, .28), ([38, 44, 50, 56, 62], "top", 1.1, .28), ([50, 57, 62, 66, 69, 74], "beam", .7, .3), ([50, 57, 62, 66, 69, 74], "hitk", 1.3, .34), ([39, 51, 54, 57, 63], "red", .85, .3)):
    organ(ns, at(a0), ln, g)
for ns, a, b, g in (([38, 44, 50], "hook", "except", .6), ([38, 44, 50], "caught", "lucky", .45), ([38, 44, 50], "out", "king", .5), ([38, 50, 57], "king", "smell", .8), ([38, 44, 50, 56], "smell", "fangs", .5), ([39, 45, 51], "past", "cry", .5), ([58, 62, 65], "cry", "quiet", .3), ([53, 57, 60, 65], "itsme", "heard", .6), ([53, 58, 62], "friend", "prin", .5), ([55, 60, 64, 67], "three", "smile", .7),
                    ([39, 45, 51], "oh", "forgot", .8), ([50, 57, 62, 65], "fight", "grab", .8), ([50, 57, 62, 65], "climb", "top", .8), ([38, 44, 50], "top", "said", .6), ([54, 57, 62, 66], "sun", "jump", .6), ([55, 59, 62, 67, 74], "jump", "petals", 1.0), ([54, 57, 62, 66], "petals", "furious", .5), ([55, 59, 62, 67], "first", "now", .7), ([50, 53, 56], "says", "red", .3), ([39, 45, 51], "red", None, .8)):
    choir(ns, at(a), at(b) - at(a), g * .28)
# the low string: eighth notes under the fight
for a0, a1, seq, step, g in (("forgot", "lady", [38, 38, 41, 38, 43, 38], .1744, .09), ("lady", "opened", [33, 33, 45, 33], .1744, .11), ("fight", "bite", [38, 38, 50, 38, 41, 38, 43, 45], .0872, .13), ("burst", "yell", [38, 38, 50, 38], .0872, .13), ("grab", "climb", [38, 38, 50, 38, 34, 34, 46, 34], .1744, .13), ("climb", "top", [36, 36, 48, 36, 38, 38, 50, 38], .0872, .14), ("hall", "hitk", [36, 36, 48, 36], .0872, .13)):
    tt0, k = at(a0), 0
    while tt0 < at(a1) - .05: place(music, low(seq[k % len(seq)], g, step * .9), tt0); k += 1; tt0 += step
# the beat: K = low drum, c = wooden clop, b = brush, T = big drum
for t0, t1, bpm, g, pat in (("hook", "except", 100, .5, "T..T"), ("lunch", "school", 188, .22, "K.cbcb"), ("school", "juice", 188, .30, "Kbcbcb"), ("juice", "back", 188, .24, "K.cbcb"), ("lucky", "mirrors", 200, .26, "Kbcbcb"), ("mirrors", "never", 188, .26, "K.cbcb"), ("king", "smell", 76, .5, "T.T"), ("party", "past", 188, .2, "K.cbcb"), ("step", "heard", 100, .36, "T.KK"),
                            ("friend", "prin", 128, .28, "K.cb"), ("prin", "snap", 150, .2, "K.c."), ("three", "smile", 128, .34, "TbKb"), ("cape", "forgot", 90, .5, "T.TT"), ("forgot", "lady", 172, .36, "T.KcK.Kc"), ("lady", "opened", 172, .36, "TKTK"), ("fight", "bite", 172, .52, "TbKcTKKc"), ("burst", "yell", 172, .50, "TbKcTKKc"), ("grab", "climb", 172, .42, "TbKcTKKc"), ("climb", "top", 172, .55, "TTKcTKKT"),
                            ("really", "sun", 100, .24, "K..K"), ("sun", "jump", 128, .34, "T.Kb"), ("jump", "beam", 172, .44, "TKKK"), ("hall", "hitk", 172, .55, "TbKcTKKc"), ("first", "land", 128, .28, "KbKb"), ("now", "hates", 124, .24, "K.cb"), ("beach", "box", 116, .26, "Kbcb"), ("box", "kept", 188, .28, "Kbcbcb")):
    tt0, k = at(t0), 0
    while tt0 < at(t1) - .08:
        c = pat[k % len(pat)]; h = rng.uniform(.85, 1.05)
        if c == "K": kick(tt0, g * h)
        elif c == "T": taiko(tt0, g * h)
        elif c == "c": clop(tt0, g * .6 * h)
        elif c == "b": brush(tt0, g * .4 * h)
        k += 1; tt0 += 30 / bpm
RISE = [(at(k) - ln, at(k)) for k, ln in (("school", .4), ("king", .4), ("real", .4), ("only", .4), ("they", .4), ("cape", .6), ("fight", .7), ("burst", .4), ("climb", .4), ("beam", .7), ("hitk", .6), ("first", .3), ("red", .5))]
for t0, t1 in RISE:
    n = int(max(.2, t1 - t0) * SR); tt = np.linspace(0, 1, n)
    place(music, (lp(rng.standard_normal(n), 3500) * tt ** 3 * .08 + np.sin(2 * np.pi * np.cumsum(180 + 620 * tt ** 2) / SR) * tt ** 2 * .04).astype(np.float32), t0)
_tt = np.arange(N) / SR
q = at
# (time, level): the holes for the jokes, the blown-out candles, the click and the last look
_q = [(0, 1), (q("back") - .05, 1), (q("back") + .02, .12), (q("caught") - .08, .15), (q("caught"), 1), (q("never"), 1), (q("never") + .6, .4), (q("one") - .1, .3), (q("one"), 1), (q("out") + .1, 1), (q("out") + .35, .15), (q("king") - .1, .2), (q("king"), 1),
      (q("party") - .06, 1), (q("party"), .9), (q("past") - .1, .5), (q("past"), 1), (q("quiet"), .7), (q("step"), 1), (q("heard") - .08, 1), (q("heard"), .12), (q("click") - .25, .02), (q("girl") - .1, .02), (q("girl"), .8), (q("prin"), .9), (q("snap") - .3, .9), (q("snap") - .2, 0), (q("three") - .1, 0), (q("three"), 1),
      (q("oh") - .1, 1), (q("oh"), .15), (q("cape") - .35, .1), (q("cape"), 1), (q("opened") - .05, 1), (q("opened"), .35), (q("fight") - .02, .6), (q("fight"), 1), (q("bite") - .04, 1), (q("bite") + .04, .12), (q("burst") - .02, .1), (q("burst"), 1), (q("why") - .1, 1), (q("why"), .5), (q("said"), .8), (q("sun") - .1, .8), (q("sun"), 1),
      (q("beam") - .12, 1), (q("beam") - .06, 0), (q("beam") - .01, 0), (q("beam"), 1), (q("furious") - .05, 1), (q("furious"), .15), (q("first") - .08, .15), (q("first"), 1), (q("hates") - .05, 1), (q("hates"), .15), (q("man") - .05, .2), (q("man"), 1), (q("even"), 1), (q("kept") - .1, 1), (q("kept"), .7), (q("says"), .5), (q("red") - .1, .4), (q("red"), 1), (DUR, 1)]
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

# Kevin's voice: a small reedy yelp
def yelp(t0, ln=.6, g=.10, f=760):
    n = int(ln * SR); u = np.linspace(0, 1, n); tt = np.arange(n) / SR; ph = np.cumsum(f * (1 + .35 * np.sin(np.pi * np.clip(u * 1.5, 0, 1)) - .15 * u + .05 * np.sin(2 * np.pi * 14 * tt))) / SR; x = 2 * (ph % 1) - 1
    place(sfx, ((bp(x, 900, 2400) + .4 * bp(x, 400, 900)) * np.minimum(1, tt / .02) * np.clip((1 - u) * 5, 0, 1) * g).astype(np.float32), t0)
def mumble(t0, ln, g=.05, f=520):
    x, k = t0, 0
    while x < t0 + ln: yelp(x, .10, g, f * (1 + .12 * ((k * 3) % 4 - 1.5))); x += .15; k += 1
def pulled(t0, g=.2): blade(t0, g, 1.0); ting(sfx, t0 + .1, g * .6); shimmer(t0 + .1, 1.0, g * 1.5, 24)
def dashes(t0, t1, g=.45): snowstep(t0, t1, .10, g)
def tonk(t0, g=.5): tok(t0, g, 780); tok(t0 + .13, g * .5, 860); tok(t0 + .22, g * .3, 900)
def ding(t0, g=.1): clink(t0, g, 1250); clink(t0 + .19, g * .5, 1250)
e = at
def eyesnap(t0, g=.5, f=900):
    """an eyelid snaps open: a dry click, a quick turn of the pattern, a glassy ring"""
    place(sfx, noise_burst(.05, 1800, 14, g), t0 + .10); place(sfx, sweep(f * .5, f * 1.6, .32, g * .16), t0 + .12); whoosh(sfx, t0 + .30, g * .45); ting(sfx, t0 + .14, g * .22)
def lie(t0, ln=1.0, g=.4):
    """a lie: a warm golden bell chord that pours out"""
    for f, a in ((587, 1), (740, .8), (880, .7), (1175, .5)):
        n = int(1.6 * SR); tt = np.arange(n) / SR; place(sfx, (np.sin(2 * np.pi * f * tt) + .3 * np.sin(2 * np.pi * f * 2.01 * tt)) * np.exp(-tt * 2.6) * np.minimum(1, tt / .008) * g * .16 * a, t0 + f / 60000)
    shimmer(t0, ln, g * 1.2, 36)
def copysnd(t0, g=.4): suckin(t0 + .05, .42, g * .7); magic(t0 + .1, g * .14, 500, 1500, .4); ting(sfx, t0 + .5, g * .28)
def breath(t0, ln=.9, g=.12): shh(t0, ln, g, 500, 2600)
def bighit(t0, g=1.4): place(sfx, boom(g, 100, 25, 2.6), t0); place(sfx, noise_burst(.45, 300, 8, g * .5), t0); clang(sfx, t0, g * .10)
# ---------------- effects ----------------
def fang(t0, g=.5): tok(t0, g, 1700); clink(t0 + .01, g * .25, 2900)                       # plastic teeth, clicking
def fangup(t0, g=.3): pop(t0, g); clink(t0 + .04, g * .4, 2600)
def bats(t0, ln, g=.08): flap(t0, ln, 11, g); [place(sfx, sweep(5200, 3800, .06, g * .3), t0 + x) for x in np.arange(.05, ln, .23)]
# 1-2. the rule, the secret
growl(.02, 1.4, .3, 52); stomp(.02, .8); bigbell(.05, .22, .8, 3.0); wind(0, 2.6, .10); bats(W(1, "is") + .1, .9); heart(e("except") + .1, .5); heart(e("except") + .55, .5)
clink(e("lunch") + .15, .2, 2100); clink(e("lunch") + .5, .2, 1700); boing(W(2, "lunch"), .12, 150); snowstep(e("so"), W(2, "plastic"), .4, .2); fang(W(2, "fangs") + .1, .6); bigbell(e("school") + .1, .2, .7, 3.0); bats(e("school") + .2, 1.4); walk(e("school"), e("juice"), .3)
# 3. a normal night
gulp(e("juice") + .25, .4); gulp(e("juice") + .5, .4); clink(W(3, "juice") + .25, .15, 1900); hiss(sfx, W(3, "hiss"), .8, .28); shimmer(W(3, "sun"), .5, .3, 14); creak(sfx, e("coffin") + .1, .25); thump(e("coffin") + .75, .9); snore(e("coffin") + 1.0, .25); crackle(e("back") + .35, .4, .3); yelp(e("back") + .5, .4, .10, 420)
# 4. caught
dashes(e("caught"), e("saw"), .5); yelp(e("caught") + .5, .5, .10, 640); chain(e("caught") + .7, .5, .12); wood_crash(sfx, e("saw") - .05, .3); drip(e("saw") + .4, .4); wind(e("saw"), 1.6, .12); crickets(e("saw") + .9, 1)
# 5. flying class
whoosh(sfx, e("lucky") + .2, .3); flap(e("lucky") + .2, 1.0, 6, .10); stone(e("was"), .3, .2); shh(e("was") + .35, .3, .2, 1500, 6000); boing(W(5, "cancelled") + .2, .12, 180)
for k in range(3): bigbell(e("every") + k * (e("mirrors") - e("every")) / 3, .10, 1.2 + .12 * k, 1.6); boing(e("every") + .25 + k * (e("mirrors") - e("every")) / 3, .08, 200 + 40 * k)
# 6. things he never thought about
walk(e("mirrors"), e("bread"), .35); shh(W(6, "covered") - .1, .45, .25, 500, 2600); shh(W(6, "covered") + .2, .3, .2, 500, 2600); tok(W(6, "sold"), .5, 700); clatter(sfx, W(6, "sold") + .05, 4, .1, .1); munch(W(6, "at"), 3, .10); boing(e("never") + .55, .10, 230)
# 7-8. the king
crackle(e("one"), 1.1, .12)
for k in range(9): shh(e("out") + k * .055, .12, .22, 700, 4200)
wind(e("out") + .1, 1.0, .25); stone(e("king") - .1, 1.4, .6); creak(sfx, e("king") + .1, .3); creak(sfx, e("king") + .7, .25)
for k in range(6): stomp(e("king") + .15 + k * .55, .55 + .08 * k)
bats(e("come"), 1.2, .10); wind(e("king"), 4.0, .16); bigbell(e("real"), .35, .5, 4.0); growl(e("real") + .2, 1.1, .32, 46); shh(e("smell") + .15, .5, .4, 400, 2600); shh(e("smell") + .75, .35, .4, 400, 2600); heart(W(8, "human"), .7); heart(W(8, "human") + .42, .7)
# 9-11. birthday fangs, the girl
rattle(e("fangs") + .1, 1.0, .20, 22); place(sfx, sweep(420, 900, .35, .10), W(9, "birthday")); pop(W(9, "party") + .1, .3); cheer(sfx, W(9, "birthday"), .7, .12)
stomp(e("past") + .1, 1.0); stomp(e("past") + .75, 1.0); stone(e("past") + .1, .5, .25); wind(e("past"), 1.6, .2); shh(e("past") + .3, .8, .2, 400, 1800); stomp(e("stop") + .1, 1.0); growl(e("stop") + .3, 1.2, .25, 50); slither(e("stop") + .4, .7, .2)
sob(e("cry") + .05, .10); sob(e("cry") + .55, .09); drip(e("cry") + .8, .3); heart(e("quiet") + .3, .5); heart(e("quiet") + 1.0, .5); breath(e("good") + .1, .6, .10); heart(e("good") + .7, .5); sob(e("good") + .35, .05)
# 12-13. the step, the click
stomp(e("step") + .28, .8); templebell(e("step") + .3, .25); walk(e("step"), e("step") + .7, .5); fangup(41.65, .5); ting(sfx, 41.68, .25); growl(e("itsme"), .8, .22, 55); whoosh(sfx, e("itsme"), .4); thump(e("only") + .1, 1.0); crowd(sfx, W(12, "human"), .7, .18)
fang(e("click"), .9); fang(e("click") + .13, .35); fang(e("click") + .30, .15); crickets(e("click") + .5, 1)
# 14-16. everybody
fangup(W(14, "fangs"), .4); fangup(W(14, "friend") + .1, .4)
for k in range(5): fangup(e("row") + .15 + k * .22, .4)
for k in range(5): creak(sfx, e("glued") + .1 + k * .24, .14); boing(e("glued") + .15 + k * .24, .05, 260 + 25 * k)
place(sfx, sweep(300, 1300, .35, .08), e("snap") - .38); pop(e("snap"), .6); boing(e("snap") + .03, .22, 190); fang(e("snap") + .40, .4); fang(e("snap") + .55, .25)
for k in range(26): fangup(e("three") + .1 + (k / 26) ** 1.3 * 2.6, .16 + .1 * rng.random())
crowd(sfx, e("three"), 3.2, .22); shimmer(e("they"), 1.0, .4, 28); cheer(sfx, e("they") + .2, .9, .2)
# 17-18. a buffet
stone(e("smile") + .2, .5, .2); ting(sfx, W(17, "smiled") + .2, .3); breath(e("oh"), .6, .22); growl(W(17, "buffet"), .7, .22, 60); suckin(e("cape") - .5, .5, .4); bighit(e("cape"), 1.6); wind(e("cape"), 1.5, .4); roar(sfx, e("cape") + .1, 1.2, .5, 130, 60); bats(e("cape") + .1, 1.2, .14); scream(e("cape") + .2, .7, .08)
growl(e("forgot"), 1.2, .3, 58); wind(e("forgot"), 1.4, .2); dashes(e("wed"), e("knew"), .3); blade(e("wed") + .4, .15, .6); clang(sfx, e("wed") + .7, .15); tok(e("knew") + .2, .6, 700)
for k in range(4): stomp(e("knew") + .1 + k * .35, .5)
cheer(sfx, W(18, "everything"), 1.2, .25)
# 19. garlic bread, the fight
clang(sfx, e("lady") + .2, .2); creak(sfx, e("opened") - .1, .3); fire(sfx, e("opened"), .9, .4); shimmer(e("opened"), .9, .7, 34); place(sfx, sweep(500, 1500, .5, .07), e("opened"))
for k in range(9): whoosh(sfx, e("fight") + .22 + k * .07, .25); thump(e("fight") + .55 + k * .07, .5)
roar(sfx, e("leap"), .9, .8, 170, 80); whoosh(sfx, e("leap") + .2, .9); bighit(e("spin") - .12, 1.5); wood_crash(sfx, e("spin") - .1, .6)
for k in range(5): whoosh(sfx, e("spin") + .05 + k * .16, .6)
clang(sfx, e("spin") + .55, .5); bighit(e("spin") + .55, 1.0); clatter(sfx, e("spin") + .6, 14, .3, .2); munch(e("bite") - .05, 1, .7); boing(e("bite") + .15, .10, 140); suckin(e("bite") + .15, .4, .4); bighit(e("burst"), 2.0); swirl(sfx, e("burst"), .8, .4); shatter(sfx, e("burst"), .5); roar(sfx, e("yell"), .75, .9, 120, 48); wind(e("yell"), .8, .3)
# 20-22. up the tower
blade(e("grab") + .3, .2, .7); ting(sfx, e("grab") + .4, .3); dashes(e("run") - .3, e("climb"), .6); wind(e("tower"), 1.0, .2)
for k in range(8): stomp(e("climb") + .1 + k * .42, .7 + .06 * k); stone(e("climb") + .1 + k * .42, .3, .5); clatter(sfx, e("climb") + .15 + k * .42, 4, .1, .2)
dashes(e("climb"), e("top"), .35); roar(sfx, e("climb") + 1.4, .9, .5, 130, 60); bighit(e("top") + .1, 1.6); stone(e("top") + .1, .8, .6); wind(e("top"), 6.4, .18); growl(e("why") - .1, 1.3, .28, 48); breath(e("said"), .6, .12); heart(e("said") + .3, .4); heart(e("said") + 1.1, .4); heart(e("said") + 1.9, .4); ting(sfx, e("really") + .9, .25)
# 23. the sun
shimmer(e("sun"), 1.4, .7, 44); birds(e("sun") + .2, 1.0, .04); growl(e("sun") + .5, .8, .2, 60); whoosh(sfx, e("jump"), .9); wind(e("jump"), .9, .3); ting(sfx, e("beam"), .5); beamsnd(e("beam"), .7, .22); bighit(e("beam"), 1.2)
_h = np.linspace(e("hall") + .05, e("hitk") - .15, 14)
for k, x in enumerate(_h): ting(sfx, x, .16 + .01 * k); place(sfx, sweep(900 + 90 * k, 1700 + 110 * k, .14, .07), x)
beamsnd(e("hall"), 2.4, .16); crowd(sfx, e("hall"), 2.2, .18); suckin(e("hitk") - .5, .5, .4); beamsnd(e("hitk"), 1.4, .32); fire(sfx, e("hitk"), 1.4, .5); bighit(e("hitk"), 1.6); roar(sfx, e("hitk") + .15, 1.2, .7, 190, 70); cracks(sfx, e("hitk") + .5, e("petals"), 50, .8)
bighit(e("petals"), 1.6); swirl(sfx, e("petals"), 1.1, .4); shimmer(e("petals"), 1.6, .8, 60); petals(e("petals") + .2, .5); petals(e("petals") + .6, .4)
# 24-25. the janitor, the first flying class
tok(e("furious") + .3, .6, 520); clang(sfx, W(24, "furious"), .14); thump(W(24, "furious"), .6); mumble(W(24, "furious") + .1, .6, .06, 230)
wind(e("first"), 1.5, .4); flap(e("first"), 1.3, 9, .14); yelp(e("first") + .2, .9, .08, 700); boing(e("land"), .24, 120); shh(e("land"), .5, .3, 400, 2600); cheer(sfx, e("land"), 1.1, .5)
# 26-27. now
birds(e("now"), 2.6, .035); ding(e("now") + .2, .2); ding(e("now") + .6, .2); walk(e("now"), e("morning"), .3); clink(W(26, "morning") + .1, .10, 1500); snore(e("hates") + .1, .4); snore(e("hates") + .8, .35)
drip(e("man") + .5, .3); waves(e("beach") - .1, 2.2, .22); gull(sfx, e("beach") + .3, .10); gull(sfx, e("beach") + 1.1, .08); place(sfx, sweep(900, 1200, .1, .05), e("tan") + .3); ting(sfx, W(27, "tan") + .05, .25); gulp(W(27, "tan") + .3, .2)
# 28-30. one big box, and the janitor
for k in range(16): fang(e("box") + .35 + k * .2 + .05 * rng.random(), .3)
thump(e("box") + .1, .6); giggle(e("kids") + .1, .6, 640, .07, 8); boing(e("even") + .4, .12, 200); fang(W(28, "principal") + .55, .7); shh(e("kept"), .3, .2, 1200, 4200); shh(e("kept") + .45, .3, .2, 1200, 4200); shh(e("kept") + .9, .3, .2, 1200, 4200); drip(e("kept") + .7, .25)
for k in range(3): creak(sfx, e("says") + .1 + k * .3, .12); tok(e("says") + .2 + k * .3, .25, 1500)
crickets(e("grin") - .1, 1); ting(sfx, e("grin") + .1, .3); eyesnap(e("red"), 1.0, 380); growl(e("red"), .85, .34, 48); bighit(e("red") + .22, 1.0)
for k in range(5): shh(e("red") + .2 + k * .04, .12, .25, 700, 4200)
voice = np.zeros(N, np.float32)
takes = {i: load(f"{FD}/voice/l{i}.wav") for i in lines}
for i, ln in lines.items():
    place(voice, takes[i], ln["from"])

def ride(x, amt, win=1.2, floor=.12):
    """even out a stem: slow gain that lifts quiet passages and holds back loud ones; real silences stay silent"""
    k = int(win * SR); e2 = np.sqrt(np.maximum(0, np.convolve(np.pad(x[::64] ** 2, (k // 128, k // 128), "edge"), np.ones(k // 64) / (k // 64), "same"))); e2 = np.interp(np.arange(len(x)), np.arange(len(e2)) * 64 - (k // 128) * 64, e2)
    ref = np.percentile(e2, 90); return (x * (ref / np.maximum(e2, ref * floor)) ** amt).astype(np.float32)
music = ride(music, .6)
sfx = ride(sfx, .5, .8, .06); sfx = np.tanh(sfx / np.percentile(np.abs(sfx), 99.7) * .9).astype(np.float32)
gain = float(sys.argv[1]) if len(sys.argv) > 1 else 0.0
norm = lambda x, p: x / (np.abs(x).max() + 1e-9) * p
for name, x, pk in (("voice", voice, .9), ("music", music, .5), ("sfx", sfx, .8)):
    wavfile.write(f"{FD}/voice/stem_{name}.wav", SR, norm(x, pk).astype(np.float32))
subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-y", "-i", f"{FD}/voice/stem_music.wav", "-i", f"{FD}/voice/stem_voice.wav", "-i", f"{FD}/voice/stem_sfx.wav",
                "-filter_complex", "[1]asplit=3[v][vk][vs];[0][vk]sidechaincompress=threshold=0.04:ratio=6:attack=20:release=350[m];[2][vs]sidechaincompress=threshold=0.05:ratio=2.6:attack=12:release=220[fx];"
                f"[m]volume=0.66[mm];[fx]volume=0.50[s];[v]volume=1.25[vv];[mm][s][vv]amix=inputs=3:normalize=0,volume={gain}dB,alimiter=limit=0.89:level=false[o]",
                "-map", "[o]", "-ar", "48000", "-ac", "2", f"{FD}/audio.wav"], check=True)
out = subprocess.run(["ffmpeg", "-nostdin", "-i", f"{FD}/audio.wav", "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr
print("loudness", [l for l in out.splitlines() if "I:" in l][-1].strip())

