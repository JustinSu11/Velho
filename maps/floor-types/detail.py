"""The close-up layer: everything that keeps a piece from looking plain when you stand next to it."""
import math, random, bpy, bmesh
import numpy as np
from mathutils import Vector, Matrix, noise
from mathutils.bvhtree import BVHTree
import looks as K, tex
from claykit import *
from forms import *; from forms import at
sin, cos, pi, rad = math.sin, math.cos, math.pi, math.radians
def polar(r, d): return cos(rad(d)) * r, sin(rad(d)) * r
def ball(x, y, z, r, m, k=1, sides=16): return at(turned([(max(.01, sin(pi * i / 10)), -cos(pi * i / 10)) for i in range(11)], m, sides), (x, y, z), (0, 0, 0), (r, r, r * k))

# ---------- materials ----------
def glass(name, tint, edge):
    """see-through glass with a bright rim, so the liquid inside shows"""
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name); g = K.G(K.tree_of(m)); f = g.n("LayerWeight", 1, i={0: .42})
    s = g.n("MixShader", i={0: g.rng(f, .15, 1, .10, .95), 1: g.n("BsdfTransparent", i={0: K.lin(tint)}), 2: g.n("AddShader", i={0: g.n("BsdfDiffuse", i={0: K.lin(edge)}), 1: g.n("Emission", i={0: K.lin(edge), 1: .22})})})
    K.out(g, K.air(g, g.n("MixShader", i={0: .13, 1: s, 2: g.n("BsdfGlossy", i={1: .08})}))); return m
def cloth(name, c, light=None):
    n = 512; y, x = np.mgrid[0:n, 0:n] / n; v = .5 + .25 * np.sin(x * 6.283 * 64) * np.sin(y * 6.283 * 64) + (tex.fbm(n, 5, 3, 3) - .5) * .7
    a = np.array(tex.rgb8(c)); hi = np.array(tex.rgb8(light)) if light else a + (1 - a) * .32; v = np.clip(v, 0, 1)[..., None]; K.solid(name, K.image("t_" + name, (a * .84) * (1 - v) + hi * v), .6, amount=.35, edge=.6, fine=.2)
def common():
    K.solid("gilt", K.image("t_gilt", tex.rock(512, ["#7A4A1C", "#B47A2C", "#E0AC48", "#FFE6A0"], 21)), .3, amount=.35, edge=1.3); K.solid("iron", K.image("t_iron", tex.rock(512, ["#20222E", "#3A3E4C", "#5C6270", "#9AA2AC"], 22)), .3, amount=.3, edge=1.3)
    K.solid("plank", K.image("t_plank", tex.bark(512, ["#4A3040", "#70483C", "#956648", "#C09468"], 23)), .22, amount=.35, edge=.9); K.solid("beard", K.image("t_beard", tex.bark(512, ["#A8A4C0", "#D0CCD8", "#EEE8E6", "#FFFFFF"], 24)), .5, amount=.2, edge=.6)
    K.solid("lamp", K.image("t_lamp", tex.strokes(tex.fbm(512, 4, 5, 3), ["#E8842C", "#FFB44A", "#FFD886", "#FFF4CC"], 900, 34, 14, 1.4, .4, 5, .05)), .14, shade="#C05A20", amount=.75, edge=0, glow=.75, fine=0)
    cloth("cream", "#E8DCC0", "#FFFAEC"); glass("vial", "#E8FFF4", "#C8F0E8")

# ---------- building blocks ----------
def chamfer(o, w, seg=1):
    b = o.modifiers.new("b", "BEVEL"); b.width = w; b.segments = seg; b.limit_method = "ANGLE"; b.angle_limit = .5; bake_mods(o); return o
def bar(w, d, h, m, c=.06): return chamfer(block(w, d, h, m), min(c, w * .3, d * .3, h * .3))
def poly_slab(P, h, m, c=.08, z=0, tilt=(0, 0)):
    """one flat stone from a 2D outline, with a worn edge"""
    bm = bmesh.new(); f = Vector((sum(p[0] for p in P) / len(P), sum(p[1] for p in P) / len(P))); I = [Vector(p) + (f - Vector(p)).normalized() * c for p in P]; zz = lambda p: z + h + (p[0] - f.x) * tilt[0] + (p[1] - f.y) * tilt[1]
    A = [bm.verts.new((p[0], p[1], z)) for p in P]; B = [bm.verts.new((p[0], p[1], zz(p) - c)) for p in P]; T = [bm.verts.new((p.x, p.y, zz(p))) for p in I]; n = len(P)
    for X, Y in ((A, B), (B, T)):
        for i in range(n): bm.faces.new((X[i], X[(i + 1) % n], Y[(i + 1) % n], Y[i]))
    bm.faces.new(T); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return obj(bm, m, False)
