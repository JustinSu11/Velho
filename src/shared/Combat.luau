--!nonstrict
-- What happens when a spell lands.
local Sim = require(script.Parent.Sim)
local Wand = require(script.Parent.Wand)
local Status = require(script.Parent.Status)
local Projectiles = require(script.Parent.Projectiles)
local Combat = {}

-- x, y, z is the last free spot before the hit; p.hx, p.hy, p.hz is the hit itself.
function Combat.impact(p, sim, bodies, x, y, z, target, shots)
	local shot, card = p.shot, Wand.Cards[p.shot.card]
	local who = if p.fromPlayer then "your own " .. card.name else "a Spitter"
	if target then
		Status.hurt(target, shot.dmg, "Hit by " .. who)
	end
	if card.carve then
		sim:carve(p.hx, p.hy, p.hz, card.carve + shot.grow * 0.6, 1)
	end
	if card.blob then
		sim:blob(x, y, z, card.radius + shot.grow * 0.8, Sim[card.blob])
	end
	if card.ignite then
		sim:ignite(x, y, z, card.ignite + shot.grow)
		if target and target.wet <= 0 then
			target.burn = math.max(target.burn, 2.5)
		end
	elseif card.hot and sim:get(p.hx, p.hy, p.hz) == Sim.OIL then
		sim:ignite(p.hx, p.hy, p.hz, 1.2)
	end
	if card.blast then
		local r = card.blast + shot.grow
		sim:explode(x, y, z, r)
		for _, b in bodies do
			local dx, dy, dz = b.x - x, b.y + b.h * 0.5 - y, b.z - z
			local d = math.sqrt(dx * dx + dy * dy + dz * dz)
			if b.hp > 0 and b ~= target and d < r + 3 then
				Status.hurt(b, shot.dmg * (1 - d / (r + 3)) * (if b.isPlayer then 0.8 else 1.2), "Blown up by " .. who)
			end
		end
	end
	if shot.payload then -- a Trigger spell drops its next spell right here
		local v = math.max(0.01, math.sqrt(p.vx * p.vx + p.vy * p.vy + p.vz * p.vz))
		table.insert(shots, Projectiles.new(shot.payload, p.fromPlayer, x, y, z, p.vx / v, p.vy / v, p.vz / v))
	end
end

return Combat
