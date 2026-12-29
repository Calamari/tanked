-- Tests which parts fit together (TankBuild, TechTree, TargetTanks). Run in Studio (edit mode): loadstring(this file)().
-- Parts whose model is not in TankKit yet get an empty stand-in, only for the test. Returns what is wrong, or "ALL PASSED".
local garage = game:GetService("ReplicatedStorage").Garage
local copy = garage:Clone()
local Catalog = require(copy.TankCatalog)
local waiting = 0
for name in Catalog do
	if not copy.TankKit:FindFirstChild(name) then
		waiting += 1
		local model = Instance.new("Model")
		model.Name = name
		model.Parent = copy.TankKit
	end
end
local TankBuild, TechTree = require(copy.TankBuild), require(copy.TechTree)
local TankAssembly = require(copy.TankAssembly)
local TankStats = require(game:GetService("ReplicatedStorage").Training.TankStats:Clone())
local problems = {}
local function check(name, ok)
	if not ok then
		table.insert(problems, name)
	end
end
local function count(t)
	local n = 0
	for _ in t do
		n += 1
	end
	return n
end

-- every part has a place in the tree, and numbers
for name, part in Catalog do
	if part.slot == "Riser" or part.slot == "Adapter" then
		continue
	end
	check(name .. " is not in the tech tree", TechTree.nodeOf(name) ~= nil)
	check(name .. " has no numbers", TankStats.describe(name) ~= nil or part.slot == "Turret" or string.find(part.slot, "Sponson") ~= nil)
	check(name .. " has no text", part.blurb ~= "")
end
local total, seats = 0, {}
for id, node in TechTree.nodes do
	total += node.cost
	for _, part in node.parts do
		check(part .. " in the tree does not exist", Catalog[part] ~= nil)
	end
	local before = node.needs and TechTree.nodes[node.needs]
	check(id .. " needs something unknown", not node.needs or before ~= nil)
	check(id .. " is before what it needs", not before or before.era ~= node.era or before.tier < node.tier)
	check(id .. " is cheaper than what it needs", not before or before.cost <= node.cost)
	local seat = `{node.lane} {node.tier} {node.row}`
	check(`{id} covers {seats[seat]}`, not seats[seat])
	seats[seat] = id
end

-- the tanks to shoot at are valid
for index, build in require(game:GetService("ServerScriptService").Training.TargetTanks:Clone()) do
	local cleaned = TankBuild.clean(build, function()
		return true
	end)
	check(`target {index} loses parts`, cleaned ~= nil and count(cleaned) == count(build))
	TankAssembly.assemble(build, copy.TankKit, CFrame.identity).model:Destroy()
end

-- a wide turret needs the ring on a WW1 hull, and not on a WW2 hull
local mixed = { Base = "Base_MarkIV", Hull = "Hull_MarkIV", Turret = "Turret_Tiger", ["Turret/Gun_1"] = "Gun_KwK36_88" }
local wide, plain = TankBuild.slot(mixed, "Turret"), TankBuild.slot({ Base = "Base_MarkIV", Hull = "Hull_MarkIV" }, "Turret")
check("ring under the wide turret", wide.adapterPos == plain.pos and math.abs(wide.pos.Y - plain.pos.Y - Catalog.Turret_Adapter.height) < 0.001)
check("no ring on a WW2 hull", TankBuild.slot({ Base = "Base_Tiger", Hull = "Hull_Tiger", Turret = "Turret_KV2" }, "Turret").adapterPos == nil)
check("no ring for a WW1 turret", TankBuild.slot({ Base = "Base_MarkIV", Hull = "Hull_MarkIV", Turret = "Turret_A7V" }, "Turret").adapterPos == nil)
local tank = TankAssembly.assemble(mixed, copy.TankKit, CFrame.identity)
check("ring is placed", tank.parts.Turret:FindFirstChild("Adapter") ~= nil)
tank.model:Destroy()

-- two turrets: only WW1 turrets and guns, and what was picked last stays
local char: any = { Base = "Base_Char2C", Hull = "Hull_Char2C", Turret = "Turret_Tiger", ["Turret/Gun_1"] = "Gun_KwK36_88", ["Turret/Top"] = "Top_DShK" }
local two = TankBuild.set(char, "Turret2", "Turret_Char2CRear")
check("second turret drops the WW2 one", two and two.Turret2 ~= nil and two.Turret == nil and two["Turret/Gun_1"] == nil)
two = TankBuild.set(two, "Turret", "Turret_Char2C")
check("two WW1 turrets", two and two.Turret ~= nil and two.Turret2 ~= nil)
check("no WW2 turret in the back", TankBuild.set(two, "Turret2", "Turret_Tiger") == nil)
check("no WW2 gun in the back", TankBuild.set(two, "Turret2/Gun_1", "Gun_ZiS85") == nil)
local gun = TankBuild.set(two, "Turret/Gun_1", "Gun_ZiS85")
check("WW2 gun drops the second turret", gun and gun["Turret/Gun_1"] == "Gun_ZiS85" and gun.Turret2 == nil)
for _, name in TankBuild.options(TankBuild.slot(two, "Turret2")) do
	check(name .. " offered in the back", Catalog[name].era ~= "WW2")
end

-- roof guns: only on WW2 turrets, and only roof guns
local sherman = { Base = "Base_Sherman", Hull = "Hull_Sherman", Turret = "Turret_Sherman" }
check("4 roof guns", #TankBuild.options(TankBuild.slot(sherman, "Turret/Top")) == 4)
check("no cannon on the roof", TankBuild.set(sherman, "Turret/Top", "Gun_M3_75") == nil)
check("roof gun", TankBuild.set(sherman, "Turret/Top", "Top_Calliope") ~= nil)

-- every wheels with every hull and turret
for _, base in TankBuild.options({ kind = "Base", id = "Base" }) do
	for _, hull in TankBuild.options({ kind = "Hull", id = "Hull" }) do
		for _, turret in TankBuild.options({ kind = "Turret", id = "Turret" }) do
			local build = TankBuild.clean({ Base = base, Hull = hull, Turret = turret }, function()
				return true
			end)
			local has = TankBuild.slot({ Base = base, Hull = hull }, "Turret") ~= nil
			check(`{base} {hull} {turret}`, build and build.Hull == hull and (build.Turret == turret) == has)
		end
	end
	task.wait()
end
copy:Destroy()
return (if #problems == 0 then "ALL PASSED" else table.concat(problems, "\n")) .. `\n{waiting} parts wait for their model, whole tree {total} scrap`
