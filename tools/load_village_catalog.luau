-- Puts game/VillageCatalog.luau into Studio. A script there holds less than 200,000 characters and the catalog has
-- 300,000, so it becomes a module that joins two halves. Run it in edit mode:
--   loadstring(<this file>)()(<text of VillageCatalog.luau>, <folder with the game modules>)
return function(text: string, folder: Instance)
	text = text:gsub("\r", "")
	local header = "local C: { [string]: any } = {}\n"
	local start = select(2, text:find(header, 1, true)) :: number + 1
	local cut = text:find("\nC.", #text // 2, true) :: number
	local halves = { header .. text:sub(start, cut) .. "return C\n", header .. text:sub(cut + 1) }

	local old = folder:FindFirstChild("VillageCatalog")
	if old then
		old:Destroy()
	end
	local whole = Instance.new("ModuleScript")
	whole.Name = "VillageCatalog"
	whole.Source = [[-- Made by tools/load_village_catalog.luau from game/VillageCatalog.luau.
local C = {}
for _, half in { script.Half1, script.Half2 } do
	for name, asset in require(half) do
		C[name] = asset
	end
end
return C
]]
	for i, source in halves do
		local half = Instance.new("ModuleScript")
		half.Name = "Half" .. i
		half.Source = source
		half.Parent = whole
	end
	whole.Parent = folder
end
