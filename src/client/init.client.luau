-- The game loop: enter room -> fight -> pick a reward -> rebuild wands -> pick a door.
local ContextActionService = game:GetService("ContextActionService")
local Lighting = game:GetService("Lighting")
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local StarterGui = game:GetService("StarterGui")
local UserInputService = game:GetService("UserInputService")

local Shared = game:GetService("ReplicatedStorage"):WaitForChild("Game")
local Combat = require(Shared:WaitForChild("Combat"))
local Config = require(Shared:WaitForChild("Config"))
local Enemies = require(Shared:WaitForChild("Enemies"))
local Projectiles = require(Shared:WaitForChild("Projectiles"))
local Rooms = require(Shared:WaitForChild("Rooms"))
local Sim = require(Shared:WaitForChild("Sim"))
local Status = require(Shared:WaitForChild("Status"))
local Wand = require(Shared:WaitForChild("Wand"))
local Creatures = require(script:WaitForChild("Creatures"))
local Fx = require(script:WaitForChild("Fx"))
local Hud = require(script:WaitForChild("Hud"))
local Voxels = require(script:WaitForChild("Voxels"))

local player = Players.LocalPlayer
local X, Y, Z = Config.ROOM_X, Config.ROOM_Y, Config.ROOM_Z
local EXIT_X = { 1 + X * 0.28, 1 + X * 0.72 }
local TICK = 1 / Config.SIM_HZ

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
		local lamp = part(Vector3.new(0.4, 1.6, 1), Vector3.new(x, 11, z), Color3.fromRGB(255, 200, 130), Enum.Material.Neon)
		local light = Instance.new("PointLight")
		light.Color, light.Range, light.Brightness = Color3.fromRGB(255, 205, 150), 34, 1.3
		light.Parent = lamp
	end
end
local doorViews = {}
for i, x in EXIT_X do
	part(Vector3.new(8, 10, 0.6), Vector3.new(x, 6, Z + 0.9), Color3.fromRGB(40, 38, 48), Enum.Material.Metal)
	local slab = part(Vector3.new(6, 8, 0.4), Vector3.new(x, 5, Z + 0.5), Color3.fromRGB(120, 50, 50), Enum.Material.SmoothPlastic)
	local sign = Instance.new("BillboardGui")
	sign.Size, sign.StudsOffsetWorldSpace, sign.AlwaysOnTop, sign.Enabled = UDim2.fromOffset(240, 74), Vector3.new(0, 6, -0.5), true, false
	sign.Parent = slab
	local label = Instance.new("TextLabel")
	label.Size, label.BackgroundColor3, label.BackgroundTransparency = UDim2.fromScale(1, 1), Color3.fromRGB(16, 14, 22), 0.25
	label.Font, label.TextSize, label.TextColor3, label.TextWrapped = Enum.Font.GothamBold, 17, Color3.fromRGB(240, 236, 228), true
	label.Parent = sign
	doorViews[i] = { slab = slab, sign = sign, label = label }
end

-- ---------- state ----------
local voxels = Voxels.new(shell)
local S = { mode = "wait", depth = 0, cleared = false, held = false, cooldown = 0, mana = Config.MANA, hover = 1, tick = 0, active = 1, runId = 0 } :: any
local shots, shotViews, enemyViews = {}, {}, {}
local perf = { frame = 1 / 60, worst = 0, sim = 0, draw = 0, shown = false, at = 0 }

local function character(): (Model?, Humanoid?, BasePart?)
	local c = player.Character
	if not c then return nil, nil, nil end
	return c, c:FindFirstChildOfClass("Humanoid"), c:FindFirstChild("HumanoidRootPart") :: BasePart?
end

local function clearViews()
	for _, v in enemyViews do Creatures.remove(v) end
	for _, v in shotViews do v:Destroy() end
	enemyViews, shotViews, shots = {}, {}, {}
end

