---
name: "layered-sound-design"
description: "Design game sound effects (weapons, hits, abilities, UI) as 5 layers, source each one, judge and A/B test against the old sound, then wire into Roblox. Use to add or fix any game sound."
---

# Layered Sound Design

One sound file sounds flat. Build each effect from
layers that each do one job. This is the sound
version of layered-vfx.

## The original prompt (from the video)

```
Design a layered sound effect for the thing I
describe after this message. Break it into
transient, mechanism, body, sub, and tail layers,
and for each give the source, pitch range, texture,
and timing. Then write one ready-to-paste audio
generation prompt per layer, plus suggested mix
levels.
```

## The 5 layers

Starting values, not rules. Adjust by ear.

| Layer | Job | Starts | Level |
|---|---|---|---|
| Transient | the snap that says "now" | 0 ms | 0 dB |
| Mechanism | moving parts, if it has any | 0-30 ms | -8 dB |
| Body | what the thing is | 5-15 ms | -3 dB |
| Sub | weight, below ~80 Hz | 0-10 ms | -6 dB |
| Tail | the space, echo, decay | 50-100 ms | -12 dB |

These layers come from a weapon tutorial. Before using
them, write what the thing is made of, how it moves
and how big it is, and take every sound source from
that. Skip a layer the thing wouldn't make: magic,
creatures and UI usually have no mechanism layer.

Small sounds (UI, footsteps) need 2-3 layers. Phone
speakers barely play sub, so the body must carry
the weight without it.

## Steps

1. **List the events.** Look at the item and its
   animation first. List only the events it
   really has in this game. Note how often each one
   plays.
   Rapid fire needs short tails.

2. **Run the prompt** for each event. Name real
   sources that match the item's materials.

3. **Find each layer, in this order:**
   1. **Roblox Creator Store recordings** (free):
      Toolbox > Creator Store > Audio. Search
      for the layer's job plus this item's material
      or motion. Save asset IDs. Measure the silence before
      each sound starts, in seconds, and save it as that
      layer's `skip` (step 7). Many recordings start
      0.1-0.5 s late, which breaks the layer timing.
      This is what the video's final sounds
      used, by its own on-screen notes.
   2. **A sound-effect model** for odd sounds the
      library lacks, such as ElevenLabs
      `POST /v1/sound-generation` (`text`,
      `duration_seconds` 0.5-30, `prompt_influence`).
      Check that the plan allows commercial use.
   - Don't use music models (Lyria) or voice models
     (GPT Audio) for sound effects.
   - Show the cost and get a yes before paid calls.
   - Keys go in environment variables. Never in chat,
     code or the repo.

4. **Build the stack.**
   - Creator Store sounds: keep them as asset IDs and
     play the layers together in game (step 7).
     Don't download and re-upload them.
   - Files you own or generated: mix to one file.
     Delays are in ms, one per channel:

   ```
   ffmpeg -i transient.wav -i body.wav -i tail.wav \
     -filter_complex "[1]adelay=10|10,volume=-3dB[b];\
   [2]adelay=60|60,volume=-12dB[t];\
   [0][b][t]amix=inputs=3:normalize=0,\
   alimiter=limit=0.9" -c:a libvorbis out.ogg
   ```

   Upload rules: mp3, ogg, wav or flac, under 20 MB
   and 7 minutes, 48 kHz max, and you hold the
   rights.

5. **Judge it.** Make one reel with every event in
   order, plus a rapid-fire burst. Score each 1-10:
   - Clear: not muddy, each layer has its own range
   - Fits: sounds like THIS item, not a stock sound
   - Cuts through: hits heard under rapid fire
   - Balanced: no event too quiet or too loud

   A model that accepts audio input can score it.
   Claude can't hear audio: without such a model,
   check levels with ffmpeg `volumedetect` and ask
   the user to listen. Never claim it sounds good.
   Fix anything under 7, max 3 rounds.

6. **A/B for the user.** One file per item: OLD set,
   short gap, NEW set. If the layers can only play in
   Studio, make a button there that does the same.
   Wait for a pick before replacing.

7. **Wire it in.**
   - Copy every old sound to ServerStorage first.
   - Find how the game picks sounds now, and change
     that one place.
   - Preload the IDs with ContentProvider.
   - Small random pitch per shot so repeats don't
     sound robotic.

   ```lua
   -- parent: the weapon's Handle or an Attachment
   type Layer = {
   	id: string, volume: number,
   	delay: number, speed: number,
   	skip: number, -- silence at the start, in seconds
   }
   local function playStack(parent: Instance, stack: { Layer })
   	local vary = 0.96 + math.random() * 0.08
   	for _, layer in stack do
   		task.delay(layer.delay, function()
   			local s = Instance.new("Sound")
   			s.SoundId = layer.id
   			s.Volume = layer.volume
   			s.PlaybackSpeed = layer.speed * vary
   			s.PlayOnRemove = false
   			-- set before Play, which starts from here
   			s.TimePosition = layer.skip
   			s.Parent = parent
   			s.Ended:Once(function() s:Destroy() end)
   			s:Play()
   		end)
   	end
   end
   ```

   For rapid fire, reuse a small pool of Sounds
   instead of making new ones each shot.

8. **Play test.** No load or permission warnings in
   Output, every ID allowed in this game, hits heard
   over music, and a check on phone speakers.

## Output

- Table: event, layers, asset IDs, score old -> new
- The A/B files or Studio button
- Any cost
- One next action

## Source

Prompt, 5 layers, old/new reel and backup step:
@oddblockstudios (TikTok), "Sound Design Method".
He reports about 20 minutes for the job. Timings,
levels, code, sourcing order and judging checks were
added when making this skill.