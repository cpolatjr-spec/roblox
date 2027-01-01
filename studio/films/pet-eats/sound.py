"""Timeline + soundtrack for "In This Town, You Pick a Pet That Will EAT You".

Places the narration lines with pauses, writes timeline.js (line times, the start of every word, captions) and
renders the score + sound effects + voice mix to audio.wav.
Run: python3 films/pet-eats/sound.py [master_gain_dB] [--timeline]   (aim for about -14.5 LUFS; it prints the loudness)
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
_PAUSE = {1: .30, 2: .25, 3: .35, 4: .45, 5: .35, 6: .40, 7: .35, 8: .30, 9: .25, 10: .35, 11: .30, 12: .55, 13: .30, 14: .30, 15: .35, 16: .55, 17: .35, 18: .50, 19: .30, 20: .45, 21: .30, 22: .40, 23: .55, 24: .25, 25: .30,
          26: .20, 27: .40, 28: .20, 29: .90, 30: .20, 31: .45, 32: .35, 33: .45, 34: .30, 35: .75}
SEQ = [("P", 0.05, 0)] + [("L", i, _PAUSE.get(i, 0.2)) for i in range(1, len(TXT) + 1)]

Y_, T_, R_, B_, O_, P_ = "#ffd23f", "#7fe8d8", "#ff5a4a", "#c8a0ff", "#ffa040", "#ff9ac8"      # duck yellow, home, danger, the shop, pets, funny
COLORS = {1: {"pet": Y_, "one": Y_, "year": Y_, "eats": R_}, 2: {"never": R_, "pet": B_, "shop": B_, "your": T_, "house": T_}, 3: {"pick": Y_, "shop": B_, "you": R_}, 4: {"goldfish": O_}, 5: {"snail": O_, "nine": P_, "years": P_}, 6: {"bunny": O_, "ate": R_, "bite": R_, "small": Y_, "fat": P_},
  7: {"shop": B_}, 8: {"duckling": Y_, "teeth": R_, "nugget": Y_, "warning": P_}, 9: {"school": T_, "bed": T_, "toilet": P_}, 10: {"homework": P_, "ate": R_, "desk": P_}, 11: {"horse": Y_, "house": Y_, "big": Y_}, 12: {"last": R_, "can": R_, "teeth": R_}, 13: {"ran": T_, "nugget": Y_, "lunchbox": P_}, 14: {"vault": T_, "peeled": R_, "banana": Y_},
  15: {"clock": T_, "twelve": R_}, 17: {"nothing": Y_}, 18: {"growled": R_, "starving": R_, "closed": Y_, "lap": Y_}, 19: {"shop": B_, "itself": R_}, 20: {"every": B_, "eats": R_, "eat": R_}, 21: {"nugget": Y_, "front": Y_, "shaking": T_}, 22: {"bunny": O_, "fat": P_, "mom": T_}, 23: {"nugget": Y_, "open": Y_, "jumped": Y_}, 24: {"door": Y_},
  25: {"shop": B_, "selling": B_, "us": R_, "them": R_}, 26: {"mom": T_, "bunny": O_, "hair": P_}, 27: {"better": P_}, 28: {"nugget": Y_, "hungry": R_, "eat": R_, "shop": B_}, 29: {"gulp": Y_}, 30: {"bunny": O_, "light": Y_, "home": T_}, 31: {"all": Y_}, 32: {"nobody": T_, "nugget": Y_, "lap": P_}, 33: {"grandpa": P_, "amazing": P_}, 34: {"shop": B_, "kitten": O_}, 35: {"one": Y_, "year": Y_}}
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


# ---------------- score: a music box that is a little too sweet. A minor waltz-in-four on pizzicato, clarinet and toy bells; F major for Nugget; organ, low brass and a hollow choir for the shop; big F major for the giants' world ----------------
L0 = lambda i: lines[i]["from"]
L1 = lambda i: lines[i]["to"]
T_ = {"after": W(1, "and"), "eats1": W(1, "it"), "know": L0(2), "one": W(2, "one"), "shop1": W(2, "is"), "front": W(2, "in"), "pick": L0(3), "picks": W(3, "or"), "fish": L0(4), "because": W(4, "because"), "drop": W(4, "going"), "grandpa": L0(5), "snail": W(5, "its"), "mom": L0(6), "ate": W(6, "it"), "small": W(6, "then"), "hop": W(6, "and", 1), "fat": W(6, "it", 2),
      "morn": L0(7), "curt": W(7, "opened"), "there": W(7, "and"), "shop2": W(7, "the", 1), "duck": L0(8), "teeth0": W(8, "because"), "named": W(8, "i", 1), "warn": W(8, "as"), "follow": L0(9), "school": W(9, "to"), "bed": W(9, "to", 1), "toilet": W(9, "to", 2), "homework": L0(10), "teacher": W(10, "my", 1), "desk": W(10, "so"), "summer": L0(11), "winter": W(11, "by", 1), "house": W(11, "our"), "last": L0(12), "found": W(12, "i"), "teeth": W(12, "can"), "deadpan": L1(12),
      "ran": L0(13), "train": W(13, "i", 1), "end": W(13, "the", 1), "already": W(13, "nugget"), "lunch": W(13, "with"), "vault": L0(14), "peel": W(14, "he"), "banana": W(14, "like"), "tower": L0(15), "clock": W(15, "and"), "twelve": W(15, "twelve"), "eyes": L0(16), "nothing": L0(17), "belly": L0(18), "windows": W(18, "so"), "starving": W(18, "he"), "closed": W(18, "but"), "lap": W(18, "and"),
      "came": L0(19), "itself": W(19, "by"), "said": L0(20), "orr": W(20, "or"), "stood": L0(21), "shaking": W(21, "he"), "thought": L0(22), "bunny": W(22, "it"), "where": W(22, "so"), "open": L0(23), "jump": W(23, "and"), "in": L1(23) + .28, "door": L0(24), "land": W(24, "it", 1), "selling": L0(25), "us": W(25, "it"), "them": W(25, "to", 1), "mom2": L0(26), "bowl": W(26, "a", 1), "brush": W(26, "and", 1), "honest": L0(27), "better": W(27, "it"),
      "yell": L0(28), "hungry": W(28, "youre"), "eat": W(28, "eat"), "gulp": L0(29), "spit": L0(29) + .72, "looked": L0(30), "light": W(30, "and"), "lift": W(30, "and", 1), "home": W(30, "and", 2), "all": L0(31), "did": W(31, "did"), "now": L0(32), "big": W(32, "nugget"), "sit": W(32, "he"), "over": L0(33), "amazing": W(33, "he"), "andshop": L0(34), "giants": W(34, "in"), "kitten": W(34, "and", 1), "so": L0(35), "year": W(35, "one")}
at = lambda k: DUR if k is None else T_[k] if isinstance(k, str) else k
music = np.zeros(N, np.float32)
AM, DM, E7, FM, CM, GM = [45, 57, 60, 64], [50, 57, 62, 65], [40, 56, 59, 62, 64], [41, 53, 57, 60, 65], [48, 55, 60, 64, 67], [43, 55, 59, 62, 67]
DARK, DARK2, COLD = [33, 40, 45, 48, 52], [34, 41, 46, 50, 53], [40, 47, 52, 55, 58]
BIG, BIG2, BIG3 = [41, 48, 53, 57, 60, 65, 69], [46, 53, 58, 62, 65, 70, 74], [48, 55, 60, 64, 67, 72, 76]
cues = [(0, "after", AM, .12, 1900), ("after", "eats1", E7, .13, 1500), ("eats1", "know", DARK2, .13, 1300), ("know", "one", DM, .09, 1600), ("one", "shop1", COLD, .11, 1100), ("shop1", "pick", DARK, .14, 900), ("pick", "picks", E7, .11, 1100), ("picks", "fish", DARK2, .15, 1500), ("fish", "because", CM, .09, 2300), ("because", "drop", GM, .09, 2300), ("grandpa", "snail", FM, .09, 2300), ("snail", "mom", DM, .09, 1800), ("mom", "ate", CM, .10, 2400), ("ate", "small", DARK2, .15, 1500), ("small", "fat", CM, .07, 1800),
        ("morn", "there", AM, .08, 1500), ("there", "shop2", COLD, .10, 900), ("shop2", "duck", DARK, .16, 1200), ("duck", "teeth0", FM, .10, 2400), ("teeth0", "named", CM, .10, 2400), ("named", "warn", BIG, .11, 2600), ("warn", "follow", AM, .08, 1400), ("follow", "bed", FM, .10, 2500), ("bed", "homework", CM, .10, 2400), ("homework", "teacher", BIG2, .09, 2400), ("teacher", "desk", DM, .08, 2000), ("desk", "summer", CM, .11, 2500), ("summer", "winter", BIG, .14, 3000), ("winter", "last", BIG2, .13, 2700),
        ("last", "found", COLD, .10, 1000), ("found", "deadpan", DARK2, .16, 1500), ("ran", "already", AM, .13, 2100), ("already", "vault", FM, .10, 2200), ("vault", "peel", DM, .11, 1700), ("peel", "banana", DARK, .14, 1500), ("banana", "tower", FM, .08, 1700), ("tower", "clock", AM, .13, 1900), ("clock", "twelve", E7, .13, 1500), ("twelve", "eyes", DARK, .15, 1000), ("eyes", "nothing", COLD, .06, 600), ("starving", "closed", DM, .10, 1400), ("closed", "lap", AM, .10, 1700), ("lap", "came", BIG, .11, 1900),
        ("came", "itself", DARK, .14, 900), ("itself", "said", DARK2, .16, 1200), ("said", "orr", DARK, .13, 800), ("orr", "stood", DARK2, .16, 1300), ("stood", "thought", AM, .13, 1600), ("thought", "bunny", COLD, .07, 1000), ("bunny", "where", CM, .06, 1400), ("where", "open", E7, .11, 1800), ("open", "jump", DM, .13, 2100), ("jump", "in", BIG2, .17, 3000), ("door", "land", BIG, .17, 3600), ("land", "selling", BIG3, .16, 3400), ("selling", "us", AM, .09, 1500), ("us", "mom2", BIG2, .13, 2600), ("mom2", "brush", CM, .11, 2700), ("brush", "honest", FM, .12, 2700), ("better", "yell", BIG, .11, 2800),
        ("yell", "hungry", DM, .13, 2300), ("hungry", "eat", AM, .15, 2200), ("eat", "gulp", BIG2, .17, 2800), ("spit", "looked", CM, .12, 3000), ("looked", "light", FM, .08, 1600), ("light", "lift", DM, .10, 1900), ("lift", "home", BIG2, .14, 2700), ("home", "all", BIG3, .17, 3200), ("all", "did", BIG, .18, 3500), ("did", "now", BIG3, .18, 3600), ("now", "big", BIG, .13, 2800), ("big", "over", CM, .10, 2400), ("over", "amazing", FM, .10, 2400), ("amazing", "andshop", CM, .11, 2600), ("andshop", "giants", DARK, .10, 1200), ("giants", "kitten", AM, .11, 1700), ("kitten", "so", E7, .11, 1900), ("so", "year", AM, .11, 1700), ("year", None, DARK2, .13, 1900)]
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
def clar(m, ln, g):
    """a clarinet with a smile: odd harmonics, a small slide into the note"""
    n = int(ln * SR); u = np.linspace(0, 1, n); tt = np.arange(n) / SR; ph = 2 * np.pi * np.cumsum(note(m) * (1 - .03 * np.exp(-tt * 30) + .004 * np.sin(2 * np.pi * 5.5 * tt) * u)) / SR
    return (sum(np.sin(k * ph) / k ** 1.25 for k in (1, 3, 5, 7)) * np.clip(tt / .03, 0, 1) * np.clip((1 - u) * 6, 0, 1) * g).astype(np.float32)
def tuba(m, g):
    n = int(.34 * SR); u = np.linspace(0, 1, n); ph = 2 * np.pi * note(m) * np.arange(n) / SR
    return (sum(np.sin(k * ph) / k ** 1.5 for k in range(1, 6)) * np.clip(u * 14, 0, 1) * (1 - u) ** .8 * g).astype(np.float32)
# arpeggios: plucked strings (u), toy bells (g)
AA, AD, AE_, AF, AC, AB = [57, 64, 69, 72, 76, 72, 69, 64], [62, 65, 69, 74, 77, 74, 69, 65], [56, 59, 64, 68, 71, 68, 64, 59], [60, 65, 69, 72, 77, 72, 69, 65], [60, 64, 67, 72, 76, 72, 67, 64], [58, 65, 70, 74, 77, 74, 70, 65]
BX, BXF = [81, 88, 84, 88, 81, 86, 84, 83], [84, 89, 93, 89, 88, 84, 86, 81]
for a0, a1, arp, step, g, v in ((0.0, "after", AA, .15, .13, "u"), (0.0, "after", BX, .30, .05, "g"), ("after", "eats1", AE_, .13, .13, "u"), ("know", "one", AD, .21, .10, "u"), ("one", "shop1", BX, .30, .05, "g"), ("shop1", "pick", BX, .42, .045, "g"), ("pick", "picks", AE_, .2, .09, "u"), ("fish", "because", AC, .15, .12, "u"), ("because", "drop", [67, 71, 74, 79, 74, 71], .15, .12, "u"), ("grandpa", "snail", AF, .125, .13, "u"), ("snail", "mom", AD, .25, .10, "u"), ("mom", "ate", AC, .15, .12, "u"), ("mom", "ate", BXF, .3, .045, "g"), ("small", "fat", [79, 84, 88, 91], .15, .05, "g"),
                                ("morn", "there", AA, .25, .09, "u"), ("duck", "teeth0", AF, .15, .12, "u"), ("duck", "named", BXF, .3, .05, "g"), ("teeth0", "named", AC, .15, .12, "u"), ("named", "warn", AF, .13, .12, "u"), ("follow", "bed", AF, .107, .13, "u"), ("bed", "homework", AC, .107, .13, "u"), ("homework", "teacher", AB, .107, .13, "u"), ("teacher", "desk", AD, .16, .10, "u"), ("desk", "summer", AC, .107, .13, "u"), ("summer", "winter", AF, .1, .14, "u"), ("winter", "last", AB, .2, .10, "u"), ("winter", "last", [82, 86, 89, 94, 89, 86], .2, .055, "g"),
                                ("last", "found", BX, .36, .045, "g"), ("ran", "train", AA, .088, .14, "u"), ("train", "end", AD, .088, .14, "u"), ("end", "already", AE_, .13, .11, "u"), ("already", "vault", AF, .16, .11, "u"), ("vault", "peel", AD, .11, .12, "u"), ("banana", "tower", AF, .16, .10, "u"), ("tower", "clock", AA, .088, .14, "u"), ("clock", "twelve", AE_, .17, .10, "u"), ("lap", "came", [77, 81, 84, 89, 84, 81], .24, .05, "g"), ("said", "stood", [81, 82, 81, 80], .42, .04, "g"),
                                ("bunny", "where", BXF, .24, .05, "g"), ("where", "open", AE_, .125, .11, "u"), ("open", "jump", AD, .1, .13, "u"), ("door", "selling", [89, 93, 96, 101, 96, 93], .12, .055, "g"), ("selling", "us", AA, .16, .10, "u"), ("us", "mom2", AB, .125, .12, "u"), ("mom2", "brush", AC, .15, .12, "u"), ("brush", "honest", AF, .15, .12, "u"), ("mom2", "honest", BXF, .3, .05, "g"), ("better", "yell", [84, 89, 93, 96, 101], .14, .055, "g"), ("yell", "gulp", AD, .092, .14, "u"), ("spit", "looked", [84, 81, 77, 72, 69, 65], .08, .06, "g"),
                                ("looked", "lift", [77, 81, 84, 81], .24, .05, "g"), ("lift", "all", AB, .12, .13, "u"), ("all", "now", AF, .1, .14, "u"), ("all", "now", [89, 93, 96, 101, 96, 93], .12, .05, "g"), ("now", "big", AF, .125, .13, "u"), ("big", "over", AC, .15, .12, "u"), ("over", "amazing", AF, .125, .13, "u"), ("amazing", "andshop", AC, .107, .13, "u"), ("giants", "kitten", BX, .24, .05, "g"), ("kitten", "so", AE_, .13, .12, "u"), ("so", "year", AA, .15, .12, "u"), ("so", None, BX, .3, .055, "g")):
    tt0, k = at(a0), 0
    while tt0 < at(a1) - .05:
        m = arp[k % len(arp)]; place(music, uke(m, g * (1 if k % 2 == 0 else .72)) if v == "u" else glock(m, g * (1 if k % 2 == 0 else .7)), tt0); k += 1; tt0 += step
# tunes: clarinet for the pets, low brass for the shop
for a0, seq, g in ((.02, [(69, .3), (72, .3), (76, .45), (75, .15), (76, .6)], .05), ("know", [(74, .4), (77, .3), (76, .3), (74, .6)], .045), ("fish", [(76, .2), (79, .2), (84, .5)], .045), ("because", [(83, .2), (79, .2), (74, .2), (79, .4)], .045), ("grandpa", [(72, .25), (77, .25), (81, .25), (77, .25), (84, .3)], .045), ("snail", [(65, .5), (64, .5), (62, .7)], .05), ("mom", [(79, .3), (76, .3), (84, .6)], .045), ("fat", [(72, .2), (71, .2), (69, .5)], .045), ("duck", [(72, .3), (77, .3), (81, .6)], .05), ("teeth0", [(79, .2), (76, .2), (84, .5)], .05), ("named", [(81, .2), (84, .2), (89, .8)], .05),
                   ("follow", [(77, .2), (81, .2), (84, .2), (89, .4)], .05), ("bed", [(84, .2), (79, .2), (76, .4)], .045), ("homework", [(82, .2), (86, .4)], .045), ("desk", [(84, .2), (83, .2), (84, .5)], .045), ("summer", [(77, .2), (81, .2), (84, .2), (89, .7)], .055), ("winter", [(86, .4), (82, .4), (89, .8)], .05), ("already", [(77, .3), (81, .3), (84, .5)], .05), ("lunch", [(82, .2), (81, .5)], .045), ("banana", [(77, .2), (76, .2), (77, .4)], .045), ("lap", [(72, .4), (77, .5), (81, .9)], .045), ("mom2", [(79, .3), (84, .6)], .05), ("brush", [(81, .3), (84, .3), (89, .8)], .05), ("lift", [(82, .3), (86, .3), (89, .6)], .05),
                   ("now", [(77, .3), (81, .3), (84, .8)], .05), ("sit", [(79, .2), (76, .2), (72, .5)], .045), ("over", [(77, .25), (81, .25), (84, .4)], .05), ("amazing", [(88, .25), (84, .25), (91, .7)], .05), ("kitten", [(68, .2), (71, .2), (76, .6)], .045), ("so", [(69, .3), (72, .3), (76, .3), (75, .7)], .055)):
    x = at(a0)
    for m, ln in seq: place(music, clar(m, ln + .06, g), x); x += ln
for a0, seq, g in (("eats1", [(34, .5), (41, .6)], .11), ("shop1", [(33, .6), (34, 1.4)], .11), ("picks", [(33, .3), (34, 1.0)], .12), ("ate", [(34, .5), (41, .5)], .12), ("shop2", [(33, .5), (34, .9)], .12), ("found", [(33, .5), (34, .5), (40, 1.0)], .13), ("ran", [(45, .3), (48, .3), (52, .4)], .09), ("peel", [(33, .7)], .10), ("tower", [(45, .3), (52, .3), (57, .5)], .10), ("came", [(33, .6), (34, .6), (33, .8)], .12), ("itself", [(40, .4), (41, .6)], .12), ("orr", [(33, .5), (34, 1.2)], .13), ("stood", [(45, .4), (52, .9)], .12), ("jump", [(58, .3), (62, .3), (65, .6)], .11), ("door", [(53, .4), (60, .4), (65, 1.1)], .12), ("us", [(58, .3), (62, .3), (65, .8)], .09),
                   ("eat", [(58, .2), (62, .2), (65, .5)], .11), ("home", [(60, .3), (64, .3), (67, .8)], .11), ("all", [(53, .3), (60, .3), (65, .3), (69, .9)], .12), ("andshop", [(40, .2), (33, .9)], .11), ("year", [(33, .3), (34, 1.0)], .10)):
    x = at(a0)
    for m, ln in seq: place(music, horn(m, ln + .25, g), x); place(music, horn(m - 12, ln + .25, g * .6), x); x += ln
for ns, a, b, g in ((DARK, "shop1", "pick", .55), (DARK2, "picks", "fish", .6), (DARK, "shop2", "duck", .6), (DARK2, "found", "deadpan", .7), (COLD, "eyes", "nothing", .35), ([53, 60, 65, 69], "lap", "came", .4), (DARK, "came", "itself", .6), (DARK2, "itself", "said", .7), (DARK, "said", "orr", .5), (DARK2, "orr", "stood", .7), ([45, 57, 60, 64, 69], "stood", "thought", .5), ([46, 58, 65, 70, 74], "jump", "in", .8), ([53, 60, 65, 69, 72], "door", "selling", .9), ([46, 58, 62, 65], "us", "mom2", .5), ([46, 58, 65, 70, 74], "home", "all", .7), ([53, 60, 65, 69, 72, 77], "all", "now", 1.0), ([34, 41, 46], "year", None, .5)):
    choir(ns, at(a), at(b) - at(a), g * .28)
# the beat: K low drum, o tuba (root), c wooden clop, b brush, T big drum
for t0, t1, bpm, g, pat, root in ((0.0, "after", 100, .28, "o.c.o.cb", 45), ("after", "eats1", 116, .3, "o.c.o.cc", 40), ("eats1", "know", 90, .4, "T..T..T.", 0), ("shop1", "pick", 60, .4, "T...T...", 0), ("pick", "picks", 100, .2, "K...c...", 0), ("fish", "drop", 100, .26, "o.c.o.cb", 48), ("grandpa", "snail", 132, .3, "obcbobcb", 41), ("snail", "mom", 60, .3, "o...o...", 38), ("mom", "ate", 100, .24, "o.c.o.cb", 48), ("small", "fat", 200, .2, "K.c.K.c.", 0), ("shop2", "duck", 64, .45, "T...T...", 0), ("duck", "warn", 100, .26, "o.c.o.cb", 41), ("follow", "homework", 140, .32, "obcbobcc", 41), ("homework", "teacher", 140, .3, "obcbobcb", 46), ("teacher", "desk", 94, .18, "o.c.o.c.", 38), ("desk", "summer", 140, .32, "obcbobcc", 48),
                                  ("summer", "winter", 150, .36, "KbcbKbcc", 0), ("winter", "last", 75, .4, "T.c.T.c.", 0), ("found", "deadpan", 72, .44, "T...T.TT", 0), ("ran", "end", 170, .40, "TbKbTbKK", 0), ("end", "already", 115, .2, "K.c.K.c.", 0), ("already", "vault", 94, .24, "o.c.o.cb", 41), ("vault", "peel", 136, .26, "K.cKK.cK", 0), ("banana", "tower", 94, .22, "o.c.o.cb", 41), ("tower", "clock", 170, .38, "TbKbTbKK", 0), ("clock", "twelve", 88, .3, "c.c.c.c.", 0), ("came", "said", 56, .5, "T...T...", 0), ("orr", "stood", 60, .46, "T...T...", 0), ("stood", "thought", 66, .4, "T..KT..K", 0), ("where", "open", 120, .24, "K.K.K.K.", 0), ("open", "jump", 140, .34, "TKTKTKTK", 0),
                                  ("door", "selling", 124, .38, "TbcbKbcb", 0), ("us", "mom2", 112, .3, "KbcbKbcb", 0), ("mom2", "honest", 100, .26, "o.c.o.cb", 48), ("yell", "gulp", 164, .38, "TbKbTbKK", 0), ("lift", "all", 124, .34, "KbcbKbcb", 0), ("all", "now", 124, .42, "TbcbTbcc", 0), ("now", "over", 116, .28, "obcbobcb", 41), ("over", "andshop", 140, .32, "obcbobcc", 41), ("giants", "so", 60, .34, "T...T...", 0), ("so", "year", 100, .26, "o.c.o.cb", 45)):
    tt0, k = at(t0), 0
    while tt0 < at(t1) - .08:
        c = pat[k % len(pat)]; h = rng.uniform(.85, 1.05)
        if c == "K": kick(tt0, g * h)
        elif c == "T": taiko(tt0, g * h)
        elif c == "o": place(music, tuba(root - (5 if k % 8 >= 4 else 0) + (12 if root < 41 else 0), g * .55 * h), tt0); kick(tt0, g * .5 * h)
        elif c == "c": clop(tt0, g * .7 * h)
        elif c == "b": brush(tt0, g * .4 * h)
        k += 1; tt0 += 30 / bpm
RISE = [(at(k) - ln, at(k)) for k, ln in (("eats1", .6), ("shop1", .6), ("ate", .5), ("shop2", .5), ("found", .6), ("teeth", .4), ("twelve", .8), ("orr", .6), ("in", 1.0), ("gulp", .7), ("all", 1.0), ("year", .5))]
for t0, t1 in RISE:
    n = int(max(.2, t1 - t0) * SR); tt = np.linspace(0, 1, n)
    place(music, (lp(rng.standard_normal(n), 3500) * tt ** 3 * .08 + np.sin(2 * np.pi * np.cumsum(180 + 620 * tt ** 2) / SR) * tt ** 2 * .04).astype(np.float32), t0)
_tt = np.arange(N) / SR
q = at
_q = [(0, 1), (q("drop") - .05, 1), (q("drop"), .1), (q("grandpa") - .1, .1), (q("grandpa"), 1), (q("fat") - .05, 1), (q("fat") + .05, .5), (q("morn"), .8), (q("there"), 1), (q("warn") - .05, 1), (q("warn") + .05, .5), (q("follow"), 1), (q("deadpan"), 1), (q("deadpan") + .06, 0), (q("ran") - .05, 0), (q("ran"), 1), (q("twelve"), 1), (q("eyes"), .6), (q("nothing") - .2, .4), (q("nothing"), 0), (q("starving") - .1, 0), (q("starving") + .1, .8), (q("thought"), .8), (q("open"), 1), (q("jump"), 1.1), (q("in") + .1, 1.1), (q("in") + .3, 0), (q("door") - .02, 0), (q("door") + .1, 1.15), (q("selling"), 1),
      (q("honest") - .08, 1), (q("honest"), 0), (q("better") - .05, 0), (q("better") + .05, 1), (q("gulp") - .08, 1), (q("gulp"), 0), (q("spit"), 0), (q("spit") + .05, 1), (q("home"), 1), (q("all"), 1.15), (q("now"), 1), (q("year"), 1), (DUR, 1)]
music *= np.interp(_tt, [a for a, _ in _q], [b for _, b in _q]).astype(np.float32)
i = int((DUR - .30) * SR); music[i:] *= np.linspace(1, 0, N - i).clip(0, 1)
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
def bigbell(t0, g=.3, f=1.0, ln=4.0):
    """Pebble's bell: a deep strike note with a slow beating hum under it"""
    n = int(ln * SR); tt = np.arange(n) / SR
    x = sum(a * np.sin(2 * np.pi * h * f * tt + b) * np.exp(-tt * d) for h, a, d, b in ((98, .55, .45, 0), (98.7, .45, .5, 1), (196, 1, .8, 0), (233, .6, 1.1, 2), (294, .5, 1.4, 1), (392, .6, 1.8, 0), (523, .3, 2.6, 2), (784, .22, 3.6, 1), (1046, .12, 5, 0)))
    place(sfx, (x * np.minimum(1, tt / .003) * np.clip((ln - tt) / .4, 0, 1) * g * .55).astype(np.float32), t0); place(sfx, noise_burst(.05, 1200, 12, g * .4), t0)
