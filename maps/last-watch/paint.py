"""Hand-painted looking textures, made from thousands of brush strokes. They repeat without a seam.
Each is pale and nearly gray, because the painted corners of the models give the color.
`python3 paint.py` writes out/<name>.rgba (color) and out/<name>_n.rgba (bumps), 8 bytes of size first."""
import math, os
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter
from scipy.spatial import cKDTree

N = 512
def noise(g, size, stretch=(1, 1)):
    """Soft clouds, 0 to 1. size: how wide one cloud is, in pixels."""
    n = gaussian_filter(g.random((N, N)), (size * stretch[1], size * stretch[0]), mode="wrap"); return (n - n.min()) / np.ptp(n)
def cells(g, count, stretch=1., warp=0.):
    """Distance to the border between random cells, and a random number for each cell."""
    p = g.random((count, 2)) * N; P = np.concatenate([p + [i * N, j * N] for i in (-1, 0, 1) for j in (-1, 0, 1)]); y, x = np.mgrid[0:N, 0:N].astype(float)
    if warp: x = x + (noise(g, 14) - .5) * warp; y = y + (noise(g, 14) - .5) * warp
    d, i = cKDTree(P * [stretch, 1]).query(np.stack([x * stretch, y], -1).reshape(-1, 2), 2)
    return (d[:, 1] - d[:, 0]).reshape(N, N), g.random(count)[i[:, 0] % count].reshape(N, N)
def strokes(g, field, count, long, wide, angle, spread, jitter, over=None):
    """Repaint a gray picture as brush strokes, big ones first."""
    im = Image.fromarray(np.uint8(np.clip(field if over is None else over, 0, 1) * 255)); d = ImageDraw.Draw(im)
    for k in range(count):
        s = 1.6 - 1.1 * k / count; x, y = g.random(2) * N; a = math.radians(angle + g.normal() * spread); L, W = long * s * g.uniform(.5, 1.3) / 2, wide * s * g.uniform(.6, 1.3) / 2
        v = int(np.clip(field[int(y), int(x)] + g.normal() * jitter, 0, 1) * 255); c, n = math.cos(a), math.sin(a); q = [(x + c * u * L - n * w * W, y + n * u * L + c * w * W) for u, w in ((-1, -.2), (-.6, -1), (.5, -.8), (1, 0), (.6, .9), (-.5, 1))]
        for i in ((-N, 0, N) if min(p[0] for p in q) < 0 or max(p[0] for p in q) > N else (0,)):
            for j in ((-N, 0, N) if min(p[1] for p in q) < 0 or max(p[1] for p in q) > N else (0,)): d.polygon([(u + i, w + j) for u, w in q], fill=v)
    return np.asarray(im) / 255.
def mix(a, b, k): return a + (b - a) * np.clip(k, 0, 1)[..., None]
def tint(v, c): return v[..., None] * np.array(c, float)
def shift(a, x, y): return np.roll(a, (y, x), (0, 1))

def rough_(C):
    """More distance between the light and the dark spots."""
    return C.mean() + (C - C.mean()) * 1.4

def rock(g):
    """Cliff stone: layers, cracks with a pale lower lip, lichen and dark water marks."""
    lay = noise(g, 7, (9, 1)); e, cell = cells(g, 26, .55, 60); h = .45 + .3 * (lay - .5) + .25 * (noise(g, 26) - .5) + .3 * (cell - .5); f = strokes(g, h, 5200, 44, 11, 6, 16, .07); crack = np.clip(1 - e / 4.5, 0, 1) * (noise(g, 34) > .4)
    lip = np.clip(shift(crack, 1, 5) - crack, 0, 1); v = .5 + .62 * f; v = v * (1 - .55 * crack) + .07 * lip; streak = np.clip(noise(g, 5, (1, 14)) * 2.4 - 1.45, 0, 1); C = tint(v, (.99, 1, 1.01)); C = mix(C, C * [.66, .7, .72], streak * .75)
    C = rough_(C); li = np.clip((noise(g, 3.5) * .55 + noise(g, 20) * .75 - .74) * 9, 0, 1) * .8; return mix(C, tint(.72 + .34 * f, (1, 1.04, .86)), li), f * .8 - crack * .5
