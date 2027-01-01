"""Timeline + soundtrack for "In This Town, Your Sword Makes You FORGET".

Places the narration lines with pauses and story beats, writes timeline.js (line times, beats, word captions) and
renders the score + sound effects + voice mix to audio.wav.
Run: python3 films/samurai/sound.py [master_gain_dB]   (aim for about -14.5 LUFS; it prints the loudness)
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
_PAUSE = {1: .06, 2: .1, 3: .1, 4: .1, 5: .1, 6: .12, 7: .12, 8: .1, 9: .3, 10: .12, 11: .25, 12: .1, 13: .1, 14: .25, 15: .12, 16: .08, 17: .15, 18: .25, 19: .06, 20: .06, 21: .06, 22: .1,
          23: .08, 24: .12, 25: .25, 26: .12, 27: .12, 28: .08, 29: .1, 30: .08, 31: .1, 32: .25, 33: .15, 34: .1, 35: .12, 36: .45, 37: .12, 38: .7, 39: .1, 40: .3, 41: .1, 42: .15, 43: .3, 44: .15, 45: .1, 46: .15, 47: .2}
SEQ = [("P", 0.1, 0)] + [("L", i, _PAUSE.get(i, 0.03)) for i in range(1, 48)] + [("P", 1.0, 0)]

R_, Y_, C_, G_, P_, O_, K_, S_ = "#ff4a3d", "#ffd23f", "#7fe9ff", "#4dff7a", "#ff8ad8", "#ff9a3c", "#b9a6ff", "#c8d2de"
GO, BL, PU = "#ffc02e", "#4fb0ff", "#c47aff"
COLORS = {1: {"samurai": Y_, "magic": C_, "sword": C_, "draw": O_, "forget": R_, "someone": R_}, 2: {"rarer": Y_, "closer": R_, "takes": R_}, 3: {"common": S_, "grey": S_, "steel": S_, "tree": G_, "half": Y_, "neighbor": R_},
  4: {"rare": BL, "blue": BL, "tidal": BL, "wave": BL, "best": R_, "friend": R_}, 5: {"epic": PU, "purple": PU, "lightning": PU, "baker": O_, "own": R_, "wife": R_}, 6: {"legendary": GO, "gold": GO, "fire": O_, "dragon": O_, "family": R_, "one": R_},
  7: {"mythic": R_, "blood": R_, "red": R_, "one": Y_, "forget": R_, "everyone": R_}, 8: {"above": P_, "mythic": R_, "secret": P_, "nobody": C_}, 9: {"scroll": Y_, "two": Y_, "dont": R_, "draw": R_}, 10: {"legendary": GO, "lost": R_},
  11: {"four": Y_, "bowls": Y_, "three": Y_, "last": C_, "cries": C_}, 12: {"bells": Y_, "iron": R_, "shogun": R_, "army": R_, "demons": R_}, 13: {"demon": R_, "gate": O_, "club": R_, "sister": P_, "hana": P_}, 14: {"no": R_, "choice": R_, "drew": GO},
  15: {"golden": GO, "fire": O_, "slash": Y_, "cherry": P_, "blossoms": P_}, 16: {"cheered": G_, "strange": K_, "old": K_, "man": K_, "crying": C_}, 17: {"know": C_, "you": C_}, 18: {"white": C_, "grandpa": R_}, 19: {"bridge": O_, "dragon": R_},
  20: {"bridge": O_, "half": R_, "hana": P_, "slipped": R_, "one": Y_, "hand": Y_}, 21: {"dont": R_, "draw": R_, "forget": R_, "me": P_}, 22: {"brush": Y_, "four": Y_, "words": Y_}, 23: {"drew": GO, "dragon": R_, "thousand": Y_, "sparks": Y_},
  24: {"never": R_, "seen": R_}, 25: {"she": P_, "is": P_, "your": P_, "sister": P_}, 26: {"shogun": R_, "black": K_, "gold": GO, "eyes": GO, "blood": R_, "red": R_, "blade": R_, "mythic": R_}, 28: {"rolled": C_, "stone": S_, "tower": S_, "half": R_},
  30: {"half": Y_, "wooden": O_, "charm": O_, "belt": O_}, 31: {"other": Y_, "half": Y_}, 32: {"four": Y_, "bowls": Y_}, 33: {"go": C_, "brother": G_}, 35: {"everything": R_, "didnt": C_, "draw": C_, "sheath": GO}, 36: {"mythic": R_, "legendary": GO, "shattered": Y_},
  37: {"galaxy": P_, "one": Y_}, 38: {"secret": P_}, 39: {"dont": R_, "draw": R_, "never": Y_, "secret": P_, "lose": C_, "forget": R_}, 40: {"split": P_, "sky": C_, "half": P_, "cherry": P_, "blossoms": P_}, 41: {"memories": Y_, "back": G_},
  42: {"grandpa": Y_, "fish": C_, "hanas": P_, "first": P_, "steps": P_, "big": G_, "brother": G_}, 43: {"iron": S_, "mask": S_, "crying": C_}, 44: {"lights": Y_, "baker": O_, "wife": P_}, 45: {"nobody": C_, "magic": C_}, 46: {"four": Y_, "bowls": Y_}, 47: {"four": Y_, "full": G_}}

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



# ---------------- story events, shared with story.js / engine.js through BEATS ----------------
EV = {"but": W(1, "but"), "forget": W(1, "you", 1), "rarer": L0(2), "closer": W(2, "the", 2),
      "common": L0(3), "tree": W(3, "it"), "neighbor": W(3, "and"), "rare": L0(4), "wave": W(4, "it"), "friend": W(4, "and"), "epic": L0(5), "bolt": W(5, "it"), "baker": W(5, "the"), "wife": W(5, "now"),
      "legend": L0(6), "fire": W(6, "it"), "family": W(6, "and"), "one1": W(6, "one"), "mythic": L0(7), "blood": W(7, "blood"), "onlyone": W(7, "only"), "everyone": W(7, "draw"),
      "above": L0(8), "secret": W(8, "secret"), "nobody": W(8, "nobody"), "scroll": L0(9), "dont": W(9, "dont"), "mine": L0(10), "once": W(10, "ive"), "lost": W(10, "i"),
      "bowls": L0(11), "three": W(11, "and"), "ask": W(11, "when"), "cries": W(11, "he"), "bells": L0(12), "shogun": W(12, "the", 1), "army": W(12, "with"), "kick": L0(13), "club": W(13, "it"), "hana": W(13, "right"),
      "choice": L0(14), "drew": W(14, "i", 1), "slash": W(15, "one"), "burst": W(15, "the"), "golden": L0(15), "cheer": L0(16), "hug": W(16, "and"), "sorry": L0(17), "know": W(17, "do"), "white": L0(18), "thats": W(18, "thats"),
      "run": L0(19), "clouds": W(19, "then"), "dragon": W(19, "and"), "bite": L0(20), "slipped": W(20, "hana"), "hanging": W(20, "she"), "scream": L0(21), "youll": W(21, "youll"), "brush": L0(22), "wrote": W(22, "and"),
      "drew2": L0(23), "split": W(23, "the"), "sparks": W(23, "into"), "pull": L0(24), "girl": W(24, "i", 1), "arm": L0(25), "sister": W(25, "it"), "landed": L0(26), "black": W(26, "black"), "gold": W(26, "gold"), "blade": W(26, "and"), "themythic": W(26, "the", 1),
      "v1": L0(27), "v1b": L0(27) + 1.75, "swung": L0(28), "rolled": W(28, "i"), "tower": W(28, "he", 1), "v2": L0(29), "hand": L0(30), "saw": W(30, "then"), "charm": W(30, "half"), "tied": W(30, "tied"), "other": L0(31), "four": L0(32), "letgo": L0(33), "said": W(33, "i", 1),
      "v3": L0(34), "swing2": L0(35), "didnt": W(35, "i"), "held": W(35, "i", 1), "hit": L0(36), "shatter": W(36, "and"), "pieces": L0(37), "spun": W(37, "they"), "galaxy": W(37, "with"), "secret2": L0(38), "warning": L0(39), "comes": W(39, "the"), "lose": W(39, "who"),
      "swing3": L0(40), "sky": W(40, "it", 1), "blossom": W(40, "and"), "memories": L0(41), "gives": W(41, "it"), "fish": L0(42), "steps": W(42, "hanas"), "carry": W(42, "and"), "mask": L0(43), "crying": W(43, "he"), "lights": L0(44), "stopped": W(44, "the", 2), "turned": W(44, "turned"), "wiferun": W(44, "and"),
      "nomore": L0(45), "stars": W(45, "carries"), "still": L0(46), "puts": W(46, "puts"), "full": L0(47), "end": L1(47) + .15}
beats.update({k: round(v, 3) for k, v in EV.items()})
with open(f"{FD}/timeline.js", "w") as f:
    f.write("// Generated by sound.py: narration line times, story beats and word captions.\n")
    f.write(f"export const DURATION = {DUR};\nexport const LINES = {json.dumps(lines)};\nexport const BEATS = {json.dumps(beats)};\n")
    f.write(f"export const CAPTIONS = {json.dumps(caps)};\n")
print("events", {k: round(v, 2) for k, v in EV.items()})
E_ = beats

# ---------------- score: Japanese in-sen / hirajoshi colours, taiko, koto plucks, shakuhachi ----------------
music = np.zeros(N, np.float32)
CALM, CALM2 = [38, 50, 57, 62, 63], [41, 53, 57, 60, 65]
MYST, OMEN, VILL, SAD = [38, 50, 53, 57, 62], [33, 45, 46, 52, 57], [31, 43, 46, 50, 55], [36, 48, 51, 55, 60]
TENSE, HERO, HERO2, HOME = [38, 45, 50, 53], [36, 48, 55, 60, 64, 67], [41, 53, 57, 60, 65, 69], [43, 55, 59, 62, 67, 71]
cues = [(0, E_["common"], CALM, .1, 1500), (E_["common"], E_["rare"], CALM, .1, 1400), (E_["rare"], E_["epic"], CALM2, .1, 1500), (E_["epic"], E_["legend"], MYST, .1, 1400), (E_["legend"], E_["mythic"], TENSE, .11, 1600), (E_["mythic"], E_["above"], VILL, .12, 1000),
        (E_["above"], E_["mine"], HERO2, .09, 1500), (E_["mine"], E_["bells"], SAD, .1, 1500), (E_["bells"], E_["drew"], OMEN, .12, 1200), (E_["drew"], E_["hug"], HERO, .12, 2600), (E_["hug"], E_["run"], SAD, .1, 1400), (E_["run"], E_["drew2"], TENSE, .12, 1700),
        (E_["drew2"], E_["pull"], HERO, .12, 2600), (E_["pull"], E_["landed"], SAD, .1, 1500), (E_["landed"], E_["saw"], VILL, .12, 1100), (E_["saw"], E_["v3"], SAD, .1, 1600), (E_["v3"], E_["hit"], TENSE, .12, 1800), (E_["shatter"], E_["warning"], HERO2, .1, 2200),
        (E_["warning"], E_["memories"], HERO, .13, 2900), (E_["memories"], E_["mask"], HOME, .11, 2200), (E_["mask"], E_["lights"], SAD, .1, 1700), (E_["lights"], E_["still"], HERO2, .11, 2500), (E_["still"], DUR, HOME, .11, 2300)]
for t0, t1, ns, amp, cut in cues:
    place(music, pad(ns, max(0.5, t1 - t0), amp, cut), t0)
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
for a0, a1, arp, step, g in ((0.1, E_["mythic"], [62, 63, 67, 69, 74, 69, 67, 63], 0.26, .05), (E_["above"], E_["mine"], [74, 79, 81, 86, 81, 79], 0.24, .045), (E_["mine"], E_["bells"], [62, 67, 69, 70, 69, 67], 0.42, .055), (E_["hug"], E_["run"], [60, 63, 67, 68, 67, 63], 0.4, .05),
                             (E_["pull"], E_["landed"], [62, 65, 69, 70], 0.42, .05), (E_["saw"], E_["v3"], [62, 67, 69, 70, 69, 67], 0.34, .055), (E_["pieces"], E_["secret2"], [69, 74, 76, 81, 86, 88], 0.13, .045), (E_["warning"], E_["mask"], [67, 71, 74, 79, 83, 79, 74, 71], 0.2, .055),
                             (E_["lights"], DUR - .5, [67, 69, 74, 76, 79, 76, 74, 69], 0.27, .055)):
    tt0, k = a0, 0
    while tt0 < a1:
        place(music, koto(note(arp[k % len(arp)]), g), tt0); k += 1; tt0 += step
for a0, seq, g in ((0.2, [74, 75, 74, 69], .035), (E_["mine"], [74, 72, 69, 70, 69], .045), (E_["hug"] + .3, [70, 69, 67], .045), (E_["pull"], [74, 70, 69], .045), (E_["other"], [69, 70, 74], .045), (E_["memories"], [79, 83, 86, 83, 79, 86], .045), (E_["still"], [74, 79, 83, 86], .045)):
    for k, x in enumerate(seq): place(music, flute(note(x), .95, g), a0 + k * .75)
for t0, t1, bpm, g, pat in ((0.0, E_["mythic"], 104, .16, "x.o."), (E_["mythic"], E_["above"], 76, .24, "x..."), (E_["bells"], E_["drew"], 132, .24, "x.oox.o."), (E_["golden"], E_["hug"], 140, .22, "xoxo"), (E_["run"], E_["pull"], 150, .24, "x.oox.oo"),
                            (E_["landed"], E_["saw"], 100, .26, "x.o."), (E_["v3"], E_["hit"], 156, .26, "xoxxoxxo"), (E_["warning"], E_["memories"], 144, .24, "x.oox.oo"), (E_["lights"], E_["still"], 112, .15, "x.o.")):
    tt0, k = t0, 0
    while tt0 < t1:
        c = pat[k % len(pat)]
        if c != ".": taiko(tt0, g if c == "x" else g * .6, c == "o")
        k += 1; tt0 += 30 / bpm
for t0, t1 in ((E_["secret"] - .8, E_["secret"]), (E_["dont"] - .6, E_["dont"]), (E_["army"], E_["kick"]), (E_["hana"], E_["choice"]), (E_["choice"], E_["drew"]), (E_["clouds"], E_["dragon"] + .3), (E_["wrote"], E_["drew2"]), (E_["held"], E_["hit"]), (E_["spun"], E_["secret2"]), (E_["lose"], E_["swing3"])):
    n = int(max(.2, t1 - t0) * SR); tt = np.linspace(0, 1, n)
    place(music, (lp(rng.standard_normal(n), 3500) * tt ** 3 * .08 + np.sin(2 * np.pi * np.cumsum(180 + 620 * tt ** 2) / SR) * tt ** 2 * .04).astype(np.float32), t0)
for k in (E_["dont"], E_["drew"], E_["thats"], E_["drew2"], E_["other"], E_["hit"], E_["secret2"], E_["sky"], E_["mask"]):
    i = int((k - 0.14) * SR); music[i:i + int(0.14 * SR)] *= np.linspace(1, 0.05, int(0.14 * SR))
_tt = np.arange(N) / SR
music *= np.interp(_tt, [0, E_["shatter"] + .5, E_["shatter"] + .8, E_["pieces"] + .4, DUR], [1, 1, .3, 1, 1]).astype(np.float32)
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
# the town and the tiers
wind(0, E_["common"], .05); birds(.3, 3, .02); blade(0, .22); whoosh(sfx, .3, .15); magic(.1, .06); blade(E_["but"], .16, .9); magic(E_["forget"], .05, 1200, 300, .7); pop(E_["forget"] + .45)
for k in range(5): shimmer(E_["rarer"] + k * .2, .6, .12 + k * .03, 8)
for k in range(4): pop(E_["closer"] + .15 + k * .25, .06)
for k, w in enumerate(("common", "rare", "epic", "legend", "mythic")): thump(E_[w], .4 + .06 * k); blade(E_[w], .12 + .02 * k, .9); shimmer(E_[w] + .1, 1, .15 + .06 * k, 14 + 6 * k)
cut(E_["tree"] + .15, .24); creak(sfx, E_["tree"] + .5, .12); wood_crash(sfx, E_["tree"] + 1.0, .32); pop(E_["neighbor"] + .5)
splash(sfx, E_["wave"] + .1, .5, 2.2); rumble(sfx, E_["wave"], 1.7, .3); splash(sfx, E_["wave"] + .9, .4, 1.4); pop(E_["friend"] + .5)
lightning_hit(E_["bolt"] + .3, .6); lightning_hit(E_["bolt"] + .85, .5); blade(E_["baker"] + .1, .1); steps(sfx, E_["wife"], E_["legend"], .36, .24); pop(E_["wife"] + .9)
fireball(sfx, E_["fire"], .35); fire(sfx, E_["fire"], 1.7, .4); roar(sfx, E_["fire"] + .3, 1.3, .22)
for k in range(3): pop(E_["family"] + .55 + k * .42, .08); 
place(sfx, boom(.5, 50, 28, 1.8), E_["blood"]); wind(E_["mythic"], 4.5, .06); heart(E_["onlyone"], .35)
place(sfx, sweep(1400, 250, 1.2, .05), E_["everyone"]); place(sfx, boom(.45, 55, 28, 1.6), E_["everyone"] + .7)
shimmer(E_["above"], 3.2, .4, 60); place(sfx, sweep(300, 1500, 1.1, .035), E_["above"]); place(sfx, boom(.45, 60, 30, 1.8), E_["secret"]); whisper(sfx, E_["nobody"], 1.3, .06)
place(sfx, bp(rng.standard_normal(int(.7 * SR)), 1500, 6000) * np.hanning(int(.7 * SR)) * .12, E_["scroll"] + .1); place(sfx, boom(.6, 60, 28, 1.8), E_["dont"]); place(sfx, boom(.5, 60, 28, 1.8), E_["dont"] + .45)
# home
wind(E_["mine"], E_["bowls"] - E_["mine"], .05); blade(E_["once"], .08); place(sfx, sweep(900, 300, .9, .03), E_["lost"])
for k in range(4): bowl(E_["bowls"] + .45 + k * .28, .12)
fire(sfx, E_["bowls"], 5.2, .06); sob(E_["cries"] + .1, .05)
# the attack
for k in range(3): templebell(E_["bells"] + k * .55, .26)
wind(E_["bells"] + .7, 2.6, .09); rumble(sfx, E_["shogun"], 2.4, .3); steps(sfx, E_["army"], E_["kick"], .24, .5); roar(sfx, E_["army"] + .1, 1.2, .18)
thump(E_["kick"] + .55, .9); wood_crash(sfx, E_["kick"] + .55, .55); roar(sfx, E_["club"], 1.6, .32); whoosh(sfx, E_["club"] + .4, .16); heart(E_["hana"] + .3, .4)
heart(E_["choice"], .4); blade(E_["drew"], .3, .9); fireball(sfx, E_["golden"], .4); fire(sfx, E_["golden"], 1.2, .35); cut(E_["slash"], .4); petals(E_["burst"] + .2, .5)
cheer(sfx, E_["cheer"], 1.6, .35); thump(E_["hug"] + .55, .2); sob(E_["hug"] + .9, .05); place(sfx, boom(.4, 52, 28, 1.6), E_["thats"])
# the bridge
steps(sfx, E_["run"], E_["dragon"], .17, .36); wind(E_["run"], E_["landed"] - E_["run"], .08); rumble(sfx, E_["clouds"], 2.6, .25); roar(sfx, E_["dragon"], 1.7, .45); flap(E_["dragon"], 1.2, 5, .1)
roar(sfx, E_["bite"] - .1, .8, .3, 180, 90); wood_crash(sfx, E_["bite"] + .3, .7); creak(sfx, E_["bite"] + .7, .12); place(sfx, sweep(900, 300, .6, .05), E_["slipped"]); whoosh(sfx, E_["slipped"] + .2, .16); thump(E_["hanging"], .35)
creak(sfx, E_["hanging"] + .4, .1); creak(sfx, E_["scream"] + .5, .1); roar(sfx, E_["youll"], 1.1, .18)
for k in range(7): place(sfx, bp(rng.standard_normal(int(.13 * SR)), 1800, 6000) * np.hanning(int(.13 * SR)) * .12, E_["wrote"] + k * .19)
blade(E_["drew2"], .3, .9); fireball(sfx, E_["drew2"] + .2, .35); cut(E_["split"], .45); roar(sfx, E_["split"], 1.2, .3, 260, 70); shimmer(E_["sparks"], 2, .5, 70); place(sfx, boom(.7, 80, 28, 1.8), E_["sparks"])
steps(sfx, E_["pull"], E_["pull"] + .5, .2, .25); place(sfx, sweep(900, 300, .8, .035), E_["girl"]); shimmer(E_["sister"] + .2, 1.2, .2, 16)
# the Shogun
thump(E_["landed"] + .35, 1.0); rumble(sfx, E_["landed"] + .3, 1.2, .3); clang(sfx, E_["landed"] + .4, .12); clang(sfx, E_["black"], .08); place(sfx, boom(.45, 52, 28, 1.6), E_["gold"]); blade(E_["blade"], .2, 1.0)
wind(E_["landed"], E_["hit"] - E_["landed"], .06); clang(sfx, E_["v1b"], .06); cut(E_["swung"], .35); steps(sfx, E_["rolled"], E_["rolled"] + .6, .14, .4); cut(E_["tower"] + .1, .45); rumble(sfx, E_["tower"] + .5, 1.4, .4); wood_crash(sfx, E_["tower"] + 1.1, .5)
heart(E_["hand"], .35); heart(E_["hand"] + .6, .35); ting(sfx, E_["charm"], .09); ting(sfx, E_["other"] + .1, .11); bowl(E_["four"], .12); bowl(E_["four"] + .3, .12); clatter(sfx, E_["letgo"] + .4, 3, .06, .1)
cut(E_["swing2"] + .1, .35); whoosh(sfx, E_["held"] - .1, .2); place(sfx, sweep(220, 900, 1.0, .05), E_["held"])
clang(sfx, E_["hit"], .4); lightning_hit(E_["hit"], .6); shatter(sfx, E_["shatter"] + .25, .7)
shimmer(E_["pieces"], 4, .5, 80); swirl(sfx, E_["spun"], 2.4, .14); magic(E_["galaxy"], .06, 300, 2000, 1.4); place(sfx, boom(.9, 80, 26, 2.4), E_["secret2"]); bell(sfx, E_["secret2"], .16); shimmer(E_["secret2"], 2, .5, 50)
magic(E_["comes"], .04); heart(E_["lose"], .3); blade(E_["swing3"], .25, .8); cut(E_["swing3"] + .3, .5); lightning_hit(E_["sky"], .8); rumble(sfx, E_["sky"], 1.6, .35); shimmer(E_["sky"], 2, .5, 50); petals(E_["blossom"] + .3, .6); petals(E_["blossom"] + 1.0, .6)
shimmer(E_["memories"], 3, .4, 60); magic(E_["gives"], .05); splash(sfx, E_["fish"] + .5, .14, .8); birds(E_["fish"], 4, .025); steps(sfx, E_["steps"] + .2, E_["carry"], .28, .15); steps(sfx, E_["carry"], E_["mask"], .4, .2)
clang(sfx, E_["mask"] + .75, .16); clatter(sfx, E_["mask"] + .8, 5, .09, .14); sob(E_["crying"] + .1, .06)
shimmer(E_["lights"], 4, .45, 80); steps(sfx, E_["lights"] + 1.3, E_["stopped"], .36, .25); ting(sfx, E_["stopped"], .1); steps(sfx, E_["wiferun"], E_["wiferun"] + .75, .16, .34); thump(E_["wiferun"] + .75, .2)
magic(E_["nomore"], .05, 300, 1600, 1.2); shimmer(E_["stars"], 1.6, .4, 30); fire(sfx, E_["still"], DUR - E_["still"] - .2, .06)
for k in range(4): bowl(E_["puts"] + k * .3, .12)
bell(sfx, E_["full"] + .3, .09); shimmer(E_["full"], 1.8, .3, 26)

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