def far(t0, g=.12, f=1.3):
    """another town's bell, far away"""
    bigbell(t0, g, f, 3.2); bigbell(t0 + .11, g * .35, f, 2.4)
def snore(t0, g=.3):
    n = int(.9 * SR); u = np.linspace(0, 1, n); place(sfx, (lp(np.sign(np.sin(2 * np.pi * np.cumsum(52 + 14 * u) / SR)), 420) * (.6 + .4 * np.sin(2 * np.pi * 23 * u)) * np.sin(np.pi * u) * g).astype(np.float32), t0); shh(t0 + .95, .7, g * .35, 400, 2600)
def quack(t0, g=.3, f=310, ln=.17, k=1):
    """a duck: a nasal buzz that drops; low f = a very big duck"""
    for j in range(k):
        n = int(ln * SR); u = np.linspace(0, 1, n); fr = f * (1.12 - .35 * u) * (1 + .03 * np.sin(2 * np.pi * 45 * u * ln)); ph = np.cumsum(fr) / SR; x = 2 * (ph % 1) - 1
        c = 1 if f > 200 else .5
        place(sfx, ((bp(x, 700 * c, 1500 * c) + .7 * bp(x, 2100 * c, 3200 * c) + (.5 * lp(x, 300) if f < 200 else 0)) * np.sin(np.pi * np.clip(u * 1.5, 0, 1) ** .6) ** .7 * g).astype(np.float32), t0 + j * (ln + .06))
