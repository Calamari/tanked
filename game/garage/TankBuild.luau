--!strict
-- What a tank consists of, and which parts may go where. No instances here: server and client both use it.
-- A build maps slot ids to part names: { Base = "Base_A7V", Hull = "Hull_A7V", ["Hull/MG_1"] = "MG_Lewis" }.
local Catalog = require(script.Parent.TankCatalog)

export type Build = { [string]: string }
export type Slot = {
	id: string,
	kind: string, -- socket type: Base, Hull, Turret, SponsonL, SponsonR, Gun, MG
	part: string?,
	host: string?, -- slot id this one is mounted on
	pos: Vector3,
	yaw: number,
	riser: string?, -- filler under a hull that sits on top of the tracks
	riserPos: Vector3?,
}

local TankBuild = {}

TankBuild.DEFAULT = { Base = "Base_RenaultFT" } :: Build

local function vec(p: { number }): Vector3
	return Vector3.new(p[1], p[2], p[3])
end

function TankBuild.fits(partName: string, kind: string): boolean
	local part = Catalog[partName]
	return part ~= nil and (part.slot == kind or (part.slot == "MG" and kind == "Gun"))
end

-- Part names that fit a socket type: guns before machine guns, then alphabetical.
function TankBuild.options(kind: string): { string }
	local list = {}
	for name in Catalog do
		if TankBuild.fits(name, kind) then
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
			local id = if kind == "Gun" or kind == "MG" then slot.id .. "/" .. name else kind
			visit({ id = id, kind = kind, part = build[id], host = slot.id, pos = vec(s[3]), yaw = s[4] })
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
	elseif not TankBuild.fits(partName, slot.kind) then
		return nil
	end
	local wanted = table.clone(build)
	wanted[id] = partName :: any
	local result: Build = {}
	for _, s in TankBuild.slots(wanted) do
		if s.part and TankBuild.fits(s.part, s.kind) then
			result[s.id] = s.part
		end
	end
	return result
end

return TankBuild
