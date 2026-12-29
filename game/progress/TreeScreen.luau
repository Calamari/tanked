--!strict
-- The tech tree: every part as a card, in the order it can be researched, on one page for each war. A click on a card shows it in the bar at
-- the bottom, where scrap can be spent on it.
local GuiService = game:GetService("GuiService")
local UserInputService = game:GetService("UserInputService")

local garage = script.Parent
local TechTree = require(garage.TechTree)
local Catalog = require(garage.TankCatalog) :: any
local preview = require(garage.PartPreview)
local TankStats = require(garage.Parent:WaitForChild("Training"):WaitForChild("TankStats"))

local PAPER = Color3.fromRGB(236, 226, 200)
local DIM = Color3.fromRGB(170, 160, 136)
local PANEL = Color3.fromRGB(33, 31, 27)
local CARD = Color3.fromRGB(56, 52, 44)
local DARK = Color3.fromRGB(43, 40, 35)
local ACCENT = Color3.fromRGB(240, 160, 50)
local GREEN = Color3.fromRGB(124, 178, 92)
local FONT = Font.fromEnum(Enum.Font.Oswald)
local WIDTH, HEIGHT = 156, 128 -- of a card
local GAP_X, GAP_Y = 34, 14
local LEFT, LANE_TOP, LANE_GAP = 20, 40, 22
local HEAD, FOOT = 56, 112
local LANE_WIDTH = 5 * WIDTH + 4 * GAP_X
local BESIDE = 40 -- between two lanes side by side
local ERAS = { { "WW1", "World War I" }, { "WW2", "World War II" } }
local WIDE = LEFT * 2 + LANE_WIDTH * 2 + BESIDE + 12 -- a screen this wide shows two lanes side by side

export type Tree = {
	open: (id: string?) -> (),
	close: () -> (),
	isOpen: () -> boolean,
	refresh: (scrap: number, research: TechTree.Research) -> (),
}
type Card = { button: TextButton, edge: UIStroke, shade: Frame, bar: Frame, state: TextLabel, lines: { Frame } }

local function make(class: string, props: { [string]: any }, parent: Instance?): any
	local item = Instance.new(class) :: any
	for key, value in props do
		item[key] = value
	end
	item.Parent = parent
	return item
end

local function text(size: number, color: Color3, parent: Instance, props: { [string]: any }): TextLabel
	local item = make("TextLabel", { BackgroundTransparency = 1, FontFace = FONT, TextSize = size, TextColor3 = color, Text = "" }, nil)
	for key, value in props do
		item[key] = value
	end
	item.Parent = parent
	return item
end

local function round(item: Instance, radius: number)
	make("UICorner", { CornerRadius = UDim.new(0, radius) }, item)
end

local TreeScreen = {}

