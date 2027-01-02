"""The Last Watch: a fight floor for the Corrupted Forest, "Timber towers" layout.

Story: six stone wardens, each as tall as 15 players, watch the forest's oldest square.
Rangers raised four watchtowers at their feet to burn the blight back. Then the blight's
tree broke the ring and one warden fell. Three towers are down, the lamps go out one by one, and
only the last tower still has its fire. Under that fire is the way on.

`python3 build.py` writes out/scene.json and out/*.tri for studio.luau.
Enemies are never part of the map: only their arrival points are exported."""
import json, math, os, re, sys
import numpy as np
from scipy.interpolate import CubicSpline
from scipy.spatial import Delaunay, Voronoi
import layout as L, solid as S
from wear import faces, green, wear
import paint, sculpt as SC, bake as BK, rocks as RK
from solid import Piece, rgb, box, beam, tube, rock, leaves, turn, unit

PAVE, MASON, CLIFF = rgb("BDB8A4"), rgb("B9BCAF"), rgb("757F78")
MOSS, GRASS, EARTH = rgb("587F55"), rgb("456E58"), rgb("6C5D4C")
WOOD, DARKWOOD, PLANK, ENDS = rgb("806350"), rgb("5A473C"), rgb("98795A"), rgb("8A6E50")
IRON, CLOTH, DYE, ROPE = rgb("49515B"), rgb("E3D6B0"), rgb("35705E"), rgb("BFA373")
GREEN = [rgb("17393F"), rgb("2F6A5C"), rgb("69A070")]
PLUM = [rgb("3D2A48"), rgb("7C4066"), rgb("C27A86")]   # only the blight tree wears this
BARK, SICK = rgb("5B4A48"), rgb("4F3E52")
ACID, FIRE, WATER = rgb("7FD62E"), rgb("FFA23A"), rgb("3FA7B8")
KIT, PUT, fires = {}, [], []

def kit(name, solid=True):
    def go(f): KIT[name] = (f, solid); return f
    return go
def put(name, x, y, z=None, yaw=0, scale=1., sink=0., solid=None):
    name = {"grass_a": "sward_b", "grass_b": "sward_a", "grass_c": "sward_c", "grass_dead": "sward_dead", "litter": "drift_a"}.get(name, name)      # one kind of grass everywhere
    if name in ("fern", "sward_b", "bush", "bush_plum") and math.hypot(x - L.OIL[0], y - L.OIL[1]) < 21: name = "sward_c"      # the oil is a weapon: nothing tall hides it
    z = float(L.height(x, y)) if z is None else z
    PUT.append(dict(piece=name, at=(x, y, z - sink * scale), yaw=yaw, scale=scale, tint=float(r(.5, .66)) if re.match("tree_c|giant", name) else float(r(.64, .84)) if re.match("tree|pine", name) else float(r(.8, 1)) if re.match("grass|bush|warden|cliff", name) else 1, solid=KIT[name][1] if solid is None else solid))
r = lambda a, b: S.rng.uniform(a, b)
ASH, ROT = rgb("5D5560"), rgb("5E9A26")                  # dead ground, and the acid that runs in the sick roots. Green light is only ever acid
TRAILS = (46, 4, 50, -60), (70, 0, 82, -78), (40, 34, 12, 88), (62, 46, 34, 98), (44, -6, 19, -86), (38, -14, -48, -44), (28, 58, -48, 60)      # where its roots run: camp, arrival, lookout, wreck, gate
def blight(x, y):
    """How far the blight has come: 1 at the tree, 0 where the forest still lives."""
    far = np.full(np.broadcast(x, y).shape, 99.)
    for ax, ay, bx, by in TRAILS: t = np.clip(((x - ax) * (bx - ax) + (y - ay) * (by - ay)) / ((bx - ax) ** 2 + (by - ay) ** 2), 0, 1); far = np.minimum(far, np.hypot(x - ax - (bx - ax) * t, y - ay - (by - ay) * t))
    return np.clip(np.maximum(1.25 - np.hypot(x - 84, y - 28) / 74, .8 - far / 11) + .16 * np.sin(x * .17 + 2 * np.sin(y * .11)) + .1 * np.sin(y * .31), 0, 1)

def foot_dark(x, y):
    """Light does not reach the ground right beside a wall or a stone: 1 in the open, .5 at its foot."""
    x, y = np.asarray(x, float), np.asarray(y, float); d = np.full(np.broadcast(x, y).shape, 99.)
    for n, (a, b, w, l, h, t) in L.BOXES.items():
        if n == "deck_ramp": continue
        c, s = math.cos(math.radians(t)), math.sin(math.radians(t)); u, v = (x - a) * c + (y - b) * s, (y - b) * c - (x - a) * s; d = np.minimum(d, np.hypot(np.maximum(abs(u) - w / 2, 0), np.maximum(abs(v) - l / 2, 0)))
    return 1 - .52 * np.exp(-(d / 2.6) ** 1.3)
def clump(x, y):
    """Plants grow in groups with bare ground between them: 0 bare, 1 thick."""
    return float(np.clip(.5 + .55 * math.sin(x * .23 + 1.9 * math.sin(y * .17)) * math.cos(y * .27 + 1.5 * math.sin(x * .13)) + .3 * math.sin(x * .71 + y * .47), 0, 1))
def wild(x, y):
    """Where the paving has given way to plants: 0 kept, 1 overgrown. In patches, not everywhere."""
    x, y = np.asarray(x, float), np.asarray(y, float); return np.clip(.5 + .3 * np.sin(x * .19 + 1.7 * np.sin(y * .13 + 1)) + .26 * np.cos(y * .23 + 1.3 * np.sin(x * .17)) + .16 * np.sin(x * .61 + y * .53), 0, 1)
def ivy(P, mats, clusters, each, size, rng, low=-1e9, high=1e9, cols=None):
    """Ivy that climbs steep stone in a few thick curtains and leaves the rest bare. size: one card, in the piece's own studs."""
    L_ = [q for m in P.g if m in mats or m.startswith("baked") for q in P.g[m]]
    if not L_: return
    T, N = np.concatenate([q[0] for q in L_]), np.concatenate([q[1] for q in L_]).mean(1); at = T.mean(1); A = np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1); ok = (np.abs(N[:, 2]) < .62) & (at[:, 2] > low) & (at[:, 2] < high) & (A > 0); at, N, A = at[ok], unit(N[ok]), A[ok]
    if not len(at): return
    cols = GREEN if cols is None else cols
    for _ in range(clusters):
        c = at[rng.choice(len(at), p=A / A.sum())]; o = N[np.argmin(np.linalg.norm(at - c, axis=1))]; d = at - c; near = (np.linalg.norm(d * [1, 1, .3], axis=1) < size * rng.uniform(.75, 1.3)) & (N @ o > .1); i = np.where(near)[0]
        if not len(i): continue
        for j in rng.choice(i, each, p=A[i] / A[i].sum()):
            n = N[j]; x = unit(np.cross([0, 0, 1.], n)); fall = unit(np.cross(x, n)); fall = fall if fall[2] < 0 else -fall; x = unit(x + fall * rng.normal() * .22); long = rng.random() < .18; w, h = (size * rng.uniform(.9, 1.3), size * rng.uniform(1, 1.7)) if long else (size * rng.uniform(.6, 1.05),) * 2
            t = (cols[1] * [1.5, 1.02, .68]) * rng.uniform(.8, 1.3) + cols[2] * rng.uniform(.05, .4); S.card(P, "strand" if long else ["spray", "sprig"][rng.integers(2)], at[j] + n * size * rng.uniform(.06, .16) - x * w / 2 - fall * h * .4, x * w, fall * h + n * size * .1, (t * 1.12, t * .72), unit(n + [0, 0, .4]))

# ---------------------------------------------------------------- pieces
def masonry(P, w, h, d, x0=0, gap=None, ruin=0., course=2.3, at=(0, 0, 0), R=None, color=MASON):
    """A wall of single stones along x. gap(x, z) leaves openings out. ruin breaks the top."""
    Q = Piece(); z, row = 0, 0
    while z < h - .3:
        ch = min(course * r(.9, 1.1), h - z); x = -w / 2 - (row % 2) * 1.3
        while x < w / 2:
            bw = r(2.4, 4.4); a, b = max(x, -w / 2), min(x + bw, w / 2); x += bw
            if b - a < .7: continue
            m = (a + b) / 2
            if gap and gap(m, z + ch / 2, (b - a) / 2): continue
            if ruin and z + ch > h * (1 - ruin * (.35 + .65 * abs(math.sin(m * .45 + w)))): continue
            box(Q, "stone", color * r(.86, 1.08), (m + x0, r(-.12, .12), z + ch / 2), (b - a - .1, d + r(-.2, .25), ch - .1), turn(r(-1.5, 1.5)), b=.2, j=.09, low=.86, top=MOSS if z > h * .35 and r(0, 1) < .4 else None)
        z += ch; row += 1
    P.join(Q, (turn() if R is None else R, np.array(at, float)))

def planks(P, w, d, at, R=None, broken=.0, color=PLANK, across=False):
    n = int(d / 1.15); Q = Piece()
    for i in range(n):
        if r(0, 1) < broken: continue
        k = r(.55, .9) if r(0, 1) < broken * 1.5 else 1; y = -d / 2 + (i + .5) * d / n
        box(Q, "planks", color * r(.8, 1.1), ((1 - k) * w / 2 * S.rng.choice([-1, 1]), y, r(-.05, .05)), (w * k + r(-.3, .3), d / n - .1, .42), turn(r(-1, 1)), b=.08, j=.05, low=1)
    P.join(Q, (turn() if R is None else R, np.array(at, float)))

def rail(P, a, b, z, h=2.8, broken=0., rope=False):
    a, b = np.array([*a, z], float), np.array([*b, z], float); n = max(2, round(np.linalg.norm(b - a) / 3))
    for i in range(n + 1):
        p = a + (b - a) * i / n; beam(P, WOOD * r(.85, 1.05), p - [0, 0, 1.3 if rope else 0], p + [r(-.1, .1), r(-.1, .1), h * (1 if r(0, 1) > broken else .5)], .5)
        if rope:
            for k in (.86,): t = np.linspace(0, 6.283 * 4, 49); tube(P, "cloth", ROPE * r(.7, .95), [p + [math.cos(v) * .35, math.sin(v) * .35, h * k - .17 + .34 * j / 48 + .05 * math.sin(v + i)] for j, v in enumerate(t)], .05, 6, 0)
        if i < n and r(0, 1) > broken:
            q = a + (b - a) * (i + 1) / n
            for k in (.92, .5): beam(P, WOOD * r(.85, 1.05), p + [0, 0, h * k], q + [0, 0, h * k + r(-.15, .15)], .32)

def lattice(P, wide0, wide1, z0, z1, floors=3, brace=True, skip=0.):
    """Four leaning legs, ring beams and crosses."""
    c = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    def at(i, z): k = (z - z0) / (z1 - z0); return np.array([c[i][0] * (wide0[0] * (1 - k) + wide1[0] * k) / 2, c[i][1] * (wide0[1] * (1 - k) + wide1[1] * k) / 2, z])
    for i in range(4): beam(P, WOOD * r(.85, 1), at(i, z0), at(i, z1), 1.35)
    for f in range(floors + 1):
        z = z0 + (z1 - z0) * f / floors
        for i in range(4):
            j = (i + 1) % 4; a, b = at(i, z), at(j, z); o = unit(b - a) * .9
            if f: beam(P, WOOD * r(.85, 1.05), a - o, b + o, .85)
            if brace and f < floors and r(0, 1) >= skip:
                z2 = z0 + (z1 - z0) * (f + 1) / floors
                beam(P, DARKWOOD * r(.9, 1.1), a, at(j, z2), .55); beam(P, DARKWOOD * r(.9, 1.1), b, at(i, z2), .5)
                box(P, "metal", IRON, (a + b + at(i, z2) + at(j, z2)) / 4, (1, 1, 1), S.frame(a, b), b=.2)

def roof(P, w, d, z, h, color=DYE * .3 + DARKWOOD * .62, broken=0., over=1.8, rows=7, wide_=1.6, hole=False):
    """Four sides of overlapping shingles under a finial."""
    top = np.array([0, 0, z + h])
    for i in range(4):
        R = turn(90 * i); a, b = (w, d) if i % 2 == 0 else (d, w)
        lo = np.array([0, -b / 2 - over, z - .6]); slope = top - lo; ln = np.linalg.norm(slope); tilt = math.degrees(math.atan2(slope[2], slope[1]))
        for k in range(rows):
            t = (k + .5) / rows; wide = (a + 2 * over) * (1 - t) + .6; n = max(1, round(wide / wide_)); c = lo + slope * t
            for m in range(n):
                if r(0, 1) < broken or (hole and i in (0, 3) and .25 < t < .62 and abs(m - n / 2 + 1) < 1.8): continue
                mossy = broken and r(0, 1) < .16
                p = c + [(m + .5 - n / 2) * wide / n, 0, .25 + r(-.06, .1)]
                box(P, "planks", MOSS * r(.5, .8) if mossy else color * r(.62, 1.2), R @ p, (wide / n * r(.78, 1.04), ln / rows * r(1.25, 1.6), .17), R @ turn(r(-4, 4), tilt - 4 + r(-2, 2)), b=.05, j=.06, low=.85)
        foot_ = R @ np.array([-a / 2 - over, -b / 2 - over, z - .7]); beam(P, DARKWOOD, foot_ + (top - foot_) * .16, top, .6)
        for k in (-.5, 0, .5): beam(P, WOOD * .9, R @ np.array([k * a, -b / 2 - over * .6, z - .75]), top + R @ np.array([k * .8, 0, -.7]), .35)
        for k in (.3, .62): beam(P, WOOD * .8, R @ np.array([-a / 2 * (1 - k) - .5, (-b / 2 - over) * (1 - k), z - .5 + (h + .4) * k]), R @ np.array([a / 2 * (1 - k) + .5, (-b / 2 - over) * (1 - k), z - .5 + (h + .4) * k]), .3)
    beam(P, IRON, top, top + [0, 0, 2.6], .4, mat="metal")

def banner(P, at, yaw, w=3.6, h=11, color=DYE):
    R = turn(yaw); at = np.array(at, float); n = 9; T = []; C = []; S0 = np.linspace(-1, 1, 15); torn = S.rng.uniform(0, 1.5, 15)
    f = lambda i, k: at + R @ np.array([S0[k] * w / 2 * (1 - .012 * i), math.sin(i * .9) * .3 - .1 * i + .045 * i * math.sin(S0[k] * 8 + .25 * i) * abs(S0[k]) ** .5 * (.5 + abs(S0[k])), -h * i / n + (1.4 * abs(S0[k]) + torn[k] * .8 if i == n else 0)])
    for i in range(n):
        for k in range(14):
            c = (CLOTH if k in (0, 1, 12, 13) else color * 1.5) * (1 + .16 * math.cos((S0[k] + .07) * 8 + .25 * i) * min(1, i / 3)) * (1 - .035 * i); a, b, e, d = f(i, k), f(i, k + 1), f(i + 1, k + 1), f(i + 1, k)
            for q in ((a, d, e), (a, e, b), (a, e, d), (a, b, e)): T.append(q); C.append([c] * 3)
    P.add("cloth", np.array(T), np.array(C))
    beam(P, DARKWOOD, at + R @ np.array([-w / 2 - .6, 0, .1]), at + R @ np.array([w / 2 + .6, 0, .1]), .4)
    o = R @ np.array([0, -.75, 0])                          # the rangers' mark: a flame over a line
    edge = [(0, -7), (-.75, -6.6), (-1.15, -5.7), (-.95, -4.7), (-.6, -5.1), (-.35, -3.9), (.25, -2.6), (.3, -3.8), (.65, -4.4), (.8, -4.9), (1.15, -5.6), (.8, -6.6)]
    for a, b in zip(edge, edge[1:] + edge[:1]):
        q = np.array([at + o + R @ np.array([x * 1.3, -.05, z * 1.12 + .6]) for x, z in ((0, -5.7), a, b)]); back = q[::-1] + R @ np.array([0, .06, 0]); P.add("cloth", np.array([q, back]), np.array([[CLOTH] * 3] * 2))

def flame(P, at, s, w=None):
    """Tongues in rings, tall and pale in the middle. s: height, w: half width."""
    w = w or s * .45; at = np.asarray(at, float); fires.append((P, at, s))
    for ring, n, k, tall, c in ((1, 9, .7, .34, rgb("FF7A24")), (2, 7, .45, .6, rgb("FF9A3A")), (3, 4, .2, .85, rgb("FFD070"))):
        for i in range(n):
            a = i / n * 6.283 + ring; p = at + [math.cos(a) * w * k, math.sin(a) * w * k, 0]; h = s * tall * r(.75, 1.2) * (.45 if s > 1.5 else 1); b = w * .3; q = [math.cos(a) * w * r(-.1, .12), math.sin(a) * w * r(-.1, .12)]
            T = S.hull(np.array([p + [math.cos(t) * b, math.sin(t) * b, 0] for t in (0, 1.6, 3.1, 4.7)] + [p + [math.cos(t) * b * .95 - q[0], math.sin(t) * b * .95 - q[1], h * .4] for t in (.8, 2.9, 5)] + [p + [q[0], q[1], h]])); P.add("fire", T, c * [1, r(.88, 1.1), 1])

def basket(P, z, s=1.):
    for i in range(10):
        a = i / 10 * 6.28; d = np.array([math.cos(a), math.sin(a), 0]); q = [d * 1.3 * s + [0, 0, z], d * 2.3 * s + [0, 0, z + 1.4 * s], d * 2.6 * s + [0, 0, z + 3 * s]]
        beam(P, IRON, q[0], q[1], .28 * s, mat="metal"); beam(P, IRON, q[1], q[2], .28 * s, mat="metal")
    for k, zz in ((1.3, 0), (2.35, 1.5), (2.6, 2.8)): tube(P, "metal", IRON, [np.array([math.cos(a), math.sin(a), 0]) * k * s + [0, 0, z + zz * s] for a in np.linspace(0, 6.284, 13)], .2 * s, 5, 0)

