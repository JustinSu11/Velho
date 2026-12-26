--!strict
-- Shows one floor in Studio without uploading anything. Test place only.
-- Serve the baked folder on localhost:8765, then run this in the command bar
-- of an EMPTY place. The workspace attribute EmberSteps picks the steps, such
-- as "light" (default "art,solid,light").
-- Editable images are dropped when you press Play. So every image is also kept
-- as compressed text in ServerStorage.EmberImages, and two small scripts
-- at the end of this file send them to the player and put them on the parts.
local AssetService = game:GetService("AssetService")
local EncodingService = game:GetService("EncodingService")
local HttpService = game:GetService("HttpService")
local Lighting = game:GetService("Lighting")
local BASE = "http://localhost:8765/"

local ServerStorage = game:GetService("ServerStorage")
local steps = workspace:GetAttribute("EmberSteps") or "art,solid,light"
local function wants(step: string): boolean
	return string.find(steps, step, 1, true) ~= nil
end
HttpService.HttpEnabled = true
workspace.StreamingEnabled = false
local scene = HttpService:JSONDecode(HttpService:GetAsync(BASE .. "scene.json", true))

local root: Instance = workspace:FindFirstChild("Emberfall") or Instance.new("Model")
root.Name = "Emberfall"
root.Parent = workspace
local function fresh(name: string): Folder
	local was = root:FindFirstChild(name)
	if was then
		was:Destroy()
	end
	local f = Instance.new("Folder")
	f.Name = name
	f.Parent = root
	return f
end
-- Turn an editable object into DataModel content. Players only receive that
-- kind, and only that kind of mesh casts sun shadows (editable ones do not).
local function content(object: any): Content
	local result, made = AssetService:CreateDataModelContentAsync(Content.fromObject(object))
	assert(result == Enum.CreateContentResult.Success, "DataModel content: " .. tostring(result))
	object:Destroy()
	return made
end

