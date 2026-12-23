"""Timeline + soundtrack for "In This Town, We Can Never STOP".

Places the narration lines with pauses, writes timeline.js (line times, the start of every word, captions) and
renders the score + sound effects + voice mix to audio.wav.
Run: python3 films/walking-town/sound.py [master_gain_dB] [--timeline]   (aim for about -14.5 LUFS; it prints the loudness)
Without a voice take the line lengths are estimated, so shots can be planned before the voice exists.
"""
import json
import os
import subprocess
import sys

import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt, fftconvolve

FD = os.path.dirname(os.path.abspath(__file__))
VD = FD
SR = 48000
rng = np.random.default_rng(9)
TXT = [l.strip().split("|", 1)[1] for l in open(f"{FD}/script.txt") if "|" in l and not l.startswith("#")]
weight = lambda x: 0.35 + sum(c.isalpha() for c in x) * 0.11
META = {m["i"]: m for m in json.load(open(f"{FD}/lines.json"))} if os.path.exists(f"{FD}/lines.json") else {}
if len(META) < len(TXT):
    print("NO VOICE YET: estimated line lengths")
    META = {i: {"i": i, "speaker": "H", "text": x, "dur": sum(map(weight, x.split())) * 0.335 + 0.12 * x.count(".")} for i, x in enumerate(TXT, 1)}

# pause after each line (seconds)
_PAUSE = {1: .2, 2: .3, 3: .35, 4: .3, 5: .2, 6: .35, 7: .15, 8: .4, 9: .25, 10: .25, 11: .4, 12: .55, 13: .3, 14: .4, 15: .3, 16: .2, 17: .3, 18: .3, 19: .15, 20: .55, 21: .25, 22: .25, 23: .4, 24: .45, 25: .35, 26: .35, 27: .3, 28: .3, 29: .2, 30: .5, 31: .35, 32: .3,
          33: .3, 34: .4, 35: .4, 36: .35, 37: .3, 38: .3, 39: .3, 40: .25, 41: .2, 42: .25, 43: .45, 44: .75, 45: 1.0, 46: .3, 47: .3, 48: .25, 49: .5, 50: .25, 51: .3, 52: .4, 53: .3, 54: .5, 55: .4, 56: .3, 57: .25, 58: .5, 59: .4, 60: .3, 61: 1.1}
SEQ = [("P", 0.05, 0)] + [("L", i, _PAUSE.get(i, 0.2)) for i in range(1, len(TXT) + 1)]

G_, T_, R_, M_, Y_, P_ = "#ffd23f", "#7dffb0", "#ff5a4a", "#c8a0ff", "#ffb050", "#ff9ac8"      # bell gold, turtle, danger, monster, warm, funny
COLORS = {1: {"walks": T_, "giant": T_, "turtle": T_}, 2: {"pebble": T_, "step": T_, "bell": G_, "rings": G_}, 3: {"one": G_, "rule": G_, "carved": G_, "never": R_, "quiet": R_}, 4: {"never": R_, "stop": R_}, 5: {"bell": G_, "keeper": G_, "best": T_}, 6: {"mail": P_, "mailman": P_, "six": P_, "years": P_}, 7: {"desert": Y_, "snow": "#a8e0ff", "banana": G_},
  8: {"monkey": P_}, 9: {"mountain": M_, "always": R_}, 10: {"twelve": T_, "rang": G_, "bell": G_}, 11: {"stopped": R_, "answering": R_, "us": T_}, 12: {"pebble": T_, "wave": G_}, 13: {"milk": "#a8e0ff", "shaking": R_}, 14: {"no": R_, "stopped": R_, "pebble": T_}, 15: {"sand": Y_, "mountain": M_, "nothing": R_}, 16: {"bell": G_, "rope": G_}, 17: {"tooth": R_, "boat": R_},
  18: {"bitten": R_, "walking": T_}, 19: {"shadow": M_}, 20: {"mountain": M_, "closer": R_}, 21: {"pebble": T_, "running": R_, "that": M_}, 22: {"shells": M_, "eleven": M_, "dark": M_}, 23: {"towns": T_, "wearing": R_}, 24: {"shhh": M_, "quiet": M_}, 25: {"tooth": R_, "pull": G_}, 26: {"uncle": P_, "heart": P_}, 27: {"tooth": R_, "ran": T_}, 28: {"jammed": R_, "bell": G_}, 29: {"turtle": T_, "run": T_, "forty": Y_},
  30: {"overtaken": P_, "mailman": P_}, 31: {"monster": M_, "street": R_, "school": P_}, 32: {"didnt": R_}, 33: {"fell": R_, "pebble": T_, "egg": G_}, 34: {"lettuce": T_}, 35: {"stopped": R_, "ground": R_}, 36: {"hide": M_, "shell": M_, "all": R_}, 37: {"scares": R_, "hide": M_, "wears": R_, "forever": R_}, 38: {"pebble": T_}, 39: {"twelve": R_}, 40: {"bell": G_, "never": R_, "quiet": R_},
  41: {"rule": G_, "bell": G_}, 42: {"stuck": R_, "tooth": R_}, 43: {"rang": G_, "tooth": R_}, 44: {"bong": G_, "louder": G_}, 45: {"rang": G_, "back": G_}, 46: {"monster": M_, "no": R_, "quiet": R_}, 47: {"one": G_, "two": G_, "eleven": G_}, 48: {"hiding": T_, "somebody": G_}, 49: {"armor": T_, "stood": T_}, 50: {"stay": R_}, 51: {"eleven": T_, "turtles": T_}, 52: {"skinny": P_, "bald": P_}, 53: {"shells": T_},
  54: {"ran": R_}, 55: {"pebble": T_, "slept": T_, "chimneys": P_}, 56: {"ring": G_, "bell": G_, "eleven": T_}, 57: {"mailman": P_, "letter": P_, "grades": R_}, 58: {"failed": R_}, 59: {"pebble": T_, "wave": G_}, 60: {"twelve": T_, "giant": T_, "turtles": T_}, 61: {"never": R_, "stop": R_}}
_js = lambda p: json.load(open(p)) if os.path.exists(p) else {}
RAWW = _js(f"{FD}/adam-words.json")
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
        w = [weight(x) for x in words]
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
for i in sorted(lines, key=L0):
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


json_words = {i: [[("".join(ch for ch in w.lower() if ch.isalpha())), round(x, 3)] for w, x in zip(lines[i]["text"].split(), WORDS[i])] for i in lines}
with open(f"{FD}/timeline.js", "w") as f:
    f.write("// Generated by sound.py: narration line times, word start times and word captions.\n")
    f.write(f"export const DURATION = {DUR};\nexport const LINES = {json.dumps(lines)};\nexport const WORDS = {json.dumps(json_words)};\n")
    f.write(f"export const CAPTIONS = {json.dumps(caps)};\n")
if "--timeline" in sys.argv:            # only write timeline.js (quick, before the voice or the mix is ready)
    sys.exit()

