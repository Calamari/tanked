-- Tests of game/progress/Progress.luau with a stand-in for Roblox's data store and players. Run in Studio (edit mode):
-- loadstring(this file)(source of Progress.luau). Returns a list of what went wrong, or "ALL PASSED".
local source = ...
local Http = game:GetService("HttpService")
local copy = game:GetService("ReplicatedStorage").Garage:Clone()
copy.Name = "GarageTestCopy"
copy.Parent = game:GetService("ReplicatedStorage") -- its modules look beside themselves
local TankBuild, TechTree = require(copy.TankBuild), require(copy.TechTree)

local problems = {}
local function check(name, ok)
	if not ok then
		table.insert(problems, name)
	end
end

local disk = {} -- key -> JSON
local broken = false
local writes = 0
local store = {}
function store:UpdateAsync(key, change)
	task.wait(0.02)
	assert(not broken, "data store is down")
	local new, ids = change(if disk[key] then Http:JSONDecode(disk[key]) else nil)
	if new ~= nil then
		assert(ids and #ids == 1, "no user id")
		disk[key] = Http:JSONEncode(new)
		writes += 1
	end
end

local function signal()
	local list = {}
	return { list = list, Connect = function(_, f) table.insert(list, f) end }
end

-- One game server running Progress
local function newServer()
	local s = { added = signal(), removing = signal(), research = signal(), rewards = {}, close = nil }
	local services = {
		DataStoreService = { GetDataStore = function() return store end },
		HttpService = Http,
		Players = { PlayerAdded = s.added, PlayerRemoving = s.removing, GetPlayers = function() return {} end },
		ReplicatedStorage = { WaitForChild = function()
			return {
				TankBuild = TankBuild,
				TechTree = TechTree,
				Research = { OnServerEvent = s.research },
				Reward = { FireClient = function(_, _, what, id) table.insert(s.rewards, what .. " " .. tostring(id)) end },
			}
		end },
		RunService = { IsStudio = function() return false end },
		ServerScriptService = { GetAttribute = function() end, GetAttributeChangedSignal = function() return signal() end },
	}
	local fakeGame = {
		GetService = function(_, name) return services[name] end,
		BindToClose = function(_, f) s.close = f end,
	}
	local fast = setmetatable({ wait = function(t) return task.wait(math.min(t or 0, 0.05)) end }, { __index = task })
	s.api = assert(loadstring("local game, require, task, warn = ... " .. string.gsub(source, "^%-%-!strict", "", 1)))(
		fakeGame, function(m) return m end, fast, function() end)
	return s
end

local function newPlayer(id)
	local p = { UserId = id, Parent = true, at = {} }
	function p:SetAttribute(k, v) p.at[k] = v end
	function p:GetAttribute(k) return p.at[k] end
	return p
end
local function join(server, id)
	local p = newPlayer(id)
	task.spawn(server.added.list[1], p)
	local t = os.clock()
	repeat task.wait() until p.at.TankBuild or os.clock() - t > 4
	return p
end
local function leave(server, p)
	p.Parent = nil
	server.removing.list[1](p)
end

local ok, message = pcall(function()
	-- a new player starts with the starter tank's parts and nothing else
	local a = newServer()
	local p = join(a, 1)
	check("starts with wheels", p.at.TankBuild == '{"Base":"Base_RenaultFT"}')
	check("can be saved", p.at.ProgressSaved == true)
	check("owns starter hull", a.api.owns(p, "Hull_RenaultFT"))
	check("does not own LK II", not a.api.owns(p, "Hull_LKII"))

	-- scrap adds up in fractions, spending is partial and in order
	for _ = 1, 10 do
		a.api.addScrap(p, 15.05)
	end
	check("150 scrap", p.at.Scrap == 150)
	a.api.spend(p, "Hull_Whippet")
	check("locked node costs nothing", p.at.Scrap == 150)
	a.api.spend(p, "Hull_LKII")
	check("all scrap spent", p.at.Scrap == 0)
	check("150 points", Http:JSONDecode(p.at.Research).Hull_LKII == 150)
	a.api.addScrap(p, 70)
	a.research.list[1](p, "Hull_LKII")
	a.research.list[1](p, 5)
	a.research.list[1](p, "nonsense")
	check("only what was missing is paid", p.at.Scrap == 20)
	check("LK II unlocked", a.api.owns(p, "Hull_LKII") and a.rewards[#a.rewards] == "unlocked Hull_LKII")
	a.api.addResearch(p, "Sponson_KWagen", 1e6)
	check("both sides unlocked", a.api.owns(p, "Sponson_KWagen_L") and a.api.owns(p, "Sponson_KWagen_R"))
	a.api.setBuild(p, { Base = "Base_RenaultFT", Hull = "Hull_LKII" })

	-- saved, and there again on the next server
	leave(a, p)
	check("lock released", Http:JSONDecode(disk.User_1).lock == nil)
	local b = newServer()
	local q = join(b, 1)
	check("scrap is back", q.at.Scrap == 20)
	check("research is back", b.api.owns(q, "Hull_LKII") and b.api.owns(q, "Sponson_KWagen_L"))
	check("tank is back", Http:JSONDecode(q.at.TankBuild).Hull == "Hull_LKII")

	-- a server that crashed: the next one takes over, and the old one can't overwrite any more
	b.api.addScrap(q, 100)
	local c = newServer()
	local r = join(c, 1)
	check("takes over", r.at.ProgressSaved == true and r.at.Scrap ~= nil)
	c.api.addScrap(r, 1000)
	leave(c, r)
	local after = disk.User_1
	leave(b, q)
	check("old server does not overwrite", disk.User_1 == after)

	-- data store down while joining: play on, but never overwrite what is saved
	broken = true
	local d = newServer()
	local v = join(d, 1)
	check("says it is not saved", v.at.ProgressSaved == false)
	d.api.addScrap(v, 5)
	broken = false
	leave(d, v)
	check("saved data untouched", disk.User_1 == after)

	-- old or broken data
	disk.User_2 = '{"scrap":-5,"research":{"Hull_LKII":999999,"Gone":3,"Gun_Krupp77":"x"},"build":{"Base":"Base_Char2C","Hull":7}}'
	local e = newServer()
	local w = join(e, 2)
	check("bad scrap", w.at.Scrap == 0)
	check("full research counts as unlocked", e.api.owns(w, "Hull_LKII") and not e.api.owns(w, "Gun_Krupp77"))
	check("not owned wheels go", w.at.TankBuild == '{"Base":"Base_RenaultFT"}')

	-- shutting down saves everybody
	e.api.addScrap(w, 33)
	e.close()
	check("saved at shutdown", Http:JSONDecode(disk.User_2).scrap == 33)

	-- leaving while loading gives the lock back
	local f = newServer()
	local x = newPlayer(3)
	task.spawn(f.added.list[1], x)
	leave(f, x)
	task.wait(0.5)
	check("no lock left", Http:JSONDecode(disk.User_3).lock == nil)
end)
copy:Destroy()
if not ok then
	table.insert(problems, "error: " .. tostring(message))
end
return if #problems == 0 then `ALL PASSED ({writes} writes)` else table.concat(problems, "\n")
