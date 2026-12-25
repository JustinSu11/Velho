-- Runs the climb for everyone in this server: one shared fight, personal rewards,
-- and one door to agree on. Players' devices only send where they aim and what
-- they pick, and draw what comes back.
--
-- Remotes, all in ReplicatedStorage.Net:
--   Room  (server to player, in order) first argument says what it is:
--     "room"   info, cells     a new room, see roomInfo below
--     "cells"  buffer          cells that changed (Sync)
--     "events" list            what World:step returned
--     "loot"   ids or nil      room cleared: spells to pick from, or a reward you already got
--     "gear"   wands, bag      the server's version of your wands
--     "doors"  list            { kind, reward } for each door
--     "atDoor" counts, needed  how many players stand at each door
--     "over"   won, seconds    the run has ended
--     "full"                   no place left, you join when someone leaves
--   Snap  (server to player, may get lost) where everyone is (Snap)
--   Aim   (player to server, may get lost) room, look direction, held, clicks, wand
--   Act   (player to server, in order) "hello", "pick" i, "edit", "gear" wands bag, "again", "stress"
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Shared = ReplicatedStorage:WaitForChild("Game")
local Config = require(Shared:WaitForChild("Config"))
local Rooms = require(Shared:WaitForChild("Rooms"))
local Sim = require(Shared:WaitForChild("Sim"))
local Snap = require(Shared:WaitForChild("Snap"))
local Status = require(Shared:WaitForChild("Status"))
local Sync = require(Shared:WaitForChild("Sync"))
local Wand = require(Shared:WaitForChild("Wand"))
local World = require(Shared:WaitForChild("World"))
local NET = Config.NET
local X, Z = Config.ROOM_X, Config.ROOM_Z
local EXIT_X = { 1 + X * 0.28, 1 + X * 0.72 }

-- ---------- ground and spawn point ----------
local ground = Instance.new("Part")
ground.Name = "Ground"
ground.Size = Vector3.new(X + 8, 1, Z + 8)
ground.Position = Vector3.new(1 + X / 2, 0.5, 1 + Z / 2)
ground.Anchored = true
ground.Color = Color3.fromRGB(70, 68, 80)
ground.Material = Enum.Material.Slate
ground.Parent = workspace

local spawnPoint = Instance.new("SpawnLocation")
spawnPoint.Size = Vector3.new(4, 0.2, 4)
spawnPoint.Position = Vector3.new(1 + X / 2, 1.1, 5)
spawnPoint.Anchored = true
spawnPoint.CanCollide = false
spawnPoint.Transparency = 1
spawnPoint.Duration = 0
spawnPoint.Parent = workspace

-- ---------- remotes ----------
local net = Instance.new("Folder")
net.Name = "Net"
local function remote(class: string, name: string): any
	local r = Instance.new(class)
	r.Name = name
	r.Parent = net
	return r
end
local toRoom, toSnap = remote("RemoteEvent", "Room"), remote("UnreliableRemoteEvent", "Snap")
local onAct, onAim = remote("RemoteEvent", "Act"), remote("UnreliableRemoteEvent", "Aim")
net.Parent = ReplicatedStorage

-- ---------- state ----------
local people = {} -- player -> { bag, aim, clicks, arrived, choices, menu }
local run: any = nil -- the climb everyone here shares, or nil while nobody plays
local roomId, seq = 0, 0
local sinceSnap, sinceCells, stepMs, packMs, statsAt = 0, 0, 0, 0, 0

local function tell(...)
	for player in people do toRoom:FireClient(player, ...) end
end

local function roomInfo(player: Player)
	local world, kinds = run.world, {}
	for i, e in world.enemies do kinds[i] = if e.hp > 0 then e.kind else false end
	local b = world.players[player.UserId]
	return {
		id = roomId, name = world.name, depth = world.depth, seed = run.seed, enemies = kinds,
		x = b.x, z = b.z, wands = b.wands, bag = people[player].bag,
	}
end

local function stand(b)
	if b.state ~= "up" or b.hp <= 0 then b.state, b.hp = "up", b.maxHp * NET.CLEAR_REVIVE end
end

local function enterRoom(kind: string, reward: string)
	local old = run.world
	local world = World.new(kind, if old then old.depth + 1 else 1)
	roomId += 1
	run.world, run.reward, run.doors, run.atDoor, run.doorAt = world, reward, nil, "", nil
	run.loadBy, run.openedAt = os.clock() + NET.LOAD_SECONDS, os.clock()
	for player, p in people do
		local b = old and old.players[player.UserId]
		if b then stand(b) end
		if p.choices then table.insert(p.bag, p.choices[1]) end -- never picked, so keep the first
		p.arrived, p.choices, p.menu = false, nil, false
		world:addPlayer(player.UserId, b)
	end
	local data
	data, run.seen = Sync.full(world.sim)
	for player in people do toRoom:FireClient(player, "room", roomInfo(player), data) end
end

local function startRun()
	run = { seed = math.random(1, 999999), startedAt = os.clock() }
	math.randomseed(run.seed)
	for _, p in people do p.bag, p.choices = {}, nil end
	enterRoom("Timber", "Spell")
