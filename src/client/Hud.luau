--!nonstrict
-- Everything on screen: bars, wand slots, and the reward / wand / end panels.
local GuiService = game:GetService("GuiService")
local Input = game:GetService("UserInputService")
local TweenService = game:GetService("TweenService")
local Wand = require(game:GetService("ReplicatedStorage").Game.Wand)
local Hud = {}

local INK, PANEL, TEXT, DIM =
	Color3.fromRGB(16, 14, 22), Color3.fromRGB(34, 30, 46), Color3.fromRGB(240, 236, 228), Color3.fromRGB(176, 170, 186)
local GOLD = Color3.fromRGB(255, 205, 100)
local MOVE = TweenInfo.new(0.2, Enum.EasingStyle.Quad, Enum.EasingDirection.Out) -- the one UI timing

local gui: ScreenGui
local scales = {}
local ui = {} :: any

local function gamepad()
	return Input.PreferredInput == Enum.PreferredInput.Gamepad
end

local function keyLabel(code: Enum.KeyCode, fallback: string)
	local label = Input:GetStringForKeyCode(code):gsub("^Button", "")
	return if label == "" then fallback else label
end

local function controls()
	if gamepad() then
		return {
			cast = keyLabel(Enum.KeyCode.ButtonR2, "R2"),
			hover = keyLabel(Enum.KeyCode.ButtonA, "A"),
			swap = keyLabel(Enum.KeyCode.ButtonY, "Y"),
			use = keyLabel(Enum.KeyCode.ButtonX, "X"),
		}
	elseif Input.TouchEnabled then
		return { touch = true, cast = "Cast", hover = "Jump", swap = "Swap", use = "Use" }
	end
	return { cast = "Click", hover = "Space", swap = "1 / 2", use = "E" }
end

local keys = controls()
local function swapHint()
	return if keys.touch then "Tap Swap" else keys.swap .. " to swap"
end
function Hud.controls()
	return keys
end

-- Give the D-pad a starting point, even when the controller joins mid-menu.
local function focus(button: GuiButton)
	ui.focus = button
	if gamepad() then
		GuiService.SelectedObject = button
	end
end

local function make(class: string, parent: Instance?, props): any
	local o = Instance.new(class) :: any
	if o:IsA("GuiObject") then
		o.BorderSizePixel = 0
	end
	for k, v in props do
		o[k] = v
	end
	o.Parent = parent
	return o
end
local function round(o, px: number)
	make("UICorner", o, { CornerRadius = UDim.new(0, px) })
end
local function text(parent, str: string, size: number, props)
	local o = make("TextLabel", parent, {
		BackgroundTransparency = 1,
		Font = Enum.Font.GothamBold,
		Text = str,
		TextSize = size,
		TextColor3 = TEXT,
		TextWrapped = true,
	})
	for k, v in props do
		o[k] = v
	end
	return o
end
-- A holder that scales with the screen around its own anchor point.
local function group(name: string, anchor: Vector2, pos: UDim2, size: UDim2)
	local f = make(
		"Frame",
		gui,
		{ Name = name, BackgroundTransparency = 1, AnchorPoint = anchor, Position = pos, Size = size }
	)
	table.insert(scales, make("UIScale", f, {}))
	return f
end

local function bar(parent, y: number, color: Color3, label: string)
	local back = make(
		"Frame",
		parent,
		{ Position = UDim2.fromOffset(0, y), Size = UDim2.fromOffset(250, 22), BackgroundColor3 = INK }
	)
	round(back, 6)
	local fill = make("Frame", back, { Size = UDim2.fromScale(1, 1), BackgroundColor3 = color })
	round(fill, 6)
	local t = text(back, label, 15, {
		Size = UDim2.new(1, -12, 1, 0),
		Position = UDim2.fromOffset(8, 0),
		TextXAlignment = Enum.TextXAlignment.Left,
		TextStrokeTransparency = 0.5,
	})
	return { fill = fill, label = t, name = label }
