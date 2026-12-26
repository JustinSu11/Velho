"""Sanctuary: Sailmarket Square. One sunny town square. Plaster houses with barrel-tile roofs on three sides, huge
patchwork sails strung overhead that throw coloured shade, an old tree, a fountain. The town's own gatehouse is the
portal: its arch is filled with blue light."""
from common import *
W, D = 92, 96
VIEWS = dict(wide=dict(eye=(-5, -60, 19), look=(-1, 20, 15), lens=23), close=dict(eye=(-30, -11, 6), look=(-43, 12, 9), lens=23), gate=dict(eye=(-7, 4, 6), look=(1, 48, 17), lens=24))

def window(x, z, w, h, sh, seed, arched=False):
    P = [at(block(w + .9, .5, .35, "stonecut"), (x, -.35, z - .4)), at(block(w + .7, .4, .4, "stonecut"), (x, -.25, z + h))]
    P += [at(block(.16, .16, h, "wood"), (x, .05, z)), at(block(w, .16, .14, "wood"), (x, .05, z + h * .55)), at(block(w, .06, h, "glasslit" if seed % 3 == 0 else "glassday"), (x, .3, z))]
    for s in (-1, 1): P += [at(block(.14, .3, h, "wood"), (x + s * w / 2, 0, z)), *moved(shutter(w * .5, h, sh, s), (x + s * (w * .5 + .12), -.32, z), (0, 0, s * (14 + seed * 7 % 20)))]
    if seed % 2 == 0: P += [at(block(w + .5, .8, .6, "wood"), (x, -.75, z - .75))] + [o for k in range(3) for o in shift(pad((0, 0, 0), .62, .5, .5, 12, ("petalA", "petalB", "petalC")[(seed + k) % 3], seed + k, .55, "leafcore"), (x - w * .4 + k * w * .4, -.8, z - .02))]
    return P
def shift(objs, d):
    for o in objs: o.location = V3(o.location) + V3(d)
    return objs
def shutter(w, h, m, s):
    P = [block(w, .1, h, m + "D")] + [at(block(w * .7, .1, .2, m), (0, -.1, .3 + (h - .6) / 13 * k), (38, 0, 0)) for k in range(13)] + [at(block(.15, .2, h, m), (q * (w / 2 - .07), -.07, 0)) for q in (-1, 1)] + [at(block(w, .2, .2, m), (0, -.07, z)) for z in (0, h * .47, h - .2)]
    for o in P: 
        for v in o.data.vertices: v.co.x += s * w / 2
    return P
