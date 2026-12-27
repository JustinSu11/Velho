--!strict
local L = require("./load")
L.native = true
local Rooms, World, Enemies = L.mod("Rooms"), L.mod("World"), L.mod("Enemies")
local dt = 1 / 20
local Sim, Wand, Config = L.mod("Sim"), L.mod("Wand"), L.mod("Config")

-- Stand in for the third argument that the server will pass at room creation.
local function fight(floor: number, count: number)
	math.randomseed(3100 + floor)
	local build = Rooms.build
	Rooms.build = function(kind, depth)
		return build(kind, depth, count)
	end
	local world = World.new(if floor == 10 then "Arena" else Rooms.Choices[floor - 5], floor)
	Rooms.build = build
	for i = 1, count do
		local p = world:addPlayer(i)
		p.wands[1] = Wand.new(4, { "Spark" })
	end
	-- Bots run the perimeter, jump over hazards and tap Spark every 1.5 seconds while grounded.
	for frame = 1, 3600 do
		for i, p in world.order do
			local x, z = p.x, p.z
			local step = dt * Config.WALK_SPEED
			if not p.route then
				p.route = 1
			end
			if p.route == 1 then
				z = math.max(2.1, z - step)
				if z <= 2.1 then
					p.route = 2
				end
			elseif p.route == 2 then
				x = math.min(Config.ROOM_X - 0.1, x + step)
				if x >= Config.ROOM_X - 0.1 then
					p.route = 3
				end
			elseif p.route == 3 then
				z = math.min(Config.ROOM_Z - 0.1, z + step)
				if z >= Config.ROOM_Z - 0.1 then
					p.route = 4
				end
			else
				x = math.max(2.1, x - step)
				if x <= 2.1 then
					p.route = 1
				end
			end
			if not Enemies.fits(world.sim, x, 1, z, 1, 5) then
				error(`Blocked perimeter at {x}, {z}`)
			end
			local y = p.y

			if y <= 1 then
				for n = 0, 5 do
					for _, offset in { -0.9, 0, 0.9 } do
						local m = world.sim:get(x + (x - p.x) * n + offset, 1, z + (z - p.z) * n + offset)
						if m == Sim.FIRE or m == Sim.ACID then
							p.vy = 50
							break
						end
					end
				end
			end
			if y > 1 and y < 10 and p.vy < 0 and (p.hover or 0) < 0.3 and world.sim:get(x, 1, z) == Sim.ACID then
				p.vy = Config.HOVER_SPEED
				p.hover = (p.hover or 0) + dt
			else
				p.vy = (p.vy or 0) - 196.2 * dt
			end
			if y == 1 then
				p.hover = math.max(0, (p.hover or 0) - dt)
			end
			y = math.max(1, y + p.vy * dt)
			local target, best = nil, math.huge
			for _, e in world.enemies do
				local d = (x - e.x) ^ 2 + (z - e.z) ^ 2
				if e.hp > 0 and d < best and world.sim:clearLine(x, y + 4.5, z, e.x, e.y + 2, e.z) then
					target, best = e, d
				end
			end
			world:input(i, {
				x = x,
				y = y,
				z = z,
				dx = if target then target.x - x else 0,
				dy = if target then target.y + 2 - y - 4.5 else 0,
				dz = if target then target.z - z else 0,
				held = target ~= nil and y <= 1 and frame % 30 == (i - 1) * 7,
			})
		end
		world:step(dt)
		if world.cleared or world.wiped then
			return frame * dt, world.cleared
		end
	end
	return 180, false
end
for _, count in { 1, 4 } do
	local total = 0
	for floor = 6, 10 do
		local time, ok = fight(floor, count)
		print(string.format("Floor %d, party %d, %.1f seconds", floor, count, time))
		total += time
		assert(ok, `Failed floor {floor} for {count} players`)
	end
	print(string.format("Five separate floors %.1f seconds", total))
end