end

-- ---------- joining and leaving ----------
local function join(player: Player)
	if people[player] or player.Parent ~= Players then return end
	local count = 0
	for _ in people do count += 1 end
	if count >= World.MAX_PLAYERS then toRoom:FireClient(player, "full"); return end
	if not run then
		people[player] = { bag = {} }
		startRun()
		return
	end
	-- Bring the others up to date first, or they would miss these changes.
	local changed = Sync.changes(run.world.sim, run.seen)
	if changed then tell("cells", changed) end
	people[player] = { bag = {}, arrived = false }
	run.world:addPlayer(player.UserId)
	toRoom:FireClient(player, "room", roomInfo(player), (Sync.full(run.world.sim)))
	if run.doors then toRoom:FireClient(player, "doors", run.doors) end
	if run.over then toRoom:FireClient(player, "over", run.over.won, run.over.seconds) end
end

Players.PlayerRemoving:Connect(function(player)
	if not people[player] then return end
	people[player] = nil
	run.world:removePlayer(player.UserId)
	if not next(people) then run = nil end
	for _, other in Players:GetPlayers() do -- someone may be waiting for a place
		if other ~= player and not people[other] then join(other) end
	end
end)

-- ---------- after a fight ----------
local function finish(won: boolean)
	run.over = { won = won, seconds = math.floor(os.clock() - run.startedAt) }
	tell("over", won, run.over.seconds)
end

