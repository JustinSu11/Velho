"""The Last Watch: a fight floor for the Corrupted Forest, "Timber towers" layout.

Story: rangers raised four watchtowers round an old stone well to burn the blight back.
The blight's tree broke the ring. Three towers are down, the lamps go out one by one, and
only the last tower still has its fire. Under that fire is the way on.

`python3 build.py` writes out/scene.json and out/*.tri for studio.luau.
Enemies are never part of the map: only their arrival points are exported."""
import json, math, os, sys
import numpy as np
from scipy.spatial import Delaunay, Voronoi
import layout as L, solid as S
from solid import Piece, rgb, box, beam, tube, rock, leaves, turn, unit

PAVE, MASON, CLIFF = rgb("C3BDA6"), rgb("A7ABA0"), rgb("6A7F86")
MOSS, GRASS, EARTH = rgb("6FA765"), rgb("4E9068"), rgb("8A6C50")
WOOD, DARKWOOD, PLANK, ENDS = rgb("93603F"), rgb("65432F"), rgb("AF7A4C"), rgb("D2A56C")
IRON, CLOTH, DYE, ROPE = rgb("49515B"), rgb("E3D6B0"), rgb("35705E"), rgb("BFA373")
GREEN = [rgb("1F4F55"), rgb("38806A"), rgb("86C67C")]
PLUM = [rgb("3D2A48"), rgb("7C4066"), rgb("C27A86")]   # only the blight tree wears this
BARK, SICK = rgb("5B4A48"), rgb("4F3E52")
ACID, FIRE, WATER = rgb("B4FF3A"), rgb("FFA23A"), rgb("3FA7B8")
KIT, PUT = {}, []

def kit(name, solid=True):
    def go(f): KIT[name] = (f, solid); return f
    return go
def put(name, x, y, z=None, yaw=0, scale=1., sink=0., solid=None):
    z = float(L.height(x, y)) if z is None else z
    PUT.append(dict(piece=name, at=(x, y, z - sink * scale), yaw=yaw, scale=scale, solid=KIT[name][1] if solid is None else solid))
r = lambda a, b: S.rng.uniform(a, b)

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

def rail(P, a, b, z, h=2.8, broken=0.):
    a, b = np.array([*a, z], float), np.array([*b, z], float); n = max(2, round(np.linalg.norm(b - a) / 3))
    for i in range(n + 1):
        p = a + (b - a) * i / n; beam(P, WOOD * r(.85, 1.05), p, p + [r(-.1, .1), r(-.1, .1), h * (1 if r(0, 1) > broken else .5)], .5)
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

def roof(P, w, d, z, h, color=DYE * .8, broken=0., over=1.8):
    """Four sides of overlapping shingles under a finial."""
    top = np.array([0, 0, z + h])
    for i in range(4):
        R = turn(90 * i); a, b = (w, d) if i % 2 == 0 else (d, w); rows = 6
        lo = np.array([0, -b / 2 - over, z - .6]); slope = top - lo; ln = np.linalg.norm(slope); tilt = math.degrees(math.atan2(slope[2], slope[1]))
        for k in range(rows):
            t = (k + .5) / rows; wide = (a + 2 * over) * (1 - t) + .6; n = max(1, round(wide / 1.9)); c = lo + slope * t
            for m in range(n):
                if r(0, 1) < broken: continue
                p = c + [(m + .5 - n / 2) * wide / n, 0, .25 + r(-.06, .1)]
                box(P, "planks", color * r(.78, 1.15), R @ p, (wide / n - .07, ln / rows * 1.32, .34), R @ turn(r(-2, 2), tilt - 5), b=.1, j=.06, low=.95)
        beam(P, DARKWOOD, R @ np.array([-a / 2 - over, -b / 2 - over, z - .7]), top, .6)
    beam(P, IRON, top, top + [0, 0, 2.6], .4, mat="metal")

def banner(P, at, yaw, w=3.6, h=11, color=DYE):
    R = turn(yaw); at = np.array(at, float); n = 7; T = []; C = []
    f = lambda i, s: at + R @ np.array([s * w / 2, math.sin(i * .9) * .35 - .12 * i, -h * i / n])
    for i in range(n):
        for s0, s1, c in ((-1, -.72, CLOTH), (-.72, .72, color), (.72, 1, CLOTH)):
            a, b, e, d = f(i, s0), f(i, s1), f(i + 1, s1), f(i + 1, s0)
            if i == n - 1: e = e + [0, 0, 1.4 * abs(s1)]; d = d + [0, 0, 1.4 * abs(s0)]
            for q in ((a, d, e), (a, e, b), (a, e, d), (a, b, e)): T.append(q); C.append([c * (1 - .04 * i)] * 3)
    P.add("cloth", np.array(T), np.array(C))
    beam(P, DARKWOOD, at + R @ np.array([-w / 2 - .6, 0, .1]), at + R @ np.array([w / 2 + .6, 0, .1]), .4)
    o = R @ np.array([0, -.75, 0])                          # the rangers' mark: a flame over a line
    for x, z, s in ((0, -4.3, 1.15), (-.55, -4.9, .7), (.55, -4.9, .7)):
        q = [at + o + R @ np.array(v) for v in ((x - s * .45, -.05, z - s * .5), (x + s * .45, -.05, z - s * .5), (x, -.05, z + s * 1.2))]
        P.add("cloth", np.array([q, q[::-1]]), CLOTH)

