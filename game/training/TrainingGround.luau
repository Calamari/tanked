-- Where the training ground is, and everything that stands on it: the desert town from DesertMap, and the open field
-- with scarecrows and crates. The field lies beyond the town, so all of the town's outskirts behind FIELD_FROM
-- move back by FIELD_LENGTH. The sand itself is saved in the place, see tools/training_terrain.luau.
local PhysicsService = game:GetService("PhysicsService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local TrainingGround = {}

TrainingGround.ORIGIN = Vector3.new(0, 0, 3000) -- town centre, far enough from the garage not to be seen
TrainingGround.FIELD_FROM = 268
TrainingGround.FIELD_LENGTH = 440

local TARGET_BACK = 15 -- seconds until a shot scarecrow or crate stack is back
local TOWN_BACK = 180 -- the same for everything in the town

local PER_ROW = 13

-- Tanks start between the town and the field, and look at the field. The first ones stand in the middle.
function TrainingGround.spawn(index: number): CFrame
	local column = (index - 1) % PER_ROW + 1
	local row = (index - 1) // PER_ROW
	local side = column // 2 * (if column % 2 == 0 then 1 else -1)
	local at = TrainingGround.ORIGIN + Vector3.new(side * 24, 0.5, 290 + row * 42)
	return CFrame.new(at) * CFrame.Angles(0, math.pi, 0)
end

-- The tank to shoot at stands on the field to the right of the first scarecrows and looks at the starting tanks.
function TrainingGround.target(): CFrame
	local at = TrainingGround.ORIGIN + Vector3.new(-48, 0, 385)
	local params = RaycastParams.new()
	params.IgnoreWater = true
	params.FilterType = Enum.RaycastFilterType.Include
	params.FilterDescendantsInstances = { workspace.Terrain }
	local hit = workspace:Raycast(at + Vector3.new(0, 60, 0), Vector3.new(0, -120, 0), params)
	return CFrame.new(if hit then hit.Position else at)
end

-- Somewhere a supply crate may come down: mostly on the field, sometimes in the town.
function TrainingGround.drop(): Vector3
	local onField = math.random() < 0.7
	local z = if onField then math.random(330, 660) else math.random(-150, 250)
	return TrainingGround.ORIGIN + Vector3.new(math.random(-150, 150), 0, z)
end

-- Nothing breakable is solid for tanks. The server breaks it as they drive in and slows them down. If it were solid,
-- the driver's own client would stop dead at every scarecrow, because it only hears later that it broke.
-- Shells still hit it. They only pass through small debris, see Destruction.
function TrainingGround.setUpCollisions(kit: Instance)
	for _, group in { "Breakable", "Shells", "Blown" } do
		if not PhysicsService:IsCollisionGroupRegistered(group) then
			PhysicsService:RegisterCollisionGroup(group)
		end
	end
	PhysicsService:CollisionGroupSetCollidable("Breakable", "Tanks", false)
	PhysicsService:CollisionGroupSetCollidable("Breakable", "Blown", false)
	PhysicsService:CollisionGroupSetCollidable("Shells", "Debris", false)
	for _, part in kit:GetDescendants() do
		if part:IsA("BasePart") then
			part.CollisionGroup = "Breakable"
		end
	end
end

function TrainingGround.build(): Folder
	local MapBuilder = require(script.Parent.MapBuilder)
	local Map = require(script.Parent.DesertMap)
	local kit = ReplicatedStorage:WaitForChild("DesertKit")
	TrainingGround.setUpCollisions(kit)
	local ground = Instance.new("Folder")
	ground.Name = "TrainingGround"
	ground.Parent = workspace

	local origin = CFrame.new(TrainingGround.ORIGIN)
	MapBuilder.training(kit, ground, origin * CFrame.new(0, 0, 305), TARGET_BACK)
	local town = Instance.new("Folder")
	town.Name = "Town"
	town.Parent = ground
	for i, item in Map.items do
		local z = item[4]
		if z > TrainingGround.FIELD_FROM then
			z += TrainingGround.FIELD_LENGTH
		end
		local cf = origin * CFrame.new(item[2], item[3], z) * CFrame.Angles(0, math.rad(item[5]), 0)
		MapBuilder.place(kit, town, item[1], cf, TOWN_BACK)
		if i % 10 == 0 then
			task.wait()
		end
	end
	return ground
end

return TrainingGround