def meow(t0, g=.12, f=620, ln=.5):
    n = int(ln * SR); u = np.linspace(0, 1, n); ph = np.cumsum(f * (.8 + .45 * np.sin(np.pi * u ** .8))) / SR; x = 2 * (ph % 1) - 1
    place(sfx, (bp(x, 600 + 0 * f, 2600) * np.sin(np.pi * u) ** .6 * g).astype(np.float32), t0)
def purr(t0, ln, g=.2):
    n = int(ln * SR); tt = np.arange(n) / SR; place(sfx, (lp(rng.standard_normal(n), 220) * (.5 + .5 * np.sin(2 * np.pi * 24 * tt)) ** 2 * np.clip(tt * 5, 0, 1) * np.clip((ln - tt) * 5, 0, 1) * 3 * g).astype(np.float32), t0)
def bite(t0, g=1.0):
    whoosh(sfx, t0 - .12, .3 * g); place(sfx, boom(g, 110, 34, .9), t0); tok(t0, .4 * g, 700); place(sfx, noise_burst(.10, 900, 13, .5 * g), t0)
def yelp(t0, f=520, g=.14, ln=.45, up=.4):
    """a small blocky scream"""
    n = int(ln * SR); u = np.linspace(0, 1, n); place(sfx, (bp(np.sign(np.sin(2 * np.pi * np.cumsum(f * (1 + up * np.sin(np.pi * u)) * (1 + .02 * np.sin(2 * np.pi * 9 * u))) / SR)), 500, 2600) * np.sin(np.pi * u) ** .5 * g).astype(np.float32), t0)
