-- The French village as a second place to drive to. It has the same functions as TrainingGround.
-- The ground itself is saved in the place, see tools/village_terrain.luau.
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TrainingGround = require(script.Parent.TrainingGround)

local VillageGround = {}

VillageGround.ORIGIN = Vector3.new(0, 0, -3000) -- the middle of the village, behind the garage

local BACK = 180 -- seconds until something shot in the village is back
local ROW = 42 -- studs between two rows of starting tanks

-- The village can only be visited once its models are in the place.
function VillageGround.kit(): Instance?
	return ReplicatedStorage:FindFirstChild("VillageKit")
end

local function onGround(at: Vector3): Vector3
	local params = RaycastParams.new()
	params.IgnoreWater = true
	params.FilterType = Enum.RaycastFilterType.Include
	params.FilterDescendantsInstances = { workspace.Terrain }
	local hit = workspace:Raycast(at + Vector3.new(0, 80, 0), Vector3.new(0, -160, 0), params)
	return if hit then hit.Position else at
end

-- The map has two sides with a few starting points each. Tanks take turns, so opponents start on opposite sides.
function VillageGround.spawn(index: number): CFrame
	local sides = require(script.Parent.VillageMap).spawns
	local side = sides[(index - 1) % #sides + 1]
	local n = (index - 1) // #sides
	local point = side[({ 2, 1, 3 })[n % #side + 1]]
	local out = math.sign(point[3])
	local at = onGround(VillageGround.ORIGIN + Vector3.new(point[1], 0, point[3] + out * ROW * (n // #side)))
	return CFrame.new(at + Vector3.new(0, 0.5, 0)) * CFrame.Angles(0, if out < 0 then math.pi else 0, 0)
end

-- The tank to shoot at stands on the road into the village and looks at the first starting tanks.
function VillageGround.target(): CFrame
	return CFrame.new(onGround(VillageGround.ORIGIN + Vector3.new(0, 0, -175)))
end

function VillageGround.drop(): Vector3
	return VillageGround.ORIGIN + Vector3.new(math.random(-190, 190), 0, math.random(-260, 260))
end

function VillageGround.build(): Folder
	local kit = VillageGround.kit() :: Instance
	TrainingGround.setUpCollisions(kit)
	-- Tanks drive on the bridges, so those are solid for them. A shot piece of a bridge becomes debris like any other.
	for _, part in (kit:FindFirstChild("StoneBridge") :: Instance):GetDescendants() do
		if part:IsA("BasePart") and (part.Name:find("_Intact$") or part:GetAttribute("Deck")) then
			part.CollisionGroup = "Default"
		end
	end
	local MapBuilder = require(script.Parent.MapBuilder)
	return MapBuilder.build(kit, workspace, "Village", CFrame.new(VillageGround.ORIGIN), BACK)
end

return VillageGround
