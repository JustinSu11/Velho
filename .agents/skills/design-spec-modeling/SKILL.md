---
name: "design-spec-modeling"
description: "Turn a 3D asset idea into reference images, a precise written spec, then a one-prompt Blender build (Design Spec Method). Use for Roblox or other game 3D models."
---

# Design Spec Method

Goal: one-shot a good 3D model by giving the modeler numbers, not vibes.

This runs for every model, including quick concepts and side-by-side comparisons, and always together with `detail-pass-part-modeling`: this skill makes the pictures and the spec, and that one builds and details from them.

## Step 1: Generate references
Make 3 images of ONE asset:
- Hero image (finished look, 3/4 view)
- Turnaround (front, side, back)
- Exploded diagram (every part pulled apart and labeled)

No image generator? Block the asset out in code with each piece in a named group, then render the hero, the turnaround and the exploded diagram from that blockout (method in `detail-pass-part-modeling`, section 7). Say that the pictures came from a blockout.

## Step 2: Turn the pictures into a spec
Give the images to a vision model with this prompt:

> Here are reference images of ONE [thing] for my [game] (hero, turnaround, exploded diagram). Write a build spec a 3D modeler can follow, in markdown:
> 1. Overview: one paragraph.
> 2. Proportions: length, height, width; each part as a % of total length.
> 3. Parts: back to front, with shape, size, how it attaches, and exact counts.
> 4. Colours: hex code for every material and every glow.
> 5. Glow parts: what lights up and how bright.
> 6. Moving parts: what pivots, slides or animates.
> 7. Conflicts: where the images disagree; trust the hero.
> Plain, precise, no fluff.

Check the spec: every number present, nothing guessed.

## Step 3: Build from the spec
Hand the spec to the modeling agent in one prompt. It edits the `.blend` file directly with a Python (`bpy`) script and never uses Blender MCP, even if that server is connected:

1. Write one build script that opens the `.blend` (or starts an empty one), makes the changes and saves the `.blend`.
2. Run it without a window: `blender --background model.blend --python build.py`. No Blender installed: `pip install bpy`, then run the script with Python, opening with `bpy.ops.wm.open_mainfile` and saving with `bpy.ops.wm.save_as_mainfile`.
3. Before changing an existing `.blend`, copy it. Don't save over a file that is open in a Blender window.
4. Keep the script next to the `.blend`, so every round is repeatable.

Add project limits:
- Size in studs and pivot location
- Triangle budget
- Separate meshes per material or paint channel
- Export format and transforms (e.g. .glb, scale 1)

## Step 4: Verify
Render front, side, 3/4 and wireframe from the saved `.blend`, with a script and not through Blender MCP. Compare to the hero image and the spec. Send back only targeted fixes, max 3 per round.

Hand over one spec sheet per model: labeled exploded diagram on top, turnaround below, spec beside it.