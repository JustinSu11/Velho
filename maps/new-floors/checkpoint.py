"""Checkpoint: Lastlight Cloister (Overgrown Ruins). One small roofless courtyard at sunset, after the noise of a boss.
A broken aqueduct crosses the back; blue light pours from the break like water into a basin: that is the gate home.
The warm arch beside it keeps climbing. A campfire, bedrolls, ivy, a still pool that doubles the sky."""
from common import *
VIEWS = dict(wide=dict(eye=(-15, -46, 13.5), look=(2, 12, 11), lens=23), close=dict(eye=(-19, -13, 6), look=(-6.5, 13, 8.5), lens=24), gate=dict(eye=(9, -6, 5), look=(-1, 24, 12), lens=24))
W = 27; AY = 27      # courtyard half width, aqueduct line

def blocks(w, h, d, m, seed, row=1.7, jag=0, col=(2.2, 4.2)):
    """a wall of separate dressed stones, top row broken when jag > 0"""
    r = random.Random(seed); P = []; z = 0; k = 0
    while z < h - .1:
        x = -w / 2; hh = min(row * r.uniform(.85, 1.15), h - z)
        while x < w / 2 - .1:
            a = min(r.uniform(*col), w / 2 - x); top = h - jag * (.5 + .5 * noise.noise(V3((x * .16, seed, 0))) * 2)
            if z < top: P.append(((x + a / 2, r.uniform(-.09, .09), z), (a - .1, d + r.uniform(-.14, .14), hh - .08), r.gauss(0, .5)))
            x += a
        z += hh; k += 1
    return [bev(p, s, m, t, seed + i) for i, (p, s, t) in enumerate(P)]
def bev(p, s, m, t=0, seed=0, e=.16):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); r = random.Random(seed)
    for v in bm.verts: v.co = (v.co.x * s[0] + r.uniform(-.05, .05), v.co.y * s[1], v.co.z * s[2] + r.uniform(-.04, .04))
    bmesh.ops.bevel(bm, geom=bm.edges[:], offset=min(e, min(s) * .3), segments=2, affect="EDGES", profile=.6); return at(obj(bm, m, False), (p[0], p[1], p[2] + s[2] / 2), (0, t, r.gauss(0, .5)))
def pier(h, seed, w=6, d=6.4):
    return blocks(w, h, d, "sunstone", seed) + [bev((0, 0, h * q), (w + 1.2, d + 1.2, .9), "sunstone", 0, 3) for q in (.0, .62)] + [bev((0, 0, h - .2), (w + 1.4, d + 1.4, 1.1), "sunstone", 0, 4)]
def vault(R, d, a0=0, a1=180, m="sunstone", n=17, th=2.1):
    return [o for k in range(n) for a in [180 * (k + .5) / n] if a0 <= a <= a1 for q in (-1, 1) for o in [at(bev((0, 0, 0), (th, d / 2 - .08, 2 * (R + th / 2) * sin(pi / n / 2) * 2 * .5 * 1.02 + .0), m, 0, k + q), (-cos(D2R(a)) * (R + th / 2), q * d / 4, sin(D2R(a)) * (R + th / 2)), (0, a, 0))]]
