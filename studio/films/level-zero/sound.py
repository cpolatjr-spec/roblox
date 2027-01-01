"""Timeline + soundtrack for "In This Town, Never Fight a LEVEL 0".

Places the narration lines with pauses and story beats, writes timeline.js (line times, beats, word captions) and
renders the score + sound effects + voice mix to audio.wav.
Run: python3 films/level-zero/sound.py [master_gain_dB]   (aim for about -14.5 LUFS; it prints the loudness)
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
_PAUSE = {1: .14, 2: .1, 3: .16, 4: .1, 5: .14, 6: .18, 7: .1, 8: .22, 9: .3, 10: .1, 11: .42, 12: .22, 13: .22, 14: .22, 15: .14, 16: .12, 17: .12, 18: .24, 19: .22, 20: .16, 21: .3, 22: .6, 23: .18,
          24: .08, 25: .12, 26: .55, 27: .22, 28: .22, 29: .16, 30: .2}
SEQ = [("P", 0.12, 0)] + [("L", i, _PAUSE.get(i, 0.03)) for i in range(1, 31)] + [("P", 1.1, 0)]

R_, Y_, C_, G_, P_, O_, K_, S_ = "#ff4a3d", "#ffd23f", "#7fe9ff", "#4dff7a", "#ff8ad8", "#ff9a3c", "#b9a6ff", "#c8d2de"
GO, BL, PU = "#ffc02e", "#4fb0ff", "#c47aff"
COLORS = {1: {"never": R_, "fight": R_, "level": Y_, "zero": R_}, 2: {"level": GO, "ten": GO, "one": GO, "hundred": GO, "horse": O_, "castle": BL}, 3: {"voss": GO, "champion": GO, "nine": GO, "hundred": GO, "ninetynine": GO, "punched": R_, "thunderstorm": PU, "left": G_},
  4: {"only": S_, "zero": S_, "sweep": O_}, 5: {"rule": R_, "gate": O_, "joke": G_}, 6: {"easy": G_, "golden": GO, "well": GO, "power": GO, "mom": P_, "never": R_, "borrow": R_, "back": R_}, 7: {"goblins": G_, "thousands": G_, "voss": GO, "hundred": Y_, "clouds": C_, "one": Y_},
  8: {"me": Y_, "zero": S_, "screamed": R_, "away": G_}, 9: {"weird": Y_}, 10: {"frost": C_, "ogre": C_, "froze": C_, "voss": GO}, 11: {"club": C_, "head": R_, "broke": Y_, "me": Y_}, 12: {"very": R_, "weird": Y_}, 13: {"ground": O_, "golden": GO, "well": GO, "eyes": R_},
  15: {"never": R_, "well": GO, "dragon": PU, "level": GO, "belonged": R_}, 16: {"numbers": GO, "falling": R_, "voss": GO, "five": GO, "hundred": GO, "fifty": O_, "hammer": S_}, 17: {"champions": GO, "fell": R_, "dragon": PU, "bigger": R_, "mountain": S_}, 18: {"fire": O_, "smoke": S_, "standing": G_, "broom": Y_},
  20: {"rule": R_, "power": PU, "owed": R_}, 21: {"didnt": G_, "owe": R_, "anything": G_}, 23: {"scared": Y_, "me": G_}, 24: {"rusty": O_, "sword": S_, "tail": PU, "wings": PU, "jumped": Y_}, 25: {"one": Y_, "cut": Y_, "number": GO, "chest": PU}, 26: {"nine": GO, "million": GO, "thousand": GO, "zero": R_},
  27: {"burst": Y_, "million": GO, "glowing": GO, "numbers": GO, "snow": C_}, 28: {"nobody": C_, "level": GO, "voss": GO}, 29: {"teach": Y_, "fight": R_}, 30: {"broom": Y_}}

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
EV = {"level0": W(1, "level"), "everybody": L0(2), "ten": W(2, "level", 1), "hundred": W(2, "level", 2), "leap": W(2, "jump"), "voss": L0(3), "nine": W(3, "nine"), "once": W(3, "he"), "left": W(3, "and", 1), "only": L0(4), "sweep": W(4, "i"),
      "rule": L0(5), "joke": W(5, "its"), "easy": L0(6), "kneel": W(6, "you"), "ask": W(6, "and"), "mom": W(6, "but"), "borrow": W(6, "never"), "so": W(6, "so"), "goblins": L0(7), "thousands": W(7, "thousands"), "knock": W(7, "voss"), "clouds": W(7, "into"),
      "ran": L0(8), "looked": W(8, "it"), "screamed": W(8, "it", 1), "away": W(8, "and"), "weird": L0(9), "ogre": L0(10), "river": W(10, "it"), "army": W(10, "it", 1), "fvoss": W(10, "it", 2), "swung": L0(11), "broke": W(11, "and"), "onme": W(11, "on"), "vweird": L0(12),
      "ground": L0(13), "eyes": W(13, "and"), "v1": L0(14), "v1b": W(14, "now"), "never": L0(15), "dragon": W(15, "it", 1), "belonged": W(15, "and"), "falling": L0(16), "five": W(16, "voss"), "fifty": W(16, "then"), "lift": W(16, "then", 1), "champs": L0(17), "grew": W(17, "and"),
      "fire": L0(18), "smoke": W(18, "when"), "broom": W(18, "with"), "burn": L0(19), "understood": L0(20), "owed": W(20, "all"), "didnt": L0(21), "zero": L0(22), "scared": L0(23), "rusty": L0(24), "tail": W(24, "i", 1), "wings": W(24, "over"), "jump": W(24, "and"),
      "cut": L0(25), "through": W(25, "right"), "c1": L0(26), "c2": W(26, "nine", 1), "c3": W(26, "nine", 2), "c4": W(26, "zero"), "burst": L0(27), "rain": W(27, "and"), "nobody": L0(28), "baker": W(28, "the"), "jvoss": W(28, "and"),
      "morning": L0(29), "teach": W(29, "to"), "gave": L0(30), "end": L1(30) + .15}
beats.update({k: round(v, 3) for k, v in EV.items()})
with open(f"{FD}/timeline.js", "w") as f:
    f.write("// Generated by sound.py: narration line times, story beats and word captions.\n")
    f.write(f"export const DURATION = {DUR};\nexport const LINES = {json.dumps(lines)};\nexport const BEATS = {json.dumps(beats)};\n")
    f.write(f"export const CAPTIONS = {json.dumps(caps)};\n")
print("events", {k: round(v, 2) for k, v in EV.items()})
E_ = beats

# ---------------- score: medieval adventure (harp, flute, horns, low drums), dark and slow for the dragon ----------------
music = np.zeros(N, np.float32)
TOWN, TOWN2, WARM = [43, 55, 59, 62, 67], [36, 48, 55, 60, 64], [41, 53, 57, 60, 64]
OMEN, VILL, SAD, TENSE = [33, 45, 48, 52, 57], [31, 43, 46, 50, 55], [36, 48, 51, 55, 60], [38, 45, 50, 53]
HERO, HERO2, HOME = [38, 50, 57, 62, 66, 69], [43, 55, 62, 67, 71, 74], [43, 55, 59, 62, 67, 71]
cues = [(0, E_["everybody"], TENSE, .11, 1700), (E_["everybody"], E_["hundred"], TOWN, .1, 1700), (E_["hundred"], E_["voss"], TOWN2, .1, 1800), (E_["voss"], E_["only"], HERO, .11, 2100), (E_["only"], E_["easy"], WARM, .09, 1500), (E_["easy"], E_["mom"], TOWN2, .1, 1900), (E_["mom"], E_["goblins"], SAD, .1, 1400),
        (E_["goblins"], E_["knock"], TENSE, .12, 1600), (E_["knock"], E_["ran"], HERO, .12, 2300), (E_["ran"], E_["screamed"], TENSE, .1, 1500), (E_["screamed"], E_["ogre"], TOWN, .07, 1400), (E_["ogre"], E_["swung"], OMEN, .12, 1200), (E_["swung"], E_["broke"], TENSE, .12, 1600), (E_["ground"], E_["never"], VILL, .12, 900),
        (E_["never"], E_["champs"], OMEN, .12, 1300), (E_["champs"], E_["smoke"], VILL, .13, 1300), (E_["smoke"], E_["understood"], SAD, .08, 1200), (E_["understood"], E_["zero"], WARM, .1, 1600), (E_["scared"], E_["cut"], HERO, .13, 2600), (E_["cut"], E_["c1"], HERO2, .12, 2800),
        (E_["c4"] + .55, E_["nobody"], HERO2, .13, 2800), (E_["nobody"], E_["morning"], HOME, .11, 2200), (E_["morning"], DUR, TOWN, .11, 2200)]
for t0, t1, ns, amp, cut in cues:
    place(music, pad(ns, max(0.5, t1 - t0), amp, cut), t0)
def horn(f, ln, g):
    n = int(ln * SR); u = np.linspace(0, 1, n); tt = np.arange(n) / SR; ph = 2 * np.pi * np.cumsum(f * (1 + .004 * np.sin(2 * np.pi * 5 * tt) * u)) / SR
    return (sum(np.sin(k * ph) / k ** 1.3 for k in range(1, 7)) * np.minimum(1, u * 9) * np.clip((1 - u) * 4, 0, 1) * g).astype(np.float32)
def koto(f, g):
    n = int(1.8 * SR); tt = np.arange(n) / SR; e = np.exp(-tt * 3.0) * np.minimum(1, np.arange(n) / (0.003 * SR)); bend = 1 + .012 * np.exp(-tt * 18)
    ph = 2 * np.pi * np.cumsum(f * bend) / SR
    return ((np.sin(ph) + .5 * np.sin(2 * ph) * np.exp(-tt * 4) + .3 * np.sin(3 * ph) * np.exp(-tt * 7) + .15 * np.sin(5 * ph) * np.exp(-tt * 12)) * e * g).astype(np.float32)
def flute(f, ln, g):
    n = int(ln * SR); u = np.linspace(0, 1, n); tt = np.arange(n) / SR
    ph = 2 * np.pi * np.cumsum(f * (1 - .03 * np.exp(-tt * 9)) * (1 + .006 * np.sin(2 * np.pi * 5 * tt) * u)) / SR
    return ((np.sin(ph) + .25 * np.sin(2 * ph) + bp(rng.standard_normal(n), f * .8, f * 2.4) * .25) * np.sin(np.pi * np.clip(u * 1.02, 0, 1)) ** .6 * g).astype(np.float32)
def taiko(t0, g=.3, hi=False):
    place(music, boom(g, 150 if hi else 95, 62 if hi else 44, .7), t0)
for a0, a1, arp, step, g in ((E_["everybody"], E_["voss"], [67, 71, 74, 79, 78, 74, 71, 74], 0.19, .055), (E_["voss"], E_["only"], [62, 66, 69, 74, 69, 66], 0.18, .05), (E_["only"], E_["easy"], [69, 72, 76, 77, 76, 72], 0.27, .055), (E_["easy"], E_["mom"], [72, 76, 79, 84, 79, 76], 0.17, .055), (E_["mom"], E_["goblins"], [60, 63, 67, 72, 70, 67], 0.36, .055),
                             (E_["screamed"] + .8, E_["ogre"], [71, 74, 71, 67], 0.24, .045), (E_["understood"], E_["zero"] - .1, [65, 69, 72, 76, 77, 76, 72, 69], 0.26, .055), (E_["burst"], E_["morning"], [67, 71, 74, 79, 83, 86, 83, 79], 0.16, .06), (E_["morning"], DUR - .6, [67, 71, 74, 78, 79, 78, 74, 71], 0.21, .06)):
    tt0, k = a0, 0
    while tt0 < a1:
        place(music, koto(note(arp[k % len(arp)]), g), tt0); k += 1; tt0 += step
for a0, step, seq, g in ((E_["everybody"], .55, [79, 78, 74, 76, 79], .035), (E_["mom"], .8, [75, 74, 72, 67], .045), (E_["understood"], .7, [77, 76, 72, 74], .045), (E_["rain"], .62, [83, 81, 79, 74, 79, 83], .045), (E_["morning"], .6, [79, 81, 83, 86, 83, 79, 78, 79], .04)):
    for k, x in enumerate(seq): place(music, flute(note(x), step * 1.25, g), a0 + k * step)
for a0, step, seq, g in ((E_["voss"], .42, [50, 57, 62, 66, 69], .035), (E_["knock"], .3, [57, 62, 66, 69], .035), (E_["scared"] + .1, .42, [50, 57, 62, 57, 62, 66, 69, 74, 69, 74], .042), (E_["cut"], .4, [67, 71, 74, 79], .04), (E_["burst"], .5, [67, 74, 79, 78, 79, 83], .038), (E_["dragon"], .7, [38, 37, 33], .06), (E_["grew"], .55, [38, 41, 44], .06)):
    for k, x in enumerate(seq): place(music, horn(note(x), step * 1.3, g), a0 + k * step)
for t0, t1, bpm, g, pat in ((0.0, E_["everybody"], 120, .24, "x.xx"), (E_["everybody"], E_["voss"], 112, .13, "x.o."), (E_["voss"], E_["only"], 126, .2, "x.oox.o."), (E_["easy"], E_["mom"], 112, .13, "x.o."), (E_["goblins"], E_["ran"], 150, .24, "x.oox.oo"), (E_["ran"], E_["looked"], 160, .22, "xoxo"), (E_["ogre"], E_["swung"], 92, .3, "x..x"), (E_["swung"], E_["broke"] + .2, 156, .24, "xoxo"),
                            (E_["dragon"], E_["fire"], 100, .28, "x.xo"), (E_["scared"], E_["cut"], 152, .27, "x.oox.oo"), (E_["burst"] + .4, E_["nobody"], 120, .16, "x.o."), (E_["morning"], E_["end"], 112, .12, "x.o.")):
    tt0, k = t0, 0
    while tt0 < t1:
        c = pat[k % len(pat)]
        if c != ".": taiko(tt0, g if c == "x" else g * .6, c == "o")
        k += 1; tt0 += 30 / bpm
for t0, t1 in ((E_["once"] - .5, E_["once"] + .3), (E_["ask"], E_["mom"]), (E_["goblins"] - .2, E_["thousands"]), (E_["eyes"] - .8, E_["eyes"]), (E_["never"], E_["dragon"]), (E_["champs"], E_["fire"]), (E_["jump"] - .6, E_["cut"] + .1), (E_["c1"], E_["c4"])):
    n = int(max(.2, t1 - t0) * SR); tt = np.linspace(0, 1, n)
    place(music, (lp(rng.standard_normal(n), 3500) * tt ** 3 * .08 + np.sin(2 * np.pi * np.cumsum(180 + 620 * tt ** 2) / SR) * tt ** 2 * .04).astype(np.float32), t0)
for k in (E_["broke"], E_["eyes"], E_["fire"], E_["cut"], E_["burst"]):
    i = int((k - 0.14) * SR); music[i:i + int(0.14 * SR)] *= np.linspace(1, 0.05, int(0.14 * SR))
_tt = np.arange(N) / SR                                       # silent beats: after the scream, after the club breaks, "Level zero", the zero on the chest
music *= np.interp(_tt, [0, E_["broke"] + .3, E_["broke"] + .7, E_["ground"], E_["ground"] + .2, E_["zero"] - .2, E_["zero"], E_["scared"] - .05, E_["scared"] + .1, E_["c4"] - .1, E_["c4"] + .05, E_["burst"] - .05, E_["burst"], DUR], [1, 1, .25, .25, 1, 1, .1, .1, 1, 1, .1, .1, 1, 1]).astype(np.float32)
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
def sparkle_up(t0, g=.2, ln=.8):
    for k, f in enumerate((1046, 1318, 1568, 2093, 2637)):
        n = int(.6 * SR); tt = np.arange(n) / SR; place(sfx, np.sin(2 * np.pi * f * tt) * np.exp(-tt * 7) * np.minimum(1, tt / .003) * g * .3, t0 + k * ln / 6)
def number_down(t0, ln, g=.05):
    k, x = 0, t0
    while x < t0 + ln:
        n = int(.09 * SR); tt = np.arange(n) / SR; f = 1500 * 2 ** (-1.7 * (x - t0) / ln); place(sfx, np.sin(2 * np.pi * f * tt) * np.exp(-tt * 40) * np.minimum(1, tt / .002) * g, x); x += .05; k += 1
def sweepbroom(t0, g=.12, ln=.34):
    n = int(ln * SR); u = np.linspace(0, 1, n); place(sfx, bp(rng.standard_normal(n), 1800, 6500) * np.sin(np.pi * u) ** 1.4 * g, t0)
def squeal(t0, ln=.7, g=.16):
    n = int(ln * SR); u = np.linspace(0, 1, n); f = 620 + 520 * np.sin(np.pi * u) + 40 * np.sin(2 * np.pi * 22 * u * ln)
    place(sfx, lp(np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * .6 + bp(rng.standard_normal(n), 900, 3000) * .35, 3200) * np.sin(np.pi * np.clip(u * 1.1, 0, 1)) ** .5 * g, t0)
def slam(t0, g=.7):
    place(sfx, boom(g, 105, 30, 1.6), t0); place(sfx, noise_burst(.35, 300, 8, g * .6), t0)
# 1. the club breaks on his head; the town and its numbers
wood_crash(sfx, .06, .75); slam(.05, .8); clatter(sfx, .15, 22, .28, .22); frost(.05, .14); roar(sfx, E_["level0"], .8, .16, 170, 120); ting(sfx, E_["level0"], .08)
birds(E_["everybody"], 4, .02); wind(0, E_["goblins"], .035); crowd(sfx, E_["everybody"], 1.6, .08)
for k in range(6): pop(E_["everybody"] + .1 + k * .12, .05)
sparkle_up(E_["ten"], .2); creak(sfx, E_["ten"] + .3, .06); place(sfx, sweep(500, 760, .4, .05), E_["ten"] + .7); thump(E_["hundred"] + .45, .5); whoosh(sfx, E_["leap"] + .05, .28); wind(E_["leap"], 1.3, .12)
thump(E_["voss"], .6); sparkle_up(E_["nine"], .3); clang(sfx, E_["nine"], .06); lightning_hit(E_["once"] + .1, .35); whoosh(sfx, E_["once"] + .45, .25); slam(E_["once"] + .62, 1.0); rumble(sfx, E_["once"], 1.6, .3); place(sfx, sweep(300, 130, .9, .09), E_["left"] + .1); wind(E_["left"], 1.1, .08)
for x in np.arange(E_["only"] + .1, E_["rule"] - .2, .42): sweepbroom(x, .1)
place(sfx, noise_burst(.25, 500, 9, .12), E_["rule"]); clatter(sfx, E_["rule"] + .2, 6, .2, .06); laughs(E_["joke"], 1.5, .22)
magic(E_["easy"], .05, 300, 1500, 1.1); shimmer(E_["easy"], 2.2, .35, 40); steps(sfx, E_["kneel"], E_["kneel"] + .5, .22, .2); magic(E_["ask"], .07, 260, 1900, 1.0); sparkle_up(E_["ask"] + .5, .32); shimmer(E_["ask"] + .4, 1.2, .3, 26)
fire(sfx, E_["mom"], E_["so"] - E_["mom"], .06); shimmer(E_["mom"], .9, .12, 10); sweepbroom(E_["so"] + .5, .12)
# 2. the goblins
rumble(sfx, E_["goblins"], E_["ran"] - E_["goblins"], .26); steps(sfx, E_["goblins"], E_["ran"], .07, .3); crowd(sfx, E_["goblins"], 3.4, .3)
for k in range(9): squeal(E_["goblins"] + .15 + k * .31, .4, .05)
whoosh(sfx, E_["knock"] + .35, .35); slam(E_["knock"] + .5, 1.0); clang(sfx, E_["knock"] + .5, .14)
for k in range(12): squeal(E_["clouds"] + k * .06, .7, .035)
steps(sfx, E_["ran"], E_["looked"], .13, .34); squeal(E_["ran"] + .1, .5, .08); pop(E_["looked"] + .3, .1); squeal(E_["screamed"] + .02, .75, .22); steps(sfx, E_["away"], E_["weird"] + .3, .1, .3); squeal(E_["away"], .6, .08); sweepbroom(E_["weird"] + .5, .08)
# 3. the frost ogre
slam(E_["ogre"], .7); slam(E_["ogre"] + .55, .8); roar(sfx, E_["ogre"] + .3, 1.3, .35, 150, 70); wind(E_["ogre"], E_["ground"] - E_["ogre"], .09)
for k, d in (("river", 1.1), ("army", 1.0), ("fvoss", .9)): frost(E_[k] + .1, .3); cracks(sfx, E_[k] + .1, E_[k] + d, 34, .5); ting(sfx, E_[k] + .3, .06)
heart(E_["swung"], .4); roar(sfx, E_["swung"] + .1, 1.0, .3, 170, 90); whoosh(sfx, E_["broke"] - .05, .4); slam(E_["broke"] + .28, .9); wood_crash(sfx, E_["broke"] + .28, .8); shatter(sfx, E_["broke"] + .28, .45); clatter(sfx, E_["broke"] + .4, 24, .3, .2); pop(E_["onme"], .07)
for k in range(3): clatter(sfx, E_["onme"] + .1 + k * .35, 2, .05, .14)
# 4. the dragon under the well
rumble(sfx, E_["ground"], E_["never"] - E_["ground"], .5); cracks(sfx, E_["ground"], E_["ground"] + 1.4, 60, .8); wood_crash(sfx, E_["ground"] + .5, .5); bell(sfx, E_["ground"] + .75, .08); place(sfx, sweep(700, 90, 1.2, .07), E_["ground"] + .8); place(sfx, boom(.9, 55, 26, 2.2), E_["eyes"] + .2); wind(E_["eyes"], 2, .07)
roar(sfx, E_["v1"] - .25, .8, .16, 90, 60); rumble(sfx, E_["v1"], 2.6, .22); slam(E_["dragon"], .9); roar(sfx, E_["dragon"] + .1, 1.7, .55, 200, 65); flap(E_["dragon"] + .2, 1.6, 3, .3)
number_down(E_["falling"], 1.2, .06); shimmer(E_["falling"], 2, .3, 36)
for k in ("five", "fifty"): number_down(E_[k], .7, .08); place(sfx, boom(.35, 60, 30, 1.0), E_[k] + .5)
place(sfx, sweep(420, 140, .7, .07), E_["lift"]); slam(E_["lift"] + .95, .7); clang(sfx, E_["lift"] + .95, .12)
for k in range(4): thump(E_["champs"] + .3 + k * .32, .6); clang(sfx, E_["champs"] + .3 + k * .32, .05)
roar(sfx, E_["grew"] + .2, 1.7, .5, 150, 50); rumble(sfx, E_["grew"], 2.0, .45)
fireball(sfx, E_["fire"], .6); roar(sfx, E_["fire"], 1.8, .35, 180, 80); fire(sfx, E_["fire"], E_["smoke"] - E_["fire"] + .4, .9); rumble(sfx, E_["fire"], 2.0, .4); hiss(sfx, E_["smoke"], 1.8, .06); fire(sfx, E_["smoke"], E_["scared"] - E_["smoke"], .1); sweepbroom(E_["broom"] + .35, .16); sweepbroom(E_["broom"] + .75, .12)
rumble(sfx, E_["burn"], 1.4, .22); heart(E_["understood"], .3); heart(E_["understood"] + 1.0, .3); shimmer(E_["owed"], 1.8, .3, 34); magic(E_["didnt"], .05, 300, 1400, 1.2); bell(sfx, E_["zero"] + .75, .12); rumble(sfx, E_["zero"], .8, .12); slam(E_["scared"] + .05, .5); roar(sfx, E_["scared"] + .1, 1.0, .22, 240, 130)
# 5. the fight
blade(E_["rusty"], .2, .8); steps(sfx, E_["tail"], E_["jump"], .125, .5); whoosh(sfx, E_["wings"], .2); flap(E_["wings"], .8, 4, .24); roar(sfx, E_["tail"] + .2, 1.2, .24); whoosh(sfx, E_["jump"] + .15, .35); wind(E_["jump"], 1.2, .14)
cut(E_["cut"] + .02, .6); lightning_hit(E_["cut"] + .05, .7); cracks(sfx, E_["through"], E_["c1"], 60, .7); roar(sfx, E_["through"] + .1, 1.2, .3, 260, 80)
number_down(E_["c1"], E_["c4"] - E_["c1"], .10); thump(E_["c2"], .5); thump(E_["c3"], .6); ting(sfx, E_["c4"] + .05, .14); heart(E_["c4"] + .3, .3)
slam(E_["burst"], 1.1); shatter(sfx, E_["burst"], .6); shimmer(E_["burst"], 5.5, .6, 170); sparkle_up(E_["burst"] + .2, .3); cheer(sfx, E_["rain"] + .3, 2.0, .16); whoosh(sfx, E_["burst"] + .1, .3)
# 6. no more levels
for k in range(5): pop(E_["nobody"] + .2 + k * .14, .06)
bell(sfx, E_["baker"] + .1, .07); crowd(sfx, E_["nobody"], 4.6, .06); birds(E_["nobody"], DUR - E_["nobody"] - 1, .028); wind(E_["nobody"], DUR - E_["nobody"] - .1, .03)
sweepbroom(E_["morning"] + .2, .12); steps(sfx, E_["morning"] + .3, E_["morning"] + 1.1, .28, .2); thump(E_["teach"] + .1, .25); pop(E_["teach"] + .7, .08); ting(sfx, E_["gave"] + .15, .06); sweepbroom(E_["gave"] + .75, .18); sweepbroom(E_["gave"] + 1.1, .16); laughs(E_["gave"] + .9, 1.3, .1); bell(sfx, E_["end"], .08); shimmer(E_["end"], 1.0, .2, 14)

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

