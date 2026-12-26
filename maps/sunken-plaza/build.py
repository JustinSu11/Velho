"""Regular tower floor: Sunken Kingdom, "flooded plaza".
Run: python build.py [clay|color|final] [--export]. Needs `pip install bpy`. Pictures go to out/."""
import os, sys, math, random, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from claykit import *; import claykit as C
from forms import *; from forms import at
import looks as K, bake, tex
OUT = os.path.join(HERE, "out"); os.makedirs(OUT, exist_ok=True)
MODE = sys.argv[1] if len(sys.argv) > 1 else "clay"
new()

# ---------- look ----------
VIEW = dict(eye=(-33, -112, 21), look=(3, 40, 35), lens=24)
PLAZA = dict(eye=(17, -25, 7.5), look=(-3, 40, 24), lens=19)
SIDE = dict(eye=(104, -52, 44), look=(-8, 34, 12), lens=26)
K.AIR.update(sun=(44, -38), spots=[(0, 62, 62), (0, 0, 34), (-24, -92, 22)], near="#4C9BE0", far="#B4E0F2", mist="#DDF5F6", mist_z=0, start=95, d=520)
sky = K.materials(dict(
    wall=["#7C8FC4", "#B7C2DA", "#DADADB", "#F4EAD6"], trim=["#8E8FB8", "#C6BFC4", "#E8DCC4", "#FFF3D6"],
    accent=["#0B4668", "#12768A", "#2FA9A4", "#8FE3C8"], rock=["#465A86", "#6A81A6", "#98A9B8", "#D3D2C2"],
    metal=["#A8682A", "#DB9C38", "#F6CB5E", "#FFEBA6"], leaf2=["#7A2F78", "#E8648A", "#FFB9A0"], flower=["#B03A78", "#FF7E8E", "#FFD9A8"],
    lamp="#FFCB72", dark="#1E2F5E", core="#14586A", water=["#0A78B4", "#3FD6D2"]), sky_seed=8)
K.solid("coral", K.image("t_coral", tex.rock(512, ["#8A2C74", "#E2557F", "#FF8D86", "#FFD0B0"], 11)), .16, shade="#6A4FB0", amount=.6, edge=.7)
K.solid("coral2", K.image("t_coral2", tex.rock(512, ["#5A3AA0", "#8E62D6", "#B99AF0", "#F0DCFF"], 12)), .16, shade="#4A4FC0", amount=.6, edge=.7)
K.solid("lily", K.image("t_lily", tex.grass(512, ["#157A62", "#2FA468", "#6CC867", "#B9E878"], 13)), .2, amount=.1)
wall_tex = K.image("t_wall2", tex.brick(512, ["#8E9CC4", "#B9C1D4", "#D6D6D6", "#EFE6D3"], 2, rows=8, per=4, gap=.045))
K.solid("wall", wall_tex, .115, top=bpy.data.images["t_grass"], moss=(.62, .8), shade="#2F9C90", amount=.8)   # sea-green tide stain at the foot
K.solid("paver", wall_tex, .1, top=bpy.data.images["t_grass"], moss=(.9, 1.1), amount=.15)
K.solid("statue", K.image("t_statue", tex.rock(512, ["#7F93C0", "#B4C0D6", "#DADCDC", "#F6EDDA"], 21)), .1, top=bpy.data.images["t_grass"], moss=(.7, .9), shade="#2F9C90", amount=.7, edge=.8)
K.flat("gate", "#DD9440", 1.7)
K.sky_light(sky, turn=35, fill="#4F7FF0", power=3.7)

# ---------- ground: a lake with a meadow shore, islets and the keep's island ----------
S = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(max(0, min(1, (x - a) / (b - a))))
ISLES = [(-62, 20, 17, 5), (-88, 64, 22, 11), (66, 40, 18, 6), (92, 86, 24, 13), (58, -46, 13, 4), (-74, -40, 11, 3), (-40, 112, 26, 16), (46, 124, 26, 18)]
def height(x, y):
    n = noise.noise(Vector((x, y, 3)) * .035) * 3 + noise.noise(Vector((x, y, 0)) * .11)
    z = -8 + n * .5
    def isle(cx, cy, r, h, z, flat=.55):
        d = math.hypot(x - cx, y - cy) + n * 1.8; return max(z, -8 + (h + 8 + n * .35) * S(r * 1.35, r * flat, d))
    for cx, cy, r, h in ISLES: z = isle(cx, cy, r, h, z)
    z = isle(0, 78, 52, 11, z, .8)                                          # the keep's island
    if abs(x) < 15 and 20 < y < 58: z = min(z, max(-1.5, (y - 27) * .46 - 1.5) + 9 * S(10.5, 15, abs(x)))      # the stair's cut
    shore = S(-72, -92, y + n * 1.6 + .0016 * x * x); z = max(z, -8 + (12.5 + n * .5) * shore)     # where players arrive
    rise = S(150, 235, math.hypot(x, (y - 30) * .95) + n * 3) * S(-120, -10, y) * 62; k = rise / 12; f = k - math.floor(k)
    return max(z, -8 + (math.floor(k) + S(.55, .95, f)) * 12 + n) if rise > .5 else z