def tick(t0, g=.2): tok(t0, g, 1900)
def shopstep(t0, g=.6):
    place(sfx, boom(g, 70, 28, 1.1), t0); creak(sfx, t0 + .05, .14 * g); wood_crash(sfx, t0, .10 * g); tok(t0 + .02, .3 * g, 380)
e = at
# 1-3: the rule and the shop
growl(0, 1.0, .5, 48); place(sfx, boom(1.1, 70, 26, 2.0), .02); yelp(.12, 560, .10, .4); wind(0, 1.4, .1); meow(W(1, "picks"), .14, 760, .3); pop(W(1, "everybody") + .2, .08); tok(W(1, "pet"), .12, 1300)
for k in range(8): tick(e("after") + .06 + k * .14, .10 + .02 * k)
growl(W(1, "year"), .6, .3, 80); roar(sfx, e("eats1") + .05, .7, .45, 260, 120); bite(e("eats1") + .64, 1.1); gulp(e("eats1") + .85, .3)
wind(e("know"), 1.8, .1); bell(sfx, e("know") + .4, .06); clatter(sfx, e("know") + .1, 14, .4, .05); creak(sfx, e("one") + .5, .10); place(sfx, boom(1.0, 60, 24, 2.4), e("shop1")); creak(sfx, e("shop1") + .2, .16); place(sfx, boom(.9, 90, 30, 1.2), e("shop1") + .45); growl(e("shop1") + .5, 1.2, .3, 40)
for k in range(3): creak(sfx, e("pick") + .15 + k * .22, .12)
bell(sfx, e("pick") + .25, .10); whoosh(sfx, e("picks") + .2, .5); yelp(e("picks") + .44, 600, .16, .45); bite(e("picks") + .93, .9); gulp(e("picks") + 1.1, .2)
# 4-6: goldfish, snail, bunny
bubbles(sfx, e("fish"), 1.4, 12, .08); laughs(e("because") + .1, 1.0, .14); place(sfx, sweep(1500, 260, .40, .16), e("drop")); bite(e("drop") + .40, 1.2); splash(sfx, e("drop") + .42, .4); thump(e("drop") + .86, .8); pop(e("drop") + .74, .15); pop(e("drop") + .81, .15); gulp(e("drop") + .95, .3)
snowstep(e("grandpa"), e("snail"), .285, .5); slither(e("snail"), .9, .3); bubbles(sfx, e("snail"), .9, 8, .06); snowstep(W(5, "nine"), e("mom"), .285, .35); slither(W(5, "nine"), .9, .24); growl(W(5, "nine") + .3, .6, .10, 90)
yelp(e("mom") + .3, 1100, .06, .18, .2); yelp(e("mom") + .9, 1200, .05, .15, .2); growl(e("ate"), .5, .3, 90); roar(sfx, e("ate") + .15, .5, .4, 340, 170); bite(e("ate") + .74, 1.2); gulp(e("ate") + .92, .3)
place(sfx, sweep(900, 260, .4, .14), e("small") + .15); pop(e("small") + .58, .24); shimmer(e("small") + .2, .8, .3, 18)
for k in range(4): pop(e("hop") + .05 + k * .35, .12); snowstep(e("hop") + .25 + k * .35, e("hop") + .3 + k * .35, .1, .2)
yelp(e("fat") + .4, 1150, .07, .2, -.2); crickets(e("fat") + .3, 2)
# 7-8: my turn
birds(e("morn"), 1.2, .03); chain(e("curt"), .4, .10, 40); whoosh(sfx, e("curt") + .2, .3); place(sfx, boom(1.1, 64, 24, 2.4), e("shop2") + .08); clang(sfx, e("shop2") + .08, .05); growl(e("shop2") + .15, .9, .34, 42)
rattle(e("duck"), 1.6, .03, 14); meow(e("duck") + .1, .05, 700, .3); quack(e("duck") + .55, .26, 520, .11, 2); quack(e("teeth0") + .35, .30, 480, .22); shimmer(e("named") + .3, .8, .3, 18); tick(e("named") + .3, .3); quack(W(8, "nugget") + .35, .28, 540, .10, 2); crickets(e("warn") + .5, 2)
# 9-11: he grows
snowstep(e("follow"), e("school"), .175, .35)
for k in range(6): snowstep(e("follow") + .05 + k * .185, e("follow") + .06 + k * .185, .1, .16)
quack(e("follow") + .3, .22, 500, .10, 2); quack(e("school") + .1, .24, 470, .12, 1); flap(e("school"), .6, 9, .2); creak(sfx, e("bed") + .1, .06); quack(e("bed") + .15, .2, 450, .13); drip(e("toilet") + .15, .2); quack(e("toilet") + .35, .24, 430, .14)
bite(e("homework") + .42, .5); shh(e("homework") + .4, .25, .4, 2500, 8000); munch(e("homework") + .5, 3, .3); tok(e("teacher") + .1, .1, 1200); growl(e("teacher") + .3, .5, .05, 200); bite(e("desk") + .45, .9); wood_crash(sfx, e("desk") + .45, .8); munch(e("desk") + .6, 4, .5); quack(e("desk") + 1.1, .24, 380, .16)
for k in range(6): thump(e("summer") + .05 + k * .21, .45)
quack(e("summer") + .3, .34, 330, .18, 2); cheer(sfx, e("summer") + .2, .9, .12); wind(e("winter"), 2.0, .16); place(sfx, boom(1.0, 66, 26, 2), e("winter") + .1); quack(e("house") + .3, .5, 150, .5)
# 12: teeth
tick(e("last") + .45, .5); thump(e("last") + .45, .5); heart(e("last") + .1, .3); heart(e("last") + .8, .34); growl(e("found"), .7, .3, 60); roar(sfx, e("found") + .15, .9, .4, 160, 90); blade(e("teeth") + .02, .30, .8); blade(e("teeth") + .12, .24, .8); place(sfx, boom(1.2, 80, 26, 2.2), e("teeth")); crickets(e("deadpan") + .1, 1)
# 13-15: three hiding places
yelp(e("ran"), 560, .14, .5); steps(sfx, e("ran"), e("train"), .11, .6)
for k in range(3): place(sfx, boom(.9, 66, 28, 1), e("ran") + .05 + k * .26)
quack(e("ran") + .1, .4, 160, .4); bigbell(e("train") + .05, .10, 3.0, 1.0); hiss(sfx, e("train"), .9, .10)
for k in range(7): tok(e("train") + k * .14, .22, 420); tok(e("train") + .05 + k * .14, .16, 360)
hiss(sfx, e("end"), .5, .12); steps(sfx, e("end") + .1, e("already") - .1, .3, .4); birds(e("end") + .2, .8, .02); quack(e("already") + .25, .4, 270, .22, 2); pop(e("already") + .1, .1); chain(e("lunch") + .1, .2, .08); quack(W(13, "lunchbox") + .3, .3, 290, .16)
bars(e("vault") + .12, .7); chain(e("vault") + .2, .6, .16); shimmer(e("vault") + .5, .8, .25, 20); clang(sfx, e("peel") + .12, .3); screech(e("peel") + .12, .16, .5); place(sfx, boom(1.2, 80, 26, 1.6), e("peel") + .14); clatter(sfx, e("peel") + .3, 24, .2, .3); quack(e("banana") + .35, .4, 210, .24, 2)
clatter(sfx, e("tower"), 14, .3, .3); steps(sfx, e("tower"), e("clock"), .16, .5); wind(e("tower"), 2.4, .2)
for k in range(8): tick(e("clock") + .06 + k * .12, .5)
bigbell(e("twelve") + .02, .75, 1.0, 4.0); bigbell(e("twelve") + .02, .4, .5, 4.0); tick(e("twelve") + .12, .4)
growl(e("eyes"), 1.0, .5, 46); roar(sfx, e("eyes") + .1, .9, .4, 140, 80); heart(e("eyes") + .55, .5); heart(e("eyes") + 1.05, .5); wind(e("nothing"), .9, .12); crickets(e("nothing") + .25, 2)
# 18: starving
def tummy(t0, ln, g=.8):
    n = int(ln * SR); tt = np.arange(n) / SR; u = tt / ln; f = 52 + 26 * np.sin(2 * np.pi * 1.7 * tt) + 14 * np.sin(2 * np.pi * 5.3 * tt); x = np.sin(2 * np.pi * np.cumsum(f) / SR) + .5 * np.sin(4 * np.pi * np.cumsum(f) / SR + 1)
    place(sfx, ((x * (.6 + .4 * np.sin(2 * np.pi * 11 * tt)) + 3 * lp(rng.standard_normal(n), 160)) * np.sin(np.pi * u) ** .5 * g * .6).astype(np.float32), t0)
