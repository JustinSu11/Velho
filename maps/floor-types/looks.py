import bpy, math, os
import numpy as np
from mathutils import Vector
import tex
LEAVES={}   # leaf materials, remembered for export
def lin(h):
    v=[int(h[i:i+2],16)/255 for i in (1,3,5)]; return [c/12.92 if c<.04 else ((c+.055)/1.055)**2.4 for c in v]+[1]
def image(name,a):
    a=np.asarray(a,np.float32); n,w=a.shape[:2]
    if a.shape[2]==3: a=np.concatenate([a,np.ones((n,w,1),np.float32)],2)
    im=bpy.data.images.get(name) or bpy.data.images.new(name,w,n,alpha=True); im.alpha_mode="CHANNEL_PACKED"; im.pixels.foreach_set(np.clip(a[::-1],0,1).ravel()); im.pack(); return im
class G:
    """tiny node helper"""
    def __init__(s,t): s.t=t; t.nodes.clear()
    def n(s,k,o=0,**v):
        x=s.t.nodes.new("ShaderNode"+k); ins=v.pop("i",{})
        for a,b in v.items(): setattr(x,a,b)
        for a,b in ins.items():
            if isinstance(b,bpy.types.NodeSocket): s.t.links.new(b,x.inputs[a])
            else: x.inputs[a].default_value=b
        return x.outputs[o]
    def m(s,op,a,b=0,c=None): 
        i={0:a,1:b}; 
        if c is not None: i[2]=c
        return s.n("Math",operation=op,i=i)
    def rng(s,x,a,b,c=0,d=1): return s.n("MapRange",i={0:x,1:a,2:b,3:c,4:d})
    def smooth(s,x,a,b): return s.n("MapRange",interpolation_type="SMOOTHSTEP",i={0:x,1:a,2:b})
    def mix(s,f,a,b,mode="MIX"): return s.n("Mix",2,data_type="RGBA",blend_type=mode,clamp_result=False,i={0:f,6:a,7:b})
AIR=dict(spots=[],cloud=(.011,.46,.56,3.0),cool="#5A7FD8",near="#4C9BE0",far="#A6D6F2",d=320,start=70,mist="#D8F0F7",mist_z=6,mist_d=170,mist_max=.42,sun=(48,35))
def sun_dir(): 
    e,a=[math.radians(x) for x in AIR["sun"]]; v=Vector((0,0,1)); v.rotate(__import__("mathutils").Euler((math.pi/2-e,0,a))); return v
def air(g,sh):
    """every surface fades: near haze is blue, far haze is sky, low ground gets mist"""
    d=g.n("CameraData",2); f=g.m("SUBTRACT",1,g.m("EXPONENT",g.m("MULTIPLY",g.m("DIVIDE",g.m("MAXIMUM",g.m("SUBTRACT",d,AIR["start"]),0),AIR["d"]),-1)))
    col=g.mix(g.smooth(d,AIR["start"],AIR["d"]*2.2),lin(AIR["near"]),lin(AIR["far"]))
    z=g.n("SeparateXYZ",2,i={0:g.n("NewGeometry",0)}); mz=g.m("MULTIPLY",g.rng(z,AIR["mist_z"],AIR["mist_z"]+26,1,0),g.rng(d,AIR["start"],AIR["mist_d"]*2,0,AIR["mist_max"])); col=g.mix(mz,col,lin(AIR["mist"])); f=g.m("MAXIMUM",f,mz)
    return g.n("MixShader",i={0:f,1:sh,2:g.n("Emission",i={0:col})})
def cloud(g):
    """big soft cloud shadows shared by every surface: 1 = sunlit patch, 0 = shade"""
    k,a,b,s=AIR["cloud"]; p=g.n("NewGeometry",0); v=g.smooth(g.n("TexNoise",0,i={0:g.n("Mapping",i={0:p,1:(s*9,s*5,0),3:(1,1,0)}),2:k,3:2}),a,b)
    for x,y,r in AIR["spots"]: v=g.m("MAXIMUM",v,g.rng(g.n("VectorMath",1,operation="DISTANCE",i={0:g.n("Mapping",i={0:p,3:(1,1,0)}),1:(x,y,0)}),r*.6,r,1,0))
    return v
def out(g,s): g.t.links.new(s,g.t.nodes.new("ShaderNodeOutputMaterial").inputs[0])
def tree_of(m): 
    if not m.node_tree: m.use_nodes=True
    return m.node_tree
