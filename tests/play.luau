-- A simple bot plays whole runs through the same modules the client uses.
local L = require("./load")
L.native = true
local Sim, Wand, Status, Proj, En, Rooms, Config =
	L.mod("Sim"),
	L.mod("Wand"),
	L.mod("Status"),
	L.mod("Projectiles"),
	L.mod("Enemies"),
	L.mod("Rooms"),
	L.mod("Config")
local Combat = L.mod("Combat")
local function run(seed, cards, skill)
	math.randomseed(seed)
	local wand = Wand.new(4, cards)
	local p = Status.newBody(100, 1, 5)
	p.isPlayer = true
	local times, causes = {}, nil
	for depth = 1, 5 do
		local kind = depth == 5 and "Arena" or Rooms.Choices[math.random(4)]
		local room = Rooms.build(kind, depth)
		local s = room.sim
		p.x, p.y, p.z = 24.5, 1, 4.5
		p.oil = 0
		p.burn = 0
		p.wet = 0
		local shots, mana, cd, t, acc = {}, 100, 0, 0, 0
		local bodies = { p }
		for _, e in room.enemies do
			table.insert(bodies, e)
		end
		local dirT, sx = 0, 1
		while t < 180 do
			local dt = 1 / 60
			t += dt
			acc += dt
			cd -= dt
			mana = math.min(100, mana + 34 * dt)
			if acc >= 0.05 then
				acc -= 0.05
				s:step()
				for _, b in bodies do
					if b.hp > 0 then
						Status.update(b, s, 0.05)
					end
				end
			end
			local near, nd = nil, 1e9
			for _, e in room.enemies do
				if e.hp > 0 then
					En.step(e, s, p, room.enemies, dt, function(e2, dx, dy, dz, v)
						table.insert(
							shots,
							Proj.new(
								{ card = "Acid", dmg = 8, bounce = 0, grow = -1 },
								false,
								e2.x,
								e2.y + 3.2,
								e2.z,
								dx,
								dy,
								dz,
								v
							)
						)
					end)
					local d = math.sqrt((e.x - p.x) ^ 2 + (e.z - p.z) ^ 2)
					if d < nd and s:clearLine(p.x, p.y + 4.5, p.z, e.x, e.y + 2, e.z) then
						near, nd = e, d
					end
				end
			end
			-- bot moves: strafe, back off when close, seek when blind
			dirT -= dt
			if dirT <= 0 then
				dirT = 0.8 + math.random()
				sx = -sx
			end
			local mx, mz = sx * 0.7, 0
			if near then
				local ux, uz = (near.x - p.x) / nd, (near.z - p.z) / nd
				if nd < 10 then
					mx -= ux
					mz -= uz
				elseif nd > 20 then
					mx += ux * 0.5
					mz += uz * 0.5
				end
			else
				mz += (p.z < 24 and 0.6 or -0.6)
			end
			local sp = 16 * dt
			if En.fits(s, p.x + mx * sp, p.y, p.z, 1, 5) then
				p.x += mx * sp
			end
			if En.fits(s, p.x, p.y, p.z + mz * sp, 1, 5) then
				p.z += mz * sp
			end
			if near and cd <= 0 then
				local plan = Wand.plan(wand)
				if #plan.shots > 0 and mana >= plan.cost then
					mana -= plan.cost
					wand.pointer = plan.next
					cd = plan.ended and 0.45 or 0.17
					for _, sh in plan.shots do
						local err = (1 - skill) * 0.18
						local dx, dy, dz = near.x - p.x, near.y + 2 - (p.y + 4.5), near.z - p.z
						local c = Wand.Cards[sh.card]
						local tt = nd / c.speed
						dy += 0.5 * c.gravity * tt * tt
						local m = math.sqrt(dx * dx + dy * dy + dz * dz)
						dx /= m
						dy /= m
						dz /= m
						dx += (math.random() - 0.5) * err
						dy += (math.random() - 0.5) * err
						dz += (math.random() - 0.5) * err
						m = math.sqrt(dx * dx + dy * dy + dz * dz)
						table.insert(shots, Proj.new(sh, true, p.x, p.y + 4.5, p.z, dx / m, dy / m, dz / m))
					end
				end
			end
			Proj.step(shots, s, bodies, dt, function(pr, x, y, z, b)
				Combat.impact(pr, s, bodies, x, y, z, b, shots)
			end)
			if p.hp <= 0 then
				return depth, false, times, p.cause
			end
			local alive = 0
			for _, e in room.enemies do
				if e.hp > 0 then
					alive += 1
					if e.y < 0 or e.y > 18 or e.x ~= e.x then
						error("enemy escaped")
					end
				end
			end
			if alive == 0 then
				break
			end
		end
		table.insert(times, t)
		p.hp = math.min(100, p.hp + 15)
	end
	return 5, true, times, nil
end
for _, w in
	{
		{ "Spark", "Spark", "Fireball" },
		{ "Spark", "Spark", "Spark" },
		{ "Power", "Spark", "Trigger", "Fireball" },
		{ "Double", "Spark", "Spark" },
		{ "Oil", "Fireball", "Spark" },
	}
do
	for _, skill in { 0.3, 0.8 } do
		local wins, depths, tt, nt, causes, stuck = 0, 0, 0, 0, {}, 0
		for seed = 1, 20 do
			local d, won, times, c = run(seed, w, skill)
			depths += d
			if won then
				wins += 1
			end
			for _, v in times do
				tt += v
				nt += 1
				if v >= 179 then
					stuck += 1
				end
			end
			if c then
				causes[c] = (causes[c] or 0) + 1
			end
		end
		local cs = ""
		for k, v in causes do
			cs ..= k .. "=" .. v .. "; "
		end
		print(
			table.concat(w, ","),
			"skill",
			skill,
			"wins",
			wins .. "/20",
			"avg room",
			depths / 20,
			string.format("avg clear %.0fs timeouts %d", tt / math.max(1, nt), stuck),
			cs
		)
	end
end
