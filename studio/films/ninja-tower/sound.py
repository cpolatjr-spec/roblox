"""Timeline + soundtrack for "In This Town, 100 Ninjas Climb ONE Tower".

Places the narration lines with pauses, writes timeline.js (line times, the start of every word, captions) and
renders the score + sound effects + voice mix to audio.wav.
Run: python3 films/ninja-tower/sound.py [master_gain_dB] [--timeline]   (aim for about -14.5 LUFS; it prints the loudness)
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
_PAUSE = {1: .08, 2: .1, 3: .15, 4: .3, 5: .12, 6: .35, 7: .3, 8: .12, 9: .25, 10: .2, 11: .4, 12: .55, 13: .35, 14: .2, 15: .15, 16: .35, 17: 1.45, 18: .2, 19: .9, 20: .3, 21: 1.55, 22: .3, 23: .15, 24: .25, 25: .55, 26: .35, 27: .55, 28: .95, 29: .15, 30: .15, 31: .6, 32: .25, 33: 1.3, 34: 1.7, 35: .2, 36: .4, 37: .15, 38: .3, 39: .95, 40: .25, 41: .25, 42: .9, 43: 1.9, 44: 1.45, 45: .95, 46: .35, 47: .15, 48: .55, 49: 1.0, 50: .3, 51: .15, 52: .25, 53: .15, 54: .4, 55: .2, 56: .15, 57: 1.6}
SEQ = [("P", 0.05, 0)] + [("L", i, _PAUSE.get(i, 0.2)) for i in range(1, len(TXT) + 1)]

# the ranks have the colours of the rank board; "Secret" gets a rainbow in the engine
GY, BL, VI, YE, RE, RB = "#c9d2dc", "#3fa9ff", "#b06bff", "#ffc23a", "#ff5a3c", "rainbow"
COLORS = {1: {"hundred": YE, "one": YE}, 2: {"wish": YE, "nobody": RE}, 3: {"weapon": YE, "stuck": RE, "forever": RE}, 5: {"sick": RE}, 6: {"never": RE}, 7: {"red": RE}, 8: {"common": GY, "broom": YE}, 9: {"thousand": YE, "broom": YE}, 10: {"ninetynine": YE}, 11: {"red": RE, "froze": BL}, 12: {"hit": YE}, 14: {"rare": BL}, 15: {"tea": YE}, 17: {"epic": VI, "shadow": VI}, 18: {"hair": YE}, 20: {"forty": YE}, 21: {"legendary": YE, "dragon": YE}, 22: {"knot": YE}, 25: {"go": YE}, 26: {"mythic": RE}, 27: {"blinked": RE}, 28: {"tower": RE}, 30: {"you": YE}, 31: {"you": YE}, 33: {"hit": RE}, 34: {"river": BL}, 35: {"stopped": YE}, 36: {"rare": BL}, 37: {"free": YE}, 38: {"epic": VI, "shadow": VI}, 39: {"legendary": YE}, 40: {"broom": YE}, 41: {"him": RE}, 42: {"secret": RB}, 43: {"sweep": YE}, 44: {"you": YE}, 45: {"half": YE}, 47: {"wish": YE}, 48: {"hair": VI}, 49: {"stuck": RE}, 50: {"late": YE}, 54: {"house": YE}, 55: {"winner": YE}, 56: {"dad": YE}}
NOCOMMA = {"said", "asked", "in", "hit", "you", "him", "outside", "one", "ago", "hat", "up", "years", "year"}
def sub(w):
    """subtitle form of a word (user's rule): no full stops, a comma only sometimes"""
    w = w.rstrip(".")
    return w.rstrip(",") if w.lower().strip(",") in NOCOMMA else w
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
            c = {"from": round(tt, 3), "to": round(tt + d + (0.3 if k == len(words) - 1 else 0), 3), "text": sub(word).replace("'", "\u2019")}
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

# ---------------- score: taiko, koto and brass for the tower; one colour per floor (cold wood, water harp, purple music box, gold brass); the biggest silence right before the one sweep; warm strings of plucks for the way home ----------------
T_ = {"hook": 0.0, "rev": W(1, "and"), "win": L0(2), "any": W(2, "anything"), "but2": W(2, "but"), "floor": L0(3), "beat": W(3, "beat"), "but3": W(3, "but"), "stuck": W(3, "and", 1), "forever": W(3, "forever"), "sign": L0(4), "small": W(4, "in"),
      "ago": L0(5), "so5": W(5, "so"), "morn": L0(6), "never6": W(6, "and"), "year": L0(7), "band": W(7, "i", 1), "mom7": W(7, "and"), "f1": L0(8), "man": W(8, "a"), "broom": W(8, "with"), "thou": L0(9), "pile": W(9, "thousand"), "ninety": L0(10), "turn": L0(11), "saw": W(11, "he", 1), "froze": W(11, "and"),
      "hit": L0(12), "bonk": W(12, "hit"), "wonb": L0(13), "left": W(13, "i", 1), "f2": L0(14), "need": W(14, "needles") - .1, "lone": L0(15), "hug": W(15, "the"), "tea": W(15, "he"), "talk": L0(16), "f3": L0(17), "lant": W(17, "a"), "own": W(17, "your"), "fight": W(17, "fight") + .1, "crash": W(17, "fight") + .90,
      "shad": L0(18), "hair": W(18, "it"), "blow": L0(19), "out": W(19, "candle") + .12, "she": L0(20), "nob20": W(20, "nobody"), "f4": L0(21), "turns": W(21, "turns"), "chase": L1(21) + .2, "knot": L0(22), "until": W(22, "until"), "want": L0(23), "hold": L0(24), "door": W(24, "and"), "lunch": L0(25), "letgo": W(25, "and"),
      "top": L0(26), "myth": W(26, "mythic"), "nob26": W(26, "nobody"), "blink": L0(27), "boss": L0(28), "said": L0(29), "climb": W(29, "he"), "snow": W(29, "in", 1), "one30": L0(30), "baby": W(30, "so"), "give": W(30, "and", 2), "gave": L0(31), "for": W(31, "for"), "ask": L0(32), "laugh": L0(33), "bonk2": W(33, "it", 1), "flash": L1(33) - .1,
      "river": L0(34), "pull": W(34, "out"), "swing": W(34, "like"), "snap": L1(34) + .65, "again": L0(35) - .62, "stop": W(35, "stopped") - .04, "rare": L0(36), "never37": L0(37), "free": W(37, "so"), "they": W(37, "they"), "epic": L0(38), "shad38": W(38, "and"), "leg": L0(39), "tied": W(39, "tied"),
      "step": L1(39) + .15, "slow": L0(40), "man40": W(40, "a"), "halt": L0(41), "not": W(41, "it"), "secret": L0(42), "calm": L1(42) + .2, "one43": L0(43), "sweep": W(43, "sweep"), "cloud": W(43, "and"), "town": L1(43) + .55, "look": L0(44), "now": W(44, "now"), "jump": L1(44) + .05, "hit45": W(45, "hit"),
      "kneel": L0(46), "nob46": W(46, "nobody"), "wish": L0(47), "hair48": L0(48), "then": L0(49), "ever": W(49, "nobody"), "burst": L1(49) - .35, "gold": L1(49) + .2, "hat": L0(50), "late": W(50, "he"), "stairs": W(50, "there"), "home": L0(51), "soup": W(51, "the"), "forty": W(51, "forty"), "umb": L0(52), "still": W(52, "hes"),
      "why": L0(53), "send": W(53, "he"), "before": W(53, "before"), "window": L0(54), "house": W(54, "he"), "now55": L0(55), "noodle": W(55, "and"), "every": L0(56), "cant": W(56, "and"), "after": L0(57), "end": L1(57)}
music = np.zeros(N, np.float32)
DM, BB, CC, GM, AA, FF, DD, GG = [38, 50, 57, 62, 65], [46, 53, 58, 62, 65], [48, 55, 60, 64, 67], [43, 55, 58, 62, 67], [45, 52, 57, 61, 64], [41, 53, 57, 60, 65], [50, 57, 62, 66, 69], [43, 50, 55, 59, 62]
FEAR, FEAR2 = [38, 44, 50, 53, 56], [39, 45, 51, 54, 57]
BIG, BIGB, BIGC = [38, 50, 57, 62, 65, 69, 74], [34, 46, 53, 58, 65, 70, 74], [36, 48, 55, 60, 67, 72, 76]
SEC = [("hook", BIG, .17, 2400), ("rev", BIGB, .16, 2300), ("win", GG, .09, 2100), ("any", CC, .10, 2500), ("but2", GM, .06, 1200), ("floor", DM, .13, 1900), ("beat", BIGC, .13, 2500), ("but3", FEAR, .13, 1500), ("stuck", FEAR2, .12, 1400), ("sign", GG, .06, 1500), ("small", GM, .05, 1000),
       ("ago", GM, .09, 1300), ("so5", BIGB, .13, 2000), ("morn", FF, .09, 2000), ("never6", DM, .07, 1000), ("year", DM, .13, 2200), ("mom7", FF, .09, 2000), ("f1", DM, .11, 1500), ("man", GM, .08, 1200), ("thou", BIG, .13, 2300), ("pile", BB, .11, 2100), ("ninety", GG, .08, 2000), ("turn", FEAR, .09, 1200), ("froze", DM, .04, 600),
       ("hit", BIGB, .12, 2200), ("wonb", CC, .09, 2300), ("left", GG, .07, 1600), ("f2", GM, .12, 1900), ("need", FEAR, .13, 2000), ("lone", BB, .08, 1400), ("tea", FF, .08, 1900), ("talk", CC, .07, 1700), ("f3", FEAR2, .13, 1700), ("own", FEAR, .14, 1900), ("fight", BIG, .16, 2800), ("crash", DM, .13, 1800),
       ("shad", FEAR2, .09, 1300), ("hair", DD, .10, 2600), ("blow", GM, .06, 1000), ("she", GM, .05, 900), ("f4", DD, .14, 2600), ("turns", FEAR, .15, 2300), ("chase", BIGB, .17, 3000), ("knot", BIG, .16, 3000), ("until", DD, .12, 2600), ("want", DD, .12, 2800), ("hold", BIGC, .13, 2600), ("door", FEAR2, .13, 1700), ("lunch", FF, .08, 1500), ("letgo", FF, .11, 2200),
       ("top", DD, .10, 2200), ("myth", FEAR, .12, 1600), ("nob26", GM, .04, 700), ("blink", FEAR2, .13, 1500), ("boss", BIG, .18, 2600), ("said", FEAR, .10, 1300), ("climb", BIGB, .13, 2100), ("snow", BIGC, .13, 2300), ("one30", BIG, .14, 2300), ("baby", GM, .08, 1200), ("give", FEAR, .10, 1300), ("gave", BB, .09, 1500), ("for", FF, .09, 1800),
       ("ask", GM, .06, 1000), ("laugh", FEAR2, .13, 1600), ("bonk2", DM, .04, 600), ("flash", FF, .10, 2000), ("river", DM, .17, 2300), ("swing", FEAR, .18, 2800), ("snap", GM, .08, 1000), ("again", FEAR2, .16, 2400), ("stop", BIGC, .15, 2700), ("rare", BIGC, .17, 3200), ("never37", GG, .10, 2100), ("free", DD, .13, 2700), ("epic", FEAR, .14, 2200), ("shad38", BIGB, .16, 2700),
       ("leg", BIGC, .18, 3200), ("tied", BIG, .18, 3200), ("step", DM, .08, 1000), ("halt", GM, .04, 600), ("secret", BIG, .17, 3400), ("calm", DM, .10, 1500), ("one43", DM, .02, 400), ("sweep", BIGB, .19, 3400), ("cloud", DD, .14, 3000), ("town", DD, .11, 2600), ("look", FF, .09, 1900), ("now", BB, .11, 2200), ("jump", BIGC, .18, 3400), ("hit45", BIG, .19, 3400),
       ("kneel", BIGB, .16, 2700), ("nob46", DD, .15, 3000), ("wish", GG, .09, 2300), ("hair48", GG, .07, 2000), ("then", BB, .11, 2300), ("ever", CC, .13, 2700), ("burst", DD, .17, 3300), ("hat", FF, .09, 1800), ("late", BB, .09, 1900), ("stairs", FF, .10, 2100), ("home", DD, .12, 2700), ("soup", GG, .08, 2000), ("forty", GM, .05, 1100), ("umb", GG, .09, 2200), ("still", CC, .08, 2000),
       ("why", GM, .06, 1400), ("send", BB, .10, 2000), ("before", FF, .09, 1800), ("window", GM, .07, 1500), ("house", FF, .10, 2000), ("now55", DD, .12, 2700), ("every", BIG, .13, 2500), ("cant", GG, .11, 2500), ("after", DD, .12, 2700), ("end", GG, .07, 1700)]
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
for a0, a1, arp, step, g, v in (("hook", "rev", hi(PM), .0872, .09, "k"), ("rev", "win", hi(IN), .11, .08, "k"), ("win", "any", PG, .14, .09, "u"), ("any", "but2", hi(PC), .09, .09, "h"), ("floor", "beat", PD_, .11, .10, "k"), ("beat", "but3", hi(PC), .09, .09, "h"), ("sign", "small", PG, .16, .09, "u"), ("small", "ago", IN, .22, .06, "g"),
                                ("ago", "so5", hi(PB), .26, .06, "g"), ("so5", "morn", hi(PM), .11, .09, "k"), ("morn", "never6", hi(PF), .14, .08, "h"), ("year", "mom7", PD_, .11, .11, "k"), ("mom7", "f1", PF, .16, .09, "u"), ("f1", "man", IN, .18, .09, "k"), ("man", "thou", PM, .2, .08, "k"), ("thou", "pile", hi(PM), .0872, .11, "k"), ("pile", "ninety", PB, .11, .10, "k"), ("ninety", "turn", PG, .16, .10, "u"),
                                ("wonb", "left", hi(PC), .10, .10, "h"), ("left", "f2", PG, .18, .08, "u"), ("f2", "need", hi(IN), .12, .09, "h"), ("need", "lone", hi(PM), .0872, .09, "h"), ("lone", "tea", PB, .24, .08, "h"), ("tea", "talk", PF, .17, .09, "u"), ("talk", "f3", PC, .13, .09, "u"), ("f3", "own", hi(IN), .14, .07, "g"), ("own", "fight", hi(IN), .10, .08, "g"), ("fight", "crash", PM, .0872, .12, "k"),
                                ("shad", "hair", IN, .16, .08, "g"), ("hair", "blow", hi(PD_), .09, .09, "h"), ("she", "nob20", PM, .3, .06, "g"), ("nob20", "f4", PG, .22, .08, "u"), ("f4", "turns", hi(PD_), .10, .10, "h"), ("chase", "knot", hi(PM), .0872, .12, "k"), ("knot", "until", hi(IN), .0872, .12, "k"), ("until", "want", PG, .13, .10, "u"), ("want", "hold", hi(PD_), .08, .09, "h"), ("hold", "door", hi(PC), .07, .09, "h"),
                                ("letgo", "top", PF, .14, .09, "h"), ("top", "myth", hi(PD_), .18, .07, "h"), ("climb", "one30", PB, .0872, .10, "k"), ("for", "ask", hi(PF), .3, .06, "g"), ("flash", "river", hi(PF), .09, .08, "h"), ("swing", "snap", PM, .0872, .10, "k"), ("rare", "never37", hi(PC), .0872, .11, "k"), ("never37", "free", PG, .16, .09, "u"), ("free", "epic", hi(PD_), .10, .10, "h"), ("epic", "shad38", hi(IN), .10, .09, "g"),
                                ("shad38", "leg", PB, .0872, .11, "k"), ("leg", "step", hi(PC), .0872, .12, "k"), ("secret", "calm", hi(PD_), .06, .10, "h"), ("cloud", "town", hi(PD_), .08, .10, "h"), ("town", "look", hi(PD_), .14, .08, "h"), ("look", "now", PF, .24, .08, "h"), ("jump", "hit45", hi(PC), .0872, .12, "k"), ("nob46", "wish", hi(PD_), .0872, .11, "k"), ("wish", "hair48", hi(PG), .16, .07, "g"), ("hair48", "then", PG, .13, .09, "u"),
                                ("then", "ever", PB, .16, .09, "h"), ("ever", "burst", hi(PC), .11, .09, "h"), ("burst", "hat", hi(PD_), .08, .10, "h"), ("hat", "stairs", PF, .22, .08, "h"), ("stairs", "home", hi(PF), .15, .08, "h"), ("home", "soup", hi(PD_), .11, .10, "k"), ("soup", "forty", PG, .16, .09, "u"), ("umb", "still", PG, .14, .10, "u"), ("still", "why", PC, .13, .09, "u"),
                                ("why", "send", PM, .26, .07, "h"), ("send", "before", PB, .13, .09, "k"), ("before", "window", PF, .2, .08, "h"), ("window", "now55", hi(PF), .24, .07, "g"), ("now55", "every", hi(PD_), .11, .10, "k"), ("every", "cant", hi(PM), .0872, .11, "k"), ("cant", "after", PG, .13, .10, "u"), ("after", "end", hi(PD_), .11, .10, "h"), ("end", None, PG, .24, .07, "g")):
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
for a0, seq, g, v in (("win", [(74, .16), (79, .16), (83, .4)], .06, "f"), ("any", [(76, .13), (79, .13), (84, .5)], .06, "f"), ("sign", [(79, .2), (76, .2), (74, .4)], .05, "f"), ("ago", slow(up(HT[:4]), 1.5), .06, "f"), ("never6", [(74, .5), (69, 1.0)], .06, "f"), ("mom7", up(HT[:4]), .06, "f"), ("man", [(62, .5), (67, .9)], .06, "f"), ("turn", [(69, .4), (68, .9)], .06, "f"),
                      ("wonb", [(72, .12), (76, .12), (79, .12), (84, .4)], .07, "f"), ("lone", [(70, .5), (69, .5), (65, .9)], .06, "f"), ("tea", [(77, .16), (81, .16), (77, .4)], .05, "f"), ("nob20", [(74, .2), (79, .2), (83, .4)], .05, "f"), ("lunch", slow(up(HT[:4]), 1.1), .07, "f"), ("letgo", up(HT2[:4]), .06, "f"), ("baby", slow(up(HT[:4]), 1.2), .05, "b"), ("for", slow(up(HT[4:]), 1.0), .06, "f"),
                      ("never37", up(HT[:4]), .06, "f"), ("look", slow(up(HT[:4]), 1.2), .07, "f"), ("wish", [(79, .2), (83, .2), (86, .6)], .05, "b"), ("hair48", [(79, .16), (83, .16), (79, .16), (86, .4)], .06, "f"), ("then", slow(HT2[:4], 1.0), .07, "f"), ("late", slow(up(HT[:4]), 1.1), .07, "f"), ("stairs", up(HT2[:5]), .07, "f"), ("home", up(HT), .07, "f"), ("umb", [(79, .16), (76, .16), (79, .16), (83, .4)], .05, "f"),
                      ("why", slow(HT[:4], 1.2), .06, "f"), ("before", slow(up(HT[4:]), 1.0), .06, "f"), ("house", slow(up(HT[:4]), 1.1), .06, "f"), ("now55", up(HT2), .06, "f"), ("after", up(HT[:4]), .07, "f"), ("end", [(74, .5), (79, .9)], .04, "b")):
    x = at(a0)
    for m, ln in seq: place(music, flute(m, ln + .12, g) if v == "f" else glock(m, g), x); x += ln
for a0, seq, g in (("hook", [(38, .4), (45, .4), (50, .8)], .16), ("rev", [(46, .4), (53, .4), (58, .8)], .15), ("floor", [(38, .4), (45, .7)], .12), ("beat", [(60, .2), (67, .2), (72, .6)], .12), ("stuck", [(39, .5), (38, .9)], .14), ("so5", HT[:4], .13), ("year", HT[:5], .14), ("thou", [(50, .35), (57, .35), (62, .7)], .14), ("f2", [(43, .4), (50, .8)], .11), ("f3", [(39, .4), (45, .8)], .11), ("own", [(38, .4), (44, .8)], .13),
                   ("f4", [(50, .3), (57, .3), (62, .9)], .15), ("turns", [(38, .4), (44, .7)], .16), ("chase", HT[:4], .13), ("hold", [(60, .3), (67, .3), (72, .9)], .14), ("door", [(39, .5), (44, .8)], .13), ("myth", [(38, .5), (44, .9)], .13), ("boss", [(38, .4), (44, .4), (50, .9)], .18), ("climb", HT, .13), ("one30", HT2[:4], .13), ("laugh", [(39, .4), (45, .8)], .12), ("river", [(38, .5), (45, .5), (51, 1.0)], .17), ("again", [(39, .35), (45, .35)], .16),
                   ("rare", HT2[:4], .16), ("free", [(62, .2), (66, .2), (69, .7)], .13), ("epic", [(44, .4), (50, .8)], .13), ("shad38", HT[:5], .15), ("leg", HT2[:5], .17), ("tied", HT[4:], .16), ("secret", [(62, .15), (69, .15), (74, .9)], .19), ("sweep", [(58, .3), (65, .3), (70, .8)], .20), ("cloud", slow(HT, 1.1), .16), ("jump", HT2[:4], .17), ("hit45", [(50, .3), (62, .3), (74, .8)], .19), ("kneel", [(46, .5), (41, .9)], .16), ("nob46", HT, .15),
                   ("ever", [(60, .3), (67, .3), (72, .5)], .13), ("burst", [(62, .2), (69, .2), (74, .9)], .17), ("home", slow(HT2[:4], 1.0), .10), ("every", HT[:5], .14)):
    x = at(a0)
    for m, ln in seq: place(music, horn(m, ln + .25, g), x); place(music, horn(m - 12, ln + .25, g * .6), x); x += ln
for ns, a, b, g in (([38, 45, 50, 57], "hook", "win", .8), ([38, 44, 50], "but3", "sign", .6), ([46, 53, 58], "so5", "morn", .5), ([39, 45, 51], "f3", "own", .4), ([50, 57, 62, 66], "want", "door", .6), ([39, 45, 51], "door", "lunch", .5), ([50, 54, 57], "top", "myth", .5), ([38, 44, 50, 56], "blink", "said", .8), ([46, 53, 58, 62], "climb", "baby", .6), ([50, 53, 57], "gave", "ask", .45),
                    ([38, 44, 50], "river", "snap", .8), ([48, 55, 60, 64], "stop", "never37", .8), ([38, 44, 50, 56], "epic", "shad38", .5), ([46, 53, 58, 62], "shad38", "leg", .7), ([48, 55, 60, 67], "leg", "step", .8), ([50, 57, 62, 69], "secret", "calm", 1.0), ([50, 57, 62, 69], "sweep", "look", .9), ([48, 55, 60, 67], "jump", "kneel", .9), ([50, 57, 62, 66], "nob46", "wish", .7), ([48, 55, 60, 64], "ever", "hat", .7),
                    ([50, 57, 62], "stairs", "soup", .45), ([53, 57, 60], "window", "now55", .4), ([50, 57, 62], "now55", "every", .4)):
    choir(ns, at(a), at(b) - at(a), g * .28)
# the low string: eighth notes under everything that runs
for a0, a1, seq, step, g in (("hook", "rev", [38, 38, 50, 38], .1744, .13), ("year", "mom7", [38, 38, 45, 38], .1744, .12), ("thou", "pile", [38, 38, 50, 38], .1744, .14), ("fight", "crash", [38, 38, 50, 38, 41, 38, 43, 45], .0872, .15), ("chase", "until", [34, 34, 46, 34, 38, 38, 50, 38], .0872, .15), ("climb", "baby", [34, 34, 46, 34], .1744, .14),
                             ("river", "swing", [38, 38, 44, 38], .1744, .13), ("swing", "snap", [38, 38, 44, 38], .0872, .15), ("rare", "never37", [36, 36, 48, 36], .1744, .13), ("shad38", "leg", [34, 34, 46, 34], .1744, .15), ("leg", "step", [36, 36, 48, 36, 38, 38, 50, 38], .0872, .15), ("jump", "hit45", [36, 36, 48, 36], .0872, .16), ("every", "cant", [38, 38, 50, 38], .1744, .13)):
    tt0, k = at(a0) + 0, 0
    while tt0 < at(a1) - .05: place(music, low(seq[k % len(seq)], g, step * .9), tt0); k += 1; tt0 += step
# the beat: K = low drum, c = wooden clop, b = brush, T = big drum
for t0, t1, bpm, g, pat in (("hook", "rev", 172, .50, "TbKcTKKc"), ("rev", "win", 86, .5, "T..T"), ("win", "but2", 124, .26, "K.cb"), ("floor", "but3", 124, .36, "T.cK"), ("stuck", "sign", 90, .4, "T..T"), ("sign", "small", 124, .22, "K.cb"), ("ago", "so5", 80, .16, "K..."), ("so5", "morn", 172, .36, "KbcbKbcb"), ("morn", "never6", 112, .22, "K.cb"), ("year", "mom7", 172, .42, "TbKcKbKc"), ("mom7", "f1", 112, .24, "K.cb"),
                            ("f1", "thou", 90, .24, "K.c."), ("thou", "pile", 172, .5, "TKKcTKKc"), ("pile", "ninety", 172, .36, "KbcbKbcb"), ("ninety", "turn", 124, .26, "K.cb"), ("turn", "froze", 80, .24, "K..K"), ("wonb", "f2", 124, .26, "K.cb"), ("f2", "need", 112, .34, "T.cb"), ("need", "lone", 172, .34, "KbcbKbcb"), ("tea", "f3", 112, .22, "K.cb"), ("f3", "own", 90, .34, "T..c"), ("own", "fight", 112, .42, "T.TT"), ("fight", "crash", 172, .5, "TKTKTKTK"),
                            ("shad", "hair", 96, .26, "K.c."), ("hair", "blow", 124, .26, "K.cb"), ("nob20", "f4", 112, .2, "K.cb"), ("f4", "turns", 100, .42, "T.TK"), ("turns", "chase", 150, .46, "T.TT"), ("chase", "until", 172, .52, "TbKcTKKc"), ("until", "want", 124, .28, "K.cb"), ("want", "door", 112, .3, "T.KK"), ("door", "lunch", 100, .4, "T..T"), ("letgo", "top", 124, .26, "K.cb"), ("top", "nob26", 80, .24, "K..K"), ("boss", "climb", 90, .5, "T..T"), ("climb", "baby", 172, .46, "TbKcTKKc"),
                            ("laugh", "bonk2", 96, .36, "T..T"), ("river", "swing", 172, .46, "T.KKT.KK"), ("swing", "snap", 172, .5, "TKTKTKTK"), ("again", "stop", 172, .5, "TTTT"), ("rare", "never37", 172, .5, "TbKcTKKc"), ("never37", "free", 124, .24, "K.cb"), ("free", "epic", 124, .36, "T.cK"), ("epic", "shad38", 112, .4, "T..T"), ("shad38", "leg", 172, .5, "TbKcTKKc"), ("leg", "step", 172, .54, "TKKcTKTK"), ("slow", "halt", 72, .3, "K.K."), ("secret", "calm", 86, .55, "T.T."),
                            ("cloud", "look", 112, .44, "T.cK"), ("now", "jump", 124, .3, "K.KK"), ("jump", "hit45", 172, .54, "TKTKTKTT"), ("kneel", "nob46", 86, .5, "T..T"), ("nob46", "wish", 172, .46, "TbKcTKKc"), ("hair48", "then", 124, .24, "K.cb"), ("then", "burst", 112, .28, "K.K."), ("burst", "hat", 112, .46, "T.cK"), ("stairs", "home", 100, .2, "K..c"), ("home", "forty", 124, .30, "K.cb"), ("umb", "why", 124, .26, "K.cb"),
                            ("send", "before", 172, .34, "KbcbKbcb"), ("now55", "every", 124, .30, "K.cb"), ("every", "cant", 172, .46, "TbKcTKKc"), ("cant", "after", 172, .44, "TKKcTKKc"), ("after", "end", 124, .3, "K.cb")):
    tt0, k = at(t0) + 0, 0
    while tt0 < at(t1) - .08:
        c = pat[k % len(pat)]; h = rng.uniform(.85, 1.05)
        if c == "K": kick(tt0, g * h)
        elif c == "T": taiko(tt0, g * h)
        elif c == "c": clop(tt0, g * .6 * h)
        elif c == "b": brush(tt0, g * .4 * h)
        k += 1; tt0 += 30 / bpm
RISE = [(at(k) - ln, at(k)) for k, ln in (("rev", .4), ("beat", .3), ("thou", .3), ("own", .4), ("crash", .3), ("turns", .3), ("hold", .4), ("boss", .4), ("climb", .4), ("river", .5), ("stop", .5), ("rare", .3), ("shad38", .4), ("leg", .4), ("secret", .3), ("sweep", .5), ("jump", .3), ("hit45", .5), ("burst", .5), ("now55", .3))]
for t0, t1 in RISE:
    n = int(max(.2, t1 - t0) * SR); tt = np.linspace(0, 1, n)
    place(music, (lp(rng.standard_normal(n), 3500) * tt ** 3 * .08 + np.sin(2 * np.pi * np.cumsum(180 + 620 * tt ** 2) / SR) * tt ** 2 * .04).astype(np.float32), t0)
_tt = np.arange(N) / SR
q = at
# (time, level): the holes for the jokes, the frozen moments and the breath before the sweep
_q = [(0, 1), (q("but2") - .05, 1), (q("but2") + .1, .5), (q("floor") - .1, .5), (q("floor"), 1), (q("small"), .7), (q("small") + .9, .7), (q("small") + 1.05, .15), (q("ago") - .1, .2), (q("ago"), .9), (q("never6"), .9), (q("never6") + 1.6, .5), (q("year") - .1, .3), (q("year"), 1), (q("broom"), 1), (q("broom") + .1, .4), (q("thou") - .1, .4), (q("thou"), 1),
      (q("turn"), .8), (q("froze"), .7), (q("froze") + .4, .05), (q("hit") - .1, .05), (q("hit"), 1), (q("bonk"), 1), (q("bonk") + .04, 0), (q("wonb") - .06, 0), (q("wonb"), 1), (q("left") + .9, .9), (q("left") + 1.05, .1), (q("f2") - .1, .2), (q("f2"), 1), (q("lone"), .8), (q("talk") + .9, .9), (q("talk") + 1.4, .3), (q("f3") - .1, .3), (q("f3"), 1),
      (q("crash") + .6, 1), (q("shad"), .8), (q("hair"), 1), (q("blow"), .7), (q("out") - .06, .6), (q("out"), 0), (q("she") - .05, 0), (q("she") + .3, .6), (q("nob20"), .9), (q("f4") - .1, .5), (q("f4"), 1), (q("door"), 1), (q("lunch") - .1, .4), (q("lunch"), .8), (q("letgo"), 1), (q("nob26"), .8), (q("nob26") + .5, .1), (q("blink"), .1), (q("blink") + .15, 1),
      (q("said"), .8), (q("climb"), 1), (q("baby"), .8), (q("gave"), .8), (q("ask") - .2, .4), (q("ask"), .7), (q("laugh"), .9), (q("bonk2") - .05, .8), (q("bonk2") + .05, .04), (q("flash") - .02, .02), (q("flash"), 1), (q("river") - .1, .8), (q("river"), 1), (q("snap"), 1), (q("snap") + .08, .1), (q("again") - .02, .1), (q("again"), 1), (q("stop") - .03, 1), (q("stop") + .03, 0), (q("stop") + .28, 0), (q("stop") + .4, .8), (q("rare"), 1),
      (q("step") - .02, 1), (q("step") + .06, .1), (q("slow"), .5), (q("man40"), .7), (q("halt") - .02, .6), (q("halt") + .5, .05), (q("not"), .3), (q("secret") - .2, .02), (q("secret") - .02, .02), (q("secret"), 1), (q("calm"), .8), (q("one43") - .2, .3), (q("one43"), 0), (q("sweep") - .5, 0), (q("sweep") - .03, .2), (q("sweep"), 0), (q("sweep") + .13, 0), (q("sweep") + .16, 1),
      (q("look"), .8), (q("now") + .3, .8), (q("jump") - .06, .2), (q("jump"), 1), (q("hit45") - .02, 1), (q("hit45") + .02, 0), (q("hit45") + .13, 0), (q("hit45") + .17, 1), (q("wish") - .1, .5), (q("wish"), .8), (q("hair48") + .9, .9), (q("hair48") + 1.05, .1), (q("then") - .1, .1), (q("then"), .9), (q("burst") - .06, .3), (q("burst"), 1), (q("hat") - .1, .5), (q("hat"), .8),
      (q("home"), 1), (q("forty") - .05, 1), (q("forty") + .05, .1), (q("umb") - .1, .1), (q("umb"), 1), (q("still") + 1.0, 1), (q("why") - .1, .3), (q("why"), .8), (q("now55") - .1, .8), (q("now55"), 1), (q("after"), 1), (q("end") - .05, .9), (q("end") + .2, .6), (DUR, .8)]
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
def broomsnd(t0, ln=.42, g=.3):
    """twigs over stone: a dry scratchy brush"""
    n = int(ln * SR); u = np.linspace(0, 1, n); x = bp(rng.standard_normal(n), 1400, 7500) * (.55 + .45 * np.clip(lp(rng.standard_normal(n), 60) * 12, -1, 1))
    place(sfx, (x * np.sin(np.pi * u ** .7) * g).astype(np.float32), t0)
def needles(t0, ln, g=.12, rate=60):
    x = t0
    while x < t0 + ln:
        f = rng.uniform(3800, 7800); n = int(.05 * SR); tt = np.arange(n) / SR; place(sfx, (np.sin(2 * np.pi * f * tt) * np.exp(-tt * 90) * g * rng.uniform(.2, 1)).astype(np.float32), x); x += rng.exponential(1 / rate)
def rainfall(t0, ln, g=.14): shh(t0, ln, g, 1200, 9000)
def towerlaugh(t0, ln, g=.3):
    """a building laughs: slow deep 'ho's with stone in them"""
    giggle(t0, ln, 88, g * .9, 4.4); x = t0
    while x < t0 + ln: rumble(sfx, x, .24, g * 1.2, 38); x += 1 / 4.4
def ice(t0, g=.5): shatter(sfx, t0, g); glass(t0, g * .5, 330, 1.6)
def whoop(t0, g=.3): whoosh(sfx, t0 + .25, g); whoosh(sfx, t0 + .33, g * .6)
def tumble(t0, t1, every=.055, g=.3):
    while t0 < t1: thump(t0, g * rng.uniform(.5, 1)); yelp(t0, .14, .025, rng.uniform(420, 900)); t0 += every
# 1. the hook
place(sfx, boom(1.3, 70, 24, 2.6), .02); templebell(.02, .45); growl(.1, 1.7, .26, 44); rumble(sfx, 0, 1.8, .5, 34); wind(0, 3.8, .16); crowd(sfx, .1, 1.6, .12); dashes(e("rev") - 1.35, e("rev"), .5); clatter(sfx, e("rev") - 1.3, 26, .5, .18); cheer(sfx, e("rev") - 1.2, 1.2, .22); whoosh(sfx, e("rev"), .7); wind(e("rev"), 1.0, .3)
shimmer(e("win"), 1.0, .35, 26); birds(e("win") + .1, .6, .02); magic(e("any") + .1, .08, 400, 1800, .5); boing(e("any") + .1, .06, 260); flap(e("but2") + .7, .7, 13, .22); crickets(e("but2") + .15, 1)
whoosh(sfx, e("floor") + .2, .5)
for k in range(5): tok(e("floor") + .15 + k * .22, .4, 700 + 90 * k)
pulled(e("beat") + .25, .30); shimmer(e("beat") + .4, 1.2, .4, 30); ting(sfx, W(3, "weapon"), .2); bars(W(3, "but") + .70, .9); creak(sfx, W(3, "but") + .15, .25); chain(e("stuck") - .1, .55, .32, 34); clang(sfx, e("stuck") + .32, .4); clang(sfx, W(3, "forever"), .25); creak(sfx, e("sign") + .2, .10); tok(e("sign") + 1.0, .3, 1100)
# 2. ten years ago
wind(e("ago"), 2.6, .16); fire(sfx, e("ago"), 2.4, .08)
for k in range(3): breath(e("ago") + .3 + k * .75, .5, .16)
wind(e("so5"), 1.9, .30); snowstep(e("so5"), e("so5") + 1.0, .28, .5); growl(e("so5") + .3, 1.2, .16, 46); cloth = noise_burst(.3, 700, 6, .35); place(sfx, cloth, W(5, "to") + .1); yelp(e("morn") + .4, .2, .05, 900); yelp(e("morn") + .7, .2, .05, 1050); birds(e("morn"), 1.4, .03); wind(e("never6"), 1.7, .16)
snowstep(e("year"), e("band"), .30, .5); place(sfx, noise_burst(.25, 700, 6, .4), e("band") + .45); whoosh(sfx, e("band") + .5, .3); clink(e("mom7") + .5, .10, 1500); pop(e("mom7") + .55, .12)
# 3. floor one
steps(sfx, e("f1"), e("man"), .5, .5); place(sfx, boom(.7, 70, 30, 1.6), e("f1")); wind(e("f1"), 1.6, .12)
for x in (.1, .95, W(8, "with") - e("f1") + .05, W(8, "with") - e("f1") + .62): broomsnd(e("f1") + x, .5, .42)
for k in range(2):
    x = e("thou") + (.46, 1.0)[k]; whoop(x - .12, .8); broomsnd(x - .05, .3, .5); thump(x + .06, 1.1); thump(x + .10, .9); yelp(x + .08, .4, .07, 640 + 120 * k); yelp(x + .12, .4, .06, 820)
scream(e("pile") - .05, 1.0, .2); tumble(e("pile") + .3, e("ninety") + 1.5, .06, .4); whoosh(sfx, e("pile") + .1, .6); whoosh(sfx, e("pile") + .6, .5); yelp(e("ninety") + 1.35, .4, .08, 900); thump(e("ninety") + 1.55, 1.0); birds(e("ninety") + 1.6, .2, .03)
steps(sfx, e("turn") + .1, e("turn") + .9, .35, .5); heart(e("saw") + .1, .5); heart(e("saw") + .7, .5); creak(sfx, e("froze") + .1, .12); heart(e("froze") + .3, .35)
whoosh(sfx, e("bonk") - .15, .7); yelp(e("hit"), .35, .09, 620); tonk(e("bonk"), 1.0); thump(e("bonk"), 1.0); ting(sfx, e("bonk"), .12); thump(W(12, "head") + .55, 1.2); clatter(sfx, W(12, "head") + .6, 6, .1, .3)
shimmer(e("wonb"), 1.2, .5, 34); magic(e("wonb"), .08, 400, 1700, .5); boing(e("wonb") + .7, .07, 200); steps(sfx, e("left"), e("left") + 1.4, .27, .4); clang(sfx, e("left") + 1.0, .25); chain(e("left") + .98, .3, .2, 30); clatter(sfx, e("left") + .15, 4, .08, .3)
# 4. rare
rainfall(e("f2"), e("talk") + 1.9 - e("f2"), .13); splash(sfx, e("f2") + .1, .22, .9); drip(e("f2") + .7, .2); suckin(W(14, "an"), e("need") - W(14, "an"), .3); needles(W(14, "an") + .3, .8, .12, 30); needles(e("need"), 1.0, .34, 120); shh(e("need"), 1.0, .3, 3500, 11000); clatter(sfx, e("need"), 22, .35, .2); yelp(e("need") + .1, .3, .07, 760)
drip(e("lone") + .3, .25); drip(e("lone") + 1.2, .22); sob(e("hug") + .1, .05); thump(e("hug") + .1, .5); sob(e("hug") + .8, .05); splash(sfx, e("tea") + .3, .10, .8); bowl(e("tea") + .7, .22); mumble(e("tea") + .2, .8, .035, 300); mumble(e("talk") + .02, 1.7, .045, 310); steps(sfx, e("talk") + .3, e("talk") + 1.2, .4, .2)
# 5. epic
place(sfx, boom(.9, 60, 28, 2.4), e("f3")); whisper(sfx, e("f3"), 2.6, .10); steps(sfx, e("f3"), e("f3") + 1.0, .5, .35); magic(e("lant"), .10, 260, 900, .9); fire(sfx, e("lant"), 1.0, .14); suckin(e("own") - .05, .5, .35); growl(e("own") + .4, .7, .24, 70); whoop(e("own") + .45, .4)
for k in range(5): thump(e("fight") + .02 + k * .125, 1.0); whoosh(sfx, e("fight") + k * .125, .4); tok(e("fight") + .03 + k * .125, .3, 1200)
bighit(e("crash") - .02, 1.6); whoosh(sfx, e("crash"), .9)
for k, z in enumerate((9, 19, 29)):
    x = e("crash") + (z + 3) / 40; place(sfx, noise_burst(.4, 1100, 7, .9), x); clatter(sfx, x, 16, .10, .35); cracks(sfx, x, x + .2, 14, .5)
thump(e("crash") + 1.0, 1.1); giggle(e("shad"), 1.0, 170, .10, 6); shimmer(e("hair") + .2, 1.2, .6, 44); whoosh(sfx, e("hair") + .3, .3); ting(sfx, e("hair") + .45, .2)
breath(e("blow") + .05, .7, .16); shh(e("out") - .18, .30, .6, 600, 5000); pop(e("out") + .04, .12); place(sfx, sweep(900, 120, .5, .12), e("out") + .02); hiss(sfx, e("out") + .1, .8, .10); crickets(e("she") + 1.1, 1); mumble(e("she") + .1, .9, .03, 460)
# 6. legendary
place(sfx, boom(1.1, 80, 32, 2.6), e("f4")); templebell(e("f4"), .35); shimmer(e("f4") + .1, 1.6, .5, 40); steps(sfx, e("f4"), e("f4") + 1.2, .5, .35); chain(W(21, "a"), 1.1, .28, 26); chain(e("turns"), .8, .5, 60); roar(sfx, e("turns") + .55, 1.5, .8, 170, 70); bighit(e("turns") + .6, 1.2); shimmer(e("turns"), 1.2, .6, 44)
dashes(e("chase"), e("until"), .5); heavy(e("chase") + .1, e("knot"), .33, .7); fire(sfx, e("chase"), 1.6, .3); roar(sfx, e("chase") + .1, .9, .5, 150, 80); slither(e("chase"), 1.6, .3); whoop(e("knot") - .75, .6); chain(e("chase") + .7, .6, .2, 40)
slither(e("knot"), 1.0, .4); spin(e("knot"), .95, .4, 4, 6); chain(e("knot") + .3, .7, .2, 40); creak(sfx, e("until") + .1, .3); boing(e("until") + .3, .12, 120); growl(e("until") + .5, .9, .18, 90); yelp(e("until") + .8, .4, .05, 300)
for k in range(5): pop(e("until") + .35 + k * .2, .06)
chain(e("want") + .2, .6, .26, 26); shimmer(e("want"), 1.5, .6, 44); lie(e("hold") + .1, 1.4, .6); magic(e("hold"), .10, 300, 2400, 1.0); beamsnd(e("hold"), 1.2, .08); creak(sfx, e("door") + .05, .4); stone(e("door"), 1.3, .5); chain(e("door") + .1, 1.0, .3, 26); heart(e("lunch") + .1, .6); heart(e("lunch") + .75, .6)
clang(sfx, e("letgo") + .55, .7); chain(e("letgo") + .55, .4, .4, 50); thump(e("letgo") + .55, .8); creak(sfx, e("letgo") + .7, .2); stone(e("letgo") + .6, .6, .3); shimmer(e("letgo") + .6, .8, .3, 20)
# 7. mythic
wind(e("top"), 3.6, .22); steps(sfx, e("top"), e("top") + .9, .35, .4); place(sfx, boom(.8, 50, 26, 2.4), e("myth")); creak(sfx, e("nob26") + .1, .08); crickets(e("nob26") + .25, 1)
stone(e("blink") + .1, .35, .7); eyesnap(e("blink") + .10, 1.0, 420); splash(sfx, e("blink") + .12, .10, .3); eyesnap(e("blink") + .55, .8, 520); thump(e("blink") + .12, 1.2); thump(e("blink") + .62, 1.0); yelp(e("blink") + .62, .3, .08, 700)
bighit(e("boss") + .15, 2.0); roar(sfx, e("boss") + .3, 1.9, 1.0, 130, 52); rumble(sfx, e("boss"), 2.1, .9, 34); templebell(e("boss") + .15, .4); bighit(L1(28) + .15, 1.6); stone(L1(28) + .1, 1.1, .8); clatter(sfx, L1(28) + .15, 20, .3, .3)
growl(e("said"), 1.6, .22, 44); wind(e("climb"), e("ask") - e("climb"), .34)
for k in range(9): tok(e("climb") + .1 + k * .36, .45, 600 + 70 * (k % 3)); place(sfx, noise_burst(.08, 900, 9, .3), e("climb") + .28 + k * .36)
yelp(e("snow") + .1, .3, .06, 330); thump(e("snow") + .55, .7); steps(sfx, e("one30"), e("one30") + .7, .19, .5); breath(e("one30") + .5, .5, .16); growl(e("one30") + .5, 1.0, .18, 48); glass(e("baby"), .3, 480, 2.0); wail(e("baby") + .2, .8, 520, .035); wail(e("baby") + 1.1, .7, 560, .035)
growl(W(30, "and", 1), 1.2, .22, 46); heart(e("give") + .1, .6); heart(e("give") + .8, .6); magic(W(30, "right"), .07, 300, 1100, .5); clatter(sfx, e("gave") + .7, 2, .08, .3); thump(e("gave") + .75, .5); drip(e("for") + .6, .16)
towerlaugh(e("laugh"), 1.0, .5); whoosh(sfx, e("bonk2") + .05, .15)
for k in range(4): _x = e("flash") + k * (e("river") - e("flash") - .36) / 4; place(sfx, noise_burst(.10, 900, 11, .7), _x); (tonk(_x, .8) if k == 0 else ting(sfx, _x, .16)); whoosh(sfx, _x + .05, .4)
yelp(e("river") - .34, .5, .10, 560)
# 8. the sword and the friends
roar(sfx, e("river"), 1.4, .6, 110, 60); big_splash(e("river") + .2, .8); stone(e("river"), 1.6, .9); crackle_wall(e("river") + .1, e("river") + 1.4, .8); rumble(sfx, e("river"), 2.2, .9, 32); glass(e("pull"), .5, 240, 2.4); splash(sfx, e("pull") + .1, .5, 1.6); clatter(sfx, e("pull"), 24, .5, .3)
whoosh(sfx, e("swing") + .45, 1.2); whoosh(sfx, e("swing") + .55, 1.0); place(sfx, sweep(420, 90, .8, .3), e("swing") + .1); wind(e("swing"), 1.1, .5); bighit(e("swing") + .55, 1.4); splash(sfx, e("swing") + .5, .4, 1.2); yelp(e("swing") + .35, .6, .10, 640)
place(sfx, noise_burst(.12, 1000, 12, 1.0), e("snap")); tok(e("snap"), 1.0, 1300); clatter(sfx, e("snap") + .05, 7, .12, .4); thump(e("snap") + .2, .7)
place(sfx, sweep(120, 420, max(.3, e("stop") - e("again")), .3), e("again")); wind(e("again"), 1.4, .5); clang(sfx, e("stop"), 1.0); bighit(e("stop"), 2.2); ice(e("stop") + .02, 1.0); glass(e("stop") + .05, .7, 300, 2.6)
needles(e("rare"), .9, .28, 90); mumble(e("rare") + .1, .7, .04, 320); shimmer(e("rare"), 1.0, .5, 36); bars(e("free") + .05, .4); chain(e("free"), .5, .5, 60); shimmer(e("free") + .1, 1.0, .5, 36); steps(sfx, e("they"), e("they") + .9, .22, .5); ting(sfx, e("they") + .1, .2)
fire(sfx, e("epic"), 1.6, .2); magic(W(38, "lit"), .16, 240, 1500, .8); shimmer(W(38, "lit") + .2, 1.2, .5, 36); place(sfx, sweep(60, 160, 1.2, .5), e("shad38")); growl(e("shad38") + .1, 1.6, .4, 42); bighit(e("shad38") + 1.0, 1.6); stone(e("shad38") + .9, 1.0, .6); whisper(sfx, e("shad38"), 1.8, .14)
chain(e("leg"), 1.7, .6, 60); roar(sfx, e("leg") + .1, 1.6, .9, 170, 80); shimmer(e("leg"), 1.4, .7, 50); slither(e("leg"), 1.2, .3); clang(sfx, e("tied") + .25, .8); bighit(e("tied") + .25, 1.6); creak(sfx, e("tied") + .4, .4); roar(sfx, e("tied") + .4, .9, .5, 110, 60); cheer(sfx, e("tied") + .2, .8, .10)
# 9. secret
for x in (.05, .35, .65): thump(e("step") + x, .6); broomsnd(e("step") + x + .12, .25, .3)
for x in (.1, .82): broomsnd(e("slow") + x, .6, .55)
steps(sfx, e("man40"), e("halt") - .1, .5, .6); wind(e("man40"), 1.6, .2); towerlaugh(e("halt") - .2, .55, .5); creak(sfx, e("halt") + .6, .14); stone(e("not") + .4, .8, .4); growl(e("not"), .9, .14, 52); creak(sfx, e("not") + .5, .3)
lie(e("secret"), 1.0, 1.0); bigbell(e("secret"), .8, 1.0, 3.0); shimmer(e("secret"), 1.6, 1.0, 70); place(sfx, boom(1.4, 70, 26, 2.6), e("secret")); suckin(e("calm") - .05, max(.4, e("one43") - e("calm")), .3); breath(e("one43") + .05, .35, .14)
broomsnd(e("sweep") - .12, .4, 1.0); whoosh(sfx, e("sweep") + .06, 1.4); bighit(e("sweep") + .13, 3.0); place(sfx, boom(2.2, 60, 18, 4.0), e("sweep") + .16); wind(e("sweep") + .1, 3.4, .7); place(sfx, sweep(1500, 160, 1.4, .2), e("sweep") + .15); shimmer(e("cloud"), 1.8, .8, 60); templebell(e("cloud"), .3)
birds(e("town") + .2, 1.6, .03); crowd(sfx, e("town"), 1.2, .10); wind(e("look"), 1.5, .10); tok(e("now") + .3, .25, 900); boing(e("now") + .35, .05, 300)
dashes(e("jump"), e("jump") + .35, .8); whoop(e("jump") + .28, 1.0); place(sfx, sweep(240, 1900, max(.4, e("hit45") - e("jump") - .3), .22), e("jump") + .3); roar(sfx, e("jump") + .5, .9, .4, 140, 90); yelp(e("jump") + .5, .7, .10, 520)
tonk(e("hit45"), 1.0); bighit(e("hit45"), 2.8); clang(sfx, e("hit45"), .7); ice(e("hit45") + .1, .7); roar(sfx, e("hit45") + .3, 1.5, .8, 160, 50); zap(sfx, e("hit45") + .4, .08); zap(sfx, e("hit45") + .7, .07); thump(e("hit45") + 1.1, .8)
# 10. the wish
creak(sfx, e("kneel"), .5); stone(e("kneel"), 1.5, 1.0); roar(sfx, e("kneel"), 1.0, .35, 100, 45); bighit(e("kneel") + (e("nob46") - e("kneel")) * .72, 2.4); wood_crash(sfx, e("kneel") + (e("nob46") - e("kneel")) * .72, .5); cheer(sfx, e("nob46") - .1, 1.8, .34)
for k in range(4): clap_(e("nob46") + .2 + k * .28, .25)
growl(e("wish"), 1.0, .12, 60); shimmer(e("wish"), 1.6, .4, 30); shimmer(e("hair48") + .5, .8, .5, 34); ting(sfx, e("hair48") + .8, .18); crickets(e("hair48") + 1.1, 1); magic(e("then") + .1, .10, 250, 1500, 1.0); suckin(e("ever") - .35, .6, .3); wood_crash(sfx, e("ever") + .27, .8); bighit(e("ever") + .27, 1.6)
chain(e("burst"), .5, .7, 70); clang(sfx, e("burst") + .05, .8); ice(e("burst") + .05, .7); shimmer(e("gold"), 1.6, 1.0, 70); lie(e("gold"), 1.4, .8); beamsnd(e("gold"), 1.2, .07); stone(e("gold"), .9, .4); cheer(sfx, e("gold"), .9, .14)
place(sfx, noise_burst(.3, 900, 6, .3), e("hat") + .35); birds(e("hat") + .4, 2.4, .025); sob(e("late") + .3, .03); thump(e("stairs") + .28, .6); place(sfx, noise_burst(.25, 600, 7, .3), e("stairs") + .28); sob(e("stairs") + .6, .04)
# 11. home
cheer(sfx, e("home"), 1.4, .30); steps(sfx, e("home"), e("home") + 1.2, .16, .4); birds(e("home"), 1.0, .03); fire(sfx, e("soup"), e("umb") - e("soup"), .12); bubbles(sfx, e("soup"), e("umb") - e("soup"), 16, .10); crickets(e("forty") + .3, 1); pop(e("forty") + .4, .12); pop(e("forty") + .75, .10); boing(e("forty") + .5, .05, 140)
snowstep(e("umb"), e("still"), .33, .5); mumble(e("umb") + .1, 1.0, .035, 310); mumble(e("still"), 1.0, .05, 320)
for k in range(3): place(sfx, bp(rng.standard_normal(int(.16 * SR)), 350, 900) * np.hanning(int(.16 * SR)) * .3, e("still") + .5 + k * .18)
wind(e("why"), 1.4, .10); tumble(e("send"), e("before") - .1, .07, .35); scream(e("send"), .9, .10); broomsnd(e("before") + .2, .5, .25); creak(sfx, e("window") + .1, .08); wind(e("window"), 2.0, .14); fire(sfx, e("house"), 1.1, .06); far(e("house") + .1, .10, 2.0)
shimmer(e("now55"), 1.4, .6, 40); cheer(sfx, e("now55") + .1, 1.3, .14); flap(e("now55") + 1.1, .4, 12, .1); crowd(sfx, e("noodle"), 1.8, .14); bowl(e("noodle") + .2, .22); clink(e("noodle") + .5, .14, 1500); munch(e("noodle") + .6, 4, .2); hiss(sfx, e("noodle"), 1.6, .06); ding(e("noodle") + .02, .16)
growl(e("every"), 1.2, .12, 50); dashes(e("every"), e("cant"), .5); cheer(sfx, e("every"), 1.6, .24); clatter(sfx, e("every"), 24, .6, .16)
for k in range(2):
    x = e("cant") + (.46, .98)[k]; whoop(x - .12, .8); broomsnd(x - .05, .3, .5); thump(x + .06, 1.1); thump(x + .1, .9); yelp(x + .08, .4, .07, 660 + 130 * k); clink(x + .2, .12, 1300)
tumble(e("after"), e("after") + .5, .08, .35); giggle(e("after") + .3, .9, 260, .08, 6); giggle(e("after") + .5, .8, 520, .05, 7.5); birds(e("after") + .6, .7, .03)
_d = DUR - e("end"); broomsnd(e("end") + _d * .42, .55, .5); ting(sfx, e("end") + _d * .42 + .5, .10)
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

