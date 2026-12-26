"""API example: shows the calls and their order. Do NOT copy its theme, palette or layout."""
import math, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from claykit import *; import claykit as C
from forms import *; from forms import at
import looks as K, bake
OUT = os.environ.get("OUT", "."); new()

# 1. LOOK: sun, one sunlit spot on the focal piece, haze, palette
VIEW = dict(eye=(-30, -84, 21), look=(2, 18, 17), lens=27)
K.AIR.update(sun=(38, -40), spots=[(0, 8, 46)], near="#7C8FD8", far="#F3CDB8", mist="#F6DCCB", mist_z=2, d=260, start=60)
sky = K.materials(dict(leaf=["#7A2F5C", "#D9553F", "#FFB44E"], leaf2=["#8A3A4E", "#E88A3A", "#FFD763"], core="#6A2B4C",
    grass=["#4F7A52", "#8A9E4A", "#C4B653", "#E9D476"], blades=["#5A7A50", "#A3A44C", "#EBD070"], rock=["#4A4A6E", "#6C6A8C", "#9A92A4", "#CDBFB8"],
    accent=["#1F5A62", "#2F8288", "#57AFA8", "#A6DCCB"], sky=["#3C5FC0", "#8E9BE0", "#F3CDB8", "#FFF1E2", "#B79CCB"], water=["#2C5FA0", "#5FB6C4"]), sky_seed=4)
K.sky_light(sky, turn=200, fill="#6C78EE", sun_hex="#FFE0B0", power=3.6, amount=.9)

# 2. GROUND: flat play space, terraces around it, a pond
S = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(max(0, min(1, (x - a) / (b - a))))
def height(x, y):
    n = noise.noise(Vector((x, y, 3)) * .03) * 3 + noise.noise(Vector((x, y, 0)) * .1); r = math.hypot(x, y - 6); rise = S(44, 120, r) * 34 * S(-70, 10, y) + n; k = rise / 7; f = k - math.floor(k)
    h = 2 + n * .3 + (math.floor(k) + S(.6, .95, f)) * 7 * S(40, 56, r); pond = S(34, 25, math.hypot(x * .8, y + 14) + n * 1.5); return h * (1 - pond) - 4 * pond
C.WATER[0] = 0; land(380, 2.2, height, "ground"); lake(120, 90, (0, -14), height)

# 3. KIT: everything goes through sculpt() or cards, nothing is a bare box
def gate_ring():
    seg = []
    for i in range(15):
        a = 24 * i
        if i in (4, 5): continue      # broken gap
        seg.append(around_ring(sculpt([block(8.4, 6, 7, "trim"), at(block(6, 7, 3, "trim"), (0, 0, 5))], .4, 2, .15, 4, 520, seed=i), 18, a))
        if i % 2 == 0: seg.append(around_ring(at(cutout([(0, -1.6), (1.3, 0), (0, 1.6), (-1.3, 0)], [], 1, "lamp", .2), (0, 0, 0)), 21, a, -3.5))
    base = sculpt([chunk(40, 22, 8, "rock", 5), at(chunk(18, 16, 11, "rock", 6), (-17, 2, 0)), at(chunk(16, 14, 9, "rock", 7), (17, -1, 0))], .8, 2, .6, 9, 2600)
    return seg + [base]
def around_ring(o, r, deg, y=0):
    a = math.radians(deg); o.rotation_euler = (0, a, 0); o.location = (math.sin(a) * r, y, 19 + math.cos(a) * r); return o
piece("ring", gate_ring())
for i in range(3): piece(f"tree{i}", tree(24 + i * 6, 24 + i * 5, 40 + i, ("leaf", "leaf2")[i % 2], limbs=5, cards=80), foot=.12)
for i, s in enumerate([(9, 8, 7), (13, 10, 12), (6, 5, 4)]): piece(f"stone{i}", [stone(*s, seed=i + 5, parts=4)])
piece("pebble", [stone(2, 1.7, 1.2, seed=3, parts=2, tris=150)]); piece("bush", bush(3)); piece("tuft", tuft(2.6, 1)); piece("flowers", flowers(2))
for i in range(2): piece(f"peak{i}", [peak(60, 190 + 50 * i, "peak", i + 8)])

# 4. PLACE, big to small. KEEP = view line and play space
KEEP.extend([(0, 8, 24)] + [(-30 + 30 * k / 6, -84 + 80 * k / 6, 9) for k in range(7)])
put("ring", 0, 14, 5, z=-1.5)      # its room was reserved with KEEP, so order is safe
for i, (x, y) in enumerate([(-44, 20), (44, 26), (-66, -14), (62, -16), (-30, 58), (28, 64), (72, 56), (-74, 58)]): put(f"tree{i % 3}", x, y, 2, yaw=i * 50, scale=.8 + .05 * (i % 4))
for i in range(7): a = math.radians(-60 + i * 20); put(f"peak{i % 2}", math.sin(a) * 560, math.cos(a) * 560, 2, z=-15, yaw=i * 77, scale=1 + .1 * (i % 3))
ring_area = lambda r0, r1: lambda r: (lambda a, q: (math.cos(a) * q, math.sin(a) * q))(r.uniform(0, 6.28), r.uniform(r0, r1))
ledges(["stone0", "stone1", "stone2"], 60, height, (-110, 110, -70, 120), seed=2)
scatter(["bush"], 40, ring_area(34, 100), 3, scale=(.7, 1.5), gap=.8, seed=3); scatter(["stone0", "stone2"], 22, ring_area(26, 44), 3, scale=(.4, 1), seed=4, sink=.2)
scatter(["tuft"], 700, ring_area(24, 95), 4, gap=.45, seed=5); scatter(["flowers"], 40, ring_area(28, 80), 4, seed=6); scatter(["pebble"], 50, ring_area(24, 50), 4, seed=7, sink=.2)

# 5. AIR LAYERS: mist between depth planes, light shafts, falling water
for x, y, z, w, h in [(-40, 50, 14, 110, 26), (50, 56, 14, 110, 28), (0, 110, 24, 200, 46)]: sheet("mist", w, h, (x, y, z), VIEW["eye"])
for x, y, w in [(-34, 34, 14), (30, 40, 10)]: sheet("ray", w, 110, (x, y, 36), VIEW["eye"], -30)

# 6. CLAY first, then color
clay(); shot(f"{OUT}/clay.png", samples=12, **VIEW); print(json.dumps(check())); clay(False)
shot(f"{OUT}/color.png", samples=24, **VIEW); K.grade(f"{OUT}/color.png"); print(K.style_check(f"{OUT}/color.png")); save(f"{OUT}/scene.blend")
if "--export" in sys.argv: print(bake.export(f"{OUT}/export"))
