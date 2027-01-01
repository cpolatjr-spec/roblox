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


# ---------------- score: a small music box waltz (Mom and the boy), plucked strings for the odd town, low brass, bells and big drums for Midnight ----------------
L0, L1 = (lambda i: lines[i]["from"]), (lambda i: lines[i]["to"])
HIT, SNAP, BONG, STAB, WHITE = W(28, "i", 1) + .42, W(33, "it") + .34, L0(35) - .23, W(36, "and") + .87, 155.55      # ink stroke, the brush breaks, the pan, the sword in the page, the last bell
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
    (0, [Dm, Bb, A7], .92, "big"), (L0(2), [Dm, Gm], 1.2, "fear"), (W(2, "and"), [F_, C_, Bb, A7], .8, "sneaky"), (L0(3), [F_, C_], .8, "home"),
    (L0(4), [Dm, Bb, F_, C_], .9, "home"), (L0(5), [Gm, C_], .85, "sneaky"), (W(5, "you"), [F_, Bb], .8, "big"), (L0(6), [Gm, C_], .85, "sneaky"), (W(6, "you"), [F_, Bb], .8, "big"), (L0(7), [Gm, A7], .8, "sneaky"), (W(7, "you"), [Dm, Bb], .8, "big"), (W(7, "mostly"), [Gm, C_], .8, "sneaky"),
    (L0(8), [F_, C_, Bb, C_], .85, "big"), (W(8, "but"), [Gm, C_, F_], .8, "sneaky"),
    (L0(9), [Dm, Dim], 1.2, "fear"), (W(9, "so"), [F_, C_, Bb, C_], .7, "sneaky"), (L0(10), [Bb, C_, F_], .8, "sneaky"), (L0(11), [Dm, Bb, Gm, A7], 1.0, "home"), (L0(12), [Dm, Gm], .8, "run"), (W(12, "he"), [F_, C_], .9, "home"), (W(12, "the", 1), [Gm, C_, F_], .8, "sneaky"),
    (L0(13), [Dm, F_, Bb, C_], .9, "home"), (L0(14), [Gm, C_, F_], .85, "sneaky"), (L0(15), [F_, Am, Bb, C_], 1.1, "home"), (L0(17), [Dm, Gm], 1.1, "sneaky"), (W(17, "my"), [Dim], 1.2, "fear"), (L0(18), [Dm, Bb, F_, C_], 1.3, "lull"),
    (L0(19), [Dm, Dim, Eb], 1.0, "fear"), (W(19, "so"), [Dm, Bb], .7, "run"), (L0(20), [F_, Am, Bb, C_], 1.1, "lull"), (W(20, "pancakes") + .75, [Dm], 2.0, "still"), (L0(21), [Dm, Bb, F_, C_], 1.1, "home"), (L0(22), [Bb, C_, Dm, F_], 1.1, "lull"), (W(22, "so"), [Dm, Eb, A7], .85, "fear"),
    (L0(23), [Dm], 1.6, "still"), (L0(24), [Bb, C_], .8, "home"), (W(24, "and"), [F_, C_, Dm, Bb], .8, "big"), (L0(26), [Dm, Dim], 1.2, "still"), (W(26, "opened"), [Dim, Eb], 1.0, "fear"),
    (L0(27), [Dm, Eb, Dm, Bb], .82, "big"), (L0(28), [Dm, Bb, F_, C_], .64, "run"), (HIT, [F_, C_, Bb, Dm], .75, "big"), (L0(29), [Dm, Dim], 1.0, "fear"), (L0(30), [Dm, Bb], 1.2, "lull"),
    (L0(31), [Dm, F_, Bb, C_], .64, "run"), (W(31, "the", 1), [Dim, Eb], .9, "fear"), (W(31, "asked"), [Gm, C_, F_], .75, "sneaky"), (L0(32), [Dm, Bb, F_, A7], .64, "run"), (W(32, "now"), [Gm, C_], .7, "sneaky"), (W(32, "just") + .1, [Dm, Eb], .64, "run"),
    (L0(33), [Dm, Eb, Bb, A7], .60, "run"), (SNAP, [Bb, F_], 1.0, "lull"), (L0(34), [Dm, Gm], 1.3, "still"), (BONG, [F_, C_, Bb, C_], .75, "big"),
    (L0(36), [Dm, Eb], .8, "fear"), (W(36, "one"), [Dm], 1.6, "still"), (L0(37), [Dm, Gm, Bb, A7], .85, "home"), (L0(39), [Gm, C_, F_], .85, "sneaky"), (W(39, "burnt"), [Dm, Bb, F_, C_], .64, "run"),
    (L0(40), [Bb, C_, Dm, F_], .75, "big"), (W(40, "it"), [Dm, Gm], .9, "fear"), (L0(41), [F_, Am, Bb, C_], 1.0, "lull"), (WHITE, [Dm], 2.0, "still"),
    (L0(42), [Gm, C_, F_], .95, "sneaky"), (L0(43), [F_, C_, Bb, F_], .75, "big"), (L0(44), [Dm, Gm], 1.4, "still"), (L0(45), [F_, Bb, C_], 1.1, "home"), (L0(46), [F_, C_, Bb], .85, "sneaky"), (L0(47), [Gm, C_], .9, "home"), (W(47, "but"), [F_, C_, Bb, C_], .8, "big"),
    (L0(48), [F_, Am, Bb, C_], 1.1, "home"), (L0(49), [Bb, C_, F_], 1.0, "lull"), (L0(50), [F_, Bb, Gm], 1.1, "home"), (W(50, "well") - .05, [A7], 1.0, "still")]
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
# Mom's tune: a slow waltz. Hummed small in the kitchen, huge when they all remember, and again in the last morning
MOMT = [(65, .5), (69, .25), (72, .75), (70, .5), (69, .25), (67, .75), (65, .5), (67, .25), (69, .5), (62, .25), (65, .75)]
def tune(t0, seq, k, g, v, up=0):
    for m, l in seq:
        n = m + up; place(music, glock(n + 12, g) if v == "g" else flute(n, l * k + .12, g) if v == "f" else horn(n - 12, l * k + .2, g), t0); t0 += l * k