end

local function card(parent, id: any, size: UDim2, detail: boolean)
	local c = if id then Wand.Cards[id] else nil
	local b = make("TextButton", parent, {
		Size = size,
		BackgroundColor3 = if c then PANEL:Lerp(c.color, 0.18) else INK,
		AutoButtonColor = c ~= nil,
		Text = "",
		Modal = false,
	})
	round(b, 8)
	make("UIStroke", b, {
		Color = if c then c.color else Color3.fromRGB(80, 74, 96),
		Thickness = 2,
		ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
	})
	if c then
		if detail then
			text(b, c.name, 22, {
				Size = UDim2.new(1, -20, 0, 28),
				Position = UDim2.fromOffset(10, 12),
				TextColor3 = c.color:Lerp(Color3.new(1, 1, 1), 0.35),
			})
			text(
				b,
				(if c.kind == "helper" then "HELPER" else "SPELL") .. "  ·  " .. c.mana .. " mana",
				15,
				{ Size = UDim2.new(1, -20, 0, 20), Position = UDim2.fromOffset(10, 42), TextColor3 = DIM }
			)
			text(b, c.text, 17, {
				Size = UDim2.new(1, -24, 0, 100),
				Position = UDim2.fromOffset(12, 72),
				Font = Enum.Font.GothamMedium,
				TextYAlignment = Enum.TextYAlignment.Top,
			})
		else
			text(b, c.name, 16, { Size = UDim2.new(1, -8, 0, 40), Position = UDim2.fromOffset(4, 8) })
			text(
				b,
				tostring(c.mana),
				15,
				{ Size = UDim2.new(1, -8, 0, 18), Position = UDim2.new(0, 4, 1, -24), TextColor3 = DIM }
			)
		end
	end
	return b
end

-- Anchor to the HUD safe area. Roblox's built-in jump target occupies
-- the lower right corner and grows from 70 to 120 pixels on tablets.
function Hud.touch(cast, use, swap)
	local function action(name: string, hold)
		local b = make("TextButton", ui.actions, {
			Name = name,
			Text = name,
			TextSize = 16,
			Font = Enum.Font.GothamBold,
			TextColor3 = if name == "Cast" then INK else TEXT,
			BackgroundColor3 = if name == "Cast" then GOLD else PANEL,
			AnchorPoint = Vector2.new(0.5, 0.5),
			Selectable = false,
		})
		round(b, 64)
		if not hold then
			b.Activated:Connect(swap)
			return b
		end
		-- Follow this finger until release, even if it slides outside the button.
		local finger: InputObject? = nil
		b.InputBegan:Connect(function(input: InputObject)
			if
				input.UserInputType ~= Enum.UserInputType.Touch
				or input.UserInputState ~= Enum.UserInputState.Begin
				or finger
			then
				return
			end
			finger = input
			local connection: RBXScriptConnection
			connection = input:GetPropertyChangedSignal("UserInputState"):Connect(function()
				local state = input.UserInputState
				if state == Enum.UserInputState.End or state == Enum.UserInputState.Cancel then
					connection:Disconnect()
					finger = nil
					hold(name, state)
				end
			end)
			hold(name, Enum.UserInputState.Begin)
		end)
		return b
	end

	local shoot, change, interact = action("Cast", cast), action("Swap", nil), action("Use", use)
	local function layout()
		local v = gui.AbsoluteSize
		local small = math.min(v.X, v.Y) <= 500
		local d = if small then 60 else 82
		for _, b in { shoot, change, interact } do
			b.Size = UDim2.fromOffset(d, d)
		end
		shoot.Position = if small then UDim2.new(1, -136, 1, -55) else UDim2.new(1, -222, 1, -136)
		change.Position = if small then UDim2.new(1, -136, 1, -128) else UDim2.new(1, -222, 1, -236)
		interact.Position = if small then UDim2.new(1, -60, 1, -128) else UDim2.new(1, -118, 1, -262)
	end
	gui:GetPropertyChangedSignal("AbsoluteSize"):Connect(layout)
	layout()
