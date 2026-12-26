"""Timeline + soundtrack for "In This Town, the Maze MOVES at Night".

Places the narration lines with pauses, writes timeline.js (line times, the start of every word, captions) and
renders the score + sound effects + voice mix to audio.wav.
Run: python3 films/maze/sound.py [master_gain_dB] [--timeline]   (aim for about -14.5 LUFS; it prints the loudness)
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

# pause after each line (seconds): the long ones are shots without words (the chase, the hits, the light)
_PAUSE = {1: .15, 2: .15, 3: .25, 4: .30, 5: .15, 6: .20, 7: .20, 8: .20, 9: .80, 10: .35, 11: .20, 12: .25, 13: .15, 14: .35, 15: 1.0, 16: .60, 17: .15, 18: 1.2, 19: .35, 20: .15, 21: .15, 22: .35, 23: 2.6, 24: .20, 25: .50, 26: 1.4, 27: .50, 28: .20, 29: .20, 30: .25, 31: 1.6, 32: .40, 33: .10, 34: 1.4, 35: .10, 36: 1.0, 37: .15, 38: .15, 39: 1.6, 40: 1.0, 41: .60, 42: 2.0, 43: .60, 44: 1.6, 45: .15, 46: .80, 47: .30, 48: .25, 49: .20, 50: .35, 51: 1.2}
SEQ = [("P", 0.05, 0)] + [("L", i, _PAUSE.get(i, 0.2)) for i in range(1, len(TXT) + 1)]

YE, RE, OR, BL, PU, GR = "#ffd84a", "#ff5a50", "#ffa040", "#7ac8ff", "#c79bff", "#c8f06a"
CM, RA, EP, LG, MY, SC = "#d8dce4", "#58b8ff", "#c070ff", "#ffc83a", "#ff3a30", "#fff2c0"        # the ranks
COLORS = {1: {"maze": OR, "move": OR}, 2: {"gates": RE, "close": RE}, 3: {"wrong": RE, "napkins": YE}, 4: {"magic": YE, "sun": OR, "faster": RE}, 5: {"common": CM, "minute": YE}, 6: {"rare": RA, "hour": YE, "over": YE}, 7: {"epic": EP, "ten": YE, "afternoon": YE}, 8: {"legendary": LG, "sun": OR, "nova": LG}, 9: {"mythic": MY, "bull": MY}, 10: {"question": YE, "squeak": YE}, 11: {"goat": YE}, 12: {"quiet": BL, "scared": BL},
          13: {"noon": RE}, 14: {"nova": LG}, 15: {"four": YE}, 16: {"wasnt": RE}, 17: {"last": YE, "fell": RE}, 18: {"back": OR}, 19: {"crazy": RE, "dinner": YE}, 20: {"bull": MY, "through": RE}, 21: {"shoes": YE}, 22: {"nothing": BL, "squeak": YE}, 23: {"way": YE}, 24: {"squeak": YE, "closed": RE}, 25: {"head": MY}, 26: {"ducked": YE}, 27: {"open": YE}, 28: {"tomorrow": RE}, 29: {"rare": RA, "monday": YE}, 30: {"epic": EP, "week": YE},
          31: {"legendary": LG, "summer": YE}, 32: {"up": RE}, 33: {"louder": YE}, 34: {"screamed": RE}, 35: {"hundred": YE}, 36: {"dinner": YE}, 37: {"never": MY}, 38: {"mountain": MY, "run": RE}, 39: {"didnt": YE}, 40: {"opened": YE}, 41: {"secret": SC}, 42: {"sunshine": YE}, 43: {"stone": CM}, 44: {"down": OR}, 46: {"sea": BL}, 47: {"weeks": YE, "goat": YE}, 48: {"socks": OR}, 49: {"nova": LG, "plenty": YE}, 50: {"table": YE}, 51: {"squeak": YE}}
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
            c = {"from": round(tt, 3), "to": round(tt + d + (0.3 if k == len(words) - 1 else 0), 3), "text": word.replace("'", "\u2019").rstrip(".\u2026")}        # no full stops on screen (the user's wish)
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

# ---------------- score: sneaky plucks, wooden clops and a singing saw for the hunt; low choir and horns for the Collector; big drums, a driving low string and the hero's tune for the fight ----------------
HF, HL, LH = L1(32) + 1.05, W(28, "photo") + .05, W(29, "hit") + .05                      # the last hit, the landing in the crater, the first lemon
T_ = {"hook": 0.0, "wake": W(1, "one"), "coll": L0(2), "jar": W(2, "he"), "fri0": L0(3), "or": W(3, "or"), "need": L0(4), "vol": W(4, "i"), "quiet": W(4, "everybody"), "norm": L0(5), "float": L0(6), "doc": W(6, "the"), "lem": L0(7), "glow": W(7, "after"), "vit": W(7, "thats"),
      "photo": L0(8), "hole": W(8, "theres"), "mom8": W(8, "mom"), "built": L0(9), "never": W(9, "it"), "four": W(9, "so"), "baker": L0(10), "gets": W(10, "he"), "nob": W(10, "nobody"), "teach": L0(11), "see": W(11, "she"), "cow": L0(12), "ask": W(12, "i", 1), "noth": W(12, "she"), "very": W(12, "very"),
      "night": L0(13), "street": W(13, "and"), "sky": W(13, "loved"), "friday": L0(14), "yell": W(14, "i"), "noal": W(14, "there"), "bent": L0(15), "your": W(15, "he"), "laugh": L0(16), "gave": W(16, "i", 1), "walk": W(16, "and"), "still": L0(17) - 1.35, "oh": L0(17), "cake": L0(18), "were": W(18, "he"), "three": W(18, "three"),
      "hand": L0(19), "itsme": W(19, "its"), "mom": L0(20), "imthe": W(20, "she"), "bk": L0(21), "te": W(21, "my"), "whole": W(21, "then"), "cow2": L0(22), "gold": L0(23), "since": W(23, "since"), "prom": W(23, "they", 1), "forgot": L0(24), "fine": L0(25), "drop": W(25, "dropped"), "shut": L1(25) + .1, "catch": L0(26) - .55, "awake": W(26, "i"),
      "fists": L0(27), "zig": L0(27) + .85, "hit": L0(28) + .30, "fall": L0(28) + .72, "land": HL, "dark": L0(29), "lemon": LH, "itwas": W(29, "it"), "rain": L0(30), "gramp": W(30, "grandpa"), "slice": W(30, "the", 1), "power": L1(30) - .05, "what": L0(31), "here": L0(32), "go": L1(32) - .1, "freeze": HF, "ring": HF + .42, "lid": L0(33) - .67,
      "shelf": L0(33), "next": W(33, "next"), "why": L0(34), "tried": W(34, "she"), "arr": W(34, "you", 1), "yes": L0(35), "but": W(35, "but"), "last": L0(36), "flew": W(36, "and"), "moon": W(36, "moon") - .1, "called": L0(37), "its": W(37, "its"), "end": L1(37) + .1}
music = np.zeros(N, np.float32)
DM, BB, CC, GM, AA, FF, DD, GG = [38, 50, 57, 62, 65], [46, 53, 58, 62, 65], [48, 55, 60, 64, 67], [43, 55, 58, 62, 67], [45, 52, 57, 61, 64], [41, 53, 57, 60, 65], [50, 57, 62, 66, 69], [43, 50, 55, 59, 62]
FEAR, FEAR2 = [38, 44, 50, 53, 56], [39, 45, 51, 54, 57]
BIG, BIGB, BIGC = [38, 50, 57, 62, 65, 69, 74], [34, 46, 53, 58, 65, 70, 74], [36, 48, 55, 60, 67, 72, 76]
SEC = [("hook", BIG, .17, 2300), ("wake", GM, .08, 1500), ("coll", DM, .15, 1900), ("jar", FEAR, .12, 1500), ("fri0", FEAR2, .14, 1800), ("or", BIGB, .16, 2300), ("need", GG, .08, 1900), ("vol", CC, .10, 2300), ("quiet", GM, .05, 900), ("norm", GG, .08, 2000), ("float", DD, .08, 2200), ("doc", CC, .07, 1700), ("lem", CC, .08, 2000), ("glow", DD, .11, 2800), ("vit", GG, .07, 1700),
       ("photo", FF, .08, 1800), ("hole", GM, .08, 1200), ("mom8", CC, .07, 1700), ("built", GG, .08, 2000), ("never", GM, .08, 1500), ("four", CC, .08, 1900), ("baker", DM, .09, 1700), ("gets", GM, .08, 1500), ("nob", AA, .08, 1700), ("teach", GM, .08, 1500), ("see", FEAR, .08, 1500), ("cow", DM, .07, 900), ("ask", FEAR, .08, 1200), ("noth", DM, .03, 500), ("very", FEAR, .07, 1000),
       ("night", GM, .08, 1500), ("street", CC, .08, 1800), ("sky", DD, .10, 2400), ("friday", FEAR, .17, 2000), ("yell", DM, .15, 1900), ("noal", BB, .12, 1800), ("bent", FEAR2, .16, 1900), ("your", FEAR, .12, 1200), ("laugh", GG, .07, 1700), ("gave", GM, .07, 1300), ("walk", DM, .06, 1000), ("oh", FEAR2, .09, 1200), ("cake", CC, .08, 1700), ("three", GG, .06, 1500),
       ("hand", GM, .10, 1200), ("itsme", BB, .10, 1400), ("mom", FF, .11, 1800), ("imthe", CC, .13, 2300), ("bk", FF, .13, 2300), ("te", GG, .13, 2500), ("whole", DD, .15, 3000), ("cow2", GG, .10, 2200), ("gold", DD, .11, 2600), ("since", GG, .10, 2400), ("prom", BB, .10, 2000), ("forgot", GG, .05, 1300), ("fine", FEAR, .15, 1600), ("drop", FEAR2, .17, 2000), ("shut", DM, .10, 900), ("catch", DD, .15, 3000), ("awake", GG, .13, 2700),
       ("fists", BIG, .18, 3000), ("zig", BIGB, .18, 3200), ("hit", DM, .15, 2000), ("land", GM, .08, 1000), ("dark", GM, .07, 800), ("lemon", DM, .04, 700), ("itwas", BB, .08, 1500), ("rain", BIGC, .15, 2900), ("gramp", FF, .10, 2000), ("slice", BB, .13, 2300), ("power", BIG, .18, 3400), ("what", FEAR, .13, 1700), ("here", BB, .10, 1600), ("go", BIGC, .19, 3400), ("freeze", DM, .03, 500), ("ring", BIG, .20, 3800), ("lid", DD, .16, 3200),
       ("shelf", GG, .08, 2000), ("next", CC, .08, 2000), ("why", FF, .08, 1500), ("tried", CC, .07, 1600), ("arr", GG, .05, 1400), ("yes", DD, .12, 2800), ("but", GG, .11, 2400), ("last", BB, .09, 1800), ("flew", DD, .13, 3000), ("moon", BIGC, .11, 2200), ("called", GG, .07, 1500), ("its", GM, .07, 1100), ("end", FEAR, .09, 1000)]
cues = [(k, SEC[i + 1][0] if i + 1 < len(SEC) else None, ch, a, c) for i, (k, ch, a, c) in enumerate(SEC)]
at = lambda k: DUR if k is None else T_[k] if isinstance(k, str) else k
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
def koto(m, g, ln=1.4):
    """a silk string: bright pluck that bends down into the note and rings"""
    n = int(ln * SR); tt = np.arange(n) / SR; ph = 2 * np.pi * np.cumsum(note(m) * (1 + .018 * np.exp(-tt * 30))) / SR
    return ((sum(np.sin(k * ph + k) / k ** 1.25 * np.exp(-tt * (2.4 + 1.5 * k)) for k in range(1, 9)) + bp(rng.standard_normal(n), 900, 3800) * np.exp(-tt * 160) * .5) * np.minimum(1, tt / .002) * g * .8).astype(np.float32)
def low(m, g, ln=.2):
    """the low driving string of the fight: a dark, slightly broken saw, short"""
    n = int((ln + .05) * SR); tt = np.arange(n) / SR; x = sum(2 * ((tt * note(m + d)) % 1) - 1 for d in (-.08, .08, -11.95))
    return (lp(np.tanh(x * 1.6), 1500) * np.minimum(1, tt / .004) * np.exp(-tt * 6) * np.clip((ln + .05 - tt) / .04, 0, 1) * g).astype(np.float32)
# arpeggios: koto (k), harp (h), music box (g), nylon string (u)
PD_, PG, PC, PF, PB, PM = [62, 69, 74, 78, 74, 69], [55, 62, 67, 71, 67, 62], [60, 64, 67, 72, 67, 64], [57, 60, 65, 69, 65, 60], [58, 62, 65, 70, 65, 62], [57, 62, 65, 69, 65, 62]
IN = [62, 63, 67, 69, 74, 69, 67, 63]                                                  # the old Japanese scale, for everything that is not quite right
hi = lambda p: [m + 12 for m in p]
for a0, a1, arp, step, g, v in (("wake", "coll", hi(IN), .13, .08, "k"), ("jar", "fri0", hi(IN), .16, .06, "g"), ("need", "vol", PG, .16, .09, "u"), ("vol", "quiet", hi(PC), .11, .09, "u"), ("norm", "float", PG, .16, .10, "u"), ("float", "doc", hi(PD_), .22, .06, "g"), ("doc", "lem", PC, .18, .09, "u"), ("lem", "glow", PC, .16, .10, "u"), ("glow", "vit", hi(PD_), .08, .09, "h"), ("vit", "photo", PG, .16, .09, "u"),
                                ("photo", "hole", PF, .18, .08, "u"), ("hole", "mom8", hi(IN), .18, .05, "g"), ("mom8", "built", PC, .16, .09, "u"), ("built", "never", PG, .13, .09, "k"), ("never", "four", IN, .11, .09, "k"), ("four", "baker", PC, .13, .09, "u"), ("baker", "gets", IN, .12, .10, "k"), ("gets", "nob", PM, .16, .09, "k"), ("nob", "teach", PG, .16, .09, "u"), ("teach", "see", IN, .24, .09, "k"), ("see", "cow", PM, .14, .09, "k"), ("ask", "noth", IN, .10, .09, "k"), ("very", "night", IN, .24, .08, "k"),
                                ("night", "street", PM, .16, .09, "k"), ("street", "sky", PC, .16, .09, "u"), ("sky", "friday", hi(PD_), .13, .08, "h"), ("laugh", "gave", PG, .13, .10, "u"), ("gave", "walk", PM, .16, .09, "u"), ("walk", "still", IN, .24, .08, "u"), ("cake", "were", PC, .2, .09, "u"), ("were", "three", PF, .2, .08, "u"),
                                ("itsme", "mom", PB, .26, .07, "h"), ("mom", "imthe", PF, .17, .08, "h"), ("imthe", "bk", hi(PC), .15, .08, "h"), ("bk", "te", hi(PF), .13, .08, "h"), ("te", "whole", hi(PG), .12, .08, "h"), ("whole", "cow2", hi(PD_), .09, .09, "h"), ("cow2", "gold", PG, .17, .10, "u"), ("gold", "since", hi(PD_), .16, .08, "g"), ("since", "prom", hi(PG), .16, .08, "g"), ("prom", "forgot", hi(PB), .16, .08, "g"), ("awake", "fists", hi(PG), .10, .09, "h"),
                                ("fists", "hit", PM, .0872, .11, "k"), ("itwas", "rain", PB, .22, .07, "h"), ("rain", "gramp", hi(PC), .0872, .10, "k"), ("gramp", "slice", PF, .16, .10, "u"), ("slice", "power", hi(PB), .12, .09, "h"), ("go", "freeze", hi(PM), .0872, .12, "k"), ("ring", "shelf", hi(PD_), .08, .10, "h"),
                                ("shelf", "next", PG, .16, .10, "u"), ("next", "why", PC, .16, .10, "u"), ("why", "tried", PF, .2, .08, "u"), ("tried", "arr", PC, .2, .08, "u"), ("yes", "but", hi(PD_), .11, .09, "h"), ("but", "last", hi(PG), .16, .09, "h"), ("last", "flew", PB, .17, .09, "u"), ("flew", "moon", hi(PD_), .08, .10, "h"), ("moon", "called", hi(PC), .15, .07, "g"), ("called", "its", PG, .17, .09, "u"), ("its", "end", hi(IN), .22, .06, "g")):
    tt0, k = at(a0), 0
    while tt0 < at(a1) - .05:
        m = arp[k % len(arp)]; gg = g * (1 if k % 3 == 0 else .72); place(music, uke(m, gg) if v == "u" else harp(note(m), gg) if v == "h" else koto(m, gg) if v == "k" else glock(m, gg), tt0); k += 1; tt0 += step
# the hero's tune: shy on the flute, wide on the brass when he runs, slow and warm in the hug
HT = [(62, .35), (65, .17), (67, .17), (69, .70), (72, .35), (69, .17), (67, .17), (65, .70)]
HT2 = [(67, .35), (69, .17), (72, .17), (74, .70), (77, .35), (76, .17), (72, .17), (74, .87)]
up = lambda s, k=12: [(m + k, l) for m, l in s]
slow = lambda s, k: [(m, l * k) for m, l in s]
def saw(m, ln, g, m0=None):
    """a singing saw / flying saucer: a pure tone that glides into the note and wobbles; the alien's own instrument"""
    n = int(ln * SR); tt = np.arange(n) / SR; u = np.linspace(0, 1, n); a = m if m0 is None else m0; mm = m + (a - m) * np.exp(-tt * 9); ph = 2 * np.pi * np.cumsum(note(mm) * (1 + .017 * np.sin(2 * np.pi * 6.1 * tt) * np.clip(tt * 5, 0, 1))) / SR
    return ((np.sin(ph) + .16 * np.sin(2 * ph)) * np.clip(tt / .05, 0, 1) * np.clip((1 - u) * 4, 0, 1) * g).astype(np.float32)
