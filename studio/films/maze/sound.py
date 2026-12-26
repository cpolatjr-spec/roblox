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
COLORS = {1: {"maze": OR, "move": OR}, 2: {"gates": RE, "close": RE}, 3: {"wrong": RE, "napkins": YE}, 4: {"magic": YE, "sun": OR, "faster": RE}, 5: {"common": CM, "minute": YE}, 6: {"rare": RA, "hour": YE, "over": YE}, 7: {"epic": EP, "ten": YE, "afternoon": YE}, 8: {"legendary": LG, "sun": OR, "axel": LG}, 9: {"mythic": MY, "bull": MY}, 10: {"question": YE, "squeak": YE}, 11: {"goat": YE}, 12: {"quiet": BL, "scared": BL},
          13: {"noon": RE}, 14: {"axel": LG}, 15: {"four": YE}, 16: {"wasnt": RE}, 17: {"last": YE, "fell": RE}, 18: {"back": OR}, 19: {"hate": RE, "dinner": YE}, 20: {"bull": MY, "through": RE}, 21: {"axel": LG, "shoes": YE}, 22: {"nothing": BL, "squeak": YE}, 23: {"way": YE}, 24: {"squeak": YE, "closed": RE}, 25: {"head": MY}, 26: {"ducked": YE}, 27: {"open": YE}, 28: {"tomorrow": RE}, 29: {"rare": RA, "monday": YE}, 30: {"epic": EP, "week": YE},
          31: {"legendary": LG, "summer": YE}, 32: {"bull": MY, "up": RE}, 33: {"louder": YE}, 34: {"screamed": RE}, 35: {"hundred": YE}, 36: {"dinner": YE}, 37: {"never": MY}, 38: {"mountain": MY, "run": RE}, 39: {"didnt": YE}, 40: {"opened": YE}, 41: {"secret": SC}, 42: {"sunshine": YE}, 43: {"stone": CM}, 44: {"down": OR}, 46: {"sea": BL}, 47: {"weeks": YE, "goat": YE}, 48: {"socks": OR}, 49: {"axel": LG, "plenty": YE}, 50: {"table": YE, "seat": YE}, 51: {"squeak": YE}}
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

# ---------------- score: a ticking maze (dark plucks over a low pulse), drums and brass for the Bull, warm strings and a flute for home; when the light comes out everything opens to major ----------------
WL = lambda i: ["".join(c for c in w.lower() if c.isalpha()) for w in lines[i]["text"].split()]
T_ = {"hook": 0.0, "home": W(1, "we") + .55, "night": W(1, "and"), "morn": L0(2), "set": W(2, "and"), "shut": W(2, "gates"), "maps": L0(3), "nap": W(3, "we"), "shoes": L0(4), "sun": W(4, "and"), "com": L0(5), "rare": L0(6), "lun": W(6, "my"), "epic": L0(7), "bak": W(7, "the", 1), "leg": L0(8), "drop": W(8, "but"), "best": W(8, "only"), "myth": L0(9), "four": W(9, "there"),
      "box": L0(10), "sq1": W(10, "squeak"), "dinn": L0(11), "goat": W(11, "i"), "deep": L0(12), "nov": W(12, "axel"), "then": L0(13), "ten": W(13, "ten"), "stamp": L0(14), "home2": L0(15), "sec4": W(15, "in"), "noon": L0(16), "gone": W(16, "and"), "last": L0(17), "throw": W(17, "he" if "he" in WL(17) else "she", 1 if "he" in WL(17) else 0), "fell": W(17, "then"), "clos": L0(18), "back": W(18, "and"), "said": L0(19), "miss": W(19, "i"),
      "path": L0(20), "heard": W(20, "and"), "thru": W(20, "he"), "off": L0(21), "left": L0(22), "right": W(22, "one", 1), "sq2": W(22, "squeak"), "never": L0(23), "show": W(23, "they", 1), "chase": L1(23) + .15, "foll": L0(24), "gate": W(24, "and"), "only": L0(25), "bull5": W(25, "the"), "duck": L0(26), "smash": L1(26) + .14, "open": L0(27),
      "town": L0(28), "nosun": W(28, "but"), "tom": W(28, "so"), "r2": L0(29), "mon": W(29, "there"), "e2": L0(30), "week": W(30, "there"), "l2": L0(31), "punch": W(31, "so") + .03, "sky": W(31, "the"), "summ": W(31, "there"), "up": L0(32), "ran": L0(33), "lou1": W(33, "louder"), "lou2": W(33, "louder", 1), "lou3": W(33, "louder", 2),
      "stood": L0(34), "scr": W(34, "and"), "mem": L1(34) + .1, "hund": L0(35), "way": W(35, "to"), "eve": L0(36), "real": W(36, "dinner"), "key": L0(37), "knew": W(37, "but"), "door": W(37, "never"), "mount": L0(38), "runn": L1(38) - .95, "didnt": L0(39), "wait": L1(39) + .55, "jump": L0(40) + .1, "crack": W(40, "opened") + .1, "secret": L0(41),
      "every": L0(42), "burst": W(42, "a"), "all": W(42, "and"), "light": L1(42), "stone": L0(43), "hard": W(43, "stone"), "walls": L0(44), "down": W(44, "down"), "allof": W(44, "all"), "what": L0(45), "sea": L0(46), "seen": W(46, "seen"), "weeks": L0(47), "tired": W(47, "nobody"), "goat2": W(47, "the"), "gard": L0(48), "socks": W(48, "mom"), "beach": L0(49), "mind": W(49, "the", 1), "plen": W(49, "weve"),
      "eat": L0(50), "quiet": W(50, "my"), "until": L0(51), "sq3": W(51, "squeak"), "grin": W(51, "squeak") + .62}
