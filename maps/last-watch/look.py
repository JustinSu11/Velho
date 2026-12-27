"""A quick picture of out/ before Studio sees it. `python3 look.py out.png ex ey ez tx ty tz [lens]` in floor axes."""
import bpy, json, math, sys, numpy as np
from mathutils import Matrix, Vector
S = json.load(open("out/scene.json")); bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
FOG = (.42, .66, .62)
def picture(name):
    b = open(f"out/{name}.rgba", "rb").read(); w, h = np.frombuffer(b, np.uint32, 2); p = np.frombuffer(b, np.uint8, offset=8).reshape(h, w, 4)[::-1] / 255; i = bpy.data.images.new(name, int(w), int(h)); i.pixels.foreach_set(p.astype(np.float32).ravel()); i.pack(); return i
pics = {t: picture(t) for t in {v[0] for v in S["skins"].values()} | {"card", "blade"}}
def material(m):
    M = bpy.data.materials.new(m); M.use_nodes = True; n, l = M.node_tree.nodes, M.node_tree.links; n.clear()
    a = n.new("ShaderNodeVertexColor"); a.layer_name = "c"; g = n.new("ShaderNodeGamma"); g.inputs[1].default_value = 2.2; l.new(a.outputs[0], g.inputs[0]); color = g.outputs[0]
    if m.startswith("baked"):
        u = n.new("ShaderNodeUVMap"); t = n.new("ShaderNodeTexImage"); t.image = picture(m); l.new(u.outputs[0], t.inputs[0]); color = t.outputs[0]; h = n.new("ShaderNodeTexImage"); h.image = picture(m + "_n"); h.image.colorspace_settings.name = "Non-Color"; l.new(u.outputs[0], h.inputs[0]); q = n.new("ShaderNodeNormalMap"); l.new(h.outputs[0], q.inputs[1]); bumps = q.outputs[0]
    if m in S["skins"]:
        name, studs = S["skins"][m]; geo = n.new("ShaderNodeNewGeometry"); k = n.new("ShaderNodeVectorMath"); k.operation = "SCALE"; k.inputs[3].default_value = 1 / studs; l.new(geo.outputs[0], k.inputs[0])
        t = n.new("ShaderNodeTexImage"); t.image = pics[name]; t.projection = "BOX"; t.projection_blend = .15; l.new(k.outputs[0], t.inputs[0]); x = n.new("ShaderNodeVectorMath"); x.operation = "MULTIPLY"; l.new(color, x.inputs[0]); l.new(t.outputs[0], x.inputs[1]); color = x.outputs[0]
    e = n.new("ShaderNodeEmission"); e.inputs[0].default_value = (*FOG, 1); cam = n.new("ShaderNodeCameraData"); mp = n.new("ShaderNodeMapRange"); mp.inputs[1].default_value = 60; mp.inputs[2].default_value = 620; mp.inputs[4].default_value = .93
    l.new(cam.outputs[2], mp.inputs[0]); mix = n.new("ShaderNodeMixShader"); l.new(mp.outputs[0], mix.inputs[0])
    if m in ("card", "blade"):
        t = n.new("ShaderNodeTexImage"); t.image = pics[m]; u = n.new("ShaderNodeUVMap"); l.new(u.outputs[0], t.inputs[0]); x = n.new("ShaderNodeVectorMath"); x.operation = "MULTIPLY"; l.new(color, x.inputs[0]); l.new(t.outputs[0], x.inputs[1]); color = x.outputs[0]
    if m in ("fire", "glow", "acid"): b = n.new("ShaderNodeEmission"); b.inputs[1].default_value = 1.4; l.new(color, b.inputs[0])
    else: b = n.new("ShaderNodeBsdfDiffuse"); l.new(color, b.inputs[0]); m.startswith("baked") and l.new(bumps, b.inputs["Normal"])
    l.new(b.outputs[0], mix.inputs[1]); l.new(e.outputs[0], mix.inputs[2]); o = n.new("ShaderNodeOutputMaterial"); last = mix
    if m in ("card", "blade"): h = n.new("ShaderNodeBsdfTransparent"); last = n.new("ShaderNodeMixShader"); l.new(t.outputs[1], last.inputs[0]); l.new(h.outputs[0], last.inputs[1]); l.new(mix.outputs[0], last.inputs[2])
    l.new(last.outputs[0], o.inputs[0]); return M
mats, me = {}, {}
for n, i in S["meshes"].items():
    b = open(f"out/{n}.tri", "rb").read(); k = i["tris"]; v = np.frombuffer(b, np.float32, k * 9, 4).reshape(-1, 3); c = np.frombuffer(b, np.uint8, k * 9, 4 + k * 72).reshape(-1, 3) / 255
    uv = np.frombuffer(b, np.float32, k * 6, 4 + k * 81).reshape(-1, 2) if i['mat'] in ('card', 'blade') or i['mat'].startswith('baked') else None; m = bpy.data.meshes.new(n); m.from_pydata(np.stack([v[:, 0], -v[:, 2], v[:, 1]], 1).tolist(), [], np.arange(k * 3).reshape(-1, 3).tolist())
    m.normals_split_custom_set(np.stack([(w := np.frombuffer(b, np.float32, k * 9, 4 + k * 36).reshape(-1, 3))[:, 0], -w[:, 2], w[:, 1]], 1).tolist()); a = m.color_attributes.new("c", "FLOAT_COLOR", "CORNER"); a.data.foreach_set("color", np.c_[c, np.ones(len(c))].astype(np.float32).ravel()); (uv is not None) and m.uv_layers.new(name="u").data.foreach_set("uv", (uv * [1, -1] + [0, 1]).astype(np.float32).ravel()); m.materials.append(mats.setdefault(i["mat"], None) or mats.update({i["mat"]: material(i["mat"])}) or mats[i["mat"]]); me[n] = (m, np.maximum(np.ptp(v, 0), .05))
for p in S["parts"]:
    m, z = me[p["mesh"]]; o = bpy.data.objects.new(p["mesh"], m); s = p["size"]; k = s[int(np.argmax(z))] / z.max(); x, y, zz = p["pos"]
    o.matrix_world = Matrix.Translation((x, -zz, y)) @ Matrix.Rotation(math.radians(p["yaw"]), 4, "Z") @ Matrix.Scale(k, 4); sc.collection.objects.link(o)
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.5, .74, .72, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .75
sun = bpy.data.lights.new("s", "SUN"); sun.energy = 3.2; sun.color = (1, .92, .76); sun.angle = .02; so = bpy.data.objects.new("s", sun); so.rotation_euler = (math.radians(48), 0, math.radians(-38)); sc.collection.objects.link(so)
v = list(map(float, sys.argv[2:])); c = bpy.data.cameras.new("c"); co = bpy.data.objects.new("c", c); sc.collection.objects.link(co); co.location = v[:3]; co.rotation_euler = (Vector(v[3:6]) - Vector(v[:3])).to_track_quat("-Z", "Y").to_euler(); c.lens = v[6] if len(v) > 6 else 24; c.clip_end = 3000; sc.camera = co
sc.render.engine = "CYCLES"; sc.cycles.samples = 8; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 2; sc.cycles.transparent_max_bounces = 24; sc.render.resolution_x, sc.render.resolution_y = 960, 540; sc.view_settings.view_transform = "Standard"; sc.render.filepath = sys.argv[1]; bpy.ops.render.render(write_still=True)
