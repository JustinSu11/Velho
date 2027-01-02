"""Stone and cliffs with their own painted pictures, the way finished games do it: a fine shape in a grid of cells,
a light mesh around it, and a color and a bump picture for that mesh (no seams, no texture that jumps from triangle to triangle).
Finished stones are kept in baked/, so a computer without scikit-image and xatlas can still build the map."""
import hashlib, io, os
import numpy as np
from PIL import Image
from scipy import ndimage as nd
import solid as S
try:
    from skimage.measure import marching_cubes
    import fast_simplification, xatlas
except ImportError: xatlas = None                            # then everything is read from baked/

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "baked")
SIZE = 1024                                                  # the largest picture Roblox takes
PAGES = {}                                                   # material name of a page -> (color, bumps), for build.write

# ---------------------------------------------------------------- noise that repeats in space, read at any point
M = 96
_g = np.random.default_rng(41)
def _volume(soft):
    n = nd.gaussian_filter(_g.random((M, M, M)), soft, mode="wrap"); n = (n - n.mean()) / n.std(); return np.clip(n * .5, -1.4, 1.4).astype(np.float32)
VOL = None
def noise(p, wide, k=0, stretch=(1, 1, 1)):
    """About -1 to 1. wide: studs across one bump."""
    global VOL
    if VOL is None: VOL = [_volume(3.) for _ in range(4)]
    q = (np.asarray(p, np.float32) / (np.array(stretch, np.float32) * wide) * 8 + 17.3 * (k + 1)) % M
    return nd.map_coordinates(VOL[k % 4], q.T, order=1, mode="grid-wrap")
