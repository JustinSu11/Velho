# Lens 4 - UI / UX

## Game UX = usability + engage-ability
Source: Celia Hodent (former UX director, Epic Games;
Fortnite), The Gamer's Brain.
- Usability: can players use it? Respects limits of
  perception, attention and memory.
- Engage-ability: do they want to? Built from
  motivation, emotion and flow.
- Hodent adapted Nielsen's usability heuristics to
  games. Core ideas to check:
  1. Signs and feedback: every action gets a response.
  2. Clarity: readable at a glance.
  3. Form follows function: an icon looks like what
     it does.
  4. Consistency: same thing, same look, same input.
  5. Minimum workload: recognition over recall; don't
     make players memorize.
  6. Error prevention and recovery: confirm risky
     actions, allow undo.
  7. Flexibility: remappable controls, options,
     accessibility settings.

## Where UI lives (4 types)
Two questions: is it in the game's story? Is it in the
game's space?
| Type | In story | In space | Example |
|------|----------|----------|---------|
| Non-diegetic | No | No | Health bar in corner |
| Diegetic | Yes | Yes | Ammo count on the gun |
| Spatial | No | Yes | Path line on the ground |
| Meta | Yes | No | Blood splatter on screen |

Evidence (FPS study, Peacocke et al. 2018):
- Health: HUD worked best.
- Ammo: diegetic/spatial worked best.
- Weapon: HUD icon + the visible weapon together.
- Navigation: spatial path line best; mini-map close.
Rule: diegetic for immersion, HUD for critical info.

## Layout rules
- Every screen has a priority order. Make it
  deliberate. Critical info goes where the eye lands.
- HUD elements near screen edges; keep the center
  clear for action.
- Progressive disclosure: show advanced info only
  when needed.
- Respect safe areas (TV overscan, phone notches).
- Test text size on the smallest target screen.
- UI needs juice too: responsive buttons feel polished.

## Accessibility baseline
- Remappable controls, subtitles, text size options.
- Don't rely on color alone.
- Toggles for screen shake and flashing.

## Platform conventions
- Copy what top games in the genre do. Familiar UI
  means less to teach (Roblox design docs).
- Design for streamers: an option to hide the UI
  (Brookhaven's "Creator Cam" on Roblox).

## Quick UI audit
1. Can a new player say what each HUD element means?
2. Does every input give feedback within ~100 ms?
3. Can they reach the main action in 1-2 taps/clicks?
4. Is the shop/menu easy to enter AND leave?
5. Test with 5 people; watch, don't explain.

## GameGene joseki slugs (if connected)
put-causes-where-players-can-see, imply-dont-simulate,
information-horizon, guide-by-landmarks-not-waypoints
Struggle: cannot-read-cause-and-effect
