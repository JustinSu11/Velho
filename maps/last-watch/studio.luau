--!strict
-- Builds The Last Watch in Studio from out/, served by serve.py on localhost:8765.
-- Run it in the command bar of an EMPTY test place. Nothing gets uploaded.
-- Everything wears built-in Roblox materials and painted corners, so it also
-- keeps its look when you press Play.
local AssetService = game:GetService("AssetService")
local HttpService = game:GetService("HttpService")
local Lighting = game:GetService("Lighting")
local BASE = "http://localhost:8765/"

HttpService.HttpEnabled = true
workspace.StreamingEnabled = false
local scene = HttpService:JSONDecode(HttpService:GetAsync(BASE .. "scene.json", true))
local before = workspace:FindFirstChild("LastWatch")
if before then
	before:Destroy()
end
local root = Instance.new("Model")
root.Name = "LastWatch"
root.Parent = workspace
local function folder(name: string): Folder
	local f = Instance.new("Folder")
	f.Name = name
	f.Parent = root
	return f
end

-- triangle files: a count, then points, normals and colors, three corners each
local function readMesh(name: string): EditableMesh
	local b = buffer.fromstring(HttpService:GetAsync(BASE .. name .. ".tri", true))
	local count = buffer.readu32(b, 0)
	local normals, colors = 4 + count * 36, 4 + count * 72
	local mesh = AssetService:CreateEditableMesh()
	assert(mesh, "out of mesh memory at " .. name)
	local points: { [string]: number } = {}
	local shades: { [string]: number } = {}
	local ways: { [string]: number } = {}
	local function vec(at: number): Vector3
		return Vector3.new(buffer.readf32(b, at), buffer.readf32(b, at + 4), buffer.readf32(b, at + 8))
	end
	for t = 0, count - 1 do
		local v: { number }, n: { number }, c: { number } = {}, {}, {}
		for k = 0, 2 do
			local i = t * 3 + k
			local p, w, s =
				vec(4 + i * 12), buffer.readstring(b, normals + i * 12, 12), buffer.readstring(b, colors + i * 3, 3)
			local key = string.format("%.3f,%.3f,%.3f", p.X, p.Y, p.Z)
			points[key] = points[key] or mesh:AddVertex(p)
			ways[w] = ways[w] or mesh:AddNormal(vec(normals + i * 12))
			shades[s] = shades[s] or mesh:AddColor(Color3.fromRGB(string.byte(s, 1, 3)), 1)
			v[k + 1], n[k + 1], c[k + 1] = points[key], ways[w], shades[s]
		end
		if v[1] ~= v[2] and v[2] ~= v[3] and v[1] ~= v[3] then
			local face = mesh:AddTriangle(v[1], v[2], v[3])
			mesh:SetFaceNormals(face, n)
			mesh:SetFaceColors(face, c)
		end
	end
	return mesh
end

local HARD = { stone = true, rock = true, wood = true, planks = true, bark = true }
local GLOW: { [string]: number } = { acid = 0.12, glow = 0.1, fire = 0 }
local art, started = folder("Art"), os.clock()
local first: { [string]: MeshPart } = {}
for _, info in scene.parts do
	local mat: string = scene.meshes[info.mesh].mat
	local made = first[info.mesh]
	if not made then
		local editable = readMesh(info.mesh)
		local ok, content = AssetService:CreateDataModelContentAsync(Content.fromObject(editable))
		assert(ok == Enum.CreateContentResult.Success, "content: " .. info.mesh)
		editable:Destroy()
		local shape = if mat == "rock"
			then Enum.CollisionFidelity.Hull
			else Enum.CollisionFidelity.PreciseConvexDecomposition
		made = AssetService:CreateMeshPartAsync(
			content,
			{ CollisionFidelity = if HARD[mat] then shape else Enum.CollisionFidelity.Box }
		)
		made.Anchored = true
		made.CanTouch = false
		made.Color = Color3.new(1, 1, 1)
		made.Material = (Enum.Material :: any)[scene.materials[mat]]
		made.Transparency = GLOW[mat] or 0
		made.CastShadow = not (
			mat == "acid"
			or mat == "glow"
			or mat == "fire"
			or mat == "water"
			or mat == "pave"
			or info.piece == "ground"
		)
		first[info.mesh] = made
		task.wait()
	end
	local p = made:Clone()
	p.Name = info.mesh
	p.CanCollide = info.solid and HARD[mat] == true
	p.CanQuery = p.CanCollide
	p.Size = Vector3.new(info.size[1], info.size[2], info.size[3])
	p.CFrame = CFrame.new(info.pos[1], info.pos[2], info.pos[3]) * CFrame.Angles(0, math.rad(info.yaw), 0)
	if string.find(info.piece, "^grass") or info.piece == "flowers" or info.piece == "fern" then
		p.CastShadow = false
	end
	p.Parent = art