# ---------------- score: a walking town in G. Ukulele, squeeze box, pizzicato and little bells over a two-step beat; low brass, organ and a hollow choir for the mountain ----------------
T_ = {"foot": W(1, "because"), "name": L0(2), "step": W(2, "and"), "bell": W(2, "our"), "rule": L0(3), "carve": W(3, "never"), "cant": L0(4), "best": L0(5), "mail": L0(6), "week": L0(7), "tue": W(7, "on", 1), "wed": W(7, "on", 2), "monkey": L0(8), "change": L0(9), "mount": W(9, "except"), "twelve": L0(10), "rang": W(10, "at"), "back": W(10, "and"), "one": L0(11), "us": W(11, "now"),
      "looks": L0(12), "check": W(12, "i"), "wave": W(12, "so"), "morn": L0(13), "milk": W(13, "and"), "nosteps": L0(14), "stopped": W(14, "pebble"), "ran": L0(15), "nothing": W(15, "but"), "still": W(15, "and"), "climb": L0(16), "tooth": L0(17), "found": W(17, "i"), "bite": L0(18), "kept": W(18, "and"), "until": W(18, "until"), "shadow": L0(19), "turn": W(19, "i"), "closer": L0(20),
      "wander": L0(21), "running": W(21, "he"), "life": W(21, "my"), "that": W(21, "from"), "rock": L0(22), "shells": W(22, "it", 1), "eleven": W(22, "eleven"), "towns": L0(23), "wearing": W(23, "it"), "shhh": L0(24), "quiet": W(24, "its"), "tie": L0(25), "scream": W(25, "and"), "pull": L0(26), "uncle": W(26, "except"), "heart": W(26, "he"), "flew": L0(27), "go": W(27, "and"), "jam": L0(28), "hit": W(28, "it"), "nosound": W(28, "we"),
      "seen": L0(29), "overtaken": L0(30), "bitoff": L0(31), "chomp": W(31, "whole") + .26, "school": W(31, "thats"), "notbad": W(31, "so"), "jumped": L0(32), "didnt": W(32, "i"), "fell": L0(33), "caught": W(33, "and") + .6, "mouth": W(33, "in"), "lettuce": L0(34), "putback": L0(35), "stop2": W(35, "then"), "edge": W(35, "because"), "goon": L0(36), "under": L0(37), "bshell": W(37, "it") + .24, "scares": W(37, "so"), "forever": W(37, "and"),
      "slowly": L0(38), "hid": L0(39), "look": L0(40), "never": W(40, "never"), "about": L0(41), "stuck": L0(42), "swing": L0(43), "push": W(43, "with"), "BONG": L0(44), "louder": W(44, "louder"), "soft": L0(45), "some": W(45, "something"), "no": L0(46), "bequiet": W(46, "be"), "r1": L0(47), "r2": W(47, "then"), "r3": W(47, "then", 1), "gone": L0(48), "hiding": W(48, "they", 1), "need": W(48, "they", 2), "armor": L0(49), "stay": L0(50), "walked": L0(51), "naked": L0(52), "honest": L0(53), "runs": L0(54),
      "night": L0(55), "snore": W(55, "he"), "chimney": W(55, "we"), "now": L0(56), "ring2": W(56, "and"), "ringall": W(56, "and", 1), "letter": L0(57), "gave": W(57, "gave"), "grades": W(57, "it"), "failed": L0(58), "pback": L0(59), "wave2": W(59, "so"), "out": L0(60), "never2": L0(61), "wink": L1(61) - .25}
E_ = T_
music = np.zeros(N, np.float32)
G_, C_, D_, EM = [43, 55, 59, 62, 67], [48, 55, 60, 64, 67], [50, 57, 62, 66, 69], [40, 52, 55, 59, 64]
DARK, DARK2, COLD = [36, 43, 48, 51, 55], [37, 44, 49, 52, 56], [40, 47, 52, 54, 59]
BIG, BIG2, NIGHT = [43, 50, 55, 59, 62, 67, 71], [48, 55, 60, 64, 67, 72, 76], [45, 52, 55, 60, 64]
cues = [(0, "name", G_, .13, 2600), ("name", "rule", C_, .11, 2400), ("rule", "cant", EM, .11, 1700), ("cant", "best", C_, .10, 2000), ("best", "mail", BIG, .13, 3000), ("mail", "week", D_, .10, 2300), ("week", "monkey", G_, .10, 2400), ("monkey", "change", D_, .10, 2100), ("change", "mount", C_, .11, 2600), ("mount", "twelve", DARK, .11, 900), ("twelve", "back", NIGHT, .12, 1700), ("back", "one", BIG2, .11, 2200), ("one", "us", COLD, .10, 1000), ("us", "looks", DARK, .10, 900), ("looks", "wave", EM, .09, 1700), ("wave", "morn", G_, .10, 2200),
        ("morn", "milk", G_, .05, 900), ("ran", "still", COLD, .08, 900), ("still", "climb", DARK, .11, 800), ("climb", "tooth", EM, .09, 1300), ("tooth", "bite", COLD, .12, 1500), ("bite", "kept", DARK2, .15, 1500), ("kept", "shadow", EM, .11, 1400), ("shadow", "closer", DARK, .10, 700), ("closer", "wander", DARK2, .16, 1500), ("wander", "running", G_, .07, 1500), ("running", "life", DARK, .15, 2000), ("life", "that", EM, .10, 1300), ("that", "rock", DARK2, .14, 1200), ("rock", "towns", DARK, .15, 1700), ("towns", "wearing", COLD, .11, 1100), ("wearing", "shhh", DARK2, .15, 1500), ("shhh", "tie", DARK, .07, 500),
        ("tie", "pull", D_, .13, 2200), ("pull", "uncle", C_, .13, 2500), ("uncle", "flew", G_, .07, 1500), ("flew", "jam", BIG, .15, 3000), ("jam", "nosound", D_, .12, 2400), ("nosound", "seen", COLD, .08, 1000), ("seen", "bitoff", G_, .13, 2800), ("bitoff", "notbad", DARK, .16, 2000), ("notbad", "jumped", G_, .07, 1700), ("jumped", "fell", DARK2, .13, 2000), ("fell", "caught", COLD, .13, 1800), ("caught", "lettuce", C_, .12, 2300), ("lettuce", "putback", G_, .09, 1700), ("putback", "stop2", D_, .10, 2000), ("stop2", "goon", DARK2, .12, 1300),
        ("goon", "under", DARK, .12, 900), ("under", "bshell", COLD, .08, 900), ("bshell", "slowly", DARK2, .14, 1400), ("slowly", "look", EM, .12, 900), ("look", "about", G_, .09, 1300), ("about", "stuck", C_, .10, 1900), ("stuck", "swing", D_, .12, 1800), ("swing", "BONG", D_, .15, 2800), ("soft", "some", EM, .04, 600), ("some", "no", C_, .10, 2200), ("no", "r1", DARK2, .15, 1900), ("r1", "r2", G_, .12, 2300), ("r2", "r3", C_, .13, 2700), ("r3", "gone", BIG, .17, 3400), ("gone", "need", NIGHT, .13, 2100), ("need", "armor", BIG2, .15, 2800), ("armor", "stay", BIG, .19, 3600), ("stay", "walked", DARK, .13, 1700),
        ("walked", "naked", BIG2, .17, 3200), ("naked", "honest", G_, .06, 1400), ("runs", "night", G_, .12, 2800), ("night", "snore", NIGHT, .10, 1500), ("snore", "now", G_, .07, 1300), ("now", "ring2", C_, .12, 2500), ("ring2", "ringall", D_, .12, 2500), ("ringall", "letter", BIG, .16, 3200), ("letter", "grades", G_, .10, 2300), ("failed", "pback", EM, .08, 1200), ("pback", "wave2", C_, .11, 2100), ("wave2", "out", BIG, .13, 2600), ("out", "never2", D_, .13, 2700), ("never2", "wink", C_, .13, 2900), ("wink", None, BIG, .15, 3000)]