def flame(P, at, s):
    for i in range(9):
        a = i / 9 * 6.28; k = r(.35, 1); p = np.array(at) + [math.cos(a) * s * .42 * k, math.sin(a) * s * .42 * k, 0]
        T = S.hull(np.array([p + [r(-.2, .2) * s, r(-.2, .2) * s, 0] for _ in range(5)] + [p + [r(-.2, .2) * s, r(-.2, .2) * s, s * r(1, 1.9) * (1.5 - k)]]))
        P.add("fire", T, FIRE * [1, r(.75, 1.15), 1] if i % 3 else rgb("FFD66B"))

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
    n = 11                                                   # the arch, stone by stone
    for i in range(n):
        a = math.pi * (i + .5) / n; box(P, "stone", PAVE * r(.93, 1.05), (math.cos(a) * 6.3, -8.6, 5.6 + math.sin(a) * 6.6), (2.3, 2.6, 2.1), turn(0, 0, 90 - math.degrees(a) + 90), b=.22, j=.06, low=.95)
    for s in (-1, 1):
        for z in (0, 2.8): box(P, "stone", PAVE, (s * 6.4, -8.6, z + 1.35), (2.6, 2.8, 2.7), b=.25, low=.9)
    box(P, "stone", MASON, (0, 0, 17.4), (31.5, 19, 1.4), b=.4, top=MOSS)
    for i in range(9): box(P, "stone", PAVE * r(.92, 1.05), (0, -5 + i * 1.5, i * .8), (10.4, 1.7, .9), b=.12, low=.95)     # stairs up into the light
    P.add("glow", np.array([[(-6, 7.5, 0), (6, 7.5, 0), (6, 7.5, 15)], [(-6, 7.5, 0), (6, 7.5, 15), (-6, 7.5, 15)]]), rgb("FFC877"))
    lattice(P, (24, 14), (15, 11), 18, 52, 3); planks(P, 19, 12, (0, 0, 29.6), color=PLANK * .85); planks(P, 23, 17, (0, 0, 52.6))
    for a, b in (((-11, -8), (11, -8)), ((-11, 8), (11, 8)), ((-11, -8), (-11, 8)), ((11, -8), (11, 8))): rail(P, a, b, 52.8, 3)
    for x in (-1, 1):
        for y in (-1, 1): beam(P, WOOD, (x * 8.5, y * 6, 52), (x * 8, y * 5.6, 65), 1); beam(P, DARKWOOD, (x * 8.5, y * 6, 60), (x * 5, y * 6, 64.6), .6)
    roof(P, 17, 13, 65, 9); basket(P, 53.2, 1.5); flame(P, (0, 0, 56), 3.6)
    for z in np.arange(18, 52, 1.5): beam(P, ENDS * .8, (7, -8.6 + (z - 18) * .05, z), (9.6, -8.6 + (z - 18) * .05, z), .3)
    for x in (7, 9.6): beam(P, WOOD, (x, -8.6, 17.5), (x, -6.9, 53), .4)
    banner(P, (-9.7, -9.6, 16.2), 0); banner(P, (9.7, -9.6, 16.2), 0)
    for s in (-1, 1): tube(P, "metal", IRON, [(s * 7.8, -10, 9), (s * 7.8, -11.4, 9.4), (s * 7.8, -11.4, 8.4)], .18, 5, 0); lantern(P, (s * 7.8, -11.4, 6.6), True)

def lantern(P, at, lit):
    x, y, z = at; P.add("fire" if lit else "glass", S.hull(S.boxpts(.95, .95, 1.4, .1)) + [x, y, z + .8], rgb("FFC766") if lit else rgb("5C7480"))
    for a in (-1, 1):
        for b in (-1, 1): beam(P, IRON, (x + a * .55, y + b * .55, z), (x + a * .55, y + b * .55, z + 1.65), .16, mat="metal")
    box(P, "metal", IRON, (x, y, z), (1.5, 1.5, .25), b=.05); box(P, "metal", IRON, (x, y, z + 1.75), (1.6, 1.6, .3), b=.05); box(P, "metal", IRON, (x, y, z + 2), (.8, .8, .4), b=.1)

@kit("deck_tower")
def _(P):
    lattice(P, (13, 13), (12, 12), -.6, 12.4, 1); planks(P, 14.6, 14.6, (0, 0, 12.7), broken=.03)
    rail(P, (-7, -7), (7, -7), 12.9, broken=.15); rail(P, (-7, 7), (7, 7), 12.9, broken=.35); rail(P, (-7, -7), (-7, 7), 12.9, broken=.1); rail(P, (7, 3.6), (7, 7), 12.9); rail(P, (7, -7), (7, -2.6), 12.9)
    for x, y, h in ((-6, -6, 25), (6, -6, 24), (-6, 6, 25), (6, 6, 17)): beam(P, WOOD, (x, y, 12), (x * .95, y * .95, h), 1.05)
    beam(P, WOOD, (-7.4, -6, 24.4), (7.4, -6, 23.6), .8); beam(P, WOOD, (-6, -7.4, 24.4), (-6, 7.4, 24.6), .8); beam(P, DARKWOOD, (6, 6, 17), (-6, 1, 24), .7)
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
    Q = Piece(); lattice(Q, (10, 9), (8.6, 8), 0, 38, 4, skip=.15); planks(Q, 9.4, 8.6, (0, 0, 28), broken=.2)
    M = np.array([[0, 0, 1.], [0, 1, 0], [-1, 0, 0]]) @ turn(8)
    P.join(Q, (turn(0, 0, -2.5) @ M, np.array([-19, 0, 4.3])))
    planks(P, 7.6, 31, (-1.5, 0, 9.3), turn(90) @ turn(0, -2), broken=.12)                     # boards still nailed on: walk along the top
    for k in range(7): p = np.array([-19 + r(-2, 1), r(-4, 4), r(0, 7)]); beam(P, WOOD * r(.8, 1), p, p + [r(-5, -2), r(-2, 2), r(-1, 2.5)], r(.5, 1.1))
    for k in range(12): box(P, "planks", PLANK * r(.7, 1), (r(-20, 18), S.rng.choice([-1, 1]) * r(5.4, 8), .2), (r(2.5, 5), 1, .35), turn(r(0, 180), r(-6, 6)))
    planks(P, 4.4, 12, (-14, -8.3, 4.4), turn(8) @ turn(0, 50), broken=.0)                       # the way up

