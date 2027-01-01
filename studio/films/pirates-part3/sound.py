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
SEQ = [("P", 1.2, 0), ("L", 1, .7), ("L", 2, .8), ("L", 3, .7), ("L", 4, 1.0), ("L", 5, .7),
       ("L", 6, .7), ("L", 7, 1.2), ("L", 8, 1.0), ("L", 9, .6), ("L", 10, .9), ("L", 11, 1.1),
       ("L", 12, .9), ("L", 13, .7), ("L", 14, .7), ("L", 15, .6), ("L", 16, .5), ("L", 17, 1.0),
       ("L", 18, .7), ("L", 19, .6), ("L", 20, 1.8), ("L", 21, .9), ("L", 22, 1.1), ("L", 23, .7),
       ("L", 24, 1.1), ("L", 25, .9), ("L", 26, .7), ("L", 27, .7), ("L", 28, .9), ("L", 29, 1.8),
       ("L", 30, 1.1), ("L", 31, 1.1), ("L", 32, .9), ("L", 33, 1.0), ("L", 34, 1.5), ("L", 35, 1.9),
       ("B", "card", 0), ("L", 36, 3.6)]

R_, Y_, C_, G_, P_ = "#ff4a3d", "#ffd23f", "#7fe9ff", "#4dff7a", "#c77dff"
COLORS = {1: {"one": Y_, "skull": G_, "island": G_}, 2: {"captain": Y_}, 3: {"whirlpool": C_, "hole": C_, "town": C_},
          4: {"wheel": Y_, "edge": C_}, 5: {"skeleton": G_, "fog": C_, "black": R_, "green": G_, "fire": G_},
          6: {"fired": R_, "fire": R_, "loose": Y_}, 7: {"fired": Y_, "sticks": Y_}, 8: {"skull": G_, "green": G_, "eyes": G_},
          9: {"skeleton": G_, "spears": R_}, 10: {"climbed": Y_, "jaw": G_}, 11: {"throne": G_, "bones": G_, "waiting": R_},
          13: {"saltbone": G_, "green": G_, "crystal": G_}, 14: {"sword": R_, "nothing": R_}, 15: {"saw": Y_, "crystal": G_},
          16: {"harpoon": Y_, "chest": Y_}, 17: {"crystal": G_, "cracked": Y_}, 18: {"flickered": G_, "sword": Y_},
          19: {"cracking": Y_, "jaw": Y_, "knees": Y_}, 20: {"apart": Y_, "bones": Y_}, 21: {"cheered": Y_, "crown": Y_},
          22: {"mistake": R_}, 23: {"hand": G_, "wrist": R_}, 25: {"green": G_, "fire": G_, "bone": G_},
          26: {"pip": Y_, "cracked": R_}, 27: {"shook": R_}, 28: {"stone": R_}, 29: {"pip": Y_, "fog": C_},
          30: {"throne": G_, "crown": Y_}, 31: {"green": G_, "whispers": G_}, 32: {"spyglass": Y_, "village": C_, "world": C_},
          33: {"flags": R_, "cannons": R_, "me": R_}, 34: {"war": R_, "skeleton": G_, "emperor": G_}, 36: {"end": G_}}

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
            if "words" in m:                       # real word timings (ElevenLabs narrator)
                tt, d = t + m["words"][k][0], m["words"][k][1] - m["words"][k][0]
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


def R(i, x):
    """x s into line i as placed for the previous voice -> the same word in the new voice."""
    m = META[i]
    if "old" not in m or x < 0:
        return L0(i) + x
    old, new = m["old"], [w[0] for w in m["words"]] + [m["dur"]]
    if x >= old[-1]:
        return L0(i) + new[-1] + (x - old[-1])
    return L0(i) + float(np.interp(x, old, new))


