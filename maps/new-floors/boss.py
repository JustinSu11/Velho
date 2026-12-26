"""Boss floor: The Wax King's Vigil (Forgotten Catacombs). One long burial hall. Rows of ribbed columns, walls of coffin
niches, thousands of candles. At the far end a giant king of bone and melted wax leans over the climbers. His crown is a
candelabra and his staff is a candle snuffer: where it lands, the light goes out. Wax burns, water sets it."""
from common import *
VIEWS = dict(wide=dict(eye=(-13, -66, 15), look=(1, 20, 20), lens=22), close=dict(eye=(-11, -14, 13), look=(1, 20, 37.5), lens=25), wall=dict(eye=(10, -30, 6), look=(-26, -6, 9), lens=24))
HW, Y0, Y1, H = 33, -78, 62, 62

def candle(r, h, seed, lit=True):
    g = random.Random(seed); o = turned([(r * 1.05, 0), (r, h * .1), (r * .97, h * .9), (r * 1.02, h * .97), (r * .8, h), (r * .3, h - r * .3), (.01, h - r * .35)], "wax", 20)
    P = [o]
    for i in range(int(6 + r * 5)): a = g.uniform(0, 6.28); l = h * g.uniform(.2, .8); w = r * g.uniform(.1, .2) + .03; P.append(sweep([(cos(a) * r * .9, sin(a) * r * .9, h * .99), (cos(a) * r * 1.03, sin(a) * r * 1.03, h * .9), (cos(a) * r * 1.04, sin(a) * r * 1.04, h - l * .8), (cos(a) * r * 1.07, sin(a) * r * 1.07, h - l)], [w * .7, w, w, w * 1.5], "wax", 7))
    P.append(at(turned([(r * 1.7, 0), (r * 1.6, .08 * r + .03), (r * 1.1, .2 * r + .08)], "wax", 18), (0, 0, 0)))
    if lit: P += shift3(flame(max(.75, r * 2.1), seed), (0, 0, h - r * .3))
    return P
def shift3(L, d):
    for o in L: o.location = V3(o.location) + V3(d)
    return L
def cluster(seed, n=9, R=2.4, lo=.6, hi=3.2):
    r = random.Random(seed); P = []
    for i in range(n): a = i * 2.4; q = R * (i / n) ** .6; P += shift3(candle(r.uniform(.2, .42), max(lo, hi * (1 - .7 * q / R) * r.uniform(.6, 1.1)), seed * 31 + i, r.random() < .85), (cos(a) * q, sin(a) * q, 0))
    o = turned([(R * 1.25, 0), (R * 1.15, .12), (R * .6, .25), (.1, .3)], "wax", 36)
    for v in o.data.vertices: a = atan2(v.co.y, v.co.x); k = 1 + .16 * sin(a * 5 + seed) + .08 * sin(a * 11); v.co.x *= k; v.co.y *= k
    return P + [o]
def skull(s=1, m="bone", jaw=True):
    """readable carved skull, faces -y, 1 unit wide"""
    W = [at(turned([(.05, -.5), (.34, -.42), (.5, -.1), (.52, .14), (.46, .44), (.32, .62), (.12, .7)], m, 28), (0, .08, .72), (0, 0, 0), (1, 1.2, 1)), at(block(.5, .4, .42, m), (0, -.36, .1)), at(block(.84, .24, .15, m), (0, -.44, .43)), at(block(.72, .22, .14, m), (0, -.5, .74))]
    if jaw: W += [sweep([(-.36, .1, .3), (-.34, -.2, -.05), (0, -.52, -.14), (.34, -.2, -.05), (.36, .1, .3)], [.09, .11, .14, .11, .09], m, 9)]
    o = sculpt(W, .035, 3, .012, .3, 5200); P = [o]
    P += [at(turned([(.01, -.1), (.13, -.06), (.17, 0), (.13, .06), (.01, .1)], "void", 16), (sx * .2, -.485, .6), (90, 0, sx * -10), (1, 1.05, 1)) for sx in (-1, 1)] + [at(cutout([(-.07, 0), (.07, 0), (0, .17)], [], .08, "void", .01), (0, -.6, .36))]
    P += [at(block(.062, .07, .12, "tooth"), (x, -.565 + abs(x) * .28, z)) for x in [-.18 + .072 * i for i in range(6)] for z in (.06, -.07 if jaw else .06)]
    if s != 1:
        for q in P: q.location = V3(q.location) * s; q.scale = tuple(c * s for c in q.scale)
    return P
