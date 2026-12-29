# Roblox WW1 tank kit

Eleven WW1 tanks split into interchangeable parts. See [TANKS.md](TANKS.md) for the roster, [PROGRESS.md](PROGRESS.md) for how players earn parts, [DESERT.md](DESERT.md) for the destructible desert town, [VILLAGE.md](VILLAGE.md) for the French village.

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
| Base (10) | RenaultFT, MarkIV, A7V, SaintChamond, Schneider, Whippet, Fiat2000, LKII, MarkVIII, Char2C | ground |
| Hull (10) | same names as the bases | base |
| Turret (8) | RenaultFT, Lincoln, A7V, Fiat2000, LKII, Char2C, Char2CRear, Girod | hull |
| Sponson (5, L+R) | MarkIVMale, MarkIVFemale, A7VU, MarkVIII, KWagen | base |
| Gun (9) | Puteaux37, 6pdr57, Nordenfelt57, Schneider75, FieldGun75, Fiat65, Krupp77, TrenchMortar, Flamethrower | turret, sponson, or the front of the A7V, Saint-Chamond and Schneider hulls |
| MG (7) | Hotchkiss8, Lewis, MG08, Vickers, Fiat14, Browning, Schwarzlose | any MG socket, also any Gun socket |
| Tail | TailSkid, SteeringWheels | base, rear |
| Deck | UnditchingBeam, Fascine, FuelDrums, Stowage | hull roof |
| Side | Exhaust, SpareLinks, Tools | hull, left or right |
| Lamp | Lamp, Pennant | hull, front roof |
| Nose | WireCutter, Ram, Roller | hull, front |
| Roof | GrenadeRoof, Searchlight | the turret ring, when there is no turret |

`catalog.json` lists eleven historical builds under `tanks` and six made-up mixes under `beasts`.

## How parts go together

Each part's origin is its own mounting point. To attach one, set its CFrame to
`parent.CFrame * CFrame.new(socket.pos) * CFrame.Angles(0, math.rad(socket.yaw), 0)`
with `pos` and `yaw` from `catalog.json`.

There are three special rules.

**Hull height.** If `hull.bottomWidth <= base.wellWidth`, the hull drops between the
tracks at `Hull_Low`. Otherwise it sits on top at `Hull_High`, and the base's `riser` fills the gap at `Hull_Low`.

**Sponsons on tractor-style bases.** If the base has `sponsonFollowsHull`, set the sponson's sideways position to
`max(|socket x|, hull.sideX)`, so it always sits on the outside of a wide hull.

**Two turrets.** Only the Char 2C hull has a `Turret_2` socket. It takes any turret, and it starts out facing backwards.

Separate meshes where the game needs them: left/right track, idler and sprocket wheels (all bases except the Mark IV, Whippet, Mark VIII and Char 2C), and gun barrels
(pivot at the trunnion, for elevation and recoil). For moving tracks, clone `*_TrackLink` along `trackPath`,
or simply swap the static track mesh.

## Importing into Studio

Not yet tested in Studio, so try one part first.

- Use the 3D Importer with Scale Unit = Studs. Front is -Z.
- If the PBR maps do not come through, add a SurfaceAppearance and assign the files from `models/textures`.
- `Extra_Pennant`'s cloth is painted, so tinting it gives a team flag.
- For player paint colours use `*_Tint.png` as ColorMap with AlphaMode = TintMask and set `SurfaceAppearance.Color`.
  Only the paint is tinted, not metal, wood or mud. The docs say SurfaceAppearance generally can't be changed
  by scripts at runtime, so check how to offer colours in-game (e.g. one pre-made variant per paint).
- Socket empties are named `*_Att`. Roblox's docs do not say they become Attachments; `catalog.json` is the source of truth.
- Rivets have no underside faces, they sit on the armour.

## Rebuilding

    blender -b -P tools/build.py -- check         # fit test of all combinations
    blender -b -P tools/build.py -- bake [part]   # textures
    blender -b -P tools/build.py -- export        # fbx, glb, blend, catalog
    blender -b -P tools/build.py -- render [tank|lineup|beasts]

The export runs as three stages that can go side by side: `export-parts [parts]`, `export-tanks [tanks]`, `blend [tanks]`.
A `DRAFT=1` in front of a render makes it small and quick.

The first three tanks are in `tools/parts.py`, all later ones in `tools/parts2.py`. New parts go there.
