"""Regular tower floor (a fight): Volcanic Foundry, "furnace lanes".
A dead dragon is chained around the black iron forge that melts its bones. Its open jaws are the way up.
Run: python build.py [clay|color|final] [arrival plaza side]. Needs `pip install bpy`. Pictures go to out/."""
import os, sys, math, random, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from claykit import *; import claykit as C
from forms import *; from forms import at
import looks as K, bake, tex
import numpy as np
OUT = os.path.join(HERE, "out"); os.makedirs(OUT, exist_ok=True)
MODE = sys.argv[1] if len(sys.argv) > 1 else "clay"
new()

# ---------- look: night-dark iron, bone, and lava as the main light ----------
VIEW = dict(eye=(-25, -96, 13), look=(4, 40, 33), lens=23)
PLAZA = dict(eye=(3, -33, 7.5), look=(-1, 40, 25), lens=20)
SIDE = dict(eye=(80, -64, 50), look=(-6, 30, 12), lens=26)
K.AIR.update(sun=(40, -42), spots=[(0, 66, 60), (0, 0, 30)], near="#4A2358", far="#D9562E", mist="#FF8A45", mist_z=0, mist_max=.30, start=95, d=560, cool="#5C58C8")
sky = K.materials(dict(
    rock=["#1E1838", "#3A2C52", "#5E4560", "#96707A"], grass=["#2B1E3E", "#4A3048", "#6E4650", "#A06A5C"], bark=["#150F22", "#2A1D33", "#46303F", "#6E4C50"],
    wall=["#171529", "#2C2A47", "#474664", "#7F7F9C"], trim=["#1D1A30", "#3A3552", "#5D5670", "#A08F96"], accent=["#4A0F22", "#8A1E28", "#C43A2A", "#F27A3E"],
    metal=["#5E2F1E", "#96522A", "#C98040", "#F5BE72"], blades=["#4A1E33", "#8A3A34", "#D0703C"], leaf=["#2A1430", "#5A2438", "#A8443A"],
    flower=["#8A1E28", "#E8602E", "#FFC060"], lamp="#FF8A2A", dark="#0D0A18", core="#1A1226", water=["#FF5A14", "#FFD257"], sky=["#160E33", "#4A1B52", "#A8382E", "#C2563A", "#2E1748"]), sky_seed=5)
def rivets(a, rows, per):
    """rivet heads along the seams of a plate texture"""
    n = a.shape[0]; y, x = np.mgrid[0:n, 0:n] / n; fy = (y * rows) % 1; k = 6 * per; fx = (x * k) % 1
    d = np.hypot((fx - .5) / k, (np.minimum(fy, 1 - fy) - .13) / rows) * k; dot = np.clip((.3 - d) * 9, 0, 1)[..., None]; hi = np.clip((.2 - np.hypot(fx - .42, 0 * fx)) * 0 + dot[..., 0] * (fx < .5), 0, 1)[..., None]
    return np.clip(a * (1 - .35 * dot) + .22 * hi, 0, 1)
IRON = ["#161A2E", "#2A3046", "#474F66", "#98A2B8"]
K.solid("wall", K.image("t_iron", rivets(tex.brick(512, IRON, 2, rows=4, per=2, gap=.03), 4, 2)), .06, shade="#7A2A3E", amount=.35, edge=.9)
K.solid("trim", K.image("t_iron2", tex.rock(512, ["#171A2C", "#2F3348", "#555A6E", "#A8A6AC"], 6)), .12, shade="#8A2E34", amount=.3, edge=1)
K.solid("deck", K.image("t_deck", rivets(tex.brick(512, ["#22263A", "#454A5E", "#6E7182", "#B4AEB0"], 9, rows=4, per=3, gap=.03), 4, 3)), .07, amount=0, edge=.9)
K.solid("bone", K.image("t_bone", tex.rock(512, ["#5E5A78", "#A7A29E", "#DAD2BC", "#FFF8E2"], 21)), .07, shade="#5A50A8", amount=.7, edge=1)
crack = tex.water(512, 8); lava = tex.ramp(np.clip(tex.fbm(512, 4, 3, 4) * .62 + crack * .7, 0, 1), ["#5A0F1E", "#D8330F", "#FF8A1C", "#FFF0A0"])
K.solid("water", K.image("t_lava", lava), .022, amount=0, edge=0, glow=1.9)      # claykit's lake, filled with lava
a_, e_ = tex.falls(512, 3); f_ = np.ones((512, 512, 4), np.float32); f_[..., :3] = tex.ramp(a_, ["#E8400F", "#FF8A20", "#FFE07A"]); f_[..., 3] = np.clip(e_ * (.75 + a_), 0, 1)
K.alpha_glow("falls", K.image("t_lavafall", f_), "#FFFFFF", 1.5)
K.flat("lamp", "#FF8420", 2.4); K.solid("gate", K.image("t_gate", tex.ramp(np.clip(tex.fbm(512, 3, 8, 4) * .75 + tex.water(512, 4) * .5, 0, 1), ["#7A1408", "#E0480E", "#FF9A28", "#FFF2B0"])), .05, amount=0, edge=0, glow=1.7); K.flat("eye", "#FF3A14", 4); K.flat("oil", "#120E22")
K.sky_light(sky, turn=35, fill="#5C74E8", power=3.4, amount=1.45, sun_hex="#FFC79A", below="#D0482A")