def column():
    P = []; n = 48
    prof = [(4.4, 0), (4.4, 1.2), (3.9, 1.6), (4.1, 2.2), (3.2, 3), (2.9, 3.6), (2.7, 24), (2.9, 24.6), (3.3, 25), (3.0, 25.6), (3.6, 27.4), (5.2, 30), (5.4, 31)]; o = turned([p for a, b in zip(prof, prof[1:]) for p in ([a] if b[1] - a[1] < 6 else [(a[0] + (b[0] - a[0]) * t / 14, a[1] + (b[1] - a[1]) * t / 14) for t in range(14)])] + [prof[-1]], "bonestone", n)
    for v in o.data.vertices:
        if 3.4 < v.co.z < 24.2: a = atan2(v.co.y, v.co.x); k = 1 - .11 * (abs(sin(a * 6)) < .5); v.co.x *= k; v.co.y *= k
    P.append(o)
    for k in range(4):       # ribs that fan out into the vault
        for q in (-.35, 0, .35): a = k * pi / 2 + pi / 4 + q; P.append(sweep([(cos(a - q * t ** 2) * (2.6 + 29.2 * t ** 1.35), sin(a - q * t ** 2) * (2.6 + 29.2 * t ** 1.35), 24 + 36 * sin(t * pi / 2) ** .9) for t in [i / 16 for i in range(17)]], [.8 + .15 * sin(pi * i / 16) for i in range(17)], "bonestone", 14)); P.append(at(turned([(.1, -1.6), (.9, -.9), (1.5, 0), (1.3, .8), (.3, 1.2)], "brass", 16), (cos(k * pi / 2 + pi / 4) * 31.8, sin(k * pi / 2 + pi / 4) * 31.8, 59.4))) if q == 0 else None
    for k in range(12): a = k * pi / 6; P += moved(skull(1.5, "bone", False), (cos(a) * 2.95, sin(a) * 2.95, 19.6), (0, 0, math.degrees(a) + 90))
    P += [at(turned([(3.0, 0), (3.3, .2), (3.3, .6), (3.0, .8)], "bonestone", 32), (0, 0, z)) for z in (19, 21.9)]
    return [p for p in P if p]
def niche_wall(seed):
    """one bay of wall, 20 wide, 40 tall: coffin niches with skulls, bones, urns and candles"""
    r = random.Random(seed); xs = (-5.6, 0, 5.6) if False else (-5, 5); zs = (2.2, 9.6, 17, 24.4); hole = []; P = []
    for z in zs:
        for x in xs: h = arch(x, 7.6, 5.4, 10); hole.append([(a, b + z) for a, b in h])
    P.append(cutout([(-10.2, 0), (10.2, 0), (10.2, 44), (-10.2, 44)], hole, 3.2, "catawall", .14)); P.append(at(block(20.4, .4, 44, "catadark"), (0, 1.8, 0)))
    for z in zs:
        P.append(at(block(19.6, 1.2, .55, "bonestone"), (0, -1.7, z - .75)))
        for x in xs:
            for i in range(9): t = pi * i / 8; P.append(at(block(1.5, .5, .85, "bonestone"), (x - cos(t) * 4.05, -1.7, z + 1.6 + sin(t) * 4.05 - .4), (0, -90 + 180 * i / 8, 0)))
            k = r.random()
            if k < .45:
                for j in range(4): P += moved(skull(1.5, "bone", False), (x - 2.6 + j * 1.75, -.35 + r.uniform(-.2, .2), z), (0, 0, r.uniform(-22, 22)))
                for j in range(3): P += moved(skull(1.45, "bone", False), (x - 1.8 + j * 1.75, .05, z + 1.5), (0, 0, r.uniform(-20, 20)))
            elif k < .8:
                P += [at(cutout([(-3.2, 0), (3.2, 0), (3.2, 1.5), (2.7, 2.1), (-2.7, 2.1), (-3.2, 1.5)], [], 2, "wood", .1), (x, -.1, z)), *[at(block(.3, 2.15, 2.2, "iron"), (x + q, -.1, z)) for q in (-2, 2)]] + moved(cluster(seed * 7 + int(z), 4, .7, .4, 1.2), (x + r.uniform(-1.5, 1.5), -.4, z + 2.1))
            else: P += [at(turned([(.5, 0), (.9, .9), (1.0, 1.7), (.55, 2.5), (.75, 2.9), (.3, 3.1)], "bonestone", 18), (x + q, -.1, z)) for q in (-1.8, .3)] + moved(cluster(seed * 5 + int(z), 5, .8, .5, 1.6), (x + 2.2, -.5, z))
        for j in range(3): x = r.uniform(-9, 9); P += [sweep([(x, -2.25, z - .2), (x, -2.36, z - 1), (x, -2.2, z - r.uniform(1.6, 3.4))], [.2, .24, .1], "wax", 8)]
        P += moved(cluster(seed * 3 + int(z), 3, .4, .5, 1.4), (r.choice((-9.4, 0, 9.4)), -1.8, z - .2))
    return P
