# Four floor types

One original design per floor type, made from what real
Sword Art Online stills of that type have in common.
Concept pictures only: nothing here is in the game yet.

| Type | Biome | Feel |
|---|---|---|
| Sanctuary | giant tree stump town | round, bright, full of people |
| Fight | Crystal Caverns | one idea to the limit, you are tiny |
| Boss | Alchemist's Laboratory | bare ring of flames in the dark |
| Checkpoint | Floating Citadel | sudden calm, one gate |

Every floor is ONE area. No paths to other areas: the way in
and the way on sit right at its edge.

Blue light always means a gate, so you are safe. Fight
and boss floors never use it. Warm
orange light means the way on.

Sources and full notes per type:
https://claude.ai/artifact/9NtS2Ep4CqApwqsWRpE7ZT

## Build

    pip install bpy
    python build.py sanctuary|fight|boss|checkpoint clay|color|final

`detail.py` holds the close-up layer: worn edges, cracks,
rivets, cut stones, glass, wizards and crystals.
Pictures and the .blend land in `out/` (not in git).

## Checked and not checked

- The walk across the fight floor has no step above
  0.2 studs (checked in Blender, creatures ignored).
- Not checked: Roblox import, frame rate, phones, fights.
