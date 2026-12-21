"""Timeline + soundtrack for "The Perfect Test" (film-specific: copy and edit this for each new film).

Places the narration lines with pauses and story beats, writes web/domes2/timeline.js (line times, beats,
word captions) and renders the score + sound effects + voice mix to films/<film>/audio.wav.
Run: python3 films/the-domes-part1/sound.py [master_gain_dB]   (aim for about -14 LUFS; it prints the loudness)
"""
import json
import os
import subprocess
import sys

import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt, fftconvolve

FD = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(FD, "..", "..")
VD = FD
SR = 48000
rng = np.random.default_rng(9)
META = {m["i"]: m for m in json.load(open(f"{FD}/lines.json"))}


# (kind, value, pause_after). L = narration line, B = beat marker at the current time, P = extra pause.
SEQ = [("P", 0.25, 0), ("L", 1, 0.04), ("L", 2, 0.14), ("L", 3, 0.04), ("L", 4, 0.04), ("L", 5, 0.16), ("L", 6, 0.04), ("L", 7, 0.04), ("L", 8, 0.04), ("L", 9, 0.04), ("L", 10, 0.04), ("L", 11, 0.14), ("L", 12, 0.04), ("L", 13, 0.04), ("L", 14, 0.04), ("L", 15, 0.04), ("L", 16, 0.04), ("L", 17, 0.11), ("L", 18, 0.04), ("L", 19, 0.2), ("L", 20, 0.04), ("L", 21, 0.04), ("L", 22, 0.04), ("L", 23, 0.04), ("L", 24, 0.04), ("L", 25, 0.04), ("L", 26, 0.04), ("L", 27, 0.18), ("L", 28, 0.04), ("L", 29, 0.11), ("L", 30, 0.04), ("L", 31, 0.04), ("L", 32, 0.04), ("L", 33, 0.04), ("L", 34, 0.04), ("L", 35, 0.04), ("L", 36, 0.14), ("L", 37, 0.04), ("L", 38, 0.16), ("L", 39, 0.04), ("L", 40, 0.04), ("L", 41, 0.04), ("L", 42, 0.04), ("L", 43, 0.04), ("L", 44, 0.04), ("L", 45, 0.14), ("L", 46, 0.04), ("L", 47, 0.04), ("L", 48, 0.09), ("L", 49, 0.04), ("L", 50, 0.16), ("L", 51, 0.04), ("L", 52, 0.14), ("L", 53, 0.04), ("L", 54, 0.04), ("L", 55, 0.14), ("L", 56, 0.04), ("P", 1.1, 0), ("B", "card", 0), ("P", 0.2, 0)]

