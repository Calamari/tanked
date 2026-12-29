-- Puts scripts from GitHub into the place. Run as loadstring(source)(commit, { ["garage/PartMenu.luau"] = parent, ... }).
-- The files are those below game/. A file that is not in the place yet is created with the class its name asks for.
local commit, files = ...
local Http = game:GetService("HttpService")
local done = {}
for path, parent in files do
	local source = Http:GetAsync(`https://raw.githubusercontent.com/Calamari/tanked/{commit}/game/{path}`)
	local name = string.match(path, "([^/%.]+)[^/]*$")
	local class = if string.find(path, "%.server%.") then "Script" elseif string.find(path, "%.client%.") then "LocalScript" else "ModuleScript"
	local item = parent:FindFirstChild(name)
	if not item then
		item = Instance.new(class)
		item.Name = name
		item.Parent = parent
	end
	assert(item.ClassName == class, path .. " is a " .. item.ClassName)
	item.Source = source
	table.insert(done, name)
end
return table.concat(done, ", ")
