-- Opens the built place and confirms the scripts are where Roblox runs them, in both ways of
-- getting there: `lune run build`, and Rojo's live sync through default.project.json.
local fs = require("@lune/fs")
local process = require("@lune/process")
local roblox = require("@lune/roblox")

local EXPECTED = {
	{ "ServerScriptService", "Server", "Script" },
	{ "ServerScriptService", "Server", "Remotes", "Net", "ModuleScript" },
	{ "StarterPlayer", "StarterPlayerScripts", "Main", "LocalScript" },
	{ "StarterPlayer", "StarterPlayerScripts", "Main", "Hud", "ModuleScript" },
	{ "ReplicatedStorage", "Game", "Config", "ModuleScript" },
	{ "ReplicatedStorage", "Game", "World", "ModuleScript" },
}

local function scripts(path: string): { [string]: string }
	local place = roblox.deserializePlace(fs.readFile(path))
	for _, names in EXPECTED do
		local current: any = place
		for i = 1, #names - 1 do
			current = current:FindFirstChild(names[i])
			assert(current, `Missing from {path}: {table.concat(names, ".", 1, #names - 1)}`)
		end
		assert(current.ClassName == names[#names], `{current:GetFullName()} is a {current.ClassName}`)
	end
	local found = {}
	for _, instance in place:GetDescendants() do
		if instance:IsA("LuaSourceContainer") then
			found[instance:GetFullName()] = instance.Source
		end
	end
	return found
end

local rojo = process.exec("rojo", { "build", "../default.project.json", "-o", "../build/rojo.rbxl" })
assert(rojo.ok, rojo.stderr)
local built, synced = scripts("../build/Velho.rbxl"), scripts("../build/rojo.rbxl")
local count = 0
for name, source in built do
	count += 1
	assert(synced[name] == source, `{name} differs between the built place and Rojo's sync`)
end
for name in synced do
	assert(built[name], `{name} is missing from the built place`)
end
print(`place ok: {count} scripts, the same in both`)
