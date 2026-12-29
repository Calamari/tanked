--!strict
-- Draws the supply crates of SupplyDrops: a crate on a parachute, orange smoke where it lands, and a small sign.
local Debris = game:GetService("Debris")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")

local SPEED = 9 -- studs per second on the way down
local SEEN_FROM = 1200 -- the other maps are further away
local SMOKE = "rbxasset://textures/particles/smoke_main.dds"
local ORANGE = Color3.fromRGB(226, 84, 24)
local CLOTH = { Color3.fromRGB(226, 214, 184), Color3.fromRGB(196, 92, 44) }
local CRATE = Vector3.new(5, 4, 5)
local PANELS, RINGS, RADIUS, FLAT = 12, 4, 10, 0.75 -- of the parachute
local ROPE = 13 -- studs from the crate to the rim

type Shown = {
	item: Instance,
	model: Model,
	chute: Model,
	smoke: ParticleEmitter,
	sign: BillboardGui,
	text: TextLabel,
	spot: Vector3,
	landsAt: number,
	landed: boolean,
}

local playerGui = game:GetService("Players").LocalPlayer:WaitForChild("PlayerGui")
local folder = workspace:WaitForChild("SupplyCrates")
local shown: { [Instance]: Shown } = {}

local function block(name: string, size: Vector3, at: CFrame, color: Color3, material: Enum.Material, parent: Instance): Part
	local part = Instance.new("Part")
	part.Name = name
	part.Size = size
	part.CFrame = at
	part.Color = color
	part.Material = material
	part.Anchored = true
	part.CanCollide, part.CanQuery, part.CanTouch = false, false, false
	part.TopSurface, part.BottomSurface = Enum.SurfaceType.Smooth, Enum.SurfaceType.Smooth
	part.Parent = parent
	return part
end

-- Everything is built around the middle of the crate's bottom.
local function buildCrate(parent: Instance): Part
	local wood, iron = Color3.fromRGB(122, 92, 56), Color3.fromRGB(58, 58, 54)
	local box = block("Box", CRATE, CFrame.new(0, CRATE.Y / 2, 0), wood, Enum.Material.WoodPlanks, parent)
	for _, x in { -1.6, 1.6 } do
		block("Band", Vector3.new(0.5, CRATE.Y + 0.2, CRATE.Z + 0.2), CFrame.new(x, CRATE.Y / 2, 0), iron, Enum.Material.Metal, parent)
	end
	for _, y in { 0.25, CRATE.Y - 0.25 } do
		block("Frame", Vector3.new(CRATE.X + 0.3, 0.5, CRATE.Z + 0.3), CFrame.new(0, y, 0), Color3.fromRGB(94, 70, 42), Enum.Material.Wood, parent)
	end
	return box
end

local function buildChute(parent: Instance): Model
	local chute = Instance.new("Model")
	chute.Name = "Parachute"
	local rim = CRATE.Y + ROPE
	local function point(turn: number, lift: number): Vector3
		local out = math.cos(lift) * RADIUS
		return Vector3.new(math.cos(turn) * out, rim + math.sin(lift) * RADIUS * FLAT, math.sin(turn) * out)
	end
	for i = 1, PANELS do
		local turn = i / PANELS * 2 * math.pi
		for ring = 1, RINGS do
			local low, high = (ring - 1) / RINGS * math.rad(86), ring / RINGS * math.rad(86)
			local a, b = point(turn, low), point(turn, high)
			local up = (b - a).Unit
			local side = Vector3.new(-math.sin(turn), 0, math.cos(turn))
			-- As wide as the panel is at its lower edge. The rings overlap like the cloth of a real one.
			local width = 2 * math.cos(low) * RADIUS * math.tan(math.pi / PANELS) + 0.1
			local at = CFrame.fromMatrix((a + b) / 2, side, up)
			block("Cloth", Vector3.new(width, (b - a).Magnitude + 0.25, 0.15), at, CLOTH[i % 2 + 1], Enum.Material.Fabric, chute)
		end
		if i % 2 == 0 then
			local from = Vector3.new(math.cos(turn) * CRATE.X * 0.4, CRATE.Y, math.sin(turn) * CRATE.Z * 0.4)
			local to = point(turn, 0)
			local rope = block("Rope", Vector3.new(0.12, 0.12, (to - from).Magnitude), CFrame.lookAt((from + to) / 2, to), Color3.fromRGB(210, 200, 176), Enum.Material.Fabric, chute)
			rope.CastShadow = false
		end
	end
	chute.WorldPivot = CFrame.new(0, 0, 0)
	chute.Parent = parent
	return chute
end

local function buildSign(host: BasePart): (BillboardGui, TextLabel)
	local sign = Instance.new("BillboardGui")
	sign.Name = "SupplySign"
	sign.AlwaysOnTop = true
	sign.Enabled = false
	sign.LightInfluence = 0
	sign.Size = UDim2.fromOffset(110, 24)
	sign.StudsOffsetWorldSpace = Vector3.new(0, 7, 0)
	sign.Adornee = host
	local text = Instance.new("TextLabel")
	text.Size = UDim2.fromScale(1, 1)
	text.BackgroundTransparency = 1
	text.FontFace = Font.fromEnum(Enum.Font.Oswald)
	text.TextColor3 = Color3.fromRGB(255, 176, 90)
	text.TextStrokeTransparency = 0.4
	text.TextSize = 18
	text.Parent = sign
	sign.ResetOnSpawn = false
	sign.Parent = playerGui
	return sign, text
end

