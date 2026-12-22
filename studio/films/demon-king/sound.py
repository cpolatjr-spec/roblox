"""Timeline + soundtrack for "I Summoned the DEMON KING".

Places the narration lines with pauses and story beats, writes timeline.js (line times, beats, word captions) and
renders the score + sound effects + voice mix to audio.wav.
Run: python3 films/demon-king/sound.py [master_gain_dB]   (aim for about -14.5 LUFS; it prints the loudness)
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
_PAUSE = {2: .15, 6: .12, 7: .35, 8: .25, 10: .12, 11: .3, 13: .1, 15: .12, 16: .25, 17: .2, 18: .3, 20: .15, 21: .12, 22: .35, 23: .2, 24: .15, 25: .25, 26: .1, 27: .2, 28: .12, 29: .15, 30: .35, 31: .15, 32: .2, 33: .1, 34: .3, 35: .3,
          36: .12, 37: .25, 38: .75, 39: .1, 40: .12, 41: .12, 42: .55, 43: .3, 44: .45, 45: .2, 46: .35, 47: .15, 48: .15}
SEQ = [("P", 0.1, 0)] + [("L", i, _PAUSE.get(i, 0.05)) for i in range(1, 50)] + [("P", 1.1, 0)]

R_, Y_, C_, G_, P_, O_, K_, S_ = "#ff4a3d", "#ffd23f", "#7fe9ff", "#4dff7a", "#ff8ad8", "#ff9a3c", "#b9a6ff", "#c8d2de"
GO, BL, PU = "#ffc02e", "#4fb0ff", "#c47aff"
COLORS = {1: {"summons": C_, "guardian": Y_, "beast": Y_, "twelve": G_}, 2: {"demon": PU, "king": PU, "size": Y_, "cat": Y_}, 3: {"common": S_, "grey": S_, "wolf": S_, "iron": S_, "teeth": S_}, 4: {"rare": BL, "blue": BL, "shark": BL, "swims": BL, "air": C_},
  5: {"epic": PU, "purple": PU, "griffin": PU, "lightning": PU}, 6: {"legendary": GO, "gold": GO, "phoenix": O_, "never": O_, "dies": O_}, 7: {"my": Y_, "black": K_, "red": R_, "forbidden": R_}, 8: {"this": PU}, 9: {"grim": PU, "horns": PU, "broken": R_, "horn": R_},
  10: {"hundred": Y_, "hero": GO, "demon": PU, "sealed": C_, "aged": R_}, 11: {"borrow": PU, "power": PU, "grows": Y_, "full": R_, "seal": R_, "breaks": R_}, 12: {"duel": O_, "kai": BL, "griffin": PU, "spear": Y_, "lightning": Y_}, 13: {"laughed": O_, "dropped": Y_},
  14: {"dived": R_, "grim": PU, "borrow": PU, "arm": PU}, 15: {"claw": PU, "purple": PU, "fire": PU, "lightning": Y_, "threw": O_}, 16: {"crashed": R_, "wall": S_, "nobody": C_}, 17: {"grim": PU, "wolf": Y_}, 18: {"hero": GO, "king": GO, "stopped": R_, "smiling": R_},
  19: {"stone": S_, "giant": R_, "golden": GO, "mark": GO, "burning": O_}, 20: {"phoenix": O_, "crushed": R_, "tower": S_}, 21: {"borrow": PU, "blade": PU}, 22: {"black": K_, "sword": PU, "taller": Y_, "arm": S_, "cut": R_, "half": R_}, 23: {"bigger": Y_, "house": Y_}, 24: {"golden": GO, "mark": GO, "before": R_},
  25: {"hero": GO, "kings": GO, "sword": GO}, 26: {"kicked": O_, "throne": GO}, 28: {"giant": R_, "every": R_, "monster": R_}, 29: {"sword": GO, "light": GO, "shaking": C_}, 30: {"his": R_, "horn": R_}, 31: {"never": G_, "guardian": Y_, "stole": R_, "horn": R_, "demon": PU},
  33: {"grim": PU, "jumped": G_, "smaller": R_}, 34: {"house": Y_, "wolf": Y_, "cat": Y_}, 35: {"barely": C_, "still": G_, "standing": G_}, 36: {"break": R_, "seal": R_, "no": R_, "scared": C_}, 37: {"see": Y_, "really": G_}, 38: {"arm": PU, "blade": PU, "everything": R_}, 39: {"screamed": R_},
  41: {"light": GO, "city": Y_, "knees": C_}, 42: {"wings": PU, "every": Y_, "single": Y_, "broke": GO}, 43: {"nobody": C_}, 44: {"claw": PU, "blade": PU, "cut": R_}, 45: {"shattered": Y_, "horn": G_, "hundred": Y_, "stolen": R_, "years": R_}, 46: {"old": S_, "nobody": C_},
  47: {"old": S_, "statue": S_, "new": G_, "grim": PU, "foot": R_}, 48: {"big": Y_, "castle": Y_}, 49: {"sleeps": P_, "pillow": P_}}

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
EV = {"every": W(1, "every"), "guardian": W(1, "guardian"), "mine": L0(2), "cat": W(2, "and"), "common": L0(3), "wolf": W(3, "a"), "teeth": W(3, "iron"), "rare": L0(4), "shark": W(4, "a"), "swims": W(4, "swims"), "epic": L0(5), "griffin": W(5, "a"), "breathes": W(5, "breathes"),
      "legend": L0(6), "phoenix": W(6, "a"), "never": W(6, "never"), "turn": L0(7), "black": W(7, "the"), "red": W(7, "the", 1), "tier": W(7, "and"), "forbidden": W(7, "forbidden"), "this": L0(8), "grim": L0(9), "horn": W(9, "one"), "knew": W(9, "and"),
      "past": L0(10), "beat": W(10, "beat"), "sealed": W(10, "sealed"), "rules": W(10, "he"), "aged": W(10, "and", 1), "rule": L0(11), "borrow": W(11, "i"), "grows": W(11, "but"), "full": W(11, "and"), "duel": L0(12), "hehad": W(12, "he"), "spear": W(12, "and"), "laugh": L0(13), "dropped": W(13, "he", 1),
      "dive": W(14, "the"), "jumped": W(14, "grim"), "said": W(14, "borrow"), "claw": L0(15), "caught": W(15, "i"), "threw": W(15, "and"), "crash": L0(16), "wall": W(16, "through"), "quiet": W(16, "nobody"), "wolfsize": L0(17), "balcony": L0(18), "smile": W(18, "stopped"),
      "night": L0(19), "climbed": W(19, "climbed"), "mark": W(19, "it"), "swat": L0(20), "crush": W(20, "it", 1), "askblade": L0(21), "bladeword": W(21, "borrow"), "drop": L0(22), "taller": W(22, "it"), "ran": W(22, "i"), "cut": W(22, "and"), "house": L0(23), "couldnt": L0(24), "golden": W(24, "that"), "before": W(24, "id"),
      "onsword": L0(25), "kick": L0(26), "stand": W(26, "he"), "clever": L0(27), "scaredcity": L0(27) + 1.0, "sent": L0(28), "everymon": W(28, "he", 1), "drew": L0(29), "shaking": W(29, "and"), "because": L0(30), "hishorn": W(30, "made"), "guard": L0(31), "ourguard": W(31, "he"), "stole": W(31, "the"), "told": W(31, "and"),
      "who": L0(32), "swung": L0(33), "infront": W(33, "grim"), "smaller": W(33, "and"), "s_house": L0(34), "s_wolf": W(34, "a", 1), "s_cat": W(34, "a", 2), "barely": L0(35), "standing": W(35, "and"), "seal": L0(36), "no": W(36, "he"), "theyll": W(36, "theyll"), "letthem": L0(37), "really": W(37, "who"),
      "noarm": L0(38), "noblade": W(38, "i", 1), "all": W(38, "i", 2), "transform": L1(38) + .08, "scream": L0(39), "burn": L0(40), "fired": L0(41), "at": W(41, "at"), "knees": W(41, "and"), "wrapped": L0(42), "single": W(42, "every"), "broke": W(42, "and"), "silence": L0(43), "jump": L0(44), "oneclaw": W(44, "one"), "oneblade": W(44, "one", 1), "onecut": W(44, "one", 2),
      "shatter": L0(45), "home": W(45, "the", 1), "years": W(45, "and"), "oldman": L0(46), "left": W(46, "with"), "pulled": L0(47), "kids": W(47, "the", 1), "thistime": W(47, "this"), "foot": W(47, "under"), "castle": L0(48), "any": W(48, "any"), "pillow": L0(49), "end": L1(49) + .1}
beats.update({k: round(v, 3) for k, v in EV.items()})
with open(f"{FD}/timeline.js", "w") as f:
    f.write("// Generated by sound.py: narration line times, story beats and word captions.\n")
    f.write(f"export const DURATION = {DUR};\nexport const LINES = {json.dumps(lines)};\nexport const BEATS = {json.dumps(beats)};\n")
    f.write(f"export const CAPTIONS = {json.dumps(caps)};\n")
print("events", {k: round(v, 2) for k, v in EV.items()})
E_ = beats

# ---------------- score: epic fantasy in D minor (harp, horns, war drums, a low choir for Grim) ----------------
music = np.zeros(N, np.float32)
CALM, CALM2, SKYB = [38, 50, 57, 62, 65], [41, 53, 57, 60, 65], [46, 53, 58, 62, 65]
OMEN, VILL, SAD, MYST = [33, 45, 48, 52, 57], [31, 43, 46, 50, 55], [34, 46, 53, 58, 62], [36, 48, 52, 55, 60]
TENSE, HERO, HERO2, HOME = [38, 45, 50, 53], [38, 45, 50, 57, 62, 65], [34, 46, 53, 58, 62, 65], [38, 50, 57, 62, 66, 69]
cues = [(0, E_["mine"], CALM, .1, 1800), (E_["mine"], E_["common"], SKYB, .1, 1800), (E_["common"], E_["rare"], CALM, .1, 1500), (E_["rare"], E_["epic"], CALM2, .1, 1600), (E_["epic"], E_["legend"], MYST, .1, 1600), (E_["legend"], E_["turn"], HERO2, .11, 2200), (E_["turn"], E_["black"], CALM, .08, 1200),
        (E_["black"], E_["this"], OMEN, .13, 1000), (E_["this"], E_["past"], SKYB, .1, 1500), (E_["past"], E_["rule"], HERO2, .11, 1800), (E_["rule"], E_["duel"], CALM, .1, 1500), (E_["duel"], E_["dive"], CALM2, .11, 2000), (E_["dive"], E_["claw"], TENSE, .12, 1800), (E_["claw"], E_["quiet"], HERO, .13, 2700),
        (E_["quiet"], E_["balcony"], CALM, .09, 1500), (E_["balcony"], E_["night"], VILL, .12, 1000), (E_["night"], E_["drop"], OMEN, .13, 1300), (E_["drop"], E_["house"], HERO, .13, 2800), (E_["house"], E_["couldnt"], HERO2, .11, 2000), (E_["couldnt"], E_["kick"], OMEN, .11, 1200), (E_["kick"], E_["guard"], VILL, .12, 1100),
        (E_["guard"], E_["stole"], SKYB, .11, 1900), (E_["stole"], E_["swung"], SAD, .11, 1400), (E_["swung"], E_["s_house"], TENSE, .12, 1700), (E_["s_house"], E_["noarm"], SAD, .1, 1500), (E_["noarm"], E_["transform"], HERO2, .12, 2200), (E_["transform"], E_["burn"], OMEN, .14, 1600), (E_["burn"], E_["wrapped"], TENSE, .13, 1900), (E_["wrapped"], E_["silence"], HERO2, .13, 2700),
        (E_["silence"], E_["jump"], SAD, .1, 1700), (E_["jump"], E_["home"], HERO, .13, 2900), (E_["home"], E_["oldman"], HERO2, .12, 2500), (E_["oldman"], E_["pulled"], SAD, .09, 1400), (E_["pulled"], E_["castle"], CALM2, .11, 2300), (E_["castle"], E_["pillow"], HOME, .12, 2700), (E_["pillow"], DUR, HOME, .09, 1700)]
for t0, t1, ns, amp, cut in cues:
    place(music, pad(ns, max(0.5, t1 - t0), amp, cut), t0)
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
for a0, a1, arp, step, g in ((0.05, E_["common"], [62, 65, 69, 74, 77, 74, 69, 65], 0.2, .055), (E_["common"], E_["turn"], [62, 69, 74, 77, 81, 77, 74, 69], 0.23, .05), (E_["this"], E_["past"], [70, 74, 77, 82, 77, 74], 0.28, .05), (E_["past"], E_["rules"], [58, 65, 70, 74, 77, 74, 70, 65], 0.24, .05), (E_["rule"], E_["duel"], [62, 65, 69, 74, 69, 65], 0.3, .05),
                             (E_["quiet"], E_["balcony"], [62, 69, 74, 69], 0.3, .045), (E_["couldnt"], E_["kick"], [57, 60, 64, 69], 0.32, .05), (E_["guard"], E_["stole"], [70, 74, 77, 82, 86, 82, 77, 74], 0.22, .055), (E_["stole"], E_["who"], [58, 62, 65, 70, 65, 62], 0.34, .05), (E_["s_house"], E_["noarm"], [58, 65, 70, 74, 70, 65], 0.36, .055),
                             (E_["wrapped"], E_["silence"], [70, 74, 77, 82, 86, 89, 86, 82], 0.15, .055), (E_["silence"], E_["jump"], [62, 65, 70, 74], 0.36, .05), (E_["home"], E_["oldman"], [70, 74, 77, 82, 86, 89], 0.14, .05), (E_["oldman"], E_["pulled"], [58, 62, 65, 70], 0.4, .045), (E_["pulled"], E_["pillow"], [65, 69, 72, 77, 81, 77, 72, 69], 0.2, .055), (E_["pillow"], DUR - .5, [74, 78, 81, 86, 81, 78], 0.26, .055)):
    tt0, k = a0, 0
    while tt0 < a1:
        place(music, harp(note(arp[k % len(arp)]), g), tt0); k += 1; tt0 += step
for a0, seq, g in ((0.1, [(62, .7), (69, .7), (74, 1.3)], .05), (E_["legend"], [(65, .5), (70, .5), (74, 1.3)], .05), (E_["past"], [(58, .8), (65, .8), (70, 1.4)], .05), (E_["duel"], [(65, .35), (65, .35), (72, 1.1)], .055), (E_["claw"], [(62, .6), (65, .6), (69, .6), (74, 1.4)], .07), (E_["drop"], [(62, .7), (69, .7), (74, .7), (77, .7), (81, 1.6)], .07),
                   (E_["guard"], [(70, .7), (74, .7), (77, 1.6)], .05), (E_["noarm"], [(58, .8), (62, .8), (65, .8)], .06), (E_["wrapped"], [(70, .8), (74, .8), (77, .8), (82, 1.8)], .08), (E_["jump"], [(62, .4), (65, .4), (69, .4), (74, .5), (77, .5), (81, 1.2)], .075), (E_["home"], [(74, .5), (77, .5), (82, 1.4)], .065), (E_["castle"], [(66, .5), (69, .5), (74, 1.8)], .06)):
    x = a0
    for m, ln in seq: place(music, horn(m, ln + .25, g), x); place(music, horn(m - 12, ln + .25, g * .6), x); x += ln
for ns, a, b, g in (([38, 45, 50], E_["black"], E_["this"], .5), ([43, 50, 55], E_["balcony"], E_["night"], .4), ([38, 45, 50, 53], E_["night"], E_["askblade"], .4), ([50, 57, 62, 65], E_["claw"], E_["quiet"], .4), ([38, 50, 57, 62], E_["drop"], E_["couldnt"], .45), ([43, 50, 58], E_["drew"], E_["guard"], .4), ([38, 45, 50, 57, 62], E_["all"], E_["burn"], .7),
                    ([46, 53, 58, 65, 70], E_["wrapped"], E_["silence"], .7), ([50, 57, 62, 69], E_["jump"], E_["home"], .55), ([46, 58, 65, 70, 74], E_["home"], E_["oldman"], .5), ([50, 57, 62, 66], E_["castle"], E_["pillow"], .4)):
    choir(ns, a, b - a, g * .3)
for t0, t1, bpm, g, pat in ((0.0, E_["turn"], 112, .15, "x.o."), (E_["black"], E_["this"], 72, .28, "x..."), (E_["past"], E_["rules"], 96, .2, "x.oo"), (E_["duel"], E_["dive"], 120, .2, "x.o.xxo."), (E_["dive"], E_["quiet"], 152, .26, "xoxxoxxo"), (E_["night"], E_["askblade"], 88, .28, "x.x."), (E_["drop"], E_["house"], 156, .28, "x.oox.oo"), (E_["house"], E_["couldnt"], 80, .28, "x."),
                            (E_["kick"], E_["drew"], 84, .22, "x..o"), (E_["swung"], E_["s_house"], 150, .27, "xoxx"), (E_["noarm"], E_["transform"], 132, .2, "x.xoxxxo"), (E_["transform"], E_["burn"], 76, .34, "x."), (E_["burn"], E_["broke"], 150, .27, "x.oox.oo"), (E_["jump"], E_["shatter"], 168, .28, "xoxxoxxo"), (E_["pulled"], E_["pillow"], 116, .15, "x.o.")):
    tt0, k = t0, 0
    while tt0 < t1:
        c = pat[k % len(pat)]
        if c != ".": taiko(tt0, g if c == "x" else g * .6, c == "o")
        k += 1; tt0 += 30 / bpm
for t0, t1 in ((E_["turn"], E_["black"]), (E_["tier"], E_["forbidden"]), (E_["full"], E_["duel"]), (E_["said"], E_["claw"]), (E_["caught"], E_["threw"]), (E_["bladeword"], E_["drop"]), (E_["ran"], E_["cut"]), (E_["before"], E_["onsword"]), (E_["drew"], E_["shaking"]), (E_["noblade"], E_["transform"]), (E_["knees"], E_["wrapped"]), (E_["oneclaw"], E_["shatter"])):
    n = int(max(.2, t1 - t0) * SR); tt = np.linspace(0, 1, n)
    place(music, (lp(rng.standard_normal(n), 3500) * tt ** 3 * .08 + np.sin(2 * np.pi * np.cumsum(180 + 620 * tt ** 2) / SR) * tt ** 2 * .04).astype(np.float32), t0)
for k in (E_["mine"], E_["forbidden"], E_["this"], E_["claw"], E_["drop"], E_["cut"], E_["onsword"], E_["because"], E_["transform"], E_["silence"], E_["shatter"]):
    i = int((k - 0.14) * SR); music[i:i + int(0.14 * SR)] *= np.linspace(1, 0.05, int(0.14 * SR))
_tt = np.arange(N) / SR
music *= np.interp(_tt, [0, E_["silence"] - .1, E_["silence"] + .2, E_["jump"] - .3, E_["jump"], DUR], [1, 1, .55, .55, 1, 1]).astype(np.float32)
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
# the hook and the tiers
crowd(sfx, 0, 2.6, .16); fire(sfx, 0, 2.6, .12); place(sfx, boom(.6, 80, 30, 1.6), 0.02); shimmer(0.02, 2, .4, 40); roar(sfx, .1, 1.2, .16); magic(E_["every"], .05); screech(E_["guardian"], .06); flap(E_["guardian"], 1.2, 4, .08)
place(sfx, boom(.75, 60, 26, 2), E_["mine"]); growl(E_["mine"] + .1, 1.2, .3); pop(E_["cat"] + .1, .1); mew(E_["cat"] + .55, .07)
for k, w in enumerate(("common", "rare", "epic", "legend")): thump(E_[w], .5 + .07 * k); magic(E_[w], .05 + .01 * k); shimmer(E_[w] + .1, 1, .18 + .07 * k, 16 + 7 * k); place(sfx, boom(.35 + .08 * k, 70, 30, 1.3), E_[w])
growl(E_["wolf"], .9, .24, 110); clang(sfx, E_["teeth"] + .1, .16); splash(sfx, E_["shark"], .3, 1.6); swirl(sfx, E_["swims"] - .3, 1.8, .14); bubbles(sfx, E_["swims"], 1.2, 14, .05)
flap(E_["griffin"], 1.0, 4, .12); screech(E_["griffin"] + .1, .08); lightning_hit(E_["breathes"] + .15, .6); lightning_hit(E_["breathes"] + .7, .45); fireball(sfx, E_["phoenix"], .35); fire(sfx, E_["phoenix"], 2.0, .32); screech(E_["phoenix"] + .2, .08, 1.0); shimmer(E_["never"], 1.2, .4, 30)
# my turn
crowd(sfx, E_["turn"], 1.0, .1); steps(sfx, E_["turn"], E_["black"], .3, .3); place(sfx, boom(.8, 55, 24, 2.2), E_["black"]); wind(E_["black"], E_["this"] - E_["black"], .1); rumble(sfx, E_["black"], 2.6, .3); lightning_hit(E_["red"] + .1, .5); heart(E_["tier"], .4); heart(E_["tier"] + .55, .45); place(sfx, boom(1, 70, 24, 2.4), E_["forbidden"]); lightning_hit(E_["forbidden"] + .05, .6)
place(sfx, noise_burst(.5, 300, 6, .22), E_["this"] - .15); pop(E_["this"] + .1, .12); mew(E_["this"] + .45, .08); laughs(E_["this"] + .5, .9, .1); mew(E_["grim"] + .5, .06); ting(sfx, E_["horn"] + .3, .08); crowd(sfx, E_["knew"], 1.6, .12); heart(E_["knew"] + .6, .3)
# a hundred years ago
wind(E_["past"], 3, .06); growl(E_["past"] + .4, 1.4, .3); clang(sfx, E_["beat"], .22); cut(E_["beat"], .35); beamsnd(E_["sealed"], 1.0, .16); clang(sfx, E_["sealed"] + .6, .12); cheer(sfx, E_["rules"], 1.6, .2); templebell(E_["rules"], .16); place(sfx, boom(.4, 50, 28, 1.6), E_["aged"])
mew(E_["rule"] + .2, .06); magic(E_["borrow"], .06); fire(sfx, E_["borrow"], 1.2, .14); 
for k in range(3): place(sfx, boom(.35 + .15 * k, 90 - 15 * k, 30, 1), E_["grows"] + .7 + k * .28); 
rumble(sfx, E_["full"], 2, .3); cracks(sfx, E_["full"] + .5, E_["full"] + 1.7, 36, .35); growl(E_["full"] + .8, 1.4, .34, 55)
# the duel
cheer(sfx, E_["duel"], 4.2, .28); templebell(E_["duel"], .16); screech(E_["hehad"], .09); flap(E_["hehad"], .9, 4, .1); lightning_hit(E_["spear"] + .3, .45); crackle(E_["spear"], 1.6, .1); laughs(E_["laugh"], 1.7, .3); clatter(sfx, E_["dropped"] + .4, 4, .08, .12)
whoosh(sfx, E_["dive"] + .3, .3); screech(E_["dive"], .1); flap(E_["dive"], .8, 5, .12); pop(E_["jumped"] + .1, .09); thump(E_["jumped"] + .45, .3); mew(E_["said"], .07)
fireball(sfx, E_["claw"], .4); magic(E_["claw"], .07); fire(sfx, E_["claw"], 3.4, .3); lightning_hit(E_["caught"] + .1, .6); crackle(E_["caught"], 1.0, .18); whoosh(sfx, E_["threw"] + .1, .3); lightning_hit(E_["threw"] + .35, .8)
screech(E_["crash"], .1); stomp(E_["wall"], 1.0); wood_crash(sfx, E_["wall"], .6); rumble(sfx, E_["wall"], 1.2, .35); clatter(sfx, E_["wall"] + .3, 16, .4, .16); wind(E_["quiet"], 1.6, .05); growl(E_["wolfsize"] + .3, 1.1, .3, 90); place(sfx, boom(.55, 52, 26, 1.8), E_["smile"]); crowd(sfx, E_["wolfsize"], 1.6, .08)
# the giant
wind(E_["night"], 4.2, .07); 
for k in range(3): stomp(E_["night"] + .2 + k * .85, .7 + .1 * k)
templebell(E_["night"] + .5, .2); templebell(E_["climbed"] + .5, .2); scream(E_["climbed"], 1.8, .14); wood_crash(sfx, E_["climbed"] + .5, .45); fire(sfx, E_["mark"], 1.6, .2); roar(sfx, E_["mark"], 1.7, .4, 120, 50); magic(E_["mark"] + .1, .04, 900, 300)
screech(E_["swat"], .11); whoosh(sfx, E_["swat"] + .45, .4); stomp(E_["swat"] + .5, .8); shimmer(E_["swat"] + .6, 1, .3, 24); stomp(E_["crush"] + .35, 1.0); wood_crash(sfx, E_["crush"] + .4, .6); rumble(sfx, E_["crush"] + .3, 1.6, .4); clatter(sfx, E_["crush"] + .6, 20, .4, .18); growl(E_["askblade"] + .1, .9, .24, 100)
lightning_hit(E_["drop"], .7); whoosh(sfx, E_["drop"] + .6, .4); stomp(E_["drop"] + .95, .9); blade(E_["drop"] + .95, .3, 1.2); magic(E_["taller"], .06); blade(E_["taller"] + .3, .2); steps(sfx, E_["ran"], E_["cut"], .16, .5); rumble(sfx, E_["ran"], 1.2, .25); whoosh(sfx, E_["cut"] + .1, .4); cut(E_["cut"] + .3, .6); stomp(E_["cut"] + .55, 1.0); rumble(sfx, E_["cut"] + .7, 1.6, .5); clatter(sfx, E_["cut"] + .9, 26, .5, .2)
stomp(E_["house"] + .2, .9); growl(E_["house"] + .4, 1.5, .4, 50); heart(E_["couldnt"], .3); magic(E_["golden"], .04, 700, 1500, .8); place(sfx, boom(.5, 52, 26, 1.6), E_["before"]); blade(E_["onsword"], .28, 1.1); place(sfx, boom(.7, 60, 26, 2), E_["onsword"])
# the throne room
stomp(E_["kick"] + .35, 1.0); wood_crash(sfx, E_["kick"] + .35, .6); creak(sfx, E_["kick"] + .6, .14); wind(E_["kick"] + .5, 3, .06); steps(sfx, E_["kick"] + .9, E_["stand"], .3, .35); place(sfx, boom(.4, 50, 28, 1.6), E_["stand"]); stomp(E_["sent"] + .3, .6); roar(sfx, E_["sent"] + .2, 1.0, .2); growl(E_["everymon"], .9, .25); screech(E_["everymon"] + .5, .06)
blade(E_["drew"] + .1, .4, 1.4); beamsnd(E_["drew"] + .4, 1.4, .1); shimmer(E_["drew"] + .3, 1.4, .3, 30); heart(E_["shaking"], .4); heart(E_["shaking"] + .5, .4); clatter(sfx, E_["shaking"], 18, .3, .06); place(sfx, boom(.8, 58, 24, 2.2), E_["because"]); ting(sfx, E_["hishorn"], .12)
shimmer(E_["guard"], 2.4, .3, 34); wind(E_["guard"], 2.6, .05); cut(E_["stole"] + .55, .4); growl(E_["stole"] + .9, .9, .2, 120); crowd(sfx, E_["told"], 1.6, .22); clang(sfx, E_["who"], .08)
cut(E_["swung"], .5); clang(sfx, E_["infront"] + .2, .35); lightning_hit(E_["infront"] + .2, .5); 
for k in range(3): cut(E_["smaller"] + .05 + k * .42, .35); clang(sfx, E_["smaller"] + .15 + k * .42, .22)
for k, w in enumerate(("s_house", "s_wolf", "s_cat")): cut(E_[w] - .08, .4); clang(sfx, E_[w], .3); place(sfx, sweep(700 + 300 * k, 260 + 150 * k, .35, .06), E_[w] + .05)
mew(E_["s_cat"] + .3, .06); clatter(sfx, E_["barely"], 5, .3, .05); mew(E_["standing"], .06); heart(E_["seal"], .3); mew(E_["no"] + .1, .06); wind(E_["seal"], 5.4, .05); shimmer(E_["letthem"], 1.6, .22, 18)
magic(E_["noarm"], .06); fire(sfx, E_["noarm"], 1.2, .2); blade(E_["noblade"], .2, 1); cracks(sfx, E_["all"], E_["transform"], 46, .5); shatter(sfx, E_["transform"] - .1, .6); place(sfx, boom(1.2, 60, 22, 3), E_["transform"]); lightning_hit(E_["transform"], .8); roar(sfx, E_["transform"] + .1, 2.2, .6, 130, 45); rumble(sfx, E_["transform"] - .4, 2.6, .5); wood_crash(sfx, E_["transform"] + .1, .5)
scream(E_["scream"], 1.7, .36); stomp(E_["scream"] + .3, .9); beamsnd(E_["burn"] + .3, .9, .12); beamsnd(E_["fired"], E_["silence"] - E_["fired"] - .5, .26); whoosh(sfx, E_["fired"] + .1, .35); stomp(E_["knees"] + .75, 1.1); rumble(sfx, E_["knees"] + .7, 1.2, .4); scream(E_["at"], 1.6, .2)
flap(E_["wrapped"], 1.6, 2.4, .3); whoosh(sfx, E_["wrapped"] + .3, .4); whoosh(sfx, E_["wrapped"] + 1.0, .3); lightning_hit(E_["broke"] + .15, .8); shimmer(E_["broke"], 1.6, .6, 70); place(sfx, boom(1, 70, 26, 2.2), E_["broke"] + .15); growl(E_["broke"] + .3, 1.1, .3, 50); wind(E_["silence"], 1.7, .06); heart(E_["silence"] + .3, .25)
steps(sfx, E_["jump"], E_["jump"] + .5, .13, .4); whoosh(sfx, E_["jump"] + .6, .4); fireball(sfx, E_["oneclaw"], .4); clang(sfx, E_["oneclaw"] + .1, .3); blade(E_["oneblade"], .34, 1); clang(sfx, E_["oneblade"] + .1, .35); cut(E_["onecut"], .7); lightning_hit(E_["onecut"] + .1, .6)
shatter(sfx, E_["shatter"] + .05, 1.0); place(sfx, boom(1, 80, 26, 2.2), E_["shatter"] + .05); magic(E_["home"], .07, 400, 1800, 1.0); bell(sfx, E_["home"] + 1.0, .16); shimmer(E_["home"] + .9, 1.2, .45, 36); place(sfx, sweep(1200, 200, 1.4, .05), E_["years"]); wind(E_["years"], 2.4, .09); clatter(sfx, E_["oldman"] + .3, 4, .1, .1); wind(E_["oldman"], 2.8, .05)
rumble(sfx, E_["pulled"], 1.4, .3); creak(sfx, E_["pulled"] + .2, .14); stomp(E_["pulled"] + 1.15, .9); cheer(sfx, E_["kids"], 3.0, .26); clatter(sfx, E_["kids"], 12, .3, .1); shimmer(E_["thistime"], 1.6, .3, 26); birds(E_["pulled"], 5.5, .022); stomp(E_["castle"] + .2, .7); roar(sfx, E_["castle"] + .3, 1.2, .2, 110, 60); cheer(sfx, E_["castle"] + .2, 2.2, .24); flap(E_["any"], 1, 2.5, .16)
hoot(E_["pillow"] + .3, .03); mew(E_["pillow"] + .95, .05); fire(sfx, E_["pillow"], DUR - E_["pillow"] - .1, .05); shimmer(E_["pillow"] + .2, 1.4, .2, 14)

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

