---
name: "anime-vfx"
description: "Make game VFX in one exact style: glowing anime cel-shaded effects around a character, on a dark scene. Works for any theme. Use when asked for anime VFX, anime auras or this style."
---

# Anime VFX

This skill sets the STYLE. The user's request sets
the THEME. Never pick a theme from this file, and
never carry one over from an earlier effect.

The style: big, glowing, cel-shaded anime effects
around a character on a dark scene. If a result could
pass as realistic, soft or painterly, it's wrong.

## Step 1. Fill in the brief

Write this out before making anything. Every answer
must come from the ability itself.

```
Ability: what it does, in one sentence
Theme: the element or idea behind it
Hero: one object or creature that shows the theme
Main color / Accent color:
Particle shape: a small piece of the hero
Ground dressing: what the theme leaves on the ground
Extra: one more detail, or "none"
```

Theme missing from the request? Take it from the
game's design doc or the character. Still unclear?
Ask one question.

## Step 2. Apply the style rules (always the same)

1. **Hard shading.** 2-3 flat color steps with crisp
   edges. No smooth gradients on solid shapes.
2. **Colored outlines.** Thin, in a darker shade of
   the object's own color, never pure black. Also
   draw the main lines inside the shape.
3. **3 color families:** main, near-white highlight,
   accent. The main color's shadow step doesn't
   count as a fourth.
4. **Dark scene.** Navy, about `#10172D`, with a faint
   tint of the main color on the ground.
5. **Glow on accents only.** Ribbons, rings, edges
   and sparkles glow. Big solid shapes stay flat so
   the shading still reads.
6. **Drawn particles.** Each has a clear shape with a
   crisp edge. Never round blobs or soft dots.
7. **One huge hero,** 2-3x the character's height,
   readable as a black silhouette.
8. **The character stays visible.** Keep the face and
   body clear of the brightest parts.

## Step 3. Make the colors from the main color

HSV rules measured from the reference video:

| Step | Hue | Saturation | Value |
|---|---|---|---|
| Main | the theme's | 45-80% | 90-100% |
| Shadow | same, within 10 degrees | main + 5 to 20 | 55-85% |
| Highlight | same, within 15 degrees | 10-20% | 99-100% |
| Accent | clearly different from main | 60-80% | 80-100% |

## Step 4. Build all 6 parts

| Part | Job | Rule |
|---|---|---|
| Hero | says what the ability is | biggest thing on screen |
| Ground circle | anchors it to the floor | flat glowing line art, rotates |
| Body wrap | ties it to the character | thin glowing curves around the body |
| Ground dressing | shows it touched the world | 3-8 small solid shapes on the circle's edge |
| Air particles | fills the space, adds motion | small pieces of the hero, plus a few four-point sparkles |
| Extra | the memorable detail | one only, can be skipped |

If the hero already wraps the body, it can also do
the body wrap's job.

## Step 5. Animate it

Starting times. Adjust by eye.

1. 0.0-0.3 s: ground circle draws itself outward.
2. 0.2-0.6 s: thin light streaks shoot up.
3. 0.4-1.2 s: hero appears fast in the way its theme
   would (grow, rise, unfold, strike), overshoots
   about 10%, settles.
4. 0.8 s: one bright flash, then sparkles.
5. Loop: hero moves slowly, wraps rotate, particles
   drift. Rings turn in opposite directions.
6. End, 0.5 s: hero breaks into its own particles.
   Never pop off.

Step the hero's own animation at 12 fps for a drawn
feel. Keep camera, ribbons and particles smooth.

## Step 6. Build and preview

1. Gather real references for the hero before
   modeling it.
2. Block it in one flat color. If the silhouette isn't
   recognizable, fix that before adding detail.
3. Preview in three.js, with a plain gray blocky
   character for scale:
   - Shading: `MeshToonMaterial` with a 3-step
     `gradientMap`, filters set to `NearestFilter`.
   - Outline: a back-face copy pushed out along its
     normals, in the outline color.
   - Glow: unlit bright materials plus bloom, with
     the threshold high enough to skip solid parts.
   - Curves: tubes or flat strips, tapered at both
     ends.
   - Particles: instanced flat shapes that tumble.
4. Render the start, peak, loop and end, from the
   front and the side. Run the check below, fix, and
   show the user before porting.

## Step 7. Port to Roblox

- Roblox has no custom shaders, so paint the shading
  steps and inner lines into the texture, with the
  shadow step on the underside.
- Outline: an inverted-hull mesh in the outline color,
  or a Highlight. Only 31 Highlights show at once, so
  save them for the hero.
- Solid parts: MeshParts, SmoothPlastic.
- Glowing parts: Neon, or Beams and Trails with
  LightEmission 1.
- Ground circle: transparent texture on a thin part,
  rotated by script.
- Particles: ParticleEmitter with your own shape
  textures and random rotation.
- A hero that bends: a skinned mesh with bones.
- Run it on the client. The server only says that the
  ability started.
- Bloom with a high threshold. Test on a bright map
  too, since this style is made for dark ones.

Phone limits to start from, then measure: whole effect
under 20,000 triangles, about 150 live particles (50
on low settings), one PointLight. Beyond 150 studs,
show only the hero and ground circle.

## Check before calling it done

Theme:
- [ ] Someone could guess the ability from a still
- [ ] Every part traces back to the brief
- [ ] Nothing is there only because an earlier effect
      had it

Style:
- [ ] Hard-edged shading, 2-3 steps
- [ ] Colored outlines, inside the shape too
- [ ] 3 color families, matching the HSV table
- [ ] Hero reads as a black silhouette
- [ ] Particles are real shapes, not dots
- [ ] Bloom doesn't wash out the shading
- [ ] The character is easy to see
- [ ] It appears fast and breaks apart at the end

Any fail: fix it and render again.

## Prompt version for other AIs

Fill every bracket from the brief first. Never send
it with a bracket left in.

```
Anime cel-shaded VFX around a character.
Hero: [HERO], 2-3x the character's height.
2-3 hard shading steps, thin outlines in a darker
shade of each color. Colors: [MAIN], a near-white
tint of it, and [ACCENT]. Dark navy background.
Glowing rotating line-art circle on the ground, thin
glowing curves around the body, [PARTICLE SHAPE]
particles, a few four-point sparkles. Bloom on
accents only. Flat and graphic, never realistic.
```

## Rules

- Make original heroes. Don't copy a character or
  move from an existing anime or game.
- Say what wasn't tested. A browser preview is not
  proof that it works in Roblox Studio.

## Source

Style studied from a video by @jarvislabsreal
(TikTok). It doesn't show its prompts, so the rules
come from its frames. The Roblox steps, timings and
limits were added when making this skill.