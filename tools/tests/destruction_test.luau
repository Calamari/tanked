-- run with tools/tests/run.sh
-- Runs the real game modules against small stand-ins for Roblox types. Physics itself is not simulated.
local V = {}
V.__index = function(v, k)
	if k == "Magnitude" then return math.sqrt(v.X ^ 2 + v.Y ^ 2 + v.Z ^ 2) end
	if k == "Unit" then return v / v.Magnitude end
	return V[k]
end
local function vec(x, y, z) return setmetatable({ X = x or 0, Y = y or 0, Z = z or 0 }, V) end
V.__add = function(a, b) return vec(a.X + b.X, a.Y + b.Y, a.Z + b.Z) end
V.__sub = function(a, b) return vec(a.X - b.X, a.Y - b.Y, a.Z - b.Z) end
V.__mul = function(a, b) if type(b) == "number" then return vec(a.X * b, a.Y * b, a.Z * b) end return vec(a.X * b.X, a.Y * b.Y, a.Z * b.Z) end
V.__div = function(a, b) return vec(a.X / b, a.Y / b, a.Z / b) end
function V.Cross(a, b) return vec(a.Y * b.Z - a.Z * b.Y, a.Z * b.X - a.X * b.Z, a.X * b.Y - a.Y * b.X) end
local C = {}
C.__index = function(c, k) return C[k] end
local function cf(p, yaw, z) if type(p) == "number" then return cf(vec(p, yaw, z)) end return setmetatable({ Position = p, yaw = yaw or 0 }, C) end
local function rot(v, a) return vec(v.X * math.cos(a) + v.Z * math.sin(a), v.Y, -v.X * math.sin(a) + v.Z * math.cos(a)) end
function C.PointToWorldSpace(c, p) return c.Position + rot(p, c.yaw) end
function C.PointToObjectSpace(c, p) return rot(p - c.Position, -c.yaw) end
C.__add = function(c, v) return cf(c.Position + v, c.yaw) end
C.__mul = function(a, b) return cf(a:PointToWorldSpace(b.Position), a.yaw + b.yaw) end

local I = {}
I.__index = function(_, k) return I[k] end
function I.IsA(s, k) return k == s.class or (k == "BasePart" and s.class == "MeshPart") end
function I.Destroy(s) s.destroyed = true end
function I.Clone(s)
	local c = setmetatable({}, I)
	for k, v in s do c[k] = v end
	c.kids = {}
	for i, k in s.kids do c.kids[i] = k:Clone() end
	return c
end
function I.FindFirstChild(s, n) for _, k in s.kids do if k.Name == n then return k end end return nil end
function I.Fire(s, ...) s.fired = (s.fired or 0) + 1; for _, f in s.listeners or {} do f(...) end end
function I.PivotTo(s, c)
	s.pivot = c
	for _, k in s.kids do if k.rel then k.Position = c:PointToWorldSpace(k.rel) end end
end
function I.IsDescendantOf(s, other) return s.Parent == other end
function I.GetPivot(s) return s.pivot end
function I.GetAttribute() return nil end
function I.SetAttribute() end
function I.AddTag(s, tag) s.tag = tag end
function I.CanSetNetworkOwnership() return true end
function I.SetNetworkOwner() end
function I.GetDescendants(s) return s.kids end
function I.Connect(s, f) s.listeners = s.listeners or {}; table.insert(s.listeners, f) end
local function inst(class) local s = setmetatable({ class = class, kids = {} }, I); if class == "BindableEvent" then s.Event = s elseif class == "MeshPart" then s.Touched = inst("Signal"); s.CollisionGroup = "Default" end return s end

