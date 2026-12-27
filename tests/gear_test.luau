--!strict
local L = require("./load")
local Gear, Phoenix, Tower = L.mod("Gear"), L.mod("Phoenix"), L.mod("Tower")

-- Choose the percentile and the minimum quality roll. No Roblox RNG needed.
local function rolls(percentile: number)
	return {
		NextInteger = function(_, low: number, high: number)
			return if high == 100 then percentile else low
		end,
	}
end

local rarities = { "Common", "Uncommon", "Rare", "Epic", "Legendary" }
local bands = { { 2, 2, 3, 3, 4 }, { 2, 3, 3, 4, 5 }, { 3, 3, 4, 5, 6 } }
for _, level in { 1, 9, 10, 24, 25, 10000 } do
	local band = bands[if level < 10 then 1 elseif level < 25 then 2 else 3]
	local prior = Gear.stats({})
	for rank, pct in { 1, 61, 86, 96, 100 } do
		local item, wallet = Gear.drop(level, false, rolls(pct))
		assert(wallet.gold == 10 and wallet.materials == 0 and not wallet.eventCard)
		assert(item.level == level and item.rarity == rarities[rank] and item.slots == band[rank])
		local stats = Gear.stats({ item })
		for key, n in stats do
			assert(n > prior[key])
		end
		prior = stats
	end
end
assert(not pcall(Gear.drop, 0, false, rolls(1)))
local boss, purse = Gear.drop(5, true, rolls(1))
assert(boss.rarity == "Uncommon" and purse.materials == 2 and purse.gold == 10)
local starter = Gear.drop(1, false, rolls(1))
local elite, loot = Gear.drop(2, false, rolls(1), true)
assert(loot.eventCard == "On Damage Taken" and elite.cards ~= starter.cards)
assert(not pcall(Gear.stats, { starter, elite }))
assert(Gear.drop(100, false, rolls(1)).stats.health > starter.stats.health)

local hit = "On Damage Taken"
local revive = "On Ally Revived"
local kill = "On Enemy Defeated"
local player = { state = "up", hp = 5, mana = 28 }
local timer = { readyAt = 0 }
starter.cards = { hit, "Water" }
local preview = Gear.plan(starter, hit)
assert(preview.cost == 14 and preview.target == "yourself" and preview.cooldown == 5)
for _, text in { hit, "Water Orb", "yourself", "14 mana", "5s" } do
	assert(string.find(preview.preview, text, 1, true))
end
for _, event in
	{
		{ name = hit, selfInflicted = true },
		{ name = hit, tick = true },
		{ name = hit, fromArmor = true },
		{
			name = kill,
			validTarget = true,
		},
	}
do
	assert(not Gear.activate(starter, player, event, timer, 0))
end
assert(timer.readyAt == 0 and player.mana == 28)
local damage = { name = hit }
assert(Gear.activate(starter, player, damage, timer, 0).fromArmor)
assert(player.mana == 14 and timer.readyAt == 5)
assert(not Gear.activate(starter, player, damage, timer, 4.999))
assert(Gear.activate(starter, player, damage, timer, 5))
assert(not Gear.activate(starter, player, damage, timer, 10))
assert(player.mana == 0 and timer.readyAt == 10)
player.mana, player.hp = 100, 0
assert(not Gear.activate(starter, player, damage, timer, 10))
Phoenix.down(player)
assert(player.state == "down" and not Gear.activate(starter, player, damage, timer, 10))
assert(player.mana == 100 and timer.readyAt == 10)
player = { state = "up", hp = 5, mana = 100 }

for _, row in
	{ {}, { hit }, { hit, "Power" }, { hit, "Power", "Blast" }, { "Water", hit }, { hit, kill }, { hit, "bogus" } }
do
	starter.cards = row
	assert(not Gear.plan(starter, hit))