AL = [(69, .30), (74, .30), (73, .30), (69, .80)]                                          # the alien's little tune
for a0, seq, g in (("wake", AL, .07), ("quiet", [(74, .25), (73, .7)], .06), ("norm", AL, .06), ("float", [(74, .5), (81, .9)], .05), ("glow", [(69, .3), (81, .7)], .06), ("never", [(74, .22), (73, .22), (74, .22), (68, .5)], .05), ("see", [(80, .2), (74, .6)], .05), ("very", [(68, .4), (62, .7)], .06), ("oh", [(74, .4), (68, .9)], .08), ("imthe", up(AL), .05),
                   ("whole", up(AL) + [(86, .8)], .06), ("cow2", [(69, .3), (62, .6)], .07), ("since", slow(AL, 1.1), .05), ("awake", up(AL), .07), ("here", slow(AL, 1.0), .06), ("moon", up(AL), .06), ("end", [(69, .30), (74, .30), (73, .30), (68, .9)], .08)):
    x = at(a0); p = None
    for m, ln in seq: place(music, saw(m, ln + .08, g, p), x); x += ln; p = m
for a0, seq, g, v in (("need", [(67, .16), (71, .16), (74, .4)], .05, "f"), ("vol", [(72, .15), (76, .15), (79, .4)], .06, "f"), ("lem", [(76, .16), (79, .16), (76, .4)], .05, "f"), ("mom8", [(79, .2), (76, .2), (72, .5)], .05, "f"), ("built", [(67, .13), (71, .13), (74, .13), (79, .4)], .05, "f"), ("street", [(79, .16), (76, .16), (79, .16), (84, .4)], .05, "f"), ("cake", [(72, .3), (69, .3), (67, .6)], .05, "f"),
                      ("mom", up(HT[:4]), .06, "f"), ("bk", [(77, .2), (81, .5)], .05, "f"), ("gold", [(81, .3), (78, .3), (74, .8)], .05, "b"), ("itwas", slow(up(HT[:4]), .8), .055, "f"), ("gramp", [(77, .16), (81, .16), (84, .4)], .05, "f"), ("shelf", [(74, .16), (79, .16), (83, .4)], .05, "f"), ("yes", up(HT2[:5]), .07, "f"), ("but", slow(up(HT[4:]), .9), .055, "f"), ("flew", up(HT[:4]), .07, "f")):
    x = at(a0)
    for m, ln in seq: place(music, flute(m, ln + .12, g) if v == "f" else glock(m, g), x); x += ln
