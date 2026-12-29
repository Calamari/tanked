--!strict
-- What a tank consists of, and which parts may go where. Server and client both use it.
-- A build maps slot ids to part names: { Base = "Base_A7V", Hull = "Hull_A7V", ["Hull/MG_1"] = "MG_Lewis" }.
local Catalog = require(script.Parent.TankCatalog)

export type Build = { [string]: string }
export type Slot = {
	id: string,
	kind: string, -- socket type: Base, Hull, Turret, SponsonL, SponsonR, Gun, MG, Top
	part: string?,
	host: string?, -- slot id this one is mounted on
	pos: Vector3,
	yaw: number,
	riser: string?, -- filler under a hull that sits on top of the tracks
	riserPos: Vector3?,
	adapterPos: Vector3?, -- where the ring under a turret goes that is too wide for the hull
}

local TankBuild = {}

TankBuild.ADAPTER = "Turret_Adapter"
TankBuild.DEFAULT = { Base = "Base_RenaultFT" } :: Build

local function vec(p: { number }): Vector3
	return Vector3.new(p[1], p[2], p[3])
end

-- Parts whose model is not in the place yet can't be picked.
local function present(partName: string): boolean
	local kit = script.Parent:FindFirstChild("TankKit")
	return kit == nil or kit:FindFirstChild(partName) ~= nil
end

function TankBuild.fits(partName: string, kind: string): boolean
	local part = Catalog[partName]
	return part ~= nil and present(partName) and (part.slot == kind or (part.slot == "MG" and kind == "Gun"))
end

-- The long WW2 guns would hit each other on a tank with two turrets, so there both turrets and their guns are WW1.
local function tooLong(partName: string?): boolean
	local part = partName and Catalog[partName]
	return part ~= nil and part.era == "WW2" and (part.slot == "Turret" or part.slot == "Gun")
end

local function fitsSlot(partName: string, slotId: string, kind: string): boolean
	return TankBuild.fits(partName, kind) and not (string.find(slotId, "^Turret2") and tooLong(partName))
end

-- Names of the parts that fit a slot: guns before machine guns, then alphabetical.
function TankBuild.options(slot: Slot): { string }
	local kind = slot.kind
	local list = {}
	for name in Catalog do
		if fitsSlot(name, slot.id, kind) then
			table.insert(list, name)
		end
	end
	table.sort(list, function(a, b)
		local sa, sb = Catalog[a].slot, Catalog[b].slot
		if sa ~= sb then
			return sa == kind
		end
		return a < b
	end)
	return list
end

local function hullSlot(base: any, hullName: string?): Slot
	local low: any, high: any
	for _, s in base.sockets do
		if s[1] == "Hull_Low" then
			low = s
		elseif s[1] == "Hull_High" then
			high = s
		end
	end
	local hull = hullName and Catalog[hullName]
	local drops = low ~= nil and (hull == nil or hull.bottomWidth <= base.wellWidth)
	local at = if drops then low else high
	local raised = hull ~= nil and not drops and low ~= nil and base.riser ~= nil
	return {
		id = "Hull",
		kind = "Hull",
		part = hullName,
		host = "Base",
		pos = vec(at[3]),
		yaw = at[4],
		riser = if raised then base.riser else nil,
		riserPos = if raised then vec(low[3]) else nil,
	}
end

-- Every slot the build offers, filled or empty. Hosts come before what is mounted on them.
function TankBuild.slots(build: Build): { Slot }
	local list: { Slot } = {}
	local function visit(slot: Slot)
		table.insert(list, slot)
		local part = slot.part and Catalog[slot.part]
		if not part then
			return
		end
		if part.slot == "Base" then
			visit(hullSlot(part, build.Hull))
		end
		for _, s in part.sockets do
			local name, kind = s[1], s[2]
			if kind == "Hull" then
				continue
			end
			local id = if kind == "Gun" or kind == "MG" or kind == "Top" then slot.id .. "/" .. name else kind
			local pos, yaw = vec(s[3]), s[4]
			if name == "Turret_2" then
				id, yaw = "Turret2", 180 -- the rear turret looks back until the tank drives
			elseif part.sponsonFollowsHull and build.Hull and Catalog[build.Hull] then
				-- Side mounts sit on the outside of a hull that is wider than the wheels.
				pos = Vector3.new(math.sign(pos.X) * math.max(math.abs(pos.X), Catalog[build.Hull].sideX), pos.Y, pos.Z)
			end
			local mounted = build[id]
			local adapterPos: Vector3? = nil
			if kind == "Turret" and mounted and Catalog[mounted] and Catalog[mounted].wide and not part.wideRing then
				adapterPos = pos
				pos += Vector3.new(0, Catalog[TankBuild.ADAPTER].height, 0)
			end
			visit({ id = id, kind = kind, part = mounted, host = slot.id, pos = pos, yaw = yaw, adapterPos = adapterPos })
		end
	end
	visit({ id = "Base", kind = "Base", part = build.Base, pos = Vector3.zero, yaw = 0 })
	return list
end

function TankBuild.slot(build: Build, id: string): Slot?
	for _, slot in TankBuild.slots(build) do
		if slot.id == id then
			return slot
		end
	end
	return nil
end

local function keepFitting(build: Build, allowed: ((string) -> boolean)?): Build
	local result: Build = {}
	for _, s in TankBuild.slots(build) do
		if s.id == "Turret2" and (tooLong(result.Turret) or tooLong(result["Turret/Gun_1"])) then
			continue -- the first turret comes first in the list
		end
		if s.host and not result[s.host] then
			continue
		end
		if s.part and fitsSlot(s.part, s.id, s.kind) and (not allowed or allowed(s.part)) then
			result[s.id] = s.part
		end
	end
	return result
end

-- A new build with one slot changed (nil removes the part), or nil if that is not allowed.
-- Mounted parts stay on when the new part has the same socket, otherwise they are dropped.
function TankBuild.set(build: Build, id: string, partName: string?): Build?
	local slot = TankBuild.slot(build, id)
	if not slot then
		return nil
	end
	if partName == nil then
		if id == "Base" then
			return nil
		end
	elseif not fitsSlot(partName, id, slot.kind) then
		return nil
	end
	local wanted = table.clone(build)
	wanted[id] = partName :: any
	if id == "Turret2" and partName then -- makes room: what was picked last stays
		for _, other in { "Turret", "Turret/Gun_1" } do
			if tooLong(wanted[other]) then
				wanted[other] = nil :: any
			end
		end
	end
	return keepFitting(wanted, nil)
end

-- What is left of a saved build: only parts that still exist, fit and are allowed. Nil without wheels.
function TankBuild.clean(saved: { [any]: any }, allowed: (string) -> boolean): Build?
	local build: Build = {}
	for id, name in saved do
		if type(id) == "string" and type(name) == "string" and Catalog[name] then
			build[id] = name
		end
	end
	if not build.Base or not TankBuild.fits(build.Base, "Base") or not allowed(build.Base) then
		return nil
	end
	return keepFitting(build, allowed)
end

return TankBuild
