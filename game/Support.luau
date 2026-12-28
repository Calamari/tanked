--!strict
-- Structural solver. No Roblox APIs in here, so it can be tested outside Studio.
-- Each chunk knows its neighbours and how it holds them: 0 = carries it, 1 = side by side, 2 = holds it from above.
-- A chunk stands while a path from the ground reaches it with total cost <= m, its cost when freshly built.
-- So it falls as soon as it is held worse than the builder intended.

export type Chunk = { n: string, k: string, v: number, g: boolean, m: number, p: { number }, s: { number }, l: { number } }
export type Asset = { radius: number, collapse: number?, chunks: { Chunk } }

local Support = {}
Support.COLLAPSE_AT = 0.45 -- everything falls once less than this share of the footprint still stands (an asset can set its own limit)

function Support.solve(asset: Asset, alive: { [number]: boolean }): { number }
	local total, left = 0, 0
	local cost: { [number]: number } = {}
	local level: { number } = {}
	for i, c in asset.chunks do
		if c.g then
			total += c.v
			if alive[i] then
				left += c.v
				cost[i] = 0
				table.insert(level, i)
			end
		end
	end
	if left < (asset.collapse or Support.COLLAPSE_AT) * total then
		cost, level = {}, {}
	end
	local levels: { [number]: { number } } = { [0] = level }
	local deepest = 0
	local d = -1
	while d < deepest do
		d += 1
		local queue = levels[d] or {}
		local at = 1
		while at <= #queue do
			local i = queue[at]
			at += 1
			if cost[i] == d then
				local l = asset.chunks[i].l
				for e = 1, #l, 2 do
					local j, nd = l[e], d + l[e + 1]
					if alive[j] and nd <= asset.chunks[j].m and nd < (cost[j] or math.huge) then
						cost[j] = nd
						if nd == d then
							table.insert(queue, j)
						else
							deepest = math.max(deepest, nd)
							levels[nd] = levels[nd] or {}
							table.insert(levels[nd], j)
						end
					end
				end
			end
		end
	end
	local falling = {}
	for i in asset.chunks do
		if alive[i] and not cost[i] then
			table.insert(falling, i)
		end
	end
	return falling
end

-- Splits falling chunks into connected islands, so a tower top can come down in one piece.
function Support.islands(asset: Asset, falling: { number }): { { number } }
	local open: { [number]: boolean } = {}
	for _, i in falling do
		open[i] = true
	end
	local out = {}
	for _, start in falling do
		if open[start] then
			open[start] = nil
			local island = { start }
			local at = 1
			while at <= #island do
				local l = asset.chunks[island[at]].l
				at += 1
				for e = 1, #l, 2 do
					if open[l[e]] then
						open[l[e]] = nil
						table.insert(island, l[e])
					end
				end
			end
			table.insert(out, island)
		end
	end
	return out
end

return Support
