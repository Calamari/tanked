--!strict
-- Keeps each player's tank build. The build lives as JSON in the player attribute "TankBuild",
-- so every script (and later the battle) can read it. Clients only ask for changes.
local HttpService = game:GetService("HttpService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local shared_ = ReplicatedStorage:WaitForChild("Garage")
local TankBuild = require(shared_.TankBuild)
local setPart = shared_.SetPart :: RemoteEvent

local builds: { [Player]: TankBuild.Build } = {}

local function store(player: Player, build: TankBuild.Build)
	builds[player] = build
	player:SetAttribute("TankBuild", HttpService:JSONEncode(build))
end

local function onCharacter(player: Player, character: Model)
	local humanoid = character:WaitForChild("Humanoid", 10)
	local backpack = player:WaitForChild("Backpack", 10)
	local wrench = backpack and backpack:WaitForChild("Wrench", 10)
	if humanoid and humanoid:IsA("Humanoid") and wrench and wrench:IsA("Tool") then
		humanoid:EquipTool(wrench)
	end
end

local function onPlayer(player: Player)
	store(player, table.clone(TankBuild.DEFAULT))
	player.CharacterAdded:Connect(function(character)
		onCharacter(player, character)
	end)
	if player.Character then
		onCharacter(player, player.Character)
	end
end

setPart.OnServerEvent:Connect(function(player: Player, slotId: unknown, partName: unknown)
	local build = builds[player]
	if not build or type(slotId) ~= "string" or (partName ~= nil and type(partName) ~= "string") then
		return
	end
	local changed = TankBuild.set(build, slotId, partName :: string?)
	if changed then
		store(player, changed)
	end
end)

Players.PlayerAdded:Connect(onPlayer)
Players.PlayerRemoving:Connect(function(player)
	builds[player] = nil
end)
for _, player in Players:GetPlayers() do
	task.spawn(onPlayer, player)
end
