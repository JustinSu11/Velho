"""Shared helpers for the four floors: small, theme-free building blocks."""
import math, os, random, sys
import numpy as np
from claykit import *; import claykit as C
from forms import *; from forms import at
import looks as K, tex, bmesh
from math import sin, cos, pi, hypot, atan2
V3 = Vector
EYES = []
S = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(max(0, min(1, (x - a) / (b - a))))

def paint(name, cols, kind="rock", scale=.1, n=512, seed=1, **kw):
    f = dict(rock=tex.rock, bark=tex.bark, brick=tex.brick, grass=tex.grass)[kind]
    tk = {k: kw.pop(k) for k in ("rows", "per", "gap") if k in kw}
    K.solid(name, K.image("p_" + name, f(n, cols, seed, **tk)), scale, **kw)

def grid_mesh(P, m, smooth=True, wrap=False):
    """rows of points -> quads"""
    R, W = len(P), len(P[0]); me = bpy.data.meshes.new(m); F = []
    for i in range(R - 1):
        for j in range(W if wrap else W - 1): k = (j + 1) % W; F.append((i * W + j, i * W + k, (i + 1) * W + k, (i + 1) * W + j))
    me.from_pydata([tuple(p) for r in P for p in r], [], F); me.materials.append(mat(m)); o = link(bpy.data.objects.new(m, me))
    if smooth: me.shade_smooth()
    return o

