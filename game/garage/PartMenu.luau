--!strict
-- The panel at the bottom of the screen: one card per part that fits the selected slot.
local Players = game:GetService("Players")

local Catalog = require(script.Parent.TankCatalog)
local TankStats = require(script.Parent.Parent:WaitForChild("Training"):WaitForChild("TankStats"))

local PAPER = Color3.fromRGB(236, 226, 200)
local DIM = Color3.fromRGB(170, 160, 136)
local PANEL = Color3.fromRGB(33, 31, 27)
local CARD = Color3.fromRGB(56, 52, 44)
local ACCENT = Color3.fromRGB(240, 160, 50)
local RED = Color3.fromRGB(150, 58, 44)
local FONT = Font.fromEnum(Enum.Font.Oswald)
local CARD_WIDTH = 150
local MAX_CARDS = 6 -- in view at once, the rest is reached by scrolling

export type Menu = {
	gui: ScreenGui,
	show: (title: string, options: { string }, current: string?, removable: boolean) -> (),
	hide: () -> (),
	setHint: (text: string) -> (),
	setTip: (text: string?, at: Vector2?) -> (),
	picked: RBXScriptSignal, -- (partName)
	removed: RBXScriptSignal,
	closed: RBXScriptSignal,
}

local function make(class: string, props: { [string]: any }, parent: Instance?): any
	local item = Instance.new(class) :: any
	for key, value in props do
		item[key] = value
	end
	item.Parent = parent
	return item
end

local function label(text: string, size: number, color: Color3, parent: Instance, props: { [string]: any }): TextLabel
	local item = make("TextLabel", {
		BackgroundTransparency = 1,
		FontFace = FONT,
		Text = text,
		TextSize = size,
		TextColor3 = color,
	}, parent)
	for key, value in props do
		item[key] = value
	end
	return item
end

local function button(text: string, color: Color3, parent: Instance, props: { [string]: any }): TextButton
	local item = make("TextButton", {
		BackgroundColor3 = color,
		FontFace = FONT,
		Text = text,
		TextSize = 20,
		TextColor3 = PAPER,
	}, parent)
	for key, value in props do
		item[key] = value
	end
	make("UICorner", { CornerRadius = UDim.new(0, 6) }, item)
	return item
end

local function preview(kit: Instance, partName: string, parent: Instance)
	local source = kit:FindFirstChild(partName)
	if not source or not source:IsA("Model") then
		return
	end
	local view = make("ViewportFrame", {
		BackgroundTransparency = 1,
		Position = UDim2.fromOffset(6, 6),
		Size = UDim2.new(1, -12, 0, 92),
		Ambient = Color3.fromRGB(150, 145, 135),
		LightColor = Color3.fromRGB(255, 240, 215),
		LightDirection = Vector3.new(0.6, -1, 0.7),
	}, parent)
	local copy = source:Clone()
	copy:PivotTo(CFrame.identity)
	for _, mesh in copy:GetDescendants() do
		-- ViewportFrames don't draw SurfaceAppearances, but they do draw the plain texture. Game scripts can't read
		-- it from the SurfaceAppearance, so tools/import_tank_kit.luau leaves it in an attribute.
		local texture = mesh:GetAttribute("Texture")
		if texture and mesh:IsA("MeshPart") then
			mesh.TextureID = texture
			mesh:ClearAllChildren()
		end
	end
	copy.Parent = view
	local box, size = copy:GetBoundingBox()
	local camera = make("Camera", { FieldOfView = 25 }, view)
	-- From the front right and a bit above. The card is wider than high, so the height decides the distance.
	local distance = math.max(size.Y, size.Magnitude * 0.62) / 2 / math.tan(math.rad(12.5))
	camera.CFrame = CFrame.lookAt(box.Position + Vector3.new(0.75, 0.45, -0.8).Unit * distance, box.Position)
	view.CurrentCamera = camera
end

local PartMenu = {}