RETIME = {i: [m["old"], [w[0] for w in m["words"]] + [m["dur"]]] for i, m in META.items() if "old" in m}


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
EV = {"compass": W(1, "skull"), "whirl": R(3, 0.3), "hole": W(3, "hole"), "crank": L0(4), "skim": W(4, "we"), "shoot": W(4, "shot"),
      "fog": L0(5), "ghosts": W(5, "black"), "gfire": W(5, "green"),
      "fire1": W(6, "they"), "sailHit": W(6, "fired") + 0.35, "cut": W(6, "cut"), "sailFall": W(6, "cut") + 0.6,
      "fireBack": W(7, "fired"), "break1": W(7, "ships") , "break2": W(7, "apart"), "break3": W(7, "sticks"),
      "rise": L0(8), "eyes": W(8, "green"), "spears": W(9, "throwing"), "climb": L0(10), "jaw": W(10, "jaw"),
      "throne": L0(11), "waiting": W(11, "he"), "crystal": W(13, "green"),
      "swing": W(14, "swung"), "knock": W(14, "knocked"), "land": W(14, "floor") + 0.3,
      "see": W(15, "saw"), "streams": W(15, "every"), "aim": L0(16), "throw": W(16, "threw"), "hit": W(16, "chest") + 0.35,
      "crack": W(17, "cracked"), "flicker": W(18, "flickered"), "drop": W(18, "dropped"),
      "cracking": W(19, "cracking"), "jawLoose": W(19, "jaw"), "knees": W(19, "knees"), "apart": W(20, "apart"),
      "cheer": L0(21), "walk": W(21, "walked"), "pick": W(21, "picked") + 0.2, "mistake": L0(22),
      "grab": W(23, "shot"), "grabbed": W(23, "grabbed"), "speak": L0(24),
      "armFire": L0(25), "fingers": W(25, "fingers"), "lastFinger": W(25, "one", 1) + 0.4,
      "yell": L0(26), "pipRun": W(26, "ran"), "split": W(26, "cracked"),
      "shake": L0(27), "flee": L0(28), "stuck": W(28, "tried"), "feet": W(28, "feet"),
      "sail": L0(29), "fogTake": W(29, "fog"),
      "night": L0(30) - 0.6, "crownFits": W(30, "crown"), "whisper": L0(31), "spy": L0(32), "village": W(32, "every"),
      "flags": W(33, "flags"), "cannons": W(33, "cannons"), "toward": W(33, "sailing"), "war": L0(34), "emperor": W(34, "skeleton"),
      "come": L0(35), "eyesOn": R(35, 0.9), "out": L1(36) + 1.6}
beats.update({k: round(v, 3) for k, v in EV.items()})
with open(f"{FD}/timeline.js", "w") as f:
    f.write("// Generated by sound.py: narration line times, story beats and word captions.\n")
    f.write(f"export const DURATION = {DUR};\nexport const LINES = {json.dumps(lines)};\nexport const BEATS = {json.dumps(beats)};\nexport const RETIME = {json.dumps(RETIME)};\n")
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
SEA, SEA2 = [26, 33, 38, 41, 45], [24, 31, 36, 39, 43]
DARK, DARK2 = [26, 33, 38, 41, 44], [29, 36, 41, 44, 48]
ACT1, ACT2 = [31, 38, 43, 46, 50], [33, 40, 45, 48, 52]
SAD, SAD2 = [26, 33, 38, 41, 45, 50], [22, 34, 38, 41, 46]
HERO = [26, 38, 45, 50, 54, 57]
EER, EER2 = [25, 32, 37, 40, 43, 49], [24, 31, 36, 39, 42, 47]
cues = [(0, E_["whirl"], SEA, .07, 1100), (E_["whirl"] - .1, E_["shoot"], DARK, .09, 1000), (E_["shoot"], E_["fog"], HERO, .09, 2000),
        (E_["fog"] - .1, E_["fire1"], DARK2, .08, 700), (E_["fire1"], E_["fireBack"], ACT1, .1, 1600), (E_["fireBack"], E_["rise"], ACT2 + [57], .11, 2200),
        (E_["rise"] - .2, E_["climb"], EER, .09, 900), (E_["climb"], E_["throne"], ACT1, .09, 1300), (E_["throne"], E_["swing"], EER2, .09, 700),
        (E_["swing"], E_["see"], ACT2, .11, 1800), (E_["see"], E_["throw"], EER, .08, 900), (E_["throw"], E_["apart"], ACT1 + [55], .11, 2000),
        (E_["apart"] + 1.0, E_["mistake"], HERO, .1, 2600), (E_["mistake"], E_["grab"], EER2, .08, 600), (E_["grab"], E_["shake"], DARK, .11, 1200),
        (E_["shake"], E_["sail"], ACT2, .11, 1600), (E_["sail"], E_["night"], SAD, .09, 1200), (E_["night"], E_["war"], EER, .08, 800),
        (E_["war"], E_["come"], EER2 + [52], .1, 1300), (E_["come"], DUR, EER, .1, 700)]