def aqueduct():
    """five bays. The middle one has fallen: its channel ends in the air"""
    P = []; H = 19; R = 6.2; bay = 2 * R + 6
    for i in range(-3, 4):
        x = (i + .5) * bay if i < 0 else (i - .5) * bay
        if i == 0: continue
        P += moved(pier(H, i + 9), (x, 0, 0))
    for i in (-2, -1, 1, 2):
        c = i * bay; P += moved(vault(R, 6.2), (c, 0, H + .8)); z = H + .8
        for s in (-1, 1):       # stones between arch and channel
            for k in range(5):
                zz = k * 1.75; x0 = math.sqrt(max(0, (R + 2.1) ** 2 - zz ** 2)) if zz < R + 2.1 else 0; ln = bay / 2 - x0
                if ln > .4: P.append(bev((c + s * (x0 + ln / 2), 0, z + zz), (ln - .08, 6, 1.68), "sunstone", 0, k + i))
        P += [bev((c + s * bay / 4, 0, z + 8.6), (bay / 2 - .1, 7.4, 1.0), "sunstone", 0, i) for s in (-1, 1)] + [bev((c + (q - 2) * bay / 5, y, z + 9.5), (bay / 5 - .1, 1.2, 2.3 + .2 * ((q * 7 + i) % 3)), "sunstone", 0, q) for q in range(5) for y in (-3.1, 3.1)]
    # broken lips on both sides of the gap, and the light still running in the channel
    P += moved(vault(R, 6.2, 0, 52), (0, 0, H + .8)) + moved(vault(R, 6.2, 141, 180), (0, 0, H + .8))
    for s, l in ((-1, 5.2), (1, 3.4)): P += [bev((s * (bay / 2 - l * .5), 0, H + 9.4), (l, 7.2, 1.0), "sunstone", 0, 2), bev((s * (bay / 2 - 1.2), 0, H + 5.8), (2.4, 6, 3.5), "sunstone", 0, 5), bev((s * (bay / 2 - 1.6), 0, H + 3), (2.6, 5.9, 2.8), "sunstone", 0, 6)] + [bev((s * (bay / 2 - l * .5 + (q - .5) * l / 2), y, H + 10.3), (l / 2 - .1, 1.2, 2.0), "sunstone", 0, q) for q in (0, 1) for y in (-3.1, 3.1)]
    P.append(at(block(2.6 * bay, 5, .3, "bluewater"), (-1.8 * bay, 0, H + 11.4)))
    return P
def bluefall():
    """the gate: a sheet of light falling from the broken channel"""
    P = []; x0 = -4.2
    for layer, (y, w, m) in enumerate(((-.2, 5.4, "bluefall"), (.7, 4.6, "bluefallb"))):
        rows = []
        for i in range(60):
            t = i / 59; z = 31 - 28.2 * t; out_ = 3.2 * (1 - (1 - min(1, t * 3)) ** 2); row = []
            for j in range(40): u = j / 39 - .5; row.append((x0 + out_ + u * w * (1 + .25 * t) , y + .28 * sin(u * 31 + layer) + .22 * sin(u * 13 + t * 3), z))
            rows.append(row)
        P.append(grid_mesh(rows, m))
    r = random.Random(2)
    for i in range(24): u = r.uniform(-.5, .5) * 6; P.append(sweep([(x0 + 3.2 + u, -.6 + r.uniform(-.5, .3), r.uniform(18, 29)), (x0 + 3.3 + u * 1.1, -.8, r.uniform(9, 14)), (x0 + 3.3 + u * 1.15, -.9, 2.8)], [.05, .13, .16], "bluecore", 6))
    return P
def basin():
    P = [at(bev((0, 0, 0), (2.5, 1.6, 2.6), "sunstone", 0, k), (cos(a) * 7.4, sin(a) * 7.4 * .8, 1.3 + .0), (0, 0, math.degrees(atan2(sin(a) * .8, cos(a))) + 90)) for k in range(18) for a in [k * 2 * pi / 18]]
    P += [at(bev((0, 0, 0), (3.1, 2.3, .6), "sunstone", 0, k), (cos(a) * 7.5, sin(a) * 7.5 * .8, 2.75), (0, 0, math.degrees(atan2(sin(a) * .8, cos(a))) + 90)) for k in range(18) for a in [k * 2 * pi / 18]]
    P.append(at(turned([(6.9, 0), (6.9, .1)], "bluewater", 50), (0, 0, 2.1), (0, 0, 0), (1, .8, 1))); return P
