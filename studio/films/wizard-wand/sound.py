"""Timeline + soundtrack for "The Wand Nobody Wanted" (copied from perfect-test and edited for this film).

Places the narration lines with pauses and story beats, writes timeline.js (line times, beats, word captions) and
renders the score + sound effects + voice mix to audio.wav.
Run: python3 films/wizard-wand/sound.py [master_gain_dB]   (aim for about -14.5 LUFS; it prints the loudness)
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
_PAUSE = {1: .1, 4: .04, 8: .06, 10: .1, 12: .14, 16: .06, 17: .08, 18: .14, 20: .06, 22: .06, 23: .08, 24: .1, 25: .06, 26: .16,
          29: .06, 31: .08, 35: .1, 36: .1, 37: .06, 39: .08, 40: .1, 42: .16, 44: .06, 46: .06, 47: .06, 48: .04, 52: .04, 53: .06,
          55: .12, 56: .06, 59: .06}
SEQ = [("P", 0.1, 0)] + [("L", i, _PAUSE.get(i, 0.03)) for i in range(1, 61)] + [("P", 0.6, 0), ("B", "card", 0), ("P", 0.15, 0)]

R_, Y_, C_, G_, P_, O_, K_ = "#ff4a3d", "#ffd23f", "#7fe9ff", "#4dff7a", "#ff8ad8", "#ff9a3c", "#b9a6ff"
COLORS = {1: {"wand": Y_, "picks": Y_, "tenth": C_, "birthday": C_, "cracked": O_, "stick": O_, "nobody": R_, "wanted": R_},
  2: {"wand": Y_, "ceremony": Y_, "great": C_, "hall": C_, "spellhollow": K_, "academy": K_},
  3: {"thousand": Y_, "wands": Y_, "float": C_, "glowing": P_, "color": G_, "imagine": P_},
  4: {"one": C_, "step": C_, "wand": Y_, "flies": Y_, "hand": G_},
  5: {"red": R_, "braids": R_, "ice": C_, "frosted": C_, "floor": C_},
  6: {"tiny": P_, "pure": O_, "fire": O_, "big": O_, "barely": R_},
  7: {"draven": R_, "headmasters": K_, "favorite": K_, "black": K_, "blood": R_, "red": R_, "crystal": R_, "lightning": Y_, "crackled": Y_},
  8: {"pip": G_, "silver": C_, "sparkled": C_, "stars": Y_, "clapped": G_},
  9: {"turn": Y_, "raised": C_, "hand": C_, "waited": K_},
  10: {"nothing": R_, "not": R_, "one": R_, "wand": R_},
  11: {"dusty": K_, "box": K_, "cracked": O_, "brown": O_, "stick": O_, "rolled": Y_, "bumped": Y_, "shoe": Y_},
  12: {"whole": R_, "hall": R_, "exploded": R_, "laughter": R_},
  13: {"spellhollow": K_, "floating": C_, "city": C_, "towers": Y_, "giant": P_, "glowing": P_, "crystals": P_},
  14: {"brooms": O_, "zip": O_, "rooftops": Y_, "owls": C_, "letters": C_, "staircases": P_, "move": P_},
  15: {"tallest": Y_, "tower": Y_, "headmaster": K_, "grimvale": R_, "powerful": R_, "wizard": R_},
  16: {"stick": O_, "one": Y_, "second": Y_, "stopped": R_, "smiling": R_},
  17: {"burn": R_, "stick": O_, "worthless": R_},
  18: {"didnt": G_, "warm": O_, "alive": Y_},
  19: {"morning": Y_, "grimvale": R_, "duel": R_, "draven": R_},
  20: {"never": R_, "lost": R_, "duel": R_},
  21: {"fired": R_, "first": R_, "red": R_, "lightning": R_, "car": O_},
  22: {"waved": C_, "stick": O_, "one": Y_, "tiny": Y_, "spark": Y_, "laughed": R_},
  23: {"blast": R_, "slammed": R_, "threw": R_, "arena": O_},
  24: {"draven": R_, "raised": R_, "final": R_, "blast": R_},
  25: {"grabbed": O_, "both": O_, "hands": O_, "screamed": R_, "golden": Y_, "light": Y_, "bright": Y_, "knocked": G_, "draven": R_, "out": G_, "arena": G_},
  26: {"total": C_, "silence": C_, "pip": G_, "cheering": G_, "everyone": Y_},
  27: {"night": C_, "grimvale": R_, "forbidden": P_, "library": P_, "alone": R_},
  28: {"maze": Y_, "floating": C_, "staircases": C_, "bottomless": R_, "pit": R_, "darkness": K_},
  29: {"stepped": C_, "stairs": Y_, "moving": Y_},
  30: {"vanished": R_, "foot": R_, "another": R_, "jumped": G_, "staircase": C_, "spun": O_, "flipped": O_},
  31: {"books": P_, "flew": P_, "snapped": R_, "angry": R_, "birds": R_},
  32: {"bottom": K_, "glowing": Y_, "book": Y_, "stone": C_, "table": C_},
  33: {"staff": G_, "living": G_, "oak": G_, "light": Y_, "first": Y_, "wand": Y_},
  34: {"big": O_, "letters": O_, "snapped": R_, "lost": R_, "hundred": R_, "years": R_},
  35: {"crack": O_, "stick": O_, "matched": Y_, "drawing": Y_, "perfectly": G_},
  36: {"run": R_, "floor": R_, "dropped": R_, "away": R_},
  37: {"fell": R_, "crystal": P_, "caves": P_, "city": C_, "landed": O_, "dragon": R_},
  38: {"huge": R_, "purple": P_, "scales": P_, "eyes": Y_, "burning": O_, "gold": Y_, "smoke": K_, "nose": K_},
  39: {"roared": R_, "loud": R_, "crystals": P_, "cracked": R_},
  40: {"lifted": C_, "stick": O_, "hand": R_, "shaking": R_},
  41: {"didnt": G_, "attack": G_, "bowed": Y_, "huge": P_, "head": P_},
  42: {"grand": P_, "dragon": P_, "bows": Y_, "true": Y_, "owner": Y_, "first": Y_, "wand": Y_},
  43: {"slow": K_, "clapping": K_, "echoed": K_, "cave": K_},
  44: {"grimvale": R_, "floated": K_, "darkness": K_, "eyes": R_, "glowing": R_, "red": R_},
  45: {"hundred": R_, "years": R_, "snapped": R_, "wand": Y_, "stronger": R_},
  46: {"hid": K_, "pieces": K_, "wand": Y_, "box": Y_, "rolled": Y_},
  47: {"cracked": O_, "stick": O_, "never": Y_, "accident": Y_, "waiting": C_, "brave": G_, "enough": G_, "keep": G_},
  48: {"give": R_, "me": R_},
  49: {"grimvale": R_, "blasted": R_, "storm": R_, "red": R_, "lightning": R_},
  50: {"held": C_, "stick": O_, "first": G_, "time": G_, "wasnt": G_, "scared": G_},
  51: {"crack": Y_, "glow": Y_, "roots": G_, "leaves": G_, "burst": G_, "wood": O_},
  52: {"grew": G_, "tall": G_, "staff": G_, "living": G_, "oak": G_, "blazing": Y_, "golden": Y_, "light": Y_},
  53: {"red": R_, "lightning": R_, "bounced": Y_, "straight": Y_, "back": Y_, "grimvale": R_},
  54: {"dragon": P_, "roared": P_, "fire": O_, "pip": G_, "draven": R_, "wands": Y_, "side": G_},
  55: {"grimvales": R_, "wand": R_, "shattered": R_, "dark": K_, "shrank": C_, "tiny": C_, "harmless": C_},
  56: {"dragon": P_, "flew": P_, "caves": P_, "morning": Y_, "sky": Y_},
  57: {"whole": Y_, "city": Y_, "spellhollow": K_, "waiting": G_, "streets": G_},
  58: {"grimvale": R_, "locked": R_, "tower": K_, "forever": R_},
  59: {"academy": K_, "new": G_, "protector": G_, "wand": Y_, "nobody": O_, "wanted": O_},
  60: {"best": Y_, "wand": Y_, "strongest": R_, "wizard": R_, "picks": G_, "bravest": G_}}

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
EV = {"hook": L0(1), "mine": W(1, "mine"), "ceremony": L0(2), "great": W(2, "in"), "wands": L0(3), "glowing": W(3, "glowing"), "step": L0(4), "flies": W(4, "and"),
      "ice": L0(5), "frost": W(5, "it"), "fire": L0(6), "fbig": W(6, "so"), "draven": L0(7), "dwand": W(7, "got"), "lightning": W(7, "lightning"),
      "pip": L0(8), "clap": W(8, "everyone"), "turn": L0(9), "raise": W(9, "i"), "wait": W(9, "and"), "nothing": L0(10), "notone": W(10, "not"),
      "box": L0(11), "roll": W(11, "rolled"), "bump": W(11, "bumped"), "laugh": L0(12), "exploded": W(12, "exploded"),
      "city": L0(13), "crystals": W(13, "held"), "brooms": L0(14), "owls": W(14, "owls"), "stairs": W(14, "staircases"),
      "tower": L0(15), "lives": W(15, "lives"), "powerful": W(15, "most"), "looked": L0(16), "stopsmile": W(16, "he", 1), "v1": L0(17),
      "warm": L0(18), "felt": W(18, "something"), "alive": W(18, "like"), "morning": L0(19), "against": W(19, "against"), "never": L0(20),
      "fired": L0(21), "ball": W(21, "a"), "wave": L0(22), "spark": W(22, "it"), "laughed": W(22, "the"), "slam": L0(23), "threw": W(23, "threw"),
      "raise2": L0(24), "grab": L0(25), "scream": W(25, "screamed"), "blast": W(25, "and"), "knocked": W(25, "knocked"),
      "silence": L0(26), "pipcheer": W(26, "then"), "everyone": W(26, "then", 1), "night": L0(27), "alone": W(27, "alone"),
      "lib": L0(28), "pit": W(28, "above"), "stepped": L0(29), "moving": W(29, "the", 1), "vanish": L0(30), "another": W(30, "then"),
      "jump": W(30, "i"), "spun": W(30, "spun"), "books": L0(31), "bsnap": W(31, "snapped"), "bottom": L0(32), "gbook": W(32, "a"),
      "picture": L0(33), "firstwand": W(33, "the"), "under": L0(34), "snapped": W(34, "snapped"), "match": L0(35), "matched": W(35, "matched"),
      "drop": L0(36), "dropw": W(36, "the"), "fall": L0(37), "landed": W(37, "and"), "dragon": W(37, "dragon"), "huge": L0(38), "eyes": W(38, "eyes"),
      "smoke": W(38, "smoke"), "roar": L0(39), "ccrack": W(39, "the"), "lift": L0(40), "shake": W(40, "my", 1), "bow": L0(41), "bowed": W(41, "it"),
      "grand": L0(42), "owner": W(42, "the", 1), "clap2": L0(43), "floats": L0(44), "redeyes": W(44, "his"), "v2": L0(45), "isnap": W(45, "i"),
      "v3": L0(46), "rolledto": W(46, "and"), "never2": L0(47), "brave": W(47, "it"), "v4": L0(48), "storm": L0(49), "hold": L0(50),
      "notscared": W(50, "and"), "glow": L0(51), "roots": W(51, "roots"), "grow": L0(52), "staff": W(52, "a"), "blazing": W(52, "blazing"),
      "bounce": L0(53), "back": W(53, "bounced"), "dfire": L0(54), "friends": W(54, "pip"), "shatter": L0(55), "dark": W(55, "his"),
      "shrank": W(55, "and"), "fly": L0(56), "sky": W(56, "out"), "citywait": L0(57), "locked": L0(58), "protector": L0(59), "kid": W(59, "the", 1),
      "moral": L0(60), "bravest": W(60, "it"), "end": L1(60) + 0.4}
beats.update({k: round(v, 3) for k, v in EV.items()})
with open(f"{FD}/timeline.js", "w") as f:
    f.write("// Generated by sound.py: narration line times, story beats and word captions.\n")
    f.write(f"export const DURATION = {DUR};\nexport const LINES = {json.dumps(lines)};\nexport const BEATS = {json.dumps(beats)};\n")
    f.write(f"export const CAPTIONS = {json.dumps(caps)};\n")
print("events", {k: round(v, 2) for k, v in EV.items()})
E_ = beats

# ---------------- score ----------------
music = np.zeros(N, np.float32)
WONDER, WONDER2 = [41, 53, 57, 60, 64, 69], [43, 55, 59, 62, 66, 71]
MYST, MYST2 = [38, 50, 53, 57, 62], [36, 48, 51, 55, 58]
OMEN, VILL, SAD = [33, 45, 48, 51, 54], [37, 44, 49, 52, 55], [38, 50, 53, 57, 60]
TENSE, RUN, DEEP = [38, 45, 50, 53], [40, 47, 52, 55, 59], [31, 43, 46, 50, 55]
HERO, HERO2, HOME = [36, 48, 55, 60, 64, 67], [41, 53, 57, 60, 65, 69], [43, 55, 59, 62, 67, 71]
cues = [(0, E_["ceremony"], MYST, .09, 1300), (E_["ceremony"], E_["turn"], WONDER, .09, 2000), (E_["turn"], E_["box"], SAD, .08, 1000),
        (E_["box"], E_["city"], OMEN, .08, 1200), (E_["city"], E_["tower"], WONDER2, .09, 2200), (E_["tower"], E_["warm"], VILL, .1, 900),
        (E_["warm"], E_["morning"], MYST2, .08, 1500), (E_["morning"], E_["grab"], TENSE, .1, 1300), (E_["grab"], E_["silence"], HERO, .11, 2600),
        (E_["silence"], E_["night"], HERO2, .08, 2000), (E_["night"], E_["vanish"], MYST, .09, 1100), (E_["vanish"], E_["bottom"], RUN, .1, 1700),
        (E_["bottom"], E_["drop"], MYST2, .09, 1600), (E_["drop"], E_["bow"], DEEP, .11, 900), (E_["bow"], E_["clap2"], WONDER, .09, 2000),
        (E_["clap2"], E_["storm"], VILL, .11, 900), (E_["storm"], E_["glow"], TENSE, .11, 1400), (E_["glow"], E_["shatter"], HERO, .12, 2800),
        (E_["shatter"], E_["fly"], HERO2, .1, 2400), (E_["fly"], E_["protector"], HOME, .11, 2800), (E_["protector"], DUR, HERO2, .1, 2600)]
for t0, t1, ns, amp, cut in cues:
    place(music, pad(ns, max(0.5, t1 - t0), amp, cut), t0)
def plink(f, g):
    n = int(1.6 * SR); tt = np.arange(n) / SR; e = np.exp(-tt * 3.2) * np.minimum(1, np.arange(n) / (0.004 * SR))
    return ((np.sin(2 * np.pi * f * tt) + 0.35 * np.sin(2 * np.pi * f * 2.01 * tt) * np.exp(-tt * 3)) * e * g).astype(np.float32)
for a0, a1, arp, step, g in ((0.2, E_["turn"], [69, 74, 76, 81, 76, 74], 0.25, .04), (E_["city"], E_["tower"], [72, 76, 79, 84, 79, 76], 0.22, .045),
                             (E_["night"], E_["vanish"], [62, 65, 69, 74, 69, 65], 0.32, .035), (E_["bow"], E_["clap2"], [69, 73, 76, 81, 76, 73], 0.24, .04),
                             (E_["glow"], E_["shatter"], [72, 76, 79, 84, 88, 84, 79, 76], 0.18, .05), (E_["fly"], DUR, [74, 78, 81, 86, 81, 78], 0.22, .05)):
    tt0, k = a0, 0
    while tt0 < a1:
        place(music, plink(note(arp[k % len(arp)]), g), tt0); k += 1; tt0 += step
for t0, t1, bpm, g in ((E_["morning"], E_["grab"], 128, .1), (E_["vanish"], E_["bottom"], 140, .11), (E_["drop"], E_["huge"], 110, .1),
                       (E_["storm"], E_["glow"], 150, .12), (E_["grow"], E_["shatter"], 132, .1)):
    tt0 = t0
    while tt0 < t1:
        place(music, boom(g, 60, 40, 0.6), tt0); tt0 += 60 / bpm
for t0, t1 in ((E_["turn"], E_["nothing"]), (E_["raise2"], E_["blast"]), (E_["under"], E_["snapped"]), (E_["lift"], E_["bowed"]), (E_["hold"], E_["grow"]), (E_["shatter"], E_["dark"])):
    n = int(max(.2, t1 - t0) * SR); tt = np.linspace(0, 1, n)
    place(music, (lp(rng.standard_normal(n), 3500) * tt ** 3 * .08 + np.sin(2 * np.pi * np.cumsum(180 + 620 * tt ** 2) / SR) * tt ** 2 * .04).astype(np.float32), t0)
for k in (E_["nothing"], E_["laugh"], E_["v1"], E_["blast"], E_["drop"], E_["bowed"], E_["v2"], E_["grow"], E_["dark"]):
    i = int((k - 0.12) * SR); music[i:i + int(0.12 * SR)] *= np.linspace(1, 0.05, int(0.12 * SR))
_tt = np.arange(N) / SR
music *= np.interp(_tt, [0, E_["nothing"] - .1, E_["nothing"], E_["box"], E_["silence"] - .05, E_["silence"], E_["pipcheer"], E_["clap2"] - .1, E_["clap2"], E_["floats"], DUR],
                   [1, 1, .3, 1, 1, .25, 1, 1, .4, 1, 1]).astype(np.float32)
i = int(E_["end"] * SR); music[i:] *= np.linspace(1, 0, N - i).clip(0, 1)
music = reverb(music, 3.2, 0.4)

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
# 1-12: the Wand Ceremony
shimmer(E_["hook"], 4, .25, 50); magic(E_["mine"] + .2, .04, 900, 300, .5)
crowd(sfx, E_["ceremony"], 3.4, .08); shimmer(E_["wands"], 3.5, .35, 70)
whoosh(sfx, E_["flies"] + .3, .14); magic(E_["flies"] + .5, .05)
whoosh(sfx, E_["ice"] + .6, .12); frost(E_["frost"], .18)
whoosh(sfx, E_["fire"] + .5, .12); fire(sfx, E_["fire"] + .8, 2.6, .35)
whoosh(sfx, E_["draven"] + .5, .12); crackle(E_["lightning"], 1.8, .1); place(sfx, boom(.3, 70, 35, 1.0), E_["dwand"])
whoosh(sfx, E_["pip"] + .5, .12); shimmer(E_["pip"] + 1.2, 1.6, .4, 40); cheer(sfx, E_["clap"], 1.6, .22)
place(sfx, sweep(300, 120, 1.2, .03), E_["wait"]); place(sfx, boom(.4, 55, 30, 1.5), E_["nothing"] + .05)
clatter(sfx, E_["box"] + .3, 6, .2, .15); x = E_["roll"]
while x < E_["bump"]:
    clatter(sfx, x, 1, .02, .12); x += .16
thump(E_["bump"] + .1, .18); laughs(E_["laugh"], 3.2, .3)
# 13-18: the floating city, the tower, Grimvale
wind(E_["city"], E_["tower"] - E_["city"], .08); shimmer(E_["crystals"], 2, .2, 20)
for k in range(3): whoosh(sfx, E_["brooms"] + .3 + k * .45, .1)
hoot(E_["owls"] + .2, .05); creak(sfx, E_["stairs"] + .3, .05)
place(sfx, boom(.35, 60, 30, 1.6), E_["lives"]); place(sfx, sweep(400, 90, 1.4, .04), E_["stopsmile"]); place(sfx, boom(.4, 50, 28, 1.6), E_["v1"])
place(sfx, sweep(200, 600, 1.2, .025), E_["felt"]); thump(E_["alive"] + .4, .12); thump(E_["alive"] + .75, .09)
# 19-26: the duel
crowd(sfx, E_["morning"], 3.5, .18); thump(E_["never"] + .3, .2)
crackle(E_["fired"], .9, .12); fireball(sfx, E_["ball"], .32); crackle(E_["ball"], 1.6, .1)
whoosh(sfx, E_["wave"] + .2, .08); place(sfx, sweep(1500, 2400, .15, .03), E_["spark"] + .2); laughs(E_["laughed"], 1.6, .22)
lightning_hit(E_["slam"] + .15, .7); thump(E_["threw"] + .7, .5)
crackle(E_["raise2"] + .2, 1.6, .14); place(sfx, sweep(200, 1200, 1.4, .05), E_["scream"])
place(sfx, boom(.9, 80, 25, 2.2), E_["blast"] + .2); shimmer(E_["blast"] + .2, 2, .5, 70); place(sfx, noise_burst(1.0, 500, 4, .3), E_["blast"] + .2)
thump(E_["knocked"] + .5, .5); crowd(sfx, E_["silence"] - .3, .3, .1); cheer(sfx, E_["pipcheer"], 1.2, .2); cheer(sfx, E_["everyone"], 3.0, .4)
# 27-35: the Forbidden Library
for k in range(3): steps(sfx, E_["night"] + .4 + k * .5, E_["night"] + .5 + k * .5, .5, .2)
wind(E_["lib"], 4, .05); place(sfx, sweep(260, 60, 2.0, .05), E_["pit"])
creak(sfx, E_["stepped"] + .3, .08); rumble(sfx, E_["moving"], 4, .25)
place(sfx, noise_burst(.3, 300, 8, .3), E_["vanish"] + .5); place(sfx, sweep(600, 150, .6, .04), E_["vanish"] + .6); place(sfx, noise_burst(.3, 300, 8, .3), E_["another"] + .1)
for k in range(3): thump(E_["jump"] + .2 + k * .55, .25)
flap(E_["books"], 2.8, 9, .1); clatter(sfx, E_["bsnap"], 8, .15, .2)
place(sfx, sweep(300, 1500, 1.5, .05), E_["gbook"]); shimmer(E_["gbook"] + .3, 2.5, .3, 40); rustle_t = E_["picture"]
place(sfx, noise_burst(.3, 1500, 6, .1), E_["picture"] + .1); place(sfx, boom(.45, 55, 28, 1.8), E_["snapped"]); place(sfx, sweep(200, 900, 1.4, .04), E_["match"]); ting(sfx, E_["matched"] + .2, .1)
# 36-44: the fall, the crystal caves, the dragon
rumble(sfx, E_["drop"], 1.6, .5); place(sfx, noise_burst(.8, 300, 5, .4), E_["dropw"]); whoosh(sfx, E_["fall"] + .2, .18); place(sfx, sweep(900, 200, 1.4, .05), E_["fall"])
thump(E_["landed"] + .2, .6); place(sfx, boom(.4, 50, 25, 2.0), E_["dragon"]); hiss(sfx, E_["smoke"], 1.8, .1)
roar(sfx, E_["roar"], 2.4, .55); tinkles(sfx, E_["ccrack"] + .2, 60, .4, .6); cracks(sfx, E_["ccrack"], E_["ccrack"] + .8, 30, .7)
place(sfx, sweep(500, 300, 1.4, .02), E_["shake"]); place(sfx, boom(.5, 50, 25, 2.0), E_["bowed"] + .1); shimmer(E_["owner"], 2.0, .35, 40)
for k in range(5): place(sfx, noise_burst(.05, 1500, 18, .35), E_["clap2"] + .2 + k * .55)
place(sfx, sweep(120, 60, 2.5, .06), E_["floats"]); place(sfx, boom(.5, 60, 30, 1.6), E_["redeyes"] + .2)
# 45-55: the twist and the final battle
place(sfx, boom(.4, 50, 25, 1.6), E_["isnap"] + .3); clatter(sfx, E_["isnap"] + .4, 3, .05, .3)
lightning_hit(E_["v4"] + .5, .5); crackle(E_["storm"], 2.5, .18); lightning_hit(E_["storm"] + .9, .6)
place(sfx, sweep(200, 1200, 2.0, .05), E_["notscared"]); place(sfx, sweep(150, 900, 2.0, .05), E_["glow"]); creak(sfx, E_["roots"], .1); creak(sfx, E_["roots"] + .4, .08)
for k in range(8): rustle(E_["roots"] + k * .15, .1) if False else place(sfx, bp(rng.standard_normal(int(.3 * SR)), 1500, 7000) * np.hanning(int(.3 * SR)) * .08, E_["roots"] + k * .15)
place(sfx, boom(.9, 90, 25, 2.4), E_["staff"]); shimmer(E_["blazing"], 2.5, .6, 80)
lightning_hit(E_["bounce"] + .2, .7); place(sfx, boom(.8, 80, 25, 2.0), E_["back"] + .3)
roar(sfx, E_["dfire"], 2.0, .5); fire(sfx, E_["dfire"] + .8, 2.4, .5); magic(E_["friends"] + .3, .06); magic(E_["friends"] + .8, .06, 500, 2400)
shatter(sfx, E_["shatter"] + .2, 1.0); place(sfx, sweep(600, 120, 1.0, .05), E_["dark"]); place(sfx, sweep(1200, 300, 1.2, .05), E_["shrank"] + .2)
# 56-60: the flight out, the city, the ending
flap(E_["fly"], 3.0, 2.2, .25); wind(E_["fly"], 5, .12); cheer(sfx, E_["citywait"], 3.4, .45); gate_t = E_["locked"]
place(sfx, boom(.6, 70, 30, 1.4), E_["locked"] + .8); clang(sfx, E_["locked"] + .8, .25); cheer(sfx, E_["kid"], 3.0, .4); shimmer(E_["moral"], 3.0, .4, 60)
bell(sfx, E_["bravest"], .12)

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