def shards(R, n, seed, mats, gap=.16, h=.5, z=0, edge=None):
    """broken paving: every stone is its own piece, each a little higher, lower or tilted"""
    g = random.Random(seed); S = []; edge = edge or (lambda a: R)
    while len(S) < n:
        a, q = g.uniform(0, 6.283), math.sqrt(g.random()); p = Vector((cos(a) * q * edge(a), sin(a) * q * edge(a)))
        if all((p - s).length > R * 1.15 / math.sqrt(n) for s in S) or g.random() < .02: S.append(p)
    O = []
    for s in S:
        P = [Vector((cos(k * 2 * pi / 72) * edge(k * 2 * pi / 72), sin(k * 2 * pi / 72) * edge(k * 2 * pi / 72))) for k in range(72)]
        for t in S:
            if t is s or (t - s).length > R * .9: continue
            nrm = (t - s).normalized(); d = nrm.dot((s + t) / 2) - gap / 2; Q = []
            for a, b in zip(P, P[1:] + P[:1]):
                da, db = nrm.dot(a) - d, nrm.dot(b) - d
                if da <= 0: Q.append(a)
                if da * db < 0: Q.append(a.lerp(b, da / (da - db)))
            P = Q
            if len(P) < 3: break
        if len(P) > 2: O.append(poly_slab(P, h + g.uniform(-.07, .07), g.choice(mats), .09, z, (g.uniform(-.008, .008), g.uniform(-.008, .008))))
    return O
def ringtiles(r0, r1, n, mats, h=.5, z=0, gap=.14, seed=0, off=0):
    g = random.Random(seed); O = []; st = max(2, int(140 / n)); w = 2 * pi / n
    for k in range(n):
        a0, a1 = (k + off) * w + gap / r1 / 2, (k + 1 + off) * w - gap / r1 / 2; A = [a0 + (a1 - a0) * i / st for i in range(st + 1)]
        O.append(poly_slab([(cos(a) * (r1 - gap / 2), sin(a) * (r1 - gap / 2)) for a in A] + [(cos(a) * (r0 + gap / 2), sin(a) * (r0 + gap / 2)) for a in A[::-1]], h + g.uniform(-.06, .06), g.choice(mats), .08, z))
    return O
def glyph(r, seed, m, w=.16, h=.12):
    """a small alchemist's sign: a ring, a triangle, bars and dots in a mix"""
    g = random.Random(seed); O = []; k = seed % 4; L = lambda p, q: at(block((Vector(q) - Vector(p)).length, w, h, m), ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, 0), (0, 0, math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))))
    if k in (0, 2): a = 90 if g.random() < .5 else -90; T = [polar(r, a + i * 120) for i in range(3)]; O += [L(T[i], T[(i + 1) % 3]) for i in range(3)]
    if k in (1, 2, 3): q = r * (.95 if k != 2 else .38); O += [L(polar(q, i * 24), polar(q, i * 24 + 24)) for i in range(15)]
    if k == 0: O.append(L((-r * .45, 0), (r * .45, 0)))
    if k == 1: O += [L((0, -r * 1.5), (0, -r)), L((-r * .4, -r * 1.25), (r * .4, -r * 1.25))]
    if k == 3: O.append(at(turned([(w * 1.3, 0), (w * 1.3, h), (.01, h)], m, 10), (0, 0, 0)))
    return O
