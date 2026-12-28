# Training ground

The lever at the right of the garage door sends the player to the desert, in the tank they have built. The tank needs at
least one gun or machine gun. Everyone shares one training ground. It lies in the same place, 3000 studs from the garage.

## Playing

| | Keyboard and mouse | Gamepad | Touch |
|---|---|---|---|
| Drive | WASD | left stick | left thumb |
| Turret and guns | mouse or arrow keys | right stick | right thumb |
| Fire | left click or space, hold to repeat | R2 | tap on the right half |
| Back to the garage | G | Y | button |

The turret turns with the hull. The circle shows where the main gun's shell will land. One shot fires every gun that is
loaded. Guns outside the turret keep their direction and only follow up and down if they face forward.

## Who decides what

The driver's client moves the tank and turns the turret. The server flies the shells, checks reload times and decides what
breaks, by shots (`Destruction.explode`) and by driving into things (`Destruction.ram`). Turret and guns are turned on
every client from the attributes `TurretYaw` and `GunPitch` of the tank model.

## Where things are in the place

| Path | File | What |
|---|---|---|
| `ReplicatedStorage.Training.TankStats` | `game/training/TankStats.luau` | speed, reload, damage: change the balance here |
| `ReplicatedStorage.Training.TankEffects` | `TankEffects.luau` | muzzle flash, tracer, impact, recoil |
| `ReplicatedStorage.Training.TouchSticks` | `TouchSticks.luau` | the two virtual sticks |
| `ServerScriptService.Training.TankFactory` | `TankFactory.luau` | builds a drivable tank from a build |
| `ServerScriptService.Training.TrainingGround` | `TrainingGround.luau` | where the desert is, what comes back and when |
| `ServerScriptService.Training.TrainingServer` | `TrainingServer.server.luau` | lever, shells, ramming |
| `ServerScriptService.Training.*` | `game/*.luau` | map and destruction, see DESERT.md |
| `StarterPlayerScripts.TankClient` | `TankClient.client.luau` | driving, camera, crosshair, door |
| `ReplicatedStorage.DesertKit` | | one Model per desert asset |

## Setting up the place

Run these in Studio's command bar, in this order: `tools/setup_training.luau` (remotes, controls, lever),
`tools/import_desert_kit.luau` (uploaded models), `tools/training_terrain.luau` (sand and border walls).

Nothing breakable is solid for tanks (collision group `Breakable`). Driving into it breaks it and slows the tank down.
Crates in front of the tank burst, other loose pieces are thrown aside. Large loose pieces (`Wreck`) stop shells, small
ones (`Debris`) don't. The limits are at the top of `game/Destruction.luau`.