local timers = {}
local env = {
	workspace = inst("Workspace"),
	game = { GetService = function(_, n) return { RegisterCollisionGroup = function() end, CollisionGroupSetCollidable = function() end } end },
	Vector3 = { new = vec }, Color3 = { fromRGB = function() return 0 end }, Region3 = { new = function() return 0 end }, CFrame = { new = cf, Angles = function(_, y) return cf(vec(), y) end }, Instance = { new = inst },
	Enum = setmetatable({}, { __index = function() return setmetatable({}, { __index = function(_, k) return k end }) end }),
	task = { delay = function(t, f) table.insert(timers, { t, f }) end, wait = function() end }, warn = print,
	script = { Parent = { Support = "../../game/Support", DesertCatalog = "../../game/DesertCatalog", DesertMap = "../../game/DesertMap", VillageCatalog = "", VillageMap = "", Destruction = "../../game/Destruction" } },
}
local KIT = ({ ... })[1] or "Desert"
local Support = require("../../game/Support")
local Kits = { Desert = require("../../game/DesertCatalog"), Village = require("../../game/VillageCatalog") }
local Catalog, Every = Kits[KIT], {}
for _, k in Kits do for n, a in k do assert(not Every[n], "name used twice: " .. n); Every[n] = a end end
for k, v in env do getfenv(1)[k] = v end
local D = LOAD_DESTRUCTION(env)

local function spawnAsset(name, pos, yaw)
	local m = inst("Model"); m.Name = name; m.pivot = cf(pos or vec(), yaw)
	for _, c in Every[name].chunks do
		local p = inst("MeshPart"); p.Name = name .. "_" .. c.n; p.Position = m.pivot:PointToWorldSpace(vec(c.p[1], c.p[2], c.p[3])); p.AssemblyLinearVelocity = vec(); p.Size = vec(c.s[1], c.s[2], c.s[3]); table.insert(m.kids, p)
	end
	local i = inst("MeshPart"); i.Name = name .. "_Intact"; table.insert(m.kids, i)
	return D.add(m), i
end
local fails = 0
local function expect(ok, what) if not ok then fails += 1; print("FAIL", what) end end

