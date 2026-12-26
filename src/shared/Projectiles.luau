--!nonstrict
-- Moves spells through the room and reports what they hit.
local Sim = require(script.Parent.Sim)
local Wand = require(script.Parent.Wand)
local Projectiles = {}

-- dir must have length 1. speed is optional (enemy lobs pick their own).
function Projectiles.new(shot, fromPlayer: boolean, x, y, z, dx, dy, dz, speed: number?)
	local v = speed or Wand.Cards[shot.card].speed
	return {
		shot = shot,
		fromPlayer = fromPlayer,
		x = x,
		y = y,
		z = z,
		vx = dx * v,
		vy = dy * v,
		vz = dz * v,
		age = 0,
		bounce = shot.bounce,
		dead = false,
	}
end

local function hits(b, x, y, z): boolean
	local r = b.r + 0.35
	return b.hp > 0 and math.abs(x - b.x) < r and math.abs(z - b.z) < r and y > b.y - 0.2 and y < b.y + b.h + 0.2
end

-- onHit(p, x, y, z, body) is called at the last free spot before the hit;
-- hx, hy, hz on the projectile hold the spot that was hit.
function Projectiles.step(list, sim, bodies, dt: number, onHit)
	for k = #list, 1, -1 do
		local p = list[k]
		local card = Wand.Cards[p.shot.card]
		p.age += dt
		p.vy -= card.gravity * dt
		local dist = math.sqrt(p.vx * p.vx + p.vy * p.vy + p.vz * p.vz) * dt
		local steps = math.max(1, math.ceil(dist / 0.45))
		local sdt = dt / steps
		for _ = 1, steps do
			local nx, ny, nz = p.x + p.vx * sdt, p.y + p.vy * sdt, p.z + p.vz * sdt
			local body = nil
			for _, b in bodies do
				if b.isPlayer ~= p.fromPlayer and hits(b, nx, ny, nz) then
					body = b
					break
				end
			end
			local m = sim:get(nx, ny, nz)
			local splash = card.hot and (m == Sim.OIL or (m == Sim.WATER and card.ignite))
			if body or splash then
				p.dead = true
			elseif sim:solid(nx, ny, nz) then
				if p.bounce > 0 then
					p.bounce -= 1
					if sim:solid(nx, p.y, p.z) then
						p.vx = -p.vx * 0.9
					end
					if sim:solid(p.x, ny, p.z) then
						p.vy = -p.vy * 0.8
					end
					if sim:solid(p.x, p.y, nz) then
						p.vz = -p.vz * 0.9
					end
					nx, ny, nz = p.x, p.y, p.z
				else
					p.dead = true
				end
			end
			if p.dead then
				p.hx, p.hy, p.hz = nx, ny, nz
				onHit(p, p.x, p.y, p.z, body)
				break
			end
			p.x, p.y, p.z = nx, ny, nz
		end
		if p.age > 5 then
			p.dead = true
		end
		if p.dead then
			table.remove(list, k)
		end
	end
end

return Projectiles
