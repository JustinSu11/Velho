--!strict
-- Builds The Last Watch in Studio from out/, served by serve.py on localhost:8765.
-- Run it in the command bar of an EMPTY test place. Nothing gets uploaded.
-- Color comes from painted corners, and the surface from our own textures
-- (paint.py), which repeat over the parts as material variants.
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

-- Sun shining past leaves turns them cream, whatever their color. So the normals of crowns, moss and ivy never
-- face it. DoubleSided would flip those normals on the back, so such cards get a real back side instead.
-- Green bushes keep the sun: they stand low and look good in it.
local function isShy(name: string): boolean
	if string.find(name, "_card") or string.find(name, "_blade") then
		return name ~= "bush_card"
	end
	return string.find(name, "_leaf") ~= nil
		and (string.find(name, "tree") or string.find(name, "^pine") or string.find(name, "^giant")) ~= nil
end

local RIM = Color3.fromRGB(150, 112, 66) -- the edge of the oil, or it's a dark spot on dark ground

-- how much of its painted color a corner keeps, by its height in the world, or nil where paint stays as it is
local function toner(name: string): ((number) -> Color3)?
	local function between(low: number, high: number, foot: Color3, top: Color3): (number) -> Color3
		return function(y: number): Color3
			return foot:Lerp(top, math.clamp((y - low) / (high - low), 0, 1))
		end
	end
	if string.find(name, "^drift") then -- fallen leaves get only the bluish shade, which turns them black and green
		return between(0, 1, Color3.new(1.6, 1.15, 0.6), Color3.new(1.6, 1.15, 0.6))
	end
	if string.find(name, "^sward_dead") then -- dry grass is pale to begin with
		return between(0, 1, Color3.new(0.58, 0.54, 0.34), Color3.new(0.58, 0.54, 0.34))
	end
	if string.find(name, "^sward") then -- facing up, grass takes the full sun, which bleaches it to cream
		return between(0, 1, Color3.new(0.74, 0.76, 0.5), Color3.new(0.74, 0.76, 0.5))
	end
	return nil
end

-- triangle files: a count, then points, normals and colors, three corners each
local function readMesh(name: string, height: number): EditableMesh
	local tone = toner(name)
	local b = buffer.fromstring(HttpService:GetAsync(BASE .. name .. ".tri", true))
	local count = buffer.readu32(b, 0)
	local normals, colors = 4 + count * 36, 4 + count * 72
	local uvs = colors + count * 9
	local cut = buffer.len(b) > uvs -- cut-outs carry their place in the picture too
	local shy = isShy(name)
	local low = string.find(name, "^sward") -- grass takes the light of the ground under it. Fallen leaves would shine like water
	-- Lamps leave a white glint on oil, and the sun turns some puddles pale. Facing down, they keep their painted color.
	local flat = name == "ground_oil" or string.find(name, "_water") ~= nil
	local lift = if name == "ground_oil" then 1.5 else 1 -- without lamp or sun light, oil needs brighter paint
	local mesh = AssetService:CreateEditableMesh()
	assert(mesh, "out of mesh memory at " .. name)
	local points: { [string]: number } = {}
	local shades: { [string]: number } = {}
	local ways: { [string]: number } = {}
	local function vec(at: number): Vector3
		return Vector3.new(buffer.readf32(b, at), buffer.readf32(b, at + 4), buffer.readf32(b, at + 8))
	end
	local oil: { { number } } = {}
	local shared: { [string]: number } = {} -- how many triangles use an edge: at the rim it's one
	for t = 0, count - 1 do
		local v: { number }, n: { number }, c: { number } = {}, {}, {}
		for k = 0, 2 do
			local i = t * 3 + k
			local p, w, s =
				vec(4 + i * 12), buffer.readstring(b, normals + i * 12, 12), buffer.readstring(b, colors + i * 3, 3)
			local key = string.format("%.3f,%.3f,%.3f", p.X, p.Y, p.Z)
			points[key] = points[key] or mesh:AddVertex(p)
			if not ways[w] then
				local way = vec(normals + i * 12)
				if low then
					way = Vector3.yAxis
				elseif shy then
					way = (way * Vector3.new(0.6, 0, 0.6) - Vector3.yAxis * 0.8).Unit
				elseif flat then
					way = -Vector3.yAxis
				end
				ways[w] = mesh:AddNormal(way)
			end
			local worn = Color3.new(1, 1, 1)
			if string.find(name, "_baked_") then
				s = "\255\255\255" -- its picture has the color
			end
			if tone then
				local y = math.round((p.Y + height) / 2) * 2 -- in steps, or every corner needs a color of its own
				worn = tone(y)
				s ..= y
			end
			if not shades[s] then
				local red, green, blue = string.byte(s, 1, 3)
				if name == "shrooms_cloth" and math.min(red, green, blue) > 150 then -- white stems glow by the campfire
					worn = Color3.new(0.62, 0.58, 0.5)
				end
				shades[s] = mesh:AddColor(
					Color3.fromRGB(
						math.min(red * lift * worn.R, 255),
						math.min(green * lift * worn.G, 255),
						math.min(blue * lift * worn.B, 255)
					),
					1
				)
			end
			v[k + 1], n[k + 1], c[k + 1] = points[key], ways[w], shades[s]
		end
		if v[1] ~= v[2] and v[2] ~= v[3] and v[1] ~= v[3] then
			local face = mesh:AddTriangle(v[1], v[2], v[3])
			mesh:SetFaceNormals(face, n)
			mesh:SetFaceColors(face, c)
			if name == "ground_oil" then
				table.insert(oil, { face, v[1], v[2], v[3], c[1], c[2], c[3] })
				for k = 1, 3 do
					local p, q = v[k], v[k % 3 + 1]
					local edge = math.min(p, q) .. " " .. math.max(p, q)
					shared[edge] = (shared[edge] or 0) + 1
				end
			end
			if cut then
				local w: { number } = {}
				for k = 0, 2 do
					local i = uvs + (t * 3 + k) * 8
					w[k + 1] = mesh:AddUV(Vector2.new(buffer.readf32(b, i), buffer.readf32(b, i + 4)))
				end
				mesh:SetFaceUVs(face, w)
				if shy then
					local back = mesh:AddTriangle(v[1], v[3], v[2])
					mesh:SetFaceNormals(back, { n[1], n[3], n[2] })
					mesh:SetFaceColors(back, { c[1], c[3], c[2] })
					mesh:SetFaceUVs(back, { w[1], w[3], w[2] })
				end
			end
		end
	end
	if #oil > 0 then
		local rim: { [number]: boolean } = {}
		for edge, uses in shared do
			if uses == 1 then
				local p, q = string.match(edge, "(%d+) (%d+)")
				rim[tonumber(p) :: number], rim[tonumber(q) :: number] = true, true
			end
		end
		local near: { [number]: boolean } = {} -- the outermost corners lie under the ground, so the next ring gets the color too
		for _, f in oil do
			if rim[f[2]] or rim[f[3]] or rim[f[4]] then
				near[f[2]], near[f[3]], near[f[4]] = true, true, true
			end
		end
		local dull = mesh:AddColor(RIM, 1) -- its normals keep facing down: facing up, a lamp left a white glint on it
		for _, f in oil do
			local c = {}
			for k = 1, 3 do
				c[k] = if near[f[k + 1]] then dull else f[k + 4]
			end
			mesh:SetFaceColors(f[1], c)
		end
	end
	return mesh
