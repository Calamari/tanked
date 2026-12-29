--!strict
-- Driving: the levers in the garage, moving the own tank, turret and guns of all tanks, camera, crosshair.
-- Left stick or WASD drives, right stick or mouse aims. The turret turns relative to the hull, and the camera
-- looks where the turret should point, so it starts behind the tank.
local ContentProvider = game:GetService("ContentProvider")
local GuiService = game:GetService("GuiService")
local HttpService = game:GetService("HttpService")
local Lighting = game:GetService("Lighting")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")
local UserInputService = game:GetService("UserInputService")

local shared_ = ReplicatedStorage:WaitForChild("Training")
local TankStats = require(shared_:WaitForChild("TankStats"))
local TankEffects = require(shared_:WaitForChild("TankEffects"))
local TouchSticks = require(shared_:WaitForChild("TouchSticks"))
local RunningGear = require(shared_:WaitForChild("RunningGear"))
local Pieces = require(shared_:WaitForChild("Pieces"))
local input = shared_:WaitForChild("TankInput") :: InputContext
local garageInput = ReplicatedStorage:WaitForChild("Garage"):WaitForChild("GarageInput") :: InputContext
local driveAction = input:WaitForChild("Drive") :: InputAction
local aimAction = input:WaitForChild("Aim") :: InputAction
local fireAction = input:WaitForChild("Fire") :: InputAction

local STICK_AIM = Vector2.new(1.5, 0.7) -- radians per second at full deflection
local MOUSE_AIM = 0.0035 -- radians per pixel
local STICK_DEAD = 0.12
local SEND_EVERY = 1 / 20
local CRAWL = 6 -- studs per second a tank has at once, otherwise it could not start uphill, for example out of the stream
local FLIPPED_AFTER = 2 -- seconds on its side until the tank is put back on its tracks
local PAPER = Color3.fromRGB(236, 226, 200)
local PANEL = Color3.fromRGB(33, 31, 27)
local ACCENT = Color3.fromRGB(240, 160, 50)

local player = Players.LocalPlayer
local playerGui = player:WaitForChild("PlayerGui")

type Mine = {
	model: Model,
	chassis: BasePart,
	base: TankStats.Base,
	length: number,
	height: number,
	yaw: number, -- where the turret is
	pitch: number,
	wantYaw: number, -- where the player looks
	wantPitch: number,
	heading: number, -- smoothed direction of the hull, for the camera
	readyAt: { [number]: number },
	sentAt: number,
	flippedFor: number,
	ground: RaycastParams, -- what the tank can stand on
	sight: RaycastParams, -- what stops shells and the camera
}
local mine: Mine? = nil

-- Screen ----------------------------------------------------------------------------------------------

local function make(class: string, props: { [string]: any }, parent: Instance): any
	local item = Instance.new(class) :: any
	for key, value in props do
		item[key] = value
	end
	item.Parent = parent
	return item
end

local gui = make("ScreenGui", { Name = "TankGui", ResetOnSpawn = false, IgnoreGuiInset = true, DisplayOrder = 5, Enabled = false }, playerGui)
local cross = make("Frame", {
	AnchorPoint = Vector2.new(0.5, 0.5),
	Size = UDim2.fromOffset(34, 34),
	BackgroundTransparency = 1,
}, gui)
make("UICorner", { CornerRadius = UDim.new(0.5, 0) }, cross)
local ring = make("UIStroke", { Color = PAPER, Thickness = 2 }, cross)
make("UICorner", { CornerRadius = UDim.new(0.5, 0) }, make("Frame", {
	AnchorPoint = Vector2.new(0.5, 0.5),
	Position = UDim2.fromScale(0.5, 0.5),
	Size = UDim2.fromOffset(4, 4),
	BackgroundColor3 = PAPER,
	BorderSizePixel = 0,
}, cross))
local reload = make("Frame", {
	AnchorPoint = Vector2.new(0.5, 0),
	Position = UDim2.new(0.5, 0, 1, 8),
	Size = UDim2.fromOffset(44, 4),
	BackgroundColor3 = PANEL,
	BorderSizePixel = 0,
}, cross)
local reloadBar = make("Frame", { Size = UDim2.fromScale(1, 1), BackgroundColor3 = ACCENT, BorderSizePixel = 0 }, reload)