local kept = ServerStorage:FindFirstChild("EmberImages") or Instance.new("Folder")
kept.Name = "EmberImages"
kept.Parent = ServerStorage
local function keep(name: string, size: Vector2, pixels: buffer)
	local was = kept:FindFirstChild(name)
	if was then
		was:Destroy()
	end
	local packed = EncodingService:CompressBuffer(pixels, Enum.CompressionAlgorithm.Zstd, 6)
	local text = buffer.tostring(EncodingService:Base64Encode(packed))
	local f = Instance.new("Folder")
	f.Name = name
	f:SetAttribute("Size", size)
	local CHUNK = 190000 -- a StringValue holds 200,000 characters at most
	local chunks = math.ceil(#text / CHUNK)
	f:SetAttribute("Chunks", chunks)
	for i = 1, chunks do
		local v = Instance.new("StringValue")
		v.Name = tostring(i)
		v.Value = string.sub(text, (i - 1) * CHUNK + 1, i * CHUNK)
		v.Parent = f
	end
	f.Parent = kept
end

-- images: 4 bytes width, 4 bytes height, then RGBA
local function readImage(name: string): (Vector2, buffer)
	local raw = buffer.fromstring(HttpService:GetAsync(BASE .. name .. ".rgba", true))
	local w, h = buffer.readu32(raw, 0), buffer.readu32(raw, 4)
	local pixels = buffer.create(w * h * 4)
	buffer.copy(pixels, 0, raw, 8)
	return Vector2.new(w, h), pixels
end
local images: { [string]: Content } = {}
local function image(name: string): Content
	if not images[name] then
		local size, pixels = readImage(name)
		local img = AssetService:CreateEditableImage({ Size = size })
		assert(img, "out of image memory at " .. name)
		img:WritePixelsBuffer(Vector2.zero, size, pixels)
		-- players get about 83 MB of editable images, so background ones have a
		-- half-size copy for play mode
		local ok, smallSize, smallPixels = pcall(readImage, name .. ".small")
		if ok then
			keep(name, smallSize, smallPixels)
		else
			keep(name, size, pixels)
		end
		images[name] = Content.fromObject(img)
	end
	return images[name]
end

-- Roblox .mesh 2.00
local function readMesh(name: string)
	local b = buffer.fromstring(HttpService:GetAsync(BASE .. name .. ".mesh", true))
	local at = #"version 2.00\n"
	local stride, faceSize = buffer.readu8(b, at + 2), buffer.readu8(b, at + 3)
	local verts, faces = buffer.readu32(b, at + 4), buffer.readu32(b, at + 8)
	at += 12
	-- the pools were baked inside out, so turn their faces and normals round
	local flip = string.find(name, "^sap") ~= nil or string.find(name, "^acid") ~= nil
	local way = if flip then -1 else 1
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
		N[i] = mesh:AddNormal(Vector3.new(f(3), f(4), f(5)) * way)
		U[i] = mesh:AddUV(Vector2.new(f(6), f(7)))
	end
	at += verts * stride
	for i = 0, faces - 1 do
		local o = at + i * faceSize
		local x = buffer.readu32(b, o) + 1
		local y = buffer.readu32(b, o + 4) + 1
		local z = buffer.readu32(b, o + 8) + 1
		if flip then
			y, z = z, y
		end
		if V[x] ~= V[y] and V[y] ~= V[z] and V[x] ~= V[z] then
			local face = mesh:AddTriangle(V[x], V[y], V[z])
			mesh:SetFaceNormals(face, { N[x], N[y], N[z] })
			mesh:SetFaceUVs(face, { U[x], U[y], U[z] })
		end
	end
	return mesh
end

-- how bright each self-lit piece is
local GLOW: { [string]: number } = { rim = 0.75, wayout = 0.65, acidA = 0.55, egg = 0.7 }
local whiteContent: Content?
local function white(): Content
	if not whiteContent then
		local img = AssetService:CreateEditableImage({ Size = Vector2.new(8, 8) })
		img:DrawRectangle(Vector2.zero, img.Size, Color3.new(1, 1, 1), 0, Enum.ImageCombineType.Overwrite)
		keep("white", img.Size, img:ReadPixelsBuffer(Vector2.zero, img.Size))
		whiteContent = Content.fromObject(img)
	end
	return whiteContent :: Content
end

local function look(p: MeshPart, info: any)
	p:SetAttribute("Tex", info.tex)
	p:SetAttribute("Mask", if info.kind == "body" then info.glow else "white")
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
		local s = AssetService:CreateSurfaceAppearanceAsync({
			ColorMap = image(info.tex),
			EmissiveMask = white(),
			RoughnessMap = white(),
		})
		s.EmissiveStrength = GLOW[info.piece] or 1
		s.Parent = p
		p.CastShadow = false
	elseif info.kind == "leaf" then
		p.DoubleSided = info.tex ~= "leaf_blades" -- the grass mesh has both sides
		p.CastShadow = info.tier ~= 4
		local s = AssetService:CreateSurfaceAppearanceAsync({
			ColorMap = image(info.tex),
			EmissiveMask = white(),
			RoughnessMap = white(),
		})
		-- a little blue light of their own turns shaded leaves teal, as painted
		s.EmissiveTint = Color3.fromRGB(0, 70, 255)
		s.EmissiveStrength = if info.tex == "leaf_blades" then 0 else 0.4
		s.AlphaMode = Enum.AlphaMode.Transparency
		s.Parent = p
	elseif info.glow then
		local s = AssetService:CreateSurfaceAppearanceAsync({
			ColorMap = image(info.tex),
			EmissiveMask = image(info.glow),
			RoughnessMap = white(),
		})
		s.EmissiveTint = Color3.fromRGB(255, 104, 16)
		s.EmissiveStrength = 9
		s.Color = Color3.fromRGB(176, 184, 180) -- darker bark, so the cracks lead
		s.Parent = p
	else
		-- fully rough, because the painting has no highlights
		local s = AssetService:CreateSurfaceAppearanceAsync({ ColorMap = image(info.tex), RoughnessMap = white() })
		if string.find(info.piece, "^sap") then
			s.Color = Color3.fromRGB(12, 5, 22) -- near black with a hint of purple
		elseif info.piece == "ground" then
			s.Color = Color3.fromRGB(186, 204, 190) -- dimmer, so the exit leads
		end
		s.Parent = p
	end
end

if wants("art") then
	local art = fresh("Art")
	local first: { [string]: MeshPart } = {}
	local started = os.clock()
	for i, info in scene.parts do
		local p: MeshPart
		if first[info.mesh] then
			p = first[info.mesh]:Clone()
		else
			p = AssetService:CreateMeshPartAsync(content(readMesh(info.mesh)))
			look(p, info)
			first[info.mesh] = p
			task.wait()
		end
		p.Name = info.mesh
		p:SetAttribute("Piece", info.piece)
		p.Size = Vector3.new(info.size[1], info.size[2], info.size[3])
		p.CFrame = CFrame.new(table.unpack(info.cf))
		p.Parent = art
	end
	-- The painted sky, on six big panels: a Sky object ignores images that are
	-- not uploaded. All normals point down, so the sun lights no panel more.
	local sky = fresh("SkyPanels")
	local eye, far = Vector3.new(0, 16, 0), 340
	for face, place in
		{
			SkyFt = { Vector3.new(0, 0, -1), Vector3.yAxis },
			SkyRt = { Vector3.new(1, 0, 0), Vector3.yAxis },
			SkyBk = { Vector3.new(0, 0, 1), Vector3.yAxis },
			SkyLf = { Vector3.new(-1, 0, 0), Vector3.yAxis },
			SkyUp = { Vector3.new(0, 1, 0), Vector3.zAxis },
			SkyDn = { Vector3.new(0, -1, 0), -Vector3.zAxis },
		}
	do
		local toward, up = place[1], place[2]
		local right = toward:Cross(up)
		local quad = AssetService:CreateEditableMesh()
		local down = quad:AddNormal(-Vector3.yAxis)
		local v, uv = {}, {}
		for i, c in { { -1, 1 }, { -1, -1 }, { 1, -1 }, { 1, 1 } } do
			v[i] = quad:AddVertex((right * c[1] + up * c[2]) * far)
			uv[i] = quad:AddUV(Vector2.new((c[1] + 1) / 2, (1 - c[2]) / 2))
		end
		for _, t in { { 1, 2, 3 }, { 1, 3, 4 } } do
			local tri = quad:AddTriangle(v[t[1]], v[t[2]], v[t[3]])
			quad:SetFaceNormals(tri, { down, down, down })
			quad:SetFaceUVs(tri, { uv[t[1]], uv[t[2]], uv[t[3]] })
		end
		local panel = AssetService:CreateMeshPartAsync(content(quad))
		panel.Name = face
		panel.Anchored = true
		panel.CanCollide = false
		panel.CanQuery = false
		panel.CanTouch = false
		panel.CastShadow = false
		panel.DoubleSided = true
		panel:SetAttribute("Tex", face)
		panel:SetAttribute("Mask", "white")
		panel.Position = eye + toward * far
		local s = AssetService:CreateSurfaceAppearanceAsync({
			ColorMap = image(face),
			EmissiveMask = white(),
			RoughnessMap = white(),
		})
		s.EmissiveStrength = 1.5
		s.Color = Color3.fromRGB(255, 255, 216)
		s.Parent = panel
		panel.Parent = sky
	end
	print(("art: %d parts in %.1f s"):format(#scene.parts, os.clock() - started))
end

if wants("solid") then
	-- something simple to walk on, and walls at the tree line
	local solid = fresh("Collision")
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
end

if wants("light") then
	-- light
	for _, e in Lighting:GetChildren() do
		e:Destroy()
	end
	local L: any = Lighting
	L.LightingStyle = Enum.LightingStyle.Realistic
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
	L.Brightness = 2.2
	L.Ambient = Color3.fromRGB(52, 80, 88)
	L.OutdoorAmbient = Color3.fromRGB(64, 102, 108)
	L.ColorShift_Top = Color3.fromRGB(255, 226, 150)
	L.EnvironmentDiffuseScale = 0
	L.EnvironmentSpecularScale = 0
	L.ExposureCompensation = -0.2
	L.ShadowSoftness = 0.3
	L.FogColor = Color3.fromRGB(124, 164, 116)
	L.FogStart = 70
	L.FogEnd = 700
	local function fx(class: string, props: { [string]: any }, parent: Instance)
		local e: any = Instance.new(class)
		for k, v in props do
			e[k] = v
		end
		e.Parent = parent
		return e
	end
	fx("BloomEffect", { Intensity = 0.5, Size = 24, Threshold = 1.4 }, Lighting)
	fx(
		"ColorCorrectionEffect",
		{ Saturation = 0.1, Contrast = 0.06, TintColor = Color3.fromRGB(255, 255, 240) },
		Lighting
	)
	fx("SunRaysEffect", { Intensity = 0.05, Spread = 0.7 }, Lighting)

	-- lamps, embers, spores, light shafts
	local air = fresh("Air")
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
			{ Vector3.new(7, 9, -34), Color3.fromHex("FF7A28"), 40, 2.5 },
			{ Vector3.new(7, 8, -23), Color3.fromHex("FF8A38"), 30, 1 },
			{ Vector3.new(-46, 14, -20), Color3.fromHex("58C6A8"), 46, 1.2 },
			{ Vector3.new(46, 14, -8), Color3.fromHex("58C6A8"), 46, 1.2 },
			{ Vector3.new(22, 3, -5), Color3.fromHex("B8FF50"), 16, 1.6 },
		}
	do
		fx(
			"PointLight",
			{ Color = l[2], Range = l[3], Brightness = l[4], Shadows = false },
			anchor(CFrame.new(l[1]), Vector3.one)
		)
	end
	local function motes(cf: CFrame, size: Vector3, color: Color3, rate: number, rise: number)
		fx("ParticleEmitter", {
			Texture = "rbxasset://textures/particles/sparkles_main.dds",
			Color = ColorSequence.new(color),
			LightEmission = 1,
			LightInfluence = 0,
			Brightness = 3,
			Size = NumberSequence.new(0.36),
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
	motes(CFrame.new(4, 10, -26), Vector3.new(40, 18, 18), Color3.fromHex("FF8A24"), 60, 3)
	motes(CFrame.new(0, 12, 0), Vector3.new(80, 22, 70), Color3.fromHex("E8FFB0"), 40, 0.6)
	local SHAFT_LAYERS = 10
	for _, r in { { -20, 12, 13 }, { 6, 6, 20 }, { 30, 18, 12 }, { -40, 24, 9 } } do
		local cf = CFrame.new(r[1], 0, -r[2]) * CFrame.Angles(0, 0, math.rad(-24))
		local top, foot = anchor(cf * CFrame.new(0, 95, 0), Vector3.one), anchor(cf * CFrame.new(0, -2, 0), Vector3.one)
		local a0, a1 = fx("Attachment", {}, top), fx("Attachment", {}, foot)
		-- layers of growing width give the shaft a soft edge without a texture
		for layer = 1, SHAFT_LAYERS do
			local wide = layer / SHAFT_LAYERS
			fx("Beam", {
				Attachment0 = a0,
				Attachment1 = a1,
				Width0 = r[3] * 0.8 * wide,
				Width1 = r[3] * 1.5 * wide,
				FaceCamera = true,
				Segments = 12,
				LightEmission = 0.5,
				LightInfluence = 0,
				Color = ColorSequence.new(Color3.fromHex("DDF2B4")),
				Transparency = NumberSequence.new({
					NumberSequenceKeypoint.new(0, 0.965),
					NumberSequenceKeypoint.new(0.75, 0.968),
					NumberSequenceKeypoint.new(1, 1),
				}),
			}, top)
		end
	end

	-- the same two views as the approved pictures
	local views = fresh("Views")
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
end

local SKIN = [==[
-- Puts the textures back for this player (see studio_preview.final.luau).
local AssetService = game:GetService("AssetService")
local EncodingService = game:GetService("EncodingService")
local images = game:GetService("ReplicatedStorage"):WaitForChild("EmberImages")
local root = workspace:WaitForChild("Emberfall")
local loaded, made, failed, count = {}, {}, {}, 0
local function image(name)
	if name and loaded[name] == nil then
		local ok, img = pcall(function()
			local f = images:WaitForChild(name)
			local parts = {}
			for i = 1, f:GetAttribute("Chunks") do
				parts[i] = f:WaitForChild(tostring(i)).Value
			end
			local packed = EncodingService:Base64Decode(buffer.fromstring(table.concat(parts)))
			local pixels = EncodingService:DecompressBuffer(packed, Enum.CompressionAlgorithm.Zstd)
			local new = AssetService:CreateEditableImage({ Size = f:GetAttribute("Size") })
			assert(new, "out of image memory")
			new:WritePixelsBuffer(Vector2.zero, new.Size, pixels)
			return new
		end)
		loaded[name] = ok and img and Content.fromObject(img) or false
		if not loaded[name] then
			table.insert(failed, name .. ": " .. tostring(img))
		end
	end
	return name and loaded[name] or nil
end
local function skin(part)
	local old, tex = part:FindFirstChildOfClass("SurfaceAppearance"), part:GetAttribute("Tex")
	if not (old and tex and image(tex)) then
		return
	end
	if not made[part.Name] then
		local s = AssetService:CreateSurfaceAppearanceAsync({
			ColorMap = image(tex),
			EmissiveMask = image(part:GetAttribute("Mask")),
			RoughnessMap = image("white"),
		})
		s.AlphaMode = old.AlphaMode
		s.Color = old.Color
		s.EmissiveTint = old.EmissiveTint
		s.EmissiveStrength = old.EmissiveStrength
		made[part.Name] = s
	end
	made[part.Name]:Clone().Parent = part
	old:Destroy()
	count += 1
	if count % 8 == 0 then
		task.wait()
	end
end
local started = os.clock()
for _, folder in { "Art", "SkyPanels" } do
	local from = root:WaitForChild(folder)
	while #from:GetChildren() < (if folder == "Art" then 285 else 6) do
		task.wait(0.1) -- the parts arrive a little after this script starts
	end
	for _, part in from:GetChildren() do
		local ok, why = pcall(skin, part)
		if not ok then
			table.insert(failed, part.Name .. ": " .. tostring(why))
		end
	end
end
workspace:SetAttribute("EmberSkin", ("%d parts in %.1f s, %d failed %s"):format(count, os.clock() - started, #failed, table.concat(failed, "; ", 1, math.min(5, #failed))))
]==]
local scripts = game:GetService("StarterPlayer"):WaitForChild("StarterPlayerScripts")
local was = scripts:FindFirstChild("EmberSkin")
if was then
	was:Destroy()
end
local skin = Instance.new("LocalScript")
skin.Name = "EmberSkin"
skin.Source = SKIN
skin.Parent = scripts

-- Meshes that load while the images arrive get stuck, so the images wait.
local SEND = [==[
local Players = game:GetService("Players")
local images = game:GetService("ServerStorage"):WaitForChild("EmberImages")
local out = Instance.new("Folder")
out.Name = "EmberImages"
out.Parent = game:GetService("ReplicatedStorage")
while #Players:GetPlayers() == 0 do
	task.wait(0.5)
end
task.wait(15)
for _, f in images:GetChildren() do
	f.Parent = out
	task.wait(0.15)
end
]==]
local ServerScriptService = game:GetService("ServerScriptService")
local before = ServerScriptService:FindFirstChild("EmberSend")
if before then
	before:Destroy()
end
local send = Instance.new("Script")
send.Name = "EmberSend"
send.Source = SEND
send.Parent = ServerScriptService
