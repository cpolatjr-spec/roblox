"""Timeline + soundtrack for "In This Town, Magic Costs You a YEAR".

Places the narration lines with pauses and story beats, writes timeline.js (line times, beats, word captions) and
renders the score + sound effects + voice mix to audio.wav.
Run: python3 films/magic-year/sound.py [master_gain_dB]   (aim for about -14.5 LUFS; it prints the loudness)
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
_PAUSE = {1: .1, 2: .12, 3: .1, 4: .12, 5: .2, 6: .12, 7: .15, 8: .25, 9: .3, 10: .15, 11: .15, 12: .3, 13: .12, 14: .2, 15: .12, 16: .12, 17: .1, 18: .3, 19: .25, 20: .2, 21: .12, 22: .12,
          23: .12, 24: .2, 25: .3, 26: .15, 27: .2, 28: .12, 29: .3, 30: .25, 31: .3, 32: .2, 33: .15, 34: .3, 35: .15, 36: .3, 37: .15, 38: .15, 39: .12, 40: .4, 41: .2, 42: .3, 43: .2, 44: .12, 45: 0}
SEQ = [("P", 0.05, 0)] + [("L", i, _PAUSE.get(i, 0.03)) for i in range(1, 46)] + [("P", 1.3, 0)]

R_, Y_, C_, G_, P_, O_, K_, S_ = "#ff4a3d", "#ffd23f", "#7fe9ff", "#4dff7a", "#ff8ad8", "#ff9a3c", "#b9a6ff", "#c8d2de"
GO, BL, PU = "#ffc02e", "#4fb0ff", "#c47aff"
COLORS = {1: {"spell": C_, "older": R_}, 2: {"spark": BL, "day": Y_, "ice": C_, "year": O_, "fire": O_, "dragon": O_, "ten": R_}, 3: {"finn": G_, "twelve": Y_, "beard": S_, "fire": O_, "dragons": O_},
  4: {"biggest": PU, "whole": R_, "life": R_}, 5: {"king": GO, "three": R_, "hundred": R_, "ten": Y_}, 6: {"nana": P_, "never": R_}, 7: {"nana": P_, "trees": G_, "thunder": BL, "young": Y_}, 8: {"drawing": Y_, "girl": P_, "baby": C_},
  9: {"shadow": PU, "wolves": PU, "red": R_, "eyes": R_, "nana": P_}, 10: {"promise": R_, "bow": BL, "lightning": BL}, 11: {"ten": R_, "one": BL, "arrow": BL, "smoke": PU}, 12: {"fourteen": R_}, 13: {"two": Y_, "years": Y_, "golden": GO, "sand": GO, "kings": R_, "tower": R_},
  14: {"stealing": R_, "years": GO}, 15: {"frozen": C_, "lake": C_, "under": R_}, 16: {"ice": C_, "serpent": C_, "one": R_, "bite": R_}, 17: {"fire": O_, "dragon": O_}, 18: {"fire": O_, "ice": C_, "exploded": Y_}, 19: {"beard": S_, "twentyfour": R_},
  20: {"hourglass": GO, "years": GO}, 22: {"scythe": S_, "ice": C_, "thirty": R_}, 23: {"storm": BL, "fortyfive": R_}, 24: {"smiling": R_, "everything": Y_, "sixty": R_, "seventy": R_, "eighty": R_}, 25: {"legs": R_, "staff": Y_}, 26: {"nana": P_},
  28: {"wolves": PU, "girl": P_, "biggest": PU, "baby": C_, "brother": C_}, 29: {"whole": R_, "life": R_, "one": Y_, "night": Y_}, 30: {"never": R_, "big": P_, "sister": P_}, 31: {"hand": P_, "twelve": Y_}, 33: {"one": Y_, "day": Y_}, 34: {"day": Y_, "spark": BL},
  35: {"rope": O_, "hourglass": GO}, 36: {"panicked": R_, "stopped": PU, "time": PU}, 37: {"biggest": PU, "spell": PU}, 38: {"hourglass": GO}, 40: {"ten": Y_, "fifty": O_, "hundred": R_, "three": R_, "dust": S_, "cracked": GO}, 41: {"years": GO, "home": G_, "beard": S_},
  42: {"twelve": Y_, "drawing": Y_, "twenty": P_}, 43: {"never": G_, "magic": C_, "charging": R_}, 44: {"trees": G_, "thunder": BL}, 45: {"nana": P_}}
BIG = {12: {"fourteen"}, 22: {"thirty"}, 23: {"fortyfive"}, 24: {"sixty", "seventy", "eighty"}, 40: {"ten", "fifty", "hundred", "three"}}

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
            if key in BIG.get(v, ()):
                c["big"] = True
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



# ---------------- story events, shared with story.js / engine.js through BEATS ----------------
EV = {"spark": L0(2), "wall": W(2, "a", 1), "dragon": W(2, "a", 3), "finn": L0(3), "beard": W(3, "and"), "likes": W(3, "he", 1), "biggest": L0(4), "life": W(4, "costs"),
      "pays": L0(5), "king": W(5, "except"), "three": W(5, "hes"), "ten": W(5, "and"), "nana": L0(6), "promise": W(6, "she"), "strange": L0(7), "climbs": W(7, "she"), "thunder": W(7, "shes"), "young": W(7, "and"),
      "drawing": L0(8), "girl": W(8, "a"), "night": L0(9), "eyes": W(9, "red"), "teeth": W(9, "teeth"), "trapped": W(9, "and"), "broke": L0(10), "bow": W(10, "i", 1), "fired": W(10, "and"),
      "tenw": L0(11), "onea": W(11, "one"), "jumped": W(11, "it"), "smoke": W(11, "until"), "fourteen": L0(12), "saw": L0(13), "sand": W(13, "two"), "didnt": W(13, "it", 1), "flew": W(13, "it", 2), "right": W(13, "right"),
      "lucky": L0(14), "stealing": W(14, "he", 1), "went": L0(15), "lake": W(15, "but"), "under": W(15, "and"), "serpent": L0(16), "bite": W(16, "swallowed"), "onespell": L0(17), "castd": W(17, "i", 1),
      "fireice": L0(18), "explode": W(18, "exploded") - .12, "climb": L0(19), "withb": W(19, "with"), "twenty": W(19, "i", 1), "top": L0(20), "hour": W(20, "was"), "fullof": W(20, "full"), "v1": L0(21), "v1b": L0(21) + 1.6,
      "swing": L0(22), "block": W(22, "i"), "thirty": W(22, "thirty"), "cutice": L0(23), "storm": W(23, "i"), "ff": W(23, "fortyfive"), "walkr": L0(24), "threw": W(24, "i"), "sixty": W(24, "sixty"), "seventy": W(24, "seventy"), "eighty": W(24, "eighty"),
      "legs": L0(25), "lift": W(25, "i"), "window": L0(26), "itwas": W(26, "it"), "v2": L0(27), "v2b": L0(27) + 1.05, "ago": L0(28), "girlcast": W(28, "and"), "save": W(28, "to", 1), "cost": L0(29), "onenight": W(29, "in"),
      "never": L0(30), "bigsis": W(30, "she", 1), "hand": L0(31), "two": W(31, "two"), "oneofus": W(31, "and"), "v3": L0(32), "v3b": L0(32) + .85, "think": L0(33), "said": W(33, "and"), "spark2": L0(34),
      "flick": L0(35), "notat": W(35, "not"), "rope": W(35, "at", 1), "fell": L0(36), "panick": W(36, "and"), "hands": W(36, "he"), "stopped": W(36, "and", 1), "big2": L0(37), "care": L0(38), "v4": L0(39), "v4b": L0(39) + .7,
      "n10": L0(40), "n50": W(40, "fifty"), "n100": W(40, "a"), "n300": W(40, "three"), "dust": W(40, "he"), "crack": W(40, "and"), "home": L0(41), "beardoff": W(41, "finns"), "dinner": W(41, "in"),
      "again": L0(42), "next": W(42, "and"), "drawing2": W(42, "id"), "twenty2": W(42, "she"), "turns": L0(43), "never2": W(43, "never"), "somebody": W(43, "somebody"), "still": L0(44), "scared": W(44, "shes"), "last": L0(45)}
beats.update({k: round(v, 3) for k, v in EV.items()})
with open(f"{FD}/timeline.js", "w") as f:
    f.write("// Generated by sound.py: narration line times, story beats and word captions.\n")
    f.write(f"export const DURATION = {DUR};\nexport const LINES = {json.dumps(lines)};\nexport const BEATS = {json.dumps(beats)};\n")
    f.write(f"export const CAPTIONS = {json.dumps(caps)};\n")
print("events", {k: round(v, 2) for k, v in EV.items()})
E_ = beats

# ---------------- score: fairytale harp and flute, choir pads, war drums, and a clock that ticks whenever years are taken ----------------
music = np.zeros(N, np.float32)
TOWN, TOWN2 = [43, 55, 59, 62, 69], [41, 53, 57, 60, 67]
MYST, OMEN, VILL, SAD = [38, 50, 53, 57, 64], [33, 45, 48, 52, 59], [31, 43, 46, 50, 54], [36, 48, 51, 55, 62]
TENSE, HERO, HERO2, HOME = [38, 45, 50, 53], [36, 48, 55, 60, 64, 67], [41, 53, 57, 60, 64, 69], [43, 55, 59, 62, 67, 74]
cues = [(0, E_["finn"], HERO, .11, 2300), (E_["finn"], E_["biggest"], TOWN, .1, 1700), (E_["biggest"], E_["king"], MYST, .11, 1400), (E_["king"], E_["nana"], VILL, .11, 1100), (E_["nana"], E_["climbs"], TOWN2, .1, 1500), (E_["climbs"], E_["thunder"], TOWN, .1, 1900),
        (E_["thunder"], E_["drawing"], OMEN, .1, 1200), (E_["drawing"], E_["night"], SAD, .1, 1500), (E_["night"], E_["broke"], OMEN, .13, 1100), (E_["broke"], E_["fourteen"], HERO, .13, 2700), (E_["fourteen"], E_["lucky"], MYST, .11, 1700), (E_["lucky"], E_["went"], VILL, .12, 1200),
        (E_["went"], E_["serpent"], TENSE, .11, 1500), (E_["serpent"], E_["castd"], OMEN, .13, 1500), (E_["castd"], E_["climb"], HERO, .13, 2800), (E_["climb"], E_["top"], SAD, .1, 1600), (E_["top"], E_["v1"], MYST, .12, 1900), (E_["v1"], E_["swing"], VILL, .12, 1100),
        (E_["swing"], E_["legs"], TENSE, .13, 2300), (E_["legs"], E_["window"], SAD, .1, 1300), (E_["window"], E_["ago"], HERO2, .1, 1700), (E_["ago"], E_["save"], OMEN, .11, 1300), (E_["save"], E_["never"], HERO2, .11, 2000), (E_["never"], E_["v3"], SAD, .11, 1700),
        (E_["v3"], E_["think"], VILL, .11, 1100), (E_["think"], E_["fell"], HERO2, .1, 1700), (E_["fell"], E_["stopped"], TENSE, .13, 2300), (E_["stopped"], E_["v4"], MYST, .12, 1500), (E_["v4"], E_["crack"], VILL, .13, 1900), (E_["crack"], E_["again"], HERO, .13, 2900),
        (E_["again"], E_["turns"], HOME, .11, 2200), (E_["turns"], E_["still"], HERO, .12, 2700), (E_["still"], DUR, HOME, .12, 2400)]
for t0, t1, ns, amp, cut in cues:
    place(music, pad(ns, max(0.5, t1 - t0), amp, cut, att=min(1.0, .4 * (t1 - t0)) if t0 else .03), t0)
def koto(f, g):
    n = int(1.8 * SR); tt = np.arange(n) / SR; e = np.exp(-tt * 3.0) * np.minimum(1, np.arange(n) / (0.003 * SR)); bend = 1 + .012 * np.exp(-tt * 18)
    ph = 2 * np.pi * np.cumsum(f * bend) / SR
    return ((np.sin(ph) + .5 * np.sin(2 * ph) * np.exp(-tt * 4) + .3 * np.sin(3 * ph) * np.exp(-tt * 7) + .15 * np.sin(5 * ph) * np.exp(-tt * 12)) * e * g).astype(np.float32)
def flute(f, ln, g):
    n = int(ln * SR); u = np.linspace(0, 1, n); tt = np.arange(n) / SR
    ph = 2 * np.pi * np.cumsum(f * (1 - .03 * np.exp(-tt * 9)) * (1 + .006 * np.sin(2 * np.pi * 5 * tt) * u)) / SR
    return ((np.sin(ph) + .25 * np.sin(2 * ph) + bp(rng.standard_normal(n), f * .8, f * 2.4) * .25) * np.sin(np.pi * np.clip(u * 1.02, 0, 1)) ** .6 * g).astype(np.float32)
def taiko(t0, g=.3, hi=False):
    place(music, boom(g, 150 if hi else 95, 62 if hi else 44, .7), t0)
for a0, a1, arp, step, g in ((0.05, E_["biggest"], [67, 71, 74, 79, 83, 79, 74, 71], 0.19, .055), (E_["biggest"], E_["king"], [62, 65, 69, 76, 74, 69], 0.26, .05), (E_["nana"], E_["thunder"], [65, 69, 72, 76, 79, 76, 72, 69], 0.24, .05), (E_["drawing"], E_["night"], [60, 63, 67, 74, 72, 67], 0.34, .055),
                             (E_["fourteen"], E_["lucky"], [62, 69, 74, 77, 81, 77, 74, 69], 0.21, .05), (E_["went"], E_["serpent"], [62, 65, 69, 65], 0.28, .045), (E_["climb"], E_["top"], [60, 67, 72, 75, 72, 67], 0.3, .05), (E_["top"], E_["v1"], [62, 69, 76, 81, 76, 69], 0.2, .05),
                             (E_["window"], E_["ago"], [65, 69, 72, 76], 0.3, .05), (E_["save"], E_["v3"], [65, 69, 72, 76, 81, 76, 72, 69], 0.26, .055), (E_["think"], E_["fell"], [65, 69, 72, 77, 81, 84], 0.24, .055), (E_["home"], DUR - .6, [67, 71, 74, 79, 83, 86, 83, 79, 74, 71], 0.17, .055)):
    tt0, k = a0, 0
    while tt0 < a1:
        place(music, koto(note(arp[k % len(arp)]), g), tt0); k += 1; tt0 += step
for a0, seq, g in ((0.1, [79, 83, 86], .035), (E_["nana"] + .2, [77, 76, 72, 69], .04), (E_["drawing"], [75, 74, 72, 67], .045), (E_["sand"], [81, 77, 76, 74], .04), (E_["save"], [77, 81, 84, 81], .045), (E_["never"], [75, 74, 72, 67, 70, 72], .05), (E_["think"], [72, 77, 76], .04),
                   (E_["home"], [79, 83, 86, 83], .045), (E_["again"], [74, 79, 83, 81, 79], .045), (E_["last"], [79, 83, 86, 91], .045)):
    for k, x in enumerate(seq): place(music, flute(note(x), .95, g), a0 + k * .72)
for t0, t1, bpm, g, pat in ((0.0, E_["biggest"], 116, .17, "x.o.x.oo"), (E_["night"], E_["trapped"], 138, .22, "x.o.x.oo"), (E_["broke"], E_["fourteen"], 146, .25, "x.oox.oo"), (E_["went"], E_["serpent"], 96, .16, "x..."), (E_["serpent"], E_["climb"], 150, .25, "xoxxoxxo"),
                            (E_["swing"], E_["legs"], 154, .26, "x.oox.oo"), (E_["flick"], E_["stopped"], 150, .2, "xoxo"), (E_["v4"], E_["dust"], 158, .24, "xoxxoxxo"), (E_["home"], E_["again"], 120, .16, "x.o."), (E_["turns"], E_["still"], 128, .18, "x.oox.o."), (E_["still"], DUR - 1.2, 116, .14, "x.o.")):
    tt0, k = t0, 0
    while tt0 < t1:
        c = pat[k % len(pat)]
        if c != ".": taiko(tt0, g if c == "x" else g * .6, c == "o")
        k += 1; tt0 += 30 / bpm
def tick(t0, g=.1, f=2100):
    n = int(.05 * SR); tt = np.arange(n) / SR; place(music, (np.sin(2 * np.pi * f * tt) + .5 * np.sin(2 * np.pi * f * 1.7 * tt)) * np.exp(-tt * 140) * np.minimum(1, tt / .001) * g, t0)
for t0, t1, step, g in ((E_["biggest"], E_["nana"], .3, .07), (E_["fourteen"], E_["went"], .3, .07), (E_["top"], E_["swing"], .3, .08), (E_["thirty"], E_["cutice"], .15, .09), (E_["ff"], E_["walkr"], .15, .09), (E_["sixty"], E_["window"], .2, .1), (E_["cost"], E_["never"], .2, .08), (E_["care"], E_["crack"], .13, .1)):
    k = 0
    while t0 + k * step < t1: tick(t0 + k * step, g, 2100 if k % 2 else 1650); k += 1
for t0, t1 in ((E_["life"] - .5, E_["life"]), (E_["eyes"] - .6, E_["eyes"]), (E_["bow"], E_["fired"]), (E_["under"], E_["serpent"]), (E_["onespell"], E_["castd"]), (E_["fireice"], E_["explode"]), (E_["threw"] - .5, E_["threw"]), (E_["girlcast"], E_["save"]), (E_["hands"], E_["stopped"]), (E_["n10"], E_["dust"]), (E_["crack"], E_["crack"] + .9)):
    n = int(max(.2, t1 - t0) * SR); tt = np.linspace(0, 1, n)
    place(music, (lp(rng.standard_normal(n), 3500) * tt ** 3 * .08 + np.sin(2 * np.pi * np.cumsum(180 + 620 * tt ** 2) / SR) * tt ** 2 * .04).astype(np.float32), t0)
for k in (E_["biggest"], E_["night"], E_["fired"], E_["castd"], E_["threw"], E_["cost"], E_["bigsis"], E_["spark2"], E_["stopped"], E_["last"]):
    i = int((k - 0.14) * SR); music[i:i + int(0.14 * SR)] *= np.linspace(1, 0.05, int(0.14 * SR))
_tt = np.arange(N) / SR
music *= np.interp(_tt, [0, E_["stopped"] + .5, E_["stopped"] + .8, E_["care"], E_["care"] + .5, DUR], [1, 1, .4, .4, 1, 1]).astype(np.float32)
i = int((DUR - .8) * SR); music[i:] *= np.linspace(1, 0, N - i).clip(0, 1)
music = reverb(music, 3.0, 0.38)

# ---------------- sound effects ----------------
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
def age(t0, g=.3):
    """years leaving a body: a falling glassy sweep over a soft hit"""
    place(sfx, sweep(1600, 260, .8, g * .16), t0 - .05); place(sfx, boom(g, 70, 34, 1.0), t0); shimmer(t0, 1.0, g * .8, 22)
def howl(t0, ln=1.3, g=.12, f=330):
    n = int(ln * SR); u = np.linspace(0, 1, n); fr = f * (1 + .5 * np.sin(np.pi * np.clip(u * 1.3, 0, 1)) ** .7)
    ph = 2 * np.pi * np.cumsum(fr) / SR; place(sfx, lp(np.sin(ph) + .3 * np.sin(2 * ph) + .12 * np.sin(3 * ph), 1800) * np.sin(np.pi * u) ** .6 * g, t0)
def sand(t0, ln, g=.07):
    n = int(ln * SR); u = np.linspace(0, 1, n); place(sfx, hp(rng.standard_normal(n), 3000) * np.sin(np.pi * u) ** .6 * g, t0); shimmer(t0, ln, .22, int(14 * ln))
def door(t0, g=.5):
    thump(t0, g); wood_crash(sfx, t0, g * .5); creak(sfx, t0 + .15, .1)
def freeze(t0, g=.6):
    place(sfx, sweep(1500, 60, 1.1, g * .18), t0 - .1); place(sfx, boom(g, 80, 26, 2.2), t0); bell(sfx, t0, .12)
# the hook and the prices
fireball(sfx, .02, .4); roar(sfx, .1, 1.5, .28); fire(sfx, 0, 2.0, .35); age(.35, .35)
zap(sfx, E_["spark"] + .3, .1); crackle(E_["spark"] + .3, .5, .12); frost(E_["wall"] + .1, .22); thump(E_["wall"] + .3, .4); fireball(sfx, E_["dragon"], .4); roar(sfx, E_["dragon"] + .1, 1.5, .3); fire(sfx, E_["dragon"], 1.8, .35)
pop(E_["beard"] + .1); fire(sfx, E_["likes"], 1.9, .3); roar(sfx, E_["likes"] + .1, 1.1, .16); laughs(E_["likes"] + .2, 1.2, .08)
freeze(E_["biggest"] + .1, .5); sand(E_["life"] + .3, 1.2, .12); age(E_["life"] + .2, .3); sand(E_["pays"], 1.2, .06)
place(sfx, boom(.5, 55, 28, 1.8), E_["king"]); ting(sfx, E_["ten"], .06)
fire(sfx, E_["nana"], E_["climbs"] - E_["nana"], .05); birds(E_["climbs"], 1.4, .03); creak(sfx, E_["climbs"] + .4, .1); lightning_hit(E_["thunder"] + .28, .55); rumble(sfx, E_["thunder"] + .4, 1.6, .25); wind(E_["young"], 2.4, .05); shimmer(E_["girl"], 1.6, .14, 14)
# the shadow wolves
place(sfx, boom(.5, 55, 28, 1.8), E_["night"]); howl(E_["night"] + .15, 1.5, .13); howl(E_["night"] + .6, 1.2, .08, 410); steps(sfx, E_["night"] + .3, E_["eyes"], .09, .3); wind(E_["night"], E_["fourteen"] - E_["night"], .07)
roar(sfx, E_["eyes"], .9, .2, 120, 70); roar(sfx, E_["teeth"], 1.2, .3, 150, 70); tinkles(sfx, E_["teeth"] + .2, 14, .15, .6); heart(E_["trapped"], .4); heart(E_["trapped"] + .7, .4); roar(sfx, E_["trapped"] + .2, 1.3, .12, 110, 80)
steps(sfx, E_["broke"], E_["broke"] + .6, .2, .3); magic(E_["broke"] + .4, .06); lightning_hit(E_["bow"] + .05, .6); crackle(E_["bow"] + .2, E_["fired"] - E_["bow"] - .2, .1); lightning_hit(E_["fired"] + .08, .7); whoosh(sfx, E_["fired"] + .3, .25)
lightning_hit(E_["onea"] + .62, .5)
for k in range(10): zap(sfx, E_["jumped"] + k * .085, .1); lightning_hit(E_["jumped"] + k * .085, .26)
for k in range(3): hiss(sfx, E_["jumped"] + .5 + k * .4, 1.3, .07); howl(E_["jumped"] + .3 + k * .3, .6, .06, 520)
age(E_["fourteen"], .5); sand(E_["saw"], E_["lucky"] - E_["saw"], .07); shimmer(E_["sand"], 3, .4, 50); wind(E_["flew"], 2.4, .06); place(sfx, sweep(400, 1300, 1.2, .03), E_["flew"]); ting(sfx, E_["right"] + .3, .1)
place(sfx, boom(.6, 60, 28, 1.8), E_["stealing"]); laughs(E_["stealing"] + .3, 1.2, .06); sand(E_["stealing"], 1.5, .1)
# the lake
wind(E_["went"], E_["top"] - E_["went"], .09); steps(sfx, E_["went"], E_["under"], .37, .3); swirl(sfx, E_["under"], 1.8, .16); roar(sfx, E_["under"] + .5, 1.3, .12, 90, 55); cracks(sfx, E_["under"] + .8, E_["serpent"] + .2, 26, .5)
shatter(sfx, E_["serpent"] + .05, .7); roar(sfx, E_["serpent"] + .15, 1.7, .45, 200, 70); splash(sfx, E_["serpent"] + .1, .4, 1.6); wood_crash(sfx, E_["bite"] + .15, .8); splash(sfx, E_["bite"] + .4, .5, 1.6)
magic(E_["onespell"] + .1, .06, 200, 1400, .9); roar(sfx, E_["onespell"] + .6, .9, .2, 180, 80); fireball(sfx, E_["castd"], .55); roar(sfx, E_["castd"] + .1, 1.6, .4); fire(sfx, E_["castd"], 2.8, .45); roar(sfx, E_["fireice"], .9, .35, 240, 110); roar(sfx, E_["fireice"] + .1, .9, .35, 170, 80)
place(sfx, boom(1.0, 80, 24, 2.6), E_["explode"]); shatter(sfx, E_["explode"], 1.0); hiss(sfx, E_["explode"], 2.8, .3); splash(sfx, E_["explode"] + .3, .5, 2.2); rumble(sfx, E_["explode"], 2.2, .4)
splash(sfx, E_["climb"] + .1, .3, 1.2); clatter(sfx, E_["climb"] + .2, 5, .1, .12); age(E_["withb"], .3); age(E_["twenty"], .4)
# the tower
steps(sfx, E_["top"], E_["top"] + 1.2, .37, .3); place(sfx, boom(.5, 50, 28, 2.0), E_["hour"]); sand(E_["hour"], E_["swing"] - E_["hour"], .07); shimmer(E_["fullof"], 1.8, .35, 34); thump(E_["v1b"] + 1.15, .5)
def scythe(t0, g=.35): whoosh(sfx, t0, g); blade(t0 - .08, g * .5, .6)
scythe(E_["swing"] + .5, .4); frost(E_["block"], .22); clang(sfx, E_["block"] + .06, .3); shatter(sfx, E_["block"] + .1, .35); age(E_["thirty"], .5)
scythe(E_["cutice"] + .2, .45); shatter(sfx, E_["cutice"] + .24, .8); swirl(sfx, E_["storm"], E_["walkr"] - E_["storm"] + 1.4, .3); wind(E_["storm"], 3.4, .14)
for k in (.1, .45, .8): lightning_hit(E_["storm"] + k, .5)
age(E_["ff"], .55); steps(sfx, E_["walkr"], E_["threw"], .42, .5); laughs(E_["walkr"] + .7, .9, .05); fireball(sfx, E_["threw"], .5); roar(sfx, E_["threw"], 1.1, .3); lightning_hit(E_["threw"] + .1, .5); lightning_hit(E_["threw"] + .4, .5); frost(E_["threw"] + .3, .2)
for k, w in enumerate(("sixty", "seventy", "eighty")): age(E_[w], .5 + .08 * k)
thump(E_["legs"] + .58, .5); heart(E_["legs"] + .9, .3); clang(sfx, E_["lift"], .12); clatter(sfx, E_["lift"] + .1, 4, .3, .14)
clatter(sfx, E_["window"], 5, .3, .1); steps(sfx, E_["window"], E_["itwas"] - .4, .2, .15); thump(E_["itwas"] - .1, .45); shimmer(E_["itwas"], 1.4, .25, 20)
# twelve years ago
wind(E_["ago"], 2.2, .1); door(E_["ago"] + .28, .8); roar(sfx, E_["ago"] + .5, 1.4, .28, 140, 75); howl(E_["ago"] + .9, .9, .08); magic(E_["girlcast"] + .5, .08, 200, 2000, .8); freeze((E_["girlcast"] + .45 * (E_["save"] - E_["girlcast"])), .7); shimmer(E_["save"], 1.8, .3, 30); hiss(sfx, (E_["save"] + E_["cost"]) / 2, 1.0, .1)
sand(E_["cost"], 1.6, .12); age(E_["cost"] + .1, .4); age(E_["onenight"], .6)
fire(sfx, E_["bigsis"], 1.3, .05); shimmer(E_["bigsis"], 1.4, .2, 18); ting(sfx, E_["hand"] + .45, .08); steps(sfx, E_["two"], E_["oneofus"], .5, .3); magic(E_["oneofus"] + .5, .04)
steps(sfx, E_["v3"], E_["v3b"], .42, .45); blade(E_["v3b"] + .6, .14)
# one day
place(sfx, sweep(300, 900, .8, .03), E_["said"]); zap(sfx, E_["spark2"] + .1, .12); crackle(E_["spark2"] + .1, 1.0, .1); ting(sfx, E_["spark2"] + .15, .1); whoosh(sfx, E_["flick"] + .15, .2); place(sfx, sweep(1200, 2600, 1.2, .03), E_["flick"] + .1)
whoosh(sfx, E_["notat"] + .2, .14); crackle(E_["rope"] + .3, .7, .16); fire(sfx, E_["rope"] + .3, 1.4, .25); creak(sfx, E_["rope"] + .6, .2); thump((E_["rope"] + E_["fell"]) / 2 + .12, .5)
rumble(sfx, E_["fell"], 2.6, .45); place(sfx, sweep(900, 240, 2.4, .05), E_["fell"]); creak(sfx, E_["fell"] + .2, .2); heart(E_["panick"], .5); heart(E_["panick"] + .55, .5); clang(sfx, E_["hands"] + .5, .15); magic(E_["hands"] + .3, .08, 200, 1800, .8)
freeze(E_["stopped"], 1.0); shimmer(E_["stopped"], 2.0, .4, 40); place(sfx, boom(.6, 50, 26, 2.0), E_["care"]); sand(E_["care"], E_["crack"] - E_["care"], .12)
for k, w in enumerate(("n10", "n50", "n100", "n300")): age(E_[w], .4 + .1 * k)
sand(E_["dust"], 1.4, .2); hiss(sfx, E_["dust"], 1.2, .1); cracks(sfx, E_["crack"], E_["crack"] + .8, 40, 1.0); _b = E_["crack"] + .55 * (E_["home"] - E_["crack"]); shatter(sfx, _b, 1.0); place(sfx, boom(1.0, 80, 24, 2.6), _b); shimmer(_b, 2.6, .6, 90)
# the years fly home
wind(E_["home"], 2, .07); shimmer(E_["home"], 2.2, .45, 60); bell(sfx, E_["home"], .1); cheer(sfx, E_["home"] + 1.0, 1.0, .3); pop(E_["beardoff"] + .42, .16); thump(E_["beardoff"] + .55, .25); laughs(E_["dinner"] + .2, 1.1, .16)
shimmer(E_["again"], 1.6, .5, 40); magic(E_["again"] + .1, .07); shimmer(E_["next"], 1.6, .35, 26); bell(sfx, E_["twenty2"], .1)
cheer(sfx, E_["turns"], 2.8, .3); fire(sfx, E_["turns"], 1.6, .25); roar(sfx, E_["turns"] + .3, 1.1, .12)
for k in range(5): magic(E_["turns"] + .3 + k * .55, .05, 300 + 60 * k, 1900); shimmer(E_["turns"] + .5 + k * .55, .8, .3, 14)
wind(E_["somebody"], 2.0, .07); sand(E_["somebody"], 1.2, .06); birds(E_["still"], 2.0, .035); laughs(E_["still"] + .3, 1.2, .08); lightning_hit(E_["scared"] + .24, .5); rumble(sfx, E_["scared"] + .3, 1.3, .22); laughs(E_["scared"] + .7, .7, .1)
fire(sfx, E_["last"], DUR - E_["last"] - .2, .15); bell(sfx, E_["last"] + .75, .12); shimmer(E_["last"] + .2, 2.0, .4, 40)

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