def cloister_col(h, seed, broken=False):
    P = [bev((0, 0, 0), (3.0, 3.0, .8), "palestone", 0, seed), at(turned([(1.35, 0), (1.45, .25), (1.2, .5), (1.28, .8), (1.02, 1.0)], "palestone", 28), (0, 0, .8))]; z = 1.8; r = random.Random(seed); k = 0
    while z < h:
        d = min(2.6, h - z); o = turned([(.98, 0), (1.03, .06), (1.0, d * .5), (1.02, d - .08), (.97, d)], "palestone", 36)
        for v in o.data.vertices: a = atan2(v.co.y, v.co.x); q = 1 - .07 * abs(sin(a * 7)) ** 3 * -1 - .07; v.co.x *= q; v.co.y *= q
        if broken and z + d >= h - .01:
            for v in o.data.vertices: v.co.z += (.9 * noise.noise(V3((v.co.x * 1.2, v.co.y * 1.2, seed))) + v.co.x * .5) * (v.co.z > d * .5)
        P.append(at(o, (r.uniform(-.06, .06), r.uniform(-.06, .06), z), (0, 0, r.uniform(0, 60)))); z += d; k += 1
    if not broken:
        P += [at(turned([(1.0, 0), (1.15, .15), (1.0, .3), (1.25, 1.1), (1.75, 1.8), (1.8, 2.0)], "palestone", 28), (0, 0, h))] + [at(pt, (cos(a) * 1.15, sin(a) * 1.15, h + .5), (0, 0, math.degrees(a) + 90)) for a in [q * pi / 4 for q in range(8)] for pt in [cutout([(-.32, 0), (.32, 0), (.4, .8), (0, 1.35), (-.4, .8)], [], .22, "palestone", .06)]] + [bev((0, 0, h + 2), (3.7, 3.7, .55), "palestone", 0, seed)]
    return P
def ivy(w, h, seed, d=.5):
    """leaf-by-leaf curtain that thins toward the bottom"""
    r = random.Random(seed); it = []
    for i in range(int(w * h * 3.4)):
        x = r.uniform(-w / 2, w / 2); L = h * (.35 + .65 * abs(noise.noise(V3((x * .5, seed, 0))) * 2) ** .8); z = h - r.random() ** 1.2 * L; s = r.uniform(.3, .58); a = r.uniform(-.6, .6); n = V3((r.gauss(0, .35), -1, r.gauss(.35, .3))).normalized(); x_ = n.cross(V3((sin(a), 0, cos(a)))).normalized(); it.append((V3((x, -r.uniform(0, d) - .1, z)), x_ * s, n.cross(x_) * -s, n, max(0, min(1, .35 + .5 * z / h + r.gauss(0, .15)))))
    return [card_mesh(it, "ivy")]
def campfire():
    P = [at(stone(1.2, .9, .8, "rock", k, 2, 200), (cos(a) * 1.9, sin(a) * 1.9, 0), (0, 0, k * 40)) for k in range(10) for a in [k * pi / 5]] + [sweep([(cos(a) * 1.5, sin(a) * 1.5, .15), (cos(a) * .1, sin(a) * .1, 1.5)], [.24, .17], "wood", 9) for a in [k * 1.257 for k in range(5)]]
    P += [moved(flame(h, k), (x, y, .3))[0:2][q] for q in (0, 1) for k, (h, x, y) in enumerate(((2.6, 0, 0), (1.8, .5, -.3), (1.6, -.5, .1)))] if False else [o for k, (h, x, y) in enumerate(((2.8, 0, 0), (1.9, .55, -.3), (1.7, -.5, .1))) for o in moved(flame(h, k), (x, y, .35))]
    P += [sweep([(-2.3, 0, 0), (-1.9, 0, 3.6)], [.1, .08], "wood", 7), sweep([(2.3, 0, 0), (1.9, 0, 3.6)], [.1, .08], "wood", 7), sweep([(-2.4, 0, 3.55), (2.4, 0, 3.55)], [.08, .08], "iron", 7), sweep([(0, 0, 3.5), (0, 0, 3.1)], [.04, .04], "iron", 5), at(turned([(.1, 0), (.5, .1), (.62, .45), (.52, .8), (.56, .86), (.46, .84)], "iron", 20), (0, 0, 2.3))]; return P
