-- Checks that a player's copy of a room always matches the server's, and
-- prints how much data that takes. Usage: cd tests; lune run sync_test
local L = require("./load")
L.native = true -- as Roblox runs it
local Sim, Rooms, Sync, Config = L.mod("Sim"), L.mod("Rooms"), L.mod("Sync"), L.mod("Config")
local function same(a, b)
	return buffer.tostring(a.grid) == buffer.tostring(b.grid)
end
local function copyOf(sim)
	return Sim.new(sim.X - 2, sim.Y - 2, sim.Z - 2)
end
math.randomseed(7)

-- Nothing changed: nothing to send. One cell changed: a few bytes, one chunk redrawn.
do
	local sim = Rooms.build("Timber", 1).sim
	local data, seen = Sync.full(sim)
	local player = copyOf(sim)
	Sync.apply(player, data)
	assert(same(sim, player), "whole room arrives")
	assert(Sync.changes(sim, seen) == nil, "a still room sends nothing")
	buffer.fill(player.dirty, 0, 0)
	sim:put(24, 18, 24, Sim.GLASS)
	local change = Sync.changes(sim, seen)
	assert(change and buffer.len(change) <= 5, "one cell is small")
	Sync.apply(player, change)
	assert(same(sim, player), "one cell arrives")
	local redraw = 0
	for c = 0, buffer.len(player.dirty) - 1 do
		redraw += buffer.readu8(player.dirty, c)
	end
	assert(redraw == 1, "only the changed chunk redraws")
	assert(Sync.changes(sim, seen) == nil, "a change is sent once")
end

-- Every material, gap and run length, in odd-sized rooms.
for k = 1, 300 do
	local sim = Sim.new(math.random(1, 15), math.random(1, 9), math.random(1, 15))
	local player = copyOf(sim)
	local data, seen = Sync.full(sim)
	Sync.apply(player, data)
	local chance = math.random() ^ 3
	for _ = 1, 4 do
		local m = math.random(0, 8)
		for i = 0, sim.n - 1 do
			if math.random() < 0.1 then
				m = math.random(0, 8)
			end
			if math.random() < chance then
				buffer.writeu8(sim.grid, i, m)
				buffer.writeu8(sim.dirty, buffer.readu16(sim.chunkOf, i * 2), 1) -- as Sim does for every change
			end
		end
		local change = Sync.changes(sim, seen)
		if change then
			Sync.apply(player, change)
		end
		assert(same(sim, player), "random room " .. k)
	end
end

-- Fights. "normal" is two players casting 3 spells a second each. "worst" is four
-- players casting as fast as the game allows, plus the big spill of the B stress test.
local function fight(kind, sendEvery, mayhem)
	local sim = Rooms.build(kind, 1).sim
	local data, seen = Sync.full(sim)
	local player, joiner = copyOf(sim), nil
	Sync.apply(player, data)
	local result = { full = buffer.len(data), bytes = 0, second = 0, message = 0, ms = {} }
	local ticks = 15 * Config.SIM_HZ
	local perSecond = {}
	for t = 1, ticks do
		if mayhem == "worst" then
			if t == 5 then
				sim:blob(14, 13, 24, 5, Sim.OIL)
				sim:blob(36, 13, 24, 5, Sim.WATER)
				sim:blob(25, 13, 34, 4, Sim.ACID)
			elseif t == 35 then
				sim:ignite(14, 2, 24, 4)
				sim:explode(25, 15, 26, 6)
				sim:explode(9, 15, 15, 6)
			end
		end
		for _ = 1, if mayhem == "worst" then 4 else 2 do
			if
				math.random()
				< (if mayhem == "worst" then 1 / (Config.CAST_DELAY * Config.SIM_HZ) else 3 / Config.SIM_HZ)
			then
				local x, y, z = math.random(3, 46), math.random(1, 14), math.random(3, 46)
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
		sim:step()
		if t % sendEvery == 0 then
			local start = os.clock()
			local change = Sync.changes(sim, seen)
			table.insert(result.ms, (os.clock() - start) * 1000)
			if change then
				Sync.apply(player, change)
				if joiner then
					Sync.apply(joiner, change)
				end
				local size = buffer.len(change)
				result.bytes += size
				result.message = math.max(result.message, size)
				perSecond[(t - 1) // Config.SIM_HZ] = (perSecond[(t - 1) // Config.SIM_HZ] or 0) + size
			end
			if not joiner and t >= ticks // 2 then -- a second player joins halfway
				joiner = copyOf(sim)
				Sync.apply(joiner, (Sync.full(sim)))
			end
			assert(same(sim, player), kind .. " tick " .. t)
			assert(not joiner or same(sim, joiner), kind .. " joiner, tick " .. t)
		end
	end
	for _, bytes in perSecond do
		result.second = math.max(result.second, bytes)
	end
	result.average = result.bytes / 15
	table.sort(result.ms)
	result.ms = result.ms[#result.ms // 2]
	return result
end

for _, mayhem in { "normal", "worst" } do
	for _, sendEvery in { 1, 2 } do
		local top = { full = 0, average = 0, second = 0, message = 0, ms = 0 }
		for _, kind in { "Timber", "Cistern", "Cellar", "Works", "Arena" } do
			for key, value in fight(kind, sendEvery, mayhem) do
				if top[key] then
					top[key] = math.max(top[key], value)
				end
			end
		end
		print(
			string.format(
				"%s fight, %d sends/s: average %.1f KB/s, busiest second %.1f KB, biggest message %.1f KB, whole room %.1f KB, typical pack %.2f ms",
				mayhem,
				Config.SIM_HZ // sendEvery,
				top.average / 1000,
				top.second / 1000,
				top.message / 1000,
				top.full / 1000,
				top.ms
			)
		)
		-- Roblox publishes no limit for server to player. Forum tests found about 50 KB/s,
		-- and enemies, shots and players need room too, so stay under half.
		assert(top.second < 25000, "too much data in one second")
	end
end
print("both copies matched after every message")
