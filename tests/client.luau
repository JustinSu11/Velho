-- Runs the real server script and one real client per player in a fake Roblox, and
-- lets bots play whole climbs over a slow, lossy network.
-- Usage: lune run client.luau width height climbs tag seed players
-- A tag saves every screen to /tmp for ui.py to draw.
local fs = require("@lune/fs")
local luau = require("@lune/luau")
local rbx = require("@lune/roblox")
local proc = require("@lune/process")
local serde = require("@lune/serde")
local M = require("./mock")
local inst, V3, CF, Enum = M.inst, rbx.Vector3, rbx.CFrame, rbx.Enum
local args = proc.args
local VX, VY, RUNS, TAG =
	tonumber(args[1] or 1280) :: number, tonumber(args[2] or 720) :: number, tonumber(args[3] or 3) :: number, args[4]
local SEED, PLAYERS = tonumber(args[5] or os.time()) :: number, tonumber(args[6] or 1) :: number
math.randomseed(SEED)
print("seed", SEED, "players", PLAYERS)
local LAG, LOSS = 4, 0.05 -- frames each way, and how many unreliable messages vanish
local START, DT = os.clock(), 1 / 60
local frames = 0

local function run(co, ...)
	local good, err = coroutine.resume(co, ...)
	if not good then
		error(debug.traceback(co, tostring(err)), 0)
	end
	if coroutine.status(co) ~= "dead" then
		table.insert(M.waiting, co)
	end
end
local function spawn(f, ...)
	run(coroutine.create(f), ...)
end
local function sleep(seconds: number?)
	local start = M.clock
	repeat
		coroutine.yield()
	until M.clock - start >= (seconds or 0)
	return M.clock - start
end
local delays = {}

-- One computer: the server or a player's device. Each has its own services and modules.
local code = {}
local function computer(scriptPath: string, clientModules: boolean)
	local side = { svc = {}, render = {}, acts = {}, space = false, mods = {} } :: any
	side.game = {
		GetService = function(_, n)
			if not side.svc[n] then
				side.svc[n] = inst(n)
			end
			return side.svc[n]
		end,
	}
	local env = { game = side.game, typeof = typeof, workspace = side.game:GetService("Workspace") } :: any
	for _, k in
		{
			"Vector3",
			"Vector2",
			"CFrame",
			"Color3",
			"UDim2",
			"UDim",
			"Enum",
			"NumberSequence",
			"ColorSequence",
			"NumberRange",
		}
	do
		env[k] = (rbx :: any)[k]
	end
	env.TweenInfo = {
		new = function(t)
			return { t }
		end,
	}
	env.Instance = {
		new = function(c, p)
			local o = inst(c)
			if p then
				o.Parent = p
			end
			return o
		end,
	}
	env.task = {
		spawn = spawn,
		wait = sleep,
		delay = function(t, f)
			table.insert(delays, { M.clock + t, f })
		end,
	}
	env.os = setmetatable({
		clock = function()
			return M.clock
		end,
	}, { __index = os })
	local function load(path: string, me)
		code[path] = code[path] or luau.compile(fs.readFile(path), { optimizationLevel = 2 })
		local e = table.clone(env)
		e.script = me
		return luau.load(code[path], { debugName = path, injectGlobals = true, codegenEnabled = true, environment = e })
	end
	local cache, paths = {}, {} -- loaded up front, because reading a file pauses the script
	env.require = function(m)
		if not cache[m] then
			cache[m] = { paths[m]() }
		end
		return cache[m][1]
	end
	local main = inst("Folder")
	local function modules(dir: string, parent)
		for _, f in fs.readDir(dir) do
			if not string.find(f, "client%.luau") then
				local m = inst("ModuleScript")
				m.Name = string.gsub(f, "%.luau$", "")
				m.Parent = parent
				side.mods[m.Name] = m
				paths[m] = load(dir .. "/" .. f, m)
			end
		end
	end
	local shared = inst("Folder")
	shared.Name = "Game"
	shared.Parent = side.game:GetService("ReplicatedStorage")
	modules("../src/shared", shared)
	if clientModules then
		modules("../src/client", main)
	else
		local remotes = inst("Folder")
		remotes.Name = "Remotes"
		remotes.Parent = main
		local save = inst("ModuleScript")
		save.Name = "Save"
		save.Parent = main
		paths[save] = load("../src/server/Save.luau", save)
		modules("../src/server/Remotes", remotes)
	end
	side.need = function(name: string)
		return env.require(side.mods[name])
	end
	local entry = load(scriptPath, main)
	side.start = function()
		spawn(entry)
	end
	return side
end

-- ---------- the network ----------
local mail, sent = {}, { bytes = 0, reliable = 0 }
local function post(reliable: boolean, deliver, ...)
	local data = M.pack(...)
	if not reliable then
		for i = 1, data.n do
			if type(data[i]) == "buffer" then
				assert(buffer.len(data[i]) <= 1000, "Roblox would drop this message")
			end
		end
		if math.random() < LOSS then
			return
		end
	end
	-- Reliable messages stay in order. Others may overtake each other.
	table.insert(
		mail,
		{ at = frames + LAG + (if reliable then 0 else math.random(0, 3)), deliver = deliver, data = data }
	)
end
local function deliverMail()
	local due, later = {}, {}
	for _, m in mail do
		table.insert(if m.at <= frames then due else later, m)
	end
	mail = later
	for _, m in due do
		m.deliver(table.unpack(m.data, 1, m.data.n))
	end