def rivets(n, r, z, m="gilt", s=.16, face=0): return [ball(*polar(r, i * 360 / n + face), z, s, m, 1, 8) for i in range(n)]
def voussoir(w, h, m, n=9, t=1.6, d=1.4):
    """an arch built from separate cut stones. Same outline as arch(0, w, h)"""
    O = []; r = w / 2; s = h - r; k = max(2, round(s / 2)); g = random.Random(int(w * 7 + h))
    for sd in (-1, 1):
        for i in range(k): O.append(at(bar(t * g.uniform(.92, 1.15), d + g.uniform(-.1, .2), s / k - .08, m, .12), (sd * (r + t / 2), 0, i * s / k)))
    for i in range(n):
        a = (i + .5) * 180 / n; x, z = polar(r + t / 2, a); big = 1.25 if i == n // 2 else 1; O.append(at(bar(pi * (r + t * .5) / n - .06, (d + g.uniform(-.1, .2)) * big, t * big, m, .12), (cos(rad(a)) * r, 0, s + sin(rad(a)) * r), (0, 90 - a, 0)))
    return O
def shingles(r0, z0, r1, z1, rows, m, flare=0, seed=0):
    """a round roof laid shingle by shingle"""
    g = random.Random(seed); O = []; L = math.hypot(r0 - r1, z1 - z0) / rows; pitch = math.degrees(math.atan2(z1 - z0, r0 - r1))
    bm = bmesh.new()
    for i in range(rows):
        t = i / rows; r = r0 + (r1 - r0) * t + flare * (1 - t) ** 3; z = z0 + (z1 - z0) * t - flare * .4 * (1 - t) ** 3; w = max(.5, L * .8); n = max(6, int(2 * pi * r / w))
        for k in range(n):
            a = (k + .5 * (i % 2)) * 360 / n + g.uniform(-1, 1); q = 2 * pi * r / n * .5 * g.uniform(.9, 1); M = Matrix.Rotation(rad(a), 4, "Z") @ Matrix.Translation((r, 0, z)) @ Matrix.Rotation(rad(-(90 - pitch) + g.uniform(-3, 5)), 4, "Y"); e = L * 1.35; o = g.uniform(-.1, .1) * L
            V = [bm.verts.new(M @ Vector(p)) for p in ((.16, -q, o + .12 * L), (.2, -q * .5, o), (.2, q * .5, o), (.16, q, o + .12 * L), (.05, q * .9, e), (.05, -q * .9, e), (-.12, -q, o + .12 * L), (-.1, -q * .5, o), (-.1, q * .5, o), (-.12, q, o + .12 * L))]
            for f in ((0, 1, 2, 3, 4, 5), (0, 6, 7, 1), (1, 7, 8, 2), (2, 8, 9, 3), (3, 9, 4), (0, 5, 6)): bm.faces.new([V[j] for j in f])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return [obj(bm, m, False)]
def bvh(o): bpy.context.view_layer.update(); return BVHTree.FromPolygons([o.matrix_world @ v.co for v in o.data.vertices], [p.vertices[:] for p in o.data.polygons])
def stick(T, p, c):
    """the spot on a sculpted body seen from p when looking at c"""
    p, c = Vector(p), Vector(c); h, n, *_ = T.ray_cast(p, (c - p).normalized()); return (h, n) if h else (c, (p - c).normalized())
def onto(o, h, n, spin=0, sink=0):
    o.matrix_basis = Matrix.Translation(h - n * sink) @ n.to_track_quat("Z", "Y").to_matrix().to_4x4() @ Matrix.Rotation(rad(spin), 4, "Z") @ o.matrix_basis; return o
def seam(T, pts, c, r, m):
    pts = [Vector(p) for p in pts]; pts = [a.lerp(b, i / 5) + noise.noise_vector(a.lerp(b, i / 5) * 1.7) * .34 for a, b in zip(pts, pts[1:]) for i in range(5)] + [pts[-1]]
    P = [stick(T, p, c) for p in pts]; return sweep([h + n * r * .15 for h, n in P], [r * (.7 + .45 * sin(i * 1.9)) * min(1, i / 3 + .15, (len(P) - 1 - i) / 4 + .1) for i in range(len(P))], m, 7)

