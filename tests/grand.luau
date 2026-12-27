-- A fight floor the size of The Last Watch, for tests: its hills, cover, acid
-- hollow and enemy spots, copied from maps/last-watch/layout.py on Dec 27, 2026.
-- What each piece is made of is a guess that gives the materials a lot to eat.
local Grand = {}

local SIZE_X, SIZE_Y, SIZE_Z = 224, 40, 212
local MID_X, MID_Z, BASE = 113, 107, 6 -- the grid cell of the map's (0, 0), and its lowest layers of rock
Grand.SIZE = { SIZE_X, SIZE_Y, SIZE_Z }

local function smooth(a: number, b: number, v: number): number
	local t = math.clamp((v - a) / (b - a), 0, 1)
	return t * t * (3 - 2 * t)
end
local function far(x: number, z: number): number
	return math.sqrt(x * x + z * z)
end

-- Ground height on the map, like height() in layout.py.
local function height(x: number, z: number): number
	local h = 2.6 * smooth(40, 105, math.abs(x)) + 0.9 * math.sin(x * 0.06 + 1) * math.cos(z * 0.07)
	h *= smooth(9, 22, math.abs(x)) * smooth(37, 50, far(x, z - 4))
	h -= 3.6 * (1 - smooth(14, 27, far(x - 58, z - 22)))
	local land = (1 - smooth(15, 36, math.abs(x))) * (1 - smooth(-90, -63, z))
	h = h * (1 - land) + 10 * land
	local e = (math.abs(x / 112) ^ 3 + math.abs(z / 106) ^ 3) ^ (1 / 3)
	local rise = smooth(1.04, 1.32, e) * (26 + 7 * math.sin(x * 0.035) * math.cos(z * 0.03))
	return h + (if z > 70 then rise * smooth(14, 20, math.abs(x)) else rise)
end

-- material, x, z, width, depth, height, turn in degrees
local BOXES = {
	{ "WOOD", -70, -42, 18, 18, 17, 12 },
	{ "WOOD", -60, 42, 62, 16, 14, 28 },
	{ "WOOD", -29, 63, 16, 16, 12, 20 },
	{ "BEDROCK", 92, 30, 32, 32, 40, 0 },
	{ "BEDROCK", 60, 57, 40, 9, 13, 18 },
	{ "BEDROCK", 72, -14, 34, 8, 11, -34 },
	{ "BEDROCK", -86, 2, 19, 17, 17, 35 },
	{ "BEDROCK", 34, -72, 14, 11, 10, -30 },
	{ "STONE", -20, 12, 11, 11, 4.2, 0 },
	{ "STONE", 34, 24, 8.5, 5.5, 13, -58 },
	{ "STONE", 20, 39, 8.5, 5.5, 12, -32 },
	{ "STONE", -20, 39, 8.5, 5.5, 15, 30 },
	{ "STONE", -40, 32, 11, 6, 6.5, 62 },
	{ "STONE", -38, -10, 8.5, 5.5, 13, 110 },
	{ "STONE", -21, -30, 8.5, 5.5, 15, 150 },
	{ "STONE", 21, -30, 8.5, 5.5, 12, 30 },
	{ "STONE", 39, -8, 8.5, 5.5, 13, 70 },
	{ "WOOD", 74, -62, 14, 12, 10, -30 },
	{ "WOOD", 56, -78, 14, 12, 10, 24 },
	{ "WOOD", 46, -50, 11, 6, 6.5, 24 },
	{ "WOOD", 27, -52, 9, 4.6, 4.4, -12 },
	{ "WOOD", -30, -62, 9, 4.6, 4.4, 40 },
	{ "WOOD", -88, -66, 9, 4.6, 4.4, -20 },
	{ "WOOD", 84, -34, 9, 4.6, 4.4, 70 },
	{ "WOOD", -14, -50, 6, 5, 5.5, 10 },
	{ "WOOD", 48, 82, 7, 5, 5.5, -16 },
	{ "WOOD", -58, -56, 7, 5, 5.5, 30 },
	{ "WOOD", 13, 62, 6, 5, 5.5, 80 },
	{ "WOOD", 88, -72, 7, 5, 5.5, 10 },
	{ "OIL", -50, 7, 6, 5, 4, 0 },
	{ "OIL", 40, 66, 6, 5, 4, 90 },
	{ "OIL", 30, -40, 6, 5, 4, 200 },
	{ "STONE", -52, 82, 17, 4, 10, -14 },
	{ "STONE", 70, 80, 20, 4, 11, 24 },
	{ "STONE", -98, 32, 18, 4, 11, 80 },
	{ "STONE", -42, -82, 17, 4, 10, 18 },
	{ "STONE", 98, -46, 18, 4, 11, 100 },
	{ "STONE", -66, -14, 20, 4, 11, -24 },
	{ "STONE", 54, -22, 17, 4, 10, 40 },
	{ "STONE", 26, 58, 8, 7, 7, 30 },
	{ "STONE", -90, -24, 8, 7, 7, 80 },
	{ "STONE", 14, -66, 6, 5, 5, 10 },
	{ "STONE", -12, 78, 8, 7, 7, 140 },
	{ "STONE", 92, 70, 9, 8, 8, 200 },
	{ "STONE", -74, 84, 9, 8, 8, 20 },
	{ "WOOD", -66, -84, 11, 11, 6, 0 },
	{ "WOOD", -10, 58, 8, 8, 4.5, 50 },
	{ "WOOD", 88, 90, 11, 11, 6, 90 },
	{ "STONE", -88, 74, 9, 8, 9, 48 },
	{ "STONE", -22, -80, 5, 5, 10, 0 },
	{ "STONE", 22, -80, 5, 5, 10, 0 },
}
local ENEMIES = {
	{ -70, 74 },
	{ 44, 92 },
	{ -92, -10 },
	{ 92, 74 },
	{ 98, -20 },
	{ -24, 86 },
	{ 72, -36 },
	{ -60, -70 },
}