tune(L0(4), MOMT[:6], .9, .05, "f"); tune(L0(11) + .3, MOMT[:7], .95, .055, "f"); tune(L0(15) + .2, MOMT, .95, .085, "g"); tune(L0(16), MOMT[:8], .85, .05, "f"); tune(W(18, "in"), MOMT[:5], .8, .085, "g"); tune(L0(20) + .1, MOMT, 1.0, .10, "g"); tune(W(20, "ill"), MOMT[:3], .9, .05, "f")
tune(L0(22), MOMT[:7], .85, .085, "g"); tune(W(24, "and"), MOMT, .85, .12, "h"); tune(W(24, "and"), MOMT, .85, .06, "f", 12); tune(HIT, MOMT[:6], .7, .11, "h"); tune(L0(30), MOMT[:5], .8, .08, "g"); tune(SNAP, MOMT[:7], .95, .08, "g"); tune(L0(34) + .4, MOMT[:4], 1.0, .07, "g"); tune(BONG + .3, MOMT[:8], .62, .12, "h")
tune(L0(37), MOMT[:8], .8, .06, "f"); tune(L0(40), MOMT, .72, .12, "h"); tune(L0(40), MOMT, .72, .06, "f", 12); tune(L0(41), MOMT[:6], .8, .10, "g"); tune(L0(43), MOMT, .72, .11, "h"); tune(L0(45), MOMT, .9, .055, "f"); tune(W(47, "but"), MOMT[:8], .72, .10, "h"); tune(L0(48), MOMT, .95, .085, "g"); tune(L0(49), MOMT[:7], .85, .055, "f"); tune(L0(50), MOMT[:8], .85, .085, "g")
# Midnight: three heavy steps that climb, like a clock that is about to strike
def tak(t0, k=1.0, g=.16):
    for m, l in ((38, .33), (41, .33), (44, .8)): place(music, horn(m + 12, l * k + .2, g), t0); place(music, horn(m, l * k + .2, g * .8), t0); t0 += l * k