end
print(("art: %d parts, %.1f s"):format(#scene.parts, os.clock() - started))

-- the floor you stand on, and walls you can't see at the foot of the cliffs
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
local H, from, step = scene.heights.z, scene.heights.start, scene.heights.step
for i = 1, #H - 1 do
	for j = 1, #H[1] - 1 do
		local a, b, c, d = H[i][j], H[i + 1][j], H[i][j + 1], H[i + 1][j + 1]
		local right = Vector3.new(step, (b + d - a - c) / 2, 0)
		local back = Vector3.new(0, (a + b - c - d) / 2, step)
		local cf = CFrame.fromMatrix(
			Vector3.new(from + (i - 0.5) * step, (a + b + c + d) / 4, -(from + (j - 0.5) * step)),
			right.Unit,
			back:Cross(right).Unit
		)
		block(Vector3.new(right.Magnitude + 0.3, 2, back.Magnitude + 0.3), cf * CFrame.new(0, -0.85, 0))
	end
end
for k = 0, 47 do
	local a = k / 48 * 2 * math.pi
	local far = (math.abs(math.cos(a) / 64) ^ 3 + math.abs(math.sin(a) / 62) ^ 3) ^ (-1 / 3) * 1.02
	local at = Vector3.new(math.cos(a) * far, 30, -math.sin(a) * far)
	if not (at.Z < 0 and math.abs(at.X) < 8) then
		block(Vector3.new(10.5, 80, 1), CFrame.lookAt(at, Vector3.new(0, 30, 0)))
	end
end
local spawnPad = Instance.new("SpawnLocation")
spawnPad.Anchored = true
spawnPad.Transparency = 1
spawnPad.CanCollide = false
spawnPad.Size = Vector3.new(8, 1, 8)
spawnPad.CFrame = CFrame.new(scene.spawn[1], scene.spawn[2] + 1, scene.spawn[3])
for _, d in spawnPad:GetChildren() do
	d:Destroy()
end
spawnPad.Parent = solid

-- where enemies appear: points only
local points = folder("EnemySpawns")
for i, at in scene.enemies do
	local p = Instance.new("Part")
	p.Name = "EnemySpawn" .. i
	p.Anchored, p.CanCollide, p.CanQuery, p.Transparency = true, false, false, 1
	p.Size = Vector3.one
	p.Position = Vector3.new(at[1], at[2] + 0.5, at[3])
	p.Parent = points
end

-- the plain boxes of step 2, hidden until you ask for them
local gray = folder("Greybox")
for name, b in scene.boxes do
	local p = Instance.new("Part")
	p.Name = name
	p.Anchored, p.CanCollide, p.CanQuery, p.Transparency, p.CastShadow = true, false, false, 1, false
	p.Color = Color3.fromRGB(190, 190, 190)
	p.Size = Vector3.new(b[3], b[5], b[4])
	p.CFrame = CFrame.new(b[1], b[7] + b[5] / 2, -b[2]) * CFrame.Angles(0, math.rad(b[6]), 0)
	p.Parent = gray
end

-- light and air
for _, e in Lighting:GetChildren() do
	e:Destroy()
end
local function fx(class: string, props: { [string]: any }, parent: Instance): any
	local e: any = Instance.new(class)
	for k, v in props do
		e[k] = v
	end
	e.Parent = parent
	return e
end
local L: any = Lighting
pcall(function()
	L.LightingStyle = Enum.LightingStyle.Realistic
end)
L.ClockTime = 9.6
L.GeographicLatitude = -28
L.Brightness = 3
L.Ambient = Color3.fromRGB(70, 104, 104)
L.OutdoorAmbient = Color3.fromRGB(112, 156, 150)
L.ColorShift_Top = Color3.fromRGB(255, 226, 170)
L.EnvironmentDiffuseScale = 0.35
L.EnvironmentSpecularScale = 0.2
L.ExposureCompensation = 0.1
L.ShadowSoftness = 0.25
L.GlobalShadows = true
fx("Atmosphere", {
	Density = 0.4,
	Offset = 0.05,
	Color = Color3.fromRGB(150, 206, 192),
	Decay = Color3.fromRGB(70, 130, 126),
	Glare = 0.2,
	Haze = 2.2,
}, Lighting)
fx("BloomEffect", { Intensity = 0.45, Size = 26, Threshold = 1.3 }, Lighting)
fx("ColorCorrectionEffect", { Saturation = 0.12, Contrast = 0.12, TintColor = Color3.fromRGB(255, 253, 244) }, Lighting)
fx("SunRaysEffect", { Intensity = 0.06, Spread = 0.8 }, Lighting)

local air = folder("Air")
local function anchor(at: Vector3, size: Vector3?): Part
	return fx("Part", {
		Anchored = true,
		CanCollide = false,
		CanQuery = false,
		CanTouch = false,
		CastShadow = false,
		Transparency = 1,
		Size = size or Vector3.one,
		CFrame = CFrame.new(at),
	}, air)
end
local WARM, SICK = Color3.fromRGB(255, 158, 66), Color3.fromRGB(178, 255, 70)
for _, l in
	{
		{ Vector3.new(0, 62, -66), WARM, 60, 5 },
		{ Vector3.new(0, 7, -62), WARM, 34, 4 },
		{ Vector3.new(0, 8, -53), WARM, 30, 2 },
		{ Vector3.new(-7.8, 7, -54), WARM, 16, 2 },
		{ Vector3.new(7.8, 7, -54), WARM, 16, 2 },
		{ Vector3.new(31, 3, -9), SICK, 34, 3 },
		{ Vector3.new(41, 11, -14), SICK, 24, 2 },
	}
do
	fx("PointLight", { Color = l[2], Range = l[3], Brightness = l[4], Shadows = false }, anchor(l[1] :: Vector3))
end
for _, p in art:GetChildren() do
	if p:IsA("BasePart") and p.Name == "post_lit_fire" then
		fx("PointLight", { Color = WARM, Range = 20, Brightness = 2, Shadows = false }, p)
	end
end
local FADE = NumberSequence.new({
	NumberSequenceKeypoint.new(0, 1),
	NumberSequenceKeypoint.new(0.2, 0.15),
	NumberSequenceKeypoint.new(0.8, 0.25),
	NumberSequenceKeypoint.new(1, 1),
})
local function motes(at: Vector3, size: Vector3, color: Color3, rate: number, rise: number, big: number)
	fx("ParticleEmitter", {
		Texture = "rbxasset://textures/particles/sparkles_main.dds",
		Color = ColorSequence.new(color),
		LightEmission = 1,
		LightInfluence = 0,
		Size = NumberSequence.new(big),
		Transparency = FADE,
		Lifetime = NumberRange.new(4, 8),
		Rate = rate,
		Speed = NumberRange.new(rise * 0.5, rise),
		SpreadAngle = Vector2.new(35, 35),
		Shape = Enum.ParticleEmitterShape.Box,
		ShapeStyle = Enum.ParticleEmitterShapeStyle.Volume,
	}, anchor(at, size))
end
motes(Vector3.new(0, 58, -66), Vector3.new(8, 6, 8), WARM, 40, 7, 0.5)
motes(Vector3.new(0, 7, -56), Vector3.new(10, 10, 6), WARM, 12, 1.5, 0.25)
motes(Vector3.new(31, 3, -9), Vector3.new(20, 4, 20), SICK, 22, 2.5, 0.35)
motes(Vector3.new(0, 12, 0), Vector3.new(110, 20, 110), Color3.fromRGB(236, 255, 206), 50, 0.6, 0.22)

local cam = workspace.CurrentCamera
if cam then
	cam.FieldOfView = 70
	cam.CFrame = CFrame.lookAt(Vector3.new(0, scene.spawn[2] + 4.6, 57), Vector3.new(0, 14, -40))
end
local tris = 0
for _, info in scene.parts do
	tris += scene.meshes[info.mesh].tris
end
print(("done: %d parts, %d triangles, %.1f s"):format(#scene.parts, tris, os.clock() - started))
