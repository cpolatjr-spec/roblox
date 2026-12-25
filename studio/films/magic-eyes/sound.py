"""Timeline + soundtrack for "In This Town, You Wake Up With Magic EYES".

Places the narration lines with pauses, writes timeline.js (line times, the start of every word, captions) and
renders the score + sound effects + voice mix to audio.wav.
Run: python3 films/magic-eyes/sound.py [master_gain_dB] [--timeline]   (aim for about -14.5 LUFS; it prints the loudness)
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
_PAUSE = {1: 0.12, 2: 0.18, 3: 0.18, 4: 0.2, 5: 0.2, 6: 0.25, 7: 0.4, 8: 0.15, 9: 0.2, 10: 0.35, 11: 0.45, 12: 0.35, 13: 0.12, 14: 0.5, 15: 0.85, 16: 0.2, 17: 0.3, 18: 0.4, 19: 0.25, 20: 0.4, 21: 0.6, 22: 0.6, 23: 0.6, 24: 0.15, 25: 0.45, 26: 0.25, 27: 3.2, 28: 0.2, 29: 1.35, 30: 0.9, 31: 0.6, 32: 0.3, 33: 0.4, 34: 5.2, 35: 2.6, 36: 0.9, 37: 0.6, 38: 1.2, 39: 0.3, 40: 1.4, 41: 0.25, 42: 3.1, 43: 0.4, 44: 0.35, 45: 0.3, 46: 1.25, 47: 0.8, 48: 1.6, 49: 0.3, 50: 0.6, 51: 0.3, 52: 0.25, 53: 0.5, 54: 1.2}
SEQ = [("P", 0.05, 0)] + [("L", i, _PAUSE.get(i, 0.2)) for i in range(1, len(TXT) + 1)]

YE, RE, GR, BL, PU, WH = "#ffd84a", "#ff5a50", "#7ce85a", "#62c8ff", "#c79bff", "#dbe8ff"      # gold and one colour per rank
COLORS = {1: {"magic": YE, "eyes": YE}, 2: {"green": GR, "dark": GR}, 3: {"white": WH, "walls": WH}, 4: {"blue": BL, "nothing": BL}, 5: {"purple": PU, "parking": PU}, 6: {"red": RE, "copy": RE}, 7: {"gold": YE}, 8: {"lies": YE, "glows": YE}, 9: {"lit": YE}, 10: {"hair": YE, "glowed": YE}, 11: {"closed": YE, "twice": YE}, 12: {"z": YE, "gold": YE}, 13: {"fine": YE}, 14: {"glowed": YE}, 15: {"red": RE}, 16: {"copied": RE}, 17: {"stop": RE, "gold": YE}, 18: {"bathhouse": PU, "street": PU}, 19: {"walls": WH}, 20: {"gold": YE}, 21: {"moon": RE, "eye": RE}, 22: {"look": RE}, 24: {"strongest": YE, "handsome": YE}, 26: {"gold": YE}, 27: {"lie": YE}, 28: {"nobody": RE}, 29: {"do": YE}, 30: {"armor": RE}, 31: {"closed": YE}, 32: {"scared": YE}, 33: {"no": YE}, 34: {"there": YE}, 35: {"waved": BL}, 36: {"birthday": YE}, 37: {"dont": YE, "down": RE}, 39: {"moon": RE}, 40: {"gold": YE}, 41: {"nothing": BL}, 42: {"gold": YE}, 44: {"fine": YE}, 45: {"gold": YE}, 46: {"again": YE}, 47: {"not": WH}, 50: {"delicious": YE}, 51: {"fine": YE, "twice": YE}, 53: {"normal": YE}, 54: {"gold": YE}}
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

# ---------------- score: a cheeky village band (squeeze box, nylon strings, wood clops) that trips over itself whenever Kevin yells; brass and big drums for the giant; harp when Kevin tells the truth ----------------
T_ = {"hook": 0.0, "pull": W(1, "pulls"), "mine": W(1, "mine"), "swords": L0(2), "eye": L0(3), "run1": W(3, "run"), "ran": L0(4), "sharp": L0(5), "kev": W(5, "i"), "giant": L0(6), "comes": W(6, "every"), "roar": W(6, "roars"), "stomp": W(6, "stomps"), "bell": L0(7), "scared": L0(8), "practice": W(8, "at"), "sand": W(8, "so"), "third": W(8, "i", 1), "tooth": L0(9), "faint": W(9, "kevin"), "glass": L0(10), "garden": W(10, "he", 1),
      "troll": L0(11), "smile": W(11, "and"), "run2": W(11, "run"), "time": L0(12), "wolf": L0(13), "mouths": W(13, "kevin"), "scr": W(13, "screamed"), "ears": L0(14), "left": W(14, "so"), "medal": L0(15), "shook": L0(16), "early": W(16, "the", 1), "kick": L0(17), "out": W(17, "the", 1), "words": W(17, "my"), "cart": L0(18), "foot": W(18, "and"), "legs": L0(19), "stood": L0(20), "held": W(20, "and"), "run3": L0(21), "no": W(21, "i"), "not": W(21, "not"), "stop": W(21, "time"),
      "bent": L0(22), "squint": W(22, "he"), "whis": W(22, "and", 1), "pick": W(22, "toothpick"), "look": L0(23), "never": L0(24), "meat": W(24, "it"), "hug": W(24, "and", 1), "teeth": L0(25), "work": W(25, "he", 1), "open": L0(26), "there": W(26, "between"), "angry": L0(27), "hand": L0(28), "cant": W(28, "i"), "tog": W(28, "i", 1), "climb": L0(29), "lip": W(29, "and"), "push": L0(30), "pulled": W(30, "i", 1), "nose": W(30, "and"), "town": L0(31), "run4": W(31, "run"),
      "decide": L0(32), "first": W(32, "and"), "charge": W(32, "charge"), "slow": L1(32) - .05, "sneeze": L1(32) + 1.20, "fly": L1(32) + 2.25, "flew": L0(33), "land": W(33, "and"), "ding": L1(33) - .12, "ontroll": L0(34), "one": W(34, "i", 1), "smiles": L0(35), "smiled": W(35, "the", 1), "faint2": W(35, "kevin"), "mill": L0(36), "ups": W(36, "its"), "nob": W(36, "nobody"), "clean": L0(37), "screams": W(37, "kevin"), "norun": L0(38), "next": L0(39), "pulls2": W(39, "and"), "four": L0(40), "laugh": W(40, "and")}
music = np.zeros(N, np.float32)
GG, CC, DD, EM, AM = [43, 55, 59, 62, 67], [48, 55, 60, 64, 67], [50, 54, 57, 60, 66], [40, 52, 55, 59, 64], [45, 52, 57, 60, 64]
FEAR, FEAR2 = [40, 46, 52, 55, 58], [41, 47, 53, 56, 59]
BIG, BIGC = [43, 50, 55, 59, 62, 67, 71], [48, 55, 60, 64, 67, 72, 76]
SEC = [("hook", FEAR, .14, 1700), ("pull", GG, .11, 2600), ("mine", FEAR2, .10, 1500), ("swords", CC, .10, 2200), ("eye", GG, .08, 1600), ("run1", FEAR, .13, 1900), ("ran", DD, .11, 2200), ("sharp", GG, .09, 1800), ("kev", CC, .10, 2200), ("giant", EM, .12, 1200), ("comes", FEAR, .14, 1400), ("roar", FEAR2, .18, 2200), ("bell", EM, .11, 1100), ("scared", CC, .09, 2000), ("practice", GG, .09, 2200), ("sand", DD, .10, 2200), ("third", GG, .11, 2600),
       ("tooth", CC, .08, 2200), ("faint", DD, .06, 1500), ("glass", EM, .09, 1000), ("garden", AM, .09, 1200), ("troll", FEAR, .12, 1200), ("smile", FEAR2, .13, 1700), ("run2", DD, .12, 2200), ("time", AM, .08, 1400), ("wolf", FEAR, .13, 1300), ("mouths", FEAR2, .15, 1800), ("ears", CC, .08, 1800), ("left", GG, .09, 2000), ("medal", CC, .12, 2800), ("shook", FEAR, .11, 900), ("early", FEAR2, .16, 1700), ("kick", FEAR, .16, 2000), ("out", EM, .09, 1200),
       ("cart", EM, .12, 1200), ("foot", FEAR, .15, 1500), ("legs", AM, .08, 1500), ("stood", EM, .13, 1700), ("held", BIG, .15, 2200), ("no", EM, .11, 1200), ("not", FEAR2, .17, 2000), ("bent", FEAR, .09, 800), ("whis", FEAR2, .05, 700), ("look", AM, .06, 1200), ("never", CC, .10, 1700), ("meat", GG, .08, 2000), ("hug", CC, .08, 2000), ("teeth", AM, .09, 1300), ("work", EM, .11, 1500), ("open", AM, .11, 1300), ("there", GG, .14, 2400), ("angry", EM, .11, 1200),
       ("hand", CC, .11, 1500), ("cant", AM, .09, 1100), ("tog", CC, .13, 2000), ("climb", DD, .13, 2000), ("lip", EM, .13, 1500), ("push", AM, .12, 1700), ("pulled", DD, .13, 2000), ("nose", FEAR, .12, 1400), ("town", FEAR2, .15, 2000), ("decide", EM, .10, 1000), ("first", DD, .14, 1900), ("charge", BIG, .18, 3000), ("sneeze", BIGC, .20, 3600), ("fly", BIG, .19, 3600), ("flew", BIGC, .16, 3200), ("land", DD, .13, 2600), ("ding", BIG, .15, 3000), ("ontroll", CC, .10, 2200), ("one", GG, .10, 2200),
       ("smiles", CC, .13, 2000), ("smiled", BIG, .14, 2800), ("faint2", DD, .05, 1500), ("mill", GG, .11, 2300), ("ups", CC, .09, 2000), ("nob", AM, .07, 1500), ("clean", CC, .10, 2400), ("screams", GG, .10, 2400), ("norun", BIG, .13, 2400), ("next", EM, .10, 1300), ("pulls2", FEAR, .13, 1500), ("four", FEAR2, .14, 1600), ("laugh", FEAR, .16, 1800)]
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
# arpeggios: music box (g), nylon string (u), harp (h)
PG, PC, PD, PE, PA = [55, 62, 67, 71, 67, 62], [55, 60, 64, 67, 64, 60], [54, 57, 62, 66, 62, 57], [52, 59, 64, 67, 64, 59], [52, 57, 60, 64, 60, 57]
hi = lambda p: [m + 12 for m in p]
for a0, a1, arp, step, g, v in (("pull", "mine", hi(PG), .11, .09, "h"), ("swords", "eye", PC, .17, .11, "u"), ("eye", "run1", PG, .34, .09, "u"), ("ran", "sharp", PD, .115, .11, "u"), ("sharp", "kev", PG, .2, .10, "u"), ("kev", "giant", hi(PC), .17, .08, "h"), ("bell", "scared", PE, .24, .08, "h"), ("scared", "practice", PC, .2, .10, "u"), ("practice", "sand", PG, .17, .10, "u"), ("sand", "third", PD, .15, .11, "u"), ("third", "tooth", PG, .15, .11, "u"),
                                ("tooth", "faint", hi(PC), .19, .06, "g"), ("glass", "garden", hi(PE), .3, .045, "g"), ("garden", "troll", hi(PA), .28, .05, "g"), ("run2", "time", PD, .115, .12, "u"), ("time", "wolf", PA, .24, .09, "u"), ("ears", "medal", PC, .19, .10, "u"), ("medal", "shook", hi(PG), .13, .08, "h"), ("legs", "stood", PA, .10, .09, "u"), ("stood", "held", PE, .13, .10, "h"), ("held", "run3", PG, .11, .11, "h"),
                                ("look", "never", PA, .30, .08, "u"), ("never", "meat", hi(PC), .2, .08, "h"), ("meat", "teeth", PG, .2, .09, "u"), ("teeth", "work", PA, .2, .09, "h"), ("open", "there", PA, .17, .09, "h"), ("there", "angry", hi(PG), .13, .09, "h"), ("angry", "hand", PE, .25, .10, "h"), ("hand", "cant", PC, .22, .10, "h"), ("cant", "tog", PA, .28, .10, "h"), ("tog", "climb", PC, .19, .11, "h"), ("climb", "lip", PD, .14, .11, "h"), ("push", "pulled", PA, .15, .10, "u"), ("pulled", "nose", PD, .13, .11, "u"),
                                ("first", "charge", PD, .13, .10, "h"), ("sneeze", "fly", hi(PC), .09, .10, "h"), ("fly", "flew", hi(PG), .10, .11, "h"), ("flew", "land", hi(PC), .10, .11, "h"), ("land", "ding", hi(PD), .10, .10, "h"), ("ontroll", "one", PC, .17, .10, "u"), ("one", "smiles", PG, .17, .10, "u"), ("smiles", "smiled", PC, .2, .10, "h"), ("smiled", "faint2", hi(PG), .13, .10, "h"), ("mill", "ups", PG, .16, .11, "u"), ("ups", "nob", PC, .19, .10, "u"), ("clean", "screams", PC, .14, .11, "u"), ("screams", "norun", PG, .14, .11, "u"), ("norun", "next", hi(PG), .15, .09, "h"), ("next", "pulls2", PE, .22, .08, "h")):
    tt0, k = at(a0), 0
    while tt0 < at(a1) - .05:
        m = arp[k % len(arp)]; gg = g * (1 if k % 3 == 0 else .72); place(music, uke(m, gg) if v == "u" else harp(note(m), gg) if v == "h" else glock(m, gg), tt0); k += 1; tt0 += step
# Kevin's tune: a jolly squeeze box that hops, a shy flute when he is honest, everybody together when he charges
TUNE = [(67, .17), (71, .17), (74, .34), (71, .17), (74, .17), (79, .51)]
TUNC = [(72, .17), (76, .17), (79, .34), (76, .17), (74, .17), (72, .51)]
for a0, seq, g, v in (("swords", TUNC + TUNE, .055, "x"), ("ran", [(74, .12), (78, .12), (81, .12), (78, .12), (74, .12), (69, .12), (74, .4)], .06, "x"), ("kev", TUNC, .055, "f"), ("practice", TUNE, .05, "x"), ("sand", [(74, .15), (73, .15), (74, .15), (78, .3), (74, .4)], .055, "x"), ("third", TUNE[:5] + [(83, .6)], .055, "x"), ("tooth", TUNC, .05, "b"), ("garden", [(69, .5), (72, .4), (71, .4), (69, .7)], .045, "f"), ("run2", [(74, .12), (78, .12), (81, .12), (78, .12), (74, .12), (69, .12), (74, .4)], .06, "x"), ("time", [(69, .3), (67, .3), (64, .8)], .05, "x"),
                      ("left", [(71, .25), (69, .25), (67, .6)], .05, "x"), ("medal", TUNC + [(79, .2), (84, .7)], .06, "x"), ("never", [(76, .4), (74, .4), (72, .8)], .05, "f"), ("hug", [(76, .2), (79, .2), (84, .6)], .045, "x"), ("there", [(74, .4), (79, .4), (83, 1.0)], .055, "f"), ("angry", [(71, .5), (67, .5), (64, 1.2)], .055, "f"), ("cant", [(64, .5), (67, .4), (69, .9)], .05, "f"), ("tog", [(67, .35), (72, .35), (76, .5), (79, 1.1)], .06, "f"), ("climb", [(74, .3), (78, .3), (81, .9)], .055, "f"),
                      ("fly", [(74, .3), (79, .3), (83, .6), (86, .3), (83, .3)], .075, "f"), ("fly", [(74, .3), (79, .3), (83, .6), (86, .3), (83, .3)], .055, "x"), ("flew", [(84, .3), (79, .3), (76, .3), (79, .6)], .07, "f"), ("ontroll", TUNC, .05, "x"), ("smiled", [(74, .3), (79, .3), (83, .6)], .055, "f"), ("mill", TUNE, .055, "x"), ("ups", [(76, .3), (72, .3), (67, .6)], .05, "x"), ("clean", TUNC + TUNE, .055, "x"), ("norun", [(74, .3), (79, .3), (83, .7)], .055, "f")):
    x = at(a0)
    for m, ln in seq: place(music, flute(m, ln + .12, g) if v == "f" else box(m, ln + .08, g) if v == "x" else glock(m + (0 if m > 82 else 12), g), x); x += ln
for a0, seq, g in (("hook", [(40, .5), (46, .7)], .13), ("comes", [(40, .55), (41, .55), (46, .3)], .11), ("roar", [(46, .4), (40, .9)], .13), ("smile", [(40, .3), (46, .5)], .10), ("mouths", [(41, .3), (47, .3), (53, .6)], .10), ("early", [(40, .5), (46, .8)], .13), ("kick", [(41, .35), (47, 1.0)], .12), ("foot", [(40, .5), (41, .5), (46, .7)], .11), ("held", [(55, .4), (62, .8)], .10), ("not", [(41, .3), (47, .5)], .13), ("town", [(41, .4), (47, .6)], .10), ("first", [(50, .4), (54, .4), (57, .4)], .11), ("charge", [(55, .3), (62, .8)], .13),
                   ("fly", [(55, .3), (62, .3), (67, .9)], .12), ("flew", [(60, .4), (67, 1.0)], .10), ("ding", [(55, .3), (62, .9)], .08), ("pulls2", [(40, .5), (41, .7)], .10), ("four", [(40, .3), (41, .3), (46, .4)], .12), ("laugh", [(47, .3), (52, 1.0)], .12)):
    x = at(a0)
    for m, ln in seq: place(music, horn(m, ln + .25, g), x); place(music, horn(m - 12, ln + .25, g * .6), x); x += ln
for ns, a, b, g in (([40, 46, 52], "hook", "pull", .7), ([40, 46, 52], "comes", "bell", .6), ([41, 47, 53], "smile", "run2", .4), ([40, 46, 52], "wolf", "ears", .5), ([40, 46, 52], "early", "out", .6), ([40, 46, 52], "foot", "legs", .6), ([43, 50, 55, 59], "held", "run3", .7), ([41, 47, 53], "not", "stop", .8), ([52, 55, 59], "angry", "hand", .4), ([55, 60, 64], "tog", "climb", .45), ([52, 57, 60], "lip", "push", .4), ([43, 50, 55, 59, 62], "charge", "slow", .7), ([48, 55, 60, 64, 67], "sneeze", "land", .95), ([55, 59, 62], "smiled", "faint2", .4), ([40, 46, 52], "pulls2", None, .7)):
    choir(ns, at(a), at(b) - at(a), g * .28)
# the beat, in three: K = low drum, c = wooden clop, b = brush, T = big drum
for t0, t1, bpm, g, pat in (("hook", "pull", 100, .46, "T.TT"), ("pull", "mine", 132, .3, "K.cc"), ("swords", "eye", 132, .28, "KbcbKbcc"), ("ran", "sharp", 178, .34, "KcKcKbcc"), ("sharp", "giant", 120, .22, "K.cb"), ("giant", "roar", 84, .44, "T..."), ("scared", "practice", 126, .2, "K.c."), ("practice", "third", 140, .28, "KbcbKKcc"), ("third", "tooth", 132, .3, "Kbcb"), ("troll", "run2", 92, .34, "T..K"), ("run2", "time", 184, .34, "KcKcKbcc"), ("wolf", "ears", 104, .38, "T.KK"), ("ears", "medal", 126, .22, "K.cb"), ("medal", "shook", 132, .3, "KbcbKbcc"),
                            ("early", "out", 112, .48, "T.TT"), ("cart", "legs", 92, .42, "T..T"), ("legs", "stood", 190, .26, "cccc"), ("stood", "run3", 116, .40, "T.KK"), ("not", "stop", 150, .5, "TTTT"), ("meat", "teeth", 120, .2, "K.cb"), ("tog", "climb", 100, .22, "K..c"), ("climb", "lip", 124, .30, "K.KK"), ("push", "nose", 128, .30, "KbcbKKcc"), ("town", "decide", 168, .4, "TKTK"), ("first", "charge", 116, .40, "T.KK"), ("charge", "slow", 168, .5, "TKTK"), ("sneeze", "ding", 132, .46, "T.KKT.TK"), ("ontroll", "smiles", 126, .24, "K.cb"), ("mill", "nob", 120, .28, "KbcbKbcc"), ("clean", "norun", 138, .30, "KbcbKbcc"), ("pulls2", None, 88, .46, "T..T.T")):
    tt0, k = at(t0), 0
    while tt0 < at(t1) - .08:
        c = pat[k % len(pat)]; h = rng.uniform(.85, 1.05)
        if c == "K": kick(tt0, g * h)
        elif c == "T": taiko(tt0, g * h)
        elif c == "c": clop(tt0, g * .6 * h)
        elif c == "b": brush(tt0, g * .4 * h)
        k += 1; tt0 += 30 / bpm
RISE = [(at(k) - ln, at(k)) for k, ln in (("pull", .4), ("run1", .4), ("roar", .5), ("smile", .4), ("scr", .5), ("early", .7), ("foot", .5), ("not", .5), ("there", .5), ("town", .6), ("charge", .6), ("fly", .6), ("pulls2", .5), ("laugh", .5))]
for t0, t1 in RISE:
    n = int(max(.2, t1 - t0) * SR); tt = np.linspace(0, 1, n)
    place(music, (lp(rng.standard_normal(n), 3500) * tt ** 3 * .08 + np.sin(2 * np.pi * np.cumsum(180 + 620 * tt ** 2) / SR) * tt ** 2 * .04).astype(np.float32), t0)
_tt = np.arange(N) / SR
q = at
_q = [(0, 1), (q("mine") + .25, 1), (q("mine") + .33, .15), (q("swords") - .1, .3), (q("swords"), 1), (q("run1") - .1, 1), (q("run1") - .04, .1), (q("run1") + .5, .3), (q("ran"), 1), (q("faint") + .2, 1), (q("faint") + .3, .05), (q("glass"), .3), (q("glass") + .2, 1), (q("scr") - .06, 1), (q("scr"), .05), (q("ears") - .1, .1), (q("ears"), .9), (q("out") + .45, 1), (q("out") + .55, .1), (q("words"), .5), (q("words") + .4, .5), (q("words") + .45, 0), (q("cart") - .05, 0), (q("cart"), 1), (q("run3") - .05, 1), (q("run3") + .1, .35), (q("not"), 1),
      (q("stop") - .02, 1), (q("stop") + .04, 0), (q("bent"), 0), (q("bent") + .2, .9), (q("pick") - .15, .6), (q("pick") - .08, 0), (q("look"), 0), (q("look") + .3, .9), (q("meat") - .06, 1), (q("meat"), 0), (q("meat") + .8, .1), (q("meat") + 1, .9), (q("nose") + .8, 1), (q("town") - .1, .4), (q("town"), 1), (q("run4") + .8, .8), (q("decide"), .5), (q("first"), .9), (q("slow") - .03, 1), (q("slow") + .06, 0), (q("sneeze") - .02, 0), (q("sneeze"), 1), (q("ding") - .06, 1), (q("ding"), .0), (q("ontroll") - .3, .1), (q("ontroll"), 1),
      (q("faint2"), 1), (q("faint2") + .15, .05), (q("mill"), .5), (q("mill") + .1, 1), (q("nob") + .1, 1), (q("nob") + .2, .05), (q("clean") - .1, .1), (q("clean"), 1), (DUR, 1)]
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
# 1. everybody pulls a sword
place(sfx, boom(1.3, 62, 24, 2.4), 0); roar(sfx, 0, 1.25, .42, 105, 60); growl(0, 1.2, .2, 44); yelp(.08, .9, .06)
pulled(e("pull") + .34, .22); cheer(sfx, e("pull") + .45, 1.0, .13); pop(e("mine") + .24, .2); yelp(W(1, "screamed"), .8, .16); boing(e("mine") + .3, .07, 210)
for k, m in enumerate((79, 83, 86, 83, 91, 86, 83)): place(sfx, flute(m, .22, .055), e("swords") + .1 + k * .19)
fire(sfx, W(2, "the") - .05, W(2, "he") - W(2, "the") + 1.6, .22); shh(W(2, "fire") - .1, .5, .2, 500, 5000); shh(W(2, "he") + .1, .4, .13, 2000, 8000); pop(W(2, "very") + .06, .18); pop(W(2, "very") + .22, .18); whoosh(sfx, W(2, "fast"), .13); tok(W(2, "toast") + .02, .35, 620); tok(W(2, "toast") + .20, .35, 700); munch(W(2, "toast") + .35, 3, .16)
stone(e("eye") + .25, .4, .12); pop(e("eye") + .5, .10); birds(e("eye"), 1.4, .03); ting(sfx, W(3, "everybody"), .08); ting(sfx, W(3, "smiling"), .08); mumble(W(3, "yelled"), .3, .06); yelp(e("run1"), .7, .17)
dashes(e("ran"), e("sharp") - .2, .5); yelp(e("ran") + .1, .8, .07); yelp(W(4, "my") + .1, .8, .06, 820); whoosh(sfx, W(4, "family"), .2); crickets(W(4, "watching"), 1)
boing(e("sharp") + .19, .20, 130); boing(e("sharp") + .5, .10, 150); shh(W(5, "he", 1) + .25, .25, .12, 600, 3000); shh(W(5, "he", 1) + .55, .2, .10, 600, 3000); drip(W(5, "even") + .3, .3); drip(W(5, "bit"), .3); shh(W(5, "greasy"), .3, .15, 500, 2500); shimmer(e("kev") + .2, 1.0, .25, 14)
# 2. the giant
blade(e("giant") + .05, .12, .7); blade(e("giant") + .15, .10, .7); wind(e("giant"), 1.8, .1); rattle(e("giant") + .5, 1.0, .05, 18)
stomp(e("comes") + .28, .8); stomp(e("comes") + .86, .9); roar(sfx, e("roar") - .02, .75, .55, 115, 62); growl(e("roar"), .7, .25, 44); stomp(e("stomp") + .33, 1.2); wood_crash(sfx, e("stomp") + .34, .55); scream(e("stomp") + .1, 1.0, .14); clatter(sfx, e("stomp") + .5, 16, .2, .2)
roar(sfx, e("bell"), 1.3, .35, 120, 66); ding(W(7, "you") - .05, .16); ding(W(7, "bell"), .26); templebell(W(7, "bell"), .03); wind(W(7, "nobody"), 1.2, .12); creak(sfx, W(7, "nobody") + .3, .08); ding(W(7, "why") + .1, .10)
# 3. scared of everything
birds(e("scared"), .8, .03); tok(e("scared") + .78, .16, 1500); yelp(e("scared") + .80, .5, .13); rattle(e("practice") + .1, 1.2, .07, 16)
for k in range(4): whoosh(sfx, e("practice") + .15 + k * .36, .10); tok(e("practice") + .22 + k * .36, .25, 520)
mumble(W(8, "backpack") - .1, .3, .03)
for k in range(3): whoosh(sfx, e("sand") + .06 + k * .57, .15); place(sfx, noise_burst(.16, 300, 9, .45), e("sand") + .15 + k * .57); munch(e("sand") + .17 + k * .57, 1, .18)
cheer(sfx, e("third"), 1.1, .16); giggle(e("tooth") + .1, .9, 620, .06, 7); ting(sfx, W(9, "tooth"), .15); crickets(e("faint") + .9, 1); yelp(e("faint"), .3, .10, 860); tonk(e("faint") + .80, .7); thump(e("faint") + .80, .35)
drip(e("glass") + .15, .3); pop(e("glass") + .3, .06); ting(sfx, W(10, "teeth"), .10); yelp(W(10, "teeth") + .08, .8, .10, 900); clink(W(10, "glass"), .12); crickets(e("garden"), 4); hoot(e("garden") + .35, .06); snore(e("garden") + .6, .05)
# 4. the troll and the wolf
creak(sfx, e("troll") + .05, .09); splash(sfx, e("troll") + .3, .25, .9); stomp(e("troll") + .72, .6); growl(e("troll") + .75, .6, .2, 66); creak(sfx, e("smile") + .1, .10); ting(sfx, W(11, "smiled"), .12); mumble(W(11, "yelled"), .3, .06); yelp(e("run2"), .6, .17); dashes(W(11, "so"), e("time") - .2, .5); clatter(sfx, W(11, "so"), 9, .3, .12); yelp(W(11, "so") + .2, .8, .06)
growl(e("time") + .1, .6, .08, 120); boing(W(12, "time"), .07, 160); tok(W(12, "time"), .22, 1300); tok(W(12, "time") + .25, .22, 1100); crickets(W(12, "was"), 1)
growl(e("wolf") + .1, 1.3, .28, 60); growl(W(13, "three"), .5, .18, 85); shh(e("wolf") + .1, .8, .12, 400, 3000)
for k, x in enumerate((.05, .42, .80)): growl(e("mouths") + x, .5, .22, 62 + 14 * k)
yelp(e("scr"), 1.0, .22, 900); yelp(e("scr") + .05, .9, .08, 1350)
for k in range(3): mew(e("ears") + .1 + k * .26, .06)
snowstep(W(14, "and"), W(14, "so"), .12, .4); mew(e("left") + .1, .05); snowstep(e("left"), e("medal") - .1, .13, .3)
# 5. a medal, then the giant
cheer(sfx, e("medal"), 2.0, .16); clink(e("medal") + .6, .16); ting(sfx, W(15, "medal"), .12); ting(sfx, W(15, "running"), .10)
stomp(e("shook") + .28, .9); rumble(sfx, e("shook") + .25, 1.0, .5); clatter(sfx, e("shook") + .32, 12, .15, .2); bowl(e("shook") + .62, .10); bowl(e("shook") + .95, .08); splash(sfx, e("shook") + .5, .15, .5); stomp(e("early") + .35, 1.0); stomp(e("early") + .95, 1.1); scream(e("early"), 1.3, .16); flap(e("early"), 1.3, 14, .10); roar(sfx, W(16, "early"), .7, .35, 110, 60)
whoosh(sfx, e("kick") + .15, .4); wood_crash(sfx, e("kick") + .33, .8); place(sfx, boom(1.3, 80, 26, 1.8), e("kick") + .33); place(sfx, sweep(500, 1500, 1.0, .10), e("kick") + .4); creak(sfx, e("kick") + .5, .12)
fire(sfx, e("out") - .05, .55, .3); shh(e("out") + .42, .8, .3, 1500, 8000); place(sfx, sweep(420, 160, .45, .10), e("out") + .55)
for k, m in enumerate((79, 83)): place(sfx, flute(m, .2, .055), e("words") + k * .19)
for k in range(4): clink(W(17, "forgot") + .05 + k * .12, .12, 1700 - 250 * k)
crickets(W(17, "words") - .05, 1)
wood_crash(sfx, e("cart") - .02, .35); creak(sfx, e("cart") + .4, .10); rumble(sfx, e("foot"), 1.8, .5); stone(e("foot") + .1, 1.0, .25); whoosh(sfx, e("foot") + .3, .25)
dashes(e("legs"), W(19, "theyd") + .8, .38); snowstep(e("stood"), e("stood") + .6, .15, .5); blade(e("held") + .1, .14); heart(e("held") + .4, .4); heart(e("held") + .95, .4)
mumble(W(21, "yelled"), .3, .06); yelp(W(21, "run"), .5, .17); heart(e("no"), .45); heart(e("no") + .55, .45); whoosh(sfx, e("not") + .1, .5); suckin(e("not"), e("stop") - e("not"), .4)
drip(e("stop") + .55, .14); heart(e("stop") + .75, .22)
# 6. toothpick
creak(sfx, e("bent") + .1, .10); whoosh(sfx, e("bent") + .3, .3); stomp(e("bent") + .92, .9); growl(e("squint") + .1, .5, .10, 60); shh(e("whis"), .9, .14, 300, 2200); growl(e("pick"), .5, .10, 95); crickets(e("pick") + .75, 1)
tok(W(23, "kevin", 1), .15, 1200); mumble(W(23, "was") - .25, 1.4, .035); boing(W(23, "tell"), .04, 240)
magic(e("never"), .05, 600, 1400, .8); munch(e("never") + .2, 3, .18); shimmer(W(24, "stone"), 1.0, .3, 20); boing(e("meat"), .16, 110); place(sfx, noise_burst(.2, 250, 8, .3), e("meat")); drip(W(24, "meatball") + .3, .25)
for k in range(3): place(sfx, sweep(230, 250, .3, .02), W(24, "hundred") + k * .3)
for k in range(3): pop(e("hug") + .05 + k * .14, .10)
place(sfx, noise_burst(.18, 250, 8, .25), e("hug") + .6); birds(e("teeth"), 1.0, .03)
_d = (W(25, "he", 1) - W(25, "he")) / 3
for k in range(3): place(sfx, boom(.7, 90, 40, .5), W(25, "he") + k * _d); clang(sfx, W(25, "he") + k * _d, .06)
for k in range(5): tok(e("work") + .1 + k * .3, .3, 900 + 120 * (k % 2))
yelp(e("work") + .2, .9, .06)
# 7. the bell
creak(sfx, e("open") + .5, .14); growl(e("open") + .55, .7, .16, 60); ding(W(26, "and", 1) + .1, .12); shimmer(e("there") + .1, 1.6, .5, 40); bell(sfx, W(26, "bell") - .05, .16); ding(W(26, "bell") + .2, .16)
wail(e("angry") + .1, .7, 110, .07); drip(e("angry") + .8, .4)
for k in range(4): ding(W(27, "he", 1) + .2 + k * .39, .12)
wind(W(27, "for"), 1.4, .12); wail(W(27, "years"), .8, 95, .07)
whoosh(sfx, e("hand") + .3, .2); rattle(W(28, "kevin"), .7, .10, 24); mumble(e("cant"), .9, .035, 460); drip(e("cant") + .85, .25); shimmer(W(28, "together") - .1, 1.0, .35, 24); snowstep(L1(28) + .15, e("climb") - .05, .2, .5)
for k in range(8): tok(e("climb") + .05 + k * .15, .2, 420 + 60 * (k % 3))
thump(e("lip") + .33, .4); wind(e("lip"), 2.5, .10); growl(W(29, "teeth"), .8, .10, 52)
for k in range(2): creak(sfx, e("push") + .1 + k * .45, .13); tok(e("push") + .3 + k * .45, .3, 640)
creak(sfx, e("pulled") + .1, .16); ding(W(30, "moved") - .15, .22); clang(sfx, W(30, "moved") - .15, .12); shh(e("nose") + .7, .45, .2, 500, 3500); shh(W(30, "twitch") - .05, .55, .3, 500, 4000); suckin(W(30, "twitch") + .1, .8, .25)
crowd(sfx, e("town"), 1.0, .2); scream(e("run4"), 1.0, .26); snowstep(e("run4"), e("decide"), .07, .6)
rattle(e("decide"), .6, .06, 16); heart(W(32, "looked", 1), .35); heart(W(32, "teeth"), .35); magic(e("first") + .3, .05, 300, 900, 1.0); heart(W(32, "life"), .45)
yelp(e("charge"), .8, .22, 620); roar(sfx, e("charge"), .7, .12, 330, 420); place(sfx, boom(1.1, 100, 32, 1.4), e("charge") + .22); clang(sfx, e("charge") + .22, .25)
# slow motion: only a heartbeat, then everything at once
heart(e("slow") + .25, .30); heart(e("slow") + .80, .30)
place(sfx, boom(1.7, 90, 24, 3.2), e("sneeze")); shh(e("sneeze"), 1.1, .9, 300, 6000); roar(sfx, e("sneeze"), .8, .45, 200, 90); clang(sfx, e("sneeze"), .35); bell(sfx, e("sneeze") + .02, .2); wind(e("fly"), 1.7, .22); whoosh(sfx, e("fly") + .2, .3); shimmer(e("fly"), 1.6, .6, 46)
for k in range(5): ding(e("flew") + .1 + k * .3, .10)
whoosh(sfx, e("flew") + .5, .3); whoosh(sfx, e("land") + .2, .35); crowd(sfx, e("flew"), 1.4, .12)
bigbell(e("ding"), .75, 1.6, 4.2); bell(sfx, e("ding"), .30); clang(sfx, e("ding"), .12); flap(e("ding") + .05, 1.0, 14, .07)
# 8. one o'clock
place(sfx, sweep(900, 260, .5, .10), e("ontroll") - .02); thump(e("ontroll") + .5, .9); boing(e("ontroll") + .52, .16, 110); growl(W(34, "what"), .5, .07, 130); ting(sfx, W(34, "one"), .10); giggle(W(34, "one") + .35, .6, 180, .06, 6)
wail(e("smiles") + .1, 1.0, 105, .05); shimmer(e("smiled"), 1.1, .5, 34); ting(sfx, W(35, "smiled") + .05, .22); yelp(e("faint2") - .02, .25, .08, 860); tonk(e("faint2") + .72, .7); thump(e("faint2") + .72, .35)
stomp(e("mill") + .1, .5); creak(sfx, e("mill") + .3, .12); thump(e("ups") - .15, 1.0); wood_crash(sfx, e("ups") - .15, .2); creak(sfx, e("ups") + .3, .14); boing(W(36, "down"), .08, 170); crickets(e("nob") + .2, 2); place(sfx, sweep(900, 1250, .25, .03), W(36, "tell")); place(sfx, sweep(1250, 950, .25, .03), W(36, "tell") + .28)
for k in range(20): shh(e("clean") + .05 + k * .20, .15, .16, 1500, 7000)
bubbles(sfx, W(37, "for"), 1.6, 26, .06); 
for k in range(3): ting(sfx, W(37, "takes") + k * .3, .07)
yelp(e("screams") + .1, .7, .14, 820); yelp(e("screams") + .75, .7, .13, 880); shimmer(e("norun"), .9, .3, 18)
# 9. the next sword
wind(e("next"), 5.5, .12); snowstep(e("next"), e("next") + 1.2, .22, .4); birds(e("next"), .8, .02); pulled(e("pulls2") + .45, .26); place(sfx, boom(1.1, 64, 24, 2.2), e("pulls2") + .5)
for k in range(4): clink(e("four") + .10 + k * .13, .16, 1500 + 160 * k)
place(sfx, boom(1.0, 60, 26, 1.6), W(40, "points") + .1); growl(W(40, "points") + .1, .6, .16, 50); giggle(e("laugh") + .02, 1.6, 150, .24, 7.5); giggle(e("laugh") + .05, 1.5, 300, .10, 7.5); mumble(DUR - .85, .3, .05, 600)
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
                "-filter_complex", "[1]asplit=2[v][vk];[0][vk]sidechaincompress=threshold=0.04:ratio=6:attack=20:release=350[m];"
                f"[m]volume=0.66[mm];[2]volume=0.46[s];[v]volume=1.25[vv];[mm][s][vv]amix=inputs=3:normalize=0,volume={gain}dB,alimiter=limit=0.89:level=false[o]",
                "-map", "[o]", "-ar", "48000", "-ac", "2", f"{FD}/audio.wav"], check=True)
out = subprocess.run(["ffmpeg", "-nostdin", "-i", f"{FD}/audio.wav", "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr
print("loudness", [l for l in out.splitlines() if "I:" in l][-1].strip())

