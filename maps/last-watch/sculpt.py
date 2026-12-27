"""Carve stone. The results are kept in carved/, so a computer without scikit-image can still build the map. Rough blocks go into a grid of cells, melt into one solid, then get chipped, cracked and overgrown."""
import hashlib, os
import numpy as np
from scipy import ndimage as nd
from scipy.spatial import cKDTree
try:
    from skimage.measure import marching_cubes
    import fast_simplification
except ImportError: marching_cubes = None                    # then the finished stones are read from carved/
import solid as S

HERE, done = os.path.join(os.path.dirname(os.path.abspath(__file__)), "carved"), []

def keep(name, g, mark):
    """Store the triangles small: places in 16 bits, slants and colors in 8."""
    d = {"mark": np.array(mark)}        # a stone that did not change is not carved again
    for m, l in g.items():
        T, N, C = (np.concatenate([q[i] for q in l]) for i in range(3)); lo, hi = T.min((0, 1)), T.max((0, 1)); d.update({m + ".box": np.array([lo, hi]), m + ".T": np.uint16(np.round((T - lo) / (hi - lo + 1e-9) * 65535)), m + ".N": np.int8(np.round(N * 127)), m + ".C": np.uint8(np.round(C[..., :3] * 255)), m + ".uv": np.float16(C[..., 3:])})
    os.makedirs(HERE, exist_ok=True); np.savez_compressed(f"{HERE}/{name}.npz", **d)

def recall(name):
    z = np.load(f"{HERE}/{name}.npz"); g = {}
    for m in {k.split(".")[0] for k in z.files if k != "mark"}: lo, hi = z[m + ".box"]; g[m] = [(z[m + ".T"] / 65535 * (hi - lo) + lo, z[m + ".N"] / 127., np.concatenate([z[m + ".C"] / 255., z[m + ".uv"].astype(float)], -1))]
    return g

def carve(P, mat, *a, mats=None, **k):
    """See sculpt below. Each call has its own number, and its own luck."""
    name = f"{len(done):02d}"; done.append(name); Q = S.Piece(); [Q.g.__setitem__(m, P.g.pop(m)) for m in [*(mats or [mat]), "cut"] if m in P.g]
    mark = hashlib.md5(b"".join(np.concatenate([l[i] for l in q])[..., :3].round(4).tobytes() for _, q in sorted(Q.g.items()) for i in (0, 2)) + repr((a[0].tolist(), sorted((x, str(y)) for x, y in k.items()))).encode() + open(__file__, "rb").read()).hexdigest(); old = f"{HERE}/{name}.npz"
    if marching_cubes and not (os.path.exists(old) and str(np.load(old).get("mark")) == mark): sculpt(Q, mat, a[0], np.random.default_rng(len(done)), mats=mats, **k); keep(name, Q.g, mark)
    for m, l in recall(name).items(): P.g.setdefault(m, []).extend(l)
    P.carved = True; return P

def fill(T, lo, n, v):
    """Which cells are inside the triangles: count surfaces crossed on the way up."""
    W = np.zeros((n[0], n[1], n[2] + 1), np.int16); A = (T - lo) / v
    for t in A:
        a, b, c = t[:, :2]; d = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
        if abs(d) < 1e-9: continue
        x0, y0 = np.maximum(np.ceil(t[:, :2].min(0) - .5).astype(int), 0); x1, y1 = np.floor(t[:, :2].max(0) - .5).astype(int)
        x, y = np.meshgrid(np.arange(x0, min(x1, n[0] - 1) + 1), np.arange(y0, min(y1, n[1] - 1) + 1), indexing="ij")
        if not x.size: continue
        px, py = x + .5003, y + .5007; u = ((px - a[0]) * (c[1] - a[1]) - (py - a[1]) * (c[0] - a[0])) / d; w = ((b[0] - a[0]) * (py - a[1]) - (b[1] - a[1]) * (px - a[0])) / d; ok = (u >= 0) & (w >= 0) & (u + w < 1)
        z = np.clip(np.ceil(t[0, 2] + u * (t[1, 2] - t[0, 2]) + w * (t[2, 2] - t[0, 2]) - .5), 0, n[2]).astype(int); np.add.at(W, (x[ok], y[ok], z[ok]), -1 if d > 0 else 1)
    return np.cumsum(W, 2)[:, :, :-1] > 0

def noise(rng, n, step):
    """Soft bumps in space, step cells wide, from -1 to 1."""
    step = np.broadcast_to(step, 3); m = [int(np.ceil(a / s)) + 4 for a, s in zip(n, step)]; g = rng.uniform(-1, 1, m); at = np.meshgrid(*[np.arange(a) / s + 1 for a, s in zip(n, step)], indexing="ij", sparse=False)
    return nd.map_coordinates(g, at, order=2, mode="nearest").astype(np.float32) * 1.5

