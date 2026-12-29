--!strict
-- Supply crates that come down on a parachute where people are fighting. Whoever drives there first gets what is inside.
-- A crate is only data here: a Configuration in workspace.SupplyCrates. SupplyClient draws it, so it is seen from
-- everywhere, however far away it is.
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local TankFactory = require(script.Parent.TankFactory)
local Progress = require(script.Parent.Parent.Progress)
local garage = ReplicatedStorage:WaitForChild("Garage")
local TechTree = require(garage.TechTree)

local FIRST = { 12, 22 } -- seconds until the first crate, once somebody is there
local EVERY = { 40, 70 }
local AT_ONCE, PER_TANKS = 2, 4 -- crates on one ground at the same time, and one more for every so many tanks
local FALL_TIME = 14
local STAYS = 100 -- seconds on the ground
local REACH = 4 -- studs around the tank
local FAR = 60 -- a crate comes down at least so far from every tank, so that somebody has to drive
local CLEAR = 9 -- free space around it

-- What is inside. Scrap is always in it.
local SCRAP = { 40, 80 }
local REPAIR = 0.35 -- share of the full health
local RESEARCH_CHANCE, RESEARCH_SHARE = 0.4, 0.2 -- of the price of one part the player can work on

type Ground = { drop: () -> Vector3 }
type Driver = { ground: string, rig: TankFactory.Rig }
type Crate = { item: Configuration, ground: string, spot: Vector3, landsAt: number }

local SupplyDrops = {}

local crates: { Crate } = {}
local nextAt: { [string]: number } = {} -- by ground

local folder = Instance.new("Folder")
folder.Name = "SupplyCrates"
folder.Parent = workspace

local function between(range: { number }): number
	return range[1] + math.random() * (range[2] - range[1])
end

-- Open ground: not on a roof, not in water, nothing around it.
local function findSpot(ground: Ground, tanks: { Driver }): Vector3?
	for _ = 1, 25 do
		local at = ground.drop()
		local hit = workspace:Raycast(at + Vector3.new(0, 150, 0), Vector3.new(0, -300, 0))
		if not hit or hit.Instance ~= workspace.Terrain or hit.Material == Enum.Material.Water or hit.Normal.Y < 0.9 then
			continue
		end
		local params = OverlapParams.new()
		params.FilterDescendantsInstances = { workspace.Terrain }
		if #workspace:GetPartBoundsInRadius(hit.Position, CLEAR, params) > 0 then
			continue
		end
		local near = false
		for _, driver in tanks do
			near = near or (driver.rig.chassis.Position - hit.Position).Magnitude < FAR
		end
		if not near then
			return hit.Position
		end
	end
	return nil
end

function SupplyDrops.drop(ground: string, spot: Vector3)
	local landsAt = workspace:GetServerTimeNow() + FALL_TIME
	local item = Instance.new("Configuration")
	item.Name = "SupplyCrate"
	item:SetAttribute("Spot", spot)
	item:SetAttribute("LandsAt", landsAt)
	item.Parent = folder
	table.insert(crates, { item = item, ground = ground, spot = spot, landsAt = landsAt })
end

function SupplyDrops.clear(ground: string)
	nextAt[ground] = nil
	for i = #crates, 1, -1 do
		if crates[i].ground == ground then
			crates[i].item:Destroy()
			table.remove(crates, i)
		end
	end
end

local function reaches(rig: TankFactory.Rig, spot: Vector3): boolean
	local from = (rig.chassis.CFrame * rig.boxCenter):PointToObjectSpace(spot)
	local half = rig.boxSize / 2 + Vector3.new(REACH, REACH * 2, REACH)
	return math.abs(from.X) <= half.X and math.abs(from.Y) <= half.Y and math.abs(from.Z) <= half.Z
end

local function open(player: Player, rig: TankFactory.Rig, repair: (TankFactory.Rig, number) -> number)
	Progress.addScrap(player, math.round(between(SCRAP)))
	local mended = repair(rig, REPAIR)
	if mended >= 1 then
		garage.Reward:FireClient(player, "repair", nil, math.round(mended))
	end
	if math.random() < RESEARCH_CHANCE then
		local id = Progress.randomGoal(player)
		if id then
			Progress.addResearch(player, id, TechTree.nodes[id].cost * RESEARCH_SHARE)
		end
	end
end

function SupplyDrops.step(
	drivers: { [Player]: Driver },
	grounds: { [string]: Ground },
	repair: (TankFactory.Rig, number) -> number
)
	local now = workspace:GetServerTimeNow()
	for i = #crates, 1, -1 do
		local crate = crates[i]
		if now > crate.landsAt + STAYS then
			crate.item:Destroy()
			table.remove(crates, i)
		elseif now >= crate.landsAt then
			for player, driver in drivers do
				if driver.ground == crate.ground and not driver.rig.chassis.Anchored and reaches(driver.rig, crate.spot) then
					table.remove(crates, i)
					crate.item:SetAttribute("Taken", true) -- the clients show it, then it goes
					task.delay(1, crate.item.Destroy, crate.item)
					open(player, driver.rig, repair)
					break
				end
			end
		end
	end

	local there: { [string]: { Driver } } = {}
	for _, driver in drivers do
		there[driver.ground] = there[driver.ground] or {}
		table.insert(there[driver.ground], driver)
	end
	for name, ground in grounds do
		local tanks = there[name]
		if not tanks then
			nextAt[name] = nil
			continue
		end
		nextAt[name] = nextAt[name] or now + between(FIRST)
		if now >= nextAt[name] then
			nextAt[name] = now + between(EVERY)
			local count = 0
			for _, crate in crates do
				count += if crate.ground == name then 1 else 0
			end
			if count < AT_ONCE + #tanks // PER_TANKS then
				local spot = findSpot(ground, tanks)
				if spot then
					SupplyDrops.drop(name, spot)
				end
			end
		end
	end
end

return SupplyDrops