at = lambda k: DUR if k is None else E_[k] if isinstance(k, str) else k
for t0, t1, ns, amp, cut in cues:
    place(music, pad(ns, max(0.5, at(t1) - at(t0)), amp, cut), at(t0))
def flute(m, ln, g):
    """bamboo flute: breathy, scoops up into the note, slow vibrato at the end"""
    n = int(ln * SR); u = np.linspace(0, 1, n); tt = np.arange(n) / SR
    f = note(m) * (1 - .055 * np.exp(-tt * 14) + .007 * np.sin(2 * np.pi * 5.2 * tt) * np.clip(u * 2 - .5, 0, 1)); ph = 2 * np.pi * np.cumsum(f) / SR; a = np.clip(tt / .05, 0, 1) * np.clip((1 - u) * 5, 0, 1)
    br = bp(rng.standard_normal(n), 1200, 5200) * (.25 * np.exp(-tt * 12) + .05)
    return ((np.sin(ph) + .28 * np.sin(2 * ph) + .10 * np.sin(3 * ph) + br) * a * g).astype(np.float32)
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
def uke(m, g):
    """a small nylon string: round, short"""
    n = int(.8 * SR); tt = np.arange(n) / SR; ph = 2 * np.pi * np.cumsum(note(m) * (1 + .006 * np.exp(-tt * 40))) / SR
    return ((sum(np.sin(k * ph) / k ** 1.7 * np.exp(-tt * (4.5 + 2.2 * k)) for k in range(1, 6)) + lp(rng.standard_normal(n), 1400) * np.exp(-tt * 120) * .5) * np.minimum(1, tt / .003) * g).astype(np.float32)
def box(m, ln, g):
    """a squeeze box: two reeds that beat against each other"""
    n = int(ln * SR); u = np.linspace(0, 1, n); tt = np.arange(n) / SR; o = np.zeros(n)
    for d in (-.07, .07):
        ph = 2 * np.pi * note(m + d) * tt; o += sum(np.sin(k * ph) / k ** 1.15 for k in (1, 2, 3, 4, 5, 6, 8))
    return (lp(o, 2600) * np.clip(tt / .05, 0, 1) * np.clip((1 - u) * 7, 0, 1) * (.85 + .15 * np.sin(2 * np.pi * 5 * tt)) * g * .5).astype(np.float32)
def glock(m, g):
    n = int(1.4 * SR); tt = np.arange(n) / SR; f = note(m); return ((np.sin(2 * np.pi * f * tt) * np.exp(-tt * 4) + .35 * np.sin(2 * np.pi * f * 2.76 * tt) * np.exp(-tt * 11)) * np.minimum(1, tt / .002) * g).astype(np.float32)
def kick(t0, g=.3): place(music, boom(g, 105, 50, .4), t0)
def clop(t0, g=.2):
    n = int(.07 * SR); tt = np.arange(n) / SR; place(music, ((np.sin(2 * np.pi * 820 * tt) + .5 * np.sin(2 * np.pi * 1330 * tt)) * np.exp(-tt * 75) * g * .5).astype(np.float32), t0)
def brush(t0, g=.08):
    n = int(.11 * SR); tt = np.arange(n) / SR; place(music, (bp(rng.standard_normal(n), 2600, 9000) * np.exp(-tt * 38) * g).astype(np.float32), t0)
# plucked strings (u) and little bells (g): arpeggios that carry the walk
AG, AC, AD, AE = [55, 62, 67, 71, 74, 71, 67, 62], [60, 64, 67, 72, 76, 72, 67, 64], [62, 66, 69, 74, 78, 74, 69, 66], [52, 59, 64, 67, 71, 67, 64, 59]
for a0, a1, arp, step, g, v in ((.0, "name", AG, .149, .13, "u"), ("name", "rule", AC, .149, .11, "u"), ("rule", "cant", AE, .22, .10, "u"), ("cant", "best", AC, .149, .11, "u"), ("best", "mail", AG, .13, .13, "u"), ("mail", "week", AD, .105, .12, "u"), ("week", "tue", AG, .15, .11, "u"), ("tue", "wed", [79, 83, 86, 91, 86, 83], .15, .05, "g"), ("wed", "monkey", AC, .15, .11, "u"), ("monkey", "change", [62, 65, 62, 66, 62, 67], .12, .12, "u"), ("change", "mount", AC, .107, .12, "u"),
                                ("twelve", "back", [69, 72, 76, 81, 76, 72], .24, .05, "g"), ("back", "one", [72, 76, 79, 84, 88, 84], .15, .055, "g"), ("one", "us", [76, 71, 67, 64], .36, .045, "g"), ("looks", "wave", AE, .27, .08, "u"), ("wave", "morn", AG, .18, .10, "u"), ("climb", "tooth", [52, 55, 59, 55], .2, .09, "u"), ("kept", "shadow", [64, 71, 76, 71], .3, .045, "g"), ("wander", "running", AG, .2, .08, "u"), ("running", "life", [48, 51, 55, 51], .095, .13, "u"), ("life", "that", AE, .28, .08, "u"), ("towns", "wearing", [71, 67, 64, 59], .3, .045, "g"),
                                ("tie", "pull", [50, 54, 57, 62], .12, .12, "u"), ("pull", "uncle", AC, .125, .13, "u"), ("uncle", "flew", [67, 71, 74, 79, 74, 71], .3, .07, "u"), ("flew", "jam", AG, .092, .14, "u"), ("jam", "nosound", AD, .092, .13, "u"), ("seen", "overtaken", AG, .092, .14, "u"), ("overtaken", "bitoff", AD, .085, .14, "u"), ("notbad", "jumped", AG, .16, .10, "u"), ("jumped", "fell", [49, 52, 56, 52], .09, .13, "u"), ("caught", "lettuce", AC, .17, .09, "u"), ("lettuce", "putback", [55, 58, 62, 61, 60, 59], .19, .11, "u"), ("putback", "stop2", AD, .11, .11, "u"),
                                ("slowly", "look", [64, 63, 59, 55], .34, .045, "g"), ("look", "about", [67, 71, 74, 79], .3, .05, "g"), ("about", "stuck", AC, .2, .10, "u"), ("stuck", "swing", AD, .13, .11, "u"), ("some", "no", [84, 88, 91, 88], .2, .05, "g"), ("r1", "gone", [79, 83, 86, 91, 86, 83], .125, .065, "g"), ("gone", "need", [69, 72, 76, 81, 76, 72], .18, .055, "g"), ("need", "armor", AC, .13, .12, "u"), ("armor", "stay", AG, .1, .13, "u"), ("walked", "naked", AC, .12, .12, "u"), ("naked", "honest", [55, 58, 59, 58], .26, .10, "u"), ("honest", "runs", [67, 71], .4, .09, "u"),
                                ("runs", "night", AG, .085, .14, "u"), ("night", "snore", [69, 72, 76, 81, 76, 72], .27, .05, "g"), ("now", "ring2", AC, .15, .12, "u"), ("ring2", "letter", AG, .125, .12, "u"), ("ringall", "letter", [79, 83, 86, 91, 95, 91], .125, .055, "g"), ("letter", "gave", AD, .11, .12, "u"), ("failed", "pback", [64, 63, 62, 59], .3, .10, "u"), ("pback", "wave2", AE, .22, .10, "u"), ("wave2", "out", AG, .16, .11, "u"), ("out", "never2", AD, .1, .13, "u"), ("never2", "wink", AC, .1, .13, "u")):
    tt0, k = at(a0), 0
    while tt0 < at(a1) - .05:
        m = arp[k % len(arp)]; place(music, uke(m, g * (1 if k % 2 == 0 else .72)) if v == "u" else glock(m, g * (1 if k % 2 == 0 else .7)), tt0); k += 1; tt0 += step
