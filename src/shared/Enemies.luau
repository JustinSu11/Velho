--!nonstrict
-- Enemy brains and movement on the cell grid. Drawing lives in the client.
local Config = require(script.Parent.Config)
local Status = require(script.Parent.Status)
local Encounter = require(script.Parent.Encounter)
local Enemies = {}
local GRAVITY, LOB_GRAVITY = 60, 45

function Enemies.new(kind: string, x: number, y: number, z: number, elite: boolean?)
	local def = Config.ENEMIES[kind]
	local e: any = Status.newBody(def.hp, def.r, def.h)
	e.kind, e.def = kind, def
	e.elite = elite == true
	if e.elite then
		e.marks = {}
	end
	e.x, e.y, e.z = x, y, z
	e.vy, e.face, e.stuck, e.wind, e.cool, e.grounded = 0, 0, 0, 0, 0.8 + math.random(), false
	return e
end

-- Does a body of this size fit here?
function Enemies.fits(sim, x, y, z, r: number, h: number): boolean
	local e = r - 0.05
	for yy = y + 0.05, y + h - 0.05, 0.95 do
		for zz = z - e, z + e, math.max(0.5, e) do
			for xx = x - e, x + e, math.max(0.5, e) do
				if sim:solid(xx, yy, zz) then
					return false
				end
			end
		end
	end
	return true
end
local fits = Enemies.fits

local function walk(e, sim, dx: number, dz: number, dt: number)
	local blocked = false
	for axis = 1, 2 do
		local nx = if axis == 1 then e.x + dx * dt else e.x
		local nz = if axis == 2 then e.z + dz * dt else e.z
		if fits(sim, nx, e.y, nz, e.r, e.h) then
			e.x, e.z = nx, nz
		elseif e.grounded and fits(sim, nx, math.floor(e.y) + 1, nz, e.r, e.h) then
			e.x, e.z, e.y = nx, nz, math.floor(e.y) + 1 -- step up one cell
		else
			blocked = true
		end
	end
	if blocked then
		e.stuck += dt
		if e.stuck > 0.35 and e.grounded then
			e.stuck = 0
			if e.def.smash then
				local d = math.max(0.01, math.sqrt(dx * dx + dz * dz))
				sim:carve(e.x + dx / d * e.r * 1.6, e.y + e.h * 0.5, e.z + dz / d * e.r * 1.6, e.h * 0.55, 2)
				return "smash"
			end
			e.vy = 27 -- hop over it
		end
	else
		e.stuck = 0
	end
	return nil
end

local function lob(e, shoot, x, y, z, t, dt)
	local vx, vz = (x - e.x) / t, (z - e.z) / t
	-- Projectiles.step applies gravity before moving each frame.
	local vy = (y - (e.y + 3.2)) / t + 0.5 * LOB_GRAVITY * (t + dt)
	local speed = math.sqrt(vx * vx + vy * vy + vz * vz)
	if speed == 0 then
		return
	end
	shoot(e, vx / speed, vy / speed, vz / speed, speed)
end

-- shoot(e, dx, dy, dz, speed) lobs acid. Returns "smash", "hit" or nil for effects.
function Enemies.step(e, sim, player, others, dt: number, shoot)
	local def, event = e.def, nil
	local dx, dz = player.x - e.x, player.z - e.z
	local dist = math.max(0.01, math.sqrt(dx * dx + dz * dz))
	local ux, uz = dx / dist, dz / dist
	e.face = math.atan2(-dx, -dz)
	e.cool -= dt
	local mark = e.elite and e.marks[1]
	if mark then
		mark.left -= dt
		-- World cancels a windup if the target goes down or leaves.
		if mark.left <= 0 or (e.followup and e.wind <= 0) then
			e.marks[1], e.followup = nil, nil
		end
	end

	-- gravity
	e.vy = math.max(-50, e.vy - GRAVITY * dt)
	local ny = e.y + e.vy * dt
	if fits(sim, e.x, ny, e.z, e.r, e.h) then
		e.y = ny
		e.grounded = false
	else
		e.grounded = e.vy <= 0
		if e.grounded then
			e.y = math.ceil(ny - 0.001)
		end
		if not fits(sim, e.x, e.y, e.z, e.r, e.h) then
			e.y += 1
		end -- something filled in underneath
		e.vy = 0
	end

	if e.rush then
		local flight = Encounter.advanceRush(e, player, sim, dt, fits)
		if flight then
			lob(e, shoot, e.x, e.y, e.z, flight, dt)
		end
		return nil
	end
	if e.wind > 0 then -- attack is winding up: stand still so the player can react
		e.wind -= dt
		if e.wind <= 0 then
			if def.melee then
				if dist < def.reach + 1 and math.abs(player.y - e.y) < e.h then
					Status.hurt(player, def.melee, "Hit by a " .. e.kind)
					event = "hit"
				end
			elseif e.followup then
				-- Aim at the original floor mark, even after the player dodges.
				lob(e, shoot, mark.x, mark.y, mark.z, def.flight, dt)
				mark.left, e.followup = def.flight, nil
			else
				lob(e, shoot, player.x, player.y + 2.5, player.z, math.max(0.25, dist / 26), dt)
				if e.elite then
					e.wind, e.followup = def.secondWindup, true
					-- Lock the surface under a hovering wizard, even if they dodge later.
					local ground = math.floor(player.y)
					while ground > 1 and not sim:solid(player.x, ground - 1, player.z) do
						ground -= 1
					end
					e.marks[1] =
						{ x = player.x, y = ground, z = player.z, r = def.markRadius, left = e.wind + def.flight }
				end
			end
		end
		return event
	end

	local mx, mz = ux, uz
	if def.melee then
		if e.charger and e.grounded and e.cool <= 0 and Encounter.startRush(e, others, sim, ux, uz, dist) then
			return nil
		end
		if e.flank and dist > Config.TOWER.RUSH.reach * 0.5 and e.stuck == 0 then
			mx, mz = (ux - uz * e.flank) / math.sqrt(2), (uz + ux * e.flank) / math.sqrt(2)
		end
		if dist < def.reach then
			mx, mz = 0, 0
			if e.cool <= 0 and math.abs(player.y - e.y) < e.h then
				e.wind = def.windup
				e.cool = def.cooldown + def.windup
			end
		end
	else
		local sees = sim:clearLine(e.x, e.y + 3, e.z, player.x, player.y + 3, player.z)
		if sees and dist < def.keep * 0.6 then
			mx, mz = -ux, -uz
		elseif sees and dist < def.keep * 1.4 then
			mx, mz = 0, 0
		end
		if sees and e.cool <= 0 and dist < 34 then
			e.wind = def.windup
			e.cool = def.shoot
		end
	end
	for _, o in others do -- keep a little space between enemies
		if o ~= e and o.hp > 0 then
			local ox, oz = e.x - o.x, e.z - o.z
			local d = math.sqrt(ox * ox + oz * oz)
			local want = e.r + o.r + 0.6
			if d < want and d > 0.01 then
				mx += ox / d
				mz += oz / d
			end
		end
	end
	if mx ~= 0 or mz ~= 0 then
		local speed = def.speed * (if e.burn > 0 then 1.25 else 1)
		event = walk(e, sim, mx * speed, mz * speed, dt)
	end
	return event
end

return Enemies
