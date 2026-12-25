"""Floor 1 of the tower: Overgrown Ruins, sunken courtyard.
Run: python build.py [clay|color|all]. Needs `pip install bpy`.
Writes layout.json (what Roblox builds) and pictures into out/."""
import sys, os, json, math, random, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
import kit as K
HERE = os.path.dirname(os.path.abspath(__file__)); OUTDIR = os.path.join(HERE, "out")
os.makedirs(OUTDIR, exist_ok=True); os.chdir(OUTDIR)
MODE = sys.argv[1] if len(sys.argv) > 1 else "all"
FULL = "--tiers" in sys.argv      # also draw the big, mid and small steps
new()

# ---------- ground, on a 4-stud grid in 1.5-stud steps ----------
CELL, STEP = 4, 1.5
COURT = (0, 12, 28)              # the fight: 48 x 48, plus a 4-stud walkway round it
STAIR = (0, 118)
WATER = 2.6
PATHS = [[(0, -160), (0, 72)], [(0, -34), (-46, -26), (-84, 8)], [(0, -34), (46, -24), (74, -12)]]

def river(x): return -56 + 9 * math.sin(x / 38) + 14 * smooth(-105, -165, x)
def smooth(a, b, t):
    t = max(0, min(1, (t - a) / (b - a))); return t * t * (3 - 2 * t)
def near_path(x, y):
    best = 1e9
    for line in PATHS:
        for (ax, ay), (bx, by) in zip(line, line[1:]):
            dx, dy = bx - ax, by - ay
            t = max(0, min(1, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy)))
            best = min(best, math.hypot(x - ax - t * dx, y - ay - t * dy))
    return best
