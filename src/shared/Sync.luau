--!nonstrict
--!native
--!optimize 2
-- Keeps every player's copy of a room the same as the server's by sending only
-- the cells that changed.
--
-- Server: local data, seen = Sync.full(sim)   -- send data to everyone in the room
--         local data = Sync.changes(sim, seen) -- a few times a second, send it if not nil
-- Player: Sync.apply(sim, data)                -- sim is a Sim.new of the same size
--
-- Late joiner: call Sync.changes and send that to the others first, then send the
-- new player Sync.full(sim). In the other order they can miss a change.
-- Players never change cells themselves: the server wouldn't know to put them back.
-- Messages build on each other, so use a RemoteEvent. An UnreliableRemoteEvent
-- can lose them, and drops anything over 1,000 bytes.
--
-- Format: a byte (1 = whole room, 0 = changes), then runs of equal cells in grid
-- order. A run is the number of untouched cells before it (7 bits a byte, lowest
-- first, and 128 is added when another byte follows), then a byte:
-- material + 16 * (length - 1).
local Sync = {}

local r8, w8, r32 = buffer.readu8, buffer.writeu8, buffer.readu32
local MAX_RUN = 16

local out = buffer.create(1024) -- reused between calls, grows when needed

-- Writes every cell where grid differs from seen, and copies it into seen.
local function pack(grid: buffer, seen: buffer, n: number, whole: number): buffer?
	local need = 2 * n + 8 -- worst case: every cell is its own run
	if buffer.len(out) < need then
		out = buffer.create(need)
	end
	local o = out
	w8(o, 0, whole)
	local at, last, i = 1, 0, 0 -- last: the first cell after the previous run
	while i < n do
		-- Most cells are unchanged, so skip them four at a time.
		if i % 4 == 0 and i + 4 <= n and r32(grid, i) == r32(seen, i) then
			i += 4
			continue
		end
		local m = r8(grid, i)
		if m == r8(seen, i) then
			i += 1
			continue
		end
		local stop = i + 1
		while stop < n and stop - i < MAX_RUN and r8(grid, stop) == m and r8(seen, stop) ~= m do
			stop += 1
		end
		local gap = i - last
		while gap >= 128 do
			w8(o, at, gap % 128 + 128)
			at += 1
			gap //= 128
		end
		w8(o, at, gap)
		w8(o, at + 1, m + 16 * (stop - i - 1))
		at += 2
		buffer.fill(seen, i, m, stop - i)
		i, last = stop, stop
	end
	if at == 1 and whole == 0 then
		return nil
	end
	local data = buffer.create(at)
	buffer.copy(data, 0, o, 0, at)
	return data
end

-- The whole room, and the "seen" copy to hand to Sync.changes.
function Sync.full(sim): (buffer, buffer)
	local seen = buffer.create(sim.n) -- all air
	return pack(sim.grid, seen, sim.n, 1) :: buffer, seen
end

-- What changed since seen was last updated, or nil if nothing did.
function Sync.changes(sim, seen: buffer): buffer?
	return pack(sim.grid, seen, sim.n, 0)
end

-- Updates a player's copy and marks the chunks that need redrawing.
function Sync.apply(sim, data: buffer)
	local grid, dirty, chunkOf = sim.grid, sim.dirty, sim.chunkOf
	if r8(data, 0) == 1 then
		buffer.fill(grid, 0, 0)
		buffer.fill(dirty, 0, 1)
	end
	local at, i, size = 1, 0, buffer.len(data)
	while at < size do
		local byte, scale = r8(data, at), 1
		at += 1
		while byte >= 128 do
			i += (byte - 128) * scale
			scale *= 128
			byte = r8(data, at)
			at += 1
		end
		i += byte * scale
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
