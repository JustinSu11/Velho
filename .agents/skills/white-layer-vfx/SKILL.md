---
name: "white-layer-vfx"
description: "Build tintable game VFX from white flipbook sheets or white 3D meshes that the engine colors, so one build works for every element. Use for reusable hits, slashes, bursts and spells, with layered-vfx."
---

# White Layer VFX

Draw an effect once, in white. The game adds
the color. One set of sheets becomes fire,
lightning, poison, ice, anything.

An image generator gives a flat one-color
sticker that just sits there. This method
draws every frame with code instead.

Use with `layered-vfx`: these 4 layers build
its layers 1-2 (core and body). Layers 3-8
still apply.

**Run it end to end without asking Justin to
pick.** Choose shape and colors yourself from
what the ability does, say what you chose,
deliver. Default engine: Roblox.

The built-in shapes, spells and elements are
test samples that prove the pipeline works. They
are not a menu. Write one line first: what the
ability does, and what shape shows that. If no
sample truly matches it, make a new one.

For the glowing anime aura look, take the style
from `anime-vfx` if it's available, and use this
skill only to build it.

## 1. Spec first (one line each)

- Shape: comes from the ability. `burst` and
  `slash` are built in. For any other, add a
  `<name>_mask(s, t, seed)` function to
  `scripts/wlvfx.py` and register it in
  `SHAPES`.
- Frames: 16 default, one-shot.
- Size on screen, platform (phones first on
  Roblox).
- Tints: this ability's own colors. Add them to
  `ELEMENTS` in both scripts. The ones already
  there are samples.

## 2. Generate (default path)

The saved `scripts/wlvfx.py` has two bugs: the
outline (rim) is hidden under the body, and the
glow can end in a straight line at the cell edge.
So never run it directly. Copy it, patch the copy,
and run and edit only `work/wlvfx.py`. Set `SKILL`
to this skill's folder first:

```
mkdir -p work && cp "$SKILL/scripts/wlvfx.py" work/
python3 - <<'EOF'
p = "work/wlvfx.py"
s = open(p).read()
def swap(a, b):
    global s
    assert s.count(a) == 1, "script changed: " + a
    s = s.replace(a, b)
# body stops where the outline starts
swap("    middle = body * fade\n", "")
swap("    rim = np.clip(body - er.",
     "    middle = er.astype(np.float32) / 255 * fade\n"
     "    er = cv2.erode(er, np.ones((3, 3), np.uint8))\n"
     "    rim = np.clip(body - er.")
# glow fades out before the cell edge
swap("    glow = glow * 0.38 * glow_fade\n",
     "    glow = glow * 0.38 * glow_fade\n"
     "    i = np.arange(s)\n"
     "    e = np.clip(np.minimum(i, s - 1 - i)"
     " / (s * 0.06), 0, 1)\n"
     "    glow = glow * np.minimum.outer(e, e)\n")
open(p, "w").write(s)
EOF
python3 -I work/wlvfx.py --shape burst --out out/
```

New shapes and tints go in `work/wlvfx.py` after
this patch. If it stops with "script changed", look
at `layers_for()` before going on: the script may
already be fixed.

This writes 4 white sheets (`_glow`, `_rim`,
`_middle`, `_core`, 4x4 grid of 256px =
1024px) plus `_preview.gif` and
`_preview.png` with every element on dark and
bright backgrounds. It refuses sheets over
1024px (the Roblox limit).

What each layer is (in the patched script):

1. **Glow**: wide, soft, ~38% alpha. Dies
   last.
2. **Rim**: edge band, crisp. Its color must
   show as an outline around the body.
3. **Middle**: flat body, hard anime edges. It
   stops where the rim starts, never covers it.
4. **Core**: the deepest ~35% of the shape
   only, via a distance transform. Dies first.

Timing: grows fast with ease-out, peaks around
frame 5, breaks into chunks after the halfway
point, then fades.

## 3. Look before delivering

1. Read `_preview.png` yourself.
2. Fail it if: the body reads white in every
   element (core too fat), you can't see an
   outline in the rim color (body covers the
   rim), the glow ends in a straight line,
   elements look alike, the shape clips the
   cell edge, or it pops off instead of fading.
3. Fix the script, rerun, look again.

## 4. Stack in the engine

**Roblox**: `scripts/WhiteLayerVFX.lua` is a
ModuleScript for ReplicatedStorage. One
ParticleEmitter per layer, Grid4x4 OneShot,
LightEmission 1 on glow and core, ZOffset
glow < rim < middle < core, plus a PointLight
timed to the core.

