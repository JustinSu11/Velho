--!strict
-- Exercise the real HUD with the repo's Roblox mock. Studio covers actual input routing.
local fs = require("@lune/fs")
local luau = require("@lune/luau")
local rbx = require("@lune/roblox")
local M = require("./mock")
local Wand = require("./load").mod("Wand")
local enum = rbx.Enum

local input = M.inst("UserInputService")
input.TouchEnabled, input.KeyboardEnabled = true, true
input.PreferredInput = enum.PreferredInput.KeyboardAndMouse
input._x.GetStringForKeyCode = function(_, code)
	return code.Name
end
local selection = {}
local services = {
	UserInputService = input,
	GuiService = selection,
	ReplicatedStorage = { Game = { Wand = "Wand" } },
	TweenService = {},
}
local size = rbx.Vector2.new(666, 316) -- iPhone 7 landscape below the Roblox bar
local function create(class: string)
	local object = M.inst(class)
	if class == "TextButton" then
		object._x.InputBegan = M.signal()
	elseif class == "ScreenGui" then
		object.AbsoluteSize = size
	end
	return object
end
local Hud = luau.load(fs.readFile("../src/client/Hud.luau"), {
	injectGlobals = true,
	environment = {
		game = {
			GetService = function(_, name)
				return services[name]
			end,
		},
		require = function(name)
			assert(name == "Wand")
			return Wand
		end,
		Instance = { new = create },
		Enum = enum,
		Color3 = rbx.Color3,
		Vector2 = rbx.Vector2,
		UDim = rbx.UDim,
		UDim2 = rbx.UDim2,
		TweenInfo = {
			new = function()
				return {}
			end,
		},
	},
})()
local player = M.inst("PlayerGui")
Hud.start(player)
local gui = player.Hud
local actions = gui.Actions
local held = {}
local function hold(name, state)
	held[name] = state
end
local swaps = 0
Hud.touch(hold, hold, function()
	swaps += 1
end)
assert(actions.Visible and Hud.controls().use == "Use", "hybrid phone shows touch controls before first tap")
local function checkSize(w, h, jumpX, jumpY, jumpSize)
	gui.AbsoluteSize = rbx.Vector2.new(w, h)
	gui:GetPropertyChangedSignal("AbsoluteSize"):Fire()
	local panel = gui.Panel
	local scale = panel.UIScale.Scale
	assert(panel.Size.X.Offset * scale <= w and panel.Size.Y.Offset * scale <= h, "menu fits safe area")
	for _, b in actions:GetChildren() do
		local x, y = w + b.Position.X.Offset, h + b.Position.Y.Offset
		local half = b.Size.X.Offset / 2
		assert(x + half <= w and y + half <= h and x >= half and y >= half, "touch target is on screen")
		assert(
			x + half <= jumpX or y + half <= jumpY or x - half >= jumpX + jumpSize or y - half >= jumpY + jumpSize,
			"jump covered by " .. b.Name
		)
	end
end
checkSize(666, 316, 571, 226, 70)
checkSize(1023, 710, 853, 500, 120)
local finger = M.inst("InputObject")
finger.UserInputType = enum.UserInputType.Touch
finger.UserInputState = enum.UserInputState.Change
actions.Cast.InputBegan:Fire(finger)
assert(not held.Cast, "a moving thumb sliding over Cast should not fire")
finger.UserInputState = enum.UserInputState.Begin
actions.Cast.InputBegan:Fire(finger)
assert(held.Cast == enum.UserInputState.Begin)
local function change(state)
	finger.UserInputState = state
	finger:GetPropertyChangedSignal("UserInputState"):Fire()
end
change(enum.UserInputState.Change)
assert(held.Cast == enum.UserInputState.Begin, "sliding a finger keeps casting")
change(enum.UserInputState.End)
assert(held.Cast == enum.UserInputState.End)
finger = M.inst("InputObject")
finger.UserInputType = enum.UserInputType.Touch
finger.UserInputState = enum.UserInputState.Begin
actions.Use.InputBegan:Fire(finger)
change(enum.UserInputState.Cancel)
assert(held.Use == enum.UserInputState.Cancel and held.Cast == enum.UserInputState.End)
actions.Swap.Activated:Fire()
assert(swaps == 1)

