-- Checks the floor 1 map: the fight fits inside it and it stays light enough to run.
local fs = require("@lune/fs")
local serde = require("@lune/serde")
local CFrame, Vector3 = require("@lune/roblox").CFrame, require("@lune/roblox").Vector3
local Config = require("./load").mod("Config")

local layout = serde.decode("json", fs.readFile("../maps/floor1/layout.json"))
local palette = serde.decode("json", fs.readFile("../maps/floor1/palette.json"))
local X, Y, Z = Config.ROOM_X, Config.ROOM_Y, Config.ROOM_Z

local parts, inside = 0, {}
for _, item in layout.items do
	local at, scale = CFrame.new(table.unpack(item, 4, 15)), item[3]
	for _, s in layout.kit[item[1]] do
		parts += 1
		assert(palette[s[5]], "no color for " .. s[5])
		assert(math.min(s[2], s[3], s[4]) * scale >= 0.05, item[1] .. " has a part too thin for Roblox")
		local cf = at
			* (CFrame.new(s[6] * scale, s[7] * scale, s[8] * scale) * CFrame.new(0, 0, 0, table.unpack(s, 9, 17)))
		-- the part's box, lined up with the world
		local a, b, c = cf.RightVector * s[2], cf.UpVector * s[3], cf.LookVector * s[4]
		local half = Vector3.new(
			math.abs(a.X) + math.abs(b.X) + math.abs(c.X),
			math.abs(a.Y) + math.abs(b.Y) + math.abs(c.Y),
			math.abs(a.Z) + math.abs(b.Z) + math.abs(c.Z)
		) * scale / 2
		local lo, hi = cf.Position - half, cf.Position + half
		-- The fight's cells fill x 1 to 1+X, y 1 to 1+Y, z 1 to 1+Z.
		if hi.X > 1.01 and lo.X < X + 0.99 and hi.Z > 1.01 and lo.Z < Z + 0.99 and hi.Y > 1.01 and lo.Y < Y + 0.99 then
			inside[item[1]] = true
		end
	end
end
assert(next(inside) == nil, "something stands in the fight area: " .. tostring(next(inside)))
assert(parts <= 8000, "too many parts: " .. parts)
print("floor 1 ok: " .. parts .. " parts, fight area clear")