def stone(g):
    """Cut stone: chisel marks, chips, stains."""
    h = .5 + .35 * (noise(g, 30) - .5) + .3 * (noise(g, 9) - .5); f = strokes(g, h, 7000, 26, 8, -18, 24, .07); e, _ = cells(g, 9, 1, 90); crack = np.clip(1 - e / 1.7, 0, 1) * np.clip(noise(g, 30) * 6 - 2.9, 0, 1); chip, id_ = cells(g, 170, 1, 8); chip = np.clip(chip / 7, 0, 1) * (id_ > .9)
    v = .56 + .52 * f; v = v * (1 - .6 * crack) * (1 - .13 * chip) + .16 * np.clip(shift(crack, 2, 4) - crack, 0, 1) + .14 * np.clip(shift(chip, 0, 4) - chip, 0, 1); C = tint(v, (1.01, 1, .97)); run = np.clip(noise(g, 6, (1, 12)) * 2.5 - 1.5, 0, 1); C = mix(C, C * [.7, .74, .66], run * .7)
    C = mix(C, tint(.62 + .4 * f, (.9, 1.02, .84)), np.clip(noise(g, 18) * 3 - 1.8, 0, 1) * .75); C = mix(C, tint(.8 + .3 * f, (1, 1.03, .88)), np.clip((noise(g, 3) * .6 + noise(g, 22) * .75 - .78) * 9, 0, 1) * .75); return rough_(C), f * .6 - crack * .8 - chip * .5
def flag(g):
    """Paving that people walked on for ages: soft hollows, scratches, grit, hardly a crack."""
    f = strokes(g, .5 + .5 * (noise(g, 34) - .5) + .22 * (noise(g, 6) - .5), 8000, 20, 9, 10, 70, .07); pit = np.clip(noise(g, 2.2) * 5 - 3.5, 0, 1); e, id_ = cells(g, 13, 1, 120); crack = np.clip(1 - e / 1.5, 0, 1) * np.clip(noise(g, 40) * 6 - 3.3, 0, 1); v = (.6 + .46 * f) * (1 - .3 * pit) * (1 - .4 * crack)
    C = tint(v, (1.02, 1, .96)); C = mix(C, C * [.72, .8, .68], np.clip(noise(g, 28) * 3.2 - 1.6, 0, 1) * .9); C = mix(C, tint(.74 + .3 * f, (.98, 1.03, .86)), np.clip((noise(g, 3) * .6 + noise(g, 18) * .7 - .78) * 9, 0, 1) * .6); return rough_(C), f * .5 - pit * .4 - crack * .7
def bark(g):
    """Deep grooves that run up the trunk, plates between them, moss on some."""
    e, cell = cells(g, 90, 7.5, 20); groove = np.clip(1 - e / 12, 0, 1); f = strokes(g, .45 + .35 * (cell - .5) + .4 * (noise(g, 5, (1, 7)) - .5), 5200, 46, 6, 90, 7, .1); v = (.5 + .72 * f) * (1 - .5 * groove ** 1.3) + .22 * np.clip(shift(groove, 5, 0) - groove, 0, 1)
    C = tint(v, (1.02, 1, .98)); return mix(C, tint(.45 + .6 * f, (.85, 1.02, .8)), np.clip(noise(g, 24) * 3.4 - 2.3, 0, 1) * .75), f * .5 - groove
def wood(g):
    """Old timber: long grain, knots, splits, gray weathered patches. The grain runs up the picture."""
    y, x = np.mgrid[0:N, 0:N].astype(float); push = np.zeros((N, N)); knots = np.zeros((N, N))
    for _ in range(4):
        a, b = g.random(2) * N; dx = (x - a + N / 2) % N - N / 2; dy = (y - b + N / 2) % N - N / 2; r = np.hypot(dx * 2.1, dy * .8); push += 13 * np.sign(dx) * np.exp(-(r / 46) ** 2); knots += np.exp(-(r / 15) ** 2) * (.7 + .3 * np.sin(r * .9))
    u = x + push + 9 * (noise(g, 60) - .5); line = noise(g, 1.6, (1, 60)); grain = np.stack([np.interp((u[i] % N), np.arange(N), line[i]) for i in range(N)]); f = strokes(g, .3 + .55 * grain, 4200, 70, 4.5, 90, 2.5, .07); split = np.clip(noise(g, 1.5, (1, 26)) * 7 - 5.4, 0, 1)
    v = (.52 + .66 * f) * (1 - .55 * np.clip(knots, 0, 1)) * (1 - .7 * split); C = tint(v, (1.02, 1, .97)); gray = np.clip(noise(g, 34, (1, 2.4)) * 3 - 1.5, 0, 1); return mix(C, tint(v * 1.02, (.95, .99, 1.05)), gray * .7), f * .6 - split - knots * .3
