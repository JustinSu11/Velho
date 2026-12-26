---
name: "map-generation-workflow"
description: "Build a game map or level (Roblox or other) in stages: concept, greybox + checks, hero sample, style system, full build, QA. Use for any new map or level, especially AI-built."
---

# Map generation workflow

Never one-shot a map. Go in order:
concept -> greybox -> hero sample ->
extract system -> full build -> QA pass.
Each stage locks decisions before the next,
more expensive one.

## Step 1: Concept
Write 3-5 lines: what the map is (purpose,
zones, how players use it) and the style
it's built in (era, mood, materials,
reference images). Every later step is
judged against this.

## Step 2: Greybox + four checks
Build every zone, wall, piece of cover and
route as untextured grey boxes at final
size. No detail, no color. Then check:
1. **Silhouette:** from player height and
   from above, each zone and landmark has
   its own recognizable outline.
2. **Sizing:** everything makes sense next
   to the player character or vehicle:
   doors, cover height, ramps, gaps.
3. **Spacing:** no large empty areas. Mark
   any stretch with nothing to use or look
   at and fill or shrink it.
4. **Travel time:** time the trip from each
   zone to its neighbors at normal move
   speed. Write the seconds down and fix
   trips too long or short for the game's
   pace.

Fix the greybox and re-run until all four
pass. Greybox changes are cheap; finished
art changes are not.

## Step 3: Hero sample
Build ONE small piece of the real map to
final quality (e.g. one corner of the main
zone). It sets the look for the zone or the
whole map.
- If AI builds it: use the highest-reasoning
  model available for this step only.
- Judge it against the concept. Redo until
  it's right; it's cheap at this size.

## Step 4: Extract the system
Write down how the hero sample is made so
every other piece matches it:
- Textures/materials used (names, colors)
- Structure: part sizes, trim, how pieces
  join, detail density, lighting
- Reusable pieces to copy instead of remake
Save it as a short style sheet next to the
project; feed it to the AI for every zone.

## Step 5: Full build
Replace boxes with real pieces, zone by
zone, using the style sheet. Keep each piece
inside its box's footprint so the Step 2
checks still hold. A cheaper model is fine
here; the system does the heavy lifting.

## Step 6: QA pass
Walk the whole map and fix:
1. Flickering (overlapping faces /
   z-fighting)
2. Misalignment (gaps, crooked or floating
   parts)
3. Spacing (re-run the Step 2 spacing check)
4. Collision errors (walk into walls, stairs,
   props; nothing blocks or lets you fall
   through by mistake)
5. Small polish details
For Roblox, run roblox-model-perf-pass after
this if the map lags.

## Output
- Concept lines + style sheet
- Greybox table: zone, silhouette ok, sizing
  ok, empty areas found, travel seconds to
  each neighbor
- QA list: issue, location, fixed y/n

## Source
Pipeline (concept, greybox, hero sample,
extract system, full build, QA) from
@luxite7 (TikTok), "Building a GOOD Roblox
map". Greybox checks from an earlier
source.