local function enterRoom(kind: string, reward: string)
	S.mode = "wait"
	Hud.fade(true)
	clearViews()
	S.depth += 1
	S.reward, S.cleared, S.doors, S.spawned = reward, false, nil, nil
	S.room = Rooms.build(kind, S.depth)
	S.bodies = { S.body }
	for _, e in S.room.enemies do
		table.insert(S.bodies, e)
		enemyViews[e] = Creatures.add(e)
	end
	S.body.oil, S.body.wet, S.body.burn, S.body.inAcid = 0, 0, 0, false
	voxels:load(S.room.sim)
	for _, d in doorViews do
		d.slab.Color, d.slab.Material, d.sign.Enabled = Color3.fromRGB(120, 50, 50), Enum.Material.SmoothPlastic, false
	end
	local c = character()
	if c then c:PivotTo(CFrame.lookAt(Vector3.new(midX, 4.5, 5), Vector3.new(midX, 4.5, Z))) end
	-- Turning the body doesn't turn a first-person camera, so point it into the room too.
	local cam = workspace.CurrentCamera :: Camera
	cam.CFrame = CFrame.new(cam.CFrame.Position) * CFrame.Angles(0, math.pi, 0)
	Hud.wand(S.wands, S.active)
	Hud.hint(if S.depth == 1 then "Click to cast  ·  Hold Space to hover  ·  1 / 2 to swap wands\nShoot the barrels. Fire and oil don't care whose side you're on." else "")
	Hud.fade(false)
	S.mode = "play"
end

local function startRun()
	S.runId += 1
	S.seed = math.random(1, 999999)
	math.randomseed(S.seed)
	S.depth, S.active, S.mana, S.hover, S.held, S.startedAt = 0, 1, Config.MANA, 1, false, os.clock()
	S.wands = { Wand.new(4, { "Spark", "Spark", "Fireball" }), Wand.new(2, { "Water" }) }
	S.bag = {}
	S.body = Status.newBody(Config.PLAYER_HP, 1, 5)
	S.body.isPlayer = true
	Hud.close()
	enterRoom("Timber", "Spell")
end

-- ---------- after a fight ----------
local REWARD_TEXT = { Spell = "Reward: new spell", Slot = "Reward: +1 wand slot", Heal = "Reward: +50 health" }

