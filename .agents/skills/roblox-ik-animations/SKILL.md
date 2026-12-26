---
name: "roblox-ik-animations"
description: "Add inverse kinematics (IKControl) to Roblox characters: feet plant on uneven ground, head looks at nearby objects, hands grab items. Use to make Roblox animations feel less stiff."
---

# Roblox IK Animations

Idea (from the video): the game picks where the
hand or foot needs to go, then bends the body to
get it there. Characters react to the world
instead of playing the same stiff animation.

Three upgrades:
1. Feet land on uneven ground
2. Head turns to look at things
3. Hands actually grab items

## Tool

Roblox `IKControl`, parented to the Humanoid.
Key props: Type (Transform, Position, Rotation,
LookAt), ChainRoot, EndEffector, Target, Pole,
Weight, SmoothTime, Priority, Enabled.
Check the docs page before coding; the API moves:
create.roblox.com/docs/reference/engine/classes/IKControl

Assume R15. Run it in a LocalScript on the
player's own character (smooth, no network lag).

## Steps

1. **Feet** (one IKControl per foot)
   - Type Position, ChainRoot = UpperLeg,
     EndEffector = Foot.
   - Target = an Attachment in workspace.
   - Every Heartbeat: raycast down from the
     foot (exclude the character), move the
     target to the hit point.
   - Weight 0 while jumping/falling or running
     fast; 1 when standing or walking slowly.
   - Add a Pole in front of the knee so knees
     don't bend backwards.
2. **Head**
   - Type LookAt, ChainRoot = UpperTorso,
     EndEffector = Head.
   - Target = nearest part tagged `LookTarget`
     (CollectionService) within ~15 studs.
   - Only look if the target is in front
     (dot product of look vector > 0), else
     Weight 0. Fade weight, don't snap.
3. **Hands**
   - Type Position, ChainRoot = UpperArm,
     EndEffector = Hand.
   - Target = a `GripPoint` Attachment on the
     item's handle.
   - Enable on interact (e.g. ProximityPrompt
     Triggered); fade Weight 0 -> 1, hold,
     back to 0.
4. **Test** in Studio on a rock pile, a slope
   and stairs. Pass if feet don't sink or float,
   the head never twists more than looks
   natural, and hands meet the handle. Take
   before/after screenshots.

## Feet starter (Luau)

LocalScript in StarterCharacterScripts.

```lua
local RS = game:GetService("RunService")
local char = script.Parent
local hum = char:WaitForChild("Humanoid")
local params = RaycastParams.new()
params.FilterDescendantsInstances = {char}
params.FilterType = Enum.RaycastFilterType.Exclude

local function footIK(side)
  local foot = char:WaitForChild(side .. "Foot")
  local target = Instance.new("Attachment")
  target.Parent = workspace.Terrain
  local ik = Instance.new("IKControl")
  ik.Type = Enum.IKControlType.Position
  ik.ChainRoot = char:WaitForChild(side .. "UpperLeg")
  ik.EndEffector = foot
  ik.Target = target
  ik.Parent = hum
  return {ik = ik, foot = foot, target = target}
end

local feet = {footIK("Left"), footIK("Right")}

RS.Heartbeat:Connect(function()
  local grounded =
    hum.FloorMaterial ~= Enum.Material.Air
  for _, f in feet do
    local hit = workspace:Raycast(
      f.foot.Position + Vector3.new(0, 2, 0),
      Vector3.new(0, -4, 0), params)
    if hit and grounded then
      f.target.WorldPosition = hit.Position
        + Vector3.new(0, f.foot.Size.Y / 2, 0)
      f.ik.Weight = 1
    else
      f.ik.Weight = 0
    end
  end
end)
```

Head and hands follow the same pattern with the
Type, ChainRoot and Target from the steps.

## Source

TikTok @momentumcash, "Make Your Game Feel Like
GTA 6 (10/10 method)" (~19 s tip). Video gives
the idea and the 3 effects only; the IKControl
setup, steps and code are added here.