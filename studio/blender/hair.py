"""Hairstyles for the blocky characters: layered, pointed locks with strand grooves, instead of smooth balls.

In a character builder:   hair.add(rig, "messy", L.mat("hair_brown", "#6a3a1c", 0.42))    # after b.head(...)
Test models without a rig: .venv/bin/python blender/hair.py   -> assets/hair_<style>.glb (origin = head centre)
Styles: messy, curtain, spiky, ponytail, braids, wavy, curly, puffs, and anime_hero, anime_wolf, anime_villain,
anime_twintails, anime_hime, anime_bob, anime_shadow, anime_storm,
anime_topknot, anime_buns, anime_ghost, anime_samurai, anime_hanabun (the last seven have streaks in a second colour: streak=material). The vertex colours only shade (dark roots, light tips), so
recolouring the material works as before. The space is sculpt.py's: x = side, f = forward, z = up, 0 = head centre.
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
import r6lib as L  # noqa: E402
import sculpt as S  # noqa: E402

R, HH, B = 0.66, 0.62, 0.24                      # head radius, half height, rounding of r6lib's head
FLAT, ARC = R - B, B * math.pi / 2


def scalp(az, s, off=0.0, dome=0.13):
    """Point on the head: walk s from the crown over the top, round the edge and down the side at azimuth az
    (0 = face, + = right side of the picture). off = distance above the skin."""
    az, s, off = np.broadcast_arrays(np.asarray(az, float), np.asarray(s, float), np.asarray(off, float))
    a = np.clip((s - FLAT) / B, 0, math.pi / 2)
    r = np.minimum(np.maximum(s, 0), FLAT) + (B + off) * np.sin(a)
    z = HH - B + (B + off) * np.cos(a) - np.maximum(0, s - FLAT - ARC)
    z = z + dome * np.clip(1 - (r / (R + 0.05)) ** 2, 0, 1)
    return np.stack([np.sin(az) * r, np.cos(az) * r, z], -1)


SIDE = FLAT + ARC                                 # s where the side of the head starts (z = HH - B)


def z_to_s(z):
    return SIDE + (HH - B - z)


class Hair:
    def __init__(self, seed=1):
        self.v, self.f, self.c, self.n = [], [], [], 0
        self.r = np.random.default_rng(seed)
        self.alt = []                                  # indices of the pieces in the second colour (streaks)

    def u(self, a, b):
        return self.r.uniform(a, b)

    def lock(self, P, w, th=None, shade=None, tip=0.0, root=0.55, grooves=4, seg=20, n=22, centre=(0, 0, 0.05), full=0.3):
        """One lock along the points P: flat towards the head, w wide, pointed (tip = remaining width at the end)."""
        P = np.asarray(P, float)
        k, t = np.linspace(0, 1, len(P)), np.linspace(0, 1, n)
        P = np.stack([np.interp(t, k, P[:, i]) for i in range(3)], -1)
        for _ in range(2):
            P[1:-1] = (P[:-2] + 2 * P[1:-1] + P[2:]) / 4
        T = np.gradient(P, axis=0)
        T /= np.maximum(np.linalg.norm(T, axis=1, keepdims=True), 1e-9)
        N = P - np.array(centre)
        N = N - np.sum(N * T, 1, keepdims=True) * T
        N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-6)
        for _ in range(4):
            N[1:-1] = (N[:-2] + N[1:-1] + N[2:]) / 3
        N = N - np.sum(N * T, 1, keepdims=True) * T
        N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-6)
        X = np.cross(T, N)
        th = th or w * 0.42
        prof = np.where(t < full, root + (1 - root) * np.sin(t / full * math.pi / 2), tip + (1 - tip) * (1 - ((t - full) / (1 - full)) ** 1.8))
        prof = np.maximum(prof, 0.015)
        g = np.linspace(0, 2 * math.pi, seg, endpoint=False)
        ph = self.u(0, 6)
        rip = 1 + 0.17 * np.cos(np.cos(g) * grooves * math.pi + ph)[None] * np.clip(prof[:, None] * 1.5, 0, 1)
        V = P[:, None] + X[:, None] * (np.cos(g)[None] * prof[:, None] * w / 2)[..., None] + N[:, None] * (np.sin(g)[None] * rip * prof[:, None] ** 0.8 * th / 2)[..., None]
        sh = shade if shade is not None else self.u(0.66, 0.98)
        streak = 0.86 + 0.14 * np.cos(np.cos(g) * grooves * math.pi + ph)
        c = sh * (0.42 + 0.58 * np.clip(t * 2.4, 0, 1) + 0.10 * t)[:, None] * streak[None] * np.where(np.sin(g) < -0.2, 0.6, 1)[None]
        i, j = np.meshgrid(np.arange(n - 1), np.arange(seg), indexing="ij")
        j2 = (j + 1) % seg
        q = np.stack([i * seg + j, i * seg + j2, (i + 1) * seg + j2, (i + 1) * seg + j], -1).reshape(-1, 4)
        x = V.reshape(-1, 3)
        mid = q[(n // 2) * seg]
        if np.cross(x[mid[1]] - x[mid[0]], x[mid[2]] - x[mid[0]]) @ (x[mid].mean(0) - P[n // 2]) < 0:
            q = q[:, ::-1]
        self.v.append(x); self.f.append(q + self.n); self.c.append(np.repeat(np.clip(c, 0, 1).reshape(-1, 1), 3, 1)); self.n += len(x)

    def over(self, az, s0, s1, off0=0.05, off1=0.05, sw=0.0, lift=0.0, flick=0.0, w=0.26, **k):
        """A lock that lies on the head from s0 to s1; sw = how far it turns around the head, flick = tip leaves the head."""
        t = np.linspace(0, 1, 14)
        off = off0 + (off1 - off0) * t + lift * np.sin(t * math.pi) + flick * np.clip((t - 0.6) / 0.4, 0, 1) ** 2
        self.lock(scalp(az + sw * t ** 1.3, s0 + (s1 - s0) * t, off), w, **k)

    def cap(self, line, off=0.045, shade=0.45):
        """The base under the locks; line(az) = lowest point (z) of the hair at that azimuth."""
        na, ns = 72, 20
        az = np.linspace(-math.pi, math.pi, na, endpoint=False)
        end = np.array([z_to_s(line(a)) for a in az])
        t = np.linspace(0, 1, ns)
        V = np.stack([scalp(az, end * k, off * (1 - 0.75 * S.ss(0.85, 1, k))) for k in t])
        i, j = np.meshgrid(np.arange(ns - 1), np.arange(na), indexing="ij")
        j2 = (j + 1) % na
        q = np.stack([i * na + j, (i + 1) * na + j, (i + 1) * na + j2, i * na + j2], -1).reshape(-1, 4)
        x = V.reshape(-1, 3)
        m = q[5 * na]
        if np.cross(x[m[1]] - x[m[0]], x[m[2]] - x[m[0]]) @ x[m].mean(0) < 0:
            q = q[:, ::-1]
        self.v.append(x); self.f.append(q + self.n); self.c.append(np.full((len(x), 3), shade)); self.n += len(x)

    def braid(self, P, w, turns, taper=0.35, shade=0.9):
        """Three locks woven around each other along P."""
        P = np.asarray(P, float)
        n = 90
        t = np.linspace(0, 1, n)
        k = np.linspace(0, 1, len(P))
        C = np.stack([np.interp(t, k, P[:, i]) for i in range(3)], -1)
        for _ in range(12):
            C[1:-1] = (C[:-2] + 2 * C[1:-1] + C[2:]) / 4
        T = np.gradient(C, axis=0)
        T /= np.linalg.norm(T, axis=1, keepdims=True)
        X = np.cross(T, [0, 1.0, 0.05])
        X /= np.linalg.norm(X, axis=1, keepdims=True)
        F = np.cross(X, T)
        z = (1 - taper * t)[:, None]
        for j in range(3):
            a = 2 * math.pi * (turns * t + j / 3)
            Q = C + X * (np.sin(a) * w * 0.30)[:, None] * z + F * (np.sin(2 * a) * w * 0.17)[:, None] * z
            self.lock(Q, w * 0.50, th=w * 0.40, shade=shade * self.u(0.85, 1.05), tip=0.55, root=0.8, grooves=3, n=n, seg=14, centre=(C[0, 0] * 0.6, -0.4, -0.5), full=0.1)

    def curl(self, p, d, r, ln, turns, w=0.075, shade=None):
        """A corkscrew curl starting at p, growing along d."""
        d = np.asarray(d, float) / np.linalg.norm(d)
        a = np.cross(d, [0.3, 0.2, 0.9]); a /= np.linalg.norm(a)
        b = np.cross(d, a)
        t = np.linspace(0, 1, int(14 * turns) + 4)
        g = 2 * math.pi * turns * t + self.u(0, 6)
        rr = r * (0.6 + 0.4 * np.sin(np.clip(t * 1.3, 0, 1) * math.pi / 2)) * (1 - 0.35 * t)
        P = np.asarray(p) + d * (t * ln)[:, None] + a * (np.cos(g) * rr)[:, None] + b * (np.sin(g) * rr)[:, None]
        self.lock(P, w, th=w * 0.8, tip=0.35, root=0.7, grooves=2, seg=8, n=len(t), centre=np.asarray(p) + d * ln / 2, shade=shade, full=0.15)

    def streak(self, fn):
        """Every lock made inside fn() gets the second colour."""
        a = len(self.v)
        fn()
        self.alt += range(a, len(self.v))

    def mesh(self, alt=False):
        ids = [i for i in range(len(self.v)) if (i in self.alt) == alt]
        v, f, c, n = [], [], [], 0
        start = np.cumsum([0] + [len(x) for x in self.v])
        for i in ids:
            v.append(self.v[i]); f.append(self.f[i] - start[i] + n); c.append(self.c[i]); n += len(self.v[i])
        return np.concatenate(v), np.concatenate(f), np.concatenate(c)


def hairline(front=0.36, side=0.02, back=-0.42):
    """Low edge of the hair: high over the face, down in front of the ears, low in the neck."""
    def f(a):
        a = abs((a + math.pi) % (2 * math.pi) - math.pi)
        return front + (side - front) * S.ss(0.75, 1.25, a) + (back - side) * S.ss(1.45, 2.1, a)
    return f


# ---------------------------------------------------------------- the styles
def messy(h):
    """Short textured hair with a loose fringe and flicked tips."""
    line = hairline(0.38, 0.0, -0.36)
    h.cap(line)
    for ring, (s0, cnt, off) in enumerate(((0.42, 24, 0.05), (0.22, 20, 0.09), (0.03, 15, 0.14))):
        for i in range(cnt):
            az = -math.pi + 2 * math.pi * (i + h.u(-0.3, 0.3) + ring * 0.5) / cnt
            end = z_to_s(line(az)) + h.u(-0.02, 0.10) - ring * 0.17
            if abs(az) < 0.8:
                end += 0.05
            h.over(az, s0, end, off, off * 0.7 + 0.02, sw=h.u(0.05, 0.42), lift=h.u(0.02, 0.07), flick=h.u(0.02, 0.14), w=h.u(0.21, 0.32))
    for i in range(9):                                                                 # loose bits on the crown
        az = h.u(-3.1, 3.1)
        h.over(az, 0.05, h.u(0.4, 0.62), 0.12, 0.2, sw=h.u(-0.5, 0.8), lift=0.09, flick=h.u(0.05, 0.16), w=h.u(0.13, 0.2), shade=h.u(0.9, 1.0))


def curtain(h):
    """Middle parting: long fringe sweeping to both sides, layered down to the ears."""
    line = hairline(0.44, -0.12, -0.45)
    h.cap(line)
    for s in (1, -1):
        for ring, off in enumerate((0.05, 0.10, 0.14)):
            for i in range(11 - ring):
                k = (i + h.u(-0.2, 0.2)) / (10 - ring)                                   # 0 = forehead .. 1 = back of the parting
                a0 = np.array([0.02 * s, 0.60 - 1.05 * k])
                tgt = s * (0.80 + 2.2 * k)                                              # where it ends around the head
                s1 = z_to_s(line(tgt) - 0.06 - (0.16 if k < 0.25 else 0.0)) + h.u(-0.04, 0.06) - ring * 0.13
                t = np.linspace(0, 1, 16)
                p0, az0 = max(0.04, np.hypot(*a0)), math.atan2(a0[0], a0[1])
                dz = tgt - (az0 if az0 * s >= 0 else az0 + 2 * math.pi * s)
                az = tgt - dz * (1 - t) ** 1.7
                q = scalp(az, p0 + (s1 - p0) * t ** 1.15, off + 0.10 * np.sin(np.clip(t * 1.6, 0, 1) * math.pi) + 0.06 * np.clip((t - 0.7) / 0.3, 0, 1) ** 2)
                h.lock(q, h.u(0.24, 0.32), root=0.45)


def spiky(h):
    """Big layered spikes swept up and to the back."""
    line = hairline(0.40, 0.04, -0.36)
    h.cap(line)
    for ring, (s0, cnt, ln, up) in enumerate(((0.70, 15, 0.42, 0.10), (0.52, 13, 0.52, 0.55), (0.28, 9, 0.60, 1.0), (0.06, 4, 0.62, 1.4))):
        for i in range(cnt):
            az = -math.pi + 2 * math.pi * (i + h.u(-0.2, 0.2) + ring * 0.5) / cnt
            p = scalp(az, s0, 0.0)
            out = np.array([math.sin(az), math.cos(az), 0])
            d = out * (1.0 if ring < 2 else 0.55) + np.array([0, -0.45, up])
            if ring == 0:
                d = out * 0.55 + np.array([0.0, -0.10, -0.75 if abs(az) > 0.9 else -0.45])
                p = scalp(az, s0 - 0.16, 0.03)
            d /= np.linalg.norm(d)
            t = np.linspace(0, 1, 10)[:, None]
            l_ = ln * h.u(0.85, 1.15)
            h.lock(p + d * l_ * t + np.array([0.0, -0.12, 0.10 if ring else -0.03]) * t ** 2 * l_ * 1.6, h.u(0.30, 0.38), th=0.2, root=0.9, full=0.12, grooves=5)
    for i, az in enumerate((-0.62, -0.28, 0.08, 0.42, 0.72)):                             # fringe spikes
        h.over(az, 0.32, z_to_s(0.27 - 0.05 * (i % 2)), 0.08, 0.05, sw=0.16, lift=0.05, flick=0.05, w=0.27, grooves=5)


def fringe(h, low=0.27, sw=0.35, cnt=7):
    for i in range(cnt):
        az = -0.80 + 1.5 * i / (cnt - 1)
        h.over(az, 0.16, z_to_s(low + 0.03 * math.sin(i * 2.4) - 0.10 * abs(az) ** 2), 0.09, 0.04, sw=sw * h.u(0.7, 1.2), lift=0.05, flick=0.02, w=h.u(0.24, 0.30))


def pulled(h, to_az, to_s, cnt, line, off=0.05):
    """Hair combed from the hairline towards a hair tie."""
    end = scalp(to_az, to_s, 0.06)
    for i in range(cnt):
        az = -math.pi + 2 * math.pi * i / cnt
        a = scalp(az, z_to_s(line(az)), 0.015)
        t = np.linspace(0, 1, 16)[:, None]
        q = a * (1 - t) + end * t
        r = np.linalg.norm(q[:, :2], axis=1)                                           # push the straight line out onto the head
        azq = np.arctan2(q[:, 0], q[:, 1])
        s = np.where(q[:, 2] > HH - 0.05, np.minimum(r, SIDE), np.clip(z_to_s(q[:, 2]), FLAT, None))
        s = np.linspace(z_to_s(line(az)), to_s, 16) * 0.5 + 0.5 * s
        o = off * np.sin(np.linspace(0.25, 1, 16) * math.pi * 0.8)
        h.lock(scalp(azq, s, o + 0.015), h.u(0.20, 0.27), tip=0.5, root=0.8, grooves=5)


def tail(h, p, ln, cnt, spread, back, wave=0.05):
    p = np.array(p, float)
    for i in range(cnt):
        a = 2 * math.pi * i / cnt + h.u(-0.2, 0.2)
        rr = spread * (0.45 if i % 3 == 0 else 1) * h.u(0.7, 1.1)
        t = np.linspace(0, 1, 18)
        l_ = ln * h.u(0.75, 1.08)
        q = np.stack([p[0] + np.cos(a) * rr * np.sin(t * 2.6) + wave * np.sin(t * 7 + a) * t,
                      p[1] - back * np.sin(np.clip(t * 1.7, 0, 1) * math.pi / 2) - np.sin(a) * rr * np.sin(t * 2.6) - 0.06 * np.sin(t * 5) ,
                      p[2] + 0.30 * np.sin(np.clip(t * 2.6, 0, 1) * math.pi) - l_ * t ** 1.25], -1)
        h.lock(q, h.u(0.20, 0.30), root=0.5, centre=(p[0], p[1] - back, p[2] - ln / 2), full=0.4)


def ponytail(h):
    """High ponytail with a soft side fringe and face-framing strands."""
    line = hairline(0.40, 0.02, -0.30)
    h.cap(line)
    pulled(h, math.pi, 0.42, 30, line)
    fringe(h, 0.28, 0.42)
    for s in (1, -1):
        h.over(1.02 * s, 0.35, z_to_s(-0.34), 0.07, 0.04, sw=0.10 * s, lift=0.04, flick=0.08, w=0.20)
        h.over(1.22 * s, 0.40, z_to_s(-0.14), 0.08, 0.04, sw=0.10 * s, lift=0.03, flick=0.05, w=0.18)
    tail(h, scalp(math.pi, 0.42, 0.10), 1.75, 20, 0.24, 0.46)


def braids(h):
    """Centre parting and two real three-strand braids over the shoulders."""
    line = hairline(0.42, -0.02, -0.40)
    h.cap(line)
    for s in (1, -1):
        for i in range(13):                                                             # combed from the parting to the tie
            k = i / 12
            t = np.linspace(0, 1, 16)
            p0 = np.array([0.015 * s, 0.62 - 1.2 * k])
            s0, a0 = max(0.03, np.hypot(*p0)), math.atan2(p0[0], p0[1])
            tgt = s * 1.62
            s1 = z_to_s(-0.20)
            h.lock(scalp(tgt + (a0 - tgt) * (1 - t) ** 1.25, s0 + (s1 - s0) * t, 0.05 + 0.055 * np.sin(t * math.pi) + 0.03 * h.u(0, 1)), h.u(0.20, 0.27), tip=0.45, root=0.6, grooves=5)
        h.over(0.35 * s, 0.30, z_to_s(0.16), 0.08, 0.03, sw=0.62 * s, lift=0.06, flick=0.03, w=0.25)
        p = scalp(1.62 * s, z_to_s(-0.20), 0.07)
        h.braid([p + [0, 0, 0.06], p + [0.05 * s, 0.18, -0.10], [0.82 * s, 0.56, -0.44], [0.80 * s, 0.76, -0.74], [0.70 * s, 0.74, -1.20], [0.66 * s, 0.72, -1.75]], 0.33, 3.6)
        for i in range(6):                                                              # brush end
            a = i * 1.05
            e = np.array([0.66 * s, 0.72, -1.74])
            h.lock([e, e + [0.07 * math.cos(a), 0.05 * math.sin(a), -0.12], e + [0.03 * math.cos(a), 0.03 * math.sin(a), -0.34]], 0.12, root=0.4, centre=e - [0, 0.2, 0.1])


def shoulders(q, front, gap=0.0):
    """Long hair falls in front of or behind the blocky shoulders (top at z = -0.62, 1 deep), never through them."""
    k = S.ss(-0.15, -0.60, q[:, 2])
    want = np.maximum(q[:, 1], 0.68 + gap) if front else np.minimum(q[:, 1], -0.68 - gap)
    q = q.copy()
    q[:, 1] = q[:, 1] * (1 - k) + want * k
    return q


def wavy(h):
    """Long loose waves with a side parting."""
    line = hairline(0.42, -0.30, -0.55)
    h.cap(line)
    for ring, off in enumerate((0.05, 0.11, 0.16)):
        for i in range(24 - ring * 4):
            k = (i + 0.5) / (24 - ring * 4)
            tgt = 0.92 + (2 * math.pi - 1.84) * k                                       # all around except the face
            tgt = tgt - 2 * math.pi if tgt > math.pi else tgt
            s = 1 if tgt > 0 else -1
            t = np.linspace(0, 1, 34)
            p0 = np.array([0.16, 0.50 - 0.95 * min(1, abs(tgt) / 3.1)])
            s0, a0 = np.hypot(*p0), math.atan2(*p0)
            da = tgt - a0
            ln = z_to_s(-1.45 + 0.35 * ring) + h.u(-0.15, 0.1)
            ph = h.u(-0.5, 0.5) + i * 0.5
            amp = 0.10 * np.clip((t - 0.25) * 2, 0, 1)
            az = tgt - da * (1 - np.clip(t * 2.0, 0, 1)) ** 1.5 + amp * np.sin(t * 13 + ph) * 0.9
            o = off + 0.07 * np.sin(np.clip(t * 2.2, 0, 1) * math.pi) + amp * (0.7 + 0.8 * np.cos(t * 13 + ph))
            q = shoulders(scalp(az, s0 + (ln - s0) * t, o), front=abs(tgt) < 1.75, gap=0.05 * ring)
            h.lock(q, h.u(0.22, 0.32), n=40, full=0.45, root=0.45)
    for i, (a, b_, z) in enumerate(((0.2, -0.95, 0.10), (0.1, -0.70, 0.20), (0.0, -0.42, 0.28), (0.45, 0.85, 0.16))):   # swept fringe
        t = np.linspace(0, 1, 16)
        h.lock(scalp(a + (b_ - a) * t ** 1.2, 0.36 + (z_to_s(z) - 0.36) * t, 0.10 + 0.08 * np.sin(t * math.pi)), 0.28)


def curl_ball(h, centre, rad, cnt, r=0.075, up=0.0):
    g = math.pi * (3 - math.sqrt(5))
    for i in range(cnt):
        z = 1 - 2 * (i + 0.5) / cnt
        d = np.array([math.cos(i * g) * math.sqrt(1 - z * z), math.sin(i * g) * math.sqrt(1 - z * z), z]) + h.r.normal(0, 0.12, 3)
        d /= np.linalg.norm(d)
        p = np.asarray(centre) + d * rad * 0.62
        h.curl(p, d + [0, 0, up], r * h.u(0.85, 1.2), rad * 0.52 * h.u(0.85, 1.25), h.u(1.8, 2.6))


def curly(h):
    """Full head of corkscrew curls."""
    line = hairline(0.42, 0.02, -0.34)
    h.cap(line, off=0.09, shade=0.32)
    cnt = 230
    g = math.pi * (3 - math.sqrt(5))
    for i in range(cnt):
        az = ((i * g + math.pi) % (2 * math.pi)) - math.pi
        end = z_to_s(line(az)) - 0.02
        s = end * math.sqrt((i + 0.5) / cnt)
        p = scalp(az, s, 0.05)
        d = p - np.array([0, 0, 0.12])
        d = d / np.linalg.norm(d) + [0, 0, -0.35 if s > SIDE else 0.12] + h.r.normal(0, 0.15, 3)
        h.curl(p, d, h.u(0.062, 0.088), h.u(0.20, 0.30), h.u(1.7, 2.5), w=0.082)


def puffs(h):
    """Two curly puffs, neat centre parting, small curls along the forehead."""
    line = hairline(0.42, 0.0, -0.34)
    h.cap(line)
    for s in (1, -1):
        for i in range(12):
            k = i / 11
            p0 = np.array([0.015 * s, 0.60 - 1.15 * k])
            t = np.linspace(0, 1, 14)
            s0, a0 = max(0.03, np.hypot(*p0)), math.atan2(*p0)
            tgt = s * 1.7
            h.lock(scalp(tgt + (a0 - tgt) * (1 - t) ** 1.2, s0 + (0.62 - s0) * t, 0.045 + 0.03 * np.sin(t * math.pi)), 0.2, tip=0.6, root=0.7, grooves=6)
        for i in range(12):                                                             # up from the ears and neck
            az = s * (0.75 + 2.35 * i / 11)
            t = np.linspace(0, 1, 14)
            h.lock(scalp(az + (s * 1.7 - az) * t ** 1.4, z_to_s(line(az)) + (0.62 - z_to_s(line(az))) * t, 0.02 + 0.05 * np.sin(t * 2.4)), 0.2, tip=0.6, root=0.8, grooves=6)
        curl_ball(h, scalp(s * 1.7, 0.60, 0.30), 0.44, 105)
    for i in range(7):
        az = -0.6 + 0.2 * i
        h.curl(scalp(az, z_to_s(0.42), 0.02), [math.sin(az) * 0.5, 0.5, -0.8], 0.04, 0.13, 1.6, w=0.045)


# ---------------------------------------------------------------- anime styles: few, big, sharp locks with a shine band
class Anime(Hair):
    """Same tools, but every lock is thick with a crisp centre ridge, and a light band runs around the top of the head."""

    def lock(self, P, w, **k):
        k.setdefault("grooves", 2)
        k.setdefault("th", w * 0.5)
        k.setdefault("shade", self.u(0.62, 0.74))
        k.setdefault("n", 30)
        super().lock(P, w, **k)
        x = self.v[-1]
        out = np.hypot(x[:, 0], x[:, 1])
        band = np.exp(-((x[:, 2] - 0.47 - 0.05 * np.sin(np.arctan2(x[:, 0], x[:, 1]) * 9)) / 0.045) ** 2) * S.ss(0.50, 0.62, out) * S.ss(1.2, 0.95, out)
        self.c[-1] = np.clip(self.c[-1] * (1 + 0.75 * band[:, None]), 0, 1)

    def spike(self, az, s0, d, ln, w, bend=(0, 0, 0), **k):
        """A free spike from the head at (az, s0) along d, curving by bend."""
        d = np.asarray(d, float) / np.linalg.norm(d)
        t = np.linspace(0, 1, 14)[:, None]
        self.lock(scalp(az, s0, -0.05) + d * ln * t + np.asarray(bend, float) * t ** 2 * ln, w, root=0.92, full=0.18, **k)

    def bangs(self, spec, s0=0.10, off=0.10):
        """spec = (start azimuth, end azimuth, end height, width)."""
        for a, b, z, w in spec:
            t = np.linspace(0, 1, 16)
            self.lock(scalp(a + (b - a) * t ** 1.4, s0 + (z_to_s(z) - s0) * t, off - 0.03 * t + 0.07 * np.sin(t * math.pi) + 0.03 * t ** 4), w, root=0.5, full=0.45)


def rad(az, up=0.0, out=1.0, back=0.0):
    return np.array([math.sin(az) * out, math.cos(az) * out - back, up])


def sides(h, zs, line, w=0.34, sw=0.12):
    """Pointed locks all around the sides and back; zs = how far below the hairline the tips reach."""
    for ring, (s0, cnt, dz) in enumerate(((0.40, 13, 0.0), (0.15, 11, 0.20))):
        for i in range(cnt):
            az = 0.95 + (2 * math.pi - 1.9) * (i + 0.5 * (ring == 0)) / (cnt - 0.5)
            az = az - 2 * math.pi if az > math.pi else az
            h.over(az, s0, z_to_s(line(az) - zs * h.u(0.6, 1.2) + dz), 0.07 + 0.05 * ring, 0.05 + 0.03 * ring, sw=sw * (1 if az > 0 else -1), lift=0.05,
                   flick=h.u(0.05, 0.16), w=w * h.u(0.9, 1.1))


def anime_hero(h):
    """Main character: huge windswept spikes to one side and up, sharp fringe between the eyes."""
    line = hairline(0.40, 0.02, -0.40)
    h.cap(line, off=0.07)
    sides(h, 0.10, line)
    for az, s0, up, ln, w in ((-2.8, 0.50, 0.25, 0.62, 0.58), (2.8, 0.50, 0.20, 0.62, 0.58), (-2.1, 0.55, 0.30, 0.60, 0.56), (2.1, 0.55, 0.30, 0.66, 0.58), (-1.45, 0.55, 0.50, 0.56, 0.54), (1.45, 0.55, 0.45, 0.68, 0.58),
                              (3.1, 0.30, 0.9, 0.70, 0.60), (-2.2, 0.32, 1.0, 0.70, 0.60), (2.2, 0.32, 1.0, 0.78, 0.62), (-1.3, 0.34, 1.2, 0.68, 0.58), (1.3, 0.34, 1.0, 0.80, 0.60),
                              (0.55, 0.30, 1.5, 0.66, 0.54), (-0.45, 0.30, 1.8, 0.62, 0.54), (1.6, 0.06, 2.4, 0.86, 0.60)):
        h.spike(az, s0, rad(az, up) + [0.12, 0, 0], ln, w, bend=(0.22, -0.08, 0.10), th=w * 0.62)
    h.bangs(((-0.2, -0.95, 0.10, 0.34), (-0.1, -0.56, 0.17, 0.36), (0.1, -0.14, 0.08, 0.36), (0.2, 0.30, 0.20, 0.36), (0.3, 0.68, 0.13, 0.36), (0.5, 1.02, -0.02, 0.32)))


def anime_wolf(h):
    """Shaggy wolf cut: layered spikes on top, long sharp locks in the neck."""
    line = hairline(0.40, -0.10, -0.48)
    h.cap(line, off=0.07)
    sides(h, 0.22, line, w=0.36)
    for i in range(9):                                                                  # neck locks, behind the shoulders
        az = math.pi + (i - 4) * 0.27
        t = np.linspace(0, 1, 18)
        q = scalp(az, 0.45 + (z_to_s(-1.02 + 0.09 * abs(i - 4)) - 0.45) * t, 0.10 + 0.05 * np.sin(t * 3) + 0.08 * t ** 3)
        h.lock(shoulders(q, front=False), 0.36, full=0.5)
    for i in range(12):
        az = -math.pi + 2 * math.pi * i / 12
        h.spike(az, 0.42, rad(az, 0.75), 0.58 * h.u(0.85, 1.15), 0.44, bend=(0, 0, -0.60))
    for i in range(6):
        az = -math.pi + 2 * math.pi * (i + 0.5) / 6
        h.spike(az, 0.18, rad(az, 1.6), 0.56, 0.44, bend=(0, 0, -0.45))
    for s in (1, -1):                                                                   # long locks in front of the shoulders
        for a, z in ((1.12, -1.05), (1.38, -0.90)):
            t = np.linspace(0, 1, 18)
            h.lock(shoulders(scalp(a * s, 0.4 + (z_to_s(z) - 0.4) * t, 0.10 + 0.04 * np.sin(t * 6)), front=True), 0.27, full=0.4)
    h.bangs(((-0.3, -1.05, -0.12, 0.32), (-0.2, -0.70, 0.12, 0.34), (-0.05, -0.32, 0.20, 0.34), (0.05, 0.04, 0.09, 0.34), (0.15, 0.40, 0.19, 0.34), (0.3, 0.74, 0.10, 0.34), (0.35, 1.08, -0.15, 0.32)))


def anime_villain(h):
    """Rival: sleek hair swept over one eye, long points at the jaw and swept back like blades."""
    line = hairline(0.42, 0.0, -0.44)
    h.cap(line, off=0.06)
    for i in range(15):                                                                 # blades to the back
        az = 0.9 + (2 * math.pi - 1.8) * i / 14
        az = az - 2 * math.pi if az > math.pi else az
        s = 1 if az > 0 else -1
        t = np.linspace(0, 1, 16)
        h.lock(scalp(az * 0.8 + (s * 2.7 - az * 0.8) * 0.55 * t, 0.22 + (z_to_s(line(az) - 0.08) - 0.22) * t, 0.08 + 0.05 * np.sin(t * math.pi) + 0.30 * np.clip(t - 0.6, 0, 1) ** 1.3), 0.38, full=0.4)
    for az, up, ln in ((2.5, 0.25, 0.72), (-2.5, 0.25, 0.72), (3.1, 0.4, 0.86), (2.0, 0.35, 0.56), (-2.0, 0.35, 0.56)):
        h.spike(az, 0.42, rad(az, up), ln, 0.40, bend=(0, -0.25, 0.10))
    h.bangs(((0.9, 0.95, -0.36, 0.30), (0.9, 0.62, -0.10, 0.38), (1.0, 0.36, -0.02, 0.40), (1.1, 0.10, 0.06, 0.38), (1.2, -0.22, 0.17, 0.36), (1.0, -0.50, 0.26, 0.34)), s0=0.20, off=0.12)
    h.bangs(((0.6, -0.72, 0.18, 0.34), (0.2, -0.95, 0.02, 0.34), (-0.4, -1.12, -0.22, 0.32), (-0.9, -1.35, -0.34, 0.32)), s0=0.12, off=0.09)


def tails(h, s, p, d, ln, cnt=9, w=0.36):
    """One big twin tail: rises from the tie, arcs out and falls to a sharp end."""
    p = np.asarray(p, float)
    for i in range(cnt):
        a = 2 * math.pi * i / cnt
        rr = 0.15 * (0.3 if i == 0 else 1)
        t = np.linspace(0, 1, 26)
        l_ = ln * (1 if i == 0 else h.u(0.72, 0.98))
        bulge = np.sin(np.clip(t * 1.15, 0, 1) * math.pi) ** 0.8
        q = np.stack([p[0] + s * (0.52 * np.sin(np.clip(t * 1.5, 0, 1) * math.pi / 2) - 0.20 * t ** 2 + 0.07 * np.sin(t * 7)) + math.cos(a) * rr * bulge,
                      p[1] + d * np.sin(np.clip(t * 1.4, 0, 1) * math.pi / 2) + math.sin(a) * rr * bulge,
                      p[2] + 0.26 * np.sin(np.clip(t * 3.2, 0, 1) * math.pi) - l_ * t ** 1.35], -1)
        q = shoulders(q, front=True, gap=0.16 + 0.12 * math.sin(a))
        h.lock(q, w, root=0.45, full=0.4, n=40, centre=(p[0] + s * 0.4, p[1] + d, p[2] - ln * 0.5))


def anime_twintails(h):
    """Two huge high twin tails, sharp bangs, side locks and one loose strand on top."""
    line = hairline(0.40, 0.0, -0.36)
    h.cap(line, off=0.05)
    for s in (1, -1):
        for i in range(12):
            az = s * (0.85 + 2.25 * i / 11)
            t = np.linspace(0, 1, 14)
            h.lock(scalp(az + (s * 1.95 - az) * t ** 1.3, z_to_s(line(az)) + (0.52 - z_to_s(line(az))) * t, 0.03 + 0.05 * np.sin(t * 2.4)), 0.25, tip=0.55, root=0.75, grooves=4)
        tails(h, s, scalp(s * 1.95, 0.52, 0.12), -0.05, 2.35)
        h.over(1.05 * s, 0.25, z_to_s(-0.50), 0.09, 0.05, sw=0.04 * s, lift=0.03, flick=0.06, w=0.24)
    anime_bangs(h)
    ahoge(h)


def anime_bangs(h):
    h.bangs(((-0.35, -0.86, 0.10, 0.32), (-0.2, -0.54, 0.19, 0.33), (-0.08, -0.22, 0.12, 0.33), (0.08, 0.10, 0.20, 0.33), (0.2, 0.42, 0.13, 0.33), (0.35, 0.80, 0.10, 0.32)))


def ahoge(h):
    t = np.linspace(0, 1, 16)
    h.lock(np.stack([0.03 + 0.42 * t ** 1.6, 0.06 + 0.12 * t, HH + 0.10 + 0.46 * np.sin(t * 2.3)], -1), 0.13, root=0.8, centre=(0.4, 0, 0.6), full=0.3, shade=0.8)


def anime_hime(h):
    """Long straight hair, bangs in a clean row, cheek-length side locks, a ribbon-smooth back."""
    line = hairline(0.40, -0.25, -0.55)
    h.cap(line, off=0.06)
    for ring in range(2):
        for i in range(15):
            az = 1.35 + (2 * math.pi - 2.7) * (i + 0.5 * ring) / 14.5
            az = az - 2 * math.pi if az > math.pi else az
            t = np.linspace(0, 1, 26)
            s0 = 0.14 + 0.12 * ring
            q = scalp(az, s0 + (z_to_s(-1.75 + h.u(0, 0.22)) - s0) * t, 0.13 - 0.05 * ring + 0.04 * np.sin(t * 5))
            h.lock(shoulders(q, front=False, gap=0.05 * (1 - ring)), 0.36, full=0.3, tip=0.0, n=40, grooves=3)
    for s in (1, -1):
        for k, (a, z, w) in enumerate(((0.98, -0.40, 0.26), (1.22, -0.52, 0.28))):
            h.over(a * s, 0.22, z_to_s(z), 0.10, 0.05, sw=0.03 * s, lift=0.03, w=w, tip=0.35)
    for i in range(8):
        az = -0.80 + 1.6 * i / 7
        h.over(az * 0.8, 0.12, z_to_s(0.20 + 0.02 * (i % 2) - 0.05 * abs(az)), 0.10, 0.05, sw=az * 0.2, lift=0.06, w=0.27, tip=0.30)


def anime_bob(h):
    """Fluffy bob that curls in at the jaw, side-swept bangs and a loose strand on top."""
    line = hairline(0.40, -0.15, -0.45)
    h.cap(line, off=0.07)
    for ring, (s0, dz, off) in enumerate(((0.35, 0.0, 0.10), (0.10, 0.18, 0.17))):
        for i in range(14):
            az = 0.98 + (2 * math.pi - 1.96) * (i + 0.5 * ring) / 13.5
            az = az - 2 * math.pi if az > math.pi else az
            t = np.linspace(0, 1, 20)
            o = off + 0.07 * np.sin(np.clip(t * 1.05, 0, 1) * math.pi) ** 1.2 - 0.09 * t ** 6
            h.lock(scalp(az + 0.12 * np.sin(t * 4) * (1 if i % 2 else -1), s0 + (z_to_s(-0.50 + dz + h.u(-0.04, 0.05)) - s0) * t, o), 0.38, full=0.5, tip=0.05)
    h.bangs(((0.2, -1.12, -0.16, 0.34), (0.4, -0.88, 0.03, 0.34), (0.45, -0.58, 0.13, 0.36), (0.5, -0.22, 0.18, 0.36), (0.55, 0.16, 0.19, 0.36), (0.6, 0.55, 0.13, 0.36), (0.7, 0.95, -0.02, 0.34)))
    ahoge(h)


def anime_shadow(h):
    """Brooding ninja type, our own design: short dark blades swept back and down, one long bang and one short, coloured streaks
    and a thin wrapped tail in the neck."""
    line = hairline(0.40, 0.0, -0.42)
    h.cap(line, off=0.07)
    sides(h, 0.10, line, w=0.36, sw=0.3)
    for az, s0, up, ln in ((3.1, 0.55, 0.25, 0.72), (2.4, 0.55, 0.30, 0.76), (-2.4, 0.55, 0.30, 0.76), (1.7, 0.56, 0.25, 0.60), (-1.7, 0.56, 0.25, 0.60),
                           (2.7, 0.34, 0.75, 0.86), (-2.7, 0.34, 0.75, 0.86), (1.9, 0.36, 0.80, 0.72), (-1.9, 0.36, 0.80, 0.72), (3.1, 0.12, 1.1, 0.84), (1.2, 0.16, 1.2, 0.60), (-1.2, 0.16, 1.2, 0.60)):
        h.spike(az, s0, rad(az, up, back=0.35), ln, 0.52, bend=(0, -0.20, -0.22), th=0.30)
    h.bangs(((0.10, -0.42, 0.21, 0.32), (0.0, -0.72, 0.10, 0.32), (0.15, 0.02, 0.26, 0.30), (0.30, 0.38, 0.22, 0.32), (0.35, 0.70, 0.12, 0.30)))
    h.streak(lambda: h.bangs(((0.0, -1.02, -0.50, 0.30), (0.4, 1.0, -0.08, 0.28)), off=0.13))
    h.streak(lambda: h.spike(2.2, 0.30, rad(2.2, 0.75, back=0.3), 0.94, 0.36, bend=(0, -0.2, -0.2), th=0.3))
    e = scalp(math.pi, z_to_s(-0.38), 0.06)
    for k in range(5):
        a = k * 1.26
        o = np.array([math.cos(a) * 0.05, math.sin(a) * 0.04, 0])
        h.lock([e + o, e + o * 1.6 + [0.0, -0.22, -0.16], e + o * 1.8 + [0.05, -0.26, -0.62], e + [0.10, -0.22, -1.15 + 0.08 * k]], 0.15, full=0.3, centre=e + [0, 0.1, -0.5])


def anime_storm(h):
    """Fast hero type, our own design: a lifted crest of split spikes, long flat bangs framing the face and a small braid."""
    line = hairline(0.40, -0.02, -0.40)
    h.cap(line, off=0.07)
    sides(h, 0.16, line, w=0.36)
    for az, s0, up, ln in ((-2.9, 0.5, 0.2, 0.55), (2.9, 0.5, 0.2, 0.55), (-2.0, 0.55, 0.2, 0.50), (2.0, 0.55, 0.2, 0.50), (-1.4, 0.52, 0.55, 0.48), (1.4, 0.52, 0.55, 0.48)):
        h.spike(az, s0, rad(az, up), ln, 0.50, bend=(0, -0.1, 0.18), th=0.30)
    for k, (f, ln) in enumerate(((0.34, 0.66), (0.14, 0.84), (-0.08, 0.94), (-0.30, 0.90), (-0.50, 0.74))):                     # split crest along the middle
        for s in (1, -1):
            az, s0 = math.atan2(0.13 * s, f), math.hypot(0.13, f)
            h.spike(az, s0, [0.42 * s, -0.25 - 0.12 * k, 1.0 - 0.10 * k], ln, 0.42, bend=(0.10 * s, -0.30, 0.0), th=0.28)
    h.streak(lambda: [h.spike(math.atan2(0.02, f), abs(f), [0.0, -0.35 - 0.1 * k, 1.0], 1.02 - 0.05 * k, 0.34, bend=(0, -0.3, 0), th=0.24) for k, f in enumerate((0.24, 0.02, -0.22))])
    h.bangs(((-0.1, -0.44, 0.22, 0.30), (0.0, -0.12, 0.13, 0.32), (0.05, 0.20, 0.24, 0.30), (0.15, 0.50, 0.17, 0.32), (0.3, 0.76, 0.06, 0.30)))
    for s in (1, -1):
        h.over(0.80 * s, 0.22, z_to_s(-0.34), 0.11, 0.06, sw=0.14 * s, lift=0.05, flick=0.06, w=0.27)
    p = scalp(1.12, z_to_s(0.05), 0.09)
    h.streak(lambda: h.braid([p + [-0.04, 0, 0.22], p, p + [0.05, 0.10, -0.32], p + [0.06, 0.34, -0.62], p + [0.02, 0.40, -1.05]], 0.17, 4.5, taper=0.5))


def anime_topknot(h):
    """Wild topknot: hair pulled up tight and bursting out of the tie like a pineapple, loose strands at the temples."""
    line = hairline(0.42, 0.08, -0.30)
    h.cap(line)
    pulled(h, math.pi, 0.16, 26, line)
    top = scalp(math.pi, 0.16, 0.10)
    for ring, (cnt, tilt, ln, w) in enumerate(((9, 0.95, 0.72, 0.38), (7, 0.55, 0.92, 0.38), (4, 0.22, 1.05, 0.34))):
        def burst():
            for i in range(cnt):
                a = 2 * math.pi * (i + 0.5 * ring) / cnt
                d = np.array([math.sin(a) * math.sin(tilt), math.cos(a) * math.sin(tilt) - 0.22, math.cos(tilt)])
                t = np.linspace(0, 1, 14)[:, None]
                h.lock(top + [0, 0, 0.06] + d * ln * h.u(0.88, 1.1) * t + np.array([0, 0, -0.10 if ring == 0 else -0.05]) * t ** 2 * ln, w, th=0.22, root=0.35, full=0.4, centre=top - [0, 0, 0.3])
        h.streak(burst) if ring == 2 else burst()
    for s in (1, -1):
        h.over(0.72 * s, 0.34, z_to_s(-0.22 if s > 0 else 0.02), 0.09, 0.05, sw=0.20 * s, lift=0.06, flick=0.08, w=0.21)
        h.over(1.25 * s, 0.45, z_to_s(-0.30), 0.07, 0.05, sw=0.06 * s, lift=0.03, flick=0.09, w=0.18)
    h.bangs(((0.3, -0.18, 0.12, 0.24),), s0=0.22)


def anime_buns(h):
    """Christmas theme: two swirled buns like sweets, with a second-colour stripe in every swirl, bangs and side locks."""
    line = hairline(0.40, 0.0, -0.36)
    h.cap(line, off=0.05)
    for s in (1, -1):
        for i in range(12):
            az = s * (0.80 + 2.3 * i / 11)
            t = np.linspace(0, 1, 14)
            h.lock(scalp(az + (s * 1.55 - az) * t ** 1.3, z_to_s(line(az)) + (0.36 - z_to_s(line(az))) * t, 0.03 + 0.05 * np.sin(t * 2.4)), 0.25, tip=0.55, root=0.75, grooves=4)
        c = scalp(s * 1.55, 0.44, 0.24)
        ax = np.array([0.55 * s, 0.10, 0.83])

        def coil(ph):                                                                  # a rope winding up into the bun
            t = np.linspace(0, 1, 60)
            g = 2 * math.pi * 1.6 * t + ph
            a = np.cross(ax, [0, 1.0, 0]); a /= np.linalg.norm(a)
            b = np.cross(ax, a)
            r = 0.30 * np.sqrt(np.clip(1 - (t * 1.02 - 0.12) ** 2, 0, 1)) * (1 - 0.55 * t ** 3)
            P = c + a * (np.cos(g) * r)[:, None] + b * (np.sin(g) * r)[:, None] + ax * (-0.16 + 0.44 * t)[:, None]
            h.lock(P, 0.21, th=0.20, n=60, root=0.8, full=0.1, tip=0.35, grooves=2, centre=c, shade=0.8)
        for k in range(4):
            (h.streak if k == 0 else (lambda f: f()))(lambda k=k: coil(k * math.pi / 2))
        h.over(1.08 * s, 0.25, z_to_s(-0.40), 0.08, 0.05, sw=0.05 * s, lift=0.03, flick=0.07, w=0.24)
    anime_bangs(h)
    ahoge(h)


def anime_ghost(h):
    """Last Bus theme: limp, rain-wet hair of a missing kid, hanging in separate strands, a few of them pale."""
    line = hairline(0.40, -0.25, -0.50)
    h.cap(line, off=0.04, shade=0.5)
    for ring in range(2):
        for i in range(21):
            az = 0.92 + (2 * math.pi - 1.84) * (i + 0.5 * ring) / 20.5
            az = az - 2 * math.pi if az > math.pi else az
            t = np.linspace(0, 1, 22)
            end = z_to_s(-0.82 + h.u(-0.12, 0.25))
            q = shoulders(scalp(az + 0.05 * np.sin(t * 6 + i), 0.10 + (end - 0.10) * t, 0.07 + 0.03 * ring + 0.02 * np.sin(t * 8 + i)), front=abs(az) < 1.6)
            go = lambda q=q: h.lock(q, h.u(0.17, 0.27), full=0.25, root=0.5, grooves=3)
            h.streak(go) if i % 9 == 2 and ring else go()
    h.bangs(((-0.2, -0.88, -0.10, 0.24), (-0.15, -0.62, 0.10, 0.20), (-0.05, -0.40, 0.20, 0.22), (0.0, -0.10, 0.03, 0.17), (0.05, 0.14, 0.22, 0.22), (0.1, 0.36, 0.14, 0.18), (0.2, 0.66, 0.06, 0.22), (0.2, 0.90, -0.14, 0.22)), off=0.08)


def anime_samurai(h):
    """Samurai theme: a high warrior ponytail that streams out behind, swept bangs, long strands framing the face."""
    line = hairline(0.40, 0.04, -0.34)
    h.cap(line)
    pulled(h, math.pi, 0.30, 24, line)
    p = scalp(math.pi, 0.30, 0.16)
    for i in range(15):
        a = 2 * math.pi * i / 15
        q = 0.16 * math.sqrt((i % 5 + 1) / 5)
        t = np.linspace(0, 1, 18)
        ln = h.u(1.35, 1.75)
        out = np.stack([np.cos(a) * q * (0.5 + 2.3 * t) + 0.10 * np.sin(t * 5 + a), -0.95 * np.sin(np.clip(t * 1.5, 0, 1) * math.pi / 2) * (0.75 + 0.25 * np.sin(a)) - 0.35 * t, 0.36 * np.sin(t * math.pi * 0.9) - ln * t ** 1.7 + np.sin(a) * q], -1)
        go = lambda P=p + out: h.lock(P, h.u(0.26, 0.36), th=0.18, root=0.4, full=0.35, centre=p + [0, -0.4, -0.4])
        h.streak(go) if i % 5 == 1 else go()
    for s in (1, -1):
        h.over(0.80 * s, 0.30, z_to_s(-0.62), 0.09, 0.07, sw=0.14 * s, lift=0.06, flick=0.10, w=0.24)
        h.over(1.12 * s, 0.38, z_to_s(-0.30), 0.08, 0.05, sw=0.06 * s, lift=0.04, flick=0.10, w=0.22)
    h.bangs(((0.15, -0.62, 0.02, 0.26), (0.1, -0.36, 0.16, 0.26), (0.05, -0.12, 0.10, 0.22), (-0.1, 0.20, 0.24, 0.26), (-0.15, 0.48, 0.12, 0.26)), s0=0.20)


def anime_hanabun(h):
    """Samurai theme: round side bun wrapped by a braid, straight princess bangs and long side locks."""
    line = hairline(0.40, 0.0, -0.36)
    h.cap(line, off=0.05)
    pulled(h, 2.35, 0.55, 26, line)
    c = scalp(2.35, 0.55, 0.26)
    ax = c / np.linalg.norm(c)
    a = np.cross(ax, [0, 0, 1.0]); a /= np.linalg.norm(a)
    b = np.cross(ax, a)
    for k in range(5):
        t = np.linspace(0, 1, 50)
        g = 2 * math.pi * 1.2 * t + k * 2 * math.pi / 5
        r = 0.36 * np.sqrt(np.clip(1 - (t * 1.02 - 0.15) ** 2, 0, 1)) * (1 - 0.6 * t ** 3)
        P = c + a * (np.cos(g) * r)[:, None] + b * (np.sin(g) * r)[:, None] + ax * (-0.18 + 0.48 * t)[:, None]
        go = lambda P=P: h.lock(P, 0.24, th=0.22, n=50, root=0.8, full=0.1, tip=0.35, grooves=3, centre=c)
        h.streak(go) if k == 0 else go()
    g = np.linspace(0, 2 * math.pi, 40)
    h.braid(c - ax * 0.10 + a * np.cos(g)[:, None] * 0.40 + b * np.sin(g)[:, None] * 0.40, 0.20, 7, taper=0.0)
    for s in (1, -1):
        h.over(0.95 * s, 0.28, z_to_s(-0.72), 0.08, 0.06, sw=0.05 * s, lift=0.03, flick=0.05, w=0.28)
        h.over(1.18 * s, 0.34, z_to_s(-0.58), 0.07, 0.05, sw=0.05 * s, lift=0.03, flick=0.06, w=0.24)
    anime_bangs(h)


STYLES = dict(messy=messy, curtain=curtain, spiky=spiky, ponytail=ponytail, braids=braids, wavy=wavy, curly=curly, puffs=puffs, anime_hero=anime_hero, anime_wolf=anime_wolf,
              anime_villain=anime_villain, anime_twintails=anime_twintails, anime_hime=anime_hime, anime_bob=anime_bob,
              anime_shadow=anime_shadow, anime_storm=anime_storm, anime_topknot=anime_topknot,
              anime_buns=anime_buns, anime_ghost=anime_ghost,
              anime_samurai=anime_samurai, anime_hanabun=anime_hanabun)
# hair ties: (points, colour name) added as rings by add()
TIES = {"ponytail": [scalp(math.pi, 0.42, 0.07)], "anime_topknot": [scalp(math.pi, 0.16, 0.11)], "anime_samurai": [scalp(math.pi, 0.30, 0.13)], "anime_shadow": [], "braids": [np.array([0.66, 0.72, -1.72]), np.array([-0.66, 0.72, -1.72])],
        "anime_twintails": [scalp(1.95, 0.52, 0.10), scalp(-1.95, 0.52, 0.10)],
        "puffs": [scalp(1.7, 0.60, 0.06), scalp(-1.7, 0.60, 0.06)]}


def add(rig, style, mt, cz=4.62, tie=None, scale=1.0, seed=3, streak=None):
    """Put a hairstyle on a rigged character whose head (r6lib Builder.head, radius 0.66, height 1.24) is centred at cz."""
    h = (Anime if style.startswith("anime") else Hair)(seed)
    STYLES[style](h)
    v, f, c = h.mesh()
    obs = [S.add_mesh("Hair_" + style, v * scale + [0, 0, cz], f, mt, c)]
    if h.alt:                                          # the second colour: pass streak=L.mat("streak_...", ...), else the same hair
        v2, f2, c2 = h.mesh(alt=True)
        obs.append(S.add_mesh("Streak_" + style, v2 * scale + [0, 0, cz], f2, streak or mt, c2))
    if tie and TIES.get(style):
        T = S.Tubes()
        for p in TIES[style]:
            for k in range(3):
                g = np.linspace(0, 2 * math.pi, 26)
                flat = style != "ponytail"
                r = {"puffs": 0.2, "anime_twintails": 0.17, "anime_topknot": 0.15, "anime_samurai": 0.18}.get(style, 0.115)
                ax = np.array(p) * [1, 1, 0] if style != "braids" else np.array([0, 0, 1.0])
                ax = ax + ([0, 0, 0.5] if style != "braids" else [0, 0, 0])
                ax = ax / np.linalg.norm(ax)
                a = np.cross(ax, [0.1, 0.3, 0.9] if style != "braids" else [1.0, 0, 0]); a /= np.linalg.norm(a)
                b = np.cross(ax, a)
                pts = np.asarray(p) + ax * (k - 1) * 0.045 + (a * np.cos(g)[:, None] + b * np.sin(g)[:, None]) * r
                T.horn(np.r_[pts, pts[:1]] * scale + [0, 0, cz], 0.034, "#ffffff", "#ffffff", n=30, seg=8, power=0.0)
        obs.append(T.build("HairTie", tie))
    if rig:
        for ob in obs:
            for g in L.BONES:
                vg = ob.vertex_groups.new(name=g)
                if g == "Head":
                    vg.add(list(range(len(ob.data.vertices))), 1.0, "REPLACE")
            ob.parent = rig
            ob.modifiers.new("Armature", "ARMATURE").object = rig
    print(f"hair {style}: {len(f) * 2} triangles")
    return obs


if __name__ == "__main__":
    out = os.path.join(os.path.dirname(__file__), "..", "assets")
    for st in sys.argv[1:] or STYLES:
        L.reset()
        add(None, st, L.mat("hair_base", "#ffffff", 0.42), cz=0, tie=L.mat("cloth_tie", "#c8283a", 0.7), streak=L.mat("streak_base", "#ffffff", 0.42))
        L.export_glb(os.path.join(out, f"hair_{st}.glb"))
