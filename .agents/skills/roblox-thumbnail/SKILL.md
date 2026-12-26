---
name: "roblox-thumbnail"
description: "Make Roblox game thumbnails/icons that get clicks: real-size readability, study competitors, AI-gen from real game assets, A/B test as ads. Use for any Roblox thumbnail."
---

# Roblox Thumbnail

Creator's result: CTR 2% -> 4.7% (real number,
after 200,000 views) = more than x2.

Spec: 16:9, 1920x1080. Seen at ~170 px wide on
a phone, between many other thumbnails.

## Step 1 - Look at real size

1. Open roblox.com home on a phone-size view and
   look at the current thumbnail there, not
   full screen.
2. Rule #1: readable in 0.5 s.
   - 2-3 HUGE shapes, nothing small
   - Shapes roughly the same size class
3. Common failures (creator's old thumbnail had
   all four): a blur, realistic render, tiny
   details, no outline. Result: lost on the
   home page.
4. Preview any draft at real size:

```bash
ffmpeg -i thumb.png -vf scale=170:-1 small.png
```

## Step 2 - Study ~500 others

Creator studied 488 thumbnails from 182 games.
Pull top games in the same genre; note what
repeats "again & again". Checklist that came out:

- One huge thing: what THIS game is about
- A face (expressive Roblox face decal)
- Max 3 words, about this game's own promise
- Thick black outline on every foreground
  element (sticker cut-out)
- Pointers: an arrow, a label, or a big number that
  is real in this game

This list came from one creator's genre. Redo the
study for this game's genre, and where the results
differ, trust the new ones.

## Step 3 - Make them with AI, done right

Not the lazy way. A one-line prompt with no game
images ("Make a thumbnail for my Roblox game X")
gives generic art that screams AI, like
everyone else.

1. Write 3 promises for THIS game, one per
   thumbnail. A promise is the most exciting thing a
   player really does in it. Get them from the
   game's design doc or by playing it. Make the 3
   clearly different: for example one about action,
   one about reward, one about progress. Don't reuse
   another game's promise or scene.
2. Gather real assets FROM THE GAME:
   character render, face decal, boss/guardian
   screenshot, item renders, a gameplay spot
   screenshot, real pet + its REAL number.
3. Optional (tip): place them yourself in a rough
   composite first, then let AI polish it.
4. Write the prompt with every section below. Fill
   every bracket from this game, and send nothing
   with a bracket left in.
5. Thumbnail must not lie: if AI invents
   anything not in the game, trash it.
6. Make several options per promise, not one.

### Prompt template (from the video)

```text
## Prompt
Use case: thumbnail art for the Roblox game
"<GAME>": <1-2 sentence core loop>.

Asset type: landscape Roblox game thumbnail and
ad creative, 16:9 (1920x1080).

Primary request: <the chosen promise as one action:
who does what to what, and which one is huge>

Input images:
1. <file>: character reference: the player's
   body, hair and clothes
2. <file>: man-face reference: the classic
   Roblox face decal to use
3. <file>: game screenshot of <boss> (also the
   color and stud-texture reference)
4. <file>: <item> (game render)
5. <file>: game screenshot: <spot> (copy <what>;
   ignore <avatar, signs>)
6. <file>: <tool> (game render)

Scene/backdrop: <ground, far scenery, sky>

Subject: <where each element is, its size
vs the others, its pose and mood>. Copy only the
character, never its tool, its face or its
background. The player's face is the classic
Roblox face decal of the man-face reference,
printed flat on his head exactly as drawn.

Style/medium: a popular Roblox game thumbnail:
Roblox in-game look (Roblox Studio materials and
plastic), simple and bright, not a cinematic
render, not a painting. Every foreground element
(<list>) has a thick black outline around its
silhouette, a clean cut-out border exactly like
the black border of the game renders given as
references. This border separates each element
from the background and gives depth. The ground,
the sky and far scenery have no border. The
outline is thick and even, like a sticker
cut-out.

Composition/framing: Wide shot with a low
camera. The <A> is the biggest shape, the <B>
the second, the <C> the third. This image is
seen very small (about 170 pixels wide on a
phone, between many other game thumbnails), so
it must read in half a second: only 2 or 3 HUGE
shapes, each filling a large part of the frame,
nothing small, no scattered details. Flat simple
background. Keep everything important away from
the edges.

Lighting/mood: <this game's own light and mood>,
even enough to read when very small, soft short
shadows under objects.

Color palette: <3-4 colors taken from the game
screenshots>, saturated and high contrast; the main
subjects contrast strongly with the background.

Materials/textures: <each object in this scene and
its material>, exactly as in the game screenshots.
Use studs only if the game has them.
```

The section labels map to the 4 rules shown in
the video: STYLE, REAL LOOK, NOT CINEMATIC,
WHERE + HOW BIG.

## Step 4 - Test them as ads

1. 3 campaigns, 1 per promise, same budget
   (creator: $12/day each).
2. Early numbers lie. Creator's CTR after
   2 hours: 7.9 / 10.6 / 11.0%. After 2 days:
   4.9 / 4.6 / 4.7%.
3. Wait for the real number before picking.
4. Ship the winner; check CTR again after
   ~200k views.

## The catch

More clicks != more players. If players don't
stay, fix retention next.

## Source

TikTok @oksitaine, thumbnail method video
(4 steps: real size, study 500 others, AI done
right, ads test). Last line of the Materials
section was cut off on screen; its end is
filled in.