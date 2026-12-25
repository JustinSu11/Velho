# Velho: Dungeon Spells

The place file still uses the old working title,
RoomNoita.

First-person Noita-style game on Roblox. You clear a
sealed dungeon room by room, and each room's fire, oil,
water and acid are your best weapon.

Design doc (source of truth):
https://claude.ai/artifact/XaMT6wGfJvA5PbMoBurH4x
A copy from Dec 24, 2026 is in docs/design.md.

## Where things are
- Local folder: D:\Roblox Games\Velho
- RoomNoita.rbxl: the Studio place. Built from src/ on your
  computer, not stored in git.
- src/shared: rules (Sim, Wand, Rooms, Enemies, Status,
  Projectiles, Combat, Config)
- src/client: game loop (init), Voxels, Hud, Fx, Creatures
- src/server: ground and spawn point only
- tests: logic checks and a bot that plays the game

## Rules for changes
1. Fire, oil, water and acid treat players and enemies
   the same.
2. Tuning numbers go in src/shared/Config.luau.
3. Rules in src/shared use plain numbers, not Roblox
   parts, so they can be tested outside Studio.
4. Only bump cell detail below 1 stud with a benchmark.
   Half-stud cells took 13.4 ms in an early test.
5. src/ is the source of truth. Change code there, then
   rebuild or sync. Don't edit scripts only in Studio.

## Commands (run in the project folder)
- `rokit install`: get the tools once
- `rojo serve`: live-sync src/ into Studio
- `lune run build`: build RoomNoita.rbxl. Do this after
  every pull or branch switch.
- `lune run check`: every check CI runs (about 20 seconds)
- `cd tests; lune run logic.luau`: rule checks
- `cd tests; lune run client.luau 1280 720 10`: bot runs

## Branches
- `dev` is the default branch, where all work comes
  together. It should always pass CI.
- `main` holds production-ready versions only. It gets
  changes only from `dev`, and it's the only branch that
  can be published.
- Each change gets its own short-lived branch from the
  newest `dev`:
  - `feature/<name>`: something new, like feature/co-op
  - `fix/<name>`: a bug, like fix/menu-mouse
  - `chore/<name>`: docs, tools, cleanup
  - `claude/<name>`: made by Claude, named automatically
- Change: open a pull request into `dev`. Once CI passes,
  **squash and merge**, then delete the branch.
- Release: when Justin says `dev` is ready, open a pull
  request from `dev` into `main`. Once CI passes, use
  **create a merge commit**. Squashing here would make the
  next release conflict. Never delete `dev`.
- Never push straight to `dev` or `main`. GitHub may not be
  enforcing this, so check your branch before you push.
- If your branch conflicts, merge `dev` into it. Don't
  force-push shared branches.
- .github/branch-ruleset.json is a GitHub rule that can
  enforce this. It does nothing until it's imported.

## CI and publishing
- .github/workflows/ci.yml runs `lune run check` on every
  pull request and every push to `dev` or `main`.
- To publish to Roblox: GitHub > Actions > CI > Run
  workflow, on main. This replaces the live place with
  what's in src/, including anything built only in Studio.
- The API key lives in the GitHub environment `roblox`.
  Never put it in a file or a chat. The repo is public.

Rebuilding overwrites RoomNoita.rbxl, including anything
built by hand in Studio.

## Status
- Build 1 is a solo, block-art version of the full loop:
  5 rooms, 10 cards, 7 materials, 3 enemy types, 2 wands.
- Next: 5-person playtest and a phone frame-rate test.
- Not built: co-op, saving, unlocks, final art and sound.

## Open decisions (Justin's)
Theme, art style, what dying costs, what unlocks
between runs.
