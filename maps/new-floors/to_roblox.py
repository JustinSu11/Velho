"""Bake one floor into light, painted meshes for Roblox: python3 to_roblox.py fight
Writes out/<floor>/roblox/: <mesh>.mesh + <texture>.png + scene.json. The place file is made by to_roblox.luau."""
import json, math, os, struct, sys, importlib
import numpy as np
import bpy, bmesh
from mathutils import Matrix, Vector
import claykit as C, looks as K, bake, tex

NAME = sys.argv[1]; OUT = f"out/{NAME}/roblox"; os.makedirs(OUT, exist_ok=True)
AX = Matrix(((1, 0, 0), (0, 0, 1), (0, -1, 0)))      # Blender Z up -> Roblox Y up
NEON = {"emberhot", "eggglow"}                        # flat glowing color
GLOW = {"emberwall", "wayout", "acid"}                # painted and glowing
TRIS = dict(stag=11000, stagB=11000, big0=5000, big1=5000, big2=5000, br0=1700, br1=1700, br2=1700, br3=1700, rk0=500, rk1=600, rk2=500, roots=9000, creep=9000)
SIZE = dict(stag=1024, stagB=1024, big0=1024, big1=1024, big2=1024, roots=1024, creep=1024)
SKIP = ("c_",)                                        # the painted wizards: real players stand there instead
CELL = 36                                             # small plants are merged per square of this size
meshes, parts = {}, []

def write_mesh(name, o):
    """Roblox .mesh 2.00, centered on its box. Returns (center in Blender space, size in studs)"""
    me = o.data; me.calc_loop_triangles(); L = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get("loops", L)
    vi = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", vi); co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
    no = np.empty(len(me.loops) * 3, np.float32); me.corner_normals.foreach_get("vector", no); no = no.reshape(-1, 3); uv = np.zeros(len(me.loops) * 2, np.float32)
    if me.uv_layers: me.uv_layers.active.data.foreach_get("uv", uv)
    uv = uv.reshape(-1, 2); R = np.array(AX, np.float32); p = co[vi[L]] @ R.T; n = no[L] @ R.T; u = np.c_[uv[L][:, 0], 1 - uv[L][:, 1]]
    lo, hi = p.min(0), p.max(0); mid = (lo + hi) / 2; rows = np.c_[p - mid, n, u].astype(np.float32)
    q, inv = np.unique(np.round(rows, 4), axis=0, return_inverse=True); inv = inv.ravel(); f = inv.reshape(-1, 3).astype("<u4"); f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]
    v = np.zeros(len(q), dtype=[("a", "<f4", 8), ("t", "u1", 4), ("c", "u1", 4)]); v["a"] = q; v["t"] = (127, 127, 255, 255); v["c"] = 255
    with open(f"{OUT}/{name}.mesh", "wb") as h: h.write(b"version 2.00\n" + struct.pack("<HBBII", 12, 40, 12, len(v), len(f)) + v.tobytes() + f.tobytes())
    meshes[name] = dict(size=[round(float(max(x, .05)), 4) for x in hi - lo], tris=len(f), verts=len(v)); return Vector([float(x) for x in np.linalg.inv(R) @ mid])

def png(img, name, size=None):
    p = f"{OUT}/{name}.png"
    if not os.path.exists(p) or name not in png.done:
        i = img.copy()
        if size and i.size[0] > size: i.scale(size, size)
        i.filepath_raw = os.path.abspath(p); i.file_format = "PNG"; i.save(); bpy.data.images.remove(i); png.done.add(name)
    return name
png.done = set()

def hexof(m):
    return bpy.data.materials[m].get("flat", "#FFFFFF")

def bake_glow(o, uvname, name, size):
    """second texture: only the light a material gives off (cracks in the fallen giant)"""
    m = bpy.data.materials["giant"]; t = m.node_tree; em = next(n for n in t.nodes if n.type == "EMISSION" and n.inputs[1].links and n.inputs[1].links[0].from_node.type == "MATH" and round(n.inputs[1].links[0].from_node.inputs[1].default_value) == 7); out = next(n for n in t.nodes if n.type == "OUTPUT_MATERIAL"); old = out.inputs[0].links[0].from_socket; k = em.inputs[1].links[0].from_node.inputs[0].links[0].from_socket
    e = t.nodes.new("ShaderNodeEmission"); t.links.new(k, e.inputs[0]); t.links.new(e.outputs[0], out.inputs[0]); img = bpy.data.images.new("g_" + name, size, size); i = t.nodes.new("ShaderNodeTexImage"); i.image = img; t.nodes.active = i; i.select = True
    bake._select(o); bpy.ops.object.bake(type="EMIT", margin=8, use_clear=True); img.pack(); t.links.new(old, out.inputs[0]); t.nodes.remove(e); t.nodes.remove(i); return img