# ---------- ground: a canyon full of lava ----------
S = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(max(0, min(1, (x - a) / (b - a))))
ISLES = [(-54, 26, 13, 5), (56, 30, 13, 6), (-60, -30, 12, 4), (54, -40, 11, 3), (-46, 62, 16, 9), (48, 64, 16, 9)]
def height(x, y):
    n = noise.noise(Vector((x, y, 3)) * .035) * 3 + noise.noise(Vector((x, y, 0)) * .11); z = -8 + n * .5
    def isle(cx, cy, r, h, z, flat=.55):
        d = math.hypot(x - cx, y - cy) + n * 1.8; return max(z, -8 + (h + 8 + n * .35) * S(r * 1.35, r * flat, d))
    for c in ISLES: z = isle(*c, z)
    z = isle(0, 96, 58, 11, z, .85)
    if abs(x) < 15 and 20 < y < 58: z = min(z, max(-1.5, (y - 27) * .46 - 1.5) + 9 * S(10.5, 15, abs(x)))
    shore = S(-72, -88, y + n * 1.6 + .0016 * x * x); z = max(z, -8 + (12.5 + n * .5) * shore)
    side = abs(x + 10 * math.sin(y * .02)) + n * 4; rise = max(S(78, 150, side) * S(-150, -60, y) * 74, S(190, 260, y + n * 4) * 40); k = rise / 14; f = k - math.floor(k)
    return max(z, -8 + (math.floor(k) + S(.62, .95, f)) * 14 + n) if rise > .5 else z
C.WATER[0] = 0

# ---------- graybox ----------
gray("shore", 0, -96, 26, 26, .4, z=4.4, walk=True); gray("bridge", 0, -54, 13, 62, 1, z=1, walk=True); gray("deck", 0, 0, 54, 54, 1, z=.4, walk=True)
gray("steps", 0, 40, 20, 24, 1, z=5, walk=True); gray("skull_box", 0, 92, 104, 90, 92, z=10.2)
if MODE in ("clay", "final"):
    clay()
    for o in bpy.data.collections["0_graybox"].objects: o.hide_render = False
    shot(f"{OUT}/graybox.png", **VIEW, size=(960, 540), samples=8); clay(False)

# ---------- kit: the dragon ----------
def ell(x, y, z, rx, ry, rz, m, rot=(0, 0, 0)):
    return at(turned([(max(.01, math.sin(math.pi * i / 14)), -math.cos(math.pi * i / 14)) for i in range(15)], m, 22), (x, y, z), rot, (rx, ry, rz))
def cut(o, tools):
    """carve holes, for eye sockets and nostrils"""
    for t in tools: d = o.modifiers.new("b", "BOOLEAN"); d.operation = "DIFFERENCE"; d.solver = "EXACT"; d.object = t
    bpy.context.view_layer.update(); bake_mods(o)
    for t in tools: bpy.data.objects.remove(t)
    return o
def fang(x, y, z, l, r, m="bone", up=False, lean=0):
    s = 1 if up else -1; return sweep([(x, y, z - s * 1.2), (x + lean * .3, y - l * .05, z + s * l * .45), (x + lean, y - l * .22, z + s * l)], [r, r * .72, .06], m, 8)
def skull():
    W = [ell(0, 14, 31, 15.5, 16, 11.5, "bone"), ell(0, 0, 25, 8.2, 15, 5.6, "bone", (16, 0, 0)), ell(0, -13, 20.6, 5.6, 6, 4, "bone")]
    W += [sweep([(0, -16, 22), (0, -20, 19.4), (0, -20.6, 14)], [2.6, 1.9, .1], "bone"), sweep([(0, -15, 24.5), (0, -7, 28.6), (0, 0, 34), (0, 10, 42), (0, 24, 43)], [.7, 1.1, 1.5, 2.2, 2], "bone")]   # beak and crest
    for s in (-1, 1):
        W += [sweep([(s * 1.8, -4.5, 30.6), (s * 7, -5, 34), (s * 14.5, 0, 39.5), (s * 22, 10, 47)], [1.5, 2.7, 3.2, .3], "bone"),    # angry brow
              sweep([(s * 12, 7, 22), (s * 8.8, -5, 19.4), (s * 4.8, -15, 17.6)], [3, 2.6, 2.1], "bone"),                             # the gum the fangs hang from
              sweep([(s * 8.5, -4, 24.6), (s * 14.5, 3, 25), (s * 17.5, 14, 20), (s * 17, 19, 12), (s * 15.5, 19, 5)], [1.5, 2.6, 3.6, 3.8, 3.4], "bone"),
              sweep([(s * 15.5, 20, 6), (s * 14.5, 8, 3.2), (s * 12.5, -6, 2), (s * 10.5, -17, 2.6), (s * 8.8, -22, 4.4)], [3.6, 3.1, 2.8, 2.4, 1.7], "bone")]   # lower jaw, split so players walk between
        for i in range(5): W.append(sweep([(s * (15 + i * .8), 14 + i * 3, 38 - i * 5.5), (s * (24 + i), 17 + i * 3, 43 - i * 7), (s * (32 + i), 21 + i * 4, 49 - i * 9)], [2.2, 1.4, .1], "bone", 8))       # frill spikes
    b = sculpt(W, .5, 1, .28, 7, 8200, seed=4)
    b = cut(b, [ell(s * 8.4, -1.5, 30, 4.7, 7.5, 3.1, "bone", (0, s * -26, 0)) for s in (-1, 1)] + [ell(s * 2.5, -17.5, 22.6, .9, 2.4, 1.3, "bone", (25, 0, s * 20)) for s in (-1, 1)] + [ell(s * 15.5, 7, 30, 3, 5, 2.6, "bone") for s in (-1, 1)])
    P = [b] + [ell(s * 8.2, 3.6, 30, 2.5, 1.8, 1.9, "eye") for s in (-1, 1)]
    T = []
    for s in (-1, 1):
        for i in range(8): t = i / 7; T.append(fang(s * (11.8 - 7 * t), 6 - 21 * t, 20 - 3.6 * t, (4.5, 4, 5.4, 4.2, 6.4, 5, 9, 4.4)[i], 1.15 + .35 * (i == 6)))
        for i in range(6): y = 5 - i * 4.4; T.append(fang(s * (13.8 - i * .72), y, 4.5 - .1 * i, (3.4, 4.6, 3.6, 5, 4, 7.5)[i], 1.1, up=True, lean=s * .4))
    P.append(sculpt(T, .27, 1, .05, 3, 2800))
    for s in (-1, 1):                          # horns: swept back, up, then forward
        P.append(sculpt([sweep([(s * 12, 20, 36), (s * 22, 28, 43), (s * 31, 30, 53), (s * 34, 22, 63), (s * 31, 10, 69)], [4.6, 4, 3.1, 1.9, .15], "trim", 12)] + [at(turned([(4.5 - i * .75, -.5), (4.9 - i * .78, 0), (4.5 - i * .75, .5)], "trim", 14), ((s * (16.5 + i * 7.5)), 24 + i * 3, 39.5 + i * 7), (0, s * (52 - i * 9), 0)) for i in range(3)], .5, 1, .15, 4, 1500))
    P += [at(cutout(arch(0, 27, 20), [], .6, "gate", .1), (0, 13, 0)), at(block(30, 1, 23, "dark"), (0, 15, 0))]
    P.append(sculpt([block(24, 42, 1.3, "trim")], .4, 1, .1, 5, 500)); P[-1].location = (0, -3, -.4)
    return P
