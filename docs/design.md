# Velho: Dungeon Spells (design doc)

Original Build 1 design by @Justin, Dec 22, 2026 · Multiplayer tower revision, Dec 25, 2026

**Design status** — The tower is the target game. [Build 1](#build-1-solo-prototype) is the existing solo combat prototype. Timing, tuning, theme names and example items below are proposals for playtesting.

## Pitch and pillars

Velho is a first-person Roblox multiplayer dungeon crawler. Wizards climb an endless tower together, turn the room into a weapon and build spells into both wands and armor. Every five floors, the group fights a boss and earns a permanent foothold higher up the tower.

- **Discovery.** Fire, oil, water and acid follow the same rules for players and enemies. A stranger can light the oil you spilled or wash it off you.
- **Expression.** Card order changes what a wand casts. Armor lets you decide how your wizard reacts when something happens to them.
- **Cooperation.** Join other climbers without organizing a party. Setting up a reaction, rescuing a teammate and landing the final hit all help the group earn rewards.
- **Recoverable risk.** Visible hazards and attack warnings explain deaths. A failed climb costs progress since the last checkpoint. Gear and earned loot stay yours.

## The infinite tower

**Shared Sanctuary → four combat floors → boss floor → permanent checkpoint → rest or keep climbing.**

A five-floor expedition should take roughly **5–8 minutes** of active play. There is no final floor. The boss on each multiple of five guards the entrance to safety. Reaching the boss room alone does not save progress.

| Step | What players do | Target time |
| --- | --- | --- |
| Floor 1 | Spot a hazard and set up a reaction | 30–45 sec |
| Floor 2 | Counter an elite with one clearly signaled ability | 45–60 sec |
| Floor 3 | Combine spells to solve a different layout | 45–60 sec |
| Floor 4 | Handle overlapping threats and protect allies | 60–90 sec |
| Floor 5 | Defeat a boss with a shared mechanic | 90–150 sec |

Repeat this cadence on floors 6–10, 11–15 and onward. After a clear, grant personal loot, pause the clock and let players adjust builds safely. Use a short ready check before starting the next floor. The group stays together through transitions.

### One Sanctuary for every checkpoint

Floor 0 and every unlocked multiple of five lead to the **same social hub**. A new player, a floor 35 climber and a floor 250 veteran can meet, inspect builds, test spells, trade and form a group. The portal remembers each player's own highest checkpoint. Their Continue buttons lead to floors 1, 36 and 251 respectively.

- Match public groups by starting checkpoint. Keep the original 1–4 player target for the first multiplayer test. Let friends enter together or fill open places with strangers.
- A veteran can replay a friend's unlocked expedition with scaled power. Clearing 36–40 advances the friend from 35 to 40. The veteran keeps checkpoint 250. Joining a veteran never skips locked floors.
- After a boss clear, save each eligible player's checkpoint before offering **Return to Sanctuary** or **Keep climbing**. Continuing carries temporary charge and blessings forward. Returning banks progress and ends the streak. Players who leave can be replaced at the checkpoint.

### Phoenix and Mana Fracture

At zero health, enter **Phoenix State** for 10 seconds. An active ally can spend 3 seconds reviving you at 35% health with a small loss of Arcane Charge. The floor clock keeps running. A revive lets you finish the same floor with the group.

**Mana Fracture** happens when the rescue window expires or nobody remains standing. Return to the Sanctuary, lose temporary blessings and reset Arcane Charge. Keep equipment, socketed cards, wand layouts, currency, mastery, earned loot and permanent checkpoints. Charge builds through encounters and temporarily improves casting. Its exact bonuses need testing.

**Example** — Die on floor 49 or lose the floor 50 boss fight and restart on 46 from checkpoint 45. Defeat that boss, then die on 51, and restart on 51. A fully defeated player cannot rejoin past the missed floors or receive later checkpoint credit. Surviving allies can continue.

## Floor times and group rewards

Use World of Warcraft's Mythic dungeons and raids as inspiration for repeatable challenges, coordinated boss mechanics and better rewards for efficient clears. Velho's clock **counts up from 0:00 on each floor**. There is no deadline, timeout or failed speed check.

- Start the shared clock when the group gains control in the active floor. Stop it when the last required objective resolves. Exclude loading, loot selection, wand editing and ready checks.
- Every clear pays the full base reward and advances the expedition. Faster clears add a shared bonus tier to each eligible player's personal payout. Count support, revives and environmental assists alongside damage.
- Calibrate times by layout, difficulty, modifiers and party size. Show elapsed time during play. Show the earned bonus and comparable personal best after the clear.
- **Example tuning for one layout** — Clear in 45 seconds or less for two extra crafting materials, through 65 seconds for one extra, and above 65 seconds for the base chest. A slower group can still find the rarest gear. No extra time penalty for dying.
- **Boss example** — The Brute targets one wizard with a charge. A second wizard breaks a hanging oil tank in its path. A third ignites the spill while the target escapes. A small group can perform the steps in sequence. Scale simultaneous tasks to party size.

## Eight themes, multiple floor designs

Start with **eight reusable themes and two handcrafted layouts per theme**. Choose a theme and compatible layout independently for each floor. A checkpoint controls progression only. It never locks the next five floors to one biome.

| Proposed theme | Layout A | Layout B |
| --- | --- | --- |
| Overgrown Ruins | Root bridges | Sunken courtyard |
| Forgotten Catacombs | Pillared crypt | Split burial chambers |
| Crystal Caverns | Glass galleries | Stepped quarry |
| Volcanic Foundry | Furnace lanes | Oil reservoir |
| Sunken Kingdom | Flooded plaza | Elevated cistern |
| Corrupted Forest | Timber towers | Acid marsh |
| Floating Citadel | Broken causeway | Hover terraces |
| Alchemist's Laboratory | Suspended tanks | Mixing vats |

Shuffle compatible cover, tanks, enemies and hazards within each layout. Avoid immediate layout repeats. Use boss-compatible variants on every fifth floor and keep safe spawn areas and readable escape routes. The existing Timber Hall, Cistern, Oil Cellar, Acid Works and Brute's Den supply encounter pieces for this pool.

**Difficulty starts early.** Introduce one elite on floor 2, such as a Spitter that marks the ground before launching a second acid volley. Reuse its warning on floor 4 alongside a Grunt. Later expeditions combine elite abilities, terrain, modifiers and boss phases. Limit overlapping hazards so a safe response remains possible. Track clear times as gear improves to catch fights that turn into long health grinds.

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
- You can rebuild wands in a cleared room or the Sanctuary, so building never competes with fighting.
- The edit screen says what the wand will do in plain words. Magicraft’s team also [hid most spell stats](https://gamegene.app/en/library/records/claims/1a361150-5643-42cc-9f88-ba95ba60765a?utm_source=mcp) so they wouldn’t scare off new players.

## Build 1 rooms, enemies and player stats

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

## Gear and reactive armor

Wands handle deliberate casts. Armor casts a player-built spell when its equipped **event card** activates. Item level and rarity jointly determine both the stat budget and the number of spell slots. Show both values, the rolled stats and the full slot row before equipping or trading.

**Proposed starting table** — Each cell shows total slots on one armor piece, including the event card. Use a two-slot minimum so even starter armor can cast a basic reaction.

| Item level | Common | Uncommon | Rare | Epic | Legendary |
| --- | --- | --- | --- | --- | --- |
| 1–9 | 2 | 2 | 3 | 3 | 4 |
| 10–24 | 2 | 3 | 3 | 4 | 5 |
| 25+ | 3 | 3 | 4 | 5 | 6 |

Higher item levels raise base stats such as armor, health or mana regeneration. Higher rarities at the same level increase the stat budget and can open another slot. Test a six-slot cap per piece while item levels continue to scale. A low-level Rare may preserve a useful combo that a higher-level Common cannot fit.

### How armor casts

Put an event card first, then read the remaining cards left to right using the wand rules. The existing wand helper **Trigger** still means “cast on impact.” An armor event card decides **when the whole sequence starts**. Preview the event, effect, target, mana cost and cooldown in plain language.

| Example armor row | Result |
| --- | --- |
| On Damage Taken → Water Orb | Splash yourself after a hit to wash off oil or put out fire |
| On Damage Taken → Power → Blast | A stronger explosion centered on you breaks nearby cover and risks collateral damage |
| On Ally Revived → Water Orb | Wash the ally you just revived |
| On Enemy Defeated → Trigger → Spark Bolt → Blast | Fire toward the nearest living enemy and explode on impact |

**First test rules** — Resolve the hit first. A lethal hit enters Phoenix State. Give each armor piece a visible cooldown and charge the normal spell mana cost once per activation. Skip the cast if mana or a valid target is missing. Exclude self-inflicted hits and repeated damage ticks from On Damage Taken. Armor casts cannot activate another armor event. Start with one wearable piece and test multiple pieces after checking for runaway reactions and mana starvation.

## Player-driven economy

**Climb → find gear and materials → equip, sell or salvage → buy the missing piece → try a new build.**

- **Supply.** Give each participant personal drops. Regular floors supply currency and salvageable equipment. Elites can drop armor event cards. Boss chests offer gear and rarer crafting materials. Faster clears add materials to the economy.
- **Trade.** Proposed first market is a Sanctuary board where players set prices in earned gold for gear, event cards and materials. Show comparable recent sales, item level, rarity, stats and slots. Return socketed cards to the owner before listing gear.
- **Demand.** Let players salvage unwanted gear and spend materials plus gold to reroll one stat. Keep slot count tied to level and rarity. Test a small fee on completed sales to remove excess gold from circulation.
- **Progression.** Trading can complete a build. Only clearing the required floors earns checkpoints. Decide equip requirements before enabling high-level sales to new climbers.
- **Reliability.** Save inventory, currency and checkpoint ownership before opening the market. Reserve listed items and settle each sale once, including after a disconnect. Test duplicate purchases, cancellations and reconnects.
- **Monetization.** Keep paid purchases cosmetic, such as robes, wand skins and spell colors. Keep gear, gold, cards, revives and speed rewards in gameplay.

## Tech plan

The material simulation is cheap enough for Roblox. Drawing it on phones and syncing it between players are the two unproven parts.

| Part | How it works | Status |
| --- | --- | --- |
| Simulation | 1-stud cells, 48 × 18 × 48 in a room and up to 250 studs a side on a grand floor. 20 updates a second, only disturbed cells run, at most 6,000 at once | Worst update on a cloud PC running plain Luau: 2.5 ms in a room, 5.3 ms on a 224 × 212 floor with six buildings on fire |
| Drawing | Merges cells into boxes and redraws only changed 8 × 8 × 8 chunks | Untested on real devices |
| Enemies and spells | Move on the same grid, so they need no Roblox physics. On a grand floor enemies find a way around cover | Tested by bot |
| Co-op | Server runs the simulation and sends only changed cells | Not built |

- **If drawing is too slow:** first drop to fewer chunk redraws per frame, then switch liquids to EditableMesh. Its batching calls are [up to about 8 times faster](https://devforum.roblox.com/t/full-release-editablemesh-batching-apis-parallel-queries/4779401) than single edits.
- **Cell size stays at 1 stud.** Half-stud cells took 13.4 ms at worst in an earlier 64 × 24 × 64 test, most of a 60 fps frame.

## Build 1 (solo prototype)

Build 1 tests whether using the room as a weapon is fun. The solo prototype has five sealed rooms, ten cards, seven materials, three enemy types and two wands. The fifth room holds the boss. Death ends the prototype run.

Each clear heals 15 health and grants one reward from the room. Card rewards offer a choice of three cards. Other rewards grant a wand slot or 50 health. Rebuild wands safely, then choose between two doors showing the next room type and reward. Liquids stay in the current room. Fire and acid left in a cleared room still hurt, and can kill, on the way to the door.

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

## Multiplayer milestones and open decisions

1. **Combat and device tests.** Run the Build 1 playtest and measure phone performance.
2. **Two-player expedition.** Test five floors, an early elite, shared material reactions, Phoenix revives, Mana Fracture and a boss checkpoint. Verify both clients see the same hazards.
3. **Persistent Sanctuary.** Save progress, reconnect and group players from different checkpoints. Verify a veteran can help a friend without losing progress or granting a skip.
4. **Gear and timing.** Test one reactive armor piece, personal drops and the count-up clock. Compare quick and slow clears of the same layout. Both must advance, and only the bonus should differ. Watch whether players abandon revives to chase speed.
5. **Economy and content.** Test market transactions with saved inventories. Track gold earned versus spent, actual sale prices and unsold gear. Expand to eight themes with two layouts each and tune difficulty against real clear times.

**Open decisions**

- [ ] Final art style, theme names and boss variants.
- [ ] Party size beyond the first co-op test and matchmaking for sparsely populated high floors.
- [ ] How much Arcane Charge a revive costs and which bonuses carry between expeditions.
- [ ] Armor piece count, rarity bands, slot caps, equip requirements and cooldowns.
- [ ] Tradable items, crafting costs, market fees and speed bonus thresholds.

**Filled in by an agent, change them freely**

| Choice | Why |
|---|---|
| Everyone walks to one door, and that is the ready check | No extra screen between floors |
| Rewards by floor: spell, wand slot, spell, heal, spell | The doc didn't name them |
| Loot waits until nobody is down, and wands can't be changed while someone is | A menu shouldn't cost or stretch a rescue |
| Whoever is out, or whose checkpoint is too low, stays and watches | Nobody skips floors |
| Whoever joins after a floor is cleared gets nothing for that floor | They missed the fight |
| When two players help, the one who started the revive gets the credit | Only their 3 seconds count |
| Joining after floor 1 of a set of five earns loot but no checkpoint | Same rule as for fallen players |
| Return shows a screen | Stand-in until the Sanctuary exists |
| If a save can't be loaded, you are sent out with a message instead of starting from nothing | An evening of play that isn't saved is worse than joining again |
| Leaving before you pick a spell gives you the first of the three | Same as when the group moves on without you |
| After a server crash you can join again within 3 minutes, and lose at most the last minute | A save opens on one server at a time, so items can't be copied |
| Floors 6 to 9 add one, one, two and two charging Grunts respectively. Only one lane lights up at a time for at least 1.1 seconds. Sidestep it or use cover. | Learn the warning before combining it with a Spitter's marked volley |
| From floor 10 every boss charges along that same lane and drops acid at the landing point at half health or below | Bait the Brute through oil, then clear the landing area |
| From 11 rotate one tank between acid, oil and water. From 21 alternate Grunts approach from the sides. From 51 charging Grunts leave acid on alternate floors. | Recombine terrain and threats without raising health or adding more marked lanes |
| Each extra player adds 1/2/2/3/4 Grunts by stage on the first climb, then 4/6/6/9/10. The second climb onward also adds 2/3/4/8/6 regardless of party size. | First pass from slow Spark casts in the simulator. Check crowds and times again with real builds and devices |

## Sources

- [Noita: a game based on falling sand simulation](https://80.lv/articles/noita-a-game-based-on-falling-sand-simulation/), Petri Purho interview, 80 Level
- [Road to the IGF: Noita](https://www.gamedeveloper.com/disciplines/road-to-the-igf-nolla-games-i-noita-i-), Game Developer
- [Noita](https://gamegene.app/game/noita?utm_source=mcp) design records, GameGene (AI-written summaries of talks and interviews)
- [Runehaven review summary](https://vaporlens.app/app/2676030/runehaven), Vaporlens, 118 Steam reviews
- [EditableMesh batching](https://devforum.roblox.com/t/full-release-editablemesh-batching-apis-parallel-queries/4779401), Roblox developer forum
- [How social loops keep players playing](https://medium.com/@RobloxDevRel/from-the-devs-how-social-loops-keep-players-playing-6b24b299c124), Roblox Developer Relations