R_, Y_, C_, G_, P_, O_, K_ = "#ff4a3d", "#ffd23f", "#7fe9ff", "#4dff7a", "#ff8ad8", "#ff9a3c", "#b9a6ff"
COLORS = {1: {"school": Y_, "wrong": R_, "never": R_, "leave": R_, "ever": R_},
  2: {"three": R_, "seconds": R_, "clock": Y_, "pencil": O_, "shaking": R_, "one": Y_},
  3: {"gates": K_, "greystone": C_, "academy": C_, "first": Y_},
  4: {"slammed": R_, "shut": R_, "carved": C_, "stone": C_, "rule": Y_},
  5: {"score": Y_, "one": G_, "hundred": G_, "home": G_},
  6: {"students": C_, "kids": Y_, "teenagers": O_, "grown": R_, "grey": K_, "beards": K_, "tiny": P_},
  7: {"clock": Y_, "stuck": R_, "three": R_, "fiftynine": R_, "minute": R_, "final": Y_, "bell": Y_},
  8: {"maya": P_, "twelve": R_, "years": R_},
  9: {"whispered": C_, "nobody": R_, "passed": R_, "seventy": R_, "years": R_, "principal": K_, "grimsby": K_},
  10: {"tall": K_, "thin": K_, "red": R_, "pen": R_, "tiny": Y_, "badge": Y_, "barely": C_},
  11: {"test": R_, "friday": R_, "one": G_, "hundred": G_, "stay": R_},
  12: {"friday": R_, "fifty": O_, "questions": O_, "thirty": R_, "minutes": R_},
  13: {"clock": Y_, "ticked": R_, "loud": R_, "teeth": R_},
  14: {"ten": G_, "easy": G_, "thirty": O_, "harder": O_, "forty": R_, "pencil": O_, "snapped": R_, "half": R_},
  15: {"sharpened": O_, "fingernails": O_, "one": R_, "second": R_},
  16: {"test": Y_, "desk": Y_, "red": R_, "ink": R_},
  17: {"ninetyeight": R_},
  18: {"close": R_},
  19: {"stamped": R_, "again": R_},
  20: {"night": C_, "maya": P_, "sneaked": C_, "library": Y_, "study": Y_},
  21: {"huge": Y_, "ten": O_, "floors": O_, "books": Y_, "dusty": K_, "ladders": O_, "flickering": Y_, "lamp": Y_},
  22: {"flashlight": Y_, "math": C_, "history": O_, "science": G_, "spelling": P_},
  23: {"keys": Y_, "jingling": Y_, "hall": R_, "monitor": R_},
  24: {"dove": R_, "table": O_, "shoes": R_, "face": R_},
  25: {"sniffed": R_, "air": C_, "walked": G_, "away": G_},
  26: {"every": Y_, "night": C_, "asleep": C_, "books": Y_, "words": Y_, "face": O_},
  27: {"maya": P_, "grimsby": K_, "red": R_, "pen": R_, "nobody": C_, "answer": Y_, "key": Y_},
  28: {"friday": R_, "grimsby": K_, "surprise": R_},
  29: {"one": R_, "hundred": R_, "questions": R_, "every": O_, "subject": O_, "twenty": R_, "minutes": R_},
  30: {"gasped": R_, "pencil": O_},
  31: {"twenty": O_, "fire": R_, "alarm": R_, "everyone": O_, "ran": O_},
  32: {"never": R_, "leave": R_, "stayed": G_, "trick": Y_, "zero": R_},
  33: {"sixty": O_, "lights": K_, "out": K_, "window": C_, "light": C_, "squinting": C_},
  34: {"ninetynine": O_, "done": G_, "three": R_, "seconds": R_},
  35: {"one": Y_, "hundred": Y_, "how": C_, "many": C_, "right": G_},
  36: {"all": G_, "them": G_, "zero": R_},
  37: {"grimsby": K_, "paper": Y_, "red": R_, "pen": R_, "fast": R_},
  38: {"wrong": R_, "ninetynine": R_, "stay": R_},
  39: {"heart": R_, "dropped": R_, "remembered": Y_, "maya": P_},
  40: {"open": Y_, "answer": Y_, "key": Y_, "right": R_, "now": R_, "everyone": O_},
  41: {"silent": C_, "grimsbys": K_, "shaking": R_},
  42: {"maya": P_, "grabbed": O_, "answer": Y_, "key": Y_, "tore": R_, "open": R_},
  43: {"every": G_, "single": G_, "answer": G_, "matched": G_, "mine": G_, "one": G_},
  44: {"badge": Y_, "student": R_, "number": R_, "one": R_},
  45: {"wasnt": R_, "principal": K_, "first": R_, "kid": R_, "never": R_, "passed": R_, "nobody": R_},
  46: {"clock": Y_, "clicked": Y_, "three": O_, "fiftynine": O_, "four": G_, "oclock": G_},
  47: {"first": Y_, "seventy": Y_, "years": Y_, "final": G_, "bell": G_, "rang": G_},
  48: {"no": R_, "stop": R_, "sit": R_, "down": R_},
  49: {"gates": Y_, "burst": O_, "open": O_, "sunlight": Y_, "flooded": Y_},
  50: {"ran": G_, "outside": G_, "sun": Y_, "face": Y_, "free": G_},
  51: {"didnt": R_, "home": Y_, "turned": O_, "back": O_},
  52: {"maya": P_, "still": R_},
  53: {"month": C_, "taught": G_, "every": Y_, "trick": Y_, "answer": Y_, "library": Y_},
  54: {"one": G_, "hundred": G_, "old": K_, "grey": K_, "beards": K_, "teenagers": O_, "maya": P_, "last": P_},
  55: {"together": G_, "gates": Y_},
  56: {"alone": C_, "empty": C_, "grimsby": K_, "tiny": P_, "desk": P_, "pencil": O_, "studying": Y_}}