end

-- our own textures: 4 bytes width, 4 bytes height, then RGBA
local MaterialService = game:GetService("MaterialService")
local SHADE = 0.9 -- the color textures times this, or surfaces come out brighter than their painted colors
local images: { [string]: Content } = {}
local function drawn(size: Vector2, pixels: buffer): Content
	local img = AssetService:CreateEditableImage({ Size = size })
	assert(img, "out of image memory")
	img:WritePixelsBuffer(Vector2.zero, size, pixels)
	-- a variant takes the image itself without an error, but then draws nothing
	local ok, content = AssetService:CreateDataModelContentAsync(Content.fromObject(img))
	assert(ok == Enum.CreateContentResult.Success, "image content")
	img:Destroy()
	return content
end
local function image(name: string, shade: number?): Content
	if not images[name] then
		local raw = buffer.fromstring(HttpService:GetAsync(BASE .. name .. ".rgba", true))
		local size = Vector2.new(buffer.readu32(raw, 0), buffer.readu32(raw, 4))
		local pixels = buffer.create(size.X * size.Y * 4)
		buffer.copy(pixels, 0, raw, 8)
		if shade then
			for i = 0, buffer.len(pixels) - 4, 4 do
				for c = i, i + 2 do
					buffer.writeu8(pixels, c, buffer.readu8(pixels, c) * shade)
				end
			end
		end
		images[name] = drawn(size, pixels)
	end
	return images[name]
end
-- Mirror smooth: the sun's shine shrinks to a point. Any rougher and it covers sunlit water and oil in cream.
local still = buffer.create(16 * 16 * 4)
for i = 3, buffer.len(still) - 1, 4 do
	buffer.writeu8(still, i, 255)
end
local STILL = drawn(Vector2.new(16, 16), still)
for mat, skin in scene.skins do
	local name = "LastWatch_" .. mat
	local old = MaterialService:FindFirstChild(name)
	if old then
		old:Destroy()
	end
	local v: any = Instance.new("MaterialVariant")
	v.Name = name
	v.BaseMaterial = (Enum.Material :: any)[scene.materials[mat]]
	v.StudsPerTile = skin[2]
	v.ColorMapContent = image(skin[1], SHADE)
	v.NormalMapContent = image(skin[1] .. "_n")
	v.RoughnessMapContent = if skin[1] == "ripple"
		then STILL
		else image(if mat == "pave" then "damp" elseif mat == "wood" or mat == "beam" then "worn" else "rough")
	v.Parent = MaterialService
end

-- Stones with a picture of their own (bake.py): color and bumps together, so nothing jumps between two triangles.
local skins: { [string]: SurfaceAppearance } = {}
local function baked(mat: string): SurfaceAppearance
	if not skins[mat] then
		local s: any = Instance.new("SurfaceAppearance")
		s.ColorMapContent = image(mat)
		s.NormalMapContent = image(mat .. "_n")
		s.RoughnessMapContent = image("rough")
		skins[mat] = s
	end
	return skins[mat]:Clone()
end
local function isBaked(mat: string): boolean
	return string.find(mat, "^baked_") ~= nil
end
-- how bright each kind stands in its place
local function wash(info: any): Color3
	local t = info.tint
	if string.find(info.piece, "^stone_") then
		return Color3.new(0.68, 0.68, 0.64) -- the standing stones: less chalky
	elseif info.piece == "warden_shy" then
		return Color3.new(t * 0.6, t * 0.63, t * 0.66) -- the left giant of the middle view stands back in the haze
	elseif info.piece == "warden_broken" then
		return Color3.new(t * 0.43, t * 0.43, t * 0.45) -- the sun hits it, and it is the first thing at the left edge
	elseif info.piece == "warden_lit" then
		return Color3.new(0.72, 0.7, 0.68) -- darker than the gate between them, which stays the brightest
	elseif info.piece == "warden" then
		return Color3.new(0.5, 0.5, 0.5) -- its lamp turns it to chalk
	elseif info.piece == "warden_worn" then
		return Color3.new(0.52, 0.5, 0.47) -- the cool lamps beside it turn it white
	end
	return Color3.new(t, t, t)
end

