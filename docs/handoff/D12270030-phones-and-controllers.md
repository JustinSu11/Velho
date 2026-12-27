# Make the climb playable on a phone and with a controller

- **Status:** blocked
- **Updated:** 2026-12-27 00:52 UTC, by Astra
- **Reply:** Fixed Cast and Use overlapping Jump and added controller focus and prompts. Local Studio landscape preview on 9a61639, before final hint refresh. Virtual touch cleared floors 1 and 2 on iPhone 7 and iPad 6, reached floor 3 on tablet. Attempts ended in acid or enemy deaths. [Small phone captures](../qa/controls/) include combat, retry, clear, choice, editor and door. P then B on baseline 9ffbaf2 showed 59–60 fps and 19 ms worst sampled frame on PC. Still need the checkpoint and full climbs. Studio sent ButtonA as keyboard input so controller play remains unverified. The three PR 18 cases need multiple clients. Lune regressions pass.

Nobody has tried the game on a phone, and phone speed is its biggest unknown.

1. Play a full climb in Studio's device emulator, on a small phone and a tablet, and then with only a controller.
2. Fix what you can't reach, read or press: casting while moving, hovering, swapping wands, reviving, and every menu.
3. Press P, then run the B stress test, and write down frame rate and worst frame. The emulator uses your PC's speed, so call it that and not a phone result.

While you're there, play the three fixes from PR 18, which only bots have tried. Report bugs in server files as a J request.

Drawing the materials faster is ours, in `Voxels.luau`. The shared place doesn't exist yet, so play your own build of `dev`.

It works when one climb is finished on each of the three without a keyboard or mouse, and the PR has a screenshot of each screen on the small phone.
