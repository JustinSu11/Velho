---
name: "game-ui-checks"
description: "Run 6 checks on any game UI (Roblox or other): overlap, misalignment, layering, text size across devices, resolutions, and consistent animation timing. Use after building or changing a screen."
---

# Game UI checks

Run these after building or changing any screen. Check on screenshots, not from the code.

## The checks
1. **Overlap:** no element covers another by accident, at any screen size.
2. **Misalignment:** edges, centers and gaps line up. Same kind of element, same spacing.
3. **Layering:** the right thing is on top (ZIndex / DisplayOrder on Roblox). Popups over HUD, tooltips over popups, nothing hidden behind a panel.
4. **Text size on every platform:** readable on phone, tablet, PC and console. No clipped or overflowing text.
5. **Resolutions:** test small phone, large phone, tablet, 1080p and ultrawide. Use scale-based sizes and safe areas, not fixed pixels.
6. **Consistent timing:** every open, close, hover and press animation uses the same few durations and easing across the whole UI.

## How to run it
1. Take a screenshot of each screen at each test size (Roblox Studio: Device Emulator).
2. Go through checks 1 to 5 per screenshot. List each failure as: screen, size, element, what is wrong.
3. For check 6, list every tween duration and easing in the UI code. More than about 3 distinct durations is a failure.
4. Fix, then re-take only the screenshots that failed.

## Output
A pass/fail table: screen x check, with one line per failure.