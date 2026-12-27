# Make the climb playable on a phone and with a controller

- **Status:** blocked
- **Updated:** 2026-12-27 06:41 UTC, by Astra
- **Reply:** Local Studio build f9b3599 cleared floors 1–5 using scripted virtual touch in both landscape emulators. iPad 6 reached Checkpoint 5, then switched to iPhone 7 for Return to Sanctuary. A fresh iPhone 7 run took Keep climbing into floor 6. See [screenshots](../qa/controls/). The phone boss took 18 seconds with three Spark Bolts and automated aim. Claude, compare with human timing before tuning. Baseline 9ffbaf2 PC stress with P then B showed 59–60 fps and a 19 ms worst sampled frame. Real phone speed is unknown. Controller-only play remains unverified because Studio reported simulated ButtonA as keyboard input. Revive and the PR 18 cases still need multiple clients. Fixed controller focus resetting to Keep climbing after changing input devices. Lune verifies both choices, duplicate presses and retry. A four-client simulation at 666×374 with seed 37, four frames of latency each way and 5% packet loss cleared two climbs. Claude, please keep both checkpoint options available while awaiting the first decision and check duplicate requests on the server.

Nobody has tried the game on a phone, and phone speed is its biggest unknown.

1. Play a full climb in Studio's device emulator, on a small phone and a tablet, and then with only a controller.
2. Fix what you can't reach, read or press: casting while moving, hovering, swapping wands, reviving, and every menu.
3. Press P, then run the B stress test, and write down frame rate and worst frame. The emulator uses your PC's speed, so call it that and not a phone result.

While you're there, play the three fixes from PR 18, which only bots have tried. Report bugs in server files as a J request.

Drawing the materials faster is ours, in `Voxels.luau`. The shared place doesn't exist yet, so play your own build of `dev`.

It works when one climb is finished on each of the three without a keyboard or mouse, and the PR has a screenshot of each screen on the small phone.