function PartMenu.new(kit: Instance): Menu
	local picked = Instance.new("BindableEvent")
	local removed = Instance.new("BindableEvent")
	local closed = Instance.new("BindableEvent")

	local gui = make("ScreenGui", {
		Name = "GarageGui",
		ResetOnSpawn = false,
		ZIndexBehavior = Enum.ZIndexBehavior.Sibling,
	}, Players.LocalPlayer:WaitForChild("PlayerGui"))

	local hint = label("", 24, PAPER, gui, {
		AnchorPoint = Vector2.new(0.5, 0),
		Position = UDim2.new(0.5, 0, 0, 12),
		AutomaticSize = Enum.AutomaticSize.XY,
		BackgroundColor3 = PANEL,
		BackgroundTransparency = 0.25,
	})
	make("UIPadding", {
		PaddingLeft = UDim.new(0, 16),
		PaddingRight = UDim.new(0, 16),
		PaddingTop = UDim.new(0, 6),
		PaddingBottom = UDim.new(0, 8),
	}, hint)
	make("UICorner", { CornerRadius = UDim.new(0, 6) }, hint)
	local hintScale = make("UIScale", {}, hint)

	local tip = label("", 20, PAPER, gui, {
		AutomaticSize = Enum.AutomaticSize.XY,
		BackgroundColor3 = PANEL,
		BackgroundTransparency = 0.15,
		Visible = false,
		ZIndex = 5,
	})
	make("UIPadding", { PaddingLeft = UDim.new(0, 8), PaddingRight = UDim.new(0, 8), PaddingBottom = UDim.new(0, 3) }, tip)

	local panel = make("Frame", {
		Active = true, -- clicks on the panel must not reach the tank behind it
		AnchorPoint = Vector2.new(0.5, 1),
		Position = UDim2.new(0.5, 0, 1, -76), -- above the hotbar
		BackgroundColor3 = PANEL,
		BackgroundTransparency = 0.08,
		Visible = false,
	}, gui)
	make("UICorner", { CornerRadius = UDim.new(0, 8) }, panel)
	make("UIStroke", { Color = ACCENT, Transparency = 0.5, Thickness = 1.5 }, panel)
	local panelScale = make("UIScale", {}, panel)

	local title = label("", 28, PAPER, panel, {
		Position = UDim2.fromOffset(16, 4),
		Size = UDim2.new(1, -230, 0, 40),
		TextXAlignment = Enum.TextXAlignment.Left,
	})
	local remove = button("Remove", RED, panel, {
		AnchorPoint = Vector2.new(1, 0),
		Position = UDim2.new(1, -52, 0, 8),
		Size = UDim2.fromOffset(88, 32),
	})
	local close = button("X", CARD, panel, {
		AnchorPoint = Vector2.new(1, 0),
		Position = UDim2.new(1, -12, 0, 8),
		Size = UDim2.fromOffset(32, 32),
	})
	local row = make("ScrollingFrame", {
		AnchorPoint = Vector2.new(0.5, 0),
		BackgroundTransparency = 1,
		BorderSizePixel = 0,
		Position = UDim2.new(0.5, 0, 0, 45),
		ScrollingDirection = Enum.ScrollingDirection.X,
		ScrollBarThickness = 6,
		ScrollBarImageColor3 = ACCENT,
		CanvasSize = UDim2.new(),
	}, panel)
	make("UIPadding", { PaddingLeft = UDim.new(0, 3), PaddingTop = UDim.new(0, 3) }, row) -- room for the frame of a card
	make("UIListLayout", {
		FillDirection = Enum.FillDirection.Horizontal,
		HorizontalAlignment = Enum.HorizontalAlignment.Left,
		Padding = UDim.new(0, 10),
		SortOrder = Enum.SortOrder.LayoutOrder,
	}, row)

	remove.Activated:Connect(function()
		removed:Fire()
	end)
	close.Activated:Connect(function()
		closed:Fire()
	end)

	local function rescale()
		local screen = gui.AbsoluteSize
		local width = math.max(panel.Size.X.Offset, 1)
		panelScale.Scale = math.clamp(math.min((screen.X - 16) / width, screen.Y / 620), 0.4, 1.25)
		hintScale.Scale = math.clamp(screen.X / 900, 0.55, 1)
	end
	gui:GetPropertyChangedSignal("AbsoluteSize"):Connect(rescale)

	local shown = "" -- the options on screen, so the cards are only rebuilt when they change
	local strokes: { [string]: UIStroke } = {}

	local menu = {} :: Menu
	menu.gui = gui
	menu.picked = picked.Event
	menu.removed = removed.Event
	menu.closed = closed.Event

	function menu.show(titleText, options, current, removable)
		title.Text = titleText
		remove.Visible = removable
		local key = table.concat(options, ",")
		if key ~= shown then
			shown = key
			table.clear(strokes)
			for _, child in row:GetChildren() do
				if child:IsA("GuiButton") then
					child:Destroy()
				end
			end
			for order, name in options do
				local card = button("", CARD, row, { Size = UDim2.fromOffset(CARD_WIDTH, 146), LayoutOrder = order })
				strokes[name] = make("UIStroke", {
					ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
					Color = ACCENT,
					Thickness = 3,
				}, card)
				preview(kit, name, card)
				label(Catalog[name].title, 20, PAPER, card, { Position = UDim2.fromOffset(0, 98), Size = UDim2.new(1, 0, 0, 24) })
				label(TankStats.describe(name) or Catalog[name].blurb, 15, DIM, card, { Position = UDim2.fromOffset(0, 120), Size = UDim2.new(1, 0, 0, 20) })
				card.Activated:Connect(function()
					picked:Fire(name)
				end)
			end
			local all = #options * (CARD_WIDTH + 10) - 4
			local seen = math.min(#options, MAX_CARDS) * (CARD_WIDTH + 10) - 4
			if #options > MAX_CARDS then
				seen += CARD_WIDTH // 3 -- half a card more, so everyone sees that the row goes on
			end
			row.Size = UDim2.fromOffset(seen, 158)
			row.CanvasSize = UDim2.fromOffset(all, 0)
			row.CanvasPosition = Vector2.zero
			panel.Size = UDim2.fromOffset(math.max(seen + 18, 420), 208)
		end
		local at = current and table.find(options, current)
		if at then -- keep the current part in view
			local left = (at - 1) * (CARD_WIDTH + 10)
			local shownWidth = row.Size.X.Offset
			local x = math.clamp(row.CanvasPosition.X, left + CARD_WIDTH + 10 - shownWidth, left)
			row.CanvasPosition = Vector2.new(math.max(x, 0), 0)
		end
		for name, stroke in strokes do
			stroke.Enabled = name == current
		end
		rescale()
		panel.Visible = true
	end

	function menu.hide()
		panel.Visible = false
	end

	function menu.setHint(text)
		hint.Text = text
		hint.Visible = text ~= ""
	end

	function menu.setTip(text, at)
		tip.Visible = text ~= nil
		if text and at then
			tip.Text = text
			tip.Position = UDim2.fromOffset(at.X + 18, at.Y + 8)
		end
	end

	rescale()
	return menu
end

return PartMenu