def earth(g):
    """Trodden soil: clods, small stones, leaf bits."""
    f = .55 * strokes(g, .42 + .5 * (noise(g, 20) - .5) + .3 * (noise(g, 5) - .5), 16000, 8, 4, 0, 90, .07) + .45 * (.42 + .4 * (noise(g, 1.3) - .5) + .3 * (noise(g, 3.5) - .5) + .3 * (noise(g, 14) - .5)); e, id_ = cells(g, 420, 1, 6); s = np.clip(e / 6, 0, 1) * (id_ > .86) * (noise(g, 30) > .36); v = .4 + .8 * f; C = tint(v, (1.02, 1, .96)); C = mix(C, C * .5, np.clip(shift(s, 2, 4) - s, 0, 1)); C = mix(C, tint(.36 + .4 * id_ + .22 * f, (.97, 1, 1.03)), s * 1.4)
    im = Image.fromarray(np.uint8(np.clip(C, 0, 1) * 255)); d = ImageDraw.Draw(im)
    for _ in range(90):
        x, y = g.uniform(14, N - 14, 2); a = g.random() * 6.28; L = g.uniform(5, 11); c, n = math.cos(a), math.sin(a); t = [(1, .82, .55), (.8, .62, .5), (.72, .8, .5)][g.integers(3)]; d.polygon([(x + c * u * L - n * w * L, y + n * u * L + c * w * L) for u, w in ((-1, 0), (0, -.42), (1, 0), (0, .42))], fill=tuple(int(q * 235) for q in t)); d.line([(x - c * L, y - n * L), (x + c * L, y + n * L)], fill=tuple(int(q * 150) for q in t))
    return np.asarray(im) / 255., f * .55 + s * .3
def grass(g):
    """Short blades on dark ground, in clumps of three tones."""
    base = .34 + .4 * noise(g, 24); im = Image.fromarray(np.uint8(np.clip(tint(strokes(g, base, 3000, 20, 9, 0, 90, .08), (.85, 1, .9)), 0, 1) * 255)); d = ImageDraw.Draw(im); H = np.zeros((N, N)); lum = noise(g, 26)
    for k in range(9500):
        x, y = g.random(2) * N; L = g.uniform(11, 25); lean = g.normal() * .55 + (lum[int(y), int(x)] - .5) * 2; v = .42 + .5 * k / 9500 + .3 * (lum[int(y), int(x)] - .5) + g.normal() * .06; t = [(.95, 1, .92), (1.02, 1, .85), (.9, .99, .98)][g.integers(3)]; w = g.uniform(1.1, 2.3)
        for i in (-N, 0, N) if x < 30 or x > N - 30 else (0,):
            for j in (0, N) if y < 30 else (0,): d.polygon([(x + i - w, y + j), (x + i + w, y + j), (x + i + lean * L * .8 + .4, y + j - L)], fill=tuple(int(np.clip(v * q, 0, 1) * 255) for q in t))
    C = np.asarray(im) / 255.; return C, C.mean(-1)
def leaf(g):
    """Leaves over leaves, dark gaps between them."""
    im = Image.new("RGB", (N, N), (70, 82, 84)); d = ImageDraw.Draw(im); lum = noise(g, 30)
    for k in range(2300):
        x, y = g.random(2) * N; a = g.normal() * .9 + 1.57; L = g.uniform(13, 25); v = .4 + .56 * (k / 2300) ** .8 + .28 * (lum[int(y), int(x)] - .5) + g.normal() * .05; t = [(.95, 1, .94), (1.03, 1, .87), (.9, .98, .98)][g.integers(3)]; c, n = math.cos(a), math.sin(a)
        for i in (-N, 0, N) if x < 34 or x > N - 34 else (0,):
            for j in (-N, 0, N) if y < 34 or y > N - 34 else (0,):
                f = lambda u, w: (x + i + c * u * L - n * w * L, y + j + n * u * L + c * w * L); col = lambda q: tuple(int(np.clip(v * q * z, 0, 1) * 255) for z in t); d.polygon([f(-1, 0), f(-.3, -.42), f(.35, -.34), f(1, 0)], fill=col(1.1)); d.polygon([f(-1, 0), f(-.3, .42), f(.35, .34), f(1, 0)], fill=col(.86)); d.line([f(-1, 0), f(.9, 0)], fill=col(.66))
    C = np.asarray(im) / 255.; return C, C.mean(-1)