for a0, seq, g in (("hook", [(38, .45), (45, .45)], .15), ("coll", [(38, .4), (44, .7)], .11), ("or", [(46, .3), (53, .3), (58, .6)], .12), ("friday", [(38, .5), (44, .6)], .15), ("bent", [(39, .4), (45, .6)], .13), ("fine", [(38, .4), (44, .8)], .13), ("drop", [(39, .4), (45, .4), (51, .6)], .14), ("catch", [(62, .2), (69, .2), (74, .7)], .13), ("fists", [(50, .35), (62, .35)] + HT[:5], .15), ("rain", HT2[:5], .11),
                   ("power", [(62, .25), (69, .25), (74, .6)], .14), ("what", [(38, .4), (44, .8)], .12), ("go", HT[:4], .16), ("ring", [(62, .2), (69, .2), (74, .9), (77, .3)], .17)):
    x = at(a0)
    for m, ln in seq: place(music, horn(m, ln + .25, g), x); place(music, horn(m - 12, ln + .25, g * .6), x); x += ln
for ns, a, b, g in (([38, 45, 50, 57], "hook", "wake", .8), ([38, 44, 50], "coll", "need", .5), ([38, 44, 50, 56], "friday", "laugh", .6), ([50, 57, 62], "mom", "gold", .45), ([50, 54, 57], "gold", "forgot", .45), ([39, 45, 51], "fine", "shut", .8), ([50, 57, 62, 66], "catch", "fists", .6), ([50, 57, 62], "fists", "hit", .7), ([48, 55, 60, 64], "rain", "power", .5), ([50, 57, 62, 69], "power", "what", .8), ([39, 45, 51], "what", "here", .6),
                    ([48, 55, 60, 67], "go", "freeze", .9), ([50, 57, 62, 69], "ring", "shelf", .9), ([50, 57, 62, 66], "yes", "last", .4), ([48, 55, 60], "moon", "called", .4)):
    choir(ns, at(a), at(b) - at(a), g * .28)