def sculpt(P, mat, color, rng, v=.2, tris=9000, melt=1.1, chip=.5, crack=.35, bump=.1, strata=0., grain=0., moss=.62, thick=.35, top=(.30, .46, .20), hang=0, foot=6., size=1., smooth=.5, mats=None):
    """smooth: 0 shades every chipped plane on its own, 1 rounds them. Turn the parts of a piece into one carved stone. v: cell size. melt: cells of softening. chip, crack, bump, strata, thick: depth in studs.
    moss: how level a face must be to grow it. hang: how many moss fringes. foot: height of the damp foot."""
    src = [l for m in (mats or [mat]) for l in P.g.pop(m, [])]; T = np.concatenate([l[0] for l in src]); pad = 5 * v; lo = T.min((0, 1)) - pad; n = np.ceil((T.max((0, 1)) + pad - lo) / v).astype(int); far = lambda T: (lambda o: (nd.distance_transform_edt(~o) - nd.distance_transform_edt(o)).astype(np.float32).reshape(n[0], fine, n[1], fine, n[2], fine).mean((1, 3, 5)) * v / fine)(fill(T, lo, n * fine, v / fine)); fine = 2 if n.prod() < 5e6 else 1          # twice as fine, or slanted faces come out in steps
    f = nd.gaussian_filter(far(T), melt); near = np.abs(f) < 3.5
    if "cut" in P.g:                                         # hollows, such as eyes and a mouth
        f = np.maximum(f, -nd.gaussian_filter(far(np.concatenate([l[0] for l in P.g.pop("cut")])), .5))
    edge = np.clip((nd.gaussian_filter(f, 3 / size) - f) / v, 0, 1.2)                                   # high on corners that stick out
    f += chip * edge * np.clip(noise(rng, n, 1.1 / v / size) + .25, 0, 1.2) + bump * noise(rng, n, .9 / v / size) + bump * 1.6 * noise(rng, n, 3 / v / size)
    a = np.abs(noise(rng, n, 4.2 / v / size) + .25 * noise(rng, n, 1.2 / v / size)); groove = np.clip(1 - a / .055, 0, 1) * np.clip(noise(rng, n, 5 / v / size) * 3 - .5, 0, 1); f += crack * groove
    if strata:                                               # beds of rock that stick out or fall back
        z = np.arange(n[2])[None, None] * v + 1.6 * noise(rng, n, 9 / v) ; k = np.cumsum(rng.uniform(1.2, 4.5, 60)); d = rng.uniform(-1, 1, 61); i = np.searchsorted(k, np.maximum(z, 0)); f += strata * nd.gaussian_filter(d[i].astype(np.float32), .8)
        f += strata * 1.1 * np.clip(1 - np.abs(noise(rng, n, (7 / v, 7 / v, 40 / v))) / .12, 0, 1)
    if grain: q = noise(rng, n, (1.5 / v, 1.5 / v, 13 / v)); f += grain * (1 - 3 * np.abs(q)).clip(-.6, 1); groove = np.maximum(groove, np.clip(1 - 5 * np.abs(q), 0, 1) * .8)        # ropes of bark
    f = nd.gaussian_filter(f, .3 + .5 * smooth); g = np.stack(np.gradient(nd.gaussian_filter(f, 1.6)), -1); up = g[..., 2] / (np.linalg.norm(g, axis=-1) + 1e-6); grown = np.clip((up + .32 * noise(rng, n, 2.6 / v / size) + .12 * noise(rng, n, .7 / v / size) - moss) * 5, 0, 1); grown = nd.gaussian_filter(grown, 1.2) if moss < 1 else grown * 0
    f2 = f - thick * grown * (1 + .5 * noise(rng, n, .8 / v / size)); f2[~near & (f2 < 0) & (f > 1)] = 1; hollow = np.clip((f - nd.gaussian_filter(f, 2.6)) / v, -1, 1)       # dirt sits where the stone folds in
    V, F, _, _ = marching_cubes(np.pad(f2, 1, constant_values=2.), 0.); V -= 1; lab, cnt = nd.label(np.pad(f2, 1, constant_values=2.) < 0)
    if cnt > 1:                                              # crumbs that came loose
        big = np.argmax(np.bincount(lab.ravel())[1:]) + 1; q = np.pad(f2, 1, constant_values=2.); q[(lab != big) & (lab > 0)] = .5; V, F, _, _ = marching_cubes(q, 0.); V -= 1
    for agg in (5, 7, 9, 10):
        if len(F) > tris * 1.1: V, F = fast_simplification.simplify(V.astype(np.float32), F.astype(np.int32), target_count=tris, agg=agg)
    at = V.T; take = lambda q: nd.map_coordinates(q, at, order=1, mode="nearest"); N = -np.stack([take(c) for c in np.gradient(nd.gaussian_filter(f2, .7))], -1); N = -N / (np.linalg.norm(N, axis=1, keepdims=True) + 1e-9); W = V * v + lo + v * .5
    n_ = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); flip = (n_ * N[F].mean(1)).sum(1) < 0; F[flip] = F[flip][:, ::-1]
    n_ = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); n_ /= np.linalg.norm(n_, axis=1, keepdims=True) + 1e-9
    z = W[:, 2] - max(W[:, 2].min(), 0); h, m, e, c = take(hollow), take(grown), take(edge), take(groove); streak = take(noise(rng, n, (.55 / v / size, .55 / v / size, 9 / v / size))); tone = take(noise(rng, n, 5 / v / size))
    k = (1 + .09 * tone) * (1 + .22 * np.clip(e, 0, 1)) * (1 - .55 * np.clip(-h * 0 + c, 0, 1)) * (1 + .5 * np.clip(-h, -.7, .35)) * (.6 + .4 * np.clip(z / (foot * (1 + .3 * streak)) + .15, 0, 1)); k *= 1 - .2 * np.clip(streak * 2 - .4, 0, 1) * (np.abs(N[:, 2]) < .6)
    base = np.concatenate([l[2] for l in src]).mean(1); base[base[:, 1] > base[:, 0] * 1.12] = color; q = np.concatenate([(T[:, 0] * a + T[:, 1] * b + T[:, 2] * c_) for a, b, c_ in ((.33, .33, .34), (.7, .15, .15), (.15, .7, .15), (.15, .15, .7), (.45, .45, .1), (.1, .45, .45), (.45, .1, .45))])
    d, i = cKDTree(q).query(W, 6); base = np.tile(base, (7, 1))[i]; w_ = 1 / (d + .15) ** 2; base = (base * w_[..., None]).sum(1) / w_.sum(1)[:, None]          # keeps darker parts dark
    C = base * k[:, None] * (1 - .3 * np.clip(1 - z / (foot * .7), 0, 1))[:, None]; damp = np.clip(1 - z / foot, 0, 1)[:, None] * .5 + .3 * np.clip(streak * 1.5 - .3, 0, 1)[:, None]; C = C * (1 - damp * np.array([.22, .06, .2]))
    G = np.asarray(top, float) * (.72 + .4 * np.clip(N[:, 2:3], 0, 1) + .16 * tone[:, None]); C = C + (np.clip(m * 1.6, 0, 1) * .55)[:, None] * (G - C); soft = m[F].mean(1) > .42
    nn = N[F] * smooth + n_[:, None] * (1 - smooth); nn /= np.linalg.norm(nn, axis=2, keepdims=True)
    P.add(mat, W[F][~soft], np.clip(C[F][~soft], 0, 1), nn[~soft])
    if soft.any(): P.add("moss", W[F][soft], np.clip(G[F][soft], 0, 1), nn[soft])
    if hang:                                                 # fringes hang where moss ends on a steep face
        q = m[F]; b = np.where((q.max(1) > .42) & (q.min(1) < .42) & (np.abs(n_[:, 2]) < .8))[0]
        if len(b):
            for i in rng.choice(b, min(hang, len(b)), False):
                p, o = W[F[i]].mean(0), n_[i] * [1, 1, 0]; o = o / (np.linalg.norm(o) + 1e-9); v0, v1, v2 = W[F[i]]; u = np.linalg.lstsq(np.array([v1 - v0, v2 - v0, n_[i]]), np.array([m[F[i][1]] - m[F[i][0]], m[F[i][2]] - m[F[i][0]], 0]), rcond=None)[0]; x = np.cross(n_[i], u); x = x / (np.linalg.norm(x) + 1e-9); side = np.array([-o[1], o[0], 0]); x = x * (1 if x @ side > 0 else -1); x = S.unit(side + x) if x @ side > .3 else side          # it follows the rim of the moss
                w = rng.uniform(.6, 1.3) * size; d = rng.uniform(.5, 1.1) * size; col = np.asarray(top) * rng.uniform(.75, 1.05)
                S.card(P, "fringe", p + o * .06 * size - x * w / 2 + [0, 0, .1 * size], x * w, np.array([0, 0, -d]) + o * .1, (col * 1.05, col * .75), S.unit(o + [0, 0, .5]))
    return P
