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
	spread: number?, -- how far off its shells go, in radians
	life: number?, -- seconds its shells fly, SHELL_LIFE if left out
	flame: boolean?, -- looks like fire instead of a shell
}

local TankStats = {}

TankStats.Bases = {
	Base_RenaultFT = { speed = 30, reverse = 16, accel = 22, turn = 1.1, health = 100 },
	Base_MarkIV = { speed = 21, reverse = 12, accel = 13, turn = 0.7, health = 200 },
	Base_A7V = { speed = 25, reverse = 13, accel = 16, turn = 0.8, health = 160 },
	Base_LKII = { speed = 29, reverse = 15, accel = 20, turn = 1, health = 110 },
	Base_Whippet = { speed = 28, reverse = 15, accel = 19, turn = 0.95, health = 130 },
	Base_Schneider = { speed = 25, reverse = 13, accel = 17, turn = 0.9, health = 130 },
	Base_SaintChamond = { speed = 23, reverse = 12, accel = 15, turn = 0.8, health = 150 },
	Base_Fiat2000 = { speed = 20, reverse = 11, accel = 13, turn = 0.7, health = 210 },
	Base_MarkVIII = { speed = 20, reverse = 11, accel = 12, turn = 0.65, health = 230 },
	Base_Char2C = { speed = 18, reverse = 10, accel = 11, turn = 0.6, health = 260 },
	Base_Sherman = { speed = 28, reverse = 15, accel = 19, turn = 0.95, health = 280 },
	Base_T34 = { speed = 31, reverse = 15, accel = 21, turn = 1, health = 270 },
	Base_Churchill = { speed = 21, reverse = 11, accel = 13, turn = 0.75, health = 340 },
	Base_Panther = { speed = 29, reverse = 13, accel = 18, turn = 0.9, health = 310 },
	Base_KV = { speed = 23, reverse = 12, accel = 14, turn = 0.75, health = 370 },
	Base_Tiger = { speed = 25, reverse = 13, accel = 15, turn = 0.75, health = 380 },
} :: { [string]: Base }

-- A hull adds health and slows the wheels down: speed is the share of the base's speed that is left.
TankStats.Hulls = {
	Hull_RenaultFT = { health = 100, speed = 1 },
	Hull_MarkIV = { health = 180, speed = 0.92 },
	Hull_A7V = { health = 240, speed = 0.85 },
	Hull_LKII = { health = 110, speed = 1 },
	Hull_Whippet = { health = 130, speed = 0.97 },
	Hull_Schneider = { health = 140, speed = 0.95 },
	Hull_SaintChamond = { health = 190, speed = 0.9 },
	Hull_MarkVIII = { health = 220, speed = 0.88 },
	Hull_Fiat2000 = { health = 260, speed = 0.84 },
	Hull_Char2C = { health = 300, speed = 0.8 },
	Hull_Sherman = { health = 320, speed = 0.96 },
	Hull_T34 = { health = 310, speed = 0.98 },
	Hull_Churchill = { health = 390, speed = 0.88 },
	Hull_Panther = { health = 360, speed = 0.93 },
	Hull_KV = { health = 410, speed = 0.87 },
	Hull_Tiger = { health = 430, speed = 0.88 },
} :: { [string]: Hull }

-- Share of a gun's damage a tank takes, by where it is hit.
TankStats.Armor = { front = 0.5, turret = 0.7, side = 1, rear = 1.5 } :: { [Zone]: number }
TankStats.MIN_HIT = 1 -- every hit does at least this much