# ---------- pieces ----------
def gem(r, h, m, seed=0):
    """one crystal: uneven facets, a slanted broken tip, and bright worn edges"""
    g = random.Random(seed); n = 6; bm = bmesh.new(); A = [k * 2 * pi / n + g.uniform(-.2, .2) for k in range(n)]; tip = Vector((g.uniform(-.25, .25) * r, g.uniform(-.25, .25) * r, h)); R = []
    for q, z, j in ((.72, -h * .1, 0), (1, h * .2, .02), (.93, h * .74, .07)): R.append([bm.verts.new((cos(a) * r * q, sin(a) * r * q, z + g.uniform(-j, j) * h)) for a in A])
    top = [bm.verts.new(tip + Vector((cos(a) * r * .16, sin(a) * r * .16, g.uniform(-.02, .01) * h))) for a in A]; R.append(top)
    for a, b in zip(R, R[1:]):
        for k in range(n): bm.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]))
    bm.faces.new(top); bm.faces.new(R[0][::-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    res = bmesh.ops.bevel(bm, geom=list(bm.edges), offset=r * .03, segments=1, affect="EDGES", profile=.5); edge = set(res["faces"]); b2 = bm.copy(); idx = {f.index for f in edge}; bm.faces.ensure_lookup_table(); [setattr(f, "index", i) for i, f in enumerate(bm.faces)]
    b2.free(); E2 = bmesh.new()
    for f in edge: E2.faces.new([E2.verts.new(v.co) for v in f.verts])
    bmesh.ops.delete(bm, geom=list(edge), context="FACES"); return [obj(bm, m, False), obj(E2, m + "E", False)]
def cluster(h, seed, m, n=9, lean=30):
    g = random.Random(seed); O = []
    for i in range(n):
        k = 1 if i == 0 else g.uniform(.3, .72) if i < n * .55 else g.uniform(.1, .28); r = h * k * g.uniform(.085, .125); a = g.uniform(0, 6.283); d = 0 if i == 0 else g.uniform(.08, .17 if i < n * .55 else .27) * h; q = g.uniform(8, lean) if i else 3
        O += [at(o, (cos(a) * d, sin(a) * d, 0), (-sin(a) * q, cos(a) * q, 0)) for o in gem(r, h * k, m, seed * 31 + i)]
    return O
def wizard(c, seed=0):
    g = random.Random(seed); robe, inner = "robe_" + c, "robe_" + c; bm = bmesh.new(); N = 88; prof = [(1.42, .02), (1.40, .25), (1.22, .9), (1.0, 1.7), (.78, 2.35), (.74, 2.5), (.8, 2.75), (.78, 3.2), (.5, 3.55), (.3, 3.75)]; R = []
    for i, (r, z) in enumerate(prof):
        f = max(0, 1 - z / 2.5); R.append([bm.verts.new((cos(a) * r * (1 + f * (.075 * sin(11 * a + 1.5 * z) + .04 * sin(5 * a + seed))), sin(a) * r * (1 + f * (.075 * sin(11 * a + 1.5 * z) + .04 * sin(5 * a + seed))), z)) for a in [k * 2 * pi / N for k in range(N)]])
    for a, b in zip(R, R[1:]):
        for k in range(N): bm.faces.new((a[k], a[(k + 1) % N], b[(k + 1) % N], b[k]))
    P = [obj(bm, robe)]
    hem = [(cos(a) * 1.41 * (1 + .1 * sin(11 * a + .3) * .75 + .04 * sin(5 * a + seed)), sin(a) * 1.41 * (1 + .1 * sin(11 * a + .3) * .75 + .04 * sin(5 * a + seed)), .16) for a in [k * 2 * pi / N for k in range(N + 1)]]; P.append(sweep(hem, [.075] * len(hem), "gilt", 6))
    P += [at(turned([(.78, 0), (.84, .05), (.84, .27), (.78, .32)], "plank", 32), (0, 0, 2.34)), at(bar(.42, .12, .36, "gilt", .04), (0, -.83, 2.32)), at(sculpt([ball(0, 0, 0, .26, "plank", 1.1)], .05, 1, .02, 1, 500), (.7, -.45, 2.05)), at(turned([(.1, 0), (.13, .12), (.12, .3), (.05, .36), (.06, .46)], "vial", 12), (-.55, -.68, 1.95)), at(turned([(.09, .02), (.11, .12), (.01, .2)], "tip", 12), (-.55, -.68, 1.95))]
    P.append(sculpt([at(turned([(1.02, 0), (.98, .1), (.62, .62), (.36, .8)], robe, 32), (0, .02, 2.98))], .06, 2, .05, .7, 2600, seed=seed)); P.append(at(turned([(1.03, 0), (1.07, .05), (1.02, .1)], "gilt", 40), (0, .02, 2.97))); P.append(ball(0, -.68, 3.32, .13, "gilt", 1, 12))
    for s, A in ((1, [(.6, 0, 3.2), (1.12, -.3, 2.75), (1.32, -.75, 2.7)]), (-1, [(-.6, 0, 3.2), (-1.05, -.12, 2.4), (-1.0, -.5, 1.85)])):
        P.append(sculpt([sweep(A, [.34, .33, .46], robe, 16)], .06, 2, .05, .5, 1600, seed=seed + s)); d = (Vector(A[2]) - Vector(A[1])).normalized(); e = Vector(A[2]) + d * .03; o = turned([(.42, 0), (.5, .03), (.5, .12), (.42, .15)], "gilt", 24); P.append(onto(o, e, d)); P.append(sculpt([ball(*(e + d * .22), .17, "skin", 1.2)] + [sweep([e + d * .25 + Vector((q * .07, 0, .05)), e + d * .42 + Vector((q * .07, -.06, -.02))], [.06, .05], "skin", 7) for q in (-1.4, -.4, .6, 1.5)], .035, 1, 0, 1, 700))
    P.append(sculpt([ball(0, -.05, 4.02, .52, "skin", 1.08, 24), ball(0, -.58, 3.98, .12, "skin", 1.1, 12), ball(.52, 0, 4.02, .1, "skin", 1.6, 10), ball(-.52, 0, 4.02, .1, "skin", 1.6, 10)], .045, 1, 0, 1, 2200)); P += [ball(s * .2, -.53, 4.1, .062, "dark", 1.3, 10) for s in (-1, 1)] + [sweep([(s * .08, -.58, 4.24), (s * .24, -.56, 4.29), (s * .36, -.46, 4.22)], [.03, .055, .02], "beard", 7) for s in (-1, 1)]
    P.append(sculpt([sweep([(x * .24, -.42, 3.86), (x * .22, -.66, 3.55), (x * .1, -.72, 3.0 + abs(x) * .22)], [.2, .2, .03], "beard", 10) for x in (-1.4, -.7, 0, .7, 1.4)], .045, 1, .04, .35, 2000))
    n2 = 64; bm = bmesh.new(); R = []; ax = lambda z: (.06 + .5 * max(0, z - .8) ** 1.7, .1 + .15 * z)                    # a hat with a sagging tip, creases and a wavy brim
    for r, z in ((.5, -.02), (1.36, -.08), (1.4, -.02), (1.3, .05), (.58, .1), (.54, .4), (.47, .7), (.42, .95), (.34, 1.25), (.26, 1.55), (.17, 1.8), (.07, 1.98), (.01, 2.02)):
        x0, y0 = ax(z) if z > .1 else (.06, .1); R.append([bm.verts.new((x0 + cos(a) * r * (1 + (.04 * sin(3 * a + z * 5) if z > .2 else 0)), y0 + sin(a) * r, z - (max(0, z - 1.3) ** 2 * .9) + (.1 * sin(3 * a + seed) * (r > 1.2)))) for a in [k * 2 * pi / n2 for k in range(n2)]])
    for a, b in zip(R, R[1:]):
        for k in range(n2): bm.faces.new((a[k], a[(k + 1) % n2], b[(k + 1) % n2], b[k]))
    P.append(at(obj(bm, robe), (-.06, -.02, 4.3), (-7, 0, 0))); P += [at(turned([(.6, 0), (.63, .04), (.6, .24), (.55, .27)], "plank", 32), (0, .08, 4.4), (-7, 0, 0)), at(bar(.3, .1, .3, "gilt", .03), (0, -.55, 4.45), (-7, 0, 0))]
    P.append(sculpt([sweep([(1.42 + .05 * sin(z * 2.2), -.98, z) for z in [i * .45 for i in range(13)]], [.085 + .02 * sin(i * 2.3) for i in range(13)], "plank", 10)] + [sweep([(1.42 + cos(a) * .3 * k, -.98 + sin(a) * .3 * k, 5.3 + q) for q, k in ((0, .2), (.3, 1), (.62, 1.05), (.85, .6))], [.07, .06, .05, .02], "plank", 8) for a in (.4, 2.5, 4.6)], .04, 1, .02, .4, 2200)); return P + [at(o, (1.42, -.98, 5.42)) for o in gem(.17, .55, "tipx", 3)]
