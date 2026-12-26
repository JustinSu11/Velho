# Lens 6 - Build process and game feel

## Prototype before vertical slice
- Prototype answers "is this worth making?" Ugly,
  placeholder art, disposable.
- Vertical slice answers "can we make it at final
  quality?" A small part built to ship quality.
- Skipping the prototype is how teams spend a year
  polishing something that was never fun.
- A prototype should answer specific questions, not
  prove you can build a slice. Several quick
  prototypes find the fun faster.
- Warning: a vertical slice can lie about total scope.
  One level doesn't show the asset volume of a whole
  game (Space Janitors postmortem).

## Scope rules (small teams)
- Scope around the experience, not a feature list.
- More features does not mean more fun.
- Pick art styles and subjects that are cheap to make;
  spend the saved effort on play.
- Hand-make the pieces, let procedural generation
  arrange them, if you need variety.
- Make the world dense, not big.

## Playtesting
- Ask specific questions: "Did you understand the core
  mechanic?" "Was it fun?" Avoid "What do you think?"
- Watch silently; note where people hesitate or quit.
- If a gray-box version is fun, the concept is strong.

## Game feel ("juice")
Respond at once, forgive a little, exaggerate a little.
- Input forgiveness: coyote time (jump just after
  leaving a ledge) and input buffering (jump pressed
  just before landing). Celeste uses both.
- Starting values to tune (not standards): coyote
  ~5-10 frames, input buffer ~0.1 s.
- Hit feedback fired together: hit-stop (~0.08-0.1 s
  freeze), screen shake, white flash, sound,
  particles, knockback.
- Keep juice short; never block input during it.
- Add a screen-shake/flash toggle for accessibility.
- Prototype feel early; it is costly to fix late.
- Heavy or awkward controls can be right on purpose
  (horror, weight). Good feel is not always "snappy".

## Symptom table (maker side)
| Symptom | Try |
|---------|-----|
| Prototype isn't fun | Strip to one mechanic; test 3 variants; cut what doesn't serve the target feeling |
| Can't finish the content | Cut scope, cheaper style, reuse pieces, procedural layout |
| Controls feel bad | Add buffering, coyote time, faster response, hit feedback |

## GameGene joseki slugs (if connected)
build-in-game-feel, pick-cheap-to-make-subjects-and-styles,
generate-the-layout-hand-make-the-pieces,
density-over-extent, theme-through-mechanics
Struggles: prototype-is-not-fun, team-too-small-for-the-content
