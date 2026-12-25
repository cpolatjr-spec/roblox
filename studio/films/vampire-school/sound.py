"""Timeline + soundtrack for "In This Town, You Wake Up With Magic EYES".

Places the narration lines with pauses, writes timeline.js (line times, the start of every word, captions) and
renders the score + sound effects + voice mix to audio.wav.
Run: python3 films/magic-eyes/sound.py [master_gain_dB] [--timeline]   (aim for about -14.5 LUFS; it prints the loudness)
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
_PAUSE = {1: 0.12, 2: 0.18, 3: 0.18, 4: 0.2, 5: 0.2, 6: 0.25, 7: 0.4, 8: 0.15, 9: 0.2, 10: 0.35, 11: 0.45, 12: 0.35, 13: 0.12, 14: 0.5, 15: 0.85, 16: 0.2, 17: 0.3, 18: 0.4, 19: 0.25, 20: 0.4, 21: 0.6, 22: 0.6, 23: 0.6, 24: 0.15, 25: 0.45, 26: 0.25, 27: 3.2, 28: 0.2, 29: 1.35, 30: 0.9, 31: 0.6, 32: 0.3, 33: 0.4, 34: 5.2, 35: 2.6, 36: 0.9, 37: 0.6, 38: 1.2, 39: 0.3, 40: 1.4, 41: 0.25, 42: 3.1, 43: 0.4, 44: 0.35, 45: 0.3, 46: 1.25, 47: 0.8, 48: 1.6, 49: 0.3, 50: 0.6, 51: 0.3, 52: 0.25, 53: 0.5, 54: 1.2}
SEQ = [("P", 0.05, 0)] + [("L", i, _PAUSE.get(i, 0.2)) for i in range(1, len(TXT) + 1)]

YE, RE, GR, BL, PU, WH = "#ffd84a", "#ff5a50", "#7ce85a", "#62c8ff", "#c79bff", "#dbe8ff"      # gold and one colour per rank
COLORS = {1: {"magic": YE, "eyes": YE}, 2: {"green": GR, "dark": GR}, 3: {"white": WH, "walls": WH}, 4: {"blue": BL, "nothing": BL}, 5: {"purple": PU, "parking": PU}, 6: {"red": RE, "copy": RE}, 7: {"gold": YE}, 8: {"lies": YE, "glows": YE}, 9: {"lit": YE}, 10: {"hair": YE, "glowed": YE}, 11: {"closed": YE, "twice": YE}, 12: {"z": YE, "gold": YE}, 13: {"fine": YE}, 14: {"glowed": YE}, 15: {"red": RE}, 16: {"copied": RE}, 17: {"stop": RE, "gold": YE}, 18: {"bathhouse": PU, "street": PU}, 19: {"walls": WH}, 20: {"gold": YE}, 21: {"moon": RE, "eye": RE}, 22: {"look": RE}, 24: {"strongest": YE, "handsome": YE}, 26: {"gold": YE}, 27: {"lie": YE}, 28: {"nobody": RE}, 29: {"do": YE}, 30: {"armor": RE}, 31: {"closed": YE}, 32: {"scared": YE}, 33: {"no": YE}, 34: {"there": YE}, 35: {"waved": BL}, 36: {"birthday": YE}, 37: {"dont": YE, "down": RE}, 39: {"moon": RE}, 40: {"gold": YE}, 41: {"nothing": BL}, 42: {"gold": YE}, 44: {"fine": YE}, 45: {"gold": YE}, 46: {"again": YE}, 47: {"not": WH}, 50: {"delicious": YE}, 51: {"fine": YE, "twice": YE}, 53: {"normal": YE}, 54: {"gold": YE}}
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

# ---------------- score: koto and bamboo flute for the bathhouse town, a low choir for the red moon; the fight is big drums, a driving low string and the hero's tune on brass ----------------
HF, HB = W(34, "are") + .62, L1(35)      # the fist comes down / the end of "he waved"
T_ = {"hook": 0.0, "wake": W(1, "one"), "eyes": W(1, "magic"), "green": L0(2), "sis": W(2, "you"), "read": W(2, "my"), "soup": W(2, "and"), "white": L0(3), "thru": W(3, "you"), "uncle": W(3, "my"), "blue": L0(4), "noth": W(4, "nothing"), "teach": W(4, "our"), "hugs": W(4, "shes"), "purple": L0(5), "lift": W(5, "you"), "just": W(5, "just"), "park": W(5, "the"), "red": L0(6), "copy": W(6, "you"), "nobody": W(6, "nobodys"),
      "sleep": L0(7), "gold": W(7, "mine"), "lies": L0(8), "fake": W(8, "if"), "mom": L0(9), "lit": W(9, "she", 1), "dad": L0(10), "hair": W(10, "it"), "closed": L0(11), "snore": W(11, "dad"), "twice": W(11, "so"), "z": L0(12), "spec": W(12, "she"), "zgold": W(12, "gold"), "kai": L0(13), "walk": W(13, "every"), "fine": W(13, "and"), "bridge": L0(14), "roof": W(14, "but"), "morn": L0(15), "opened": W(15, "opened"),
      "cheer": L0(16), "c1": W(16, "kai"), "c2": W(16, "he"), "c3": W(16, "the", 1), "copied": W(16, "copied", 2), "stop": L0(17), "why": W(17, "he"), "happier": W(17, "ive"), "kgold": W(17, "gold"), "bath": L0(18), "catch": W(18, "kai"), "back": W(18, "and"), "street": W(18, "whole"), "ran": L0(19), "wall": W(19, "hide"), "pan": L0(20), "bent": W(20, "it"), "never": W(20, "she"), "pgold": W(20, "gold"),
      "melt": L0(21), "moon": W(21, "one"), "look": L0(22), "did": W(22, "everybody"), "itoo": L0(23), "dream": L0(24), "statue": W(24, "i", 1), "hand": W(24, "it"), "everyb": L0(25), "love": W(25, "and"), "dgold": L0(26), "whole": W(26, "whole"), "lie": L0(27), "crack": L1(27) - .12, "wakeup": L1(27) + 1.5, "kaisaid": L0(28), "ido": L0(29), "tile": L1(29) + .15, "so": L0(30), "rise": W(30, "up"), "wore": W(30, "and"), "onemore": L0(31), "closedm": W(31, "so"),
      "void": L0(32), "yell": W(32, "kai"), "heno": L0(33), "no": W(33, "no"), "there": L0(34), "fist": L1(34) + .02, "tub": L0(35), "waved": W(35, "he"), "dive": L1(35) + .12, "clash": L1(35) + .94, "ring": L1(35) + 1.56, "hit": L0(36), "went": W(36, "went"), "party": W(36, "and"), "rubble": W(36, "party"), "stay": L0(37), "dont": W(37, "i"), "any": W(37, "i", 1), "never2": L0(38), "beam": L0(39), "beam2": W(39, "it"), "but": L0(40), "run": W(40, "so"), "jump": L1(40) - .35,
      "scream": L0(41), "touch": W(41, "nothing"), "last": L0(42), "stopf": L1(42) + .05, "burst": L1(42) + 2.05, "didnt": L0(43), "ask": W(43, "i", 1), "hesaid": L0(44), "flash": L0(45), "only": W(45, "i"), "again": W(45, "and"), "so2": L0(46), "quiet": W(46, "again") + .5, "tear": L0(47), "not": W(47, "im"), "nothing": L0(48), "homes": L1(48) - .28, "eyesback": L0(49), "hugb": W(49, "back"), "wall2": W(49, "even") + .42, "eats": L0(50), "soup2": W(50, "he"), "both": W(50, "we"), "see": W(50, "i"),
      "when": L0(51), "ask2": W(51, "we"), "strang": L0(52), "hat": W(52, "nice"), "hello": L0(53), "never3": L0(54), "shadow": W(54, "so")}
music = np.zeros(N, np.float32)
DM, BB, CC, GM, AA, FF, DD, GG = [38, 50, 57, 62, 65], [46, 53, 58, 62, 65], [48, 55, 60, 64, 67], [43, 55, 58, 62, 67], [45, 52, 57, 61, 64], [41, 53, 57, 60, 65], [50, 57, 62, 66, 69], [43, 50, 55, 59, 62]
FEAR, FEAR2 = [38, 44, 50, 53, 56], [39, 45, 51, 54, 57]
BIG, BIGB, BIGC = [38, 50, 57, 62, 65, 69, 74], [34, 46, 53, 58, 65, 70, 74], [36, 48, 55, 60, 67, 72, 76]
SEC = [("hook", FEAR, .16, 1900), ("wake", GG, .09, 2200), ("eyes", DD, .12, 3000), ("green", GM, .07, 1500), ("soup", CC, .08, 2000), ("white", FF, .08, 1800), ("uncle", CC, .08, 2000), ("blue", GG, .08, 2000), ("teach", CC, .08, 2000), ("purple", BB, .10, 1700), ("park", CC, .08, 2000), ("red", DM, .13, 1500), ("nobody", FEAR, .10, 1000),
       ("sleep", GG, .06, 1200), ("gold", DD, .14, 3000), ("lies", GG, .09, 2000), ("mom", CC, .09, 2000), ("lit", DD, .11, 2800), ("dad", GG, .08, 1800), ("closed", GM, .07, 1200), ("twice", CC, .06, 1500), ("z", GG, .08, 2000), ("spec", CC, .09, 2400), ("zgold", DM, .05, 900), ("kai", FF, .11, 2400), ("fine", BB, .09, 1700), ("bridge", GM, .08, 1200), ("roof", DM, .09, 1000), ("morn", DM, .07, 800), ("opened", FEAR, .17, 2400),
       ("cheer", FF, .12, 2800), ("c1", DM, .12, 1700), ("c2", FEAR, .12, 1700), ("c3", FEAR2, .13, 1700), ("stop", GM, .09, 1100), ("happier", FEAR, .12, 1500), ("bath", DM, .14, 2000), ("back", FEAR2, .15, 2000), ("street", BIGB, .17, 2800), ("ran", GM, .12, 2200), ("wall", FEAR, .10, 1100), ("pan", DM, .12, 2000), ("bent", CC, .05, 1500), ("never", CC, .08, 1800), ("pgold", DD, .10, 2400),
       ("melt", FEAR, .13, 1300), ("moon", FEAR2, .18, 2200), ("look", FEAR, .15, 1500), ("itoo", DM, .10, 900), ("dream", DD, .12, 3200), ("statue", GG, .12, 3000), ("hand", CC, .10, 2600), ("everyb", DD, .12, 3000), ("love", GG, .09, 2200), ("dgold", CC, .10, 1800), ("whole", FEAR, .12, 2400), ("lie", FEAR2, .13, 1500), ("crack", FEAR, .15, 2600), ("wakeup", DM, .12, 1000), ("kaisaid", FEAR, .11, 1000), ("ido", BB, .12, 1700), ("tile", DM, .06, 700),
       ("so", FEAR, .13, 1300), ("wore", FEAR2, .18, 2400), ("onemore", FEAR, .15, 1500), ("closedm", DM, .10, 900), ("void", DM, .03, 500), ("there", BB, .07, 1200), ("fist", BIG, .17, 2800), ("tub", BIGB, .15, 2400), ("dive", BIGC, .16, 3000), ("clash", BIG, .16, 3000), ("ring", BIG, .20, 3800), ("hit", DM, .15, 2000), ("rubble", GM, .05, 800), ("stay", DM, .10, 1000), ("any", BB, .12, 1500), ("never2", BIGC, .13, 2000),
       ("beam", FEAR, .18, 2000), ("beam2", FEAR2, .19, 2400), ("but", BB, .12, 1600), ("run", BIG, .19, 3200), ("jump", BIGB, .20, 3600), ("scream", FEAR, .17, 2000), ("touch", FEAR2, .16, 2000), ("last", BIGC, .16, 3000), ("stopf", DM, .04, 600), ("burst", BIG, .20, 3800), ("didnt", BB, .11, 1700), ("ask", FF, .10, 1500), ("hesaid", GM, .08, 1100), ("flash", BB, .08, 1300), ("only", GM, .08, 1100), ("so2", FF, .08, 1100), ("quiet", DM, .02, 500),
       ("tear", BB, .07, 1000), ("not", FF, .10, 1500), ("nothing", BB, .09, 1300), ("homes", DD, .13, 2400), ("eyesback", GG, .12, 2600), ("wall2", CC, .08, 1900), ("eats", GG, .09, 1900), ("both", CC, .07, 1700), ("when", BB, .09, 1700), ("ask2", DD, .11, 2200), ("strang", GM, .08, 1300), ("hello", FEAR, .09, 1100), ("never3", FEAR2, .14, 1500), ("shadow", FEAR, .18, 2200)]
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
# arpeggios: koto (k), harp (h), music box (g), nylon string (u)
PD_, PG, PC, PF, PB, PM = [62, 69, 74, 78, 74, 69], [55, 62, 67, 71, 67, 62], [60, 64, 67, 72, 67, 64], [57, 60, 65, 69, 65, 60], [58, 62, 65, 70, 65, 62], [57, 62, 65, 69, 65, 62]
IN = [62, 63, 67, 69, 74, 69, 67, 63]                                                  # the old Japanese scale, for everything that is not quite right
hi = lambda p: [m + 12 for m in p]
for a0, a1, arp, step, g, v in (("wake", "eyes", hi(PG), .11, .07, "k"), ("eyes", "green", hi(PD_), .08, .08, "k"), ("green", "soup", IN, .2, .08, "k"), ("soup", "white", PC, .2, .08, "u"), ("white", "uncle", PF, .17, .08, "k"), ("uncle", "blue", PC, .17, .09, "u"), ("blue", "teach", PG, .17, .08, "k"), ("teach", "purple", PC, .2, .08, "u"), ("purple", "park", PB, .15, .09, "k"), ("park", "red", PC, .2, .09, "u"), ("red", "nobody", IN, .13, .09, "k"),
                                ("sleep", "gold", hi(PG), .24, .05, "g"), ("gold", "lies", hi(PD_), .08, .09, "h"), ("lies", "mom", PG, .17, .09, "k"), ("mom", "lit", PC, .17, .09, "u"), ("lit", "dad", hi(PD_), .10, .08, "h"), ("dad", "closed", PG, .19, .09, "u"), ("closed", "twice", hi(IN), .24, .045, "g"), ("twice", "z", PC, .22, .07, "u"), ("z", "zgold", PG, .17, .08, "k"), ("kai", "walk", PF, .125, .10, "k"), ("walk", "bridge", PB, .17, .09, "k"), ("bridge", "roof", PM, .24, .08, "h"), ("roof", "morn", PM, .32, .06, "h"),
                                ("cheer", "c1", hi(PF), .11, .09, "k"), ("c1", "stop", IN, .12, .10, "k"), ("stop", "why", PM, .26, .08, "k"), ("bath", "ran", IN, .09, .10, "k"), ("ran", "wall", PM, .10, .11, "k"), ("never", "pgold", PC, .2, .09, "u"), ("pgold", "melt", hi(PD_), .10, .07, "h"), ("melt", "moon", IN, .11, .07, "k"),
                                ("dream", "statue", hi(PD_), .10, .08, "h"), ("statue", "hand", hi(PG), .10, .09, "h"), ("hand", "everyb", hi(PC), .15, .08, "g"), ("everyb", "love", hi(PD_), .10, .09, "h"), ("love", "dgold", hi(PG), .17, .08, "g"), ("dgold", "whole", hi(IN), .17, .06, "g"), ("whole", "lie", hi(IN), .10, .07, "h"), ("ido", "tile", PB, .18, .08, "k"),
                                ("fist", "tub", PM, .0872, .11, "k"), ("tub", "dive", PB, .0872, .10, "k"), ("run", "jump", PM, .0833, .11, "k"), ("jump", "scream", hi(PB), .0833, .11, "k"),
                                ("didnt", "ask", PB, .26, .07, "h"), ("ask", "hesaid", PF, .24, .07, "h"), ("flash", "only", hi(PM), .16, .05, "g"), ("only", "so2", PM, .30, .06, "h"), ("so2", "quiet", PF, .30, .06, "h"), ("not", "nothing", PF, .24, .06, "h"), ("nothing", "homes", PB, .24, .07, "h"), ("homes", "eyesback", hi(PD_), .11, .10, "h"), ("eyesback", "hugb", hi(PG), .10, .10, "k"), ("hugb", "wall2", hi(PG), .17, .08, "h"), ("wall2", "eats", PC, .17, .09, "u"),
                                ("eats", "soup2", PG, .17, .09, "k"), ("soup2", "both", PC, .17, .09, "u"), ("both", "when", PC, .22, .07, "u"), ("when", "ask2", PB, .22, .08, "k"), ("ask2", "strang", PD_, .17, .09, "k"), ("strang", "hello", PM, .2, .08, "k"), ("hello", "never3", IN, .26, .07, "k"), ("never3", "shadow", hi(IN), .16, .06, "g")):
    tt0, k = at(a0), 0
    while tt0 < at(a1) - .05:
        m = arp[k % len(arp)]; gg = g * (1 if k % 3 == 0 else .72); place(music, uke(m, gg) if v == "u" else harp(note(m), gg) if v == "h" else koto(m, gg) if v == "k" else glock(m, gg), tt0); k += 1; tt0 += step
# the hero's tune: shy on the flute, wide on the brass when he runs, slow and warm in the hug
HT = [(62, .35), (65, .17), (67, .17), (69, .70), (72, .35), (69, .17), (67, .17), (65, .70)]
HT2 = [(67, .35), (69, .17), (72, .17), (74, .70), (77, .35), (76, .17), (72, .17), (74, .87)]
up = lambda s, k=12: [(m + k, l) for m, l in s]
slow = lambda s, k: [(m, l * k) for m, l in s]
for a0, seq, g, v in (("green", [(74, .4), (75, .2), (74, .6)], .05, "f"), ("uncle", [(76, .17), (74, .17), (72, .17), (67, .4)], .05, "f"), ("hugs", [(79, .2), (76, .2), (72, .5)], .05, "f"), ("park", [(72, .17), (76, .17), (79, .17), (84, .4)], .05, "f"), ("gold", up(HT[:4]), .07, "f"), ("lies", up(HT[4:]), .05, "f"), ("lit", [(78, .2), (81, .2), (86, .6)], .05, "f"), ("hair", [(71, .2), (67, .2), (62, .5)], .05, "f"), ("spec", [(76, .25), (79, .25), (84, .6)], .05, "b"),
                      ("kai", up(HT2[:5]), .06, "f"), ("fine", [(77, .3), (74, .3), (70, .8)], .05, "f"), ("roof", slow(up(HT[4:]), 1.1), .06, "f"), ("cheer", [(77, .17), (81, .17), (84, .5)], .055, "f"), ("never", [(76, .2), (74, .2), (72, .5)], .05, "f"), ("statue", [(74, .2), (79, .2), (83, .5)], .06, "f"), ("everyb", [(81, .2), (78, .2), (81, .5)], .05, "b"), ("love", [(79, .3), (76, .3), (74, .6)], .05, "b"),
                      ("fist", up(HT2 + HT[:2]), .06, "f"), ("run", up(HT[:6]), .08, "f"), ("ask", slow(up(HT[:4]), 1.2), .055, "f"), ("so2", slow(up(HT[:4]), .9), .055, "f"), ("not", slow(up(HT[4:]), 1.1), .055, "f"), ("homes", up(HT2[:5]), .075, "f"), ("eyesback", [(79, .17), (83, .17), (86, .5)], .06, "f"), ("eats", [(74, .17), (79, .17), (83, .17), (79, .5)], .05, "f"), ("both", [(76, .2), (72, .2), (79, .5)], .045, "f"), ("ask2", up(HT[:4]), .06, "f"), ("strang", [(74, .3), (75, .3), (74, .6)], .05, "f")):
    x = at(a0)
    for m, ln in seq: place(music, flute(m, ln + .12, g) if v == "f" else glock(m, g), x); x += ln
for a0, seq, g in (("hook", [(38, .5), (44, .6)], .14), ("red", [(50, .35), (56, .5)], .09), ("opened", [(38, .5), (44, .4), (50, 1.0)], .13), ("c2", [(50, .4), (51, .5)], .08), ("bath", [(50, .3), (57, .7)], .11), ("street", [(46, .3), (53, .3), (58, .6)], .13), ("moon", [(39, .6), (45, .5), (51, .8)], .14), ("did", [(44, .4), (50, .7)], .10), ("crack", [(38, .4), (44, 1.0)], .12), ("ido", [(58, .3), (62, .6)], .09), ("wore", [(39, .5), (45, .5), (51, 1.0)], .15), ("onemore", [(38, .4), (44, .8)], .11),
                   ("fist", [(50, .36), (62, .35), (65, .18), (67, .18), (69, .70), (72, .35), (69, .18), (67, .18), (69, .8), (67, .35), (69, .18), (72, .18), (74, .8)], .14), ("tub", [(70, .35), (69, .18), (65, .18), (67, .6)], .10), ("ring", [(50, .4), (57, .4), (62, .6)], .15), ("beam", [(38, .5), (44, .5)], .15), ("beam2", [(39, .5), (45, .6), (51, .6)], .16), ("run", HT, .15), ("jump", [(70, .3), (74, .3), (77, .9)], .16), ("scream", [(44, .4), (50, .6)], .13), ("burst", [(62, .2), (69, .2), (74, .8)], .17), ("homes", HT2[:5], .10), ("shadow", [(38, .3), (44, .3), (45, 1.2)], .14)):
    x = at(a0)
    for m, ln in seq: place(music, horn(m, ln + .25, g), x); place(music, horn(m - 12, ln + .25, g * .6), x); x += ln
for ns, a, b, g in (([38, 44, 50], "hook", "wake", .7), ([38, 44, 50], "opened", "cheer", .7), ([39, 45, 51], "happier", "bath", .45), ([38, 44, 50], "melt", "moon", .5), ([39, 45, 51], "moon", "itoo", .8), ([50, 54, 57], "dream", "everyb", .45), ([38, 44, 50, 56], "whole", "crack", .5), ([38, 44, 50], "wakeup", "ido", .5), ([38, 44, 50], "rise", "wore", .5), ([39, 45, 51], "wore", "closedm", .8), ([50, 57, 62], "fist", "tub", .6), ([46, 53, 58, 65], "tub", "clash", .55), ([50, 57, 62, 69], "ring", "hit", .8),
                    ([58, 62, 65], "any", "never2", .5), ([48, 55, 60], "never2", "beam", .5), ([38, 44, 50], "beam", "but", .9), ([50, 57, 62, 65], "run", "scream", .9), ([39, 45, 51], "scream", "last", .6), ([50, 57, 62, 69], "burst", "didnt", .9), ([58, 62, 65], "didnt", "flash", .4), ([53, 57, 60], "so2", "quiet", .3), ([58, 62, 65], "not", "homes", .5), ([50, 57, 62, 66], "homes", "hugb", .7), ([38, 44, 50], "never3", None, .7)):
    choir(ns, at(a), at(b) - at(a), g * .28)
# the low string: eighth notes under the fight
for a0, a1, seq, step, g in (("ran", "wall", [38, 38, 41, 43], .17, .09), ("bath", "ran", [38, 38, 38, 44], .20, .09), ("fist", "tub", [38, 38, 50, 38, 41, 38, 43, 45], .1744, .16), ("tub", "dive", [34, 34, 46, 34, 36, 36, 48, 36], .1744, .13), ("dive", "clash", [36, 48], .0872, .15), ("hit", "party", [38, 50], .13, .13), ("beam", "but", [38, 38, 44, 38], .26, .14), ("run", "jump", [38, 38, 50, 38, 41, 38, 43, 45], .1667, .17), ("jump", "scream", [34, 34, 46, 34, 36, 36, 48, 36], .1667, .17), ("scream", "last", [38, 39], .13, .13)):
    tt0, k = at(a0) + (.35 if a0 == "fist" else 0), 0
    while tt0 < at(a1) - .05: place(music, low(seq[k % len(seq)], g, step * .9), tt0); k += 1; tt0 += step
# the beat: K = low drum, c = wooden clop, b = brush, T = big drum
for t0, t1, bpm, g, pat in (("hook", "wake", 112, .50, "T.TT"), ("eyes", "green", 150, .28, "K.c."), ("sis", "soup", 100, .2, "K.c."), ("thru", "blue", 124, .22, "K.cb"), ("noth", "purple", 124, .24, "K.cb"), ("lift", "red", 112, .28, "K.cb"), ("red", "nobody", 100, .34, "T..K"), ("lies", "mom", 124, .22, "K.cb"), ("mom", "closed", 132, .24, "Kbcb"), ("z", "zgold", 124, .22, "K.cb"), ("kai", "bridge", 128, .28, "KbcbKKcb"), ("cheer", "c1", 140, .3, "KcKc"), ("c1", "copied", 108, .34, "T.K."),
                            ("bath", "back", 152, .38, "TKcK"), ("street", "ran", 152, .46, "TTTT"), ("ran", "wall", 176, .36, "KcKcKbcc"), ("wall", "pan", 90, .3, "T..."), ("pan", "bent", 152, .36, "TKcK"), ("never", "pgold", 120, .2, "K.cb"), ("melt", "moon", 140, .28, "KKKK"), ("moon", "itoo", 84, .5, "T..T"), ("statue", "hand", 128, .24, "K.cb"), ("everyb", "love", 140, .28, "KcKc"), ("so", "wore", 120, .34, "T.KK"), ("wore", "onemore", 140, .5, "TTTT"), ("onemore", "closedm", 96, .44, "T..T"),
                            ("fist", "tub", 172, .50, "TbKcTKKc"), ("tub", "waved", 172, .40, "TbKcTKKc"), ("waved", "dive", 172, .26, "KbcbKbcb"), ("dive", "clash", 344, .30, "KKKK"), ("ring", "hit", 100, .55, "T..T"), ("hit", "went", 172, .40, "TKTK"), ("any", "never2", 76, .3, "K..K"), ("never2", "beam", 100, .4, "T.KK"), ("beam", "but", 116, .52, "T.TT"), ("run", "jump", 180, .55, "TbKcTKKc"), ("jump", "scream", 180, .55, "TKTKTKTT"), ("scream", "last", 116, .5, "T.TT"),
                            ("homes", "hugb", 112, .32, "K.cb"), ("wall2", "eats", 124, .24, "K.cb"), ("eats", "both", 128, .24, "Kbcb"), ("ask2", "strang", 116, .24, "K.cb"), ("strang", "hello", 90, .2, "K..c"), ("shadow", None, 104, .5, "T.TT")):
    tt0, k = at(t0) + (.35 if t0 == "fist" else 0), 0
    while tt0 < at(t1) - .08:
        c = pat[k % len(pat)]; h = rng.uniform(.85, 1.05)
        if c == "K": kick(tt0, g * h)
        elif c == "T": taiko(tt0, g * h)
        elif c == "c": clop(tt0, g * .6 * h)
        elif c == "b": brush(tt0, g * .4 * h)
        k += 1; tt0 += 30 / bpm
RISE = [(at(k) - ln, at(k)) for k, ln in (("eyes", .4), ("gold", .5), ("opened", .6), ("street", .4), ("moon", .8), ("dream", .5), ("crack", .5), ("wore", .5), ("no", .3), ("fist", .3), ("clash", .7), ("beam", .5), ("run", .5), ("scream", .3), ("last", .4), ("homes", .6), ("never3", .4), ("shadow", .4))]
for t0, t1 in RISE:
    n = int(max(.2, t1 - t0) * SR); tt = np.linspace(0, 1, n)
    place(music, (lp(rng.standard_normal(n), 3500) * tt ** 3 * .08 + np.sin(2 * np.pi * np.cumsum(180 + 620 * tt ** 2) / SR) * tt ** 2 * .04).astype(np.float32), t0)
_tt = np.arange(N) / SR
q = at
# (time, level): the holes for the jokes, the dark, the frozen hits and the quiet question
_q = [(0, 1), (q("soup") + .75, 1), (q("soup") + .85, .1), (q("white") - .1, .2), (q("white"), 1), (q("uncle") + .85, 1), (q("uncle") + .92, .1), (q("blue") - .1, .3), (q("blue"), 1), (q("nobody"), .8), (q("sleep"), 1), (q("hair") + .5, 1), (q("hair") + .6, .15), (q("closed") - .1, .2), (q("closed"), 1), (q("snore") + .15, 1), (q("snore") + .25, .25), (q("twice"), .8), (q("zgold") - .1, 1), (q("zgold") - .03, .1), (q("kai") - .1, .15), (q("kai"), 1),
      (q("bent") - .05, 1), (q("bent"), .05), (q("never") - .1, .1), (q("never"), 1), (q("itoo"), .8), (q("dream") - .35, .3), (q("dream") - .1, 0), (q("dream"), 1), (q("dgold") - .08, 1), (q("dgold"), .25), (q("whole"), .8), (q("lie"), .9), (q("wakeup") - .1, 1), (q("wakeup"), .35), (q("kaisaid"), 1), (q("tile") - .1, 1), (q("tile"), .15), (q("so"), .9),
      (q("void") - .06, 1), (q("void") + .05, .03), (q("there"), .10), (q("fist") - .03, .5), (q("fist"), 1), (q("clash") - .03, 1), (q("clash") + .03, 0), (q("ring") - .03, 0), (q("ring"), 1), (q("party") + .5, 1), (q("party") + .6, 0), (q("stay") - .1, 0), (q("stay"), .9), (q("but") - .05, 1), (q("but"), .45), (q("run") - .05, .7), (q("run"), 1), (q("stopf") + .27, 1), (q("stopf") + .33, 0), (q("burst") - .02, 0), (q("burst"), 1),
      (q("hesaid"), .9), (q("quiet") - .5, .8), (q("quiet") - .1, 0), (q("tear"), .35), (q("not"), .8), (q("nothing"), .7), (q("homes"), 1), (q("wall2") + .85, 1), (q("wall2") + .92, .1), (q("eats") - .1, .2), (q("eats"), 1), (q("both"), .8), (q("hello"), .9), (q("never3") - .15, .9), (q("never3") - .08, .1), (q("never3") + .1, .8), (q("shadow"), 1), (DUR, 1)]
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
# 1. the hook
stomp(.02, .9); roar(sfx, .05, 1.1, .32, 120, 60); wind(0, 1.1, .16); wood_crash(sfx, .35, .16); whoosh(sfx, .9, .4)
shimmer(e("wake") + .4, .7, .3, 20); boing(e("wake") + .42, .07, 200)
for k in range(5): eyesnap(e("eyes") + k * (e("green") - e("eyes")) / 5 - .08, .30, 700 + 160 * k)
# 2. the ranks
eyesnap(e("green")); crickets(e("sis") + .1, 2); beamsnd(e("sis") + .15, .8, .07); stone(e("read") + .15, .3, .06); shh(e("read") + .5, .3, .16, 1500, 6000); shh(e("read") + .95, .3, .16, 1500, 6000)
splash(sfx, e("soup") + .62, .55, .9); bowl(e("soup") + .62, .25); bubbles(sfx, e("soup") + .85, .7, 10, .08)
eyesnap(e("white"), .5, 1100); magic(e("thru") + .02, .07, 400, 1300, .5)
for k in range(5): shh(e("thru") + .35 + k * .17, .13, .16, 1200, 5000)
bubbles(sfx, e("thru") + .3, .8, 12, .05); snowstep(e("uncle"), e("uncle") + .8, .22, .4); thump(e("uncle") + .85, 1.3); tonk(e("uncle") + .85, .6); boing(e("uncle") + .9, .10, 130)
eyesnap(e("blue"), .5, 1300)
for k in range(3): clink(e("noth") + .22 + k * .22, .20, 1500 + 250 * k); boing(e("noth") + .24 + k * .22, .06, 300)
tok(e("teach") + .2, .3, 900); dashes(e("hugs"), e("hugs") + .45, .4); boing(e("hugs") + .5, .16, 220); place(sfx, sweep(1100, 350, .55, .10), e("hugs") + .66)
eyesnap(e("purple"), .5, 600); creak(sfx, e("lift") + .1, .2); rumble(sfx, e("lift"), .8, .35, 40); stone(e("lift") + .1, .6, .3); beamsnd(e("just"), .8, .08)
whoosh(sfx, e("park") + .3, .3); creak(sfx, e("park") + .4, .18); thump(e("park") + 1.18, 1.5); clatter(sfx, e("park") + 1.25, 8, .08, .2); ding(e("park") + 1.5, .12)
eyesnap(e("red"), .8, 420); growl(e("red") + .1, .8, .10, 55)
for k in range(4): zap(sfx, e("copy") + .12 + k * .30, .07); ting(sfx, e("copy") + .25 + k * .30, .08)
rattle(e("nobody") + .2, .3, .05, 10); templebell(e("nobody") + .6, .10)
# gold
snore(e("sleep") + .05, .28); eyesnap(e("gold"), .8, 1000); lie(e("gold") + .15, 1.2, .5); lie(W(8, "glows") - .1, 1.0, .5)
# 3. living with it
mumble(e("mom") + .1, .5, .03, 700); lie(W(9, "loved"), .9, .32); lie(e("lit") + .02, 1.6, .75); place(sfx, sweep(300, 900, .5, .05), e("lit"))
lie(e("hair") + .1, .7, .3); creak(sfx, e("hair") + 1.02, .16); place(sfx, sweep(700, 420, .2, .08), e("hair") + 1.05); boing(e("hair") + 1.1, .09, 240)
breath(e("closed") + .3, .5, .08); snore(e("snore") - .05, .5); lie(e("snore") + .22, 1.0, .6); snore(e("twice") + .1, .4); snore(e("twice") + 1.05, .4)
for k in range(3): lie(e("twice") + .15 + k * .55, .4, .28)
tok(e("z") + .3, .25, 900); magic(e("spec") + .1, .06, 500, 1500, .7); lie(e("zgold") - .06, 1.0, .6); crickets(e("zgold") + .45, 1)
# 4. Kai
snowstep(e("kai"), e("walk"), .32, .25); crowd(sfx, e("kai"), 1.6, .10); birds(e("walk"), 1.4, .025); steps(sfx, e("walk"), e("fine"), .36, .3); lie(W(13, "im"), .8, .32); waves(e("bridge"), 1.4, .08); creak(sfx, e("bridge") + .2, .09); lie(W(14, "glowed") - .1, .9, .32); wind(e("roof"), 1.7, .13); templebell(e("roof") + .1, .12)
birds(e("morn"), .9, .03); eyesnap(e("opened"), 1.0, 380); bighit(e("opened") + .12, 1.1); growl(e("opened") + .3, 1.6, .16, 48); spin(e("opened") + .2, 1.2, .16, 5, 9)
# 5. the copy
cheer(sfx, e("cheer") + .05, 1.4, .3); shimmer(e("cheer") + .2, 1.0, .3, 26)
copysnd(e("c1")); copysnd(e("c2")); copysnd(e("c3")); copysnd(e("c3") + .28); eyesnap(e("copied") - .1, .7, 500)
wind(e("stop"), 2.4, .10); steps(sfx, e("stop"), e("why"), .4, .25); lie(e("happier") + .35, 1.3, .5); growl(e("kgold"), .8, .16, 55)
creak(sfx, e("bath") + .1, .2); rumble(sfx, e("bath"), .9, .5, 40); whoosh(sfx, e("bath") + .75, .5); wood_crash(sfx, e("bath") + .5, .35); bighit(e("catch") + .17, 1.2); beamsnd(e("catch") + .2, .9, .16)
rumble(sfx, e("back"), .9, .7, 36); stone(e("back") + .2, .5, .5); suckin(e("back") + .1, .5, .3)
for k in range(5): whoosh(sfx, e("street") + .15 + k * .2, .5)
wood_crash(sfx, e("street"), .5); clatter(sfx, e("street"), 26, .5, .22); splash(sfx, e("street") + .3, .3); bubbles(sfx, e("street") + .1, .9, 14, .07); shh(e("street") + .35, .14, .18, 1200, 5000); shh(e("street") + .6, .14, .18, 1200, 5000)
# 6. the chase
dashes(e("ran"), e("wall"), .5); waves(e("ran"), 1.3, .12); creak(sfx, e("ran") + .2, .12); creak(sfx, e("ran") + .7, .12); scream(e("ran"), .7, .10); heart(e("wall") + .2, .5); magic(e("wall") + .15, .08, 300, 900, .5); heart(e("wall") + .9, .5); heart(e("wall") + 1.5, .5)
dashes(e("pan"), e("pan") + .45, .5); whoosh(sfx, e("pan") + .52, .5); clang(sfx, e("pan") + .56, .9); templebell(e("pan") + .56, .4); thump(e("pan") + .56, 1.2); creak(sfx, e("bent") + .05, .16); boing(e("bent") + .15, .14, 160); lie(e("pgold") - .02, 1.0, .55)
# 7. the red moon
spin(e("melt"), 1.2, .2, 4, 9); suckin(e("melt") + .1, e("moon") - e("melt") - .1, .45)
rumble(sfx, e("moon"), 2.3, .6, 34); place(sfx, boom(1.5, 70, 22, 3.2), e("moon") + .90); slither(e("moon") + .7, .5, .2); bigbell(e("moon") + .92, .5, .6, 4.0); growl(e("look"), 1.1, .12, 48)
for k in range(6): zap(sfx, e("did") + .22 + k * .16, .06); tok(e("did") + .26 + k * .16, .4, 420 - 20 * k)
heart(e("itoo") + .02, .5); heart(e("itoo") + .5, .5); suckin(e("itoo") + .35, e("dream") - e("itoo") - .4, .4)
# the dream
shimmer(e("dream"), 1.6, .5, 40); thump(e("dream") + .45, .7); cheer(sfx, e("dream") + .5, 1.3, .2); cheer(sfx, e("statue") + .1, .9, .22); ting(sfx, e("hand") + .45, .28); cheer(sfx, e("everyb"), 1.2, .32); clap_(e("everyb") + .3, .2); clap_(e("everyb") + .5, .2); lie(e("dgold"), .6, .6)
for k in range(8): lie(e("whole") + .05 + k * .12, .5, .22 + .03 * k)
rumble(sfx, e("whole") + .3, 1.4, .3, 50); breath(e("lie") + .1, .6, .08); cracks(sfx, e("crack"), e("crack") + .9, 70, .9); shatter(sfx, e("crack") + .75, 1.1); shatter(sfx, e("crack") + 1.2, .6)
# 8. two roofs
wind(e("wakeup"), 5.4, .16); heart(e("wakeup") + .5, .3); place(sfx, sweep(1400, 500, .7, .03), e("wakeup") + .5); mumble(e("kaisaid"), .3, .03, 260); blade(e("ido") + .4, .1, .6); tok(e("tile") + .34, .8, 1500); shatter(sfx, e("tile") + .35, .35); clatter(sfx, e("tile") + .4, 10, .12, .25)
eyesnap(e("rise") - .55, .9, 360); rumble(sfx, e("rise") - .2, 1.2, .8, 34); drip(e("rise") + .1, .2); drip(e("rise") + .35, .2); creak(sfx, e("rise") + .1, .2); stone(e("rise"), .8, .5)
_a = e("wore")
for k in range(16): thump(_a + .25 + k * .10, .7 + .05 * k); clatter(sfx, _a + .25 + k * .10, 3, .05, .22)
wood_crash(sfx, _a + .8, .5); bighit(_a + 1.72, 1.6); roar(sfx, _a + 1.75, 1.2, .8, 110, 48); roar(sfx, e("onemore") + .05, 1.0, .45, 90, 45); magic(e("onemore") + .4, .09, 900, 200, .7); breath(e("closedm") - .8, .7, .10); place(sfx, noise_burst(.06, 700, 12, .3), e("closedm") + .60); ting(sfx, e("closedm") + .64, .14)
# 9. in the dark: only his breathing and his heart
breath(e("void") + .1, .5, .20); breath(e("void") + .85, .6, .16); heart(e("void") + .35, .5); heart(e("void") + 1.15, .5); yelp(e("yell") + .02, .35, .05, 480); heart(e("heno") + .02, .4)
lie(e("no") + .0, 1.3, .9); place(sfx, boom(.8, 80, 40, 1.6), e("no") + .02); ting(sfx, e("there") + .1, .2); suckin(e("there") + .15, e("fist") - e("there") - .2, .35)
# 10. the fight
_f = e("fist"); D_ = [0]
for d in (.72, .95, .78, .86, .82): D_.append(D_[-1] + d)
whoosh(sfx, _f + .2, .8); bighit(_f + .33, 2.0); wood_crash(sfx, _f + .34, .7); stone(_f + .4, .8, .6); whoosh(sfx, _f + .42, .5)
_r = _f + D_[1]
for k in range(9): tok(_r + k * .105, .55, 620 + 30 * (k % 3)); snowstep(_r + k * .105, _r + k * .105 + .05, .1, .3)
rumble(sfx, _r, 1.0, .5, 40); whoosh(sfx, _r + .3, .45); whoosh(sfx, _r + .75, .5)
_r = _f + D_[2]; shh(_r + .1, .65, .5, 900, 5000); whoosh(sfx, _r + .35, .8); creak(sfx, _r + .2, .22); chain(_r + .1, .5, .08)
_r = _f + D_[3]; whoosh(sfx, _r + .15, .5); bighit(_r + .33, 1.2); wood_crash(sfx, _r + .34, .5); whoosh(sfx, _r + .5, .6)
_r = _f + D_[4]; stone(_r, .8, .7); clatter(sfx, _r, 24, .35, .3); whoosh(sfx, _r + .3, .5); whoosh(sfx, _r + .7, .5)
for k in range(9): tok(_r + k * .095, .45, 520)
whoosh(sfx, e("tub") + .5, .7); splash(sfx, e("tub") + .5, .3); bubbles(sfx, e("tub"), 1.9, 20, .06); wood_crash(sfx, e("tub") + 1.1, .35); ding(e("waved") + .15, .14); splash(sfx, e("waved") + .2, .14, .5)
_c = e("dive"); fire(sfx, _c, .8, .5); place(sfx, sweep(1500, 250, .8, .16), _c); roar(sfx, _c, .8, .4, 160, 90); whoosh(sfx, _c + .6, .8)
bighit(e("clash"), 1.6); ting(sfx, e("clash") + .02, .4); n = int(.6 * SR); place(sfx, np.sin(2 * np.pi * 2350 * np.arange(n) / SR) * np.linspace(.2, 1, n) * .05, e("clash") + .05)      # frozen: one thin high tone
bighit(e("ring"), 2.4); place(sfx, boom(1.8, 60, 20, 3.4), e("ring") + .03); wind(e("ring"), 1.2, .4); shatter(sfx, e("ring"), .7); rumble(sfx, e("ring"), 1.1, .7, 34)
_h = W(36, "hit"); whoosh(sfx, _h - .05, .9); bighit(_h, 1.9); place(sfx, sweep(900, 240, .6, .12), _h + .12); whoosh(sfx, _h + .4, .6)
for k, y in enumerate((55, 41, 27)):
    x = e("went") - .05 + (-20 + (400 + 84 * (66 - y)) ** .5) / 42; bighit(x, 1.0); wood_crash(sfx, x, .6)
bighit(e("party") + .38, 1.3); wood_crash(sfx, e("party") + .38, .5); splash(sfx, e("party") + .45, .3, .5); boing(e("party") + .55, .12, 170); clink(e("rubble") + .5, .12, 1700); clatter(sfx, e("rubble") + .2, 6, .3, .12); place(sfx, sweep(500, 320, .5, .05), e("rubble") + .35)
growl(e("stay"), 1.0, .22, 60)
for x in (W(37, "need"), W(37, "need", 1), W(37, "anybody")): lie(x, .8, .8); place(sfx, boom(.7, 85, 40, 1.2), x)
stone(e("any") + .3, .6, .25); clatter(sfx, e("any") + .4, 8, .3, .18); breath(e("never2") + .1, .7, .1); lie(W(38, "glow") - .2, 1.6, .9); beamsnd(W(38, "glow") - .2, 1.5, .07)
_b = e("beam"); suckin(_b - .5, .55, .4); beamsnd(_b + .05, 2.8, .30); fire(sfx, _b + .1, 2.9, .7); rumble(sfx, _b, 3.0, 1.0, 32); bighit(e("beam2") + .37, 2.3); wood_crash(sfx, e("beam2") + .4, .7); stone(e("beam2") + .5, 1.0, .8)
beamsnd(e("but"), 1.1, .18); fire(sfx, e("but"), 1.1, .4); lie(W(40, "gold"), 1.0, .9); beamsnd(e("run") - .05, 1.1, .24); fire(sfx, e("run"), 1.1, .5); dashes(e("run"), e("jump"), .7); shimmer(e("run"), 1.6, .8, 60)
whoosh(sfx, e("jump") + .1, 1.0); place(sfx, boom(1.0, 90, 40, 1.4), e("jump")); shimmer(e("jump") + .1, 1.6, .7, 50); wind(e("jump"), 1.7, .3); place(sfx, sweep(260, 900, 1.5, .06), e("jump") + .1)
roar(sfx, e("scream"), .9, .3, 200, 110); magic(e("touch") + .0, .12, 300, 1100, .5); place(sfx, boom(1.0, 120, 60, 1.6), e("touch") + .05); frost(e("touch") + .1, .2); eyesnap(e("last") - .1, .6, 1200); lie(e("last") + .02, .8, .8); fire(sfx, e("last"), .7, .4)
_l = e("stopf"); whoosh(sfx, _l + .2, 1.0); bighit(_l + .28, 1.5); templebell(_l + .3, .35)
heart(_l + .95, .4); clink(_l + .60, .10, 3200); cracks(sfx, _l + .62, _l + 1.35, 16, .5); cracks(sfx, _l + 1.35, _l + 1.98, 70, 1.2); heart(_l + 1.55, .5)
shatter(sfx, e("burst"), 1.8); bighit(e("burst"), 2.0); shimmer(e("burst") + .1, 2.0, 1.0, 90); wind(e("burst"), 1.4, .3)
# 11. are you okay?
shimmer(e("didnt"), 2.2, .35, 40); wind(e("didnt"), 10.0, .07); shh(e("ask") + .05, .35, .20, 500, 2500); thump(e("ask") + .25, .45); creak(sfx, e("ask") + .6, .10); stone(e("ask") + .4, 1.0, .12); lie(W(44, "im"), .8, .22)
for x in (e("flash"), e("flash") + .62, e("flash") + 1.24): lie(x, .5, .26)
steps(sfx, e("only"), e("again") - .1, .4, .2); heart(e("again") + .4, .25); heart(e("quiet") + .25, .30); place(sfx, boom(.8, 60, 28, 2.6), e("quiet") + .85); templebell(e("quiet") + .85, .14)
drip(e("tear") + .35, .16); breath(e("tear") - .1, .5, .07); sob(e("not") + .35, .07); sob(e("not") + 1.0, .05); wind(e("homes"), 1.9, .16); shimmer(e("homes"), 1.9, .5, 50); creak(sfx, e("homes") + .5, .08)
for k in range(5): thump(e("homes") + 1.0 + k * .18, .22)
# 12. we ask twice
for k in range(5): place(sfx, sweep(1500 - 120 * k, 500, .5, .06), e("eyesback") + .02 + k * .03)
ting(sfx, e("eyesback") + .5, .25); shimmer(e("eyesback") + .45, .9, .5, 30); crowd(sfx, e("eyesback") + .5, .8, .12); shh(e("hugb") + .12, .3, .2, 500, 2500); giggle(e("hugb") + .2, .5, 620, .07, 7)
snowstep(e("wall2"), e("wall2") + .8, .22, .4); thump(e("wall2") + .85, 1.4); tonk(e("wall2") + .85, .7); boing(e("wall2") + .9, .11, 120)
for k in range(4): bowl(e("eats") + .15 + k * .33, .09)
bubbles(sfx, e("eats"), 2.4, 14, .03); munch(e("eats") + .3, 3, .1); lie(W(50, "is") + .1, 1.0, .5); giggle(e("see") + .35, .9, 330, .07, 8); giggle(e("see") + .45, .8, 420, .06, 9)
birds(e("when"), 1.6, .025); lie(W(51, "im"), .7, .4); whoosh(sfx, e("ask2") + .15, .3); whoosh(sfx, e("ask2") + .30, .3); boing(e("ask2") + .3, .06, 260)
birds(e("strang"), 1.6, .02); steps(sfx, e("strang"), e("hat"), .48, .35); wind(e("strang"), 6.0, .10); creak(sfx, e("strang") + .4, .10); ting(sfx, e("hat") + .6, .16); shh(e("hello") + .2, .3, .12, 700, 3000); giggle(e("hello") + 1.2, .5, 200, .05, 6)
lie(e("never3") + .05, 1.6, .7); lie(e("shadow"), 1.6, .9); place(sfx, boom(1.4, 64, 24, 2.4), e("shadow") + .05); growl(e("shadow") + .1, 1.6, .2, 45)
for k in range(7): slither(e("shadow") + .1 + k * .14, .3, .16); creak(sfx, e("shadow") + .15 + k * .15, .07)
heart(DUR - .5, .4)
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

