"""claykit: placing, clay pass, checks. No Blender window. Z up, 1 unit = 1 stud."""
import bpy, json, math, os, random
import bmesh   # must come after bpy when bpy is pip-installed
from mathutils import Vector, Matrix, Euler
from mathutils.bvhtree import BVHTree
from bpy_extras.object_utils import world_to_camera_view

TIERS = ["1_ground", "2_big", "3_mid", "4_small", "5_focal"]
KEEP = []      # (x, y, radius) circles that stay empty
LOG = {"skipped": 0}
WATER = [None]  # water height; small pieces never land below it
TREE = []      # cached support surface

def new():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.preferences.addon_enable(module="cycles")
    KEEP.clear(); TREE.clear(); LOG["skipped"] = 0
    for t in TIERS:
        bpy.context.scene.collection.children.link(bpy.data.collections.new(t))

# ---------- ground ----------
def land(size, step, height, mat):
    """Ground from a height(x, y) function."""
    n = int(size / step); bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=n, y_segments=n, size=size / 2)
    for v in bm.verts: v.co.z = height(v.co.x, v.co.y)
    me = bpy.data.meshes.new(mat); bm.to_mesh(me); bm.free(); me.shade_smooth()
    me.materials.append(bpy.data.materials[mat])
    o = bpy.data.objects.new(mat, me); o["support"] = True
    bpy.data.collections[TIERS[0]].objects.link(o)
    TREE.clear(); return o

# ---------- kit ----------
def piece(name, objs, height=None, support=False, foot=.9):
    """Meshes -> one kit piece: origin at base center, scaled to height.
    support: other pieces may stand on it. foot: share of the width that
    touches the ground (use about .1 for a tree)."""
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ v.co for o in objs for v in o.data.vertices]
    lo = Vector([min(p[i] for p in pts) for i in range(3)])
    hi = Vector([max(p[i] for p in pts) for i in range(3)])
    s = height / (hi.z - lo.z) if height else 1
    fix = Matrix.Scale(s, 4) @ Matrix.Translation(
        -Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z))
        ) if height else Matrix()
    c = bpy.data.collections.new(name); tris = 0; groups = {}
    for o in objs:
        if o.data.users > 1: o.data = o.data.copy()
        o.data.transform(fix @ o.matrix_world)
        o.parent = None; o.matrix_world = Matrix(); o["support"] = support
        groups.setdefault(tuple(m.name for m in o.data.materials if m),
                          []).append(o)
    objs = [g[0] for g in groups.values()]
    for g in groups.values():            # one mesh per material
        if len(g) > 1:
            with bpy.context.temp_override(active_object=g[0], object=g[0],
                    selected_editable_objects=g, selected_objects=g):
                bpy.ops.object.join()
    for o in objs:
        for u in list(o.users_collection): u.objects.unlink(o)
        c.objects.link(o)
        o.visible_shadow = not o.data.attributes.get("soft")
        o.data.calc_loop_triangles(); tris += len(o.data.loop_triangles)
    c["size"] = list((hi - lo) * s); c["tris"] = tris; c["foot"] = foot
    c.use_fake_user = True
    return c

def load(path, name, height, **kw):
    """Bring in a finished model from .blend, .glb or .gltf as a piece."""
    old = set(bpy.data.objects)
    if path.endswith(".blend"):
        with bpy.data.libraries.load(path) as (src, dst):
            dst.objects = src.objects
        for o in dst.objects: bpy.context.scene.collection.objects.link(o)
    else:
        bpy.ops.import_scene.gltf(filepath=path)
    new_ = [o for o in bpy.data.objects if o not in old]
    c = piece(name, [o for o in new_ if o.type == "MESH"], height, **kw)
    for o in new_:
        if o.type != "MESH": bpy.data.objects.remove(o)
    return c