RAWW = json.load(open(f"{FD}/adam-words.json"))
WMAP = json.load(open(f"{FD}/voice/wordmap.json"))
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
        w = [0.35 + sum(c.isalpha() for c in x) * 0.11 for x in words]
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
for i in sorted(lines):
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


# ---------------- score: (start, end, notes, amp, cutoff) ----------------
music = np.zeros(N, np.float32)

# ---------------- story events, shared with story.js / engine.js through BEATS ----------------
EV = {"hook": L0(1), "ever": W(1, "ever"), "clock3": L0(2), "shake": W(2, "pencil"), "onego": W(2, "and"), "week": L0(3), "gates": W(3, "gates"),
      "greystone": W(3, "greystone"), "slam": W(4, "slammed"), "doors": W(4, "above"), "carved": W(4, "carved"), "rule": L0(5), "home": W(5, "then"),
      "inside": L0(6), "kids": W(6, "kids"), "teens": W(6, "teenagers"), "men": W(6, "and"), "squeezed": W(6, "squeezed"), "clock": L0(7),
      "minute": W(7, "one"), "maya": L0(8), "twelve": W(8, "she"), "whisp": L0(9), "nobody": W(9, "nobody"), "grimsby": W(9, "and"), "walk": L0(10),
      "tall": W(10, "tall"), "pen": W(10, "a"), "badge": W(10, "and"), "barely": W(10, "that"), "v1": L0(11), "friday": L0(12), "fifty": W(12, "fifty"),
      "thirty": W(12, "thirty"), "tick": L0(13), "teeth": W(13, "i"), "q10": L0(14), "q30": W(14, "question", 1), "q40": W(14, "question", 2),
      "snap": W(14, "snapped"), "sharpen": L0(15), "finished": W(15, "i", 1), "morning": L0(16), "redink": W(16, "covered"), "n98": L0(17),
      "close": L0(18), "stamp": L0(19), "again": W(19, "again"), "night": L0(20), "library": W(20, "library"), "huge": L0(21), "floors": W(21, "ten"),
      "ladders": W(21, "dusty"), "lamp": W(21, "and"), "flash": L0(22), "math": W(22, "math"), "history": W(22, "history"), "science": W(22, "science"),
      "spelling": W(22, "spelling"), "carry": W(22, "every"), "keys": L0(23), "monitor": W(23, "the"), "dove": L0(24), "shoes": W(24, "his"),
      "sniff": L0(25), "away": W(25, "and"), "week2": L0(26), "asleep": W(26, "i"), "woke": W(26, "i", 1), "told": L0(27), "grades": W(27, "grimsby"),
      "keyO": W(27, "but"), "fri2": L0(28), "surprise": W(28, "but"), "v2": L0(29), "gasp": L0(30), "pick": W(30, "i"), "q20": L0(31),
      "alarm": W(31, "the"), "ran": W(31, "everyone"), "rule2": L0(32), "stayed": W(32, "so"), "trick": W(32, "it"), "stop": W(32, "the", 1),
      "zero": W(32, "everyone"), "q60": L0(33), "dark": W(33, "the"), "wrote": W(33, "i"), "q99": L0(34), "done": W(34, "done"), "three": W(34, "three"),
      "q100": L0(35), "how": W(35, "how"), "all": L0(36), "zero2": W(36, "and"), "picked": L0(37), "redpen": W(37, "his"), "v3": L0(38),
      "heart": L0(39), "remember": W(39, "but"), "open": L0(40), "now": W(40, "right"), "front": W(40, "in"), "silent": L0(41), "shaking": W(41, "grimsbys"),
      "grab": L0(42), "tore": W(42, "tore"), "match": L0(43), "everyone": W(43, "every", 1), "badge2": L0(44), "student": W(44, "student"),
      "wasnt": L0(45), "first": W(45, "he"), "never": W(45, "and"), "click": L0(46), "four": W(46, "four"), "bell": L0(47), "rang": W(47, "final"),
      "v4": L0(48), "burst": L0(49), "sun": W(49, "sunlight"), "ranout": L0(50), "felt": W(50, "and"), "free": W(50, "i", 2), "back": L0(51),
      "turned": W(51, "i", 1), "mayaS": L0(52), "month": L0(53), "trick2": W(53, "every"), "lib2": W(53, "every", 2), "onebyone": L0(54),
      "old": W(54, "the"), "teens2": W(54, "the", 1), "mayaL": W(54, "and", 1), "together": L0(55), "behind": L0(56), "sat": W(56, "grimsby"),
      "pencil2": W(56, "picked"), "study": W(56, "and", 1), "end": L1(56) + 0.9}
