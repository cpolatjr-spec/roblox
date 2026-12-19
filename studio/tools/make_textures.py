"""Generate the high-resolution tileable PBR texture library (albedo / normal / roughness).

Run: python3 tools/make_textures.py   -> assets/textures/<kind>_{albedo,normal,rough}.jpg
Albedo maps are multipliers on the material's base colour, except the stone kinds, which carry
their own colour (the Three.js side sets those materials' base colour to white).
"""
import os
import sys

import cv2
import numpy as np
from scipy.spatial import cKDTree

OUT = os.path.join(os.path.dirname(__file__), "..", "assets", "textures")
rng = np.random.default_rng(7)


def spectral(n, beta=2.0, fmin=1, fmax=None, seed=None):
    """Tileable fractal noise in 0..1 via FFT filtering of white noise."""
    r = np.random.default_rng(seed)
    f = np.fft.fftfreq(n) * n
    fx, fy = np.meshgrid(f, f)
    k = np.hypot(fx, fy)
    k[0, 0] = 1
    amp = 1 / k ** (beta / 2)
    amp[k < fmin] = 0
    if fmax:
        amp[k > fmax] = 0
    w = np.fft.ifft2(np.fft.fft2(r.standard_normal((n, n))) * amp).real
    w -= w.min()
    return w / w.max()


def voronoi(n, cells, seed, stretch=(1.0, 1.0)):
    """Tileable Voronoi: returns F1, F2 (in cell units) and per-pixel cell id."""
    r = np.random.default_rng(seed)
    g = np.stack(np.meshgrid(np.arange(cells), np.arange(cells)), -1).reshape(-1, 2).astype(float)
    pts = (g + 0.15 + 0.7 * r.random(g.shape)) / cells
    pts *= stretch
    tree = cKDTree(pts, boxsize=stretch)
    ys, xs = np.mgrid[0:n, 0:n] / n
    q = np.stack([xs.ravel() * stretch[0], ys.ravel() * stretch[1]], -1)
    d, i = tree.query(q, k=2, workers=-1)
    return (d[:, 0] * cells).reshape(n, n), (d[:, 1] * cells).reshape(n, n), i[:, 0].reshape(n, n)


def ss(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def normal_from_height(h, strength):
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * strength
    dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * strength
    nz = np.ones_like(h)
    l = np.sqrt(dx * dx + dy * dy + 1)
    # OpenGL convention (green up); image rows go down, so flip dy
    return np.stack([(-dx / l) * 0.5 + 0.5, (dy / l) * 0.5 + 0.5, (nz / l) * 0.5 + 0.5], -1)


def save(kind, albedo, height, rough, strength):
    os.makedirs(OUT, exist_ok=True)
    if albedo.ndim == 2:
        albedo = np.stack([albedo] * 3, -1)
    a = (np.clip(albedo, 0, 1) ** (1 / 1.0) * 255).astype(np.uint8)
    cv2.imwrite(f"{OUT}/{kind}_albedo.jpg", cv2.cvtColor(a, cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 92])
    nm = (normal_from_height(height, strength) * 255).astype(np.uint8)
    cv2.imwrite(f"{OUT}/{kind}_normal.jpg", cv2.cvtColor(nm, cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 94])
    cv2.imwrite(f"{OUT}/{kind}_rough.jpg", (np.clip(rough, 0, 1) * 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 90])
    print("wrote", kind, albedo.shape[0])


def hexc(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])


def cobble(n=2048):
    f1, f2, cid = voronoi(n, 12, 1)
    edge = f2 - f1
    mask = ss(0.02, 0.16, edge)
    cr = np.random.default_rng(2).random(cid.max() + 1)
    fine = spectral(n, 1.2, 40, seed=3)
    mid = spectral(n, 2.0, 6, 80, seed=4)
    macro = spectral(n, 2.5, 1, 6, seed=5)
    chips = ss(0.72, 0.8, spectral(n, 1.6, 20, 160, seed=6))
    h = np.sqrt(mask) * (0.75 + 0.25 * cr[cid]) + fine * 0.08 + mid * 0.1 - chips * 0.12 * mask
    pal = np.array([hexc(c) for c in ("#8a7f72", "#a39785", "#b8ab98", "#7d7368", "#9c8a76", "#a8a49a")])
    base = pal[(cr[cid] * len(pal)).astype(int) % len(pal)]
    base = base * (0.82 + 0.3 * fine[..., None]) * (0.85 + 0.25 * mid[..., None])
    base *= (0.8 + 0.2 * np.sqrt(mask))[..., None]
    soil = hexc("#3b3229") * (0.7 + 0.6 * fine[..., None])
    moss = hexc("#4d5a2e")
    gap = soil * (1 - 0.6 * mid[..., None]) + moss * 0.6 * mid[..., None]
    alb = base * mask[..., None] + gap * (1 - mask[..., None])
    alb *= (0.72 + 0.32 * macro)[..., None]
    rough = 0.72 + 0.18 * (1 - mask) + 0.1 * fine
    save("cobble", alb, h, rough, 10.0)


