"""Timeline + soundtrack for "In This Town, Presents Open YOU" (copied from wizard-wand and edited for this film).

Places the narration lines with pauses and story beats, writes timeline.js (line times, beats, word captions) and
renders the score + sound effects + voice mix to audio.wav.
Run: python3 films/presents-open-you/sound.py [master_gain_dB]   (aim for about -14.5 LUFS; it prints the loudness)
"""
import json
import os
import subprocess
import sys

import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt, fftconvolve

FD = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(FD, "..", "..")
VD = FD
SR = 48000
rng = np.random.default_rng(9)
META = {m["i"]: m for m in json.load(open(f"{FD}/lines.json"))}

# (kind, value, pause_after). L = narration line, B = beat marker at the current time, P = extra pause.
_PAUSE = {1: .08, 4: .05, 5: .05, 7: .06, 8: .1, 11: .05, 13: .1, 14: .12, 15: .08, 16: .08, 17: .06, 18: .1, 19: .06, 20: .35, 21: .1, 22: .22, 23: .12, 25: .1, 26: .05}
SEQ = [("L", i, _PAUSE.get(i, 0.03)) for i in range(1, 28)] + [("P", 0.75, 0)]

R_, Y_, C_, G_, P_, O_, K_ = "#ff4a3d", "#ffd23f", "#7fe9ff", "#4dff7a", "#ff8ad8", "#ff9a3c", "#b9a6ff"
COLORS = {1: {"never": R_, "present": G_, "own": Y_, "name": Y_, "opens": R_, "you": R_},
  2: {"baker": Y_, "ribbons": R_, "dragged": R_, "inside": R_}, 3: {"mailman": C_, "tin": O_, "toy": O_, "window": Y_},
  4: {"teacher": P_, "shook": Y_, "back": R_}, 5: {"christmas": G_, "eve": G_, "black": K_, "box": K_, "snow": C_, "milo": Y_, "best": G_, "friend": G_},
  6: {"wobbly": O_, "little": P_, "kid": P_}, 7: {"milo": Y_, "ribbon": R_, "snapped": R_, "jaws": R_, "swallowed": R_, "whole": R_},
  8: {"folding": K_, "shut": K_, "jumped": G_}, 9: {"crashed": R_, "toy": Y_, "factory": Y_, "city": C_},
  10: {"candy": R_, "cane": R_, "cranes": R_, "rivers": C_, "glitter": P_, "teddy": O_, "bears": O_, "giant": Y_, "scissors": Y_},
  11: {"milo": Y_, "tied": R_, "conveyor": O_, "belt": O_, "wrapping": R_, "machine": R_}, 12: {"ran": G_, "steel": C_, "arms": C_, "slammed": R_},
  13: {"slid": G_, "milos": Y_, "hand": Y_, "plastic": R_}, 14: {"shelf": O_, "hundred": Y_, "feet": Y_, "vanished": R_, "toys": O_, "empty": R_, "spot": R_, "name": R_},
  15: {"gift": K_, "maker": K_, "dropped": R_, "ten": Y_, "feet": Y_, "ribbons": R_, "arms": R_}, 17: {"ribbons": R_, "legs": R_, "plastic": O_, "chest": R_},
  18: {"tiny": P_, "christmas": G_, "tree": G_, "nothing": R_}, 19: {"nobody": R_, "present": G_}, 20: {"froze": C_},
  21: {"one": Y_, "hand": Y_, "red": R_, "scarf": R_, "bow": R_, "merry": G_, "christmas": G_}, 23: {"mask": K_, "cracked": R_, "coat": K_, "open": Y_, "little": P_, "boy": P_},
  24: {"scarf": R_, "toy": O_, "breath": C_}, 25: {"plastic": O_, "skin": G_, "flew": C_, "snow": C_}, 26: {"no": G_, "black": K_, "box": K_, "again": G_},
  27: {"christmas": G_, "extra": Y_, "kid": Y_, "first": P_, "present": P_, "his": Y_, "name": Y_}}

RAWW = json.load(open(f"{FD}/adam-words.json"))
WMAP = json.load(open(f"{FD}/voice/wordmap.json"))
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
        w = [0.35 + sum(c.isalpha() for c in x) * 0.11 for x in words]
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
for i in sorted(lines):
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



