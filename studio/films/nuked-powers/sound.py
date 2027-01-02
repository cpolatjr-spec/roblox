"""Timeline + soundtrack for "We Got NUKED... Now We Have Powers".

Places the narration lines with pauses, writes timeline.js (line times, the start of every word, captions) and
renders the score + sound effects + voice mix to audio.wav.
Run: python3 films/nuked-powers/sound.py [master_gain_dB] [--timeline]   (aim for about -14.5 LUFS; it prints the loudness)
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
_PAUSE = {1: .12, 2: .10, 3: .10, 4: .12, 5: .30, 6: .08, 7: .55, 8: .10, 9: .30, 10: .22, 11: .22, 12: .22, 13: .22, 14: .25, 15: .15, 16: .12, 17: .12, 18: .30, 19: .25, 20: .22, 21: .45, 22: .15, 23: .45, 24: .30, 25: .40, 26: .40, 27: .45, 28: .12, 29: .15, 30: .40, 31: .25, 32: .20, 33: 1.15, 34: .30, 35: .15, 36: .55, 37: .25, 38: .20, 39: .65}
SEQ = [("P", 0.05, 0)] + [("L", i, _PAUSE.get(i, 0.12)) for i in range(1, len(TXT) + 1)]

YE, GY, BL, PU, RE, PI_, OR = "#ffd23c", "#c8d4dc", "#5ab4ff", "#c07aff", "#ff4a3a", "#ff8ad0", "#ff9a3a"
GR = "#7aff6a"
COLORS = {1: {"nuked": RE, "superpowers": GR}, 2: {"ten": YE, "thousand": YE, "rock": OR}, 3: {"spear": OR, "arrows": OR, "cannons": OR, "tanks": OR}, 4: {"bigger": RE}, 5: {"grim": RE, "biggest": RE}, 6: {"science": GR, "lab": GR, "held": YE, "door": YE}, 7: {"bomb": RE, "lab": GR},
          8: {"radiation": GR, "chemicals": PI_, "door": YE}, 9: {"power": GR, "holding": YE}, 10: {"toaster": OR, "breakfast": YE}, 11: {"umbrella": PI_}, 12: {"hose": BL, "shower": BL}, 13: {"firework": RE, "new": YE, "year": YE}, 14: {"dinosaur": GR, "math": YE},
          15: {"door": YE, "nothing": RE}, 16: {"doors": YE}, 17: {"sky": BL, "square": YE}, 18: {"fridge": YE, "school": YE}, 19: {"roof": RE}, 20: {"grim": RE}, 21: {}, 22: {"fire": RE, "leg": GR}, 23: {"sneezed": YE, "toast": OR}, 24: {"winning": YE},
          25: {"powers": GR, "green": GR}, 26: {"sandwich": OR, "last": RE, "year": RE}, 27: {"giant": GR, "moldy": GR, "mutant": GR, "zombie": GR}, 28: {"fire": RE, "river": BL, "toast": OR}, 29: {"last": RE, "again": RE}, 30: {"handle": GR}, 31: {"tired": YE},
          32: {"door": YE, "anywhere": GR}, 33: {"sea": BL}, 34: {"green": GR, "mold": GR}, 35: {"small": YE, "wet": BL}, 36: {"under": YE}, 37: {"sun": YE, "round": YE}, 38: {"over": YE}, 39: {"grim": RE, "hold": YE, "anything": YE}}
RANKS = {}
# the user doesn't want the rarities spoken: the first word of these lines is cut out of the take, at the silence after it (seconds)
CUT = {10: .39, 11: .505, 12: .465, 13: .70, 14: .55, 32: .53}
for _i, _c in CUT.items(): META[_i] = {**META[_i], "dur": round(META[_i]["dur"] - _c, 3), "text": META[_i]["text"].split(" ", 1)[1]}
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
        if starts and v in CUT: starts = [x - CUT[v] for x in starts[1:]]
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
# ---- "We Got NUKED... Now We Have Powers": dark A and E minor; Ollie's song (SONG) is a music box that comes back at the thread and at the end; the Collector has three low notes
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
    ("0", "1:and", ["Em", "F"], M, MARCH, .46, "h", .09, .10, .18, 1900), ("1:and", "2", ["C", "D"], FA, WAR, .56, "h", .13, .13, .22, 3500),
    ("2", "2:the", ["Am", "G"], SL, "T..K", .36, "u", .10, 0, .11, 1500), ("2:the", "3", ["Am", "G"], M, "T.K.", .40, "l", .10, 0, .10, 1700), ("3", "3:then", ["Am", "G"], M, "T.K.T.KK", .46, "l", .11, .06, .12, 1900), ("3:then", "3:then:1", ["D", "C"], M, MARCH, .50, "l", .12, .08, .15, 2400), ("3:then:1", "3:then:2", ["F", "G"], FA, WAR, .54, "h", .12, .11, .18, 2700), ("3:then:2", "4", ["Em", "F"], FA, WAR, .60, "h", .11, .15, .22, 2900),
    ("4", "4:somebody", ["Am", "E"], SL, WALTZ, .18, "u", .11, 0, .09, 1500, 6), ("4:somebody", "4e", ["Em", "F", "Bb"], FA, WAR, .54, None, 0, .13, .18, 2200), ("5", "5:threw", ["Em", "F"], SL, "T...", .42, "l", .09, 0, .14, 1400), ("5:threw", "5e+.2", ["Em", "dim"], M, "T..KT.KK", .52, None, 0, .13, .20, 1900),
    ("6-.1", "6:under", ["Em", "D"], FA, WAR, .52, "h", .11, .13, .16, 2600), ("6:under", "7", ["C", "D", "Em"], FA, WAR, .50, "h", .12, .12, .18, 2900), ("7", "7:lab", ["dim"], SL, "T...", .46, None, 0, 0, .20, 1200),
    ("8", "8:and", ["Em", "C"], SL, "K...", .30, "g", .07, 0, .16, 1700), ("8:and", "9", ["Em", "F"], M, MARCH, .38, "g", .07, .07, .17, 2000), ("9", "9e+.1", ["C", "D"], M, "T..KT.KK", .46, "h", .12, .08, .22, 3200),
    ("10", "10:now", ["C", "G"], SL, "K.r.", .30, "u", .13, 0, .09, 1900, 4), ("10:now", "10e+.1", ["F", "G"], M, MARCH, .42, "u", .13, .06, .13, 2600), ("11", "11:nobody", ["F", "C"], SL, "K.r.", .30, "u", .13, 0, .10, 2000, 4), ("11:nobody", "11e+.1", ["D", "G"], M, MARCH, .44, "u", .13, .07, .14, 2700), ("12", "12:now", ["Am", "F"], SL, "K.r.", .32, "u", .13, 0, .11, 2000, 4), ("12:now", "12e+.1", ["C", "G"], M, MARCH, .46, "h", .13, .08, .16, 2900),
    ("13", "13:we", ["D", "A"], M, "T.K.", .40, "h", .11, .08, .14, 2400), ("13:we", "13e+.1", ["D", "G", "A"], FA, WAR, .56, "h", .14, .12, .22, 3900), ("14", "14:he", ["Em", "C"], M, "T..KT.KK", .46, "h", .11, .09, .16, 2400), ("14:he", "14e+.1", ["C", "G"], SL, WALTZ, .22, "u", .12, 0, .10, 1900, 6),
    ("15", "15e+.1", ["Am", "F"], SL, "", 0, "g", .06, 0, .09, 1200, 6), ("16", "17", ["C", "G"], SL, WALTZ, .18, "u", .11, 0, .09, 1600, 6), ("17", "18", ["F", "C", "G"], SL, WALTZ, .20, "u", .11, 0, .12, 2000, 6), ("18", "18:walked", ["Am"], SL, WALTZ, .14, "g", .07, 0, .11, 1500, 6), ("18:walked", "18e+.1", ["dim", "C"], SL, "K..r", .22, "g", .07, 0, .11, 1700, 6),
    ("19", "19:took", ["Em", "dim"], M, "T.K.T.KK", .50, None, 0, .11, .17, 1600), ("19:took", "20", ["Em", "F"], M, WAR, .58, None, 0, .15, .22, 2400), ("20", "20e+.05", ["Em", "F"], SL, "T...", .48, "l", .09, 0, .18, 1500), ("21", "22", ["C", "D"], FA, WAR, .62, "h", .13, .14, .26, 4000),
    ("22", "22:and", ["Em", "C", "D"], FA, WAR, .62, "h", .14, .15, .24, 4000), ("22:and", "22e+.1", ["G"], SL, WALTZ, .18, "u", .12, 0, .09, 1800, 6), ("23", "23:sneezed", ["Am"], SL, "", 0, "u", .11, 0, .09, 1500), ("23:sneezed+.1", "24", ["C", "G", "D"], FA, WAR, .60, "h", .14, .14, .24, 4000), ("24", "25", ["C", "G", "D", "Em"], FA, WAR, .60, "h", .14, .14, .26, 4200),
    ("25", "25:green", ["Em", "F"], M, "T...K...", .44, "l", .10, .06, .14, 1600), ("25:green", "26", ["dim"], SL, "T...", .44, None, 0, 0, .15, 1100), ("26", "26e+.1", ["Am", "dim"], SL, WALTZ, .18, "g", .07, 0, .11, 1200, 6), ("27", "28", ["Em", "F", "dim"], M, "T..KT.KK", .62, None, 0, .16, .25, 2300),
    ("28", "28:and", ["Em", "D", "F"], FA, WAR, .58, "h", .11, .15, .20, 2800), ("28:and", "28e+.1", ["C"], SL, WALTZ, .22, "u", .12, 0, .11, 1900, 6), ("29", "30", ["Em", "F"], FA, WAR, .58, None, 0, .15, .18, 2300), ("30", "30:and", ["Em", "dim"], M, "T.K.T.KK", .54, None, 0, .13, .18, 1900), ("30:and", "30e+.1", ["Am", "F"], SL, "", 0, "g", .07, 0, .15, 1700),
    ("31", "31e+.2", ["F"], SL, "", 0, "g", .08, 0, .16, 2000), ("32", "32:so", ["C", "G", "Am"], M, MARCH, .44, "h", .12, .08, .20, 3000), ("32:so", "33", ["F", "G"], FA, WAR, .56, "h", .14, .13, .24, 3800), ("33", "34", ["C", "G", "Am", "F"], FA, WAR, .66, "h", .15, .15, .30, 4500), ("34", "34:and", ["C", "G"], FA, WAR, .64, "h", .15, .14, .28, 4500), ("34:and", "35", ["F", "C"], SL, "T..K", .40, "h", .12, 0, .22, 3600),
    ("35", "35e+.05", ["C", "G"], SL, WALTZ, .20, "u", .13, 0, .10, 1900, 6), ("36", "36e+.3", ["Am", "G"], SL, WALTZ, .22, "u", .13, 0, .10, 1900, 6), ("37", "37:oh-.1", ["F", "C"], SL, WALTZ, .16, "g", .08, 0, .14, 2100, 6), ("37:its", "38", ["G", "C"], SL, WALTZ, .20, "h", .11, 0, .18, 2900, 6), ("38", "39", ["F", "G", "C"], M, MARCH, .46, "h", .14, .08, .24, 4000), ("39", "39:and", ["C", "Am"], SL, WALTZ, .20, "u", .12, 0, .11, 1900, 6), ("39:and", None, ["F", "G", "C"], SL, WALTZ, .24, "u", .13, 0, .12, 2200, 6)):
    play(*q)
S4 = .18
SONG = [(67, 1), (72, 1), (76, 2), (74, 1), (72, 1), (74, 2), (67, 2), (69, 1), (72, 1), (77, 2), (76, 1), (74, 1), (72, 4)]                # the bunker's little tune
HERO = [(64, 2), (67, 1), (72, 3), (71, 1), (67, 1), (74, 2), (76, 5)]                                                                     # the door tune
sc = lambda s, st=S4, k=0: [(m + k, l * st) for m, l in s]
for a0, seq, g, v in (("4", sc(SONG[:5], .2), .05, "f"), ("10", sc(SONG[:5], .2), .05, "f"), ("12", sc(SONG[:5], .2), .05, "f"), ("14:he", sc(SONG[:5], .2), .05, "f"), ("15", sc(HERO[:5], .26), .07, "b"), ("16", sc(SONG, .18), .05, "f"), ("17", sc(SONG, .22), .06, "f"), ("18", sc(HERO[:4], .22, 12), .05, "b"), ("22:and", sc(SONG[:4], .18), .05, "f"), ("26", sc(HERO[:3], .25, -12), .05, "b"), ("30:and", sc(HERO, .17), .08, "b"), ("31", sc(HERO[:4], .18, 12), .06, "b"),
                      ("35", sc(SONG, .17), .05, "f"), ("37", sc(SONG[:8], .22), .07, "b"), ("37:its", sc(HERO[:3], .17), .05, "f"), ("38", sc(HERO, .16, 12), .06, "b"), ("39", sc(SONG, .2), .055, "f")):
    x = at(a0)
    for m, ln in seq: place(music, flute(m, ln + .12, g) if v == "f" else glock(m, g), x); x += ln
GRIM = [(40, .35), (41, .35), (46, .9)]                                            # General Grim
for a0, seq, g in (("0", [(40, .5), (46, .9)], .20), ("1:and", [(60, .15), (64, .15), (67, .9)], .18), ("3:then:2", GRIM[:2], .18), ("5", GRIM, .18), ("5:threw", [(40, .5), (46, .8)], .20), ("7", [(40, .8), (41, .8)], .22), ("9", [(55, .3), (60, .3), (64, 1.0)], .15), ("13:we", [(62, .15), (66, .15), (69, .8)], .17), ("19:took", GRIM, .24), ("20", GRIM, .24), ("21", [(60, .15), (64, .15), (67, .9)], .24), ("22", sc(HERO, .14, -12), .20), ("24", [(60, .2), (64, .2), (67, .3), (72, 1.0)], .22), ("25", GRIM, .18), ("27", GRIM, .24), ("27:mutant", [(41, .4), (46, .9)], .24), ("28", [(52, .2), (59, .2), (64, .6)], .17),
                   ("29", GRIM, .20), ("30", GRIM, .20), ("32", sc(HERO[:4], .17, -12), .18), ("32:so", [(60, .2), (64, .2), (67, .7)], .20), ("33", sc(HERO, .17), .24), ("33", sc(HERO, .17, -12), .20), ("34", [(60, .2), (64, .2), (67, .3), (72, 1.0)], .22), ("34:and", sc(HERO[:3], .18), .16), ("38", sc(HERO, .17, -12), .15)):
    x = at(a0)
    for m, ln in seq: place(music, horn(m, ln + .25, g), x); place(music, horn(m - 12, ln + .25, g * .6), x); x += ln
for ns, a, b, g in (([52, 53, 59], "0", "1:and", .8), ([60, 64, 67, 72], "1:and", "2", .9), ([52, 53, 58], "5:threw", "5e+.2", .7), ([52, 58, 61], "7", "7:lab", 1.0), ([57, 60, 64], "8", "8:and", .6), ([60, 64, 67], "9", "9e+.2", .8), ([62, 66, 69], "13:we", "13e", .7), ([52, 53, 58], "19:took", "20", .9), ([52, 53, 59], "20", "20e", .6), ([60, 64, 67, 72], "21", "22", 1.2), ([60, 64, 67], "22", "22:and", .8), ([60, 64, 67, 72], "24", "25", 1.1), ([52, 53, 58], "27", "28", 1.1), ([52, 53, 58], "29", "30:and", .7), ([57, 60, 65], "30:and", "31e+.1", .6), ([60, 64, 67], "32:so", "33", .9), ([60, 64, 67, 72], "33", "34:and", 1.4), ([60, 65, 69], "34:and", "35-.1", .9), ([60, 64, 67], "37:its", "38", .5), ([60, 64, 67, 72], "38", "39", .8)):
    choir(ns, at(a), at(b) - at(a), g * .28)
RISE = [(at(k) - ln, at(k)) for k, ln in (("1:and", .25), ("7:lab", .6), ("9", .25), ("13:we", .25), ("19:took", .35), ("21", .3), ("22", .2), ("24", .3), ("27", .4), ("32:so", .25), ("33", .3), ("34:and", .3))]
for t0, t1 in RISE:
    n = int(max(.2, t1 - t0) * SR); tt = np.linspace(0, 1, n)
    place(music, (lp(rng.standard_normal(n), 3500) * tt ** 3 * .08 + np.sin(2 * np.pi * np.cumsum(180 + 620 * tt ** 2) / SR) * tt ** 2 * .04).astype(np.float32), t0)
_hole = [("7:lab+.02", "7:lab+.14", .0), ("7e+.1", "8-.25", .15), ("15:nothing", "16-.05", .25), ("20e+.05", "21-.1", .1), ("23:sneezed-.25", "23:sneezed+.1", .0), ("26e", "27-.12", .05), ("30:but-.05", "30:and", .6), ("35e", "36-.05", .2), ("37:oh-.1", "37:its-.03", .05)]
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
T = at
def sfxs(*a):
    for f, *r in a: f(*[at(x) if isinstance(x, str) else x for x in r])
# ambience: night street, valley, bunker hum, storm, morning
for a, b, g in (("0", "1:and", .05), ("2", "5e", .035), ("5:threw", "6:under", .05), ("19:took", "30:and", .06), ("32:so", "34:and", .07), ("34:and", "39", .025)): wind(T(a), T(b) - T(a), g)
for a, b in (("9", "19"), ("39", None)): place(sfx, (lp(rng.standard_normal(int((T(b) - T(a)) * SR)), 160) * .05).astype(np.float32), T(a))
birds(T("2"), 2.6, .02); birds(T("34:and") + .5, T("39") - T("34:and") - .6, .025)
# 1 the bomb over the town, the heroes
n = int((T("1:and")) * SR); place(sfx, sweep(1500, 700, n / SR, .09), 0); scream(.15, 1.3, .12); rumble(sfx, 0, 1.5, .2, 40)
fire(sfx, T("1:and"), 1.4, .4); roar(sfx, T("1:and") + .05, 1.1, .5, 150, 70); splash(sfx, T("1:and"), .25, 1.2); ting(sfx, T("1:superpowers"), .12); flap(T("1:and"), .9, 12, .06)
# 2 3 4 the long war
growl(T("2:the"), .4, .12, 110); whoosh(sfx, T("2:threw") + .1, .35); plop(T("2:rock") + .1, .9); clang(sfx, T("2:rock") + .1, .18); yelp(T("2:rock") + .3, .4, .07, 620)
mob(T("3"), .9, .16); whoosh(sfx, T("3:spear") + .05, .4); thump(T("3:spear") + .05, .2)
for k in range(16): whoosh(sfx, T("3:then") + .2 + k * .045, .13)
for k in range(8): place(sfx, noise_burst(.05, 900, 12, .2), T("3:arrows") + .1 + k * .05)
for k in range(3): bighit(T("3:then:1") + .16 + k * .1, .55)
rumble(sfx, T("3:then:2"), 1.3, .55, 42); clatter(sfx, T("3:then:2"), 26, .5, .12); creak(sfx, T("3:then:2") + .1, .1)
ding(T("4:why") + .05, .06); growl(T("4") + .1, .6, .08, 120)
for k in range(8): whoosh(sfx, T("4:somebody") + .12 + k * .17, .28); place(sfx, sweep(900 - 60 * k, 300, .5, .03), T("4:somebody") + k * .17)
bighit(T("4:bigger") + .1, .5); bighit(T("4:back"), .4)
# 5 6 7
munch(T("5") + .05, 3, .22); clink(T("5:grim"), .2, 900); thump(T("5:grim") + .03, .6)
for k in range(3): place(sfx, sweep(620, 620, .16, .05), T("5:grim") + .15 + k * .22)
whoosh(sfx, T("5:threw") + .1, .5); rumble(sfx, T("5:threw"), 1.3, .5, 40); place(sfx, sweep(1700, 900, 1.3, .06), T("5:threw") + .2)
scream(T("6") - .2, 1.5, .16); steps(sfx, T("6") - .2, T("7") - .2, .085, .28); stone(T("6:under"), .5, .18); mob(T("6:under"), 1.6, .12)
creak(sfx, T("6:held") - .05, .25); creak(sfx, T("6:held") + .55, .2); heart(T("6:for") if any(w[0] == "for" for w in json_words[6]) else T("6:held") + .6, .3)
place(sfx, sweep(1900, 420, T("7:lab") + .12 - T("7"), .14), T("7")); HB = T("7:lab") + .12
bighit(HB, 2.2); thunder(HB + .05, 1.5); stone(HB + .1, 1.0, .7); shatter(sfx, HB + .15, .6)
# 8 9
shatter(sfx, T("8") - .1, .7); shatter(sfx, T("8") + .2, .5); bubbles(sfx, T("8"), 2.4, 46, .09); swirl(sfx, T("8") - .1, 1.9, .4); magic(T("8:chemicals"), .08, 200, 900, .8)
bubbles(sfx, T("8:and"), 1.2, 30, .09); slither(T("8:and"), 1.2, .25); magic(T("9") - .05, .08, 200, 1400, 1.0); shimmer(T("9"), 1.4, .4, 40); gongs(T("9") + .5, .25)
for k in range(4): ting(sfx, T("9:whatever") + .1 + k * .27, .10)
# 10 - 14 the powers
for k, g in ((10, .10), (11, .12), (12, .14), (13, .17), (14, .20)): ting(sfx, T(str(k)), g); shimmer(T(str(k)), .5, g, 8 + 4 * (k - 10))
clink(T("10:toaster"), .2, 1700); pop(T("10:toaster") + .05, .15); breath(T("10:sneezes") - .45, .4, .25); SN = T("10:sneezes") + .06
def sneeze(t0, g=.6): place(sfx, noise_burst(.28, 900, 7, g), t0); yelp(t0 - .02, .22, .10, 420); thump(t0, g * .5)
sneeze(SN); clatter(sfx, SN + .25, 46, .30, .22); munch(SN + .8, 4, .16); cheer(sfx, SN + .3, .9, .14)
flap(T("11:umbrella") - .05, .22, 14, .25); whoosh(sfx, T("11:umbrella"), .2)
for k in range(13): boing(T("11:nobody") + .0 + k * .115, .11, 130 + 22 * (k % 5))
bubbles(sfx, T("12:hose"), .5, 8, .1); splash(sfx, T("12:now"), .45, 1.9); bigsplash(T("12:shower"), .5); cheer(sfx, T("12:now") + .3, 1.2, .16); swirl(sfx, T("12:now") - .1, 1.6, .3)
hiss(sfx, T("13:firework"), .7, .25)
for k in range(9): x = T("13:we") - .1 + k * .2; bighit(x, .30 + .1 * (k % 3 == 0)); cracks(sfx, x + .08, x + .45, 16, .35); tinkles(sfx, x + .1, 12, .2, .6)
cheer(sfx, T("13:we"), 1.8, .28); clink(T("14:bone"), .15, 700); roar(sfx, T("14:he") - .15, .7, .5, 170, 80)
for k in range(4): scribble(T("14:he") + .25 + k * .25, 1, .22)
# 15 - 18
creak(sfx, T("15:just"), .16); cheer(sfx, T("15"), .7, .10); crickets(T("15:nothing") + .05, 1); drip(T("15:nothing") + .2, .25)
creak(sfx, T("16:job") - .1, .28); creak(sfx, T("16:i:1") + .1, .2); steps(sfx, T("16:i:1"), T("16e"), .24, .28); stomp(T("16:doors"), .25)
mob(T("17"), 1.1, .12); clatter(sfx, T("17"), 8, .3, .08); scribble(T("17:my"), 5, .22); ding(T("17:square"), .10)
CR = T("18:fridge") - .1; lid(CR, .3); creak(sfx, CR, .15); magic(CR + .05, .05, 400, 1500, .5); steps(sfx, CR + .5, T("18:walked"), .22, .2); lid(T("18:walked"), .4); creak(sfx, T("18:walked"), .25); magic(T("18:walked"), .05, 500, 1600, .4); ding(T("18:school"), .10)
giggle(T("18:everybody") + .05, 1.5, 620, .05); giggle(T("18:everybody") + .2, 1.3, 480, .05)
# 19 - 24
stone(T("19") - .1, 1.0, .5); cracks(sfx, T("19"), T("19:took"), 40, .6); creak(sfx, T("19:somebody"), .4); stone(T("19:took"), 1.1, .8); thunder(T("19:roof"), .8); clang(sfx, T("19:took"), .3); scream(T("19:took"), 1.0, .14)
stomp(T("20") - .05, .9); thunder(T("20:grim"), .5); munch(T("20") + .45, 2, .12); stomp(T("20:see"), .6); scream(T("20:he"), .8, .08); heart(T("20:left"), .3)
gongs(T("21"), .5); roar(sfx, T("21"), .8, .8, 150, 60); fire(sfx, T("21"), .7, .5); splash(sfx, T("21"), .4, .8)
fireball(sfx, T("22") + .1, .9); fireball(sfx, T("22:fire") - .15, 1.1); fire(sfx, T("22"), 1.5, .8); bighit(T("22:sky"), .7); rumble(sfx, T("22"), 1.5, .5)
stomp(T("22:the:1"), .7); roar(sfx, T("22:professor") - .1, .6, .9, 160, 70); BT = T("22:bit") + .1; snap_(BT, .9); clang(sfx, BT, .45); creak(sfx, BT + .2, .5); stone(BT + .3, .8, .5)
munch(T("22:and") + .05, 2, .3); growl(T("22:excuse") + .05, .3, .1, 130)
breath(T("23") + .05, .6, .4); sneeze(T("23:sneezed") + .12, 1.1); clatter(sfx, T("23:sneezed") + .2, 60, .35, .25)
for k in range(12): place(sfx, noise_burst(.08, 400, 9, .35), T("23:thats") + k * .11); clang(sfx, T("23:thats") + .05 + k * .11, .12)
clatter(sfx, T("23:thats"), 90, .5, .22)
for k in range(8): x = T("24") + .35 + k * .17; clang(sfx, x, .35); stomp(x + .3, .45 + .05 * k)
cheer(sfx, T("24"), 2.5, .30)
# 25 - 28
steps(sfx, T("25") + .1, T("25:he") - .05, .3, .2); growl(T("25") + .2, .6, .14, 100); whoosh(sfx, T("25:jumped") + .05, .35); bigsplash(T("25:green") + .16, .9); bubbles(sfx, T("25:green") + .3, 1.6, 40, .10); hiss(sfx, T("25:green") + .3, 1.0, .12)
plop(T("26") + .05, .5); bubbles(sfx, T("26"), 2.3, 46, .10); splat(T("26:sandwich"), .35); splat(T("26:last"), .4); slither(T("26:it"), .9, .18)
stone(T("27") - .1, 1.3, .9); monster(T("27") + .05, 1.5, 1.0); thunder(T("27:giant") - .1, 1.1); monster(T("27:mutant"), 1.0, .9); heart(T("27:moldy"), .4)
fireball(sfx, T("28:fire") - .1, .8); fire(sfx, T("28") - .2, 1.2, .6); thump(T("28:didnt") if any(w[0] == "didnt" for w in json_words[28]) else T("28") + .4, .5); splash(sfx, T("28:one"), .6, 1.0); bigsplash(T("28:river") + .1, .7); munch(T("28:and"), 6, .45); growl(T("28:liked"), .6, .35, 55)
# 29 - 34
steps(sfx, T("29") - .05, T("30"), .075, .3); scream(T("29"), 1.6, .16); stomp(T("29") + .1, 1.0); stomp(T("29") + .8, 1.0); stomp(T("29:i") if any(w[0] == "i" for w in json_words[29]) else T("29e") - .8, .9); growl(T("29:again") - .1, .5, .3, 50)
steps(sfx, T("30"), T("30:but") - .05, .17, .35); stomp(T("30") + .3, 1.0); whoosh(sfx, T("30:but") + .5, .45); monster(T("30:but"), 1.0, .45); heart(T("30:reached"), .5); heart(T("30:for") + .2, .5)
magic(T("30:and"), .07, 300, 1900, .7); ting(sfx, T("30:handle"), .22); shimmer(T("30:and"), 1.3, .4, 30); magic(T("31") - .1, .04, 600, 1400, .5); lid(T("31") - .1, .2)
bell(sfx, T("32"), .16); ting(sfx, T("32") + .05, .25); shimmer(T("32"), 1.0, .5, 36); creak(sfx, T("32:holding"), .15); magic(T("32:so"), .09, 150, 1800, 1.0); rumble(sfx, T("32:so"), 1.1, .5, 38)
OP = T("33") + .12; gongs(OP, .6); creak(sfx, OP, .7); creak(sfx, OP + .45, .6); stone(OP, 1.2, .7); shh(OP + .1, 2.2, .35, 200, 3500); whale(T("33:sea") + .1, 1.7, .4); swirl(sfx, OP + .5, 2.0, .6)
falls(T("34") - .5, 12, 1.0, .5); bigsplash(T("34") - .35, 1.2); bigsplash(T("34:washed"), 1.3); bigsplash(T("34:green") - .1, .8); monster(T("34") - .1, .9, .5); rumble(sfx, T("34") - .5, 2.2, .7, 40); shh(T("34:the:1"), 1.9, .25, 300, 3500); shimmer(T("34:and"), 1.0, .3, 24)
# 35 - 39
for k in range(7): drip(T("35") + .05 + k * .33, .2)
ding(T("35:small"), .07); splat(T("35:wet"), .18); yelp(T("35e") - .3, .25, .05, 700)
ting(sfx, T("36"), .14); clink(T("36:more"), .2, 1250); thump(T("36:right") + .05, .6); creak(sfx, T("36:right"), .3); x = T("36:right") + .48; place(sfx, sweep(900, 220, .75, .12), x); yelp(x, .7, .12, 720); thump(x + .75, .3)
mob(T("37"), 1.0, .07); ding(T("37:round"), .12); shimmer(T("37:round"), .8, .3, 18)
thump(T("38:years"), .35); creak(sfx, T("38:the"), .25); cheer(sfx, T("38:the"), 1.4, .20); bell(sfx, T("38:over"), .14)
drip(T("39") + .3, .2); munch(T("39:hes") + .35, 2, .14); munch(T("39:hes") + 1.5, 2, .14); ding(T("39:anything") + .25, .08)


voice = np.zeros(N, np.float32)
takes = {i: load(f"{FD}/voice/l{i}.wav")[int(CUT.get(i, 0) * SR):] for i in lines}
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

