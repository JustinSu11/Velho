"""Fight floor: Emberfall Hollow (Corrupted Forest). One mossy clearing, walled in by giant trees. A colossal fallen tree
lies across the back, still burning inside: the way on is the hole burnt through it. Thorn stags hold the clearing.
Black sap (oil), acid seeps and ember cracks are the weapons."""
from common import *
VIEWS = dict(wide=dict(eye=(-9, -64, 16), look=(3, 20, 15), lens=22), close=dict(eye=(4, -19, 7.5), look=(-1.5, 10, 11.8), lens=25), exit=dict(eye=(14, 8, 5), look=(3, 44, 13), lens=24))
HX = 7      # where the burnt hole is

def height(x, y):
    r = hypot(x, y * .95); n = noise.noise(V3((x, y, 2)) * .045) * 2.4 + noise.noise(V3((x, y, 5)) * .16) * .6; path = S(17, 9, abs(x - HX)) * S(20, 40, y)
    return n * (.18 + .82 * S(36, 52, r)) * (1 - path) + S(42, 95, r) * 17 * (1 - path) * (1 + .4 * noise.noise(V3((x, y, 0)) * .03)) - .7 * (S(9, 6, hypot((x + 17) * .8, y + 6)) + S(8, 5.4, hypot(x - 22, (y - 5) * 1.1)) + S(7, 5, hypot(x + 24, y - 21)))
def trunk():
    """the fallen giant: ridged bark tube along x with a burnt hole through it"""
    L, R = 158, 18; P = []; n, k = 240, 150
    for i in range(n + 1):
        x = -66 + L * i / n; rr = R * (1.12 - .32 * i / n) * (1 + .07 * noise.noise(V3((x * .06, 0, 3)))); row = []
        for j in range(k):
            a = 2 * pi * j / k; tw = a + x * .012; rid = 1.9 * abs(sin(tw * 11 + 1.6 * noise.noise(V3((x * .05, sin(a) * 2, cos(a) * 2))))) ** .6; q = rr * (1 + .02 * noise.noise(V3((x * .5, sin(a) * 9, cos(a) * 9))) * 2 + .06 * rid + .05 * noise.noise(V3((x * .13, sin(a) * 3, cos(a) * 3))))
            row.append((x, 46 + cos(a) * q * .95 + 2.5 * sin(x * .02), 15.5 + sin(a) * q - .02 * x))
        P.append(row)
    o = grid_mesh(P, "giant", wrap=True); hole = []
    bm = bmesh.new(); bm.from_mesh(o.data); kill = []
    for f in bm.faces:
        c = f.calc_center_median(); d = hypot((c.x - HX) / 11, (c.z - 5) / 15) + .16 * noise.noise(V3((c.x, c.z, 0)) * .45)
        if d < 1 and c.z > -3: kill.append(f)
    bmesh.ops.delete(bm, geom=kill, context="FACES"); bm.to_mesh(o.data); bm.free(); return [o]
def rim():
    """charred lip and glowing tunnel walls between the front and back of the hole"""
    P = []
    for k, (m, s, y0, y1) in enumerate((("char", 1.03, 27, 32), ("emberwall", .98, 31, 66))):
        rows = []
        for i in range(9):
            y = y0 + (y1 - y0) * i / 8; row = []
            for j in range(41):
                a = -.35 + (pi + .7) * j / 40; q = 1 + .10 * noise.noise(V3((cos(a) * 2.2, sin(a) * 2.2, y * .16))) + .035 * sin(a * 23 + y * .4); row.append((HX + cos(a) * 11.2 * s * q * (1 - .022 * i * (m == "emberwall")), y, 4.6 + sin(a) * 15.2 * s * q * (1 - .022 * i * (m == "emberwall"))))
            rows.append(row)
        P.append(grid_mesh(rows, m))
    r = random.Random(4)
    for i in range(22):
        a = -.2 + (pi + .4) * i / 21 + r.uniform(-.05, .05); ln = r.choice((.9, 1.2, 1.8, 3.4)); p = V3((HX + cos(a) * 11.6, 28, 4.6 + sin(a) * 15.6)); d = V3((-cos(a) * .75, -r.uniform(.4, 1), -sin(a) * .55)) * ln; P.append(sweep([p, p + d * .5 + V3((0, 0, .2)), p + d], [r.uniform(.5, .95), .4, .04], "char", 7))
    return P