beats.update({k: round(v, 3) for k, v in EV.items()})
with open(f"{FD}/timeline.js", "w") as f:
    f.write("// Generated by sound.py: narration line times, story beats and word captions.\n")
    f.write(f"export const DURATION = {DUR};\nexport const LINES = {json.dumps(lines)};\nexport const BEATS = {json.dumps(beats)};\n")
    f.write(f"export const CAPTIONS = {json.dumps(caps)};\n")
print("events", {k: round(v, 2) for k, v in EV.items()})
E_ = beats

# ---------------- score ----------------
music = np.zeros(N, np.float32)
MYST, MYST2 = [38, 50, 53, 57, 62], [36, 48, 51, 55, 58]
OMEN, OMEN2 = [33, 45, 48, 51, 54], [34, 46, 49, 53, 58]
TENSE, RUN = [38, 45, 50, 53], [40, 47, 52, 55, 59]
DEEP, VILL, SAD = [31, 43, 46, 50, 55], [37, 44, 49, 52, 55], [38, 50, 53, 57, 60]
WONDER = [41, 53, 57, 60, 64, 69]
HERO, HERO2, HOME = [36, 48, 55, 60, 64, 67], [41, 53, 57, 60, 65, 69], [43, 55, 59, 62, 67, 71]
cues = [(0, E_["week"], TENSE, .1, 1000), (E_["week"], E_["inside"], MYST2, .08, 1200), (E_["inside"], E_["walk"], OMEN, .08, 1100),
        (E_["walk"], E_["friday"], VILL, .1, 900), (E_["friday"], E_["morning"], TENSE, .1, 1300), (E_["morning"], E_["night"], SAD, .09, 1000),
        (E_["night"], E_["keys"], MYST, .08, 1500), (E_["keys"], E_["week2"], OMEN2, .1, 800), (E_["week2"], E_["fri2"], WONDER, .08, 1900),
        (E_["fri2"], E_["alarm"], VILL, .1, 1000), (E_["alarm"], E_["q60"], RUN, .11, 1700), (E_["q60"], E_["picked"], DEEP, .1, 900),
        (E_["picked"], E_["open"], VILL, .11, 900), (E_["open"], E_["badge2"], TENSE, .1, 1500), (E_["badge2"], E_["click"], OMEN, .1, 900),
        (E_["click"], E_["burst"], HERO, .1, 2400), (E_["burst"], E_["back"], HERO2, .1, 2800), (E_["back"], E_["onebyone"], SAD, .08, 1500),
        (E_["onebyone"], E_["behind"], HOME, .1, 2600), (E_["behind"], DUR, MYST2, .08, 1500)]
for t0, t1, ns, amp, cut in cues:
    place(music, pad(ns, max(0.5, t1 - t0), amp, cut), t0)
def plink(f, g):
    n = int(1.6 * SR); tt = np.arange(n) / SR; e = np.exp(-tt * 3.2) * np.minimum(1, np.arange(n) / (0.004 * SR))
    return ((np.sin(2 * np.pi * f * tt) + 0.35 * np.sin(2 * np.pi * f * 2.01 * tt) * np.exp(-tt * 3)) * e * g).astype(np.float32)