for t0, t1, ns, amp, cut in cues:
    place(music, pad(ns, max(0.5, t1 - t0), amp, cut), t0)
# the shanty, slow and low, over the opening; and once more, sad and slow, as Pip sails away
mel = [62, 66, 69, 66, 64, 62, 61, 62]
for a0, a1, oc, step, g in ((0.9, E_["whirl"] - 0.4, -12, 0.85, .07), (E_["sail"] + 0.4, E_["night"] - 0.3, 0, 0.95, .06), (E_["night"] + 0.5, E_["war"], -24, 1.4, .05)):
    tt0, k = a0, 0
    while tt0 < a1:
        place(music, pluck(note(mel[k % len(mel)] + oc), 1.4, g), tt0); k += 1; tt0 += step
for t0, t1, bpm, g in ((E_["whirl"], E_["shoot"], 90, .12), (E_["fire1"], E_["rise"], 128, .11), (E_["climb"], E_["throne"], 100, .09),
                      (E_["swing"], E_["see"], 120, .11), (E_["throw"], E_["apart"], 72, .12), (E_["grab"], E_["sail"], 130, .11), (E_["war"], E_["come"], 60, .12)):
    tt0 = t0
    while tt0 < t1:
        place(music, boom(g, 60, 40, 0.6), tt0); tt0 += 60 / bpm
for t0, t1 in ((E_["fog"], E_["ghosts"]), (E_["aim"], E_["throw"]), (E_["mistake"], E_["grab"]), (E_["war"], E_["come"])):
    n = int((t1 - t0) * SR); tt = np.linspace(0, 1, n)
    place(music, (lp(rng.standard_normal(n), 3500) * tt ** 3 * .1 + np.sin(2 * np.pi * np.cumsum(180 + 620 * tt ** 2) / SR) * tt ** 2 * .05).astype(np.float32), t0)
for k in (E_["fire1"], E_["rise"], E_["hit"], E_["grab"], E_["come"]):
    i = int((k - 0.1) * SR); music[i:i + int(0.1 * SR)] *= np.linspace(1, 0.05, int(0.1 * SR))
i = int(E_["hit"] * SR); j = int((E_["crack"] + 0.8) * SR); music[i:j] *= 0.3
i = int(E_["come"] * SR); j = int(E_["card"] * SR); music[i:j] *= np.linspace(0.5, 1.0, j - i)
i = int(E_["out"] * SR); music[i:] *= np.linspace(1, 0, N - i).clip(0, 1)
music = reverb(music, 2.8, 0.35)

# ---------------- sound effects ----------------
sfx = np.zeros(N, np.float32)
n = N; tt = np.arange(n) / SR                                                               # the sea, until we are inside the skull
seaamp = np.interp(tt, [0, E_["climb"], E_["throne"], E_["sail"] - 1, E_["sail"], E_["fogTake"] + 3, E_["night"]], [1, 1, 0.15, 0.15, 0.9, 0.9, 0.3])
sea = lp(rng.standard_normal(n).astype(np.float32), 450) * (0.5 + 0.35 * np.sin(2 * np.pi * tt / 6.5) + 0.15 * np.sin(2 * np.pi * tt / 2.3))
place(sfx, sea * seaamp * 0.2, 0)
wind = bp(rng.standard_normal(n).astype(np.float32), 300, 1500) * (0.5 + 0.5 * lp(rng.standard_normal(n), 0.4) * 40).clip(0, 1.5)
place(sfx, wind * np.interp(tt, [0, E_["fog"], E_["climb"], E_["throne"], E_["night"], DUR], [0.3, 0.5, 0.6, 0.15, 0.4, 0.4]) * 0.06, 0)
for t0 in np.arange(1.0, E_["climb"], 4.3):
    creak(sfx, t0 + rng.uniform(0, 1.5), 0.05)
