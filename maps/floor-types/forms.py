import bpy, math, random
import bmesh, numpy as np
from mathutils import Vector, Matrix, noise
import tex
D2R=math.radians
def link(o): bpy.context.scene.collection.objects.link(o); return o
def mat(n): return bpy.data.materials.get(n) or bpy.data.materials.new(n)
def obj(bm,m,smooth=True):
    me=bpy.data.meshes.new(m); bm.to_mesh(me); bm.free(); me.materials.append(mat(m)); o=link(bpy.data.objects.new(m,me))
    if smooth: me.shade_smooth()
    return o
def at(o,loc=(0,0,0),rot=(0,0,0),scale=1):
    """move, turn, scale. Calls stack: at(at(o, a), b) does a first, then b"""
    s=scale if hasattr(scale,"__len__") else (scale,)*3; o.matrix_basis=Matrix.LocRotScale(Vector(loc),__import__("mathutils").Euler([D2R(r) for r in rot]),Vector(s))@o.matrix_basis; return o
def bake_mods(o):
    dg=bpy.context.evaluated_depsgraph_get(); me=bpy.data.meshes.new_from_object(o.evaluated_get(dg)); old=o.data; o.modifiers.clear(); o.data=me; me.name=o.name; return o
Q=1.6   # how fine every sculpted piece is. 1 = the skill's default
def sculpt(objs,voxel,soften=3,wobble=0,wsize=6,tris=4000,sharp=None,seed=0):
    voxel=voxel/Q; soften=soften*2; tris=int(tris*Q*Q)
    """fuse parts into one hand-carved shape: no straight edge survives"""
    m=objs[0].data.materials[0]; V=[];F=[]; bpy.context.view_layer.update()
    for o in objs:
        n=len(V); V+=[o.matrix_world@v.co for v in o.data.vertices]; F+=[[i+n for i in p.vertices] for p in o.data.polygons]; bpy.data.objects.remove(o)
    me=bpy.data.meshes.new(m.name); me.from_pydata(V,[],F); me.materials.append(m); o=link(bpy.data.objects.new(m.name,me))
    r=o.modifiers.new("r","REMESH"); r.mode="VOXEL"; r.voxel_size=voxel; r.use_smooth_shade=True
    s=o.modifiers.new("s","SMOOTH"); s.iterations=soften; s.factor=.5; bake_mods(o)
    if wobble:
        off=Vector((seed*7.3,seed*3.1,0))
        for v in o.data.vertices: v.co+=noise.noise_vector(v.co/wsize+off)*wobble+noise.noise_vector(v.co/(wsize*.37)+off)*wobble*.35
    n=len(o.data.polygons)*2
    if n>tris: d=o.modifiers.new("d","DECIMATE"); d.ratio=tris/n; bake_mods(o)
    o.data.shade_smooth()
    if sharp: o.data.set_sharp_from_angle(angle=D2R(sharp))
    return o
def block(w,d,h,m):
    bm=bmesh.new(); bmesh.ops.create_cube(bm,size=1)
    for v in bm.verts: v.co=(v.co.x*w,v.co.y*d,(v.co.z+.5)*h)
    return obj(bm,m,False)
def chunk(w,d,h,m,seed=0,cuts=10):
    rng=random.Random(seed); bm=bmesh.new(); bmesh.ops.create_cube(bm,size=2)
    for _ in range(cuts):
        n=Vector((rng.uniform(-1,1),rng.uniform(-1,1),rng.uniform(-.25,.9))).normalized()
        c=bmesh.ops.bisect_plane(bm,geom=bm.verts[:]+bm.edges[:]+bm.faces[:],plane_co=n*rng.uniform(.78,1.08),plane_no=n,clear_outer=True)
        e=[x for x in c["geom_cut"] if isinstance(x,bmesh.types.BMEdge)]
        if e: bmesh.ops.contextual_create(bm,geom=e)
    for v in bm.verts: v.co=(v.co.x*w/2,v.co.y*d/2,(v.co.z+1)*h/2)
    return obj(bm,m,False)
