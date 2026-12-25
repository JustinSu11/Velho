-- Runs every check CI runs. Usage: lune run check
local fs = require("@lune/fs")
local net = require("@lune/net")
local process = require("@lune/process")
local task = require("@lune/task")

-- Roblox's API types, for the lint check. Keep the version equal to luau-lsp in rokit.toml.
local TYPES = "build/roblox-1.71.0.d.luau"
local TYPES_URL = "https://raw.githubusercontent.com/JohnnyMorganz/luau-lsp/1.71.0/scripts/globalTypes.d.luau"

if not fs.isDir("build") then fs.writeDir("build") end
if not fs.isFile(TYPES) then
	local res = net.request(TYPES_URL)
	assert(res.ok, "couldn't download the Roblox types: " .. res.statusCode)
	fs.writeFile(TYPES, res.body)
end

local failed = {}
local running = 0
local function check(name: string, program: string, args: { string }, cwd: string?)
	running += 1
	task.spawn(function()
		local start = os.clock()
		local ran, res = pcall(process.exec, program, args, { cwd = cwd })
		local good = ran and res.ok
		print(string.format("%s  %s (%.0fs)", if good then "PASS" else "FAIL", name, os.clock() - start))
		if not good then
			table.insert(failed, name)
			print(if ran then res.stdout .. res.stderr else tostring(res))
		end
		running -= 1
	end)
end

local map = process.exec("rojo", { "sourcemap", "-o", "build/sourcemap.json" })
assert(map.ok, map.stderr)

check("undefined names and lint", "luau-lsp", { "analyze", "--definitions=@roblox=" .. TYPES, "--sourcemap=build/sourcemap.json", "src" })
check("game rules", "lune", { "run", "logic" }, "tests")
-- Any tests/<name>_test.luau runs by itself, so new rules don't need an edit here.
for _, file in fs.readDir("tests") do
	local name = string.match(file, "^(.+_test)%.luau$")
	if name then check(name, "lune", { "run", name }, "tests") end
end
-- Fixed seeds, so the same code always gives the same result.
check("bot plays on a PC screen", "lune", { "run", "client", "1280", "720", "5", "", "1" }, "tests")
check("bot plays on a phone screen", "lune", { "run", "client", "844", "390", "5", "", "2" }, "tests")
check("place builds", "lune", { "run", "build", "build/Velho.rbxl" })
check("floor 1 builds", "lune", { "run", "maps/floor1/place", "build/Floor1.rbxl" })
while running > 0 do task.wait(0.1) end

if #failed > 0 then
	print(#failed .. " failed: " .. table.concat(failed, ", "))
	process.exit(1)
end
print("All checks passed")
