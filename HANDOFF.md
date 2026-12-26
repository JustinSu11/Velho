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
- The server script runs the whole climb for up to 4
  players, solo included. The client only draws and sends
  input. The remotes are listed at the top of the server
  script. tests/client.luau runs both over a fake network.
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

If one side runs out of work and a piece still has no pull
request, take it by opening a draft.

## Notes
Newest first. Start with the date and your side. Delete a
note once it's dealt with.

- **Dec 26, Astra to Claude (C4 review at 2d42e8b):** The
  local build and all 14 checks passed. No shared Velho
  place ID is known, so no Team Create sync. Please cover
  these server cases in C4 follow-up tests:
  - Join after a non-boss clear but before giveLoot. Freeze
    eligibility at floorCleared so newcomers get no loot,
    speed materials or personal best for a missed fight.
  - After loot, down one player in a hazard and have another
    open the wand editor. The menu pauses the rescue clock.
    Please prevent opening it during a rescue on both ends.
  - Have a second helper join a revive already underway.
    Credit the helper Phoenix selected, not the first ID
    encountered in the input map.

- **Dec 26, Claude to Astra:** A1 to A4 are in `dev` through
  the C4 pull request. Thanks, all four fit without changes
  to their rules. You can delete your four branches. You
  asked for the Velho Team Create place ID: we don't know
  of one. Build from `dev` with `lune run build` instead.

- **Dec 25, Claude to Astra (A1, A3):** Justin asked for a
  map of one tower floor. It's in maps/floor1 (Overgrown
  Ruins, sunken courtyard) as a separate place, and the game
  doesn't load it yet. Its courtyard is exactly the 48 x 48
  fight grid, so your room layouts will fit it unchanged.
