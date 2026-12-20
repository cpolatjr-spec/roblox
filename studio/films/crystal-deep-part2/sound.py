"""Timeline + soundtrack for "Crystal Deep, part 2: The Lake of Lights" (film-specific: copy and edit this for each new film).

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
SEQ = [("P", 0.6, 0), ("L", 1, .4), ("L", 2, .35), ("L", 3, .3), ("L", 4, .3), ("L", 5, .55),
       ("L", 6, .3), ("L", 7, .35), ("L", 8, .45), ("L", 9, .35), ("L", 10, .3), ("L", 11, .35),
       ("L", 12, .35), ("L", 13, .6), ("L", 14, .35), ("L", 15, .45), ("L", 16, .3), ("L", 17, .3),
       ("L", 18, .25), ("L", 19, .4), ("L", 20, .45), ("L", 21, .35), ("L", 22, .3), ("L", 23, .35),
       ("L", 24, .35), ("L", 25, .35), ("L", 26, .6), ("L", 27, .3), ("L", 28, .5), ("L", 29, .5),
       ("L", 30, .5), ("L", 31, .3), ("L", 32, .3), ("L", 33, .45), ("L", 34, .5), ("L", 35, 1.4), ("B", "card", 0), ("L", 36, 3.2)]

R_, Y_, C_, G_, P_, O_ = "#ff4a3d", "#ffd23f", "#7fe9ff", "#4dff7a", "#d59bff", "#ff9a3c"
COLORS = {1: {"baron": R_, "crystal": P_, "hunting": R_}, 2: {"nib": Y_, "three": Y_, "crystal": P_, "heavier": O_, "warmer": O_},
          3: {"mushroom": P_, "forest": P_, "pink": P_, "blue": C_}, 4: {"spores": P_, "snow": C_, "glowing": Y_, "bugs": Y_},
          5: {"beautiful": C_, "stomping": R_}, 6: {"golems": R_, "guards": R_, "stone": R_, "crystals": P_, "three": R_},
          7: {"five": R_, "smashing": R_}, 8: {"rock": Y_, "burst": P_, "pink": P_, "cloud": P_}, 9: {"thing": C_, "swung": R_, "smashed": R_},
          10: {"underground": C_, "lake": C_}, 11: {"black": C_, "wide": C_, "thousands": C_, "glowing": C_, "fish": C_},
          12: {"boat": Y_, "pushed": Y_}, 13: {"halfway": C_, "every": R_, "once": R_}, 14: {"light": Y_, "deep": C_, "ball": Y_, "stalk": Y_},
          15: {"mouth": R_, "house": R_, "needle": R_, "teeth": R_}, 16: {"crystal": P_, "glowing": P_}, 17: {"jacket": Y_, "shining": P_},
          18: {"nib": Y_, "lantern": Y_}, 19: {"swallowed": R_, "bite": R_, "dark": C_}, 20: {"rowed": Y_, "burned": O_},
          21: {"baron": R_, "twenty": R_, "golems": R_}, 23: {"golem": R_, "nib": Y_, "high": R_},
          25: {"shaking": C_}, 26: {"cracked": Y_, "gold": Y_, "light": Y_}, 27: {"face": R_, "scared": R_},
          29: {"claw": P_, "crystal": P_}, 30: {"bright": Y_, "froze": C_}, 31: {"tower": P_, "glowing": P_},
          32: {"flashing": P_, "mine": Y_}, 33: {"thump": R_}, 34: {"thump": R_}, 35: {"heartbeat": R_}, 36: {"continued": P_}}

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
        for k, word in enumerate(words):
            d = m["dur"] * w[k] / s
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


# story events, shared with story.js / engine.js through BEATS
EV = {"hunt": W(1, "and"), "tunnels": L0(2), "heavier": W(2, "heavier"), "warmer": W(2, "warmer"), "forest": L0(3), "giant": W(3, "giant"),
      "spores": L0(4), "bugs": W(4, "tiny"), "beautiful": L0(5), "stomp": W(5, "stomping"), "golems": L0(6), "backs": W(6, "solid"),
      "five": L0(7), "smash": W(7, "smashing"), "throw": W(8, "threw"), "pop": W(8, "burst"), "blind": L0(9), "swung": W(9, "swung"),
      "bump": W(9, "smashed") + 0.15, "out": L0(10), "lakeRev": W(10, "all"), "lake": L0(11), "fish": W(11, "and"), "boat": L0(12),
      "push": W(12, "pushed"), "half": L0(13), "flee": W(13, "swam"), "lure": L0(14), "ball": W(14, "a", 1), "mouth": L0(15),
      "teeth": W(15, "needle"), "after": L0(16), "bagGlow": W(16, "my"), "wrap": L0(17), "shine": W(17, "but"), "grabL": W(18, "grabbed"),
      "throwL": W(18, "threw") + 0.1, "turn": L0(19), "bite": W(19, "bite"), "sank": W(19, "then"), "row": L0(20), "shore": L0(21),
      "twenty": W(21, "twenty"), "thank": L0(22), "grab": W(23, "grabbed"), "lift": W(23, "lifted"), "demand": L0(24), "take": L0(25),
      "shaking": W(25, "my"), "crack": W(26, "cracked") + 0.1, "line": W(26, "a"), "face": L0(27), "scared": W(27, "for"), "no": L0(28),
      "push2": L0(29), "claw": W(29, "a"), "bright": L0(30), "froze": W(30, "every"), "look": L0(31), "tower": W(31, "glowing"),
      "flash": L0(32), "sync": W(32, "in"), "thump1": L0(33), "thump2": L0(34), "all": L0(35), "end": L1(35) + 1.2}
beats.update({k: round(v, 3) for k, v in EV.items()})
with open(f"{FD}/timeline.js", "w") as f:
    f.write("// Generated by sound.py: narration line times, story beats and word captions.\n")
    f.write(f"export const DURATION = {DUR};\nexport const LINES = {json.dumps(lines)};\nexport const BEATS = {json.dumps(beats)};\n")
    f.write(f"export const CAPTIONS = {json.dumps(caps)};\n")
print("events", {k: round(v, 2) for k, v in EV.items()})
def pluck(f, ln=0.6, g=0.1):
    n = int(ln * SR); p = int(SR / f); buf = rng.uniform(-1, 1, p).astype(np.float32); out = np.zeros(n, np.float32)
    for i in range(n):
        out[i] = buf[i % p]; buf[i % p] = 0.5 * (buf[i % p] + buf[(i + 1) % p]) * 0.996
    return out * g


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
E_ = beats
OMEN, OMEN2 = [38, 45, 50, 53, 57], [34, 46, 50, 53, 58]
RUN = [40, 47, 52, 55, 59]
WONDER, WONDER2 = [38, 50, 57, 62, 66, 69], [43, 50, 59, 62, 67, 71]
TENSE = [38, 45, 50, 53]
ACT1, ACT2 = [38, 45, 50, 53, 57, 62], [41, 48, 53, 57, 60, 65]
LAKE, LAKE2 = [36, 48, 55, 59, 62, 67], [41, 48, 53, 57, 60, 64]
DEEP = [33, 40, 45, 48]
VILL, VILL2 = [37, 44, 49, 52, 55], [36, 43, 48, 51, 54]
MYST, MYST2 = [39, 51, 55, 58, 62], [40, 52, 56, 59, 64]
cues = [(0, E_["tunnels"], OMEN, .09, 900), (E_["tunnels"], E_["forest"], RUN, .08, 1100), (E_["forest"], E_["stomp"], WONDER, .08, 1600),
        (E_["stomp"], E_["throw"], TENSE, .09, 900), (E_["throw"], E_["out"], ACT1, .1, 1600), (E_["out"], E_["lake"], ACT2, .09, 1800),
        (E_["lake"], E_["half"], LAKE, .08, 1500), (E_["half"], E_["lure"], LAKE2, .06, 900), (E_["lure"], E_["mouth"], DEEP, .07, 600),
        (E_["mouth"], E_["sank"], ACT1, .1, 1300), (E_["sank"], E_["shore"], ACT2, .09, 1500), (E_["shore"], E_["take"], VILL, .1, 800),
        (E_["take"], E_["crack"], VILL2, .08, 700), (E_["crack"], E_["bright"], MYST, .09, 1600), (E_["bright"], E_["look"], MYST2, .1, 2200),
        (E_["look"], E_["end"], OMEN2, .1, 1000)]
for t0, t1, ns, amp, cut in cues:
    place(music, pad(ns, max(0.5, t1 - t0), amp, cut), t0)
def plink(f, g):
    n = int(1.6 * SR); tt = np.arange(n) / SR; e = np.exp(-tt * 3.2) * np.minimum(1, np.arange(n) / (0.004 * SR))
    return ((np.sin(2 * np.pi * f * tt) + 0.35 * np.sin(2 * np.pi * f * 2.01 * tt) * np.exp(-tt * 3)) * e * g).astype(np.float32)
for a0, a1, arp, step, g in ((E_["forest"], E_["stomp"] - .2, [74, 78, 81, 86, 81, 78, 76, 81], 0.3, .045), (E_["lake"], E_["half"], [67, 71, 74, 79, 74, 71, 72, 76], 0.34, .04),
                             (E_["crack"], E_["bright"], [63, 67, 70, 75, 70, 67], 0.4, .045)):
    tt0, k = a0, 0
    while tt0 < a1:
        place(music, plink(note(arp[k % len(arp)]), g), tt0); k += 1; tt0 += step
for t0, t1, bpm, g in ((E_["hunt"], E_["forest"] - .3, 112, .09), (E_["stomp"], E_["throw"], 70, .0), (E_["throw"], E_["lake"], 132, .11),
                       (E_["mouth"], E_["shore"], 128, .11), (E_["shore"], E_["crack"], 80, .1)):
    tt0 = t0
    while tt0 < t1 and g > 0:
        place(music, boom(g, 60, 40, 0.6), tt0); tt0 += 60 / bpm
for t0, t1 in ((E_["five"], E_["pop"]), (E_["ball"], E_["mouth"]), (E_["push2"], E_["bright"]), (E_["flash"], E_["thump1"])):
    n = int((t1 - t0) * SR); tt = np.linspace(0, 1, n)
    place(music, (lp(rng.standard_normal(n), 3500) * tt ** 3 * .08 + np.sin(2 * np.pi * np.cumsum(180 + 620 * tt ** 2) / SR) * tt ** 2 * .04).astype(np.float32), t0)
for k in (E_["pop"], E_["mouth"], E_["bright"], E_["thump1"]):
    i = int((k - 0.1) * SR); music[i:i + int(0.1 * SR)] *= np.linspace(1, 0.05, int(0.1 * SR))
_tt = np.arange(N) / SR
music *= np.interp(_tt, [0, E_["half"], E_["flee"], E_["lure"], E_["mouth"], E_["thump1"] - .2, E_["thump1"], E_["all"], DUR], [1, 1, .55, .5, 1, 1, .45, .6, 1]).astype(np.float32)
i = int(E_["end"] * SR); music[i:] *= np.linspace(1, 0, N - i).clip(0, 1)
music = reverb(music, 3.2, 0.4)

# ---------------- sound effects ----------------
sfx = np.zeros(N, np.float32)
n = N; tt = np.arange(n) / SR
cave = lp(rng.standard_normal(n).astype(np.float32), 160) * 4 * (0.7 + 0.3 * np.sin(2 * np.pi * tt / 9))
place(sfx, cave * 0.05, 0)
for t0 in np.arange(0.8, DUR - 2, 1.9):
    tk = t0 + rng.uniform(0, 1.4); f = rng.uniform(900, 1900); m = int(0.12 * SR); ts = np.arange(m) / SR
    place(sfx, np.sin(2 * np.pi * np.cumsum(f + 1400 * ts / 0.12) / SR) * np.exp(-ts * 45) * np.minimum(1, np.arange(m) / (0.004 * SR)) * 0.03, tk)
tinkles(sfx, 0.4, 30, 3.0, 0.4)
def stomp(t0, g):
    place(sfx, boom(g, 55, 28, 1.0), t0); place(sfx, noise_burst(0.12, 300, 10, g * .25), t0)
def wash(t0, ln, a, b, g):
    m = int(ln * SR); u = np.linspace(0, 1, m)
    place(sfx, bp(rng.standard_normal(m), a, b) * np.clip(u * 4, 0, 1) * np.clip((1 - u) * 4, 0, 1) * g, t0)
def heartbeat(t0, g):
    for d, a in ((0, 1), (0.22, .6)):
        place(sfx, boom(g * a, 70, 38, 0.45), t0 + d)
# 1: marching golems, the Baron's search
for k in range(6):
    stomp(E_["hunt"] + k * 0.62, .25)
# 2: running feet in the tunnel, heartbeat in the bag
steps(sfx, E_["tunnels"], E_["forest"] - .3, 0.2, .1)
heartbeat(E_["heavier"], .2); heartbeat(E_["warmer"], .28)
# 3-4: the forest: soft wind, moth wings
wash(E_["forest"], E_["stomp"] - E_["forest"], 400, 2500, .03)
for k in range(10):
    t0 = E_["spores"] + rng.uniform(0, E_["stomp"] - E_["spores"]); m = int(0.35 * SR); u = np.linspace(0, 1, m)
    place(sfx, bp(rng.standard_normal(m), 600, 2400) * (0.5 + 0.5 * np.sin(2 * np.pi * 22 * u * 0.35)) * np.sin(np.pi * u) * .03, t0)
# 5-7: stomps getting louder, mushrooms smashed
for k, t0 in enumerate(np.arange(E_["stomp"], E_["throw"] - .2, 0.75)):
    stomp(t0, min(.6, .22 + k * .05))
for k in range(5):
    t0 = E_["smash"] + k * 0.42; place(sfx, noise_burst(0.35, 150, 6, .3), t0); creak(sfx, t0 + .05, .08); place(sfx, boom(.35, 70, 30, 1.0), t0 + .1)
# 8: the throw, the cap bursts
whoosh(sfx, E_["throw"] + .1, .12); place(sfx, noise_burst(0.5, 200, 5, .45), E_["pop"]); place(sfx, boom(.5, 90, 40, 1.2), E_["pop"])
wash(E_["pop"], 2.5, 300, 3000, .12)
# 9: swinging and crashing into each other
whoosh(sfx, E_["swung"], .15); whoosh(sfx, E_["swung"] + .4, .12)
place(sfx, boom(.8, 65, 26, 1.8), E_["bump"]); clatter(sfx, E_["bump"], 30, .5, .2)
# 10: running out, the lake opens up
steps(sfx, E_["out"], E_["lake"] - .2, 0.19, .1)
wash(E_["lakeRev"], E_["half"] - E_["lakeRev"], 150, 1200, .05)
# 12: jumping in, pushing off, oars
place(sfx, noise_burst(0.2, 300, 8, .15), E_["push"] - .6); splash(sfx, E_["push"], .15, 1.0)
for t0 in np.arange(E_["push"] + .8, E_["half"] + 1.0, 1.4):
    splash(sfx, t0, .05, .6); creak(sfx, t0 - .3, .04)
# 13: every fish swims away at once
for k in range(24):
    place(sfx, bp(rng.standard_normal(int(.25 * SR)), 800, 4000) * np.exp(-np.linspace(0, 6, int(.25 * SR))) * .06, E_["flee"] + rng.uniform(0, .8))
bubbles(sfx, E_["flee"], 1.2, 20, .05)
# 14-15: the lure rises, the giant fish surfaces
place(sfx, sweep(300, 700, 2.0, .03), E_["lure"]); bubbles(sfx, E_["lure"], 3.0, 30, .05)
splash(sfx, E_["mouth"], .45, 2.2); roar(sfx, E_["mouth"] + .3, 2.2, .3, 160, 60)
# 16-17: the bag glows
heartbeat(E_["bagGlow"], .3); heartbeat(E_["bagGlow"] + .9, .25); place(sfx, sweep(500, 900, 1.0, .03), E_["bagGlow"])
heartbeat(E_["shine"], .22)
# 18-19: the lantern flies, the bite, the fish sinks
whoosh(sfx, E_["throwL"], .15); splash(sfx, E_["throwL"] + 1.2, .2, 1.0)
whoosh(sfx, E_["turn"], .1); place(sfx, boom(.7, 80, 30, 1.6), E_["bite"]); splash(sfx, E_["bite"], .4, 1.8)
bubbles(sfx, E_["sank"], 2.5, 30, .06)
# 20: rowing hard
for t0 in np.arange(E_["row"], E_["shore"] + .3, 0.6):
    splash(sfx, t0, .09, .5); creak(sfx, t0 - .15, .05)
# 21-24: the far shore, golems, Nib lifted
wash(E_["shore"], E_["take"] - E_["shore"], 200, 2500, .05)
place(sfx, noise_burst(0.2, 400, 8, .2), E_["grab"]); whoosh(sfx, E_["lift"], .12)
# 25-30: shaking hands, the crack, the claw, the light
heartbeat(E_["take"] + .3, .25); heartbeat(E_["shaking"], .3)
place(sfx, noise_burst(0.08, 2500, 14, .3), E_["crack"]); ting(sfx, E_["crack"], .1); tinkles(sfx, E_["crack"], 20, .3, .7)
place(sfx, sweep(400, 1200, 1.6, .04), E_["line"])
heartbeat(E_["face"] + .4, .28)
cracks(sfx, E_["push2"] + .3, E_["claw"] + .8, 20, .5); heartbeat(E_["claw"], .35)
place(sfx, sweep(200, 2400, 1.6, .07), E_["bright"]); place(sfx, boom(.6, 90, 30, 2.4), E_["bright"] + .4); tinkles(sfx, E_["bright"] + .4, 40, .8, .8)
# 31-34: the tower: every crystal beating with the egg
for k in ("thump1", "thump2"):
    heartbeat(E_[k], .55)
for k in range(4):
    heartbeat(E_["flash"] + k * 0.75, .2)
heartbeat(E_["all"] + .2, .4); heartbeat(E_["all"] + 1.2, .45)
place(sfx, boom(.5, 70, 30, 2.0), E_["card"])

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