def house(w, h, d, wall, sh, seed, tall=0):
    """front faces -y; ground floor door + windows, upper windows, tiled gable roof"""
    r = random.Random(seed); P = []; n = max(2, int(w / 6)); xs = [-w / 2 + w * (i + .5) / n for i in range(n)]; door = r.randrange(n); holes = []; fl = [1.9 + 7.6 * k for k in range(int((h - 1) / 7.4))]
    for i, x in enumerate(xs):
        for k, z in enumerate(fl):
            if k == 0 and i == door: holes.append(arch(x, 3.6, 6.6, 8)); holes[-1][0] = (x - 1.8, .3); holes[-1][-1] = (x + 1.8, .3)
            else: holes.append([(x - 1.15, z + .6), (x + 1.15, z + .6), (x + 1.15, z + 4.4), (x - 1.15, z + 4.4)])
    rise = w * .3; out = [(-w / 2, 0), (w / 2, 0), (w / 2, h), (0, h + rise), (-w / 2, h)] if seed % 2 else [(-w / 2, 0), (w / 2, 0), (w / 2, h), (-w / 2, h)]
    P.append(at(cutout(out, holes, .9, wall, .1), (0, .45, 0))); P.append(at(block(w - .5, d - 1, h - .1, wall), (0, d / 2 + .7, 0))) if False else None
    for s in (-1, 1): P.append(at(block(.9, d, h, wall), (s * (w / 2 - .45), d / 2, 0)))
    P.append(at(block(w, .9, h, wall), (0, d - .45, 0))); P.append(at(block(w - 1.4, .3, h - .5, "darkroom"), (0, 1.8, 0)))
    for i, x in enumerate(xs):
        for k, z in enumerate(fl):
            if k == 0 and i == door:
                P += [at(cutout(arch(0, 3.6, 6.3, 8), [], .3, "wood", .05), (x, .55, .3))] + [at(block(.07, .1, 5.4, "darkroom"), (x + q, .38, .4)) for q in (-1.1, -.4, .4, 1.1)] + [at(block(3.2, .12, .3, "iron"), (x, .36, q)) for q in (1.4, 4.2)] + [at(block(4.8, 2.2, .45, "stonecut"), (x, -.9, 0))]
                for a in range(9): t = pi * a / 8; P.append(at(block(.82, .55, 1.0, "stonecut"), (x - cos(t) * 2.15, -.12, 4.75 + sin(t) * 2.15 - .5 * 0), (0, -90 + 180 * a / 8, 0)))
                for s in (-1, 1): P += [at(block(.85, .55, 1.35, "stonecut"), (x + s * 2.2, -.12, .3 + q * 1.45)) for q in range(3)]
            else: P += window(x, z + .6, 2.3, 3.8, sh, seed + i * 3 + k)
    for s in (-1, 1): P += [at(block(.95 if q % 2 else 1.35, .5, 1.05, "stonecut"), (s * (w / 2 - .5), -.12, .1 + q * 1.15)) for q in range(int(h / 1.15))]
    P.append(at(block(w + .3, .4, .5, "wood"), (0, -.15, fl[-1] - .9)))
    if seed % 2:        # gable to the street
        for s in (-1, 1): o = tiles(d + 2, w / 2 + 1, rise * (w / 2 + 1) / (w / 2), "tile", seed); P.append(at(o, (s * (w / 2 + 1), d / 2, h - rise / (w / 2)), (0, 0, 90 if s > 0 else -90)))
        P.append(at(block(.8, d + 2, .7, "tile"), (0, d / 2, h + rise - .1)))
    else:
        rise = d * .3
        for s in (-1, 1): P.append(at(tiles(w + 1.6, d / 2 + 1, rise * (d / 2 + 1) / (d / 2), "tile", seed + s), (0, d / 2 - s * (d / 2 + 1), h - rise / (d / 2)), (0, 0, 0 if s > 0 else 180)))
        P += [at(block(w + 1.6, .8, .7, "tile"), (0, d / 2, h + rise - .1))] + [at(cutout([(-d / 2, 0), (d / 2, 0), (0, rise)], [], .8, wall, .05), (s * (w / 2 - .4), d / 2, h), (0, 0, 90)) for s in (-1, 1)]
        P += [at(block(.35, 1.4, .35, "wood"), (-w / 2 + 1 + q * 1.8, -.7, h - .5)) for q in range(int(w / 1.8))]
    P += [at(block(1.9, 1.9, 5, wall), (w * .27, d * .6, h + rise * .2)), at(block(2.4, 2.4, .5, "stonecut"), (w * .27, d * .6, h + rise * .2 + 5))]
    return [p for p in P if p]

def gatehouse():
    P = [cutout([(-11, 0), (11, 0), (11, 33), (-11, 33)], [arch(0, 11, 17, 16)[1:-1] and [(-5.5, .2)] + arch(0, 11, 17, 16)[1:-1] + [(5.5, .2)], [(-4.6, 23), (-1.8, 23), (-1.8, 28), (-3.2, 29.6), (-4.6, 28)], [(1.8, 23), (4.6, 23), (4.6, 28), (3.2, 29.6), (1.8, 28)]], 9, "wallstone", .25)]
    P += [at(block(1.5 if k % 2 else 2.1, .9, 1.25, "stonecut"), (s * 10.6, -4.4, .1 + k * 1.33)) for k in range(24) for s in (-1, 1)]
    for a in range(17): t = pi * a / 16; P.append(at(block(1.12, 1.2, 1.9, "stonecut"), (-cos(t) * 5.6, -4.6, 11.5 + sin(t) * 5.6), (0, -90 + 180 * a / 16, 0)))
    P += [at(block(1.7, 1.2, 1.55, "stonecut"), (s * 6.4, -4.6, .1 + k * 1.63)) for k in range(7) for s in (-1, 1)]
    P += [at(cutout(arch(0, 11, 17, 16), [], .3, "portal", .02), (0, .5, 0)), at(block(24.5, 11, 1.1, "stonecut"), (0, 0, 20.3)), at(block(25, 11.5, 1.2, "stonecut"), (0, 0, 32.6))]
    P += [at(turned([(.7, 0), (.7, 7), (1.0, 7.4)], "stonecut", 16), (x, y, 33.6)) for x in (-9, -3, 3, 9) for y in (-3.6, 3.6)] + [at(block(23.5, 10.5, .9, "stonecut"), (0, 0, 41))]
    for k in range(4): q = [(12.6, 6.2), (6.2, 12.6)][k % 2]; pass
    for s in (-1, 1): P.append(at(tiles(26, 6.6, 9, "tile", 5 + s), (0, -s * 6.6, 41.6), (0, 0, 0 if s > 0 else 180)))
    P += [at(cutout([(-5.6, 0), (5.6, 0), (0, 8.4)], [], .8, "wallstone", .05), (s * 11.4, 0, 41.8), (0, 0, 90)) for s in (-1, 1)] + [at(block(26, .9, .8, "tile"), (0, 0, 50.4))]
    P += [at(turned([(.3, 4.6), (1.0, 4.4), (1.3, 3), (1.6, 1.2), (2.4, .1), (2.3, 0), (1.9, .3)], "brass", 32), (0, -.2, 35.2)), at(turned([(.1, 0), (.45, .3), (.1, .9)], "iron", 12), (0, -.2, 34.7))]
    P += [at(o, (0, -5, 0)) for k in range(3) for o in [at(block(17 - k * 1.6, 7 - k * 2, .5, "stonecut"), (0, -3 + k, k * .5))]]
    return P