end

local server = computer("../src/server/init.server.luau", false)
local clients = {}
local serverPlayers = server.game:GetService("Players")
serverPlayers._x.GetPlayers = function()
	local r = {}
	for _, c in clients do
		if c.online then
			table.insert(r, c.seen)
		end
	end
	return r
end
-- Alone it is a Studio test of an unpublished place, where nothing can be saved. Together it is a real server.
server.game:GetService("RunService")._x.IsStudio = function()
	return PLAYERS == 1
end
local store = M.store(sleep)
server.game:GetService("DataStoreService")._x.GetDataStore = function(_, name)
	assert(PLAYERS > 1, "You must publish this place to the web to access DataStore.")
	assert(name == "Players", name)
	return store
end
local sessions = 0
server.game:GetService("HttpService")._x.GenerateGUID = function()
	sessions += 1
	return "session" .. sessions
end
local shutdown
server.game.BindToClose = function(_, f)
	shutdown = f
end
local World = server.need("World")
local world, worldNew = nil, World.new
World.new = function(...)
	world = worldNew(...)
	return world
end
server.start()
for _, r in server.game:GetService("ReplicatedStorage"):FindFirstChild("Net"):GetChildren() do
	local reliable = r._c == "RemoteEvent"
	r._x.FireClient = function(_, plr, ...)
		for _, c in clients do
			if c.seen == plr then
				post(reliable, function(...)
					if c.online then
						c.remotes[r.Name].OnClientEvent:Fire(...)
					end
				end, ...)
			end
		end
	end
end

-- ---------- players ----------
local function body()
	local char, root, hum = inst("Model"), inst("Part"), inst("Humanoid")
	root.Name, root.Size, root.CFrame, root.AssemblyLinearVelocity, root.Parent =
		"HumanoidRootPart", V3.new(2, 2, 1), CF.new(25, 4, 5), V3.new(0, 0, 0), char
	hum.HipHeight, hum.RigType, hum.FloorMaterial, hum.Parent = 2, Enum.HumanoidRigType.R15, Enum.Material.Slate, char
	return char, root, hum
end

local function join(id: number)
	local c = computer("../src/client/init.client.luau", true)
	c.id, c.online, c.remotes, c.trail = id, true, {}, {}
	c.vy, c.strafe, c.turn, c.edits, c.held, c.picks = 0, 1, 0, 0, false, 0
	local ws = c.game:GetService("Workspace")
	c.cam = inst("Camera")
	c.cam.ViewportSize = rbx.Vector2.new(VX, VY)
	c.cam.CFrame = CF.new(25, 6, 5)
	c.cam.Parent = ws
	ws._x.CurrentCamera = c.cam
	c.char, c.root, c.hum = body()
	local far
	far, c.farRoot, c.farHum = body() -- the same character as the server sees it, a little late
	c.seen = inst("Player")
	c.seen.UserId = id
	c.seen.DisplayName = "Player" .. -id
	c.seen._x.Character = far
	c.seen._x.Kick = function(_, why)
		c.kicked = why
	end
	c.seen.Parent = serverPlayers
	local me = inst("Player")
	me.UserId = id
	me._x.Character = c.char
	c.gui = inst("PlayerGui")
	c.gui.Parent = me
	local plrs = c.game:GetService("Players")
	plrs._x.LocalPlayer = me
	plrs._x.GetPlayerByUserId = function(_, other)
		for _, o in clients do
			if o.id == other and o.online then
				return o.seen
			end
		end
		return nil
	end
	c.game:GetService("RunService")._x.BindToRenderStep = function(_, n, p, f)
		assert(type(p) == "number")
		c.render[n] = f
	end
	c.game:GetService("TweenService")._x.Create = function(_, o, _, goal)
		local s = M.signal()
		return {
			Completed = s,
			Play = function()
				for k, v in goal do
					if not o._dead then
						o[k] = v
					end
				end
			end,
		}
	end
	local cas = c.game:GetService("ContextActionService")
	cas._x.BindAction = function(_, n, f, t, ...)
		assert(type(t) == "boolean")
		for _, x in { ... } do
			assert(typeof(x) == "EnumItem")
		end
		c.acts[n] = f
	end
	cas._x.SetTitle = function(_, n)
		assert(c.acts[n])
	end
	cas._x.SetPosition = function(_, n, u)
		assert(c.acts[n] and typeof(u) == "UDim2")
	end
	c.uis = c.game:GetService("UserInputService")
	c.uis._x.IsKeyDown = function(_, k)
		return c.space and k == Enum.KeyCode.Space
	end
	c.uis._x.IsGamepadButtonDown = function()
		return false
	end
	c.game:GetService("StarterGui")._x.SetCoreGuiEnabled = function() end
	local net = inst("Folder")
	net.Name = "Net"
	net.Parent = c.game:GetService("ReplicatedStorage")
	for _, r in server.game:GetService("ReplicatedStorage"):FindFirstChild("Net"):GetChildren() do
		local mine = inst(r._c)
		mine.Name = r.Name
		mine.Parent = net
		mine._x.FireServer = function(_, ...)
			post(r._c == "RemoteEvent", function(...)
				if c.online then
					r.OnServerEvent:Fire(c.seen, ...)
				end
			end, ...)
		end
		c.remotes[r.Name] = mine
	end
	-- the player's own copy of the room, to compare with the server's
	local Sync = c.need("Sync")
	local apply = Sync.apply
	Sync.apply = function(sim, data)
		c.sim = sim
		sent.bytes += buffer.len(data)
		return apply(sim, data)
	end
	table.insert(clients, c)
	c.start()
	return c
