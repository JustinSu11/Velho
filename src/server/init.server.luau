--!nonstrict
-- Runs the climb for everyone in this server: one shared tower and fight, personal
-- loot and checkpoints, and one door that everyone walks to when ready. Players' devices only send where they aim and what
-- they pick, and draw what comes back.
-- The messages it sends and receives are listed in Remotes/Net.
local DataStoreService = game:GetService("DataStoreService")
local HttpService = game:GetService("HttpService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Shared = ReplicatedStorage:WaitForChild("Game")
local Config = require(Shared:WaitForChild("Config"))
local Phoenix = require(Shared:WaitForChild("Phoenix"))
local Sim = require(Shared:WaitForChild("Sim"))
local Snap = require(Shared:WaitForChild("Snap"))
local Status = require(Shared:WaitForChild("Status"))
local Sync = require(Shared:WaitForChild("Sync"))
local Tower = require(Shared:WaitForChild("Tower"))
local Wand = require(Shared:WaitForChild("Wand"))
local World = require(Shared:WaitForChild("World"))
local Save = require(script:WaitForChild("Save"))
local Net = require(script:WaitForChild("Remotes"):WaitForChild("Net"))
local NET = Config.NET
local toRoom, toSnap = Net.toRoom, Net.toSnap
local X, Z = Config.ROOM_X, Config.ROOM_Z
local DOOR_X = 1 + X / 2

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

-- ---------- state ----------
-- loaded: player -> what they keep (see Save) for everyone whose save is open here,
-- also while they wait for a place.
-- people: the same table for those in the climb, which also says where they are now (aim, clicks, arrived, choices, menu, ...).
--   late      joined after this set of five floors began, so its boss earns no checkpoint
--   deciding  hasn't answered "Keep climbing or return" yet
--   earned    was in this floor's fight when it was cleared, so its loot is theirs
--   home      chose to return, and hasn't pressed "Climb again" yet
local loaded, people = {}, {}
local run: any = nil -- the climb everyone here shares, or nil while nobody plays
local roomId, seq = 0, 0
local sinceSnap, sinceCells, stepMs, packMs, statsAt = 0, 0, 0, 0, 0

local function tell(...)
	for player in people do
		toRoom:FireClient(player, ...)
	end
end

local function bodyOf(player: Player)
	return run.world.players[player.UserId]
end

local function newPerson(data: Save.Data)
	local p = table.clone(data) :: any
	p.arrived = false
	p.wands = data.wands
		and { Wand.new(#data.wands[1].cards, data.wands[1].cards), Wand.new(#data.wands[2].cards, data.wands[2].cards) }
	return p
end

-- The part of a person that gets saved.
local function toSave(p): Save.Data
	local wands, bag = nil, table.clone(p.bag)
	if p.wands then
		wands = {}
		for i, w in p.wands do
			wands[i] = { cards = table.clone(w.cards) }
		end
	end
	if p.choices then
		table.insert(bag, p.choices[1])
	end -- not picked yet, so leaving now keeps the first
	return {
		version = Config.SAVE.VERSION,
		checkpoint = p.checkpoint,
		materials = p.materials,
		gold = p.gold,
		wands = wands,
		bag = bag,
		best = p.best,
		gear = p.gear,
		worn = p.worn,
	}
end

-- What a new body starts with after a fall or a return: wands, cards and
-- checkpoints stay, Arcane Charge goes.
local function freshBody(p)
	local kept = Phoenix.fracture({ checkpoint = p.checkpoint, wands = p.wands, cards = p.bag, loot = p.materials })
	p.bag, p.materials = kept.cards, kept.loot
	local b = World.newPlayer(kept.wands)
	b.charge = kept.charge
	return b
end

-- Nobody skips floors they haven't unlocked, or comes back after falling until
-- the next set of five.
local function mayClimb(player: Player, p): boolean
	return not p.home and not run.fallen[player.UserId] and p.checkpoint >= run.tower.checkpoint
end

local function sitOut(b)
	b.state, b.hp, b.downLeft, b.reviveBy, b.reviveSeconds = "out", 0, nil, nil, 0
	return b
end

local function count(state: string): number
	local n = 0
	for _, b in run.world.order do
		if b.state == state then
			n += 1
		end
	end
	return n
end

-- Someone waiting to be revived, if anyone is.
local function whoIsDown(): number?
	for _, b in run.world.order do
		if b.state == "down" then
			return b.id
		end
	end
	return nil
end

local function roomInfo(player: Player)
	local world, kinds, elites = run.world, {}, {}
	for i, e in world.enemies do
		kinds[i] = if e.hp > 0 then e.kind else false
		elites[i] = e.elite
	end
	local b, p = world.players[player.UserId], people[player]
	return {
		id = roomId,
		name = world.name,
		floor = world.depth,
		seed = run.seed,
		enemies = kinds,
		elites = elites,
		x = b.x,
		z = b.z,
		wands = b.wands,
		bag = p.bag,
		late = p.late,
		home = p.home,
		watching = b.state == "out",
	}
end

local function enterFloor()
	local old, room = run.world, run.tower:next()
	local world = World.new(room.kind, room.floor)
	if room.depth == 1 then
		run.fallen = {}
	end
	roomId += 1
	run.world, run.result, run.door, run.atDoor, run.doorAt, run.clearedAt = world, nil, nil, "", nil, nil
	run.loadBy, run.openedAt = os.clock() + NET.LOAD_SECONDS, os.clock()
	for player, p in people do
		if p.choices then
			table.insert(p.bag, p.choices[1])
		end -- never picked, so keep the first
		p.arrived, p.choices, p.menu, p.deciding, p.earned = false, nil, false, false, false
		local b = old and old.players[player.UserId]
		if not mayClimb(player, p) then
			b = sitOut(b or freshBody(p))
		elseif not b or b.state ~= "up" or b.hp <= 0 then
			b, p.late = freshBody(p), room.depth > 1
		elseif room.depth == 1 then
			p.late = false
		end
		p.wands = world:addPlayer(player.UserId, b).wands
	end
	local data
	data, run.seen = Sync.full(world.sim)
	for player in people do
		toRoom:FireClient(player, "room", roomInfo(player), data)
	end
end

-- The group starts above the lowest checkpoint here, so nobody skips a floor.
local function firstFloor(): number
	local lowest = math.huge
	for _, p in people do
		lowest = math.min(lowest, p.checkpoint)
	end
	return lowest + 1
end

local function startRun()
	run = { seed = math.random(1, 999999), fallen = {} }
	math.randomseed(run.seed)
	run.tower = Tower.new(firstFloor() - 1)
	for _, p in people do
		p.home = false
	end
	enterFloor()
end

local function finish(returned: boolean)
	run.over = { returned = returned, floor = run.world.depth }
	for player, p in people do
		toRoom:FireClient(player, "over", returned or p.home == true, run.over.floor, firstFloor())
	end
end

-- ---------- saves ----------
local WHY = {
	busy = "Your last game is still saving. Nothing is lost. Please join again in a few minutes.",
	offline = "Roblox couldn't load your progress. Nothing is lost. Please join again in a few minutes.",
	newer = "This server is older than your save. Nothing is lost. Please join again.",
	damaged = "Your save couldn't be read, so we left it untouched. Please tell the makers of Velho.",
}
local isStudio = RunService:IsStudio()
local saves: Save.Save? = nil -- nil only in a Studio place without data stores
do
	local ok, store = pcall(function()
		return DataStoreService:GetDataStore(Config.SAVE.STORE .. (if isStudio then "Studio" else ""))
	end)
	if ok then
		saves = Save.new(store :: any, function()
			return HttpService:GenerateGUID(false)
		end, isStudio)
	else
		warn("Nothing will be saved:", store)
	end
end

-- Opens a player's save. Without it they can't play, or they'd start over and
-- lose what they do now. Only Studio goes on without saving.
local opening = {}
local function openSave(player: Player): boolean
	if loaded[player] then
		return true
	elseif opening[player] then
		return false
	end
	opening[player] = true
	local session, data, problem
	if saves then
		session, data, problem = saves:load(player.UserId)
	end
	opening[player] = nil
	if player.Parent ~= Players then -- left while it loaded
		if saves and session then
			saves:close(session)
		end
		return false
	end
	if not data then
		if not isStudio then
			player:Kick(WHY[problem or "offline"])
			return false
		end
		warn("Playing without saving:", problem or "no data store")
	end
	local p = newPerson(data or Save.fresh())
	p.session = session
	if session then
		session.read = function()
			return toSave(p)
		end
	end
	loaded[player] = p
	return true
end

local function closeSave(player: Player)
	local p = loaded[player]
	loaded[player] = nil
	if p and p.session and saves then
		task.spawn(function()
			saves:close(p.session)
		end)
	end
end

if saves then
	local all = saves
	task.spawn(function()
		while true do
			task.wait(Config.SAVE.AUTOSAVE_SECONDS)
			all:saveAll()
		end
	end)
	game:BindToClose(function()
		all:closeAll()
	end)
end

-- ---------- joining and leaving ----------
local function join(player: Player)
	local p = loaded[player]
	if not p or people[player] or player.Parent ~= Players then
		return
	end
	local here = 0
	for _ in people do
		here += 1
	end
	if here >= World.MAX_PLAYERS then
		toRoom:FireClient(player, "full")
		return
	end
	if not run then
		people[player] = p
		startRun()
		return
	end
	-- Bring the others up to date first, or they would miss these changes.
	local changed = Sync.changes(run.world.sim, run.seen)
	if changed then
		tell("cells", changed)
	end
	people[player] = p
	p.late = run.tower.room.depth > 1 or run.world.cleared
	local b = freshBody(p)
	if not mayClimb(player, p) or run.over then
		sitOut(b)
	end
	p.wands = run.world:addPlayer(player.UserId, b).wands
	toRoom:FireClient(player, "room", roomInfo(player), (Sync.full(run.world.sim)))
	if run.door then
		toRoom:FireClient(player, "door", run.door)
	end
	if run.over then
		toRoom:FireClient(player, "over", run.over.returned, run.over.floor, firstFloor())
	end
end

Players.PlayerRemoving:Connect(function(player)
	closeSave(player)
	if not people[player] then
		return
	end
	people[player] = nil
	run.world:removePlayer(player.UserId)
	if not next(people) then
		run = nil
	end
	for _, other in Players:GetPlayers() do -- someone may be waiting for a place
		if other ~= player and not people[other] then
			join(other)
		end
	end
end)

-- ---------- after a fight ----------
-- The moment the last enemy falls: stop the clock, note who earned the loot and save checkpoints.
local function floorCleared()
	local climb = run
	run.clearedAt, run.saving = os.clock(), 0
	run.climbers = count("up") + count("down")
	run.result = run.tower:clear(run.world.players)
	for player, p in people do
		p.earned = bodyOf(player).state ~= "out"
		if run.tower.room.boss and p.earned and not p.late then
			p.checkpoint = math.max(p.checkpoint, run.result.floor)
			if saves and p.session then
				climb.saving += 1
				task.spawn(function()
					saves:save(p.session)
					climb.saving -= 1
				end)
			end
		end
	end
end

-- Once everyone who was down is back up or out, everyone still standing
-- who was in the fight gets their own loot.
local function giveLoot()
	local room, result = run.tower.room, run.result
	for player, p in people do
		local b = bodyOf(player)
		if b.state ~= "up" or not p.earned then
			continue
		end
		p.menu = true
		p.deciding = room.boss and p.checkpoint >= result.floor
		p.materials += result.bonus
		local reward = Config.TOWER.REWARDS[room.depth]
		if reward == "Slot" and #b.wands[1].cards < Config.TOWER.MAX_SLOTS then
			table.insert(b.wands[1].cards, false)
		elseif reward == "Heal" then
			b.hp = math.min(b.maxHp, b.hp + 50)
		else
			local pool = table.clone(Wand.Order)
			p.choices = {}
			for i = 1, 3 do
				p.choices[i] = table.remove(pool, math.random(#pool))
			end
		end
		-- Times only compare on the same floor and layout with as many climbers.
		local key = room.floor .. " " .. room.kind .. " " .. run.climbers
		local best = p.best[key]
		p.best[key] = math.min(best or math.huge, result.seconds)
		toRoom:FireClient(player, "gear", b.wands, p.bag)
		toRoom:FireClient(player, "loot", {
			floor = result.floor,
			seconds = result.seconds,
			bonus = result.bonus,
			best = best,
			choices = p.choices,
			checkpoint = if p.deciding then result.floor else nil,
		})
	end
	local after = run.tower:next()
	run.door = { floor = after.floor, kind = after.kind, reward = Config.TOWER.REWARDS[after.depth] }
	tell("door", run.door)
end

-- The ready check: the group leaves once everyone standing is at the door, or once
-- the first one there has waited long enough. Nobody leaves while someone is down.
local function checkDoor()
	local here, needed, climbing = 0, 0, false
	for player, p in people do
		local b = bodyOf(player)
		if b.state == "down" then
			return
		end
		if b.state == "up" then
			needed += 1
			if p.arrived and not p.menu and b.z > Z - 2.5 and b.y < 6 and math.abs(b.x - DOOR_X) < 3.5 then
				here += 1
			end
		end
		if mayClimb(player, p) then
			climbing = true
		end
	end
	if here == 0 then
		run.doorAt = nil
	else
		run.doorAt = run.doorAt or os.clock()
	end
	if here > 0 and (here == needed or os.clock() - run.doorAt > NET.DOOR_SECONDS) then
		if climbing then
			enterFloor()
		else
			finish(true)
		end -- only latecomers left, who must start lower
		return
	end
	local now = here .. " " .. needed
	if now ~= run.atDoor then
		run.atDoor = now
		tell("atDoor", here, needed)
	end
end

-- ---------- what players send ----------
-- New wands must hold exactly the cards the player already owns.
local function sameCards(b, bag, wands: any, newBag: any): boolean
	if type(wands) ~= "table" or type(newBag) ~= "table" or #newBag > #bag + 100 then
		return false
	end
	local left = {}
	local function tally(list, by: number)
		for i = 1, #list do
			local id = list[i] or "" -- an empty slot is fine anywhere
			left[id] = (left[id] or 0) + by
		end
	end
	tally(bag, 1)
	tally(newBag, -1)
	for i, w in b.wands do
		if type(wands[i]) ~= "table" or #wands[i] ~= #w.cards then
			return false
		end
		tally(w.cards, 1)
		tally(wands[i], -1)
	end
	for id, n in left do
		if id ~= "" and n ~= 0 then
			return false
		end
	end
	return true
end

local function setGear(player: Player, p, wands: any, newBag: any)
	local b = run.world.players[player.UserId]
	-- The next room can start while someone is still editing, so allow a moment for that.
	if (run.world.cleared or os.clock() - run.openedAt < 2) and sameCards(b, p.bag, wands, newBag) then
		for i, w in b.wands do
			for k = 1, #w.cards do
				w.cards[k] = wands[i][k] or false
			end
			w.pointer = 1
		end
		p.bag = {}
		for i = 1, #newBag do
			if newBag[i] then
				table.insert(p.bag, newBag[i])
			end
		end
	else
		toRoom:FireClient(player, "gear", b.wands, p.bag)
	end
end

function Net.onAct(player: Player, what: string, a: any, b: any)
	if what == "hello" then
		if openSave(player) then
			join(player)
		end
		return
	end
	local p = people[player]
	if not p or not run then
		return
	end
	local world = run.world
	if what == "pick" then
		local id = p.choices and p.choices[a]
		if id then
			table.insert(p.bag, id)
			p.choices = nil
		end
	elseif what == "edit" then
		-- A menu stops the room, and with it the time left to revive someone.
		local down = whoIsDown()
		if run.door and not down and world.players[player.UserId].state == "up" then
			p.menu = true
		else
			toRoom:FireClient(player, "noEdit", down)
		end
	elseif what == "gear" then
		if not p.choices then
			p.menu = p.deciding
			setGear(player, p, a, b)
		end
	elseif what == "climb" then
		if not p.deciding then
			return
		end
		p.deciding, p.menu = false, false
		if a == true then
			return
		end
		p.home = true
		sitOut(world.players[player.UserId])
		if count("up") == 0 then
			finish(true)
		else
			toRoom:FireClient(player, "home", p.checkpoint + 1)
		end
	elseif what == "again" then
		if run.over then
			startRun()
		else
			p.home = false
		end -- the others are still climbing, so join on the next floor
	elseif what == "stress" then -- worst case on purpose: dump liquids from the ceiling, then light them
		if #world.order > 1 and not RunService:IsStudio() then
			return
		end -- not onto strangers
		local sim = world.sim
		sim:blob(14, 13, 24, 5, Sim.OIL)
		sim:blob(36, 13, 24, 5, Sim.WATER)
		sim:blob(25, 13, 34, 4, Sim.ACID)
		task.delay(1.5, function()
			sim:ignite(14, 2, 24, 4)
		end)
	end
end

function Net.onAim(player: Player, room: number, aim: any)
	local p = people[player]
	if p and room == roomId then
		p.aim = aim
	end
end

-- Positions come from the character the server sees, not from messages.
local function readPlayer(player: Player, p)
	local c = player.Character
	local hum = c and c:FindFirstChildOfClass("Humanoid") :: Humanoid?
	local root = c and c:FindFirstChild("HumanoidRootPart") :: BasePart?
	local aim = p.aim
	if not hum or not root or not aim or aim.room ~= roomId then
		return
	end
	local b = run.world.players[player.UserId]
	if hum.Health <= 0 then -- reset their character
		if p.arrived then
			Status.hurt(b, b.hp, "Gave up")
		end
		return
	end
	-- Ignore the old spot until the character has reached the new room's entrance.
	if not p.arrived and math.abs(root.Position.X - b.x) + math.abs(root.Position.Z - b.z) > 6 then
		return
	end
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
			if slot <= 6 then
				fires[slot] = { i % sim.SZ, i // sim.SY, i // sim.SZ % sim.Z }
			end
		end
	end
	return fires
end

local function step(dt: number)
	local world, now = run.world, os.clock()
	local loading, menu = false, false
	for player, p in people do
		readPlayer(player, p)
		if not p.arrived then
			loading = true
		end
		if p.menu then
			menu = true
		end
	end
	-- Nothing moves while the room loads, someone picks a reward, or the run is over.
	if run.over or menu or (loading and now < run.loadBy) then
		return
	end
	local t0 = os.clock()
	local events = world:step(dt)
	stepMs = math.max(stepMs, (os.clock() - t0) * 1000)
	if not run.result then
		run.tower:step(dt)
	end -- walking to the door is free
	if #events == 0 then
		return
	end
	tell("events", events)
	for _, e in events do
		if e.type == "wipe" then
			finish(false)
		elseif e.type == "clear" then
			floorCleared()
		elseif e.type == "out" then
			run.fallen[e.id] = true
		end
	end
end

RunService.Heartbeat:Connect(function(dt)
	if not run then
		return
	end
	step(dt)
	if run.clearedAt and not run.over then
		local since = os.clock() - run.clearedAt
		if run.door then
			checkDoor()
		elseif
			since > 1.2
			and not whoIsDown()
			and (run.saving == 0 or since > Config.SAVE.CHECKPOINT_SECONDS) -- a checkpoint is stored before it's shown
		then
			giveLoot()
		end
	end
	sinceCells += dt
	if sinceCells >= 1 / NET.CELLS_HZ then
		sinceCells = 0
		local t0 = os.clock()
		local data = Sync.changes(run.world.sim, run.seen)
		packMs = math.max(packMs, (os.clock() - t0) * 1000)
		if data then
			tell("cells", data)
		end
	end
	sinceSnap += dt
	if sinceSnap >= 1 / NET.SNAPS_HZ then
		sinceSnap = 0
		seq += 1
		local data = Snap.pack(
			seq,
			roomId,
			run.world,
			burning(run.world.sim),
			stepMs,
			packMs,
			if run.result then run.result.seconds else run.tower.seconds
		)
		for player in people do
			toSnap:FireClient(player, data)
		end
		if os.clock() - statsAt > 1 then
			statsAt, stepMs, packMs = os.clock(), 0, 0
		end -- worst of the last second
	end
end)
