"""claykit: kitbash + clay pass, no Blender window. Z up, 1 unit = 1 stud."""
import bpy, json, math, os, random
import bmesh   # must come after bpy when bpy is pip-installed
from mathutils import Vector, Matrix, Euler
from mathutils.bvhtree import BVHTree
from bpy_extras.object_utils import world_to_camera_view

TIERS = ["1_ground", "2_big", "3_mid", "4_small", "5_focal"]
KEEP = []      # (x, y, radius) circles that stay empty
LOG = {"skipped": 0}
TREE = []      # cached support surface

def new():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.preferences.addon_enable(module="cycles")
    KEEP.clear(); TREE.clear(); LOG["skipped"] = 0
    for t in TIERS:
        bpy.context.scene.collection.children.link(bpy.data.collections.new(t))

# ---------- shapes for pieces made in code ----------
def mesh(bm, mat, at=(0, 0, 0), rot=(0, 0, 0), bevel=0):
    if bevel:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=1,
                        affect="EDGES")
    me = bpy.data.meshes.new(mat); bm.to_mesh(me); bm.free()
    me.materials.append(bpy.data.materials.get(mat)
                        or bpy.data.materials.new(mat))
    o = bpy.data.objects.new(mat, me); o.location = at
    o.rotation_euler = [math.radians(a) for a in rot]
    bpy.context.scene.collection.objects.link(o); return o

def box(w, d, h, mat, at=(0, 0, 0), rot=(0, 0, 0), bevel=0):
    """Origin at bottom center."""
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts:
        v.co = (v.co.x * w, v.co.y * d, (v.co.z + .5) * h)
    return mesh(bm, mat, at, rot, bevel)

def cyl(r1, r2, h, mat, at=(0, 0, 0), rot=(0, 0, 0), n=10, bevel=0):
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=n,
        radius1=r1, radius2=r2, depth=h)
    for v in bm.verts: v.co.z += h / 2
    return mesh(bm, mat, at, rot, bevel)

def rock(w, d, h, mat, seed=0, cuts=9, at=(0, 0, 0), rot=(0, 0, 0)):
    """A block sliced by random planes: flat facets, not a lumpy ball."""
    rng = random.Random(seed); bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=2)
    for _ in range(cuts):
        n = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1),
                    rng.uniform(-.3, 1))).normalized()
        cut = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:]
            + bm.faces[:], plane_co=n * rng.uniform(.8, 1.1), plane_no=n,
            clear_outer=True)
        edges = [e for e in cut["geom_cut"]
                 if isinstance(e, bmesh.types.BMEdge)]
        if edges: bmesh.ops.contextual_create(bm, geom=edges)
    for v in bm.verts:
        v.co = (v.co.x * w / 2, v.co.y * d / 2, (v.co.z + 1) * h / 2)
    return mesh(bm, mat, at, rot)

def land(size, step, height, mat):
    """Ground from a height(x, y) function."""
    n = int(size / step); bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=n, y_segments=n, size=size / 2)
    for v in bm.verts: v.co.z = height(v.co.x, v.co.y)
    o = mesh(bm, mat); o["support"] = True
    bpy.context.scene.collection.objects.unlink(o)
    bpy.data.collections[TIERS[0]].objects.link(o)
    TREE.clear(); return o

# ---------- kit ----------
def piece(name, objs, height, support=False, foot=.9):
    """Meshes -> one kit piece: origin at base center, scaled to height.
    support: other pieces may stand on it. foot: share of the width that
    touches the ground (use about .1 for a tree)."""
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ v.co for o in objs for v in o.data.vertices]
    lo = Vector([min(p[i] for p in pts) for i in range(3)])
    hi = Vector([max(p[i] for p in pts) for i in range(3)])
    s = height / (hi.z - lo.z)
    fix = Matrix.Scale(s, 4) @ Matrix.Translation(
        -Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z)))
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
    if tier in (3, 4) and (inside(x, y) or any(
            math.hypot(x - a, y - b) < r + rad * .7 for a, b, r in KEEP)):
        LOG["skipped"] += 1; return None
    if z is None:
        zs = [ground_z(*f) for f in feet(c, x, y, yaw, scale)]
        if None in zs: LOG["skipped"] += 1; return None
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

# ---------- looks ----------
def nodes(x):
    if not x.node_tree: x.use_nodes = True      # Blender 4 needs this
    return x.node_tree