end
local function leave(c)
	c.online = false
	table.remove(clients, table.find(clients, c))
	serverPlayers.PlayerRemoving:Fire(c.seen)
	c.seen.Parent = nil
end

-- ---------- reading the screen ----------
local function dump(c, name: string)
	if not TAG or TAG == "" then
		return
	end
	local out = {}
	local function rect(o, px, py, pw, ph, scale)
		for _, k in o._k do
			if k:IsA("GuiObject") and k.Visible ~= false then
				local u = k:FindFirstChildOfClass("UIScale")
				local own = if u then u.Scale else 1
				local size, pos, anchor = k.Size, k.Position or rbx.UDim2.new(), k.AnchorPoint or rbx.Vector2.new()
				local w, h =
					(size.X.Scale * pw + size.X.Offset * scale) * own, (size.Y.Scale * ph + size.Y.Offset * scale) * own
				local x, y =
					px + pos.X.Scale * pw + pos.X.Offset * scale - anchor.X * w,
					py + pos.Y.Scale * ph + pos.Y.Offset * scale - anchor.Y * h
				local stroke, bg = k:FindFirstChildOfClass("UIStroke"), k.BackgroundColor3
				local r = {
					c = k._c,
					n = k.Name,
					x = x,
					y = y,
					w = w,
					h = h,
					z = k.ZIndex or 1,
					bt = k.BackgroundTransparency or 0,
					bg = if bg then { bg.R, bg.G, bg.B } else { 0.6, 0.6, 0.6 },
				} :: any
				if stroke then
					r.st = { stroke.Color.R, stroke.Color.G, stroke.Color.B }
					r.stw = stroke.Thickness
				end
				if k:IsA("TextLabel") or k:IsA("TextButton") then
					local tc = k.TextColor3
					r.text, r.ts, r.tc =
						k.Text, (k.TextSize or 14) * scale * own, if tc then { tc.R, tc.G, tc.B } else { 0, 0, 0 }
					r.xa, r.ya = tostring(k.TextXAlignment), tostring(k.TextYAlignment)
				end
				table.insert(out, r)
				rect(k, x, y, w, h, scale * own)
			end
		end
	end
	rect(c.gui:FindFirstChild("Hud"), 0, 0, VX, VY - 36, 1)
	fs.writeFile(
		"/tmp/ui_" .. TAG .. "_" .. name .. ".json",
		serde.encode("json", { w = VX, h = VY - 36, items = out })
	)
end
local dumped = {}
local function once(c, name: string)
	if not dumped[name] then
		dumped[name] = true
		dump(c, name)
	end
end

local function menu(c)
	local list, title, panel = {}, "", c.gui:FindFirstChild("Hud"):FindFirstChild("Panel")
	if not panel or panel.Visible == false then
		return list, title, title
	end
	local all = ""
	for _, d in panel:GetDescendants() do
		if d._c == "TextButton" then
			table.insert(list, d)
		elseif d._c == "TextLabel" then
			if title == "" then
				title = d.Text
			end
			all ..= d.Text .. "\n"
		end
	end
	return list, title, all
end
local function press(b)
	b._s.Activated:Fire()
end
local function key(c, name: string, state: string?)
	c.acts[name](name, (Enum.UserInputState :: any)[state or "Begin"])
end

-- ---------- one bot ----------
local Enemies, Config = server.need("Enemies"), server.need("Config")
local results = { wins = 0, deaths = 0, revived = 0, outs = 0, together = 0, rooms = 0, spread = 0 }
local finished, over = 0, false
local DOOR = 25

