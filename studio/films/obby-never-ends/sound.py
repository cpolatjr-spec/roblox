"""Timeline + soundtrack for "The Obby That Never Ends" (film-specific).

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
SEQ = [("P", 0.4, 0), ("L", 1, 0.45), ("L", 2, 0.35), ("L", 3, 0.6), ("L", 4, 0.3), ("L", 5, 0.3), ("L", 6, 0.35), ("L", 7, 0.25), ("L", 8, 0.4), ("L", 9, 0.3), ("L", 10, 0.5), ("L", 11, 0.3), ("L", 12, 0.3), ("L", 13, 0.25), ("L", 14, 0.35), ("L", 15, 0.3), ("L", 16, 0.4), ("L", 17, 0.6), ("L", 18, 0.3), ("L", 19, 0.2), ("L", 20, 0.2), ("L", 21, 0.25), ("L", 22, 0.2), ("L", 23, 0.35), ("L", 24, 0.6), ("L", 25, 0.3), ("L", 26, 0.3), ("L", 27, 0.3), ("L", 28, 0.2), ("L", 29, 0.3), ("L", 30, 0.6), ("L", 31, 0.35), ("L", 32, 0.45), ("L", 33, 0.35), ("L", 34, 0.4), ("L", 35, 0.3), ("L", 36, 0.35), ("L", 37, 0.3), ("L", 38, 0.25), ("L", 39, 0.2), ("L", 40, 0.2), ("L", 41, 0.25), ("L", 42, 0.3), ("L", 43, 0.35), ("L", 44, 0.3), ("L", 45, 0.35), ("L", 46, 0.3), ("L", 47, 0.35), ("L", 48, 0.4), ("L", 49, 0.4), ("L", 50, 0.6), ("L", 51, 1.0), ("B", "card", 0), ("P", 3.0, 0)]

R_, Y_, C_, G_, P_, O_ = "#ff4a3d", "#ffd23f", "#7fe9ff", "#4dff7a", "#d59bff", "#ff9a3c"
COLORS = {1: {"obby": G_, "million": Y_, "checkpoints": G_, "never": R_, "respawn": R_}, 2: {"server": C_, "invite": C_, "nobody": R_}, 3: {"sky": C_},
          4: {"glowing": G_, "green": G_, "clouds": C_}, 5: {"rainbow": P_, "snake": P_, "stars": Y_}, 6: {"lava": O_, "waterfalls": O_, "coins": Y_, "golden": Y_, "flag": Y_},
          7: {"checkered": P_, "top": P_, "hat": P_, "checkpoint": G_, "flag": G_}, 8: {"checkpoint": G_, "keeper": G_, "everything": Y_},
          9: {"blue": C_, "hoodie": C_, "trust": R_, "nobody": R_}, 10: {"pip": C_, "three": Y_, "days": Y_}, 11: {"red": R_, "lasers": R_, "void": P_},
          12: {"jump": G_, "duck": Y_}, 13: {"pip": C_, "shoelace": Y_, "slipped": R_}, 14: {"hood": C_, "laser": R_, "inch": R_},
          15: {"ding": Y_, "checkpoint": G_, "gold": Y_, "confetti": Y_}, 16: {"wonderful": G_, "heroes": G_}, 17: {"weird": R_, "brighter": Y_, "paler": C_},
          18: {"glass": C_, "orange": O_, "lava": O_}, 19: {"cracked": R_, "vanished": R_}, 20: {"stop": R_}, 21: {"crack": R_, "glass": C_, "lava": O_},
          22: {"disappeared": R_, "fell": R_}, 23: {"pip": C_, "wrist": Y_, "even": G_}, 24: {"ding": Y_, "two": G_, "confetti": Y_, "paler": C_, "drained": R_},
          25: {"thunderstorm": P_}, 26: {"golden": Y_, "hammers": Y_, "lightning": C_}, 27: {"smashed": R_, "shook": R_},
          28: {"three": Y_, "two": Y_, "one": Y_, "go": G_}, 29: {"slid": G_, "jumped": G_, "third": R_, "coin": Y_}, 30: {"lightning": C_},
          31: {"didnt": R_, "inside": P_}, 32: {"cage": R_}, 33: {"dozens": Y_, "players": Y_, "frozen": C_, "glowing": C_, "statues": C_, "fallen": R_},
          34: {"feeding": R_, "piece": R_}, 35: {"keeper": G_, "smiling": R_}, 36: {"clever": Y_, "fuel": R_}, 37: {"split": R_, "tall": R_, "thin": R_, "hundred": Y_, "flags": G_},
          38: {"cane": R_, "falling": R_, "apart": R_}, 39: {"top": Y_, "run": G_}, 40: {"tower": P_, "crumbled": R_}, 41: {"crooked": R_, "fingers": R_},
          42: {"golden": Y_, "flag": Y_, "pulled": G_, "straight": G_}, 43: {"master": Y_, "flag": Y_}, 44: {"burst": Y_, "open": Y_},
          45: {"hundreds": Y_, "fireworks": O_, "colors": P_, "laughing": G_, "cheering": G_}, 46: {"shrank": R_, "tiny": Y_, "paper": Y_, "flag": Y_},
          47: {"collapsed": R_, "glowing": C_, "parachute": C_}, 48: {"pip": C_, "color": P_, "grinning": G_}, 49: {"bedroom": C_, "screen": C_},
          50: {"victory": Y_}, 51: {"gone": R_, "forever": G_}}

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
EV = {"click": W(3, "clicked"), "floor": W(3, "floor"), "sky": W(3, "sky"), "land": W(4, "landed"), "clouds": W(4, "floating"), "course": L0(5), "upup": W(5, "twisting"),
      "stars": W(5, "stars"), "lavaF": L0(6), "coins": W(6, "coins"), "flagG": W(6, "golden"), "pop": W(7, "popped"), "welcome": L0(8), "pipW": L0(9), "trust": W(9, "dont"),
      "pipName": L0(10), "lasers": L0(11), "void": W(11, "black"), "timed": L0(12), "j1": W(12, "jump", 0), "duck": W(12, "duck"), "j2": W(12, "jump", 1),
      "pipGo": L0(13), "slip": W(13, "slipped"), "edge": W(13, "edge"), "dove": W(14, "dove"), "grab": W(14, "grabbed"), "yank": W(14, "yanked"), "slice": W(14, "sliced"),
      "ding1": W(15, "ding"), "conf1": W(15, "gold"), "wonder": L0(16), "weird": L0(17), "touch1": W(17, "touched"), "bright": W(17, "brighter"), "pale1": W(17, "paler"),
      "stage2": L0(18), "landG": L0(19), "cracked": W(19, "cracked"), "vanish": W(19, "vanished"), "nostop": L0(20), "ran": W(21, "ran"),
      "cA": W(21, "crack", 0), "cB": W(21, "crack", 1), "cC": W(21, "crack", 2), "glassX": W(21, "exploding"), "spit": W(21, "spitting"),
      "lastJ": W(22, "last"), "gone": W(22, "disappeared"), "fell": W(22, "fell"), "catch": W(23, "threw"), "caught": W(23, "caught"), "even": W(23, "we"),
      "ding2": W(24, "ding"), "conf2": W(24, "more"), "pale2": W(24, "skin"), "drain": W(24, "drained"),
      "storm": L0(25), "hammers": L0(26), "boltA": W(26, "lightning"), "smash": W(27, "smashed"), "shook": W(27, "shook"),
      "count": L0(28), "three": W(28, "three"), "two": W(28, "two"), "one": W(28, "one"), "go": W(28, "go"),
      "slid": W(29, "slid"), "jumped": W(29, "jumped"), "third": W(29, "third"), "missed": W(29, "missed"), "boltB": W(30, "lightning"),
      "lastCP": L0(31), "looked": W(31, "looked"), "cage": W(32, "cage"), "statues": L0(33), "everyP": W(33, "every"), "feed": L0(34), "feeding": W(34, "feeding"),
      "behind": L0(35), "stopS": W(35, "stopped"), "clever": L0(36), "fuel": W(36, "best"), "split": W(37, "split"), "stretch": W(37, "stretched"), "flagsB": W(37, "hundred"),
      "swing": W(38, "swung"), "apart": W(38, "falling"), "scream": L0(39), "tower": L0(40), "crumble": W(40, "crumbled"), "reach": L0(41), "grabH": W(41, "grabbing"),
      "jumpF": W(42, "jumped"), "wrap": W(42, "wrapped"), "pull": W(42, "pulled"), "no": L0(43), "burst": W(44, "burst"), "shot": W(45, "shot"), "fw": W(45, "fireworks"),
      "colors": W(45, "colors"), "shrink": W(46, "shrank", 0), "shrink2": W(46, "shrank", 1), "paper": W(46, "paper"), "blow": W(46, "blowing"),
      "collapse": W(47, "collapsed"), "chute": W(47, "every"), "pipF": L0(48), "grin": W(48, "grinning"), "room": L0(49), "screen": W(49, "screen"), "victory": L0(50),
      "invite": L0(51), "goneI": W(51, "gone"), "forever": W(51, "forever"), "end": L1(51) + 1.0}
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


music = np.zeros(N, np.float32)
sfx = np.zeros(N, np.float32)
E_ = beats
# ---------------- score ----------------
HOOK = [45, 52, 57, 60, 64]; WONDER, WONDER2 = [41, 53, 57, 60, 65, 69], [43, 55, 59, 62, 67, 71]
PLAY = [48, 55, 60, 64, 67]; ACT1, ACT2 = [38, 45, 50, 53, 57, 62], [41, 48, 53, 57, 60, 65]
MYST, MYST2 = [39, 51, 55, 58, 62], [40, 52, 56, 59, 64]; TENSE = [38, 45, 50, 53]; SAD = [34, 46, 49, 53, 58]
VILL, VILL2 = [37, 44, 49, 52, 55], [36, 43, 48, 51, 54]; RUN = [40, 47, 52, 55, 59]
HERO, HERO2, HERO3 = [36, 48, 55, 60, 64, 67], [41, 53, 57, 60, 65, 69], [43, 55, 59, 62, 67, 71]; HOME = [48, 55, 60, 64, 69]
cues = [(0, E_["floor"], HOOK, .07, 1300), (E_["land"], E_["coins"], WONDER, .08, 1800), (E_["coins"], E_["pop"], WONDER2, .08, 2000),
        (E_["pop"], E_["lasers"], PLAY, .07, 1600), (E_["lasers"], E_["ding1"], ACT1, .1, 1600), (E_["ding1"], E_["touch1"], WONDER, .07, 1500),
        (E_["touch1"], E_["stage2"], MYST, .08, 1300), (E_["stage2"], E_["ding2"], ACT2, .1, 1700), (E_["ding2"], E_["storm"], MYST2, .08, 1300),
        (E_["storm"], E_["go"], TENSE, .1, 900), (E_["go"], E_["lastCP"], ACT1, .11, 1800), (E_["lastCP"], E_["cage"], MYST, .08, 1400),
        (E_["cage"], E_["clever"], SAD, .09, 1000), (E_["clever"], E_["apart"], VILL, .1, 800), (E_["apart"], E_["tower"], VILL2, .11, 900),
        (E_["tower"], E_["pull"], RUN, .11, 1800), (E_["pull"], E_["burst"], HERO, .1, 2400), (E_["burst"], E_["collapse"], HERO2, .11, 2600),
        (E_["collapse"], E_["room"], HERO3, .1, 2400), (E_["room"], E_["end"] + 1, HOME, .09, 2200)]
for t0, t1, ns, amp, cut in cues:
    place(music, pad(ns, max(0.5, t1 - t0), amp, cut), t0)
def plink(f, g):
    n = int(1.4 * SR); tt = np.arange(n) / SR; e = np.exp(-tt * 3.6) * np.minimum(1, np.arange(n) / (0.004 * SR))
    sq = np.sign(np.sin(2 * np.pi * f * tt)) * 0.25 + np.sin(2 * np.pi * f * tt)          # a little game-like square in the tone
    return (lp(sq, 5000) * e * g).astype(np.float32)
for a0, a1, arp, step, g in ((0.3, E_["floor"] - .2, [69, 72, 76, 81, 76, 72, 74, 77], 0.3, .035), (E_["land"] + .4, E_["pop"] - .2, [72, 76, 79, 84, 79, 76, 77, 81], 0.26, .04),
                             (E_["pop"] + .3, E_["lasers"] - .2, [72, 79, 76, 84, 79, 76], 0.24, .03), (E_["lasers"], E_["ding1"], [74, 77, 81, 86, 81, 77], 0.18, .03),
                             (E_["stage2"], E_["ding2"], [77, 81, 84, 89, 84, 81], 0.18, .03), (E_["go"], E_["lastCP"], [74, 77, 81, 86], 0.16, .03),
                             (E_["tower"], E_["pull"], [76, 79, 83, 88, 83, 79], 0.15, .035), (E_["burst"], E_["collapse"], [72, 76, 79, 84, 88, 84, 79, 76], 0.15, .045),
                             (E_["victory"], E_["end"], [72, 76, 79, 84, 79, 76, 77, 81], 0.22, .04)):
    tt0, k = a0, 0
    while tt0 < a1:
        place(music, plink(note(arp[k % len(arp)]), g), tt0); k += 1; tt0 += step
for t0, t1, bpm, g in ((E_["land"] + .5, E_["pop"], 100, .06), (E_["lasers"], E_["ding1"], 140, .11), (E_["stage2"], E_["ding2"], 138, .11),
                       (E_["hammers"], E_["count"], 110, .09), (E_["go"], E_["lastCP"], 148, .12), (E_["clever"], E_["apart"], 76, .09),
                       (E_["tower"], E_["pull"], 152, .12), (E_["burst"], E_["collapse"], 128, .11)):
    tt0 = t0
    while tt0 < t1:
        place(music, boom(g, 60, 40, 0.6), tt0); tt0 += 60 / bpm
for t0, t1 in ((E_["click"] - 1.2, E_["floor"]), (E_["timed"], E_["j1"]), (E_["lastJ"] - 1.5, E_["gone"]), (E_["count"], E_["go"]), (E_["fuel"], E_["split"]),
               (E_["jumpF"] - 1.2, E_["pull"]), (E_["no"], E_["burst"])):
    n = int(max(.2, t1 - t0) * SR); tt = np.linspace(0, 1, n)
    place(music, (lp(rng.standard_normal(n), 3500) * tt ** 3 * .08 + np.sin(2 * np.pi * np.cumsum(180 + 620 * tt ** 2) / SR) * tt ** 2 * .04).astype(np.float32), t0)
for k in (E_["floor"], E_["gone"], E_["go"], E_["split"], E_["pull"], E_["burst"]):
    i = int((k - 0.1) * SR); music[i:i + int(0.1 * SR)] *= np.linspace(1, 0.05, int(0.1 * SR))
_tt = np.arange(N) / SR
music *= np.interp(_tt, [0, E_["floor"], E_["floor"] + .1, E_["land"], E_["land"] + .3, E_["cage"], E_["cage"] + 2, E_["clever"], DUR],
                   [1, 1, .4, .4, 1, 1, .7, 1, 1]).astype(np.float32)
i = int(E_["end"] * SR); music[i:] *= np.linspace(1, 0, N - i).clip(0, 1)
music = reverb(music, 2.8, 0.35)

# ---------------- sound effects ----------------
def wash(t0, ln, a, b, g):
    m = int(ln * SR); u = np.linspace(0, 1, m)
    place(sfx, bp(rng.standard_normal(m), a, b) * np.clip(u * 4, 0, 1) * np.clip((1 - u) * 4, 0, 1) * g, t0)
def wind(t0, ln, g):
    m = int(ln * SR); u = np.linspace(0, 1, m)
    x = bp(rng.standard_normal(m), 200, 1800) * (0.6 + 0.4 * lp(rng.standard_normal(m), 2) * 10).clip(0.2, 1.4)
    place(sfx, x * np.clip(u * 3, 0, 1) * np.clip((1 - u) * 3, 0, 1) * g, t0)
def coin(t0, g=.05):
    for k, f in enumerate((1976, 2637)):
        m = int(.25 * SR); u = np.arange(m) / SR
        place(sfx, np.sign(np.sin(2 * np.pi * f * u)) * np.exp(-u * 14) * np.minimum(1, np.arange(m) / (0.003 * SR)) * g, t0 + k * .07)
def popc(t0, g=.15):
    place(sfx, noise_burst(.08, 600, 10, g), t0); place(sfx, sweep(300, 1200, .15, g * .3), t0)
def thunder(t0, g=.6):
    place(sfx, noise_burst(.25, 1500, 5, g * .7), t0); place(sfx, boom(g, 55, 25, 2.6), t0 + .05); rumble(sfx, t0 + .1, 3.0, g * .5, 35)
def firework(t0, g=.12):
    place(sfx, sweep(900, 2400, .5, g * .15), t0); place(sfx, noise_burst(.4, 300, 6, g), t0 + .5); tinkles(sfx, t0 + .55, 12, .4, g * 4)
def laser_hum(t0, ln, g):
    m = int(ln * SR); u = np.arange(m) / SR
    x = np.sin(2 * np.pi * 110 * u) * .5 + np.sign(np.sin(2 * np.pi * 220 * u)) * .2
    place(sfx, lp(x, 900) * (0.6 + 0.4 * np.sin(2 * np.pi * 2.2 * u)) * np.clip(u * 2, 0, 1) * np.clip((ln - u) * 2, 0, 1) * g, t0)
# 1-4: the invite, the click, the floor drops, the fall, landing
wind(0, E_["click"] - .2, .03); place(sfx, sweep(500, 900, .5, .015), 0.4)
place(sfx, noise_burst(.03, 2000, 14, .25), E_["click"])                                     # mouse click
cracks(sfx, E_["floor"] - .1, E_["floor"] + .5, 20, .5); place(sfx, boom(.5, 70, 30, 1.4), E_["floor"]); wood_crash(sfx, E_["floor"] + .2, .2)
wind(E_["floor"] + .3, E_["land"] - E_["floor"] - .2, .22); whoosh(sfx, E_["sky"], .14)
place(sfx, boom(.7, 80, 35, 1.4), E_["land"] + .3); ting(sfx, E_["land"] + .35, .06)
# 5-6: the sky course: wind, lava falls, coins, the golden flag
wind(E_["clouds"], E_["pop"] - E_["clouds"], .05)
fire(sfx, E_["lavaF"], E_["coins"] - E_["lavaF"] + .5, .12)
for k in range(6): coin(E_["coins"] + .2 + k * .32, .03)
tinkles(sfx, E_["flagG"], 30, .6, .6); place(sfx, sweep(800, 1600, 1.0, .02), E_["flagG"])
# 7-8: the Keeper pops out
popc(E_["pop"], .25); tinkles(sfx, E_["pop"] + .05, 50, .4, .9); place(sfx, noise_burst(.3, 1500, 6, .12), E_["pop"])
whoosh(sfx, E_["welcome"] + 1.5, .06)
# 11-14: the laser bridge
laser_hum(E_["lasers"], E_["ding1"] - E_["lasers"], .05)
for k in range(10): zap(sfx, E_["lasers"] + .2 + k * .55, .03)
for k in ("j1", "j2"): whoosh(sfx, E_[k], .14)
whoosh(sfx, E_["duck"], .1); zap(sfx, E_["duck"] + .05, .06)
steps(sfx, E_["pipGo"], E_["edge"], .2, .12); whoosh(sfx, E_["slip"], .14); place(sfx, noise_burst(.12, 400, 8, .2), E_["slip"])
whoosh(sfx, E_["dove"], .16); place(sfx, boom(.3, 70, 40, .5), E_["dove"] + .4); place(sfx, noise_burst(.1, 600, 9, .25), E_["grab"])
whoosh(sfx, E_["yank"] + .2, .16); zap(sfx, E_["slice"], .12); place(sfx, sweep(2000, 400, .4, .04), E_["slice"])
# 15-17: checkpoint 1, confetti, the touch, Pip turns pale
bell(sfx, E_["ding1"], .14); popc(E_["conf1"], .2); tinkles(sfx, E_["conf1"], 60, .6, .8); cheer(sfx, E_["ding1"] + .2, 1.6, .08)
tinkles(sfx, E_["touch1"], 30, .5, .6); place(sfx, sweep(1600, 300, 1.4, .03), E_["pale1"] - .3)
# 18-24: lava and glass
fire(sfx, E_["stage2"], E_["ding2"] - E_["stage2"], .1); bubbles(sfx, E_["stage2"], E_["ding2"] - E_["stage2"], 90, .04)
place(sfx, noise_burst(.1, 400, 9, .2), E_["landG"])
cracks(sfx, E_["cracked"] - .25, E_["cracked"] + .15, 18, .5); shatter(sfx, E_["vanish"], .6)
for k in ("cA", "cB", "cC"): cracks(sfx, E_[k] - .05, E_[k] + .2, 10, .4); place(sfx, noise_burst(.08, 500, 10, .12), E_[k])
shatter(sfx, E_["glassX"], .5); fireball(sfx, E_["spit"], .25); whoosh(sfx, E_["lastJ"], .14)
shatter(sfx, E_["gone"], .7); wind(E_["fell"], 1.2, .18); place(sfx, noise_burst(.12, 500, 9, .25), E_["caught"])
bell(sfx, E_["ding2"], .14); popc(E_["conf2"], .2); tinkles(sfx, E_["conf2"], 60, .6, .8); place(sfx, sweep(1600, 300, 1.4, .03), E_["drain"])
# 25-30: the storm
m = int((E_["lastCP"] - E_["storm"]) * SR); u = np.linspace(0, 1, m)
place(sfx, hp(rng.standard_normal(m), 2500) * np.clip(u * 8, 0, 1) * np.clip((1 - u) * 8, 0, 1) * .05, E_["storm"])   # rain
wind(E_["storm"], E_["lastCP"] - E_["storm"], .1)
for k, t0 in enumerate(np.arange(E_["hammers"], E_["lastCP"] - .5, 1.3)): whoosh(sfx, t0 + .3, .07)
thunder(E_["boltA"], .6); thunder(E_["boltB"] + .1, .7); thunder(E_["storm"] + .5, .3)
place(sfx, boom(.9, 60, 25, 1.8), E_["smash"]); clang(sfx, E_["smash"], .25); clatter(sfx, E_["smash"] + .1, 14, .3, .2)
for k in ("three", "two", "one"): place(sfx, plink(note(76), .08), E_[k])
place(sfx, plink(note(88), .1), E_["go"]); steps(sfx, E_["go"], E_["boltB"], .19, .12)
whoosh(sfx, E_["slid"], .16); place(sfx, noise_burst(.4, 300, 5, .08), E_["slid"]); whoosh(sfx, E_["jumped"], .16)
whoosh(sfx, E_["missed"], .25); clang(sfx, E_["missed"] + .15, .15)
# 31-34: the last flag is a cage
tinkles(sfx, E_["looked"], 25, .6, .5); whoosh(sfx, E_["cage"] - .3, .18); clang(sfx, E_["cage"], .3); place(sfx, boom(.5, 60, 30, 1.6), E_["cage"])
whisper(sfx, E_["statues"], E_["feed"] - E_["statues"], .05); place(sfx, sweep(400, 1200, 2.0, .02), E_["feeding"] - 1.5)
# 35-37: the Keeper's true form
place(sfx, sweep(900, 200, 1.0, .03), E_["stopS"]); rumble(sfx, E_["clever"], E_["split"] - E_["clever"], .12, 40)
place(sfx, noise_burst(.5, 900, 4, .35), E_["split"]); place(sfx, boom(.6, 70, 30, 1.4), E_["split"])
creak(sfx, E_["stretch"], .1); creak(sfx, E_["stretch"] + .5, .1); place(sfx, sweep(120, 500, 1.4, .05), E_["stretch"])
for k in range(8): whoosh(sfx, E_["flagsB"] + k * .12, .05)
whoosh(sfx, E_["swing"], .25)
# 38-39: the course falls apart
rumble(sfx, E_["apart"], E_["tower"] - E_["apart"] + 1.5, .55, 35); place(sfx, boom(.9, 60, 25, 2.0), E_["apart"])
for k in range(8): wood_crash(sfx, E_["apart"] + k * .4 + rng.uniform(0, .2), .25)
# 40-43: up the tower
steps(sfx, E_["tower"], E_["jumpF"], .17, .13)
for k in range(14): cracks(sfx, E_["crumble"] + k * .5, E_["crumble"] + k * .5 + .25, 5, .35)
whoosh(sfx, E_["jumpF"], .2); clang(sfx, E_["wrap"], .2)
ting(sfx, E_["pull"], .14); place(sfx, boom(.6, 80, 35, 1.6), E_["pull"] + .1); place(sfx, sweep(300, 1800, 1.0, .05), E_["pull"])
# 44-46: every cage bursts, fireworks, the Keeper shrinks
shatter(sfx, E_["burst"], 1.2); place(sfx, boom(.9, 70, 28, 2.0), E_["burst"])
for k in range(26): firework(E_["burst"] + .3 + rng.uniform(0, E_["collapse"] - E_["burst"] - 1), rng.uniform(.06, .12))
cheer(sfx, E_["burst"] + .4, E_["collapse"] - E_["burst"], .2)
place(sfx, sweep(1400, 200, 2.0, .05), E_["shrink"]); place(sfx, sweep(900, 150, 1.0, .03), E_["shrink2"])
popc(E_["paper"], .12); whoosh(sfx, E_["blow"], .1)
# 47-48: the obby collapses, parachutes
rumble(sfx, E_["collapse"], 3.5, .4, 35)
for k in range(6): wood_crash(sfx, E_["collapse"] + k * .5, .18)
for k in range(5): place(sfx, noise_burst(.25, 300, 6, .1), E_["chute"] + k * .25)
wind(E_["chute"], E_["room"] - E_["chute"], .06); cheer(sfx, E_["pipF"], 2.5, .07)
# 49-51: back in the bedroom
place(sfx, boom(.6, 70, 35, 1.0), E_["room"] + .6); place(sfx, noise_burst(.12, 400, 9, .2), E_["room"] + .6)
place(sfx, noise_burst(.15, 300, 8, .15), E_["room"] + .8); popc(E_["victory"], .1); tinkles(sfx, E_["victory"], 40, .8, .6)
place(sfx, sweep(1200, 600, .6, .02), E_["goneI"])

voice = np.zeros(N, np.float32)
for i, ln in lines.items():
    v_ = load(f"{FD}/voice/l{i}.wav"); fz = min(len(v_) // 4, int(0.006 * SR)); v_[:fz] *= np.linspace(0, 1, fz); v_[-fz:] *= np.linspace(1, 0, fz)
    place(voice, v_, ln["from"])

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
