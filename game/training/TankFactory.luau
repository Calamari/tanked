--!strict
-- Turns a garage build into a tank that can drive: one physical body, a turning turret and guns that can fire.
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local garage = ReplicatedStorage:WaitForChild("Garage")
local Catalog = require(garage.TankCatalog)
local TankBuild = require(garage.TankBuild)
local TankAssembly = require(garage.TankAssembly)
local TankStats = require(ReplicatedStorage:WaitForChild("Training").TankStats)

local METAL = Enum.Material.Metal -- impacts look different on it
local SKID = 1.7 -- radius of the balls the tank slides on
local ROOT_HEIGHT = 1.6 -- a low centre of mass keeps it from tipping over

export type Gun = {
	name: string,
	turret: string?, -- slot id of the turret it is on
	forward: boolean, -- only guns that look ahead go up and down
	rest: CFrame, -- mounting point, relative to the turret ring or to the chassis
	muzzle: CFrame, -- relative to the mounting point
	readyAt: number,
}
export type Rig = {
	model: Model,
	chassis: BasePart,
	rings: { [string]: CFrame }, -- turret rings relative to the chassis, looking ahead
	guns: { Gun },
	boxCenter: CFrame, -- the whole tank without gun barrels, relative to the chassis
	boxSize: Vector3,
	base: TankStats.Base,
}
-- Shells hit three kinds of hidden parts: Body, Sponson and TurretArmor.

local TankFactory = {}

local function hidden(name: string, size: Vector3, at: CFrame, parent: Instance): Part
	local part = Instance.new("Part")
	part.Name = name
	part.Size = size
	part.CFrame = at
	part.Transparency = 1
	part.CanCollide = false
	part.CanQuery = false
	part.CanTouch = false
	part.CastShadow = false
	part.Massless = true
	part.CollisionGroup = "Tanks"
	part.Parent = parent
	return part
end

local function fasten(part: BasePart, to: BasePart)
	local weld = Instance.new("WeldConstraint")
	weld.Part0, weld.Part1 = to, part
	weld.Parent = part
end

-- A joint the clients turn: its resting place is in the attribute "Rest".
local function joint(name: string, host: BasePart, part: BasePart, at: CFrame): Weld
	local weld = Instance.new("Weld")
	weld.Name = name
	weld.Part0, weld.Part1 = host, part
	weld.C0 = host.CFrame:ToObjectSpace(at)
	weld.C1 = part.CFrame:ToObjectSpace(at)
	weld:SetAttribute("Rest", weld.C0)
	weld.Parent = part
	return weld
end

