--!strict
-- Sends players from the garage to the training ground and back, and decides what their shots and their tank break.
-- Each driver's own client moves the tank. Shells fly here.
local HttpService = game:GetService("HttpService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local shared_ = ReplicatedStorage:WaitForChild("Training")
local TankStats = require(shared_.TankStats)
local TankFactory = require(script.Parent.TankFactory)
local TrainingGround = require(script.Parent.TrainingGround)
local Destruction = require(script.Parent.Destruction) :: any

local DOOR_TIME = 1.7 -- the client opens the door and fades out meanwhile
local RELOAD_SLACK = 0.9 -- shots may arrive a little early, because the network is uneven
local PUSH = 0.5 -- a tank held up by a wall presses with this share of its top speed

type Driver = { rig: TankFactory.Rig, spot: number, throttle: number }
type Shell = { id: number, at: Vector3, velocity: Vector3, weapon: string, params: RaycastParams, left: number }

local drivers: { [Player]: Driver } = {}
local leaving: { [Player]: boolean } = {} -- on the way out of the garage
local shells: { Shell } = {}
local lastShell = 0

local tanks = Instance.new("Folder")
tanks.Name = "Tanks"
tanks.Parent = workspace

task.spawn(TrainingGround.build)

-- Going there and back ------------------------------------------------------------------------------

local function freeSpot(): number
	local taken = {}
	for _, driver in drivers do
		taken[driver.spot] = true
	end
	local spot = 1
	while taken[spot] do
		spot += 1
	end
	return spot
end

local function toTraining(player: Player)
	local json = player:GetAttribute("TankBuild")
	if drivers[player] or leaving[player] or type(json) ~= "string" then
		return
	end
	if not TankStats.hasWeapon(HttpService:JSONDecode(json)) then
		return -- the client says why
	end
	leaving[player] = true
	shared_.Travel:FireClient(player, "opening")
	task.wait(DOOR_TIME)
	leaving[player] = nil
	if not player.Parent then
		return
	end
	local build = HttpService:JSONDecode(player:GetAttribute("TankBuild") :: string)
	local spot = freeSpot()
	local rig = TankFactory.create(build, TrainingGround.spawn(spot))
	drivers[player] = { rig = rig, spot = spot, throttle = 0 }
	rig.model.Name = player.Name
	rig.model:SetAttribute("Driver", player.UserId)
	rig.model.Parent = tanks

	local character = player.Character
	player.Character = nil
	if character then
		character:Destroy()
	end
	player.ReplicationFocus = rig.chassis
	shared_.Travel:FireClient(player, "tank")
end

local function toGarage(player: Player)
	local driver = drivers[player]
	if not driver then
		return
	end
	drivers[player] = nil
	player.ReplicationFocus = nil
	driver.rig.model:Destroy()
	shared_.Travel:FireClient(player, "garage")
	player:LoadCharacterAsync()
end

local prompt = workspace:WaitForChild("Garage"):WaitForChild("Lever"):WaitForChild("Box"):WaitForChild("Prompt") :: ProximityPrompt
prompt.Triggered:Connect(toTraining)
shared_.Leave.OnServerEvent:Connect(toGarage)

shared_.Ready.OnServerEvent:Connect(function(player: Player)
	local driver = drivers[player]
	if driver and driver.rig.chassis.Anchored then
		driver.rig.chassis.Anchored = false
		driver.rig.chassis:SetNetworkOwner(player)
	end
end)

Players.PlayerRemoving:Connect(function(player)
	local driver = drivers[player]
	drivers[player] = nil
	leaving[player] = nil
	if driver then
		driver.rig.model:Destroy()
	end
end)

-- Aiming and firing ---------------------------------------------------------------------------------

local function number(value: unknown, low: number, high: number): number?
	if type(value) ~= "number" or value ~= value then
		return nil
	end
	return math.clamp(value, low, high)
end

local function setAim(driver: Driver, yaw: unknown, pitch: unknown)
	local model = driver.rig.model
	model:SetAttribute("TurretYaw", number(yaw, -1000, 1000) or model:GetAttribute("TurretYaw"))
	model:SetAttribute("GunPitch", number(pitch, TankStats.PITCH_MIN, TankStats.PITCH_MAX) or model:GetAttribute("GunPitch"))
end

shared_.Aim.OnServerEvent:Connect(function(player: Player, yaw: unknown, pitch: unknown, throttle: unknown)
	local driver = drivers[player]
	if driver then
		setAim(driver, yaw, pitch)
		driver.throttle = number(throttle, -1, 1) or 0
	end
end)

shared_.Fire.OnServerEvent:Connect(function(player: Player, yaw: unknown, pitch: unknown)
	local driver = drivers[player]
	if not driver or driver.rig.chassis.Anchored then
		return
	end
	setAim(driver, yaw, pitch)
	local rig = driver.rig
	local turn = rig.model:GetAttribute("TurretYaw") :: number
	local lift = rig.model:GetAttribute("GunPitch") :: number
	local now = os.clock()
	local shots = {}
	for index, gun in rig.guns do
		if now < gun.readyAt then
			continue
		end
		local weapon = TankStats.Weapons[gun.name]
		gun.readyAt = now + weapon.reload * RELOAD_SLACK
		local muzzle = TankFactory.muzzle(rig, gun, turn, lift)
		local params = RaycastParams.new()
		params.FilterDescendantsInstances = { rig.model }
		params.CollisionGroup = "Shells" -- flies through debris
		lastShell += 1
		local velocity = muzzle.LookVector * weapon.speed
		-- Start inside the barrel, so a wall right at the muzzle is hit too.
		local start = muzzle.Position - muzzle.LookVector * 3
		table.insert(shells, {
			id = lastShell,
			at = start,
			velocity = velocity,
			weapon = gun.name,
			params = params,
			left = TankStats.SHELL_LIFE,
		})
		table.insert(shots, { lastShell, index, muzzle.Position, velocity })
	end
	if #shots > 0 then
		shared_.Effects:FireAllClients("shots", rig.model, shots)
	end
end)

local function flyShells(dt: number)
	for i = #shells, 1, -1 do
		local shell = shells[i]
		local weapon = TankStats.Weapons[shell.weapon]
		local step = shell.velocity * dt
		local hit = workspace:Raycast(shell.at, step, shell.params)
		shell.left -= dt
		if hit then
			shared_.Effects:FireAllClients("hit", shell.id, hit.Position, hit.Normal, weapon.big, hit.Material)
			Destruction.explode(hit.Position, weapon.radius, weapon.damage)
			table.remove(shells, i)
		elseif shell.left <= 0 then
			table.remove(shells, i)
		else
			shell.at += step
			shell.velocity -= Vector3.new(0, TankStats.SHELL_GRAVITY * dt, 0)
		end
	end
end

local function ram()
	for player, driver in drivers do
		local rig = driver.rig
		local frame = rig.chassis.CFrame
		local ahead = frame.LookVector
		local speed = rig.chassis.AssemblyLinearVelocity:Dot(ahead)
		-- A wall stops the tank before the server knows about it. It still pushes, so count that too.
		local push = driver.throttle * rig.base.speed * PUSH
		if math.abs(push) > math.abs(speed) then
			speed = push
		end
		local keep = Destruction.ram(frame * rig.boxCenter, rig.boxSize, ahead * speed)
		if keep < 1 then
			shared_.Slow:FireClient(player, keep)
		end
	end
end

RunService.Heartbeat:Connect(function(dt)
	flyShells(dt)
	ram()
end)