# ---------------- story events, shared with story.js / engine.js through BEATS ----------------
EV = {"hook": L0(1), "name": W(1, "with"), "opensyou": W(1, "because"), "baker": L0(2), "shot": W(2, "ribbons"), "drag": W(2, "dragged"),
      "mail": L0(3), "tin": W(3, "now"), "teacher": L0(4), "back": W(4, "it"), "eve": L0(5), "land": W(5, "lands"), "tag": W(5, "this"), "milo": W(5, "milo"), "friend": W(5, "my"),
      "letters": L0(6), "kid": W(6, "like"), "pull": L0(7), "jaws": W(7, "the", 1), "snap": W(7, "snapped"), "swallow": W(7, "swallowed"),
      "fold": L0(8), "jump": W(8, "so"), "crash": L0(9), "city": W(9, "as"), "cranes": L0(10), "glitter": W(10, "rivers"), "bears": W(10, "teddy"),
      "belt": L0(11), "machine": W(11, "heading"), "ran": L0(12), "steel": W(12, "steel"), "slam": W(12, "slammed"), "around": W(12, "all"),
      "slide": L0(13), "grab": W(13, "grabbed"), "plastic": W(13, "it"), "shelf": L0(14), "vanished": W(14, "everyone"), "toys": W(14, "turned"), "empty": W(14, "and"), "myname": W(14, "with"),
      "maker": L0(15), "drop": W(15, "dropped"), "ten": W(15, "ten"), "arms": W(15, "with"), "v1": L0(16), "legs": L0(17), "feet": W(17, "my", 1), "chest": W(17, "then"),
      "behind": L0(18), "tree": W(18, "a"), "nothing": W(18, "with"), "said": L0(19), "gave": W(19, "gave"), "froze": L0(20), "onehand": L0(21), "scarf": W(21, "i", 1), "bow": W(21, "tied"),
      "held": W(21, "held"), "merry": W(21, "merry"), "forme": L0(22), "mask": L0(23), "crack": W(23, "cracked"), "coat": W(23, "his", 1), "boy": W(23, "and"), "just": W(23, "just"),
      "puton": L0(24), "breath": W(24, "and"), "skin": L0(25), "flew": W(25, "and"), "out": W(25, "out"), "snow": W(25, "into", 1), "never": L0(26), "again": W(26, "on"),
      "home": L0(27), "extra": W(27, "theres"), "first": W(27, "and"), "hisname": W(27, "has"), "end": L1(27)}
beats.update({k: round(v, 3) for k, v in EV.items()})
with open(f"{FD}/timeline.js", "w") as f:
    f.write("// Generated by sound.py: narration line times, story beats and word captions.\n")
    f.write(f"export const DURATION = {DUR};\nexport const LINES = {json.dumps(lines)};\nexport const BEATS = {json.dumps(beats)};\n")
    f.write(f"export const CAPTIONS = {json.dumps(caps)};\n")
print("events", {k: round(v, 2) for k, v in EV.items()})
E_ = beats

# ---------------- score ----------------
music = np.zeros(N, np.float32)
WONDER, WONDER2 = [41, 53, 57, 60, 64, 69], [43, 55, 59, 62, 66, 71]
MYST, MYST2 = [38, 50, 53, 57, 62], [36, 48, 51, 55, 58]
OMEN, VILL, SAD = [33, 45, 48, 51, 54], [37, 44, 49, 52, 55], [38, 50, 53, 57, 60]
TENSE, RUN, DEEP = [38, 45, 50, 53], [40, 47, 52, 55, 59], [31, 43, 46, 50, 55]
HERO, HERO2, HOME = [36, 48, 55, 60, 64, 67], [41, 53, 57, 60, 65, 69], [43, 55, 59, 62, 67, 71]
cues = [(0, E_["baker"], OMEN, .09, 1300), (E_["baker"], E_["eve"], MYST, .09, 1300), (E_["eve"], E_["letters"], MYST2, .08, 1700), (E_["letters"], E_["jaws"], OMEN, .08, 1000),
        (E_["jaws"], E_["crash"], TENSE, .11, 1500), (E_["crash"], E_["belt"], WONDER, .1, 2400), (E_["belt"], E_["ran"], OMEN, .1, 1300), (E_["ran"], E_["grab"], RUN, .11, 1900),
        (E_["grab"], E_["shelf"], SAD, .08, 1000), (E_["shelf"], E_["maker"], MYST, .1, 1300), (E_["maker"], E_["behind"], VILL, .12, 1000), (E_["behind"], E_["onehand"], SAD, .09, 1300),
        (E_["onehand"], E_["mask"], WONDER2, .08, 1700), (E_["mask"], E_["puton"], SAD, .1, 1900), (E_["puton"], E_["skin"], HERO2, .1, 2300), (E_["skin"], E_["never"], HERO, .12, 2900),
        (E_["never"], DUR, HOME, .11, 2700)]
