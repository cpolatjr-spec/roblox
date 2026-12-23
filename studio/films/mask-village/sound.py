"""Timeline + soundtrack for "In This Town, You Pick a MASK at 12".

Places the narration lines with pauses and story beats, writes timeline.js (line times, beats, word captions) and
renders the score + sound effects + voice mix to audio.wav.
Run: python3 films/mask-village/sound.py [master_gain_dB]   (aim for about -14.5 LUFS; it prints the loudness)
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
_PAUSE = {1: .12, 2: .2, 3: .3, 4: .25, 5: .3, 6: .25, 7: .2, 8: .35, 9: .25, 10: .3, 11: .4, 12: .2, 13: .2, 14: .2, 15: .15, 16: .2, 17: .15, 18: .2, 19: .35, 20: .15, 21: .15, 22: .15, 23: .25, 24: .3, 25: .25, 26: .2,
          27: .35, 28: .15, 29: .35, 30: .35, 31: 1.25, 32: .3, 33: .15, 34: .35, 35: .25, 36: .2, 37: .25, 38: .25, 39: .75, 40: .4, 41: .55, 42: .1, 43: .2, 44: .2, 45: .35, 46: 1.7, 47: .3, 48: .2, 49: .3, 50: .15, 51: .35}
_PAUSE.update({2: .12, 53: .3, 10: .12, 54: .25, 55: .45, 25: .15, 56: .3, 48: .15, 57: .35})
_ORDER = [1, 2, 53, *range(3, 11), 54, 55, *range(12, 26), 56, *range(26, 49), 57, *range(49, 53)]      # 53-57: the jokes (55 replaces 11)
SEQ = [("P", 0.05, 0)] + [("L", i, _PAUSE.get(i, 0.05)) for i in _ORDER] + [("P", 1.0, 0)]

FR, FX, ON, DR = "#7dff5a", "#ff5a3c", "#5aa8ff", "#ffb52a"
R_, Y_, W_, P_, V_ = "#ff4a3d", "#ffd23f", "#dff0ff", "#ff9ad0", "#c890ff"
COLORS = {1: {"mask": Y_, "twelve": Y_, "power": Y_}, 2: {"frog": FR, "jumps": FR, "fox": FX, "arrow": FX, "faster": FX, "oni": ON, "lift": ON, "temple": ON, "dragon": DR, "breathes": DR, "fire": DR}, 3: {"one": Y_, "rule": Y_, "never": R_, "off": R_}, 4: {"mika": P_, "fox": FX, "tap": Y_, "here": P_}, 5: {"mask": FX, "mika": P_, "name": R_},
  6: {"my": Y_, "turn": Y_}, 7: {"dragon": DR, "pick": R_, "me": R_}, 8: {"oni": ON, "all": Y_, "pick": R_, "me": R_}, 9: {"silent": W_, "white": W_, "no": R_, "power": R_, "nobody": Y_}, 10: {"did": Y_}, 11: {"laughed": Y_, "mask": V_, "master": V_, "didnt": V_}, 12: {"mikas": P_, "tap": Y_}, 13: {"inside": R_, "mask": FX},
  14: {"broke": R_, "rule": R_, "hand": R_, "lifted": Y_}, 15: {"asleep": P_, "wide": R_, "awake": R_}, 16: {"screamed": R_, "every": Y_, "turned": R_, "our": R_, "house": R_}, 18: {"rooftops": Y_, "nobody": FX, "fox": FX}, 19: {"jumped": FX, "clack": Y_}, 20: {"ninja": FX, "red": FX, "smoke": FX, "sucking": W_}, 21: {"no": FX, "not": FX, "back": FX, "in": FX, "there": FX},
  22: {"back": Y_}, 23: {"eyes": P_, "real": P_, "my": Y_, "name": Y_}, 24: {"ninja": R_, "trapped": R_, "every": Y_, "stealing": R_, "people": Y_}, 25: {"giant": ON, "fist": ON, "oni": ON}, 26: {"fox": FX, "fast": FX}, 27: {"arm": ON, "clack": Y_, "oni": ON}, 28: {"orange": DR, "dragon": DR, "burning": DR}, 29: {"giant": Y_, "bell": Y_, "fire": DR},
  30: {"clack": Y_, "fox": FX, "oni": ON, "dragon": DR, "all": Y_, "mine": Y_}, 31: {"clapping": V_}, 33: {"back": Y_, "in": Y_, "there": Y_}, 34: {"weakest": W_, "prison": R_, "all": Y_, "out": R_}, 36: {"fist": Y_, "didnt": R_, "move": R_}, 37: {"pick": R_, "me": R_, "own": R_, "head": R_}, 39: {"street": W_, "name": R_}, 40: {"tap": Y_}, 41: {"here": P_, "im": P_},
  42: {"one": Y_, "rule": Y_, "never": R_, "off": R_}, 43: {"why": Y_}, 44: {"hold": R_, "never": W_, "took": Y_, "off": Y_}, 45: {"him": V_}, 47: {"hundred": Y_, "masks": Y_, "first": P_, "time": P_}, 48: {"cake": P_}, 49: {"mika": P_, "tap": Y_}, 50: {"white": W_, "mask": W_, "nobody": R_}, 51: {"isnt": R_, "silent": R_}, 52: {"pick": R_, "me": R_},
  53: {"birthday": P_, "parties": P_}, 54: {"dinner": W_, "plate": W_}, 55: {"nobody": Y_, "mask": V_, "master": V_, "stared": V_}, 56: {"mom": P_, "roof": Y_}, 57: {"dragon": DR, "candles": Y_}}

_js = lambda p: json.load(open(p)) if os.path.exists(p) else {}
RAWW = _js(f"{FD}/adam-words.json")
VILW = _js(f"{FD}/villain-words.json")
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
        w = [0.35 + sum(c.isalpha() for c in x) * 0.11 for x in words]
        s, tt = sum(w), t
        starts = [rawmap(v, x) for x in RAWW[str(v)]] if str(v) in RAWW else None
        if str(v) in VILW: starts = VILW[str(v)]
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



# ---------------- story events, shared with story.js / engine.js through BEATS ----------------
EV = {"gets": W(1, "and"), "frog": W(2, "the"), "fox": W(2, "the", 1), "oni": W(2, "the", 2), "dragon": W(2, "and"), "fire": W(2, "breathes"), "rule": L0(3), "never": W(3, "never"), "mika": L0(4), "used": W(4, "she"), "tap1": W(4, "tap", 1), "tap2": W(4, "tap", 2), "meant": W(4, "it"),
      "longer": L0(5), "less": W(5, "the", 1), "now": W(5, "now"), "tonight": L0(6), "reach": L0(7), "whisp": W(7, "and"), "pick1": W(7, "pick"), "oni2": L0(8), "pick2": W(8, "pick"), "all": W(8, "then", 1), "pick3": W(8, "pick", 1), "pick4": W(8, "pick", 2), "pick5": W(8, "pick", 3), "silent": L0(9), "plain": W(9, "plain"), "nobody": W(9, "nobody"), "did": L0(10),
      "bday": L0(53), "plate": L0(54), "laughed": L0(55), "onlym": W(55, "the"), "momroof": L0(56), "drinv": L0(57), "lights": W(57, "he"), "night": L0(12), "from": W(12, "from"), "tapA": W(12, "tap"), "tapB": W(12, "tap", 1), "inside": L0(13), "broke": L0(14), "held": W(14, "the", 1), "lifted": W(14, "but"), "asleep": L0(15), "awake": W(15, "but"), "scream": L0(16), "outside": W(16, "and"), "turned": W(16, "turned"), "bring": L0(17),
      "ran": L0(18), "outrun": W(18, "but"), "jumped": L0(19), "hit": W(19, "and"), "clack1": W(19, "clack"), "something": L0(20), "ninja": W(20, "a"), "suck": W(20, "my"), "no1": L0(21), "notin": W(21, "not"), "back": L0(22), "opened": L0(23), "real": W(23, "her", 1), "said": W(23, "and"), "trapped": L0(24), "steal": W(24, "and"),
      "fist": L0(25), "theoni": W(25, "the", 1), "butnow": L0(26), "fast": W(26, "and"), "arm": L0(27), "clack2": W(27, "clack"), "nowoni": W(27, "now"), "sky": L0(28), "burning": W(28, "the", 1), "bell": L0(29), "walked": W(29, "and"), "clack3": L0(30), "cfox": W(30, "fox"), "coni": W(30, "oni"), "cdragon": W(30, "dragon"), "mine": W(30, "all"),
      "clap": L0(31), "hatoff": L1(31) + .1, "doyou": L0(32), "got": L0(33), "notback": W(33, "not"), "weakest": L0(34), "prison": W(34, "it", 1), "allout": W(34, "all"), "openedit": L0(35), "never2": W(35, "but"), "hung": W(35, "so"), "raise": L0(36), "butmy": W(36, "but"), "pickme": L0(37), "inhead": W(37, "inside"),
      "three": L0(38), "soon": W(38, "soon"), "street": L0(39), "myname": W(39, "i", 1), "silence": L1(39) + .1, "tapC": L0(40), "tapC2": W(40, "tap", 1), "here": L0(41), "rule2": L0(42), "never3": W(42, "never"), "why": L0(43), "other": L0(44), "mine2": W(44, "but"), "took": W(44, "so"), "puton": L0(45), "nono": L0(46), "storm": L1(46), "stormend": L0(47) - .1,
      "allover": L0(47), "people": W(47, "and"), "cake": L0(48), "justget": W(48, "you", 1), "taps": L0(49), "tapD": W(49, "tap"), "tapD2": W(49, "tap", 1), "wall": L0(50), "nobody2": W(50, "nobody"), "butit": L0(51), "last": L0(52)}
beats.update({k: round(v, 3) for k, v in EV.items()})
with open(f"{FD}/timeline.js", "w") as f:
    f.write("// Generated by sound.py: narration line times, story beats and word captions.\n")
    f.write(f"export const DURATION = {DUR};\nexport const LINES = {json.dumps(lines)};\nexport const BEATS = {json.dumps(beats)};\n")
    f.write(f"export const CAPTIONS = {json.dumps(caps)};\n")
print("events", {k: round(v, 2) for k, v in EV.items()})
E_ = beats
if "--timeline" in sys.argv:            # only write timeline.js (quick, before the voice or the mix is ready)
    sys.exit()

# ---------------- score: snow village in A minor, Japanese scale (plucked koto, bamboo flute, war drums, a low choir for the Mask Master) ----------------
music = np.zeros(N, np.float32)
CALM, CALM2 = [45, 52, 57, 60, 64], [41, 48, 57, 60, 64]
OMEN, VILL, SAD, MYST = [33, 40, 45, 46, 52], [33, 45, 48, 51, 57], [41, 53, 57, 60, 65], [40, 47, 52, 53, 59]
TENSE, HERO, HERO2, HOME = [45, 52, 53, 57], [45, 52, 57, 60, 64, 69], [41, 53, 57, 60, 65, 69], [48, 55, 60, 64, 67, 71]
cues = [(0, E_["frog"], HERO, .12, 2300), (E_["frog"], E_["oni"], HERO2, .12, 2300), (E_["oni"], E_["rule"], HERO, .13, 2500), (E_["rule"], E_["mika"], OMEN, .13, 1200), (E_["mika"], E_["longer"], HOME, .11, 2000), (E_["longer"], E_["tonight"], SAD, .11, 1400), (E_["tonight"], E_["reach"], CALM, .11, 1700),
        (E_["reach"], E_["all"], MYST, .12, 1300), (E_["all"], E_["silent"], OMEN, .14, 1500), (E_["silent"], E_["did"], CALM2, .09, 1200), (E_["did"], E_["laughed"], HOME, .12, 2400), (E_["onlym"], E_["night"], OMEN, .13, 900), (E_["night"], E_["broke"], MYST, .09, 1000), (E_["broke"], E_["scream"], OMEN, .11, 1100), (E_["scream"], E_["ran"], VILL, .15, 1700),
        (E_["ran"], E_["something"], TENSE, .14, 2400), (E_["something"], E_["back"], HERO2, .13, 2500), (E_["opened"], E_["trapped"], HOME, .11, 2100), (E_["trapped"], E_["fist"], OMEN, .12, 1200), (E_["fist"], E_["butnow"], VILL, .15, 1700), (E_["butnow"], E_["sky"], HERO, .14, 2900), (E_["sky"], E_["bell"], VILL, .14, 1700), (E_["bell"], E_["clack3"], HERO2, .14, 2700), (E_["clack3"], E_["clap"], HERO, .15, 3000),
        (E_["clap"], E_["doyou"], OMEN, .10, 700), (E_["doyou"], E_["got"], VILL, .13, 1000), (E_["got"], E_["openedit"], MYST, .13, 1500), (E_["openedit"], E_["raise"], VILL, .14, 1200), (E_["raise"], E_["three"], TENSE, .13, 1300), (E_["three"], E_["street"], VILL, .14, 1200), (E_["street"], E_["silence"], SAD, .10, 900),
        (E_["here"], E_["rule2"], HOME, .09, 1500), (E_["rule2"], E_["other"], HERO2, .11, 1900), (E_["other"], E_["puton"], HERO, .13, 2500), (E_["puton"], E_["storm"], HERO2, .14, 2900), (E_["storm"], E_["allover"], HERO, .16, 3200), (E_["allover"], E_["cake"], HOME, .12, 2500), (E_["cake"], E_["wall"], HOME, .12, 2400), (E_["wall"], E_["butit"], CALM2, .10, 1200), (E_["butit"], DUR, OMEN, .13, 1000)]
for t0, t1, ns, amp, cut in cues:
    place(music, pad(ns, max(0.5, t1 - t0), amp, cut), t0)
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
A5 = [57, 64, 65, 69, 71, 72, 76, 77]                                                       # A B C E F: the scale of the village
for a0, a1, arp, step, g in ((0.03, E_["rule"], [69, 76, 72, 77, 76, 72, 71, 64], .16, .06), (E_["mika"], E_["longer"], [72, 76, 79, 84, 79, 76], .24, .055), (E_["longer"], E_["tonight"], [69, 65, 64, 60], .36, .05), (E_["tonight"], E_["whisp"], [57, 64, 69, 71, 72, 71], .22, .05), (E_["silent"], E_["did"], [76, 77, 76, 71], .42, .05), (E_["did"], E_["onlym"], [72, 76, 79, 84, 79, 76], .15, .06),
                             (E_["night"], E_["tapA"] - .2, [64, 65, 71, 65], .4, .045), (E_["ran"], E_["something"], [69, 71, 72, 76, 77, 76, 72, 71], .11, .058), (E_["suck"], E_["no1"], [69, 72, 76, 81, 76, 72], .12, .055), (E_["opened"], E_["trapped"], [72, 76, 79, 84, 79, 76], .26, .055), (E_["butnow"], E_["sky"], [69, 76, 77, 81, 84, 81, 77, 76], .11, .058), (E_["bell"], E_["clack3"], [65, 69, 72, 77, 72, 69], .14, .055), (E_["clack3"], E_["clap"], [69, 76, 81, 84, 88, 84, 81, 76], .12, .06),
                             (E_["got"], E_["openedit"], [64, 65, 71, 76, 71, 65], .2, .055), (E_["here"], E_["rule2"], [76, 79, 84], .3, .06), (E_["rule2"], E_["other"], [65, 69, 72, 77], .22, .055), (E_["other"], E_["puton"], [69, 72, 76, 81, 76, 72], .14, .055), (E_["puton"], E_["allover"], [69, 76, 81, 84, 88, 84, 81, 76], .1, .055), (E_["allover"], E_["wall"], [72, 76, 79, 84, 88, 84, 79, 76], .19, .058), (E_["wall"], E_["butit"], [64, 71, 72, 71], .36, .05)):
    tt0, k = a0, 0
    while tt0 < a1:
        place(music, harp(note(arp[k % len(arp)]), g), tt0); k += 1; tt0 += step
for a0, seq, g in ((0.05, [(76, .5), (77, .25), (76, .35), (72, .9)], .05), (E_["mika"], [(79, .8), (76, .6), (84, 1.4)], .05), (E_["longer"], [(77, .8), (76, .5), (72, 1.4)], .05), (E_["silent"], [(76, .8), (77, .5), (71, 1.5)], .045), (E_["did"], [(84, .3), (88, .3), (84, .9)], .05), (E_["opened"], [(84, .8), (79, .6), (88, 1.4)], .052),
                   (E_["street"], [(76, .9), (72, .7), (71, 1.0)], .045), (E_["here"], [(84, 1.4)], .055), (E_["other"], [(76, .5), (81, .5), (84, 1.6)], .055), (E_["allover"], [(79, .7), (84, .7), (88, 1.8)], .055), (E_["people"], [(84, .6), (79, .6), (84, 1.4)], .05), (E_["cake"], [(84, .3), (88, .3), (91, .3), (88, .9)], .05), (E_["wall"], [(76, 1.0), (77, .8), (71, 1.6)], .045)):
    x = a0
    for m, ln in seq: place(music, flute(m, ln + .15, g), x); x += ln
for a0, seq, g in ((E_["frog"], [(57, .7), (64, .7)], .06), (E_["oni"], [(57, .5), (60, .5), (64, .5), (69, 1.4)], .07), (E_["bring"], [(45, .7), (48, .7), (51, .9)], .08), (E_["butnow"], [(64, .5), (69, .5), (72, .5), (76, 1.4)], .07), (E_["clack2"], [(69, .5), (76, 1.2)], .075), (E_["bell"], [(60, .7), (65, .7), (69, .7), (72, 1.2)], .07), (E_["cfox"], [(69, .45), (72, .45), (76, .45), (81, 1.3)], .085), (E_["doyou"], [(45, 1.0), (46, 1.0), (45, 1.3)], .08), (E_["prison"], [(52, .7), (53, .7), (52, 1.2)], .07),
                   (E_["three"], [(45, .9), (48, .9), (51, 1.6)], .08), (E_["mine2"], [(64, .5), (69, .5), (72, 1.2)], .065), (E_["puton"], [(69, .5), (76, .9)], .08), (E_["storm"], [(76, .45), (81, .45), (84, .45), (88, 1.3)], .085), (E_["butit"], [(45, .9), (46, 1.6)], .07)):
    x = a0
    for m, ln in seq: place(music, horn(m, ln + .25, g), x); place(music, horn(m - 12, ln + .25, g * .6), x); x += ln
for ns, a, b, g in (([45, 52, 57, 60], 0.0, E_["frog"], .4), ([33, 40, 45], E_["rule"], E_["mika"], .5), ([40, 46, 52], E_["whisp"], E_["oni2"], .45), ([40, 46, 52, 53], E_["pick2"], E_["silent"], .6), ([33, 40, 46], E_["onlym"], E_["night"], .5), ([33, 40, 45, 51], E_["scream"], E_["ran"], .65), ([45, 52, 57, 60], E_["clack1"], E_["no1"], .5), ([33, 45, 48, 51], E_["fist"], E_["butnow"], .6), ([45, 52, 57, 64], E_["clack2"], E_["sky"], .5), ([33, 45, 46, 52], E_["sky"], E_["bell"], .55), ([45, 57, 60, 64, 69], E_["clack3"], E_["clap"], .65),
                    ([33, 40, 45, 46], E_["hatoff"], E_["got"], .6), ([40, 47, 52, 53], E_["got"], E_["openedit"], .5), ([33, 40, 45, 51], E_["openedit"], E_["raise"], .65), ([40, 46, 52], E_["pickme"], E_["three"], .6), ([33, 40, 45, 51], E_["three"], E_["street"], .6), ([45, 52, 57, 60, 64], E_["puton"], E_["storm"], .55), ([45, 57, 60, 64, 69, 72], E_["storm"], E_["allover"], .85), ([48, 55, 60, 64, 67], E_["allover"], E_["cake"], .5), ([33, 40, 46], E_["butit"], DUR, .5)):
    choir(ns, a, b - a, g * .3)
for t0, t1, bpm, g, pat in ((0.0, E_["frog"], 126, .26, "x.ox"), (E_["frog"], E_["rule"], 150, .27, "x.oox.oo"), (E_["rule"], E_["mika"], 70, .34, "x..."), (E_["longer"], E_["tonight"], 76, .2, "x..."), (E_["reach"], E_["silent"], 92, .26, "x.o."), (E_["did"], E_["laughed"], 132, .2, "x.oo"), (E_["scream"], E_["ran"], 150, .3, "xoxx"), (E_["ran"], E_["something"], 172, .3, "xoxxoxxo"), (E_["something"], E_["back"], 138, .25, "x.ox"), (E_["trapped"], E_["fist"], 84, .26, "x.x."),
                            (E_["fist"], E_["butnow"], 132, .33, "x.xx"), (E_["butnow"], E_["sky"], 176, .3, "xoxxoxxo"), (E_["sky"], E_["bell"], 138, .3, "xoxx"), (E_["bell"], E_["clack3"], 120, .33, "x.xo"), (E_["clack3"], E_["clap"], 152, .33, "x.x.xoxx"), (E_["doyou"], E_["got"], 66, .34, "x..."), (E_["got"], E_["openedit"], 112, .25, "x.xo"), (E_["openedit"], E_["raise"], 72, .34, "x.x."), (E_["raise"], E_["three"], 126, .26, "xoxx"), (E_["three"], E_["street"], 78, .34, "x.x."),
                            (E_["rule2"], E_["other"], 104, .2, "x..o"), (E_["other"], E_["puton"], 132, .25, "x.oox.oo"), (E_["puton"], E_["storm"], 160, .3, "xoxxoxxo"), (E_["storm"], E_["allover"], 168, .36, "xoxxoxxo"), (E_["allover"], E_["people"], 100, .2, "x..o"), (E_["cake"], E_["wall"], 116, .16, "x.o."), (E_["butit"], DUR - .5, 60, .3, "x...")):
    tt0, k = t0, 0
    while tt0 < t1:
        c = pat[k % len(pat)]
        if c != ".": taiko(tt0, g if c == "x" else g * .6, c == "o")
        k += 1; tt0 += 30 / bpm
RISE = [(E_[k] - ln, E_[k]) for k, ln in (("rule", 1.0), ("pick3", 1.2), ("scream", 1.0), ("clack1", 1.0), ("fist", 1.2), ("clack2", 1.0), ("sky", .9), ("clack3", 1.2), ("prison", 1.0), ("puton", .9), ("storm", 1.4), ("last", 1.0))]
for t0, t1 in RISE:
    n = int(max(.2, t1 - t0) * SR); tt = np.linspace(0, 1, n)
    place(music, (lp(rng.standard_normal(n), 3500) * tt ** 3 * .08 + np.sin(2 * np.pi * np.cumsum(180 + 620 * tt ** 2) / SR) * tt ** 2 * .04).astype(np.float32), t0)
for k in (E_["rule"], E_["scream"], E_["clack1"], E_["fist"], E_["clack2"], E_["clack3"], E_["prison"], E_["puton"], E_["storm"], E_["last"]):
    i = int((k - 0.14) * SR); music[i:i + int(0.14 * SR)] *= np.linspace(1, 0.05, int(0.14 * SR))
_tt = np.arange(N) / SR
_q = [(0, 1), (E_["tapA"] - .25, 1), (E_["tapA"] - .1, .12), (E_["inside"], .12), (E_["inside"] + .3, 1), (E_["clap"] - .1, 1), (E_["clap"] + .05, .15), (E_["hatoff"] + .5, .15), (E_["hatoff"] + .8, 1), (E_["silence"] - .4, 1), (E_["silence"], .0), (E_["here"] - .05, .0), (E_["here"] + .2, 1), (DUR, 1)]
music *= np.interp(_tt, [a for a, _ in _q], [b for _, b in _q]).astype(np.float32)
i = int((DUR - .9) * SR); music[i:] *= np.linspace(1, 0, N - i).clip(0, 1)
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
# the hook and the four masks
place(sfx, boom(.9, 70, 26, 2.2), .02); growl(.1, 1.6, .22, 48); rattle(.05, 1.4, .12); wind(0, 4, .07); shimmer(E_["gets"], 1.4, .35, 30); magic(E_["gets"], .05)
whoosh(sfx, E_["frog"] + .25, .5); splash(sfx, E_["frog"] + .1, .12, .5); thump(E_["frog"] + .12, .6); wind(E_["frog"] + .2, 1.1, .12); pop(E_["frog"] + .05, .08)
whoosh(sfx, E_["fox"] + .3, .55); whoosh(sfx, E_["fox"] + .6, .5); whoosh(sfx, E_["fox"] + .9, .5); blade(E_["fox"] + .1, .09); snowstep(E_["fox"], E_["oni"], .07, .16)
stomp(E_["oni"] + .1, 1.0); rumble(sfx, E_["oni"] + .1, 1.5, .5); creak(sfx, E_["oni"] + .3, .14); wood_crash(sfx, E_["oni"] + .35, .4); growl(E_["oni"] + .3, 1.0, .25, 60)
roar(sfx, E_["dragon"] + .1, 1.2, .36, 170, 80); fireball(sfx, E_["fire"], .4); fire(sfx, E_["fire"], 1.4, .4)
# joke: the birthday party
pop(E_["bday"], .09); fireball(sfx, E_["bday"] + .42, .34); fire(sfx, E_["bday"] + .42, .7, .3); thump(E_["bday"] + 1.0, .6); wind(E_["bday"] + 1.0, .9, .1)
place(sfx, boom(.8, 60, 26, 2), E_["rule"]); tok(E_["rule"], .4, 600); clang(sfx, E_["never"], .12); place(sfx, boom(.7, 60, 26, 2), E_["never"]); heart(E_["never"] + .5, .25)
# Mika
birds(E_["used"], 2.4, .02); shimmer(E_["mika"], 1.2, .25, 20); 
for k in ("tap1", "tap2", "tapC", "tapC2", "tapD", "tapD2"): tok(E_[k] + .02, .62 if k[3] == "C" else .5, 880)
wind(E_["longer"], 3.8, .09); snowstep(E_["longer"], E_["now"], .42, .18); whoosh(sfx, E_["now"] + .1, .25); heart(E_["now"] + .4, .26)
templebell(E_["tonight"], .22); crowd(sfx, E_["tonight"], 1.6, .1); snowstep(E_["tonight"], E_["whisp"], .38, .2)
# pick me
for k in ("pick1", "pick2", "pick3", "pick4", "pick5"): whisper(sfx, E_[k] - .1, .9, .2); whisper(sfx, E_[k] + .02, .7, .14); place(sfx, boom(.35, 70, 40, .8), E_[k])
rattle(E_["pick1"], .8, .12, 14); rattle(E_["pick2"], .8, .14, 16); rattle(E_["all"], E_["silent"] - E_["all"] - .1, .26, 40); rumble(sfx, E_["all"], E_["silent"] - E_["all"], .25)
ting(sfx, E_["plain"], .12); wind(E_["silent"], 3.2, .05); tok(E_["did"] + .15, .4, 700); magic(E_["did"], .05); shimmer(E_["did"], 1, .4, 26)
clang(sfx, E_["plate"] + .42, .1); ting(sfx, E_["plate"] + .42, .1); wind(E_["laughed"], 1.2, .1); crickets(E_["laughed"] + .1, 5)
place(sfx, boom(.6, 52, 26, 2.2), E_["onlym"]); wind(E_["onlym"], 1.6, .1)
# the night
hoot(E_["night"] + .3, .05); wind(E_["night"], 3, .05); creak(sfx, E_["from"], .1); tok(E_["tapA"], .42, 620); tok(E_["tapB"], .42, 620); tok(E_["inside"] + .5, .3, 620); tok(E_["inside"] + .75, .3, 620); heart(E_["inside"] + .3, .28)
steps(sfx, E_["broke"], E_["broke"] + .8, .3, .12); creak(sfx, E_["held"] + .1, .16); creak(sfx, E_["held"] + .7, .16); crackle(E_["held"] + .2, .9, .08); creak(sfx, E_["lifted"] + .2, .12); heart(E_["asleep"], .24); heart(E_["asleep"] + .8, .28); place(sfx, boom(.9, 70, 28, 2), E_["awake"] + .3); ting(sfx, E_["awake"] + .3, .12)
screech(E_["scream"] + .1, .24, 1.0); screech(E_["scream"] + .15, .16, .9); place(sfx, boom(.8, 90, 30, 1.6), E_["scream"]); rattle(E_["outside"], .5, .12); 
for k in range(9): tok(E_["turned"] + k * .035, .4, rng.uniform(500, 900))
place(sfx, boom(.9, 60, 26, 2), E_["turned"]); place(sfx, boom(1, 56, 22, 2.6), E_["bring"]); growl(E_["bring"] + 1.2, 1.0, .25, 46)
# the chase, clack one
wind(E_["ran"], 4.2, .14); snowstep(E_["ran"], E_["jumped"], .13, .3); snowstep(E_["outrun"], E_["jumped"], .08, .2); whoosh(sfx, E_["ran"] + 1.0, .4); whoosh(sfx, E_["outrun"] + .4, .5); whoosh(sfx, E_["jumped"] + .3, .6); screech(E_["jumped"] + .1, .1, .6); clack(E_["clack1"], .9)
suckin(E_["ninja"], E_["no1"] - E_["ninja"] + .2, .26); wind(E_["something"], 4, .12); shimmer(E_["ninja"], 1.8, .35, 30); screech(E_["no1"] + .1, .12, 1.2); suckin(E_["notin"], .85, .3); magic(E_["back"], .06, 400, 1500, .5); ting(sfx, E_["back"], .1); tok(E_["back"] + .25, .3, 500)
shimmer(E_["opened"], 1.8, .4, 34); bell(sfx, E_["real"], .08); heart(E_["trapped"], .3); heart(E_["trapped"] + .9, .3); whisper(sfx, E_["trapped"], 3.0, .12); rattle(E_["steal"], 1.0, .1)
# the oni
wood_crash(sfx, E_["fist"] + .55, 1.0); wood_crash(sfx, E_["fist"] + .7, .8); place(sfx, boom(1.2, 60, 22, 2.6), E_["fist"] + .55); clatter(sfx, E_["fist"] + .7, 34, .5, .22); roar(sfx, E_["theoni"], 1.5, .5, 120, 46); stomp(E_["theoni"], 1.0)
magic(E_["butnow"], .06); beamsnd(E_["fast"] - .3, 1.0, .06); whoosh(sfx, E_["fast"] + .2, .6); snowstep(E_["fast"], E_["clack2"], .07, .26); whoosh(sfx, E_["arm"] + .5, .5); clack(E_["clack2"], 1.0); suckin(E_["nowoni"] - .2, 1.0, .3); stomp(E_["nowoni"] + 1.0, 1.0)
# the dragon and the bell
fireball(sfx, E_["sky"] + .1, .5); roar(sfx, E_["sky"] + .2, 1.6, .4, 180, 80); fire(sfx, E_["sky"], E_["clack3"] - E_["sky"], .34); flap(E_["burning"], 1.8, 2.4, .32); wood_crash(sfx, E_["burning"] + .5, .5); scream(E_["burning"], 1.2, .2)
wood_crash(sfx, E_["bell"] + .5, .9); creak(sfx, E_["bell"] + .2, .18); templebell(E_["bell"] + .55, .5); rumble(sfx, E_["bell"] + .4, 1.4, .4); heavy(E_["walked"] + .1, E_["clack3"] - .3, .52, .7); templebell(E_["walked"] + .1, .18); hiss(sfx, E_["walked"], 1.8, .18); fire(sfx, E_["walked"], 1.9, .5)
clack(E_["clack3"], 1.0); suckin(E_["clack3"] + .1, E_["cfox"] - E_["clack3"] - .05, .3)
for k, f in (("cfox", 1.0), ("coni", .8), ("cdragon", .7)): place(sfx, boom(.9, 110 * f, 32, 1.4), E_[k]); magic(E_[k], .06, 300 * f, 1600 * f, .5); shimmer(E_[k], .8, .3, 16)
place(sfx, boom(1.1, 85, 28, 2.4), E_["mine"]); lightning_hit(E_["mine"], .4)
# the Mask Master
for k in range(5): clap_(E_["clap"] + .1 + k * .42, .34)
whoosh(sfx, E_["hatoff"] + .35, .3); place(sfx, boom(1.1, 56, 22, 3), E_["hatoff"] + .5); rumble(sfx, E_["doyou"], 2.8, .4); wind(E_["doyou"], 3.4, .12); heart(E_["got"], .32); heart(E_["notback"] + .5, .34); place(sfx, boom(.9, 70, 26, 2.2), E_["prison"]); bars(E_["prison"], .3); suckin(E_["allout"], .9, .16); screech(E_["allout"] + .3, .06, 1.0)
creak(sfx, E_["openedit"] + .8, .14); wind(E_["openedit"], 1.8, .12); clang(sfx, E_["never2"] + .5, .3); clang(sfx, E_["never2"] + 1.1, .32); tok(E_["hung"] + .6, .5, 600); laughs(E_["hung"] + 1.4, 1.0, .1); growl(E_["hung"] + 2.4, 1.0, .25, 46)
whoosh(sfx, E_["raise"] + .3, .3); creak(sfx, E_["butmy"], .14); thump(E_["butmy"] + .3, .6); whisper(sfx, E_["pickme"] - .1, 2.4, .26); place(sfx, boom(.8, 50, 26, 2.2), E_["inhead"]); heart(E_["inhead"] + .6, .34); rumble(sfx, E_["three"], 5.4, .26); whisper(sfx, E_["three"], 5.6, .16); crackle(E_["soon"], 2.6, .1)
heart(E_["street"], .3); heart(E_["street"] + 1.0, .26); heart(E_["myname"] + .2, .2); heart(E_["myname"] + 1.2, .12); crackle(E_["street"], 2.2, .06); shimmer(E_["here"], 2.0, .5, 44); place(sfx, boom(.6, 85, 34, 2), E_["here"])
# off, and onto him
heart(E_["never3"], .3); magic(E_["why"], .05); creak(sfx, E_["other"] + .5, .12); shimmer(E_["took"], 1.4, .5, 44); place(sfx, boom(.7, 90, 34, 2), E_["took"] + .3); whoosh(sfx, E_["puton"] + .2, .5); clack(E_["puton"] + .5, 1.0); lightning_hit(E_["puton"] + .55, .5)
suckin(E_["nono"], E_["allover"] - E_["nono"] - .35, .4); rumble(sfx, E_["nono"], E_["allover"] - E_["nono"], .5); wind(E_["nono"], E_["allover"] - E_["nono"], .26); roar(sfx, E_["storm"] - .2, 1.7, .4, 110, 260); screech(E_["storm"], .1, 1.3); screech(E_["storm"] + .4, .09, 1.1)
place(sfx, boom(1.3, 90, 24, 3), E_["stormend"] - .2); ting(sfx, E_["stormend"] - .15, .16)
clatter(sfx, E_["allover"] + .5, 60, .5, .2)
for k in range(24): tok(E_["allover"] + .3 + rng.random() * 1.4, .3, rng.uniform(500, 1300))
# jokes: mom and her roof, the dragon with a match
clatter(sfx, E_["momroof"] + .1, 6, .25, .12); tok(E_["momroof"] + 1.05, .45, 500); clang(sfx, E_["momroof"] + 1.08, .05)
pop(E_["drinv"], .09); place(sfx, noise_burst(.35, 3200, 9, .16), E_["lights"] - .05); shimmer(E_["lights"] + .3, 1.2, .35, 26); cheer(sfx, E_["lights"] + .5, 1.2, .2)
crowd(sfx, E_["people"], 2.4, .12); shimmer(E_["people"], 1.8, .4, 34); snowstep(E_["people"] + .8, E_["cake"], .2, .24); cheer(sfx, E_["cake"], 2.4, .3); birds(E_["cake"], 4.5, .03); pop(E_["justget"], .09); pop(E_["justget"] + .2, .09); shimmer(E_["tapD"], 1.2, .35, 26); laughs(E_["tapD2"] + .2, .8, .08)
wind(E_["wall"], DUR - E_["wall"], .08); snowstep(E_["wall"], E_["nobody2"], .45, .1); tok(E_["nobody2"] + .8, .3, 520); heart(E_["butit"], .3); heart(E_["butit"] + .85, .34); creak(sfx, E_["butit"] + .7, .12); whisper(sfx, E_["last"] - .1, 1.2, .34); place(sfx, boom(1.0, 60, 24, 2.4), E_["last"]); ting(sfx, E_["last"], .1)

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