piece("skull", skull(), support=False)
def claw(seed):
    """a hand of bone gripping the edge of the arena"""
    W = [sweep([(0, 24, 14), (0, 14, 13), (0, 7, 9)], [2.7, 1.8, 2.9], "bone", 10), ell(0, 5, 8, 6.4, 4, 3, "bone")]
    for i, x in enumerate((-5.4, -1.8, 1.9, 5.4)):
        l = (8, 10, 9.6, 7.6)[i]; W += [sweep([(x * .8, 4, 8), (x * 1.15, -1, 11.5), (x * 1.3, -l * .62, 9.4)], [1.35, .8, 1.35], "bone"), sweep([(x * 1.3, -l * .62, 9.4), (x * 1.38, -l * .95, 5.6), (x * 1.4, -l * 1.0, 2.6)], [1.3, .75, 1.05], "bone")]
    P = [sculpt(W, .42, 2, .16, 4, 3200, seed=seed)]
    P.append(sculpt([sweep([(x * 1.4, -l, 3), (x * 1.44, -l * 1.12, .8), (x * 1.44, -l * 1.06, -2.4)], [1.35, .95, .06], "trim", 8) for x, l in zip((-5.4, -1.8, 1.9, 5.4), (8, 10, 9.6, 7.6))], .28, 1, .05, 3, 700))
    P.append(at(turned([(3.4, 0), (4.4, .4), (4.4, 3.2), (3.4, 3.6)], "wall", 18), (0, 16, 13.2), (90, 0, 0)))    # shackle
    return P
piece("claw", claw(2), support=False)
def wing(s):
    J = [(0, 0, 0), (s * 22, 8, 42), (s * 40, 4, 66)]; P = []; W = [sweep(J[:2], [3.4, 2.4], "bone", 12), sweep(J[1:], [2.6, 1.9], "bone", 12), ell(*J[1], 4.6, 4, 4.6, "bone"), ell(*J[2], 3.6, 3.2, 3.6, "bone")]
    tips = [(s * 58, -6, 98), (s * 92, 0, 84), (s * 104, 4, 52), (s * 92, 6, 20)]; mids = []
    for x, y, z in tips:
        a = Vector(J[2]); b = Vector((x, y, z)); m = a.lerp(b, .5) + Vector((s * 3, 0, 7)); mids.append(m); W.append(sweep([a, a.lerp(m, .5) + Vector((0, 0, 1.6)), m, m.lerp(b, .55) + Vector((0, 0, 1)), b], [2, 1.5, 1.4, .9, .1], "bone", 8))
    P.append(sculpt(W, .9, 1, .25, 7, 4200, seed=5)); bm = bmesh.new(); g = random.Random(7)          # rags of wing skin
    for (a0, a1, t0) in ((1, 2, .94), (2, 3, .82), (0, 1, .7)):
        A = [Vector(J[2]), mids[a0], Vector(tips[a0])]; B = [Vector(J[2]), mids[a1], Vector(tips[a1])]
        q = lambda P3, t: P3[0].lerp(P3[1], t * 2) if t < .5 else P3[1].lerp(P3[2], t * 2 - 1); N = 9; R = []
        for i in range(N + 1):
            u = i / N; e = t0 * (.62 + .38 * abs(2 * u - 1) ** 1.4) - (g.uniform(0, .26) if i % 2 else 0); R.append([bm.verts.new(q(A, .1 + (e - .1) * k / 5).lerp(q(B, .1 + (e - .1) * k / 5), u) + Vector((0, math.sin(u * 3.14) * 4, 0))) for k in range(6)])
        for i in range(N):
            for k in range(5): bm.faces.new((R[i][k], R[i + 1][k], R[i + 1][k + 1], R[i][k + 1]))
    P.append(obj(bm, "accent")); return P
piece("wing_l", wing(-1), support=False); piece("wing_r", wing(1), support=False)