for a0, a1, arp, step, g in ((E_["night"], E_["keys"], [62, 69, 74, 77, 74, 69], 0.36, .035), (E_["week2"], E_["fri2"], [72, 76, 79, 84, 79, 76], 0.24, .04),
                             (E_["click"], E_["back"], [72, 76, 79, 84, 88, 84, 79, 76], 0.2, .05), (E_["onebyone"], E_["behind"], [77, 81, 84, 89, 84, 81], 0.26, .045)):
    tt0, k = a0, 0
    while tt0 < a1:
        place(music, plink(note(arp[k % len(arp)]), g), tt0); k += 1; tt0 += step
for t0, t1, bpm, g in ((0, E_["week"] - .3, 120, .1), (E_["q10"], E_["finished"], 132, .1), (E_["keys"], E_["sniff"], 96, .11),
                       (E_["alarm"], E_["rule2"], 150, .12), (E_["q99"], E_["zero2"], 160, .13), (E_["open"], E_["badge2"], 120, .1)):
    tt0 = t0
    while tt0 < t1:
        place(music, boom(g, 60, 40, 0.6), tt0); tt0 += 60 / bpm
for t0, t1 in ((E_["clock3"], E_["week"]), (E_["q30"], E_["snap"]), (E_["three"], E_["zero2"]), (E_["match"], E_["badge2"]), (E_["four"], E_["rang"])):
    n = int(max(.2, t1 - t0) * SR); tt = np.linspace(0, 1, n)
    place(music, (lp(rng.standard_normal(n), 3500) * tt ** 3 * .08 + np.sin(2 * np.pi * np.cumsum(180 + 620 * tt ** 2) / SR) * tt ** 2 * .04).astype(np.float32), t0)
for k in (E_["week"], E_["snap"], E_["n98"], E_["zero2"], E_["v3"], E_["rang"], E_["student"]):
    i = int((k - 0.12) * SR); music[i:i + int(0.12 * SR)] *= np.linspace(1, 0.05, int(0.12 * SR))
_tt = np.arange(N) / SR
music *= np.interp(_tt, [0, E_["n98"] - .1, E_["n98"], E_["close"], E_["dark"], E_["dark"] + .2, E_["q99"], E_["v3"], E_["v3"] + .1, E_["heart"] + 1, DUR],
                   [1, 1, .3, .9, .9, .5, 1, 1, .35, .9, 1]).astype(np.float32)
i = int(E_["end"] * SR); music[i:] *= np.linspace(1, 0, N - i).clip(0, 1)
music = reverb(music, 3.2, 0.4)

# ---------------- sound effects ----------------
sfx = np.zeros(N, np.float32)
tt = np.arange(N) / SR
def tick(t0, g=.08, f=2600):
    m = int(.04 * SR); u = np.arange(m) / SR
    place(sfx, (np.sin(2 * np.pi * f * u) + .6 * np.sin(2 * np.pi * f * 1.7 * u) + bp(rng.standard_normal(m), 1500, 6000) * .5) * np.exp(-u * 160) * np.minimum(1, np.arange(m) / (.001 * SR)) * g, t0)
def ticks(t0, t1, g=.06, every=1.0):
    k, x = 0, t0
    while x < t1:
        tick(x, g, 2600 if k % 2 == 0 else 2100); x += every; k += 1
def scratch(t0, ln, g=.04):
    m = int(ln * SR); u = np.linspace(0, 1, m)
    x = bp(rng.standard_normal(m), 2500, 8000) * np.clip(np.sin(2 * np.pi * np.cumsum(5 + 3 * np.sin(u * 13)) / SR) * 3, 0, 1)
    place(sfx, x * np.sin(np.pi * u) * g, t0)
def rustle(t0, g=.08):
    m = int(.35 * SR); u = np.linspace(0, 1, m); place(sfx, bp(rng.standard_normal(m), 1500, 7000) * np.sin(np.pi * u) ** 2 * (0.6 + 0.4 * rng.random(m)) * g, t0)
def thump(t0, g=.5):
    place(sfx, boom(g, 110, 45, .5), t0); place(sfx, noise_burst(.06, 400, 14, g * .5), t0)
def jingle(t0, ln, g=.05):
    x = t0
    while x < t0 + ln:
        for _ in range(3): ting(sfx, x + rng.uniform(0, .05), g * rng.uniform(.3, 1))
        x += rng.uniform(.12, .25)
