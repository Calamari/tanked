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

function MapBuilder.build(templates: Instance, parent: Instance): Folder
	local folder = Instance.new("Folder")
	folder.Name = "DesertTown"
	folder.Parent = parent
	local rub = templates:FindFirstChild("Rubble")
	if rub then
		Destruction.setRubble(rub)
	end
	for _, item in Map.items do
		local template = templates:FindFirstChild(item[1])
		if template then
			local m = template:Clone()
			m:PivotTo(CFrame.new(item[2], item[3], item[4]) * CFrame.Angles(0, math.rad(item[5]), 0))
			m.Parent = folder
			Destruction.add(m)
		else
			warn("template missing: " .. item[1])
		end
	end
	return folder
end

MapBuilder.spawns = Map.spawns
return MapBuilder
