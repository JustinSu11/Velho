--!strict
-- WhiteMeshVFX (ModuleScript, ReplicatedStorage). Run from a LocalScript.
-- 3D anime spells from 3 white meshes, tinted per element.
-- Mirrors src/spells.js (the preview) step for step.
--
-- Setup (once, about 5 min):
--   1. Studio > 3D Importer: import crystal.glb, ribbon.glb, puff.glb.
--   2. Put the 3 MeshParts in ReplicatedStorage.WhiteMeshVFX,
--      named crystal, ribbon, puff. Set each Color to white.
--   3. local VFX = require(ReplicatedStorage.WhiteMeshVFXModule)
--      VFX.play("explosion", "fire", Vector3.new(0, 0, 0))
--
-- Spells: crystals, tornado, explosion
-- Elements: fire, lightning, poison, ice, wind (VFX.addElement for more)

local RunService = game:GetService("RunService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local TEMPLATES = ReplicatedStorage:WaitForChild("WhiteMeshVFX")

local VFX = {}

-- [glow, rim, middle, core]
local ELEMENTS: { [string]: { string } } = {
	fire = { "#FF3A00", "#FF7A00", "#FFC23A", "#FFFFFF" },
	lightning = { "#2A4BFF", "#5FB4FF", "#BDE8FF", "#FFFFFF" },
	poison = { "#3D0A6B", "#7A2BD9", "#9CFF3A", "#F4FFE0" },
	ice = { "#1E5BFF", "#5FC8FF", "#CFF2FF", "#FFFFFF" },
	wind = { "#0E7A3A", "#3BD16F", "#B6FFB0", "#FFFFFF" },
}

function VFX.addElement(name: string, colors: { string })
	ELEMENTS[name] = colors
end

-- ---------- helpers (same math as spells.js) ----------
local PI = math.pi
local sin, cos = math.sin, math.cos

local function clamp01(x: number): number
	return math.clamp(x, 0, 1)
end
local function easeOut(x: number): number
	return 1 - (1 - clamp01(x)) ^ 3
end
local function backOut(x: number): number
	x = clamp01(x)
	local c1 = 1.70158
	local c3 = c1 + 1
	return 1 + c3 * (x - 1) ^ 3 + c1 * (x - 1) ^ 2
end
local function rnd(i: number, k: number): number
	local s = sin(i * 12.9898 + k * 78.233) * 43758.5453
	return s - math.floor(s)
end
local function hex(h: string): Color3
	return Color3.fromHex(h)
end
local function mix(a: Color3, b: Color3, t: number): Color3
	return a:Lerp(b, clamp01(t))
end
local function darken(c: Color3, k: number): Color3
	return Color3.new(c.R * k, c.G * k, c.B * k)
end

type State = {
	mesh: string,
	size: Vector3,
	pos: Vector3,
	rot: Vector3, -- applied Ry * Rz * Rx
	color: Color3,
	transparency: number,
	neon: boolean?,
	outline: boolean?,
}

local HIDDEN = 1

local function st(mesh, size, pos, rot, color, tr, neon, outline): State
	return {
		mesh = mesh, size = size, pos = pos, rot = rot, color = color,
		transparency = tr, neon = neon, outline = outline,
	}
end

-- ---------- spells: fixed slot count every frame ----------

local function crystals(t: number, pal: { Color3 }): { State }
	local glow, rim, middle, core = pal[1], pal[2], pal[3], pal[4]
	local out = {}
	local N = 11
	local fade = clamp01((t - 1.1) / 0.35)
	for i = 0, N - 1 do
		local a = (i / N) * PI * 2 + rnd(i, 1) * 0.5
		local tilt = if i == 0 then 0 else 0.35 + rnd(i, 2) * 0.45
		local h = if i == 0 then 5.2 else 2.4 + rnd(i, 3) * 2.4
		local w = if i == 0 then 1.4 else 0.8 + rnd(i, 4) * 0.4
		local grow = backOut((t - i * 0.03) / 0.2)
		local hh = math.max(h * grow, 0.05)
		local dir = Vector3.new(sin(tilt) * cos(a), cos(tilt), -sin(tilt) * sin(a))
		local base = if i == 0 then Vector3.zero else Vector3.new(dir.X * 0.6, 0, dir.Z * 0.6)
		local hidden = h * grow <= 0.01
		table.insert(out, st("crystal", Vector3.new(w, hh, w), base + dir * hh * 0.5,
			Vector3.new(0, a, -tilt), middle, if hidden then HIDDEN else fade, false, true))
		local coreFade = clamp01((t - 0.15) / 0.3)
		table.insert(out, st("crystal", Vector3.new(w * 0.45, hh * 0.85, w * 0.45), base + dir * hh * 0.45,
			Vector3.new(0, a, -tilt), core, if hidden then HIDDEN else 0.1 + 0.9 * coreFade, true))
	end
	local g = clamp01(t / 0.35)
	table.insert(out, st("puff", Vector3.new(7 * easeOut(g) + 0.05, 0.3, 7 * easeOut(g) + 0.05),
		Vector3.new(0, 0.1, 0), Vector3.zero, glow, 0.55 + 0.45 * g, true))
	for i = 0, 11 do
		local k = math.max(t - 1.0, 0) / 0.6
		local a = (i / 12) * PI * 2
		local sp = 3 + rnd(i, 5) * 3
		local y = 1 + rnd(i, 6) * 2.5 + sp * 0.6 * k - 9 * k * k * 0.5
		table.insert(out, st("crystal", Vector3.new(0.25, 0.6, 0.25),
			Vector3.new(cos(a) * sp * k, y, sin(a) * sp * k), Vector3.new(k * 6 + i, a, k * 4),
			rim, if t > 1.0 then clamp01(k) else HIDDEN, false, true))
	end
	return out
end

local function tornado(t: number, pal: { Color3 }): { State }
	local glow, rim, middle, core = pal[1], pal[2], pal[3], pal[4]
	local out = {}
	local rise = backOut(t / 0.35)
	local en = clamp01((t - 1.4) / 0.6)
	local H = math.max(6 * rise, 0.05)
	local W = 5.5 * (1 + 0.3 * en)
	local spin = t * PI * 4
	local coreFade = clamp01((t - 0.9) / 0.5)
	table.insert(out, st("ribbon", Vector3.new(W, H, W), Vector3.new(0, H / 2, 0),
		Vector3.new(0, -spin, 0), middle, en, false, true))
	table.insert(out, st("ribbon", Vector3.new(W, H, W), Vector3.new(0, H / 2, 0),
		Vector3.new(0, -spin + 2.1, 0), middle, en, false, true))
	table.insert(out, st("ribbon", Vector3.new(W * 0.75, H * 0.9, W * 0.75), Vector3.new(0, H * 0.45, 0),
		Vector3.new(0, spin * 1.3 + 1.5, 0), rim, 0.15 + 0.85 * en, false, true))
	table.insert(out, st("ribbon", Vector3.new(W * 0.35, H * 0.8, W * 0.35), Vector3.new(0, H * 0.4, 0),
		Vector3.new(0, -spin * 1.8, 0), core, 0.2 + 0.8 * coreFade, true))
	table.insert(out, st("puff", Vector3.new(5 * rise + 0.05, 0.25, 5 * rise + 0.05), Vector3.new(0, 0.1, 0),
		Vector3.zero, glow, 0.5 + 0.5 * en, true))
	for i = 0, 7 do
		local a = spin * 0.8 + (i / 8) * PI * 2
		local y = (0.15 + rnd(i, 7) * 0.8) * H
		local r = (0.3 + 0.35 * (y / H)) * W
		table.insert(out, st("crystal", Vector3.new(0.2, 0.45, 0.2), Vector3.new(cos(a) * r, y, sin(a) * r),
			Vector3.new(t * 5 + i, a, t * 3), rim, en, false, true))
	end
	return out
end

local function explosion(t: number, pal: { Color3 }): { State }
	local glow, rim, middle, core = pal[1], pal[2], pal[3], pal[4]
	local smoke = darken(glow, 0.3)
	local out = {}
	local col = if t < 0.15 then core
		elseif t < 0.45 then mix(core, middle, (t - 0.15) / 0.3)
		elseif t < 0.9 then mix(middle, rim, (t - 0.45) / 0.45)
		else mix(rim, smoke, (t - 0.9) / 0.4)
	local grow = backOut(t / 0.3)
	local lift = easeOut(t / 0.7)
	local en = clamp01((t - 1.2) / 0.6)
	local shrink = 1 - 0.5 * en
	for i = 0, 2 do
		local s = math.max((1.6 - i * 0.35) * grow * shrink, 0.05)
		table.insert(out, st("puff", Vector3.new(s, s * 1.2, s), Vector3.new(0, 0.6 + i * lift, 0),
			Vector3.new(0, i * 1.7, 0), col, en, false, true))
	end
	local capY = 1.2 + 2.6 * lift
	for i = 0, 7 do
		local a = (i / 8) * PI * 2
		local r = if i == 7 then 0 else 1.3 * grow
		local s = math.max((if i == 7 then 2.4 else 1.7 + rnd(i, 8) * 0.5) * grow * shrink, 0.05)
		local yo = if i == 7 then 0.7 else rnd(i, 9) * 0.4
		table.insert(out, st("puff", Vector3.new(s, s * 0.85, s), Vector3.new(cos(a) * r, capY + yo, sin(a) * r),
			Vector3.new(0, a, 0), col, en, false, true))
	end
	local f = clamp01(t / 0.3)
	local fs = 4.5 * easeOut(f) + 0.05
	table.insert(out, st("puff", Vector3.new(fs, fs, fs), Vector3.new(0, 1.5, 0), Vector3.zero,
		core, if f < 1 then 0.2 + 0.8 * f else HIDDEN, true))
	table.insert(out, st("puff", Vector3.new(7 * grow + 0.05, 4 * grow + 0.05, 7 * grow + 0.05),
		Vector3.new(0, 2, 0), Vector3.zero, glow, if t < 1 then 0.7 + 0.3 * clamp01(t) else HIDDEN, true))
	for i = 0, 9 do
		local a = (i / 10) * PI * 2 + rnd(i, 10)
		local sp = 4 + rnd(i, 11) * 4
		local up = 5 + rnd(i, 12) * 4
		local y = 0.5 + up * t - 9.8 * t * t * 0.5
		local s = 0.3 + rnd(i, 13) * 0.3
		table.insert(out, st("puff", Vector3.new(s, s, s), Vector3.new(cos(a) * sp * t, math.max(y, 0), sin(a) * sp * t),
			Vector3.new(t * 4, a, t * 2), smoke, if y < 0 then HIDDEN else 0, false, true))
	end
	return out
end

local SPELLS = {
	crystals = { dur = 1.6, fn = crystals },
	tornado = { dur = 2.0, fn = tornado },
	explosion = { dur = 1.8, fn = explosion },
}

-- ---------- player ----------

function VFX.play(spell: string, element: string, origin: Vector3)
	local S = SPELLS[spell]
	local hexes = ELEMENTS[element]
	assert(S, "unknown spell " .. spell)
	assert(hexes, "unknown element " .. element)
	local pal = { hex(hexes[1]), hex(hexes[2]), hex(hexes[3]), hex(hexes[4]) }

	local root = Instance.new("Folder")
	root.Name = "VFX_" .. spell
	local solid = Instance.new("Model")
	solid.Parent = root
	local glowing = Instance.new("Model")
	glowing.Parent = root

	-- toon outline on solid parts only (max 31 Highlights on screen)
	local hl = Instance.new("Highlight")
	hl.FillTransparency = 1
	hl.OutlineColor = Color3.new(0, 0, 0)
	hl.OutlineTransparency = 0
	hl.DepthMode = Enum.HighlightDepthMode.Occluded
	hl.Adornee = solid
	hl.Parent = solid

	-- layer 8 from layered-vfx: light timed to the core
	local lightPart = Instance.new("Part")
	lightPart.Anchored = true
	lightPart.CanCollide = false
	lightPart.CanQuery = false
	lightPart.CanTouch = false
	lightPart.Transparency = 1
	lightPart.Size = Vector3.one
	lightPart.Position = origin + Vector3.new(0, 2, 0)
	lightPart.Parent = root
	local light = Instance.new("PointLight")
	light.Color = pal[2]
	light.Range = 18
	light.Parent = lightPart

	local pool: { MeshPart } = {}
	root.Parent = workspace
	local t0 = os.clock()

	local conn
	conn = RunService.RenderStepped:Connect(function()
		local t = math.min(os.clock() - t0, S.dur)
		local states = S.fn(t, pal)
		for i, s in states do
			local p = pool[i]
			if not p then
				p = (TEMPLATES:FindFirstChild(s.mesh) :: MeshPart):Clone()
				p.Anchored = true
				p.CanCollide = false
				p.CanQuery = false
				p.CanTouch = false
				p.CastShadow = false
				p.Material = if s.neon then Enum.Material.Neon else Enum.Material.SmoothPlastic
				p.Parent = if s.outline then solid else glowing
				pool[i] = p
			end
			p.Size = s.size
			p.CFrame = CFrame.new(origin + s.pos)
				* CFrame.Angles(0, s.rot.Y, 0)
				* CFrame.Angles(0, 0, s.rot.Z)
				* CFrame.Angles(s.rot.X, 0, 0)
			p.Color = s.color
			p.Transparency = s.transparency
		end
		light.Brightness = 5 * (1 - clamp01(t / (S.dur * 0.5)))
		if t >= S.dur then
			conn:Disconnect()
			root:Destroy()
		end
	end)
end

return VFX