def alarm(t0, ln, g=.07):
    m = int(ln * SR); u = np.arange(m) / SR
    s = np.sign(np.sin(2 * np.pi * 900 * u)) * (np.sin(2 * np.pi * 18 * u) > 0) * 0.6 + np.sin(2 * np.pi * 1800 * u) * 0.3
    place(sfx, lp(s.astype(np.float32), 5000) * np.clip(u * 40, 0, 1) * np.clip((ln - u) * 20, 0, 1) * g, t0)
def schoolbell(t0, ln, g=.08):
    m = int(ln * SR); u = np.arange(m) / SR
    s = sum(np.sin(2 * np.pi * f * u) * a for f, a in ((1250, 1), (2900, .5), (4100, .3))) * (0.6 + 0.4 * np.sign(np.sin(2 * np.pi * 24 * u)))
    place(sfx, s * np.clip(u * 30, 0, 1) * np.clip((ln - u) * 4, 0, 1) * g, t0)
def birds(t0, ln, g=.03):
    x = t0
    while x < t0 + ln:
        m = int(.12 * SR); u = np.linspace(0, 1, m); f = rng.uniform(2800, 4200) + 900 * np.sin(np.pi * u * rng.uniform(1, 3))
        place(sfx, np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * u) * g, x); x += rng.exponential(.3)
def gate_clang(t0, g=.5):
    place(sfx, boom(g, 80, 35, 1.4), t0); clang(sfx, t0 + .01, g * .5); place(sfx, noise_burst(.12, 600, 10, g * .4), t0)
room = lp(rng.standard_normal(N).astype(np.float32), 300) * 0.04
place(sfx, room, 0)
# 1-2: the hook: the clock ticking, three seconds, the pencil shaking
ticks(E_["hook"] + .2, E_["week"] - .2, .09, .5); scratch(E_["shake"], 1.2, .05)
# 3-5: the gates slam, the stone rule
for k in range(6): steps(sfx, E_["week"] + .2 + k * .45, E_["week"] + .3 + k * .45, .45, .12)
creak(sfx, E_["gates"], .06); gate_clang(E_["slam"] + .05, .7); place(sfx, sweep(300, 90, 1.5, .04), E_["carved"]); place(sfx, boom(.35, 60, 30, 1.6), E_["rule"])
# 6-11: the hallway crowd, stuck clocks, Maya, Grimsby walks in
crowd(sfx, E_["inside"], E_["clock"] - E_["inside"] + 1, .12); ticks(E_["clock"] + .3, E_["maya"], .07, .5)
whisper(sfx, E_["whisp"], 1.6, .07)
steps(sfx, E_["walk"], E_["v1"], .55, .3); place(sfx, sweep(1400, 900, .3, .03), E_["pen"]); ting(sfx, E_["badge"] + .1, .06)
# 12-19: the first test
rustle(E_["friday"] + .2, .1); ticks(E_["tick"], E_["morning"] - .3, .1, .5)
for x in (E_["q10"], E_["q30"], E_["q40"]): scratch(x + .1, 1.4, .05)
place(sfx, noise_burst(.08, 1500, 18, .6), E_["snap"] + .05); clatter(sfx, E_["snap"] + .1, 4, .08, .25)
scratch(E_["sharpen"] + .1, 1.6, .06); thump(E_["finished"] + .6, .25)
rustle(E_["morning"] + .3, .1); place(sfx, boom(.6, 70, 30, 1.6), E_["n98"]); place(sfx, sweep(900, 200, 1.0, .03), E_["n98"])
thump(E_["again"] - .02, .7)
# 20-27: the library at night
for k in range(5): creak(sfx, E_["night"] + .3 + k * .8, .03)
place(sfx, noise_burst(.05, 2000, 20, .2), E_["flash"] + .1)
x = E_["lamp"]
while x < E_["keys"]:
    place(sfx, hp(rng.standard_normal(int(.03 * SR)), 3000) * .04, x); x += rng.uniform(.15, .6)