for t0, k, g in ((0, .9, .16), (W(19, "midnight"), .8, .13), (W(26, "opened"), 1.0, .16), (L0(27), .9, .18), (W(27, "midnight"), .9, .18), (W(28, "the"), .7, .12), (L0(29), .8, .14), (L0(33), .5, .15), (L0(36), .7, .15), (STAB, .8, .17)): tak(t0, k, g)
for t1, ln in ((L0(2), .3), (W(5, "you"), .3), (W(6, "you"), .3), (W(7, "you"), .3), (L0(8), .4), (W(24, "remembered"), .7), (L0(27), .5), (HIT, .5), (L0(31), .3), (L0(33), .4), (BONG, .4), (STAB, .4), (W(40, "flew"), .5), (L0(43), .4), (W(47, "but"), .4)):
    n = int(ln * SR); tt = np.linspace(0, 1, n)
    place(music, (lp(rng.standard_normal(n), 3500) * tt ** 3 * .08 + np.sin(2 * np.pi * np.cumsum(180 + 620 * tt ** 2) / SR) * tt ** 2 * .04).astype(np.float32), t1 - ln)
_tt = np.arange(N) / SR
# (from, to, level): the holes for the jokes and the silences
_q = [(0, 1)]
for a, b, v in sorted([(W(2, "nice") - .05, L1(2) + .1, .3), (W(3, "he"), L1(3) + .1, .4), (W(7, "mostly"), L1(7) + .1, .3), (W(8, "but"), L1(8) + .1, .45), (W(10, "he"), W(10, "sofa") + .3, .35), (W(12, "who"), L1(12) + .1, .3), (L0(14), L1(14), .5), (W(17, "sneezed") - .15, W(17, "my"), .15),
                       (L1(20) + .05, L0(21), .15), (W(22, "just"), W(22, "so"), .4), (L0(23), L0(24) - .1, .25), (L0(26) + .4, W(26, "opened"), .4), (HIT - .20, HIT - .02, .1), (W(31, "asked"), L1(31) + .1, .4), (W(32, "now"), W(32, "just") + .1, .4), (SNAP - .16, SNAP - .02, .1), (W(34, "still"), BONG - .02, .3),
                       (W(36, "one"), L1(36) + .3, .3), (L0(38) - .05, L0(39) - .1, .2), (W(39, "had"), W(39, "but"), .5), (W(40, "flew") - .22, W(40, "flew") - .02, .1), (WHITE, L0(42), .05), (L0(42), L1(42) + .1, .5), (L0(44), L1(44) + .4, .35), (W(46, "gave"), L1(46) + .1, .5), (W(49, "toby") - .15, W(49, "toby") + .5, .35), (W(50, "well") - .1, DUR, .15)]):
    _q += [(a, _q[-1][1] if _q[-1][1] == 1 else 1), (a + .05, v), (max(a + .06, b - .04), v), (b, 1)]
_q = sorted(_q, key=lambda q: q[0])
music *= np.interp(_tt, [a for a, _ in _q], [b for _, b in _q]).astype(np.float32)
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
def strike(t0, g=.4, f=1.0, ln=3.2):
    """one stroke of the tower's bell"""
    bigbell(t0, g, .62 * f, ln); bigbell(t0 + .01, g * .5, .31 * f, ln); place(sfx, boom(g * 1.1, 70, 34, 1.2), t0)
def memories(t0, ln, g=.3, up=True):
    """lights that leave (or come back)"""
    shimmer(t0, ln, g, int(34 * ln)); shh(t0, ln, g * .35, 3000, 9000)
    for k in range(int(ln * 5)): ting(sfx, t0 + rng.uniform(0, ln), g * .14)
def ink(t0, g=1.0): shh(t0, .34, .7 * g, 500, 6000); whoosh(sfx, t0, 1.2 * g); blade(t0 + .05, .14 * g, .5); magic(t0 + .05, .06 * g, 300, 900, .4)
def pages(t0, ln, n, g=.2):
    for k in range(n): page(t0 + ln * (k + rng.random()) / n, g * rng.uniform(.6, 1.2))
