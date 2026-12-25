-- Ground to stand on while each player's game builds the dungeon around them.
-- This first build is solo: everything else runs on the player's own device.
local Config = require(game:GetService("ReplicatedStorage"):WaitForChild("Game"):WaitForChild("Config"))
local X, Z = Config.ROOM_X, Config.ROOM_Z

local ground = Instance.new("Part")
ground.Name = "Ground"
ground.Size = Vector3.new(X + 8, 1, Z + 8)
ground.Position = Vector3.new(1 + X / 2, 0.5, 1 + Z / 2)
ground.Anchored = true
ground.Color = Color3.fromRGB(70, 68, 80)
ground.Material = Enum.Material.Slate
ground.Parent = workspace

local spawnPoint = Instance.new("SpawnLocation")
spawnPoint.Size = Vector3.new(4, 0.2, 4)
spawnPoint.Position = Vector3.new(1 + X / 2, 1.1, 5)
spawnPoint.Anchored = true
spawnPoint.CanCollide = false
spawnPoint.Transparency = 1
spawnPoint.Duration = 0
spawnPoint.Parent = workspace
