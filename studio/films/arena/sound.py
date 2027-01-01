"""Timeline + soundtrack for "My Village Is a Battle ARENA".

Places the narration lines with pauses, writes timeline.js (line times, the start of every word, captions) and
renders the score + sound effects + voice mix to audio.wav.
Run: python3 films/arena/sound.py [master_gain_dB] [--timeline]   (aim for about -14.5 LUFS; it prints the loudness)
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
_PAUSE = {4: .30, 5: .25, 6: .40, 9: .20, 10: .35, 11: .50, 12: .25, 13: .25, 14: .35, 15: .30, 16: .35, 17: .25, 18: .95, 19: .60, 20: .35, 21: .35, 22: .95, 23: .35, 24: .45, 25: .25, 26: .45, 27: .25, 28: 1.9, 29: .45, 30: .25, 31: .40, 32: .40, 33: .35,
          34: .50, 35: .70, 36: .25, 37: 1.25, 38: 1.5, 39: .30, 40: 1.35, 41: .30, 42: 1.5, 43: .30, 44: .35, 45: .20, 46: 1.9, 47: .40, 48: .40, 49: .25, 50: 1.0, 51: 2.2, 52: .40, 53: 1.5, 54: .70, 55: .25, 56: .40, 57: 1.0, 58: 1.3}
SEQ = [("P", 0.05, 0)] + [("L", i, _PAUSE.get(i, 0.12)) for i in range(1, len(TXT) + 1)]

YE, GY, BL, PU, RE, PI_, OR = "#ffd23c", "#c8d4dc", "#5ab4ff", "#c07aff", "#ff4a3a", "#ff8ad0", "#ff9a3a"
COLORS = {1: {"arena": YE, "battle": RE}, 2: {"emperor": RE, "mystery": YE, "gong": YE}, 3: {"cheese": YE, "friends": YE}, 4: {"lightning": BL, "dragon": OR}, 5: {"sun": OR, "hundred": YE}, 6: {"every": RE, "power": RE, "emperor": RE}, 7: {"fall": RE, "sandwich": YE}, 8: {"sit": YE, "postman": YE}, 9: {"thumbs": YE, "golden": YE, "statue": YE},
          10: {"real": YE, "busy": YE}, 11: {"duck": YE}, 12: {"one": YE, "sat": YE}, 13: {"sixty": YE, "carry": YE}, 14: {"blink": YE, "glasses": YE}, 15: {"otto": YE, "sixty": YE}, 16: {"never": RE, "sand": YE}, 17: {"twelve": YE, "sit": YE, "down": YE}, 18: {"win": YE}, 19: {"gong": YE}, 20: {"lion": OR}, 21: {"hands": YE, "ears": YE}, 22: {"sun": OR},
          23: {"sneezes": YE}, 24: {"nothing": RE}, 25: {"standing": YE, "bread": YE}, 26: {"standing": YE, "hat": YE}, 27: {"out": RE, "sandwich": YE}, 28: {"two": YE, "sun": OR}, 29: {"standing": YE, "toast": YE}, 30: {"cant": YE, "fall": YE}, 31: {"thumb": YE, "feet": RE}, 32: {"gold": YE}, 33: {"blinked": RE}, 34: {"winners": YE, "powers": RE},
          35: {"up": YE, "stopped": YE}, 36: {"last": YE, "next": YE}, 37: {"up": YE, "postman": YE}, 38: {"sit": RE, "down": RE, "lightning": BL, "dragon": OR, "ducks": YE}, 39: {"up": YE}, 40: {"stepped": RE}, 41: {"dont": YE, "fall": YE, "move": YE}, 42: {"left": YE}, 43: {"sand": YE, "everybody": RE}, 44: {"sixty": YE, "foot": YE}, 45: {"sat": YE, "power": YE},
          46: {"stood": YE, "up": YE}, 47: {"stands": YE, "falls": RE}, 48: {"ducks": YE, "me": YE}, 49: {"one": YE, "thumb": YE}, 50: {"thumb": YE}, 51: {"thumbs": RE, "down": RE}, 52: {"cracked": YE, "winners": YE, "duck": YE}, 53: {"cheated": YE}, 54: {"sandwich": YE}, 55: {"sand": YE, "everywhere": YE}, 56: {"two": YE, "sandwiches": YE}, 57: {"warn": YE}, 58: {"duck": YE, "battle": RE}}
RANKS = {3: ["common"], 4: ["rare", "epic"], 5: ["legendary"], 6: ["mythic"], 47: ["secret"]}          # only spoken: story.js leaves these words out of the subtitles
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
            c = {"from": round(tt, 3), "to": round(tt + d + (0.3 if k == len(words) - 1 else 0), 3), "text": word.replace("'", "\u2019").rstrip(".,")}         # the user's rule: no full stops in the captions
            if key in COLORS.get(v, {}):
                c["color"] = COLORS[v][key]
            if m["speaker"] != "H":
                c["villain"] = True
            if key in RANKS.get(v, ()):
                c["rank"] = True; c["line"] = v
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

# ---------------- score and effects ----------------
L0, L1 = (lambda i: lines[i]["from"]), (lambda i: lines[i]["to"])
def at(k):
    """a moment in the film: '12' line 12 starts, '12e' it ends, '12:leo' that word, '12:leo:1' its second time, all with '+.3' or '-.3'"""
    if k is None: return DUR
    if not isinstance(k, str): return k
    off = 0.0
    for sg in "+-":
        if sg in k: k, o = k.split(sg); off = float(sg + o)
    p = k.split(":")
    if len(p) == 1: return (L1(int(k[:-1])) if k.endswith("e") else L0(int(k)) if k != "0" else 0.0) + off
    return W(int(p[0]), p[1], int(p[2]) if len(p) > 2 else 0) + off
music = np.zeros(N, np.float32)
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
def low(m, g, ln=.2):
    """the low driving string of the fight: a dark, slightly broken saw, short"""
    n = int((ln + .05) * SR); tt = np.arange(n) / SR; x = sum(2 * ((tt * note(m + d)) % 1) - 1 for d in (-.08, .08, -11.95))
    return (lp(np.tanh(x * 1.6), 1500) * np.minimum(1, tt / .004) * np.exp(-tt * 6) * np.clip((ln + .05 - tt) / .04, 0, 1) * g).astype(np.float32)
# ---- "My Village Is a Battle ARENA": a march in E minor (frame drums, lute, brass) for the arena; a music box waltz for Grandma; the Emperor has three low notes, and his thumb has two: up (B E) and down (E B)
def lute(m, g):
    n = int(.9 * SR); tt = np.arange(n) / SR; ph = 2 * np.pi * np.cumsum(note(m) * (1 + .008 * np.exp(-tt * 45))) / SR
    return ((sum(np.sin(k * ph + .3 * k) / k ** 1.25 * np.exp(-tt * (3.2 + 1.7 * k)) for k in range(1, 8)) + bp(rng.standard_normal(n), 1500, 4500) * np.exp(-tt * 150) * .7) * np.minimum(1, tt / .002) * g * .8).astype(np.float32)
def rim(t0, g=.1):
    n = int(.05 * SR); tt = np.arange(n) / SR; place(music, (bp(rng.standard_normal(n), 1800, 5200) * np.exp(-tt * 95) * g).astype(np.float32), t0)
def jingle(t0, g=.05):
    n = int(.12 * SR); tt = np.arange(n) / SR; place(music, (sum(np.sin(2 * np.pi * f * tt) for f in (6100, 7450, 8900)) * np.exp(-tt * 42) * g * .4).astype(np.float32), t0)
CH = {"Em": [40, 52, 55, 59, 64], "C": [36, 48, 55, 60, 64], "G": [43, 50, 55, 59, 67], "D": [38, 50, 57, 62, 66], "Am": [33, 45, 57, 60, 64], "B": [35, 47, 54, 59, 63], "F": [41, 48, 53, 57, 65], "Bb": [34, 46, 53, 58, 62], "E": [40, 52, 56, 59, 64], "A": [33, 45, 57, 61, 64], "dim": [40, 46, 52, 55, 61]}
def play(a, b, chords, st, beat="", bg=.3, arp=None, ag=.1, lo=0, pd=.09, cu=1700, n=8):
    """one passage: every chord lasts n steps; arp = l(ute) h(arp) g(lock) u(ke); beat letters: T big drum, K low drum, r rim, j jingle; lo = the driving low string"""
    a, b = at(a), at(b); t, k = a, 0
    while t < b - .06:
        ns = CH[chords[(k // n) % len(chords)]]
        if k % n == 0: place(music, pad(ns, max(.4, min(n * st, b - t)), pd, cu, .12), t)
        if arp and (k % 2 == 0 or st > .13):
            up_ = [ns[1], ns[2], ns[3], ns[4], ns[3], ns[4] + 0, ns[3], ns[2]]; m = up_[(k if st > .13 else k // 2) % 8] + (12 if arp in "gh" else 0); gg = ag * (1 if k % 4 == 0 else .7)
            place(music, {"l": lute, "u": uke, "g": glock}[arp](m, gg) if arp != "h" else harp(note(m), gg), t)
        if lo: place(music, low(ns[0] + (12 if k % 8 in (3, 6) else 0), lo * (1 if k % 4 == 0 else .72), st * .9), t)
        if beat:
            c, h = beat[k % len(beat)], rng.uniform(.88, 1.05)
            if c == "K": kick(t, bg * h)
            elif c == "T": taiko(t, bg * h); rim(t, bg * .2)
            elif c == "r": rim(t, bg * .42 * h)
            elif c == "j": jingle(t, bg * .2 * h)
        t += st; k += 1
M, FA, SL = .15, .125, .21
MARCH, WAR, WALTZ, FUN = "T.rrK.rjT.rrKKrj", "TrKrTKrKTrKrTKKK", "K.rj.r", "K.jrK.jj"
for q in (
    ("0", "1:and", ["Em", "C"], M, MARCH, .46, "l", .13, .10, .16, 2700), ("1:and", "1e", ["G", "D"], M, MARCH, .42, "l", .12, .08, .12, 2300),
    ("2", "2:you", ["Em", "C"], M, MARCH, .38, "l", .11, 0, .13, 2300), ("2:you", "2e", ["B"], M, "K.K.", .30, None, 0, 0, .10, 1600),
    ("3", "3e", ["G", "C"], M, FUN, .30, "u", .13, 0, .08, 1700), ("4", "4:epic", ["Em", "D"], M, WAR, .36, "h", .11, .09, .12, 2300), ("4:epic", "4e", ["C", "D"], M, WAR, .40, "h", .12, .10, .14, 2600),
    ("5", "5:nobodys", ["C", "G"], M, MARCH, .44, "h", .12, .08, .17, 3200), ("5:nobodys", "5e", ["Am", "B"], M, "K..r", .28, "l", .10, 0, .09, 1500), ("6", "6:only", ["Em", "F"], M, "T..KT.KK", .50, "h", .10, .12, .18, 2600), ("6:only", "6e", ["Em", "dim"], SL, "T...", .42, None, 0, 0, .15, 1200),
    ("7", "7:you:1", ["Am", "D"], M, "K.r.", .30, "l", .10, 0, .08, 1500), ("7:you:1", "7e", ["G"], M, FUN, .28, "u", .12, 0, .06, 1700), ("8", "8:thats", ["C", "G"], M, FUN, .30, "u", .12, 0, .07, 1700), ("8:thats", "8:even", ["G", "D"], M, FUN, .30, "u", .12, 0, .07, 1700),
    ("9", "9:gets", ["Em", "B"], M, "T..KT.KK", .40, "l", .10, .08, .12, 1900), ("9:gets", "9e", ["C", "G", "D"], M, MARCH, .42, "h", .11, 0, .15, 3000), ("10", "10:we", ["G", "C"], SL, "K..r", .22, "h", .09, 0, .10, 2200), ("10:we", "10e", ["Em", "dim"], SL, "", 0, "g", .045, 0, .09, 1000),
    ("11", "11:we", ["C", "G"], M, FUN, .28, "u", .12, 0, .07, 1700),
    ("12", "12:the", ["G", "C", "D"], SL, WALTZ, .20, "g", .06, 0, .08, 1700, 6), ("12:the", "12e", ["Em", "G"], SL, WALTZ, .22, "g", .06, 0, .08, 1500, 6), ("13", "13:we", ["C", "G", "Am"], SL, WALTZ, .20, "g", .06, 0, .09, 1900, 6), ("13:we", "13e", ["D", "G"], M, FUN, .26, "u", .12, 0, .07, 1700),
    ("14", "14:they", ["G", "Em", "C"], SL, WALTZ, .20, "g", .06, 0, .08, 1700, 6), ("14:they", "14:mom", ["dim"], SL, "", 0, "g", .05, 0, .08, 900, 6), ("14:mom", "14e", ["C", "D"], SL, WALTZ, .20, "u", .11, 0, .07, 1500, 6), ("15", "15e", ["Am", "Em", "C", "G"], SL, WALTZ, .18, "g", .06, 0, .08, 1700, 6),
    ("16", "16:he", ["Em", "F"], SL, "T..K", .36, None, 0, 0, .15, 1300), ("16:he", "16e", ["G"], M, FUN, .26, "u", .11, 0, .06, 1500), ("17", "17:and", ["G", "D"], M, MARCH, .36, "l", .12, 0, .10, 2300), ("17:and", "17e", ["Em", "Am", "B"], SL, "", 0, "g", .055, 0, .09, 1200, 6), ("18", "18e", ["C", "D"], M, "T.rrK.rrTrKrTKKK", .44, "l", .12, .09, .13, 2400),
    ("19:gong+.15", "20", ["Em"], M, "", 0, None, 0, 0, .10, 800), ("20", "20:and", ["Em"], M, WAR, .44, "l", .12, .11, .12, 2000), ("20:and", "20e", ["C", "D", "Em"], M, WAR, .52, "h", .12, .14, .17, 3000), ("21", "21:his", ["Em", "D"], M, WAR, .46, "l", .12, .12, .13, 2200), ("21:his", "21e", ["G"], M, FUN, .30, "u", .12, 0, .07, 1600),
    ("22", "23", ["C", "G", "D"], M, "T.KTT.KK", .50, "h", .13, .11, .20, 3700), ("23", "23:people", ["G"], M, "K.r.", .26, "u", .10, 0, .08, 1700), ("23:people", "23e", ["D", "G"], M, FUN, .30, "u", .12, 0, .07, 1700), ("24", "24:got", ["Am"], SL, "", 0, "l", .10, 0, .08, 1200),
    ("25", "25:still", ["Em", "F", "Em", "D"], FA, WAR, .54, "h", .12, .15, .16, 2600), ("25:now", "25e", ["G"], M, FUN, .30, "u", .12, 0, .07, 1700), ("26", "26:still", ["Em", "D"], FA, WAR, .54, "h", .12, .15, .15, 2600), ("26:now", "26e", ["G"], M, FUN, .30, "u", .12, 0, .07, 1700),
    ("27", "27:out", ["Am", "Em", "F", "B"], FA, WAR, .52, "h", .12, .14, .15, 2500), ("27:out", "28", ["G", "C"], M, FUN, .30, "u", .12, 0, .07, 1700), ("28", "28:me", ["Em", "B"], SL, "T..K", .40, "l", .10, 0, .12, 1400), ("28:me", "28:and:1", ["Em", "F", "dim"], M, "T.K.T.KK", .46, "l", .11, .11, .15, 1900),
    ("29", "29:the:1", ["C", "D"], SL, "", 0, "h", .08, 0, .10, 2000), ("29:the:1", "29e", ["G"], M, FUN, .30, "u", .12, 0, .07, 1700), ("30", "30:wait", ["Am"], SL, "", 0, "l", .09, 0, .08, 1300), ("30:wait", "30:you", ["C", "D"], M, MARCH, .34, "h", .11, 0, .13, 2500), ("30:you", "30e", ["G"], M, MARCH, .40, "h", .12, .08, .16, 3100),
    ("31", "31:and", ["C", "G", "D"], M, MARCH, .46, "h", .13, 0, .18, 3500), ("31:and", "32", ["Em", "dim"], SL, "K...", .24, None, 0, 0, .10, 900), ("32", "33", ["dim", "F"], SL, "K.......", .30, "g", .05, 0, .13, 1100), ("33", "33:and", ["Em"], SL, "", 0, "g", .05, 0, .09, 900), ("34", "34:and", ["Em", "C", "Am", "B"], SL, "K.....", .26, "g", .055, 0, .13, 1300, 6), ("34:and", "34e+.3", ["F", "Em"], M, "T.K.T.KK", .52, None, 0, .13, .20, 2000),
    ("35", "35:and:1", ["Am", "C"], SL, "K...", .24, "l", .10, 0, .11, 1600), ("36", "36:if", ["C", "G"], SL, "K..r", .24, "h", .10, 0, .12, 1900), ("36:if", "36e", ["Am", "C", "D"], SL, "K..r", .30, "h", .11, 0, .15, 2400), ("37", "37e", ["C", "D", "Em"], M, "T..KT.KK", .48, "h", .12, .09, .17, 2900), ("37e", "38", ["G", "C"], FA, WAR, .56, "h", .14, .12, .23, 4200),
    ("38", "38:he", ["Em", "dim"], M, WAR, .56, None, 0, .16, .20, 2300), ("38:he", "38:then", ["Em", "F", "Em", "Bb"], FA, WAR, .56, "h", .11, .16, .18, 2500), ("38:ducks+.1", "39", ["C", "D"], FA, WAR, .56, "h", .13, .14, .20, 3300), ("39", "39:we", ["Em"], FA, WAR, .56, None, 0, .16, .17, 2300), ("39:we", "39:he:1", ["C"], FA, MARCH, .52, "h", .13, .10, .18, 3300), ("39:he:1", "39:we:1", ["F"], FA, WAR, .56, None, 0, .16, .17, 2300), ("39:we:1", "39e+.2", ["D"], FA, MARCH, .54, "h", .13, .11, .20, 3500),
    ("40", "40:me", ["Em", "F", "dim"], .30, "T", .60, None, 0, .10, .20, 1500), ("41", "41:and", ["Am", "C"], M, "K.K.", .34, "l", .11, .08, .13, 1900), ("41:and", "41:milo", ["G"], SL, "", 0, "g", .06, 0, .07, 1500, 6), ("42", "42:left", ["G"], M, "r.r.", .24, "u", .12, 0, .06, 1600),
    ("43", "43:the:1", ["Em", "C"], SL, "K...", .28, None, 0, 0, .10, 1300), ("43:the:1", "43e", ["Am", "B"], SL, "T..K", .40, "l", .10, 0, .14, 1800), ("44", "44e", ["G", "C", "Em"], SL, WALTZ, .20, "g", .065, 0, .10, 1700, 6), ("45", "45:so", ["Am", "G"], SL, WALTZ, .18, "g", .06, 0, .09, 1600, 6), ("45:so", "46", ["C", "D"], SL, "K..K", .30, "g", .07, 0, .16, 2600),
    ("47", "47:when", ["Em"], M, "", 0, None, 0, 0, .24, 3300), ("47:when", "47:everybody", ["C", "D"], M, MARCH, .50, "h", .13, .10, .22, 3800), ("47:everybody", "48", ["G", "Em"], FA, WAR, .58, "h", .13, .13, .21, 3700), ("48", "48:everybody", ["C", "G", "D", "Em"], FA, WAR, .58, "h", .13, .14, .20, 3500), ("48:except", "48e", ["G"], M, "", 0, "u", .11, 0, .06, 1700),
    ("49", "49:he", ["F", "Em"], M, WAR, .56, None, 0, .15, .20, 2300), ("49:he", "50", ["dim"], SL, "K...", .30, "l", .09, 0, .11, 1200), ("50", "50:and", ["Em", "C", "D"], FA, WAR, .58, "h", .14, .16, .20, 3300), ("50:and", "50:thumb", ["B"], FA, WAR, .58, "h", .14, .16, .21, 3500), ("51e+.4", "51e+2.1", ["G", "C"], M, "", 0, "h", .11, 0, .24, 3700),
    ("52", "52:a", ["C"], M, "K.K.", .32, "h", .12, 0, .16, 2700), ("52:a", "52:and:1", ["G", "D"], M, MARCH, .46, "h", .13, .06, .20, 3500), ("52:and:1", "52e", ["C"], M, FUN, .30, "u", .12, 0, .07, 1700), ("53", "53:you", ["Am", "G", "C"], SL, WALTZ, .16, "g", .06, 0, .10, 1700, 6), ("53e", "54", ["C", "G"], SL, "", 0, "g", .06, 0, .15, 2300, 6),
    ("54", "54:so", ["Em", "C"], SL, "T..K", .30, None, 0, 0, .12, 1500), ("54:so", "54e+.5", ["G", "C"], M, FUN, .30, "u", .12, 0, .07, 1700), ("55", "55:its", ["G", "D"], M, FUN, .32, "u", .13, 0, .09, 2000), ("55:its", "56", ["C"], M, FUN, .28, "u", .12, 0, .07, 1700), ("56", "56:but", ["Em", "C", "D"], M, MARCH, .48, "h", .13, .09, .17, 3100), ("56:but", "57", ["G", "D"], M, MARCH, .44, "h", .13, 0, .17, 3300),
    ("57", "57:warn", ["G", "C", "D"], SL, WALTZ, .22, "g", .065, 0, .09, 1900, 6), ("57:warn+.5", "58", ["G"], M, FUN, .30, "u", .12, 0, .08, 1900), ("58", "58:duck", ["Em", "B"], SL, "T...", .34, "l", .09, 0, .12, 1200), ("58:duck", "58e", ["Em", "C"], M, "T..KT.KK", .44, "l", .11, .10, .14, 1900), ("58e", None, ["B"], M, "TKTKTKTT", .48, "h", .11, .10, .15, 2600)):
    play(*q)
S4 = .15
TH = [(64, 2), (67, 1), (71, 1), (69, 2), (67, 1), (64, 1), (62, 2), (64, 4)]                      # Milo's tune
TH2 = [(71, 2), (74, 1), (76, 1), (74, 2), (71, 1), (67, 1), (69, 2), (71, 4)]
GT = [(79, 2), (83, 1), (81, 2), (79, 1), (76, 2), (74, 1), (79, 3)]                                  # Grandma's waltz
sc = lambda s, st=S4, k=0: [(m + k, l * st) for m, l in s]
for a0, seq, g, v in (("3", sc(TH2[:5]), .05, "f"), ("7:you:1", sc(TH[:4]), .05, "f"), ("8", sc(TH), .05, "f"), ("11", sc(TH2[:5]), .05, "f"), ("12", sc(GT, SL), .07, "b"), ("13", sc(GT, SL), .07, "b"), ("13:we", sc(TH2[:6]), .05, "f"), ("14", sc(GT[:5], SL), .07, "b"), ("15", sc(GT, SL), .06, "b"), ("16:he", sc(TH[:4]), .05, "f"), ("17:and", sc(GT[:4], SL * 1.4, -3), .06, "b"),
                      ("23:people", sc(TH2[:5]), .05, "f"), ("25:now", sc(TH[:4]), .055, "f"), ("26:now", sc(TH2[:4]), .055, "f"), ("27:out:1", sc(TH[4:]), .05, "f"), ("29", sc(TH[:5], SL), .06, "f"), ("29:the:1", sc(TH[:4]), .05, "f"), ("30:wait", sc(TH2, S4), .055, "f"), ("32", sc(TH[:5], SL * 1.2, 12), .055, "b"), ("34", sc(GT, SL, -3), .07, "b"), ("36", sc(TH2, SL), .06, "f"),
                      ("41:and", sc(GT[:4], SL), .07, "b"), ("44", sc(GT, SL), .08, "b"), ("45", sc(GT[:5], SL), .07, "b"), ("45:so", sc(GT, S4, 0), .08, "b"), ("48:except", sc(TH[:4]), .055, "f"), ("53", sc(GT, SL, -3), .07, "b"), ("53e", sc(GT, SL * .9), .08, "b"), ("54:so", sc(TH2[:5]), .05, "f"), ("55", sc(TH), .055, "f"), ("57", sc(GT, SL), .08, "b"), ("57:warn+.6", sc(TH[:5]), .055, "f")):
    x = at(a0)
    for m, ln in seq: place(music, flute(m, ln + .12, g) if v == "f" else glock(m, g), x); x += ln
UPT, DNT = [(59, .16), (64, .7)], [(64, .3), (59, .3), (52, 1.1)]
EMP3 = [(40, .32), (47, .32), (46, .9)]
for a0, seq, g in (("0", [(52, .15), (59, .15), (64, .55)], .17), ("1:and", sc(TH[:5], S4, -12), .13), ("2", EMP3, .14), ("4:epic", [(60, .15), (64, .15), (66, .5)], .14), ("5", [(60, .15), (64, .15), (67, .30), (72, .8)], .16), ("6", EMP3, .20), ("6:only", [(40, .4), (46, .9)], .15), ("9:thumbs", UPT, .15), ("16", EMP3, .15), ("18", sc(TH[:5], S4, -12), .12), ("20:and", [(48, .3), (50, .3), (52, .3), (59, .7)], .17), ("21", [(52, .15), (55, .15), (59, .5)], .14),
                   ("22", [(60, .15), (64, .15), (67, .3), (72, .30), (74, .9)], .18), ("25", EMP3[:2], .16), ("26", [(52, .12), (59, .5)], .15), ("28:me", [(52, .3), (53, .3), (55, .3), (58, .6)], .15), ("30:you", [(55, .15), (59, .15), (62, .5)], .13), ("31:thumb", UPT, .16), ("34:and", EMP3, .20), ("37", [(48, .4), (52, .4), (55, .4), (59, .5)], .14), ("37e", [(55, .15), (59, .15), (62, .3), (67, .7)], .20),
                   ("38", EMP3, .20), ("38:he", [(52, .25), (53, .25), (58, .6)], .17), ("38:ducks", sc(TH[:4], FA, -12), .17), ("39:we", [(60, .12), (64, .3)], .16), ("39:we:1", [(62, .12), (66, .12), (69, .5)], .17), ("40", [(40, .5), (41, .5), (46, .8)], .20), ("43:the:1", [(45, .3), (52, .3), (51, .5)], .13), ("47", [(52, .14), (59, .14), (64, .14), (71, .8)], .19), ("47:everybody", [(55, .15), (59, .15), (62, .3), (67, .6)], .19), ("48", sc(TH, FA, -12), .18),
                   ("49", EMP3, .19), ("50", sc(TH2, FA, -12), .18), ("51", DNT, .20), ("51e+.4", [(55, .3), (59, .3), (62, .3), (67, 1.0)], .16), ("52:a", sc(TH2[:6], S4, -12), .15), ("56", sc(TH[:5], S4, -12), .14), ("56:but", [(55, .15), (59, .15), (62, .3), (67, .7)], .14), ("58:duck", EMP3, .14), ("58e", [(47, .3), (54, .3), (59, .6)], .15)):
    x = at(a0)
    for m, ln in seq: place(music, horn(m, ln + .25, g), x); place(music, horn(m - 12, ln + .25, g * .6), x); x += ln
for ns, a, b, g in (([52, 59, 64], "0", "1:and", .6), ([60, 64, 67, 72], "5", "5:nobodys", .7), ([52, 53, 59], "6", "6e", .8), ([52, 55, 61], "10:never", "10e", .35), ([52, 58, 61], "14:they", "14:mom", .4), ([60, 64, 67, 71], "22", "23", 1.0), ([52, 53, 58], "28:me", "28e", .7), ([64, 71], "28e+.1", "28e+1.6", .35), ([60, 64, 67], "31:id", "31:and", .6), ([52, 58, 61], "32", "33:and", .5), ([52, 55, 59], "34", "34:and", .5), ([53, 57, 60, 65], "34:and", "34e+.3", .9),
                    ([57, 60, 64], "36:if", "36e", .5), ([60, 64, 67, 71], "37", "37e", .7), ([55, 62, 67, 71], "37e", "38", 1.1), ([52, 58, 64], "38", "38:then", .8), ([60, 64, 67], "38:ducks", "39", .8), ([52, 53, 58], "40", "40:me", .9), ([60, 64, 67], "45:so", "46", .5), ([52, 59, 64, 71], "47", "47:when", 1.0), ([60, 64, 67, 72], "47:when", "48", 1.0), ([55, 59, 62, 67], "48", "48:except", .8), ([52, 58, 61], "49", "49:he", .8), ([59, 63, 66], "50", "50:thumb", .8), ([55, 62, 67, 71], "51e+.4", "51e+2.1", 1.1), ([60, 64, 67], "52", "52:and:1", .7), ([55, 59, 64], "53e", "54", .5)):
    choir(ns, at(a), at(b) - at(a), g * .28)
RISE = [(at(k) - ln, at(k)) for k, ln in (("5", .28), ("6", .24), ("19:gong", .4), ("20:and", .3), ("22", .3), ("25:hit", .25), ("26:slapped", .25), ("37e", .4), ("38:he", .3), ("38:he:1", .2), ("47", .3), ("47:falls", .4), ("50:thumb", .5), ("52:cracked", .4), ("56", .2))]
for t0, t1 in RISE:
    n = int(max(.2, t1 - t0) * SR); tt = np.linspace(0, 1, n)
    place(music, (lp(rng.standard_normal(n), 3500) * tt ** 3 * .08 + np.sin(2 * np.pi * np.cumsum(180 + 620 * tt ** 2) / SR) * tt ** 2 * .04).astype(np.float32), t0)
_hole = [("7e+.02", "8-.02", .15), ("8:even", "8e+.1", .12), ("10e-.1", "11-.05", .2), ("11:we-.03", "11e+.4", .05), ("18e+.05", "19:gong-.02", .0), ("19:gong", "20-.05", .35), ("23:sneezes-.05", "23e+.3", .15), ("24:got-.02", "24e+.4", .05), ("25:still-.04", "25:now-.04", .25), ("26:still-.04", "26:now-.04", .25), ("27:out-.03", "27:out:1-.05", .2), ("28e+.05", "28e+1.75", .10), ("29:toast-.03", "29e+.4", .10), ("30:said+.3", "30:wait-.03", .2), ("30e", "31-.05", .2),
         ("31:couldnt", "32-.05", .45), ("33:blinked-.05", "33e+.3", .05), ("35:stopped-.02", "35e+.65", .04), ("38:then-.02", "38:ducks-.03", .10), ("40:me+.05", "41-.05", .25), ("41:milo-.03", "41e+.25", .06), ("42:left-.03", "43-.05", .0), ("46", "47-.05", .0), ("48:except-.05", "48e+.3", .30), ("50:thumb+.1", "51-.05", .12), ("51:down+.55", "51e+.42", .2), ("52e-.1", "53-.05", .3), ("53:you-.04", "53e+.05", .05), ("57:warn-.03", "57:warn+.45", .15), ("58:problem+.4", "58:this-.05", .4)]
_g = np.ones(N, np.float32)
for a, b, v in _hole: i, j = int(at(a) * SR), int(min(DUR, at(b)) * SR); _g[i:j] = np.minimum(_g[i:j], v)
_g = np.interp(np.arange(N), np.arange(0, N, 48), np.convolve(np.pad(_g[::48], 40, "edge"), np.ones(61) / 61, "same")[40:-40][: len(range(0, N, 48))])      # 60 ms ramps
music *= _g.astype(np.float32)
i = int((DUR - .35) * SR); music[i:] *= np.linspace(1, 0, N - i).clip(0, 1)
music = reverb(music, 2.4, 0.28)
sfx = np.zeros(N, np.float32)
def thump(t0, g=.5):
    place(sfx, boom(g, 110, 45, .5), t0); place(sfx, noise_burst(.06, 400, 14, g * .5), t0)
def shimmer(t0, ln=1.2, g=.3, n=30):
    tinkles(sfx, t0, n, ln / 3, g)
def magic(t0, g=.06, f0=300, f1=1800, ln=.6):
    place(sfx, sweep(f0, f1, ln, g), t0); tinkles(sfx, t0 + ln * .5, 12, .15, g * 4)
def flap(t0, ln, rate=5, g=.08):
    x = t0
    while x < t0 + ln:
        place(sfx, noise_burst(.08, 300, 10, g * rng.uniform(.6, 1)), x); x += 1 / rate
def wind(t0, ln, g=.06):
    n = int(ln * SR); u = np.linspace(0, 1, n); x = bp(rng.standard_normal(n), 200, 1200) * (0.6 + 0.4 * np.sin(2 * np.pi * u * ln * .3))
    place(sfx, x * np.clip(u * 5, 0, 1) * np.clip((1 - u) * 5, 0, 1) * g, t0)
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
def pop(t0, g=.09):
    place(sfx, sweep(500, 900, .12, g), t0)
def growl(t0, ln=1.2, g=.3, f=70):
    roar(sfx, t0, ln, g, f * 1.5, f)
def mew(t0, g=.05):
    """tiny Grim: a short high growl that turns up at the end"""
    n = int(.34 * SR); u = np.linspace(0, 1, n); f = 420 + 260 * np.sin(np.pi * u) ** 2 + 30 * np.sin(2 * np.pi * 28 * u)
    place(sfx, lp(np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)), 1700) * np.sin(np.pi * u) * g, t0)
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
def spin(t0, ln, g=.2, r0=2.5, r1=4.5):
    x = t0
    while x < t0 + ln:
        whoosh(sfx, x + .25, g); x += 1 / (r0 + (r1 - r0) * (x - t0) / ln)
def munch(t0, k=4, g=.25):
    for i in range(k): place(sfx, noise_burst(.07, 500, 9, g), t0 + i * .19); place(sfx, boom(g * .5, 160, 90, .15), t0 + i * .19)
def tok(t0, g=.5, f=950):
    """two fingers on a forehead / on wood: a warm hollow knock"""
    n = int(.16 * SR); tt = np.arange(n) / SR; place(sfx, ((np.sin(2 * np.pi * f * tt) + .6 * np.sin(2 * np.pi * f * 1.52 * tt)) * np.exp(-tt * 46) * g * .5).astype(np.float32), t0); place(sfx, noise_burst(.03, 600, 16, g * .35), t0)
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
def drip(t0, g=.5):
    n = int(.5 * SR); tt = np.arange(n) / SR; f = 900 + 900 * np.clip(tt / .05, 0, 1) ** 2
    place(sfx, (np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 22) * np.minimum(1, tt / .003) * g).astype(np.float32), t0)
    for k in (1, 2, 3): place(sfx, (np.sin(2 * np.pi * np.cumsum(f * .98) / SR) * np.exp(-tt * 26) * np.minimum(1, tt / .003) * g * .4 ** k).astype(np.float32), t0 + k * .17)
def stone(t0, ln, g=.3):
    rumble(sfx, t0, ln, g); clatter(sfx, t0, int(12 * ln), ln / 3, g * .35)
def slither(t0, ln, g=.16):
    n = int(ln * SR); u = np.linspace(0, 1, n); tt = np.arange(n) / SR
    place(sfx, (bp(rng.standard_normal(n), 500, 3200) * (.55 + .45 * np.sin(2 * np.pi * 7 * tt)) * np.sin(np.pi * u) ** .5 * g).astype(np.float32), t0)
def bigbell(t0, g=.3, f=1.0, ln=4.0):
    """Pebble's bell: a deep strike note with a slow beating hum under it"""
    n = int(ln * SR); tt = np.arange(n) / SR
    x = sum(a * np.sin(2 * np.pi * h * f * tt + b) * np.exp(-tt * d) for h, a, d, b in ((98, .55, .45, 0), (98.7, .45, .5, 1), (196, 1, .8, 0), (233, .6, 1.1, 2), (294, .5, 1.4, 1), (392, .6, 1.8, 0), (523, .3, 2.6, 2), (784, .22, 3.6, 1), (1046, .12, 5, 0)))
    place(sfx, (x * np.minimum(1, tt / .003) * np.clip((ln - tt) / .4, 0, 1) * g * .55).astype(np.float32), t0); place(sfx, noise_burst(.05, 1200, 12, g * .4), t0)