local function useMenu(c, buttons, title: string, all: string)
	once(c, (title:gsub("%W", "")))
	if frames % 20 ~= 0 then
		return
	end
	if title == "Pick a spell" then
		c.picks += 1
		press(buttons[math.random(#buttons)])
	elseif title == "Build your wands" then -- shuffle a few cards, then press Done
		c.edits += 1
		if c.edits % 9 == 0 then
			for _, b in buttons do
				if b.Text == "Done" then
					press(b)
					break
				end
			end
		else
			press(buttons[math.random(#buttons - 1)])
		end
		if c.edits % 9 == 5 then
			once(c, "edit")
		end
	elseif title:match("^Floor %d+ cleared") then
		press(buttons[1])
	elseif title:match("^Checkpoint") then
		for _, b in buttons do
			if b.Text == "Return to Sanctuary" then
				press(b)
			end
		end
	elseif all:find("Your group is still climbing", 1, true) then -- wait for the others here
	elseif not over then
		over = true
		finished += 1
		if title == "Back in the Sanctuary" then
			results.wins += 1
		else
			assert(title == (if #clients > 1 then "Everyone is down" else "You died"), title)
			results.deaths += 1
			print("DEATH", all:match("\n(.-)\n"))
		end
		press(buttons[1])
	end
end

local roomStart = 0
local function walk(c)
	local s, p = c.sim, c.root.CFrame.Position
	local function fits(x, y, z)
		return Enemies.fits(s, x, y, z, 0.9, 5)
	end
	local me = world.players[c.id]
	local up = me ~= nil and me.state == "up"
	local near, nd, alive = nil, 1e9, 0
	for _, e in world.enemies do
		if e.hp > 0 then
			alive += 1
			local d = math.sqrt((e.x - p.X) ^ 2 + (e.z - p.Z) ^ 2)
			if d < nd and s:clearLine(p.X, p.Y + 1.5, p.Z, e.x, e.y + 2, e.z) then
				near, nd = e, d
			end
		end
	end
	-- A teammate who is down comes first.
	local fallen = nil
	for _, b in world.order do
		if up and b ~= me and b.state == "down" then
			fallen = b
		end
	end
	if (fallen ~= nil) ~= (c.using == true) then
		c.using = fallen ~= nil
		key(c, "Use", if fallen then "Begin" else "End")
	end
	c.turn -= DT
	if c.turn <= 0 then
		c.turn = 1
		c.strafe = -c.strafe
		c.space = math.random() < 0.25
		if math.random() < 0.3 then
			key(c, "Swap")
		end
	end
	local mx, mz = c.strafe * 0.7, 0
	if near then
		local ux, uz = (near.x - p.X) / nd, (near.z - p.Z) / nd
		if nd < 9 then
			mx -= ux
			mz -= uz
		elseif nd > 20 then
			mx += ux * 0.5
			mz += uz * 0.5
		end
	else
		mz = if p.Z < 25 then 0.7 else -0.7
	end
	if fallen then
		local ux, uz = fallen.x - p.X, fallen.z - p.Z
		local far = math.max(0.01, math.sqrt(ux * ux + uz * uz))
		mx, mz = if far > 4 then ux / far else 0, if far > 4 then uz / far else 0
		if far > 4 and M.clock % 3 > 2 then
			mx, mz = -mz, mx
		end -- around whatever is in the way
	elseif alive == 0 then -- walk to the door, zigzagging now and then to get around things
		local dx = DOOR - p.X
		mx, mz = math.clamp(dx, -1, 1), if math.abs(dx) > 3 and p.Z > 44 then 0 else 1
		if M.clock % 4 > 2.2 and p.Z < 45 then
			mx = if M.clock // 4 % 2 == 0 then 1 else -1
			mz = if M.clock // 8 % 2 == 0 then 0.4 else -0.4
		end
		if math.random() < 0.05 then
			c.space = true
		end
	elseif M.clock - roomStart > 60 then
		mx = math.clamp(DOOR - p.X, -1, 1)
	end
	local speed = (c.hum.WalkSpeed or 0) * DT
	local nx, nz = p.X + mx * speed, p.Z + mz * speed
	if fits(nx, p.Y - 2.95, p.Z) then
		p = V3.new(nx, p.Y, p.Z)
	elseif fits(nx, p.Y - 1.9, p.Z) then
		p = V3.new(nx, p.Y + 1.1, p.Z)
	end
	if fits(p.X, p.Y - 2.95, nz) then
		p = V3.new(p.X, p.Y, nz)
	elseif fits(p.X, p.Y - 1.9, nz) then
		p = V3.new(p.X, p.Y + 1.1, nz)
	end
	local hover = c.root.AssemblyLinearVelocity
	if hover.Y > 1 then
		c.vy = hover.Y
		c.root.AssemblyLinearVelocity = V3.new(0, 0, 0)
	end
	c.vy -= 60 * DT
	local ny = p.Y + c.vy * DT
	if fits(p.X, ny - 3, p.Z) and ny - 3 >= 1 then
		p = V3.new(p.X, ny, p.Z)
		c.hum.FloorMaterial = Enum.Material.Air
	else
		if c.vy <= 0 then
			c.hum.FloorMaterial = Enum.Material.Slate
		end
		c.vy = if c.vy <= 0 and c.space then 22 else 0
	end
	if p.Z > 47.6 then
		p = V3.new(p.X, p.Y, 47.6)
	end
	c.root.CFrame = CF.new(p)
	local eye = p + V3.new(0, 1.5, 0)
	local d = ((if near then V3.new(near.x, near.y + 2 + nd * 0.02, near.z) else V3.new(p.X, p.Y, 60)) - eye).Unit
	c.cam.CFrame = CF.new(eye) * CF.Angles(0, math.atan2(-d.X, -d.Z), 0) * CF.Angles(math.asin(d.Y), 0, 0)
	local want = near ~= nil
	if want ~= c.held then
		c.held = want
		key(c, "Cast", if want then "Begin" else "End")
	elseif want and frames % 30 == 0 then
		key(c, "Cast", "Begin")
	end
end

-- ---------- play ----------
local function sameRoom(c): boolean
	if not c.sim then
		return false
	end
	for i = 0, world.sim.n - 1 do
		if buffer.readu8(world.sim.grid, i) ~= buffer.readu8(c.sim.grid, i) then
			return false
		end
	end
	return true
end
local sturdy = false -- keeps everyone who is standing alive, so stray acid can't change a test
local worst, slowest, checks, lastWorld = 0, 0, 0, nil
local panels = 0
local function frame()
	frames += 1
	M.clock += DT
	if frames % 3000 == 0 then
		print(
			string.format(
				"%d frames %.0fs, climbs %d, room %d",
				frames,
				os.clock() - START,
				finished,
				if world then world.depth else 0
			)
		)
	end
	local waiting = M.waiting
	M.waiting = {}
	for _, co in waiting do
		run(co)
	end
	for i = #delays, 1, -1 do
		if delays[i][1] <= M.clock then
			local f = delays[i][2]
			table.remove(delays, i)
			spawn(f)
		end
	end
	deliverMail()
	if world ~= lastWorld then
		lastWorld = world
		roomStart = M.clock
		over = false
		results.rooms += 1
		for _, c in clients do
			c.entered = false
		end
	end
	for _, c in clients do
		-- the server sees every character a little late
		table.insert(c.trail, c.root.CFrame)
		if #c.trail > LAG then
			c.farRoot.CFrame = table.remove(c.trail, 1)
		end
		if c.sim then
			local buttons, title, all = menu(c)
			if c.idle then
				continue
			end
			if #buttons > 0 then
				useMenu(c, buttons, title, all)
			else
				walk(c)
			end
			if frames == 200 then
				once(c, "play")
			end
			if frames == 200 then
				key(c, "Perf")
			end
			if frames == 400 then
				key(c, "Stress")
			end
			if frames == 270 then
				for _, o in c.gui:GetDescendants() do
					local shown = o:IsA("TextLabel") and o.Text:match("worst (%d+) ms")
					if shown then
						assert(
							shown == "300",
							"the P panel should show the longest frame since it opened, not " .. shown
						)
						panels += 1
					end
				end
			end
			if frames == 520 then
				once(c, "perf")
			end
		end
	end
	-- Count rescues, and players nobody reached in time.
	for _, c in clients do
		local b = world and world.players[c.id]
		if b then
			if b.state == "down" then
				c.down = true
			elseif c.down then
				c.down = false
				if b.state == "up" then
					results.revived += 1
				elseif not world.wiped then
					results.outs += 1
				end
			end
		end
	end
	if sturdy then
		for _, b in world.order do
			if b.state == "up" and b.hp > 0 then
				b.hp = b.maxHp
			end
		end
	end
	local t0 = os.clock()
	server.game:GetService("RunService").Heartbeat:Fire(DT)
	worst = math.max(worst, os.clock() - t0)
	for _, c in clients do
		-- Roblox's camera script locks the mouse every frame, unless the camera is Scriptable. Menus must switch it off.
		c.uis.MouseBehavior = Enum.MouseBehavior.LockCenter
		local t1 = os.clock()
		-- One slow frame before the P panel opens at frame 200, and one after.
		local slow = if frames == 190 then 0.5 elseif frames == 220 then 0.3 else DT
		c.game:GetService("RunService").Heartbeat:Fire(slow)
		for _, f in c.render do
			f(DT)
		end
		slowest = math.max(slowest, os.clock() - t1)
		if c.sim then
			local open = #menu(c) > 0
			assert(
				open == (c.cam.CameraType == Enum.CameraType.Scriptable),
				"only menus should switch the camera script off"
			)
			assert(
				open == (c.uis.MouseBehavior == Enum.MouseBehavior.Default),
				if open then "mouse is locked while a menu is open" else "mouse is free during play"
			)
		end
	end
end

for i = 1, PLAYERS do
	join(-i)
end
while finished < RUNS and frames < 60 * 60 * 25 do
	frame()
end
assert(finished == RUNS, "the bots got stuck: finished " .. finished .. " of " .. RUNS .. " climbs")

local function wait(seconds: number, untilTrue: (() -> boolean)?): boolean
	for _ = 1, math.ceil(seconds / DT) do
		if untilTrue and untilTrue() then
			return true
		end
		frame()
	end
	return untilTrue == nil
end
local function parts(c, folder: string, class: string): number
	local n = 0
	for _, o in c.game:GetService("Workspace"):FindFirstChild(folder):GetChildren() do
		if o:IsA(class) then
			n += 1
		end
	end
	return n
end
-- Stop the world and let the last messages arrive: every screen must match the server.
local function settle(why: string)
	local step = World.step
	World.step = function()
		return {}
	end
	wait(1)
	while M.clock - roomStart < 1 do
		wait(0.5)
	end -- the group may have walked through the door just now
	local alive = 0
	for _, e in world.enemies do
		if e.hp > 0 then
			alive += 1
		end
	end
	for _, c in clients do
		checks += 1
		assert(sameRoom(c), why .. ": player " .. c.id .. " sees a different room than the server")
		assert(parts(c, "Creatures", "Part") == alive * 6, why .. ": player " .. c.id .. " sees the wrong enemies")
	end
	World.step = step
end
local function put(c, x: number, z: number)
	c.root.CFrame = CF.new(x, 4, z)
end
local function killAll()
	for _, e in world.enemies do
		e.hp = 0
	end
end
local function button(c, label: string)
	for _, b in (menu(c)) do
		if b.Text == label then
			press(b)
			return
		end
	end
	error("no button " .. label .. " on " .. select(2, menu(c)))
end
local function finishMenu(c) -- take the first spell if offered, then press Done
	assert(
		wait(5, function()
			return #menu(c) > 0
		end),
		"a menu should open"
	)
	local buttons, title = menu(c)
	assert(title == ("Floor %d cleared"):format(world.depth), title)
	press(buttons[1])
	buttons, title = menu(c)
	if title == "Pick a spell" then
		press(buttons[1])
		buttons, title = menu(c)
	end
	assert(title == "Build your wands", title)
	button(c, "Done")
	wait(0.3)
end
local function cards(id: number): string
	local list = {}
	for _, w in world.players[id].wands do
		for _, card in w.cards do
			table.insert(list, tostring(card))
		end
	end
	return table.concat(list, ",")
end

settle("after playing")
if PLAYERS == 2 then
	-- Two new players, so checkpoints the bots earned don't change what follows.
	leave(clients[2])
	leave(clients[1])
	wait(1)
	store.entries = {}
	local a, b = join(-1), join(-2)
	wait(3)
	-- joining in the middle of a fight, and a full server
	wait(3)
	local late = join(-9)
	assert(
		wait(3, function()
			return late.sim ~= nil and world.players[-9] ~= nil
		end),
		"a late player gets in"
	)
	wait(1)
	settle("late joiner")
	local fourth, fifth = join(-10), join(-11)
	wait(2)
	assert(#world.order == 4 and not fifth.sim, "a fifth player waits")
	leave(late)
	leave(fourth)
	wait(2)
	assert(#world.order == 3 and fifth.sim, "and gets in once someone leaves")
	leave(fifth)
	wait(1)
	settle("after some left")

	-- From here on nobody moves by themselves.
	a.idle, b.idle = true, true
	for _, c in clients do
		key(c, "Cast", "End")
		key(c, "Use", "End")
	end
	local function fresh() -- a new climb, in its first room, with nothing dangerous in it
		for _, body in world.order do -- wands survive a fall, so put the first ones back
			body.wands[1].cards, body.wands[2].cards = { "Spark", "Spark", "Fireball", false }, { "Water", false }
		end
		for _, c in clients do
			if #menu(c) > 0 then
				finishMenu(c)
			end
		end -- loot pauses the room, so nobody can fall
		local old = world
		assert(
			wait(5, function()
				for _, body in world.order do
					body.hp = 0
				end
				return select(2, menu(a)) == "Everyone is down" and select(2, menu(b)) == "Everyone is down"
			end),
			"both see the end"
		)
		press(menu(a)[1])
		assert(
			wait(3, function()
				return world ~= old
			end),
			"either player can start again"
		)
		wait(1.5)
		assert(#menu(b) == 0, "and the other one comes along")
	end

	-- one falls, the other gets them up
	fresh()
	assert(world.depth == 1 and #world.enemies == 3, "the climb starts on floor 1")
	local function calm()
		for _, e in world.enemies do
			e.def = table.clone(e.def)
			e.def.speed, e.def.melee, e.def.shoot, e.def.keep = 0, nil, 1e9, 1
			e.cool = 1e9
		end
		for _, p in world.order do
			if p.state == "up" then
				p.hp, p.burn = 100, 0
			end
		end
	end
	calm()
	put(a, 25, 4)
	put(b, 25, 20)
	wait(0.5)
	world.players[-1].hp = 0
	wait(0.5)
	assert(a.hum.WalkSpeed == 0 and b.hum.WalkSpeed > 0, "only the downed player stops")
	local shotsBefore = world.lastShot
	key(a, "Cast")
	wait(0.5)
	key(a, "Cast", "End")
	assert(world.lastShot == shotsBefore, "a downed player can't cast")
	local function prompt(c)
		local r = c.gui:FindFirstChild("Hud"):FindFirstChild("Hint"):FindFirstChild("Phoenix")
		return if r.Visible then r:FindFirstChild("TextLabel").Text else ""
	end
	assert(prompt(a):find("You're down") and prompt(b) == "", "the prompt shows only when close enough")
	key(b, "Use")
	wait(1)
	assert(world.players[-1].reviveSeconds == 0, "too far to revive")
	put(b, 27, 6)
	wait(1.5)
	assert(prompt(b):find("Hold E to revive Player1"), prompt(b))
	once(b, "revive")
	assert(world.players[-1].reviveSeconds > 1, "reviving")
	wait(2)
	key(b, "Use", "End")
	assert(world.players[-1].state == "up" and world.players[-1].hp == 35, "three seconds later they're up")
	assert(a.hum.WalkSpeed > 0 and prompt(a) == "", "and moving")

	-- loot waits while someone is down after the last kill
	world.players[-1].hp = 0
	killAll()
	wait(3)
	assert(world.cleared and #menu(b) == 0, "no loot while someone is down")
	local newcomer = join(-30)
	newcomer.idle = true
	local looted = false
	newcomer.remotes.Room.OnClientEvent:Connect(function(what)
		looted = looted or what == "loot"
	end)
	wait(1)
	assert(world.players[-30].state == "up" and world.players[-1].state == "down", "a friend joins after the fight")
	key(b, "Use")
	wait(4)
	key(b, "Use", "End")
	assert(world.players[-1].charge == 10, "a revive costs 10 of the 20 charge this floor gave")
	finishMenu(a)
	finishMenu(b)
	assert(not looted and #menu(newcomer) == 0, "no loot, bonus or best time for a fight you missed")
	leave(newcomer)

	-- nobody's wands may stop the clock of a rescue
	local function rescueRuns(why: string)
		local left = world.players[-1].downLeft
		wait(1)
		assert(world.players[-1].downLeft < left - 0.9, why)
		assert(#menu(b) == 0 and b.hum.WalkSpeed > 0, "and b can go and help")
	end
	put(b, 25, 20)
	wait(0.5)
	world.players[-1].hp = 0
	key(b, "Use") -- before b's screen can know that a is down
	key(b, "Use", "End")
	assert(#menu(b) > 0, "the wands open")
	wait(0.5)
	rescueRuns("they close again when the server says no")
	key(b, "Use")
	key(b, "Use", "End")
	assert(#menu(b) == 0, "the wands don't open while a teammate is down")
	b.remotes.Act:FireServer("edit")
	wait(0.2)
	rescueRuns("a device that asks anyway doesn't stop the clock")
	put(b, 27, 6)
	wait(0.5)
	key(b, "Use")
	wait(3.5)
	key(b, "Use", "End")
	assert(world.players[-1].state == "up", "a is back up")

	-- changing a wand: the last card of the first wand is empty, so move a card there
	local before = cards(-1)
	key(a, "Use")
	key(a, "Use", "End")
	for _, i in { 1, 4 } do
		local slots = {}
		for _, d in (menu(a)) do
			if d.Text == "" then
				table.insert(slots, d)
			end
		end
		press(slots[i])
	end
	for _, d in (menu(a)) do
		if d.Text == "Done" then
			press(d)
		end
	end
	wait(0.5)
	assert(cards(-1) == "false,Spark,Fireball,Spark,Water,false", "wand edits reach the server: " .. cards(-1))

	-- cheating with wands
	before = cards(-1)
	local act = a.remotes.Act
	local w1 = { false, "Spark", "Fireball", "Spark" }
	for _, bad in
		{
			{ { { "Blast", "Blast", "Blast", "Blast" }, { "Water", false } }, {} },
			{ { w1 }, {} },
			{ "x", 5 },
			{ { w1, { "Water", 7 } }, { true } },
			{ { w1, { "Water", false } }, { "Blast", "Blast" } },
		}
	do
		act:FireServer("gear", bad[1], bad[2])
	end
	for _, odd in { "pick", "nonsense", 5, "again" } do
		act:FireServer(odd, 99)
	end
	a.remotes.Aim:FireServer("x", 1, 2, 3, 4)
	wait(0.5)
	assert(cards(-1) == before, "players can't make up cards: " .. cards(-1))

	-- one player at a door, the other busy with their wands
	local here = world
	put(a, DOOR, 47)
	key(b, "Use")
	key(b, "Use", "End")
	wait(20)
	assert(world == here, "the group waits")
	local was = cards(-2)
	for _, i in { 2, 3 } do -- swap two cards without pressing Done
		local slots = {}
		for _, d in (menu(b)) do
			if d.Text == "" then
				table.insert(slots, d)
			end
		end
		press(slots[i])
	end
	assert(
		wait(15, function()
			return world ~= here
		end),
		"but not forever"
	)
	wait(2)
	assert(world.depth == 2 and #menu(b) == 0, "both are in room 2")
	assert(cards(-2) ~= was, "and half-finished wand edits are kept")
	assert(world.players[-1].z < 12 and world.players[-2].z < 12, "both start at the entrance")

	-- both at the door: no waiting
	sturdy = true
	local function clearFloor(who)
		calm()
		wait(0.3)
		killAll()
		for _, c in who do
			finishMenu(c)
		end
	end
	local function goOn(who)
		local from = world
		for _, c in who do
			put(c, DOOR, 47)
		end
		assert(
			wait(2, function()
				return world ~= from
			end),
			"the door opens"
		)
		wait(1.5)
	end
	clearFloor({ a, b })
	put(a, DOOR, 47)
	wait(2)
	assert(world.depth == 2, "one at the door isn't enough")
	goOn({ b })
	local clock = b.gui:FindFirstChild("Hud"):FindFirstChild("Top"):FindFirstChild("TextLabel").Text
	assert(
		clock:find("Floor 3") and tonumber(clock:match("0:(%d+)")) <= 1,
		"the clock starts on arrival, not on the walk to the door: " .. clock
	)
	assert(#world.players[-1].wands[1].cards == 5, "floor 2 pays a wand slot")

	-- floor 3: a falls and nobody comes
	calm()
	world.players[-1].hp = 0
	wait(10.5)
	assert(world.players[-1].state == "out" and a.hum.WalkSpeed > 0, "out after 10 seconds, but free to walk around")
	clearFloor({ b })
	assert(#menu(a) == 0, "no loot for someone who is out")
	local late = join(-20)
	wait(2)
	assert(world.players[-20].state == "up", "a friend can join partway up")
	late.idle = true
	goOn({ b, late })
	assert(world.depth == 4 and world.players[-1].state == "out", "and they stay out on the next floor")
	settle("someone is watching")
	clearFloor({ b, late })
	goOn({ b, late })
	assert(world.depth == 5 and world.kind == "Arena", "the boss is on floor 5")
	store.delay = 3
	clearFloor({ b, late })
	local _, title = menu(b)
	assert(title == "Checkpoint 5 secured", title)
	assert(store.entries["Player_-2"].value.checkpoint == 5, "it's stored before the screen says so")
	store.delay = 0.2
	once(b, "checkpoint")
	assert(#menu(late) == 0, "joining late earns no checkpoint")
	button(b, "Keep climbing")
	wait(0.5)
	assert(#menu(b) == 0, "back to the room")
	goOn({ b, late })
	assert(
		world.depth == 6 and world.players[-2].state == "up" and world.players[-2].charge == 100,
		"b goes on to floor 6 with their charge"
	)
	assert(world.players[-20].state == "out" and world.players[-1].state == "out", "the others can't skip there")
	leave(late)

	-- b falls on floor 6: everyone starts where the lowest checkpoint is, with their cards
	local owned = cards(-2)
	world.players[-2].hp = 0
	assert(
		wait(2, function()
			return #menu(a) > 0 and #menu(b) > 0
		end),
		"the climb ends"
	)
	button(b, "Climb again")
	wait(2)
	assert(
		world.depth == 1 and world.players[-1].state == "up" and world.players[-2].state == "up",
		"together again on floor 1"
	)
	assert(cards(-2) == owned and world.players[-2].charge == 0, "cards stay, charge goes")

	-- floors 1 to 5 together, then one returns and the other goes on
	for _ = 1, 4 do
		clearFloor({ a, b })
		goOn({ a, b })
	end
	clearFloor({ a, b })
	button(a, "Return to Sanctuary")
	button(b, "Keep climbing")
	wait(0.5)
	_, title = menu(a)
	assert(title == "Back in the Sanctuary" and world.players[-1].state == "out", title)
	once(a, "home")
	goOn({ b })
	_, title = menu(a)
	assert(world.depth == 6 and title == "Back in the Sanctuary", "still there while the other climbs")
	button(a, "Climb again")
	clearFloor({ b })
	goOn({ b })
	assert(
		world.depth == 7 and world.players[-1].state == "up" and world.players[-1].hp == 100,
		"a rejoins on the next floor"
	)

	-- resetting your character: down, then back at the entrance
	wait(1.5)
	a.farHum.Health = 0
	wait(0.5)
	assert(world.players[-1].state == "down", "resetting puts you down")
	a.farHum.Health = 100
	leave(b) -- the last one standing leaves
	assert(
		wait(1, function()
			return #menu(a) > 0
		end),
		"nobody left standing ends the climb"
	)

	-- coming back: a has checkpoint 5, a longer wand and whatever they picked
	local mine, kept = cards(-1), store.entries["Player_-1"].value
	assert(kept.checkpoint == 5, "the checkpoint was stored when the boss fell")
	leave(a)
	wait(1)
	kept = store.entries["Player_-1"]
	assert(kept.meta.lock == nil, "leaving lets go of the save")
	a = join(-1)
	a.idle = true
	wait(3)
	assert(world.depth == 6 and world.players[-1].state == "up", "back above their own checkpoint")
	assert(cards(-1) == mine, "with the same wands: " .. cards(-1))
	assert(world.players[-1].charge == 0, "but without their charge")

	-- leaving with a spell still to pick, and a bag of more than 200
	killAll()
	assert(
		wait(5, function()
			return #menu(a) > 0
		end),
		"loot"
	)
	leave(a)
	wait(1)
	local bag = store.entries["Player_-1"].value.bag
	assert(#bag == #kept.value.bag + 1, "the first of the three is theirs")
	assert(store.entries["Player_-1"].value.materials >= kept.value.materials, "and the materials")
	for _ = 1, 300 do
		table.insert(bag, "Oil")
	end
	a = join(-1)
	a.idle = true
	wait(3)
	world.cleared = true
	local swapped = {}
	for i, w in world.players[-1].wands do
		swapped[i] = table.clone(w.cards)
	end
	swapped[2][2], bag[#bag] = "Oil", swapped[2][2]
	local newBag = {}
	for _, id in bag do
		if id then
			table.insert(newBag, id)
		end
	end
	a.remotes.Act:FireServer("gear", swapped, newBag)
	wait(0.5)
	assert(world.players[-1].wands[2].cards[2] == "Oil", "a huge bag still works: " .. cards(-1))

	-- a server that closes saves everyone
	spawn(shutdown)
	wait(1)
	assert(store.entries["Player_-1"].value.wands[2].cards[2] == "Oil", "the shutdown saved the edit")
	assert(store.entries["Player_-1"].meta.lock == nil, "and let go")
	leave(a)
	wait(1)

	-- no save, no game: better than starting over by surprise
	local before = store.entries["Player_-1"]
	store.fail = function()
		return true
	end
	a = join(-1)
	wait(20)
	assert(not a.sim and a.kicked and a.kicked:find("Nothing is lost"), "they hear why")
	leave(a)
	wait(1)
	assert(store.entries["Player_-1"] == before, "and the save is untouched")
	store.fail = nil

	-- gone before their save arrived
	store.delay = 2
	a = join(-1)
	wait(1)
	leave(a)
	wait(6)
	assert(store.entries["Player_-1"].meta.lock == nil, "nothing stays locked")
	assert(store.entries["Player_-1"].value.checkpoint == 5, "or gets lost")
	print("co-op situations fine")
end
assert(frames < 270 or panels > 0, "nobody got a P panel reading")
print(
	string.format(
		"%dx%d players=%d frames=%d climbs=%d wins=%d deaths=%d floors=%d revived=%d out=%d game-minutes=%.1f cells=%.1f KB/s each, worst frames: server %.1f ms, player %.1f ms, %d room checks, real=%.0fs",
		VX,
		VY,
		PLAYERS,
		frames,
		finished,
		results.wins,
		results.deaths,
		results.rooms,
		results.revived,
		results.outs,
		M.clock / 60,
		sent.bytes / 1000 / M.clock / PLAYERS,
		worst * 1000,
		slowest * 1000,
		checks,
		os.clock() - START
	)
)
