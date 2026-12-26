"""export: bake every piece to ONE painted texture so the look survives outside Blender"""
import bpy, json, math, os
import numpy as np
from mathutils import Vector, Matrix
import looks as K, tex
from claykit import placed, TIERS, rgb
C=Matrix(((1,0,0),(0,0,1),(0,-1,0)))   # Z up -> Y up
def _join(objs,name):
    objs=[o for o in objs]; act=objs[0]
    with bpy.context.temp_override(active_object=act,object=act,selected_editable_objects=objs,selected_objects=objs):
        if len(objs)>1: bpy.ops.object.join()
    act.name=name; return act
def _copy(objs):
    out=[]
    for o in objs: n=o.copy(); n.data=o.data.copy(); n.hide_render=False; bpy.context.scene.collection.objects.link(n); out.append(n)
    return out
def _select(o): bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active=o
def _plain(name,img,cut=False):
    m=bpy.data.materials.new(name); t=K.tree_of(m); t.nodes.clear(); b=t.nodes.new("ShaderNodeBsdfPrincipled"); i=t.nodes.new("ShaderNodeTexImage"); i.image=img; b.inputs["Roughness"].default_value=1; t.links.new(i.outputs[0],b.inputs["Base Color"])
    if cut: r=t.nodes.new("ShaderNodeMath"); r.operation="ROUND"; t.links.new(i.outputs[1],r.inputs[0]); t.links.new(r.outputs[0],b.inputs["Alpha"])
    t.links.new(b.outputs[0],t.nodes.new("ShaderNodeOutputMaterial").inputs[0]); return m
def solid(o,size,max_tris):
    """decimate, unwrap, paint the albedo + soft blue contact shadow into one image"""
    o.data.calc_loop_triangles(); n=len(o.data.loop_triangles); _select(o)
    if n>max_tris: d=o.modifiers.new("d","DECIMATE"); d.ratio=max_tris/n; bpy.ops.object.modifier_apply(modifier="d")
    uv=o.data.uv_layers.new(name="bake"); uv.active=True; bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.smart_project(angle_limit=math.radians(60),island_margin=.004); bpy.ops.object.mode_set(mode="OBJECT")
    img=bpy.data.images.new("b_"+o.name,size,size); undo=[]
    for m in {m for m in o.data.materials if m}:
        t=K.tree_of(m); out=next(x for x in t.nodes if x.type=="OUTPUT_MATERIAL"); old=out.inputs[0].links[0].from_socket; new=[]
        def add(k): x=t.nodes.new(k); new.append(x); return x
        if "flat" in m: src=add("ShaderNodeRGB").outputs[0]; src.default_value=rgb(m["flat"])
        else: nd=t.nodes[m["albedo"]]; src=nd.outputs[2] if nd.type=="MIX" else nd.outputs[0]
        ao=add("ShaderNodeAmbientOcclusion"); ao.inputs["Distance"].default_value=3; ao.samples=8; mul=add("ShaderNodeMix"); mul.data_type="RGBA"; mul.blend_type="MULTIPLY"; mul.inputs[0].default_value=1; t.links.new(src,mul.inputs[6])
        sh=add("ShaderNodeMix"); sh.data_type="RGBA"; sh.inputs[6].default_value=rgb("#8C9BE0"); sh.inputs[7].default_value=(1,1,1,1); t.links.new(ao.outputs[1],sh.inputs[0]); t.links.new(sh.outputs[2],mul.inputs[7])
        e=add("ShaderNodeEmission"); t.links.new(mul.outputs[2],e.inputs[0]); t.links.new(e.outputs[0],out.inputs[0]); i=add("ShaderNodeTexImage"); i.image=img; t.nodes.active=i; i.select=True; undo.append((t,out,old,new))
    sc=bpy.context.scene; sc.render.engine="CYCLES"; sc.cycles.samples=4; sc.cycles.use_denoising=False; _select(o); bpy.ops.object.bake(type="EMIT",margin=8,use_clear=True)
    for t,out,old,new in undo:
        t.links.new(old,out.inputs[0])
        for x in new: t.nodes.remove(x)
    img.pack(); o.data.materials.clear(); o.data.materials.append(_plain("paint_"+o.name,img))
    for f in o.data.polygons: f.material_index=0
    for u in [u for u in o.data.uv_layers if u.name!="bake"][::-1]: o.data.uv_layers.remove(u)
    return o
def leaf_image(name):
    k="x_"+name
    if k in bpy.data.images: return bpy.data.images[k]
    src,d,m,l=K.LEAVES[name]; im=bpy.data.images[src]; w,h=im.size; a=np.empty(w*h*4,np.float32); im.pixels.foreach_get(a); a=a.reshape(h,w,4)[::-1].copy(); lum=a[...,:3]@np.array([.3,.59,.11],np.float32)
    q=lum[a[...,3]>.5]; lo,hi=np.percentile(q,[5,95]); a[...,:3]=tex.ramp(np.clip((lum-lo)/(hi-lo)*.62+.38,0,1),[d,m,l]); return K.image(k,a)
