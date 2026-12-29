--!strict
-- Changes each player's tank when their client asks for it. The tank itself is kept and saved by Progress,
-- which shows it to all scripts as JSON in the player attribute "TankBuild".
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local shared_ = ReplicatedStorage:WaitForChild("Garage")
local TankBuild = require(shared_.TankBuild)
local Progress = require(script.Parent.Progress)
local setPart = shared_.SetPart :: RemoteEvent

local function onCharacter(player: Player, character: Model)
	local humanoid = character:WaitForChild("Humanoid", 10)
	local backpack = player:WaitForChild("Backpack", 10)
	local wrench = backpack and backpack:WaitForChild("Wrench", 10)
	if humanoid and humanoid:IsA("Humanoid") and wrench and wrench:IsA("Tool") then
		humanoid:EquipTool(wrench)
	end
end

local function onPlayer(player: Player)
	player.CharacterAdded:Connect(function(character)
		onCharacter(player, character)
	end)
	if player.Character then
		onCharacter(player, player.Character)
	end
end

setPart.OnServerEvent:Connect(function(player: Player, slotId: unknown, partName: unknown)
	local build = Progress.build(player)
	if not build or type(slotId) ~= "string" or (partName ~= nil and type(partName) ~= "string") then
		return
	end
	if partName and not Progress.owns(player, partName :: string) then
		return
	end
	local changed = TankBuild.set(build, slotId, partName :: string?)
	if changed then
		Progress.setBuild(player, changed)
	end
end)

Players.PlayerAdded:Connect(onPlayer)
for _, player in Players:GetPlayers() do
	task.spawn(onPlayer, player)
end