def beam(g):
    """The same timber lying down."""
    C, h = wood(g); return C.transpose(1, 0, 2), h.T

def ripple(g):
    """Still liquid: faint light lines that cross each other."""
    e, _ = cells(g, 30, 1, 46); line = np.clip(1 - e / 5, 0, 1) * noise(g, 30); f = .5 + .3 * (noise(g, 18) - .5); return tint(.72 + .2 * f + .12 * line, (.97, 1, 1.02)), f * .4 + line * .06

ALL = dict(rock=(rock, 3.4), stone=(stone, 3.6), bark=(bark, 4.), flag=(flag, 2.8), wood=(wood, 2.4), beam=(beam, 2.4), earth=(earth, 3.2), grass=(grass, 1.2), leaf=(leaf, 1.4), ripple=(ripple, 1.))
def cutouts(g):
    """Four cut-outs with clear edges: two sprays of leaves, hanging ivy, and a fringe of moss."""
    M = N * 2; im = Image.new("RGBA", (M * 2, M * 2), (150, 172, 146, 0)); d = ImageDraw.Draw(im); f = lambda v, t=(.96, 1, .93): tuple(int(np.clip(v * k, 0, 1) * 255) for k in t) + (255,)
    def one(x, y, a, L, w, v):                               # a leaf: a light half, a darker half, a vein
        c, s = math.cos(a), math.sin(a); q = lambda u, k: (x + c * u * L - s * k * L, y + s * u * L + c * k * L); t = [(.96, 1, .93), (1.01, 1, .87), (.9, .99, .96)][g.integers(3)]
        d.polygon([q(0, 0), q(.3, -w), q(.68, -w * .8), q(1, 0)], fill=f(v * 1.1, t)); d.polygon([q(0, 0), q(.3, w), q(.68, w * .8), q(1, 0)], fill=f(v * .84, t)); d.line([q(0, 0), q(.95, 0)], fill=f(v * .62, t), width=4)
    for ox, n, L0 in ((0, 300, .1), (M, 170, .14)):          # sprays, dark in the heart and light at the tips
        for k in range(n):
            t = k / n; a = g.random() * 6.283; R = M * .47 * (1 - t) ** .6 * g.uniform(.6, 1.04) * (1 + .22 * math.sin(a * 5 + ox)); L = M * L0 * g.uniform(.75, 1.15); x, y = ox + M / 2 + math.cos(a) * R * .82, M / 2 + math.sin(a) * R * .82; L = min(L, (M * .49 - R * .82)); one(x, y, a + g.normal() * .55, L, .27, .56 + .3 * t + g.normal() * .08)
    for k in range(5):                                       # ivy
        x = M * (.14 + .18 * k) + g.normal() * 12; end = M * g.uniform(.55, .95); y = 6.; px = x; way = g.normal() * .2
        while y < end:
            nx = px + way * 26 + g.normal() * 5; way = way * .8 - (px - x) * .003 + g.normal() * .12; d.line([(px, M + y), (nx, M + y + 26)], fill=f(.42), width=max(3, int(9 * (1 - y / end)))); L = M * .085 * (1.15 - .6 * y / end)
            for q in (-1, 1): one(nx, M + y + g.uniform(0, 20), 1.57 + q * g.uniform(.5, 1.3), L * g.uniform(.8, 1.25), .34, .62 + .3 * g.random())
            px = nx; y += 26
    drop = [M * (.16 + .5 * abs(math.sin(x * .021 + 1) * math.sin(x * .0083)) + g.uniform(0, .16)) for x in range(0, M, 6)]
    for k in range(5200):                                    # moss: short strokes, thick on top, thinning into drips
        i = g.integers(4, len(drop) - 4); y = (g.random() ** 1.3) * drop[i] * min(1, i / 14, (len(drop) - i) / 14); x = M + i * 6 + g.normal() * 5; L = g.uniform(34, 84); w = g.uniform(5, 11); lean = g.normal() * 9; d.polygon([(x - w, M + y + 4), (x + w, M + y + 4), (x + lean, M + y + L)], fill=f(.92 - .42 * y / (M * .7) + g.normal() * .09, [(.96, 1, .9), (1.03, 1, .8)][k % 2]))
    a = np.asarray(im.resize((M, M), Image.LANCZOS)) / 255.; a = np.asarray(im.convert("RGBa").resize((M, M), Image.BOX).convert("RGBA")) / 255.; rgb_ = np.where(a[..., 3:] > .02, a[..., :3], np.array([.6, .68, .58])); return np.concatenate([rgb_, a[..., 3:]], -1)