# ---------- placing ----------
def ground_z(x, y):
    """Highest SUPPORT surface at x,y. Treetops, roofs and props don't count."""
    if not TREE:
        V, F = [], []
        jobs = [(o, o.matrix_world) for o in
                bpy.data.collections[TIERS[0]].objects if o.type == "MESH"]
        bpy.context.view_layer.update()
        jobs += [(m, o.matrix_world) for _, o in placed()
                 for m in o.instance_collection.objects if m.get("support")]
        for m, w in jobs:
            n = len(V); V += [w @ v.co for v in m.data.vertices]
            F += [[i + n for i in p.vertices] for p in m.data.polygons]
        TREE.append(BVHTree.FromPolygons(V, F))
    p = TREE[0].ray_cast((x, y, 5000), (0, 0, -1))[0]
    return p.z if p else None

def inside(x, y):
    """Is this spot under a big or focal piece already?"""
    for _, o in placed((2, 5)):
        w, d, _ = o.instance_collection["size"]
        v = Matrix.Rotation(-o.rotation_euler.z, 2) @ Vector(
            (x - o.location.x, y - o.location.y))
        if abs(v.x) < w * o.scale.x * .4 and abs(v.y) < d * o.scale.x * .4:
            return True

def feet(c, x, y, yaw, s):
    w, d, _ = c["size"]; r = Matrix.Rotation(yaw, 2)
    k = s * c["foot"] / 2
    return [(x + v.x, y + v.y) for v in (r @ Vector((i * w * k,
            j * d * k)) for i in (-1, 0, 1) for j in (-1, 0, 1))]

def put(name, x, y, tier, yaw=0, scale=1, sink=0, tilt=0, z=None):
    """Drop a piece until no corner hangs in the air. yaw/tilt in degrees."""
    c = bpy.data.collections[name]; yaw = math.radians(yaw)
    rad = max(c["size"][:2]) * scale / 2
    if tier in (3, 4) and (inside(x, y) or on_route(
            x, y, rad * c["foot"]) or any(
            math.hypot(x - a, y - b) < r + rad * .7 for a, b, r in KEEP)):
        LOG["skipped"] += 1; return None
    if z is None:
        zs = [ground_z(*f) for f in feet(c, x, y, yaw, scale)]
        if None in zs: LOG["skipped"] += 1; return None
        if tier in (3, 4) and WATER[0] is not None and min(zs) < WATER[0] + .2:
            LOG["skipped"] += 1; return None
        z = min(zs) - sink * c["size"][2] * scale
    o = bpy.data.objects.new(name, None)
    o.instance_type, o.instance_collection = "COLLECTION", c
    o.location = (x, y, z); o.scale = (scale,) * 3
    o.rotation_euler = Euler((math.radians(tilt), 0, yaw))
    o.empty_display_size = .5
    bpy.data.collections[TIERS[tier - 1]].objects.link(o)
    if c.objects[0].get("support"): TREE.clear()
    return o

def scatter(names, n, spot, tier, scale=(.8, 1.2), gap=1, seed=0, **kw):
    """n pieces at spot(rng) -> (x, y), spaced by gap x their radius."""
    rng = random.Random(seed); done = []
    for _ in range(n * 20):
        if len(done) == n: break
        nm, (x, y), s = rng.choice(names), spot(rng), rng.uniform(*scale)
        r = max(bpy.data.collections[nm]["size"][:2]) * s / 2
        if any(math.hypot(x - a, y - b) < (r + q) * gap for a, b, q in done):
            continue
        if put(nm, x, y, tier, rng.uniform(0, 360), s, **kw):
            done.append((x, y, r))
    bpy.context.view_layer.update()
    return len(done)

def ledges(names, n, height, area, tier=3, seed=0, slope=.75, scale=(.6, 1.15)):
    """Put rocks where the ground is steep, so cliffs look carved."""
    r = random.Random(seed); c = 0
    for _ in range(n * 40):
        if c >= n: break
        x, y = r.uniform(*area[:2]), r.uniform(*area[2:])
        gx = (height(x + 1.5, y) - height(x - 1.5, y)) / 3
        gy = (height(x, y + 1.5) - height(x, y - 1.5)) / 3
        if math.hypot(gx, gy) > slope:
            c += bool(put(r.choice(names), x, y, tier, yaw=math.degrees(
                math.atan2(gy, gx)) - 90 + r.uniform(-20, 20),
                scale=r.uniform(*scale), sink=.25))
    return c

