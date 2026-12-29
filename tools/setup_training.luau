-- Creates everything the training ground needs that is not a script: folders, remotes, controls, the levers.
-- Run it in Studio's command bar (edit mode), again after the village models were imported. Running it again replaces what it made before.
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerScriptService = game:GetService("ServerScriptService")

local function folder(name, parent)
	local f = parent:FindFirstChild(name)
	if not f then
		f = Instance.new("Folder")
		f.Name = name
		f.Parent = parent
	end
	return f
end
local shared_ = folder("Training", ReplicatedStorage)
folder("Training", ServerScriptService)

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
fresh("UnreliableRemoteEvent", "Aim", shared_) -- client: turret yaw, gun pitch, throttle
fresh("RemoteEvent", "Fire", shared_) -- client: turret yaw, gun pitch
fresh("RemoteEvent", "Ready", shared_) -- client: the tank and the ground are loaded
fresh("RemoteEvent", "Leave", shared_) -- client: back to the garage
fresh("RemoteEvent", "Slow", shared_) -- server: share of the speed to keep after ramming something
fresh("RemoteEvent", "Effects", shared_) -- server: shots and hits
fresh("RemoteEvent", "Travel", shared_) -- server: "opening", "tank" or "garage"

local input = fresh("InputContext", "TankInput", shared_)
input.Enabled = false
input.Priority = 2000
input.Sink = true
local function action(name, kind)
	local a = fresh("InputAction", name, input)
	a.Type = kind
	return a
end
local function bind(a, name, props)
	local b = fresh("InputBinding", name, a)
	for key, value in props do
		b[key] = value
	end
end
local K = Enum.KeyCode
local drive = action("Drive", Enum.InputActionType.Direction2D)
bind(drive, "Keyboard", { Up = K.W, Down = K.S, Left = K.A, Right = K.D })
bind(drive, "Gamepad", { KeyCode = K.Thumbstick1 })
local aim = action("Aim", Enum.InputActionType.Direction2D)
bind(aim, "Keyboard", { Up = K.Up, Down = K.Down, Left = K.Left, Right = K.Right })
bind(aim, "Gamepad", { KeyCode = K.Thumbstick2 })
local fire = action("Fire", Enum.InputActionType.Bool)
bind(fire, "Mouse", { KeyCode = K.MouseLeftButton })
bind(fire, "Keyboard", { KeyCode = K.Space })
bind(fire, "Gamepad", { KeyCode = K.ButtonR2 })
local leave = action("Leave", Enum.InputActionType.Bool)
bind(leave, "Keyboard", { KeyCode = K.G })
bind(leave, "Gamepad", { KeyCode = K.ButtonY })

-- The levers stand beside the garage door: desert on the right, village on the left.
local function addLever(name, base, title, goal)
	local garage = workspace.Garage
	local lever = fresh("Model", name, garage)
	local function part(name, size, at, color, material, shape)
		local p = Instance.new("Part")
		p.Name, p.Size, p.CFrame, p.Color, p.Material = name, size, base * at, color, material
		p.Shape = shape or Enum.PartType.Block
		p.Anchored = true
		p.TopSurface, p.BottomSurface = Enum.SurfaceType.Smooth, Enum.SurfaceType.Smooth
		p.Parent = lever
		return p
	end
	local iron, metal = Color3.fromRGB(46, 50, 48), Enum.Material.Metal
	part("Foot", Vector3.new(3.4, 0.4, 3), CFrame.new(0, 0.2, 0), iron, metal)
	part("Box", Vector3.new(2.4, 2.6, 1.8), CFrame.new(0, 1.7, 0), Color3.fromRGB(52, 74, 58), metal)
	part("Stripe", Vector3.new(2.44, 0.35, 1.84), CFrame.new(0, 2.7, 0), Color3.fromRGB(226, 172, 40), metal)
	part("Slot", Vector3.new(0.5, 0.1, 1.5), CFrame.new(0, 3.02, 0), Color3.fromRGB(20, 20, 20), metal)
	local arm = Instance.new("Model")
	arm.Name = "Arm"
	arm.Parent = lever
	part("Rod", Vector3.new(0.35, 3.6, 0.35), CFrame.new(0, 4.4, 0), Color3.fromRGB(150, 150, 145), metal).Parent = arm
	part("Knob", Vector3.new(1, 1, 1), CFrame.new(0, 6.3, 0), Color3.fromRGB(176, 40, 30), Enum.Material.SmoothPlastic, Enum.PartType.Ball).Parent = arm
	arm.WorldPivot = base * CFrame.new(0, 2.6, 0) -- the hinge
	arm:SetAttribute("Rest", arm.WorldPivot)
	arm:PivotTo(arm.WorldPivot * CFrame.Angles(math.rad(-35), 0, 0)) -- up: leaning to the wall

	local sign = part("Sign", Vector3.new(6, 2, 0.2), CFrame.new(0, 9.5, -2.6), Color3.fromRGB(24, 40, 32), Enum.Material.SmoothPlastic)
	local face = Instance.new("SurfaceGui")
	face.Face = Enum.NormalId.Back
	face.SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud
	face.PixelsPerStud = 40
	face.LightInfluence = 0.6
	face.Parent = sign
	local text = Instance.new("TextLabel")
	text.BackgroundTransparency = 1
	text.Size = UDim2.fromScale(1, 1)
	text.FontFace = Font.fromEnum(Enum.Font.Oswald)
	text.TextColor3 = Color3.fromRGB(236, 226, 200)
	text.TextSize = 44
	text.Text = title
	text.Parent = face

	local prompt = Instance.new("ProximityPrompt")
	prompt.Name = "Prompt"
	prompt.ActionText = "Drive out"
	prompt.ObjectText = goal
	prompt.HoldDuration = 0.4
	prompt.MaxActivationDistance = 12
	prompt.RequiresLineOfSight = false
	prompt.Parent = lever.Box
end
addLever("Lever", CFrame.new(22.5, 0, -61), "TRAINING GROUND", "Training ground")
if ReplicatedStorage:FindFirstChild("VillageKit") then
	addLever("VillageLever", CFrame.new(-27, 0, -61), "VILLAGE", "French village")
end

game:GetService("ChangeHistoryService"):SetWaypoint("Training ground setup")
return "ok"
