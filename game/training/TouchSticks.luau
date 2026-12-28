--!strict
-- Two virtual sticks for touch screens. A stick appears where the thumb lands: left half drives, right half aims.
-- A short tap on the right half fires.
local GuiService = game:GetService("GuiService")
local UserInputService = game:GetService("UserInputService")

local RADIUS = 60 -- pixels from the middle to full deflection
local TAP_TIME = 0.25
local TAP_MOVE = 14

type Stick = {
	base: Frame,
	knob: Frame,
	home: UDim2,
	touch: InputObject?,
	start: Vector2,
	since: number,
	moved: number,
	value: Vector2,
}

local TouchSticks = {}

local function disc(size: number, transparency: number, parent: Instance): Frame
	local frame = Instance.new("Frame")
	frame.AnchorPoint = Vector2.new(0.5, 0.5)
	frame.Size = UDim2.fromOffset(size, size)
	frame.BackgroundColor3 = Color3.fromRGB(236, 226, 200)
	frame.BackgroundTransparency = transparency
	frame.Parent = parent
	local corner = Instance.new("UICorner")
	corner.CornerRadius = UDim.new(0.5, 0)
	corner.Parent = frame
	return frame
end

local function newStick(home: UDim2, parent: Instance): Stick
	local base = disc(RADIUS * 2, 0.8, parent)
	base.Position = home
	local knob = disc(RADIUS * 0.9, 0.4, base)
	knob.Position = UDim2.fromScale(0.5, 0.5)
	return { base = base, knob = knob, home = home, touch = nil, start = Vector2.zero, since = 0, moved = 0, value = Vector2.zero }
end

function TouchSticks.new(gui: ScreenGui, onTap: () -> ())
	local layer = Instance.new("Frame")
	layer.Name = "Sticks"
	layer.BackgroundTransparency = 1
	layer.Size = UDim2.fromScale(1, 1)
	layer.Visible = false
	layer.Parent = gui
	local left = newStick(UDim2.new(0, 110, 1, -110), layer)
	local right = newStick(UDim2.new(1, -110, 1, -110), layer)

	local function release(stick: Stick)
		stick.touch = nil
		stick.value = Vector2.zero
		stick.base.Position = stick.home
		stick.knob.Position = UDim2.fromScale(0.5, 0.5)
	end

	UserInputService.TouchStarted:Connect(function(touch, processed)
		if not layer.Visible or processed then
			return
		end
		local at = Vector2.new(touch.Position.X, touch.Position.Y)
		local stick = if at.X < layer.AbsoluteSize.X / 2 then left else right
		if stick.touch then
			return
		end
		stick.touch, stick.start, stick.since, stick.moved = touch, at, os.clock(), 0
		-- Touch positions leave out the top bar, the layer may not.
		local inset = if gui.IgnoreGuiInset then GuiService:GetGuiInset() else Vector2.zero
		stick.base.Position = UDim2.fromOffset(at.X + inset.X, at.Y + inset.Y)
	end)
	UserInputService.TouchMoved:Connect(function(touch)
		for _, stick in { left, right } do
			if stick.touch == touch then
				local offset = Vector2.new(touch.Position.X, touch.Position.Y) - stick.start
				stick.moved = math.max(stick.moved, offset.Magnitude)
				if offset.Magnitude > RADIUS then
					offset = offset.Unit * RADIUS
				end
				stick.knob.Position = UDim2.new(0.5, offset.X, 0.5, offset.Y)
				stick.value = Vector2.new(offset.X, -offset.Y) / RADIUS
			end
		end
	end)
	UserInputService.TouchEnded:Connect(function(touch)
		for _, stick in { left, right } do
			if stick.touch == touch then
				local tapped = os.clock() - stick.since < TAP_TIME and stick.moved < TAP_MOVE
				release(stick)
				if stick == right and tapped and layer.Visible then
					onTap()
				end
			end
		end
	end)

	return {
		show = function(visible: boolean)
			if layer.Visible ~= visible then
				layer.Visible = visible
				release(left)
				release(right)
			end
		end,
		drive = function(): Vector2
			return left.value
		end,
		aim = function(): Vector2
			return right.value
		end,
	}
end

return TouchSticks