def king():
    P = []; r = random.Random(7); R1 = []
    # robe: a landslide of wax folds, leaning toward the climbers
    rows = []; lean = lambda t: V3((1.2 * sin(t * 3), -9.5 * t ** 1.6, 0))
    for i in range(80):
        t = i / 79; z = 30 * t; w = 15.5 * (1 - t) ** 1.7 + 7.0 + 1.6 * sin(t * pi) ; row = []
        for j in range(170):
            a = 2 * pi * j / 170; f = abs(sin(a * 8 + 1.6 * sin(a * 3) + t * 1.6)) ** .7; k = 1 + (.17 * (1 - t) + .035) * f + .05 * noise.noise(V3((cos(a) * 3, sin(a) * 3, z * .18))); p = lean(t); row.append((p.x + cos(a) * w * k * 1.08, p.y + sin(a) * w * k * .8, z + (.0 if i else -.5)))
        rows.append(row)
    P.append(grid_mesh(rows, "robe", wrap=True))
    for i in range(58):       # wax running down the robe
        a = r.uniform(pi * 1.02, pi * 1.98); t0 = r.uniform(.45, .95); n = 12; t1 = t0 - r.uniform(.2, .55); pts = []
        for q in range(n): t = max(.0, t0 + (t1 - t0) * q / (n - 1)); w = 15.5 * (1 - t) ** 1.7 + 7 + 1.6 * sin(t * pi); f = abs(sin(a * 8 + 1.6 * sin(a * 3) + t * 1.6)) ** .7; k = 1.015 + (.17 * (1 - t) + .035) * f; p = lean(t); pts.append((p.x + cos(a) * w * k * 1.08, p.y + sin(a) * w * k * .8, 30 * t))
        s = r.uniform(.22, .5); P.append(sweep(pts, [s * .15, s * .5] + [s * (.75 + .3 * q / n) for q in range(n - 4)] + [s * 1.5, s * .5], "wax", 12))
    for z0, m_, th in ((.8, "brass", .5), (2.6, "brass", .22)):       # gold hem that follows the folds
        t = z0 / 30; w = 15.5 * (1 - t) ** 1.7 + 7 + 1.6 * sin(t * pi); p = lean(t); pts = []
        for j in range(171): a = 2 * pi * j / 170; f = abs(sin(a * 8 + 1.6 * sin(a * 3) + t * 1.6)) ** .7; k = 1.012 + (.17 * (1 - t) + .035) * f; pts.append((p.x + cos(a) * w * k * 1.08, p.y + sin(a) * w * k * .8, z0))
        P.append(sweep(pts, [th] * 171, m_, 8))
    c = V3((0, -9.5, 30))
    P.append(sculpt([at(turned([(5, 0), (8.6, 1), (8.4, 3), (5.4, 5.2), (2.4, 6.4)], "wax", 40), c + V3((0, 0, -2.2)), (18, 0, 0), (1.35, .86, 1))] + [sweep([c + V3((s * 7, 0, 0)), c + V3((s * 11, .4, .6)), c + V3((s * 12.6, -.4, -2.6))], [3, 3.2, 2.4], "wax", 16) for s in (-1, 1)], .42, 2, .35, 3, 12000))
    for i in range(36): a = r.uniform(1.14 * pi, 1.86 * pi); s = r.uniform(.25, .6); p = c + V3((cos(a) * 11, sin(a) * 6.6 - .2, .5)); P.append(sweep([p, p + V3((cos(a) * .7, sin(a) * .9, -1.5)), p + V3((cos(a) * .6, sin(a) * 1, -r.uniform(3, 8)))], [s, s * .9, s * .5], "wax", 12))
    # chain of office with skull medallion
    P += [at(cutout([(cos(q) * .85, sin(q) * .62) for q in [k * .524 for k in range(12)]], [[(cos(q) * .5, sin(q) * .3) for q in [k * .524 for k in range(12)]]], .3, "brass", .06), c + V3((sin(b) * 8.2, -7.9 + 1.6 * abs(sin(b)), -7.2 * cos(b) + 1.5)), (90 * (k % 2), math.degrees(b), 0)) for k in range(17) for b in [-1.25 + 2.5 * k / 16]]; P += moved(skull(3.4, "brass"), tuple(c + V3((0, -8.6, -9))))
    # neck and head
    P.append(sweep([c + V3((0, -1, 3)), c + V3((0, -3.6, 6.2)), c + V3((0, -5.2, 8))], [2.2, 1.7, 1.9], "bone", 14)); hd = c + V3((0, -7.4, 4.0)); P += moved(skull(9.4, "bone"), tuple(hd), (20, 0, 0))
    P += [at(turned([(.01, -.75), (.8, 0), (.01, .75)], "eyefire", 14), hd + V3((s * 1.9, -7.35, 3.45))) for s in (-1, 1)]
    # crown: ring of brass arms, each holding a big candle
    cr = hd + V3((0, -2.2, 11.6)); P += [at(hoop([(4.5, 0), (4.9, .1), (5.1, .8), (4.9, 1.5), (4.4, 1.6), (4.3, .3)], "brass", 48), cr, (20, 0, 0))]
    for k in range(9):
        a = k * 2 * pi / 9 + pi / 2; d = V3((cos(a), sin(a), 0)); b = cr + d * 4.7 + V3((0, 0, .8 + sin(a) * 1.15)); up = 3.2 + (1.6 if k == 0 else 0) + r.uniform(-.4, .6); P.append(sweep([b, b + d * 1.9 + V3((0, 0, .1)), b + d * 2.5 + V3((0, 0, up * .5)), b + d * 2.1 + V3((0, 0, up))], [.4, .36, .32, .4], "brass", 10)); tp = b + d * 2.1 + V3((0, 0, up)); P.append(at(turned([(.3, 0), (1.3, .3), (1.45, .7), (1.2, .5)], "brass", 20), tp)); P += moved(candle(.85, 4.0 + (2 if k in (4, 5) else r.uniform(-.8, 1)), k + 60), tuple(tp + V3((0, 0, .4))))
    for k in range(14): a = pi + pi * k / 13; p = cr + V3((cos(a) * 5, sin(a) * 5, .2)); s = r.uniform(.25, .5); P.append(sweep([p, p + V3((cos(a) * .3, sin(a) * .35, -1.4)), p + V3((cos(a) * .1, sin(a) * .3, -r.uniform(2, 4.6)))], [s, s * .9, s * .4], "wax", 12))
    # arms
    def hand(w, d, spread, curl, s):
        out = [sculpt([at(block(3.0, 1.2, 3.0, "bone"), w, (0, 0, 0))], .3, 2, .1, 2, 900)]
        for i in range(5):
            th = i == 4; a = (-.55 + .36 * i) * spread if not th else 1.25 * -s; v = (d + V3((a, 0, 0))).normalized(); p = w + V3((a * 2.2, 0, 1.4 if not th else 1.2)) + d * .6
            pts = [p]; 
            for l in ((2.7, 2.1, 1.6) if not th else (2.0, 1.5, 1.1)): v = (v + V3(curl)).normalized(); pts.append(pts[-1] + v * l)
            for u, q in zip(pts, pts[1:]): m = (u + q) / 2; out.append(sweep([u, u.lerp(q, .15), m, u.lerp(q, .85), q], [.5, .55, .34, .5, .42], "bone", 9))
        return out
    wr = V3((17.5, -19, 28)); P += sleeve(c + V3((11.4, -.4, -1.3)), c + V3((15.6, -3.6, -4.5)), wr, 3.0, 4.0, 1) + [sweep([c + V3((14, -3, -4)), wr + V3((0, -1.4, -.3))], [.9, .75], "bone", 10)] + hand(wr + V3((0, -2, -1.6)), V3((0, -.6, .9)).normalized(), .7, (0, .9, -.35), 1)
    wl = V3((-19, -22, 12)); P += sleeve(c + V3((-11.4, -.4, -1.3)), c + V3((-16.5, -5, -8)), wl + V3((0, 1.5, 2.5)), 3.0, 4.6, 2) + [sweep([c + V3((-15.5, -4, -8)), wl], [.9, .8], "bone", 10)] + hand(wl + V3((0, -.6, -2.4)), V3((0, -.85, -.35)).normalized(), 1.3, (0, -.1, -.42), -1)
    # the snuffer: a pole with a bell cone on a curled hook
    P += [sweep([(17.5, -21.6, 1), (17.5, -21.8, 20), (17.2, -22.4, 47)], [.55, .55, .5], "brass", 12), sweep([(17.2, -22.4, 47), (16.4, -23.4, 51), (12.6, -25, 52.6), (9.6, -26, 50)], [.5, .48, .42, .34], "brass", 10), at(turned([(.2, 5.6), (.8, 5.2), (1.5, 3.4), (2.6, 1.0), (3.2, 0), (3.0, 0), (1.3, 3.2)], "iron", 32), (9.4, -26.2, 43.8), (0, 8, 0))] + [at(turned([(.6, 0), (1.0, .3), (.6, .7)], "brass", 16), (17.5, -21.7, z)) for z in (6, 14, 34, 41)]
    return P
