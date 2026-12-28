-- luau tools/tests/destruction_test.luau      (from the project root; needs the luau command line tool)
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
local function cf(p, yaw) return setmetatable({ Position = p, yaw = yaw or 0 }, C) end
local function rot(v, a) return vec(v.X * math.cos(a) + v.Z * math.sin(a), v.Y, -v.X * math.sin(a) + v.Z * math.cos(a)) end
function C.PointToWorldSpace(c, p) return c.Position + rot(p, c.yaw) end
function C.PointToObjectSpace(c, p) return rot(p - c.Position, -c.yaw) end
C.__add = function(c, v) return cf(c.Position + v, c.yaw) end
C.__mul = function(a, b) return cf(a:PointToWorldSpace(b.Position), a.yaw + b.yaw) end

local I = {}
I.__index = function(_, k) return I[k] end
function I.IsA(s, k) return k == s.class or (k == "BasePart" and s.class == "MeshPart") end
function I.Destroy(s) s.destroyed = true end
function I.Clone(s) return s end
function I.Fire(s) s.fired = (s.fired or 0) + 1 end
function I.PivotTo(s, c) s.pivot = c end
function I.GetPivot(s) return s.pivot end
function I.GetAttribute() return nil end
function I.GetDescendants(s) return s.kids end
function I.Connect() end
local function inst(class) local s = setmetatable({ class = class, kids = {} }, I); if class == "MeshPart" then s.Touched = inst("Signal"); s.CollisionGroup = "Default" end return s end

local env = {
	game = { GetService = function(_, n) return { RegisterCollisionGroup = function() end, CollisionGroupSetCollidable = function() end } end },
	Vector3 = { new = vec }, CFrame = { new = cf }, Instance = { new = inst },
	Enum = setmetatable({}, { __index = function() return setmetatable({}, { __index = function(_, k) return k end }) end }),
	task = { delay = function() end, wait = function() end }, warn = print,
	script = { Parent = { Support = "../../game/Support", DesertCatalog = "../../game/DesertCatalog", DesertMap = "../../game/DesertMap", Destruction = "../../game/Destruction" } },
}
local Support, Catalog = require("../../game/Support"), require("../../game/DesertCatalog")
for k, v in env do getfenv(1)[k] = v end
local D = LOAD_DESTRUCTION(env)

local function spawnAsset(name, pos, yaw)
	local m = inst("Model"); m.Name = name; m.pivot = cf(pos or vec(), yaw)
	for _, c in Catalog[name].chunks do
		local p = inst("MeshPart"); p.Name = name .. "_" .. c.n; p.Position = m.pivot:PointToWorldSpace(vec(c.p[1], c.p[2], c.p[3])); p.AssemblyLinearVelocity = vec(); table.insert(m.kids, p)
	end
	local i = inst("MeshPart"); i.Name = name .. "_Intact"; table.insert(m.kids, i)
	return D.add(m), i
end
local fails = 0
local function expect(ok, what) if not ok then fails += 1; print("FAIL", what) end end

local names = {}
for n in Catalog do table.insert(names, n) end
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
		expect(intact.destroyed, n .. " intact mesh stays after a hit")
		expect(#Support.solve(a, b.alive) == 0, n .. " leaves floating chunks")
		local count = 0
		for _ in b.alive do count += 1 end
		expect(count == b.left, n .. " count drifts")
		D.remove(b.model)
	end
	-- a tank drives through from the front, and leaves its path clear
	local b = spawnAsset(n, vec(-30, 0, 20), -0.4)
	local x = if n == "Market_Gate" then 20 else 0
	local before = b.left
	for s = -60, 60 do
		local p = b.cf:PointToWorldSpace(vec(x, 4.6, s))
		D.ram(cf(p, b.cf.yaw), vec(11, 9, 28), rot(vec(0, 0, 15), b.cf.yaw))
	end
	expect(b.left < before, n .. " ignores a tank")
	for i, c in a.chunks do
		if b.alive[i] then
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
print(if fails == 0 then "ALL PASSED" else fails .. " FAILED")
