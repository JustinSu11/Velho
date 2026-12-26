--!strict
-- Shows one floor in Studio's edit view without uploading anything.
-- Serve the baked folder on localhost:8765, then run this in the
-- command bar of an EMPTY place. Nothing here is part of the game.
local AssetService = game:GetService("AssetService")
local HttpService = game:GetService("HttpService")
local Lighting = game:GetService("Lighting")
local BASE = "http://localhost:8765/"

HttpService.HttpEnabled = true
local scene = HttpService:JSONDecode(HttpService:GetAsync(BASE .. "scene.json", true))

local old = workspace:FindFirstChild("Emberfall")
if old then
	old:Destroy()
end
local root = Instance.new("Model")
root.Name = "Emberfall"
local folders: { [string]: Folder } = {}
local function folder(name: string): Folder
	if not folders[name] then
		local f = Instance.new("Folder")
		f.Name = name
		f.Parent = root
		folders[name] = f
	end
	return folders[name]
end

-- images: 4 bytes width, 4 bytes height, then RGBA
local images: { [string]: any } = {}
local function image(name: string): Content
	if not images[name] then
		local raw = buffer.fromstring(HttpService:GetAsync(BASE .. name .. ".rgba", true))
		local w, h = buffer.readu32(raw, 0), buffer.readu32(raw, 4)
		local pixels = buffer.create(w * h * 4)
		buffer.copy(pixels, 0, raw, 8)
		local img = AssetService:CreateEditableImage({ Size = Vector2.new(w, h) })
		assert(img, "out of image memory at " .. name)
		img:WritePixelsBuffer(Vector2.zero, Vector2.new(w, h), pixels)
		images[name] = img
	end
	return Content.fromObject(images[name])
end

-- Roblox .mesh 2.00
local function readMesh(name: string)
	local b = buffer.fromstring(HttpService:GetAsync(BASE .. name .. ".mesh", true))
	local at = #"version 2.00\n"
	local stride, faceSize = buffer.readu8(b, at + 2), buffer.readu8(b, at + 3)
	local verts, faces = buffer.readu32(b, at + 4), buffer.readu32(b, at + 8)
	at += 12
	local mesh = AssetService:CreateEditableMesh()
	assert(mesh, "out of mesh memory at " .. name)
	local V, N, U = table.create(verts), table.create(verts), table.create(verts)
	local seen: { [string]: number } = {}
	for i = 1, verts do
		local o = at + (i - 1) * stride
		local function f(k: number): number
			return buffer.readf32(b, o + k * 4)
		end
		local key = buffer.readstring(b, o, 12)
		seen[key] = seen[key] or mesh:AddVertex(Vector3.new(f(0), f(1), f(2)))
		V[i] = seen[key]
		N[i] = mesh:AddNormal(Vector3.new(f(3), f(4), f(5)))
		U[i] = mesh:AddUV(Vector2.new(f(6), f(7)))
	end
	at += verts * stride
	for i = 0, faces - 1 do
		local o = at + i * faceSize
		local x = buffer.readu32(b, o) + 1
		local y = buffer.readu32(b, o + 4) + 1
		local z = buffer.readu32(b, o + 8) + 1
		if V[x] ~= V[y] and V[y] ~= V[z] and V[x] ~= V[z] then
			local face = mesh:AddTriangle(V[x], V[y], V[z])
			mesh:SetFaceNormals(face, { N[x], N[y], N[z] })
			mesh:SetFaceUVs(face, { U[x], U[y], U[z] })
		end
	end
	return mesh
end

local function look(p: MeshPart, info: any)
	p.Anchored = true
	p.CanCollide = false
	p.CanTouch = false
	p.CanQuery = false
	p.Material = Enum.Material.SmoothPlastic
	if info.kind == "neon" then
		p.Material = Enum.Material.Neon
		p.Color = Color3.fromHex(info.color)
		p.CastShadow = false
	elseif info.kind == "glow" then
		p.Material = Enum.Material.Neon
		p.TextureContent = image(info.tex)
		p.CastShadow = false
	elseif info.kind == "leaf" then
		p.DoubleSided = info.tex ~= "leaf_blades" -- the grass mesh has both sides
		p.CastShadow = info.tier ~= 4
		local s = Instance.new("SurfaceAppearance")
		s.AlphaMode = Enum.AlphaMode.Transparency
		s.ColorMapContent = image(info.tex)
		s.Parent = p
	elseif info.glow then
		local s = Instance.new("SurfaceAppearance")
		s.ColorMapContent = image(info.tex)
		local ok, why = pcall(function()
			(s :: any).EmissiveMaskContent = image(info.glow);
			(s :: any).EmissiveTint = Color3.fromRGB(255, 122, 30);
			(s :: any).EmissiveStrength = 3
		end)
		if not ok then
			warn("no emissive maps: " .. tostring(why))
		end
		s.Parent = p
	else
		p.TextureContent = image(info.tex)
	end
