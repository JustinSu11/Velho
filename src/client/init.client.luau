--!nonstrict
-- What one player sees and presses. The server runs the fight and the climb
-- (src/server) and this draws whatever it sends, so solo and co-op are the same game.
local ContextActionService = game:GetService("ContextActionService")
local Lighting = game:GetService("Lighting")
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local StarterGui = game:GetService("StarterGui")
local UserInputService = game:GetService("UserInputService")

local Shared = game:GetService("ReplicatedStorage"):WaitForChild("Game")
local Config = require(Shared:WaitForChild("Config"))
local Rooms = require(Shared:WaitForChild("Rooms"))
local Sim = require(Shared:WaitForChild("Sim"))
local Snap = require(Shared:WaitForChild("Snap"))
local Sync = require(Shared:WaitForChild("Sync"))
local Wand = require(Shared:WaitForChild("Wand"))
local Creatures = require(script:WaitForChild("Creatures"))
local Fx = require(script:WaitForChild("Fx"))
local Hud = require(script:WaitForChild("Hud"))
local Voxels = require(script:WaitForChild("Voxels"))

local player = Players.LocalPlayer
local X, Y, Z = Config.ROOM_X, Config.ROOM_Y, Config.ROOM_Z

local net = game:GetService("ReplicatedStorage"):WaitForChild("Net")
local fromRoom, fromSnap = net:WaitForChild("Room") :: RemoteEvent, net:WaitForChild("Snap") :: UnreliableRemoteEvent
local act, aim = net:WaitForChild("Act") :: RemoteEvent, net:WaitForChild("Aim") :: UnreliableRemoteEvent

-- ---------- room shell (walls, doors, lamps) ----------
local shell = Instance.new("Folder")
shell.Name = "Room"
shell.Parent = workspace
local function part(size: Vector3, pos: Vector3, color: Color3, material: Enum.Material): Part
	local p = Instance.new("Part")
	p.Size, p.Position, p.Color, p.Material = size, pos, color, material
	p.Anchored, p.CanTouch, p.CanQuery, p.CastShadow = true, false, false, false
	p.TopSurface, p.BottomSurface = Enum.SurfaceType.Smooth, Enum.SurfaceType.Smooth
	p.Parent = shell
	return p
end
local WALL = Color3.fromRGB(74, 70, 88)
local midX, midY, midZ = 1 + X / 2, 1 + Y / 2, 1 + Z / 2
part(Vector3.new(X + 4, Y + 2, 2), Vector3.new(midX, midY, 0), WALL, Enum.Material.Brick)
part(Vector3.new(X + 4, Y + 2, 2), Vector3.new(midX, midY, Z + 2), WALL, Enum.Material.Brick)
part(Vector3.new(2, Y + 2, Z + 4), Vector3.new(0, midY, midZ), WALL, Enum.Material.Brick)
part(Vector3.new(2, Y + 2, Z + 4), Vector3.new(X + 2, midY, midZ), WALL, Enum.Material.Brick)
part(Vector3.new(X + 4, 1, Z + 4), Vector3.new(midX, Y + 1.5, midZ), Color3.fromRGB(46, 44, 56), Enum.Material.Slate)
for _, z in { 10, 25, 40 } do
	for _, x in { 1.2, X + 0.8 } do
		local lamp =
			part(Vector3.new(0.4, 1.6, 1), Vector3.new(x, 11, z), Color3.fromRGB(255, 200, 130), Enum.Material.Neon)
		local light = Instance.new("PointLight")
		light.Color, light.Range, light.Brightness = Color3.fromRGB(255, 205, 150), 34, 1.3
		light.Parent = lamp
	end
end
part(Vector3.new(8, 10, 0.6), Vector3.new(midX, 6, Z + 0.9), Color3.fromRGB(40, 38, 48), Enum.Material.Metal)
local slab = part(
	Vector3.new(6, 8, 0.4),
	Vector3.new(midX, 5, Z + 0.5),
	Color3.fromRGB(120, 50, 50),
	Enum.Material.SmoothPlastic
)
local sign = Instance.new("BillboardGui")
sign.Size, sign.StudsOffsetWorldSpace, sign.AlwaysOnTop, sign.Enabled =
	UDim2.fromOffset(280, 92), Vector3.new(0, 6, -0.5), false, false