@kit("fallen_cabin")
def _(P):
    Q = Piece(); planks(Q, 10, 10, (0, 0, 0), broken=.12)
    for s in (-1, 1): rail(Q, (-5, s * 5), (5, s * 5), 0, 3, .3)
    for x, y in ((-4.4, -4.4), (4.4, -4.4), (4.4, 4.4)): beam(Q, WOOD, (x, y, 0), (x * .9, y * .9, 9), .9)
    roof(Q, 10, 10, 8.6, 5.5, broken=.16, over=1); basket(Q, .3, 1); P.join(Q, (turn(20, 0, 58), np.array([-2.5, 0, 4.2])))
    for k in range(9): box(P, "planks", DYE * .75 * r(.8, 1.1), (r(-7, 7), r(-7, 7), .2), (1.8, 2.6, .3), turn(r(0, 180), r(-8, 8)))
    for k in range(6): rock(P, "stone", rgb("3A3634"), (r(3, 7), r(-3, 3), .3), (1.5, 1.4, 1.1), 10)

@kit("well")
def _(P):
    for row in range(3):
        n = 13
        for i in range(n):
            if row == 2 and i in (2, 3, 8): continue
            a = (i + row * .5) / n * 6.283; box(P, "stone", PAVE * r(.82, 1.02), (math.cos(a) * 3.9, math.sin(a) * 3.9, .5 + row * 1.12), (1.9, 1.5, 1.06), turn(math.degrees(a) + 90 + r(-3, 3)), b=.2, j=.08, top=MOSS if row == 2 and i % 3 else None)
    c = [(math.cos(a) * 3.4, math.sin(a) * 3.4, 2.5) for a in np.linspace(0, 6.283, 17)]
    P.add("water", np.array([[(0, 0, 2.5), c[i], c[i + 1]] for i in range(16)]), WATER)
    for s in (-1, 1): beam(P, WOOD, (s * 4.7, 0, 0), (s * 4.3, 0, 9), .9); beam(P, DARKWOOD, (s * 4.5, 0, 5.8), (s * 2.3, 0, 8.6), .5)
    tube(P, "wood", WOOD, [(-5.6, 0, 8.7), (5.6, 0, 8.7)], .55, 8, .02, ("wood", ENDS)); tube(P, "cloth", ROPE, [(-.6, 0, 8.7), (-.5, 0, 5.6)], .14, 5, 0)
    tube(P, "wood", PLANK, [(-.5, 0, 4), (-.5, 0, 5.4)], [.7, .85], 9, 0); tube(P, "metal", IRON, [(-.5, 0, 4.9), (-.5, 0, 5.15)], .9, 9, 0)

def standing(name, h, cut):
    @kit(name)
    def _(P):
        w = 5; pts = np.array([(x * w / 2 * k, y * 1.5 * k, z) for x in (-1, 1) for y in (-1, 1) for z, k in ((-1, 1.08), (h * .7, .92))] + [(x * 1.2 + cut, y * 1.1, h + x * cut) for x in (-1, 1) for y in (-1, 1)]) + S.rng.uniform(-.2, .2, (12, 3))
        F = S.hull(pts); T = S.hull(np.concatenate([[p + (m - p) * .12 for p in f] for f, m in zip(F, F.mean(1))])); P.add("stone", T, S.paint(T, MASON * 1.03, top=MOSS, topat=.5))
        for s in (-1, 1):                                    # the old ring's marks, worn, unlit
            for dx, z, dw, dh in ((0, h * .55, .4, h * .34), (-.55, h * .62, 1.1, .35), (.55, h * .46, 1.1, .35)): box(P, "stone", MASON * .52, (dx, s * 1.5, z), (dw, .5, dh), turn(0, s * 2.3), b=.05, low=1)
        for k in range(4): rock(P, "stone", MASON * .9, (r(-3, 3), r(-2, 2), .1), (r(1, 2), r(1, 2), 1), 10, top=MOSS)
standing("stone_a", 8, .5); standing("stone_b", 7, -.6); standing("stone_c", 9, .7)
@kit("stone_d")
def _(P):
    box(P, "stone", MASON, (0, 0, 1.3), (7, 3.4, 2.8), turn(0, 0, 12), b=.5, j=.3, top=MOSS); box(P, "stone", MASON * .92, (-4.3, .6, 1.4), (2.6, 3.2, 3.2), turn(25, 10, -18), b=.5, j=.3, top=MOSS)

def limb(P, mat, color, a, b, r0, r1, n=6, wild=1., sides=7, **k):
    a, b = np.asarray(a, float), np.asarray(b, float); t = np.linspace(0, 1, n)[:, None]
    p = a + (b - a) * t; p[1:-1] += S.rng.uniform(-wild, wild, (n - 2, 3)); tube(P, mat, color, p, r0 + (r1 - r0) * t[:, 0], sides, **k); return p

