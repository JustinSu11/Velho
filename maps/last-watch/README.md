# The Last Watch

A fight floor for the Corrupted Forest, "Timber towers" layout. Not in the game yet.

Rangers raised four watchtowers round an old stone well to burn the blight back. Three are down and
the lamps have gone out one by one. Only the last tower still has its fire, and under it is the way on.

- `layout.py`: the greybox in numbers. `python3 layout.py` prints routes, slopes, sight lines and empty spots.
- `solid.py`: simple shapes with slanted edges. `build.py`: every piece, where it stands, and the export to `out/`.
- `studio.luau`: builds `out/` in an empty Studio place. First run `python3 serve.py out`. Nothing is uploaded.
- `views.json`: the camera spots for screenshots. `look.py`: a quick check picture in Blender.

Needs numpy and scipy. Enemies are never models in the map, only points in `EnemySpawns`.
The rules it follows: https://claude.ai/artifact/9NtS2Ep4CqApwqsWRpE7ZT
