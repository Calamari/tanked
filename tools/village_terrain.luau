-- Builds the grass, roads, stream bed and craters of the village and the invisible walls around it. They are saved in
-- the place. Run it in Studio's command bar (edit mode), again only after the ground in VillageMap has changed.
local training = game:GetService("ServerScriptService").Training:Clone() -- a copy, because Studio keeps old versions of required modules
local MapBuilder = require(training.MapBuilder)
local Ground = require(training.VillageGround)

MapBuilder.terrain("Village", Ground.ORIGIN)

-- a slow, slightly muddy brook. These settings count for all water in the place.
local terrain = workspace.Terrain
terrain.WaterColor = Color3.fromRGB(48, 73, 56)
terrain.WaterTransparency = 0.66
terrain.WaterReflectance = 0.35
terrain.WaterWaveSize = 0.06
terrain.WaterWaveSpeed = 7

local old = workspace:FindFirstChild("VillageBorder")
if old then
	old:Destroy()
end
local border = Instance.new("Folder")
border.Name = "VillageBorder"
local edge = math.floor(MapBuilder.maps.Village.terrain.half / 4) * 4 - 20
for _, side in { Vector3.xAxis, -Vector3.xAxis, Vector3.zAxis, -Vector3.zAxis } do
	local part = Instance.new("Part")
	part.Name = "Wall"
	part.Anchored = true
	part.CanQuery, part.CanTouch, part.CastShadow = false, false, false
	part.Transparency = 1
	part.Size = if side.X ~= 0 then Vector3.new(4, 200, edge * 2) else Vector3.new(edge * 2, 200, 4)
	part.Position = Ground.ORIGIN + side * edge + Vector3.new(0, 80, 0)
	part.Parent = border
end
border.Parent = workspace

game:GetService("ChangeHistoryService"):SetWaypoint("Build village terrain")
return "village terrain done"