def rootplate():
    """the torn-up root end, a wall of roots taller than the trees"""
    r = random.Random(9); W = []; c = V3((-64, 46, 16))
    for i in range(46):
        a = r.uniform(0, 2 * pi); q = r.uniform(13, 33); w = r.uniform(.5, 1.0) * 2.4; p1 = c + V3((-2, cos(a) * 9, sin(a) * 9)); p2 = c + V3((-6 + r.uniform(-5, 4), cos(a + .2) * q * .7, sin(a + .2) * q * .7)); p3 = c + V3((-4 + r.uniform(-8, 14), cos(a + r.uniform(-.1, .5)) * q, sin(a + r.uniform(-.1, .5)) * q))
        pts = [p1 * (1 - t) ** 2 + p2 * 2 * t * (1 - t) + p3 * t * t for t in [k / 9 for k in range(10)]]; pts = [p + noise.noise_vector(p * .16) * 1.6 for p in pts]; W.append(sweep(pts, [w * (1 - .1 * k) for k in range(10)], "giant", 8))
    return [sculpt(W + [at(chunk(14, 26, 26, "giant", 3), (-65, 46, 3))], .75, 2, .5, 4, 26000)]
def bigtree(seed):
    """a living giant, only its buttressed foot and trunk are ever in view"""
    r = random.Random(seed); R = 4.6; P = [sweep([(0, 0, -3), (.5, 0, 14), (-.6, .7, 40), (.8, 0, 80), (0, 0, 120)], [R * 1.25, R, R * .88, R * .8, R * .7], "bark", 28)]
    for k in range(8): a = k * pi / 4 + r.uniform(-.25, .25); q = r.uniform(8, 14); P.append(sweep([(cos(a) * 2.6, sin(a) * 2.6, r.uniform(9, 15)), (cos(a) * 4.4, sin(a) * 4.4, 5), (cos(a) * q * .7, sin(a) * q * .7, 1.2), (cos(a + .15) * q, sin(a + .15) * q, -1.4)], [1.4, 1.9, 1.3, .5], "bark", 9))
    for k in range(5): a = r.uniform(0, 6.28); z = r.uniform(30, 70); P.append(sweep([(cos(a) * 3, sin(a) * 3, z), (cos(a) * 11, sin(a) * 11, z + 5), (cos(a) * 21, sin(a) * 21, z + 4)], [1.5, .9, .3], "bark", 8))
    o = sculpt(P, .62, 2, .35, 3, 16000, seed=seed)
    for v in o.data.vertices:
        a = atan2(v.co.y, v.co.x); d = hypot(v.co.x, v.co.y)
        if d < 9: k = .28 * abs(sin(a * 9 + noise.noise(v.co * .12) * 3)) ** .6; v.co.x += cos(a) * k; v.co.y += sin(a) * k
    fungi = [at(cutout([(q * cos(t), 0 + q * .28 * sin(t)) for q in [1.5 + .5 * (j % 3)] for t in [pi * i / 10 for i in range(11)]], [], 1.6, "fungus", .1), (cos(b) * 5, sin(b) * 5, 6 + j * 2.3), (0, 0, math.degrees(b) + 90)) for j in range(6) for b in [seed * 1.7 + j * .28]]
    return [o] + fungi
