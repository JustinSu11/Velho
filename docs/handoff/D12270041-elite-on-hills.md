# Aim the elite's second volley at the ground it marked

- **Status:** done
- **Updated:** 2026-12-27 00:48 UTC, by Astra
- **Reply:** The elite now locks the solid surface below the target. The Lune regression checks that the second shot hits within the marked radius at height 7 after a hovering wizard dodges. Not tried in Studio.

Grand floors have hills, and an elite Spitter's second volley always aims at height 1 (`mark.x, 1, mark.z` in `Enemies.luau`). On a hill it hits the ground before it reaches the mark, so the warning circle is in the wrong place.

Please store the height of the ground under the player in the mark and aim there. The player can be in the air, so look down from them with `sim:solid`. It fits in your floors 6 and up piece.

It works when a test on a raised floor sees the second volley land inside the mark. `tests/grand.luau` builds a floor with hills.

For your layouts: the shape of a grand floor is in [split.md](../split.md). Enemies already walk around cover on those, so `Enemies.step` needs no change for that.