music = np.zeros(N, np.float32)
DM, BB, CC, GM, AA, FF, DD, GG = [38, 50, 57, 62, 65], [46, 53, 58, 62, 65], [48, 55, 60, 64, 67], [43, 55, 58, 62, 67], [45, 52, 57, 61, 64], [41, 53, 57, 60, 65], [50, 57, 62, 66, 69], [43, 50, 55, 59, 62]
FEAR, FEAR2 = [38, 44, 50, 53, 56], [39, 45, 51, 54, 57]
BIG, BIGB, BIGC = [38, 50, 57, 62, 65, 69, 74], [34, 46, 53, 58, 65, 70, 74], [36, 48, 55, 60, 67, 72, 76]
SUN, SEAC, HOME = [50, 57, 62, 66, 69, 74], [43, 55, 59, 62, 66, 71, 74], [41, 53, 57, 60, 65, 69]
SEC = [("hook", BIG, .17, 2300), ("home", FF, .09, 2000), ("night", FEAR, .15, 1600), ("morn", CC, .09, 2100), ("set", GM, .10, 1700), ("shut", DM, .11, 1100), ("maps", DM, .08, 1600), ("nap", CC, .07, 1700), ("shoes", BB, .09, 2100), ("sun", GM, .10, 1700), ("com", DM, .08, 1700), ("rare", FF, .09, 2000), ("lun", CC, .07, 1700), ("epic", GM, .10, 2000), ("bak", CC, .08, 1700), ("leg", BIGB, .13, 2700), ("drop", FEAR2, .11, 1500), ("best", BB, .08, 1700), ("myth", FEAR, .17, 1700), ("four", DM, .15, 1400),
       ("box", CC, .08, 1700), ("sq1", CC, .02, 700), ("dinn", FF, .07, 1700), ("goat", GM, .06, 1200), ("deep", FEAR, .10, 900), ("then", GM, .10, 1400), ("ten", FEAR2, .14, 1700), ("stamp", BB, .14, 2400), ("home2", BIGC, .15, 2800), ("noon", GG, .08, 1900), ("gone", FEAR, .13, 1300), ("last", GM, .10, 1600), ("throw", BB, .13, 2200), ("fell", DM, .08, 1000), ("clos", DM, .12, 1700), ("back", BIGB, .16, 2600), ("said", GM, .07, 1200), ("miss", FF, .10, 1900),
       ("path", FEAR, .12, 1200), ("heard", FEAR2, .10, 900), ("thru", FEAR, .17, 2100), ("off", GM, .08, 1200), ("left", DM, .05, 700), ("right", GM, .05, 800), ("sq2", BB, .05, 1500), ("never", BB, .10, 2000), ("show", DD, .13, 2700), ("chase", BIG, .17, 2900), ("foll", BIGC, .13, 2400), ("gate", FEAR, .14, 1300), ("only", DM, .10, 1000), ("bull5", FEAR2, .15, 1500), ("duck", FEAR, .16, 1800), ("smash", BIG, .19, 2500), ("open", CC, .05, 1200),
       ("town", BIGB, .16, 2700), ("nosun", GM, .09, 1200), ("tom", BB, .13, 2200), ("r2", BIG, .15, 2600), ("mon", GM, .10, 1400), ("e2", BIGB, .15, 2600), ("week", GM, .10, 1400), ("l2", BIGC, .18, 3000), ("sky", BIG, .19, 2900), ("summ", GM, .11, 1300), ("up", FEAR, .17, 1700), ("ran", DM, .14, 2000), ("lou2", GM, .14, 2200), ("lou3", FEAR2, .15, 2400), ("stood", BB, .13, 2200), ("scr", BIGC, .16, 3000), ("mem", GG, .02, 700), ("hund", BB, .11, 1900), ("way", CC, .12, 2300), ("eve", FF, .11, 1900), ("real", DM, .07, 900),
       ("key", GM, .09, 1400), ("knew", BB, .10, 1700), ("door", FEAR, .13, 1500), ("mount", FEAR2, .18, 2000), ("runn", FEAR, .16, 2200), ("didnt", DM, .10, 1100), ("wait", GM, .09, 1000), ("jump", BIGC, .17, 2900), ("crack", FEAR, .06, 900), ("secret", SUN, .16, 3200), ("every", GM, .11, 1900), ("burst", BIGB, .19, 3200), ("all", BIGC, .19, 3500), ("light", SUN, .20, 3800), ("stone", GG, .14, 2600), ("hard", DD, .09, 1700), ("walls", BIGB, .16, 2700), ("allof", BIGC, .16, 3000), ("what", GG, .07, 1700), ("sea", SEAC, .18, 3500),
       ("weeks", GG, .09, 2300), ("tired", GM, .05, 1200), ("goat2", GM, .04, 900), ("gard", CC, .08, 1900), ("beach", FF, .10, 2300), ("mind", GG, .09, 2200), ("plen", DD, .09, 2300), ("eat", HOME, .11, 2200), ("quiet", GG, .08, 1700), ("until", BB, .06, 1200), ("grin", SUN, .12, 2600)]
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
MZ_ = [50, 53, 57, 56, 62, 57, 53, 56]                                                 # the maze: it keeps turning back on itself
for a0, a1, arp, step, g, v in (("home", "night", PF, .15, .09, "h"), ("night", "morn", MZ_, .11, .12, "k"), ("morn", "set", PC, .13, .10, "u"), ("set", "shut", PM, .13, .08, "k"), ("maps", "nap", MZ_, .13, .10, "k"), ("nap", "shoes", PC, .16, .10, "u"), ("shoes", "sun", hi(PB), .10, .09, "h"), ("sun", "com", MZ_, .13, .09, "k"), ("com", "rare", PG, .13, .09, "u"), ("rare", "lun", PF, .11, .09, "u"), ("lun", "epic", PC, .16, .10, "u"),
                                ("epic", "bak", PM, .10, .09, "k"), ("bak", "leg", PC, .13, .10, "u"), ("leg", "drop", hi(PB), .07, .10, "h"), ("drop", "best", hi(MZ_), .10, .08, "k"), ("best", "myth", PB, .14, .08, "u"), ("box", "sq1", PC, .14, .09, "u"), ("dinn", "goat", PF, .18, .08, "u"), ("deep", "nov", hi(MZ_), .26, .06, "g"), ("then", "ten", PM, .16, .09, "k"), ("ten", "stamp", MZ_, .09, .11, "k"), ("stamp", "noon", hi(PC), .0872, .10, "h"), ("noon", "gone", PG, .15, .08, "u"),
                                ("last", "throw", PM, .13, .08, "k"), ("back", "said", PB, .0872, .11, "k"), ("miss", "path", PF, .16, .08, "u"), ("path", "heard", MZ_, .10, .11, "k"), ("off", "left", hi(MZ_), .17, .06, "g"), ("left", "sq2", MZ_, .34, .07, "g"), ("never", "show", hi(PB), .15, .08, "h"), ("show", "foll", hi(PD_), .0872, .11, "h"), ("foll", "gate", hi(PC), .0872, .10, "h"), ("town", "nosun", PB, .0872, .11, "k"), ("tom", "r2", hi(PB), .08, .09, "h"),
                                ("r2", "mon", PF, .0872, .10, "k"), ("e2", "week", PM, .0872, .10, "k"), ("l2", "punch", hi(PC), .0872, .12, "h"), ("ran", "stood", MZ_, .0872, .12, "k"), ("hund", "eve", hi(PB), .12, .09, "h"), ("eve", "real", PF, .16, .09, "u"), ("key", "knew", MZ_, .13, .08, "k"), ("every", "burst", PM, .12, .09, "h"), ("burst", "light", hi(PC), .0872, .11, "h"), ("light", "stone", hi(PD_), .07, .12, "h"), ("walls", "what", hi(PC), .0872, .11, "h"),
                                ("what", "sea", hi(PG), .16, .06, "g"), ("sea", "weeks", hi(PG), .08, .11, "h"), ("weeks", "tired", PG, .13, .10, "u"), ("gard", "beach", PC, .15, .10, "u"), ("beach", "mind", hi(PF), .0872, .09, "u"), ("mind", "eat", PG, .15, .10, "u"), ("eat", "quiet", PF, .17, .09, "u"), ("quiet", "until", hi(PG), .24, .06, "g"), ("until", "sq3", hi(PB), .3, .05, "g")):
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
for a0, seq, g, v in (("home", up(HT[:4]), .06, "f"), ("morn", [(76, .15), (79, .15), (84, .4)], .05, "f"), ("nap", [(76, .2), (72, .4)], .05, "f"), ("shoes", up(HT2[:4]), .05, "b"), ("lun", [(79, .16), (76, .16), (72, .4)], .05, "f"), ("bak", [(72, .14), (76, .14), (79, .14), (84, .4)], .05, "f"), ("box", [(79, .3), (76, .5)], .045, "f"), ("dinn", slow(up(HT[4:]), .8), .05, "f"),
                      ("deep", [(74, .3), (73, .3), (68, .9)], .05, "b"), ("noon", up(HT[4:]), .05, "f"), ("miss", slow(up(HT[:4]), .9), .06, "f"), ("never", up(HT2[:5]), .06, "f"), ("hund", slow(up(HT[:4]), 1.0), .06, "f"), ("eve", slow(up(HT[4:]), .8), .06, "f"), ("mem", [(81, .24), (79, .24), (77, .24), (74, .3)], .05, "b"), ("what", [(74, .3), (79, .5)], .05, "f"), ("sea", up(HT2), .08, "f"),
                      ("weeks", [(79, .13), (83, .13), (86, .4)], .05, "f"), ("gard", [(76, .16), (79, .16), (84, .4)], .05, "f"), ("beach", up(HT2[:5]), .05, "f"), ("eat", slow(up(HT), .9), .06, "f"), ("until", slow(up(HT[:3]), 1.1), .05, "b"), ("grin", [(86, .12), (90, .12), (93, .5)], .06, "b")):
    x = at(a0)
    for m, ln in seq: place(music, flute(m, ln + .12, g) if v == "f" else glock(m, g), x); x += ln