end

function Hud.start(playerGui: Instance)
	gui = make(
		"ScreenGui",
		playerGui,
		{ Name = "Hud", ResetOnSpawn = false, ZIndexBehavior = Enum.ZIndexBehavior.Sibling }
	)

	ui.vitals = group("Vitals", Vector2.zero, UDim2.fromOffset(16, 12), UDim2.fromOffset(250, 112))
	ui.hp = bar(ui.vitals, 0, Color3.fromRGB(205, 60, 70), "Health")
	ui.mana = bar(ui.vitals, 28, Color3.fromRGB(80, 120, 230), "Mana")
	ui.hover = bar(ui.vitals, 56, Color3.fromRGB(120, 200, 190), "Hover")
	ui.stain = text(ui.vitals, "", 20, {
		Position = UDim2.fromOffset(0, 84),
		Size = UDim2.fromOffset(250, 26),
		TextXAlignment = Enum.TextXAlignment.Left,
		TextStrokeTransparency = 0.3,
	})

	ui.top = group("Top", Vector2.new(0.5, 0), UDim2.new(0.5, 0, 0, 12), UDim2.fromOffset(460, 54))
	ui.room = text(ui.top, "", 20, { Size = UDim2.new(1, 0, 0, 26), TextStrokeTransparency = 0.5 })
	ui.left = text(ui.top, "", 16, {
		Size = UDim2.new(1, 0, 0, 22),
		Position = UDim2.fromOffset(0, 28),
		TextColor3 = DIM,
		TextStrokeTransparency = 0.5,
	})

	ui.wand = group("Wand", Vector2.new(0.5, 1), UDim2.new(0.5, 0, 1, -14), UDim2.fromOffset(600, 96))
	ui.hintBox = group("Hint", Vector2.new(0.5, 1), UDim2.new(0.5, 0, 1, -140), UDim2.fromOffset(620, 50))
	ui.hint = text(ui.hintBox, "", 18, { Size = UDim2.fromScale(1, 1), TextStrokeTransparency = 0.4 })
	ui.rescue = make("Frame", ui.hintBox, {
		Name = "Phoenix",
		Position = UDim2.fromOffset(50, 0),
		Size = UDim2.fromOffset(520, 50),
		BackgroundColor3 = INK,
		Visible = false,
	})
	round(ui.rescue, 8)
	ui.prompt = text(ui.rescue, "", 18, { Size = UDim2.new(1, -16, 0, 36), Position = UDim2.fromOffset(8, 0) })
	local track = make(
		"Frame",
		ui.rescue,
		{ BackgroundColor3 = PANEL, Position = UDim2.fromOffset(12, 36), Size = UDim2.new(1, -24, 0, 6) }
	)
	ui.progress = make("Frame", track, { Name = "Progress", BackgroundColor3 = GOLD, Size = UDim2.fromScale(0, 1) })
	ui.perfBox = group("Perf", Vector2.new(1, 0), UDim2.new(1, -12, 0, 12), UDim2.fromOffset(250, 90))
	ui.perf = text(ui.perfBox, "", 14, {
		Size = UDim2.fromScale(1, 1),
		Font = Enum.Font.Code,
		TextColor3 = DIM,
		TextXAlignment = Enum.TextXAlignment.Right,
		TextYAlignment = Enum.TextYAlignment.Top,
		TextStrokeTransparency = 0.5,
	})
	ui.cross = make("Frame", gui, {
		AnchorPoint = Vector2.new(0.5, 0.5),
		Position = UDim2.fromScale(0.5, 0.5),
		Size = UDim2.fromOffset(6, 6),
		BackgroundColor3 = TEXT,
	})
	round(ui.cross, 3)
	ui.hurt = make("Frame", gui, {
		Size = UDim2.fromScale(1, 1),
		BackgroundColor3 = Color3.fromRGB(200, 20, 30),
		BackgroundTransparency = 1,
		ZIndex = 0,
	})
	local cover, offset = UDim2.new(1, 0, 1, 80), UDim2.fromOffset(0, -60)
	ui.actions = make("Frame", gui, {
		Name = "Actions",
		Size = UDim2.fromScale(1, 1),
		BackgroundTransparency = 1,
		Visible = Input.TouchEnabled == true and not gamepad(),
	})
	ui.shade = make("TextButton", gui, {
		Selectable = false,
		Size = cover,
		Position = offset,
		BackgroundColor3 = INK,
		BackgroundTransparency = 0.35,
		Text = "",
		AutoButtonColor = false,
		Modal = true,
		Visible = false,
		ZIndex = 5,
	})
	ui.panel = group("Panel", Vector2.new(0.5, 0.5), UDim2.fromScale(0.5, 0.5), UDim2.fromOffset(880, 456))
	ui.panel.ZIndex = 6
	ui.panel.SelectionGroup = true
	ui.panel.Visible = false
	ui.black = make(
		"Frame",
		gui,
		{ Size = cover, Position = offset, BackgroundColor3 = Color3.new(), BackgroundTransparency = 1, ZIndex = 20 }
	)

	local function rescale()
		local v = gui.AbsoluteSize
		if not v or v.X <= 0 or v.Y <= 0 then
			v = (workspace.CurrentCamera :: Camera).ViewportSize
		end
		local s = math.clamp(math.min(v.X / 1280, v.Y / 720), 0.7, 1.6)
		for _, u in scales do
			u.Scale = s
		end
		-- Core UI and notches can leave less space than the camera's viewport.
		ui.panel.UIScale.Scale = math.min(s, (v.X - 8) / 880, (v.Y - 8) / 456)
		local compact = v.X < 760
		ui.top.Position = if compact then UDim2.new(0.5, 65, 0, 12) else UDim2.new(0.5, 0, 0, 12)
		ui.perfBox.Position = UDim2.new(1, -12, 0, if compact then 56 else 12)
		local safe = if Input.TouchEnabled then (if math.min(v.X, v.Y) <= 500 then 172 else 270) else 12
		local width = math.max(224, v.X - 2 * safe)
		ui.hintBox.Size = UDim2.fromOffset(math.min(620, width / s), 54)
		ui.rescue.Position = UDim2.fromOffset(0, 0)
		ui.rescue.Size = UDim2.fromScale(1, 1)
		ui.wand.UIScale.Scale = math.min(s, width / math.max(1, ui.wandWidth or 1))
		ui.hintBox.Position = UDim2.new(0.5, 0, 1, -math.ceil(96 * ui.wand.UIScale.Scale) - 18) -- always just above the wand
	end
	gui:GetPropertyChangedSignal("AbsoluteSize"):Connect(rescale)
	ui.rescale = rescale
	rescale()
	Input:GetPropertyChangedSignal("PreferredInput"):Connect(function()
		keys = controls()
		if ui.liveHint then
			ui.hint.Text = ui.liveHint()
		end
		ui.actions.Visible = Input.TouchEnabled == true and not gamepad() and not ui.panel.Visible
		if ui.focus then
			if gamepad() then
				GuiService.SelectedObject = ui.focus
			else
				-- Preserve the last D-pad choice, including a card nested in a row.
				-- A player switching back must not accidentally choose Keep climbing.
				local selected = GuiService.SelectedObject
				local ancestor = selected
				while ancestor and ancestor ~= ui.panel do
					ancestor = ancestor.Parent
				end
				if ancestor == ui.panel then
					ui.focus = selected
					GuiService.SelectedObject = nil
				end
			end
		end
		if ui.swap then
			ui.swap.Text = ui.wandName .. swapHint()
		end
	end)