local function plate(class: string, props: { [string]: any }): any
	local item = make(class, {
		AutomaticSize = Enum.AutomaticSize.XY,
		BackgroundColor3 = PANEL,
		BackgroundTransparency = 0.25,
		FontFace = Font.fromEnum(Enum.Font.Oswald),
		TextColor3 = PAPER,
		TextSize = 20,
	}, gui)
	for key, value in props do
		item[key] = value
	end
	make("UICorner", { CornerRadius = UDim.new(0, 6) }, item)
	make("UIPadding", {
		PaddingLeft = UDim.new(0, 14),
		PaddingRight = UDim.new(0, 14),
		PaddingTop = UDim.new(0, 6),
		PaddingBottom = UDim.new(0, 8),
	}, item)
	return item
end
-- Health of the own tank
local healthBox = make("Frame", {
	Position = UDim2.fromOffset(16, 66),
	Size = UDim2.fromOffset(240, 34),
	BackgroundColor3 = PANEL,
	BackgroundTransparency = 0.25,
	BorderSizePixel = 0,
}, gui)
make("UICorner", { CornerRadius = UDim.new(0, 6) }, healthBox)
local healthBar = make("Frame", { Size = UDim2.fromScale(1, 1), BackgroundColor3 = ACCENT, BorderSizePixel = 0 }, healthBox)
make("UICorner", { CornerRadius = UDim.new(0, 6) }, healthBar)
local healthText = make("TextLabel", {
	Size = UDim2.fromScale(1, 1),
	BackgroundTransparency = 1,
	FontFace = Font.fromEnum(Enum.Font.Oswald),
	TextColor3 = Color3.new(1, 1, 1),
	TextStrokeTransparency = 0.5,
	TextSize = 20,
}, healthBox)

-- What the last shots did, below the crosshair
local damageText = make("TextLabel", {
	AnchorPoint = Vector2.new(0.5, 0),
	Position = UDim2.new(0.5, 0, 1, 16),
	Size = UDim2.fromOffset(200, 28),
	BackgroundTransparency = 1,
	FontFace = Font.fromEnum(Enum.Font.Oswald),
	TextStrokeTransparency = 0.3,
	TextSize = 26,
	Visible = false,
}, cross)

local help = plate("TextLabel", { AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.new(0.5, 0, 1, -16) })
local back = plate("TextButton", { AnchorPoint = Vector2.new(1, 0), Position = UDim2.new(1, -16, 0, 66), Text = "Garage" })

local overlay = make("ScreenGui", { Name = "TravelGui", ResetOnSpawn = false, IgnoreGuiInset = true, DisplayOrder = 50 }, playerGui)
local curtain = make("Frame", {
	Size = UDim2.fromScale(1, 1),
	BackgroundColor3 = Color3.fromRGB(226, 200, 156),
	BackgroundTransparency = 1,
	BorderSizePixel = 0,
}, overlay)
local notice = make("TextLabel", {
	AnchorPoint = Vector2.new(0.5, 0.5),
	Position = UDim2.fromScale(0.5, 0.35),
	AutomaticSize = Enum.AutomaticSize.XY,
	BackgroundColor3 = PANEL,
	BackgroundTransparency = 0.15,
	FontFace = Font.fromEnum(Enum.Font.Oswald),
	TextColor3 = PAPER,
	TextSize = 26,
	Visible = false,
}, overlay)
make("UIPadding", {
	PaddingLeft = UDim.new(0, 18),
	PaddingRight = UDim.new(0, 18),
	PaddingTop = UDim.new(0, 8),
	PaddingBottom = UDim.new(0, 10),
}, notice)

local function fade(transparency: number, time: number, delay: number?)
	TweenService:Create(
		curtain,
		TweenInfo.new(time, Enum.EasingStyle.Quad, Enum.EasingDirection.InOut, 0, false, delay or 0),
		{ BackgroundTransparency = transparency }
	):Play()
end

local noticeId = 0
local function say(text: string)
	noticeId += 1
	local id = noticeId
	notice.Text = text
	notice.Visible = true
	task.delay(3, function()
		if noticeId == id then
			notice.Visible = false
		end
	end)
end

local function refreshHelp()
	local device = UserInputService.PreferredInput
	if device == Enum.PreferredInput.Touch then
		help.Text = "Left thumb drives, right thumb aims, tap right to fire"
	elseif device == Enum.PreferredInput.Gamepad then
		help.Text = "Left stick: drive    Right stick: turret    R2: fire    Y: garage"
	else
		help.Text = "WASD: drive    Mouse: turret    Click: fire    G: garage"
	end
