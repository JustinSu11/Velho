---
name: "kitbash-clay-pass"
description: "Build a lush, painterly, smooth stylized 3D map in code (sculpted shapes, leaf-card trees, painted textures, haze), clay first, then color. Headless bpy, with Roblox export. Use to dress a map, zone, graybox or diorama."
---

# Kitbash + clay pass, painterly style

Target look: a painted fantasy world, like a modern
anime adventure game. Never low-poly blocks.
Everything is a Python script that edits the
`.blend`. No Blender window, no Blender MCP.

**The style below is fixed. The theme is not:** read
theme, landmarks and colors from the project.

- Rules and routes of a whole map: run
  `map-generation-workflow` first, then use this for
  its hero sample and full build.
- One single model: `design-spec-modeling`.

## The style, as rules

| | Do | Never |
|---|---|---|
| Shape | soft carved edges, bends, tapers, lean | bare cubes, straight long edges |
| Trees | twisting trunk, forked limbs, flat clouds of leaf cards | cubes or balls for leaves |
| Palms | arched fronds with cut leaflets | plank fronds |
| Rock | big planes, rounded edges, moss on top | gray boxes |
| Surface | brush-stroke texture, darker blue at the base, light edges | one flat color per face |
| Shade | saturated blue or purple | brown, gray or black |
| Depth | 4+ layers, each paler and bluer | same contrast near and far |
| Ground | terraces, cliffs, water at several levels | one flat plane |
| Light | sunlit focal area, cloud shadow around it | even light everywhere |
| Sky | saturated, big painted clouds | plain gradient, a closed roof |

## Setup

1. Copy all of `scripts/` next to the build script.
2. Read `scripts/example_build.py`. It shows every
   call in order. Copy the calls, not the theme.
3. Run `blender --background --python build.py`, or
   `pip install bpy` and `python build.py`.
4. 1 unit = 1 stud, Z is up.

| File | Holds |
|---|---|
| `claykit.py` | graybox, placing, clay, checks, save |
| `forms.py` | sculpted shapes, trees, rocks, water, mist |
| `looks.py` | painted materials, sky, haze, grading |
| `tex.py` | brush-stroke textures |
| `bake.py` | export with baked textures |

## 1. Brief (5 lines, from the project's docs)

Place and its story. ONE focal piece. The main view.
What must stay walkable. 3+ real reference images,
with the 5 main colors and big shapes written down.

## 2. Graybox (skip if it is only a background)

Gameplay first, in plain boxes at final size:

```python
gray("route_a", 0, 0, 60, 14, .5, walk=True)
gray("cover_1", 6, -14, 7, 5, 4)
# or read one made elsewhere (.blend or .glb):
load_gray("graybox.glb", walk=["floor", "route"])
```

- `walk=True`: scattered art keeps off it.
- Test routes, cover, jumps and travel time NOW (the
  four checks in `map-generation-workflow`).
- Box sizes are locked after this step.

## 3. Look

```python
VIEW = dict(eye=(x, y, z), look=(x, y, z), lens=26)
K.AIR.update(sun=(46, -30), spots=[(x, y, 60)],
  near="#4C9BE0", far="#A6D6F2", start=70, d=320)
sky = K.materials(dict(wall=[4 tones], leaf=[3]))
K.sky_light(sky, turn=20, fill="#4F78F0")
```

- `PALETTE` in `looks.py` lists every name. Change
  only what the theme needs.
- Tones go shade, body, light, highlight. Shade leans
  blue or purple. Highlight leans warm.
- `spots`: sunlit circles. Put one on the focal piece.
- `turn` rotates the clouds into the view.
- Light from the front-side of the focal piece.

## 4. Kit (12-25 pieces)

- Rock: `stone`, `peak`. Plants: `tree`, `palm`,
  `bush`, `tuft`, `flowers`, `vines`, `pad`.
- Buildings: `cutout` (walls with arches), `turned`
  (towers, columns), `chunk`, `block`, `sweep`, then
  ALWAYS through `sculpt(parts, voxel, soften,
  wobble, size, tris)`.
- Break things: missing bays, chipped tops, lean.
  2-4 versions of anything repeated.
- Names are materials: wall, trim, accent, metal,
  rock, bark, leaf, lamp, dark...
- Own models: `load("x.glb", "name", height)`.
- Big pieces under 9,000 triangles where possible.
  Export cuts bigger ones down to that.

## 5. Place in clay, big to small

1. `land()` with terraces, then `lake()`.
2. `swap("box", "piece")` for each graybox. The piece
   is scaled to fit inside it (5% slack).
3. Big: landmarks, trees, far peaks. Then `ledges()`
   to put rocks on every steep slope.
4. Mid, small, focal. Reserve the view line and focal
   spot with `KEEP` BEFORE placing anything.
5. Dress heavily: 40+ bushes, 500+ grass tufts, vines
   on ruins, stones at every shoreline.
6. `clay()`, then `shot()`. Look at it: is the focal
   piece the first thing you see at 160 px wide? Are
   there 4 depth layers? Any large empty area?

`print(check(), gray_check())` must show:

