# Floor 1: Overgrown Ruins, sunken courtyard

One floor of the tower, seen from inside. Theme 1, layout B
in docs/design.md. There is nothing outside the arches.

- **Place:** a whole small world on one floor of a Babel-like
  brick tower. Its builders left, and roots and vines moved in.
- **Focal piece:** the Great Stair, one ramp winding three
  times round a core up to the next floor.
- **Main view:** from the arrival steps in the south.
- **Stays empty:** the paths and the courtyard. The courtyard
  floor is exactly the fight grid (x 1-49, y 1, z 1-49).

## The walk
Arrival steps, Firstgate (town), bridge, courtyard fight,
Great Stair. Side paths go to the Fallen King (west) and the
Hanging Garden (east).

## References
- Round tower, tiers of arches, winding ramp, brick behind
  pale stone: [Bruegel, The Tower of Babel](https://en.wikipedia.org/wiki/The_Tower_of_Babel_(Bruegel))
- Blue glazed brick, gold trim, stepped teeth, twin gate
  towers: [Ishtar Gate](https://en.wikipedia.org/wiki/Ishtar_Gate)
- A town, plains, water and ruins on one floor, with the way
  up at the far end and the next floor visible overhead:
  [Echoes of Aincrad](https://www.bandainamcoent.com/games/echoes-of-aincrad/locations)
  and its [starting town](https://swordartonline.fandom.com/wiki/Town_of_Beginnings).
  Structure only. Names and designs here are our own.

## Change it
The map is code. Don't move things by hand in Studio.

1. `pip install bpy` once.
2. Edit `kit.py` (the pieces), `build.py` (where they go) or
   `palette.json` (colors and Roblox materials).
3. `python maps/floor1/build.py all` draws pictures into
   `out/` and writes `layout.json`. Use `look` for quick
   close-ups and `--tiers` for full-size pictures.
4. `lune run maps/floor1/place` builds Floor1.rbxl. Each CI
   run on GitHub also has it as the "Floor1" download.

`claykit.py` is the shared placing and checking helper.
Everything is blocks and cylinders, so nothing is uploaded
to Roblox and the pictures match the place.