def height(x, y):
    r = math.hypot(x, y)
    x0, y0 = x, y; x, y = (x // 8 + .5) * 8, (y // 8 + .5) * 8     # hills in bigger blocks, so fewer parts
    hills = 2.6 * math.sin(x / 23 + 1) * math.cos(y / 19) + 1.8 * math.sin(x / 11 + y / 17); x, y = x0, y0
    z = 6 + hills * smooth(8, 26, near_path(x, y)) + 6 * smooth(118, 158, r)
    town = smooth(-84, -112, y) * smooth(98, 78, abs(x)); z = z * (1 - town) + 15 * town     # Firstgate
    if abs(x) < 9 and y > -112: z = 6 + 9 * max(0, min(1, (-84 - y) / 28))     # an even slope down to the bridge
    if abs(x) < 22: z += 1.5 * max(0, min(3, (-132 - y) // 4 + 1))          # the arrival steps
    hill = smooth(84, 62, math.hypot(x - STAIR[0], y - STAIR[1])); z = z * (1 - hill) + 9 * hill
    d = abs(y - river(x)); z = z * smooth(8, 19, d) + -3 * (1 - smooth(8, 19, d))
    cx, cy, h = COURT; e = max(abs(x - cx), abs(y - cy)) - h
    if e < 0: return 0
    if abs(x) < 9 and e < 28: z = min(z, (e // 4 + 1) * STEP)
    return z
def ground_mat(x, y, z):
    if max(abs(x - COURT[0]), abs(y - COURT[1])) < COURT[2]: return "paving"
    if abs(y - river(x)) < 15 and z < 5: return "sand"
    if near_path(x, y) < 5 or abs(x) < 9 and 40 < y < 68 or abs(x) < 9 and -36 < y < -16: return "path"
    if math.hypot(x, y + 124) < 24 or math.hypot(x - STAIR[0], y - STAIR[1]) < 52: return "paving"
    return "grass" if math.sin((x // 16) * 1.3) + math.cos((y // 16) * 1.1 + x // 48) > -.4 else "grass_dark"

def ground_boxes():
    n = 45; cells = {}
    for i in range(-n, n):
        for j in range(-n, n):
            x, y = (i + .5) * CELL, (j + .5) * CELL
            if math.hypot(x, y) > R + 7: continue
            z = round(height(x, y) / STEP) * STEP; cells[i, j] = (z, ground_mat(x, y, z))
    def merge(key, only=None):
        left = {k: key(v) for k, v in cells.items() if only is None or k in only}; out = []
        for i, j in sorted(left):
            if (i, j) not in left: continue
            m = left[i, j]; w = d = 1
            while left.get((i, j + d)) == m: d += 1
            while all(left.get((i + w, j + q)) == m for q in range(d)): w += 1
            for a in range(w):
                for b in range(d): del left[i + a, j + b]
            out.append((m, (i + w / 2) * CELL, (j + d / 2) * CELL, w * CELL, d * CELL))
        return out
    for (z, m), x, y, w, d in merge(lambda v: v): B(w, d, 1.7, m, (x, y, z - 1.7))
    # earth shows only where the ground drops two steps or more
    cliff = {(i, j) for (i, j), v in cells.items() if any(cells.get((i + a, j + b), v)[0] < v[0] - STEP - .1 for a, b in ((0, 1), (1, 0), (0, -1), (-1, 0)))}
    for z, x, y, w, d in merge(lambda v: v[0], cliff): B(w, d, z + 6.3, "earth", (x, y, -8))
    B(2 * R, 58, .6, "water", (0, -56, WATER - .6)); B(66, 40, .6, "water", (-137, -8, WATER - .6))
    # low broken rim round the fight, open where the path comes in and goes out
    cx, cy, h = COURT; g = random.Random(3)
    for side in range(4):
        for i in range(14):
            u = -h + 2 + i * 4
            if side in (0, 2) and abs(u) < 8: continue
            p = [(u, -h - .6), (h + .6, u), (u, h + .6), (-h - .6, u)][side]
            B(4.02, 1.8, 6 + g.choice((2.5, 3.5, 3.5, 5)), "stone" if i % 3 else "stone_dark", (cx + p[0], cy + p[1], 0), (0, 0, 90 * (side % 2)))
    # ceiling: underside of floor 2, a painted night sky on brick ribs
    C(R + 6, 4, "sky_tile", (0, 0, H), n=64)
    for i in range(BAYS):
        a = (i + .5) * 2 * math.pi / BAYS
        B(2.4, R - 40, 3, "stone_warm", (math.cos(a) * (R + 40) / 2, math.sin(a) * (R + 40) / 2, H - 3), (0, 0, math.degrees(a) - 90))
    for q, w in ((40, 3), (104, 4)):
        for i in range(BAYS):
            a = i * 2 * math.pi / BAYS; B(2 * q * math.tan(math.pi / BAYS) + 1, w, 4, "stone_light", (math.cos(a) * q, math.sin(a) * q, H - 4), (0, 0, math.degrees(a) - 90))
    for i in range(70):
        a, q = i * 2.39996, 30 + 132 * math.sqrt((i + .5) / 70); s = g.choice((1.6, 2.2, 3.4))
        for t in (0, 45): B(s, s, .5, "star", (math.cos(a) * q, math.sin(a) * q, H - .5 - t / 300), (0, 0, t + 10))
def walkable():
    """Which places a player reaches on foot from the arrival steps, never climbing more than one step."""
    def top(i, j):
        x, y = (i + .5) * CELL, (j + .5) * CELL
        if abs(x) < 6 and abs(y - river(0)) < 18: return 7.5
        return round(height(x, y) / STEP) * STEP
    todo, seen = [(0, -38)], {(0, -38)}
    while todo:
        i, j = todo.pop()
        for a, c in ((0, 1), (1, 0), (0, -1), (-1, 0)):
            q = (i + a, j + c)
            if q in seen or math.hypot(q[0] + .5, q[1] + .5) * CELL > R - 6: continue
            if abs(top(*q) - top(i, j)) <= STEP + .01: seen.add(q); todo.append(q)
    goals = dict(town=(-24, -120), bridge=(0, -56), courtyard=(0, 12), great_stair=(0, 62), fallen_king=(-84, 8), hanging_garden=(74, -12))
    return {n: (x // CELL, y // CELL) in seen for n, (x, y) in goals.items()}
GROUND = []
ground_boxes(); GROUND += rows()
for o in OUT:
    for u in list(o.users_collection): u.objects.unlink(o)
    o["support"] = not o.data.materials[0].name.startswith(("water", "sky", "star")) and o.location.z < 60
    bpy.data.collections[TIERS[0]].objects.link(o)
OUT.clear()
# claykit stands things on every tier-1 mesh, so hide the ceiling and the water from it.
import claykit
def ground_z(x, y):
    if not claykit.TREE:
        V, F = [], []
        jobs = [(o, o.matrix_world) for o in bpy.data.collections[TIERS[0]].objects if o.get("support")]
        bpy.context.view_layer.update()
        jobs += [(m, o.matrix_world) for _, o in placed() for m in o.instance_collection.objects if m.get("support")]
        for m, w in jobs:
            n = len(V); V += [w @ v.co for v in m.data.vertices]; F += [[i + n for i in p.vertices] for p in m.data.polygons]
        claykit.TREE.append(claykit.BVHTree.FromPolygons(V, F))
    p = claykit.TREE[0].ray_cast((x, y, 5000), (0, 0, -1))[0]
    return p.z if p else None
claykit.ground_z = ground_z

build_kit()
VIEW = dict(eye=(-9, -152, 29), look=(3, 40, 36), lens=25)
light(sun=(56, 38), power=3, sky="#C9D3E8", horizon="#D8DEEA", fill=.8); clay()
for o in bpy.data.collections[TIERS[0]].objects:      # the painted sky lets the light through
    if o.location.z > 90: o.visible_shadow = o.visible_diffuse = False
def snap(name, view=VIEW, **kw):
    if MODE in ("clay", "all"): shot(name, **view, size=(640, 360), samples=12, **kw)

# what stays empty: the walk, the fight and the view from the gate
for line in PATHS:
    for (ax, ay), (bx, by) in zip(line, line[1:]):
        n = int(math.hypot(bx - ax, by - ay) / 5)
        for i in range(n + 1): KEEP.append((ax + (bx - ax) * i / n, ay + (by - ay) * i / n, 6))
for i in range(-2, 3):
    for j in range(-2, 3): KEEP.append((i * 11, 12 + j * 11, 11))
KEEP.append((*STAIR, 52)); KEEP.append((0, -124, 15))
for i in range(12): KEEP.append((-9 + i, -150 + i * 8, 9))

# ---------- 2 big ----------
SPRING = 15     # bay the river comes from (due west)
order = ["wall_a", "wall_vines", "wall_a", "wall_broken", "wall_vines", "wall_a", "wall_broken"]
for i in range(BAYS):
    a = i * 360 / BAYS; c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
    put("wall_spring" if i == SPRING else order[i % 7], c * (R + 4), s * (R + 4), 2, yaw=a - 90 + 0, z=0)
put("root_arch", -104, 66, 2, yaw=38, sink=.04); put("root_arch", 108, 82, 2, yaw=-52, sink=.04, scale=.9)
put("fallen_king", -98, 18, 2, yaw=68, sink=.06, tilt=-7)
put("hanging_garden", 104, 0, 2, yaw=-80, sink=.06)
snap("2_big.png") if FULL else 0

# ---------- 3 mid ----------
put("bridge", 0, river(0), 2, z=-5.4)
for nm, x, y, yaw in (("house_a", -36, -116, 60), ("house_b", -62, -104, 25), ("house_c", -58, -134, 95), ("house_d", -84, -118, 70),
                      ("house_c", 40, -112, -55), ("house_d", 64, -100, -20), ("house_a", 62, -128, -85), ("house_b", 88, -112, -60),
                      ("stall_a", -24, -104, 40), ("stall_b", 27, -132, -80), ("stall_b", -27, -136, 80), ("stall_a", 24, -96, -30)):
    put(nm, x, y, 3, yaw)
for s in (-1, 1):                                # avenue to the Great Stair
    for nm, x, y in (("column", 13, 46), ("column", 13, 62), ("column_broken", 34, 44), ("column", 34, -18), ("column_stump", 13, -24)):
        put(nm, s * x, y, 3)
put("ruin_arch", -33, 10, 3, 90); put("ruin_wall", 40, 30, 3, 80); put("ruin_wall", -52, 38, 3, 160); put("ruin_arch", 52, 48, 3, -40)
put("column_broken", -68, 34, 3); put("column", -74, 46, 3); put("column_stump", -60, 52, 3); put("ruin_wall", -66, -6, 3, 20)
put("column_stump", 66, 30, 3); put("column_broken", 60, 62, 3)
def ring(lo, hi, a0, a1):
    def f(g):
        a = math.radians(g.uniform(a0, a1)); q = math.sqrt(g.uniform(lo * lo, hi * hi)); return q * math.cos(a), q * math.sin(a)
    return f
def on_land(f):
    def g2(g):
        for _ in range(50):
            x, y = f(g)
            if abs(y - river(x)) > 17 and not (abs(x) < 98 and y < -86): return x, y
        return x, y
    return g2
def clump(cx, cy, r): return lambda g: (cx + g.gauss(0, r), cy + g.gauss(0, r))
def bank(lo, hi):
    def f(g):
        x = g.uniform(-150, 150); return x, river(x) + g.choice((-1, 1)) * g.uniform(lo, hi)
    return f
T = ["tree_a", "tree_b", "tree_c"]; P = ["palm_a", "palm_b"]
for i, (x, y, r, n) in enumerate(((-128, 52, 13, 8), (-60, 92, 13, 6), (72, 100, 13, 6), (134, 48, 10, 6), (-134, -14, 9, 5))):
    print("trees", scatter(T, n, on_land(clump(x, y, r)), 3, gap=.62, seed=20 + i, sink=.03))
print("palms", scatter(P, 13, bank(16, 25), 3, gap=.8, seed=41), scatter(P, 6, clump(112, -36, 13), 3, gap=.6, seed=44), scatter(P, 5, clump(-112, -112, 11), 3, gap=.6, seed=45), scatter(P, 5, clump(114, -100, 9), 3, gap=.6, seed=46))
print("edge", scatter(T, 9, on_land(ring(138, 156, 0, 180)), 3, gap=.7, seed=30))
snap("3_mid.png") if FULL else 0

# ---------- 4 small ----------
def beside(names, tier=(2, 3), pad=2):           # hug the foot of bigger things
    spots = [(o.location.x, o.location.y, max(o.instance_collection["size"][:2]) * o.instance_collection["foot"] * .5)
             for _, o in placed(tier) if o.instance_collection.name.startswith(names)]
    def f(g):
        x, y, q = g.choice(spots); a = g.uniform(0, 6.283); q += g.uniform(0, pad); return x + math.cos(a) * q, y + math.sin(a) * q
    return f
def pathside(g):
    line = g.choice(PATHS); i = g.randrange(len(line) - 1); (ax, ay), (bx, by) = line[i:i + 2]
    t = g.random(); l = math.hypot(bx - ax, by - ay); s = g.choice((-1, 1)) * g.uniform(7.5, 11)
    return ax + (bx - ax) * t - (by - ay) / l * s, ay + (by - ay) * t + (bx - ax) / l * s
G = [(["rock_a", "rock_b"], 34, on_land(ring(60, 158, 0, 360)), .15), (["rubble", "rock_b", "fallen_drum"], 40, beside(("ruin", "column", "fallen", "root")), .12),
     (["bush_a", "bush_b"], 60, on_land(beside(("tree", "root", "ruin", "hanging", "palm"), pad=5)), .1), (["bush_a", "bush_b"], 40, on_land(ring(146, 160, 0, 360)), .1),
     (["tuft"], 90, on_land(pathside), .05), (["tuft", "flowers"], 90, on_land(ring(30, 150, 0, 360)), .05), (["reeds"], 46, bank(10, 14), .1),
     (["jar", "crates", "jar"], 34, beside(("house", "stall"), pad=3), .02)]
print("small", [scatter(n, c, f, 4, seed=60 + i, sink=k, gap=.8) for i, (n, c, f, k) in enumerate(G)])
for y in (-108, -92, -84, -36, 40, 56, 68):
    for s in (-1, 1): put("lamp_post", s * 8.4, y, 4, z=ground_z(s * 8.4, y)) if y in (-108, -84, -36) else put("banner", s * 9.4, y, 4, 0 if s > 0 else 180, z=ground_z(s * 9.4, y))
snap("4_small.png") if FULL else 0

# ---------- 5 focal ----------
put("great_stair", *STAIR, 5, z=9 - .2, yaw=0)
snap("5_focal.png")
if MODE not in ("clay", "all"): light(); shot("tmp.png", **VIEW, size=(64, 36), samples=1)
result = check()
print(json.dumps({k: v for k, v in result.items() if k != "player_heights"}))

# ---------- layout for Roblox ----------
# Roblox: north (+Y here) is +Z, up is Y, and the courtyard's floor is exactly the fight grid (x 1-49, y 1, z 1-49).
BASIS = Matrix(((-1, 0, 0), (0, 0, 1), (0, 1, 0)))
def r3(v): return [round(x, 3) for x in v]
def flat(m, move=True):
    q = BASIS @ m.to_quaternion().to_matrix() @ BASIS.transposed(); p = BASIS @ m.translation
    if move: p = p + Vector((25, 1, 25 - COURT[1]))
    return r3([*p, *q[0], *q[1], *q[2]])
def prim(k, s, m, mat): return [k[0], *r3((s[0], s[2], s[1])), mat, *flat(m, False)]
kits = {n: [prim(*p) for p in ps] for n, ps in PRIMS.items()}
bpy.context.view_layer.update()
items = [[o.instance_collection.name, t, round(o.scale.x, 3), *flat(o.matrix_world)] for t, o in placed()]
kits["ground"] = [prim(*p) for p in GROUND]; items.append(["ground", 1, 1, *flat(Matrix())])
used = {i[0] for i in items}
json.dump({"kit": {k: v for k, v in kits.items() if k in used}, "items": items}, open(os.path.join(HERE, "layout.json"), "w"), separators=(",", ":"))
print("on foot", walk := walkable()); assert all(walk.values()), "part of the floor can't be reached"
print("roblox parts", sum(len(kits[i[0]]) for i in items), "ground", len(GROUND), {t: sum(len(kits[i[0]]) for i in items if i[1] == t) for t in range(1, 6)}, "unused", set(PRIMS) - used)

ALT = dict(eye=(118, -92, 62), look=(-22, 40, 22), lens=20)
EYE = dict(eye=(3, -31, 11), look=(0, 80, 40), lens=20)
if MODE in ("clay", "all"):
    snap("6_side.png", ALT); snap("7_eye.png", EYE)
if MODE in ("color", "all"):
    FOG = "#E9D9BC"
    pal = json.load(open(os.path.join(HERE, "palette.json")))
    clay(False)
    light(sun=(56, 38), power=3.6, sun_hex="#FFE2B0", sky="#8FB6DC", horizon=FOG, fill=.75)
    paint({k: (v[0], None, v[2]) for k, v in pal.items()}, fog=FOG, near=170, far=900)
    big = dict(size=(1600, 900), samples=24) if FULL else dict(size=(960, 540), samples=16)
    shot("color_gate.png", **VIEW, **big); shot("color_side.png", **ALT, **big); shot("color_courtyard.png", **EYE, **big)
    if FULL: save("floor1.blend")
if MODE == "look":        # quick close-ups while working
    clay(False); paint({k: (v[0], None, v[2]) for k, v in json.load(open(os.path.join(HERE, "palette.json"))).items()}, fog="#E9D9BC", near=170, far=900)
    for n, v in dict(king=dict(eye=(-62, -8, 14), look=(-98, 18, 18), lens=24), town=dict(eye=(4, -88, 20), look=(-60, -122, 17), lens=20), door=dict(eye=(10, 34, 14), look=(0, 90, 20), lens=24),
                     garden=dict(eye=(52, -30, 16), look=(104, 0, 16), lens=22), top=dict(eye=(0, -20, 118), look=(0, 10, 0), lens=12)).items(): shot("look_%s.png" % n, **v, size=(640, 360), samples=10)
