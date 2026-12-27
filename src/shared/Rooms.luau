--!nonstrict
-- Builds a room out of hand-made pieces dropped into a 3x3 layout.
-- The first 9 studs (entrance) and last 6 studs (doors) always stay clear.
local Sim = require(script.Parent.Sim)
local Config = require(script.Parent.Config)
local Enemies = require(script.Parent.Enemies)
local Encounter = require(script.Parent.Encounter)
local Rooms = {}

local W, S, G = Sim.WOOD, Sim.STONE, Sim.GLASS
local rnd = math.random

local function box(sim, x, y, z, w, h, d, shell: number, liquid: number)
	sim:fill(x, y, z, x + w - 1, y + h - 1, z + d - 1, shell)
	sim:fill(x + 1, y + 1, z + 1, x + w - 2, y + h - 2, z + d - 2, liquid)
end

-- Each piece is placed around a middle point (cx, cz) and stays within 5 studs of it.
local Piece = {}
function Piece.crates(sim, cx, cz)
	sim:fill(cx - 4, 1, cz - 2, cx - 1, 4, cz + 1, W)
	sim:fill(cx + 1, 1, cz - 3, cx + 3, 3, cz - 1, W)
	sim:fill(cx - 3, 5, cz - 1, cx - 1, 7, cz + 1, W)
end
function Piece.oilBarrels(sim, cx, cz)
	box(sim, cx - 4, 1, cz - 3, 5, 6, 5, W, Sim.OIL)
	box(sim, cx + 2, 1, cz, 4, 5, 4, W, Sim.OIL)
end
function Piece.waterTanks(sim, cx, cz)
	box(sim, cx - 4, 1, cz - 3, 6, 7, 6, G, Sim.WATER)
end
function Piece.acidTank(sim, cx, cz)
	box(sim, cx - 2, 1, cz - 2, 5, 6, 5, G, Sim.ACID)
end
function Piece.wall(sim, cx, cz)
	if rnd() < 0.5 then
		sim:fill(cx - 5, 1, cz, cx + 4, rnd(5, 9), cz + 1, S)
	else
		sim:fill(cx, 1, cz - 4, cx + 1, rnd(5, 9), cz + 4, S)
	end
end
function Piece.pillar(sim, cx, cz)
	sim:fill(cx - 1, 1, cz - 1, cx + 1, Config.ROOM_Y, cz + 1, S)
end
function Piece.tower(sim, cx, cz) -- wood platform with steps, a safe spot that can burn
	for _, dx in { -4, 3 } do
		for _, dz in { -3, 3 } do
			sim:fill(cx + dx, 1, cz + dz, cx + dx + 1, 7, cz + dz, W)
		end
	end
	sim:fill(cx - 4, 8, cz - 3, cx + 4, 8, cz + 3, W)
end
function Piece.basin(sim, cx, cz)
	sim:fill(cx - 5, 1, cz - 4, cx + 5, 2, cz + 4, S)
	sim:fill(cx - 4, 1, cz - 3, cx + 4, 2, cz + 3, Sim.WATER)
end
function Piece.oilPool(sim, cx, cz)
	sim:fill(cx - 5, 1, cz - 4, cx + 5, 1, cz + 4, S)
	sim:fill(cx - 4, 1, cz - 3, cx + 4, 1, cz + 3, Sim.OIL)
end
function Piece.empty() end

local function hang(sim, cx, cz, liquid: number) -- glass tank under the ceiling: shoot it to drop the liquid
	box(sim, cx - 3, 13, cz - 3, 7, 5, 7, G, liquid)
end

Rooms.Types = {
	Timber = {
		name = "Timber Hall",
		hint = "wood and oil",
		pieces = { "crates", "tower", "oilBarrels", "crates", "wall", "empty" },
		hang = Sim.OIL,
		hangs = 1,
	},
	Cistern = {
		name = "Cistern",
		hint = "water and stone",
		pieces = { "basin", "waterTanks", "wall", "pillar", "crates", "empty" },
		hang = Sim.WATER,
		hangs = 2,
	},
	Cellar = {
		name = "Oil Cellar",
		hint = "a lot of oil",
		pieces = { "oilBarrels", "oilPool", "wall", "oilBarrels", "pillar", "empty" },
		hang = Sim.OIL,
		hangs = 2,
	},
	Works = {
		name = "Acid Works",
		hint = "acid tanks",
		pieces = { "acidTank", "wall", "acidTank", "crates", "tower", "empty" },
		hang = Sim.ACID,
		hangs = 2,
	},
	Arena = {
		name = "The Brute's Den",
		hint = "boss",
		pieces = { "pillar", "empty", "oilBarrels", "empty", "wall", "waterTanks" },
		hang = Sim.OIL,
		hangs = 3,
	},
}
Rooms.Choices = { "Timber", "Cistern", "Cellar", "Works" }

-- Finds a spot on open floor where a body fits.
function Rooms.freeSpot(sim, r: number, h: number, minZ: number)
	for _ = 1, 400 do
		local x, z = rnd(4, Config.ROOM_X - 3) + 0.5, rnd(minZ, Config.ROOM_Z - 5) + 0.5
		if Enemies.fits(sim, x, 1, z, r + 0.3, h) and sim:get(x, 1, z) == Sim.AIR then
			return x, 1, z
		end
	end
	return Config.ROOM_X / 2, 1, Config.ROOM_Z - 5
end

function Rooms.build(kind: string, depth: number, players: number?)
	local climb = (depth - 1) // Config.ROOMS_PER_RUN
	local stage = (depth - 1) % Config.ROOMS_PER_RUN + 1
	local def = Rooms.Types[kind]
	local sim = Sim.new(Config.ROOM_X, Config.ROOM_Y, Config.ROOM_Z)
	local spots = {}
	for _, z in { 15, 26, 37 } do
		for _, x in { 9, 24, 39 } do
			table.insert(spots, { x + rnd(-1, 1), z + rnd(-1, 1) })
		end
	end
	for k = #spots, 2, -1 do -- shuffle
		local j = rnd(1, k)
		spots[k], spots[j] = spots[j], spots[k]
	end
	for k, spot in spots do
		local name = def.pieces[(k - 1) % #def.pieces + 1]
		if depth >= 11 and k == 1 then
			name = ({ "acidTank", "oilBarrels", "waterTanks" })[(climb + stage) % 3 + 1]
		end
		Piece[name](sim, spot[1], spot[2])
		-- hang tanks only over low pieces so they never overlap
		if k > #spots - def.hangs and name ~= "pillar" and name ~= "tower" then
			hang(sim, spot[1], spot[2], def.hang)
		end
	end
	local enemies = {}
	local wave = Config.WAVES[stage]
	for slot, count in wave do
		-- Keep the Spitter kind for combat, acid spills and client models.
		local elite = slot == "EliteSpitter"
		local enemyKind = if elite then "Spitter" else slot
		local e = Config.ENEMIES[enemyKind]
		local extra = if slot == "Grunt" then Encounter.extra(stage, climb, players) else 0
		for i = 1, count + extra do
			local x, y, z = Rooms.freeSpot(sim, e.r, e.h, 20)
			local foe = Enemies.new(enemyKind, x, y, z, elite)
			if slot == "Grunt" or slot == "Brute" then
				Encounter.assign(foe, slot, i, climb, stage)
			end
			table.insert(enemies, foe)
		end
	end
	return { sim = sim, enemies = enemies, kind = kind, name = def.name }
end

return Rooms