-- spend: called with a node when the player pays for it
function TreeScreen.new(kit: Instance, playerGui: Instance, spend: (string) -> ()): Tree
	local scrap = 0
	local research: TechTree.Research = {}
	local selected = "Base_LKII"
	local cards: { [string]: Card } = {}
	local built = "" -- the page and the number of lanes side by side that the cards are laid out for
	local across = 1
	local era = "WW1"
	local lanes: { number } = {} -- on this page
	local tabs: { [string]: TextButton } = {}

	local gui = make("ScreenGui", {
		Name = "TechTreeGui",
		ResetOnSpawn = false,
		DisplayOrder = 20,
		ZIndexBehavior = Enum.ZIndexBehavior.Sibling,
		IgnoreGuiInset = true,
		Enabled = false,
	}, playerGui)
	local root = make("Frame", { Active = true, BackgroundColor3 = PANEL, BackgroundTransparency = 0.04, BorderSizePixel = 0 }, gui)
	local scale = make("UIScale", {}, root)

	local head = make("Frame", { BackgroundTransparency = 1, Size = UDim2.new(1, 0, 0, HEAD) }, root)
	text(32, PAPER, head, {
		Text = "Tech tree",
		Position = UDim2.fromOffset(120, 0), -- beside Roblox's own buttons
		Size = UDim2.new(0, 120, 1, 0),
		TextXAlignment = Enum.TextXAlignment.Left,
	})
	for index, page in ERAS do
		local tab = make("TextButton", {
			Position = UDim2.fromOffset(110 + index * 140, 8),
			Size = UDim2.fromOffset(132, 40),
			BackgroundColor3 = CARD,
			FontFace = FONT,
			Text = page[2],
			TextSize = 20,
		}, head)
		round(tab, 6)
		tabs[page[1]] = tab
	end
	local purse = text(24, ACCENT, head, {
		AnchorPoint = Vector2.new(1, 0),
		Position = UDim2.new(1, -76, 0, 0),
		Size = UDim2.new(0, 260, 1, 0),
		TextXAlignment = Enum.TextXAlignment.Right,
	})
	local close = make("TextButton", {
		AnchorPoint = Vector2.new(1, 0),
		Position = UDim2.new(1, -16, 0, 8),
		Size = UDim2.fromOffset(42, 40),
		BackgroundColor3 = CARD,
		FontFace = FONT,
		Text = "X",
		TextColor3 = PAPER,
		TextSize = 22,
	}, head)
	round(close, 6)

	local field = make("ScrollingFrame", {
		Position = UDim2.fromOffset(0, HEAD),
		Size = UDim2.new(1, 0, 1, -HEAD - FOOT),
		BackgroundColor3 = DARK,
		BorderSizePixel = 0,
		ScrollBarThickness = 10,
		ScrollBarImageColor3 = ACCENT,
		CanvasSize = UDim2.new(),
	}, root)

	local foot = make("Frame", {
		AnchorPoint = Vector2.new(0, 1),
		Position = UDim2.fromScale(0, 1),
		Size = UDim2.new(1, 0, 0, FOOT),
		BackgroundTransparency = 1,
	}, root)
	local name = text(28, PAPER, foot, {
		Position = UDim2.fromOffset(24, 8),
		Size = UDim2.new(1, -350, 0, 34),
		TextXAlignment = Enum.TextXAlignment.Left,
	})
	local facts = text(20, DIM, foot, {
		Position = UDim2.fromOffset(24, 42),
		Size = UDim2.new(1, -350, 0, 26),
		TextXAlignment = Enum.TextXAlignment.Left,
	})
	local advice = text(18, PAPER, foot, {
		Position = UDim2.fromOffset(24, 68),
		Size = UDim2.new(1, -350, 0, 38),
		TextXAlignment = Enum.TextXAlignment.Left,
		TextYAlignment = Enum.TextYAlignment.Top,
		TextWrapped = true,
	})
	local pay = make("TextButton", {
		AnchorPoint = Vector2.new(1, 0.5),
		Position = UDim2.new(1, -24, 0.5, 0),
		Size = UDim2.fromOffset(280, 60),
		FontFace = FONT,
		TextSize = 24,
		TextColor3 = PAPER,
	}, foot)
	round(pay, 8)

	-- Where a lane of this page starts. Lanes in the same line are as high as the highest of them.
	local function laneAt(index: number): (number, number)
		local y = 0
		for first = 1, index - (index - 1) % across - 1, across do
			local rows = 0
			for i = first, math.min(first + across - 1, #lanes) do
				rows = math.max(rows, TechTree.lanes[lanes[i]].rows)
			end
			y += LANE_TOP + rows * (HEIGHT + GAP_Y) + LANE_GAP
		end
		return LEFT + (index - 1) % across * (LANE_WIDTH + BESIDE), y
	end

	local function place(node: TechTree.Node): (number, number)
		local x, y = laneAt(table.find(lanes, node.lane) :: number)
		return x + (node.tier - 1) * (WIDTH + GAP_X), y + LANE_TOP + (node.row - 1) * (HEIGHT + GAP_Y)
	end

	local function showSelected()
		local node = TechTree.nodes[selected]
		local points, done = TechTree.points(research, selected), TechTree.unlocked(research, selected)
		name.Text = TechTree.fullName(selected)
		local part = node.parts[1]
		facts.Text = `{TankStats.describe(part) or Catalog[part].blurb}{if done then "" else `   |   Research {points} / {node.cost}`}`
		local ready = false
		if done then
			advice.Text = "You can put it on your tank in the garage."
			pay.Text = "Unlocked"
		elseif not TechTree.open(research, selected) then
			advice.Text = `Unlock the {TechTree.fullName(node.needs :: string)} first. Destroying tanks that use this part also researches it.`
			pay.Text = "Locked"
		elseif scrap == 0 then
			advice.Text = "Earn scrap by hitting tanks and collecting supply crates."
			pay.Text = "No scrap yet"
		else
			ready = true
			local amount = math.min(scrap, node.cost - points)
			advice.Text = if points + amount >= node.cost then "Your scrap is enough to unlock it." else "What you pay is kept, you can add the rest later."
			pay.Text = if points + amount >= node.cost then `Unlock for {amount} scrap` else `Research with {amount} scrap`
		end
		pay.AutoButtonColor = ready
		pay.Active = ready
		pay.BackgroundColor3 = if ready then Color3.fromRGB(176, 106, 24) else CARD
		pay.TextTransparency = if ready then 0 else 0.4
	end

	local function draw()
		purse.Text = `{scrap} scrap`
		for page, tab in tabs do
			tab.TextColor3 = if page == era then ACCENT else DIM
			tab.BackgroundTransparency = if page == era then 0 else 0.6
		end
		for id, card in cards do
			local node = TechTree.nodes[id]
			local done, ready = TechTree.unlocked(research, id), TechTree.open(research, id)
			local points = TechTree.points(research, id)
			card.shade.Visible = not done and not ready
			card.bar.Size = UDim2.fromScale(if node.cost == 0 then 1 else points / node.cost, 1)
			card.bar.BackgroundColor3 = if done then GREEN else ACCENT
			card.state.Text = if done then "Unlocked" elseif ready or points > 0 then `{points} / {node.cost}` else `{node.cost}`
			card.state.TextColor3 = if done then GREEN else PAPER
			card.edge.Color = if id == selected then ACCENT elseif done then GREEN else DIM
			card.edge.Thickness = if id == selected then 3 else 1
			card.edge.Transparency = if id == selected or done then 0 else 0.6
			for _, line in card.lines do
				line.BackgroundColor3 = if ready then GREEN else DIM
				line.BackgroundTransparency = if ready then 0 else 0.6
			end
		end
		showSelected()
	end

	local function build()
		built = era .. across
		field:ClearAllChildren()
		table.clear(cards)
		table.clear(lanes)
		for index, lane in TechTree.lanes do
			if lane.era == era then
				table.insert(lanes, index)
			end
		end
		for index, number in lanes do
			local lane = TechTree.lanes[number]
			local x, y = laneAt(index)
			text(24, ACCENT, field, {
				Text = lane.title,
				Position = UDim2.fromOffset(x, y),
				Size = UDim2.fromOffset(300, LANE_TOP),
				TextXAlignment = Enum.TextXAlignment.Left,
			})
		end
		local _, bottom = laneAt(math.ceil(#lanes / across) * across + 1)
		field.CanvasSize = UDim2.fromOffset(LEFT * 2 + across * LANE_WIDTH + (across - 1) * BESIDE, bottom)
		for order, id in TechTree.order do
			local node = TechTree.nodes[id]
			if node.era ~= era then
				continue
			end
			local x, y = place(node)
			local lines = {}
			if node.needs and TechTree.nodes[node.needs].era == era then
				-- right out of the card before it, down or up, and into this one
				local fromX, fromY = place(TechTree.nodes[node.needs])
				local x0, y0, y1 = fromX + WIDTH, fromY + HEIGHT / 2, y + HEIGHT / 2
				local middle = x0 + GAP_X / 2
				local function line(left: number, top: number, width: number, height: number)
					table.insert(lines, make("Frame", {
						Position = UDim2.fromOffset(left, top),
						Size = UDim2.fromOffset(width, height),
						BorderSizePixel = 0,
						ZIndex = 0,
					}, field))
				end
				line(x0, y0 - 1.5, middle - x0, 3)
				line(middle - 1.5, math.min(y0, y1) - 1.5, 3, math.abs(y1 - y0) + 3)
				line(middle, y1 - 1.5, x - middle, 3)
			end
			local button = make("TextButton", {
				Position = UDim2.fromOffset(x, y),
				Size = UDim2.fromOffset(WIDTH, HEIGHT),
				BackgroundColor3 = CARD,
				Text = "",
				SelectionOrder = order,
			}, field)
			round(button, 6)
			local edge = make("UIStroke", { ApplyStrokeMode = Enum.ApplyStrokeMode.Border }, button)
			preview(kit, node.parts[1], button, 66)
			text(18, PAPER, button, { ZIndex = 2, Text = node.title, Position = UDim2.fromOffset(0, 74), Size = UDim2.new(1, 0, 0, 22) })
			local state = text(15, PAPER, button, { ZIndex = 2, Position = UDim2.fromOffset(0, 95), Size = UDim2.new(1, 0, 0, 18) })
			local track = make("Frame", {
				Position = UDim2.new(0, 10, 1, -12),
				Size = UDim2.new(1, -20, 0, 5),
				BackgroundColor3 = PANEL,
				BorderSizePixel = 0,
			}, button)
			local bar = make("Frame", { BorderSizePixel = 0 }, track)
			local shade = make("Frame", {
				Size = UDim2.fromScale(1, 1),
				BackgroundColor3 = DARK,
				BackgroundTransparency = 0.35,
				ZIndex = 1,
			}, button)
			round(shade, 6)
			cards[id] = { button = button, edge = edge, shade = shade, bar = bar, state = state, lines = lines }
			button.Activated:Connect(function()
				selected = id
				draw()
			end)
		end
	end

	local function resize()
		local screen = gui.AbsoluteSize
		local size = math.clamp(screen.Y / 760, 0.72, 1.3)
		if screen.X / WIDE > 0.8 then
			size = math.min(size, screen.X / WIDE) -- so that two lanes fit side by side
		end
		scale.Scale = size
		across = if screen.X / size >= WIDE - 1 then 2 else 1
		root.Size = UDim2.fromScale(1 / scale.Scale, 1 / scale.Scale)
	end
	resize()
	gui:GetPropertyChangedSignal("AbsoluteSize"):Connect(function()
		resize()
		if gui.Enabled and built ~= era .. across then
			build()
			draw()
		end
	end)

	local tree = {} :: Tree

	function tree.open(id)
		if id and TechTree.nodes[id] then
			selected = id
		end
		era = TechTree.nodes[selected].era
		if built ~= era .. across then
			build()
		end
		draw()
		gui.Enabled = true
		local x, y = place(TechTree.nodes[selected])
		local view = field.AbsoluteWindowSize / scale.Scale
		-- CanvasPosition counts in real pixels
		field.CanvasPosition = Vector2.new(x + WIDTH / 2 - view.X / 2, y + HEIGHT / 2 - view.Y / 2):Max(Vector2.zero) * scale.Scale
		if UserInputService.PreferredInput == Enum.PreferredInput.Gamepad then
			GuiService.SelectedObject = cards[selected].button
		end
	end

	function tree.close()
		gui.Enabled = false
		if GuiService.SelectedObject and GuiService.SelectedObject:IsDescendantOf(gui) then
			GuiService.SelectedObject = nil
		end
	end

	function tree.isOpen()
		return gui.Enabled
	end

	function tree.refresh(newScrap, newResearch)
		scrap, research = newScrap, newResearch
		if gui.Enabled then
			draw()
		end
	end

	for page, tab in tabs do
		tab.Activated:Connect(function()
			for _, id in TechTree.order do
				if TechTree.nodes[id].era == page and page ~= era then
					tree.open(id) -- the first card of that page
					break
				end
			end
		end)
	end
	close.Activated:Connect(tree.close)
	pay.Activated:Connect(function()
		if pay.Active then
			spend(selected)
		end
	end)
	return tree
end

return TreeScreen