def rgb(h):
    v = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return [c / 12.92 if c < .04 else ((c + .055) / 1.055) ** 2.4
            for c in v] + [1]

def light(sun=(42, 40), power=3, sun_hex="#FFFFFF", sky="#6F86C4",
          horizon="#9AAAD0", fill=.55):
    """sun = (height, compass) in degrees. horizon should match the fog."""
    for o in [o for o in bpy.data.objects if o.type == "LIGHT"]:
        bpy.data.objects.remove(o)
    l = bpy.data.lights.new("sun", "SUN"); l.energy = power; l.angle = .02
    l.color = rgb(sun_hex)[:3]
    o = bpy.data.objects.new("sun", l)
    o.rotation_euler = (math.radians(90 - sun[0]), 0, math.radians(sun[1]))
    sc = bpy.context.scene; sc.collection.objects.link(o)
    w = sc.world or bpy.data.worlds.new("sky"); sc.world = w
    t = nodes(w); t.nodes.clear(); N, L = t.nodes.new, t.links.new
    x = N("ShaderNodeSeparateXYZ"); k = N("ShaderNodeValToRGB")
    L(N("ShaderNodeTexCoord").outputs["Generated"], x.inputs[0])
    L(x.outputs[2], k.inputs[0]); e = k.color_ramp.elements
    e[0].color, e[1].color, e[1].position = rgb(horizon), rgb(sky), .5
    b = N("ShaderNodeBackground"); b.inputs[1].default_value = fill
    full = N("ShaderNodeBackground"); mix = N("ShaderNodeMixShader")
    L(k.outputs[0], b.inputs[0]); L(k.outputs[0], full.inputs[0])
    L(N("ShaderNodeLightPath").outputs["Is Camera Ray"], mix.inputs[0])
    L(b.outputs[0], mix.inputs[1]); L(full.outputs[0], mix.inputs[2])
    L(mix.outputs[0], N("ShaderNodeOutputWorld").inputs[0])

def clay(on=True, hex="#C8CCD8"):
    """One color over everything. Real materials stay untouched under it."""
    m = bpy.data.materials.get("CLAY") or bpy.data.materials.new("CLAY")
    b = next(n for n in nodes(m).nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = rgb(hex)
    b.inputs["Roughness"].default_value = 1
    bpy.context.view_layer.material_override = m if on else None

def paint(palette, fog="#BFD4E6", near=60, far=400):
    """palette = {material name: (hex, hex for upward faces, glow)}."""
    bpy.context.scene["paint"] = json.dumps([palette, fog, near, far])
    for m in bpy.data.materials:
        key = m.name.split(".")[0]
        if key not in palette: continue
        base, top, glow = palette[key]; t = nodes(m); t.nodes.clear()
        N, L = t.nodes.new, t.links.new
        def mix(f, a, b):
            n = N("ShaderNodeMix"); n.data_type = "RGBA"; L(f, n.inputs[0])
            for i, v in ((6, a), (7, b)):
                if isinstance(v, list): n.inputs[i].default_value = v
                else: L(v, n.inputs[i])
            return n.outputs[2]
        def ramp(src, a, b):
            n = N("ShaderNodeMapRange"); L(src, n.inputs[0])
            n.inputs[1].default_value = a; n.inputs[2].default_value = b
            return n.outputs[0]
        xyz = N("ShaderNodeSeparateXYZ")
        L(N("ShaderNodeNewGeometry").outputs["Normal"], xyz.inputs[0])
        col = mix(ramp(xyz.outputs[2], .55, .8), rgb(base), rgb(top or base))
        vary = N("ShaderNodeHueSaturation"); L(col, vary.inputs["Color"])
        r = N("ShaderNodeMapRange"); r.inputs[3].default_value = .82
        r.inputs[4].default_value = 1.18
        L(N("ShaderNodeObjectInfo").outputs["Random"], r.inputs[0])
        L(r.outputs[0], vary.inputs["Value"])
        b = N("ShaderNodeBsdfPrincipled"); b.inputs["Roughness"].default_value = .9
        L(vary.outputs[0], b.inputs["Base Color"])
        b.inputs["Emission Color"].default_value = rgb(base)
        b.inputs["Emission Strength"].default_value = glow
        e = N("ShaderNodeEmission"); e.inputs[0].default_value = rgb(fog)
        s = N("ShaderNodeMixShader")
        L(ramp(N("ShaderNodeCameraData").outputs["View Distance"], near, far),
          s.inputs[0])
        L(b.outputs[0], s.inputs[1]); L(e.outputs[0], s.inputs[2])
        L(s.outputs[0], N("ShaderNodeOutputMaterial").inputs[0])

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
    sc.cycles.max_bounces = 3; sc.view_settings.view_transform = "Standard"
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
            n = len(V); V += [v.co for v in m.data.vertices]
            F += [[i + n for i in p.vertices] for p in m.data.polygons]
        cache[c.name] = (c["tris"], BVHTree.FromPolygons(V, F))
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
        if not gaps or min(gaps) > max_gap or slit > .15:
            n, worst = out["floating"].get(c.name, (0, 0))
            out["floating"][c.name] = (n + 1, max(worst, round(slit, 2)))
    out["unique_tris"] = sum(bpy.data.collections[n]["tris"]
                             for n in {n for u in use.values() for n in u})
    out["over_10k"] = [n for u in use.values() for n in u
                       if bpy.data.collections[n]["tris"] > 10000]
    out["over_10k"] += [o.name for o in bpy.data.collections[TIERS[0]].objects
        if o.type == "MESH" and len(o.data.polygons) * 2 > 20000]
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
    bpy.context.scene["keep"] = json.dumps(KEEP)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(path))

