--!strict
-- The tank on the build pad, and working on it with the wrench. Every player sees their own tank:
-- it is built on this client from the player attribute "TankBuild", which only the server changes.
local ContentProvider = game:GetService("ContentProvider")
local GuiService = game:GetService("GuiService")
local HttpService = game:GetService("HttpService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")
local UserInputService = game:GetService("UserInputService")

local REACH = 55 -- studs from the character to the picked point
local MARKER_SIZE = 2.2 -- studs
local MARKER_EXTRA = 18 -- pixels added on top, so markers stay readable from far away
local MARKER_TOUCH = 26 -- pixels a marker can always be hit from, however far away it is
local INSTALL_TIME = 0.35

local shared_ = ReplicatedStorage:WaitForChild("Garage")
local Catalog = require(shared_:WaitForChild("TankCatalog"))
local TankBuild = require(shared_:WaitForChild("TankBuild"))
local TankAssembly = require(shared_:WaitForChild("TankAssembly"))
local PartMenu = require(shared_:WaitForChild("PartMenu"))
local TechTree = require(shared_:WaitForChild("TechTree"))
local showInTree = shared_:WaitForChild("ShowInTree") :: BindableEvent -- opens the tech tree at a node
local setPart = shared_:WaitForChild("SetPart") :: RemoteEvent
local input = shared_:WaitForChild("GarageInput") :: InputContext
local kit = shared_:WaitForChild("TankKit")
local anchor = workspace:WaitForChild("Garage"):WaitForChild("TankAnchor") :: BasePart

local player = Players.LocalPlayer
local menu = PartMenu.new(kit)

local KIND_NAMES = {
	Base = "Wheels",
	Hull = "Hull",
	Turret = "Turret",
	SponsonL = "Side mount (left)",
	SponsonR = "Side mount (right)",
	Gun = "Gun",
	MG = "Machine gun",
	Top = "Roof gun",
}
local MARKER_NAMES = { SponsonL = "SIDE", SponsonR = "SIDE", MG = "MG", Gun = "GUN", Hull = "HULL", Turret = "TURRET", Top = "ROOF" }
-- How far the empty mounting points float off the armour, in the socket's own axes.
local MARKER_OFFSET = {
	Turret = Vector3.new(0, 1.6, 0),
	SponsonL = Vector3.new(-1.3, 0, 0),
	SponsonR = Vector3.new(1.3, 0, 0),
	Gun = Vector3.new(0, 0, -1),
	Top = Vector3.new(0, 0.8, 0),
	MG = Vector3.new(0, 0, -1),
}

type Marker = { id: string, kind: string, at: Vector3, gui: BillboardGui, disc: Frame, visible: boolean }

local build: TankBuild.Build? = nil
local tank: TankAssembly.Tank? = nil
local markers: { Marker } = {}
local hovered: string? = nil
local selected: string? = nil
local wrench: Tool? = nil

local highlight = Instance.new("Highlight")
highlight.FillTransparency = 1
highlight.OutlineColor = Color3.fromRGB(255, 200, 110)
highlight.Enabled = false
highlight.Parent = menu.gui

local tankParams = RaycastParams.new()
tankParams.FilterType = Enum.RaycastFilterType.Include

-- Markers -----------------------------------------------------------------------------------------

local function markerPosition(slot: TankBuild.Slot, frame: CFrame): Vector3
	if slot.kind == "Hull" then
		-- The hull socket lies down between the tracks, so float the marker above the wheels.
		local base = Catalog[(build :: TankBuild.Build).Base]
		local top = 0
		for _, mesh in base.meshes do
			top = math.max(top, mesh[1][2] + mesh[2][2] / 2)
		end
		return anchor.CFrame * Vector3.new(0, top + 1.6, 0)
	end
	return frame * (MARKER_OFFSET[slot.kind] or Vector3.zero)
end

