local L = require("./load")
local Sim, Wand, Status, Proj, En, Rooms, Config =
	L.mod("Sim"),
	L.mod("Wand"),
	L.mod("Status"),
	L.mod("Projectiles"),
	L.mod("Enemies"),
	L.mod("Rooms"),
	L.mod("Config")
local pass, fail = 0, 0
local function ok(c, msg)
	if c then
		pass += 1
	else
		fail += 1
		print("FAIL", msg)
	end
end
local function cnt(s, m)
	local n = 0
	for i = 0, s.n - 1 do
		if buffer.readu8(s.grid, i) == m then
			n += 1
		end
	end
	return n
end
local function settle(s, n)
	for t = 1, n do
		if #s.awake == 0 then
			return t
		end
		s:step()
	end
	return nil
end
math.randomseed(7)
-- materials
do
	local s = Sim.new(20, 12, 20)
	s:fill(8, 6, 8, 12, 9, 12, Sim.WATER)
	local n = cnt(s, 4)
	local t = settle(s, 2000)
	ok(cnt(s, 4) == n, "water conserved")
	ok(t, "water sleeps")
	local top = 0
	for y = 1, 12 do
		for x = 1, 20 do
			for z = 1, 20 do
				if s:get(x, y, z) == 4 then
					top = math.max(top, y)
				end
			end
		end
	end
	print("water " .. n .. " cells, top layer y=" .. top, "settled tick", t)
	ok(top <= 2, "water levels out")
end
do
	local s = Sim.new(8, 12, 8)
	s:fill(1, 1, 1, 8, 2, 8, Sim.WATER)
	s:fill(2, 6, 2, 7, 7, 7, Sim.OIL)
	settle(s, 2000)
	local lo, hi = 99, 0
	for y = 1, 12 do
		for x = 1, 8 do
			for z = 1, 8 do
				local m = s:get(x, y, z)
				if m == 3 then
					lo = math.min(lo, y)
				end
				if m == 4 then
					hi = math.max(hi, y)
				end
			end
		end
	end
	ok(lo >= hi, "oil floats lo=" .. lo .. " hi=" .. hi)
end
do
	local s = Sim.new(8, 12, 8)
	s:fill(1, 1, 1, 8, 2, 8, Sim.OIL)
	s:fill(2, 6, 2, 7, 7, 7, Sim.WATER)
	settle(s, 2000)
	local oilUnder = 0
	for x = 1, 8 do
		for z = 1, 8 do
			for y = 1, 10 do
				if s:get(x, y, z) == 3 and s:get(x, y + 1, z) == 4 then
					oilUnder += 1
				end
			end
		end
	end
	ok(oilUnder == 0, "water sinks under oil")
end
do
	local s = Sim.new(20, 10, 20)
	s:fill(3, 1, 3, 16, 1, 16, Sim.OIL)
	s:ignite(5, 1.5, 5, 1.5)
	settle(s, 3000)
	print("oil left", cnt(s, 3), "fire left", cnt(s, 5))
	ok(cnt(s, 3) <= 8 and cnt(s, 5) == 0, "oil burns out")
end
do
	local s = Sim.new(20, 10, 20)
	s:fill(5, 1, 5, 9, 6, 9, Sim.WOOD)
	s:ignite(5, 2, 5, 2)
	local peak = 0
	for t = 1, 1500 do
		s:step()
		peak = math.max(peak, cnt(s, 5))
	end
	print("wood 150 -> left", cnt(s, 2), "peak fire", peak, "fire", cnt(s, 5))
end
do
	local with, without = 0, 0
	for k = 1, 40 do
		for _, w in { true, false } do
			local s = Sim.new(20, 10, 20)
			s:fill(5, 1, 5, 9, 6, 9, Sim.WOOD)
			s:ignite(5, 2, 5, 2)
			for t = 1, 20 do
				s:step()
			end
			if w then
				s:blob(4, 3.5, 4, 2.4, Sim.WATER)
				s:blob(7, 8, 7, 2.4, Sim.WATER)
			end
			for t = 1, 1500 do
				s:step()
			end
			if w then
				with += cnt(s, 2) / 40
			else
				without += cnt(s, 2) / 40
			end
		end
	end
	print(
		string.format(
			"wood crate of 150 lit for 1s: %.0f left if you throw 2 Water Orbs, %.0f if you don't",
			with,
			without
		)
	)
	ok(with > without + 50, "water saves wood")
