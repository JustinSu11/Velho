--!strict
-- Pack composition, flanking and the single shared charge lane.
local Config = require(script.Parent.Config)
local Status = require(script.Parent.Status)
local Encounter = {}
local tuning = Config.TOWER
type Body = typeof(Status.newBody(1, 1, 1))
type Enemy = Body & {
	kind: string,
	def: { melee: number, reach: number },
	wind: number,
	cool: number,
	marks: { { x: number, z: number, r: number, left: number } },
	rush: { x: number, z: number, left: number, hit: boolean }?,
	charger: boolean?,
	acidTrail: boolean?,
	flank: number?,
}
type Grid = { clearLine: (Grid, number, number, number, number, number, number) -> boolean }
type Fits = (Grid, number, number, number, number, number) -> boolean

function Encounter.extra(stage: number, climb: number, players: number?)
	local extra = if climb > 0 then tuning.EXTRA_GRUNTS else tuning.FIRST_EXTRA
	return math.clamp((players or 1) - 1, 0, 3) * extra[stage] + (if climb > 0 then tuning.UPPER_GRUNTS[stage] else 0)
end

function Encounter.assign(foe: Enemy, slot: string, i: number, climb: number, stage: number)
	if climb == 0 then
		return
	end
	if slot == "Brute" or (slot == "Grunt" and i <= tuning.CHARGERS[stage]) then
		foe.charger = true
		foe.marks = {}
		foe.acidTrail = slot == "Grunt" and climb >= 10 and (climb + stage) % 2 == 1
	elseif slot == "Grunt" and climb >= 4 and i % 2 == 0 then
		foe.flank = if (climb + i // 2) % 2 == 0 then 1 else -1
	end
end

local rush = Config.TOWER.RUSH

-- A line of the existing warning discs. The destination stays fixed even
-- if the target moves. Breaking line of sight behind stone stops a rush.
function Encounter.startRush(e: Enemy, others: { Enemy }, sim: Grid, ux: number, uz: number, dist: number)
	local radius = e.r + 1
	local reach = if e.kind == "Brute" then rush.bossReach else rush.reach
	if
		dist < e.def.reach
		or dist > reach
		or not sim:clearLine(e.x, e.y + 1, e.z, e.x + ux * dist, e.y + 1, e.z + uz * dist)
	then
		return false
	end
	for _, other in others do
		if other.hp > 0 and other.rush then
			return false
		end
	end
	local steps = math.ceil(dist / radius)
	for i = 1, steps do
		local d = dist * i / steps
		e.marks[i] = { x = e.x + ux * d, z = e.z + uz * d, r = radius, left = rush.warning + d / rush.speed }
	end
	e.rush = { x = ux, z = uz, left = dist, hit = false }
	e.wind = rush.warning + dist / rush.speed
	e.cool = e.wind + rush.recovery
	return true
end

local function stopRush(e: Enemy)
	e.wind, e.rush = 0, nil
	table.clear(e.marks)
end

function Encounter.advanceRush(e: Enemy, player: Body, sim: Grid, dt: number, fits: Fits): number?
	local path = assert(e.rush, "Expected an active charge")
	-- World cancels the warning when a player falls or leaves.
	if e.wind <= 0 then
		stopRush(e)
		return nil
	end
	e.wind -= dt
	for _, m in e.marks do
		m.left = math.max(0, m.left - dt)
	end
	local travel = path.left - math.max(0, e.wind) * rush.speed
	while travel > 0 do
		local step = math.min(1, travel)
		local x, z = e.x + step * path.x, e.z + step * path.z
		if not fits(sim, x, e.y, z, e.r, e.h) then
			stopRush(e)
			return nil
		end
		e.x, e.z = x, z
		path.left -= step
		travel -= step
		if
			not path.hit
			and (player.x - x) ^ 2 + (player.z - z) ^ 2 <= (e.r + player.r) ^ 2
			and math.abs(player.y - e.y) < e.h
		then
			Status.hurt(player, e.def.melee, "Charged by a " .. e.kind)
			path.hit = true
		end
	end
	if e.wind <= 0 then
		-- The wounded Brute pollutes its landing spot. Sidestep the
		-- warning instead of immediately following it back in.
		if e.acidTrail or (e.kind == "Brute" and e.hp <= e.maxHp * rush.phase) then
			stopRush(e)
			return rush.flight
		end
		stopRush(e)
	end
	return nil
end

return Encounter
