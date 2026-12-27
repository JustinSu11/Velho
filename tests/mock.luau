-- A strict fake Roblox: real datatypes, real class/property/enum names (Lune's API database), fake physics.
local rbx = require("@lune/roblox")
local db = rbx.getReflectionDatabase()
local M = { clock = 0, tasks = {}, render = {}, actions = {}, sounds = 0, created = 0, errors = {} }
local METHODS = {
	Destroy = 1,
	IsA = 1,
	FindFirstChild = 1,
	FindFirstChildOfClass = 1,
	WaitForChild = 1,
	GetChildren = 1,
	GetDescendants = 1,
	ClearAllChildren = 1,
	GetPropertyChangedSignal = 1,
	Emit = 1,
	Play = 1,
	PivotTo = 1,
	GetService = 1,
}
local function signal()
	local s = { h = {} }
	function s:Connect(f)
		table.insert(s.h, { f = f })
		return { Disconnect = function() end }
	end
	function s:Once(f)
		table.insert(s.h, { f = f, once = true })
	end
	function s:Fire(...)
		local l = table.clone(s.h)
		for _, c in l do
			if c.once then
				table.remove(s.h, table.find(s.h, c))
			end
			local co = coroutine.create(c.f)
			local ok, e = coroutine.resume(co, ...)
			if not ok then
				error(debug.traceback(co, tostring(e)), 0)
			end
			if coroutine.status(co) ~= "dead" then
				table.insert(M.waiting, co)
			end
		end
	end
	function s:Wait()
		return coroutine.yield("sig")
	end
	return s
end
M.signal = signal
M.waiting = {}
local function classInfo(c)
	local k = db:GetClass(c)
	assert(k, "no class " .. c)
	return k
end
local propCache = {}
local function findProp(class, prop)
	local key = class .. "." .. prop
	if propCache[key] ~= nil then
		return propCache[key]
	end
	local c = class
	while c do
		local k = classInfo(c)
		local p = k.Properties[prop]
		if p then
			propCache[key] = p
			return p
		end
		c = k.Superclass
	end
	propCache[key] = false
	return false
end
local function isA(class, want)
	local c = class
	while c do
		if c == want then
			return true
		end
		c = classInfo(c).Superclass
	end
	return false
end
local SIGNALS = {
	Activated = "GuiButton",
	Heartbeat = "RunService",
	CharacterAdded = "Player",
	PlayerRemoving = "Players",
	OnServerEvent = "BaseRemoteEvent",
	OnClientEvent = "BaseRemoteEvent",
	JumpRequest = "UserInputService",
	Completed = "TweenBase",
}
local DEF = {
	Part = { Size = rbx.Vector3.new(4, 1, 2), CFrame = rbx.CFrame.new(), Transparency = 0, Anchored = false },
	Humanoid = { Health = 100 },
	UIScale = { Scale = 1 },
}
local mt = {}
local function inst(class)
	M.created += 1
	local o = setmetatable({}, mt)
	rawset(o, "_c", class)
	rawset(o, "_dead", false)
	rawset(o, "_par", false)
	rawset(o, "_p", { Name = class })
	rawset(o, "_k", {})
	rawset(o, "_s", {})
	rawset(o, "_x", {})
	if DEF[class] then
		for k, v in DEF[class] do
			o._p[k] = v
		end
	end
	return o
end
M.inst = inst
local meth = {}
function meth.Destroy(o)
	o.Parent = nil
	rawset(o, "_dead", true)
	for _, k in table.clone(o._k) do
		meth.Destroy(k)
	end
end
function meth.IsA(o, c)
	classInfo(c)
	return isA(o._c, c)
end
function meth.FindFirstChild(o, n)
	for _, k in o._k do
		if k._p.Name == n then
			return k
		end
	end
end
function meth.FindFirstChildOfClass(o, c)
	for _, k in o._k do
		if k._c == c then
			return k
		end
	end
end
function meth.WaitForChild(o, n)
	return meth.FindFirstChild(o, n) or error("WaitForChild would hang: " .. n)
end
function meth.GetChildren(o)
	return table.clone(o._k)
end
function meth.GetDescendants(o)
	local r = {}
	local function go(x)
		for _, k in x._k do
			table.insert(r, k)
			go(k)
		end
	end
	go(o)
	return r
end
function meth.ClearAllChildren(o)
	for _, k in table.clone(o._k) do
		meth.Destroy(k)
	end
end
function meth.GetPropertyChangedSignal(o, p)
	assert(findProp(o._c, p), "no prop " .. p)
	local s = o._s["chg" .. p] or signal()
	o._s["chg" .. p] = s
	return s
end
function meth.Emit(o, n)
	assert(o._c == "ParticleEmitter" and type(n) == "number")
end
function meth.Play(o)
	if o._c == "Sound" then
		M.sounds += 1
	end
end
function meth.PivotTo(o, cf)
	local r = meth.FindFirstChild(o, "HumanoidRootPart")
	r.CFrame = cf
end
local extra = {}
M.extra = extra
mt.__index = function(o, k)
	if o._x[k] ~= nil then
		return o._x[k]
	end -- this one object's own fakes
	if extra[o._c] and extra[o._c][k] ~= nil then
		return extra[o._c][k]
	end
	if meth[k] then
		return meth[k]
	end
	if SIGNALS[k] then
		assert(isA(o._c, SIGNALS[k]) or o._c == SIGNALS[k], k .. " not on " .. o._c)
		o._s[k] = o._s[k] or signal()
		return o._s[k]
	end
	if k == "Parent" then
		return o._par or nil
	end
	if k == "Position" and isA(o._c, "BasePart") then
		return o._p.CFrame.Position
	end
	local p = findProp(o._c, k)
	if p then
		local v = o._p[k]
		if v == nil then
			local d = nil
			pcall(function()
				local c = o._c
				while c and d == nil do
					d = classInfo(c).DefaultProperties[k]
					c = classInfo(c).Superclass
				end
			end)
			return d
		end
		return v
	end
	local c = meth.FindFirstChild(o, k)
	if c then
		return c
	end
	error(k .. " is not a valid member of " .. o._c, 2)
end
mt.__newindex = function(o, k, v)
	if o._dead and k ~= "Parent" and v ~= nil then
		error("write to destroyed " .. o._c .. " ." .. k, 2)
	end
	if k == "Parent" then
		if o._par then
			local i = table.find(o._par._k, o)
			if i then
				table.remove(o._par._k, i)
			end
		end
		if v and o._dead then
			error("reparent destroyed", 2)
		end
		rawset(o, "_par", v or false)
		if v then
			table.insert(v._k, o)
		end
		return
	end
	local p = findProp(o._c, k)
	if not p then
		error(k .. " is not a valid property of " .. o._c, 2)
	end
	if v == nil then
		error("nil to " .. o._c .. "." .. k, 2)
	end
	local want = p.Datatype
	local t = typeof(v)
	if type(want) == "table" then
		want = want.Enum and "EnumItem:" .. tostring(want.Enum) or want.Value
	end
	want = tostring(want)
	local ok = true
	if string.find(want, "Enum") then
		ok = (t == "EnumItem")
		local n = string.match(want, "([%w_]+)$")
		if ok and n and n ~= "EnumItem" and n ~= "Enum" then
			ok = tostring(v.EnumType or ""):find(n, 1, true) ~= nil
		end
	elseif want == "Bool" then
		ok = t == "boolean"
	elseif want == "Float32" or want == "Float64" or want == "Int32" or want == "Int64" then
		ok = t == "number" and v == v
	elseif want == "String" or want == "ContentId" then
		ok = t == "string"
	elseif
		want == "Vector3"
		or want == "CFrame"
		or want == "Color3"
		or want == "UDim2"
		or want == "UDim"
		or want == "Vector2"
		or want == "NumberSequence"
		or want == "ColorSequence"
		or want == "NumberRange"
	then
		ok = t == want
	elseif want == "Color3uint8" then
		ok = t == "Color3"
	end
	if not ok then
		error(string.format("%s.%s wants %s, got %s (%s)", o._c, k, want, t, tostring(v)), 2)
	end
	if k == "Position" and isA(o._c, "BasePart") then
		o._p.CFrame = rbx.CFrame.new(v)
		return
	end
	o._p[k] = v
end
-- What Roblox would really deliver: a copy, and only of things that can be sent.
local function wire(v, seen)
	local t = typeof(v)
	if t == "table" then
		assert(not table.find(seen, v), "a table that contains itself can't be sent")
		table.insert(seen, v)
		assert(getmetatable(v) == nil, "metatables are lost when sent")
		local r, n, words = {}, 0, 0
		for k, x in v do
			assert(type(k) == "string" or type(k) == "number", "bad key")
			if type(k) == "string" then
				words += 1
			end
			n += 1
			r[k] = wire(x, seen)
		end
		assert(words == n or #v == n and words == 0, "mixed or gappy tables can't be sent")
		table.remove(seen)
		return r
	elseif t == "buffer" then
		local r = buffer.create(buffer.len(v))
		buffer.copy(r, 0, v)
		return r
	end
	assert(t == "string" or t == "number" or t == "boolean" or t == "nil" or t == "Vector3", "can't send a " .. t)
	return v
end
function M.pack(...)
	local r = table.pack(...)
	for i = 1, r.n do
		r[i] = wire(r[i], {})
	end
	return r
end
-- A data store that only keeps what the real one could: plain tables, no gaps, no
-- endless numbers. It is slow, and it fails when told to.
function M.store(wait: (number) -> ())
	local s = { entries = {}, calls = 0, delay = 0.2 }
	local function plain(v)
		assert(type(v) ~= "number" or (v == v and math.abs(v) < math.huge), "not a real number")
		assert(typeof(v) ~= "Vector3" and type(v) ~= "buffer", "only plain values can be saved")
		if type(v) == "table" then
			for _, x in v do
				plain(x)
			end
		end
	end
	local function copy(v)
		plain(v)
		return wire(v, {})
	end
	-- fail(key): true fails before anything is written, "after" once it is written.
	function s:UpdateAsync(key, change)
		s.calls += 1
		wait(s.delay)
		local how = s.fail and s.fail(key)
		assert(how ~= true, "the store is down")
		local function ask()
			local e = s.entries[key]
			local info = e and {
				GetMetadata = function()
					return copy(e.meta)
				end,
			}
			local co = coroutine.create(change)
			local r = table.pack(coroutine.resume(co, e and copy(e.value), info))
			assert(r[1], r[2])
			assert(coroutine.status(co) == "dead", "the callback can't wait")
			return r[2], r[3], r[4]
		end
		local value, users, meta = ask()
		if s.between then -- another server wrote in between, so Roblox asks again
			local f = s.between
			s.between = nil
			f()
			value, users, meta = ask()
		end
		if value == nil then
			return nil
		end
		s.entries[key] = { value = copy(value), users = copy(users or {}), meta = copy(meta or {}) }
		assert(how ~= "after", "the answer got lost")
		return copy(value)
	end
	return s
end
M.typeCheckedDatatype = function(c, p)
	return findProp(c, p)
end
return M