for a0, seq, g in (("hook", [(38, .45), (45, .45)], .16), ("night", [(38, .4), (44, .7)], .11), ("myth", [(38, .45), (39, .45), (44, .9)], .16), ("ten", [(39, .4), (45, .6)], .12), ("home2", HT2[:5], .12), ("gone", [(38, .3), (44, .6)], .11), ("back", HT[:5], .14), ("thru", [(38, .4), (44, .8)], .15), ("show", HT[:5], .13), ("chase", [(38, .3), (44, .3), (45, .3), (50, .3), (51, .3), (56, .6)], .15), ("bull5", [(39, .4), (45, .7)], .13), ("smash", [(38, .5), (44, .8)], .16),
                   ("town", HT[:5], .15), ("r2", HT2[:4], .13), ("e2", HT2[:4], .13), ("l2", HT2[:5], .16), ("sky", [(62, .3), (69, .3), (74, .9)], .15), ("up", [(38, .5), (44, .8)], .15), ("scr", [(60, .25), (67, .25), (72, .6)], .14), ("mount", [(38, .35), (39, .35), (44, .35), (45, .7)], .16), ("didnt", slow(HT[:4], 1.1), .10), ("jump", [(60, .2), (67, .2), (72, .5)], .16), ("secret", [(62, .15), (69, .15), (74, .8)], .16), ("burst", HT[:5], .16), ("light", slow(HT2[:5], 1.1), .19), ("walls", HT[:5], .13), ("allof", HT2[:5], .13), ("sea", slow(HT2[:4], 1.1), .12)):
    x = at(a0)
    for m, ln in seq: place(music, horn(m, ln + .25, g), x); place(music, horn(m - 12, ln + .25, g * .6), x); x += ln