local function addMarker(slot: TankBuild.Slot, frame: CFrame, parent: Instance)
	local at = markerPosition(slot, frame)
	local holder = Instance.new("Attachment")
	holder.Name = "Marker"
	holder.Parent = workspace.Terrain
	holder.WorldPosition = at

	local gui = Instance.new("BillboardGui")
	gui.Name = "Marker " .. slot.id
	gui.Adornee = holder
	gui.LightInfluence = 0
	gui.Size = UDim2.new(MARKER_SIZE, MARKER_EXTRA, MARKER_SIZE, MARKER_EXTRA)
	gui.StudsOffset = Vector3.new(0, 0, 1.5) -- towards the camera, so it does not sink into the armour
	gui.ResetOnSpawn = false
	gui.Destroying:Once(function()
		holder:Destroy()
	end)

	local disc = Instance.new("Frame")
	disc.AnchorPoint = Vector2.new(0.5, 0.5)
	disc.Position = UDim2.fromScale(0.5, 0.5)
	disc.Size = UDim2.fromScale(0.85, 0.85)
	disc.BackgroundColor3 = Color3.fromRGB(240, 160, 50)
	disc.BackgroundTransparency = 0.35
	disc.Parent = gui
	local corner = Instance.new("UICorner")
	corner.CornerRadius = UDim.new(0.5, 0)
	corner.Parent = disc
	local stroke = Instance.new("UIStroke")
	stroke.Color = Color3.fromRGB(255, 235, 200)
	stroke.Thickness = 2
	stroke.Parent = disc

	local text = Instance.new("TextLabel")
	text.BackgroundTransparency = 1
	text.AnchorPoint = Vector2.new(0.5, 0.5)
	text.Position = UDim2.fromScale(0.5, 0.5)
	text.Size = UDim2.fromScale(0.8, 0.5)
	text.FontFace = Font.fromEnum(Enum.Font.Oswald)
	text.Text = MARKER_NAMES[slot.kind] or slot.kind
	text.TextColor3 = Color3.new(1, 1, 1)
	text.TextScaled = true
	text.Parent = disc

	gui.Parent = parent
	table.insert(markers, { id = slot.id, kind = slot.kind, at = at, gui = gui, disc = disc, visible = true })
end

-- Tank --------------------------------------------------------------------------------------------

local research: TechTree.Research = {}