def snore(t0, g=.3):
    n = int(.9 * SR); u = np.linspace(0, 1, n); place(sfx, (lp(np.sign(np.sin(2 * np.pi * np.cumsum(52 + 14 * u) / SR)), 420) * (.6 + .4 * np.sin(2 * np.pi * 23 * u)) * np.sin(np.pi * u) * g).astype(np.float32), t0); shh(t0 + .95, .7, g * .35, 400, 2600)
def giggle(t0, ln, f=520, g=.08, rate=7.5):
    """a hearty laugh: short 'ha' puffs with a vowel, that fall and start again"""
    x, k = t0, 0
    while x < t0 + ln:
        n = int(.6 / rate * SR); u = np.linspace(0, 1, n); f0 = f * (1.12 - .05 * (k % 6)) * (1 - .10 * u); ph = np.cumsum(f0) / SR
        s = 2 * (ph % 1) - 1; s = bp(s, 600, 1300) + .6 * bp(s, 220, 640) + .15 * bp(rng.standard_normal(n), 900, 3000); place(sfx, (s * np.sin(np.pi * u) ** .7 * g).astype(np.float32), x); x += 1 / rate; k += 1
def clink(t0, g=.12, f=2100):
    n = int(.5 * SR); tt = np.arange(n) / SR; place(sfx, (sum(np.sin(2 * np.pi * f * r * tt) * np.exp(-tt * d) for r, d in ((1, 12), (1.51, 18), (2.32, 26))) * g).astype(np.float32), t0)
