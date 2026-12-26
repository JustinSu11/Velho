-- Builds floor 1 as its own place, to walk around in Studio.
-- Run in the project folder: lune run maps/floor1/place [out.rbxl]
local fs = require("@lune/fs")
local process = require("@lune/process")
local roblox = require("@lune/roblox")
local serde = require("@lune/serde")
local Instance, CFrame, Vector3, Color3, Enum =
	roblox.Instance, roblox.CFrame, roblox.Vector3, roblox.Color3, roblox.Enum

local OUT = process.args[1] or "Floor1.rbxl"
local layout = serde.decode("json", fs.readFile("maps/floor1/layout.json"))
local palette = serde.decode("json", fs.readFile("maps/floor1/palette.json"))

local place = Instance.new("DataModel")
local workspace = place:GetService("Workspace")
workspace.StreamingEnabled = false
local map = Instance.new("Folder")
map.Name = "Floor1"
map.Parent = workspace

local SMALL = 4 -- tier of grass, rocks and jars: you walk through them and they cast no shadow
local SOFT =
	{ water = true, vine = true, grass_tuft = true, leaf = true, leaf_light = true, flower = true, flower_b = true }
local TILT = CFrame.Angles(0, 0, math.pi / 2) -- a Roblox cylinder lies on its side

local function part(size, cframe, parent)
	local p = Instance.new("Part")
	p.Size, p.CFrame, p.Anchored = size, cframe, true
	p.TopSurface, p.BottomSurface = Enum.SurfaceType.Smooth, Enum.SurfaceType.Smooth
	p.Parent = parent
	return p
end

local count = 0
for index, item in layout.items do
	local name, tier, scale = item[1], item[2], item[3]
	local at = CFrame.new(table.unpack(item, 4, 15))
	local group = Instance.new("Model")
	group.Name = name
	local shade = 0.94 + (index * 7 % 13) / 100 -- copies differ a little, like in the pictures
	for _, shape in layout.kit[name] do
		local look = palette[shape[5]]
		local size = Vector3.new(shape[2], shape[3], shape[4]) * scale
		local cframe = at
			* (
				CFrame.new(shape[6] * scale, shape[7] * scale, shape[8] * scale)
				* CFrame.new(0, 0, 0, table.unpack(shape, 9, 17))
			)
		local round = shape[1] == "c"
		local p = part(
			if round then Vector3.new(size.Y, size.X, size.Z) else size,
			if round then cframe * TILT else cframe,
			group
		)
		if round then
			p.Shape = Enum.PartType.Cylinder
		end
		local c = Color3.fromHex(look[1])
		p.Name, p.Material = shape[5], Enum.Material[look[2]]
		p.Color = if look[3] > 0
			then c
			else Color3.new(math.min(1, c.R * shade), math.min(1, c.G * shade), math.min(1, c.B * shade))
		p.CanCollide = tier ~= SMALL and not SOFT[shape[5]]
		-- The ceiling lets the sun through, so the floor under it isn't dark.
		p.CastShadow = tier ~= SMALL and cframe.Position.Y < 112
		if shape[5] == "water" then
			p.Transparency = 0.25
		end
		local door = shape[5] == "door" and size.X > 15 -- one light for the whole doorway
		if shape[5] == "lamp" or door then
			local light = Instance.new("PointLight")
			light.Color, light.Range, light.Brightness = c, if door then 26 else 18, if door then 0.5 else 1
			light.Parent = p
		end
		count += 1
	end
	group.Parent = map
end

-- Nobody falls out through the arches.
local BAYS, RADIUS = 28, 167
for i = 1, BAYS do
	local wall = part(
		Vector3.new(2 * RADIUS * math.tan(math.pi / BAYS) + 1, 130, 2),
		CFrame.new(25, 60, 13) * CFrame.Angles(0, i * 2 * math.pi / BAYS, 0) * CFrame.new(0, 0, RADIUS),
		map
	)
	wall.Name, wall.Transparency, wall.CastShadow = "Barrier", 1, false
end

local spawn = Instance.new("SpawnLocation")
spawn.Size, spawn.CFrame = Vector3.new(8, 1, 6), CFrame.new(25, 23, -138) * CFrame.Angles(0, math.pi, 0) -- facing the Great Stair
spawn.Anchored, spawn.CanCollide, spawn.Transparency, spawn.Duration = true, false, 1, 0
spawn.Parent = workspace

local lighting = place:GetService("Lighting")
lighting.ClockTime, lighting.GeographicLatitude = 9.6, 20
lighting.Brightness, lighting.EnvironmentDiffuseScale, lighting.EnvironmentSpecularScale = 2.6, 0.6, 0.3
lighting.Ambient, lighting.OutdoorAmbient = Color3.fromRGB(120, 112, 104), Color3.fromRGB(150, 145, 140)
lighting.ColorShift_Top, lighting.GlobalShadows = Color3.fromRGB(255, 226, 176), true
local air = Instance.new("Atmosphere")
air.Density, air.Offset, air.Haze, air.Glare = 0.24, 0.1, 1.4, 0
air.Color, air.Decay = Color3.fromHex("#E9D9BC"), Color3.fromHex("#B79C78")
air.Parent = lighting

local player = place:GetService("StarterPlayer")
player.CharacterWalkSpeed = 18 -- same as the game
fs.writeFile(OUT, roblox.serializePlace(place))
print(OUT, count .. " parts")
