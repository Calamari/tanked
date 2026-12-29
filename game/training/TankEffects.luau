--!strict
-- What shots look like: muzzle flash, tracer, impact. Only for the eye, the server decides what is hit.
local Debris = game:GetService("Debris")
local RunService = game:GetService("RunService")

local TankStats = require(script.Parent.TankStats)

local SMOKE = "rbxasset://textures/particles/smoke_main.dds"
local FIRE = "rbxasset://textures/particles/fire_main.dds"
local SPARK = "rbxasset://textures/particles/sparkles_main.dds"
local RECOIL = 0.8 -- studs
local RECOIL_TIME = 0.35

local TankEffects = {}

local flying: { [number]: { part: BasePart, velocity: Vector3, left: number } } = {}
local recoils: { [Weld]: number } = {}

local function burst(at: CFrame, count: number, props: { [string]: any })
	local spot = Instance.new("Attachment")
	spot.Parent = workspace.Terrain
	spot.WorldCFrame = at
	local emitter = Instance.new("ParticleEmitter")
	emitter.Enabled = false
	for key, value in props do
		(emitter :: any)[key] = value
	end
	emitter.Parent = spot
	emitter:Emit(count)
	Debris:AddItem(spot, emitter.Lifetime.Max + 0.2)
end

local function light(at: Vector3, brightness: number, range: number, time: number)
	local spot = Instance.new("Attachment")
	spot.Parent = workspace.Terrain
	spot.WorldPosition = at
	local lamp = Instance.new("PointLight")
	lamp.Color = Color3.fromRGB(255, 180, 90)
	lamp.Brightness = brightness
	lamp.Range = range
	lamp.Parent = spot
	Debris:AddItem(spot, time)
end

-- direction: emitters throw along the attachment's up axis
local function along(at: Vector3, direction: Vector3): CFrame
	return CFrame.lookAlong(at, direction) * CFrame.Angles(-math.pi / 2, 0, 0)
end

function TankEffects.shot(id: number, muzzle: Attachment?, from: Vector3, velocity: Vector3, weapon: TankStats.Weapon?)
	local direction = velocity.Unit
	local big = weapon ~= nil and weapon.big
	local at = if muzzle then muzzle.WorldPosition else from
	if weapon and weapon.flame then
		burst(along(at, direction), 7, {
			Texture = FIRE,
			Color = ColorSequence.new(Color3.fromRGB(255, 210, 110), Color3.fromRGB(220, 60, 20)),
			LightEmission = 0.8,
			Transparency = NumberSequence.new(0.2, 1),
			Size = NumberSequence.new(1, 7),
			Lifetime = NumberRange.new(0.4, weapon.life or 0.6),
			Speed = NumberRange.new(velocity.Magnitude * 0.8, velocity.Magnitude),
			Acceleration = Vector3.new(0, -TankStats.SHELL_GRAVITY / 2, 0),
			SpreadAngle = Vector2.new(5, 5),
		})
		light(at + direction * 12, 4, 30, 0.12)
		return
	end
	burst(along(at, direction), if big then 10 else 3, {
		Texture = FIRE,
		Color = ColorSequence.new(Color3.fromRGB(255, 220, 140), Color3.fromRGB(255, 120, 40)),
		LightEmission = 1,
		Size = NumberSequence.new(if big then 2.4 else 0.8, 0),
		Lifetime = NumberRange.new(0.06, 0.14),
		Speed = NumberRange.new(10, 40),
		SpreadAngle = Vector2.new(12, 12),
	})
	if big then
		burst(along(at, direction), 14, {
			Texture = SMOKE,
			Color = ColorSequence.new(Color3.fromRGB(225, 215, 200)),
			Transparency = NumberSequence.new(0.35, 1),
			Size = NumberSequence.new(1.5, 6),
			Lifetime = NumberRange.new(0.6, 1.4),
			Speed = NumberRange.new(6, 30),
			Drag = 4,
			SpreadAngle = Vector2.new(18, 18),
		})
		light(at, 6, 30, 0.08)
	end
	local joint = muzzle and muzzle.Parent and muzzle.Parent:FindFirstChild("BarrelJoint")
	if joint and joint:IsA("Weld") and big then
		recoils[joint] = os.clock()
	end

	local shell = Instance.new("Part")
	shell.Anchored = true
	shell.CanCollide, shell.CanQuery, shell.CanTouch, shell.CastShadow = false, false, false, false
	shell.Material = Enum.Material.Neon
	shell.Color = Color3.fromRGB(255, 214, 130)
	shell.Size = if big then Vector3.new(0.4, 0.4, 5) else Vector3.new(0.12, 0.12, 4)
	shell.CFrame = CFrame.lookAlong(at, direction)
	shell.Parent = workspace
	flying[id] = { part = shell, velocity = velocity, left = TankStats.SHELL_LIFE }
