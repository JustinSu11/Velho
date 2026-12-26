-- Remotes, all in ReplicatedStorage.Net:
--   Room  (server to player, in order) first argument says what it is:
--     "room"   info, cells     a new room, see roomInfo below
--     "cells"  buffer          cells that changed (Sync)
--     "events" list            what World:step returned
--     "loot"   info            floor cleared: time, bonus, best, spells to pick from (choices)
--                              and the checkpoint you can return from, if any
--     "gear"   wands, bag      the server's version of your wands
--     "noEdit" down            your wands can't open now, because this player is down (or nil)
--     "door"   next            { floor, kind, reward } behind the door
--     "atDoor" here, needed    how many players stand at it
--     "home"   floor           you returned, and would start on this floor
--     "over"   returned, floor, start   the climb ended on floor, the next begins on start
--     "full"                   no place left, you join when someone leaves
--   Snap  (server to player, may get lost) where everyone is (Snap)
--   Aim   (player to server, may get lost) room, look direction, held, clicks, wand, who you're reviving
--   Act   (player to server, in order) "hello", "pick" i, "edit", "gear" wands bag,
--         "climb" keepGoing, "again", "stress"
-- This is the only place that receives messages from players. It checks their shape,
-- and the server script checks whether the player may do it.
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local folder = Instance.new("Folder")
folder.Name = "Net"
local function remote(class: string, name: string): any
	local r = Instance.new(class)
	r.Name = name
	r.Parent = folder
	return r
end

local Net = {
	toRoom = remote("RemoteEvent", "Room"),
	toSnap = remote("UnreliableRemoteEvent", "Snap"),
	-- The server script replaces these two.
	onAct = function(_player: Player, _what: string, _a: any, _b: any) end,
	onAim = function(_player: Player, _room: number, _aim: any) end,
}

remote("RemoteEvent", "Act").OnServerEvent:Connect(function(player: Player, what: unknown, a: any, b: any)
	if type(what) == "string" then
		Net.onAct(player, what, a, b)
	end
end)

remote("UnreliableRemoteEvent", "Aim").OnServerEvent:Connect(
	function(player: Player, room: unknown, look: unknown, held: unknown, clicks: unknown, active: any, reviving: any)
		if type(room) ~= "number" or typeof(look) ~= "Vector3" or type(clicks) ~= "number" then
			return
		end
		Net.onAim(player, room, {
			dx = look.X,
			dy = look.Y,
			dz = look.Z,
			active = active,
			held = held == true,
			clicks = clicks,
			room = room,
			reviving = reviving,
		})
	end
)

folder.Parent = ReplicatedStorage
return Net
