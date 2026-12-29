-- Server-side destruction for all environment kits.
--   Destruction.add(model)                               register a placed asset
--   Destruction.explode(position, radius, damage, flight)  call when a shell hits. flight: its velocity
--   Destruction.ram(boxCFrame, boxSize, velocity)        call every step per moving tank; returns 0..1 speed to keep
local PhysicsService = game:GetService("PhysicsService")
local Support = require(script.Parent.Support)
local Desert = require(script.Parent.DesertCatalog)
local Village = require(script.Parent.VillageCatalog)

local Catalog = {}
local kitOf = {} -- asset name -> name of its map
for map, kit in { Desert = Desert, Village = Village } do
	for name, asset in kit do
		Catalog[name] = asset
		kitOf[name] = map
	end
end

local Destruction = {}
Destruction.Destroyed = Instance.new("BindableEvent") -- fires (model) once most of an asset is gone, use it for scoring
Destruction.Damaged = Instance.new("BindableEvent") -- fires (model) on the first damage

-- hp: damage to break. drag: how much a tank slows per cubic metre crushed. material: gives Roblox weight and friction.
local KIND = {
	Adobe = { hp = 60, drag = 0.05, material = Enum.Material.Sandstone },
	Stone = { hp = 110, drag = 0.08, material = Enum.Material.Limestone },
	Wood = { hp = 25, drag = 0.02, material = Enum.Material.Wood },
	Palm = { hp = 45, drag = 0.03, material = Enum.Material.Wood },
	Leaf = { hp = 15, drag = 0, material = Enum.Material.Grass },
	Cloth = { hp = 10, drag = 0, material = Enum.Material.Fabric },
	Ceramic = { hp = 8, drag = 0, material = Enum.Material.Slate },
	Sand = { hp = 40, drag = 0.03, material = Enum.Material.Sand },
	Metal = { hp = 90, drag = 0.03, material = Enum.Material.Metal },
}
KIND.Brick = { hp = 70, drag = 0.06, heap = true, material = Enum.Material.Brick }
KIND.Roof = { hp = 30, drag = 0.02, material = Enum.Material.Slate }
KIND.Deck = { hp = 120, drag = 0, material = Enum.Material.Limestone } -- bridge roadway: tanks drive on it, only shells break it
KIND.Adobe.heap = true -- heap: leaves a rubble heap behind
KIND.Stone.heap = true
-- blast: how far a shell throws it, compared to masonry
KIND.Crate = { hp = 20, drag = 0.01, blast = 1.3, material = Enum.Material.WoodPlanks }
KIND.Straw = { hp = 10, drag = 0, blast = 1.3, material = Enum.Material.Fabric }
KIND.Plank = { hp = 1, drag = 0, blast = 1.3, material = Enum.Material.WoodPlanks } -- what crates burst into
local LOOSE_RADIUS = 1.3 -- the shock wave reaches further into crate stacks and scarecrows
local SPLINTER_AT = 0.9 -- crates hit harder than this burst into planks
local DEBRIS_LIFE = 12 -- seconds
local MAX_DEBRIS = 350 -- oldest pieces go first
local MIN_RAM_SPEED = 3 -- studs per second
local CRUSH_SPEED = 8 -- a tank this fast smashes the crates in its way
local CRUSH_WIDTH = 0.7 -- share of the tank's width that smashes crates, further out they are knocked aside
local RUBBLE_AT = 0.6 -- share destroyed before rubble appears
local WRECK_SIZE = 2.5 -- studs. Loose pieces whose second longest side is at least this stop shells
local WRECK_HP = 60 -- a hit this hard shatters a loose piece
local SWAP_TIME = 2 -- seconds the whole building stays, so every client can hide it when it has the pieces (see Pieces.luau)
local HEAP_SHARE = 0.3 -- share of masonry an asset needs to leave rubble, so trees and bridges don't

local buildings = {}
local debris = {}
local debrisKind = {} -- part -> entry of KIND
local rubble: { [string]: Model } = {} -- by map
local splinters: Model? = nil

pcall(function()
	PhysicsService:RegisterCollisionGroup("Debris")
	PhysicsService:RegisterCollisionGroup("Tanks")
	PhysicsService:CollisionGroupSetCollidable("Debris", "Tanks", false) -- tanks never get stuck on rubble
end)
pcall(function()
	PhysicsService:RegisterCollisionGroup("Wreck") -- debris big enough to stop a shell
	PhysicsService:CollisionGroupSetCollidable("Wreck", "Tanks", false)
end)
pcall(function()
	PhysicsService:RegisterCollisionGroup("Blown") -- shot out of a wall: only the ground stops it, or it would stay wedged in
	for _, group in { "Blown", "Wreck", "Debris", "Tanks" } do
		PhysicsService:CollisionGroupSetCollidable("Blown", group, false)
	end
end)

