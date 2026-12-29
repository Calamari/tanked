"""Splits a .glb with too many meshes for one upload to Roblox (200 or more failed) into two files next to it.

    python tools/split_glb.py models/village/TownHall.glb      # writes TownHall_1.glb and TownHall_2.glb

Upload both and put both asset ids into the import tool: TownHall = { first, second }. The files can be deleted then.
"""
import json
import struct
import sys

path = sys.argv[1]
data = open(path, "rb").read()
length = struct.unpack("<I", data[12:16])[0]
gltf = json.loads(data[20:20 + length])
rest = data[20 + length:]  # the binary chunk stays whole
with_mesh = [i for i, n in enumerate(gltf["nodes"]) if "mesh" in n]
half = len(with_mesh) // 2
for number, keep in enumerate((with_mesh[:half], with_mesh[half:]), 1):
    keep = set(keep)
    part = json.loads(json.dumps(gltf))
    index, nodes, meshes = {}, [], []
    for i, node in enumerate(part["nodes"]):
        if "mesh" in node and i not in keep:
            continue
        index[i] = len(nodes)
        if "mesh" in node:
            meshes.append(part["meshes"][node["mesh"]])
            node["mesh"] = len(meshes) - 1
        nodes.append(node)
    for node in nodes:
        if "children" in node:
            node["children"] = [index[c] for c in node["children"] if c in index]
            if not node["children"]:
                del node["children"]
    for scene in part["scenes"]:
        scene["nodes"] = [index[n] for n in scene["nodes"] if n in index]
    part["nodes"], part["meshes"] = nodes, meshes
    text = json.dumps(part, separators=(",", ":")).encode()
    text += b" " * (-len(text) % 4)
    out = path.replace(".glb", "_%d.glb" % number)
    with open(out, "wb") as f:
        f.write(struct.pack("<4sII", b"glTF", 2, 20 + len(text) + len(rest)))
        f.write(struct.pack("<I4s", len(text), b"JSON") + text + rest)
    print(out, len(meshes), "meshes")