end

function Hud.vitals(body, mana: number, maxMana: number, hover: number, stain: string, tint: Color3)
	for _, row in { { ui.hp, body.hp, body.maxHp }, { ui.mana, mana, maxMana }, { ui.hover, hover * 100, 100 } } do
		row[1].fill.Size = UDim2.fromScale(math.clamp(row[2] / row[3], 0, 1), 1)
		row[1].label.Text = row[1].name .. "  " .. math.max(0, math.ceil(row[2]))
	end
	ui.stain.Text, ui.stain.TextColor3 = stain, tint
end

function Hud.room(title: string, sub: string)
	ui.room.Text, ui.left.Text = title, sub
end
-- Re-render only the current hint on a device switch. A stale tutorial
-- must never replace a newer rescue, reward or spectator message.
function Hud.hint(s: string | (() -> string))
	ui.liveHint = if type(s) == "function" then s else nil
	ui.hint.Text = if type(s) == "function" then s() else s
end
function Hud.perf(s: string)
	ui.perf.Text = s
end

local function clock(seconds: number)
	local whole = math.floor(math.max(0, seconds))
	return ("%d:%02d"):format(whole // 60, whole % 60)
end

-- The server supplies elapsed play time, so loading and menus never add time.
function Hud.floor(floor: number, seconds: number, title: string, remaining: number)
	local left = if remaining == 0
		then "Cleared"
		elseif remaining == 1 then "1 enemy left"
		else remaining .. " enemies left"
	Hud.room(("Floor %d  ·  %s"):format(floor, clock(seconds)), title .. "  ·  " .. left)
end

-- Empty name for a downed local player, nil to restore the usual hint.
-- The rescue window and revive progress (0 to 1) are independent.
function Hud.revive(name: string?, downLeft: number?, fraction: number?, key: string?)
	ui.rescue.Visible, ui.hint.Visible = name ~= nil, name == nil
	if name == nil then
		return
	end
	local action = if name == ""
		then "You're down. An ally can revive you"
		else "Hold " .. (key or "E") .. " to revive " .. name
	ui.prompt.Text = ("%s  ·  %ds left"):format(action, math.ceil(math.max(0, downLeft or 0)))
	ui.progress.Size = UDim2.fromScale(math.clamp(fraction or 0, 0, 1), 1)
end

function Hud.hurt()
	ui.hurt.BackgroundTransparency = 0.7
	TweenService:Create(ui.hurt, MOVE, { BackgroundTransparency = 1 }):Play()
end
function Hud.fade(black: boolean)
	local t = TweenService:Create(ui.black, MOVE, { BackgroundTransparency = if black then 0 else 1 })
	t:Play()
	t.Completed:Wait()
end

-- The wand at the bottom. The next spell to be cast is outlined in gold.
function Hud.wand(wands, active: number)
	for _, c in ui.wand:GetChildren() do
		if not c:IsA("UIScale") then
			c:Destroy()
		end
	end
	local w = wands[active]
	local n = #w.cards
	ui.wandWidth = n * 74
	ui.rescale()
	for i, id in w.cards do
		local b = card(ui.wand, id, UDim2.fromOffset(68, 68), false)
		b.Position = UDim2.new(0.5, (i - 1 - n / 2) * 74 + 3, 1, -70)
		b.Active = false
		b.Selectable = false
		b.AutoButtonColor = false
		b.Name = "Slot" .. i
		if i == w.pointer then
			b.UIStroke.Color = GOLD
			b.UIStroke.Thickness = 4
		end
	end
	ui.wandName = "Wand " .. active .. " of " .. #wands .. "   /   "
	ui.swap = text(
		ui.wand,
		ui.wandName .. swapHint(),
		14,
		{ Size = UDim2.new(1, 0, 0, 18), TextColor3 = DIM, TextStrokeTransparency = 0.5 }
	)
end
-- Cheap update between casts: only move the gold outline.
function Hud.pointer(wand)
	for i, id in wand.cards do
		local b = ui.wand:FindFirstChild("Slot" .. i)
		if b then
			b.UIStroke.Color = if i == wand.pointer
				then GOLD
				elseif id then Wand.Cards[id].color
				else Color3.fromRGB(80, 74, 96)
			b.UIStroke.Thickness = if i == wand.pointer then 4 else 2
		end
	end
end

-- Panels replace the play HUD so nothing shows through on small screens.
local function playHud(on: boolean)
	for _, o in { ui.vitals, ui.top, ui.wand, ui.hintBox, ui.perfBox, ui.cross } do
		o.Visible = on
	end
	ui.shade.Visible, ui.panel.Visible = not on, not on
	ui.actions.Visible = on and Input.TouchEnabled == true and not gamepad()
	if Input.TouchEnabled then
		GuiService.TouchControlsEnabled = on
	end
	if on and ui.focus then
		if GuiService.SelectedObject then
			GuiService.SelectedObject = nil
		end
		ui.focus = nil
	end
end

local function open(title: string, sub: string)
	Hud.revive(nil)
	local scale = ui.panel:FindFirstChildOfClass("UIScale")
	for _, c in ui.panel:GetChildren() do
		if c ~= scale then
			c:Destroy()
		end
	end
	playHud(false)
	text(ui.panel, title, 32, { Size = UDim2.new(1, 0, 0, 36) })
	text(ui.panel, sub, 17, {
		Size = UDim2.new(1, 0, 0, 40),
		Position = UDim2.fromOffset(0, 38),
		TextColor3 = DIM,
		Font = Enum.Font.GothamMedium,
	})
end
function Hud.close()
	playHud(true)
end
local function button(label: string, y: number, fn: () -> ())
	local b = make("TextButton", ui.panel, {
		AnchorPoint = Vector2.new(0.5, 0),
		Position = UDim2.new(0.5, 0, 0, y),
		Size = UDim2.fromOffset(260, 44),
		BackgroundColor3 = GOLD,
		Text = label,
		Font = Enum.Font.GothamBold,
		TextSize = 20,
		TextColor3 = INK,
	})
	round(b, 8)
	b.Activated:Once(fn)
	return b
end

function Hud.reward(ids: { string }, picked: (string) -> ())
	open("Pick a spell", "It goes in your bag. Next you can put it in a wand.")
	local done = false
	for i, id in ids do
		local b = card(ui.panel, id, UDim2.fromOffset(250, 190), true)
		if i == 1 then
			focus(b)
		end
		b.Position = UDim2.new(0.5, (i - 1 - #ids / 2) * 270 + 10, 0, 110)
		b.Activated:Connect(function()
			if not done then
				done = true
				picked(id)
			end
		end)
	end
end

-- Click a card, then click where it should go. They swap places.
function Hud.edit(wands, bag, done: () -> ())
	local held: any = nil
	local function draw(selected, index: number)
		open("Build your wands", "Cards fire left to right. Select a card, then a slot to swap them.")
		local function row(y: number, label: string, list, slots: number)
			text(ui.panel, label, 16, {
				Position = UDim2.fromOffset(20, y),
				Size = UDim2.fromOffset(88, 72),
				TextXAlignment = Enum.TextXAlignment.Left,
				TextColor3 = DIM,
			})
			local holder = make("ScrollingFrame", ui.panel, {
				Position = UDim2.fromOffset(112, y - 4),
				Size = UDim2.fromOffset(756, 88),
				BackgroundTransparency = 1,
				CanvasSize = UDim2.fromOffset(slots * 82 + 8, 0),
				ScrollBarThickness = 4,
				ScrollingDirection = Enum.ScrollingDirection.X,
				Selectable = false,
			})
			for i = 1, slots do
				local b = card(holder, list[i], UDim2.fromOffset(74, 74), false)
				b.Position = UDim2.fromOffset((i - 1) * 82 + 4, 4)
				if selected == list and i == math.min(index, slots) then
					focus(b)
				end
				if held and held.list == list and held.i == i then
					b.UIStroke.Color = GOLD
					b.UIStroke.Thickness = 4
				end
				b.Activated:Connect(function()
					if not held then
						if list[i] then
							held = { list = list, i = i }
						end
					else
						held.list[held.i], list[i] = list[i] or false, held.list[held.i]
						held = nil
						for k = #bag, 1, -1 do
							if not bag[k] then
								table.remove(bag, k)
							end
						end
					end
					draw(list, i)
				end)
			end
		end
		row(86, "Wand 1", wands[1].cards, #wands[1].cards)
		row(178, "Wand 2", wands[2].cards, #wands[2].cards)
		row(270, "Bag", bag, #bag + 1)
		local lines = {}
		for i, w in wands do
			local says = Wand.describe(w)
			table.insert(
				lines,
				"Wand "
					.. i
					.. ":  "
					.. (
						if #says > 0
							then table.concat(says, "   then   ")
							else "can't cast anything. It needs a spell card."
					)
			)
		end
		text(ui.panel, table.concat(lines, "\n"), 15, {
			Position = UDim2.fromOffset(20, 358),
			Size = UDim2.new(1, -40, 0, 46),
			Font = Enum.Font.GothamMedium,
			TextColor3 = GOLD,
		})
		button("Done", 410, done)
	end
	draw(wands[1].cards, 1)
end

function Hud.message(title: string, sub: string, label: string, fn: () -> ())
	open(title, sub)
	focus(button(label, 200, fn))
end

function Hud.results(floor: number, seconds: number, bonus: number, best: number?, done: () -> ())
	open(("Floor %d cleared"):format(floor), "You keep these rewards even if you fall on the next floor.")
	local times = "Clear time  " .. clock(seconds)
	if best then
		times ..= "     ·     Personal best  " .. clock(best)
	end
	text(ui.panel, times, 24, { Position = UDim2.fromOffset(0, 124), Size = UDim2.new(1, 0, 0, 36) })
	local reward = if bonus > 0
		then "+" .. bonus .. (if bonus == 1 then " bonus material" else " bonus materials")
		else "Base reward secured"
	text(
		ui.panel,
		reward,
		22,
		{ Position = UDim2.fromOffset(0, 174), Size = UDim2.new(1, 0, 0, 32), TextColor3 = GOLD }
	)
	focus(button("Continue", 280, done))
end

-- Show only after the server confirms this player's checkpoint. The two
-- buttons share a guard while waiting for the server to change screens.
-- waiting names teammates who are out and can only climb again if the group returns.
function Hud.checkpoint(floor: number, chosen: (boolean) -> (), waiting: string?)
	open(
		("Checkpoint %d secured"):format(floor),
		"You can start at floor " .. (floor + 1) .. " even if you return now."
	)
	local sent = false
	local function choose(climb: boolean)
		if sent then
			return
		end
		sent = true
		chosen(climb)
	end
	focus(button("Keep climbing", 120, function()
		choose(true)
	end))
	text(
		ui.panel,
		"Carry your charge and blessings into the next expedition.",
		17,
		{ Position = UDim2.fromOffset(0, 170), Size = UDim2.new(1, 0, 0, 30) }
	)
	local back = button("Return to Sanctuary", 246, function()
		choose(false)
	end)
	back.BackgroundColor3, back.TextColor3 = PANEL, TEXT
	text(
		ui.panel,
		if waiting
			then waiting .. " can climb again once your whole group returns."
			else "End your streak and regroup in the Sanctuary.",
		17,
		{ Position = UDim2.fromOffset(0, 296), Size = UDim2.new(1, 0, 0, 30) }
	)
end

return Hud