for ns, a, b, g in (([38, 45, 50, 57], "hook", "home", .8), ([38, 44, 50], "night", "morn", .5), ([38, 44, 50, 56], "myth", "box", .7), ([38, 44, 50], "deep", "nov", .35), ([48, 55, 60, 64], "stamp", "noon", .5), ([46, 53, 58], "back", "said", .6), ([39, 45, 51], "thru", "off", .6), ([50, 57, 62, 66], "show", "chase", .5), ([38, 45, 50, 57], "chase", "foll", .7), ([39, 45, 51], "bull5", "open", .7), ([46, 53, 58, 62], "town", "nosun", .6),
                    ([50, 57, 62], "l2", "summ", .8), ([38, 44, 50], "up", "ran", .6), ([38, 45, 50], "ran", "stood", .5), ([46, 53, 58, 62], "hund", "eve", .5), ([39, 45, 51, 57], "mount", "didnt", .8), ([50, 57, 62], "didnt", "jump", .35), ([50, 57, 62, 69], "secret", "every", .7), ([46, 53, 58, 65], "every", "burst", .5), ([48, 55, 60, 67], "burst", "light", .9), ([50, 57, 62, 66, 69], "light", "hard", 1.0), ([48, 55, 60, 64], "walls", "what", .6), ([55, 59, 62, 67], "sea", "weeks", .9), ([53, 57, 60], "eat", "until", .35)):
    choir(ns, at(a), at(b) - at(a), g * .28)
# the low string: eighth notes under the fight
for a0, a1, seq, step, g in (("hook", "home", [38, 38, 44, 38], .1744, .14), ("four", "box", [38, 38, 39, 38], .22, .12), ("ten", "stamp", [39, 39, 45, 39], .1744, .12), ("back", "said", [34, 34, 46, 34], .1744, .14), ("thru", "off", [38, 38, 44, 38], .1744, .15), ("chase", "gate", [38, 38, 50, 38, 41, 38, 43, 45], .1744, .17), ("duck", "open", [39, 39, 45, 39], .1744, .15), ("town", "nosun", [34, 34, 46, 34], .1744, .15), ("r2", "mon", [41, 41, 53, 41], .1744, .14), ("e2", "week", [43, 43, 55, 43], .1744, .14), ("l2", "punch", [36, 36, 48, 36], .0872, .15),
                             ("ran", "scr", [38, 38, 50, 38, 41, 38, 43, 45], .1744, .16), ("mount", "didnt", [39, 39, 51, 39], .1744, .16), ("burst", "light", [36, 36, 48, 36, 38, 38, 50, 38], .0872, .13)):
    tt0, k = at(a0) + 0, 0
    while tt0 < at(a1) - .05: place(music, low(seq[k % len(seq)], g, step * .9), tt0); k += 1; tt0 += step
