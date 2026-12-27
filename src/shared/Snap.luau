--!nonstrict
-- Packs where everyone is into one small buffer, sent many times a second.
-- A lost one doesn't matter because the next replaces it, so it goes through an
-- UnreliableRemoteEvent. Roblox drops those above 1,000 bytes: LIMIT stays below.
local Config = require(script.Parent.Config)
local Wand = require(script.Parent.Wand)

local Snap = { LIMIT = 900 }

local HEAD, PLAYER, ENEMY, SHOT, FIRE, MARK = 14, 25, 11, 12, 3, 6
local FINEST = 1000 -- positions are sent in thousandths of a stud, or coarser if the floor is over 65 studs
local TURN = 2 * math.pi

local function u8(v: number): number
	return math.clamp(math.floor(v + 0.5), 0, 255)
end
local function u16(v: number): number
	return math.clamp(math.floor(v + 0.5), 0, 65535)
end
local function flags(list: { boolean }): number
	local n = 0
	for i, on in list do
		if on then
			n += 2 ^ (i - 1)
		end
	end
	return n
end
local function flag(n: number, i: number): boolean
	return bit32.btest(n, 2 ^ (i - 1))
end
-- Clients only need to know that a stain is there, not how long it lasts.
local function stains(n: number, into)
	into.oil, into.wet, into.burn, into.inAcid =
		if flag(n, 1) then 1 else 0, if flag(n, 2) then 1 else 0, if flag(n, 3) then 1 else 0, flag(n, 4)
	return into
end

local function writeSpot(b: buffer, at: number, o, grid: number)
	buffer.writeu16(b, at, u16(o.x * grid))
	buffer.writeu16(b, at + 2, u16(o.y * grid))
	buffer.writeu16(b, at + 4, u16(o.z * grid))
end
local function readSpot(b: buffer, at: number, into, grid: number)
	into.x, into.y, into.z =
		buffer.readu16(b, at) / grid, buffer.readu16(b, at + 2) / grid, buffer.readu16(b, at + 4) / grid
	return into
end

