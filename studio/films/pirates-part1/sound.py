"""Timeline + soundtrack for "Pirates, part 1: The Kraken" (film-specific: copy and edit this for each new film).

Places the narration lines with pauses and story beats, writes web/domes2/timeline.js (line times, beats,
word captions) and renders the score + sound effects + voice mix to films/<film>/audio.wav.
Run: python3 films/the-domes-part1/sound.py [master_gain_dB]   (aim for about -14 LUFS; it prints the loudness)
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
SEQ = [("P", 0.8, 0), ("L", 1, .5), ("L", 2, .45), ("L", 3, .45), ("L", 4, .55), ("L", 5, .6),
       ("L", 6, .5), ("L", 7, .5), ("L", 8, .5), ("L", 9, .4), ("L", 10, .5), ("L", 11, .45),
       ("L", 12, .3), ("L", 13, .35), ("L", 14, .5), ("L", 15, .5), ("L", 16, .45), ("L", 17, .5), ("L", 18, .5),
       ("L", 19, .3), ("L", 20, .15), ("L", 21, .7), ("L", 22, .45), ("L", 23, .9), ("L", 24, 1.2),
       ("L", 25, .5), ("L", 26, .8), ("L", 27, .7), ("L", 28, .7), ("L", 29, 1.0), ("L", 30, 1.3),
       ("L", 31, .6), ("L", 32, 1.0), ("L", 33, 1.3), ("L", 34, 1.3), ("L", 35, .5), ("L", 36, 1.9), ("L", 37, 1.6),
       ("B", "card", 0), ("P", 4.0, 0)]

R_, Y_, C_, G_, P_ = "#ff4a3d", "#ffd23f", "#7fe9ff", "#4dff7a", "#c77dff"
COLORS = {1: {"ocean": C_, "ship": Y_}, 2: {"driftwood": Y_}, 4: {"lookout": Y_, "bell": Y_}, 6: {"black": R_},
          7: {"bell": Y_}, 8: {"tentacle": R_}, 9: {"slammed": R_, "exploded": R_}, 10: {"rook": Y_, "cannon": R_},
          11: {"bounced": R_}, 12: {"tentacle": R_}, 13: {"tipped": R_}, 14: {"jumped": Y_, "sails": Y_},
          15: {"pip": Y_}, 16: {"eye": R_}, 17: {"green": G_, "skull": G_}, 18: {"branded": G_}, 19: {"harpoon": Y_},
          20: {"bridge": Y_}, 21: {"harpoon": Y_, "green": G_, "skull": G_}, 22: {"screamed": R_, "shattered": R_},
          23: {"pip": Y_, "net": Y_}, 24: {"black": R_}, 25: {"cheered": Y_}, 26: {"shoulders": Y_, "pip": Y_},
          27: {"rook": Y_}, 29: {"green": G_}, 30: {"saltbone": G_}, 31: {"green": G_}, 32: {"bones": G_},
          33: {"lookout": G_}, 34: {"pet": G_}, 35: {"laughing": G_}, 36: {"tonight": G_, "rest": G_}, 37: {"out": R_}}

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
        for k, word in enumerate(words):
            d = m["dur"] * w[k] / s
            if "words" in m:                       # real word timings (ElevenLabs narrator)
                tt, d = t + m["words"][k][0], m["words"][k][1] - m["words"][k][0]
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
L1 = lambda i: lines[i]["to"]


def R(i, x):
    """x s into line i as placed for the previous voice -> the same word in the new voice."""
    m = META[i]
    if "old" not in m or x < 0:
        return L0(i) + x
    old, new = m["old"], [w[0] for w in m["words"]] + [m["dur"]]
    if x >= old[-1]:
        return L0(i) + new[-1] + (x - old[-1])
    return L0(i) + float(np.interp(x, old, new))


RETIME = {i: [m["old"], [w[0] for w in m["words"]] + [m["dur"]]] for i, m in META.items() if "old" in m}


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
    return (hp(rng.standard_normal(n), f_hp) * np.exp(-np.linspace(0, decay, n)) * g).astype(np.float32)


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


# story events, shared with story.js / engine.js through BEATS
EV = {"gulls": R(5, 1.7), "black": R(6, 0.15), "bell": R(7, 0.05), "rise": R(8, 0.1), "slam": R(9, 0.3),
      "fire": R(11, 0.25), "wrap": R(12, 0.4), "pull": R(13, 0.35), "jump": R(14, 1.0), "sail": R(14, 3.3),
      "pip": R(15, 0.2), "head": R(16, 0.1), "brand": R(17, 2.3), "grab": R(19, 0.7), "run": R(20, 0.1),
      "stab": R(21, 1.7), "scream": R(22, 0.15), "windows": R(22, 2.0), "drop": R(23, 0.7), "net": R(23, 1.5),
      "sink": R(24, 0.1), "cheer": R(25, 1.45), "rise2": R(31, 0.3), "face": R(32, 1.2), "jaw": R(35, 0.4),
      "out": R(37, 0.5)}
if "words" in META[14]:                     # Adam narrator: put these right on their words
    Wd = lambda i, k: L0(i) + META[i]["words"][k][0]
    EV.update(jump=Wd(14, 5), sail=Wd(14, 12) + 0.15, cheer=Wd(25, 5))
beats.update({k: round(v, 3) for k, v in EV.items()})
with open(f"{FD}/timeline.js", "w") as f:
    f.write("// Generated by sound.py: narration line times, story beats and word captions.\n")
    f.write(f"export const DURATION = {DUR};\nexport const LINES = {json.dumps(lines)};\nexport const BEATS = {json.dumps(beats)};\nexport const RETIME = {json.dumps(RETIME)};\n")
    f.write(f"export const CAPTIONS = {json.dumps(caps)};\n")
print("events", {k: round(v, 2) for k, v in EV.items()})
def pluck(f, ln=0.6, g=0.1):
    n = int(ln * SR); p = int(SR / f); buf = rng.uniform(-1, 1, p).astype(np.float32); out = np.zeros(n, np.float32)
    for i in range(n):
        out[i] = buf[i % p]; buf[i % p] = 0.5 * (buf[i % p] + buf[(i + 1) % p]) * 0.996
    return out * g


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


# ---------------- score: (start, end, notes, amp, cutoff) ----------------
music = np.zeros(N, np.float32)
E_ = beats
DMAJ, GMAJ, AMAJ, BMIN = [38, 45, 50, 54, 57], [31, 43, 47, 50, 55], [33, 45, 49, 52, 57], [35, 42, 47, 50, 54]
DARK, DARK2 = [26, 33, 38, 41, 44], [29, 36, 41, 44, 48]
ACT1, ACT2 = [31, 38, 43, 46, 50], [33, 40, 45, 48, 52]
HERO = [26, 38, 45, 50, 54, 57]
EER = [25, 32, 37, 40, 43, 49]
cues = [(0, L0(3), DMAJ + [62], .07, 2200), (L0(3) - .2, L0(4), GMAJ + [62], .07, 2200), (L0(4) - .2, L0(5), DMAJ + [66], .07, 2400),
        (L0(5) - .2, E_["black"], BMIN, .06, 1200), (E_["black"] - .1, E_["rise"], DARK, .1, 900),
        (E_["rise"], E_["slam"], DARK2, .11, 1000), (E_["slam"], L0(12), ACT1, .1, 1500), (L0(12) - .1, E_["jump"], ACT2, .11, 1800),
        (E_["jump"], L0(16), ACT1 + [55], .1, 2000), (L0(16) - .1, E_["grab"], DARK, .11, 900),
        (E_["grab"] - .1, E_["stab"], HERO, .11, 2400), (E_["stab"] + .1, E_["sink"] + 2, ACT2 + [57], .1, 2400),
        (E_["cheer"] - .4, L0(27), DMAJ + [62, 66], .1, 2800), (L0(27) - .2, L0(30), BMIN, .07, 1200),
        (L0(30) - .1, E_["out"], EER, .09, 700), (E_["out"] + 1.0, DUR, [26, 33, 38], .06, 500)]
for t0, t1, ns, amp, cut in cues:
    place(music, pad(ns, max(0.5, t1 - t0), amp, cut), t0)
# a plucked sea-shanty figure over the opening
mel = [62, 66, 69, 66, 64, 62, 61, 62, 66, 69, 71, 69, 67, 66, 64, 62]
tt0 = 0.6; k = 0
while tt0 < E_["gulls"] - 0.4:
    place(music, pluck(note(mel[k % len(mel)] - 12 * (k % 4 == 0)), 0.9, .09), tt0); k += 1; tt0 += 0.42
for t0, t1, bpm, g in ((E_["black"], E_["rise"], 60, .12), (E_["rise"], E_["jump"] + 2.5, 124, .1), (L0(16), E_["grab"], 56, .13),
                      (E_["grab"], E_["stab"], 140, .12), (L0(30), L0(37), 46, .1)):
    tt0 = t0
    while tt0 < t1:
        place(music, boom(g, 60, 40, 0.6), tt0); tt0 += 60 / bpm
for t0, t1 in ((E_["black"], E_["rise"] + 1.5), (L0(20), E_["stab"]), (E_["rise2"], E_["face"])):
    n = int((t1 - t0) * SR); tt = np.linspace(0, 1, n)
    place(music, (lp(rng.standard_normal(n), 3500) * tt ** 3 * .1 + np.sin(2 * np.pi * np.cumsum(180 + 620 * tt ** 2) / SR) * tt ** 2 * .05).astype(np.float32), t0)
for k in (E_["rise"] + 2.6, E_["stab"], E_["out"]):
    i = int((k - 0.1) * SR); music[i:i + int(0.1 * SR)] *= np.linspace(1, 0.05, int(0.1 * SR))
i = int(E_["out"] * SR); music[i:] *= np.concatenate([np.zeros(int(1.0 * SR)), np.linspace(0, 1, N - i - int(1.0 * SR)).clip(0, 1)])[: N - i]
music = reverb(music, 2.8, 0.35)

# ---------------- sound effects ----------------
sfx = np.zeros(N, np.float32)
n = N; tt = np.arange(n) / SR                                                               # the sea, all the way through
sea = lp(rng.standard_normal(n).astype(np.float32), 500) * (0.5 + 0.35 * np.sin(2 * np.pi * tt / 6.5) + 0.15 * np.sin(2 * np.pi * tt / 2.3))
sea *= np.where(tt < E_["gulls"] + 1.5, 1.0, 0.55); place(sfx, sea * 0.22, 0)
for t0 in np.arange(0.5, E_["gulls"], 1.9):
    gull(sfx, t0 + rng.uniform(0, 0.8), 0.05)
for t0 in np.arange(1.0, DUR - 4, 4.7):
    creak(sfx, t0 + rng.uniform(0, 1.5), 0.05)
for k in range(30):
    place(sfx, noise_burst(0.15, 1500, 8, 0.05), E_["gulls"] + rng.uniform(0, 1.2))          # wings flapping off
gull(sfx, E_["gulls"] + 0.1, 0.08); gull(sfx, E_["gulls"] + 0.7, 0.06)
place(sfx, sweep(90, 45, 2.5, .2), E_["black"]); place(sfx, boom(.6, 50, 25, 3), E_["black"])
for k in range(9):
    bell(sfx, E_["bell"] + k * 0.32, 0.12 * (1 - k * 0.05))
for x in (0.3, 0.9, 1.6):
    place(sfx, noise_burst(0.25, 2000, 6, .06), E_["bell"] + x)                               # rope burn
n = int(3.2 * SR); place(sfx, lp(rng.standard_normal(n), 900) * np.linspace(0, 1, n) ** 2 * .5, E_["rise"])
roar(sfx, E_["rise"] + 1.2, 2.2, .3, 150, 70); splash(sfx, E_["rise"], .4, 2.0)
place(sfx, boom(1.2, 70, 25, 2.5), E_["slam"]); wood_crash(sfx, E_["slam"] + .05, .6); splash(sfx, E_["slam"], .3)
for k in range(16):
    place(sfx, noise_burst(0.05, 300, 12, .12), E_["slam"] + 0.5 + rng.uniform(0, 2.5))        # apples bouncing
steps(sfx, L0(10), R(10, 1.6), 0.18, .3)
place(sfx, noise_burst(0.5, 2500, 5, .08), R(10, 0.3)); ting(sfx, R(10, 0.3), .05)        # sword drawn
for k in range(12):
    tf = E_["fire"] + k * 0.09 + rng.uniform(0, 0.04)
    place(sfx, boom(.55, 110, 40, 1.2), tf); place(sfx, noise_burst(0.4, 200, 6, .4), tf)
    place(sfx, noise_burst(0.06, 800, 20, .25), tf + 0.75 + rng.uniform(0, 0.1))               # thunk off the skin
    splash(sfx, tf + 1.6 + rng.uniform(0, 0.4), .12, 0.7)
for k in range(8):
    creak(sfx, E_["wrap"] + k * 0.3, 0.12)
wood_crash(sfx, E_["pull"] + 0.3, .4); place(sfx, sweep(300, 120, 1.8, .1), E_["pull"])
whoosh(sfx, E_["jump"] + 0.3, .25); whoosh(sfx, E_["jump"] + 1.1, .2); place(sfx, boom(.5, 120, 60, .8), E_["sail"])
place(sfx, noise_burst(0.6, 400, 4, .25), E_["sail"])
roar(sfx, E_["pip"] + 0.3, 1.5, .2, 200, 120)
n = int(3 * SR); place(sfx, lp(rng.standard_normal(n), 600) * np.sin(np.linspace(0, np.pi, n)) * .6, E_["head"]); splash(sfx, E_["head"] + 0.4, .4, 2.5)
place(sfx, sweep(200, 900, 1.6, .06), E_["brand"] - 0.5); place(sfx, sweep(1200, 1300, 2.0, .03), E_["brand"])
ting(sfx, E_["grab"], .1); place(sfx, noise_burst(0.3, 1500, 6, .1), E_["grab"])
steps(sfx, E_["run"], E_["stab"] - 0.2, 0.2, .35)
for x in (0.9, 1.9):
    place(sfx, noise_burst(0.2, 300, 6, .3), E_["run"] + x)                                     # slips
place(sfx, boom(1.0, 90, 30, 1.8), E_["stab"]); place(sfx, noise_burst(0.5, 150, 5, .5), E_["stab"]); place(sfx, sweep(400, 1800, 0.8, .08), E_["stab"])
roar(sfx, E_["scream"], 3.0, .6, 380, 140); shatter(sfx, E_["windows"], .9)
whoosh(sfx, E_["drop"] + 0.3, .2); place(sfx, boom(.4, 140, 70, .6), E_["net"]); place(sfx, noise_burst(0.4, 500, 6, .2), E_["net"])
n = int(4 * SR); place(sfx, lp(rng.standard_normal(n), 500) * np.linspace(1, 0, n) * .5, E_["sink"]); bubbles(sfx, E_["sink"], 4.0, 120, .07)
crowd(sfx, E_["cheer"], L1(26) - E_["cheer"] + 1, .45)
place(sfx, sweep(55, 50, L0(37) - L0(29), .08), L0(29))                                       # deep hum under the water
bubbles(sfx, E_["rise2"], E_["face"] - E_["rise2"] + 2, 140, .06)
place(sfx, sweep(110, 60, 2.5, .15), E_["face"]); place(sfx, boom(.5, 60, 30, 2), E_["face"])
roar(sfx, E_["jaw"], 2.0, .15, 90, 60)
place(sfx, boom(.9, 60, 20, 3), E_["out"]); place(sfx, noise_burst(0.3, 100, 3, .2), E_["out"])
for i in range(2, 38):
    if i in (2, 3, 4, 16, 25, 27, 29, 31):
        whoosh(sfx, L0(i), 0.06)
sfx = reverb(sfx, 1.4, 0.2)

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