for t0, t1, ns, amp, cut in cues:
    place(music, pad(ns, max(0.5, t1 - t0), amp, cut), t0)
def plink(f, g):
    n = int(1.6 * SR); tt = np.arange(n) / SR; e = np.exp(-tt * 3.2) * np.minimum(1, np.arange(n) / (0.004 * SR))
    return ((np.sin(2 * np.pi * f * tt) + 0.35 * np.sin(2 * np.pi * f * 3.01 * tt) * np.exp(-tt * 5)) * e * g).astype(np.float32)
# a music-box tune (original): minor and crooked for the box, major for the ending
CROOK, BRIGHT = [69, 72, 76, 75, 72, 69, 68, 71], [74, 79, 83, 81, 79, 78, 79, 86]
for a0, a1, arp, step, g in ((0.0, E_["eve"], CROOK, 0.21, .05), (E_["eve"], E_["jaws"], CROOK, 0.28, .045), (E_["crash"], E_["belt"], [77, 81, 84, 89, 84, 81], 0.16, .05),
                             (E_["shelf"], E_["maker"], CROOK, 0.32, .045), (E_["behind"], E_["froze"], [74, 77, 81, 77], 0.34, .045), (E_["onehand"], E_["forme"], [74, 79, 83, 79], 0.27, .045),
                             (E_["puton"], E_["never"], [72, 76, 79, 84, 88, 84, 79, 76], 0.16, .055), (E_["never"], DUR - .4, BRIGHT, 0.2, .055)):
    tt0, k = a0, 0
    while tt0 < a1:
        place(music, plink(note(arp[k % len(arp)]), g), tt0); k += 1; tt0 += step
def sleigh(t0, t1, step, g):
    k = 0
    while t0 < t1:
        n = int(.12 * SR); u = np.arange(n) / SR
        place(music, sum(np.sin(2 * np.pi * f * u) for f in (5200, 6100, 7300)) * np.exp(-u * 40) * g * (1 if k % 2 == 0 else .55), t0); k += 1; t0 += step
sleigh(E_["eve"], E_["letters"], .21, .012); sleigh(E_["crash"], E_["belt"], .16, .012); sleigh(E_["skin"], DUR - .5, .2, .013)
for t0, t1, bpm, g in ((0.0, E_["eve"], 100, .1), (E_["jaws"], E_["crash"], 140, .11), (E_["belt"], E_["grab"], 150, .13), (E_["drop"], E_["behind"], 120, .12), (E_["skin"], E_["never"], 132, .1)):
    tt0 = t0
    while tt0 < t1:
        place(music, boom(g, 60, 40, 0.6), tt0); tt0 += 60 / bpm
for t0, t1 in ((E_["name"], E_["opensyou"]), (E_["letters"], E_["snap"]), (E_["empty"], E_["drop"]), (E_["feet"], E_["behind"]), (E_["bow"], E_["merry"]), (E_["skin"], E_["out"])):
    n = int(max(.2, t1 - t0) * SR); tt = np.linspace(0, 1, n)
    place(music, (lp(rng.standard_normal(n), 3500) * tt ** 3 * .08 + np.sin(2 * np.pi * np.cumsum(180 + 620 * tt ** 2) / SR) * tt ** 2 * .04).astype(np.float32), t0)
for k in (E_["opensyou"], E_["snap"], E_["crash"], E_["drop"], E_["froze"], E_["crack"], E_["out"]):
    i = int((k - 0.12) * SR); music[i:i + int(0.12 * SR)] *= np.linspace(1, 0.05, int(0.12 * SR))