def slab(n=2048):
    rows, ys, xs = 4, *np.mgrid[0:n, 0:n] / n
    r = np.random.default_rng(11)
    row = np.floor(ys * rows).astype(int)
    shift = r.random(rows)[row]
    cols = 3
    cx = (xs + shift) * cols
    col = np.floor(cx).astype(int) % cols
    sid = row * cols + col
    fx, fy = cx - np.floor(cx), ys * rows - row
    edge = np.minimum(np.minimum(fx, 1 - fx) / cols, np.minimum(fy, 1 - fy) / rows)
    warp = spectral(n, 2.0, 4, 40, seed=12) * 0.012
    mask = ss(0.004, 0.014, edge + warp - 0.006)
    fine = spectral(n, 1.3, 30, seed=13)
    stain = spectral(n, 2.6, 1, 10, seed=14)
    crack = ss(0.985, 1.0, 1 - np.abs(spectral(n, 2.0, 3, 30, seed=15) - 0.5) * 2)
    sr = r.random(rows * cols)[sid]
    h = mask * (0.85 + 0.15 * sr) + fine * 0.12 - crack * 0.25
    base = hexc("#c9bca8") * (0.86 + 0.16 * sr[..., None]) * (0.85 + 0.25 * fine[..., None])
    base *= (0.75 + 0.3 * stain)[..., None]
    moss = hexc("#6f7744")
    base = base * (1 - 0.25 * ss(0.6, 0.9, stain)[..., None]) + moss * 0.25 * ss(0.6, 0.9, stain)[..., None]
    alb = base * mask[..., None] + hexc("#4a4137")[None, None] * (1 - mask[..., None])
    alb *= (1 - 0.35 * crack)[..., None]
    save("slab", alb, h, 0.78 + 0.15 * (1 - mask) + 0.07 * fine, 8.0)