local names = {}
for n, a in Catalog do if not a.effect then table.insert(names, n) end end
table.sort(names)
for _, n in names do
	local a = Catalog[n]
	local all = {}
	for i in a.chunks do all[i] = true end
	expect(#Support.solve(a, all) == 0, n .. " must stand when intact")
	-- one shell at every chunk in turn: afterwards nothing may be left without support
	for i, c in a.chunks do
		local b, intact = spawnAsset(n, vec(100, 0, -50), 0.7)
		local w = b.cf:PointToWorldSpace(vec(c.p[1], c.p[2], c.p[3]))
		D.explode(w, 5, 500)
		expect(not b.alive[i], n .. " chunk survives a direct hit " .. c.n)
		expect(intact.tag == "Broken" and intact.CanQuery == false, n .. " intact mesh stays solid after a hit")
		expect(#Support.solve(a, b.alive) == 0, n .. " leaves floating chunks")
		local count = 0
		for _ in b.alive do count += 1 end
		expect(count == b.left, n .. " count drifts")
		D.remove(b.model)
	end
	-- a tank drives through from the front, and leaves its path clear
	local b = spawnAsset(n, vec(-30, 0, 20), -0.4)
	local x = if n == "Market_Gate" then 20 elseif n == "MarketHall" then 7.86 else 0
	local before = b.left
	for s = -60, 60 do
		local p = b.cf:PointToWorldSpace(vec(x, 4.6, s))
		D.ram(cf(p, b.cf.yaw), vec(11, 9, 28), rot(vec(0, 0, 15), b.cf.yaw))
	end
	if n == "StoneBridge" then expect(b.left == before, "a tank must be able to cross the bridge") else expect(b.left < before, n .. " ignores a tank") end
	for i, c in a.chunks do
		if b.alive[i] and c.k ~= "Deck" then
			local inPath = math.abs(c.p[1] - x) < 5.5 + c.s[1] / 2 and c.p[2] - c.s[2] / 2 < 9
			expect(not inPath, n .. " blocks the tank path " .. c.n)
		end
	end
	print(string.format("%-15s %3d chunks, after a tank: %3d standing", n, before, b.left))
	D.remove(b.model)
end
local far = spawnAsset("House_Small", vec())
D.explode(vec(200, 0, 0), 5, 500)
expect(far.left == #far.asset.chunks and not far.cracked, "distant shell must do nothing")
expect(D.ram(cf(vec(0, 4, 0)), vec(11, 9, 28), vec(0, 0, 1)) == 1, "parked tank must do nothing")
D.explode(vec(0, 5, -9), 5, 1)
expect(far.left == #far.asset.chunks, "weak hit must not break walls")

-- training targets
local kit = inst("Folder")
local function template(name)
	local m = inst("Model"); m.Name = name
	for _, c in Every[name].chunks do
		local p = inst("MeshPart"); p.Name = name .. "_" .. c.n; p.rel = vec(c.p[1], c.p[2], c.p[3]); p.Size = vec(c.s[1], c.s[2], c.s[3]); p.AssemblyLinearVelocity = vec(); table.insert(m.kids, p)
	end
	local i = inst("MeshPart"); i.Name = name .. "_Intact"; table.insert(m.kids, i)
	table.insert(kit.kids, m)
end
for n in Every do template(n) end
local MB, Map = LOAD_MAPBUILDER(env, D), require("../../game/DesertMap")
local world = inst("Folder")
D.setSplinters(kit:FindFirstChild("Splinters"))
local added = {}
local realAdd = D.add
D.add = function(m) local b = realAdd(m); added[#added + 1] = b; return b end

local m = MB.place(kit, world, "CrateStack_Pyramid", cf(vec(500, 0, 0)), 15)
local b = added[#added]
table.clear(timers)
D.explode(vec(500, 5, -2), 5, 150)
local thrown, planks, welded = 0, 0, false
for i, p in b.parts do
	if p.Anchored == false then
		thrown += 1
		if p.destroyed then planks += 1 end
	end
end
expect(thrown >= 5, "shell should clear most of a crate pyramid, cleared " .. thrown)
expect(planks >= 1 and planks <= 4 and thrown > planks, "direct hit should splinter some crates, not all: " .. planks)
print("pyramid: thrown or dropped " .. thrown .. " of " .. #b.parts .. ", splintered " .. planks)
local back = false
for _, t in table.clone(timers) do if t[1] == 15 then back = true; t[2]() end end
expect(back and m.destroyed and #added == 2, "crate stack must come back after 15 s")
expect(added[2] and not added[2].cracked and added[2].left == 10, "respawned stack must be whole")
D.explode(vec(500, 5, -2), 5, 150)
local again = 0
for _, t in timers do if t[1] == 15 then again += 1 end end
expect(again == 2, "second hit must trigger a second respawn")
local elsewhere = inst("Folder")
MB.reset(elsewhere)
expect(#added == 2, "resetting one map must leave the others alone")
MB.reset(world)
expect(#added == 3 and not added[3].cracked, "a reset brings a damaged stack back at once")
for _, t in table.clone(timers) do if t[1] == 15 then t[2]() end end
MB.reset(world)
expect(#added == 3, "after a reset the old timer must not bring it back again")

-- a tank rams a stack: crates in its way burst, the rest is thrown ahead of it
MB.place(kit, world, "CrateStack_Pyramid", cf(vec(900, 0, 0)))
local rammed = added[#added]
for s = -30, 30 do D.ram(cf(vec(900, 4.6, s)), vec(11, 9, 28), vec(0, 0, 20)) end
local burstCount, flung, dropped = 0, 0, 0 -- dropped: lay above the tank, would fall now
for _, p in rammed.parts do
	if p.destroyed then burstCount += 1
	elseif p.Anchored == false and p.AssemblyLinearVelocity.Z > 20 then flung += 1
	elseif p.Anchored == false and p.Position.Y > 9 then dropped += 1 end
end
expect(burstCount >= 3 and flung >= 1, "ramming should burst some crates and throw others: " .. burstCount .. ", " .. flung)
expect(burstCount + flung + dropped == #rammed.parts, "ramming must clear every crate")
print("rammed pyramid: burst " .. burstCount .. ", thrown " .. flung .. ", dropped " .. dropped)

-- loose wall sections stop shells, and a direct hit shatters them
MB.place(kit, world, "Wall_Straight", cf(vec(1300, 0, 0)))
local wall = added[#added]
D.ram(cf(vec(1300, 4.6, -5)), vec(11, 9, 28), vec(0, 0, 20))
local piece
for _, p in wall.parts do if p.CollisionGroup == "Wreck" and not p.destroyed then piece = p end end
expect(piece ~= nil, "wall sections must stop shells after they broke loose")
if piece then
	D.explode(piece.Position, 5, 150)
	expect(piece.destroyed, "a direct hit must shatter a loose wall section")
end

local before = D.Destroyed.fired or 0
local s = MB.place(kit, world, "Scarecrow_Target", cf(vec(-500, 0, 0)))
D.explode(vec(-500, 4.2, -1), 2, 60)
expect((D.Destroyed.fired or 0) == before + 1, "hitting a target must score exactly once")

local count = #added
local start = cf(vec(0, 0, 2000), math.pi / 2)
MB.training(kit, world, start)
expect(#added - count == #Map.training, "training course places every target")
local town = #added
MB.build(kit, world, KIT)
Map = MB.maps[KIT]
expect(#added - town == #Map.items, KIT .. " map places every asset")

-- ground: items stand on it, bridges span the stream, the terrain writer covers everything
local flying = 0
for _, item in Map.items do
	if math.abs(MB.heightAt(item[2], item[4], KIT, true) - item[3]) > 1.6 then flying += 1; print("off the ground", item[1], item[2], item[4]) end
end
expect(flying == 0, "assets must stand on the ground")
local writes, used = 0, {}
local wet = 0
env.workspace.Terrain = { WriteVoxelChannels = function(_, _, _, cells)
	writes += 1
	for _, a in cells.SolidMaterial do for _, b in a do for _, m in b do used[m] = (used[m] or 0) + 1 end end end
	for i, a in cells.LiquidOccupancy do for j, b in a do for k, w in b do
		if w > 0 then wet += 1 end
		if cells.SolidOccupancy[i][j][k] == 1 and w > 0 then fails += 1; print("water inside solid ground") end
	end end end
end }
MB.terrain(KIT)
local list = {}
for m, c in used do table.insert(list, m .. " " .. c) end
table.sort(list)
print("terrain blocks " .. writes .. ": " .. table.concat(list, ", "))
if KIT == "Desert" then expect(wet == 0, "no water in the desert") end
if KIT == "Village" then
	expect(wet > 1000, "the stream has water, cells: " .. wet)
	expect(used.Cobblestone and used.Mud and used.Grass and used.Ground and not used.Sand, "village ground materials")
	expect(math.abs(MB.heightAt(0, 0, KIT) + 5.71) < 0.1, "stream bed under the main bridge")
	expect(math.abs(MB.heightAt(0, 60, KIT)) < 0.01, "main street is level")
	-- church tower: a tank through its foot topples it, and shells at the foot do so as well
	local function tower(at) local b = spawnAsset("Church_Tower", at); return b end
	local rammed = tower(vec(5000, 0, 0))
	for s = -40, 40 do D.ram(cf(vec(5000 + s, 4.6, 0), math.pi / 2), vec(11, 9, 28), vec(15, 0, 0)) end
	expect(rammed.left == 0, "a tank through the church tower must topple it, left " .. rammed.left)
	local shot, shells = tower(vec(6000, 0, 0)), 0
	while shot.left > 0 and shells < 30 do shells += 1; D.explode(vec(6000 + (shells % 3 - 1) * 7, 3, -9), 5, 150) ; if shells > 6 then D.explode(vec(6000 + 9, 3, shells % 3 * 6 - 6), 5, 150) end end
	expect(shells >= 2 and shells <= 12, "the church tower should take a few shells, took " .. shells)
	print("church tower falls after " .. shells .. " volleys at its foot")
	local bridge = MB.place(kit, world, "StoneBridge", cf(vec(3000, 0, 0)))
	local deck = added[#added]
	D.explode(vec(3000, 0.5, 0), 5, 150)
	expect(deck.left < #deck.asset.chunks and deck.left > #deck.asset.chunks / 2, "one shell holes the bridge but does not drop all of it: " .. deck.left)
	print("bridge after one shell: " .. deck.left .. " of " .. #deck.asset.chunks)
	for i = 1, 6 do D.explode(vec(3000 + (i % 3 - 1) * 9, 0, (i - 3.5) * 5), 6, 300) end
	print("bridge after seven: " .. deck.left)
	for _, k in bridge.kids do expect(k.Name ~= "Rubble_Brick", "no rubble hanging over the stream") end
end
print(if fails == 0 then "ALL PASSED" else fails .. " FAILED")