_tt = np.arange(N) / SR
music *= np.interp(_tt, [0, E_["froze"] - .05, E_["froze"], E_["onehand"], E_["merry"], E_["forme"], E_["mask"], DUR], [1, 1, .12, .7, .8, .35, 1, 1]).astype(np.float32)
i = int((DUR - .5) * SR); music[i:] *= np.linspace(1, 0, N - i).clip(0, 1)
music = reverb(music, 3.2, 0.4)

# ---------------- sound effects ----------------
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
def paper(t0, ln=.5, g=.14):
    """wrapping paper crackling"""
    x = t0
    while x < t0 + ln:
        place(sfx, noise_burst(.05, 1600, 9, g * rng.uniform(.3, 1)), x); x += rng.exponential(.035)
def ribbon(t0, g=.13):
    """a ribbon whipping through the air"""
    whoosh(sfx, t0, g); place(sfx, sweep(500, 1500, .22, g * .2), t0 - .1); place(sfx, noise_burst(.06, 1800, 14, g * 1.3), t0 + .12)
def growl(t0, ln=.8, g=.22): roar(sfx, t0, ln, g, 150, 70)
def snap(t0, g=.5):
    place(sfx, noise_burst(.12, 700, 14, g), t0); place(sfx, boom(g, 130, 45, .5), t0); clang(sfx, t0, g * .1)
def squeak(t0, g=.05):
    place(sfx, sweep(900, 1500, .1, g), t0); place(sfx, sweep(1400, 1000, .1, g), t0 + .11)
def gust(t0, ln, g=.07): wind(t0, ln, g)
def ratchet(t0, t1, rate=9, g=.05):
    while t0 < t1:
        place(sfx, noise_burst(.02, 1800, 16, g), t0); t0 += 1 / rate
def heart(t0, g=.3):
    place(sfx, boom(g, 60, 38, .35), t0); place(sfx, boom(g * .7, 55, 35, .35), t0 + .18)
def tick_plastic(t0, ln, g=.08):
    x = t0
    while x < t0 + ln:
        f = rng.uniform(1500, 2800); n = int(.04 * SR); u = np.arange(n) / SR
        place(sfx, np.sin(2 * np.pi * f * u) * np.exp(-u * 120) * g, x); x += .05