# ---------- kit: the forge ----------
def spire(x, y, z, r, h, m="trim"): return at(turned([(r, 0), (r * .8, h * .08), (r * .42, h * .3), (r * .16, h * .7), (.05, h)], m, 8), (x, y, z))
def slit(x, y, z, w, h, yaw=0): return [at(cutout([(-w / 2, 0), (w / 2, 0), (w / 2, h * .75), (0, h), (-w / 2, h * .75)], [], .5, "lamp", .05), (x, y, z), (0, 0, yaw)), at(cutout([(-w / 2 - .7, -.7), (w / 2 + .7, -.7), (w / 2 + .7, h * .8), (0, h + 1), (-w / 2 - .7, h * .8)], [[(-w / 2, 0), (w / 2, 0), (w / 2, h * .75), (0, h), (-w / 2, h * .75)]], 1, "trim", .1), (x, y, z), (0, 0, yaw))]
def tower(w, h, seed, stack=False):
    """black riveted steel: buttresses, spikes, furnace light in the slits"""
    P = [sculpt([at(block(w * 1.3, w * 1.3, h * .12, "wall")), at(block(w, w, h * .72, "wall")), at(block(w * .8, w * .8, h * .3, "wall"), (0, 0, h * .7))], max(.4, w / 26), 1, .12, 8, 1800, seed=seed)]
    B = [at(cutout([(0, 0), (w * .34, 0), (w * .2, h * .2), (w * .1, h * .5), (0, h * .62)], [], w * .16, "trim", .15), (math.cos(a) * w * .48, math.sin(a) * w * .48, 0), (0, 0, math.degrees(a))) for a in (0, 1.571, 3.1416, 4.712)]
    B += [at(block(w * 1.14, w * 1.14, 1.6, "trim"), (0, 0, z)) for z in (h * .36, h * .7)] + [at(block(w * .95, w * .95, 1.8, "trim"), (0, 0, h * .98))]
    for sx in (-1, 1):
        for sy in (-1, 1): B += [spire(sx * w * .5, sy * w * .5, h * .71, w * .09, h * .2), spire(sx * w * .42, sy * w * .42, h * .99, w * .08, h * .14)]
    B += [] if stack else [spire(0, 0, h, w * .42, h * .42)]; P += B
    for yaw, dx, dy in ((0, 0, -1), (90, 1, 0), (-90, -1, 0)):
        for z, t in ((h * .16, .5), (h * .44, .5), (h * .8, .4)):
            for k in ((-.24, .24) if t == .5 else (0,)): P += slit(dx * w * (t + .02) + (dy != 0) * k * w, dy * w * (t + .02) + (dx != 0) * k * w, z, w * .13, h * .14, yaw)
    if stack: P += [at(turned([(w * .3, 0), (w * .24, h * .4), (w * .32, h * .44), (w * .32, h * .5), (w * .22, h * .5), (w * .22, h * .46)], "wall", 18), (0, 0, h)), at(turned([(.01, 0), (w * .23, .1), (w * .2, .5), (.01, .6)], "lamp", 18), (0, 0, h * 1.475))]
    return P
piece("tower_a", tower(15, 62, 1)); piece("tower_b", tower(12, 44, 2, True)); piece("tower_c", tower(18, 78, 3))
def wall_seg():
    P = [wobble(cutout([(-14, 0), (14, 0), (14, 22), (9, 22), (9, 19), (4, 19), (4, 22), (-4, 22), (-4, 19), (-9, 19), (-9, 22), (-14, 22)], [[(-5, 3), (5, 3), (5, 11), (0, 14), (-5, 11)]], 5, "wall", .3), .1, 6), at(cutout([(-5, 3), (5, 3), (5, 11), (0, 14), (-5, 11)], [], .6, "lamp", .05), (0, 1.6, 0))]
    P += [at(block(.7, .8, 11, "trim"), (x, -.8, 2.6)) for x in (-3.4, -1.1, 1.1, 3.4)] + [spire(x, 0, 22, 1.1, 8) for x in (-11.5, 0, 11.5)] + [at(block(29, 6, 1.6, "trim"), (0, 0, 15.6)), at(block(29, 6.6, 2.4, "trim"), (0, 0, -.4))]; return P
piece("wall_seg", wall_seg())
def deck():
    g = random.Random(5); n = 6; c = 52 / n; P = [sculpt([block(56, 56, 7.2, "trim")], .9, 1, .2, 8, 1200), at(block(50, 50, .5, "lamp"), (0, 0, 6.85))]
    for i in range(n):
        for j in range(n):
            if (i, j) in ((0, 5), (5, 4), (0, 1)): continue
            if (i, j) in ((1, 3), (4, 1), (4, 3), (1, 1)):                              # grates: the forge breathes through these
                P += [at(block(c * .96, .62, 1.3, "trim"), ((i - 2.5) * c, (j - 2.5) * c + (k - 3) * 1.25, 7.1)) for k in range(7)] + [at(block(.9, c * .96, 1.45, "trim"), ((i - 2.5) * c + s * c * .44, (j - 2.5) * c, 7.05)) for s in (-1, 1)]; continue
            P.append(at(sculpt([block(c * .965, c * .965, 1.4, "deck")], .4, 1, .05, 4, 130, seed=i * 9 + j), ((i - 2.5) * c, (j - 2.5) * c, 7.0 + g.uniform(-.06, .06)), (g.uniform(-.4, .4), g.uniform(-.4, .4), 0)))
    for s in (-1, 1):
        for k in range(8):
            if (s, k) not in ((1, 2), (-1, 5), (1, 6)): P.append(spire(s * 27.4, -24.5 + k * 7, 7, 1.0, 5.5 + (k % 3)))
    return P
