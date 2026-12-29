--!strict
-- What can be researched, in which order and for how much. One scrap is one point of research.
-- Shared by server and client. Change the prices here.
local Catalog = require(script.Parent.TankCatalog) :: any

export type Research = { [string]: number | boolean } -- by node: points so far, or true once unlocked
export type Node = {
	id: string,
	parts: { string }, -- the left and right side mount are one node
	title: string,
	lane: number,
	tier: number, -- column
	row: number, -- within the lane
	cost: number,
	needs: string?, -- the node before it
}

local TIER_COST = { 0, 200, 450, 900, 1800 } -- the first tier is what everybody starts with

-- share: how expensive this kind of part is. Each node: name, tier, row, what comes before it.
local LANES = {
	{ title = "Wheels", noun = "wheels", prefix = "Base_", share = 1, nodes = {
		{ "RenaultFT", 1, 1 },
		{ "LKII", 2, 1, "RenaultFT" },
		{ "Schneider", 2, 2, "RenaultFT" },
		{ "Whippet", 3, 1, "LKII" },
		{ "A7V", 3, 2, "Schneider" },
		{ "SaintChamond", 3, 3, "Schneider" },
		{ "MarkIV", 4, 1, "Whippet" },
		{ "Fiat2000", 4, 2, "A7V" },
		{ "MarkVIII", 5, 1, "MarkIV" },
		{ "Char2C", 5, 2, "Fiat2000" },
	} },
	{ title = "Hulls", noun = "hull", prefix = "Hull_", share = 1, nodes = {
		{ "RenaultFT", 1, 1 },
		{ "LKII", 2, 1, "RenaultFT" },
		{ "Schneider", 2, 2, "RenaultFT" },
		{ "Whippet", 3, 1, "LKII" },
		{ "A7V", 3, 2, "Schneider" },
		{ "SaintChamond", 3, 3, "Schneider" },
		{ "MarkIV", 4, 1, "Whippet" },
		{ "Fiat2000", 4, 2, "A7V" },
		{ "MarkVIII", 5, 1, "MarkIV" },
		{ "Char2C", 5, 2, "Fiat2000" },
	} },
	{ title = "Turrets", noun = "turret", prefix = "Turret_", share = 0.8, nodes = {
		{ "RenaultFT", 1, 1 },
		{ "Girod", 2, 1, "RenaultFT" },
		{ "LKII", 2, 2, "RenaultFT" },
		{ "Lincoln", 3, 1, "Girod" },
		{ "A7V", 3, 2, "LKII" },
		{ "Fiat2000", 4, 1, "Lincoln" },
		{ "Char2CRear", 4, 2, "A7V" },
		{ "Char2C", 5, 2, "Char2CRear" },
	} },
	{ title = "Side mounts", noun = "side mounts", prefix = "Sponson_", share = 0.7, nodes = {
		{ "MarkIVFemale", 2, 1 },
		{ "MarkIVMale", 3, 1, "MarkIVFemale" },
		{ "A7VU", 3, 2, "MarkIVFemale" },
		{ "MarkVIII", 4, 1, "MarkIVMale" },
		{ "KWagen", 4, 2, "A7VU" },
	} },
	{ title = "Guns", noun = "gun", prefix = "Gun_", share = 0.8, nodes = {
		{ "Puteaux37", 1, 1 },
		{ "Nordenfelt57", 2, 1, "Puteaux37" },
		{ "Fiat65", 3, 1, "Nordenfelt57" },
		{ "Schneider75", 3, 2, "Nordenfelt57" },
		{ "Flamethrower", 3, 3, "Nordenfelt57" },
		{ "6pdr57", 4, 1, "Fiat65" },
		{ "FieldGun75", 4, 2, "Schneider75" },
		{ "TrenchMortar", 4, 3, "Flamethrower" },
		{ "Krupp77", 5, 2, "FieldGun75" },
	} },
	{ title = "Machine guns", noun = "machine gun", prefix = "MG_", share = 0.4, nodes = {
		{ "Hotchkiss8", 1, 1 },
		{ "Lewis", 2, 1, "Hotchkiss8" },
		{ "Vickers", 2, 2, "Hotchkiss8" },
		{ "Fiat14", 3, 1, "Lewis" },
		{ "MG08", 3, 2, "Vickers" },
		{ "Browning", 4, 1, "Fiat14" },
		{ "Schwarzlose", 4, 2, "MG08" },
	} },
} :: { any }

local TechTree = {}
TechTree.lanes = {} :: { { title: string, noun: string, rows: number } }
TechTree.nodes = {} :: { [string]: Node }
TechTree.order = {} :: { string } -- lane by lane, tier by tier

for index, lane in LANES do
	local rows = 1
	for _, entry in lane.nodes do
		local id = lane.prefix .. entry[1]
		local parts = if lane.prefix == "Sponson_" then { id .. "_L", id .. "_R" } else { id }
		rows = math.max(rows, entry[3])
		TechTree.nodes[id] = {
			id = id,
			parts = parts,
			title = Catalog[parts[1]].title,
			lane = index,
			tier = entry[2],
			row = entry[3],
			cost = math.round(TIER_COST[entry[2]] * lane.share / 10) * 10,
			needs = if entry[4] then lane.prefix .. entry[4] else nil,
		}
		table.insert(TechTree.order, id)
	end
	TechTree.lanes[index] = { title = lane.title, noun = lane.noun, rows = rows }
end

-- The node a part belongs to. Risers have none, they come with the wheels.
function TechTree.nodeOf(partName: string): string?
	local id = if string.find(partName, "^Sponson_") then string.gsub(partName, "_[LR]$", "") else partName
	return if TechTree.nodes[id] then id else nil
end

function TechTree.unlocked(research: Research, id: string): boolean
	return TechTree.nodes[id].cost == 0 or research[id] == true
end

function TechTree.owns(research: Research, partName: string): boolean
	local id = TechTree.nodeOf(partName)
	return id == nil or TechTree.unlocked(research, id)
end

function TechTree.points(research: Research, id: string): number
	local value = research[id]
	return if TechTree.unlocked(research, id) then TechTree.nodes[id].cost elseif type(value) == "number" then value else 0
end

-- Scrap can only be spent on a node once the one before it is unlocked. Research from fights and crates needs no order.
function TechTree.open(research: Research, id: string): boolean
	local needs = TechTree.nodes[id].needs
	return needs == nil or TechTree.unlocked(research, needs)
end

-- For example "LK II hull"
function TechTree.fullName(id: string): string
	local node = TechTree.nodes[id]
	return `{node.title} {TechTree.lanes[node.lane].noun}`
end

return TechTree