def sleeve(a, b, c, r0, r1, seed):
    """heavy cloth arm: deep folds that spiral, a gold cuff"""
    rows = []; N = 54; K_ = 64; a, b, c = map(V3, (a, b, c)); P0 = [a * (1 - t) ** 2 + (b * 2 - (a + c) / 2) * 2 * t * (1 - t) + c * t * t for t in [i / N for i in range(N + 1)]]
    for i, p in enumerate(P0):
        t = i / N; T = (P0[min(N, i + 1)] - P0[max(0, i - 1)]).normalized(); x = T.cross(V3((.2, 1, .1))).normalized(); y = T.cross(x); w = r0 + (r1 - r0) * t ** 1.4
        rows.append([p + (x * cos(q) + y * sin(q)) * w * (1 + (.05 + .09 * t) * abs(sin(q * 5 + t * 4)) + .05 * sin(t * 34 + 2 * sin(q)) * (1 - t) - (.12 if sin(q) > 0 else 0) * 0) for q in [2 * pi * j / K_ for j in range(K_)]])
    e = [V3(p) for p in rows[-1]]; m = sum(e, V3()) / len(e); inner = [[m + (q - m) * .96 for q in e], [m + (q - m) * .7 - (P0[-1] - P0[-4]).normalized() * 2.5 for q in e]]
    return [grid_mesh(rows, "robe", wrap=True), grid_mesh(inner, "catadark", wrap=True), sweep(e + e[:2], [.34] * (K_ + 2), "brass", 8), sweep([m + (q - m) * 1.02 for q in map(V3, rows[-6])] + [V3(rows[-6][0]), V3(rows[-6][1])], [.17] * (K_ + 2), "brass", 7)]