def fbm(p, wide, k=0, stretch=(1, 1, 1), n=3): return sum(noise(p, wide * .5 ** i, k + i, stretch) * .55 ** i for i in range(n)) / 1.5
def step(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

CELLS = {}
def chisel(p, wide, k=0, stretch=(1, 1, 1)):
    """Flat facets as a chisel leaves them. Gives each point the height of its own slanted plane, and how near the next facet is."""
    from scipy.spatial import cKDTree
    st = np.array(stretch, float) * wide
    if (wide, k, stretch) not in CELLS: g = np.random.default_rng(90 + k); lo, hi = np.array([-30, -30, -10.]) / st, np.array([30, 30, 56.]) / st; n = int(np.prod(hi - lo)); CELLS[(wide, k, stretch)] = (cKDTree(g.uniform(lo, hi, (n, 3))), S.unit(g.normal(size=(n, 3))), g.uniform(-1, 1, n))
    tree, tilt, tone = CELLS[(wide, k, stretch)]; d, i = tree.query(np.asarray(p) / st, 2, workers=-1); a = i[:, 0]
    return ((p / st - tree.data[a]) * tilt[a]).sum(1) + .35 * tone[a], (d[:, 1] - d[:, 0]) * wide, tone[a]

# ---------------------------------------------------------------- shapes as distances: below 0 is inside
class Grid:
    def __init__(self, lo, hi, v):
        self.v = v; self.lo = np.asarray(lo, float) - 4 * v; self.n = np.ceil((np.asarray(hi, float) + 4 * v - self.lo) / v).astype(int); self.f = np.full(self.n, 1e3, np.float32); self.src = None
        self.ax = [(self.lo[i] + (np.arange(self.n[i]) + .5) * v).astype(np.float32) for i in range(3)]
    def points(self): return np.stack(np.meshgrid(*self.ax, indexing="ij"), -1).reshape(-1, 3)
    def noise(self, wide, k=0, stretch=(1, 1, 1)):
        """Worked out on every second cell, then filled in."""
        m = [a[::2] for a in self.ax]; q = np.stack(np.meshgrid(*m, indexing="ij"), -1).reshape(-1, 3); c = noise(q, wide, k, stretch).reshape([len(a) for a in m])
        return nd.zoom(c, [n / s for n, s in zip(self.n, c.shape)], order=1)[:self.n[0], :self.n[1], :self.n[2]]
    def facet(self, wide, deep, k=0, stretch=(1, 1, 1)):
        """Hew flat planes into the surface."""
        x = np.where(np.abs(self.f) < 5 * self.v); p = np.stack([self.ax[i][x[i]] for i in range(3)], -1); w = np.stack([noise(p, wide * 1.5, i) for i in range(3)], -1) * .2 * wide; self.f[x] += deep * chisel(p + w, wide, k, stretch)[0]
    def block(self, N, D, soft=.5, melt=0.):
        """Add a rock cut by planes (N . p <= D), with worn edges."""
        N, D = np.asarray(N, np.float32), np.asarray(D, np.float32); x, y, z = np.meshgrid(*self.ax, indexing="ij", sparse=True); s = None
        for n, d in zip(N, D):
            e = n[0] * x + n[1] * y + n[2] * z - d
            if s is None: s = e; continue
            h = np.maximum(soft - np.abs(s - e), 0) / soft; s = np.maximum(s, e) + h * h * soft * .25
        s = np.broadcast_to(s, self.n)
        if melt: h = np.maximum(melt - np.abs(self.f - s), 0) / melt; self.f = np.minimum(self.f, s) - h * h * melt * .25
        else: self.f = np.minimum(self.f, s)

def solid(T, C, v, melt=.6, cut=None):
    """The grid of a piece that is already made of triangles. It remembers their colors, so dark parts stay dark. cut: hollows."""
    from sculpt import fill
    from scipy.spatial import cKDTree
    G = Grid(T.min((0, 1)), T.max((0, 1)), v); fine = 2 if G.n.prod() < 4e6 else 1
    def far(T): o = fill(T, G.lo, G.n * fine, v / fine); d = (nd.distance_transform_edt(~o) - nd.distance_transform_edt(o)).astype(np.float32); return d.reshape(G.n[0], fine, G.n[1], fine, G.n[2], fine).mean((1, 3, 5)) * v / fine
    G.f = nd.gaussian_filter(far(T), melt)
    if cut is not None: G.f = np.maximum(G.f, -nd.gaussian_filter(far(cut), .5))
    q = np.concatenate([T[:, 0] * a + T[:, 1] * b + T[:, 2] * c for a, b, c in ((.33, .33, .34), (.7, .15, .15), (.15, .7, .15), (.15, .15, .7), (.45, .45, .1), (.1, .45, .45), (.45, .1, .45))]); G.src = cKDTree(q), np.tile(C.mean(1), (7, 1)); return G

def planes(at, half, rng, cuts=5, lean=.16, chop=(.72, .95)):
    """A big rough block: six leaning sides and a few slanted cuts across its corners."""
    N, D = [], []
    for i in range(3):
        for s in (-1, 1):
            n = np.zeros(3); n[i] = s; n = S.unit(n + rng.normal(size=3) * lean * (.5 if i == 2 else 1)); N.append(n); D.append(n @ at + np.abs(n) @ (np.asarray(half) * [abs(n[0]) > .5, abs(n[1]) > .5, abs(n[2]) > .5]) * rng.uniform(.94, 1.02))
    for _ in range(cuts):
        s = rng.choice([-1, 1], 3) * rng.uniform(.25, 1, 3); n = S.unit(s / np.asarray(half) * np.mean(half)); far = np.abs(n) @ np.asarray(half); N.append(n); D.append(n @ at + far * rng.uniform(*chop))
    return np.array(N), np.array(D)

# ---------------------------------------------------------------- from cells to a light mesh with two pictures
def _hash(*a): return hashlib.md5(b"".join(x.round(4).tobytes() if isinstance(x, np.ndarray) else repr(x).encode() for x in a) + open(__file__, "rb").read().split(b"\n# ---- end of the look")[0]).hexdigest()

def finish(P, name, G, look, color, top, rng, tris=9000, pages=1, unit_=1., hang=0, foot=5., moss=.62, seams=None, bright=1.):
    """look: 'cliff' or 'stone'. unit_: how big one world stud is here, so that brush marks have one size on the whole map."""
    v, lo = G.v, G.lo; f = nd.gaussian_filter(G.f, .6)
    lab, cnt = nd.label(np.pad(f, 1, constant_values=2.) < 0)
    F0 = np.pad(f, 1, constant_values=2 * v)
    if cnt > 1: big = np.argmax(np.bincount(lab.ravel())[1:]) + 1; F0[(lab != big) & (lab > 0)] = .5 * v
    V, F, _, _ = marching_cubes(F0, 0.); V = V - 1
    for agg in (4, 6, 8, 10):
        if len(F) > tris * 1.1: V, F = fast_simplification.simplify(V.astype(np.float32), F.astype(np.int32), target_count=tris, agg=agg)
    gr = [g.astype(np.float32) for g in np.gradient(f, v)]; soft = [g.astype(np.float32) for g in np.gradient(nd.gaussian_filter(f, 1.4), v)]
    wide = nd.gaussian_filter(f, 1.6); wider = nd.gaussian_filter(f, 5.)
    at = lambda q, x, o=1: nd.map_coordinates(q, ((x - lo) / v - .5).T, order=o, mode="nearest")
    way = lambda g, x: S.unit(np.stack([at(c, x) for c in g], -1))
    W = V * v + lo + .5 * v; N = way(soft, W); n_ = np.cross(W[F[:, 1]] - W[F[:, 0]], W[F[:, 2]] - W[F[:, 0]]); flip = (n_ * N[F].mean(1)).sum(1) < 0; F[flip] = F[flip][:, ::-1]
    n_[flip] *= -1; own = np.zeros_like(W); [np.add.at(own, F[:, j], n_) for j in range(3)]; own = S.unit(own); off = (N * own).sum(1) < .8; N[off] = S.unit(N[off] * .25 + own[off])       # where the soft shape leans away from the triangles, a pale splinter would show
    area = np.linalg.norm(n_, axis=1); F = F[area > 1e-9]; c = W[F].mean(1); foot0 = max(W[:, 2].min(), 0); high = W[:, 2].max()
    fine = (np.linalg.norm(np.cross(W[F[:, 1]] - W[F[:, 0]], W[F[:, 2]] - W[F[:, 0]]), axis=1).sum() / 2 / pages / .6) ** .5 / SIZE      # studs in one pixel: one number for the whole stone, or its pages would not match
    ways = np.quantile(c[:, 2], np.linspace(0, 1, pages + 1)); ways[-1] += 1; ways[0] -= 1; out = []
    luck = int(rng.integers(1000))                           # one for all pages: with one for each, every page had its own stains and a seam round it
    for k in range(pages):
        sel = F[(c[:, 2] >= ways[k]) & (c[:, 2] < ways[k + 1])]
        if not len(sel): continue
        use, idx = np.unique(sel, return_inverse=True); vv, nn, ff = W[use], N[use], idx.reshape(-1, 3).astype(np.uint32)
        A = xatlas.Atlas(); A.add_mesh(vv.astype(np.float32), ff, nn.astype(np.float32)); co = xatlas.ChartOptions(); co.max_iterations = 2; co.normal_deviation_weight = 1.2; po = xatlas.PackOptions(); po.resolution = SIZE; po.padding = 4; po.bilinear = True; A.generate(co, po)
        vm, fi, uv = A[0]; vm, fi = vm.astype(int), fi.astype(int); pic, bump = _paint(vv[vm], nn[vm], fi, uv, at, way, gr, wide, wider, f, look, np.asarray(color, float), np.asarray(top, float), dict(foot=foot, foot0=foot0, high=high, moss=moss, seams=seams, v=v, u=unit_, bright=bright, src=G.src, fine=fine), luck)
        out.append((vv[vm][fi], nn[vm][fi], uv[fi], pic, bump))
    fringe = []
    if hang:                                                 # moss that hangs over an edge, where level turns steep
        up = N[:, 2]; q = up[F]; b = np.where((q.max(1) > .62) & (q.min(1) < .5) & (W[F].mean(1)[:, 2] > foot0 + foot * .3))[0]
        for i in rng.choice(b, min(hang, len(b)), False) if len(b) else []:
            p, o = W[F[i]].mean(0), N[F[i]].mean(0) * [1, 1, 0]; o = S.unit(o); side = np.array([-o[1], o[0], 0]); w, d = rng.uniform(.9, 1.9) * unit_, rng.uniform(.8, 2) * unit_; t = np.asarray(top) * rng.uniform(.85, 1.15); fringe.append((p + o * .06 * unit_ - side * w / 2 + [0, 0, .08 * unit_], side * w, np.array([0, 0, -d]) + o * .12 * unit_, (t * 1.1, t * .72), S.unit(o + [0, 0, .5])))
    return out, fringe

def _raster(uv, F):
    """For every texel: its triangle and the place inside it."""
    who = np.full((SIZE, SIZE), -1, np.int32); bar = np.zeros((SIZE, SIZE, 3), np.float32); q = uv[F] * SIZE - .5
    for i, t in enumerate(q):
        x0, y0 = np.maximum(np.floor(t.min(0)).astype(int), 0); x1, y1 = np.minimum(np.ceil(t.max(0)).astype(int), SIZE - 1); d = (t[1, 0] - t[0, 0]) * (t[2, 1] - t[0, 1]) - (t[1, 1] - t[0, 1]) * (t[2, 0] - t[0, 0])
        if abs(d) < 1e-9 or x1 < x0 or y1 < y0: continue
        x, y = np.arange(x0, x1 + 1)[None], np.arange(y0, y1 + 1)[:, None]; b = ((x - t[0, 0]) * (t[2, 1] - t[0, 1]) - (y - t[0, 1]) * (t[2, 0] - t[0, 0])) / d; c = ((t[1, 0] - t[0, 0]) * (y - t[0, 1]) - (t[1, 1] - t[0, 1]) * (x - t[0, 0])) / d; e = .02; ok = (b >= -e) & (c >= -e) & (b + c <= 1 + e)
        s = np.s_[y0:y1 + 1, x0:x1 + 1]; who[s][ok] = i; bar[s][ok] = np.stack(np.broadcast_arrays(1 - b - c, b, c), -1)[ok]
    return who, bar

_SHARP = {}
def _sharp(look, x, n, size):
    """The brush strokes of the tiled textures, laid on from three sides and blended: sharp at any distance. Tone round 1, and height."""
    import paint
    if look not in _SHARP:
        C, h = (paint.rock if look == "cliff" else paint.stone)(np.random.default_rng(3)); t = C.mean(-1); _SHARP[look] = (np.float32(t / t.mean()), np.float32(nd.gaussian_filter(h, .7, mode="wrap")))
    w = np.abs(n) ** 5; w = w / w.sum(1)[:, None]; k = paint.N / size; out = [0, 0]
    for i, (a, b) in enumerate(((1, 2), (0, 2), (0, 1))):
        q = np.stack([-x[:, b] * k, x[:, a] * k])
        for j in (0, 1): out[j] = out[j] + w[:, i] * nd.map_coordinates(_SHARP[look][j], q, order=1, mode="grid-wrap")
    return out
def _paint(V, N, F, uv, at, way, gr, wide, wider, f, look, color, top, o, luck):
    who, bar = _raster(uv, F); ys, xs = np.where(who >= 0); t = F[who[ys, xs]]; b = bar[ys, xs]; p = (V[t] * b[..., None]).sum(1); n = S.unit((N[t] * b[..., None]).sum(1)); u = o["u"]; v = o["v"]
    e1, e2, d1, d2 = V[t[:, 1]] - V[t[:, 0]], V[t[:, 2]] - V[t[:, 0]], uv[t[:, 1]] - uv[t[:, 0]], uv[t[:, 2]] - uv[t[:, 0]]; det = d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]; det = np.where(np.abs(det) < 1e-12, 1e-12, det)[:, None]
    T = (e1 * d2[:, 1:] - e2 * d1[:, 1:]) / det; B = -(e2 * d1[:, :1] - e1 * d2[:, :1]) / det; T = S.unit(T - n * (T * n).sum(1)[:, None]); B = S.unit(B - n * (B * n).sum(1)[:, None] - T * (B * T).sum(1)[:, None])
    for _ in range(2): p = p - n * np.clip(at(f, p), -2 * v, 2 * v)[:, None]       # onto the fine shape
    fine = way(gr, p); z = p[:, 2] - o["foot0"]; pl = p + luck * .37
    # small relief that the cells are too coarse for: chisel planes, fine cracks, beds
    def relief(x):
        y = x + luck * .37; warp = np.stack([noise(y, 2.2 * u, i) for i in range(3)], -1) * .22 * u; long = (1, 1, 1.7) if look == "cliff" else (1, 1, 1)
        big, gap, _ = chisel(x + warp, 4.6 * u, 1, long); mid, near, _ = chisel(x + warp * .6, 1.7 * u, 2, long); some = noise(y, 6 * u, 2)
        crack = (1 - step(.03 * u, .18 * u, gap)) * step(*((.0, .45) if look == "cliff" else (.42, .75)), some); hair = (1 - step(.0, .09 * u, near)) * step(.45, .8, noise(y, 4 * u, 3)); c = np.maximum(crack, .6 * hair)
        h = (.34 if look == "cliff" else .26) * big + .17 * mid + .055 * fbm(y, .6 * u, 2, n=3) - .05 * step(.55, .8, noise(y, .5 * u, 0)) - .24 * crack - .06 * hair
        if look == "cliff":                                  # beds: long level clefts, far apart and never the same distance
            zz = x[:, 2] / u + 1.1 * noise(y, 12 * u, 0) + .1 * x[:, 0] / u; bed = zz / 4.2 + .4 * np.sin(zz * .37) + .2 * np.sin(zz * 1.1); d = np.abs(bed - np.round(bed)) * 4.2; line = (1 - step(.08, .34, d)) * step(-.25, .3, noise(y, 8 * u, 1, (1, 1, .5))); h = h - .34 * line + .12 * np.sin(np.round(bed - .5) * 5.1); c = np.maximum(c, line)
        if o["seams"]:                                       # courses of cut blocks, each row shifted
            hh, ww = o["seams"]; zz = (x[:, 2] + .1 * noise(y, 5 * u, 0)) / hh; row = np.floor(zz); a = np.where(np.abs(n[:, 0]) > np.abs(n[:, 1]), x[:, 1], x[:, 0]) / ww + (row % 2) * .5 + .13 * np.sin(row * 7.3)
            sz, sa = (.5 - np.abs(zz - row - .5)) * hh, (.5 - np.abs(a - np.floor(a) - .5)) * ww; d = np.minimum(sz, np.where(np.abs(n[:, 2]) > .8, 9, sa)) / u; seam = 1 - step(.04, .22, d + .06 * noise(y, 1.1 * u, 3)); h = h - .22 * seam; c = np.maximum(c, .72 * seam)
        return h * u, c
    e = .09 * u; h0, crack = relief(p); hx, hy = relief(p + T * e)[0], relief(p + B * e)[0]
    lvl = noise(pl, 3.4 * u, 1) * .2 + noise(pl, .9 * u, 2) * .13; grown = step(o["moss"], o["moss"] + .16, fine[:, 2] * .6 + n[:, 2] * .4 + lvl) * step(-.5, .3, noise(pl, 9 * u, 3) + .8)
    damp = 1 - step(0, 1, z / o["foot"] + .35 * noise(pl, 2.4 * u, 0) - .1); creep = step(.35, .75, damp + .45 * noise(pl, 1.7 * u, 1) - .1) * (.55 if look == "cliff" else .75); grown = np.maximum(grown, creep)
    fuzz = fbm(pl, .32 * u, 3, (1, 1, 2.2), 2); gx, gy = (fbm(pl + T * e, .32 * u, 3, (1, 1, 2.2), 2) - fuzz) * .05 * u, (fbm(pl + B * e, .32 * u, 3, (1, 1, 2.2), 2) - fuzz) * .05 * u
    dx, dy = ((hx - h0) * (1 - .8 * grown) + gx * grown) / e, ((hy - h0) * (1 - .8 * grown) + gy * grown) / e; full = S.unit(fine - T * (dx * 1.1)[:, None] - B * (dy * 1.1)[:, None])
    nt = np.stack([(full * T).sum(1), (full * B).sum(1), np.maximum((full * n).sum(1), .15)], 1); nt = S.unit(nt)
    wide_ = o["fine"] #       # studs in one pixel
    tile = np.clip(512 * wide_ * 1.15, 3 * u, 60); grain_, g0 = _sharp(look, pl, n, tile); grain_ = grain_ + .6 * (_sharp(look, pl[:, [1, 2, 0]] + 3.1, n[:, [1, 2, 0]], tile * .43)[0] - 1); s_ = tile / 512 * 1.5; gx, gy = (_sharp(look, pl + T * s_, n, tile)[1] - g0), (_sharp(look, pl + B * s_, n, tile)[1] - g0); dull = (1 - .75 * grown)[:, None]
    nt = S.unit(nt - np.stack([gx, gy, gx * 0], 1) * 2.6 * dull * nt[:, 2:]); nt[:, 2] = np.maximum(nt[:, 2], .4); nt = S.unit(nt)
    # light that a painter puts in: shut corners dark, worn edges pale, a soft change of tone from foot to top
    shut = np.ones(len(p)); q = p + fine * v * .5
    for d in (1.2 * v, 2.6 * v, 5.5 * v, 11 * v): shut *= np.clip(at(f, q + fine * d) / d * .72 + .34, 0, 1) ** .55
    edge = np.clip((at(wide, p)) / v * 1.5 - .1, 0, 1) * (.45 + .55 * step(-.4, .5, noise(pl, 1.3 * u, 0))); bulge = np.clip(at(wider, p) / v * .32, -1, 1)
    brush = fbm(pl + np.stack([noise(pl, 2 * u, 2)] * 3, -1) * .4 * u, 1.5 * u, 1, (1.5, 1.5, .6), 3); big = fbm(pl, 11 * u, 0, n=2); lift = step(0, 1, z / max(o["high"] - o["foot0"], 1e-6))
    m1, near, tone = chisel(p + np.stack([noise(p + luck * .37, 2.2 * u, i) for i in range(3)], -1) * .13 * u, 1.7 * u, 2, (1, 1, 1.7) if look == "cliff" else (1, 1, 1))
    val = (.7 + .3 * lift) * (1 + .13 * brush + .13 * big + .1 * bulge + .07 * tone + .1 * fbm(pl, .45 * u, 1)); val *= .3 + .7 * shut; val *= 1 - (.4 if look == "cliff" else .2) * crack; val += (.3 if look == "cliff" else .24) * edge * (1 - crack) * (.4 + .6 * shut); val += .055 * np.clip(fine[:, 2], -.6, 1); val *= 1 + .06 * fbm(pl, .16 * u, 2, n=2) - .2 * step(.3, .6, noise(pl, .3 * u, 1)) * step(-.1, .5, noise(pl, 3 * u, 2))
    run = step(.25, .8, noise(pl, 1.1 * u, 0, (1, 1, 9)) * .8 + .3 * noise(pl, 6 * u, 2)) * (np.abs(fine[:, 2]) < .6); val *= 1 - .42 * run; spot_ = step(.15, .75, fbm(pl, 2.8 * u, 3) + .35 * noise(pl, 8 * u, 1)); val *= 1 - .22 * spot_
    base = color
    if o["src"]: d, i = o["src"][0].query(p, 5, workers=-1); w_ = 1 / (d + .1 * u) ** 2; base = (o["src"][1][i] * w_[..., None]).sum(1) / w_.sum(1)[:, None]
    C = base * val[:, None]; warm = np.clip(.5 + .5 * big + .3 * bulge, 0, 1)[:, None]; C = C * (np.array([.93, .99, 1.07]) * (1 - warm) + np.array([1.06, 1.0, .92]) * warm); C = C * (1 - damp[:, None] * np.array([.3, .2, .28]))
    li = step(.62, .8, fbm(pl, 1.6 * u, 2) * .55 + .45 * noise(pl, 7 * u, 3)) * (1 - grown); C += (li * .5)[:, None] * (np.array([.72, .74, .62]) * color.mean() * 1.55 - C)
    thin = step(.3, .9, lvl * 1.6 + fine[:, 2] * .7 + .25 * noise(pl, 2.2 * u, 0)) * .3; C += (thin * (1 - grown))[:, None] * (color.mean() * np.array([.78, 1.02, .66]) - C)
    g = top * (.62 + .34 * np.clip(fuzz + .4, 0, 1.4) + .22 * np.clip(fine[:, 2], 0, 1) + .16 * noise(pl, 2.6 * u, 1))[:, None] * (.45 + .55 * shut)[:, None]; g = g * (1 + np.clip(noise(pl, 4 * u, 0), 0, 1)[:, None] * np.array([.32, .12, -.1])); k = grown[:, None]; C = C * (1 - .35 * (k * (1 - k) * 4)) * (1 - k) + g * k
    C = C * (1 + 1.15 * (grain_[:, None] - 1) * (.35 + .65 * dull)); C = np.clip(C * o["bright"], 0, 1); pic, bump = np.zeros((SIZE, SIZE, 3), np.float32), np.zeros((SIZE, SIZE, 3), np.float32); bump[..., 2] = 1; pic[ys, xs] = C; bump[ys, xs] = nt
    i = nd.distance_transform_edt(who < 0, return_distances=False, return_indices=True); return pic[i[0], i[1]], bump[i[0], i[1]] * .5 + .5