local HARD = { stone = true, rock = true, wood = true, beam = true, bark = true }
-- the glowing colors, held back so that they don't burn out to white or yellow
local DIM: { [string]: Color3 } = {
	acid = Color3.new(0.6, 0.56, 0.45),
	glow = Color3.new(0.6, 0.64, 0.66),
	fire = Color3.new(0.85, 0.6, 0.5),
}
local GLOW: { [string]: number } = { acid = 0.12, glow = 0.1, fire = 0, glass = 0.45, water = 0.05 }
-- the one key light: a low warm sun through the trees. It lays the golden path.
Lighting.ClockTime = 10.6
Lighting.GeographicLatitude = -28
local SUN = Lighting:GetSunDirection()
-- Tree crowns cast shadows, or the sun leaks through and leaves white slivers on the edges behind them.
-- Only these let it through, where their shadow would fall on the middle.
local OPEN: { [string]: boolean } = { tree_a = true, tree_b = true, giant = true }
-- Only shapes that something can bump into need an exact collision shape. It takes long to work out.
local bumped: { [string]: boolean } = {}
for _, info in scene.parts do
	if info.solid then
		bumped[info.mesh] = true
	end
end
local art, started = folder("Art"), os.clock()
local first: { [string]: MeshPart } = {}
for _, info in scene.parts do
	local mat: string = scene.meshes[info.mesh].mat
	local made = first[info.mesh]
	if not made then
		local editable = readMesh(info.mesh, info.pos[2])
		local ok, content = AssetService:CreateDataModelContentAsync(Content.fromObject(editable))
		assert(ok == Enum.CreateContentResult.Success, "content: " .. info.mesh)
		editable:Destroy()
		-- The exact shape of one hood takes up to 80 seconds. On a standing giant it hangs 55 studs up, where nobody
		-- can touch it. The fallen head lies in reach, so it stays exact.
		local highHood = string.find(info.mesh, "_baked_hood") and info.piece ~= "warden_head"
		-- a hull fills hollows, and a cliff's hollow holds the arrival
		local shape = if highHood
				or (mat == "rock" or string.find(info.mesh, "^boulder")) and not string.find(info.mesh, "^cliff")
			then Enum.CollisionFidelity.Hull
			else Enum.CollisionFidelity.PreciseConvexDecomposition
		made = AssetService:CreateMeshPartAsync(content, {
			CollisionFidelity = if (HARD[mat] or isBaked(mat)) and bumped[info.mesh]
				then shape
				else Enum.CollisionFidelity.Box,
		})
		made.Anchored = true
		made.CanTouch = false
		made.Color = Color3.new(1, 1, 1)
		made.Material = (Enum.Material :: any)[scene.materials[mat]]
		made.MaterialVariant = if scene.skins[mat] then "LastWatch_" .. mat else ""
		if info.mesh == "wagon_metal" then -- smooth iron mirrors the campfire, which turns the hub of a wheel white
			made.Material = Enum.Material.Wood
			made.MaterialVariant = "LastWatch_root"
		end
		made.Transparency = GLOW[mat] or 0
		made.CastShadow = not (
			mat == "acid"
			or mat == "glow"
			or mat == "fire"
			or mat == "water"
			or mat == "pave"
			or mat == "damp"
			or info.piece == "ground"
		)
		if isBaked(mat) then
			baked(mat).Parent = made
		end
		if mat == "card" or mat == "blade" then
			made.DoubleSided = not isShy(info.mesh)
			-- A SurfaceAppearance ignores the painted colors, so this is a plain texture.
			made.TextureContent = image(mat, SHADE)
			made.Transparency = 0.02 -- at 0 the clear parts of the picture turn into solid boxes
		end
		first[info.mesh] = made
		task.wait()
	end
	local p = made:Clone()
	p.Name = info.mesh
	p.Color = DIM[mat] or Color3.new(info.tint, 0.5 + info.tint / 2, info.tint)
	local own = p:FindFirstChildOfClass("SurfaceAppearance")
	if own then
		own.Color = wash(info)
	end
	if info.mesh == "wall_c_stone" and info.pos[1] > 0 then
		p.Color = Color3.new(0.5, 0.5, 0.52) -- sun and campfire both reach this wall
	end
	p.CanCollide = info.solid and (HARD[mat] == true or isBaked(mat))
	p.CanQuery = p.CanCollide
	p.Size = Vector3.new(info.size[1], info.size[2], info.size[3])
	p.CFrame = CFrame.new(info.pos[1], info.pos[2], info.pos[3]) * CFrame.Angles(0, math.rad(info.yaw), 0)
	local far = info.pos[1] ^ 2 + info.pos[3] ^ 2 > 150 ^ 2 or info.piece == "giant"
	if
		far
		or string.find(info.piece, "^grass")
		or info.piece == "flowers"
		or info.piece == "fern"
		or string.find(info.piece, "^sward")
		or string.find(info.piece, "^drift")
	then
		p.CastShadow = false
	end
	if
		(mat == "leaf" or mat == "card")
		and (string.find(info.piece, "tree") or string.find(info.piece, "^pine") or info.piece == "giant")
	then
		local lands = p.Position - SUN * (p.Position.Y / SUN.Y)
		local reach = 55 + math.max(p.Size.X, p.Size.Z) / 2
		p.CastShadow = not (
			p.Position.Z < -120
			and OPEN[info.piece]
			and Vector2.new(lands.X, lands.Z).Magnitude < reach
		)
	end
	p.Parent = art