end
do
	local s = Sim.new(20, 10, 20)
	s:fill(8, 1, 8, 12, 5, 12, Sim.STONE)
	s:blob(10, 8, 10, 2.5, Sim.ACID)
	local a = cnt(s, 6)
	settle(s, 5000)
	print("acid", a, "->", cnt(s, 6), "stone 125 ->", cnt(s, 1))
	ok(cnt(s, 1) < 125, "acid eats stone")
end
-- wands
local function d(ids, slots)
	return table.concat(Wand.describe(Wand.new(slots or #ids, ids)), " | ")
end
print(d({ "Spark", "Spark", "Fireball" }))
print(d({ "Double", "Spark", "Water", "Trigger", "Spark", "Blast" }))
print(d({ "Trigger", "Trigger", "Spark", "Oil", "Fireball" }))
print(d({ "Power", "Bounce", "Fireball" }))
print("only helpers:", d({ "Double", "Power" }))
print("empty:", d({}, 4))
print(d({ "Double", "Double", "Spark", "Spark", "Spark" }))
ok(d({ "Double", "Spark", "Water" }) == "Spark Bolt + Water Orb", "double")
ok(d({ "Trigger", "Spark", "Fireball" }) == "Spark Bolt that drops Fireball", "trigger")
ok(Wand.plan(Wand.new(2, { "Power" })).cost == 0, "no-shot costs nothing")
-- fuzz: all wands terminate
for _ = 1, 20000 do
	local ids = {}
	for i = 1, 8 do
		ids[i] = math.random() < 0.2 and false or Wand.Order[math.random(#Wand.Order)]
	end
	local w = Wand.new(8, ids)
	for _ = 1, 10 do
		local p = Wand.plan(w)
		assert(p.next >= 1 and p.next <= 9)
		w.pointer = p.next
	end
end
ok(true, "fuzz")
-- status
do
	local s = Sim.new(20, 10, 20)
	local b = Status.newBody(100, 1, 5)
	b.x, b.z = 10, 10
	s:fill(5, 1, 5, 15, 1, 15, Sim.OIL)
	Status.update(b, s, 0.05)
	ok(b.oil > 0, "oiled")
	s:ignite(10, 1.5, 10, 2)
	local t = 0
	while b.hp > 0 and t < 20 do
		s:step()
		Status.update(b, s, 0.05)
		t += 0.05
	end
	print(string.format("standing in burning oil: hp %.0f after %.1fs, cause %s", b.hp, t, b.cause))
	local s2 = Sim.new(20, 10, 20)
	b = Status.newBody(100, 1, 5)
	b.x, b.z = 10, 10
	b.burn = 3
	s2:fill(5, 1, 5, 15, 1, 15, Sim.WATER)
	Status.update(b, s2, 0.05)
	ok(b.burn == 0 and b.wet > 0, "water puts you out")
end
-- rooms
local worst, reachFail, spawnFail, leaks = 0, 0, 0, 0
local function reach(s) -- can a player body (r=1,h=5, jump/hover 7) walk from entrance to doors
	local seen = {}
	local q = { { 24.5, 1, 4.5 } }
	local found = false
	local head = 1
	while q[head] do
		local p = q[head]
		head += 1
		if p[3] > 45 then
			found = true
			break
		end
		for _, v in { { 1, 0 }, { -1, 0 }, { 0, 1 }, { 0, -1 } } do
			local x, z = p[1] + v[1], p[3] + v[2]
			if x > 1.9 and x < 48.1 and z > 1.9 and z < 48.1 then
				local k = x * 100 + z
				if not seen[k] and En.fits(s, x, 1, z, 1, 5) then
					seen[k] = true
					table.insert(q, { x, 1, z })
				end
			end
		end
	end
	return found
end
for _, kind in { "Timber", "Cistern", "Cellar", "Works", "Arena" } do
	for i = 1, 60 do
		local r = Rooms.build(kind, math.random(5))
		local s = r.sim
		if not reach(s) then
			reachFail += 1
		end
		for _, e in r.enemies do
			if not En.fits(s, e.x, e.y, e.z, e.r, e.h) then
				spawnFail += 1
			end
		end
		local before = cnt(s, 3) + cnt(s, 4) + cnt(s, 6)
		local t = settle(s, 400)
		local after = cnt(s, 3) + cnt(s, 4) + cnt(s, 6)
		if not t or before ~= after then
			leaks += 1
		end
	end
end
print("300 rooms: no floor path", reachFail, "bad spawns", spawnFail, "leaks/never settle", leaks)
ok(spawnFail == 0, "spawns")
ok(leaks == 0, "no leaks")
ok(reachFail == 0, "reachable on foot")
print("pass", pass, "fail", fail)
if fail > 0 then
	error(fail .. " rule checks failed", 0)
end