def fountain():
    ring = lambda r0, r1, h, m, n: [at(o, (0, 0, 0), (0, 0, 360 * k / n)) for k in range(n) for o in [cutout([(r0, 0), (r1, 0), (r1 + .15, h * .8), (r1 + .4, h), (r0 - .2, h)], [], r1 * 6.2832 / n * .96, m, .1)]]
    P = ring(8.2, 9.2, 2.3, "stonecut", 26) + [at(turned([(8.5, 0), (8.5, .1)], "poolw", 40), (0, 0, 1.6)), turned([(2.4, 0), (2.4, 1.6), (1.6, 2.2), (1.1, 4), (1.3, 5.2), (3.6, 6), (4.2, 6.6), (4.0, 6.9), (3.6, 6.6), (.9, 6.4), (.7, 8.4), (.9, 9.2), (2, 9.7), (2.3, 10.1), (2.1, 10.3), (.4, 10), (.3, 11.4), (.01, 12)], "stonecut", 36)]
    P += [at(turned([(3.7, 0), (3.7, .1)], "poolw", 30), (0, 0, 6.55))]
    for k in range(10):
        a = k * pi / 5; P.append(sweep([(cos(a) * q, sin(a) * q, z) for q, z in ((3.9, 6.7), (4.8, 6.6), (5.5, 5.2), (5.9, 3.4), (6.1, 1.6))], [.12, .14, .15, .17, .22], "jet", 7))
    return P
def table(m, seed):
    P = [at(turned([(1.9, 0), (2.0, .08), (1.9, .2)], "wood", 28), (0, 0, 2.5)), turned([(.9, 0), (.8, .15), (.18, .3), (.16, 2.5)], "iron", 14)]
    P += [at(turned([(.15, 0), (.26, .3), (.3, .55), (.27, .56)], ("brass", "stonecut")[k % 2], 14), (cos(k * 2.1) * 1.1, sin(k * 2.1) * 1.1, 2.7)) for k in range(3)] + [at(turned([(.3, 0), (.7, .12), (.72, .16)], "stonecut", 18), (.2, -.3, 2.7)), at(stone(.55, .4, .3, "bread", seed, 2, 120), (.2, -.3, 2.8))]
    for k in range(3):
        a = k * 2.094 + seed; c = [at(turned([(.75, 0), (.8, .06), (.75, .16)], "wood", 18), (0, 0, 1.5))] + [sweep([(sx * .45, sy * .45, 1.5), (sx * .6, sy * .6, 0)], [.08, .07], "wood", 6) for sx in (-1, 1) for sy in (-1, 1)] + [sweep([(-.62, .5, 1.6), (-.66, .75, 3.1), (0, .9, 3.4), (.66, .75, 3.1), (.62, .5, 1.6)], [.08] * 5, "wood", 7), sweep([(-.62, .72, 2.5), (0, .85, 2.6), (.62, .72, 2.5)], [.06] * 3, "wood", 6)]
        e = bpy.data.objects.new("e", None); M = Matrix.Translation((cos(a) * 3.1, sin(a) * 3.1, 0)) @ Matrix.Rotation(a - pi / 2, 4, "Z"); bpy.context.view_layer.update()
        for o in c: o.data.transform(M @ o.matrix_world); o.matrix_world = Matrix()
        P += c
    return P
