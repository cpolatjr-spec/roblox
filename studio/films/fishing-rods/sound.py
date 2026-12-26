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

# ---------------- score: squeeze box, nylon string and bells for the copper town; brass and big drums for the giants; a music box for the tiny town under the floor ----------------
L0, L1 = (lambda i: lines[i]["from"]), (lambda i: lines[i]["to"])
CUT = L0(37) + 1.95
T_ = {"hook": 0.0, "say": W(1, "you"), "big1": W(1, "bigger"), "but": L0(2), "common": L0(3), "door": W(3, "costs"), "shelf": W(3, "my"), "rare": L0(4), "baker": W(4, "the"), "now4": W(4, "now"), "epic": L0(5), "cat": W(5, "you"), "general": W(5, "our"), "speech": L1(5) + .1, "legend": L0(6), "clouds": W(6, "above") - .1, "juno6": W(6, "captain"), "save": W(6, "to"), "nobody": W(6, "nobody") - .1,
      "need": L0(7), "climb": W(7, "a"), "every2": W(7, "every", 1), "so7": W(7, "so"), "mom": L0(8), "lines8": W(8, "the", 1), "short": L0(9), "swords": W(9, "i"), "cables": W(9, "and"), "fly": L1(9) - .02, "night": L0(10), "mice": W(10, "we"), "cheese": W(10, "we", 1), "lunch": L0(11), "out": W(11, "out") + .12, "mythic": L0(12), "tower": L0(13), "sis": W(13, "my"),
      "fifty": L0(14), "rolled": W(14, "he"), "mouth": L0(15), "and15": W(15, "and"), "BIG": L0(16), "caught": L0(17), "b2": W(17, "bigger"), "h2": W(17, "hit"), "b3": W(17, "bigger", 1), "h3": W(17, "hit", 1), "above": L1(17) + .12, "down": L0(18), "back": W(18, "so"), "gotup": L0(19), "bigger4": W(19, "bigger"),
      "woke": L0(20), "thumb": W(20, "i", 1), "front": W(20, "and"), "never": L0(21), "please": L0(22), "nowmice": W(22, "now"), "foot": L0(23), "heel": W(23, "and"), "names": L0(24), "too": W(24, "too"), "read": L0(25), "me": W(25, "me"), "inch": L0(26), "we27": L0(27), "thats": W(27, "and"), "cant": L0(28), "but28": W(28, "but"), "secret": L0(29), "run": L1(29) + .12,
      "cut1": L0(30), "bak2": W(30, "and"), "shot": W(30, "shot"), "thru": W(30, "through"), "every": L0(31), "somebody": W(31, "somebody"), "shrank": W(31, "and"), "gen2": L0(32), "speech2": W(32, "shoebox"), "swat": L0(33), "tooth": W(33, "he", 1), "jcut": L0(34), "jump": W(34, "she"), "land": W(34, "and"), "captain": W(34, "captain"),
      "one": L0(35), "mine": W(35, "mine") + .25, "whisp": L0(36), "small": W(36, "youre"), "just": W(36, "world") + .3, "good": L0(37), "swing": L0(37) + 1.2, "slow": CUT, "line": CUT + .55, "storm": CUT + 2.1, "got": L0(38), "mom2": W(38, "mom"), "still": W(38, "im"), "bean": L0(39), "lives": W(39, "he"), "wants": W(39, "the", 2), "voice": L0(40), "says": W(40, "says"), "but40": W(40, "but"), "so40": W(40, "so"), "uncle": L0(41), "couldnt": W(41, "couldnt"), "looks": L1(41) + .1}
music = np.zeros(N, np.float32)
FF, BB, CC, DM, GM, AM = [41, 53, 57, 60, 65], [46, 53, 58, 62, 65], [48, 55, 60, 64, 67], [38, 50, 57, 62, 65], [43, 55, 58, 62, 67], [45, 52, 57, 60, 64]
FEAR, FEAR2 = [38, 44, 50, 53, 56], [39, 45, 51, 54, 57]
BIG, BIGB, BIGC, BIGF = [38, 50, 57, 62, 65, 69, 74], [34, 46, 53, 58, 65, 70, 74], [36, 48, 55, 60, 67, 72, 76], [41, 53, 60, 65, 69, 72, 77]
SEC = [("hook", BIGF, .15, 2400), ("say", FF, .08, 1800), ("big1", BIGB, .14, 2600), ("but", CC, .07, 1600), ("common", FF, .10, 2000), ("shelf", BB, .07, 1700), ("rare", DM, .12, 1900), ("baker", CC, .07, 1800), ("epic", BIGB, .15, 2400), ("cat", GM, .06, 1500), ("general", FF, .07, 1700), ("legend", BIGF, .17, 3200), ("clouds", BIGC, .14, 3400), ("juno6", BB, .10, 2000), ("nobody", GM, .08, 1000),
       ("need", DM, .10, 1500), ("climb", FEAR, .15, 1800), ("every2", FEAR2, .16, 2200), ("so7", BIGB, .12, 2000), ("mom", CC, .07, 1600), ("short", FF, .07, 1700), ("swords", DM, .09, 1900), ("cables", BB, .11, 2400), ("fly", BIGF, .16, 3400), ("night", GM, .07, 1100), ("cheese", CC, .06, 1500), ("lunch", FF, .08, 2000), ("out", FEAR, .13, 900), ("mythic", FEAR2, .20, 2200), ("tower", FEAR, .15, 1700), ("sis", DM, .10, 1000),
       ("fifty", BIG, .17, 2900), ("rolled", FEAR, .14, 1800), ("mouth", FEAR2, .15, 1500), ("and15", DM, .06, 700), ("BIG", BIGB, .21, 3600), ("caught", BIGF, .17, 3000), ("b2", BIG, .19, 3400), ("b3", BIGB, .20, 3600), ("above", BIGC, .17, 3400), ("down", FF, .10, 1800), ("back", BB, .08, 1500), ("gotup", FEAR, .15, 1400), ("bigger4", FEAR2, .21, 2200),
       ("woke", GM, .06, 900), ("front", BB, .09, 1700), ("never", GM, .04, 800), ("please", FF, .06, 1500), ("foot", FEAR, .14, 1500), ("heel", GM, .08, 1200), ("read", DM, .09, 1300), ("inch", FEAR, .12, 1500), ("we27", DM, .10, 1200), ("cant", GM, .09, 1300), ("but28", BB, .11, 1900), ("secret", DM, .12, 1900), ("run", BIG, .18, 3200), ("cut1", BIGB, .18, 3000), ("bak2", FF, .11, 2200),
       ("every", BIG, .18, 3000), ("somebody", BIGB, .17, 3000), ("shrank", BIGC, .17, 3000), ("gen2", FF, .11, 2200), ("swat", FEAR, .13, 1900), ("jcut", BIGB, .15, 2600), ("jump", BIGC, .15, 2800), ("land", BIGF, .18, 3200), ("one", DM, .10, 1300), ("whisp", GM, .06, 700), ("small", FEAR, .07, 700), ("just", GM, .06, 700), ("good", FF, .05, 900), ("swing", BB, .08, 1200), ("line", BIGC, .17, 3000), ("storm", BIGF, .20, 3800),
       ("got", BB, .13, 2600), ("mom2", CC, .08, 1800), ("still", FF, .08, 1800), ("bean", BB, .06, 1700), ("wants", CC, .06, 1700), ("voice", GM, .06, 900), ("but40", DM, .06, 900), ("so40", FF, .05, 1200), ("uncle", GM, .06, 900), ("looks", FEAR, .06, 900)]