# ---------- graybox (optional first stage) ----------
def _gray():
    c = bpy.data.collections.get("0_graybox")
    if not c:
        c = bpy.data.collections.new("0_graybox")
        bpy.context.scene.collection.children.link(c)
    return c

def gray(name, x, y, w, d, h, yaw=0, z=0, walk=False):
    """One gameplay box, final size. walk=True: a floor or route, which
    scattered art will avoid."""
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts: v.co = (v.co.x * w, v.co.y * d, (v.co.z + .5) * h)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); o.location = (x, y, z)
    o.rotation_euler.z = math.radians(yaw); o["box"] = (w, d, h)
    o["walk"] = walk; _gray().objects.link(o)
    return o

def load_gray(path, walk=()):
    """Read a graybox made elsewhere (.blend or .glb): every mesh becomes a
    box. walk = names (or starts of names) that players walk on."""
    old = set(bpy.data.objects)
    if path.endswith(".blend"):
        with bpy.data.libraries.load(path) as (src, dst):
            dst.objects = src.objects
        for o in dst.objects: bpy.context.scene.collection.objects.link(o)
    else:
        bpy.ops.import_scene.gltf(filepath=path)
    new_ = [o for o in bpy.data.objects if o not in old]
    bpy.context.view_layer.update(); out = []
    for o in new_:
        if o.type != "MESH" or not o.data.vertices: continue
        s = o.matrix_world.to_scale(); yaw = o.matrix_world.to_euler().z
        co = [Vector(a * b for a, b in zip(v.co, s)) for v in o.data.vertices]
        lo = Vector(min(c[i] for c in co) for i in range(3))
        hi = Vector(max(c[i] for c in co) for i in range(3))
        m = Matrix.Rotation(yaw, 3, "Z") @ ((lo + hi) / 2)
        p = o.matrix_world.translation + m
        out.append((o.name, p.x, p.y, *(hi - lo), math.degrees(yaw),
                    p.z - (hi.z - lo.z) / 2))
    for o in new_: bpy.data.objects.remove(o)
    return [gray(n, x, y, w, d, h, a, z, n.startswith(tuple(walk)))
            for n, x, y, w, d, h, a, z in out]

def swap(box, name, tier=2, yaw=0, slack=1.05):
    """Replace a graybox with a piece, as big as fits inside the box."""
    b = bpy.data.objects[box]; w, d, h = b["box"]
    c = bpy.data.collections[name]; a, e, g = c["size"]
    if round(yaw / 90) % 2: a, e = e, a
    s = min(w / a, d / e, h / g) * slack
    o = put(name, b.location.x, b.location.y, tier, scale=s,
            yaw=math.degrees(b.rotation_euler.z) + yaw, z=b.location.z)
    o["gray"] = box; b.hide_render = True
    fill = [round(v * s / t, 2) for v, t in zip((a, e, g), (w, d, h))]
    return {"box": box, "scale": round(s, 2), "fills w,d,h": fill}

def on_route(x, y, margin=0):
    c = bpy.data.collections.get("0_graybox")
    for f in c.objects if c else ():
        if not f["walk"]: continue
        v = Matrix.Rotation(-f.rotation_euler.z, 2) @ Vector(
            (x - f.location.x, y - f.location.y))
        if abs(v.x) < f["box"][0] / 2 + margin and abs(v.y) < \
                f["box"][1] / 2 + margin: return f.name

def gray_check():
    """After dressing: boxes with no art yet, and art standing in a route."""
    done = {o.get("gray") for _, o in placed()}; bad = []; G = _gray().objects
    for t, o in placed((2, 3, 5)):
        c = o.instance_collection
        f = on_route(*o.location.xy, .7 * o.scale.x * c["foot"] / 2
                     * min(c["size"][:2]))
        if f and not o.get("gray"): bad.append((o.name, f))
    return {"no_art": [o.name for o in G if not o["walk"]
                       and o.name not in done], "in_route": bad}

