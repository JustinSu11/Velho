--!nonstrict
-- Spell cards and how a wand reads them.
-- A wand is a row of slots read left to right. Each click casts the next spell;
-- purple "helper" cards change the spell that comes after them.
local Wand = {}

Wand.Cards = {
	Spark = {
		name = "Spark Bolt",
		kind = "shot",
		mana = 5,
		dmg = 10,
		speed = 110,
		gravity = 0,
		carve = 1.0,
		hot = true,
		color = Color3.fromRGB(255, 225, 120),
		text = "Fast bolt. Chips wood and glass, lights oil.",
	},
	Fireball = {
		name = "Fireball",
		kind = "shot",
		mana = 22,
		dmg = 16,
		speed = 60,
		gravity = 25,
		ignite = 2.2,
		carve = 1.2,
		hot = true,
		color = Color3.fromRGB(255, 120, 40),
		text = "Sets things on fire. Water stops it.",
	},
	Water = {
		name = "Water Orb",
		kind = "shot",
		mana = 14,
		dmg = 2,
		speed = 55,
		gravity = 35,
		blob = "WATER",
		radius = 2.4,
		color = Color3.fromRGB(80, 150, 255),
		text = "Splash of water. Puts out fire, washes oil off.",
	},
	Oil = {
		name = "Oil Flask",
		kind = "shot",
		mana = 10,
		dmg = 2,
		speed = 50,
		gravity = 45,
		blob = "OIL",
		radius = 2.4,
		color = Color3.fromRGB(165, 120, 80),
		text = "Splash of oil. Oily things burn twice as hard.",
	},
	Acid = {
		name = "Acid Flask",
		kind = "shot",
		mana = 24,
		dmg = 6,
		speed = 50,
		gravity = 45,
		blob = "ACID",
		radius = 2.0,
		color = Color3.fromRGB(140, 235, 60),
		text = "Melts wood, stone and anyone in it.",
	},
	Blast = {
		name = "Blast",
		kind = "shot",
		mana = 45,
		dmg = 30,
		speed = 45,
		gravity = 30,
		blast = 4,
		color = Color3.fromRGB(255, 80, 80),
		text = "Big explosion. Digs through stone. Stand back!",
	},
	Double = {
		name = "Double",
		kind = "helper",
		mana = 4,
		color = Color3.fromRGB(170, 120, 255),
		text = "Casts the next 2 spells at once.",
	},
	Power = {
		name = "Power",
		kind = "helper",
		mana = 12,
		color = Color3.fromRGB(170, 120, 255),
		text = "Next spell: double damage and a bigger splash.",
	},
	Bounce = {
		name = "Bounce",
		kind = "helper",
		mana = 3,
		color = Color3.fromRGB(170, 120, 255),
		text = "Next spell bounces off walls 3 times.",
	},
	Trigger = {
		name = "Trigger",
		kind = "helper",
		mana = 6,
		color = Color3.fromRGB(170, 120, 255),
		text = "When the next spell lands, it casts the one after it.",
	},
}
Wand.Order = { "Spark", "Fireball", "Water", "Oil", "Acid", "Blast", "Double", "Power", "Bounce", "Trigger" }

-- slots: how many cards fit. cards: ids in order (false = empty slot).
function Wand.new(slots: number, ids: { string })
	local cards = {}
	for i = 1, slots do
		cards[i] = ids[i] or false
	end
	return { cards = cards, pointer = 1 }
end

-- Read one spell starting at slot i. Returns shot (or nil), next slot, mana cost.
local function readSpell(cards, i: number, extra)
	local dmg, bounce, grow, trigger, cost = 1, 0, 0, false, 0
	while i <= #cards do
		local id = cards[i]
		i += 1
		if id then
			local c = Wand.Cards[id]
			cost += c.mana
			if id == "Double" then
				extra.count += 1
			elseif id == "Power" then
				dmg *= 2
				grow += 1
			elseif id == "Bounce" then
				bounce += 3
			elseif id == "Trigger" then
				trigger = true
			else
				local shot = { card = id, dmg = c.dmg * dmg, bounce = bounce, grow = grow, payload = nil :: any }
				if trigger then
					local payload, nextI, more = readSpell(cards, i, { count = 0 })
					shot.payload = payload
					i = nextI
					cost += more
				end
				return shot, i, cost
			end
		end
	end
	return nil, i, cost
end

-- What the next click would do, without doing it.
function Wand.plan(wand)
	local extra = { count = 1 }
	local shots, cost, i = {}, 0, wand.pointer
	while extra.count > 0 do
		extra.count -= 1
		local shot, nextI, mana = readSpell(wand.cards, i, extra)
		i = nextI
		if not shot then
			break
		end
		cost += mana
		table.insert(shots, shot)
	end
	local ended = true
	for k = i, #wand.cards do
		if wand.cards[k] then
			ended = false
		end
	end
	return { shots = shots, cost = cost, next = if ended then 1 else i, ended = ended }
end

local function say(shot): string
	local s = Wand.Cards[shot.card].name
	if shot.grow > 0 then
		s = "powered " .. s
	end
	if shot.bounce > 0 then
		s = "bouncing " .. s
	end
	if shot.payload then
		s ..= " that drops " .. say(shot.payload)
	end
	return s
end

-- Plain-words list of every cast in the wand, shown while editing.
function Wand.describe(wand): { string }
	local out, probe = {}, { cards = wand.cards, pointer = 1 }
	for _ = 1, #wand.cards do
		local p = Wand.plan(probe)
		if #p.shots == 0 then
			break
		end
		local parts = {}
		for _, shot in p.shots do
			table.insert(parts, say(shot))
		end
		table.insert(out, table.concat(parts, " + "))
		if p.ended then
			break
		end
		probe.pointer = p.next
	end
	return out
end

return Wand