at = lambda k: DUR if k is None else T_[k] if isinstance(k, str) else k
for i, (k, ns, amp, cu) in enumerate(SEC):
    t1 = at(SEC[i + 1][0]) if i + 1 < len(SEC) else DUR
    place(music, pad(ns, max(0.5, t1 - at(k)), amp, cu), at(k))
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
# arpeggios: nylon string (u), harp (h), music box (g), squeeze box chords (x)
PF, PB, PC, PD, PG, PA = [57, 60, 65, 69, 65, 60], [58, 62, 65, 70, 65, 62], [55, 60, 64, 67, 64, 60], [57, 62, 65, 69, 65, 62], [58, 62, 67, 70, 67, 62], [57, 60, 64, 69, 64, 60]
hi = lambda p: [m + 12 for m in p]
FQ = [62, 65, 68, 71, 68, 65]
for a0, a1, arp, step, g, v in (("hook", "say", hi(PF), .105, .09, "h"), ("say", "big1", PF, .16, .10, "u"), ("but", "common", PC, .16, .09, "u"), ("common", "door", PF, .16, .10, "u"), ("door", "shelf", hi(PC), .16, .05, "g"), ("shelf", "rare", PB, .16, .10, "u"), ("baker", "epic", PC, .16, .10, "u"), ("cat", "general", hi(PG), .16, .05, "g"), ("general", "speech", hi(PF), .24, .05, "g"), ("speech", "legend", PF, .16, .08, "u"),
                                ("legend", "clouds", hi(PF), .08, .09, "h"), ("clouds", "juno6", hi(PC), .10, .10, "h"), ("juno6", "nobody", PB, .16, .09, "u"), ("nobody", "need", PG, .28, .07, "h"), ("need", "climb", PD, .16, .09, "u"), ("climb", "so7", FQ, .13, .08, "u"), ("so7", "mom", PB, .13, .10, "u"), ("mom", "lines8", PC, .2, .10, "u"), ("lines8", "short", hi(PG), .2, .05, "g"), ("short", "swords", PF, .2, .09, "u"), ("swords", "cables", PD, .14, .10, "u"), ("cables", "fly", hi(PB), .12, .09, "h"), ("fly", "night", hi(PF), .10, .11, "h"),
                                ("night", "cheese", hi(PG), .25, .055, "g"), ("cheese", "lunch", hi(PC), .25, .055, "g"), ("lunch", "out", PF, .16, .11, "u"), ("sis", "fifty", hi(FQ), .16, .05, "g"), ("fifty", "rolled", PD, .0852, .11, "h"), ("rolled", "mouth", FQ, .12, .09, "u"), ("BIG", "caught", hi(PB), .085, .10, "h"), ("caught", "b2", PF, .0852, .11, "h"), ("b2", "b3", PD, .0852, .12, "h"), ("b3", "above", PB, .0852, .12, "h"), ("above", "down", hi(PC), .085, .10, "h"), ("back", "gotup", PB, .24, .08, "h"),
                                ("woke", "thumb", hi(PG), .30, .06, "g"), ("thumb", "front", hi(PF), .2, .06, "g"), ("front", "never", hi(PB), .15, .06, "g"), ("please", "nowmice", hi(PF), .2, .055, "g"), ("nowmice", "foot", PC, .2, .08, "u"), ("heel", "read", hi(PG), .2, .055, "g"), ("read", "me", PD, .24, .09, "h"), ("inch", "we27", FQ, .17, .08, "u"), ("we27", "cant", PD, .3, .06, "h"), ("cant", "but28", PG, .17, .09, "u"), ("but28", "secret", PB, .13, .10, "u"), ("secret", "run", PD, .17, .10, "h"),
                                ("run", "cut1", hi(PD), .0833, .12, "h"), ("cut1", "bak2", PB, .0833, .12, "h"), ("bak2", "shot", PF, .16, .10, "u"), ("shot", "every", hi(PF), .125, .10, "h"), ("every", "somebody", PD, .0833, .12, "h"), ("somebody", "shrank", hi(PB), .0833, .12, "h"), ("shrank", "gen2", hi(PC), .0833, .11, "h"), ("gen2", "swat", PF, .16, .11, "u"), ("jcut", "jump", PB, .0833, .11, "h"), ("jump", "land", hi(PC), .0833, .10, "h"), ("land", "one", hi(PF), .125, .11, "h"), ("one", "mine", PD, .2, .08, "h"),
                                ("line", "storm", hi(PC), .0833, .10, "h"), ("storm", "got", hi(PF), .0833, .12, "h"), ("got", "mom2", hi(PB), .12, .11, "h"), ("mom2", "still", PC, .17, .11, "u"), ("still", "bean", PF, .17, .11, "u"), ("bean", "wants", hi(PB), .17, .06, "g"), ("wants", "voice", PC, .17, .09, "u"), ("voice", "but40", hi(PG), .25, .055, "g"), ("but40", "so40", PD, .25, .07, "h"), ("uncle", "couldnt", hi(PG), .25, .055, "g"), ("couldnt", "looks", PC, .2, .08, "u")):
    tt0, k = at(a0), 0
    while tt0 < at(a1) - .05:
        m = arp[k % len(arp)]; gg = g * (1 if k % 3 == 0 else .72); place(music, uke(m, gg) if v == "u" else harp(note(m), gg) if v == "h" else glock(m, gg), tt0); k += 1; tt0 += step
