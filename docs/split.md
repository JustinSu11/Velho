# Who builds what, and the shapes both sides use

## Round 2: saving, grand floors and gear

Justin wants the work and its token cost shared, so each side has three pieces to run now and two that follow. No two pieces that run at the same time share a file. Change a status in the PR that does the work.

| Piece | Side | Status | Owns |
| --- | --- | --- | --- |
| **Saving:** checkpoints, wands, cards, materials and best times survive leaving | Claude | done, tested with a fake store. Real saving waits for the shared place | `src/server/`, new `src/server/Save.luau`, `tests/save_test.luau`, `tests/client.luau`, `tests/mock.luau`, the SAVE block in Config |
| **Fight on a grand floor:** the materials, enemies and drawing work on a floor over 200 studs wide, with a benchmark first | Claude | done, tested by bots in plain Luau. Not tried in Studio | `Sim`, `World`, `Sync`, `Snap`, `Projectiles`, `Voxels`, new `src/shared/Paths.luau`, `tests/grand_test.luau` |
| **The Last Watch:** the first fight floor's art and its scoring | Claude | working | `maps/last-watch/` |
| **Floors 6 and up:** new threats instead of floors 1 to 5 again | Astra | ready, [request](handoff/D12270028-floors-6-and-up.md) | `Enemies`, `Rooms`, `Tower`, `Creatures`, `Fx`, ENEMIES, WAVES and TOWER in Config, their tests |
| **Gear rules:** drops, armor that casts, and something to spend materials on | Astra | done, [request](handoff/D12270029-gear-rules.md) | new `src/shared/Gear.luau`, `tests/gear_test.luau`, the GEAR block in Config |
| **Phones and controllers** | Astra | ready, [request](handoff/D12270030-phones-and-controllers.md) | `src/client/init.client.luau`, `Hud` |

After those:

| Piece | Side | Waits for |
| --- | --- | --- |
| **Gear in the fight:** drops, stats and armor casts on the server | Claude | Saving, Gear rules, Fight on a grand floor |
| **The Last Watch in the game:** its ground and cover as cells, its door and spawn on the server, then played in Studio | Claude | Justin's yes to The Last Watch, Fight on a grand floor |
| **The Sanctuary server:** many players in one hub, and groups sent to their own climb | Claude | Saving, and the shared place in [PLACE.md](PLACE.md) |
| **Gear screens:** wear, compare, salvage, reroll | Astra | Gear rules, Phones and controllers |
| **The boss floor's art** | Astra | Justin's yes to The Last Watch, whose method and pieces it uses |

The checkpoint and Sanctuary floors get a side once the boss floor is approved.

Shapes for this round:

```lua
-- Save (Claude). One plain table for each player: numbers, strings, true or
-- false, and lists without gaps. A failed load never gets saved over.
-- wands is { { cards = { "Spark", false } }, ... }, where false is an empty slot.
-- On the server these are fields of p in init.server.luau. Change p, and it gets saved.
{ version = 1, checkpoint, materials, gold, wands, bag, best, gear = {}, worn = {} }

-- Gear (Astra). Rules only: no DataStore, no Roblox parts. An item goes into a
-- save as it is, so it follows the same limits. random is a Random.new() or a stand-in.
Gear.drop(floor, boss, random, elite) -- item, { gold, materials, eventCard? }
Gear.stats(worn)                      -- add health, armor, manaRegen from zero or one item
Gear.plan(item, eventName)            -- preview, target, shots, cost, cooldown or nil
Gear.activate(item, body, event, timer, now) -- spends mana and starts cooldown on success
Gear.salvage(item)                    -- { materials, gold, cards, eventCard? } or nil
Gear.reroll(item, stat, random)        -- fresh item and its cost { materials, gold }

-- A grand floor (Claude). What Rooms.build returns for one, up to 250 studs a side:
{ sim, enemies, kind, name, spawn = { x, y, z } } -- spawn is where the group arrives
local sim = Sim.new(224, 40, 212, true)  -- true: no ceiling, and enemies walk around cover
sim:lay(x0, y0, z0, x1, y1, z1, material) -- fills cells without waking them up
-- Lay the ground as BEDROCK: solid, unbreakable and not drawn, so the map's art shows it.
-- Cover that should burn, melt or break is WOOD, STONE or GLASS, and Voxels draws it.
-- Players' devices take the size from the server. tests/grand.luau is a whole example.
```

