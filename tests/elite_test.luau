local L = require("./load")
local World, Sim, Rooms = L.mod("World"), L.mod("Sim"), L.mod("Rooms")
local Config = L.mod("Config")
math.randomseed(3)

-- Both the old five-room server and an absolute tower floor can select a wave.
for _, base in { 0, 5, 1000 } do
	for depth = 1, 5 do
		local room = Rooms.build(if depth == 5 then "Arena" else Rooms.Choices[depth], base + depth)
		local elites, bosses, spitters = 0, 0, 0
		for _, e in room.enemies do
			if e.kind == "Brute" then
				assert(e.hp == 420)
				bosses += 1
			elseif e.kind == "Spitter" then
				spitters += 1
			end
			if e.elite then
				assert(e.kind == "Spitter" and #e.marks == 0)
				elites += 1
			end
		end
		assert(bosses == (if depth == 5 then 1 else 0))
		assert(elites == (if depth == 2 or depth == 4 then 1 else 0))
		assert(spitters == ({ 0, 1, 2, 3, 2 })[depth])
	end
end

-- Put one real room enemy in the clear and start its first attack.
local dt = 1 / 60
local function firstShot(depth, shelf)
	local world = World.new("Works", depth)
	world.sim = Sim.new(Config.ROOM_X, Config.ROOM_Y, Config.ROOM_Z)
	local e
	for _, foe in world.enemies do
		if foe.kind == "Spitter" then
			e = foe
			break
		end
	end
	world.enemies = { e }
	e.x, e.z, e.cool = 25, 21, 0
	local player = world:addPlayer(1)
	if shelf == "platform" then
		world.sim:fill(21, 8, 2, 29, 8, 8, Sim.WOOD)
		player.y = 10 -- air under the platform and between it and the wizard
	elseif shelf then
		world.sim:fill(18, 1, 1, 32, 6, 9, Sim.STONE)
		player.y = 10 -- hovering three studs over a ledge
	end
	for _ = 1, 60 do
		world:step(dt)
		if world.lastShot > 0 then
			break
		end
	end
	assert(world.lastShot == 1)
	return world, e, player
end

local w, elite, p = firstShot(2)
local mark = elite.marks[1]
assert(mark.x == p.x and mark.z == p.z and mark.r > 0 and mark.left >= 0.35)
local initial = mark.left
p.x += 10
local hit = false
for i = 1, 120 do
	local events = w:step(dt)
	if i == 15 then
		assert(w.lastShot == 1 and mark.left < initial and mark.x == 25, "no early shot or tracking")
	end
	for _, event in events do
		if event.type == "hit" and w.lastShot == 2 and i * dt > initial - 0.1 then
			assert(event.card == "Acid" and math.abs(event.x - mark.x) < mark.r and math.abs(event.z - mark.z) < mark.r)
			hit = true
		end
	end
end
assert(hit and w.lastShot == 2 and #elite.marks == 0 and p.hp == p.maxHp, "dodge the marked follow-up")

local canceled, attacker = firstShot(2)
canceled:addPlayer(2)
canceled:removePlayer(1)
for _ = 1, 90 do
	canceled:step(dt)
end
assert(canceled.lastShot == 1 and #attacker.marks == 0, "no transfer to another player")

for _, case in { { shelf = "hill", height = 7 }, { shelf = "platform", height = 9 } } do
	local hill, spitter, jumper = firstShot(2, case.shelf)
	local ledge = spitter.marks[1]
	jumper.x += 10
	local onTarget = false
	for _ = 1, 120 do
		for _, event in hill:step(dt) do
			if event.type == "hit" and event.card == "Acid" and hill.lastShot == 2 then
				onTarget = math.abs(event.y - case.height) < 1
					and (event.x - ledge.x) ^ 2 + (event.z - ledge.z) ^ 2 < ledge.r ^ 2
			end
		end
	end
	assert(
		onTarget and ledge.y == case.height,
		"the second volley hits the marked " .. case.shelf .. " below the hovering target"
	)
end

local normal = firstShot(3)
for _ = 1, 120 do
	normal:step(dt)
end
assert(normal.lastShot == 1, "ordinary Spitters fire once")
print("Elite waves, Brute health, warning, dodge and cancellation passed")