def boing(t0, g=.12, f=150):
    n = int(.34 * SR); u = np.linspace(0, 1, n); place(sfx, (np.sin(2 * np.pi * np.cumsum(f * (1 + .9 * np.sin(np.pi * u) + .05 * np.sin(60 * u))) / SR) * np.exp(-u * 3) * g).astype(np.float32), t0)
def yelp(t0, ln=.6, g=.10, f=760):
    n = int(ln * SR); u = np.linspace(0, 1, n); tt = np.arange(n) / SR; ph = np.cumsum(f * (1 + .35 * np.sin(np.pi * np.clip(u * 1.5, 0, 1)) - .15 * u + .05 * np.sin(2 * np.pi * 14 * tt))) / SR; x = 2 * (ph % 1) - 1
    place(sfx, ((bp(x, 900, 2400) + .4 * bp(x, 400, 900)) * np.minimum(1, tt / .02) * np.clip((1 - u) * 5, 0, 1) * g).astype(np.float32), t0)
def mumble(t0, ln, g=.05, f=520):
    x, k = t0, 0
    while x < t0 + ln: yelp(x, .10, g, f * (1 + .12 * ((k * 3) % 4 - 1.5))); x += .15; k += 1
def ding(t0, g=.1): clink(t0, g, 1250); clink(t0 + .19, g * .5, 1250)
def breath(t0, ln=.9, g=.12): shh(t0, ln, g, 500, 2600)
def bighit(t0, g=1.4): place(sfx, boom(g, 100, 25, 2.6), t0); place(sfx, noise_burst(.45, 300, 8, g * .5), t0); clang(sfx, t0, g * .10)
place(sfx, lp(rng.standard_normal(N).astype(np.float32), 300) * 0.035, 0)
e = at
def coin(t0, g=.3): ting(sfx, t0, g); shimmer(t0, .5, g, 14)
def scribble(t0, n=4, g=.18):
    for k in range(n): shh(t0 + k * .11, .09, g, 1800, 7000)