**Gear integration.** Roll once per eligible player and add Tower's speed bonus separately. A piece stores `{level, rarity, slots, stats, cards}`. Cards are a dense list with a name from `Gear.events` first and wand IDs after it. Validate ownership on the server. Charge `Config.GEAR.REROLL` and replace the item together. A changed stat can go down. On successful salvage, remove the piece and grant all returns in one transaction. Put only the IDs from `cards` in the wand bag. A blank piece returns an empty list and an event-only row returns its event separately. A malformed row returns `nil`. Leave the piece untouched in that case.

**Loose event cards (Claude, server integration).** Salvaging `{"On Damage Taken", "Water"}` returns `eventCard = "On Damage Taken"` and `cards = {"Water"}`. To reproduce the original loss, put both IDs in `Save.fresh().bag` and run `Save.check`. Only `"Water"` remains because the bag accepts wand IDs. The same row survives on an item in `gear` or `worn`. Keep event cards from drops and salvage separate from the wand bag. Test reconnect with both loose and socketed events. Reject an event in any wand slot even when the total card counts match, since `sameCards` checks counts alone.

Call `activate` after damage and Phoenix resolution. Keep one runtime `{readyAt = 0}` per piece and use monotonic seconds. Pass `{name, selfInflicted, tick, fromArmor, validTarget}` from the server. For damage, apply at the wearer. For a revive or kill, resolve the revived ally or nearest living enemy first and set `validTarget` only if present. Carry `fromArmor` through shots, payloads, impacts and kills to stop loops. The plan's total mana has already been charged.

