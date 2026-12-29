-- Builds the sand of the training ground and the invisible walls around it. They are saved in the place.
-- Run it in Studio's command bar (edit mode), again only after the terrain in DesertMap or TrainingGround has changed.
local training = game:GetService("ServerScriptService").Training:Clone() -- a copy, because Studio keeps old versions of required modules
local MapBuilder = require(training.MapBuilder)
local Map = require(training.DesertMap)
local Ground = require(training.TrainingGround)

local LOW, HIGH, TILE = -16, 64, 128
local FROM, LENGTH, ORIGIN = Ground.FIELD_FROM, Ground.FIELD_LENGTH, Ground.ORIGIN
local half = math.floor(Map.terrain.half / 4) * 4

local FLAT, HILLS = 180, 290 -- the field is flat up to FLAT studs from its middle, HILLS is where the sides are full height
local BLEND = 18

local function smooth(low, high, value)
	local t = math.clamp((value - low) / (high - low), 0, 1)
	return t * t * (3 - 2 * t)
end

-- The field repeats the ground in front of it, there and back, so that the hills at the sides go on without a step.
-- Then its middle is flattened.
local function height(x, z)
	local source = z
	if z > FROM + LENGTH then
		source = z - LENGTH
	elseif z > FROM then
		source = FROM - (LENGTH / 2 - math.abs(z - FROM - LENGTH / 2))
	end
	local inField = smooth(FROM - BLEND, FROM + BLEND, z) * (1 - smooth(FROM + LENGTH - BLEND, FROM + LENGTH + BLEND, z))
	return MapBuilder.heightAt(x, source) * (1 - inField * (1 - smooth(FLAT, HILLS, math.abs(x))))
end

for x0 = -half, half - 1, TILE do
	for z0 = -half, half + LENGTH - 1, TILE do
		local x1, z1 = math.min(x0 + TILE, half), math.min(z0 + TILE, half + LENGTH)
		local materials, fill = {}, {}
		for i = 1, (x1 - x0) / 4 do
			materials[i], fill[i] = {}, {}
			for j = 1, (HIGH - LOW) / 4 do
				materials[i][j], fill[i][j] = {}, {}
			end
			for k = 1, (z1 - z0) / 4 do
				local h = height(x0 + i * 4 - 2, z0 + k * 4 - 2) - MapBuilder.SURFACE
				for j = 1, (HIGH - LOW) / 4 do
					local share = math.clamp((h - (LOW + (j - 1) * 4)) / 4, 0, 1)
					fill[i][j][k] = share
					materials[i][j][k] = if share > 0 then Enum.Material.Sand else Enum.Material.Air
				end
			end
		end
		local region = Region3.new(ORIGIN + Vector3.new(x0, LOW, z0), ORIGIN + Vector3.new(x1, HIGH, z1))
		workspace.Terrain:WriteVoxels(region, 4, materials, fill)
		task.wait()
	end
end

workspace.Terrain:SetMaterialColor(Enum.Material.Sand, Color3.fromRGB(205, 168, 112))

local old = workspace:FindFirstChild("TrainingBorder")
if old then
	old:Destroy()
end
local border = Instance.new("Folder")
border.Name = "TrainingBorder"
local function wall(size, at)
	local part = Instance.new("Part")
	part.Name = "Wall"
	part.Anchored = true
	part.CanQuery, part.CanTouch, part.CastShadow = false, false, false
	part.Transparency = 1
	part.Size = size
	part.Position = ORIGIN + at
	part.Parent = border
end
local edge = half - 20
wall(Vector3.new(4, 200, edge * 2 + LENGTH), Vector3.new(-edge, 80, LENGTH / 2))
wall(Vector3.new(4, 200, edge * 2 + LENGTH), Vector3.new(edge, 80, LENGTH / 2))
wall(Vector3.new(edge * 2, 200, 4), Vector3.new(0, 80, -edge))
wall(Vector3.new(edge * 2, 200, 4), Vector3.new(0, 80, edge + LENGTH))
border.Parent = workspace

game:GetService("ChangeHistoryService"):SetWaypoint("Build training ground terrain")
return "terrain done, half " .. half