local function openDoors()
	S.doors = {}
	if S.depth + 1 >= Config.ROOMS_PER_RUN then
		S.doors = { { kind = "Arena", reward = "Spell" }, { kind = "Arena", reward = "Spell" } }
	else
		local kinds, rewards = table.clone(Rooms.Choices), { "Spell", "Spell", "Slot", "Heal" }
		for i = 1, 2 do
			S.doors[i] = { kind = table.remove(kinds, math.random(#kinds)), reward = table.remove(rewards, math.random(#rewards)) }
		end
	end
	for i, d in doorViews do
		local choice = S.doors[i]
		local def = Rooms.Types[choice.kind]
		d.slab.Color, d.slab.Material, d.sign.Enabled = Color3.fromRGB(90, 220, 130), Enum.Material.Neon, true
		d.label.Text = def.name .. " (" .. def.hint .. ")\n" .. (if choice.kind == "Arena" then "Final room" else REWARD_TEXT[choice.reward])
	end
	Hud.hint("Pick a door. Press E to change your wands.")
end

local function resume()
	Hud.close()
	for _, w in S.wands do w.pointer = 1 end
	Hud.wand(S.wands, S.active)
	S.held, S.cooldown, S.mode = false, 0.25, "play"
end

local function editWands()
	S.mode = "panel"
	Hud.edit(S.wands, S.bag, function()
		resume()
		if not S.doors then openDoors() end
	end)
end

local function finish(title: string, sub: string, label: string)
	S.mode = "panel"
	Hud.message(title, sub, label, startRun)
end

local function onCleared()
	S.cleared = true
	S.body.hp = math.min(S.body.maxHp, S.body.hp + 15)
	Fx.sound("win")
	Hud.hint("Room cleared!  +15 health")
	local id = S.runId
	task.delay(1.2, function()
		if S.runId ~= id or S.mode ~= "play" then return end -- died or restarted meanwhile
		if S.depth >= Config.ROOMS_PER_RUN then
			local secs = math.floor(os.clock() - S.startedAt)
			finish("You cleared the dungeon!", ("Time: %d:%02d. Best trick you pulled off?"):format(secs // 60, secs % 60), "Play again")
			return
		end
		if S.reward == "Slot" then
			table.insert(S.wands[1].cards, false)
		elseif S.reward == "Heal" then
			S.body.hp = math.min(S.body.maxHp, S.body.hp + 50)
		else
			local pool, ids = table.clone(Wand.Order), {}
			for i = 1, 3 do ids[i] = table.remove(pool, math.random(#pool)) end
			S.mode = "panel"
			Hud.reward(ids, function(picked)
				table.insert(S.bag, picked)
				editWands()
			end)
			return
		end
		editWands()
	end)
end

-- ---------- fighting ----------
local function cast()
	local wand = S.wands[S.active]
	local plan = Wand.plan(wand)
	if #plan.shots == 0 then S.cooldown = 0.3; return end
	if S.mana < plan.cost then S.cooldown = 0.1; return end -- keep holding: it fires once mana is back
	S.mana -= plan.cost
	wand.pointer = plan.next
	S.cooldown = if plan.ended then Config.RELOAD else Config.CAST_DELAY
	Hud.pointer(wand)
	local cam = (workspace.CurrentCamera :: Camera).CFrame
	for i, shot in plan.shots do
		local dir = (cam * CFrame.Angles(0, math.rad((i - (#plan.shots + 1) / 2) * -4), 0)).LookVector
		local at = cam.Position
		table.insert(shots, Projectiles.new(shot, true, at.X, at.Y, at.Z, dir.X, dir.Y, dir.Z))
	end
	S.kick = 1
	Fx.sound("cast")
end

local function enemyShoot(e, dx, dy, dz, speed)
	table.insert(shots, Projectiles.new({ card = "Acid", dmg = 8, bounce = 0, grow = -1 }, false, e.x, e.y + 3.2, e.z, dx, dy, dz, speed))
end

local function onHit(p, x, y, z, target)
	Combat.impact(p, S.room.sim, S.bodies, x, y, z, target, shots)
	local c = Wand.Cards[p.shot.card]
	Fx.burst(Vector3.new(x, y, z), c.color, if c.blast then 3.5 + p.shot.grow else (if c.blob or c.ignite then 1.7 else 0.8) + math.max(0, p.shot.grow) * 0.4)
	Fx.sound(if c.blast then "boom" elseif c.blob then "splash" else "hit")
end

local lastJump = -10
UserInputService.JumpRequest:Connect(function() lastJump = os.clock() end)
local function wantsHover(): boolean
	return UserInputService:IsKeyDown(Enum.KeyCode.Space) or UserInputService:IsGamepadButtonDown(Enum.UserInputType.Gamepad1, Enum.KeyCode.ButtonA) or os.clock() - lastJump < 0.12
end

local function movePlayer(dt: number)
	local _, hum, root = character()
	if not hum or not root then return end
	hum.WalkSpeed = if S.mode == "play" then Config.WALK_SPEED else 0
	local legs = if hum.RigType == Enum.HumanoidRigType.R15 then hum.HipHeight + root.Size.Y / 2 else 3
	S.body.x, S.body.y, S.body.z = root.Position.X, root.Position.Y - legs, root.Position.Z
	if hum.FloorMaterial ~= Enum.Material.Air then
		S.hover = math.min(1, S.hover + dt / Config.HOVER_REFILL)
		S.airTime = 0
	else
		S.airTime = (S.airTime or 0) + dt
		if S.mode == "play" and S.airTime > 0.22 and S.hover > 0 and wantsHover() then
			S.hover = math.max(0, S.hover - dt / Config.HOVER_SECONDS)
			local v = root.AssemblyLinearVelocity
			root.AssemblyLinearVelocity = Vector3.new(v.X, Config.HOVER_SPEED, v.Z)
		end
	end
	local k = Fx.shake * 0.35
	hum.CameraOffset = Vector3.new((math.random() - 0.5) * k, (math.random() - 0.5) * k, 0)
end

local function fightStep(dt: number)
	local sim, body = S.room.sim, S.body
	local hpBefore = body.hp
	S.cooldown -= dt
	S.mana = math.min(Config.MANA, S.mana + Config.MANA_REGEN * dt)
	if S.held and S.cooldown <= 0 then cast() end

	for _, e in S.room.enemies do
		if e.hp > 0 then
			if Enemies.step(e, sim, body, S.room.enemies, dt, enemyShoot) == "smash" then
				Fx.burst(Vector3.new(e.x, e.y + 3, e.z), Color3.fromRGB(170, 160, 150), 2.5)
				Fx.sound("boom")
			end
		end
	end
	Projectiles.step(shots, sim, S.bodies, dt, onHit)

	S.tick += dt
	if S.tick >= TICK then
		S.tick = math.min(S.tick - TICK, TICK) -- never try to catch up on a slow device
		local t0 = os.clock()
		sim:step()
		perf.sim = os.clock() - t0
		for _, b in S.bodies do if b.hp > 0 then Status.update(b, sim, TICK) end end
		local fires, seen = {}, 0 -- a random handful of burning cells gets real flames and lights
		for _, i in sim.awake do
			if buffer.readu8(sim.grid, i) == Sim.FIRE then
				seen += 1
				local slot = if seen <= 6 then seen else math.random(seen)
				if slot <= 6 then
					local x, z, y = i % sim.SZ, i // sim.SZ % sim.Z, i // sim.SY
					fires[slot] = Vector3.new(x + 0.5, y + 0.7, z + 0.5)
				end
			end
		end
		Fx.fires(fires)
	end

	local left = 0
	for _, e in S.room.enemies do
		if e.hp > 0 then
			left += 1
		elseif enemyViews[e] then
			Fx.burst(Vector3.new(e.x, e.y + e.h / 2, e.z), e.def.color, e.r * 1.6)
			Fx.sound("hit")
			Creatures.remove(enemyViews[e])
			enemyViews[e] = nil
			if e.kind == "Spitter" then sim:blob(e.x, e.y + 1, e.z, 1.4, Sim.ACID) end -- it was full of acid
		end
	end
	Hud.room(S.room.name .. "  ·  Room " .. S.depth .. " of " .. Config.ROOMS_PER_RUN, if left > 0 then left .. (if left == 1 then " enemy left" else " enemies left") else "Cleared")

	if body.hp < hpBefore - 0.01 and os.clock() - (S.hurtSound or 0) > 0.45 then
		S.hurtSound = os.clock()
		Hud.hurt()
		Fx.sound("hurt")
	end
	if body.hp <= 0 then
		finish("You died", body.cause .. ".  You reached room " .. S.depth .. " of " .. Config.ROOMS_PER_RUN .. ".", "Try again")
		return
	end
	if left == 0 and not S.cleared then onCleared() end
	if S.doors and body.z > Z - 2.5 then
		for i, x in EXIT_X do
			if math.abs(body.x - x) < 3.5 and body.y < 6 then
				local pick = S.doors[i]
				S.mode = "wait"
				task.spawn(enterRoom, pick.kind, pick.reward)
				return
			end
		end
	end
end

local function drawActors(now: number)
	for e, v in enemyViews do Creatures.update(v, e, now) end
	local alive = {}
	for _, p in shots do
		alive[p] = true
		local v = shotViews[p]
		if not v then
			local c = Wand.Cards[p.shot.card]
			v = Fx.projectile(c.color, c.blob ~= nil or c.blast ~= nil or p.shot.grow > 0)
			shotViews[p] = v
		end
		v.CFrame = CFrame.new(p.x, p.y, p.z)
	end
	for p, v in shotViews do
		if not alive[p] then v:Destroy(); shotViews[p] = nil end
	end
end

RunService.Heartbeat:Connect(function(dt)
	if not S.room then return end
	dt = math.min(dt, 0.1)
	movePlayer(dt)
	if S.mode == "play" then fightStep(dt) end
	local t0 = os.clock()
	voxels:flush(S.room.sim)
	perf.draw = os.clock() - t0
	drawActors(os.clock())
	Fx.step(dt)
	Hud.vitals(S.body, S.mana, Config.MANA, S.hover, Creatures.stain(S.body))

	perf.frame += (dt - perf.frame) * 0.05
	perf.worst = math.max(perf.worst, dt)
	if perf.shown and os.clock() - perf.at > 0.5 then
		Hud.perf(("%d fps   worst %d ms\nmaterials %.1f ms\ndrawing %.1f ms\n%d parts  %d awake\nseed %d"):format(1 / perf.frame, perf.worst * 1000, perf.sim * 1000, perf.draw * 1000, voxels.visible, #S.room.sim.awake, S.seed))
		perf.at, perf.worst = os.clock(), 0
	end
end)

-- ---------- your hand and wand ----------
local hand = part(Vector3.new(0.45, 0.45, 0.9), Vector3.new(0, 2800, 0), Color3.fromRGB(225, 185, 150), Enum.Material.SmoothPlastic)
local stick = part(Vector3.new(0.14, 0.14, 1.5), Vector3.new(0, 2800, 0), Color3.fromRGB(110, 75, 50), Enum.Material.Wood)
local tip = part(Vector3.new(0.24, 0.24, 0.24), Vector3.new(0, 2800, 0), Color3.new(1, 1, 1), Enum.Material.Neon)
for _, p in { hand, stick, tip } do p.CanCollide = false end
RunService:BindToRenderStep("Wand", Enum.RenderPriority.Camera.Value + 1, function(dt)
	if not S.wands then return end
	-- Roblox's camera script locks the mouse every frame, so switch it off while a menu is open.
	local menu = S.mode == "panel"
	;(workspace.CurrentCamera :: Camera).CameraType = if menu then Enum.CameraType.Scriptable else Enum.CameraType.Custom
	if menu then UserInputService.MouseBehavior = Enum.MouseBehavior.Default end
	S.kick = math.max(0, (S.kick or 0) - dt * 8)
	local base = (workspace.CurrentCamera :: Camera).CFrame * CFrame.new(1.1, -0.95 + math.sin(os.clock() * 2) * 0.02, -1.9 + S.kick * 0.25) * CFrame.Angles(math.rad(14 + S.kick * 16), math.rad(8), 0)
	hand.CFrame, stick.CFrame, tip.CFrame = base, base * CFrame.new(0, 0.12, -0.95), base * CFrame.new(0, 0.12, -1.75)
	local id = S.wands[S.active].cards[S.wands[S.active].pointer]
	tip.Color = if id then Wand.Cards[id].color else Color3.new(1, 1, 1)
	local _, tint = Creatures.stain(S.body)
	hand.Color = Color3.fromRGB(225, 185, 150):Lerp(if S.body.oil > 0 then Color3.fromRGB(30, 22, 18) else tint, if S.body.oil + S.body.wet + S.body.burn > 0 then 0.7 else 0)
end)

-- ---------- input ----------
ContextActionService:BindAction("Cast", function(_, state)
	S.held = state == Enum.UserInputState.Begin and S.mode == "play"
	return Enum.ContextActionResult.Pass
end, true, Enum.UserInputType.MouseButton1, Enum.KeyCode.ButtonR2)
ContextActionService:SetTitle("Cast", "Cast")
ContextActionService:SetPosition("Cast", UDim2.new(1, -170, 1, -90))

local function onPress(name: string, touch: boolean, fn: () -> (), ...: Enum.KeyCode)
	ContextActionService:BindAction(name, function(_, state)
		if state == Enum.UserInputState.Begin and S.mode == "play" then fn() end
		return Enum.ContextActionResult.Pass
	end, touch, ...)
	if touch then ContextActionService:SetTitle(name, name) end
end
local function swapTo(i: number)
	S.active = i
	Hud.wand(S.wands, S.active)
end
onPress("Wand 1", false, function() swapTo(1) end, Enum.KeyCode.One)
onPress("Wand 2", false, function() swapTo(2) end, Enum.KeyCode.Two)
onPress("Swap", true, function() swapTo(3 - S.active) end, Enum.KeyCode.Q, Enum.KeyCode.ButtonY)
ContextActionService:SetPosition("Swap", UDim2.new(1, -170, 1, -160))
onPress("Edit", true, function() if S.doors then editWands() end end, Enum.KeyCode.E, Enum.KeyCode.ButtonX)
ContextActionService:SetPosition("Edit", UDim2.new(1, -95, 1, -170))
onPress("Perf", false, function()
	perf.shown = not perf.shown
	if not perf.shown then Hud.perf("") end
end, Enum.KeyCode.P)
onPress("Stress", false, function() -- worst case on purpose: dump liquids from the ceiling, then light them
	perf.shown = true
	local sim, id = S.room.sim, S.runId
	sim:blob(14, 13, 24, 5, Sim.OIL)
	sim:blob(36, 13, 24, 5, Sim.WATER)
	sim:blob(25, 13, 34, 4, Sim.ACID)
	task.delay(1.5, function()
		if S.runId == id and S.room.sim == sim then sim:ignite(14, 2, 24, 4) end
	end)
end, Enum.KeyCode.B)

-- ---------- start ----------
Lighting.ClockTime = 0
Lighting.Brightness = 0
Lighting.Ambient = Color3.fromRGB(96, 90, 112)
Lighting.OutdoorAmbient = Color3.fromRGB(40, 38, 50)
Lighting.GlobalShadows = false
player.CameraMode = Enum.CameraMode.LockFirstPerson
for _, kind in { Enum.CoreGuiType.Health, Enum.CoreGuiType.Backpack, Enum.CoreGuiType.PlayerList } do
	pcall(function() StarterGui:SetCoreGuiEnabled(kind, false) end)
end
Hud.start(player:WaitForChild("PlayerGui"))

local function onCharacter(c: Model)
	c:WaitForChild("HumanoidRootPart")
	c:WaitForChild("Humanoid")
	startRun()
end
player.CharacterAdded:Connect(onCharacter)
if player.Character then onCharacter(player.Character) end