def cast(t0, g=.4):
    """a rod is thrown: air, then the reel runs out"""
    whoosh(sfx, t0, g); reelsnd(t0 + .06, .5, g * .35, 60, 24)
def reelsnd(t0, ln, g=.12, r0=26, r1=26):
    """the ratchet of a fishing reel, r0..r1 clicks a second"""
    x, u = t0, 0.0
    while x < t0 + ln:
        place(sfx, noise_burst(.014, 1900, 10, g * rng.uniform(.7, 1.1)), x); u = (x - t0) / ln; x += 1 / (r0 + (r1 - r0) * u)
def tight(t0, ln, g=.05, f=300):
    """a line under tension: it creaks and sings higher and higher"""
    n = int(ln * SR); u = np.linspace(0, 1, n); ph = np.cumsum(f * (1 + .7 * u) * (1 + .01 * np.sin(2 * np.pi * 9 * u * ln))) / SR
    place(sfx, (lp(2 * (ph % 1) - 1, 2200) * u ** 1.3 * np.clip((1 - u) * 20, 0, 1) * g).astype(np.float32), t0); creak(sfx, t0 + ln * .4, g * 1.5)
def plop(t0, g=.3): drip(t0, g * .7); splash(sfx, t0, g, .5)
def bigsplash(t0, g=.8): splash(sfx, t0, g, 2.4); splash(sfx, t0 + .12, g * .7, 1.6); place(sfx, boom(g, 80, 32, 1.4), t0)
def splat(t0, g=.35):
    """what the seagull leaves behind"""
    n = int(.22 * SR); u = np.linspace(0, 1, n); place(sfx, (lp(rng.standard_normal(n), 1500) * np.exp(-u * 9) * 1.6 + np.sin(2 * np.pi * np.cumsum(420 - 260 * u) / SR) * np.exp(-u * 7) * .5) .astype(np.float32) * g, t0)