sign.Parent = slab
local label = Instance.new("TextLabel")
label.Size, label.BackgroundColor3, label.BackgroundTransparency =
	UDim2.fromScale(1, 1), Color3.fromRGB(16, 14, 22), 0.25
label.Font, label.TextSize, label.TextColor3, label.TextWrapped =
	Enum.Font.GothamBold, 17, Color3.fromRGB(240, 236, 228), true
label.Parent = sign
local door = { slab = slab, sign = sign, label = label }

-- ---------- state ----------
-- mode: "wait" while a room loads, "play", or "panel" while a menu is open.
local voxels = Voxels.new(shell)
local S = {
	mode = "wait",
	active = 1,
	hover = 1,
	held = false,
	clicks = 0,
	roomId = 0,
	seq = 0,
	snapAt = 0,
	sinceAim = 0,
	body = {
		hp = Config.PLAYER_HP,
		maxHp = Config.PLAYER_HP,
		mana = Config.MANA,
		oil = 0,
		wet = 0,
		burn = 0,
		inAcid = false,
		up = true,
		out = false,
		charge = 0,
	},
	mates = {},
	fires = {},
	marks = {},
	seconds = 0,
	cause = "",
} :: any
local enemies, shots, mateViews = {}, {}, {} -- by the server's ids
local perf = { frame = 1 / 60, worst = 0, step = 0, pack = 0, draw = 0, bytes = 0, shown = false, at = 0 }

local function character(): (Model?, Humanoid?, BasePart?)
	local c = player.Character
	if not c then
		return nil, nil, nil
	end
	return c, c:FindFirstChildOfClass("Humanoid"), c:FindFirstChild("HumanoidRootPart") :: BasePart?
end

-- Stand in the room's entrance. The server waits to see the character there.
local function goToStart()
	local c = character()
	if c and S.start then
		c:PivotTo(CFrame.new(S.start) * CFrame.Angles(0, math.pi, 0))
	end
	-- Turning the body doesn't turn a first-person camera, so point it into the room too.
	local cam = workspace.CurrentCamera :: Camera
	cam.CFrame = CFrame.new(cam.CFrame.Position) * CFrame.Angles(0, math.pi, 0)
end

local function clearViews()
	for _, e in enemies do
		Creatures.remove(e.view)
	end
	for _, s in shots do
		s.part:Destroy()
	end
	enemies, shots, S.fires, S.marks = {}, {}, {}, {}
end

local function sendGear()
	local cards = {}
	for i, w in S.wands do
		cards[i] = w.cards
	end
	act:FireServer("gear", cards, S.bag)
end

-- ---------- after a fight ----------
local REWARD_TEXT = { Spell = "Reward: new spell", Slot = "Reward: +1 wand slot", Heal = "Reward: +50 health" }
local function tutorial()
	local keys = Hud.controls()
	local cast = if keys.touch then "Hold Cast to fire" else keys.cast .. " to cast"
	return cast .. "  ·  Hold " .. keys.hover .. " to hover\nShoot the barrels. Oil burns everyone."
end

local function nameOf(id: number): string
	local mate = Players:GetPlayerByUserId(id)
	return if mate and mate.DisplayName ~= "" then mate.DisplayName else "Your teammate"
end

local function drawDoor()
	local d, next = door, S.door
	d.sign.Enabled = next ~= nil
	if next then
		local def = Rooms.Types[next.kind]
		d.slab.Color, d.slab.Material = Color3.fromRGB(40, 190, 50), Enum.Material.Neon
		d.label.Text = "Floor "
			.. next.floor
			.. ": "
			.. def.name
			.. " ("
			.. def.hint
			.. ")\n"
			.. REWARD_TEXT[next.reward]
			.. (if S.needed and S.needed > 1 then "\n" .. S.atDoor .. " of " .. S.needed .. " here" else "")
	else
		d.slab.Color, d.slab.Material = Color3.fromRGB(120, 50, 50), Enum.Material.SmoothPlastic
	end