end
print(("art: %d parts, %.1f s"):format(#scene.parts, os.clock() - started))

-- Leaves among the far crowns, only for their shade. The small ones break the round shadow of a giant's head and the edge
-- of the sunlit paving into leaf shade. The large ones keep the low sun off the edges of the two giants at the gate and of
-- the stone before the acid: it comes from behind them and draws thin, broken white lines.
-- Not bushes: the sun turns those cream, and they show as a white spot. Where the shade falls, how high, how large.
for i, s in
	{
		{ Vector3.new(2, 0, -18), 125, 20 },
		{ Vector3.new(6, 0, -11), 125, 20 },
		{ Vector3.new(13, 0, -7), 125, 20 },
		{ Vector3.new(21, 0, -9), 125, 20 },
		{ Vector3.new(27, 0, -15), 125, 20 },
		{ Vector3.new(9, 0, -24), 125, 20 },
		{ Vector3.new(-12, 0, -4), 125, 20 },
		{ Vector3.new(-8, 0, -16), 125, 20 },
		{ Vector3.new(50, 50, -110), 105, 90 },
		{ Vector3.new(-50, 50, -110), 105, 90 },
		{ Vector3.new(34, 9, -24), 118, 42 },
	}
do
	local at: Vector3 = s[1]
	local p = first.tree_c_card:Clone()
	p.Name = "ShadeLeaves"
	p.CanCollide, p.CanQuery, p.CastShadow = false, false, true
	p.Size = p.Size.Unit * s[3]
	p.CFrame = CFrame.new(at + SUN * ((s[2] - at.Y) / SUN.Y)) * CFrame.Angles(0, i * 2.4, 0)
	p.Parent = art
end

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
for k = 0, 63 do
	local a = k / 64 * 2 * math.pi
	local far = (math.abs(math.cos(a) / scene.size[1]) ^ 3 + math.abs(math.sin(a) / scene.size[2]) ^ 3) ^ (-1 / 3)
		* 1.02
	local at = Vector3.new(math.cos(a) * far, 30, -math.sin(a) * far)
	if not (at.Z < 0 and math.abs(at.X) < 14) then
		block(Vector3.new(14, 80, 1), CFrame.lookAt(at, Vector3.new(0, 30, 0)))
	end
end
-- the bars at the top of the gate stairs: without this you walk through them and fall out of the map
block(Vector3.new(16, 24, 1), CFrame.new(0, 16, -129))
local spawnPad = Instance.new("SpawnLocation")
spawnPad.Anchored = true
spawnPad.Transparency = 1
spawnPad.CanCollide = false
spawnPad.Size = Vector3.new(8, 1, 8)
spawnPad.CFrame = CFrame.new(scene.spawn[1], scene.spawn[2] + 1, scene.spawn[3] - 6) -- the cliff starts right behind it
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
L.Brightness = 3.1
L.Ambient = Color3.fromRGB(134, 150, 172)
L.OutdoorAmbient = Color3.fromRGB(140, 160, 184)
L.ColorShift_Top = Color3.fromRGB(255, 216, 168) -- any yellower, and the paving outshines the gate
L.EnvironmentDiffuseScale = 0.35
L.EnvironmentSpecularScale = 0.05
L.ExposureCompensation = 0.1
L.ShadowSoftness = 0.6
L.GlobalShadows = true
local HAZE = Color3.fromRGB(132, 158, 168) -- paler and cooler than anything near
-- Plain fog, and a dome in nearly the same color: far things melt into the sky.
L.FogColor = HAZE
-- Clear round the player, then thicker with every layer: stones, giants, trees, cliffs.
L.FogStart = 90
L.FogEnd = 450
-- The dome below hides this sky, but water mirrors it: black, or puddles turn bright blue.
local mirrored: { [string]: any } = { CelestialBodiesShown = false, StarCount = 0 }
for _, side in { "Bk", "Dn", "Ft", "Lf", "Rt", "Up" } do
	mirrored["Skybox" .. side] = "rbxasset://textures/blackBkg_square.png"
end
fx("Sky", mirrored, Lighting)
fx("BloomEffect", { Intensity = 0.45, Size = 26, Threshold = 1.5 }, Lighting)
fx("ColorCorrectionEffect", { Saturation = 0.05, Contrast = 0.1, TintColor = Color3.fromRGB(255, 253, 244) }, Lighting)
fx("SunRaysEffect", { Intensity = 0.06, Spread = 0.8 }, Lighting)

do
	local dome = AssetService:CreateEditableMesh()
	local down = dome:AddNormal(-Vector3.yAxis)
	local rings: { { number } } = {}
	local tones: { { number } } = {}
	for i = 0, 33 do
		local a = math.rad((i - 9) * 3.75)
		rings[i + 1] = {}
		tones[i + 1] = {}
		local tone = HAZE:Lerp(Color3.fromRGB(52, 78, 100), math.max(i - 9, 0) / 24)
		for k = 0, 95 do
			local b = k / 96 * 2 * math.pi
			-- the sky is palest behind the last tower
			local pale = math.max(-math.sin(b), 0) ^ 6 * math.max(1 - math.abs(i - 13.5) / 12, 0)
			-- torn clouds, brightest behind the tower
			local x, y = math.cos(b) * 2.6, math.sin(b) * 2.6
			local cloud = math.noise(x, y, i * 0.14) + 0.5 * math.noise(x * 2.3, y * 2.3, i * 0.3 + 7)
			tone = tone:Lerp(Color3.fromRGB(176, 196, 200), math.clamp(cloud * 0.9, 0, 0.55))
			tones[i + 1][k + 1] = dome:AddColor(tone:Lerp(Color3.fromRGB(226, 230, 196), pale * 0.85), 1)
			rings[i + 1][k + 1] = dome:AddVertex(
				Vector3.new(math.cos(b) * math.cos(a) * 760, math.sin(a) * 460 - 60, math.sin(b) * math.cos(a) * 760)
			)
		end
	end
	for i = 1, 33 do
		for k = 1, 96 do
			local m = k % 96 + 1
			for _, t in { { i, k, i, m, i + 1, m }, { i, k, i + 1, m, i + 1, k } } do
				local face = dome:AddTriangle(rings[t[1]][t[2]], rings[t[3]][t[4]], rings[t[5]][t[6]])
				dome:SetFaceNormals(face, { down, down, down })
				dome:SetFaceColors(face, { tones[t[1]][t[2]], tones[t[3]][t[4]], tones[t[5]][t[6]] })
			end
		end
	end
	local _, content = AssetService:CreateDataModelContentAsync(Content.fromObject(dome))
	local sky = AssetService:CreateMeshPartAsync(content)
	sky.Name = "SkyDome"
	sky.Anchored, sky.CanCollide, sky.CanQuery, sky.CanTouch, sky.CastShadow = true, false, false, false, false
	sky.DoubleSided = true
	sky.Material = Enum.Material.Neon
	sky.Color = Color3.fromRGB(120, 120, 120) -- from the air, with little fog, full color glares
	sky.Position = Vector3.new(0, 90, 0)
	sky.Parent = root
end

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
local PALE = Color3.fromRGB(226, 222, 234)
local WARM, SICK = Color3.fromRGB(255, 186, 116), Color3.fromRGB(120, 255, 60)
for _, l in scene.lights do
	local at = Vector3.new(l.at[1], l.at[2], l.at[3])
	if l.kind == "pale" then -- lower and nearer the middle, or it burns white spots into the treetops
		at = Vector3.new(at.X * 0.92, at.Y - 18, at.Z * 0.92)
	end
	local strong: number = l.strong
	local inside = at.Z < -105 and at.Y < 20
	if l.kind == "pale" then
		strong *= 0.4
	elseif inside then -- at the top of the passage, the brightest spot of the way on
		at = Vector3.new(0, 15, -119)
		strong = 4.5
	elseif at.Z < -93 and at.Y < 20 then -- in front of the gate, or its stone turns yellow
		strong = 0.45
	elseif l.range == 50 then -- the campfire
		strong *= 1.3
	end
	local range: number = l.range
	if l.kind == "sick" then
		range *= 0.55 -- further out it paints the standing stones green
	elseif range == 50 then
		range = 42 -- further out the campfire turns a trunk orange that stands alone in the view of the giant
	elseif inside then
		range = 30
	end
	fx("PointLight", {
		Color = if l.kind == "warm" and at.Z > 80
			then Color3.fromRGB(255, 222, 186) -- at the arrival, or the soil turns orange
			elseif l.kind == "warm" then WARM
			elseif l.kind == "pale" then PALE
			else SICK,
		Range = range,
		Brightness = strong,
		Shadows = false,
	}, anchor(at))
end
-- light that the sunlit paving throws back onto the dark side of the well. Further left it bleaches a standing stone
fx(
	"PointLight",
	{ Color = Color3.fromRGB(255, 228, 184), Range = 18, Brightness = 0.7, Shadows = false },
	anchor(Vector3.new(-18, 8, 3))
)
-- a lamp from below the chin's height lights each giant's face, not its body
for _, info in scene.parts do
	if string.find(info.mesh, "_baked_hood") and info.piece ~= "warden_head" then
		local lit = string.find(info.mesh, "_lit") ~= nil
		local head = Vector3.new(info.pos[1], info.pos[2], info.pos[3])
		local lamp = anchor(Vector3.new(head.X * 0.72, head.Y - 8, head.Z * 0.72))
		lamp.CFrame = CFrame.lookAt(lamp.Position, head - Vector3.new(0, if lit then -2 else 4, 0)) -- a face without a chest seems to float
		lamp.Name = "Face"
		fx("SpotLight", {
			Color = if lit then WARM else PALE,
			Range = 60,
			Angle = if lit then 36 else 95,
			Brightness = if lit then 0.8 else 1.7,
			Face = Enum.NormalId.Front,
			Shadows = false,
		}, lamp)
	end
	if info.mesh == "post_lit_glass" then -- a warm pool on the ground under each lantern
		local lamp = anchor(Vector3.new(info.pos[1], info.pos[2] - 0.5, info.pos[3]))
		lamp.Name = "Pool"
		fx("SpotLight", {
			Color = WARM,
			Range = 16,
			Angle = 110,
			Brightness = 3, -- weaker than the gate, which has to be the brightest warm spot
			Face = Enum.NormalId.Bottom,
			Shadows = false,
		}, lamp)
	end
end
-- a lamp from one place to another
local function aim(from: Vector3, to: Vector3, name: string, props: { [string]: any })
	local lamp = anchor(from)
	lamp.CFrame = CFrame.lookAt(from, to)
	lamp.Name = name
	local light = fx("SpotLight", { Face = Enum.NormalId.Front, Shadows = false }, lamp)
	for k, v in props do
		light[k] = v
	end
end
-- the campfire on the tent and the crate next to it
aim(Vector3.new(64, 5, 51), Vector3.new(73, 5, 61), "Camp", { Color = WARM, Range = 32, Angle = 110, Brightness = 5.5 })
-- and on the near side of the wagon
aim(Vector3.new(63, 5, 52), Vector3.new(50, 3, 50), "Camp", { Color = WARM, Range = 28, Angle = 110, Brightness = 1.5 })
-- a weak cool edge on both sides of the giant behind the camp, or it sinks into the trunks
for _, at in { Vector3.new(140, 52, 38), Vector3.new(108, 52, 92) } do
	aim(at, Vector3.new(121, 48, 62), "Edge", {
		Color = Color3.fromRGB(150, 190, 255),
		Range = 58,
		Angle = 80,
		Brightness = 1.5, -- stronger, it burns blue-white spots under the arms
	})
end
-- the small fire in the bowl of that giant lights its chest and face from above the rim. A lamp from below would
-- light the underside of the bowl, where no fire is.
local ember = anchor(Vector3.new(106, 46, 52))
ember.Name = "Ember"
fx("PointLight", { Color = WARM, Range = 38, Brightness = 3.5, Shadows = false }, ember)
aim(
	Vector3.new(104, 44, 51),
	Vector3.new(119, 62, 59),
	"Ember",
	{ Color = WARM, Range = 40, Angle = 60, Brightness = 5 }
)
-- a cool edge on the big trunk left of that giant, which is black without mist in front of it
for _, t in
	{
		{ Vector3.new(112, 34, 12), Vector3.new(97, 26, 30), 2.5, 90 },
		{ Vector3.new(100, 23, 24), Vector3.new(114, 32, 20), 1, 130 },
	}
do
	aim(t[1], t[2], "Trunk", { Color = Color3.fromRGB(170, 200, 245), Range = 40, Angle = t[4], Brightness = t[3] })
end
-- the round shadow right of the middle: warm fill, so that it reads as leaf shade and not as a hole
aim(
	Vector3.new(14, 24, -24),
	Vector3.new(14, 0, -22),
	"Shade",
	{ Color = Color3.fromRGB(255, 214, 150), Range = 38, Angle = 100, Brightness = 2.2 }
)
-- the acid tree: a cool edge on the side of the camp, green from the pool on its foot
aim(
	Vector3.new(104, 44, 14),
	Vector3.new(85, 26, -28),
	"Edge",
	{ Color = PALE, Range = 60, Angle = 70, Brightness = 10 }
)
aim(
	Vector3.new(66, 4, -22),
	Vector3.new(84, 14, -28),
	"Bounce",
	{ Color = SICK, Range = 30, Angle = 100, Brightness = 2.5 }
)
-- the fallen roof and the barrels beside the oil
aim(
	Vector3.new(-56, 26, -22),
	Vector3.new(-72, 8, -42),
	"Wreck",
	{ Color = WARM, Range = 46, Angle = 80, Brightness = 4 }
)
-- the snapped frame beside it is old, nearly black timber: pale light from the side you see it from
aim(
	Vector3.new(-34, 18, -20),
	Vector3.new(-46, 11, -48),
	"Frame",
	{ Color = PALE, Range = 48, Angle = 60, Brightness = 4 }
)
aim(
	Vector3.new(-40, 12, -4),
	Vector3.new(-48, 1, -12),
	"Oil",
	{ Color = WARM, Range = 24, Angle = 100, Brightness = 3 }
)
-- the standing stone that is first on the way to the acid stands in the shade: a soft light on its front
aim(
	Vector3.new(14, 10, -20),
	Vector3.new(34, 7, -24),
	"Stone",
	{ Color = PALE, Range = 32, Angle = 60, Brightness = 2 }
)
-- the stone to the left of it, or its carving drowns in the shade
aim(
	Vector3.new(4, 11, -26),
	Vector3.new(20, 7, -39),
	"Stone",
	{ Color = PALE, Range = 30, Angle = 60, Brightness = 1.6 }
)
-- the fallen cabin left of the tower, or it is a dark tangle
aim(
	Vector3.new(-36, 22, -44),
	Vector3.new(-28, 9, -65),
	"Cabin",
	{ Color = WARM, Range = 40, Angle = 80, Brightness = 4 }
)
-- behind the well, so that the puddle in its shadow looks wet and not like a stain
fx("PointLight", { Color = PALE, Range = 26, Brightness = 1, Shadows = false }, anchor(Vector3.new(-16, 7, -22)))
-- the giant you see when you look back from the gate
aim(
	Vector3.new(-52, 60, 72),
	Vector3.new(-84, 50, 112),
	"Key",
	{ Color = PALE, Range = 60, Angle = 80, Brightness = 3 }
)
-- weak cool light from both sides, and a little from the front, on the upper trunk of the acid tree, or it is a black shape
for _, at in { Vector3.new(96, 52, -4), Vector3.new(62, 56, -54), Vector3.new(48, 46, -14) } do
	fx("PointLight", { Color = Color3.fromRGB(158, 172, 236), Range = 42, Brightness = 1, Shadows = false }, anchor(at))
end
-- cool light on the trees and cliff behind the camp, so that its fire stands out
for _, at in { Vector3.new(88, 26, 82), Vector3.new(62, 24, 92) } do
	fx("PointLight", {
		Color = Color3.fromRGB(150, 196, 232),
		Range = 46,
		Brightness = if at.X == 88 then 1.4 else 1.1,
		Shadows = false,
	}, anchor(at))
end
for _, f in scene.fires do
	local at, big = Vector3.new(f[1], f[2], f[3]), math.clamp(f[4], 1.6, 9)
	local bed = anchor(at + Vector3.new(0, big * 0.12, 0), Vector3.new(big * 0.75, 0.4, big * 0.75))
	local function flames(size: number, rate: number, life: number, hot: Color3, cool: Color3)
		fx("ParticleEmitter", {
			Texture = "rbxasset://textures/particles/fire_main.dds",
			Color = ColorSequence.new(hot, cool),
			LightEmission = 0.85,
			LightInfluence = 0,
			Size = NumberSequence.new({
				NumberSequenceKeypoint.new(0, size * 0.75),
				NumberSequenceKeypoint.new(0.35, size),
				NumberSequenceKeypoint.new(1, size * 0.15),
			}),
			Transparency = NumberSequence.new({
				NumberSequenceKeypoint.new(0, 0.5),
				NumberSequenceKeypoint.new(0.25, 0.1),
				NumberSequenceKeypoint.new(1, 1),
			}),
			Lifetime = NumberRange.new(life * 0.7, life),
			Rate = rate,
			Speed = NumberRange.new(big * 0.9, big * 1.5),
			SpreadAngle = Vector2.new(9, 9),
			Rotation = NumberRange.new(-25, 25),
			RotSpeed = NumberRange.new(-40, 40),
			Shape = Enum.ParticleEmitterShape.Box,
			ShapeStyle = Enum.ParticleEmitterShapeStyle.Volume,
		}, bed)
	end
	flames(big, 60, 1, Color3.fromRGB(255, 170, 70), Color3.fromRGB(214, 60, 20))
	flames(big * 0.6, 50, 0.7, Color3.fromRGB(255, 236, 170), Color3.fromRGB(255, 140, 40))
	fx("ParticleEmitter", {
		Texture = "rbxasset://textures/particles/smoke_main.dds",
		Color = ColorSequence.new(Color3.fromRGB(58, 60, 64)),
		LightInfluence = 0.6,
		Size = NumberSequence.new(big * 0.4, math.min(big * 1.3, 10)),
		Transparency = NumberSequence.new({
			NumberSequenceKeypoint.new(0, 1),
			NumberSequenceKeypoint.new(0.3, 0.82),
			NumberSequenceKeypoint.new(1, 1),
		}),
		Lifetime = NumberRange.new(3, 5),
		Rate = 5,
		Speed = NumberRange.new(big * 0.6, big),
		Rotation = NumberRange.new(0, 360),
		SpreadAngle = Vector2.new(12, 12),
	}, anchor(at + Vector3.new(0, big, 0)))
end
local FADE = NumberSequence.new({
	NumberSequenceKeypoint.new(0, 1),
	NumberSequenceKeypoint.new(0.2, 0.15),
	NumberSequenceKeypoint.new(0.8, 0.25),
	NumberSequenceKeypoint.new(1, 1),
})
local round = buffer.create(32 * 32 * 4) -- a soft dot. The built-in sparkle turns into a big star near the camera
for y = 0, 31 do
	for x = 0, 31 do
		local r = math.sqrt((x - 15.5) ^ 2 + (y - 15.5) ^ 2) / 16
		buffer.writeu32(round, (y * 32 + x) * 4, 0xFFFFFF)
		buffer.writeu8(round, (y * 32 + x) * 4 + 3, math.clamp(1 - r, 0, 1) ^ 1.5 * 255)
	end
end
local DOT = drawn(Vector2.new(32, 32), round)
local function motes(at: Vector3, size: Vector3, color: Color3, rate: number, rise: number, big: number)
	fx("ParticleEmitter", {
		TextureContent = DOT,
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
motes(Vector3.new(0, 102, -108), Vector3.new(14, 8, 14), WARM, 50, 9, 0.5)
motes(Vector3.new(0, 10, -98), Vector3.new(18, 16, 10), WARM, 16, 1.5, 0.3)
motes(Vector3.new(58, 3, -22), Vector3.new(36, 5, 36), SICK, 14, 2.5, 0.25)
motes(Vector3.new(0, 18, 0), Vector3.new(190, 32, 190), Color3.fromRGB(236, 255, 206), 110, 0.7, 0.15)

-- mist that lies on the ground, thickest round the acid
for _, m in { { 0, 0, 150, 150, 5 }, { 58, -22, 50, 50, 6 }, { -80, -20, 40, 110, 4 }, { 88, 20, 30, 120, 4 } } do
	fx("ParticleEmitter", {
		Texture = "rbxasset://textures/particles/smoke_main.dds",
		Color = ColorSequence.new(Color3.fromRGB(150, 190, 182)),
		LightInfluence = 1,
		Size = NumberSequence.new(9, 10),
		Transparency = NumberSequence.new({
			NumberSequenceKeypoint.new(0, 1),
			NumberSequenceKeypoint.new(0.3, 0.86),
			NumberSequenceKeypoint.new(0.7, 0.86),
			NumberSequenceKeypoint.new(1, 1),
		}),
		Lifetime = NumberRange.new(9, 14),
		Rate = m[5],
		Speed = NumberRange.new(0.3, 1),
		Rotation = NumberRange.new(0, 360),
		RotSpeed = NumberRange.new(-6, 6),
		Shape = Enum.ParticleEmitterShape.Box,
		ShapeStyle = Enum.ParticleEmitterShapeStyle.Volume,
	}, anchor(Vector3.new(m[1], 1.5, m[2]), Vector3.new(m[3], 2, m[4])))
end

-- sun shafts: one beam each, its texture fades to nothing at both sides
local fade = buffer.create(128 * 4 * 4)
for y = 0, 3 do
	for x = 0, 127 do
		local side = (x - 63.5) / 64
		buffer.writeu32(fade, (y * 128 + x) * 4, 0xFFFFFF)
		buffer.writeu8(fade, (y * 128 + x) * 4 + 3, (1 - side * side) ^ 5 * 255)
	end
end
local SOFT = drawn(Vector2.new(128, 4), fade)
-- foot, width, how clear, and the light where it lands
for _, sh in { { 66, 58, 22, 0.88, 80 }, { -37, -8, 11, 0.88, 50 } } do
	local foot = anchor(Vector3.new(sh[1], -1, sh[2]))
	local top = anchor(Vector3.new(sh[1] - 56, 170, sh[2] + 30))
	if sh[5] > 0 then -- the faint pool of light where it lands
		local at = Vector3.new(sh[1], 24, sh[2])
		aim(at, at - Vector3.yAxis + Vector3.zAxis * 0.01, "Landing", {
			Color = Color3.fromRGB(255, 244, 206),
			Range = 40,
			Angle = sh[5],
			Brightness = 1,
		})
	end
	fx("Beam", {
		Attachment0 = fx("Attachment", {}, top),
		Attachment1 = fx("Attachment", {}, foot),
		Width0 = sh[3] * 1.5, -- the soft edges take up much of the width
		Width1 = sh[3] * 2.8,
		Segments = 20, -- with one, it only knows the clear ends and stays invisible
		FaceCamera = true,
		LightEmission = 0.5,
		LightInfluence = 0,
		TextureContent = SOFT,
		TextureMode = Enum.TextureMode.Stretch,
		TextureLength = 1,
		TextureSpeed = 0,
		Color = ColorSequence.new(Color3.fromRGB(255, 244, 206)),
		Transparency = NumberSequence.new({
			NumberSequenceKeypoint.new(0, 1),
			NumberSequenceKeypoint.new(0.25, 1),
			NumberSequenceKeypoint.new(0.55, sh[4]),
			NumberSequenceKeypoint.new(0.8, sh[4] + 0.04),
			NumberSequenceKeypoint.new(1, 1),
		}),
	}, top)
end

-- Bright air behind what you should look at, so that its outline stands dark and clear against it, and a paler
-- step between one row of trees and the next. Middle, width, height, how clear, color.
local COOL, GOLD, FAR = Color3.fromRGB(206, 226, 226), Color3.fromRGB(255, 200, 122), Color3.fromRGB(218, 234, 232)
for _, g in
	{
		{ Vector3.new(0, 0, -150), 170, 190, 0.46, GOLD }, -- the last tower and its two giants
		{ Vector3.new(0, 0, -215), 420, 230, 0.45, COOL }, -- the forest behind them
		{ Vector3.new(150, 0, -52), 130, 170, 0.42, COOL }, -- the acid tree
		{ Vector3.new(132, 0, -46), 150, 130, 0.36, COOL }, -- a pale gap between its trunks and the forest
		{ Vector3.new(152, 0, 80), 110, 150, 0.42, COOL }, -- the giant behind the camp
		{ Vector3.new(136, 0, 72), 120, 120, 0.48, COOL }, -- thin mist between the trunks around it
		{ Vector3.new(-152, 0, 24), 130, 150, 0.42, COOL }, -- the giant without a head
		{ Vector3.new(-156, 0, -84), 120, 150, 0.42, COOL }, -- the giant left of the tower
		{ Vector3.new(-40, 0, 170), 260, 170, 0.42, COOL }, -- the way you came
		{ Vector3.new(-125, 0, -95), 190, 170, 0.12, FAR }, -- the far half of the forest on the left, paler than the near
		{ Vector3.new(150, 0, -110), 190, 170, 0.12, FAR }, -- and on the right
	}
do
	local at: Vector3 = g[1]
	fx("Beam", {
		Attachment0 = fx("Attachment", {}, anchor(at + Vector3.new(0, g[3], 0))),
		Attachment1 = fx("Attachment", {}, anchor(at)),
		Width0 = g[2],
		Width1 = g[2],
		Segments = 20,
		FaceCamera = true,
		LightEmission = 0.4,
		LightInfluence = 0,
		TextureContent = SOFT,
		TextureMode = Enum.TextureMode.Stretch,
		TextureLength = 1,
		TextureSpeed = 0,
		Color = ColorSequence.new(g[5]),
		Transparency = NumberSequence.new({
			NumberSequenceKeypoint.new(0, 1),
			NumberSequenceKeypoint.new(0.4, g[4] + 0.12),
			NumberSequenceKeypoint.new(0.75, g[4]),
			NumberSequenceKeypoint.new(1, g[4] + 0.1),
		}),
	}, anchor(at))
end

-- One broken cloud bank behind the tower. The dome stands beyond the end of the fog, which hides everything painted
-- on it, so this hangs closer. It stands still and faces the arena: turned to the camera it tilts and streaks across
-- the treetops when you see it from the side.
local puffs = buffer.create(256 * 128 * 4)
for y = 0, 127 do
	for x = 0, 255 do
		local u, v = (x - 127.5) / 128, (y - 63.5) / 64
		local n = math.noise(x / 40, y / 32, 3.3)
			+ 0.5 * math.noise(x / 19, y / 16, 9.1)
			+ 0.25 * math.noise(x / 9, y / 7, 5.7)
		local soft = (1 - u * u) * (1 - v * v)
		buffer.writeu32(puffs, (y * 256 + x) * 4, 0xFFFFFF)
		buffer.writeu8(puffs, (y * 256 + x) * 4 + 3, math.clamp((n + 0.3) * 1.6, 0, 1) * soft * 255)
	end
end
local gap = buffer.create(128 * 64 * 4) -- the sun behind a break in it
for y = 0, 63 do
	for x = 0, 127 do
		local r = math.sqrt(((x - 63.5) / 64) ^ 2 + ((y - 31.5) / 32) ^ 2)
		local n = 0.75 + 0.5 * math.noise(x / 14, y / 9, 2.2)
		buffer.writeu32(gap, (y * 128 + x) * 4, 0xFFFFFF)
		buffer.writeu8(gap, (y * 128 + x) * 4 + 3, math.clamp((1 - r) * 1.3 * n, 0, 1) * 255)
	end
end
local CLOUD, GAP = drawn(Vector2.new(256, 128), puffs), drawn(Vector2.new(128, 64), gap)
for _, c in
	{ -- middle, length, height, picture, how bright, color
		{ Vector3.new(-25, 190, -228), 340, 170, CLOUD, 1, Color3.fromRGB(240, 238, 210) },
		{ Vector3.new(-5, 158, -226), 160, 80, GAP, 5, Color3.fromRGB(255, 246, 214) },
	}
do
	local half = Vector3.xAxis * c[2] / 2
	local left, right = anchor(c[1] - half), anchor(c[1] + half)
	left.Name = "Cloud"
	for _, side in { left, right } do
		side.CFrame *= CFrame.Angles(math.rad(90), 0, 0) -- stands the band upright
	end
	fx("Beam", {
		Attachment0 = fx("Attachment", {}, left),
		Attachment1 = fx("Attachment", {}, right),
		Width0 = c[3],
		Width1 = c[3],
		Segments = 20,
		FaceCamera = false,
		LightEmission = 0.8,
		Brightness = c[5],
		LightInfluence = 0,
		TextureContent = c[4],
		TextureMode = Enum.TextureMode.Stretch,
		TextureLength = 1,
		TextureSpeed = 0,
		Color = ColorSequence.new(c[6]),
		Transparency = NumberSequence.new(0),
	}, left)
end

local cam = workspace.CurrentCamera
if cam then
	cam.FieldOfView = 70
	cam.CFrame = CFrame.lookAt(Vector3.new(0, scene.spawn[2] + 4.6, 100), Vector3.new(0, 14, -40))
end
local tris = 0
for _, info in scene.parts do
	tris += scene.meshes[info.mesh].tris
end
print(("done: %d parts, %d triangles, %.1f s"):format(#scene.parts, tris, os.clock() - started))