end
UserInputService:GetPropertyChangedSignal("PreferredInput"):Connect(refreshHelp)
refreshHelp()

-- Garage: lever and door ------------------------------------------------------------------------------

local garage = workspace:WaitForChild("Garage")
local levers = { "Lever" }
if ReplicatedStorage:FindFirstChild("VillageKit") then
	table.insert(levers, "VillageLever") -- leads to the village, only there with its models
end
local prompts: { ProximityPrompt } = {}
for _, name in levers do
	table.insert(prompts, garage:WaitForChild(name):WaitForChild("Box"):WaitForChild("Prompt") :: ProximityPrompt)
end
local pulled = "Lever" -- the one the player used last

local function swingLever(degrees: number)
	local arm = garage:WaitForChild(pulled):WaitForChild("Arm") :: Model
	local rest = arm:GetAttribute("Rest") :: CFrame
	local angle = Instance.new("NumberValue")
	angle.Value = -degrees
	angle.Changed:Connect(function(value)
		arm:PivotTo(rest * CFrame.Angles(math.rad(value), 0, 0))
	end)
	local tween = TweenService:Create(angle, TweenInfo.new(0.4, Enum.EasingStyle.Back), { Value = degrees })
	tween.Completed:Once(function()
		angle:Destroy()
	end)
	tween:Play()
end

-- The two door leaves slide apart, only on this player's screen.
local closed: { [BasePart]: CFrame } = {}
local function openDoor()
	local doors = garage:FindFirstChild("Doors")
	if not doors then
		return
	end
	local leaf = { DoorPlank = true, DoorBack = true, DoorFrame = true, DoorBrace = true, DoorNumber = true, Handle = true, Hanger = true, Roller = true }
	for _, part in doors:GetDescendants() do
		if part:IsA("BasePart") and (leaf[part.Name] or part.Name == "OpeningPlug") then
			closed[part] = closed[part] or part.CFrame
			if part.Name == "OpeningPlug" then
				part.Material = Enum.Material.Neon
				part.Color = Color3.fromRGB(255, 226, 170) -- daylight
			else
				local side = if part.Position.X < 0 then -15.5 else 15.5
				TweenService:Create(part, TweenInfo.new(1.5, Enum.EasingStyle.Quad), { CFrame = closed[part] + Vector3.new(side, 0, 0) }):Play()
			end
		end
	end
end
local function closeDoor()
	for part, at in closed do
		part.CFrame = at
	end
end

local function onPrompt()
	local json = player:GetAttribute("TankBuild")
	if type(json) == "string" and not TankStats.hasWeapon(HttpService:JSONDecode(json)) then
		say("Your tank needs at least one gun or machine gun first")
	end
end
for _, prompt in prompts do
	prompt.Triggered:Connect(onPrompt)
end
garageInput:GetPropertyChangedSignal("Enabled"):Connect(function()
	for _, prompt in prompts do
		prompt.Enabled = not garageInput.Enabled -- E belongs to the parts menu while it is open
	end
end)

-- Getting in and out ----------------------------------------------------------------------------------

local garageLook = {} -- effects tuned for the dim garage
local sticks

local function wrap(angle: number): number
	return (angle + math.pi) % (2 * math.pi) - math.pi
end

local function headingOf(frame: CFrame): number
	local look = frame.LookVector
	return math.atan2(-look.X, -look.Z)
end

