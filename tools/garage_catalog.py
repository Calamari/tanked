"""Writes game/garage/TankCatalog.luau and game/training/TrackPaths.luau from models/catalog.json and the exported .glb files.

    python tools/garage_catalog.py
"""
import json, math, struct
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SLOTS = ["Base", "Riser", "Hull", "Turret", "SponsonL", "SponsonR", "Gun", "MG", "Top", "Adapter"]
TEXT = {  # title and one line for the parts menu
    "Base_RenaultFT": ("Renault FT", "Small and quick"),
    "Base_MarkIV": ("Mark IV", "Long, climbs trenches"),
    "Base_A7V": ("A7V", "Wide armoured skirt"),
    "Hull_RenaultFT": ("Renault FT", "Narrow and low"),
    "Hull_MarkIV": ("Mark IV", "Cab with 1 MG mount"),
    "Hull_A7V": ("A7V", "1 gun, 6 MG mounts"),
    "Turret_RenaultFT": ("Renault FT", "1 gun mount"),
    "Turret_Lincoln": ("Lincoln", "1 gun, 1 rear MG"),
    "Turret_A7V": ("A7V cupola", "1 gun, 1 rear MG"),
    "Sponson_MarkIVMale": ("Mark IV Male", "1 gun, 1 MG"),
    "Sponson_MarkIVFemale": ("Mark IV Female", "2 MGs"),
    "Sponson_A7VU": ("A7V-U", "1 gun, 1 MG"),
    "Gun_Puteaux37": ("Puteaux 37", "Light 37 mm gun"),
    "Gun_6pdr57": ("6-pounder", "57 mm gun"),
    "Gun_Nordenfelt57": ("Nordenfelt", "57 mm gun"),
    "MG_Hotchkiss8": ("Hotchkiss", "8 mm machine gun"),
    "MG_Lewis": ("Lewis", "Light machine gun"),
    "MG_MG08": ("MG 08", "Heavy machine gun"),
    "Base_SaintChamond": ("Saint-Chamond", "Short tracks"),
    "Base_Schneider": ("Schneider CA1", "Narrow tractor tracks"),
    "Base_Whippet": ("Whippet", "Quick, with mud chutes"),
    "Base_Fiat2000": ("Fiat 2000", "Slow and sturdy"),
    "Base_LKII": ("LK II", "Light, armoured sides"),
    "Base_MarkVIII": ("Mark VIII", "The longest rhomboid"),
    "Base_Char2C": ("Char 2C", "For the biggest tanks"),
    "Hull_SaintChamond": ("Saint-Chamond", "1 gun, 4 MG mounts"),
    "Hull_Schneider": ("Schneider CA1", "1 gun, 2 MG mounts"),
    "Hull_Whippet": ("Whippet", "Rear cab, 4 MG mounts"),
    "Hull_Fiat2000": ("Fiat 2000", "7 MG mounts"),
    "Hull_LKII": ("LK II", "1 rear MG mount"),
    "Hull_MarkVIII": ("Mark VIII", "5 MG mounts"),
    "Hull_Char2C": ("Char 2C", "2 turrets, 3 MG mounts"),
    "Turret_Fiat2000": ("Fiat 2000", "Dome, 1 gun mount"),
    "Turret_LKII": ("LK II", "1 gun mount"),
    "Turret_Char2C": ("Char 2C", "1 gun, 1 rear MG"),
    "Turret_Char2CRear": ("Char 2C rear", "1 gun mount"),
    "Turret_Girod": ("Girod", "1 gun mount"),
    "Sponson_MarkVIII": ("Mark VIII", "1 gun, 1 MG"),
    "Sponson_KWagen": ("K-Wagen", "1 gun, 1 MG"),
    "Gun_Schneider75": ("Schneider 75", "Short 75 mm gun"),
    "Gun_FieldGun75": ("Field gun 75", "Long 75 mm gun"),
    "Gun_Fiat65": ("Fiat 65", "65 mm gun"),
    "Gun_Krupp77": ("Krupp 77", "77 mm gun"),
    "Gun_TrenchMortar": ("Trench mortar", "Slow, huge blast"),
    "Gun_Flamethrower": ("Flamethrower", "Short range"),
    "MG_Vickers": ("Vickers", "Machine gun"),
    "MG_Fiat14": ("Fiat 14", "Machine gun"),
    "MG_Browning": ("Browning", "Machine gun"),
    "MG_Schwarzlose": ("Schwarzlose", "Machine gun"),
    "Base_Sherman": ("Sherman", "Quick and reliable"),
    "Base_T34": ("T-34", "The quickest WW2 wheels"),
    "Base_Panther": ("Panther", "Wide and quick"),
    "Base_Churchill": ("Churchill", "Slow, all-round tracks"),
    "Base_KV": ("KV", "Slow and heavy"),
    "Base_Tiger": ("Tiger", "The toughest wheels"),
    "Hull_Sherman": ("Sherman", "1 MG mount"),
    "Hull_T34": ("T-34", "Low, 1 MG mount"),
    "Hull_Panther": ("Panther", "Sloped, 1 MG mount"),
    "Hull_Churchill": ("Churchill", "Narrow, 1 MG mount"),
    "Hull_KV": ("KV", "1 MG mount"),
    "Hull_Tiger": ("Tiger", "The toughest hull, 1 MG mount"),
    "Turret_Sherman": ("Sherman", "1 gun, 1 MG, 1 roof gun"),
    "Turret_T34_85": ("T-34-85", "1 gun, 1 roof gun"),
    "Turret_Panther": ("Panther", "1 gun, 1 MG, 1 roof gun"),
    "Turret_Churchill": ("Churchill", "1 gun, 1 MG, 1 roof gun"),
    "Turret_KV2": ("KV-2", "Giant box: 1 gun, 1 rear MG, 1 roof gun"),
    "Turret_Tiger": ("Tiger", "1 gun, 1 MG, 1 roof gun"),
    "Gun_M3_75": ("M3 75", "Quick 75 mm gun"),
    "Gun_QF75": ("QF 75", "75 mm gun"),
    "Gun_ZiS85": ("ZiS 85", "85 mm gun"),
    "Gun_KwK42_75": ("KwK 42", "Very long 75 mm gun"),
    "Gun_17pdr": ("17-pounder", "Long 76 mm gun"),
    "Gun_KwK36_88": ("KwK 36", "Long 8.8 cm gun"),
    "Gun_D25_122": ("D-25", "122 mm gun"),
    "Gun_M10_152": ("M-10", "152 mm howitzer, huge blast"),
    "MG_DT": ("DT", "Machine gun"),
    "MG_M1919": ("M1919", "Machine gun"),
    "MG_Besa": ("Besa", "Machine gun"),
    "MG_MG34": ("MG 34", "Very quick machine gun"),
    "Top_MG34AA": ("MG 34 AA", "Roof machine gun"),
    "Top_M2Browning": ("M2 Browning", "Heavy roof machine gun"),
    "Top_DShK": ("DShK", "Heavy roof machine gun"),
    "Top_Calliope": ("Calliope", "Rocket launcher"),
}


