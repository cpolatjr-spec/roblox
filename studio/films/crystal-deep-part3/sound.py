"""Timeline + soundtrack for "Crystal Deep, part 3: The Sky" (film-specific: copy and edit this for each new film).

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
SEQ = [("P", 0.5, 0), ("L", 1, .35), ("L", 2, .3), ("L", 3, .45), ("L", 4, .25), ("L", 5, .35), ("L", 6, .3),
       ("L", 7, .3), ("L", 8, .35), ("L", 9, .3), ("L", 10, .3), ("L", 11, .4), ("L", 12, .3), ("L", 13, .4),
       ("L", 14, .3), ("L", 15, .3), ("L", 16, .4), ("L", 17, .3), ("L", 18, .3), ("L", 19, .25), ("L", 20, .3),
       ("L", 21, .35), ("L", 22, .4), ("L", 23, .3), ("L", 24, .3), ("L", 25, .2), ("L", 26, .3), ("L", 27, .3),
       ("L", 28, .3), ("L", 29, .35), ("L", 30, .45), ("L", 31, .35), ("L", 32, .3), ("L", 33, .5), ("L", 34, .25),
       ("L", 35, .35), ("L", 36, .3), ("L", 37, 1.2), ("B", "card", 0), ("L", 38, 3.0)]

R_, Y_, C_, G_, P_, O_ = "#ff4a3d", "#ffd23f", "#7fe9ff", "#4dff7a", "#d59bff", "#ff9a3c"
COLORS = {1: {"shell": P_, "dragon": P_}, 2: {"small": C_, "purple": P_, "crystal": P_, "gold": Y_, "light": Y_, "wings": Y_},
          3: {"chirped": C_, "shard": P_}, 4: {"golems": R_, "baron": R_, "nib": Y_, "golem": R_}, 6: {"tower": R_},
          7: {"shard": P_, "bigger": G_}, 8: {"glimmer": Y_, "hollow": Y_, "horse": G_, "back": P_}, 9: {"drill": R_, "machine": R_, "glowing": O_, "lava": O_},
          10: {"charged": R_, "shard": P_, "breathed": P_, "fire": O_, "crystal": P_}, 11: {"purple": P_, "crystal": P_, "froze": C_, "solid": C_, "shattered": C_, "glass": C_},
          12: {"flew": G_, "tower": P_}, 13: {"egg": Y_, "thousands": Y_, "heartbeat": R_}, 14: {"baron": R_, "nib": Y_, "crystal": P_, "sword": R_},
          17: {"swung": R_, "shard": P_, "hit": R_, "roof": R_}, 18: {"light": P_, "fading": P_, "sword": R_}, 19: {"nib": Y_, "free": G_, "kicked": Y_, "chest": R_},
          20: {"ripped": O_, "crystal": P_, "coat": P_}, 21: {"dark": C_, "grey": C_, "white": C_}, 22: {"shard": P_, "roared": R_, "loudest": R_},
          23: {"egg": Y_, "thump": R_, "crack": Y_}, 24: {"thousands": Y_, "baby": P_, "dragons": P_, "fall": R_},
          25: {"baron": R_, "edge": R_, "dropped": R_}, 27: {"dust": C_, "nib": Y_, "shard": P_}, 28: {"dragon": P_, "upward": G_, "ceiling": R_},
          29: {"rock": R_, "exploded": R_, "light": Y_, "real": Y_, "warm": O_, "bright": Y_}, 30: {"hole": Y_, "open": C_},
          31: {"blue": C_, "everywhere": C_, "clouds": C_, "air": C_, "burning": O_, "ball": O_, "light": Y_},
          32: {"nib": Y_, "crying": C_, "laughing": Y_, "glimmer": Y_, "hollow": Y_}, 33: {"sky": C_, "bigger": C_},
          34: {"mountains": C_, "roared": R_}, 35: {"roar": R_, "shook": R_, "bigger": R_}, 36: {"shard": P_, "chirped": C_, "voice": P_},
          37: {"mother": R_, "coming": R_}, 38: {"end": P_}}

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


# story events, shared with story.js / engine.js through BEATS
EV = {"shell": W(1, "fell"), "dragon": W(1, "dragon"), "small": L0(2), "wings": W(2, "gold"), "chirp": W(3, "chirped"), "named": W(3, "i"),
      "move": L0(4), "grabN": W(4, "grabbed"), "onto": W(4, "pulled"), "keep": L0(5), "ranT": L0(6), "after": L0(7), "step": W(7, "with"),
      "hollow": L0(8), "horse": W(8, "horse"), "climb": W(8, "so"), "gate": L0(9), "glowD": W(9, "still"), "charge": L0(10),
      "mouth": W(10, "opened"), "breath": W(10, "breathed"), "notfire": W(10, "not"), "crys": W(10, "crystal"), "spread": L0(11),
      "froze": W(11, "froze"), "shatter": W(11, "shattered"), "fly": L0(12), "close": L0(13), "eggs": W(13, "every"), "thousands": W(13, "thousands"),
      "hb": W(13, "all"), "top": L0(14), "sword": W(14, "holding"), "know": L0(15), "drink": L0(16), "swing": W(17, "swung"), "hit": W(17, "took"),
      "fell": W(17, "fell"), "fade": L0(18), "raise": W(18, "the"), "free": L0(19), "kick": W(19, "kicked"), "ranC": W(19, "ran"),
      "rip": W(20, "ripped"), "dark": W(21, "gold"), "grey": W(21, "his", 0), "white": W(21, "his", 1), "up": W(22, "got"), "roar": W(22, "roared"),
      "answer": L0(23), "thumpA": W(23, "thump", 0), "thumpB": W(23, "thump", 1), "crackE": W(23, "crack"), "hatch": L0(24),
      "collapse": W(24, "the"), "edge": L0(25), "drop": W(25, "floor"), "dontknow": L0(26), "fall": L0(27), "jump": W(27, "and"),
      "up2": L0(28), "ceil": W(28, "they"), "hitC": W(28, "ceiling"), "boom": L0(29), "light": W(29, "and"), "real": W(29, "real"),
      "hole": L0(30), "open": W(30, "out"), "blue": L0(31), "clouds": W(31, "clouds"), "air": W(31, "fresh"), "sun": W(31, "a"),
      "cry": L0(32), "laugh": W(32, "i"), "village": W(32, "everyone"), "sky": L0(33), "bigger": W(33, "and"), "far": L0(34),
      "roarM": W(34, "something"), "shook": L0(35), "biggerM": W(35, "bigger"), "look": L0(36), "chirp2": W(36, "chirped"),
      "mother": L0(37), "end": L1(37) + 1.0}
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
TENSE, RUN = [38, 45, 50, 53], [40, 47, 52, 55, 59]
ACT1, ACT2 = [38, 45, 50, 53, 57, 62], [41, 48, 53, 57, 60, 65]
VILL, VILL2 = [37, 44, 49, 52, 55], [36, 43, 48, 51, 54]
SAD = [34, 46, 49, 53, 58]
MYST, MYST2 = [39, 51, 55, 58, 62], [40, 52, 56, 59, 64]
HERO, HERO2, HERO3 = [36, 48, 55, 60, 64, 67], [41, 53, 57, 60, 65, 69], [43, 55, 59, 62, 67, 71]
OMEN2 = [34, 46, 50, 53, 58]
cues = [(0, E_["move"], WONDER, .08, 1700), (E_["move"], E_["after"], TENSE, .09, 900), (E_["after"], E_["gate"], WONDER2, .08, 1500),
        (E_["gate"], E_["fly"], ACT1, .1, 1600), (E_["fly"], E_["top"], MYST, .08, 1500), (E_["top"], E_["swing"], VILL, .1, 800),
        (E_["swing"], E_["free"], SAD, .09, 1000), (E_["free"], E_["up"], ACT2, .1, 1600), (E_["up"], E_["hatch"], MYST2, .1, 2000),
        (E_["hatch"], E_["boom"], ACT1, .11, 1800), (E_["boom"], E_["blue"], HERO, .1, 2400), (E_["blue"], E_["cry"], HERO2, .1, 2600),
        (E_["cry"], E_["far"], HERO3, .1, 2600), (E_["far"], E_["end"], OMEN2, .11, 1000)]
for t0, t1, ns, amp, cut in cues:
    place(music, pad(ns, max(0.5, t1 - t0), amp, cut), t0)
def plink(f, g):
    n = int(1.6 * SR); tt = np.arange(n) / SR; e = np.exp(-tt * 3.2) * np.minimum(1, np.arange(n) / (0.004 * SR))
    return ((np.sin(2 * np.pi * f * tt) + 0.35 * np.sin(2 * np.pi * f * 2.01 * tt) * np.exp(-tt * 3)) * e * g).astype(np.float32)
for a0, a1, arp, step, g in ((0.3, E_["move"] - .2, [74, 78, 81, 86, 81, 78, 76, 81], 0.3, .045), (E_["close"], E_["top"], [63, 67, 70, 75, 70, 67], 0.36, .04),
                             (E_["blue"], E_["far"] - .3, [72, 76, 79, 84, 79, 76, 77, 81], 0.28, .045)):
    tt0, k = a0, 0
    while tt0 < a1:
        place(music, plink(note(arp[k % len(arp)]), g), tt0); k += 1; tt0 += step
for t0, t1, bpm, g in ((E_["move"], E_["after"], 120, .09), (E_["hollow"], E_["gate"], 96, .07), (E_["gate"], E_["fly"], 138, .11),
                       (E_["free"], E_["up"], 132, .11), (E_["hatch"], E_["boom"], 140, .12), (E_["blue"], E_["far"], 90, .07)):
    tt0 = t0
    while tt0 < t1 and g > 0:
        place(music, boom(g, 60, 40, 0.6), tt0); tt0 += 60 / bpm
for t0, t1 in ((E_["charge"], E_["breath"]), (E_["up"], E_["roar"]), (E_["answer"], E_["crackE"]), (E_["up2"], E_["hitC"]), (E_["far"], E_["roarM"])):
    n = int(max(.2, t1 - t0) * SR); tt = np.linspace(0, 1, n)
    place(music, (lp(rng.standard_normal(n), 3500) * tt ** 3 * .08 + np.sin(2 * np.pi * np.cumsum(180 + 620 * tt ** 2) / SR) * tt ** 2 * .04).astype(np.float32), t0)
for k in (E_["breath"], E_["roar"], E_["crackE"], E_["hitC"], E_["roarM"]):
    i = int((k - 0.1) * SR); music[i:i + int(0.1 * SR)] *= np.linspace(1, 0.05, int(0.1 * SR))
_tt = np.arange(N) / SR
music *= np.interp(_tt, [0, E_["swing"], E_["fade"], E_["free"], E_["roarM"] - .2, E_["roarM"], E_["shook"] + 1, DUR], [1, 1, .6, 1, 1, .45, .7, 1]).astype(np.float32)
i = int(E_["end"] * SR); music[i:] *= np.linspace(1, 0, N - i).clip(0, 1)
music = reverb(music, 3.2, 0.4)

# ---------------- sound effects ----------------
sfx = np.zeros(N, np.float32)
n = N; tt = np.arange(n) / SR
cave = lp(rng.standard_normal(n).astype(np.float32), 160) * 4 * (0.7 + 0.3 * np.sin(2 * np.pi * tt / 9))
cave *= np.interp(tt, [0, E_["hole"], E_["blue"], DUR], [1, 1, 0, 0]).astype(np.float32)
place(sfx, cave * 0.05, 0)
for t0 in np.arange(0.8, E_["hole"], 1.9):
    tk = t0 + rng.uniform(0, 1.4); f = rng.uniform(900, 1900); m = int(0.12 * SR); ts = np.arange(m) / SR
    place(sfx, np.sin(2 * np.pi * np.cumsum(f + 1400 * ts / 0.12) / SR) * np.exp(-ts * 45) * np.minimum(1, np.arange(m) / (0.004 * SR)) * 0.03, tk)
def stomp(t0, g):
    place(sfx, boom(g, 55, 28, 1.0), t0); place(sfx, noise_burst(0.12, 300, 10, g * .25), t0)
def wash(t0, ln, a, b, g):
    m = int(ln * SR); u = np.linspace(0, 1, m)
    place(sfx, bp(rng.standard_normal(m), a, b) * np.clip(u * 4, 0, 1) * np.clip((1 - u) * 4, 0, 1) * g, t0)
def heartbeat(t0, g):
    for d, a in ((0, 1), (0.22, .6)):
        place(sfx, boom(g * a, 70, 38, 0.45), t0 + d)
def chirp(t0, g=.08, f0=1800, f1=3400, ln=.16):
    for k in range(2):
        m = int(ln * SR); u = np.linspace(0, 1, m)
        f = f0 + (f1 - f0) * np.sin(np.pi * u) + 120 * np.sin(2 * np.pi * 40 * u * ln)
        place(sfx, np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * u) ** 1.5 * g, t0 + k * ln * 1.15)
def flap(t0, t1, every, g):
    tk = t0
    while tk < t1:
        m = int(.28 * SR); u = np.linspace(0, 1, m)
        place(sfx, lp(rng.standard_normal(m), 600) * np.sin(np.pi * u) ** 2 * g, tk); tk += every
def wind(t0, ln, g):
    m = int(ln * SR); u = np.linspace(0, 1, m)
    x = bp(rng.standard_normal(m), 200, 1800) * (0.6 + 0.4 * lp(rng.standard_normal(m), 2) * 10).clip(0.2, 1.4)
    place(sfx, x * np.clip(u * 3, 0, 1) * np.clip((1 - u) * 3, 0, 1) * g, t0)
# 1-3: the shell falls apart, the hatchling, chirps
cracks(sfx, max(0, E_["shell"] - .6), E_["shell"] + .5, 25, .5); tinkles(sfx, E_["shell"], 40, .5, .9); ting(sfx, E_["dragon"], .1)
heartbeat(0.6, .25)
chirp(E_["small"] + .6, .05); chirp(E_["wings"] + .4, .05, 2200, 3800); chirp(E_["chirp"], .09); chirp(E_["named"] + .5, .07, 2000, 3600)
place(sfx, sweep(600, 1400, 1.2, .03), E_["wings"])
# 4-6: golems stomp off, Nib grabbed
for k, t0 in enumerate(np.arange(E_["move"], E_["after"] - .2, .55)):
    stomp(t0, .3 if k < 6 else .2)
whoosh(sfx, E_["grabN"], .14); place(sfx, noise_burst(0.15, 400, 8, .2), E_["onto"])
# 7-8: walking, she grows (crystal creaks), village
steps(sfx, E_["after"], E_["hollow"], .38, .12)
for k in range(5): cracks(sfx, E_["step"] + k * .6, E_["step"] + k * .6 + .3, 6, .35); ting(sfx, E_["step"] + k * .6, .03)
wash(E_["hollow"], E_["gate"] - E_["hollow"], 300, 2500, .04); crowd(sfx, E_["hollow"], E_["gate"] - E_["hollow"], .08)
place(sfx, noise_burst(.2, 300, 8, .12), E_["climb"] + .5); chirp(E_["horse"] + .3, .06, 1200, 2400, .2)
# 9-11: the drill, the charge, crystal breath, freeze, shatter
rumble(sfx, E_["gate"], E_["froze"] - E_["gate"] + .5, .3, 40)
place(sfx, boom(.4, 80, 40, 1.2), E_["charge"]); steps(sfx, E_["charge"], E_["breath"], .22, .25)
place(sfx, sweep(300, 1600, .6, .04), E_["mouth"]); hiss(sfx, E_["breath"], 2.4, .14); tinkles(sfx, E_["breath"], 80, 1.2, .8)
cracks(sfx, E_["spread"], E_["froze"] + .4, 70, .7); ting(sfx, E_["froze"], .12)
shatter(sfx, E_["shatter"] + .15, 1.4)
# 12-13: flight up the tower, the eggs
flap(E_["fly"], E_["top"], .55, .22); wind(E_["fly"], E_["top"] - E_["fly"], .06)
for k in range(5): heartbeat(E_["eggs"] + k * .8, .18)
heartbeat(E_["hb"], .35)
# 14-16: the Baron, the sword, drinking light
place(sfx, sweep(1200, 400, .8, .04), E_["sword"]); ting(sfx, E_["sword"], .08)
wash(E_["top"], E_["swing"] - E_["top"], 300, 1500, .04)
place(sfx, sweep(200, 900, 2.2, .05), E_["drink"]); tinkles(sfx, E_["drink"], 40, 1.2, .5)
# 17-18: the swing, the hit, the fall, the light fading
whoosh(sfx, E_["swing"], .2); clang(sfx, E_["hit"], .25); shatter(sfx, E_["hit"], .4); chirp(E_["hit"] + .1, .07, 2600, 1400, .25)
place(sfx, boom(.7, 70, 28, 1.6), E_["fell"] + .2); place(sfx, noise_burst(.3, 200, 6, .25), E_["fell"] + .2)
place(sfx, sweep(900, 200, 2.5, .03), E_["fade"]); whoosh(sfx, E_["raise"] + .2, .1)
# 19-21: Nib's kick, the rush, the coat ripped off, the Baron fades
place(sfx, noise_burst(.1, 300, 10, .3), E_["kick"] + .15); place(sfx, boom(.3, 90, 50, .5), E_["kick"] + .15)
steps(sfx, E_["ranC"], E_["rip"], .18, .14)
place(sfx, noise_burst(.45, 1200, 4, .35), E_["rip"] + .1); tinkles(sfx, E_["rip"] + .1, 50, .5, .7)
place(sfx, sweep(800, 120, 1.6, .05), E_["dark"]); place(sfx, sweep(600, 150, 1.2, .03), E_["grey"])
# 22-24: the roar, the eggs answer, thousands hatch, the tower falls apart
roar(sfx, E_["roar"], 2.4, .5, 420, 160); place(sfx, boom(.5, 80, 30, 1.6), E_["roar"])
heartbeat(E_["thumpA"], .6); heartbeat(E_["thumpB"], .7)
shatter(sfx, E_["crackE"] + .1, 1.6); place(sfx, boom(.9, 70, 28, 2.0), E_["crackE"] + .1)
for k in range(70): chirp(E_["hatch"] + rng.exponential(1.6), .025 * rng.uniform(.4, 1), rng.uniform(1600, 2600), rng.uniform(2800, 4200), rng.uniform(.1, .18))
flap(E_["hatch"], E_["boom"], .09, .06)
rumble(sfx, E_["collapse"], E_["fall"] - E_["collapse"] + 1.5, .5, 35)
for k in range(10): wood_crash(sfx, E_["collapse"] + k * .45 + rng.uniform(0, .2), .25)
# 25-27: the floor drops, the Baron falls, the jump
place(sfx, boom(.6, 60, 25, 1.8), E_["drop"]); place(sfx, sweep(500, 120, 1.5, .03), E_["fall"])
place(sfx, boom(.5, 50, 25, 1.6), E_["fall"] + .9); wash(E_["fall"] + .9, 2.0, 200, 1500, .12)
place(sfx, noise_burst(.2, 300, 8, .15), E_["jump"] + .4)
# 28-30: all the dragons fly up, the ceiling explodes, light pours in
flap(E_["up2"], E_["boom"], .07, .1); wind(E_["up2"], E_["hole"] - E_["up2"], .1)
place(sfx, boom(1.0, 60, 22, 2.6), E_["hitC"] + .1); wood_crash(sfx, E_["hitC"] + .1, .4)
place(sfx, boom(.8, 75, 28, 2.4), E_["boom"]); clatter(sfx, E_["boom"], 50, .9, .25); wash(E_["boom"], 3.0, 200, 3000, .15)
place(sfx, sweep(200, 2400, 2.0, .06), E_["light"]); tinkles(sfx, E_["light"], 50, 1.5, .6)
# 30-33: outside: wind, birds of dragons, the village cheering
wind(E_["hole"], DUR - E_["hole"], .12)
for k in range(30): chirp(E_["open"] + rng.uniform(0, E_["far"] - E_["open"]), .02 * rng.uniform(.4, 1), rng.uniform(1600, 2600), rng.uniform(2800, 4000), .14)
cheer(sfx, E_["village"], E_["far"] - E_["village"] + .5, .25)
# 34-37: the mother's roar, the ground shakes, Shard answers
roar(sfx, E_["roarM"], 3.4, .8, 140, 45); place(sfx, boom(1.0, 45, 20, 3.0), E_["roarM"] + .2)
rumble(sfx, E_["shook"], 3.0, .7, 30)
chirp(E_["chirp2"], .09); roar(sfx, E_["mother"] + .2, 2.6, .5, 120, 50)
flap(E_["mother"] + .3, DUR - 1, .9, .3)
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