end

local first: { [string]: MeshPart } = {}
local started = os.clock()
for i, info in scene.parts do
	local p: MeshPart
	if first[info.mesh] then
		p = first[info.mesh]:Clone()
	else
		p = AssetService:CreateMeshPartAsync(Content.fromObject(readMesh(info.mesh)))
		look(p, info)
		first[info.mesh] = p
		task.wait()
	end
	p.Name = info.mesh
	p.Size = Vector3.new(info.size[1], info.size[2], info.size[3])
	p.CFrame = CFrame.new(table.unpack(info.cf))
	p.Parent = folder(info.piece)
end
print(("art: %d parts in %.1f s"):format(#scene.parts, os.clock() - started))

-- something simple to walk on, and walls at the tree line
local solid = folder("Collision")
local function block(size: Vector3, cf: CFrame)
	local p = Instance.new("Part")
	p.Anchored = true
	p.Transparency = 1
	p.CastShadow = false
	p.Size = size
	p.CFrame = cf
	p.Parent = solid
end
local from, step, H = scene.height.from_, scene.height.step, scene.height.z
for i = 1, #H - 1 do
	for j = 1, #H[1] - 1 do
		local a, b, c, d = H[i][j], H[i + 1][j], H[i][j + 1], H[i + 1][j + 1]
		local x, y = from + (i - 0.5) * step, from + (j - 0.5) * step
		if x * x + y * y < 66 * 66 then
			local right = Vector3.new(step, (b + d - a - c) / 2, 0)
			local back = Vector3.new(0, (a + b - c - d) / 2, step)
			local up = back:Cross(right).Unit
			local cf = CFrame.fromMatrix(Vector3.new(x, (a + b + c + d) / 4, -y), right.Unit, up)
			block(Vector3.new(right.Magnitude + 0.4, 2, back.Magnitude + 0.4), cf * CFrame.new(0, -1, 0))
		end
	end
end
for k = 0, 31 do
	local a = k / 32 * 2 * math.pi
	block(Vector3.new(11.5, 60, 2), CFrame.Angles(0, a, 0) * CFrame.new(0, 28, 54))
end
block(Vector3.new(62, 40, 30), CFrame.new(-36, 18, -45)) -- the fallen giant, left of the hole
block(Vector3.new(62, 40, 30), CFrame.new(49, 18, -45)) -- and right of it

local spawnPad = Instance.new("SpawnLocation")
spawnPad.Anchored = true
spawnPad.Transparency = 1
spawnPad.CanCollide = false
spawnPad.Size = Vector3.new(8, 1, 8)
spawnPad.CFrame = CFrame.new(0, 2, 30)
for _, d in spawnPad:GetChildren() do
	d:Destroy()
end
spawnPad.Parent = solid

-- light
for _, e in Lighting:GetChildren() do
	e:Destroy()
end
local L: any = Lighting
local sun = Vector3.new(table.unpack(scene.sun)).Unit
-- find the clock time and latitude that put the sun where the painting has it
local best, bestDot = { 12, 0 }, -2
for t = 6.5, 17.5, 0.25 do
	for lat = -90, 90, 5 do
		L.ClockTime = t
		L.GeographicLatitude = lat
		local dot = Lighting:GetSunDirection():Dot(sun)
		if dot > bestDot then
			best, bestDot = { t, lat }, dot
		end
	end
end
L.ClockTime = best[1]
L.GeographicLatitude = best[2]
print("sun match", bestDot, best[1], best[2])
L.Brightness = 2.4
L.Ambient = Color3.fromRGB(30, 58, 66)
L.OutdoorAmbient = Color3.fromRGB(62, 104, 108)
L.ColorShift_Top = Color3.fromRGB(255, 226, 150)
L.EnvironmentDiffuseScale = 0.35
L.EnvironmentSpecularScale = 0.1
L.ExposureCompensation = 0.1
L.ShadowSoftness = 0.3
local function fx(class: string, props: { [string]: any }, parent: Instance)
	local e: any = Instance.new(class)
	for k, v in props do
		e[k] = v
	end
	e.Parent = parent
	return e
end
fx("Atmosphere", {
	Density = 0.42,
	Offset = 0.05,
	Color = Color3.fromRGB(122, 160, 118),
	Decay = Color3.fromRGB(27, 74, 86),
	Glare = 0,
	Haze = 2,
}, Lighting)
fx("BloomEffect", { Intensity = 0.7, Size = 28, Threshold = 1 }, Lighting)
fx("ColorCorrectionEffect", { Saturation = 0.14, Contrast = 0.14, TintColor = Color3.fromRGB(255, 255, 246) }, Lighting)
fx("SunRaysEffect", { Intensity = 0.08, Spread = 0.7 }, Lighting)

-- lamps, embers, spores, light shafts
local air = folder("Air")
local function anchor(cf: CFrame, size: Vector3): Part
	local p = Instance.new("Part")
	p.Anchored = true
	p.CanCollide = false
	p.CanQuery = false
	p.CanTouch = false
	p.CastShadow = false
	p.Transparency = 1
	p.Size = size
	p.CFrame = cf
	p.Parent = air
	return p
end
for _, l in
	{
		{ Vector3.new(7, 9, -34), Color3.fromHex("FF7A28"), 60, 7 },
		{ Vector3.new(7, 8, -23), Color3.fromHex("FF8A38"), 46, 3.5 },
		{ Vector3.new(-46, 14, -20), Color3.fromHex("58C6A8"), 46, 1.2 },
		{ Vector3.new(46, 14, -8), Color3.fromHex("58C6A8"), 46, 1.2 },
		{ Vector3.new(22, 3, -5), Color3.fromHex("B8FF50"), 16, 1.6 },
	}
do
	fx("PointLight", { Color = l[2], Range = l[3], Brightness = l[4], Shadows = false }, anchor(CFrame.new(l[1]), Vector3.one))
end
local function motes(cf: CFrame, size: Vector3, color: Color3, rate: number, rise: number)
	fx("ParticleEmitter", {
		Texture = "rbxasset://textures/particles/sparkles_main.dds",
		Color = ColorSequence.new(color),
		LightEmission = 1,
		LightInfluence = 0,
		Size = NumberSequence.new(0.28),
		Transparency = NumberSequence.new({
			NumberSequenceKeypoint.new(0, 1),
			NumberSequenceKeypoint.new(0.2, 0.1),
			NumberSequenceKeypoint.new(0.8, 0.2),
			NumberSequenceKeypoint.new(1, 1),
		}),
		Lifetime = NumberRange.new(5, 9),
		Rate = rate,
		Speed = NumberRange.new(rise * 0.5, rise),
		SpreadAngle = Vector2.new(35, 35),
		Shape = Enum.ParticleEmitterShape.Box,
		ShapeStyle = Enum.ParticleEmitterShapeStyle.Volume,
	}, anchor(cf, size))
end
motes(CFrame.new(4, 10, -26), Vector3.new(40, 18, 18), Color3.fromHex("FF9A3E"), 34, 3)
motes(CFrame.new(0, 12, 0), Vector3.new(80, 22, 70), Color3.fromHex("E8FFB0"), 26, 0.6)
for _, r in { { -20, 12, 13 }, { 6, 6, 20 }, { 30, 18, 12 }, { -40, 24, 9 } } do
	local cf = CFrame.new(r[1], 0, -r[2]) * CFrame.Angles(0, 0, math.rad(-24))
	local top, foot = anchor(cf * CFrame.new(0, 95, 0), Vector3.one), anchor(cf * CFrame.new(0, -2, 0), Vector3.one)
	fx("Beam", {
		Attachment0 = fx("Attachment", {}, top),
		Attachment1 = fx("Attachment", {}, foot),
		Width0 = r[3] * 0.7,
		Width1 = r[3] * 1.3,
		FaceCamera = true,
		Segments = 1,
		LightEmission = 0.6,
		LightInfluence = 0,
		Color = ColorSequence.new(Color3.fromHex("DDF2B4")),
		Transparency = NumberSequence.new({
			NumberSequenceKeypoint.new(0, 0.8),
			NumberSequenceKeypoint.new(0.6, 0.9),
			NumberSequenceKeypoint.new(1, 1),
		}),
	}, top)
end
root.Parent = workspace

-- the same two views as the approved pictures
local views = folder("Views")
for name, v in scene.views do
	local p = Instance.new("CFrameValue")
	p.Name = name
	p.Value = CFrame.lookAt(Vector3.new(table.unpack(v.eye)), Vector3.new(table.unpack(v.look)))
	p:SetAttribute("Fov", v.fov)
	p.Parent = views
end
local cam = workspace.CurrentCamera
if cam then
	cam.CameraType = Enum.CameraType.Fixed
	cam.FieldOfView = views:FindFirstChild("wide"):GetAttribute("Fov")
	cam.CFrame = (views:FindFirstChild("wide") :: CFrameValue).Value
end
local tris = 0
for _, info in scene.parts do
	tris += scene.meshes[info.mesh].tris
end
print(("done: %d triangles, %d textures"):format(tris, #scene.parts))
