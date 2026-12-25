import json,sys,glob
from PIL import Image,ImageDraw,ImageFont
F="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
import os
if not os.path.exists(F): F=[f for f in glob.glob("/usr/share/fonts/**/*Bold*.ttf",recursive=True)][0]
def wrap(d,t,f,w):
    out=[]
    for para in t.split("\n"):
        cur=""
        for word in para.split(" "):
            n=(cur+" "+word).strip()
            if d.textlength(n,font=f)<=w or not cur: cur=n
            else: out.append(cur); cur=word
        out.append(cur)
    return out
for p in sorted(glob.glob("/tmp/ui_*.json")):
    j=json.load(open(p)); W,H=int(j["w"]),int(j["h"]); im=Image.new("RGB",(W,H),(84,78,96)); prob=[]
    it=[i for i in j["items"]]
    def order(k): return k
    # top-level z sort: siblings emitted depth first; group by root index
    roots=[];
    for i in it: roots.append(i)
    zs=[];cur=1
    for i in it:
        if i["n"] in("Vitals","Top","Wand","Hint","Perf","Panel") or i["w"]>=W-1: cur=i["z"]
        i["rz"]=cur
    for i in sorted(it,key=lambda a:a["rz"]):
        x,y,w,h=i["x"],i["y"],i["w"],i["h"]
        if w<2 or h<2: continue
        if i["bt"]<1:
            ov=Image.new("RGB",(W,H),tuple(int(c*255) for c in i["bg"])); m=Image.new("L",(W,H),0); ImageDraw.Draw(m).rounded_rectangle([x,y,x+w-1,y+h-1],5,fill=int(255*(1-i["bt"]))); im.paste(ov,(0,0),m)
        d=ImageDraw.Draw(im)
        if "st" in i: d.rounded_rectangle([x,y,x+w-1,y+h-1],5,outline=tuple(int(c*255) for c in i["st"]),width=int(i["stw"]))
        if i.get("text"):
            f=ImageFont.truetype(F,max(6,int(i["ts"]*.72*1.0))); L=wrap(d,i["text"],f,w); lh=i["ts"]*1.0; th=lh*len(L)
            if th>h+3 or any(d.textlength(l,font=f)>w+2 for l in L): prob.append(("clipped",i["text"][:40],round(th),round(h)))
            if i["ts"]<9: prob.append(("tiny",i["text"][:30],i["ts"]))
            if x<-1 or y<-1 or x+w>W+1 or y+h>H+1: prob.append(("offscreen",i["text"][:30],round(x),round(y),round(x+w),round(y+h)))
            yy=y if "Top" in i["ya"] else y+(h-th)/2
            for l in L:
                tw=d.textlength(l,font=f); xx=x if "Left" in i["xa"] else (x+w-tw if "Right" in i["xa"] else x+(w-tw)/2)
                d.text((xx,yy+1),l,font=f,fill=tuple(int(c*255) for c in i["tc"])); yy+=lh
    im.save(p.replace(".json",".png")); print(p.split("/")[-1],prob[:6])