# the low string: eighth notes under the fight
for a0, a1, seq, step, g in (("yell", "bent", [38, 38, 44, 38], .22, .10), ("fists", "hit", [38, 38, 50, 38, 41, 38, 43, 45], .1744, .17), ("rain", "gramp", [36, 36, 48, 36], .1744, .12), ("slice", "power", [34, 34, 46, 34], .1744, .12), ("go", "freeze", [36, 36, 48, 36, 38, 38, 50, 38], .0872, .15)):
    tt0, k = at(a0) + 0, 0
    while tt0 < at(a1) - .05: place(music, low(seq[k % len(seq)], g, step * .9), tt0); k += 1; tt0 += step
# the beat: K = low drum, c = wooden clop, b = brush, T = big drum
for t0, t1, bpm, g, pat in (("hook", "wake", 112, .50, "T.TT"), ("wake", "coll", 124, .22, "K.c."), ("coll", "jar", 90, .36, "T..T"), ("or", "need", 112, .42, "T.TT"), ("need", "quiet", 124, .24, "K.cb"), ("norm", "float", 124, .24, "K.cb"), ("doc", "glow", 124, .22, "K.cb"), ("vit", "hole", 124, .22, "K.cb"), ("mom8", "never", 124, .22, "K.cb"), ("never", "four", 136, .22, "Kccc"), ("four", "baker", 124, .24, "K.cb"),
                            ("baker", "gets", 148, .26, "KcKc"), ("gets", "teach", 124, .24, "K.cb"), ("teach", "see", 90, .22, "K.c."), ("see", "cow", 124, .24, "K.cb"), ("cow", "ask", 80, .22, "K..c"), ("ask", "noth", 150, .22, "Kccc"), ("very", "night", 90, .22, "K.c."), ("night", "sky", 124, .24, "K.cb"), ("friday", "yell", 90, .5, "T..T"), ("yell", "bent", 136, .34, "TKcK"), ("bent", "your", 84, .5, "T..T"),
                            ("laugh", "walk", 124, .24, "K.cb"), ("walk", "still", 100, .18, "K.c."), ("cake", "three", 110, .2, "K..c"), ("mom", "imthe", 100, .26, "K.K."), ("imthe", "whole", 112, .32, "T.cb"), ("whole", "cow2", 112, .42, "TKcK"), ("cow2", "gold", 100, .22, "K.c."), ("fine", "drop", 96, .42, "T..T"), ("awake", "fists", 124, .26, "K.cb"), ("fists", "hit", 172, .50, "TbKcTKKc"),
                            ("rain", "gramp", 172, .36, "KbcbKbcb"), ("gramp", "slice", 124, .26, "K.cb"), ("slice", "power", 172, .34, "KKcK"), ("power", "what", 100, .5, "T..T"), ("what", "here", 90, .42, "T..T"), ("go", "freeze", 172, .52, "TKTKTKTT"), ("ring", "lid", 100, .5, "T..T"), ("shelf", "why", 124, .26, "K.cb"), ("why", "arr", 110, .2, "K..c"), ("yes", "but", 124, .30, "K.cb"), ("but", "last", 110, .22, "K.cb"),
                            ("last", "flew", 110, .2, "K..c"), ("flew", "moon", 172, .34, "KKcK"), ("called", "its", 124, .22, "K.cb"), ("end", None, 80, .24, "K..K")):
    tt0, k = at(t0) + 0, 0
    while tt0 < at(t1) - .08:
        c = pat[k % len(pat)]; h = rng.uniform(.85, 1.05)
        if c == "K": kick(tt0, g * h)
        elif c == "T": taiko(tt0, g * h)
        elif c == "c": clop(tt0, g * .6 * h)
        elif c == "b": brush(tt0, g * .4 * h)
        k += 1; tt0 += 30 / bpm
