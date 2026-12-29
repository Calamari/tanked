--!strict
-- Shows what the player has earned: the scrap count, short messages about rewards, and the tech tree.
local HttpService = game:GetService("HttpService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")
local UserInputService = game:GetService("UserInputService")

local garage = ReplicatedStorage:WaitForChild("Garage")
local TechTree = require(garage:WaitForChild("TechTree"))
local TreeScreen = require(garage:WaitForChild("TreeScreen"))
local spend = garage:WaitForChild("Research") :: RemoteEvent
local rewards = garage:WaitForChild("Reward") :: RemoteEvent
local showInTree = garage:WaitForChild("ShowInTree") :: BindableEvent
local toggle = garage:WaitForChild("TreeInput"):WaitForChild("Toggle") :: InputAction
local crates = workspace:WaitForChild("SupplyCrates")

local PAPER = Color3.fromRGB(236, 226, 200)
local PANEL = Color3.fromRGB(33, 31, 27)
local ACCENT = Color3.fromRGB(240, 160, 50)
local GREEN = Color3.fromRGB(150, 205, 112)
local BLUE = Color3.fromRGB(150, 200, 235)
local STAY = 3.5 -- seconds a message is shown
local MOST = 7 -- messages at once
local SUM_TIME = 1.2 -- scrap earned closer together than this is one message

local player = Players.LocalPlayer
local playerGui = player:WaitForChild("PlayerGui")
local tankGui = playerGui:WaitForChild("TankGui") :: ScreenGui -- shown while driving

local function make(class: string, props: { [string]: any }, parent: Instance): any
	local item = Instance.new(class) :: any
	for key, value in props do
		item[key] = value
	end
	item.Parent = parent
	return item
end

local gui = make("ScreenGui", { Name = "ProgressGui", ResetOnSpawn = false, IgnoreGuiInset = true, DisplayOrder = 6 }, playerGui)
local column = make("Frame", {
	Position = UDim2.fromOffset(16, 66),
	Size = UDim2.fromOffset(320, 300),
	BackgroundTransparency = 1,
}, gui)
make("UIListLayout", { Padding = UDim.new(0, 6), SortOrder = Enum.SortOrder.LayoutOrder }, column)

local function plate(class: string, order: number, color: Color3): any
	local item = make(class, {
		AutomaticSize = Enum.AutomaticSize.XY,
		BackgroundColor3 = PANEL,
		BackgroundTransparency = 0.25,
		FontFace = Font.fromEnum(Enum.Font.Oswald),
		LayoutOrder = order,
		TextColor3 = color,
		TextSize = 20,
	}, column)
	make("UICorner", { CornerRadius = UDim.new(0, 6) }, item)
	make("UIPadding", {
		PaddingLeft = UDim.new(0, 14),
		PaddingRight = UDim.new(0, 14),
		PaddingTop = UDim.new(0, 4),
		PaddingBottom = UDim.new(0, 6),
	}, item)
	return item
end
local button = plate("TextButton", 1, PAPER)
local purse = plate("TextLabel", 2, ACCENT)

-- Messages --------------------------------------------------------------------------------------------

local shown: { TextLabel } = {}
local count = 10

local function say(text: string, color: Color3): TextLabel
	count += 1
	local item = plate("TextLabel", count, color)
	item.Text = text
	table.insert(shown, item)
	if #shown > MOST then
		(table.remove(shown, 1) :: TextLabel):Destroy()
	end
	return item
end

local function letGo(item: TextLabel, after: number?)
	task.delay(after or STAY, function()
		local tween = TweenService:Create(item, TweenInfo.new(0.5), { TextTransparency = 1, BackgroundTransparency = 1 })
		tween:Play()
		tween.Completed:Wait()
		local at = table.find(shown, item)
		if at then
			table.remove(shown, at)
		end
		item:Destroy()
	end)
end

local sum = { amount = 0, at = 0, item = nil :: TextLabel? }
local function earned(amount: number)
	local now = os.clock()
	if now - sum.at > SUM_TIME or not sum.item or not sum.item.Parent then
		sum.amount = 0
		sum.item = say("", ACCENT)
	end
	sum.amount += amount
	sum.at = now;
	(sum.item :: TextLabel).Text = `+{sum.amount} scrap`
	task.delay(SUM_TIME, function()
		if sum.at == now and sum.item then
			letGo(sum.item)
			sum.item = nil
		end
	end)
end

rewards.OnClientEvent:Connect(function(what: string, id: string, amount: number)
	if what == "research" then
		letGo(say(`{TechTree.fullName(id)}: +{amount} research`, BLUE))
	elseif what == "unlocked" then
		letGo(say(`Unlocked: {TechTree.fullName(id)}`, GREEN))
	elseif what == "repair" then
		letGo(say(`Repaired: +{amount} health`, GREEN))
	end
end)

crates.ChildAdded:Connect(function(crate)
	local spot = crate:GetAttribute("Spot") :: Vector3
	if tankGui.Enabled and (workspace.CurrentCamera.CFrame.Position - spot).Magnitude < 1200 then
		letGo(say("Supply crate coming down. Look for the smoke", PAPER))
	end
end)

-- Scrap and tree --------------------------------------------------------------------------------------

local tree = TreeScreen.new(garage:WaitForChild("TankKit"), playerGui, function(id)
	spend:FireServer(id)
end)

local before: number? = nil
local function readScrap()
	local scrap = player:GetAttribute("Scrap") :: number?
	purse.Visible = scrap ~= nil
	if scrap then
		purse.Text = `{scrap} scrap`
		if before and scrap > before then
			earned(scrap - before)
		end
		before = scrap
	end
end

local function refresh()
	local json = player:GetAttribute("Research")
	tree.refresh(player:GetAttribute("Scrap") or 0, if type(json) == "string" then HttpService:JSONDecode(json) else {})
end

local function place()
	local driving = tankGui.Enabled
	button.Visible = not driving
	column.Position = UDim2.fromOffset(16, if driving then 106 else 66) -- below the health bar
	if driving then
		tree.close()
	end
end

local function label()
	local device = UserInputService.PreferredInput
	button.Text = if device == Enum.PreferredInput.Touch
		then "Tech tree"
		elseif device == Enum.PreferredInput.Gamepad then "Tech tree (D-pad up)"
		else "Tech tree (T)"
end

local function switch()
	if tree.isOpen() then
		tree.close()
	elseif not tankGui.Enabled then
		showInTree:Fire(nil)
	end
end

showInTree.Event:Connect(function(id: string?)
	tree.open(id)
end)
button.Activated:Connect(switch)
toggle.Pressed:Connect(switch)
tankGui:GetPropertyChangedSignal("Enabled"):Connect(place)
UserInputService:GetPropertyChangedSignal("PreferredInput"):Connect(label)
player:GetAttributeChangedSignal("Scrap"):Connect(function()
	readScrap()
	refresh()
end)
player:GetAttributeChangedSignal("Research"):Connect(refresh)

local function warnUnsaved()
	if player:GetAttribute("ProgressSaved") == false then
		letGo(say("Your progress can't be saved right now", Color3.fromRGB(255, 130, 90)), 15) -- long enough to be seen after loading
	end
end
player:GetAttributeChangedSignal("ProgressSaved"):Connect(warnUnsaved)
readScrap()
refresh()
place()
label()
warnUnsaved() -- it may have been set before this script ran