| Key | Pass |
|---|---|
| `camera_blocked` | 0 |
| `floating` | empty, or looked at and fine |
| `focal.visible` | .6 or more |
| `most_repeated` | under 40% in tiers 2 and 3 |
| `no_art`, `in_route` | empty |

Fix clay problems in clay. Color will not hide them.

## 6. Air, then color

- `sheet("mist", ...)` between depth layers,
  `sheet("ray", ...)` for 2-4 light shafts, `fall()`
  for waterfalls. Place falls so the lip sits on rock.
- `clay(False)`, `shot()`, `K.grade(path)`,
  `K.style_check(path)`.

`style_check` gate, measured on 6 stills of the
reference video:

| | Reference | Needed |
|---|---|---|
| `shadow_blue` | 23 to 33 | 8+ |
| `flat` (share of plain color) | .14 to .24 | .27 or less |
| `darkest` | 20 to 36 | 42 or less |
| `brightest` | 88 to 98 | 85+ |

A warm or night theme can miss `shadow_blue`. The rest
always applies. Passing is not enough: put the render
beside the references and name the 3 biggest
differences. Fix them. Repeat at least twice. Then
render a second angle.

## 7. Later changes

- By code: edit the build script, rerun.
- Moved by hand in Blender: never rerun the build, it
  wipes that work. Use `edit("scene.blend")`, change,
  `save()`. Copy the file first.

## 8. Export to Roblox

`bake.export("out")` paints each piece into ONE
texture, so the style survives outside Blender. It
writes a `.glb` per piece, ground tiles, `layout.json`
and 6 sky images.

1. Import every `.glb`, Scale Unit = Studs. Put them in
   `ServerStorage.Kit`, named after the file.
2. Paste `layout.json` into a StringValue
   `ServerStorage.Layout` (max 200,000 characters,
   split it if bigger).
3. Command Bar:

```lua
local S = game:GetService("ServerStorage")
local rows = game:GetService("HttpService")
  :JSONDecode(S.Layout.Value)
local out = Instance.new("Folder")
out.Name = "Scene"
for _, r in rows do
  local m = S.Kit[r.piece]:Clone()
  if m:IsA("BasePart") then
    local g = Instance.new("Model")
    m.Parent = g
    m = g
  end
  m:ScaleTo(m:GetScale() * r.scale)
  local box = m:GetBoundingBox()
  m:PivotTo(CFrame.new(table.unpack(r.cframe))
    * box:ToObjectSpace(m:GetPivot()))
  for _, p in m:GetDescendants() do
    if p:IsA("BasePart") then
      p.Anchored = true
      if r.tier == 4 then
        p.CanCollide = false
        p.CastShadow = false
      end
    end
  end
  m.Name = r.piece
  m.Parent = out
end
out.Parent = workspace

-- half of the look is here: starting values
local L = game:GetService("Lighting")
L.OutdoorAmbient = Color3.fromRGB(96, 128, 214)
L.Ambient = Color3.fromRGB(70, 92, 160)
L.ColorShift_Top = Color3.fromRGB(255, 236, 200)
L.Brightness = 3
L.ClockTime = 10
local function fx(class, props)
  local e = Instance.new(class)
  for k, v in props do e[k] = v end
  e.Parent = L
end
fx("Atmosphere", {Density = .32, Offset = .1,
  Color = Color3.fromRGB(166, 214, 242),
  Decay = Color3.fromRGB(76, 155, 224), Haze = 1.6})
fx("BloomEffect", {Intensity = .5, Size = 30,
  Threshold = 1.1})
fx("ColorCorrectionEffect",
  {Saturation = .15, Contrast = .1})
fx("SunRaysEffect", {Intensity = .08, Spread = .6})
```

4. Set leaf MeshParts to DoubleSided. Upload the 6 sky
   images to a Sky object.
5. Rebuild in Studio: water (Terrain water or a flat
   part), waterfalls and mist (Beams, ParticleEmitters).
   They are not exported.
6. Run `roblox-model-perf-pass`. Leaf cards are the
   first thing to thin out on phones.

## Gotchas (all hit while building this)

- A tree in front of the camera turns the shot black.
  Add the camera and view line to `KEEP`.
- Leaf cards need normals from the whole leaf cloud,
  or each card shades on its own and looks broken.
  `pad` does this. Do the same for new plants.
- Haze starting too close washes the scene out. Raise
  `start` and `d`.
- Sun behind the focal piece makes it a dull shape.
- White horizon plus bloom kills the clouds.

## Hand over

`.blend`, build script, `scripts/`, one sheet
(graybox, clay, color, second angle), the numbers,
and what was not tested.

## Status

Tested on two themes in Blender 5.3 (a ruined arena
and an autumn portal) and once in 4.5 LTS. The arena
was rebuilt from its exported files alone and kept its
painted look. NOT run inside Roblox Studio yet: import,
script, lighting values and sky faces.

## Source

Look and clay-first order: TanTan (@mjnatan_, TikTok),
"Building a Elysium Temple in Roblox".
Leaf-card normals: Trung Duy Nguyen, "Anime Foliage
Pipeline", trungduyng.substack.com; and Roblox
DevForum "Trying to make Stylized trees correctly".
Blue sky light for painterly scenes: 80.lv, "How to
Build a Stylized and Painterly Scene Inspired by
Impressionist Art".
