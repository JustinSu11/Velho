---
name: "detail-pass-part-modeling"
description: "Build a game 3D part in code (three.js or headless Blender) and add detail in ordered passes until it reads heavy and mechanical, not smooth. Use for mech or hard-surface parts."
---

# Detail-pass part modeling

Goal: a hard-surface part that looks like a piece of a real war machine, built from code so every round is repeatable. One pass adds one kind of detail. Render and look after each pass.

Use with `design-spec-modeling` when there are reference images. This skill covers the build and the detail.

## 1. Start from a brief, not a vibe

Get these numbers before writing geometry:

- Size block (wide, high, deep), mount point, which way is front
- Joint positions, if it bends
- Triangle limit for the game version, mesh limit, paint channels
- What a player must recognize it as
- What it does, and which of its features show that
- Its style in one line, from the game's design doc or references

Draw the size block as a wireframe box in every render. Print the bounding box and compare it to the block.

## 2. Build with shape helpers, never bare primitives

Write a few helpers and build everything from them:

- `plate(outline, depth)`: a 2D polygon extruded, with chamfers. Most armor and frames.
- `turned(profile)`: a lathed profile with steps, grooves and chamfered ends. Joints, pins, wheels, nozzles.
- `hose(points, radius)`: a tube along a curve, with clamp rings.
- `seg(a, b)`: returns a point at t along a line, pushed sideways by an offset. Use it to place plates along a limb instead of typing coordinates.

Build a limb in a flat side profile (x, y), extrude across depth, then rotate the whole group once.

Paint channels: Primary, Secondary, Trim, Hardware, Glow, small Detail.

- **Engine allows textures (default):** one
  palette texture, one material, one mesh.
  See section 5b.
- **Engine paints by channel, no textures:**
  one material per channel, merged to one
  mesh per material at the end.

## 3. Two detail levels from one source

One flag: high detail or game-ready. Every small-detail helper returns early when the flag is off. The two versions can then never drift apart.

Do not rely on one blind decimate. In testing, a track made of many small links was ruined going from 114,000 to 3,900 triangles, while two legs survived the same cut. Parts made of many small pieces need the simple version built on purpose.

## 4. The passes, in this order

1. **Outline.** The main shape, the joints and the features this part needs for its job. Sharper ends and more joints read as more threatening, so use them only if the brief wants that. Two different parts must not share an outline.
2. **Layers.** Every armor plate: thick slab, flat chamfers, raised trim band on the edge, a smaller second plate bolted on top, bites out of the long edges. Put this inside `plate()` so every plate gets it for free.
3. **Machinery.** In the gaps between plates, add only what explains how this part works. Something that pushes needs a piston, something hot needs fins, something fed needs a hose. Don't add all of them to every part.
4. **Small detail.** Choose 2-3 kinds that suit the style (such as rivets, panel cuts, vents or markings) and leave the rest out. Keep it in groups with calm surface between.
5. **Wear.** Scratches, chipped paint, grime, pitting. With a palette texture, put grime and edge darkening in gradient strips (5b). If the game paints parts by channel and allows no textures, wear must be geometry: chips, dents, patch plates.
6. **Paint.** Map every part to its palette cell (5b). Do it last so new detail is never left unpainted.

## 5. What makes it look wrong

- **Rounded bevels and big clean surfaces** read as a cheap toy robot. Use flat chamfers.
- **Bright clean glow rings on joints** read as toy. Use bolted, ribbed hubs. Glow only where something burns or senses.
- **Anything passing through a moving part.** A wide belt cut through the track body. Fix the layout (two belts, spine between, body above), not the camera angle.
- **Detail everywhere** turns to noise. Leave calm areas.

There is no default style. Read it from the game's own design doc and approved models each time (Mecha Protocol: `docs/DESIGN.md` and `AGENTS.md`). From other games take the feel only, never shapes, symbols or markings.

## 5b. Palette texture (one tiny texture)

Color the whole part from one small PNG
without generating a texture image.

1. Make the palette in code: a grid of cells,
   one row per paint channel. Flat cells for
   solid color, gradient strips for grime,
   heat, and edge wear. 256px is plenty.
2. Name parts by role while building, so each
   part knows its cell. No guessing later.
3. Squash each part's UVs into its cell. For
   a gradient strip, stretch UVs along the
   strip in the direction of the gradient
   (dark at the bottom, light at the top).
4. Image Texture interpolation = Closest, and
   keep each cell's UVs 1px inside its edge
   so colors don't bleed.
5. Recolor = edit the PNG. UVs never change.
   Export the .glb plus the palette PNG; it
   works in any engine.

The Palette Grid add-on ($25) does this by
hand in Blender's UV editor. The technique is
free; do it with `bpy` or in three.js.

## 6. Check loop after every pass

1. Render front, back, both sides, 3/4 and top headless and look at the images yourself. Fix anything that only looks right from one angle.
2. Read the numbers: triangles, mesh count, bounding box against the block.
3. Check that nothing clips or floats.
4. Fix, then show the person one sheet and say what changed. Ask which part looks weakest and go deep on that one.

## 7. Tools

- **three.js**: fastest to iterate. Render with headless Chrome (puppeteer, swiftshader). Export with GLTFExporter.
- **Headless Blender**: edit the `.blend` directly with a `bpy` script that opens it, changes it and saves it. Never use Blender MCP, even if that server is connected. `pip install bpy` works in a cloud container, no GPU or window. With Blender installed, run `blender --background part.blend --python build.py`. Copy an existing `.blend` before changing it. Use it for bevel modifiers, boolean cut-outs, decimate and native .glb export. Render the .glb in the three.js viewer, since Blender's own viewport render needs a display.
- **Design canvas** for review: bundle three.js and the builders into one script with esbuild, upload it as an asset, mount it on a canvas element in an artboard. Add Tweaks for detail level and paint colors. A canvas can save .zip but not .glb, so zip the .glb for the download button.

## 8. Hand over

- High-detail and game-ready .glb, with triangle counts for both
- One sheet per pass, or before and after
- The palette PNG, if used, with its cell map
- What was not tested (for example, not imported into the engine)

## Sources

- Palette texturing: @savedpixel (TikTok),
  https://www.tiktok.com/@savedpixel/video/[REDACTED-PAN]
  and Palette Grid docs on Superhive Market.