C.WATER[0] = 0

# ---------- graybox: what players walk on, at final size ----------
gray("shore", 0, -98, 26, 26, .4, z=4.4, walk=True)
gray("causeway", 0, -56, 13, 62, 1, z=2, walk=True)
gray("plaza", 0, 0, 54, 54, 1, z=.4, walk=True)           # the fight: 48 x 48 plus a rim
gray("steps", 0, 36, 20, 24, 1, z=5, walk=True)
gray("keep_box", 0, 76, 78, 48, 126, z=10.5)
if MODE in ("clay", "final"):
    clay()
    for o in bpy.data.collections["0_graybox"].objects: o.hide_render = False
    shot(f"{OUT}/graybox.png", **VIEW, size=(960, 540), samples=8); clay(False)

# ---------- kit ----------
def ring(r, z, h=1.6, m="trim", out=.9): return at(turned([(r, 0), (r + out, h * .25), (r + out, h * .75), (r, h)], m, 28), (0, 0, z))
def roof(r, h, z, m="accent"):
    return [at(sculpt([turned([(r * 1.2, 0), (r * 1.15, h * .03), (r * .88, h * .17), (r * .6, h * .4), (r * .3, h * .7), (r * .1, h * .93), (.25, h)], m, 28)], max(.35, r / 22), 1, .12, 4, 1400), (0, 0, z)),
            at(turned([(.2, 0), (.75, .8), (.95, 1.5), (.6, 2.3), (.22, 2.8), (.16, 5.2), (.02, 5.6)], "metal", 10), (0, 0, z + h - .6))]
def window(w, h, glow=False, frame="trim"):
    a = [(x, z) for x, z in arch(0, w, h)]; b = [(x, z) for x, z in arch(0, w + 1.5, h + .9)]
    return [at(cutout([(x, z - .7) for x, z in b], [a], .9, frame, .14), (0, -.2, 0)), cutout(a, [], .5, "lamp" if glow else "dark", .05)]
def put_on(parts, r, deg, z):
    for o in parts:
        off = o.location.y; around(o, r - off, deg, z)
    return parts
def tower(r, h, roof_h, seed, wins=(4, 3), broken=False, flare=1.06):
    top = h; prof = [(r * 1.22, 0), (r * 1.12, 2), (r, 5), (r * .97, h * .5), (r, h * .88), (r * flare * 1.1, h * .95), (r * flare * 1.1, top)]
    P = []
    if not broken: body = [turned(prof, "wall", 28)]
    else:                                 # chewed-off crown
        g = random.Random(seed); body = [turned(prof[:5] + [(r, h * .9)], "wall", 28)]
        for i in range(7): a = i * .9 + g.uniform(-.2, .2); body.append(at(chunk(r * .7, r * .5, h * g.uniform(.06, .2), "wall", seed + i), (math.cos(a) * r * .75, math.sin(a) * r * .75, h * .87), (0, 0, math.degrees(a) + 90)))
    P.append(sculpt(body, max(.42, r / 20), 1, .22, 6, 2600, seed=seed))
    P += [ring(r * 1.0, h * .42, 1.3), ring(r * 1.02, h * .86, 1.8)] if h > 26 else [ring(r, h * .82, 1.3)]
    if not broken: P += roof(r * flare, roof_h, top)
    n, rows = wins
    for q in range(rows):
        for i in range(n):
            deg = (i - (n - 1) / 2) * 200 / n + q * 14; P += put_on(window(max(1.5, r * .28), max(3.2, r * .75), glow=(i * 3 + q * 2 + seed) % 5 == 0), r * 1.0, deg, h * (.14 + .27 * q) + 3)
    return P
