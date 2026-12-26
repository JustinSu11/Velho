---
name: "roblox-ui-creation"
description: "Design and build a Roblox game screen (shop, HUD, menu) the way top Roblox games do: research, named principles, design-first canvas, approval, then Luau build and checks."
---

# Roblox UI creation

Use for any new Roblox screen or a change to how one looks. Every screen is designed first, then built. Never start a new look in code.

## 1. Research (taste work starts with references)
- Study the TOP-EARNING and TOP-PLAYED Roblox games (look up the current charts, don't name games from memory), not only your own genre. Use total revenue to pick what to copy, and copy the patterns they share, not one game.
- Write down what they share: tab layout, where Buy sits, the price display, rarity colors, timers and tags, the new-item dot, the purchase moment.
- Cite the sources. If you couldn't play a game, say so.
- **Pick a theme from the game's own map.** Take a screenshot of the world and pull about 3 colors from it, plus one surface texture players already see on the builds (such as studs), and use them on panels and buttons. The colors and texture must come from this game's screenshot, never from another game or an earlier screen.
- If a theme color is also the main action color, keep that color off panels and headers so the main action still stands out.

## 2. Back every choice with a named principle, never "my reading"
First write what this screen is for and its one main action. Use only the principles that fit it. The selling ones (rarity, anchoring, purchase reveal) are for shops, not for a HUD, a settings menu or a lobby.
- **Isolation effect:** one saturated color is used only for this screen's main action. Everything else stays muted.
- **Color meaning:** green means go or buy, red means can't or urgent (a price you can't pay turns red), gold or purple means premium.
- **Rarity tiers that get louder:** low grades are flat, mid grades get a gradient, high grades glow, the top grades glow with a moving shine.
- **Hierarchy:** read order is item, then price, then button.
- **Fitts's law:** big buttons in the same thumb-reachable spot on every screen.
- **Hick's law:** few choices first. Show about 5 at once and put the rest behind tabs.
- **Anchoring and scarcity:** old prices, discount tags and countdown timers, only when they are true (the item really cost that, the offer really ends). Never add one for looks.
- **Feedback:** every purchase ends on a reveal ("You got", spinning item, light rays, a pop-in) with a next step that uses the item in this game.
- **New-item dot:** a red dot on a tab or button with something new.
- **Button depth:** every main button has a darker bottom edge that disappears when pressed, so it feels physical (build steps in section 4).
- **One icon style:** all icons share the same thick outline, the same lighting and the same amount of space around them. Redo any icon with thin lines, no outline or too much detail. Never mix sets.

