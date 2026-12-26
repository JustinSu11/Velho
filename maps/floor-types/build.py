"""One design per floor type, each drawn from the shared traits of its type (see README).
Run: python build.py sanctuary|fight|boss|checkpoint clay|color|final [view...]. Needs `pip install bpy`.
Blue light always means the same thing: a gate, so you are safe. Fight and boss floors never use that blue."""
import os, sys, math, random, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from claykit import *; import claykit as C
from forms import *; from forms import at
import looks as K, tex, detail as X
import numpy as np
SCENE, MODE = sys.argv[1], sys.argv[2]; OUT = os.path.join(HERE, "out", SCENE); os.makedirs(OUT, exist_ok=True)
new(); C.WATER[0] = None
sin, cos, pi, rad = math.sin, math.cos, math.pi, math.radians
S = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(max(0, min(1, (x - a) / (b - a))))

# ---------- shared small things ----------
def ell(x, y, z, rx, ry, rz, m, rot=(0, 0, 0), sides=22): return at(turned([(max(.01, sin(pi * i / 14)), -cos(pi * i / 14)) for i in range(15)], m, sides), (x, y, z), rot, (rx, ry, rz))
def ring(r, w, h, z, m, sides=64): return at(turned([(r - w / 2, 0), (r - w / 2, h), (r + w / 2, h), (r + w / 2, 0), (r - w / 2, 0)], m, sides), (0, 0, z)) if w < 2 * r else None
def band(r0, r1, h, z, m, sides=72):
    """flat ring without end caps"""
    bm = bmesh.new(); P = [(r0, 0), (r0, h), (r1, h), (r1, 0)]; R = [[bm.verts.new((cos(k * 2 * pi / sides) * r, sin(k * 2 * pi / sides) * r, z + q)) for k in range(sides)] for r, q in P]
    for i in range(4):
        a, b = R[i], R[(i + 1) % 4]
        for k in range(sides): bm.faces.new((a[k], b[k], b[(k + 1) % sides], a[(k + 1) % sides]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return obj(bm, m, False)
def polar(r, deg): return cos(rad(deg)) * r, sin(rad(deg)) * r
def flat_mesh(pts, m, z=0): return at(cutout(pts, [], .16, m, .03), (0, 0, z), (-90, 0, 0))
def blob(r, seed, n=26):
    g = random.Random(seed); a = [g.uniform(0, 6.28) for _ in range(3)]; return [(cos(t) * r * (1 + .16 * sin(2 * t + a[0]) + .09 * sin(3 * t + a[1]) + .05 * sin(5 * t + a[2])), sin(t) * r * (1 + .16 * sin(2 * t + a[0]) + .09 * sin(3 * t + a[1]))) for t in [i * 2 * pi / n for i in range(n)]]
ROBES = dict(red="#C8453C", gold="#D9A13A", teal="#2C9A93", plum="#7A4AA8", navy="#3A5AA8", rose="#D8708A")
def wizards():
    for i, (n, c) in enumerate(ROBES.items()): X.cloth("robe_" + n, c); piece("wiz_" + n, X.wizard(n, i))
def orb_gate(r=5):
    """our gate: a ball of blue light held by four stone fingers"""
    P = [at(turned([(r * 2.46, 0), (r * 2.46, .5), (r * 2.05, .5), (r * 2.05, 1.5), (r * 1.65, 1.5), (r * 1.65, 2.5), (.01, 2.5)], "dark", 64)), band(r * 1.15, r * 1.3, .16, 2.95, "gate", 72)]
    for q0, q1, z, n in ((1.98, 2.5, .0, 30), (1.6, 2.1, 1.0, 26), (1.3, 1.7, 2.0, 22)): P += X.ringtiles(r * q0, r * q1, n, ["cut"], .95, z, .1, n)
    P += X.ringtiles(.6, r * 1.14, 9, ["cut"], .95, 2.0, .1, 3) + [at(o, (*polar(r * 1.48, 22.5 + k * 45), 2.94)) for k in range(8) for o in X.glyph(r * .1, k + 1, "gate", r * .02, .06)]
    for k in range(4):
        a = pi / 4 + k * pi / 2; c, s = cos(a), sin(a); W = [(c * r * 1.45, s * r * 1.45, 2), (c * r * 1.75, s * r * 1.75, r * .9 + 2), (c * r * 1.6, s * r * 1.6, r * 1.8 + 2), (c * r * .95, s * r * .95, r * 2.7 + 2)]; P.append(sculpt([sweep(W, [r * .27, r * .24, r * .18, r * .05], "cut", 14), at(block(r * .75, r * .75, r * .3, "cut"), (c * r * 1.45, s * r * 1.45, 2), (0, 0, 45))], r / 22, 1, .07, 1.4, 2400, seed=k))
        for t, q in ((.12, .285), (.5, .235), (.85, .15)):
            i = min(2, int(t * 3)); f = t * 3 - i; p = Vector(W[i]).lerp(Vector(W[i + 1]), f); n = (Vector(W[i + 1]) - Vector(W[i])).normalized(); P.append(X.onto(at(turned([(r * q, -.12 * r), (r * q * 1.12, -.07 * r), (r * q * 1.12, .07 * r), (r * q, .12 * r)], "gilt", 24), (0, 0, 0)), p, n))
        P += [at(o, (c * r * .9, s * r * .9, r * 2.62 + 2)) for o in X.gem(r * .11, r * .42, "gate", k)[:1]]
    for q, tx, ty in ((1.13, 62, 18), (1.2, -50, 34)): P.append(at(band(r * q, r * (q + .035), r * .05, 0, "gilt", 96), (0, 0, r * 1.35 + 3), (tx, ty, 0)))
    return P + [ell(0, 0, r * 1.35 + 3, r, r, r, "orb", sides=48)]
def lights(rows):
    for loc, w, size, hexc in rows:
        l = bpy.data.lights.new("pt", "POINT"); l.energy = w; l.shadow_soft_size = size; l.color = K.lin(hexc)[:3]; o = bpy.data.objects.new("pt", l); o.location = loc; o.visible_glossy = False; bpy.context.scene.collection.objects.link(o)
def base(pal, seed=8, **air):
    K.AIR.update(**air); sky = K.materials(pal, 1024, sky_seed=seed); X.common(); K.solid("cut", K.image("t_cut", tex.rock(1024, pal.get("trim", K.PALETTE["trim"]), 41)), .09, amount=.4, edge=1.1); K.flat("tipx", "#FFD890", 1.6); K.flat("tipxE", "#FFF4D8", 2.6); K.flat("skin", "#E8B48C"); K.flat("tip", "#FFE2A0", 2.5); K.flat("gate", "#5FC8FF", 2.2)
    orb = tex.ramp(np.clip(tex.fbm(512, 4, 3, 4) * .8 + tex.water(512, 5) * .5, 0, 1), ["#1E78F0", "#4FB4FF", "#A8E6FF", "#FFFFFF"]); K.solid("orb", K.image("t_orb", orb), .12, amount=0, edge=0, glow=1.5); return sky
def bare(*names):
    """same painted stone, without the grass that claykit grows on top of it"""
    for n in names: K.solid(n, bpy.data.images["t_" + n], .06)
def night(pal, seed): return K.image("t_sky", tex.sky(4096, seed, *pal, banks=0))      # no puffy clouds indoors
def dust(n, box, m, lo, hi, clear, seed=4):
    g = random.Random(seed); bm = bmesh.new()
    for _ in range(n):
        p = Vector((g.uniform(*box[0]), g.uniform(*box[1]), g.uniform(*box[2]))); s = g.uniform(lo, hi)
        if any((p - Vector(e)).length < 12 for e in clear): continue
        V = [bm.verts.new(p + Vector(q) * s) for q in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1.4), (0, 0, -1.4))]
        for a, b, c in ((0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5)): bm.faces.new((V[a], V[b], V[c]))
    fx(obj(bm, m, False))
def pick(f, ok, tries=80):
    def q(r):
        for _ in range(tries):
            p = f(r)
            if ok(*p): return p
        return p
    return q
def drop(names, n, spot, scale, gap, seed, z=None):
    """scatter on top of big pieces, where claykit's own scatter refuses to go"""
    g = random.Random(seed); D = []
    for _ in range(n * 12):
        if len(D) == n: break
        x, y = spot(g); k = g.uniform(*scale); nm = g.choice(names); q = bpy.data.collections[nm]["size"][0] * k * gap
        if any(math.hypot(x - a, y - b) < q + c for a, b, c in D): continue
        h = z if z is not None else C.ground_z(x, y)
        if h is not None: put(nm, x, y, 2, z=h - .15, yaw=g.uniform(0, 360), scale=k); D.append((x, y, q))
    return len(D)
G = lambda x0, x1, y0, y1: lambda r: (r.uniform(x0, x1), r.uniform(y0, y1))
def climb_spire(r=28, h=620):
    """what every horizon shows: the climb itself, here a braid of three stone trunks"""
    P = [turned([(r * .62, 0), (r * .5, h)], "wall", 24)]
    for k in range(3): P.append(sweep([(cos(k * 2.094 + t * .34) * r * (.72 + .5 * max(0, 1 - t / 5) ** 2), sin(k * 2.094 + t * .34) * r * (.72 + .5 * max(0, 1 - t / 5) ** 2), h * t / 24) for t in range(25)], [r * (.46 + .3 * max(0, 1 - t / 5) ** 2) for t in range(25)], "wall", 14))
    return P