def bedroll(m):
    pad_ = grid_mesh([[(x, y, .32 * (1 - abs(x / 1.35) ** 6) * (1 - abs(y / 3) ** 10) + .04 * sin(y * 5 + x * 2)) for x in [-1.35 + 2.7 * j / 16 for j in range(17)]] for y in [-3 + 6 * i / 34 for i in range(35)]], m); roll = at(turned([(.05, 0), (.5, .02), (.52, .1), (.52, 2.3), (.5, 2.38), (.05, 2.4)], "sailC2", 20), (-1.2, 2.6, .55), (0, 90, 0)); return [pad_, roll] + [at(hoop([(.53, 0), (.57, 0), (.57, .16), (.53, .16)], "leather", 20), (x, 2.6, .55), (0, 90, 0)) for x in (-.8, .7)] + [at(sculpt([block(1.5, 1.0, 1.7, "leather"), at(block(1.0, .5, .8, "leather"), (0, -.6, .2))], .1, 4, .05, 1, 900), (2.3, 2.3, 0))]
def build():
    K.AIR.update(sun=(13, 158), spots=[(0, 0, 60)], near="#C98AA8", far="#FFC79A", mist="#FFD2AE", mist_z=-6, mist_max=.5, start=70, d=330, cool="#8E7FD0")
    sky = K.materials(dict(rock=["#5A4C6C", "#86708A", "#B4938E", "#E2BC98"], grass=["#3E5A4A", "#6E8148", "#A79F4E", "#E3C468"], blades=["#3E6650", "#7F9150", "#E8C86A"], leaf=["#2F5450", "#6C8446", "#E6BE5A"], leaf2=["#7A3A4C", "#D06A4A", "#FFC070"], bark=["#35263A", "#5E4148", "#8A6252", "#C0946A"], sky=["#4E5FB8", "#B98AC4", "#FFB07E", "#FFE9C4", "#C886A4"], water=["#4A5A9C", "#E79A8C"], core="#33463E", flower=["#B84A74", "#F58A86", "#FFE0B4"]), sky_seed=14)
    K.sky_light(sky, turn=150, fill="#9A8AE0", sun_hex="#FFB070", power=5.0, amount=.85); common_mats(); party("ruby moss navy sand")
    B = bpy.data.images; paint("sunstone", ["#75607A", "#A88884", "#D6AE8E", "#F8DAA8"], "rock", .12, seed=3, amount=.1, edge=1, top=B["t_grass"], topscale=.09, moss=(.8, 1.05)); paint("palestone", ["#8C7A92", "#BCA3A0", "#E2C8AE", "#FCE9C6"], "rock", .15, seed=4, amount=.3, edge=1, shade="#8A7AB0")
    for n, c in dict(cfA=["#77667C", "#A08A8A", "#C8AC98", "#EACFAA"], cfB=["#6A5C7A", "#907C88", "#B49A90", "#D8BA9C"], cfC=["#867082", "#B2948A", "#D4B294", "#F2D2A6"]).items(): paint(n, c, "rock", .17, 256, ord(n[-1]), amount=0, edge=1, top=B["t_grass"], topscale=.1, moss=(1.02, 1.3))
    K.leafy("ivy", B["t_leaf"], "#26504A", "#5E8444", "#D8C860"); K.solid("wayout", K.image("p_wo", tex.ramp(np.clip(tex.fbm(256, 4, 5, 4) * 1.4 - .2, 0, 1), ["#F7A048", "#FFBE66", "#FFDC92", "#FFF6D8"])), .12, amount=.5, edge=0, glow=.8, fine=0, shade="#E8743A"); K.flat("bluecore", "#BFEFFF", 1.3)
    a = tex.fbm(256, 5, 4, 4); K.solid("bluewater", K.image("p_bw", tex.ramp(np.clip(a * 1.4 - .1, 0, 1), ["#0E58E0", "#2AA0FF", "#7CD8FF", "#F0FDFF"])), .16, amount=0, edge=0, glow=.8, fine=0)
    st = tex.fbm(512, 5, 4, 3)[:1].repeat(512, 0) * .6 + tex.fbm(512, 22, 9, 2)[:1].repeat(512, 0) * .4; st = np.clip((st + .12 * (tex.fbm(512, 6, 3, 4) - .5) - .3) * 2.2, 0, 1)
    for n, sd, gl in (("bluefall", 0, .75), ("bluefallb", 1, .5)): K.solid(n, K.image("p_" + n, tex.ramp(np.roll(st, sd * 90, 1), ["#0A48D8", "#1C86F8", "#5CC8FF", "#E8FBFF"])), .085, amount=0, edge=0, glow=gl, fine=0)
    for n, h in dict(rollR="#B5483E", rollB="#466FA8", sailC2="#EADBB8").items(): paint(n, [tone(h, .75), h, tone(h, 1.1), tone(h, 1.2)], "brick", .2, 256, 4, rows=8, per=8, gap=.03, amount=0, fine=.3)
    pool = lambda x, y: abs(x - 5.5) < 10.5 and -23 < y < 2.5
    cy = lambda x, y: (S(30, 60, hypot(x, y - 4)) * -34 - 1.2 + noise.noise(V3((x, y, 0)) * .06) * 1.6 * S(24, 40, hypot(x, y))) if True else 0
    land(300, 2.4, lambda x, y: -1.7 if pool(x, y) or (abs(x) < W + 2 and -34 < y < AY + 6) else cy(x, y), "ground")
    add("pave", slabs(2 * W, 60, 2.6, ["cfA", "cfB", "cfC"], 4, .2, .5, lambda x, y: not pool(x, y - 2)) + [at(block(2 * W, 60, .1, "cfB"), (0, 0, -1.6))], 0, -2, 1, z=0)
    E = [bev((-5.8 + q * 2.35 + .8, y, -.9), (2.25, 1.3, 1.75), "palestone", 0, q) for q in range(10) for y in (-23.6, 3.1)] + [at(bev((0, 0, 0), (2.25, 1.3, 1.75), "palestone", 0, q), (x, -22 + q * 2.4, 0), (0, 0, 90)) for q in range(11) for x in (-5.6, 16.6)]; add("edge", E, z=0)
    bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=2, y_segments=2, size=1); [setattr(v, "co", V3((5.5 + v.co.x * 10.6, -10.2 + v.co.y * 13, .15))) for v in bm.verts]; o = obj(bm, "mirror"); g = K.G(K.tree_of(bpy.data.materials["mirror"])); rip = g.n("Bump", i={0: .035, 1: .4, "Height": g.n("TexNoise", 0, i={0: g.n("NewGeometry", 0), 2: .9, 3: 3})}); K.out(g, g.n("MixShader", i={0: .8, 1: g.n("BsdfDiffuse", i={0: K.lin("#6A5AA0")}), 2: g.n("BsdfGlossy", i={0: K.lin("#FFE6E0"), 1: .03, 2: rip})})); add("mirror", [o])
    add("aqueduct", aqueduct(), 0, AY, 2, z=0); add("fall", bluefall(), 0, AY - 1.6, 5, z=0); add("basin", basin(), -1, AY - 6.4 + 3, 2, z=.3)
    # the way on: a warm arch in the right-hand bay
    add("arch", moved(blocks(4.4, 13, 3.4, "palestone", 5, 1.5, 0, (1.6, 2.6)), (-6.2, 0, 0)) + moved(blocks(4.4, 13, 3.4, "palestone", 6, 1.5, 0, (1.6, 2.6)), (6.2, 0, 0)) + moved(vault(4.0, 3.4, m="palestone", n=13, th=1.7), (0, 0, 9)) + [at(cutout(arch(0, 8.2, 13, 14), [], .3, "wayout", .02), (0, .6, 0))] + [bev((0, -2.2 - k * 1.2, 0), (9.6 + k, 1.4, 1.5 - .5 * k), "palestone", 0, k) for k in range(3)] + [at(turned([(.6, 0), (.9, .4), (.35, .8), (.3, 3), (.9, 3.6), (1, 4)], "palestone", 18), (s * 9.4, -2.6, 0)) for s in (-1, 1)] + [o for s in (-1, 1) for o in moved(flame(1.9, s + 2), (s * 9.4, -2.6, 4))], 18.4, AY - 5, 2, z=.4)
    for i in range(3): piece(f"colA{i}", cloister_col((13, 13, 13)[i], i)); piece(f"colB{i}", cloister_col((8.6, 5, 10.5)[i], i + 5, True))
    lay = [(-W + 2.5, -22, "colB0"), (-W + 2.5, -13, "colA0"), (-W + 2.5, -4, "colA1"), (-W + 2.5, 5, "colA2"), (-W + 2.5, 14, "colB2"), (W - 2.5, -22, "colB1"), (W - 2.5, -13, "colB2"), (W - 2.5, -4, "colA0"), (W - 2.5, 5, "colA1"), (W - 2.5, 13.5, "colB0")]
    for x, y, n in lay: put(n, x, y, 2, z=.4, yaw=(x + y) * 7)
    for x, ys in ((-W + 2.5, (-8.5, .5)), (W - 2.5, (.5,))):
        for y in ys: add(f"rib{x}{y}", vault(3.4, 2.6, m="palestone", n=11, th=1.2) + [bev((0, 0, 4.5), (9, 2.8, 1), "palestone", 0, 2)], x, y, 2, z=15.8, yaw=90)
    for i in range(4): piece(f"ivy{i}", ivy((6, 9, 4, 7)[i], (12, 9, 14, 6)[i], i))
    for i, x, y, z, a in ((0, -13.5, AY - 3.7, 20, 0), (1, -24, AY - 3.7, 21, 0), (3, 13, AY - 3.7, 24, 0), (1, 24, AY - 3.7, 21, 0), (2, -9.2, AY - 3.5, 6, 0), (2, -W + 1.1, -4, 3.5, 60), (0, -W + 3.8, 1, 9, 90), (2, W - 3.8, -4, 3, -90), (3, W - 4, 1, 11, -90), (0, 9.2, AY - 3.5, 8, 0)): put(f"ivy{i}", x, y, 2, z=z, yaw=a)
    add("fire", campfire(), -15.5, 1, z=.5); piece("bedR", bedroll("rollR")); piece("bedB", bedroll("rollB")); put("bedR", -20, -4, 2, z=.52, yaw=-30); put("bedB", -10.6, 7.6, 2, z=.52, yaw=130)
    add("bench", [bev((0, 0, 1.4), (6, 2, .6), "palestone"), bev((-2, 0, 0), (1, 1.6, 1.4), "palestone"), bev((2, 0, 0), (1, 1.6, 1.4), "palestone")], -20.6, 5, z=.5, yaw=70)
    for n, x, y, a in (("ruby", -12.4, -2.2, 235), ("sand", -18.8, 2.6, 80), ("navy", -4.2, 14, 185), ("moss", 13.4, 9.5, 150)): put("c_" + n, x, y, 2, z=.55, yaw=a)
    r = random.Random(6)
    for i in range(5): piece(f"rub{i}", [bev((0, 0, 0), (r.uniform(1.4, 3), r.uniform(1.2, 2), r.uniform(1, 1.8)), "sunstone", r.uniform(-9, 9), i)])
    for i in range(40): x = r.gauss(0, 9) if i < 18 else r.choice((-1, 1)) * r.uniform(17, 26); y = AY - r.uniform(-6, 5) if i < 18 else r.uniform(-25, 18); (abs(x + 1) < 9 and y < AY + 1 and i < 18) or (hypot(x + 15.5, y - 1) < 9) or put(f"rub{i % 5}", x, y, 2, z=.45, yaw=i * 60, scale=r.uniform(.5, 1.1))
    piece("tuft", tuft(1.5, 2)); piece("flo", flowers(3)); piece("bu", bush(5)); piece("autumn", tree(27, 25, 18, "leaf2", 6, 110, .5), foot=.1); put("autumn", -37, 14, 2, z=-6, scale=1.0); put("autumn", 40, 4, 2, z=-7, yaw=130, scale=.9)
    for i in range(420):
        x, y = r.uniform(-W, W), r.uniform(-30, AY + 3); edge = max(abs(x) / W, 0); 
        if pool(x, y) or hypot(x + 15.5, y - 1) < 5: continue
        if r.random() < edge ** 3 * 1.2 or y > AY - 6 or r.random() < .07: put("tuft" if i % 6 else "flo", x, y, 2, z=.4, yaw=i * 40, scale=r.uniform(.4, 1.0) * (1 if i % 6 else .6))
    for i in range(16): s = -1 if i % 2 else 1; put("bu", s * (W + r.uniform(1, 5)), -28 + i * 3.6, 2, z=-1, yaw=i * 70, scale=r.uniform(.6, 1.1))
    for i in range(3): piece(f"isle{i}", [peak(40, 60 + 30 * i, "peak", i + 2)])
    for i, (x, y, s) in enumerate(((-210, 420, 1.1), (-90, 560, .9), (120, 640, 1.3), (300, 470, 1.0), (-360, 380, 1.4), (30, 760, 1.6))): put(f"isle{i % 3}", x, y, 2, z=-60, yaw=i * 70, scale=s)
    bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=2, y_segments=2, size=1500); s_ = obj(bm, "sea"); g = K.G(K.tree_of(bpy.data.materials["sea"])); K.out(g, K.air(g, g.n("MixShader", i={0: .7, 1: g.n("BsdfDiffuse", i={0: K.lin("#7A6AB0")}), 2: g.n("BsdfGlossy", i={0: K.lin("#FFD8C8"), 1: .25, 2: g.n("Bump", i={0: .25, 1: 2, "Height": g.n("TexNoise", 0, i={0: g.n("NewGeometry", 0), 2: .12, 3: 4})})})}))); add("sea", [s_], z=-30)
    def air():
        e = VIEWS["wide"]["eye"]; lamps([((-1, 16, 9), 3600, 4, "#4AB4FF"), ((-1, 20, 24), 2600, 4, "#4AB4FF"), ((-15.5, 0, 4), 480, 1.2, "#FF9440"), ((18.4, 15, 7), 1300, 2.5, "#FFB060"), ((0, -30, 24), 9000, 12, "#FFC8B0")])
        for x, y, z, w, h in ((0, 70, 2, 260, 40), (0, 200, -4, 500, 60), (-1, 19, 4, 24, 9)): sheet("mist", w, h, (x, y, z), e)
        for x, w in ((-18, 9), (4, 13)): sheet("ray", w, 90, (x, 24, 22), e, 38)
        motes(130, ((-26, 26), (-26, 26), (1, 22)), "wandtip", .03, .08, e); motes(90, ((-7, 6), (15, 25), (2, 26)), "bluecore", .04, .12, e, 4)
    return VIEWS, air, dict(shadow="#3A2E90", lift=.09, sat=1.1, contrast=1.1, tint=(1.03, .99, 1.0), bloom=.4)
if __name__ == "__main__": run("checkpoint", build)