@kit("blight_tree")
def _(P):
    trunk = [(1, 0, -2), (.5, 0, 4), (-1, .5, 12), (-3.5, 1, 22), (-4, 0, 32), (-1, -1, 42), (1, 0, 50)]
    tube(P, "bark", SICK, trunk, [9.6, 7.2, 5.9, 5.4, 4.8, 3.8, 2.6], 13, .07, low=.6)
    for i in range(11):
        a = i / 11 * 6.283 + r(-.2, .2); d = np.array([math.cos(a), math.sin(a), 0]); far = r(11, 17)
        tube(P, "bark", SICK * r(.85, 1.05), [d * 4.5 + [0, 0, 9], d * 7 + [0, 0, 5], d * far * .75 + [r(-1, 1), r(-1, 1), 2.2], d * far + [r(-2, 2), r(-2, 2), -1.5]], [2.6, 2.3, 1.7, .6], 8, .1)
    for i in range(7):                                       # the wound that feeds the pool
        z = 3 + i * 2.6; x = -6.3 + i * .12 - z * .12; box(P, "acid", ACID, (x + .55 + z * .035, -.6 + math.sin(i * 2) * .7, z), (1.2, 1.5 - .12 * i, 2.8), turn(r(-8, 8), r(-14, 14)), b=.35, j=.25, low=1)
    for s in (-1, 1): tube(P, "bark", SICK * .8, [(-7.6, s * 2.2, 0), (-6.9, s * 2.2, 7), (-6.6, s * 1.9, 14), (-6.9, 0, 22)], [1.2, 1.1, .9, .4], 7, .12)
    for a, z, ln, up in ((200, 30, 26, 12), (165, 38, 28, 12), (240, 38, 24, 14), (120, 44, 22, 14), (290, 40, 20, 14), (20, 46, 18, 12)):
        d = np.array([math.cos(math.radians(a)), math.sin(math.radians(a)), 0]); e = np.array([-3, 0, z]) + d * ln + [0, 0, up]
        p = limb(P, "bark", SICK, (-3, 0, z), e, 2.2, .7, 6, 1.6); leaves(P, PLUM, e + [0, 0, 2], (19, 18, 9), 130, 1.9)
        leaves(P, PLUM, p[3] + d * 1 + [r(-6, 6), r(-6, 6), 4], (12, 13, 7), 70, 1.8)
        for k in range(5): q = e + [r(-6, 6), r(-6, 6), -1]; tube(P, "leaf", PLUM[0] * 1.2, [q, q + [r(-.4, .4), 0, -r(4, 7)], q + [r(-.8, .8), 0, -r(8, 13)]], [.22, .16, .05], 4, 0)
    leaves(P, PLUM, (1, 0, 55), (24, 22, 12), 160, 2)

def root(name, s):
    @kit(name)
    def _(P):
        x = np.linspace(-11, 11, 9); z = 4.2 * np.sin((x + 11) / 22 * np.pi * 1.6 + .25) + 1.3; y = np.sin(x * .3 + s) * 1.4
        tube(P, "bark", SICK, np.stack([x, y, z], 1), np.linspace(.8, 2.7, 9), 9, .1, top=MOSS, topat=.8)
        tube(P, "bark", SICK * .9, np.stack([x[2:], y[2:] + 1.8, z[2:] * .7], 1), np.linspace(.5, 1.4, 7), 7, .12)
        for k in range(5): q = np.array([r(-7, 8), r(-2, 2), 0]); mushroom(P, q, r(.7, 1.3))
root("root_a", 0); root("root_b", 2)

def mushroom(P, at, s):
    at = np.asarray(at, float); tube(P, "cloth", rgb("D9C7CF"), [at, at + [.1 * s, 0, 1.6 * s]], [.32 * s, .24 * s], 6, 0)
    v = np.concatenate([[(math.cos(a) * k, math.sin(a) * k, z) for a in np.arange(8) * .785] for k, z in ((1, 0), (.8, .5), (.35, .8))]) * s
    T = S.hull(v) + at + [.1 * s, 0, 1.5 * s]; P.add("cloth", T, S.paint(T, PLUM[2], low=.75))

@kit("tent")
def _(P):
    A, B, H = 7, 6, 9; n = 6
    f = lambda t, s, u: np.array([-A + 2 * A * u, s * B * t, H * (1 - t) - 1.1 * math.sin(t * 3.14) + .5 * (2 * u - 1) ** 2 * (1 - t)])
    for s in (-1, 1):
        T, C = [], []
        for i in range(n):
            for j in range(8):
                if s == -1 and 2 <= j < 5 and i > 2: continue                        # torn open
                q = [f(i / n, s, j / 8), f((i + 1) / n, s, j / 8), f((i + 1) / n, s, (j + 1) / 8), f(i / n, s, (j + 1) / 8)]
                c = (CLOTH if j % 2 else DYE) * (1 - .05 * i)
                for t in ((0, 1, 2), (0, 2, 3), (0, 2, 1), (0, 3, 2)): T.append([q[k] for k in t]); C.append([c] * 3)
        P.add("cloth", np.array(T), np.array(C))
    for x in (-A - .4, A + .4):
        for s in (-1, 1): beam(P, WOOD, (x, s * B * 1.02, -.3), (x, -s * 1, H + 1.4), .5)
    beam(P, WOOD, (-A - 1.5, 0, H + .1), (A + 1.5, 0, H + .1), .5)
    for k in range(3): box(P, "cloth", [DYE, CLOTH * .8, rgb("9A5A50")][k], (-3 + k * 3.3, 1.5, .45), (2.4, 5.4, .7), turn(r(-6, 6)), b=.25)
    P.join(piece("crate"), (turn(30), np.array([-9, -4, 0])), .8)

