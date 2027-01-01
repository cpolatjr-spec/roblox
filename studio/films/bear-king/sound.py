"""Timeline + soundtrack for "In This Town, The Bear King FROZE My Village".

Places the narration lines with pauses and story beats, writes timeline.js (line times, beats, word captions) and
renders the score + sound effects + voice mix to audio.wav.
Run: python3 films/bear-king/sound.py [master_gain_dB]   (aim for about -14.5 LUFS; it prints the loudness)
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
SPEED, TEMPO = 1.10, 1.18      # the film plays at its final speed straight from the renderer; the voice clips are already at that speed
rng = np.random.default_rng(9)
META = {m["i"]: {**m, "dur": m["dur"] * SPEED} for m in json.load(open(f"{FD}/lines.json"))}

# L = narration line, then the pause after it: small holes only where a big hit lands.
_PAUSE = {6: .75, 8: .45, 12: .2, 13: .25, 15: 1.0, 18: .6, 19: .6, 20: .3, 22: .45, 23: .45, 30: .45, 33: 1.3, 35: .35, 37: .7, 38: .7, 39: 1.1}
SEQ = [("P", 0.05, 0)] + [("L", i, _PAUSE.get(i, 0.0)) for i in range(1, 45)] + [("P", 1.0, 0)]

R_, Y_, C_, G_, P_, O_, K_, S_ = "#ff4a3d", "#ffd23f", "#7fe9ff", "#4dff7a", "#ff8ad8", "#ff9a3c", "#b9a6ff", "#c8d2de"
GO, BL, PU = "#ffc02e", "#4fb0ff", "#c47aff"
IC = "#7fd4ff"
COLORS = {1: {"winter": IC, "king": IC, "village": Y_}, 2: {"roared": IC, "black": IC, "ice": IC, "inside": R_}, 3: {"no": R_, "forest": GO}, 4: {"bell": GO, "lost": R_, "home": GO}, 5: {"sword": GO, "burns": O_, "anger": O_}, 6: {"one": GO, "hand": GO},
  7: {"price": R_, "black": IC, "ice": IC, "heart": R_, "king": IC}, 8: {"walking": GO}, 9: {"wolf": R_, "red": R_, "scarf": R_, "never": Y_}, 10: {"raven": PU, "cloak": PU}, 11: {"hundred": IC, "ice": IC, "wolves": IC, "red": R_, "storm": R_}, 12: {"looked": GO, "back": IC},
  13: {"blizzard": IC, "raven": PU, "half": PU}, 14: {"giant": IC, "black": IC, "ice": IC}, 15: {"slow": GO, "down": GO}, 16: {"ice": IC, "elbow": R_}, 17: {"king": IC, "throne": IC, "kneel": R_}, 18: {"stand": GO, "up": GO}, 19: {"hundred": IC, "did": GO}, 20: {"everything": GO, "grew": R_},
  21: {"anger": O_, "feeds": R_}, 22: {"again": GO, "ice": IC, "throat": R_}, 23: {"kneel": IC, "didnt": GO}, 24: {"frozen": IC, "sword": GO, "mine": GO}, 25: {"village": Y_}, 26: {"wolf": R_, "raven": PU}, 27: {"escaped": Y_, "winter": IC, "human": R_}, 28: {"red": R_, "scarf": R_, "brother": R_, "never": Y_},
  29: {"blanket": PU}, 30: {"mother": PU}, 31: {"gone": GO, "dust": IC}, 32: {"nothing": IC}, 33: {"lit": GO, "sky": GO}, 34: {"protect": GO}, 35: {"winter": IC, "back": GO}, 36: {"brother": R_, "mother": PU, "air": GO}, 37: {"king": IC, "bell": GO}, 38: {"everyone": GO, "home": GO},
  39: {"opened": GO, "eyes": GO, "broke": IC}, 40: {"old": Y_, "man": Y_, "over": IC}, 41: {"cloak": GO, "mother": PU}, 42: {"brother": R_, "front": GO}, 43: {"bell": GO, "lost": IC}, 44: {"winter": IC, "asks": GO, "me": GO, "first": GO}}
RAWW = json.load(open(f"{FD}/adam-words.json"))
WMAP = json.load(open(f"{FD}/voice/wordmap.json"))
def rawmap(i, x):
    """raw-take time x (seconds) of a word in narrator line i -> seconds from the start of the processed line"""
    segs = WMAP[str(i)]
    for r0, r1, o in segs:
        if x < r1: return round(o * SPEED + max(0.0, x - r0) / TEMPO * SPEED, 3)
    return round(segs[-1][2] * SPEED + (segs[-1][1] - segs[-1][0]) / TEMPO * SPEED, 3)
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
            if m["speaker"] != "N":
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




caps[0]["from"] = 0          # the first word is on screen from frame 0
with open(f"{FD}/timeline.js", "w") as f:
    f.write("// Generated by sound.py: narration line times, the start of every word, and word captions.\n")
    f.write(f"export const SPEED = {SPEED}, DURATION = {DUR};\nexport const LINES = {json.dumps(lines)};\nexport const WT = {json.dumps(WORDS)};\n")
    f.write(f"export const CAPTIONS = {json.dumps(caps)};\n")
#STAGE2
T = lambda i, k=0: WORDS[i][k] - .03          # the same clock as story.js
# ---------------- score: northern and dark. Low drones, war drums, horns, a wordless choir, one harp-like lyre ----------------
music = np.zeros(N, np.float32); sfx = np.zeros(N, np.float32)
DRONE, COLD, SAD, WARM, TENSE, HERO, GOLDEN, HOME = [26, 38, 45, 50], [38, 45, 50, 53, 57], [34, 46, 53, 58, 62], [41, 48, 53, 57, 60], [37, 44, 49, 50, 56], [38, 45, 50, 57, 62], [34, 41, 50, 53, 58, 65], [41, 53, 57, 60, 65, 69]
cues = [(0, T(3), TENSE, .13, 1100), (T(3), T(4), DRONE, .12, 800), (T(4), T(5), SAD, .11, 1500), (T(5), T(6, 3), COLD, .11, 1300), (T(6, 3), T(7, 6), HERO, .15, 2800), (T(7, 6), T(8), TENSE, .12, 1100), (T(8), T(9), HERO, .12, 1800),
        (T(9), T(11), WARM, .10, 1700), (T(11), T(12), TENSE, .14, 2200), (T(12), T(13), DRONE, .13, 900), (T(13), T(13, 14), TENSE, .14, 1900), (T(13, 14), T(14), HERO, .13, 2600), (T(14), T(15), DRONE, .15, 1000), (T(15), T(16), HERO, .15, 2800), (T(16), T(18), DRONE, .12, 800),
        (T(18, 3), T(20), HERO, .13, 1800), (T(20), T(21), TENSE, .15, 2600), (T(21), T(22), DRONE, .13, 800), (T(22), T(23), TENSE, .15, 2600), (T(23), T(24), DRONE, .15, 1000), (T(24), T(26), SAD, .11, 1200), (T(26), T(27), TENSE, .14, 2000), (T(27), T(28), SAD, .12, 1400),
        (T(28), T(31), HOME, .10, 1600), (T(31), T(32), SAD, .10, 1500), (T(32), T(33), DRONE, .12, 700), (T(33, 3), T(36), GOLDEN, .17, 3400), (T(36), T(37, 10), HERO, .17, 3200), (T(38), T(39, 11) + .8, GOLDEN, .15, 3000), (T(40), T(41), SAD, .09, 1300), (T(41), T(43), HOME, .11, 1900), (T(43), T(44), HOME, .12, 2200), (T(44), T(44, 9), COLD, .12, 1300), (T(44, 9), DUR, HERO, .14, 2400)]
for t0, t1, ns, amp, cut in cues:
    place(music, pad(ns, max(.5, t1 - t0), amp, cut, .35, 1.0), t0)
def horn(m, ln, g):                            # a long northern horn: slow attack, a bit of breath
    n = int(ln * SR); u = np.linspace(0, 1, n); tt = np.arange(n) / SR; f = note(m) * (1 - .02 * np.exp(-tt * 6)); ph = 2 * np.pi * np.cumsum(f) / SR
    x = sum(np.sin(ph * k) / k ** 1.25 * np.exp(-k * .12 * (1.6 - u)) for k in range(1, 9)) + bp(rng.standard_normal(n), 200, 900) * .12
    return (np.tanh(x * .8) * np.minimum(1, u * 6) ** 1.4 * np.minimum(1, (1 - u) * 4) * g).astype(np.float32)
def choir(ms, ln, g):                          # wordless voices: detuned tones through two vowel bands
    n = int(ln * SR); u = np.linspace(0, 1, n); tt = np.arange(n) / SR; x = np.zeros(n)
    for m in ms:
        for d in (-.14, -.05, .06, .15): x += 2 * ((np.cumsum(note(m + d + .08 * np.sin(2 * np.pi * (4.6 + d) * tt)) / SR) + rng.random()) % 1) - 1
    y = bp(x, 380, 820) + .6 * bp(x, 950, 1400) + .12 * bp(x, 2400, 3200)
    return (y / (len(ms) * 2.2) * np.sin(np.pi * np.clip(u * 1.02, 0, 1)) ** .7 * g).astype(np.float32)
def lyre(f, g):
    n = int(2.2 * SR); tt = np.arange(n) / SR; ph = 2 * np.pi * f * tt
    return ((np.sin(ph) + .55 * np.sin(2 * ph) * np.exp(-tt * 3) + .3 * np.sin(3 * ph) * np.exp(-tt * 6)) * np.exp(-tt * 2.4) * np.minimum(1, np.arange(n) / (.004 * SR)) * g).astype(np.float32)
def drum(t0, g=.3, hi=False): place(music, boom(g, 130 if hi else 88, 58 if hi else 38, .8), t0); place(music, noise_burst(.05, 300, 12, g * .25), t0)
for t0, m, ln, g in ((.05, 38, 2.2, .16), (T(2), 33, 1.6, .14), (T(6, 3), 50, 2.2, .17), (T(8), 45, 1.5, .11), (T(15, 2), 50, 1.9, .15), (T(18, 3) + .3, 45, 2.0, .15), (T(20), 38, 1.6, .13), (T(33, 3), 50, 2.4, .2), (T(33, 3) + .9, 57, 2.6, .18), (T(34), 50, 2.0, .13), (T(36, 11), 53, 1.6, .17), (T(37, 10), 62, 2.2, .18), (T(39, 9), 57, 1.8, .15), (T(44, 9), 50, 2.6, .14)):
    place(music, horn(m, ln, g), t0); place(music, horn(m + 12, ln, g * .35), t0)
for t0, ms, ln, g in ((T(1, 7), (50, 57), 2.6, .10), (T(3), (50, 53), 3, .07), (T(4, 8), (53, 58, 62), 3.8, .09), (T(6, 3), (50, 57, 62), 2.4, .14), (T(13, 14), (57, 62, 65), 1.6, .13), (T(24), (46, 53, 58), 6.0, .09), (T(27, 12), (50, 53, 57), 2.8, .10), (T(28), (53, 57, 60), 4.0, .08), (T(29), (53, 60, 65), 5.0, .09), (T(33, 3), (50, 57, 62, 65), 4.6, .19), (T(36), (53, 58, 62), 4.8, .14), (T(38), (58, 62, 65, 70), 3.4, .17), (T(39, 6), (53, 60, 65, 69), 3.2, .17), (T(41), (57, 60, 65), 6.5, .09), (T(43), (53, 60, 65), 5.2, .09), (T(44, 9), (50, 57, 62), 2.9, .12)):
    place(music, choir(ms, ln, g), t0)
for a0, a1, arp, step, g in ((T(4), T(5), [62, 65, 70, 69, 65, 62], .38, .05), (T(9), T(11), [60, 65, 69, 72, 69, 65], .34, .05), (T(25), T(26), [58, 62, 65, 62], .5, .045), (T(28), T(31), [65, 69, 72, 77, 76, 72, 69, 65], .33, .06), (T(40), T(41), [62, 65, 69, 65], .5, .045), (T(41), T(44), [65, 69, 72, 77, 81, 77, 72, 69], .28, .055)):
    x, k = a0, 0
    while x < a1: place(music, lyre(note(arp[k % len(arp)]), g), x); k += 1; x += step
for t0, t1, bpm, g, pat in ((0.24, T(2), 92, .3, "x..o"), (T(2), T(3), 120, .28, "x.ox"), (T(6, 3), T(7, 6), 132, .3, "x.oox.o."), (T(8), T(9), 84, .3, "x."), (T(11, 4), T(12), 152, .32, "x.oox.oo"), (T(12), T(13), 76, .32, "x."), (T(13), T(14), 140, .28, "x.oo"), (T(14), T(15), 88, .34, "x.o."), (T(15), T(16), 120, .32, "xoxo"),
                            (T(19), T(20), 80, .34, "x."), (T(20), T(21), 156, .34, "x.oox.oo"), (T(22), T(23), 160, .36, "xoxxoxxo"), (T(26), T(27), 148, .3, "x.oo"), (T(27, 6), T(28), 150, .24, "x.ox"), (T(33, 3), T(34), 108, .36, "x.oo"), (T(34), T(36), 92, .34, "x.xo"), (T(36), T(37, 6), 164, .36, "x.oox.oo"), (T(39, 6), T(39, 11) + .8, 150, .32, "xoxo"), (T(44, 5), T(44, 9), 96, .28, "x.o."), (T(44, 9), DUR - 1.0, 72, .34, "x.")):
    x, k = t0, 0
    while x < t1:
        c = pat[k % len(pat)]
        if c != ".": drum(x, g if c == "x" else g * .6, c == "o")
        k += 1; x += 30 / bpm
for t0, t1 in ((T(5, 18), T(6, 3)), (T(13, 10), T(13, 14)), (T(15) - .1, T(15) + .34), (T(18), T(18, 3) + .2), (T(23), T(23, 2) + .1), (T(26), T(26, 7)), (T(32, 5), T(33, 3)), (T(37, 6), T(37, 10)), (T(39), T(39, 9)), (T(44, 5), T(44, 9))):
    n = int(max(.2, t1 - t0) * SR); tt = np.linspace(0, 1, n); place(music, (lp(rng.standard_normal(n), 3500) * tt ** 3 * .09 + np.sin(2 * np.pi * np.cumsum(140 + 520 * tt ** 2) / SR) * tt ** 2 * .05).astype(np.float32), t0)
for k in (T(6, 3), T(13, 14), T(18, 3) + .2, T(33, 3), T(37, 10), T(39, 11) + .8):          # the music drops out for a moment before the biggest hits
    i = int((k - .16) * SR); music[i:i + int(.16 * SR)] *= np.linspace(1, .03, int(.16 * SR))
i = int((DUR - 1.0) * SR); music[i:] *= np.linspace(1, 0, N - i).clip(0, 1)
music = reverb(music, 3.4, .36)

# ---------------- sound effects, on the contact times of story.js ----------------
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
def wind(t0, ln, g=.06):
    n = int(ln * SR); u = np.linspace(0, 1, n); x = bp(rng.standard_normal(n), 200, 1200) * (0.6 + 0.4 * np.sin(2 * np.pi * u * ln * .3))
    place(sfx, x * np.clip(u * 5, 0, 1) * np.clip((1 - u) * 5, 0, 1) * g, t0)
def heart(t0, g=.3):
    thump(t0, g); thump(t0 + .18, g * .7)

place(sfx, lp(rng.standard_normal(N).astype(np.float32), 300) * .03, 0)
def blast(t0, g=.8, ice=True):                 # a full hit: whoosh two drawings earlier, then weight, debris, ice
    whoosh(sfx, t0 - .02, .22 * g + .05); place(sfx, boom(g, 105, 30, 1.7), t0); place(sfx, noise_burst(.45, 500, 7, .6 * g), t0); place(sfx, noise_burst(.09, 1600, 10, .55 * g), t0); rumble(sfx, t0, .9, .22 * g)
    if ice: tinkles(sfx, t0 + .02, int(60 * g), .3, .8 * g)
def slash(t0, g=.4):
    n = int(.32 * SR); u = np.linspace(0, 1, n); place(sfx, bp(rng.standard_normal(n), 1500, 8000) * np.sin(np.pi * u) ** 3 * g, t0 - .16); place(sfx, sweep(3200, 900, .22, g * .12), t0 - .08); clang(sfx, t0, g * .25)
def growl(t0, ln, g): roar(sfx, t0, ln, g, 95, 58)
def icecreep(t0, ln, g=.3): cracks(sfx, t0, t0 + ln, int(26 * ln) + 6, g); tinkles(sfx, t0, int(14 * ln) + 4, ln / 2, .35)
def gold(t0, ln, g=.3): fire(sfx, t0, ln, g); shimmer(t0, ln, g * .8, int(26 * ln)); place(sfx, sweep(160, 420, ln, g * .12), t0)
def bigbell(t0, g=.3, f=196, ln=6.0):
    n = int(min(ln, DUR - t0) * SR); tt = np.arange(n) / SR; place(sfx, sum(a * np.sin(2 * np.pi * f * r * tt + .3) * np.exp(-tt * d) for r, a, d in ((.5, .55, .5), (1, 1, .7), (1.19, .5, 1.1), (1.5, .38, 1.5), (2, .5, 1.8), (2.66, .28, 2.8), (3.3, .2, 4), (4.2, .12, 6))) * g * np.minimum(1, tt / .003), t0)
def wolfgrowl(t0, ln, g): roar(sfx, t0, ln, g, 210, 120)
def caw(t0, g=.14):
    for k in range(2):
        n = int(.26 * SR); u = np.linspace(0, 1, n); f = 720 - 260 * u + 40 * np.sin(u * 160); place(sfx, np.tanh(np.sin(2 * np.pi * np.cumsum(f) / SR) * 3 + bp(rng.standard_normal(n), 900, 3000) * 1.2) * np.sin(np.pi * u) ** .6 * g, t0 + k * .34)
# hook + roar
wind(0, 4.8, .09); blast(.24, 1.0); roar(sfx, .42, 1.3, .55, 170, 62); growl(T(1, 3), 1.2, .28)
for k in range(2): thump(T(1, 7) + .12 + k * .5, .8)
blast(T(1, 10) + .28, .8); roar(sfx, T(2) + .1, 2.0, .75, 190, 55); rumble(sfx, T(2), 1.8, .4); blast(T(2, 3) + .18, .7); frost(T(2, 3) + .2, .22); blast(T(2, 5) + .13, .8); frost(T(2, 5) + .2, .25); blast(T(2, 8) - .3, .5); icecreep(T(2, 8), 1.0, .5)
wind(T(3), T(5) - T(3), .07); icecreep(T(3), .9, .2); steps(sfx, T(3, 5), T(3, 9), .5, .32); place(sfx, boom(.55, 60, 30, 1.6), T(3, 9) + .3)
for k in range(5): thump(T(4) + .1 + k * .62, .42)
bell(sfx, T(4, 6), .05); bigbell(T(4, 8) + .1, .11); bigbell(T(4, 12) + .2, .07); wind(T(4, 12), 1.9, .16)
# the sword
steps(sfx, T(5, 9), T(5, 12), .5, .32); ting(sfx, T(5, 3), .06); gold(T(5, 12), 1.2, .12); gold(T(5, 18), 1.3, .26); rumble(sfx, T(5, 18), 1.3, .25); cracks(sfx, T(5, 18), T(6, 3), 50, .7)
shatter(sfx, T(6, 3) - .05, .9); blast(T(6, 3) - .03, 1.1); slash(T(6, 3), .5); gold(T(6, 3), 1.2, .5)
slash(T(7) + .12, .5); blast(T(7) + .24, .75); icecreep(T(7, 6), 1.3, .55); heart(T(7, 12), .4); heart(T(7, 12) + .7, .45); growl(T(7, 18), 1.0, .35)
for k in range(4): thump(T(8) + .05 + k * .42, .45)
gold(T(8), 1.6, .14); wind(T(8), 1.6, .12)
# the two
wind(T(9), T(11) - T(9), .04); wolfgrowl(T(9, 6), 1.0, .07); steps(sfx, T(9, 11), T(10, 5), .36, .18); flap(T(10), 1.3, 6, .12); caw(T(10, 3), .05); flap(T(10, 5), .9, 7, .1); fire(sfx, T(10, 5), T(11) - T(10, 5), .13); place(sfx, bp(rng.standard_normal(int(1.2 * SR)), 500, 2200) * np.hanning(int(1.2 * SR)) * .07, T(10, 11))
# the lake
steps(sfx, T(11), T(11) + .5, .3, .25); cracks(sfx, T(11), T(11) + .5, 30, .7); blast(T(11) + .45, .7)
blast(T(11, 4) + .02, .8); wolfgrowl(T(11, 4) + .2, .6, .2); steps(sfx, T(11, 8), T(11, 12), .07, .5); wolfgrowl(T(11, 8), .9, .22)
wolfgrowl(T(11, 12) - .05, .8, .36); blast(T(11, 12) + .4, .9)
for h in (.06, .26, .46, .64): shatter(sfx, T(11, 15) + h, .5); slash(T(11, 15) + h, .25)
roar(sfx, T(11, 19), .9, .4, 260, 130); gold(T(11, 19), .7, .3)
for k in range(7): thump(T(12) + .05 + k * .4, .5)
wolfgrowl(T(12), 1.0, .1); icecreep(T(12, 6) + .2, .9, .4); place(sfx, sweep(420, 210, .5, .05), T(12, 6) + .4)
# the mountain
wind(T(13), 4.3, .34); rumble(sfx, T(13), 3.2, .3); hiss(sfx, T(13), 3.4, .12); flap(T(13, 10), .7, 8, .2); caw(T(13, 10) + .1, .16); slash(T(13, 14) + .1, .7); blast(T(13, 14) + .12, 1.0, False); magic(T(13, 14) + .1, .09, 200, 1900, .9)
# the giant
for k in range(3): thump(T(14) + .2 + k * .7, .95); rumble(sfx, T(14) + .2 + k * .7, .5, .35)
growl(T(14, 9), 1.3, .5); cracks(sfx, T(14, 9), T(15), 40, .6); gold(T(15), .4, .25); slash(T(15) + .4, .7); blast(T(15) + .46, 1.1); shatter(sfx, T(15) + .5, .7)
for k in range(3): thump(T(15, 3) + .6 + k * .42, .4)
blast(T(15, 3) + 1.31, 1.0); wood_crash(sfx, T(15, 3) + 1.0, .3); icecreep(T(16), 1.2, .55); heart(T(16) + .3, .35)
# the king
wind(T(17), T(18) - T(17), .07); steps(sfx, T(17), T(17, 7), .5, .28); growl(T(17, 7), 1.0, .2); icecreep(T(17, 11), .6, .15); heart(T(18), .4); gold(T(18), .8, .13)
slash(T(18, 3) + .36, .7); blast(T(18, 3) + .44, 1.15); shatter(sfx, T(18, 3) + .5, .8); rumble(sfx, T(18, 3) + .4, 1.0, .4)
for k in range(4): thump(T(19, 1) + .2 + k * .5, .8 + .08 * k); rumble(sfx, T(19, 1) + .2 + k * .5, .4, .3)
roar(sfx, T(19, 9) + .2, 1.1, .7, 180, 58); blast(T(19, 9) + .22, .7)
slash(T(20) + .05, .45); blast(T(20) + .14, .7); blast(T(20) + .46, 1.0); slash(T(20, 4) + .1, .5); blast(T(20, 4) + .16, 1.05); roar(sfx, T(20, 7) + .15, .9, .6, 150, 50); blast(T(20, 7) + .2, 1.0); icecreep(T(20, 7) + .2, .7, .7)
growl(T(21), 2.3, .24); heart(T(21, 4), .4)
for a in (T(22), T(22, 3) + .1, T(22, 5) - .05): slash(a + .08, .55); blast(a + .12, 1.0)
icecreep(T(22, 8), .9, .8); heart(T(22, 8) + .1, .5); growl(T(23), .9, .4); blast(T(23, 2) + .12, 1.25); cracks(sfx, T(23, 2) + .1, T(23, 2) + .9, 50, .8); gold(T(23, 2) + .5, .8, .3)
wind(T(24), T(26) - T(24), .06); ting(sfx, T(24, 4) + .1, .1); icecreep(T(24, 4), 1.0, .2); ting(sfx, T(24, 8) + .2, .1); heart(T(24, 8), .35); growl(T(25), .8, .13)
growl(T(26), 1.6, .5); rumble(sfx, T(26), 1.6, .35); wolfgrowl(T(26, 7), .8, .4); blast(T(26, 7) + .3, .7, False); flap(T(26, 11), .6, 9, .25); caw(T(26, 11) + .2, .16); blast(T(26, 11) + .3, .6, False)
growl(T(27), .8, .2); wind(T(27, 6), 3.3, .28); steps(sfx, T(27, 6), T(27, 12) + .6, .15, .4); roar(sfx, T(27, 6), 1.3, .25); magic(T(27, 12) + .58, .1, 180, 1500, .7); blast(T(27, 12) + .6, .6); flap(T(27, 12) + .7, .6, 9, .18)
fire(sfx, T(29), T(31) - T(29), .07); place(sfx, bp(rng.standard_normal(int(1.3 * SR)), 400, 1800) * np.hanning(int(1.3 * SR)) * .06, T(29, 6)); steps(sfx, T(28, 3), T(29), .36, .14)
# the turn
for a in (.12, .4, .7, 1.0): shatter(sfx, T(31, 4) + a, .32)
growl(T(32), 1.5, .28); place(sfx, sweep(300, 70, .8, .09), T(32, 5)); heart(T(33), .5); gold(T(33) + .2, .6, .25)
blast(T(33, 3) + .07, 1.4, False); lightning_hit(T(33, 3) + .07, .9); gold(T(33, 3) + .05, 2.3, .7); roar(sfx, T(33, 3) + .1, 1.8, .2, 120, 320); blast(T(33, 3) + .5, .8, False); rumble(sfx, T(33, 3), 2.2, .5)
gold(T(34), 2.0, .28); wolfgrowl(T(34) + .5, .8, .15)
for k in range(4): thump(T(34) + k * .6, .5)
growl(T(35), .9, .2); blast(T(35) + 1.15, .8)
wolfgrowl(T(36), .8, .4); slash(T(36) + .52, .4); blast(T(36) + .58, 1.0); flap(T(36, 6), .5, 9, .25); caw(T(36, 6) + .1, .18); roar(sfx, T(36, 6) + .4, .9, .45, 200, 70); blast(T(36, 11) + .06, .9, False); wind(T(36, 11), 1.9, .2); gold(T(36, 11), 1.8, .3)
wind(T(37), 1.4, .22); gold(T(37), 1.5, .35); roar(sfx, T(37), 1.1, .35, 160, 60); whoosh(sfx, T(37, 6) + .4, .35); slash(T(37, 10) + .05, .7)
bigbell(T(37, 10) + .05, .62, 174); blast(T(37, 10) + .05, 1.3, False); bigbell(T(37, 10) + .08, .3, 261)
for a in (.28, .56, .84): place(sfx, boom(.3, 60, 32, 1.0), T(38) + a)
wind(T(38), 2.2, .18); bigbell(T(38, 2) + .3, .25, 174); cracks(sfx, T(39), T(39, 9), 70, .8); heart(T(39, 4) - .1, .45); shimmer(T(39, 4), 1.0, .3, 20)
blast(T(39, 9), 1.0); shatter(sfx, T(39, 9), 1.0); shatter(sfx, T(39, 9) + .1, .7); roar(sfx, T(39, 11) + .32, .55, .6, 210, 90); cracks(sfx, T(39, 11) + .3, T(39, 11) + .82, 50, 1.0); blast(T(39, 11) + .82, 1.45); shatter(sfx, T(39, 11) + .84, 1.0); gold(T(39, 11) + .82, 1.1, .5)
# the ending
wind(T(40), T(41) - T(40), .05); steps(sfx, T(40, 15), T(41), .4, .2); place(sfx, bp(rng.standard_normal(int(.8 * SR)), 400, 2000) * np.hanning(int(.8 * SR)) * .08, T(41) + .1)
flap(T(41, 5), .5, 8, .15); magic(T(41, 5) + .46, .05, 300, 1400, .7); magic(T(42) + .28, .05, 200, 1000, .6); steps(sfx, T(42, 5), T(43), .36, .22)
for k in range(5): bigbell(T(43) + .25 + k * 1.05, .15, 196, 3.5)
steps(sfx, T(43, 6), T(43, 9), .2, .12); wind(T(43, 14), 1.1, .16)
wind(T(44), 2.9, .32); rumble(sfx, T(44, 5), 1.1, .3); place(sfx, boom(.7, 70, 30, 1.8), T(44, 5) + .7); gold(T(44, 9) + .4, 1.0, .2); thump(T(44, 9) + .45, .5)
bigbell(T(44, 13) + .2, .3, 174, 3.5); growl(T(44, 13) + .7, .9, .16); wind(T(44, 13), 1.4, .1)

# ---------------- mix, at the final speed ----------------
def faster(x):                                  # plain resampling: the score and effects get 10% faster without any stretching artefacts
    n = int(len(x) / SPEED); return np.interp(np.arange(n) * SPEED, np.arange(len(x)), lp(x, 19000)).astype(np.float32)
music, sfx = faster(music), faster(sfx); M = len(music)
voice = np.zeros(M, np.float32)
for i, ln in lines.items():
    place(voice, load(f"{FD}/voice/l{i}.wav"), ln["from"] / SPEED)

gain = float(sys.argv[1]) if len(sys.argv) > 1 else 0.0
norm = lambda x, p: x / (np.abs(x).max() + 1e-9) * p
for name, x in (("voice", voice * .55), ("music", norm(music, .5)), ("sfx", norm(sfx, .8))):
    wavfile.write(f"{FD}/voice/stem_{name}.wav", SR, x.astype(np.float32))
# the effects get their own ceiling, so a loud hit can never push the voice down; the voice itself is only evened out gently
subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-y", "-i", f"{FD}/voice/stem_music.wav", "-i", f"{FD}/voice/stem_voice.wav", "-i", f"{FD}/voice/stem_sfx.wav",
                "-filter_complex", "[1]acompressor=threshold=0.16:ratio=2.2:attack=12:release=220:knee=6,equalizer=f=2800:t=q:w=1.1:g=2,alimiter=limit=0.62:level=false:attack=4:release=90,asplit=3[v][k1][k2];"
                "[0][k1]sidechaincompress=threshold=0.03:ratio=5:attack=40:release=450:knee=6[m];[2]acompressor=threshold=0.2:ratio=3:attack=3:release=160,alimiter=limit=0.42:level=false[s0];"
                "[s0][k2]sidechaincompress=threshold=0.05:ratio=2.4:attack=30:release=320:knee=6[s];[m]volume=0.5[mm];[s]volume=0.95[ss];[v]volume=1.15[vv];"
                f"[mm][ss][vv]amix=inputs=3:normalize=0,volume={gain}dB,alimiter=limit=0.9:level=false:attack=5:release=120[o]",
                "-map", "[o]", "-ar", "48000", "-ac", "2", f"{FD}/audio.wav"], check=True)
out = subprocess.run(["ffmpeg", "-nostdin", "-i", f"{FD}/audio.wav", "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
print("loudness", [l for l in out.splitlines() if "I:" in l][-1].strip(), "|", [l for l in out.splitlines() if "Peak:" in l][-1].strip(), "| length", round(M / SR, 1))