def build():
    K.AIR.update(sun=(44, -52), spots=[(0, 40, 30), (-40, 6, 26), (4, -6, 24)], near="#6FB2E8", far="#CFE9F4", mist="#EAF5F6", mist_z=4, start=95, d=520, cool="#7A8FD8")
    sky = K.materials(dict(rock=["#6E7391", "#8F93A6", "#B8B3AE", "#DDD2BE"], sky=["#1E74D8", "#55ACEE", "#BDE3F5", "#FFFFFF", "#A9BFE6"], leaf=["#1D6A5A", "#4E9E48", "#C6DC63"], leaf2=["#24706A", "#6BB04E", "#DDE67A"], flower=["#C24A7C", "#F07A9A", "#FFD3C4"]), sky_seed=33)
    K.sky_light(sky, turn=70, fill="#86AEEE", sun_hex="#FFEFC8", power=4.4, amount=1.0); common_mats(); party("ruby moss navy plum sand rose")
    for n, c in dict(plA=["#C9A98A", "#E9CFA6", "#F6E4BF", "#FFF4DA"], plB=["#B98A6A", "#DDA873", "#EDC08A", "#FBDCAE"], plC=["#B98488", "#DDA59C", "#EDBFB0", "#FBDDCB"], plD=["#8FA39A", "#B3C3AE", "#CEDABF", "#E9EFD6"]).items(): paint(n, c, "rock", .06, seed=len(n) + ord(n[-1]), amount=.35, shade="#8A86B8", edge=.35)
    paint("tile", ["#8E3B38", "#BC5440", "#D8754C", "#F2A36C"], "rock", .22, seed=5, amount=.1, edge=.9); paint("stonecut", ["#8C8894", "#B0A8A2", "#CFC5B2", "#EDE4CC"], "rock", .16, seed=6, amount=.25, edge=.8); paint("wallstone", ["#9A8F92", "#BFB09F", "#D9CAAE", "#F1E5C8"], "brick", .07, 1024, 7, amount=.3, rows=8, per=4, gap=.05)
    for n, c in dict(pvA=["#8E8794", "#AFA59F", "#C9BDAA", "#E4D9C0"], pvB=["#9A8A88", "#BFA590", "#D6BD9C", "#EBD8B6"], pvC=["#807F92", "#9FA0A8", "#BDBAB2", "#DAD5C4"]).items(): paint(n, c, "rock", .2, 256, ord(n[-1]), amount=0, edge=.9)
    for n, h in dict(shA="#2F7F8C", shB="#4C8A4E", shC="#A8463E", shD="#3D5FA8").items(): paint(n, [tone(h, .7), h, tone(h, 1.2), tone(h, 1.4)], "bark", .4, 256, 3, amount=.2); paint(n + "D", [tone(h, .5), tone(h, .75), tone(h, .9), h], "bark", .4, 256, 3, amount=.2)
    for n, h in dict(petalA=["#B23A5E", "#EE6A7E", "#FFC2B8"], petalB=["#C2651E", "#FFA63A", "#FFE58A"], petalC=["#7C55B8", "#B48AE8", "#EBD8FF"]).items(): K.leafy(n, bpy.data.images["t_leaf"], *h)
    K.flat("darkroom", "#3A3048"); paint("glassday", ["#3F6E98", "#6FA2C4", "#A4CCDE", "#DDEFF4"], "grass", .14, 256, 5, amount=0, fine=0); paint("glasslit", ["#D98A3A", "#F6B95A", "#FFDC8C", "#FFF2C4"], "rock", .2, 256, 6, amount=.4, glow=.7, fine=0); K.flat("bread", "#D99A4E"); K.flat("jet", "#DDF6FF", .5); K.flat("poolw", "#58C6DC", .35)
    a = tex.fbm(256, 5, 4, 4); q = np.repeat(tex.ramp(np.clip(a * 1.3 - .1, 0, 1), ["#0E4FE0", "#1F8CFF", "#58C8FF", "#D8F8FF"])[None], 1, 0)[0]; K.solid("portal", K.image("p_portal", q), .09, amount=0, edge=0, glow=.95, fine=0)
    sails = dict(sailR="#E8604C", sailY="#F8C452", sailB="#3F8FD0", sailC="#FBF0D6", sailG="#5DB08A")
    for n, h in sails.items(): paint(n, [tone(h, .8), h, tone(h, 1.06), tone(h, 1.18)], "brick", .045, 512, 4, rows=6, per=4, gap=.02, amount=0, edge=.5, glow=.22, fine=.25)
    hills = lambda x, y: (S(70, 210, y) * 46 + S(62, 200, abs(x)) * 30) * (.7 + .5 * noise.noise(V3((x, y, 0)) * .012)) + noise.noise(V3((x, y, 4)) * .05) * 1.5 * S(56, 90, max(abs(x), y)) - .6
    land(900, 6, hills, "ground"); K.solid("ground", bpy.data.images["t_grass"], .03, amount=0, edge=.2)
    P = slabs(W + 14, D + 34, 2.3, ["pvA", "pvB", "pvC"], 3, .16, .35, lambda x, y: hypot(x - 23, y - 11) > 8.4); add("plaza", P + [at(block(W + 14, D + 34, .2, "pvC"), (0, 0, -.05))], 0, 0, 1)
    put_h = lambda n, x, y, yaw: put(n, x, y, 2, z=.2, yaw=yaw)
    specs = [(16, 17, 14, "plA", "shA", 2), (13, 24, 13, "plB", "shB", 3), (18, 17, 14, "plC", "shD", 4), (14, 24, 14, "plD", "shC", 5), (15, 17, 13, "plB", "shD", 6), (12, 24.5, 13, "plA", "shC", 7)]
    for i, s in enumerate(specs): piece(f"house{i}", house(*s))
    x = -46
    for i, (k, y) in enumerate(((3, 40), (0, 24.6), (5, 10), (4, -4), (1, -19), (2, -35.5))): put_h(f"house{k}", -46, y, 90)
    for i, (k, y) in enumerate(((1, 41), (2, 25), (3, 8.6), (5, -4.9), (0, -19.5), (4, -36))): put_h(f"house{k}", 46, y, -90)
    for k, x in ((4, -38.8), (3, -23.6), (1, 23), (0, 38)): put_h(f"house{k}", x, 49, 0)
    piece("gatehouse", gatehouse()); put("gatehouse", 0, 52, 5, z=.3); KEEP.append((0, 40, 12))
    add("fountain", fountain(), -14, 5, z=.4); piece("oak", tree(34, 34, 12, "leaf2", 7, 130), foot=.1); put("oak", 23, 11, 2, z=.2, scale=.85)
    add("bed", slabs(1, 1, 1, "pvA", 1) + [at(o, (0, 0, 0), (0, 0, 360 * k / 20)) for k in range(20) for o in [cutout([(7.4, 0), (8.6, 0), (8.6, 1.7), (7.4, 1.7)], [], 2.45, "stonecut", .12)]] + [turned([(7.6, 0), (7.6, 1.2), (4, 1.6), (.1, 1.8)], "soil", 30)], 23, 11, z=.3); K.solid("soil", bpy.data.images["t_grass"], .1, amount=0)
    for k in range(16): a = k * .39; put_ = [piece(f"fl{j}", pad((0, 0, .5), 1.2, 1.1, .9, 30, ("petalA", "petalB", "petalC")[j], j, .42)) for j in range(3)] if k == 0 else 0; put(f"fl{k % 3}", 23 + cos(a) * 6, 11 + sin(a) * 6, 5, z=1.6, yaw=k * 50, scale=.9 + .1 * (k % 3))
    M = [(-33, -27), (-27, 27), (28, 33), (35, -22), (-29, 1), (33, 6)]
    mast = lambda: [sweep([(0, 0, 0), (.1, 0, 16), (0, .1, 33)], [.75, .6, .42], "wood", 14), at(turned([(.6, 0), (.95, .3), (.6, .8), (.2, 1.6), (.01, 2.2)], "brass", 16), (0, 0, 33))] + [at(turned([(.76, 0), (.86, .1), (.76, .5)], "iron", 16), (0, 0, z)) for z in (2, 10)] + [turned([(2, 0), (2, .8), (1.3, 1.4), (.8, 1.5)], "stonecut", 8), *[at(turned([(.62, 0), (.74, .1), (.62, .2)], "ropes", 12), (0, 0, 29.5 + j * .22)) for j in range(9)]]
    piece("mast", mast()); [put("mast", x, y, 2, z=.3) for x, y in M]
    T = lambda i, z=30: (*M[i], z)
    P = [cloth(T(1), T(4, 27), (-45, 0, 19), (-45, 24, 22), 3, "sailB"), cloth(T(4, 29), T(0, 31), (-45, -26, 20), (-45, -3, 17), 3, "sailY"), cloth(T(2, 31), (45, 28, 21), (45, 9, 18), T(5, 27), 3, "sailR"), cloth(T(5, 29), (45, 5, 20), (45, -20, 18), T(3, 30), 3, "sailC"), cloth(T(1, 33), (-13, 47, 27), (-40, 47, 21), (-45, 28, 24), 2.4, "sailG")]
    B = [(T(1, 31), T(2, 31), 5), (T(4, 30), T(5, 30), 6), (T(0, 29), T(3, 29), 5)]
    add("sails", P + [rope(a, b, s) for a, b, s in B])
    flags_ = []
    for a, b, s in B:
        for k in range(1, 24): t = k / 24; p = V3(a).lerp(V3(b), t) - V3((0, 0, s * sin(pi * t))); d = (V3(b) - V3(a)).normalized(); flags_.append(grid_mesh([[p - d * .55, p + d * .55], [p - d * .3 + V3((.1, .1, -1)), p + d * .3 + V3((.1, .1, -1))], [p + V3((.2, .1, -1.8)), p + V3((.22, .1, -1.8))]], list(sails)[k % 5]))
    add("bunting", flags_)
    for i in range(2): piece(f"table{i}", table("wood", i))
    for i, (x, y) in enumerate(((-33, 3), (-35, 14), (-31, -9), (-34, -20), (33, -4), (35, 15), (32, -15), (-20, 34), (18, 36))): put(f"table{i % 2}", x, y, 2, z=.55, yaw=i * 40)
    folk = [("ruby", -30, 6.5, 60), ("sand", -36, -1, 200), ("navy", -3, -14, 200), ("plum", -.5, -15.5, 120), ("moss", 8, -20, 170), ("rose", 11, 22, 10), ("sand", 1, 26, 0), ("navy", 4, 28, 20), ("ruby", 24, -10, 80), ("plum", -20, 20, 130), ("moss", -31, 18, 250), ("rose", -18, -20, 40), ("ruby", -4, 34, 180), ("navy", -32, -12, 100), ("sand", 30, 10, 300), ("moss", -19, -2, 90), ("plum", 36, -10, 260)]
    for n, x, y, a in folk: put("c_" + n, x, y, 2, z=.6, yaw=a)
    pot = [turned([(1.0, 0), (1.3, 1), (1.2, 1.8), (1.45, 2.1), (1.3, 2.2), (1.1, 1.9)], "tile", 20)]; piece("potA", pot + pad((0, 0, 3.4), 1.7, 1.7, 1.9, 60, "leaf", 4, .4)); piece("potB", [turned([(1.0, 0), (1.3, 1), (1.2, 1.8), (1.45, 2.1), (1.3, 2.2), (1.1, 1.9)], "tile", 20)] + pad((0, 0, 2.7), 1.6, 1.6, 1.1, 50, "petalA", 5, .4))
    for i in range(22): s = -1 if i % 2 else 1; put(("potA", "potB")[i % 3 % 2], s * (43.6 - (i % 5) * .3), -42 + i * 4.1, 2, z=.5, yaw=i * 30, scale=.8 + .1 * (i % 4))
    pil = [turned([(26, 0), (17, 40), (13, 120), (12, 700)], "pillarf", 28)]; K.solid("pillarf", K.image("p_pf", tex.brick(512, ["#9FB4D8", "#B9CBE4", "#D3E0EE", "#EAF2F8"], 3)), .012, amount=0, fine=0); piece("skyp", pil)
    for x, y in ((-190, 470), (110, 560), (330, 420)): put("skyp", x, y, 2, z=-10)
    for i in range(3): piece(f"tr{i}", tree(26 + 5 * i, 24, 60 + i, "leaf", 5, 70), foot=.1)
    r = random.Random(4)
    for i in range(46): a = r.uniform(-1.2, 1.2); q = r.uniform(85, 260); x, y = sin(a) * q, 40 + cos(a) * q; put(f"tr{i % 3}", x, y, 2, z=hills(x, y) - 1, yaw=i * 40, scale=r.uniform(.7, 1.2))
    def air():
        e = VIEWS["wide"]["eye"]
        for x, y, z, w, h in ((0, 150, 24, 420, 40), (0, 300, 50, 700, 70)): sheet("mist", w, h, (x, y, z), e)
        motes(130, ((-40, 40), (-40, 40), (2, 26)), "wandtip", .04, .09, e); lamps([((0, 44, 9), 5000, 3, "#59B8FF"), ((-40, 6, 13), 1500, 4, "#FFD9A0")])
    return VIEWS, air, dict(shadow="#3B4FA8", lift=.06, sat=1.12, contrast=1.12)
if __name__ == "__main__": run("sanctuary", build)
