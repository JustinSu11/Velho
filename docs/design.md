# Velho: Dungeon Spells (design doc)

Dec 22, 2026 · @Justin

## Pitch and pillars

You are a wizard clearing a sealed dungeon one room at a time, and the room itself is your best weapon. Everything in it burns, floods, melts or spills, including you.

- **Target feeling:** discovery first (“I didn’t know that would happen”), then expression (“this wand is mine”).
- **Pillar 1, one set of rules:** fire, oil, water and acid treat players and enemies the same.
- **Pillar 2, order matters:** a wand is a row of cards, and moving one card changes the whole spell.
- **Pillar 3, fair deaths:** you can always say what killed you, because stains and hazards are visible.

The room-by-room format replaces Noita’s one continuous world. It gives each fight a clear start, and Roblox only has to simulate one room.

## Core loop and run structure

A run is five rooms, and the fifth is a boss. Dying ends the run.

*Diagram: Every room ends with a reward and a choice of door (core loop · 6 steps)*

Enter · doors seal\
Read the room · barrels, tanks, cover\
Fight · wand + materials\
Reward · card, slot or health\
Rebuild wands · only when it is safe\
Pick 1 of 2 doors · room type + reward\
rooms 1 to 4 loop; room 5 is the boss

- **Doors are the main choice.** Each door shows its room type and its reward, so you pick which danger to take on.
- **Clearing a room** heals 15 health and gives one reward: pick 1 of 3 cards, a wand slot, or 50 health.
- **Later:** break a wall or open a door and liquid floods into the next room. The first build seals every room.

## Materials and reactions

Seven materials are enough for a first build, because the fun comes from how they combine.

| Material | Moves? | What it does | Beaten by |
| --- | --- | --- | --- |
| Stone | No | Cover and walls | Acid, Blast |
| Wood | No | Climbable cover that burns | Fire, acid, any bolt |
| Glass | No | Acid-proof tanks, breaks when shot | Any bolt |
| Oil | Flows, floats on water | Coats you; burning oil hurts twice as much | Water washes it off |
| Water | Flows | Puts out fire, washes off oil | Fire boils a little of it |
| Fire | Spreads | Lights oil fast and wood slowly | Water |
| Acid | Flows | Eats wood and stone, hurts anyone in it | Used up as it eats |

**Rule for adding a material:** it must react with at least three others. If it only does damage, it’s a spell, not a material.

