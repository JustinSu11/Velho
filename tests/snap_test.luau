-- Checks that what a player's device reads is what the server packed.
local L = require("./load")
local Snap, World, Projectiles = L.mod("Snap"), L.mod("World"), L.mod("Projectiles")
local function near(a: number, b: number, by: number, name: string)
	assert(math.abs(a - b) <= by, `{name}: sent {a}, got {b}`)
end

math.randomseed(4)
local world = World.new("Arena", 5)
local ids = { -1, -2, 9876543210, 4 } -- Studio test players have negative ids, real ones go past 32 bits
for _, id in ids do world:addPlayer(id) end
local me = world.players[9876543210]
me.x, me.y, me.z, me.hp, me.mana, me.burn, me.wands[1].pointer = 12.345, 3.5, 48.999, 0.04, 50, 2, 3
world.players[-2].state = "down"
local foe = world.enemies[1]
foe.hp, foe.face, foe.wind, foe.wet = 0.01, -1, 0.2, 3
world.enemies[2].hp = 0
local function shoot(n: number)
	for _ = 1, n do
		local p: any = Projectiles.new({ card = "Fireball", dmg = 1, bounce = 0, grow = 1 }, true, 10, 5, 20, 0.6, 0, -0.8)
		world.lastShot += 1
		p.id = world.lastShot
		table.insert(world.shots, p)
	end
end
shoot(3)

local got = Snap.read(Snap.pack(65537, 258, world, { { 1, 2, 3 }, { 48, 18, 48 } }, 1.26, 0.5))
assert(got.seq == 1 and got.room == 2, "counters wrap around")
near(1.3, got.stepMs, 0.001, "step time")
local mine = got.players[9876543210]
near(me.x, mine.x, 0.001, "x"); near(me.z, mine.z, 0.001, "z")
assert(mine.hp > 0, "someone barely alive must not look dead")
near(50, mine.mana, 0.5, "mana")
assert(mine.burn > 0 and mine.oil == 0 and mine.up and mine.pointers[1] == 3, "stains, state and wands")
assert(got.players[-1] and not got.players[-2].up, "a downed player")
local e = got.enemies[1]
assert(e.hp > 0 and e.wind > 0 and e.wet > 0 and e.burn == 0, "enemy state")
near(-1 % (2 * math.pi), e.face, 0.03, "facing")
assert(got.enemies[2] == nil, "dead enemies are left out")
assert(#got.fires == 2 and got.fires[2][2] == 18, "fires")
local s = got.shots[3]
assert(s.card == "Fireball" and s.big and s.vx == 36 and s.vz == -48, "spells")

shoot(500)
local data = Snap.pack(1, 1, world, { { 1, 1, 1 }, { 1, 1, 1 }, { 1, 1, 1 }, { 1, 1, 1 }, { 1, 1, 1 }, { 1, 1, 1 } }, 0, 0)
assert(buffer.len(data) <= Snap.LIMIT, "always fits in one message")
assert(Snap.read(data).shots[503], "the newest spells win")
print("snapshots match, biggest " .. buffer.len(data) .. " bytes")