def num(v):
    return f"{round(v, 3):g}"


def vec(v):
    return "{ " + ", ".join(num(x) for x in v) + " }"


def bounds(path):
    data = path.read_bytes()
    doc = json.loads(data[20:20 + struct.unpack("<I", data[12:16])[0]])
    out = {}
    for node in doc["nodes"]:
        if "mesh" not in node or node["name"].endswith("_TrackLink"):
            continue
        accs = [doc["accessors"][p["attributes"]["POSITION"]] for p in doc["meshes"][node["mesh"]]["primitives"]]
        lo = [min(a["min"][i] for a in accs) for i in range(3)]
        hi = [max(a["max"][i] for a in accs) for i in range(3)]
        t = node.get("translation", [0, 0, 0])
        out[node["name"]] = ([(l + h) / 2 + o for l, h, o in zip(lo, hi, t)], [h - l for l, h in zip(lo, hi)])
    return out


def main():
    parts = json.loads((ROOT / "models/catalog.json").read_text())["parts"]
    out = ["-- GENERATED by tools/garage_catalog.py. Studs, front = -Z, every part's origin is its mounting point.",
           "-- sockets: { name, type, position, yaw }. meshes: { centre, size }.",
           "local C: { [string]: any } = {}"]
    for name, p in sorted(parts.items(), key=lambda kv: SLOTS.index(kv[1]["slot"]) if kv[1]["slot"] in SLOTS else 99):
        if p["slot"] not in SLOTS:
            continue
        title, blurb = TEXT.get(name) or TEXT.get(name[:-2]) or (name, "")
        out.append(f'C.{name} = {{ slot = "{p["slot"]}", title = "{title}", blurb = "{blurb}",')
        for key, field in (("wellWidth", "wellWidth"), ("bottomWidth", "bottomWidth"), ("sideX", "sideX")):
            if key in p:
                out.append(f"\t{field} = {num(p[key])},")
        if p.get("sponsonFollowsHull"):
            out.append("\tsponsonFollowsHull = true,")
        if p.get("era") == "WW2":
            out.append('\tera = "WW2",')
        for flag in ("wide", "wideRing"):
            if p.get(flag):
                out.append(f"\t{flag} = true,")
        if "height" in p:
            out.append(f"\theight = {num(p['height'])},")
        if p.get("riser"):
            out.append(f'\triser = "{p["riser"]}",')
        out.append("\tsockets = {")
        for s in p.get("sockets", []):
            if s["type"] in SLOTS:
                out.append(f'\t\t{{ "{s["name"]}", "{s["type"]}", {vec(s["pos"])}, {num(s["yaw"])} }},')
        out.append("\t},\n\tmeshes = {")
        for mesh, (c, size) in bounds(ROOT / "models" / (p["file"] + ".glb")).items():
            out.append(f"\t\t{mesh} = {{ {vec(c)}, {vec(size)} }},")
        out.append("\t},\n}")
    out.append("return C\n")
    (ROOT / "game/garage/TankCatalog.luau").write_bytes("\n".join(out).encode())
    tracks = ["-- GENERATED by tools/garage_catalog.py. The way of the track links around the wheels, one point { y, z } per link,",
              "-- forwards along the ground. x: how far out the tracks are. pitch: from link to link.",
              "local T: { [string]: { x: number, pitch: number, points: { { number } } } } = {}"]
    for name, p in sorted(parts.items()):
        if "trackPath" in p:
            points = p["trackPath"]["points"]
            pitch = sum(math.dist(a, b) for a, b in zip(points, points[1:] + points[:1])) / len(points)
            tracks.append(f'T.{name} = {{ x = {num(p["trackPath"]["x"])}, pitch = {round(pitch, 5)}, points = {{ ' + ", ".join(f"{{ {num(y)}, {num(z)} }}" for y, z in points) + " } }")
    tracks.append("return T\n")
    (ROOT / "game/training/TrackPaths.luau").write_bytes("\n".join(tracks).encode())


main()