RISE = [(at(k) - ln, at(k)) for k, ln in (("coll", .4), ("or", .3), ("glow", .4), ("friday", .4), ("bent", .4), ("whole", .4), ("drop", .4), ("catch", .5), ("zig", .4), ("power", .5), ("go", .3), ("freeze", .7), ("flew", .4))]
for t0, t1 in RISE:
    n = int(max(.2, t1 - t0) * SR); tt = np.linspace(0, 1, n)
    place(music, (lp(rng.standard_normal(n), 3500) * tt ** 3 * .08 + np.sin(2 * np.pi * np.cumsum(180 + 620 * tt ** 2) / SR) * tt ** 2 * .04).astype(np.float32), t0)
_tt = np.arange(N) / SR
q = at
# (time, level): the holes for the jokes, the dark, the frozen hits and the quiet question
_q = [(0, 1), (q("quiet") + .5, 1), (q("quiet") + .7, .08), (q("norm") - .1, .1), (q("norm"), 1), (q("hole"), .8), (q("four"), 1), (q("cow"), .8), (q("noth") - .05, .8), (q("noth") + .05, .05), (q("very") - .1, .05), (q("very"), .8), (q("night") - .25, .3), (q("night"), 1), (q("friday") - .1, .2), (q("friday"), 1), (q("your"), .8), (q("laugh"), .9),
      (q("walk") + .6, .7), (q("still"), .02), (q("oh") - .1, 0), (q("oh"), 1), (q("oh") + .8, .8), (q("cake"), 1), (q("three") + .45, 1), (q("three") + .6, .05), (q("hand") - .1, .1), (q("hand"), .8), (q("mom"), 1), (q("cow2") + .85, 1), (q("cow2") + 1.0, .1), (q("gold") - .1, .2), (q("gold"), 1), (q("forgot") + .2, .8), (q("forgot") + .35, .05), (q("fine") - .1, .05), (q("fine"), 1),
      (q("shut"), .5), (q("catch") - .45, .3), (q("catch") - .35, 0), (q("catch") - .05, 0), (q("catch"), 1), (q("hit") - .03, 1), (q("hit") + .02, 0), (q("hit") + .14, 0), (q("hit") + .2, 1), (q("land") + .5, .8), (q("dark"), .5), (q("lemon") - .3, .4), (q("lemon") - .2, 0), (q("itwas"), .2), (q("rain") - .1, .9), (q("rain"), 1), (q("here") - .05, 1), (q("here"), .5), (q("go") - .1, .4), (q("go"), 1),
      (q("freeze") - .03, 1), (q("freeze") + .03, 0), (q("ring") - .03, 0), (q("ring"), 1), (q("next") + 1.0, 1), (q("why"), .8), (q("arr") + .3, .8), (q("arr") + .45, .06), (q("yes") - .1, .1), (q("yes"), 1), (q("last"), .8), (q("flew"), 1), (q("moon"), .9), (q("its") - .05, .7), (q("its"), .35), (q("end"), .8), (DUR, 1)]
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
def under(t0, ln, g=.12):
    """the deep: a low moving hum with bubbles"""
    n = int(ln * SR); u = np.linspace(0, 1, n); tt = np.arange(n) / SR
    x = lp(rng.standard_normal(n), 260) * (.7 + .3 * np.sin(2 * np.pi * .4 * tt)) * 2 + .25 * np.sin(2 * np.pi * 55 * tt + 2 * np.sin(2 * np.pi * .3 * tt))
    place(sfx, (x * np.clip(u * ln * 4, 0, 1) * np.clip((1 - u) * ln * 4, 0, 1) * g).astype(np.float32), t0); bubbles(sfx, t0, ln, int(ln * 6), .05)
def waves(t0, ln, g=.05):
    n = int(ln * SR); tt = np.arange(n) / SR; u = np.linspace(0, 1, n); place(sfx, (bp(rng.standard_normal(n), 250, 2200) * (.45 + .55 * np.sin(2 * np.pi * .45 * tt) ** 2) * np.clip(u * 12, 0, 1) * np.clip((1 - u) * 12, 0, 1) * g).astype(np.float32), t0)
def giggle(t0, ln, f=520, g=.08, rate=7.5):
    """a hearty laugh: short 'ha' puffs with a vowel, that fall and start again"""
    x, k = t0, 0
    while x < t0 + ln:
        n = int(.6 / rate * SR); u = np.linspace(0, 1, n); f0 = f * (1.12 - .05 * (k % 6)) * (1 - .10 * u); ph = np.cumsum(f0) / SR
        s = 2 * (ph % 1) - 1; s = bp(s, 600, 1300) + .6 * bp(s, 220, 640) + .15 * bp(rng.standard_normal(n), 900, 3000); place(sfx, (s * np.sin(np.pi * u) ** .7 * g).astype(np.float32), x); x += 1 / rate; k += 1
def wail(t0, ln, f=420, g=.05):
    n = int(ln * SR); u = np.linspace(0, 1, n); tt = np.arange(n) / SR; ph = np.cumsum(f * (1 + .12 * np.sin(np.pi * u) + .02 * np.sin(2 * np.pi * 6.5 * tt))) / SR; s = 2 * (ph % 1) - 1
    place(sfx, ((bp(s, 500, 1200) + .5 * bp(s, 220, 500)) * np.sin(np.pi * u) ** .6 * g).astype(np.float32), t0)
def clink(t0, g=.12, f=2100):
    n = int(.5 * SR); tt = np.arange(n) / SR; place(sfx, (sum(np.sin(2 * np.pi * f * r * tt) * np.exp(-tt * d) for r, d in ((1, 12), (1.51, 18), (2.32, 26))) * g).astype(np.float32), t0)
def boing(t0, g=.12, f=150):
    n = int(.34 * SR); u = np.linspace(0, 1, n); place(sfx, (np.sin(2 * np.pi * np.cumsum(f * (1 + .9 * np.sin(np.pi * u) + .05 * np.sin(60 * u))) / SR) * np.exp(-u * 3) * g).astype(np.float32), t0)