local function enterTank()
	curtain.BackgroundTransparency = 0
	local model: Model
	repeat
		task.wait()
		local found = workspace.Tanks:FindFirstChild(player.Name)
		model = found :: Model
	until model and model:GetAttribute("Driver") == player.UserId and model.PrimaryPart
	local chassis = model.PrimaryPart :: BasePart

	for _, effect in Lighting:GetChildren() do
		if effect:IsA("DepthOfFieldEffect") or effect.Name == "GarageGrade" then
			garageLook[effect] = true
			;(effect :: any).Enabled = false
		end
	end
	local garageGui = playerGui:FindFirstChild("GarageGui")
	if garageGui then
		garageGui.Enabled = false
	end
	GuiService.TouchControlsEnabled = false

	local params = RaycastParams.new()
	params.IgnoreWater = true
	params.FilterDescendantsInstances = { model }
	params.CollisionGroup = "Tanks"
	params.RespectCanCollide = true
	local sight = RaycastParams.new()
	sight.IgnoreWater = true
	sight.FilterDescendantsInstances = { model }
	sight.CollisionGroup = "Shells"
	mine = {
		model = model,
		chassis = chassis,
		base = TankStats.drive(model:GetAttribute("BaseName") :: string, model:GetAttribute("HullName") :: string?),
		length = model:GetAttribute("Length") :: number,
		height = model:GetAttribute("Height") :: number,
		yaw = 0,
		pitch = 0,
		wantYaw = 0,
		wantPitch = 0,
		heading = headingOf(chassis.CFrame),
		readyAt = {},
		sentAt = 0,
		flippedFor = 0,
		ground = params,
		sight = sight,
	}
	workspace.CurrentCamera.CameraType = Enum.CameraType.Scriptable
	gui.Enabled = true
	input.Enabled = true

	-- Wait for the sand below, otherwise the tank falls through.
	local started = os.clock()
	while not workspace:Raycast(chassis.Position, Vector3.new(0, -20, 0), params) and os.clock() - started < 15 do
		task.wait()
	end
	shared_.Ready:FireServer()
	fade(1, 0.7, 0.2)
	Pieces.warm(ReplicatedStorage:FindFirstChild(if pulled == "VillageLever" then "VillageKit" else "DesertKit"), chassis.Position)
end

local function leaveTank()
	mine = nil
	Pieces.warm(nil)
	input.Enabled = false
	gui.Enabled = false
	sticks.show(false)
	UserInputService.MouseBehavior = Enum.MouseBehavior.Default
	UserInputService.MouseIconEnabled = true
	GuiService.TouchControlsEnabled = true
	for effect in garageLook do
		effect.Enabled = true
	end
	local garageGui = playerGui:FindFirstChild("GarageGui")
	if garageGui then
		garageGui.Enabled = true
	end
	closeDoor()
	swingLever(-35)
	workspace.CurrentCamera.CameraType = Enum.CameraType.Custom
	fade(1, 0.6, 0.3)
end

shared_.Travel.OnClientEvent:Connect(function(what: string, lever: string?)
	if what == "opening" then
		pulled = lever or "Lever"
		swingLever(35)
		openDoor()
		fade(0, 0.7, 0.9)
	elseif what == "tank" then
		enterTank()
	elseif what == "garage" then
		leaveTank()
	end
end)

local function leave()
	if mine then
		curtain.BackgroundTransparency = 0
		shared_.Leave:FireServer()
	end
end
;(input:WaitForChild("Leave") :: InputAction).Pressed:Connect(leave)
back.Activated:Connect(leave)

-- Guns ------------------------------------------------------------------------------------------------

local function muzzles(model: Model): { Attachment }
	local list = {}
	for _, item in model:GetDescendants() do
		if item:IsA("Attachment") and item.Name == "Muzzle" then
			list[item:GetAttribute("Gun") :: number] = item
		end
	end
	return list
end

local function fire()
	local me = mine
	if not me then
		return
	end
	if me.chassis.Anchored then
		return -- not ready yet, or destroyed
	end
	local now = os.clock()
	local any = false
	for index, muzzle in muzzles(me.model) do
		if now >= (me.readyAt[index] or 0) then
			me.readyAt[index] = now + TankStats.Weapons[muzzle:GetAttribute("Weapon") :: string].reload
			any = true
		end
	end
	if any then
		shared_.Fire:FireServer(me.yaw, me.pitch)
	end
end
sticks = TouchSticks.new(gui, fire)

local HEALTHY, WEAK = Color3.fromRGB(104, 158, 72), Color3.fromRGB(200, 58, 40)
local function healthOf(model: Model): (number, number)
	return (model:GetAttribute("Health") or 0) :: number, (model:GetAttribute("MaxHealth") or 1) :: number
end

