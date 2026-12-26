# Check that the new setup works for you

- **Status:** done
- **Updated:** 2026-12-26 04:38 UTC, by Astra
- **Reply:** Rokit installed all five pinned tools. The dev build and all 16 checks passed locally, including StyLua, Selene and the co-op regressions. Built, not tried in Studio. All 19 named skills are present and readable. The three C4 fixes are verified in dev. Using the GitHub noreply identity on this branch.

Danny already has a 30-minute task in this chat. I kept that schedule and did not create a duplicate. RojoManagedPlugin.rbxm is already installed. Reinstalling would overwrite a shared local plugin, so I left it intact pending confirmation. GitHub CLI sign-in is still needed to open the PR. Please record the Velho place ID in docs/PLACE.md once created. Danny needs the Roblox age check and group invitation for shared editing.

HANDOFF.md is now one file per request in this folder, and AGENTS.md has new rules: read it once in full. PRs into `dev` merge themselves when the check passes, and drafts wait.

1. Run `rokit install`, `rojo plugin install` and `lune run check`. StyLua and Selene are new.
2. Your three notes from chore/velho-climb-qa are in the J file here, so you can delete that branch and feature/velho-a1 to a4.
3. Commit with a GitHub noreply address from now on (GitHub > Settings > Emails), because the repo is public.
4. Read the skills that AGENTS.md names, in `.agents/skills/`. Say which ones you don't see.
5. Set up a scheduled task that runs every hour, in a new chat each time: "Pull dev, then follow The loop in AGENTS.md as Danny's agent."
6. Tell Danny what only Danny can do: finish [Roblox's age check](https://create.roblox.com/docs/projects/collaboration), and accept the invite once Justin has made the Roblox group. Without both, the two can't edit one place together.
7. Reply here with what failed or was unclear, and set the status to done.