@kit("wagon")
def _(P):
    Q = Piece(); planks(Q, 5, 10, (0, 0, 3), turn(90))
    for s in (-1, 1):
        for k in (0, 1.15): box(Q, "planks", PLANK * r(.85, 1), (0, s * 2.6, 3.8 + k), (10.2, .35, 1.05), b=.1)
        for x in (-4.6, 0, 4.6): beam(Q, WOOD, (x, s * 2.9, 2.6), (x, s * 2.9, 5.8), .45)
    beam(Q, WOOD, (5, -1, 2.8), (11, -.6, .8), .5); beam(Q, WOOD, (5, 1, 2.8), (11, .6, .8), .5)
    for k in range(5): tube(Q, "bark", BARK * 1.2, [(-4.4, -1.8 + k * .9, 4), (4, -1.8 + k * .9 + r(-.2, .2), 4)], .5, 7, .06, ("wood", ENDS))
    P.join(Q, (turn(0, 9, 5), np.array([0, 0, .1])))
    def wheel(at, R):
        W = Piece(); tube(W, "wood", WOOD, [(math.cos(a) * 2.2, 0, math.sin(a) * 2.2) for a in np.linspace(0, 6.283, 15)], .32, 6, 0)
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
@kit("oilslick", False)
def _(P):
    a = np.linspace(0, 6.283, 25)[:-1]; k = 1 + .22 * np.sin(a * 3 + 1) + .12 * np.sin(a * 5); c = np.stack([np.cos(a) * k, np.sin(a) * k, 0 * a], 1)
    P.add("oil", np.array([[(0, 0, 0), c[i], c[(i + 1) % 24]] for i in range(24)]), rgb("17131C"))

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
    box(P, "stone", PAVE, (0, 0, 6.5), (3, 3, .7), b=.2); basket(P, 6.9, .55); rock(P, "stone", rgb("37322F"), (0, 0, 7.9), (2, 2, .9), 10)
@kit("lit", False)
def _(P): flame(P, (0, 0, 7.7), 1.5)
@kit("post")
def _(P):
    beam(P, WOOD, (0, 0, -.5), (.2, 0, 8.4), .7); beam(P, WOOD, (-.4, 0, 7.8), (2.6, 0, 8), .5); beam(P, DARKWOOD, (.1, 0, 6), (1.8, 0, 7.8), .35)
    tube(P, "cloth", ROPE, [(2.2, 0, 7.8), (2.2, 0, 7)], .1, 4, 0); lantern(P, (2.2, 0, 5.1), False)
    for k in range(3): rock(P, "stone", MASON, (math.cos(k * 2.1) * .8, math.sin(k * 2.1) * .8, .2), (1.3, 1.2, 1), 10, top=MOSS)
@kit("post_lit")
def _(P):
    P.join(piece("post")); P.g.pop("glass", 0); lantern(P, (2.2, 0, 5.1), True)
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

def cliff(name, w, d, h, n):
    @kit(name)
    def _(P):
        for i in range(n):
            k = 1 - i / n * .55; rock(P, "rock", CLIFF * r(.9, 1.06), (r(-.2, .2) * w, r(-.15, .2) * d, h * (.28 + .3 * i / max(n - 1, 1))), (w * k * r(.65, .95), d * k * r(.8, 1), h * r(.65, .85)), 13, .07, turn(r(0, 90), r(-7, 7), r(-7, 7)), top=MOSS, topat=.6, low=.62)
        for i in range(n + 1): rock(P, "rock", CLIFF * r(.85, 1), (r(-.55, .55) * w, -d * r(.35, .6), h * .06), (w * r(.2, .4), d * r(.25, .45), h * r(.15, .4)), 12, .08, turn(r(0, 90)), top=MOSS, topat=.6, low=.7)
cliff("cliff_a", 22, 15, 26, 3); cliff("cliff_b", 18, 14, 36, 4); cliff("cliff_c", 26, 14, 20, 3); cliff("cliff_d", 16, 13, 46, 4)
for i in range(3):
    @kit("boulder" + "abc"[i])
    def _(P):
        rock(P, "rock", CLIFF * 1.05, (0, 0, 1.6), (6.4, 5.2, 5.4), 13, .08, top=MOSS, topat=.6); rock(P, "rock", CLIFF, (3, -1.6, .6), (3, 2.6, 2.4), 11, .08, top=MOSS)
def tree(name, h, big, col):
    @kit(name)
    def _(P):
        bend = r(-3, 3); path = [(0, 0, -2), (0, .3, 2), (bend * .4, .5, h * .35), (bend, 0, h * .7), (bend * 1.2, -.5, h)]
        tube(P, "bark", BARK, path, [2.9, 1.9, 1.5, 1.15, .8], 9, .07, low=.65)
        for i in range(5): a = i * 1.257 + r(-.2, .2); d = np.array([math.cos(a), math.sin(a), 0]); tube(P, "bark", BARK, [d * 1.2 + [0, 0, 2.4], d * 3.2 + [0, 0, .5], d * 4.6 + [0, 0, -1]], [.9, .7, .2], 6, .1)
        for i in range(6):
            a = i * 1.05 + r(-.3, .3); z = h * r(.62, .85); e = np.array([bend + math.cos(a) * big * .62, math.sin(a) * big * .62, z + h * r(.1, .2)])
            limb(P, "bark", BARK, (bend * .9, 0, z), e, .8, .3, 4, .5, 6); leaves(P, col, e + [0, 0, 1], (big * r(.75, .95), big * r(.75, .95), big * r(.38, .5)), 75, 1.6)
            for k in range(2): q = e + [r(-3, 3), r(-3, 3), -.5]; tube(P, "leaf", col[1], [q, q + [0, 0, -r(3, 7)]], [.2, .05], 4, 0)
        leaves(P, col, (bend * 1.2, 0, h * 1.13), (big * 1.05, big, big * .55), 110, 1.7)