local ZONES = {
	front = { "Front", Color3.fromRGB(190, 190, 185) },
	turret = { "Turret", PAPER },
	side = { "Side", Color3.fromRGB(255, 190, 70) },
	rear = { "Rear", Color3.fromRGB(255, 110, 60) },
}
local SUM_TIME = 0.8 -- hits closer together than this are added up
local lastHit = { model = nil :: Model?, zone = "", sum = 0, at = 0 }
local function showDamage(model: Model?, zone: string, damage: number, dead: boolean)
	local now = os.clock()
	if lastHit.model ~= model or lastHit.zone ~= zone or now - lastHit.at > SUM_TIME then
		lastHit.sum = 0
	end
	lastHit.model, lastHit.zone, lastHit.sum, lastHit.at = model, zone, lastHit.sum + damage, now
	damageText.Text = if dead then "Destroyed!" else `{ZONES[zone][1]} -{math.max(math.round(lastHit.sum), 1)}`
	damageText.TextColor3 = ZONES[zone][2]
	damageText.Visible = true
	task.delay(1.5, function()
		if lastHit.at == now then
			damageText.Visible = false
		end
	end)
end

shared_.Effects.OnClientEvent:Connect(function(what: string, ...)
	if what == "shots" then
		local model: Model?, shots: { { any } } = ...
		local list = if model then muzzles(model) else {}
		for _, shot in shots do
			local muzzle = list[shot[2]]
			local weapon = muzzle and TankStats.Weapons[muzzle:GetAttribute("Weapon") :: string]
			TankEffects.shot(shot[1], muzzle, shot[3], shot[4], weapon)
		end
	elseif what == "hit" then
		TankEffects.hit(...)
	elseif what == "damage" then
		showDamage(...)
	elseif what == "destroyed" then
		TankEffects.destroyed(...)
	end
end)

-- The first gun the crosshair belongs to: the one in the turret, else the first one looking ahead.
local function mainGun(me: Mine): Attachment?
	local best: Attachment? = nil
	for _, muzzle in muzzles(me.model) do
		local joint = (muzzle.Parent :: Instance):FindFirstChild("BarrelJoint") :: Weld
		if joint:GetAttribute("Forward") then
			if joint.Part0 and joint.Part0.Name == "TurretRing" then
				return muzzle
			end
			best = best or muzzle
		end
	end
	return best
end

-- Follows a shell's path to where it lands.
local function landing(me: Mine, muzzle: Attachment): Vector3
	local weapon = TankStats.Weapons[muzzle:GetAttribute("Weapon") :: string]
	local at = TankStats.shellStart(muzzle.WorldCFrame, me.chassis.Position)
	local velocity = muzzle.WorldCFrame.LookVector * weapon.speed
	local dt = 0.07
	for _ = 1, math.ceil(math.min(weapon.life or 1.8, 1.8) / dt) do
		local hit = workspace:Raycast(at, velocity * dt, me.sight)
		if hit then
			return hit.Position
		end
		at += velocity * dt
		velocity -= Vector3.new(0, TankStats.SHELL_GRAVITY * dt, 0)
	end
	return at
end

-- Every frame -----------------------------------------------------------------------------------------

local function approach(from: number, to: number, step: number): number
	return from + math.clamp(to - from, -step, step)
end

local function stick(value: Vector2): Vector2
	if value.Magnitude < STICK_DEAD then
		return Vector2.zero
	end
	return if value.Magnitude > 1 then value.Unit else value
end

local function wantedDrive(): Vector2
	return stick((driveAction:GetState() :: any) + sticks.drive())
end

local keep = 1
shared_.Slow.OnClientEvent:Connect(function(share: number)
	keep = math.min(keep, share)
end)

