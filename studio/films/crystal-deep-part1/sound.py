"""Timeline + soundtrack for "Pirates, part 2: Night Creatures" (film-specific: copy and edit this for each new film).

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
SEQ = [("P", 1.6, 0), ("L", 1, 1.0), ("L", 2, .9), ("L", 3, .8), ("L", 4, .8), ("L", 5, .9),
       ("L", 6, .8), ("L", 7, .7), ("L", 8, .8), ("L", 9, .7), ("L", 10, .8), ("L", 11, .9),
       ("L", 12, .6), ("L", 13, .6), ("L", 14, .8), ("L", 15, .6), ("L", 16, .8), ("L", 17, .6),
       ("L", 18, .5), ("L", 19, .6), ("L", 20, .6), ("L", 21, .4), ("L", 22, .5), ("L", 23, .6),
       ("L", 24, .6), ("L", 25, .4), ("L", 26, .5), ("L", 27, .6), ("L", 28, .7), ("L", 29, .9),
       ("L", 30, .6), ("L", 31, .5), ("L", 32, .8), ("L", 33, 1.0), ("L", 34, .9), ("L", 35, .5),
       ("L", 36, .6), ("L", 37, 1.0), ("L", 38, 1.6), ("B", "card", 0), ("L", 39, 3.6)]

# ElevenLabs Adam narrator (2026-12-20): the voice is ~1.4x faster with short even pauses, so the gaps between lines
# shrink too (x0.6 for short gaps, x0.8 for the dramatic ones); the cliffhanger and end card keep theirs.
SEQ = [(k, v, p if (k == "L" and v >= 38) else round(p * (.6 if p < 1 else .8), 2)) for k, v, p in SEQ]

R_, Y_, C_, G_, P_, O_ = "#ff4a3d", "#ffd23f", "#7fe9ff", "#4dff7a", "#d59bff", "#ff9a3c"
COLORS = {1: {"sky": C_, "underground": P_}, 2: {"crystals": P_, "purple": P_, "blue": C_, "gold": Y_, "stars": Y_},
          3: {"waterfalls": C_, "lakes": C_, "shine": C_}, 4: {"lava": O_, "orange": O_, "steam": C_},
          5: {"mushrooms": P_, "moths": Y_}, 6: {"glimmer": Y_, "hollow": Y_, "fish": C_, "blue": C_},
          7: {"one": R_, "crystal": P_, "baron": R_}, 8: {"tower": P_, "thousand": P_, "ceiling": P_},
          9: {"bell": Y_, "mines": O_}, 10: {"nib": Y_, "deepest": O_, "hot": O_}, 11: {"bell": Y_},
          12: {"crystal": P_, "purple": P_, "gold": Y_}, 13: {"warm": O_}, 14: {"thump": R_, "heartbeat": R_},
          15: {"baron": R_}, 16: {"bag": Y_}, 17: {"guards": R_, "glowing": P_}, 18: {"guard": R_, "tower": P_},
          19: {"crystal": Y_}, 20: {"crystal": P_, "baron": R_, "gold": Y_, "shards": P_, "lamps": Y_},
          21: {"ran": Y_}, 22: {"shaking": R_}, 23: {"drill": R_, "worm": R_, "spinning": R_},
          24: {"market": Y_, "split": R_, "fish": C_}, 25: {"bridge": Y_, "lava": O_}, 26: {"knife": Y_, "ropes": Y_},
          27: {"dropped": R_, "slammed": R_}, 28: {"lava": O_}, 29: {"steam": C_, "sparks": O_, "quiet": C_},
          30: {"red": R_, "hot": R_}, 31: {"crack": Y_, "sideways": Y_}, 32: {"pebbles": Y_, "big": R_},
          33: {"dark": C_}, 34: {"crystal": P_, "thump": R_, "faster": R_}, 35: {"baron": R_},
          36: {"idea": Y_}, 37: {"cave": R_, "down": R_}, 38: {"moved": P_}, 39: {"continued": P_}}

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
EV = {"tour": L0(2), "falls": L0(3), "lava": L0(4), "shrooms": L0(5), "village": L0(6), "baron0": W(7, "crystal"), "tower": L0(8),
      "bell": W(9, "rings"), "march": W(9, "we"), "tunnel": L0(10), "hit": W(11, "hit") + 0.1, "crystal": L0(12), "touch": W(13, "put") + 0.3,
      "warm": W(13, "warm"), "thump1": W(14, "thump"), "thump2": W(14, "thump", 1), "back": W(15, "backed"), "hid": W(16, "hid"),
      "gate": L0(17), "glow": W(17, "glowing"), "grab": W(18, "grabbed"), "boom": W(18, "boomed"), "bring": L0(19), "look": L0(20),
      "pull": W(21, "pulled"), "run": W(21, "ran"), "shake": W(22, "shaking"), "burst": W(23, "burst"), "worm": W(23, "giant"),
      "tore": W(24, "tore"), "split": W(24, "split"), "fish": W(24, "glowing"), "bridge": L0(25), "behind": W(25, "drill"),
      "cut": W(26, "cut") + 0.15, "drop": W(27, "dropped"), "swing": W(27, "swung"), "slam": W(27, "slammed"),
      "plunge": L0(28), "smash": W(28, "smashed") + 0.2, "steam": L0(29), "sparks": W(29, "sparks"), "quiet": W(29, "quiet"),
      "spin": W(30, "spinning"), "climb": W(30, "climbing"), "crack": L0(31), "squeeze": W(31, "squeeze"),
      "drillHit": W(32, "hit"), "pebbles": W(32, "pebbles"), "follow": W(32, "follow"), "dark": L0(33),
      "glowUp": W(34, "glowed"), "thump3": W(34, "thump"), "thump4": W(34, "thump", 1), "voice": L0(35), "idea": L0(36),
      "bringDown": W(37, "bring"), "moved": W(38, "moved"), "out": L1(38) + 1.4}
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
WONDER, WONDER2 = [38, 50, 57, 62, 66, 69], [43, 50, 59, 62, 67, 71]
HOME = [43, 55, 59, 62, 67]
OMEN, OMEN2 = [38, 45, 50, 53, 57], [34, 46, 50, 53, 58]
MINE = [45, 52, 57, 60, 64]
MYST, MYST2 = [39, 51, 55, 58, 62], [40, 52, 56, 59, 64]
TENSE = [38, 45, 50, 53]
VILL, VILL2 = [37, 44, 49, 52, 55], [36, 43, 48, 51, 54]
ACT1, ACT2 = [38, 45, 50, 53, 57, 62], [41, 48, 53, 57, 60, 65]
DEEP = [33, 40, 45, 48]
cues = [(0, E_["village"], WONDER, .08, 1500), (E_["village"], E_["baron0"], HOME, .07, 1800), (E_["baron0"] - .1, E_["bell"], OMEN, .08, 900),
        (E_["bell"], E_["tunnel"], OMEN2, .07, 1000), (E_["tunnel"], E_["hit"], MINE, .06, 1100), (E_["hit"], E_["touch"], MYST, .07, 1600),
        (E_["touch"], E_["gate"], MYST2, .08, 1400), (E_["gate"], E_["boom"], TENSE, .08, 900), (E_["boom"], E_["pull"], VILL, .1, 800),
        (E_["pull"], E_["burst"], ACT1, .1, 1500), (E_["burst"], E_["bridge"], ACT2, .11, 2000), (E_["bridge"], E_["slam"], ACT1, .11, 1800),
        (E_["slam"], E_["quiet"], ACT2, .1, 1500), (E_["quiet"], E_["spin"], DEEP, .06, 600), (E_["spin"], E_["dark"], ACT1, .1, 1400),
        (E_["dark"], E_["voice"], DEEP, .06, 500), (E_["voice"], E_["bringDown"], VILL2, .09, 800), (E_["bringDown"], E_["out"], VILL, .11, 1000)]
for t0, t1, ns, amp, cut in cues:
    place(music, pad(ns, max(0.5, t1 - t0), amp, cut), t0)
# crystal arpeggio (bell-like sines) over the world tour and the village; a slower, darker one when the crystal is found
def plink(f, g):
    n = int(1.6 * SR); tt = np.arange(n) / SR; e = np.exp(-tt * 3.2) * np.minimum(1, np.arange(n) / (0.004 * SR))
    return ((np.sin(2 * np.pi * f * tt) + 0.35 * np.sin(2 * np.pi * f * 2.01 * tt) * np.exp(-tt * 3)) * e * g).astype(np.float32)
for a0, a1, arp, step, g in ((1.0, E_["village"], [74, 78, 81, 86, 81, 78, 76, 81], 0.42, .05), (E_["village"], E_["baron0"] - .3, [67, 71, 74, 79, 74, 71, 72, 76], 0.36, .045),
                             (E_["crystal"], E_["gate"] - .3, [63, 67, 70, 75, 70, 67], 0.6, .04)):
    tt0, k = a0, 0
    while tt0 < a1:
        place(music, plink(note(arp[k % len(arp)]), g), tt0); k += 1; tt0 += step
# low drum pulses under the tension and the chase
for t0, t1, bpm, g in ((E_["gate"], E_["boom"], 76, .1), (E_["pull"], E_["burst"], 120, .1), (E_["burst"], E_["quiet"], 136, .12), (E_["spin"], E_["crack"] + 2, 128, .1),
                      (E_["bringDown"], E_["moved"], 84, .12)):
    tt0 = t0
    while tt0 < t1:
        place(music, boom(g, 60, 40, 0.6), tt0); tt0 += 60 / bpm
# risers into the big hits
for t0, t1 in ((E_["shake"], E_["burst"]), (E_["bridge"], E_["drop"]), (E_["climb"], E_["drillHit"]), (E_["bringDown"], E_["moved"])):
    n = int((t1 - t0) * SR); tt = np.linspace(0, 1, n)
    place(music, (lp(rng.standard_normal(n), 3500) * tt ** 3 * .08 + np.sin(2 * np.pi * np.cumsum(180 + 620 * tt ** 2) / SR) * tt ** 2 * .04).astype(np.float32), t0)
for k in (E_["burst"], E_["drop"], E_["smash"], E_["drillHit"], E_["moved"]):
    i = int((k - 0.1) * SR); music[i:i + int(0.1 * SR)] *= np.linspace(1, 0.05, int(0.1 * SR))
_tt = np.arange(N) / SR
music *= np.interp(_tt, [0, E_["quiet"] - .3, E_["quiet"], E_["spin"] - .3, E_["spin"], E_["dark"] - .3, E_["dark"], E_["voice"] - .3, E_["voice"], DUR], [1, 1, .6, .6, 1, 1, .6, .6, 1, 1]).astype(np.float32)
i = int(E_["out"] * SR); music[i:] *= np.linspace(1, 0, N - i).clip(0, 1)
music = reverb(music, 3.2, 0.4)

# ---------------- sound effects ----------------
sfx = np.zeros(N, np.float32)
n = N; tt = np.arange(n) / SR
# the cave: a deep drone that is always there (quieter in the tunnel), and far water drips
cave = lp(rng.standard_normal(n).astype(np.float32), 160) * 4 * (0.7 + 0.3 * np.sin(2 * np.pi * tt / 9))
place(sfx, cave * np.interp(tt, [0, E_["tunnel"], E_["tunnel"] + 1, E_["gate"] - 1, E_["gate"], DUR], [1, 1, .5, .5, 1, 1]) * 0.05, 0)
for t0 in np.arange(0.8, DUR - 2, 1.7):
    tk = t0 + rng.uniform(0, 1.4); f = rng.uniform(900, 1900); m = int(0.12 * SR); ts = np.arange(m) / SR
    place(sfx, np.sin(2 * np.pi * np.cumsum(f + 1400 * ts / 0.12) / SR) * np.exp(-ts * 45) * np.minimum(1, np.arange(m) / (0.004 * SR)) * 0.035, tk)
tinkles(sfx, 0.5, 60, 4.0, 0.5)                                                                 # crystals chiming high above
# the waterfall and the lakes, then the lava
def wash(t0, ln, a, b, g):
    m = int(ln * SR); u = np.linspace(0, 1, m)
    place(sfx, bp(rng.standard_normal(m), a, b) * np.clip(u * 4, 0, 1) * np.clip((1 - u) * 4, 0, 1) * g, t0)
wash(E_["falls"] - .5, E_["lava"] - E_["falls"] + 1.0, 200, 3500, .18)
rumble(sfx, E_["lava"] - .3, E_["shrooms"] - E_["lava"] + .8, .3, 38); bubbles(sfx, E_["lava"], E_["shrooms"] - E_["lava"], 20, .05)
for k in range(10):                                                                             # moth wings fluttering past
    t0 = E_["shrooms"] + rng.uniform(0, E_["village"] - E_["shrooms"] - .5); m = int(0.35 * SR); u = np.linspace(0, 1, m)
    place(sfx, bp(rng.standard_normal(m), 600, 2400) * (0.5 + 0.5 * np.sin(2 * np.pi * 22 * u * 0.35)) * np.sin(np.pi * u) * .03, t0)
crowd(sfx, E_["village"], E_["baron0"] - E_["village"] + 1, .12)                                  # the busy village
for k in range(6):
    place(sfx, noise_burst(0.05, 1200, 12, .05), E_["village"] + 1 + k * 1.3 + rng.uniform(0, .4))  # market clatter
wash(E_["village"], 4.0, 300, 2200, .05)                                                        # the river
bell(sfx, E_["bell"], .1); bell(sfx, E_["bell"] + 1.6, .08); bell(sfx, E_["bell"] + 3.2, .06)
steps(sfx, E_["march"], E_["tunnel"] - .2, 0.36, .12)
# the tunnel: pickaxes ringing on rock
tk = E_["tunnel"] + .3
while tk < E_["hit"] - .9:
    clang(sfx, tk, .05 * rng.uniform(.6, 1)); tk += rng.uniform(.55, .85)
clang(sfx, E_["hit"], .14); ting(sfx, E_["hit"] + .02, .12); tinkles(sfx, E_["hit"], 40, .3, .8)
ting(sfx, E_["crystal"] + .2, .06)
whoosh(sfx, E_["touch"], .06)
def heartbeat(t0, g):
    for d, a in ((0, 1), (0.22, .6)):
        place(sfx, boom(g * a, 70, 38, 0.45), t0 + d)
for k in ("thump1", "thump2", "thump3", "thump4"):
    heartbeat(E_[k], .45)
for k in range(5):                                                                              # soft heartbeat inside the bag, under the gate scene
    heartbeat(E_["gate"] + 0.6 + k * 1.1, .12)
steps(sfx, E_["back"], E_["back"] + 1.2, 0.3, .1)
place(sfx, sweep(500, 900, 1.0, .03), E_["glow"]); tinkles(sfx, E_["glow"], 12, .3, .5)
crowd(sfx, E_["gate"], E_["boom"] - E_["gate"], .06)
place(sfx, noise_burst(0.15, 800, 8, .12), E_["grab"])
rumble(sfx, E_["boom"] - .1, 2.2, .3, 42)
whoosh(sfx, E_["pull"], .12); steps(sfx, E_["run"], E_["shake"], 0.2, .1)
rumble(sfx, E_["shake"], E_["burst"] - E_["shake"] + .5, .45, 34)
shatter(sfx, E_["burst"], 1.0); place(sfx, boom(.8, 80, 30, 2.4), E_["burst"])
# the drill machine: a grinding iron roar with a whining bit, loud while it is moving
def drill_engine(t0, t1, g):
    m = int((t1 - t0) * SR); u = np.linspace(0, 1, m); ts = np.arange(m) / SR
    f = 46 + 4 * np.sin(2 * np.pi * 0.7 * ts)
    body = np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * 0.25 + np.sin(2 * np.pi * np.cumsum(f * 2) / SR) * 0.25
    grind = bp(rng.standard_normal(m), 300, 1800) * (0.6 + 0.4 * np.sin(2 * np.pi * 11 * ts))
    whine = np.sin(2 * np.pi * np.cumsum(820 + 60 * np.sin(2 * np.pi * 3 * ts)) / SR) * 0.08
    clank = np.zeros(m, np.float32)
    for k in np.arange(0, ts[-1], 0.27):
        i = int(k * SR); c = noise_burst(0.04, 1500, 14, .3); clank[i:i + len(c)] += c[: m - i]
    env = np.clip(u * (t1 - t0) / 0.6, 0, 1) * np.clip((1 - u) * (t1 - t0) / 0.8, 0, 1)
    place(sfx, lp(body + grind * 0.5 + whine + clank, 4000) * env * g, t0)
drill_engine(E_["burst"] - .2, E_["plunge"] + .3, .3)
drill_engine(E_["spin"] - .3, E_["follow"] + 3, .26)
wood_crash(sfx, E_["tore"], .45); clatter(sfx, E_["tore"], 20, .4, .15)
wood_crash(sfx, E_["split"], .5); creak(sfx, E_["split"] + .2, .12)
splash(sfx, E_["fish"], .3, 1.5); bubbles(sfx, E_["fish"], 2.0, 14, .05)
steps(sfx, E_["bridge"], E_["behind"], 0.19, .12)
for k in range(5):
    creak(sfx, E_["behind"] + k * .45, .1)
for k in range(2):
    place(sfx, noise_burst(0.07, 1500, 10, .3), E_["cut"] + k * 0.4); ting(sfx, E_["cut"] + k * 0.4, .03)
whoosh(sfx, E_["drop"], .25); whoosh(sfx, E_["swing"], .2)
wood_crash(sfx, E_["slam"], .55); place(sfx, boom(.6, 70, 30, 1.6), E_["slam"])
splash(sfx, E_["plunge"] + .2, .35, 1.8); place(sfx, boom(.7, 60, 28, 2.0), E_["smash"])
bubbles(sfx, E_["smash"], 3.0, 30, .07); hiss(sfx, E_["steam"], E_["quiet"] - E_["steam"] + 2.5, .08)
for k in range(30):                                                                             # sparks crackling
    place(sfx, noise_burst(0.02, 2500, 14, .08 * rng.uniform(.4, 1)), E_["sparks"] + rng.exponential(.5))
m = int(1.4 * SR); u = np.linspace(0, 1, m)                                                     # scraping through the crack
place(sfx, bp(rng.standard_normal(m), 400, 2500) * (0.5 + 0.5 * np.sin(2 * np.pi * 5 * u * 1.4)) * np.sin(np.pi * u) * .07, E_["squeeze"])
place(sfx, boom(.8, 75, 30, 2.0), E_["drillHit"]); clatter(sfx, E_["drillHit"], 30, .3, .2)
clatter(sfx, E_["pebbles"], 50, .9, .08)
place(sfx, sweep(400, 800, 1.2, .03), E_["glowUp"]); tinkles(sfx, E_["glowUp"], 10, .3, .4)
rumble(sfx, E_["bringDown"], E_["moved"] - E_["bringDown"] + 1.5, .3, 36)
place(sfx, sweep(120, 60, 2.0, .1), E_["moved"]); tinkles(sfx, E_["moved"] + .1, 30, .6, .6)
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
