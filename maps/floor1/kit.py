"""The kit for floor 1. Every piece is made only of blocks and cylinders,
so Blender and Roblox build exactly the same shapes. 1 unit = 1 stud, Z is up,
and the front of a piece faces -Y."""
import math, random
from claykit import *
from claykit import box as _box, cyl as _cyl

SHAPE = {}   # blender object name -> (kind, size)
PRIMS = {}   # piece name -> [(kind, size, matrix, material)]
OUT = []     # shapes waiting for the next kit() call

def _add(o, kind, size, mid):
    SHAPE[o.name] = (kind, size, mid); OUT.append(o); return o

def B(w, d, h, mat, at=(0, 0, 0), rot=(0, 0, 0)):
    return _add(_box(w, d, h, mat, at, rot), "block", (w, d, h), h / 2)

def C(r, h, mat, at=(0, 0, 0), rot=(0, 0, 0), n=20):
    return _add(_cyl(r, r, h, mat, at, rot, n), "cylinder", (r * 2, r * 2, h), h / 2)

def rows():
    """What was just built, as plain shapes."""
    bpy.context.view_layer.update()
    return [(SHAPE[o.name][0], SHAPE[o.name][1],
             o.matrix_world @ Matrix.Translation((0, 0, SHAPE[o.name][2])),
             o.data.materials[0].name.split(".")[0]) for o in OUT]

def kit(name, support=False, foot=.9):
    r = rows()
    pts = [o.matrix_world @ v.co for o in OUT for v in o.data.vertices]
    lo = [min(p[i] for p in pts) for i in range(3)]
    hi = [max(p[i] for p in pts) for i in range(3)]
    fix = Matrix.Translation((-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2]))
    PRIMS[name] = [(k, s, fix @ m, mat) for k, s, m, mat in r]
    objs = OUT[:]; OUT.clear()
    return piece(name, objs, hi[2] - lo[2], support=support, foot=foot)

# ---------- shared bits ----------
def arch(x, z, w, h, deep, mat, trim, y=0, n=7, top=None, fill=True):
    """A round opening w wide with its crown at z+h. Fills the corners up to top."""
    r = w / 2; spring = z + h - r; t = max(1.6, w * .11)
    for i in range(n):
        a = math.pi * (i + .5) / n; rr = r + t / 2
        B(2 * (r + t) * math.sin(math.pi / n / 2) * 1.08, deep + 1.2 + i % 2 * .12, t, trim,
          (x + math.cos(a) * r, y, spring + math.sin(a) * r),
          (0, 90 - math.degrees(a), 0))
    if fill:
        top = top or z + h + t
        for s in (-1, 1):       # stepped fill behind the ring
            for lo, hi_, inner in (((0, .4, 1), (.4, .7, .917), (.7, .88, .714), (.88, 1, .475)) if n > 5 else ((0, .7, 1), (.7, 1, .714))):
                inner = inner / math.cos(math.pi / n / 2) + .045     # stay behind the ring's flat pieces
                w2 = r + t * .6 - r * inner
                B(w2, deep - .2, r * (hi_ - lo), mat,
                  (x + s * (r * inner + w2 / 2), y, spring + r * lo))
        B(w + t * 1.2, deep - .1, top - z - h - .2, mat, (x, y, z + h + .2))

def vines(x, y, z, w, n, seed, long=16):
    g = random.Random(seed)
    for i in range(n):
        l = g.uniform(.35, 1) * long
        B(g.uniform(1.2, 2.6), .7, l, "vine", (x + g.uniform(-w, w) / 2, y - g.uniform(0, .5), z - l))

def crenels(w, z, y, d, mat, n, h=3):
    """Stepped Babylonian teeth."""
    s = w / n
    for i in range(n):
        x = -w / 2 + s * (i + .5)
        B(s * .62, d, h * .55, mat, (x, y, z)); B(s * .3, d, h * .45, mat, (x, y, z + h * .55))

# ---------- the kit ----------
H = 120          # floor to ceiling
BAYS, R = 28, 170
BAY = 2 * R * math.tan(math.pi / BAYS) + 1.2

