-- Builds the desert town: sand terrain plus every asset from DesertMap, registered for destruction.
-- templates: folder holding one imported Model per asset, named like in DesertCatalog.
local Destruction = require(script.Parent.Destruction)
local Map = require(script.Parent.DesertMap)

local MapBuilder = {}

local function heightAt(x: number, z: number): number
	local g = Map.terrain
	local u = math.clamp((x + g.half) / g.step, 0, g.n - 1.001)
	local v = math.clamp((z + g.half) / g.step, 0, g.n - 1.001)
	local i, j = math.floor(u), math.floor(v)
	local fu, fv = u - i, v - j
	local function h(a, b)
		return g.heights[b * g.n + a + 1]
	end
	return (h(i, j) * (1 - fu) + h(i + 1, j) * fu) * (1 - fv) + (h(i, j + 1) * (1 - fu) + h(i + 1, j + 1) * fu) * fv
end
MapBuilder.heightAt = heightAt

function MapBuilder.terrain()
	local half = math.floor(Map.terrain.half / 4) * 4
	local low, high = -16, 64
	local tile = 128
	for x0 = -half, half - 1, tile do
		for z0 = -half, half - 1, tile do
			local x1, z1 = math.min(x0 + tile, half), math.min(z0 + tile, half)
			local mats, occ = {}, {}
			for i = 1, (x1 - x0) / 4 do
				mats[i], occ[i] = {}, {}
				for j = 1, (high - low) / 4 do
					mats[i][j], occ[i][j] = {}, {}
				end
				for k = 1, (z1 - z0) / 4 do
					local h = heightAt(x0 + i * 4 - 2, z0 + k * 4 - 2)
					for j = 1, (high - low) / 4 do
						local fill = math.clamp((h - (low + (j - 1) * 4)) / 4, 0, 1)
						occ[i][j][k] = fill
						mats[i][j][k] = if fill > 0 then Enum.Material.Sand else Enum.Material.Air
					end
				end
			end
			workspace.Terrain:WriteVoxels(Region3.new(Vector3.new(x0, low, z0), Vector3.new(x1, high, z1)), 4, mats, occ)
			task.wait()
		end
	end
end

local function prepare(templates: Instance)
	local rub, spl = templates:FindFirstChild("Rubble"), templates:FindFirstChild("Splinters")
	if rub then
		Destruction.setRubble(rub)
	end
	if spl then
		Destruction.setSplinters(spl)
	end
end

local respawning = {}

-- Puts one asset into the world. With respawn (seconds) it comes back that long after it was first damaged.
function MapBuilder.place(templates: Instance, parent: Instance, name: string, cf: CFrame, respawn: number?): Model?
	local template = templates:FindFirstChild(name)
	if not template then
		warn("template missing: " .. name)
		return nil
	end
	local m = template:Clone()
	m:PivotTo(cf)
	m.Parent = parent
	Destruction.add(m)
	if respawn then
		respawning[m] = function()
			task.delay(respawn, function()
				if m.Parent then -- skip if the map was cleared meanwhile
					Destruction.remove(m)
					MapBuilder.place(templates, parent, name, cf, respawn)
				end
			end)
		end
	end
	return m
end

Destruction.Damaged.Event:Connect(function(model)
	local again = respawning[model]
	if again then
		respawning[model] = nil
		again()
	end
end)

-- Builds the training course on flat ground. start: CFrame of the start line, the course runs along its +Z side.
function MapBuilder.training(templates: Instance, parent: Instance, start: CFrame, respawn: number?): Folder
	prepare(templates)
	local folder = Instance.new("Folder")
	folder.Name = "TrainingRun"
	folder.Parent = parent
	for _, item in Map.training do
		local cf = start * CFrame.new(item[2], item[3], item[4]) * CFrame.Angles(0, math.rad(item[5]), 0)
		MapBuilder.place(templates, folder, item[1], cf, respawn or 15)
	end
	return folder
end

function MapBuilder.build(templates: Instance, parent: Instance): Folder
	local folder = Instance.new("Folder")
	folder.Name = "DesertTown"
	folder.Parent = parent
	prepare(templates)
	for _, item in Map.items do
		MapBuilder.place(templates, folder, item[1], CFrame.new(item[2], item[3], item[4]) * CFrame.Angles(0, math.rad(item[5]), 0))
	end
	return folder
end

MapBuilder.spawns = Map.spawns
return MapBuilder