gull(sfx, 2.5, .04)
for k in range(5):
    place(sfx, noise_burst(0.02, 3000, 14, .05), E_["compass"] + k * 0.22)                   # compass needle ticks
ting(sfx, E_["compass"] + 1.1, .05)
swirl(sfx, E_["whirl"] - 0.5, E_["shoot"] - E_["whirl"] + 2.5, .55)
for k in range(8):
    creak(sfx, E_["crank"] + k * 0.3, 0.16)
for k in range(5):
    place(sfx, noise_burst(0.04, 1500, 12, .12), E_["crank"] + 0.1 + k * 0.35)                 # the wheel spokes clacking
splash(sfx, E_["skim"] + 0.4, .35, 2.5); splash(sfx, E_["shoot"], .35, 2.0); whoosh(sfx, E_["shoot"] + 0.2, .2)
place(sfx, sweep(70, 55, E_["ghosts"] - E_["fog"] + 1.5, .1), E_["fog"])                       # a low horn in the fog
for k in range(6):
    creak(sfx, E_["ghosts"] + k * 0.5, 0.1)
place(sfx, sweep(300, 180, 1.2, .05), E_["gfire"]); hiss(sfx, E_["gfire"], 1.5, .05)
for k in range(5):
    fireball(sfx, E_["fire1"] + k * 0.22, .3)
place(sfx, noise_burst(0.6, 300, 3, .5), E_["sailHit"]); fire(sfx, E_["sailHit"], E_["sailFall"] + 2.0 - E_["sailHit"], .4)
for k in range(3):
    place(sfx, noise_burst(0.08, 600, 10, .4), E_["cut"] - 0.4 + k * 0.25); ting(sfx, E_["cut"] - 0.4 + k * 0.25, .03)   # axes on rope
whoosh(sfx, E_["sailFall"], .25); splash(sfx, E_["sailFall"] + 1.2, .45, 2.0); hiss(sfx, E_["sailFall"] + 1.25, 1.5, .1)
for k in range(8):
    place(sfx, boom(.7, 110, 40, 1.4), E_["fireBack"] + k * 0.16); place(sfx, noise_burst(0.3, 300, 6, .3), E_["fireBack"] + k * 0.16)
for k in ("break1", "break2", "break3"):
    wood_crash(sfx, E_[k], .5); clatter(sfx, E_[k] + 0.1, 40, 0.35, .2); splash(sfx, E_[k] + 0.7, .2, 1.5)
rumble(sfx, E_["rise"] - 0.3, 4.0, .35); place(sfx, sweep(60, 90, 3.0, .1), E_["rise"])
place(sfx, sweep(110, 60, 2.0, .12), E_["eyes"]); hiss(sfx, E_["eyes"], 1.2, .05)
for k in range(9):
    whoosh(sfx, E_["spears"] + k * 0.3, .1); splash(sfx, E_["spears"] + 0.5 + k * 0.3, .12, 0.6)
place(sfx, noise_burst(0.06, 900, 10, .3), E_["spears"] + 1.6)                                # a spear sticks in a boat
steps(sfx, E_["climb"] + 0.3, E_["throne"] - 0.5, 0.3, .2); clatter(sfx, E_["climb"] + 0.5, 12, 1.2, .08)
place(sfx, sweep(55, 50, E_["swing"] - E_["throne"], .06), E_["throne"])                       # the hum of the throne room
fire(sfx, E_["throne"], E_["night"] - E_["throne"], .12)                                        # green braziers
for i in range(12, 13):
    clatter(sfx, L0(i), 6, 0.5, .05)
whoosh(sfx, E_["swing"] + 0.2, .3); clang(sfx, E_["knock"], .12); place(sfx, boom(.6, 150, 60, .5), E_["knock"])
steps(sfx, E_["knock"] + 0.3, E_["land"] + 0.6, 0.1, .3); place(sfx, boom(.5, 120, 50, .6), E_["land"])
place(sfx, sweep(200, 800, 2.0, .05), E_["streams"]); whisper(sfx, E_["streams"], 2.5, .05)
whoosh(sfx, E_["throw"] + 0.1, .3); place(sfx, sweep(900, 400, 0.4, .05), E_["throw"] + 0.2)
place(sfx, noise_burst(0.2, 1500, 8, .5), E_["hit"]); shatter(sfx, E_["crack"], .45); place(sfx, boom(.8, 70, 30, 2.0), E_["hit"])
for k in range(6):
    zap(sfx, E_["flicker"] + k * 0.25, .04)