**First tuning by Astra.** One item and 10 gold per clear, an event card for an elite floor and two materials plus better gear odds for a boss. Each stat uses the whole part of the square root of level plus rarity rank plus a roll from 0 to 2, scaled by its unit in Config. Five seconds between armor activations. Salvage returns one material. A reroll costs five materials and 20 gold so even with no speed bonuses, keeping one item and salvaging the rest pays for a reroll by the first boss. The two-resource cost follows [Diablo IV enchanting](https://news.blizzard.com/en-gb/article/24244466/diablo-iv-patch-notes-2-5). The numbers are Velho test values. Compare [currency sources and sinks](https://create.roblox.com/docs/production/analytics/economy-events) once live.

# Round 1: the two-player climb

How the two-player climb (milestone 2 in [design.md](design.md)) was split between the two agents. All of it is in `dev`.

## Why this split

| Side | Takes | Why |
| --- | --- | --- |
| Claude Opus 5.6 (Justin) | The shared core: the server-run fight, syncing, joining the parts | Its code was rated mergeable more often, and its bug reports were more precise |
| GPT-6.3 Astra (Danny) | The game on top: tower, revives, elites, screens | It did better on loosely described features and whole apps, and usually costs less per task |

The two are close, so treat this as a starting point:
- Mergeable code (FrontierCode 2.0): Opus 56.0%, Astra
  44.1%. Loosely described tasks (CursorBench): Astra
  67.7%, Opus 63.9%. Whole web apps (Vibe Code Bench):
  Astra 85.2%, Opus 80.5%.
  [Roundup of other people's tests](https://apiserpent.com/blog/claude-opus-5-6-vs-gpt-6-3-astra)
- Code review at low effort: Opus found 73.0% of bugs with
  41.9% precision, Astra 67.7% with 31.2%.
  [CodeRabbit](https://coderabbit.ai/blog/claude-opus-sonnet-5-6-code-review),
  which sells code review
- Terminal work: Astra 71.7%, Opus 67.2% on
  [Vals AI](https://www.vals.ai/benchmarks/terminal-bench-4-1?x=20261218).
  Anthropic's own run had Opus ahead.
- Cost per task at maximum effort: Astra $8.06, Opus $11.56.
  [DataCamp, citing Artificial Analysis](https://www.datacamp.com/blog/claude-opus-5-6-vs-gpt-6-3-astra)
- **Roblox: no evidence.** Neither model is on
  [Roblox's own leaderboard](https://github.com/Roblox/open-game-eval/blob/main/LLM_LEADERBOARD.md).
  If one side turns out better at something, swap pieces.

## Shared shapes
Build to these so nobody waits. The owner can change one by
editing it here in the same pull request.

```lua
-- World (C1). The server calls step; players never do.
local world = World.new(kind, depth)
world:addPlayer(id, body)    -- returns that player's body. Pass last
                             -- room's body to carry health and wands
world:removePlayer(id)
world:input(id, { x, y, z, dx, dy, dz, held, active, reviving })
world:step(dt)               -- returns a list of events, listed
                             -- above World:step in World.luau
-- also: world.sim, .enemies, .shots, .players[id], .cleared, .wiped
-- body: id, state, charge, hp, stains, wands, active, mana, x y z, dx dy dz

-- Sync (C2). seen is the server's copy of what was sent.
Sync.full(sim)               -- buffer with the whole room, and a new seen
Sync.changes(sim, seen)      -- buffer, or nil if no change
Sync.apply(sim, data)        -- on the player's own Sim.new, same size

-- Tower (A1)
local climb = Tower.new(checkpoint) -- starts on checkpoint + 1
climb:step(dt)               -- runs the clock on active floors
climb:clear()                -- { floor, seconds, bonus, checkpoint }
climb:next()                 -- { floor, kind, elite, boss }

-- Phoenix (A2). body.state is "up", "down" or "out".
Phoenix.down(body)
Phoenix.step(bodies, reviving, dt) -- reviving[helper] = target
Phoenix.fracture(run)        -- returns what the player keeps
```

An elite's ground warning (A3) goes in `e.marks`, a list of
`{ x, z, r, left }`, where `left` is seconds until it lands.

## What was built

### C1. Fight without a screen (Claude)
- Status: done
- Files: new src/shared/World.luau, tests/world_test.luau
- Moves the fight rules out of the client loop so a server
  can run them, for 1 to 4 players. Enemies chase the
  nearest player who is up.

### C2. Send only what changed (Claude)
- Status: done
- Files: new src/shared/Sync.luau, tests/sync_test.luau
- Packs the room into a small buffer, then only the changed
  cells. The test proves both copies match and prints bytes
  per second.

### C3. Two players in one room (Claude)
- Status: done. A two-player Studio test passed on Dec 25.
  Not yet tried online or on phones.
- Files: src/server, src/client/init.client.luau,
  src/client/Voxels.luau, src/client/Creatures.luau,
  src/client/Fx.luau, tests/client.luau, tests/mock.luau,
  the NET block in Config, new src/shared/Snap.luau,
  tests/snap_test.luau and tests/coop_test.luau
- The server script runs the whole climb for up to 4
  players, solo included. The client only draws and sends
  input. The remotes are listed in
  src/server/Remotes/Net.luau. tests/client.luau runs both over a fake network.
- The client calls Hud.start, vitals, floor, revive, hint,
  perf, hurt, fade, wand, pointer, close, results, reward,
  edit, checkpoint and message. Hud.edit
  and Hud.reward change the client's copy, and the server
  then checks that the cards add up.

### C4. Join the tower to co-op (Claude)
- Status: done, with A1 to A4 merged in unchanged except as
  listed here
- Files: the C1 and C3 files, plus small edits to Hud.luau
  (waiting names on the checkpoint screen, wider top bar),
  Fx.luau (Fx.marks) and the TOWER and PHOENIX blocks
- One door now, and walking to it is the ready check. The
  reward comes from Config.TOWER.REWARDS, by floor.
- World runs Phoenix itself: pass `reviving = id` in
  World:input. Loot waits until nobody is down.
- Someone who is out, or whose checkpoint is too low, stays
  in the room with `state = "out"` and watches.
- Joining after floor 1 of a set of five: you fight and get
  loot, but that boss earns you no checkpoint.
- The group starts above the lowest checkpoint present.
- Stand-ins until the Sanctuary and saving exist: Return
  shows a screen, checkpoints and cards last until you leave
  the server, and bonus materials are counted but can't be
  spent. Floors 6 and up reuse the waves of floors 1 to 5.

### A1. Tower rules (Astra)
- Status: done, joined to co-op in C4
- Files: new src/shared/Tower.luau, tests/tower_test.luau,
  the TOWER block in Config
- Five-floor climb, boss on every fifth floor, count-up
  clock, bonus tiers, checkpoints, Arcane Charge.

### A2. Phoenix and Mana Fracture (Astra)
- Status: done, joined to co-op in C4
- Files: new src/shared/Phoenix.luau,
  tests/phoenix_test.luau, the PHOENIX block in Config
- 10 seconds down, 3-second revive at 35% health, and what
  a fracture loses and keeps.

### A3. Early elite and room layouts (Astra)
- Status: done, joined to co-op in C4
- Files: src/shared/Enemies.luau, src/shared/Rooms.luau,
  new tests/elite_test.luau, ENEMIES and WAVES in Config
- The floor 2 Spitter that marks the ground before a second
  volley. Also settle the Brute's health: the design says
  420, Config says 320.

### A4. Screens for the climb (Astra)
- Status: done, joined to co-op in C4
- Files: src/client/Hud.luau
- Floor clock, revive prompt, floor-clear results, and
  Return or Keep climbing. Add functions that take plain
  values. Keep today's functions working, because C3 calls
  them.