# the town band: the squeeze box answers on the off-beats
for a0, a1, ch, step in (("say", "big1", [65, 69, 72], .32), ("common", "door", [65, 69, 72], .32), ("shelf", "rare", [62, 65, 70], .32), ("baker", "epic", [64, 67, 72], .32), ("speech", "legend", [65, 69, 72], .32), ("juno6", "save", [62, 65, 70], .32), ("mom", "lines8", [64, 67, 72], .40), ("lunch", "out", [65, 69, 72], .32), ("nowmice", "foot", [64, 67, 72], .40), ("bak2", "shot", [65, 69, 72], .32), ("gen2", "swat", [65, 69, 72], .32), ("mom2", "still", [64, 67, 72], .34), ("still", "bean", [65, 69, 72], .34), ("wants", "voice", [64, 67, 72], .34), ("couldnt", "looks", [58, 62, 67], .40)):
    x = at(a0) + step / 2
    while x < at(a1) - .1:
        for m in ch: place(music, box(m, step * .42, .035), x)
        x += step
# the tune of the smallest kid in town: four steps up a wall
HT = [(65, .33), (67, .17), (69, .17), (72, .66), (74, .33), (72, .17), (69, .17), (72, .70)]
HT2 = [(70, .33), (72, .17), (74, .17), (77, .66), (79, .33), (77, .17), (74, .17), (77, .85)]
up = lambda s, k=12: [(m + k, l) for m, l in s]
slow = lambda s, k: [(m, l * k) for m, l in s]
for a0, seq, g, v in (("say", up(HT[:4]), .045, "f"), ("shelf", [(74, .16), (77, .16), (74, .16), (70, .4)], .05, "f"), ("baker", [(76, .16), (72, .16), (76, .16), (79, .3)], .05, "f"), ("general", [(77, .24), (72, .24), (69, .4)], .05, "b"), ("juno6", up(HT[4:]), .055, "f"), ("nobody", [(74, .5), (70, .4), (67, .7)], .05, "f"), ("mom", [(79, .2), (76, .2), (72, .4)], .05, "f"), ("lines8", [(74, .3), (70, .3), (67, .3), (62, .5)], .05, "f"), ("short", slow(up(HT[:4]), .9), .05, "f"), ("fly", up(HT + HT2[:4]), .08, "f"), ("lunch", up(HT[:4]), .06, "f"),
                      ("cheese", [(76, .25), (79, .25), (76, .5)], .05, "b"), ("back", slow(up(HT[4:]), 1.2), .05, "f"), ("front", up(HT2[:4]), .06, "f"), ("please", [(77, .2), (81, .2), (77, .2), (72, .4)], .05, "b"), ("heel", [(79, .3), (74, .3), (70, .6)], .04, "b"), ("but28", up(HT2[:4]), .06, "f"), ("run", up(HT + HT2), .09, "f"), ("shot", [(77, .16), (81, .16), (84, .5)], .07, "f"), ("somebody", up(HT2[:5]), .08, "f"), ("gen2", up(HT[:4]), .07, "f"), ("land", up(HT[:4]), .08, "f"), ("storm", up(HT + HT2[:4]), .10, "f"), ("got", up(HT2[:4]), .08, "f"), ("still", up(HT[4:]), .06, "f"), ("bean", [(82, .17), (86, .17), (82, .17), (89, .3)], .05, "b"), ("couldnt", [(74, .2), (70, .2), (67, .4)], .05, "f")):
    x = at(a0)
    for m, ln in seq: place(music, flute(m, ln + .12, g) if v == "f" else glock(m, g), x); x += ln