# the town's tune on the squeeze box
for a0, seq, g in ((.02, [(74, .3), (79, .45), (83, .3), (81, .3), (79, .6)], .045), ("foot", [(76, .3), (79, .3), (84, .8)], .045), ("best", [(83, .3), (86, .3), (91, .5), (88, .3), (86, .7)], .045), ("mail", [(81, .2), (78, .2), (81, .2), (86, .6)], .04), ("change", [(79, .3), (84, .6)], .04), ("wave", [(74, .4), (79, .5), (83, .8)], .04), ("life", [(71, .6), (67, 1.0)], .04), ("pull", [(72, .25), (76, .25), (79, .25), (84, .7)], .045), ("heart", [(74, .35), (71, .35), (67, .8)], .04), ("flew", [(79, .25), (83, .25), (86, .25), (91, .8)], .05), ("seen", [(74, .18), (79, .18), (83, .18), (86, .18), (83, .18), (79, .18), (91, .7)], .045),
                   ("caught", [(76, .5), (79, .8)], .04), ("lettuce", [(67, .4), (66, .4), (65, .4), (64, .7)], .045), ("look", [(74, .6), (79, 1.0)], .035), ("r3", [(79, .3), (83, .3), (86, .8)], .045), ("need", [(76, .4), (79, .4), (84, 1.4)], .045), ("armor", [(83, .4), (86, .4), (91, 1.0)], .05), ("walked", [(84, .5), (88, .5), (91, 1.5)], .05), ("honest", [(74, .3), (70, .3), (71, .7)], .04), ("runs", [(74, .15), (79, .15), (83, .15), (86, .6)], .045), ("now", [(79, .4), (84, .4), (88, 1.0)], .045), ("ringall", [(83, .4), (86, .4), (91, 1.2)], .045), ("letter", [(81, .25), (86, .6)], .04), ("wave2", [(74, .4), (79, .4), (83, 1.0)], .045), ("never2", [(76, .25), (79, .25), (84, .9)], .045), ("wink", [(83, .2), (86, .2), (91, .8)], .05)):
    x = at(a0)
    for m, ln in seq: place(music, box(m, ln + .08, g), x); x += ln
for a0, seq, g in (("mount", [(36, .8), (39, 1.2)], .10), ("us", [(36, .7), (37, 1.2)], .09), ("still", [(36, 1.4)], .10), ("bite", [(37, .4), (44, .3), (43, .9)], .11), ("closer", [(36, .7), (37, 1.4)], .13), ("running", [(48, .3), (51, .3), (55, .8)], .10), ("that", [(37, 1.4)], .12), ("shells", [(36, .7), (39, .7), (43, .7), (44, 1.4)], .11), ("wearing", [(37, .6), (36, 1.4)], .12), ("scream", [(62, .3), (66, .3), (69, .8)], .08), ("flew", [(55, .3), (59, .3), (62, .3), (67, 1.2)], .09), ("bitoff", [(36, .4), (39, .4), (43, 1.0)], .12), ("fell", [(56, .3), (52, .3), (49, .7)], .08), ("edge", [(37, 1.5)], .10),
                   ("goon", [(36, .8), (39, 1.0)], .09), ("bshell", [(37, .5), (44, .9)], .11), ("forever", [(36, 1.6)], .11), ("swing", [(50, .4), (54, .4), (57, .5)], .09), ("no", [(37, .4), (44, 1.2)], .12), ("r3", [(55, .3), (59, .3), (62, 1.0)], .09), ("armor", [(55, .4), (59, .4), (62, .4), (67, 1.2)], .11), ("stay", [(48, .5), (44, .5), (43, .8)], .10), ("walked", [(60, .6), (64, .6), (67, .7), (72, 1.6)], .10), ("ringall", [(55, .5), (62, .5), (67, 1.2)], .08), ("wink", [(55, .3), (62, .9)], .07)):
    x = at(a0)
    for m, ln in seq: place(music, horn(m, ln + .25, g), x); place(music, horn(m - 12, ln + .25, g * .6), x); x += ln
for ns, a, b, g in (([48, 55, 60, 64], "twelve", "one", .45), ([40, 47, 52], "one", "us", .4), ([36, 43, 48, 51], "closer", "wander", .75), ([36, 43, 51], "that", "rock", .6), ([36, 43, 48, 51, 55], "shells", "towns", .8), ([37, 44, 49, 52], "wearing", "shhh", .7), ([36, 43, 48], "bitoff", "notbad", .6), ([36, 43, 48, 51], "goon", "under", .55), ([37, 44, 49], "forever", "slowly", .6), ([40, 47, 52, 55], "slowly", "look", .5), ([48, 55, 60, 64], "some", "no", .35), ([37, 44, 49, 56], "no", "r1", .7), ([43, 55, 62, 67, 71], "r3", "gone", .7), ([45, 52, 60, 64], "gone", "need", .5), ([43, 55, 62, 67, 71, 74], "armor", "stay", .95), ([48, 55, 64, 67, 72], "walked", "naked", .85), ([43, 55, 62, 67], "ringall", "letter", .6), ([48, 55, 60, 64], "pback", "out", .4)):
    choir(ns, at(a), at(b) - at(a), g * .28)
