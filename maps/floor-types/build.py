"""One design per floor type, each drawn from the shared traits of its type (see README).
Run: python build.py sanctuary|fight|boss|checkpoint clay|color|final [view...]. Needs `pip install bpy`.
Blue light always means the same thing: a gate, so you are safe. Fight and boss floors never use that blue."""
import os, sys, math, random, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from claykit import *; import claykit as C
from forms import *; from forms import at
import looks as K, tex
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
    for n, c in ROBES.items():
        K.flat("robe_" + n, c)
        piece("wiz_" + n, [sculpt([turned([(1.3, 0), (1.05, .6), (.75, 2.2), (.62, 3.2), (.3, 3.6)], "robe_" + n, 14), sweep([(.55, 0, 3), (1.15, -.35, 2.3), (1.3, -.9, 2.5)], [.34, .3, .24], "robe_" + n, 8), sweep([(-.55, 0, 3), (-1.0, -.1, 2.1), (-.95, -.5, 1.5)], [.34, .3, .24], "robe_" + n, 8)], .13, 2, .03, 1, 900),
              ell(0, -.05, 4.0, .52, .5, .56, "skin", sides=14), at(turned([(1.25, 0), (1.2, .1), (.6, .3), (.48, .9), (.2, 1.7), (.02, 2.0)], "robe_" + n, 16), (0, .05, 4.25), (-8, 0, 0)), sweep([(1.35, -.95, .1), (1.3, -.95, 5.2)], [.08, .1], "bark", 6), ell(1.3, -.95, 5.45, .26, .26, .32, "tip", sides=10)])
def orb_gate(r=5):
    """our gate: a ball of blue light held by four stone fingers"""
    P = [at(turned([(r * 2.5, 0), (r * 2.5, .9), (r * 2.3, 1), (r * 2.1, 1), (r * 2.1, 1.9), (r * 1.9, 2), (r * 1.7, 2), (r * 1.7, 2.9), (.01, 3)], "trim", 40), (0, 0, 0)), band(r * 1.15, r * 1.3, .16, 2.95, "gate", 40)]
    for k in range(4):
        a = pi / 4 + k * pi / 2; c, s = cos(a), sin(a); P.append(sculpt([sweep([(c * r * 1.45, s * r * 1.45, 2), (c * r * 1.75, s * r * 1.75, r * .9 + 2), (c * r * 1.6, s * r * 1.6, r * 1.8 + 2), (c * r * .95, s * r * .95, r * 2.7 + 2)], [r * .27, r * .24, r * .18, r * .05], "trim", 10)], r / 18, 1, .05, 3, 420, seed=k))
        P.append(ell(c * r * .9, s * r * .9, r * 2.78 + 2, r * .13, r * .13, r * .16, "gate", sides=10))
    return P + [ell(0, 0, r * 1.35 + 3, r, r, r, "orb", sides=32)]
def lights(rows):
    for loc, w, size, hexc in rows:
        l = bpy.data.lights.new("pt", "POINT"); l.energy = w; l.shadow_soft_size = size; l.color = K.lin(hexc)[:3]; o = bpy.data.objects.new("pt", l); o.location = loc; bpy.context.scene.collection.objects.link(o)