Walls and tanks break, but buildings don’t collapse. Noita’s makers tried enemies in collapsing buildings and [usually ended up with rubble](https://www.gamedeveloper.com/disciplines/road-to-the-igf-nolla-games-i-noita-i-).

## Wands and spells

A wand is a row of slots read left to right, and each click casts the next spell. Helper cards change whatever comes after them. Noita’s wands were [inspired by deck-builders like Dominion](https://80.lv/articles/noita-a-game-based-on-falling-sand-simulation/).

| Card | Type | Mana | Effect |
| --- | --- | --- | --- |
| Spark Bolt | Spell | 5 | Fast bolt that chips wood and glass and lights oil |
| Fireball | Spell | 22 | Sets things on fire; water stops it |
| Water Orb | Spell | 14 | Splash of water |
| Oil Flask | Spell | 10 | Splash of oil |
| Acid Flask | Spell | 24 | Splash of acid |
| Blast | Spell | 45 | Explosion that digs through stone |
| Double | Helper | 4 | Casts the next 2 spells at once |
| Power | Helper | 12 | Next spell: double damage, bigger splash |
| Bounce | Helper | 3 | Next spell bounces 3 times |
| Trigger | Helper | 6 | When the next spell lands, it casts the one after it |

**Example:** Trigger, Spark Bolt, Blast makes a fast bolt that explodes where it lands.

- You carry two wands: a 4-slot main wand and a 2-slot spare that starts with Water Orb.
- You can only rebuild wands in a cleared room, so building never competes with fighting.
- The edit screen says what the wand will do in plain words. Magicraft’s team also [hid most spell stats](https://gamegene.app/en/library/records/claims/1a361150-5643-42cc-9f88-ba95ba60765a?utm_source=mcp) so they wouldn’t scare off new players.

## Rooms, enemies and the player

Rooms are hand-made pieces dropped into a shuffled 3 × 3 layout, so each one plays differently but always makes sense.

| Room | What’s in it | The trick it teaches |
| --- | --- | --- |
| Timber Hall | Wood towers, crates, oil barrels | Fire spreads, including toward you |
| Cistern | Pools, water tanks, stone | Water makes you safe from fire |
| Oil Cellar | Oil pools and barrels | Don’t fight in a puddle |
| Acid Works | Glass acid tanks | Open a tank over someone’s head |
| The Brute’s Den | Pillars and hanging oil tanks | Drop oil on the boss, then light it |

| Enemy | Health | What it does | How to beat it |
| --- | --- | --- | --- |
| Grunt | 40 | Runs at you and swings | Burn it, or keep your distance |
| Spitter | 32 | Lobs acid from range | Its acid eats its own cover |
| Brute | 420 | Smashes through walls | Lure it under a tank |

- **You:** 100 health, 100 mana and 1.6 seconds of hover that refills on the ground.
- **Every attack has a warning flash** of at least 0.35 seconds.
- **Stains are shown** as a word above enemies, and on your own hand and HUD. Noita found that [marking liquid stains](https://gamegene.app/en/library/records/claims/337abb7a-fe26-4e56-bf42-41b7133ec8c1?utm_source=mcp) helped players understand the physics.

## Co-op, progression and money

The full game is co-op for 1 to 4 players; the first build is solo so it can test the fun sooner.

- **Co-op:** A Roblox Developer Relations post says, without giving a source, that playing with friends [can raise retention by 70%](https://medium.com/@RobloxDevRel/from-the-devs-how-social-loops-keep-players-playing-6b24b299c124). Spells splash teammates but don’t hit them directly, and friends can wash your oil off.
- **Between runs:** unlock more cards and room types, never raw damage or health. That keeps the challenge while adding options.
- **Strong combos are allowed.** Noita could keep a drill that broke combat because [a random, permadeath run stops you relying on it](https://gamegene.app/en/library/records/claims/42b1b9cb-f2c5-4efb-af89-b8f80d8769d7?utm_source=mcp).
- **Money:** sell robes, wand skins and spell colors. Don’t sell cards, revives or random draws.

## Tech plan

The material simulation is cheap enough for Roblox. Drawing it on phones and syncing it between players are the two unproven parts.

| Part | How it works | Status |
| --- | --- | --- |
| Simulation | 48 × 18 × 48 grid of 1-stud cells, 20 updates a second, only disturbed cells run | Worst update 2.2 ms with tanks and explosions, on a cloud PC running plain Luau |
| Drawing | Merges cells into boxes and redraws only changed 8 × 8 × 8 chunks | Untested on real devices |
| Enemies and spells | Move on the same grid, so they need no Roblox physics | Tested by bot |
| Co-op | Server runs the simulation and sends only changed cells | Not built |

- **If drawing is too slow:** first drop to fewer chunk redraws per frame, then switch liquids to EditableMesh. Its batching calls are [up to about 8 times faster](https://devforum.roblox.com/t/full-release-editablemesh-batching-apis-parallel-queries/4779401) than single edits.
- **Cell size stays at 1 stud.** Half-stud cells took 13.4 ms at worst in an earlier 64 × 24 × 64 test, most of a 60 fps frame.

## First build

Build 1 is a solo, block-art version of the full loop: 5 rooms, 10 cards, 7 materials, 3 enemy types, 2 wands. It exists to answer one question: is using the room as a weapon fun?

| Control | Key |
| --- | --- |
| Cast | Click (hold to keep casting) |
| Hover | Hold Space in the air |
| Swap wand | 1, 2 or Q |
| Edit wands after a room | E |
| Performance numbers | P |
| Stress test: dump liquids and light them | B |

**Already checked by bot:** 83 finished runs over 75 minutes of game time with no script errors. The bot won once. It died once in room 1 and 14 to 23 times in each later room.

**Not checked yet:** how it runs, looks, sounds and feels inside Roblox Studio.

**Playtest with 5 people.** Watch without explaining, then compare against these marks:

- [ ] 4 of 5 use a barrel, tank or puddle on purpose by room 3
- [ ] 4 of 5 can say what killed them
- [ ] 3 of 5 start another run without being asked
- [ ] At least 50 fps on a PC and 30 fps on a phone during the B stress test

If the first and third marks both fail after one round of tuning, stop or change the idea.

## Roadmap and open decisions

Each stage starts only when the one before it passes.

1. **Build 1, is it fun?** Passes the playtest marks above.
2. **Phone test.** Holds 30 fps in the stress test on a real phone.
3. **2-player co-op.** Both players see the same fire and water, with no visible lag.
4. **Art and sound pass.** Real references first, then one finished room.
5. **Content.** At least 10 room types and 25 cards before launch. Runehaven, the closest PC game, is [criticized most for bugs and thin content](https://vaporlens.app/app/2676030/runehaven).

**Open decisions**

- [x] Name: Velho: Dungeon Spells
- [ ] Theme
- [ ] Art style: chunky blocks or something more detailed?
- [ ] Does dying lose the whole run, or only part of it?
- [ ] What unlocks between runs besides cards and rooms?

## Sources

- [Noita: a game based on falling sand simulation](https://80.lv/articles/noita-a-game-based-on-falling-sand-simulation/), Petri Purho interview, 80 Level
- [Road to the IGF: Noita](https://www.gamedeveloper.com/disciplines/road-to-the-igf-nolla-games-i-noita-i-), Game Developer
- [Noita](https://gamegene.app/game/noita?utm_source=mcp) design records, GameGene (AI-written summaries of talks and interviews)
- [Runehaven review summary](https://vaporlens.app/app/2676030/runehaven), Vaporlens, 118 Steam reviews
- [EditableMesh batching](https://devforum.roblox.com/t/full-release-editablemesh-batching-apis-parallel-queries/4779401), Roblox developer forum
- [How social loops keep players playing](https://medium.com/@RobloxDevRel/from-the-devs-how-social-loops-keep-players-playing-6b24b299c124), Roblox Developer Relations
