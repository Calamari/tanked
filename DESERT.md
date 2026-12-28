# Destructible desert town

    models/desert/*.fbx, *.glb     24 assets (1 unit = 1 stud)
    models/desert/desert_kit.blend   all assets, split into chunks
    models/desert/desert_town.blend  the complete map
    models/desert/previews/          renders
    game/                            Luau: destruction, map builder, generated data

## Assets

| Group | Assets |
|---|---|
| Buildings | House_Small, House_Dome, House_Large (two floors, balcony, stairs), Shop |
| Landmarks | ClockTower (82 studs high), Obelisk |
| Market | Market_Gate, Market_Arcade, Stall_Spices, Stall_Fruit, Stall_Pottery, Well, Cart, Crates, Amphorae |
| Nature | Palm_Tall, Palm_Short, Palm_Twin, Rock_Large, Bush_Dry |
| Cover | Wall_Straight, Wall_Broken, Sandbags |
| Effect | Rubble, left behind where a large building was destroyed |

## How destruction works

Each file holds one `<Asset>_Intact` mesh and the same object pre-broken into chunks (`<Asset>_C01`, ...).
Only the intact mesh is in the world until the first hit, so an untouched building is a single part.

1. A hit swaps the intact mesh for the chunks and knocks out those in range.
2. `Support.luau` checks what still holds up the rest. A chunk falls when it is held worse than it was built.
   If less than 45 % of the footprint is left, everything comes down.
3. Connected pieces fall as one body and break up on landing: tower tops and palms topple whole.
4. Loose pieces don't collide with tanks and disappear after 12 seconds, at most 350 at once.

Toughness per material and all limits are at the top of `game/Destruction.luau`.

## Setting it up in Studio

1. Import each `.fbx` (Scale Unit = Studs, keep "Set Pivot to Scene Origin" on). Put the models in
   `ServerStorage/DesertKit`, each named exactly like its file.
2. Set CollisionFidelity of the `_Intact` meshes to PreciseConvexDecomposition, or doors and the gate will be blocked.
   Scripts can't do this at runtime.
3. Put the files from `game/` as ModuleScripts in one folder in ServerScriptService, plus a Script:

```lua
local MapBuilder = require(script.Parent.MapBuilder)
local Destruction = require(script.Parent.Destruction)
MapBuilder.terrain()
MapBuilder.build(game.ServerStorage.DesertKit, workspace)

-- when a shell lands (radius in studs):  Destruction.explode(hitPosition, 5, 150)
-- every Heartbeat for each moving tank:
--   local keep = Destruction.ram(tank:GetPivot(), tankSize, velocity)   -- multiply the tank's speed by keep
```

4. Put tank parts in the collision group `Tanks`. `ram` expects the CFrame at the centre of the tank's box.

For a new round, call `Destruction.remove(model)` on each asset and build again.

## Tested, and not

Tested outside Studio with the real Luau files: every asset stands when intact, a direct shell hit works on every chunk
and never leaves floating pieces, and a tank drive-through always clears its path. Every exported chunk matches the catalog.
The map has no overlaps and a Mark IV can cross through the centre and round both flanks without touching anything.

Not tested: anything inside Studio. That covers import, real physics, network load and phone performance.

    tools/tests/run.sh [path to luau]                     # game code
    blender -b -P tools/env_build.py -- check             # structure of every asset
    blender -b -P tools/env_build.py -- map               # layout, lanes
    blender -b -P tools/env_build.py -- bake|export|blend|render ...

New assets go in `tools/env_parts.py`, the layout is in `tools/env_export.py`.