def solid(name,img,scale=.12,top=None,topscale=.10,uv=False,shade="#4A5FA0",glow=0,moss=(.50,.66),amount=.55,edge=.5,rough=.95,fine=.5):
    """painted surface: texture x bottom-to-top gradient x light edges, moss where it faces up"""
    m=bpy.data.materials.get(name) or bpy.data.materials.new(name); g=G(tree_of(m)); co=g.n("TexCoord",3); s=lambda k:g.n("Mapping",i={0:co,3:(k,k,k)})
    box=lambda im,k:g.n("TexImage",image=im,projection="BOX",projection_blend=.35,i={0:s(k)})
    c=g.n("TexImage",image=img) if uv else box(img,scale); geo=lambda o:g.n("NewGeometry",o)
    gen=g.n("SeparateXYZ",2,i={0:g.n("TexCoord",0)}); c=g.mix(g.rng(gen,0,.75,amount,0),c,g.mix(1,c,lin(shade),"MULTIPLY"))
    c=g.mix(edge,c,g.mix(1,c,g.rng(geo(7),.44,.56,.45,1.75),"MULTIPLY"))
    if top:
        nz=g.n("SeparateXYZ",2,i={0:geo(1)}); w=g.n("TexNoise",0,i={0:geo(0),2:.35,3:3}); mk=g.smooth(g.m("ADD",nz,g.m("MULTIPLY",g.m("SUBTRACT",w,.5),.9)),*moss); c=g.mix(mk,c,box(top,topscale))
    v=g.n("ObjectInfo",5); c=g.n("HueSaturation",i={0:g.rng(v,0,1,.49,.51),2:g.rng(v,0,1,.9,1.1),4:c}); m["albedo"]=c.node.name; c=g.mix(g.m("MULTIPLY",g.m("SUBTRACT",1,cloud(g)),.62),c,g.mix(1,c,lin(AIR["cool"]),"MULTIPLY"))
    if fine:                                                                    # chips, pits and hairline cracks that hold up at arm's length
        k=(1.6 if uv else scale)*4.3; f=g.n("RGBToBW",i={0:g.n("TexImage",image=FINE[0] or fine_tex(),projection="BOX",projection_blend=.3,i={0:s(min(k,.42))})}); f2=g.n("RGBToBW",i={0:g.n("TexImage",image=FINE[0],projection="BOX",projection_blend=.3,i={0:s(min(k,.42)*.27)})}); h=g.m("ADD",g.m("MULTIPLY",f,.45),g.m("MULTIPLY",f2,.55))
        c=g.mix(fine,c,g.mix(1,c,g.rng(h,.2,.8,.5,1.5),"MULTIPLY")); nb=g.n("Bump",i={"Strength":min(1,fine*1.1),"Distance":.13,"Height":g.m("ADD",h,g.m("MULTIPLY",g.n("RGBToBW",i={0:c}),.7))}); b=g.n("BsdfDiffuse",i={0:c,2:nb})
    else: b=g.n("BsdfDiffuse",i={0:c})
    if glow: b=g.n("AddShader",i={0:b,1:g.n("Emission",i={0:c,1:glow})})
    out(g,air(g,b)); return m
FINE=[None]
def fine_tex(n=1024):
    """a gray tile: grain, pits, and thin cracks with a lit lip"""
    v=tex.fbm(n,24,2,4)*.55+tex.fbm(n,90,5,2)*.25+.12; w=np.abs(tex.fbm(n,7,11,4)-.5); cr=np.clip(1-w*46,0,1)*(tex.fbm(n,5,13,2)>.47); p=np.clip((tex.fbm(n,60,17,2)-.66)*6,0,1); v=v-cr*.42-p*.25+np.roll(cr,(3,3),(0,1))*(1-cr)*.18
    st=tex.strokes(np.clip(v,0,1),["#101010","#606060","#A8A8A8","#FFFFFF"],5200,20,5,.8,.9,3,.05)[...,:1]; v=np.clip(v[...,None]*.6+st*.4,0,1); FINE[0]=image("t_fine",np.repeat(v,3,2)); return FINE[0]