def keep():
    P = []
    # front wall with the gate and side arcades
    hole = [arch(0, 14, 23)] + [arch(s * x, 7, 14) for s in (-1, 1) for x in (17, 28)]
    P.append(at(wobble(cutout([(-36, -2), (36, -2), (36, 25), (31, 25), (31, 22), (26, 22), (26, 25), (14, 25), (14, 33), (-14, 33), (-14, 25), (-26, 25), (-26, 22), (-31, 22), (-31, 25), (-36, 25)], hole, 7, "wall", .5), .2, 6), (0, -16, 0)))
    P.append(at(cutout([(x, z - 1) for x, z in arch(0, 18, 27)], [arch(0, 13.6, 23)], 3, "trim", .4), (0, -19, 0)))
    for s in (-1, 1):
        for x in (17, 28): P.append(at(cutout(arch(0, 9, 15.6), [arch(0, 6.8, 14)], 2, "trim", .3), (s * x, -19, 0)))
        P.append(at(sculpt([block(4.5, 5, 26, "trim"), at(block(6, 6.5, 2, "trim"), (0, 0, 25)), at(block(6, 6.5, 3, "trim"), (0, 0, -1))], .45, 2, .15, 5, 700, seed=s + 2), (s * 11.3, -20, 0)))
    P.append(at(cutout(arch(0, 13.4, 22.8), [], .6, "gate", .1), (0, -11.8, 0)))
    for i in range(8): P.append(at(block(13.4, .85, 1.3 * (i + 1), "trim"), (0, -18.6 + i * .8, -.6)))                       # the way up
    P.append(at(block(60, 1, 21, "dark"), (0, -9.4, 0)))
    P += [at(turned([(0.05, 0), (2.6, .5), (2.9, 1.2), (2.4, 1.9), (.05, 2.2)], "metal", 16), (0, -20.6, 27), (90, 0, 0))]
    # hall behind, then the great tower
    P.append(at(sculpt([block(58, 26, 30, "wall"), at(block(40, 22, 13, "wall"), (0, 2, 30))], .9, 1, .35, 8, 2600), (0, 4, 0)))
    P += [at(o, (0, 6, 34)) if o.location.length < .01 else at(o, o.location + Vector((0, 6, 34)), [math.degrees(a) for a in o.rotation_euler]) for o in tower(11, 42, 42, 3, (5, 3))]
    for x, y, r, h, rh, sd, br in ((-33, -8, 7, 46, 28, 5, False), (33, -8, 7.6, 36, 0, 6, True), (-17, 12, 5, 66, 25, 7, False), (18, 10, 5.6, 62, 0, 8, True), (-31, 13, 4, 36, 19, 9, False)):
        P += [at(o, o.location + Vector((x, y, -1)), [math.degrees(a) for a in o.rotation_euler]) for o in tower(r, h, rh, sd, (3, 2), br)]
    for s, z in ((-1, 26), (1, 26)): P += [at(o, (s * 22, -14, z + o.location.z * .9), (0, 0, 0), .9) for o in roof(4.4, 9, 0)]
    for x, y, w, h, z in ((-23, -20, 10, 11, 14), (22, -20, 12, 10, 14.5), (-7, -20, 6, 6, 27), (30, -16.2, 6, 12, 20), (10, -5.6, 12, 10, 33), (-13, -5.6, 9, 8, 35)):
        P += [at(o, (x, y, z)) for o in vines(w, h, int(x + 50))]        # weed left hanging when the sea fell
    return P
piece("keep", keep(), support=False)
piece("tower_a", tower(6.5, 34, 17, 12, (4, 2))); piece("tower_b", tower(5, 23, 0, 14, (3, 2), True)); piece("tower_c", tower(4.6, 40, 14, 17, (3, 3)))

