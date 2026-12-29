--!strict
-- What each player has earned: scrap, research and the tank they built. Saved on Roblox.
-- The game reads and changes it here, in memory. The player attributes "Scrap", "Research", "TankBuild" and
-- "ProgressSaved" show it to the clients.
local DataStoreService = game:GetService("DataStoreService")
local HttpService = game:GetService("HttpService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local ServerScriptService = game:GetService("ServerScriptService")

local garage = ReplicatedStorage:WaitForChild("Garage")
local TankBuild = require(garage.TankBuild)
local TechTree = require(garage.TechTree)

local STORE = "Progress"
local SAVE_EVERY = 120
local WAIT_TRIES, WAIT = 6, 4 -- so long the server the player came from has time to finish saving
local TRIES = 5

type Data = { scrap: number, research: TechTree.Research, build: TankBuild.Build }
type Lock = { id: string } -- the server that has this player at the moment
type Profile = {
	data: Data,
	fraction: number, -- of a scrap, earned but not paid out yet
	safe: boolean, -- false: loading failed, so nothing of this session may be written
}

local Progress = {}

local server = HttpService:GenerateGUID(false)
local profiles: { [Player]: Profile } = {}
local writing: { [number]: boolean } = {} -- by user id, so that writes of one player stay in order
local open = 0 -- saves under way
local store: DataStore? = nil
pcall(function()
	store = DataStoreService:GetDataStore(STORE)
end)

-- For trying things out: set the attribute UnlockAll on ServerScriptService to get every part. Works only in Studio.
local function unlockAll(): boolean
	return RunService:IsStudio() and ServerScriptService:GetAttribute("UnlockAll") == true
end

local function key(userId: number): string
	return "User_" .. userId
end

-- Runs one UpdateAsync, again if Roblox has a hiccup. Returns whether it worked.
local function update(userId: number, change: (any) -> any): (boolean, string?)
	local target = store
	if not target then
		return false, "no data store"
	end
	while writing[userId] do
		task.wait(0.1)
	end
	writing[userId] = true
	local ok, problem = false, nil
	for try = 1, if RunService:IsStudio() then 1 else TRIES do
		if try > 1 then
			task.wait(2 ^ (try - 2) * (1 + math.random()))
		end
		local worked, message = pcall(function()
			target:UpdateAsync(key(userId), function(old)
				local new = change(old)
				if new == nil then
					return nil -- leaves it as it is
				end
				return new, { userId }
			end)
		end)
		ok, problem = worked, if worked then nil else tostring(message)
		if ok then
			break
		end
	end
	writing[userId] = nil
	return ok, problem
end

local function whole(value: any, most: number): number
	return if type(value) == "number" and value == value then math.clamp(math.floor(value), 0, most) else 0
end

-- Saved data may come from an older version of the game, with other parts and prices.
local function clean(saved: any): Data
	local research: TechTree.Research = {}
	local old = if type(saved) == "table" and type(saved.research) == "table" then saved.research else {}
	for id, node in TechTree.nodes do
		if old[id] == true then
			research[id] = true
		elseif node.cost > 0 and type(old[id]) == "number" then
			local points = whole(old[id], node.cost)
			research[id] = if points >= node.cost then true elseif points > 0 then points else nil :: any
		end
	end
	local build: TankBuild.Build = table.clone(TankBuild.DEFAULT)
	if type(saved) == "table" and type(saved.build) == "table" then
		build = TankBuild.clean(saved.build, function(part)
			return TechTree.owns(research, part)
		end) or build
	end
	return { scrap = whole(if type(saved) == "table" then saved.scrap else 0, 1e9), research = research, build = build }
end

local function show(player: Player, profile: Profile)
	local data = profile.data
	player:SetAttribute("Scrap", data.scrap)
	local research = data.research
	if unlockAll() then
		research = {}
		for id in TechTree.nodes do
			research[id] = true
		end
	end
	local json = HttpService:JSONEncode(research)
	player:SetAttribute("Research", if json == "[]" then "{}" else json)
	player:SetAttribute("TankBuild", HttpService:JSONEncode(data.build))
end

local function save(player: Player, profile: Profile, release: boolean)
	if not profile.safe then
		return
	end
	open += 1
	local data = profile.data
	local ok, problem = update(player.UserId, function(old)
		local lock: Lock? = old and old.lock
		if not lock or lock.id ~= server then
			profile.safe = false -- another server has taken over, or already finished after doing so
			return nil
		end
		return {
			scrap = data.scrap,
			research = data.research,
			build = data.build,
			lock = if release then nil else { id = server },
		}
	end)
	open -= 1
	if not ok then
		warn(`Could not save the progress of {player.UserId}: {problem}`)
	end
end

local function load(player: Player)
	local saved: any = nil
	local ok, problem, locked = false, nil :: string?, false
	-- The server the player just left may still be saving. Its lock is gone as soon as it is done. If the lock stays,
	-- that server has crashed and this one takes over.
	for try = 1, WAIT_TRIES do
		locked = false
		ok, problem = update(player.UserId, function(old)
			local lock: Lock? = old and old.lock
			if lock and lock.id ~= server and try < WAIT_TRIES then
				locked = true
				return nil
			end
			saved = old
			local new = if old then table.clone(old) else {}
			new.lock = { id = server }
			return new
		end)
		if not locked or not player.Parent then
			break
		end
		task.wait(WAIT)
	end
	local profile: Profile = { data = clean(saved), fraction = 0, safe = ok and not locked }
	if not player.Parent then
		save(player, profile, true) -- left while loading
		return
	end
	if not profile.safe then
		warn(`The progress of {player.UserId} can't be saved in this session: {problem or "in use on another server"}`)
		if RunService:IsStudio() then
			warn("In Studio, turn on Game Settings > Security > Enable Studio Access to API Services to test saving.")
		end
	end
	profiles[player] = profile
	player:SetAttribute("ProgressSaved", profile.safe)
	show(player, profile)
	task.wait(math.random() * SAVE_EVERY) -- so that servers don't all save at once
	while profiles[player] == profile do
		save(player, profile, false)
		player:SetAttribute("ProgressSaved", profile.safe)
		task.wait(SAVE_EVERY)
	end
end

local function leave(player: Player)
	local profile = profiles[player]
	profiles[player] = nil
	if profile then
		save(player, profile, true)
	end
end

function Progress.owns(player: Player, partName: string): boolean
	local profile = profiles[player]
	return unlockAll() or (profile ~= nil and TechTree.owns(profile.data.research, partName))
end

function Progress.build(player: Player): TankBuild.Build?
	local profile = profiles[player]
	return if profile then profile.data.build else nil
end

function Progress.setBuild(player: Player, build: TankBuild.Build)
	local profile = profiles[player]
	if profile then
		profile.data.build = build
		show(player, profile)
	end
end

function Progress.addScrap(player: Player, amount: number)
	local profile = profiles[player]
	if profile then
		local total = profile.fraction + amount
		local full = math.floor(total)
		profile.fraction = total - full
		if full > 0 then
			profile.data.scrap += full
			player:SetAttribute("Scrap", profile.data.scrap)
		end
	end
end

-- Returns how many points were still needed and are now added.
function Progress.addResearch(player: Player, id: string, amount: number): number
	local profile, node = profiles[player], TechTree.nodes[id]
	if not profile or not node or TechTree.unlocked(profile.data.research, id) then
		return 0
	end
	local research = profile.data.research
	local before = TechTree.points(research, id)
	local added = math.min(math.max(math.round(amount), 1), node.cost - before)
	local done = before + added >= node.cost
	research[id] = if done then true else before + added
	show(player, profile)
	garage.Reward:FireClient(player, if done then "unlocked" else "research", id, added)
	return added
end

-- Puts as much scrap into a node as the player has and the node still needs.
function Progress.spend(player: Player, id: string)
	local profile, node = profiles[player], TechTree.nodes[id]
	if not profile or not node then
		return
	end
	local data = profile.data
	if TechTree.unlocked(data.research, id) or not TechTree.open(data.research, id) then
		return
	end
	local amount = math.min(data.scrap, node.cost - TechTree.points(data.research, id))
	if amount > 0 then
		data.scrap -= amount
		Progress.addResearch(player, id, amount)
	end
end

-- A part the player could work on next, by chance. Nil if there is nothing left.
function Progress.randomGoal(player: Player): string?
	local profile = profiles[player]
	local goals = {}
	if profile then
		for _, id in TechTree.order do
			if not TechTree.unlocked(profile.data.research, id) and TechTree.open(profile.data.research, id) then
				table.insert(goals, id)
			end
		end
	end
	return if #goals > 0 then goals[math.random(#goals)] else nil
end

Players.PlayerAdded:Connect(load)
Players.PlayerRemoving:Connect(leave)
for _, player in Players:GetPlayers() do
	task.spawn(load, player)
end
garage.Research.OnServerEvent:Connect(function(player: Player, id: unknown)
	if type(id) == "string" then
		Progress.spend(player, id)
	end
end)
ServerScriptService:GetAttributeChangedSignal("UnlockAll"):Connect(function()
	for player, profile in profiles do
		show(player, profile)
	end
end)
game:BindToClose(function()
	for player in table.clone(profiles) do
		task.spawn(leave, player)
	end
	while open > 0 do
		task.wait()
	end
end)

return Progress
