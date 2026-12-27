"""The shapes of cliffs, boulders and giants, as solid blocks in a grid of cells. bake.py turns them into meshes with pictures."""
import math
import numpy as np
from scipy import ndimage as nd
import solid as S
from bake import Grid, planes, solid

def cliff(w, d, h, n):
    """A few big ledges that lean on each other. Each one is set back from the one below and hangs over it a little."""
    def make(rng):
        G = Grid((-w * .68, -d * .74, -h * .1), (w * .68, d * .74, h * 1.12), max(w, h) / 150); soft = .035 * min(w, d)
        for i in range(n):                                   # masses side by side, bent round the core
            a = (i + .5) / n * 6.283 + rng.uniform(-.2, .2); x, y = math.cos(a) * w * .29, math.sin(a) * d * .27; tall = h * rng.uniform(.6, 1.02); z = -h * .1; k = 1.; hw = np.array([w * rng.uniform(.19, .27), d * rng.uniform(.2, .29)])
            while z < tall - h * .06:
                up = min(h * rng.uniform(.24, .46), tall - z); up = tall - z if tall - z - up < h * .12 else up
                N, D = planes((x + rng.uniform(-.02, .02) * w, y + rng.uniform(-.02, .02) * d, z + up / 2), (*(hw * k), up * .54), rng, 5, .13); G.block(N, D, soft); z += up * .96; k *= rng.uniform(.76, .95); x *= .93; y *= .93
        N, D = planes((0, 0, h * .32), (w * .27, d * .27, h * .42), rng, 3, .08); G.block(N, D, soft)
        for i in range(n + 3): a = rng.uniform(0, 6.283); q = rng.uniform(.06, .13) * w; N, D = planes((math.cos(a) * w * rng.uniform(.46, .56), math.sin(a) * d * rng.uniform(.46, .58), q * .4), (q, q * rng.uniform(.7, 1), q * rng.uniform(.6, .95)), rng, 6, .3); G.block(N, D, soft * .7)
        G.facet(w * .2, .034 * w, 3, (1, 1, 1.5)); G.facet(w * .085, .012 * w, 4); G.f += .006 * w * G.noise(w * .14, 1); return G
    return make

def boulder(parts, v):
    def make(rng):
        lo = np.min([np.subtract(c, np.array(s) * .62) for c, s in parts], 0); hi = np.max([np.add(c, np.array(s) * .62) for c, s in parts], 0); G = Grid(lo, hi, v)
        for c, s in parts: N, D = planes(np.array(c, float), np.array(s) / 2, rng, 9, .22, (.62, .86)); G.block(N, D, .16 * min(s))
        G.facet(1.9, .26, 3); G.f += .04 * G.noise(1.6, 1); return G
    return make

def carved(P, mats, v, melt=.6, wide=2., deep=.12, blocks=None):
    """Take parts out of a piece and hew them into one stone."""
    T, C = (np.concatenate([l[i] for m in mats for l in P.g.get(m, [])]) for i in (0, 2)); cut = np.concatenate([l[0] for l in P.g["cut"]]) if "cut" in P.g else None
    for m in (*mats, "cut"): P.g.pop(m, None)
    def make(rng):
        G = solid(T, C, v, melt, cut); G.facet(wide, deep, 5); G.facet(wide * 2.4, deep * 1.7, 6)
        if blocks:                                           # cut blocks that have shifted over the ages: some stand out, some sank, a few lost a corner
            hh, ww = blocks; x = np.where(np.abs(G.f) < 6 * v); p = np.stack([G.ax[i][x[i]] for i in range(3)], -1); g = np.gradient(nd.gaussian_filter(G.f, 2)); side = np.abs(g[0][x]) > np.abs(g[1][x]); row = np.floor(p[:, 2] / hh); a = np.where(side, p[:, 1], p[:, 0]) / ww + (row % 2) * .5 + .13 * np.sin(row * 7.3); luck = np.sin(row * 12.9898 + np.floor(a) * 78.233 + side * 37.7) * 43758.5453; luck -= np.floor(luck)
            edge = np.minimum(.5 - np.abs(p[:, 2] / hh - row - .5), (.5 - np.abs(a - np.floor(a) - .5)) * ww / hh) * hh; G.f[x] += (luck - .5) * .42 + .22 * np.clip(1 - edge / .28, 0, 1) + (luck > .9) * .5 * np.clip(1 - edge / 1.1, 0, 1); G.f = nd.gaussian_filter(G.f, .5)
        return G
    return make, T.round(3).tobytes() + C.round(2).tobytes() + (b"" if cut is None else cut.round(3).tobytes()) + repr((v, melt, wide, deep, blocks, 2)).encode()
