-- Builds a map: terrain plus every asset of the layout, registered for destruction.
-- mapName: "Desert" (default) or "Village".
-- templates: folder holding one imported Model per asset, named like its file.
local Destruction = require(script.Parent.Destruction)
local Desert = require(script.Parent.DesertMap)
local Village = require(script.Parent.VillageMap)

local MapBuilder = {}
MapBuilder.maps = { Desert = Desert, Village = Village }

local function mapOf(mapName: string?)
	local map = MapBuilder.maps[mapName or "Desert"]
	assert(map, "no such map: " .. tostring(mapName))
	return map
end

-- distance from a point to a line segment
local function toSegment(x: number, z: number, x0: number, z0: number, x1: number, z1: number): number
	local dx, dz = x1 - x0, z1 - z0
	local t = math.clamp(((x - x0) * dx + (z - z0) * dz) / (dx * dx + dz * dz), 0, 1)
	return math.sqrt((x - x0 - t * dx) ^ 2 + (z - z0 - t * dz) ^ 2)
end

-- how far it is to the middle of the stream, huge where the stream is out of reach
local function toStream(s, x: number, z: number): number
	local near, reach = math.huge, s.bed + s.bank + 4
	for i = 1, #s.points - 1 do
		local a, b = s.points[i], s.points[i + 1]
		if x > math.min(a[1], b[1]) - reach and x < math.max(a[1], b[1]) + reach then
			near = math.min(near, toSegment(x, z, a[1], a[2], b[1], b[2]))
		end
	end
	return near
end

-- how far stream bed and craters lie below the plain ground, and whether the spot is muddy
local function cutAt(ground, x: number, z: number): (number, boolean)
	local cut, mud = 0, false
	local s = ground.stream
	if s then
		local near = toStream(s, x, z)
		local t = math.clamp((near - s.bed) / s.bank, 0, 1)
		cut = s.depth * (1 - t * t * (3 - 2 * t))
		mud = t < 0.6
	end
	for _, c in ground.craters do
		local q = ((x - c[1]) ^ 2 + (z - c[2]) ^ 2) / c[3] ^ 2
		if q < 1 then
			cut += c[4] * (1 - q)
			mud = true
		end
	end
	return cut, mud
end

local function paintAt(ground, x: number, z: number): string
	local name = ground.base
	for _, p in ground.paint do
		local inside
		if p[6] then
			inside = toSegment(x, z, p[2], p[3], p[4], p[5]) < p[6]
		else
			inside = x > math.min(p[2], p[4]) and x < math.max(p[2], p[4]) and z > math.min(p[3], p[5]) and z < math.max(p[3], p[5])
		end
		if inside then
			name = p[1]
		end
	end
	return name
end

-- Ground height. Leave out plain to include stream bed and craters.
local function heightAt(x: number, z: number, mapName: string?, plain: boolean?): number
	local map = mapOf(mapName)
	local g = map.terrain
	local u = math.clamp((x + g.half) / g.step, 0, g.n - 1.001)
	local v = math.clamp((z + g.half) / g.step, 0, g.n - 1.001)
	local i, j = math.floor(u), math.floor(v)
	local fu, fv = u - i, v - j
	local function h(a, b)
		return g.heights[b * g.n + a + 1]
	end
	local cut = if map.ground and not plain then cutAt(map.ground, x, z) else 0
	return (h(i, j) * (1 - fu) + h(i + 1, j) * fu) * (1 - fv) + (h(i, j + 1) * (1 - fu) + h(i + 1, j + 1) * fu) * fv - cut
end
MapBuilder.heightAt = heightAt

-- Roblox draws the surface this much above the height the cells are filled to. Measured in Studio.
MapBuilder.SURFACE = 2

