local fs=require("@lune/fs"); local luau=require("@lune/luau"); local rbx=require("@lune/roblox"); local proc=require("@lune/process"); local serde=require("@lune/serde")
local M=require("./mock"); local inst=M.inst; local V3=rbx.Vector3
local VX,VY=tonumber(proc.args[1] or 1280),tonumber(proc.args[2] or 720); local RUNS=tonumber(proc.args[3] or 3); local TAG=proc.args[4]
local SEED=tonumber(proc.args[5] or os.time()); math.randomseed(SEED); print("seed",SEED)
-- services
local svc={} local game_={GetService=function(_,n) if not svc[n] then svc[n]=inst(n) end return svc[n] end}
local ws=game_:GetService("Workspace"); local cam=inst("Camera"); cam.ViewportSize=rbx.Vector2.new(VX,VY); cam.Parent=ws; M.extra.Workspace={CurrentCamera=cam}
local RS=game_:GetService("ReplicatedStorage"); local gf=inst("Folder"); gf.Name="Game"; gf.Parent=RS
local plr=inst("Player"); local pg=inst("PlayerGui"); pg.Parent=plr; plr.Name="P"
M.extra.Players={LocalPlayer=plr}
local char=inst("Model"); local root=inst("Part"); root.Name="HumanoidRootPart"; root.Size=V3.new(2,2,1); root.CFrame=rbx.CFrame.new(25,4,5); root.Parent=char
root.AssemblyLinearVelocity=V3.new(0,0,0)
local hum=inst("Humanoid"); hum.Parent=char; hum.HipHeight=2; hum.RigType=rbx.Enum.HumanoidRigType.R15
M.extra.Player={Character=char}
local floorMat=rbx.Enum.Material.Slate; local vel=V3.new(0,0,0)
M.extra.Humanoid={} 
local render={}; M.extra.RunService={BindToRenderStep=function(_,n,p,f) assert(type(p)=="number"); render[n]=f end}
local tweens={}; M.extra.TweenService={Create=function(_,o,info,goal) assert(typeof(info)=="TweenInfo" or info); local s=M.signal(); return {Completed=s, Play=function() for k,v in goal do if not o._dead then o[k]=v end end end} end}
local acts={}; M.extra.ContextActionService={BindAction=function(_,n,f,t,...) assert(type(t)=="boolean"); for _,x in {...} do assert(typeof(x)=="EnumItem") end acts[n]=f end,SetTitle=function(_,n) assert(acts[n]) end,SetPosition=function(_,n,u) assert(acts[n] and typeof(u)=="UDim2") end}
local space=false; M.extra.UserInputService={IsKeyDown=function(_,k) return space and k==rbx.Enum.KeyCode.Space end,IsGamepadButtonDown=function() return false end}
M.extra.StarterGui={SetCoreGuiEnabled=function() end}
local delays={}; local function spawn(f,...) local co=coroutine.create(f); local ok,e=coroutine.resume(co,...); if not ok then error(debug.traceback(co,tostring(e)),0) end if coroutine.status(co)~="dead" then table.insert(M.waiting,co) end end
local Color3=rbx.Color3; local realClock=os.clock
local TweenInfo={new=function(t) return {t} end}
local ENV={}
for _,k in {"Vector3","Vector2","CFrame","Color3","UDim2","UDim","Enum","NumberSequence","ColorSequence","NumberRange","NumberSequenceKeypoint"} do ENV[k]=rbx[k]; assert(rbx[k],k) end
ENV.TweenInfo=TweenInfo; ENV.Instance={new=function(c,p) local o=inst(c); if p then o.Parent=p end return o end}
ENV.game=game_; ENV.workspace=ws; ENV.task={delay=function(t,f) table.insert(delays,{M.clock+t,f}) end,spawn=spawn,wait=function() coroutine.yield() end}
ENV.os=setmetatable({clock=function() return M.clock end},{__index=os})
ENV.typeof=typeof
local cache={}
local function load(path,name,script_) local src=fs.readFile(path); return luau.load(luau.compile(src,{optimizationLevel=2}),{debugName=name,injectGlobals=true,codegenEnabled=true,environment=(function() local e=table.clone(ENV); e.script=script_; return e end)()}) end
local mains=inst("LocalScript"); mains.Name="Main"
local paths={}
for _,f in fs.readDir("../src/shared") do local n=string.gsub(f,"%.luau$",""); local m=inst("ModuleScript"); m.Name=n; m.Parent=gf; paths[m]="../src/shared/"..f end
for _,f in fs.readDir("../src/client") do if not string.find(f,"client%.luau") then local n=string.gsub(f,"%.luau$",""); local m=inst("ModuleScript"); m.Name=n; m.Parent=mains; paths[m]="../src/client/"..f end end
local fns={}; ENV.require=function(m) if not cache[m] then cache[m]={fns[m]()} end return cache[m][1] end; for m,path in paths do fns[m]=load(path,m.Name,m) end; local mainFn=load("../src/client/init.client.luau","Main",mains)
-- capture live state through modules
local Rooms=ENV.require(gf.Rooms); local En=ENV.require(gf.Enemies); local Wand=ENV.require(gf.Wand); local room; local ob=Rooms.build; Rooms.build=function(...) room=ob(...) return room end
-- layout dump
local function dump(tag) if not TAG or TAG=="" then return end; local out={}
  local function rect(o,px,py,pw,ph,scale,clip) for _,c in o._k do if c:IsA("GuiObject") and c.Visible~=false then
      local u=c:FindFirstChildOfClass("UIScale"); local s=scale*(u and u.Scale or 1); local sz,po,an=c.Size,c.Position or rbx.UDim2.new(),c.AnchorPoint or rbx.Vector2.new()
      local w=(sz.X.Scale*pw+sz.X.Offset*scale)*(u and u.Scale or 1); local h=(sz.Y.Scale*ph+sz.Y.Offset*scale)*(u and u.Scale or 1)
      if u then w=sz.X.Scale*pw*u.Scale+sz.X.Offset*u.Scale*scale; h=sz.Y.Scale*ph*u.Scale+sz.Y.Offset*u.Scale*scale end
      local x=px+po.X.Scale*pw+po.X.Offset*scale-an.X*w; local y=py+po.Y.Scale*ph+po.Y.Offset*scale-an.Y*h
      local st=c:FindFirstChildOfClass("UIStroke"); local bg=c.BackgroundColor3; local r={c=c._c,n=c.Name,x=x,y=y,w=w,h=h,z=c.ZIndex or 1,bt=c.BackgroundTransparency or 0,bg=bg and {bg.R,bg.G,bg.B} or {.6,.6,.6}}
      if st then r.st={st.Color.R,st.Color.G,st.Color.B}; r.stw=st.Thickness end
      if c:IsA("TextLabel") or c:IsA("TextButton") then r.text=c.Text; r.ts=(c.TextSize or 14)*s; local tc=c.TextColor3; r.tc=tc and {tc.R,tc.G,tc.B} or {0,0,0}; r.xa=tostring(c.TextXAlignment); r.ya=tostring(c.TextYAlignment) end
      table.insert(out,r); rect(c,x,y,w,h,s) end end end
  local g=pg:FindFirstChild("Hud"); rect(g,0,0,VX,VY-36,1); fs.writeFile("/tmp/ui_"..TAG.."_"..tag..".json",serde.encode("json",{w=VX,h=VY-36,items=out})) end