# ---------- looks ----------
def nodes(x):
    if not x.node_tree: x.use_nodes = True      # Blender 4 needs this
    return x.node_tree

def rgb(h):
    v = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return [c / 12.92 if c < .04 else ((c + .055) / 1.055) ** 2.4
            for c in v] + [1]

def clay(on=True, hex="#C8CCD8"):
    """One color over everything, leaf shapes kept. clay(False) brings the
    painted materials back untouched."""
    for o in _gray().objects: o.hide_render = bool(o.get("walk")) or not on \
        or o.name in {p.get("gray") for _, p in placed()}
    for m in bpy.data.materials:
        t = nodes(m)
        end = next((n for n in t.nodes if n.type == "OUTPUT_MATERIAL"), None)
        if not end or not end.inputs[0].links: continue
        if on and "clay" not in m:
            src = end.inputs[0].links[0].from_socket
            m["clay"] = src.node.name
            d = t.nodes.new("ShaderNodeBsdfDiffuse"); d.name = "CLAY"
            d.inputs[0].default_value = rgb(hex); last = d.outputs[0]
            img = next((n for n in t.nodes if n.type == "TEX_IMAGE"), None)
            if any(n.type == "BSDF_TRANSPARENT" for n in t.nodes) and img:
                a = t.nodes.new("ShaderNodeMath"); a.name = "CLAY.a"
                a.operation = "GREATER_THAN"
                if m.name in ("mist", "ray"): a.inputs[1].default_value = 2
                x = t.nodes.new("ShaderNodeMixShader"); x.name = "CLAY.x"
                tr = t.nodes.new("ShaderNodeBsdfTransparent"); tr.name = "CLAY.t"
                t.links.new(img.outputs[1], a.inputs[0])
                t.links.new(a.outputs[0], x.inputs[0])
                t.links.new(tr.outputs[0], x.inputs[1])
                t.links.new(last, x.inputs[2]); last = x.outputs[0]
            t.links.new(last, end.inputs[0])
        elif not on and "clay" in m:
            t.links.new(t.nodes[m["clay"]].outputs[0], end.inputs[0])
            del m["clay"]
            for n in [n for n in t.nodes if n.name.startswith("CLAY")]:
                t.nodes.remove(n)

def shot(path, eye, look, lens=35, size=(960, 540), samples=24):
    sc = bpy.context.scene; cam = sc.camera
    if not cam:
        cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
        sc.collection.objects.link(cam); sc.camera = cam
    cam.location = eye; cam.data.lens = lens; cam.data.clip_end = 5000
    cam.rotation_euler = (Vector(look) - Vector(eye)).to_track_quat(
        "-Z", "Y").to_euler()
    r = sc.render; r.engine = "CYCLES"; r.filepath = os.path.abspath(path)
    r.resolution_x, r.resolution_y = size
    sc.cycles.samples = samples; sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 2; sc.cycles.transparent_max_bounces = 32; sc.view_settings.view_transform = "Standard"
    bpy.context.view_layer.update(); bpy.ops.render.render(write_still=True)

# ---------- checks ----------
def placed(tiers=(2, 3, 4, 5)):
    return [(t, o) for t in tiers
            for o in bpy.data.collections[TIERS[t - 1]].objects]

def hover(o, cache={}):
    """Air gaps between the ground and the underside, on a 9x9 grid."""
    c = o.instance_collection; w, d, _ = c["size"]
    if c.name not in cache or cache[c.name][0] != c["tris"]:
        V, F = [], []
        for m in c.objects:
            if m.data.attributes.get("soft") or m.data.materials[0].name \
                    == "leafcore": continue      # leaves may hover
            n = len(V); V += [v.co for v in m.data.vertices]
            F += [[i + n for i in p.vertices] for p in m.data.polygons]
        cache[c.name] = (c["tris"], BVHTree.FromPolygons(V, F) if V else None)
    if not cache[c.name][1]: return []
    M = o.matrix_world; inv = M.inverted(); gaps = []
    up = (inv.to_3x3() @ Vector((0, 0, 1))).normalized()
    grid = [M @ Vector((i * w * k, j * d * k, 0)) for k in (1 / 9, c["foot"] / 12)
            for i in range(-4, 5) for j in range(-4, 5)]
    for p in grid:
        g = ground_z(p.x, p.y)
        if g is None: continue
        hit = cache[c.name][1].ray_cast(
            inv @ Vector((p.x, p.y, min(g, p.z) - 50)), up)[0]
        if hit: gaps.append((M @ hit).z - g)
    return gaps