def base(pal, seed=8, **air):
    K.AIR.update(**air); sky = K.materials(pal, sky_seed=seed); K.flat("skin", "#E8B48C"); K.flat("tip", "#FFE2A0", 2.5); K.flat("gate", "#5FC8FF", 2.2)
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
    V = dict(arrival=dict(eye=(-13, -63, 57), look=(5, 14, 36), lens=21), street=dict(eye=(-19, -36, 36.8), look=(5, 14, 39.5), lens=20))
    sky = base(dict(bark=["#4A3552", "#7E5A56", "#B08763", "#E2BE8C"], trim=["#8C8CB4", "#C4BCC0", "#E9DEC6", "#FFF6DC"], wall=["#7F92C8", "#AFBEDC", "#D6DEE6", "#F7F2E2"], accent=["#8A3B4A", "#C2604E", "#E79A62", "#FFD08A"], flower=["#C0407A", "#FF8A5C", "#FFD866"], lamp="#FFC468", dark="#3A2A44"),
               8, sun=(40, -48), spots=[(0, 0, 78)], near="#5AA2E4", far="#BFE3F2", mist="#E6F4F6", mist_z=8, start=120, d=620)
    K.solid("ring1", K.image("t_r1", tex.bark(512, ["#9A7050", "#B88C64", "#CDA679", "#DDBE90"], 4)), .025, amount=0, edge=.5); K.solid("ring2", K.image("t_r2", tex.bark(512, ["#7E5644", "#9A7050", "#B08560", "#C49C74"], 5)), .025, amount=0, edge=.5)
    for n, c in dict(cloth_red="#D8584A", cloth_blue="#4C7FC0", cloth_gold="#E9B44C", cloth_green="#5E9E6A").items(): K.solid(n, K.image("t_" + n, tex.strokes(tex.fbm(256, 5, 3, 3), [c, c, c, "#FFE9C8"], 900, 22, 8, 1.2, .3, 3, .04)), .12, amount=.3)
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
    def front(w, h, cloth, seed, up=True):
        """a shop front carved into the bark: arched door, round windows, awning, balcony"""
        P = [at(sculpt([cutout([(x * 1.0, z) for x, z in arch(0, w, h)], [arch(0, w * .56, h * .8)], 1.8, "trim", .3)], .22, 2, .1, 3, 700, seed=seed)), at(cutout(arch(0, w * .56, h * .8), [], .4, "dark", .05), (0, .6, 0)), at(cutout(arch(0, w * .22, h * .56), [], .3, "lamp", .05), (w * .12, .35, 0))]
        c = cutout([(-w * .72, 0), (w * .72, 0), (w * .72, 5), (-w * .72, 5)], [], .3, cloth, .05); P.append(at(c, (0, -3.4, h * .86), (-40, 0, 0)))
        P += [at(turned([(.18, 0), (.18, h * .88)], "bark", 7), (s * w * .66, -3.4, 0)) for s in (-1, 1)] + [at(block(w * .9, 2, 2.6, "bark"), (0, -3.6, 0)), at(block(w * 1.0, 2.6, .4, "trim"), (0, -3.6, 2.6))]
        for i in range(5): P.append(ell(-w * .36 + i * w * .18, -3.7, 3.4, .42, .42, .5, ("tip", "cloth_red", "cloth_green", "tip", "cloth_blue")[(i + seed) % 5], sides=10))
        if up: P += [at(cutout([(cos(t) * 1.9, sin(t) * 1.9) for t in [i * .3927 for i in range(16)]], [[(cos(t) * 1.35, sin(t) * 1.35) for t in [i * .3927 for i in range(16)]]], .9, "trim", .1), (s * w * .36, 0, h + 3.2)) for s in (-1, 1)] + [at(cutout([(cos(t) * 1.35, sin(t) * 1.35) for t in [i * .3927 for i in range(16)]], [], .4, "lamp", .02), (s * w * .36, .2, h + 3.2)) for s in (-1, 1)]
        return P
    for i, (w, h, c) in enumerate(((9, 10, "cloth_red"), (11, 9, "cloth_gold"), (8, 11, "cloth_blue"), (10, 10, "cloth_green"))): piece(f"front{i}", front(w, h, c, i + 1))
    for i, d in enumerate((-22, 4, 28, 50, 70, 110, 132, 154, 178, 203)): x, y = polar(60.5, d); put(f"front{i % 4}", x, y, 2, yaw=d - 90, z=F + .5, scale=1.22)
    def hut(seed):
        g = random.Random(seed); r = g.uniform(5, 6.5); h = g.uniform(6, 8.5); P = [sculpt([turned([(r, 0), (r * .96, h * .5), (r * 1.02, h)], "trim", 20)], .4, 1, .2, 5, 700, seed=seed), sculpt([turned([(r * 1.45, 0), (r * 1.36, 1.1), (r * .95, h * .5), (r * .4, h * .95), (.2, h * 1.3)], "accent", 20)], .4, 1, .3, 4, 800, seed=seed)]; P[1].location.z = h - .6
        for d in (0, 55, -55): P.append(around(cutout(arch(0, 1.9, 3.4), [], .4, "lamp", .05), r + .02, d, h * .36))
        P.append(at(turned([(.8, 0), (.7, 4), (.95, 4.2), (.95, 5)], "trim", 10), (r * .55, r * .3, h + 1.4))); return P
    for i in range(3): piece(f"hut{i}", hut(i + 4))
    for i, d in enumerate((14, 40, 62, 90, 120, 143, 166, 192, -10)): x, y = polar(69, d); put(f"hut{i % 3}", x, y, 2, yaw=d - 90, z=C.ground_z(x, y) - 1.5, scale=.95 + .12 * (i % 3)) if C.ground_z(x, y) else None
    piece("gate", orb_gate(5.2)); put("gate", 0, 0, 5, z=F + .5)
    piece("newtree", tree(64, 74, 12, "leaf", limbs=7, cards=120), foot=.1); put("newtree", 72, 30, 2, z=F + 8, yaw=30)
    for i in range(3): piece(f"tree{i}", tree(24 + i * 6, 25 + i * 5, 30 + i, "leaf" if i else "leaf2", limbs=5, cards=70), foot=.12)
    piece("lamp_post", [at(turned([(.7, 0), (.5, .5), (.22, .9), (.2, 8)], "bark", 8)), sweep([(0, 0, 7.8), (.7, 0, 8.6), (1.6, 0, 8.3)], [.2, .18, .12], "bark", 7), ell(1.6, 0, 7.3, .62, .62, .8, "lamp", sides=12), at(turned([(.8, 0), (.1, .7)], "bark", 10), (1.6, 0, 7.8))])
    def stall(c):
        P = [at(block(7, 3, 2.7, "bark"), (0, 0, 0)), at(block(7.6, 3.6, .4, "trim"), (0, 0, 2.7))] + [at(turned([(.2, 0), (.17, 7.2)], "bark", 7), (sx * 3.6, sy * 2, 0)) for sx in (-1, 1) for sy in (-1, 1)]; P.append(sculpt([at(turned([(5.4, 0), (4.9, .5), (2.6, 1.7), (.3, 3.4)], c, 4), (0, 0, 7), (0, 0, 45), (1, .72, 1))], .3, 1, .05, 3, 400))
        return P + [ell(-2.7 + i * .9, -.3, 3.5, .36, .36, .5, ("tip", "cloth_red", "cloth_green")[i % 3], sides=9) for i in range(7)]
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
        dust(260, ((-60, 60), (-50, 60), (31, 62)), "tip", .05, .13, [v["eye"] for v in V.values()]); lights([((0, 0, F + 10), 9000, 5, "#6FC4FF")])
    return V, air, dict(grade=dict(shadow="#2438A8", lift=.2, contrast=1.14))