-- seq counts up so late arrivals can be ignored. fires is a list of { x, y, z }.
-- stepMs and packMs are how long the server took, for the performance display.
-- seconds is the floor clock.
function Snap.pack(seq: number, room: number, world, fires, stepMs: number, packMs: number, seconds: number): buffer
	local sim = world.sim
	local grid = math.min(FINEST, 65535 // math.max(sim.X, sim.Y, sim.Z))
	local living, marks = {}, {}
	for _, e in world.enemies do
		if e.hp > 0 then
			table.insert(living, e)
			for _, m in e.marks or {} do
				table.insert(marks, m)
			end
		end
	end
	local size = HEAD + #world.order * PLAYER + #living * ENEMY + #fires * FIRE + #marks * MARK
	local shots = math.clamp((Snap.LIMIT - size) // SHOT, 0, math.min(255, #world.shots))
	local b = buffer.create(size + shots * SHOT)
	buffer.writeu16(b, 0, seq % 65536)
	buffer.writeu8(b, 2, room % 256)
	buffer.writeu8(b, 3, u8(stepMs * 10))
	buffer.writeu8(b, 4, u8(packMs * 10))
	buffer.writeu8(b, 5, #world.order)
	buffer.writeu8(b, 6, #living)
	buffer.writeu8(b, 7, #fires)
	buffer.writeu8(b, 8, shots)
	buffer.writeu8(b, 9, #marks)
	buffer.writeu16(b, 10, u16(math.floor(seconds * 10)))
	buffer.writeu16(b, 12, grid)
	local at = HEAD
	for _, p in world.order do
		buffer.writef64(b, at, p.id)
		writeSpot(b, at + 8, p, grid)
		buffer.writeu16(b, at + 14, u16(math.ceil(p.hp * 10)))
		buffer.writeu16(b, at + 16, u16(p.maxHp * 10))
		buffer.writeu8(b, at + 18, u8(p.mana / Config.MANA * 255))
		buffer.writeu8(
			b,
			at + 19,
			flags({ p.oil > 0, p.wet > 0, p.burn > 0, p.inAcid, p.state == "up", p.state == "out" })
		)
		buffer.writeu8(b, at + 20, p.wands[1].pointer)
		buffer.writeu8(b, at + 21, p.wands[2].pointer)
		buffer.writeu8(b, at + 22, u8(math.ceil((p.downLeft or 0) * 10)))
		buffer.writeu8(b, at + 23, u8((p.reviveSeconds or 0) / Config.PHOENIX.REVIVE_SECONDS * 255))
		buffer.writeu8(b, at + 24, u8(p.charge or 0))
		at += PLAYER
	end
	for _, e in living do
		buffer.writeu8(b, at, e.id)
		writeSpot(b, at + 1, e, grid)
		buffer.writeu8(b, at + 7, math.floor(e.face % TURN / TURN * 256) % 256)
		buffer.writeu16(b, at + 8, u16(math.ceil(e.hp * 10)))
		buffer.writeu8(b, at + 10, flags({ e.oil > 0, e.wet > 0, e.burn > 0, e.inAcid, e.wind > 0 }))
		at += ENEMY
	end
	for _, f in fires do
		for i = 1, 3 do
			buffer.writeu8(b, at + i - 1, f[i])
		end
		at += FIRE
	end
	for _, m in marks do
		buffer.writeu16(b, at, u16(m.x * grid))
		buffer.writeu16(b, at + 2, u16(m.z * grid))
		buffer.writeu8(b, at + 4, u8(m.r * 10))
		buffer.writeu8(b, at + 5, u8(m.left * 100))
		at += MARK
	end
	for i = #world.shots - shots + 1, #world.shots do -- newest ones if they don't all fit
		local p = world.shots[i]
		buffer.writeu16(b, at, p.id % 65536)
		writeSpot(b, at + 2, p, grid)
		buffer.writeu8(b, at + 8, table.find(Wand.Order, p.shot.card) :: number + (if p.shot.grow > 0 then 128 else 0))
		for k, v in { p.vx, p.vy, p.vz } do
			buffer.writei8(b, at + 8 + k, math.clamp(math.floor(v + 0.5), -127, 127))
		end
		at += SHOT
	end
	return b
end

-- players, enemies and shots come back by id.
function Snap.read(b: buffer)
	local r8, grid = buffer.readu8, buffer.readu16(b, 12)
	local snap = {
		seq = buffer.readu16(b, 0),
		room = r8(b, 2),
		stepMs = r8(b, 3) / 10,
		packMs = r8(b, 4) / 10,
		seconds = buffer.readu16(b, 10) / 10,
		players = {} :: any,
		enemies = {} :: any,
		shots = {} :: any,
		fires = {} :: any,
		marks = {} :: any,
	}
	local at = HEAD
	for _ = 1, r8(b, 5) do
		local f = r8(b, at + 19)
		snap.players[buffer.readf64(b, at)] = stains(
			f,
			readSpot(b, at + 8, {
				hp = buffer.readu16(b, at + 14) / 10,
				maxHp = buffer.readu16(b, at + 16) / 10,
				mana = r8(b, at + 18) / 255 * Config.MANA,
				up = flag(f, 5),
				out = flag(f, 6),
				downLeft = r8(b, at + 22) / 10,
				revived = r8(b, at + 23) / 255,
				charge = r8(b, at + 24),
				pointers = { r8(b, at + 20), r8(b, at + 21) },
			}, grid)
		)
		at += PLAYER
	end
	for _ = 1, r8(b, 6) do
		local f = r8(b, at + 10)
		snap.enemies[r8(b, at)] = stains(
			f,
			readSpot(b, at + 1, {
				face = r8(b, at + 7) / 256 * TURN,
				hp = buffer.readu16(b, at + 8) / 10,
				wind = if flag(f, 5) then 1 else 0,
			}, grid)
		)
		at += ENEMY
	end
	for _ = 1, r8(b, 7) do
		table.insert(snap.fires, { r8(b, at), r8(b, at + 1), r8(b, at + 2) })
		at += FIRE
	end
	for _ = 1, r8(b, 9) do
		table.insert(snap.marks, {
			x = buffer.readu16(b, at) / grid,
			z = buffer.readu16(b, at + 2) / grid,
			r = r8(b, at + 4) / 10,
			left = r8(b, at + 5) / 100,
		})
		at += MARK
	end
	for _ = 1, r8(b, 8) do
		local card = r8(b, at + 8)
		snap.shots[buffer.readu16(b, at)] = readSpot(b, at + 2, {
			card = Wand.Order[card % 128],
			big = card >= 128,
			vx = buffer.readi8(b, at + 9),
			vy = buffer.readi8(b, at + 10),
			vz = buffer.readi8(b, at + 11),
		}, grid)
		at += SHOT
	end
	return snap
end

return Snap
