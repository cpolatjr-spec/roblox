"""Timeline + soundtrack for "In This Town, You Can Fish for ANYTHING".

Places the narration lines with pauses, writes timeline.js (line times, the start of every word, captions) and
renders the score + sound effects + voice mix to audio.wav.
Run: python3 films/fishing-rods/sound.py [master_gain_dB] [--timeline]   (aim for about -14.5 LUFS; it prints the loudness)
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
_PAUSE = {1: 0.12, 2: 0.25, 3: 0.65, 4: 0.40, 5: 0.95, 6: 0.70, 7: 0.60, 8: 0.50, 9: 0.30, 10: 0.20, 11: 0.55, 12: 0.60, 13: 0.15, 14: 0.25, 15: 0.50, 16: 0.35, 17: 0.80, 18: 0.45, 19: 0.40, 20: 0.25, 21: 0.45, 22: 1.45, 23: 0.40,
          24: 0.35, 25: 0.35, 26: 0.95, 27: 3.6, 28: 0.35, 29: 0.35, 30: 0.65, 31: 1.2, 32: 1.0, 33: 0.40, 34: 0.45, 35: 1.9, 36: 0.75, 37: 0.30, 38: 0.20, 39: 0.55, 40: 0.55, 41: 0.35, 42: 0.60, 43: 0.45, 44: 0.60, 45: 2.0}
SEQ = [("P", 0.05, 0)] + [("L", i, _PAUSE.get(i, 0.2)) for i in range(1, len(TXT) + 1)]

YE, GY, BL, PU, RE, PI_ = "#ffd23c", "#c8d4dc", "#5ab4ff", "#c07aff", "#ff4a3a", "#ff8ad0"      # one accent, and one colour per rank
COLORS = {1: {"anything": YE, "right": YE}, 2: {"better": YE, "costs": YE}, 3: {"lost": YE, "sock": YE, "teeth": YE}, 4: {"weather": BL, "eyebrows": YE, "cloud": BL}, 5: {"see": YE, "voice": YE, "moon": PU}, 6: {"island": YE, "luck": YE, "seagulls": YE},
          7: {"fisher": RE, "king": RE, "waves": YE}, 8: {"lures": YE, "umbrella": YE}, 9: {"shines": YE, "wiggles": YE, "hook": YE}, 10: {"fisher": RE, "king": RE}, 11: {"never": YE, "handwriting": YE}, 12: {"worst": YE, "luck": YE}, 13: {"umbrella": YE}, 14: {"red": RE, "wet": YE}, 15: {"same": YE},
          16: {"shines": YE, "wiggles": YE}, 17: {"back": YE, "line": BL}, 18: {"lure": YE}, 20: {"biggest": YE, "us": RE}, 21: {"carpet": RE}, 22: {"finn": YE}, 23: {"name": YE}, 24: {"bell": YE, "rods": YE}, 25: {"storm": BL, "eyebrows": YE}, 26: {"red": RE, "hook": RE, "harbor": YE},
          27: {"moon": PU}, 28: {"up": BL, "down": YE}, 29: {"winners": YE, "medal": YE, "lure": YE}, 30: {"me": YE}, 31: {"shined": YE, "wiggled": YE}, 32: {"ducked": YE}, 33: {"king": RE}, 34: {"hook": YE}, 35: {"luck": YE, "seagull": YE}, 36: {"sock": YE}, 37: {"lost": YE}, 38: {"nine": YE, "losing": YE}, 39: {"teeth": YE},
          40: {"big": YE}, 41: {"bakery": YE, "waves": YE}, 42: {"bad": YE, "luck": YE}, 43: {"umbrella": YE}, 44: {"queen": PI_}, 45: {"beautifully": PI_}}
RANKS = {3: "common", 4: "rare", 5: "epic", 6: "legendary", 7: "mythic", 19: "secret", 25: "rare", 27: "epic", 35: "legendary", 37: "common"}          # shown as the big rank word by story.js, not as a caption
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
            if key == RANKS.get(v) and not any(q.get("rank") and q["line"] == v for q in caps):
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

# ---------------- score: a sea shanty in 6/8 (squeeze box, nylon string, harp) for the harbor; brass and big drums for the fight; and the king's wave, three music box notes that never change ----------------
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
DD, GG, AA, BM, EM, FS = [38, 50, 57, 62, 66], [43, 55, 59, 62, 67], [45, 52, 57, 61, 64], [35, 47, 54, 59, 62], [40, 52, 55, 59, 64], [42, 54, 57, 61, 66]
FEAR, FEAR2 = [35, 41, 47, 50, 53], [36, 42, 48, 51, 54]
BIGD, BIGG, BIGA, BIGB = [38, 50, 57, 62, 66, 69, 74], [31, 43, 55, 62, 67, 71, 74], [33, 45, 57, 64, 69, 73, 76], [35, 47, 54, 59, 66, 71, 74]
SEC = [("0", BIGD, .16, 2600), ("1:you:1", GG, .09, 1900), ("2", BM, .08, 1600), ("2:costs", AA, .07, 1500), ("3", DD, .11, 2100), ("3:costs", GG, .07, 1700), ("3:he", AA, .08, 1800), ("4", BM, .13, 2200), ("4:costs", GG, .07, 1700), ("4:the:1", DD, .07, 1900), ("4:it:1", AA, .06, 1600),
       ("5", EM, .15, 2500), ("5:costs", BM, .06, 1500), ("5:my", EM, .12, 2400), ("5:we", AA, .05, 1200), ("6", BIGD, .17, 3200), ("6:costs", BM, .06, 1500), ("6:prince", GG, .10, 2500), ("6:except", AA, .05, 1400), ("7", BIGB, .19, 2800), ("7:whatever", FS, .12, 2000), ("7:nobody", BM, .08, 1100), ("7:he:1", FEAR, .05, 900),
       ("8", GG, .06, 1500), ("8:and", DD, .07, 1700), ("8:he", AA, .05, 1300), ("9", DD, .07, 1700), ("9:it", GG, .08, 2400), ("9:it:1", AA, .08, 2400), ("9:and", FEAR, .09, 1000), ("10", BIGG, .14, 3000), ("10:fisher", BM, .10, 1700), ("11", GG, .07, 1500), ("11:all", FEAR, .08, 900), ("12", BIGD, .13, 2700), ("12:with", AA, .06, 1500), ("12:that", BM, .09, 1000),
       ("13", GG, .09, 1700), ("14", BM, .07, 1100), ("14:it", FEAR, .07, 800), ("15", FS, .06, 1000), ("15:then", BM, .07, 900), ("15:exactly", FEAR, .10, 900), ("16", FEAR2, .10, 1100), ("17", BM, .09, 900), ("17:he", FEAR, .13, 1100), ("17:going", FEAR2, .13, 900), ("18", BM, .12, 900), ("18:he", FEAR, .16, 1300), ("19", BIGB, .23, 3600), ("20:and", FEAR2, .18, 1700),
       ("21", FEAR, .16, 1500), ("22", FEAR2, .16, 2200), ("22:he", GG, .09, 1500), ("22e+.15", BIGB, .18, 2600), ("22e+.95", BM, .06, 900), ("23", GG, .08, 1300), ("24", BIGB, .15, 2500), ("24:and", BIGD, .17, 3000), ("25", BIGB, .18, 3100), ("25:his", GG, .06, 1600), ("26", FEAR, .17, 2000), ("26:and", FEAR2, .19, 2200), ("27", BIGB, .17, 2900), ("27:and", EM, .14, 1900), ("27e+.4", BIGG, .19, 3300), ("27e+2.0", BIGA, .19, 3300),
       ("28", BM, .12, 1700), ("28:the:1", FEAR, .16, 1600), ("29", FEAR2, .10, 1100), ("29:so", GG, .09, 1800), ("29:and:1", AA, .10, 2000), ("30", BM, .07, 900), ("31", GG, .10, 2600), ("31:i:1", AA, .10, 2600), ("31e", FEAR, .13, 1500), ("32", FEAR2, .19, 2100), ("32:and", FEAR, .15, 1600), ("33", BIGB, .19, 3000), ("33:its", BM, .09, 1500), ("34", GG, .09, 1800), ("34:the", BIGD, .17, 3000),
       ("35", BIGD, .20, 3500), ("35:the", BIGG, .20, 3500), ("35:and", AA, .07, 1500), ("35e+.2", BIGB, .20, 3200), ("36", GG, .06, 1300), ("36:his", AA, .08, 1700), ("37", BIGD, .20, 3600), ("37:anything", BIGG, .19, 3400), ("38", BIGA, .16, 3000), ("38:they", DD, .08, 1900), ("38:he", AA, .05, 1400), ("39", GG, .08, 1900), ("40", BIGD, .14, 2900), ("40:it", AA, .07, 1700),
       ("41", DD, .08, 1900), ("41:he", GG, .07, 1700), ("41:business", AA, .09, 2100), ("42", GG, .08, 1900), ("42:but", BM, .07, 1600), ("43", BIGD, .13, 2700), ("44", BM, .07, 1200), ("44:a", GG, .10, 2300), ("45", FS, .07, 1200), ("45:beautifully", FEAR, .08, 900), ("45e+.95", FEAR2, .13, 1100)]
for i, (k, ns, amp, cu) in enumerate(SEC):
    t1 = at(SEC[i + 1][0]) if i + 1 < len(SEC) else DUR
    place(music, pad(ns, max(0.5, t1 - at(k)), amp, cu, .25), at(k))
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
# arpeggios in 6/8: nylon string (u), harp (h), music box (g)
QD, QG, QA, QB, QE = [50, 57, 62, 66, 62, 57], [55, 59, 62, 67, 62, 59], [57, 61, 64, 69, 64, 61], [47, 54, 59, 62, 59, 54], [52, 55, 59, 64, 59, 55]
hi = lambda p: [m + 12 for m in p]
FQ = [59, 62, 65, 68, 65, 62]
S6 = .165                                                                                    # one eighth of the shanty
for a0, a1, arp, step, g, v in (("0", "1:you:1", hi(QD), .11, .10, "h"), ("1:you:1", "2", QG, S6, .11, "u"), ("2", "2:costs", QB, S6, .10, "u"), ("2:costs", "2e", QA, S6, .09, "u"), ("3", "3:costs", QD, S6, .12, "u"), ("3:costs", "3:he", QG, S6, .10, "u"), ("3:he", "3e", QA, S6, .11, "u"),
                                ("4", "4:costs", hi(QB), .11, .10, "h"), ("4:costs", "4:the:1", QG, S6, .10, "u"), ("4:the:1", "4e", QD, S6, .11, "u"), ("5", "5:costs", hi(QE), .11, .11, "h"), ("5:costs", "5:my", QB, S6 * 1.5, .08, "u"), ("5:my", "5:we", hi(QE), .13, .10, "h"),
                                ("6", "6:costs", hi(QD), .09, .11, "h"), ("6:costs", "6:prince", QB, S6, .09, "u"), ("6:prince", "6:except", hi(QG), .11, .10, "h"), ("7", "7:whatever", hi(QB), .083, .12, "h"), ("7:whatever", "7:nobody", hi(FQ), .11, .08, "h"),
                                ("8", "8:he", QG, S6, .11, "u"), ("9", "9:it", QD, S6, .11, "u"), ("9:it", "9:it:1", hi(QG), .11, .06, "g"), ("9:it:1", "9:and", hi(QA), .083, .06, "g"), ("10", "10:fisher", hi(QG), .10, .11, "h"), ("10:fisher", "10e", QB, S6, .10, "u"),
                                ("11", "11:all", QG, S6 * 1.5, .08, "u"), ("12", "12:with", hi(QD), .10, .10, "h"), ("12:with", "12:that", QA, S6, .09, "u"), ("13", "13e", QG, S6 * 1.2, .10, "u"), ("14", "14:it", hi(QB), .28, .06, "g"),
                                ("16", "16e", hi(FQ), .16, .05, "g"), ("17", "17:he", hi(QB), .30, .045, "g"), ("21", "22", FQ, .11, .08, "h"), ("22", "22:he", FQ, .083, .10, "h"), ("23", "23e", hi(QG), .25, .07, "h"),
                                ("24", "24:and", QB, .10, .11, "h"), ("24:and", "25", hi(QD), .10, .11, "h"), ("25", "25:his", hi(QB), .083, .12, "h"), ("25:his", "25e", QG, S6, .11, "u"), ("26", "27", FQ, .083, .11, "h"), ("27", "27:and", hi(QB), .083, .12, "h"), ("27:and", "27e+.4", hi(QE), .10, .10, "h"), ("27e+.4", "28", hi(QG), .083, .12, "h"),
                                ("29:so", "29:and:1", hi(QG), .16, .06, "g"), ("29:and:1", "29e", hi(QA), .12, .07, "g"), ("31", "31:i:1", hi(QG), .11, .08, "g"), ("31:i:1", "31e", hi(QA), .083, .08, "g"), ("32", "32e", FQ, .075, .12, "h"), ("33", "33:its", hi(QB), .083, .11, "h"), ("34:the", "35", hi(QD), .10, .11, "h"),
                                ("35", "35:and", hi(QD), .083, .13, "h"), ("35:and", "35:a", QA, S6, .10, "u"), ("37", "37:anything", hi(QD), .083, .13, "h"), ("37:anything", "38", hi(QG), .083, .12, "h"), ("38", "38:they", hi(QA), .10, .11, "h"), ("38:they", "38:he", QD, S6, .11, "u"), ("39", "39e", QG, S6, .11, "u"), ("40", "40:it", hi(QD), .10, .11, "h"),
                                ("41", "41:he", QD, S6, .12, "u"), ("41:he", "41:business", QG, S6, .10, "u"), ("41:business", "41e", QA, S6, .11, "u"), ("42", "42:but", QG, S6, .11, "u"), ("42:but", "42e", QB, S6, .10, "u"), ("43", "43e", hi(QD), .13, .10, "h"), ("44", "44:a", hi(QB), .25, .06, "h"), ("44:a", "44e", hi(QG), .11, .08, "h")):
    tt0, k = at(a0), 0
    while tt0 < at(a1) - .05:
        m = arp[k % len(arp)]; gg = g * (1 if k % 3 == 0 else .66); place(music, uke(m, gg) if v == "u" else harp(note(m), gg) if v == "h" else glock(m, gg), tt0); k += 1; tt0 += step
# the harbor band: oom-pa-pa, the squeeze box on the second and third eighth
for a0, a1, ch in (("1:you:1", "2", [67, 71, 74]), ("3", "3:costs", [66, 69, 74]), ("3:costs", "3:he", [67, 71, 74]), ("3:he", "3e", [64, 69, 73]), ("4:costs", "4:the:1", [67, 71, 74]), ("4:the:1", "4e", [66, 69, 74]), ("6:prince", "6:except", [67, 71, 74]), ("8", "8:and", [67, 71, 74]), ("8:and", "8:he", [66, 69, 74]), ("9", "9:it", [66, 69, 74]),
                   ("10", "10:fisher", [67, 71, 74]), ("12", "12:with", [66, 69, 74]), ("25:his", "25e", [67, 71, 74]), ("35", "35:and", [66, 69, 74]), ("38:they", "38:he", [66, 69, 74]), ("39", "39e", [67, 71, 74]), ("40", "40:it", [66, 69, 74]), ("41", "41:he", [66, 69, 74]), ("41:he", "41:business", [67, 71, 74]), ("41:business", "41e", [64, 69, 73]), ("42", "42:but", [67, 71, 74]), ("43", "43e", [66, 69, 74])):
    x = at(a0) + S6
    while x < at(a1) - .1:
        for d in (0, S6):
            for m in ch: place(music, box(m, S6 * .7, .032), x + d)
        x += 3 * S6
# the shanty tune (Finn's), and the king's wave: three notes, always exactly the same
SH = [(69, 1), (74, 2), (76, 1), (78, 2), (76, 1), (74, 2), (71, 1), (69, 3)]
SH2 = [(71, 1), (74, 2), (74, 1), (76, 2), (78, 1), (81, 2), (78, 1), (74, 3)]
sh = lambda s, st=S6, k=0: [(m + k, l * st) for m, l in s]
WAVE = [(81, .24), (78, .24), (81, .55)]
for a0, seq, g, v in (("1:you:1", sh(SH[:5]), .05, "f"), ("3", sh(SH[:5]), .05, "f"), ("3:he", sh(SH2[:4]), .05, "f"), ("4:the:1", sh(SH2), .045, "f"), ("5:my", sh(SH[4:], .2), .045, "f"), ("6:prince", sh(SH[:5], S6, 12), .05, "b"), ("8", sh(SH), .055, "f"), ("9:it", sh(SH[:4], .13, 12), .05, "b"), ("9:it:1", sh(SH2[:5], .11, 12), .05, "b"),
                      ("10", sh(SH2), .055, "f"), ("12", sh(SH), .05, "f"), ("13", sh(SH[:5], .2), .05, "f"), ("23", sh(SH, .24), .06, "f"), ("25:his", sh(SH[4:]), .05, "f"), ("29:so", sh(SH, .2), .055, "f"), ("31", sh(SH[:4], .13, 12), .06, "b"), ("31:i:1", sh(SH2[:5], .11, 12), .06, "b"), ("34", sh(SH[4:]), .05, "f"),
                      ("35:and", sh(SH[4:]), .05, "f"), ("36", sh(SH[:5], .22), .055, "f"), ("38:they", sh(SH2), .055, "f"), ("39", sh(SH[4:]), .055, "f"), ("40", sh(SH), .055, "f"), ("41", sh(SH2), .055, "f"), ("41:business", sh(SH[:5]), .05, "f"), ("42", sh(SH), .055, "f"), ("43", sh(SH2, .2), .06, "f"), ("44:a", sh(SH[:5], .13, 12), .05, "b"),
                      *((k, WAVE, .085, "b") for k in ("7:he:1", "15:waved", "15:waved:1", "15:exactly", "16:shines", "16:wiggles", "41:waves", "45:waves", "45:beautifully", "45e+.15")), ("18:he", [(m - 12, l * 1.7) for m, l in WAVE], .10, "b"), ("26", [(m - 24, l * 1.4) for m, l in WAVE], .12, "b"), ("45e+1.0", [(m - 12, l * 1.6) for m, l in WAVE], .09, "b")):
    x = at(a0)
    for m, ln in seq: place(music, flute(m, ln + .12, g) if v == "f" else glock(m, g), x); x += ln
for a0, seq, g in (("0", [(50, .22), (57, .22), (62, .7)], .15), ("3", [(50, .2), (57, .45)], .09), ("4", [(47, .2), (54, .2), (59, .6)], .13), ("5", [(52, .25), (59, .25), (64, .7)], .13), ("6", [(50, .17), (54, .17), (57, .17), (62, .33), (66, .9)], .16), ("7", [(47, .35), (53, .35), (59, .9)], .17), ("10:fisher", [(47, .3), (54, .6)], .10),
                   ("18:he", [(35, .5), (41, .5), (47, .9)], .15), ("19", [(47, .30), (53, .30), (59, .30), (65, 1.1)], .20), ("22e+.15", [(47, .2), (41, .8)], .18), ("24", [(47, .33), (54, .33), (59, .6)], .13), ("24:and", sh(SH[:5], S6, -12), .15), ("25", [(47, .17), (54, .17), (59, .6)], .15), ("25:storm", [(62, .17), (66, .17), (71, .7)], .15),
                   ("26:and", [(48, .3), (42, .3), (36, 1.0)], .16), ("27", sh(SH[:5], S6, -12), .14), ("27:and", [(52, .3), (55, .3), (59, .5)], .13), ("27e+.4", sh(SH, .17, -12), .17), ("28:the:1", [(47, .4), (41, .8)], .15), ("32", [(48, .22), (51, .22), (54, .22), (57, .22), (60, .5)], .16), ("33", [(59, .15), (62, .15), (66, .6)], .16), ("34:the", [(62, .2), (66, .2), (69, .6)], .15),
                   ("35", sh(SH, S6, -12), .17), ("35e+.2", [(43, .3), (50, .3), (55, .3), (62, .8)], .16), ("37", sh(SH, .17, -12), .17), ("37e", sh(SH2, .17, -12), .16), ("40", [(62, .2), (66, .2), (69, .5)], .11), ("43", [(50, .33), (57, .33), (62, .8)], .10), ("45e+1.0", [(35, .5), (41, .9)], .10)):
    x = at(a0)
    for m, ln in seq: place(music, horn(m, ln + .25, g), x); place(music, horn(m - 12, ln + .25, g * .6), x); x += ln
for ns, a, b, g in (([57, 62, 66, 69], "6", "6:costs", .7), ([47, 54, 59, 62], "7", "7:nobody", .8), ([47, 53, 59], "15:exactly", "16e", .35), ([47, 50, 53], "17:he", "17e", .5), ([47, 50, 53, 59], "18:he", "19", .7), ([47, 53, 59, 65], "19", "21", 1.0), ([48, 54, 60], "21", "22:he", .6), ([55, 59, 62], "23", "24", .5), ([59, 62, 66, 71], "25", "25:his", .7), ([47, 53, 59], "26", "27", .8),
                    ([59, 62, 66, 71], "27:and", "28", 1.0), ([47, 53, 59], "28:the:1", "29", .7), ([55, 59, 62], "29:so", "30", .4), ([48, 54, 60], "32", "33", .9), ([57, 62, 66], "35", "35:and", .8), ([55, 62, 67], "35e+.2", "36", .8), ([62, 66, 69, 74], "37", "38:they", .9), ([57, 62, 66], "43", "43e", .4), ([47, 53, 59], "45:beautifully", None, .5)):
    choir(ns, at(a), at(b) - at(a), g * .28)
# the low string: eighth notes under the fights
R1, R2, R3 = [35, 35, 47, 35, 38, 35, 40, 42], [31, 31, 43, 31, 38, 31], [38, 38, 50, 38, 45, 38]
for a0, a1, seq, step, g in (("7", "7:nobody", R1, .19, .11), ("19", "20:and", [35, 35, 41, 35], .19, .13), ("21", "22:he", [35, 41, 35, 36], .165, .13), ("24", "24:and", R1, .165, .13), ("24:and", "25", R3, .165, .13), ("25", "25:his", R1, .165, .16), ("26", "27", [35, 35, 41, 35, 36, 36, 42, 36], .165, .15), ("27", "27:and", R1, .165, .15), ("27:and", "27e+.4", [40, 40, 47, 40], .165, .14), ("27e+.4", "28", R2, .165, .16),
                             ("28:the:1", "28e", [35, 41], .165, .12), ("31e", "32", [35, 35, 36, 36], .11, .13), ("32", "32e", [35, 36, 38, 41, 42, 44], .11, .16), ("33", "33:its", R1, .165, .15), ("35", "35:and", R3, .165, .17), ("35e+.2", "35e+1.7", R2, .165, .15), ("37", "38", R3, .165, .16)):
    tt0, k = at(a0), 0
    while tt0 < at(a1) - .05: place(music, low(seq[k % len(seq)], g, step * .9), tt0); k += 1; tt0 += step
# the beat in 6/8 (one letter = one eighth): K = low drum, c = wooden clop, b = brush, T = big drum
for t0, t1, st, g, pat in (("0", "1:you:1", .165, .44, "T.KTKK"), ("1:you:1", "2", S6, .28, "Kbbcbb"), ("2", "2e", S6, .24, "K..c.."), ("3", "3e", S6, .30, "Kbbcbb"), ("4", "4:costs", S6, .38, "T..T.K"), ("4:costs", "4e", S6, .28, "Kbbcbb"), ("5", "5:costs", S6, .42, "T.KT.K"), ("5:my", "5:we", S6, .34, "T..K.K"), ("6", "6:costs", S6, .46, "T.KT.K"), ("6:prince", "6:except", S6, .28, "Kbbcbb"),
                           ("7", "7:nobody", .19, .48, "T.KT.K"), ("8", "8:he", S6, .24, "Kbbcbb"), ("9", "9:it", S6, .22, "K.bc.b"), ("9:it", "9:and", .11, .22, "KbbcbbKbc"), ("10", "10:fisher", S6, .36, "TbKcbK"), ("10:fisher", "10e", S6, .28, "K..c.."), ("11", "11:all", S6 * 1.5, .20, "K.bc.b"), ("12", "12:with", S6, .34, "TbKcbK"), ("13", "13e", S6 * 1.2, .24, "K..c.."), ("18:he", "19", .5, .44, "T"),
                           ("19", "20:and", .19, .52, "T.KT.K"), ("20:and", "21", .38, .44, "T"), ("21", "22:he", .165, .42, "TKKTKK"), ("24", "24:and", .165, .38, "T.KTKK"), ("24:and", "25", .165, .46, "TbKTKK"), ("25", "25:his", .165, .52, "TKKTKT"), ("25:his", "25e", S6, .28, "Kbbcbb"), ("26", "27", .165, .52, "TKKTKK"), ("27", "27:and", .165, .48, "TKKTKK"), ("27:and", "27e+.4", .165, .44, "T.KT.K"), ("27e+.4", "28", .165, .56, "TKKTKT"),
                           ("28:the:1", "28e", .33, .46, "T"), ("29:so", "29e", .22, .22, "K..c.."), ("31", "31:i:1", .165, .26, "Kbbcbb"), ("31:i:1", "31e", .11, .28, "KbbcbbKbc"), ("31e", "32", .165, .40, "K"), ("32", "32e", .11, .52, "TKTKTK"), ("33", "33:its", .165, .50, "TKKTKK"), ("35", "35:and", .165, .54, "TbKTKK"), ("35:and", "35:a", S6, .26, "Kbbcbb"), ("35e+.2", "35e+1.7", .165, .50, "T.KTKK"),
                           ("37", "38", .165, .54, "TbKTKK"), ("38", "38:they", .165, .44, "T.KTKK"), ("38:they", "38:he", S6, .30, "Kbbcbb"), ("39", "39e", S6, .28, "Kbbcbb"), ("40", "40:it", S6, .36, "TbKcbK"), ("41", "41e", S6, .30, "Kbbcbb"), ("42", "42e", S6, .28, "Kbbcbb"), ("43", "43e", S6, .30, "K.bc.b"), ("44:a", "44e", S6, .28, "K.bc.b")):
    tt0, k = at(t0), 0
    while tt0 < at(t1) - .08:
        c = pat[k % len(pat)]; h = rng.uniform(.85, 1.05)
        if c == "K": kick(tt0, g * h)
        elif c == "T": taiko(tt0, g * h)
        elif c == "c": clop(tt0, g * .6 * h)
        elif c == "b": brush(tt0, g * .4 * h)
        k += 1; tt0 += st
RISE = [(at(k) - ln, at(k)) for k, ln in (("4", .3), ("5", .3), ("6", .5), ("7", .5), ("10", .2), ("19", .4), ("22e+.15", .3), ("25", .3), ("26:and", .3), ("27", .3), ("27e+.4", .5), ("30", .4), ("32", .4), ("33", .25), ("35", .35), ("37", .4), ("38", .25), ("44:a", .4))]
for t0, t1 in RISE:
    n = int(max(.2, t1 - t0) * SR); tt = np.linspace(0, 1, n)
    place(music, (lp(rng.standard_normal(n), 3500) * tt ** 3 * .08 + np.sin(2 * np.pi * np.cumsum(180 + 620 * tt ** 2) / SR) * tt ** 2 * .04).astype(np.float32), t0)
_tt = np.arange(N) / SR
# (from, to, level): the holes for the jokes, the dark and the big hits
_hole = [("3e-.02", "4-.05", .12), ("4:it:1+.3", "4e", .6), ("5:we-.05", "6-.35", .10), ("6e-.75", "6e+.3", .15), ("8:he-.02", "8e+.35", .12), ("11:all", "11e+.4", .5), ("12:with-.03", "12:that", .55), ("14:it-.05", "15", .35), ("17:he-.1", "17:he+.02", .05), ("18:he-.12", "18:he", .0), ("18e+.15", "19-.02", .0), ("22:he-.05", "22e+.12", .55), ("22e+.95", "23", .25), ("25:his-.04", "25:his+.05", .1), ("25e", "26-.03", .15),
         ("27e+.1", "27e+.38", .2), ("29e+.02", "30-.02", .10), ("30-.02", "31-.1", .30), ("32:and-.02", "33-.02", .10), ("33:its", "33:king", .6), ("34:and", "34:the", .7), ("35:a+.2", "35e+.15", .08), ("36", "36:his", .5), ("36e+.05", "37-.02", .05), ("38:he+.02", "38e+.45", .15), ("40:it+.2", "40e+.35", .3), ("42:but+.7", "42e+.3", .4), ("44", "44:a-.05", .55), ("44:a-.05", "44:a", .05), ("45:beautifully", "45e+.6", .7)]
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
A2 = L1(22); BITE = A2 + .18                                                                # the prince is swallowed
PULL = e("27:and"); FLOP = L1(35) + .15
for a, b, g in (("0", "11", .05), ("11", "16", .045), ("23", "27:and", .05), ("40", None, .05)): sea(e(a), e(b), g)
# 1. the hook
bigsplash(.02, .7); roar(sfx, .05, 1.1, .45, 190, 90); tight(.0, 1.3, .06, 380); reelsnd(0, 1.2, .14, 34, 20); splash(sfx, .7, .4); horngull(1.2, 1, .05); shimmer(e("1:you:1") + .1, 1.4, .5, 34); ding(e("1:right"), .14)
for k in range(3): thump(e("2") + .05 + k * .12, .3)
magic(e("2:better") - .1, .07, 400, 1700, .5); coin(e("2:costs"), .25); boing(e("2:you") + .1, .07, 210)
# 2. the ranks
thump(e("3") + .02, .8); cast(e("3") + .16, .45); plop(e("3") + .68, .35); reelsnd(e("3:anything"), .9, .14, 18, 34); splash(sfx, e("3:anything") + .08, .5); clatter(sfx, e("3:lost") - .1, 12, .3, .18); pop(e("3:sock") - .05, .16); boing(e("3:sock") + .05, .10, 260)
crickets(e("3:for"), 1); cast(e("3:he") + .05, .3); splash(sfx, e("3:he") + .06, .55); shimmer(e("3:teeth:1") - .1, .7, .4, 18)
for k in range(5): tok(e("3:just") + .10 + k * .15, .26, 1500 - 120 * (k % 2))
thunder(e("4") + .02, .6); cast(e("4") + .2, .5); whoosh(sfx, e("4:weather") - .1, .5); wind(e("4:weather"), .9, .2); place(sfx, sweep(320, 720, .4, .07), e("4:weather") + .02); zap(sfx, e("4:costs") + .45, .16); pop(e("4:costs") + .54, .22); shimmer(e("4:costs") + .55, .5, .25, 12); boing(e("4:eyebrows") + .35, .08, 180)
reelsnd(e("4:the:1") + .05, .8, .12, 20, 30); creak(sfx, e("4:cloud") - .1, .06); rain(e("4:for") + .3, 1.2, .16); boing(e("4:shade"), .06, 220); rain(e("4:it:1"), 1.6, .18); steps(sfx, e("4:it:1"), e("4e") + .3, .30, .25); giggle(e("4:follows"), .7, 560, .05, 8); thunder(e("4e") - .05, .22)
thump(e("5") + .02, .9); cast(e("5") + .18, .6); place(sfx, sweep(260, 1500, .9, .10), e("5:anything")); ting(sfx, e("5:anything") + .84, .3); shimmer(e("5:see"), .8, .4, 24)
mumble(e("5:costs") + .02, .55, .06, 330); place(sfx, sweep(700, 180, .5, .09), e("5:voice") - .1); breath(e("5:voice") + .4, .6, .12)
tight(e("5:my"), 1.1, .07, 260); rumble(sfx, e("5:moon") - .3, 1.2, .8, 34); bighit(e("5:moon") - .02, 1.0); crowd(sfx, e("5:moon") + .1, .7, .14); crickets(e("5:we") + .1, 3); breath(e("5:questions"), .5, .1); place(sfx, sweep(420, 260, .3, .06), e("5e") + .1)
bighit(e("6") + .05, 1.2); shimmer(e("6"), 1.6, .8, 60); templebell(e("6") + .05, .22); rumble(sfx, e("6:it"), 1.3, .9, 36); tight(e("6:it"), 1.1, .07, 220); bigsplash(e("6:island") - .15, .6); horngull(e("6:island") + .2, 1, .04)
thump(e("6:luck") + .02, .4); place(sfx, sweep(900, 260, .6, .09), e("6:luck")); ting(sfx, e("6:prince") + .38, .3); cheer(sfx, e("6:everybody"), 1.3, .4); horngull(e("6:except") - .1, 2, .13); drop(e("6:seagulls") + .02, e("6e") + .12, .10)
suckin(e("7") - .45, .44, .4); bighit(e("7") + .05, 1.9); rumble(sfx, e("7"), 1.4, .8, 36); shimmer(e("7") + .5, 1.0, .5, 34)
for k in range(9): plop(e("7:whatever") + .05 + k * .19, .30)
splash(sfx, e("7:swims"), .5); bubbles(sfx, e("7:whatever"), 2.0, 30, .06); wind(e("7:only"), 1.6, .10); breath(e("7:pay") + .2, .5, .10); creak(sfx, e("7:he:1") + .02, .05); creak(sfx, e("7:he:1") + .5, .05)
# 3. my job
boing(e("8") + .4, .06, 220); steps(sfx, e("8:i:1"), e("8:i:1") + .5, .12, .1); shimmer(e("8:lures"), .7, .35, 18); clink(e("8:lures") + .1, .10); whoosh(sfx, e("8:umbrella") - .15, .4); flap(e("8:umbrella") - .1, .3, 12, .2); ting(sfx, e("8:princes") - .2, .2); horngull(e("8:he") - .5, 1, .11); drop(e("8:he") + .10, e("8:he") + .42, .10); crickets(e("8:umbrella:1") + .4, 1)
scribble(e("9") + .1, 4, .12); ding(e("9:three"), .16); shimmer(e("9:shines") - .05, .7, .6, 30); ting(sfx, e("9:shines"), .28); under(e("9:it:1"), .8, .22)
for k in range(4): boing(e("9:wiggles") - .05 + k * .16, .06, 300 + 60 * (k % 2))
whoosh(sfx, e("9:and") + .2, .3); clink(e("9:hook"), .20, 2600); blade(e("9:hook"), .08, .5)
# 4. dinner with the king
bigsplash(e("10") + .02, .5); cheer(sfx, e("10"), 2.6, .42)
for k in range(5): pop(e("10") + .12 * k + .05, .12); shimmer(e("10") + .12 * k, .5, .25, 8)
templebell(e("10:king") - .05, .24); clatter(sfx, e("10:dinner"), 4, .2, .14); wind(e("11"), 1.3, .12); steps(sfx, e("11"), e("11:they"), .34, .28)
for k in range(4): thump(e("11:postcards") - .1 + k * .16, .25)
scribble(e("11:handwriting") - .15, 6, .18); heart(e("11e") + .1, .35)
bigsplash(e("12") + .05, .5); cheer(sfx, e("12:won") - .1, 1.0, .4); horngull(e("12:with"), 1, .13); drop(e("12:worst") - .1, e("12:luck") - .05, .10); crickets(e("12:that") + .1, 1); heart(e("12:something"), .3)
steps(sfx, e("13"), e("14"), .30, .35); creak(sfx, e("13:dinner"), .10); flap(e("13:umbrella") - .1, .3, 12, .16)
for k in range(5): splash(sfx, e("14:carpet") - .2 + k * .30, .16, .3); drip(e("14:carpet") - .05 + k * .30, .16)
squish = lambda t0, g=.3: (place(sfx, lp(rng.standard_normal(int(.18 * SR)), 900) * np.hanning(int(.18 * SR)) * g * 2, t0), drip(t0 + .08, g * .5))
squish(e("14:wet") - .05); squish(e("14:wet") + .32, .24)
for k in ("15:waved", "15:waved:1", "15:exactly", "15:same"): creak(sfx, e(k), .09); creak(sfx, e(k) + .3, .07)
heart(e("15:same") + .2, .45); shimmer(e("16"), .8, .45, 24); ting(sfx, e("16:shines"), .24)
for k in range(4): boing(e("16:wiggles") - .05 + k * .16, .055, 190 + 40 * (k % 2)); creak(sfx, e("16:wiggles") + k * .16, .06)
heart(e("16e") + .05, .5); steps(sfx, e("17") + .05, e("17:him"), .26, .22); suckin(e("17:he") - .4, .38, .25); bighit(e("17:he") + .02, 1.0); wind(e("17:he") + .1, 1.0, .24); tight(e("17:line") - .1, 1.0, .05, 200); under(e("17:going"), 1.7, .3); heart(e("17:water"), .5); rumble(sfx, e("17:down"), 1.6, .5, 30)
drip(e("18") + .3, .2); drip(e("18:fishing"), .2); heart(e("18:fishing") + .1, .6); bighit(e("18:he") + .05, 1.4); under(e("18:he"), 1.5, .3); growl(e("18:he") + .3, 1.2, .5, 40); rumble(sfx, e("18:lure"), 1.2, .7, 26)
# 5. the biggest rod in the world
bighit(e("19") + .04, 2.4); monster(e("19") + .05, 1.7, 1.0); bigsplash(e("19") + .05, 1.0); shatter(sfx, e("19") + .08, .3); rumble(sfx, e("19"), 2.0, 1.1, 30); bigsplash(e("20") + .3, .7); splash(sfx, e("20:world"), .5, 2.0); growl(e("20:and"), 1.2, .55, 42); wind(e("20:and"), 1.4, .28); heart(e("20:us"), .7)
slither(e("21"), 1.7, .5); squish(e("21") + .2, .4); squish(e("21:carpet"), .4); rumble(sfx, e("21"), 1.6, .6, 34); wood_crash(sfx, e("21:carpet") - .1, .35); yelp(e("21e"), .3, .08, 820)
wind(e("22"), 1.0, .2); whoosh(sfx, e("22:pushed") - .05, 1.0); thump(e("22:pushed") + .1, 1.1); thump(e("22:it") + .15, .7); heart(e("22:run") - .3, .4); shimmer(e("22:finn"), .5, .25, 12)
suckin(A2 - .2, .34, .4); snap_(BITE, 1.3); bigsplash(BITE + .05, 1.0); rumble(sfx, BITE, .9, .8, 30); clang(sfx, A2 + 1.05, .22); clatter(sfx, A2 + 1.05, 8, .12, .2); thump(A2 + 1.12, .4); heart(e("23") + .3, .4); drip(e("23:name") + .1, .16)
steps(sfx, e("24"), e("24:i:1"), .14, .4)
for k in range(5): bigbell(e("24:rang") + .02 + k * .42, .55 - .05 * k, 1.5, 2.6)
crowd(sfx, e("24:town") - .2, 1.6, .3); steps(sfx, e("24:town"), e("24e"), .09, .3); cheer(sfx, e("24:rods") - .1, .9, .5)
for k in range(5): blade(e("24:rods") - .05 + k * .07, .10, .4)
# 6. everything at once
cast(e("25") + .72, .7); thunder(e("25") + .1, .8); wind(e("25"), 2.6, .34); rain(e("25:storm") - .5, 2.2, .3); whoosh(sfx, e("25:storm") - .05, 1.2); thunder(e("25:storm") + .16, 1.5); thunder(e("25:storm") + .62, 1.3); monster(e("25:storm") + .2, 1.1, .7)
for k in range(5): zap(sfx, e("25:storm") + .1 + k * .19, .14)
zap(sfx, e("25:his") + .86, .16); pop(e("25:his") + .93, .24); shimmer(e("25:his") + .94, .5, .25, 12); boing(e("25:back") + .1, .10, 170); rain(e("25:his"), 1.6, .10)
place(sfx, sweep(300, 900, .5, .10), e("26:threw") - .1); whoosh(sfx, e("26:hook") - .1, 1.1); snap_(e("26:and") - .02 + .16, 1.2); wood_crash(sfx, e("26:and") + .16, 1.0); clatter(sfx, e("26:and") + .2, 40, .5, .35); swirl(sfx, e("26:caught"), 2.4, .7); wood_crash(sfx, e("26:whole"), .8); wood_crash(sfx, e("26:harbor") + .2, .7); scream(e("26:harbor") - .1, 1.2, .3); monster(e("26:harbor") + .3, 1.2, .6); rumble(sfx, e("26:and"), 2.6, .8, 32); creak(sfx, e("26e") + .1, .16); creak(sfx, e("26e") + .5, .14)
cast(e("27") + .6, .7); place(sfx, sweep(260, 1600, .6, .14), e("27:caught") - .1); ting(sfx, e("27:caught") + .54, .4); bighit(e("27:caught") + .54, 1.2)
tight(PULL, 2.3, .13, 200); reelsnd(PULL, 2.3, .20, 22, 44); rumble(sfx, PULL + .8, 3.8, 1.2, 28); templebell(PULL + 1.1, .4); wind(PULL + 1.0, 3.6, .4); splash(sfx, PULL + 1.4, .8, 3.0); swirl(sfx, PULL + 1.9, 2.9, .9); splash(sfx, PULL + 2.4, .8, 3.0); shimmer(PULL + 1.1, 2.4, .7, 70); cheer(sfx, PULL + 1.3, 1.4, .3)
# 7. the last lure
place(sfx, sweep(200, 1300, .8, .14), e("28:up") - .5); splash(sfx, e("28"), .7, 1.6); whoosh(sfx, e("28:fish") - .15, .8); stomp(e("28:stayed") + .02, 2.2); bighit(e("28:the:1") + .42, 1.8); rumble(sfx, e("28:stayed"), 1.4, 1.0, 26); clatter(sfx, e("28:stayed") + .1, 20, .3, .2)
for k in range(5): plop(e("28:down") + k * .13, .16)
monster(e("29") + .3, 1.2, .9); growl(e("29:hungry"), .8, .5, 40); ting(sfx, e("29:winners") - .1, .32); shimmer(e("29:winners") - .1, .8, .4, 20); clink(e("29:so") + .48, .2, 1500); thump(e("29:medal"), .3); scribble(e("29:made"), 3, .14); clink(e("29:last"), .22, 2300); ting(sfx, e("29:lure"), .28); shimmer(e("29:lure"), .8, .4, 22)
heart(e("30") - .3, .6); steps(sfx, e("30") + .05, e("31") - .1, .30, .4); heart(e("30") + .35, .6); heart(e("30") + .95, .6); breath(e("30") + .2, .6, .12)
magic(e("31:shined") - .1, .10, 500, 2200, .6); ting(sfx, e("31:shined"), .4); shimmer(e("31:shined"), 1.0, .8, 44)
for k in range(6): boing(e("31:wiggled") - .1 + k * .14, .08, 280 + 70 * (k % 2)); clink(e("31:wiggled") - .05 + k * .14, .06, 2400)
creak(sfx, e("31e") + .1, .2); growl(e("31e") + .15, .9, .45, 46)
monster(e("32"), 2.0, 1.1); rumble(sfx, e("32"), 2.0, 1.2, 34)
for k in range(8): stomp(e("32") + .1 + k * .2, .6 + .08 * k)
wind(e("32"), 2.0, .4); whoosh(sfx, e("32:ducked") - .05, 1.3); thump(e("32:ducked") + .1, .5); whoosh(sfx, e("32e") + .2, 1.2)
snap_(e("33") + .13, 2.2); stomp(e("33") + .14, 1.6); rumble(sfx, e("33") + .1, 1.0, 1.0, 30); boing(e("33:king") - .05, .13, 130); creak(sfx, e("33:king") + .15, .14); creak(sfx, e("33:king") + .45, .12)
shimmer(e("34") + .1, .9, .5, 24); clink(e("34:never"), .2, 1700); place(sfx, sweep(500, 1500, .3, .12), e("34:the") - .1); snap_(e("34:hook") + .02, 1.0); tight(e("34:hook") + .1, .7, .12, 340); ting(sfx, e("34:hook") + .05, .3)
# 8. the whole town pulls
cheer(sfx, e("35"), 3.0, .5); tight(e("35"), 1.2, .10, 200); tight(e("35:pulled") - .3, 1.3, .12, 240); steps(sfx, e("35"), e("35:and"), .22, .6); stone(e("35:the"), 1.4, .7); monster(e("35:pulled"), 1.0, .6); creak(sfx, e("35:the"), .2); magic(e("35:luck") - .1, .08, 900, 300, .8); shimmer(e("35:luck"), .7, .35, 20)
horngull(e("35:a") + .05, 1, .13); drop(e("35:me") - .05, e("35:right") + .1, .12); crickets(e("35:away") + .05, 1)
tight(FLOP - .3, .6, .14, 300); reelsnd(FLOP - .2, .8, .2, 30, 50); monster(FLOP, 1.0, .9); whoosh(sfx, FLOP + .6, 1.4); stomp(L1(35) + 1.18, 2.6); bighit(L1(35) + 1.18, 2.4); clatter(sfx, L1(35) + 1.2, 30, .4, .35); rumble(sfx, L1(35) + 1.18, 1.2, 1.2, 26)
steps(sfx, e("36"), e("36:grandpa"), .3, .3); squish(e("36:off"), .3); boing(e("36:sock"), .11, 200); shimmer(e("36:sock"), .8, .4, 20); cast(e("36e") + .3, .8); plop(e("36e") + .66, .4)
bighit(e("37") + .05, 1.6); magic(e("37"), .10, 300, 1600, .9); shimmer(e("37"), 1.8, .7, 60); reelsnd(e("37:anything"), 1.4, .2, 22, 46); tight(e("37:anything"), 1.3, .12, 260); rumble(sfx, e("37:ever"), 1.6, .9, 32); growl(e("37:lost"), .8, .4, 55)
pop(e("38") + .05, .3); whoosh(sfx, e("38") + .2, 1.0); splash(sfx, e("38") + .1, .6); thump(e("38") + .74, 1.5); clatter(sfx, e("38") + .75, 16, .2, .3); cheer(sfx, e("38:winners"), 1.0, .3)
for k in range(6): shh(e("38:they") + .1 + k * .14, .08, .2, 1800, 7000); tok(e("38:they") + .15 + k * .14, .14, 1200)
giggle(e("38:cards"), .5, 430, .04, 8); ting(sfx, e("38:prince"), .25); cheer(sfx, e("38:leo") - .05, .7, .24); crickets(e("38:he") + .1, 1); boing(e("38:losing") + .15, .10, 150); breath(e("38:losing") + .4, .5, .12)
place(sfx, sweep(1100, 500, .5, .08), e("39"))
for k in range(5): tok(e("39:teeth") + k * .11, .34, 1500 - 120 * (k % 2))
ding(e("39:teeth") + .1, .16); giggle(e("39e"), .5, 260, .05, 6)
# 9. after
whoosh(sfx, e("40") + .4, 1.2); bigsplash(e("40:fish") + .1, 1.2); rumble(sfx, e("40:fish"), 1.0, .7, 36); cheer(sfx, e("40:back"), .9, .3); drip(e("40:big"), .2); growl(e("40e") - .2, .7, .14, 60); splash(sfx, e("40e") + .1, .3)
ding(e("41:bakery") - .05, .2); birds(e("41"), 5.0, .025); creak(sfx, e("41:waves"), .06); creak(sfx, e("41:waves") + .3, .05); crowd(sfx, e("41:business"), 1.8, .2)
for k in range(5): coin(e("41:business") + .15 + k * .28, .14)
scribble(e("42") + .1, 4, .12); clink(e("42:lures"), .10); horngull(e("42:but"), 2, .11); drop(e("42:bad") - .1, e("42:luck") + .02, .10); splat(e("42:luck") + .22); giggle(e("42e") + .1, .5, 440, .045, 7)
whoosh(sfx, e("43:leo"), .4); flap(e("43:holds"), .3, 12, .22); splat(e("43:umbrella") + .1, .2); splat(e("43:umbrella") + .3, .2); giggle(e("43e"), .4, 520, .04, 8)
wind(e("44"), 3.2, .10); steps(sfx, e("44:at"), e("44:pier"), .4, .2); drip(e("44:pier"), .2); drip(e("44e") - .8, .2); shimmer(e("44:queen") - .05, 1.0, .6, 30); ting(sfx, e("44:queen"), .28)
for k in ("45:waves", "45:beautifully", "45e+.15"): creak(sfx, e(k), .08); creak(sfx, e(k) + .3, .07)
heart(e("45e") + .35, .5); wind(e("45e") + .8, 1.4, .16); tight(e("45e") + .95, .9, .07, 180); growl(e("45e") + 1.0, 1.1, .4, 38); rumble(sfx, e("45e") + 1.0, 1.0, .6, 28); heart(e("45e") + 1.25, .6)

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

