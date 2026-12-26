local fs = require("@lune/fs")
local luau = require("@lune/luau")
local rbx = require("@lune/roblox")
local cache = {}
local L = {}
local function mod(name)
	if cache[name] then
		return cache[name].v
	end
	local src = fs.readFile("../src/shared/" .. name .. ".luau")
	local parent = setmetatable({}, {
		__index = function(_, k)
			return k
		end,
	})
	local f = luau.load(luau.compile(src, { optimizationLevel = 2 }), {
		debugName = name,
		injectGlobals = true,
		codegenEnabled = L.native == true,
		environment = {
			script = { Parent = parent },
			require = function(n)
				return mod(n)
			end,
			Color3 = rbx.Color3,
			Vector3 = rbx.Vector3,
		},
	})
	local v = f()
	cache[name] = { v = v }
	return v
end
L.mod = mod
return L
