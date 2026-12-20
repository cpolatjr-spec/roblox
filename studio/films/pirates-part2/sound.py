"""Timeline + soundtrack for "Pirates, part 2: Night Creatures" (film-specific: copy and edit this for each new film).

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
SEQ = [("P", 1.0, 0), ("L", 1, .6), ("L", 2, .5), ("L", 3, .55), ("L", 4, .45), ("L", 5, .9),
       ("L", 6, .45), ("L", 7, .45), ("L", 8, .5), ("L", 9, .35), ("L", 10, .45), ("L", 11, .8),
       ("L", 12, .4), ("L", 13, .5), ("L", 14, .5), ("L", 15, .45), ("L", 16, .5), ("L", 17, .4),
       ("L", 18, .45), ("L", 19, .4), ("L", 20, .5), ("L", 21, 1.3), ("L", 22, 1.0), ("L", 23, 1.3),
       ("L", 24, .9), ("L", 25, 1.2), ("L", 26, .7), ("L", 27, .5), ("L", 28, 1.2), ("L", 29, .9),
       ("L", 30, .9), ("L", 31, .8), ("L", 32, 1.0), ("L", 33, 1.0), ("L", 34, 1.7), ("L", 35, 1.6),
       ("B", "card", 0), ("P", 4.0, 0)]

R_, Y_, C_, G_, P_ = "#ff4a3d", "#ffd23f", "#7fe9ff", "#4dff7a", "#c77dff"
COLORS = {1: {"glows": G_, "night": C_}, 2: {"driftwood": Y_, "green": G_}, 3: {"rook": Y_, "lantern": Y_, "light": Y_},
          4: {"midnight": C_, "lights": G_, "moving": G_}, 5: {"hundreds": G_, "rising": G_}, 6: {"crab": R_, "green": G_, "eyes": G_},
          7: {"fifty": R_, "claws": R_}, 8: {"pip": Y_, "bucket": Y_, "overboard": Y_}, 9: {"eels": G_, "glowing": G_},
          10: {"lanterns": Y_, "dark": R_}, 11: {"black": R_, "claws": R_}, 12: {"oil": Y_, "barrel": Y_, "fire": Y_},
          13: {"hissing": R_}, 14: {"tilted": R_}, 15: {"serpent": R_, "twice": R_}, 16: {"children": Y_},
          17: {"rook": Y_, "sword": Y_}, 18: {"once": R_, "twice": R_, "wheel": R_}, 19: {"compass": Y_},
          20: {"skull": G_, "island": G_}, 21: {"under": R_}, 22: {"still": C_}, 23: {"hat": Y_}, 25: {"pip": Y_},
          26: {"voice": G_, "everywhere": G_}, 27: {"captain": G_, "down": G_}, 28: {"next": G_}, 29: {"me": Y_},
          30: {"pip": Y_, "hat": Y_}, 31: {"compass": Y_, "stopped": Y_}, 32: {"sun": Y_, "horizon": Y_},
          33: {"hat": Y_}, 34: {"skull": G_, "island": G_}, 35: {"continued": G_}}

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
EV = {"move": R(4, 3.2), "rise": R(5, 0.9), "crab1": R(6, 0.8), "swarm": R(7, 0.1), "fifty": R(7, 1.3),
      "fight": L0(8), "bucket": R(8, 3.5), "eels": R(9, 0.2), "snap": R(10, 0.4), "dark": R(11, 0.2),
      "climb": R(12, 0.1), "light": R(12, 2.9), "back": R(13, 0.1), "tilt": R(14, 0.5), "wrap": L0(15),
      "head": R(16, 0.2), "run": L0(17), "jump": R(17, 2.0), "stab1": R(18, 0.6), "stab2": R(18, 1.4),
      "wheel": R(18, 3.3), "throw": R(19, 1.9), "catch": R(19, 2.7), "roll": R(21, 0.5), "under": R(21, 1.5),
      "still": L0(22), "hat": L0(23), "voice": R(26, 0.3), "face": R(26, 1.2), "turn": R(29, 0.4),
      "give": R(30, 1.7), "spin": L0(31), "stop": R(31, 2.4), "dawn": R(32, 0.2), "hatOn": R(33, 0.1),
      "steer": R(34, 0.2), "out": L1(35) + 0.3}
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


# ---------------- score: (start, end, notes, amp, cutoff) ----------------
music = np.zeros(N, np.float32)
E_ = beats
NIGHT, NIGHT2 = [26, 33, 38, 41, 45], [24, 31, 36, 39, 43]
DARK, DARK2 = [26, 33, 38, 41, 44], [29, 36, 41, 44, 48]
ACT1, ACT2 = [31, 38, 43, 46, 50], [33, 40, 45, 48, 52]
SAD, SAD2 = [26, 33, 38, 41, 45, 50], [22, 34, 38, 41, 46]
HERO = [26, 38, 45, 50, 54, 57]
EER = [25, 32, 37, 40, 43, 49]
cues = [(0, L0(3), NIGHT, .07, 1100), (L0(3) - .2, E_["move"], NIGHT2, .07, 1200), (E_["move"] - .1, E_["crab1"], DARK, .09, 900),
        (E_["crab1"], E_["eels"], ACT1, .1, 1500), (E_["eels"] - .1, E_["dark"], ACT2, .11, 1700), (E_["dark"], E_["light"], DARK2, .08, 700),
        (E_["light"], E_["tilt"], ACT1 + [55], .1, 2000), (E_["tilt"], E_["head"], DARK, .11, 900), (E_["head"], E_["jump"], ACT2, .11, 1800),
        (E_["jump"], E_["roll"], HERO, .11, 2400), (E_["roll"], E_["voice"] - .5, SAD, .08, 1100),
        (E_["voice"] - .6, E_["turn"], EER, .09, 700), (E_["turn"], E_["dawn"], SAD2, .08, 1300), (E_["dawn"] - .2, DUR, HERO, .1, 2600)]
for t0, t1, ns, amp, cut in cues:
    place(music, pad(ns, max(0.5, t1 - t0), amp, cut), t0)
# a slow, low music-box version of the shanty over the opening
mel = [62, 66, 69, 66, 64, 62, 61, 62]
tt0 = 0.9; k = 0
while tt0 < E_["move"] - 0.6:
    place(music, pluck(note(mel[k % len(mel)] - 12), 1.4, .07), tt0); k += 1; tt0 += 0.85
# the shanty again, brave and slow, under the sunrise
tt0 = E_["dawn"]; k = 0
while tt0 < E_["out"]:
    place(music, pluck(note(mel[k % len(mel)]), 1.2, .08), tt0); k += 1; tt0 += 0.6
for t0, t1, bpm, g in ((E_["move"], E_["crab1"], 64, .12), (E_["crab1"], E_["dark"], 128, .1), (E_["light"], E_["tilt"], 120, .09),
                      (E_["tilt"], E_["jump"], 70, .13), (E_["jump"], E_["roll"], 140, .12), (E_["voice"], E_["turn"], 48, .1)):
    tt0 = t0
    while tt0 < t1:
        place(music, boom(g, 60, 40, 0.6), tt0); tt0 += 60 / bpm
for t0, t1 in ((E_["move"], E_["crab1"]), (E_["climb"], E_["light"]), (E_["head"] + 1, E_["jump"]), (E_["voice"], E_["face"] + 0.5)):
    n = int((t1 - t0) * SR); tt = np.linspace(0, 1, n)
    place(music, (lp(rng.standard_normal(n), 3500) * tt ** 3 * .1 + np.sin(2 * np.pi * np.cumsum(180 + 620 * tt ** 2) / SR) * tt ** 2 * .05).astype(np.float32), t0)
for k in (E_["crab1"], E_["light"], E_["tilt"], E_["under"], E_["out"]):
    i = int((k - 0.1) * SR); music[i:i + int(0.1 * SR)] *= np.linspace(1, 0.05, int(0.1 * SR))
i = int(E_["under"] * SR); j = int(E_["still"] * SR); music[i:j] *= 0.25
i = int(E_["out"] * SR); music[i:] *= np.concatenate([np.zeros(int(0.6 * SR)), np.linspace(0, 1, N - i - int(0.6 * SR)).clip(0, 1)])[: N - i]
music = reverb(music, 2.8, 0.35)

# ---------------- sound effects ----------------
sfx = np.zeros(N, np.float32)
n = N; tt = np.arange(n) / SR                                                               # the night sea, all the way through
sea = lp(rng.standard_normal(n).astype(np.float32), 450) * (0.5 + 0.35 * np.sin(2 * np.pi * tt / 6.5) + 0.15 * np.sin(2 * np.pi * tt / 2.3))
sea *= np.where((tt > E_["still"]) & (tt < E_["voice"]), 0.45, 1.0); place(sfx, sea * 0.2, 0)
for t0 in np.arange(1.0, DUR - 4, 4.3):
    creak(sfx, t0 + rng.uniform(0, 1.5), 0.05)
for k in range(12):                                                                        # lanterns hung, a crickety hum
    place(sfx, noise_burst(0.08, 1200, 10, .05), R(3, 0.3) + k * 0.4)
ting(sfx, R(4, 1.8), .05)                                                                # midnight
place(sfx, sweep(80, 160, 3.0, .08), E_["move"]); bubbles(sfx, E_["rise"] - 1, 3, 90, .05)
clicks(sfx, E_["crab1"] - 0.5, E_["crab1"] + 2, 6, .06); hiss(sfx, E_["crab1"] + 0.6, 0.8, .06)
clicks(sfx, E_["swarm"], E_["fight"], 30, .05); clicks(sfx, E_["fight"], E_["dark"], 20, .04)
for k in range(10):                                                                        # brooms, oars, pans
    tk = E_["fight"] + 0.2 + k * 0.33 + rng.uniform(0, 0.1)
    place(sfx, noise_burst(0.08, 700, 10, .2), tk); 
    if k % 3 == 1: ting(sfx, tk, .04)
place(sfx, boom(.4, 300, 120, .3), E_["bucket"]); whoosh(sfx, E_["bucket"] + 0.3, .2); splash(sfx, E_["bucket"] + 1.4, .2, 1.0)
for k in range(5):
    splash(sfx, E_["eels"] - 0.4 + k * 0.3, .12, 0.6); whoosh(sfx, E_["eels"] + k * 0.35, .12)
for k in range(9):
    tk = E_["snap"] + k * 0.5
    place(sfx, noise_burst(0.06, 1500, 14, .25), tk); tinkles(sfx, tk, 18, 0.1, .5); zap(sfx, tk + 0.03, .04)
for k in range(5):
    place(sfx, noise_burst(0.06, 1500, 14, .2), E_["dark"] + k * 0.12)
clicks(sfx, E_["dark"], E_["light"], 26, .07)                                               # only the claws
steps(sfx, E_["climb"], E_["climb"] + 1.4, 0.15, .25); whoosh(sfx, E_["climb"] + 0.3, .15)
place(sfx, noise_burst(0.5, 300, 3, .6), E_["light"]); place(sfx, boom(.6, 90, 40, 1.2), E_["light"])
fire(sfx, E_["light"], E_["roll"] + 3 - E_["light"], .35)
hiss(sfx, E_["back"], 1.6, .12); hiss(sfx, E_["back"] + 0.4, 1.2, .08); clicks(sfx, E_["back"], E_["tilt"], 14, .05)
for k in range(10):
    creak(sfx, E_["tilt"] + k * 0.22, 0.14)
place(sfx, boom(1.0, 60, 25, 2.5), E_["tilt"]); wood_crash(sfx, E_["tilt"] + 0.3, .3)
for k in range(6):
    creak(sfx, E_["wrap"] + 0.5 + k * 0.6, 0.12)
n = int(3 * SR); place(sfx, lp(rng.standard_normal(n), 600) * np.sin(np.linspace(0, np.pi, n)) * .5, E_["wrap"]); splash(sfx, E_["wrap"] + 0.5, .3, 2.0)
roar(sfx, E_["head"] + 0.6, 2.4, .45, 260, 90); splash(sfx, E_["head"], .3, 1.8)
steps(sfx, E_["run"] + 0.2, E_["jump"], 0.17, .3); place(sfx, noise_burst(0.5, 2500, 5, .08), E_["run"] + 0.6); ting(sfx, E_["run"] + 0.6, .05)
whoosh(sfx, E_["jump"] + 0.1, .25); place(sfx, boom(.4, 150, 70, .5), E_["jump"] + 0.7)
for k in ("stab1", "stab2"):
    place(sfx, noise_burst(0.15, 400, 8, .5), E_[k]); place(sfx, boom(.6, 110, 50, .7), E_[k]); roar(sfx, E_[k] + 0.1, 1.2, .35, 420, 200)
wood_crash(sfx, E_["wheel"], .7); place(sfx, boom(.9, 80, 30, 1.6), E_["wheel"])
whoosh(sfx, E_["throw"] + 0.2, .15); ting(sfx, E_["catch"], .08); place(sfx, noise_burst(0.05, 900, 12, .15), E_["catch"])
roar(sfx, E_["roll"], 2.5, .4, 200, 70); splash(sfx, E_["roll"] + 0.6, .5, 2.5); splash(sfx, E_["under"], .45, 3.0); bubbles(sfx, E_["under"], 3.0, 120, .07)
for k in range(5):
    creak(sfx, E_["under"] + 0.4 + k * 0.5, 0.1)
place(sfx, sweep(55, 50, E_["turn"] - E_["voice"], .08), E_["voice"])                       # deep hum under the water
place(sfx, sweep(110, 60, 2.5, .15), E_["face"]); place(sfx, boom(.5, 60, 30, 2), E_["face"])
steps(sfx, E_["turn"], E_["turn"] + 0.8, 0.12, .12)
steps(sfx, L0(30), E_["give"], 0.45, .2)
for k in range(7):
    place(sfx, noise_burst(0.02, 3000, 14, .05), E_["spin"] + k * 0.3)                       # needle ticks
ting(sfx, E_["stop"], .06)
place(sfx, sweep(300, 600, 3, .03), E_["dawn"])
for k in range(4):
    creak(sfx, E_["steer"] + k * 0.45, 0.13)
gull(sfx, E_["dawn"] + 2.0, .05); gull(sfx, E_["steer"] + 0.8, .05)
place(sfx, boom(.7, 60, 25, 3), E_["out"])
for i in (6, 9, 15, 16, 22, 26, 29, 32):
    whoosh(sfx, L0(i), 0.05)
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