def check(player=5, max_gap=.3):
    """Numbers, not opinions. Call after shot(), it uses that camera."""
    bpy.context.view_layer.update()
    sc = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get()
    out = {"pieces": {}, "floating": {}, "tris": 0}
    use = {}
    for t, o in placed():
        c = o.instance_collection; s = o.scale.x
        out["pieces"][t] = out["pieces"].get(t, 0) + 1
        out["tris"] += c["tris"]
        use.setdefault(t, {}).setdefault(c.name, 0); use[t][c.name] += 1
        gaps = hover(o)
        slit = sum(max_gap < g < min(3, .25 * c["size"][2] * s)
                   for g in gaps) / max(1, len(gaps))
        if gaps and (min(gaps) > max_gap or slit > .15):
            n, worst = out["floating"].get(c.name, (0, 0))
            out["floating"][c.name] = (n + 1, max(worst, round(slit, 2)))
    out["unique_tris"] = sum(bpy.data.collections[n]["tris"]
                             for n in {n for u in use.values() for n in u})
    out["over_10k"] = [n for u in use.values() for n in u
                       if bpy.data.collections[n]["tris"] > 10000]
    out["most_repeated"] = {t: "%s %d%%" % (max(u, key=u.get),
        100 * max(u.values()) / sum(u.values())) for t, u in use.items()}
    out["player_heights"] = {n: round(bpy.data.collections[n]["size"][2]
        / player, 1) for u in use.values() for n in u}
    cam = sc.camera; eye = cam.matrix_world.translation
    f = cam.data.view_frame(scene=sc); near = []
    for i in range(7):
        for j in range(7):
            v = f[2] + (f[1] - f[2]) * (i / 6) + (f[3] - f[2]) * (j / 6)
            hit = sc.ray_cast(dg, eye, cam.matrix_world.to_3x3() @ v)
            near.append((hit[1] - eye).length if hit[0] else 9999)
    out["camera_blocked"] = round(sum(d < player * 2 for d in near) / 49, 2)
    for o in bpy.data.collections[TIERS[4]].objects:
        pts = [o.matrix_world @ v.co for m in o.instance_collection.objects
               for v in list(m.data.vertices)[::max(1, len(m.data.vertices) // 60)]]
        seen = 0
        mine = set(o.instance_collection.objects)
        for p in pts:
            ok, q, _, _, h, _ = sc.ray_cast(dg, eye, (p - eye).normalized())
            seen += (not ok) or h.original in mine or (q - p).length < .3
        uv = [world_to_camera_view(sc, cam, p) for p in pts]
        out["focal"] = {"name": o.name,
            "visible": round(seen / len(pts), 2),
            "x": round((min(u.x for u in uv) + max(u.x for u in uv)) / 2, 2),
            "frame_height": round(max(u.y for u in uv) - min(u.y for u in uv), 2)}
    return out

# ---------- save ----------
def save(path):
    import looks
    sc = bpy.context.scene; sc["keep"] = json.dumps([KEEP, WATER])
    sc["air"] = json.dumps(looks.AIR); sc["leaves"] = json.dumps(looks.LEAVES)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(path))

def edit(path):
    """Reopen a saved scene to change it, hand edits included."""
    bpy.ops.wm.open_mainfile(filepath=os.path.abspath(path))
    bpy.ops.preferences.addon_enable(module="cycles")
    import looks
    sc = bpy.context.scene; TREE.clear()
    KEEP[:], WATER[:] = json.loads(sc["keep"])
    looks.AIR.update(json.loads(sc["air"]))
    looks.LEAVES.update(json.loads(sc["leaves"]))