local function giveLoot()
	if run.world.depth >= Config.ROOMS_PER_RUN then finish(true); return end
	for player, p in people do
		local b = run.world.players[player.UserId]
		stand(b)
		p.menu = true
		if run.reward == "Slot" then
			table.insert(b.wands[1].cards, false)
		elseif run.reward == "Heal" then
			b.hp = math.min(b.maxHp, b.hp + 50)
		else
			local pool = table.clone(Wand.Order)
			p.choices = {}
			for i = 1, 3 do p.choices[i] = table.remove(pool, math.random(#pool)) end
		end
		toRoom:FireClient(player, "gear", b.wands, p.bag)
		toRoom:FireClient(player, "loot", p.choices)
	end
	run.doors = {}
	if run.world.depth + 1 >= Config.ROOMS_PER_RUN then
		run.doors = { { kind = "Arena", reward = "Spell" }, { kind = "Arena", reward = "Spell" } }
	else
		local kinds, rewards = table.clone(Rooms.Choices), { "Spell", "Spell", "Slot", "Heal" }
		for i = 1, 2 do
			run.doors[i] = { kind = table.remove(kinds, math.random(#kinds)), reward = table.remove(rewards, math.random(#rewards)) }
		end
	end
	tell("doors", run.doors)
end

-- The group leaves together: once everyone standing is at the same door, or once
-- the first one there has waited long enough. Then the busiest door wins.
local function checkDoors()
	local counts, needed = { 0, 0 }, 0
	for player, p in people do
		local b = run.world.players[player.UserId]
		if b.state == "up" then
			needed += 1
			if p.arrived and not p.menu and b.z > Z - 2.5 and b.y < 6 then
				for i, x in EXIT_X do
					if math.abs(b.x - x) < 3.5 then counts[i] += 1 end
				end
			end
		end
	end
	if counts[1] + counts[2] == 0 then run.doorAt = nil else run.doorAt = run.doorAt or os.clock() end
	local best = if counts[2] > counts[1] then 2 else 1
	if counts[best] > 0 and (counts[best] == needed or os.clock() - run.doorAt > NET.DOOR_SECONDS) then
		local door = run.doors[best]
		enterRoom(door.kind, door.reward)
		return
	end
	local now = table.concat(counts, " ") .. " " .. needed
	if now ~= run.atDoor then
		run.atDoor = now
		tell("atDoor", counts, needed)
	end
end

-- ---------- what players send ----------
-- New wands must hold exactly the cards the player already owns.
local function sameCards(b, bag, wands: any, newBag: any): boolean
	if type(wands) ~= "table" or type(newBag) ~= "table" or #newBag > 200 then return false end
	local left = {}
	local function count(list, by: number)
		for i = 1, #list do
			local id = list[i] or "" -- an empty slot is fine anywhere
			left[id] = (left[id] or 0) + by
		end
	end
	count(bag, 1)
	count(newBag, -1)
	for i, w in b.wands do
		if type(wands[i]) ~= "table" or #wands[i] ~= #w.cards then return false end
		count(w.cards, 1)
		count(wands[i], -1)
	end
	for id, n in left do if id ~= "" and n ~= 0 then return false end end
	return true
end

local function setGear(player: Player, p, wands: any, newBag: any)
	local b = run.world.players[player.UserId]
	-- The next room can start while someone is still editing, so allow a moment for that.
	if (run.world.cleared or os.clock() - run.openedAt < 2) and sameCards(b, p.bag, wands, newBag) then
		for i, w in b.wands do
			for k = 1, #w.cards do w.cards[k] = wands[i][k] or false end
			w.pointer = 1
		end
		p.bag = {}
		for i = 1, #newBag do if newBag[i] then table.insert(p.bag, newBag[i]) end end
	else
		toRoom:FireClient(player, "gear", b.wands, p.bag)
	end
end

onAct.OnServerEvent:Connect(function(player: Player, what: any, a: any, b: any)
	if what == "hello" then join(player); return end
	local p = people[player]
	if not p or not run then return end
	local world = run.world
	if what == "pick" then
		local id = p.choices and p.choices[a]
		if id then
			table.insert(p.bag, id)
			p.choices = nil
		end
	elseif what == "edit" then
		if run.doors then p.menu = true end
	elseif what == "gear" then
		if not p.choices then
			p.menu = false
			setGear(player, p, a, b)
		end
	elseif what == "again" then
		if run.over then startRun() end
	elseif what == "stress" then -- worst case on purpose: dump liquids from the ceiling, then light them
		if #world.order > 1 and not RunService:IsStudio() then return end -- not onto strangers
		local sim = world.sim
		sim:blob(14, 13, 24, 5, Sim.OIL)
		sim:blob(36, 13, 24, 5, Sim.WATER)
		sim:blob(25, 13, 34, 4, Sim.ACID)
		task.delay(1.5, function() sim:ignite(14, 2, 24, 4) end)
	end
end)

onAim.OnServerEvent:Connect(function(player: Player, room: any, look: any, held: any, clicks: any, active: any)
	local p = people[player]
	if not p or room ~= roomId or typeof(look) ~= "Vector3" or type(clicks) ~= "number" then return end
	p.aim = { dx = look.X, dy = look.Y, dz = look.Z, active = active, held = held == true, clicks = clicks, room = room }
end)

-- Positions come from the character the server sees, not from messages.
local function readPlayer(player: Player, p)
	local c = player.Character
	local hum = c and c:FindFirstChildOfClass("Humanoid") :: Humanoid?
	local root = c and c:FindFirstChild("HumanoidRootPart") :: BasePart?
	local aim = p.aim
	if not hum or not root or not aim or aim.room ~= roomId then return end
	local b = run.world.players[player.UserId]
	if hum.Health <= 0 then -- reset their character
		if p.arrived then Status.hurt(b, b.hp, "Gave up") end
		return
	end
	-- Ignore the old spot until the character has reached the new room's entrance.
	if not p.arrived and math.abs(root.Position.X - b.x) + math.abs(root.Position.Z - b.z) > 6 then return end
	p.arrived = true
	local legs = if hum.RigType == Enum.HumanoidRigType.R15 then hum.HipHeight + root.Size.Y / 2 else 3
	aim.x, aim.y, aim.z = root.Position.X, root.Position.Y - legs, root.Position.Z
	local held = aim.held
	aim.held = held or aim.clicks ~= (p.clicks or aim.clicks) -- a click whose message got lost still counts
	p.clicks = aim.clicks
	run.world:input(player.UserId, aim)
	aim.held = held
end

-- ---------- the loop ----------
local function burning(sim) -- a random handful of burning cells gets real flames and lights
	local fires, seen = {}, 0
	for _, i in sim.awake do
		if buffer.readu8(sim.grid, i) == Sim.FIRE then
			seen += 1
			local slot = if seen <= 6 then seen else math.random(seen)
			if slot <= 6 then fires[slot] = { i % sim.SZ, i // sim.SY, i // sim.SZ % sim.Z } end
		end
	end
	return fires
end

local function step(dt: number)
	local world, now = run.world, os.clock()
	local loading, menu = false, false
	for player, p in people do
		readPlayer(player, p)
		if not p.arrived then loading = true end
		if p.menu then menu = true end
	end
	-- Nothing moves while the room loads, someone picks a reward, or the run is over.
	if run.over or menu or (loading and now < run.loadBy) then return end
	local t0 = os.clock()
	local events = world:step(dt)
	stepMs = math.max(stepMs, (os.clock() - t0) * 1000)
	if #events == 0 then return end
	tell("events", events)
	for _, e in events do
		if e.type == "wipe" then
			finish(false)
		elseif e.type == "clear" then
			task.delay(1.2, function()
				if run and run.world == world and not run.over then giveLoot() end
			end)
		end
	end
end

RunService.Heartbeat:Connect(function(dt)
	if not run then return end
	step(dt)
	if run.doors and not run.over then checkDoors() end
	sinceCells += dt
	if sinceCells >= 1 / NET.CELLS_HZ then
		sinceCells = 0
		local t0 = os.clock()
		local data = Sync.changes(run.world.sim, run.seen)
		packMs = math.max(packMs, (os.clock() - t0) * 1000)
		if data then tell("cells", data) end
	end
	sinceSnap += dt
	if sinceSnap >= 1 / NET.SNAPS_HZ then
		sinceSnap = 0
		seq += 1
		local data = Snap.pack(seq, roomId, run.world, burning(run.world.sim), stepMs, packMs)
		for player in people do toSnap:FireClient(player, data) end
		if os.clock() - statsAt > 1 then statsAt, stepMs, packMs = os.clock(), 0, 0 end -- worst of the last second
	end
end)