# the beat: K = low drum, c = wooden clop, b = brush, T = big drum
for t0, t1, bpm, g, pat in (("hook", "home", 172, .5, "TbKcTKKc"), ("home", "night", 115, .22, "K.cb"), ("night", "morn", 136, .4, "T.KT"), ("morn", "set", 138, .28, "KbcbKKcb"), ("set", "maps", 100, .4, "T..T"), ("maps", "nap", 138, .26, "K.cb"), ("nap", "shoes", 115, .22, "K.cb"), ("shoes", "sun", 115, .28, "K.cb"), ("sun", "com", 138, .3, "K.K."), ("com", "rare", 138, .26, "K.cb"), ("rare", "lun", 138, .28, "K.cb"), ("lun", "epic", 115, .22, "K.cb"),
                            ("epic", "bak", 138, .3, "KKcb"), ("bak", "leg", 115, .24, "K.cb"), ("leg", "drop", 172, .4, "KbcbKbcb"), ("drop", "best", 138, .36, "T.KT"), ("best", "myth", 115, .22, "K.cb"), ("myth", "box", 86, .55, "T..T"), ("box", "sq1", 115, .22, "K.c."), ("dinn", "deep", 100, .2, "K..c"), ("then", "ten", 115, .24, "K.c."), ("ten", "stamp", 138, .42, "TKcK"), ("stamp", "noon", 172, .42, "KbcbKKcb"), ("noon", "gone", 115, .22, "K.cb"), ("gone", "last", 90, .45, "T..T"),
                            ("last", "fell", 138, .3, "K.cb"), ("clos", "back", 100, .4, "T..T"), ("back", "said", 172, .46, "TbKcTKKc"), ("miss", "path", 100, .2, "K..c"), ("path", "heard", 138, .4, "T.KT"), ("thru", "off", 150, .5, "T.TT"), ("off", "left", 138, .16, "c.c."), ("never", "show", 115, .28, "K.cb"), ("show", "chase", 172, .42, "KbcbKKcb"), ("chase", "gate", 172, .54, "TbKcTKKc"), ("only", "duck", 86, .5, "T..T"), ("duck", "open", 172, .5, "TKTT"),
                            ("town", "nosun", 172, .46, "TbKcTKKc"), ("tom", "r2", 115, .36, "T.cb"), ("r2", "mon", 172, .44, "TbKcTKKc"), ("mon", "e2", 100, .3, "K..K"), ("e2", "week", 172, .44, "TbKcTKKc"), ("week", "l2", 100, .3, "K..K"), ("l2", "punch", 172, .5, "TKTKTKTT"), ("sky", "summ", 86, .55, "T..T"), ("up", "ran", 86, .55, "T..T"), ("ran", "scr", 172, .52, "TbKcTKKc"), ("hund", "eve", 115, .34, "T.cb"), ("eve", "real", 100, .2, "K..c"), ("key", "knew", 138, .28, "K.cb"),
                            ("door", "mount", 86, .42, "T..T"), ("mount", "didnt", 172, .56, "TKTKTKTT"), ("didnt", "jump", 62, .5, "T..."), ("every", "burst", 115, .34, "T.cb"), ("burst", "light", 172, .5, "TbKcTKKc"), ("light", "stone", 86, .5, "T..T"), ("stone", "walls", 115, .34, "T.cb"), ("walls", "what", 172, .4, "TbKcTKKc"), ("sea", "weeks", 86, .42, "T.KT"), ("weeks", "tired", 138, .28, "KbcbKKcb"), ("gard", "beach", 115, .24, "K.cb"), ("beach", "mind", 172, .32, "KbcbKbcb"), ("mind", "eat", 115, .26, "K.cb"), ("eat", "quiet", 100, .22, "K.cb")):
    tt0, k = at(t0) + 0, 0
    while tt0 < at(t1) - .08:
        c = pat[k % len(pat)]; h = rng.uniform(.85, 1.05)
        if c == "K": kick(tt0, g * h)
        elif c == "T": taiko(tt0, g * h)
        elif c == "c": clop(tt0, g * .6 * h)
        elif c == "b": brush(tt0, g * .4 * h)
        k += 1; tt0 += 30 / bpm
RISE = [(at(k) - ln, at(k)) for k, ln in (("night", .4), ("leg", .4), ("myth", .4), ("ten", .3), ("stamp", .3), ("back", .3), ("thru", .4), ("show", .4), ("chase", .3), ("smash", .4), ("town", .4), ("punch", .5), ("scr", .4), ("mount", .4), ("crack", .5), ("secret", .4), ("burst", .5), ("light", .6), ("walls", .4), ("sea", .5))]
for t0, t1 in RISE:
    n = int(max(.2, t1 - t0) * SR); tt = np.linspace(0, 1, n)
    place(music, (lp(rng.standard_normal(n), 3500) * tt ** 3 * .08 + np.sin(2 * np.pi * np.cumsum(180 + 620 * tt ** 2) / SR) * tt ** 2 * .04).astype(np.float32), t0)
_tt = np.arange(N) / SR
q = e_ = at
# (time, level): the holes for the jokes, the dark, the frozen hits and the quiet question
_q = [(0, 1)]
def hole(a, b, lo=.04, f=.10): _q.extend([(a - f, 1), (a, lo), (b - .06, lo), (b, 1)])
hole(e_("sq1"), e_("dinn"), .03); hole(e_("goat") + .75, e_("deep"), .1); hole(e_("sq2"), e_("never"), .02); hole(e_("punch"), e_("punch") + .13, 0, .02); hole(e_("mem"), e_("hund"), .45); hole(e_("real") + .25, e_("key"), .06); hole(e_("jump") - .45, e_("jump"), .02); hole(e_("crack"), e_("secret"), .10, .03)
hole(e_("tired") + .1, e_("gard"), .10); hole(e_("quiet") + 1.1, e_("until"), .35); hole(e_("sq3") - .1, e_("grin"), 0); _q.sort(); _q.append((DUR, 1))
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
def squeak(t0, g=.3, f=1500):
    """the shoes: rubber on a wet floor, a cheeky little chirp that bends up and down"""
    for k, (d, ln) in enumerate(((0, .13), (.15, .10))):
        n = int(ln * SR); u = np.linspace(0, 1, n); tt = np.arange(n) / SR; ff = f * (1 + (.42 if k == 0 else -.25) * np.sin(np.pi * u * .8) + .02 * np.sin(2 * np.pi * 70 * tt)); ph = np.cumsum(ff) / SR
        x = np.sin(2 * np.pi * ph) + .45 * np.sin(4 * np.pi * ph) + .2 * np.sin(6 * np.pi * ph) + .12 * bp(rng.standard_normal(n), 2000, 6000); place(sfx, (x * np.minimum(1, tt / .008) * np.clip((1 - u) * 5, 0, 1) * g * .5).astype(np.float32), t0 + d)