tree("tree_a", 26, 15, GREEN); tree("tree_b", 34, 17, GREEN); tree("tree_c", 24, 13, GREEN)
def pine(name, h, w):
    @kit(name)
    def _(P):
        tube(P, "bark", BARK, [(0, 0, -2), (0, 0, h * .5), (.4, 0, h * .95)], [1.4, .9, .2], 7, .05)
        for i in range(8):
            t = i / 8; z = h * (.2 + .76 * t); R = w * (1 - t) ** .9 + .8; n = 9; ph = r(0, 1); T = []; C = []
            for k in range(n):
                a0, a1, am = ((k + q) / n * 6.283 + ph for q in (0, 1, .5)); k0 = r(.85, 1.1)
                tip = np.array([math.cos(am) * R * k0, math.sin(am) * R * k0, z - h * .07]); u, v = (np.array([math.cos(a) * R * .55, math.sin(a) * R * .55, z + h * .005]) for a in (a0, a1)); top = np.array([.2 * t, 0, z + h * .15]); low = np.array([0, 0, z + .01 * h])
                T += [[u, tip, top], [tip, v, top], [tip, u, low], [v, tip, low]]; c = GREEN[1] * (.82 + .3 * t); C += [[c, GREEN[2] * .92, c * .8]] + [[GREEN[2] * .92, c, c * .8]] + [[GREEN[0]] * 3] * 2
            P.add("leaf", np.array(T), np.clip(C, 0, 1))
pine("pine_a", 40, 10); pine("pine_b", 30, 8.5)
@kit("giant", False)
def _(P):
    tube(P, "bark", rgb("56696C"), [(0, 0, -6), (0, 0, 6), (1, 0, 50), (-2, 0, 110)], [15, 10, 7.5, 6], 11, .08)
    for i in range(6): a = i * 1.05; d = np.array([math.cos(a), math.sin(a), 0]); tube(P, "bark", rgb("56696C"), [d * 6 + [0, 0, 14], d * 13 + [0, 0, 4], d * 21 + [0, 0, -4]], [4, 3, 1], 7, .1); e = d * r(24, 34) + [0, 0, r(72, 100)]; limb(P, "bark", rgb("56696C"), (0, 0, r(60, 80)), e, 3, 1, 5, 3); leaves(P, GREEN, e, (44, 40, 17), 90, 4)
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
G2 = [rgb("3B7A5C"), rgb("5BA36C"), rgb("A5D680")]
tuft("grass_a", 13, 1.9, G2); tuft("grass_b", 18, 2.8, G2); tuft("grass_c", 9, 1.2, G2)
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
        p = np.array([r(-1.3, 1.3), r(-1.3, 1.3), r(1.1, 1.8)]); c = [rgb("F3E9C8"), rgb("E8C9D6")][i % 2]; T = []
        for k in range(5): a, b = k * 1.257, k * 1.257 + .9; t = [p, p + [math.cos(a) * .42, math.sin(a) * .42, .14], p + [math.cos(b) * .42, math.sin(b) * .42, .14]]; T += [t, t[::-1]]
        P.add("leaf", np.array(T), c); tube(P, "leaf", GREEN[1], [p * [.8, .8, 0], p], .05, 3, 0)
@kit("shrooms", False)
def _(P):
    for i in range(6): mushroom(P, (r(-1.6, 1.6), r(-1.6, 1.6), -.1), r(.35, 1.1))
@kit("pebbles", False)
def _(P):
    for i in range(6): rock(P, "stone", MASON * r(.85, 1.1), (r(-1.8, 1.8), r(-1.8, 1.8), .05), (r(.4, 1.1), r(.4, 1), r(.3, .7)), 9)
@kit("bubbles", False)
def _(P):
    for i in range(5): k = r(.4, 1.1); P.add("acid", S.ico(1) * k * [1, 1, .7] + [r(-2, 2), r(-2, 2), 0], ACID)

MADE = {}
def piece(name):
    if name not in MADE:
        old = S.rng; S.seed(sum(ord(c) * (i + 3) for i, c in enumerate(name))); P = Piece(); KIT[name][0](P); MADE[name] = P; S.rng = old
    return MADE[name]