def plaster(n=2048):
    bumps = spectral(n, 1.7, 8, seed=21)
    fine = spectral(n, 1.0, 60, seed=22)
    stain = spectral(n, 2.8, 1, 8, seed=23)
    streak = cv2.resize(spectral(256, 2.0, 2, 40, seed=24), (n, n), interpolation=cv2.INTER_CUBIC)
    streak = cv2.GaussianBlur(cv2.resize(streak, (n // 8, n)), (1, 31), 0)
    streak = cv2.resize(streak, (n, n), interpolation=cv2.INTER_CUBIC)
    crack = ss(0.992, 1.0, 1 - np.abs(spectral(n, 2.1, 4, 50, seed=25) - 0.5) * 2)
    speck = ss(0.82, 0.9, spectral(n, 0.6, 100, seed=26))
    h = bumps * 0.55 + fine * 0.35 - crack * 0.5
    alb = 0.9 * (0.88 + 0.12 * bumps) * (0.82 + 0.22 * stain) * (0.9 + 0.12 * streak)
    alb = alb * (1 - 0.35 * crack) * (1 - 0.18 * speck)
    save("plaster", alb, h, 0.9 + 0.08 * fine, 3.5)


def wood(n=1024):
    planks = 6
    ys, xs = np.mgrid[0:n, 0:n] / n
    row = np.floor(ys * planks).astype(int)
    fy = ys * planks - row
    r = np.random.default_rng(31)
    off = r.random(planks)[row]
    gn = cv2.resize(spectral(n, 2.0, 1, 48, seed=32)[:, : n // 10], (n, n), interpolation=cv2.INTER_CUBIC)
    grain_src = np.sin((ys * planks * 9 + gn * 4 + off * 20) * np.pi * 2) * 0.5 + 0.5
    fibers = cv2.blur(spectral(n, 0.5, 30, seed=33), (41, 1))
    gap = ss(0.0, 0.035, np.minimum(fy, 1 - fy))
    knot_v = voronoi(n, 5, 34)[0]
    knot = ss(0.07, 0.0, knot_v)
    wear = ss(0.62, 0.75, spectral(n, 1.6, 6, 200, seed=35)) * ss(0.25, 0.0, np.minimum(fy, 1 - fy))
    tone = 0.5 + 0.3 * grain_src ** 1.5 + 0.2 * fibers - 0.3 * knot + (r.random(planks)[row] - 0.5) * 0.18
    alb = tone * (0.35 + 0.65 * gap)
    alb = np.stack([alb, alb, alb], -1)
    alb = alb * (1 - 0.6 * wear[..., None]) + np.array([1.0, 0.88, 0.72]) * 0.6 * wear[..., None]
    h = gap * (0.6 + 0.2 * grain_src + 0.2 * fibers) - knot * 0.2
    save("wood", alb, h, 0.62 + 0.25 * fibers + 0.1 * (1 - gap), 7.0)


def tiles(n=1024):
    rows, cols = 8, 6
    ys, xs = np.mgrid[0:n, 0:n] / n
    row = np.floor(ys * rows).astype(int)
    fy = ys * rows - row
    cx = xs * cols + (row % 2) * 0.5
    col = np.floor(cx).astype(int)
    fx = cx - col
    r = np.random.default_rng(41)
    tid = (row * 13 + col * 7) % 97
    tr = r.random(97)[tid]
    round_bottom = np.hypot((fx - 0.5) * 2, np.clip(fy - 0.45, 0, None) * 1.9)
    inside = ss(1.0, 0.9, round_bottom) * ss(0.0, 0.05, fx) * ss(1.0, 0.95, fx)
    fine = spectral(n, 1.3, 30, seed=42)
    h = inside * (0.3 + 0.7 * fy) + fine * 0.1
    alb = (0.7 + 0.25 * tr) * (0.85 + 0.2 * fine) * (0.45 + 0.55 * inside) * (0.8 + 0.2 * fy)
    save("tiles", alb, h, 0.8 + 0.15 * fine, 7.0)


def knit(n=1024):
    cols, rows = 16, 13
    ys, xs = np.mgrid[0:n, 0:n] / n
    cx, cy = xs * cols, ys * rows
    ix, fx = np.floor(cx), cx - np.floor(cx)
    iy, fy = np.floor(cy), cy - np.floor(cy)
    half = np.where(fx < 0.5, -1.0, 1.0)
    lx = (fx - np.where(half < 0, 0.25, 0.75)) * 2
    ly = fy - 0.5
    a = half * 0.6
    rx, ry = lx * np.cos(a) - ly * np.sin(a), lx * np.sin(a) + ly * np.cos(a)
    d = (rx / 0.66) ** 2 + (ry / 0.6) ** 2 * 1.5
    lobe = np.sqrt(np.clip(1 - d, 0, 1))
    twist = np.sin((ry * 7 + rx * 2) * np.pi) * 0.5 + 0.5        # plied yarn
    fuzz = spectral(n, 0.8, 80, seed=51)
    var = np.random.default_rng(52).random((rows + 1, cols + 1))[iy.astype(int), ix.astype(int)]
    h = lobe * (0.8 + 0.2 * twist) + fuzz * 0.12
    alb = (0.5 + 0.5 * lobe ** 0.7) * (0.9 + 0.1 * twist) * (0.93 + 0.1 * var) - fuzz * 0.06
    macro = spectral(n, 2.5, 1, 4, seed=53)
    alb *= 0.92 + 0.12 * macro
    save("knit", alb, h, 0.88 + 0.1 * fuzz, 9.0)


def denim(n=1024):
    ys, xs = np.mgrid[0:n, 0:n] / n
    twill = np.sin((xs * 90 + ys * 90) * np.pi * 2) * 0.5 + 0.5
    weft = np.sin(ys * 260 * np.pi * 2) * 0.5 + 0.5
    slub = cv2.blur(spectral(n, 1.0, 20, seed=61), (25, 1))
    fade = spectral(n, 2.4, 1, 6, seed=62)
    fuzz = spectral(n, 0.6, 100, seed=63)
    h = twill * 0.6 + weft * 0.15 + slub * 0.25
    alb = (0.7 + 0.16 * twill + 0.14 * slub + 0.08 * fuzz) * (0.93 + 0.1 * fade)
    save("denim", alb, h, 0.9 + 0.08 * fuzz, 3.5)


def canvas(n=1024):
    ys, xs = np.mgrid[0:n, 0:n] / n
    wv = (np.sin(xs * 128 * np.pi * 2) * np.sin(ys * 128 * np.pi * 2)) * 0.5 + 0.5
    fib = spectral(n, 0.9, 50, seed=71)
    dirt = spectral(n, 2.6, 1, 8, seed=72)
    h = wv * 0.5 + fib * 0.5
    alb = (0.82 + 0.1 * wv + 0.1 * fib) * (0.93 + 0.09 * dirt)
    save("canvas", alb, h, 0.88 + 0.1 * fib, 3.0)


def leather(n=1024):
    f1, f2, _ = voronoi(n, 60, 81)
    grain = ss(0.0, 0.25, f2 - f1)
    crease = ss(0.97, 1.0, 1 - np.abs(spectral(n, 2.0, 3, 20, seed=82) - 0.5) * 2)
    macro = spectral(n, 2.4, 1, 6, seed=83)
    h = grain * 0.6 - crease * 0.6
    alb = (0.8 + 0.15 * grain + 0.15 * macro) * (1 - 0.2 * crease)
    save("leather", alb, h, 0.42 + 0.2 * (1 - grain) + 0.15 * crease, 4.0)


def bread(n=1024):
    bumps = spectral(n, 1.9, 3, seed=91)
    fine = spectral(n, 1.0, 40, seed=92)
    crack = ss(0.975, 1.0, 1 - np.abs(spectral(n, 2.2, 2, 12, seed=93) - 0.5) * 2)
    flour = ss(0.6, 0.85, spectral(n, 1.8, 4, 60, seed=94))
    h = bumps * 0.7 + fine * 0.2 - crack * 0.4
    tone = (0.72 + 0.3 * bumps) * (0.9 + 0.12 * fine)
    alb = np.stack([tone, tone * 0.97, tone * 0.92], -1)
    alb = alb * (1 - crack[..., None] * 0.2) + np.array([1.35, 1.25, 1.05]) * (crack * 0.5 + flour * 0.15)[..., None] * 0.45
    save("bread", alb, h, 0.55 + 0.2 * fine + 0.2 * flour, 6.0)


def grass(n=2048):
    blades = spectral(n, 0.4, 200, seed=101)
    clump = spectral(n, 1.6, 8, 120, seed=102)
    patch = spectral(n, 2.6, 1, 8, seed=103)
    dirt = ss(0.62, 0.75, spectral(n, 2.2, 2, 30, seed=104))
    h = blades * 0.6 + clump * 0.4
    g = np.stack([0.34 + 0.2 * clump + 0.12 * blades, 0.52 + 0.24 * clump + 0.14 * blades, 0.22 + 0.1 * clump], -1)
    g *= (0.75 + 0.35 * patch)[..., None]
    soil = np.stack([0.42 + 0.1 * blades, 0.34 + 0.08 * blades, 0.26 + 0.06 * blades], -1)
    alb = g * (1 - dirt[..., None]) + soil * dirt[..., None]
    save("grass", alb, h, 0.9 + 0.08 * blades, 6.0)


def rock(n=1024):
    f1, f2, cid = voronoi(n, 6, 111)
    facets = ss(0.0, 0.3, f2 - f1)
    fine = spectral(n, 1.2, 30, seed=112)
    strata = np.sin((np.mgrid[0:n, 0:n][0] / n * 14 + spectral(n, 2.0, 2, 20, seed=113) * 3) * np.pi) * 0.5 + 0.5
    h = facets * 0.6 + fine * 0.25 + strata * 0.15
    alb = (0.62 + 0.2 * facets + 0.15 * fine + 0.08 * strata)
    save("rock", alb, h, 0.85 + 0.1 * fine, 7.0)


def dirt(n=1024):
    base = spectral(n, 1.6, 4, seed=121)
    fine = spectral(n, 0.8, 60, seed=122)
    f1, f2, cid = voronoi(n, 40, 123)
    peb = ss(0.25, 0.05, f1) * (np.random.default_rng(124).random(cid.max() + 1)[cid] > 0.6)
    h = base * 0.5 + fine * 0.3 + peb * 0.5
    c = np.stack([0.50 + 0.12 * base, 0.40 + 0.10 * base, 0.30 + 0.07 * base], -1) * (0.85 + 0.25 * fine[..., None])
    c = c * (1 - peb[..., None] * 0.3) + np.array([0.62, 0.58, 0.55]) * peb[..., None] * 0.6
    save("dirt", c, h, 0.92 + 0.06 * fine, 6.0)


if __name__ == "__main__":
    kinds = sys.argv[1:] or ["cobble", "slab", "plaster", "wood", "tiles", "knit", "denim", "canvas", "leather", "bread", "grass", "rock", "dirt"]
    for k in kinds:
        globals()[k]()