local wands = { Wand.new(4, { "Spark" }), Wand.new(2, { "Water" }) }
Hud.wand(wands, 1)
Hud.results(1, 40, 2, nil, function() end)
assert(not actions.Visible and selection.TouchControlsEnabled == false, "controls hidden in menus")
local function device(preferred)
	input.PreferredInput = preferred
	input:GetPropertyChangedSignal("PreferredInput"):Fire()
end
Hud.hint(function()
	return Hud.controls().cast
end)
device(enum.PreferredInput.Gamepad)
assert(gui.Hint.TextLabel.Text == "R2")
assert(selection.SelectedObject.Text == "Continue", "switching to gamepad mid-menu")
assert(Hud.controls().use == "X" and Hud.controls().swap == "Y")
local picked
Hud.reward({ "Spark", "Blast" }, function(id)
	picked = id
end)
selection.SelectedObject.Activated:Fire()
assert(picked == "Spark")
Hud.edit(wands, {}, function() end)
local first = selection.SelectedObject
first.Activated:Fire()
assert(first._dead and not selection.SelectedObject._dead, "selection follows redraw")
local second = selection.SelectedObject.Parent:GetChildren()[2]
second.Activated:Fire()
assert(wands[1].cards[2] == "Spark" and selection.SelectedObject.Position == second.Position, "focus follows swap")
-- The mock has no navigation engine. Move selection like the D-pad would,
-- then activate actual HUD buttons while the server's reply is outstanding.
local function panelButton(label: string)
	for _, child in gui.Panel:GetChildren() do
		if child:IsA("TextButton") and child.Text == label then
			return child
		end
	end
	error("missing button " .. label)
end

local function reconnectController()
	local before = selection.SelectedObject
	device(enum.PreferredInput.Touch)
	assert(not selection.SelectedObject and not actions.Visible, "touch clears gamepad focus but stays in menu")
	device(enum.PreferredInput.Gamepad)
	assert(selection.SelectedObject == before, "switching devices changed the pending choice")
end

for _, climb in { true, false } do
	local decisions = {}
	Hud.checkpoint(5, function(value: boolean)
		table.insert(decisions, value)
	end)
	local keep, back = panelButton("Keep climbing"), panelButton("Return to Sanctuary")
	assert(selection.SelectedObject == keep, "checkpoint starts on Keep climbing")
	selection.SelectedObject = if climb then keep else back
	reconnectController()
	selection.SelectedObject.Activated:Fire()
	assert(#decisions == 1 and decisions[1] == climb, "wrong checkpoint choice")
	selection.SelectedObject.Activated:Fire()
	selection.SelectedObject = if climb then back else keep
	selection.SelectedObject.Activated:Fire()
	assert(#decisions == 1, "duplicate or competing checkpoint input reached the server callback")
end
local retries = 0
Hud.message("You died", "Try again", "Climb again", function()
	retries += 1
end)
assert(selection.SelectedObject == panelButton("Climb again"))
reconnectController()
selection.SelectedObject.Activated:Fire()
selection.SelectedObject.Activated:Fire()
assert(retries == 1, "repeated retry must request just one new climb")
Hud.close()
assert(not selection.SelectedObject and not actions.Visible)
device(enum.PreferredInput.Touch)
assert(gui.Hint.TextLabel.Text == "Cast", "switching to touch refreshes the current hint")
Hud.hint("Floor cleared!")
device(enum.PreferredInput.Gamepad)
assert(gui.Hint.TextLabel.Text == "Floor cleared!", "newer hints survive input changes")
device(enum.PreferredInput.Touch)
assert(actions.Visible and selection.TouchControlsEnabled and Hud.controls().swap == "Swap")
