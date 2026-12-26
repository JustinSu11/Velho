--!nonstrict
-- Stains and damage. The player and every enemy use these same rules, so
-- anything that can happen to an enemy can happen to you.
local Sim = require(script.Parent.Sim)
local Status = {}

-- x, y, z = middle of the feet. r = half width, h = height.
function Status.newBody(hp: number, r: number, h: number)
	return {
		x = 0,
		y = 1,
		z = 0,
		r = r,
		h = h,
		hp = hp,
		maxHp = hp,
		oil = 0,
		wet = 0,
		burn = 0, -- seconds left
		inAcid = false,
		hurtAt = -10,
		cause = "",
		isPlayer = false,
	}
end

function Status.hurt(b, amount: number, cause: string)
	if b.hp <= 0 then
		return
	end
	b.hp -= amount
	b.cause = cause
	b.hurtAt = os.clock()
end

function Status.update(b, sim, dt: number)
	local water, oil, fire, acid = false, false, false, false
	local r = b.r * 0.9
	for y = b.y - 0.1, b.y + b.h - 0.5 do
		for _, dz in { -r, 0, r } do
			for _, dx in { -r, 0, r } do
				local m = sim:get(b.x + dx, y, b.z + dz)
				if m == Sim.WATER then
					water = true
				elseif m == Sim.OIL then
					oil = true
				elseif m == Sim.FIRE then
					fire = true
				elseif m == Sim.ACID then
					acid = true
				end
			end
		end
	end
	if water then
		b.wet = 6
		b.oil = 0
		b.burn = 0
	elseif oil then
		b.oil = 10
		b.wet = 0
	end
	if fire and b.wet <= 0 then
		b.burn = math.max(b.burn, if b.oil > 0 then 5 else 2.5)
	end
	b.inAcid = acid
	if acid then
		Status.hurt(b, 12 * dt, "Melted in acid")
	end
	if b.burn > 0 then
		if oil then
			sim:ignite(b.x, b.y + 0.5, b.z, 1.2)
		end -- a burning body lights the oil it wades in
		Status.hurt(
			b,
			(if b.oil > 0 then 14 else 7) * dt,
			if b.oil > 0 then "Burned while covered in oil" else "Burned"
		)
	end
	b.oil = math.max(0, b.oil - dt)
	b.wet = math.max(0, b.wet - dt)
	b.burn = math.max(0, b.burn - dt)
end

return Status