piece("deck", deck(), support=True)
def cover(seed):
    P = [sculpt([block(9, 2.6, 4.2, "wall"), at(block(9.8, 3.3, .9, "trim"), (0, 0, 3.8)), at(block(9.8, 3.3, .9, "trim"), (0, 0, 0))], .3, 1, .1, 4, 600, seed=seed)]; return P + [spire(x, 0, 4.6, .5, 2.6) for x in (-4, 0, 4)] + [at(block(.45, .3, 1.9, "lamp"), (x, -1.35, 1.3)) for x in (-3, -2.1, -1.2, 1.2, 2.1, 3)]
piece("cover", cover(1))
def cauldron():
    P = [at(turned([(3, 0), (4.6, 1.4), (5.2, 3.6), (4.7, 5.8), (5.3, 6.3), (5.3, 7.1), (4.4, 7.1), (4.4, 6.5)], "wall", 26), (0, 0, 2)), at(turned([(.01, 0), (4.45, .05), (4.4, .3), (.01, .5)], "lamp", 24), (0, 0, 8.3))]
    P += [sweep([(math.cos(a) * 4.4, math.sin(a) * 4.4, 5), (math.cos(a) * 6, math.sin(a) * 6, 2.6), (math.cos(a) * 5.6, math.sin(a) * 5.6, -.6)], [.7, .6, .8], "trim", 7) for a in (.8, 2.9, 5)] + [at(turned([(5.3, 0), (5.7, .25), (5.3, .6)], "metal", 26), (0, 0, 5.4))]; return P
piece("cauldron", cauldron())
def barrel(): return [turned([(1.4, 0), (1.62, 1), (1.62, 2.8), (1.4, 3.8), (.01, 3.8)], "bark", 16), at(turned([(1.6, 0), (1.76, .2), (1.6, .45)], "metal", 16), (0, 0, .6)), at(turned([(1.6, 0), (1.76, .2), (1.6, .45)], "metal", 16), (0, 0, 2.7)), at(turned([(.01, 0), (1.25, .02), (.01, .1)], "oil", 14), (0, 0, 3.78))]
piece("barrel", barrel())
def bridge():
    L = 62; P = []; g = random.Random(3)
    for i in range(12): P.append(at(sculpt([block(13.4, 5.5, 1.3, "deck")], .4, 1, .06, 4, 150, seed=i), (g.uniform(-.2, .2), -L / 2 + 5.17 * (i + .5), 11.9), (0, 0, g.uniform(-.8, .8))))
    for s in (-1, 1):
        P.append(at(block(1.2, L, 2, "trim"), (s * 5.4, 0, 10.2)))
        for i in range(7):
            y = -L / 2 + 1 + i * 10; P += [at(block(1.3, 1.3, 5.2, "trim"), (s * 6.8, y, 11.4)), spire(s * 6.8, y, 16.4, .7, 3.4), at(turned([(.8, 0), (1, .6), (.6, 1.4), (.01, 1.6)], "lamp", 10), (s * 6.8, y - .9, 14.4))] if i % 2 == 0 else [at(block(1.1, 1.1, 4, "trim"), (s * 6.8, y, 11.4)), spire(s * 6.8, y, 15.3, .6, 2.6)]
        for z in (13.6, 15): P.append(at(block(.3, L, .3, "trim"), (s * 6.8, 0, z)))
    for y in (-20, 6, 26): P += [sweep([(-6, y, 10), (-2.4, y, 4), (-5, y, -3)], [1, .9, 1.4], "trim", 8), sweep([(6, y, 10), (2.4, y, 4), (5, y, -3)], [1, .9, 1.4], "trim", 8), at(block(9, 1, 1, "trim"), (0, y, 5))]
    return P
piece("bridge", bridge(), support=True)
piece("steps", [sculpt([at(block(21 - i * .3, 25 - i * 2.9, 1.5, "trim"), (0, i * 1.45, i * 1.45)) for i in range(8)], .5, 1, .1, 5, 2200)] + [at(block(16, .25, .35, "lamp"), (0, -12.65 + i * 2.9, i * 1.45 + .55)) for i in range(8)], support=True)
def chain(a, b, sag, size=2.2):
    """links hung between two world points"""
    a, b = Vector(a), Vector(b); L = (b - a).length * 1.06; n = int(L / (size * 1.25)); pt = lambda t: a.lerp(b, t) - Vector((0, 0, sag * 4 * t * (1 - t))); out = []
    for i in range(n):
        p, q = pt(i / n), pt((i + 1) / n); d = (q - p).normalized(); u = d.cross(Vector((0, 0, 1)) if i % 2 else Vector((0, 1, .2))).normalized(); l = (q - p).length * .74; w = size * .42; m = (p + q) / 2
        out.append(sweep([m + d * math.cos(k * .6283) * l + u * math.sin(k * .6283) * w for k in range(11)], [size * .15] * 11, "trim", 6))
    return out
def sword(l, seed):
    P = [at(cutout([(-l * .055, 0), (l * .055, 0), (l * .062, l * .5), (l * .05, l * .72), (-l * .05, l * .72), (-l * .062, l * .5)], [], l * .025, "trim", .06)), at(sculpt([block(l * .34, l * .05, l * .045, "trim")], l / 90, 1, 0, 3, 160), (0, 0, l * .72)), at(turned([(l * .02, 0), (l * .024, l * .2), (l * .04, l * .21), (l * .035, l * .25), (.01, l * .26)], "bark", 8), (0, 0, l * .75))]; return P