-- map: "Desert" or "Village", so both can be in the world at once. All maps if left out.
function Destruction.setRubble(template: Model, map: string?)
	for _, name in if map then { map } else { "Desert", "Village" } do
		rubble[name] = template
	end
end

function Destruction.setSplinters(template: Model)
	splinters = template
end

function Destruction.add(model: Model)
	local name = model:GetAttribute("Asset") or model.Name
	local asset = Catalog[name]
	assert(asset, "not in any catalog: " .. name)
	local b = { model = model, asset = asset, cf = model:GetPivot(), parts = {}, hp = {}, alive = {}, left = #asset.chunks, rubble = kitOf[name], intact = nil, cracked = false, reported = false }
	local masonry, total = 0, 0
	for _, c in asset.chunks do
		total += c.v
		if KIND[c.k].heap then
			masonry += c.v
		end
	end
	b.heap = masonry > total * HEAP_SHARE
	local byName = {}
	for _, d in model:GetDescendants() do
		if d:IsA("BasePart") then
			byName[d.Name] = d
		end
	end
	b.intact = byName[name .. "_Intact"]
	for i, c in asset.chunks do
		local part = byName[name .. "_" .. c.n]
		assert(part, "missing chunk " .. name .. "_" .. c.n)
		part.Anchored = true
		part.Material = KIND[c.k].material
		b.parts[i], b.hp[i], b.alive[i] = part, KIND[c.k].hp, true
		if b.intact then
			part.Parent = nil -- chunks stay out of the world until the first hit
		end
	end
	if b.intact then
		b.intact.Anchored = true
	end
	buildings[model] = b
	return b
end

function Destruction.remove(model: Model)
	local b = buildings[model]
	if b then
		for _, p in b.parts do
			p:Destroy()
		end
		buildings[model] = nil
	end
	model:Destroy()
end

local function crack(b)
	if b.cracked then
		return
	end
	b.cracked = true
	if b.intact then
		for i, p in b.parts do
			p.Parent = b.model
		end
		local whole = b.intact
		b.intact = nil
		whole.CanCollide = false
		whole.CanQuery = false
		whole.CanTouch = false
		whole:SetAttribute("Pieces", #b.parts)
		whole:AddTag("Broken")
		task.delay(SWAP_TIME, function()
			whole:Destroy()
		end)
	end
	Destruction.Damaged:Fire(b.model)
end

local function trash(part: BasePart, kind)
	table.insert(debris, part)
	debrisKind[part] = kind
	while #debris > MAX_DEBRIS do
		local oldest = table.remove(debris, 1)
		debrisKind[oldest] = nil
		oldest:Destroy()
	end
	task.delay(DEBRIS_LIFE, function()
		local at = table.find(debris, part)
		if at then
			table.remove(debris, at)
		end
		debrisKind[part] = nil
		part:Destroy()
	end)
end

local function loosen(b, i: number)
	local part = b.parts[i]
	b.alive[i] = nil
	b.left -= 1
	local size = part.Size
	local second = size.X + size.Y + size.Z - math.max(size.X, size.Y, size.Z) - math.min(size.X, size.Y, size.Z)
	local soft = b.asset.chunks[i].k == "Cloth" or b.asset.chunks[i].k == "Leaf"
	part.CollisionGroup = if second >= WRECK_SIZE and not soft then "Wreck" else "Debris"
	part.Anchored = false
	trash(part, KIND[b.asset.chunks[i].k])
	return part
end

-- Swaps a crate that took a direct hit for flying planks.
local function burst(part: BasePart, velocity: Vector3)
	if not splinters then
		return
	end
	local s = splinters:Clone()
	s:PivotTo(CFrame.new(part.Position - Vector3.new(0, part.Size.Y / 2, 0)))
	s.Parent = workspace
	for _, p in s:GetDescendants() do
		if p:IsA("BasePart") then
			if string.find(p.Name, "_Intact$") then
				p:Destroy()
			else
				p.CollisionGroup = "Debris"
				p.Anchored = false
				p.AssemblyLinearVelocity = velocity * 0.6 + (p.Position - part.Position) * 12
				trash(p, KIND.Plank)
			end
		end
	end
	task.delay(DEBRIS_LIFE + 1, function()
		s:Destroy()
	end)
	debrisKind[part] = nil
	part:Destroy()
end

-- Throws a loose piece out of the way of a tank: ahead, up and to the side it is on. Crates right in front burst.
-- Debris and tanks don't collide, so without this the tank would just drive through the pieces.
local function shove(part: BasePart, boxCFrame: CFrame, halfWidth: number, velocity: Vector3)
	local kind = debrisKind[part]
	local speed = velocity.Magnitude
	local ahead = velocity / speed
	local off = part.Position - boxCFrame.Position
	local side = off - ahead * (off.X * ahead.X + off.Y * ahead.Y + off.Z * ahead.Z)
	side = Vector3.new(side.X, 0, side.Z)
	local out = side.Magnitude
	side = if out > 0.1 then side / out else Vector3.new(ahead.Z, 0, -ahead.X)
	local light = kind.blast ~= nil
	local v = velocity * (if light then 1.3 else 1.05)
		+ side * (speed * (if light then 0.6 else 0.3))
		+ Vector3.new(0, if light then 6 + speed * 0.3 else 4, 0)
	if part:CanSetNetworkOwnership() then
		part:SetNetworkOwner(nil) -- the driver's client may own it, then the push would get lost
	end
	part.AssemblyLinearVelocity = v
	if light then
		part.AssemblyAngularVelocity = Vector3.new(ahead.Z, 0, -ahead.X) * 7 -- tumble forwards
	end
	if kind == KIND.Crate and speed >= CRUSH_SPEED and out < halfWidth * CRUSH_WIDTH then
		burst(part, v * 1.6)
	end
end

-- Large islands fall as one welded body and break up when they land.
local function dropIsland(b, island: { number }, push: Vector3)
	if #island < 4 or b.asset.loose then
		for _, i in island do
			loosen(b, i).AssemblyLinearVelocity = push * 0.2
		end
		return
	end
	local root = b.parts[island[1]]
	local welds, inside = {}, {}
	for _, i in island do
		local part = b.parts[i]
		inside[part] = true
		if part ~= root then
			local w = Instance.new("WeldConstraint")
			w.Part0, w.Part1, w.Parent = root, part, part
			table.insert(welds, w)
		end
	end
	for _, i in island do
		loosen(b, i)
	end
	local flat = Vector3.new(push.X, 0, push.Z)
	if flat.Magnitude > 0.1 then
		root.AssemblyAngularVelocity = Vector3.new(0, 1, 0):Cross(flat.Unit) * 0.5
	end
	local broken = false
	local function shatter()
		if not broken then
			broken = true
			for _, w in welds do
				w:Destroy()
			end
		end
	end
	for part in inside do
		part.Touched:Connect(function(other)
			if not broken and not inside[other] and not debrisKind[other] and part.AssemblyLinearVelocity.Magnitude > 12 then
				shatter()
			end
		end)
	end
	task.delay(4, shatter)
end

local function settle(b, push: Vector3)
	local falling = Support.solve(b.asset, b.alive)
	for _, island in Support.islands(b.asset, falling) do
		dropIsland(b, island, push)
	end
	if not b.reported and b.left <= #b.asset.chunks * (1 - RUBBLE_AT) then
		b.reported = true
		local heap = rubble[b.rubble]
		if heap and b.heap and b.asset.radius > 10 and not b.asset.loose then
			local r = heap:Clone()
			r:PivotTo(b.cf)
			r.Parent = b.model
		end
		Destruction.Destroyed:Fire(b.model)
	end
end

local function boxDistance(p: Vector3, c): number
	local x = math.max(math.abs(p.X - c.p[1]) - c.s[1] / 2, 0)
	local y = math.max(math.abs(p.Y - c.p[2]) - c.s[2] / 2, 0)
	local z = math.max(math.abs(p.Z - c.p[3]) - c.s[3] / 2, 0)
	return math.sqrt(x * x + y * y + z * z)
end

-- What an explosion does to pieces that are already loose.
local function blowDebris(position: Vector3, radius: number, damage: number)
	local hits = {}
	for _, part in debris do
		if debrisKind[part] then
			local off = part.Position - position
			local size = part.Size
			local d = math.max(off.Magnitude - (size.X + size.Y + size.Z) / 6, 0)
			if d < radius then
				table.insert(hits, { part, 1 - 0.7 * d / radius, off })
			end
		end
	end
	for _, h in hits do
		local part, share, off = h[1], h[2], h[3]
		local kind = debrisKind[part]
		if kind then -- a burst crate may have pushed it out of the list
			local v = Vector3.new(0, 12, 0) * share
			if off.Magnitude > 0.01 then
				v += off.Unit * 35 * share
			end
			v *= math.min(damage / 100, 1) * (kind.blast or 1)
			if part:CanSetNetworkOwnership() then
				part:SetNetworkOwner(nil)
			end
			part.AssemblyLinearVelocity += v
			if share > SPLINTER_AT and damage * share >= WRECK_HP then
				if kind == KIND.Crate and splinters then
					burst(part, v)
				elseif kind ~= KIND.Plank then
					debrisKind[part] = nil
					part:Destroy()
				end
			end
		end
	end
end

-- Knocks a piece out of a wall, the way the shell flew, so that the hole shows at once and the piece falls over.
local function blowOut(part: BasePart, away: Vector3, ahead: Vector3, share: number)
	if part.CollisionGroup == "Debris" then
		part.CanQuery = false -- shells fly through small debris
	end
	part.CollisionGroup = "Blown"
	if part:CanSetNetworkOwnership() then
		part:SetNetworkOwner(nil)
	end
	part.AssemblyLinearVelocity = away * 14 * share + ahead * (10 + 14 * share) + Vector3.new(0, 9, 0) * share
	part.AssemblyAngularVelocity = Vector3.new(ahead.Z, 0, -ahead.X) * (1.5 + 2 * share) -- falls over forwards
end

function Destruction.explode(position: Vector3, shellRadius: number, damage: number, flight: Vector3?)
	blowDebris(position, shellRadius, damage)
	for _, b in buildings do
		local radius = if b.asset.loose then shellRadius * LOOSE_RADIUS else shellRadius
		if b.left > 0 and (position - b.cf.Position).Magnitude < b.asset.radius + radius then
			local p = b.cf:PointToObjectSpace(position)
			local hits = {}
			for i, c in b.asset.chunks do
				if b.alive[i] then
					local d = boxDistance(p, c)
					if d < radius then
						table.insert(hits, { i, 1 - 0.7 * d / radius })
					end
				end
			end
			if #hits > 0 then
				crack(b)
				local into = flight or b.cf.Position - position
				into = Vector3.new(into.X, 0, into.Z)
				into = if into.Magnitude > 0.1 then into.Unit else Vector3.new(0, 0, 1)
				for _, h in hits do
					local i = h[1]
					b.hp[i] -= damage * h[2]
					if b.hp[i] <= 0 then
						local part = loosen(b, i)
						local away = part.Position - position
						if away.Magnitude > 0.01 then
							local kind = KIND[b.asset.chunks[i].k]
							local v = (away.Unit * 35 * h[2] + Vector3.new(0, 12, 0)) * (kind.blast or 1)
							if not kind.blast then
								blowOut(part, away.Unit, into, h[2])
							else
								part.AssemblyLinearVelocity = v
								part.AssemblyAngularVelocity = Vector3.new(away.Z, 0, -away.X).Unit * 6 * h[2] -- tumble
							end
							if kind == KIND.Crate and h[2] > SPLINTER_AT then
								burst(part, v)
							end
						end
					end
				end
				settle(b, b.cf.Position - position)
			end
		end
	end
end

-- box: tank bounding box. It is stretched ahead, so chunks let go just before the tank touches them.
function Destruction.ram(boxCFrame: CFrame, boxSize: Vector3, velocity: Vector3): number
	local speed = velocity.Magnitude
	if speed < MIN_RAM_SPEED then
		return 1
	end
	local keep = 1
	local half = boxSize / 2
	local reach = half.Magnitude
	local ahead = velocity * 0.12
	for _, b in buildings do
		if b.left > 0 and (boxCFrame.Position - b.cf.Position).Magnitude < b.asset.radius + reach + ahead.Magnitude then
			local hit = false
			for i, c in b.asset.chunks do
				if b.alive[i] and c.k ~= "Deck" then
					-- nearest point of the chunk to the tank, tested in tank space
					local tank = b.cf:PointToObjectSpace(boxCFrame.Position + ahead)
					local near = Vector3.new(
						math.clamp(tank.X, c.p[1] - c.s[1] / 2, c.p[1] + c.s[1] / 2),
						math.clamp(tank.Y, c.p[2] - c.s[2] / 2, c.p[2] + c.s[2] / 2),
						math.clamp(tank.Z, c.p[3] - c.s[3] / 2, c.p[3] + c.s[3] / 2)
					)
					local q = (boxCFrame + ahead):PointToObjectSpace(b.cf:PointToWorldSpace(near))
					if math.abs(q.X) < half.X and math.abs(q.Y) < half.Y and math.abs(q.Z) < half.Z then
						hit = true
						crack(b)
						keep = math.max(0.35, keep - KIND[c.k].drag * c.v)
						shove(loosen(b, i), boxCFrame, half.X, velocity)
					end
				end
			end
			if hit then
				settle(b, velocity)
			end
		end
	end
	-- pieces that already lie around, or fall onto the tank
	local inWay = {}
	for _, part in debris do
		if debrisKind[part] then
			local q = (boxCFrame + ahead):PointToObjectSpace(part.Position)
			if math.abs(q.X) < half.X and math.abs(q.Y) < half.Y + 0.5 and math.abs(q.Z) < half.Z then
				local v = part.AssemblyLinearVelocity
				if v.X * velocity.X + v.Y * velocity.Y + v.Z * velocity.Z < 0.7 * speed * speed then
					table.insert(inWay, part)
				end
			end
		end
	end
	for _, part in inWay do
		shove(part, boxCFrame, half.X, velocity)
	end
	return keep
end

return Destruction