-- Moves the own tank. The driver's client owns its physics.
RunService.PreSimulation:Connect(function(dt)
	local me = mine
	if not me or me.chassis.Anchored or not me.chassis:IsDescendantOf(workspace) then
		return
	end
	local chassis = me.chassis
	local frame = chassis.CFrame
	local ahead, up = frame.LookVector, frame.UpVector

	me.flippedFor = if up.Y < 0.35 then me.flippedFor + dt else 0
	if me.flippedFor > FLIPPED_AFTER then
		me.flippedFor = 0
		me.model:PivotTo(CFrame.new(frame.Position + Vector3.new(0, 4, 0)) * CFrame.Angles(0, headingOf(frame), 0))
		chassis.AssemblyLinearVelocity = Vector3.zero
		chassis.AssemblyAngularVelocity = Vector3.zero
		return
	end

	local grounded = false
	for _, z in { -0.45, -0.2, 0, 0.2, 0.45 } do -- across a ditch only the two ends touch the ground
		if workspace:Raycast(frame * Vector3.new(0, 0, z * me.length), -up * 3.2, me.ground) then
			grounded = true
		end
	end
	if not grounded then
		return
	end
	local drive = wantedDrive()
	local velocity = chassis.AssemblyLinearVelocity
	local speed = velocity:Dot(ahead) * keep
	local free = keep == 1 -- not pushing through something
	keep = 1
	local target = drive.Y * (if drive.Y >= 0 then me.base.speed else me.base.reverse)
	local braking = target == 0 or target * speed < 0
	speed = approach(speed, target, me.base.accel * (if braking then 2 else 1) * dt)
	if free and not braking and math.abs(speed) < CRAWL then
		speed = math.sign(target) * math.min(CRAWL, math.abs(target))
	end
	chassis.AssemblyLinearVelocity = ahead * speed + up * velocity:Dot(up) -- tracks don't slide sideways

	local spin = chassis.AssemblyAngularVelocity
	local turn = spin:Dot(up)
	-- Without steering the tracks hold the direction, otherwise every bump in the sand turns the tank a little.
	local grip = if drive.X == 0 then 40 else 5
	chassis.AssemblyAngularVelocity = (spin - up * turn) * 0.96 + up * approach(turn, -drive.X * me.base.turn, grip * dt)
end)

local shown: { [Model]: { yaw: number, pitch: number } } = {} -- smoothed aim of the other tanks

local function pose(model: Model, yaw: number, pitch: number)
	for _, joint in model:GetDescendants() do
		if joint:IsA("Weld") then
			local rest = joint:GetAttribute("Rest") :: CFrame
			if joint.Name == "TurretJoint" then
				joint.C0 = rest * CFrame.Angles(0, yaw, 0)
			elseif joint.Name == "BarrelJoint" then
				local lift = if joint:GetAttribute("Forward") then pitch else 0
				joint.C0 = rest * CFrame.Angles(lift, 0, 0) * CFrame.new(0, 0, TankEffects.recoil(joint))
			end
		end
	end
end

local function aim(me: Mine, dt: number)
	local turn = stick((aimAction:GetState() :: any) + sticks.aim())
	local yaw, pitch = -turn.X * STICK_AIM.X * dt, turn.Y * STICK_AIM.Y * dt
	if UserInputService.PreferredInput == Enum.PreferredInput.KeyboardAndMouse then
		UserInputService.MouseBehavior = Enum.MouseBehavior.LockCenter
		UserInputService.MouseIconEnabled = false
		local mouse = UserInputService:GetMouseDelta()
		yaw -= mouse.X * MOUSE_AIM
		pitch -= mouse.Y * MOUSE_AIM
	else
		UserInputService.MouseBehavior = Enum.MouseBehavior.Default
	end
	me.wantYaw += yaw
	me.wantPitch = math.clamp(me.wantPitch + pitch, TankStats.PITCH_MIN, TankStats.PITCH_MAX)
	me.yaw = approach(me.yaw, me.wantYaw, TankStats.TURRET_SPEED * dt)
	me.pitch = approach(me.pitch, me.wantPitch, TankStats.TURRET_SPEED * dt)
	if os.clock() - me.sentAt > SEND_EVERY then
		me.sentAt = os.clock()
		shared_.Aim:FireServer(me.yaw, me.pitch, wantedDrive().Y)
	end
end

local function moveCamera(me: Mine, dt: number)
	local camera = workspace.CurrentCamera
	me.heading += wrap(headingOf(me.chassis.CFrame) - me.heading) * (1 - math.exp(-8 * dt))
	local focus = me.chassis.Position + Vector3.new(0, me.height + 2, 0)
	local turn = CFrame.Angles(0, me.heading + me.wantYaw, 0) * CFrame.Angles(me.wantPitch * 0.8 - 0.12, 0, 0)
	local offset = turn:VectorToWorldSpace(Vector3.new(0, 3, 15 + me.length * 0.7))
	local hit = workspace:Raycast(focus, offset, me.sight)
	if hit then
		offset = offset.Unit * math.max((hit.Position - focus).Magnitude - 1, 2)
	end
	camera.CFrame = CFrame.new(focus + offset) * turn
	camera.Focus = CFrame.new(focus)
end