tummy(e("belly") + .1, 1.7, 1.0); bubbles(sfx, e("belly") + .2, 1.2, 10, .08); shatter(sfx, e("windows") + .38, .7); shatter(sfx, e("windows") + .48, .5); clatter(sfx, e("windows") + .5, 24, .3, .2); tummy(e("starving"), .7, .4); drip(e("starving") + .2, .3); drip(e("starving") + .5, .25); tok(e("closed") + .6, .5, 420); quack(e("lap") + .5, .22, 190, .5); thump(e("lap") + .75, .5); purr(e("lap") + .9, .8, .1)
# 19-22: the shop walks
for k in range(4): shopstep(e("came") + .1 + k * .33, .7)
for k in range(5): pop(e("came") + .2 + k * .22, .09); zap(sfx, e("came") + .2 + k * .22, .05)
wind(e("came"), 2.2, .2)
for k in range(3): shopstep(e("itself") + .08 + k * .33, 1.0)
growl(e("itself"), .9, .5, 38); growl(e("said"), 1.5, .5, 36); creak(sfx, e("said") + .2, .2); creak(sfx, e("said") + .8, .18); whisper(sfx, e("said"), 2.4, .10); roar(sfx, e("orr") + .3, .8, .6, 110, 55); creak(sfx, e("orr") + .4, .24); bite(e("orr") + 1.02, 1.1); bell(sfx, e("orr") + 1.05, .12)
place(sfx, boom(1.0, 72, 28, 1.6), e("stood") + .3); quack(e("stood") + .35, .6, 170, .4); flap(e("stood") + .1, .4, 8, .3); rattle(e("shaking"), .7, .06, 30); drip(e("shaking") + .3, .2); heart(e("shaking") + .1, .3); yelp(e("bunny") + .3, 1150, .05, .18, .2); shimmer(e("where") + .5, .9, .4, 24); ting(sfx, W(22, "mom") + .1, .14)
# 23-24: the jump
beamsnd(e("open") + .5, 1.4, .14); magic(e("open") + .55, .08, 300, 1500, .6); steps(sfx, e("jump") - .1, e("jump") + .15, .1, .6); whoosh(sfx, e("jump") + .3, .8); wind(e("jump"), 1.1, .3); yelp(e("jump") + .15, 480, .10, .7); roar(sfx, e("jump") + .4, .6, .5, 120, 60); bite(e("in") - .28 + .55 * 0 + .02, 1.1); suckin(e("in"), .5, .4)
place(sfx, boom(1.3, 90, 26, 2.6), e("door")); shimmer(e("door"), 1.6, .6, 50); wind(e("door"), 2.6, .3); yelp(e("door") + .15, 620, .12, .9); birds(e("land"), 1.2, .04)
# 25-27: the giants
bell(sfx, e("selling") + .2, .12); laughs(e("selling") + .2, .8, .07); whoosh(sfx, e("us") + .02, .4); purr(e("us"), 1.0, .3); yelp(e("us") + .3, 800, .05, .3); purr(e("them"), .9, .4); meow(e("them") + .1, .2, 240, .7)
birds(e("mom2"), 4.0, .035); shimmer(e("mom2") + .1, .8, .3, 18); clatter(sfx, e("bowl") + .05, 7, .1, .14)
for k in range(3): shh(e("brush") + .1 + k * .62, .42, .22, 900, 4500)
purr(e("brush"), 1.8, .2); crickets(e("honest") + .1, 1); shimmer(e("better") + .05, 1.0, .6, 40); ting(sfx, W(27, "better"), .16)
# 28-29: eat the shop
yelp(e("yell") + .3, 460, .12, .5); roar(sfx, e("hungry"), .8, .4, 120, 60)
for k in range(3): bite(e("hungry") + .12 + k * .39, .7)
quack(e("eat") + .2, .7, 120, .6); tummy(e("eat"), .7, .4); creak(sfx, e("eat") + .4, .2); rattle(e("eat") + .3, .7, .08, 30)
bite(e("gulp") + .24, 1.6); wood_crash(sfx, e("gulp") + .25, .6); place(sfx, sweep(300, 90, .28, .6), e("gulp") + .42); place(sfx, boom(.9, 60, 26, .8), e("gulp") + .55)
place(sfx, sweep(1700, 380, .85, .14), e("spit")); yelp(e("spit") + .02, 900, .16, .8, -.4); whoosh(sfx, e("spit") + .1, .7); creak(sfx, e("spit") + .2, .2); wind(e("spit"), .9, .3)
# 30-31: home
purr(e("looked"), 1.0, .16); yelp(e("light") + .3, 520, .05, .35, .3); beamsnd(e("light") + .1, .8, .06); whoosh(sfx, e("lift") + .2, .4); magic(e("home"), .09, 300, 1700, .8); cheer(sfx, e("home") + .1, .8, .12)
for k in range(5): whoosh(sfx, e("all") + .1 + k * .13, .3)
cheer(sfx, e("all") + .2, 1.8, .35); shimmer(e("all") + .3, 1.6, .6, 50); purr(e("all"), 1.6, .3); beamsnd(e("did"), .9, .08)
# 32-35: the end
cheer(sfx, e("now"), 1.6, .3); pop(e("now") + .1, .2); thump(e("now") + 1.0, .3); quack(e("big") + .2, .6, 150, .35, 2); flap(e("big"), 1.2, 5, .2); whoosh(sfx, e("sit") + .3, .4); place(sfx, boom(1.4, 80, 26, 1.8), e("sit") + .62); yelp(e("sit") + .60, 640, .14, .3); place(sfx, sweep(1100, 700, .35, .10), e("sit") + .95); quack(e("sit") + 1.0, .3, 170, .3)
snowstep(e("over"), e("andshop"), .285, .55); slither(e("amazing"), 1.0, .24); yelp(e("amazing") + .4, 380, .05, .4, .5); ting(sfx, W(33, "amazing"), .16); shimmer(W(33, "amazing"), .8, .3, 18)
place(sfx, boom(1.4, 80, 24, 2), e("andshop") + .34); wood_crash(sfx, e("andshop") + .34, .9); bell(sfx, e("andshop") + .5, .10); clatter(sfx, e("andshop") + .5, 12, .3, .2); rattle(e("andshop") + .7, .8, .06)
place(sfx, boom(1.1, 56, 24, 2), e("giants") + .05); place(sfx, boom(1.1, 56, 24, 2), e("giants") + .6); purr(e("giants"), 1.4, .35); meow(e("kitten") + .1, .26, 230, .8); whoosh(sfx, e("kitten") + .2, .4); creak(sfx, e("kitten") + .5, .2)
rattle(e("so"), 1.3, .05, 28); tick(e("so") + .3, .5); chain(e("so") + .28, .2, .16); shimmer(e("so") + .3, .6, .3, 16); purr(e("year"), .8, .5); blade(e("year") + .3, .28, .5); place(sfx, boom(1.0, 70, 26, .8), e("year") + .3)