def leafy(name,img,dark,mid,light,cut=.5,gloss=0):
    """leaf cards lit as ONE soft cloud: shade stays cool and saturated, never black"""
    m=bpy.data.materials.get(name) or bpy.data.materials.new(name); g=G(tree_of(m)); t=g.n("TexImage",image=img); al=g.n("TexImage",1,image=img); L=sun_dir()
    n=g.n("VectorTransform",vector_type="NORMAL",convert_from="OBJECT",convert_to="WORLD",i={0:g.n("Attribute",1,attribute_name="soft")}); d=g.n("VectorMath",1,operation="DOT_PRODUCT",i={0:g.n("VectorMath",operation="NORMALIZE",i={0:n}),1:L})
    tint=g.n("Attribute",2,attribute_name="tint"); lum=g.n("RGBToBW",i={0:t}); v=g.m("ADD",g.m("ADD",g.m("MULTIPLY",d,.42),g.m("MULTIPLY",tint,.42)),g.m("MULTIPLY",g.m("SUBTRACT",lum,.22),.7)); r=g.n("ObjectInfo",5); v=g.m("ADD",v,g.rng(r,0,1,-.06,.06)); ck=cloud(g); v=g.m("SUBTRACT",v,g.m("MULTIPLY",g.m("SUBTRACT",1,ck),.20))
    LEAVES[name]=(img.name,dark,mid,light)
    c=g.mix(g.smooth(v,.12,.42),lin(dark),lin(mid)); c=g.mix(g.smooth(v,.48,.74),c,lin(light)); c=g.n("HueSaturation",i={0:g.rng(r,0,1,.485,.515),4:c}); c=g.mix(g.m("MULTIPLY",g.m("SUBTRACT",1,ck),.45),c,g.mix(1,c,lin("#7FA8E6"),"MULTIPLY"))
    lit=g.n("BsdfDiffuse",i={0:c,2:n}); s=g.n("AddShader",i={0:g.n("MixShader",i={0:.35,1:g.n("Emission",i={0:c,1:.0}),2:lit}),1:g.n("Emission",i={0:c,1:.62})}); s=air(g,s)
    out(g,g.n("MixShader",i={0:g.m("GREATER_THAN",al,cut),1:g.n("BsdfTransparent"),2:s})); return m
def flat(name,hexc,glow=0):
    m=bpy.data.materials.get(name) or bpy.data.materials.new(name); g=G(tree_of(m)); s=g.n("BsdfDiffuse",i={0:lin(hexc)}); m["flat"]=hexc
    if glow: s=g.n("AddShader",i={0:s,1:g.n("Emission",i={0:lin(hexc),1:glow})})
    out(g,air(g,s)); return m
def water_mat(name,caust,deep="#0E6FB5",shallow="#35C4D6",foam="#F2FCFF",scale=.03):
    m=bpy.data.materials.get(name) or bpy.data.materials.new(name); g=G(tree_of(m)); p=g.n("NewGeometry",0); dp=g.n("Attribute",2,attribute_name="depth")
    im=lambda k,r:g.n("TexImage",image=caust,i={0:g.n("Mapping",i={0:p,2:(0,0,r),3:(k,k,k)})}); c=g.mix(g.smooth(dp,.3,7),lin(shallow),lin(deep)); w=g.n("TexNoise",0,i={0:p,2:.25,3:3}); big=g.n("TexNoise",0,i={0:p,2:.02,3:2})
    c=g.mix(g.m("MULTIPLY",g.rng(big,.35,.65,0,1),.35),c,lin(shallow)); k=g.m("MULTIPLY",g.n("RGBToBW",i={0:im(scale,.3)}),g.rng(big,.4,.62,.15,.8)); c=g.mix(k,c,lin(foam)); k2=g.n("RGBToBW",i={0:im(scale*2.7,1.1)}); c=g.mix(g.m("MULTIPLY",k2,.25),c,lin(foam))
    e=g.m("ADD",dp,g.m("MULTIPLY",g.m("SUBTRACT",w,.5),1.6)); c=g.mix(g.m("MAXIMUM",g.rng(e,.35,.75,.95,0),g.m("MULTIPLY",g.m("LESS_THAN",g.m("ABSOLUTE",g.m("SUBTRACT",e,1.7)),.16),.6)),c,lin(foam))
    s=g.n("AddShader",i={0:g.n("BsdfDiffuse",i={0:g.mix(1,c,(.6,.6,.6,1),"MULTIPLY")}),1:g.n("Emission",i={0:c,1:.45})}); s=g.n("MixShader",i={0:g.m("MULTIPLY",g.n("Fresnel",i={0:1.2}),.8),1:s,2:g.n("BsdfGlossy",i={1:.12})}) ; out(g,air(g,s)); return m
def alpha_glow(name,img,color,strength=1,fade=1):
    """waterfalls, mist sheets, light shafts"""
    m=bpy.data.materials.get(name) or bpy.data.materials.new(name); g=G(tree_of(m)); t=g.n("TexImage",image=img); a=g.n("TexImage",1,image=img); out(g,g.n("MixShader",i={0:g.m("MULTIPLY",a,fade),1:g.n("BsdfTransparent"),2:air(g,g.n("Emission",i={0:g.mix(1,t,lin(color),"MULTIPLY"),1:strength}))})); return m
