"""Timeline + soundtrack for "Once a Year, We FORGET Each Other".

Places the narration lines with pauses, writes timeline.js (line times, the start of every word, captions) and
renders the score + sound effects + voice mix to audio.wav.
Run: python3 films/forget-year/sound.py [master_gain_dB] [--timeline]   (aim for about -14.5 LUFS; it prints the loudness)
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
_PAUSE = {1: .10, 2: .20, 3: .35, 4: .30, 5: .35, 6: .35, 7: .30, 8: .35, 9: .30, 10: .55, 11: .35, 12: .30, 13: .20, 14: .65, 15: .20, 16: .60, 17: .35, 18: .35, 19: .30, 20: 1.0, 21: .35, 22: .75, 23: .45, 24: 1.6, 25: .40,
          26: 1.2, 27: 1.2, 28: 2.6, 29: .45, 30: .40, 31: .35, 32: .95, 33: 2.4, 34: 1.1, 35: .55, 36: .55, 37: .30, 38: .35, 39: 2.8, 40: 2.2, 41: 2.1, 42: 1.9, 43: 1.2, 44: 1.2, 45: .25, 46: .35, 47: .35, 48: .45, 49: 1.1, 50: .45}
SEQ = [("P", 0.05, 0)] + [("L", i, _PAUSE.get(i, 0.2)) for i in range(1, len(TXT) + 1)]

YE, GY, BL, PU, RE, RB, OR = "#ffd23c", "#dfe6f0", "#5ab4ff", "#c884ff", "#ff5038", "#8affd0", "#ffb060"      # the colours of the scarves; orange = Mom
COLORS = {1: {"forgets": YE}, 2: {"twelve": YE, "lights": YE}, 3: {"nine": YE}, 4: {"scarf": YE, "strong": YE}, 5: {"family": GY, "horse": GY}, 6: {"street": BL, "house": BL}, 7: {"school": PU, "lightning": PU}, 8: {"prince": YE, "mountain": YE, "soup": YE}, 9: {"dark": RE, "hands": YE}, 10: {"baby": BL, "sofa": BL},
          11: {"opposite": YE, "nobody": RE}, 12: {"well": BL, "never": YE}, 14: {"mistake": RE}, 15: {"mom": OR, "pancakes": OR}, 16: {"burnt": OR}, 17: {"sneezed": BL, "ripped": RE}, 18: {"name": YE}, 19: {"midnight": RE, "first": RE, "tore": YE}, 20: {"me": YE, "pancakes": OR}, 21: {"hiding": YE}, 22: {"once": YE, "back": YE},
          23: {"mom": OR}, 24: {"remembered": YE}, 25: {"color": RB}, 26: {"eyes": RE}, 27: {"midnight": RE, "me": YE}, 28: {"painted": PU}, 29: {"first": RE, "me": YE}, 30: {"us": YE}, 31: {"prince": YE, "second": RE, "new": YE}, 32: {"church": BL, "third": RE, "baby": BL}, 33: {"four": RE, "five": RE, "six": RE}, 34: {"eleven": RE, "one": OR},
          35: {"mom": OR, "pan": OR}, 36: {"midnight": RE, "one": RE}, 37: {"everybody": YE}, 38: {"everybody": YE}, 39: {"pancake": OR}, 40: {"mine": RE}, 41: {"mom": OR}, 42: {"sorry": YE}, 43: {"everybody": YE}, 44: {"me": RE}, 46: {"prince": YE, "sofa": BL}, 47: {"brightest": RB}, 48: {"strange": OR, "burnt": OR}, 49: {"toby": YE}, 50: {"well": YE}}
RANKS = {5: "common", 6: "rare", 7: "epic", 8: "legendary"}          # only spoken: the captions leave them out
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
            if key == RANKS.get(v) and k <= 1:
                c["rank"] = True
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


# ---------------- score: a music box lullaby (the bedtime promise), plucked strings for the odd town, low brass and big drums for the Taker ----------------
L0, L1 = (lambda i: lines[i]["from"]), (lambda i: lines[i]["to"])
SLAM, BONK, STOP, TURN, YAWN, CRASH = L1(32) + .28, W(33, "wall"), W(34, "throwing") + .30, L1(36) + .10, L1(39) + .20, 143.55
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
Dm, Bb, F_, C_, Gm, A7, Am, Eb, Dim = [38, 50, 57, 62, 65], [34, 46, 53, 58, 65], [41, 53, 57, 60, 65], [36, 48, 55, 60, 64], [43, 55, 58, 62, 67], [45, 49, 55, 57, 64], [45, 52, 57, 60, 64], [39, 51, 55, 58, 63], [38, 44, 50, 53, 59]

# one row per scene: start, chords, seconds per chord, mood
#   sneaky = plucks and clops, home = music box and nylon string, big = brass drums and choir, fear = low drone and heartbeat, run = full drums and driving low string, still = nearly nothing
SCENES = [
    (0, [Dm, Bb, A7], .82, "big"), (L0(2), [Dm, Gm], 1.3, "sneaky"), (W(2, "siren"), [Dim, Eb], 1.0, "fear"), (W(2, "and"), [Dm, F_, Bb, C_], .75, "sneaky"), (L0(3), [Gm, A7], 1.2, "home"),
    (L0(4), [Dm, Gm, A7, Dm], 1.15, "sneaky"), (L0(5), [Bb, F_], .85, "big"), (W(5, "but"), [Gm, C_, F_, Bb], 1.05, "sneaky"), (L0(6), [Gm, Eb], .9, "big"), (W(6, "but"), [Gm, A7, Dm], 1.05, "sneaky"),
    (L0(7), [F_, C_, Bb], .9, "big"), (W(7, "but"), [Gm, Dm, Bb, C_], 1.3, "sneaky"), (L0(8), [Dm, Dim, Eb, A7], 1.6, "fear"), (L0(9), [Dm], 2.0, "big"),
    (L0(10), [F_, C_, Bb, C_], 1.05, "sneaky"), (L0(11), [F_, Am, Bb, C_], .9, "home"), (L0(12), [Dm, Bb], .7, "run"), (W(12, "i"), [F_, Am, Bb, F_], 1.0, "home"), (L0(13), [Bb, F_, Gm, C_], .86, "sneaky"),
    (L0(14), [Dm, Dim], 1.7, "still"), (L0(16), [Dim, Eb, Dm], 1.3, "fear"), (W(16, "then"), [Gm, Dm], 1.4, "still"),
    (L0(17), [Dm, Bb, F_, C_], .66, "run"), (L0(18), [Dim, Eb], 1.1, "fear"), (W(18, "now"), [Dm, Eb], .8, "big"), (L0(19), [Dm, Bb, Gm, A7], .75, "run"), (W(19, "now"), [Dim, Eb], .8, "big"),
    (L0(20), [F_, Bb, C_, F_], 1.1, "sneaky"), (L0(22), [Dm, Eb, A7], .8, "big"), (L0(23), [Dm, Dim], 1.6, "fear"), (L0(24), [Bb, F_, Gm, A7], .9, "home"), (L0(25), [Dm], 1.6, "still"), (L0(26), [Dm, Eb], .75, "fear"),
    (L0(28), [Dm, Gm, Bb, A7], .95, "home"), (L0(29), [Bb, C_], 1.4, "home"), (L0(30), [F_, C_, Bb, C_], .72, "big"), (L0(31), [Gm, A7], 1.2, "home"),
    (L0(32), [Dm, Bb, F_, C_], .66, "run"), (W(32, "what"), [Bb, C_], .8, "big"), (L0(33), [Dm, Bb, F_, A7], .66, "run"), (L0(34), [Gm, Eb, Dm, A7], .66, "run"), (L0(35), [Dim, Eb], 1.0, "fear"), (W(35, "and"), [Dm], 2.0, "still"),
    (L0(36), [Dm, Gm], 1.3, "home"), (TURN + .02, [F_, C_, Bb, C_], .72, "big"), (L0(37), [Dim, Eb], .9, "big"), (L0(38), [F_, C_], 1.2, "home"), (YAWN, [F_, Am, Bb, C_], .9, "lull"), (CRASH + .25, [F_], 1.0, "still"),
    (L0(40), [F_, Bb, C_], .9, "home"), (L0(41), [Gm, C_, Dm], .9, "sneaky"), (L0(42), [F_, Bb], .8, "sneaky"), (L0(43), [F_, C_, Bb, C_], 1.05, "home"), (L0(44), [F_, Am, Bb, C_], 1.05, "sneaky"), (L0(45), [Bb, C_, F_], .95, "big"),
    (L0(46), [F_, Am, Bb, C_], .95, "home"), (L0(47), [Bb, F_], .95, "lull"), (L0(48), [Dm, C_], .9, "sneaky"), (L0(49), [Dm, Gm, A7, Dm], .95, "sneaky"), (L1(49) + .02, [Dim], 3, "still"), (L0(50) + .05, [Dm, Dim], .9, "fear")]
AMP = {"sneaky": .055, "home": .06, "big": .15, "fear": .13, "run": .12, "still": .035, "lull": .07}
CUT_ = {"sneaky": 1300, "home": 1500, "big": 2800, "fear": 1200, "run": 2300, "still": 700, "lull": 1700}
def drums(t0, t1, pat, step, g):
    k = 0
    while t0 < t1 - .06:
        c = pat[k % len(pat)]; h = rng.uniform(.85, 1.05)
        if c == "K": kick(t0, g * h)
        elif c == "T": taiko(t0, g * h)
        elif c == "c": clop(t0, g * .6 * h)
        elif c == "b": brush(t0, g * .4 * h)
        k += 1; t0 += step
def scene(t0, t1, chords, sec, mood):
    ci, t, k = 0, t0, 0
    while t < t1 - .05:
        ch = chords[ci % len(chords)]; te = min(t1, t + sec); st = sec / 6 if mood != "run" else sec / 4; place(music, pad(ch, max(.4, te - t), AMP[mood], CUT_[mood], .12 if mood in ("big", "run") else .4, .5), t)
        up3 = [m + 12 for m in ch[2:]] + [ch[4] + 12]
        for j in range(int(round((te - t) / st))):
            x = t + j * st; a = .72 if j % 3 else 1
            if mood == "sneaky":
                if j % 2 == 0: place(music, uke(ch[[0, 2, 3][(j // 2) % 3]] + (12 if j == 0 else 0), .15 * a), x)
                else: place(music, uke(up3[(j // 2) % 4], .085), x)
            elif mood == "home": place(music, uke(up3[[0, 1, 2, 3, 2, 1][j % 6]] - 12, .085 * a), x); (j % 6 == 0) and place(music, glock(up3[2] + 12, .045), x)
            elif mood == "lull": place(music, glock(up3[[0, 2, 1, 2, 0, 1][j % 6]] + 12, .055 * a), x)
            elif mood == "big": place(music, harp(note(up3[[0, 1, 2, 3, 2, 1][j % 6]]), .10 * a), x)
            elif mood == "fear": (j % 3 == 0) and place(music, low(ch[0], .16, st * 1.8), x)
            elif mood == "run": place(music, low(ch[0] + [0, 12, 0, 7][j % 4], .15, st * .9), x); place(music, low(ch[0], .09, st * .4), x + st / 2)
        if mood == "big":
            for m in ch[1:4]: place(music, horn(m, min(1.1, te - t + .15), .055), t)
            choir(ch[1:], t, te - t + .3, .22)
        if mood == "fear": choir(ch[:3], t, te - t + .3, .20)
        if mood == "run": choir(ch[1:4], t, te - t + .2, .14)
        t = te; ci += 1
    if mood == "sneaky": drums(t0, t1, "K.cb..c.", sec / 8, .24)
    elif mood == "big": drums(t0, t1, "T..T.K", sec / 6, .46)
    elif mood == "fear": drums(t0, t1, "TT......", sec / 8, .34)
    elif mood == "run": drums(t0, t1, "TbKcTKKc", sec / 8, .46)
    elif mood == "home": drums(t0, t1, "b..b..", sec / 6, .12)
for i, (t0, ch, sec, mood) in enumerate(SCENES): scene(t0, SCENES[i + 1][0] if i + 1 < len(SCENES) else DUR, ch, sec, mood)
# the lullaby: Tess's tune, first by her bed, then small when the hero remembers, then huge at bedtime
LUL = [(69, .5), (72, .25), (69, .5), (72, .25), (69, .25), (72, .25), (77, .5), (76, .5), (74, .5), (72, .75)]
def tune(t0, seq, k, g, v, up=0):
    for m, l in seq:
        n = m + up; place(music, glock(n + 12, g) if v == "g" else flute(n, l * k + .12, g) if v == "f" else horn(n - 12, l * k + .2, g), t0); t0 += l * k
tune(W(12, "i") + .1, LUL, 1.0, .085, "g"); tune(W(24, "ill"), LUL[:7], .8, .085, "g"); tune(L0(29), LUL[:7], .85, .06, "f"); tune(L0(30), LUL, .62, .11, "h"); tune(L0(30), LUL, .62, .05, "f", 12)
tune(TURN + .1, LUL, .85, .13, "h"); tune(TURN + .1, LUL, .85, .06, "f", 12); tune(L0(38), LUL[:6], .8, .085, "g"); tune(YAWN, LUL, .62, .10, "g"); tune(L0(43), LUL, .8, .055, "f"); tune(L0(46), LUL, .85, .055, "f"); tune(L0(47), LUL[:8], .7, .09, "g"); tune(L0(48), LUL[:5], .8, .05, "g")
# the Taker: three heavy falling steps
def tak(t0, k=1.0, g=.16):
    for m, l in ((50, .33), (46, .33), (45, .8)): place(music, horn(m, l * k + .2, g), t0); place(music, horn(m - 12, l * k + .2, g * .8), t0); t0 += l * k
for t0, k, g in ((0, .9, .18), (L0(8), 1.0, .14), (W(8, "one", 1), 1, .10), (L0(9), 1.2, .18), (W(15, "gone"), .6, .14), (W(18, "now"), .8, .16), (W(19, "now"), .8, .16), (L0(22), .5, .15), (W(22, "all"), .9, .18), (L0(23), 1, .14), (L0(32), .6, .13), (L0(35), .9, .14), (L0(37), .8, .16)): tak(t0, k, g)
for t1, ln in ((L0(2), .3), (L0(5), .35), (L0(6), .3), (L0(7), .4), (L0(9), .4), (W(18, "now"), .3), (L0(22), .4), (W(22, "all"), .4), (L0(30), .6), (L0(32), .4), (STOP, .5), (W(35, "his"), .4), (L0(37), .3), (L0(45), .4)):
    n = int(ln * SR); tt = np.linspace(0, 1, n)
    place(music, (lp(rng.standard_normal(n), 3500) * tt ** 3 * .08 + np.sin(2 * np.pi * np.cumsum(180 + 620 * tt ** 2) / SR) * tt ** 2 * .04).astype(np.float32), t1 - ln)
_tt = np.arange(N) / SR
# (from, to, level): the holes for the jokes, the frozen town and the key that turns
_q = [(0, 1)]
for a, b, v in sorted([(W(4, "my") - .05, W(4, "he"), .7), (W(6, "sat") - .1, L1(6) + .05, .25), (W(7, "grandma"), L1(7) + .1, .3), (W(10, "like") + .2, L1(10) + .1, .3), (W(11, "myself"), L1(11) + .1, .3), (L0(14), L1(14), .5), (L0(15) - .1, L1(15) + .4, .12), (L1(16), L0(17) - .1, .08),
                       (W(21, "high") + .35, L0(22) - .06, .06), (W(25, "no") - .1, L1(25) + .2, .12), (L1(26) + .15, L0(28) - .1, 0), (W(31, "not"), L1(31) + .1, .4), (SLAM - .28, SLAM - .02, .1), (W(33, "thats") - .1, BONK + .5, .2), (W(34, "no") - .1, STOP - .02, .25), (W(35, "and"), L1(35) + .2, .06),
                       (W(36, "and"), TURN, .10), (W(38, "its"), L1(39) + .1, .35), (CRASH, CRASH + .7, .3), (W(40, "i") - .05, L1(40), .5), (W(41, "mayor") - .1, L1(41) + .1, .35), (W(42, "couch") - .05, L1(42) + .3, .2), (W(44, "that"), L1(44) + .1, .3), (W(48, "i"), L1(48) + .1, .15), (W(49, "just"), L1(49) + .3, .12)]):
    _q += [(a, _q[-1][1] if _q[-1][1] == 1 else 1), (a + .05, v), (max(a + .06, b - .04), v), (b, 1)]
_q = sorted(_q, key=lambda q: q[0])
music *= np.interp(_tt, [a for a, _ in _q], [b for _, b in _q]).astype(np.float32)
i = int((DUR - .35) * SR); music[i:] *= np.linspace(1, 0, N - i).clip(0, 1)
music = reverb(music, 2.4, 0.28)
_i, _j = int((L1(26) + .25) * SR), int((L0(28) - .1) * SR); music[_i:_j] *= .04           # time stands still: no reverb tail either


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
place(sfx, lp(rng.standard_normal(N).astype(np.float32), 300) * 0.025, 0)
def tiny(t0, g=.09, f=1500):
    """a very small voice: a high reedy chirp of two syllables"""
    yelp(t0, .14, g, f); yelp(t0 + .16, .18, g, f * .82)
def grow(t0, g=1.0):
    """'Bigger': air is sucked in, then stone, brick and wind climb up"""
    suckin(t0 - .30, .32, .4 * g); bighit(t0 + .03, 1.4 * g); place(sfx, sweep(70, 320, .8, .16 * g), t0); stone(t0 + .05, .8, .6 * g); clatter(sfx, t0 + .05, 26, .28, .22 * g); shimmer(t0 + .1, .9, .4 * g, 26)
def shrink(t0, g=.12):
    place(sfx, sweep(1500, 260, .5, g), t0); pop(t0 + .46, g)
def coin(t0, g=.3): ting(sfx, t0, g); shimmer(t0, .5, g, 14)
def cable(t0, g=.35):
    """a cable shoots out and bites: a hiss of wire and a click"""
    whoosh(sfx, t0, g); zap(sfx, t0, g * .12); tok(t0 + .16, g * .8, 1500); place(sfx, sweep(700, 2100, .18, g * .12), t0)
def scribble(t0, n=4, g=.18):
    for k in range(n): shh(t0 + k * .11, .09, g, 1800, 7000)
def goldcut(t0, g=1.0): cut(t0 - .10, .5 * g); coin(t0 + .02, .5 * g); shimmer(t0, 1.0, .7 * g, 40); magic(t0 + .05, .09 * g, 400, 1600, .6)
def siren(t0, ln, g=.12, cyc=1.6, far=False):
    """the horn on the lamp posts: two reeds that climb and fall together"""
    n = int(ln * SR); tt = np.arange(n) / SR; f = 330 + 210 * (.5 - .5 * np.cos(2 * np.pi * tt / cyc)) ** .8; ph = 2 * np.pi * np.cumsum(f) / SR
    x = sum(np.sin(k * ph) / k for k in range(1, 7)) + .7 * sum(np.sin(k * ph * 1.006) / k for k in range(1, 6)); x = lp(np.tanh(x), 900 if far else 2400)
    place(sfx, (x * np.clip(tt / .12, 0, 1) * np.clip((ln - tt) / .35, 0, 1) * g).astype(np.float32), t0)
def shutter(t0, g=.3):
    """a steel shutter rolls down and bangs"""
    clicks(sfx, t0, t0 + .30, 46, g * .4); shh(t0, .32, g * .4, 700, 4000); thump(t0 + .32, g * 1.3); clang(sfx, t0 + .32, g * .35)
def jingle(t0, ln=.8, g=.10, rate=16):
    """a coat full of keys"""
    x = t0
    while x < t0 + ln: clink(x, g * rng.uniform(.3, 1), rng.uniform(2300, 5200)); x += rng.exponential(1 / rate)
def tokey(t0, g=.3):
    """a thing folds up into a key: air in, a click, a ring"""
    suckin(t0 - .22, .22, g * .8); tok(t0, g, 1800); clink(t0 + .02, g * .7, 2600); clink(t0 + .10, g * .4, 3900); shimmer(t0, .5, g * .6, 12)
def step(t0, g=.8): stomp(t0, g); jingle(t0 + .03, .5, .07 * g + .03, 18)
def page(t0, g=.25): shh(t0, .16, g, 1400, 7000); tok(t0 + .12, g * .5, 420)
def tick(t0, t1, g=.10, every=.5):
    k = 0
    while t0 < t1: tok(t0, g, 2600 if k % 2 else 2100); t0 += every; k += 1
def pew(t0, col, g=1.0):
    """a rank is taken or won: a hit with its own colour of sparkle"""
    bighit(t0, .8 * g); magic(t0, .08 * g, *col, .5); shimmer(t0, 1.0, .5 * g, 30)
BLU, PUR, GLD, GRY = (300, 1500), (900, 250), (600, 2400), (250, 700)
# 1-3. the hook, the siren, the power
siren(0, 2.4, .10); step(.04, 1.0); step(W(1, "one") + .43, 1.3); rumble(sfx, .2, 2.0, .5, 36); roar(sfx, W(1, "one") + .2, 1.0, .3, 120, 52)
for k in range(8): shh(W(1, "has") + k * .11, .08, .16, 2400, 8000)
bigbell(W(2, "eight"), .4, 1.0, 2.2); siren(W(2, "siren") - .1, 1.7, .22, 1.5)
for k in range(5): shutter(W(2, "siren") + .15 + k * .17, .28)
clang(sfx, W(2, "you") + .38, .22); thump(W(2, "you") + .38, .4); page(W(2, "break") - .2, .4); shh(W(2, "break") + .1, .3, .4, 900, 8000); pop(W(2, "rule"), .10); magic(W(2, "get"), .10); wind(W(2, "get"), 1.0, .25); pew(W(2, "get") + .1, GLD, .8)
page(L0(3) + .15, .3); shh(L0(3) + .4, .35, .22); clink(W(3, "stays"), .2, 1500); yelp(W(3, "broken"), .35, .06, 700); thump(W(3, "forever") + .05, .8); bigbell(W(3, "forever") + .02, .25, .9, 2.0)
# 4-7. the ranks
pew(L0(4), GRY); crickets(W(4, "you") + .25, 2); [tok(W(4, w) + .02, .4, 700 + 150 * k) for k, w in enumerate(("my", "been", "for", "years"))]
n = int((L0(5) - W(4, "he")) * SR); _u = np.arange(n) / SR; place(sfx, ((bp(rng.standard_normal(n), 300, 3000) * .5 + .25 * lp(np.sign(np.sin(2 * np.pi * 116 * _u)), 900)) * np.clip(_u / .15, 0, 1) * np.clip((n / SR - _u) / .2, 0, 1) * .22).astype(np.float32), W(4, "he")); clatter(sfx, W(4, "the"), 9, .2, .2)
pew(L0(5) + .4, BLU); whoosh(sfx, L0(5) + .5, .8); wind(W(5, "you"), 1.0, .4); flap(W(5, "you"), .8, 13, .10); yelp(W(5, "but") + .1, .35, .06, 420); wind(W(5, "but"), 1.4, .12); shh(W(5, "kite"), .4, .25); flap(W(5, "out"), .7, 9, .14); birds(W(5, "dad"), 1.6, .03); creak(sfx, W(5, "tie"), .14); creak(sfx, W(5, "table"), .12); boing(W(5, "dinner") + .1, .08, 200); clink(W(5, "dinner") - .1, .1, 2400)
pew(L0(6) + .15, PUR); magic(W(6, "right") + .05, .10, 900, 300, .5); whoosh(sfx, W(6, "through"), .5); magic(W(6, "through", 1) - .05, .07, 900, 300, .3); thump(W(6, "chairs") + .02, 1.0); wood_crash(sfx, W(6, "chairs"), .16); crickets(W(6, "sat") + .1, 3)
pew(L0(7), GLD); place(sfx, sweep(1400, 90, .5, .16), W(7, "freeze") - .2); tick(L0(7) + .2, W(7, "freeze"), .2, .25); shimmer(W(7, "freeze"), 1.0, .3, 14); breath(W(7, "birthday") - .1, .5, .3); tick(W(7, "hes"), W(7, "for"), .10, .4); scribble(W(7, "sixty"), 2); tok(W(7, "grandma") - .02, .5, 1300); shh(W(7, "grandma"), .10, .35, 2000, 9000); clicks(sfx, W(7, "for"), L0(8), 18, .03)
# 8-10. the Taker and the mayor
step(L0(8) + .05, 1.0); suckin(L0(8) - .3, .3, .4); clang(sfx, W(8, "whats"), .14); jingle(W(8, "whats"), 1.4, .08); step(W(8, "only") + .22, .9); step(W(8, "only") + .97, .9); jingle(W(8, "one", 1), .5, .06)
_b = W(8, "one", 1) + .5; clink(_b - .3, .10, 1900); tokey(_b, .45); jingle(W(8, "but"), 1.6, .09); growl(W(8, "enough") - .2, 1.0, .3, 48); step(L0(9) + .05, 1.2); bighit(W(9, "taker") - .08, 1.7); jingle(W(9, "taker"), 1.0, .14, 24)
birds(L0(10), 4.5, .035); ding(L0(10) + .4, .14); steps(sfx, W(10, "and") - .1, W(10, "last"), .3, .3); creak(sfx, W(10, "new"), .12); thump(W(10, "couch") + .05, .5); boing(W(10, "ours") + .1, .07, 140); crickets(W(10, "ours") + .25, 1)
# 11-13. the good kid, the promise, Grandma
for k in range(3): ting(sfx, L0(11) + .14 + k * .18, .16)
ding(W(11, "never"), .10); tok(W(11, "not"), .3, 900); scribble(W(11, "gave") - .1, 6, .22); thump(W(11, "detention") - .05, .4); tick(W(11, "myself"), L0(12), .12, .3)
siren(L0(12), 1.4, .07); crowd(sfx, L0(12), 1.5, .3); cheer(sfx, L0(12) + .1, 1.3, .3); shh(W(12, "put"), .35, .16, 600, 3000); ting(sfx, W(12, "ill"), .10); clicks(sfx, W(12, "wake") + .1, W(12, "wake") + .16, 20, .2); place(sfx, sweep(420, 300, .2, .03), W(12, "up"))
clang(sfx, W(13, "colander") + .10, .24); cheer(sfx, W(13, "and"), 1.6, .22)
_t = W(13, "jumped") - .1
while _t < L0(14) - .2: boing(_t, .17, rng.uniform(120, 170)); creak(sfx, _t + .05, .08); _t += .42
giggle(W(13, "bed"), .8, 560, .07, 8); clatter(sfx, W(13, "furniture"), 8, .2, .15)
# 14-16. the door is gone
place(sfx, sweep(520, 120, 1.4, .10), L0(14)); wind(L0(14), 4.5, .14); clang(sfx, W(14, "went") + .1, .10); tokey(W(14, "and") + .5, .5); wind(L0(15), 1.6, .16); creak(sfx, L0(15) + .1, .10); tok(W(15, "gone") + .02, .5, 300); step(W(15, "gone") + .12, .9)
tokey(W(16, "a") + .02, .5); jingle(W(16, "he", 1), .5, .06); step(W(16, "he", 1) + .1, .7); wood_crash(sfx, W(16, "a", 1) - .08, .35); tokey(W(16, "a", 1) + .02, .55); heart(W(16, "then"), .5); heart(W(16, "then") + .45, .5); creak(sfx, W(16, "then") + .1, .12)
tokey(W(16, "tess") + .14, .7); clink(L1(16) + .38, .30, 2100); clink(L1(16) + .52, .16, 2300); clink(L1(16) + .62, .08, 2400); breath(L1(16) + .55, .45, .14)
# 17-19. Dad, the teacher
creak(sfx, L0(17) + .2, .2); shh(L0(17) + .45, .45, .25, 500, 3000); thump(L0(17) + .86, .4); whoosh(sfx, L1(17) + .1, 1.0); wind(L1(17) + .05, .8, .5); flap(L1(17) + .1, .6, 16, .14); bighit(L1(17) + .77, 2.2); wood_crash(sfx, L1(17) + .8, .9); jingle(L1(17) + .8, .7, .16, 30); clatter(sfx, L1(17) + .85, 26, .3, .3)
suckin(L0(18) - .1, .25, .5); pew(L0(18) + .12, BLU); yelp(L0(18) + .3, .5, .09, 430); whoosh(sfx, W(18, "now") + .35, 1.0); bighit(W(18, "now") + .38, 1.6); jingle(W(18, "now") + .4, 1.0, .13, 24); wind(W(18, "fly") - .2, 1.0, .35)
magic(L0(19) + .2, .12, 900, 300, .5); wood_crash(sfx, L0(19) + .25, .3); yelp(L0(19) + .3, .4, .07, 900); suckin(W(19, "one") - .02, .22, .5); pew(W(19, "one") + .22, PUR); magic(W(19, "now") + .3, .10, 900, 200, .6); step(W(19, "now") + .4, .9); jingle(W(19, "now") + .4, .8, .12); wood_crash(sfx, W(19, "now") + .38, .3)
# 20-22. Blake
steps(sfx, L0(20), W(20, "his"), .27, .4); cheer(sfx, L0(20), 1.4, .24); ting(sfx, W(20, "his") + .15, .25); clink(W(20, "sunglasses") + .15, .12, 3000); cheer(sfx, W(20, "he"), .7, .3); giggle(W(20, "he"), .5, 520, .05); ting(sfx, W(20, "got") + .1, .25); suckin(W(20, "he", 1), 1.2, .35); tick(W(20, "he", 1), L0(21), .16, .22); shimmer(W(20, "raised"), 1.3, .5, 40)
step(L0(21) + .3, .7); whoosh(sfx, W(21, "high") - .1, .8); clap_(W(21, "high") + .12, 1.4); thump(W(21, "high") + .12, 1.2); place(sfx, noise_burst(.9, 700, 5, .12), W(21, "high") + .15); crickets(W(21, "high") + .55, 2); pop(W(21, "five") + .5, .10)
for k, (w, c) in enumerate((("rare", BLU), ("epic", PUR), ("legendary", GLD))): pew(W(22, w), c, 1.1 + .2 * k); step(W(22, w) + .05, 1.0 + .2 * k); stone(W(22, w) + .1, .4, .5 + .15 * k); jingle(W(22, w) + .1, .5, .12, 24)
bighit(W(22, "all") + .1, 2.4); roar(sfx, W(22, "all") + .1, 1.3, .7, 110, 42); scream(W(22, "all") + .3, .8, .2); rumble(sfx, W(22, "all"), 1.6, .8, 32)
# 23-27. no, thank you
rumble(sfx, L0(23), 1.6, .6, 34); step(L0(23) + .35, 1.2); creak(sfx, L0(23) + .6, .2); growl(W(23, "he") + .1, 1.0, .22, 46); siren(L0(23), 3.4, .05, 1.8, True); jingle(W(23, "come"), 1.0, .06); clink(W(23, "get"), .16, 2400); heart(W(23, "her"), .4)
wind(L0(24), 1.2, .14); shimmer(W(24, "ill") - .1, 1.4, .25, 16); breath(L0(25) - .15, .4, .12); ting(sfx, W(25, "thank"), .16)
for k in range(5): growl(L0(26) + k * .13, .16, .5, 78 - 4 * k)
_f = W(26, "stopped"); tick(L0(26), _f + .3, .18, .22); place(sfx, sweep(1600, 60, .55, .22), _f + .05); bighit(L1(26) + .10, 1.2); shimmer(L1(26) + .1, .6, .3, 12)
_nose = W(27, "scratched"); shh(_nose + .02, .10, .5, 2200, 7000); shh(_nose + .22, .10, .5, 2200, 7000); shh(_nose + .42, .10, .5, 2200, 7000); boing(L1(27) + .14, .07, 230)
# 28-31. the last one left
for k in range(6): page(L0(28) + .1 + k * .28, .22); clang(sfx, L0(28) + .16 + k * .28, .03)
crowd(sfx, L0(28), 2.6, .14); thump(W(28, "except"), .5); heart(W(28, "me"), .4); wind(L0(29), 3.4, .22)
for k in range(9): page(L0(29) + .1 + k * .24, .16 + .02 * k)
suckin(L0(30) - .6, .6, .5); pew(L0(30) + .02, GLD, 1.5); shimmer(L0(30), 2.0, 1.0, 90); choir([65, 69, 72, 77], L0(30), 1.8, .5)
for k in range(8): page(W(30, "and") + k * .14, .18); tok(W(30, "and") + .06 + k * .14, .2, 900 + 90 * k)
ting(sfx, W(31, "never"), .12); tok(W(31, "small"), .12, 2200); ting(sfx, W(31, "one", 0) + .1, .06)
# 32-34. what goes up, that's a wall, no throwing
whoosh(sfx, L0(32) + .1, 1.1); wind(L0(32), 1.0, .5); jingle(L0(32), 1.0, .16, 30); roar(sfx, L0(32) + .1, .9, .5, 150, 70); tok(W(32, "what"), .3, 900); place(sfx, sweep(1500, 160, SLAM - W(32, "come"), .14), W(32, "come"))
bighit(SLAM, 2.6); stone(SLAM, .8, 1.0); jingle(SLAM + .02, .9, .22, 40); clatter(sfx, SLAM + .1, 30, .3, .35)
step(L0(33) + .1, 1.1); step(L0(33) + .5, 1.1); magic(W(33, "through"), .12, 900, 250, .5); wood_crash(sfx, W(33, "house") - .1, .3); bighit(BONK + .02, 2.2); clang(sfx, BONK + .03, .55); bigbell(BONK + .03, .35, 1.7, 2.0); clatter(sfx, BONK + .2, 16, .2, .3); creak(sfx, BONK + .6, .24); giggle(BONK + .5, .4, 620, .05)
stone(L0(34), 1.0, 1.1); bigbell(W(34, "clock"), .5, 1.0, 2.4); bigbell(W(34, "tower") + .3, .4, .94, 2.4); wood_crash(sfx, W(34, "ripped"), .6); whoosh(sfx, W(34, "threw"), 1.2); wind(W(34, "threw"), 1.2, .55); place(sfx, sweep(900, 220, 1.0, .10), W(34, "threw")); place(sfx, sweep(220, 900, .16, .16), STOP - .08); boing(STOP + .04, .20, 110); ting(sfx, STOP + .05, .2)
whoosh(sfx, L1(34) + .1, 1.1); bigbell(L1(34) + .15, .25, 1.1, 1.0); bighit(L1(34) + .55, 2.0); bigbell(L1(34) + .56, .5, .8, 2.4); clatter(sfx, L1(34) + .6, 24, .2, .35)
# 35-36. the hand, the key
whoosh(sfx, L0(35) + .2, 1.1); bighit(L0(35) + .55, 1.9); stone(W(35, "his"), .9, .7); creak(sfx, W(35, "giant"), .28); suckin(W(35, "whole"), .8, .4); creak(sfx, W(35, "nothing") + .1, .14); crickets(W(35, "nothing") + .35, 2)
for k in range(5): page(L0(36) + k * .3, .14)
wind(L0(36), 2.4, .16); heart(W(36, "and"), .5); clink(W(36, "sister"), .2, 2600); clicks(sfx, TURN - .16, TURN - .02, 26, .5); tok(TURN, 1.0, 700); clang(sfx, TURN + .01, .5); bighit(TURN + .04, 2.2)
for k in range(7): jingle(TURN + .1 + k * .42, .5, .20 - .012 * k, 60)
wind(TURN + .1, 3.0, .4); shimmer(TURN + .1, 3.0, 1.0, 140); cheer(sfx, TURN + 1.4, 1.6, .2)
for k, m in enumerate(BLU + PUR): magic(TURN + .5 + k * .45, .08, 300 + 150 * k, 1700, .5)
whoosh(sfx, 135.5, .5); thump(135.95 if 135.95 < L0(37) else L0(37), .5)
# 37-39. bedtime
roar(sfx, L0(37) + .5, 1.4, 1.1, 170, 62); rumble(sfx, L0(37), 2.2, .9, 34); scream(L0(37) + .7, .8, .14); clatter(sfx, L0(37) + .6, 30, .5, .25); step(W(37, "i") + .1, 1.3)
tick(L0(38), L1(39) + .2, .24, .5); shh(W(38, "past") - .3, .10, .12); thump(L0(39), .9); pew(L0(39) + .04, GRY, 1.4); bigbell(L0(39) + .02, .3, 1.0, 3.0)
n = int(1.25 * SR); _u = np.linspace(0, 1, n); _f = 95 + 75 * np.sin(np.pi * _u ** .7) - 40 * _u; _x = 2 * ((np.cumsum(_f) / SR) % 1) - 1
place(sfx, ((bp(_x, 250, 900) + .4 * bp(_x, 900, 1600)) * np.sin(np.pi * _u) ** .7 * .9 + bp(rng.standard_normal(n), 400, 2200) * np.sin(np.pi * _u) ** 2 * .25).astype(np.float32), YAWN); wind(YAWN + .2, 1.2, .4)
creak(sfx, YAWN + 1.1, .4); creak(sfx, YAWN + 1.5, .4); place(sfx, sweep(420, 90, CRASH - YAWN - 1.3, .14), YAWN + 1.3); wind(CRASH - .7, .8, .5); bighit(CRASH, 2.8); wood_crash(sfx, CRASH + .04, 1.0); stone(CRASH, .9, 1.1); jingle(CRASH + .05, .6, .2, 40); clatter(sfx, CRASH + .1, 40, .35, .4)
tick(L0(40) - .15, L1(40) + .3, .26, .5); ding(W(40, "left"), .10)
# 41-42. the mayor
clang(sfx, L0(41) + .1, .2); [clang(sfx, L0(41) + .35 + .22 * k, .14 - .03 * k) for k in range(4)]; rumble(sfx, L0(41) + .1, 1.0, .2, 80); thump(W(41, "mayor"), .7); snore(W(41, "mayor") + .25, .30); snore(L0(42) + .55, .34); boing(W(42, "couch") + .1, .08, 140); pop(W(42, "couch") + .55, .09)
# 43-47. the morning
birds(L0(43), 3.6, .045); templebell(L0(43), .16); page(L0(43) + .4, .3); thump(L0(43) + .5, .4); cheer(sfx, W(43, "everybody") - .3, 1.3, .34)
creak(sfx, W(44, "sat") + .02, .20); thump(W(44, "sat") + .06, .35); yelp(W(44, "cried"), .25, .05, 800); yelp(W(44, "cried") + .3, .25, .04, 720); thump(W(44, "fell") + .25, .9); snore(W(44, "doormat") - .1, .28); snore(W(44, "week") - .2, .26); steps(sfx, W(44, "that"), W(44, "that") + .5, .3, .3)
breath(L0(45) + .35, .5, .25); pop(W(45, "pimple") - .05, .22); crickets(W(45, "pimple") + .3, 1); cheer(sfx, W(45, "best"), 1.3, .4); boing(W(45, "best") + .2, .10, 180); boing(W(45, "best") + .62, .10, 180)
place(sfx, sweep(500, 280, .6, .03), L0(46)); tok(W(46, "floor") - .02, .45, 380); tok(W(46, "floor") + .10, .35, 340); shh(W(46, "rope") - .1, .4, .2, 500, 3000); ting(sfx, W(46, "hand"), .14); shimmer(W(46, "anyway"), .8, .2, 12); birds(L0(47), 1.6, .04); shh(L0(47) + .2, .3, .12, 600, 3000); giggle(W(47, "i"), .45, 760, .05, 8)
# 48-50. the cookie
bigbell(L0(48), .22, 1.0, 1.6); snore(L0(48) + .5, .24); clicks(sfx, W(48, "check") - .02, W(48, "check") + .03, 30, .3); scribble(W(48, "check") + .05, 2, .24)
for k in range(8): shh(W(49, "brushed") + k * .10, .08, .16, 2400, 8000)
crickets(L0(49) + .1, 1); clink(W(49, "ate") - .1, .12, 2300); munch(W(49, "one") + .15, 2, .5); ting(sfx, W(49, "just") + .1, .10); munch(L1(49) + .02, 1, .3)
siren(L0(50) - .02, DUR - L0(50), .30, 1.5); thump(L0(50), .8); [shutter(W(50, "went") + .15 + k * .2, .22) for k in range(2)]; clink(W(50, "went") + .5, .10, 1900); munch(DUR - .42, 1, .3)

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
sfx *= np.interp(_tt, [0, L1(26) + .35, L1(26) + .75, _nose - .08, _nose - .02, DUR], [1, 1, .02, .02, 1, 1]).astype(np.float32)          # the frozen town is silent until he scratches his nose
gain = float(sys.argv[1]) if len(sys.argv) > 1 else 0.0
norm = lambda x, p: x / (np.abs(x).max() + 1e-9) * p
for name, x, pk in (("voice", voice, .9), ("music", music, .5), ("sfx", sfx, .8)):
    wavfile.write(f"{FD}/voice/stem_{name}.wav", SR, norm(x, pk).astype(np.float32))
subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-y", "-i", f"{FD}/voice/stem_music.wav", "-i", f"{FD}/voice/stem_voice.wav", "-i", f"{FD}/voice/stem_sfx.wav",
                "-filter_complex", "[1]asplit=3[v][vk][vs];[0][vk]sidechaincompress=threshold=0.04:ratio=6:attack=20:release=350[m];[2][vs]sidechaincompress=threshold=0.05:ratio=4:attack=12:release=220[fx];"
                f"[m]volume=0.66[mm];[fx]volume=0.50[s];[v]volume=1.25[vv];[mm][s][vv]amix=inputs=3:normalize=0,volume={gain}dB,alimiter=limit=0.89:level=false[o]",
                "-map", "[o]", "-ar", "48000", "-ac", "2", f"{FD}/audio.wav"], check=True)
out = subprocess.run(["ffmpeg", "-nostdin", "-i", f"{FD}/audio.wav", "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr
print("loudness", [l for l in out.splitlines() if "I:" in l][-1].strip())