end

local WATCHING = "You're watching. You climb again when your group returns or falls."
local function doorHint()
	if S.mode ~= "play" or not S.door then
		return
	end
	Hud.hint(if S.watching
		then WATCHING
		elseif S.needed and S.needed > 1 and S.atDoor > 0 then S.atDoor
			.. " of "
			.. S.needed
			.. " at the door. The group leaves within "
			.. Config.NET.DOOR_SECONDS
			.. " seconds."
		else function()
			return "Walk to the glowing door. " .. Hud.controls().use .. " edits wands."
		end)
end

local function backToPlay()
	Hud.close()
	Hud.wand(S.wands, S.active)
	S.mode = "play"
	doorHint()
end

local function editWands(after: (() -> ())?)
	S.mode, S.held, S.editing = "panel", false, true
	Hud.edit(S.wands, S.bag, function()
		S.editing = false
		sendGear()
		for _, w in S.wands do
			w.pointer = 1
		end
		if after then
			after()
		else
			backToPlay()
		end
	end)
end

-- Closes the wand screen from outside, keeping what you had so far.
local function stopEditing()
	S.editing = false
	sendGear()
	for _, w in S.wands do
		w.pointer = 1
	end
end

local function reviveFirst(id: number)
	Hud.hint("Get " .. nameOf(id) .. " up before you change your wands.")
end

-- ---------- messages from the server ----------
local on = {}

function on.room(info, cells: buffer)
	local first = S.sim == nil
	if S.editing then -- the group moved on while you were editing
		stopEditing()
	else
		S.wands, S.bag = info.wands, info.bag
	end
	S.mode, S.held, S.roomId, S.name, S.floor, S.seed = "wait", false, info.id, info.name, info.floor, info.seed
	S.door, S.atDoor, S.needed, S.left, S.dead, S.watching, S.reviving = nil, 0, nil, nil, {}, info.watching, nil
	S.start = Vector3.new(info.x, 4.5, info.z)
	if first then
		S.active = 1
	end
	-- Take the new cells now: changes to them can arrive while the screen fades.
	S.sim, S.loading = Sim.new(X, Y, Z), true
	Sync.apply(S.sim, cells)
	Hud.close()
	Hud.fade(true)
	if S.roomId ~= info.id then
		return
	end -- another room started meanwhile
	clearViews()
	for id, kind in info.enemies do
		local def = kind and Config.ENEMIES[kind]
		if def and not S.dead[id] then
			local e: any = {
				kind = kind,
				def = def,
				r = def.r,
				h = def.h,
				hp = def.hp,
				maxHp = def.hp,
				elite = info.elites[id],
				x = 0,
				y = -20,
				z = 0,
				face = 0,
				wind = 0,
				oil = 0,
				wet = 0,
				burn = 0,
				inAcid = false,
				hurtAt = -10,
			}
			e.view = Creatures.add(e)
			enemies[id] = e
		end
	end
	voxels:load(S.sim)
	S.loading = false
	drawDoor()
	goToStart()
	Hud.wand(S.wands, S.active)
	Hud.hint(
		if S.watching
			then WATCHING
			elseif info.late then "You joined partway up, so the next boss won't earn you a checkpoint."
			elseif S.floor == 1 or first then tutorial
			else ""
	)
	Hud.fade(false)
	if S.roomId ~= info.id or S.mode ~= "wait" then
		return
	end
	S.mode = "play"
	doorHint()
	if info.home then
		on.home(S.homeStart)
	end -- hasn't left that screen yet
end

function on.cells(data: buffer)
	perf.bytes += buffer.len(data)
	Sync.apply(S.sim, data)
end

local function distance(e): number
	return ((workspace.CurrentCamera :: Camera).CFrame.Position - Vector3.new(e.x, e.y, e.z)).Magnitude
end
local happened = {}
function happened.cast(e)
	if e.id == player.UserId then
		S.kick = 1
	end
	Fx.sound("cast", if e.id == player.UserId then 0 else distance(e))