-- Writes the ground and the water of the stream. The water is shallow, tanks ford it.
-- Studio only shows water in cells without any ground in them, so the surface needs to be in the layer above the bed.
-- origin: where the middle of the map goes, in steps of 4 studs.
function MapBuilder.terrain(mapName: string?, origin: Vector3?)
	local middle = origin or Vector3.new(0, 0, 0)
	local map = mapOf(mapName)
	local ground = map.ground
	local half = math.floor(map.terrain.half / 4) * 4
	local low, high = -16, 64
	local tile = 128
	for x0 = -half, half - 1, tile do
		for z0 = -half, half - 1, tile do
			local x1, z1 = math.min(x0 + tile, half), math.min(z0 + tile, half)
			local mats, occ, wet = {}, {}, {}
			for i = 1, (x1 - x0) / 4 do
				mats[i], occ[i], wet[i] = {}, {}, {}
				for j = 1, (high - low) / 4 do
					mats[i][j], occ[i][j], wet[i][j] = {}, {}, {}
				end
				for k = 1, (z1 - z0) / 4 do
					local x, z = x0 + i * 4 - 2, z0 + k * 4 - 2
					local h = heightAt(x, z, mapName) - MapBuilder.SURFACE
					local material = Enum.Material.Sand
					if ground then
						local _, mud = cutAt(ground, x, z)
						material = Enum.Material[if mud then "Mud" else paintAt(ground, x, z)]
					end
					local stream = ground and ground.stream
					local water = low -- the banks hide the water beyond them
					if stream and toStream(stream, x, z) < stream.bed + stream.bank + 4 then
						water = stream.water -- drawn where it is, unlike the ground
					end
					for j = 1, (high - low) / 4 do
						local bottom = low + (j - 1) * 4
						local fill = math.clamp((h - bottom) / 4, 0, 1)
						wet[i][j][k] = if fill < 1 then math.clamp((water - bottom) / 4, 0, 1) else 0
						occ[i][j][k] = fill
						mats[i][j][k] = if fill > 0 then material else Enum.Material.Air
					end
				end
			end
			local region = Region3.new(middle + Vector3.new(x0, low, z0), middle + Vector3.new(x1, high, z1))
			workspace.Terrain:WriteVoxelChannels(region, 4, { SolidMaterial = mats, SolidOccupancy = occ, LiquidOccupancy = wet })
			task.wait()
		end
	end
end

local function prepare(templates: Instance, mapName: string)
	local map = mapOf(mapName)
	local rub, spl = templates:FindFirstChild(map.rubble), templates:FindFirstChild(map.splinters)
	if rub then
		Destruction.setRubble(rub, mapName)
	end
	if spl then
		Destruction.setSplinters(spl)
	end
end

local respawning = {} -- model -> puts it back in one piece
local damaged = {} -- the same for those that are damaged and wait for it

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
		respawning[m] = {
			after = respawn,
			restore = function()
				damaged[m] = nil
				if m.Parent then -- skip if the map was cleared meanwhile
					Destruction.remove(m)
					MapBuilder.place(templates, parent, name, cf, respawn)
				end
			end,
		}
	end
	return m
end

Destruction.Damaged.Event:Connect(function(model)
	local again = respawning[model]
	if again then
		respawning[model] = nil
		damaged[model] = again.restore
		task.delay(again.after, function()
			if damaged[model] then
				again.restore()
			end
		end)
	end
end)

-- Puts everything damaged in this folder back at once, instead of after its respawn time.
function MapBuilder.reset(folder: Instance)
	local restores = {}
	for model, restore in damaged do
		if model:IsDescendantOf(folder) then
			table.insert(restores, restore)
		end
	end
	for _, restore in restores do
		restore()
	end
end

-- Builds the training course on flat ground. start: CFrame of the start line, the course runs along its +Z side.
function MapBuilder.training(templates: Instance, parent: Instance, start: CFrame, respawn: number?): Folder
	prepare(templates, "Desert")
	local folder = Instance.new("Folder")
	folder.Name = "TrainingRun"
	folder.Parent = parent
	for _, item in Desert.training do
		local cf = start * CFrame.new(item[2], item[3], item[4]) * CFrame.Angles(0, math.rad(item[5]), 0)
		MapBuilder.place(templates, folder, item[1], cf, respawn or 15)
	end
	return folder
end

-- origin: where the middle of the map goes. respawn: seconds until damaged assets come back, never if left out.
function MapBuilder.build(templates: Instance, parent: Instance, mapName: string?, origin: CFrame?, respawn: number?): Folder
	local middle = origin or CFrame.new(0, 0, 0)
	local map = mapOf(mapName)
	local folder = Instance.new("Folder")
	folder.Name = (mapName or "Desert") .. "Map"
	folder.Parent = parent
	prepare(templates, mapName or "Desert")
	for i, item in map.items do
		local cf = middle * CFrame.new(item[2], item[3], item[4]) * CFrame.Angles(0, math.rad(item[5]), 0)
		MapBuilder.place(templates, folder, item[1], cf, respawn)
		if respawn and i % 10 == 0 then
			task.wait() -- the game is running, don't hold it up
		end
	end
	return folder
end

MapBuilder.spawns = Desert.spawns -- other maps: MapBuilder.maps.Village.spawns
return MapBuilder
