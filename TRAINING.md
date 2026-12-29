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

## Damage

A tank has one health bar: the health of its base plus the health of its hull. Heavier hulls are slower. A hit takes the
gun's damage times the armor share of the place it hits, and at least 1.

| Front | Turret | Side | Rear |
|---|---|---|---|
| 50% | 70% | 100% | 150% |

| Gun | Role | Damage | Reload |
|---|---|---|---|
| Puteaux 37 | light | 20 | 1 s |
| Nordenfelt | medium | 36 | 1.8 s |
| Fiat 65 | medium, ignores 10% of the armor | 42 | 2.1 s |
| Schneider 75 | medium, ignores 20% | 50 | 2.5 s |
| 6-pounder | heavy, ignores 40% | 62 | 3 s |
| Field gun 75 | heavy, ignores 40% | 70 | 3.4 s |
| Krupp 77 | heavy, ignores 50% | 75 | 3.7 s |
| Trench mortar | slow shell, largest blast on buildings | 55 | 4 s |
| Flamethrower | reaches about 50 studs | 2.6 | 0.12 s |
| M3 75, QF 75 | WW2, quick | 55, 65 | 2.2 s, 2.6 s |
| ZiS 85, KwK 42 | WW2, ignore 45% and 65% | 75, 79 | 3 s, 3.2 s |
| 17-pounder, KwK 36 | WW2, ignore 70% and 65% | 88, 97 | 3.6 s, 3.8 s |
| D-25 | WW2, ignores 60% | 132 | 5.2 s |
| M-10 howitzer | WW2, slow shell, largest blast of all | 145 | 6 s |
| Calliope | roof rockets, not precise | 11 | 0.7 s |
| Machine guns | constant fire | 1.6 to 3.6 | 0.11 to 0.22 s |

All of these numbers are in `TankStats.luau`, and the parts menu in the garage shows them. Shells hit three kinds of
hidden parts of a tank: `Body`, `Sponson` and `TurretArmor` (see `TankFactory`). The turret counts as round, because only
the clients turn it. A destroyed tank starts again after 4 seconds. The target tank on the field
comes back too, each time as the next of fifteen builds (`TargetTanks.luau`). Hits, kills and supply crates pay: see [PROGRESS.md](PROGRESS.md).
Each time somebody drives out of the garage, the ground they go to is reset at once: the target tank is whole again and everything broken
is back (`resetGround` in the server script). If another player is still there, nothing is reset.

## Who decides what

The driver's client moves the tank and turns the turret. The server flies the shells, checks reload times and decides what
breaks, by shots (`Destruction.explode`) and by driving into things (`Destruction.ram`). Turret and guns are turned on
every client from the attributes `TurretYaw` and `GunPitch` of the tank model.

Wheels and tracks turn only on the players' screens (`RunningGear.luau`): once a tank moves, loose wheels and single
track links from `ReplicatedStorage.Garage.TrackLinks` replace the stiff ones. Each side follows the ground below it.

A building that is hit stays visible for a moment, until each client has drawn its pieces (`Pieces.luau`). While a player
drives, one of each piece of that map is kept loaded high above it.

## Where things are in the place

| Path | File | What |
|---|---|---|
| `ReplicatedStorage.Training.TankStats` | `game/training/TankStats.luau` | speed, reload, damage: change the balance here |
| `ReplicatedStorage.Training.TankEffects` | `TankEffects.luau` | muzzle flash, tracer, impact, recoil |
| `ReplicatedStorage.Training.TouchSticks` | `TouchSticks.luau` | the two virtual sticks |
| `ReplicatedStorage.Training.RunningGear` | `RunningGear.luau` | turns wheels and tracks |
| `ReplicatedStorage.Training.TrackPaths` | `TrackPaths.luau` | generated: where the track links go |
| `ReplicatedStorage.Training.Pieces` | `Pieces.luau` | loads the pieces of buildings ahead, so they don't blink when hit |
| `ServerScriptService.Training.TankFactory` | `TankFactory.luau` | builds a drivable tank from a build |
| `ServerScriptService.Training.TrainingGround` | `TrainingGround.luau` | where the desert is, what comes back and when |
| `ServerScriptService.Training.VillageGround` | `VillageGround.luau` | the same for the village, see VILLAGE.md |
| `ServerScriptService.Training.TrainingServer` | `TrainingServer.server.luau` | lever, shells, ramming |
| `ServerScriptService.Training.*` | `game/*.luau` | map and destruction, see DESERT.md |
| `StarterPlayerScripts.TankClient` | `TankClient.client.luau` | driving, camera, crosshair, door |
| `ReplicatedStorage.DesertKit` | | one Model per desert asset |

## Setting up the place

Run these in Studio's command bar, in this order: `tools/setup_training.luau` (remotes, controls, lever),
`tools/import_desert_kit.luau` (uploaded models), `tools/training_terrain.luau` (sand and border walls).

Nothing breakable is solid for tanks (collision group `Breakable`). Driving into it breaks it and slows the tank down.
Crates in front of the tank burst, other loose pieces are thrown aside. Large loose pieces (`Wreck`) stop shells, small
ones (`Debris`) don't. Pieces shot out of a wall (`Blown`) fly the way the shell did and only collide with the ground. The limits are at the top of `game/Destruction.luau`.
