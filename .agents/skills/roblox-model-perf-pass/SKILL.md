---
name: "roblox-model-perf-pass"
description: "Use when a Roblox game lags or before shipping a map: find costly 3D models, cut collision, shadows, distant detail, triangles and part count, then benchmark before/after."
---

# Roblox Model Perf Pass

Find the laggy models, fix them in 4 passes,
prove it with numbers. Fixes only count if the
after-benchmark beats the before.

## 0. Set the target + baseline (10 min)

1. Save a copy first: File > Save to File As.
2. Pick a target before touching anything,
   e.g. 2x FPS on a low-end phone, or
   -50% PhysicsParts memory.
3. Pick 1-3 fixed test spots (worst area,
   spawn, busiest fight). Same camera angle
   every run.
4. Record per spot:
   - FPS + frame time (MicroProfiler)
   - F9 Dev Console > Memory: PhysicsParts,
     GraphicsMeshParts, total
   - Render stats: draw calls, triangles
5. Test on a real low-end device too. Studio
   runs client + server, so its memory
   numbers read high.

## 1. Find the offenders (Command Bar, read-only)

```lua
local r = {precise=0, collideDeco=0,
  smallShadow=0, unanchored=0, unions=0}
for _, p in workspace:GetDescendants() do
  if p:IsA("UnionOperation") then
    r.unions += 1 end
  if p:IsA("MeshPart") and
    p.CollisionFidelity ==
    Enum.CollisionFidelity
      .PreciseConvexDecomposition then
    r.precise += 1 end
  if p:IsA("BasePart") then
    if p.CastShadow and
      p.Size.Magnitude < 4 then
      r.smallShadow += 1 end
    if not p.Anchored and
      not p:FindFirstAncestorWhichIsA(
        "Humanoid") then
      r.unanchored += 1 end
  end
end
for k, v in r do print(k, v) end
```

Triangles: scripts can't read a mesh's triangle
count, so check each model in Blender
(Overlays > Statistics) before import, or the
file's source. Flag every model over 10k.

Also: Explorer filter
`CollisionFidelity=PreciseConvexDecomposition`
selects every precise mesh. Visualization
Options > Collision Fidelity shows real
collision shapes.

## 2. Simplify collisions

- Decoration (no gameplay touch): CanCollide,
  CanTouch off. CanQuery off only if no
  raycast, mouse or camera needs it.
- No collision needed: CollisionFidelity =
  Box (lowest memory). Collision shapes stay
  in memory even with CanCollide off.
- Needs collision: Hull or Box. Precise only
  where players visibly touch the shape.
- Big complex objects: invisible box parts as
  the collider, mesh set to no-collide.
- Anchor everything that doesn't move.

## 3. Remove unneeded shadows

CastShadow = false on:
- small props (cups, pebbles, debris)
- parts already in shade or never seen
- foliage at the map edges
- invisible parts that carry a decal/texture
Keep shadows on anything big near the player.

## 4. Lower distant detail

- MeshPart RenderFidelity: Automatic
  (distance LOD) by default; Performance for
  background and repeated props.
- Turn on StreamingEnabled for big maps.
- With streaming on, set far Models'
  LevelOfDetail to StreamingMesh so they show
  a cheap stand-in when not streamed in.

## 4b. Triangle budget

- Keep every model under 10k triangles.
- Over budget: Blender Decimate modifier
  (Collapse, lower Ratio until under 10k),
  check the silhouette still reads, re-import.
- Voxel/blocky models: remove hidden inner
  faces first (merge by distance, delete
  interior), then decimate.

## 5. Combine static parts

Rule: merge parts that never move apart.

- Clusters of anchored parts that never
  change (walls, trim, rubble): merge in
  Blender into 1 MeshPart, re-import.
- Moving models too: parts welded together
  that always move as one (a fish, a boss
  body) can be 1 mesh. Keep separate only
  parts that animate on their own.
- Reuse the same MeshId/texture for repeats;
  identical meshes are cheaper than unique
  ones. Fewer unique textures = less memory.
- Avoid UnionOperations; convert to meshes
  (unions have no Performance fidelity).

## 6. Benchmark after

1. Same spots, same camera, same device.
2. Fill in:

| Spot | Metric | Before | After |
|---|---|---|---|
| | FPS | | |
| | PhysicsParts MB | | |
| | Draw calls | | |

3. Missed the target? Open MicroProfiler on
   the worst frame, find the biggest scope
   (physicsStepped = collision, render =
   shadows/draw calls), go back to that pass.
4. Playtest: nothing walkable became
   fall-through, nothing clickable stopped
   responding.

## Output

- Offender counts from step 1
- What changed per pass (counts)
- Before/after table + target hit or missed

Every number must be measured in this game. If
something wasn't measured, write "not measured".
Report misses too, such as a model that is still
over the 10k budget.

## Source

Justin's task outline; settings checked
against Roblox Creator Docs > Performance
optimization (create.roblox.com/docs).
10k-triangle budget, "merge parts that never
move apart" from
TikTok @oddblockstudios, "3D Model Lag Fix
(tell your claude agent this)".