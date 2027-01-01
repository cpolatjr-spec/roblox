"""Timeline + soundtrack for "In This Town, Never Take the LAST Bus" (based on wizard-wand).

Places the narration lines with pauses and story beats, writes timeline.js (line times, beats, word captions) and
renders the score + sound effects + voice mix to audio.wav.
Run: python3 films/last-bus/sound.py [master_gain_dB]   (aim for about -14.5 LUFS; it prints the loudness)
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
_PAUSE = {4: .06, 5: .5, 7: .06, 8: .08, 9: .1, 12: .08, 13: .1, 14: .06, 15: .06, 16: .06, 17: .06, 18: .1, 19: .12, 20: .06, 22: .06, 23: .1,
          24: .85, 25: .75, 26: .08, 27: .1, 28: .2, 29: .2}
SEQ = [("P", 0.1, 0)] + [("L", i, _PAUSE.get(i, 0.03)) for i in range(1, 31)] + [("P", 1.1, 0)]

R_, Y_, C_, G_, P_, O_, K_ = "#ff4a3d", "#ffd23f", "#7fe9ff", "#4dff7a", "#ff8ad8", "#ff9a3c", "#b9a6ff"
COLORS = {1: {"never": R_, "last": Y_, "bus": Y_, "missing": R_, "posters": R_}, 2: {"missed": O_, "two": Y_, "seconds": Y_}, 3: {"last": Y_, "bus": Y_},
  4: {"back": C_, "window": C_, "best": G_, "friend": G_, "leo": G_, "missing": R_, "three": R_, "weeks": R_}, 5: {"on": Y_},
  6: {"doors": R_, "locked": R_, "leo": G_, "nobody": K_}, 7: {"twelve": C_, "kids": C_, "not": R_, "one": R_, "blinked": R_},
  8: {"driver": Y_, "mirror": C_, "empty": R_}, 9: {"cold": C_}, 10: {"school": Y_, "underwater": C_, "lights": Y_}, 11: {"playground": P_, "swings": P_, "themselves": R_},
  12: {"own": Y_, "house": Y_, "already": R_, "home": R_, "waving": R_}, 13: {"home": Y_}, 14: {"step": Y_, "me": R_, "wasnt": R_, "blinking": R_},
  15: {"cord": O_, "nothing": R_}, 16: {"tiny": Y_, "sign": Y_, "all": Y_, "passengers": Y_, "must": Y_, "pull": Y_}, 17: {"printing": O_, "missing": R_, "poster": R_, "my": Y_, "face": Y_},
  18: {"grey": K_, "shut": K_}, 19: {"nobody": R_, "you": R_}, 20: {"wrong": G_, "every": Y_, "name": Y_}, 21: {"leo": G_, "blinked": G_, "nora": P_, "sam": C_, "ruby": O_},
  22: {"color": Y_, "back": G_}, 23: {"twelve": Y_, "names": Y_, "hands": Y_, "mine": G_}, 24: {"nobody": R_, "off": R_}, 25: {"everybody": G_, "off": G_},
  26: {"blank": C_, "one": Y_, "oldest": Y_}, 27: {"drivers": Y_, "cap": Y_, "very": O_, "first": O_, "kid": O_}, 28: {"name": Y_, "walter": Y_}, 29: {"quiet": C_, "opened": Y_}, 30: {"little": Y_, "boy": Y_, "home": G_}}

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
EV = {"every": W(1, "every"), "seconds": W(2, "by"), "rolled": W(3, "then"), "leo": L0(4), "missing": W(4, "missing"), "goton": L0(5), "locked": L0(6), "turn": W(6, "leo"), "nobody": W(6, "nobody"),
      "twelve": L0(7), "staring": W(7, "staring"), "blinked": W(7, "not"), "driver": L0(8), "mirror": W(8, "but"), "empty": W(8, "empty"), "sit": L0(9), "first": L0(10), "deep": W(10, "deep"), "lights": W(10, "with"),
      "second": L0(11), "swings": W(11, "where"), "third": L0(12), "window": W(12, "and"), "waving": W(12, "waving"), "yourstop": L0(13), "home": W(13, "dont"), "foot": L0(14), "noticed": W(14, "then"), "other": W(14, "the", 1),
      "jump": L0(15), "pull1": W(15, "pulled"), "nothing1": W(15, "nothing"), "pull2": W(15, "i", 1), "nothing2": W(15, "nothing", 1), "sign": L0(16), "all": W(16, "all"), "print": L0(17), "sheet": W(17, "a", 1), "myface": W(17, "with"),
      "grey": L0(18), "eyes": W(18, "my", 1), "v3": L0(19), "soon": W(19, "soon"), "wrong": L0(20), "walk": W(20, "i"), "know": W(20, "i", 1), "nleo": L0(21), "blink": W(21, "he"), "nora": W(21, "nora"), "sam": W(21, "sam"), "ruby": W(21, "ruby"),
      "color": L0(22), "names": L0(23), "hands": W(23, "twelve", 1), "mine": W(23, "and"), "no": L0(24), "pull": L1(24) + .02, "off": L0(25), "run": L0(25) + .15, "morning": L0(26), "except": W(26, "all", 0), "oldest": W(26, "the", 1),
      "boy": L0(27), "very": W(27, "the"), "night": L0(28), "came": W(28, "and"), "said": W(28, "i", 1), "walter": W(28, "walter"), "quiet": L0(29), "opened": W(29, "the", 1), "little": L0(30), "wayhome": W(30, "and", 1), "end": L1(30) + .2}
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
cues = [(0, E_["goton"], MYST, .1, 1300), (E_["goton"], E_["driver"], OMEN, .1, 1000), (E_["driver"], E_["first"], VILL, .11, 900), (E_["first"], E_["second"], DEEP, .11, 1100),
        (E_["second"], E_["third"], MYST2, .1, 1300), (E_["third"], E_["noticed"], SAD, .1, 1500), (E_["noticed"], E_["print"], TENSE, .11, 1400), (E_["print"], E_["wrong"], VILL, .11, 1000),
        (E_["wrong"], E_["nleo"], TENSE, .1, 1800), (E_["nleo"], E_["names"], HERO, .1, 2200), (E_["names"], E_["off"], HERO, .12, 2800), (E_["off"], E_["morning"], HERO2, .12, 2800),
        (E_["morning"], E_["boy"], WONDER, .09, 1900), (E_["boy"], E_["came"], MYST, .1, 1300), (E_["came"], E_["quiet"], OMEN, .1, 1100), (E_["quiet"], DUR, HOME, .1, 2300)]
for t0, t1, ns, amp, cut in cues:
    place(music, pad(ns, max(0.5, t1 - t0), amp, cut), t0)
def plink(f, g):
    n = int(1.6 * SR); tt = np.arange(n) / SR; e = np.exp(-tt * 3.2) * np.minimum(1, np.arange(n) / (0.004 * SR))
    return ((np.sin(2 * np.pi * f * tt) + 0.35 * np.sin(2 * np.pi * f * 2.01 * tt) * np.exp(-tt * 3)) * e * g).astype(np.float32)
for a0, a1, arp, step, g in ((0.1, E_["goton"], [74, 77, 81, 77, 73, 77], 0.29, .04), (E_["first"], E_["third"], [69, 72, 76, 81, 76, 72], 0.3, .035), (E_["third"], E_["noticed"], [76, 79, 84, 79], 0.3, .04),
                             (E_["nleo"], E_["morning"], [72, 76, 79, 84, 88, 84, 79, 76], 0.18, .05), (E_["morning"], E_["boy"], [77, 81, 84, 89, 84, 81], 0.25, .04), (E_["quiet"], DUR, [74, 78, 81, 86, 81, 78], 0.28, .045)):
    tt0, k = a0, 0
    while tt0 < a1:
        place(music, plink(note(arp[k % len(arp)]), g), tt0); k += 1; tt0 += step
for t0, t1, bpm, g in ((0.0, E_["goton"], 96, .09), (E_["locked"], E_["first"], 80, .11), (E_["noticed"], E_["wrong"], 132, .12), (E_["wrong"], E_["nleo"], 144, .11), (E_["color"], E_["morning"], 140, .11)):
    tt0 = t0
    while tt0 < t1:
        place(music, boom(g, 60, 40, 0.6), tt0); tt0 += 60 / bpm
for t0, t1 in ((E_["missing"], E_["goton"] + .3), (E_["mirror"], E_["empty"]), (E_["foot"], E_["other"]), (E_["sheet"], E_["myface"]), (E_["soon"], E_["wrong"]), (E_["hands"], E_["no"]), (E_["said"], E_["walter"])):
    n = int(max(.2, t1 - t0) * SR); tt = np.linspace(0, 1, n)
    place(music, (lp(rng.standard_normal(n), 3500) * tt ** 3 * .08 + np.sin(2 * np.pi * np.cumsum(180 + 620 * tt ** 2) / SR) * tt ** 2 * .04).astype(np.float32), t0)
for k in (E_["empty"], E_["other"], E_["nothing1"], E_["nothing2"], E_["wrong"], E_["pull"], E_["walter"], E_["quiet"]):
    i = int((k - 0.12) * SR); music[i:i + int(0.12 * SR)] *= np.linspace(1, 0.05, int(0.12 * SR))
_tt = np.arange(N) / SR
music *= np.interp(_tt, [0, E_["other"] - .05, E_["other"], E_["jump"], E_["walter"] - .05, E_["walter"], E_["opened"], DUR], [1, 1, .4, 1, 1, .3, 1, 1]).astype(np.float32)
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
def engine(t0, ln, g=.1, f=38, fade=.15):
    """the old bus: a low diesel hum with a slow chug"""
    n = int(ln * SR); tt = np.arange(n) / SR; x = np.zeros(n)
    for h, a in ((1, 1), (2, .7), (3, .45), (4.02, .3), (6, .15)): x += a * np.sin(2 * np.pi * f * h * tt + np.sin(2 * np.pi * 7 * tt) * .25)
    x = lp(x * (.8 + .2 * np.sin(2 * np.pi * 9 * tt)), 420); e = np.minimum(1, np.minimum(tt / fade, (ln - tt) / fade)).clip(0, 1)
    place(sfx, (x * e * g).astype(np.float32), t0)
def door(t0, g=.22):
    hiss(sfx, t0, .45, g * .7); clatter(sfx, t0 + .22, 3, .05, g * .7); thump(t0 + .36, g)
def lock(t0, g=.3):
    clang(sfx, t0, g * .5); thump(t0, g)
def busbell(t0, g=.14):
    n = int(1.6 * SR); u = np.arange(n) / SR; place(sfx, sum(a * np.sin(2 * np.pi * f * u) * np.exp(-u * d) for f, a, d in ((1568, 1, 3), (3140, .5, 5), (4710, .25, 7))) * g, t0)
def heart(t0, g=.3):
    thump(t0, g); thump(t0 + .18, g * .7)
def name(t0, k=0):
    busbell(t0 + .05, .07); shimmer(t0 + .08, .8, .35, 16); magic(t0, .03, 500 + k * 120, 1500 + k * 200, .35)
def birds(t0, ln, g=.03):
    x = t0
    while x < t0 + ln:
        n = int(.09 * SR); u = np.linspace(0, 1, n); f = rng.uniform(2600, 4200)
        for r in range(rng.integers(2, 5)): place(sfx, np.sin(2 * np.pi * np.cumsum(f + 700 * np.sin(np.pi * u)) / SR) * np.sin(np.pi * u) * g, x + r * .12)
        x += rng.exponential(.5) + .25
def printer(t0, ln, g=.1):
    x = t0
    while x < t0 + ln:
        place(sfx, noise_burst(.03, 1400, 12, g), x); place(sfx, sweep(520, 640, .05, g * .25), x); x += .085
    place(sfx, bp(rng.standard_normal(int(ln * SR)), 700, 1500) * g * .12, t0)
# 1-5: the town
wind(0, E_["goton"], .07); engine(0, E_["every"] + .2, .16, 44); whoosh(sfx, .55, .14); place(sfx, sweep(330, 300, .5, .03), .1)
engine(L0(2), 2.4, .14, 46, .4); steps(sfx, L0(2), E_["seconds"], .2, .3); whoosh(sfx, E_["seconds"], .1)
steps(sfx, L0(3), E_["rolled"], .4, .22); engine(E_["rolled"] - .4, L0(4) - E_["rolled"] + 1.6, .18, 42, .5); whoosh(sfx, E_["rolled"] + .5, .15); heart(E_["leo"] + .8, .3); heart(E_["missing"] + .3, .3)
door(E_["goton"] - .05, .3); steps(sfx, E_["goton"] + .4, E_["goton"] + 1.1, .28, .3)
# the ride
engine(E_["locked"], E_["pull"] - E_["locked"], .085, 38)
door(E_["locked"] - .05, .35); lock(E_["locked"] + .45, .5); lock(E_["locked"] + .62, .4); place(sfx, boom(.4, 55, 30, 1.6), E_["nobody"])
x = E_["twelve"]
while x < E_["first"]: creak(sfx, x, .03); x += 1.3
place(sfx, boom(.45, 50, 28, 1.6), E_["blinked"]); place(sfx, boom(.35, 60, 30, 1.4), E_["driver"]); place(sfx, sweep(1200, 300, .9, .04), E_["empty"]); place(sfx, boom(.5, 48, 26, 1.8), E_["empty"] + .1); hiss(sfx, E_["sit"] + .9, 1.0, .06)
busbell(E_["first"], .1); splash(sfx, E_["first"] + .1, .25); bubbles(sfx, E_["first"], E_["second"] - E_["first"], 70, .07); rumble(sfx, E_["first"], E_["second"] - E_["first"], .12)
busbell(E_["second"], .1); wind(E_["second"], E_["third"] - E_["second"], .07)
for k in range(6): creak(sfx, E_["second"] + .5 + k * .45, .08)
busbell(E_["third"], .1); shimmer(E_["third"] + .3, 1.6, .2, 20); place(sfx, sweep(700, 500, .8, .03), E_["waving"]); place(sfx, boom(.4, 50, 28, 1.6), E_["window"] + .4)
door(E_["home"], .3); wind(E_["home"], E_["jump"] - E_["home"], .05); heart(E_["foot"] + .3, .35); heart(E_["foot"] + 1.0, .35); place(sfx, boom(.6, 60, 26, 2.0), E_["other"] + .1); place(sfx, sweep(900, 1500, .7, .035), E_["other"])
whoosh(sfx, E_["jump"] + .2, .14); door(E_["jump"] + .25, .35)
for k in ("pull1", "pull2"): place(sfx, noise_burst(.12, 900, 9, .3), E_[k] + .3); creak(sfx, E_[k] + .15, .07)
for k in ("nothing1", "nothing2"): place(sfx, boom(.35, 55, 30, 1.0), E_[k])
ting(sfx, E_["all"], .07); printer(E_["print"] + .1, E_["grey"] - E_["print"] - .5, .11); place(sfx, boom(.5, 55, 28, 1.6), E_["myface"] + .2)
place(sfx, sweep(900, 200, 1.6, .035), E_["grey"]); frost(E_["grey"], .1); heart(E_["eyes"], .4); heart(E_["eyes"] + .7, .3)
steps(sfx, E_["v3"] + .1, E_["soon"], .6, .5); place(sfx, boom(.45, 50, 26, 1.8), E_["soon"])
place(sfx, sweep(200, 900, 1.8, .035), E_["know"] - .8)
for k, w in enumerate(("nleo", "nora", "sam", "ruby")): name(E_[w], k)
for k in range(8): name(E_["color"] + .15 + k * .2, k % 5)
for k in range(5): place(sfx, noise_burst(.05, 900, 14, .22), E_["hands"] + .1 + k * .12)
rumble(sfx, E_["no"], 1.6, .3); crackle(E_["no"], 1.4, .06)
for k in range(9): busbell(E_["pull"] + k * .11, .12)
n_ = int(1.3 * SR); u_ = np.linspace(0, 1, n_); place(sfx, bp(np.sign(np.sin(2 * np.pi * np.cumsum(900 - 350 * u_) / SR)) + rng.standard_normal(n_) * .8, 700, 2600) * np.sin(np.pi * u_) ** .5 * .07, E_["pull"] + .05)   # tyres
place(sfx, boom(.7, 80, 28, 1.6), E_["pull"] + .8); door(E_["off"] - .15, .4); cheer(sfx, E_["off"], 1.9, .4); steps(sfx, E_["run"], E_["morning"], .09, .22)
birds(E_["morning"], E_["boy"] - E_["morning"], .03); wind(E_["morning"], 4.2, .04)
place(sfx, bp(rng.standard_normal(int(.9 * SR)), 1200, 5000) * np.hanning(int(.9 * SR)) * .1, E_["except"] + .3); ting(sfx, E_["oldest"] + .3, .09); place(sfx, boom(.45, 55, 28, 1.8), E_["very"])
wind(E_["night"], E_["quiet"] - E_["night"], .07); hoot(E_["night"] + .4, .04); engine(E_["came"] - .5, E_["quiet"] - E_["came"] + .55, .17, 40, .3); hiss(sfx, E_["said"], .7, .08)
ting(sfx, E_["walter"], .12); shimmer(E_["walter"], 1.8, .35, 40)
place(sfx, sweep(160, 40, 1.0, .1), E_["quiet"]); door(E_["opened"] + .1, .26); steps(sfx, E_["little"] + .2, E_["little"] + 1.1, .3, .22); shimmer(E_["little"], 3, .25, 40)
steps(sfx, E_["wayhome"] + .6, DUR - .4, .45, .16); bell(sfx, E_["end"], .08)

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