piece("sword_s", sword(7, 1), foot=.2); piece("sword_l", sword(22, 2), foot=.2)
def deadtree(seed):
    g = random.Random(seed); W = []
    def grow(p, d, l, r, n):
        q = p + d * l; W.append(sweep([p, (p + q) / 2 + Vector((g.uniform(-1, 1), g.uniform(-1, 1), 0)) * l * .12, q], [r, r * .8, r * .55], "bark", 7))
        for k in range(2 if n else 0): a = g.uniform(0, 6.28); grow(q, (d + Vector((math.cos(a), math.sin(a), .15)) * .75).normalized(), l * .72, r * .55, n - 1)
    grow(Vector((0, 0, -1)), Vector((.15, .05, 1)).normalized(), 8, 1.3, 4); return [sculpt(W, .24, 1, .05, 2, 2200, seed=seed)]
for i in range(2): piece(f"dead{i}", deadtree(i + 3), foot=.2)
def grunt(horn=1.0):
    P = [sculpt([ell(0, 0, 3, 1.5, 1.1, 1.7, "bark"), ell(0, -.3, 4.9, .95, .9, .9, "bark"), sweep([(-1.2, 0, 4), (-2.1, -.5, 2.8), (-2, -1.3, 1.6)], [.6, .5, .6], "bark"), sweep([(1.2, 0, 4), (2.1, -.5, 2.9), (2.2, -1.4, 2.4)], [.6, .5, .6], "bark"), sweep([(-.6, 0, 2), (-.8, 0, .1)], [.6, .55], "bark"), sweep([(.6, 0, 2), (.8, 0, .1)], [.6, .55], "bark")], .17, 1, .05, 1, 900)]
    P += [sweep([(s * .6, 0, 5.5), (s * 1.3, .1, 6.1 * horn), (s * 1.2, -.3, 7 * horn)], [.32, .22, .02], "bone", 7) for s in (-1, 1)] + [ell(s * .38, -1.12, 5, .2, .12, .13, "eye") for s in (-1, 1)] + [at(cutout([(-.3, 0), (.3, 0), (.45, 3), (0, 4), (-.45, 3)], [], .16, "trim", .03), (2.2, -1.5, 2.2), (25, 0, 0))]; return P
piece("grunt", grunt())
piece("wizard", [sculpt([turned([(1.25, 0), (1.0, 1.5), (.6, 3.1), (.35, 3.5)], "wizard", 14)], .16, 1, .04, 1, 500), at(turned([(.05, 0), (.5, .3), (.5, .8), (.05, 1.1)], "bone", 12), (0, 0, 3.3)), at(turned([(1.2, 0), (1.15, .15), (.55, .35), (.3, 1.1), (.02, 1.9)], "wizard", 14), (0, .05, 4.0)), sweep([(1.2, -.4, .1), (1.2, -.4, 4.9)], [.1, .1], "bark", 6), ell(1.2, -.4, 5.1, .32, .32, .34, "spark")]) if (K.flat("wizard", "#3FA7E8", .25), K.flat("spark", "#7FE0FF", 4)) else None
def column(seed):
    g = random.Random(seed); return [sculpt([at(turned([(1.9, 0), (1.8, h), (.01, h + .4)], "rock", 6), (x, y, -2), (g.uniform(-4, 4), g.uniform(-4, 4), g.uniform(0, 60))) for x, y, h in [(i * 2.9 + (j % 2) * 1.45 - 4, j * 2.5 - 3, g.uniform(4, 17)) for i in range(4) for j in range(3)]], .34, 1, .1, 4, 2400, seed=seed)]
for i in range(2): piece(f"column{i}", column(i + 1))
def spike(seed): g = random.Random(seed); return [sculpt([at(chunk(3.4 * k, 3 * k, 13 * k, "rock", seed * 7 + i, 7), (g.uniform(-2.5, 2.5) * (i > 0), g.uniform(-2, 2) * (i > 0), -1), (g.uniform(-16, 16), g.uniform(-16, 16), g.uniform(0, 90))) for i, k in enumerate((1, .7, .6, .45))], .3, 1, .12, 4, 1100, seed=seed)]
for i in range(3): piece(f"spike{i}", spike(i + 2))
for i, s in enumerate([(9, 8, 7), (13, 10, 13), (6, 5, 4)]): piece(f"stone{i}", [stone(*s, seed=i + 5, parts=4)])
piece("pebble", [stone(2, 1.7, 1.2, seed=3, parts=2, tris=150)])
for i in range(2): piece(f"tuft{i}", tuft(2.2 + i * .7, 1 + i), foot=.4)
piece("rib", [sculpt([sweep([(s * 9 * k, y, -3), (s * 11 * k, y + 1, 8 * k), (s * 6 * k, y + 1.5, 17 * k), (s * 1.6, y, 18.5 * k)], [.7, 1.2, 1, .5], "bone", 8) for i, y in enumerate((0, 5, 10, 15)) for k in (1 - i * .1,) for s in (-1, 1)] + [sweep([(0, -3, 18), (0, 8, 17), (0, 20, 11)], [1.7, 1.6, 1], "bone", 8)], .4, 1, .12, 4, 3400)])
def volcano():
    o = turned([(150 * (1 - t) ** 1.5 + 24, 190 * t) for t in [j / 16 for j in range(17)]] + [(17, 184)], "peak", 40)
    for v in o.data.vertices: b = math.atan2(v.co.y, v.co.x); s = 1 + .1 * math.sin(b * 5 + 1) + .06 * math.sin(b * 11 + v.co.z * .03); v.co.x *= s; v.co.y *= s
    P = [o, at(turned([(.01, 0), (20, 1), (.01, 3)], "lamp", 20), (0, 0, 184))]
    for a, w in ((-1.9, 5), (-1.35, 7), (-1.0, 4)):
        pts = []; q = random.Random(int(w)); b = a
        for j in range(12): t = 1 - j / 12; b += q.uniform(-.07, .07); r = (150 * (1 - t) ** 1.5 + 24) * (1 + .1 * math.sin(b * 5 + 1) + .06 * math.sin(b * 11 + 190 * t * .03)) + .5; pts.append((math.cos(b) * r, math.sin(b) * r, 190 * t))
        P.append(sweep(pts, [w * (.35 + .06 * i) for i in range(12)], "lamp", 6))
    return P
