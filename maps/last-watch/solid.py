"""Simple shapes with chipped, slanted edges, as painted triangles. No Blender needed.
A piece is {material: [(points 3x3, normals 3x3, colors 3x3), ...]}, kept as arrays."""
import math
import numpy as np
from scipy.spatial import ConvexHull

rng = np.random.default_rng(7)
def seed(n):
    global rng; rng = np.random.default_rng(n)
def rgb(h): return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)]) / 255
def unit(v): return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)

class Piece:
    def __init__(self): self.g, self.carved = {}, False
    def add(self, mat, P, C, N=None):
        """P: n x 3 x 3 points. C: one color, or n x 3 x 3."""
        P = np.asarray(P, float)
        if not len(P): return self
        if N is None: N = np.repeat(unit(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]))[:, None], 3, 1)
        C = np.broadcast_to(np.asarray(C, float), P.shape)
        self.g.setdefault(mat, []).append((P, N, C.copy())); return self
    def join(self, other, cf=None, scale=1):
        for m, L in other.g.items():
            for P, N, C in L:
                if cf is not None: R, t = cf; P, N = (P * scale) @ R.T + t, N @ R.T
                self.g.setdefault(m, []).append((P, N, C))
        return self
    def arrays(self):
        return {m: tuple(np.concatenate([l[i] for l in L]) for i in range(3)) for m, L in self.g.items()}

def turn(yaw=0, pitch=0, roll=0):
    a, b, c = np.radians([yaw, pitch, roll])
    Z = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
    X = np.array([[1, 0, 0], [0, math.cos(b), -math.sin(b)], [0, math.sin(b), math.cos(b)]])
    Y = np.array([[math.cos(c), 0, math.sin(c)], [0, 1, 0], [-math.sin(c), 0, math.cos(c)]])
    return Z @ X @ Y

def hull(pts):
    pts = np.asarray(pts); h = ConvexHull(pts, qhull_options="QJ"); T = pts[h.simplices]
    n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); bad = (n * h.equations[:, :3]).sum(1) < 0
    T[bad] = T[bad][:, ::-1]; return T[np.linalg.norm(n, axis=1) > 1e-6]

def paint(T, color, vary=.05, low=.72, top=None, topat=.72):
    """Face by face: small differences, darker toward the foot, another color on faces that look up."""
    c = np.repeat((np.asarray(color) * (1 + rng.uniform(-vary, vary, len(T)))[:, None])[:, None], 3, 1)
    n = unit(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]))
    if top is not None:
        up = n[:, 2] > topat; c[up] = (np.asarray(top) * (1 + rng.uniform(-vary, vary, up.sum()))[:, None])[:, None]
    z = T[..., 2]; lo, hi = z.min(), z.max(); k = np.clip((z - lo) / max(hi - lo, 1e-6) * 1.6, 0, 1)
    return np.clip(c * (low + (1 - low) * k)[..., None], 0, 1)

def boxpts(w, d, h, b=.12, j=.0):
    p = []
    for x in (-1, 1):
        for y in (-1, 1):
            for z in (-1, 1):
                o = np.array([x * w / 2, y * d / 2, z * h / 2]) + rng.uniform(-j, j, 3)
                p += [o - [x * b, 0, 0] - [0, y * b, 0], o - [x * b, 0, 0] - [0, 0, z * b], o - [0, y * b, 0] - [0, 0, z * b]]
    return np.array(p)

def box(P, mat, color, at, size, R=None, b=.12, j=.05, **k):
    pts = boxpts(*size, min(b, min(size) * .3), j)
    T = hull(pts if R is None else pts @ R.T) + np.asarray(at, float)
    P.add(mat, T, paint(T, color, **k))

def frame(a, b):
    d = unit(np.asarray(b, float) - a); s = np.cross(d, [0, 0, 1.] if abs(d[2]) < .95 else [1., 0, 0]); s = unit(s)
    return np.stack([s, np.cross(s, d), d], 1)     # columns: side, up, along

def beam(P, color, a, b, w, d=None, mat="wood", **k):
    a, b = np.asarray(a, float), np.asarray(b, float); color = np.asarray(color, float) * rng.uniform(.8, 1.1)
    if mat == "wood":                                        # three kinds of timber: old gray, wet dark, and brown
        u = rng.random(); gray = color.mean() * np.array([1.0, .98, .92]); color = color * .3 + gray * .78 if u < .36 else color * [.6, .6, .64] if u < .6 else color * .94
    box(P, mat, color, (a + b) / 2, (w, d or w, np.linalg.norm(b - a)), frame(a, b), b=.1, j=.07, low=.85, **k)