for a0, seq, g in (("hook", [(41, .33), (48, .33), (53, .7)], .14), ("big1", [(46, .25), (53, .5)], .12), ("common", [(53, .25), (60, .5)], .08), ("rare", [(50, .25), (57, .25), (62, .7)], .12), ("epic", [(46, .3), (53, .3), (58, .3), (62, .7)], .13), ("legend", [(53, .33), (60, .33), (65, .33), (69, .9)], .14), ("climb", [(38, .5), (44, .5)], .12), ("every2", [(39, .4), (45, .6)], .13), ("so7", [(58, .2), (62, .2), (65, .5)], .10), ("fly", [(53, .33), (55, .17), (57, .17), (60, .66), (62, .33), (60, .17), (57, .17), (60, .7)], .13),
                   ("mythic", [(39, .5), (45, .4), (51, 1.0)], .17), ("tower", [(38, .4), (44, .7)], .13), ("fifty", [(62, .34), (65, .17), (67, .17), (69, .5)], .13), ("rolled", [(50, .3), (44, .6)], .12), ("mouth", [(39, .5), (45, .5), (51, .6)], .14), ("BIG", [(58, .25), (65, .25), (70, .9)], .17), ("caught", HT[:4], .13), ("b2", [(62, .17), (69, .25), (74, .6)], .15), ("b3", [(58, .17), (65, .25), (70, .4), (74, .7)], .16), ("bigger4", [(39, .3), (45, .3), (51, .9)], .17), ("foot", [(38, .4), (44, .4)], .12), ("inch", [(44, .5), (50, .7)], .08),
                   ("secret", [(50, .3), (57, .3), (62, .6)], .11), ("run", HT + HT2, .14), ("cut1", [(58, .17), (62, .17), (65, .4)], .13), ("every", HT, .13), ("shrank", [(60, .2), (64, .2), (67, .5)], .13), ("jcut", [(62, .2), (65, .2), (70, .5)], .11), ("land", [(65, .2), (69, .2), (72, .8)], .15), ("line", [(48, .4), (55, .4), (60, .7)], .14), ("storm", HT + HT2[:4], .15), ("got", HT2[:4], .11)):
    x = at(a0)
    for m, ln in seq: place(music, horn(m, ln + .25, g), x); place(music, horn(m - 12, ln + .25, g * .6), x); x += ln
for ns, a, b, g in (([53, 60, 65, 69], "legend", "juno6", .8), ([38, 44, 50], "climb", "so7", .7), ([53, 57, 60], "fly", "night", .6), ([38, 44, 50], "out", "mythic", .5), ([39, 45, 51], "mythic", "sis", .9), ([50, 57, 62], "fifty", "rolled", .7), ([39, 45, 51], "mouth", "and15", .7), ([58, 62, 65, 70], "BIG", "caught", .9), ([50, 57, 62, 65], "b2", "above", .8), ([60, 64, 67], "above", "down", .8), ([39, 45, 51], "gotup", "woke", .8), ([38, 44, 50], "foot", "heel", .5), ([38, 44, 50], "inch", "we27", .5), ([50, 57, 62], "secret", "run", .5),
                    ([50, 57, 62, 65], "run", "bak2", .9), ([50, 57, 62, 65], "every", "gen2", .8), ([58, 62, 65], "jcut", "one", .6), ([50, 53, 57], "one", "whisp", .4), ([38, 44, 50], "small", "just", .35), ([58, 62, 65], "swing", "line", .5), ([60, 64, 67, 72], "line", "storm", .9), ([53, 60, 65, 69, 72], "storm", "got", 1.0), ([58, 62, 65], "got", "mom2", .5), ([38, 44, 50], "looks", None, .3)):
    choir(ns, at(a), at(b) - at(a), g * .28)
# the low string: eighth notes under the fights
for a0, a1, seq, step, g in (("cables", "fly", [46, 46, 53, 46], .16, .10), ("fly", "night", [41, 41, 53, 41, 46, 46, 48, 48], .1705, .11), ("fifty", "rolled", [38, 38, 50, 38, 41, 38, 43, 45], .1705, .15), ("rolled", "mouth", [38, 38, 44, 38], .1705, .11), ("caught", "b2", [41, 41, 53, 41, 45, 41, 46, 48], .1705, .14), ("b2", "b3", [38, 38, 50, 38, 41, 38, 43, 45], .1705, .16), ("b3", "above", [34, 34, 46, 34, 38, 34, 41, 43], .1705, .16), ("gotup", "bigger4", [38, 38, 38, 44], .1705, .12), ("but28", "secret", [34, 46, 34, 46], .17, .10),
                             ("run", "cut1", [38, 38, 50, 38, 41, 38, 43, 45], .1667, .16), ("cut1", "bak2", [34, 34, 46, 34], .1667, .15), ("every", "somebody", [38, 38, 50, 38, 41, 38, 43, 45], .1667, .15), ("somebody", "shrank", [34, 34, 46, 34], .1667, .14), ("shrank", "gen2", [36, 36, 48, 36], .1667, .14), ("swat", "jcut", [38, 38, 44, 38], .1667, .12), ("jcut", "land", [34, 34, 46, 36], .1667, .13), ("line", "storm", [36, 36, 48, 36], .1667, .12), ("storm", "got", [41, 41, 53, 41, 46, 46, 48, 48], .1667, .13)):
    tt0, k = at(a0), 0
    while tt0 < at(a1) - .05: place(music, low(seq[k % len(seq)], g, step * .9), tt0); k += 1; tt0 += step
