--!strict
-- All numbers for driving and shooting. Studs, seconds, radians.
export type Base = { speed: number, reverse: number, accel: number, turn: number }
export type Weapon = { reload: number, speed: number, radius: number, damage: number, big: boolean }

local TankStats = {}

TankStats.Bases = {
	Base_RenaultFT = { speed = 30, reverse = 16, accel = 22, turn = 1.1 },
	Base_MarkIV = { speed = 21, reverse = 12, accel = 13, turn = 0.7 },
	Base_A7V = { speed = 25, reverse = 13, accel = 16, turn = 0.8 },
} :: { [string]: Base }

-- radius and damage go to Destruction.explode. The hit points of the materials are in Destruction.luau.
TankStats.Weapons = {
	Gun_Puteaux37 = { reload = 1.2, speed = 300, radius = 4, damage = 110, big = true },
	Gun_6pdr57 = { reload = 2.2, speed = 280, radius = 6, damage = 170, big = true },
	Gun_Nordenfelt57 = { reload = 1.8, speed = 280, radius = 5.5, damage = 150, big = true },
	MG_Hotchkiss8 = { reload = 0.16, speed = 450, radius = 1, damage = 16, big = false },
	MG_Lewis = { reload = 0.13, speed = 450, radius = 1, damage = 13, big = false },
	MG_MG08 = { reload = 0.18, speed = 450, radius = 1, damage = 19, big = false },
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

-- Shells start inside the tank, not at the muzzle. Otherwise a barrel that sticks through a wall fires past it.
function TankStats.shellStart(muzzle: CFrame, tankCentre: Vector3): Vector3
	local back = math.clamp((muzzle.Position - tankCentre):Dot(muzzle.LookVector), 3, 16)
	return muzzle.Position - muzzle.LookVector * back
end

return TankStats
