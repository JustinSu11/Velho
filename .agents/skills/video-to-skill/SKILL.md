---
name: "video-to-skill"
description: "Turn a tutorial video (YouTube/TikTok link or uploaded .mp4) into a reusable skill: pull transcript + on-screen text, extract the exact method, save it as a skill."
---

# Video to Skill

Watch a tutorial once, keep the method forever.
Use when Justin shares a video (link or upload) and
says "turn this into a skill", "learn this", or
"save this method".

## Steps

1. **Get the video**
   - Uploaded file: use it directly.
   - Link: try `yt-dlp --write-auto-subs
     --skip-download --sub-format vtt <url>` for
     captions first (fastest, ~seconds).
   - If the network blocks the host, try WebFetch
     on the page for a transcript. If that fails,
     ask Justin to upload the .mp4. Don't loop
     through other download routes.

2. **Get the words**
   - Captions file -> strip timestamps/dupes.
   - No captions: `ffmpeg -i in.mp4 -ar 16000 -ac 1
     audio.wav`, then `pip install sherpa-onnx
     soundfile` and get the model from GitHub,
     which works when Hugging Face is blocked:
     `https://github.com/k2-fsa/sherpa-onnx/
     releases/download/asr-models/
     sherpa-onnx-whisper-small.en.tar.bz2`
     (one URL, no spaces). Use
     `OfflineRecognizer.from_whisper` on chunks
     under 30 seconds.
   - Still blocked: use the burned-in captions
     from frames (step 3).

3. **Grab on-screen text** (code, settings,
   prompts, slides)
   - Contact sheet first:
     `ffmpeg -i in.mp4 -vf "fps=1/2.5,scale=288:-1,
     tile=6x3" -frames:v 1 contact.jpg`
   - Read it, find frames with text, then pull
     those at full res: `ffmpeg -ss <t> -i in.mp4
     -frames:v 1 f.jpg` (crop if text is small).
   - Read every prompt, command, and list exactly.

4. **Extract the method**
   - Exact steps, in order. Keep numbers, commands,
     prompts verbatim.
   - Cut filler, hype, intros, CTAs, sponsor reads.
   - Note what the video shows but never says
     (stats on screen, settings values).
   - Sort everything into two lists:
     **Method** = true for any project.
     **Demo** = only this creator's project (theme,
     colors, names, objects, numbers, layout).
     Only the method goes into the steps.

5. **Write the skill**
   - kebab-case name, one-line description saying
     WHEN to use it.
   - Body: numbered steps, fewest possible;
     commands in code blocks; hard-wrapped lines.
   - Check existing skills first. Same job as one
     of them: improve it, don't make a second one.
   - Turn each demo detail into a rule, a [BRACKET]
     to fill in, or a question about the project.
     Don't list the demo's items as options.
   - Start creative skills with a short brief that
     is filled in from the user's own project.
   - Keep an example only when the step is unclear
     without it. Label it "example, don't copy".
     Keep prompts word for word, but bracket the
     demo parts.
   - Copy test: picture the skill used on two very
     different projects. If both would come out
     looking like the video, rewrite it.
   - Credit the source (creator handle + URL) at
     the bottom.
   - Deliver with `propose_skills` (SKILL.md only).
     If it needs scripts/assets, package a
     `.skill` zip and send with SendUserFile.

6. **Test it** (if Justin named a target project)
   - Run the new skill on that project once and
     show the result. Fix the skill if a step was
     unclear.

## Output to Justin

- Skill name + 1-line what it does.
- Anything the video skipped or got wrong.
- One next action.

## Source

Method from @oddblockstudios (TikTok),
"Video To Skill Method".