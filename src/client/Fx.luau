--!nonstrict
-- Effects and placeholder sounds. A burst is built in layers: bright core,
-- colored body, dark smoke behind it, streaking sparks, smoke tail and a light.
-- (The mark it leaves on the world is the material simulation's job.)
local Config = require(game:GetService("ReplicatedStorage").Game.Config)
local SoundService = game:GetService("SoundService")
local Fx = { shake = 0 }

local folder = Instance.new("Folder")
folder.Name = "Fx"
folder.Parent = workspace

local SOUNDS = {
	cast = { "rbxasset://sounds/electronicpingshort.wav", 0.25 },
	hit = { "rbxasset://sounds/snap.mp3", 0.4 },
	splash = { "rbxasset://sounds/impact_water.mp3", 0.4 },
	boom = { "rbxasset://sounds/impact_explosion_03.mp3", 0.7 },
	hurt = { "rbxasset://sounds/uuhhh.mp3", 0.4 },
	win = { "rbxasset://sounds/victory.wav", 0.5 },
}
local sounds = {}
for name, def in SOUNDS do
	local s = Instance.new("Sound")
	s.SoundId = def[1]
	s.Volume = def[2]
	s.Parent = SoundService
	sounds[name] = s
end
-- Give a distance in studs to make a sound from across the room quieter.
function Fx.sound(name: string, distance: number?)
	local s = sounds[name]
	s.Volume = SOUNDS[name][2] * math.clamp(1 - (distance or 0) / 70, 0.15, 1)
	s.PlaybackSpeed = 0.9 + math.random() * 0.2
	s:Play()
end

local function anchor(size: number): Part
	local p = Instance.new("Part")
	p.Shape = Enum.PartType.Ball
	p.Size = Vector3.one * size
	p.Anchored = true
	p.CanCollide = false
	p.CanTouch = false
	p.CanQuery = false
	p.CastShadow = false
	p.Material = Enum.Material.Neon
	p.Transparency = 1
	p.CFrame = CFrame.new(0, 2900, 0)
	p.Parent = folder
	return p
end
local function emitter(parent: Instance, props): ParticleEmitter
	local e = Instance.new("ParticleEmitter")
	e.Rate = 0
	for k, v in props do
		(e :: any)[k] = v
	end
	e.Parent = parent
	return e
end
local function fade(a: number, b: number)
	return NumberSequence.new(a, b)
end

local bursts, nextBurst = {}, 1
for i = 1, 14 do
	local core = anchor(1)
	local light = Instance.new("PointLight")
	light.Brightness = 0
	light.Parent = core
	bursts[i] = {
		core = core,
		light = light,
		t = 1,
		scale = 1,
		smoke = emitter(core, {
			Texture = "rbxasset://textures/particles/smoke_main.dds",
			Color = ColorSequence.new(Color3.fromRGB(25, 22, 28)),
			Transparency = fade(0.45, 1),
			Lifetime = NumberRange.new(0.6, 1.1),
			Speed = NumberRange.new(1, 4),
			SpreadAngle = Vector2.new(180, 180),
			Acceleration = Vector3.new(0, 4, 0),
			ZOffset = -0.5,
		}),
		body = emitter(core, {
			Texture = "rbxasset://textures/particles/fire_main.dds",
			LightEmission = 0.7,
			Transparency = fade(0.1, 1),
			Lifetime = NumberRange.new(0.2, 0.4),
			Speed = NumberRange.new(4, 9),
			SpreadAngle = Vector2.new(180, 180),
		}),
		sparks = emitter(core, {
			Texture = "rbxasset://textures/particles/sparkles_main.dds",
			LightEmission = 1,
			Size = fade(0.35, 0),
			Lifetime = NumberRange.new(0.3, 0.6),
			Speed = NumberRange.new(14, 26),
			SpreadAngle = Vector2.new(180, 180),
			Acceleration = Vector3.new(0, -45, 0),
			Orientation = Enum.ParticleOrientation.VelocityParallel,
			Squash = NumberSequence.new(1.5),
		}),
	}
end

function Fx.burst(pos: Vector3, color: Color3, scale: number)
	local b = bursts[nextBurst]
	nextBurst = nextBurst % #bursts + 1
	b.t, b.scale = 0, scale
	b.core.CFrame = CFrame.new(pos)
	b.core.Color = color:Lerp(Color3.new(1, 1, 1), 0.6)
	b.light.Color = color
	b.light.Range = math.min(40, 10 * scale)
	b.body.Color = ColorSequence.new(color)
	b.sparks.Color = ColorSequence.new(color:Lerp(Color3.new(1, 1, 1), 0.4))
	b.smoke.Size = fade(1 * scale, 2.4 * scale)
	b.body.Size = fade(1.2 * scale, 0.2)
	b.smoke:Emit(math.ceil(3 * scale))
	b.body:Emit(math.ceil(5 * scale))
	b.sparks:Emit(math.ceil(5 * scale))
	if scale >= 2.5 then
		Fx.shake = 0.8
	end
end

-- A few moving lights and flame emitters that jump between burning cells.
local flames = {}
for i = 1, 6 do
	local p = anchor(1)
	local light = Instance.new("PointLight")
	light.Color = Color3.fromRGB(255, 150, 60)
	light.Range = 18
	light.Brightness = 0
	light.Parent = p
	flames[i] = {
		part = p,
		light = light,
		fire = emitter(p, {
			Texture = "rbxasset://textures/particles/fire_main.dds",
			LightEmission = 0.8,
			Color = ColorSequence.new(Color3.fromRGB(255, 170, 60), Color3.fromRGB(200, 40, 20)),
			Size = fade(1.6, 0.2),
			Transparency = fade(0.2, 1),
			Lifetime = NumberRange.new(0.4, 0.8),
			Speed = NumberRange.new(4, 7),
			Acceleration = Vector3.new(0, 6, 0),
		}),
	}
end

function Fx.fires(cells: { Vector3 })
	for i, f in flames do
		local pos = cells[i]
		f.light.Brightness = if pos then 1.6 + math.random() else 0
		if pos then
			f.part.CFrame = CFrame.new(pos)
			f.fire:Emit(2)
		end
	end
end

-- Where an elite's next volley lands: a red disc on the ground with thin posts
-- around its edge, so you notice it from inside too. The posts sink until it hits.
local POSTS = 4
local markParts = {}
function Fx.marks(list)
	for i, m in list do
		if not markParts[i] then
			markParts[i] = {}
			for k = 1, POSTS + 1 do
				local p = anchor(1)
				p.Shape, p.Color = Enum.PartType.Cylinder, Color3.fromRGB(255, 60, 40)
				markParts[i][k] = p
			end
		end
		local up, tall = CFrame.Angles(0, 0, math.pi / 2), 0.3 + m.left * 5 -- a cylinder's long side is X
		local disc = markParts[i][POSTS + 1]
		disc.Size, disc.CFrame, disc.Transparency =
			Vector3.new(0.12, m.r * 2, m.r * 2), CFrame.new(m.pos + Vector3.new(0, 0.08, 0)) * up, 0.35
		for k = 1, POSTS do
			local turn, post = (k + 0.5) / POSTS * 2 * math.pi, markParts[i][k]
			post.Size, post.Transparency = Vector3.new(tall, 0.1, 0.1), 0.3
			post.CFrame = CFrame.new(m.pos + Vector3.new(math.cos(turn) * m.r, tall / 2, math.sin(turn) * m.r)) * up
		end
	end
	for i = #list + 1, #markParts do
		for _, p in markParts[i] do
			p.Transparency = 1
		end
	end
end

function Fx.step(dt: number)
	for _, b in bursts do
		if b.t < 1 then
			b.t = math.min(1, b.t + dt / 0.22)
			b.core.Size = Vector3.one * (0.4 + b.t * 1.4) * b.scale * 0.6
			b.core.Transparency = b.t
			b.light.Brightness = 5 * (1 - b.t)
		end
	end
	Fx.shake = if Config.SCREEN_SHAKE then math.max(0, Fx.shake - dt * 2.5) else 0
end

-- Glowing spell in flight.
function Fx.projectile(color: Color3, big: boolean): Part
	local p = anchor(if big then 0.9 else 0.45)
	p.Color = color
	p.Transparency = 0
	local a, b = Instance.new("Attachment"), Instance.new("Attachment")
	a.Position, b.Position = Vector3.new(0, 0.2, 0), Vector3.new(0, -0.2, 0)
	a.Parent, b.Parent = p, p
	local trail = Instance.new("Trail")
	trail.Attachment0, trail.Attachment1 = a, b
	trail.Color = ColorSequence.new(color)
	trail.Transparency = fade(0.2, 1)
	trail.WidthScale = fade(1, 0)
	trail.Lifetime = 0.18
	trail.LightEmission = 0.8
	trail.FaceCamera = true
	trail.Parent = p
	local light = Instance.new("PointLight")
	light.Color, light.Range, light.Brightness = color, 12, 1.5
	light.Parent = p
	return p
end

return Fx