def stone(w,d,h,m="rock",seed=0,parts=3,tris=1200):
    r=random.Random(seed); P=[chunk(w,d,h,m,seed)]
    for i in range(parts-1):
        a=r.uniform(0,6.28); k=r.uniform(.4,.7); P.append(at(chunk(w*k,d*k,h*r.uniform(.45,.95),m,seed*13+i+1),(math.cos(a)*w*.36,math.sin(a)*d*.36,0),(0,0,r.uniform(0,90))))
    q=max(w,d,h); return sculpt(P,q/34,2,q*.012,q*.3,tris,seed=seed)
def sweep(pts,radii,m,sides=9):
    bm=bmesh.new(); rings=[]; pts=[Vector(p) for p in pts]; up=Vector((.3,.9,.1)).normalized()
    for i,(p,r) in enumerate(zip(pts,radii)):
        t=(pts[min(i+1,len(pts)-1)]-pts[max(i-1,0)]).normalized(); x=t.cross(up).normalized(); y=t.cross(x)
        rings.append([bm.verts.new(p+(x*math.cos(a)+y*math.sin(a))*r) for a in [k*6.2832/sides for k in range(sides)]])
    for a,b in zip(rings,rings[1:]):
        for k in range(sides): bm.faces.new((a[k],a[(k+1)%sides],b[(k+1)%sides],b[k]))
    bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1]); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); return obj(bm,m)
def curve(a,b,bend,n=9):
    a,b,c=Vector(a),Vector(b),Vector(bend); return [a*(1-t)**2+(a*.5+b*.5+c)*2*t*(1-t)+b*t*t for t in [i/(n-1) for i in range(n)]]
def card_mesh(items,m):
    """items: (center, right, up, normal, tint) quads with soft normals stored for the shader and export"""
    me=bpy.data.meshes.new(m); V=[];F=[];UV=[];N=[];T=[]
    for c,r,u,n,t in items:
        k=len(V); V+=[c-r-u,c+r-u,c+r+u,c-r+u]; F.append((k,k+1,k+2,k+3)); UV+=[(0,0),(1,0),(1,1),(0,1)]; N+=[n]*4 if not isinstance(n,list) else n; T+=[t]*4
    me.from_pydata(V,[],F); uv=me.uv_layers.new(name="UVMap"); uv.data.foreach_set("uv",[x for p in UV for x in p])
    a=me.attributes.new("soft","FLOAT_VECTOR","POINT"); a.data.foreach_set("vector",[x for n in N for x in n]); a=me.attributes.new("tint","FLOAT","POINT"); a.data.foreach_set("value",T)
    me.materials.append(mat(m)); me.shade_smooth(); me.normals_split_custom_set_from_vertices(N); return link(bpy.data.objects.new(m,me))
def pad(c,rx,ry,rz,n,m,seed,size=.5,core="leafcore"):
    """one cloud of leaves: dark core + cards pointing out, all normals from the cloud"""
    r=random.Random(seed); c=Vector(c); items=[]; bm=bmesh.new(); bmesh.ops.create_icosphere(bm,subdivisions=2,radius=1)
    for v in bm.verts:
        k=.80+.10*noise.noise(v.co*2+Vector((seed,0,0))); v.co=c+Vector((v.co.x*rx*k,v.co.y*ry*k,max(v.co.z,-.45)*rz*k))
    o=[obj(bm,core)]
    for i in range(n):
        z=1-(i+.5)/n*1.55; a=i*2.39996+r.uniform(-.3,.3); q=math.sqrt(max(0,1-z*z)); d=Vector((math.cos(a)*q,math.sin(a)*q,z)); p=c+Vector((d.x*rx,d.y*ry,max(d.z,-.45)*rz))*r.uniform(.82,1.0)
        nrm=Vector((d.x/rx,d.y/ry,d.z/rz)).normalized(); s=size*min(rx,ry)*r.uniform(.75,1.25); face=(nrm+Vector((r.gauss(0,.45),r.gauss(0,.45),r.gauss(0,.35)))).normalized()
        x=face.cross(Vector((r.uniform(-1,1),r.uniform(-1,1),.2))).normalized(); y=face.cross(x); items.append((p,x*s,y*s,(nrm*.75+d*.4).normalized(),max(0,min(1,.5+.5*d.z+r.gauss(0,.10)))))
    o.append(card_mesh(items,m)); return o