def big_splash(t0, g=.7): splash(sfx, t0, g, 2.0); place(sfx, boom(g, 70, 28, 1.6), t0); bubbles(sfx, t0 + .3, 1.2, 14, .05)
Wt = lambda i, w, n=0: W(i, w, n)

# Kevin's voice: a small reedy yelp
def yelp(t0, ln=.6, g=.10, f=760):
    n = int(ln * SR); u = np.linspace(0, 1, n); tt = np.arange(n) / SR; ph = np.cumsum(f * (1 + .35 * np.sin(np.pi * np.clip(u * 1.5, 0, 1)) - .15 * u + .05 * np.sin(2 * np.pi * 14 * tt))) / SR; x = 2 * (ph % 1) - 1
    place(sfx, ((bp(x, 900, 2400) + .4 * bp(x, 400, 900)) * np.minimum(1, tt / .02) * np.clip((1 - u) * 5, 0, 1) * g).astype(np.float32), t0)
def mumble(t0, ln, g=.05, f=520):
    x, k = t0, 0
    while x < t0 + ln: yelp(x, .10, g, f * (1 + .12 * ((k * 3) % 4 - 1.5))); x += .15; k += 1
def pulled(t0, g=.2): blade(t0, g, 1.0); ting(sfx, t0 + .1, g * .6); shimmer(t0 + .1, 1.0, g * 1.5, 24)
def dashes(t0, t1, g=.45): snowstep(t0, t1, .10, g)
def tonk(t0, g=.5): tok(t0, g, 780); tok(t0 + .13, g * .5, 860); tok(t0 + .22, g * .3, 900)
def ding(t0, g=.1): clink(t0, g, 1250); clink(t0 + .19, g * .5, 1250)
e = at
def eyesnap(t0, g=.5, f=900):
    """an eyelid snaps open: a dry click, a quick turn of the pattern, a glassy ring"""
    place(sfx, noise_burst(.05, 1800, 14, g), t0 + .10); place(sfx, sweep(f * .5, f * 1.6, .32, g * .16), t0 + .12); whoosh(sfx, t0 + .30, g * .45); ting(sfx, t0 + .14, g * .22)
def lie(t0, ln=1.0, g=.4):
    """a lie: a warm golden bell chord that pours out"""
    for f, a in ((587, 1), (740, .8), (880, .7), (1175, .5)):
        n = int(1.6 * SR); tt = np.arange(n) / SR; place(sfx, (np.sin(2 * np.pi * f * tt) + .3 * np.sin(2 * np.pi * f * 2.01 * tt)) * np.exp(-tt * 2.6) * np.minimum(1, tt / .008) * g * .16 * a, t0 + f / 60000)
    shimmer(t0, ln, g * 1.2, 36)
def copysnd(t0, g=.4): suckin(t0 + .05, .42, g * .7); magic(t0 + .1, g * .14, 500, 1500, .4); ting(sfx, t0 + .5, g * .28)
def breath(t0, ln=.9, g=.12): shh(t0, ln, g, 500, 2600)
def bighit(t0, g=1.4): place(sfx, boom(g, 100, 25, 2.6), t0); place(sfx, noise_burst(.45, 300, 8, g * .5), t0); clang(sfx, t0, g * .10)
def bp_(t0, g=.13, f=1480):
    """the detector: a small round electronic beep in a brass box"""
    n = int(.15 * SR); tt = np.arange(n) / SR; place(sfx, ((np.sin(2 * np.pi * f * tt) + .35 * np.sin(2 * np.pi * f * 3 * tt) * np.exp(-tt * 30) + .2 * np.sin(2 * np.pi * f / 2 * tt)) * np.minimum(1, tt / .004) * np.clip((.15 - tt) / .03, 0, 1) * g).astype(np.float32), t0)
BT = .44                                                                                   # the same clock as in story.js
def beeps(t0, t1, g=.13, g1=None, n=1):
    k = int(np.ceil(t0 / BT - 1e-6))
    while k * BT < t1 - .05:
        x = k * BT; k += 1; u = (x - t0) / max(.01, t1 - t0); a = g if g1 is None else g + (g1 - g) * u
        for j in range(n): bp_(x + j * .012, a / n ** .6, 1480 * (1, 1.12, .89, 1.26, .8)[j % 5])
def moo(t0, ln=1.0, g=.10, f=118):
    n = int(ln * SR); u = np.linspace(0, 1, n); tt = np.arange(n) / SR; ph = np.cumsum(f * (1 + .22 * np.sin(np.pi * np.clip(u * 1.2, 0, 1)) - .10 * u + .01 * np.sin(2 * np.pi * 5 * tt))) / SR; x = 2 * (ph % 1) - 1; w = np.clip(u * 3, 0, 1)
    place(sfx, ((bp(x, 180, 420) * (1 - .3 * w) + bp(x, 500, 950) * w) * np.clip(tt / .08, 0, 1) * np.clip((1 - u) * 4, 0, 1) * g * 2).astype(np.float32), t0)
def cowbell(t0, g=.10): clink(t0, g, 640); clink(t0 + .03, g * .6, 910)
def glass(t0, g=.2, f=420, ln=3.0):
    """a jar as big as a mountain: a deep glass ring"""
    n = int(ln * SR); tt = np.arange(n) / SR; place(sfx, (sum(a * np.sin(2 * np.pi * f * r * tt + b) * np.exp(-tt * d) for r, a, d, b in ((1, 1, 1.2, 0), (1.004, .8, 1.3, 1), (2.32, .5, 2.0, 2), (4.25, .25, 3.2, 0), (6.63, .12, 5, 1))) * np.minimum(1, tt / .006) * g * .5).astype(np.float32), t0)
def whistle(t0, g=.05):
    x = t0
    for m, ln in ((84, .18), (86, .18), (88, .30), (86, .18), (84, .34)):
        n = int(ln * SR); u = np.linspace(0, 1, n); tt = np.arange(n) / SR; place(sfx, (np.sin(2 * np.pi * np.cumsum(note(m) * (1 + .01 * np.sin(2 * np.pi * 6 * tt))) / SR) * np.sin(np.pi * u) ** .5 * g).astype(np.float32), x); x += ln
def pat(t0, t1, rate=16, g=.18):
    x = t0
    while x < t1: thump(x, g * rng.uniform(.4, 1)); x += rng.exponential(1 / rate)