def blades(g):
    """Four tufts of grass, roots at the top edge: bent blades of mixed height, some broken over, some with seeds."""
    M = N * 2; im = Image.new("RGBA", (M * 2, M * 2), (150, 172, 146, 0)); d = ImageDraw.Draw(im)
    for c in range(4):
        ox, oy = c % 2 * M, c // 2 * M; n = [34, 26, 40, 22][c]
        for k in range(n):
            t = k / n; h = M * (.93 - .55 * t) * g.uniform(.6, 1); x = M * (.5 + g.normal() * .13); lean = np.clip(g.normal() * .17 + (x / M - .5) * .75, -.42, .42) * M; w = M * g.uniform(.011, .021); bend = g.uniform(1.6, 2.8); s = np.linspace(0, 1, 13); drop = g.uniform(0, .22) if g.random() < .5 else 0
            X = np.clip(x + lean * s ** bend, M * .02, M * .98); Y = h * (s - drop * s ** 4); W = w * (1 - s) ** .7 * (1 + .5 * s) + 1; v = .5 + .42 * t + g.normal() * .05; q = [(1, 1, .84), (.92, 1, .92), (1.08, 1, .74)][g.integers(3)]
            for i in range(12):
                z = v * (.62 + .5 * s[i]); L = [(ox + X[i] - W[i], oy + Y[i]), (ox + X[i + 1] - W[i + 1], oy + Y[i + 1]), (ox + X[i + 1], oy + Y[i + 1]), (ox + X[i], oy + Y[i])]; R = [(ox + X[i], oy + Y[i]), (ox + X[i + 1], oy + Y[i + 1]), (ox + X[i + 1] + W[i + 1], oy + Y[i + 1]), (ox + X[i] + W[i], oy + Y[i])]
                for a, m in ((L, 1.1), (R, .84)): d.polygon(a, fill=tuple(int(np.clip(z * m * e, 0, 1) * 255) for e in q) + (255,))
            if k % 9 == 4:
                for j in range(9): i = 8 + j % 4; e = M * .012; a, b = ox + X[i] + g.normal() * e, oy + Y[i] + g.normal() * e; d.ellipse([a - e * .6, b - e, a + e * .6, b + e], fill=(214, 200, 150, 255))
    a = np.asarray(im.convert("RGBa").resize((M, M), Image.BOX).convert("RGBA")) / 255.; return np.concatenate([np.where(a[..., 3:] > .02, a[..., :3], np.array([.6, .68, .52])), a[..., 3:]], -1)

def write(out="out"):
    os.makedirs(out, exist_ok=True); sheet = Image.new("RGB", (N * 5, N * 4))
    for i, (name, (f, deep)) in enumerate(ALL.items()):
        C, h = f(np.random.default_rng(i + 3 - (name == "beam"))); C = np.clip(C * (.8 / C.mean()), 0, 1); h = gaussian_filter(h, .8, mode="wrap")
        gx, gy = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * deep, (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * deep; n = np.stack([-gx, gy, np.ones_like(h)], -1); n = n / np.linalg.norm(n, axis=-1, keepdims=True) * .5 + .5
        for tag, a in (("", C), ("_n", n)):
            with open(f"{out}/{name}{tag}.rgba", "wb") as o: o.write(np.uint32([N, N]).tobytes()); o.write(np.uint8(np.concatenate([a, np.ones((N, N, 1))], -1) * 255).tobytes())
        sheet.paste(Image.fromarray(np.uint8(C * 255)), (N * (i % 5), N * (i // 5))); sheet.paste(Image.fromarray(np.uint8(n * 255)), (N * (i % 5), N * (i // 5 + 2)))
    for name, c in (("card", cutouts(np.random.default_rng(5))), ("blade", blades(np.random.default_rng(6)))):
        with open(f"{out}/{name}.rgba", "wb") as o: o.write(np.uint32(c.shape[1::-1]).tobytes()); o.write(np.uint8(np.clip(c, 0, 1) * 255).tobytes())
    for name, v in (("rough", 242), ("damp", 178), ("worn", 212), ("wet", 120)):
        with open(f"{out}/{name}.rgba", "wb") as o: o.write(np.uint32([8, 8]).tobytes()); o.write(np.full((8, 8, 4), [v, v, v, 255], np.uint8).tobytes())
    return sheet
if __name__ == "__main__": write().save("/tmp/tex.png")