def squeaks(t0, t1, every=.26, g=.2, g1=None):
    x, k = t0, 0
    while x < t1: a = g if g1 is None else g + (g1 - g) * (x - t0) / (t1 - t0); squeak(x, a, 1450 * (1 + .08 * (k % 2))); x += every; k += 1
def wall(t0, ln=.5, g=.6): stone(t0, ln, g * .8); rumble(sfx, t0, ln + .2, g * .6, 40)                    # a wall slides
def slam_(t0, g=1.0): place(sfx, boom(g * 1.2, 80, 26, 1.8), t0); place(sfx, noise_burst(.3, 200, 9, g * .5), t0); clatter(sfx, t0 + .06, 8, .15, g * .12)
def crash(t0, g=1.4): bighit(t0, g); stone(t0, .8, g * .4); clatter(sfx, t0 + .05, 24, .35, g * .22); place(sfx, noise_burst(.7, 180, 5, g * .5), t0)
def bellow(t0, ln=1.2, g=.4): growl(t0, ln, g, 52); roar(sfx, t0, ln, g * .8, 130, 55)
def bolt(t0, g=.5): lightning_hit(t0, g)
# 1. the hook, the town, the maze
bellow(.02, 1.0, .5); heavy(.05, e("home"), .26, .8); dashes(0, .8, .5); stone(0, 1.0, .5); slam_(.02, .9); birds(e("home"), 1.2, .04); wind(e("home"), 1.2, .08)
wall(e("night"), .6, .8); slam_(e("night") + .5, .9); wall(W(1, "the", 1), 1.2, 1.0); slam_(L1(1) - .1, .7)
birds(e("morn"), 2.0, .04); dashes(e("morn"), e("set"), .4); crowd(sfx, e("set"), .7, .10); stone(e("set"), 1.2, .5); slam_(e("shut") + .45, 1.3); thump(e("shut") + .55, .5)
shh(e("maps") + .1, .5, .22, 2000, 8000); shh(e("maps") + .7, .4, .2, 2000, 8000); wall(W(3, "wrong") - .2, .4, .5); boing(W(3, "wrong"), .06, 200); munch(e("nap") + .1, 3, .2); shh(W(3, "napkins"), .3, .2, 2500, 8000)
shimmer(W(4, "magic") - .1, 1.0, .5, 34); magic(W(4, "magic"), .06); thump(e("sun") + .5, .4); place(sfx, sweep(900, 300, 1.2, .08), W(4, "sun")); templebell(W(4, "down"), .10)
# 2. the ranks
for k, g in (("com", .7), ("rare", .8), ("epic", .9), ("leg", 1.0)): place(sfx, boom(g, 90, 40, 1.0), e(k) + .02); ting(sfx, e(k) + .03, .22); shimmer(e(k), .8, .3, 20)
boing(W(5, "jump"), .12, 180); whoosh(sfx, W(5, "over"), .5); thump(W(5, "house") + .4, .7); ding(W(5, "minute"), .10)
dashes(W(6, "run"), e("lun") - .7, .5); whoosh(sfx, W(6, "walls"), .6); ding(W(6, "hour"), .13); whoosh(sfx, W(6, "lunch"), .5); templebell(W(6, "over") - .2, .07); crickets(W(6, "over") + .2, 1)
for k in range(9): pop(W(7, "ten") - .1 + k * .06, .10)
place(sfx, sweep(1000, 260, .9, .09), W(7, "whole")); ding(W(7, "afternoon"), .15); crowd(sfx, e("bak"), 1.8, .10)
for k in range(10): bowl(W(7, "all") + k * .09, .10)
bolt(W(8, "run"), .5); bolt(W(8, "lightning"), .9); crackle(W(8, "run"), 1.0, .2); place(sfx, sweep(1500, 90, .75, .22), W(8, "drops")); slam_(W(8, "stone"), 1.2); bolt(e("best") + .8, .3)
place(sfx, boom(1.5, 70, 22, 3.0), e("myth") + .05); clang(sfx, e("myth") + .05, .25); fire(sfx, e("myth"), 3.2, .2); bellow(W(9, "blood"), .9, .35)
for k in range(4): stomp(W(9, "four") + k * .24, .9); clang(sfx, W(9, "four") + k * .24, .12)
bellow(W(9, "bull"), 1.3, .55)
# 3. the squeak
pop(e("box") + .1, .1); creak(sfx, e("box") + .2, .08); boing(W(10, "question"), .08, 220); squeak(e("sq1") + .02, .55); crickets(e("sq1") + .45, 1); squeak(W(11, "squeak"), .45); squeak(W(11, "squeak") + .3, .45); crowd(sfx, e("dinn"), 1.2, .08); baa(W(11, "goat"), .10); munch(W(11, "goat") + .35, 2, .2)
wind(e("deep"), 2.8, .14); drip(e("deep") + .5, .3); drip(e("deep") + 1.5, .25); steps(sfx, e("deep"), e("deep") + 1.4, .4, .2); giggle(W(12, "scared"), .6, 560, .06, 8)
# 4. noon
birds(e("then"), .9, .03); rumble(sfx, W(13, "walls") - .1, 2.6, .8, 36); wall(W(13, "moved") - .1, .9, 1.0); slam_(W(13, "noon"), 1.1); scream(e("ten") + .1, .8, .10); wall(W(13, "still"), .6, .8); slam_(W(13, "inside"), 1.0)
stomp(e("stamp") + .85, 1.0); bolt(e("stamp") + .9, 1.0); crackle(e("home2"), 2.4, .3)
for k in range(8): whoosh(sfx, e("home2") + .15 + k * .28, .5); bolt(e("home2") + .15 + k * .28, .25)
ding(L1(15) - .1, .16); place(sfx, sweep(1600, 60, .8, .2), e("gone") - .2); slam_(W(16, "it", 1) + .2, 1.2)
crackle(e("last"), 1.0, .2); whoosh(sfx, e("throw") + .15, .8); thump(W(17, "gate") + .35, .8); clatter(sfx, W(17, "fell"), 8, .15, .3); thump(W(17, "fell"), 1.0)
stone(e("clos"), 2.2, .6); rumble(sfx, e("clos"), 2.0, .5, 40); dashes(e("back"), L1(18), .55); whoosh(sfx, L1(18) - .1, .8); slam_(L1(18) + .35, 1.5); breath(e("said") - .35, .6, .12); heart(e("said"), .3)
# 5. the Bull behind them
wall(e("path"), .9, 1.0); slam_(e("path") + .8, 1.0); growl(e("heard") + .1, 1.0, .3, 44); heavy(W(20, "the"), e("thru"), .42, .7); breath(W(20, "around"), .6, .3); crash(e("thru") + .24, 1.7); bellow(e("thru") + .2, 1.0, .6); heavy(e("thru") + .45, e("off"), .18, .8)
squeak(e("off") + 1.2, .3); breath(e("off"), .5, .12); heart(e("left"), .4); steps(sfx, W(22, "left") - .1, W(22, "left") + .05, .3, .5); heart(e("left") + .8, .4); drip(W(22, "nothing"), .25); steps(sfx, W(22, "right") - .1, W(22, "right") + .05, .3, .5); squeak(e("sq2") + .03, .75); shimmer(e("sq2") + .05, .9, .4, 24)
magic(e("never") + .3, .10); shimmer(e("never") + .4, 1.0, .5, 30); squeaks(e("show"), e("gate"), .33, .28); wall(e("show") + .2, .3, .8); slam_(e("show") + .47, 1.0)
for q_, g in ((.24, 1.7), (2.14, 1.8)): crash(e("chase") + q_, g); bellow(e("chase") + q_, .8, .5)
heavy(e("chase"), e("foll"), .18, .7); wall(e("chase") + .8, .6, .9); slam_(e("chase") + 1.56, 1.1); dashes(e("show"), e("gate"), .4)
slam_(e("gate") + .3, .8); pat(e("gate") + .4, e("only"), 9, .5); breath(e("only") + .2, .8, .14); heavy(e("only") + .4, e("bull5"), .42, .7); growl(e("bull5"), 1.4, .45, 44); breath(e("bull5") + .3, .6, .35); stone(e("bull5") + .9, .4, .5); stone(e("bull5") + 1.2, .4, .5)
heavy(e("duck") - .1, e("smash"), .14, .9); bellow(e("duck"), .7, .6); whoosh(sfx, e("smash") - .1, 1.0); crash(e("smash"), 2.4); wood_crash(sfx, e("smash") + .05, .9); stone(e("smash") + .8, .7, .6); clatter(sfx, e("open"), 6, .5, .12); wind(e("open"), 1.2, .06); boing(W(27, "open"), .06, 190)
# 6. the town
cheer(sfx, e("town"), 1.2, .30); dashes(e("town"), e("nosun"), .6); bellow(W(28, "him") - .2, 1.0, .5); hoot(e("nosun") + .6, .06); wind(e("nosun"), 1.6, .10); suckin(e("tom"), 1.1, .5); magic(W(28, "tomorrow"), .12, 200, 1900, .6); shimmer(W(28, "take"), 1.2, .6, 40)
for k in ("r2", "e2", "l2"): place(sfx, boom(1.0, 90, 38, 1.1), e(k)); ting(sfx, e(k) + .02, .25)
dashes(W(29, "ran"), W(29, "leg"), .7); whoosh(sfx, W(29, "up"), .8); bighit(e("mon") + .14, 1.5); yelp(e("mon") + .4, .5, .07, 520); thump(e("mon") + .9, .7)
for k in range(10): pop(e("e2") + .05 + k * .04, .08); thump(W(30, "jumped") + .1 + k * .07, .5)
crowd(sfx, W(30, "jumped"), .9, .14); bellow(e("week"), .9, .5); scream(e("week") + .15, .8, .12)
for k in range(6): thump(e("week") + .6 + k * .07, .5); whoosh(sfx, e("week") + .15 + k * .06, .3)
crackle(e("l2"), 1.2, .3); bolt(e("l2") + .3, .6); whoosh(sfx, W(31, "hit") - .1, 1.0); bighit(e("punch") + .02, 2.6); bolt(e("punch") + .13, 1.4); bolt(e("punch") + .35, .8); fire(sfx, e("sky"), 2.6, .5); roar(sfx, e("sky"), 1.2, .5, 120, 50); rumble(sfx, e("sky"), 2.0, .8, 34); crash(e("summ") + .6, 1.8); cheer(sfx, L1(31) + .1, 1.1, .28)
stone(e("up") + .1, .8, .5); stomp(e("up") + .5, 1.1); stomp(e("up") + .72, 1.2); bellow(e("up") + .55, .9, .6)
squeaks(e("ran"), e("lou1"), .26, .25, .35); squeaks(e("lou1"), e("lou2"), .26, .4, .5); squeaks(e("lou2"), e("lou3"), .24, .55, .65); squeaks(e("lou3"), e("stood"), .2, .75, .95); heavy(e("ran") + .4, e("stood"), .34, .6); baa(W(33, "goat"), .09)
# 7. the table
boing(e("stood") + .15, .10, 200); squeak(e("stood") + .66, .9); clatter(sfx, e("stood") + .66, 6, .15, .15); magic(e("stood") + .8, .10, 200, 1500, .6)
for k in range(5): squeak(e("scr") + k * .16, 1.1, 1500 + 130 * k)
glass(e("scr") + .1, .5, 400, 1.6); wind(e("mem"), 1.2, .05)
for k in range(4): ting(sfx, e("mem") + .02 + k * (L0(35) - e("mem")) / 4, .14)
whoosh(sfx, e("way") - .05, .7); magic(e("way") + .05, .12, 200, 2000, .8); shimmer(e("way"), 1.2, .6, 40); crowd(sfx, e("eve"), 1.0, .10); munch(e("eve") + .2, 4, .2); boing(e("real") + .4, .05, 180)
stone(e("key") + .1, .5, .3); creak(sfx, e("key") + .3, .12); growl(e("door"), 1.1, .35, 44); breath(e("door") + .2, .8, .3); squeak(W(37, "door") + .15, .3)
heavy(e("mount"), e("didnt"), .17, 1.0); bellow(e("mount"), 1.1, .6); rumble(sfx, e("mount"), 2.4, .8, 34); heart(e("didnt"), .6); heart(e("didnt") + 1.0, .6); heart(e("didnt") + 2.0, .7); heavy(e("didnt") + .3, e("jump") - .5, 1.14, 1.2); breath(e("wait"), 1.0, .3)
squeak(e("jump"), 1.0); whoosh(sfx, e("jump") + .1, .8); crash(e("crack"), 2.4); stone(e("crack") + .1, 1.0, .5); crackle_wall(e("crack") + .1, e("secret"), .5); rumble(sfx, e("crack") + .3, 1.3, .6, 40)
# 8. a hundred years of sunshine
place(sfx, boom(1.6, 80, 30, 2.4), e("secret") + .03); shimmer(e("secret"), 1.4, 1.0, 70); ting(sfx, e("secret") + .03, .4); lie(e("secret") + .05, 1.0, .35)
rumble(sfx, e("every"), 2.3, .8, 38); suckin(e("every") + .4, 1.5, .4); growl(W(42, "behind"), .9, .3, 48); bighit(e("burst"), 2.4); clatter(sfx, e("burst") + .1, 26, .5, .3); beamsnd(e("burst"), e("stone") - e("burst"), .16); wind(e("burst"), 3.0, .35); bighit(e("all") + .03, 2.0); place(sfx, sweep(200, 2400, 1.3, .16), e("all")); shimmer(e("light"), 2.2, 1.0, 90); lie(e("light") + .05, 1.6, .5); birds(e("light") + .8, 2.0, .05)
stone(e("stone") + .1, 1.0, .8); crackle_wall(e("stone") + .1, e("hard") + .2, .5); slam_(e("hard") + .4, 1.0); birds(e("hard") + .5, .8, .04)
rumble(sfx, e("walls"), 3.2, 1.1, 32); stone(e("walls"), 3.0, .9); slam_(e("down"), .9)
for k in range(6): slam_(e("allof") + .15 + k * .2, .5)
cheer(sfx, e("allof") + .9, 1.0, .12); gull(sfx, e("what") + .5, .06); waves(e("what"), 1.6, .06); waves(e("sea"), 2.4, .22); gull(sfx, e("sea") + .3, .09); gull(sfx, e("seen") + .5, .08); wind(e("sea"), 2.0, .10); cheer(sfx, e("seen") + .3, 1.0, .10)
# 9. after
waves(e("weeks"), 1.5, .16); cheer(sfx, e("weeks"), 1.3, .22); splash(sfx, e("weeks") + .3, .3); splash(sfx, e("weeks") + .9, .3); giggle(e("weeks") + .4, .8, 600, .06, 8); snore(e("tired") + .05, .3); crickets(e("tired") + .1, 2); baa(e("goat2") + .2, .12); baa(W(47, "right"), .10); boing(W(47, "right") + .25, .08, 170)
birds(e("gard"), 2.6, .05); giggle(e("gard") + .2, .9, 620, .06, 8); tok(W(48, "horns"), .4, 700); shh(e("socks") + .4, .4, .12, 1500, 6000)
waves(e("beach"), 3.8, .16); bolt(e("beach") + .2, .4); crackle(e("beach"), 2.0, .2); dashes(e("beach"), e("mind"), .5); splash(sfx, W(49, "every") + .2, .3); gull(sfx, e("mind"), .07); boing(e("mind") + .4, .08, 160); birds(e("plen"), 1.0, .05)
crowd(sfx, e("eat"), 1.5, .10); munch(e("eat") + .3, 4, .22); clink(W(50, "table"), .12, 1500); cheer(sfx, W(50, "table") + .1, .8, .10); steps(sfx, W(50, "shoes"), W(50, "made") + .2, .7, .15); crickets(W(50, "sound"), 1)
waves(e("until"), DUR - e("until") - .1, .16); steps(sfx, e("until") + .1, e("sq3") - .1, .42, .2); squeak(e("sq3") + .04, .9); shimmer(e("sq3") + .08, 1.0, .6, 34); gull(sfx, e("grin") + .2, .05)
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