def drop(t0, t1, g=.10): place(sfx, sweep(1700, 700, max(.08, t1 - t0), g), t0); splat(t1)
def thunder(t0, g=1.0): place(sfx, noise_burst(.9, 300, 7, g * .7), t0); rumble(sfx, t0 + .05, 1.6, g, 38); cracks(sfx, t0, t0 + .12, 14, g)
def rain(t0, ln, g=.12): shh(t0, ln, g, 2200, 9000)
def snap_(t0, g=1.0): bighit(t0, 1.6 * g); clatter(sfx, t0, 10, .05, .4 * g); clang(sfx, t0, .16 * g)
def under(t0, ln, g=.2): bubbles(sfx, t0, ln, int(10 * ln), g * .4); place(sfx, (lp(rng.standard_normal(int(ln * SR)), 260) * g * 1.6 * np.hanning(int(ln * SR)) ** .4).astype(np.float32), t0)
def monster(t0, ln, g=.8): roar(sfx, t0, ln, g, 105, 38); roar(sfx, t0 + .05, ln * .8, g * .5, 170, 70)
def sea(t0, t1, g=.05):
    """small waves against the quay"""
    x = t0
    while x < t1: shh(x, 2.2, g * rng.uniform(.7, 1.2), 350, 2600); x += rng.uniform(1.4, 2.2)