piece("volcano", volcano(), support=False)
for i in range(3): piece(f"peak{i}", [peak(95, 120 + 45 * i, "peak", i + 8)])
def pillar(): return [turned([(26, 0), (24, 30)] + [(23, 60 * i) for i in range(1, 11)], "wall", 40)] + [at(turned([(23, 0), (26, 2), (26, 8), (23, 10)], "trim", 40), (0, 0, i * 58)) for i in range(1, 10)]
piece("pillar", pillar())

# ---------- place, big to small ----------
for o in bpy.data.collections["0_graybox"].objects: o.hide_render = o.hide_viewport = True
land(480, 2.6, height, "ground"); lake(330, 420, (0, 80), height)
KEEP.extend([(0, 78, 30)] + [(VIEW["eye"][0] * (1 - k / 8), VIEW["eye"][1] + (30 - VIEW["eye"][1]) * k / 8, 8 if k else 12) for k in range(9)] + [(PLAZA["eye"][0], PLAZA["eye"][1], 4), (SIDE["eye"][0], SIDE["eye"][1], 16), (62, -44, 9)])
def low(x, y): return max(-2, C.ground_z(x, y) or -8)
put("deck", 0, 0, 2, z=-7.5); put("bridge", 0, -54, 2, z=-11.85); put("steps", 0, 40, 2, z=-.2)
print(swap("skull_box", "skull", 5))
put("claw", -27, 27, 2, yaw=32, z=-.6, scale=1.15); put("claw", 27, 27, 2, yaw=-32, z=-.6, scale=1.15)
put("wing_l", -30, 120, 2, z=26, yaw=6, scale=1.45); put("wing_r", 30, 120, 2, z=26, yaw=-6, scale=1.45)
for nm, x, y, yaw, k in (("tower_a", -62, 62, 16, .8), ("tower_c", 66, 66, -14, .72), ("tower_b", -70, 24, 24, .8), ("tower_b", 71, 26, -24, .8), ("tower_c", -88, 110, 10, .95), ("tower_a", 92, 108, -14, 1.05), ("tower_a", -104, 58, 30, .9), ("tower_b", 106, 60, -30, 1), ("tower_b", -58, 150, 0, 1.1), ("tower_a", 56, 156, 0, 1.1)):
    put(nm, x, y, 2, yaw=yaw, scale=k, z=low(x, y) - 3)
for x, y, yaw in ((-68, 42, 80), (70, 45, -80), (-76, 86, 60), (80, 88, -60)): put("wall_seg", x, y, 2, yaw=yaw, z=low(x, y) - 3)
for x, y, yaw in ((-13, 6, 4), (13, -7, -3), (-14, -12, 0), (14, 14, 0)): put("cover", x, y, 2, yaw=yaw, z=.85)
put("cauldron", -20, 17, 2, z=.6); put("cauldron", 20.5, 3, 2, z=.6, yaw=40)
for x, y in ((21, -14), (18.4, -16), (21.5, -17.6), (-21, -2), (-22, -5.4)): put("barrel", x, y, 2, z=.85, yaw=x * 30)
put("sword_l", -33, -34, 2, z=-5, yaw=24, tilt=13, scale=1.2); put("sword_l", 36, -12, 2, z=-5, yaw=-40, tilt=-17); put("sword_l", -24, -23, 2, z=-3.2, yaw=30, tilt=14, scale=.8)
put("rib", 44, -44, 2, yaw=35, z=0, scale=1.1); put("rib", -72, -20, 2, yaw=-60, z=1, scale=1.3)
put("pillar", 130, 330, 2, z=-10); put("volcano", -110, 470, 2, z=-20)
for i in range(9): a = math.radians(-80 + i * 20); put(f"peak{i % 3}", math.sin(a) * 600, math.cos(a) * 640, 2, z=-30, yaw=i * 77, scale=1 + .12 * (i % 3)) if i not in (3,) else None
print("ledges", ledges(["stone0", "stone1", "spike1"], 120, height, (-170, 170, -110, 230), seed=2))
G = lambda x0, x1, y0, y1: lambda r: (r.uniform(x0, x1), r.uniform(y0, y1))
def dry(f, lo=.6, hi=99):
    def q(r):
        for _ in range(60):
            p = f(r)
            if lo < height(*p) < hi: return p
        return p
    return q