# 1: the box
growl(.0, 1.2, .25); snap(.45, .35); ribbon(.75); gust(0, E_["crash"], .06); ribbon(E_["name"] + .1, .1); paper(E_["name"], .5, .07)
growl(E_["opensyou"], 1.0, .4); snap(E_["opensyou"] + .85, .6)
# 2-4: the baker, the mailman, the teacher
paper(E_["baker"] + .35, .4, .12); shimmer(E_["baker"] + .3, .6, .25, 14)
for k in range(4): ribbon(E_["shot"] + .08 + k * .16, .14)
whoosh(sfx, E_["drag"] + .3, .2); place(sfx, sweep(900, 200, .6, .06), E_["drag"] + .1); snap(E_["drag"] + .72, .5)
paper(E_["mail"] + .3, .4, .12); ribbon(E_["mail"] + .75, .15); snap(E_["tin"] - .1, .4)
ratchet(E_["tin"] + .1, E_["teacher"] - .1, 10, .07); bell(sfx, E_["tin"] + .1, .06); squeak(E_["tin"] + .8)
for k in range(5): clatter(sfx, E_["teacher"] + .15 + k * .2, 2, .03, .14)
growl(E_["back"], 1.0, .35)
for k in range(5): thump(E_["back"] + .1 + k * .19, .3); clatter(sfx, E_["back"] + .1 + k * .19, 2, .03, .12)
# 5-8: it lands for Milo
place(sfx, sweep(1600, 300, 1.1, .06), E_["land"] - 1.15); whoosh(sfx, E_["land"] - .1, .22); thump(E_["land"] + .1, .8); place(sfx, boom(.7, 70, 28, 1.6), E_["land"] + .1); hiss(sfx, E_["land"] + .15, .9, .12)
ribbon(E_["tag"] + .3, .08); place(sfx, boom(.45, 55, 30, 1.4), E_["milo"]); heart(E_["friend"] + .1); heart(E_["friend"] + .75)
paper(E_["letters"] + .1, .5, .05); whisper(sfx, E_["letters"] + .2, 1.6, .06)
ribbon(E_["pull"] + .45, .12); creak(sfx, E_["pull"] + .6, .08); growl(E_["jaws"], 1.0, .4); snap(E_["snap"] + .1, .5)
whoosh(sfx, E_["swallow"] + .15, .24); snap(E_["swallow"] + .55, .7)
paper(E_["fold"], 1.2, .16)
for k in range(4): thump(E_["fold"] + .15 + k * .28, .25)
steps(sfx, E_["fold"] + .5, E_["jump"], .16, .3); whoosh(sfx, E_["jump"] + .3, .25); place(sfx, sweep(1200, 180, .9, .08), E_["jump"] + .3)
# 9-13: the factory
thump(E_["crash"] + .15, .8); wood_crash(sfx, E_["crash"] + .15, .4); paper(E_["crash"] + .15, .7, .15)
rumble(sfx, E_["city"], E_["shelf"] - E_["city"], .16, 50); ratchet(E_["city"], E_["shelf"], 6, .035)
creak(sfx, E_["cranes"] + .1, .1); creak(sfx, E_["cranes"] + .6, .08); clang(sfx, E_["cranes"] + .7, .1); shimmer(E_["glitter"], 1.2, .6, 80)
for k in range(8): thump(E_["bears"] + .05 + k * .21, .22)
for k in range(4): place(sfx, noise_burst(.09, 2500, 10, .16), E_["bears"] + .25 + k * .42); clang(sfx, E_["bears"] + .28 + k * .42, .06)
ratchet(E_["belt"], E_["grab"], 14, .06); growl(E_["machine"], 1.6, .3); place(sfx, boom(.5, 60, 30, 1.5), E_["machine"] + .1); hiss(sfx, E_["machine"] + .4, 1.0, .1)
steps(sfx, E_["ran"], E_["slide"], .17, .3)
for x, g in ((E_["steel"] + .28, .55), (E_["slam"] + .08, .8), (E_["around"] + .12, .65), (E_["around"] + .5, .65)): snap(x, g); clang(sfx, x, g * .4); hiss(sfx, x + .08, .4, .08)
whoosh(sfx, E_["slide"] + .4, .22); hiss(sfx, E_["slide"] + .1, .8, .1); snap(E_["slide"] + .42, .5); clang(sfx, E_["slide"] + .42, .2); snap(E_["slide"] + 1.03, .7); clang(sfx, E_["slide"] + 1.03, .25)
clatter(sfx, E_["grab"] + .3, 2, .02, .25); tick_plastic(E_["plastic"], .35); place(sfx, boom(.6, 50, 28, 1.8), E_["plastic"] + .15)
# 14: the shelf
whoosh(sfx, E_["shelf"] + .5, .12); place(sfx, sweep(120, 420, 1.6, .04), E_["shelf"]); squeak(E_["vanished"] + .3, .03); tick_plastic(E_["toys"], .6, .06); creak(sfx, E_["toys"] + .4, .05)
place(sfx, boom(.5, 55, 28, 1.6), E_["empty"] + .15); clang(sfx, E_["myname"] + .1, .08); heart(E_["myname"] + .2); heart(E_["myname"] + .85)
# 15-17: the Gift Maker
place(sfx, sweep(1100, 120, .5, .08), E_["drop"] - .3); thump(E_["drop"] + .22, 1.0); place(sfx, boom(1.0, 80, 24, 2.2), E_["drop"] + .22); hiss(sfx, E_["drop"] + .3, .7, .12)
for k in range(5): ribbon(E_["arms"] + k * .2, .13)
place(sfx, boom(.5, 50, 26, 2.0), E_["v1"]); ribbon(E_["v1"] + 1.4, .12); ribbon(E_["v1"] + 2.1, .14)
for k in range(3): ribbon(E_["legs"] + .25 + k * .22, .17)
tick_plastic(E_["feet"], 1.1, .1); creak(sfx, E_["feet"] + .3, .08); tick_plastic(E_["chest"], .8, .12); place(sfx, boom(.5, 55, 28, 1.4), E_["chest"] + .1)
# 18-22: the tiny tree, the gift
ting(sfx, E_["tree"] + .2, .09); gust(E_["behind"], 3.2, .07); place(sfx, boom(.3, 50, 30, 1.5), E_["nothing"] + .1)
heart(E_["said"] + .3); heart(E_["said"] + 1.2); place(sfx, sweep(700, 180, .7, .05), E_["froze"]); place(sfx, boom(.6, 48, 26, 1.8), E_["froze"] + .1)
place(sfx, bp(rng.standard_normal(int(.5 * SR)), 1200, 5000) * np.hanning(int(.5 * SR)) * .12, E_["scarf"] + .2); ribbon(E_["bow"] + .15, .08); ting(sfx, E_["held"] + .25, .1); bell(sfx, E_["merry"], .09)
heart(E_["forme"] - .1, .2)
# 23-25: the mask, the coat, the flight home
cracks(sfx, E_["mask"] + .1, E_["crack"] + .2, 30, .8); shatter(sfx, E_["crack"] + .3, .7)
place(sfx, bp(rng.standard_normal(int(1.1 * SR)), 200, 1800) * np.hanning(int(1.1 * SR)) * .3, E_["coat"] + .2); thump(E_["coat"] + 1.0, .4); shimmer(E_["boy"], 1.4, .35, 30)
place(sfx, bp(rng.standard_normal(int(.5 * SR)), 1200, 5000) * np.hanning(int(.5 * SR)) * .1, E_["puton"] + .1); bell(sfx, E_["puton"] + .7, .1)
place(sfx, bp(rng.standard_normal(int(1.3 * SR)), 500, 2600) * np.hanning(int(1.3 * SR)) * .22, E_["breath"] + .5); shimmer(E_["breath"] + .2, 1.6, .5, 60)
tick_plastic(E_["skin"], .9, .06); magic(E_["skin"] + .2, .07, 300, 1800, 1.0); whoosh(sfx, E_["flew"] + .3, .25); cheer(sfx, E_["flew"], 1.6, .3)
place(sfx, boom(.9, 85, 26, 2.2), E_["out"] + .1); shimmer(E_["out"] + .1, 2.0, .7, 90); cheer(sfx, E_["snow"], 2.4, .35)
# 26-27: home
cheer(sfx, E_["never"] + .2, 1.6, .16); bell(sfx, E_["home"], .1); fire(sfx, E_["home"], DUR - E_["home"] - .2, .18); crowd(sfx, E_["home"], 2.2, .08); paper(E_["first"] + .2, .5, .06)
shimmer(E_["hisname"], 1.6, .5, 50); bell(sfx, E_["hisname"] + .3, .12)

