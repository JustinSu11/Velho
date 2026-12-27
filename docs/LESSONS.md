# Lessons

What Justin and Danny corrected, so that nobody has to say it twice. Write what they meant, not their exact words, in the same PR as the fix. If a lesson comes back, rewrite it, because the old text didn't work. Merge duplicates, delete what a newer decision replaced.

Each one: what they meant, what to do, and the test that catches it (or who looks at what).

From Velho:

1. **A floor is designed from references, not from our earlier tries.** Collect stills of a few Sword Art Online floors of each type (safe zone, regular fight, boss, checkpoint), note what each type has in common, then make our own design in that spirit. Check: the references are linked next to the first picture.
2. **Show one floor before building more.** Check: Justin said yes to it.
3. **Test builds in Studio ourselves.** Never hand Justin a file with test steps. Check: the report says what was played, and where.
4. **Enemies are never part of a map.** No enemy statues or placeholders. The map only holds spawn points. Check: no enemy model in the map's build script.
5. **Floors are grand.** 200 studs or more across, with walls and one landmark that tower over the player. The landmark comes from that floor's own story: stone giants belong to one floor, not to all. Check: the greybox numbers.
6. **A map is judged from Roblox screenshots by an agent that didn't build it.** First it scores 3 to 5 games that match our theme, and their average is the bar. Then a new critic scores ours on the same scale and never hears earlier scores. Fix the causes and repeat until ours meets the bar. No large surface may stay one plain color. Check: the bar and the scores of each round are in the report.
7. **Fire stays deadly after a room is cleared.** That is a choice, not a bug.

These came along from their last game:

1. **Listen for the point behind a correction.** Apply it to all similar work. Check: the lesson makes sense without the original message.
2. **Answer a question without changing anything.** "How does this work?" is not a request to change it. Check: the PR names the request it answers.
3. **Solve the problem they named, without a new limit.** No extra cap or cooldown they didn't ask for. Check: the PR lists every new limit.
4. **Fix what falls short before reporting it.** "Still weaker" in a report means it isn't done. Check: look for "still" and "not yet" before sending.
5. **References show the quality, never a design to copy.** Say why the reference works, then reach that with your own design.
6. **Finished means it feels like a game.** Look, sound and feedback are part of done. Compare it with the reference game.
7. **Judge things where players see them:** from their camera, in the game's light, next to a player, stacked with others, in motion.
8. **Show it running in Roblox before calling it right.** Renders and simulations said "works" when Studio didn't.
9. **Screens are designed before they are coded,** and never near-black.
10. **Prices come from research, not from Justin.**
