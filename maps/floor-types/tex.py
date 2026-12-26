import numpy as np
def rgb8(h): return np.array([int(h[i:i+2],16) for i in (1,3,5)],np.float32)/255
def noise(n,cells,seed):
    """tileable smooth noise 0..1"""
    r=np.random.default_rng(seed); g=r.random((cells,cells),np.float32)
    x=np.arange(n)*cells/n; i=x.astype(int); f=x-i; f=f*f*(3-2*f); j=(i+1)%cells
    a=g[i][:,i]*(1-f)+g[i][:,j]*f; b=g[j][:,i]*(1-f)+g[j][:,j]*f
    return (a*(1-f[:,None])+b*f[:,None]).astype(np.float32)
def fbm(n,cells,seed,oct=4):
    s=sum(noise(n,cells*2**k,seed+k)*.5**k for k in range(oct)); return (s-s.min())/(s.max()-s.min())
def ramp(t,cols):
    c=np.stack([rgb8(h) for h in cols]); t=np.clip(t,0,1)*(len(cols)-1); i=np.minimum(t.astype(int),len(cols)-2)
    f=(t-i)[...,None]; return c[i]*(1-f)+c[i+1]*f
def strokes(val,cols,n,length,width,angle,spread,seed,jitter=.12):
    """repaint a value field with brush dabs: each dab is ONE color"""
    N=val.shape[0]; r=np.random.default_rng(seed); out=ramp(val,cols).astype(np.float32)
    m=int(length)+2; yy,xx=np.mgrid[-m:m+1,-m:m+1].astype(np.float32)
    for _ in range(n):
        x,y=r.integers(0,N,2); a=angle+r.normal(0,spread); L=length*r.uniform(.5,1); W=width*r.uniform(.5,1)
        u=(xx*np.cos(a)+yy*np.sin(a))/L; v=(-xx*np.sin(a)+yy*np.cos(a))/W; v=v+.35*u*u
        d=u*u+v*v; al=np.clip((1-d)*4,0,1)[...,None]*r.uniform(.55,.95)
        c=ramp(np.array(val[y,x]+r.normal(0,jitter)),cols)
        iy=(np.arange(-m,m+1)+y)%N; ix=(np.arange(-m,m+1)+x)%N; q=np.ix_(iy,ix)
        out[q]=out[q]*(1-al)+c*al
    return out
