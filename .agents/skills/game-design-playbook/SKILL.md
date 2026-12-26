---
name: game-design-playbook
description: Researched game design playbook (fun, core loops, retention, UI/UX, monetization, dev process) for any game - video, mobile, PC, console, Roblox, tabletop. Use to design, review or fix a game.
---

# Game Design Playbook

A research-backed playbook for designing or fixing any
game: PC, console, mobile, Roblox/UGC, browser, VR,
board or card games. Findings are in `references/`.
Load only the files a task needs.

## When to use

- Designing a new game or feature
- Reviewing a game, pitch, prototype or GDD
- Fixing a symptom: "players quit", "not fun",
  "too hard / too easy", "nobody pays", "UI confusing"
- Picking a business model or launch plan

## Step 1 - Pin down the game (ask once if missing)

1. Genre + one-sentence pitch
2. Platform: PC/Steam, console, mobile, Roblox/UGC,
   browser, VR, tabletop
3. Business model: premium, F2P, ads, subscription,
   free/hobby
4. Stage: idea / prototype / vertical slice / live
5. Team size + time budget
6. Target player (age, skill, what they play now)

If the user is away, assume solo dev, early prototype,
and say so at the top.

## Step 2 - Work backwards from the feeling (MDA)

Players feel the game first (aesthetics), designers
build rules first (mechanics). Start from the target
feeling, then the dynamics that create it, then the
mechanics. See `references/01-fun.md`.

## Step 3 - Run the six lenses, in order

| # | Lens | File |
|---|------|------|
| 1 | What makes it fun | 01-fun.md |
| 2 | Core + meta loops | 02-loops.md |
| 3 | Onboarding + retention | 03-retention.md |
| 4 | UI / UX | 04-ui-ux.md |
| 5 | Monetization | 05-monetization.md |
| 6 | Build process + game feel | 06-process-feel.md |

Then apply `07-platforms.md` for the platform's
rules and benchmarks.

For a symptom, jump to the matching lens first using
the symptom table in `03-retention.md` and
`06-process-feel.md`.

## Step 4 - Turn findings into a plan

For each recommendation give:
- The change, specific to THEIR game (which screen,
  loop, item, rule, timer)
- Why it works (the principle, cited)
- Priority: Now / Next / Later
- Effort in hours
- What metric or playtest signal it should move

Cap at 10 recommendations, ranked. Lead with the top 5.

## Step 5 - Deliver

Short and scannable: table of top 5 changes, then
per-lens notes, then sources. End with one next action
(usually "build X and playtest with 5 people").

## Research more when needed

- Benchmarks change yearly: re-check numbers in
  `03-retention.md` and `05-monetization.md` with
  WebSearch when the answer depends on them.
- GameGene MCP (if connected) has sourced design
  precedents from real games. Use `gamegene_joseki`
  with the slugs listed in the reference files, and
  `gamegene_struggles` for symptoms. Many records are
  Japanese; retry searches in Japanese if 0 hits.
- Platform docs: Roblox Creator Docs (add `.md` to any
  page), Steamworks docs, Apple/Google store guidelines.
- YouTube is usually blocked for WebFetch. Use written
  recaps (GDC Vault pages, gamedeveloper.com, dev blogs)
  instead. Never invent what a video says.

## Rules

- No rule here is absolute. Every principle has hit
  games that break it on purpose. Say when breaking it
  fits the user's goal.
- Cite the principle's source. No made-up stats.
- Ethical design: no dark patterns, no pay-to-win aimed
  at kids, no paid randomness for minors. Follow
  platform policies.
- Prototype and playtest beats theory. When unsure,
  recommend the smallest test that answers the question.
