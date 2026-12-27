--!nonstrict
--!native
--!optimize 2
-- Draws the material grid. Each 8x8x8 chunk is turned into as few boxes as
-- possible, and only chunks that changed are redrawn, using recycled parts.
local Sim = require(game:GetService("ReplicatedStorage").Game.Sim)
local Config = require(game:GetService("ReplicatedStorage").Game.Config)
local Voxels = {}
Voxels.__index = Voxels

local LOOK = {
	[Sim.STONE] = { Color3.fromRGB(112, 116, 128), Enum.Material.Slate, 0, true },
	[Sim.WOOD] = { Color3.fromRGB(146, 104, 62), Enum.Material.WoodPlanks, 0, true },
	[Sim.GLASS] = { Color3.fromRGB(190, 225, 235), Enum.Material.Glass, 0.7, true },
	[Sim.OIL] = { Color3.fromRGB(38, 28, 24), Enum.Material.SmoothPlastic, 0.05, false },
	[Sim.WATER] = { Color3.fromRGB(60, 130, 230), Enum.Material.SmoothPlastic, 0.4, false },
	[Sim.FIRE] = { Color3.fromRGB(255, 130, 30), Enum.Material.Neon, 0.15, false },
	[Sim.ACID] = { Color3.fromRGB(130, 240, 60), Enum.Material.Neon, 0.25, false },
}
local PARKED = CFrame.new(0, 3000, 0)
local C = Sim.CHUNK

function Voxels.new(parent: Instance)
	return setmetatable(
		{ parent = parent, pool = {}, chunks = {}, cursor = 0, visible = 0, seen = buffer.create(C * C * C) },
		Voxels
	)
end

local function take(self, m: number): Part
	local pool = self.pool[m]
	if not pool then
		pool = {}
		self.pool[m] = pool
	end
	self.visible += 1
	local part = table.remove(pool)
	if part then
		return part
	end
	local look = LOOK[m]
	part = Instance.new("Part")
	part.Anchored = true
	part.CanTouch = false
	part.CanQuery = false
	part.CastShadow = false
	part.CanCollide = look[4]
	part.Color = look[1]
	part.Material = look[2]
	part.Transparency = look[3]
	part.TopSurface = Enum.SurfaceType.Smooth
	part.BottomSurface = Enum.SurfaceType.Smooth
	part.Parent = self.parent
	return part
end

local function clearChunk(self, key: number)
	local boxes = self.chunks[key]
	if not boxes then
		return
	end
	for _, b in boxes do
		b.part.CFrame = PARKED
		table.insert(self.pool[b.m], b.part)
		self.visible -= 1
	end
	self.chunks[key] = nil
end

-- Start drawing a new room.
function Voxels:load(sim)
	for key in table.clone(self.chunks) do
		clearChunk(self, key)
	end
	buffer.fill(sim.dirty, 0, 1)
	self:flush(sim, math.huge)
end

-- Is this chunk only air, or only bedrock? Most of a grand floor is.
local function nothing(grid: buffer, base: number, SZ: number, SY: number, ex: number, ey: number, ez: number): boolean
	local first = buffer.readu8(grid, base)
	if (first ~= 0 and first ~= 7) or ex < C then
		return false
	end
	local four = first * 0x01010101
	for y = 0, ey - 1 do
		for z = 0, ez - 1 do
			local i = base + z * SZ + y * SY
			if buffer.readu32(grid, i) ~= four or buffer.readu32(grid, i + 4) ~= four then
				return false
			end
		end
	end
	return true
end

local function buildChunk(self, sim, key: number)
	local CX: number, CZ: number = sim.CX, sim.CZ
	local ox, oz, oy = (key % CX) * C, (key // CX % CZ) * C, key // (CX * CZ) * C
	local ex, ey, ez = math.min(C, sim.X - ox), math.min(C, sim.Y - oy), math.min(C, sim.Z - oz)
	local grid, SZ: number, SY: number, seen = sim.grid, sim.SZ, sim.SY, self.seen
	if not self.chunks[key] and nothing(grid, ox + oz * SZ + oy * SY, SZ, SY, ex, ey, ez) then
		return
	end
	buffer.fill(seen, 0, 0)
	local want = {}
	for y = 0, ey - 1 do
		for z = 0, ez - 1 do
			for x = 0, ex - 1 do
				if buffer.readu8(seen, x + z * C + y * C * C) == 0 then
					local base = (ox + x) + (oz + z) * SZ + (oy + y) * SY
					local m = buffer.readu8(grid, base)
					if m ~= 0 and m ~= 7 then
						local function free(dx: number, dy: number, dz: number): boolean
							return buffer.readu8(seen, x + dx + (z + dz) * C + (y + dy) * C * C) == 0
								and buffer.readu8(grid, base + dx + dz * SZ + dy * SY) == m
						end
						local w, d, h = 1, 1, 1
						while x + w < ex and free(w, 0, 0) do
							w += 1
						end
						while z + d < ez do
							local whole = true
							for dx = 0, w - 1 do
								if not free(dx, 0, d) then
									whole = false
									break
								end
							end
							if not whole then
								break
							end
							d += 1
						end
						while y + h < ey do
							local whole = true
							for dz = 0, d - 1 do
								for dx = 0, w - 1 do
									if not free(dx, h, dz) then
										whole = false
										break
									end
								end
								if not whole then
									break
								end
							end
							if not whole then
								break
							end
							h += 1
						end
						for dy = 0, h - 1 do
							for dz = 0, d - 1 do
								for dx = 0, w - 1 do
									buffer.writeu8(seen, x + dx + (z + dz) * C + (y + dy) * C * C, 1)
								end
							end
						end
						table.insert(want, { m = m, x = ox + x, y = oy + y, z = oz + z, w = w, h = h, d = d })
					end
				end
			end
		end
	end

	-- Keep boxes that did not change; reuse the rest.
	local old, kept = self.chunks[key] or {}, {}
	local byId = {}
	for _, b in old do
		byId[b.id] = b
	end
	local todo = {}
	for _, n in want do
		local id = n.m .. "," .. n.x .. "," .. n.y .. "," .. n.z .. "," .. n.w .. "," .. n.h .. "," .. n.d
		local same = byId[id]
		if same then
			byId[id] = nil
			table.insert(kept, same)
		else
			table.insert(todo, { id = id, n = n })
		end
	end
	for _, b in byId do
		b.part.CFrame = PARKED
		table.insert(self.pool[b.m], b.part)
		self.visible -= 1
	end
	for _, t in todo do
		local n = t.n
		local part = take(self, n.m)
		part.Size = Vector3.new(n.w, n.h, n.d)
		part.CFrame = CFrame.new(n.x + n.w / 2, n.y + n.h / 2, n.z + n.d / 2)
		table.insert(kept, { id = t.id, m = n.m, part = part })
	end
	self.chunks[key] = if #kept > 0 then kept else nil
end

-- Redraw changed chunks, a limited number per frame.
function Voxels:flush(sim, limit: number?)
	local left = limit or Config.CHUNKS_PER_FRAME
	local total = sim.CX * sim.CY * sim.CZ
	for _ = 1, total do
		local key = self.cursor % total
		self.cursor = key + 1
		if buffer.readu8(sim.dirty, key) == 1 then
			buffer.writeu8(sim.dirty, key, 0)
			buildChunk(self, sim, key)
			left -= 1
			if left <= 0 then
				break
			end
		end
	end
end

return Voxels