-- Map coordinates to a spot on the ground in the grid.
function Grand.spot(x: number, z: number): (number, number, number)
	return x + MID_X, math.floor(height(x, z) + 0.5) + BASE, z + MID_Z
end

function Grand.groundAt(x: number, z: number): number
	return math.floor(height(x + 0.5 - MID_X, z + 0.5 - MID_Z) + 0.5) + BASE
end

-- Calls put(x, y, z, name of the material) for every cell above the ground.
function Grand.cover(put: (number, number, number, string) -> ())
	for _, b in BOXES do
		local kind, w, d, turn = b[1] :: string, b[4] :: number, b[5] :: number, math.rad(b[7] :: number)
		local cx, cz = MID_X + b[2] :: number, MID_Z + b[3] :: number
		local c, s, reach = math.cos(turn), math.sin(turn), math.ceil(far(w, d) / 2)
		local _, foot = Grand.spot(b[2] :: number, b[3] :: number)
		local top = math.min(SIZE_Y, foot + math.floor(b[6] :: number + 0.5) - 1)
		for z = math.max(1, cz - reach), math.min(SIZE_Z, cz + reach) do
			for x = math.max(1, cx - reach), math.min(SIZE_X, cx + reach) do
				local dx, dz = x + 0.5 - cx, z + 0.5 - cz
				local u, v = math.abs(dx * c + dz * s), math.abs(dz * c - dx * s)
				if u > w / 2 or v > d / 2 then
					continue
				end
				for y = Grand.groundAt(x, z), top do
					local inside = u < w / 2 - 1 and v < d / 2 - 1 and y > foot and y < top
					put(x, y, z, if kind == "OIL" and not inside then "WOOD" else kind)
				end
			end
		end
	end
	for z = 1, SIZE_Z do -- the acid hollow, filled up to the ground around it
		for x = 1, SIZE_X do
			if far(x - 58 - MID_X, z - 22 - MID_Z) < 27 then
				for y = Grand.groundAt(x, z), BASE - 1 do
					put(x, y, z, "ACID")
				end
			end
		end
	end
end

-- The room that World.new takes, with one enemy of a kind at each spot.
function Grand.build(L, kinds: { string }?)
	local Sim, Enemies = L.mod("Sim"), L.mod("Enemies")
	local sim = Sim.new(SIZE_X, SIZE_Y, SIZE_Z, true)
	for z = 1, SIZE_Z do
		for x = 1, SIZE_X do
			sim:lay(x, 1, z, x, Grand.groundAt(x, z) - 1, z, Sim.BEDROCK)
		end
	end
	Grand.cover(function(x, y, z, name)
		sim:lay(x, y, z, x, y, z, Sim[name])
	end)
	local enemies = {}
	for i, at in ENEMIES do
		local x, y, z = Grand.spot(at[1], at[2])
		local kind = if kinds then kinds[(i - 1) % #kinds + 1] else "Grunt"
		while not Enemies.fits(sim, x, y, z, Enemies.new(kind, x, y, z).r, 7) do
			y += 1
		end
		table.insert(enemies, Enemies.new(kind, x, y, z))
	end
	local x, y, z = Grand.spot(0, -100)
	return { sim = sim, enemies = enemies, kind = "Grand", name = "Grand floor", spawn = { x = x, y = y, z = z } }
end

return Grand
