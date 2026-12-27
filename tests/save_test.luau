-- Saves against a fake store: slow, failing, shared by two servers. Real data stores need a published place.
local fs = require("@lune/fs")
local luau = require("@lune/luau")
local M = require("./mock")
local mod = require("./load").mod
local Config, Wand = mod("Config"), mod("Wand")
local RULES = Config.SAVE

-- ---------- time that only moves when everyone waits ----------
local now, sleeping = 1000, {}
local function wait(seconds: number?)
	local start = now
	table.insert(sleeping, { at = now + (seconds or 0), co = coroutine.running() })
	coroutine.yield()
	return now - start
end
local function resume(co, ...)
	local ok, err = coroutine.resume(co, ...)
	assert(ok, debug.traceback(co, tostring(err)))
end
local function go(f)
	resume(coroutine.create(f))
end
local function pass(seconds: number)
	local stop = now + seconds
	while true do
		table.sort(sleeping, function(a, b)
			return a.at < b.at
		end)
		if not sleeping[1] or sleeping[1].at > stop then
			break
		end
		local s = table.remove(sleeping, 1)
		now = s.at
		resume(s.co)
	end
	now = stop
end

local shared = {
	WaitForChild = function(_, name)
		return name
	end,
}
local Save = luau.load(luau.compile(fs.readFile("../src/server/Save.luau")), {
	debugName = "Save",
	injectGlobals = true,
	environment = {
		game = {
			GetService = function()
				return {
					WaitForChild = function()
						return shared
					end,
				}
			end,
		},
		require = mod,
		warn = function() end,
		os = {
			time = function()
				return math.floor(now)
			end,
		},
		task = { wait = wait, spawn = go },
	},
})()

local ids = 0
local function newServer(store, alone: boolean?)
	return Save.new(store, function()
		ids += 1
		return "session" .. ids
	end, alone == true)
end
-- Loads and returns the answer, and how long it took.
local function load(server, user: number)
	local start, r = now, nil
	go(function()
		local session, data, problem = server:load(user)
		r = { session = session, data = data, problem = problem, took = now - start }
	end)
	pass(60)
	assert(r, "a load must end")
	return r
end
local function run(f)
	local done, result = false, nil
	go(function()
		result = f()
		done = true
	end)
	pass(60)
	assert(done, "a save must end")
	return result
end
local function same(a, b): boolean
	if type(a) ~= "table" or type(b) ~= "table" then
		return a == b
	end
	for k, v in a do
		if not same(v, b[k]) then
			return false
		end
	end
	for k in b do
		if a[k] == nil then
			return false
		end
	end
	return true
end
local function rich()
	return {
		version = 1,
		checkpoint = 35,
		materials = 12,
		gold = 340,
		wands = {
			{ cards = { "Trigger", "Spark", "Blast", false, false } },
			{ cards = { false, "Water" } },
		},
		bag = { "Oil", "Oil", "Double" },
		best = { ["5 Arena 2"] = 91.253 },
		gear = { { slot = "robe", level = 12, stats = { health = 8 }, cards = { "OnHit", false } } },
		worn = { { slot = "hat" } },
	}
end