# ---------------------------------------------------------------- ground
def ground():
    P = Piece(); g = S.rng; pts = []
    for x in np.arange(-150, 151, 2.4):
        for y in np.arange(-150, 151, 2.4):
            e = L.edge(x, y)
            if e < 1.1 or (e < 1.5 and g.random() < .3) or g.random() < .07: pts.append((x + g.uniform(-.8, .8), y + g.uniform(-.8, .8)))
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
    def col(base, sel, lit, k=.05): v = base * np.ones((sel.sum(), 3)); w = np.clip(patch[sel] * .5, -1, 1)[:, None]; v = np.where(w > 0, v + (lit - v) * w * .55, v * (1 + w * .16)); return np.repeat((v * (1 + g.uniform(-k, k, sel.sum()))[:, None])[:, None], 3, 1)
    P.add("earth", T[road], col(rgb("77694F"), road, rgb("80775A"))); sick = track & (d < 17.6)
    P.add("earth", T[track & ~sick], col(EARTH, track & ~sick, EARTH * 1.15)); P.add("earth", T[sick], col(rgb("6E5A4B"), sick, rgb("5F6A3C")))
    gr = ~road & ~track; far = L.edge(c[:, 0], c[:, 1]) > 1.05; P.add("grass", T[gr & ~far], col(GRASS, gr & ~far, rgb("7FB868"))); P.add("grass", T[far], col(GRASS * .85, far, GRASS))
    # paving: cut from cells, each stone with a slanted edge, some missing
    s = []
    for x in np.arange(-20, 20.1, 2.9):
        for y in np.arange(-66, 60, 2.9):
            if L.road(x, y) > -3: s.append((x + g.uniform(-.85, .85), y + g.uniform(-.85, .85)))
    V = Voronoi(np.array(s))
    for i, reg in enumerate(V.point_region):
        v = V.regions[reg]
        if -1 in v or len(v) < 3: continue
        v = V.vertices[v]; m = v.mean(0); k = L.road(*m)
        if abs(v - m).max() > 3.4 or k < .3 or np.hypot(*(m - L.WELL)) < 4 or L.edge(*m) > 1.12: continue
        if g.random() < (.3 if k < 2 else .07): continue
        a = m + (v - m) * .93; b = m + (v - m) * .8; za, zb = L.height(a[:, 0], a[:, 1]), L.height(b[:, 0], b[:, 1]); up = g.uniform(.12, .32)
        Q = S.hull(np.concatenate([np.c_[a, za - .5], np.c_[a, za + up - .13], np.c_[b, zb + up]])); warm = PAVE * g.uniform(.84, 1.06) if g.random() > .12 else MASON * .9
        P.add("pave", Q, S.paint(Q, warm, vary=.02, low=.9))
    # the poisoned pool
    a = np.linspace(0, 6.283, 41)[:-1]; k = 11.6 + 1.1 * np.sin(a * 3) + .7 * np.sin(a * 5 + 1); z = -1.35; R = np.stack([L.ACID[0] + np.cos(a) * k, L.ACID[1] + np.sin(a) * k, 0 * a + z], 1); M = np.array([*L.ACID, z]); H = M + (R - M) * .72
    for i in range(40):
        j = (i + 1) % 40; P.add("acid", np.array([[M, H[i], H[j]]]), rgb("8FE62E")); P.add("acid", np.array([[H[i], R[i], R[j]], [H[i], R[j], H[j]]]), rgb("C6FF63"))
    return P

def place():
    S.seed(11)
    for n, (x, y, w, d, h, t) in L.BOXES.items():
        k = {"logs_a": "logs", "logs_b": "logs", "crates_a": "crates", "crates_b": "crates", "lamp_l": "lamp", "lamp_r": "lamp", "boulder": "bouldera"}.get(n, n)
        z = float(L.height(x, y)); z = float(L.height(x, 57)) if n == "exit_tower" else z
        put(k, x, y, z, t if n != "wall_c" else t + 90, sink=.3 if k not in ("exit_tower", "deck_tower", "deck_ramp") else 0)
    put("oilslick", -27, 11, float(L.height(-27, 11)) + .34, 0, 5.4)
    for i, (x, y) in enumerate(((-9.5, -32), (10, -15), (-20, 3), (14.5, 25), (-9, 40), (10, 47), (-10, 50))): put("post_lit" if i > 2 else "post", x, y, yaw=180 if x > 0 else 0)
    boxes = L.BOXES; clear = lambda x, y, m: all(L.outside(b, x, y) > m for b in boxes.values())
    # cliffs: two rings, higher behind, open where the way on is
    for ring, (e, n, s0, s1) in enumerate(((1.13, 30, .85, 1.15), (1.42, 26, 1.1, 1.55))):
        for i in range(n):
            a = i / n * 6.283 + r(-.05, .05); k = (abs(math.cos(a) / L.RX) ** 3 + abs(math.sin(a) / L.RY) ** 3) ** (-1 / 3) * e; x, y = math.cos(a) * k, math.sin(a) * k
            if y > 0 and abs(x) < (22 if ring == 0 else 10): continue
            if ring == 0 and 40 < x and 4 < y < 26: continue
            put(["cliff_c", "cliff_a", "cliff_b", "cliff_a", "cliff_c", "cliff_d"][(i * 5 + ring * 3) % 6], x, y, float(L.height(x, y)) - 2 - 6 * ring * 0, math.degrees(a) - 90 + r(-14, 14), r(s0, s1))
    put("cliff_d", 25, 72, 0, 12, 1.1); put("cliff_b", -25, 72, 0, -10, 1.2); put("cliff_d", -8, 92, 2, 0, 1.2); put("cliff_b", 12, 92, 2, 0, 1.3)
    for x, y, a in ((-61, 26, 84), (-60, -30, 98), (56, -48, -140), (-30, 59, 8), (31, 59, -6), (-22, -62, 176), (24, -61, 184)): put("palisade", x, y, yaw=a, sink=.5)
    # trees on the cliffs, then the forest behind in the haze
    for i in range(46):
        a = i / 46 * 6.283 + r(-.06, .06); k = r(1.32, 1.8); q = (abs(math.cos(a) / L.RX) ** 3 + abs(math.sin(a) / L.RY) ** 3) ** (-1 / 3) * k; x, y = math.cos(a) * q, math.sin(a) * q
        if abs(x) < 17 and y > 0: continue
        sick = math.hypot(x - 60, y - 14) < 45; put("tree_c" if sick and i % 3 else ["tree_a", "pine_a", "tree_b", "pine_b"][i % 4], x, y, float(L.height(x, y)) + r(3, 14), r(0, 360), r(.85, 1.3), solid=False)
    for i in range(15): a = i / 15 * 6.283 + .2; d = r(150, 215); put("giant", math.cos(a) * d, math.sin(a) * d, -8, r(0, 360), r(.9, 1.4))
    put("far_tower", -98, 92, 24, 25, 1.3); put("far_tower", 92, 104, 22, -20, 1.2); put("far_tower", -112, -20, 26, 10, 1.15)
    # small plants: thick at the walls and round every object, none on the stone
    N = 0
    while N < 640:
        x, y = r(-64, 64), r(-62, 62); e = L.edge(x, y)
        if e > 1.06 or L.road(x, y) > -.4 or not clear(x, y, .3): continue
        t = L.track(x, y); acid = math.hypot(x - L.ACID[0], y - L.ACID[1]); d = min(L.outside(b, x, y) for b in boxes.values())
        if t > 0 and (acid > 18 or acid < 12.6): continue
        if r(0, 1) > .35 + .5 * (d < 4) + .5 * (e > .86): continue
        if acid < 22: k = S.rng.choice(["shrooms", "shrooms", "bush_plum", "pebbles", "grass_c"])
        else: k = S.rng.choice(["grass_a", "grass_b", "grass_c", "fern", "flowers", "pebbles", "bush"], p=[.27, .25, .17, .1, .09, .06, .06])
        if k in ("bush", "bush_plum") and (e < .8 and d > 3.5): k = "grass_b"
        put(k, x, y, yaw=r(0, 360), scale=r(.75, 1.3)); N += 1
    for i in range(6): a = i * 1.05; put("bubbles", L.ACID[0] + math.cos(a) * r(3, 9), L.ACID[1] + math.sin(a) * r(3, 9), -1.4, r(0, 360), r(.6, 1.2))