def body(objs, name, size, tris, glow=False):
    """join, decimate, unwrap, paint into one texture, write"""
    o = bake._join(objs, name); src = [m for m in o.data.materials]
    if glow:       # keep the real materials on a twin so the light can be baked with the same unwrap
        pass
    o = bake.solid(o, size, tris); img = o.data.materials[0].node_tree.nodes; img = next(n for n in img if n.type == "TEX_IMAGE").image
    if glow:
        o.data.materials.clear(); [o.data.materials.append(m) for m in src[:1]]; g = bake_glow(o, "bake", name, size); return o, png(img, "t_" + name), png(g, "g_" + name)
    return o, png(img, "t_" + name), None

def cards(o):
    k = o.data.materials[0].name; o.data.normals_split_custom_set_from_vertices([v.vector.copy() for v in o.data.attributes["soft"].data]); im = bpy.data.materials.get("x_" + k)
    if not im: im = bake._plain("x_" + k, bake.leaf_image(k), True)
    return "leaf_" + k, png(next(n for n in im.node_tree.nodes if n.type == "TEX_IMAGE").image, "leaf_" + k, 1024)

def row(mesh, M, mid, scale, kind, **kw):
    """M: Blender world matrix without scale. mid: mesh center in piece space"""
    p = AX @ (M @ (mid * scale)); R = AX @ M.to_3x3() @ AX.transposed(); parts.append(dict(mesh=mesh, size=[round(s * scale, 4) for s in meshes[mesh]["size"]], cf=[round(v, 4) for v in [*p, *R[0], *R[1], *R[2]]], kind=kind, **kw))

def split(objs):
    G = {}
    for o in objs:
        m = o.data.materials[0].name; G.setdefault("cards:" + m if o.data.attributes.get("soft") else "neon:" + m if m in NEON else "glow:" + m if m in GLOW else "body", []).append(o)
    return G