# the beat: K = low drum, c = wooden clop, b = brush, T = big drum. 8 eighths; the walk is one step every two beats
for t0, t1, bpm, g, pat in ((0.0, "rule", 101, .30, "K.c.Kbcb"), ("rule", "cant", 76, .24, "K...c..."), ("cant", "best", 101, .24, "K.c.Kbcb"), ("best", "mail", 112, .32, "KbcbKbcb"), ("mail", "week", 150, .30, "KbcbKccb"), ("week", "monkey", 101, .25, "K.cbK.cb"), ("monkey", "change", 128, .25, "K.ccK.c."), ("change", "mount", 140, .30, "KbcbKbcb"), ("mount", "twelve", 60, .36, "T...T..."), ("twelve", "one", 84, .18, "K..bc..b"), ("us", "looks", 60, .34, "T...T..."), ("looks", "morn", 76, .17, "K.b.c.b."), ("climb", "tooth", 100, .20, "K.c.K.c."), ("tooth", "bite", 72, .26, "T.....T."), ("bite", "kept", 116, .36, "T.TT..TT"), ("kept", "until", 66, .24, "K...K..."),
                            ("closer", "wander", 58, .46, "T...T..."), ("running", "life", 164, .38, "TbKbTbKK"), ("shells", "towns", 70, .42, "T.K.T.KK"), ("wearing", "shhh", 60, .42, "T...T..."), ("tie", "pull", 132, .32, "K.cKK.cK"), ("pull", "uncle", 120, .32, "K.cbK.cc"), ("uncle", "flew", 72, .12, "K...c..."), ("flew", "nosound", 176, .40, "KbcbKbcc"), ("nosound", "seen", 176, .14, "..b...b."), ("seen", "bitoff", 176, .38, "KbcbKbcc"), ("bitoff", "school", 88, .46, "T.TTT.TT"), ("school", "notbad", 110, .3, "T.K.T.K."), ("notbad", "jumped", 101, .18, "K.c.K.c."), ("jumped", "fell", 168, .36, "TbKbTbKK"), ("caught", "lettuce", 88, .16, "K.b.c.b."), ("lettuce", "putback", 92, .22, "K.c.K.cc"), ("putback", "stop2", 176, .28, "KbcbKbcb"),
                            ("goon", "under", 56, .36, "T...T..."), ("scares", "slowly", 76, .38, "T.K.T.K."), ("slowly", "look", 60, .3, "T......."), ("about", "stuck", 96, .2, "K.c.K.c."), ("stuck", "swing", 132, .28, "K.cKK.cK"), ("swing", "push", 150, .34, "KKKKKKKK"), ("push", "BONG", 176, .38, "TKTKTKTK"), ("no", "r1", 120, .38, "T.TTT.TT"), ("r1", "gone", 132, .30, "K.cbKbcb"), ("gone", "need", 84, .2, "K..bc..b"), ("need", "armor", 112, .28, "KbcbKbcb"), ("armor", "stay", 140, .42, "TbcbTbcc"), ("stay", "walked", 120, .34, "T.TTT.TT"), ("walked", "naked", 101, .38, "T.cbK.cb"), ("naked", "honest", 84, .16, "K..cK..c"), ("runs", "night", 176, .36, "KbcbKbcc"), ("now", "letter", 112, .30, "KbcbKbcb"), ("letter", "gave", 150, .26, "KbcbKccb"),
                            ("pback", "out", 84, .18, "K.b.c.b."), ("out", "wink", 164, .38, "KbcbKbcc")):
    tt0, k = at(t0), 0
    while tt0 < at(t1) - .08:
        c = pat[k % len(pat)]; h = rng.uniform(.85, 1.05)
        if c == "K": kick(tt0, g * h)
        elif c == "T": taiko(tt0, g * h)
        elif c == "c": clop(tt0, g * .7 * h)
        elif c == "b": brush(tt0, g * .4 * h)
        k += 1; tt0 += 30 / bpm
RISE = [(at(k) - ln, at(k)) for k, ln in (("rule", .7), ("mount", .7), ("closer", .8), ("shells", .8), ("wearing", .7), ("flew", 1.0), ("bitoff", .8), ("chomp", .5), ("fell", .5), ("bshell", .5), ("BONG", 1.6), ("r3", .8), ("armor", 1.3), ("walked", .9), ("ringall", .8), ("out", .8))]
for t0, t1 in RISE:
    n = int(max(.2, t1 - t0) * SR); tt = np.linspace(0, 1, n)
    place(music, (lp(rng.standard_normal(n), 3500) * tt ** 3 * .08 + np.sin(2 * np.pi * np.cumsum(180 + 620 * tt ** 2) / SR) * tt ** 2 * .04).astype(np.float32), t0)
for k in ("mount", "closer", "bitoff", "flew", "armor", "walked"):
    i = int((at(k) - 0.14) * SR); music[i:i + int(0.14 * SR)] *= np.linspace(1, 0.05, int(0.14 * SR))
_tt = np.arange(N) / SR
q = at
_q = [(0, 1), (q("milk") - .1, .8), (q("milk") + .3, 0), (q("ran") - .1, 0), (q("ran") + .2, .8), (q("turn"), .8), (q("closer") - .15, .1), (q("closer"), 1), (q("shhh") - .1, 1), (q("shhh") + .2, .35), (q("tie") - .1, .35), (q("tie"), 1), (q("notbad") - .1, 1), (q("notbad"), .6), (q("jumped"), 1), (q("stop2") - .05, 1), (q("stop2") + .1, .25), (q("edge"), .8),
      (q("BONG") - .16, 1.1), (q("BONG") - .04, 0), (q("BONG") + 1.2, 0), (q("soft"), .5), (q("no") - .1, .8), (q("no"), 1), (q("armor") - .1, 1), (q("armor"), 1.15), (q("naked") - .1, 1.1), (q("naked"), .8), (q("runs"), 1), (q("grades") - .1, 1), (q("grades"), 0), (q("failed") - .05, 0), (q("failed") + .1, .8), (DUR, 1)]
music *= np.interp(_tt, [a for a, _ in _q], [b for _, b in _q]).astype(np.float32)
i = int((DUR - .35) * SR); music[i:] *= np.linspace(1, 0, N - i).clip(0, 1)
music = reverb(music, 2.2, 0.26)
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
def tok(t0, g=.5, f=950):
    """two fingers on a forehead / on wood: a warm hollow knock"""
    n = int(.16 * SR); tt = np.arange(n) / SR; place(sfx, ((np.sin(2 * np.pi * f * tt) + .6 * np.sin(2 * np.pi * f * 1.52 * tt)) * np.exp(-tt * 46) * g * .5).astype(np.float32), t0); place(sfx, noise_burst(.03, 600, 16, g * .35), t0)
def clack(t0, g=.8):
    """two masks hit: hard dry wood, then a deep ring"""
    for d, f in ((0, 1250), (.012, 1720)): tok(t0 + d, g, f)
    place(sfx, noise_burst(.12, 900, 12, g * .7), t0); place(sfx, boom(g, 120, 38, 1.6), t0); ting(sfx, t0 + .02, g * .18); shimmer(t0 + .03, 1.2, g * .5, 34)
def rattle(t0, ln, g=.12, rate=26):
    """wooden masks shaking on their pegs"""
    x = t0
    while x < t0 + ln: tok(x, g * rng.uniform(.3, 1), rng.uniform(520, 1500)); x += rng.exponential(1 / rate)
def suckin(t0, ln, g=.3):
    n = int(ln * SR); u = np.linspace(0, 1, n); place(sfx, (bp(rng.standard_normal(n), 300, 2600) * u ** 1.6 * g + np.sin(2 * np.pi * np.cumsum(160 + 900 * u ** 2.2) / SR) * u ** 1.4 * g * .28).astype(np.float32) * np.clip((1 - u) * 30, 0, 1), t0); thump(t0 + ln, g * 1.6)
def snowstep(t0, t1, every=.3, g=.2):
    while t0 < t1: place(sfx, bp(rng.standard_normal(int(.13 * SR)), 900, 3600) * np.hanning(int(.13 * SR)) * g, t0); t0 += every
def clap_(t0, g=.35):
    place(sfx, noise_burst(.09, 700, 11, g), t0); place(sfx, noise_burst(.4, 900, 9, g * .16), t0 + .03)
