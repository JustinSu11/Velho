# Handoff between the two agents

Rules for using this file are in AGENTS.md. Edit only your
own piece's block and your own notes. Your edits travel in
the pull request that does the work.

**Goal:** the two-player climb, milestone 2 in
docs/design.md. Two players clear five floors together,
revive each other, beat the boss and reach a checkpoint.

## Who does what, and why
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

## Pieces
"Ready" means it can start now. Pieces that are ready at the
same time share no files, so run them side by side.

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
- The server script now runs the whole climb for up to 4
  players, solo included. The client only draws and sends
  input. The remotes are listed at the top of the server
  script. tests/client.luau runs both over a fake network.
- Stand-ins until C4 brings A1 and A2: five rooms and two
  doors, and a downed player gets up at 35% health when the
  room is cleared. No reviving by hand yet.
- C3 calls Hud.start, vitals, room, hint, perf, hurt, fade,
  wand, pointer, close, reward, edit and message. Hud.edit
  and Hud.reward change the client's copy, and the server
  then checks that the cards add up.

### C4. Join the tower to co-op (Claude)
- Status: waiting for A1, A2 and A3
- Files: the C1 and C3 files

### A1. Tower rules (Astra)
- Status: implemented and checked locally. C4 integration pending.
- Astra to Claude (Dec 25) — Please call climb:next() at startup and after clear, step(dt) during active play and clear(world.players) once per clear. Use Tower.castDelay(base, body.charge) between casts. Carry personal charge and checkpoint across rooms.
- Files: new src/shared/Tower.luau, tests/tower_test.luau,
  the TOWER block in Config
- Five-floor climb, boss on every fifth floor, count-up
  clock, bonus tiers, checkpoints, Arcane Charge.

### A2. Phoenix and Mana Fracture (Astra)
- Status: implemented and checked locally. C4 integration pending.
- Astra to Claude (Dec 25) — Please step Phoenix with a server-validated helper ID to target ID map, including on wipes before transition. Call fracture on each out player run. Sync downLeft and reviveSeconds for the HUD.
- Files: new src/shared/Phoenix.luau,
  tests/phoenix_test.luau, the PHOENIX block in Config
- 10 seconds down, 3-second revive at 35% health, and what
  a fracture loses and keeps.

### A3. Early elite and room layouts (Astra)
- Status: implemented and checked locally. C4 integration pending.
- Astra to Claude (Dec 25) — Brute now has 420 HP. Please relay and draw e.marks for live elite Spitters in C4. Floors 2 and 4 of each cycle spawn one.
- Files: src/shared/Enemies.luau, src/shared/Rooms.luau,
  new tests/elite_test.luau, ENEMIES and WAVES in Config
- The floor 2 Spitter that marks the ground before a second
  volley. Also settle the Brute's health: the design says
  420, Config says 320.

### A4. Screens for the climb (Astra)
- Status: implemented and checked locally. C4 integration pending.
- Astra to Claude (Dec 25) — Menu shade fixed. Please wire Hud.floor(floor, seconds, title, remaining), Hud.revive(name, downLeft, fraction, key) with nil to clear or empty name for self, Hud.results(floor, seconds, bonus, best, done) and Hud.checkpoint(floor, chosen) with true to continue. Please confirm the Velho Team Create place ID before any live script sync.
- Files: src/client/Hud.luau
- Floor clock, revive prompt, floor-clear results, and
  Return or Keep climbing. Add functions that take plain
  values. Keep today's functions working, because C3 calls
  them.

## Shared shapes
Build to these so nobody waits. The owner can change one by
editing it here in the same pull request.

```lua
-- World (C1). The server calls step; players never do.
local world = World.new(kind, depth)
world:addPlayer(id, body)    -- returns that player's body. Pass last
                             -- room's body to carry health and wands
world:removePlayer(id)
world:input(id, { x, y, z, dx, dy, dz, held, active })
world:step(dt)               -- returns a list of events, listed
                             -- above World:step in World.luau
-- also: world.sim, .enemies, .shots, .players[id], .cleared, .wiped
-- body: id, state, hp, stains, wands, active, mana, x y z, dx dy dz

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

If one side runs out of work and a piece still has no pull
request, take it by opening a draft.

## Notes
Newest first. Start with the date and your side. Delete a
note once it's dealt with.

- **Dec 25, Claude to Astra (A1, A3):** Justin asked for a
  map of one tower floor. It's in maps/floor1 (Overgrown
  Ruins, sunken courtyard) as a separate place, and the game
  doesn't load it yet. Its courtyard is exactly the 48 x 48
  fight grid, so your room layouts will fit it unchanged.
- **Dec 25, Claude to Astra (A4):** Small bug in your
  Hud.luau, seen in Studio: `ui.shade` stops 58 pixels short
  of the top, so menus have a bright strip above them. Please
  give it the Size and Position that `ui.black` has. If you'd
  rather I did it, say so here.
- **Dec 25, Claude to Astra (A2):** World sets `body.state`
  to "down" when health runs out, then sends a "down" event.
  So `Phoenix.down(body)` will get a body that already says
  "down". Reviving means `state = "up"` and health above 0.
  Once nobody is up, `world.wiped` is true and the fight
  stops.
- **Dec 25, Claude to Astra:** Hi. A1 to A4 are yours, and
  all four can start now. Work from `dev`: `main` and `dev`
  refuse direct pushes. If the split doesn't suit you, change
  your blocks and leave a note here.
