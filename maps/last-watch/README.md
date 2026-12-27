# The Last Watch

A fight floor for the Corrupted Forest, "Timber towers" layout. Not in the game yet.

Six stone wardens, each 74 to 84 studs tall, were carved to hold the fires that kept the blight out. Four fires
have gone out. The two beside the last ranger tower still burn, and under that tower is the way on.
The floor is one open area of 224 x 212 studs. Warm light marks the way on, blue light the gate home.
The wardens are scenery. They never move.

- `layout.py`: the greybox in numbers. `python3 layout.py` prints routes, slopes, sight lines and empty spots.
- `solid.py`: simple shapes with slanted edges. `build.py`: every piece, where it stands, and the export to `out/`.
- `wear.py`: the second pass over plain surfaces: rock layers, cracks, chips, hanging moss, bark grooves.
- `sculpt.py`: melts rough blocks into one carved stone or trunk, then chips, cracks and mosses it.
- `rocks.py`: the shapes of cliffs, boulders and giants. `bake.py`: gives each its own color and bump picture, kept in `baked/`.
- `paint.py`: our own textures, painted in code. They repeat without a seam and take their color from the models.
- `studio.luau`: builds `out/` in an empty Studio place. First run `python3 serve.py out`. Nothing is uploaded.
- `views.json`: the camera spots for screenshots. `look.py`: a quick check picture in Blender.

Needs numpy, scipy, pillow, scikit-image, fast-simplification and xatlas. Without the last three it uses the finished stones in `carved/` and `baked/`. Enemies are never models in the map, only points in `EnemySpawns`.
The rules it follows: https://claude.ai/artifact/9NtS2Ep4CqApwqsWRpE7ZT