def main():
    mod = importlib.import_module(NAME); C.new(); views, air, _ = mod.build(); bpy.context.view_layer.update(); sc = bpy.context.scene; P = C.placed()
    if "t_sky" in bpy.data.images: bake.sky_faces(bpy.data.images["t_sky"], OUT, 1024)
    for o in sc.objects: o.hide_render = True
    names = sorted({o.instance_collection.name for _, o in P if not o.instance_collection.name.startswith(SKIP)}); small = {}; kit = {}
    for n in names:
        col = bpy.data.collections[n]
        if n == "giant":       # long trunk: only the half you can see, cut into lengths
            src = bake._copy(col.objects)[0]; src.data.transform(next(q for _, q in P if q.instance_collection.name == n).matrix_world @ src.matrix_world); src.matrix_world = Matrix(); bm = bmesh.new(); bm.from_mesh(src.data); bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_center_median().z < -4 or (f.calc_center_median().y > 58 and f.calc_center_median().z < 22)], context="FACES"); bm.to_mesh(src.data); bm.free()
            xs = [v.co.x for v in src.data.vertices]; x0, x1 = min(xs), max(xs); N = 5; kit[n] = []
            for i in range(N):
                q = bake._copy([src])[0]; bm = bmesh.new(); bm.from_mesh(q.data); bmesh.ops.delete(bm, geom=[f for f in bm.faces if min(N - 1, int((f.calc_center_median().x - x0) / (x1 - x0) * N)) != i], context="FACES"); bm.to_mesh(q.data); bm.free(); nm = f"giant{i}"
                o, t, g = body([q], nm, 1024, 12000, True); kit[n].append((nm, write_mesh(nm, o), dict(kind="body", tex=t, glow=g))); bpy.data.objects.remove(o)
            bpy.data.objects.remove(src); continue
        for key, objs in split(bake._copy(col.objects)).items():
            kind, _, m = key.partition(":"); nm = n if kind == "body" else f"{n}_{m}"; info = None
            if kind == "body": o, t, _g = body(objs, nm, SIZE.get(n, 512), TRIS.get(n, 6000)); info = dict(kind="body", tex=t)
            elif kind == "glow": o, t, _g = body(objs, nm, 512, 3000); info = dict(kind="glow", tex=t)
            elif kind == "neon": o = bake._join(objs, nm); info = dict(kind="neon", color=hexof(m))
            else: o = bake._join(objs, nm); k, t = cards(o); info = dict(kind="leaf", tex=t)
            if sum(len(p.vertices) - 2 for p in o.data.polygons) < 450 and kind == "cards" and len([1 for _, q in P if q.instance_collection.name == n]) > 12: small.setdefault(m, {})[n] = o; continue
            kit.setdefault(n, []).append((nm, write_mesh(nm, o), info)); bpy.data.objects.remove(o)
        print("piece", n, flush=True)
    for _, q in P:
        n = q.instance_collection.name; s = q.matrix_world.to_scale().x; M = Matrix.Translation(q.matrix_world.translation) @ q.matrix_world.to_quaternion().to_matrix().to_4x4()
        for nm, mid, info in kit.get(n, []): row(nm, Matrix() if n == "giant" else M, mid, 1 if n == "giant" else s, piece=n, tier=_, **info)
    # small plants: one mesh per square
    for m, src in small.items():
        cells = {}
        for _, q in P:
            if q.instance_collection.name in src: p = q.matrix_world.translation; cells.setdefault((math.floor(p.x / CELL), math.floor(p.y / CELL)), []).append(q)
        for (i, j), qs in cells.items():
            V, N, U, F = [], [], [], []
            for q in qs:
                o = src[q.instance_collection.name]; me = o.data; W = q.matrix_world; W3 = W.to_3x3(); k = len(V); uvl = me.uv_layers.active.data; me.calc_loop_triangles()
                V += [W @ v.co for v in me.vertices]; N += [(W3 @ v.vector).normalized() for v in me.attributes["soft"].data]
                for p in me.polygons: F.append([k + v for v in p.vertices]); U += [tuple(uvl[l].uv) for l in p.loop_indices]
                if m == "blades":       # lit the same from both sides, so no clump turns black
                    k2 = len(V); V += V[k:k2]; N += N[k:k2]
                    for p in me.polygons: F.append([k2 + v for v in reversed(p.vertices)]); U += [tuple(uvl[l].uv) for l in reversed(p.loop_indices)]
            me = bpy.data.meshes.new("cell"); me.from_pydata(V, [], F); u = me.uv_layers.new(name="bake"); u.data.foreach_set("uv", [c for x in U for c in x]); me.shade_smooth(); me.normals_split_custom_set_from_vertices(N); o = bpy.data.objects.new("cell", me); nm = f"plants_{m}_{i}_{j}".replace("-", "m")
            row(nm, Matrix(), write_mesh(nm, o), 1, kind="leaf", tex="leaf_" + m, piece="plants", tier=4); bpy.data.objects.remove(o)
    # ground: sharp where you fight, coarse outside
    g = next(o for o in bpy.data.collections[C.TIERS[0]].objects if o.get("support"))
    def tile(nm, x0, x1, y0, y1, size, tris, hole=None):
        q = bake._copy([g])[0]; bm = bmesh.new(); bm.from_mesh(q.data); kill = []
        for f in bm.faces:
            c = f.calc_center_median()
            if not (x0 <= c.x < x1 and y0 <= c.y < y1) or (hole and hole[0] <= c.x < hole[1] and hole[2] <= c.y < hole[3]): kill.append(f)
        if len(kill) == len(bm.faces): bm.free(); bpy.data.objects.remove(q); return
        bmesh.ops.delete(bm, geom=kill, context="FACES"); bm.to_mesh(q.data); bm.free(); o, t, _ = body([q], nm, size, tris); row(nm, Matrix(), write_mesh(nm, o), 1, kind="body", tex=t, piece="ground", tier=1); bpy.data.objects.remove(o)
    X, Y, w = -64, -72, 128 / 3; hole = (X, X + 128, Y, Y + 128)
    for i in range(3):
        for j in range(3): tile(f"ground{i}{j}", X + i * w, X + i * w + w, Y + j * w, Y + j * w + w, 1024, 3500)
    for i in range(4):
        for j in range(4): tile(f"far{i}{j}", -190 + i * 95, -95 + i * 95, -190 + j * 95, -95 + j * 95, 512, 2500, hole)
    # what the place script needs besides art
    H = [[round(mod.height(x, y), 3) for y in range(-72, 73, 6)] for x in range(-72, 73, 6)]; to = lambda v: [round(c, 3) for c in AX @ Vector(v)]
    s = bpy.data.objects["sun"]; sun = to(s.matrix_world.to_3x3() @ Vector((0, 0, 1)))
    json.dump(dict(meshes=meshes, parts=parts, height=dict(from_=-72, step=6, z=H), sun=sun, views={k: dict(eye=to(v["eye"]), look=to(v["look"]), fov=round(math.degrees(2 * math.atan(36 / v["lens"] / 2 * 9 / 16)), 2)) for k, v in views.items()}), open(f"{OUT}/scene.json", "w"))
    T = sum(meshes[p["mesh"]]["tris"] for p in parts); print("PARTS", len(parts), "MESHES", len(meshes), "TRIS", T, "MAX", max((m["tris"], k) for k, m in meshes.items()))
main()
