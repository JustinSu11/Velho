--!nonstrict
-- One room's fight for 1 to 4 players, with no screen: the server runs it and
-- every client only draws the result. A player's body carries everything about
-- them (health, stains, wands, mana), so it can walk into the next room's World.
local Combat = require(script.Parent.Combat)
local Config = require(script.Parent.Config)
local Enemies = require(script.Parent.Enemies)
local Paths = require(script.Parent.Paths)
local Phoenix = require(script.Parent.Phoenix)
local Projectiles = require(script.Parent.Projectiles)
local Rooms = require(script.Parent.Rooms)
local Sim = require(script.Parent.Sim)
local Status = require(script.Parent.Status)
local Tower = require(script.Parent.Tower)
local Wand = require(script.Parent.Wand)

local World = {}
World.__index = World
World.MAX_PLAYERS = 4

local TICK = 1 / Config.SIM_HZ
local EYE = 4.5 -- spells leave from this far above the feet
local SPREAD = math.rad(4) -- angle between spells cast at the same time
local CLEAR_HEAL = 15
local FAR = 60 -- beyond the reach of every enemy
local SKY = 200 -- the highest a player can be on a floor without a ceiling
local SPAWN_X, SPAWN_Z = { 0, 3, -3, 6 }, 5 -- side by side in the entrance

-- room is what Rooms.build returns. A grand floor also has spawn = { x, y, z },
-- where the group arrives, and an open sim, which makes enemies walk around cover.
function World.new(kind: string, depth: number, room: any?)
	room = room or Rooms.build(kind, depth)
	for i, e in room.enemies do
		e.id = i
	end
	local self = setmetatable({
		kind = kind,
		name = room.name,
		depth = depth,
		sim = room.sim,
		spawn = room.spawn or { x = 1 + Config.ROOM_X / 2, y = 1, z = SPAWN_Z },
		paths = if room.sim.open then Paths.new(room.sim) else nil,
		enemies = room.enemies,
		shots = {},
		players = {}, -- id -> body
		order = {}, -- player bodies in joining order
		bodies = table.clone(room.enemies), -- everyone the materials can touch
		cleared = false,
		wiped = false,
		tick = 0,
		lastShot = 0,
		events = {},
	}, World)
	return self
end

local function isUp(b): boolean
	return b.hp > 0 and b.state == "up"
end

