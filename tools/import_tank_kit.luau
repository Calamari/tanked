-- Fills ReplicatedStorage.Garage.TankKit with the uploaded tank parts. Run it in Studio's command bar (edit mode).
-- It only adds parts that are not in TankKit yet. After changing a model: upload its .glb again (assetType Model),
-- put the new id here and delete the part from TankKit.
-- The importer turns models by 180 degrees around Y. Every mesh is checked against TankCatalog.
local ASSETS = {
	Base_RenaultFT = 70518116046285,
	Base_MarkIV = 111665937237967,
	Base_A7V = 134719626166822,
	Riser_RenaultFT = 97799853574569,
	Riser_MarkIV = 106411938838180,
	Hull_RenaultFT = 137672174786647,
	Hull_MarkIV = 109390602391602,
	Hull_A7V = 87814315902780,
	Turret_RenaultFT = 112113570128887,
	Turret_Lincoln = 98308545629463,
	Turret_A7V = 122116458382691,
	Gun_Puteaux37 = 101592569510917,
	Gun_6pdr57 = 93636815045298,
	Gun_Nordenfelt57 = 111250747983590,
	MG_Hotchkiss8 = 103565908347067,
	MG_Lewis = 80281363195869,
	MG_MG08 = 75478127838379,
	Sponson_MarkIVMale_L = 136580962081027,
	Sponson_MarkIVMale_R = 74490239039945,
	Sponson_MarkIVFemale_L = 97056726626831,
	Sponson_MarkIVFemale_R = 80561828313838,
	Sponson_A7VU_L = 105680827960913,
	Sponson_A7VU_R = 106225116616249,
	Base_Whippet = 90055516038062,
	Base_SaintChamond = 106861177889965,
	Base_Schneider = 112644926248808,
	Base_Fiat2000 = 85854638237549,
	Base_LKII = 116238292526151,
	Base_MarkVIII = 128073569849172,
	Base_Char2C = 87723637522440,
	Riser_Whippet = 86684988574461,
	Riser_LKII = 104398982486969,
	Riser_MarkVIII = 124795530942680,
	Riser_Char2C = 92899362399212,
	Hull_SaintChamond = 123620274597793,
	Hull_Schneider = 140380234192123,
	Hull_Whippet = 118509950386603,
	Hull_Fiat2000 = 115238469746620,
	Hull_LKII = 111591441653056,
	Hull_MarkVIII = 97211706216713,
	Hull_Char2C = 104454711147795,
	Turret_Fiat2000 = 85577624934758,
	Turret_LKII = 132849811603078,
	Turret_Char2C = 98269078023187,
	Turret_Char2CRear = 134293953564446,
	Turret_Girod = 117390241522589,
	Sponson_MarkVIII_L = 92220124348721,
	Sponson_MarkVIII_R = 80976222256915,
	Sponson_KWagen_L = 117148855929442,
	Sponson_KWagen_R = 80427094956232,
	Gun_Schneider75 = 103119184822525,
	Gun_FieldGun75 = 132720709243647,
	Gun_Fiat65 = 87175994228305,
	Gun_Krupp77 = 71028591873805,
	Gun_TrenchMortar = 102755742210701,
	Gun_Flamethrower = 85754750329540,
	MG_Vickers = 128326663041401,
	MG_Fiat14 = 101830481949229,
	MG_Browning = 85709945889475,
	MG_Schwarzlose = 137173455926290,
	Base_Tiger = 113414790421069,
	Base_Panther = 140051703746400,
	Base_T34 = 126356480505018,
	Base_Sherman = 140397279558187,
	Base_KV = 115382922969573,
	Base_Churchill = 122387068190617,
	Riser_Churchill = 83670379493907,
	Turret_Adapter = 86012974461244,
	Hull_Tiger = 135674756373746,
	Hull_Panther = 116663997906327,
	Hull_T34 = 92592619693097,
	Hull_Sherman = 136152694324169,
	Hull_KV = 91538038888345,
	Hull_Churchill = 80389540676580,
	Turret_Tiger = 82826285434822,
	Turret_Panther = 85018151120803,
	Turret_T34_85 = 86260425552627,
	Turret_Sherman = 77479344178619,
	Turret_KV2 = 116495819715963,
	Turret_Churchill = 131139809899297,
	Gun_17pdr = 86064684012210,
	Gun_D25_122 = 114027405039196,
	Gun_KwK36_88 = 90644973810052,
	Gun_KwK42_75 = 86805037356743,
	Gun_M10_152 = 110050801003799,
	Gun_M3_75 = 126422364885725,
	Gun_QF75 = 94617840063639,
	Gun_ZiS85 = 78242285284326,
	MG_Besa = 111832893361586,
	MG_DT = 132965332344729,
	MG_M1919 = 78735338181695,
	MG_MG34 = 78278826496762,
	Top_Calliope = 81117550547435,
	Top_DShK = 122620862727239,
	Top_M2Browning = 127693838252929,
	Top_MG34AA = 137294667869617,
}