def stag(seed, big=False):
    """thorn stag: a deer of twisted roots with a bone face, bramble antlers and an ember burning in its ribs"""
    r = random.Random(seed); B = lambda pts, rad: sweep(pts, rad, "rootskin", 10); W = []
    W += [B([(0, 3.0, 5.2), (0, 1.6, 5.7), (0, -.4, 5.5), (0, -2.2, 5.9), (0, -3.2, 6.8)], [.9, 1.35, 1.25, 1.5, 1.0]), B([(0, -2.7, 6.3), (0, -4.0, 7.3), (0, -5.0, 9.2)], [1.05, .66, .46])]
    for s in (-1, 1):
        f = .5 * s * (1 if s > 0 else .4)
        W += [B([(s * .8, -2.5, 5.6), (s * 1.05, -2.9 - f, 3.5), (s * .95, -2.5 - f, 1.9), (s * .98, -2.9 - f * 1.5, .25)], [.72, .42, .27, .24]), B([(s * .8, 2.4, 5.4), (s * 1.15, 1.9 + f, 3.7), (s * 1.0, 3.2 + f, 2.0), (s * 1.0, 2.7 + f, .25)], [.95, .52, .27, .25])]
        for y in (-2.9 - f * 1.5, 2.7 + f): W.append(at(stone(.62, .9, .5, "rootskin", 2, 1, 80), (s * .99, y - .15, 0)))
    for i in range(30):        # wound roots, so it never reads as smooth
        t = r.uniform(0, 1); a = r.uniform(0, 6.28); y = 3 - 5.6 * t; W.append(B([(cos(a + u * 1.5) * (1.3 - .1 * u), y - u * 1.7, 5.6 + sin(a + u * 1.5) * 1.35) for u in (0, .33, .66, 1)], [.1, .2, .19, .06]))
    body = sculpt(W, .115, 1, .05, .5, 15000, seed=seed); P = [body]
    for i in range(60):       # loose roots wrapped around body, neck and legs
        a = r.uniform(0, 6.28); k = i % 4; tw = r.uniform(1.5, 3.5) * r.choice((-1, 1)); w = r.uniform(.07, .17); pts = []
        for u in [q / 11 for q in range(12)]:
            if k == 0: y = 2.9 - 5.4 * u; rr = 1.36 + .12 * sin(u * 9 + i); pts.append((cos(a + tw * u) * rr, y, 5.65 + sin(a + tw * u) * rr))
            elif k == 1: rr = 1.12 - .55 * u; pts.append((cos(a + tw * u) * rr, -2.6 - 2.4 * u + sin(a + tw * u) * rr * .5, 6.0 + 3.2 * u + sin(a + tw * u) * rr * .6))
            else: s = 1 if i % 8 < 4 else -1; f = .5 * s * (1 if s > 0 else .4); rr = .66 - .38 * u; y0, y1 = ((-2.5, -2.9 - f * 1.5) if k == 2 else (2.4, 2.7 + f)); bend = (-.45 - f * .5 if k == 2 else .35 + f * .3) * sin(pi * u); pts.append((s * (.85 + .13 * u) + cos(a + tw * u) * rr, y0 + (y1 - y0) * u + bend + sin(a + tw * u) * rr, 5.4 * (1 - u) + .3 * u))
        P.append(sweep(pts, [w * (.5 + .5 * sin(pi * min(1, .12 + u / 11))) for u in range(12)], "rootskin2", 6))
    P += [sculpt([at(turned([(.05, -1.75), (.24, -1.6), (.3, -1.0), (.42, -.4), (.58, .1), (.56, .55), (.2, .85)], "bone", 18), (0, -5.55, 9.35), (-62, 0, 0), (1.12, .95, 1.15)), at(block(.42, 1.3, .2, "bone"), (0, -6.3, 8.25), (30, 0, 0))], .055, 2, .02, .4, 2600)]
    for s in (-1, 1):
        P += [at(turned([(.01, -.17), (.16, -.08), (.19, 0), (.16, .08), (.01, .17)], "darkhole", 12), (s * .44, -5.75, 9.52), (0, 90, 0), (1.35, 1.35, 1.2)), at(turned([(.01, 0), (.1, .1), (.01, .2)], "emberhot", 10), (s * .62, -5.8, 9.42)), at(turned([(.01, 0), (.07, .1), (.01, .2)], "darkhole", 8), (s * .13, -7.28, 8.55))]
        main = [V3((s * .4, -4.95, 9.7)), V3((s * 1.5, -4.3, 11.2)), V3((s * 3.0, -4.1, 12.6)), V3((s * 3.4, -5.0, 14.6)), V3((s * 2.7, -5.9, 16.4))]; P.append(sweep(main, [.27, .25, .21, .15, .03], "antler", 9))
        for i, (d, l) in enumerate((((.2, -1, .55), 2.0), ((.85, -.2, .5), 2.5), ((.8, .5, .8), 2.2), ((-.1, .7, 1), 1.8))):
            p = main[1].lerp(main[3], i / 3.2); q = V3((d[0] * s, d[1], d[2])).normalized() * l; e = p + q + V3((0, 0, .5)); P.append(sweep([p, p + q * .55, e], [.17, .13, .02], "antler", 7)); P += [sweep([p + q * t, p + q * t + V3((s * .25, -.3, .28)) * 1.5], [.08, .01], "antler", 5) for t in (.35, .62)]
        P += [at(cutout([(0, 0), (.95, .3), (1.5, .1), (.8, -.28)], [], .12, "rootskin", .03), (s * .4, -4.75, 9.45), (0, -14 if s > 0 else 194, 20 * s))]
        P += [sweep([(s * 1.1 * q, -1.2 - i * .55, 6.6), (s * 1.62 * q, -1.35 - i * .55, 5.6), (s * 1.0 * q, -1.3 - i * .55, 4.4)], [.09, .13, .07], "bone", 7) for i in range(4) for q in (1.0,)] + [at(turned([(.05, 0), (.42, .3), (.4, .8), (.05, 1.15)], "emberhot", 12), (s * 1.0, -2.0, 5.0))]
    P += [sweep([(r.gauss(0, .5), 2.6 - i * .42, 6.6), (r.gauss(0, .7), 3.0 - i * .42, 7.6 + r.uniform(0, 1.3))], [.2, .02], "antler", 6) for i in range(15)]
    P += [sweep([(r.gauss(0, .3), -3.4 - i * .12, 7 + i * .25), (r.gauss(0, .5), -3.9 - i * .1, 5.4 + i * .25)], [.16, .02], "mossy", 5) for i in range(9)]
    for o in P: o.rotation_mode = "XYZ"
    return P
