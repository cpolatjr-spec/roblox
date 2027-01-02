"""Timeline + soundtrack for "Every Kid Gets a DEMON".

Places the narration lines with pauses, writes timeline.js (line times, the start of every word, captions) and
renders the score + sound effects + voice mix to audio.wav.
Run: python3 films/kid-demon/sound.py [master_gain_dB] [--timeline]   (aim for about -14.5 LUFS; it prints the loudness)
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
_PAUSE = {2: .15, 4: .15, 7: .35, 8: .25, 10: .12, 11: .30, 13: .55, 14: .15, 16: .2, 17: .25, 21: .45, 23: .35, 24: .55, 25: .35, 26: .30, 27: .45, 29: .2, 30: .25, 32: .35, 33: .2, 34: .35, 35: .15, 36: .15, 37: .30, 38: .35, 39: .15, 40: .40, 43: .35, 44: .35, 45: .15, 46: .55, 47: .30, 48: .75, 49: .2, 50: .35, 52: .45, 55: .2, 57: .55}
SEQ = [("P", 0.05, 0)] + [("L", i, _PAUSE.get(i, 0.12)) for i in range(1, len(TXT) + 1)]

YE, GY, BL, PU, RE, PI_, OR = "#ffd23c", "#c8d4dc", "#5ab4ff", "#c07aff", "#ff4a3a", "#ff8ad0", "#ff9a3a"
COLORS = {1: {"demon": RE, "nine": YE, "church": YE}, 2: {"cave": OR, "portal": RE, "blood": RE}, 3: {"hand": YE, "takes": RE}, 4: {"power": YE, "takes": RE, "rarer": PU, "stronger": YE, "more": RE}, 5: {"warm": OR, "song": YE}, 6: {"lightning": BL, "fists": BL, "ash": GY}, 7: {"faster": BL, "color": PI_}, 8: {"turn": YE, "purple": PU, "lightning": PU, "noctis": PU, "hundred": YE, "black": RE, "fire": RE, "laugh": YE}, 9: {"mayor": YE, "time": YE, "town": YE, "sleep": PU}, 10: {"books": YE, "collector": RE}, 11: {"nothing": RE, "run": RE},
          12: {"nine": YE, "blood": RE, "nothing": RE}, 13: {"black": RE}, 14: {"up": RE}, 15: {"case": YE}, 16: {"nothing": RE}, 17: {"stairs": YE, "ran": RE}, 18: {"blanket": YE}, 19: {"bread": YE}, 20: {"norman": YE}, 21: {"bill": RE}, 22: {"curse": RE, "fire": RE}, 23: {"norman": YE, "whale": BL}, 24: {"sea": BL}, 25: {"gone": YE}, 26: {"bell": YE}, 27: {"collector": RE}, 28: {"mountain": RE, "coat": YE},
          29: {"songs": YE, "colors": PI_, "laughs": BL, "million": YE}, 30: {"anything": RE}, 31: {"fire": RE}, 32: {"time": YE}, 33: {"norman": YE, "you": RE}, 34: {"book": YE}, 35: {"blanket": YE}, 36: {"bread": YE, "bigger": YE}, 37: {"name": YE}, 38: {"he": YE, "me": YE}, 39: {"ever": RE, "us": YE}, 40: {"stopped": YE}, 41: {"never": RE}, 42: {"book": YE, "dantes": PU, "mayors": YE}, 43: {"his": RE}, 44: {"screamed": RE}, 45: {"loose": YE, "song": YE},
          46: {"case": YE}, 47: {"whale": BL, "pulled": YE}, 48: {"apart": YE}, 49: {"small": YE, "cold": BL}, 50: {"song": YE}, 51: {"jacket": YE}, 52: {"nothing": YE}, 53: {"laughed": YE}, 54: {"slept": PU}, 55: {"norman": YE, "stay": YE}, 56: {"sister": YE, "portal": RE}, 57: {"name": RE}}
RANKS = {5: ["common"], 6: ["rare"], 7: ["epic"], 8: ["legendary"], 9: ["mythic"], 17: ["secret"], 42: ["common", "rares", "epics"]}          # only spoken, never in the subtitles
_js = lambda p: json.load(open(p)) if os.path.exists(p) else {}
RAWW = _js(f"{FD}/adam-words.json")
WMAP = _js(f"{FD}/voice/wordmap.json")
def rawmap(i, x):
    """raw-take time x (seconds) of a word in narrator line i -> seconds from the start of the processed line"""
    segs = WMAP[str(i)]
    for r0, r1, o in segs:
        if x < r1: return round(o + max(0.0, x - r0) / 1.3 / 1.232, 3)
    return round(segs[-1][2] + (segs[-1][1] - segs[-1][0]) / 1.3 / 1.232, 3)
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
# ---- "Every Kid Gets a DEMON": dark A and E minor; Ollie's song (SONG) is a music box that comes back at the thread and at the end; the Collector has three low notes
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
M, FA, SL = .15, .125, .24
MARCH, WAR, WALTZ = "T...K.r.T..KK.r.", "TrKrTKrKTrKrTKKK", "K....."
for q in (
    ("0", "1:on", ["Em", "F"], M, MARCH, .46, "h", .09, .10, .18, 1900), ("1:on", "1e", ["Em", "C"], SL, "T...", .34, "g", .05, 0, .14, 1300), ("2", "2:portal", ["Am", "F"], SL, "K...", .30, "g", .05, 0, .14, 1200), ("2:portal", "3", ["Em", "dim"], M, MARCH, .40, None, 0, .09, .16, 1700),
    ("3", "3e+.1", ["Em", "F"], M, "T..KT.KK", .40, "h", .09, .10, .14, 1700), ("4", "4:and", ["C", "D"], M, WAR, .44, "h", .12, .10, .18, 3100), ("4:and", "4:the", ["Em"], SL, "T...", .36, None, 0, 0, .13, 1100), ("4:the", "4e+.1", ["Em", "F", "G", "D", "C"], M, "T.T.", .50, "h", .11, .10, .20, 2900, 4),
    ("5", "5:it", ["C", "G"], SL, WALTZ, .20, "g", .07, 0, .12, 1900, 6), ("5:it", "5e", ["Am", "Em"], SL, "", 0, "g", .06, 0, .10, 1200, 6), ("6", "6:it", ["Em", "D"], FA, WAR, .48, "h", .12, .13, .17, 2800), ("6:it", "6e", ["Am", "F"], SL, "", 0, "g", .05, 0, .10, 1000),
    ("7", "7:it", ["C", "D", "Em"], FA, WAR, .54, "h", .13, .14, .19, 3200), ("7:it", "7e", ["Am"], SL, "K...", .24, None, 0, 0, .10, 800), ("8", "8:the", ["Am", "Em"], SL, "K...", .30, None, 0, .05, .12, 1100), ("8:burst", "8:noctis", ["Em", "F"], FA, WAR, .62, "h", .13, .16, .24, 3600), ("8:noctis", "8:nobodys", ["Em", "Bb"], M, "T..KT.KK", .64, "h", .12, .14, .27, 3600), ("8:nobodys", "8:he", ["C", "D"], M, MARCH, .46, "h", .12, .08, .20, 3000), ("8:he", "8:it:1", ["Em", "C", "B"], M, WAR, .54, "h", .12, .12, .20, 3200), ("8:it:1", "8e", ["Am"], SL, "", 0, "g", .05, 0, .10, 1000),
    ("9", "9:the", ["F", "G"], SL, "T...", .50, "h", .11, 0, .24, 3600), ("9:the", "9:it", ["C", "D"], M, MARCH, .42, "g", .07, .06, .17, 2800), ("9:it", "9e", ["Em", "dim"], SL, "K.......", .30, "g", .045, 0, .12, 900), ("10", "10:the:1", ["Am", "F"], M, MARCH, .32, "h", .09, .05, .11, 1600), ("10:the:1", "10e+.1", ["Em", "dim"], SL, "T...", .44, None, 0, 0, .17, 1000),
    ("11", "11:it", ["Am", "Em"], SL, "K...", .24, "g", .045, 0, .11, 1100), ("11:it", "11e", ["Em", "F", "dim"], SL, "T..K", .36, None, 0, .07, .15, 1200), ("12", "12:and", ["Em", "C"], M, MARCH, .38, "h", .09, .08, .13, 1800), ("12:and", "12e+.1", ["dim"], SL, "K...", .26, None, 0, 0, .10, 900),
    ("13", "13:black", ["Em", "F"], M, "T.K.T.KK", .48, None, 0, .12, .17, 1700), ("14", "14e", ["Em", "F", "dim"], SL, "T...", .44, None, 0, 0, .18, 1100), ("15", "15:and", ["Am"], SL, "K...", .28, "g", .05, 0, .11, 1100), ("15:and", "15e+.1", ["Em", "dim"], M, "T..KT.KK", .44, None, 0, .10, .15, 1500),
    ("16", "16:he", ["Am"], SL, "", 0, None, 0, 0, .10, 900), ("17", "17:there", ["Am", "F"], SL, "K...", .26, "g", .05, 0, .12, 1200), ("17:there", "17:secret", ["dim"], SL, "", 0, None, 0, 0, .09, 800), ("17:secret", "17:then", ["Em", "F"], SL, "T...", .60, None, 0, 0, .26, 2400), ("17:then", "17e+.1", ["Em", "F"], FA, WAR, .48, None, 0, .12, .14, 1900), ("18", "18:so", ["Am", "Em"], SL, "", 0, "g", .05, 0, .10, 1000, 6), ("18:so", "18e", ["C", "G"], SL, WALTZ, .16, "g", .06, 0, .10, 1700, 6),
    ("19", "19:he:1", ["Am", "F", "C"], SL, WALTZ, .16, "u", .11, 0, .09, 1600, 6), ("19:he:1", "20", ["G"], SL, WALTZ, .14, "g", .06, 0, .08, 1500, 6), ("20", "20:he", ["C", "G", "Am"], SL, WALTZ, .18, "g", .065, 0, .11, 1900, 6), ("20:he", "20e", ["F", "G"], SL, WALTZ, .18, "h", .09, 0, .13, 2300, 6), ("21", "21e+.1", ["Am", "dim"], SL, "K...", .26, None, 0, 0, .10, 900),
    ("22", "22:he", ["Em", "D"], M, "T.K.T.KK", .46, "l", .10, .10, .14, 2000), ("22:he", "22e+.1", ["Em", "F"], FA, WAR, .56, "h", .12, .15, .20, 3000), ("23", "23:he", ["Em"], FA, WAR, .48, None, 0, .13, .13, 1700), ("23:he", "23:and", ["F"], SL, "T...", .36, "g", .06, 0, .13, 1700), ("23:and", "24", ["C", "G"], M, "T..KT.KK", .54, "h", .14, .10, .24, 4000),
    ("24", "25", ["C", "G", "D", "Em"], FA, WAR, .58, "h", .14, .14, .24, 4000), ("25", "25:norman", ["Em", "C"], M, "T...", .40, "h", .10, 0, .17, 2500), ("25:and", "25e+.2", ["G"], SL, "", 0, "g", .06, 0, .10, 1600), ("26", "26:and", ["Am", "C"], SL, WALTZ, .16, "g", .055, 0, .10, 1500, 6), ("26:and", "26e", ["Em", "dim"], SL, "T...", .40, None, 0, 0, .15, 1000),
    ("27", "27:and", ["Em", "F"], FA, WAR, .58, None, 0, .16, .21, 2500), ("27:and", "28", ["Em", "dim", "Bb"], M, "T.K.T.KK", .58, None, 0, .15, .23, 2200), ("28", "28:and", ["Em", "F"], M, "T...K...", .60, None, 0, .13, .24, 2100), ("28:and", "29", ["C", "Am"], SL, "T...", .38, "g", .07, 0, .17, 2400),
    ("29", "29:a", ["C", "G", "Am"], SL, "", 0, "g", .07, 0, .17, 2700), ("29:a", "29e", ["F", "D"], SL, "T...", .36, "h", .10, 0, .20, 3100), ("30", "30e+.1", ["Em", "dim"], SL, "T...", .50, None, 0, 0, .19, 1100), ("31", "31:he", ["Em", "D"], FA, WAR, .58, "h", .12, .16, .18, 2900), ("31:he", "31e", ["F"], SL, "T...", .44, None, 0, 0, .15, 1200),
    ("32", "32:he", ["C", "D"], M, "T.K.", .44, "h", .11, .08, .18, 3000), ("32:he", "32e", ["dim"], SL, "T...", .46, None, 0, 0, .16, 1200), ("33", "33e+.1", ["Em", "F", "dim"], M, "T..KT.KK", .52, None, 0, .13, .17, 1700), ("34", "34e+.1", ["Am"], SL, "", 0, "g", .05, 0, .12, 1400),
    ("35", "36", ["C", "G"], SL, WALTZ, .16, "g", .07, 0, .11, 1800, 6), ("36", "37", ["Am", "F"], SL, WALTZ, .18, "g", .07, 0, .12, 1900, 6), ("37", "37e+.2", ["C", "G"], SL, WALTZ, .20, "h", .09, 0, .14, 2300, 6), ("38", "38:it:1", ["Am"], SL, "", 0, "g", .05, 0, .10, 1300, 6), ("38:it:1", "38e+.2", ["F", "C"], SL, "K..K", .28, "h", .10, 0, .17, 2700),
    ("39", "39:and", ["Em"], M, "T.K.", .42, None, 0, .10, .15, 1800), ("39:and", "39e", ["C", "D", "Em"], M, WAR, .52, "h", .12, .13, .20, 3300), ("41", "41:he", ["C", "G"], M, MARCH, .44, "h", .12, .06, .17, 3000), ("41:he", "41e+.2", ["Em", "F"], M, "T...", .42, "l", .09, .07, .13, 1700),
    ("42", "42:then:1", ["C", "G"], M, MARCH, .42, "h", .12, .07, .17, 3000), ("42:then:1", "42:then:3", ["Am", "D"], M, MARCH, .50, "h", .13, .09, .20, 3400, 5), ("42:then:3", "42e+.2", ["F", "G", "C"], M, "T..KT.KK", .56, "h", .14, .10, .24, 4000, 5), ("43", "43:they", ["C", "D"], M, MARCH, .52, "h", .13, .10, .22, 3600), ("43:they", "43e+.1", ["Em"], SL, "T...", .54, None, 0, 0, .20, 2200),
    ("44", "45", ["Em", "F", "Bb", "Em"], FA, WAR, .60, None, 0, .17, .22, 2700), ("45", "45:one", ["Em", "C"], FA, WAR, .52, "h", .11, .14, .16, 2500), ("46", "46e+.3", ["C", "D"], M, "T.K.T.KK", .50, "h", .13, .11, .20, 3400), ("47", "47:dante", ["C", "G", "D"], FA, WAR, .58, "h", .14, .14, .23, 3900), ("47:dante", "48", ["Am", "F", "D"], FA, WAR, .60, "h", .14, .15, .24, 4200),
    ("48", "49-.15", ["C", "G"], M, "T..KT.KK", .60, "h", .14, .09, .27, 4500), ("49", "49e+.2", ["Am", "Em"], SL, "", 0, "g", .05, 0, .09, 1100, 6), ("50", "50e+.1", ["C", "Am"], SL, "", 0, "g", .05, 0, .10, 1300, 6), ("51", "51e+.2", ["F", "C", "G"], SL, WALTZ, .16, "g", .07, 0, .12, 1900, 6), ("52", "52e+.3", ["C"], SL, WALTZ, .20, "h", .10, 0, .16, 2700, 6),
    ("53", "53:then", ["C", "G", "D"], M, MARCH, .42, "h", .13, .06, .19, 3600), ("53:then", "53e+.1", ["C", "G"], M, MARCH, .46, "u", .13, .07, .20, 3700), ("54", "54e", ["F", "C"], SL, WALTZ, .14, "g", .07, 0, .13, 1800, 6), ("55", "55:so", ["C", "G", "Am", "F"], SL, WALTZ, .18, "g", .07, 0, .13, 2100, 6), ("55:so", "55e+.3", ["C"], SL, WALTZ, .22, "h", .11, 0, .18, 2900, 6),
    ("56", "56:but", ["G", "C"], SL, WALTZ, .20, "u", .11, 0, .11, 1900, 6), ("56:but", "56e", ["Em", "dim"], SL, "T...", .44, None, 0, 0, .15, 1000), ("57", None, ["Em", "F"], M, "T...K.T.", .54, None, 0, .12, .20, 1800)):
    play(*q)
S4 = .18
SONG = [(69, 2), (72, 1), (76, 2), (74, 1), (72, 1), (71, 1), (69, 3), (67, 1), (69, 1), (72, 2), (71, 1), (67, 1), (69, 4)]                 # the song Ollie's mom used to sing him
HERO = [(64, 2), (67, 1), (71, 2), (69, 1), (67, 1), (71, 1), (76, 4)]
sc = lambda s, st=S4, k=0: [(m + k, l * st) for m, l in s]
for a0, seq, g, v in (("5:warm", sc(SONG[:4], .20), .08, "b"), ("5:it", sc(SONG[5:], .22, -12), .06, "b"), ("18:so", sc(SONG[:5], .24), .05, "f"), ("19", sc(SONG, .20), .05, "f"), ("20", sc(SONG, .24), .06, "b"), ("25:and", sc(SONG[:5], .2, 12), .05, "b"), ("29", sc(SONG, .20, 12), .06, "b"), ("35", sc(SONG, .21), .07, "b"), ("36", sc(SONG, .19), .05, "f"), ("37", sc(SONG, .20, 12), .06, "b"),
                      ("38:it:1", sc(HERO, .18), .055, "f"), ("42", sc(HERO, .20), .055, "f"), ("45:humming-.5", sc(SONG, .26), .12, "f"), ("49:small", sc(SONG[:6], .24), .05, "b"), ("50:with", sc(SONG, .24), .08, "b"), ("51", sc(SONG, .2), .06, "f"), ("52", sc(HERO, .18), .05, "f"), ("53", sc(HERO, .15, 12), .06, "b"), ("54", sc(SONG, .2), .07, "b"), ("55", sc(SONG, .25), .07, "b"), ("55:so", sc(HERO, .2), .055, "f"), ("57", sc(SONG[:7], .25, -12), .09, "b")):
    x = at(a0)
    for m, ln in seq: place(music, flute(m, ln + .12, g) if v == "f" else glock(m, g), x); x += ln
COLL = [(40, .45), (41, .45), (34, 1.3)]                                            # the Collector
for a0, seq, g in (("0", [(40, .5), (46, .9)], .20), ("4", [(52, .15), (59, .15), (64, .6)], .15), ("4:the", [(52, .33), (55, .33), (59, .33), (62, .33), (64, .8)], .17), ("8:burst", [(40, .4), (47, .4), (52, .8)], .22), ("8:legendary", [(52, .2), (59, .2), (64, 1.0)], .24), ("9", [(53, .3), (60, .3), (65, .9)], .18), ("10:the:1", COLL, .19), ("11:it", [(40, .5), (41, .9)], .15), ("17:secret", [(40, .35), (41, .35), (46, 1.2)], .26), ("13", [(40, .4), (41, .6)], .18), ("14", COLL, .16), ("14:and", [(41, .5), (46, .5), (47, .9)], .17), ("22:he", [(52, .2), (53, .2), (58, .7)], .18), ("23:and", [(60, .2), (64, .2), (67, .7)], .18), ("24", [(60, .15), (64, .15), (67, .3), (72, 1.0)], .20),
                   ("26:the", [(40, .6), (41, .9)], .14), ("27", COLL, .22), ("27:and", COLL, .24), ("28", [(40, .5), (46, .5), (47, .9)], .24), ("30", COLL, .20), ("31", [(52, .15), (59, .15), (64, .5)], .17), ("31:he", COLL[:2], .18), ("32", [(55, .15), (59, .15), (62, .5)], .16), ("32:he", COLL[:2], .18), ("33", COLL, .20), ("39:and", sc(HERO, .17, -12), .18), ("41", sc(HERO, .2, -12), .14), ("42:then:3", [(60, .2), (64, .2), (67, .3), (72, 1.0)], .19), ("43", sc(HERO[:5], .16, -12), .17),
                   ("44", COLL, .24), ("46", [(55, .2), (59, .2), (62, .7)], .17), ("47", sc(HERO, .16, -12), .20), ("47:dante", [(57, .3), (60, .3), (64, .3), (69, .8)], .19), ("48", [(60, .2), (64, .2), (67, .3), (72, 1.0)], .22), ("56:but", [(40, .7), (41, 1.0)], .15), ("57", COLL, .20)):
    x = at(a0)
    for m, ln in seq: place(music, horn(m, ln + .25, g), x); place(music, horn(m - 12, ln + .25, g * .6), x); x += ln
for ns, a, b, g in (([52, 53, 59], "0", "1:on", .8), ([52, 55, 61], "2:portal", "3", .6), ([52, 53, 58], "3:something", "3e+.2", .7), ([57, 60, 64], "7:it", "7e", .35), ([52, 55, 59, 64], "4:the", "4e+.1", .7), ([52, 58, 61], "8:the", "8:burst", .6), ([52, 59, 64, 67], "8:burst", "8:nobodys", 1.2), ([57, 60, 64], "8:nobodys", "8:he", .7), ([60, 65, 69, 72], "9", "9:the", .9), ([52, 58, 61], "9:it", "9e", .35), ([52, 53, 58], "10:the:1", "10e+.2", .8), ([52, 53, 58], "17:secret", "17:then", 1.3), ([52, 53, 59], "11:it", "11e+.2", .6), ([52, 58, 61], "13", "13:black", .7), ([52, 53, 58], "14", "14e", .7), ([57, 60, 64], "20:he", "20e", .35), ([60, 64, 67, 72], "23:and", "24", 1.0), ([60, 64, 67, 72], "24", "25", 1.1),
                    ([52, 53, 59], "26:the", "26e+.2", .7), ([52, 53, 58], "27", "28", 1.1), ([52, 58, 61], "28", "28:and", 1.0), ([57, 60, 64, 69], "28:and", "29:a", .6), ([60, 65, 69], "29:a", "29e", .7), ([52, 53, 58], "30", "30e+.2", .8), ([52, 58, 61], "33", "33e+.2", .8), ([60, 64, 67], "38:it:1", "38e+.2", .6), ([60, 64, 67], "39:and", "39e", .7), ([60, 64, 67, 71], "42", "42:then:2", .5), ([60, 64, 67, 72], "42:then:2", "43:they", 1.0), ([52, 53, 58], "43:they", "43e+.2", .9),
                    ([52, 53, 58], "44", "45:one-.2", 1.0), ([60, 64, 67, 72], "47", "48", .9), ([60, 64, 67, 72], "48", "49-.15", 1.3), ([57, 60, 64], "51", "51e+.2", .3), ([60, 64, 67], "53", "53e", .5), ([60, 65, 69], "54", "54e", .4), ([60, 64, 67], "55:so", "55e+.3", .5), ([52, 53, 59], "56:but", "56e", .6), ([52, 53, 58], "57", None, 1.0)):
    choir(ns, at(a), at(b) - at(a), g * .28)
RISE = [(at(k) - ln, at(k)) for k, ln in (("3:something", .3), ("6", .25), ("7", .2), ("8:burst", .6), ("8:legendary", .2), ("9", .25), ("13:black", .5), ("22:he", .3), ("23:and", .4), ("24", .3), ("27", .5), ("31", .25), ("32:stopped", .2), ("42:opened", .3), ("44", .25), ("46:opened", .3), ("47", .2), ("48:apart", .5), ("56:opened", .5))]
for t0, t1 in RISE:
    n = int(max(.2, t1 - t0) * SR); tt = np.linspace(0, 1, n)
    place(music, (lp(rng.standard_normal(n), 3500) * tt ** 3 * .08 + np.sin(2 * np.pi * np.cumsum(180 + 620 * tt ** 2) / SR) * tt ** 2 * .04).astype(np.float32), t0)
_hole = [("17:word+.15", "17:secret-.02", .0), ("7e+.05", "8-.02", .1), ("8:burst-.10", "8:burst-.01", .0), ("13:black+.05", "14-.05", .0), ("16:nothing-.03", "17-.03", .05), ("16:he", "16:nothing", .5), ("20:norman-.03", "20:he-.02", .35), ("21:bill+.15", "22-.05", .1), ("25:gone+.1", "26-.05", .25), ("26:itself+.3", "27-.45", .05), ("32:time+.1", "32:he-.02", .05), ("34:book+.1", "35-.05", .3), ("37e+.05", "38-.02", .5), ("39e+.02", "41-.05", .0), ("43e+.1", "44-.2", .05),
         ("45:one-.05", "45:humming-.5", .15), ("49-.15", "49+.1", .0), ("51e+.05", "52:nothing", .15), ("56:itself+.25", "57-.02", .15)]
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
def mist(t0, ln, g=.12): shh(t0, ln, g, 250, 1600)
def hum(seq, t0, g=.05):
    """a soft voice without words"""
    x = t0
    for m, ln in seq:
        n = int((ln + .08) * SR); tt = np.arange(n) / SR; ph = 2 * np.pi * np.cumsum(note(m - 12) * (1 + .006 * np.sin(2 * np.pi * 5.1 * tt))) / SR
        place(sfx, (lp(sum(np.sin(k * ph) / k ** 1.5 for k in range(1, 7)), 1100) * np.clip(tt / .06, 0, 1) * np.clip((ln + .08 - tt) / .08, 0, 1) * g).astype(np.float32), x); x += ln
def threads_(t0, ln, g=.3): shimmer(t0, ln, g, int(34 * ln)); slither(t0, ln, g * .6)
def whale(t0, ln=1.8, g=.3, f=150):
    n = int(ln * SR); u = np.linspace(0, 1, n); tt = np.arange(n) / SR; ph = 2 * np.pi * np.cumsum(f * (1 + .9 * np.sin(np.pi * u) ** 2 + .35 * u) * (1 + .012 * np.sin(2 * np.pi * 6 * tt))) / SR
    place(sfx, ((np.sin(ph) + .45 * np.sin(2 * ph) + .2 * np.sin(3 * ph)) * np.sin(np.pi * u) ** .6 * g).astype(np.float32), t0)
def page_(t0, g=.3): shh(t0, .16, g, 1600, 7000); shh(t0 + .10, .12, g * .6, 2200, 8000)
def lid(t0, g=.3): clink(t0, g * .4, 1500); thump(t0 + .03, g)
def cave_(a, b, g=.05):
    x = at(a); wind(x, at(b) - x, g * 1.3)
    while x < at(b) - .3: drip(x, g * rng.uniform(1.5, 4)); x += rng.uniform(.5, 1.1)
for a, b in (("0", "1:they"), ("2", "5"), ("10", "10:the:1"), ("11", "18"), ("56:but", None)): cave_(a, b)
# 1. the portal
slither(.0, 1.6, .5); bighit(.02, 1.4); growl(.05, 1.4, .6, 42); rumble(sfx, 0, 1.8, .9, 32); bubbles(sfx, 0, 1.6, 22, .12); heart(e("1:night"), .6); heart(e("1:turn") + .1, .5); breath(e("1:on") + .1, .7, .14); gongs(e("1:they"), .5); steps(sfx, e("1:they"), e("2"), .17, .4); wind(e("1:they"), 1.3, .16)
whoosh(sfx, e("2"), .8); stone(e("2"), 1.0, .4); mob(e("2"), 1.5, .06); swirl(sfx, e("2:and"), 2.0, .5); bubbles(sfx, e("2:portal"), 1.4, 18, .12); rumble(sfx, e("2:portal"), 1.5, .5, 40)
slither(e("3"), .7, .3); plop(e("3:hand") + .15, .5); splash(sfx, e("3:hand") + .2, .3, .7); bighit(e("3:takes"), 1.3); growl(e("3:takes"), .7, .5, 48); clap_(e("3:takes") + .05, .4)
magic(e("4") - .05, .14, 300, 2000, .7); shimmer(e("4:power") - .1, 1.0, .6, 36); bighit(e("4:power"), 1.1); suckin(e("4:and") + .05, 1.0, .5); threads_(e("4:and"), 1.0, .3)
for k in range(5): stomp(e("4:the") + .10 + k * .33, .5 + .18 * k); bigbell(e("4:the") + .10 + k * .33, .22, 1.0 + .25 * k, 2.0)
stone(e("4:the"), 1.7, .5); suckin(e("4:and:1"), .8, .7); threads_(e("4:and:1"), .8, .5)
ting(sfx, e("5") + .05, .2); growl(e("5"), .7, .16, 100); wind(e("5:ollies"), 3.6, .24); fire(sfx, e("5:ollies"), 1.6, .25); snowstep(e("5:ollies"), e("5:ollies") + .6, .33, .12); threads_(e("5:it"), 1.8, .3); hum(sc(SONG[:7], .2), e("5:song"), .05)
bigbell(e("6") + .02, .3, 1.25, 2.0); growl(e("6"), .9, .35, 65); zap(sfx, e("6:gets"), .18); zap(sfx, e("6:rare"), .2)
for k in range(4): zap(sfx, e("6:lightning") + k * .20, .24)
thunder(e("6:lightning") - .05, 1.3); clap_(e("6:fists"), .6); growl(e("6:fists"), .5, .4, 55); munch(e("6:his") - .1, 2, .35); shh(e("6:everything"), 1.0, .4, 400, 3000); clatter(sfx, e("6:everything"), 6, .2, .08)
bigbell(e("7") + .02, .36, 1.5, 2.2); whoosh(sfx, e("7:hundred"), .5); shimmer(e("7:epic") - .1, .6, .5, 24); clop(e("7:epic"), .5); clop(e("7:epic") + .15, .4)
steps(sfx, e("7:shes"), e("7:it"), .075, .7); wind(e("7:shes"), 1.2, .7)
for k in range(4): whoosh(sfx, e("7:shes") + .1 + k * .28, .8)
for k in range(7): clop(e("7:shes") + k * .15, .4)
suckin(e("7:it") + .05, 1.0, .5); place(sfx, sweep(1500, 180, 1.1, .08), e("7:it") + .1); wind(e("7:color"), .7, .1)
# Dante's turn
steps(sfx, e("8"), e("8:the"), .28, .45); heart(e("8:dantes"), .6); heart(e("8:turn"), .7); suckin(e("8:the"), e("8:burst") - e("8:the"), .9); mob(e("8"), 1.2, .05)
PB = e("8:burst"); bighit(PB, 3.0); thunder(PB, 2.0); rumble(sfx, PB, 4.2, 1.4, 30); stone(PB, 1.5, .8); scream(PB + .1, .9, .3)
for k in range(15): zap(sfx, PB + k * .21, .22 if k < 8 else .12)
for k in (.55, 1.0, 1.7): thunder(PB + k, 1.1)
NO = e("8:noctis"); monster(NO - .05, 1.1, 1.5); stomp(NO + .25, 2.0); flap(NO, 1.2, 4, .8); bighit(e("8:legendary"), 2.4); bigbell(e("8:legendary"), .8, .7, 4.0); growl(e("8:legendary") + .2, .8, .8, 38)
for k in range(8): thump(e("8:seen") + .1 + k * .06, .5)
mob(e("8:nobodys"), 1.4, .12); heart(e("8:hundred"), .6)
flap(e("8:he"), 1.3, 3.6, .7); fire(sfx, e("8:he"), 1.4, .6); bighit(e("8:black"), 1.5); fireball(sfx, e("8:fire") - .1, .6); wind(e("8:it:1"), 1.0, .14); giggle(e("8:it:1") + .1, .7, 240, .05); heart(e("8:laugh"), .5)
# the only Mythic
bigbell(e("9") + .05, .9, .5, 4.5); stomp(e("9") + .05, 1.4); rumble(sfx, e("9"), 1.3, .6, 32); shimmer(e("9:mythic") - .2, 1.0, .6, 36); tock(e("9") + .1, 1.2, .3, .10)
templebell(e("9:stop"), .4); place(sfx, sweep(1600, 200, .6, .14), e("9:stop")); steps(sfx, e("9:so"), e("9:it"), .42, .4); shh(e("9:runs"), .5, .3, 400, 2400); falls(e("9:whole") - .1, 6, .3, .25); wind(e("9:it"), 2.4, .12); tock(e("9:it"), 2.4, .6, .09); heart(e("9:eyes"), .5); heart(e("9:years"), .5)
# 2. the books, the Collector, the wall
for k in ("10:write", "10:down", "10:books"): scribble(e(k), 4, .28)
page_(e("10:books") + .1, .35); growl(e("10:write"), .5, .15, 90); stomp(e("10:the:1"), 1.2); rumble(sfx, e("10:the:1"), 1.6, 1.0, 28); growl(e("10:comes") - .1, 1.1, .6, 36); wind(e("10:nobodys"), 1.0, .3)
for k in range(6): steps(sfx, e("11") + k * .4, e("11") + k * .4 + .05, .2, .22) if k < 3 else None
fire(sfx, e("11"), 3, .07); heart(e("11:it"), .5); heart(e("11:nothing"), .6); stone(e("11:under"), .8, .2); cracks(sfx, e("11:scratched") - .1, e("11:scratched") + .4, 22, .5); bighit(e("11:run"), 1.0); heart(e("11:run") + .25, .5)
steps(sfx, e("12"), e("12") + .9, .24, .35); plop(e("12:hand") + .2, .5); splash(sfx, e("12:in"), .25, .7); bubbles(sfx, e("12:blood"), .5, 8, .1); heart(e("12:nothing"), .5); heart(e("12:it"), .5)
suckin(e("13") + .05, e("13:black") - e("13") - .05, .8); BL_ = e("13:black"); bighit(BL_, 2.2); place(sfx, sweep(700, 60, .9, .25), BL_)
for k in range(8): shh(BL_ + k * .03, .25, .2, 900, 5000)
mob(BL_ + .25, .8, .08); breath(BL_ + .4, .5, .18); heart(BL_ + .6, .7)
slither(e("14"), 1.2, .5); splash(sfx, e("14"), .3, 1.0); creak(sfx, e("14:bent"), .24); stomp(e("14:over"), .9); creak(sfx, e("14:stood"), .30); stone(e("14:stood"), 1.2, .5); rumble(sfx, e("14:kept"), 1.1, 1.1, 30); creak(sfx, e("14:standing"), .34); heart(e("14:up:1"), .7)
creak(sfx, e("15:carried"), .16); lid(e("15:case"), .4); steps(sfx, e("15:stepped") - .5, e("15:back") + .2, .10, .7); growl(e("15:every"), .8, .5, 50); stone(e("15:stepped"), .7, .6); clatter(sfx, e("15:stepped"), 10, .3, .2)
heart(e("16"), .4); heart(e("16:do"), .4); heart(e("16:me"), .5); wind(e("16:he"), 1.4, .2); bighit(e("16:nothing") + .05, 1.0)
for k in range(5): ting(sfx, e("17") + .15 + k * .26, .16); bigbell(e("17") + .15 + k * .26, .10, 1.0 + .25 * k, 1.2)
heart(e("17:there"), .6); heart(e("17:wasnt"), .6); breath(e("17:he"), .5, .14); heart(e("17:just"), .6); whisper(sfx, e("17:whispered"), .7, .10)
SE = e("17:secret"); bighit(SE, 2.8); bigbell(SE, .9, .5, 4.0); rumble(sfx, SE, 1.4, 1.3, 26); growl(SE + .1, 1.0, .8, 32)
scream(e("17:then"), .7, .25); steps(sfx, e("17:then"), e("18"), .09, .8); clatter(sfx, e("17:ran"), 10, .3, .25)
# 3. the room
fire(sfx, e("18"), 10, .05); wind(e("18"), 9.5, .08); creak(sfx, e("18:stood"), .14); creak(sfx, e("18:corner"), .10)
for k in range(9): clink(e("18:shaking") - .2 + k * .085, .05, 1800 + 90 * (k % 3))
flap(e("18:gave"), .3, 9, .3); shh(e("18:blanket") - .1, .5, .3, 400, 2400); breath(e("18:blanket") + .1, .6, .12)
for k in ("19:wrote", "19:wrote:1", "20:wrote", "20:until", "20:sun"): scribble(e(k) - .05, 6, .30)
munch(e("19:bread") + .1, 3, .2); cracks(sfx, e("19:half"), e("19:half") + .12, 8, .3); ting(sfx, e("20:norman"), .2); creak(sfx, e("20:him:1"), .08); birds(e("20:sun") - .2, 2.0, .045); shimmer(e("20:sun"), .9, .25, 16); page_(e("21"), .35); page_(e("21:thats") - .1, .3); heart(e("21:bill"), .7); heart(e("21:bill") + .5, .5)
# 4. fire and sea
mob(e("22"), 1.6, .08); flap(e("22"), 1.2, 4, .5); whoosh(sfx, e("22:dante"), .6); fire(sfx, e("22:curse"), 1.0, .4); SKY = e("22:he") + .02; bighit(SKY, 2.2); fireball(sfx, SKY, .9); fire(sfx, SKY, 5.3, 1.0); thunder(SKY + .3, 1.2); scream(SKY + .2, .9, .25); rumble(sfx, SKY, 4, .7, 36)
for k in range(5): fireball(sfx, e("23") + .1 + k * .38, .4)
yelp(e("23:help") - .05, .5, .06, 560); lid(e("23:opened"), .7); magic(e("23:opened"), .16, 200, 1500, .7); rumble(sfx, e("23:case"), .6, .8, 40); WH = e("23:and") + .05; bigsplash(WH, 1.0); bighit(WH, 2.0); whale(WH + .05, 1.5, .5, 130); rain(WH + .1, 1.0, .3)
SEA = e("24") - .02; rumble(sfx, SEA - .1, 1.8, 1.6, 30); splash(sfx, SEA, 1.0, 2.6); shh(SEA, 1.9, .9, 200, 2600); whale(SEA + .5, 1.3, .4, 170); bigsplash(SEA + 1.1, 1.0); bighit(SEA + 1.35, 1.4); scream(SEA + .3, 1.0, .2)
shh(e("25") - .05, 1.3, 1.0, 2500, 11000); bigsplash(e("25:fire"), .8); mist(e("25:went"), 1.0, .5); suckin(e("25:norman") + .05, e("25:case") - e("25:norman"), .9); swirl(sfx, e("25:norman"), .8, .7); lid(e("25:case") + .02, 1.3); bighit(e("25:case") + .02, 1.0)
for k in range(9): drip(e("25:sea") - .2 + k * .17, .16)
breath(e("25:gone") + .1, .5, .14)
steps(sfx, e("26"), e("26:and"), .36, .35); stomp(e("26") + .1, .3); stomp(e("26") + .75, .3); wind(e("26"), 3.0, .14); creak(sfx, e("26:church"), .14); BE = e("26:bell") - .02; bigbell(BE, .8, .9, 4.0); bigbell(BE + .58, .7, .9, 3.5); bigbell(BE + 1.16, .6, .9, 3.0)
# 5. the Collector
CH_ = L0(27) + .16; cracks(sfx, CH_ - .3, CH_ + .1, 30, .8); bighit(CH_, 3.0); stomp(CH_, 2.6); thunder(CH_, 1.6); stone(CH_, 2.2, 1.6); clatter(sfx, CH_ + .2, 50, 1.0, .5); bigbell(CH_ + .1, .5, .7, 2.5); monster(e("27:and"), 1.8, 1.4); rumble(sfx, CH_, 3.0, 1.6, 26); scream(e("27:climbed"), 1.2, .3); stomp(e("27:climbed") + .1, 2.0); stomp(e("27:out") + .2, 2.0); threads_(e("27:and"), 1.6, .3)
stone(e("28"), 1.4, 1.0); stomp(e("28:taller"), 1.6); stomp(e("28:mountain"), 1.8); growl(e("28"), 1.4, .8, 34); threads_(e("28:and"), 2.0, .5); hum(sc(SONG[:5], .2, 5), e("28:everything"), .03); hum(sc(SONG, .18), e("29"), .05); threads_(e("29"), 3.0, .5); giggle(e("29:laughs"), .7, 420, .07); giggle(e("29:laughs") + .2, .7, 300, .05); magic(e("29:million"), .10, 400, 1900, .8); wind(e("29:a"), 1.4, .2)
growl(e("30"), 1.8, .9, 32); rumble(sfx, e("30"), 1.8, .9, 26); stone(e("30:one"), 1.0, .5); heart(e("30:me"), .7)
flap(e("31"), .9, 6, .7); fire(sfx, e("31"), 1.2, 1.0); fireball(sfx, e("31:hit") - .05, 1.0); bighit(e("31:him") + .1, 2.0); monster(e("31:hit"), .6, .7); suckin(e("31:he"), .75, 1.0); threads_(e("31:he"), .8, .4); growl(e("31:took"), .6, .7, 40)
TS = e("32:stopped"); templebell(TS, .6); place(sfx, sweep(1700, 150, .6, .2), TS); bighit(TS, 1.3); tock(TS + .15, .5, .16, .14); stomp(e("32:he"), 2.0); stone(e("32:he"), .9, 1.0); clink(e("32:took"), .4, 1300); shatter(sfx, e("32:took:0") + .15, .7); tock(e("32:the:1"), .5, .09, .12)
whoosh(sfx, e("33") - .05, 1.2); stomp(e("33:picked"), 1.8); creak(sfx, e("33:up"), .24); whoosh(sfx, e("33:up"), 1.0); yelp(e("33:picked"), .6, .06, 600); growl(e("33:then:1"), .9, 1.0, 32); rumble(sfx, e("33:then:1"), 1.0, 1.0, 26)
whoosh(sfx, e("34:threw"), .8); flap(e("34:threw"), .8, 14, .3); clap_(e("34:book") + .05, .6); page_(e("34:book") + .15, .35)
# 6. the pages
for k in ("35", "36", "37"): page_(e(k) - .05, .5)
shh(e("35:blanket") - .15, .4, .3, 400, 2400); cracks(sfx, e("36:bread"), e("36:bread") + .15, 8, .3); ting(sfx, e("36:bigger"), .22); ting(sfx, e("37:name:1"), .28); shimmer(e("37:have"), 1.1, .35, 22); heart(e("38:what"), .4); breath(e("38:owed"), .5, .14); shimmer(e("38:it:1"), 1.0, .3, 20); heart(e("38:me"), .7); wind(e("38"), 2.3, .12)
rumble(sfx, e("39"), 3.0, .6, 30); wind(e("39"), 3.2, .3); steps(sfx, e("39"), e("39") + .5, .25, .5); bighit(e("39:yelled"), 1.1)
ST_ = e("40:stopped"); stone(e("40"), .5, .8); thump(ST_, 1.0); wind(ST_, 1.0, .2); heart(ST_ + .35, .7)
magic(e("41:demons"), .10, 300, 1700, .7); fire(sfx, e("41"), 1.2, .3); zap(sfx, e("41:gave"), .16); shimmer(e("41:powers"), .8, .5, 26); growl(e("41:he"), 1.2, .5, 38); threads_(e("41:he"), 1.2, .25)
for k, f in (("42:opened", 1.0), ("42:then:1", 1.25), ("42:then:2", 1.5), ("42:then:3", 1.9), ("42:then:4", 2.3)): page_(e(k) - .03, .7); magic(e(k), .13, 400 * f, 1700 * f, .5); shimmer(e(k), .7, .6, 30); bigbell(e(k) + .02, .3, f, 1.8); stomp(e(k) + .03, .3 + .4 * f)
growl(e("42:dantes"), .6, .6, 46); templebell(e("42:mayors"), .4)
for k in range(12): page_(e("43") + k * .08, .3); ting(sfx, e("43") + k * .08, .14)
shimmer(e("43"), 1.3, .6, 50); stomp(e("43:they"), 1.4); heart(e("43:his"), .8); breath(e("43:his") + .1, .5, .2)
SC = e("44:screamed") - .05; monster(SC, 1.6, 1.9); roar(sfx, SC, 1.2, 1.2, 190, 70); thunder(SC, 1.4); rumble(sfx, SC, 2.4, 1.6, 28); TH_ = e("44:and"); bighit(TH_, 2.0); scream(TH_ + .1, 1.2, .3)
for k in range(7): (thunder, fireball, bighit)[k % 3](TH_ + .1 + k * .24, 1.0) if k % 3 != 1 else fireball(sfx, TH_ + .1 + k * .24, .8)
clatter(sfx, TH_, 40, 1.2, .4); zap(sfx, TH_ + .3, .25); zap(sfx, TH_ + .9, .25)
steps(sfx, e("45"), e("45:one"), .085, .8); bighit(e("45:bottom"), 1.0); fireball(sfx, e("45:his"), .5); clatter(sfx, e("45:bottom"), 20, .5, .3); threads_(e("45:one"), 1.0, .3); hum(sc(SONG, .26), e("45:humming") - .45, .09); shimmer(e("45:humming"), 1.4, .4, 24)
# 7. the coat comes apart
clap_(e("46:grabbed") + .05, .6); ting(sfx, e("46:grabbed") + .05, .4); bighit(e("46:grabbed") + .05, 1.0); lid(e("46:opened"), .9); magic(e("46:case") - .1, .16, 200, 1500, .6); rumble(sfx, e("46:case"), .6, .8, 38)
whale(e("47"), 1.6, .55, 120); bigsplash(e("47") + .02, 1.0)
for k in ("47:pulled", "47:pulled:1", "47:pulled:2"): tight(e(k) - .2, .7, .10, 220); creak(sfx, e(k), .3); stomp(e(k), .8)
steps(sfx, e("47:dante"), e("47:dante") + .6, .10, .6); mob(e("47:he"), 1.0, .14); tight(e("47:he"), 1.1, .13, 320); monster(e("47:he"), 1.2, .8); whale(e("47:left"), 1.4, .4, 150)
AP = e("48") + .05; threads_(AP, 2.0, 1.0); swirl(sfx, AP, 1.9, .9); cracks(sfx, AP, AP + 1.4, 60, .7); monster(AP, 1.5, 1.2); bighit(e("48:apart"), 2.6); rumble(sfx, AP, 1.9, 1.3, 30); hum(sc(SONG[:9], .15, 5), AP + .5, .06); shimmer(AP + .6, 1.6, 1.0, 90); place(sfx, sweep(200, 1900, .8, .14), e("49") - .95)
wind(e("49"), 3.0, .14); shimmer(e("49"), 2.0, .25, 24)
for k in range(8): clink(e("49:shaking") - .1 + k * .085, .05, 2300 + 80 * (k % 3))
breath(e("49:cold"), .6, .12); wind(e("50"), 3.0, .08); threads_(e("50:i"), 1.2, .15); shh(e("51:gave") - .05, .6, .35, 400, 2400); flap(e("51:jacket") - .2, .3, 9, .25); breath(e("51:jacket") + .1, .5, .1); ting(sfx, e("52:nothing"), .25); shimmer(e("52:nothing"), 1.2, .4, 26); birds(e("52"), 1.4, .03)
# 8. everything goes home
threads_(e("53"), 2.2, .35); ting(sfx, e("53:laughed") - .15, .3); giggle(e("53:laughed") - .1, 1.5, 250, .22, 7); giggle(e("53:then"), 1.6, 265, .24, 8); giggle(e("53:then") + .3, 1.2, 400, .10, 7.5); giggle(e("53:then") + .5, 1.0, 500, .07, 8); birds(e("53"), 8, .03)
breath(e("54:eyes"), .8, .16); snore(e("54:slept"), .30); wind(e("54:he"), 1.2, .14); shimmer(e("54:spring") - .2, .8, .35, 20)
fire(sfx, e("55"), 4.2, .05); page_(e("55:book"), .4); page_(e("55:it") - .1, .35); heart(e("55:pay"), .4); birds(e("55:so"), 1.6, .04); breath(e("55:stay"), .6, .1); steps(sfx, e("56"), e("56:but"), .3, .3); birds(e("56"), 1.5, .04)
PO = e("56:opened"); rumble(sfx, e("56:but") + .4, 2.0, .9, 30); slither(PO - .4, 1.4, .5); bighit(PO, 1.8); swirl(sfx, PO, 1.3, .8); bubbles(sfx, PO, 1.2, 18, .12); heart(e("56:itself") + .25, .7)
slither(e("57"), 2.0, .6); growl(e("57"), 1.8, .8, 36); heart(e("57:already"), .7); heart(e("57:her"), .8); stomp(e("57:name"), 1.3); hum(sc(SONG[:4], .3, -5), e("57:knows"), .05)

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
                "-filter_complex", "[1]asplit=3[v][vk][vs];[0][vk]sidechaincompress=threshold=0.04:ratio=6:attack=20:release=350[m];[2][vs]sidechaincompress=threshold=0.035:ratio=4:attack=12:release=220[fx];"
                f"[m]volume=0.72[mm];[fx]volume=0.58[s];[v]volume=1.25[vv];[mm][s][vv]amix=inputs=3:normalize=0,volume={gain}dB,alimiter=limit=0.89:level=false[o]",
                "-map", "[o]", "-ar", "48000", "-ac", "2", f"{FD}/audio.wav"], check=True)
out = subprocess.run(["ffmpeg", "-nostdin", "-i", f"{FD}/audio.wav", "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr
print("loudness", [l for l in out.splitlines() if "I:" in l][-1].strip())

