-- Packs src/ into a place file that opens in Roblox Studio. Writes RoomNoita.rbxl unless given another path.
local fs = require("@lune/fs")
local r = require("@lune/roblox")
local I = r.Instance
local OUT = require("@lune/process").args[1] or "RoomNoita.rbxl"
local g = I.new("DataModel")
-- Sorted, so every computer builds the same file.
local function files(dir)
	local t = fs.readDir(dir)
	table.sort(t)
	return t
end
local function svc(n)
	return g:GetService(n)
end
local function script(class, name, path, parent)
	local s = I.new(class)
	s.Name = name
	s.Source = fs.readFile(path)
	s.Parent = parent
	return s
end
svc("Workspace").StreamingEnabled = false
local folder = I.new("Folder")
folder.Name = "Game"
folder.Parent = svc("ReplicatedStorage")
for _, f in files("src/shared") do
	script("ModuleScript", (string.gsub(f, "%.luau$", "")), "src/shared/" .. f, folder)
end
local server = script("Script", "Server", "src/server/init.server.luau", svc("ServerScriptService"))
for _, f in files("src/server") do
	if string.match(f, "%.luau$") and f ~= "init.server.luau" then
		script("ModuleScript", (string.gsub(f, "%.luau$", "")), "src/server/" .. f, server)
	end
end
local remotes = I.new("Folder")
remotes.Name = "Remotes"
remotes.Parent = server
for _, f in files("src/server/Remotes") do
	script("ModuleScript", (string.gsub(f, "%.luau$", "")), "src/server/Remotes/" .. f, remotes)
end
local sp = svc("StarterPlayer")
sp.CameraMode = r.Enum.CameraMode.LockFirstPerson
local sps = I.new("StarterPlayerScripts")
sps.Parent = sp
local main = script("LocalScript", "Main", "src/client/init.client.luau", sps)
for _, f in files("src/client") do
	if f ~= "init.client.luau" then
		script("ModuleScript", (string.gsub(f, "%.luau$", "")), "src/client/" .. f, main)
	end
end
svc("Lighting")
svc("SoundService")
svc("StarterGui")
svc("Players")
fs.writeFile(OUT, r.serializePlace(g))
-- read it back
local b = r.deserializePlace(fs.readFile(OUT))
local n, lines = 0, 0
for _, d in b:GetDescendants() do
	if d:IsA("LuaSourceContainer") then
		n += 1
		lines += #string.split(d.Source, "\n")
		print(d:GetFullName(), d.ClassName)
	end
end
print(
	n,
	"scripts",
	lines,
	"lines",
	"camera",
	b:GetService("StarterPlayer").CameraMode,
	"streaming",
	b:GetService("Workspace").StreamingEnabled
)
