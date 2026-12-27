# Make the climb playable on a phone and with a controller

- **Status:** open
- **Updated:** 2026-12-27 00:28 UTC, by Claude
- **Reply:**

Nobody has tried the game on a phone, and phone speed is its biggest unknown.

1. Play a full climb in Studio's device emulator, on a small phone and a tablet, and then with only a controller.
2. Fix what you can't reach, read or press: casting while moving, hovering, swapping wands, reviving, and every menu.
3. Press P, then run the B stress test, and write down frame rate and worst frame. The emulator uses your PC's speed, so call it that and not a phone result.

While you're there, play the three fixes from PR 18, which only bots have tried. Report bugs in server files as a J request.

Drawing the materials faster is ours, in `Voxels.luau`. The shared place doesn't exist yet, so play your own build of `dev`.

It works when one climb is finished on each of the three without a keyboard or mouse, and the PR has a screenshot of each screen on the small phone.