def crickets(t0, n):
    """an awkward silence"""
    tt = np.arange(int(.05 * SR)) / SR
    for k in range(n):
        for j in range(3): place(sfx, np.sin(2 * np.pi * 4300 * tt) * np.sin(np.pi * tt / .05) * .05, t0 + k * .42 + j * .062)
def shh(t0, ln, g=.2, lo=1500, hi=7000):
    """sand running: soft hiss that swells and dies"""
    n = int(max(.1, ln) * SR); u = np.linspace(0, 1, n); x = bp(rng.standard_normal(n), lo, hi) * (.8 + .2 * lp(rng.standard_normal(n), 14) * 12)
    place(sfx, (x * np.clip(u * 6, 0, 1) * np.clip((1 - u) * 3, 0, 1) * g).astype(np.float32), t0)
def snake(t0, ln=.9, g=.22):
    """a snake hisses, with a rattle in it"""
    n = int(ln * SR); u = np.linspace(0, 1, n); tt = np.arange(n) / SR
    place(sfx, (bp(rng.standard_normal(n), 3000, 9500) * (.75 + .25 * np.sin(2 * np.pi * 27 * tt)) * np.sin(np.pi * np.clip(u * 1.15, 0, 1)) ** .7 * g).astype(np.float32), t0)
def drip(t0, g=.5):
    n = int(.5 * SR); tt = np.arange(n) / SR; f = 900 + 900 * np.clip(tt / .05, 0, 1) ** 2
    place(sfx, (np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 22) * np.minimum(1, tt / .003) * g).astype(np.float32), t0)
    for k in (1, 2, 3): place(sfx, (np.sin(2 * np.pi * np.cumsum(f * .98) / SR) * np.exp(-tt * 26) * np.minimum(1, tt / .003) * g * .4 ** k).astype(np.float32), t0 + k * .17)
def gulp(t0, g=.3):
    for k in range(3): place(sfx, sweep(260, 120, .11, g), t0 + k * .22); place(sfx, noise_burst(.05, 300, 14, g * .3), t0 + k * .22)
def spray(t0, ln, g=.2): shh(t0, ln, g, 700, 6000)
def stone(t0, ln, g=.3):
    rumble(sfx, t0, ln, g); clatter(sfx, t0, int(12 * ln), ln / 3, g * .35)
def slither(t0, ln, g=.16):
    n = int(ln * SR); u = np.linspace(0, 1, n); tt = np.arange(n) / SR
    place(sfx, (bp(rng.standard_normal(n), 500, 3200) * (.55 + .45 * np.sin(2 * np.pi * 7 * tt)) * np.sin(np.pi * u) ** .5 * g).astype(np.float32), t0)
def crackle_wall(t0, t1, g=.5): cracks(sfx, t0, t1, 46, g)
e = at
def bigbell(t0, g=.3, f=1.0, ln=4.0):
    """Pebble's bell: a deep strike note with a slow beating hum under it"""
    n = int(ln * SR); tt = np.arange(n) / SR
    x = sum(a * np.sin(2 * np.pi * h * f * tt + b) * np.exp(-tt * d) for h, a, d, b in ((98, .55, .45, 0), (98.7, .45, .5, 1), (196, 1, .8, 0), (233, .6, 1.1, 2), (294, .5, 1.4, 1), (392, .6, 1.8, 0), (523, .3, 2.6, 2), (784, .22, 3.6, 1), (1046, .12, 5, 0)))
    place(sfx, (x * np.minimum(1, tt / .003) * np.clip((ln - tt) / .4, 0, 1) * g * .55).astype(np.float32), t0); place(sfx, noise_burst(.05, 1200, 12, g * .4), t0)
def far(t0, g=.12, f=1.3):
    """another town's bell, far away"""
    bigbell(t0, g, f, 3.2); bigbell(t0 + .11, g * .35, f, 2.4)
def walk(t0, t1, g=.5, b=.14, f=.42, ph=0.0):
    """Pebble's steps: two per walk cycle, in time with the picture; the bell answers each one"""
    k = int(np.ceil((t0 * f + ph) * 2 - 1e-6))
    while (k / 2 - ph) / f < t1:
        x = (k / 2 - ph) / f; k += 1
        if x < t0: continue
        if g: place(sfx, boom(g, 62, 27, 1.1), x); place(sfx, noise_burst(.25, 200, 9, g * .16), x)
        if b: bigbell(x + .10, b, 1.0 if k % 2 else 1.122, 2.0)
def dash(t0, t1, g=.55):
    walk(t0, t1, g, 0, 1.15)
    x = t0
    while x < t1: clatter(sfx, x, 4, .1, .05); x += .435
def snore(t0, g=.3):
    n = int(.9 * SR); u = np.linspace(0, 1, n); place(sfx, (lp(np.sign(np.sin(2 * np.pi * np.cumsum(52 + 14 * u) / SR)), 420) * (.6 + .4 * np.sin(2 * np.pi * 23 * u)) * np.sin(np.pi * u) * g).astype(np.float32), t0); shh(t0 + .95, .7, g * .35, 400, 2600)
# the town that walks
walk(0, e("foot"), .95, .20, .42, .80); place(sfx, boom(1.1, 60, 24, 2.2), .47); clatter(sfx, .5, 12, .2, .1); wind(0, 3.6, .10); birds(.3, 3.0, .02); walk(e("foot"), e("name"), .5, .16, .42, .8)
walk(e("name"), e("step"), .5, .10); growl(e("name") + .2, .7, .12, 60); place(sfx, boom(1.1, 60, 24, 2.0), e("step") + .3); clatter(sfx, e("step") + .3, 10, .15, .1)
for k in range(3): bigbell(e("bell") + .1 + k * .59, .42, 1.0 if k % 2 == 0 else 1.122, 2.4)
walk(e("rule"), e("cant"), .3, .05); clang(sfx, e("carve"), .06); shimmer(e("carve") + .1, 1.2, .35, 30)
walk(e("cant"), e("mail"), .5, .11); pop(W(4, "nobody") + .2, .06); pop(W(4, "nobody") + .35, .05); cheer(sfx, W(5, "and"), 1.6, .3); birds(e("best"), 2.4, .02)
walk(e("mail"), e("week"), .45, .05); snowstep(e("mail"), e("week"), .165, .32); laughs(W(6, "our") + .2, .8, .04); sob(W(6, "for", 1), .05)
walk(e("week"), e("change"), .28, .06); shh(e("week"), 1.8, .12); wind(e("week") + .3, 1.4, .10); wind(e("tue"), 1.2, .2); rattle(W(7, "its"), .5, .03); birds(e("wed"), 2.0, .04); pop(W(7, "banana") - .05, .10); snowstep(W(7, "banana") - .1, W(7, "banana") + .2, .1, .2)
def chatter(t0, k=5, g=.12):
    for i in range(k): place(sfx, sweep(620 + 160 * (i % 2), 980 + 120 * (i % 3), .09, g), t0 + i * .11)