-- Everything that fits, with what the player can use in front. Second result: how many those are.
local function optionsFor(slot: TankBuild.Slot): ({ string }, number)
	local list, locked = {}, {}
	for _, name in TankBuild.options(slot) do
		table.insert(if TechTree.owns(research, name) then list else locked, name)
	end
	local usable = #list
	table.move(locked, 1, #locked, usable + 1, list)
	return list, usable
end

-- What the parts menu writes on the parts that still have to be researched.
local function locksOf(options: { string }): { [string]: string }
	local locks = {}
	for _, name in options do
		local id = TechTree.nodeOf(name)
		if id and not TechTree.unlocked(research, id) then
			locks[name] = `Locked\n{TechTree.points(research, id)} / {TechTree.nodes[id].cost}`
		end
	end
	return locks
end

local function refreshMenu()
	local slot = selected and build and TankBuild.slot(build, selected)
	if not slot then
		selected = nil
		input.Enabled = false
		menu.hide()
		return
	end
	input.Enabled = true
	local options = optionsFor(slot)
	menu.show(KIND_NAMES[slot.kind], options, slot.part, slot.part ~= nil and slot.id ~= "Base", locksOf(options))
end

local function refreshHint()
	if not build then
		menu.setHint("Loading your tank")
	elseif not wrench then
		menu.setHint("Take the wrench in your hand to work on the tank")
	elseif not build.Hull then
		menu.setHint("Click the wheels to change them, then put a hull on top")
	elseif not build.Turret then
		menu.setHint("Now place a turret on the hull")
	else
		local empty = 0
		for _, slot in TankBuild.slots(build) do
			if not slot.part then
				empty += 1
			end
		end
		menu.setHint(if empty > 0 then `{empty} free mounting points left` else "Your tank is ready")
	end
end

-- from: where the part comes from, relative to its place, in world axes.
local function animateIn(part: Model, frame: CFrame, from: Vector3, withSparks: boolean)
	local offset = Instance.new("Vector3Value")
	offset.Value = from
	offset.Changed:Connect(function(value)
		part:PivotTo(frame + value)
	end)
	part:PivotTo(frame + from)
	local tween = TweenService:Create(
		offset,
		TweenInfo.new(INSTALL_TIME, Enum.EasingStyle.Quad, Enum.EasingDirection.In),
		{ Value = Vector3.zero }
	)
	tween.Completed:Once(function()
		offset:Destroy()
		if not withSparks or not part.Parent then
			return
		end
		local spot = Instance.new("Attachment")
		spot.Parent = workspace.Terrain
		spot.WorldPosition = frame.Position
		local sparks = Instance.new("ParticleEmitter")
		sparks.Texture = "rbxasset://textures/particles/sparkles_main.dds"
		sparks.Color = ColorSequence.new(Color3.fromRGB(255, 190, 90))
		sparks.LightEmission = 1
		sparks.Size = NumberSequence.new(0.35, 0)
		sparks.Lifetime = NumberRange.new(0.25, 0.5)
		sparks.Speed = NumberRange.new(8, 16)
		sparks.SpreadAngle = Vector2.new(180, 180)
		sparks.Acceleration = Vector3.new(0, -40, 0)
		sparks.Enabled = false
		sparks.Parent = spot
		sparks:Emit(24)
		task.delay(1, spot.Destroy, spot)
	end)
	tween:Play()
end

-- A bigger part can appear where the character stands: put the character beside the tank then.
local function freeCharacter()
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	if not tank or not character or not root or not root:IsA("BasePart") then
		return
	end
	local params = OverlapParams.new()
	params.FilterType = Enum.RaycastFilterType.Include
	params.FilterDescendantsInstances = { tank.model }
	if #workspace:GetPartBoundsInBox(root.CFrame, Vector3.new(2, 4, 1), params) == 0 then
		return
	end
	local _, size = tank.model:GetBoundingBox()
	local here = anchor.CFrame:PointToObjectSpace(root.Position)
	local side = if here.X < 0 then -1 else 1
	local target = anchor.CFrame * Vector3.new(side * (size.X / 2 + 3), 3.5, here.Z)
	character:PivotTo(CFrame.new(target) * root.CFrame.Rotation)
end

local function render(new: TankBuild.Build)
	local old = build
	build = new
	if tank then
		tank.model:Destroy()
	end
	for _, marker in markers do
		marker.gui:Destroy()
	end
	table.clear(markers)
	hovered = nil

	local built = TankAssembly.assemble(new, kit, anchor.CFrame)
	tank = built
	built.model.Parent = workspace
	tankParams.FilterDescendantsInstances = { built.model }
	local moved: { [string]: Vector3 } = {} -- what is mounted on a new part comes in together with it
	for _, slot in TankBuild.slots(new) do
		local frame = built.frames[slot.id]
		local part = built.parts[slot.id]
		if not part then
			addMarker(slot, frame, menu.gui.Parent :: Instance)
		elseif old and old[slot.id] ~= slot.part then
			local small = slot.kind == "Gun" or slot.kind == "MG" or slot.kind == "Top"
			moved[slot.id] = if small then frame.LookVector * 2.5 else Vector3.new(0, 4, 0)
			animateIn(part, frame, moved[slot.id], true)
		elseif slot.host and moved[slot.host] then
			moved[slot.id] = moved[slot.host]
			animateIn(part, frame, moved[slot.id], false)
		end
	end
	if old then
		freeCharacter()
	end
	refreshMenu()
	refreshHint()
end

local function readBuild()
	local json = player:GetAttribute("TankBuild")
	if type(json) == "string" then
		render(HttpService:JSONDecode(json))
	end
end

-- Picking -----------------------------------------------------------------------------------------

local function inReach(point: Vector3): boolean
	local character = player.Character
	return character ~= nil and (character:GetPivot().Position - point).Magnitude <= REACH
end

-- point is in viewport pixels, from the top left corner of the window.
local function pick(point: Vector2): string?
	local camera = workspace.CurrentCamera
	local best: string?, bestDistance = nil, math.huge
	for _, marker in markers do
		if marker.visible and inReach(marker.at) then
			local on, inFront = camera:WorldToViewportPoint(marker.at)
			if inFront then
				local pixelsPerStud = camera.ViewportSize.Y / (2 * on.Z * math.tan(math.rad(camera.FieldOfView / 2)))
				local radius = math.max(MARKER_TOUCH, (pixelsPerStud * MARKER_SIZE + MARKER_EXTRA) / 2)
				local distance = (Vector2.new(on.X, on.Y) - point).Magnitude
				if distance <= radius and distance < bestDistance then
					best, bestDistance = marker.id, distance
				end
			end
		end
	end
	if best then
		return best
	end
	local ray = camera:ViewportPointToRay(point.X, point.Y)
	local hit = workspace:Raycast(ray.Origin, ray.Direction * 300, tankParams)
	if not hit or not inReach(hit.Position) then
		return nil
	end
	local model = hit.Instance:FindFirstAncestorWhichIsA("Model")
	while model and not model:GetAttribute("SlotId") do
		model = model:FindFirstAncestorWhichIsA("Model")
	end
	return if model then model:GetAttribute("SlotId") :: string else nil
end

local function pointer(): Vector2
	if UserInputService.PreferredInput == Enum.PreferredInput.Gamepad then
		return workspace.CurrentCamera.ViewportSize / 2
	end
	return UserInputService:GetMouseLocation()
end

local function select(id: string?)
	selected = id
	refreshMenu()
end

local function swingWrench()
	if wrench then
		-- Roblox's Animate script plays the matching tool animation and removes the value.
		local swing = Instance.new("StringValue")
		swing.Name = "toolanim"
		swing.Value = "Slash"
		swing.Parent = wrench
	end
end

local function request(partName: string?)
	local slot = selected and build and TankBuild.slot(build, selected)
	if partName and not TechTree.owns(research, partName) then
		showInTree:Fire(TechTree.nodeOf(partName))
	elseif slot and slot.part ~= partName then
		swingWrench()
		setPart:FireServer(slot.id, partName)
	end
end

local function step(direction: number)
	local slot = selected and build and TankBuild.slot(build, selected)
	if slot then
		local options, usable = optionsFor(slot)
		if usable == 0 then
			return
		end
		local index = if slot.part then table.find(options, slot.part) or 0 else 0
		if index == 0 and direction < 0 then
			index = 1
		end
		request(options[(index - 1 + direction) % usable + 1])
	end
end

-- Mounting points behind the tank are hidden, otherwise they would shine through the armour.
local function updateMarkers()
	local eye = workspace.CurrentCamera.CFrame.Position
	for _, marker in markers do
		local toMarker = marker.at - eye
		local hit = workspace:Raycast(eye, toMarker, tankParams)
		marker.visible = wrench ~= nil and (hit == nil or hit.Distance > toMarker.Magnitude - 0.6)
		marker.gui.Enabled = marker.visible
		marker.disc.BackgroundTransparency = if marker.id == hovered or marker.id == selected then 0 else 0.35
	end
end

local function updateHover()
	local point = pointer()
	local touch = UserInputService.PreferredInput == Enum.PreferredInput.Touch
	local inset = GuiService:GetGuiInset()
	local overGui = false
	for _, item in player.PlayerGui:GetGuiObjectsAtPosition(point.X - inset.X, point.Y - inset.Y) do
		if item:IsDescendantOf(menu.gui) then
			overGui = true
		end
	end
	hovered = if wrench and not touch and not overGui then pick(point) else nil

	local slot = hovered and build and TankBuild.slot(build, hovered)
	if slot then
		local name = KIND_NAMES[slot.kind]
		menu.setTip(if slot.part then `{name}: {Catalog[slot.part].title}` else `Add {string.lower(name)}`, point - inset)
	else
		menu.setTip(nil)
	end
	local shown = hovered or selected
	local model = if wrench and shown and tank then tank.parts[shown] else nil
	highlight.Adornee = model
	highlight.Enabled = model ~= nil
end

-- Wrench ------------------------------------------------------------------------------------------

-- Start with the camera behind and above the character, so the tank shows over its head.
local function aimCamera(character: Model)
	local root = character:WaitForChild("HumanoidRootPart", 10)
	if not root or not root:IsA("BasePart") then
		return
	end
	for _ = 1, 5 do -- the default camera script may still be starting up
		local target = anchor.Position + Vector3.new(0, 4, 0)
		local away = (root.Position - target) * Vector3.new(1, 0, 1)
		workspace.CurrentCamera.CFrame = CFrame.lookAt(root.Position + away.Unit * 11 + Vector3.new(0, 9, 0), target)
		RunService.PreRender:Wait()
	end
end

local function watchCharacter(character: Model)
	task.spawn(aimCamera, character)
	local function equipped(child: Instance)
		if child:IsA("Tool") and child.Name == "Wrench" then
			wrench = child
			refreshHint()
			local activated = child.Activated:Connect(function()
				if UserInputService.PreferredInput ~= Enum.PreferredInput.Touch then
					select(pick(pointer()))
				end
			end)
			child.AncestryChanged:Once(function()
				activated:Disconnect()
				wrench = nil
				select(nil)
				refreshHint()
			end)
		end
	end
	character.ChildAdded:Connect(equipped)
	for _, child in character:GetChildren() do
		equipped(child)
	end
end

UserInputService.TouchTapInWorld:Connect(function(position, processed)
	if wrench and not processed then
		select(pick(position + GuiService:GetGuiInset()))
	end
end)

menu.picked:Connect(request)
menu.removed:Connect(function()
	request(nil)
end)
menu.closed:Connect(function()
	select(nil)
end)

local function onAction(name: string, handler: () -> ())
	(input:WaitForChild(name) :: InputAction).Pressed:Connect(handler)
end
onAction("Next", function()
	step(1)
end)
onAction("Previous", function()
	step(-1)
end)
onAction("Remove", function()
	if selected ~= "Base" then
		request(nil)
	end
end)
onAction("Close", function()
	select(nil)
end)

player.CharacterAdded:Connect(watchCharacter)
if player.Character then
	watchCharacter(player.Character)
end
local function readResearch()
	local json = player:GetAttribute("Research")
	if type(json) == "string" then
		research = HttpService:JSONDecode(json)
		refreshMenu()
	end
end
showInTree.Event:Connect(function()
	select(nil) -- the tree covers the screen
end)
player:GetAttributeChangedSignal("Research"):Connect(readResearch)
readResearch()
player:GetAttributeChangedSignal("TankBuild"):Connect(readBuild)
readBuild()
refreshHint()
RunService.PreRender:Connect(function()
	updateMarkers()
	updateHover()
end)
-- Load every part ahead, otherwise new parts are white for a few seconds.
ContentProvider:PreloadAsync(kit:GetChildren())
