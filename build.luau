-- Packs src/ into a place file that opens in Roblox Studio.
local fs=require("@lune/fs"); local r=require("@lune/roblox"); local I=r.Instance
local g=I.new("DataModel")
local function svc(n) return g:GetService(n) end
local function script(class,name,path,parent) local s=I.new(class); s.Name=name; s.Source=fs.readFile(path); s.Parent=parent; return s end
svc("Workspace").StreamingEnabled=false
local folder=I.new("Folder"); folder.Name="Game"; folder.Parent=svc("ReplicatedStorage")
for _,f in fs.readDir("src/shared") do script("ModuleScript",(string.gsub(f,"%.luau$","")),"src/shared/"..f,folder) end
script("Script","Server","src/server/Server.server.luau",svc("ServerScriptService"))
local sp=svc("StarterPlayer"); sp.CameraMode=r.Enum.CameraMode.LockFirstPerson
local sps=I.new("StarterPlayerScripts"); sps.Parent=sp
local main=script("LocalScript","Main","src/client/init.client.luau",sps)
for _,f in fs.readDir("src/client") do if f~="init.client.luau" then script("ModuleScript",(string.gsub(f,"%.luau$","")),"src/client/"..f,main) end end
svc("Lighting"); svc("SoundService"); svc("StarterGui"); svc("Players")
fs.writeFile("RoomNoita.rbxl", r.serializePlace(g)); 
-- read it back
local b=r.deserializePlace(fs.readFile("RoomNoita.rbxl")); local n,lines=0,0
for _,d in b:GetDescendants() do if d:IsA("LuaSourceContainer") then n+=1; lines+=#string.split(d.Source,"\n"); print(d:GetFullName(),d.ClassName) end end
print(n,"scripts",lines,"lines","camera",b:GetService("StarterPlayer").CameraMode,"streaming",b:GetService("Workspace").StreamingEnabled)