-- ground: where the tank stands, looking along -Z. The tank stays anchored until its driver is ready.
function TankFactory.create(build: TankBuild.Build, ground: CFrame): Rig
	local tank = TankAssembly.assemble(build, garage.TankKit, ground)
	local model = tank.model
	model.ModelStreamingMode = Enum.ModelStreamingMode.Persistent

	local chassis = hidden("Chassis", Vector3.new(4, 1, 8), ground * CFrame.new(0, ROOT_HEIGHT, 0), model)
	chassis.Massless = false
	chassis.CustomPhysicalProperties = PhysicalProperties.new(5, 0, 0)
	chassis.RootPriority = 100
	chassis.Anchored = true
	model.PrimaryPart = chassis

	local low, high = Vector3.one * math.huge, -Vector3.one * math.huge -- everything but barrels
	local bodyLow, bodyHigh = low, high -- wheels and hull
	-- The rear turret looks back in the garage. Here every turret looks where the player aims.
	local ringParts: { [string]: Part } = {}
	local rings: { [string]: CFrame } = {}
	for _, id in { "Turret", "Turret2" } do
		if tank.parts[id] then
			local frame = tank.frames[id]
			local ring = hidden(if id == "Turret" then "TurretRing" else "RearTurretRing", Vector3.one, frame, model)
			ringParts[id] = ring
			rings[id] = chassis.CFrame:ToObjectSpace(frame) * CFrame.Angles(0, if id == "Turret2" then math.pi else 0, 0)
			local weld = joint("TurretJoint", chassis, ring, frame)
			weld:SetAttribute("Rest", weld.C0 * CFrame.Angles(0, if id == "Turret2" then math.pi else 0, 0))
		end
	end

	local function armor(name: string, size: Vector3, at: CFrame, host: BasePart): Part
		local part = hidden(name, size, at, model)
		part.Material = METAL
		part.CanQuery = true
		fasten(part, host)
		return part
	end

	local guns: { Gun } = {}
	for _, slot in TankBuild.slots(build) do
		local partName, placed = slot.part, tank.parts[slot.id]
		if not partName or not placed then
			continue
		end
		local turretId = if slot.kind == "Turret" then slot.id else slot.host
		local ringPart: Part? = if turretId then ringParts[turretId] else nil
		local host: BasePart = ringPart or chassis
		local frame = tank.frames[slot.id]
		local weapon = TankStats.Weapons[partName]
		if not weapon then
			for _, bounds in Catalog[partName].meshes do
				local at = ground:ToObjectSpace(frame) * Vector3.new(unpack(bounds[1]))
				local half = Vector3.new(unpack(bounds[2])) / 2
				low, high = low:Min(at - half), high:Max(at + half)
				if slot.kind == "Base" or slot.kind == "Hull" then
					bodyLow, bodyHigh = bodyLow:Min(at - half), bodyHigh:Max(at + half)
				elseif slot.kind == "SponsonL" or slot.kind == "SponsonR" then
					armor("Sponson", half * 2, ground * CFrame.new(at), chassis)
				elseif slot.kind == "Turret" and ringPart then
					-- Round, because only the clients turn the turret. This way it is in the same place on the server.
					local middle = Vector3.new(0, bounds[1][2], 0)
					local round = armor(
						"TurretArmor",
						Vector3.new(half.Y * 2, half.X + half.Z, half.X + half.Z),
						frame * CFrame.new(middle) * CFrame.Angles(0, 0, math.pi / 2),
						ringPart
					)
					round.Shape = Enum.PartType.Cylinder
				end
			end
		end
		for _, mesh in placed:GetDescendants() do
			if not mesh:IsA("BasePart") then
				continue
			end
			mesh.Anchored = false
			mesh.CanCollide = false
			mesh.CanQuery = false
			mesh.CanTouch = false
			mesh.Massless = true
			mesh.CollisionGroup = "Tanks"
			local bounds = weapon and Catalog[partName].meshes[mesh.Name]
			if weapon and bounds and string.find(mesh.Name, "_Barrel$") then
				local centre, size = Vector3.new(unpack(bounds[1])), Vector3.new(unpack(bounds[2]))
				local muzzle = CFrame.new(centre - Vector3.new(0, 0, size.Z / 2))
				local forward = math.abs(slot.yaw) < 1
				local weld = joint("BarrelJoint", host, mesh, frame)
				weld:SetAttribute("Forward", forward)
				local mark = Instance.new("Attachment")
				mark.Name = "Muzzle"
				mark:SetAttribute("Gun", #guns + 1)
				mark:SetAttribute("Weapon", partName)
				mark.Parent = mesh
				mark.WorldCFrame = frame * muzzle
				table.insert(guns, {
					name = partName,
					turret = if ringPart then turretId else nil,
					forward = forward,
					rest = host.CFrame:ToObjectSpace(frame),
					muzzle = muzzle,
					readyAt = 0,
				})
			else
				fasten(mesh, host)
			end
		end
	end

	-- What the tank bumps into things with: a box, on balls without friction.
	local slick = PhysicalProperties.new(0.01, 0, 0, 100, 1)
	local size = bodyHigh - bodyLow
	local clearance = SKID
	local body = hidden(
		"Body",
		Vector3.new(size.X, bodyHigh.Y - clearance, size.Z),
		ground * CFrame.new((bodyLow.X + bodyHigh.X) / 2, (bodyHigh.Y + clearance) / 2, (bodyLow.Z + bodyHigh.Z) / 2),
		model
	)
	body.CanCollide = true
	body.CanQuery = true
	body.CanTouch = true
	body.Material = METAL
	body.CustomPhysicalProperties = slick
	fasten(body, chassis)
	for _, z in { bodyLow.Z + SKID, (bodyLow.Z + bodyHigh.Z) / 2, bodyHigh.Z - SKID } do
		for _, x in { bodyLow.X + SKID, bodyHigh.X - SKID } do
			local ball = hidden("Skid", Vector3.one * SKID * 2, ground * CFrame.new(x, SKID, z), model)
			ball.Shape = Enum.PartType.Ball
			ball.CanCollide = true
			ball.CustomPhysicalProperties = slick
			fasten(ball, chassis)
		end
	end

	model:SetAttribute("TurretYaw", 0)
	model:SetAttribute("GunPitch", 0)
	model:SetAttribute("BaseName", build.Base)
	local base = TankStats.drive(build.Base, build.Hull)
	model:SetAttribute("HullName", build.Hull)
	model:SetAttribute("MaxHealth", base.health)
	model:SetAttribute("Health", base.health)
	model:SetAttribute("Length", size.Z)
	model:SetAttribute("Height", high.Y)
	return {
		model = model,
		chassis = chassis,
		rings = rings,
		guns = guns,
		boxCenter = CFrame.new((low + high) / 2 - Vector3.new(0, ROOT_HEIGHT, 0)),
		boxSize = high - low,
		base = base,
	}
end

-- Where a gun's muzzle is right now, looking along the shot.
function TankFactory.muzzle(rig: Rig, gun: Gun, yaw: number, pitch: number): CFrame
	local host = rig.chassis.CFrame
	if gun.turret then
		host = host * rig.rings[gun.turret] * CFrame.Angles(0, yaw, 0)
	end
	return host * gun.rest * CFrame.Angles(if gun.forward then pitch else 0, 0, 0) * gun.muzzle
end

return TankFactory
