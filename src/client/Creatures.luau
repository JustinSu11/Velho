--!nonstrict
-- Draws enemies as simple blocks, and puts health and stains over enemies and teammates.
local Creatures = {}
local folder = Instance.new("Folder")
folder.Name = "Creatures"
folder.Parent = workspace

local function block(size: Vector3, color: Color3, material: Enum.Material): Part
	local p = Instance.new("Part")
	p.Size, p.Color, p.Material = size, color, material
	p.Anchored, p.CanCollide, p.CanTouch, p.CanQuery, p.CastShadow = true, false, false, false, false
	p.Parent = folder
	return p
end

-- Health bar, stain word and flames.
local function addTag(v, head: BasePart, torso: BasePart, above: number)
	local gui = Instance.new("BillboardGui")
	gui.Size = UDim2.fromOffset(120, 34)
	gui.StudsOffsetWorldSpace = Vector3.new(0, above, 0)
	gui.MaxDistance = 60
	gui.Parent = head
	local back = Instance.new("Frame")
	back.Size, back.Position = UDim2.fromOffset(70, 6), UDim2.new(0.5, -35, 1, -6)
	back.BackgroundColor3, back.BorderSizePixel = Color3.fromRGB(20, 18, 24), 0
	back.Parent = gui
	local bar = Instance.new("Frame")
	bar.Size, bar.BackgroundColor3, bar.BorderSizePixel = UDim2.fromScale(1, 1), Color3.fromRGB(230, 70, 70), 0
	bar.Parent = back
	local label = Instance.new("TextLabel")
	label.Size, label.BackgroundTransparency = UDim2.new(1, 0, 0, 22), 1
	label.Font, label.TextSize, label.Text = Enum.Font.GothamBold, 15, ""
	label.TextStrokeTransparency = 0.3
	label.Parent = gui
	local flame = Instance.new("ParticleEmitter")
	flame.Texture = "rbxasset://textures/particles/fire_main.dds"
	flame.Color = ColorSequence.new(Color3.fromRGB(255, 170, 60), Color3.fromRGB(200, 40, 20))
	flame.LightEmission, flame.Rate, flame.Enabled = 0.8, 25, false
	flame.Size, flame.Transparency = NumberSequence.new(1.2, 0.2), NumberSequence.new(0.2, 1)
	flame.Lifetime, flame.Speed = NumberRange.new(0.3, 0.6), NumberRange.new(3, 6)
	flame.Parent = torso
	v.gui, v.back, v.bar, v.label, v.flame = gui, back, bar, label, flame
end

function Creatures.add(e)
	local w, h = e.r * 2, e.h
	local eye = if e.elite
		then Color3.fromRGB(255, 90, 40)
		elseif e.kind == "Spitter" then Color3.fromRGB(170, 255, 80)
		else Color3.fromRGB(255, 220, 90)
	local v = {
		parts = {
			{
				block(Vector3.new(w, h * 0.55, w * 0.7), e.def.color, Enum.Material.SmoothPlastic),
				CFrame.new(0, h * 0.42, 0),
			},
			{
				block(Vector3.new(w * 0.75, h * 0.28, w * 0.75), e.def.color, Enum.Material.SmoothPlastic),
				CFrame.new(0, h * 0.83, 0),
			},
			{
				block(Vector3.new(w * 0.3, h * 0.16, w * 0.4), e.def.color, Enum.Material.SmoothPlastic),
				CFrame.new(-w * 0.3, h * 0.08, 0),
			},
			{
				block(Vector3.new(w * 0.3, h * 0.16, w * 0.4), e.def.color, Enum.Material.SmoothPlastic),
				CFrame.new(w * 0.3, h * 0.08, 0),
			},
			{
				block(Vector3.new(w * 0.16, w * 0.16, 0.1), eye, Enum.Material.Neon),
				CFrame.new(-w * 0.17, h * 0.85, -w * 0.38),
			},
			{
				block(Vector3.new(w * 0.16, w * 0.16, 0.1), eye, Enum.Material.Neon),
				CFrame.new(w * 0.17, h * 0.85, -w * 0.38),
			},
		},
	} :: any
	addTag(v, v.parts[2][1], v.parts[1][1], h * 0.28 + 0.8)
	return v
end

-- One short status word, shared with the player's HUD.
function Creatures.stain(b): (string, Color3)
	if b.burn > 0 then
		return if b.oil > 0 then "BURNING OIL" else "BURNING", Color3.fromRGB(255, 140, 50)
	end
	if b.inAcid then
		return "ACID", Color3.fromRGB(150, 245, 80)
	end
	if b.oil > 0 then
		return "OILY", Color3.fromRGB(200, 165, 120)
	end
	if b.wet > 0 then
		return "WET", Color3.fromRGB(120, 180, 255)
	end
	return "", Color3.new(1, 1, 1)
end

local function updateTag(v, b)
	v.back.Visible = b.hp < b.maxHp
	v.bar.Size = UDim2.fromScale(math.clamp(b.hp / b.maxHp, 0, 1), 1)
	local text, tint = Creatures.stain(b)
	v.label.Text, v.label.TextColor3 = text, tint
	v.flame.Enabled = b.burn > 0
end

-- Another player: their Roblox avatar, with the same tag enemies get.
function Creatures.addMate(root: BasePart)
	local v = { root = root } :: any
	addTag(v, root, root, 4)
	return v
end
function Creatures.updateMate(v, b)
	updateTag(v, b)
	if b.out then
		v.label.Text, v.label.TextColor3, v.back.Visible = "WATCHING", Color3.fromRGB(176, 170, 186), false
	elseif not b.up then
		v.label.Text, v.label.TextColor3 = "DOWN", Color3.fromRGB(255, 90, 90)
	end
end
function Creatures.removeMate(v)
	v.gui:Destroy()
	v.flame:Destroy()
end

function Creatures.update(v, e, now: number)
	local bob = math.sin(now * 9 + e.x) * 0.12
	local lean = if e.wind > 0 then CFrame.Angles(math.rad(18), 0, 0) else CFrame.identity
	local root = CFrame.new(e.x, e.y, e.z) * CFrame.Angles(0, e.face, 0) * lean
	local color = e.def.color
	if now - e.hurtAt < 0.08 then
		color = Color3.new(1, 1, 1)
	elseif e.wind > 0 then
		color = Color3.fromRGB(255, 235, 120) -- warning flash before it attacks
	elseif e.oil > 0 then
		color = color:Lerp(Color3.fromRGB(25, 18, 15), 0.7)
	elseif e.wet > 0 then
		color = color:Lerp(Color3.fromRGB(70, 130, 230), 0.4)
	end
	for i, p in v.parts do
		p[1].CFrame = root * p[2] * CFrame.new(0, if i <= 2 or i >= 5 then bob else 0, 0)
		if i <= 4 then
			p[1].Color = color
		end
	end
	updateTag(v, e)
	if e.elite then
		local stain = v.label.Text
		v.label.Text = if stain == "" then "ELITE" else "ELITE  ·  " .. stain
		if stain == "" then
			v.label.TextColor3 = Color3.fromRGB(255, 150, 70)
		end
	end
end

function Creatures.remove(v)
	for _, p in v.parts do
		p[1]:Destroy()
	end
end

return Creatures