def house(w, d, h, rh, seed):
    P = [sculpt([block(w, d, h, "wall"), at(block(w + 1.2, d + 1.2, 1.4, "wall"), (0, 0, h - 1.4))], .45, 1, .2, 5, 1100, seed=seed)]
    P.append(at(sculpt([cutout([(-w * .62, 0), (-w * .5, 1.2), (0, rh), (w * .5, 1.2), (w * .62, 0)], [], d + 3, "accent", .3)], .4, 1, .15, 4, 1000), (0, 0, h)))
    P.append(at(cutout([(-w * .5, 0), (0, rh * .84), (w * .5, 0)], [], .9, "wall", .2), (0, -d / 2 - .6, h)))
    for i, x in enumerate((-w * .27, w * .27)):
        for q in range(max(1, int(h // 9))): P += [at(o, (x, -d / 2 + o.location.y - .1, 3 + q * 8)) for o in window(2.6, 5, (i + q + seed) % 3 == 0)]
    P += [at(o, (0, -d / 2 - 1.1 + o.location.y, h + rh * .16)) for o in window(1.7, 3, True)]
    P += [at(o, (w / 2 - o.location.y, 0, 4), (0, 0, 90)) for o in window(2.6, 5)]
    return P
piece("house_a", house(15, 18, 19, 11, 1)); piece("house_b", house(12, 14, 12, 9, 2)); piece("house_c", house(18, 14, 15, 12, 6))

def arcade(n, seed, broken):
    g = random.Random(seed); w = n * 9.5; out = [(-w / 2, 0), (w / 2, 0)]
    out += [(w / 2, 13), (w / 2 - 3, 13.8), (w / 2 - 5.5, 11.6), (w / 2 - 8, 16.5), (w / 2 - 11, 18.6)] if broken else [(w / 2, 19)]
    out += [(-w / 2, 19)]
    P = [wobble(cutout(out, [arch(-w / 2 + 9.5 * (i + .5), 6.4, 12.5 if not (broken and i == n - 1) else 10) for i in range(n)], 3.6, "wall", .4), .2, 5, seed)]
    top = w - (11 if broken else 0); P.append(at(sculpt([block(top + 1, 5, 1.5, "trim")], .4, 2, .15, 4, 400), (-(w - top) / 2, 0, 18.4)))
    for i in range(n): P.append(at(sculpt([turned([(1.4, 0), (1, 1.2), (.85, 9), (1.3, 10)], "trim", 12)], .3, 1, .06, 3, 260), (-w / 2 + 9.5 * i, -2.3, 0)))
    P += [at(o, (-w / 4, -2.1, 9), (0, 0, 0)) for o in vines(w * .4, 10, seed)]
    return P
piece("arcade_a", arcade(3, 1, True)); piece("arcade_b", arcade(2, 4, True)); piece("arcade_c", arcade(4, 7, False))

def hand():
    """A drowned giant's stone hand, still holding up its pearl."""
    W = [sweep([(0, 0, -4), (.6, .3, 6), (0, 0, 14), (0, 0, 17)], [4.4, 3.5, 2.9, 3.6], "statue", 14), at(chunk(9.5, 5.4, 8, "statue", 3, 6), (0, 0, 15))]
    for i, x in enumerate((-3.6, -1.25, 1.25, 3.6)):
        l = (7.5, 9, 8.8, 7)[i]; W.append(sweep([(x, .4, 20), (x * 1.25, 1.9, 21 + l * .45), (x * 1.2, 1.4, 21 + l * .85), (x * 1.0, -.8, 21 + l * 1.08)], [1.5, 1.35, 1.2, .8], "statue", 10))
    W.append(sweep([(4, -.6, 16.5), (6.8, -2, 19.5), (6.2, -3.2, 23.5), (4.4, -3.2, 25.5)], [1.8, 1.6, 1.3, .8], "statue", 10))
    P = [sculpt(W, .36, 3, .18, 5, 4200)]
    P.append(at(turned([(3.5 * math.sin(math.pi * i / 12) + .01, 3.5 - 3.5 * math.cos(math.pi * i / 12)) for i in range(13)], "lamp", 20), (0, -1.6, 21.6)))
    P += [at(turned([(3.7, 0), (4.3, .4), (4.3, 1.8), (3.7, 2.2)], "metal", 20), (0, 0, 9.5))]
    P += [at(o, (0, -3.2, 5)) for o in vines(6, 7, 3)]
    return P
piece("hand", hand())

def coral(h, seed, m):
    g = random.Random(seed); W = []
    def grow(p, d, l, r, n):
        q = p + d * l; mid = p + d * l * .5 + Vector((g.uniform(-1, 1), g.uniform(-1, 1), 0)) * l * .1; W.append(sweep([p, mid, q], [r, r * .85, r * .72], m, 7))
        if n == 0: W.append(at(chunk(r * 2.2, r * 2.2, r * 2, m, g.randrange(99), 6), q - Vector((0, 0, r)))); return
        for k in range(3 if n > 1 else 2):
            a = g.uniform(0, 6.28); grow(q, (d + Vector((math.cos(a), math.sin(a), .25)) * .62).normalized(), l * g.uniform(.6, .82), r * .7, n - 1)
    for k in range(3): a = k * 2.1 + g.random(); grow(Vector((math.cos(a) * h * .05, math.sin(a) * h * .05, -h * .05)), Vector((math.cos(a) * .35, math.sin(a) * .35, 1)).normalized(), h * .36, h * .055, 3 if k == 0 else 2)
    return [sculpt(W, h / 70, 1, h * .006, h * .1, 2600, seed=seed)]
for i, (h, m) in enumerate(((12, "coral"), (9, "coral2"), (7, "coral"), (16, "coral"))): piece(f"coral{i}", coral(h, i + 3, m), foot=.3)
def lily(seed):
    g = random.Random(seed); P = []
    for i in range(4):
        r = g.uniform(1.1, 2.3); a = i * 1.7 + g.random(); P.append(at(turned([(r * .6, 0), (r, .1), (r * 1.02, .32), (r * .93, .2)], "lily", 16), (math.cos(a) * 2.4 * (i > 0), math.sin(a) * 2.4 * (i > 0), .06 + i * .02)))
    return P + [at(o, (.2, .2, .1), (0, 0, 0), .8) for o in [card_mesh([(Vector((0, 0, .6)), Vector((math.cos(k) * .8, math.sin(k) * .8, 0)), Vector((0, 0, .7)), Vector((0, 0, 1)), .8) for k in (0, 1, 2)], "flower")]]
for i in range(3): piece(f"lily{i}", lily(i))

def slab_floor():
    """The flooded plaza: big worn paving, water standing in the gaps."""
    g = random.Random(5); P = []; n = 7; c = 52 / n
    base = sculpt([block(56, 56, 7.2, "trim"), at(block(59, 59, 5.6, "trim"), (0, 0, 0))], .9, 2, .3, 8, 1400); P.append(base)
    for i in range(n):
        for j in range(n):
            if (i, j) in ((0, 6), (5, 0), (6, 4)): continue
            P.append(at(sculpt([block(c * .93, c * .93, 1.4, "paver" if (i + j) % 2 else "trim")], .36, 2, .1, 3, 170, seed=i * 9 + j), ((i - 3) * c, (j - 3) * c, 7.0 + g.uniform(-.12, .06)), (g.uniform(-.6, .6), g.uniform(-.6, .6), g.uniform(-1, 1))))
    P.append(at(turned([(7.4, 0), (7.4, .22), (6.4, .22), (6.4, 0)], "metal", 36), (0, 0, 8.32))); P.append(at(turned([(3, 0), (3, .22), (2.2, .22), (2.2, 0)], "metal", 24), (0, 0, 8.32)))
    for i in range(8): P.append(at(block(.7, 3.6, .2, "metal"), (math.sin(i * .785) * 4.8, math.cos(i * .785) * 4.8, 8.34), (0, 0, -i * 45)))
    return P
piece("plaza", slab_floor(), support=True)
def causeway():
    P = []; L = 62
    for i in range(4):                         # arches carrying the road, gone in one place
        y = -L / 2 + L / 4 * (i + .5); P.append(at(wobble(cutout([(-L / 8, 0), (L / 8, 0), (L / 8, 12), (-L / 8, 12)], [arch(0, 10, 9.4)], 12, "wall", .4), .2, 5, i), (0, y, 0), (0, 0, 90)))
    for i in range(10): P.append(at(sculpt([block(14, 6.6, 1.5, "trim")], .4, 2, .16, 4, 300, seed=i), (0, -L / 2 + 6.2 * (i + .5), 11.7), (0, 0, (i * 37 % 5 - 2) * .5)))
    for s in (-1, 1):
        for i in range(9):
            if (s, i) in ((1, 3), (1, 4), (-1, 6)): continue
            P.append(at(cutout([(-3, 0), (3, 0), (3, 3), (-3, 3)], [arch(-1.5, 1.6, 2.3, 6), arch(1.5, 1.6, 2.3, 6)], .9, "wall", .15), (s * 6.4, -L / 2 + 6.9 * (i + .5), 13), (0, 0, 90)))
        for i in (0, 3, 6, 9): P += [at(o, o.location + Vector((s * 6.6, -L / 2 + .8 + i * 6.7, 12.6))) for o in lamp_parts()]
    return P
def lamp_parts():
    return [sculpt([block(2, 2, 4.4, "trim"), at(block(2.7, 2.7, .8, "trim"), (0, 0, 4.2))], .25, 1, .06, 3, 260), at(turned([(.1, 0), (.85, .4), (1, 1.3), (.6, 2.2), (.1, 2.5)], "lamp", 12), (0, 0, 5)), at(turned([(1.5, 0), (1.2, .5), (.3, 1.4), (.05, 2.4)], "accent", 12), (0, 0, 7.3))]
piece("causeway", causeway(), support=True); piece("lamp", lamp_parts())
piece("wizard", [sculpt([turned([(1.25, 0), (1.0, 1.5), (.6, 3.1), (.35, 3.5)], "coral2", 14)], .16, 1, .04, 1, 500), at(turned([(.05, 0), (.5, .3), (.5, .8), (.05, 1.1)], "statue", 12), (0, 0, 3.3)), at(turned([(1.2, 0), (1.15, .15), (.55, .35), (.3, 1.1), (.02, 1.9)], "coral2", 14), (0, .05, 4.0)),
                 sweep([(1.2, -.4, .1), (1.2, -.4, 4.9)], [.1, .1], "bark", 6), at(turned([(.02, 0), (.32, .3), (.02, .65)], "lamp", 8), (1.2, -.4, 4.8))])   # about 5 studs, for scale only
piece("steps", [sculpt([at(block(22 - i * .5, 25 - i * 2.9, 1.5, "trim"), (0, i * 1.45, i * 1.45)) for i in range(8)], .5, 1, .12, 5, 2200)], support=True)
def boat():
    bm = bmesh.new(); R = []
    for i in range(13):
        t = i / 12 * 2 - 1; w = 2.1 * (1 - abs(t) ** 2.4) + .06; z = abs(t) ** 3 * 3.4; R.append([bm.verts.new((math.cos(a) * w * k, t * 9, z + 1.7 + math.sin(a) * 1.5 * k)) for k in (1, .82) for a in ([math.pi + math.pi * j / 8 for j in range(9)] if k == 1 else [2 * math.pi - math.pi * j / 8 for j in range(9)])])
    for a, b in zip(R, R[1:]):
        for k in range(18): bm.faces.new((a[k], a[(k + 1) % 18], b[(k + 1) % 18], b[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); o = obj(bm, "bark")
    return [o, at(block(3.4, 1, .3, "bark"), (0, -2, 1.7)), at(block(3.4, 1, .3, "bark"), (0, 3, 1.7))]
piece("boat", boat(), foot=.4)
def skyrock(s, seed):
    P = [sculpt([at(turned([(s * .08, 0), (s * .3, s * .35), (s * .62, s * .75), (s * .95, s * 1.0), (s, s * 1.12), (s * .9, s * 1.18)], "rock", 14), (0, 0, 0)), at(chunk(s * .9, s * .8, s * .7, "rock", seed), (s * .5, 0, s * .45)), at(chunk(s * .8, s * .7, s * .6, "rock", seed + 1), (-s * .5, s * .2, s * .55))], s / 16, 2, s * .05, s * .3, 1500, seed=seed)]
    for k in range(2): P += [at(o, o.location + Vector((s * (.4 - k * .8), 0, s * 1.15))) for o in tree(s * 1.0, s * .9, seed + k, "leaf", 4, 36)]
    return P
piece("skyrock", skyrock(17, 3))
def pillar():
    P = [turned([(26, 0), (24, 30)] + [(23, 60 * i) for i in range(1, 11)], "wall", 40)]
    for i in range(1, 10): P.append(at(turned([(23, 0), (25.5, 2), (25.5, 7), (23, 9)], "trim", 40), (0, 0, i * 58)))
    for i in range(10): a = i * .628; P.append(at(block(3, 3, 590, "trim"), (math.cos(a) * 23.4, math.sin(a) * 23.4, 0), (0, 0, math.degrees(a))))
    return P
piece("pillar", pillar())
for i in range(3): piece(f"tree{i}", tree(20 + i * 5, 21 + i * 4, 40 + i, ("leaf", "leaf2", "leaf")[i], limbs=5, cards=80), foot=.12)
for i, s in enumerate([(9, 8, 7), (13, 10, 13), (6, 5, 4)]): piece(f"stone{i}", [stone(*s, seed=i + 5, parts=4)])
piece("pebble", [stone(2, 1.7, 1.2, seed=3, parts=2, tris=150)])
for i in range(2): piece(f"bush{i}", bush(3 + i))
for i in range(2): piece(f"tuft{i}", tuft(2.6 + i * .7, 1 + i))
for i in range(2): piece(f"flowers{i}", flowers(2 + i))
piece("reeds", tuft(5.2, 9, n=4)); piece("vine", vines(7, 12, 4), foot=.2)
for i in range(3): piece(f"peak{i}", [peak(125, 130 + 45 * i, "peak", i + 8)])

for o in bpy.data.collections["0_graybox"].objects: o.hide_render = o.hide_viewport = True
# ---------- place, big to small ----------
land(480, 2.6, height, "ground")
lake(330, 300, (0, 20), height)
KEEP.extend([(0, 78, 30), (0, 64, 24)] + [(VIEW["eye"][0] + (0 - VIEW["eye"][0]) * k / 8, VIEW["eye"][1] + (30 - VIEW["eye"][1]) * k / 8, 9 if k else 14) for k in range(9)])
KEEP.extend([(PLAZA["eye"][0], PLAZA["eye"][1], 5), (SIDE["eye"][0], SIDE["eye"][1], 13), (90, -44, 10)])
put("plaza", 0, 0, 2, z=-6.6 - .9); put("causeway", 0, -54, 2, z=-11.7); put("steps", 0, 40, 2, z=-.2); put("wizard", -1, -40, 2, z=1.5, yaw=180); put("wizard", 9, 8, 2, z=.95, yaw=150); put("wizard", 4, 45, 2, z=8.4, yaw=170)
for nm, x, y, yaw, sink, tilt in (("house_a", -46, 34, 28, .3, -5), ("house_c", 47, 26, -30, .34, 4), ("house_b", -66, -8, 55, .42, 6), ("house_b", 72, 2, -62, .3, -4), ("house_a", 84, 58, -40, .22, 3), ("house_c", -84, 40, 48, .25, -3),
                                  ("tower_a", -58, 58, 10, .16, 5), ("house_b", -39, 57, 22, .06, 0), ("house_a", -52, 72, 34, .05, 0), ("house_c", -45, 92, 40, .02, 0), ("house_b", 40, 55, -24, .06, 0), ("house_a", 52, 66, -36, .05, 0), ("house_c", 47, 92, -40, .02, 0),
                                  ("tower_c", -48, 102, 0, .02, 0), ("tower_b", 58, 50, -20, .12, 0), ("house_a", -98, 84, 40, .1, 2), ("house_b", -110, 58, 60, .1, 0), ("house_a", 104, 92, -50, .08, 0), ("house_b", 118, 70, -60, .1, 0), ("tower_c", -122, 96, 30, .05, 0), ("house_c", -86, 12, 65, .4, 7), ("tower_c", 56, 60, -10, .12, -3), ("tower_b", 38, -20, -25, .3, 9), ("tower_c", -100, 6, 30, .3, -7), ("tower_a", 108, 24, -40, .25, 6), ("tower_b", -30, -44, 20, .52, -12),
                                  ("arcade_a", -37, 9, 58, .16, 0), ("arcade_b", 35, 6, -84, .18, 3), ("arcade_c", 60, 78, -28, .1, 0), ("arcade_a", -62, 78, 30, .1, 0)):
    c = bpy.data.collections[nm]; put(nm, x, y, 2, yaw=yaw, tilt=tilt, z=max(-2, C.ground_z(x, y) or -8) - sink * min(c["size"][2], 34))
put("hand", 31, -47, 2, yaw=-28, z=-5, scale=1.05, tilt=-4)
for i, (x, y, k, s) in enumerate([(-94, 70, 0, 1), (-60, 22, 1, .85), (98, 92, 2, 1), (68, 44, 1, .9), (60, -48, 0, .8), (-42, 116, 2, 1), (46, 126, 0, 1.05), (-74, -41, 1, .7), (38, -98, 0, 1.0), (62, -106, 1, 1.05), (-104, -84, 2, .95), (-32, 69, 1, .55), (36, 73, 1, .55)]): put(f"tree{k}", x, y, 2, yaw=i * 50, scale=s)
put("pillar", 108, 300, 2, z=-10); put("pillar", -250, 420, 2, z=-10, scale=1.1)
for i in range(11): a = math.radians(-75 + i * 15); put(f"peak{i % 3}", math.sin(a) * 600, math.cos(a) * 600, 2, z=-30, yaw=i * 77, scale=1 + .12 * (i % 3))
put("skyrock", -92, 150, 2, z=88, yaw=20); put("skyrock", -150, 210, 2, z=112, yaw=140, scale=.7); put("skyrock", 34, 230, 2, z=118, yaw=80, scale=.6)
print("ledges", ledges(["stone0", "stone1", "stone2"], 110, height, (-170, 170, -110, 200), seed=2))
G = lambda x0, x1, y0, y1: lambda r: (r.uniform(x0, x1), r.uniform(y0, y1))
def dry(f, lo=.6, hi=99):
    def q(r):
        for _ in range(60):
            p = f(r)
            if lo < height(*p) < hi: return p
        return p
    return q
wide = G(-125, 125, -120, 150); meadow = G(-75, 75, -120, -76)
print("mid", scatter(["bush0", "bush1"], 60, dry(wide), 3, scale=(.6, 1.2), gap=.75, seed=3), scatter(["bush0", "bush1"], 12, dry(meadow), 3, scale=(.5, .9), seed=13), scatter(["stone0", "stone2"], 26, dry(wide, -1, 5), 3, scale=(.35, .9), seed=4, sink=.2))
C.WATER[0] = None                              # these belong in the water
wet = lambda lo, hi: dry(G(-105, 105, -72, 70), lo, hi)
print("coral", scatter(["coral0", "coral1", "coral2", "coral3"], 26, wet(-6, -1.2), 3, scale=(.7, 1.15), gap=1.0, seed=5, z=-2.2))
for nm, x, y, z, s in (("coral0", -23, -29, -1.6, .8), ("coral3", 27, 29, -1.6, .85), ("coral1", -28, 24, -1, 1), ("coral2", 29, -27, -1, 1), ("coral0", -15, -52, -2, .8), ("coral1", 13, -70, -2, .8), ("coral3", -47, -62, -2.5, 1), ("coral0", 23, 50, 5, .7), ("coral2", -22, 49, 6, .9)): put(nm, x, y, 2, yaw=x * 7, scale=s, z=z)
put("boat", -20, -66, 2, yaw=52, z=-.7, tilt=3); put("boat", 46, -8, 2, yaw=-20, z=-.9, tilt=-9); put("boat", 15, -40, 2, yaw=8, z=-.7)
print("lily", scatter(["lily0", "lily1", "lily2"], 70, wet(-9, -1), 4, scale=(.7, 1.4), gap=.7, seed=6, z=.03))
C.WATER[0] = 0
print("small", scatter(["tuft0", "tuft1"], 420, dry(meadow), 4, gap=.35, seed=7), scatter(["tuft0", "tuft1"], 420, dry(wide), 4, gap=.35, seed=8), scatter(["flowers0", "flowers1"], 90, dry(meadow), 4, gap=.7, scale=(.7, 1.3), seed=9), scatter(["flowers0", "flowers1"], 70, dry(wide), 4, seed=10),
      scatter(["pebble"], 70, dry(wide, .3, 4), 4, seed=11, sink=.2), scatter(["reeds"], 90, dry(wide, .3, 1.6), 4, gap=.4, seed=12))
C.TREE.clear(); r_ = swap("keep_box", "keep", 5); print(r_)
for x, y in ((-12.5, 47), (12.5, 47), (-28, -29), (28, -29)): put("lamp", x, y, 4, z=(C.ground_z(x, y) or 0) - .1)

for t, o in placed((2,)):                      # these three ARE the route
    if o.instance_collection.name in ("plaza", "causeway", "steps", "wizard"): o["gray"] = "route"
def walk(x, y0, y1, z):
    """Follow the floor from the shore to the gate: biggest step up or down, in studs (1.5 climbs without a jump)."""
    sc = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get(); worst = (0, 0); y = y0; hid = [o for _, o in placed() if o.instance_collection.name == "wizard"]
    for o in hid: o.hide_viewport = True
    dg.update()
    while y < y1:
        ok, q, *_ = sc.ray_cast(dg, Vector((x, y, z + 4)), Vector((0, 0, -1)))
        if not ok: return ("hole", round(y, 1))
        if y > y0 and abs(q.z - z) > worst[0]: worst = (round(abs(q.z - z), 2), round(y, 1))
        z = q.z; y += .25
    for o in hid: o.hide_viewport = False
    return worst, "ends at", round(z, 1)
def checks():
    for x in (-3.5, 0, 3.5): print("walk", x, walk(x, -100, 58, 8))
    print(json.dumps(check())); print(gray_check())
if MODE in ("clay", "final"):                  # before the mist, which would block the sight test
    clay(); shot(f"{OUT}/clay.png", **VIEW, size=(960, 540), samples=8); checks(); clay(False)

# ---------- water in the air ----------
fall(9, 34, (33.5, 60, 42), 0, 7)              # out of the keep's broken tower
fall(5, 10, (-34, 40, 9.5), -30, 4); fall(6, 12, (40, 47, 11), 25, 4)
for x, y, z, w, h, a in ((-92, 134, 100, 9, 80, 0), (-128, 176, 62, 14, 60, -20), (150, 168, 50, 16, 52, 25), (20, 196, 52, 16, 56, 0)): fall(w, h, (x, y, z), a, 5)
for x, y, z, w, h in ((-70, 98, 10, 150, 30), (76, 104, 12, 150, 32), (0, 160, 24, 330, 54), (-60, 44, 3, 90, 14), (66, 40, 3, 90, 14), (30, 52, 4, 26, 14)): sheet("mist", w, h, (x, y, z), VIEW["eye"])
for x, y, w in ((-34, 40, 16), (28, 48, 12), (-10, 20, 9)): sheet("ray", w, 120, (x, y, 40), VIEW["eye"], -28)

# ---------- pictures ----------
small = dict(size=(800, 450), samples=8); best = dict(size=(1600, 900), samples=20)
if MODE in ("color", "final"):
    views = dict(arrival=VIEW, plaza=PLAZA, side=SIDE); pick = [a for a in sys.argv[2:] if a in views] or list(views)
    for n in pick:
        p = f"{OUT}/{n}.png"; shot(p, **{**views[n], **(best if MODE == "final" else dict(size=(960, 540), samples=12))}); K.grade(p); print(n, K.style_check(p), flush=True)
save(f"{OUT}/scene.blend")
if "--export" in sys.argv: print(bake.export(f"{OUT}/export"))
