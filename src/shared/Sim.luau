--!nonstrict
--!native
--!optimize 2
-- The material simulation. A room is a grid of 1-stud cells; only cells that
-- were recently disturbed ("awake") are updated, so a still room costs nothing.
local Sim = {
	AIR = 0,
	STONE = 1,
	WOOD = 2,
	OIL = 3,
	WATER = 4,
	FIRE = 5,
	ACID = 6,
	BEDROCK = 7,
	GLASS = 8,
	CHUNK = 8,
}
Sim.__index = Sim

local AIR, STONE, WOOD, OIL, WATER, FIRE, ACID, BEDROCK, GLASS = 0, 1, 2, 3, 4, 5, 6, 7, 8
local FLOW = 6 -- how far a liquid looks sideways for a lower spot
-- The most cells updated in one step. The rest go first in the next one, so a huge
-- fire on a grand floor burns a little slower instead of slowing the server down.
local BUDGET = 6000
local LIFE_OIL, LIFE_WOOD, LIFE_AIR = 26, 70, 5 -- fire lifetimes, in ticks
local r8, w8 = buffer.readu8, buffer.writeu8
local rnd, floor = math.random, math.floor

-- X, Y, Z are inside sizes, up to 250; one layer of unbreakable bedrock is added
-- around them. An open floor has no ceiling: spells fly on above the cells.
function Sim.new(X: number, Y: number, Z: number, open: boolean?)
	X += 2
	Y += 2
	Z += 2
	local n = X * Y * Z
	local CH = Sim.CHUNK
	local CX, CY, CZ = math.ceil(X / CH), math.ceil(Y / CH), math.ceil(Z / CH)
	local self = setmetatable({
		X = X,
		Y = Y,
		Z = Z,
		SZ = X,
		SY = X * Z,
		n = n,
		open = open == true,
		grid = buffer.create(n),
		life = buffer.create(n),
		queued = buffer.create(n),
		awake = {} :: { number },
		nextAwake = {} :: { number },
		CX = CX,
		CY = CY,
		CZ = CZ,
		chunkOf = buffer.create(n * 2),
		dirty = buffer.create(CX * CY * CZ),
	}, Sim)
	-- Whole rows at a time, because a grand floor has two million cells.
	local grid, chunkOf, row = self.grid, self.chunkOf, buffer.create(X * 2)
	for y = 0, Y - 1 do
		for z = 0, Z - 1 do
			local i = z * X + y * X * Z
			if z % CH == 0 then
				for x = 0, X - 1 do
					buffer.writeu16(row, x * 2, x // CH + (z // CH) * CX + (y // CH) * CX * CZ)
				end
			end
			buffer.copy(chunkOf, i * 2, row)
			if y == 0 or z == 0 or y == Y - 1 or z == Z - 1 then
				buffer.fill(grid, i, BEDROCK, X)
			else
				w8(grid, i, BEDROCK)
				w8(grid, i + X - 1, BEDROCK)
			end
		end
	end
	return self
end

function Sim:get(x: number, y: number, z: number): number
	x, y, z = floor(x), floor(y), floor(z)
	if x < 0 or y < 0 or z < 0 or x >= self.X or z >= self.Z then
		return BEDROCK
	end
	if y >= self.Y - 1 then
		return if self.open and x > 0 and z > 0 and x < self.X - 1 and z < self.Z - 1 then AIR else BEDROCK
	end
	return r8(self.grid, x + z * self.SZ + y * self.SY)
end

function Sim:solid(x: number, y: number, z: number): boolean
	local m = self:get(x, y, z)
	return m == STONE or m == WOOD or m == GLASS or m == BEDROCK
end

local function wake(self, i: number)
	if r8(self.queued, i) == 0 then
		w8(self.queued, i, 1)
		table.insert(self.awake, i)
	end
end

-- Change one cell from outside the update loop.
function Sim:put(x: number, y: number, z: number, m: number, life: number?)
	x, y, z = floor(x), floor(y), floor(z)
	if x < 1 or y < 1 or z < 1 or x > self.X - 2 or y > self.Y - 2 or z > self.Z - 2 then
		return
	end
	local i = x + z * self.SZ + y * self.SY
	w8(self.grid, i, m)
	w8(self.life, i, life or 0)
	w8(self.dirty, buffer.readu16(self.chunkOf, i * 2), 1)
	wake(self, i)
	wake(self, i + 1)
	wake(self, i - 1)
	wake(self, i + self.SZ)
	wake(self, i - self.SZ)
	wake(self, i + self.SY)
	wake(self, i - self.SY)
end

function Sim:fill(x0, y0, z0, x1, y1, z1, m: number)
	for y = y0, y1 do
		for z = z0, z1 do
			for x = x0, x1 do
				self:put(x, y, z, m)
			end
		end
	end
end

-- Like fill, for building a floor before the fight and before Sync.full: nothing
-- wakes up, so liquids must be laid where they would come to rest.
function Sim:lay(x0, y0, z0, x1, y1, z1, m: number)
	x0, x1 = math.max(1, x0), math.min(self.X - 2, x1)
	if x0 > x1 then
		return
	end
	for y = math.max(1, y0), math.min(self.Y - 2, y1) do
		for z = math.max(1, z0), math.min(self.Z - 2, z1) do
			buffer.fill(self.grid, x0 + z * self.SZ + y * self.SY, m, x1 - x0 + 1)
		end
	end
end

local function sphere(cx: number, cy: number, cz: number, r: number, fn: (number, number, number, number) -> ())
	for y = floor(cy - r), floor(cy + r) do
		for z = floor(cz - r), floor(cz + r) do
			for x = floor(cx - r), floor(cx + r) do
				local dx, dy, dz = x + 0.5 - cx, y + 0.5 - cy, z + 0.5 - cz
				local d = math.sqrt(dx * dx + dy * dy + dz * dz)
				if d <= r then
					fn(x, y, z, d)
				end
			end
		end
	end
end

-- Chip away solids. Strength 1 breaks wood and glass, 2 also breaks stone.
function Sim:carve(cx, cy, cz, r: number, strength: number)
	sphere(cx, cy, cz, r, function(x, y, z)
		local m = self:get(x, y, z)
		if m == WOOD or m == GLASS or (m == STONE and strength >= 2) then
			self:put(x, y, z, AIR)
		end
	end)
end

function Sim:blob(cx, cy, cz, r: number, m: number)
	sphere(cx, cy, cz, r, function(x, y, z)
		local old = self:get(x, y, z)
		if old == AIR or old == FIRE then
			self:put(x, y, z, m)
		end
	end)
end

function Sim:ignite(cx, cy, cz, r: number)
	sphere(cx, cy, cz, r, function(x, y, z)
		local m = self:get(x, y, z)
		if m == OIL then
			self:put(x, y, z, FIRE, LIFE_OIL)
		elseif m == WOOD and rnd() < 0.6 then
			self:put(x, y, z, FIRE, LIFE_WOOD)
		elseif m == AIR and rnd() < 0.35 then
			self:put(x, y, z, FIRE, LIFE_AIR + 8)
		end
	end)
end

function Sim:explode(cx, cy, cz, r: number)
	sphere(cx, cy, cz, r + 1.5, function(x, y, z, d)
		local m = self:get(x, y, z)
		if m == OIL then
			self:put(x, y, z, FIRE, LIFE_OIL)
		elseif d <= r and (m == STONE or m == GLASS) then
			self:put(x, y, z, AIR)
		elseif m == WOOD then
			if d <= r * 0.8 then
				self:put(x, y, z, AIR)
			else
				self:put(x, y, z, FIRE, LIFE_WOOD)
			end
		elseif m == AIR and rnd() < 0.2 then
			self:put(x, y, z, FIRE, LIFE_AIR)
		end
	end)
end

-- Is there a clear straight line between two points?
function Sim:clearLine(x0, y0, z0, x1, y1, z1): boolean
	local dx, dy, dz = x1 - x0, y1 - y0, z1 - z0
	local steps = math.ceil(math.sqrt(dx * dx + dy * dy + dz * dz) / 0.6)
	for s = 1, steps - 1 do
		local t = s / steps
		if self:solid(x0 + dx * t, y0 + dy * t, z0 + dz * t) then
			return false
		end
	end
	return true
end

-- One update of every awake cell. Returns how many cells were processed.
function Sim:step(): number
	local g, life, q, dirty, chunkOf = self.grid, self.life, self.queued, self.dirty, self.chunkOf
	local SZ: number, SY: number = self.SZ, self.SY
	local list, nxt = self.awake, self.nextAwake
	local nn = 0

	local function rouse(i: number)
		if r8(q, i) == 0 then
			w8(q, i, 1)
			nn += 1
			nxt[nn] = i
		end
	end
	local function set(i: number, m: number, l: number)
		w8(g, i, m)
		w8(life, i, l)
		w8(dirty, buffer.readu16(chunkOf, i * 2), 1)
		rouse(i)
		rouse(i + 1)
		rouse(i - 1)
		rouse(i + SZ)
		rouse(i - SZ)
		rouse(i + SY)
		rouse(i - SY)
	end
	local side = { 1, -1, SZ, -SZ }
	local around = { 1, -1, SZ, -SZ, SY, -SY }

	local count = math.min(#list, BUDGET)
	if #list > count then
		nn = #list - count
		table.move(list, count + 1, #list, 1, nxt)
	end
	for k = 1, count do
		w8(q, list[k], 0)
	end
	for k = 1, count do
		local i = list[k]
		local m = r8(g, i)
		if m == WATER or m == OIL or m == ACID then
			local gone = false
			if m == ACID then -- acid eats wood and stone and is used up doing it
				for a = 1, 6 do
					local j = i + around[a]
					local t = r8(g, j)
					if t == WOOD or t == STONE then
						if rnd() < (if t == WOOD then 0.12 else 0.05) then
							set(j, AIR, 0)
							if rnd() < 0.5 then
								set(i, AIR, 0)
								gone = true
							end
							break
						end
						rouse(i)
					end
				end
			end
			if not gone then
				local b = i - SY
				local bm = r8(g, b)
				if bm == AIR then
					set(b, m, 0)
					set(i, AIR, 0)
				elseif bm == OIL and m ~= OIL then -- oil floats
					set(b, m, 0)
					set(i, OIL, 0)
				elseif bm == FIRE and m == WATER then
					set(b, WATER, 0)
					set(i, AIR, 0)
				else
					local o = rnd(0, 3)
					local moved = false
					for a = 0, 3 do -- run downhill
						local d = side[(a + o) % 4 + 1]
						local j = i
						for _ = 1, FLOW do
							j += d
							if r8(g, j) ~= AIR then
								break
							end
							if r8(g, j - SY) == AIR then
								set(j - SY, m, 0)
								set(i, AIR, 0)
								moved = true
								break
							end
						end
						if moved then
							break
						end
					end
					if not moved and r8(g, i + SY) == m then -- squeezed out by weight above
						for a = 0, 3 do
							local j = i + side[(a + o) % 4 + 1]
							if r8(g, j) == AIR then
								set(j, m, 0)
								set(i, AIR, 0)
								break
							end
						end
					end
				end
			end
		elseif m == FIRE then
			local out = false
			for a = 1, 6 do
				local j = i + around[a]
				local t = r8(g, j)
				if t == WATER then -- doused early, burning wood is saved
					set(i, if r8(life, i) > LIFE_OIL then WOOD else AIR, 0)
					for c = 1, 6 do -- steam puts out the flames next to it too
						local n = i + around[c]
						if r8(g, n) == FIRE then
							set(n, if r8(life, n) > LIFE_OIL then WOOD else AIR, 0)
						end
					end
					if rnd() < 0.3 then
						set(j, AIR, 0)
					end
					out = true
					break
				elseif t == OIL then
					if rnd() < 0.3 then
						set(j, FIRE, LIFE_OIL)
					end
				elseif t == WOOD then
					if rnd() < 0.02 then
						set(j, FIRE, LIFE_WOOD)
					end
				end
			end
			if not out then
				local l = r8(life, i)
				if l <= 1 then
					set(i, AIR, 0)
				else
					w8(life, i, l - 1)
					if l > LIFE_AIR and rnd() < 0.25 and r8(g, i + SY) == AIR then
						set(i + SY, FIRE, LIFE_AIR)
					end
					rouse(i)
				end
			end
		end
	end
	table.clear(list)
	self.awake, self.nextAwake = nxt, list
	return count
end

return Sim
