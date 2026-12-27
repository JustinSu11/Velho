-- Checks that a fight works on a floor the size of The Last Watch: 224 x 212 studs
-- with hills. Times are for plain Luau on this machine; Roblox runs it as native code.
local fs = require("@lune/fs")
local luau = require("@lune/luau")
local rbx = require("@lune/roblox")
local L = require("./load")
local Grand = require("./grand")
local M = require("./mock")
local Sim, Sync, Snap, World = L.mod("Sim"), L.mod("Sync"), L.mod("Snap"), L.mod("World")
local Paths, Projectiles, Config = L.mod("Paths"), L.mod("Projectiles"), L.mod("Config")
math.randomseed(11)

local function same(a, b)
	return buffer.tostring(a.grid) == buffer.tostring(b.grid)
end

-- A player's device starts with a small room and gets the right size from the server.
local world = World.new("Grand", 1, Grand.build(L))
local sim = world.sim
do
	assert(#sim.awake == 0, "a floor that was just built is at rest")
	local start = os.clock()
	local data = Sync.full(sim)
	local copy = Sim.new(Config.ROOM_X, Config.ROOM_Y, Config.ROOM_Z)
	Sync.apply(copy, data)
	print(string.format("whole floor: %.0f KB, %.0f ms", buffer.len(data) / 1000, (os.clock() - start) * 1000))
	assert(same(sim, copy) and copy.X == sim.X and copy.open, "the whole floor arrives")
	-- At the 50 KB/s that Roblox handles, inside the time a room waits for a slow device.
	assert(buffer.len(data) < 50000 * Config.NET.LOAD_SECONDS / 2, "the floor loads in time")
end

-- Every corner can be reached, and arrives on the other side where it was.
do
	local spawn = world:addPlayer(1)
	local _, ground = Grand.spot(0, -100)
	assert(spawn.y == ground and not sim:solid(spawn.x, spawn.y, spawn.z), "arrives on top of the hill")
	world:input(1, { x = 223.456, y = 60.123, z = 211.321 })
	local got = Snap.read(Snap.pack(1, 1, world, { { 224, 40, 212 } }, 0, 0, 0))
	for axis, sent in { x = 223.456, y = 60.123, z = 211.321 } do
		assert(math.abs(got.players[1][axis] - sent) < 0.01, axis .. " is off")
	end
	assert(got.fires[1][1] == 224 and got.fires[1][3] == 212, "fires")
	world:input(1, { x = 999, y = 5, z = -999 })
	assert(spawn.x == sim.X - 1 and spawn.z == 1, "nobody leaves the floor")
end

-- No ceiling: a spell shot up comes down again. The sides still stop it.
do
	local function fly(open: boolean): number
		local room, highest = Sim.new(60, 20, 60, open), 0
		local shot = Projectiles.new({ card = "Fireball", dmg = 1, bounce = 0, grow = 0 }, true, 30, 5, 30, 0, 1, 0)
		local list = { shot }
		while #list > 0 do
			Projectiles.step(list, room, {}, 1 / 60, function() end)
			highest = math.max(highest, shot.y)
		end
		return highest
	end
	assert(fly(true) > 25, "flies past the top of the cells")
	assert(fly(false) < 21.1, "a room has a ceiling")
	assert(sim:solid(-1, 60, 50) and not sim:solid(50, 60, 50), "sides and sky")
end

-- Enemies find the way around cover to players in three far corners. Walking
-- straight, most of them ended behind the first wall for good.
do
	local times, slowest = 0, 0
	for _, goal in { { 60, -60 }, { -75, 60 }, { 78, 72 } } do
		local fight = World.new("Grand", 1, Grand.build(L, { "Grunt", "Spitter", "Brute" }))
		local b = fight:addPlayer(1)
		b.x, b.y, b.z = Grand.spot(goal[1], goal[2])
		local left, frames = #fight.enemies, 0
		local there = {}
		while left > 0 do
			frames += 1
			b.hp = b.maxHp -- both sides survive, so that everyone arrives
			local start = os.clock()
			fight:step(1 / 60)
			times += os.clock() - start
			for i, e in fight.enemies do
				e.hp = e.maxHp
				-- The Brutes and Grunts stand around the player, so not all can touch them.
				local near = (e.x - b.x) ^ 2 + (e.z - b.z) ^ 2 < 10 ^ 2
				if not there[i] and (near or e.wind > 0) then
					there[i], left = true, left - 1
				end
			end
			if frames > 45 * 60 then
				for i, e in fight.enemies do
					if not there[i] then
						print(e.kind, "from spot", i, "is stuck at", e.x, e.y, e.z)
					end
				end
				error("not every enemy reached the player in 45 seconds")
			end
		end
		slowest = math.max(slowest, frames / 60)
		times = times / frames * 1000
		assert(times < 8, "half of a server frame at most, was " .. times)
		print(string.format("last enemy arrives after %.0f s, step %.1f ms", frames / 60, times))
		times = 0
	end
end

-- A wall that burns down opens the way.
do
	local room = Sim.new(40, 20, 40, true)
	room:lay(1, 1, 20, 40, 15, 21, Sim.WOOD)
	local paths = Paths.new(room)
	local a, b = { x = 20, y = 1, z = 5 }, { x = 20, y = 1, z = 35 }
	assert(not paths:straight(a, b, 1), "the wall is in the way")
	room:fill(15, 1, 20, 25, 15, 21, Sim.AIR)
	for _ = 1, 120 do
		paths:step({ b })
	end
	assert(paths:straight(a, b, 1), "enemies notice the gap within 2 seconds")
	local dx, dz = paths:toward({ x = 5, y = 1, z = 5 }, 1)
	assert(dx and dz and dx > 0, "and walk toward it from the side")
end

-- ---------- drawing ----------
local shared = setmetatable({}, {
	__index = function(_, name)
		return name
	end,
})
local Voxels = luau.load(luau.compile(fs.readFile("../src/client/Voxels.luau"), { optimizationLevel = 2 }), {
	debugName = "Voxels",
	injectGlobals = true,
	environment = {
		game = {
			GetService = function()
				return { Game = shared }
			end,
		},
		require = L.mod,
		Instance = { new = M.inst },
		CFrame = rbx.CFrame,
		Vector3 = rbx.Vector3,
		Color3 = rbx.Color3,
		Enum = rbx.Enum,
	},
})() :: any

-- The drawn boxes fill exactly the cells that hold something, without the ground.
local function checkDrawn(voxels, copy)
	local cells, drawn = 0, 0
	for i = 0, copy.n - 1 do
		local m = buffer.readu8(copy.grid, i)
		if m ~= Sim.AIR and m ~= Sim.BEDROCK then
			cells += 1
		end
	end
	for _, boxes in voxels.chunks do
		for _, box in boxes do
			local size = box.part.Size
			drawn += size.X * size.Y * size.Z
		end
	end
	assert(cells == drawn, `{cells} cells, but {drawn} drawn`)
end

-- Four players far apart, all casting as fast as the game allows, or six wooden
-- buildings on fire at once. The copy stays the same and neither side falls behind.
for _, kind in { "spells", "fire" } do
	sim = Grand.build(L).sim
	local data, seen = Sync.full(sim)
	local copy = Sim.new(1, 1, 1)
	Sync.apply(copy, data)
	local voxels = Voxels.new(M.inst("Folder"))
	local start = os.clock()
	voxels:load(copy)
	print(string.format("%s: drawn in %.0f ms, %d parts", kind, (os.clock() - start) * 1000, voxels.visible))
	checkDrawn(voxels, copy)
	if kind == "fire" then
		for _, at in { { -60, 42 }, { -70, -42 }, { -29, 63 }, { 74, -62 }, { 56, -78 }, { 88, 90 } } do
			local x, y, z = Grand.spot(at[1], at[2])
			for _ = 1, 6 do
				sim:ignite(x + math.random(-6, 6), y + math.random(0, 12), z + math.random(-6, 6), 6)
			end
		end
	end
	local steps, packs, bytes, busiest, awake = {}, {}, 0, 0, 0
	for t = 1, 12 * Config.SIM_HZ do
		if kind == "spells" then
			for _, at in { { -60, 42 }, { 58, 22 }, { 70, -65 }, { -50, 7 } } do
				if math.random() < 1 / (Config.CAST_DELAY * Config.SIM_HZ) then
					local x, y, z = Grand.spot(at[1] + math.random(-20, 20), at[2] + math.random(-20, 20))
					y += math.random(0, 8)
					local spell = math.random(5)
					if spell == 1 then
						sim:blob(x, y, z, 2.4, Sim.WATER)
					elseif spell == 2 then
						sim:blob(x, y, z, 2.4, Sim.OIL)
					elseif spell == 3 then
						sim:blob(x, y, z, 2, Sim.ACID)
					elseif spell == 4 then
						sim:ignite(x, y, z, 2)
					else
						sim:explode(x, y, z, 3)
					end
				end
			end
		end
		awake = math.max(awake, #sim.awake)
		start = os.clock()
		assert(sim:step() <= 6000, "one step has a limit")
		table.insert(steps, (os.clock() - start) * 1000)
		if t % 2 == 0 then
			start = os.clock()
			local change = Sync.changes(sim, seen)
			table.insert(packs, (os.clock() - start) * 1000)
			if change then
				Sync.apply(copy, change)
				bytes += buffer.len(change)
			end
		end
		for _ = 1, 3 do -- a device at 60 frames a second
			voxels:flush(copy)
		end
		if t % Config.SIM_HZ == 0 then
			busiest, bytes = math.max(busiest, bytes), 0
		end
	end
	assert(same(sim, copy), kind .. ": the copy is the same")
	local behind = 0
	for i = 0, buffer.len(copy.dirty) - 1 do
		behind += buffer.readu8(copy.dirty, i)
	end
	assert(behind <= 6 * Config.CHUNKS_PER_FRAME, "drawing is at most 0.1 seconds behind")
	voxels:flush(copy, math.huge)
	checkDrawn(voxels, copy)
	table.sort(steps)
	table.sort(packs)
	print(
		string.format(
			"%s: step %.1f ms, worst %.1f, pack %.1f ms, busiest second %.1f KB, most awake cells %d, %d parts",
			kind,
			steps[#steps // 2],
			steps[#steps],
			packs[#packs // 2],
			busiest / 1000,
			awake,
			voxels.visible
		)
	)
	assert(busiest < 25000, "too much data in one second") -- the same limit as in sync_test
end
print("a fight works on a grand floor")