# the beat: K = low drum, c = wooden clop, b = brush, T = big drum
for t0, t1, bpm, g, pat in (("hook", "say", 142, .42, "T.KK"), ("say", "big1", 94, .26, "K.c."), ("but", "common", 94, .22, "K.c."), ("common", "door", 94, .30, "Kbcb"), ("shelf", "rare", 94, .26, "Kbcb"), ("rare", "baker", 94, .36, "T.TK"), ("baker", "epic", 94, .26, "Kbcb"), ("epic", "cat", 106, .44, "TKTK"), ("speech", "legend", 94, .24, "Kbcb"), ("legend", "juno6", 100, .42, "T..T"), ("juno6", "nobody", 94, .24, "K.cb"), ("need", "climb", 94, .28, "K.cb"), ("climb", "so7", 100, .48, "T.TT"), ("so7", "mom", 115, .36, "TKTK"),
                            ("mom", "lines8", 75, .22, "K.cb"), ("short", "swords", 75, .20, "K.cb"), ("swords", "cables", 107, .28, "KbcK"), ("cables", "fly", 125, .34, "KbcbKKcb"), ("fly", "night", 176, .46, "TbKcTKKc"), ("lunch", "out", 94, .30, "Kbcb"), ("mythic", "tower", 80, .60, "T.TT"), ("tower", "sis", 90, .46, "T..T"), ("fifty", "rolled", 176, .48, "TbKcTKKc"), ("rolled", "mouth", 176, .40, "K.KKT..K"), ("mouth", "and15", 90, .44, "T.TT"), ("BIG", "caught", 100, .6, "T..T"), ("caught", "b2", 176, .44, "TbKcTKKc"), ("b2", "above", 176, .52, "TbKcTKKc"), ("above", "down", 100, .4, "T..."), ("gotup", "bigger4", 120, .40, "T.KK"), ("bigger4", "woke", 90, .62, "T.TT"),
                            ("nowmice", "foot", 75, .20, "K.cb"), ("we27", "cant", 60, .26, "K..."), ("cant", "but28", 106, .28, "K.cb"), ("but28", "secret", 115, .34, "KbcbKKcb"), ("secret", "run", 90, .40, "T..K"), ("run", "bak2", 180, .54, "TbKcTKKc"), ("bak2", "shot", 94, .26, "Kbcb"), ("shot", "every", 120, .36, "TbcbKKcb"), ("every", "gen2", 180, .50, "TbKcTKKc"), ("gen2", "swat", 94, .32, "KbcbKKcb"), ("swat", "tooth", 180, .40, "K.KKT..K"), ("jcut", "land", 180, .44, "TbKcTKKc"), ("land", "one", 120, .42, "TbcbKKcb"), ("one", "mine", 60, .34, "K..."), ("line", "storm", 90, .44, "T.KK"), ("storm", "got", 180, .52, "TbKcTKKc"),
                            ("got", "mom2", 125, .32, "KbcbKKcb"), ("mom2", "bean", 88, .28, "Kbcb"), ("bean", "wants", 88, .20, "K.cb"), ("wants", "voice", 88, .24, "Kbcb"), ("couldnt", "looks", 75, .20, "K.cb")):
    tt0, k = at(t0), 0
    while tt0 < at(t1) - .08:
        c = pat[k % len(pat)]; h = rng.uniform(.85, 1.05)
        if c == "K": kick(tt0, g * h)
        elif c == "T": taiko(tt0, g * h)
        elif c == "c": clop(tt0, g * .6 * h)
        elif c == "b": brush(tt0, g * .4 * h)
        k += 1; tt0 += 30 / bpm
RISE = [(at(k) - ln, at(k)) for k, ln in (("big1", .35), ("rare", .3), ("epic", .3), ("legend", .6), ("fly", .4), ("mythic", .7), ("fifty", .3), ("BIG", .3), ("b2", .3), ("b3", .3), ("above", .3), ("bigger4", .4), ("secret", .4), ("run", .4), ("cut1", .4), ("every", .3), ("land", .4), ("line", .5), ("storm", .5))]
for t0, t1 in RISE:
    n = int(max(.2, t1 - t0) * SR); tt = np.linspace(0, 1, n)
    place(music, (lp(rng.standard_normal(n), 3500) * tt ** 3 * .08 + np.sin(2 * np.pi * np.cumsum(180 + 620 * tt ** 2) / SR) * tt ** 2 * .04).astype(np.float32), t0)