def cards(n,count,seed,cols,kind="leaf",size=1):
    """RGBA clump: leaf spray, grass blades or hanging vine"""
    r=np.random.default_rng(seed); im=np.zeros((n,n,4),np.float32); im[...,:3]=rgb8(cols[1]); yy,xx=np.mgrid[0:n,0:n].astype(np.float32)/n
    for k in range(count):
        t=k/count
        if kind=="leaf":
            a=r.uniform(0,6.283); q=(1-t)**.6*(.49-.13*size); cx,cy=.5+np.cos(a)*q,.5+np.sin(a)*q; L=r.uniform(.10,.15)*size; W=L*r.uniform(.42,.6); an=a+r.normal(0,.6)
        elif kind=="grass":
            cx=r.uniform(.12,.88); L=r.uniform(.25,.48)*(1-abs(cx-.5)); cy=1-L; W=.028; an=1.5708+(cx-.5)*-.9+r.normal(0,.12)
        elif kind=="frond":
            s_=(k//2)/(count/2); side=1 if k%2 else -1; L=.235*np.sin(3.1416*min(1,s_*.86+.12))**.6*r.uniform(.85,1.05); cy=.97-s_*.84; an=side*(1.02-.45*s_)-1.5708+r.normal(0,.05); cx=.5+np.cos(an)*L; cy=cy+np.sin(an)*L; W=.017
        else:
            cx=.5+r.normal(0,.13)*(1-t*.0); cy=r.uniform(.03,.97); L=r.uniform(.05,.08); W=L*.6; an=1.57+r.normal(0,.8); cx=.5+(cx-.5)*(1.25-cy)
        u=((xx-cx)*np.cos(an)+(yy-cy)*np.sin(an))/L; v=(-(xx-cx)*np.sin(an)+(yy-cy)*np.cos(an))/W
        d=np.abs(v)-(1-u*u)*(1 if kind!="grass" else np.clip((u*np.sign(np.sin(an))+1.05)*.55,0,1)); al=np.clip(-d*W*n/1.5,0,1)*(np.abs(u)<1)
        c=ramp(np.array(np.clip(t+r.normal(0,.18),0,1)),cols); al=al[...,None]
        im[...,:3]=im[...,:3]*(1-al)+c*al; im[...,3:]=np.maximum(im[...,3:],al)
    # bleed color outward so edges have no halo
    return im
def rock(n,cols,seed):
    v=fbm(n,3,seed,3); c=fbm(n,5,seed+9,2); ridge=np.abs(c-.5)
    out=strokes(v*.75+.12,cols,1500*n*n//512**2,n/15,n/26,.9,.7,seed,.07)
    return out
    crack=np.clip(1-ridge*34,0,1)*(fbm(n,4,seed+20,2)>.52); hl=np.roll(crack,(-3,-2),(0,1))*(1-crack)
    return np.clip(out*(1-.45*crack[...,None])+.16*hl[...,None],0,1)
def brick(n,cols,seed,rows=8,per=4,gap=.07):
    r=np.random.default_rng(seed); y,x=np.mgrid[0:n,0:n]/n; w1=(fbm(n,6,seed,2)-.5)*.02; w2=(fbm(n,6,seed+3,2)-.5)*.02
    Y=(y+w1)*rows; row=np.floor(Y).astype(int)%rows; X=(x+w2)*per+.5*(row%2); col=np.floor(X).astype(int)%per; fy=Y%1; fx=X%1
    tone=r.random((rows,per))[row,col]; edge=np.minimum(np.minimum(fy,1-fy),np.minimum(fx,1-fx)*rows/per*.5*1.0*2)
    out=strokes(np.clip(tone*.6+fbm(n,8,seed+5,2)*.4,0,1),cols,2400*n*n//512**2,n/22,n/70,0,.35,seed,.06)
    top=np.clip((.24-fy)*5,0,1)*(edge>gap); bot=np.clip((fy-.76)*4,0,1)
    out=out*(1-.18*bot[...,None])+.10*top[...,None]; mort=np.clip((gap-edge)/gap*2.2,0,1)[...,None]
    return np.clip(out*(1-mort)+rgb8(cols[0])*.62*mort,0,1)
def bark(n,cols,seed):
    y,x=np.mgrid[0:n,0:n]/n; v=.5+.5*np.sin((x*7+fbm(n,3,seed,3)*2.2)*6.283); v=v*.6+fbm(n,8,seed+4,2)*.4
    return strokes(v,cols,2600*n*n//512**2,n/12,n/95,1.57,.14,seed,.08)
def grass(n,cols,seed): return strokes(fbm(n,4,seed,3),cols,4200*n*n//512**2,n/30,n/85,1.3,.7,seed,.1)
def water(n,seed):
    r=np.random.default_rng(seed); P=r.random((46,2)); y,x=np.mgrid[0:n,0:n]/n; x=x+(fbm(n,5,seed)-.5)*.1; y=y+(fbm(n,5,seed+1)-.5)*.1; D=[]
    for px,py in P:
        dx=np.abs(x-px); dx=np.minimum(dx,1-dx); dy=np.abs(y-py); dy=np.minimum(dy,1-dy); D.append(dx*dx+dy*dy)
    D=np.sort(np.sqrt(np.stack(D)),0)[:2]; return np.clip(1-(D[1]-D[0])*26,0,1)*np.clip(fbm(n,3,seed+7,2)*2.6-1.0,0,1)
def falls(n,seed):
    y,x=np.mgrid[0:n,0:n]/n; v=fbm(n,4,seed,2); r=np.random.default_rng(seed); s=np.interp(np.arange(n),np.linspace(0,n,40),r.random(40)); s2=np.interp(np.arange(n),np.linspace(0,n,110),r.random(110))
    a=np.clip((s[None]*.6+s2[None]*.55+v*.35-.62)*3.2,0,1); edge=np.clip(np.minimum(x,1-x)*9-fbm(n,9,seed+2,2)*.8,0,1); return a,edge
def sky(w,seed,top,mid,low,lit,shade,banks=6):
    """equirect painted sky: gradient, wisps, towering puffs"""
    h=w//2; r=np.random.default_rng(seed); y=np.linspace(0,1,h)[:,None]*np.ones((1,w)); el=np.clip(1-2*y,0,1)   # 1 zenith 0 horizon
    im=ramp(np.clip(1-el*2.0,0,1),[top,mid,low]).astype(np.float32)
    f=fbm(w,5,seed,5)[:h]; f2=fbm(w,11,seed+3,4)[:h]; a=np.clip((f*.65+f2*.45-.62)*3.4,0,1)*np.clip(el*5,0,1); im=im*(1-.6*a[...,None])+rgb8(lit)*.6*a[...,None]
    Z=np.zeros((h,w),np.float32); V=np.zeros((h,w),np.float32)
    def ball(px,py,rad,z0,v):
        m=int(rad)+1; yy,xx=np.mgrid[-m:m+1,-m:m+1]; d=rad*rad-xx*xx-yy*yy; iy=np.arange(-m,m+1)+int(py); ok=(iy>=0)&(iy<h); ix=(np.arange(-m,m+1)+int(px))%w
        q=np.ix_(iy[ok],ix); zz=np.where(d>0,np.sqrt(np.maximum(d,0))+z0,0)[ok]; hit=zz>Z[q]; Z[q]=np.where(hit,zz,Z[q]); V[q]=np.where(hit,v,V[q])
    for b in range(banks):
        cx=(b+r.uniform(.2,.8))/banks*w; W=r.uniform(.05,.11)*w; H=r.uniform(.08,.27)*h; base=h*.5+.02*h; lobes=[(r.uniform(-.7,.7),r.uniform(.35,1)) for _ in range(5)]
        for k in range(150):
            u0,tp=lobes[r.integers(5)]; v=r.random()**.75; u=u0+r.normal(0,.26)*(1-.6*v); rad=W*(.25-.13*v)*r.uniform(.45,1.1); ball(cx+u*W,base-v*tp*H,rad,W*.25*(1-v),v)
            for _ in range(3): t=r.uniform(3.3,6.1); ball(cx+u*W+np.cos(t)*rad*.8,base-v*tp*H+np.sin(t)*rad*.8,rad*r.uniform(.25,.5),W*.25*(1-v)+rad*.4,v)
    def blur(a,k):
        for ax in (0,1):
            c=np.cumsum(np.concatenate([np.take(a,range(-k,0),ax,mode="wrap") if ax else np.repeat(a[:1],k,0),a,np.take(a,range(0,k+1),ax,mode="wrap") if ax else np.repeat(a[-1:],k+1,0)],ax),ax); a=(np.take(c,range(2*k+1,c.shape[ax]),ax)-np.take(c,range(0,c.shape[ax]-2*k-1),ax))/(2*k+1)
            a=np.take(a,range(0,(w if ax else h)),ax)
        return a
    light=0
    for k,wt in ((w//420,.35),(w//150,.35),(w//60,.30)):
        z=blur(blur(Z,k),k); gy,gx=np.gradient(z); light=light+wt*(gy*.85+gx*.5)/np.sqrt(gx*gx+gy*gy+.6)
    f3=fbm(w,24,seed+8,3)[:h]; l=np.clip(.40+light*.55+(V-.5)*.40+(f3-.5)*.18,0,1); al=np.clip(blur((Z>0).astype(np.float32),max(1,w//1400))*1.6-.3,0,1)[...,None]
    fade=np.clip((h*.5-y*h)/(h*.09),0,1)[...,None]; im=im*(1-al*fade)+ramp(l,[shade,shade,lit,"#FFFFFF"])*al*fade
    hz=np.clip(1-el*7,0,1)[...,None]; return np.clip(im*(1-hz*.8)+rgb8(low)*hz*.8,0,1)
if __name__=="__main__":
    import cv2; S=sky(4096,8,"#0A66CF","#3A9FEB","#9FD6F3","#EEF3FB","#93ABDD"); cv2.imwrite('tex.jpg',cv2.resize((S[:1100,...,::-1]*255).astype(np.uint8),(2048,550)))

# ---------- painted once, then reused: the brush work at 1024 is slow ----------
import functools as _f, hashlib as _h, os as _o, tempfile as _t
def _kept(fn):
    @_f.wraps(fn)
    def w(*a,**k):
        d=_h.md5(fn.__name__.encode())
        for x in (*a,*sorted(k.items())): d.update(np.ascontiguousarray(x).tobytes()+str(x.shape).encode() if isinstance(x,np.ndarray) else repr(x).encode())
        p=_o.path.join(_t.gettempdir(),"floor_tex_"+d.hexdigest()+".npy")
        if _o.path.exists(p): return np.load(p)
        r=fn(*a,**k); q=p+str(_o.getpid())+".npy"; np.save(q,r); _o.replace(q,p); return r
    return w
strokes,rock,brick,bark,grass,sky,cards,water=[_kept(x) for x in (strokes,rock,brick,bark,grass,sky,cards,water)]
