--!strict
-- Keeps what a player earned after they leave: one plain table per player in a data store.
-- A key is locked to one session at a time, so an old server can't save over a newer game.
-- The lock sits in the key's metadata, next to the save. How Roblox suggests doing this:
-- https://create.roblox.com/docs/cloud-services/data-stores/player-data-purchasing#session-locking
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Shared = ReplicatedStorage:WaitForChild("Game")
local Config = require(Shared:WaitForChild("Config"))
local Wand = require(Shared:WaitForChild("Wand"))
local RULES = Config.SAVE

export type Cards = { string | false }
export type WandCards = { cards: Cards }
export type Data = {
	version: number,
	checkpoint: number,
	materials: number,
	gold: number,
	wands: { WandCards }?, -- none yet: start with the first two
	bag: { string },
	best: { [string]: number },
	gear: { unknown },
	worn: { unknown },
}
export type Session = {
	id: string,
	userId: number,
	read: (() -> Data)?, -- set this to what should be saved, read at the moment of each save
	lost: boolean, -- another server took over, so nothing more gets saved from here
	closing: boolean,
}
-- "busy": still open in another session. "damaged", "newer": not touched, a person has to look.
export type Problem = "busy" | "damaged" | "newer" | "offline"

type Meta = { lock: string?, at: number? }
type KeyInfo = { GetMetadata: (KeyInfo) -> { [string]: unknown } }
type Transform = (unknown, KeyInfo?) -> (unknown, { number }?, Meta?)
export type Store = { UpdateAsync: (Store, string, Transform) -> unknown }

local Save = {}
Save.__index = Save
export type Save = typeof(setmetatable(
	{} :: { store: Store, alone: boolean, newId: () -> string, sessions: { [Session]: true } },
	Save
))

-- alone: only one server exists, as in Studio. Then there is nobody to wait for, and one try is enough.
function Save.new(store: Store, newId: () -> string, alone: boolean): Save
	return setmetatable({ store = store, alone = alone, newId = newId, sessions = {} }, Save)
end

-- ---------- what a save looks like ----------
function Save.fresh(): Data
	return {
		version = RULES.VERSION,
		checkpoint = 0,
		materials = 0,
		gold = 0,
		bag = {},
		best = {},
		gear = {},
		worn = {},
	}
end

local function whole(value: unknown): number?
	if type(value) == "number" and value >= 0 and value < 2 ^ 53 and value % 1 == 0 then
		return value
	end
	return nil
end

local function list(value: unknown): { unknown }?
	return if type(value) == "table" then table.clone(value :: { unknown }) else nil
end

-- A card the game no longer has leaves an empty slot.
local function readCards(value: unknown): Cards?
	local items = list(value)
	if not items then
		return nil
	end
	local cards: Cards = {}
	for i, id in items do
		cards[i] = if type(id) == "string" and table.find(Wand.Order, id) then id else false
	end
	return cards
end

-- Turns what the store holds into a save, or says why it can't.
function Save.check(stored: unknown): (Data?, Problem?)
	if type(stored) ~= "table" then
		return nil, "damaged"
	end
	local raw = stored :: { [string]: unknown }
	local version = whole(raw.version)
	if version and version > RULES.VERSION then
		return nil, "newer"
	end
	local checkpoint, materials, gold = whole(raw.checkpoint), whole(raw.materials), whole(raw.gold)
	local wandList, bagCards = list(raw.wands), readCards(raw.bag)
	local gear, worn = list(raw.gear), list(raw.worn)
	if
		version ~= RULES.VERSION
		or not checkpoint
		or checkpoint % Config.ROOMS_PER_RUN ~= 0
		or not materials
		or not gold
		or (raw.wands ~= nil and not wandList)
		or not bagCards
		or type(raw.best) ~= "table"
		or not gear
		or not worn
	then
		return nil, "damaged"
	end
	local wands: { WandCards }? = nil
	if wandList then
		local found: { WandCards } = {}
		for i, wand in wandList do
			local cards = if type(wand) == "table" then readCards((wand :: { [string]: unknown }).cards) else nil
			if not cards or #cards == 0 then
				return nil, "damaged"
			end
			found[i] = { cards = cards }
		end
		if #found ~= 2 then -- everyone carries two
			return nil, "damaged"
		end
		wands = found
	end
	local bag: { string } = {}
	for _, id in bagCards do
		if id then
			table.insert(bag, id)
		end
	end
	local best: { [string]: number } = {}
	for key, seconds in raw.best :: { [unknown]: unknown } do
		if type(key) == "string" and type(seconds) == "number" then
			best[key] = seconds
		end
	end
	return {
		version = RULES.VERSION,
		checkpoint = checkpoint,
		materials = materials,
		gold = gold,
		wands = wands,
		bag = bag,
		best = best,
		gear = gear,
		worn = worn,
	},
		nil
