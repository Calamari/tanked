-- Fills ReplicatedStorage.VillageKit with the uploaded village models. Run it in Studio's command bar (edit mode).
-- After changing a model: upload its .glb again (assetType Model) and put the new id here.
-- The importer turns models by 180 degrees around Y. Every chunk is checked against VillageCatalog. The one mesh
-- that is no chunk is the whole, undamaged model.
local ASSETS: { [string]: number } = {
	-- filled in after the upload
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

for name, id in ASSETS do
	local loaded = game:GetService("InsertService"):LoadAsset(id)
	local source = loaded:FindFirstChildWhichIsA("Model") or loaded
	local toKit = CFrame.Angles(0, math.pi, 0) * source:GetPivot():Inverse()
	local model = Instance.new("Model")
	model.Name = name
	local missing, kinds = {}, {}
	for _, chunk in Catalog[name].chunks do
		missing[chunk.n] = chunk
		kinds[chunk.n] = chunk.k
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
	loaded:Destroy()
	task.wait()
end

-- Barrels burst into the planks of the desert crates.
if not kit:FindFirstChild("Splinters") then
	ReplicatedStorage.DesertKit.Splinters:Clone().Parent = kit
end

game:GetService("ChangeHistoryService"):SetWaypoint("Import village kit")
return if #problems == 0 then "all models match the catalog" else table.concat(problems, "\n")