_tt = np.arange(N) / SR
q = at
# (time, level): the holes for the jokes, the dark and the whisper
_q = [(0, 1), (q("big1"), 1), (q("rare") - .5, 1), (q("rare") - .42, .15), (q("rare") - .08, .15), (q("rare"), 1), (q("cat"), .8), (q("general"), .9), (q("speech") - .15, .9), (q("speech") - .1, .1), (q("speech") + .1, .2), (q("speech") + .2, .9), (q("legend"), 1), (q("nobody"), .7), (q("need"), .9), (q("lines8"), .8), (q("swords"), 1), (q("night"), .8), (q("lunch") - .35, .8), (q("lunch") - .3, .1), (q("lunch") - .05, .1), (q("lunch"), 1), (q("out"), 1), (q("mythic") - .3, .5), (q("mythic") - .05, 0), (q("mythic"), 1), (q("fifty"), 1),
      (q("and15"), 1), (q("and15") + .1, .25), (q("BIG") - .05, 0), (q("BIG"), 1), (q("down") + .35, 1), (q("back"), .7), (q("gotup"), .9), (q("bigger4"), 1), (q("woke") - .15, 1), (q("woke"), .15), (q("woke") + .3, .7), (q("front"), 1), (q("never") - .1, 1), (q("never"), .08), (q("please") - .05, .1), (q("please"), .9), (q("nowmice"), .9), (q("foot") - .45, .9), (q("foot") - .4, .08), (q("foot"), .5), (q("foot") + .4, 1), (q("heel"), .8), (q("me"), .7), (q("me") + .1, .15), (q("inch") - .05, .15), (q("inch"), 1), (q("we27"), .8), (q("cant"), .9), (q("secret"), 1),
      (q("thru") + .6, 1), (q("every"), 1), (q("speech2"), 1), (q("tooth") + .28, 1), (q("tooth") + .33, .06), (q("jcut") - .1, .06), (q("jcut"), 1), (q("one") - .1, 1), (q("one"), .8), (q("whisp"), .75), (q("good") - .1, .5), (q("good"), .06), (q("swing"), .06), (q("swing") + .2, .6), (q("slow") - .02, .5), (q("slow"), .05), (q("line") - .02, .15), (q("line"), 1), (q("got"), 1), (q("mom2"), .9), (q("voice"), .8), (q("says"), .5), (q("but40"), .8), (q("so40"), .3), (q("uncle"), .8), (q("couldnt"), .9), (q("looks") - .05, .9), (q("looks"), .05), (q("looks") + .6, .05), (q("looks") + .7, .9), (DUR, 1)]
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
place(sfx, lp(rng.standard_normal(N).astype(np.float32), 300) * 0.035, 0)
e = at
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
# 1. the hook
roar(sfx, .02, 1.2, .5, 130, 60); stomp(.03, .8); wind(0, 1.4, .16); whoosh(sfx, .35, .5); cable(.12, .35)
stomp(W(1, "turn") + .15, .7); crowd(sfx, W(1, "turn"), .9, .16); breath(e("say") + .15, .4, .08)
grow(e("big1") + .08, .9); thump(e("but") + .5, .6); shrink(W(2, "smaller") - .15); boing(W(2, "smaller") + .3, .07, 300); giggle(W(2, "than"), .5, 640, .05, 8)
# 2. the ranks
stomp(e("common") + .08, 1.1); wood_crash(sfx, e("common") + .1, .5); clatter(sfx, e("common") + .15, 24, .3, .25); scribble(e("door") + .1, 5); shrink(W(3, "inch") - .1, .08); creak(sfx, e("shelf") + .2, .14); stone(e("shelf") + .3, .5, .3); thump(e("shelf") + .62, 1.2); wood_crash(sfx, e("shelf") + .62, .3); ding(W(3, "shelf") + .1, .16)
grow(e("rare") + .05, .9); stone(e("rare") + .1, 1.4, .8); stomp(e("rare") + 1.0, 1.1); shrink(e("baker") + .1, .1); grow(W(4, "twice") - .1, .4); shrink(W(4, "twice") + .15, .12)
for k in range(4): tok(e("now4") + .12 + k * .16, .4, 480 + 60 * k)
creak(sfx, W(4, "ladder"), .16); ting(sfx, W(4, "bread") + .05, .2)
grow(e("epic") + .05, 1.1); fire(sfx, e("epic") + .1, 2.1, .6); stomp(e("epic") + .75, 1.2); roar(sfx, e("epic") + .5, .9, .3, 170, 90)
shrink(e("cat") + .05, .14); mew(W(5, "cat") + .02, .12); boing(e("cat") + .5, .07, 240); snore(W(5, "sleeps") - .05, .34); snore(W(5, "shoebox") + .25, .24); mumble(e("speech") + .05, .55, .05, 330); giggle(e("speech") + .3, .3, 480, .03, 8)
grow(e("legend") + .02, 1.2); shimmer(e("legend"), 1.6, .8, 60); templebell(e("legend") + .1, .3); wind(e("clouds"), 1.3, .24); shimmer(e("clouds"), 1.2, .5, 40)
blade(e("juno6") + .25, .16, .8); bighit(e("save") + .16, 1.4); stomp(e("save") + .18, 1.0); wind(e("nobody"), 1.4, .16); bigbell(e("nobody") + .1, .16, 1.0, 3.0)
# 3. the giant who comes back
rumble(sfx, e("climb"), 3.0, .6, 36)
for k, x in enumerate((e("climb"), (e("climb") + e("every2")) / 2, e("every2"))): stomp(x + .05, .9 + .25 * k); stone(x + .05, .5, .4 + .1 * k); roar(sfx, x + .1, .7, .25 + .1 * k, 130 - 15 * k, 60)
stomp(e("so7") + .1, 1.0); stomp(e("so7") + .3, 1.0); cheer(sfx, e("so7") + .1, .8, .26)
scribble(e("mom") + .35, 5); scribble(e("lines8") + .2, 4); place(sfx, sweep(900, 260, .5, .06), W(8, "up") - .1); boing(W(8, "up") + .25, .08, 150)
thump(e("short") + .5, .4); giggle(W(9, "kid"), .4, 420, .03, 8); tok(W(9, "allowed") - .1, .3, 700); blade(W(9, "two") - .05, .24, .6); blade(W(9, "two") + .12, .20, .6); cable(W(9, "cables") - .15, .5); cable(W(9, "cables") + .05, .5)
_f = e("fly")
for k in range(4): cable(_f + .10 + k * .62, .45); whoosh(sfx, _f + .30 + k * .62, .6)
wind(_f - .2, 3.0, .32); flap(_f, 2.6, 11, .10); snowstep(_f + .95, _f + 1.7, .11, .35); cheer(sfx, _f + .2, .8, .08)
# 4. the mice
crickets(e("night") + .1, 2)
for k in range(3): blade(W(10, "sharpens") - .1 + k * .24, .16, .3)
ting(sfx, W(10, "swords") + .1, .22); tiny(e("mice") + .5, .03, 2300); tok(e("cheese") + .35, .4, 420); clink(e("cheese") + .38, .12, 1800); thump(W(10, "touch") + .1, .25); crickets(W(10, "touch") + .25, 1)
crowd(sfx, e("lunch"), 1.2, .14); munch(e("lunch") + .3, 3, .12); birds(e("lunch"), 1.0, .03); place(sfx, sweep(420, 60, .8, .16), e("out") - .35); rumble(sfx, e("out") - .1, 1.2, .8, 32); stone(e("out") + .5, .6, .6); suckin(e("mythic") - .5, .48, .5)
stomp(e("mythic") + .05, 1.5); roar(sfx, e("mythic") + .08, 1.2, .9, 120, 46); scream(e("mythic") + .2, .8, .22)
stone(e("tower"), 1.4, 1.0); stomp(e("tower") + .25, 1.2); wood_crash(sfx, e("tower") + .4, .7); clatter(sfx, e("tower") + .4, 40, .5, .3); bigbell(W(13, "clock"), .5, 1.0, 2.4); bigbell(e("sis") + .15, .35, 1.12, 2.4); bigbell(e("sis") + .75, .3, 1.0, 2.0); yelp(e("sis") + .3, .5, .12, 980); creak(sfx, e("sis") + .2, .2)
for k in range(9): cable(e("fifty") + .02 + k * .12, .34)
whoosh(sfx, e("fifty") + .2, .8); cheer(sfx, e("fifty"), 1.0, .3); whoosh(sfx, e("rolled"), .9); spin(e("rolled") + .1, 1.0, .22, 4, 9); scream(e("rolled") + .1, .9, .20); slither(e("rolled") + .5, .7, .24); boing(W(14, "spaghetti") + .15, .10, 170)
growl(e("mouth") + .1, 1.4, .34, 52); drip(W(15, "mouth") + .1, .2); wind(e("mouth") + .3, 1.1, .2); breath(e("and15") + .05, .5, .16); heart(e("and15") + .15, .5); heart(W(15, "word"), .5)
# 5. brick by brick
grow(e("BIG") + .10, 1.8); grow(e("BIG") + .55, .8); stomp(e("BIG") + .95, 1.4); fire(sfx, e("BIG") + .3, 1.0, .3)
whoosh(sfx, e("caught"), .8); thump(e("caught") + .38, 1.3); yelp(e("caught") + .1, .35, .08, 900); clatter(sfx, e("caught") + .4, 10, .2, .2)
grow(e("b2") + .03, 1.3); whoosh(sfx, e("h2"), 1.0); bighit(e("h2") + .16, 2.2); stone(e("h2") + .2, .7, .9); roar(sfx, e("h2") + .2, .8, .4, 200, 90); place(sfx, sweep(900, 200, .7, .12), e("h2") + .2)
grow(e("b3") + .03, 1.5); whoosh(sfx, e("h3") - .04, 1.1); bighit(e("h3") + .10, 2.2); bighit(e("h3") + .57, 2.4); stone(e("h3") + .55, 1.0, 1.1); clatter(sfx, e("h3") + .6, 40, .4, .35)
wind(e("above"), 1.0, .35); shimmer(e("above") + .1, .9, .5, 30); stomp(e("down") + .36, 1.7); rumble(sfx, e("down") + .34, 1.2, .9, 34); wood_crash(sfx, e("down") + .4, .5); birds(e("down") + .8, .5, .03)
breath(e("back") + .05, .5, .12); shrink(e("back") + .42, .16); thump(e("back") + .9, .3)
stone(e("gotup") + .1, .6, .7); growl(e("gotup") + .05, .7, .3, 50); suckin(e("bigger4") - .4, .38, .5); bighit(e("bigger4") + .02, 2.3); roar(sfx, e("bigger4") + .05, 1.3, 1.0, 110, 44); stone(e("bigger4") + .1, 1.0, 1.0); scream(e("bigger4") + .15, .8, .18); place(sfx, sweep(1700, 150, .8, .14), e("woke") - .55)
# 6. under the floor
breath(e("woke") + .1, .6, .10); creak(sfx, W(20, "matchbox") - .3, .10); clicks(sfx, W(20, "matchbox"), W(20, "matchbox") + .5, 14, .05); fire(sfx, e("thumb"), 1.0, .14); ting(sfx, e("thumb") + .5, .14); steps(sfx, e("front") + .1, e("front") + .8, .3, .3); blade(W(20, "captain"), .14, .6); shimmer(W(20, "juno") - .1, .8, .4, 26)
for k in range(6): tiny(e("never") + .15 + k * .13, .025, 1700 + 160 * (k % 3))
thump(W(21, "mice") + .05, .4); tok(W(22, "cheese"), .4, 520); steps(sfx, e("nowmice") - .1, e("nowmice") + .5, .2, .3); growl(e("nowmice") + .45, .5, .10, 130); mew(W(22, "mice") + .1, .16); munch(W(22, "mice") + .2, 2, .12)
# 7. the heel
whoosh(sfx, e("foot"), .8); stomp(e("foot") + .48, 2.0); rumble(sfx, e("foot") + .45, 1.0, .9, 32); stone(e("foot") + .5, .7, .9); clatter(sfx, e("foot") + .5, 30, .4, .3); wind(e("heel"), 5.0, .08)
scribble(W(23, "pencil") - .05, 5, .2); cable(e("too") + .05, .25); scribble(W(24, "read") - .1, 3, .12)
for x, m in ((W(25, "baker"), 74), (W(25, "general"), 77), (W(25, "juno"), 81)): place(sfx, glock(m, .20), x); scribble(x, 2, .14)
place(sfx, boom(.9, 80, 38, 1.4), e("me")); place(sfx, glock(86, .22), e("me")); heart(e("me") + .15, .4)
suckin(e("inch") + .2, 1.3, .3); growl(W(26, "he") - .05, .9, .24, 48); shimmer(e("inch") + .2, 1.2, .4, 40); wind(e("we27"), 2.2, .10); heart(W(27, "made"), .4)
stomp(e("cant") + .02, 1.3); growl(e("cant") + .2, .8, .2, 50); stone(e("cant") + .05, .5, .5); steps(sfx, e("but28"), e("but28") + .6, .2, .3); blade(e("but28") + .75, .3, .8); giggle(W(28, "see"), .4, 210, .04, 7)
bighit(e("secret") + .05, 1.0); ting(sfx, e("secret") + .08, .3); wind(e("secret"), 1.7, .10); blade(W(29, "thumb") - .1, .30, .9)
# 8. up the giant
_r = e("run"); _n = e("cut1") - _r
for k in range(14): cable(_r + .05 + k * _n / 14, .26 + .10 * (k % 3 == 0))
for k in range(5): whoosh(sfx, _r + .2 + k * _n / 5, .7)
wind(_r - .1, _n + .2, .34); flap(_r, _n, 12, .10); cheer(sfx, _r + .1, 1.0, .16); roar(sfx, _r + 1.6, 1.0, .3, 130, 60); stomp(_r + .9, .8); stomp(_r + 2.1, .9)
def goldcut(t0, g=1.0): cut(t0 - .10, .5 * g); coin(t0 + .02, .5 * g); shimmer(t0, 1.0, .7 * g, 40); magic(t0 + .05, .09 * g, 400, 1600, .6)
goldcut(e("cut1") + .44, 1.2); whoosh(sfx, e("bak2") + .2, .4); shimmer(e("bak2"), 1.1, .4, 30); grow(e("shot"), .8); wood_crash(sfx, e("thru") - .1, .7); clatter(sfx, e("thru"), 14, .2, .3); ting(sfx, W(30, "ladder") + .1, .3); cheer(sfx, W(30, "ladder"), .5, .12)
for k in range(3): goldcut(e("every") + .28 + k * .24, .8)
for k in range(5): goldcut(e("somebody") + .1 + k * .24, .55)
shimmer(e("somebody"), 1.4, .7, 60); place(sfx, sweep(420, 90, 1.0, .20), e("shrank")); roar(sfx, e("shrank") + .1, .9, .5, 90, 170); stone(e("shrank") + .3, .7, .6)
mumble(e("gen2") + .02, .35, .06, 330); grow(e("gen2") + .42, .9); clatter(sfx, e("gen2") + .5, 10, .1, .2); boing(e("gen2") + .7, .10, 200); mumble(W(32, "middle") - .1, .7, .07, 190); cheer(sfx, W(32, "speech"), .6, .14)
whoosh(sfx, e("swat") + .05, .7); whoosh(sfx, e("swat") + .35, .8); whoosh(sfx, e("swat") + .62, .7); growl(e("swat") + .1, .8, .26, 70)
for k in range(4): cable(e("swat") + .1 + k * .2, .22)
bighit(e("tooth") + .32, 1.7); clang(sfx, e("tooth") + .34, .3); ting(sfx, e("tooth") + .40, .4); place(sfx, sweep(500, 1500, .5, .08), e("tooth") + .4); boing(e("tooth") + .8, .12, 160); clatter(sfx, e("tooth") + 1.3, 5, .1, .25)
goldcut(e("jcut") + .30, 1.0); wind(e("jump"), 1.0, .34); flap(e("jump"), .9, 14, .12); place(sfx, sweep(1300, 300, .95, .10), e("jump")); stomp(e("land") + .18, 1.5); bighit(e("land") + .2, 1.6); stone(e("land") + .2, .6, .7); blade(e("captain") - .05, .26, .9); cheer(sfx, e("captain") + .1, .9, .3)
# 9. one line left
whoosh(sfx, e("one") + .1, .5); coin(e("one") + .55, .3); coin(e("one") + 1.0, .5); wind(e("one"), 6.3, .10); thump(e("mine") + .22, .5); heart(e("mine") + .55, .4); heart(e("mine") + 1.0, .4)
whisper(sfx, e("whisp") + .1, .7, .20); growl(e("small"), 1.2, .10, 42); whisper(sfx, W(36, "just"), .6, .22); breath(e("just") + .2, .8, .10); heart(W(36, "say"), .5); heart(e("good") - .35, .5)
ting(sfx, W(37, "good") + .1, .22); blade(e("swing") + .05, .34, 1.0); whoosh(sfx, e("swing") + .55, 1.0); wind(e("swing"), 1.3, .14)
_s = e("slow"); goldcut(_s, 1.5); bighit(_s + .02, 1.2); heart(_s + .20, .5)
_s = e("line"); fire(sfx, _s, 1.5, .4); beamsnd(_s, 1.5, .20); cracks(sfx, _s, _s + 1.5, 90, 1.0); shimmer(_s, 1.6, 1.0, 90); place(sfx, sweep(1200, 160, 1.4, .10), _s)
_s = e("storm"); bighit(_s + .10, 2.2); petals(_s + .10, 1.0); petals(_s + .7, .8); shimmer(_s + .1, 2.2, 1.1, 120); wind(_s, 2.2, .4); cheer(sfx, _s + .3, 1.6, .5); bigbell(_s + .15, .5, 1.0, 3.5); bigbell(_s + .8, .4, 1.26, 3.0)
# 10. home again
grow(e("got") + .20, .8); pop(e("got") + .3, .12); cheer(sfx, e("got") + .2, 1.0, .34); birds(e("got"), 1.2, .03); scribble(e("mom2") + .15, 4); thump(e("mom2") + .3, .25); ding(e("still") + .75, .16); giggle(W(38, "town") - .1, .5, 620, .05, 8)
for k in range(5): tiny(e("bean") + .15 + k * .33, .06, 1500 + 120 * (k % 2))
for k in range(6): tok(e("lives") + .1 + k * .19, .14, 1300)
tok(e("wants") + .25, .4, 430); mumble(e("wants") + .3, .6, .06, 220); tiny(e("wants") + .5, .06, 1700)
crickets(e("voice") + .05, 3)
for k in range(5): clicks(sfx, e("voice") + .65 + k * .2, e("voice") + .72 + k * .2, 30, .10); tok(e("voice") + .68 + k * .2, .22, 700)
tiny(W(40, "bigger") + .45, .16, 1350); creak(sfx, e("says") + .1, .08); thump(W(40, "works"), .25); crickets(e("but40") + .3, 2)
for k in range(4): clap_(e("so40") + .12 + k * .08, .16)
crickets(e("so40") + .55, 1); steps(sfx, e("uncle"), e("uncle") + .85, .28, .35); crickets(e("uncle"), 2)
for k in range(5): creak(sfx, e("couldnt") + .05 + k * .2, .06)
breath(e("couldnt") + .3, .5, .08); place(sfx, sweep(500, 300, .15, .05), e("looks") + .18); place(sfx, sweep(300, 500, .15, .05), e("looks") + .55); creak(sfx, e("looks") + .72, .12); shimmer(e("looks") + .75, .5, .3, 14); tiny(e("looks") + .85, .10, 1350); place(sfx, boom(1.0, 64, 26, 1.6), e("looks") + .72)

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

