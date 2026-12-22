"""Timeline + soundtrack for "In This Town, the Moon Is a PRISON".

Places the narration lines with pauses and story beats, writes timeline.js (line times, beats, word captions) and
renders the score + sound effects + voice mix to audio.wav.
Run: python3 films/moon-prison/sound.py [master_gain_dB]   (aim for about -14.5 LUFS; it prints the loudness)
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
_PAUSE = {1: .15, 2: .3, 3: .15, 4: .15, 5: .3, 6: .2, 7: .4, 8: .35, 9: .15, 10: .3, 11: .15, 12: .15, 13: .35, 14: .4, 15: .2, 16: .15, 17: .3, 18: .25, 19: .25, 20: .3, 21: .45, 22: .3, 23: .9, 24: .4, 25: .35, 26: .2,
          27: .35, 28: .35, 29: .4, 30: .3, 31: .45, 32: .3, 33: .2, 34: .3, 35: 1.35, 36: .2, 37: .3, 38: .25, 39: .7, 40: .2, 41: .25, 42: .2, 43: 1.5, 44: .25, 45: .45, 46: .3}
SEQ = [("P", 0.1, 0)] + [("L", i, _PAUSE.get(i, 0.05)) for i in range(1, 48)] + [("P", 1.2, 0)]

R_, Y_, C_, G_, P_, O_, K_, S_ = "#ff4a3d", "#ffd23f", "#7fe9ff", "#4dff7a", "#ff8ad8", "#ff9a3c", "#b9a6ff", "#c8d2de"
GO, BL, PU = "#ffc02e", "#4fb0ff", "#c47aff"
SV = "#bfe0ff"
COLORS = {1: {"moon": SV, "prison": Y_}, 2: {"thousand": Y_, "monsters": R_, "full": Y_, "moon": Y_, "out": R_}, 3: {"crescent": BL, "sheep": BL}, 4: {"half": O_, "moon": O_, "house": O_}, 5: {"full": R_, "moon": R_, "run": R_}, 6: {"moon": SV, "hunters": SV, "silver": SV, "chains": SV, "up": Y_},
  7: {"mom": P_, "best": Y_, "monster": R_, "moon": SV, "never": R_}, 8: {"half": SV, "chain": SV, "numbers": Y_, "taller": G_}, 9: {"every": R_, "number": Y_, "back": Y_}, 10: {"five": Y_, "four": Y_}, 11: {"three": Y_, "bat": R_, "ship": O_, "sails": O_, "bakery": O_, "baker": O_},
  12: {"hook": SV, "blue": BL, "leg": BL}, 13: {"once": Y_, "twice": Y_, "moon": SV}, 14: {"free": G_, "bread": O_}, 15: {"two": Y_, "crab": R_, "castle": PU}, 16: {"spears": S_, "toothpicks": R_, "wall": S_}, 17: {"tower": PU, "belly": O_, "eight": Y_, "legs": Y_}, 18: {"crashed": R_, "number": Y_},
  19: {"two": Y_, "curl": Y_}, 20: {"moms": P_, "handwriting": P_}, 21: {"alive": G_, "counting": Y_, "down": Y_}, 22: {"one": Y_, "white": SV, "moth": SV, "me": SV}, 23: {"climbed": G_, "on": G_}, 24: {"thousand": Y_, "open": R_}, 25: {"she": P_, "bare": P_, "hands": P_, "three": Y_, "years": Y_},
  26: {"run": R_, "away": R_}, 27: {"know": G_, "came": G_}, 28: {"moved": R_}, 30: {"eclipse": O_, "king": O_, "first": R_, "prisoner": R_}, 31: {"ate": R_, "moonlight": SV, "black": R_}, 33: {"hook": SV, "caught": R_, "laughed": R_}, 35: {"mom": P_, "other": SV, "half": SV}, 36: {"circles": SV, "dragging": R_, "both": R_},
  37: {"window": SV, "town": Y_}, 38: {"baker": O_, "hunters": SV, "everybody": Y_}, 39: {"whole": Y_, "town": Y_, "moon": SV}, 40: {"one": Y_, "ten": Y_, "cell": R_}, 42: {"we": G_, "take": G_, "turns": G_}, 43: {"slammed": Y_, "shut": Y_}, 44: {"moth": SV, "home": G_, "mom": P_, "new": Y_, "number": Y_}, 45: {"grown": G_},
  46: {"moon": SV, "angry": R_, "face": R_}, 47: {"our": Y_, "turn": Y_, "chain": SV}}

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
EV = {"prison": W(1, "prison"), "gets": W(2, "gets"), "crescent": L0(3), "half": L0(4), "full": L0(5), "run": W(5, "run"), "hunters": L0(6), "mom": L0(7), "years3": W(7, "three"), "down": W(7, "and"), "home": L0(8), "carved": W(8, "she"), "nights": L0(9), "five": L0(10), "four": W(10, "four"),
      "bat": L0(11), "bakery": W(11, "it"), "throw": L0(12), "blue": W(12, "lit"), "wrap": W(12, "wrapped"), "spin": L0(13), "twice": W(13, "twice"), "back": W(13, "threw"), "bread": L0(14), "crab": L0(15), "snap": W(16, "snapped"), "wall": W(16, "walked"), "tower": L0(17), "swing": W(17, "swung"), "legs": W(17, "pulled"),
      "crash": L0(18), "number": W(18, "saw"), "curl": L0(19), "writing": L0(20), "alive": L0(21), "moth": L0(22), "landed": W(22, "landed"), "ran": L0(23), "climb": W(23, "climbed"), "fly": L1(23), "inside": L0(24), "open": W(24, "every"), "mid": L0(25), "hands": W(25, "holding"), "moved": L0(28), "voice": L0(29), "king": L0(30), "first": W(30, "first"),
      "ate": W(31, "ate"), "black": W(31, "the", 1), "nomore": L0(32), "hook2": L0(33), "caught": W(33, "caught"), "laughed": W(33, "laughed"), "coat": L0(35), "other": W(35, "pulled"), "silence": L1(35), "click": L1(35) + .55, "circles": L0(36), "drag": W(36, "but"), "window": L0(37), "allway": W(37, "all"), "grab": L0(38), "then1": W(38, "then"), "then2": W(38, "then", 1),
      "whole": L0(39), "slid": L0(40), "ten": W(40, "ten"), "cell": W(40, "right"), "cant": L0(41), "turns": L0(42), "door": L0(43), "slam": W(43, "slammed"), "light": L1(43) + .35, "flew": L0(44), "walked": W(44, "and"), "carve": W(44, "carved"), "grown": L0(45), "tonight": L0(46), "face": W(46, "if"), "ourturn": L0(47)}
beats.update({k: round(v, 3) for k, v in EV.items()})
with open(f"{FD}/timeline.js", "w") as f:
    f.write("// Generated by sound.py: narration line times, story beats and word captions.\n")
    f.write(f"export const DURATION = {DUR};\nexport const LINES = {json.dumps(lines)};\nexport const BEATS = {json.dumps(beats)};\n")
    f.write(f"export const CAPTIONS = {json.dumps(caps)};\n")
print("events", {k: round(v, 2) for k, v in EV.items()})
E_ = beats
if "--timeline" in sys.argv:            # only write timeline.js (quick, before the voice or the mix is ready)
    sys.exit()

# ---------------- score: epic fantasy in D minor (harp, horns, war drums, a low choir for the king) ----------------
music = np.zeros(N, np.float32)
CALM, CALM2, SKYB = [38, 50, 57, 62, 65], [41, 53, 57, 60, 65], [46, 53, 58, 62, 65]
OMEN, VILL, SAD, MYST = [33, 45, 48, 52, 57], [31, 43, 46, 50, 55], [34, 46, 53, 58, 62], [36, 48, 52, 55, 60]
TENSE, HERO, HERO2, HOME = [38, 45, 50, 53], [38, 45, 50, 57, 62, 65], [34, 46, 53, 58, 62, 65], [38, 50, 57, 62, 66, 69]
cues = [(0, E_["gets"], CALM, .11, 1800), (E_["gets"], E_["crescent"], OMEN, .12, 1300), (E_["crescent"], E_["half"], CALM2, .11, 1600), (E_["half"], E_["full"], MYST, .12, 1500), (E_["full"], E_["hunters"], VILL, .14, 1200), (E_["hunters"], E_["mom"], HERO, .12, 2500),
        (E_["mom"], E_["down"], HERO2, .11, 2000), (E_["down"], E_["home"], SAD, .1, 1300), (E_["home"], E_["nights"], SAD, .1, 1600), (E_["nights"], E_["bat"], OMEN, .13, 1300), (E_["bat"], E_["throw"], TENSE, .13, 1800), (E_["throw"], E_["bread"], HERO, .13, 2800), (E_["bread"], E_["crab"], HOME, .11, 2300),
        (E_["crab"], E_["tower"], VILL, .13, 1300), (E_["tower"], E_["crash"], HERO, .13, 2800), (E_["crash"], E_["writing"], MYST, .1, 1300), (E_["writing"], E_["alive"], SAD, .11, 1700), (E_["alive"], E_["moth"], HERO2, .12, 2300), (E_["moth"], E_["ran"], SKYB, .11, 1700), (E_["ran"], E_["inside"], HERO2, .13, 2700),
        (E_["inside"], E_["mid"], OMEN, .11, 1100), (E_["mid"], E_["moved"], SAD, .11, 1700), (E_["moved"], E_["king"], OMEN, .14, 900), (E_["king"], E_["ate"], VILL, .14, 1300), (E_["ate"], E_["hook2"], OMEN, .15, 1000), (E_["hook2"], E_["coat"], VILL, .13, 1200), (E_["coat"], E_["silence"], SAD, .11, 1800),
        (E_["click"], E_["drag"], HERO, .14, 2900), (E_["drag"], E_["window"], TENSE, .13, 1800), (E_["window"], E_["whole"], HERO2, .13, 2500), (E_["whole"], E_["cant"], HERO, .15, 3000), (E_["cant"], E_["turns"], VILL, .13, 1300), (E_["turns"], E_["slam"], HERO2, .12, 2200),
        (E_["light"], E_["flew"], HOME, .13, 2700), (E_["flew"], E_["tonight"], HOME, .12, 2400), (E_["tonight"], E_["ourturn"], SKYB, .11, 1700), (E_["ourturn"], DUR, HOME, .13, 2700)]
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
for a0, a1, arp, step, g in ((0.05, E_["gets"], [62, 69, 74, 77, 81, 77, 74, 69], .2, .055), (E_["crescent"], E_["half"], [65, 69, 72, 77, 72, 69], .16, .05), (E_["hunters"], E_["mom"], [62, 65, 69, 74, 77, 74, 69, 65], .17, .055), (E_["mom"], E_["down"], [58, 65, 70, 74, 77, 74, 70, 65], .2, .05), (E_["home"], E_["nights"], [58, 62, 65, 70, 65, 62], .33, .055),
                             (E_["throw"], E_["bread"], [62, 69, 74, 77, 81, 77, 74, 69], .15, .05), (E_["bread"], E_["crab"], [62, 66, 69, 74, 78, 74], .17, .06), (E_["tower"], E_["crash"], [62, 69, 74, 77, 81, 77], .15, .05), (E_["number"], E_["writing"], [60, 64, 67, 72], .32, .05), (E_["writing"], E_["alive"], [58, 65, 70, 74], .34, .055), (E_["alive"], E_["moth"], [58, 65, 70, 74, 77, 82], .2, .055),
                             (E_["moth"], E_["ran"], [70, 74, 77, 82, 86, 82, 77, 74], .25, .055), (E_["climb"], E_["inside"], [70, 74, 77, 82, 86, 89, 86, 82], .15, .06), (E_["mid"], E_["moved"], [58, 62, 65, 70, 65, 62], .34, .05), (E_["coat"], E_["silence"], [58, 65, 70, 74], .3, .05), (E_["click"] + .1, E_["drag"], [62, 69, 74, 77, 81, 86], .14, .055), (E_["window"], E_["whole"], [58, 65, 70, 74, 77, 74], .17, .05),
                             (E_["turns"], E_["door"], [70, 74, 77, 82], .25, .05), (E_["light"], E_["tonight"], [66, 69, 74, 78, 81, 78, 74, 69], .2, .055), (E_["tonight"], E_["ourturn"], [58, 65, 70, 74, 70, 65], .28, .05), (E_["ourturn"], DUR - .5, [74, 78, 81, 86, 81, 78], .2, .055)):
    tt0, k = a0, 0
    while tt0 < a1:
        place(music, harp(note(arp[k % len(arp)]), g), tt0); k += 1; tt0 += step
for a0, seq, g in ((0.1, [(62, .7), (69, .7), (74, 1.3)], .055), (E_["hunters"], [(62, .5), (69, .5), (74, .5), (77, 1.4)], .065), (E_["mom"], [(70, .6), (74, .6), (77, 1.4)], .055), (E_["throw"], [(62, .5), (65, .5), (69, .5), (74, 1.4)], .07), (E_["twice"], [(74, .4), (77, .4), (81, 1.4)], .07), (E_["tower"], [(62, .6), (69, .6), (74, .6), (77, .6), (81, 1.2)], .07),
                   (E_["alive"], [(70, .6), (74, .6), (82, 1.4)], .06), (E_["fly"], [(70, .7), (77, .7), (82, 1.2)], .08), (E_["king"], [(43, .8), (46, .8), (50, .8), (43, 1.4)], .08), (E_["ate"], [(38, 1.2), (37, 1.6)], .09), (E_["click"], [(62, .4), (69, .4), (74, .4), (77, .5), (81, 1.4)], .085), (E_["grab"], [(70, .6), (74, .6), (77, .8)], .06),
                   (E_["whole"], [(74, .6), (77, .6), (81, .6), (86, 1.4)], .085), (E_["light"], [(66, .5), (69, .5), (74, 1.6)], .07), (E_["ourturn"], [(74, .6), (78, .6), (81, 1.4)], .065)):
    x = a0
    for m, ln in seq: place(music, horn(m, ln + .25, g), x); place(music, horn(m - 12, ln + .25, g * .6), x); x += ln
for ns, a, b, g in (([38, 45, 50, 57], 0.0, E_["gets"], .4), ([38, 45, 50], E_["full"], E_["hunters"], .5), ([43, 50, 58], E_["nights"], E_["bat"], .35), ([50, 57, 62, 65], E_["throw"], E_["bread"], .4), ([50, 57, 62], E_["tower"], E_["crash"], .4), ([46, 53, 58, 65], E_["moth"], E_["ran"], .4), ([46, 58, 65, 70, 74], E_["climb"], E_["inside"], .6),
                    ([38, 45, 50], E_["moved"], E_["king"], .5), ([31, 38, 43, 50], E_["king"], E_["ate"], .65), ([38, 44, 50], E_["ate"], E_["hook2"], .7), ([50, 57, 62, 65], E_["click"], E_["window"], .65), ([46, 53, 58, 65, 70], E_["window"], E_["whole"], .45), ([38, 50, 57, 62, 65, 69], E_["whole"], E_["cant"], .75), ([50, 57, 62, 66], E_["light"], E_["flew"], .5), ([50, 57, 62, 66], E_["ourturn"], DUR, .5)):
    choir(ns, a, b - a, g * .3)
for t0, t1, bpm, g, pat in ((0.0, E_["gets"], 116, .2, "x.o."), (E_["gets"], E_["crescent"], 80, .28, "x..."), (E_["crescent"], E_["full"], 120, .2, "x.oo"), (E_["full"], E_["hunters"], 144, .3, "xoxx"), (E_["hunters"], E_["down"], 128, .22, "x.o.xxo."), (E_["nights"], E_["five"], 132, .22, "x.xo"), (E_["bat"], E_["throw"], 136, .24, "xoxxoxxo"), (E_["throw"], E_["bread"], 156, .27, "x.oox.oo"),
                            (E_["crab"], E_["tower"], 100, .32, "x.x."), (E_["tower"], E_["crash"], 160, .28, "xoxxoxxo"), (E_["alive"], E_["moth"], 108, .18, "x..o"), (E_["climb"], E_["inside"], 144, .22, "x.oox.oo"), (E_["king"], E_["ate"], 76, .36, "x.x."), (E_["hook2"], E_["laughed"], 144, .24, "xoxx"), (E_["click"], E_["drag"], 168, .3, "xoxxoxxo"), (E_["drag"], E_["window"], 120, .3, "x.xo"),
                            (E_["window"], E_["whole"], 132, .24, "x.oox.oo"), (E_["whole"], E_["cant"], 152, .33, "x.x.xoxx"), (E_["turns"], E_["slam"], 96, .22, "x..o"), (E_["flew"], E_["tonight"], 112, .14, "x.o."), (E_["ourturn"], DUR - .6, 112, .18, "x.o.")):
    tt0, k = t0, 0
    while tt0 < t1:
        c = pat[k % len(pat)]
        if c != ".": taiko(tt0, g if c == "x" else g * .6, c == "o")
        k += 1; tt0 += 30 / bpm
RISE = [(E_[k] - ln, E_[k]) for k, ln in (("gets", 1.2), ("full", 1.4), ("hunters", 1.0), ("throw", .9), ("back", .9), ("tower", 1.2), ("crash", 1.0), ("alive", 1.4), ("fly", .9), ("king", 1.4), ("ate", 1.0), ("whole", 1.6), ("slam", 1.2))]
for t0, t1 in RISE:
    n = int(max(.2, t1 - t0) * SR); tt = np.linspace(0, 1, n)
    place(music, (lp(rng.standard_normal(n), 3500) * tt ** 3 * .08 + np.sin(2 * np.pi * np.cumsum(180 + 620 * tt ** 2) / SR) * tt ** 2 * .04).astype(np.float32), t0)
for k in (E_["prison"], E_["full"], E_["hunters"], E_["throw"], E_["crash"], E_["king"], E_["black"], E_["click"], E_["whole"], E_["slam"]):
    i = int((k - 0.14) * SR); music[i:i + int(0.14 * SR)] *= np.linspace(1, 0.05, int(0.14 * SR))
_tt = np.arange(N) / SR
music *= np.interp(_tt, [0, E_["silence"] - .1, E_["silence"] + .12, E_["click"] - .05, E_["click"], E_["slam"] - .1, E_["slam"] + .05, E_["light"], E_["light"] + .1, DUR], [1, 1, .08, .08, 1, 1, .25, .25, 1, 1]).astype(np.float32)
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
# the hook: a chain is thrown at the moon in the very first frame; the three classes
place(sfx, boom(.7, 80, 30, 1.8), .02); whoosh(sfx, .28, .35); chain(.05, 1.3, .2, 26); shimmer(.02, 1.6, .35, 34); crowd(sfx, 0, 1.6, .12); clang(sfx, E_["prison"], .2); place(sfx, boom(.7, 60, 26, 2), E_["prison"])
wind(E_["prison"], 3.4, .06); growl(E_["prison"] + 1.0, 1.0, .16, 80); clang(sfx, E_["prison"] + 1.2, .08); growl(E_["gets"] - 1.6, .9, .22, 95); fireball(sfx, E_["gets"], .3); scream(E_["gets"] + .1, 1.0, .14)
magic(E_["crescent"], .05); thump(E_["crescent"], .5); baa(E_["crescent"] + .5); baa(E_["crescent"] + .95, .05); growl(E_["crescent"] + .2, .8, .2, 130); whoosh(sfx, E_["half"] - 1.0, .3); munch(E_["half"] - .75, 4)
magic(E_["half"], .06); stomp(E_["half"], .8); roar(sfx, E_["half"] + .15, 1.2, .32, 160, 70); wood_crash(sfx, E_["full"] - .95, .7); munch(E_["full"] - .6, 3, .35); rumble(sfx, E_["full"] - 1.0, 1, .3)
place(sfx, boom(1, 64, 24, 2.4), E_["full"]); roar(sfx, E_["full"] + .1, 2.0, .55, 130, 45); fire(sfx, E_["full"], 3.4, .25); stomp(E_["run"] - .9, .9); stomp(E_["run"] - .3, 1); scream(E_["run"], 1.0, .34); steps(sfx, E_["run"], E_["run"] + 1.0, .13, .45)
# the hunters, mom, and what she left
bell(sfx, E_["hunters"], .14); clang(sfx, E_["hunters"] + .15, .16); chain(E_["hunters"] + 1.4, 1.3, .2); lightning_hit(E_["hunters"] + 1.7, .35); spin(E_["mom"] - 1.9, .7, .22); whoosh(sfx, E_["mom"] - .8, .4); shimmer(E_["mom"] - .8, 1, .35, 24)
magic(E_["mom"], .05); wind(E_["mom"], 5.2, .07); chain(E_["years3"] + .2, 1.6, .15); roar(sfx, E_["years3"] + .5, 1.2, .24, 120, 55); whoosh(sfx, E_["years3"] + 1.4, .3); place(sfx, boom(.6, 52, 26, 2), E_["down"]); wind(E_["down"], 2.0, .1)
fire(sfx, E_["home"], E_["nights"] - E_["home"], .08); chain(E_["home"] + .3, .7, .09, 12); steps(sfx, E_["home"] + .9, E_["home"] + 1.4, .3, .1)
for k in range(4): place(sfx, bp(rng.standard_normal(int(.22 * SR)), 900, 3800) * np.hanning(int(.22 * SR)) * .13, E_["carved"] + .1 + k * .38)
templebell(E_["nights"], .2); fireball(sfx, E_["nights"] + .5, .25); fireball(sfx, E_["nights"] + 1.0, .25); scream(E_["nights"] + .4, 1.3, .16); growl(E_["nights"] + 2.0, 1.2, .28, 110)
for w, g in (("five", .6), ("four", .75)): thump(E_[w], g); place(sfx, boom(g, 62, 28, 1.4), E_[w]); clang(sfx, E_[w] + .02, .1)
# number three
screech(E_["bat"], .11, 1.1); flap(E_["bat"], 4.6, 2.6, .3); place(sfx, boom(.6, 60, 28, 1.6), E_["bat"]); wood_crash(sfx, E_["bakery"] + .15, .75); rumble(sfx, E_["bakery"], 1.6, .4); clatter(sfx, E_["bakery"] + .5, 18, .4, .16); scream(E_["bakery"] + 1.2, 1.2, .13); creak(sfx, E_["bakery"] + 1.0, .12)
spin(E_["throw"], .6, .24); whoosh(sfx, E_["throw"] + .8, .4); chain(E_["throw"] + .7, 1.1, .22, 28); lightning_hit(E_["blue"], .5); beamsnd(E_["blue"], 1.0, .1); chain(E_["wrap"], .6, .24, 34); clang(sfx, E_["wrap"] + .35, .3); screech(E_["wrap"] + .3, .11)
spin(E_["spin"], E_["back"] - E_["spin"], .34, 1.6, 4.2); wind(E_["spin"], 2.6, .12); thump(E_["twice"], .6); place(sfx, boom(.8, 80, 30, 1.6), E_["back"] + .1); whoosh(sfx, E_["back"] + .2, .5); screech(E_["back"] + .25, .08, 1.1); bars(E_["back"] + 1.1, .3); shimmer(E_["back"] + 1.1, 1, .3, 24)
cheer(sfx, E_["bread"], 1.8, .3); pop(E_["bread"] + .5, .09); pop(E_["bread"] + .75, .09); pop(E_["bread"] + 1.0, .09); bell(sfx, E_["bread"], .1)
# number two
heavy(E_["crab"], E_["snap"] - .2, .62, .85); clicks(sfx, E_["crab"], E_["crash"], 6, .06); growl(E_["crab"] + .5, 1.4, .3, 60); clatter(sfx, E_["snap"], 9, .08, .3); wood_crash(sfx, E_["snap"], .35); clang(sfx, E_["snap"] + .05, .25); stomp(E_["wall"] + .1, 1.0); wood_crash(sfx, E_["wall"] + .5, .8); rumble(sfx, E_["wall"] + .4, 1.6, .5); clatter(sfx, E_["wall"] + .6, 28, .45, .22); scream(E_["wall"] + .6, 1.3, .2)
spin(E_["tower"], .4, .24); whoosh(sfx, E_["tower"] + .5, .4); chain(E_["tower"] + .4, .8, .22, 28); clang(sfx, E_["tower"] + .85, .3); whoosh(sfx, E_["swing"] + .3, .5); wind(E_["swing"], 1.1, .16); chain(E_["legs"], 1.0, .26, 36); clang(sfx, E_["legs"] + .7, .35); creak(sfx, E_["legs"] + .3, .14)
stomp(E_["crash"] + .1, 1.2); place(sfx, boom(1.1, 60, 22, 2.6), E_["crash"] + .1); rumble(sfx, E_["crash"], 1.8, .5); clatter(sfx, E_["crash"] + .2, 30, .5, .2); heart(E_["number"], .3); heart(E_["number"] + .7, .3); shimmer(E_["curl"] + 1.1, 1.2, .3, 20); ting(sfx, E_["curl"] + 1.2, .1)
heart(E_["writing"], .32); wind(E_["writing"], 1.6, .06); ting(sfx, E_["writing"] + .4, .08); shimmer(E_["alive"], 1.6, .5, 44); magic(E_["alive"], .06); 
_a, _b = W(21, "and"), E_["moth"]
for k in range(4): thump(_a + .05 + k * (_b - .1 - _a) / 4, .5 + .08 * k); clang(sfx, _a + .05 + k * (_b - .1 - _a) / 4, .08)
# number one, and the way up
wind(E_["moth"], 6.5, .08); flap(E_["moth"], 4.2, 1.5, .24); shimmer(E_["moth"] + .3, 2.2, .35, 36); crowd(sfx, E_["moth"], 2.0, .14); place(sfx, boom(.5, 55, 28, 1.6), E_["landed"] + .1); bowl(E_["landed"] + .9, .05); scream(E_["ran"], 1.2, .3); steps(sfx, E_["ran"], E_["climb"], .12, .4)
thump(E_["climb"] + .5, .35); whoosh(sfx, E_["fly"], .5); flap(E_["climb"] + .5, 2.0, 2.6, .34); wind(E_["fly"], 1.4, .2); shimmer(E_["fly"], 1.2, .4, 30)
# inside the moon
wind(E_["inside"], 4.6, .09); place(sfx, boom(.6, 48, 26, 2.2), E_["inside"]); flap(E_["inside"], 1.6, 2.4, .16); creak(sfx, E_["open"], .13); creak(sfx, E_["open"] + .8, .1); clang(sfx, E_["open"] + .3, .07); chain(E_["mid"] + .6, 5.0, .07, 7); shimmer(E_["mid"] + .3, 1.6, .22, 18); heart(E_["hands"], .28); heart(E_["hands"] + .8, .28); creak(sfx, E_["hands"] + .4, .12)
rumble(sfx, E_["moved"], 2.4, .4); chain(E_["moved"] + .5, 1.5, .26, 26); growl(E_["moved"] + 1.2, 1.4, .4, 48); place(sfx, boom(.8, 50, 24, 2.4), E_["voice"] - .1); heart(E_["voice"] + 1.2, .25)
# the Eclipse King
stomp(E_["king"], 1.2); place(sfx, boom(1.1, 56, 22, 3), E_["king"]); bars(E_["king"] + .1, .4); shatter(sfx, E_["king"] + .1, .5); roar(sfx, E_["king"] + .4, 1.8, .4, 90, 38); fire(sfx, E_["king"], E_["coat"] - E_["king"], .12); heavy(E_["first"], E_["ate"] - .3, .9, .7); clang(sfx, E_["first"] + 1.4, .12)
wind(E_["ate"], E_["black"] - E_["ate"] + .3, .3); place(sfx, sweep(1400, 120, max(.6, E_["black"] - E_["ate"]), .08), E_["ate"]); shimmer(E_["ate"], 1.6, .4, 40); place(sfx, boom(1.2, 50, 20, 3), E_["black"]); scream(E_["black"] + .3, 1.4, .24); rumble(sfx, E_["black"], 2.0, .35)
spin(E_["hook2"] - .1, .4, .24); whoosh(sfx, E_["hook2"] + .5, .4); chain(E_["hook2"] + .4, .6, .22, 28); clang(sfx, E_["caught"] + .1, .4); thump(E_["caught"] + .1, .7); growl(E_["laughed"], 1.0, .36, 55); growl(E_["laughed"] + .5, .8, .3, 62); chain(E_["laughed"] + 1.2, .8, .12, 14)
# the other half
heart(E_["coat"], .3); heart(E_["coat"] + .8, .32); chain(E_["other"] + .1, .8, .12, 14); shimmer(E_["other"] + .3, 1.2, .35, 24)
clang(sfx, E_["click"], .5); place(sfx, boom(1.1, 85, 28, 2.4), E_["click"]); lightning_hit(E_["click"], .6); shimmer(E_["click"], 2.0, .7, 70); beamsnd(E_["click"], 1.4, .18)
steps(sfx, E_["circles"], E_["drag"], .14, .45); chain(E_["circles"], 2.6, .26, 30); spin(E_["circles"], 1.6, .2, 2, 3.4); clang(sfx, E_["circles"] + 1.5, .25); creak(sfx, E_["circles"] + 2.0, .14); growl(E_["drag"], 1.6, .4, 50); heavy(E_["drag"], E_["window"] - .3, .6, .7); rumble(sfx, E_["drag"], 2.2, .35); hiss(sfx, E_["drag"] + .4, 1.6, .1)
spin(E_["window"] - .1, .5, .26); whoosh(sfx, E_["window"] + .75, .5); chain(E_["window"] + .6, 2.6, .24, 32); wind(E_["allway"], 1.8, .18); bell(sfx, E_["grab"] - .35, .12); thump(E_["grab"] - .3, .7); shimmer(E_["grab"] - .3, 1, .3, 24)
for k in ("grab", "then1", "then2"): thump(E_[k] + .1, .55); clang(sfx, E_[k] + .12, .16); chain(E_[k] + .1, .4, .16, 24)
crowd(sfx, E_["then2"], 1.2, .2); cheer(sfx, E_["whole"], E_["cant"] - E_["whole"], .34)
_t = E_["whole"]
while _t < E_["cant"]: thump(_t, .5); creak(sfx, _t + .1, .07); chain(_t, .3, .12, 26); _t += .62
beamsnd(E_["whole"], 1.8, .12); rumble(sfx, E_["slid"], E_["cant"] - E_["slid"], .4); growl(E_["slid"], 1.4, .34, 55); heavy(E_["ten"] - .6, E_["cell"], .22, .5); stomp(E_["cell"] + .5, 1.1); bars(E_["cell"] + .6, .25)
roar(sfx, E_["cant"] + .1, 1.8, .22, 95, 40); clang(sfx, E_["cant"] + .3, .2); clang(sfx, E_["cant"] + .9, .2); shimmer(E_["turns"] + 1.0, 1.4, .3, 24)
creak(sfx, E_["door"], .16); whoosh(sfx, E_["slam"] + .1, .5); bars(E_["slam"] + .25, 1.0); rumble(sfx, E_["slam"] + .2, 1.2, .4); chain(E_["slam"] + .45, .7, .26, 34); clang(sfx, E_["slam"] + .95, .35)
place(sfx, boom(.8, 85, 30, 2.4), E_["light"]); shimmer(E_["light"], 2.4, .7, 80); magic(E_["light"], .07, 400, 1900, 1.0); bell(sfx, E_["light"] + .1, .18); cheer(sfx, E_["light"] + .1, 1.6, .34)
# home, and the last look at the moon
flap(E_["flew"], 1.6, 2.4, .26); wind(E_["flew"], 1.8, .1); fire(sfx, E_["walked"], E_["tonight"] - E_["walked"], .07); steps(sfx, E_["walked"], E_["carve"], .26, .3)
for k in range(4): place(sfx, bp(rng.standard_normal(int(.22 * SR)), 900, 3800) * np.hanning(int(.22 * SR)) * .15, E_["carve"] + .05 + k * .33)
ting(sfx, E_["grown"], .1); laughs(E_["grown"] + .2, 1.0, .1); shimmer(E_["grown"], 1.2, .3, 20); wind(E_["tonight"], 4.2, .05); hoot(E_["tonight"] + .5, .03); growl(E_["face"] + .5, 1.6, .24, 45); place(sfx, boom(.6, 50, 26, 2), E_["face"] + .3)
cheer(sfx, E_["ourturn"], DUR - E_["ourturn"] - .2, .2); chain(E_["ourturn"] + .2, 1.6, .2, 24); thump(E_["ourturn"] + .5, .5); thump(E_["ourturn"] + 1.2, .5); shimmer(E_["ourturn"] + .4, 2, .4, 40)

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