end

function TankEffects.hit(id: number, at: Vector3, normal: Vector3, big: boolean, material: Enum.Material, flame: boolean?)
	local shell = flying[id]
	if shell then
		flying[id] = nil
		shell.part:Destroy()
	end
	if flame then
		burst(along(at, normal), 3, {
			Texture = FIRE,
			Color = ColorSequence.new(Color3.fromRGB(255, 190, 90), Color3.fromRGB(200, 50, 20)),
			LightEmission = 0.8,
			Size = NumberSequence.new(3, 1),
			Lifetime = NumberRange.new(0.3, 0.8),
			Speed = NumberRange.new(2, 6),
			Acceleration = Vector3.new(0, 8, 0),
			SpreadAngle = Vector2.new(50, 50),
		})
		return
	end
	local dust = if material == Enum.Material.Sand then Color3.fromRGB(222, 190, 140) elseif material == Enum.Material.Metal then Color3.fromRGB(84, 82, 80) else Color3.fromRGB(196, 178, 150)
	burst(along(at, normal), if big then 26 else 4, {
		Texture = SMOKE,
		Color = ColorSequence.new(dust),
		Transparency = NumberSequence.new(0.25, 1),
		Size = if big then NumberSequence.new(3, 11) else NumberSequence.new(0.6, 2.2),
		Lifetime = if big then NumberRange.new(0.8, 2) else NumberRange.new(0.3, 0.6),
		Speed = if big then NumberRange.new(8, 34) else NumberRange.new(4, 10),
		Drag = 3,
		SpreadAngle = Vector2.new(60, 60),
		Acceleration = Vector3.new(0, 3, 0),
	})
	if big then
		burst(along(at, normal), 12, {
			Texture = FIRE,
			Color = ColorSequence.new(Color3.fromRGB(255, 220, 130), Color3.fromRGB(255, 100, 30)),
			LightEmission = 1,
			Size = NumberSequence.new(5, 1),
			Lifetime = NumberRange.new(0.12, 0.3),
			Speed = NumberRange.new(4, 22),
			SpreadAngle = Vector2.new(80, 80),
		})
		light(at + normal * 2, 8, 40, 0.12)
	end
	burst(along(at, normal), if big then 20 else 3, {
		Texture = SPARK,
		Color = ColorSequence.new(Color3.fromRGB(255, 200, 110)),
		LightEmission = 1,
		Size = NumberSequence.new(0.5, 0),
		Lifetime = NumberRange.new(0.3, 0.7),
		Speed = NumberRange.new(20, 55),
		Acceleration = Vector3.new(0, -70, 0),
		SpreadAngle = Vector2.new(70, 70),
	})
end

-- A tank blows up.
function TankEffects.destroyed(at: Vector3)
	local up = Vector3.yAxis
	burst(along(at + up * 3, up), 40, {
		Texture = FIRE,
		Color = ColorSequence.new(Color3.fromRGB(255, 220, 130), Color3.fromRGB(230, 70, 20)),
		LightEmission = 1,
		Size = NumberSequence.new(9, 2),
		Lifetime = NumberRange.new(0.3, 0.8),
		Speed = NumberRange.new(8, 40),
		Drag = 3,
		SpreadAngle = Vector2.new(85, 85),
	})
	burst(along(at + up * 4, up), 45, {
		Texture = SMOKE,
		Color = ColorSequence.new(Color3.fromRGB(40, 37, 35)),
		Transparency = NumberSequence.new(0.15, 1),
		Size = NumberSequence.new(6, 20),
		Lifetime = NumberRange.new(2, 4.5),
		Speed = NumberRange.new(6, 28),
		Drag = 1.2,
		SpreadAngle = Vector2.new(30, 30),
		Acceleration = Vector3.new(0, 5, 0),
	})
	light(at + up * 6, 12, 60, 0.3)
end

-- How far a barrel is pushed back right now.
function TankEffects.recoil(joint: Weld): number
	local since = recoils[joint]
	if not since then
		return 0
	end
	local t = (os.clock() - since) / RECOIL_TIME
	if t >= 1 then
		recoils[joint] = nil
		return 0
	end
	return RECOIL * (1 - t) ^ 2
end

RunService.PreRender:Connect(function(dt)
	for id, shell in flying do
		shell.left -= dt
		if shell.left <= 0 then
			flying[id] = nil
			shell.part:Destroy()
		else
			local at = shell.part.Position + shell.velocity * dt
			shell.velocity -= Vector3.new(0, TankStats.SHELL_GRAVITY * dt, 0)
			shell.part.CFrame = CFrame.lookAlong(at, shell.velocity)
		end
	end
end)

return TankEffects
