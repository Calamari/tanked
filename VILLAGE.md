# Destructible French village

    models/village/*.fbx, *.glb       36 assets (1 unit = 1 stud)
    models/village/village_kit.blend  all assets, split into chunks
    models/village/village_town.blend the complete map
    models/village/previews/          renders

It uses the same destruction system as the desert town. How that works is described in [DESERT.md](DESERT.md).

## Assets

| Group | Assets |
|---|---|
| Houses | Cottage, House_Timber (half-timbered, upper floor overhangs), House_Town (brick, slate roof), Bakery, Cafe, House_Ruin (already shelled) |
| Landmarks | Church and Church_Tower, TownHall (clock turret, flags), MarketHall (open, tanks can drive in), Windmill, StoneBridge |
| Farm | Barn, HayWagon, Haystack, Vines, Fence |
| Square | Fountain, Monument, Calvary, StreetLamp, Signpost, CafeTables, Barrels |
| Nature | Tree_Plane, Tree_Poplar, Tree_Apple, Tree_Blasted, Hedge, Poppies |
| War and cover | FieldGun, BarbedWire, Sandbag_Wall, Wall_Stone, Wall_Stone_Broken |
| Effects | Rubble_Brick, left where a large masonry building was destroyed |

## Special behaviour

- **Church_Tower** is separate from the nave, 9.1 m in front of the nave's centre. It falls once less than 72 % of its foot is left
  (`collapse` in `tools/village_parts.py`, 45 % for everything else): one tank through it, or a few shells.
- **StoneBridge** has its roadway level with the ground, so it needs a stream bed below it. Tanks drive over it without damage.
  One shell makes a hole, several drop it. The stream can be forded anywhere, so losing the bridges never locks a team out.
- **Water** is terrain water, about two studs deep, saved in the place. Shells ignore it and tanks do not float. Its color and waves are set in
  `tools/village_terrain.luau`. On low graphics quality Roblox draws it opaque, on high quality you see the stream bed and reflections.
- **CafeTables, Barrels, Haystack** fly apart piece by piece. Barrels burst into planks on a direct hit.

## The map

Two halves, the second one rotated by 180 degrees, so both teams get equal ground. A stream separates them.
Three bridges cross it. The church faces the town hall across the river.
Around the centre are market squares, farms, orchards, vineyards, shell craters and poppy fields.

## In the game

The lever to the left of the garage door leads to the village, 3000 studs behind the garage. The lever and the map only
appear once `ReplicatedStorage.VillageKit` holds the models. Tanks start on both sides in turns, a target tank stands on
the road into the village. `game/training/VillageGround.luau` has the place, the starting points and the times.

1. The models are uploaded, their asset ids are in `tools/import_village_kit.luau`. After changing one, upload it again,
   put in the new id and run the tool. The town hall has too many meshes for one upload, see `tools/split_glb.py`.
2. `tools/setup_training.luau` makes the lever.
3. The ground is saved in the place already. `tools/village_terrain.luau` builds it again.

## Setting it up elsewhere

Import settings and collision are as in [DESERT.md](DESERT.md), with the models in `ServerStorage/VillageKit`.
Also put `Splinters` from the desert kit in there, or barrels won't burst into planks.
All files from `game/` go in one folder, both kits' data included.
`VillageCatalog.luau` is too long for one Studio script, so load it with `tools/load_village_catalog.luau`.

```lua
local MapBuilder = require(script.Parent.MapBuilder)
MapBuilder.terrain("Village")      -- grass, cobbles, dirt roads, stream bed, craters
MapBuilder.build(game.ServerStorage.VillageKit, workspace, "Village")
local spawns = MapBuilder.maps.Village.spawns
```

Single assets: `MapBuilder.place(templates, parent, "Windmill", CFrame.new(...))`. The training course also works with this kit's
assets if you add them to `TRAINING` in `tools/desert_map.py`.

## Tested, and not

Tested outside Studio with the real Luau files: everything stands when intact, a direct shell hit works on every chunk and leaves
nothing floating, a tank clears its path, the bridge carries a tank, the tower falls when rammed.
The map has no overlaps, nothing stands in the stream, and a Mark IV can cross all three bridges and both flanks without touching anything.

Tested in Studio with one player: import, driving, the middle bridge, shooting and ramming the church tower, 60 frames per second on a PC.
Not tested: several players, phone performance. `MapBuilder.build` takes an origin, so both maps can exist at once.

## Changing it

    blender -b -P tools/env_build.py -- --kit=village check
    blender -b -P tools/env_build.py -- --kit=village look out.png Cafe Bakery     # textured close-up
    blender -b -P tools/env_build.py -- --kit=village bake|export|map|blend|render map|street|square|river|crash|sheet 0-4

Assets are in `tools/village_parts.py`, colours in `tools/env_materials.py`, the layout is in `tools/village_map.py`.
A new kit needs its own `<kit>_parts.py` and `<kit>_map.py`, plus one line each in `Destruction.luau` and `MapBuilder.luau`.
Signs use the Liberation Serif font when it is installed.
