# Earning parts

A player starts with a Renault FT, the Puteaux 37 gun and the Hotchkiss machine gun. Everything else is unlocked in the
tech tree (T, D-pad up, or the button in the garage), from left to right. It has one page for each world war. The first
WW2 parts need the last WW1 parts.

| Tier | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| WW1 wheels and hulls | free | 200 | 450 | 900 | 1800 |
| WW2 wheels and hulls | 2000 | 2500 | 3000 | 3500 | |

Turrets, side mounts, guns and machine guns cost less. A part can be paid in pieces, and what is paid is kept.

| What | Scrap | Research |
|---|---|---|
| Hit a player | 0.5 per damage point | |
| Destroy a player | 100 | 15% of the price of every part that tank used |
| Hit the target tank | 0.1 per damage point | |
| Destroy the target tank | 20 | 5% of the price of every part it used |
| Supply crate | 40 to 80 | 40% chance of 20% of the price of one part the player can work on |

A supply crate also repairs 35% of the health. The first one comes down 12 to 22 seconds after somebody arrives, the next
ones every 40 to 70 seconds, at least 60 studs from every tank. It stays for 100 seconds, with orange smoke above it.

## Where things are

| Path | File in `game/` | What |
|---|---|---|
| `ReplicatedStorage.Garage.TechTree` | `progress/TechTree.luau` | the tree and all prices |
| `ReplicatedStorage.Garage.TreeScreen` | `progress/TreeScreen.luau` | how the tree looks |
| `ServerScriptService.Progress` | `progress/Progress.luau` | scrap, research and build of each player, saving |
| `StarterPlayerScripts.ProgressClient` | `progress/ProgressClient.client.luau` | scrap counter, messages, opens the tree |
| `StarterPlayerScripts.SupplyClient` | `progress/SupplyClient.client.luau` | draws the crates |
| `ServerScriptService.Training.SupplyDrops` | `training/SupplyDrops.luau` | when and where crates fall, what is in them |
| `ServerScriptService.Training.TrainingServer` | `training/TrainingServer.server.luau` | pay for hits and kills (`PAY_PLAYER`, `PAY_TARGET`) |

`tools/setup_progress.luau` creates the remotes and keys, `tools/load_scripts.luau` loads scripts from a commit.

## Saving

Data store `Progress`, key `User_<user id>`. Only the server that holds the lock may save, so two servers can't overwrite
each other. If loading fails, the player plays on without saving and is told so. In Studio, saving needs
Game Settings > Security > Enable Studio Access to API Services. `tools/tests/progress_test.luau` tests it all without that.
`tools/tests/build_test.luau` checks that every part is in the tree and which parts fit together.

To try all parts in Studio, set the attribute `UnlockAll` to true on `ServerScriptService`.
