local L = require("./load")
local Tower, Rooms, Config = L.mod("Tower"), L.mod("Rooms"), L.mod("Config")
local T = Config.TOWER

-- Re-reading the route cannot skip the current floor or re-roll the room.
local climb = Tower.new()
assert(climb.floor == 1 and climb.checkpoint == 0 and climb.seconds == 0)
assert(not pcall(Tower.new, -5) and not pcall(Tower.new, 44))
local previous
for floor = 1, 100 do
	local room = climb:next()
	assert(room == climb:next() and room.floor == floor and climb.seconds == 0)
	assert(room.depth == (floor - 1) % 5 + 1)
	assert(room.elite == (floor % 5 == 2 or floor % 5 == 4))
	if Config.WAVES[2].EliteSpitter then
		assert(room.elite == ((Config.WAVES[room.depth].EliteSpitter or 0) > 0))
	end
	assert(room.boss == (floor % 5 == 0))
	assert(Rooms.Types[room.kind] and room.kind ~= previous)
	assert((room.kind == "Arena") == room.boss)
	previous = room.kind
	assert(climb.checkpoint == math.floor((floor - 1) / 5) * 5)
	climb:step(600) -- even a very slow clear advances
	local result = climb:clear()
	assert(result.floor == floor and result.bonus == 0)
	assert(result.checkpoint == math.floor(floor / 5) * 5)
	assert(climb:step(90) == 600 and climb:clear() == result)
end

-- Inclusive thresholds, even with frame-sized steps. No penalties for slow runs.
for _, case in { { 45, 2 }, { 45.001, 1 }, { 65, 1 }, { 65.001, 0 } } do
	local attempt = Tower.new()
	for _ = 1, 45 * 60 do
		attempt:step(1 / 60)
	end
	attempt:step(case[1] - 45)
	local result = attempt:clear()
	assert(result.seconds == case[1] and result.bonus == case[2])
end

-- A borrowed checkpoint cannot lower a veteran's progress. Fully defeated
-- players can't gain more charge or be carried through a later checkpoint.
local group = Tower.new(45)
local ally = { checkpoint = 45, state = "up" }
local veteran = { checkpoint = 250, state = "up", charge = T.MAX_CHARGE }
local out = { checkpoint = 45, state = "out", charge = 0 }
local bodies = { [101] = ally, [202] = veteran, [303] = out }
for floor = 46, 50 do
	assert(group:next().floor == floor)
	assert(group.checkpoint == 45 and ally.checkpoint == 45)
	group:step(90)
	local result = group:clear(bodies)
	local charge = ally.charge
	assert(charge == math.min((floor - 45) * T.CHARGE_PER_CLEAR, T.MAX_CHARGE))
	assert(group:clear(bodies) == result and ally.charge == charge)
	if floor == 50 then
		assert(result.bonus == 2)
	end
end
assert(ally.checkpoint == 50 and veteran.checkpoint == 250)
assert(out.checkpoint == 45 and out.charge == 0)
assert(group:next().floor == 51 and veteran.charge == T.MAX_CHARGE)
assert(Tower.new(out.checkpoint).floor == 46 and Tower.new(ally.checkpoint).floor == 51)

local base = Config.CAST_DELAY
assert(Tower.castDelay(base, nil) == base)
assert(Tower.castDelay(base, T.MAX_CHARGE / 2) < base)
assert(Tower.castDelay(base, T.MAX_CHARGE) == base / (1 + T.MAX_CAST_SPEED_BONUS))
assert(Tower.castDelay(base, T.MAX_CHARGE * 2) == Tower.castDelay(base, T.MAX_CHARGE))
print("Tower route, timing, rewards, charge and checkpoints passed")