spawn(mainFn)
local rs=svc.RunService; local hb=rs._s.Heartbeat
local function buttons() local r={} local hud=pg:FindFirstChild("Hud"); local p=hud:FindFirstChild("Panel"); if not p or p.Visible==false then return r,"" end; local title="" for _,d in p:GetDescendants() do if d._c=="TextButton" then table.insert(r,d) elseif title=="" and d._c=="TextLabel" then title=d.Text end end return r,title end
local function press(b) b._s.Activated:Fire() end
local function key(n,s) acts[n](n,rbx.Enum.UserInputState[s or "Begin"]) end
local results={}; local frames,wins,deaths=0,0,{}; local shotsDumped={}; local held=false; local dumps={}
local function once(t) if not dumps[t] then dumps[t]=true; dump(t) end end
local runs=0; local y,vy=1,0; local strafe,st=1,0; local maxParts=0; local editMoves=0; local tReal=realClock(); local drawT=0
local lastRoom; local roomStart=0; local stressed=false
while runs<RUNS and frames<60*60*25 do
  frames+=1; local dt=1/60; M.clock+=dt; if frames%300==0 then local a=0 if room then for _,e in room.enemies do if e.hp>0 then a+=1 end end end; local _,tt=buttons(); print(frames,string.format("%.1fs",realClock()-tReal),"runs",runs,"enemies",a,"panel",tt,"awake",room and #room.sim.awake, "z",root.CFrame.Position.Z) end
  local w=M.waiting; M.waiting={}; for _,co in w do local ok,e=coroutine.resume(co); if not ok then error(debug.traceback(co,tostring(e)),0) end if coroutine.status(co)~="dead" then table.insert(M.waiting,co) end end
  for i=#delays,1,-1 do if delays[i][1]<=M.clock then local f=delays[i][2]; table.remove(delays,i); spawn(f) end end
  local bs,title=buttons()
  if room~=lastRoom then lastRoom=room; roomStart=M.clock; assert(cam.CFrame.LookVector.Z>.99,"camera should face into a new room") end
  if #bs>0 then once(title:gsub("%W","")) 
    if frames%20==0 then
      if title=="Pick a spell" then press(bs[math.random(#bs)])
      elseif title=="Build your wands" then -- shuffle a few cards, then press Done
        editMoves+=1; if editMoves%9==0 then for _,b in bs do if b.Text=="Done" then press(b) break end end else press(bs[math.random(#bs-1)]) end
        if editMoves%9==5 then once("edit") end
      else if title=="You died" then deaths[#deaths+1]=1; for _,d in pg:FindFirstChild("Hud"):FindFirstChild("Panel"):GetDescendants() do if d._c=="TextLabel" and string.find(d.Text,"reached") then print("DEATH",d.Text) end end else wins+=1 end; runs+=1; press(bs[1]) end end
  elseif room then
    -- physics: simple walker on the grid
    local s=room.sim; local p=root.CFrame.Position; local near,nd=nil,1e9
    for _,e in room.enemies do if e.hp>0 then local d=((e.x-p.X)^2+(e.z-p.Z)^2)^.5; if d<nd and s:clearLine(p.X,p.Y+1.5,p.Z,e.x,e.y+2,e.z) then near,nd=e,d end end end
    st-=dt; if st<=0 then st=1; strafe=-strafe; if math.random()<.3 then key("Swap") end; space=math.random()<.25 end
    local mx,mz=strafe*.7,0; local alive=0 for _,e in room.enemies do if e.hp>0 then alive+=1 end end
    if near then local ux,uz=(near.x-p.X)/nd,(near.z-p.Z)/nd; if nd<9 then mx-=ux mz-=uz elseif nd>20 then mx+=ux*.5 mz+=uz*.5 end else mz=(p.Z<25 and .7 or -.7) end
    if alive==0 then local dx=(14.44-p.X); mx=math.clamp(dx,-1,1); mz=1; if math.abs(dx)>3 and p.Z>44 then mz=0 end end
    if M.clock-roomStart>60 then mx=math.clamp(14.44-p.X,-1,1) end
    if alive==0 and M.clock%4>2.2 then mx=(M.clock//4%2==0 and 1 or -1); mz=(M.clock//8%2==0 and .4 or -.4) end
    local sp=(hum.WalkSpeed or 0)*dt; local fy=p.Y-3; local nx,nz=p.X+mx*sp,p.Z+mz*sp
    local function fit(x,yy,z) return En.fits(s,x,yy,z,.9,5) end
    if fit(nx,fy+.05,p.Z) then p=V3.new(nx,p.Y,p.Z) elseif fit(nx,fy+1.1,p.Z) then p=V3.new(nx,p.Y+1.1,p.Z) end
    if fit(p.X,p.Y-3+.05,nz) then p=V3.new(p.X,p.Y,nz) elseif fit(p.X,p.Y-3+1.1,nz) then p=V3.new(p.X,p.Y+1.1,nz) end
    if alive==0 and math.random()<.05 then p=V3.new(p.X,p.Y,p.Z) ; space=true end
    local lv=root.AssemblyLinearVelocity; if lv and lv.Y>1 then vy=lv.Y; root.AssemblyLinearVelocity=V3.new(0,0,0) end
    vy-=60*dt; local ny=p.Y+vy*dt; if fit(p.X,ny-3,p.Z) and ny-3>=1 then p=V3.new(p.X,ny,p.Z); floorMat=rbx.Enum.Material.Air else if vy<=0 then floorMat=rbx.Enum.Material.Slate; if space then vy=22 else vy=0 end else vy=0 end end
    hum.FloorMaterial=floorMat; if p.Z>47.6 then p=V3.new(p.X,p.Y,47.6) end; root.CFrame=rbx.CFrame.new(p)
    local eye=p+V3.new(0,1.5,0); local tgt=near and V3.new(near.x,near.y+2+nd*.02,near.z) or V3.new(p.X,p.Y,60); local d=(tgt-eye).Unit; cam.CFrame=rbx.CFrame.new(eye)*rbx.CFrame.Angles(0,math.atan2(-d.X,-d.Z),0)*rbx.CFrame.Angles(math.asin(d.Y),0,0)
    local want=near~=nil; if want~=held then held=want; key("Cast",want and "Begin" or "End") elseif want and frames%30==0 then key("Cast","Begin") end
    if frames==200 then once("play") end
    if frames==400 then key("Perf"); key("Stress"); stressed=true end
    if frames==470 then once("perf") end
  end
  -- Roblox's camera script locks the mouse every frame, unless the camera is Scriptable. Menus must switch it off.
  local uis=svc.UserInputService; uis.MouseBehavior=rbx.Enum.MouseBehavior.LockCenter
  local t0=realClock(); hb:Fire(dt); for _,f in render do f(dt) end; drawT=math.max(drawT,realClock()-t0)
  local open=#buttons()>0; local free=uis.MouseBehavior==rbx.Enum.MouseBehavior.Default
  assert(open==(cam.CameraType==rbx.Enum.CameraType.Scriptable),"only menus should switch the camera script off")
  assert(open==free,open and "mouse is locked while a menu is open" or "mouse is free during play")
end
local n=0 for _,d in ws:GetDescendants() do n+=1 end
print(string.format("%dx%d frames=%d runs=%d wins=%d deaths=%d game-minutes=%.1f instances-now=%d created=%d worst-frame-script=%.1fms real=%.0fs",VX,VY,frames,runs,wins,#deaths,M.clock/60,n,M.created,drawT*1000,realClock()-tReal))
assert(runs==RUNS,"the bot got stuck: finished "..runs.." of "..RUNS.." runs")