def tree(h,spread,seed,m="leaf",limbs=5,cards=70,lean=.25,wood="bark"):
    """twisting trunk that forks into limbs, each limb holding a flat cloud"""
    r=random.Random(seed); la=r.uniform(0,6.28); fork=Vector((math.cos(la)*lean*h*.5,math.sin(la)*lean*h*.5,h*r.uniform(.42,.5))); R=h*.055; W=[]; L=[]
    side=Vector((-math.sin(la),math.cos(la),0))*h*.14; pts=curve((0,0,-h*.03),fork,side); W.append(sweep(pts,[R*(1.75-1.0*(i/8)**.55) for i in range(9)],wood))
    for k in range(4): a=k*1.57+r.uniform(-.4,.4); W.append(sweep(curve((0,0,h*.09),(math.cos(a)*R*3.6,math.sin(a)*R*3.6,-h*.04),(math.cos(a)*R,math.sin(a)*R,h*.02),6),[R*(1-.14*i) for i in range(6)],wood,7))
    a0=r.uniform(0,6.28); out=[]
    for k in range(limbs):
        a=a0+k*6.2832/limbs+r.uniform(-.25,.25); q=spread*(r.uniform(.40,.62) if k else .08); z=h*(r.uniform(.70,.88) if k else .95); e=fork+Vector((math.cos(a)*q,math.sin(a)*q,z-fork.z))
        W.append(sweep(curve(fork-Vector((0,0,h*.02)),e,Vector((math.cos(a)*q*.25,math.sin(a)*q*.25,-h*.05)),8),[R*(.72-.07*i) for i in range(8)],wood,7)); pr=spread*r.uniform(.30,.42)*(1.15 if not k else 1)
        out+=pad(e+Vector((0,0,h*.03)),pr,pr*r.uniform(.8,1),pr*r.uniform(.42,.55),cards,m,seed*31+k,.42)
    return [sculpt(W,h/95,2,h*.004,h*.12,2600,seed=seed)]+out
def palm(h,seed,wood="bark",m="frond",n=18):
    r=random.Random(seed); a=r.uniform(0,6.28); top=Vector((math.cos(a)*h*.28,math.sin(a)*h*.28,h)); pts=curve((0,0,-.3),top,(-math.cos(a)*h*.10,-math.sin(a)*h*.10,0),15)
    P=[sweep(pts,[h*(.052-.026*(i/14)**.6)*(1.12 if i%2 else .95) for i in range(15)],wood,10)]; V=[];F=[];UV=[];N=[];T=[]; L=h*.50
    for k in range(n):
        b=k*2.39996; lift=1.05-1.15*(k/n)+r.uniform(-.1,.1); d=Vector((math.cos(b),math.sin(b),0)); s=Vector((-d.y,d.x,0)); base=len(V); S=8; le=L*r.uniform(.85,1.1); wd=le*.36
        for i in range(S+1):
            t=i/S; c=top+d*(le*(t*.92))*(1-.12*t)+Vector((0,0,le*(lift*t*.75-1.05*t*t*(.55+.3*lift))+h*.01)); 
            for j in(-1,0,1): V.append(c+s*j*wd*.5+Vector((0,0,-abs(j)*wd*.20))); UV.append((.5+j*.36,.03+t*.94)); N.append((Vector((0,0,1))*.8+d*(t*.7)+s*j*.35).normalized()); T.append(min(1,.35+.45*lift+.2*(1-t)))
        for i in range(S):
            for j in(0,1): q=base+i*3+j; F.append((q+3,q+4,q+1,q))
    me=bpy.data.meshes.new(m); me.from_pydata(V,[],F); uv=me.uv_layers.new(name="UVMap"); uv.data.foreach_set("uv",[x for p in me.polygons for i in p.vertices for x in UV[i]])
    x=me.attributes.new("soft","FLOAT_VECTOR","POINT"); x.data.foreach_set("vector",[c for n_ in N for c in n_]); x=me.attributes.new("tint","FLOAT","POINT"); x.data.foreach_set("value",T); me.materials.append(mat(m)); me.shade_smooth(); me.normals_split_custom_set_from_vertices(N); P.append(link(bpy.data.objects.new(m,me)))
    return P