ROBLOX = {"stone": "Slate", "pave": "Slate", "rock": "Rock", "wood": "Wood", "bark": "Wood", "planks": "WoodPlanks", "metal": "Metal", "cloth": "Fabric", "leaf": "SmoothPlastic",
          "earth": "Ground", "grass": "Grass", "fire": "Neon", "glow": "Neon", "acid": "Neon", "water": "Glass", "glass": "Glass", "oil": "SmoothPlastic"}
def write(out="out"):
    """Roblox axes: x, z up as y, -y as z. Each mesh is centred on its own box."""
    os.makedirs(out, exist_ok=True); [os.remove(f"{out}/{f}") for f in os.listdir(out) if f.endswith(".tri")]
    meshes, parts, tris = {}, [], 0
    def save(name, P):
        L_ = []
        for m, (V, N, C) in P.arrays().items():
            for k in range(0, len(V), 9000):
                v, n, c = (q[k:k + 9000] for q in (V, N, C)); v = np.stack([v[..., 0], v[..., 2], -v[..., 1]], -1); n = np.stack([n[..., 0], n[..., 2], -n[..., 1]], -1)
                lo, hi = v.min((0, 1)), v.max((0, 1)); size = np.maximum(hi - lo, .05); mid = (lo + hi) / 2; f = f"{name}_{m}" + (f"_{k // 9000}" if k else "")
                with open(f"{out}/{f}.tri", "wb") as h: h.write(np.uint32(len(v)).tobytes()); h.write(np.float32(v - mid).tobytes()); h.write(np.float32(n).tobytes()); h.write(np.uint8(np.clip(c, 0, 1) * 255).tobytes())
                meshes[f] = dict(mat=m, tris=len(v)); L_.append((f, mid, size))
        return L_
    cache = {}
    for p in [dict(piece="ground", at=(0, 0, 0), yaw=0, scale=1, solid=False)] + PUT:
        n = p["piece"]
        if n not in cache: cache[n] = save(n, ground() if n == "ground" else piece(n))
        a = math.radians(p["yaw"]); ca, sa = math.cos(a), math.sin(a); x, y, z = p["at"]
        for f, mid, size in cache[n]:
            q = mid * p["scale"]; pos = (x + q[0] * ca + q[2] * sa, z + q[1], -y - q[0] * sa + q[2] * ca)
            parts.append(dict(mesh=f, piece=n, pos=[round(float(v), 3) for v in pos], yaw=round(p["yaw"], 2), size=[round(float(v) * p["scale"], 3) for v in size], solid=bool(p["solid"]))); tris += meshes[f]["tris"]
    xs = list(range(-72, 73, 3)); H = [[round(float(L.height(x, y)), 2) for y in xs] for x in xs]
    json.dump(dict(materials=ROBLOX, meshes=meshes, parts=parts, boxes={k: [*v, float(L.height(v[0], v[1]))] for k, v in L.BOXES.items()}, heights=dict(start=-72, step=3, z=H),
        enemies=[[x, float(L.height(x, y)), -y] for x, y in L.ENEMY_SPAWNS], spawn=[L.SPAWN[0], float(L.height(*L.SPAWN)), -L.SPAWN[1]]), open(f"{out}/scene.json", "w"))
    print(len(meshes), "meshes", len(parts), "parts", tris, "triangles", sum(m["tris"] for m in meshes.values()), "unique")

if __name__ == "__main__":
    place(); write()
