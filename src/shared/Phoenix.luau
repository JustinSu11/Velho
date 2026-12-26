--!nonstrict
-- Server-side rescue rules. World owns damage and emits "down" before
-- Phoenix starts its clock. No Roblox instances or wall clock required.
local rules = require(script.Parent.Config).PHOENIX
local Phoenix = {}
local EPS = 1e-8 -- accumulated frame time can miss a boundary by a few ulps

function Phoenix.down(body)
	if body.state == "out" or body.downLeft ~= nil then
		return
	end
	body.state, body.hp = "down", 0
	body.downLeft, body.reviveSeconds, body.reviveBy = rules.DOWN_SECONDS, 0, nil
end

-- Pass world.players and a server-validated map of helper id -> target id.
-- Step even on a wipe, before leaving the room. Only an uninterrupted
-- rescue by the same player counts. Two helpers cannot speed it up.
-- Returns who got back up: body -> id of the helper who did it.
function Phoenix.step(bodies, reviving, dt: number)
	assert(dt >= 0 and dt < math.huge, "invalid Phoenix timestep")
	local standing = false
	local helpers, revived = {}, {}
	for id, helper in bodies do
		if helper.state == "up" and helper.hp > 0 then
			standing = true
			local target = bodies[reviving[id]]
			if target and target.state == "down" and (helpers[target] == nil or target.reviveBy == id) then
				helpers[target] = id
			end
		end
	end

	for _, body in bodies do
		if body.state ~= "down" then
			continue
		end
		Phoenix.down(body) -- also handles a fresh World down event
		local helper = helpers[body]
		if helper ~= body.reviveBy then
			body.reviveBy, body.reviveSeconds = helper, 0
		end
		-- A long frame may cross both deadlines. Count only the portion
		-- before expiry and give a rescue on the exact boundary priority.
		if helper ~= nil then
			body.reviveSeconds += math.min(dt, body.downLeft)
		end
		body.downLeft -= dt
		if body.reviveSeconds + EPS >= rules.REVIVE_SECONDS then
			body.state, body.hp = "up", body.maxHp * rules.REVIVE_HEALTH
			body.charge = math.max(0, (body.charge or 0) - rules.CHARGE_LOSS)
			revived[body] = helper
		elseif not standing or body.downLeft <= EPS then
			body.state, body.hp = "out", 0
		else
			continue
		end
		body.downLeft, body.reviveBy, body.reviveSeconds = nil, nil, 0
	end
	return revived
end

-- Call for each "out" player, never on the shared tower. Return a fresh
-- run with the earned inventory intact, without copying combat state.
function Phoenix.fracture(run)
	local checkpoint = run.checkpoint or 0
	return {
		checkpoint = checkpoint,
		floor = checkpoint + 1,
		charge = 0,
		blessings = {},
		equipment = run.equipment,
		cards = run.cards,
		wands = run.wands,
		currency = run.currency,
		mastery = run.mastery,
		loot = run.loot,
	}
end

return Phoenix