def tiles(w, run, rise, m, seed=0, pitch=1.15, row=1.5):
    """one roof slope of barrel tiles, eave at y=0,z=0, climbing to y=run,z=rise"""
    r = random.Random(seed); L = hypot(run, rise); rows = int(L / row); cols = max(2, int(w / pitch)); pitch = w / cols; P = []; J = [[(r.gauss(0, .05), r.gauss(0, .06)) for _ in range(cols + 1)] for _ in range(rows + 1)]
    for i in range(rows):
        for q in (0, .06, .97):
            line = []
            for j in range(cols * 6 + 1):
                c = min(cols - 1, j // 6); a = (j / 6 - c); jx, jz = J[i][c]; bump = .36 * abs(sin(pi * a)) ** .7 + jz
                t = (i + q) / rows + jx * .1 / rows; h = bump + .3 * (1 - q) - (.18 if q == 0 else 0); line.append((-w / 2 + j / 6 * pitch, run * t - h * rise / L * .6, rise * t + h * run / L))
            P.append(line)
    o = grid_mesh(P, m); o.data.set_sharp_from_angle(angle=D2R(50)); return o

def slabs(w, d, size, m, seed=0, gap=.12, h=.35, keep=None, jag=.05):
    """loose paving stones, each one a little different, bevelled"""
    r = random.Random(seed); V, F = [], []; y = -d / 2
    ms = m if isinstance(m, list) else [m]; out = {k: ([], []) for k in ms}
    while y < d / 2 - .3:
        b = min(size * r.uniform(.75, 1.2), d / 2 - y); x = -w / 2 - r.uniform(0, size * .6)
        while x < w / 2:
            a = size * r.uniform(.7, 1.7); x0, x1 = max(x, -w / 2), min(x + a, w / 2)
            if x1 - x0 > .5 and (keep is None or keep((x0 + x1) / 2, y + b / 2)):
                V, F = out[r.choice(ms)]; k = len(V); z = h + r.gauss(0, jag); g = gap / 2; e = .14; tx, ty = r.gauss(0, .012), r.gauss(0, .012)
                q = [(x0 + g + r.uniform(0, .1), y + g + r.uniform(0, .1)), (x1 - g, y + g + r.uniform(0, .1)), (x1 - g - r.uniform(0, .1), y + b - g), (x0 + g, y + b - g - r.uniform(0, .1))]; cx, cy = (x0 + x1) / 2, y + b / 2
                V += [(p[0], p[1], 0) for p in q] + [(p[0], p[1], z - .1) for p in q]; V += [(p[0] + (e if p[0] < cx else -e), p[1] + (e if p[1] < cy else -e), z + (p[0] - cx) * tx + (p[1] - cy) * ty) for p in q]
                for s in (0, 4): F += [(k + s + i, k + s + (i + 1) % 4, k + s + 4 + (i + 1) % 4, k + s + 4 + i) for i in range(4)]
                F.append((k + 8, k + 9, k + 10, k + 11))
            x += a
        y += b
    R = []
    for k, (V, F) in out.items():
        if V: me = bpy.data.meshes.new(k); me.from_pydata(V, [], F); me.materials.append(mat(k)); R.append(link(bpy.data.objects.new(k, me)))
    return R

def cloth(a, b, c, d, sag, m, n=26, seams=0, seam_m=None):
    """a sail pinned at four corners, hanging between them"""
    a, b, c, d = map(V3, (a, b, c, d)); P = []
    for i in range(n + 1):
        u = i / n; row = []
        for j in range(n + 1):
            v = j / n; q = (a * (1 - v) + b * v) * (1 - u) + (d * (1 - v) + c * v) * u; mid = (a + b + c + d) / 4
            pull = .12 * (sin(pi * u) * abs(2 * v - 1) ** 2 + sin(pi * v) * abs(2 * u - 1) ** 2); q = q.lerp(mid, pull); q.z -= sag * sin(pi * u) * sin(pi * v) + .25 * sin(u * 14 + v * 5) * sin(pi * u) * sin(pi * v); row.append(q)
        P.append(row)
    return grid_mesh(P, m)

def rope(a, b, sag, r=.09, m="ropes", n=12):
    a, b = V3(a), V3(b); return sweep([a.lerp(b, i / n) - V3((0, 0, sag * sin(pi * i / n))) for i in range(n + 1)], [r] * (n + 1), m, 6)

def fire_mats():
    for n, (a, b, c, k) in dict(fire=("#FFB02E", "#FF6A14", "#C2240A", 2.0), firecore=("#FFF6CC", "#FFD25A", "#FF8A1E", 2.6)).items():
        m = mat(n); g = K.G(K.tree_of(m)); v = g.n("SeparateXYZ", 1, i={0: g.n("TexCoord", 2)}); w = g.m("ADD", v, g.m("MULTIPLY", g.m("SUBTRACT", g.n("TexNoise", 0, i={0: g.n("NewGeometry", 0), 2: 1.6, 3: 3}), .5), .7)); col = g.mix(g.smooth(w, .1, .5), K.lin(a), K.lin(b)); col = g.mix(g.smooth(w, .55, 1), col, K.lin(c)); K.out(g, g.n("Emission", i={0: col, 1: k}))
def flame(h, seed, m="fire", m2="firecore"):
    r = random.Random(seed); P = []
    for k, (s, mm) in enumerate(((1, m), (.55, m2))):
        prof = [(.02, 0), (.2, .06), (.27, .2), (.22, .42), (.12, .68), (.05, .88), (.005, 1)]; o = turned([(q * h * s, z * h * s) for q, z in prof], mm, 16, (1, 1 / (h * s))); ph = r.uniform(0, 6)
        for v in o.data.vertices: t = v.co.z / h; v.co.x += h * .09 * sin(t * 5 + ph) * t; v.co.y += h * .06 * cos(t * 6 + ph) * t
        P.append(at(o, (0, -.02 * h * k, .03 * h * k)))
    return P

def moved(P, loc, rot=(0, 0, 0)):
    bpy.context.view_layer.update(); M = Matrix.Translation(loc) @ Euler([D2R(a) for a in rot]).to_matrix().to_4x4()
    for o in P: o.data.transform(M @ o.matrix_world); o.matrix_world = Matrix()
    return P
def hoop(prof, m, sides=48):
    """closed ring profile, no end caps"""
    o = grid_mesh([[(cos(a) * r, sin(a) * r, z) for a in [2 * pi * k / sides for k in range(sides)]] for r, z in prof + prof[:1]], m, wrap=True); o.data.set_sharp_from_angle(angle=D2R(42)); return o

def climber(robe, seed=0, hat=True):
    """a slim adventurer-wizard, 5.4 tall: long coat, short cape, pointed or bare hood, staff"""
    r = random.Random(seed); P = []
    legs = [sweep([(s * .34, 0, 0), (s * .36, 0, 1.1), (s * .3, 0, 2.5)], [.24, .26, .34], "boots", 10) for s in (-1, 1)] + [sculpt([at(block(.44, .85, .32, "boots"), (s * .35, -.16, 0))], .07, 2, 0, 1, 200) for s in (-1, 1)]
    coat = turned([(.98, 1.0), (1.02, 1.05), (.84, 1.8), (.62, 2.55), (.5, 2.9), (.62, 3.4), (.7, 3.85), (.52, 4.12), (.2, 4.25)], robe, 72)
    for v in coat.data.vertices:
        a = atan2(v.co.y, v.co.x); k = max(0, (2.9 - v.co.z) / 1.9); s = 1 + .09 * k * sin(a * 9); v.co.x *= s; v.co.y *= s * .8
        if abs(a + pi / 2) < .3 and v.co.z < 2: v.co.y += .35 * k
    arms = [sweep([(s * .55, 0, 3.9), (s * .98, -.05, 3.2), (s * (1.0 if s > 0 else .95), -.55, 2.65)], [.24, .22, .27], robe, 22) for s in (-1, 1)] + [at(turned([(.26, 0), (.31, .03), (.31, .13), (.26, .16)], "brass", 20), (s * .98, -.47, 2.72), (62, 0, 0)) for s in (-1, 1)] + [at(turned([(.05, 0), (.14, .05), (.16, .2), (.08, .34)], "skin", 16), (s * .98, -.68, 2.5)) for s in (-1, 1)]
    cape = grid_mesh([[(sin(t) * (.62 + .5 * u + .05 * sin(t * 11) * u), cos(t) * (.42 + .5 * u + .05 * sin(t * 11) * u) + .08, 4.15 - 2.7 * u) for t in [-1.55 + 3.1 * j / 60 for j in range(61)]] for u in [i / 18 for i in range(19)]], robe + "2")
    hem = lambda z, r0, w_: sweep([((r0 + .012) * cos(a) * (1 + .09 * k * sin(a * 9)), (r0 + .012) * sin(a) * (1 + .09 * k * sin(a * 9)) * .8 + (.35 * k if abs(a + pi / 2) < .3 or abs(a - 3 * pi / 2) < .3 else 0), z) for k in [max(0, (2.9 - z) / 1.9)] for a in [2 * pi * j / 72 for j in range(73)]], [w_] * 73, "brass", 6)
    P += [hem(1.06, 1.02, .045), hem(1.24, .985, .022), sweep([(.4 * s_ * (1 - u) + .02, -.36 - .22 * sin(pi * u * .8), 4.1 - 1.1 * u) for s_ in (1,) for u in [q / 8 for q in range(9)]], [.035] * 9, "brass", 6), sweep([(-.4 * (1 - u) + .02, -.36 - .22 * sin(pi * u * .8), 4.1 - 1.1 * u) for u in [q / 8 for q in range(9)]], [.035] * 9, "brass", 6)]
    P += [at(turned([(.01, 0), (.05, .02), (.04, .05), (.01, .06)], "brass", 10), (.02, -.5 - .1 * (z < 2.4), z), (90, 0, 0)) for z in (2.5, 2.2, 1.9)] + [at(sculpt([block(.34, .22, .36, "leather"), at(block(.38, .1, .14, "leather"), (0, -.1, .24))], .04, 2, 0, 1, 300), (.52, -.3, 2.42)), sweep([(-.55, .1, 3.95), (-.1, -.56, 3.5), (.5, -.42, 2.7)], [.05, .05, .05], "leather", 8)]
    P += [at(turned([(.01, 0), (.055, .05), (.05, .13), (.02, .2)], "skin", 10), (0, -.4, 4.44), (18, 0, 0))] + [sweep([(s * .07, -.375, 4.72), (s * .15, -.37, 4.745), (s * .22, -.33, 4.72)], [.018, .026, .012], ("hair", "hair2", "hair3")[seed % 3], 6) for s in (-1, 1)]
    belt = turned([(.52, 2.78), (.58, 2.8), (.58, 2.98), (.5, 3.0)], "leather", 28); belt.scale = (1, .84, 1); P += legs + [coat, cape, belt] + arms + [at(block(.2, .1, .2, "brass"), (0, -.5, 2.8))]
    head = turned([(.05, 0), (.28, .08), (.38, .3), (.39, .5), (.3, .74), (.1, .86)], "skin", 20); P.append(at(head, (0, -.02, 4.2)))
    hair = turned([(.36, .3), (.44, .45), (.42, .66), (.28, .88), (.02, .97)], ("hair", "hair2", "hair3")[seed % 3], 20); wobble(hair, .035, .25, seed); P.append(at(hair, (0, .06, 4.2)))
    P += [at(turned([(.01, 0), (.045, .03), (.05, .07), (.045, .11), (.01, .14)], "ink", 10), (s * .14, -.335, 4.5)) for s in (-1, 1)]
    if hat:
        brim = turned([(.3, .05), (.98, -.06), (1.0, -.02), (.42, .14), (.36, .5), (.22, .95), (.1, 1.4), (.01, 1.75)], robe + "2", 48)
        for v in brim.data.vertices: t = max(0, v.co.z - .5); v.co.y += t * t * .28; v.co.z += .07 * sin(2 * atan2(v.co.y, v.co.x)) if v.co.z < .1 else 0
        P += [at(brim, (0, .02, 4.86), (-6, 0, 0)), at(turned([(.41, .16), (.44, .2), (.42, .34), (.38, .36)], "leather", 24), (0, .02, 4.86), (-6, 0, 0))]
    P += [sweep([(1.02, -.72, 0), (1.0, -.75, 2.4), (1.04, -.72, 4.4), (1.0, -.7, 5.4)], [.07, .06, .07, .09], "wood", 8), at(stone(.32, .32, .5, "brass", 3, 2, 90), (1.0, -.7, 5.4)), at(turned([(.01, 0), (.13, .16), (.01, .5)], "wandtip", 6), (1.0, -.7, 5.75))]
    return P
def party(names="ruby moss navy plum sand"):
    C_ = dict(ruby=("#C83C46", "#8E2838"), moss=("#5F9A5A", "#3E6E4A"), navy=("#3B5FA6", "#27407C"), plum=("#7B4C9C", "#553272"), sand=("#F0C060", "#C48A3E"), rose=("#D77F8C", "#A9566C"))
    for k, h in dict(skin="#F0C09A", hair="#5B3A2E", hair2="#D9B25E", hair3="#2E2A3C", ink="#1B1826", boots="#4A3228", leather="#7A4B2C").items(): K.flat(k, h)
    K.flat("wandtip", "#FFF2C0", 1.6)
    for i, n in enumerate(names.split()):
        a, b = C_[n]
        for m, h in ((n, a), (n + "2", b)): paint(m, [tone(h, .6), tone(h, .85), h, tone(h, 1.25)], "grass", .5, 256, i, amount=.15, edge=.8, fine=.35, shade="#9A8AC8")
        piece("c_" + n, climber(n, i, i % 3 != 2))
def tone(h, k):
    v = [min(255, int(int(h[i:i + 2], 16) * k)) for i in (1, 3, 5)]; return "#%02X%02X%02X" % tuple(v)
def common_mats():
    paint("wood", ["#4E3433", "#694638", "#80583E", "#9A6E4A"], "bark", .22, amount=.3); paint("brass", ["#7A4A1E", "#B67A2A", "#DDA544", "#FFE39A"], "rock", .5, 256, amount=.2, fine=.4)
    paint("iron", ["#2A2A34", "#3D3E4A", "#565864", "#85868E"], "rock", .4, 256, amount=.2, fine=.6); K.flat("ropes", "#B79A6A"); fire_mats(); K.flat("ember", "#FF9A2E", 3); K.flat("glowwarm", "#FFC25E", 2.2)
def lamps(L):
    for i, (p, e, r, c) in enumerate(L):
        l = bpy.data.lights.new(f"pt{i}", "POINT"); l.energy = e; l.shadow_soft_size = r; l.color = K.lin(c)[:3]; o = bpy.data.objects.new(f"pt{i}", l); o.location = p; o.visible_glossy = o.visible_camera = False; bpy.context.scene.collection.objects.link(o)
def motes(n, box, m, lo, hi, eye, seed=1, clear=14):
    r = random.Random(seed); V, F = [], []
    for _ in range(n):
        p = V3([r.uniform(*b) for b in box])
        if any((p - V3(e)).length < clear for e in EYES or [eye]): continue
        s = r.uniform(lo, hi); k = len(V); V += [p + V3(d) * s for d in ((1, 0, 0), (0, 1, 0), (-1, 0, 0), (0, -1, 0), (0, 0, 1.3), (0, 0, -1.3))]; F += [(k + i, k + (i + 1) % 4, k + t) for i in range(4) for t in (4, 5)]
    me = bpy.data.meshes.new(m); me.from_pydata([tuple(v) for v in V], [], F); me.materials.append(mat(m)); o = link(bpy.data.objects.new(m, me)); return fx(o)
def add(name, objs, x=0, y=0, tier=2, z=0, **kw): piece(name, objs); return put(name, x, y, tier, z=z, **kw)

def run(name, build):
    """python3 <floor>.py clay|color|final [view ...]"""
    mode = sys.argv[1] if len(sys.argv) > 1 else "clay"; new(); views, air, grade = build(); EYES[:] = [v["eye"] for v in views.values()]; want = sys.argv[2:] or list(views); out = f"out/{name}"; os.makedirs(out, exist_ok=True)
    if mode == "clay": clay()
    else: air()
    size, smp = {"clay": ((960, 540), 6), "color": ((1280, 720), 8), "final": ((2560, 1440), 14)}[mode]
    for v in want:
        p = f"{out}/{'clay_' if mode == 'clay' else ''}{v}.png"; shot(p, size=size, samples=smp, **views[v])
        if mode != "clay": K.grade(p, **grade); print(v, K.style_check(p))
    if mode != "color": save(f"{out}/scene.blend")