def tube(P, mat, color, path, radius, sides=8, rough=.1, cap=None, **k):
    """A trunk, root, log or rope along a line of points."""
    path = np.asarray(path, float); rad = np.broadcast_to(np.asarray(radius, float), len(path))
    phase = rng.uniform(.85 if rough else 1, 1.15 if rough else 1, sides); rings = []; side = None
    for i, p in enumerate(path):
        d = unit(path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)])
        if side is None: side = unit(np.cross(d, [0, 0, 1.] if abs(d[2]) < .9 else [1., 0, 0]))
        side = unit(side - d * (side @ d)); up = np.cross(d, side)
        a = np.arange(sides) / sides * 2 * np.pi
        r = rad[i] * phase * (1 + rng.uniform(-rough, rough, sides))
        rings.append(p + (np.cos(a) * r)[:, None] * side + (np.sin(a) * r)[:, None] * up)
    T = []
    for A, B in zip(rings, rings[1:]):
        for s in range(sides):
            t = (s + 1) % sides; T += [[A[s], A[t], B[t]], [A[s], B[t], B[s]]]
    T = np.array(T); mid = np.array([[c, c, d, c, d, d] for c, d in zip(path, path[1:]) for _ in range(sides)]).reshape(-1, 3, 3)
    P.add(mat, T, paint(T, color, **k), unit(T - mid) if mat in ("bark", "root") else None)       # round, not a stack of flat strips
    for ring, flip in ((rings[0], 1), (rings[-1], 0)):
        c = ring.mean(0); E = np.array([[ring[s], ring[(s + 1) % sides], c][::-1 if flip else 1] for s in range(sides)])
        P.add(mat if cap is None else cap[0], E, paint(E, color if cap is None else cap[1], low=1))

def rock(P, mat, color, at, size, n=16, chip=.07, R=None, **k):
    """A block with big flat faces and slanted edges."""
    v = rng.normal(size=(n, 3)); v = unit(v) * rng.uniform(.82, 1, n)[:, None]
    v = np.sign(v) * abs(v) ** .62; v /= abs(v).max(0)           # squarer than a ball
    F = hull(v); c = F.mean(1); pts = []
    for f, m in zip(F, c): pts += [p + (m - p) * chip * 2.2 for p in f]
    T = hull(np.array(pts)) * np.asarray(size) / 2
    if R is not None: T = T @ R.T
    T = T + np.asarray(at, float); P.add(mat, T, paint(T, color, **k))

def ico(level):
    p = (1 + 5 ** .5) / 2
    V = [(-1, p, 0), (1, p, 0), (-1, -p, 0), (1, -p, 0), (0, -1, p), (0, 1, p), (0, -1, -p), (0, 1, -p), (p, 0, -1), (p, 0, 1), (-p, 0, -1), (-p, 0, 1)]
    F = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]
    T = unit(np.array(V, float))[np.array(F)]
    for _ in range(level):
        a, b, c = T[:, 0], T[:, 1], T[:, 2]; ab, bc, ca = unit(a + b), unit(b + c), unit(c + a)
        T = np.concatenate([np.stack(x, 1) for x in ((a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca))])
    return T