1. Upload the 4 sheets (Creator Hub). This
   needs Justin's Roblox account: hand it to
   him as the one manual step.
2. Paste the 4 ids into `SHEETS`.
3. `VFX.play("burst", "fire", pos)`

**Godot**: one particle system per layer,
animation frames 4x4, modulate = tint,
additive blend on glow and core.

New element = 4 hex colors. No redraw.

## 5. Mesh mode (3D spells)

Use when the effect must hold up from any
camera angle: crystals, tornadoes, mushroom
clouds, pillars. Same idea as the sheets: white
meshes, the engine tints them. Built in:
`crystals`, `tornado`, `explosion`.

Each spell has the same 4 roles, in 3D:
- **Body**: SmoothPlastic, middle tint, black
  toon outline (Roblox Highlight).
- **Core**: smaller Neon copy inside. Dies
  first.
- **Glow**: wide Neon ground ring or dome,
  mostly transparent.
- **Rim**: debris and second ribbons.
Plus a dark twin (explosion smoke turns dark)
and a PointLight timed to the core.

Steps:

1. Choreography lives in
   `scripts/mesh/src/spells.js`: one function
   per spell, `(t seconds, palette) -> list of
   parts` (mesh, size, pos, rot, color,
   transparency, neon, outline). Base meshes are
   built to fit a 1x1x1 box, centered, because
   a Roblox MeshPart scales the mesh's box to
   Size.
2. Render and export:

   ```
   cd scripts/mesh && npm i
   npx esbuild src/main.js --bundle \
     --format=iife --outfile=dist/bundle.js
   node run.mjs out
   ```

   Gives `crystal.glb`, `ribbon.glb`,
   `puff.glb` (48 / 964 / 180 tris) and preview
   frames. Needs Chrome plus Playwright
   (`--use-angle=swiftshader`). Ready-made
   meshes are in `assets/`.
3. Look at the frames (step 3 rules). Known
   traps hit while testing:
   - A spell renders black: triangle winding
     is inside-out. Flip the index order.
   - Thick black stripes: outline hull pushed
     too far. Keep the push per mesh small
     (ribbon 0.006).
   - Too small or too far: frame it so the
     spell fills about 60% of the panel.
4. Roblox: `scripts/WhiteMeshVFX.lua` mirrors
   spells.js slot for slot. It uses a fixed
   part count per frame (hidden = transparency
   1) so pooled parts never swap meshes.
   Import the 3 .glb files with Studio's 3D
   Importer into `ReplicatedStorage.WhiteMeshVFX`
   (white), then
   `VFX.play("explosion", "fire", pos)` from a
   LocalScript.
5. When adding a spell, change spells.js
   first, check the preview, then port the same
   math to Luau line by line.

Limits: at most 31 Highlights on screen, so
about 31 spells at once. Neon is not truly
additive like the preview.

## 6. Batch mode (many spells)

For "make N spells", don't build them one by
one in one thread.

1. Write the spec table first: spell, shape,
   element, duration, which built-in mesh or
   new mesh.
2. If the session has a subagent tool, run one
   worker per spell (8 spells = 8 workers, not
   60). Each worker adds its function to
   spells.js in its own file, renders, and
   checks its own preview.
3. One review pass at the end: run all
   previews together, apply the `layered-vfx`
   checklist, fix the weakest, then port to
   Luau.
4. No subagent tool: same steps, one spell at
   a time.

## 7. Optional: PhotoCraft

A free, open-source Photoshop clone with
`photocraft-cli` and an MCP server (Windows:
`winget install ArtCraft.PhotoCraft`). The
video uses it. Use it only for hand-painted
detail the script can't do; the Python path is
the default because it reruns with no setup.

## 8. Check

1. Run the `layered-vfx` review checklist.
2. Hand over: sheets, preview, Luau module,
   and what was not tested (not run in Studio
   until the ids or meshes are uploaded).

## Gaps

The video showed an exact prompt on screen
that was hidden behind TikTok's login wall.
This method is rebuilt from the voiceover and
tested on burst and slash. Mesh mode was
tested in three.js previews only. The Luau
modules were not run in Studio or
compile-checked here.

## Sources

- @oddblockstudios (TikTok), "How to make VFX
  using claude":
  https://www.tiktok.com/@oddblockstudios/video/7715549336922262798
- Mesh look: @jarvislabsreal (TikTok), 8 anime
  spells for Roblox:
  https://www.tiktok.com/@jarvislabsreal/video/7707781188785622285