def wall(name, broken=0, vine=0, spout=False, seed=1):
    g = random.Random(seed); w = BAY; deep = 9; pier = 8.5
    for s in (-1, 1):
        B(pier, deep, 46, "stone", (s * (w - pier) / 2, 0, 0))
        B(pier + 1.5, deep + 3, 5, "stone_dark", (s * (w - pier) / 2, 0, 0))
    arch(0, 0, w - 2 * pier, 42, deep, "stone", "stone_light", top=50)
    for s in (-1, 1): B(pier, deep, 4, "stone", (s * (w - pier) / 2, 0, 46))
    B(w, deep + 3, 2.5, "stone_light", (0, 0, 50))
    B(w, deep + .8, 5, "glaze", (0, 0, 52.5))
    for i in range(4): B(3, deep + 1.6, 2, "gold", (-w * .375 + i * w / 4, 0, 54), (0, 45, 0))
    B(w, deep + 2, 1.5, "stone_light", (0, 0, 57.5))
    for i, x in enumerate((-w / 4, w / 4)):           # gallery of two arches
        if broken and i == 0:
            for k, hh in enumerate((26, 17, 9)):
                B(3.4, deep - 1, hh * g.uniform(.8, 1.1), "brick", (-w / 2 + 2 + k * 3.4, 0, 59))
            continue
        for s in (-1, 1): B(4, deep - 1, 28, "brick", (x + s * (w / 4 - 2), 0, 59))
        arch(x, 59, w / 2 - 8, 25, deep - 1, "brick", "stone_light", n=5, top=87)
    if not broken:
        B(w, deep + 2, 2, "stone_light", (0, 0, 87))
        B(w, deep - 2, 31, "brick", (0, .5, 89))
        for i in range(3): B(5, 1, 20, "shade", (-w / 3 + i * w / 3, -(deep - 2) / 2 + .3, 94))
    else:
        B(w / 2 + 2, deep + 2, 2, "stone_light", (w / 4 - 1, 0, 87))
        for k, hh in enumerate((31, 31, 22)): B(w / 6, deep - 2, hh, "brick", (w / 2 - w / 12 - k * w / 6, .5, 89))
    if vine: vines(0, -deep / 2 - 1.8, 51, w * .8, vine, seed, 26); vines(4, -deep / 2 - .6, 88, w * .7, vine, seed + 9, 24)
    if spout:
        B(12, 13, 5, "stone_dark", (0, -6, 58))
        B(8, 1.5, 61, "water", (0, -12.6, 2.4)); B(8, 13, 1.2, "water", (0, -6.5, 62.6))
    return kit(name)

def tree(name, seed, h=20, spread=8):
    g = random.Random(seed)
    B(2.4, 2.4, h * .6, "bark", (0, 0, 0), (0, 0, 20)); B(4, 3.6, 1.8, "bark", (0, 0, 0), (0, 0, 50))
    B(1.4, 1.4, h * .4, "bark", (0, 0, h * .32), (38, 0, 30)); B(1.3, 1.3, h * .38, "bark", (0, 0, h * .36), (-34, 0, 75))
    for i in range(6):
        a = i * 2.4; r = spread * (.5 if i else 0); s = spread * g.uniform(.75, 1.15)
        B(s, s, s * .62, "leaf" if i % 2 else "leaf_light",
          (math.cos(a) * r, math.sin(a) * r, h * .5 + (h * .22 if i == 0 else g.uniform(0, h * .16))),
          (g.uniform(-9, 9), g.uniform(-9, 9), g.uniform(0, 90)))
    return kit(name, foot=.12)