CELL = {"spray": (0, 0), "sprig": (.5, 0), "strand": (0, .5), "fringe": (.5, .5)}      # where each cut-out sits in out/card.rgba
CELL |= {f"blades{i}": (i % 2 * .5, i // 2 * .5) for i in range(4)}                         # and in out/blade.rgba
def card(P, cell, corner, right, down, colors, N):
    """A flat cut-out with see-through edges. corner: its top left. colors: top and bottom. Seen from both sides."""
    u, v = CELL[cell]; e = .004; q = [corner, corner + down, corner + down + right, corner + right]; w = [(u + e, v + e), (u + e, v + .5 - e), (u + .5 - e, v + .5 - e), (u + .5 - e, v + e)]; c = [np.clip(np.r_[k, z], 0, 1) for k, z in zip((colors[0], colors[1], colors[1], colors[0]), w)]
    P.g.setdefault("blade" if cell[:5] == "blade" else "card", []).append((np.array([[q[i] for i in t] for t in ((0, 1, 2), (0, 2, 3))]), np.broadcast_to(np.asarray(N, float), (2, 3, 3)).copy(), np.array([[c[i] for i in t] for t in ((0, 1, 2), (0, 2, 3))])))

def leaves(P, colors, at, size, shards=70, leaf=1.5, level=2, mat="leaf"):
    """A leaf cloud: a lumpy flat-bottomed body with loose leaves standing off it.
    Shaded as one round shape, bright on top, dark below."""
    at, size, (dark, mid, lit) = np.asarray(at, float), np.asarray(size, float) / 2, [np.asarray(c) for c in colors]
    T = ico(min(level, 1)); w = rng.uniform(1.4, 3, (4, 3)); ph = rng.uniform(0, 6, 4)
    def lump(v): return 1 + .13 * sum(np.sin(v @ w[i] * 1.7 + ph[i]) for i in range(4)) / 1.6
    V = T * lump(T)[..., None]; V[..., 2] = np.where(V[..., 2] < 0, V[..., 2] * .55, V[..., 2])
    def tone(v, n):
        k = np.clip(n[..., 2] * .55 + v[..., 2] * .35 + .35, 0, 1)[..., None]
        return np.where(k < .5, dark + (mid - dark) * k * 2, mid + (lit - mid) * (k - .5) * 2)
    f = np.repeat(unit(np.cross(V[:, 1] - V[:, 0], V[:, 2] - V[:, 0]))[:, None], 3, 1); N = unit(f * .6 + T * .4)
    if size.min() < 1.65: P.add(mat, V * size * .44 + at, tone(V, N) * .6 * (1 + rng.uniform(-.16, .12, len(V)))[:, None, None], N)
    d = unit(rng.normal(size=(shards, 3)) * [1, 1, .8] + [0, 0, .05]); base = d * lump(d)[:, None]; base[:, 2] = np.where(base[:, 2] < 0, base[:, 2] * .55, base[:, 2])
    big = max(leaf * 3.1, size.min() * .5)
    for v, n in list(zip(base, d))[:max(4, int(shards * .8))]:
        n = unit(n * [1, 1, .8] + rng.normal(size=3) * .28); x = unit(np.cross(n, rng.normal(size=3))); y = np.cross(n, x); L = big * rng.uniform(.7, 1.25); c = v * size * .98 + at + n * L * .06; k = tone(v, n) * (rng.uniform(.86, 1.18) if size.min() < 1.65 else rng.uniform(.6, 1.45))
        card(P, "spray" if rng.random() < .6 else "sprig", c - x * L / 2 - y * L / 2, x * L, y * L, (k, k), unit(n * [.8, .8, .6] - [0, 0, .25]))
    if size.min() >= 1.65:                                      # a treetop has no body: from below it would show as a smooth ball. Many tilted sprays fill it
        for v in unit(rng.normal(size=(10, 3)) * [1, 1, .6] - [0, 0, .35]) * rng.uniform(.25, .8, (10, 1)):
            n = unit(rng.normal(size=3) * .5 + [0, 0, -.8]); x = unit(np.cross(n, rng.normal(size=3))); y = np.cross(n, x); L = size[:2].mean() * rng.uniform(.75, 1.15); k = tone(v * 1.2, unit(v)) * rng.uniform(.45, 1.5)
            card(P, "spray" if rng.random() < .6 else "sprig", at + v * size - x * L / 2 - y * L / 2, x * L, y * L, (k, k * .8), n)
        return
    for tilt in range(3):                                    # leafy outlines round the body of a bush, from the sides and from below
        w = size * rng.uniform(1.0, 1.25, 3); a = rng.uniform(0, 3.14) if tilt else rng.uniform(0, 6.28); ca, sa = np.cos(a), np.sin(a)
        if tilt == 0: x, y, c, n, k = np.array([ca, sa, 0]) * w[0] * 2, np.array([-sa, ca, 0]) * w[1] * 2, at - [0, 0, size[2] * .3], [0, 0, -1.], dark * .5 + mid * .4
        else: a = a / 2 + tilt * 1.57; x, y, c, n, k = np.array([np.cos(a), np.sin(a), 0]) * w[0] * 2, np.array([0, 0, -1.]) * w[2] * 1.7, at + [0, 0, size[2] * .15], [-np.sin(a), np.cos(a), .2], mid * .85
        card(P, "spray", c - x / 2 - y / 2, x, y, (k * 1.15, k * .7), unit(np.array(n, float)))
