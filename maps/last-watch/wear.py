"""The second pass over plain surfaces: rock layers, cracks, chips, hanging moss and bark grooves.
Everything is a thin painted shape cut to fit the flat face under it, so nothing sticks out past an edge."""
import math
from collections import defaultdict
import numpy as np
from scipy.spatial import ConvexHull
from solid import card, unit

def clip(poly, n, d):
    """Keep the part of a flat polygon where p . n <= d."""
    out = []
    for a, b in zip(poly, np.roll(poly, -1, 0)):
        x, y = a @ n - d, b @ n - d
        if x <= 0: out.append(a)
        if (x < 0 < y) or (y < 0 < x): out.append(a + (b - a) * x / (x - y))
    return np.array(out)
def inside(poly, face):
    """Cut one convex polygon to another. Both run counterclockwise."""
    for a, b in zip(face, np.roll(face, -1, 0)):
        e = b - a; n = np.array([e[1], -e[0]])
        if len(poly) < 3: break
        poly = clip(poly, n, a @ n)
    return poly

class Face:
    """Neighbouring triangles in one plane, as one flat polygon."""
    def __init__(self, T, C, n):
        P = T.reshape(-1, 3); up = np.array([0, 0, 1.]) if abs(n[2]) < .95 else np.array([0, 1., 0])
        self.n = n; self.u = unit(np.cross(up, n)); self.v = np.cross(n, self.u); self.o = P.mean(0)
        q = np.c_[(P - self.o) @ self.u, (P - self.o) @ self.v]; self.poly = q[ConvexHull(q, qhull_options="QJ").vertices]
        self.area = .5 * abs(np.sum(np.cross(np.c_[q[1::3] - q[::3], np.zeros(len(q) // 3)], np.c_[q[2::3] - q[::3], np.zeros(len(q) // 3)])[:, 2]))
        x, y = self.poly.T; self.convex = .5 * abs(x @ np.roll(y, -1) - y @ np.roll(x, -1)) < self.area * 1.03 + 1e-6
        self.fit = np.linalg.lstsq(np.c_[q, np.ones(len(q))], C.reshape(-1, 3), rcond=1e-4)[0]; self.lo, self.hi = C.min((0, 1)), C.max((0, 1)); self.color = C.mean((0, 1))
    def shade(self, q): return np.clip(np.c_[q, np.ones(len(q))] @ self.fit, self.lo, self.hi)

def faces(T, C):
    e1, e2 = T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]; N = np.cross(e1, e2); ok = np.linalg.norm(N, axis=1) > 1e-7; N = unit(N)
    root = list(range(len(T))); edges = defaultdict(list)
    def top(i):
        while root[i] != i: root[i] = root[root[i]]; i = root[i]
        return i
    K = np.round(T * 2000).astype(np.int64)
    for i in range(len(T)):
        k = [tuple(p) for p in K[i]]
        for a, b in ((0, 1), (1, 2), (2, 0)): edges[frozenset((k[a], k[b]))].append(i)
    for own in edges.values():
        for i in own[1:]:
            if ok[i] and ok[own[0]] and N[i] @ N[own[0]] > .9998: root[top(i)] = top(own[0])
    sets = defaultdict(list)
    for i in range(len(T)):
        if ok[i]: sets[top(i)].append(i)
    made, owner = [], {}
    for own in sets.values():
        parts = [own]; f = Face(T[own], C[own], N[own[0]])
        if not f.convex and len(own) > 1: parts = [[i] for i in own]
        for p in parts:
            f = f if len(p) == len(own) else Face(T[p], C[p], N[p[0]])
            for i in p: owner[i] = len(made)
            made.append(f)
    beside = [(a, b, k) for k, own in edges.items() for a in own for b in own if a != b and a in owner and b in owner and owner[a] != owner[b]]
    return made, owner, beside

def green(c): return (c[1] > c[0] * 1.22) & (c[1] > c[2] * 1.12)

def wear(P, mat, scale, rng, layers=False, dirt=0.):
    """Add the second pass to one material of a piece. scale: how big the piece stands in the world.
    dirt: how high the damp, dark foot of it reaches, in studs."""
    T, N, C = (np.concatenate([l[i] for l in P.g[mat]]) for i in range(3)); s = 1 / scale; r = rng.uniform
    F, owner, beside = faces(T, C); tris, cols, nor = [], [], []
    wide = np.array([f.area * scale / max(np.ptp(f.poly, 0).max(), 1e-6) for f in F]); near = defaultdict(float)
    for a, b, _ in beside: near[owner[a]] = max(near[owner[a]], F[owner[b]].area)
    k = np.ones(len(T))                                      # worn edges: every narrow slant is paler than the faces beside it
    for i, o in owner.items():
        if wide[o] < (1.6 if layers else .55) and near[o] > F[o].area * 1.6 and not green(F[o].color): k[i] = r(.97, 1.09)
    C = C * k[:, None, None]
    for i, o in owner.items():                               # rain washes the top of every block and leaves the foot of it dark
        f = F[o]
        if mat != "bark" and abs(f.n[2]) < .75 and f.v[2] > .3 and not green(f.color) and (mat == "rock" or np.ptp(f.poly[:, 1]) < 3.5): v = (T[i] - f.o) @ f.v; lo, hi = f.poly[:, 1].min(), f.poly[:, 1].max(); C[i] = C[i] * (.74 + .4 * np.clip((v - lo) / max(hi - lo, 1e-6), 0, 1))[:, None]
    P.g[mat] = [(T, N, np.clip(C, 0, 1))]
    def lay(f, q, tone, lift):
        if len(q) < 3 or not f.convex: return
        q = inside(q, f.poly)
        if len(q) < 3: return
        p = f.o + q[:, :1] * f.u + q[:, 1:] * f.v + f.n * lift * s; c = f.shade(q) * tone if np.ndim(tone) == 0 else np.tile(tone, (len(q), 1))
        for k in range(1, len(q) - 1):
            t = p[[0, k, k + 1]]
            if np.linalg.norm(np.cross(t[1] - t[0], t[2] - t[0])) > .004 * s * s: tris.append(t); cols.append(c[[0, k, k + 1]]); nor.append([f.n] * 3)
    def dab(f, at, way, long, wide, tone, lift):
        a = np.arange(7) / 7 * 6.283; side = np.array([-way[1], way[0]]); k = r(.7, 1.15, 7)[:, None]
        q = at + (np.cos(a)[:, None] * way * long / 2 + np.sin(a)[:, None] * side * wide / 2) * k; h = ConvexHull(q); lay(f, q[h.vertices], tone, lift)
    def spot(f): w = rng.dirichlet(np.ones(len(f.poly)) * .8); return w @ f.poly
    tilt = unit(np.array([.07, .05, 1.]))
    if layers:                                               # the same leaning layers run through the whole cliff
        z = T.reshape(-1, 3) @ tilt; at = z.min() + r(1, 3) * s; bands = []
        while at < z.max(): t = r(.7, 4) * s; bands.append((at, at + t, [.8, .87, 1.1, 1.17][rng.integers(4)])); at += t + r(2, 7) * s
    for f in F:
        A = f.area * scale * scale; mossy = green(f.color)
        if A < (5 if layers else 1.2): continue
        if mossy:                                            # clumps on the moss
            for _ in range(min(int(A * (.03 if layers else .12) + r(0, 1)), 5 if layers else 14)): dab(f, spot(f), unit(rng.normal(size=2)), r(.8, 2.6) * s, r(.5, 1.4) * s, [.84, 1.14, 1.22][rng.integers(3)], .04)
            continue
        if mat == "bark":                                    # long grooves, following the trunk
            for _ in range(min(int(A * .1 + r(0, 1)), 7)): dab(f, spot(f), unit(np.array([r(-.1, .1), 1.])), r(2, 9) * s, r(.15, .5) * s, [.66, .74, 1.2, 1.3][rng.integers(4)], .04)
            continue
        if layers and abs(f.n[2]) < .85:
            g = np.array([f.u @ tilt, f.v @ tilt]); o = f.o @ tilt; hgt = f.poly @ g + o
            for a, b, tone in bands:
                if b < hgt.min() or a > hgt.max(): continue
                w = np.array([-g[1], g[0]]); wob = r(-.05, .05); g2 = g + w * wob
                lay(f, clip(clip(f.poly, g2, b - o), -g2, o - a), tone * r(.96, 1.04), .05)
        if dirt and abs(f.n[2]) < .8 and f.v[2] > .3:        # damp foot, then streaks that ran down with the rain
            for top_, tone in ((dirt * r(.8, 1.2), .8), (dirt * r(.35, .5), .74)):
                g = np.array([r(-.12, .12), f.v[2]]); lay(f, clip(f.poly, g, top_ * s - f.o[2]), tone, .03 if tone == .8 else .045)
        if mat in ("wood", "planks"):                        # splits along the grain and dark nail heads
            q = f.poly - f.poly.mean(0); way = np.linalg.svd(q, full_matrices=False)[2][0]
            for _ in range(min(int(A * .16 + r(0, 1)), 4)): dab(f, spot(f), way, r(1.2, 4.5) * s, r(.07, .2) * s, [.55, .7, 1.22][rng.integers(3)], .03)
            continue
        big = 1 if A < 60 else 1.7                           # brush marks, larger on larger faces
        for _ in range(min(int(A * (.004 if layers else .006) + r(0, 1)), 3 if layers else 6)): dab(f, spot(f), unit(np.array([1., r(-.35, .35)])), r(.8, 3) * big * s, r(.25, .8) * big * s, [.84, .9, 1.1, 1.16][rng.integers(4)], .07)
        if A > 6 and r(0, 1) < (.3 if layers else .15):      # a crack that starts at an edge and thins out
            p = f.poly[rng.integers(len(f.poly))]; aim = unit(spot(f) - p); wide = r(.12, .26) * big * s
            for k in range(rng.integers(3, 6)):
                step = unit(aim + rng.normal(size=2) * .45) * r(.7, 1.8) * big * s; side = np.array([-step[1], step[0]]) / np.linalg.norm(step); w2 = wide * .68
                q = np.array([p + side * wide / 2, p - side * wide / 2, p + step - side * w2 / 2, p + step + side * w2 / 2]); h = ConvexHull(q, qhull_options="QJ"); lay(f, q[h.vertices], .5, .11); p, wide = p + step, w2
    done = set()
    for a, b, k in beside:                                   # moss hangs over the edge in ragged tongues
        f, m = F[owner[a]], F[owner[b]]
        if (owner[a], k) in done or green(f.color) or not green(m.color) or abs(f.n[2]) > .8 or f.area * scale * scale < 2 or m.color.mean() < .24: continue
        done.add((owner[a], k)); e = [((np.array(p) / 2000 - f.o) @ f.u, (np.array(p) / 2000 - f.o) @ f.v) for p in k]
        if len(e) < 2: continue
        e = np.array(e); L = np.linalg.norm(e[1] - e[0]); n = max(1, int(L / s / (5 if layers else 2.6))); 
        if n > 40: n = 40
        for i in range(n):                                   # a ragged fringe that starts on top and hangs down, now and then with a long strand
            wide = L / n * 1.45; tall = wide * r(.55, 1.05) * (.8 if layers else 1); q = e[0] + (e[1] - e[0]) * (i - .22) / n; along = unit(e[1] - e[0]); way = along[0] * f.u + along[1] * f.v; fall = -unit(f.v - way * (f.v @ way) * .4); c = f.o + q[0] * f.u + q[1] * f.v + f.n * r(.1, .2) * s
            if way @ np.cross(fall, f.n) < 0: c = c + way * wide; way = -way
            tone = m.color * r(.95, 1.25); card(P, "fringe", c - fall * tall * .14, way * wide, fall * tall, (tone * 1.12, tone * .8), unit(f.n + [0, 0, .5]))
            if r(0, 1) < (.2 if layers else .16) and L > 1.2 * s: k = r(2.2, 4) * s * (2 if layers else 1); card(P, "strand", c + f.n * .1 * s, way * k * .55, fall * k * r(1, 1.6), (tone, tone * .75), unit(f.n + [0, 0, .5]))
    if tris: P.g[mat].append((np.array(tris), np.array(nor), np.clip(cols, 0, 1)))
