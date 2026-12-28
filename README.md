# Roblox WW1 tank kit

Three WW1 tanks split into interchangeable parts. See [TANKS.md](TANKS.md) for the roster and [DESERT.md](DESERT.md) for the destructible desert town, [VILLAGE.md](VILLAGE.md) for the French village.

    models/tanks/       complete tanks: .blend (metres), .fbx / .glb (1 unit = 1 stud)
    models/parts/<slot> every part on its own: .fbx / .glb
    models/tank_kit.blend  all parts laid out, with socket empties
    models/textures/    Color, Tint, Normal, Roughness, Metalness per part
    models/catalog.json slots, socket positions, sizes, triangle counts, track paths
    models/previews/    renders
    tools/              generator scripts

## Slots

| Slot | Parts | Mounts on |
|---|---|---|
| Base | RenaultFT, MarkIV, A7V | ground |
| Hull | RenaultFT, MarkIV, A7V | base |
| Turret | RenaultFT, Lincoln, A7V | hull |
| Sponson (L+R) | MarkIVMale, MarkIVFemale, A7VU | base |
| Gun | Puteaux37, 6pdr57, Nordenfelt57 | turret, sponson, A7V hull front |
| MG | Hotchkiss8, Lewis, MG08 | any MG socket, also any Gun socket |
| Extras | TailSkid, UnditchingBeam, Fascine, Exhaust, Lamp | Tail, Deck, Side, Lamp sockets |

## How parts go together

Each part's origin is its own mounting point. To attach one, set its CFrame to
`parent.CFrame * CFrame.new(socket.pos) * CFrame.Angles(0, math.rad(socket.yaw), 0)`
with `pos` and `yaw` from `catalog.json`.

There is one special rule, for hulls. If `hull.bottomWidth <= base.wellWidth`, the hull drops between the
tracks at `Hull_Low`. Otherwise it sits on top at `Hull_High`, and the base's `riser` fills the gap at `Hull_Low`.

Separate meshes where the game needs them: left/right track, idler and sprocket wheels (FT, A7V), and gun barrels
(pivot at the trunnion, for elevation and recoil). For moving tracks, clone `*_TrackLink` along `trackPath`,
or simply swap the static track mesh.

## Importing into Studio

Not yet tested in Studio, so try one part first.

- Use the 3D Importer with Scale Unit = Studs. Front is -Z.
- If the PBR maps do not come through, add a SurfaceAppearance and assign the files from `models/textures`.
- For player paint colours use `*_Tint.png` as ColorMap with AlphaMode = TintMask and set `SurfaceAppearance.Color`.
  Only the paint is tinted, not metal, wood or mud. The docs say SurfaceAppearance generally can't be changed
  by scripts at runtime, so check how to offer colours in-game (e.g. one pre-made variant per paint).
- Socket empties are named `*_Att`. Roblox's docs do not say they become Attachments; `catalog.json` is the source of truth.
- Rivets have no underside faces, they sit on the armour.

## Rebuilding

    blender -b -P tools/build.py -- check         # fit test of all combinations
    blender -b -P tools/build.py -- bake [part]   # textures
    blender -b -P tools/build.py -- export        # fbx, glb, blend, catalog
    blender -b -P tools/build.py -- render [tank|grid]

New parts go in `tools/parts.py`.
