--!nonstrict
-- Every number worth tuning lives here.
return {
	ROOM_X = 48,
	ROOM_Y = 18,
	ROOM_Z = 48, -- inside size, in studs (1 cell = 1 stud)
	ROOMS_PER_RUN = 5,
	SIM_HZ = 20, -- material updates per second
	CHUNKS_PER_FRAME = 24, -- how many 8x8x8 chunks may redraw each frame

	PLAYER_HP = 100,
	WALK_SPEED = 18,
	HOVER_SPEED = 19,
	HOVER_SECONDS = 1.6,
	HOVER_REFILL = 1.0,
	MANA = 100,
	MANA_REGEN = 34,
	CAST_DELAY = 0.17,
	RELOAD = 0.45,
	SCREEN_SHAKE = true,

	ENEMIES = {
		Grunt = {
			hp = 40,
			speed = 10,
			r = 1,
			h = 4,
			melee = 10,
			reach = 3.2,
			windup = 0.35,
			cooldown = 1.0,
			color = Color3.fromRGB(150, 70, 70),
		},
		Spitter = {
			hp = 32,
			speed = 7,
			r = 1,
			h = 4,
			shoot = 2.6,
			keep = 16,
			windup = 0.45,
			color = Color3.fromRGB(90, 140, 70),
			secondWindup = 0.7,
			flight = 0.75,
			markRadius = 1.2,
		},
		Brute = {
			hp = 420,
			speed = 8,
			r = 2,
			h = 7,
			melee = 24,
			reach = 5,
			windup = 0.6,
			cooldown = 1.6,
			smash = true,
			color = Color3.fromRGB(110, 70, 140),
		},
	},
	WAVES = { -- which enemies each room holds
		{ Grunt = 3 },
		{ Grunt = 4, EliteSpitter = 1 },
		{ Grunt = 5, Spitter = 2 },
		{ Grunt = 5, Spitter = 2, EliteSpitter = 1 },
		{ Brute = 1, Grunt = 3, Spitter = 2 },
	},

	-- One block per part being built, so two agents never edit the same lines.
	NET = { -- co-op
		SNAPS_HZ = 20, -- where everyone is, sent this many times a second
		CELLS_HZ = 10, -- changed cells, sent this many times a second
		INPUT_HZ = 30, -- where each player aims, sent this many times a second
		LOAD_SECONDS = 5, -- the longest a room waits for a slow device
		DOOR_SECONDS = 30, -- the longest one player at the door waits for the others
	},

	TOWER = {
		ELITE_FLOORS = { [2] = true, [4] = true },
		-- Active seconds for +2 and +1 materials, by floor within each climb.
		BONUS_SECONDS = { { 45, 65 }, { 45, 60 }, { 45, 60 }, { 60, 90 }, { 90, 150 } },
		CHARGE_PER_CLEAR = 20,
		MAX_CHARGE = 100,
		MAX_CAST_SPEED_BONUS = 0.25,
		REWARDS = { "Spell", "Slot", "Spell", "Heal", "Spell" }, -- what everyone gets, by floor within each climb
		MAX_SLOTS = 8, -- a wand this long gets a spell instead of another slot
	},

	PHOENIX = {
		DOWN_SECONDS = 10,
		REVIVE_SECONDS = 3,
		REVIVE_REACH = 7, -- how close the helper has to stay, in studs
		REVIVE_HEALTH = 0.35, -- fraction of maximum health
		CHARGE_LOSS = 10, -- points spent by the revived player
	},

	SAVE = { -- what survives leaving the game
		VERSION = 1, -- only a person changes the save format
		STORE = "Players", -- Studio uses its own, so a test never touches real progress
		AUTOSAVE_SECONDS = 60,
		LOCK_SECONDS = 180, -- after a crash, this long until another server may open the save. Longer than two autosaves
		TRIES = 5, -- waits of 1, 2, 4 and 8 seconds in between
		CHECKPOINT_SECONDS = 5, -- the longest the checkpoint screen waits for its save
		SHUTDOWN_SECONDS = 25, -- Roblox stops a closing server after 30
	},

	GEAR = {
		-- Cumulative chances out of 100. A slow clear has the same odds.
		RARITIES = { "Common", "Uncommon", "Rare", "Epic", "Legendary" },
		REGULAR = { 60, 85, 95, 99, 100 },
		BOSS = { 0, 50, 80, 95, 100 },
		BANDS = {
			{ level = 1, slots = { 2, 2, 3, 3, 4 } },
			{ level = 10, slots = { 2, 3, 3, 4, 5 } },
			{ level = 25, slots = { 3, 3, 4, 5, 6 } },
		},
		-- Add a quality roll to each base stat, then apply its unit size.
		ROLL = 3,
		UNITS = { health = 2, armor = 1, manaRegen = 0.5 },
		COOLDOWN = 5,
		GOLD = 10,
		BOSS_MATERIALS = 2,
		SALVAGE_MATERIALS = 1,
		REROLL = { materials = 5, gold = 20 },
	},
}
