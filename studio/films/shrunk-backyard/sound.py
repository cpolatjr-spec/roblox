"""Timeline + soundtrack for "Shrunk in the Backyard" (film-specific: copy and edit this for each new film).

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
# (kind, value, pause_after). L = narration line, B = beat marker at the current time, P = extra pause.
_P = {1: .4, 4: .2, 5: .15, 7: .3, 8: .25, 9: .3, 10: .45, 16: .3, 21: .45, 23: .2, 29: .45, 35: .3, 36: .45, 41: .3, 42: .3, 43: .3, 47: .15, 48: .2, 49: .35, 51: .2, 53: .45, 55: .3}
SEQ = [("P", 0.45, 0)] + [("L", i, _P.get(i, .25)) for i in range(1, 56)] + [("L", 56, 1.0), ("B", "card", 0), ("P", 3.2, 0)]

R_, Y_, C_, G_, P_, O_ = "#ff4a3d", "#ffd23f", "#7fe9ff", "#4dff7a", "#d59bff", "#ff9a3c"
COLORS = {1: {"normal": G_, "lunch": Y_, "ant": R_, "taller": R_}, 2: {"grubbs": G_, "smiling": Y_, "green": G_, "bottle": G_}, 3: {"miracle": G_, "spray": G_},
          4: {"psssht": G_, "face": R_}, 5: {"exploded": O_, "upward": O_}, 6: {"fence": Y_, "sky": C_, "forest": G_, "mountain": O_}, 7: {"grape": P_, "seed": P_},
          8: {"grubbs": G_, "giant": R_, "sun": Y_}, 10: {"laughed": G_, "nozzle": G_}, 11: {"home": Y_, "twenty": C_, "two": R_, "miles": R_},
          12: {"jungle": G_, "towers": G_, "creaking": O_}, 13: {"dew": C_, "boulders": C_, "rainbow": P_}, 14: {"ladybug": R_, "car": R_, "grasshopper": G_, "jet": C_},
          15: {"spider": R_, "silver": C_, "trampoline": C_, "eight": R_, "black": R_, "eyes": R_}, 16: {"slowly": C_}, 17: {"shake": O_, "boom": R_},
          18: {"ant": R_, "army": R_, "hundreds": O_, "crumbs": Y_, "cars": Y_}, 19: {"stopped": O_, "turned": O_, "me": R_}, 20: {"froze": C_, "sniffed": O_, "crumb": Y_, "lunch": R_},
          21: {"highway": Y_, "anthill": R_, "swallowed": R_}, 22: {"hiss": C_, "click": C_}, 23: {"sprinklers": C_}, 24: {"waterfall": C_, "roaring": C_, "river": C_},
          25: {"leaf": G_, "surfboard": Y_}, 26: {"pebbles": O_, "dragonflies": C_, "helicopters": C_, "beetle": G_}, 27: {"frog": G_, "tongue": R_},
          28: {"beetle": G_, "wings": G_, "air": C_, "slapped": R_}, 29: {"patio": Y_, "wet": C_, "alive": G_}, 30: {"cat": R_}, 31: {"whiskers": O_, "fluffy": Y_, "lazy": Y_},
          32: {"monster": R_, "green": G_, "moons": G_}, 33: {"head": O_, "tail": O_, "butt": O_, "wiggled": Y_}, 34: {"ran": C_, "flew": G_, "paw": R_, "slammed": R_},
          35: {"crack": Y_, "claws": R_, "inch": R_}, 36: {"garage": G_, "open": R_}, 37: {"jars": C_, "glass": C_}, 38: {"tiny": Y_, "person": Y_, "mailman": C_, "ice": P_, "cream": P_},
          39: {"street": O_, "shrunk": R_}, 40: {"map": Y_, "red": R_, "x": R_}, 41: {"last": R_, "without": Y_}, 42: {"mine": R_, "last": R_},
          43: {"switch": Y_, "shrink": R_, "grow": Y_}, 44: {"giant": R_, "fingers": R_, "sleeve": G_, "shoulder": G_}, 45: {"spun": O_, "neck": O_, "jars": C_},
          46: {"bottle": G_, "switch": Y_, "everything": O_}, 47: {"click": C_, "grow": Y_}, 48: {"trigger": R_, "full": Y_, "blast": Y_}, 49: {"rocket": O_, "bigger": Y_, "normal": G_, "size": G_},
          50: {"bottle": G_, "shrink": R_, "spray": G_}, 51: {"psssht": G_}, 52: {"grape": P_, "seed": P_, "mosquito": C_}, 53: {"grow": Y_, "jar": C_, "normal": G_, "cheering": Y_},
          54: {"jar": C_, "shelf": Y_}, 55: {"whiskers": O_, "every": Y_, "day": Y_}, 56: {"beetle": G_, "garden": G_, "rose": R_, "all": Y_, "his": Y_}}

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


# story events (raw-take times of words, mapped through the cut/chipmunk/pauses), shared with story.js through BEATS
RAWB = {"spray": (4, 21.32), "shrink": (5, 24.64), "fence": (6, 26.08), "grass": (6, 28.0), "house": (6, 30.44), "lean": (8, 38.16), "sun": (8, 40.88),
        "laugh": (10, 41.84), "walk": (10, 42.64), "clicking": (10, 43.6), "rainbow": (13, 62.72), "lady": (14, 64.48), "hopper": (14, 67.68), "launch": (14, 68.24),
        "web": (15, 71.6), "middle": (15, 75.28), "eyes": (15, 75.88), "shake": (17, 82.96), "b1": (17, 83.76), "b2": (17, 84.84), "b3": (17, 85.52),
        "army": (18, 87.2), "crumbs": (18, 90.24), "stopA": (19, 93.52), "turnA": (19, 94.4), "lookA": (19, 95.36), "sniff": (20, 98.16), "lift": (20, 99.8), "put": (20, 100.64),
        "ride": (21, 104.32), "jumpoff": (21, 107.48), "anthill": (21, 108.48), "hiss": (22, 110.907), "click": (22, 111.76), "chch": (22, 112.32),
        "water": (24, 114.72), "flood": (24, 116.8), "grab": (25, 119.52), "jumpleaf": (25, 120.88), "surf": (25, 121.92), "pebbles": (26, 124.48), "dfly": (26, 126.0),
        "drown": (26, 129.2), "pull": (26, 130.88), "frog": (27, 133.12), "rise": (27, 133.6), "mouth": (27, 135.52), "tongue": (27, 136.88), "buzz": (28, 139.4),
        "liftoff": (28, 140.32), "slap": (28, 142.88), "land": (29, 144.68), "soak": (29, 146.0), "alive": (29, 147.12), "cat": (30, 149.96), "whisk": (31, 150.8),
        "fluffy": (31, 153.28), "monster": (32, 157.093), "eyesC": (32, 158.16), "lower": (33, 160.56), "tail": (33, 161.84), "butt": (33, 163.36), "ran": (34, 164.56),
        "flew": (34, 165.4), "paw": (34, 166.72), "slam": (34, 167.6), "dove": (35, 169.68), "claws": (35, 172.48), "scrape": (35, 172.96), "sawit": (36, 175.84),
        "garage": (36, 178.8), "open": (36, 181.2), "jars": (37, 183.52), "person": (38, 189.16), "mailman": (38, 191.6), "icecream": (38, 192.64), "shrunk": (39, 195.28),
        "map": (40, 197.44), "redx": (40, 200.48), "mine": (41, 202.0), "pick": (43, 204.96), "switch": (43, 207.6), "shrinkW": (43, 209.12), "growW": (43, 210.48),
        "reach": (44, 211.8), "runup": (44, 214.16), "shoulder": (44, 216.08), "spin": (45, 217.04), "slapN": (45, 218.0), "knock": (45, 219.28), "jumpB": (46, 221.6),
        "wrap": (46, 223.0), "push": (46, 225.3), "clickG": (47, 227.64), "grow": (47, 228.63), "squeeze": (48, 230.5), "hit": (48, 232.2), "rocket": (49, 234.35),
        "bigger1": (49, 236.11), "bigger2": (49, 236.87), "normal": (49, 237.89), "grabB": (50, 239.4), "flip": (50, 242.47), "gave": (50, 243.3), "spray2": (51, 244.41),
        "tinyG": (52, 245.48), "mosq": (52, 249.2), "sprayJ": (53, 250.67), "pop1": (53, 252.4), "cheer": (53, 255.18), "shelfJ": (54, 256.56), "watch": (55, 261.33),
        "rose": (56, 267.94)}
EV = {k: L0(i) + rawmap(i, x) for k, (i, x) in RAWB.items()}
EV.update({"hook2": L0(2), "fenceL": L0(3), "jungle": L0(11), "grassL": L0(12), "dew": L0(13), "backoff": L0(16), "sprinkL": L0(23), "patio": L0(29),
           "catL": L0(30), "tw": L0(31), "crackL": L0(36), "inside": L0(37), "streetL": L0(39), "mineL": L0(41), "villain2": L0(42), "climb": L0(44), "big": L0(49),
           "jarL": L0(54), "days": L0(55), "beetleL": L0(56), "end": L1(56) + 1.0})

beats.update({k: round(v, 3) for k, v in EV.items()})
with open(f"{FD}/timeline.js", "w") as f:
    f.write("// Generated by sound.py: narration line times, story beats and word captions.\n")
    f.write(f"export const DURATION = {DUR};\nexport const LINES = {json.dumps(lines)};\nexport const BEATS = {json.dumps(beats)};\n")
    f.write(f"export const CAPTIONS = {json.dumps(caps)};\n")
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
SUNNY, SUNNY2 = [48, 55, 60, 64, 67, 72], [53, 57, 60, 65, 69, 72]
ODD = [46, 53, 58, 61, 65]
BIGW = [36, 43, 48, 55, 60, 63]
WONDER, WONDER2 = [41, 48, 53, 57, 60, 64], [43, 50, 55, 59, 62, 67]
TENSE, CREEP = [38, 45, 50, 53], [37, 44, 49, 52, 56]
ACT1, ACT2 = [38, 45, 50, 53, 57, 62], [41, 48, 53, 57, 60, 65]
VILL, VILL2 = [37, 44, 49, 52, 55], [36, 43, 48, 51, 54]
HERO, HERO2 = [36, 48, 55, 60, 64, 67], [41, 53, 57, 60, 65, 69]
HOME = [48, 55, 60, 64, 67, 71]
cues = [(0, E_["hook2"], SUNNY, .07, 2200), (E_["hook2"], E_["spray"], ODD, .07, 1500), (E_["shrink"], E_["jungle"], BIGW, .1, 1200),
        (E_["jungle"], E_["web"], WONDER, .08, 1800), (E_["web"], E_["shake"], CREEP, .08, 800), (E_["shake"], E_["hiss"], ACT1, .1, 1500),
        (E_["hiss"], E_["frog"], ACT2, .1, 1900), (E_["frog"], E_["patio"], TENSE, .1, 900), (E_["patio"], E_["catL"], WONDER2, .07, 1800),
        (E_["catL"], E_["crackL"], CREEP, .1, 900), (E_["crackL"], E_["villain2"], VILL, .09, 900), (E_["villain2"], E_["climb"], VILL2, .1, 800),
        (E_["climb"], E_["grow"], ACT1, .11, 1700), (E_["grow"], E_["jarL"], HERO, .1, 2400), (E_["jarL"], E_["end"], HOME, .09, 2600)]
for t0, t1, ns, amp, cut in cues:
    place(music, pad(ns, max(0.5, t1 - t0), amp, cut), t0)
def plink(f, g):
    n = int(1.6 * SR); tt = np.arange(n) / SR; e = np.exp(-tt * 3.2) * np.minimum(1, np.arange(n) / (0.004 * SR))
    return ((np.sin(2 * np.pi * f * tt) + 0.35 * np.sin(2 * np.pi * f * 2.01 * tt) * np.exp(-tt * 3)) * e * g).astype(np.float32)
for a0, a1, arp, step, g in ((0.3, E_["spray"] - .3, [72, 76, 79, 84, 79, 76, 74, 79], 0.26, .045), (E_["jungle"], E_["web"], [69, 72, 76, 79, 76, 72], 0.3, .04),
                             (E_["patio"], E_["catL"], [74, 77, 81, 77], 0.32, .035), (E_["grow"], E_["sprayJ"], [72, 76, 79, 84, 79, 76], 0.2, .045),
                             (E_["jarL"], E_["end"] - .3, [72, 76, 79, 84, 79, 76, 77, 81], 0.28, .045)):
    tt0, k = a0, 0
    while tt0 < a1:
        place(music, plink(note(arp[k % len(arp)]), g), tt0); k += 1; tt0 += step
for t0, t1, bpm, g in ((E_["shake"], E_["hiss"], 112, .08), (E_["hiss"], E_["land"], 132, .1), (E_["ran"], E_["dove"], 150, .12),
                       (E_["climb"], E_["grow"], 138, .11), (E_["grow"], E_["sprayJ"], 120, .08)):
    tt0 = t0
    while tt0 < t1 and g > 0:
        place(music, boom(g, 60, 40, 0.6), tt0); tt0 += 60 / bpm
for t0, t1 in ((E_["sun"] - 2.5, E_["sun"]), (E_["flood"] - 1.8, E_["flood"]), (E_["tongue"] - 1.5, E_["slap"]), (E_["butt"], E_["slam"]), (E_["wrap"], E_["clickG"])):
    n = int(max(.2, t1 - t0) * SR); tt = np.linspace(0, 1, n)
    place(music, (lp(rng.standard_normal(n), 3500) * tt ** 3 * .08 + np.sin(2 * np.pi * np.cumsum(180 + 620 * tt ** 2) / SR) * tt ** 2 * .04).astype(np.float32), t0)
for k in (E_["shrink"], E_["slap"], E_["slam"], E_["clickG"], E_["hit"]):
    i = int((k - 0.1) * SR); music[i:i + int(0.1 * SR)] *= np.linspace(1, 0.05, int(0.1 * SR))
i = int(E_["end"] * SR); music[i:] *= np.linspace(1, 0, N - i).clip(0, 1)
music = reverb(music, 3.0, 0.35)

# ---------------- sound effects ----------------
sfx = np.zeros(N, np.float32)
n = N; tt = np.arange(n) / SR
def stomp(t0, g):
    place(sfx, boom(g, 55, 28, 1.0), t0); place(sfx, noise_burst(0.12, 300, 10, g * .25), t0)
def wash(t0, ln, a, b, g):
    m = int(ln * SR); u = np.linspace(0, 1, m)
    place(sfx, bp(rng.standard_normal(m), a, b) * np.clip(u * 4, 0, 1) * np.clip((1 - u) * 4, 0, 1) * g, t0)
def wind(t0, ln, g):
    m = int(ln * SR); u = np.linspace(0, 1, m)
    x = bp(rng.standard_normal(m), 200, 1800) * (0.6 + 0.4 * lp(rng.standard_normal(m), 2) * 10).clip(0.2, 1.4)
    place(sfx, x * np.clip(u * 3, 0, 1) * np.clip((1 - u) * 3, 0, 1) * g, t0)
def buzz(t0, ln, f=180, g=.05, am=0):
    m = int(ln * SR); u = np.linspace(0, 1, m); ph = np.cumsum(f * (1 + 0.04 * np.sin(2 * np.pi * 7 * u * ln))) / SR
    x = (2 * (ph % 1) - 1) * (1 + am * np.sin(2 * np.pi * 30 * u * ln)); place(sfx, bp(x, f * 0.8, f * 8) * np.clip(u * 6, 0, 1) * np.clip((1 - u) * 6, 0, 1) * g, t0)
def birds(t0, t1, every, g):
    tk = t0
    while tk < t1:
        f0 = rng.uniform(2600, 4200); m = int(.09 * SR); u = np.linspace(0, 1, m)
        for r in range(rng.integers(2, 4)):
            place(sfx, np.sin(2 * np.pi * np.cumsum(f0 + 900 * np.sin(np.pi * u)) / SR) * np.sin(np.pi * u) * g, tk + r * .12)
        tk += rng.exponential(every)
def croak(t0, g):
    m = int(.5 * SR); u = np.linspace(0, 1, m); x = np.sign(np.sin(2 * np.pi * np.cumsum(90 + 30 * u) / SR)) * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 22 * u * .5)))
    place(sfx, lp(x, 900) * np.sin(np.pi * u) * g, t0)
def scrape(t0, ln, g):
    m = int(ln * SR); u = np.linspace(0, 1, m); x = bp(rng.standard_normal(m), 1800, 7000) * (0.5 + 0.5 * np.sin(2 * np.pi * 34 * u * ln) ** 2)
    place(sfx, x * np.sin(np.pi * u) * g, t0)
# ambience: garden air, birds, a far lawnmower hum (outside until the garage)
amb = bp(rng.standard_normal(n).astype(np.float32), 150, 1200) * 0.6
amb *= np.interp(tt, [0, E_["inside"], E_["inside"] + 1, E_["jarL"], E_["jarL"] + .5, DUR], [1, 1, .25, .25, .6, .6]).astype(np.float32)
place(sfx, amb * 0.04, 0)
birds(0.5, E_["shrink"], 1.6, .025); birds(E_["jungle"], E_["shake"], 2.2, .018); birds(E_["patio"], E_["catL"], 1.8, .02); birds(E_["beetleL"], DUR - 1, 1.2, .025)
# 1-4: the bottle, the offer, psssht
for k in range(5): hiss(sfx, E_["hook2"] + 1.6 + k * .55, .35, .05)
hiss(sfx, E_["spray"] - .02, .7, .18); place(sfx, noise_burst(.05, 1500, 20, .1), E_["spray"] - .05)
# 5-7: the shrink (a falling whoosh + a deep boom), everything grows
place(sfx, sweep(2400, 90, 1.8, .07), E_["shrink"]); place(sfx, boom(.7, 70, 22, 2.2), E_["shrink"] + .2); whoosh(sfx, E_["shrink"], .2)
for k in ("fence", "grass", "house"): place(sfx, sweep(200, 60, 1.0, .05), E_[k]); place(sfx, boom(.35, 60, 30, 1.2), E_[k] + .1)
# 8-10: the giant face, the sun goes out, his laugh shakes the ground, footsteps away, nozzle clicks
rumble(sfx, E_["lean"], 2.0, .2, 40)
for k in range(4): stomp(E_["walk"] + k * .75, .3 - k * .05)
for k in range(4): place(sfx, noise_burst(.03, 2500, 30, .12), E_["clicking"] + k * .4)
# 11-16: the jungle: wind and creaking stalks, dew drip, ladybug, grasshopper whoosh, the spider
wind(E_["jungle"], E_["shake"] - E_["jungle"], .1)
for k in range(10): creak(sfx, E_["grassL"] + k * .55 + rng.uniform(0, .3), .05)
ting(sfx, E_["rainbow"], .06); bell(sfx, E_["dew"] + .3, .03)
clicks(sfx, E_["lady"], E_["lady"] + 2.2, 14, .03); whoosh(sfx, E_["launch"], .22); buzz(E_["launch"], .7, 240, .04)
heartbeat_t = [E_["eyes"] + k * .6 for k in range(6)]
for t0 in heartbeat_t: place(sfx, boom(.25, 70, 38, .45), t0); place(sfx, boom(.15, 70, 38, .45), t0 + .22)
# 17-21: the ant army: three booms, a thousand little feet, the sniff, the ride, the hill
for k in ("b1", "b2", "b3"): stomp(E_[k], .55)
clicks(sfx, E_["army"], E_["hiss"] - .3, 60, .02)
place(sfx, noise_burst(.25, 900, 6, .08), E_["sniff"]); place(sfx, noise_burst(.25, 900, 6, .08), E_["sniff"] + .35)
whoosh(sfx, E_["lift"], .12); place(sfx, noise_burst(.12, 300, 10, .12), E_["put"])
whoosh(sfx, E_["jumpoff"], .15); place(sfx, noise_burst(.12, 300, 10, .15), E_["jumpoff"] + .6)
# 22-29: hiss, click, ch-ch-ch, the jets, the flood, the leaf, dragonflies, the beetle, the frog, the tongue, the slap, landing
hiss(sfx, E_["hiss"], 1.0, .14); place(sfx, noise_burst(.04, 1200, 25, .3), E_["click"]); place(sfx, boom(.15, 200, 120, .2), E_["click"])
tk = E_["chch"]
while tk < E_["patio"] - 2:
    place(sfx, noise_burst(.03, 1800, 30, .1 if tk < E_["flood"] else .05), tk); tk += 1 / 7
wash(E_["sprinkL"], E_["water"] - E_["sprinkL"] + 1, 1500, 7000, .09)
wash(E_["water"], E_["patio"] - E_["water"], 200, 3000, .14); wash(E_["flood"], E_["patio"] - E_["flood"], 80, 800, .2)
splash(sfx, E_["jumpleaf"] + .3, .3); splash(sfx, E_["drown"], .2); bubbles(sfx, E_["drown"], 1.6, 14, .05); whoosh(sfx, E_["pull"], .1)
buzz(E_["dfly"] - .3, 3.0, 70, .07, 0.8)
croak(E_["rise"] + .3, .25); splash(sfx, E_["rise"], .35, 1.6); whoosh(sfx, E_["tongue"], .28); place(sfx, sweep(500, 1500, .4, .06), E_["tongue"])
buzz(E_["buzz"], E_["land"] - E_["buzz"], 160, .09, 0.6); place(sfx, noise_burst(.18, 200, 9, .45), E_["slap"]); place(sfx, boom(.4, 90, 40, .6), E_["slap"])
place(sfx, noise_burst(.15, 300, 10, .2), E_["land"] + .2)
for k in range(6): place(sfx, noise_burst(.04, 2000, 30, .03), E_["soak"] + k * .3)
# 30-35: the cat: a low purr-growl, the tail swish, the wiggle, the paw slam, the claw scrape
rumble(sfx, E_["monster"], E_["ran"] - E_["monster"], .14, 28)
whoosh(sfx, E_["tail"], .08); whoosh(sfx, E_["tail"] + .5, .06)
for k in range(6): place(sfx, noise_burst(.05, 600, 20, .05), E_["butt"] + k * .14)
steps(sfx, E_["ran"], E_["dove"], .16, .1); buzz(E_["flew"], 1.2, 160, .06, .6)
place(sfx, boom(1.0, 60, 22, 1.8), E_["slam"]); place(sfx, noise_burst(.25, 200, 8, .4), E_["slam"]); whoosh(sfx, E_["dove"], .15)
scrape(E_["scrape"], 1.0, .14)
# 36-43: the garage: the bulb hum, glass tinkles, the map, the villain, the switch
buzz(E_["inside"], E_["jarL"] - E_["inside"], 100, .012)
tinkles(sfx, E_["jars"], 14, 1.2, .25)
for k in range(3): ting(sfx, E_["person"] + k * .7, .03)
place(sfx, boom(.3, 70, 40, .8), E_["redx"]); place(sfx, boom(.4, 60, 30, 1.0), E_["mine"])
place(sfx, noise_burst(.03, 1500, 25, .2), E_["shrinkW"]); place(sfx, noise_burst(.03, 1500, 25, .2), E_["growW"])
# 44-48: the grab, the run up the sleeve, the spin, jars falling, the click, the blast
whoosh(sfx, E_["reach"], .16); steps(sfx, E_["runup"], E_["shoulder"], .12, .07); whoosh(sfx, E_["spin"], .2); place(sfx, noise_burst(.1, 500, 15, .25), E_["slapN"])
for k in range(4): shatter(sfx, E_["knock"] + k * .35 + .7, .5)
place(sfx, noise_burst(.05, 1200, 20, .3), E_["clickG"]); place(sfx, boom(.2, 220, 140, .25), E_["clickG"])
hiss(sfx, E_["squeeze"] + .2, 1.6, .2); place(sfx, sweep(300, 2400, 1.6, .06), E_["hit"]); tinkles(sfx, E_["hit"], 40, 1.0, .5)
# 49-53: growing (bigger, bigger), the shrink spray, the mosquito voice, the pops and the cheering
for k in ("rocket", "bigger1", "bigger2", "normal"): place(sfx, sweep(200, 900, .5, .06), E_[k]); place(sfx, boom(.35, 70, 40, .6), E_[k] + .05)
place(sfx, noise_burst(.05, 1500, 20, .2), E_["flip"]); hiss(sfx, E_["spray2"], .7, .18); place(sfx, sweep(2400, 300, .9, .05), E_["spray2"] + .1)
buzz(E_["mosq"] - 1.5, 2.2, 620, .035, .3)
hiss(sfx, E_["sprayJ"], 1.2, .12)
for k in range(8): shatter(sfx, E_["pop1"] + k * .3, .3); place(sfx, sweep(300, 1200, .3, .04), E_["pop1"] + k * .3)
cheer(sfx, E_["cheer"] - .3, 3.0, .3)
# 54-56: the jar on the shelf, the cat, the rose, the end
place(sfx, noise_burst(.03, 2500, 25, .06), E_["jarL"] + 1.2); bell(sfx, E_["card"], .06)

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
