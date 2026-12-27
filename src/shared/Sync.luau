--!nonstrict
--!native
--!optimize 2
-- Keeps every player's copy of a room the same as the server's by sending only
-- the cells that changed.
--
-- Server: local data, seen = Sync.full(sim)   -- send data to everyone in the room
--         local data = Sync.changes(sim, seen) -- a few times a second, send it if not nil
-- Player: Sync.apply(sim, data)                -- sim is any Sim.new
--
-- Late joiner: call Sync.changes and send that to the others first, then send the
-- new player Sync.full(sim). In the other order they can miss a change.
-- Players never change cells themselves: the server wouldn't know to put them back.
-- Messages build on each other, so use a RemoteEvent. An UnreliableRemoteEvent
-- can lose them, and drops anything over 1,000 bytes.
--
-- The server's sim marks every chunk it changes as dirty, and Sync.changes only
-- looks at those. Reading all two million cells of a grand floor took 40 ms.
--
-- Counts are written 7 bits a byte, lowest first, and 128 is added when another
-- byte follows. A message starts with a byte that says what it is:
--   1 = whole room: inside sizes X, Y, Z and 1 for an open floor, a byte each. Then
--       runs of equal cells in grid order: the material, then how many.
--   0 = changes: runs of equal cells in grid order. A run is the number of untouched
--       cells before it, then a byte: material + 16 * (length - 1).
local Sim = require(script.Parent.Sim)
local Sync = {}

local r8, w8, r32 = buffer.readu8, buffer.writeu8, buffer.readu32
local MAX_RUN = 16
local HEAD = 5 -- bytes before the cells of a whole room
local C = Sim.CHUNK

local out = buffer.create(1024) -- reused between calls, grows when needed

local function room(bytes: number)
	if buffer.len(out) < bytes then
		local bigger = buffer.create(math.max(bytes, buffer.len(out) * 2))
		buffer.copy(bigger, 0, out)
		out = bigger
	end
end

local function writeCount(at: number, count: number): number
	while count >= 128 do
		w8(out, at, count % 128 + 128)
		at += 1
		count //= 128
	end
	w8(out, at, count)
	return at + 1
end

local function readCount(data: buffer, at: number): (number, number)
	local count, scale, byte = 0, 1, r8(data, at)
	while byte >= 128 do
		count += (byte - 128) * scale
		scale *= 128
		at += 1
		byte = r8(data, at)
	end
	return count + byte * scale, at + 1
end

local function finish(size: number): buffer
	local data = buffer.create(size)
	buffer.copy(data, 0, out, 0, size)
	return data
end

-- The whole room, and the "seen" copy to hand to Sync.changes.
function Sync.full(sim): (buffer, buffer)
	local grid, n: number = sim.grid, sim.n
	room(HEAD)
	w8(out, 0, 1)
	w8(out, 1, sim.X - 2)
	w8(out, 2, sim.Y - 2)
	w8(out, 3, sim.Z - 2)
	w8(out, 4, if sim.open then 1 else 0)
	local at, i = HEAD, 0
	while i < n do
		local m = r8(grid, i)
		local four, stop = m * 0x01010101, i + 1
		while stop + 4 <= n and r32(grid, stop) == four do
			stop += 4
		end
		while stop < n and r8(grid, stop) == m do
			stop += 1
		end
		room(at + 8)
		w8(out, at, m)
		at = writeCount(at + 1, stop - i)
		i = stop
	end
	local seen = buffer.create(n)
	buffer.copy(seen, 0, grid)
	return finish(at), seen
end

-- What changed since seen was last updated, or nil if nothing did.
function Sync.changes(sim, seen: buffer): buffer?
	local grid, dirty = sim.grid, sim.dirty
	local X: number, Y: number, Z: number = sim.X, sim.Y, sim.Z
	local CX: number, CZ: number = sim.CX, sim.CZ
	w8(out, 0, 0)
	local at, last = 1, 0 -- last: the first cell after the previous run
	for cy = 0, sim.CY - 1 do
		local rows = {} -- the dirty chunks of this layer, by row
		for cz = 0, CZ - 1 do
			local row = {}
			for cx = 0, CX - 1 do
				local key = cx + cz * CX + cy * CX * CZ
				if r8(dirty, key) == 1 then
					w8(dirty, key, 0)
					table.insert(row, cx * C)
				end
			end
			if #row > 0 then
				table.insert(rows, { z = cz * C, row = row })
			end
		end
		if #rows == 0 then
			continue
		end
		for y = cy * C, math.min(cy * C + C, Y) - 1 do
			for _, chunks in rows do
				for z = chunks.z, math.min(chunks.z + C, Z) - 1 do
					local line = z * X + y * X * Z
					for _, x0 in chunks.row do
						-- A run may go on into the next chunk, so start after it.
						local i, stop = math.max(line + x0, last), line + math.min(x0 + C, X)
						while i < stop do
							-- Most cells are unchanged, so skip them four at a time.
							if i + 4 <= stop and r32(grid, i) == r32(seen, i) then
								i += 4
								continue
							end
							local m = r8(grid, i)
							if m == r8(seen, i) then
								i += 1
								continue
							end
							local run = 1
							while
								run < MAX_RUN
								and i + run < line + X
								and r8(grid, i + run) == m
								and r8(seen, i + run) ~= m
							do
								run += 1
							end
							room(at + 8)
							at = writeCount(at, i - last)
							w8(out, at, m + 16 * (run - 1))
							at += 1
							buffer.fill(seen, i, m, run)
							i += run
							last = i
						end
					end
				end
			end
		end
	end
	return if at > 1 then finish(at) else nil
end

local function applyWhole(sim, data: buffer)
	local X, Y, Z, open = r8(data, 1), r8(data, 2), r8(data, 3), r8(data, 4) == 1
	if sim.X ~= X + 2 or sim.Y ~= Y + 2 or sim.Z ~= Z + 2 then -- a floor of another size
		for key, value in Sim.new(X, Y, Z) :: any do
			sim[key] = value
		end
	end
	sim.open = open
	buffer.fill(sim.dirty, 0, 1)
	local at, i, size = HEAD, 0, buffer.len(data)
	while at < size do
		local m, count = r8(data, at), 0
		count, at = readCount(data, at + 1)
		buffer.fill(sim.grid, i, m, count)
		i += count
	end
end

-- Updates a player's copy and marks the chunks that need redrawing. A whole room
-- also gives the copy the right size.
function Sync.apply(sim, data: buffer)
	if r8(data, 0) == 1 then
		applyWhole(sim, data)
		return
	end
	local grid, dirty, chunkOf = sim.grid, sim.dirty, sim.chunkOf
	local at, i, size = 1, 0, buffer.len(data)
	while at < size do
		local gap
		gap, at = readCount(data, at)
		i += gap
		local run = r8(data, at)
		at += 1
		local m = run % 16
		for _ = 0, run // 16 do
			w8(grid, i, m)
			w8(dirty, buffer.readu16(chunkOf, i * 2), 1)
			i += 1
		end
	end
end

return Sync