-- hit is the damage to tanks. pierce is the share of the armor it ignores.
-- radius and damage are for buildings and go to Destruction.explode, see the hit points in Destruction.luau.
-- The cannons of one war do about the same damage per second to a side, those of the second about a quarter more.
-- The heavy ones are best against fronts.
TankStats.Weapons = {
	Gun_Puteaux37 = { reload = 1, speed = 300, radius = 4, damage = 110, hit = 20, pierce = 0, big = true },
	Gun_6pdr57 = { reload = 3, speed = 280, radius = 6, damage = 190, hit = 62, pierce = 0.4, big = true },
	Gun_Nordenfelt57 = { reload = 1.8, speed = 280, radius = 5.5, damage = 150, hit = 36, pierce = 0, big = true },
	Gun_Fiat65 = { reload = 2.1, speed = 280, radius = 5.5, damage = 160, hit = 42, pierce = 0.1, big = true },
	Gun_Schneider75 = { reload = 2.5, speed = 230, radius = 6.5, damage = 190, hit = 50, pierce = 0.2, big = true },
	Gun_FieldGun75 = { reload = 3.4, speed = 310, radius = 6.5, damage = 210, hit = 70, pierce = 0.4, big = true },
	Gun_Krupp77 = { reload = 3.7, speed = 300, radius = 7, damage = 220, hit = 75, pierce = 0.5, big = true },
	Gun_TrenchMortar = { reload = 4, speed = 120, radius = 11, damage = 300, hit = 55, pierce = 0, big = true },
	Gun_Flamethrower = { reload = 0.12, speed = 85, radius = 2, damage = 7, hit = 2.6, pierce = 0, big = false, life = 0.6, flame = true },
	MG_Hotchkiss8 = { reload = 0.16, speed = 450, radius = 1, damage = 16, hit = 2, pierce = 0, big = false },
	MG_Lewis = { reload = 0.13, speed = 450, radius = 1, damage = 13, hit = 1.6, pierce = 0, big = false },
	MG_MG08 = { reload = 0.18, speed = 450, radius = 1, damage = 19, hit = 2.4, pierce = 0, big = false },
	MG_Fiat14 = { reload = 0.14, speed = 450, radius = 1, damage = 14, hit = 1.7, pierce = 0, big = false },
	MG_Browning = { reload = 0.15, speed = 450, radius = 1, damage = 15, hit = 1.9, pierce = 0, big = false },
	MG_Vickers = { reload = 0.17, speed = 450, radius = 1, damage = 17, hit = 2.2, pierce = 0, big = false },
	MG_Schwarzlose = { reload = 0.2, speed = 450, radius = 1, damage = 21, hit = 2.7, pierce = 0, big = false },
	Gun_M3_75 = { reload = 2.2, speed = 310, radius = 6.5, damage = 210, hit = 55, pierce = 0.3, big = true },
	Gun_QF75 = { reload = 2.6, speed = 310, radius = 6.5, damage = 215, hit = 65, pierce = 0.35, big = true },
	Gun_ZiS85 = { reload = 3, speed = 330, radius = 7, damage = 230, hit = 75, pierce = 0.45, big = true },
	Gun_KwK42_75 = { reload = 3.2, speed = 380, radius = 6.5, damage = 220, hit = 79, pierce = 0.65, big = true },
	Gun_17pdr = { reload = 3.6, speed = 370, radius = 6.5, damage = 225, hit = 88, pierce = 0.7, big = true },
	Gun_KwK36_88 = { reload = 3.8, speed = 350, radius = 7.5, damage = 250, hit = 97, pierce = 0.65, big = true },
	Gun_D25_122 = { reload = 5.2, speed = 330, radius = 9, damage = 290, hit = 132, pierce = 0.6, big = true },
	Gun_M10_152 = { reload = 6, speed = 220, radius = 12, damage = 340, hit = 145, pierce = 0.2, big = true },
	MG_DT = { reload = 0.13, speed = 450, radius = 1, damage = 16, hit = 1.9, pierce = 0, big = false },
	MG_M1919 = { reload = 0.14, speed = 450, radius = 1, damage = 17, hit = 2.1, pierce = 0, big = false },
	MG_Besa = { reload = 0.16, speed = 450, radius = 1, damage = 20, hit = 2.5, pierce = 0, big = false },
	MG_MG34 = { reload = 0.11, speed = 450, radius = 1, damage = 14, hit = 1.7, pierce = 0, big = false },
	Top_MG34AA = { reload = 0.11, speed = 450, radius = 1, damage = 14, hit = 1.7, pierce = 0, big = false },
	Top_M2Browning = { reload = 0.2, speed = 480, radius = 1.5, damage = 30, hit = 3.2, pierce = 0.2, big = false },
	Top_DShK = { reload = 0.22, speed = 480, radius = 1.5, damage = 33, hit = 3.6, pierce = 0.2, big = false },
	Top_Calliope = { reload = 0.7, speed = 170, radius = 5, damage = 120, hit = 11, pierce = 0, big = true, spread = 0.03 },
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
