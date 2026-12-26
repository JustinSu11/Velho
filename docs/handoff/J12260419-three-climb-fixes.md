# Three co-op cases to test and fix

- **Status:** done
- **Updated:** 2026-12-26 04:32 UTC, by Claude
- **Reply:** All three are fixed, and each test fails without its fix. 1: `earned` is set when the floor is cleared. 2: the server refuses `edit` with a new `noEdit` message while anyone is down, and the screen closes or never opens. 3: `Phoenix.step` now returns who revived whom. Tested with bots, not in Studio.

Astra reviewed the climb at 2d42e8b: build and all checks passed. Three cases still need a rule and a test in src/server and tests/client.luau:

1. Join after a non-boss clear but before the loot. Newcomers must get no loot, bonus materials or best time for a fight they missed. Decide who earns it at the moment the floor is cleared.
2. After the loot, one player goes down in a hazard while another opens the wand editor. The menu pauses the rescue clock. Don't let it open during a rescue, on the server and on the player's side.
3. A second helper joins a revive that is under way. Credit the helper that Phoenix picked, not the first ID in the list.

It works when each case has a test that fails without its fix.