local function listBodies(self)
	self.bodies = table.clone(self.order)
	table.move(self.enemies, 1, #self.enemies, #self.bodies + 1, self.bodies)
end

-- A rested player with full health, holding these wands or the starting ones.
function World.newPlayer(wands: any?)
	local b = Status.newBody(Config.PLAYER_HP, 1, 5) :: any
	b.isPlayer, b.state, b.mana, b.charge = true, "up", Config.MANA, 0
	b.wands = wands or { Wand.new(4, { "Spark", "Spark", "Fireball" }), Wand.new(2, { "Water" }) }
	b.active = 1
	return b
end

-- Pass the body from the last room to carry health, wands and mana over. A body
-- whose state is "out" only watches.
function World:addPlayer(id, body: any?)
	if self.players[id] then
		return self.players[id]
	end
	assert(#self.order < World.MAX_PLAYERS, "this room is full")
	local b = body or World.newPlayer()
	for _, w in b.wands do
		w.pointer = 1
	end
	b.id = id
	b.oil, b.wet, b.burn, b.inAcid = 0, 0, 0, false
	b.held, b.tapped, b.cooldown, b.reviving = false, false, 0, nil
	table.insert(self.order, b)
	b.x, b.y, b.z = self.spawn.x + SPAWN_X[#self.order], self.spawn.y, self.spawn.z
	b.dx, b.dy, b.dz = 0, 0, 1
	self.players[id] = b
	listBodies(self)
	return b
end

function World:removePlayer(id)
	local b = self.players[id]
	if not b then
		return
	end
	self.players[id] = nil
	table.remove(self.order, table.find(self.order, b) :: number)
	listBodies(self)
end

local function number(v: any): boolean
	return type(v) == "number" and v == v and math.abs(v) < 1e6
end

-- Where a player stands, where they look, what they hold down, and the id of the
-- player they are trying to revive. This comes from their device, so anything
-- that makes no sense is ignored.
function World:input(id, new)
	local b = self.players[id]
	if not b or type(new) ~= "table" then
		return
	end
	if number(new.x) and number(new.y) and number(new.z) then
		local sim = self.sim
		b.x = math.clamp(new.x, 1, sim.X - 1)
		b.y = math.clamp(new.y, 1, if sim.open then SKY else sim.Y - 1)
		b.z = math.clamp(new.z, 1, sim.Z - 1)
	end
	if number(new.dx) and number(new.dy) and number(new.dz) then
		local d = math.sqrt(new.dx * new.dx + new.dy * new.dy + new.dz * new.dz)
		if d > 0.001 then
			b.dx, b.dy, b.dz = new.dx / d, new.dy / d, new.dz / d
		end
	end
	if b.wands[new.active] then
		b.active = new.active
	end
	b.reviving = new.reviving
	b.held = new.held == true
	b.tapped = b.tapped or b.held -- a click shorter than one step still casts
end

local function emit(self, event)
	table.insert(self.events, event)
end

local function addShot(self, p, owner)
	self.lastShot += 1
	p.id, p.owner = self.lastShot, owner
	table.insert(self.shots, p)
end

local function cast(self, b)
	local wand = b.wands[b.active]
	local plan = Wand.plan(wand)
	if #plan.shots == 0 then
		b.cooldown = 0.3
		return
	end
	if b.mana < plan.cost then
		b.cooldown = 0.1
		return
	end -- keep holding: it fires once mana is back
	b.mana -= plan.cost
	wand.pointer = plan.next
	b.cooldown = if plan.ended then Config.RELOAD else Tower.castDelay(Config.CAST_DELAY, b.charge)
	local rx, rz = -b.dz, b.dx -- the player's right-hand side
	local flat = math.sqrt(rx * rx + rz * rz)
	if flat > 0.001 then
		rx, rz = rx / flat, rz / flat
	else
		rx, rz = 1, 0
	end
	for i, shot in plan.shots do
		local turn = (i - (#plan.shots + 1) / 2) * SPREAD
		local c, s = math.cos(turn), math.sin(turn)
		addShot(
			self,
			Projectiles.new(shot, true, b.x, b.y + EYE, b.z, b.dx * c + rx * s, b.dy * c, b.dz * c + rz * s),
			b.id
		)
	end
	emit(self, { type = "cast", id = b.id, x = b.x, y = b.y + EYE, z = b.z })
end

-- The nearest player who is up. An enemy that has started its warning finishes
-- on the player it warned, or gives up the attack if that player is gone.
local function target(self, e)
	if e.wind > 0 then
		local b = self.players[e.target]
		if b and isUp(b) then
			return b
		end
		e.wind = 0
	end
	local best, bestD = nil, math.huge
	for _, b in self.order do
		if isUp(b) then
			local d = (b.x - e.x) ^ 2 + (b.y - e.y) ^ 2 + (b.z - e.z) ^ 2
			if d < bestD then
				best, bestD = b, d
			end
		end
	end
	e.target = if best then best.id else nil
	return best
end

-- What an enemy walks at. On a grand floor with something in the way, that is a
-- point far along the path, too far off to attack, until the player is in reach.
local function lead(self, e, prey)
	local paths = self.paths
	if not paths or e.wind > 0 then
		return prey
	end
	local flat = math.sqrt((prey.x - e.x) ^ 2 + (prey.z - e.z) ^ 2)
	if flat < e.r + 5 and math.abs(prey.y - e.y) < e.h then
		return prey
	end
	if e.def.shoot and flat < 34 and self.sim:clearLine(e.x, e.y + 3, e.z, prey.x, prey.y + 3, prey.z) then
		return prey
	end
	if paths:straight(e, prey, e.r) then
		return prey
	end
	local dx, dz = paths:toward(e, prey.id)
	if not dx then
		return prey
	end
	return { x = e.x + dx * FAR, y = e.y, z = e.z + dz * FAR }
end

local function impact(self, p, x, y, z, hitBody)
	local before, count = {}, #self.shots
	for _, b in self.order do
		before[b] = b.hp
	end
	Combat.impact(p, self.sim, self.bodies, x, y, z, hitBody, self.shots)
	for i = count + 1, #self.shots do -- spells dropped by a Trigger belong to the same player
		self.lastShot += 1
		self.shots[i].id, self.shots[i].owner = self.lastShot, p.owner
	end
	for _, b in self.order do
		if p.fromPlayer and b.id ~= p.owner and b.hp < before[b] then
			b.cause = b.cause:gsub("your own", "a teammate's")
		end
	end
	emit(self, { type = "hit", card = p.shot.card, grow = p.shot.grow, x = x, y = y, z = z })
end

-- Who is close enough to revive the player they are holding the key for.
local function rescues(self)
	local map = {}
	for id, b in self.players do
		local t = if b.reviving ~= nil then self.players[b.reviving] else nil
		if
			t
			and t ~= b
			and isUp(b)
			and t.state == "down"
			and (t.x - b.x) ^ 2 + (t.y - b.y) ^ 2 + (t.z - b.z) ^ 2 <= Config.PHOENIX.REVIVE_REACH ^ 2
		then
			map[id] = b.reviving
		end
	end
	return map
end

local function stepPhoenix(self, dt: number, reviving)
	local down = {}
	for _, b in self.order do
		if b.state == "down" then
			table.insert(down, b)
		end
	end
	local revived = Phoenix.step(self.players, reviving, dt)
	for _, b in down do
		if b.state == "up" then
			emit(self, { type = "revive", id = b.id, by = revived[b] })
		elseif b.state == "out" then
			emit(self, { type = "out", id = b.id })
		end
	end
end

-- Moves the fight on and returns what happened, for sounds and effects:
--   cast  { id, x, y, z }            a player cast
--   hit   { card, grow, x, y, z }    a spell landed
--   smash { x, y, z }                a Brute broke through something
--   kill  { enemy, kind, x, y, z }   an enemy died
--   down  { id, cause }              a player ran out of health
--   revive { id, by }                a teammate got them back up
--   out   { id }                     nobody did in time
--   clear {}                         the last enemy died
--   wipe  {}                         nobody is left standing, so the fight is over
function World:step(dt: number)
	self.events = {}
	if #self.order == 0 or self.wiped then
		return self.events
	end
	dt = math.min(dt, 0.1)
	local sim = self.sim

	local reviving = rescues(self)
	for id, b in self.players do
		if reviving[id] ~= nil then
			b.held, b.tapped = false, false
		end -- it takes both hands
	end
	stepPhoenix(self, dt, reviving)
	for _, b in self.order do
		if isUp(b) then
			b.cooldown -= dt
			b.mana = math.min(Config.MANA, b.mana + Config.MANA_REGEN * dt)
			if (b.held or b.tapped) and b.cooldown <= 0 then
				cast(self, b)
			end
		end
		b.tapped = false
	end

	local function enemyShoot(e, dx, dy, dz, speed)
		addShot(
			self,
			Projectiles.new(
				{ card = "Acid", dmg = 8, bounce = 0, grow = -1 },
				false,
				e.x,
				e.y + 3.2,
				e.z,
				dx,
				dy,
				dz,
				speed
			),
			nil
		)
	end
	if self.paths then
		local chased = {}
		for _, e in self.enemies do
			local b = if e.hp > 0 and e.target then self.players[e.target] else nil
			if b then
				chased[b.id] = b
			end
		end
		self.paths:step(chased)
	end
	for _, e in self.enemies do
		local prey = if e.hp > 0 then target(self, e) else nil
		if prey and Enemies.step(e, sim, lead(self, e, prey), self.enemies, dt, enemyShoot) == "smash" then
			emit(self, { type = "smash", x = e.x, y = e.y, z = e.z })
		end
	end
	Projectiles.step(self.shots, sim, self.bodies, dt, function(p, x, y, z, hitBody)
		impact(self, p, x, y, z, hitBody)
	end)

	self.tick += dt
	if self.tick >= TICK then
		self.tick = math.min(self.tick - TICK, TICK) -- never try to catch up on a slow server
		sim:step()
		for _, b in self.bodies do
			if b.hp > 0 then
				Status.update(b, sim, TICK)
			end
		end
	end

	local left, up = 0, 0
	for _, e in self.enemies do
		if e.hp > 0 then
			left += 1
		elseif not e.gone then
			e.gone = true
			emit(self, { type = "kill", enemy = e.id, kind = e.kind, x = e.x, y = e.y, z = e.z })
			if e.kind == "Spitter" then
				sim:blob(e.x, e.y + 1, e.z, 1.4, Sim.ACID)
			end -- it was full of acid
		end
	end
	for _, b in self.order do
		if b.hp <= 0 and b.state == "up" then
			b.state = "down"
			emit(self, { type = "down", id = b.id, cause = b.cause })
		end
		if isUp(b) then
			up += 1
		end
	end
	if up == 0 then
		self.wiped = true
		stepPhoenix(self, 0, {}) -- with nobody standing, there is no rescue to wait for
		emit(self, { type = "wipe" })
	elseif left == 0 and not self.cleared then
		self.cleared = true
		for _, b in self.order do
			if isUp(b) then
				b.hp = math.min(b.maxHp, b.hp + CLEAR_HEAL)
			end
		end
		emit(self, { type = "clear" })
	end
	return self.events
end

return World