voice = np.zeros(N, np.float32)
takes = {i: load(f"{FD}/voice/l{i}.wav") for i in lines}
for i, ln in lines.items():
    place(voice, takes[i], ln["from"])

gain = float(sys.argv[1]) if len(sys.argv) > 1 else 0.0
norm = lambda x, p: x / (np.abs(x).max() + 1e-9) * p
for name, x, pk in (("voice", voice, .9), ("music", music, .5), ("sfx", sfx, .8)):
    wavfile.write(f"{FD}/voice/stem_{name}.wav", SR, norm(x, pk).astype(np.float32))
subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-y", "-i", f"{FD}/voice/stem_music.wav", "-i", f"{FD}/voice/stem_voice.wav", "-i", f"{FD}/voice/stem_sfx.wav",
                "-filter_complex", "[1]asplit=3[v][vk][vs];[0][vk]sidechaincompress=threshold=0.04:ratio=6:attack=20:release=350[m];[2][vs]sidechaincompress=threshold=0.06:ratio=2.4:attack=8:release=160[sd];"
                f"[m]volume=0.68[mm];[sd]volume=0.9[s];[v]volume=1.25[vv];[mm][s][vv]amix=inputs=3:normalize=0,volume={gain}dB,alimiter=limit=0.89:level=false[o]",
                "-map", "[o]", "-ar", "48000", "-ac", "2", f"{FD}/audio.wav"], check=True)
out = subprocess.run(["ffmpeg", "-nostdin", "-i", f"{FD}/audio.wav", "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr
print("loudness", [l for l in out.splitlines() if "I:" in l][-1].strip())