def sky_light(img,fill="#6E93F0",amount=1.0,sun_hex="#FFF0CC",power=4.2,turn=0,below="#4F8FB0"):
    sc=bpy.context.scene; w=sc.world or bpy.data.worlds.new("sky"); sc.world=w; g=G(tree_of(w)); up=g.n("SeparateXYZ",2,i={0:g.n("TexCoord",0)})
    a=g.n("Background",i={0:g.n("TexEnvironment",image=img,i={0:g.n("Mapping",i={0:g.n("TexCoord",0),2:(0,0,math.radians(turn))})}),1:1}); b=g.n("Background",i={0:g.mix(g.smooth(up,-.5,.6),lin(below),lin(fill)),1:amount})
    g.t.links.new(g.n("MixShader",i={0:g.n("LightPath",0),1:b,2:a}),g.t.nodes.new("ShaderNodeOutputWorld").inputs[0])
    for o in [o for o in bpy.data.objects if o.type=="LIGHT"]: bpy.data.objects.remove(o)
    l=bpy.data.lights.new("sun","SUN"); l.energy=power; l.angle=.015; l.color=lin(sun_hex)[:3]; o=bpy.data.objects.new("sun",l); e,z=[math.radians(x) for x in AIR["sun"]]; o.rotation_euler=(math.pi/2-e,0,z); sc.collection.objects.link(o)