def bramble(seed):
    r = random.Random(seed); P = []
    for k in range(7):
        a = r.uniform(0, 6.28); q = r.uniform(3, 6.5); h = r.uniform(2.5, 6); pts = curve((cos(a) * 1.2, sin(a) * 1.2, -.4), (cos(a + .9) * q, sin(a + .9) * q, -.4), (cos(a) * q * .3, sin(a) * q * .3, h), 14); P.append(sweep(pts, [.34 * (1 - .05 * i) for i in range(14)], "thorn", 7))
        for i in range(1, 13):
            for _ in range(2): d = V3((r.gauss(0, 1), r.gauss(0, 1), r.gauss(.2, 1))).normalized(); P.append(sweep([pts[i], pts[i] + d * .75], [.13, .01], "thorn", 5))
    return P
def pool(rx, ry, m, seed):
    r = random.Random(seed); rows = [[(cos(a) * rx * q * (1 + .16 * sin(a * 3 + seed) + .07 * sin(a * 7)), sin(a) * ry * q * (1 + .16 * sin(a * 3 + seed) + .07 * sin(a * 7)), .06 * (1 - q)) for a in [6.2832 * j / 60 for j in range(60)]] for q in (.02, .5, .9, 1)]
    P = [grid_mesh(rows, m, wrap=True)] + [at(turned([(.01, .34), (.25, .3), (.42, .14), (.46, 0)], m, 14), (r.gauss(0, rx * .4), r.gauss(0, ry * .4), 0), (0, 0, 0), r.uniform(.6, 1.8)) for _ in range(12)]; return P
def fern(seed):
    r = random.Random(seed); P = palm(1.0, seed, "bark", "fern", 13)[1:]
    for o in P:
        o.data.transform(Matrix.Scale(4.4, 4) @ Matrix.Translation((0, 0, -.86)))
    return P