end

-- ---------- the store ----------
local function keyOf(userId: number): string
	return "Player_" .. userId
end

local function metaOf(info: KeyInfo?): Meta
	local meta: { [string]: unknown } = if info then info:GetMetadata() else {}
	return {
		lock = if type(meta.lock) == "string" then meta.lock else nil,
		at = if type(meta.at) == "number" then meta.at else nil,
	}
end

-- Roblox deletes a player's data on request by these ids. Studio's test players have negative ones.
local function owners(userId: number): { number }
	return if userId > 0 then { userId } else {}
end

-- Tries until attempt() says it's done, waiting longer each time. The last wait would help nobody, so it's skipped.
local function retry(tries: number, attempt: () -> boolean): boolean
	for try = 1, tries do
		if attempt() then
			return true
		elseif try < tries then
			task.wait(2 ^ (try - 1))
		end
	end
	return false
end

-- Reads a save and locks it to this session. Waits for the store. A new player gets a fresh one.
function Save.load(self: Save, userId: number): (Session?, Data?, Problem?)
	local id = self.newId()
	local data: Data?, problem: Problem? = nil, nil
	retry(if self.alone then 1 else RULES.TRIES, function()
		local found: Data?, why: Problem? = nil, nil
		local ok, err = pcall(function()
			self.store:UpdateAsync(keyOf(userId), function(stored, info)
				found, why = nil, nil -- the store may call this again
				local meta = metaOf(info)
				local age = os.time() - (meta.at or 0)
				if meta.lock and meta.lock ~= id and age < RULES.LOCK_SECONDS and not self.alone then
					why = "busy"
					return nil, nil, nil
				end
				if stored == nil then
					found = Save.fresh()
				else
					found, why = Save.check(stored)
				end
				if not found then
					return nil, nil, nil
				end
				return if stored == nil then found else stored, owners(userId), { lock = id, at = os.time() }
			end)
		end)
		if not ok then
			warn("Loading", userId, "failed:", err)
			found, why = nil, "offline"
		end
		data, problem = found, why
		return data ~= nil or why == "damaged" or why == "newer" -- trying again won't fix those
	end)
	if not data then
		return nil, nil, problem
	end
	local session: Session = { id = id, userId = userId, lost = false, closing = false }
	self.sessions[session] = true
	return session, data, nil
end

local function write(self: Save, session: Session, last: boolean): boolean
	return retry(RULES.TRIES, function()
		if session.lost or (session.closing and not last) then
			return true -- nothing left to do here
		end
		local lost = false
		local ok, err = pcall(function()
			self.store:UpdateAsync(keyOf(session.userId), function(stored, info)
				lost = metaOf(info).lock ~= session.id
				if lost then
					return nil, nil, nil
				end
				local value: unknown = if session.read then session.read() else stored
				return value, owners(session.userId), if last then {} else { lock = session.id, at = os.time() }
			end)
		end)
		if not ok then
			warn("Saving", session.userId, "failed:", err)
			return false
		end
		session.lost = session.lost or lost
		return true
	end) and not session.lost
end

-- Saves now and keeps the save locked. Waits for the store. True when it's stored.
function Save.save(self: Save, session: Session): boolean
	return not session.closing and write(self, session, false)
end

-- The last save, which lets the player's next server in.
function Save.close(self: Save, session: Session)
	if session.closing then
		return
	end
	session.closing = true
	write(self, session, true)
	self.sessions[session] = nil
end

function Save.saveAll(self: Save)
	for session in table.clone(self.sessions) do
		task.spawn(function()
			self:save(session)
		end)
	end
end

-- For a server that shuts down: everyone at once, and wait for the ones already on their way.
function Save.closeAll(self: Save)
	for session in table.clone(self.sessions) do
		task.spawn(function()
			self:close(session)
		end)
	end
	local waited = 0
	while next(self.sessions) and waited < RULES.SHUTDOWN_SECONDS do
		waited += task.wait(0.1)
	end
end

return Save