def edit(path):
    """Reopen a saved scene to change it, hand edits included."""
    bpy.ops.wm.open_mainfile(filepath=os.path.abspath(path))
    bpy.ops.preferences.addon_enable(module="cycles")
    TREE.clear(); KEEP[:] = json.loads(bpy.context.scene.get("keep", "[]"))

def export(folder):
    """One .glb per piece + layout.json, so repeats share one mesh."""
    os.makedirs(folder, exist_ok=True); rows = []
    C = Matrix(((1, 0, 0), (0, 0, 1), (0, -1, 0)))   # Z up -> Y up
    bpy.context.view_layer.update(); sc = bpy.context.scene
    for t, o in placed():
        c = o.instance_collection
        R = C @ o.matrix_world.to_quaternion().to_matrix() @ C.transposed()
        mid = C @ (o.matrix_world @ Vector((0, 0, c["size"][2] / 2)))
        rows.append({"piece": c.name, "tier": t, "scale": round(o.scale.x, 4),
            "cframe": [round(v, 4) for v in [*mid, *R[0], *R[1], *R[2]]]})
    look = json.loads(sc.get("paint", "null"))
    for m in bpy.data.materials:       # plain color while exporting
        k = m.name.split(".")[0]
        if look and k in look[0]:
            t = nodes(m); t.nodes.clear()
            b = t.nodes.new("ShaderNodeBsdfPrincipled")
            b.inputs["Base Color"].default_value = rgb(look[0][k][0])
            b.inputs["Roughness"].default_value = .9
            t.links.new(b.outputs[0],
                        t.nodes.new("ShaderNodeOutputMaterial").inputs[0])
    for n in sorted({r["piece"] for r in rows}):
        objs = list(bpy.data.collections[n].objects)
        bpy.ops.object.select_all(action="DESELECT")
        for o in objs: sc.collection.objects.link(o)
        bpy.context.view_layer.update()
        for o in objs: o.select_set(True)
        bpy.ops.export_scene.gltf(filepath=os.path.join(folder, n + ".glb"),
                                  use_selection=True)
        for o in objs: sc.collection.objects.unlink(o)
    for i, o in enumerate(bpy.data.collections[TIERS[0]].objects):
        if o.type != "MESH": continue
        bpy.ops.object.select_all(action="DESELECT"); o.select_set(True)
        name = "ground%d" % i; p = [C @ (o.matrix_world @ v.co)
                                    for v in o.data.vertices]
        mid = [(min(q[a] for q in p) + max(q[a] for q in p)) / 2
               for a in range(3)]
        bpy.ops.export_scene.gltf(filepath=os.path.join(folder,
            name + ".glb"), use_selection=True)
        rows.append({"piece": name, "tier": 1, "scale": 1, "cframe":
            [round(v, 4) for v in mid] + [1, 0, 0, 0, 1, 0, 0, 0, 1]})
    json.dump(rows, open(os.path.join(folder, "layout.json"), "w"))
    if look: paint(*look)
    return len(rows)