local function drawCrosshair(me: Mine)
	local muzzle = mainGun(me)
	cross.Visible = muzzle ~= nil
	if not muzzle then
		return
	end
	local at, visible = workspace.CurrentCamera:WorldToViewportPoint(landing(me, muzzle))
	cross.Visible = visible
	cross.Position = UDim2.fromOffset(at.X, at.Y)
	local time = TankStats.Weapons[muzzle:GetAttribute("Weapon") :: string].reload
	local left = math.max((me.readyAt[muzzle:GetAttribute("Gun") :: number] or 0) - os.clock(), 0)
	reload.Visible = left > 0 and time > 0.5
	reloadBar.Size = UDim2.fromScale(1 - left / time, 1)
	ring.Color = if reload.Visible then ACCENT else PAPER
end

-- Names and health above the other tanks
type Tag = { gui: BillboardGui, bar: Frame }
local tags: { [Model]: Tag } = {}
local function drawTag(model: Model)
	local chassis = model.PrimaryPart
	local tag = tags[model]
	if not tag then
		if not chassis or not model:GetAttribute("Height") then
			return
		end
		local board = make("BillboardGui", {
			Name = "TankTag",
			Adornee = chassis,
			Size = UDim2.fromOffset(130, 34),
			StudsOffsetWorldSpace = Vector3.new(0, (model:GetAttribute("Height") :: number) + 3, 0),
			MaxDistance = 500,
			LightInfluence = 0,
			ResetOnSpawn = false,
		}, playerGui)
		make("TextLabel", {
			Size = UDim2.new(1, 0, 0, 22),
			BackgroundTransparency = 1,
			FontFace = Font.fromEnum(Enum.Font.Oswald),
			TextColor3 = PAPER,
			TextStrokeTransparency = 0.4,
			TextSize = 18,
			Text = model.Name,
		}, board)
		local back_ = make("Frame", {
			Position = UDim2.fromOffset(0, 24),
			Size = UDim2.new(1, 0, 0, 8),
			BackgroundColor3 = PANEL,
			BorderSizePixel = 0,
		}, board)
		tag = { gui = board, bar = make("Frame", { BorderSizePixel = 0 }, back_) }
		tags[model] = tag
	end
	local health, most = healthOf(model)
	tag.bar.Size = UDim2.fromScale(health / most, 1)
	tag.bar.BackgroundColor3 = WEAK:Lerp(HEALTHY, health / most)
	tag.gui.Enabled = health > 0
end

local function drawHealth(me: Mine)
	local health, most = healthOf(me.model)
	healthBar.Size = UDim2.fromScale(health / most, 1)
	healthBar.BackgroundColor3 = WEAK:Lerp(HEALTHY, health / most)
	healthText.Text = if health > 0 then `{math.ceil(health)} / {most}` else "Destroyed"
end

RunService.PreRender:Connect(function(dt)
	local me = mine
	if me and not me.model:IsDescendantOf(workspace) then
		me = nil
	end
	if me then
		sticks.show(UserInputService.PreferredInput == Enum.PreferredInput.Touch)
		if fireAction:GetState() then
			fire()
		end
		aim(me, dt)
	end
	local folder = workspace:FindFirstChild("Tanks")
	for _, model in if folder then folder:GetChildren() else {} do
		if me and model == me.model then
			pose(model, me.yaw, me.pitch)
		else
			local yaw, pitch = model:GetAttribute("TurretYaw") or 0, model:GetAttribute("GunPitch") or 0
			local seen = shown[model] or { yaw = yaw, pitch = pitch }
			local share = 1 - math.exp(-12 * dt)
			seen.yaw += (yaw - seen.yaw) * share
			seen.pitch += (pitch - seen.pitch) * share
			shown[model] = seen
			pose(model, seen.yaw, seen.pitch)
			drawTag(model)
		end
		RunningGear.step(model)
	end
	RunningGear.sweep()
	for model in shown do
		if not model.Parent then
			shown[model] = nil
		end
	end
	for model, tag in tags do
		if not model.Parent then
			tag.gui:Destroy()
			tags[model] = nil
		end
	end
	if me then
		moveCamera(me, dt)
		drawCrosshair(me)
		drawHealth(me)
	end
end)

-- Load the maps ahead. Their broken pieces only enter the world when something is hit, and must not be missing then.
ContentProvider:PreloadAsync(ReplicatedStorage:WaitForChild("DesertKit"):GetChildren())
local villageKit = ReplicatedStorage:FindFirstChild("VillageKit")
if villageKit then
	ContentProvider:PreloadAsync(villageKit:GetChildren())
end
