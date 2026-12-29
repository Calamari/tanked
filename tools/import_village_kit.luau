-- Fills ReplicatedStorage.VillageKit with the uploaded village models. Run it in Studio's command bar (edit mode).
-- After changing a model: upload its .glb again (assetType Model) and put the new id here.
-- The importer turns models by 180 degrees around Y. Every chunk is checked against VillageCatalog. The one mesh
-- that is no chunk is the whole, undamaged model. A model with 200 meshes or more is uploaded in halves, see
-- tools/split_glb.py.
local ASSETS = {
	Bakery = 104430098191903,
	BarbedWire = 121435654023535,
	Barn = 124977810500218,
	Barrels = 135277732495030,
	Cafe = 82767785612093,
	CafeTables = 107851083866355,
	Calvary = 95282596414845,
	Church = 122576936233825,
	Church_Tower = 115511061440275,
	Cottage = 72716945856589,
	Fence = 109364579937741,
	FieldGun = 135492363808398,
	Fountain = 73125895925323,
	HayWagon = 122812086104710,
	Haystack = 96232795384565,
	Hedge = 71984297446140,
	House_Ruin = 130503342240156,
	House_Timber = 100277071904287,
	House_Town = 133456948597893,
	MarketHall = 139326190327094,
	Monument = 81221649028641,
	Poppies = 86520048141499,
	Rubble_Brick = 73250650020876,
	Sandbag_Wall = 87989557843186,
	Signpost = 105954820828131,
	StoneBridge = 92879249940235,
	StreetLamp = 134075763629572,
	TownHall = { 105212144952895, 112627059170604 },
	Tree_Apple = 98260879708679,
	Tree_Blasted = 124285265540103,
	Tree_Plane = 130734518110679,
	Tree_Poplar = 87567729735730,
	Vines = 102086947216263,
	Wall_Stone = 82926730806565,
	Wall_Stone_Broken = 78175908997984,
	Windmill = 87019315537112,
}

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Catalog = require(game:GetService("ServerScriptService").Training.VillageCatalog:Clone())
local kit = ReplicatedStorage:FindFirstChild("VillageKit")
if not kit then
	kit = Instance.new("Folder")
	kit.Name = "VillageKit"
	kit.Parent = ReplicatedStorage
end
local problems = {}

for name, ids in ASSETS do
	local pieces: { { mesh: MeshPart, at: CFrame } } = {}
	for _, id in if type(ids) == "table" then ids else { ids } do
		local loaded = game:GetService("InsertService"):LoadAsset(id)
		local source = loaded:FindFirstChildWhichIsA("Model") or loaded
		local toKit = CFrame.Angles(0, math.pi, 0) * source:GetPivot():Inverse()
		for _, mesh in loaded:GetDescendants() do
			if mesh:IsA("MeshPart") then
				table.insert(pieces, { mesh = mesh, at = toKit * mesh.CFrame })
			end
		end
	end
	local model = Instance.new("Model")
	model.Name = name
	local missing, kinds = {}, {}
	for _, chunk in Catalog[name].chunks do
		missing[chunk.n] = chunk
		kinds[chunk.n] = chunk.k
	end
	local whole = {}
	for _, piece in pieces do
		local mesh, at = piece.mesh, piece.at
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
			mesh:SetAttribute("Deck", kinds[best] == "Deck" or nil) -- bridge roadway, see VillageGround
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
	task.wait()
end

-- Barrels burst into the planks of the desert crates.
if not kit:FindFirstChild("Splinters") then
	ReplicatedStorage.DesertKit.Splinters:Clone().Parent = kit
end

game:GetService("ChangeHistoryService"):SetWaypoint("Import village kit")
return if #problems == 0 then "all models match the catalog" else table.concat(problems, "\n")