def palm(name, seed, h=22, lean=3):
    g = random.Random(seed); x = 0
    for i in range(4):
        B(1.9 - i * .2, 1.9 - i * .2, h / 4 + .6, "bark", (x, 0, i * h / 4), (0, lean * (i + .5), i * 22))
        x += math.sin(math.radians(lean * (i + .5))) * h / 4
    for i in range(8):
        a = i * 45 + g.uniform(-9, 9); c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        m = "leaf_light" if i % 2 else "leaf"
        B(2.2, 4.6, .5, m, (x + c * 2.1, s * 2.1, h + 1), (30, 0, a - 90))
        B(2, 4.6, .45, m, (x + c * 5.9, s * 5.9, h + 1.7), (-14, 0, a - 90))
        B(1.4, 3.6, .4, m, (x + c * 9.2, s * 9.2, h - .1), (-48, 0, a - 90))
    B(1.8, 1.8, 1.3, "fruit", (x, 0, h - 1.2), (0, 0, 30))
    return kit(name, foot=.1)

def house(name, w, d, h, awn, up=0, seed=1):
    g = random.Random(seed)
    B(w, d, h, "plaster", (0, 0, 0)); B(w + 1, d + 1, 1.2, "stone_dark", (0, 0, 0))
    for s in (-1, 1):
        B(w + .8, 1, 1.6, "plaster", (0, s * (d / 2 - .1), h)); B(1, d - 1.2, 1.6, "plaster", (s * (w / 2 - .1), 0, h))
    B(3.6, .8, 7, "shade", (-w * .2, -d / 2 - .1, 1.2)); B(4.8, 1.2, .8, "wood", (-w * .2, -d / 2 - .2, 8.2))
    B(2.6, .6, 2.6, "shade", (w * .24, -d / 2 - .1, h * .55))
    for i in range(4): B(.6, 1.8, .6, "wood", (-w * .36 + i * w * .24, -d / 2 - .8, h - 1.4))
    B(w * .55, 5, .4, awn, (-w * .16, -d / 2 - 2.4, 8.7), (14, 0, 0))
    for s in (-1, 1): B(.5, .5, 8.4, "wood", (-w * .16 + s * w * .24, -d / 2 - 4.4, 0))
    if up:
        B(w * .55, d * .7, up, "plaster", (w * .18, d * .1, h)); B(w * .55 + 1, d * .7 + 1, .9, "glaze", (w * .18, d * .1, h + up))
        B(2.4, .6, 3.2, "shade", (w * .18, -d * .25 - .1, h + up * .35))
    return kit(name)

def column(name, h, broken=False):
    B(6, 6, 1.6, "stone_dark"); C(2.1, h, "stone", (0, 0, 1.6), n=14)
    if broken:
        B(3, 2.4, 1.6, "stone", (.4, 0, h + 1.1), (12, 14, 20))
    else:
        B(5, 5, 1.2, "glaze", (0, 0, h + 1.6)); B(6.4, 6.4, 1.6, "stone_light", (0, 0, h + 2.8))
    return kit(name)

