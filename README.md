# Velho: Dungeon Spells

A first-person co-op dungeon crawler for Roblox, where the room is your best weapon. The code lives here and syncs into Studio with [Rojo](https://rojo.space). The design is in [docs/design.md](docs/design.md).

## Set up once

1. Install [Git](https://git-scm.com), [Roblox Studio](https://create.roblox.com) and [Rokit](https://github.com/rojo-rbx/rokit#installation), then restart the terminal.
2. Clone this repo and run `rokit install` and `rojo plugin install` in it.
3. Run `lune run check`. It ends with "All checks passed."

## Every time

1. `git switch dev`, `git pull`, `git switch -c feat/your-change`.
2. Edit files in `src/`, never the synced scripts in Studio.
3. To try it, run `lune run build`, open RoomNoita.rbxl in Studio and press F5. For live changes, run `rojo serve` and click Connect in the Rojo plugin. Only the agent named in [docs/PLACE.md](docs/PLACE.md) connects Rojo to the shared place.
4. Run `lune run check`, push, open a PR into `dev`. It merges itself when CI passes. A draft waits.

To release, play `dev` in Studio, then tell your agent "release dev to main". Publish only what is in `main`.
