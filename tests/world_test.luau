-- Checks the server-run fight for 1 to 4 players, then lets bots play it.
local L = require("./load")
L.native = true
local World, Sim, Rooms, Config, Wand, Enemies = L.mod("World"), L.mod("Sim"), L.mod("Rooms"), L.mod("Config"), L.mod("Wand"), L.mod("Enemies")
local DT = 1 / 60
local pass, fail = 0, 0
local function ok(good, name: string)
	if good then pass += 1 else fail += 1; print("FAIL", name) end
end

-- An empty room, so only what a test puts in it can happen.
local function arena(ids, foes)
	local w = World.new("Timber", 1)
	w.sim = Sim.new(Config.ROOM_X, Config.ROOM_Y, Config.ROOM_Z)
	w.enemies = {}
	for i, f in foes do
		w.enemies[i] = Enemies.new(f[1], f[2], 1, f[3])
		w.enemies[i].id = i
	end
	local bodies = {}
	for i, id in ids do bodies[i] = w:addPlayer(id) end
	return w, table.unpack(bodies)
end
local function stand(w, id, x, z, more)
	local input = more or {}
	input.x, input.y, input.z = x, 1, z
	w:input(id, input)
end
local function run(w, seconds)
	local seen = {}
	for _ = 1, math.ceil(seconds / DT) do
		for _, e in w:step(DT) do
			seen[e.type] = seen[e.type] or {}
			table.insert(seen[e.type], e)
		end
	end
	return seen
end
local function count(list) return if list then #list else 0 end