def horngull(t0, k=2, g=.09):
    for i in range(k): gull(sfx, t0 + i * .55, g)
def gongs(t0, g=.6): bigbell(t0, g, .62, 4.0); bigbell(t0 + .01, g * .5, 1.31, 3.0); place(sfx, noise_burst(.9, 1500, 5, g * .16), t0)
def mob(t0, ln, g=.2): crowd(sfx, t0, ln, g)
def falls(t0, n=8, spread=.6, g=.5):
    """many people sit or fall down one after the other"""
    for k in range(n): thump(t0 + rng.uniform(0, spread), g * rng.uniform(.5, 1)); shh(t0 + rng.uniform(0, spread), .2, g * .3, 500, 3500)
def quack(t0, g=.10, f=310):
    n = int(.17 * SR); u = np.linspace(0, 1, n); ph = np.cumsum(f * (1.25 - .45 * u)) / SR; x = 2 * (ph % 1) - 1
    place(sfx, ((bp(x, 900, 1700) + .5 * bp(x, 2300, 3300)) * np.sin(np.pi * u) ** .5 * g * 2.4).astype(np.float32), t0)
def quacks(t0, ln, n, g=.06):
    for k in range(n): quack(t0 + rng.uniform(0, ln), g * rng.uniform(.4, 1), rng.uniform(240, 430))
def tock(t0, ln, every=.33, g=.05):
    """knitting needles"""
    x = t0
    while x < t0 + ln: clink(x, g, 3100); clink(x + .09, g * .6, 3500); x += every
