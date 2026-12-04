"""Recolour the head GLB so that every printed part has its own colour, as in the CAD screenshots.

model/parts/hefest_head.glb draws all printed parts in one dark colour (as they will be printed). The stand and the
renders of the head show each part in its own colour; this writes that version from the same GLB, without CadQuery
or the team's assembly export: only the materials of the named part nodes change, the geometry is copied as it is.

Run:  python3 head_by_part.py ../../model/parts/hefest_head.glb <out.glb> [--cover=r,g,b]
      --cover: colour of the cover and its back panel, sRGB 0..1 (default: a lighter grey that reads on a dark background)
"""
import json
import struct
import sys

# sRGB colours of model/tools/head_glb.py --by-part; the cover is lighter here
PARTS = {
    "head_frame_v3": (0.16, 0.32, 0.62), "head_belt_cover": (0.80, 0.42, 0.12), "head_hotend_mount_1": (0.25, 0.60, 0.33),
    "head_hotend_mount_2_probe": (0.20, 0.62, 0.62), "head_triangle": (0.66, 0.20, 0.16), "head_duct": (0.85, 0.68, 0.15),
    "head_minifeeder": (0.55, 0.75, 0.25),
}
COVER = ("head_cover", "head_cover_back_panel")


def linear(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def main(src, out, cover):
    data = open(src, "rb").read()
    magic, version, _ = struct.unpack("<III", data[:12])
    jlen, jtype = struct.unpack("<II", data[12:20])
    assert magic == 0x46546C67 and jtype == 0x4E4F534A, "not a GLB with a JSON chunk first"
    gltf = json.loads(data[20:20 + jlen])
    rest = data[20 + jlen:]                                  # the binary chunk, unchanged

    colours = dict(PARTS, **{n: cover for n in COVER})
    seen = set()
    for node in gltf["nodes"]:
        name = node.get("name")
        if name not in colours or "mesh" not in node:
            continue
        mat = len(gltf["materials"])
        gltf["materials"].append({"name": name, "pbrMetallicRoughness": {
            "baseColorFactor": [linear(c) for c in colours[name]] + [1.0], "metallicFactor": 0.0, "roughnessFactor": 0.6}})
        for prim in gltf["meshes"][node["mesh"]]["primitives"]:
            prim["material"] = mat
        seen.add(name)
    missing = set(colours) - seen
    if missing:
        sys.exit("parts not found in the GLB: " + ", ".join(sorted(missing)))

    j = json.dumps(gltf, separators=(",", ":")).encode()
    j += b" " * (-len(j) % 4)
    with open(out, "wb") as f:
        f.write(struct.pack("<III", magic, version, 12 + 8 + len(j) + len(rest)))
        f.write(struct.pack("<II", len(j), jtype) + j + rest)
    print("wrote", out)


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    opt = next((a.split("=", 1)[1] for a in sys.argv if a.startswith("--cover=")), "0.34,0.38,0.44")
    main(args[0], args[1], tuple(float(v) for v in opt.split(",")))