@kit("exit_tower")
def _(P):
    way = lambda x, z, half: abs(x) < 5.2 + half * .8 and z < 11.5 - (abs(x) / 5.2) ** 2 * 2.5
    masonry(P, 30, 17, 4, gap=way, at=(0, -7, 0), course=2.5)
    for s in (-1, 1):
        masonry(P, 16, 17, 4, at=(s * 13, 1, 0), R=turn(90), course=2.5)
        for z in np.arange(0, 21, 3): box(P, "stone", MASON * r(.9, 1.08), (s * 14.3, -8.2, z + 1.5), (5 - z * .06, 5 - z * .06, 2.9), turn(r(-2, 2)), b=.3, j=.12, top=MOSS)
        box(P, "stone", PAVE, (s * 14.3, -8.2, 21.7), (5.4, 5.4, 1), b=.3)
    for i in range(9): a = math.pi * (i + .5) / 9; box(P, "stone", MASON * .62, (math.cos(a) * 4.9, 6, 9.4 + math.sin(a) * 4.2), (1.7, 1.5, 1.7), turn(0, 0, 90 - math.degrees(a) + 90), b=.2, j=.06, low=1)
    for s in (-1, 1): box(P, "stone", MASON * .6, (s * 4.9, 6, 7.4), (1.7, 1.6, 4), b=.2, low=1)
    n = 11                                                   # the arch, stone by stone
    for i in range(n):
        a = math.pi * (i + .5) / n; box(P, "stone", PAVE * r(.93, 1.05), (math.cos(a) * 6.3, -8.6, 5.6 + math.sin(a) * 6.6), (2.3, 2.6, 2.1), turn(0, 0, 90 - math.degrees(a) + 90), b=.22, j=.06, low=.95)
    for s in (-1, 1):
        for z in (0, 2.8): box(P, "stone", PAVE, (s * 6.4, -8.6, z + 1.35), (2.6, 2.8, 2.7), b=.25, low=.9)
    box(P, "stone", MASON, (0, 0, 17.4), (31.5, 19, 1.4), b=.4, top=MOSS)
    for i in range(9): box(P, "stone", PAVE * r(.92, 1.05), (0, -5 + i * 1.5, i * .8), (10.4, 1.7, .9), b=.12, low=.95)     # stairs up into the light
    for s in (-1, 1): masonry(P, 15, 15, 1.4, at=(s * 6.1, 1.2, 0), R=turn(90), color=MASON * .85)
    box(P, "stone", rgb("D9A56C"), (0, 1.5, 14.2), (13, 15, 1.4), low=1); box(P, "stone", rgb("D9A56C"), (0, 7.2, 12.4), (13, 1, 3), low=1)
    hot, mid, dim = rgb("FFE9BC"), rgb("F0A452"), rgb("7A4426")                                      # a far arch of light, brightest low down, with bars of the inner gate before it
    arch = lambda k: [np.array([x * k, 8.6, 6.6 + (z - 6.6) * k]) for x, z in [(-5.2, 0)] + [(-math.cos(t) * 5.2, 7 + math.sin(t) * 5) for t in np.linspace(0, 3.1416, 13)] + [(5.2, 0)]]
    A = [[v + [0, 7.4, .2] for v in arch(k)] for k in (.001, .4, .76, 1.08)]
    for s in (-1, 1): masonry(P, 7.6, 19, 1.4, at=(s * 6.1, 12.4, 0), R=turn(90), color=MASON * .85)
    box(P, "stone", rgb("D9A56C"), (0, 12.4, 16.6), (13, 8, 1.4), low=1)
    box(P, "stone", rgb("D9A56C"), (0, 17.3, 9), (14, 1.2, 18), low=1)
    for i in range(9, 14): box(P, "stone", PAVE * r(.92, 1.05), (0, -5 + i * 1.5, 6.4), (10.4, 1.7, .9), b=.12, low=.95)
    for u, v, c0, c1 in zip(A, A[1:], (hot, hot, mid), (hot, mid, dim)):
        for i in range(len(u)): j = (i + 1) % len(u); P.add("glow", np.array([[u[i], v[i], v[j]], [u[i], v[j], u[j]], [u[i], v[j], v[i]], [u[i], u[j], v[j]]]), np.array([[c0, c1, c1], [c0, c1, c0], [c0, c1, c1], [c0, c0, c1]]))
    lattice(P, (24, 14), (15, 11), 18, 52, 3); planks(P, 19, 12, (0, 0, 29.6), color=PLANK * .85); planks(P, 23, 17, (0, 0, 52.6))
    for a, b in (((-11, -8), (11, -8)), ((-11, 8), (11, 8)), ((-11, -8), (-11, 8)), ((11, -8), (11, 8))): rail(P, a, b, 52.8, 3)
    for x in (-1, 1):
        for y in (-1, 1): beam(P, WOOD, (x * 8.5, y * 6, 52), (x * 8, y * 5.6, 65), 1); beam(P, DARKWOOD, (x * 8.5, y * 6, 60), (x * 5, y * 6, 64.6), .6)
    roof(P, 17, 13, 65, 9); basket(P, 53.2, 1.5); flame(P, (0, 0, 56), 3.6)
    for z in np.arange(18, 52, 1.5): beam(P, ENDS * .8, (7, -8.6 + (z - 18) * .05, z), (9.6, -8.6 + (z - 18) * .05, z), .3)
    for x in (7, 9.6): beam(P, WOOD, (x, -8.6, 17.5), (x, -6.9, 53), .4)
    banner(P, (-9.7, -9.6, 16.2), 0); banner(P, (9.7, -9.6, 16.2), 5)
    for k in range(9): rock(P, "stone", MASON * r(.8, 1.05), (r(11, 17), r(-13, -9.5), r(0, .9)), (r(1.2, 2.8), r(1.2, 2.4), r(1, 2)), 12, .08, turn(r(0, 90), r(-15, 15)), top=MOSS)
    for x0, x1, top_, w0 in ((17.4, 12.2, 23.5, 1.1), (15.5, 8.8, 18.6, .8), (18.2, 16.4, 20, .7), (-17, -13.5, 22.6, .8)):       # roots of the blight, up and over
        q = np.linspace(0, 1, 11); path = [(x0 + (x1 - x0) * v + .7 * math.sin(v * 7 + x0), -10.9 - .3 * math.sin(v * 5) + (2.6 if v > .93 else 0), -1 + (top_ + 1) * v) for v in q]; tube(P, "bark", SICK * 1.3, path, w0 * (1 - .75 * q), 7, .12)
        for v in (3, 5, 7): b = np.array(path[v]); g_ = r(-1, 1); tube(P, "bark", SICK * 1.2, [b, b + [g_ * 1.5, -.1, 1.3], b + [g_ * 3, 0, 1.9], b + [g_ * 4.2, .1, 3.2]], [w0 * .45, w0 * .33, w0 * .2, .04], 5, .1)
        tube(P, "glow", ROT * .7, [np.array(path[3]) - [0, w0 * .66, 0], np.array(path[4]) - [0, w0 * .6, 0]], [.12, .04], 4, 0)
    for s in (-1, 1): tube(P, "metal", IRON, [(s * 7.8, -10, 9), (s * 7.8, -11.4, 9.4), (s * 7.8, -11.4, 8.4)], .18, 5, 0); lantern(P, (s * 7.8, -11.4, 6.6), True)

def lantern(P, at, lit):
    x, y, z = at
    if lit: P.add("glass", S.hull(S.boxpts(.98, .98, 1.4, .1)) + [x, y, z + .8], rgb("FFB45A")); flame(P, (x, y, z + .25), .85, .3)
    for a in (-1, 1):
        for b in (-1, 1): beam(P, IRON, (x + a * .55, y + b * .55, z), (x + a * .55, y + b * .55, z + 1.65), .16, mat="metal")
    box(P, "metal", IRON, (x, y, z), (1.5, 1.5, .25), b=.05); box(P, "metal", IRON, (x, y, z + 1.75), (1.6, 1.6, .3), b=.05); box(P, "metal", IRON, (x, y, z + 2), (.8, .8, .4), b=.1)

@kit("deck_tower")
def _(P):
    lattice(P, (13, 13), (12, 12), -.6, 12.4, 1); planks(P, 14.6, 14.6, (0, 0, 12.7), broken=.03)
    rail(P, (-7, -7), (7, -7), 12.9, broken=.15, rope=True); rail(P, (-7, 7), (7, 7), 12.9, broken=.35, rope=True); rail(P, (-7, -7), (-7, 7), 12.9, broken=.1, rope=True); rail(P, (7, 3.6), (7, 7), 12.9, rope=True); rail(P, (7, -7), (7, -2.6), 12.9, rope=True)
    for x, y, h in ((-6, -6, 25), (6, -6, 24), (-6, 6, 25)): beam(P, WOOD, (x, y, 12), (x * .95, y * .95, h), 1.05)
    beam(P, WOOD, (-7.4, -6, 24.4), (7.4, -6, 23.6), .8); beam(P, WOOD, (-6, -7.4, 24.4), (-6, 7.4, 24.6), .8)
    for i in range(6):                                       # half of the roof is left
        for k in range(4 if i < 4 else 2): box(P, "planks", DYE * .8 * r(.8, 1.15), (-6.6 + i * 1.95, -6.6 + k * 2.3, 25 + k * 1.05), (1.85, 2.9, .34), turn(r(-3, 3), 24), b=.1, low=1)
    banner(P, (-3.2, -7.6, 12.2), 0, 3.4, 8.6)
    for x, y in ((-3, -3), (-.4, -3.8), (-2.2, -.9)): P.join(piece("barrel"), (turn(r(0, 90)), np.array([x, y, 0])))
    P.join(piece("crate"), (turn(20), np.array([3, 3, 0]))); P.join(piece("crate"), (turn(20), np.array([-4, 4, 12.9])), .8)

@kit("deck_ramp")
def _(P):
    a, b = np.array([8.2, 0, -.2]), np.array([-8.2, 0, 12.8]); R = turn(0, 0, math.degrees(math.atan2(13, 16.4)))
    for s in (-1, 1): beam(P, WOOD, a + [0, s * 2.1, -.5], b + [0, s * 2.1, -.5], .8)
    planks(P, 5, 20.8, (0, 0, 6.35), R @ turn(90), broken=.02)
    for t in np.linspace(.04, .96, 10): p = a + (b - a) * t; beam(P, ENDS * .8, p + [0, -2.4, .35], p + [0, 2.4, .35], .32)
    for t in (.45, .75):
        p = a + (b - a) * t
        for s in (-1, 1): beam(P, DARKWOOD, p + [0, s * 2.1, -.5], (p[0], s * 2.6, -.6), .7)
        beam(P, DARKWOOD, p + [0, -2.1, -.8], (p[0], 2.6, 0), .45)

@kit("fallen_tower")
def _(P):
    M = np.array([[0, 0, 1.], [0, 1, 0], [-1, 0, 0]])
    def snapped(Q, w, d, z, way):
        for x in (-1, 1):
            for y in (-1, 1):
                for _ in range(2): p = np.array([x * w / 2 + r(-.4, .4), y * d / 2 + r(-.4, .4), z]); beam(Q, ENDS * r(.8, 1), p, p + [r(-.3, .3), r(-.3, .3), way * r(1, 3.4)], r(.25, .5))
    Q = Piece(); lattice(Q, (10, 9), (9.2, 8.4), 0, 21, 2, skip=.32); snapped(Q, 9.2, 8.4, 21, 1); snapped(Q, 10, 9, 0, -1); P.join(Q, (turn(3, 0, -4) @ M @ turn(8), np.array([-19, .5, 4.3])))
    Q = Piece(); lattice(Q, (9, 8.2), (8.2, 7.6), 0, 14, 1, skip=.5); snapped(Q, 9, 8.2, 0, -1); snapped(Q, 8.2, 7.6, 14, 1); P.join(Q, (turn(-13, 0, 11) @ M @ turn(-9), np.array([4.6, 1.4, 4.6])))
    Q = Piece(); lattice(Q, (8.4, 7.6), (7.2, 6.6), 0, 19, 2, skip=.42); snapped(Q, 7.2, 6.6, 19, 1); [l.__setitem__(slice(None), [(t, n_, c * .35 + c.mean(-1, keepdims=True) * np.array([.96, .95, .9]) * .8) for t, n_, c in l]) for l in Q.g.values()]; P.join(Q, (turn(14, 0, 31), np.array([9, 1, -.6])))      # one frame still stands, snapped and leaning
    planks(P, 7.6, 20, (-8.5, .4, 9.5), turn(93) @ turn(0, 4), broken=.3)                     # boards still nailed on: walk along the top
    for k in range(4): p = np.array([-19 + r(-2, 1), r(-4, 4), r(0, 7)]); beam(P, WOOD * r(.8, 1), p, p + [r(-5, -2), r(-2, 2), r(-1, 2.5)], r(.5, 1.1))
    for k in range(3):                                      # beams that burst out of it and lean on what is left
        x = r(-20, 14); q = S.rng.choice([-1, 1]); beam(P, WOOD * r(.75, 1.05), (x, q * r(7, 10), -.3), (x + r(-4, 4), q * r(2, 4.6), r(5, 11.5)), r(.4, .85))
    for k in range(12): box(P, "planks", PLANK * r(.7, 1), (r(-20, 18), S.rng.choice([-1, 1]) * r(5.4, 8), .2), (r(2.5, 5), 1, .35), turn(r(0, 180), r(-6, 6)))
    planks(P, 4.4, 12, (-14, -8.3, 4.4), turn(8) @ turn(0, 50), broken=.0)                       # the way up
    P.g.pop("metal", None)
    for m_, l in P.g.items():                                # years in the rain: gray wood, green where water stands
        for i, (t, n_, c) in enumerate(l): up_ = np.clip((n_[..., 2:] - .6) * 2.5, 0, 1) * (S.rng.random((len(t), 1, 1)) < .5) * .45; c = c * .5 + c.mean(-1, keepdims=True) * np.array([1., .97, .9]) * .5; l[i] = (t, n_, c + (MOSS * .8 - c) * up_)

@kit("fallen_cabin")
def _(P):
    Q = Piece(); planks(Q, 10, 10, (0, 0, 0), broken=.12)
    for s in (-1, 1): rail(Q, (-5, s * 5), (5, s * 5), 0, 3, .3)
    for x, y in ((-4.4, -4.4), (4.4, -4.4), (4.4, 4.4)): beam(Q, WOOD, (x, y, 0), (x * .9, y * .9, 9), .9)
    roof(Q, 10, 10, 8.6, 5.5, broken=.2, over=1, rows=11, wide_=.85, hole=True); basket(Q, .3, 1); P.join(Q, (turn(20, 0, 58), np.array([-2.5, 0, 4.2])))
    for k in range(9): box(P, "planks", DYE * .75 * r(.8, 1.1), (r(-7, 7), r(-7, 7), .2), (1.8, 2.6, .3), turn(r(0, 180), r(-8, 8)))
    for k in range(6): rock(P, "stone", rgb("3A3634"), (r(3, 7), r(-3, 3), .3), (1.5, 1.4, 1.1), 10)

@kit("well")
def _(P):
    for row in range(3):
        n = 13
        for i in range(n):
            if row == 2 and i in (2, 3, 8): continue
            a = (i + row * .5) / n * 6.283; box(P, "stone", PAVE * r(.82, 1.02), (math.cos(a) * 3.9, math.sin(a) * 3.9, .5 + row * 1.12), (1.9, 1.5, 1.06), turn(math.degrees(a) + 90 + r(-3, 3)), b=.2, j=.08, top=MOSS if row == 2 and i % 3 else None)
    c = [(math.cos(a) * 3.4, math.sin(a) * 3.4, 3.05) for a in np.linspace(0, 6.283, 17)]
    
    for k0, k1, a, b in ((0, .3, .55, .8), (.3, .42, 1.25, .8), (.42, .75, .75, .62), (.75, .85, 1.15, .7), (.85, 1.02, .6, .4)):
        for i in range(16): u, v = np.array(c[i]), np.array(c[i + 1]); m = np.array([0, 0, 3.05]); f = lambda q, k: m + (q - m) * k; P.add("water", np.array([[f(u, k0), f(u, k1), f(v, k1)], [f(u, k0), f(v, k1), f(v, k0)]]), np.clip(np.array([[WATER * a, WATER * b, WATER * b], [WATER * a, WATER * b, WATER * a]]), 0, 1))
    for s in (-1, 1): beam(P, WOOD, (s * 4.7, 0, 0), (s * 4.3, 0, 9), .9); beam(P, DARKWOOD, (s * 4.5, 0, 5.8), (s * 2.3, 0, 8.6), .5)
    tube(P, "wood", WOOD, [(-5.6, 0, 8.7), (5.6, 0, 8.7)], .55, 8, .02, ("wood", ENDS)); tube(P, "cloth", ROPE, [(-.6, 0, 8.7), (-.5, 0, 5.6)], .14, 5, 0)
    tube(P, "wood", PLANK, [(-.5, 0, 4), (-.5, 0, 5.4)], [.7, .85], 9, 0); tube(P, "metal", IRON, [(-.5, 0, 4.9), (-.5, 0, 5.15)], .9, 9, 0)

def hew(P, name, v, wide, deep, mat="stone", melt=.6, seed=1, **k):
    """Turn the parts of a piece into one stone with a painted picture of its own."""
    make, mark = RK.carved(P, (mat,), v, melt, wide, deep, k.get("seams")); BK.bake(P, name, make, "stone", MASON, MOSS, seed, mark=mark, **k)
def standing(name, h, cut):
    @kit(name)
    def _(P):
        """A tall split stone, leaning, its head broken off, the old watch's mark cut into both sides."""
        lean = turn(0, r(-3, 3), cut * 6).T
        for k, (x, tall, wide) in enumerate(((-.8, h, 3.6), (1.25, h * r(.76, .88), 3.1))):
            T = S.hull(np.array([(x + sx * wide / 2 * m, sy * 1.65 * m, z + (sx * cut * 1.7 + sy * .5) * (z == tall)) for sx in (-1, 1) for sy in (-1, 1) for z, m in ((-1.6, 1.18), (tall * .45, 1.02), (tall, .7))]) + S.rng.uniform(-.28, .28, (12, 3))) @ lean; P.add("stone", T, MASON * (1.04 - .07 * k))
        for k in range(6): a = k * 1.05 + r(-.3, .3); rock(P, "stone", MASON * r(.85, 1), (math.cos(a) * 3.1, math.sin(a) * 2.2, r(-.3, 0)), (r(1.2, 2.2), r(1, 1.8), r(.8, 1.3)), 11, .07, turn(r(0, 90), r(-20, 20)))
        face_ = lambda z: 1.65 * np.interp(z, [-1.6, h * .45, h], [1.18, 1.02, .7])      # how far out the stone is at this height
        for s in (-1, 1):
            Q = Piece()
            # chevrons: a ring half worn away looked like a smile
            for j in range(3):
                for q in (-1, 1): box(Q, "cut", MASON, (-.5 + q * .5, s * (face_(h * .66 - j * .85) + .42), h * .66 - j * .85), (1.3, 1.7, .34), turn(0, 0, q * 36), b=.04, j=.02, low=1)
            for x_, z_, h_ in ((-1.15, -2.2, 1.0), (-.5, -2.5, 1.7), (.15, -2.2, 1.0)): box(Q, "cut", MASON, (x_, s * (face_(h * .6 + z_) + .42), h * .6 + z_), (.32, 1.7, h_), b=.04, j=.02, low=1)
            P.join(Q, (lean.T, np.zeros(3)))
        hew(P, name, .075, 1.2, .16, tris=9000, pages=8, foot=2.2, moss=.6, unit_=.6)
standing("stone_a", 8, .5); standing("stone_b", 7, -.6); standing("stone_c", 9, .7)
@kit("stone_d")
def _(P):
    box(P, "stone", MASON, (0, 0, 1.3), (7, 3.4, 2.8), turn(0, 0, 12), b=.5, j=.3); box(P, "stone", MASON * .92, (-4.3, .6, 1.4), (2.6, 3.2, 3.2), turn(25, 10, -18), b=.5, j=.3)
    hew(P, "stone_d", .085, 1.4, .16, tris=5000, pages=4, foot=1.6, moss=.6, unit_=.6)

def limb(P, mat, color, a, b, r0, r1, n=6, wild=1., sides=7, **k):
    a, b = np.asarray(a, float), np.asarray(b, float); t = np.linspace(0, 1, n)[:, None]
    p = a + (b - a) * t; p[1:-1] += S.rng.uniform(-wild, wild, (n - 2, 3)); tube(P, mat, color, p, r0 + (r1 - r0) * t[:, 0], sides, **k); return p