for x in (E_["math"], E_["history"], E_["science"], E_["spelling"], E_["carry"]): rustle(x + .05, .09)
jingle(E_["keys"] + .1, 2.6, .05); steps(sfx, E_["monitor"], E_["sniff"], .5, .35)
place(sfx, noise_burst(.4, 200, 6, .3), E_["dove"] + .2); place(sfx, sweep(600, 1600, .5, .02), E_["sniff"] + .1)
place(sfx, sweep(300, 600, .3, .03), E_["sniff"] + .6); steps(sfx, E_["away"], E_["away"] + 2, .5, .2)
for k in range(4): rustle(E_["week2"] + k * 1.1, .05)
ticks(E_["told"], E_["fri2"], .05, 1.0)
# 28-36: the final test: the alarm, the dark, the last seconds
place(sfx, boom(.45, 60, 30, 1.6), E_["v2"]); crowd(sfx, E_["gasp"], 1.2, .3); scratch(E_["pick"] + .2, .8, .05)
alarm(E_["alarm"] + .1, E_["stop"] - E_["alarm"] - .1, .08); crowd(sfx, E_["ran"], 2.2, .35); steps(sfx, E_["ran"], E_["ran"] + 2, .12, .22)
place(sfx, boom(.4, 70, 30, 1.0), E_["zero"])
place(sfx, noise_burst(.1, 300, 10, .4), E_["dark"] + .05); place(sfx, sweep(400, 60, .6, .04), E_["dark"]); scratch(E_["wrote"], 2.4, .04)
ticks(E_["q99"], E_["zero2"], .12, 1.0); ticks(E_["q99"] + .5, E_["zero2"], .08, 1.0)
scratch(E_["all"] + .1, 1.0, .06); place(sfx, boom(.8, 70, 25, 2.2), E_["zero2"] + .15)
# 37-45: the grading, the answer key, the badge
rustle(E_["picked"] + .2, .1); scratch(E_["redpen"], 1.6, .08)
place(sfx, sweep(500, 80, 1.6, .05), E_["heart"]); place(sfx, boom(.5, 55, 30, 1.6), E_["heart"] + .3)
thump(E_["now"], .3); crowd(sfx, E_["silent"] - .3, .4, .15)
for k in range(4): tick(E_["shaking"] + k * .09, .04, 1800)
rustle(E_["grab"] + .2, .12); place(sfx, noise_burst(.5, 1500, 5, .3), E_["tore"])
for k in range(6): ting(sfx, E_["match"] + .3 + k * .32, .05)
place(sfx, sweep(200, 900, 1.6, .03), E_["badge2"]); place(sfx, boom(.7, 60, 25, 2.0), E_["student"])
# 46-50: the clock clicks, the bell, the gates, sunlight
tick(E_["click"] + .55, .18, 2200); tick(E_["four"] - .05, .2, 2600); schoolbell(E_["rang"] + .3, 3.6, .09)
place(sfx, boom(.9, 70, 25, 2.4), E_["burst"] + .2); gate_clang(E_["burst"] + .25, .5)
place(sfx, sweep(300, 2400, 1.8, .05), E_["sun"]); tinkles(sfx, E_["sun"], 40, 1.0, .4)
birds(E_["sun"] + .5, E_["back"] - E_["sun"], .03); steps(sfx, E_["ranout"], E_["ranout"] + 1.6, .2, .25)
# 51-56: back in, teaching, everyone passes, walking out together, Grimsby alone
steps(sfx, E_["turned"], E_["turned"] + 1.6, .45, .2)
for k in range(5): scratch(E_["month"] + k * .9, .6, .04)
for k in range(4): chime_t = E_["onebyone"] + k * 1.3; ting(sfx, chime_t, .06); cheer(sfx, chime_t, 1.0, .12)
cheer(sfx, E_["mayaL"], 2.8, .3); birds(E_["together"], 3.0, .035); steps(sfx, E_["together"], E_["behind"], .5, .2)
ticks(E_["behind"], DUR - .5, .05, 1.0); scratch(E_["study"] + .3, 2.0, .05)


voice = np.zeros(N, np.float32)
for i, ln in lines.items():
    place(voice, load(f"{FD}/voice/l{i}.wav"), ln["from"])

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

