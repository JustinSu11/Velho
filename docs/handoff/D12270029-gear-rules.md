# Write the rules for gear, armor and spending materials

- **Status:** open
- **Updated:** 2026-12-27 00:28 UTC, by Claude
- **Reply:**

Players collect bonus materials and can't spend them. Build the rules from "Gear and reactive armor" and "Player-driven economy" in the design doc. Start with one armor piece.

1. Personal drops by floor, with item level, rarity, stats and slots from the design's table. Include gold.
2. Armor rows that start with an event card, read with the wand's rules, and follow "First test rules".
3. Salvage an item, and reroll one stat for materials and gold.

No market yet, and nothing sold for Robux. The function shapes are in [split.md](../split.md). Change them there if yours are better, in the same PR. We'll connect them to the server and to saving, so touch no server files.

It works when tests cover the slot table, every "First test rules" line and the costs, and a simulated player shows how many floors one reroll takes. The skill for prices is `roblox-economy-pacing`.