# 1. the hook
place(sfx, boom(1.2, 70, 24, 2.4), .02); glass(.02, .5, 210, 2.6); rumble(sfx, 0, 1.3, .5, 36); wind(0, 1.4, .16); beeps(0, e("coll"), .15); whoosh(sfx, e("wake") + .05, .3)
rumble(sfx, e("coll"), 1.4, .5, 34); growl(e("coll") + .1, 1.2, .16, 46); creak(sfx, e("coll") + .4, .14); giggle(e("jar") + .1, .9, 120, .08, 5)
for k in range(5): clink(W(2, "jar") - .28 + k * .15, .16, 1300 + 210 * ((k * 2) % 5))
shimmer(W(2, "jar") - .2, 1.0, .35, 26); growl(e("fri0"), 1.3, .14, 52); glass(e("or") + .1, .5, 180); suckin(e("or"), 1.1, .3); stomp(e("or") + 1.15, .7); clatter(sfx, e("or") + 1.2, 10, .15, .15)
crowd(sfx, e("need"), 1.2, .12); magic(e("vol") + .15, .06, 400, 1200, .3); boing(e("vol") + .22, .10, 260); crickets(e("quiet") + .55, 3); zap(sfx, e("quiet") + .45, .05); zap(sfx, e("quiet") + .85, .05); zap(sfx, e("quiet") + 1.23, .05)
# 2. the most normal kid
beeps(e("norm"), e("float"), .13); snore(e("float") + .05, .30); place(sfx, sweep(220, 520, 1.0, .05), e("float") + .1); creak(sfx, e("doc") + .1, .14); snore(e("doc") + .15, .16); tok(e("doc") + .7, .3, 900)
for x in (.30, .62, .94): munch(e("lem") + x, 1, .35)
munch(e("glow") + .05, 2, .3); magic(e("glow") + .35, .09, 350, 2100, .6); shimmer(e("glow") + .5, 1.6, .5, 40); beamsnd(e("glow") + .6, 1.6, .05); boing(e("vit") + .45, .09, 200); steps(sfx, e("photo"), e("photo") + .7, .3, .3); fire(sfx, e("hole"), 1.5, .16); hiss(sfx, e("hole"), 1.4, .08); thump(W(8, "heavy") + .1, .9)
clatter(sfx, e("built") + .1, 9, .3, .3); zap(sfx, e("built") + .3, .06); zap(sfx, e("built") + .9, .06); beeps(e("built") + 1.0, e("four"), .15); tonk(e("never") + .4, .35); tonk(e("never") + .8, .35)
beeps(e("four"), e("baker"), .24, n=5); clatter(sfx, e("four") + .1, 4, .1, .15); boing(e("four") + 1.0, .09, 180)
# 3. the hunt
birds(e("baker"), 1.2, .03); dashes(e("baker"), e("baker") + .5, .5); beeps(e("baker"), e("cow") + 1.3, .11); bowl(e("baker") + .55, .2); yelp(e("baker") + .5, .3, .06, 420); creak(sfx, e("gets") + .1, .16); chain(e("gets") + .05, .4, .05); snore(e("gets") + .8, .2); steps(sfx, e("nob"), e("teach"), .36, .35)
for k in range(6): tok(e("teach") + .1 + k * .17, .16, 1900)
steps(sfx, e("teach"), e("see"), .45, .14); whoosh(sfx, e("see") + .35, .5); ting(sfx, e("see") + .36, .25); yelp(e("see") + .45, .3, .07, 620)
creak(sfx, e("cow") + .15, .12); zap(sfx, e("cow") + .02, .06); thump(e("ask") + .3, .8); thump(e("ask") + .8, .8); beeps(e("ask"), e("noth"), .13); munch(e("noth") + .15, 5, .28); cowbell(e("noth") + .7, .09); creak(sfx, e("noth") + 1.0, .08); munch(e("very") + .1, 3, .2); beeps(e("very"), e("street"), .11); cowbell(e("very") + .6, .06)
whistle(e("street") + .25, .06); whistle(e("sky") + .1, .05); crickets(e("sky") + .2, 2); whoosh(sfx, e("sky") + .3, .2)
# 4. Friday
place(sfx, sweep(1700, 420, .35, .08), e("friday")); place(sfx, boom(1.3, 70, 22, 3.0), e("friday") + .35); rumble(sfx, e("friday") + .2, 1.4, .7, 34); wind(e("friday"), 2.4, .22); creak(sfx, e("friday") + .6, .2); glass(e("yell") + .1, .4, 200); beeps(e("yell"), e("bent"), .12); crowd(sfx, e("yell"), 1.0, .08)
creak(sfx, e("bent") + .1, .3); rumble(sfx, e("bent"), 1.2, .7, 32); stone(e("bent") + .3, .8, .3); growl(e("your"), 1.3, .16, 48); breath(e("your") + .2, .8, .14); giggle(e("laugh") + .1, .9, 560, .07, 7.5); beeps(e("laugh"), e("walk") + .1, .14); clink(e("gave") + .3, .12, 900)
beeps(e("walk") + .1, e("walk") + 1.1, .13, .04); steps(sfx, e("walk"), e("walk") + 1.55, .37, .32); steps(sfx, e("oh") - .40, e("oh") - .3, .5, .6); bp_(e("oh") - .28, .26); beeps(e("oh") + .1, e("cake") - .2, .16); heart(e("oh") + .1, .5); heart(e("oh") + .7, .5)
shimmer(e("cake") + .5, .5, .2, 12); boing(e("three") + .3, .06, 420)
for k in range(5): yelp(e("three") + .55 + k * .12, .07, .05, 1500 + 160 * (k % 2))
# 5. one of us
whoosh(sfx, e("hand") + .4, .25); heart(e("itsme") + .1, .4); heart(e("itsme") + .8, .4); growl(e("hand"), 1.0, .10, 46); steps(sfx, e("mom"), e("mom") + .75, .2, .4); thump(e("mom") + .85, .8); ting(sfx, e("imthe") + .5, .22); clink(e("imthe") + .5, .16, 1900)
for k in ("bk", "te"): thump(e(k) + .1, .7); clink(e(k) + .28, .18, 1700); ting(sfx, e(k) + .3, .14)
for k in range(9): clink(e("whole") + .22 + k * .07, .11, 1400 + 170 * ((k * 4) % 7)); thump(e("whole") + .1 + k * .06, .35)
cheer(sfx, e("whole") + .35, 1.2, .18); steps(sfx, e("cow2"), e("cow2") + .9, .22, .4); cowbell(e("cow2") + .1, .12); cowbell(e("cow2") + .5, .12); cowbell(e("cow2") + .9, .12); moo(e("cow2") + .85, .8, .13)
fire(sfx, e("gold"), 3.8, .12); shimmer(e("gold"), 1.6, .4, 36); munch(e("since") + .3, 4, .2); giggle(e("since") + .8, .5, 780, .05, 8); shh(e("prom") + .35, .7, .16, 2200, 8000); crickets(e("forgot") + .7, 2); boing(e("forgot") + .55, .07, 170)
# 6. the fight
growl(e("fine"), 1.3, .24, 48); rumble(sfx, e("drop"), 1.3, .7, 34); place(sfx, sweep(900, 170, 1.1, .16), e("drop")); wind(e("drop"), 1.6, .3); scream(e("shut") - .5, .9, .12); glass(e("drop"), .4, 160)
bighit(e("catch"), 1.9); glass(e("catch"), 1.0, 150, 3.6); shimmer(e("catch") + .1, 1.6, .5, 40); beamsnd(e("catch") + .2, 3.2, .05); cheer(sfx, e("awake") + .7, 1.0, .12)
whoosh(sfx, e("fists") + .15, .9); glass(e("fists") + .18, .6, 170, 2.6); roar(sfx, e("fists") + .3, .8, .5, 130, 60)
for q_ in (.35, .63, .92, 1.2): whoosh(sfx, e("zig") + q_ - .05, .9); bighit(e("zig") + q_, 1.2); place(sfx, sweep(700, 1900, .22, .09), e("zig") + q_ - .22)
whoosh(sfx, e("hit") - .06, .9); bighit(e("hit"), 2.2); place(sfx, sweep(1200, 260, 1.4, .14), e("hit") + .25)
for k in range(3): whoosh(sfx, e("fall") + .15 + k * .2, .5); shh(e("fall") + .1 + k * .2, .3, .22, 500, 3000)
bighit(e("land"), 2.0); stone(e("land"), 1.0, .6); clatter(sfx, e("land") + .1, 20, .4, .3); zap(sfx, e("dark") + .1, .05); zap(sfx, e("dark") + .32, .04); place(sfx, sweep(700, 200, .5, .05), e("dark") + .4); heart(e("dark") + .6, .3)
place(sfx, sweep(1300, 700, .3, .06), e("lemon") - .32); tonk(e("lemon"), .8); boing(e("lemon") + .03, .10, 300); shimmer(e("itwas") + .4, .7, .25, 16)
cheer(sfx, e("rain"), 1.6, .30); pat(e("rain") + .1, e("power"), 15, .22)
for k in range(7): whoosh(sfx, e("rain") + .1 + k * .22, .35)
splash(sfx, e("gramp") + .45, .12, .4); clink(e("gramp") + .45, .12, 1500); whoosh(sfx, e("gramp") + .75, .4); splash(sfx, e("slice") + .32, .16, .4); munch(e("slice") + .45, 2, .3); magic(e("slice") + .5, .09, 300, 2000, .7)
place(sfx, boom(1.4, 80, 30, 2.4), e("power")); beamsnd(e("power"), 1.0, .30); shimmer(e("power"), 1.4, .8, 60); wind(e("power"), 1.2, .3); growl(e("what"), 1.4, .30, 60); rumble(sfx, e("what"), 1.4, .4, 36)
suckin(e("here") + .8, e("go") - e("here") - .75, .3); bighit(e("go") + .02, 1.5); place(sfx, sweep(260, 2200, e("freeze") - e("go"), .22), e("go")); beamsnd(e("go"), e("freeze") - e("go"), .3); roar(sfx, e("go") + .3, .8, .5, 160, 80)
bighit(e("freeze"), 1.4); n = int(.42 * SR); place(sfx, np.sin(2 * np.pi * 2350 * np.arange(n) / SR) * np.linspace(.2, 1, n) * .05, e("freeze") + .02)
bighit(e("ring"), 2.4); place(sfx, boom(1.8, 60, 20, 3.4), e("ring") + .03); wind(e("ring"), 1.4, .4); shimmer(e("ring"), 1.6, .8, 70); place(sfx, sweep(900, 200, .8, .16), e("ring") + .1); glass(e("ring") + .85, .9, 190, 2.4)
clang(sfx, e("lid"), .8); thump(e("lid"), 1.4); pop(e("lid") + .02, .2)
for k in range(9): pop(e("lid") + .12 + k * .06, .10); clink(e("lid") + .12 + k * .06, .10, 1200 + 190 * ((k * 3) % 7))
# 7. one of us is an alien
for k in range(3): clink(e("shelf") + .12 + k * .26, .14, 1650); 
mumble(e("shelf") + .05, .9, .03, 320); munch(e("next") + .55, 2, .28); crickets(e("arr") + .5, 1); boing(e("arr") + .4, .07, 180); cheer(sfx, e("yes"), 1.6, .3); clap_(e("yes") + .3, .2); clap_(e("yes") + .55, .2); clap_(e("yes") + .8, .2)
giggle(e("but") + .4, .8, 520, .05, 7); clink(e("last") + .6, .14, 900); beeps(e("last"), e("flew"), .11); place(sfx, sweep(300, 1700, 1.0, .12), e("flew")); whoosh(sfx, e("flew") + .1, .8); shimmer(e("flew"), 1.0, .5, 36); thump(e("moon") + .3, .7); shimmer(e("moon") + .4, 1.0, .2, 14)
ding(e("called") + .02, .16); ding(e("called") + .22, .14); beeps(e("its"), DUR - .15, .17); crickets(e("its") + .1, 1); munch(e("its") + .1, 3, .16); cowbell(e("its") + .55, .08)
_b = e("its") - .05; place(sfx, noise_burst(.06, 1200, 12, .5), _b + 1.12); boing(_b + 1.08, .10, 330); place(sfx, noise_burst(.06, 1200, 12, .4), _b + 1.42)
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
                f"[m]volume=0.66[mm];[fx]volume=0.50[s];[v]volume=1.25[vv];[mm][s][vv]amix=inputs=3:normalize=0,volume={gain}dB,alimiter=limit=0.89:level=false[o]",
                "-map", "[o]", "-ar", "48000", "-ac", "2", f"{FD}/audio.wav"], check=True)
out = subprocess.run(["ffmpeg", "-nostdin", "-i", f"{FD}/audio.wav", "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr
print("loudness", [l for l in out.splitlines() if "I:" in l][-1].strip())

