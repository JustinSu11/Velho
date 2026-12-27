--!strict
--!native
--!optimize 2
-- Finds the way around cover on a grand floor, where walking straight at a player
-- ends at the first wall. The floor is cut into tiles of 2 x 2 studs. For each
-- player it keeps how far every tile is from them, and enemies walk downhill on that.
local Paths = {}
Paths.__index = Paths

local HEADROOM = 5 -- free cells above the ground that an enemy needs
local STEP, HOP = 2, 5 -- how many cells up between two tiles an enemy can walk and hop
local STRAIGHT, DIAGONAL, BESIDE_WALL, HOPPING = 2, 3, 10, 8
local WALL = 200 -- crossing a wall: only when there is no way around it
local LOOP = 256 -- more than the most one step can cost
local REFRESH = 100 -- tiles looked at again each step, so a burned wall is noticed in 2 seconds
local BUDGET = 400 -- tiles to work through each step: one player takes half a second, four take two
local EDGE = 255 -- the height of the ring of tiles around the floor, which nobody enters
local UNREACHED = 65535
local r8, r16, w16 = buffer.readu8, buffer.readu16, buffer.writeu16

type Sim = { X: number, Y: number, Z: number, SZ: number, SY: number, grid: buffer }
type Search = { id: number, far: buffer, loop: { { number } }, waiting: number, d: number, at: number }
type Spot = { x: number, y: number, z: number }
export type Paths = typeof(setmetatable(
	{} :: {
		sim: Sim,
		W: number,
		D: number,
		tops: buffer,
		cursor: number,
		fields: { [number]: buffer }, -- player -> how far every tile is from them
		search: Search?, -- the one being worked out now
		loop: { { number } },
		last: number?, -- whose distances were worked out last
	},
	Paths
))

local function solid(m: number): boolean
	return m == 1 or m == 2 or m >= 7 -- stone, wood, bedrock and glass
end

-- The height an enemy stands at on this tile.
local function topOf(self: Paths, tile: number): number
	local sim = self.sim
	local grid, SY = sim.grid, sim.SY
	local tx, tz = tile % self.W, tile // self.W
	if tx == 0 or tz == 0 or tx == self.W - 1 or tz == self.D - 1 then
		return EDGE
	end
	local a = tx * 2 - 1 + (tz * 2 - 1) * sim.SZ
	local b = a + sim.SZ
	local top, free = 1, 0
	for y = 1, sim.Y - 2 do
		local up = y * SY
		local open = not (
			solid(r8(grid, a + up))
			or solid(r8(grid, a + up + 1))
			or solid(r8(grid, b + up))
			or solid(r8(grid, b + up + 1))
		)
		if open then
			free += 1
			if free == HEADROOM then
				break
			end
		else
			top, free = y + 1, 0
		end
	end
	return top
end

function Paths.new(sim: Sim): Paths
	local W, D = (sim.X - 2) // 2 + 2, (sim.Z - 2) // 2 + 2
	local loop: { { number } } = {}
	for i = 1, LOOP do
		loop[i] = {}
	end
	local self = setmetatable({
		sim = sim,
		W = W,
		D = D,
		tops = buffer.create(W * D),
		cursor = 0,
		fields = {},
		search = nil :: Search?,
		loop = loop,
		last = nil :: number?,
	}, Paths)
	for tile = 0, W * D - 1 do
		buffer.writeu8(self.tops, tile, topOf(self, tile))
	end
	return self
end

