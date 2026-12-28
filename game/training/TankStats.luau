--!strict
-- All numbers for driving, shooting and armor. Studs, seconds, radians.
export type Base = { speed: number, reverse: number, accel: number, turn: number, health: number }
export type Hull = { health: number, speed: number }
export type Zone = "front" | "turret" | "side" | "rear"
export type Weapon = {
	reload: number,
	speed: number,
	radius: number,
	damage: number,
	hit: number,
	pierce: number,
	big: boolean,
}

local TankStats = {}

TankStats.Bases = {
	Base_RenaultFT = { speed = 30, reverse = 16, accel = 22, turn = 1.1, health = 100 },
	Base_MarkIV = { speed = 21, reverse = 12, accel = 13, turn = 0.7, health = 200 },
	Base_A7V = { speed = 25, reverse = 13, accel = 16, turn = 0.8, health = 160 },
} :: { [string]: Base }

-- A hull adds health and slows the wheels down: speed is the share of the base's speed that is left.
TankStats.Hulls = {
	Hull_RenaultFT = { health = 100, speed = 1 },
	Hull_MarkIV = { health = 180, speed = 0.92 },
	Hull_A7V = { health = 240, speed = 0.85 },
} :: { [string]: Hull }

-- Share of a gun's damage a tank takes, by where it is hit.
TankStats.Armor = { front = 0.5, turret = 0.7, side = 1, rear = 1.5 } :: { [Zone]: number }
TankStats.MIN_HIT = 1 -- every hit does at least this much

-- hit is the damage to tanks. pierce is the share of the armor it ignores.
-- radius and damage are for buildings and go to Destruction.explode, see the hit points in Destruction.luau.
-- Light, medium and heavy cannon do about the same damage per second to a side. The heavy one is best against fronts.
TankStats.Weapons = {
	Gun_Puteaux37 = { reload = 1, speed = 300, radius = 4, damage = 110, hit = 20, pierce = 0, big = true },
	Gun_6pdr57 = { reload = 3, speed = 280, radius = 6, damage = 190, hit = 62, pierce = 0.4, big = true },
	Gun_Nordenfelt57 = { reload = 1.8, speed = 280, radius = 5.5, damage = 150, hit = 36, pierce = 0, big = true },
	MG_Hotchkiss8 = { reload = 0.16, speed = 450, radius = 1, damage = 16, hit = 2, pierce = 0, big = false },
	MG_Lewis = { reload = 0.13, speed = 450, radius = 1, damage = 13, hit = 1.6, pierce = 0, big = false },
	MG_MG08 = { reload = 0.18, speed = 450, radius = 1, damage = 19, hit = 2.4, pierce = 0, big = false },
} :: { [string]: Weapon }

TankStats.TURRET_SPEED = 1.6
TankStats.PITCH_MIN = math.rad(-10)
TankStats.PITCH_MAX = math.rad(22)
TankStats.SHELL_GRAVITY = 30
TankStats.SHELL_LIFE = 3

function TankStats.hasWeapon(build: { [string]: string }): boolean
	for _, name in build do
		if TankStats.Weapons[name] then
			return true
		end
	end
	return false
end

-- How a base drives with a hull on it.
function TankStats.drive(baseName: string, hullName: string?): Base
	local base = table.clone(TankStats.Bases[baseName])
	local hull = hullName and TankStats.Hulls[hullName]
	if hull then
		base.speed *= hull.speed
		base.reverse *= hull.speed
		base.accel *= hull.speed
		base.health += hull.health
	end
	return base
end

-- Which armor a shell meets. normal and direction are relative to the tank, which looks along -Z.
-- On the roof the side it came from counts.
function TankStats.zone(normal: Vector3, direction: Vector3): Zone
	local out = if math.abs(normal.Y) > 0.7 then -direction else normal
	if math.abs(out.X) > math.abs(out.Z) then
		return "side"
	end
	return if out.Z < 0 then "front" else "rear"
end

function TankStats.damageTo(zone: Zone, weapon: Weapon): number
	local share = TankStats.Armor[zone]
	if share < 1 then
		share += (1 - share) * weapon.pierce
	end
	return math.max(weapon.hit * share, TankStats.MIN_HIT)
end

-- One line for the parts menu, or nil if there is nothing to say.
function TankStats.describe(partName: string): string?
	local weapon, base, hull = TankStats.Weapons[partName], TankStats.Bases[partName], TankStats.Hulls[partName]
	if weapon and weapon.big then
		return `{weapon.hit} damage, {weapon.reload} s reload`
	elseif weapon then
		return `{weapon.hit} damage, {math.round(1 / weapon.reload)} per second`
	elseif base then
		return `{base.health} health, speed {base.speed}`
	elseif hull then
		return `{hull.health} health, speed {math.round(hull.speed * 100)}%`
	end
	return nil
end

-- Shells start inside the tank, not at the muzzle. Otherwise a barrel that sticks through a wall fires past it.
function TankStats.shellStart(muzzle: CFrame, tankCentre: Vector3): Vector3
	local back = math.clamp((muzzle.Position - tankCentre):Dot(muzzle.LookVector), 3, 16)
	return muzzle.Position - muzzle.LookVector * back
end

return TankStats