## 3. Design first, at phone and PC size
- Make a canvas (Claude Design artifact type) or Figma frames at PC 1280x720 and sideways phone 844x390 for every screen and every state it has (empty, locked, can't afford, result).
- Generate the frames from a script (a Python generator writing .dc.html artboards) so they're easy to redo. Use placeholder glyphs where 3D models will go. Show unset Robux prices and discounts as [PRICE] and [X]%. Never invent them.
- Run a look-check: text contrast at least 4.5:1 (put red prices on a dark pill), no empty areas, nothing cut off on the phone frame.
- **Squint test:** shrink or blur the frame until text is unreadable and note what you see first. It must be the item, then the main button. If the close X stands out before the item, tone down the X and brighten the item. Keep the X easy to find and tap.
- **Icon row test:** put every icon side by side at in-game size. Any that looks like it came from another set gets redone.
- Save a picture of each frame in the repo (for example docs/screens/), so other agents and people can see it.
- Show the person. Build nothing in game until they approve.

## 4. Build it in Luau to match the frames
- Put the screen's look in one theme module (such as ShopUi.luau) with the same API as the existing UI module (colors, fonts, button, tint, item, cards, tabs, window, stat...). Screens then swap one require line, and the rest of the game keeps its own look.
- Roblox approximations of CSS:
  - gradients: UIGradient on a white background
  - thick outlines: UIStroke with ApplyStrokeMode Border, 3px dark
  - rounded corners: UICorner (999 makes a pill)
  - outlined text: TextStroke
  - glow: color the card's stroke in its grade color
  - shine: a white band with a UIGradient whose Offset tweens forever
  - light rays: thin rotated frames with fading UIGradients, turned in PreRender
  - a radial glow: a round frame with a transparency gradient
  - the pop-in: UIScale tweened with Back easing
- Button depth: duplicate the button face, darken the copy, slide it down a few pixels behind the face. On press, move the face down until the edge disappears, and move it back on release. Start with a 5px edge at about 45% brightness, then adjust by eye:

```lua
local TweenService = game:GetService("TweenService")
local EDGE = 5 -- px of visible edge
local INFO = TweenInfo.new(0.08, Enum.EasingStyle.Quad)

-- button: a transparent TextButton with Text = ""
-- face: a Frame inside it (label and icon go in face)
local function addDepth(button: TextButton, face: Frame)
	button.AutoButtonColor = false
	face.Size = UDim2.new(1, 0, 1, -EDGE)
	face.Position = UDim2.new()
	face.ZIndex = 2

	local edge = Instance.new("Frame")
	edge.Name = "Edge"
	edge.Size = face.Size
	edge.Position = UDim2.fromOffset(0, EDGE)
	edge.BackgroundColor3 =
		face.BackgroundColor3:Lerp(Color3.new(), 0.55)
	edge.BorderSizePixel = 0
	edge.ZIndex = 1
	local corner = face:FindFirstChildOfClass("UICorner")
	if corner then
		corner:Clone().Parent = edge
	end
	edge.Parent = button

	local function move(y: number)
		TweenService:Create(face, INFO, {
			Position = UDim2.fromOffset(0, y),
		}):Play()
	end
	local function isPress(input: InputObject)
		return input.UserInputType == Enum.UserInputType.MouseButton1
			or input.UserInputType == Enum.UserInputType.Touch
			or input.KeyCode == Enum.KeyCode.ButtonA
	end
	button.InputBegan:Connect(function(input)
		if isPress(input) then move(EDGE) end
	end)
	button.InputEnded:Connect(function(input)
		if isPress(input) then move(0) end
	end)
	button.MouseLeave:Connect(function() move(0) end)
end
```

- If the face gets its color from a UIGradient on white, set the edge color by hand to a dark shade of that gradient. Darkening white only gives gray.
- Put addDepth in the theme module so every button gets the same edge and press speed. Run the purchase request from button.Activated, not from the press animation.
- Code builds layout, text and anything that changes (prices, timers). Art can come in later as uploaded 9-slice images, with no text baked into them.
- Fonts: FredokaOne is an Enum.Font. Montserrat's Enum is retired, so use Font.fromName("Montserrat", weight).
- Never put a child outside an AutomaticSize parent (such as a dot on a tab corner), because it grows the parent. Give that parent a fixed size.
- Real 3D models go in ViewportFrames where the design had placeholders. A page about one item gives its model the biggest area.
- The server still decides every purchase. The client only asks, then shows the reveal when the purchase or the attribute confirms it.
- Track every new screen in the analytics plan.

## 5. Check before calling it done
- Run the repo's full check (type check, format, lint, build, tests). Selene flags UDim2.new calls that set only scale or only offset: use fromScale or fromOffset.
- Run the game-ui-checks skill: overlap, alignment, layering, text size on phone, tablet, PC and console, and consistent open and close timing.
- Playtest in Studio's device emulator. If you can't, say so in the PR and ask whoever can.
- Open the PR with a link to the design, what was built, what wasn't built yet and why, and any detail you chose yourself.

## Source
Theme from the map, button depth, consistent icons and the squint test come from @oddblockstudios (TikTok), "good ui for your roblox game". The Luau code, pixel and brightness values were added when writing this skill.