chatter(W(8, "a") - .05, 4, .10); chatter(W(8, "wants"), 6, .13); thump(e("monkey") + .1, .25); whoosh(sfx, W(8, "it") + .1, .16)
for k, x in enumerate((e("change"), e("change") + .32, e("change") + .64)): whoosh(sfx, x + .02, .2); [shh, wind, birds][k](x, .5, [.16, .22, .05][k])
walk(e("change"), e("twelve"), .5, .07); rumble(sfx, e("mount"), 2.4, .5); place(sfx, boom(1.0, 52, 22, 2.8), W(9, "thats"))
walk(e("twelve"), e("morn"), .35, .04); crickets(e("twelve") + .2, 5); hoot(e("twelve") + .8, .03)
for k in range(2): bigbell(W(10, "we") + k * .52, .34, 1.0, 2.6)
for k, f in enumerate((1.33, 1.5, 1.68, 1.26)): far(e("back") + .15 + k * .26, .13, f)
for k in range(9): tok(e("one") + .2 + k * .27, .10, 420 - 18 * k)
far(e("one") + .2, .10, 1.33); far(e("one") + 1.2, .05, 1.5); wind(e("one") + .8, 2.4, .10); rumble(sfx, e("us"), 1.4, .4)
growl(e("looks") + .3, .9, .12, 52); creak(sfx, e("looks") + .5, .05); crickets(e("looks") + .2, 6); pop(W(12, "wave") - .1, .08); growl(W(12, "wave") + .1, .4, .10, 80)
# the morning
birds(e("morn"), 1.4, .025); tok(e("milk") + .2, .10, 1500)
shh(e("nosteps"), 1.8, .04, 300, 1500); creak(sfx, W(14, "no", 1) + .3, .05); place(sfx, boom(.8, 56, 24, 2.2), e("stopped") + .4); growl(e("stopped") + .3, 1.0, .16, 44)
crowd(sfx, e("ran"), 1.3, .18); steps(sfx, e("ran"), e("nothing"), .14, .5); wind(e("nothing"), 3.2, .22); shh(W(15, "just"), 1.4, .14); rumble(sfx, e("still"), 1.6, .5); place(sfx, boom(1.0, 50, 22, 2.8), e("still") + .1)
for k in range(8): creak(sfx, e("climb") + .05 + k * .17, .05)
wind(e("climb"), 2.6, .16); steps(sfx, W(16, "to"), e("tooth"), .28, .5); ting(sfx, W(17, "i") + .1, .12); place(sfx, boom(.9, 70, 28, 2), e("found")); heart(W(17, "as") + .1, .3); heart(W(17, "as") + .8, .3)
place(sfx, boom(1.2, 90, 26, 2.2), e("bite") + .55); roar(sfx, e("bite") + .1, .9, .5, 130, 60); wood_crash(sfx, e("bite") + .6, .3); growl(e("bite") + .7, .8, .4, 95)
for k in range(3): place(sfx, boom(.5, 60, 28, 1), e("kept") + .1 + k * .55); shh(e("kept") + .35 + k * .55, .4, .16)
place(sfx, boom(1.1, 58, 22, 2.4), e("until") + .5); shh(e("until") + .4, 1.0, .24)
wind(e("shadow"), 1.6, .24); rumble(sfx, e("shadow"), 3.0, .5); heart(e("turn") + .1, .4); heart(e("turn") + .7, .45); steps(sfx, e("turn") + .1, e("turn") + .6, .2, .4)
place(sfx, boom(1.0, 60, 20, 3.4), e("closer") - .1); growl(e("closer") + .4, 1.4, .32, 34); stone(e("closer") + .3, 1.2, .3)
walk(e("wander"), e("running"), .4, .06)
for k in range(5): stomp(e("running") + .05 + k * .3, .7)
roar(sfx, e("running") + .1, 1.2, .4, 110, 60); heart(e("life") + .1, .3); heart(e("life") + .8, .34); place(sfx, boom(1.2, 56, 20, 3), e("that")); growl(e("that"), 1.0, .5, 34)
stone(e("rock"), 1.2, .4); stone(e("shells"), 1.8, .7); creak(sfx, e("shells") + .3, .14); creak(sfx, e("shells") + .9, .14); growl(e("shells") + .2, 1.6, .5, 32); wind(e("eleven"), 2.6, .26)
for k in range(6): creak(sfx, W(22, "with") + k * .3, .05); 
place(sfx, boom(1.0, 70, 26, 2), e("towns")); crowd(sfx, e("towns") + .1, .7, .1); growl(e("wearing"), 1.4, .55, 36); place(sfx, boom(1.2, 54, 20, 3), e("wearing") + .1)
shh(W(24, "shhh") - .05, 1.1, .5, 1800, 7500); whisper(sfx, W(24, "its"), 1.2, .10); wind(e("shhh"), 3.0, .12)
# pull
for k in range(4): whoosh(sfx, e("tie") + .2 + k * .28, .16); creak(sfx, e("tie") + .2 + k * .28, .07)
place(sfx, boom(.8, 90, 40, 1), W(25, "pull")); crowd(sfx, W(25, "pull"), .5, .16)
for k in range(3): creak(sfx, e("pull") + .1 + k * .5, .13); crowd(sfx, e("pull") + .1 + k * .5, .4, .24)
birds(e("uncle"), 2.0, .02); shh(e("heart") + .2, .9, .05, 300, 1400); heart(W(26, "heart"), .2)
pop(e("flew") + .16, .3); place(sfx, boom(1.3, 110, 28, 2), e("flew") + .18); wood_crash(sfx, e("flew") + .2, .4); whoosh(sfx, e("flew") + .6, .7); roar(sfx, e("flew") + .25, .7, .3, 240, 150); cheer(sfx, e("flew") + .5, 1.2, .3); dash(e("go"), e("jam"), .8)
dash(e("jam"), e("bitoff"), .45); whoosh(sfx, e("jam") + .7, .8); clang(sfx, e("hit"), .4); place(sfx, boom(1.3, 100, 30, 2), e("hit")); bigbell(e("hit"), .3, .94, .35); wood_crash(sfx, e("hit"), .3)
scream(W(29, "with"), 1.4, .2); wood_crash(sfx, W(29, "with") + .3, .12); snowstep(e("overtaken"), e("bitoff"), .12, .4); scream(e("overtaken") + .3, 1.2, .14); whoosh(sfx, e("overtaken") + .9, .4)
roar(sfx, e("bitoff"), 1.3, .6, 130, 60); wind(e("bitoff"), 1.2, .3); place(sfx, boom(1.5, 95, 24, 2.6), e("chomp")); wood_crash(sfx, e("chomp"), .9); shatter(sfx, e("chomp") + .05, .3); munch(e("school") + .1, 5, .5); wood_crash(sfx, e("school") + .3, .3); pop(W(31, "not") + .1, .10); ting(sfx, W(31, "bad") + .1, .10)
dash(e("jumped"), e("mouth"), .4); scream(e("jumped"), 1.2, .2)
for k in range(4): thump(e("jumped") + .75 + k * .12, .35)
wood_crash(sfx, e("jumped"), .4); pop(e("didnt") + .35, .09); place(sfx, sweep(900, 240, .8, .12), e("fell")); wind(e("fell"), 1.0, .4); thump(e("caught"), .6); place(sfx, noise_burst(.25, 200, 8, .4), e("caught")); whoosh(sfx, e("caught") - .15, .4)
bubbles(sfx, e("mouth"), 1.0, 9, .05); growl(W(33, "as"), .8, .14, 60); shimmer(W(33, "egg"), .8, .25, 16)
for k in range(5): drip(e("lettuce") + .15 + k * .33, .14)
bubbles(sfx, e("lettuce"), 1.6, 12, .05); pop(W(34, "old"), .06); dash(e("putback"), e("stop2"), .4); thump(e("putback") + .5, .4); shh(e("stop2"), 1.4, .5); place(sfx, boom(1.2, 70, 24, 2.4), e("stop2") + .2); stone(e("stop2") + .2, 1.2, .5); clatter(sfx, e("stop2") + .5, 20, .5, .12); wind(e("edge"), 1.8, .4)
growl(e("goon"), 1.4, .28, 34); wind(e("goon"), 5.0, .16); whisper(sfx, W(36, "hide"), 1.2, .08); creak(sfx, W(36, "they") + .2, .12); heart(e("under") + .3, .3)
clang(sfx, e("bshell"), .16); place(sfx, boom(1.4, 110, 30, 2), e("bshell")); stone(e("bshell"), .7, .4); roar(sfx, e("scares") + .1, 1.0, .6, 170, 80); rattle(e("scares") + .2, .9, .06); growl(e("forever"), 1.6, .5, 32); creak(sfx, e("forever") + .4, .12)
stone(e("slowly"), 2.0, .22); growl(e("slowly") + .3, 1.2, .16, 70); heart(e("slowly") + .3, .34); heart(e("slowly") + 1.1, .34); heart(e("hid") + .2, .38); heart(e("hid") + 1.0, .4); growl(W(39, "number"), 1.2, .4, 34)
ting(sfx, e("look") + .3, .08); shimmer(e("never") + .2, 1.2, .3, 26); ting(sfx, W(41, "it"), .10); shimmer(W(41, "bell"), 1.0, .4, 30)
for k in range(3): creak(sfx, e("stuck") + .1 + k * .35, .12)
clang(sfx, e("stuck") + .3, .10); creak(sfx, e("swing"), .16); creak(sfx, e("swing") + .3, .16); steps(sfx, e("push") + .2, e("BONG") - .1, .15, .7); whoosh(sfx, e("BONG") - .15, .9)
# bong
bigbell(e("BONG"), 1.7, 1.0, 5.0); bigbell(e("BONG") + .01, 1.0, .5, 5.0); place(sfx, boom(1.6, 100, 24, 3.4), e("BONG")); shatter(sfx, e("BONG"), .18); swirl(sfx, e("louder"), 1.6, .3)
growl(L1(44) + .1, .9, .24, 60); far(W(45, "something") + .30, .34, 1.5); far(L1(45) + .05, .22, 1.5)
roar(sfx, e("no") - .05, 1.0, .9, 260, 130); scream(e("no"), .6, .1); roar(sfx, e("bequiet"), 1.0, .8, 240, 110); place(sfx, boom(1.2, 80, 26, 2), e("no"))
far(e("r1") + .12, .40, 1.5); far(e("r2") + .12, .36, 1.33); far(e("r2") + .30, .34, 1.68)
for k, f in enumerate((1.0, 1.122, 1.26, 1.33, 1.5, 1.68, 1.89, 2.0, 1.5, 1.26, 1.0)): far(e("r3") + .08 + k * .115, .30, f)
for k, f in enumerate((1.5, 1.26, 1.33, 1.0, 1.68, 1.5)): far(e("gone") + .3 + k * .62, .13, f)
creak(sfx, e("hiding") + .2, .1); growl(e("hiding") + .3, .8, .14, 75); cheer(sfx, e("need") + 1.0, 1.6, .26); bigbell(e("need") + .3, .22); bigbell(e("need") + 1.5, .22)
stone(e("armor"), 1.6, .5); place(sfx, boom(1.4, 80, 24, 3), e("armor") + .2)
for k in range(11): thump(e("armor") + .2 + k * .07, .5)
for k, f in enumerate((1.0, 1.26, 1.5, 2.0)): far(e("armor") + .2 + k * .2, .24, f)
roar(sfx, e("stay") + .25, 1.0, .7, 280, 160); roar(sfx, W(50, "stay", 1), 1.2, .7, 300, 150); stone(e("stay"), 2.2, .5)
for k in range(9): stomp(e("walked") + .1 + k * .28, .45)
for k, f in enumerate((1.5, 1.0, 1.26, 1.68)): far(e("walked") + .3 + k * .6, .16, f)
cheer(sfx, e("walked") + .3, 2.0, .2)
rattle(e("naked") + .1, e("honest") - e("naked") - .1, .10, 34); pop(W(52, "just"), .08); pop(W(52, "bald"), .09); mew(W(52, "thing") + .4, .16); crickets(W(53, "id") - .2, 3)
snowstep(e("runs"), e("night"), .13, .5); screech(e("runs") + .05, .12, 1.0); pop(e("runs") + .02, .1)
# peace
crickets(e("night"), 11); hoot(e("night") + .8, .03); snore(e("night") + .5, .16); snore(e("snore") - .05, .6); place(sfx, boom(.7, 70, 30, 1.2), e("snore") + .2)
for k in range(2): pop(e("chimney") + .15 + k * .3, .3); place(sfx, boom(.7, 130, 50, .7), e("chimney") + .15 + k * .3); clatter(sfx, e("chimney") + .7 + k * .3, 14, .3, .22)
birds(e("now"), 1.6, .03); laughs(e("now") + .2, 1.2, .12)
for k in range(3): bigbell(e("ring2") + .15 + k * .52, .40, 1.0 if k % 2 == 0 else 1.122, 2.4)
for k, f in enumerate((1.0, 1.122, 1.26, 1.33, 1.5, 1.68, 1.89, 2.0, 1.5, 1.26, 1.0)): far(e("ringall") + .1 + k * .14, .22, f)
snowstep(e("letter"), e("letter") + .7, .15, .4); laughs(e("letter"), .6, .05); tok(e("gave") + .2, .2, 900); thump(e("gave") + .67, .8); shh(e("gave") + .66, .5, .2); snore(e("gave") + 1.0, .10)
crackle(e("grades"), .4, .08); place(sfx, boom(.9, 90, 32, 1.6), W(57, "grades")); clang(sfx, W(57, "grades"), .06); wind(e("failed"), 1.4, .16); crickets(W(58, "i") + .5, 2); pop(W(58, "failed") + .1, .07)
crickets(e("pback"), 8); growl(e("pback") + .4, .9, .12, 52); growl(W(59, "wave") + .1, .5, .12, 80); pop(W(59, "wave") - .1, .08)
snowstep(e("out"), e("wink"), .14, .5); screech(e("out") + .3, .07, .9)
for k in range(17): stomp(W(60, "running") + .1 + k * .19, .36)
for k, f in enumerate((1.0, 1.5, 1.26, 1.68, 1.33)): far(W(60, "twelve") + k * .24, .18, f)
screech(e("never2") + .2, .09, .8); ting(sfx, e("wink") + .45, .2); bigbell(e("wink") + .05, .30, 1.0, 1.0); shimmer(e("wink") + .45, .5, .3, 14)
voice = np.zeros(N, np.float32)
takes = {i: load(f"{FD}/voice/l{i}.wav") for i in lines}
for i, ln in lines.items():
    place(voice, takes[i], ln["from"])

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