def chandelier():
    P = []
    for k, (R, z) in enumerate(((6, 0), (3.6, 3))):
        P.append(at(hoop([(R - .4, 0), (R, .05), (R, .6), (R - .4, .6)], "iron", 40), (0, 0, z)))
        for i in range(12 - 4 * k): a = i * 2 * pi / (12 - 4 * k); P += moved(candle(.3, 1.6, i + 9 * k), (cos(a) * R, sin(a) * R, z + .5)); 
        P += [sweep([(cos(i * pi / 2) * R, sin(i * pi / 2) * R, z + .3), (0, 0, z + 9)], [.13, .13], "iron", 6) for i in range(4)]
    return P + [sweep([(0, 0, 9), (0, 0, 46)], [.2, .2], "iron", 6)]
def build():
    K.AIR.update(sun=(60, 10), spots=[(0, -10, 60)], near="#1E1838", far="#3A2438", mist="#5A3A44", mist_z=-30, mist_max=.2, start=70, d=170, cool="#5A5AA0")
    sky = K.materials(dict(rock=["#2A2540", "#4A425C", "#6E6276", "#A39182"], sky=["#07060F", "#0E0B1C", "#1A132A", "#2A2036", "#0A0814"]), sky_w=1024, sky_seed=2)
    K.sky_light(sky, turn=0, fill="#4A4488", sun_hex="#8A80D8", power=.0, amount=.42); common_mats(); party("ruby moss navy sand")
    paint("wax", ["#C98A58", "#E9BE86", "#F8DFB0", "#FFF4D6"], "rock", .16, seed=3, amount=.2, edge=.8, glow=.13, fine=.35, shade="#A8707A"); paint("bonestone", ["#5A5068", "#857A84", "#AFA398", "#D8CBB0"], "rock", .13, seed=4, amount=.2, edge=.9); paint("catawall", ["#3A3350", "#5A5068", "#7C6F7C", "#A39488"], "brick", .055, 1024, 5, amount=0, edge=.7, rows=8, per=4, gap=.05); K.flat("catadark", "#1A1426")
    paint("bone", ["#8E7A72", "#C4AE92", "#E8D8B2", "#FFF6DC"], "rock", .22, seed=7, amount=0, edge=1, fine=.8); K.flat("tooth", "#F4E8C6"); K.flat("void", "#0A0610"); K.flat("eyefire", "#FFB03A", 5)
    paint("robe", ["#3E1530", "#5E1D36", "#7C2A3C", "#9A4048"], "bark", .05, 1024, 8, amount=.2, edge=1, shade="#4A3A80"); paint("fl1", ["#3E3852", "#5C5468", "#7E737E", "#A2958E"], "rock", .13, 512, 9, amount=0, edge=1); paint("fl2", ["#4A3A4C", "#6C5862", "#90797A", "#B49C8C"], "rock", .13, 512, 10, amount=0, edge=1); paint("fl3", ["#332E48", "#4C455C", "#69606E", "#8C8080"], "rock", .13, 512, 11, amount=0, edge=1); paint("runner", ["#4A1220", "#7A1E2A", "#A8323A", "#D0604A"], "grass", .2, 512, 12, amount=0); K.flat("wayout", "#FFD08A", 1.2)
    add("floor", slabs(2 * HW + 4, Y1 - Y0, 4.2, ["fl1", "fl2", "fl3"], 5, .2, .4) + [at(block(2 * HW + 6, Y1 - Y0, .2, "catadark"), (0, 0, 0))], 0, (Y0 + Y1) / 2, 1)
    add("shell", [at(block(1, 160, 60, "catadark"), (s * (HW + 3), -8, 40)) for s in (-1, 1)] + [at(block(90, 1, 60, "catadark"), (0, Y1 + 3, 40)), at(block(90, 170, 1, "catadark"), (0, -8, 82))])
    # inlaid brass sun-rays that point at the king
    add("inlay", [at(block(.35, 66, .1, "brass"), (s * 7.2, -26, .42)) for s in (-1, 1)] + [at(hoop([(q, 0), (q + .35, 0), (q + .35, .1), (q, .1)], "brass", 64), (0, -8, .42)) for q in (9.5, 13)] + [at(block(.3, 3.2, .1, "brass"), (cos(a) * 11.4, -8 + sin(a) * 11.4, .42), (0, 0, math.degrees(a) + 90)) for a in [k * pi / 8 for k in range(16)]])
    for i in range(3): piece(f"bay{i}", niche_wall(i + 1))
    for i in range(7): y = -68 + 20.4 * i; put(f"bay{i % 3}", -HW - 1, y, 2, z=0, yaw=90); put(f"bay{(i + 1) % 3}", HW + 1, y, 2, z=0, yaw=-90)
    for i, x in enumerate((-20.6, 20.6)): put(f"bay{i}", x, Y1, 2, z=0)
    add("backwall", [cutout([(-10.4, 0), (10.4, 0), (10.4, 60), (-10.4, 60)], [arch(0, 12, 22, 14)], 3.2, "catawall", .15), at(block(66, .5, 60, "catadark"), (0, 2.4, 20))], 0, Y1); add("door", [at(cutout(arch(0, 12, 22, 14), [], .3, "wayout", .02), (0, .6, 0))], 0, Y1)
    piece("col", column())
    for i in range(6):
        for s in (-1, 1): put("col", s * 22.5, -58 + 21 * i, 2, z=.3)
    add("king", king(), 0, 38, 5, z=.3)
    for i in range(5): piece(f"cl{i}", cluster(i + 3, 10 + i, 1.8 + .35 * i, .6, 2.6 + .5 * i))
    r = random.Random(5)
    for i in range(6):
        for s in (-1, 1):
            for k in range(3): a = r.uniform(0, 6.28); put(f"cl{(i + k) % 5}", s * 22.5 + cos(a) * 6, -58 + 21 * i + sin(a) * 6, 2, z=.35, yaw=i * 40, scale=r.uniform(.8, 1.3))
    for i in range(26): a = r.uniform(pi * .95, 2.05 * pi); put(f"cl{i % 5}", cos(a) * r.uniform(17, 24), 36 + sin(a) * r.uniform(13, 18), 2, z=.35, yaw=i * 50, scale=r.uniform(.8, 1.5))
    def waxpool(s):
        o = [grid_mesh([[(cos(a) * s * q * (1 + .13 * sin(a * 3 + s) + .06 * sin(a * 8)), sin(a) * s * .7 * q * (1 + .13 * sin(a * 3 + s) + .06 * sin(a * 8)), .22 * (1 - q ** 5)) for a in [6.2832 * j / 70 for j in range(70)]] for q in (.02, .5, .85, .96, 1)], "waxhot", wrap=True)]; return o
    K.solid("waxhot", K.image("p_wh", tex.ramp(np.clip(tex.fbm(256, 4, 3, 4) * 1.3 - .15, 0, 1), ["#E88A2A", "#FFC05A", "#FFE6A0", "#FFFBE0"])), .1, amount=0, edge=.6, glow=.35, fine=.15)
    add("wp1", waxpool(8), -12, 4, z=.42); add("wp2", waxpool(6.4), 13, -14, z=.42)
    P = []
    for i in range(13): a = i * .5; P += moved(skull(1.2, "bone", i % 3 == 0), (r.uniform(-2.2, 2.2), r.uniform(-1.8, 1.8), max(0, .9 - .5 * hypot(0, 0)) * (i % 2)), (r.uniform(-20, 20), r.uniform(-25, 25), r.uniform(0, 360)))
    piece("skulls", P); [put("skulls", x, y, 2, z=.4, yaw=a, scale=s) for x, y, a, s in ((-17, -34, 0, 1.3), (18, -2, 90, 1.4), (-18, 14, 200, 1.5), (19, 24, 40, 1.5), (-29, -20, 10, 1.6), (29, -40, 70, 1.4))]
    piece("chand", chandelier()); [put("chand", x, y, 2, z=z) for x, y, z in ((-11, -26, 33), (12, -4, 35), (-12, 14, 40), (10, -46, 36))]
    for n, x, y, a in (("ruby", -6, -27, 176), ("navy", 1, -31, 182), ("sand", 8, -29, 170), ("moss", -13, -22, 200)): put("c_" + n, x, y, 2, z=.42, yaw=a)
    def air():
        e = VIEWS["wide"]["eye"]; lamps([((0, 22, 58), 26000, 5, "#FFB45E"), ((-16, 8, 14), 7000, 5, "#FF9A48"), ((16, 8, 14), 7000, 5, "#FF9A48"), ((0, -8, 34), 13000, 8, "#FFC27A"), ((-24, -40, 7), 1900, 3, "#FFA04E"), ((24, -40, 7), 1900, 3, "#FFA04E"), ((-24, -4, 7), 3000, 3, "#FFA04E"), ((24, 0, 7), 3000, 3, "#FFA04E"), ((0, 56, 16), 9000, 5, "#7A6AF0"), ((-28, 40, 34), 9000, 8, "#6A60E8"), ((28, 40, 34), 9000, 8, "#6A60E8"), ((0, -62, 26), 6000, 9, "#A8A0F0")])
        motes(300, ((-28, 28), (-50, 40), (2, 46)), "ember", .03, .08, e)
        for x, y, z, w, h in ((0, 54, 10, 70, 26), (0, 30, 5, 60, 10)): sheet("mist", w, h, (x, y, z), e)
    return VIEWS, air, dict(shadow="#2A2080", lift=.10, sat=1.12, contrast=1.15, tint=(1.02, .99, 1.02), bloom=.45)
if __name__ == "__main__": run("boss", build)