def build():
    K.AIR.update(sun=(50, 28), spots=[(0, -18, 17), (-14, 14, 12), (34, 14, 10)], near="#1B4A56", far="#6C8E62", mist="#6A8264", mist_z=2, mist_max=.4, start=58, d=150, cool="#3E6C8C", cloud=(.02, .5, .62, 7.0))
    sky = K.materials(dict(rock=["#2C3A48", "#47565C", "#67776A", "#94A07C"], grass=["#1C3F40", "#2F5A42", "#567A42", "#9A9A4A"], bark=["#251F30", "#40333C", "#5F4C46", "#8B7355"], leaf=["#0D3E46", "#236A4C", "#8FB850"], leaf2=["#0F4650", "#2F7A4E", "#A8C458"], blades=["#143E42", "#3A6A44", "#A8A850"], frond=["#0F4A48", "#2F8050", "#A6CC5C"], sky=["#1C4A4A", "#3C7760", "#87AA74", "#D9E2A8", "#5B8A70"], core="#0E3A3C"), sky_seed=5)
    K.sky_light(sky, turn=0, fill="#4E8A92", sun_hex="#FFE7A0", power=3.6, amount=.62); common_mats(); party("ruby moss navy sand")
    B = bpy.data.images; paint("moss_", ["#1C3C38", "#33583E", "#5E7A40", "#A09A4C"], "grass", .08, seed=8); paint("giant", ["#1E1826", "#3B2C34", "#5C473F", "#8E7050"], "bark", .05, 1024, 9, top=B["p_moss_"], topscale=.07, moss=(.55, .72), amount=.35, edge=.8)
    K.solid("bark", B["t_bark"], .06, top=B["p_moss_"], moss=(.35, .8), amount=.5, edge=.8); K.solid("ground", B["p_moss_"], .045, amount=0, edge=.2, fine=.6); K.leafy("fern", B["t_frond"], "#0F4A48", "#2F8050", "#B4D660")
    paint("char", ["#0E0B12", "#1C161E", "#33262A", "#6B3A24"], "bark", .16, seed=5, amount=0); paint("rootskin", ["#1D1624", "#382A35", "#564341", "#86694E"], "bark", .35, seed=6, amount=.2, edge=1); paint("bone", ["#8A7D78", "#BDAF96", "#E0D3B0", "#FBF2D4"], "rock", .5, 256, 7, amount=.15, edge=.9); paint("antler", ["#3A2A30", "#6A4E42", "#9C7C58", "#D0B282"], "bark", .5, 256, 8, amount=.5); paint("thorn", ["#241226", "#4A1F3C", "#7A2F48", "#B4525A"], "bark", .3, 256, 9, amount=.3); paint("mossy", ["#244F3E", "#477A42", "#7DA548", "#B6C95E"], "grass", .3, 256); paint("fungus", ["#8A4A2E", "#D07A38", "#F2AE52", "#FFE0A0"], "rock", .3, 256, 4)
    e = tex.fbm(256, 4, 3, 5); K.solid("emberwall", K.image("p_emb", tex.ramp(np.clip(e * 1.5 - .3, 0, 1), ["#3A0E0C", "#C23A0E", "#FF9A26", "#FFF0A0"])), .07, amount=0, edge=.4, glow=2.0, fine=.3); K.flat("emberhot", "#FF7A1E", 5); K.flat("darkhole", "#0B070E"); K.solid("wayout", K.image("p_wo", tex.ramp(np.clip(tex.fbm(256, 4, 5, 4) * 1.4 - .2, 0, 1), ["#F07A22", "#FFB040", "#FFDC80", "#FFF6D0"])), .07, amount=.3, edge=0, glow=1.1, fine=0, shade="#E8641A")
    K.solid("sap", K.image("p_sap", tex.ramp(tex.fbm(256, 4, 6, 4), ["#0A0710", "#150E1C", "#2B1C38", "#6A4A7C"])), .13, amount=0, edge=.9, fine=.1); K.solid("acid", K.image("p_ac", tex.ramp(np.clip(tex.fbm(256, 5, 7, 4) * 1.3 - .15, 0, 1), ["#4E9A12", "#8FDD1E", "#D2FF4E", "#FAFFC0"])), .13, amount=0, edge=.5, glow=.75, fine=.1); K.flat("spore", "#E8FFB0", 2.2); K.flat("eggglow", "#F4FFD0", 1.7)
    # glowing cracks in the fallen giant
    m = bpy.data.materials["giant"]; t = m.node_tree; diff = next(n for n in t.nodes if n.type == "BSDF_DIFFUSE"); tgt = diff.outputs[0].links[0]; dst = tgt.to_socket; g = K.G.__new__(K.G); g.t = t
    p = g.n("NewGeometry", 0); warp = g.n("VectorMath", operation="ADD", i={0: g.n("Mapping", i={0: p, 3: (.05, .13, .13)}), 1: g.n("VectorMath", operation="SCALE", i={0: g.n("TexNoise", 1, i={0: p, 2: .12, 3: 3}), "Scale": .9})}); cr = g.rng(g.n("TexVoronoi", 0, feature="DISTANCE_TO_EDGE", i={0: warp, 2: 1.5}), .0, .05, 1, 0); near = g.smooth(g.n("VectorMath", 1, operation="DISTANCE", i={0: p, 1: (HX, 34, 10)}), 46, 12); k = g.m("MULTIPLY", g.m("MULTIPLY", cr, near), g.smooth(g.n("TexNoise", 0, i={0: p, 2: .09, 3: 2}), .40, .56)); em = g.n("Emission", i={0: g.mix(k, K.lin("#D8330A"), K.lin("#FFC54A")), 1: g.m("MULTIPLY", k, 7)}); t.links.new(g.n("AddShader", i={0: diff.outputs[0], 1: em}), dst)
    land(380, 1.6, height, "ground"); add("giant", trunk(), 0, 0, 5); add("rim", rim()); add("roots", rootplate())
    add("wayout", [at(cutout([(-13, -4), (13, -4), (13, 24), (-13, 24)], [], .3, "wayout"), (HX, 67, 0))])
    for i in range(3): piece(f"big{i}", bigtree(i + 3), foot=.2)
    r = random.Random(3)
    for i, (x, y) in enumerate(((-47, -8), (-86, 14), (-44, -40), (50, -14), (56, 14), (47, -42), (-26, 82), (18, 86), (44, 78), (-54, 84), (78, 40), (-86, 0), (84, -10), (74, 82), (-4, 108), (36, 112), (-40, 116), (-88, 60), (100, 60), (-70, -30), (70, -34))): put(f"big{i % 3}", x, y, 2, z=height(x, y) - .6, yaw=i * 73, scale=r.uniform(.85, 1.25))
    paint("rootskin2", ["#2A1C28", "#5A4038", "#8A6446", "#C49A62"], "bark", .5, 256, 11, amount=.1, edge=1)
    piece("stag", stag(1)); piece("stagB", stag(2)); put("stagB", -7, 15, 2, z=height(-7, 15) - .05, yaw=16, scale=1.75)
    for x, y, a, s in ((-22, 10, 30, 1.05), (23, 15, -26, 1.1), (-29, -7, 62, .95), (31, -4, -58, 1), (8, 27, -4, 1)): put("stag", x, y, 2, z=height(x, y) - .05, yaw=a, scale=s)
    for n, x, y, a in (("ruby", -8, -25, 176), ("navy", 0, -28, 182), ("sand", 8, -24, 170), ("moss", 14, -30, 160)): put("c_" + n, x, y, 2, z=height(x, y), yaw=a)
    add("sapA", pool(8, 6, "sap", 1), -17, -6, z=.05); add("acidA", pool(6.4, 5, "acid", 2), 22, 5, z=.05); add("sapB", pool(5, 5, "sap", 4), -24, 21, z=.1)
    r2 = random.Random(8); piece("grass0", tuft(1.0, 7)); piece("grass1", tuft(1.3, 9)); piece("bush0", bush(4)); piece("bush1", bush(9)); n_ = 0
    for _ in range(1500):
        a = r2.uniform(0, 6.283); q = 34 * r2.random() ** .5; x, y = cos(a) * q, sin(a) * q - 4
        if noise.noise(V3((x, y, 9)) * .13) > -.12 and height(x, y) > -.25: put(f"grass{_ % 2}", x, y, 5 if False else 2, z=height(x, y) - .05, yaw=_ * 37, scale=r2.uniform(.5, 1.0)); n_ += 1
    for i in range(60): a = r2.uniform(-.35, pi + .35); q = r2.uniform(47, 84); x, y = cos(a) * q, sin(a) * q; (y > 66 or abs(x) > 46) and abs(x - HX) > 17 and put(f"bush{i % 2}", x, y, 2, z=height(x, y) - .5, yaw=i * 50, scale=r2.uniform(1.2, 2.6))
    for i in range(3): piece(f"canopy{i}", [o for k in range(6) for o in pad((r2.uniform(-15, 15), r2.uniform(-9, 9), r2.uniform(-4, 4)), r2.uniform(8, 12), r2.uniform(7, 10), r2.uniform(4, 6), 90, ("leaf", "leaf2")[k % 2], i * 9 + k, .34)])
    for i, (x, y, z) in enumerate(((-44, 10, 56), (-14, 74, 60), (20, 78, 58), (46, 30, 46), (52, 66, 56), (-52, 66, 54), (0, 100, 60), (-34, -14, 44), (40, -10, 45), (-80, 40, 54), (82, 50, 52), (30, 104, 62), (-34, 110, 62))): put(f"canopy{i % 3}", x, y, 2, z=z, yaw=i * 70, scale=1.25)
    KEEP.extend([(0, -26, 14), (-7, 15, 9), (-22, 10, 5), (4, -19, 5), (21, 14, 5), (-17, -6, 9), (22, 5, 7.5), (-9, -64, 14), (-9, -9, 5), (-7, -40, 10), (HX, 32, 13), (HX, 46, 13), (HX, 58, 14), (-29, -7, 5), (31, -4, 5)])
    ring = lambda a, b: lambda q: (lambda t, d: (cos(t) * d, sin(t) * d))(q.uniform(0, 6.283), q.uniform(a, b))
    for i in range(4): piece(f"br{i}", bramble(i))
    for i in range(3): piece(f"rk{i}", [stone((5, 8, 3.4)[i], (4.4, 6, 3)[i], (3.4, 4.6, 2)[i], "rock", i + 40, 3, 1500)])
    for i in range(3): piece(f"fern{i}", fern(i))
    piece("tuft", tuft(1.9, 1)); piece("tuftB", tuft(2.7, 4)); piece("egg", [at(turned([(.3, 0), (.75, .5), (.8, 1.1), (.5, 1.9), (.1, 2.3)], "acid", 18), (0, 0, -.2))] + tuft(1.5, 3))
    print(scatter([f"br{i}" for i in range(4)], 34, ring(37, 56), 3, scale=(.8, 1.5), gap=.45, seed=1), scatter(["rk0", "rk1", "rk2"], 26, ring(30, 60), 3, scale=(.6, 1.3), seed=2, sink=.25), scatter(["rk0", "rk2"], 9, ring(12, 32), 3, scale=(.6, 1), seed=12, sink=.2), scatter(["fern0", "fern1", "fern2"], 120, ring(31, 66), 4, scale=(.7, 1.6), gap=.55, seed=3), scatter(["fern0", "fern1"], 24, ring(12, 33), 4, scale=(.4, .7), seed=33), scatter(["tuft", "tuftB"], 1500, ring(4, 62), 4, scale=(.5, 1.1), gap=.4, seed=4), scatter(["egg"], 13, ring(24, 46), 4, scale=(.7, 1.3), gap=4, seed=5))
    # black roots of the corruption creeping out of the giant
    q = random.Random(12); C_ = []
    for i in range(34):
        x0 = q.choice((-1, 1)) * q.uniform(12, 52) + HX; a = -pi / 2 + q.uniform(-.7, .7); p = V3((x0, 28, 0)); pts = []; n = q.randint(9, 17)
        for k in range(n): a += q.gauss(0, .3); p = p + V3((cos(a), sin(a), 0)) * 2.3; pts.append((p.x, p.y, height(p.x, p.y) + .12 + .5 * max(0, sin(k * 1.9 + i))))
        w = q.uniform(.35, .85); C_.append(sweep(pts, [w * (1 - .92 * k / (n - 1)) for k in range(n)], "thorn", 9))
        for k in range(1, n - 2): C_ += [sweep([pts[k], V3(pts[k]) + V3((q.gauss(0, .6), q.gauss(0, .6), 1)).normalized() * q.uniform(.8, 1.6)], [w * .3, .01], "thorn", 5)]
    add("creep", C_)
    V_ = [piece(f"vine{i}", vines(9, 13 + 4 * i, i, n=7)) for i in range(2)]
    for i in range(16): x = -66 + i * 9.4; abs(x - HX) > 20 and i % 3 and put(f"vine{i % 2}", x, 27.6 + 2 * (x + 78) / 100, 2, z=9 - (i % 3), yaw=0)
    def air():
        e = VIEWS["wide"]["eye"]
        for x, y, w, l in ((-20, 12, 13, -24), (6, 6, 20, -24), (30, 18, 12, -24), (-40, 24, 9, -24)): sheet("ray", w, 120, (x, y, 46), e, l)
        for x, y, z, w, h in ((-40, 70, 12, 120, 34), (50, 70, 12, 120, 34), (0, 100, 26, 260, 60)): sheet("mist", w, h, (x, y, z), e)
        motes(300, ((-40, 40), (-34, 60), (1, 30)), "spore", .05, .13, e, 2); motes(260, ((-16, 24), (12, 44), (1, 34)), "emberhot", .05, .15, e, 3)
        lamps([((HX, 38, 8), 26000, 4, "#FF7A28"), ((HX, 26, 7), 9000, 5, "#FF8A38"), ((-46, 20, 14), 9000, 6, "#58C6A8"), ((46, 8, 14), 7000, 6, "#58C6A8"), ((22, 5, 3), 900, 3, "#B8FF50"), ((2, -30, 18), 5000, 9, "#FFE2B0")])
    return VIEWS, air, dict(shadow="#123A5A", lift=.09, sat=1.14, contrast=1.16, tint=(1.0, 1.01, .98))
if __name__ == "__main__": run("fight", build)