def export(folder,max_tris=9000,size=1024):
    """<piece>.glb (one painted mesh + leaf cards), layout.json, sky faces"""
    os.makedirs(folder,exist_ok=True); bpy.context.view_layer.update(); sc=bpy.context.scene; rows=[]; info={}; ov=bpy.context.view_layer.material_override; bpy.context.view_layer.material_override=None
    hid=[(o,o.hide_render) for o in sc.objects]
    for o,_ in hid: o.hide_render=True
    def out(name,objs,sz):
        body=[o for o in objs if not o.data.attributes.get("soft")]; cards=[o for o in objs if o.data.attributes.get("soft")]; res=[]
        if body: res.append(solid(_join(body,name),sz,max_tris))
        for o in cards:
            k=o.data.materials[0].name; N=[v.vector.copy() for v in o.data.attributes["soft"].data]; o.data.normals_split_custom_set_from_vertices(N); o.data.materials[0]=bpy.data.materials.get("x_"+k) or _plain("x_"+k,leaf_image(k),True); o.name=name+"_"+k; res.append(o)
        pts=[C@(o.matrix_world@v.co) for o in res for v in o.data.vertices]; mid=Vector([(min(p[i] for p in pts)+max(p[i] for p in pts))/2 for i in range(3)])
        bpy.ops.object.select_all(action="DESELECT"); [o.select_set(True) for o in res]; bpy.ops.export_scene.gltf(filepath=os.path.join(folder,name+".glb"),use_selection=True,export_yup=True)
        info[name]=sum(len(p.vertices)-2 for o in res for p in o.data.polygons)
        for o in res: bpy.data.objects.remove(o)
        return mid
    P=placed(); mids={}
    for n in sorted({o.instance_collection.name for _,o in P}):
        c=bpy.data.collections[n]; mids[n]=out(n,_copy(c.objects),size if max(c["size"])>8 else size//2)
    for t,o in P:
        c=o.instance_collection.name; R=C@o.matrix_world.to_quaternion().to_matrix()@C.transposed(); p=C@o.matrix_world.translation+R@(mids[c]*o.scale.x)
        rows.append({"piece":c,"tier":t,"scale":round(o.scale.x,4),"cframe":[round(v,4) for v in [*p,*R[0],*R[1],*R[2]]]})
    for g in [o for o in bpy.data.collections[TIERS[0]].objects if o.get("support")]:
        n=max(1,math.ceil(math.sqrt(len(g.data.polygons)*2/max_tris))); xs=[v.co.x for v in g.data.vertices]; ys=[v.co.y for v in g.data.vertices]; x0,x1,y0,y1=min(xs),max(xs),min(ys),max(ys)
        for i in range(n):
            for j in range(n):
                q=_copy([g])[0]; import bmesh; bm=bmesh.new(); bm.from_mesh(q.data); w,h=(x1-x0)/n,(y1-y0)/n
                bmesh.ops.delete(bm,geom=[f for f in bm.faces if not(int(min(n-1,(f.calc_center_median().x-x0)/w))==i and int(min(n-1,(f.calc_center_median().y-y0)/h))==j)],context="FACES"); bm.to_mesh(q.data); bm.free(); nm=f"ground{i}{j}"; m=out(nm,[q],size)
                rows.append({"piece":nm,"tier":1,"scale":1,"cframe":[round(v,4) for v in m]+[1,0,0,0,1,0,0,0,1]})
    for o,h in hid: o.hide_render=h
    bpy.context.view_layer.material_override=ov; json.dump(rows,open(os.path.join(folder,"layout.json"),"w"))
    if "t_sky" in bpy.data.images: sky_faces(bpy.data.images["t_sky"],folder)
    return info
def sky_faces(im,folder,n=1024):
    w,h=im.size; a=np.empty(w*h*4,np.float32); im.pixels.foreach_get(a); a=a.reshape(h,w,4); v,u=np.mgrid[1:-1:n*1j,-1:1:n*1j]; o=np.ones_like(u)
    for f,(x,y,z) in dict(Ft=(u,o,v),Bk=(-u,-o,v),Rt=(o,-u,v),Lf=(-o,u,v),Up=(u,-v,o),Dn=(u,v,-o)).items():
        lon=np.arctan2(y,-x)/(2*np.pi)+.5; lat=np.arctan2(z,np.hypot(x,y))/np.pi+.5; p=a[np.clip((lat*h).astype(int),0,h-1),(lon*w).astype(int)%w]; i=bpy.data.images.new("f",n,n); i.pixels.foreach_set(p[::-1].ravel().astype(np.float32)); i.filepath_raw=os.path.join(folder,f"Sky{f}.png"); i.file_format="PNG"; i.save(); bpy.data.images.remove(i)
