--!strict
-- WhiteLayerVFX (ModuleScript, ReplicatedStorage)
-- Stacks 4 white flipbook sheets and tints them per element.
--
-- Setup:
--   1. Upload <shape>_glow/_rim/_middle/_core.png
--      (Creator Hub > Decals or Asset Manager).
--   2. Paste the 4 image ids into SHEETS below.
--   3. VFX.play("burst", "fire", workspace.Target.Position)

local Debris = game:GetService("Debris")

local VFX = {}

-- One entry per shape. Ids are placeholders.
local SHEETS = {
	burst = {
		glow = "rbxassetid://0",
		rim = "rbxassetid://0",
		middle = "rbxassetid://0",
		core = "rbxassetid://0",
	},
	slash = {
		glow = "rbxassetid://0",
		rim = "rbxassetid://0",
		middle = "rbxassetid://0",
		core = "rbxassetid://0",
	},
}

-- Same colors the generator previews with.
local ELEMENTS = {
	fire = { "#FF3A00", "#FF7A00", "#FFC23A", "#FFFFFF" },
	lightning = { "#2A4BFF", "#5FB4FF", "#BDE8FF", "#FFFFFF" },
	poison = { "#3D0A6B", "#7A2BD9", "#9CFF3A", "#F4FFE0" },
}

local ORDER = { "glow", "rim", "middle", "core" }
-- glow and core add light; rim and middle are solid
local EMISSION = { glow = 1, rim = 0, middle = 0, core = 1 }

local FRAMES = 16
local FPS = 30
local LIFETIME = FRAMES / FPS

function VFX.addElement(name: string, colors: { string })
	ELEMENTS[name] = colors
end

function VFX.play(shape: string, element: string, position: Vector3,
	size: number?)
	local sheet = SHEETS[shape]
	local colors = ELEMENTS[element]
	assert(sheet, "unknown shape " .. shape)
	assert(colors, "unknown element " .. element)
	local studs = size or 8

	local anchor = Instance.new("Part")
	anchor.Anchored = true
	anchor.CanCollide = false
	anchor.CanQuery = false
	anchor.Transparency = 1
	anchor.Size = Vector3.one
	anchor.Position = position
	anchor.Parent = workspace

	for i, layer in ORDER do
		local e = Instance.new("ParticleEmitter")
		e.Texture = sheet[layer]
		e.FlipbookLayout = Enum.ParticleFlipbookLayout.Grid4x4
		e.FlipbookMode = Enum.ParticleFlipbookMode.OneShot
		e.Lifetime = NumberRange.new(LIFETIME)
		e.Rate = 0
		e.Speed = NumberRange.new(0)
		e.LockedToPart = true
		e.Rotation = NumberRange.new(0)
		e.Size = NumberSequence.new(studs)
		e.Color = ColorSequence.new(Color3.fromHex(colors[i]))
		e.LightEmission = EMISSION[layer]
		e.LightInfluence = 0
		e.ZOffset = i * 0.01 -- glow < rim < middle < core
		e.Parent = anchor
		e:Emit(1)
	end

	-- layer 8 from layered-vfx: light timed to the core
	local light = Instance.new("PointLight")
	light.Color = Color3.fromHex(colors[2])
	light.Range = studs * 2
	light.Brightness = 4
	light.Parent = anchor
	task.delay(LIFETIME * 0.4, function()
		light.Enabled = false
	end)

	Debris:AddItem(anchor, LIFETIME + 0.2)
end

return VFX