end
function happened.hit(e)
	local c = Wand.Cards[e.card]
	Fx.burst(
		Vector3.new(e.x, e.y, e.z),
		c.color,
		if c.blast then 3.5 + e.grow else (if c.blob or c.ignite then 1.7 else 0.8) + math.max(0, e.grow) * 0.4
	)
	Fx.sound(if c.blast then "boom" elseif c.blob then "splash" else "hit", distance(e))
end
function happened.smash(e)
	Fx.burst(Vector3.new(e.x, e.y + 3, e.z), Color3.fromRGB(170, 160, 150), 2.5)
	Fx.sound("boom", distance(e))
end
function happened.kill(e)
	S.dead[e.enemy] = true -- in case it dies while this room is still loading
	local foe = enemies[e.enemy]
	if not foe then
		return
	end
	Fx.burst(Vector3.new(e.x, e.y + foe.h / 2, e.z), foe.def.color, foe.r * 1.6)
	Fx.sound("hit", distance(e))
	Creatures.remove(foe.view)
	enemies[e.enemy] = nil
end
function happened.down(e)
	if e.id == player.UserId then
		S.cause = e.cause
	else
		local name = nameOf(e.id)
		Hud.hint(function()
			return name .. " is down! Get to them and hold " .. Hud.controls().use .. "."
		end)
	end
end
function happened.revive(e)
	Fx.sound("win")
	Hud.hint(if e.id == player.UserId then nameOf(e.by) .. " got you back up!" else nameOf(e.id) .. " is back up!")
end
function happened.out(e)
	if e.id == player.UserId then
		S.watching = true
		Hud.hint(WATCHING)
	else
		Hud.hint(nameOf(e.id) .. " is out of this climb. They can climb again once your whole group returns.")
	end
end
function happened.clear()
	Fx.sound("win")
	if not S.watching then
		Hud.hint("Floor cleared!  +15 health")
	end
end
function on.events(list)
	for _, e in list do
		if happened[e.type] then
			happened[e.type](e)
		end
	end
end

function on.gear(wands, bag)
	S.wands, S.bag = wands, bag
	Hud.wand(S.wands, S.active)
end

-- Someone went down just before you opened your wands.
function on.noEdit(down: number?)
	if not S.editing then
		return
	end
	stopEditing()
	backToPlay()
	if down and down ~= player.UserId then
		reviveFirst(down)
	end
end