# =====================================================================================================
def sanctuary():
    """Safe zone: a round, open plaza with the gate at its center, low homes all around it, wide sky above.
    Ours sits inside the stump of a colossal tree: the wood's rings are the paving and shops are carved in the bark."""
    V = dict(arrival=dict(eye=(-13, -63, 57), look=(5, 14, 36), lens=21), close=dict(eye=(-9, 30.5, 36.6), look=(-20.5, 57, 38.6), lens=24), street=dict(eye=(-19, -36, 36.8), look=(5, 14, 39.5), lens=20))
    sky = base(dict(bark=["#4A3552", "#7E5A56", "#B08763", "#E2BE8C"], trim=["#8C8CB4", "#C4BCC0", "#E9DEC6", "#FFF6DC"], wall=["#7F92C8", "#AFBEDC", "#D6DEE6", "#F7F2E2"], accent=["#8A3B4A", "#C2604E", "#E79A62", "#FFD08A"], flower=["#C0407A", "#FF8A5C", "#FFD866"], lamp="#FFC468", dark="#3A2A44"),
               8, sun=(40, -48), spots=[(0, 0, 78)], near="#5AA2E4", far="#BFE3F2", mist="#E6F4F6", mist_z=8, start=120, d=620)
    K.solid("ring1", K.image("t_r1", tex.bark(512, ["#9A7050", "#B88C64", "#CDA679", "#DDBE90"], 4)), .025, amount=0, edge=.5); K.solid("ring2", K.image("t_r2", tex.bark(512, ["#7E5644", "#9A7050", "#B08560", "#C49C74"], 5)), .025, amount=0, edge=.5)
    K.sky_light(sky, turn=150, fill="#6C94F4", power=4.0, sun_hex="#FFE6B8"); F = 30
    def height(x, y):
        r = math.hypot(x, y); n = noise.noise(Vector((x, y, 3)) * .02) * 9 + noise.noise(Vector((x, y, 0)) * .07) * 2
        out = 5 + n + 22 * S(150, 235, r + n) ; valley = -9 * math.exp(-((x * .6 + y - 135 + 14 * sin(x * .03)) / 26) ** 2) * S(80, 110, r); return F - .6 if r < 64 else (out + valley) * S(66, 88, r) + (F - 3) * (1 - S(66, 88, r))
    land(520, 3.2, height, "ground"); C.WATER[0] = 0; lake(500, 330, (0, 120), height, 4)
    for n, c in dict(pink=("#A8327A", "#F0609C", "#FFB4CC"), gold=("#D0701A", "#FFA820", "#FFD860"), white=("#8E9AE0", "#E6E4FA", "#FFFFFF"), coral=("#A02A48", "#FF5448", "#FF9A78")).items():
        K.leafy("fl_" + n, bpy.data.images["t_leaf"], *c); g = random.Random(n)
        piece("bed_" + n, pad((0, 0, .5), 2, 1.8, .9, 22, "leaf", 3, .5) + [card_mesh([(Vector((cos(k * 2.4) * 2.1 * (k / 24) ** .5, sin(k * 2.4) * 2.1 * (k / 24) ** .5, 1.35 + .3 * sin(k * 1.7))), Vector((.72, 0, .1 * sin(k))), Vector((0, .72, .22)), Vector((0, -.2, 1)), .85) for k in range(24)], "fl_" + n)])
    KEEP.extend([(0, 0, 15), (V["arrival"]["eye"][0], V["arrival"]["eye"][1], 9), (V["street"]["eye"][0], V["street"]["eye"][1], 5)])
    P = []; g = random.Random(2); r = 0; rr = [0, 13, 17, 20, 24.5, 27, 31.5, 35, 40, 43, 47.5, 51, 56, 59, 64]      # growth rings as paving
    for i, (a, b) in enumerate(zip(rr[1:], rr[2:])): P.append(band(a, b - .25, 1.2 + (.12 if i % 2 else 0), 0, "ring1" if i % 2 else "ring2"))
    P.append(at(turned([(64, 0), (64, 1.0), (.01, 1.0)], "dark", 72))); P.append(at(turned([(13, 0), (13, 1.2), (.01, 1.2)], "ring2", 48))); piece("floor", P, support=True); put("floor", 0, 0, 2, z=F - .7)
    def rim():
        """living wall of bark: ridged, broken low at the front where the path comes in"""
        bm = bmesh.new(); N = 240; prof = 11; R = []
        for i in range(N):
            a = i * 2 * pi / N; d = abs((a - 1.5 * pi + pi) % (2 * pi) - pi); low = S(.95, .42, d); ridge = .8 * abs(sin(a * 22 + 2 * noise.noise(Vector((cos(a) * 3, sin(a) * 3, 0))))) + 1.4 * noise.noise(Vector((cos(a) * 5, sin(a) * 5, 1)))
            H = (17 + 6 * noise.noise(Vector((cos(a) * 2.2, sin(a) * 2.2, 5))) + 2.4 * noise.noise(Vector((cos(a) * 14, sin(a) * 14, 5)))) * (1 - low) + 1.5 * low; row = []
            for rad_, z in ((62.5, -.5), (62.8, H * .35), (63, H * .7), (63.6, H * .95), (66, H), (70, H - .6), (73.5, H - 1.4), (75 + ridge * 1.2, H * .6), (77 + ridge * 2, 0), (82 + ridge * 4, -14), (94 + ridge * 7, -31)): row.append(bm.verts.new((cos(a) * (rad_ - (ridge * .5 if z > 1 and rad_ < 64 else 0)), sin(a) * (rad_ - (ridge * .5 if z > 1 and rad_ < 64 else 0)), z)))
            R.append(row)
        for i in range(N):
            for k in range(prof - 1): bm.faces.new((R[i][k], R[i][k + 1], R[(i + 1) % N][k + 1], R[(i + 1) % N][k]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return obj(bm, "bark")
    K.solid("bark", bpy.data.images["t_bark"], .05, top=bpy.data.images["t_grass"], topscale=.06, moss=(.7, .95), amount=.35); piece("rim", [rim()], support=True); put("rim", 0, 0, 2, z=F)
    for n, c in dict(red="#D8584A", blue="#4C7FC0", gold="#E9B44C", green="#5E9E6A").items(): X.cloth("cloth_" + n, c)
    def goods(x, y, z, k):
        """what is for sale: bottles, loaves, fruit in a bowl, rolled scrolls"""
        c = ("cloth_red", "cloth_green", "cloth_gold", "cloth_blue", "cloth_red")[(k // 4 + k) % 5]
        if k % 4 == 0: return [at(turned([(.3, 0), (.42, .15), (.42, .55), (.14, .85), (.14, 1.15), (.2, 1.2)], "vial", 16), (x, y, z)), at(turned([(.29, .03), (.4, .16), (.4, .45), (.01, .46)], c, 16), (x, y, z)), at(turned([(.13, 0), (.13, .22), (.01, .24)], "plank", 10), (x, y, z + 1.12))]
        if k % 4 == 1: return [sculpt([ell(x + q * .5, y, z + .24, .42, .26, .26, "gilt", (0, 0, 25))for q in (-.5, .5)], .06, 1, .03, .4, 400)]
        if k % 4 == 2: return [at(turned([(.3, 0), (.62, .3), (.68, .36), (.6, .36), (.01, .2)], "plank", 20), (x, y, z))] + [X.ball(x + cos(a) * .28, y + sin(a) * .28, z + .48, .2, c, 1, 12) for a in (0, 1.57, 3.14, 4.7)] + [X.ball(x, y, z + .68, .2, c, 1, 12)]
        return [at(turned([(.17, -.6), (.17, .6)], "cream", 12), (x + q * .36, y, z + .18 + (q == 0) * .3), (90, 0, 20 * q)) for q in (-1, 0, 1)]
    def barrel(x, y, s=1): return [at(turned([(.8, 0), (.98, .6), (1.02, 1.1), (.98, 1.6), (.8, 2.2), (.74, 2.2), (.7, 2.05), (.01, 2.05)], "plank", 26), (x, y, 0), (0, 0, 0), s)] + [at(turned([(q, 0), (q + .05, .03), (q + .05, .2), (q, .23)], "iron", 26), (x, y, z * s), (0, 0, 0), s) for q, z in ((.9, .3), (.93, 1.65))]
    def crate(x, y, s=1.6, yaw=0): return [at(o, (x, y, 0), (0, 0, yaw)) for o in [X.bar(s, s, s, "plank", .05)] + [at(X.bar(s * 1.04, .16, .22, "plank", .03), (0, q * s * .5, z)) for q in (-1, 1) for z in (0, s - .22)] + [at(X.bar(.16, s * 1.04, .22, "plank", .03), (q * s * .5, 0, z)) for q in (-1, 1) for z in (0, s - .22)]]
    def awning(w, d, drop_, cl, n=10):
        """striped cloth that sags between its poles, with a scalloped hem"""
        O = []; st = w / n
        for i in range(n):
            bm = bmesh.new(); R = []
            for j in range(9): t = j / 8; R.append([bm.verts.new((-w / 2 + st * (i + q), -d * t, -drop_ * t - .35 * sin(pi * t) + .05 * sin(q * pi))) for q in (0, .5, 1)])
            for z, k in ((.35, 1), (.62, .55)): R.append([bm.verts.new((-w / 2 + st * (i + .5 + (q - .5) * k), -d - .03, -drop_ - z * (1 if q == .5 or k == 1 else .85))) for q in (0, .5, 1)])
            for a, b in zip(R, R[1:]):
                for k in range(2): bm.faces.new((a[k], a[k + 1], b[k + 1], b[k]))
            o = obj(bm, cl if i % 2 else "cream"); m = o.modifiers.new("s", "SOLIDIFY"); m.thickness = .08; bake_mods(o); O.append(o)
        return O
    def front(w, h, cl, seed, up=True):
        """a shop front carved into the bark: stone arch, half-open plank door, striped awning, goods, hanging sign"""
        P = X.voussoir(w * .56, h * .8, "cut", 11, 1.5, 2.0) + [at(sculpt([cutout(arch(0, w * 1.02, h * 1.02), [arch(0, w * .56 + 2.4, h * .8 + 1.2)], 1.4, "bark", .3)], .22, 2, .2, 3, 1400, seed=seed), (0, .5, 0)), at(cutout(arch(0, w * .56, h * .8), [], .4, "dark", .05), (0, 1.4, 0)), at(cutout(arch(0, w * .5, h * .74), [], .1, "lamp", .02), (0, 1.15, 0))] + [at(X.bar(w * .5, .5, .16, "plank", .03), (0, .8, z)) for z in (3.7, 5.2)] + [at(o, (0, .75, z), (0, 0, 0), .8) for z in (3.86, 5.36) for i in range(5) for o in goods(-w * .24 + i * w * .12, 0, 0, i * 3 + seed + int(z))]
        dw = w * .56; P += [at(o, (-dw / 2, -.3, 0), (0, 0, -62)) for o in [at(X.bar(dw / 5 - .06, .25, h * .62 + .5 * sin(i * .8), "plank", .05), (dw / 10 + i * dw / 5, 0, .1)) for i in range(5)] + [at(X.bar(dw * .92, .12, .32, "iron", .04), (dw / 2, -.18, z)) for z in (h * .14, h * .46)] + [X.ball(dw * .86, -.3, h * .3, .16, "gilt")]]
        P += [at(o, (0, -.4, h * .9)) for o in awning(w * 1.44, 4.4, 2.0, cl)] + [at(turned([(.26, 0), (.26, .3), (.16, .4), (.15, h * .9 - 2.2), (.24, h * .9 - 2.1), (.24, h * .9 - 1.9)], "plank", 14), (s * w * .68, -4.7, 0)) for s in (-1, 1)]
        P += [at(X.bar(w * .15 - .05, .3, 2.5, "plank", .05), (-w * .375 + i * w * .15, -4.5, 0)) for i in range(6)] + [at(X.bar(w * 1.0, 2.2, .28, "plank", .07), (0, -3.7, 2.55)), at(X.bar(w * .94, .1, .25, "gilt", .03), (0, -4.7, 2.0))]
        for i in range(8): P += goods(-w * .42 + i * w * .12, -3.5 - (i % 2) * .55, 2.84, i + seed)
        P += [at(o, (w * .8, -1.6, 0)) for o in barrel(0, 0)] + crate(-w * .82, -1.4, 1.7, 12) + [at(o, (0, 0, 1.7)) for o in crate(-w * .8, -1.3, 1.1, 40)] + goods(-w * .82, -2.6, 0, seed + 2)
        P += [sweep([(w * .5, -.6, h * .98), (w * .5, -2.6, h * 1.02), (w * .5, -3.4, h * .98)], [.13, .11, .06], "iron", 8), at(turned([(1.0, 0), (1.12, .06), (1.12, .24), (1.0, .3)], "plank", 28), (w * .5 - .15, -2.6, h * 1.02 - 1.5), (0, 90, 0))] + [at(o, (w * .5 + .16, -2.6, h * 1.02 - 1.5), (0, 90, 0)) for o in X.glyph(.62, seed, "gilt", .14, .1)] + [at(turned([(.02, 0), (.02, .5)], "iron", 6), (w * .5, -2.6 + q, h * 1.02 - .5)) for q in (-.4, .4)]
        for s in (-1, 1) if up else ():
            C2 = lambda q, n=24: [(cos(t) * q, sin(t) * q) for t in [i * 2 * pi / n for i in range(n)]]; P += [at(o, (s * w * .36, 0, h + 3.2)) for o in [cutout(C2(1.9), [C2(1.35)], .9, "trim", .1), at(cutout(C2(1.35), [], .1, "lamp", .02), (0, .2, 0)), at(bar_(2.7, .16), (0, -.05, -.08)), at(bar_(.16, 2.7), (0, -.05, -1.35))]] + [at(o, (0, 0, 0)) for o in pad((s * w * .36, -1.0, h + 1.1), 1.7, .5, .5, 16, "leaf", seed + s, .4)] + [at(X.bar(3.6, .8, .6, "plank", .06), (s * w * .36, -.9, h + .5))] + [card_mesh([(Vector((s * w * .36 - 1.4 + k * .4, -1.3, h + 1.5 + .2 * sin(k * 2))), Vector((.34, 0, 0)), Vector((0, .1, .34)), Vector((0, -1, .4)), .9) for k in range(8)], ("fl_pink", "fl_gold", "fl_coral")[seed % 3])]
        return P
    bar_ = lambda w, h: X.bar(w, .16, h, "plank", .03)
    for i, (w, h, c) in enumerate(((9, 10, "cloth_red"), (11, 9, "cloth_gold"), (8, 11, "cloth_blue"), (10, 10, "cloth_green"))): piece(f"front{i}", front(w, h, c, i + 1))
    for i, d in enumerate((-22, 4, 28, 50, 70, 110, 132, 154, 178, 203)): x, y = polar(60.5, d); put(f"front{i % 4}", x, y, 2, yaw=d - 90, z=F + .5, scale=1.22)
    def hut(seed):
        g = random.Random(seed); r = g.uniform(5, 6.5); h = g.uniform(6, 8.5); P = [sculpt([turned([(r, 0), (r * .96, h * .5), (r * 1.02, h)], "trim", 20)], .4, 1, .2, 5, 700, seed=seed), at(turned([(r * 1.2, 0), (r * .85, h * .42), (r * .36, h * .86), (.1, h * 1.2)], "dark", 28), (0, 0, h - .3))] + [at(o, (0, 0, h - .6)) for o in X.shingles(r * 1.42, .2, .25, h * 1.3, 11, "accent", .6, seed)] + [at(turned([(.05, -.6), (.42, -.3), (.42, .1), (.16, .5), (.3, .8), (.02, 1.7)], "gilt", 14), (0, 0, h * 2.25))] + X.rivets(18, r * 1.03, h * .97, "gilt", .16)
        for d in (0, 55, -55): P += [around(o, r + .02, d, h * .36) for o in [cutout(arch(0, 1.9, 3.4), [], .3, "lamp", .05)] + X.voussoir(1.9, 3.4, "cut", 7, .5, .7) + [at(bar_(.14, 3.2), (0, -.25, 0)), at(bar_(1.8, .14), (0, -.25, 1.5)), at(X.bar(2.9, .9, .35, "trim", .06), (0, -.2, -.35))]]
        P += [at(turned([(.8, 0), (.7, 4), (.95, 4.2), (.95, 5), (.6, 5), (.6, 4.6), (.01, 4.6)], "trim", 14), (r * .55, r * .3, h + 1.4)), at(turned([(r * 1.04, 0), (r * 1.1, .15), (r * 1.1, .6), (r * 1.04, .75)], "bark", 36), (0, 0, h * .06))]; return P
    for i in range(3): piece(f"hut{i}", hut(i + 4))
    for i, d in enumerate((14, 40, 62, 90, 120, 143, 166, 192, -10)): x, y = polar(69, d); put(f"hut{i % 3}", x, y, 2, yaw=d - 90, z=C.ground_z(x, y) - 1.5, scale=.95 + .12 * (i % 3)) if C.ground_z(x, y) else None
    piece("gate", orb_gate(5.2)); put("gate", 0, 0, 5, z=F + .5)
    piece("newtree", tree(64, 74, 12, "leaf", limbs=7, cards=120), foot=.1); put("newtree", 72, 30, 2, z=F + 8, yaw=30)
    for i in range(3): piece(f"tree{i}", tree(24 + i * 6, 25 + i * 5, 30 + i, "leaf" if i else "leaf2", limbs=5, cards=70), foot=.12)
    piece("lamp_post", [at(turned([(.8, 0), (.8, .25), (.55, .4), (.5, .8), (.24, 1.1), (.2, 7.4), (.3, 7.5), (.3, 7.7), (.18, 7.8), (.18, 8.2)], "iron", 14)), sweep([(0, 0, 7.6), (.5, 0, 8.7), (1.2, 0, 8.9), (1.6, 0, 8.45)], [.13, .12, .1, .08], "iron", 9), at(turned([(.34, 0), (.5, .12), (.5, 1.0), (.34, 1.1)], "lamp", 8), (1.6, 0, 6.95)), at(turned([(.72, 0), (.66, .12), (.2, .5), (.08, .7)], "iron", 8), (1.6, 0, 8.02)), at(turned([(.5, 0), (.56, .08), (.3, .16)], "iron", 8), (1.6, 0, 6.85))] + [at(turned([(.045, 0), (.045, 1.1)], "iron", 6), (1.6 + cos(a) * .52, sin(a) * .52, 6.95)) for a in [k * pi / 4 for k in range(8)]])
    def stall(c):
        P = [at(X.bar(.95, .3, 2.6, "plank", .05), (-3 + i, -1.4, 0)) for i in range(7)] + [at(X.bar(7, 2.8, 2.5, "bark", .1), (0, .2, 0)), at(X.bar(7.6, 3.6, .3, "plank", .07), (0, 0, 2.65))] + [at(turned([(.24, 0), (.24, .3), (.16, .4), (.15, 7)], "plank", 12), (sx * 3.6, sy * 2, 0)) for sx in (-1, 1) for sy in (-1, 1)]
        P += [at(o, (0, 0, 9.0), (0, 0, q)) for q in (0, 180) for o in awning(8.4, 3.2, 1.7, c, 8)] + [at(turned([(.14, -4.3), (.14, 4.3)], "plank", 10), (0, 0, 8.95), (0, 90, 0))] + barrel(4.9, -.4, .9) + crate(-5, .2, 1.6, 20)
        for i in range(8): P += goods(-3.1 + i * .88, -.6 + (i % 2) * .9, 2.96, i + len(c))
        return P + [at(turned([(.3, 0), (.36, .1), (.36, .6), (.3, .7)], "lamp", 12), (s * 3.6, -2.2, 5.6)) for s in (-1, 1)] + [at(turned([(.46, 0), (.1, .4)], "iron", 12), (s * 3.6, -2.2, 6.25)) for s in (-1, 1)]
    for i, c in enumerate(("cloth_red", "cloth_gold", "cloth_blue")): piece(f"stall{i}", stall(c))
    for i, d in enumerate((18, 62, 118, 162, 205, 338)): x, y = polar(46, d); put(f"stall{i % 3}", x, y, 2, yaw=d - 90 + (i % 2) * 14, z=F + .5)
    for i in range(12): x, y = polar(37.5, i * 30 + 15); put("lamp_post", x, y, 2, yaw=i * 30 + 195, z=F + .5)
    for i in range(2): piece(f"bush{i}", bush(3 + i)); piece(f"tuft{i}", tuft(2.6 + i * .7, 1 + i)); piece(f"flowers{i}", flowers(2 + i))
    for k, n in enumerate(("pink", "white", "gold", "coral")):
        bed = lambda r, k=k: (lambda a, q: (cos(a) * q, sin(a) * q))(rad(45 + 90 * k + r.uniform(-29, 29)), r.uniform(21.5, 31))
        print("beds", drop(["bed_" + n], 60, bed, (.55, .85), .3, 3 + k, F + .5), drop(["tuft0"], 14, bed, (.4, .6), .2, 4, F + .5))
    wizards(); W = list(ROBES); g = random.Random(6)
    for i, (x, y, yaw) in enumerate(((-3, -21, 175), (1.5, -23, 200), (13, -16, 300), (-15, 9, 80), (17, 10, 120), (4, 20, 20), (-34, -12, 60), (-39, 16, 250), (37, -20, 100), (40, 12, 260), (-20, 41, 0), (22, 41, 20), (-10, -40, 160), (13, -44, 190), (6, 36, 330), (-44, -9, 250), (-28, 30, 200), (-24, 32, 40), (30, 27, 330), (33, 24, 150), (-8, 46, 10), (47, -8, 95), (24, -36, 220), (27, -34, 40))): put("wiz_" + W[i % 6], x, y, 2, yaw=yaw, z=F + .55)
    out = lambda lo, hi: pick(G(-240, 240, -80, 255), lambda x, y: math.hypot(x, y) > 96 and lo < height(x, y) < hi)
    print("trees", scatter(["tree0", "tree1", "tree2"], 70, out(3, 60), 3, scale=(.7, 1.3), gap=.5, seed=5), scatter(["bush0", "bush1"], 70, out(1, 60), 3, scale=(.8, 1.6), gap=.6, seed=7)); on = pick(G(-80, 80, -80, 80), lambda x, y: 65 < math.hypot(x, y) < 74)
    print("rim", drop(["bush0", "bush1"], 40, on, (.4, .8), .35, 8), drop(["tuft0", "flowers0", "flowers1"], 170, on, (.7, 1.3), .25, 9))
    for i in range(3): piece(f"peak{i}", [peak(120, 110 + 45 * i, "peak", i + 8)])
    for i in range(9): a = rad(-80 + i * 20); put(f"peak{i % 3}", sin(a) * 640, cos(a) * 640, 2, z=-20, yaw=i * 77)
    piece("spire", climb_spire(34, 700)); put("spire", -135, 520, 2, z=-10)
    def isle(s, seed): return [sculpt([at(turned([(s * .06, -s * .5), (s * .3, -s * .3), (s * .75, -s * .1), (s, 0), (s * .97, s * .06)], "rock", 20), (0, 0, 0))], s / 18, 1, s * .06, s * .3, 1400, seed=seed)] + tree(s * .42, s * .5, seed, "leaf", 4, 34)
    piece("isle", isle(34, 3)); put("isle", 150, 330, 2, z=126); put("isle", -40, 420, 2, z=165, scale=.7, yaw=60); put("isle", -250, 330, 2, z=120, scale=.8, yaw=120)
    def air():
        for x, y, z, w, h in ((0, 150, 14, 420, 34), (120, 240, 24, 260, 40), (-150, 230, 24, 260, 44)): sheet("mist", w, h, (x, y, z), V["arrival"]["eye"])
        for x, y, w in ((-30, 20, 14), (24, 30, 10)): sheet("ray", w, 130, (x, y, 70), V["arrival"]["eye"], -26)
        dust(260, ((-60, 60), (-50, 60), (31, 62)), "tip", .05, .13, [v["eye"] for v in V.values()]); lights([((0, 0, F + 10), 9000, 5, "#6FC4FF"), ((-17, 50, F + 6.5), 1500, 2, "#FFC070")])
    return V, air, dict(grade=dict(shadow="#2438A8", lift=.2, contrast=1.14))

# =====================================================================================================
def fight():
    """Regular fight floor: one strong natural idea pushed to the limit, one open area, and you look tiny.
    Ours is Crystal Caverns: ONE slate arena in a flooded cavern, crystals as the only light, the way on right at its edge."""
    V = dict(arrival=dict(eye=(-20, -102, 41), look=(2, 10, 19), lens=22), close=dict(eye=(-8, -9, 19.2), look=(2, 11, 19), lens=26), ledge=dict(eye=(-5, -43, 21.5), look=(3, 30, 28), lens=19))
    sky = base(dict(rock=["#0E1024", "#1E2340", "#363C5E", "#6C7090"], grass=["#101428", "#20284A", "#38426A", "#5E6E98"], wall=["#12142A", "#252B4A", "#414A6E", "#7C86A6"], trim=["#6A6C96", "#A4A2B8", "#D2CCC8", "#F6EEDC"], bark=["#8E93B8", "#BFC4DA", "#E2E6F0", "#FFFFFF"], accent=["#34104E", "#7424A0", "#C24CE0", "#FFB4FF"],
                    water=["#0A1436", "#1C3F78"], sky=["#04061A", "#0B1238", "#1B2A62", "#33508E", "#0A1030"], lamp="#FF8AF0", dark="#05060F"), 5, sun=(58, -30), spots=[(0, 0, 44), (8, 66, 26)], near="#1A2A6A", far="#3A66B0", mist="#4C7AD0", mist_z=2, mist_max=.3, start=80, d=420, cool="#5660C0")
    cr = lambda n, c, glow: K.solid(n, K.image("t_" + n, tex.ramp(np.clip(tex.fbm(1024, 4, 7, 4) * .75 + tex.fbm(1024, 16, 8, 3) * .3 - .05, 0, 1), c)), .05, amount=.55, edge=1, glow=glow, shade=c[0])
    cr("crysV", ["#4A1A9A", "#8A3CE8", "#C98AFF", "#E8C8FF"], .42); cr("crysP", ["#8A1470", "#E0409C", "#FF9AC8", "#FFD0E4"], .42); cr("crysO", ["#A83C18", "#F08030", "#FFC070", "#FFE8B0"], .8)
    K.solid("path", K.image("t_path", tex.rock(512, ["#6A6C96", "#A4A2B8", "#D2CCC8", "#F6EEDC"], 4)), .06, amount=0, edge=.9); K.solid("slate2", K.image("t_sl2", tex.rock(1024, ["#20264A", "#454D7C", "#7680AA", "#BCC4DC"], 14)), .11, amount=.2, edge=1.2, fine=.95); K.solid("chitin", K.image("t_chi", tex.rock(1024, ["#0E1028", "#2C2E58", "#565A8C", "#A6A4D4"], 15)), .34, amount=.3, edge=1.5, fine=.9); K.flat("eye", "#FF3A1C", 2.2)
    K.solid("wall", bpy.data.images["t_rock"], .11, amount=.35, edge=1.2, fine=.95); K.water_mat("water", bpy.data.images["t_caustic"], "#070D2C", "#182E6E", foam="#3558A8")
    sky = night(["#04061A", "#0B1238", "#1B2A62", "#33508E", "#0A1030"], 5)
    K.solid("acid", K.image("t_acid", tex.strokes(tex.fbm(256, 5, 3, 3), ["#2E9A2A", "#62D02E", "#A8F04A", "#E8FF9A"], 700, 16, 9, .6, .8, 3, .05)), .12, amount=0, edge=0, glow=.8); K.flat("oilp", "#0B0913"); K.sky_light(sky, turn=0, fill="#4C5CD8", power=2.0, amount=.8, sun_hex="#B8C8FF", below="#5A2A9A"); Z = 14
    def height(x, y):
        n = noise.noise(Vector((x, y, 2)) * .03) * 5 + noise.noise(Vector((x, y, 0)) * .1); side = abs(x - 6 * sin(y * .03)) + n * 2.2; r = max(S(66, 126, side) * 92, S(74, 138, y + n * 3) * 96); k = r / 11; f = k - math.floor(k); return -9 + n * .3 + (math.floor(k) + S(.72, .98, f)) * 11
    land(400, 2.4, height, "ground"); K.solid("ground", bpy.data.images["t_rock"], .05, top=bpy.data.images["t_sl2"], topscale=.05, moss=(.6, .8), amount=0, edge=.9); C.WATER[0] = 0; lake(200, 300, (0, 20), height)
    def strata(r, h, seed, topm="slate2", under=.62):
        """a stack of thin slabs, each a slightly different outline"""
        g = random.Random(seed); P = []; z = 0; i = 0; a = [g.uniform(0, 6.28) for _ in range(3)]
        while z < h:
            t = min(g.uniform(1.1, 2.6), h - z + .01); q = z / h; rr = r * (under + (1 - under) * q ** 1.6 + g.uniform(-.07, .05)) if z + t < h else r; last = z + t >= h; o = turned([(rr * .97, 0), (rr, t * .3), (rr, t * .8), (rr * .975, t)], topm if last or i % 3 == 0 else "wall", 40); dx, dy = g.uniform(-.05, .05) * r, g.uniform(-.05, .05) * r
            for v in o.data.vertices: b = math.atan2(v.co.y, v.co.x); s = 1 + .09 * sin(2 * b + a[0]) + .06 * sin(3 * b + a[1] + i * .15) + .03 * sin(7 * b + a[2] + i); v.co.x *= s; v.co.y *= s
            P.append(at(o, (0 if last else dx, 0 if last else dy, z))); z += t; i += 1
        return P
    K.solid("arena", K.image("t_arena", tex.rock(512, ["#4A4E80", "#7A7C9E", "#A6A4B4", "#CFC8C4"], 8)), .09, amount=0, edge=.8, fine=.85)
    K.flat("vein", "#B060FF", 1.8); K.solid("arenaB", K.image("t_arB", tex.rock(1024, ["#3E4270", "#6A6C92", "#9294AC", "#BDB8BC"], 12)), .1, amount=0, edge=.9, fine=.85); A = strata(49, 24, 4, "slate2", .74); top = A[-1]; rim = {}
    for v in top.data.vertices: a = round(math.degrees(math.atan2(v.co.y, v.co.x))); rim[a % 360] = max(rim.get(a % 360, 0), v.co.xy.length)
    ks = sorted(rim); edge_ = lambda a: float(np.interp(math.degrees(a) % 360, ks + [360 + ks[0]], [rim[k] for k in ks] + [rim[ks[0]]])) * .985
    A += [at(o, (0, 0, 23.93)) for o in X.shards(49, 150, 5, ["arena", "arena", "arenaB"], .2, .34, 0, edge_)] + [at(o, (0, 0, 23.96)) for o in [poly for poly in [flat_mesh([(cos(t) * edge_(t) * .93, sin(t) * edge_(t) * .93) for t in [i * 2 * pi / 60 for i in range(60)]], "vein")]]]; piece("arena", A, support=True); put("arena", 0, 0, 2, z=Z - 24)
    KEEP.extend([(0, 0, 53), (-20, -104, 12)])
    for n, c in (("crysV", "#B488FF"), ("crysP", "#FF9CCB"), ("crysO", "#FFCB70")): K.flat(n + "E", c, .75)
    crystal = lambda h, seed, m, n=9, lean=28: X.cluster(h, seed, m, n + 3, lean)
    for i, (h, m) in enumerate(((16, "crysV"), (11, "crysP"), (22, "crysV"), (8, "crysO"), (14, "crysP"))): piece(f"crys{i}", crystal(h, i + 2, m), foot=.3)
    piece("giantV", crystal(74, 11, "crysV", 8, 22), foot=.3); piece("giantP", crystal(66, 12, "crysP", 7, 24), foot=.3)
    put("giantV", -34, 74, 2, z=4, tilt=6, yaw=20, scale=1.0); put("giantP", 38, 76, 2, z=4, tilt=8, yaw=-50, scale=.9); put("giantV", 76, 30, 2, z=2, tilt=6, yaw=140, scale=.6); put("giantP", -74, 6, 2, z=0, tilt=5, yaw=60, scale=.55)
    P = [at(sculpt([cutout([(-15, -6), (15, -6), (17, 10), (11, 24), (2, 31), (-9, 25), (-16, 12)], [[(-5.5, 0), (5.5, 0), (6.5, 8), (3, 15), (-1, 17), (-5.5, 11)]], 9, "wall", .5)], .7, 1, .9, 5, 1800, seed=3)), at(cutout([(-7, -1), (7, -1), (8, 9), (3, 17), (-2, 18), (-7, 12)], [], .5, "crysO", .1), (0, 3.4, 0))]; piece("exit", P); put("exit", 2, 50, 5, z=Z)
    for i in range(3): piece(f"stack{i}", strata((9, 13, 7)[i], (22, 34, 15)[i], i + 20))
    g = random.Random(5)
    for x, y, i, z in ((-66, -34, 0, -8), (66, -40, 1, -10), (-74, -66, 1, -8), (-60, 46, 1, -4), (62, 54, 1, -2), (52, -84, 0, -10), (-88, 26, 0, 4), (86, 2, 0, 2)): put(f"stack{i}", x, y, 2, z=z, yaw=x * 5, scale=g.uniform(.9, 1.25))
    def dead(seed):
        g = random.Random(seed); W = []
        def grow(p, d, l, r, n):
            q = p + d * l; W.append(sweep([p, (p + q) / 2 + Vector((g.uniform(-1, 1), g.uniform(-1, 1), 0)) * l * .14, q], [r, r * .8, r * .55], "bark", 7))
            for k in range(2 if n else 0): a = g.uniform(0, 6.28); grow(q, (d + Vector((cos(a), sin(a), .1)) * .8).normalized(), l * .7, r * .55, n - 1)
        grow(Vector((0, 0, -1)), Vector((.1, .05, 1)).normalized(), 6, .8, 4); return [sculpt(W, .2, 1, .05, 2, 1700, seed=seed)]
    for i in range(2): piece(f"dead{i}", dead(i + 8), foot=.2)
    for i in range(2): piece(f"slab{i}", strata((4.4, 3.2)[i], (3.6, 5)[i], i + 40, "slate2", .85) + [at(o, (*polar((4.0, 2.9)[i], 70 * k + 20), (3.4, 4.8)[i])) for k in range(3) for o in X.cluster(1.6 + k * .5, k + i, ("crysV", "crysP")[k % 2], 5)] + [at(stone(1.2, 1, .8, "slate2", k, 2, 120), (*polar((5, 3.8)[i], 80 * k), 0)) for k in range(4)])
    for x, y, i in ((-18, -12, 0), (22, 8, 1), (-14, 20, 0), (24, -18, 0), (-33, 6, 1), (-30, -24, 1), (17, 28, 0), (35, -4, 1), (-31, 27, 1)): put(f"slab{i}", x, y, 2, z=Z - .1, yaw=x * 9)
    piece("shard", crystal(7, 21, "crysP", 5, 40), foot=.3); [put("shard", x, y, 2, z=Z, yaw=x * 8, scale=s) for x, y, s in ((-38, -12, 1.2), (33, 20, 1.4), (-22, 34, 1.1), (36, -20, 1), (14, -36, 1))]
    for i, (x, y, r, m) in enumerate(((12, -10, 7, "acid"), (-21, 3, 7, "oilp"), (13, 17, 5, "acid"), (-10, 33, 5, "oilp"))): piece(f"pool{i}", [flat_mesh(blob(r, i + 1), m)]); put(f"pool{i}", x, y, 2, z=Z + .42)
    def crawler(seed):
        """low, wide and spined with crystal: plated back, eight jointed legs, hooked jaws"""
        g = random.Random(seed); B = sculpt([ell(0, 1.3, 2.2, 1.6, 2.1, 1.3, "chitin"), ell(0, -.9, 2.0, 1.05, 1.1, .85, "chitin"), ell(0, -2.2, 1.85, .85, .8, .68, "chitin")], .11, 2, .07, .9, 4200, seed=seed); T = X.bvh(B); P = [B]
        for i in range(6):                                              # overlapping back plates
            y = -1.1 + i * .82; h, n = X.stick(T, (0, y, 9), (0, y, 1)); w = (1.0, 1.25, 1.5, 1.55, 1.35, .9)[i]; pl = sculpt([ell(0, 0, 0, w, .62, .22, "slate2"), ell(0, .35, .1, w * .8, .3, .16, "slate2")], .08, 1, .06, .5, 700, seed=i); P.append(at(pl, h + Vector((0, 0, .03)), (12 - i * 6, 0, 0)))
        for s in (-1, 1):
            for k, (a, L) in enumerate(((-58, 3.4), (-18, 3.7), (18, 3.7), (54, 3.5))):
                d = Vector((s * cos(rad(a)), sin(rad(a)), 0)); o = Vector((0, -.5 + k * .28, 1.95)); J = [o + d * .7, o + d * L * .5 + Vector((0, 0, 1.75)), o + d * L * .86 + Vector((0, 0, .35)), o + d * L * 1.08 + Vector((0, 0, -1.93))]
                P.append(sculpt([sweep([J[0], J[0].lerp(J[1], .5), J[1]], [.24, .34, .2], "chitin", 10), sweep([J[1], J[1].lerp(J[2], .4), J[2]], [.2, .27, .13], "chitin", 10), sweep([J[2], J[2].lerp(J[3], .5), J[3]], [.14, .13, .02], "chitin", 8), X.ball(*J[1], .27, "chitin"), X.ball(*J[2], .19, "chitin")], .055, 1, .03, .4, 900, seed=k)); P += [X.onto(o2, J[1] + Vector((0, 0, .15)), (Vector((0, 0, 1)) + d * .4).normalized()) for o2 in X.gem(.13, .6, "crysP", k)]
                for q in range(9):                                     # bristles
                    a_, b_ = (J[0], J[1]) if q < 3 else (J[1], J[2]) if q < 7 else (J[2], J[3]); p = a_.lerp(b_, (q % 4 + 1) / 5); n = (Vector((g.uniform(-.6, .6), g.uniform(-.6, .6), 1)) + d * .5).normalized(); P.append(sweep([p + n * .1, p + n * .34, p + n * .52 + d * .12], [.06, .035, .004], "slate2", 6))
            P.append(sculpt([sweep([(s * .35, -2.75, 1.6), (s * .75, -3.4, 1.4), (s * .5, -3.95, 1.15), (s * .08, -4.05, 1.05)], [.24, .22, .13, .02], "slate2", 10)], .05, 1, .02, .4, 600)); P += [ell(s * x, y, z, q, q, q, "eye", sides=12) for x, y, z, q in ((.3, -2.92, 2.1, .15), (.6, -2.68, 2.1, .1), (.2, -2.84, 2.36, .07), (.46, -2.62, 2.36, .06), (.78, -2.4, 2.24, .06))]
        for i in range(17): x, y = g.gauss(0, .55), g.uniform(-.2, 2.8); h, n = X.stick(T, (x, y, 9), (x, y, 1)); L = (2.7 if i < 4 else g.uniform(.5, 1.6)) * (1 - abs(x) * .3); P += [X.onto(o, h, (n + Vector((g.uniform(-.25, .25), .25, .5))).normalized(), 0, .12) for o in X.gem(max(.1, L * .14), max(.4, L), "crysP", i)]
        return P
    piece("crawler", crawler(1)); [put("crawler", x, y, 2, z=z, yaw=yaw, scale=s) for x, y, z, yaw, s in ((1, 12, Z, 0, 2.1), (-11, 12, Z, 20, 1.3), (17, 3, Z, -25, 1.3), (-27, -8, Z, 60, 1.2), (30, -10, Z, -60, 1.2), (-22, 28, Z, 15, 1.2), (25, 27, Z, -20, 1.2), (2, 40, Z, 0, 1.5))]
    wizards(); [put("wiz_" + n, x, y, 2, z=z, yaw=yaw) for n, x, y, z, yaw in (("gold", -1.5, -30, Z, 185), ("teal", 5, -33, Z, 170), ("red", 12, -26, Z, 160), ("rose", -9, -28, Z, 195))]
    any_ = pick(G(-110, 110, -100, 150), lambda x, y: height(x, y) > 1); C.WATER[0] = None
    print("crystals", scatter(["crys0", "crys1", "crys2", "crys4"], 58, any_, 3, scale=(.6, 1.5), gap=.8, seed=5, sink=.05), scatter(["crys3"], 12, any_, 3, scale=(.6, 1.2), seed=6), scatter(["dead0", "dead1"], 20, any_, 3, scale=(.8, 1.7), seed=7))
    piece("pebble", [stone(2, 1.7, 1.2, seed=3, parts=2, tris=150)]); piece("chip", crystal(2.4, 31, "crysV", 4, 40), foot=.3); print("small", scatter(["pebble", "chip"], 320, any_, 4, scale=(.6, 1.6), seed=8))
    edge = pick(G(-34, 34, -34, 34), lambda x, y: 29 < math.hypot(x, y) < 33); KEEP[:] = KEEP[1:]
    for r_ in range(26): x, y = polar(44, r_ * 13.8); (abs((r_ * 13.8 - 88 + 180) % 360 - 180) > 20) and put("chip" if r_ % 2 else "pebble", x, y, 2, z=Z - .1, yaw=r_ * 40, scale=1.1 + (r_ % 3) * .4)
    def air():
        for x, y, z, w, h in ((0, 70, 8, 190, 26), (0, 130, 34, 260, 60), (-60, 30, 6, 90, 20), (62, 20, 6, 90, 20), (0, -40, 3, 130, 14)): sheet("mist", w, h, (x, y, z), V["arrival"]["eye"])
        for x, y, w in ((-6, 10, 22), (14, 26, 14)): sheet("ray", w, 130, (x, y, 60), V["arrival"]["eye"], -16)
        dust(420, ((-70, 70), (-70, 100), (4, 70)), "lamp", .05, .15, [v["eye"] for v in V.values()])
        lights([((-30, 62, 34), 50000, 8, "#A060FF"), ((34, 64, 34), 50000, 8, "#FF60B0"), ((2, 50, 24), 9000, 3, "#FFA050"), ((60, 26, 18), 22000, 6, "#A060FF"), ((-60, 4, 16), 22000, 6, "#FF60B0"), ((0, -2, 40), 9000, 10, "#A8B4FF"), ((8, -10, 16), 1800, 3, "#80FF40"), ((-30, -80, 34), 9000, 6, "#8090FF")])
    return V, air, dict(grade=dict(shadow="#241C80", lift=.12, tint=(1, .98, 1.05)), walk=[((0, -36, Z), 0), ((2, 50, Z), 0)])

# =====================================================================================================
def boss():
    """Boss floor: a bare round floor in the dark, ringed by giant flames that light as the boss wakes. Nothing to hide behind.
    Ours is the Alchemist's Laboratory: the floor is a transmutation dial with a basin of fire, water, oil and acid."""
    V = dict(arrival=dict(eye=(-7, -104, 54), look=(1, 8, 9), lens=22), close=dict(eye=(-9, -27, 21), look=(1.5, 6, 25), lens=25), floor=dict(eye=(7, -43, 6), look=(0, 14, 22), lens=17))
    sky = base(dict(wall=["#141A24", "#26323C", "#435258", "#7E8C84"], trim=["#1E262E", "#3A4A4C", "#64746C", "#A6AE90"], rock=["#12161E", "#222C32", "#3A464A", "#66726A"], metal=["#5A3418", "#9A6426", "#D4A040", "#FFE48E"], accent=["#24401E", "#4A7A28", "#94C83A", "#E8FF9A"], water=["#0A1014", "#101C20"], sky=["#04070A", "#081014", "#0E1C1E", "#142A28", "#060C10"], lamp="#FFB040", dark="#05080A"),
               5, sun=(66, -30), spots=[(0, 0, 44)], near="#12241E", far="#3E5A2C", mist="#7C9A3C", mist_z=-30, mist_max=.25, start=80, d=330, cool="#4A6A8A")
    K.solid("dial", K.image("t_dial", tex.brick(512, ["#2E3A40", "#4E5C5E", "#74807A", "#B0B49C"], 9, rows=5, per=3, gap=.035)), .05, amount=0, edge=.8); K.solid("dial2", K.image("t_dial2", tex.rock(512, ["#222C34", "#3C4A4E", "#5C6A68", "#949C86"], 5)), .07, amount=0, edge=.9)
    bare("rock", "wall", "trim"); K.solid("wall", bpy.data.images["t_dial2"], .05, amount=.5, edge=.9); K.solid("metal", bpy.data.images["t_metal"], .07, amount=.5, edge=1.2, glow=.06); sky = night(["#04070F", "#081018", "#0C1826", "#122436", "#060C14"], 5)
    K.flat("flameB", "#F4FFC0", 2.4); fire = tex.ramp(np.clip(tex.fbm(512, 4, 3, 4) * 1.1, 0, 1), ["#2A8A1C", "#62CC22", "#B4F048", "#F6FFC8"]); K.solid("flame", K.image("t_flame", fire), .12, amount=0, edge=0, glow=1.7); K.flat("glow", "#C8F040", 2.0); [K.solid(n, K.image("t_" + n, tex.strokes(tex.fbm(512, 5, i, 4), c, 1400, 26, 10, .7, 1.2, i, .06)), .13, amount=0, edge=0, glow=gl) for i, (n, c, gl) in enumerate((("fireb", ["#B8280C", "#F06A18", "#FFB040", "#FFF0A0"], 1.6), ("waterb", ["#123E78", "#2A76B8", "#5CB0DC", "#D8F4FF"], .5), ("acidb", ["#2A7A1C", "#6CC82C", "#B4F050", "#F0FFB0"], 1.0)))]; K.flat("oilb", "#0A0810"); K.flat("eye", "#E8FF80", 2.4)
    K.solid("glass", K.image("t_glass", tex.rock(512, ["#1A3A34", "#3A6A58", "#6AA07C", "#D0F0B8"], 6)), .1, amount=0, edge=1, glow=.12); K.solid("flesh", K.image("t_flesh", tex.rock(512, ["#241A2C", "#44324A", "#6C586A", "#A48C94"], 7)), .16, amount=.4, edge=1.4, fine=.95)
    K.sky_light(sky, turn=0, fill="#4A62C0", power=1.5, amount=.8, sun_hex="#DCE8B0", below="#2A3A1A")
    land(420, 6, lambda x, y: -60 + 20 * S(90, 160, math.hypot(x, y)), "rock"); KEEP.append((0, 0, 60))
    D = [at(turned([(20, -34), (30, -12), (36, -5), (36.5, -1.2), (35.5, 0), (.01, 0)], "dial2", 72))]; rr = [0, 7, 14, 22, 30, 35]
    for i, (a, b) in enumerate(zip(rr, rr[1:])): D.extend(X.ringtiles(a + .18, b - .18, (0, 14, 22, 32, 44)[i], ["dial", "dial2", "dial2"], .5, 0, .14, i)) if a else D.append(at(turned([(b - .18, 0), (b - .18, .5), (.01, .5)], "dial2", 48)))
    for r in (7, 14, 22, 30): D.append(band(r - .17, r + .17, .42, 0, "glow"))
    for k in range(12):
        a = k * 30; D.append(at(block(.36, 7.4, .12, "metal"), (*polar(26, a + 15), .48), (0, 0, a + 105)))
    for k in range(3):                                             # the great triangle of the dial, inlaid in brass
        p, q = Vector((*polar(21.6, 90 + k * 120), .52)), Vector((*polar(21.6, 210 + k * 120), .52)); D.append(at(block((q - p).length, .5, .1, "metal"), (p + q) / 2, (0, 0, math.degrees(math.atan2(q.y - p.y, q.x - p.x)))))
    for k, m in enumerate(("fireb", "waterb", "acidb", "oilb")): x, y = polar(26, 45 + k * 90); D += [at(turned([(4.4, 0), (4.4, .9), (3.7, .9), (3.7, .55), (.01, .55)], "metal", 28), (x, y, .3)), at(turned([(3.7, 0), (3.7, .12), (.01, .12)], m, 28), (x, y, .84))]
    for k in range(20): x, y = polar(32.6, k * 18); D += [at(o, (x, y, .5), (0, 0, k * 18 - 90)) for o in X.glyph(1.1, k * 7 % 23, "glow", .17, .09)]
    for k in range(4): x, y = polar(26, 45 + k * 90); D += [at(o, (x, y, 1.15)) for o in X.rivets(14, 4.05, 0, "gilt", .2)] + [at(o, (x, y, .86)) for o in [] if k == 3]
    piece("dial_floor", D, support=True); put("dial_floor", 0, 0, 2, z=0, scale=1.28)
    X.glass("glass", "#CFF2DC", "#3E8C70"); FL = lambda R, n, s=16: [at(turned([(R, 0), (R + .28, .1), (R + .28, .5), (R, .6)], "gilt", 40), (0, 0, 0))] + X.rivets(n, R + .3, .3, "gilt", .14)
    def burner(lit):
        """a giant flask on a bronze stand: the torch of this room"""
        P = [sculpt([sweep([(cos(a) * 3.6, sin(a) * 3.6, -30), (cos(a) * 1.6, sin(a) * 1.6, 2), (cos(a) * 2.9, sin(a) * 2.9, 13)], [.9, .65, .5], "metal", 14) for a in (.5, 2.6, 4.7)] + [at(turned([(1.6, 0), (2.4, .8), (1.6, 1.6)], "metal", 16), (0, 0, 1.5))], .3, 1, .05, 3, 1100), at(turned([(3.0, 0), (3.6, .5), (3.0, 1)], "metal", 24), (0, 0, 12.6)), at(turned([(.3, 0), (2.6, .9), (3.8, 2.8), (3.7, 4.8), (2.2, 6.4), (1.5, 7.2), (1.4, 8.6), (1.9, 9), (1.3, 9), (1.1, 7.4)], "glass", 48), (0, 0, 12.8))]
        if lit:
            P.append(at(turned([(.3, 0), (2.7, 1), (3.86, 2.8), (3.76, 4.1), (.01, 4.2)], "flame", 48), (0, 0, 12.75), (0, 0, 0), 1.012)); g = random.Random(3)
            T = lambda k, h, x=0, z=0: at(turned([(.3 * k, 0), (1.7 * k, h * .13), (2.1 * k, h * .28), (1.6 * k, h * .5), (.75 * k, h * .74), (.02, h)], "flame", 20), (x, 0, 20.2 + z), (0, x * 5, 0))
            g = random.Random(4); P += [X.ball(g.uniform(-2, 2), g.uniform(-2, 2), 13.6 + g.uniform(0, 3), g.uniform(.12, .34), "flameB", 1, 12) for _ in range(16)] + [at(o, (0, 0, 12.75)) for o in FL(3.35, 16)] + [at(o, (0, 0, 20.8)) for o in FL(1.5, 8)]
            P.append(sculpt([T(1.15, 12), T(.62, 7.5, 1.3, .4), T(.55, 6.4, -1.4, .8)], .2, 2, .35, 2.2, 1500, seed=3))
        return P
    piece("burner_on", burner(True)); piece("burner_off", burner(False)); LIT = []
    for k in range(10):
        d = 270 + 24 + k * 34.67; x, y = polar(57, d); on = k not in (7, 8); put("burner_on" if on else "burner_off", x, y, 2, z=-1, yaw=k * 40, scale=1.12); LIT += [(x, y)] if on else []
    piece("walkway", [sculpt([block(11, 44, 3, "dial2")], .5, 1, .15, 5, 500)] + [at(block(1.2, 44, 1.2, "metal"), (s * 5, 0, 2.6)) for s in (-1, 1)] + [at(block(9, .3, .1, "glow"), (0, -18 + i * 7, 3.0)) for i in range(6)], support=True); put("walkway", 0, 62, 2, z=-2.6)
    def door():
        hole = [(-9, 0), (9, 0), (9, 18), (6.5, 26), (0, 33), (-6.5, 26), (-9, 18)]; P = [at(sculpt([cutout([(-20, -4), (20, -4), (20, 30), (13, 42), (0, 50), (-13, 42), (-20, 30)], [hole], 9, "wall", .5)], .8, 1, .3, 7, 1800)), at(cutout(hole, [], 1.4, "trim", .1), (0, 0, 0)), at(block(.5, .4, 32, "glow"), (0, -.9, 0))]
        for r in (6.5, 4.2): P.append(at(band(r - .4, r, .7, 0, "metal", 40), (0, -.8, 17), (90, 0, 0)))
        for k in range(6): a = k * 60; P.append(at(block(.5, .7, 6.4, "metal"), (sin(rad(a)) * 3.2, -1.0, 17 + cos(rad(a)) * 3.2 - 3.2), (0, 0, 0)))
        P += [at(X.bar(3.4, .5, 5.2, "trim", .12), (-7 + i * 3.5 , -.95, 1 + j * 5.6)) for i in range(5) for j in range(3 + (i in (1, 2, 3)))] + [X.ball(-8 + i * 3.2, -1.3, 1 + j * 5.6, .28, "gilt", 1, 10) for i in range(6) for j in range(1, 4)]
        for x, z, q, n in ((0, 17, 6.5, 24), (8.6, 24, 3, 12), (-8.6, 10.5, 3.2, 12)):                     # clockwork lock
            P += [at(X.bar(.9, .6, .9, "metal", .08), (x + cos(k * 2 * pi / n) * (q + .3), -1.35, z + sin(k * 2 * pi / n) * (q + .3) - .45), (0, 0, 0)) for k in range(n)] + [at(band(q - .8, q, .55, 0, "metal", 48), (x, -1.1, z), (90, 0, 0)), at(turned([(.9, 0), (.7, .5), (.01, .6)], "gilt", 18), (x, -1.2, z), (90, 0, 0))]
        return P + [at(turned([(2.4, 0), (1.9, 2), (1.7, 26), (2.5, 29), (2.6, 31)], "metal", 24), (s * 14.4, -5, -2)) for s in (-1, 1)]
    piece("door", door()); put("door", 0, 66, 2, z=0, scale=1.15)
    def vessel(kind, seed):
        """colossal glassware standing in the dark around the room"""
        if kind == 0: prof = [(3, 0), (15, 4), (21, 14), (21, 26), (13, 38), (6, 46), (5, 70), (7, 72), (5, 72)]; liq = [(3, .4), (15.1, 4.2), (21.1, 14), (21.1, 22), (.01, 22.2)]
        elif kind == 1: prof = [(10, 0), (11, 2), (11, 62), (13, 65), (10, 65)]; liq = [(10, .4), (11.1, 2), (11.1, 40), (.01, 40.2)]
        else: prof = [(20, 0), (22, 3), (8, 44), (6, 60), (8, 62), (6, 62)]; liq = [(20, .4), (22.1, 3), (16.4, 18), (.01, 18.2)]
        P = [turned(prof, "glass", 32), at(turned(liq, "acc_" + str(kind), 32), (0, 0, 0), (0, 0, 0), 1.004)] + [at(turned([(r, 0), (r + 1.4, .8), (r + 1.4, 2.6), (r, 3.4)], "metal", 32), (0, 0, z)) for r, z in (((21, 18), (6, 48)) if kind == 0 else ((11, 10), (11, 50)) if kind == 1 else ((20.6, 4), (7.6, 46)))]
        hh = prof[-1][1]; gg = random.Random(seed); rr = lambda z: next(a[0] + (b[0] - a[0]) * (z - a[1]) / (b[1] - a[1]) for a, b in zip(prof, prof[1:]) if a[1] <= z <= b[1])
        P += [at(X.bar(1.6 if i % 4 else 3, .25, .22, "glow", .04), (sin(rad(q)) * (rr(8 + i * 2) + .1), -cos(rad(q)) * (rr(8 + i * 2) + .1), 8 + i * 2), (0, 0, q)) for q in (0, 180) for i in range(14)] + [o for r_, z in (((21, 18), (6, 48)) if kind == 0 else ((11, 10), (11, 50)) if kind == 1 else ((20.6, 4), (7.6, 46))) for o in X.rivets(int(r_ * 1.6), r_ + 1.45, z + 1.7, "gilt", .36)] + [X.ball(gg.uniform(-1, 1) * 7, gg.uniform(-1, 1) * 7, gg.uniform(3, 17), gg.uniform(.3, .9), "acc_0", 1, 12) for _ in range(14)]
        top = prof[-1][1]; return P + [o for q in (.22, .5, .78) for o in [X.onto(at(turned([(2.2, -.5), (3, -.4), (3, .4), (2.2, .5)], "gilt", 20), (0, 0, 0)), Vector((12, 6, top + 17)).lerp(Vector((30, 10, top + 12)), q), Vector((18, 4, -5)).normalized())]] + [sweep([(0, 0, top - 2), (0, 2, top + 10), (12, 6, top + 17), (30, 10, top + 12), (40, 12, top - 20)], [2.4, 2.2, 2, 2, 2], "metal", 18), at(turned([(24, -20), (24, -2), (22, 0), (.01, 0)], "wall", 28), (0, 0, 0))]
    for i, c in enumerate((["#12301C", "#2C6A28", "#5C9A30", "#A0D050"], ["#16241E", "#2E5238", "#4C7A44", "#80A85C"], ["#10282C", "#205048", "#38786A", "#6AA890"])): K.solid(f"acc_{i}", K.image(f"t_acc{i}", tex.strokes(tex.fbm(256, 4, i, 3), c, 700, 20, 9, 1.4, .5, i, .05)), .03, shade="#1A2A50", amount=.9, edge=0, glow=.35)
    for i in range(3): piece(f"vessel{i}", vessel(i, i))
    for i, (d, r) in enumerate(((14, 104), (46, 112), (70, 128), (112, 128), (136, 112), (166, 104), (196, 108), (-18, 108))): x, y = polar(r, d); put(f"vessel{i % 3}", x, y, 2, z=-14, yaw=d + 100, scale=.95 + .1 * (i % 2))
    piece("column", [turned([(9, -40), (7, -30), (6, 0), (5.6, 120)], "wall", 20)] + [at(turned([(6, 0), (7.4, 1.5), (7.4, 4), (6, 5.5)], "metal", 20), (0, 0, z)) for z in (4, 40, 76)])
    for d in range(0, 360, 24): x, y = polar(150, d + 12); put("column", x, y, 2, z=-10)
    def warden():
        """the boss: a hunched brewer's golem with a furnace in its chest and a flask fused to its back. About 26 studs tall."""
        W = [ell(0, 1, 15, 7.4, 5.4, 6.4, "flesh"), ell(0, .5, 9, 5.2, 4.2, 4.4, "flesh"), ell(0, -3.4, 21.2, 2.7, 2.7, 2.6, "flesh"), sweep([(-1.6, -5, 20.2), (0, -6.4, 19.2), (1.6, -5, 20.2)], [.9, 1.1, .9], "flesh", 8)]
        for s in (-1, 1): W += [ell(s * 7.6, .5, 18, 3.9, 3.7, 3.6, "flesh"), sweep([(s * 3, 0, 8), (s * 4.4, -1.4, 4.4), (s * 4.2, 0, .4)], [2.6, 2.1, 2.3], "flesh", 10), ell(s * 4.4, -1.6, .9, 2.4, 3.4, 1.2, "flesh")]
        W += [sweep([(-8.4, 0, 18), (-12, -4, 12.5), (-11, -9, 6.6)], [3, 2.4, 2.7], "flesh", 10), ell(-10.8, -10, 4.6, 3.4, 3.4, 3.2, "flesh"), sweep([(8.4, 0, 18.6), (13.4, -2, 19.6), (15.4, -5.4, 25.4)], [3, 2.3, 2.3], "flesh", 10), ell(15.6, -5.8, 27, 2.9, 2.9, 2.8, "flesh")]
        for (cx, cy, cz), dirs in (((-11, -10, 4.4), ((-1.6, -2.4), (-.2, -3), (1.3, -2.6))),): W += [sweep([(cx + x, cy - 1.6, cz + .4), (cx + x * 1.35, cy + y - 1.2, cz - .8), (cx + x * 1.2, cy + y - 1.4, cz - 2.9)], [1.25, 1.05, .55], "flesh", 12) for x, y in dirs] + [sweep([(cx + 2.4, cy + 1, cz + .6), (cx + 4, cy - 1.2, cz - .6), (cx + 3.4, cy - 2.6, cz - 1.8)], [1.2, 1, .5], "flesh", 12)]
        W += [sweep([(15.6 - 2.2, -5.4, 27.4 - i * 1.25), (15.6 - 1.2, -8.3, 27.2 - i * 1.25), (15.6 + 1.6, -8.4, 27.2 - i * 1.25), (15.6 + 2.6, -6.2, 27.3 - i * 1.25)], [.8, .78, .72, .5], "flesh", 12) for i in range(-1, 3)]                                 # fingers closed on the hammer
        W += [ell(0, -5.6, 22.4, 2.3, .8, .55, "flesh"), ell(0, -4.9, 19.2, 2.3, 1.7, 1.0, "flesh"), ell(0, -6.0, 21.2, .7, .6, .6, "flesh")]
        B = sculpt(W, .3, 1, .22, 2.2, 14000, seed=3); T = X.bvh(B); g = random.Random(8); P = [B] + [ell(s * 1.05, -5.75, 21.7, .42, .4, .2, "eye", sides=16) for s in (-1, 1)]
        def plate(p, c, w, d, t, k, m="plateR", spin=None): h, n = X.stick(T, p, c); P.append(X.onto(stone(w, d, t, m, k, 2, 330), h, n, g.uniform(-25, 25) if spin is None else spin, t * .42))
        for s in (-1, 1):                                                 # slabs of broken floor grown into its hide
            for k in range(9): a = k * 40 + g.uniform(-9, 9); plate((s * 7.8 + cos(rad(a)) * 6 * (.45 + .5 * (k % 2)), .3 + sin(rad(a)) * 6 * (.45 + .5 * (k % 2)), 27), (s * 7.6, .5, 17.5), g.uniform(2.6, 3.8), g.uniform(2.2, 3), 1.3, k + 20 * (s > 0))
            for k in range(4): plate((s * 5 + s * 5, -9 + k * 1.5, 3.4 + k * 1.5), (s * 4.3, -.6, 3 + k * 1.4), 2.2, 1.9, .9, k + 50)
        for k in range(5): t = k / 4; plate((-19, -9 - t * 4, 15.5 - t * 7), (-11.4, -5 - t * 3.4, 13.5 - t * 6.5), 2.3, 2, .9, k + 70); plate((14 + t * 3, -13, 19 + t * 4), (13 + t * 2, -3 - t * 2, 19.4 + t * 4), 2.1, 1.8, .8, k + 80)
        for k in range(7): plate((-3.6 + k * 1.2, -9, 25.5), (-1.8 + k * .6, -3.4, 22.6), 1.25, 1.1, .55, k + 90)
        for k in range(8): plate(((-1) ** k * (1.4 + k % 3), -14, 11 - k * .8), ((-1) ** k * 1.6, 0, 10.8 - k * .8), 2.3, 1.8, .8, k + 150)
        for k in range(12): plate((g.uniform(-9, 9), 14, g.uniform(8, 24)), (g.uniform(-3, 3), 1, 14), 3, 2.6, 1.2, k + 110)
        for k, pts in enumerate((((-7, -14, 20), (-5.5, -14, 18.4), (-5.8, -14, 16.2), (-4.4, -14, 14.8), (-3.6, -14, 14.6)), ((7, -14, 19), (5.6, -14, 17.6), (5.4, -14, 15.8), (3.7, -14, 14.9)), ((-1, -14, 11), (-1.6, -14, 9.3), (-.6, -14, 7.8), (-1.3, -14, 6)), ((2, -14, 11.2), (2.9, -14, 9.4), (2.4, -14, 7.6), (3.8, -14, 5), (3.6, -14, 3.2)), ((-3.2, -14, 11), (-4.4, -14, 8.8), (-3.8, -14, 6), (-4.6, -14, 3.6)))):
            P.append(X.seam(T, pts, (pts[0][0] * .55, 0, pts[len(pts) // 2][2]), .2, "flame"))
        P.append(X.seam(T, [(-2.3, -14, 20.5), (-1, -14, 19.8), (1, -14, 19.8), (2.3, -14, 20.5)], (0, 0, 20), .24, "flame"))
        for k, (x, z) in enumerate(((-5.6, 20.2), (-3.4, 19.4), (3.4, 19.4), (5.6, 20.2), (-6.4, 17.6), (6.4, 17.6), (-6, 13.5), (6, 13.5))): plate((x, -14, z), (x * .6, 0, z - .5), 2.6, 2.1, .9, k + 130)
        for k in range(6): z = 6.5 - k * .1; P.append(X.seam(T, [(-22, -7 + sin(k * 2) * .8 - k, 15 - k * 1.4), (-22, -7.6 - k + sin(k * 3) * .9, 14 - k * 1.4), (-22, -7 - k, 13.2 - k * 1.4)], (-11, -5 - k * .6, 14 - k * 1.4), .12, "flame"))
        P += [at(o, (0, -3.9, 14.6), (90, 0, 0)) for o in [turned([(2.7, 0), (3.5, .1), (3.7, .5), (3.7, 1.2), (3.3, 1.5), (2.8, 1.5), (2.8, .8), (.01, .8)], "metal", 48)] + X.rivets(16, 3.25, 1.5, "gilt", .2) + [at(turned([(2.75, 0), (.01, .1)], "flame", 32), (0, 0, .85))]] + [at(chamfer_(.42, .5, 5.2), (x, -5.3, 12)) for x in (-1.8, -.9, 0, .9, 1.8)] + [at(chamfer_(5.4, .4, .4), (0, -5.45, z)) for z in (13.2, 15.6)]
        P += [at(turned([(1, 0), (3.6, 1.2), (4.6, 4), (3.8, 7), (1.7, 9), (1.5, 12), (2, 12.4)], "glass", 40), (0, 5.6, 17), (-14, 0, 0)), at(turned([(1, .1), (3.5, 1.25), (4.5, 4), (4.2, 5.4), (.01, 5.5)], "flame", 40), (0, 5.6, 17), (-14, 0, 0))] + [at(o, (0, 5.6, 17), (-14, 0, 0)) for z, q, n in ((3.9, 4.62, 24), (8.6, 1.9, 10)) for o in [at(x, (0, 0, z)) for x in FL(q, n)]]
        for s in (-1, 1):
            W2 = [(s * 2.2, 6, 26), (s * 4.4, 4.6, 27.6), (s * 7.2, 2.4, 26), (s * 8.6, .5, 21)]; P.append(sweep(W2, [.62, .62, .62, .7], "metal", 16)); P += [X.onto(at(turned([(.6, -.3), (.95, -.25), (.95, .25), (.6, .3)], "gilt", 18), (0, 0, 0)), Vector(a).lerp(Vector(b), .5), (Vector(b) - Vector(a)).normalized()) for a, b in zip(W2, W2[1:])]
        P += [at(o, (-11.6, -6.8, 9.4), (28, -8, 0)) for o in [turned([(2.7, 0), (3.2, .2), (3.2, 2.4), (2.7, 2.6)], "metal", 32)] + X.rivets(12, 3.2, .55, "gilt", .2) + X.rivets(12, 3.2, 2.05, "gilt", .2)]
        for k in range(16): a = k * 22.5; h, n = X.stick(T, (cos(rad(a)) * 14, .3 + sin(rad(a)) * 14, 7.2), (0, .3, 7.2)); o = turned([(.62, -.1), (.8, -.06), (.8, .06), (.62, .1)], "iron", 14); P.append(X.onto(o, h + n * .15, Vector((-n.y, n.x, .5 * (-1) ** k)).normalized()))      # chain belt
        for k, x in enumerate((-3.6, -2, 2.4, 3.9)): h, n = X.stick(T, (x, -14, 6.4), (x * .7, 0, 6.4)); P += [at(turned([(.3, 0), (.62, .3), (.62, .9), (.22, 1.35), (.22, 1.7), (.32, 1.75)], "vial", 18), h + Vector((0, -.6, -2))), at(turned([(.28, .04), (.58, .32), (.58, .75), (.01, .76)], ("fireb", "waterb", "acidb", "flameB")[k], 18), h + Vector((0, -.6, -2)))]
        P += [at(o, (15.6, -5.9, 0)) for o in [sweep([(0, 0, 10), (0, 0, 41)], [.72, .72], "plank", 16), at(turned([(.2, 0), (1.1, .5), (1.1, 1.6), (.75, 2)], "metal", 16), (0, 0, 9))] + [at(turned([(.74, 0), (.86, .1), (.86, .5), (.74, .6)], "iron", 16), (0, 0, 13 + k * 3.1)) for k in range(4)] + [at(turned([(.73, 0), (.82, .12), (.73, .24)], "beard", 14), (0, 0, 31 + k * .27), (4, 0, 0)) for k in range(14)]]
        H = [sculpt([at(turned([(3.2, 0), (3.9, .5), (3.9, 6.5), (3.2, 7)], "metal", 8), (-3.5, 0, 0), (0, 90, 0))], .16, 1, .1, 1.6, 2600, seed=2)] + [at(turned([(3.95, 0), (4.3, .15), (4.3, .85), (3.95, 1)], "iron", 8), (x, 0, 0), (0, 90, 0)) for x in (-3.3, -.5, 2.3)] + [at(o, (0, 0, 0), (0, 90, 0)) for x in (-2.8, 0, 2.8) for o in X.rivets(8, 4.2, x, "gilt", .26, 22.5)] + [at(o, (3.6 * s, 0, 0), (0, 90 * s, 0)) for s in (-1, 1) for o in X.glyph(1.9, 6 + s, "glow", .3, .16)]
        return P + [at(o, (15.6, -5.9, 44), (0, 0, 0)) for o in H]
    chamfer_ = lambda w, d, h: X.bar(w, d, h, "iron", .08); K.solid("plateR", K.image("t_plr", tex.rock(1024, ["#2A2C3C", "#4C5060", "#747A80", "#A8AE9E"], 31)), .12, amount=.3, edge=1.2)
    piece("warden", warden()); put("warden", 1, 13, 5, z=.6, yaw=-8, scale=1.38)
    wizards(); [put("wiz_" + n, x, y, 2, z=.52, yaw=yaw) for n, x, y, yaw in (("red", -11, -22, 200), ("teal", -1.5, -28, 180), ("gold", 7, -24, 170), ("plum", 16, -17, 140))]
    def air():
        E = V["arrival"]["eye"]
        for x, y, w, l in ((-52, 60, 20, -14), (30, 74, 26, 10), (-14, 88, 16, -4), (74, 50, 18, 18)): sheet("ray", w, 170, (x, y, 60), E, l)
        for x, y, z, w, h in ((0, 96, 0, 260, 50), (-80, 40, -12, 120, 40), (80, 40, -12, 120, 40)): sheet("mist", w, h, (x, y, z), E)
        dust(260, ((-48, 48), (-46, 56), (2, 34)), "glow", .05, .13, [v["eye"] for v in V.values()])
        lights([((x * .93, y * .93, 24), 27000, 3, "#D0FF60") for x, y in LIT] + [((1, 2, 17), 3500, 2, "#D8FF70"), ((0, -34, 58), 70000, 9, "#F0EED8"), ((-34, -52, 30), 22000, 8, "#FFD9A0"), ((0, 62, 30), 14000, 5, "#D0FF60")])
    return V, air, dict(grade=dict(shadow="#1C2C90", lift=.17, tint=(1, .99, 1.02)))

# =====================================================================================================
def checkpoint():
    """Checkpoint: after the dark, one bright, quiet, almost empty place with a single thing to walk up to.
    Ours is Floating Citadel: a pale landing above the clouds. Behind you the boss's green dark, ahead the gate home, beside it the doorway up."""
    V = dict(arrival=dict(eye=(-3, -64, 25), look=(-4, 12, 13), lens=23), close=dict(eye=(1.5, -11.5, 5.6), look=(7, 10, 8.2), lens=24), door=dict(eye=(-15, -19, 6.6), look=(8, 18, 12), lens=20))
    sky = base(dict(trim=["#A4A6D8", "#D4D0E4", "#F2ECE8", "#FFFBF0"], wall=["#9AA2D6", "#C8CCE6", "#ECE8EA", "#FFF8EC"], rock=["#8088C4", "#A8B0D8", "#D0D2E4", "#F6EEE6"], grass=["#6FA88C", "#9CCB9C", "#C4E2AC", "#EAF4C4"], metal=["#C08A4A", "#E4B868", "#F8DC98", "#FFF4D0"], accent=["#D88A9A", "#F0B0A8", "#FCD4BC", "#FFF0DC"], flower=["#E89AB8", "#FFD0D0", "#FFF6EA"], leaf=["#4A9A9A", "#86C8A4", "#DCF0B8"], sky=["#5E8CE0", "#9CC0F2", "#FFE2CE", "#FFF8EC", "#C6BCE6"], lamp="#FFE0A0", dark="#0C1416"),
               8, sun=(30, -40), spots=[(0, 0, 60)], near="#A8C0F0", far="#FFE6D4", mist="#FFF2E8", mist_z=-30, start=70, d=420)
    K.solid("cloud", K.image("t_cloud", tex.strokes(tex.fbm(512, 3, 4, 3), ["#D8CCEC", "#F2E6F0", "#FFF6F0", "#FFFFFF"], 1500, 26, 12, 0, .5, 4, .03)), .02, shade="#9AA0E0", amount=.7, edge=.25); K.solid("pave", K.image("t_pave", tex.rock(512, ["#A8A8D4", "#C4C2DE", "#DCD6E2", "#EEE6E2"], 6)), .05, amount=0, edge=.5)
    bare("wall", "trim"); K.solid("wall", K.image("t_wl2", tex.brick(512, ["#9AA2D6", "#C2C6E4", "#DEDCE8", "#F4ECE6"], 2, rows=5, per=3, gap=.025)), .035, amount=.5)
    m = bpy.data.materials.new("green"); g = K.G(K.tree_of(m)); q = g.n("VectorMath", 1, operation="DISTANCE", i={0: g.n("Mapping", i={0: g.n("TexCoord", 0), 3: (1, 0, .8)}), 1: (.5, 0, .16)}); K.out(g, g.n("Emission", i={0: g.mix(g.smooth(q, .1, .8), K.lin("#A4F050"), K.lin("#0A1A1C")), 1: 1.0}))
    K.sky_light(sky, turn=150, fill="#A8B8FF", power=2.9, sun_hex="#FFE2B8", below="#E8D0E0"); land(700, 14, lambda x, y: -70, "cloud"); KEEP.append((0, 0, 26))
    K.solid("cut", K.image("t_cut2", tex.rock(1024, ["#8486BE", "#A6A6D0", "#C6C2DC", "#DED6DC"], 41)), .09, amount=.4, edge=1.1)
    K.solid("paveB", K.image("t_paveB", tex.rock(1024, ["#9C9ED0", "#B8B8DA", "#D0CCE0", "#E6DFE2"], 16)), .06, amount=0, edge=.8)
    under = [(2, -46), (7, -34), (12, -22), (17, -13), (22, -6), (26, -2.2), (26.4, -.8), (25.6, 0)]; P = [sculpt([turned(under + [(.01, 0)], "wall", 48)], .7, 1, .5, 6, 3400), at(turned([(25, 0), (25, .1), (.01, .1)], "dark", 64), (0, 0, -.05))] + X.ringtiles(23.95, 25.3, 40, ["cut"], .5, 0, .1, 1) + X.ringtiles(18.2, 23.25, 26, ["pave", "paveB"], .3, 0, .12, 2) + X.ringtiles(12.95, 18.1, 20, ["paveB", "pave"], .3, 0, .12, 3, .5) + X.ringtiles(.8, 5.9, 8, ["pave", "paveB"], .3, 0, .12, 6) + X.ringtiles(6, 12.25, 14, ["pave", "paveB"], .3, 0, .12, 4) + [at(o, (*polar(18.15, k * 45 + 45), .31), (0, 0, k * 45 - 45)) for k in range(8) for o in X.glyph(.9, k + 3, "metal", .14, .07)]
    for r in (23.6, 12.6): P.append(band(r - .3, r + .3, .12, .28, "metal"))
    for k in range(8): P.append(at(block(.35, 9.6, .1, "metal"), (*polar(18, k * 45 + 22.5), .3), (0, 0, k * 45 + 112.5)))
    piece("landing", P, support=True); put("landing", 0, 0, 2, z=0)
    piece("gate", orb_gate(3.4)); put("gate", 0, 4, 5, z=.25)
    def way_out():
        """the door you came through: thick pale wall, and the boss room's green dark still inside it"""
        P = [sculpt([at(turned([(17, -60), (15, -20), (14, 0), (13.4, 30), (15, 34), (15, 38)], "wall", 40), (0, 0, 0)), at(cutout([(x, z - 1) for x, z in arch(0, 13, 18)], [], 5, "wall", .3), (0, -13, 0))], .6, 1, .25, 6, 4200)]
        P += [at(cutout(arch(0, 8.4, 14), [], .5, "dark", .05), (0, -15.6, .3)), at(cutout(arch(0, 8.3, 13.9), [], .1, "green", .01), (0, -15.95, .3)), at(cutout([(x, z) for x, z in arch(0, 9.4, 14.6)], [arch(0, 8.4, 14)], 1.6, "metal", .15), (0, -15.8, .2)), at(turned([(15.4, 0), (12, 3), (6.8, 12), (2.4, 24), (.1, 30)], "accent", 40), (0, 0, 37.6))] + [at(o, (0, -15.9, .2)) for o in X.voussoir(9.6, 14.7, "cut", 13, 1.7, 1.5)] + [at(o, (0, 0, 38)) for o in X.shingles(16.6, 0, .4, 30, 24, "accent", 1.4, 5)] + [at(X.bar(1.5, 1.8, 2.2, "trim", .15), (*polar(14.9, k * 15), 35.4), (0, 0, k * 15 + 90)) for k in range(24)] + [at(turned([(14.1, 0), (14.7, .25), (14.7, 1.1), (14.1, 1.4)], "trim", 60), (0, 0, 24))]
        return P + [at(block(12, 9, 1.4, "trim"), (0, -19, -1.1))]
    piece("way_out", way_out()); a = 163; x, y = polar(41, a); put("way_out", x, y, 2, z=0, yaw=a - 270 + 180)
    def onward():
        """the other choice: keep climbing. A doorway of warm light on the landing itself; warm light always means the way on"""
        return [sculpt([at(cutout([(x, z) for x, z in arch(0, 14.4, 17.6)], [arch(0, 11, 15.4)], 2.4, "trim", .3), (0, .3, 0))], .2, 1, .15, 2, 2600, seed=4), at(cutout(arch(0, 8, 13.4), [], .4, "way", .02), (0, .3, 0)), at(X.bar(16.4, 6, .5, "cut", .12), (0, -1.8, -.1)), at(X.bar(10.6, 3.6, .5, "cut", .12), (0, -1.6, .4)), at(X.bar(9.4, 2.2, .5, "cut", .12), (0, -1.1, .9))] + X.voussoir(8, 13.4, "cut", 13, 1.5, 2.6) + [at(o, (0, -1.6, 14.9), (90, 0, 0)) for o in X.glyph(.8, 8, "gilt", .16, .12)] + [at(o, (s * 7.0, -2.0, .2)) for s in (-1, 1) for o in [turned([(1.25, 0), (1.25, .7), (.9, 1), (.8, 1.3), (.72, 7.6), (.8, 7.8), (1.1, 8.3), (1.25, 8.5), (1.25, 9)], "trim", 24), at(turned([(.74, 0), (.9, .08), (.9, .5), (.74, .58)], "gilt", 24), (0, 0, 2)), at(turned([(.74, 0), (.9, .08), (.9, .5), (.74, .58)], "gilt", 24), (0, 0, 7)), at(turned([(.5, 0), (.9, .3), (.95, .8), (.7, .8)], "gilt", 20), (0, 0, 9)), at(turned([(.6, 0), (.7, .6), (.3, 1.6), (.02, 2.3)], "lamp", 16), (0, 0, 9.5))]]
    K.solid("way", K.image("t_way", tex.ramp(np.clip(tex.fbm(256, 4, 3, 4), 0, 1), ["#F08A30", "#FFC060", "#FFE8A8", "#FFFFFF"])), .08, amount=0, edge=0, glow=.9)
    piece("onward", onward()); x, y = polar(20.5, 40); put("onward", x, y, 2, z=.3, yaw=40 - 90)
    C.TREE.clear() if hasattr(C, "TREE") else None
    def puff(seed, s):
        g = random.Random(seed); return [sculpt([ell(g.uniform(-1, 1) * s, g.uniform(-.35, .35) * s, g.uniform(0, .25) * s, *(lambda k: (k, k * .9, k * .8))(s * g.uniform(.3, .62)), "cloud", sides=20) for _ in range(9)] + [ell(0, 0, 0, s * 1.5, s * .6, s * .28, "cloud")], s / 16, 2, s * .03, s * .3, 1500, seed=seed)]
    for i in range(4): piece(f"puff{i}", puff(i + 2, (26, 34, 44, 60)[i]))
    g = random.Random(9); n = 0
    while n < 74:
        x, y = g.uniform(-330, 330), g.uniform(-60, 480); r = math.hypot(x, y)
        if r < 62 or (y < 0 and abs(x + 20) < 70): continue
        put(f"puff{min(3, int(r / 110))}", x, y, 2, z=-58 + g.uniform(-6, 10) + r * .035, yaw=g.uniform(-25, 25), scale=g.uniform(.8, 1.4)); n += 1
    def tower_bit(h, seed): return [sculpt([turned([(9, -70), (8, 0), (7.4, h), (8.8, h + 2.5), (8.8, h + 5)], "wall", 28)], .7, 1, .2, 6, 1200, seed=seed), at(turned([(10, 0), (7, 4), (3.4, 13), (.2, 25)], "accent", 28), (0, 0, h + 5))]
    piece("far0", tower_bit(40, 1)); piece("far1", tower_bit(64, 2)); [put(f"far{i % 2}", x, y, 2, z=z, scale=s) for i, (x, y, z, s) in enumerate(((120, 210, -20, 1.1), (150, 240, -10, 1.3), (-150, 260, -20, 1.2), (60, 330, -10, 1.5), (190, 300, -10, 1.2)))]
    piece("spire", climb_spire(32, 700)); put("spire", -40, 460, 2, z=-80)
    def pot(seed): return [at(turned([(1.2, 0), (1.35, .2), (1.2, .4), (1.7, .8), (2.3, 1.7), (2.1, 2.6), (2.45, 2.8), (2.45, 3.1), (2.1, 3.1), (2.05, 2.7), (.01, 2.7)], "trim", 40)), at(turned([(2.2, 0), (2.36, .06), (2.36, .3), (2.2, .36)], "gilt", 40), (0, 0, 1.6))] + X.rivets(16, 2.36, 1.78, "gilt", .09) + [at(o, (0, 0, 2.4), (0, 0, 0), .55) for o in tree(11, 9, seed, "flower", 4, 40)]
    for i in range(2): piece(f"pot{i}", pot(i + 3))
    for i, d in enumerate((-14, 100, 128)): x, y = polar(20.5, d); put(f"pot{i % 2}", x, y, 2, z=.25, yaw=d)
    piece("bench", [sculpt([block(6, 2, .6, "trim"), at(block(.9, 1.7, 1.4, "trim"), (-2.2, 0, -1.4)), at(block(.9, 1.7, 1.4, "trim"), (2.2, 0, -1.4))], .16, 1, .04, 2, 300)]); [put("bench", *polar(20, d), 2, z=.25, yaw=d + 90) for d in (-52, 95)]
    piece("petals", [card_mesh([(Vector((cos(k * 2.4) * k * .12, sin(k * 2.4) * k * .12, .06)), Vector((.22, .1, 0)), Vector((-.1, .22, 0)), Vector((0, 0, 1)), .8) for k in range(18)], "flower")]); [put("petals", *polar(17 + (i % 3) * 2, d), 2, z=.3) for i, d in enumerate((-30, -20, 125, 140, 160, 175))]
    wizards(); [put("wiz_" + n, x, y, 2, z=.3, yaw=yaw) for n, x, y, yaw in (("red", -7, -9, 215), ("teal", -13.5, -5, 240), ("gold", 9.5, 12.5, 150))]
    def air():
        for x, y, z, w, h in ((0, 120, -30, 460, 46), (0, 260, -14, 640, 80)): sheet("mist", w, h, (x, y, z), V["arrival"]["eye"])
        for x, y, w in ((14, 40, 16), (-10, 56, 12)): sheet("ray", w, 130, (x, y, 40), V["arrival"]["eye"], -30)
        dust(120, ((-26, 26), (-24, 40), (1, 26)), "tip", .04, .1, [v["eye"] for v in V.values()]); lights([((0, 4, 10), 3000, 3, "#6FC4FF"), ((-22, 7, 5), 2600, 2, "#90F040")])
    return V, air, dict(grade=dict(shadow="#6A7AD0", contrast=1.06, lift=.08))

# ---------- run ----------
V, air, opt = dict(sanctuary=sanctuary, fight=fight, boss=boss, checkpoint=checkpoint)[SCENE]()
print("skipped", LOG["skipped"]) if "LOG" in globals() else None
def steps(way):
    """follow the walking line: biggest step in studs, and any hole"""
    dg = bpy.context.evaluated_depsgraph_get(); sc = bpy.context.scene; P = [Vector(p) for p, _ in way]; worst = 0; z = P[0].z; where = None
    for a, b in zip(P, P[1:]):
        for k in range(int((b - a).length * 3)):
            q = a.lerp(b, k / int((b - a).length * 3)); ok, h, *_ = sc.ray_cast(dg, Vector((q.x, q.y, z + 4)), Vector((0, 0, -1)))
            if not ok: return "hole", tuple(round(v, 1) for v in q)
            if abs(h.z - z) > worst: worst, where = abs(h.z - z), (round(q.x, 1), round(q.y, 1))
            z = h.z
    return round(worst, 2), where
if MODE == "clay":
    clay(); shot(f"{OUT}/clay.png", **V["arrival"], size=(960, 540), samples=8); c = check(); print(json.dumps({k: c[k] for k in ("camera_blocked", "focal", "most_repeated", "over_10k", "tris") if k in c})); print("walk", steps(opt["walk"])) if "walk" in opt else None; clay(False)
if MODE in ("color", "final"):
    air(); q = dict(size=(2560, 1440), samples=12) if MODE == "final" else dict(size=(1280, 720), samples=8)
    for n in [a for a in sys.argv[3:] if a in V] or list(V): p = f"{OUT}/{n}.png"; shot(p, **V[n], **q); K.grade(p, **opt.get("grade", {})); print(n, K.style_check(p), flush=True)
if MODE == "color":
    for n, v in V.items(): e, l = Vector(v["eye"]), Vector(v["look"]); ok, h, _, _, o, _ = bpy.context.scene.ray_cast(bpy.context.evaluated_depsgraph_get(), e, (l - e).normalized()); print("sees", n, ok and (round((h - e).length, 1), o.name))
save(f"{OUT}/scene.blend")