wide = G(-130, 130, -120, 170); shore = G(-70, 70, -118, -74)
print("mid", scatter(["spike0", "spike1", "spike2"], 46, dry(wide), 3, scale=(.6, 1.5), gap=.7, seed=3, sink=.06), scatter(["dead0", "dead1"], 14, dry(wide), 3, scale=(.8, 1.4), seed=6), scatter(["stone0", "stone2"], 40, dry(wide, .2, 6), 3, scale=(.3, .9), seed=4, sink=.2), scatter(["sword_s"], 26, dry(shore), 3, scale=(.8, 1.5), gap=.5, seed=8, sink=.12))
C.WATER[0] = None; print("columns", scatter(["column0", "column1"], 26, dry(G(-90, 90, -76, 90), -9, -1), 3, scale=(.5, .8), gap=.9, seed=5, z=-3)); C.WATER[0] = 0
print("small", scatter(["tuft0", "tuft1"], 330, dry(shore), 4, gap=.3, seed=7), scatter(["tuft0", "tuft1"], 250, dry(wide), 4, gap=.3, seed=9), scatter(["pebble"], 150, dry(wide, .3), 4, seed=11, sink=.2))
for x, y, z, yaw in ((-4, 16, .9, 10), (5, 12, .9, -20), (-9, 21, .9, 25), (10.5, 22, .9, -30), (0, 47, 9.4, 0)): put("grunt", x, y, 2, z=z, yaw=yaw, scale=1.15)
for x, y, z, yaw in ((-5.5, -14, .9, 175), (7.5, -11, .9, 165), (1, -42, 1.3, 180)): put("wizard", x, y, 2, z=z, yaw=yaw)
W0 = [("chains", chain((-62, 60, 46), (-20, 78, 62), 7, 2.8) + chain((64, 64, 52), (20, 78, 62), 7, 2.8) + chain((-69, 24, 32), (-31, 36, 15), 5, 2) + chain((70, 26, 32), (31, 36, 15), 5, 2) + chain((-84, 108, 74), (-62, 128, 86), 6, 2.8) + chain((88, 106, 70), (62, 128, 86), 6, 2.8))]
for nm, P in W0:                               # built in world space, so moved to their own center by piece()
    pts = [v.co for o in P for v in o.data.vertices]; mn = [min(p[i] for p in pts) for i in range(3)]; mx = [max(p[i] for p in pts) for i in range(3)]; print(nm, mn, mx)
    for o in P: fx(o)
for t, o in placed((2,)):
    if o.instance_collection.name in ("deck", "bridge", "steps", "wizard", "grunt", "cover", "cauldron", "barrel", "sword_l", "claw"): o["gray"] = "route"
def walk(x, y0, y1, z):
    """Biggest step up or down from the shore to the jaws, in studs (1.5 climbs without a jump)."""
    sc = bpy.context.scene; hid = [o for _, o in placed() if o.instance_collection.name in ("wizard", "grunt")]; worst = (0, 0); y = y0
    for o in hid: o.hide_viewport = True
    dg = bpy.context.evaluated_depsgraph_get(); dg.update()
    while y < y1:
        ok, q, *_ = sc.ray_cast(dg, Vector((x, y, z + 4)), Vector((0, 0, -1)))
        if not ok: return ("hole", round(y, 1))
        if y > y0 and abs(q.z - z) > worst[0]: worst = (round(abs(q.z - z), 2), round(y, 1))
        z = q.z; y += .25
    for o in hid: o.hide_viewport = False
    return worst, "ends at", round(z, 1)
if MODE in ("clay", "final"):                  # before the haze, which would block the sight test
    clay(); shot(f"{OUT}/clay.png", **VIEW, size=(960, 540), samples=8)
    for x in (-3.5, 0, 3.5): print("walk", x, walk(x, -98, 82, 8))
    print(json.dumps(check())); print(gray_check())
    if MODE == "clay": shot(f"{OUT}/clay_plaza.png", **PLAZA, size=(800, 450), samples=8)
    clay(False)

# ---------- lava, haze, embers ----------
for x, y, z, w, h, a in ((-84, 40, 34, 12, 36, 60), (86, 24, 34, 10, 36, -60), (-80, 104, 48, 16, 50, 40), (88, 124, 48, 16, 50, -35), (0, 204, 34, 22, 36, 0), (-27.5, -8, -.4, 5, 6, -90), (27.5, 17, -.4, 5, 6, 90)): fall(w, h, (x, y, z), a, 4)
for x, y, z, w, h in ((-66, 92, 10, 130, 30), (70, 100, 12, 130, 34), (0, 170, 26, 330, 62), (-56, 40, 3, 80, 12), (58, 38, 3, 80, 12)): sheet("mist", w, h, (x, y, z), VIEW["eye"])
g = random.Random(4); bm = bmesh.new()
for i in range(1300):
    p = Vector((g.uniform(-95, 95), g.uniform(-84, 150), g.uniform(0, 1) ** 1.5 * 80 + 1)); s = g.uniform(.05, .19)
    if (p - Vector(VIEW["eye"])).length < 14 or (p - Vector(PLAZA["eye"])).length < 9: continue
    V = [bm.verts.new(p + Vector(q) * s) for q in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1.7), (0, 0, -1.7))]
    for a, b, c in ((0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5)): bm.faces.new((V[a], V[b], V[c]))
fx(obj(bm, "lamp", False))
def lamp_at(loc, watts, size, hexc="#FF7A2A"):
    l = bpy.data.lights.new("fire", "POINT"); l.energy = watts; l.shadow_soft_size = size; l.color = K.lin(hexc)[:3]; o = bpy.data.objects.new("fire", l); o.location = loc; bpy.context.scene.collection.objects.link(o)
for loc, w, s in (((0, 66, 20), 34000, 3), ((-40, 20, 3), 26000, 6), ((40, 18, 3), 26000, 6), ((-30, -40, 3), 14000, 5), ((30, -46, 3), 14000, 5), ((0, 118, 40), 90000, 8), ((-20, 17, 13), 5000, 2), ((20.5, 3, 13), 5000, 2)): lamp_at(loc, w, s)

# ---------- pictures ----------
if MODE in ("color", "final"):
    views = dict(arrival=VIEW, plaza=PLAZA, side=SIDE); pick = [a for a in sys.argv[2:] if a in views] or list(views); q = dict(size=(1600, 900), samples=20) if MODE == "final" else dict(size=(960, 540), samples=10)
    for n in pick: p = f"{OUT}/{n}.png"; shot(p, **views[n], **q); K.grade(p, shadow="#3A30A0", lift=.15, contrast=1.14, bloom=.34, tint=(1.0, .99, 1.04)); print(n, K.style_check(p), flush=True)
save(f"{OUT}/scene.blend")
