-- Creates what earning parts needs that is not a script: remotes and the key for the tech tree.
-- Run it in Studio's command bar (edit mode). Running it again replaces what it made before.
local garage = game:GetService("ReplicatedStorage").Garage

local function fresh(class, name, parent)
	local old = parent:FindFirstChild(name)
	if old then
		old:Destroy()
	end
	local item = Instance.new(class)
	item.Name = name
	item.Parent = parent
	return item
end
fresh("RemoteEvent", "Research", garage) -- client: spend scrap on this node of the tech tree
fresh("RemoteEvent", "Reward", garage) -- server: "research", "unlocked" or "repair", node, amount
fresh("BindableEvent", "ShowInTree", garage) -- on the client: open the tech tree, at a node

local input = fresh("InputContext", "TreeInput", garage)
local toggle = fresh("InputAction", "Toggle", input)
toggle.Type = Enum.InputActionType.Bool
fresh("InputBinding", "Keyboard", toggle).KeyCode = Enum.KeyCode.T
fresh("InputBinding", "Gamepad", toggle).KeyCode = Enum.KeyCode.DPadUp

return "remotes and input created"