voice = np.zeros(N, np.float32)
for i, ln in lines.items():
    place(voice, load(f"{FD}/voice/l{i}.wav"), ln["from"])

gain = float(sys.argv[1]) if len(sys.argv) > 1 else 0.0
norm = lambda x, p: x / (np.abs(x).max() + 1e-9) * p
for name, x, pk in (("voice", voice, .9), ("music", music, .5), ("sfx", sfx, .8)):
    wavfile.write(f"{FD}/voice/stem_{name}.wav", SR, norm(x, pk).astype(np.float32))
subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-y", "-i", f"{FD}/voice/stem_music.wav", "-i", f"{FD}/voice/stem_voice.wav", "-i", f"{FD}/voice/stem_sfx.wav",
                "-filter_complex", "[1]asplit=2[v][vk];[0][vk]sidechaincompress=threshold=0.04:ratio=6:attack=20:release=350[m];"
                f"[m]volume=0.55[mm];[2]volume=0.8[s];[v]volume=1.25[vv];[mm][s][vv]amix=inputs=3:normalize=0,volume={gain}dB,alimiter=limit=0.89:level=false[o]",
                "-map", "[o]", "-ar", "48000", "-ac", "2", f"{FD}/audio.wav"], check=True)
out = subprocess.run(["ffmpeg", "-nostdin", "-i", f"{FD}/audio.wav", "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr
print("loudness", [l for l in out.splitlines() if "I:" in l][-1].strip())

