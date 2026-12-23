"""Timeline + soundtrack for "In This Town, We Can Never STOP".

Places the narration lines with pauses, writes timeline.js (line times, the start of every word, captions) and
renders the score + sound effects + voice mix to audio.wav.
Run: python3 films/walking-town/sound.py [master_gain_dB] [--timeline]   (aim for about -14.5 LUFS; it prints the loudness)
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
_PAUSE = {1: .2, 2: .3, 3: .35, 4: .3, 5: .2, 6: .35, 7: .15, 8: .4, 9: .25, 10: .25, 11: .4, 12: .55, 13: .3, 14: .4, 15: .3, 16: .2, 17: .3, 18: .3, 19: .15, 20: .55, 21: .25, 22: .25, 23: .4, 24: .45, 25: .35, 26: .35, 27: .3, 28: .3, 29: .2, 30: .5, 31: .35, 32: .3,
          33: .3, 34: .4, 35: .4, 36: .35, 37: .3, 38: .3, 39: .3, 40: .25, 41: .2, 42: .25, 43: .45, 44: .75, 45: 1.0, 46: .3, 47: .3, 48: .25, 49: .5, 50: .25, 51: .3, 52: .4, 53: .3, 54: .5, 55: .4, 56: .3, 57: .25, 58: .5, 59: .4, 60: .3, 61: 1.1}
SEQ = [("P", 0.05, 0)] + [("L", i, _PAUSE.get(i, 0.2)) for i in range(1, len(TXT) + 1)]

G_, T_, R_, M_, Y_, P_ = "#ffd23f", "#7dffb0", "#ff5a4a", "#c8a0ff", "#ffb050", "#ff9ac8"      # bell gold, turtle, danger, monster, warm, funny
COLORS = {1: {"walks": T_, "giant": T_, "turtle": T_}, 2: {"pebble": T_, "step": T_, "bell": G_, "rings": G_}, 3: {"one": G_, "rule": G_, "carved": G_, "never": R_, "quiet": R_}, 4: {"never": R_, "stop": R_}, 5: {"bell": G_, "keeper": G_, "best": T_}, 6: {"mail": P_, "mailman": P_, "six": P_, "years": P_}, 7: {"desert": Y_, "snow": "#a8e0ff", "banana": G_},
  8: {"monkey": P_}, 9: {"mountain": M_, "always": R_}, 10: {"twelve": T_, "rang": G_, "bell": G_}, 11: {"stopped": R_, "answering": R_, "us": T_}, 12: {"pebble": T_, "wave": G_}, 13: {"milk": "#a8e0ff", "shaking": R_}, 14: {"no": R_, "stopped": R_, "pebble": T_}, 15: {"sand": Y_, "mountain": M_, "nothing": R_}, 16: {"bell": G_, "rope": G_}, 17: {"tooth": R_, "boat": R_},
  18: {"bitten": R_, "walking": T_}, 19: {"shadow": M_}, 20: {"mountain": M_, "closer": R_}, 21: {"pebble": T_, "running": R_, "that": M_}, 22: {"shells": M_, "eleven": M_, "dark": M_}, 23: {"towns": T_, "wearing": R_}, 24: {"shhh": M_, "quiet": M_}, 25: {"tooth": R_, "pull": G_}, 26: {"uncle": P_, "heart": P_}, 27: {"tooth": R_, "ran": T_}, 28: {"jammed": R_, "bell": G_}, 29: {"turtle": T_, "run": T_, "forty": Y_},
  30: {"overtaken": P_, "mailman": P_}, 31: {"monster": M_, "street": R_, "school": P_}, 32: {"didnt": R_}, 33: {"fell": R_, "pebble": T_, "egg": G_}, 34: {"lettuce": T_}, 35: {"stopped": R_, "ground": R_}, 36: {"hide": M_, "shell": M_, "all": R_}, 37: {"scares": R_, "hide": M_, "wears": R_, "forever": R_}, 38: {"pebble": T_}, 39: {"twelve": R_}, 40: {"bell": G_, "never": R_, "quiet": R_},
  41: {"rule": G_, "bell": G_}, 42: {"stuck": R_, "tooth": R_}, 43: {"rang": G_, "tooth": R_}, 44: {"bong": G_, "louder": G_}, 45: {"rang": G_, "back": G_}, 46: {"monster": M_, "no": R_, "quiet": R_}, 47: {"one": G_, "two": G_, "eleven": G_}, 48: {"hiding": T_, "somebody": G_}, 49: {"armor": T_, "stood": T_}, 50: {"stay": R_}, 51: {"eleven": T_, "turtles": T_}, 52: {"skinny": P_, "bald": P_}, 53: {"shells": T_},
  54: {"ran": R_}, 55: {"pebble": T_, "slept": T_, "chimneys": P_}, 56: {"ring": G_, "bell": G_, "eleven": T_}, 57: {"mailman": P_, "letter": P_, "grades": R_}, 58: {"failed": R_}, 59: {"pebble": T_, "wave": G_}, 60: {"twelve": T_, "giant": T_, "turtles": T_}, 61: {"never": R_, "stop": R_}}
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

# ---------------- score: desert town in D, Phrygian dominant (D Eb F# G A Bb C): oud, ney flute, darbuka and frame drums, a low choir for the king ----------------
T_ = {"up": W(1, "and"), "rule": L0(3), "drink": W(3, "drink"), "night": L0(4), "takes": W(4, "takes"), "cares": L0(5), "teach": L0(6), "class": W(6, "the"), "zuri": L0(7), "gone": W(7, "zuri"), "flower": W(7, "she"), "alive": L0(8), "tonight": W(8, "so"), "sand": L0(9), "down": L0(10), "pyr": L0(11), "tip": W(11, "that", 1), "home": L0(12), "guards": W(12, "and"),
      "bronze": L0(13), "still": L0(14), "silence": L1(14), "drip": L0(15), "angry": L0(16), "came": L0(17), "threw": W(17, "i"), "flew": W(17, "and"), "bsand": L0(18), "two": L0(19), "silver": L0(20), "faster": W(20, "it"), "swallow": L0(21), "smell": W(21, "it", 1), "gave": L0(22), "burst": L1(22) + .72, "oneleft": L0(23),
      "door": L0(24), "hundreds": L0(25), "front": W(25, "and"), "wall": L0(26), "eye": W(26, "one"), "uncoil": L1(26) + .1, "said": L0(27), "ifi": L0(28), "her": W(28, "if", 1), "pour": L0(29), "free": W(29, "zuri"), "laughed": L0(30), "mouth": L0(31), "zlaugh": W(31, "and"), "year": L0(32), "hear": W(32, "but"), "nap": L0(33), "mom": W(33, "mostly"), "yell": L0(34),
      "hiding": L0(35), "tail": W(35, "hes"), "sea": L0(36), "trying": W(36, "and"), "sends": L0(37), "wedrink": W(37, "and"), "thats": L0(38), "struck": L0(39), "throw": W(39, "zuri"), "fly": W(39, "me"), "jam": W(39, "cup") + .1, "stops": L1(39) + .25, "crack": L1(39) + .85, "done": L0(40), "isaid": L0(41), "flood": L1(41) + .05,
      "scales": L0(42), "sm1": W(42, "smaller"), "sm2": W(42, "smaller", 1), "sm3": W(42, "smaller", 2), "wash": L0(43), "teacher": W(43, "even"), "homework": W(43, "he"), "push": L0(44), "rise": W(44, "up"), "now": L0(45), "flowers": W(45, "and"), "week": L0(46), "tiny": W(46, "and"), "squeak": L0(47), "sleeps": L0(48), "cat": W(48, "my", 1), "noodle": W(48, "thinks"), "last": L0(49), "ldrink": W(49, "drink")}
E_ = T_
music = np.zeros(N, np.float32)
CALM, WARM, SAD = [50, 57, 62, 66, 69], [43, 55, 59, 62, 67], [43, 50, 55, 58, 62]
OMEN, KING, MYST = [38, 45, 50, 51, 57], [38, 44, 50, 51, 54], [39, 46, 51, 55, 58]
HERO, HERO2, SEA = [50, 57, 62, 66, 69, 74], [48, 55, 60, 64, 67, 72], [43, 50, 59, 62, 67, 71, 74]
cues = [(0, "up", KING, .15, 1700), ("up", "rule", CALM, .12, 2200), ("rule", "night", OMEN, .12, 1300), ("night", "takes", OMEN, .13, 900), ("takes", "cares", KING, .15, 1500), ("cares", "teach", CALM, .10, 1600), ("teach", "class", OMEN, .12, 1200), ("class", "zuri", WARM, .13, 2700), ("zuri", "gone", WARM, .11, 2000), ("gone", "flower", KING, .13, 1200), ("flower", "tonight", SAD, .11, 1700),
        ("tonight", "sand", MYST, .11, 1300), ("sand", "down", OMEN, .14, 1300), ("down", "pyr", KING, .14, 2100), ("pyr", "home", HERO, .16, 3000), ("home", "bronze", KING, .14, 1600), ("bronze", "still", OMEN, .11, 900), ("still", "silence", OMEN, .06, 500), ("came", "bsand", KING, .15, 2200), ("bsand", "silver", HERO, .13, 2600), ("silver", "swallow", MYST, .14, 2500), ("swallow", "gave", OMEN, .10, 600), ("burst", "door", HERO2, .13, 2600),
        ("door", "front", MYST, .14, 1800), ("front", "wall", SAD, .11, 1400), ("wall", "eye", OMEN, .08, 600), ("uncoil", "ifi", KING, .16, 1600), ("ifi", "pour", SAD, .11, 1300), ("pour", "laughed", SEA, .13, 2600), ("laughed", "zlaugh", KING, .15, 1700), ("zlaugh", "nap", WARM, .11, 2100), ("nap", "yell", CALM, .09, 900), ("yell", "hiding", KING, .15, 2000), ("hiding", "sea", MYST, .11, 1400), ("sea", "sends", MYST, .13, 1900), ("sends", "thats", HERO2, .12, 2100), ("thats", "struck", KING, .13, 1000),
        ("struck", "stops", HERO, .15, 2900), ("crack", "done", OMEN, .11, 900), ("done", "isaid", KING, .11, 1000), ("isaid", "flood", CALM, .08, 1200), ("flood", "scales", SEA, .19, 3600), ("scales", "wash", HERO, .15, 3000), ("wash", "push", WARM, .13, 2700), ("push", "now", HERO, .16, 3200), ("now", "week", SEA, .14, 2900), ("week", "squeak", WARM, .10, 2100), ("squeak", "sleeps", OMEN, .08, 1500), ("sleeps", "last", WARM, .10, 2200), ("last", None, KING, .12, 1300)]
at = lambda k: DUR if k is None else E_[k] if isinstance(k, str) else k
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
def oud(m, g):
    """a plucked desert lute: two strings a hair apart, woody attack"""
    n = int(1.1 * SR); tt = np.arange(n) / SR; o = np.zeros(n)
    for d in (-.05, .05):
        f = note(m + d) * (1 + .010 * np.exp(-tt * 26)); ph = 2 * np.pi * np.cumsum(f) / SR
        o += sum(np.sin(k * ph) / k ** 1.25 * np.exp(-tt * (3.2 + 1.7 * k)) for k in range(1, 8))
    o += lp(rng.standard_normal(n), 1800) * np.exp(-tt * 90) * 1.2
    return (o * np.minimum(1, tt / .002) * g * .5).astype(np.float32)
def dum(t0, g=.3): place(music, boom(g, 120, 58, .5), t0)
def tek(t0, g=.2):
    n = int(.09 * SR); tt = np.arange(n) / SR
    place(music, ((np.sin(2 * np.pi * 410 * tt) * .5 + bp(rng.standard_normal(n), 1500, 6500)) * np.exp(-tt * 62) * g * .55).astype(np.float32), t0)
def riq(t0, g=.08):
    n = int(.13 * SR); tt = np.arange(n) / SR
    place(music, (hp(rng.standard_normal(n), 5200) * np.exp(-tt * 34) * g).astype(np.float32), t0)
D1 = [62, 63, 66, 67, 69, 67, 66, 63]
for a0, a1, arp, step, g in ((.03, "up", [62, 63, 66, 63, 69, 66, 63, 62], .125, .10), ("up", "rule", [62, 66, 69, 74, 72, 70, 69, 66], .16, .10), ("rule", "night", [62, 63, 66, 63], .30, .08), ("cares", "teach", [62, 66, 67, 69, 67, 66], .2, .08), ("class", "zuri", [67, 71, 74, 79, 78, 74, 71, 69], .13, .11), ("zuri", "gone", [67, 71, 74, 71], .2, .08), ("flower", "tonight", [67, 70, 74, 70, 69, 66], .28, .08), ("tonight", "sand", [62, 63, 69, 63], .3, .07),
                             ("down", "pyr", [74, 72, 70, 69, 67, 66, 63, 62], .11, .10), ("pyr", "home", [62, 66, 69, 74, 78, 81, 78, 74], .13, .11), ("bronze", "still", [50, 51, 54, 51], .36, .08), ("came", "bsand", D1, .10, .10), ("bsand", "silver", [74, 78, 81, 86, 81, 78], .14, .09), ("silver", "swallow", [62, 63, 66, 67, 69, 70, 72, 74], .085, .10), ("oneleft", "door", [74, 78, 81], .2, .08), ("door", "front", [51, 58, 63, 67, 63, 58], .24, .08), ("front", "wall", [67, 70, 74, 70], .3, .07), ("ifi", "pour", [62, 63, 69, 66], .28, .07),
                             ("pour", "laughed", [74, 79, 83, 86, 83, 79], .15, .09), ("zlaugh", "nap", [67, 71, 74, 71, 72, 69], .17, .09), ("nap", "yell", [62, 66, 69, 66], .4, .06), ("hiding", "tail", [62, 63, 66, 69], .2, .07), ("sea", "sends", [51, 58, 63, 67, 70, 67, 63, 58], .17, .08), ("sends", "thats", [60, 64, 67, 72, 76, 72, 67, 64], .15, .09), ("struck", "stops", D1, .095, .11), ("flood", "scales", [74, 79, 83, 86, 91, 86, 83, 79], .11, .09), ("scales", "wash", [62, 66, 69, 74, 72, 69], .13, .10), ("wash", "push", [67, 71, 74, 79, 78, 74], .15, .10), ("push", "now", [62, 66, 69, 74, 78, 81, 78, 74], .12, .11),
                             ("now", "week", [74, 79, 83, 86, 83, 79, 78, 74], .17, .09), ("week", "squeak", [67, 71, 74, 71], .24, .08), ("squeak", "sleeps", [74, 75, 78, 75], .15, .08), ("sleeps", "last", [67, 71, 74, 71, 72, 69], .19, .09), ("last", None, [62, 63, 66, 63], .3, .08)):
    tt0, k = at(a0), 0
    while tt0 < at(a1) - .05:
        place(music, oud(arp[k % len(arp)] - (0 if k % 8 else 12), g * (1 if k % 2 == 0 else .75)), tt0); k += 1; tt0 += step
for a0, seq, g in ((.05, [(74, .5), (75, .25), (78, .4), (75, .7)], .055), ("up", [(81, .4), (78, .3), (74, .7)], .05), ("class", [(86, .25), (83, .25), (86, .7)], .05), ("zuri", [(83, .5), (79, .8)], .05), ("flower", [(82, .8), (79, .5), (78, 1.4)], .055), ("pyr", [(81, .6), (86, .5), (90, 1.6)], .055), ("two", [(86, .4), (90, .9)], .05), ("front", [(82, .7), (79, .5), (74, 1.2)], .05), ("ifi", [(75, 1.0), (74, 1.2)], .05), ("free", [(83, .4), (86, .4), (91, 1.1)], .055),
                   ("zlaugh", [(86, .2), (83, .2), (86, .5)], .05), ("mom", [(78, .4), (79, .6)], .045), ("isaid", [(74, .5), (78, .8)], .05), ("flood", [(86, .5), (91, .5), (95, 1.6)], .055), ("wash", [(83, .5), (86, .5), (91, 1.4)], .055), ("rise", [(81, .5), (86, .5), (90, 1.6)], .055), ("now", [(86, .8), (83, .5), (91, 1.8)], .055), ("week", [(83, .8), (79, .6), (86, 1.2)], .05), ("cat", [(86, .2), (83, .2), (79, .5)], .05), ("last", [(74, .8), (75, .6), (74, 1.4)], .055)):
    x = at(a0)
    for m, ln in seq: place(music, flute(m, ln + .15, g), x); x += ln
for a0, seq, g in ((.0, [(50, .9), (51, 1.4)], .10), ("takes", [(50, .4), (44, 1.0)], .09), ("down", [(50, .6), (51, .6), (54, 1.0)], .08), ("pyr", [(62, .6), (66, .6), (69, .6), (74, 2.0)], .09), ("came", [(50, .4), (51, .4), (54, .4), (57, 1.0)], .09), ("bsand", [(66, .5), (69, 1.2)], .075), ("silver", [(51, .5), (55, .5), (58, 1.0)], .08), ("burst", [(67, .5), (72, 1.0)], .075), ("uncoil", [(38, .8), (39, .9), (38, 1.6)], .11), ("mouth", [(50, .7), (51, 1.0)], .09), ("yell", [(50, .4), (51, .9)], .1),
                   ("struck", [(50, .5), (54, .5), (57, .5), (62, .5), (66, 1.6)], .09), ("done", [(45, .5), (44, .9)], .08), ("flood", [(67, .45), (71, .45), (74, .45), (79, 1.6)], .10), ("sm1", [(66, .8), (62, .8), (57, .9)], .07), ("push", [(62, .6), (66, .6), (69, .7), (74, 1.8)], .095), ("now", [(67, .8), (74, 1.8)], .07), ("last", [(50, .9), (51, 1.4)], .07)):
    x = at(a0)
    for m, ln in seq: place(music, horn(m, ln + .25, g), x); place(music, horn(m - 12, ln + .25, g * .6), x); x += ln
for ns, a, b, g in (([38, 45, 50, 51], 0.0, "up", .6), ([38, 45, 51], "rule", "drink", .4), ([38, 44, 50], "night", "cares", .55), ([38, 45, 50, 57], "pyr", "home", .55), ([38, 44, 51], "home", "bronze", .5), ([39, 46, 51, 58], "door", "front", .55), ([38, 44, 50, 51], "uncoil", "ifi", .75), ([38, 44, 50], "laughed", "zlaugh", .6), ([38, 45, 51], "yell", "hiding", .6), ([39, 46, 51, 55], "sea", "sends", .5), ([38, 45, 51], "thats", "struck", .55), ([38, 50, 57, 62], "struck", "stops", .5), ([43, 55, 62, 67, 71, 74], "flood", "scales", .95), ([38, 50, 57, 62, 66], "push", "now", .7), ([43, 55, 62, 67, 71], "now", "week", .6), ([38, 45, 51], "last", None, .5)):
    choir(ns, at(a), at(b) - at(a), g * .3)
# darbuka: D = low hit, t = high hit, r = little cymbals; a pattern is 8 eighth notes
for t0, t1, bpm, g, pat in ((0.0, "up", 132, .34, "D.tDD.tt"), ("up", "rule", 122, .26, "D.t.D.tr"), ("rule", "night", 72, .32, "D...D..."), ("night", "takes", 84, .26, "D..tD..."), ("takes", "cares", 132, .34, "DDtDDDtt"), ("cares", "teach", 104, .2, "D.t.D.t."), ("teach", "class", 118, .28, "D.tDD.t."), ("class", "zuri", 136, .28, "DrtrDDtr"), ("zuri", "gone", 112, .2, "D.trD.t."), ("tonight", "sand", 80, .24, "D...D.t."), ("sand", "down", 128, .32, "D.DDD.DD"), ("down", "pyr", 152, .34, "DtrDDtrt"), ("pyr", "home", 126, .34, "D.tDD.tr"), ("home", "bronze", 104, .3, "D.t.DDt."), ("bronze", "still", 70, .28, "D...D..."),
                            ("came", "bsand", 156, .36, "DDtDDDtt"), ("bsand", "silver", 128, .26, "D.trD.tr"), ("silver", "swallow", 172, .36, "DrtDDrtt"), ("oneleft", "door", 112, .22, "D.t.D.t."), ("door", "front", 88, .28, "D..tD..."), ("uncoil", "said", 100, .42, "D.D.D.DD"), ("said", "ifi", 80, .34, "D...D.t."), ("ifi", "pour", 92, .24, "D.t.D..."), ("free", "laughed", 122, .24, "D.trD.tr"), ("laughed", "zlaugh", 132, .34, "D.tDDDtt"), ("zlaugh", "nap", 116, .22, "D.trD.tr"), ("yell", "hiding", 150, .36, "DDtDDDtt"), ("hiding", "sea", 100, .22, "D.t.D.t."), ("sea", "sends", 108, .3, "D..tD.DD"), ("sends", "thats", 120, .24, "D.trD.tr"), ("thats", "struck", 72, .36, "D...D..."),
                            ("struck", "stops", 164, .38, "DDtDDrtt"), ("flood", "scales", 164, .42, "DrtDDrtt"), ("scales", "wash", 136, .34, "D.tDDrtr"), ("wash", "push", 122, .26, "D.trD.tr"), ("push", "now", 140, .38, "D.tDDrtt"), ("now", "week", 112, .24, "D.trD.tr"), ("week", "squeak", 96, .17, "D.t.D.t."), ("squeak", "sleeps", 132, .2, "D.trD.tr"), ("sleeps", "last", 112, .2, "D.trD.tr"), ("last", None, 66, .32, "D...D...")):
    tt0, k = at(t0), 0
    while tt0 < at(t1) - .08:
        c = pat[k % len(pat)]; h = rng.uniform(.85, 1.05)
        if c == "D": dum(tt0, g * h)
        elif c == "t": tek(tt0, g * .8 * h)
        elif c == "r": riq(tt0, g * .45 * h)
        k += 1; tt0 += 30 / bpm
RISE = [(at(k) - ln, at(k)) for k, ln in (("rule", 1.0), ("takes", .8), ("down", 1.0), ("pyr", .9), ("came", .8), ("bsand", .9), ("swallow", .8), ("uncoil", .8), ("free", .7), ("yell", .7), ("struck", 1.1), ("flood", 1.6), ("rise", 1.3), ("ldrink", 1.0))]
for t0, t1 in RISE:
    n = int(max(.2, t1 - t0) * SR); tt = np.linspace(0, 1, n)
    place(music, (lp(rng.standard_normal(n), 3500) * tt ** 3 * .08 + np.sin(2 * np.pi * np.cumsum(180 + 620 * tt ** 2) / SR) * tt ** 2 * .04).astype(np.float32), t0)
for k in ("rule", "takes", "down", "came", "bsand", "uncoil", "yell", "struck", "rise"):
    i = int((at(k) - 0.14) * SR); music[i:i + int(0.14 * SR)] *= np.linspace(1, 0.05, int(0.14 * SR))
_tt = np.arange(N) / SR
q = at
_q = [(0, 1), (q("still"), 1), (q("silence"), .5), (q("silence") + .15, 0), (q("angry") - .1, 0), (q("angry") + .2, .3), (q("came") - .1, .3), (q("came"), 1), (q("gave"), 1), (q("gave") + .5, .4), (q("burst") - .1, .15), (q("burst"), 1), (q("wall"), 1), (q("eye") - .3, .25), (q("uncoil") - .05, .1), (q("uncoil"), 1), (q("free") - .2, .5), (q("free"), 1),
      (q("stops") - .15, 1), (q("stops"), 0), (q("crack"), 0), (q("crack") + .1, .7), (q("done"), .8), (q("isaid"), .6), (q("flood") - .12, .25), (q("flood"), 1.15), (q("scales"), 1), (q("noodle"), 1), (DUR, 1)]
music *= np.interp(_tt, [a for a, _ in _q], [b for _, b in _q]).astype(np.float32)
i = int((DUR - .9) * SR); music[i:] *= np.linspace(1, 0, N - i).clip(0, 1)
music = reverb(music, 2.6, 0.32)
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
# the hook
place(sfx, boom(1.0, 62, 24, 2.6), .0); stone(.0, 2.4, .5); shh(.0, 2.4, .26); growl(.12, 1.7, .3, 44); snake(1.35, 1.1, .3); whoosh(sfx, 1.35, .3)
splash(sfx, e("up"), .16, .8); spray(e("up"), 1.8, .10); cheer(sfx, e("up") + .1, 1.7, .16); pop(e("up"), .06)
wind(L0(2), 1.2, .2); shh(W(2, "it"), 1.5, .13); birds(L0(2), 1.0, .015); spray(W(2, "without"), 1.0, .08); drip(W(2, "nothing") + .1, .2)
place(sfx, boom(.8, 60, 26, 2), e("rule")); ting(sfx, e("rule"), .1); gulp(e("drink") + .3, .26); ting(sfx, W(3, "drop") + .15, .09)
drip(L0(4) + .2, .2); heart(L0(4) + .5, .25); heart(L0(4) + 1.0, .28); hoot(L0(4), .03)
stone(W(4, "he"), 1.4, .45); slither(W(4, "he"), 1.4, .26); shh(e("takes") - .2, 1.2, .28); scream(e("takes") - .15, .8, .16); place(sfx, boom(1.0, 80, 26, 2), e("takes"))
pop(L0(5) + .35, .07); pop(L0(5) + .55, .06); tok(W(5, "its") + .1, .25, 700); drip(W(5, "sip"), .2)
shh(e("teach") + .3, 1.0, .26); scream(e("teach") + .2, .7, .12); stone(e("teach") + .3, .9, .3)
cheer(sfx, e("class") - .02, 2.5, .42); clap_(e("class") + .3); clap_(e("class") + .6); clap_(e("class") + .9); pop(W(6, "thank"), .08); shh(W(6, "a"), 1.1, .2); thump(W(6, "card"), .3)
laughs(e("zuri"), 1.0, .1); clap_(e("zuri") + .42, .4); shimmer(e("zuri") + .42, .6, .3, 14); shh(e("gone") - .1, .9, .28); scream(e("gone"), .6, .12); place(sfx, boom(.9, 80, 26, 1.8), e("gone") - .05)
for k in range(4): drip(e("flower") + .35 + k * .12, .15)
magic(W(7, "to") + .3, .05); shimmer(W(7, "to") + .4, 1.2, .4, 26); crickets(L0(8), 3)
for k in range(4): drip(L0(8) + .3 + k * .16, .13)
tok(e("tonight") + .5, .35, 520); ting(sfx, W(8, "three"), .12); heart(W(8, "three") + .3, .24); shimmer(W(8, "three"), .8, .25, 12)
shh(e("sand"), 2.0, .24); stone(e("sand"), 2.0, .5); creak(sfx, e("sand") + .3, .14); creak(sfx, e("sand") + .9, .16); rattle(e("sand") + .2, 1.6, .08)
# down
place(sfx, boom(1.2, 80, 24, 2.4), e("down")); whoosh(sfx, e("down") + .3, .6); wind(e("down"), 3.4, .24); shh(e("down"), e("bronze") - e("down"), .22); wood_crash(sfx, e("down") + .25, .3); scream(e("down") + .05, .9, .08); creak(sfx, W(10, "bed"), .14); pop(W(10, "pajamas"), .06)
for k in range(12): place(sfx, noise_burst(.4, 400, 7, .22), e("pyr") + .15 + k * .13); place(sfx, sweep(300, 700, .3, .03), e("pyr") + .15 + k * .13)
place(sfx, boom(1.0, 64, 26, 3), e("pyr") + .3); ting(sfx, W(11, "that") + .3, .12); whoosh(sfx, e("tip") + .3, .6)
for k in range(9): place(sfx, noise_burst(.4, 400, 7, .22), e("tip") + .2 + k * .12)
wood_crash(sfx, e("guards") - .15, .5); stone(e("guards"), 1.6, .4); snake(e("guards") + .3, .9, .2); snake(e("guards") + .8, .9, .22); clang(sfx, e("guards") + .2, .1)
# bronze
slither(e("bronze"), 1.3, .24); clang(sfx, e("bronze") + .2, .1); stone(e("bronze"), 1.2, .35); snake(W(13, "bronze"), .8, .24); fire(sfx, e("bronze"), 3.0, .14)
for k in range(6): snake(W(13, "it", 1) + k * .22, .14, .15)
heart(e("still") + .1, .34); heart(e("still") + .75, .36); snake(e("still") + 1.0, .3, .10); heart(e("silence") + .2, .3)
drip(e("drip") + .16, 1.7); place(sfx, boom(.4, 90, 40, 1.4), e("drip") + .18); snake(L1(15), .3, .3); clang(sfx, L1(15) + .1, .08); growl(W(16, "been"), 1.1, .26, 60); stone(W(16, "been"), 1.0, .25)
snake(e("came"), .9, .32); roar(sfx, e("came") + .1, 1.0, .42, 160, 70); whoosh(sfx, e("came") + .8, .6); splash(sfx, e("threw") + .35, .26, .6); whoosh(sfx, e("flew") + .5, .3); magic(e("flew") + .1, .05, 500, 1400, 1.0)
splash(sfx, e("bsand") - .06, .55, 1.0); place(sfx, boom(1.1, 85, 28, 2.4), e("bsand") - .05); hiss(sfx, e("bsand"), 1.2, .2); shh(e("bsand") + .1, 2.4, .42); stone(e("bsand") + .5, 1.6, .4)
ting(sfx, e("two") + 1.35, .14); shimmer(e("two") + 1.35, .8, .3, 16); pop(e("two") + .7, .07)
# silver
clang(sfx, e("silver") + .1, .12); snake(e("silver") + .3, .9, .28); ting(sfx, e("silver") + .5, .1)
for k in range(3): whoosh(sfx, e("faster") + .25 + k * .55, .7); snake(e("faster") + .05 + k * .55, .4, .2)
snowstep(e("faster"), e("faster") + 1.4, .1, .24); snake(W(20, "than", 1) + .1, .8, .3)
roar(sfx, e("swallow"), .7, .34, 260, 120); place(sfx, boom(1.1, 95, 30, 1.6), e("swallow") + .68); clang(sfx, e("swallow") + .68, .12); gulp(e("swallow") + .8, .4)
for k in range(5): heart(e("smell") + k * .62, .3)
bubbles(sfx, e("smell"), 2.4, 22, .05); bubbles(sfx, e("gave"), 1.0, 26, .09); splash(sfx, e("gave") + .3, .2, .6); gulp(e("gave") + .5, .3)
for k in (.22, .50): place(sfx, sweep(300, 1150, .17, .22), L1(22) + k); place(sfx, noise_burst(.05, 700, 14, .2), L1(22) + k + .13)
place(sfx, boom(1.3, 95, 26, 2.6), e("burst")); splash(sfx, e("burst"), .5, 1.0); shh(e("burst"), 1.5, .45); shatter(sfx, e("burst"), .3); ting(sfx, e("oneleft") + .1, .14); clatter(sfx, e("oneleft") - .1, 8, .2, .1)
# the hall
bars(e("door"), .32); stone(e("door"), 1.0, .35); steps(sfx, e("door") + .3, W(24, "i"), .34, .2); shimmer(W(24, "everybody"), 2.0, .35, 34); ting(sfx, e("hundreds"), .08); bell(sfx, W(25, "gold"), .1); heart(e("front") + .2, .28); heart(e("front") + 1.0, .3)
stone(e("wall") + .1, 1.0, .3); slither(e("eye"), .9, .16); place(sfx, boom(1.0, 60, 24, 2.4), e("eye") + .3); ting(sfx, e("eye") + .32, .14); stone(e("uncoil"), 1.9, .6); shh(e("uncoil"), 1.6, .26); growl(e("uncoil"), 1.8, .42, 40); slither(e("uncoil"), 1.6, .3)
snake(W(27, "left") + .3, .5, .22); snake(W(27, "me") + .35, .45, .22); snake(L1(27) - .05, .5, .24); growl(e("said"), 1.6, .16, 44); heart(e("ifi") + .2, .3); heart(e("ifi") + 1.1, .3); heart(e("her") + .4, .3); heart(e("her") + 1.2, .3)
splash(sfx, e("pour") + .35, .3, 1.0); bubbles(sfx, e("pour") + .3, .8, 16, .07); shimmer(e("free") + .05, 1.8, .6, 60); magic(e("free") + .1, .07, 300, 1700, 1.0); tinkles(sfx, e("free") + .5, 24, .3, .5); place(sfx, noise_burst(.3, 900, 6, .12), e("free") + 1.05)
for k in range(7): growl(e("laughed") + k * .16, .2, .4, 62)
stone(e("laughed"), 1.2, .3); tok(W(30, "now") + .3, .35, 800); drip(W(30, "is") + .25, .28)
roar(sfx, e("mouth") + .2, 1.6, .5, 120, 46); wind(e("mouth"), 1.7, .24); snake(W(31, "as", 1), .7, .26); laughs(e("zlaugh"), 1.3, .3); 
whoosh(sfx, W(32, "standing"), .2); whoosh(sfx, W(32, "year"), .2); templebell(W(32, "ive"), .14)
for k in range(9): place(sfx, sweep(210 + 40 * (k % 2), 230, .1, .05), W(32, "i") + k * .06)
pop(e("hear") + .3, .08)
for k in range(2): growl(e("nap") + k * 1.05, .8, .2, 34); place(sfx, sweep(500, 260, .4, .05), e("nap") + .75 + k * 1.05)
roar(sfx, e("yell") + .1, 1.2, .6, 190, 60); place(sfx, boom(1.2, 80, 24, 2.4), W(34, "be")); stone(e("yell") + .1, 1.2, .5); wind(W(34, "be"), .8, .3)
drip(e("tail") + .75, .6); splash(sfx, e("tail") + .75, .14, .5); slither(e("tail") + .8, .5, .3); mew(e("tail") + .85, .14)
rumble(sfx, e("sea"), 3.6, .5); swirl(sfx, e("sea"), 3.6, .3); crackle_wall(e("sea") + .5, e("sea") + 1.4, .4)
for k in range(4): place(sfx, boom(1.0, 70, 26, 1.4), e("trying") + .1 + k * .45); splash(sfx, e("trying") + .1 + k * .45, .16, .5)
bubbles(sfx, e("sends"), 1.1, 26, .09); spray(e("sends"), 1.1, .12); gulp(e("wedrink") + .1, .3); gulp(e("wedrink") + .85, .26); gulp(W(37, "every") + .1, .28); drip(W(37, "drop") + .4, .5)
growl(e("thats"), 1.6, .3, 40); place(sfx, boom(.9, 60, 24, 2.4), e("thats")); snake(W(38, "sips") + .1, .6, .24); heart(e("thats") + .5, .36); heart(e("thats") + 1.1, .4)
# the empty cup
roar(sfx, e("struck"), .9, .5, 170, 70); snake(e("struck"), .7, .3); stomp(W(39, "zuri") + .05, .9); whoosh(sfx, e("throw") + .45, .7); wind(e("fly"), 1.5, .3); wood_crash(sfx, e("throw") + .15, .3); spray(e("fly") + .7, 1.6, .2)
clang(sfx, e("jam"), .34); place(sfx, boom(1.0, 100, 32, 1.6), e("jam")); ting(sfx, e("jam"), .16); creak(sfx, e("jam") + .4, .12)
drip(e("stops") + .2, .35); cracks(sfx, e("crack"), e("done"), 60, .8); place(sfx, boom(.8, 80, 30, 1.2), e("crack")); rumble(sfx, e("crack"), e("flood") - e("crack"), .4); snake(W(40, "done"), .5, .16)
for k in range(6): place(sfx, boom(.5, 80, 34, .8), e("crack") + .1 + k * .32)
creak(sfx, e("isaid") + .2, .1); ting(sfx, W(41, "cup") + .1, .12)
place(sfx, boom(1.5, 95, 22, 3.6), e("flood")); shatter(sfx, e("flood"), .7); wood_crash(sfx, e("flood") + .05, .9)
for k in range(5): splash(sfx, e("flood") + .1 + k * .45, .55, 1.4)
swirl(sfx, e("flood"), e("wash") - e("flood"), .62); rumble(sfx, e("flood"), 3.4, .6); roar(sfx, e("flood") + 1.5, 1.4, .5, 150, 260)
hiss(sfx, e("scales"), 1.6, .22); shh(e("scales") + .3, 3.4, .34); roar(sfx, e("scales") + .2, 1.2, .3, 200, 120)
for k, (nm, f0) in enumerate((("sm1", 700), ("sm2", 1000), ("sm3", 1500))): place(sfx, sweep(f0, f0 * .45, .3, .16), e(nm)); pop(e(nm) + .3, .14); splash(sfx, e(nm) + .3, .2 - .05 * k, .5); mew(e(nm) + .45, .05 + .05 * k)
splash(sfx, e("wash"), .3, 1.4); spray(e("wash"), 1.8, .14); shimmer(e("wash") + .1, 2.0, .7, 70); cheer(sfx, e("wash") + 1.0, 1.6, .28); pop(e("teacher") + .8, .08); crickets(e("homework") + .55, 2)
stone(e("push"), 4.2, .7); rumble(sfx, e("push"), 4.2, .7); shh(e("push") + .3, 3.8, .36); scream(e("push"), 1.0, .12); place(sfx, boom(1.3, 70, 22, 3), e("rise")); swirl(sfx, W(44, "with"), 2.0, .4)
for k in range(8): thump(e("push") + .1 + k * .16, .4)
for a in (e("now"), e("now") + 1.8, e("week")): swirl(sfx, a, 2.2, .16)
gull(sfx, e("now") + .3, .06); gull(sfx, e("now") + 1.5, .05); gull(sfx, e("week") + .6, .04); shimmer(e("flowers"), 1.6, .5, 40); birds(e("flowers"), 1.6, .03)
bubbles(sfx, e("week") + .9, 1.0, 12, .05); splash(sfx, e("week") + .9, .1, .7); pop(e("tiny") + .5, .12); drip(e("tiny") + .9, .2); drip(e("tiny") + 1.2, .15)
for k in range(4): mew(W(47, "you") + k * .28, .16)
snake(e("squeak"), .3, .08); laughs(e("squeak") + 1.2, .7, .12); swirl(sfx, e("squeak"), 2.0, .12)
for k in range(2): place(sfx, sweep(900, 520, .5, .035), e("sleeps") + .5 + k * .8)
def meow(t0, g=.1):
    n = int(.55 * SR); u = np.linspace(0, 1, n); f = 520 + 330 * np.sin(np.pi * u ** .7) + 12 * np.sin(2 * np.pi * 7 * u); ph = 2 * np.pi * np.cumsum(f) / SR
    place(sfx, (sum(np.sin(k * ph) / k ** 1.2 for k in range(1, 7)) * np.sin(np.pi * u) ** .7 * g * .6).astype(np.float32), t0)
meow(e("cat") + .15, .12); mew(e("noodle") + .4, .16); pop(e("noodle") + .45, .1); gull(sfx, e("sleeps") + .2, .03)
place(sfx, boom(.7, 60, 26, 2), e("last")); mew(e("last") + .1, .07); gulp(e("ldrink") + .1, .28); ting(sfx, W(49, "drop") + .35, .16); snake(W(49, "drop") + .75, .7, .1); place(sfx, boom(.8, 58, 24, 2.2), W(49, "drop") + .4)
voice = np.zeros(N, np.float32)
takes = {i: load(f"{FD}/voice/l{i}.wav") for i in lines}
# The take was cut just after the "I" of "I poured it over Zuri", so that "I" sat at the end of line 28. Give it back to line 29.
cut = int(2.82 * SR); stray = takes[28][cut:]; takes[28] = takes[28][:cut]
place(voice, stray, lines[29]["from"] - .13 - .05)      # its sound starts .05 s into the piece, .20 s before the vowel of "poured", as he spoke it
for i, ln in lines.items():
    place(voice, takes[i] * (1.8 if i == 15 else 1), ln["from"])      # "Drip." stands alone in the silence, so it is lifted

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

