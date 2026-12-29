--!strict
-- Sends players from the garage to the training ground or the village and back, and decides what their shots and their tank break,
-- how much damage tanks take, and what fighting earns.
-- Each driver's own client moves the tank. Shells fly here.
local HttpService = game:GetService("HttpService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local shared_ = ReplicatedStorage:WaitForChild("Training")
local TankStats = require(shared_.TankStats)
local TankFactory = require(script.Parent.TankFactory)
local TrainingGround = require(script.Parent.TrainingGround)
local VillageGround = require(script.Parent.VillageGround)
local Destruction = require(script.Parent.Destruction) :: any
local MapBuilder = require(script.Parent.MapBuilder) :: any
local TargetTanks = require(script.Parent.TargetTanks)
local SupplyDrops = require(script.Parent.SupplyDrops)
local Progress = require(script.Parent.Parent.Progress)
local garage = ReplicatedStorage:WaitForChild("Garage")
local TechTree = require(garage.TechTree)

local DOOR_TIME = 1.7 -- the client opens the door and fades out meanwhile
local RELOAD_SLACK = 0.9 -- shots may arrive a little early, because the network is uneven
local PUSH = 0.5 -- a tank held up by a wall presses with this share of its top speed

local WRECK_TIME = 4 -- a destroyed tank stays this long, then its driver starts again

-- What fighting earns. A kill also gives research on every part of the destroyed tank, as a share of its price.
type Pay = { damage: number, kill: number, research: number } -- scrap per damage point, scrap, share
local PAY_PLAYER: Pay = { damage = 0.5, kill = 100, research = 0.15 }
local PAY_TARGET: Pay = { damage = 0.1, kill = 20, research = 0.05 } -- it does not shoot back

-- by the name of the lever that leads there
type Ground = { spawn: (number) -> CFrame, target: () -> CFrame, drop: () -> Vector3, build: () -> Folder }
local grounds: { [string]: Ground } = { Lever = TrainingGround }
if VillageGround.kit() then
	grounds.VillageLever = VillageGround
end

type Driver = { ground: string, rig: TankFactory.Rig, spot: number, throttle: number, build: { [string]: string } }
type Tank = { rig: TankFactory.Rig, build: { [string]: string }, pay: Pay, health: number, again: () -> () }
type Shell = { id: number, at: Vector3, velocity: Vector3, weapon: string, params: RaycastParams, left: number, shooter: Player }

local drivers: { [Player]: Driver } = {}
local leaving: { [Player]: boolean } = {} -- on the way out of the garage
local built: { [string]: Folder } = {} -- by ground, everything that stands there
local targets: { [string]: Model } = {} -- by ground, the tank to shoot at
local targetTurn: { [string]: number } = {} -- by ground, which of the TargetTanks stands there
local alive: { [Instance]: Tank } = {} -- by model, everything that can take damage
local shells: { Shell } = {}
local lastShell = 0

local tanks = Instance.new("Folder")
tanks.Name = "Tanks"
tanks.Parent = workspace

task.spawn(function()
	for name, ground in grounds do
		built[name] = ground.build()
	end
end)

-- Damage --------------------------------------------------------------------------------------------

-- again: called when the wreck is gone
local function enlist(rig: TankFactory.Rig, build: { [string]: string }, pay: Pay, again: () -> ())
	alive[rig.model] = { rig = rig, build = build, pay = pay, health = rig.base.health, again = again }
	rig.model.Destroying:Once(function()
		alive[rig.model] = nil
	end)
end

local function wreck(tank: Tank)
	local model, chassis = tank.rig.model, tank.rig.chassis
	alive[model] = nil
	chassis.Anchored = true -- also stops its driver
	for _, mesh in model:GetDescendants() do
		if mesh:IsA("BasePart") then
			local skin = mesh:FindFirstChildOfClass("SurfaceAppearance")
			if skin then
				skin.Color = Color3.fromRGB(45, 42, 40)
			end
			mesh.Color = Color3.fromRGB(45, 42, 40)
		end
	end
	shared_.Effects:FireAllClients("destroyed", chassis.Position)
	task.delay(WRECK_TIME, function()
		if model.Parent then -- else its driver has left
			model:Destroy()
			tank.again()
		end
	end)
end

local function reward(player: Player, tank: Tank, dealt: number, dead: boolean)
	Progress.addScrap(player, dealt * tank.pay.damage + if dead then tank.pay.kill else 0)
	if dead then
		local seen = {}
		for _, part in tank.build do
			local id = TechTree.nodeOf(part)
			if id and not seen[id] then
				seen[id] = true
				Progress.addResearch(player, id, TechTree.nodes[id].cost * tank.pay.research)
			end
		end
	end
end

local function strike(tank: Tank, shell: Shell, hit: RaycastResult)
	local frame = tank.rig.chassis.CFrame
	local zone: TankStats.Zone = if hit.Instance.Name == "TurretArmor"
		then "turret"
		else TankStats.zone(frame:VectorToObjectSpace(hit.Normal), frame:VectorToObjectSpace(shell.velocity.Unit))
	local damage = TankStats.damageTo(zone, TankStats.Weapons[shell.weapon])
	local dealt = math.min(damage, tank.health)
	tank.health -= dealt
	tank.rig.model:SetAttribute("Health", tank.health)
	local dead = tank.health <= 0
	if shell.shooter.Parent then
		shared_.Effects:FireClient(shell.shooter, "damage", tank.rig.model, zone, damage, dead)
		reward(shell.shooter, tank, dealt, dead)
	end
	if dead then
		wreck(tank)
	end
end

local function placeTarget(ground: string)
	local turn = targetTurn[ground] or 1
	local build = TargetTanks[turn]
	local rig = TankFactory.create(build, grounds[ground].target()) -- stays anchored
	rig.model.Name = "Target tank"
	rig.model.Parent = tanks
	targets[ground] = rig.model
	enlist(rig, build, PAY_TARGET, function()
		targetTurn[ground] = turn % #TargetTanks + 1 -- another tank, so there is something else to research
		placeTarget(ground)
	end)
end
for name in grounds do
	task.spawn(placeTarget, name)
end

-- Makes the ground as good as new for a player who drives out, unless somebody else is still there.
local function resetGround(ground: string)
	for _, driver in drivers do
		if driver.ground == ground then
			return
		end
	end
	SupplyDrops.clear(ground)
	if built[ground] then
		MapBuilder.reset(built[ground])
	end
	if targets[ground] then
		targets[ground]:Destroy()
		placeTarget(ground)
	end
end

-- Going there and back ------------------------------------------------------------------------------

local function freeSpot(ground: string): number
	local taken = {}
	for _, driver in drivers do
		if driver.ground == ground then
			taken[driver.spot] = true
		end
	end
	local spot = 1
	while taken[spot] do
		spot += 1
	end
	return spot
end

local function deploy(player: Player, build: { [string]: string }, ground: string, spot: number)
	local rig = TankFactory.create(build, grounds[ground].spawn(spot))
	local driver: Driver = { ground = ground, rig = rig, spot = spot, throttle = 0, build = build }
	drivers[player] = driver
	rig.model.Name = player.Name
	rig.model:SetAttribute("Driver", player.UserId)
	rig.model.Parent = tanks
	enlist(rig, build, PAY_PLAYER, function()
		if drivers[player] == driver then
			deploy(player, build, ground, spot)
		end
	end)
	player.ReplicationFocus = rig.chassis
	shared_.Travel:FireClient(player, "tank")
end

local function driveOut(player: Player, ground: string)
	local json = player:GetAttribute("TankBuild")
	if drivers[player] or leaving[player] or type(json) ~= "string" then
		return
	end
	if not TankStats.hasWeapon(HttpService:JSONDecode(json)) then
		return -- the client says why
	end
	leaving[player] = true
	shared_.Travel:FireClient(player, "opening", ground)
	resetGround(ground)
	task.wait(DOOR_TIME)
	leaving[player] = nil
	if not player.Parent then
		return
	end
	local build = HttpService:JSONDecode(player:GetAttribute("TankBuild") :: string)
	local character = player.Character
	player.Character = nil
	if character then
		character:Destroy()
	end
	deploy(player, build, ground, freeSpot(ground))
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

for name in grounds do
	local prompt = workspace:WaitForChild("Garage"):WaitForChild(name):WaitForChild("Box"):WaitForChild("Prompt") :: ProximityPrompt
	prompt.Enabled = true
	prompt.Triggered:Connect(function(player)
		driveOut(player, name)
	end)
end
shared_.Leave.OnServerEvent:Connect(toGarage)

shared_.Ready.OnServerEvent:Connect(function(player: Player)
	local driver = drivers[player]
	if driver and driver.rig.chassis.Anchored and alive[driver.rig.model] then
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
		params.IgnoreWater = true
		params.FilterDescendantsInstances = { rig.model }
		params.CollisionGroup = "Shells" -- flies through small debris
		lastShell += 1
		local off = weapon.spread or 0
		local aim = muzzle * CFrame.Angles((math.random() * 2 - 1) * off, (math.random() * 2 - 1) * off, 0)
		local velocity = aim.LookVector * weapon.speed
		local start = TankStats.shellStart(muzzle, rig.chassis.Position)
		table.insert(shells, {
			id = lastShell,
			at = start,
			velocity = velocity,
			weapon = gun.name,
			params = params,
			left = weapon.life or TankStats.SHELL_LIFE,
			shooter = player,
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
			shared_.Effects:FireAllClients("hit", shell.id, hit.Position, hit.Normal, weapon.big, hit.Material, weapon.flame)
			Destruction.explode(hit.Position, weapon.radius, weapon.damage, shell.velocity)
			table.remove(shells, i)
			local tank = hit.Instance.Parent and alive[hit.Instance.Parent]
			if tank then
				strike(tank, shell, hit)
			end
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
		if rig.chassis.Anchored then
			continue
		end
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

-- Mends the tank by a share of its full health. Returns how much that was.
local function repair(rig: TankFactory.Rig, share: number): number
	local tank = alive[rig.model]
	if not tank then
		return 0
	end
	local mended = math.min(rig.base.health * share, rig.base.health - tank.health)
	tank.health += mended
	rig.model:SetAttribute("Health", tank.health)
	return mended
end

RunService.Heartbeat:Connect(function(dt)
	flyShells(dt)
	ram()
	SupplyDrops.step(drivers, grounds, repair)
end)