clang(sfx, E_["drop"] + 0.55, .18); clang(sfx, E_["drop"] + 0.75, .08)
cracks(sfx, E_["cracking"], E_["jawLoose"], 40, .6); clatter(sfx, E_["jawLoose"] + 0.3, 3, 0.05, .4); place(sfx, boom(.4, 120, 60, .6), E_["knees"] + 0.3)
clatter(sfx, E_["apart"] + 0.1, 90, 0.4, .35); place(sfx, boom(.5, 90, 40, 1.0), E_["apart"] + 0.3)
cheer(sfx, E_["cheer"], 3.0, .35); steps(sfx, E_["walk"], E_["pick"] - 0.2, 0.42, .25); ting(sfx, E_["pick"] + 0.2, .06)
place(sfx, sweep(50, 45, E_["grab"] - E_["mistake"], .08), E_["mistake"]); clatter(sfx, E_["mistake"] + 1.0, 4, 0.3, .1)
clatter(sfx, E_["grab"], 15, 0.1, .3); whoosh(sfx, E_["grab"], .25); place(sfx, boom(.6, 140, 50, .5), E_["grabbed"]); place(sfx, sweep(1200, 200, 0.8, .06), E_["grabbed"])
fire(sfx, E_["armFire"], E_["lastFinger"] + 1.0 - E_["armFire"], .25); hiss(sfx, E_["armFire"], 2.0, .06)
for k in range(5):
    cracks(sfx, E_["fingers"] + 0.3 + k * (E_["lastFinger"] - E_["fingers"] - 0.3) / 5, E_["fingers"] + 0.5 + k * (E_["lastFinger"] - E_["fingers"] - 0.3) / 5, 6, .5)
steps(sfx, E_["pipRun"], E_["split"] + 0.4, 0.17, .3)
rumble(sfx, E_["split"] - 0.2, 3.0, .45); place(sfx, boom(1.0, 70, 25, 2.0), E_["split"]); cracks(sfx, E_["split"], E_["split"] + 1.0, 50, .8)
rumble(sfx, E_["shake"], E_["sail"] - E_["shake"] + 1.0, .5)
for k in range(10):
    place(sfx, boom(.3, 100, 40, .7), E_["shake"] + 0.3 + k * 0.6 + rng.uniform(0, .3))       # falling rocks
steps(sfx, E_["flee"], E_["stuck"] + 0.5, 0.13, .3); cracks(sfx, E_["feet"], E_["feet"] + 1.0, 18, .4)
for k in range(4):
    creak(sfx, E_["sail"] + 0.5 + k * 0.9, .08)
place(sfx, sweep(70, 60, 3.0, .06), E_["fogTake"])
whisper(sfx, E_["whisper"] - 0.2, 3.2, .09); whisper(sfx, E_["whisper"] + 0.6, 2.4, .06)
place(sfx, noise_burst(0.15, 1200, 8, .1), E_["spy"] + 0.6); ting(sfx, E_["spy"] + 0.8, .03)        # spyglass extends
place(sfx, noise_burst(0.3, 800, 6, .12), E_["flags"]); 
for k in range(6):
    place(sfx, noise_burst(0.1, 300, 8, .12), E_["cannons"] + k * 0.12)                        # cannons rolled out
for k in range(6):
    place(sfx, boom(.12, 60, 40, .9), E_["toward"] + k * 0.5)                                  # distant drums of war
whisper(sfx, E_["come"] - 0.3, 2.5, .07); place(sfx, sweep(110, 55, 2.5, .14), E_["eyesOn"]); place(sfx, boom(.5, 60, 30, 2), E_["eyesOn"])
place(sfx, boom(.8, 60, 25, 3), E_["card"] + 0.1)
for i in (5, 8, 11, 13, 20, 26, 30, 32):
    whoosh(sfx, L0(i), 0.05)
sfx = reverb(sfx, 1.4, 0.2)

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