BLU, PUR, GLD, GRY = (300, 1500), (900, 250), (600, 2400), (250, 700)
# 1-3. the hook, the bell, the neighbours, the cakes
strike(.02, .5); rumble(sfx, 0, 2.6, .6, 36); growl(.3, 1.2, .3, 52); wind(0, 2.8, .25); creak(sfx, .5, .2); whoosh(sfx, 1.9, 1.3); blade(1.75, .25, 1.0); clang(sfx, 1.8, .15)
strike(L0(2) + .10, .5); strike(L0(2) + .95, .5); memories(W(2, "lights"), 1.6, .4); crowd(sfx, W(2, "lights"), 1.3, .16); crickets(W(2, "nobody") + .2, 2); tok(W(2, "nice") - .1, .3, 700); pop(W(2, "nice") + .2, .08); ding(L1(2) - .1, .09)
for k in range(9): pop(L0(3) + .02 + k * (W(3, "he") - L0(3) - .05) / 8, .12); ting(sfx, L0(3) + .05 + k * (W(3, "he") - L0(3) - .05) / 8, .10)
yelp(W(3, "cries"), .45, .06, 520); yelp(W(3, "every"), .4, .05, 470); cheer(sfx, L0(3) + .3, 1.4, .16)
# 4-8. the ranks
magic(L0(4) + .1, .08, 300, 1200, .8); shimmer(L0(4) + .3, 1.2, .3, 20); [ting(sfx, W(4, w), .12) for w in ("everybody", "knows")]; pew(W(4, "light"), GLD, 1.0)
pew(L0(5) + .05, GRY); birds(L0(5), 1.4, .03); growl(W(5, "lift") - .1, .5, .16, 90); whoosh(sfx, W(5, "lift"), .7); creak(sfx, W(5, "lift") + .1, .12); yelp(W(5, "horse") + .1, .5, .10, 620); clop(W(5, "horse"), .5); clop(W(5, "horse") + .16, .5)
pew(L0(6) + .05, BLU); boing(W(6, "jump") - .05, .16, 170); whoosh(sfx, W(6, "jump"), 1.2); wind(W(6, "jump"), 1.0, .35); thump(L1(6) + .05, .8); clatter(sfx, L1(6) + .06, 8, .2, .12)
pew(L0(7) + .05, PUR); zap(sfx, W(7, "throw"), .30); zap(sfx, W(7, "lightning"), .45); bighit(W(7, "lightning") + .12, 1.9); cracks(sfx, W(7, "lightning") + .1, W(7, "lightning") + .7, 30, .5); shutter(W(7, "mostly") + .1, .25); crickets(W(7, "mostly") + .3, 1); zap(sfx, W(7, "school"), .16)
pew(L0(8) + .1, GLD, 1.3); shimmer(L0(8) + .2, 1.4, .5, 40); cheer(sfx, W(8, "everybody"), 1.4, .3); blade(W(8, "cut") - .1, .3, .9); whoosh(sfx, W(8, "cut"), 1.3); bighit(W(8, "mountain"), 2.4); stone(W(8, "mountain") + .1, 1.0, 1.0); rumble(sfx, W(8, "mountain"), 1.6, .8, 32); clatter(sfx, W(8, "half"), 24, .4, .3)
crowd(sfx, W(8, "but"), 2.0, .10); clink(W(8, "soup") - .1, .16, 2300); clink(W(8, "soup") + .25, .10, 2500); suckin(W(8, "peace") - .1, .3, .3); crickets(W(8, "peace") + .3, 1)
# 9-10. the next morning, the sofa
strike(L0(9) + .45, .5); [place(sfx, sweep(900 - 90 * k, 200, .22, .05), W(9, "every") + .32 + .16 * k) for k in range(4)]; memories(W(9, "every") + .3, .9, .3); birds(W(9, "so"), 3.4, .04); steps(sfx, W(9, "so"), W(9, "to"), .12, .35); cheer(sfx, W(9, "so"), 1.6, .3)
for k in range(9): thump(W(9, "to") + .1 + k * .16, .16)
crowd(sfx, W(9, "to"), 3.2, .2); giggle(L0(10) + .2, .6, 760, .07); [pop(L0(10) + .3 + k * .22, .06) for k in range(5)]
whoosh(sfx, W(10, "he") - .02, 1.1); shatter(sfx, W(10, "he"), .5); wood_crash(sfx, W(10, "he") + .02, .4); giggle(W(10, "sofa") - .1, .8, 780, .09); [clap_(W(10, "sofa") - .1 + k * .28, .22) for k in range(4)]; wood_crash(sfx, L1(10) + .1, .5)
# 11-16. the grey scarf, the prince in the well, the doors, the kitchen
wind(L0(11), 3.6, .10); steps(sfx, W(11, "but"), L1(11), .28, .2); breath(L1(11) - .1, .5, .12)
creak(sfx, L0(12) + .1, .22); creak(sfx, L0(12) + .7, .22); drip(L0(12) + .5, .5); splash(sfx, W(12, "well") - .15, .4); [drip(W(12, "he") + .2 + k * .35, .4) for k in range(3)]; ting(sfx, W(12, "never"), .12); pop(W(12, "who") + .1, .10); crickets(L1(12) + .05, 1)
steps(sfx, L0(13), W(13, "to"), .15, .4); [tok(W(13, "to") + .3 + k * .15, .6, 420) for k in range(3)]; creak(sfx, W(13, "to") + .8, .16); shimmer(W(13, "and") + .7, .7, .2, 12); cheer(sfx, W(13, "and") + .8, .8, .2)
place(sfx, sweep(500, 260, .4, .06), L0(14) + .3); ting(sfx, W(14, "very"), .12); giggle(W(14, "together"), .6, 520, .06); wind(L0(14), 2.2, .08)
birds(L0(15), 4.4, .035); thump(L0(15) + .85, .35); breath(L0(15) + .82, .4, .22); shh(W(15, "she") - .2, 2.2, .10, 3000, 9000); whoosh(sfx, W(15, "pancakes") - .1, .45); thump(W(15, "pancakes") + .75, .35)
shh(L0(16), 1.0, .08, 3000, 9000); clink(L0(16) + .1, .10, 1700); pop(W(16, "one"), .08); shh(W(16, "keep"), .25, .16, 600, 4000)
# 17-23. the sneeze, the page, the tower
crowd(sfx, L0(17), 1.4, .10); tick(L0(17), W(17, "sneezed"), .14, .5); breath(W(17, "sneezed") - .35, .35, .3); shh(W(17, "sneezed") + .02, .22, 1.0, 900, 9000); pop(W(17, "sneezed") + .02, .22); shh(W(17, "ripped") - .02, .30, .7, 1500, 9000); shimmer(W(17, "open"), .9, .3, 16)
page(L0(18) + .1, .3); page(L0(18) + .5, .25); page(W(18, "with"), .2); scribble(W(18, "moms"), 4, .14); heart(W(18, "in"), .35); heart(W(18, "in") + .7, .35)
creak(sfx, L0(19), .2); rumble(sfx, L0(19), 2.2, .5, 34); page(L0(19) + .3, .4); page(W(19, "everybody"), .4); magic(W(19, "wanted"), .12, 300, 1500, .7); shh(W(19, "tore"), .4, .8, 1500, 9000); steps(sfx, W(19, "tore") + .2, L0(20), .2, .4); roar(sfx, W(19, "tore") + .3, 1.0, .4, 130, 56); wind(W(19, "tore"), 1.2, .3)
wind(L0(20), 5.0, .07); shh(W(20, "me"), .3, .06); heart(L1(20) + .15, .4); heart(L1(20) + .85, .4)
shh(L0(21) + .3, .3, .16, 600, 4000); ting(sfx, W(21, "hiding"), .12); wind(W(21, "was", 1), 1.6, .16); tick(W(21, "was", 1), L0(22), .16, .5)
shh(L0(22), 1.6, .06, 3000, 9000); crickets(W(22, "say"), 1); steps(sfx, W(22, "climbed"), W(22, "and"), .18, .4); wind(W(22, "climbed") - .1, 1.2, .5); clicks(sfx, W(22, "and"), L0(23), 7, .16); creak(sfx, W(22, "and"), .14); page(W(22, "page"), .5); bighit(W(22, "back") + .42, 1.0); pew(W(22, "back") + .42, GLD, 1.3); memories(W(22, "back") + .42, .9, .5)
shh(L0(23), .8, .08, 3000, 9000); _d = W(23, "dropped") + .10; clang(sfx, _d, .5); clang(sfx, _d + .24, .3); clang(sfx, _d + .40, .2); clang(sfx, _d + .50, .12); breath(_d + .45, .5, .24); shimmer(_d + .3, 1.0, .3, 16)
# 24-26. they remember; it opens its eyes
for k in range(9): tok(L0(24) + .1 + k * .16, .4, 420 + 12 * k); pop(L0(24) + .15 + k * .16, .08)
[creak(sfx, W(24, "and") + .1 * k, .10) for k in range(3)]; steps(sfx, W(24, "and"), L1(24), .10, .4); cheer(sfx, W(24, "and"), 2.8, .45); fire(sfx, W(24, "remembered"), 3.2, .4); bighit(W(24, "remembered") + .05, 1.8); pew(W(24, "remembered") + .02, GLD, 1.6); shimmer(W(24, "remembered"), 3.5, .9, 120); choir([65, 69, 72, 77], W(24, "remembered"), 3.0, .4); wind(L0(25), 2.0, .4)
tick(L0(26) - .1, W(26, "opened"), .5, .42); stone(W(26, "opened") + .1, .6, .7); growl(W(26, "eyes"), 1.3, .5, 44); rumble(sfx, W(26, "opened"), 1.9, .8, 32); heart(W(26, "eyes") + .2, .6); clatter(sfx, W(26, "eyes") + .6, 12, .3, .2)
# 27-28. it stands up; the brush
stone(L0(27) + .1, 1.1, 1.3); bighit(L0(27) + .1, 1.6); clatter(sfx, L0(27) + .2, 40, .6, .4); stomp(L0(27) + .8, 1.2); [thump(W(27, "it", 1) + k * .17, .9) for k in range(5)]; wood_crash(sfx, W(27, "it", 1) + .1, .5); scream(W(27, "it", 1) + .1, .7, .14)
blade(W(27, "and"), .5, .9); clang(sfx, W(27, "and") + .12, .4); clang(sfx, W(27, "and") + .3, .25); roar(sfx, W(27, "see") - .1, 1.4, .8, 130, 46); wind(W(27, "see"), 1.4, .4)
growl(L0(28), .7, .2, 90); suckin(L0(28) + .5, .5, .6); ink(HIT - .34, 1.3); bighit(HIT, 3.0); stone(HIT, .8, 1.0); roar(sfx, HIT + .1, 1.0, .5, 170, 60); stone(W(28, "right"), 2.0, 1.6); rumble(sfx, W(28, "right"), 2.2, 1.0, 34); clatter(sfx, W(28, "right") + .1, 40, 1.2, .3); wind(W(28, "mountain") + .5, 1.8, .4)
# 29-32. the first three bells
strike(L0(29) + .85, .9); memories(W(29, "one"), 2.4, .6); place(sfx, sweep(700, 180, .8, .10), W(29, "forgot")); fire(sfx, W(29, "even"), .5, .2); place(sfx, sweep(500, 120, .5, .10), W(29, "me")); memories(L0(30), 1.8, .5); heart(W(30, "us"), .5)
whoosh(sfx, L0(31) + .1, 1.3); wind(L0(31), 1.4, .5); flap(L0(31), 1.2, 12, .16); blade(W(31, "face"), .3, .7); strike(W(31, "the", 1) + .45, .9); memories(W(31, "the", 1) + .5, .7, .5); place(sfx, sweep(900, 160, .7, .14), W(31, "the", 1) + .6); stomp(W(31, "landed") + .12, 1.0); crickets(W(31, "new"), 2); ting(sfx, W(31, "town"), .14)
stone(L0(32), .5, 1.0); yelp(L0(32) + .1, .5, .10, 900); whoosh(sfx, L0(32) + .45, 1.4); bigbell(W(32, "church"), .3, 1.6, 1.0); bighit(W(32, "third") + .12, 3.0); wood_crash(sfx, W(32, "third") + .12, 1.0); stone(W(32, "third") + .15, .8, 1.2); strike(W(32, "third") + .20, .9); clatter(sfx, W(32, "third") + .2, 40, .5, .4); memories(W(32, "now"), .7, .3); giggle(W(32, "just"), .5, 760, .07)
whoosh(sfx, W(32, "baby", 1) + .1, 1.4); blade(W(32, "baby", 1) + .05, .3, .8); shh(W(32, "baby", 1) + .1, 1.0, .5, 400, 3000); bighit(W(32, "just") + .80, 2.4); clang(sfx, W(32, "just") + .80, .4); stone(W(32, "just") + .8, .5, .9)
# 33-35. four, five, six; the brush snaps; the pan
for w in ("four", "five", "six"): strike(W(33, w) + .03, .8); ink(W(33, w) + .10, 1.0); bighit(W(33, w) + .30, 1.6); clang(sfx, W(33, w) + .30, .5); memories(W(33, w), .5, .4)
ink(W(33, "i") + .15, 1.3); bighit(W(33, "i") + .38, 2.6); clang(sfx, W(33, "i") + .38, .8); shatter(sfx, W(33, "i") + .40, .6); clang(sfx, W(33, "i") + .75, .3); wood_crash(sfx, SNAP, .5); cracks(sfx, SNAP, SNAP + .2, 10, .8); clang(sfx, SNAP, .3); place(sfx, sweep(200, 40, 1.2, .16), SNAP + .02); petals(W(33, "it") + .85, .7); wind(W(33, "it") + .85, 1.6, .5); bighit(W(33, "it") + .85, 1.4); shimmer(W(33, "it") + .9, 1.6, .5, 50); thump(W(33, "it") + 2.45, 1.2)
strike(L0(34) + .05, .6); fire(sfx, L0(34), 2.4, .10); heart(L0(34) + .7, .6); heart(L0(34) + 1.4, .6); heart(L0(34) + 2.1, .7); creak(sfx, W(34, "still"), .4); stone(W(34, "still"), .8, .5); growl(W(34, "knew"), 1.1, .4, 44)
whoosh(sfx, BONG - .22, 1.0); clang(sfx, BONG, 1.0); bigbell(BONG, .9, 1.9, 2.6); bigbell(BONG + .01, .5, 2.7, 1.6); bighit(BONG, 1.4); creak(sfx, BONG + .4, .3); wind(W(35, "that", 1), 2.4, .14); clang(sfx, W(35, "with"), .16); steps(sfx, W(35, "that", 1), W(35, "with"), .35, .3)
# 36-41. the page, the pancake, the storm, Mom
growl(L0(36), 1.0, .4, 46); creak(sfx, L0(36) + .2, .4); pages(L0(36) + .3, .8, 5, .4); blade(STAB - .5, .4, .6); whoosh(sfx, STAB - .3, 1.3); bighit(STAB, 2.8); clang(sfx, STAB, .4); shh(STAB, .4, .8, 900, 8000); cracks(sfx, STAB + .1, W(36, "one"), 14, .3); tick(W(36, "one") - .1, L0(37), .5, .45); heart(W(36, "left"), .5)
ting(sfx, W(37, "got"), .25); shimmer(W(37, "got"), .8, .3, 14); pages(W(37, "at"), 2.6, 10, .3); memories(W(37, "everybody"), 1.6, .25); tick(W(37, "at"), L1(37), .16, .5); ting(sfx, L0(38) + .1, .22)
clatter(sfx, L0(39) + .1, 5, .2, .2); pew(W(39, "burnt") - .05, GLD, .8); whoosh(sfx, W(39, "burnt") + .8, 1.2); shh(W(39, "burnt") + .75, 1.2, .5, 400, 3000); steps(sfx, W(39, "burnt") + 1.9, L0(40), .16, .3)
for k in range(8): shh(W(39, "burnt") + 1.95 + k * .19, .13, .35, 700, 4500)
creak(sfx, L0(40), .35); creak(sfx, L0(40) + .4, .35); suckin(W(40, "and") - .2, .4, .6); bighit(W(40, "and") + .15, 1.8); wind(W(40, "and"), 3.4, .8); pages(W(40, "and"), 2.6, 46, .5); choir([65, 69, 72, 77], W(40, "flew") - .1, 2.0, .5); shimmer(W(40, "flew"), 2.0, .9, 80); memories(W(40, "out"), 1.4, .5); tok(W(40, "mine"), .5, 300)
creak(sfx, W(40, "it") + .1, .4); creak(sfx, W(40, "it") + .7, .4); creak(sfx, W(40, "it") + 1.2, .4); growl(W(40, "it") + 1.5, 1.2, .5, 46); creak(sfx, W(40, "it") + 1.7, .4); pages(W(40, "it"), 2.6, 12, .2); blade(W(40, "it") + 1.6, .3, .8)
pages(L0(41), 1.8, 8, .12); wind(L0(41), 2.0, .12); heart(L0(41) + .3, .5); heart(L0(41) + 1.1, .5); heart(W(41, "could"), .6); strike(W(41, "could") + .87, 1.3, 1.0, 4.5); suckin(W(41, "could") + 1.1, .9, .5)
# 42-44. what was I doing?
place(sfx, sweep(3000, 2900, .8, .012), L0(42) - .3); creak(sfx, W(42, "stopped"), .25); pages(L0(42), 3.0, 10, .10); creak(sfx, W(42, "looked") + .35, .3); stone(W(42, "looked"), .3, .3); mumble(W(42, "sorry"), .4, .10, 130); [stone(W(42, "what") + .1 + .39 * k, .12, .5) for k in range(3)]; crickets(W(42, "doing") + .1, 1); [stomp(W(42, "doing") + .5 + .45 * k, .9) for k in range(3)]
stomp(W(42, "doing") + 1.80, 1.6); stone(W(42, "doing") + 1.45, .4, 1.0); bigbell(W(42, "doing") + 1.82, .3, .62, 2.0); suckin(L0(43) - .4, .4, .5); snore(L0(43) - .35, .16)
memories(L0(43) - .1, 3.0, .7); cheer(sfx, W(43, "everybody") + .3, 2.4, .5); choir([65, 69, 72, 77], W(43, "everybody"), 2.6, .4); yelp(W(43, "back") + .2, .5, .06, 520); pop(W(43, "everybody", 1) + .4, .14)
wind(L0(44), 2.6, .14); crickets(L0(44) + .4, 2); steps(sfx, W(44, "except"), W(44, "except") + 1.0, .16, .4); breath(W(44, "me") + .5, .5, .2)
# 45-50. the last morning
birds(L0(45), 9.0, .045); templebell(L0(45), .12); shh(L0(45) + .2, .4, .12, 500, 3000); crowd(sfx, W(45, "whole"), 2.4, .16); cheer(sfx, W(45, "whole"), 1.4, .28)
whoosh(sfx, L0(46), .5); thump(L0(46) + .33, .5); breath(L0(46) + .35, .3, .2); giggle(W(46, "baby"), .5, 760, .07); thump(W(46, "a", 1) + .75, 1.1); creak(sfx, W(46, "a", 1) + .8, .2); boing(W(46, "sofa"), .08, 140)
crickets(W(47, "them"), 1); fire(sfx, W(47, "but"), 2.2, .25); pew(W(47, "but"), GLD, 1.1); shimmer(W(47, "scarf"), 1.8, .5, 40); cheer(sfx, W(47, "brightest"), 1.4, .3)
shh(L0(48), 2.8, .08, 3000, 9000); whoosh(sfx, W(48, "making") + .1, .4); thump(W(48, "making") + .85, .3); clink(W(48, "they"), .08, 1700); breath(W(48, "side"), .4, .10)
birds(L0(49), 5.0, .03); shimmer(W(49, "toby") - .05, 1.2, .4, 20); ting(sfx, W(49, "toby"), .2); creak(sfx, W(50, "sat") + .2, .14); thump(W(50, "sat") + .3, .25); breath(W(50, "said"), .3, .10)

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
                "-filter_complex", "[1]asplit=3[v][vk][vs];[0][vk]sidechaincompress=threshold=0.04:ratio=6:attack=20:release=350[m];[2][vs]sidechaincompress=threshold=0.05:ratio=4:attack=12:release=220[fx];"
                f"[m]volume=0.66[mm];[fx]volume=0.50[s];[v]volume=1.25[vv];[mm][s][vv]amix=inputs=3:normalize=0,volume={gain}dB,alimiter=limit=0.89:level=false[o]",
                "-map", "[o]", "-ar", "48000", "-ac", "2", f"{FD}/audio.wav"], check=True)
out = subprocess.run(["ffmpeg", "-nostdin", "-i", f"{FD}/audio.wav", "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr
print("loudness", [l for l in out.splitlines() if "I:" in l][-1].strip())