@kit("blight_tree")
def _(P):
    trunk = [(1, 0, -2), (.5, 0, 4), (-1, .5, 12), (-3.5, 1, 22), (-4, 0, 32), (-1, -1, 42), (1, 0, 50)]
    tube(P, "bark", SICK, trunk, [9.6, 7.2, 5.9, 5.4, 4.8, 3.8, 2.6], 13, .07, low=.6)
    X0, Y0 = L.BOXES["blight_tree"][:2]; K = L.SCALE["blight_tree"]; base = float(L.height(X0, Y0)) - .3 * K
    under = lambda x, y: (float(L.height(X0 + x * K, Y0 + y * K)) - base) / K
    for i in range(9):                                       # ridges climb the trunk
        a = i / 9 * 6.283; tw = r(.1, .5)
        if abs(a - math.pi) < .75: continue
        tube(P, "bark", SICK * r(.75, 1.2), [np.array([np.interp(z, [0, 12, 22, 32, 42], [.5, -1, -3.5, -4, -1]), 0, z]) + np.array([math.cos(a + z * tw / 30), math.sin(a + z * tw / 30), 0]) * np.interp(z, [0, 4, 12, 22, 40], [8.2, 6.9, 5.7, 5.1, 3.9]) for z in (0, 5, 11, 18, 26, 34 + r(0, 5))], [1.7, 1.5, 1.2, 1, .8, .2], 6, .12, low=.8)
    for i in range(11):
        a = i / 11 * 6.283 + r(-.2, .2); d = np.array([math.cos(a), math.sin(a), 0]); far = r(11, 17)
        if abs(a % 6.283 - math.pi) < .42: continue
        tube(P, "bark", SICK * r(.85, 1.05), [d * 4.5 + [0, 0, 9], d * 7 + [0, 0, 5], [*(d * far * .72)[:2], under(*(d * far * .72)[:2]) + 1.1], [*(d * far * .9)[:2], under(*(d * far * .9)[:2]) + .1], [*(d * far * 1.1)[:2], under(*(d * far * 1.1)[:2]) - 1.6]], [2.6, 2.3, 1.6, 1, .3], 8, .1)
    q = turn(0, 0, 4); m = np.array([-7.15, 0, 9.5]); ring = lambda k, o: [m + q @ np.array([-o, math.cos(t) * 2.5 * k * (1 + .14 * math.sin(3 * t) + .1 * math.sin(5 * t + 1)), math.sin(t) * 5.6 * k * (1 + .07 * math.sin(7 * t))]) for t in np.linspace(0, 6.284, 19)]
    R0, R1, R2 = ring(1.02, .5), ring(.7, .15), ring(.42, .1)      # the hollow: dark lip, sick glow, bright heart
    for A, B, c0, c1, mat in ((R0, R1, SICK * .35, rgb("2F4A18"), "wood"), (R1, R2, rgb("2C5216"), rgb("5E9E28"), "acid"), (R2, [R2[0] * 0 + m - [.1, 0, 0]] * 19, rgb("5E9E28"), rgb("74B834"), "acid")):
        low = lambda p, c: c * np.clip(1.3 - (p[2] - 5) * .15, .12, 1.3) if mat == "acid" else c      # it wells up from below: bright at the lip, dark under the roof
        for i in range(18): a_, b_, c_, d_ = A[i], B[i], B[i + 1], A[i + 1]; P.add(mat, np.array([[a_, b_, c_], [a_, c_, d_], [a_, c_, b_], [a_, d_, c_]]), np.clip(np.array([[low(a_, c0), low(b_, c1), low(c_, c1)], [low(a_, c0), low(c_, c1), low(d_, c0)], [low(a_, c0), low(c_, c1), low(b_, c1)], [low(a_, c0), low(d_, c0), low(c_, c1)]]), 0, 1))
    for i in range(26): t_ = i / 26 * 6.283 + r(-.1, .1); q0 = m + q @ np.array([-.75, math.cos(t_) * 2.7, math.sin(t_) * 6]); q1 = m + q @ np.array([-.35, math.cos(t_ + .1) * r(1.1, 1.9), math.sin(t_ + .1) * r(3, 4.8)]); tube(P, "bark", SICK * r(.5, .8), [q0, (q0 + q1) / 2 - [.25, 0, 0], q1], [r(.5, .8), .36, .04], 5, .15)
    lip = ring(1.08, .3); tube(P, "bark", SICK * .85, lip, [.85 + .3 * math.sin(i * 2) for i in range(19)], 7, .12)
    t = np.linspace(0, 1, 15); fx = -7.7 - 9.5 * t; fy = 1.5 * np.sin(t * 5) * t + .3; fz = np.array([max(under(x, y) + .3, 5.4 - 9 * k) for x, y, k in zip(fx, fy, t)]); fz[-1] -= .5; fz[:6] += [1.2, 1.15, 1.1, .9, .6, .3]
    s_ = np.linspace(0, 1, 46); fx, fy, fz = (np.interp(s_, t, q) for q in (fx, fy, fz)); half = 1.5 + 1.9 * s_ ** 1.5 + .16 * np.sin(s_ * 13)       # one thick sheet that spreads as it falls
    e_ = np.linspace(-1, 1, 33); E, K = np.meshgrid(e_, s_); run = BK.noise(np.stack([E * 2.6 + .5 * np.sin(K * 4), K * 1.5, K * 0], -1).reshape(-1, 3), 1.5, 1).reshape(E.shape); thin = BK.noise(np.stack([E * 6 + .8 * np.sin(K * 5 + 1), K * 2.2, K * 0 + 3], -1).reshape(-1, 3), 1.4, 2).reshape(E.shape)
    X, Y, Z = fx[:, None] - (.5 + .35 * run) * np.sqrt(1 - .96 * E ** 2) * .8, fy[:, None] + half[:, None] * E * (1 + .1 * np.sin(K * 9 + E)), fz[:, None] + .95 * np.sqrt(1 - .98 * E ** 2) + .16 * run * (1 - E ** 2) - .25
    V_ = np.stack([X, Y, Z], -1); foam = np.clip(BK.step(.8, 1, K + .1 * thin) + BK.step(.93, 1, abs(E) + .08 * run) * .25 + BK.step(.45, .8, thin) * .5 * (.4 + .6 * K), 0, 1)[..., None]; body = np.clip(.42 + .38 * run + .2 * thin - .34 * np.abs(E) ** 3, 0, 1)[..., None]
    c_ = rgb("2E6A12") + (rgb("86D22E") - rgb("2E6A12")) * body; c_ = c_ + (rgb("D9FF8E") - c_) * foam * .85
    q4 = lambda A: np.stack([np.stack([A[:-1, :-1], A[1:, 1:], A[1:, :-1]], 2), np.stack([A[:-1, :-1], A[:-1, 1:], A[1:, 1:]], 2)], 2).reshape(-1, 3, 3); T_, C_ = q4(V_), np.clip(q4(c_), 0, 1); P.add("acid", np.concatenate([T_, T_[:, ::-1]]), np.concatenate([C_, C_[:, ::-1]]))
    for k in range(13): i_ = 1 + int(r(0, 31)); i0 = int(r(0, 9)); ln = int(r(9, 26)); q = [V_[min(j, 45), i_] - [.14, 0, -.06] for j in range(i0, i0 + ln, 3)]; tube(P, "acid", rgb("7CC828") * r(.75, 1.05), q, [.04 + r(.08, .16) * math.sin(3.1 * (j + .5) / len(q)) for j in range(len(q))], 6, .05)        # drips from the lip
    for k in range(60): a = r(0, 6.283); q = r(0, 1) ** .6; dome(P, [fx[-1] - .4 + math.cos(a) * q * 3.6, fy[-1] + math.sin(a) * q * 4.6, fz[-1] + .25], r(.12, .5), rgb("B4E85E") * r(.75, 1.05))       # foam where it lands
    for a, z, ln, up in ((200, 30, 26, 12), (165, 38, 28, 12), (240, 38, 24, 14), (120, 44, 22, 14), (290, 40, 20, 14), (20, 46, 18, 12)):
        d = np.array([math.cos(math.radians(a)), math.sin(math.radians(a)), 0]); e = np.array([-3, 0, z]) + d * ln + [0, 0, up]
        p = limb(P, "bark", SICK, (np.interp(z - 9, [4, 12, 22, 32, 42], [.5, -1, -3.5, -4, -1]), 0, z - 9), e, 4.3, .7, 7, 1.3, 9); leaves(P, PLUM, e + [0, 0, 2], (17, 16, 8), 130, 1.7)
        for k in range(6): b = r(0, 6.283); leaves(P, [c * r(.85, 1.16) for c in PLUM], e + [math.cos(b) * 7, math.sin(b) * 7, r(1, 5)], (r(6, 9), r(6, 9), r(3.4, 5)), 46, 1.5, 1)
        leaves(P, PLUM, p[3] + d * 1 + [r(-6, 6), r(-6, 6), 4], (12, 13, 7), 70, 1.8)
        for k in range(5): q = e + [r(-6, 6), r(-6, 6), -1]; ln_, w0, w1 = r(7, 13), r(0, 6), r(.5, 1.1); v = [q + [w1 * math.sin(w0 + u * 4) * u * 1.6, w1 * math.cos(w0 + u * 3) * u, -ln_ * u] for u in np.linspace(0, 1, 7)]; tube(P, "leaf", PLUM[0] * 1.2, v, np.linspace(.17, .03, 7), 5, 0); [leaves(P, PLUM, v[j], (1.1, 1.1, 1.2), 5, .7, 1) for j in (2, 3, 4, 5)]
    leaves(P, PLUM, (1, 0, 55), (22, 20, 11), 160, 1.8)
    for k in range(12): b = k * .5236; q = 7 + 4 * (k % 2); leaves(P, [c * r(.85, 1.16) for c in PLUM], (1 + math.cos(b) * q, math.sin(b) * q, 56 + r(0, 5)), (9, 9, 5), 50, 1.6, 1)
    SC.carve(P, "bark", SICK, S.rng, v=.34, tris=19000, melt=.8, chip=0, crack=0, bump=.03, grain=.6, moss=2, foot=2)

def root(name, s):
    @kit(name)
    def _(P):
        x = np.linspace(-11, 11, 9); z = 7.6 * np.sin((x + 11) / 22 * np.pi) ** .8 - 2.2; y = np.sin(x * .3 + s) * 1.4
        tube(P, "bark", SICK, np.stack([x, y, z], 1), 1.9 * np.sin((x + 13) / 26 * np.pi) ** .7 + .25, 9, .1, top=MOSS, topat=.8)
        tube(P, "bark", SICK * .9, np.stack([x * .9, y + 1.8, z * .62 - .5], 1), 1.1 * np.sin((x + 13) / 26 * np.pi) + .15, 7, .12)
        SC.carve(P, "bark", SICK, S.rng, v=.2, tris=4500, melt=.7, chip=0, crack=0, bump=.03, grain=.28, smooth=.5, moss=.62, thick=.35, top=MOSS, hang=46, foot=1.5)
        for k in range(5): q = np.array([r(-7, 8), r(-2, 2), 0]); mushroom(P, q, r(.7, 1.3))
root("root_a", 0); root("root_b", 2)

def mushroom(P, at, s):
    at = np.asarray(at, float); tube(P, "cloth", rgb("D9C7CF"), [at, at + [-.12 * s, .1 * s, .8 * s], at + [.1 * s, 0, 1.6 * s]], [.34 * s, .2 * s, .24 * s], 6, 0)
    v = np.concatenate([[(math.cos(a) * k, math.sin(a) * k, z) for a in np.arange(14) * .4488] for k, z in ((.9, -.06), (1, .06), (.93, .3), (.74, .55), (.45, .74), (.14, .82))]) * s
    T = S.hull(v) + at + [.1 * s, 0, 1.5 * s]; P.add("cloth", T, S.paint(T, rgb("8C5F7A") * r(.8, 1.1), low=.5))
    for k in range(4): a = r(0, 6.283); T = S.ico(0) * s * r(.1, .2) + at + [.1 * s + math.cos(a) * s * .66, math.sin(a) * s * .66, 1.5 * s + .55 * s]; P.add("cloth", T, rgb("C9B27C"))

@kit("tent")
def _(P):
    A, B, H = 7, 6, 9; n = 6
    f = lambda t, s, u: np.array([-A + 2 * A * u, s * B * t, H * (1 - t) - 1.1 * math.sin(t * 3.14) + .5 * (2 * u - 1) ** 2 * (1 - t)])
    for s in (-1, 1):
        T, C = [], []
        for i in range(n):
            for j in range(8):
                if (s == -1 and 2 <= j < 5 and i > 2) or (s == 1 and j in (1, 4, 6) and i > 1 + j % 3): continue                        # torn open
                q = [f(i / n, s, j / 8), f((i + 1) / n, s, j / 8), f((i + 1) / n, s, (j + 1) / 8), f(i / n, s, (j + 1) / 8)]
                c = ((CLOTH * .5 if j % 2 else DYE * .5 + .05) * (1 - .11 * i) * r(.8, 1.06)) if r(0, 1) > .3 else rgb("4E4236") * r(.9, 1.1)
                for t in ((0, 1, 2), (0, 2, 3), (0, 2, 1), (0, 3, 2)): T.append([q[k] for k in t]); C.append([c] * 3)
        P.add("cloth", np.array(T), np.array(C))
    for x in (-A - .4, A + .4):
        for s in (-1, 1): beam(P, WOOD, (x, s * B * 1.02, -.3), (x, -s * 1, H + 1.4), .5)
    beam(P, WOOD, (-A - 1.5, 0, H + .1), (A + 1.5, 0, H + .1), .5)
    for k in range(3): box(P, "cloth", [DYE, CLOTH * .8, rgb("9A5A50")][k], (-3 + k * 3.3, 1.5, .45), (2.4, 5.4, .7), turn(r(-6, 6)), b=.25)
    P.join(piece("crate"), (turn(30), np.array([-9, -4, 0])), .8)
    for k in range(9): a = k * .698; rock(P, "stone", MASON * .9, (-12.5 + math.cos(a) * 1.9, 4 + math.sin(a) * 1.9, .3), (1.2, 1.1, 1), 9)
    for k in range(5): a = k * 1.257; beam(P, DARKWOOD * .5, (-12.5 + math.cos(a) * 1.5, 4 + math.sin(a) * 1.5, .3), (-12.5 - math.cos(a) * .2, 4 - math.sin(a) * .2, 1.1), .4)
    flame(P, (-12.5, 4, .7), 2, .9)
    for x, y, z, a, t in ((-16, -3, 0, 20, 35), (-17.5, .5, 0, -30, 50), (-9.5, 8, 0, 60, 30), (-8.4, -4.4, 2.2, 10, 60), (-14, 9.5, 0, 140, 40)):       # arrows that missed
        d = turn(a) @ np.array([0, math.sin(math.radians(t)), math.cos(math.radians(t))]); o = np.array([x, y, z]); beam(P, DARKWOOD * 1.3, o - d * .5, o + d * 2.6, .13); q_ = turn(a) @ np.array([1., 0, 0])
        for v in (q_, np.cross(d, q_)): T = np.array([[o + d * 2.6 + v * .3, o + d * 1.9 + v * .3, o + d * 1.7], [o + d * 2.6 + v * .3, o + d * 1.7, o + d * 2.5], [o + d * 2.6 - v * .3, o + d * 1.7, o + d * 1.9 - v * .3], [o + d * 2.6 - v * .3, o + d * 2.5, o + d * 1.7]]); P.add("cloth", np.concatenate([T, T[:, ::-1]]), CLOTH * .8)
    for k in range(6): rock(P, "fire", rgb("B8380F"), (-12.5 + r(-.7, .7), 4 + r(-.7, .7), .35), (.5, .45, .4), 8)

