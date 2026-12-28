-- Fills ReplicatedStorage.DesertKit with the uploaded desert models. Run it in Studio's command bar (edit mode).
-- After changing a model: upload its .glb again (assetType Model) and put the new id here.
-- The importer turns models by 180 degrees around Y. Every chunk is checked against DesertCatalog. The one mesh
-- that is no chunk is the whole, undamaged model.
local ASSETS = {
	Amphorae = 71501808950920,
	Bush_Dry = 138907793437150,
	Cart = 114924464938475,
	ClockTower = 76396683573999,
	CrateStack_Pyramid = 91197303383461,
	CrateStack_Small = 124642986648984,
	CrateStack_Tall = 98377541419538,
	Crates = 123696850770015,
	House_Dome = 97850903847473,
	House_Large = 139305758264301,
	House_Small = 116338828268433,
	Market_Arcade = 104395803093115,
	Market_Gate = 77305742756678,
	Obelisk = 101460500333847,
	Palm_Short = 126689425740614,
	Palm_Tall = 139775208315236,
	Palm_Twin = 100270106549008,
	Rock_Large = 84056796394010,
	Rubble = 115874634562572,
	Sandbags = 124721305123213,
	Scarecrow = 86244779945106,
	Scarecrow_Target = 130869091508813,
	Shop = 85686494848064,
	Splinters = 81527446569162,
	Stall_Fruit = 135565269018909,
	Stall_Pottery = 81680682935643,
	Stall_Spices = 115014255414455,
	Wall_Broken = 125888696000048,
	Wall_Straight = 91485548154594,
	Well = 99732308098173,
}

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Catalog = require(game:GetService("ServerScriptService").Training.DesertCatalog)
local kit = ReplicatedStorage:FindFirstChild("DesertKit")
if not kit then
	kit = Instance.new("Folder")
	kit.Name = "DesertKit"
	kit.Parent = ReplicatedStorage
end
local problems = {}

for name, id in ASSETS do
	local loaded = game:GetService("InsertService"):LoadAsset(id)
	local source = loaded:FindFirstChildWhichIsA("Model") or loaded
	local toKit = CFrame.Angles(0, math.pi, 0) * source:GetPivot():Inverse()
	local model = Instance.new("Model")
	model.Name = name
	local missing = {}
	for _, chunk in Catalog[name].chunks do
		missing[chunk.n] = chunk
	end
	local whole = {}
	for _, mesh in loaded:GetDescendants() do
		if not mesh:IsA("MeshPart") then
			continue
		end
		local at = toKit * mesh.CFrame
		local best, bestOff = nil, 0.06
		for chunkName, chunk in missing do
			local off = math.max(
				(at.Position - Vector3.new(unpack(chunk.p))).Magnitude,
				(mesh.Size - Vector3.new(unpack(chunk.s))).Magnitude
			)
			if off < bestOff then
				best, bestOff = chunkName, off
			end
		end
		if best then
			missing[best] = nil
			mesh.Name = `{name}_{best}`
		else
			table.insert(whole, mesh)
			mesh.Name = `{name}_Intact`
			mesh.CollisionFidelity = Enum.CollisionFidelity.PreciseConvexDecomposition
		end
		mesh.Anchored = true
		mesh.CFrame = at
		mesh.Parent = model
	end
	for chunkName in missing do
		table.insert(problems, `{name}: {chunkName} is missing`)
	end
	if #whole > 1 then
		for _, mesh in whole do
			table.insert(problems, `{name}: no chunk at {mesh.Position}, size {mesh.Size}`)
		end
	end
	model.WorldPivot = CFrame.identity
	local old = kit:FindFirstChild(name)
	if old then
		old:Destroy()
	end
	model.Parent = kit
	loaded:Destroy()
	task.wait()
end

game:GetService("ChangeHistoryService"):SetWaypoint("Import desert kit")
return if #problems == 0 then "all models match the catalog" else table.concat(problems, "\n")