def goldcreep(t0, ln, g=.3): shimmer(t0, ln, g, int(26 * ln)); place(sfx, sweep(900, 2100, ln, g * .10), t0); cracks(sfx, t0, t0 + ln, int(10 * ln), g * .4)
def eggs(t0, g=.6): shatter(sfx, t0, g * .8); shimmer(t0, 1.2, g, 46); thump(t0, g)
for a, b, g in (("0", "6", .06), ("7", "10", .05), ("20", "24", .10), ("25", "28", .09), ("37e", "39e", .10), ("56", "57", .10)): mob(e(a), e(b) - e(a), g)
wind(0, 12, .05); birds(e("12"), 9.5, .02); wind(e("41"), 6, .10)
# 1. the arena
gongs(.02, .5); cheer(sfx, .05, 2.0, .45); steps(sfx, e("1:and"), e("1:twelve"), .13, .4); stomp(.10, .5); whoosh(sfx, e("1:you") + .1, .7); bighit(e("1:battle") + .1, .9); clang(sfx, e("1:battle") + .1, .15)
stone(e("2"), 1.1, .5); magic(e("2:mystery") - .1, .09, 300, 1700, .8); shimmer(e("2:mystery"), 1.2, .5, 36); whoosh(sfx, e("2:when"), .6); gongs(e("2:gong") + .02, .7)
thump(e("3") + .02, .5); munch(e("3:cheese") - .1, 3, .2); mumble(e("3:talk"), .6, .05, 560); mumble(e("3:cheese") + .2, .4, .05, 820); boing(e("3:cheese"), .08, 260); whoosh(sfx, e("3:out") - .15, .6); thump(e("3:out") + .05, .7); ding(e("3:friends") + .1, .14); mumble(e("3:friends") - .2, .5, .04, 900)
thunder(e("4") + .05, 1.0); zap(sfx, e("4:lightning") - .05, .22); thunder(e("4:lightning"), 1.4); fire(sfx, e("4:epic") + .1, 1.6, .5); monster(e("4:dragon") - .15, 1.0, .8); fireball(sfx, e("4:dragon") + .1, .5)
fire(sfx, e("5"), 1.6, .4); bighit(e("5:sun"), 1.2); shimmer(e("5:sun"), 1.2, .6, 40); breath(e("5:hundred"), .6, .12); wind(e("5:nobodys"), 1.6, .15)
bighit(e("6") + .1, 1.6); stone(e("6"), 1.2, .6); zap(sfx, e("6:every"), .18); fire(sfx, e("6:every") + .2, 1.2, .4); thunder(e("6:once"), 1.1); shimmer(e("6:power"), 1.0, .5, 30); stomp(e("6:emperor"), 1.2); growl(e("6:has"), .9, .4, 45)
yelp(e("7:fall") - .1, .4, .07, 700); thump(e("7:fall") + .15, .9); place(sfx, sweep(1300, 260, .5, .09), e("7:powers")); pop(e("7:gone"), .22); boing(e("7:sandwich"), .11, 240); ding(e("7:sandwich") + .1, .14); munch(e("7:out"), 2, .2)
falls(e("8:sit") - .1, 14, .35, .55); creak(sfx, e("8:sit"), .09); thump(e("8:postman") + .1, .7); crickets(e("8e") - .05, 1)
wind(e("9"), 1.2, .15); thump(e("9:standing"), .5); stone(e("9:thumbs") - .2, .8, .5); ting(sfx, e("9:up") + .1, .3); cheer(sfx, e("9:up"), 1.0, .45); goldcreep(e("9:golden") - .1, .7, .5); ting(sfx, e("9:statue") + .1, .35)
shimmer(e("10"), 1.6, .4, 30); breath(e("10:so"), .5, .1); wind(e("10:we"), 2.2, .14); crickets(e("10:busy") + .1, 1)
quack(e("11:duck") + .02, .22); quack(e("11:won") + .12, .16, 340); mob(e("11:duck"), .6, .15); crickets(e("11:we") + .1, 3)
# 2. Grandma
gongs(e("12:gong") - .02, .55); thump(e("12:sat") + .25, .5); boing(e("12:down"), .06, 200); breath(e("12e"), .5, .08)
tock(e("13"), 2.0); creak(sfx, e("13") + .3, .06); creak(sfx, e("13") + 1.4, .06); steps(sfx, e("13:we"), e("13e"), .28, .35); creak(sfx, e("13:carry"), .09); creak(sfx, e("13:her") + .2, .07)
tock(e("14"), 1.7, .28); creak(sfx, e("14:knits"), .05); clink(e("14:blink"), .10, 2800); ting(sfx, e("14:blink") + .1, .14); boing(e("14:glasses"), .06, 230)
shimmer(e("15"), 1.0, .3, 20); whoosh(sfx, e("15:hes") + .2, .3)
for k in range(5): shh(e("15:sixty") + k * .11, .12, .16, 700, 3200)
stone(e("16"), 1.2, .5); growl(e("16:never"), .7, .3, 45); shh(e("16:sand") - .1, .7, .35); shh(e("16:everywhere") - .2, .9, .4); clatter(sfx, e("16:everywhere"), 6, .2, .1)
shimmer(e("17:twelve") - .05, .8, .5, 28); tock(e("17:and"), 1.0, .33); heart(e("17:wrong") + .1, .4); creak(sfx, e("17:sit"), .08); heart(e("17:down") + .2, .4)
whoosh(sfx, e("18:win") - .15, .5); thump(e("18:win"), .7); cheer(sfx, e("18:win") + .1, .5, .3); shh(e("18e") + .1, .5, .3, 500, 2600); thump(e("18e") + .5, .6); boing(e("18e") + .75, .06, 320); gongs(e("19:gong") - .02, 1.1); rumble(sfx, e("19:gong"), 1.2, .6, 40)
# 3. the battle
stomp(e("20:stamped") + .05, 1.4); stomp(e("20:foot"), .8); stone(e("20:whole") - .2, 1.4, 1.0); shh(e("20:street") - .2, 1.6, .6); clatter(sfx, e("20:stood"), 24, .5, .3); bighit(e("20:lion") - .1, 1.6); monster(e("20:lion"), 1.0, 1.1)
boing(e("21:giant") - .05, .15, 110); place(sfx, sweep(160, 520, .5, .14), e("21:giant") - .1); whoosh(sfx, e("21:hands"), .9); thump(e("21:hands") + .1, .8); boing(e("21:ears") - .3, .12, 300); flap(e("21:ears") - .1, .5, 9, .3)
suckin(e("22") - .05, .6, .4); bighit(e("22:sun") - .1, 2.0); fire(sfx, e("22:got"), 2.6, .8); shimmer(e("22:sun"), 1.6, .8, 60); falls(e("22e") + .15, 10, .5, .45); crowd(sfx, e("22:sun"), 1.2, .4)
fire(sfx, e("23"), 1.0, .3)
for k in range(9): clap_(e("23:clap") - .1 + k * .10, .25)
place(sfx, noise_burst(.25, 1400, 7, .5), e("23:sneezes") + .02); fireball(sfx, e("23:sneezes") + .05, .5)
for k in range(8): clap_(e("23:sneezes") + .35 + k * .09, .22)
magic(e("24:got") - .2, .07, 500, 1400, .3); place(sfx, sweep(1400, 220, .35, .09), e("24:nothing")); crickets(e("24:nothing") + .3, 1); pop(e("24:nothing") + .3, .12)
monster(e("25"), .7, 1.2); bighit(e("25:hit") + .06, 2.0); shh(e("25:slid") - .1, 1.0, .7); whoosh(sfx, e("25:slid"), 1.0); wood_crash(sfx, e("25:through") + .1, 1.2); shatter(sfx, e("25:through") + .12, .6); clatter(sfx, e("25:bakery"), 26, .4, .35); shh(e("25:bakery") + .1, .5, .4); breath(e("25:standing"), .4, .1); pop(e("25:bread") - .02, .22); ding(e("25:bread") + .1, .16)
whoosh(sfx, e("26:slapped") - .15, 1.2); clap_(e("26:slapped") + .06, 1.2); bighit(e("26:slapped") + .06, 1.8); shh(e("26:across"), 1.1, .7); whoosh(sfx, e("26:whole"), .9); wood_crash(sfx, e("26:village") - .1, .6); breath(e("26:standing"), .4, .1); place(sfx, sweep(1500, 700, .3, .08), e("26:hat") - .28); pop(e("26:hat") + .02, .24); boing(e("26:hat") + .06, .10, 250)
for k in range(4): whoosh(sfx, e("27:flying") - .15 + k * .22, .8); yelp(e("27:flying") - .1 + k * .24, .3, .06, 640 + 70 * k)
zap(sfx, e("27:were"), .2); thunder(e("27:flying"), .9); fireball(sfx, e("27:everywhere"), .5); monster(e("27:everywhere"), .6, .5)
for k in ("27:out", "27:out:1"): thump(e(k) + .05, 1.0); shh(e(k) + .05, .3, .3)
for k in ("27:sandwich", "27:sandwich:1"): ding(e(k), .15); pop(e(k) + .02, .2)
wind(e("28"), 2.0, .25); shh(e("28"), 1.4, .15); heart(e("28:me"), .5); heart(e("28:rico"), .5); fire(sfx, e("28:rico"), 1.9, .5); suckin(e("28:dropped") - .1, .9, .6); rumble(sfx, e("28:sun"), 1.0, 1.0, 30)
A = L1(28); place(sfx, sweep(2600, 2450, 1.5, .035), A + .05); heart(A + .35, .5); heart(A + 1.0, .5); bighit(A + 1.62, 2.8); fire(sfx, A + 1.6, 1.1, 1.0); rumble(sfx, A + 1.6, 1.4, 1.4, 26); shh(A + 1.7, 1.2, .5, 300, 3000)
wind(e("29"), 1.4, .2); clatter(sfx, e("29") + .4, 6, .3, .12); breath(e("29:standing"), .5, .12); pop(e("29:toast") - .02, .28); ding(e("29:toast"), .2); shh(e("29:toast") + .1, .5, .12, 3000, 9000); munch(e("29:toast") + .35, 1, .3)
breath(e("30") + .05, .4, .22); breath(e("30") + .5, .4, .2); ting(sfx, e("30:power") - .05, .25); shimmer(e("30:power"), .7, .4, 20); whoosh(sfx, e("30:fall") - .1, .5); thump(e("30:fall") + .18, 1.1); shh(e("30:fall") + .2, .5, .35)
# 4. the gold
stone(e("31"), .9, .6); ting(sfx, e("31:up"), .4); cheer(sfx, e("31:up"), 1.5, .55); shimmer(e("31:won"), .7, .5, 24); goldcreep(e("31:couldnt") - .2, 1.3, .55); wind(e("31:couldnt"), 2.2, .15); clink(e("31:feet") + .2, .2, 1900)
goldcreep(e("32") + .05, 1.0, .5); ting(sfx, e("32:gold"), .3); heart(e("32:gold") + .3, .5); wind(e("33"), 1.4, .12); heart(e("33:looked"), .5); clink(e("33:blinked") + .02, .18, 2500); heart(e("33e") + .05, .7)
shimmer(e("34"), 1.4, .3, 24); wind(e("34"), 2.4, .16); goldcreep(e("34:those:1"), 1.2, .6); heart(e("34:winners:1"), .6); giggle(e("34:and"), 1.6, 105, .32, 5); stone(e("34:and"), 1.6, .7); zap(sfx, e("34:powers") - .1, .24); thunder(e("34:powers"), 1.2)
shh(e("35:saw"), .4, .25); breath(e("35:feet"), .4, .14); steps(sfx, e("35:got") - .1, e("35:up") + .2, .16, .5); creak(sfx, e("35:up"), .08); goldcreep(e("35:and:1"), .5, .5); thump(e("35:stopped"), .8); ting(sfx, e("35:stopped") + .02, .3)
heart(e("35e") + .15, .5); steps(sfx, e("36"), e("36:last"), .26, .35); breath(e("36:one"), .4, .1); shimmer(e("36:next") - .1, .9, .35, 20); thump(e("36:you:1") + .05, .5)
for k in ("37:got", "37:got:1", "37:postman"): steps(sfx, e(k) - .05, e(k) + .2, .11, .5); thump(e(k) + .18, .8)
X = L1(37); stomp(X, 1.4); steps(sfx, X - .1, X + 1.2, .035, .5); rumble(sfx, X, 1.3, 1.0, 34); cheer(sfx, X + .1, 1.6, .9); eggs(X + .74, 1.0); bighit(X + .74, 1.6)
# 5. the Emperor
monster(e("38:screamed") - .1, 1.6, 1.6); roar(sfx, e("38:sit") - .05, 1.0, 1.0, 150, 60); rumble(sfx, e("38:screamed"), 1.4, 1.2, 30); magic(e("38:he") - .05, .12, 300, 1400, .4); thunder(e("38:lightning") - .02, 2.0); bighit(e("38:lightning"), 1.6)
for k in range(4): zap(sfx, e("38:lightning") + k * .08, .22)
fire(sfx, e("38:threw:1"), 1.0, .9); monster(e("38:threw:1"), .8, 1.1); wood_crash(sfx, e("38:dragon") + .30, 1.4); clatter(sfx, e("38:dragon") + .32, 30, .4, .4); quack(e("38:used") + .30, .26); quack(e("38:ducks") - .05, .3)
quacks(e("38:ducks") + .1, 1.7, 90, .10); rumble(sfx, e("38:ducks") + .2, 2.0, 1.3, 32); splash(sfx, e("38:ducks") + .5, .8, 2.0); stone(e("38:ducks") + .4, 1.6, .7)
for k in ("39:down", "39:down:1"): whoosh(sfx, e(k) - .25, 1.0); bighit(e(k) - .02, 1.3); falls(e(k), 10, .25, .7)
for k in ("39:up", "39:up:1"): steps(sfx, e(k) - .25, e(k) + .1, .05, .6); stomp(e(k) + .08, .7)
quacks(e("39"), 1.0, 14, .07); thunder(e("39:down:1") - .12, 1.4)
stone(e("40"), 1.4, 1.2); monster(e("40:got"), 1.0, .6); stomp(e("40:chair"), 1.3); wind(e("40:and"), 1.4, .5); place(sfx, sweep(300, 70, .8, .30), e("40:and")); SLAM = e("40:me") + .34; bighit(SLAM, 3.0); stomp(SLAM, 2.6); rumble(sfx, SLAM, 1.6, 1.4, 24); clatter(sfx, SLAM + .1, 30, .6, .35); shh(SLAM + .1, 1.4, .5, 300, 3000)
stone(e("41"), 1.0, .5); creak(sfx, e("41:dont"), .14); strain_ = [breath(e("41") + k * .4, .3, .14) for k in range(2)]; tock(e("41:and"), 1.0, .3, .06); creak(sfx, e("41:grandma"), .05)
steps(sfx, e("42:one"), e("42:step") + .1, .18, .5); boing(e("42:step"), .07, 280); FOOT = e("42:to") + .14; whoosh(sfx, FOOT - .12, 1.4); bighit(FOOT, 3.4); stomp(FOOT, 3.0); rumble(sfx, FOOT, .9, 1.6, 22)
for k in range(26): wood_crash(sfx, FOOT + .12 + .020 * k, .16) if k % 4 == 0 else clap_(FOOT + .12 + .020 * k, .22)
clatter(sfx, FOOT + .2, 40, .4, .4); crickets(FOOT + 1.0, 1); clink(FOOT + 1.25, .1, 1600)
wind(e("43"), 3.2, .2); stone(e("43"), .6, .3); shh(e("43:sand") - .1, .5, .3); creak(sfx, e("43:and"), .1); shh(e("43:sand:1"), .6, .35); growl(e("43:rules"), .9, .4, 42); heart(e("43:everybody"), .6)
# 6. Grandma stands up
creak(sfx, e("44") + .2, .07); clink(e("44:sixty"), .12, 2900); creak(sfx, e("44:been"), .07); wind(e("44"), 2.6, .12); thump(e("45:fell"), .5); shh(e("45:fell"), .4, .2); shimmer(e("45:so"), 1.2, .5, 34); place(sfx, sweep(180, 420, 1.1, .08), e("45:still"))
G = e("46"); wind(G, 1.0, .06); creak(sfx, G + .25, .10); heart(G + .3, .35); shh(G + .95, .5, .35, 700, 4000); tok(G + .93, .35, 260); ting(sfx, G + 1.0, .16); place(sfx, sweep(110, 240, 1.4, .10), G + 1.3); creak(sfx, G + 1.55, .12); shimmer(G + 1.4, 1.8, .55, 50)
swirl(sfx, G + 2.3, 1.5, .6); rumble(sfx, G + 2.3, 1.4, .8, 34); templebell(G + 2.3, .30); bighit(e("47") + .02, 1.8); swirl(sfx, e("47"), 1.4, .8); shimmer(e("47"), 2.4, .8, 80); templebell(e("47"), .4); wind(e("47"), 1.6, .4)
FD_ = e("47:falls"); bighit(FD_, 1.6); falls(FD_ - .05, 26, .8, .8); mob(FD_, .8, .4)
for k in range(5): wood_crash(sfx, e("48") + .35 + k * .16, .8)
stone(e("48"), 1.2, 1.0); clatter(sfx, e("48:village"), 40, .8, .4); creak(sfx, e("48:towers") - .1, .3); wood_crash(sfx, e("48:towers") + .45, 1.6); stomp(e("48:towers") + .45, 1.6)
for k in range(9): pop(e("48:ducks") - .02 + k * .035, .14); quack(e("48:ducks") + k * .045, .07, 300 + 20 * k)
falls(e("48:everybody"), 40, .6, .6); rumble(sfx, e("48:everybody"), .7, .7, 36); crickets(e("48:except") + .1, 1); wind(e("48:except"), 1.0, .14)
place(sfx, sweep(420, 80, .8, .26), e("49")); monster(e("49"), 1.0, 1.0); bighit(e("49:wall") - .12, 2.6); stomp(e("49:wall") - .12, 2.4); clatter(sfx, e("49:wall"), 30, .5, .4); creak(sfx, e("49:hung"), .24); stone(e("49:hung"), 1.6, .4); creak(sfx, e("49:thumb"), .28); heart(e("49:thumb") + .2, .5)
steps(sfx, e("50"), e("50:i:1") - .05, .10, .8); whoosh(sfx, e("50:over") - .1, .7); whoosh(sfx, e("50:jumped") - .1, 1.3); place(sfx, sweep(300, 900, .4, .10), e("50:jumped") - .1); TB = e("50:that") + .02; bighit(TB, 1.8); ting(sfx, TB, .3); wind(TB + .2, 1.2, .1)
creak(sfx, e("51"), .3); creak(sfx, e("51:down") + .1, .36); stone(e("51"), .9, .4); FL = L1(51) + .55 ; place(sfx, sweep(520, 60, 1.0, .30), FL - .75); monster(FL - .7, .8, .9); bighit(FL + .28, 3.6); stomp(FL + .28, 3.2); rumble(sfx, FL + .28, 1.8, 1.8, 20); shh(FL + .35, 1.7, 1.3, 400, 6000); shimmer(FL + .6, 1.4, .6, 50)
# 7. after
cracks(sfx, e("52:gold") - .1, e("52:cracked"), 30, .5); eggs(L0(52) + .55, .8); eggs(L0(52) + .75, .6); cheer(sfx, e("52:hundred") - .1, 1.6, .7); steps(sfx, e("52:hundred"), e("52:and:1"), .07, .5); eggs(e("52:and:1") + .47, .5); quack(e("52:duck") + .12, .26); flap(e("52:duck"), .5, 14, .25)
shimmer(e("53"), .8, .3, 18); breath(e("53:twelve"), .5, .12); boing(e("53:cheated") + .1, .06, 200); crickets(e("53:cheated") + .1, 1); clink(L1(53) + .15, .12, 2300); shh(L1(53) + .25, .4, .14, 400, 1800); birds(L1(53), 1.4, .03)
stone(e("54"), 1.0, .6); growl(e("54:fell"), .6, .3, 50); ding(e("54:sandwich") - .05, .16); munch(e("54:too") + .05, 5, .45); growl(L1(54) + .3, .4, .25, 90)
birds(e("55"), 2.0, .03); shh(e("55:sand"), .8, .3); shh(e("55:its") + .1, 1.4, .6); clatter(sfx, e("55:everywhere"), 10, .5, .12)
gongs(e("56") - .02, .5); zap(sfx, e("56:battle") - .1, .2); thunder(e("56:battle"), .8); fireball(sfx, e("56:turn"), .5); cheer(sfx, e("56:but"), 2.2, .7); ding(e("56:sandwiches") - .2, .16); ding(e("56:sandwiches") + .1, .18); shimmer(e("56:two"), 1.0, .5, 30)
birds(e("57"), 2.4, .03); steps(sfx, e("57"), e("57:herself"), .30, .3); creak(sfx, e("57:warn"), .10); WR = e("57:warn") + .5; bighit(WR + .1, 1.0); falls(WR, 22, .5, .8); clatter(sfx, WR + .1, 30, .4, .4); wood_crash(sfx, WR + .15, .9); crickets(WR + 1.0, 1)
wind(e("58"), 3.4, .24)
for k in range(5): tok(e("58") + .15 + k * .36, .4, 420); shh(e("58") + .15 + k * .36, .16, .22, 700, 3500)
heart(e("58:this"), .5); quack(e("58:duck") + .30, .2); steps(sfx, e("58:duck") + .1, e("58:duck") + .45, .035, .5); heart(e("58:wants"), .5); quack(e("58:again") + .12, .28); GO = L1(58) + .53; whoosh(sfx, GO - .15, .6); gongs(GO, 1.0)