def grade(path,bloom=.30,sat=1.1,contrast=1.2,shadow="#1B3F96",lift=.10,tint=(.97,1.0,1.05)):
    """glow around bright areas, blue lifted shadows"""
    im=bpy.data.images.load(path); w,h=im.size; a=np.empty(w*h*4,np.float32); im.pixels.foreach_get(a); a=a.reshape(h,w,4)[...,:3]
    s=a[::4,::4]; L=s.mean(2,keepdims=True); b=s*np.clip((L-.72)*4,0,1)
    for _ in range(3):
        for ax in(0,1):
            k=max(2,w//4//45); c=np.cumsum(np.concatenate([np.repeat(np.take(b,[0],ax),k+1,ax),b,np.repeat(np.take(b,[-1],ax),k,ax)],ax),ax); n=c.shape[ax]; b=(np.take(c,range(2*k+1,n),ax)-np.take(c,range(0,n-2*k-1),ax))/(2*k+1)
    yi=np.minimum(np.arange(h)//4,b.shape[0]-1); xi=np.minimum(np.arange(w)//4,b.shape[1]-1); a=1-(1-np.clip(a,0,1))*(1-np.clip(b[yi][:,xi]*bloom,0,1))
    L=a@np.array([.3,.59,.11],np.float32); a=L[...,None]+(a-L[...,None])*sat; a=(a*np.array(tint,np.float32)-.5)*contrast+.5; sh=np.array(tex.rgb8(shadow)); a=a+sh*lift*np.clip(1-L*2.2,0,1)[...,None]
    o=np.ones((h,w,4),np.float32); o[...,:3]=np.clip(a,0,1); im.pixels.foreach_set(o.ravel()); im.filepath_raw=path; im.file_format="PNG"; im.save(); bpy.data.images.remove(im)

PALETTE=dict(   # 4 tones each: shade, body, light, highlight. Shade leans BLUE or PURPLE, highlight leans WARM
 rock=["#4C5574","#6C7694","#9299A8","#BDBBB4"], grass=["#2F7F4B","#58A44A","#86BE4C","#B5D45E"], bark=["#33273A","#5A3F46","#80584F","#AA8163"],
 wall=["#96503F","#B96A4F","#D58D66","#E8B384"], accent=["#1D3F86","#2A5CB0","#3A7BCB","#62A6E2"], trim=["#9A8672","#BDA788","#D9C6A0","#EFE2C2"],
 metal=["#B06A1E","#DE9A2C","#F6C44E","#FFE48E"], leaf=["#11576E","#1F8055","#93CB55"], leaf2=["#125C78","#2A9164","#B4D65A"], frond=["#0F5468","#23855A","#8FC654"], blades=["#1A6A58","#479C50","#9CCF58"], flower=["#A83A62","#E8604E","#FFC36B"],
 lamp="#FFC46A", dark="#2B2A4A", core="#17594F", water=["#0E6FB5","#35C4D6"], sky=["#0A66CF","#3A9FEB","#9FD6F3","#EEF3FB","#93ABDD"])
def materials(P={},n=512,sky_seed=8,sky_w=4096):
    """make every painted material from one palette. Returns the sky image."""
    P={**PALETTE,**P}; I=image; T=tex; rk=I("t_rock",T.rock(n,P["rock"],1)); gr=I("t_grass",T.grass(n,P["grass"],4)); bk=I("t_bark",T.bark(n,P["bark"],3)); wl=I("t_wall",T.brick(n,P["wall"],2)); ac=I("t_accent",T.brick(n,P["accent"],5,rows=10,per=5,gap=.05)); tr=I("t_trim",T.brick(n,P["trim"],6,rows=6,per=3,gap=.05)); me=I("t_metal",T.rock(n,P["metal"],9))
    solid("rock",rk,.07,top=gr,topscale=.06); solid("peak",rk,.008,amount=0,edge=.6); solid("bark",bk,.14); solid("ground",rk,.05,top=gr,topscale=.035,moss=(.62,.76),amount=0,edge=.2)
    solid("wall",wl,.07,top=gr,moss=(.62,.8)); solid("walluv",wl,uv=True); solid("accent",ac,.09); solid("trim",tr,.10,top=gr,moss=(.86,1.05)); solid("trimmoss",tr,.05,top=gr,moss=(.55,.75)); solid("metal",me,.2,glow=.10)
    flat("dark",P["dark"]); flat("lamp",P["lamp"],1.6); flat("leafcore",P["core"]); g3=["#1F6B52","#2F8F55","#5DB455","#A6DA62"]
    lf=I("t_leaf",T.cards(n,420,5,g3,size=.42)); leafy("leaf",lf,*P["leaf"]); leafy("leaf2",lf,*P["leaf2"]); leafy("flower",lf,*P["flower"]); leafy("frond",I("t_frond",T.cards(n,110,5,g3[1:],"frond")),*P["frond"]); leafy("blades",I("t_blades",T.cards(n,70,6,g3[1:],"grass")),*P["blades"]); leafy("vine",I("t_vine",T.cards(n,150,7,g3[:3],"vine",size=.8)),*P["leaf"])
    a,e=T.falls(n,3); f=np.ones((n,n,4),np.float32); f[...,:3]=T.ramp(a,[P["water"][1],"#BDEBF8","#FFFFFF"]); f[...,3]=np.clip(e*(.55+a),0,1); alpha_glow("falls",I("t_falls",f),"#FFFFFF")
    y,x=np.mgrid[0:256,0:256]/255; q=np.ones((256,256,4),np.float32); q[...,3]=np.clip(1-((x-.5)**2*4+(y-.5)**2*4),0,1)**1.3*(.35+.65*T.fbm(256,4,9,3)); alpha_glow("mist",I("t_mist",q),AIR["mist"],1,.42)
    q=np.ones((256,256,4),np.float32); q[...,3]=np.clip(1-np.abs(x-.5)*2,0,1)**1.5*np.clip(np.minimum(y*3,(1-y)*1.5),0,1); alpha_glow("ray",I("t_ray",q),"#FFF2CF",1,.16)
    water_mat("water",I("t_caustic",np.repeat(T.water(n,8)[...,None],3,2)),*P["water"]); return I("t_sky",T.sky(sky_w,sky_seed,*P["sky"]))

def style_check(path):
    """is it painterly or low-poly? Numbers measured on the reference video's stills"""
    im=bpy.data.images.load(path); w,h=im.size; a=np.empty(w*h*4,np.float32); im.pixels.foreach_get(a); bpy.data.images.remove(im); k=max(1,h//540); a=a.reshape(h,w,4)[::k,::k,:3]
    l=np.where(a<.04045,a/12.92,((a+.055)/1.055)**2.4); X=l@np.array([[.4124,.2126,.0193],[.3576,.7152,.1192],[.1805,.0722,.9505]])/np.array([.9505,1,1.089]); f=np.where(X>.008856,np.cbrt(X),7.787*X+.1379); L=116*f[...,1]-16; b=200*(f[...,1]-f[...,2])
    c=np.pad(np.cumsum(np.cumsum(np.stack([L,L*L]),1),2),((0,0),(1,0),(1,0))); n=9; box=(c[:,n:,n:]-c[:,:-n,n:]-c[:,n:,:-n]+c[:,:-n,:-n])/n/n; sd=np.sqrt(np.maximum(box[1]-box[0]**2,0)); lo,hi=np.percentile(L,[5,95])
    r=dict(shadow_blue=round(float(-b[L<np.percentile(L,25)].mean()),1),flat=round(float((sd<.8).mean()),2),darkest=round(float(lo)),brightest=round(float(hi)))
    r["pass"]=bool(r["shadow_blue"]>=8 and r["flat"]<=.27 and r["darkest"]<=42 and r["brightest"]>=85); return r