-- Clear time, then a spell if there is one, then your wands, then the checkpoint.
function on.loot(info)
	local function checkpoint()
		if not info.checkpoint then
			backToPlay()
			return
		end
		local waiting = {}
		for id, b in S.mates do
			if b.out then
				table.insert(waiting, nameOf(id))
			end
		end
		Hud.checkpoint(info.checkpoint, function(climb: boolean)
			act:FireServer("climb", climb)
			if climb then
				backToPlay()
			end
		end, if #waiting > 0 then table.concat(waiting, " and ") else nil)
	end
	S.mode, S.held = "panel", false
	Hud.results(info.floor, info.seconds, info.bonus, info.best, function()
		if not info.choices then
			editWands(checkpoint)
			return
		end
		Hud.reward(info.choices, function(picked)
			act:FireServer("pick", table.find(info.choices, picked))
			table.insert(S.bag, picked)
			editWands(checkpoint)
		end)
	end)
end

function on.door(next)
	S.door = next
	if not S.loading then
		drawDoor()
	end
	doorHint()
end

function on.atDoor(here: number, needed: number)
	S.atDoor, S.needed = here, needed
	if S.door and not S.loading then
		drawDoor()
	end
	doorHint()
end

-- The Sanctuary isn't built yet, so a screen stands in for it.
local function sanctuary(sub: string, start: number, again: () -> ())
	S.mode, S.held, S.editing = "panel", false, false
	Hud.message(
		"Back in the Sanctuary",
		sub .. " You keep your wands and cards. Your next climb starts on floor " .. start .. ".",
		"Climb again",
		again
	)
end

function on.home(start: number)
	S.homeStart, S.watching = start, true
	sanctuary("Your group is still climbing.", start, function()
		act:FireServer("again")
		backToPlay()
		Hud.hint("You'll join your group on their next floor.")
	end)
end

function on.over(returned: boolean, floor: number, start: number)
	local again = function()
		act:FireServer("again")
	end
	if returned then
		sanctuary("You climbed to floor " .. floor .. ".", start, again)
	else
		S.mode, S.held, S.editing = "panel", false, false
		local why = if S.cause ~= "" then S.cause .. ".  " else ""
		Hud.message(
			if next(S.mates) then "Everyone is down" else "You died",
			why
				.. "You fell on floor "
				.. floor
				.. ". You keep your wands and cards. Your next climb starts on floor "
				.. start
				.. ".",
			"Climb again",
			again
		)
	end
end

function on.full()
	Hud.hint("This climb is full. You'll join when someone leaves.")
end

fromRoom.OnClientEvent:Connect(function(what: string, ...)
	on[what](...)
end)

local STATE = { "oil", "wet", "burn", "inAcid", "hp" }
fromSnap.OnClientEvent:Connect(function(data: buffer)
	perf.bytes += buffer.len(data)
	local snap, now = Snap.read(data), os.clock()
	-- These can arrive late or out of order, so skip anything older than what is shown.
	if S.loading or snap.room ~= S.roomId % 256 or (S.snapRoom == snap.room and (snap.seq - S.seq) % 65536 > 32768) then
		return
	end
	S.seq, S.snapRoom, S.snapAt, S.fires, S.marks, S.seconds =
		snap.seq, snap.room, now, snap.fires, snap.marks, snap.seconds
	perf.step, perf.pack = math.max(perf.step, snap.stepMs), math.max(perf.pack, snap.packMs)

	local me = snap.players[player.UserId]
	if me then
		if me.hp < S.body.hp - 0.01 and now - (S.hurtSound or 0) > 0.45 then
			S.hurtSound = now
			Hud.hurt()
			Fx.sound("hurt")
		end
		if me.up and not S.body.up then
			S.cause = ""
		end
		S.body = me
		local w = S.wands[S.active]
		local moved = w.pointer ~= me.pointers[S.active]
		for i, at in me.pointers do
			S.wands[i].pointer = at
		end
		if moved then
			Hud.pointer(w)
		end
	end
	snap.players[player.UserId] = nil
	S.mates = snap.players

	S.left = 0
	for id, new in snap.enemies do
		S.left += 1
		local e = enemies[id]
		if e then
			if new.hp < e.hp - 0.01 then
				e.hurtAt = now
			end
			for _, k in STATE do
				e[k] = new[k]
			end
			e.wind = new.wind
			if not e.to then
				e.x, e.y, e.z, e.face = new.x, new.y, new.z, new.face
			end
			e.from, e.to = { x = e.x, y = e.y, z = e.z, face = e.face }, new -- glide there until the next one
		end
	end

	for id, new in snap.shots do
		local s = shots[id]
		if not s then
			local c = Wand.Cards[new.card]
			s = { part = Fx.projectile(c.color, c.blob ~= nil or c.blast ~= nil or new.big) }
			shots[id] = s
		end
		s.at = new
	end
	for id, s in shots do
		if not snap.shots[id] then
			s.part:Destroy()
			shots[id] = nil
		end
	end
end)

-- ---------- every frame ----------
local lastJump = -10
UserInputService.JumpRequest:Connect(function()
	lastJump = os.clock()
end)
local function wantsHover(hum: Humanoid): boolean
	return UserInputService:IsKeyDown(Enum.KeyCode.Space)
		or UserInputService:IsGamepadButtonDown(Enum.UserInputType.Gamepad1, Enum.KeyCode.ButtonA)
		or (UserInputService.TouchEnabled and hum.Jump)
		or os.clock() - lastJump < 0.12
end

local function movePlayer(dt: number)
	local _, hum, root = character()
	if not hum or not root then
		return
	end
	local free = S.mode == "play" and (S.body.up or S.body.out) -- someone who is out may walk around and watch
	hum.WalkSpeed = if free then Config.WALK_SPEED else 0
	if hum.FloorMaterial ~= Enum.Material.Air then
		S.hover = math.min(1, S.hover + dt / Config.HOVER_REFILL)
		S.airTime = 0
	else
		S.airTime = (S.airTime or 0) + dt
		if free and S.airTime > 0.22 and S.hover > 0 and wantsHover(hum) then
			S.hover = math.max(0, S.hover - dt / Config.HOVER_SECONDS)
			local v = root.AssemblyLinearVelocity
			root.AssemblyLinearVelocity = Vector3.new(v.X, Config.HOVER_SPEED, v.Z)
		end
	end
	local k = Fx.shake * 0.35
	local low = if S.body.up or S.body.out then 0 else -3 -- on the floor
	hum.CameraOffset = Vector3.new((math.random() - 0.5) * k, (math.random() - 0.5) * k + low, 0)
end

local function sendAim(dt: number)
	S.sinceAim += dt
	if S.mode == "wait" or S.sinceAim < 1 / Config.NET.INPUT_HZ then
		return
	end
	S.sinceAim = 0
	aim:FireServer(
		S.roomId,
		(workspace.CurrentCamera :: Camera).CFrame.LookVector,
		S.held,
		S.clicks,
		S.active,
		S.reviving
	)
end

-- Who you can revive from here, and the prompt while anyone nearby (or you) is down.
local function rescue()
	S.reviving, S.near = nil, nil
	if S.mode ~= "play" then
		return
	end
	local me = S.body
	if not me.up then
		if not me.out and me.downLeft then
			Hud.revive("", me.downLeft, me.revived)
		else
			Hud.revive(nil)
		end
		return
	end
	local _, _, root = character()
	local id, reach = nil, Config.PHOENIX.REVIVE_REACH - 0.5 -- a little less, so the server agrees
	for other, b in S.mates do
		if root and not b.up and not b.out then
			local d = (Vector3.new(b.x, b.y, b.z) - (root.Position - Vector3.new(0, 3, 0))).Magnitude
			if d < reach then
				id, reach = other, d
			end
		end
	end
	S.near = id
	if id then
		if S.using then
			S.reviving = id
		end
		Hud.revive(nameOf(id), S.mates[id].downLeft, S.mates[id].revived, Hud.controls().use)
	else
		Hud.revive(nil)
	end
end

local function drawActors(now: number)
	local since = now - S.snapAt
	local a = math.min(1, since * Config.NET.SNAPS_HZ)
	for _, e in enemies do
		if e.to then
			e.x, e.y, e.z =
				e.from.x + (e.to.x - e.from.x) * a,
				e.from.y + (e.to.y - e.from.y) * a,
				e.from.z + (e.to.z - e.from.z) * a
			e.face = e.from.face + ((e.to.face - e.from.face + math.pi) % (2 * math.pi) - math.pi) * a
		end
		Creatures.update(e.view, e, now)
	end
	local ahead = math.min(since, 0.1) -- spells fly on between messages
	for _, s in shots do
		local p = s.at
		s.part.CFrame = CFrame.new(p.x + p.vx * ahead, p.y + p.vy * ahead, p.z + p.vz * ahead)
	end
	for id, v in mateViews do
		if not S.mates[id] or not v.root.Parent then
			Creatures.removeMate(v)
			mateViews[id] = nil
		end
	end
	for id, b in S.mates do
		if not mateViews[id] then
			local mate = Players:GetPlayerByUserId(id)
			local root = mate and mate.Character and mate.Character:FindFirstChild("HumanoidRootPart")
			if root then
				mateViews[id] = Creatures.addMate(root :: BasePart)
			end
		end
		if mateViews[id] then
			Creatures.updateMate(mateViews[id], b)
		end
	end
end

local flamesAt = 0
RunService.Heartbeat:Connect(function(dt)
	if not S.sim then
		return
	end
	perf.worst = math.max(perf.worst, dt) -- the real length, before the cap below
	dt = math.min(dt, 0.1)
	movePlayer(dt)
	rescue()
	sendAim(dt)
	local t0 = os.clock()
	if not S.loading then
		voxels:flush(S.sim)
	end
	perf.draw = os.clock() - t0
	drawActors(t0)
	if t0 - flamesAt > 1 / Config.SIM_HZ then
		flamesAt = t0
		local spots = {}
		for i, f in S.fires do
			spots[i] = Vector3.new(f[1] + 0.5, f[2] + 0.7, f[3] + 0.5)
		end
		Fx.fires(spots)
	end
	local marks = {}
	for i, m in S.marks do
		local y = 1
		while y < Y and S.sim:get(m.x, y, m.z) ~= Sim.AIR do
			y += 1
		end -- on top of whatever is there
		marks[i] = { pos = Vector3.new(m.x, y, m.z), r = m.r, left = math.max(0, m.left - (t0 - S.snapAt)) }
	end
	Fx.marks(marks)
	Fx.step(dt)
	Hud.vitals(S.body, S.body.mana, Config.MANA, S.hover, Creatures.stain(S.body))
	if S.left then
		Hud.floor(
			S.floor,
			S.seconds,
			S.name .. (if S.body.charge > 0 then "  ·  Charge " .. S.body.charge else ""),
			S.left
		)
	end

	perf.frame += (dt - perf.frame) * 0.05
	if perf.shown and os.clock() - perf.at > 1 then
		Hud.perf(
			("%d fps   worst %d ms\ndrawing %.1f ms  %d parts\nserver fight %.1f ms\nserver packing %.1f ms\n%.1f KB/s in   seed %d"):format(
				1 / perf.frame,
				perf.worst * 1000,
				perf.draw * 1000,
				voxels.visible,
				perf.step,
				perf.pack,
				perf.bytes / 1000 / (os.clock() - perf.at),
				S.seed
			)
		)
		perf.at, perf.worst, perf.step, perf.pack, perf.bytes = os.clock(), 0, 0, 0, 0
	end
end)

-- ---------- your hand and wand ----------
local hand = part(
	Vector3.new(0.45, 0.45, 0.9),
	Vector3.new(0, 2800, 0),
	Color3.fromRGB(225, 185, 150),
	Enum.Material.SmoothPlastic
)
local stick =
	part(Vector3.new(0.14, 0.14, 1.5), Vector3.new(0, 2800, 0), Color3.fromRGB(110, 75, 50), Enum.Material.Wood)
local tip = part(Vector3.new(0.24, 0.24, 0.24), Vector3.new(0, 2800, 0), Color3.new(1, 1, 1), Enum.Material.Neon)
for _, p in { hand, stick, tip } do
	p.CanCollide = false
end
RunService:BindToRenderStep("Wand", Enum.RenderPriority.Camera.Value + 1, function(dt)
	if not S.wands then
		return
	end
	-- Roblox's camera script locks the mouse every frame, so switch it off while a menu is open.
	local menu = S.mode == "panel"
	(workspace.CurrentCamera :: Camera).CameraType = if menu then Enum.CameraType.Scriptable else Enum.CameraType.Custom
	if menu then
		UserInputService.MouseBehavior = Enum.MouseBehavior.Default
	end
	S.kick = math.max(0, (S.kick or 0) - dt * 8)
	local base = (workspace.CurrentCamera :: Camera).CFrame
		* CFrame.new(1.1, -0.95 + math.sin(os.clock() * 2) * 0.02, -1.9 + S.kick * 0.25)
		* CFrame.Angles(math.rad(14 + S.kick * 16), math.rad(8), 0)
	hand.CFrame, stick.CFrame, tip.CFrame = base, base * CFrame.new(0, 0.12, -0.95), base * CFrame.new(0, 0.12, -1.75)
	local id = S.wands[S.active].cards[S.wands[S.active].pointer]
	tip.Color = if id then Wand.Cards[id].color else Color3.new(1, 1, 1)
	local _, tint = Creatures.stain(S.body)
	hand.Color = Color3.fromRGB(225, 185, 150):Lerp(
		if S.body.oil > 0 then Color3.fromRGB(30, 22, 18) else tint,
		if S.body.oil + S.body.wet + S.body.burn > 0 then 0.7 else 0
	)
end)

-- ---------- input ----------
local function cast(_, state)
	-- A trigger sends Change as its pressure varies. Only releasing or canceling ends a hold.
	if state == Enum.UserInputState.Change then
		return Enum.ContextActionResult.Pass
	end
	S.held = state == Enum.UserInputState.Begin and S.mode == "play" and S.body.up
	if S.held then
		S.clicks += 1
	end -- counted, so a click still casts if its message is lost
	return Enum.ContextActionResult.Pass
end
ContextActionService:BindAction("Cast", cast, false, Enum.UserInputType.MouseButton1, Enum.KeyCode.ButtonR2)

local function onPress(name: string, fn: () -> (), ...: Enum.KeyCode)
	ContextActionService:BindAction(name, function(_, state)
		if state == Enum.UserInputState.Begin and S.mode == "play" then
			fn()
		end
		return Enum.ContextActionResult.Pass
	end, false, ...)
end
local function swapTo(i: number)
	S.active = i
	Hud.wand(S.wands, S.active)
end
onPress("Wand 1", function()
	swapTo(1)
end, Enum.KeyCode.One)
onPress("Wand 2", function()
	swapTo(2)
end, Enum.KeyCode.Two)
local function swap()
	if S.mode == "play" then
		swapTo(3 - S.active)
	end
end
onPress("Swap", swap, Enum.KeyCode.Q, Enum.KeyCode.ButtonY)
-- Hold to revive someone close by. Otherwise it opens your wands once the floor is clear.
local function use(_, state)
	if state == Enum.UserInputState.Change then
		return Enum.ContextActionResult.Pass
	end
	S.using = state == Enum.UserInputState.Begin and S.mode == "play"
	if S.using and S.body.up and not S.near and S.door then
		for id, b in S.mates do
			if not b.up and not b.out then -- the menu would stop the time you have to reach them
				reviveFirst(id)
				return Enum.ContextActionResult.Pass
			end
		end
		act:FireServer("edit")
		editWands()
	end
	return Enum.ContextActionResult.Pass
end
ContextActionService:BindAction("Use", use, false, Enum.KeyCode.E, Enum.KeyCode.ButtonX)
local function showPerf(shown: boolean)
	-- Start counting now, so slow frames from joining don't show up as slow play.
	if shown and not perf.shown then
		perf.at, perf.worst, perf.step, perf.pack, perf.bytes = os.clock(), 0, 0, 0, 0
	end
	perf.shown = shown
	if not shown then
		Hud.perf("")
	end
end
onPress("Perf", function()
	showPerf(not perf.shown)
end, Enum.KeyCode.P)
onPress("Stress", function() -- worst case on purpose, see the server
	showPerf(true)
	act:FireServer("stress")
end, Enum.KeyCode.B)

-- ---------- start ----------
Lighting.ClockTime = 0
Lighting.Brightness = 0
Lighting.Ambient = Color3.fromRGB(96, 90, 112)
Lighting.OutdoorAmbient = Color3.fromRGB(40, 38, 50)
Lighting.GlobalShadows = false
player.CameraMode = Enum.CameraMode.LockFirstPerson
for _, kind in { Enum.CoreGuiType.Health, Enum.CoreGuiType.Backpack, Enum.CoreGuiType.PlayerList } do
	pcall(function()
		StarterGui:SetCoreGuiEnabled(kind, false)
	end)
end
Hud.start(player:WaitForChild("PlayerGui"))
if UserInputService.TouchEnabled then
	Hud.touch(cast, use, swap)
end
UserInputService:GetPropertyChangedSignal("PreferredInput"):Connect(function()
	if UserInputService.PreferredInput ~= Enum.PreferredInput.Touch then
		S.held, S.using = false, false
	end
end)

local joined = false
local function onCharacter(c: Model)
	c:WaitForChild("HumanoidRootPart")
	c:WaitForChild("Humanoid")
	if joined then
		goToStart() -- back after resetting
	else
		joined = true
		act:FireServer("hello")
	end
end
player.CharacterAdded:Connect(onCharacter)
if player.Character then
	onCharacter(player.Character)
end
