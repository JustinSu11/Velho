# Lens 2 - Core loops and meta loops

## Definitions
- Core loop: the short action cycle players repeat
  most (Unity). Roblox splits it into minute-to-minute
  interaction, the most repeated set of actions, and
  the progression engine.
- Meta loop: long-term goals across sessions or runs
  (seasons, unlocks, collections, base building).
- Social loop: playing with, against or for others.

## Genre examples (Unity glossary)
- Platformer: spot gap -> jump -> land
- Match-3: swap -> plan -> board refills
- Roguelike: explore -> fight -> collect -> survive
- Farming: plant -> harvest -> sell
- Action RPG (Roblox docs): explore -> fight -> upgrade

## Design rules
1. Write the core loop as one sentence (Unity).
2. Keep it short, simple, and fun with placeholder art.
   If it isn't fun as gray boxes, art won't save it.
3. Each loop step needs: action -> reward -> progress.
4. Feed the core loop into a meta loop so each session
   moves something long-term forward.
5. Mechanics stay the same; level design, art and
   feedback make two games with one loop feel different.
6. Benchmark the loop against top games in the genre.
   Familiar patterns mean less to teach.
7. Iterate the loop many times. It isn't right on the
   first build (GameAnalytics / GDQuest).

## Loop smells -> fixes
| Smell | Fix |
|-------|-----|
| Loop is all chores | Automate the chores, keep the decisions in the player's hands |
| One build always wins | Give each option a reason to pick it; limit strong abilities by cooldown, resource or risk |
| Late game is a formality | Shorten mop-up, add late twists, or end earlier |
| Players idle while waiting | Give something to do on others' turns, shorten turns |
| Meta progress removes challenge | Grow meta in breadth (more options), not raw power |
| Tension wears players out | Shape tension and release into waves; add a safe home vs dangerous outside |

## Social loops
- On Roblox, playing with friends raises retention by
  70% vs playing alone (Roblox DevRel, Basekill).
- Voldex says about a third of their returning
  players are just socializing.
- Co-op: split roles so players need each other; don't
  make teammates compete for the same loot.

## GameGene joseki slugs (if connected)
automate-chores-keep-decisions,
keep-every-weapon-worth-picking,
choose-what-limits-strong-abilities,
grow-meta-progression-in-breadth-not-power,
shape-tension-and-release-into-waves,
pair-a-safe-home-with-a-dangerous-outside,
make-co-op-players-need-each-other,
let-situations-emerge-from-shared-rules
Struggles: one-dominant-strategy, endgame-is-a-formality,
idle-while-the-game-plays, coop-becomes-a-solo-contest
