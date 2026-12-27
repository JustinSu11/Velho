--!strict
local L = require("./load")
local Rooms, World, Sim = L.mod("Rooms"), L.mod("World"), L.mod("Sim")
local Snap = L.mod("Snap")
math.randomseed(13)

local function countRole(room, role: string)
	local n = 0
	for _, e in room.enemies do
		if e[role] then
			n += 1
		end
	end
	return n
end

for depth = 1, 5 do
	local kind = if depth == 5 then "Arena" else Rooms.Choices[depth]
	local first = Rooms.build(kind, depth)
	local second = Rooms.build(kind, depth + 5)
	assert(countRole(first, "charger") == 0 and countRole(second, "charger") >= 1)
	for _, floor in { depth, depth + 5 } do
		local last = 0
		for size = 1, 4 do
			local room = Rooms.build(kind, floor, size)
			assert(#room.enemies > last)
			last = #room.enemies
			for _, e in room.enemies do
				assert(e.hp == ({ Grunt = 40, Spitter = 32, Brute = 420 })[e.kind])
				assert(e.z > 9, "keep the entrance safe")
			end
		end
	end
end
assert(countRole(Rooms.build("Timber", 16), "flank") == 0)
assert(countRole(Rooms.build("Timber", 21), "flank") > 0)
assert(countRole(Rooms.build("Timber", 51), "acidTrail") == 1)
assert(countRole(Rooms.build("Timber", 56), "acidTrail") == 0)
-- Floor 11 adds a acid tank even in Timber Hall.
local tank = Rooms.build("Timber", 11).sim
local acid = false
for x = 1, 48 do
	for z = 1, 48 do
		if tank:get(x, 2, z) == Sim.ACID then
			acid = true
		end
	end
end
assert(acid)

local dt = 1 / 20
local function lane(floor: number, hurt: boolean?)
	local w = World.new("Arena", floor)
	w.sim = Sim.new(48, 18, 48)
	local squad = {}
	for _, e in w.enemies do
		if e.charger then
			e.x, e.z, e.cool = 25 + 3 * #squad, 17, 0
			if hurt then
				e.hp = e.maxHp / 2
			end
			table.insert(squad, e)
		end
	end
	w.enemies = squad
	local p = w:addPlayer(1)
	w:step(dt)
	local e = squad[1]
	assert(e.wind >= 1 and e.rush and #e.marks >= 3)
	if #squad > 1 then
		assert(not squad[2].rush, "one marked lane at a time")
	end
	local packet = Snap.pack(1, 1, w, {}, 0, 0, 0)
	assert(#Snap.read(packet).marks == #e.marks)
	return w, e, p
end

local function finish(w, e)
	for _ = 1, 50 do
		w:step(dt)
		if not e.rush then
			break
		end
	end
	assert(not e.rush and #e.marks == 0)
end

local w, e, p = lane(6)
finish(w, e)
assert(p.hp == 90, "one hit for staying in the lane")
lane(8) -- Both chargers are ready, only one can claim a lane.
local dodge, runner, target = lane(6)
target.x += 8
for _ = 1, 15 do
	dodge:step(dt)
end
assert(runner.z == 17 and runner.marks[#runner.marks].x == 25)
finish(dodge, runner)
assert(target.hp == 100 and math.abs(runner.z - 5) < 0.01, "sidestep the locked lane")
local blocked, stopped, safe = lane(6)
blocked.sim:fill(20, 1, 11, 30, 8, 12, Sim.STONE)
finish(blocked, stopped)
assert(stopped.z > 12 and safe.hp == 100, "stone stops a rush")
local left, canceled = lane(6)
left:addPlayer(2)
left:removePlayer(1)
left:step(dt)
assert(not canceled.rush and #canceled.marks == 0, "do not transfer a warning")
for _, hurt in { false, true } do
	local boss, brute, bait = lane(10, hurt)
	bait.x += 8
	finish(boss, brute)
	assert(boss.lastShot == (if hurt then 1 else 0), "only the wounded boss lobs acid")
end
print("Upper packs, party scaling, shared charge warning, dodge, cover, cancellation and boss phase passed")