end
local item = Gear.drop(25, true, rolls(100))
item.cards = { hit, "Power", "Blast" }
local blast = Gear.plan(item, hit)
assert(blast.cost == 57 and blast.shots[1].dmg == 60 and blast.shots[1].grow == 1)
item.cards = { revive, "Water" }
assert(not Gear.activate(item, player, { name = revive }, timer, 10))
assert(Gear.activate(item, player, { name = revive, validTarget = true }, timer, 10).target == "the revived ally")
item.cards = { kill, "Trigger", "Spark", "Blast" }
assert(not Gear.activate(item, player, { name = kill, validTarget = false }, timer, 15))
assert(not Gear.activate(item, player, { name = kill, validTarget = true, fromArmor = true }, timer, 15))
local shot = Gear.activate(item, player, { name = kill, validTarget = true }, timer, 15)
assert(shot.target == "the nearest living enemy" and shot.shots[1].card == "Spark")
assert(shot.shots[1].payload.card == "Blast" and shot.cost == 56 and player.mana == 30)
item.cards = { hit, "Double", "Spark", "Water", "Bounce", "Fireball" }
local multiple = Gear.plan(item, hit)
assert(#multiple.shots == 3 and multiple.shots[3].bounce == 3 and multiple.cost == 48)

local salvage = Gear.salvage(item)
assert(salvage.materials == 1 and salvage.gold == 0 and salvage.eventCard == hit)
assert(#salvage.cards == 5 and salvage.cards ~= item.cards and item.cards[1] == hit)
assert(table.concat(salvage.cards, ",") == "Double,Spark,Water,Bounce,Fireball")
local piece = table.clone(item)
for _, row in { {}, { revive }, { kill, "Spark", "Spark", "Water" } } do
	piece.cards = table.clone(row)
	local payout = assert(Gear.salvage(piece))
	assert(payout.eventCard == row[1] and #payout.cards == math.max(0, #row - 1))
	for i, card in payout.cards do
		assert(card == row[i + 1])
	end
	assert(#row == #piece.cards and table.concat(row, ",") == table.concat(piece.cards, ","))
end
for _, row in
	{
		{ "Water" },
		{ hit, revive },
		{ hit, "bogus" },
		{ hit, false },
		{ [1] = hit, [3] = "Water" },
		{ hit, "Water", extra = "Spark" },
		{ hit, "Water", "Water", "Water", "Water", "Water", "Water" },
	}
do
	piece.cards = row
	assert(Gear.salvage(piece) == nil and piece.cards == row)
end
assert(not pcall(Gear.reroll, item, "slots", rolls(1)))
for _, stat in { "health", "armor", "manaRegen" } do
	local updated, cost = Gear.reroll(item, stat, rolls(1))
	assert(cost.materials == 5 and cost.gold == 20)
	assert(updated.level == item.level and updated.rarity == item.rarity and updated.slots == item.slots)
	assert(table.concat(updated.cards) == table.concat(item.cards))
	for key, n in item.stats do
		assert((updated.stats[key] ~= n) == (key == stat))
	end
end

-- Earnings are independent of rarity. Simulate every timing tier with and
-- without salvaging duplicates. Keep the first piece to actually reroll.
local function firstReroll(seconds: number, recycle: boolean): number
	local tower = Tower.new()
	local gold, materials = 0, 0
	local worn
	for floor = 1, 15 do
		local room = tower:next()
		tower:step(seconds)
		local reward = tower:clear()
		local drop, coins = Gear.drop(floor, room.boss, rolls(1), room.elite)
		gold += coins.gold
		materials += coins.materials + reward.bonus
		if not worn then
			worn = drop
		elseif recycle then
			materials += Gear.salvage(drop).materials
		end
		local _, price = Gear.reroll(worn, "health", rolls(1))
		if materials >= price.materials and gold >= price.gold then
			return floor
		end
	end
	error("No reroll in three climbs")
end
-- At 50 seconds, floors 1-3 grant one each, then floor 4 grants two.
for _, case in { { 30, 2, 3 }, { 50, 3, 4 }, { 180, 5, 15 } } do
	local recycled, kept = firstReroll(case[1], true), firstReroll(case[1], false)
	print(`{case[1]}s per floor, first reroll on floor {recycled} with salvage, {kept} without`)
	assert(recycled == case[2] and kept == case[3])
end
