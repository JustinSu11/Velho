--!strict
-- Plain save data and server-side rules. Only the server rolls and awards loot.
local rules = require(script.Parent.Config).GEAR
local Wand = require(script.Parent.Wand)
local Gear = {}

type Stats = { health: number, armor: number, manaRegen: number }
export type Item = {
	level: number,
	rarity: string,
	slots: number,
	stats: Stats,
	cards: { string },
}
type Stat = "health" | "armor" | "manaRegen"
type Event = {
	name: string,
	fromArmor: boolean?,
	selfInflicted: boolean?,
	tick: boolean?,
	validTarget: boolean?,
}
type Wearer = { hp: number, state: string, mana: number }
type Timer = { readyAt: number }

local events: { string } = { "On Damage Taken", "On Ally Revived", "On Enemy Defeated" }
local targets: { [string]: string } = {
	[events[1]] = "yourself",
	[events[2]] = "the revived ally",
	[events[3]] = "the nearest living enemy",
}
Gear.events = table.freeze(events)

local function slots(level: number, rank: number): number
	local count = 0
	for _, band in rules.BANDS do
		if level >= band.level then
			count = band.slots[rank]
		end
	end
	return count
end

local function base(level: number, rank: number): number
	return math.floor(math.sqrt(level)) + rank
end

-- One roll per eligible climber. Tower adds its own speed bonus separately.
function Gear.drop(floor: number, boss: boolean, random: Random, elite: boolean?)
	assert(floor >= 1 and floor % 1 == 0, "expected a combat floor")
	local odds = if boss then rules.BOSS else rules.REGULAR
	local roll = random:NextInteger(1, 100)
	local rank = 1
	while roll > odds[rank] do
		rank += 1
	end
	local function stat(unit: number): number
		return unit * (base(floor, rank) + random:NextInteger(0, rules.ROLL - 1))
	end
	local item: Item = {
		level = floor,
		rarity = rules.RARITIES[rank],
		slots = slots(floor, rank),
		stats = {
			health = stat(rules.UNITS.health),
			armor = stat(rules.UNITS.armor),
			manaRegen = stat(rules.UNITS.manaRegen),
		},
		cards = {},
	}
	return item,
		{
			gold = rules.GOLD,
			materials = if boss then rules.BOSS_MATERIALS else 0,
			eventCard = if elite then events[random:NextInteger(1, #events)] else nil,
		}
end

function Gear.stats(worn: { Item }): Stats
	assert(#worn <= 1, "only one wearable armor piece")
	return if worn[1] then table.clone(worn[1].stats) else { health = 0, armor = 0, manaRegen = 0 }
end

-- A partial row can be salvaged before it can cast. Reject malformed rows
-- as a whole so neither a gap nor an unknown ID can silently destroy cards.
local function wandCards(item: Item): { string }?
	local rank = table.find(rules.RARITIES, item.rarity)
	if not rank or item.slots ~= slots(item.level, rank) or type(item.cards) ~= "table" then
		return nil
	end
	local count = 0
	for i in item.cards do
		if type(i) ~= "number" or i % 1 ~= 0 or i < 1 or i > item.slots then
			return nil
		end
		count += 1
	end
	if count > 0 and not table.find(events, item.cards[1]) then
		return nil
	end
	local cards: { string } = {}
	for i = 2, count do
		local card = item.cards[i]
		if not table.find(Wand.Order, card) then
			return nil
		end
		cards[#cards + 1] = card
	end
	return cards
end

type Salvage = { materials: number, gold: number, cards: { string }, eventCard: string? }
function Gear.salvage(item: Item): Salvage?
	local cards = wandCards(item)
	if not cards then
		return nil
	end
	return { materials = rules.SALVAGE_MATERIALS, gold = 0, cards = cards, eventCard = item.cards[1] }
end

function Gear.reroll(item: Item, stat: Stat, random: Random)
	local rank = assert(table.find(rules.RARITIES, item.rarity), "unknown rarity")
	local copy = table.clone(item)
	copy.stats = table.clone(item.stats)
	copy.cards = table.clone(item.cards)
	-- Choose among the other rolls so a purchase always changes the value.
	local function changed(old: number, unit: number): number
		local roll = base(item.level, rank) + random:NextInteger(0, rules.ROLL - 2)
		if roll * unit >= old then
			roll += 1
		end
		return unit * roll
	end
	if stat == "health" then
		copy.stats.health = changed(item.stats.health, rules.UNITS.health)
	elseif stat == "armor" then
		copy.stats.armor = changed(item.stats.armor, rules.UNITS.armor)
	elseif stat == "manaRegen" then
		copy.stats.manaRegen = changed(item.stats.manaRegen, rules.UNITS.manaRegen)
	else
		error("unknown stat")
	end
	return copy, table.clone(rules.REROLL)
end

-- Preview all successive wand clicks as one reaction. Never rotate the saved row.
type Shot = { card: string, dmg: number, bounce: number, grow: number, payload: Shot? }
type Plan = {
	event: string,
	target: string,
	cost: number,
	shots: { Shot },
	cooldown: number,
	preview: string,
	fromArmor: boolean,
}
function Gear.plan(item: Item, event: string): Plan?
	local cards = wandCards(item)
	local target = targets[event]
	if not cards or not target or item.cards[1] ~= event then
		return nil
	end
	local wand = Wand.new(#cards, cards)
	local shots: { Shot } = {}
	local cost = 0
	while true do
		local step = Wand.plan(wand)
		if #step.shots == 0 then
			return nil
		end
		for _, shot in step.shots do
			table.insert(shots, shot)
		end
		cost += step.cost
		if step.ended then
			break
		end
		wand.pointer = step.next
	end
	wand.pointer = 1
	local effect = table.concat(Wand.describe(wand), ", then ")
	return {
		event = event,
		target = target,
		cost = cost,
		shots = shots,
		cooldown = rules.COOLDOWN,
		preview = `{event} · {effect} on {target} · {cost} mana · {rules.COOLDOWN}s cooldown`,
		fromArmor = true,
	}
end

-- Call after damage and Phoenix resolution. The server resolves non-self targets
-- and carries fromArmor through impacts, payloads and kills. Timers stay off saves.
function Gear.activate(item: Item, wearer: Wearer, event: Event, timer: Timer, now: number): Plan?
	if wearer.hp <= 0 or wearer.state ~= "up" or event.fromArmor or now < timer.readyAt then
		return nil
	end
	if event.name == "On Damage Taken" then
		if event.selfInflicted or event.tick then
			return nil
		end
	elseif not event.validTarget then
		return nil
	end
	local plan = Gear.plan(item, event.name)
	if not plan or wearer.mana < plan.cost then
		return nil
	end
	wearer.mana -= plan.cost
	timer.readyAt = now + plan.cooldown
	return plan
end

return Gear