def build_kit():
    wall("wall_a", seed=2); wall("wall_vines", vine=7, seed=3)
    wall("wall_broken", broken=1, vine=4, seed=5); wall("wall_spring", vine=5, spout=True, seed=8)

    # A root of the tree that split the floor above, arching down to the ground.
    n = 15; g = random.Random(4)
    for i in range(n):
        a, b = math.pi * i / n * .93, math.pi * (i + 1) / n * .93
        p, q = [Vector((-math.cos(t) * 30, math.sin(t * 2) * 4, math.sin(t) * 44)) for t in (a, b)]
        d = q - p; rot = d.to_track_quat("Z", "Y").to_euler(); s = 6.6 - 3.8 * i / n
        B(s, s * .9, d.length + 1.4, "bark", p, [math.degrees(v) for v in rot])
        if i in (3, 5, 6, 8, 10):
            B(s * 1.7, s * 1.5, 1.6, "moss", (p + q) / 2 + Vector((0, 0, s * .35)), (g.uniform(-8, 8), 0, g.uniform(0, 40)))
    vines(2, 2, 42, 26, 9, 4, 15)
    kit("root_arch", foot=.95)

    # Head of a fallen builder-king, sunk to the chin.
    B(17, 16, 20, "stone", (0, 0, 9)); B(18.4, 17, 4, "stone_light", (0, 0, 25))
    for s in (-1, 1):
        B(5, 1, 3, "shade", (s * 4.2, -7.8, 19.6)); B(2.2, 1.4, 1.8, "glaze", (s * 4.2, -7.9, 19.9)); B(6, 2.4, 1.5, "stone_light", (s * 4.2, -8.2, 22.8), (0, s * -7, 0))
        B(2, 5, 6, "stone_light", (s * 9.1, 0, 17)); B(3, 12, 14, "stone_dark", (s * 8.6, 3, 9))
    B(3.2, 4, 6.4, "stone_light", (0, -8.4, 15.6)); B(6.4, 1.6, 1.3, "stone_dark", (0, -8.2, 13.2))
    for r_ in range(4):
        for i in range(5):
            B(2.7, 3.2, 3.4, "stone_dark" if (r_ + i) % 2 else "stone", (-5.8 + i * 2.9, -7.6 - (r_ % 2) * .4, r_ * 3.1))
    B(15, 15, 5, "glaze", (0, 0, 29)); B(12, 12, 4, "stone", (0, 0, 34)); B(8.5, 8.5, 4, "glaze", (1, 0, 38))
    B(12, 9, 1.4, "moss", (-3, 3, 33.6)); vines(-7.6, -9.3, 27, 3, 3, 3, 13); vines(7, -9, 28, 3, 2, 5, 7)
    kit("fallen_king")

    # Stepped hanging garden.
    for i, (s, z) in enumerate(((44, 0), (32, 9), (20, 18))):
        B(s, s, 8, "brick", (0, 0, z)); B(s + 1.6, s + 1.6, 1.4, "stone_light", (0, 0, z + 8))
        B(s - 3, s - 3, .8, "moss", (0, 0, z + 9.3))
        for k in range(4):
            a = k * 90
            for u in (-1, 0, 1):
                p = Matrix.Rotation(math.radians(a), 3, "Z") @ Vector((u * s * .3, -s / 2 - .2, 0))
                if k or u: B(s * .16, .8, 5.4, "shade", (p.x, p.y, z + 1), (0, 0, a))
        vines(0, -s / 2 - 1, z + 9, s * .95, 7, i, 7)
    for i in range(18): B(6, 1.7, 1.5 * (i + 1), "stone", (0, -46 + i * 1.7 - .8, 0))
    kit("hanging_garden", support=True)

    house("house_a", 18, 15, 13, "cloth_red", seed=1); house("house_b", 14, 16, 11, "cloth_blue", up=9, seed=2)
    house("house_c", 22, 14, 12, "cloth_gold", up=8, seed=3); house("house_d", 13, 13, 17, "cloth_red", seed=4)
    column("column", 20); column("column_broken", 9, True); column("column_stump", 4.5, True)

    for s in (-1, 1): B(5, 5, 15, "stone", (s * 9.5, 0, 0)); B(6.4, 6.4, 1.8, "stone_dark", (s * 9.5, 0, 0))
    arch(0, 0, 14, 20, 4.4, "stone", "stone_light", top=23); B(20, 5.6, 1.6, "stone_light", (1, 0, 23)); vines(4, -2.9, 24, 14, 5, 6, 9)
    kit("ruin_arch")
    for i, h in enumerate((11, 13, 9, 6, 3)): B(4.4, 3, h, "stone" if i % 2 else "brick", (-9 + i * 4.4, 0, 0))
    B(9, 3.6, 1, "moss", (-6.6, 0, 11.2), (0, 3, 0)); B(4, 3.4, 2.6, "stone", (13, -2, 0), (0, 0, 25))
    kit("ruin_wall")
    tree("tree_a", 1); tree("tree_b", 5, 26, 10); tree("tree_c", 8, 15, 7)
    palm("palm_a", 1); palm("palm_b", 2, 28, 5)
    for awn, nm in (("cloth_red", "stall_a"), ("cloth_gold", "stall_b")):
        for x in (-4, 4):
            for y in (-3, 3): B(.5, .5, 7.4 if y < 0 else 8.6, "wood", (x, y, 0))
        for i in range(4): B(2.5, 8, .35, awn if i % 2 else "plaster", (-3.75 + i * 2.5, 0, 7.8), (9, 0, 0))
        B(8, 3, 2.8, "wood", (0, -1.6, 0))
        for i in range(4): B(1.4, 1.8, .9, "fruit" if i % 2 else "leaf_light", (-3 + i * 2, -1.6, 2.8))
        kit(nm)

    # Bridge: walkable, 12 wide, spans 36 along Y.
    for y in (-9, 9): B(15, 5, 12, "stone_dark", (0, y, -9)); 
    for i in range(9):
        y = -16 + i * 4; z = 2.4 * math.cos((i - 4) / 4 * math.pi / 2)
        B(13, 4.05, 3, "stone", (0, y, z)); 
        for s in (-1, 1): B(1.6, 4, 3.9, "stone_light", (s * 6.4, y, z + 2.9))
    for y in (-17, 17):
        for s in (-1, 1): B(2.6, 2.6, 8.4, "stone", (s * 6.6, y, 0)); B(1.6, 1.6, 1.8, "lamp", (s * 6.6, y, 8.4)); B(3, 3, .7, "glaze", (s * 6.6, y, 10.2))
    kit("bridge", support=True)

    # small
    for nm, sz, sd in (("rock_a", 5, 1), ("rock_b", 3.4, 7), ("rubble", 4, 12)):
        g = random.Random(sd)
        for i in range(3):
            k = sz * (1 - i * .28)
            B(k, k * .8, k * .62, "brick" if nm == "rubble" else "rock", (g.uniform(-1, 1) * sz * .5 * (i > 0), g.uniform(-1, 1) * sz * .5 * (i > 0), 0),
              (g.uniform(-10, 10), g.uniform(-10, 10), g.uniform(0, 90)))
        kit(nm, foot=.4)
    for nm, sd, m in (("bush_a", 2, "leaf"), ("bush_b", 6, "leaf_light")):
        g = random.Random(sd)
        for i in range(3): B(3.4 - i * .7, 3.2 - i * .6, 2.4 - i * .3, m if i else "leaf", (i * 1.5 - 1, g.uniform(-1, 1), 0), (g.uniform(-8, 8), 0, g.uniform(0, 90)))
        kit(nm, foot=.4)
    for i in range(3): B(.6, .3, 2.2 + i % 2, "grass_tuft", (math.cos(i * 1.7) * .7, math.sin(i * 1.7) * .7, 0), (12, 0, i * 97))
    kit("tuft", foot=.3)
    for i in range(3): B(.25, .25, 1.5, "grass_tuft", (i - 1, (i % 2) * .8, 0)); B(.9, .9, .5, "flower" if i % 2 else "flower_b", (i - 1, (i % 2) * .8, 1.5), (0, 0, i * 30))
    kit("flowers", foot=.3)
    for i in range(6): B(.4, .4, 4 + (i * 7 % 3), "grass_tuft", ((i % 3) * .9 - .9, (i // 3) * 1.1, 0), (0, (i % 3 - 1) * 7, 0))
    for i in (0, 4): B(.7, .7, 1.4, "bark", ((i % 3) * .9 - .9, (i // 3) * 1.1, 4))
    kit("reeds", foot=.3)
    C(1.1, 2, "pot", (0, 0, .4), n=12); C(.7, .5, "pot", (0, 0, 0), n=12); C(.6, .8, "pot", (0, 0, 2.4), n=12); C(.85, .35, "pot", (0, 0, 3.2), n=12)
    kit("jar", foot=.4)
    B(3, 3, 2.8, "wood"); B(3.3, .5, .5, "bark", (0, -1.45, 2.4)); B(2, 2, 1.9, "wood", (.4, .2, 2.8), (0, 0, 25)); kit("crates")
    B(2.2, 2.2, 1, "stone_dark"); B(1, 1, 6, "stone", (0, 0, 1)); B(1.7, 1.7, 1.8, "lamp", (0, 0, 7)); B(2.6, 2.6, .6, "glaze", (0, 0, 8.8)); kit("lamp_post")
    C(2.1, 5, "stone", (0, 0, 2.1), (90, 0, 0), n=14); B(5, 3, .8, "moss", (0, -2.5, 3.8), (0, 0, 8)); kit("fallen_drum", foot=.3)
    B(.5, .5, 12, "wood"); B(3.4, .4, .4, "wood", (1.5, 0, 11.2)); B(3, .25, 7, "glaze", (1.7, 0, 4)); B(1.5, .4, 1.5, "gold", (1.7, 0, 6.8), (0, 45, 0)); kit("banner", foot=.1)
    great_stair()

def great_stair():
    """The way up: one ramp winding three times round a core to the next floor."""
    turn, turns, base, tip = 48, 3, 39, 20
    N = turn * turns; top = H - 3
    C(tip - 4, H, "brick", n=28)
    for k in range(N):
        f = k / N; r = base - (base - tip) * f; a = math.radians(-90 + 24 + 360 * k / turn)
        z = 3 + (top - 3) * (k + 1) / N; low = max(0, z - (top - 3) / turns - 3)
        w = 2 * math.pi * r / turn * 1.09; c, s = math.cos(a), math.sin(a); yaw = math.degrees(a) + 90
        d = 10 if low else r - tip + 6
        m = "brick" if k // turn % 2 == 0 else "stone_warm"
        B(w, d, z - low, m, (c * (r - d / 2), s * (r - d / 2), low), (0, 0, yaw))
        if k % 2 == 0: B(w * 1.25, 1.2, 2.6 if k % 4 else 3.8, "stone_light", (c * (r - .3), s * (r - .3), z - .4), (0, 0, yaw))
        if k % 4 == 1 and z > 12:                     # arcades, two storeys a turn
            for lev in (0, 1):
                zz = z - 10 - lev * 17; hh = 10
                if zz < 11: continue
                B(w * 1.7, .8, hh - 2, "shade", (c * r, s * r, zz - hh + 2), (0, 0, yaw))
                B(w * 1.15, .8, 1.6, "shade", (c * r, s * r, zz), (0, 0, yaw))
                B(w * 2.2, 1.6, 1, "stone_light", (c * r, s * r, zz - hh + 1), (0, 0, yaw))
        if k % 2 == 0 and z > 8: B(w * 2.06, .7, 1.8, "glaze", (c * (r + .05), s * (r + .05), z - 5), (0, 0, yaw))
    # Gate: blue glazed towers either side of a lit door.
    y = -base - 4
    for s in (-1, 1):
        B(13, 16, 44, "glaze", (s * 17, y + 2, 0)); B(14.4, 17.4, 4, "stone_light", (s * 17, y + 2, 0))
        for z in (13, 24, 35): B(13.8, 16.8, 1.2, "gold", (s * 17, y + 2, z))
        for z in (18, 29.5):
            for u in (-3.2, 3.2): B(2.4, 1, 2.4, "gold", (s * 17 + u, y - 6, z), (0, 45, 0))
        for u in (-1, 0, 1):
            for v in (-1, 1): B(2.9, 3, 3, "glaze", (s * 17 + u * 4.8, y + 2 + v * 6.4, 44)); B(1.4, 2.9, 1.8, "gold", (s * 17 + u * 4.8, y + 2 + v * 6.4, 47))
    for s in (-1, 1): B(3, 11, 24, "glaze", (s * 9.4, y + 3, 0))
    arch(0, 0, 16, 26, 10, "glaze", "gold", y=y + 3, n=9, top=36)
    for i in range(5): B(2.9, 3, 2.6, "glaze", (-8.6 + i * 4.3, y - .4, 36))
    B(16, 1, 26.5, "door", (0, y + 7, 0))
    for i in range(4): B(30 - i * 2, 2.4, .75 * (i + 1), "stone_light", (0, y - 12 + i * 2.4, 0))
    B(15.8, 15, 3, "stone_light", (0, y + .2, 0))
    kit("great_stair", support=True)