local garage = game:GetService("ReplicatedStorage").Garage
local Catalog = require(garage.TankCatalog:Clone())
local problems = {}

-- Single links for moving tracks, see RunningGear.luau
local links = garage:FindFirstChild("TrackLinks") or Instance.new("Folder")
links.Name = "TrackLinks"
links.Parent = garage

for name, id in ASSETS do
	local tracked = Catalog[name].slot == "Base"
	if garage.TankKit:FindFirstChild(name) and (not tracked or links:FindFirstChild(name)) then
		continue
	end
	local loaded = game:GetService("InsertService"):LoadAsset(id)
	local source = loaded:FindFirstChildWhichIsA("Model") or loaded
	local toKit = CFrame.Angles(0, math.pi, 0) * source:GetPivot():Inverse()
	if tracked and not links:FindFirstChild(name) then
		local link
		for _, mesh in loaded:GetDescendants() do
			if mesh:IsA("MeshPart") and mesh:GetFullName():find("TrackLink") then
				link = mesh:Clone()
				link.Name = name
				link.Anchored = true
				link.CFrame = toKit * mesh.CFrame
				link.Parent = links
			end
		end
		if not link then
			table.insert(problems, `{name}: no track link`)
		end
	end
	if garage.TankKit:FindFirstChild(name) then
		loaded:Destroy()
		continue
	end
	local kitModel = Instance.new("Model")
	kitModel.Name = name
	local missing = table.clone(Catalog[name].meshes)
	for _, mesh in loaded:GetDescendants() do
		if mesh:IsA("MeshPart") and not mesh:GetFullName():find("TrackLink") then
			local at = toKit * mesh.CFrame
			local match
			for meshName, bounds in missing do
				local off = (at.Position - Vector3.new(unpack(bounds[1]))).Magnitude
				local sizeOff = (mesh.Size - Vector3.new(unpack(bounds[2]))).Magnitude
				if off < 0.03 and sizeOff < 0.03 then
					match = meshName
				end
			end
			if match then
				missing[match] = nil
				mesh.Name = match
			else
				table.insert(problems, `{name}: {mesh.Name} at {at.Position}, size {mesh.Size}`)
			end
			local look = mesh:FindFirstChildWhichIsA("SurfaceAppearance")
			if not look or look.ColorMap == "" then
				table.insert(problems, `{name}: {mesh.Name} has no texture`)
			else
				mesh:SetAttribute("Texture", look.ColorMap) -- for the menu pictures, see PartMenu
			end
			mesh.Anchored = true
			mesh.CFrame = at
			mesh.Parent = kitModel
		end
	end
	for meshName in missing do
		table.insert(problems, `{name}: {meshName} is missing`)
	end
	kitModel.WorldPivot = CFrame.identity
	kitModel.Parent = garage.TankKit
	loaded:Destroy()
	task.wait()
end

game:GetService("ChangeHistoryService"):SetWaypoint("Import tank kit")
return if #problems == 0 then "all parts match the catalog" else problems
