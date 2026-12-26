--!nonstrict
-- One shared clock and route, with personal charge and checkpoints.
local Config = require(script.Parent.Config)
local Rooms = require(script.Parent.Rooms)
local T = Config.TOWER
local LENGTH = Config.ROOMS_PER_RUN

local Tower = {}
Tower.__index = Tower

local function layout(depth, previous)
	if depth == LENGTH then
		return "Arena"
	end
	local choices = table.clone(Rooms.Choices)
	local last = table.find(choices, previous)
	if last and #choices > 1 then
		table.remove(choices, last)
	end
	return choices[math.random(#choices)]
end

function Tower.new(checkpoint: number?)
	local start = checkpoint or 0
	assert(start >= 0 and start % LENGTH == 0, "expected a cleared checkpoint")
	local self = setmetatable({ floor = start, checkpoint = start }, Tower)
	self:next()
	return self
end

-- Safe to call at startup or on a retry of the same room request.
function Tower:next()
	if self.room and not self.result then
		return self.room
	end
	self.floor += 1
	self.seconds, self.result = 0, nil
	local depth = (self.floor - 1) % LENGTH + 1
	self.room = table.freeze({
		floor = self.floor,
		depth = depth,
		kind = layout(depth, self.room and self.room.kind),
		elite = T.ELITE_FLOORS[depth] == true,
		boss = depth == LENGTH,
	})
	return self.room
end

-- The server steps only during play, including revives. Never charge menu or loading time.
function Tower:step(dt: number)
	if not self.result and dt > 0 then
		self.seconds += dt
	end
	return self.seconds
end

-- Pass eligible players by ID or in a list. The caller pays the base drop plus
-- the shared bonus. Repeated calls return the original result without granting charge again.
function Tower:clear(eligible)
	if self.result then
		return self.result
	end
	local previous = self.checkpoint
	if self.room.boss then
		self.checkpoint = self.floor
	end
	for _, body in eligible or {} do
		if body.state ~= "out" then
			body.charge = math.min(T.MAX_CHARGE, (body.charge or 0) + T.CHARGE_PER_CLEAR)
			if self.room.boss and (body.checkpoint or previous) == previous then
				body.checkpoint = self.floor
			end
		end
	end

	-- Round once so accumulated frame times on a tier boundary get the same reward.
	local seconds = math.round(self.seconds * 1000) / 1000
	local times = T.BONUS_SECONDS[self.room.depth]
	local bonus = if seconds <= times[1] then 2 elseif seconds <= times[2] then 1 else 0
	self.result = table.freeze({
		floor = self.floor,
		seconds = seconds,
		bonus = bonus,
		checkpoint = self.checkpoint,
	})
	return self.result
end

-- Applies to the delay between casts. A wand's end-of-row reload is unchanged.
function Tower.castDelay(base: number, charge: number?)
	local fraction = math.clamp(charge or 0, 0, T.MAX_CHARGE) / T.MAX_CHARGE
	return base / (1 + T.MAX_CAST_SPEED_BONUS * fraction)
end

return Tower