function Paths.tileAt(self: Paths, x: number, z: number): number
	local tx = math.clamp((x + 1) // 2, 1, self.W - 2)
	local tz = math.clamp((z + 1) // 2, 1, self.D - 2)
	return tx + tz * self.W
end

-- What a step from one height to another costs, on top of the distance.
local function climb(from: number, to: number): number
	local up = to - from
	return if up <= STEP then 0 elseif up <= HOP then HOPPING else WALL
end

-- Walking close to a wall costs more, so that wide enemies keep away from it.
local function nearWall(tops: buffer, tile: number, W: number): number
	local wall = r8(tops, tile) + STEP
	return if r8(tops, tile - 1) > wall
			or r8(tops, tile + 1) > wall
			or r8(tops, tile - W) > wall
			or r8(tops, tile + W) > wall
			or r8(tops, tile - W - 1) > wall
			or r8(tops, tile - W + 1) > wall
			or r8(tops, tile + W - 1) > wall
			or r8(tops, tile + W + 1) > wall
		then BESIDE_WALL
		else 0
end

-- Works out how far every tile is from the player, nearest tiles first. Stops
-- after a number of tiles and goes on from there next time.
local function advance(self: Paths, s: Search)
	local tops, far, loop, W = self.tops, s.far, s.loop, self.W
	local d, at, waiting, left = s.d, s.at, s.waiting, BUDGET
	-- Straight neighbors first, then the diagonal between the first and the second, and so on.
	local ways = { 1, W, -1, -W, 1 + W, W - 1, -1 - W, 1 - W }
	local flat = { false, false, false, false }
	while waiting > 0 and left > 0 do
		local list = loop[d % LOOP + 1]
		local tile = list[at]
		if not tile then
			table.clear(list)
			d += 1
			at = 1
			continue
		end
		at += 1
		waiting -= 1
		if r16(far, tile * 2) ~= d then
			continue -- a shorter way was found since
		end
		left -= 1
		local top = r8(tops, tile)
		local near = d + nearWall(tops, tile, W)
		for k = 1, 8 do
			if k > 4 and not (flat[k - 4] and flat[(k - 4) % 4 + 1]) then
				continue -- no cutting corners
			end
			local other = tile + ways[k]
			local height = r8(tops, other)
			if k <= 4 then
				flat[k] = math.abs(height - top) <= STEP
			end
			if height == EDGE then
				continue
			end
			local total = near + (if k > 4 then DIAGONAL else STRAIGHT)
			if top - height > STEP then
				total += climb(height, top)
			end
			if total < r16(far, other * 2) then
				w16(far, other * 2, total)
				table.insert(loop[total % LOOP + 1], other)
				waiting += 1
			end
		end
	end
	s.d, s.at, s.waiting = d, at, waiting
end

-- The player after the last one, so that everyone gets a turn.
local function start(self: Paths, players: { [number]: Spot }): Search?
	local last = self.last
	local id = next(players, if last and players[last] then last else nil) or next(players)
	if not id then
		return nil
	end
	local far, tile = buffer.create(self.W * self.D * 2), self:tileAt(players[id].x, players[id].z)
	buffer.fill(far, 0, 255)
	w16(far, tile * 2, 0)
	self.loop[1][1] = tile
	local s: Search = { id = id, far = far, loop = self.loop, waiting = 1, d = 0, at = 1 }
	self.search, self.last = s, id
	return s
end

-- Call once each step, with the players who can be chased.
function Paths.step(self: Paths, players: { [number]: Spot })
	local tiles = self.W * self.D
	for _ = 1, REFRESH do
		buffer.writeu8(self.tops, self.cursor, topOf(self, self.cursor))
		self.cursor = (self.cursor + 1) % tiles
	end
	for id in table.clone(self.fields) do
		if not players[id] then
			self.fields[id] = nil
		end
	end
	local s = self.search or start(self, players)
	if not s then
		return
	end
	advance(self, s)
	if s.waiting == 0 then
		table.clear(self.loop[s.d % LOOP + 1])
		self.fields[s.id], self.search = s.far, nil
	end
end

-- Can a body this wide walk straight from a to b?
function Paths.straight(self: Paths, a: Spot, b: Spot, r: number): boolean
	local dx, dz = b.x - a.x, b.z - a.z
	local length = math.sqrt(dx * dx + dz * dz)
	if length < 0.01 then
		return true
	end
	local sx, sz = -dz / length * r, dx / length * r
	local steps = math.ceil(length)
	for side = -1, 1, 2 do
		local last = r8(self.tops, self:tileAt(a.x + sx * side, a.z + sz * side))
		for i = 1, steps do
			local t = i / steps
			local top = r8(self.tops, self:tileAt(a.x + dx * t + sx * side, a.z + dz * t + sz * side))
			if top - last > STEP then
				return false
			end
			last = top
		end
	end
	return true
end

-- Which way to walk from here to that player, or nil when it isn't known.
function Paths.toward(self: Paths, spot: Spot, id: number): (number?, number?)
	local far, tops, W = self.fields[id], self.tops, self.W
	local tile = self:tileAt(spot.x, spot.z)
	if not far or r16(far, tile * 2) == UNREACHED then
		return nil, nil
	end
	local top = r8(tops, tile)
	local best, bx, bz = math.huge, 0, 0
	for dz = -1, 1 do
		for dx = -1, 1 do
			local other = tile + dx + dz * W
			local height, diagonal = r8(tops, other), dx ~= 0 and dz ~= 0
			if height == EDGE or (dx == 0 and dz == 0) then
				continue
			end
			if
				diagonal
				and (math.abs(r8(tops, tile + dx) - top) > STEP or math.abs(r8(tops, tile + dz * W) - top) > STEP)
			then
				continue
			end
			local total = r16(far, other * 2)
				+ nearWall(tops, other, W)
				+ (if diagonal then DIAGONAL else STRAIGHT)
				+ climb(top, height)
			if total < best then
				best, bx, bz = total, dx, dz
			end
		end
	end
	if best == math.huge then
		return nil, nil
	end
	-- Aim at the middle of that tile, which also leads around corners.
	local x = (tile % W + bx) * 2 - spot.x
	local z = (tile // W + bz) * 2 - spot.z
	local length = math.max(0.01, math.sqrt(x * x + z * z))
	return x / length, z / length
end

return Paths