-- ---------- coming back ----------
do
	local store = M.store(wait)
	local first = newServer(store)
	local r = load(first, 7)
	assert(r.data.checkpoint == 0 and #r.data.bag == 0 and r.data.wands == nil, "a new player starts fresh")
	assert(store.entries.Player_7.users[1] == 7, "the save names its owner, so Roblox can delete it on request")
	r.session.read = rich
	assert(run(function()
		return first:save(r.session)
	end))
	run(function()
		first:close(r.session)
	end)
	assert(next(first.sessions) == nil and store.entries.Player_7.meta.lock == nil, "leaving lets go of the save")
	local again = load(newServer(store), 7)
	assert(same(again.data, rich()), "everything comes back on another server, empty slots included")
	assert(again.took < 1, "and right away")
end

-- ---------- a store that fails ----------
do
	local store = M.store(wait)
	store.entries.Player_7 = { value = rich(), users = { 7 }, meta = {} }
	local before = store.entries.Player_7
	store.fail = function()
		return true
	end
	local server = newServer(store)
	local r = load(server, 7)
	assert(not r.session and not r.data and r.problem == "offline", "no session, so nothing can be saved over it")
	assert(store.calls == RULES.TRIES and store.entries.Player_7 == before, "the save is untouched")
	local tries = 0
	store.fail = function()
		tries += 1
		return tries <= 2
	end
	r = load(server, 7)
	assert(r.data.checkpoint == 35, "a short hiccup is tried again")

	-- a save that fails for a while
	local data = rich()
	r.session.read = function()
		return data
	end
	tries = 0
	go(function()
		server:save(r.session)
	end)
	pass(0.5)
	data.checkpoint = 40 -- earned while the first try was failing
	pass(60)
	assert(store.entries.Player_7.value.checkpoint == 40, "each try saves what is true by then")

	-- the store says it failed, but it did write
	store.fail = function()
		return "after"
	end
	go(function()
		server:close(r.session)
	end)
	pass(0.3)
	store.fail = nil
	pass(60)
	assert(next(server.sessions) == nil and store.entries.Player_7.value.checkpoint == 40, "still closes")
	local lost = true
	store.fail = function()
		local how = lost and "after"
		lost = false
		return how
	end
	r = load(server, 7)
	assert(r.data and r.data.checkpoint == 40, "a load whose answer got lost knows its own lock")
end

-- ---------- two servers ----------
do
	local store = M.store(wait)
	local old, new = newServer(store), newServer(store)
	local a = load(old, 7)
	a.session.read = rich
	-- they leave and join elsewhere before the last save is through
	local b
	go(function()
		local session, data = new:load(7)
		b = { session = session, data = data }
	end)
	pass(1.5)
	assert(not b, "the new server waits")
	go(function()
		old:close(a.session)
	end)
	pass(20)
	assert(same(b.data, rich()), "and gets the newest save")
	assert(not run(function()
		return old:save(a.session)
	end), "the old server can't save any more")

	-- the server crashed: its lock runs out
	b.session.read = rich
	run(function()
		return new:save(b.session)
	end)
	local c = load(old, 7)
	assert(c.problem == "busy" and not c.data, "still open elsewhere")
	pass(RULES.LOCK_SECONDS)
	c = load(old, 7)
	assert(c.data.checkpoint == 35, "after a crash the save opens again")
	b.session.read = Save.fresh
	assert(not run(function()
		return new:save(b.session)
	end) and store.entries.Player_7.value.checkpoint == 35, "a server that comes back can't undo that")
	run(function()
		new:close(b.session)
	end)
	assert(store.entries.Player_7.meta.lock == c.session.id, "or let go of someone else's lock")
	assert(RULES.LOCK_SECONDS > 2 * RULES.AUTOSAVE_SECONDS, "one failed autosave can't cost the lock")

	-- another server gets there between reading and writing
	store = M.store(wait)
	store.between = function()
		store.entries.Player_7 = { value = rich(), users = { 7 }, meta = { lock = "other", at = math.floor(now) } }
	end
	local d = load(newServer(store), 7)
	assert(d.problem == "busy" and store.entries.Player_7.meta.lock == "other", "first come, first served")

	local studio = load(newServer(store, true), 7)
	assert(studio.data, "Studio doesn't wait for a test that was stopped halfway")
end

-- ---------- saves that make no sense ----------
do
	local function try(change)
		local value = rich()
		value = change(value) or value
		local store = M.store(wait)
		store.entries.Player_7 = { value = value, users = { 7 }, meta = {} }
		local r = load(newServer(store), 7)
		assert(store.entries.Player_7.value == value or r.data, "what can't be read stays as it was")
		return r.data, r.problem, store
	end
	for name, change in
		{
			["not a table"] = function()
				return "hello"
			end,
			["no version"] = function(v)
				v.version = nil
			end,
			["half a checkpoint"] = function(v)
				v.checkpoint = 37
			end,
			["a negative checkpoint"] = function(v)
				v.checkpoint = -5
			end,
			["words for gold"] = function(v)
				v.gold = "lots"
			end,
			["no bag"] = function(v)
				v.bag = nil
			end,
			["one wand"] = function(v)
				v.wands[2] = nil
			end,
			["a wand without slots"] = function(v)
				v.wands[1].cards = {}
			end,
		}
	do
		local data, problem = try(change)
		assert(not data and problem == "damaged", name)
	end
	local data, problem = try(function(v)
		v.version = 2
	end)
	assert(not data and problem == "newer", "an older server leaves a newer save alone")
	data = try(function(v)
		v.wands[1].cards[1] = "Removed"
		v.bag[1] = "Removed"
	end)
	assert(data.wands[1].cards[1] == false and #data.wands[1].cards == 5 and #data.bag == 2, "a removed card is gone")
end

-- ---------- a server that shuts down ----------
do
	local store = M.store(wait)
	local server = newServer(store)
	for user = 1, 4 do
		load(server, user).session.read = rich
	end
	local start, took = now, nil
	go(function()
		server:closeAll()
		took = now - start
	end)
	pass(60)
	assert(took and took < 1, "everyone is saved at once: " .. tostring(took))
	for user = 1, 4 do
		local e = store.entries["Player_" .. user]
		assert(e.value.checkpoint == 35 and not e.meta.lock, "player " .. user)
	end
	load(server, 1)
	store.delay = 1e6
	took = nil
	start = now
	go(function()
		server:closeAll()
		took = now - start
	end)
	pass(60)
	assert(took and took < 30, "and it never waits past Roblox's 30 seconds")
end

-- ---------- a very long career ----------
do
	local data = rich()
	for i = 1, 20000 do
		data.bag[i] = Wand.Order[i % #Wand.Order + 1]
	end
	for floor = 1, 2000 do
		data.best[floor .. " Cistern 4"] = 100.123
	end
	local size = #require("@lune/serde").encode("json", data)
	print(string.format("20,000 cards and 2,000 best times: %.0f KB of 4,194", size / 1000))
	assert(size < 4194304 / 2, "far below Roblox's limit")
end
print("saves fine")