math.randomseed(11)
do -- joining and leaving
	local w, a, b = arena({ 101, 102, 103, 104 }, { { "Grunt", 25, 40 } })
	ok(a ~= b and a.x ~= b.x, "players start side by side")
	ok(w:addPlayer(101) == a and #w.order == 4, "joining twice changes nothing")
	ok(not pcall(function() w:addPlayer(105) end), "a fifth player doesn't fit")
	w:removePlayer(101)
	w:removePlayer(999)
	ok(#w.order == 3 and #w.bodies == 4 and not table.find(w.bodies, a), "leaving takes the body along")
	w:input(101, { x = 1, y = 1, z = 1 })
	ok(w:addPlayer(105) ~= nil, "a free place can be filled")
end
do -- an empty room waits
	local w = World.new("Timber", 1)
	ok(#w:step(DT) == 0 and not w.wiped and not w.cleared, "nothing happens before anyone joins")
end
do -- enemies chase the nearest player who is up
	local w, a, b = arena({ 1, 2 }, { { "Grunt", 25, 30 } })
	local e = w.enemies[1]
	stand(w, 1, 25, 10); stand(w, 2, 25, 45)
	run(w, 0.1)
	ok(e.target == 2, "chases the nearest player")
	stand(w, 1, 25, 25)
	run(w, 0.1)
	ok(e.target == 1, "switches when someone gets closer")
	a.hp = 0
	local seen = run(w, 0.1)
	ok(count(seen.down) == 1 and seen.down[1].id == 1 and a.state == "down", "running out of health puts you down once")
	ok(e.target == 2 and not w.wiped, "ignores a player who is down")
	a.hp, a.state = 35, "up"
	run(w, 0.1)
	ok(e.target == 1, "chases a revived player again")
	b.hp, a.hp = 0, 0
	seen = run(w, 0.5)
	ok(count(seen.wipe) == 1 and count(seen.down) == 2 and w.wiped, "everyone down ends the fight once")
end
do -- a warned attack stays on the player it warned
	local w, a, b = arena({ 1, 2 }, { { "Grunt", 25, 25 } })
	local e = w.enemies[1]
	stand(w, 1, 25, 22.5); stand(w, 2, 10, 10)
	e.cool = 0
	run(w, 0.1)
	ok(e.wind > 0 and e.target == 1, "warns before it swings")
	stand(w, 1, 25, 10); stand(w, 2, 25, 24)
	run(w, 0.4)
	ok(a.hp == 100 and b.hp == 100, "stepping away dodges it, and a bystander isn't hit unwarned")
	stand(w, 1, 45, 45)
	run(w, 1.5)
	ok(b.hp < 100 and b.cause == "Hit by a Grunt", "then it swings at whoever is near")
end
do -- casting
	local w, a = arena({ 1, 2 }, { { "Grunt", 45, 45 } })
	stand(w, 1, 25, 10, { dx = 0, dy = 0, dz = 5, held = true })
	stand(w, 1, 25, 10, { held = false })
	local seen = run(w, DT)
	ok(count(seen.cast) == 1 and #w.shots == 1, "a click shorter than one step still casts")
	local s = w.shots[1]
	ok(s.owner == 1 and math.abs(s.vz - 110) < 0.01 and s.y > 5, "it flies where you look, from your eyes")
	ok(math.abs(a.mana - 95) < 1, "it costs mana")
	ok(count(run(w, 0.5).cast) == 0, "one click is one cast")
	a.wands[1] = Wand.new(3, { "Double", "Spark", "Spark" })
	table.clear(w.shots)
	stand(w, 1, 25, 10, { dx = 0, dy = 0, dz = 1, held = true })
	run(w, DT)
	local l, r = w.shots[1], w.shots[2]
	ok(l and r and math.abs(math.deg(math.atan2(l.vx - r.vx, l.vz + r.vz) * 2)) > 3.9, "two spells at once fan out")
	stand(w, 1, 25, 10, { active = 2, held = true })
	run(w, 0.6)
	ok(a.active == 2 and w.shots[#w.shots].shot.card == "Water", "swapping wands changes the spell")
	a.mana, a.wands[1] = 1000, Wand.new(1, { "Spark" })
	a.hp = 0
	run(w, DT)
	ok(count(run(w, 1).cast) == 0, "you can't cast while down")
end
do -- input that makes no sense
	local w, a = arena({ 1 }, { { "Grunt", 45, 45 } })
	local x, dz = a.x, a.dz
	for _, bad in { 0 / 0, math.huge, -math.huge, 1e300, "9", {}, true } :: { any } do
		w:input(1, { x = bad, y = bad, z = bad, dx = bad, dy = bad, dz = bad, held = bad ~= true and bad, active = bad })
	end
	w:input(1, nil)
	w:input(1, { dx = 0, dy = 0, dz = 0, active = 9 })
	ok(a.x == x and a.dz == dz and a.active == 1 and not a.held, "nonsense input is ignored")
	w:input(1, { x = 9000, y = -50, z = 9000 })
	ok(a.x <= Config.ROOM_X + 1 and a.y == 1 and a.z <= Config.ROOM_Z + 1, "nobody leaves the room")
	run(w, 0.2)
end
do -- the room treats everyone the same
	local w, a, b = arena({ 1, 2 }, { { "Grunt", 45, 45 } })
	stand(w, 1, 10, 10); stand(w, 2, 10, 20)
	w.sim:fill(6, 1, 6, 14, 1, 24, Sim.OIL)
	run(w, 0.2)
	ok(a.oil > 0 and b.oil > 0, "one spill coats both players")
	w.sim:ignite(10, 1.5, 10, 2)
	run(w, 3)
	ok(b.hp < 100 and b.cause:find("Burned"), "fire reaches the other player")
end
do -- teammates and spells
	local w, a, b = arena({ 1, 2 }, { { "Grunt", 45, 45 } })
	stand(w, 1, 25, 10, { dx = 0, dy = 0, dz = 1, held = true }); stand(w, 2, 25, 15)
	run(w, 0.1)
	ok(b.hp == 100, "a bolt passes through a teammate")
	a.wands[1], a.mana, a.cooldown = Wand.new(3, { "Trigger", "Spark", "Blast" }), 100, 0
	stand(w, 1, 25, 40, { dx = 0, dy = 0, dz = 1, held = true }); stand(w, 2, 25, 46)
	w.tick = -10 -- hold the materials still, so flames don't become the last thing that hurt
	run(w, 0.3)
	ok(b.hp < 100 and b.cause == "Hit by a Grunt", "then it swings at whoever is near")
end
do -- casting
	local w, a = arena({ 1, 2 }, { { "Grunt", 45, 45 } })
	stand(w, 1, 25, 10, { dx = 0, dy = 0, dz = 5, held = true })
	stand(w, 1, 25, 10, { held = false })
	local seen = run(w, DT)
	ok(count(seen.cast) == 1 and #w.shots == 1, "a click shorter than one step still casts")
	local s = w.shots[1]
	ok(s.owner == 1 and math.abs(s.vz - 110) < 0.01 and s.y > 5, "it flies where you look, from your eyes")
	ok(math.abs(a.mana - 95) < 1, "it costs mana")
	ok(count(run(w, 0.5).cast) == 0, "one click is one cast")
	a.wands[1] = Wand.new(3, { "Double", "Spark", "Spark" })
	table.clear(w.shots)
	stand(w, 1, 25, 10, { dx = 0, dy = 0, dz = 1, held = true })
	run(w, DT)
	local l, r = w.shots[1], w.shots[2]
	ok(l and r and math.abs(math.deg(math.atan2(l.vx - r.vx, l.vz + r.vz) * 2)) > 3.9, "two spells at once fan out")
	stand(w, 1, 25, 10, { active = 2, held = true })
	run(w, 0.6)
	ok(a.active == 2 and w.shots[#w.shots].shot.card == "Water", "swapping wands changes the spell")
	a.mana, a.wands[1] = 1000, Wand.new(1, { "Spark" })
	a.hp = 0
	run(w, DT)
	ok(count(run(w, 1).cast) == 0, "you can't cast while down")
end
do -- input that makes no sense
	local w, a = arena({ 1 }, { { "Grunt", 45, 45 } })
	local x, dz = a.x, a.dz
	for _, bad in { 0 / 0, math.huge, -math.huge, 1e300, "9", {}, true } :: { any } do
		w:input(1, { x = bad, y = bad, z = bad, dx = bad, dy = bad, dz = bad, held = bad ~= true and bad, active = bad })
	end
	w:input(1, nil)
	w:input(1, { dx = 0, dy = 0, dz = 0, active = 9 })
	ok(a.x == x and a.dz == dz and a.active == 1 and not a.held, "nonsense input is ignored")
	w:input(1, { x = 9000, y = -50, z = 9000 })
	ok(a.x <= Config.ROOM_X + 1 and a.y == 1 and a.z <= Config.ROOM_Z + 1, "nobody leaves the room")
	run(w, 0.2)
end
do -- the room treats everyone the same
	local w, a, b = arena({ 1, 2 }, { { "Grunt", 45, 45 } })
	stand(w, 1, 10, 10); stand(w, 2, 10, 20)
	w.sim:fill(6, 1, 6, 14, 1, 24, Sim.OIL)
	run(w, 0.2)
	ok(a.oil > 0 and b.oil > 0, "one spill coats both players")
	w.sim:ignite(10, 1.5, 10, 2)
	run(w, 3)
	ok(b.hp < 100 and b.cause:find("Burned"), "fire reaches the other player")
end
do -- teammates and spells
	local w, a, b = arena({ 1, 2 }, { { "Grunt", 45, 45 } })
	stand(w, 1, 25, 10, { dx = 0, dy = 0, dz = 1, held = true }); stand(w, 2, 25, 15)
	run(w, 0.1)
	ok(b.hp == 100, "a bolt passes through a teammate")
	a.wands[1], a.mana, a.cooldown = Wand.new(3, { "Trigger", "Spark", "Blast" }), 100, 0
	stand(w, 1, 25, 40, { dx = 0, dy = 0, dz = 1, held = true }); stand(w, 2, 25, 46)
	for _ = 1, 30 do -- stop at the blast, before its flames become the last thing that hurt
		if b.hp == 100 then run(w, DT) end
	end
	ok(b.hp < 100 and b.cause == "Blown up by a teammate's Blast", "an explosion hurts one, and says who: " .. b.cause)
	ok(a.hp == 100 or a.cause == "Blown up by your own Blast", "your own explosion is still your own")
end
do -- the end of a fight, and the next room
	local w, a, b, c = arena({ 1, 2, 3 }, { { "Spitter", 25, 30 }, { "Grunt", 40, 40 } })
	a.hp, b.hp, c.hp = 50, 95, 0
	w.enemies[1].hp = 0
	local seen = run(w, 0.1)
	ok(count(seen.kill) == 1 and seen.kill[1].kind == "Spitter" and count(seen.clear) == 0, "one enemy is left")
	ok(w.sim:get(25, 1, 30) == Sim.ACID or w.sim:get(25, 2, 30) == Sim.ACID, "a Spitter spills its acid")
	w.enemies[2].hp = 0
	seen = run(w, 0.5)
	ok(count(seen.clear) == 1 and count(seen.kill) == 1 and w.cleared, "the last kill clears the room once")
	ok(a.hp == 65 and b.hp == 100 and c.hp <= 0, "clearing heals 15, up to full, but not a player who is down")
	table.insert(a.wands[1].cards, "Blast")
	a.oil, a.mana, a.held = 5, 20, true
	local w2 = World.new("Cistern", 2)
	ok(w2:addPlayer(1, a) == a and a.hp == 65 and a.mana == 20 and #a.wands[1].cards == 5, "health, mana and wands carry over")
	ok(a.oil == 0 and not a.held and a.z == 5, "stains don't, and you start at the entrance")
end
do -- a leaver doesn't hold up the fight
	local w, a = arena({ 1, 2 }, { { "Grunt", 45, 45 } })
	a.hp = 0
	run(w, DT)
	w:removePlayer(2)
	ok(count(run(w, 0.1).wipe) == 1, "the last player standing leaving ends the fight")
end

-- Bots that play whole rooms: strafe, keep their distance, shoot what they see.
local function play(kind: string, depth: number, players: number, seed: number)
	math.randomseed(seed)
	local w = World.new(kind, depth)
	local dir = {}
	for id = 1, players do w:addPlayer(id); dir[id] = 1 end
	local t, slowest, spent, steps = 0, 0, 0, 0
	while t < 180 and not w.cleared and not w.wiped do
		for id, b in w.players do
			local near, nd = nil, math.huge
			for _, e in w.enemies do
				local d = math.sqrt((e.x - b.x) ^ 2 + (e.z - b.z) ^ 2)
				if e.hp > 0 and d < nd and w.sim:clearLine(b.x, b.y + 4.5, b.z, e.x, e.y + 2, e.z) then near, nd = e, d end
			end
			if math.random() < 0.02 then dir[id] = -dir[id] end
			local mx, mz = dir[id] * 0.7, if b.z < 24 then 0.6 else -0.6
			local input: any = { x = b.x, y = b.y, z = b.z, active = 1, held = false }
			if near then
				local ux, uz = (near.x - b.x) / nd, (near.z - b.z) / nd
				local push = if nd < 10 then -1 elseif nd > 20 then 0.5 else 0
				mx, mz = mx + ux * push, uz * push
				input.dx, input.dy, input.dz, input.held = near.x - b.x, near.y - b.y - 2.5, near.z - b.z, true
			end
			local far = Config.WALK_SPEED * DT
			if b.state == "up" then
				if Enemies.fits(w.sim, b.x + mx * far, b.y, b.z, 1, 5) then input.x += mx * far end
				if Enemies.fits(w.sim, input.x, b.y, b.z + mz * far, 1, 5) then input.z += mz * far end
			end
			w:input(id, input)
		end
		local start = os.clock()
		w:step(DT)
		local took = (os.clock() - start) * 1000
		slowest, spent, steps = math.max(slowest, took), spent + took, steps + 1
		t += DT
		for _, b in w.bodies do
			assert(b.x == b.x and b.x > 0 and b.x < 50 and b.z > 0 and b.z < 50 and b.y > 0 and b.y < 20, "a body left the room")
		end
	end
	return w, t, slowest, spent / steps
end
for players = 1, 4 do
	local clears, wipes, late, seconds, slowest, average = 0, 0, 0, 0, 0, 0
	for depth = 1, 5 do
		for seed = 1, 6 do
			local kind = if depth == 5 then "Arena" else Rooms.Choices[(seed - 1) % 4 + 1]
			local w, t, slow, mean = play(kind, depth, players, seed * 10 + depth)
			if w.cleared then clears += 1 elseif w.wiped then wipes += 1 else late += 1 end
			seconds += t / 30
			slowest, average = math.max(slowest, slow), average + mean / 30
		end
	end
	print(("%d players, 30 fights: %d won, %d lost, %d not over in 3 min, %.0f s each. Step %.2f ms average, %.1f ms worst"):format(players, clears, wipes, late, seconds, average, slowest))
	ok(clears + wipes >= 24, "most fights with " .. players .. " players end")
end

print("pass", pass, "fail", fail)
if fail > 0 then error(fail .. " world checks failed", 0) end
