"""Timeline + soundtrack for "The Lighthouse at the End of the World" (film-specific: copy and edit this for each new film).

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
SEQ = [("P", 0.6, 0), ("L", 1, 0.42), ("L", 2, 0.2), ("L", 3, 0.2), ("L", 4, 0.2), ("L", 5, 0.28), ("L", 6, 0.2), ("L", 7, 0.2), ("L", 8, 0.2), ("L", 9, 0.2), ("L", 10, 0.35), ("L", 11, 0.2), ("L", 12, 0.2), ("L", 13, 0.2), ("L", 14, 0.42), ("L", 15, 0.24), ("L", 16, 0.2), ("L", 17, 0.35), ("L", 18, 0.2), ("L", 19, 0.2), ("L", 20, 0.2), ("L", 21, 0.2), ("L", 22, 0.2), ("L", 23, 0.2), ("L", 24, 0.35), ("L", 25, 0.2), ("L", 26, 0.2), ("L", 27, 0.2), ("L", 28, 0.2), ("L", 29, 0.49), ("L", 30, 0.2), ("L", 31, 0.2), ("L", 32, 0.28), ("L", 33, 0.2), ("L", 34, 0.2), ("L", 35, 0.2), ("L", 36, 0.2), ("L", 37, 0.28), ("L", 38, 0.2), ("L", 39, 0.24), ("L", 40, 0.2), ("L", 41, 0.2), ("L", 42, 0.2), ("L", 43, 0.24), ("L", 44, 0.32), ("L", 45, 0.2), ("L", 46, 0.2), ("L", 47, 0.2), ("L", 48, 0.32), ("L", 49, 0.28), ("L", 50, 0.32), ("L", 51, 0.84), ("B", "card", 0), ("P", 3.2, 0)]

R_, Y_, C_, G_, P_, O_, K_ = "#ff4a3d", "#ffd23f", "#7fe9ff", "#4dff7a", "#ff8ad8", "#ff9a3c", "#b9a6ff"
COLORS = {1: {"light": Y_, "out": R_}, 2: {"keeper": Y_, "lighthouse": Y_, "world": C_}, 3: {"key": O_, "rule": Y_, "paper": Y_},
  4: {"light": Y_, "burning": O_, "water": C_}, 5: {"black": K_, "boat": K_}, 6: {"lighthouse": Y_, "rock": O_, "glowing": C_, "ocean": C_},
  7: {"blue": C_, "green": G_, "silver": C_, "fish": C_, "shooting": Y_, "stars": Y_}, 8: {"jellyfish": P_, "pink": P_, "gold": Y_, "lanterns": Y_},
  9: {"lamp": Y_, "golden": Y_, "beam": Y_, "waves": C_}, 10: {"beautiful": G_}, 11: {"third": R_, "storm": R_}, 12: {"purple": K_, "waves": C_, "higher": R_},
  13: {"lightning": C_, "lamp": Y_, "shattered": R_, "thousand": R_}, 14: {"light": Y_, "out": R_}, 15: {"darkness": K_, "black": K_, "fish": C_, "jellyfish": P_, "gone": R_},
  16: {"shadows": K_, "white": C_, "eyes": C_, "hundreds": R_, "waves": C_}, 17: {"lighthouse": Y_, "turned": R_}, 18: {"spare": Y_, "lamp": Y_, "three": O_, "hundred": O_, "steps": O_},
  19: {"lantern": Y_, "ran": G_}, 20: {"shadows": K_, "climbing": R_, "faster": R_}, 21: {"one": O_, "hundred": O_, "fingers": K_, "tapped": R_, "glass": C_},
  22: {"two": O_, "hundred": O_, "cracked": R_, "wind": C_, "screamed": R_}, 23: {"hatch": O_, "slammed": R_, "spare": Y_, "lamp": Y_},
  24: {"perfect": G_, "brand": G_, "new": G_, "fuel": O_, "empty": R_}, 25: {"one": Y_, "light": Y_}, 26: {"sunken": C_, "ship": C_, "glowing": C_, "sea": C_, "crystal": C_, "shining": Y_},
  27: {"rowboat": O_, "storm": R_}, 28: {"shadows": K_, "attack": R_, "watched": K_}, 29: {"deep": C_, "breath": C_, "dove": C_},
  30: {"dark": K_, "coral": P_, "crystal": C_, "sun": Y_}, 31: {"giant": R_, "eel": R_, "jaws": R_, "snapping": R_}, 32: {"life": R_, "nose": O_, "surface": C_, "crystal": C_},
  33: {"shadow": K_, "sitting": K_}, 34: {"screamed": R_, "pointed": Y_, "behind": R_}, 35: {"huge": R_, "black": K_, "ship": K_, "darkness": K_, "storm": R_},
  36: {"lantern": Y_, "stolen": R_, "light": Y_, "old": R_, "keeper": R_}, 38: {"monsters": R_, "sea": C_, "creatures": C_, "fish": C_, "jellyfish": P_, "stolen": R_, "light": Y_},
  39: {"attack": R_, "running": G_, "help": Y_}, 40: {"black": K_, "ship": K_, "cannons": R_, "darkness": K_}, 41: {"three": O_, "hundred": O_, "burning": O_},
  42: {"crystal": C_, "lamp": Y_, "key": O_}, 44: {"exploded": Y_, "light": Y_, "brighter": Y_}, 45: {"golden": Y_, "beam": Y_, "black": K_, "ship": K_, "sails": K_, "burned": O_, "smoke": K_},
  46: {"lantern": Y_, "cracked": R_, "stolen": R_, "light": Y_, "pouring": Y_}, 47: {"blue": C_, "green": G_, "pink": P_, "gold": Y_},
  48: {"thousands": Y_, "fish": C_, "jellyfish": P_, "glowing": Y_, "fireworks": O_}, 49: {"sank": R_, "nobody": C_}, 50: {"keeper": Y_, "rule": Y_},
  51: {"light": Y_, "guide": G_, "home": Y_}}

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
EV = {"hook": L0(1), "out1": W(1, "out", 1), "ago": L0(2), "hand": L0(3), "key": W(3, "key"), "paper": W(3, "paper"), "rule": L0(4),
      "climbed": W(5, "climbed"), "rowed": W(5, "rowed"), "stood": L0(6), "night": L0(7), "fish": W(7, "schools"), "jelly": L0(8), "beam": L0(9),
      "spun": W(9, "spun"), "beaut": L0(10), "storm": L0(11), "came": W(11, "storm"), "purple": L0(12), "waves": W(12, "waves"),
      "bolt": L0(13), "hitL": W(13, "hit"), "shatter": W(13, "shattered"), "out": L0(14), "darkO": L0(15), "black": W(15, "black"),
      "gone": W(15, "gone"), "rose": L0(16), "shadows": W(16, "shadows"), "hundreds": W(16, "hundreds"), "turned": W(17, "turned"),
      "spare": L0(18), "grab": L0(19), "ran": W(19, "ran"), "climb": L0(20), "faster": W(20, "faster"), "s100": L0(21), "tap": W(21, "tapped"),
      "s200": L0(22), "crack": W(22, "cracked"), "wind": W(22, "wind"), "top": L0(23), "slam": W(23, "slammed"), "pulled": W(23, "pulled"),
      "perfect": L0(24), "empty": W(24, "fuel"), "other": L0(25), "sunken": L0(26), "glowC": W(26, "in"), "row": L0(27), "follow": L0(28),
      "watched": W(28, "watched"), "breath": L0(29), "dove": W(29, "dove"), "down": L0(30), "inside": W(30, "inside"), "grabC": L0(31),
      "eel": W(31, "and"), "swam": L0(32), "kick": W(32, "kicked"), "shot": W(32, "shot"), "surface": W(32, "gasping"), "back": L0(33),
      "sitting": W(33, "shadow"), "scream": L0(34), "pointed": W(34, "pointed"), "behind": W(34, "behind"), "ship": L0(35),
      "sails": W(35, "its"), "front": L0(36), "lanternK": W(36, "holding"), "keeperR": W(36, "was"), "villain": L0(37), "creatures": L0(38),
      "stolen": W(38, "he"), "help": L0(39), "running": W(39, "theyd"), "chase": L0(40), "cannons": W(40, "cannons"), "steps": L0(41),
      "push": L0(42), "turnK": W(42, "turned"), "nostop": L0(43), "explode": L0(44), "brighter": W(44, "brighter"), "sweep": L0(45),
      "hitS": W(45, "hit"), "burn": W(45, "burned"), "lantC": L0(46), "crackL": W(46, "cracked"), "pour": W(46, "pouring"), "lit": L0(47),
      "blue": W(47, "blue"), "green": W(47, "green"), "pink": W(47, "pink"), "gold": W(47, "gold"), "thousands": L0(48), "sank": L0(49),
      "nobody": W(49, "nobody"), "still": L0(50), "guide": L0(51), "home": W(51, "home"), "end": L1(51) + 1.2}
beats.update({k: round(v, 3) for k, v in EV.items()})
with open(f"{FD}/timeline.js", "w") as f:
    f.write("// Generated by sound.py: narration line times, story beats and word captions.\n")
    f.write(f"export const DURATION = {DUR};\nexport const LINES = {json.dumps(lines)};\nexport const BEATS = {json.dumps(beats)};\n")
    f.write(f"export const CAPTIONS = {json.dumps(caps)};\n")
print("events", {k: round(v, 2) for k, v in EV.items()})
E_ = beats

# ---------------- score ----------------
music = np.zeros(N, np.float32)
WONDER, WONDER2 = [41, 53, 57, 60, 64, 69], [45, 52, 57, 60, 64, 67]
MYST, MYST2 = [38, 50, 53, 57, 62], [36, 48, 51, 55, 58]
OMEN, OMEN2 = [33, 45, 48, 51, 54], [34, 46, 49, 53, 58]
TENSE, RUN = [38, 45, 50, 53], [40, 47, 52, 55, 59]
DEEP = [31, 43, 46, 50, 55]
VILL = [37, 44, 49, 52, 55]
SAD = [38, 50, 53, 57, 60]
HERO, HERO2, HERO3 = [36, 48, 55, 60, 64, 67], [41, 53, 57, 60, 65, 69], [43, 55, 59, 62, 67, 71]
HOME = [41, 53, 57, 60, 65, 72]
cues = [(0, E_["ago"], OMEN, .08, 900), (E_["ago"], E_["night"], MYST2, .07, 1300), (E_["night"], E_["beaut"], WONDER, .08, 2000),
        (E_["beaut"], E_["storm"], WONDER2, .08, 2200), (E_["storm"], E_["out"], TENSE, .1, 900), (E_["out"], E_["spare"], OMEN2, .1, 700),
        (E_["spare"], E_["top"], RUN, .1, 1500), (E_["top"], E_["sunken"], SAD, .08, 1100), (E_["sunken"], E_["dove"], MYST, .08, 1400),
        (E_["dove"], E_["grabC"], DEEP, .09, 700), (E_["grabC"], E_["back"], RUN, .11, 1700), (E_["back"], E_["ship"], MYST2, .08, 1000),
        (E_["ship"], E_["creatures"], VILL, .11, 900), (E_["creatures"], E_["chase"], SAD, .09, 1400), (E_["chase"], E_["explode"], RUN, .12, 1800),
        (E_["explode"], E_["lit"], HERO, .1, 2400), (E_["lit"], E_["sank"], HERO2, .1, 2800), (E_["sank"], E_["guide"], HERO3, .09, 2400),
        (E_["guide"], DUR, HOME, .1, 2600)]
for t0, t1, ns, amp, cut in cues:
    place(music, pad(ns, max(0.5, t1 - t0), amp, cut), t0)
def plink(f, g):
    n = int(1.6 * SR); tt = np.arange(n) / SR; e = np.exp(-tt * 3.2) * np.minimum(1, np.arange(n) / (0.004 * SR))
    return ((np.sin(2 * np.pi * f * tt) + 0.35 * np.sin(2 * np.pi * f * 2.01 * tt) * np.exp(-tt * 3)) * e * g).astype(np.float32)
for a0, a1, arp, step, g in ((E_["night"], E_["storm"] - .3, [77, 81, 84, 89, 84, 81, 79, 84], 0.3, .045), (E_["sunken"], E_["dove"], [62, 69, 74, 77, 74, 69], 0.38, .035),
                             (E_["front"], E_["villain"], [61, 64, 68, 73], 0.45, .03), (E_["lit"], E_["sank"], [72, 76, 79, 84, 88, 84, 79, 76], 0.2, .05),
                             (E_["guide"], E_["end"], [77, 81, 84, 89, 84, 81], 0.32, .04)):
    tt0, k = a0, 0
    while tt0 < a1:
        place(music, plink(note(arp[k % len(arp)]), g), tt0); k += 1; tt0 += step
for t0, t1, bpm, g in ((E_["storm"], E_["bolt"], 100, .08), (E_["spare"], E_["top"], 140, .11), (E_["grabC"], E_["back"], 144, .12),
                       (E_["ship"], E_["villain"], 80, .1), (E_["chase"], E_["explode"] - .3, 150, .13)):
    tt0 = t0
    while tt0 < t1:
        place(music, boom(g, 60, 40, 0.6), tt0); tt0 += 60 / bpm
for t0, t1 in ((E_["purple"], E_["bolt"]), (E_["s200"], E_["slam"]), (E_["grabC"], E_["eel"]), (E_["steps"], E_["turnK"]), (E_["sweep"], E_["hitS"])):
    n = int(max(.2, t1 - t0) * SR); tt = np.linspace(0, 1, n)
    place(music, (lp(rng.standard_normal(n), 3500) * tt ** 3 * .08 + np.sin(2 * np.pi * np.cumsum(180 + 620 * tt ** 2) / SR) * tt ** 2 * .04).astype(np.float32), t0)
for k in (E_["hitL"], E_["slam"], E_["eel"], E_["explode"], E_["out1"]):
    i = int((k - 0.12) * SR); music[i:i + int(0.12 * SR)] *= np.linspace(1, 0.05, int(0.12 * SR))
_tt = np.arange(N) / SR
music *= np.interp(_tt, [0, E_["out"], E_["out"] + .1, E_["darkO"] + 1, E_["down"], E_["down"] + .3, E_["grabC"], E_["explode"] - .3, E_["explode"], DUR],
                   [1, 1, .25, .8, .8, .55, .9, 1, .9, 1]).astype(np.float32)
i = int(E_["end"] * SR); music[i:] *= np.linspace(1, 0, N - i).clip(0, 1)
music = reverb(music, 3.2, 0.4)

# ---------------- sound effects ----------------
sfx = np.zeros(N, np.float32)
tt = np.arange(N) / SR
# the sea: slow swells all the time, much louder in the storm, muffled underwater
sea = lp(rng.standard_normal(N).astype(np.float32), 500) * (0.55 + 0.45 * np.sin(2 * np.pi * tt / 6.5) ** 2)
storm = np.interp(tt, [0, E_["storm"], E_["purple"], E_["explode"], E_["explode"] + 4, DUR], [.35, .35, 1, 1, .4, .3]).astype(np.float32)
under = np.interp(tt, [0, E_["dove"] + .2, E_["dove"] + .4, E_["surface"] - .2, E_["surface"], DUR], [0, 0, 1, 1, 0, 0]).astype(np.float32)
place(sfx, sea * 0.12 * storm * (1 - under * .8), 0)
rain = bp(rng.standard_normal(N).astype(np.float32), 2500, 9000) * np.interp(tt, [0, E_["storm"] + 1, E_["purple"], E_["explode"], E_["explode"] + 3, DUR], [0, 0, 1, 1, 0, 0]).astype(np.float32)
place(sfx, rain * 0.05 * (1 - under), 0)
place(sfx, lp(rng.standard_normal(N).astype(np.float32), 220) * under * 0.25, 0)
def wind(t0, ln, g):
    m = int(ln * SR); u = np.linspace(0, 1, m)
    x = bp(rng.standard_normal(m), 250, 2200) * (0.6 + 0.4 * np.sin(2 * np.pi * np.cumsum(0.3 + 0.2 * np.sin(u * 7)) / SR * 2))
    place(sfx, x * np.clip(u * 3, 0, 1) * np.clip((1 - u) * 3, 0, 1) * g, t0)
def thunder(t0, g):
    place(sfx, boom(g, 55, 25, 3.0), t0 + .05); m = int(2.6 * SR); u = np.linspace(0, 1, m)
    place(sfx, lp(rng.standard_normal(m), 900) * np.exp(-u * 4) * np.clip(u * 30, 0, 1) * g * .7, t0)
def crackle(t0, g):
    m = int(.35 * SR); u = np.linspace(0, 1, m); place(sfx, hp(rng.standard_normal(m), 2000) * np.exp(-u * 9) * np.clip(u * 200, 0, 1) * g, t0)
def tap(t0, g=.12):
    m = int(.05 * SR); u = np.arange(m) / SR; place(sfx, (np.sin(2 * np.pi * 2400 * u) + .5 * np.sin(2 * np.pi * 3700 * u)) * np.exp(-u * 120) * np.minimum(1, np.arange(m) / (.002 * SR)) * g, t0)
def glug(t0, g=.06):
    m = int(.12 * SR); u = np.linspace(0, 1, m); f = 300 + 500 * u
    place(sfx, np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * u) * g, t0)
def cannon(t0, g):
    place(sfx, boom(g, 80, 30, 1.6), t0); place(sfx, noise_burst(.25, 200, 8, g * .4), t0)
def chime(t0, g=.05, base=84):
    for k in range(5):
        place(sfx, plink(note(base + [0, 4, 7, 12, 16][k]), g), t0 + k * .07)
# 1: hook: the lamp humming, then out
place(sfx, sweep(120, 60, 1.6, .04), E_["out1"] - .2); place(sfx, boom(.4, 60, 30, 1.2), E_["out1"])
# 2-5: the key, the paper, rowing away
ting(sfx, E_["key"], .07); place(sfx, noise_burst(.3, 2500, 10, .05), E_["paper"])
for k in range(6): splash(sfx, E_["rowed"] + .2 + k * 1.1, .05, .5)
for k in range(5): gull(sfx, E_["ago"] + k * 1.7, .03)
creak(sfx, E_["climbed"] + .1, .06)
# 6-10: glowing sea: sparkles, fish, jellyfish, the lamp turning
for k in range(18): ting(sfx, E_["night"] + rng.uniform(0, E_["storm"] - E_["night"]), .02 * rng.uniform(.5, 1))
for k in range(6): splash(sfx, E_["fish"] + k * .5 + rng.uniform(0, .3), .03, .3)
place(sfx, sweep(400, 900, 2.5, .02), E_["jelly"])
for k in range(4): creak(sfx, E_["spun"] + k * .9, .025)
# 11-14: the storm, the waves, lightning, glass
wind(E_["storm"], E_["explode"] - E_["storm"] + 1, .08)
thunder(E_["came"] + .3, .3); thunder(E_["waves"] + .6, .25)
for k in range(4): splash(sfx, E_["waves"] + .2 + k * .55, .22, 1.4)
crackle(E_["hitL"], .25); thunder(E_["hitL"], .7); shatter(sfx, E_["shatter"], 1.3)
place(sfx, sweep(200, 50, 1.2, .05), E_["out"])
# 15-17: the black sea, shadows rise
place(sfx, sweep(800, 100, 3.0, .03), E_["black"])
for k in range(8): bubbles(sfx, E_["rose"] + k * .4, .6, 8, .03)
whisper(sfx, E_["shadows"], 4.0, .06); whisper(sfx, E_["turned"], 2.0, .07)
thunder(E_["turned"] + 1.2, .2)
# 18-24: the stairs
steps(sfx, E_["ran"], E_["top"], .2, .2)
for k in range(12): tap(E_["tap"] + k * .12 + rng.uniform(0, .04), .1)
cracks(sfx, E_["crack"], E_["crack"] + .4, 25, .6); shatter(sfx, E_["crack"] + .05, .4); wind(E_["wind"], 2.4, .2)
place(sfx, boom(.7, 90, 40, .8), E_["slam"] + .1); place(sfx, noise_burst(.1, 300, 12, .3), E_["slam"] + .1)
creak(sfx, E_["pulled"], .08); ting(sfx, E_["perfect"] + .3, .06)
for k in range(3): clang(sfx, E_["empty"] + .4 + k * .35, .06)
# 25-29: the rowboat, the shadows watching, the dive
for k in range(7): splash(sfx, E_["row"] + .3 + k * .8, .08, .6)
whisper(sfx, E_["follow"], 3.0, .05)
place(sfx, sweep(300, 120, .6, .03), E_["breath"] + .3); splash(sfx, E_["dove"] + .25, .4, 1.4); bubbles(sfx, E_["dove"] + .35, 2.0, 40, .06)
# 30-32: underwater: crystal, eel, the swim up
for k in range(10): glug(E_["down"] + rng.uniform(0, 7), .03)
place(sfx, sweep(600, 1600, 2.0, .02), E_["inside"]); chime(E_["inside"] + .3, .03, 79)
chime(E_["grabC"], .05, 84); roar(sfx, E_["eel"], 1.6, .45, 260, 90); place(sfx, boom(.5, 70, 30, 1.0), E_["eel"])
for k in range(4): clang(sfx, E_["eel"] + .6 + k * .3, .04)
place(sfx, boom(.3, 90, 50, .5), E_["kick"] + .1); bubbles(sfx, E_["shot"], 1.6, 50, .07)
splash(sfx, E_["surface"] - .1, .4, 1.2); place(sfx, sweep(400, 900, .4, .04), E_["surface"] + .1)
# 33-37: the shadow in the boat, the black ship, the old keeper
whisper(sfx, E_["sitting"], 1.5, .07); place(sfx, sweep(1200, 300, .6, .03), E_["scream"])
place(sfx, boom(.4, 60, 30, 1.8), E_["ship"]); for_k = [creak(sfx, E_["ship"] + k * 1.2, .05) for k in range(5)]
whisper(sfx, E_["sails"], 2.5, .05); place(sfx, sweep(200, 700, 2.0, .03), E_["lanternK"])
# 38-39: they were the sea creatures
for k in range(10): ting(sfx, E_["creatures"] + k * .5, .02)
# 40-43: the chase, the stairs, the key
for k in range(8): splash(sfx, E_["chase"] + .2 + k * .55, .07, .5)
for k in range(4): cannon(E_["cannons"] + k * .6, .35); splash(sfx, E_["cannons"] + k * .6 + .5, .2, 1.0)
steps(sfx, E_["steps"], E_["push"], .17, .22)
place(sfx, sweep(300, 1200, 1.4, .04), E_["push"]); place(sfx, noise_burst(.08, 1500, 20, .2), E_["turnK"] + .1); clang(sfx, E_["turnK"] + .15, .08)
# 44-49: light explodes, sails burn, lantern cracks, everything glows, ship sinks
place(sfx, boom(1.0, 60, 22, 2.8), E_["explode"]); place(sfx, sweep(200, 2600, 1.6, .07), E_["explode"]); tinkles(sfx, E_["explode"], 60, 1.6, .5)
place(sfx, sweep(600, 1400, 2.0, .03), E_["sweep"]); fire(sfx, E_["burn"], 3.2, .25)
cracks(sfx, E_["crackL"], E_["crackL"] + .4, 30, .6); shatter(sfx, E_["crackL"] + .3, .5); swirl(sfx, E_["pour"], 3.0, .25)
for k, b in enumerate(("blue", "green", "pink", "gold")): chime(E_[b], .05, 79 + k * 2)
for k in range(40): ting(sfx, E_["thousands"] + rng.exponential(1.8), .03 * rng.uniform(.4, 1))
for k in range(8): splash(sfx, E_["thousands"] + rng.uniform(0, 4), .06, .4)
rumble(sfx, E_["sank"], 3.0, .35, 40); creak(sfx, E_["sank"] + .3, .1); creak(sfx, E_["sank"] + 1.0, .1); bubbles(sfx, E_["sank"] + .5, 3.0, 40, .05)
# 50-51: calm sea, gulls, home
for k in range(4): gull(sfx, E_["still"] + .5 + k * 1.8, .03)
place(sfx, boom(.4, 70, 30, 2.2), E_["card"])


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