# =====================================================================================================
def fight():
    """Regular fight floor: one strong natural idea pushed to the limit, a path that pulls you in, and you look tiny.
    Ours is Crystal Caverns: stacked black slate over a drop, a pale winding ledge, and crystals as the only light."""
    V = dict(arrival=dict(eye=(-33, -92, 34), look=(6, 14, 24), lens=22), ledge=dict(eye=(-7, -31, 21.5), look=(6, 40, 27), lens=19))
    sky = base(dict(rock=["#0E1024", "#1E2340", "#363C5E", "#6C7090"], grass=["#101428", "#20284A", "#38426A", "#5E6E98"], wall=["#12142A", "#252B4A", "#414A6E", "#7C86A6"], trim=["#6A6C96", "#A4A2B8", "#D2CCC8", "#F6EEDC"], bark=["#8E93B8", "#BFC4DA", "#E2E6F0", "#FFFFFF"], accent=["#34104E", "#7424A0", "#C24CE0", "#FFB4FF"],
                    water=["#0A1436", "#1C3F78"], sky=["#04061A", "#0B1238", "#1B2A62", "#33508E", "#0A1030"], lamp="#FF8AF0", dark="#05060F"), 5, sun=(58, -30), spots=[(0, 0, 44), (8, 66, 26)], near="#1A2A6A", far="#3A66B0", mist="#4C7AD0", mist_z=2, mist_max=.3, start=80, d=420, cool="#5660C0")
    cr = lambda n, c, glow: K.solid(n, K.image("t_" + n, tex.ramp(np.clip(tex.fbm(512, 5, 7, 3) * .9 + tex.water(512, 6) * .05, 0, 1), c)), .05, amount=.55, edge=1, glow=glow, shade=c[0])
    cr("crysV", ["#4A1A9A", "#8A3CE8", "#C98AFF", "#E8C8FF"], .42); cr("crysP", ["#8A1470", "#E0409C", "#FF9AC8", "#FFD0E4"], .42); cr("crysO", ["#A83C18", "#F08030", "#FFC070", "#FFE8B0"], .8)
    K.solid("path", K.image("t_path", tex.rock(512, ["#6A6C96", "#A4A2B8", "#D2CCC8", "#F6EEDC"], 4)), .06, amount=0, edge=.9); K.solid("slate2", K.image("t_sl2", tex.rock(512, ["#1C2140", "#39406A", "#5C6590", "#98A2C0"], 14)), .07, amount=.2, edge=1); K.flat("eye", "#FF5A3C", 4)
    bare("wall"); K.solid("wall", bpy.data.images["t_rock"], .07, amount=.35, edge=1); K.water_mat("water", bpy.data.images["t_caustic"], "#070D2C", "#182E6E", foam="#3558A8")
    sky = night(["#04061A", "#0B1238", "#1B2A62", "#33508E", "#0A1030"], 5)
    K.solid("acid", K.image("t_acid", tex.strokes(tex.fbm(256, 5, 3, 3), ["#2E9A2A", "#62D02E", "#A8F04A", "#E8FF9A"], 700, 16, 9, .6, .8, 3, .05)), .12, amount=0, edge=0, glow=.8); K.flat("oilp", "#0B0913"); K.sky_light(sky, turn=0, fill="#4C5CD8", power=2.0, amount=.8, sun_hex="#B8C8FF", below="#5A2A9A"); Z = 14
    def height(x, y):
        n = noise.noise(Vector((x, y, 2)) * .03) * 5 + noise.noise(Vector((x, y, 0)) * .1); side = abs(x - 6 * sin(y * .03)) + n * 2.2; r = max(S(52, 118, side) * 92, S(84, 150, y + n * 3) * 96); k = r / 11; f = k - math.floor(k); return -9 + n * .3 + (math.floor(k) + S(.72, .98, f)) * 11
    land(400, 2.4, height, "ground"); K.solid("ground", bpy.data.images["t_rock"], .05, top=bpy.data.images["t_sl2"], topscale=.05, moss=(.6, .8), amount=0, edge=.9); C.WATER[0] = 0; lake(200, 300, (0, 20), height)
    def strata(r, h, seed, topm="slate2", under=.62):
        """a stack of thin slabs, each a slightly different outline"""
        g = random.Random(seed); P = []; z = 0; i = 0; a = [g.uniform(0, 6.28) for _ in range(3)]
        while z < h:
            t = min(g.uniform(1.1, 2.6), h - z + .01); q = z / h; rr = r * (under + (1 - under) * q ** 1.6 + g.uniform(-.07, .05)) if z + t < h else r; last = z + t >= h; o = turned([(rr * .97, 0), (rr, t * .3), (rr, t * .8), (rr * .975, t)], topm if last or i % 3 == 0 else "wall", 40); dx, dy = g.uniform(-.05, .05) * r, g.uniform(-.05, .05) * r
            for v in o.data.vertices: b = math.atan2(v.co.y, v.co.x); s = 1 + .09 * sin(2 * b + a[0]) + .06 * sin(3 * b + a[1] + i * .15) + .03 * sin(7 * b + a[2] + i); v.co.x *= s; v.co.y *= s
            P.append(at(o, (0 if last else dx, 0 if last else dy, z))); z += t; i += 1
        return P
    K.solid("arena", K.image("t_arena", tex.rock(512, ["#4A4E80", "#7A7C9E", "#A6A4B4", "#CFC8C4"], 8)), .045, amount=0, edge=.6)
    piece("arena", strata(35, 24, 4, "arena", .7), support=True); put("arena", 0, 0, 2, z=Z - 24)
    def ribbon(pts, w, seed):
        """the pale ledge you follow in: a thick, uneven slab along a curve"""
        P = [Vector(p) for p in pts]; C2 = [p for a, b, c, d in zip([P[0]] + P[:-2], P[:-1], P[1:], P[2:] + [P[-1]]) for p in [.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3) for t in [k / 9 for k in range(9)]]] + [P[-1]]; O = []
        for layer, (z0, z1, k, m) in enumerate(((0, -1.3, 1, "path"), (-1.3, -3, .88, "slate2"), (-3, -5.2, .7, "wall"), (-5.2, -8.4, .42, "slate2"))):
            bm = bmesh.new(); R = []
            for i, p in enumerate(C2):
                d = (C2[min(i + 1, len(C2) - 1)] - C2[max(i - 1, 0)]); n = Vector((-d.y, d.x, 0)).normalized(); wl = w / 2 * k * (1 + .22 * noise.noise(Vector((i * .33, layer, seed)))); wr = w / 2 * k * (1 + .22 * noise.noise(Vector((i * .33, layer + 9, seed)))); R.append([bm.verts.new(p + n * wl + Vector((0, 0, z0 - .25))), bm.verts.new(p + n * wl * .95 + Vector((0, 0, z0))), bm.verts.new(p - n * wr * .95 + Vector((0, 0, z0))), bm.verts.new(p - n * wr + Vector((0, 0, z0 - .25))), bm.verts.new(p - n * wr * .97 + Vector((0, 0, z1))), bm.verts.new(p + n * wl * .97 + Vector((0, 0, z1)))])
            for a, b in zip(R, R[1:]):
                for q in range(6): bm.faces.new((a[q], a[(q + 1) % 6], b[(q + 1) % 6], b[q]))
            bm.faces.new(R[0]); bm.faces.new(R[-1][::-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); O.append(obj(bm, m, False))
        return O
    WAY = [(-28, -120, 22), (-24, -98, 21), (-4, -80, 19), (15, -64, 17), (12, -46, 15), (3, -32, 14.15), (0, -24, 14.1)]; OUTW = [(2, 22, 14.1), (6, 32, 14.4), (12, 42, 16), (13, 56, 20), (5, 70, 24), (6, 86, 26)]
    for n, pts, w, sd in (("way_in", WAY, 13, 1), ("way_out", OUTW, 12, 2), ("ledge_l", [(-22, 10, 14.1), (-42, 20, 17), (-52, 38, 22), (-70, 44, 27)], 8, 3), ("ledge_r", [(23, -5, 14.1), (44, -10, 17), (56, -26, 21), (74, -30, 26)], 8, 4)):
        for o in ribbon(pts, w, sd): fx(o); o.visible_shadow = True
    KEEP.extend([(0, 0, 34)] + [(x, y, 9) for x, y, _ in WAY + OUTW] + [(-14, -90, 12), (0, 70, 16)])
    def crystal(h, seed, m, n=6, lean=26):
        g = random.Random(seed); P = []
        for i in range(n):
            k = 1 if i == 0 else g.uniform(.3, .72); r = h * k * g.uniform(.085, .12); q = turned([(r * .82, -h * .1), (r, h * k * .22), (r * .92, h * k * .78), (r * .12, h * k)], m, 6)
            for f in q.data.polygons: f.use_smooth = False
            a = g.uniform(0, 6.28); d = 0 if i == 0 else g.uniform(.08, .16) * h; P.append(at(q, (cos(a) * d, sin(a) * d, 0), (g.uniform(-4, 4) if i == 0 else -sin(a) * g.uniform(10, lean), g.uniform(-4, 4) if i == 0 else cos(a) * g.uniform(10, lean), g.uniform(0, 60))))
        return P
    for i, (h, m) in enumerate(((16, "crysV"), (11, "crysP"), (22, "crysV"), (8, "crysO"), (14, "crysP"))): piece(f"crys{i}", crystal(h, i + 2, m), foot=.3)
    piece("giantV", crystal(74, 11, "crysV", 8, 22), foot=.3); piece("giantP", crystal(66, 12, "crysP", 7, 24), foot=.3)
    put("giantV", -20, 84, 2, z=6, tilt=6, yaw=20, scale=1.0); put("giantP", 34, 88, 2, z=8, tilt=8, yaw=-50, scale=.9); put("giantV", 66, 34, 2, z=2, tilt=6, yaw=140, scale=.6); put("giantP", -68, 6, 2, z=0, tilt=5, yaw=60, scale=.55)
    P = [at(sculpt([cutout([(-15, -6), (15, -6), (17, 10), (11, 24), (2, 31), (-9, 25), (-16, 12)], [[(-5.5, 0), (5.5, 0), (6.5, 8), (3, 15), (-1, 17), (-5.5, 11)]], 9, "wall", .5)], .7, 1, .9, 5, 1800, seed=3)), at(cutout([(-7, -1), (7, -1), (8, 9), (3, 17), (-2, 18), (-7, 12)], [], .5, "crysO", .1), (0, 3.4, 0))]; piece("exit", P); put("exit", 6, 90, 5, z=26)
    for i in range(3): piece(f"stack{i}", strata((9, 13, 7)[i], (22, 34, 15)[i], i + 20))
    g = random.Random(5)
    for x, y, i, z in ((-44, -30, 0, -8), (48, -46, 1, -10), (-62, -54, 1, -8), (40, 24, 0, -8), (-46, 52, 1, -4), (52, 62, 1, -2), (30, -86, 0, -10), (-72, 26, 0, 4), (74, 6, 0, 2), (-62, -92, 0, 0)): put(f"stack{i}", x, y, 2, z=z, yaw=x * 5, scale=g.uniform(.9, 1.25))
    def dead(seed):
        g = random.Random(seed); W = []
        def grow(p, d, l, r, n):
            q = p + d * l; W.append(sweep([p, (p + q) / 2 + Vector((g.uniform(-1, 1), g.uniform(-1, 1), 0)) * l * .14, q], [r, r * .8, r * .55], "bark", 7))
            for k in range(2 if n else 0): a = g.uniform(0, 6.28); grow(q, (d + Vector((cos(a), sin(a), .1)) * .8).normalized(), l * .7, r * .55, n - 1)
        grow(Vector((0, 0, -1)), Vector((.1, .05, 1)).normalized(), 6, .8, 4); return [sculpt(W, .2, 1, .05, 2, 1700, seed=seed)]
    for i in range(2): piece(f"dead{i}", dead(i + 8), foot=.2)
    for i in range(2): piece(f"slab{i}", strata((4.4, 3.2)[i], (3.6, 5)[i], i + 40, "slate2", .85))
    for x, y, i in ((-14, -8, 0), (15, 6, 1), (-9, 15, 1), (18, -14, 0), (-24, 4, 1), (-24, -10, 0)): put(f"slab{i}", x, y, 2, z=Z - .1, yaw=x * 9)
    piece("shard", crystal(7, 21, "crysP", 5, 40), foot=.3); [put("shard", x, y, 2, z=Z, yaw=x * 8, scale=s) for x, y, s in ((-20, -18, 1), (23, 16, 1.2), (-17, 23, .9), (27, -3, .8))]
    for i, (x, y, r, m) in enumerate(((8, -10, 6, "acid"), (-13, 4, 4.4, "oilp"), (12, 16, 4.2, "acid"))): piece(f"pool{i}", [flat_mesh(blob(r, i + 1), m)]); put(f"pool{i}", x, y, 2, z=Z + .12)
    def crawler(seed):
        """low, wide and spined with crystal: reads as an enemy at any distance"""
        g = random.Random(seed); W = [ell(0, .4, 2.1, 1.5, 2.3, 1.2, "slate2"), ell(0, -2.1, 1.9, .95, 1.1, .8, "slate2")]
        for s in (-1, 1):
            for y in (-1.2, .5, 2): W.append(sweep([(s * 1, y, 2), (s * 2.6, y * 1.25, 3), (s * 3.3, y * 1.5, .05)], [.45, .34, .14], "slate2", 7))
        return [sculpt(W, .2, 1, .06, 2, 900, seed=seed)] + [at(turned([(.42, 0), (.36, 1.2), (.03, 2.4 + g.random())], "crysP", 5), (g.uniform(-.7, .7), -.8 + i * .65, 2.7), (g.uniform(-20, 5), g.uniform(-22, 22), 0)) for i in range(5)] + [ell(s * .42, -3.05, 2.1, .2, .15, .14, "eye", sides=8) for s in (-1, 1)]
    piece("crawler", crawler(1)); [put("crawler", x, y, 2, z=z, yaw=yaw, scale=s) for x, y, z, yaw, s in ((3, 7, Z, 0, 1.9), (-8, 10, Z, 20, 1.2), (13, 8, Z, -25, 1.3), (-17, -3, Z, 60, 1.1), (21, -4, Z, -60, 1.1), (12, 47, 17.3, 5, 1.2), (-43, 21, 17.4, 60, 1), (46, -11, 17.4, -60, 1), (6, 66, 23, 0, 1.6))]
    wizards(); [put("wiz_" + n, x, y, 2, z=z, yaw=yaw) for n, x, y, z, yaw in (("gold", -1.5, -20, Z, 185), ("teal", 5, -23, Z, 170), ("red", 12.5, -47, 15.1, 185), ("rose", -8, -17, Z, 190))]
    any_ = pick(G(-110, 110, -100, 150), lambda x, y: height(x, y) > 1); C.WATER[0] = None
    print("crystals", scatter(["crys0", "crys1", "crys2", "crys4"], 58, any_, 3, scale=(.6, 1.5), gap=.8, seed=5, sink=.05), scatter(["crys3"], 12, any_, 3, scale=(.6, 1.2), seed=6), scatter(["dead0", "dead1"], 20, any_, 3, scale=(.8, 1.7), seed=7))
    piece("pebble", [stone(2, 1.7, 1.2, seed=3, parts=2, tris=150)]); piece("chip", crystal(2.4, 31, "crysV", 4, 40), foot=.3); print("small", scatter(["pebble", "chip"], 320, any_, 4, scale=(.6, 1.6), seed=8))
    edge = pick(G(-34, 34, -34, 34), lambda x, y: 29 < math.hypot(x, y) < 33); KEEP[:] = KEEP[1:]
    for r_ in range(26): x, y = polar(31, r_ * 13.8); (abs((r_ * 13.8 - 270 + 180) % 360 - 180) > 20 and abs((r_ * 13.8 - 80 + 180) % 360 - 180) > 20) and put("chip" if r_ % 2 else "pebble", x, y, 2, z=Z - .1, yaw=r_ * 40, scale=1.1 + (r_ % 3) * .4)
    def air():
        for x, y, z, w, h in ((0, 70, 8, 190, 26), (0, 130, 34, 260, 60), (-60, 30, 6, 90, 20), (62, 20, 6, 90, 20), (0, -40, 3, 130, 14)): sheet("mist", w, h, (x, y, z), V["arrival"]["eye"])
        for x, y, w in ((-6, 10, 22), (14, 26, 14)): sheet("ray", w, 130, (x, y, 60), V["arrival"]["eye"], -16)
        dust(420, ((-70, 70), (-70, 100), (4, 70)), "lamp", .05, .15, [v["eye"] for v in V.values()])
        lights([((-18, 76, 34), 60000, 8, "#A060FF"), ((32, 78, 34), 60000, 8, "#FF60B0"), ((6, 82, 34), 20000, 4, "#FFA050"), ((60, 26, 18), 22000, 6, "#A060FF"), ((-60, 4, 16), 22000, 6, "#FF60B0"), ((0, -2, 40), 9000, 10, "#A8B4FF"), ((8, -10, 16), 1800, 3, "#80FF40"), ((-30, -80, 34), 9000, 6, "#8090FF")])
    return V, air, dict(grade=dict(shadow="#241C80", lift=.12, tint=(1, .98, 1.05)), walk=[(p, 1) for p in WAY[1:]] + [((0, -10, Z), 0), ((0, 24, Z), 0)] + [(p, 1) for p in OUTW[:-1]])

# =====================================================================================================
def boss():
    """Boss floor: a bare round floor in the dark, ringed by giant flames that light as the boss wakes. Nothing to hide behind.
    Ours is the Alchemist's Laboratory: the floor is a transmutation dial with a basin of fire, water, oil and acid."""
    V = dict(arrival=dict(eye=(-7, -90, 45), look=(1, 8, 9), lens=22), floor=dict(eye=(7, -37, 5.5), look=(0, 14, 20), lens=17))
    sky = base(dict(wall=["#141A24", "#26323C", "#435258", "#7E8C84"], trim=["#1E262E", "#3A4A4C", "#64746C", "#A6AE90"], rock=["#12161E", "#222C32", "#3A464A", "#66726A"], metal=["#5A3418", "#9A6426", "#D4A040", "#FFE48E"], accent=["#24401E", "#4A7A28", "#94C83A", "#E8FF9A"], water=["#0A1014", "#101C20"], sky=["#04070A", "#081014", "#0E1C1E", "#142A28", "#060C10"], lamp="#FFB040", dark="#05080A"),
               5, sun=(66, -30), spots=[(0, 0, 44)], near="#12241E", far="#3E5A2C", mist="#7C9A3C", mist_z=-30, mist_max=.25, start=80, d=330, cool="#4A6A8A")
    K.solid("dial", K.image("t_dial", tex.brick(512, ["#2E3A40", "#4E5C5E", "#74807A", "#B0B49C"], 9, rows=5, per=3, gap=.035)), .05, amount=0, edge=.8); K.solid("dial2", K.image("t_dial2", tex.rock(512, ["#222C34", "#3C4A4E", "#5C6A68", "#949C86"], 5)), .07, amount=0, edge=.9)
    bare("rock", "wall", "trim"); K.solid("wall", bpy.data.images["t_dial2"], .05, amount=.5, edge=.9); K.solid("metal", bpy.data.images["t_metal"], .07, amount=.5, edge=1.2, glow=.06); sky = night(["#04070F", "#081018", "#0C1826", "#122436", "#060C14"], 5)
    fire = tex.ramp(np.clip(tex.fbm(512, 4, 3, 4) * 1.1, 0, 1), ["#2A8A1C", "#62CC22", "#B4F048", "#F6FFC8"]); K.solid("flame", K.image("t_flame", fire), .12, amount=0, edge=0, glow=1.7); K.flat("glow", "#C8F040", 2.0); K.flat("fireb", "#FF7A20", 2.6); K.flat("waterb", "#3A8AD0", 1.0); K.flat("acidb", "#7CE03A", 2.0); K.flat("oilb", "#0A0810"); K.flat("eye", "#FFF6A0", 5)
    K.solid("glass", K.image("t_glass", tex.rock(512, ["#1A3A34", "#3A6A58", "#6AA07C", "#D0F0B8"], 6)), .1, amount=0, edge=1, glow=.12); K.solid("flesh", K.image("t_flesh", tex.rock(512, ["#241A2C", "#44324A", "#64505F", "#94787E"], 7)), .06, amount=.5, edge=1.0)
    K.sky_light(sky, turn=0, fill="#4A62C0", power=1.5, amount=.8, sun_hex="#DCE8B0", below="#2A3A1A")
    land(420, 6, lambda x, y: -60 + 20 * S(90, 160, math.hypot(x, y)), "rock"); KEEP.append((0, 0, 60))
    D = [at(turned([(20, -34), (30, -12), (36, -5), (36.5, -1.2), (35.5, 0), (.01, 0)], "dial2", 72))]; rr = [0, 7, 14, 22, 30, 35]
    for i, (a, b) in enumerate(zip(rr, rr[1:])): D.append(band(max(a, .05) + .18, b - .18, .5, 0, "dial" if i % 2 else "dial2")) if a else D.append(at(turned([(b - .18, 0), (b - .18, .5), (.01, .5)], "dial2", 48)))
    for r in (7, 14, 22, 30): D.append(band(r - .17, r + .17, .42, 0, "glow"))
    for k in range(12):
        a = k * 30; D.append(at(block(.36, 7.4, .12, "metal"), (*polar(26, a + 15), .48), (0, 0, a + 105)))
    for k in range(3):                                             # the great triangle of the dial, inlaid in brass
        p, q = Vector((*polar(21.6, 90 + k * 120), .52)), Vector((*polar(21.6, 210 + k * 120), .52)); D.append(at(block((q - p).length, .5, .1, "metal"), (p + q) / 2, (0, 0, math.degrees(math.atan2(q.y - p.y, q.x - p.x)))))
    for k, m in enumerate(("fireb", "waterb", "acidb", "oilb")): x, y = polar(26, 45 + k * 90); D += [at(turned([(4.4, 0), (4.4, .9), (3.7, .9), (3.7, .55), (.01, .55)], "metal", 28), (x, y, .3)), at(turned([(3.7, 0), (3.7, .12), (.01, .12)], m, 28), (x, y, .84))]
    piece("dial_floor", D, support=True); put("dial_floor", 0, 0, 2, z=0)
    def burner(lit):
        """a giant flask on a bronze stand: the torch of this room"""
        P = [sculpt([sweep([(cos(a) * 3.6, sin(a) * 3.6, -30), (cos(a) * 1.6, sin(a) * 1.6, 2), (cos(a) * 2.9, sin(a) * 2.9, 13)], [.9, .65, .5], "metal", 8) for a in (.5, 2.6, 4.7)] + [at(turned([(1.6, 0), (2.4, .8), (1.6, 1.6)], "metal", 16), (0, 0, 1.5))], .3, 1, .05, 3, 1100), at(turned([(3.0, 0), (3.6, .5), (3.0, 1)], "metal", 24), (0, 0, 12.6)), at(turned([(.3, 0), (2.6, .9), (3.8, 2.8), (3.7, 4.8), (2.2, 6.4), (1.5, 7.2), (1.4, 8.6), (1.9, 9), (1.3, 9), (1.1, 7.4)], "glass", 24), (0, 0, 12.8))]
        if lit:
            P.append(at(turned([(.3, 0), (2.7, 1), (3.86, 2.8), (3.76, 4.1), (.01, 4.2)], "flame", 24), (0, 0, 12.75), (0, 0, 0), 1.012)); g = random.Random(3)
            T = lambda k, h, x=0, z=0: at(turned([(.3 * k, 0), (1.7 * k, h * .13), (2.1 * k, h * .28), (1.6 * k, h * .5), (.75 * k, h * .74), (.02, h)], "flame", 20), (x, 0, 20.2 + z), (0, x * 5, 0))
            P.append(sculpt([T(1.15, 12), T(.62, 7.5, 1.3, .4), T(.55, 6.4, -1.4, .8)], .2, 2, .35, 2.2, 1500, seed=3))
        return P
    piece("burner_on", burner(True)); piece("burner_off", burner(False)); LIT = []
    for k in range(10):
        d = 270 + 24 + k * 34.67; x, y = polar(46, d); on = k not in (7, 8); put("burner_on" if on else "burner_off", x, y, 2, z=-1, yaw=k * 40, scale=1.12); LIT += [(x, y)] if on else []
    piece("walkway", [sculpt([block(11, 44, 3, "dial2")], .5, 1, .15, 5, 500)] + [at(block(1.2, 44, 1.2, "metal"), (s * 5, 0, 2.6)) for s in (-1, 1)] + [at(block(9, .3, .1, "glow"), (0, -18 + i * 7, 3.0)) for i in range(6)], support=True); put("walkway", 0, -56, 2, z=-2.6); put("walkway", 0, 56, 2, z=-2.6)
    def door():
        hole = [(-9, 0), (9, 0), (9, 18), (6.5, 26), (0, 33), (-6.5, 26), (-9, 18)]; P = [at(sculpt([cutout([(-20, -4), (20, -4), (20, 30), (13, 42), (0, 50), (-13, 42), (-20, 30)], [hole], 9, "wall", .5)], .8, 1, .3, 7, 1800)), at(cutout(hole, [], 1.4, "trim", .1), (0, 0, 0)), at(block(.5, .4, 32, "glow"), (0, -.9, 0))]
        for r in (6.5, 4.2): P.append(at(band(r - .4, r, .7, 0, "metal", 40), (0, -.8, 17), (90, 0, 0)))
        for k in range(6): a = k * 60; P.append(at(block(.5, .7, 6.4, "metal"), (sin(rad(a)) * 3.2, -1.0, 17 + cos(rad(a)) * 3.2 - 3.2), (0, 0, 0)))
        return P + [at(turned([(2.4, 0), (1.9, 2), (1.7, 26), (2.5, 29), (2.6, 31)], "metal", 16), (s * 14.4, -5, -2)) for s in (-1, 1)]
    piece("door", door()); put("door", 0, 80, 2, z=0, scale=1.15)
    def vessel(kind, seed):
        """colossal glassware standing in the dark around the room"""
        if kind == 0: prof = [(3, 0), (15, 4), (21, 14), (21, 26), (13, 38), (6, 46), (5, 70), (7, 72), (5, 72)]; liq = [(3, .4), (15.1, 4.2), (21.1, 14), (21.1, 22), (.01, 22.2)]
        elif kind == 1: prof = [(10, 0), (11, 2), (11, 62), (13, 65), (10, 65)]; liq = [(10, .4), (11.1, 2), (11.1, 40), (.01, 40.2)]
        else: prof = [(20, 0), (22, 3), (8, 44), (6, 60), (8, 62), (6, 62)]; liq = [(20, .4), (22.1, 3), (16.4, 18), (.01, 18.2)]
        P = [turned(prof, "glass", 32), at(turned(liq, "acc_" + str(kind), 32), (0, 0, 0), (0, 0, 0), 1.004)] + [at(turned([(r, 0), (r + 1.4, .8), (r + 1.4, 2.6), (r, 3.4)], "metal", 32), (0, 0, z)) for r, z in (((21, 18), (6, 48)) if kind == 0 else ((11, 10), (11, 50)) if kind == 1 else ((20.6, 4), (7.6, 46)))]
        top = prof[-1][1]; return P + [sweep([(0, 0, top - 2), (0, 2, top + 10), (12, 6, top + 17), (30, 10, top + 12), (40, 12, top - 20)], [2.4, 2.2, 2, 2, 2], "metal", 10), at(turned([(24, -20), (24, -2), (22, 0), (.01, 0)], "wall", 28), (0, 0, 0))]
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
        P = [sculpt(W, .42, 1, .3, 4, 6500, seed=3)] + [ell(s * 1.1, -5.7, 21.8, .55, .4, .34, "eye", sides=10) for s in (-1, 1)]
        P += [at(turned([(3.0, 0), (3.5, .4), (3.5, 1.2), (2.7, 1.6), (2.7, .8), (.01, .8)], "metal", 24), (0, -3.6, 14.6), (90, 0, 0)), at(turned([(2.6, 0), (.01, .1)], "flame", 20), (0, -4.8, 14.6), (90, 0, 0))] + [at(block(.5, .5, 5.2, "metal"), (x, -5.0, 12)) for x in (-1.3, 0, 1.3)]
        P += [at(turned([(1, 0), (3.6, 1.2), (4.6, 4), (3.8, 7), (1.7, 9), (1.5, 12), (2, 12.4)], "glass", 24), (0, 5.6, 17), (-14, 0, 0)), at(turned([(1, 0), (3.65, 1.2), (4.66, 4), (4.3, 5.4), (.01, 5.5)], "flame", 24), (0, 5.6, 17), (-14, 0, 0))]
        P += [sweep([(s * 2.6, 6, 26), (s * 6, 3, 25.4), (s * 8.6, .5, 21)], [.6, .6, .7], "metal", 8) for s in (-1, 1)] + [at(turned([(2.8, 0), (3.3, .5), (3.3, 1.8), (2.8, 2.3)], "metal", 18), (-11.6, -6.6, 9.6), (28, -8, 0))]
        P += [sweep([(15.6, -5.9, 10), (15.6, -5.9, 41)], [.8, .8], "metal", 9), sculpt([at(turned([(3.4, 0), (4.2, 1), (4.2, 6), (3.4, 7)], "metal", 8), (12.2, -5.9, 41.5), (0, 90, 0))], .3, 1, .05, 3, 500)]; return P
    piece("warden", warden()); put("warden", 1, 11, 5, z=.5, yaw=-8, scale=1.12)
    wizards(); [put("wiz_" + n, x, y, 2, z=.52, yaw=yaw) for n, x, y, yaw in (("red", -9, -19, 200), ("teal", -1.5, -24, 180), ("gold", 6, -20, 170), ("plum", 13, -13, 140))]
    def air():
        E = V["arrival"]["eye"]
        for x, y, w, l in ((-52, 60, 20, -14), (30, 74, 26, 10), (-14, 88, 16, -4), (74, 50, 18, 18)): sheet("ray", w, 170, (x, y, 60), E, l)
        for x, y, z, w, h in ((0, 96, 0, 260, 50), (-80, 40, -12, 120, 40), (80, 40, -12, 120, 40)): sheet("mist", w, h, (x, y, z), E)
        dust(260, ((-48, 48), (-46, 56), (2, 34)), "glow", .05, .13, [v["eye"] for v in V.values()])
        lights([((x * .93, y * .93, 24), 15000, 3, "#D0FF60") for x, y in LIT] + [((1, 2, 17), 3500, 2, "#D8FF70"), ((0, -4, 60), 22000, 8, "#E8F0C0"), ((0, 62, 30), 14000, 5, "#D0FF60")])
    return V, air, dict(grade=dict(shadow="#1C2C90", lift=.17, tint=(1, .99, 1.02)))

# =====================================================================================================
def checkpoint():
    """Checkpoint: after the dark, one bright, quiet, almost empty place with a single thing to walk up to.
    Ours is Floating Citadel: a pale landing above the clouds. Behind you the boss's green dark, ahead the gate home, beside it the stairs up."""
    V = dict(arrival=dict(eye=(-3, -64, 25), look=(-4, 12, 13), lens=23), door=dict(eye=(-15, -19, 6.6), look=(8, 18, 12), lens=20))
    sky = base(dict(trim=["#A4A6D8", "#D4D0E4", "#F2ECE8", "#FFFBF0"], wall=["#9AA2D6", "#C8CCE6", "#ECE8EA", "#FFF8EC"], rock=["#8088C4", "#A8B0D8", "#D0D2E4", "#F6EEE6"], grass=["#6FA88C", "#9CCB9C", "#C4E2AC", "#EAF4C4"], metal=["#C08A4A", "#E4B868", "#F8DC98", "#FFF4D0"], accent=["#D88A9A", "#F0B0A8", "#FCD4BC", "#FFF0DC"], flower=["#E89AB8", "#FFD0D0", "#FFF6EA"], leaf=["#4A9A9A", "#86C8A4", "#DCF0B8"], sky=["#5E8CE0", "#9CC0F2", "#FFE2CE", "#FFF8EC", "#C6BCE6"], lamp="#FFE0A0", dark="#0C1416"),
               8, sun=(30, -40), spots=[(0, 0, 60)], near="#A8C0F0", far="#FFE6D4", mist="#FFF2E8", mist_z=-30, start=70, d=420)
    K.solid("cloud", K.image("t_cloud", tex.strokes(tex.fbm(512, 3, 4, 3), ["#D8CCEC", "#F2E6F0", "#FFF6F0", "#FFFFFF"], 1500, 26, 12, 0, .5, 4, .03)), .02, shade="#9AA0E0", amount=.7, edge=.25); K.solid("pave", K.image("t_pave", tex.rock(512, ["#A8A8D4", "#C4C2DE", "#DCD6E2", "#EEE6E2"], 6)), .05, amount=0, edge=.5)
    bare("wall", "trim"); K.solid("wall", K.image("t_wl2", tex.brick(512, ["#9AA2D6", "#C2C6E4", "#DEDCE8", "#F4ECE6"], 2, rows=5, per=3, gap=.025)), .035, amount=.5)
    m = bpy.data.materials.new("green"); g = K.G(K.tree_of(m)); q = g.n("VectorMath", 1, operation="DISTANCE", i={0: g.n("Mapping", i={0: g.n("TexCoord", 0), 3: (1, 0, .8)}), 1: (.5, 0, .16)}); K.out(g, g.n("Emission", i={0: g.mix(g.smooth(q, .1, .8), K.lin("#A4F050"), K.lin("#0A1A1C")), 1: 1.0}))
    K.sky_light(sky, turn=150, fill="#A8B8FF", power=2.9, sun_hex="#FFE2B8", below="#E8D0E0"); land(700, 14, lambda x, y: -70, "cloud"); KEEP.append((0, 0, 26))
    under = [(2, -46), (7, -34), (12, -22), (17, -13), (22, -6), (26, -2.2), (26.4, -.8), (25.6, 0)]; P = [sculpt([turned(under + [(.01, 0)], "wall", 48)], .7, 1, .5, 6, 3400), at(turned([(25, 0), (25, .35), (.01, .35)], "pave", 64), (0, 0, -.05))]
    for r in (23.6, 12.6): P.append(band(r - .3, r + .3, .12, .28, "metal"))
    for k in range(8): P.append(at(block(.35, 9.6, .1, "metal"), (*polar(18, k * 45 + 22.5), .3), (0, 0, k * 45 + 112.5)))
    piece("landing", P, support=True); put("landing", 0, 0, 2, z=0)
    piece("gate", orb_gate(3.4)); put("gate", 0, 4, 5, z=.25)
    def way_out():
        """the door you came through: thick pale wall, and the boss room's green dark still inside it"""
        P = [sculpt([at(turned([(17, -60), (15, -20), (14, 0), (13.4, 30), (15, 34), (15, 38)], "wall", 40), (0, 0, 0)), at(cutout([(x, z - 1) for x, z in arch(0, 13, 18)], [], 5, "wall", .3), (0, -13, 0))], .6, 1, .25, 6, 4200)]
        P += [at(cutout(arch(0, 8.4, 14), [], .5, "dark", .05), (0, -15.6, .3)), at(cutout(arch(0, 8.3, 13.9), [], .1, "green", .01), (0, -15.95, .3)), at(cutout([(x, z) for x, z in arch(0, 10.4, 15.4)], [arch(0, 8.4, 14)], 1.2, "metal", .15), (0, -15.8, .2)), at(turned([(16.8, 0), (13, 3), (7.6, 12), (3, 24), (.2, 30)], "accent", 40), (0, 0, 38))]
        return P + [at(block(12, 9, 1.4, "trim"), (0, -19, -1.1))]
    piece("way_out", way_out()); a = 163; x, y = polar(41, a); put("way_out", x, y, 2, z=0, yaw=a - 270 + 180)
    def stair():
        """the other choice: keep climbing. A free-hanging spiral with no rail, up into the light"""
        P = []; n = 34; R = 30
        for i in range(n):
            d = i * 7.2; x, y = polar(R, d); P.append(at(sculpt([block(4.7, 9.5, 1.7, "trim"), at(block(3.4, 6.5, 1.6, "wall"), (0, 0, -1.4))], .35, 1, .08, 4, 170, seed=i), (x, y, i * 1.35), (0, 0, d)) if i % 9 != 7 else at(block(4.7, 9.5, 1.5, "trim"), (x, y, i * 1.35), (0, 0, d)))
        return P
    piece("stair", stair()); put("stair", 8, 36, 2, z=-.6, yaw=-58)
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
    def pot(seed): return [at(turned([(1.6, 0), (2.3, 1.4), (2.1, 2.6), (2.4, 3)], "trim", 20))] + [at(o, (0, 0, 2.4), (0, 0, 0), .55) for o in tree(11, 9, seed, "flower", 4, 40)]
    for i in range(2): piece(f"pot{i}", pot(i + 3))
    for i, d in enumerate((-24, 128, 168)): x, y = polar(20.5, d); put(f"pot{i % 2}", x, y, 2, z=.25, yaw=d)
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
if MODE in ("clay", "final"):
    clay(); shot(f"{OUT}/clay.png", **V["arrival"], size=(960, 540), samples=8); c = check(); print(json.dumps({k: c[k] for k in ("camera_blocked", "focal", "most_repeated", "over_10k", "tris") if k in c})); print("walk", steps(opt["walk"])) if "walk" in opt else None; clay(False)
if MODE in ("color", "final"):
    air(); q = dict(size=(1600, 900), samples=20) if MODE == "final" else dict(size=(960, 540), samples=10)
    for n in [a for a in sys.argv[3:] if a in V] or list(V): p = f"{OUT}/{n}.png"; shot(p, **V[n], **q); K.grade(p, **opt.get("grade", {})); print(n, K.style_check(p), flush=True)
save(f"{OUT}/scene.blend")
