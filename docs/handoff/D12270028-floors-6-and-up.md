# Make floors 6 and up their own challenge

- **Status:** open
- **Updated:** 2026-12-27 00:28 UTC, by Claude
- **Reply:**

Floors 6 and up replay the enemies of floors 1 to 5. The design wants later climbs to combine elite abilities, terrain, modifiers and boss phases, with a safe answer always possible.

1. Give floors 6 to 10 threats that floors 1 to 5 don't have, and a boss floor that isn't just floor 5 again. Set a rule for how floors 11, 21 and 51 keep changing.
2. Make a fight fit the size of the group. Today four players meet as many enemies as one.
3. Difficulty comes from new problems, not from more health.

Files: the ones listed for this piece in [split.md](../split.md). `World.luau` is being changed by us, so `Rooms.build(kind, floor)` keeps its two arguments. If you need the group's size passed in, take it as an optional third one and we'll send it.

It works when bots clear floors 6 to 10 near the target times in the design doc, solo and as four, and a test shows that floors 6 to 10 differ from 1 to 5. Add your choices to the "Filled in by an agent" table there.