local template: Model? = nil
local function newModel(): Model
	if not template then
		local model = Instance.new("Model")
		model.Name = "SupplyCrate"
		model.PrimaryPart = buildCrate(model)
		buildChute(model)
		model.WorldPivot = CFrame.new(0, 0, 0)
		if model.PrimaryPart then
			model.PrimaryPart.PivotOffset = CFrame.new(0, -CRATE.Y / 2, 0)
		end
		template = model
	end
	return (template :: Model):Clone()
end

local function add(item: Instance)
	local spot, landsAt = item:GetAttribute("Spot") :: Vector3, item:GetAttribute("LandsAt") :: number
	local model = newModel()
	local box = model.PrimaryPart :: BasePart
	local flare = Instance.new("Attachment")
	flare.Name = "Flare"
	flare.Position = Vector3.new(0, CRATE.Y / 2, 0)
	flare.Parent = box
	local smoke = Instance.new("ParticleEmitter")
	smoke.Texture = SMOKE
	smoke.Color = ColorSequence.new(ORANGE, Color3.fromRGB(226, 140, 96))
	smoke.LightInfluence = 1
	smoke.Transparency = NumberSequence.new({
		NumberSequenceKeypoint.new(0, 0.35),
		NumberSequenceKeypoint.new(0.6, 0.6),
		NumberSequenceKeypoint.new(1, 1),
	})
	smoke.Size = NumberSequence.new(2, 13)
	smoke.Lifetime = NumberRange.new(5, 7)
	smoke.Speed = NumberRange.new(8, 11)
	smoke.Acceleration = Vector3.new(0.8, 0.4, 0.3)
	smoke.SpreadAngle = Vector2.new(6, 6)
	smoke.RotSpeed = NumberRange.new(-25, 25)
	smoke.Rotation = NumberRange.new(0, 360)
	smoke.Rate = 14
	smoke.Enabled = false
	smoke.Parent = flare
	local sign, text = buildSign(box)
	shown[item] = {
		item = item,
		model = model,
		chute = model:FindFirstChild("Parachute") :: Model,
		smoke = smoke,
		sign = sign,
		text = text,
		spot = spot,
		landsAt = landsAt,
		landed = false,
	}
end

local function puff(at: Vector3, color: Color3, count: number)
	local place = Instance.new("Attachment")
	place.Parent = workspace.Terrain
	place.WorldPosition = at
	local dust = Instance.new("ParticleEmitter")
	dust.Enabled = false
	dust.Texture = SMOKE
	dust.Color = ColorSequence.new(color)
	dust.Transparency = NumberSequence.new(0.3, 1)
	dust.Size = NumberSequence.new(2, 7)
	dust.Lifetime = NumberRange.new(0.6, 1.4)
	dust.Speed = NumberRange.new(6, 18)
	dust.Drag = 3
	dust.SpreadAngle = Vector2.new(85, 85)
	dust.Parent = place
	dust:Emit(count)
	Debris:AddItem(place, 2)
end

-- The parachute sinks down beside the crate and is gone.
local function dropChute(crate: Shown)
	local chute = crate.chute
	local start = chute:GetPivot()
	local fall = Instance.new("NumberValue")
	fall.Changed:Connect(function(t)
		chute:PivotTo(start * CFrame.new(t * 9, -t * 13, 0) * CFrame.Angles(0, 0, -t * 0.7))
		for _, part in chute:GetChildren() do
			(part :: BasePart).Transparency = if part.Name == "Rope" then t else math.max(t * 2 - 1, 0)
		end
	end)
	local tween = TweenService:Create(fall, TweenInfo.new(1.6, Enum.EasingStyle.Quad, Enum.EasingDirection.In), { Value = 1 })
	tween.Completed:Once(function()
		fall:Destroy()
		chute:Destroy()
	end)
	tween:Play()
end

local function remove(item: Instance)
	local crate = shown[item]
	if crate then
		shown[item] = nil
		crate.model:Destroy()
		crate.sign:Destroy()
	end
end

folder.ChildAdded:Connect(add)
folder.ChildRemoved:Connect(remove)
for _, item in folder:GetChildren() do
	add(item)
end

RunService.PreRender:Connect(function()
	local now = workspace:GetServerTimeNow()
	local eye = workspace.CurrentCamera.CFrame.Position
	for item, crate in shown do
		local far = (crate.spot - eye).Magnitude
		crate.model.Parent = if far < SEEN_FROM then workspace else nil
		crate.sign.Enabled = far < SEEN_FROM
		if far >= SEEN_FROM then
			continue
		end
		if item:GetAttribute("Taken") then
			puff(crate.spot + Vector3.new(0, 2, 0), Color3.fromRGB(190, 160, 110), 22)
			remove(item)
			continue
		end
		local left = crate.landsAt - now
		if left > 0 then
			local sway = math.sin(now * 1.3) * math.min(left / 3, 1)
			crate.model:PivotTo(CFrame.new(crate.spot + Vector3.new(sway * 1.5, left * SPEED, 0)) * CFrame.Angles(0, now * 0.15, sway * 0.09))
		elseif not crate.landed then
			crate.landed = true
			crate.model:PivotTo(CFrame.new(crate.spot) * CFrame.Angles(0, crate.landsAt * 0.15 % (2 * math.pi), 0))
			crate.smoke.Enabled = true
			if left > -2 then
				puff(crate.spot, Color3.fromRGB(205, 180, 140), 26)
				dropChute(crate)
			else
				crate.chute:Destroy() -- landed long before this player came
			end
		end
		crate.text.Text = `Supplies  {math.round(far)}`
	end
end)