# ---- end of the look

def _jpg(a, q): b = io.BytesIO(); Image.fromarray(np.uint8(np.clip(a, 0, 1) * 255 + .5)).save(b, "JPEG", quality=q, subsampling=2); return np.frombuffer(b.getvalue(), np.uint8)

def bake(P, name, make, look, color, top, seed, **k):
    """make(rng) gives the Grid. Adds the mesh as materials 'baked_<name>_0', _1..., each with pictures of its own."""
    import inspect
    mark = _hash(np.asarray(color, float), np.asarray(top, float), look, seed, sorted((a, str(b)) for a, b in k.items()), k.pop("mark", "") or inspect.getsource(make)); file = f"{HERE}/{name}.npz"
    if xatlas and not (os.path.exists(file) and str(np.load(file)["mark"]) == mark):
        rng = np.random.default_rng(seed); out, fringe = finish(P, name, make(rng), look, color, top, rng, **k); d = dict(mark=np.array(mark), pages=np.array(len(out)))
        for i, (T, N, uv, pic, bump) in enumerate(out): lo, hi = T.min((0, 1)), T.max((0, 1)); d.update({f"box{i}": np.array([lo, hi]), f"T{i}": np.uint16(np.round((T - lo) / (hi - lo) * 65535)), f"N{i}": np.int8(np.round(N * 127)), f"uv{i}": np.uint16(np.round(np.clip(uv, 0, 1) * 65535)), f"pic{i}": _jpg(pic, 84), f"bump{i}": _jpg(bump, 82)})
        if fringe: d["fringe"] = np.array([np.concatenate([a, b, c, q[0], q[1], e]) for a, b, c, q, e in fringe])
        os.makedirs(HERE, exist_ok=True); np.savez_compressed(file, **d); print("baked", name, sum(len(q[0]) for q in out), "triangles", os.path.getsize(file) // 1024, "KB", flush=True)
    z = np.load(file)
    for i in range(int(z["pages"])):
        lo, hi = z[f"box{i}"]; T = z[f"T{i}"] / 65535 * (hi - lo) + lo; N = S.unit(z[f"N{i}"] / 127.); uv = z[f"uv{i}"] / 65535; P.g.setdefault(f"baked_{name}_{i}", []).append((T, N, np.concatenate([np.ones(T.shape), uv], -1))); PAGES[f"baked_{name}_{i}"] = (z[f"pic{i}"].tobytes(), z[f"bump{i}"].tobytes())
    if "fringe" in z.files:
        for q in z["fringe"]: S.card(P, "fringe", q[:3], q[3:6], q[6:9], (q[9:12], q[12:15]), q[15:18])
    P.carved = True; return P

def save(file, mat):
    """The two pictures as studio.luau reads them: width, height, then RGBA."""
    for tag, data in zip(("", "_n"), PAGES[mat]):
        a = np.asarray(Image.open(io.BytesIO(data)).convert("RGBA"))
        with open(f"{file}{tag}.rgba", "wb") as o: o.write(np.uint32([a.shape[1], a.shape[0]]).tobytes()); o.write(a.tobytes())