voice = np.zeros(N, np.float32)
takes = {i: load(f"{FD}/voice/l{i}.wav") for i in lines}
for i, ln in lines.items():
    place(voice, takes[i], ln["from"])

def ride(x, amt, win=1.2, floor=.12):
    """even out a stem: slow gain that lifts quiet passages and holds back loud ones; real silences stay silent"""
    k = int(win * SR); e2 = np.sqrt(np.maximum(0, np.convolve(np.pad(x[::64] ** 2, (k // 128, k // 128), "edge"), np.ones(k // 64) / (k // 64), "same"))); e2 = np.interp(np.arange(len(x)), np.arange(len(e2)) * 64 - (k // 128) * 64, e2)
    ref = np.percentile(e2, 90); return (x * (ref / np.maximum(e2, ref * floor)) ** amt).astype(np.float32)
music = ride(music, .6)
sfx = ride(sfx, .5, .8, .06); sfx = np.tanh(sfx / np.percentile(np.abs(sfx), 99.7) * .9).astype(np.float32)
gain = float(sys.argv[1]) if len(sys.argv) > 1 else 0.0
norm = lambda x, p: x / (np.abs(x).max() + 1e-9) * p
for name, x, pk in (("voice", voice, .9), ("music", music, .5), ("sfx", sfx, .8)):
    wavfile.write(f"{FD}/voice/stem_{name}.wav", SR, norm(x, pk).astype(np.float32))
subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-y", "-i", f"{FD}/voice/stem_music.wav", "-i", f"{FD}/voice/stem_voice.wav", "-i", f"{FD}/voice/stem_sfx.wav",
                "-filter_complex", "[1]asplit=3[v][vk][vs];[0][vk]sidechaincompress=threshold=0.04:ratio=6:attack=20:release=350[m];[2][vs]sidechaincompress=threshold=0.05:ratio=2.6:attack=12:release=220[fx];"
                f"[m]volume=0.80[mm];[fx]volume=0.62[s];[v]volume=1.25[vv];[mm][s][vv]amix=inputs=3:normalize=0,volume={gain}dB,alimiter=limit=0.89:level=false[o]",
                "-map", "[o]", "-ar", "48000", "-ac", "2", f"{FD}/audio.wav"], check=True)
out = subprocess.run(["ffmpeg", "-nostdin", "-i", f"{FD}/audio.wav", "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr
print("loudness", [l for l in out.splitlines() if "I:" in l][-1].strip())