@kit("tent_down")
def _(P):
    """The second tent, torn down in the night: one pole still up, the cloth over what lay inside."""
    n, m = 14, 12; f = lambda u, v: np.array([-9 + 18 * u, -7 + 14 * v, .35 + 6.6 * math.exp(-((u - .28) ** 2 / .018 + (v - .5) ** 2 / .05)) + 2 * math.exp(-((u - .7) ** 2 / .012 + (v - .4) ** 2 / .03)) + .5 * abs(math.sin(u * 17 + 3 * math.sin(v * 6))) * (1 - abs(2 * v - 1) ** 3)]) + [.9 * math.sin(v * 9), .8 * math.sin(u * 8), 0]
    G = [[f(i / n, j / m) for j in range(m + 1)] for i in range(n + 1)]; T, C = [], []
    for i in range(n):
        for j in range(m):
            if (6 <= i <= 11 and j == 7 + (i > 8)) or (7 <= i <= 12 and j == 4) or (i in (0, n - 1) and j in (0, m - 1)): continue      # claws went through here
            c = (CLOTH * .78 if j // 2 % 2 else DYE * .85 + .05) * r(.84, 1.06); q = [G[i][j], G[i + 1][j], G[i + 1][j + 1], G[i][j + 1]]
            for t in ((0, 1, 2), (0, 2, 3), (0, 2, 1), (0, 3, 2)): T.append([q[k] for k in t]); C.append([c] * 3)
    P.add("cloth", np.array(T), np.array(C)); beam(P, WOOD, (-4, 0, -.3), (-3.6, .3, 8.6), .5); beam(P, WOOD, (4, -2.6, .3), (9.6, -6.4, 1.6), .5); beam(P, WOOD, (-2, 6, .4), (5, 7.6, .7), .5)
    for k in range(9): p = np.array([r(-1.5, 1.5) - 3.7, r(-1.5, 1.5), 7.6]); tube(P, "cloth", ROPE, [p * [1, 1, 0] + [0, 0, 7.4], p * [1, 1, 0] + [r(-.6, .6), 0, 5]], .07, 4, 0) if k < 3 else None
    for k in range(9): a = k * .698; rock(P, "stone", MASON * .8, (-12.5 + math.cos(a) * r(1.6, 2.6), 4 + math.sin(a) * r(1.6, 2.6), .3), (1.2, 1.1, 1), 9)
    for k in range(6): beam(P, rgb("2A2422"), (-12.5 + r(-1.6, 1.6), 4 + r(-1.6, 1.6), .25), (-12.5 + r(-1.6, 1.6), 4 + r(-1.6, 1.6), .6), .4)
    P.join(piece("spill"), (turn(200), np.array([9, 8, 0])))
@kit("spill", False)
def _(P):
    """What the rangers dropped: a broken crate, a bedroll, a pot, arrows, a round shield."""
    for k in range(9): box(P, "planks", PLANK * r(.6, .95), (r(-4, 4), r(-3, 3), .22), (r(1.6, 3), .5, .22), turn(r(0, 180), r(-9, 9)), b=.05)
    tube(P, "cloth", rgb("9A5A50"), [(-3, 1.6, .55), (-.4, 2.2, .55)], .6, 16, .02); [tube(P, "cloth", rgb("9A5A50") * k_, [(-3 - .02 * j_, 1.6, .55), (-3.05 - .03 * j_, 1.59, .55)], .5 - j_ * .11, 14, 0) for j_, k_ in enumerate((.55, 1.15, .55, 1.15))]; tube(P, "cloth", ROPE, [(-2.3, 1.75, .55), (-2.1, 1.8, .55)], .66, 10, 0); box(P, "cloth", rgb("9A5A50") * .9, (1, 2.5, .12), (3, 1.8, .16), turn(12), b=.05)
    tube(P, "metal", IRON * 1.1, [(2.6, -1.5, .5), (3.3, -1.3, .6), (3.9, -1.1, .65)], [.5, .8, .62], 10, 0)
    R = turn(30, 0, 16); D = Piece(); tube(D, "planks", DYE, [(0, 0, 0), (0, 0, .25)], 1.6, 14, 0); tube(D, "metal", IRON, [(math.cos(a) * 1.6, math.sin(a) * 1.6, .14) for a in np.linspace(0, 6.284, 15)], .16, 5, 0); tube(D, "metal", IRON * 1.4, [(0, 0, .2), (0, 0, .5)], [.5, .25], 8, 0); P.join(D, (R, np.array([-1.4, -2, .5])))
    for k in range(7): a = r(0, 6.283); p = np.array([r(-4, 4), r(-3, 3), .2]); d = np.array([math.cos(a), math.sin(a), 0]) * 1.3; tube(P, "wood", ENDS, [p, p + d + [0, 0, .1]], .06, 4, 0); box(P, "cloth", CLOTH, p + d * .9 + [0, 0, .1], (.5, .22, .05), turn(math.degrees(a)), b=.02)
@kit("rim_tree")
def _(P):
    """One of the old trees that hold the floor in: a trunk as wide as a house, its bark in thick ropes."""
    way = [(0, 0, -6), (0, 0, 6), (1.5, .5, 26), (-1, 1.5, 52), (2, 0, 84)]; w = [12.5, 9, 7, 6.2, 5]; c = rgb("6A5A50"); tube(P, "bark", c * .72, way, w, 14, .06, low=.7)
    at = lambda z, k: np.array([np.interp(z, [p[2] for p in way], [p[i] for p in way]) for i in (0, 1)] + [z]) * [1, 1, 1], lambda z: np.interp(z, [p[2] for p in way], w)
    for i in range(15):
        a = i / 15 * 6.283 + r(-.12, .12); tw = r(.25, .75); zz = np.linspace(-4, r(40, 84), 10); p = []
        for z in zz: b = a + tw * z / 40 + .1 * math.sin(z * .3 + i); p.append(at[0](z, 0) + np.array([math.cos(b), math.sin(b), 0]) * at[1](z) * .97)
        tube(P, "bark", c * r(.82, 1.12), p, np.interp(np.arange(10), [0, 1, 8, 9], [2.6, 1.9, 1, .3]) * r(.75, 1.25), 7, .14, top=MOSS if i % 3 == 0 else None, topat=.45, low=.8)
    for i in range(9):
        a = i / 9 * 6.283 + r(-.2, .2); d = np.array([math.cos(a), math.sin(a), 0]); n = np.array([-d[1], d[0], 0]) * r(-4, 4); f = r(17, 25); tube(P, "bark", c * r(.85, 1.05), [d * 6 + [0, 0, 14], d * 10 + [0, 0, 6.5], d * f * .74 + n * .5 + [0, 0, 3], d * f + n + [0, 0, -2.5]], [3.2, 3, 2, .5], 9, .1, top=MOSS, topat=.75)
    for z, a in ((13, 4.2), (27, 5.3), (38, 3.7)):           # shelves of fungus and a knot hole
        q = at[0](z, 0) + np.array([math.cos(a), math.sin(a), 0]) * at[1](z) * 1.02
        for k in range(4): T = S.hull(np.array([(math.cos(t) * 2.2, math.sin(t) * 1.8, h) for t in np.arange(9) * .7 for h in (0, .4)]) * r(.4, .75)) + q * [.97, .97, 1] + [r(-1.5, 1.5), 0, k * 1.3]; P.add("cloth", T, S.paint(T, rgb("6E5A48"), low=.5, top=rgb("8C7862")))
    for i in range(8):
        a = i * .785 + r(-.2, .2); e = np.array([math.cos(a) * r(18, 28), math.sin(a) * r(18, 28), r(76, 96)]); limb(P, "bark", c * .8, (0, 0, r(54, 76)), e, 2.6, .9, 5, 2.4); leaves(P, GREEN, e, (26, 25, 11), 60, 3, 1)
        for k in range(2): b = r(0, 6.283); leaves(P, [v * r(.85, 1.1) for v in GREEN], e + [math.cos(b) * 10, math.sin(b) * 10, r(1, 6)], (r(11, 17), r(11, 17), r(5, 8)), 30, 2.8, 1)
        q = e * [.8, .8, 1] - [0, 0, 5]; tube(P, "leaf", GREEN[0] * 1.3, [q, q - [r(-1, 1), 0, r(8, 14)], q - [r(-2, 2), 0, r(18, 34)]], [.3, .22, .06], 4, 0)
@kit("wagon")
def _(P):
    old = rgb("7A6350"); Q = Piece(); planks(Q, 5, 10, (0, 0, 3), turn(90), color=old, broken=.2)
    for s in (-1, 1):
        for k in (0, 1.15):
            if s > 0 and k: box(Q, "planks", old * .9, (-3.2, s * 2.6, 3.8 + k), (3.8, .35, 1.05), turn(0, 0, 4), b=.1); continue                   # one side smashed
            box(Q, "planks", old * r(.8, 1.05), (0, s * 2.6, 3.8 + k), (10.2, .35, 1.05), b=.1)
        for x in (-4.6, 0, 4.6): beam(Q, WOOD, (x, s * 2.9, 2.6), (x, s * 2.9, 5.8), .45)
    beam(Q, WOOD, (5, -1, 2.8), (11, -.6, .8), .5); beam(Q, WOOD, (5, 1, 2.8), (11, .6, .8), .5)
    for k in range(5): tube(Q, "bark", BARK * 1.2, [(-4.4, -1.8 + k * .9, 4), (4, -1.8 + k * .9 + r(-.2, .2), 4)], .5, 7, .06, ("wood", ENDS))
    P.join(Q, (turn(0, 9, 5), np.array([0, 0, .1])))
    def wheel(at, R):
        W = Piece(); tube(W, "root", WOOD * .7, [(math.cos(a) * 2.2, 0, math.sin(a) * 2.2) for a in np.linspace(0, 6.283, 49)], .3, 8, 0); tube(W, "metal", IRON, [(math.cos(a) * 2.48, 0, math.sin(a) * 2.48) for a in np.linspace(0, 6.283, 49)], .14, 8, 0)
        for a in np.arange(8) * .785: beam(W, WOOD, (0, 0, 0), (math.cos(a) * 2.1, 0, math.sin(a) * 2.1), .3)
        tube(W, "metal", IRON, [(0, -.5, 0), (0, .5, 0)], .55, 8, 0); P.join(W, (R, np.array(at, float)))
    wheel((-3, 3.3, 2.1), turn(3)); wheel((3, 3.3, 1.9), turn(-4)); wheel((-3, -3.4, 2.4), turn()); wheel((4.4, -5, .5), turn(20, 82))

@kit("logs")
def _(P):
    for k, (y, z) in enumerate(((-1.6, .8), (0, .75), (1.6, .8), (-.8, 2.2), (.8, 2.15), (0, 3.5))):
        tube(P, "bark", BARK * r(1.05, 1.3), [(-4.5 + r(-.5, .5), y, z), (0, y + r(-.1, .1), z), (4.5 + r(-.5, .5), y, z)], [.88, .84, .78], 9, .05, ("wood", ENDS), low=.85)
    for x in (-3, 3):
        for s in (-1, 1): beam(P, WOOD, (x, s * 2.7, -.4), (x, s * 2.5, 3), .45)
@kit("crate")
def _(P):
    box(P, "planks", PLANK * .8, (0, 0, 1.5), (2.7, 2.7, 2.7), b=.05)
    for a in (-1, 1):
        for b in (-1, 1): beam(P, WOOD, (a * 1.35, b * 1.35, 0), (a * 1.35, b * 1.35, 3), .5); beam(P, WOOD, (a * 1.35, -1.4, 1.5 + b * 1.3), (a * 1.35, 1.4, 1.5 + b * 1.3), .46); beam(P, WOOD, (-1.4, a * 1.35, 1.5 + b * 1.3), (1.4, a * 1.35, 1.5 + b * 1.3), .46)
    for a in (-1, 1): beam(P, WOOD * .9, (a * 1.42, -1.2, .4), (a * 1.42, 1.2, 2.6), .36); beam(P, WOOD * .9, (-1.2, a * 1.42, .4), (1.2, a * 1.42, 2.6), .36)
@kit("barrel")
def _(P):
    n = 11
    for i in range(n):
        a = [2 * math.pi * (i + k) / n for k in (.03, .97)]; z = [0, 1, 1.9, 2.9, 3.8]; w = [1.15, 1.42, 1.5, 1.42, 1.15]; c = PLANK * r(.62, .85)
        for j in range(4):
            q = [(math.cos(t) * w[m], math.sin(t) * w[m], z[m]) for t, m in ((a[0], j), (a[1], j), (a[1], j + 1), (a[0], j + 1))]; P.add("planks", np.array([[q[0], q[1], q[2]], [q[0], q[2], q[3]]]), c)
    for z, w in ((.55, 1.35), (1.35, 1.53), (2.45, 1.53), (3.25, 1.35)): tube(P, "metal", IRON, [(0, 0, z - .16), (0, 0, z + .16)], w, 13, 0)
    tube(P, "planks", DARKWOOD, [(0, 0, 0), (0, 0, 3.62)], 1.12, 11, 0, ("oil", rgb("17131C")))
@kit("crates")
def _(P):
    for x, y, z, a in ((-1.6, 0, 0, 8), (1.6, .4, 0, -12), (-.3, .2, 3, 24)): P.join(piece("crate"), (turn(a), np.array([x, y, z])))
    P.join(piece("barrel"), (turn(), np.array([3.6, -2.2, 0])), .9)
@kit("barrels")
def _(P):
    for x, y in ((-1.7, 0), (1.4, .9), (.3, -2)): P.join(piece("barrel"), (turn(r(0, 90)), np.array([x, y, 0])))
    P.join(piece("barrel"), (turn(35, 90), np.array([3.4, 3.4, 1.45])))
@kit("litter", False)
def _(P):
    T, C = [], []
    for i in range(16):
        a, k = r(0, 6.283), r(0, 2.6); p = np.array([math.cos(a) * k, math.sin(a) * k, r(.08, .2)]); d = turn(r(0, 360)) @ np.array([r(.22, .5), 0, r(-.06, .12)]); q = np.array([-d[1], d[0], 0]) * .55
        T += [[p - d, p + q, p + d], [p - d, p + d, p - q]]; c = [GREEN[1], PLUM[1], rgb("B08A4E"), GREEN[2] * .85][S.rng.integers(4)] * r(.8, 1.1); C += [[c] * 3] * 2
    P.add("leaf", np.array(T), np.array(C), np.tile([0, 0, 1.], (len(T), 3, 1)))
@kit("clover", False)
def _(P):
    """Low leaves that stand up from the ground at an angle."""
    for i in range(5):
        a, k, w = r(0, 6.283), r(0, 1.3), r(1.1, 1.7); x, y = np.array([math.cos(a), math.sin(a), r(-.1, .1)]) * w, np.array([math.sin(a), -math.cos(a), r(.3, .65)]) * w; c = GREEN[2] * r(.7, 1); b = r(0, 6.283)
        S.card(P, ["spray", "sprig"][i % 2], np.array([math.cos(b) * k, math.sin(b) * k, .3 + i * .04]) - x / 2 - y / 2, x, y, (c * .75, c * 1.05), (0, 0, 1.))

def ruin(name, w, h):
    @kit(name)
    def _(P):
        masonry(P, w, h, 2.6, ruin=.75, gap=(lambda x, z, k: abs(x - 1) < 1.7 and 2.4 < z < 6) if w > 12 else None)
        for k in range(8): rock(P, "stone", MASON * r(.85, 1), (r(-w / 2, w / 2), S.rng.choice([-1, 1]) * r(1.8, 3.6), .3), (r(1.2, 2.6), r(1.2, 2.2), 1.5), 10, top=MOSS)
        for k in range(5): x = r(-w / 2, w / 2); tube(P, "leaf", GREEN[1], [(x, -1.45, h * .6), (x + r(-.6, .6), -1.6, h * .3), (x + r(-1, 1), -1.7, .2)], [.18, .22, .12], 4, 0)
ruin("wall_a", 13, 7.5); ruin("wall_b", 15, 8); ruin("wall_c", 14, 8.5)

@kit("lamp")
def _(P):
    for z, w in ((0, 3.4), (1.2, 2.6), (2.9, 2.3), (4.6, 2.2)): box(P, "stone", MASON * r(.92, 1.05), (0, 0, z + .7), (w, w, 1.75), turn(r(-3, 3)), b=.25, top=MOSS if z == 0 else None)
    box(P, "stone", PAVE, (0, 0, 6.5), (3, 3, .7), b=.2); box(P, "stone", MASON * .9, (0, 0, 7.2), (2.2, 2.2, .9), b=.3, top=MOSS); 
    for k in range(9): a = k * .7; leaves(P, GREEN, (math.cos(a) * 1.2, math.sin(a) * 1.2, 7.6 - r(0, .5) - 1.3 * (k % 3)), (r(1, 1.7), r(1, 1.7), r(.8, 1.3)), 14, .5, 1)
@kit("lit", False)
def _(P): flame(P, (0, 0, 7.7), 1.5)
@kit("post")
def _(P):
    old = WOOD * .62; beam(P, old, (0, 0, -.5), (.2, 0, 8.4), .58); beam(P, old, (-.4, 0, 7.8), (2.6, 0, 8), .42); box(P, "metal", IRON, (.17, 0, 7.1), (.72, .72, .3), b=.05); box(P, "metal", IRON, (.02, 0, 1.3), (.74, .74, .26), b=.05)
    tube(P, "cloth", ROPE * .85, [(.16 + math.cos(v) * .46, math.sin(v) * .46, 7.65 + .36 * i / 48) for i, v in enumerate(np.linspace(0, 25.1, 49))], .05, 5, 0); beam(P, DARKWOOD, (.1, 0, 6), (1.8, 0, 7.8), .35)
    tube(P, "cloth", ROPE, [(2.2, 0, 7.8), (2.2, 0, 7)], .1, 4, 0); lantern(P, (2.2, 0, 5.1), False)
    for k in range(6): rock(P, "stone", MASON * r(.75, 1), (math.cos(k * 1.05) * .8, math.sin(k * 1.05) * .8, .15 + .4 * (k % 2)), (r(.9, 1.3), r(.9, 1.2), r(.7, 1)), 12, top=MOSS)
@kit("post_lit")
def _(P):
    P.join(piece("post")); lantern(P, (2.2, 0, 5.1), True)
@kit("stump")
def _(P):
    tube(P, "bark", BARK, [(0, 0, -1), (0, 0, 1), (0, 0, 4.4)], [4.6, 3.6, 3.2], 13, .06, ("wood", ENDS))
    for i in range(7): a = i / 7 * 6.28; d = np.array([math.cos(a), math.sin(a), 0]); tube(P, "bark", BARK, [d * 3 + [0, 0, 1.8], d * 5 + [0, 0, .6], d * r(6, 7.4) + [0, 0, -.6]], [1.2, .9, .3], 7, .1)
    beam(P, WOOD, (1, 0, 4.2), (3.4, .3, 7.4), .35); box(P, "metal", IRON * 1.5, (.9, 0, 4.6), (.35, 2.2, 1.5), turn(0, 0, 35), b=.1)
    tube(P, "wood", ENDS * .82, [(0, 0, 4.4), (0, 0, 4.47)], 2, 13, 0); tube(P, "wood", ENDS, [(0, 0, 4.4), (0, 0, 4.52)], 1.1, 13, 0)
@kit("shrine")
def _(P):
    box(P, "stone", PAVE * .95, (0, 0, .5), (7.4, 6, 1.2), b=.3, top=MOSS); box(P, "stone", MASON, (0, .4, 1.6), (5.6, 4, 1.1), b=.25)
    for s in (-1, 1): box(P, "stone", MASON, (s * 2, .4, 4), (1.1, 1.3, 4), b=.2)
    box(P, "stone", MASON * .95, (0, .4, 6.4), (6.6, 3.4, 1.1), turn(0, 0, 3), b=.35, top=MOSS); box(P, "stone", MASON * .7, (0, .9, 3.6), (3, .8, 3.6), b=.2)
    for k in range(5): tube(P, "cloth", CLOTH, [(-1.6 + k * .75, -.6 + r(-.5, .3), 2.1), (-1.6 + k * .75, -.6, 2.6 + r(0, .7))], .2, 6, 0)
@kit("palisade")
def _(P):
    for i in range(9):
        h = r(9, 12.5) * (1 if r(0, 1) > .2 else .6); x = -7 + i * 1.75; t = r(-.5, .5)
        tube(P, "bark", BARK * r(1.05, 1.35), [(x, 0, -1), (x + t * .5, r(-.1, .1), h - 1.6), (x + t, 0, h)], [.92, .84, .08], 8, .05, low=.75)
    for z in (3, 7): beam(P, WOOD, (-8, -.9, z), (8, -.9, z + r(-.5, .5)), .55)

def loft(P, mat, color, rings, top=MOSS, topat=.8, low=.8, cap=True):
    """Skin between outlines stacked on each other."""
    T = []; n = len(rings[0])
    for A, B in zip(rings, rings[1:]):
        for i in range(n): j = (i + 1) % n; T += [[A[i], A[j], B[j]], [A[i], B[j], B[i]]]
    f = rings[0].mean(0); T += [[rings[0][(i + 1) % n], rings[0][i], f] for i in range(n)]
    if cap: m = rings[-1].mean(0); T += [[rings[-1][i], rings[-1][(i + 1) % n], m] for i in range(n)]
    T = np.array(T); P.add(mat, T, S.paint(T, color, top=top, topat=topat, low=low, vary=.035))

def oval(z, rx, ry, n=26, pleat=0., y=0., front=0.):
    """An outline with folds. front pushes the side toward the viewer in or out."""
    return np.array([(math.cos(a) * rx * (1 + pleat * (1 if i % 2 else -1)), y + math.sin(a) * ry * (1 + pleat * (1 if i % 2 else -1)) - front * max(0, -math.sin(a)) ** 2, z) for i, a in enumerate(np.arange(n) / n * 6.283)]) + S.rng.uniform(-.05, .05, (n, 3))

def hood(P, lit=False):
    old = S.rng; S.seed(77); hood_(P, lit); S.rng = old      # the same head every time, because they share one picture
def hood_(P, lit):
    """A stone hood with a worn mask in it. Origin at the neck."""
    c = MASON * .98; loft(P, "stone", c, [oval(z, rx, ry, 18, .02, y) for z, rx, ry, y in ((-1, 3.6, 3.4, .3), (1, 4.3, 4, .1), (3.4, 4.4, 4.6, -.2), (5.8, 3.9, 4.7, -.5), (8, 2.7, 3.9, -.5), (10, 1.3, 2.2, .3), (11.4, .35, .6, 1.5))], topat=.62)
    a = np.linspace(-2.6, 2.6, 13) + math.pi / 2; rim = [np.array([math.cos(t) * 2.9 * (1 - .28 * max(0, math.sin(t)) ** 2), -4.7 - .75 * math.sin(t), 3.3 + math.sin(t) * (4.6 if math.sin(t) > 0 else 3.4)]) for t in a]; tube(P, "stone", c * 1.05, rim, .55, 6, .02, top=MOSS, topat=.7)
    T = S.hull(np.array([(x * 2.6, -4.75 - .6 * z, 3.4 + z * (4.1 if z > 0 else 3.2)) for x, z in ((-1, 0), (-.75, .65), (0, 1), (.75, .65), (1, 0), (.7, -.8), (0, -1), (-.7, -.8))] + [(0, -3.6, 3)])); P.add("stone", T, S.paint(T, MASON * (.3 if lit else .5), low=.7))
    f = c * .86                                             # a stern old face: brow, cheeks, long nose, closed mouth
    T = S.hull(np.array([(-1.5, -4.7, 5.6), (1.5, -4.7, 5.6), (-1.75, -4.6, 3.6), (1.75, -4.6, 3.6), (-1.1, -4.7, 1), (1.1, -4.7, 1), (0, -4.9, 6.4), (0, -5.1, .4), (-.8, -5.1, 1.2), (.8, -5.1, 1.2), (0, -5.2, 3)])); P.add("stone", T, S.paint(T, f, low=.75))
    for s in (-1, 1):
        box(P, "stone", f * 1.06, (s * .82, -5.35, 4.62), (1.65, .8, .5), turn(s * 10, -10, s * -17), b=.14, j=.04, low=1)
        box(P, "stone", rgb("171E20"), (s * .8, -5.05, 4.05), (1.05, .5, .5), turn(s * 8), b=.08, j=.02, low=1)
        if lit: box(P, "fire", FIRE, (s * .8, -5.32, 4.03), (.62, .14, .17), turn(s * 8, 0, s * -10), b=.03, j=.01, low=1)
        T = S.hull(np.array([(s * .5, -5.1, 3.4), (s * 1.6, -4.8, 3.6), (s * 1.35, -5.2, 2.9), (s * .75, -5.25, 1.9), (s * 1.2, -4.8, 1.7)])); P.add("stone", T, S.paint(T, f * 1.04, low=.9))
    T = S.hull(np.array([(-.3, -5.1, 4.6), (.3, -5.1, 4.6), (0, -5.55, 4.4), (-.5, -5.2, 2.7), (.5, -5.2, 2.7), (0, -6.05, 2.75)])); P.add("stone", T, S.paint(T, f * 1.08, low=.9))
    box(P, "stone", rgb("20282A"), (0, -5.2, 1.85), (1.35, .4, .16), b=.04, j=.02, low=1); box(P, "stone", f, (0, -5.25, 1.45), (1.15, .4, .4), b=.12, j=.03, low=1)
def carved_head(H, lit=False): hew(H, "hood_lit" if lit else "hood", .075, 1.7, .05, melt=.5, tris=9000, unit_=.5, foot=.5, moss=.7, hang=0)

def warden(name, lit, whole=True, arms=(-1, 1), look=0):
    @kit(name)
    def _(P):
        for k, (w, d, h) in enumerate(((20, 17, 2.2), (17, 14.5, 1.8))): box(P, "stone", MASON * (.9 + .06 * k), (0, 0, k * 2.1 + h / 2 - .4), (w, d, h), b=.4, j=.2, top=MOSS)
        prof = ((3.4, 8.6, 7.2), (4.6, 8, 6.7), (9, 7, 5.8), (14, 6.2, 5), (18.6, 5.5, 4.4), (19.4, 5.4, 4.3), (23, 6, 4.5), (27.5, 6.2, 4.4))
        f = [(S.rng.uniform(0, 6.283), S.rng.uniform(.6, 1)) for _ in range(4)]             # heavy cloth: folds that run together toward the belt
        def robe(z, rx, ry, n=88):
            deep = np.interp(z, [3.4, 14, 19, 27], [.17, .14, .06, .08]); out = []
            for a in np.arange(n) / n * 6.283:
                w = 11 * a + 1.3 * math.sin(2 * a + f[0][0]) + .9 * math.sin(3 * a + f[1][0]) + .05 * z * math.sin(a * 2 + f[2][0]); m = 1 + deep * (2 * abs(math.sin(w / 2)) ** .7 - 1.35 + .35 * math.sin(4 * a + f[3][0])); out.append((math.cos(a) * rx * m, math.sin(a) * ry * m, z))
            return np.array(out)
        loft(P, "stone", MASON, [robe(*p) for p in prof], top=None)
        tube(P, "stone", MASON * .8, [(math.cos(a) * 5.75, math.sin(a) * 4.7, 19 + .3 * math.sin(a)) for a in np.linspace(0, 6.4, 22)], .55, 7, .02)             # a rope belt
        loft(P, "stone", MASON * 1.05, [oval(z, rx, ry, 30, .03, y, k) for z, rx, ry, y, k in ((23.6, 8.7, 5.3, .5, -.6), (24.2, 9, 5.5, .5, -.6), (27, 8.9, 5.3, .4, -.4), (29.3, 7.4, 4.7, .3, 0), (31, 4.8, 4, .1, 0), (32.6, 3.5, 3.4, 0, 0))], top=None)            # the cape over its shoulders
        if whole:                                            # the cowl lies in two thick rolls round the neck, so that the head belongs to the body
            for rr, zz_, th in ((5., 30.4, 1.35), (4.1, 32, 1.2)): tube(P, "stone", MASON * .98, [(math.cos(a) * rr, math.sin(a) * rr * .86 - .7, zz_ + .7 * math.sin(a)) for a in np.linspace(0, 6.4, 24)], th, 9, .05)
        for s in (-1, 1): rock(P, "stone", MASON * 1.03, (s * 7.3, .3, 27.2), (5.4, 6.4, 5), 18, .1)
        B = Piece()
        for s in arms:                                       # arms that carry the bowl, in wide sleeves
            tube(P, "stone", MASON * .98, [(s * 7.6, .2, 27), (s * 9.2, -.6, 23), (s * 9, -2.4, 19.2), (s * 6.4, -5.4, 16.4), (s * 3, -7.2, 15.4)], [2.5, 2.6, 2.7, 2.1, 1.3], 12, .04)
            loft(P, "stone", MASON * .95, [np.array([(s * (6.9 + .1 * z - .4 * math.cos(a)) + math.cos(a) * w * (1 + .16 * math.sin(4 * a)), -3.9 + math.sin(a) * w * .8, z + 1.2 * math.cos(a) * s) for a in np.arange(26) * .24166]) for z, w in ((9.2, 1.7), (10, 1.9), (14, 2.3), (19, 2.5))], top=None)
            for k in range(4): box(B, "stone", MASON * 1.05, (s * (.9 + k * .72), -8.9 + k * .3, 15.2), (.62, 1.3, 1.9), turn(0, 24), b=.15, j=.05)
        [rock(P, "stone", MASON * .97, (s * 2.4, -7.2, 14.5), (3.8, 4.4, 2.6), 16, .08) for s in arms]      # what carries the bowl
        loft(B, "stone", MASON * .82, [np.array([(math.cos(a) * w, -7.6 + math.sin(a) * w * .85, z) for a in np.arange(16) * .3927]) for z, w in ((14.2, 1.4), (15, 2.8), (16.4, 3.8), (17, 3.9), (17, 3.3), (16.2, 3))])
        for z_, k_ in ((16.75, 1.), (15.5, .84)): tube(B, "stone", MASON * .76, [(math.cos(a) * 3.85 * k_, -7.6 + math.sin(a) * 3.85 * .85 * k_, z_) for a in np.linspace(0, 6.4, 26)], (.5 if name == "warden_worn" else .3) if k_ == 1 else .2, 7, 0)      # two plain hoops
        if lit: flame(P, (0, -7.6, 16.5), 3.8, 2.5)
        elif name == "warden_worn": flame(P, (0, -7.6, 17.), 3, 2.5)      # embers that still burn: they light it from below
        else:
            for k in range(5): rock(P, "stone", rgb("4A4C48"), (r(-2, 2), -7.6 + r(-1.6, 1.6), 16.4), (1.8, 1.6, 1.2), 10)
            if name != "warden_worn": leaves(P, GREEN, (1.4, -7.6, 16.9), (3, 2.6, 1.5), 24, .8, 1)
        if not whole:                                        # its neck, broken off, and the forest on top
            for k in range(7): rock(P, "stone", MASON * r(.75, 1), (r(-2.4, 2.4), r(-2, 2), 32.2), (r(1.6, 3), r(1.6, 3), r(1.4, 3.4)), 11, top=MOSS)
            leaves(P, GREEN, (.6, 0, 33.6), (7, 6, 3), 60, 1.2, 1)
        for m, l in B.g.items(): P.g.setdefault(m, []).extend(l)
        hew(P, name, .15, 2.4, .16, tris=19000, pages=4 if name == "warden_broken" else 3, unit_=.5, hang=0, foot=5, moss=.74, seams=(3.3, 5.2), bright=1.04)
        H = Piece(); hood(H, lit) if whole else None; whole and carved_head(H, lit); P.join(H, (turn(look, 24, look * .35), np.array([0, -1.1, 31]))); P.carved = True
        zz = [p[0] for p in prof]; wide = lambda z, a: np.array([math.cos(a) * (np.interp(z, zz, [p[1] for p in prof]) * 1.05), math.sin(a) * (np.interp(z, zz, [p[2] for p in prof]) * 1.06), z])
        if not lit:                                          # moss and leaves on shoulders, bowl and hem
            for k in range(9): a = r(0, 6.283); leaves(P, GREEN, (math.cos(a) * 5.6, math.sin(a) * 3.6 + .3, 29.4 + r(-.6, .8)), (r(2.6, 4.4), r(2.4, 3.6), r(1.2, 2.2)), 22, .9, 1)
            for k in range(7): a = r(3.4, 6); leaves(P, GREEN, (math.cos(a) * 8, math.sin(a) * 6.8, 4 + r(0, 1.6)), (r(2.4, 4.4), r(2, 3), r(1.6, 2.8)), 22, 1, 1)
        for k in range(4 if lit else 9):                   # ivy, flat on the stone
            a = [r(3.3, 4.1), r(5.3, 6.1)][k % 2]; z0 = r(11, 26); n = 9; path = [wide(max(3.6, z0 * (1 - m / n)), a + .16 * math.sin(m * 1.3 + k)) for m in range(n)]
            for m in range(0, n - 3, 3):
                p, q = path[m], path[m + 3]; o = unit(np.array([math.cos(a), math.sin(a), 0])); x = np.array([-o[1], o[0], 0]); wide_ = r(1, 1.7); c = GREEN[1] * r(.85, 1.2); S.card(P, "strand", p + o * .35 - x * wide_ / 2, x * wide_, (q - p) * 1.35, (c * 1.1, c * .8), unit(o + [0, 0, .4]))
warden("warden", False); warden("warden_lit", True); warden("warden_broken", False, False); warden("warden_worn", False, True, (-1, 1), -24); warden("warden_shy", False, True, (-1, 1), 30)

@kit("warden_head")
def _(P):
    Q = Piece(); hood(Q); carved_head(Q); P.join(Q, (turn(18, 0, 0) @ turn(0, -38, 20), np.array([0, 2.6, 2.2])), 1.95); P.carved = True
    for k in range(14): a = r(0, 6.283); d = r(7, 11); rock(P, "stone", MASON * r(.85, 1.05), (math.cos(a) * d, math.sin(a) * d, .4), (r(1.2, 3.6), r(1.2, 3), r(1, 2.4)), 12, top=MOSS)
@kit("warden_hand")
def _(P):
    box(P, "stone", MASON, (0, 1, 2), (8, 7, 4), turn(0, -14, 6), b=.8, j=.35, top=MOSS, topat=.85); tube(P, "stone", MASON * .95, [(0, 4, 1.6), (.6, 8, .2)], [3, 3.2], 10, .05, top=MOSS)
    for k in range(4):
        x = -3.1 + k * 2.05; L_ = [3.4, 4.4, 4.2, 3][k]; p = [(x, -2.2, 3), (x * 1.08, -3.8, 4.2 + L_ * .45), (x * 1.05, -3.5, 5 + L_), (x, -2, 5.6 + L_ * 1.3)]
        for u, v, w in zip(p, p[1:], (1.9, 1.75, 1.5)): beam(P, MASON * r(.95, 1.06), u, v, w, mat="stone")
        beam(P, MASON, (4, 1, 2.6), (6.4, -1.4, 4.8), 1.9, mat="stone"); beam(P, MASON, (6.3, -1.3, 4.6), (6.6, -3, 7), 1.6, mat="stone")
    for k in range(6): rock(P, "stone", MASON * .92, (r(-6, 6), r(-6, 7), .3), (r(1, 2.4), r(1, 2), 1.4), 10, top=MOSS)
    hew(P, "warden_hand", .12, 2, .1, tris=6000, hang=12, foot=2, unit_=.7)

@kit("dead_tree")
def _(P):
    """A black trunk that leans and twists. It frames the view and marks where the blight has been."""
    c = rgb("5A4C52"); path = [(0, 0, -3), (0, 0, 2), (1.2, .4, 9), (.2, 1, 18), (2.6, .4, 27), (5, 1.6, 35)]; tube(P, "bark", c, path, [4.2, 2.7, 2, 1.7, 1.2, .5], 9, .1, top=MOSS * .8, topat=.7)
    for i in range(7): a = i * .9; tube(P, "bark", c * 1.1, [(math.cos(a) * 1.4, math.sin(a) * 1.4, 3.4), (math.cos(a + .2) * 4, math.sin(a + .2) * 4, 1), (math.cos(a + .5) * 7.4, math.sin(a + .5) * 7.4, -1.4)], [1.2, .8, .25], 6, .1)
    for z, a in ((13, 2.6), (19, .4), (23, 4.4), (27, 1.4), (30, 3.4)): x = np.interp(z, [9, 18, 27, 35], [1.2, .2, 2.6, 5]); tube(P, "bark", c, [(x, .8, z - 1.5), (x + math.cos(a) * 1.3, .8 + math.sin(a) * 1.3, z + .4), (x + math.cos(a) * 3, .8 + math.sin(a) * 3, z + 1.8)], [1.3, 1.05, .6], 8, .1)      # a thick collar where each branch leaves the trunk
    SC.carve(P, "bark", c, S.rng, v=.24, tris=9000, melt=.7, chip=0, crack=0, bump=.03, grain=.34, smooth=.5, moss=.8, thick=.3, top=MOSS * .8, foot=2)
    for z, a, ln in ((13, 2.6, 9), (19, .4, 13), (23, 4.4, 10), (27, 1.4, 11), (30, 3.4, 8)):
        x = np.interp(z, [9, 18, 27, 35], [1.2, .2, 2.6, 5]); d = np.array([math.cos(a), math.sin(a), 0]); n = np.array([-d[1], d[0], 0]); p = [np.array([x, .8, z]), np.array([x, .8, z + 2]) + d * ln * .4, np.array([x, .8, z + 1.2]) + d * ln * .72 + n * 1.6, np.array([x, .8, z + 5]) + d * ln]
        tube(P, "root", c * .9, p, [.95, .62, .38, .07], 9, .12); tube(P, "root", c * .9, [p[1], p[1] + d * 2 - n * 2 + [0, 0, 2.6], p[1] + d * 3 - n * 4 + [0, 0, 3.4]], [.4, .22, .05], 7, .1)
        for k in range(S.rng.integers(1, 5)): q = p[1] + (p[2] - p[1]) * r(0, 1); l_ = r(.6, 1) * r(1, 7.5); u_ = r(-.6, .6); tube(P, "leaf", PLUM[0] * r(.8, 1.2), [q, q + [u_, u_ * .4, -l_ * .45], q + [u_ * .4, u_, -l_]], [r(.06, .14), .08, .02], 4, 0)

@kit("thorns")
def _(P):
    """Blight roots that arch out of the ground, with acid still running in them."""
    for k in range(5):
        a = k * 1.3 + .4; ln = r(7, 12); h = r(3.5, 8); d = np.array([math.cos(a), math.sin(a), 0]); n = np.array([-d[1], d[0], 0]); o = n * r(-3, 3) - d * ln / 2; t = np.linspace(0, 1, 9)
        path = [o + d * ln * u + n * math.sin(u * 5 + k) * .9 + [0, 0, math.sin(u * math.pi) * h - 1.2] for u in t]; w = .35 + .75 * np.sin(t * 2.6 + .5); tube(P, "bark", SICK * 1.05, path, w, 9, .1)
        tube(P, "glow", ROT * .65, [q - d * 0 + n * v * .86 + [0, 0, v * .3] for q, v in zip(path[1:-1], w[1:-1])], .07, 4, .3)
        for i in range(1, 8): q = path[i]; v = unit(np.array([r(-1, 1), r(-1, 1), r(.2, 1)])); u_ = unit(np.cross(v, [.3, .5, .8])) * .28; T = S.hull(np.array([q + v * w[i] * .6 + u_, q + v * w[i] * .6 - u_, q + v * w[i] * .6 + np.cross(v, u_), q + v * (w[i] + r(.9, 1.7))])); P.add("bark", T, SICK * .9)
    SC.carve(P, "bark", SICK, S.rng, v=.17, tris=7000, melt=.5, chip=0, crack=0, bump=.03, grain=.26, smooth=.5, moss=.7, thick=.25, top=MOSS, foot=1)

def cliff(name, w, d, h, n, seed):
    @kit(name)
    def _(P):
        BK.bake(P, name, RK.cliff(w, d, h, n), "cliff", CLIFF, MOSS * .8, seed, tris=10000, pages=4, unit_=.4, hang=60, foot=2.6, moss=.68)
        for k in range(12):                                  # bushes that took root on the ledges
            T = np.concatenate([l[0] for m, q in P.g.items() if m.startswith("baked") for l in q]); N = np.concatenate([l[1] for m, q in P.g.items() if m.startswith("baked") for l in q]).mean(1); c = T.mean(1); i = S.rng.choice(np.where((N[:, 2] > .75) & (c[:, 2] > h * .2))[0]); leaves(P, GREEN, c[i] + [0, 0, .2], (r(2.6, 6), r(2.4, 5), r(1.2, 2.6)), 20, 1.2, 1)
cliff("cliff_a", 24, 17, 26, 5, 31); cliff("cliff_b", 20, 16, 36, 5, 32); cliff("cliff_c", 28, 17, 20, 6, 33); cliff("cliff_d", 18, 15, 46, 4, 34); cliff("cliff_e", 32, 18, 13, 6, 35)
BOULDERS = [[((0, 0, 1.6), (6.4, 5.2, 5.4)), ((3, -1.6, .6), (3, 2.6, 2.4)), ((-2.2, 1.4, 1), (3.6, 3.4, 3.4))], [((0, 0, 1.2), (7, 4.8, 4.2)), ((-2.6, -1.4, .7), (3.2, 3, 2.8))], [((0, 0, 2), (5, 5, 6)), ((2.4, 1.2, .8), (3.8, 3.2, 3)), ((-1.8, -1.9, .4), (2.6, 2.2, 2))]]
def boulder(name, parts, seed):
    @kit(name)
    def _(P): BK.bake(P, name, RK.boulder(parts, .065), "stone", CLIFF * .5 + MASON * .42, MOSS, seed, tris=3400, pages=3, foot=2, hang=12, unit_=.6)
for i in range(3): boulder("boulder" + "abc"[i], BOULDERS[i], 51 + i)
for i in range(3):
    @kit("rubble" + "abc"[i], False)
    def _(P, i=i): BK.bake(P, "rubble" + "abc"[i], RK.boulder(BOULDERS[i], .1), "stone", CLIFF * .4 + MASON * .4, MOSS, 61 + i, tris=420, foot=2, unit_=1.6)
def tree(name, h, big, col, far=False):
    @kit(name)
    def _(P):
        bend = r(-3, 3); path = [(0, 0, -2), (0, .3, 2), (bend * .4, .5, h * .35), (bend, 0, h * .7), (bend * 1.2, -.5, h)]
        tube(P, "bark", BARK, path, [2.9, 1.9, 1.5, 1.15, .8], 9, .07, low=.65)
        for i in range(5): a = i * 1.257 + r(-.2, .2); d = np.array([math.cos(a), math.sin(a), 0]); tube(P, "bark", BARK, [d * 1.2 + [0, 0, 2.4], d * 3.2 + [0, 0, .5], d * 4.6 + [0, 0, -1]], [.9, .7, .2], 6, .1)
        for i in range(5 if far else 6):
            a = i * (1.257 if far else 1.05) + r(-.3, .3); z = h * r(.62, .85); e = np.array([bend + math.cos(a) * big * .62, math.sin(a) * big * .62, z + h * r(.1, .2)])
            limb(P, "bark", BARK, (bend * .9, 0, z), e, .8, .3, 4, .5, 6); leaves(P, col, e + [0, 0, 1], (big * r(.7, .9), big * r(.7, .9), big * r(.36, .48)), 46 if far else 95, 2.6 if far else 2, 1 if far else 2)
            for k in range(0 if far else 3): b = r(0, 6.283); leaves(P, [c * r(.88, 1.12) for c in col], e + [math.cos(b) * big * .36, math.sin(b) * big * .36, r(.5, 3)], (big * r(.34, .5), big * r(.34, .5), big * r(.2, .28)), 34, 1.9, 1)
            for k in range(2): q = e + [r(-2, 2), r(-2, 2), 1]; tube(P, "leaf", col[1] * .8, [q, q + [0, 0, -r(4, 8)]], [.2, .05], 4, 0)
        leaves(P, col, (bend * 1.2, 0, h * 1.13), (big * .95, big * .9, big * .5), 60 if far else 130, 2.7 if far else 2.1, 1 if far else 2)
        for k in range(0 if far else 5): b = k * 1.257; leaves(P, [c * r(.9, 1.14) for c in col], (bend * 1.2 + math.cos(b) * big * .4, math.sin(b) * big * .4, h * 1.13 + r(0, big * .2)), (big * .46, big * .46, big * .26), 40, 2, 1)
tree("tree_a", 26, 15, GREEN); tree("tree_b", 34, 17, GREEN); tree("tree_c", 26, 15, GREEN, True)
def pine(name, h, w):
    @kit(name)
    def _(P):
        tube(P, "bark", BARK, [(0, 0, -2), (0, 0, h * .5), (.4, 0, h * .95)], [1.4, .9, .2], 7, .05)
        T = S.hull(np.array([(math.cos(a) * k, math.sin(a) * k, z) for a in np.arange(7) * .898 for k, z in ((w * .5, h * .2), (w * .3, h * .55), (.2, h * .97))])); P.add("leaf", T, GREEN[0] * .9)          # the dark heart
        for i in range(11):
            t = i / 11; z = h * (.17 + .8 * t); R = w * (1 - t) ** .85 + 1.4; n = max(5, int(11 - 6 * t)); ph = r(0, 6)
            for k in range(n):
                a = k / n * 6.283 + ph + r(-.15, .15); d = np.array([math.cos(a), math.sin(a), 0]); x = np.array([-d[1], d[0], 0]); L_ = R * r(.95, 1.25); wide = L_ * .85; c = (GREEN[1] * (.8 + .45 * t) + GREEN[2] * .18) * r(.85, 1.15)
                S.card(P, "sprig" if k % 2 else "spray", np.array([0, 0, z + h * .035]) + d * L_ * .02 - x * wide / 2, x * wide, d * L_ - [0, 0, L_ * r(.4, .62)], (c * .6, c * 1.15), unit(d * .6 + [0, 0, .8]))
pine("pine_a", 40, 10); pine("pine_b", 30, 8.5)
@kit("giant", False)
def _(P):
    tube(P, "bark", rgb("56696C"), [(0, 0, -6), (0, 0, 6), (1, 0, 50), (-2, 0, 110)], [15, 10, 7.5, 6], 11, .08)
    for i in range(6):
        a = i * 1.05; d = np.array([math.cos(a), math.sin(a), 0]); tube(P, "bark", rgb("56696C"), [d * 6 + [0, 0, 14], d * 13 + [0, 0, 4], d * 21 + [0, 0, -4]], [4, 3, 1], 7, .1); e = d * r(24, 34) + [0, 0, r(72, 100)]; limb(P, "bark", rgb("56696C"), (0, 0, r(60, 80)), e, 3, 1, 5, 3); leaves(P, GREEN, e, (38, 34, 14), 36, 5, 1)
        for k in range(5): b = r(0, 6.283); leaves(P, [c * r(.82, 1.12) for c in GREEN], e + [math.cos(b) * 15, math.sin(b) * 15, r(2, 8)], (r(15, 22), r(15, 22), r(8, 11)), 16, 5, 1)
    leaves(P, GREEN, (-2, 0, 110), (46, 44, 18), 100, 5)
    for k in range(12): b = k * .5236; q = 12 + 10 * (k % 2); leaves(P, [c * r(.82, 1.12) for c in GREEN], (-2 + math.cos(b) * q, math.sin(b) * q, 114 + r(-2, 9)), (r(17, 24), r(17, 24), r(9, 13)), 14, 5, 1)
@kit("far_tower", False)
def _(P):
    lattice(P, (18, 18), (11, 11), 0, 46, 4, skip=.3); planks(P, 15, 15, (0, 0, 46)); roof(P, 12, 12, 56, 7, broken=.35)
    for x, y in ((-5, -5), (5, -5), (-5, 5), (5, 5)): beam(P, WOOD, (x, y, 46), (x, y, 56), .9)
def tuft(name, n, h, col):
    @kit(name, False)
    def _(P):
        T, C, N = [], [], []
        for i in range(n):
            a, k = r(0, 6.283), r(0, .9); p = np.array([math.cos(a) * k, math.sin(a) * k, -.1]); s = np.array([-math.sin(a), math.cos(a), 0]) * .16; e = p + [math.cos(a) * r(.3, 1), math.sin(a) * r(.3, 1), h * r(.6, 1.1)]; m = (p + e) / 2 + [0, 0, h * .14]
            for q in ((p - s, p + s, m + s * .7), (p - s, m + s * .7, m - s * .7), (m - s * .7, m + s * .7, e)):
                for o in (1, -1): T.append(q[::o]); C.append([col[0] * .9 + col[1] * .1 if v[2] < .1 else col[1] if v[2] < h * .7 else col[2] for v in q[::o]]); N.append([[0, 0, 1.]] * 3)
        P.add("leaf", np.array(T), np.array(C), np.array(N, float))
G2 = [rgb("2C5E4C"), rgb("47805E"), rgb("7BA873")]
tuft("grass_dead", 12, 1.7, [rgb("3A3038"), rgb("6B5560"), rgb("9C8478")])
tuft("grass_a", 13, 1.9, G2); tuft("grass_b", 18, 2.8, G2); tuft("grass_c", 9, 1.2, G2)
def sward(name, cols, n, wide, tall):
    @kit(name, False)
    def _(P):
        """A thick patch of short grass: upright cut-outs, dark at the root."""
        for i in range(n):
            a, k, w = r(0, 6.283), wide * r(0, 1) ** .6, r(1.5, 2.5); x = np.array([math.cos(a), math.sin(a), 0]) * w; b = r(0, 6.283); at = np.array([math.cos(b) * k, math.sin(b) * k, -.2]); c = cols[1] * r(.8, 1.15) + cols[2] * r(0, .3)
            S.card(P, f"blades{i % 4}", at - x * .7, x * 1.4, np.array([r(-.5, .5), r(-.5, .5), tall * r(.8, 1.7) * (1.3 - .55 * k / wide)]), (c * .5, c * 1.0), (0, 0, 1.))
sward("sward_a", G2, 15, 2.4, 2.3); sward("sward_b", G2, 11, 1.8, 1.7); sward("sward_c", G2, 5, .8, 1.1)
sward("sward_dead", [rgb("3A3038"), rgb("5E4A54"), rgb("8A7068")], 11, 2, 1.8)
def drift(name, cols, n, wide):
    @kit(name, False)
    def _(P):
        """Fallen leaves blown together: each one curled and on its own, thick in the middle, thin at the rim."""
        T, C = [], []
        for i in range(n):
            a, k = r(0, 6.283), wide * r(0, 1) ** .8; p = np.array([math.cos(a) * k, math.sin(a) * k * .6, .06 + .3 * r(0, 1) * (1 - k / wide)]); d = turn(r(0, 360)) @ np.array([r(.16, .32), 0, r(-.04, .06)]); q = np.array([-d[1], d[0], 0]) * .62 + [0, 0, r(.02, .08)]; w = q * [-1, -1, 1]; c = cols[i % len(cols)] * r(.5, 1.) * [.9, 1, .95]
            l1, l2, r1, r2 = p - d * .45 + q * .8, p + d * .25 + q * .85, p - d * .45 + w * .8, p + d * .25 + w * .85; tip = p + d * 1.25 + [0, 0, .04]
            T += [[p - d, p, l1], [l1, p, l2], [l2, p, tip], [p - d, r1, p], [r1, r2, p], [r2, tip, p]]; C += [[c * .9, c * .7, c * 1.1]] * 3 + [[c * .75, c * .85, c * .6]] * 3
        P.add("leaf", np.array(T), np.clip(C, 0, 1), np.tile([0, 0, 1.], (len(T), 3, 1)))
drift("drift_a", [rgb("54483A"), rgb("665640"), rgb("463E36"), rgb("5A5638"), rgb("7A6444")], 30, 2.5); drift("drift_b", [rgb("5A444E"), rgb("5E4E40"), rgb("463E40")], 26, 2.2)
def cushion(name, wide, n):
    @kit(name, False)
    def _(P):
        """Moss that swells out of the ground: low uneven cushions whose rim lies under the soil, so that no edge shows."""
        for j in range(n):
            o = np.array([r(-1, 1), r(-1, 1)]) * wide * .7 * (j > 0); w = wide * r(.55, 1) * (1 if j == 0 else .6); A = np.linspace(0, 6.2832, 19); K = np.array([0, .35, .62, .84, 1.]); f = 1 + .2 * np.sin(A * 3 + j * 2 + wide) + .12 * np.sin(A * 5 + j) + .08 * np.sin(A * 7 + 2 * j)
            x, y = o[0] + np.cos(A) * K[:, None] * f * w, o[1] + np.sin(A) * K[:, None] * f * w * .75; h = .2 * np.clip(np.cos(K * 1.5708), 0, 1)[:, None] ** .7; z = h * (.75 + .5 * BK.noise(np.stack([x, y, x * 0], -1).reshape(-1, 3), .9, j).reshape(x.shape)) - .1 * K[:, None] ** 3; V = np.stack([x, y, z], -1)
            c = MOSS * r(.72, .95) * (.5 + .6 * np.cos(K * 1.5)[:, None, None]) * (1 + .25 * BK.noise(np.stack([x, y, x * 0], -1).reshape(-1, 3), .5, 7).reshape(x.shape)[..., None]); N_ = unit3(np.stack([np.cos(A) * K[:, None] * .6, np.sin(A) * K[:, None] * .6, np.ones(x.shape)], -1))
            q = lambda M: np.concatenate([np.stack([M[:-1, :-1], M[1:, :-1], M[1:, 1:]], 2).reshape(-1, 3, 3), np.stack([M[:-1, :-1], M[1:, 1:], M[:-1, 1:]], 2).reshape(-1, 3, 3)[18:]]); P.add("moss", q(V), np.clip(q(c), 0, 1), q(N_))
unit3 = lambda v: v / np.linalg.norm(v, axis=-1, keepdims=True)
cushion("moss_a", 1.9, 4); cushion("moss_b", 1.2, 3); cushion("moss_c", 2.6, 5)
@kit("bough", False)
def _(P):
    """A long limb that reaches out over the floor, heavy with leaves and hanging vines. It starts inside a trunk."""
    path = [np.array(p, float) for p in ((0, 0, 0), (0, 12, 5), (1.5, 25, 6.5), (0, 37, 4), (-2, 47, 0))]; tube(P, "bark", rgb("5A4C44"), path, [2.6, 2, 1.5, .9, .3], 9, .1, top=MOSS, topat=.6)
    for i in range(11):
        t = .3 + .7 * i / 10; q = np.array([np.interp(t * 4, range(5), [p[k] for p in path]) for k in range(3)]); e = q + [(-1) ** i * r(4, 9), r(-1, 4), r(-2, 2)]; tube(P, "bark", rgb("5A4C44"), [q, (q + e) / 2 + [0, 0, 1], e], [.7, .45, .12], 5, .1); leaves(P, GREEN, e, (r(9, 13), r(8, 12), r(3.6, 5.5)), 34, 1.9, 1)
        for k in range(2): w = r(1.6, 2.8); h = r(5, 12); v = e + [r(-3, 3), r(-3, 3), -.4]; a = r(0, 3.14); x = np.array([math.cos(a), math.sin(a), 0]) * w; S.card(P, "strand", v - x / 2, x, np.array([0, 0, -h]), (GREEN[1], GREEN[1] * .7), (0, 0, 1.))
@kit("fern", False)
def _(P):
    for i in range(8):
        a = i / 8 * 6.283 + r(-.2, .2); d = np.array([math.cos(a), math.sin(a), 0]); s = np.array([-d[1], d[0], 0]); T = []; C = []
        for k in range(6):
            t0, t1 = k / 6, (k + 1) / 6; f = lambda t: d * 3.1 * t + [0, 0, 2.6 * math.sin(t * 2.3)]
            for q in (-1, 1): v = [f(t0), f(t1), f((t0 + t1) / 2) + s * q * .85 * (1 - t0) ** .7 + d * .3 - [0, 0, .15]]; T += [v, v[::-1]]; C += [[GREEN[1], GREEN[1], GREEN[2]]] * 2 if q else []
        P.add("leaf", np.array(T), np.array([[GREEN[1], GREEN[1] * 1.1, GREEN[2] * .95]] * len(T)), np.tile([0, 0, 1.], (len(T), 3, 1)))
@kit("bush", False)
def _(P): leaves(P, GREEN, (0, 0, 1.2), (5.4, 4.6, 4.2), 60, 1.3, 1); leaves(P, GREEN, (2.4, .8, .8), (3.6, 3.4, 3), 36, 1.2, 1)
@kit("bush_plum", False)
def _(P): leaves(P, PLUM, (0, 0, 1.1), (4.6, 4.2, 3.6), 55, 1.2, 1)
@kit("flowers", False)
def _(P):
    P.join(piece("grass_c"))
    for i in range(7):
        p = np.array([r(-1.3, 1.3), r(-1.3, 1.3), r(1.1, 1.8)]); c = [rgb("D3CBA8"), rgb("E8C9D6")][i % 2]; T = []
        for k in range(5): a, b = k * 1.257, k * 1.257 + .9; t = [p, p + [math.cos(a) * .42, math.sin(a) * .42, .14], p + [math.cos(b) * .42, math.sin(b) * .42, .14]]; T += [t, t[::-1]]
        P.add("leaf", np.array(T), c); tube(P, "leaf", GREEN[1], [p * [.8, .8, 0], p], .05, 3, 0)
@kit("shrooms", False)
def _(P):
    for i in range(6): mushroom(P, (r(-1.6, 1.6), r(-1.6, 1.6), -.1), r(.35, 1.1))
@kit("pebbles", False)
def _(P):
    for i in range(4): rock(P, "stone", MASON * r(.5, .72) * [1.04, .98, .88], (r(-1.8, 1.8), r(-1.8, 1.8), -.08), (r(.4, 1.1), r(.4, 1), r(.3, .6)), 12)
def dome(P, at, k, tone):
    """One bubble on the acid: see-through dark at the foot, pale on top, a bright glint on one side."""
    A = np.linspace(0, 6.2832, 15); H = np.linspace(0, 1.5708, 6); n = np.stack([np.cos(H)[:, None] * np.cos(A), np.cos(H)[:, None] * np.sin(A), np.sin(H)[:, None] * np.ones_like(A)], -1); v = n * k * [1, 1, .85] + at
    hot = np.clip((n @ unit(np.array([-.5, -.45, .74])) - .8) / .14, 0, 1)[..., None]; c = np.asarray(tone) * (.3 + .75 * n[..., 2:] ** .8); c = np.clip(c + (rgb("F2FFD0") - c) * hot, 0, 1)
    q = lambda M: np.concatenate([np.stack([M[:-1, :-1], M[:-1, 1:], M[1:, 1:]], 2).reshape(-1, 3, 3), np.stack([M[:-1, :-1], M[1:, 1:], M[1:, :-1]], 2).reshape(-1, 3, 3)[:-14]]); P.add("acid", q(v), q(c))
@kit("bubbles", False)
def _(P):
    for i in range(7): dome(P, [r(-2, 2), r(-2, 2), -.05], r(.15, .8) if i else r(.8, 1.1), rgb("6FB82A"))

# clusters, cards in each, size of a card, then from and to which height
IVY = {"warden": (10, 32, 2.5, 2, 20), "warden_shy": (9, 32, 2.5, 2, 20), "warden_worn": (11, 32, 2.6, 2, 20), "warden_broken": (11, 32, 2.6, 2, 20), "warden_lit": (7, 28, 2.3, 2, 15), "warden_head": (4, 24, 2), "exit_tower": (7, 24, 2, 0, 11),
       "bouldera": (2, 18, 1.3), "boulderb": (2, 18, 1.3), "boulderc": (2, 18, 1.3), "stone_a": (2, 18, 1.2, .3), "stone_b": (2, 18, 1.2, .3), "stone_c": (2, 18, 1.3, .3), "stone_d": (2, 16, 1.2), "wall_a": (4, 22, 1.7), "wall_b": (4, 22, 1.7), "wall_c": (4, 22, 1.7), "cliff_a": (8, 22, 2.2), "cliff_b": (8, 22, 2), "cliff_c": (8, 22, 2.4), "cliff_d": (7, 22, 1.9), "cliff_e": (8, 22, 2.6)}
MADE = {}
def piece(name):
    if name not in MADE:
        old = S.rng; S.seed(sum(ord(c) * (i + 3) for i, c in enumerate(name))); P = Piece(); KIT[name][0](P); MADE[name] = P; S.rng = old
    return MADE[name]

# ---------------------------------------------------------------- ground
def bent(path, rad):
    """The same path in a soft curve, four times as many points."""
    path = np.array(path, float); n = len(path); rad = np.broadcast_to(np.asarray(rad, float), n)
    if n < 3: return path, rad
    t = np.linspace(0, n - 1, (n - 1) * 3 + 1); return CubicSpline(np.arange(n), path)(t), np.interp(t, np.arange(n), rad)
def ground():
    P = Piece(); g = S.rng; pts = []
    for x in np.arange(-440, 441, 2.8):
        for y in np.arange(-440, 441, 2.8):
            e = L.edge(x, y)
            if e < 1.1 or (abs(x) < 30 and 90 < y < 152) or (e < 1.5 and g.random() < .3) or g.random() < (.08 if e < 2 else .02): pts.append((x + g.uniform(-.9, .9), y + g.uniform(-.9, .9)))
    pts = np.array(pts); near = pts[L.edge(pts[:, 0], pts[:, 1]) < 1.05]                       # points on the borders keep them crisp
    for f in (L.road, L.track):
        for _ in range(4):
            v = f(near[:, 0], near[:, 1]); sel = abs(v) < 1.3; q = near[sel]; e = .05
            gx = (f(q[:, 0] + e, q[:, 1]) - f(q[:, 0] - e, q[:, 1])) / (2 * e); gy = (f(q[:, 0], q[:, 1] + e) - f(q[:, 0], q[:, 1] - e)) / (2 * e)
            k = v[sel] / np.maximum(gx * gx + gy * gy, .2) * .7; near[sel] = q - np.clip(np.stack([k * gx, k * gy], 1), -1, 1)
    pts = np.concatenate([near, pts[L.edge(pts[:, 0], pts[:, 1]) >= 1.05]]); t = Delaunay(pts).simplices; q = pts[t]
    flip = np.cross(np.c_[q[:, 1] - q[:, 0], np.zeros(len(q))], np.c_[q[:, 2] - q[:, 0], np.zeros(len(q))])[:, 2] < 0; q[flip] = q[flip][:, ::-1]
    T = np.concatenate([q, L.height(q[..., 0], q[..., 1])[..., None]], 2); c = q.mean(1); road, track = L.road(c[:, 0], c[:, 1]) > 0, L.track(c[:, 0], c[:, 1]) > 0; track &= ~road
    d = np.hypot(c[:, 0] - L.ACID[0], c[:, 1] - L.ACID[1]); patch = np.sin(c[:, 0] * .13) + np.cos(c[:, 1] * .17 + c[:, 0] * .05)
    def col(base, sel, lit, k=.05):
        x, y = q[sel][..., 0], q[sel][..., 1]; w = np.sin(x * .13) + np.cos(y * .17 + x * .05) + .7 * np.sin(x * .41 + 1.3 * np.sin(y * .37)) * np.cos(y * .33 + 1.1 * np.sin(x * .29)); w = np.clip(w * .45, -1, 1)[..., None]
        v = np.where(w > 0, base + (lit - base) * w * .75, base * (1 + w * .42)); k_ = blight(x, y)[..., None] * .8; v = v + (ASH * v.mean() / ASH.mean() * .85 - v) * k_
        return np.clip(v * foot_dark(x, y)[..., None] * (1 + g.uniform(-k, k, sel.sum()) * .5)[:, None, None], 0, 1)
    P.add("earth", T[road], col(rgb("9C8C6A"), road, rgb("A49A74"))); sick = track & (d < 28)
    P.add("earth", T[track & ~sick], col(EARTH, track & ~sick, EARTH * 1.15)); P.add("earth", T[sick], col(rgb("8A7A58"), sick, rgb("7D8A4A")))
    gr = ~road & ~track; seam = gr & (L.track(c[:, 0], c[:, 1]) > -1.7); gr &= ~seam; P.add("earth", T[seam], col((EARTH + GRASS * 1.1) / 2, seam, GRASS * 1.1, .12)); far = L.edge(c[:, 0], c[:, 1]) > 1.05; P.add("grass", T[gr & ~far], col(GRASS, gr & ~far, rgb("648F66"))); P.add("grass", T[far], col(GRASS * .85, far, GRASS))
    marks = {"earth": [], "grass": []}; M = 0               # dabs of another tone, lying on the ground
    while M < 3600:
        x, y = g.uniform(-L.RX, L.RX), g.uniform(-L.RY, L.RY)
        if L.edge(x, y) > 1.04 or L.road(x, y) > 0: M += .2; continue
        t = float(L.track(x, y)); M += 1; dirt = t > -1.2; a = np.arange(6) / 6 * 6.283; w = g.uniform(0, 6.283); lo, wi = (g.uniform(.5, 2.4), g.uniform(.2, .8)) if dirt else (g.uniform(.6, 2.2), g.uniform(.3, 1.1))
        k = g.uniform(.65, 1.15, 6); ox, oy = np.cos(a) * lo * k, np.sin(a) * wi * k; px, py = x + ox * math.cos(w) - oy * math.sin(w), y + ox * math.sin(w) + oy * math.cos(w); p = np.c_[px, py, L.height(px, py) + .11]
        base = [EARTH * .8, EARTH * .88, EARTH * 1.12, EARTH * 1.2, GRASS * 1.05][g.integers(4 if t > 1 else 5)] if dirt else [GRASS * .78, GRASS * .88, rgb("648F66"), rgb("7BA070"), rgb("55805F")][g.integers(5)]
        marks["earth" if dirt else "grass"] += [p[[0, i, i + 1]] for i in range(1, 5)]; marks.setdefault("c" + str(dirt), []).extend([[(base + (ASH * g.uniform(.7, 1.15) - base) * float(blight(x, y)) * .8) * g.uniform(.95, 1.05)] * 3] * 4)
    for m, c_ in (("grass", "cFalse"),): P.add(m, np.array(marks[m]), np.clip(marks[c_], 0, 1))
    for i in range(17):                                      # roots that creep over the ground, away from the tree
        a = i / 17 * 6.283 + g.uniform(-.15, .15); p = np.array([84 + math.cos(a) * 12, 28 + math.sin(a) * 12]) if abs(a - math.pi) > .6 else np.array([L.ACID[0] - 21, L.ACID[1] + (a - math.pi) * 24]); path = [p]; n = g.integers(9, 17)
        for k in range(n):
            a += g.uniform(-.38, .38); p = p + np.array([math.cos(a), math.sin(a)]) * 3.4
            if L.edge(*p) > 1 or float(L.road(*p)) > 4: break
            path.append(p)
            if k in (4, 8):
                b = a + g.choice([-1, 1]) * .8; q = [p + np.array([math.cos(b + .2 * j), math.sin(b + .2 * j)]) * 2.6 * j for j in range(5)]; Q = [[*v, float(L.height(*v)) + (.42 if L.road(*v) > 0 else .1)] for v in q]; tube(P, "root", SICK * 1.05, *bent(Q, np.linspace(.42, .06, 5)), 6, .06)
        if len(path) > 3: Q = [[*v, float(L.height(*v)) + (.42 if L.road(*v) > 0 else .14)] for v in path]; tube(P, "root", SICK * 1.05, *bent(Q, np.linspace(.95, .08, len(Q))), 8, .07)
    for ax, ay, bx, by in TRAILS:
        shown = by == 60; n = int(math.hypot(bx - ax, by - ay) / 3.4); w0 = g.uniform(0, 6); path = []
        for k in range(n + 1): t = k / n; s_ = math.sin(t * 9 + w0) * 4.5 + math.sin(t * 23 + w0) * 1.5; u = unit(np.array([by - ay, ax - bx, 0.]))[:2]; path.append(np.array([ax + (bx - ax) * t, ay + (by - ay) * t]) + u * s_)
        up = lambda v: float(L.height(*v)) + (.34 if L.road(*v) > .8 and shown else -1.3 if L.road(*v) > .8 else .14);      # under the paving and up again on the other side
        Q = [[*v, up(v)] for v in path]; tube(P, "root", SICK * 1.05, *bent(Q, np.linspace(1.05, .12, len(Q)) * g.uniform(.8, 1.1)), 8, .07); sap = [[v[0], v[1], v[2] + k] for v, k in zip(Q, np.linspace(1.05, .12, len(Q)) * .96)]; [tube(P, "glow", ROT * .7, [np.array(sap[k]) * .75 + np.array(sap[k + 1]) * .25, np.array(sap[k]) * .3 + np.array(sap[k + 1]) * .7], [.13, .05], 4, 0) for k in range(1, len(sap) - 1) if L.road(*path[k]) < 0 and g.random() < .5 and math.hypot(sap[k][0] - 84, sap[k][1] - 28) < 52]
        for k in range(2, n - 1, 2):
            for q in (-1, 1): b = math.atan2(*(path[k + 1] - path[k])[::-1]) + q * g.uniform(.6, 1.1); v = [path[k] + np.array([math.cos(b + .25 * q * j), math.sin(b + .25 * q * j)]) * 1.7 * j for j in range(g.integers(3, 6))]; tube(P, "root", SICK * 1.3, *bent([[*c_, up(c_)] for c_ in v], np.linspace(.4, .05, len(v))), 6, .06)
    for x, y, a in ((66, -70, 1.1), (44, -58, .2), (80, -54, 2.8)):           # claws dug here: four furrows with soil thrown up beside them
        d, n = np.array([math.cos(a), math.sin(a)]), np.array([-math.sin(a), math.cos(a)])
        for k in range(4):
            t = np.linspace(0, 1, 8); mid_ = [np.array([x, y]) + d * (u * 7 - 3.5 + .7 * abs(k - 1.5)) + n * (k * 1.15 + .9 * math.sin(u * 2.2)) for u in t]; wide = .34 * np.sin(t * 2.9 + .15) + .03
            for off, wi, tone, z in ((0, 1, MASON * .3 if L.road(x, y) > 0 else rgb("2B211D"), .17), (.42, .45, PAVE * 1.1 if L.road(x, y) > 0 else EARTH * 1.15, .22)):
                for i in range(7): q = [np.array([*(mid_[i + m] + n * (off * wide[i + m] * 2 + sd * wide[i + m] * wi)), 0]) for m, sd in ((0, -1), (1, -1), (1, 1), (0, 1))]; q = np.array([[*c_[:2], float(L.height(*c_[:2])) + z + (.34 if L.road(*c_[:2]) > 0 else 0)] for c_ in q]); P.add("earth", np.array([[q[0], q[1], q[2]], [q[0], q[2], q[3]]]), tone)
    # paving: cut from cells, each stone with a slanted edge, some missing
    s = []
    far = lambda x, y: np.hypot(x - L.MID[0], y - L.MID[1])
    for x in np.arange(-20, 20.1, 3.2):
        for y in np.arange(-108, 112, 3.2):
            if L.road(x, y) > -3 and far(x, y) > L.RING - 2: s.append((x + g.uniform(-.9, .9), y + g.uniform(-.9, .9)))
    chip = np.random.default_rng(5)
    def slab(a, m, color, keep=1., rise=(.12, .32), whole=True):
        wd = float(wild(*m)); keep = keep if keep > 1 else keep * (1 - .8 * float(L.smooth(.66, .9, wd)))
        if g.random() > keep:                                # a missing stone leaves soil, rubble and weeds
            for _ in range(5):
                q = m + g.uniform(-1.3, 1.3, 2)
                if L.edge(*q) < 1: rock(P, "stone", MASON * g.uniform(.6, .95), (*q, float(L.height(*q)) + .06), (g.uniform(.3, .9), g.uniform(.3, .8), g.uniform(.2, .45)), 8)
            if L.edge(*m) < 1: P.join(piece("clover" if g.random() < .6 else "grass_c"), (turn(g.uniform(0, 360)), np.array([*m, float(L.height(*m))])), .55)
            return
        if whole and g.random() < .17 and len(a) > 3 and abs(a - m).max() > 1.2:         # cracked across, the halves sunk apart
            t_ = g.uniform(0, 6.283); n0 = np.array([math.cos(t_), math.sin(t_)])
            for s0 in (1, -1):
                out = []
                for p0, p1 in zip(a, np.roll(a, -1, 0)):
                    d0, d1 = (p0 - m) @ n0 * s0 - .07, (p1 - m) @ n0 * s0 - .07
                    if d0 > 0: out.append(p0)
                    if d0 * d1 < 0: out.append(p0 + (p1 - p0) * d0 / (d0 - d1))
                if len(out) > 2: o_ = np.array(out); slab(o_, o_.mean(0), color, 2, (rise[0] * .4, rise[1]), False)
            return
        if chip.random() < .6 and len(a) > 3:                # corners broken off
            out = []
            for i in range(len(a)):
                if chip.random() < .34: s0, s1 = chip.uniform(.1, .34, 2); out += [a[i] + (a[i - 1] - a[i]) * s0, a[i] + (a[(i + 1) % len(a)] - a[i]) * s1]
                else: out.append(a[i])
            a = np.array(out)
        a = m + (a - m) * g.uniform(.93, 1) + g.normal(size=2) * .05; b = m + (a - m) * chip.uniform(.85, .95); za, zb = L.height(a[:, 0], a[:, 1]), L.height(b[:, 0], b[:, 1]); color = color * g.uniform(.74, 1.08) * float(foot_dark(*m)); color = color + (MOSS * .95 - color) * .34 * float(L.smooth(.42, .8, wd)); lean = g.normal(size=2) * .016; za, zb = za + (a - m) @ lean, zb + (b - m) @ lean; up = g.uniform(*rise) * (.15 if g.random() < .42 else 1.25 if g.random() < .15 else .62)
        Q = S.hull(np.concatenate([np.c_[a, za - .5], np.c_[a, za + up - .13], np.c_[b, zb + up]])); P.add("pave", Q, S.paint(Q, color * .8, vary=.02, low=.85)); c_ = b.mean(0); n_ = len(b); mid = np.array([*c_, float(L.height(*c_)) + up + .02]); ring = np.c_[c_ + (b - c_) * .96, zb + up + .02]
        u_, w_ = ring[0, :2] - c_, ring[1, :2] - c_; turned = u_[0] * w_[1] - u_[1] * w_[0] < 0; F_ = np.array([[mid, ring[i], ring[(i + 1) % n_]] if not turned else [mid, ring[(i + 1) % n_], ring[i]] for i in range(n_)]); s_ = color * g.uniform(1.0, 1.14); rim = color * g.uniform(.58, .74); P.add("pave", F_, np.clip(np.tile(np.array([s_, rim, rim]), (n_, 1, 1)), 0, 1), np.tile([0, 0, 1.], (n_, 3, 1)))
    V = Voronoi(np.array(s))
    for reg in V.point_region:
        v = V.regions[reg]
        if -1 in v or len(v) < 3: continue
        v = V.vertices[v]; m = v.mean(0); k = L.road(*m)
        if abs(v - m).max() > 3.8 or k < .3 or far(*m) < L.RING + .6 or L.edge(*m) > 1.15: continue
        slab(m + (v - m) * .93, m, PAVE * g.uniform(.84, 1.06) if g.random() > .12 else MASON * .9, .72 if k < 2 else .94)
    # the square: rings of cut stone that all point at the middle, worn away at the rim
    bands = [(3, 7, 1), (7, 8.6, 2), (8.6, 13, 1), (13, 17, 1), (17, 19, 2), (19, 23.4, 1), (23.4, 27.6, 1), (27.6, 29.6, 2), (29.6, 33, 1), (33, 36, 1)]
    for r0, r1, kind in bands:
        n = max(6, round(6.283 * r1 / (3.4 if kind == 2 else 5))); o = g.uniform(0, 6.283)
        for k in range(n):
            a0, a1 = o + (k + .025) * 6.283 / n, o + (k + .975) * 6.283 / n; e = .08
            q = np.array([[math.cos(a) * R, math.sin(a) * R] for a, R in ((a0, r0 + e), ((a0 + a1) / 2, r0 + e), (a1, r0 + e), (a1, r1 - e), ((a0 + a1) / 2, r1 - e), (a0, r1 - e))]) + L.MID
            if kind == 1 and r1 - r0 > 3.5 and g.random() < .45:         # laid as two smaller stones
                h_ = g.uniform(.38, .62); mid_ = lambda i, j: q[i] + (q[j] - q[i]) * h_; one = np.array([q[0], q[1], q[2], mid_(2, 3), mid_(1, 4), mid_(0, 5)]); two = np.array([mid_(0, 5), mid_(1, 4), mid_(2, 3), q[3], q[4], q[5]])
                for v in (one, two): c_ = v.mean(0); slab(c_ + (v - c_) * .97, c_, PAVE * g.uniform(.82, 1.06), .97 if r1 < 30 else .8, (.1, .28))
                continue
            slab(q, q.mean(0), (DYE * .5 + MASON * .5 if kind == 2 else PAVE) * g.uniform(.88, 1.06), .97 if r1 < 30 else .85 if r1 < 34 else .66, (.2, .3) if kind == 2 else (.12, .26))
    a = np.arange(7) / 7 * 6.283; slab(np.c_[np.cos(a), np.sin(a)] * 2.9 + L.MID, np.array(L.MID, float), DYE * .5 + MASON * .5, 1, (.3, .31))
    # the poisoned pool: dark rim, slow swirls, pale scum. And the oil, thin and shiny
    def pool(mat, at, size, z, tone, wob, seedy, lift=.1):
        rings = 9; n = 84; a = np.linspace(0, 6.283, n + 1)[:-1]; k = size * (1 + .09 * np.sin(a * 3 + seedy) + .06 * np.sin(a * 5 + 1) + wob * np.sin(a * 2 + seedy * 2) + (.07 * np.sin(a * 9 + seedy * 3) + .05 * np.sin(a * 14 + seedy) if mat != "oil" else 0))
        G = [[np.array([at[0] + math.cos(a[i]) * k[i] * m / rings, at[1] + math.sin(a[i]) * k[i] * m / rings]) for i in range(n)] for m in range(rings + 1)]
        full = lambda q, m: np.array([*q, z if z is not None else float(L.height(*q)) + lift + .05 * (m < rings)])
        for m in range(rings):
            for i in range(n):
                j = (i + 1) % n; A, B, C, D = (full(G[p][q], p) for p, q in ((m, i), (m + 1, i), (m + 1, j), (m, j))); ca, cb, cc, cd = tone(A, m), tone(B, m + 1), tone(C, m + 1), tone(D, m)
                P.add(mat, np.array([[A, B, C], [A, C, D]] if m else [[A, B, C]]), np.array([[ca, cb, cc], [ca, cc, cd]] if m else [[ca, cb, cc]]))
    def brew():                                              # the acid: slow swirls, foam rings where the fall lands, scum along the shore
        n, m = 140, 44; a = np.linspace(0, 6.2832, n + 1); k = 20.5 * (1 + .09 * np.sin(a * 3) + .06 * np.sin(a * 5 + 1) + .035 * np.sin(a * 9 + 2) + .03 * np.sin(a * 16 + 1) + .02 * np.sin(a * 27)); R_ = np.linspace(0, 1, m + 1) ** .8; x = L.ACID[0] + np.cos(a)[None] * k * R_[:, None]; y = L.ACID[1] + np.sin(a)[None] * k * R_[:, None]; p = np.stack([x, y, x * 0], -1).reshape(-1, 3); z0 = float(L.height(*L.ACID)) + 1.05
        w = np.stack([BK.noise(p, 9, 0), BK.noise(p, 9, 1), p[:, 0] * 0], -1) * 3.2; big = BK.noise(p + w, 8, 2).reshape(x.shape); vein = np.abs(BK.fbm(p + w * 1.5, 6.5, 3, n=2)).reshape(x.shape); d = np.hypot(x - 59, y - 28); shore = R_[:, None] + .045 * BK.noise(p, 3.4, 1).reshape(x.shape)
        ring = np.clip(1 - np.abs((d + 1.3 * big) % 3.4 - 1.7) / .42, 0, 1) * BK.step(13, 5, d); scum = BK.step(.86, .91, shore) * (1 - BK.step(.93, .97, shore)); foam = np.clip(BK.step(6.2, 3, d + 1.2 * big) + ring * .55 + .75 * scum + .5 * BK.step(.09, .02, vein), 0, 1)[..., None]
        c = rgb("245C14") + (rgb("6FC026") - rgb("245C14")) * np.clip(.45 + .5 * big, 0, 1)[..., None]; c = c * (1 - .45 * BK.step(.72, .9, shore))[..., None]; c = c + (rgb("CDF77E") - c) * foam * .72; c = c * (1 - .72 * BK.step(.955, .995, shore))[..., None]; V_ = np.stack([x, y, z0 + .1 * foam[..., 0] + .05 * big], -1)
        q = lambda A: np.stack([np.stack([A[:-1, :-1], A[1:, :-1], A[1:, 1:]], 2), np.stack([A[:-1, :-1], A[1:, 1:], A[:-1, 1:]], 2)], 2).reshape(-1, 3, 3); T_, C_ = q(V_), np.clip(q(c), 0, 1); ok = np.linalg.norm(np.cross(T_[:, 1] - T_[:, 0], T_[:, 2] - T_[:, 0]), axis=1) > 1e-6; P.add("acid", T_[ok], C_[ok], np.tile([0, 0, 1.], (ok.sum(), 3, 1)))
    def sheen(p, size):                                      # the pale sky and the dark trees in it, drawn out as a mirror would
        q = np.array([[p[0] / (size * 2.2), p[1] / size, 0.]]); return float(np.clip((BK.noise(q, 1., 5)[0] + .45 * BK.noise(q * 3, 1., 6)[0]) * 2.6 - .25, 0, 1))
    def oil(p, m):                                           # black and glossy, the rainbow only near the rim
        if m == 9: return rgb("4A3826")
        if m == 8: return rgb("17110D")
        k = (p[0] * .55 + p[1] * .35 + 1.6 * math.sin(p[1] * .5) + 1.1 * math.sin(p[0] * .7)) % 3.6; film = (rgb("C08A3A") if k < .7 else rgb("A84C84") if k < 1.3 else rgb("3F86B4") if k < 1.9 else rgb("4FA07A") if k < 2.5 else rgb("3A2C22")); base = rgb("17130F") + (rgb("A8B4B0") - rgb("17130F")) * .75 * sheen(p, 4.)
        return base + (film - base) * ((.85 if m >= 6 else .3 if m == 5 else 0) * (.5 + .5 * math.sin(p[0] * .9 + p[1] * 1.3)))
    def shallow(q, k, w, z=None, black=False):
        """Rain over mud and pebbles: pale sky on it, stones showing near the shore, and wet soil all round that dries outward."""
        n, m = (150, 46) if black else (96, 20); a = np.linspace(0, 6.2832, n + 1); R_ = np.linspace(0, 1, m + 1) ** .8; far_ = k * 1.3 * (1 + .09 * np.sin(a * 3 + w) + .06 * np.sin(a * 5 + 1) + .15 * np.sin(a * 2 + w * 2) + .05 * np.sin(a * 9 + w * 3))
        x, y = q[0] + np.cos(a)[None] * far_ * R_[:, None], q[1] + np.sin(a)[None] * far_ * R_[:, None]; p = np.stack([x, y, x * 0], -1).reshape(-1, 3); f = lambda s, i: BK.noise(p, s, i).reshape(x.shape)
        rim = .76 + .05 * np.sin(a * 4 + w) + .035 * np.sin(a * 7 + 2 * w) + .02 * np.sin(a * 13 + w); inner = 38 if black else 13; R2 = np.where(np.arange(m + 1)[:, None] <= inner, (np.arange(m + 1)[:, None] / inner) ** .8 * rim, rim + (1 - rim) * (np.arange(m + 1)[:, None] - inner) / (m - inner)); R_ = R2
        x, y = q[0] + np.cos(a)[None] * far_ * R_, q[1] + np.sin(a)[None] * far_ * R_; p = np.stack([x, y, x * 0], -1).reshape(-1, 3); deep = np.where(np.arange(m + 1)[:, None] <= inner, rim - R_, (rim - R_) * .9)
        stone = BK.step(.3, .5, f(.62, 4)) * (1 - BK.step(.16, .5, deep)); sky = BK.step(.0, .28, BK.noise(p * [.45, 1, 1], 2.6, 5).reshape(x.shape) + .35 * BK.noise(p * [.45, 1, 1], .9, 6).reshape(x.shape)) * BK.step(.0, .22, deep)
        mix_ = lambda c0, c1, t: c0 + (c1 - c0) * np.clip(t, 0, 1)[..., None]; c = mix_(rgb("8A7A5E"), rgb("41686A"), BK.step(0, .3, deep)); c = mix_(c, rgb("A39A82"), stone * .75); c = mix_(c, rgb("D6E6E2"), sky * .85); 
        if black:                                            # thick brown-black, sky in long streaks, thin rainbow bands along the rim
            c = mix_(rgb("1E1610"), rgb("9FB0AE"), sky * .8); t_ = (deep * 17 + 1.1 * f(3.2, 3) + .4 * f(1.1, 8)) % 1 * 5; i_ = t_.astype(int) % 5; film = np.array([rgb(h) for h in ("B9802E", "A23E74", "5A4AA8", "2E86A8", "4E9A5E")]); hue = mix_(film[i_], film[(i_ + 1) % 5], t_ % 1); c = mix_(c, hue, BK.step(.3, .05, deep + .1 * f(2.6, 9)) * BK.step(.0, .03, deep) * .8)
        soil = mix_(EARTH * (.3 if black else .6), EARTH * .92, BK.step(.0, .12, -deep)); shore_ = c; c = np.where((np.arange(m + 1) < inner)[:, None, None], c, soil); h = L.height(x, y) + .1 if z is None else x * 0 + z; h = h + .06 * (1 - R_) - .07 * R_ ** 4
        V_ = np.stack([x, y, h], -1); q4 = lambda A: np.stack([np.stack([A[:-1, :-1], A[1:, :-1], A[1:, 1:]], 2), np.stack([A[:-1, :-1], A[1:, 1:], A[:-1, 1:]], 2)], 2).reshape(-1, 3, 3); T_, C_ = q4(V_), np.clip(q4(c), 0, 1); ok = np.linalg.norm(np.cross(T_[:, 1] - T_[:, 0], T_[:, 2] - T_[:, 0]), axis=1) > 1e-7;
        which = np.repeat(np.arange(m) < inner, n)[:, None].repeat(2, 1).ravel()
        for mat, s in (("oil" if black else "water", ok & which), ("earth", ok & ~which)): P.add(mat, T_[s], C_[s], np.tile([0, 0, 1.], (s.sum(), 3, 1)))
    brew(); shallow(np.array(L.OIL, float), 11.5, 1.3, None, True); shallow(np.array([34., -43]), 5.6, 4, None, True)
    tries = [0]; wet = lambda p, m: rgb("4A4A3E") if m == 9 else rgb("2C3A38") if m == 8 else rgb("22363C") + (rgb("A9C4CC") - rgb("22363C")) * .8 * sheen(p, 3.)
    for i, (q, k, w) in enumerate((((-13.5, 9), 4, .8), ((-14.6, 2.6), 2.6, 2.2), ((-7.6, 5), 2.4, 4), ((-3, 0), 1.7, 1))):       # the well runs over
        shallow(q, k, w, .185 + .006 * i)
    spots = []                                               # rain stands in the low places of the trodden earth
    while len(spots) < 7:
        q = g.uniform(-95, 95, 2); k = g.uniform(3.2, 5.6); ring = [q + np.array([math.cos(a), math.sin(a)]) * k * 1.2 for a in np.arange(8) * .785]
        if min(float(L.track(*c)) for c in ring) < -2.5 or max(float(L.road(*c)) for c in ring) > -1 or np.ptp([float(L.height(*c)) for c in ring]) > .5 or math.hypot(*(q - L.ACID)) < 32 or math.hypot(*(q - L.OIL)) < 19 or math.hypot(q[0] - 34, q[1] + 43) < 13 or math.hypot(q[0] - 64, q[1] + 50) < 20 or any(L.outside(b, *q) < k + .5 for b in L.BOXES.values()) or any(math.hypot(*(q - c[0])) < 17 for c in spots): 
            tries[0] += 1
            if tries[0] > 60000: break
            continue
        spots.append((q, k)); w = g.uniform(0, 6)
        shallow(q, k, w)
    print(len(spots), "puddles"); return P

lights = []
def light(x, y, z, kind, far, strong): lights.append(dict(at=[round(float(v), 2) for v in (x, z, -y)], kind=kind, range=far, strong=strong))

def place():
    S.seed(11); lights.clear()
    for n, (x, y, w, d, h, t) in L.BOXES.items():
        k = "tent_down" if n == "tent#2" else n.split("#")[0]; sc = L.SCALE.get(n, L.SCALE.get(k, 1)); z = float(L.height(x, y)) if k != "exit_tower" else float(L.height(*L.EXIT))
        put(k, x, y, z, t, sc, 0 if k in ("exit_tower", "deck_tower", "deck_ramp") else .3)
    for x, y, h, lit in L.WARDENS:
        put("warden_lit" if lit else "warden_broken" if (x, y) == (-126, -20) else "warden_worn" if (x, y) == (124, -62) else "warden_shy" if (x, y) == (-122, 66) else "warden", x, y, float(L.height(x * .93, y * .93)) - 2, math.degrees(math.atan2(L.MID[0] - x, y - L.MID[1])), h / 40)
        d = unit(np.array([L.MID[0] - x, L.MID[1] - y], float))
        if not lit: light(x + d[0] * 30, y + d[1] * 30, h * .8, "pale", 52, 1.5)
        else: light(x + d[0] * 19, y + d[1] * 19, h * .58, "warm", 46, 1.4)
    for x, y, on in ((-12.5, -58, 1), (12.5, -44, 1), (12.5, -72, 1), (-12.5, 45, 1), (12.5, 53, 1), (-12.5, 69, 1), (12.5, 79, 1), (-14, 92, 1)):
        put("post_lit" if on else "post", x, y, yaw=180 if x > 0 else 0, scale=1.15)
        if on: light(x + (-2.5 if x > 0 else 2.5), y, float(L.height(x, y)) + 6, "warm", 14, .8)
    z = float(L.height(*L.EXIT)); light(0, 108, z + 10, "warm", 34, 1.6); light(0, 97, z + 12, "warm", 32, .8); light(0, 108, z + 98, "warm", 60, 1.8)
    for q in (-1, 1): light(q * 13.3, 94, z + 12, "warm", 18, .8)
    light(L.ACID[0], L.ACID[1], 3, "sick", 42, 1); light(76, 28, 18, "sick", 26, 1)
    for n, (x, y, w, d, h, t) in L.BOXES.items():
        if n == "tent#1": a = math.radians(t); k = L.SCALE.get("tent", 1); light(x + (-12.5 * math.cos(a) - 4 * math.sin(a)) * k, y + (-12.5 * math.sin(a) + 4 * math.cos(a)) * k, float(L.height(x, y)) + 4.5, "warm", 50, 2.8)
    # black trunks frame the first view, and stand wherever the blight has won
    for x, y, a, k in ((-25, -101, 100, 1.25), (26, -100, 70, 1.15), (100, 62, 200, 1.3), (102, -30, 160, 1.1), (-100, 78, -40, 1.2), (74, 96, 250, 1.2), (-104, 22, 20, 1), (88, -92, 130, 1.2)): put("dead_tree", x, y, yaw=a, scale=k)
    for x, y, a in ((99, 6, 0), (100, 48, 60), (84, 78, 130), (96, -22, 200), (62, 92, 20), (-99, 34, 80), (104, -52, 140)): put("thorns", x, y, yaw=a, scale=r(1, 1.35))
    boxes = L.BOXES; clear = lambda x, y, m: all(L.outside(b, x, y) > m for b in boxes.values())
    foot = lambda a, k: (abs(math.cos(a) / L.RX) ** 3 + abs(math.sin(a) / L.RY) ** 3) ** (-1 / 3) * k; giants = [(w[0], w[1], 23) for w in L.WARDENS] + [(92, 30, 30)]
    old = [(-68, 124, 1.15), (116, 96, 1.25), (-136, 24, 1.2), (138, -14, 1.3), (62, -124, 1.1), (-132, -70, 1.25)]      # old trees among the cliffs
    for x, y, k in old: put("rim_tree", x, y, float(L.height(x * .9, y * .9)) - 1, r(0, 360), k); giants.append((x, y, 21))
    for x, y, a in ((64, -44, 0), (86, -66, 80), (44, -70, 200), (26, -58, 130)): put("spill", x, y, yaw=a, scale=1.15)
    for i in range(26): put(["litter", "clover", "grass_c"][i % 3], r(7, 14) * (1 if i % 2 else -1), r(-93, -84), yaw=r(0, 360), scale=r(.7, 1.3))
    put("post_lit", -10.5, -85, yaw=0, scale=.9); light(-7.5, -87, float(L.height(-8, -87)) + 6.5, "warm", 24, 1.3); light(3, -91, float(L.height(3, -91)) + 7, "pale", 24, .9)
    put("post_lit", -53, 21, yaw=-60, scale=1.1); light(-51.6, 19, 6, "warm", 22, 1.5); put("post_lit", 41, -38, yaw=200, scale=1.1); light(38.6, -39, 6, "warm", 20, 1.4)
    # the blight has reached every corner: arching roots through the camp, over the gate wall and up two of the giants
    for x, y, a, k in ((73, -55, 20, .95), (52, -72, 110, 1), (30, 60, 60, 1), (-16, 70, 150, .9), (24, 88, 30, 1.25), (-27, 92, 100, 1.2), (-54, -28, 70, 1), (-60, -56, 20, .9), (-50, 32, 140, .8), (110, -56, 10, 1.6), (-110, 58, 60, 1.6)): put("thorns", x, y, yaw=a, scale=k)
    for x, y, a in ((33, 5, 10), (24, 74, 70), (86, -46, 120), (12, 66, 200), (-30, 78, 0), (80, -70, 40), (44, -36, 90), (-16, -62, 0)):
        for j in range(1 if x == 33 else 0, 3): put(["bush_plum", "shrooms", "grass_dead"][j], x + r(-4, 4), y + r(-4, 4), yaw=r(0, 360), scale=r(.8, 1.3))
    for x, y, k in ((-107, -62, .95), (104, -98, 1), (110, 62, .95)): put("rim_tree", x, y, float(L.height(x * .9, y * .9)) - 1, r(0, 360), k); giants.append((x, y, 21))
    # cliffs: two rings, the back one over 100 studs tall, open where the way on is
    for ring, (e, n, s0, s1) in enumerate(((1.13, 32, 1.2, 2.1), (1.45, 26, 2.7, 3.9), (1.85, 22, 3.4, 4.8))):
        for i in range(n):
            a = i / n * 6.283 + r(-.05, .05); k = foot(a, e); x, y = math.cos(a) * k, math.sin(a) * k
            if y > 0 and abs(x) < (34 if ring == 0 else 40 if ring == 1 else 0): continue
            if ring == 0 and any(math.hypot(x - u, y - v) < w for u, v, w in giants): continue
            name, sc = ["cliff_e", "cliff_b", "cliff_c", "cliff_a", "cliff_d", "cliff_e", "cliff_a"][(i * 3 + ring) % 7], r(s0, s1); wide = {"cliff_a": 14, "cliff_b": 12, "cliff_c": 16, "cliff_d": 11, "cliff_e": 18}[name] * sc
            if ring:                                         # it never cuts through a giant: it moves back until it is clear
                while any(math.hypot(x - u[0], y - u[1]) < wide + 15 for u in L.WARDENS): k += 2; x, y = math.cos(a) * k, math.sin(a) * k
            put(name, x, y, float(L.height(x, y)) - 3 - 4 * ring, math.degrees(a) - 90 + r(-14, 14), sc)
    for q in (-1, 1): put("cliff_d", q * 60, 163, 0, q * 12, 2.4); put("cliff_b", q * 16, 178, 0, 0, 3.2)
    for x, y, a in ((-105, 50, 80), (-108, -46, 98), (102, -84, -140), (-72, 98, 12), (74, 100, -12), (-52, -104, 172), (48, -104, 188), (108, -20, -86)): put("palisade", x, y, yaw=a, sink=.5, scale=1.25)
    # the slope between the floor and the cliffs: bushes, ferns, fallen rock
    for i in range(330):
        a = r(0, 6.283); q = foot(a, r(1.0, 1.22)); x, y = math.cos(a) * q, math.sin(a) * q
        if y > 60 and abs(x) < 32 or any(math.hypot(x - u, y - v) < w * .55 for u, v, w in giants): continue
        k = ["bush", "fern", "grass_b", "bush", "bouldera", "grass_b", "bush"][i % 7]; put(k, x, y, float(L.height(x, y)) - (.8 if k == "bouldera" else 0), r(0, 360), r(1, 1.9) if k != "bouldera" else r(.5, 1.3), solid=False)
    # trees on the cliffs, then the forest behind in the haze
    for i in range(58):
        a = i / 58 * 6.283 + r(-.04, .04); q = foot(a, r(1.27, 1.7)); x, y = math.cos(a) * q, math.sin(a) * q
        if abs(x) < 30 and y > 0 or any(math.hypot(x - u, y - v) < w * .8 for u, v, w in giants): continue
        put(["tree_a", "pine_a", "tree_b", "pine_b"][i % 4], x, y, float(L.height(x, y)) - 1, r(0, 360), r(1.6, 2.5), solid=False)
    for i in range(80):
        a = i * 2.4; d = 205 + i * 2.6; x, y = math.cos(a) * d, math.sin(a) * d; put(["tree_c", "pine_a", "tree_c", "pine_b"][i % 4], x, y, float(L.height(x, y)) - 1, r(0, 360), r(1.7, 2.7), solid=False)
    for i in range(15): a = i / 15 * 6.283 + .2; d = r(260, 370); put("giant", math.cos(a) * d, math.sin(a) * d, -8, r(0, 360), r(1.7, 2.4))
    for x, y, a in ((-172, 160, 25), (165, 176, -20), (-200, -40, 10)): put("far_tower", x, y, 40, a, 2.3)
    # small plants: thick at the walls and round every object, none on the stone
    N = 0
    while N < 1750:
        x, y = r(-L.RX, L.RX), r(-L.RY, L.RY); e = L.edge(x, y)
        if e > 1.06 or L.road(x, y) > .5 or not clear(x, y, .5): continue
        t = L.track(x, y); acid = math.hypot(x - L.ACID[0], y - L.ACID[1]); d = min(L.outside(b, x, y) for b in boxes.values())
        if t > .8 and (acid > 28 or acid < 24.5): continue
        if r(0, 1) > .3 + .5 * (d < 5) + .5 * (e > .86): continue
        if acid < 33: k = S.rng.choice(["shrooms", "grass_dead", "bush_plum", "pebbles", "grass_dead"])
        elif r(0, 1) < float(blight(x, y)) * 1.5: k = S.rng.choice(["grass_dead", "shrooms", "bush_plum", "litter"], p=[.5, .22, .1, .18])
        else: k = S.rng.choice(["grass_a", "grass_b", "grass_c", "fern", "flowers", "pebbles", "bush"], p=[.27, .25, .17, .1, .09, .06, .06])
        if L.road(x, y) > -1: k = S.rng.choice(["grass_c", "pebbles"])
        if acid < 36 and x < 62 and y < 32 and k in ("bush_plum", "grass_dead", "thorns"): k = "pebbles" if acid < 31 else "shrooms"
        if k in ("bush", "bush_plum") and (e < .88 or d < 2.5): k = "grass_b"
        if math.hypot(x - L.OIL[0], y - L.OIL[1]) < 13.5 or math.hypot(x - 34, y + 43) < 7: continue
        put(k, x, y, yaw=r(0, 360), scale=r(.75, 1.3)); N += 1
    N = 0
    while N < 300:                                           # tufts along the paving
        x, y = r(-40, 40), r(-86, 90)
        if not -2.4 < L.road(x, y) < -.4 or not clear(x, y, .2) or math.hypot(x - L.ACID[0], y - L.ACID[1]) < 25: continue
        put(["grass_c", "clover", "grass_a"][N % 3], x, y, yaw=r(0, 360), scale=r(.6, 1.1)); N += 1
    N = 0
    while N < 620:
        x, y = r(-L.RX, L.RX), r(-L.RY, L.RY); t = float(L.track(x, y))
        if not -2.6 < t < .5 or L.edge(x, y) > 1 or L.road(x, y) > -.5 or math.hypot(x - L.ACID[0], y - L.ACID[1]) < 30 or not clear(x, y, .2): continue
        put("clover" if r(0, 1) < .45 else "grass_c" if r(0, 1) < .7 else "litter", x, y, yaw=r(0, 360), scale=r(.7, 1.3)); N += 1
    N = 0
    while N < 520:
        x, y = r(-L.RX, L.RX), r(-L.RY, L.RY)
        if L.edge(x, y) > 1.02 or L.road(x, y) > .6 or math.hypot(x - L.ACID[0], y - L.ACID[1]) < 24 or math.hypot(x - L.OIL[0], y - L.OIL[1]) < 11 or not clear(x, y, .2): continue
        t = L.track(x, y); put("pebbles" if t > -1.5 and r(0, 1) < .75 else "clover" if t < -1.5 and r(0, 1) < .6 else "litter", x, y, yaw=r(0, 360), scale=r(.6, 1) if t > -1.5 else r(.9, 1.6)); N += 1
    dry = lambda x, y: math.hypot(x - L.ACID[0], y - L.ACID[1]) > 25 and math.hypot(x - L.OIL[0], y - L.OIL[1]) > 13 and math.hypot(x - 34, y + 43) > 7 and math.hypot(x + 14, y - 6) > 8
    N = 0
    while N < 1150:                                          # a carpet of grass wherever nobody treads
        x, y = r(-L.RX * 1.08, L.RX * 1.08), r(-L.RY * 1.08, L.RY * 1.08); t = float(L.track(x, y))
        if L.edge(x, y) > 1.1 or L.road(x, y) > -.8 or t > -.4 or not dry(x, y) or not clear(x, y, .4) or r(0, 1) > .12 + 1.1 * clump(x, y) ** 1.5: continue
        put("sward_dead" if r(0, 1) < float(blight(x, y)) * 1.4 else "sward_b" if t > -2 else "sward_a", x, y, yaw=r(0, 360), scale=r(.8, 1.3)); N += 1
    N = 0
    while N < 620:                                           # it creeps over the edge of the paving and up through the broken patches
        x, y = r(-38, 38), r(-92, 92); v = float(L.road(x, y)); w = float(wild(x, y))
        if y < -78 and abs(x) < 7.5: continue
        if v < -1.2 or (v > .9 and w < .64) or not dry(x, y) or not clear(x, y, .3) or (abs(x) < 13 and y > 84): continue
        put("sward_c" if v > .9 or r(0, 1) < .5 else "sward_b", x, y, float(L.height(x, y)) + (.12 if v > .9 else 0), r(0, 360), r(.55, 1) if v > .9 else r(.7, 1.1)); N += 1
    N = 0
    while N < 330:                                           # moss in the joints of the paving, along its edge and where nobody treads
        x, y = r(-L.RX, L.RX), r(-96, 96); v = float(L.road(x, y)); t = float(L.track(x, y)); w = float(wild(x, y))
        if y < -78 and abs(x) < 9: continue
        if L.edge(x, y) > 1 or not (v > -2.5 or t > -2.5) or (v > 2 and w < .5) or (t > 1.5 and clump(x, y) < .6) or not dry(x, y) or not clear(x, y, -.4) or blight(x, y) > .6: continue
        put("moss_" + "abc"[N % 3], x, y, float(L.height(x, y)) + (.2 if v > .5 else .02), r(0, 360), r(.55, 1.1)); N += 1
    N = 0
    while N < 240:
        x, y = r(-38, 38), r(-96, 88); v = float(L.road(x, y))
        if v < 0 or not dry(x, y) or not clear(x, y, .2): continue
        put("pebbles", x, y, float(L.height(x, y)) + .06, r(0, 360), r(.28, .6)); N += 1
    for n, bx in boxes.items():                              # and round the foot of every old stone
        if not n.startswith(("stone_", "wall_", "well", "warden_")): continue
        m = np.array(bx[:2], float); c_ = [np.array(q) for q in L.corners(bx)]
        for k in range(8):
            p, q = c_[k % 4], c_[(k + 1) % 4]; x, y = p + (q - p) * r(0, 1) + unit((p + q) / 2 - m) * r(-.2, .9)
            if math.hypot(x - L.ACID[0], y - L.ACID[1]) > 22: put("moss_" + "abc"[k % 3], x, y, float(L.height(x, y)) + .05, r(0, 360), r(.5, .95))
    N = 0
    while N < 190:                                           # leaves blown together, most of them where people walk
        x, y = r(-L.RX, L.RX), r(-L.RY, L.RY); v = float(L.road(x, y)); t = float(L.track(x, y))
        if y < -80 or L.edge(x, y) > 1 or (v < 0 and t < -1.5) or not dry(x, y) or not clear(x, y, .2) or (v > 0 and r(0, 1) < .78): continue
        put("drift_b" if r(0, 1) < float(blight(x, y)) else "drift_a", x, y, float(L.height(x, y)) + (.3 if v > .5 else .04), r(0, 360), r(.6, 1.2)); N += 1
    for n, bx in boxes.items():                              # whatever stands on the ground has plants, stones and leaves gathered at its foot
        if n in ("exit_tower", "deck_ramp", "deck_tower", "fallen_tower"): continue
        c_ = [np.array(q) for q in L.corners(bx)]; m = np.array(bx[:2], float)
        for p, q in zip(c_, c_[1:] + c_[:1]):
            for k in range(max(1, int(np.linalg.norm(q - p) / 1.9))):
                if r(0, 1) < .25: continue
                x, y = p + (q - p) * r(0, 1) + unit((p + q) / 2 - m) * r(-.9, .7)
                if not dry(x, y) or L.road(x, y) > 2 and r(0, 1) < .4: continue
                sick = r(0, 1) < float(blight(x, y)) * 1.4; dirt = L.track(x, y) > .5; u = r(0, 1); name = ("sward_dead" if u < .4 else "shrooms" if u < .6 else "drift_b" if u < .8 else "pebbles") if sick else ("sward_b" if u < .3 else "drift_a" if u < .65 else "pebbles") if dirt else ("sward_a" if u < .4 else "fern" if u < .65 else "sward_b" if u < .8 else "pebbles")
                if name in ("fern", "sward_a") and math.hypot(x - L.OIL[0], y - L.OIL[1]) < 26: name = "sward_b"      # the oil is a weapon: nothing tall in front of it
                put(name, x, y, yaw=r(0, 360), scale=r(.55, .95))
    for n, bx in boxes.items():                              # broken pieces of itself lie round every old stone
        if not n.startswith(("stone_", "wall_", "warden_")): continue
        m = np.array(bx[:2], float); c_ = [np.array(q) for q in L.corners(bx)]
        for k in range(7):
            p, q = c_[k % 4], c_[(k + 1) % 4]; x, y = p + (q - p) * r(0, 1) + unit((p + q) / 2 - m) * r(-.3, 1.3); s = r(.12, .34)
            if dry(x, y) and abs(x) > 5: put("rubble" + "abc"[k % 3], x, y, float(L.height(x, y)) - 1.1 * s, r(0, 360), s, solid=False)
    for i in range(44):                                      # and along the shore of the acid, so that it doesn't end in a clean line
        a = i / 44 * 6.283 + r(-.06, .06); k = 20.5 * (1 + .09 * math.sin(a * 3) + .06 * math.sin(a * 5 + 1)) + r(-.5, 1.6); x, y = L.ACID[0] + math.cos(a) * k, L.ACID[1] + math.sin(a) * k
        if math.hypot(x - 84, y - 28) < 15: continue
        s = r(.16, .5) if i % 3 else r(.5, .75); put("rubble" + "abc"[i % 3], x, y, max(float(L.height(x, y)), float(L.height(*L.ACID)) + .8) - 1.5 * s, r(0, 360), s, solid=False)
    for i in range(420):                                     # the slope below the cliffs and round the feet of the giants
        a = r(0, 6.283); q = foot(a, r(1.0, 1.2)); x, y = math.cos(a) * q, math.sin(a) * q
        if y > 60 and abs(x) < 24: continue
        put("fern" if i % 4 == 0 else "sward_a", x, y, yaw=r(0, 360), scale=r(1.1, 1.9))
    for x, y, h, _ in L.WARDENS[2:]:                         # fallen stone banked up round the foot of a giant
        for i in range(15):
            a = i * .42 + r(-.1, .1); q = h / 40 * r(8.6, 11.6); k = r(1, 2.1); u, v = x + math.cos(a) * q, y + math.sin(a) * q; put("bouldera" if i % 3 else "rubblea", u, v, float(L.height(u, v)) - 1.1 * k, r(0, 360), k if i % 3 else r(.6, 1))
    for x, y, *_ in L.WARDENS[2:]:                           # the forest floor at the feet of the far giants
        for i in range(110):
            a = r(0, 6.283); q = r(9, 27) if i < 34 else r(26, 52); u, v = x + math.cos(a) * q, y + math.sin(a) * q
            if i >= 34 and L.edge(u, v) < 1.06: continue
            put(["fern", "sward_a", "drift_a", "bush", "sward_b", "fern"][i % 6], u, v, yaw=r(0, 360), scale=r(1, 1.7) if i < 34 else r(1.5, 2.4), solid=False)
    for x, y, z, a, k in ((62, -124, 46, 44, 1.2),): put("bough", x, y, z, a, k)   # a limb of an old tree, across the open sky
    for i in range(13): a = i * 1.05; put("bubbles", L.ACID[0] + math.cos(a) * r(3, 17), L.ACID[1] + math.sin(a) * r(3, 17), float(L.height(*L.ACID)) + 1., r(0, 360), r(.6, 1.2))

ROBLOX = {"stone": "Slate", "pave": "Slate", "rock": "Slate", "wood": "Wood", "bark": "Wood", "root": "Wood", "planks": "WoodPlanks", "metal": "Metal", "cloth": "Concrete", "leaf": "Concrete",
          "damp": "Slate", "earth": "Ground", "grass": "Concrete", "fire": "Neon", "glow": "Neon", "acid": "Neon", "water": "SmoothPlastic", "glass": "Glass", "oil": "SmoothPlastic"}
ROBLOX |= {"card": "Concrete", "blade": "Concrete", "beam": "Wood", "moss": "Grass"}
# our own painted textures: which one, and how many studs one tile covers
SKIN = {"stone": ("stone", 12), "pave": ("flag", 11.5), "damp": ("stone", 14), "rock": ("rock", 24), "wood": ("wood", 7), "beam": ("beam", 7), "bark": ("bark", 9), "root": ("earth", 8), "earth": ("earth", 13), "grass": ("grass", 9), "leaf": ("leaf", 7), "moss": ("grass", 3.5), "water": ("ripple", 10), "oil": ("ripple", 16)}
def grain(P):
    """Textures lie on a part from its three sides, so timber is split by the way its grain runs."""
    level = []
    for m in ("wood", "planks"):
        if m not in P.g: continue
        T, N, C = (np.concatenate([l[i] for l in P.g[m]]) for i in range(3)); F, owner, _ = faces(T, C); lie = np.zeros(len(T), bool)
        for i, o in owner.items():
            f = F[o]; q = f.poly - f.poly.mean(0); w = np.linalg.svd(q, full_matrices=False)[2][0]; d = np.abs(w[0] * f.u + w[1] * f.v); lie[i] = d[0] > d[1] if abs(f.n[2]) > max(abs(f.n[0]), abs(f.n[1])) else d[2] < .7
        level.append((T[lie], N[lie], C[lie])); P.g[m] = [(T[~lie], N[~lie], C[~lie])]
        if lie.all(): del P.g[m]
    if level and sum(len(l[0]) for l in level): P.g["beam"] = level
    if "rock" in P.g:                                        # moss is soft, so it gets the short grass
        T, N, C = (np.concatenate([l[i] for l in P.g["rock"]]) for i in range(3)); c = C.mean(1).T; soft = green(c)
        if soft.any(): P.g["moss"] = [(T[soft], N[soft], C[soft])]; P.g["rock"] = [(T[~soft], N[~soft], C[~soft])]
        if soft.all(): del P.g["rock"]
    if "planks" in P.g: P.g["wood"] = P.g.get("wood", []) + P.g.pop("planks")
def write(out="out"):
    """Roblox axes: x, z up as y, -y as z. Each mesh is centred on its own box."""
    os.makedirs(out, exist_ok=True); [os.remove(f"{out}/{f}") for f in os.listdir(out) if f.endswith(".tri")]
    meshes, parts, tris = {}, [], 0
    def save(name, P):
        L_ = []
        for m, (V, N, C) in P.arrays().items():
            for k in range(0, len(V), 9000):
                v, n, c = (q[k:k + 9000] for q in (V, N, C)); v = np.stack([v[..., 0], v[..., 2], -v[..., 1]], -1); n = np.stack([n[..., 0], n[..., 2], -n[..., 1]], -1)
                uv, c = c[..., 3:], c[..., :3]; pic = m.startswith("baked"); m = m if pic else m; lo, hi = v.min((0, 1)), v.max((0, 1)); size = np.maximum(hi - lo, .05); mid = (lo + hi) / 2; f = f"{name}_{m}" + (f"_{k // 9000}" if k else "")
                with open(f"{out}/{f}.tri", "wb") as h: h.write(np.uint32(len(v)).tobytes()); h.write(np.float32(v - mid).tobytes()); h.write(np.float32(n).tobytes()); h.write(np.uint8(np.clip(c, 0, 1) * 255).tobytes()); h.write(np.float32(uv).tobytes())
                meshes[f] = dict(mat=m, tris=len(v)); L_.append((f, mid, size))
        return L_
    cache = {}
    for p in [dict(piece="ground", at=(0, 0, 0), yaw=0, scale=1, solid=False)] + PUT:
        n = p["piece"]
        if n not in cache:
            P = ground() if n == "ground" else piece(n); size = np.mean([q["scale"] for q in PUT if q["piece"] == n] or [1]); rng = np.random.default_rng(len(cache))
            for m in ("rock", "stone", "bark", "wood", "planks"):
                if m in P.g and n not in ("ground", "pebbles") and not (P.carved and m in ("rock", "stone") or n == "blight_tree" or n.startswith("root_")): wear(P, m, size, rng, layers=m == "rock" and n.startswith("cliff"), dirt=16 if n.startswith("warden") and "_h" not in n else 0)
            if n in IVY: ivy(P, ("stone", "rock"), *IVY[n][:3], np.random.default_rng(len(n) * 7 + ord(n[-1])), *IVY[n][3:])
            grain(P); cache[n] = save(n, P)
        a = math.radians(p["yaw"]); ca, sa = math.cos(a), math.sin(a); x, y, z = p["at"]
        for f, mid, size in cache[n]:
            q = mid * p["scale"]; pos = (x + q[0] * ca + q[2] * sa, z + q[1], -y - q[0] * sa + q[2] * ca)
            parts.append(dict(mesh=f, piece=n, pos=[round(float(v), 3) for v in pos], yaw=round(p["yaw"], 2), tint=round(p.get("tint", 1), 3), size=[round(float(v) * p["scale"], 3) for v in size], solid=bool(p["solid"]))); tris += meshes[f]["tris"]
    FIRES = []
    for p in PUT:
        for P, at, h in fires:
            if P is MADE.get(p["piece"]) and h > 1.5: a = math.radians(p["yaw"]); k = p["scale"]; FIRES.append([round(float(v), 2) for v in (p["at"][0] + (at[0] * math.cos(a) - at[1] * math.sin(a)) * k, p["at"][2] + at[2] * k, -(p["at"][1] + (at[0] * math.sin(a) + at[1] * math.cos(a)) * k), h * k)])
    xs = list(range(-128, 129, 4)); H = [[round(float(L.height(x, y)), 2) for y in xs] for x in xs]
    looks = {i['mat'] for i in meshes.values() if i['mat'].startswith('baked')}; [BK.save(f'{out}/{m}', m) for m in looks]
    json.dump(dict(materials=ROBLOX | {m: 'Slate' for m in looks}, skins=SKIN, meshes=meshes, parts=parts, boxes={k: [*v, float(L.height(v[0], v[1]))] for k, v in L.BOXES.items()}, heights=dict(start=-128, step=4, z=H), size=[L.RX, L.RY], lights=lights, fires=FIRES,
        enemies=[[x, float(L.height(x, y)), -y] for x, y in L.ENEMY_SPAWNS], spawn=[L.SPAWN[0], float(L.height(*L.SPAWN)), -L.SPAWN[1]]), open(f"{out}/scene.json", "w"))
    print(len(meshes), "meshes", len(parts), "parts", tris, "triangles", sum(m["tris"] for m in meshes.values()), "unique")

if __name__ == "__main__":
    place(); write(); paint.write()
