local L = require("./load")
local Phoenix, World = L.mod("Phoenix"), L.mod("World")
local w = World.new("Timber", 1)
local a, b, c = w:addPlayer(101), w:addPlayer(202), w:addPlayer(303)
local function step(dt, reviving)
	Phoenix.step(w.players, reviving or {}, dt)
end
local rescue = { [202] = 101 }

-- World sets state first. Duplicate events must never extend the window.
a.hp, a.maxHp, a.charge = -1, 120, 55
w:step(1 / 60)
assert(a.state == "down" and not w.wiped)
Phoenix.down(a)
assert(a.hp == 0 and a.downLeft == 10)
step(1, rescue)
Phoenix.down(a)
assert(a.downLeft == 9 and a.reviveSeconds == 1)
step(1, { [202] = 101, [303] = 101 })
assert(a.reviveBy == 202 and a.reviveSeconds == 2)
step(1, { [303] = 101 })
assert(a.reviveBy == 303 and a.reviveSeconds == 1, "new helper starts over")
step(1, { [101] = 101, [404] = 101 })
assert(a.reviveBy == nil and a.reviveSeconds == 0, "self and absent helpers cannot rescue")
for _ = 1, 179 do
	step(1 / 60, rescue)
end
assert(a.state == "down")
step(1 / 60, rescue)
assert(a.state == "up" and a.hp == 42 and a.charge == 45)
assert(a.downLeft == nil and a.reviveBy == nil and a.reviveSeconds == 0)
step(1, rescue)
assert(a.charge == 45, "only charged once")

-- Resolve long frames by the event that occurs first.
a.charge = 4
Phoenix.down(a)
step(7)
step(4, rescue)
assert(a.state == "up" and a.charge == 0, "exact tie saves the player")
Phoenix.down(a)
step(7.01)
step(4, rescue)
assert(a.state == "out" and b.state == "up", "late rescue fails for this player only")
Phoenix.down(a)
step(3, rescue)
assert(a.state == "out", "no re-entry after fracture")

Phoenix.down(b)
for _ = 1, 599 do
	step(1 / 60)
end
assert(b.state == "down")
step(1 / 60)
assert(b.state == "out", "expires at 10 seconds")
c.hp = 0
w:step(1 / 60)
assert(w.wiped)
step(0)
assert(c.state == "out", "wipe ends the last window immediately")

local run = {
	checkpoint = 45,
	floor = 49,
	charge = 50,
	blessings = { "Haste" },
	equipment = { { sockets = { "Power" } } },
	cards = { "Water" },
	wands = a.wands,
	currency = 100,
	mastery = { Spark = 6 },
	loot = { "Crystal" },
}
local kept = Phoenix.fracture(run)
assert(kept.checkpoint == 45 and kept.floor == 46 and kept.charge == 0 and #kept.blessings == 0)
assert(run.floor == 49 and run.charge == 50 and #run.blessings == 1)
for _, key in { "equipment", "cards", "wands", "currency", "mastery", "loot" } do
	assert(kept[key] == run[key], key .. " must survive")
end
assert(Phoenix.fracture({}).floor == 1)
assert(Phoenix.fracture({ checkpoint = 50, floor = 51 }).floor == 51)
print("Phoenix rescue, wipe and Mana Fracture checks passed")