def peak(r,h,m,seed):
    """far mountain: steep ridged spire with shoulders"""
    q=random.Random(seed); P=[]
    for i in range(4):
        k=1 if not i else q.uniform(.4,.72); a=q.uniform(0,6.28); d=0 if not i else r*q.uniform(.5,.95)
        o=turned([(r*k*(1-t)**1.25+r*.01,h*k*t) for t in [j/12 for j in range(13)]],m,14)
        for v in o.data.vertices: b=math.atan2(v.co.y,v.co.x); s=1+.26*math.sin(b*3+i+seed)+.14*math.sin(b*7+seed*2+v.co.z/h*5); v.co.x*=s; v.co.y*=s
        P.append(at(o,(math.cos(a)*d,math.sin(a)*d,0)))
    return sculpt(P,h/60,1,h*.02,h*.16,2600,seed=seed)
def tuft(s,seed,m="blades",n=5):
    r=random.Random(seed); it=[]
    for i in range(n): a=i*3.1416/n+r.uniform(-.2,.2); x=Vector((math.cos(a),math.sin(a),0)); it.append((Vector((r.uniform(-.3,.3)*s,r.uniform(-.3,.3)*s,s*.47)),x*s*.62,Vector((0,0,s*.5)),Vector((0,0,1)),r.uniform(.45,.9)))
    return [card_mesh(it,m)]
def vines(w,h,seed,m="vine",n=5):
    r=random.Random(seed); it=[]
    for i in range(n): hh=h*r.uniform(.45,1)*.5; it.append((Vector((-w/2+w*(i+.5)/n+r.uniform(-.1,.1)*w/n,r.uniform(-.25,.25),h-hh)),Vector((w/n*.8,r.uniform(-.2,.2),0)),Vector((0,0,hh)),Vector((r.uniform(-.3,.3),-.85,.45)).normalized(),r.uniform(.3,.8)))
    return [card_mesh(it,m)]
def cutout(outline,holes,depth,m,round_=.12):
    """2D shape with holes, extruded, edges rounded. x,z plane, faces -y"""
    cu=bpy.data.curves.new(m,"CURVE"); cu.dimensions="2D"; cu.fill_mode="BOTH"; cu.extrude=depth/2-round_; cu.bevel_depth=round_; cu.bevel_resolution=1; cu.offset=-round_
    for P in [outline]+holes:
        s=cu.splines.new("POLY"); s.points.add(len(P)-1); s.use_cyclic_u=True
        for p,(x,y) in zip(s.points,P): p.co=(x,y,0,1)
    o=link(bpy.data.objects.new(m,cu)); dg=bpy.context.evaluated_depsgraph_get(); me=bpy.data.meshes.new_from_object(o.evaluated_get(dg)); bpy.data.objects.remove(o)
    me.transform(Matrix.Rotation(D2R(90),4,"X")); me.materials.clear(); me.materials.append(mat(m)); me.shade_smooth(); me.set_sharp_from_angle(angle=D2R(40)); return link(bpy.data.objects.new(m,me))
def arch(x,w,h,n=10): return [(x-w/2,0)]+[(x-w/2*math.cos(math.pi*i/n),h-w/2+w/2*math.sin(math.pi*i/n)) for i in range(n+1)]+[(x+w/2,0)]
def turned(profile,m,sides=20,uvs=(6,.1)):
    bm=bmesh.new(); R=[[bm.verts.new((math.cos(k*6.28319/sides)*r,math.sin(k*6.28319/sides)*r,z)) for k in range(sides)] for r,z in profile]
    for a,b in zip(R,R[1:]):
        for k in range(sides): bm.faces.new((a[k],a[(k+1)%sides],b[(k+1)%sides],b[k]))
    bm.faces.new(R[0][::-1]); bm.faces.new(R[-1]); uv=bm.loops.layers.uv.new("UVMap"); mr=max(r for r,_ in profile)
    for fc in bm.faces:
        for lp in fc.loops: a=math.atan2(lp.vert.co.y,lp.vert.co.x); a=a+6.28319 if a<fc.calc_center_median().angle(Vector((1,0,0)),0)*0-0 and max(math.atan2(q.vert.co.y,q.vert.co.x) for q in fc.loops)>2.6 and a<0 else a; lp[uv].uv=(a/6.28319*uvs[0],lp.vert.co.z*uvs[1])
    o=obj(bm,m); o.data.set_sharp_from_angle(angle=D2R(42)); return o

