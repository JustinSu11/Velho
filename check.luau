-- Runs every check CI runs. Usage: `lune run check`, or `lune run check docs` for only the docs.
local fs = require("@lune/fs")
local net = require("@lune/net")
local process = require("@lune/process")
local task = require("@lune/task")

-- The most bytes a file may have. Codex stops reading AGENTS.md at 32 KiB, and nobody reads a huge doc before a task.
local AGENTS_LIMIT, DOC_LIMIT, REQUEST_LIMIT = 32000, 50000, 4000
-- How many hours a request may wait without an update before the check warns.
local LATE: { [string]: number } = { open = 24, working = 24, blocked = 72, done = 24 }

local problems: { string } = {}

local function finish(step: string)
	if #problems > 0 then
		print(`{table.concat(problems, "\n")}\n\nFAILED: {step}`)
		process.exit(1)
	end
end

local function files(dir: string, ending: string, found: { string }): { string }
	for _, name in if fs.isDir(dir) then fs.readDir(dir) else {} do
		local path = `{dir}/{name}`
		if fs.isDir(path) then
			files(path, ending, found)
		elseif string.sub(name, -#ending) == ending then
			table.insert(found, path)
		end
	end
	table.sort(found)
	return found
end

local function checkSize(path: string, limit: number, advice: string)
	local size = #fs.readFile(path)
	if size > limit then
		table.insert(problems, `{path} has {size} bytes, the limit is {limit}. {advice}`)
	end
end

-- Reads a time such as "2026-12-25 18:30 UTC" as seconds.
local function readTime(text: string): number?
	local year, month, day, hour, min = string.match(text, "^(%d%d%d%d)%-(%d%d)%-(%d%d) (%d%d):(%d%d) UTC")
	if not year then
		return nil
	end
	local function number(digits: string?): number
		return assert(tonumber(digits))
	end
	return os.time({
		year = number(year),
		month = number(month),
		day = number(day),
		hour = number(hour),
		min = number(min),
		sec = 0,
	})
end

local function checkRequest(path: string)
	local function problem(text: string)
		table.insert(problems, `{path}: {text}`)
	end
	if not string.match(path, "/[JD]%d%d%d%d%d%d%d%d%-[%w%-]+%.md$") then
		problem("needs a name such as D12251830-play-the-lifts.md: J or D, then `date -u +%m%d%H%M`")
	end
	local text = fs.readFile(path)
	local function field(name: string): string
		return string.match(text, `\n%- %*%*{name}:%*%*[ \t]*([^\r\n]*)`) or ""
	end
	local status, updated = field("Status"), readTime(field("Updated"))
	local limit = LATE[status]
	if not limit then
		problem("needs a Status: open, working, blocked or done")
	elseif status ~= "open" and field("Reply") == "" then
		problem(`is {status}, so it needs a Reply`)
	end
	local hours = (os.time() - (updated or 0)) / 3600
	if not updated or hours < -1 then
		problem("needs Updated with the real time from `date -u`, such as 2026-12-25 18:30 UTC")
	elseif limit and hours > limit then
		print(`LATE {path}: {status} for {math.floor(hours)} hours without an update`)
	end
end

print("== Docs")
checkSize("AGENTS.md", AGENTS_LIMIT, "Move details into docs/ and link them.")
for _, path in files("docs", ".md", {}) do
	if string.match(path, "^docs/handoff/") then
		checkSize(path, REQUEST_LIMIT, "Replace the old reply instead of adding to it.")
		checkRequest(path)
	else
		checkSize(path, DOC_LIMIT, "Split it by system and link the pieces.")
	end
end
finish("Docs")
if process.args[1] == "docs" then
	print("\nThe docs are fine. The code was not checked.")
	process.exit(0)
end

for _, dir in { ".cache", "build" } do
	if not fs.isDir(dir) then
		fs.writeDir(dir)
	end
end
-- Roblox's API types, for the type check. cloud-setup.sh downloads them where lune can't.
local version = assert(string.match(fs.readFile("rokit.toml"), "luau%-lsp@([%d%.]+)"), "No luau-lsp in rokit.toml")
local types = `.cache/globalTypes-{version}.d.luau`
if not fs.isFile(types) then
	local url = "https://raw.githubusercontent.com/JohnnyMorganz/luau-lsp"
	local response = net.request(`{url}/{version}/scripts/globalTypes.None.d.luau`)
	assert(response.ok, `Could not download the Roblox types: HTTP {response.statusCode}`)
	fs.writeFile(types, response.body)
end

print("\n== Messages from players only arrive in src/server/Remotes")
for _, path in files("src", ".luau", {}) do
	for number, line in string.split(fs.readFile(path), "\n") do
		local code = string.split(line, "--")[1]
		local isHandler = string.find(code, "OnServerEvent", 1, true) or string.find(code, "OnServerInvoke", 1, true)
		if isHandler and not string.match(path, "^src/server/Remotes/") then
			table.insert(problems, `{path}:{number}: move this handler to src/server/Remotes and check every argument`)
		end
	end
end
finish("Messages from players")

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

print("\n== Code and game")
local map = process.exec("rojo", { "sourcemap", "-o", "build/sourcemap.json" })
assert(map.ok, map.stderr)
local place = process.exec("lune", { "run", "build", "build/Velho.rbxl" })
assert(place.ok, place.stderr)

check("types", "luau-lsp", {
	"analyze",
	"--platform=roblox",
	"--sourcemap=build/sourcemap.json",
	`--definitions:@roblox={types}`,
	"src",
})
check("formatting", "stylua", { "--check", "src", "tests", "maps", "build.luau", "check.luau" })
check("lint", "selene", { "src" })
check("game rules", "lune", { "run", "logic" }, "tests")
-- Any tests/<name>_test.luau runs by itself, so new rules don't need an edit here.
for _, file in fs.readDir("tests") do
	local name = string.match(file, "^(.+_test)%.luau$")
	if name then
		check(name, "lune", { "run", name }, "tests")
	end
end
-- Fixed seeds, so the same code always gives the same result.
check("bot plays on a PC screen", "lune", { "run", "client", "1280", "720", "5", "", "1" }, "tests")
check("bot plays on a phone screen", "lune", { "run", "client", "844", "390", "5", "", "2" }, "tests")
check("floor 1 builds", "lune", { "run", "maps/floor1/place", "build/Floor1.rbxl" })
while running > 0 do
	task.wait(0.1)
end

if #failed > 0 then
	print(#failed .. " failed: " .. table.concat(failed, ", "))
	process.exit(1)
end
print("All checks passed.")