def wobble(o,amt,size,seed=0):
    for v in o.data.vertices: v.co+=noise.noise_vector(v.co/size+Vector((seed*5.1,0,0)))*amt
    return o
def bend(o,radius):
    """wrap a flat wall (x) around a circle; its front faces the center"""
    for v in o.data.vertices: a=v.co.x/radius; R=radius+v.co.y; v.co=Vector((math.sin(a)*R,math.cos(a)*R-radius,v.co.z))
    return o
def around(o,r,deg,z): a=D2R(deg); return at(o,(math.sin(a)*r,-math.cos(a)*r,z),(0,0,deg))

# ---------- water, mist and light
def lake(w,d,at_,height,step=2.6):
    """water sheet at z=0. height(x,y) is the ground, used for foam lines at the shore"""
    bm=bmesh.new(); bmesh.ops.create_grid(bm,x_segments=int(w/step),y_segments=int(d/step),size=1)
    for v in bm.verts: v.co=Vector((v.co.x*w/2+at_[0],v.co.y*d/2+at_[1],0))
    o=obj(bm,"water"); a=o.data.attributes.new("depth","FLOAT","POINT"); a.data.foreach_set("value",[-height(v.co.x,v.co.y) for v in o.data.vertices]); return fx(o)
def fx(o,loc=None,yaw=0,lean=0):
    if loc: at(o,loc,(0,lean,yaw))
    for u in list(o.users_collection): u.objects.unlink(o)
    bpy.data.collections["1_ground"].objects.link(o); o.visible_shadow=False; return o
def face(p,eye): return math.degrees(math.atan2(p[1]-eye[1],p[0]-eye[0]))-90
def sheet(m,w,h,loc,eye,lean=0):
    """soft card facing the camera: m = 'mist' or 'ray'"""
    bm=bmesh.new(); f=bm.faces.new([bm.verts.new(p) for p in((-w/2,0,-h/2),(w/2,0,-h/2),(w/2,0,h/2),(-w/2,0,h/2))]); uv=bm.loops.layers.uv.new("UVMap")
    for l,q in zip(f.loops,((0,0),(1,0),(1,1),(0,1))): l[uv].uv=q
    return fx(obj(bm,m),loc,face(loc,eye)*(1 if m=="mist" else .3),lean)
def fall(w,h,loc,yaw=0,out=4):
    """waterfall: loc is the lip, it pours toward its own front (-y)"""
    bm=bmesh.new(); uv=bm.loops.layers.uv.new("UVMap"); N=12; R=[[bm.verts.new((x*w/2*(1+.15*t),-out*(1-(1-t)**2.2),-h*t**1.5)) for x in(-1,-.33,.33,1)] for t in[i/N for i in range(N+1)]]
    for i in range(N):
        for k in range(3):
            f=bm.faces.new((R[i][k],R[i][k+1],R[i+1][k+1],R[i+1][k]))
            for l,(a,b) in zip(f.loops,((k,i),(k+1,i),(k+1,i+1),(k,i+1))): l[uv].uv=(a/3,1-b/N)
    return fx(obj(bm,"falls"),loc,yaw)
def flowers(seed): return pad((0,0,.7),1.5,1.3,1.2,26,"leaf",seed,.5)+[card_mesh([(Vector((math.cos(k*2.4)*1.1*(k/9)**.5,math.sin(k*2.4)*1.1*(k/9)**.5,1.75+.15*math.sin(k))),Vector((.42,0,0)),Vector((0,.42,.1)),Vector((0,0,1)),.8) for k in range(10)],"flower")]
def bush(seed): return pad((0,0,1.5),3.6,3.2,2.7,70,"leaf",seed,.42)+pad((3.2,.8,.9),2.2,2,1.8,40,"leaf2",seed+1,.45)
