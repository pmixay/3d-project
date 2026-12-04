"""Write the scenes for render.mjs: every part as an STL in assembly position plus scenes.json.

Run:  python3 render.py <work dir>      then render.mjs (see its header) to get the pictures.
"""
import json
import os
import sys

import cadquery as cq

import build
import parts
import vitamins
from params import *          # noqa: F401,F403

PRINT_COLORS = {"base": "#cfd6e0", "lid": "#b4bfcd", "wheel": "#f28c28", "arm": "#2e9e6b", "sled": "#3b82c4", "bushing": "#f28c28"}
VIT_COLORS = {"bearing": "#c9ced6", "screw": "#8d949e", "washer": "#b8bec7", "spring": "#d4d8de", "filament": "#e23d3d", "ptfe": "#f4f4f0",
              "switch_body": "#22252a", "switch_metal": "#cfd4da", "switch_plunger": "#c0392b", "opto_pcb": "#2a6fb8", "opto_black": "#17191c",
              "opto_pins": "#d9b44a"}
METAL = ("bearing", "screw", "washer", "spring", "switch_metal", "opto_pins")


def color_of(name):
    if name in PRINT_COLORS:
        return PRINT_COLORS[name]
    for k, c in VIT_COLORS.items():
        if name.startswith(k):
            return c
    return "#999999"


def export_all(work):
    os.makedirs(os.path.join(work, "stl"), exist_ok=True)
    shapes = {n: f() for n, f in parts.PRINTED.items() if n != "bushing"}
    shapes.update(vitamins.all_vitamins(tube_in=True))
    names = list(shapes)
    # extra shapes for the pictures of the manual: the parts as they lie on the printer bed, the wheel upside down
    px = 0.0
    for n in ("base", "lid", "wheel", "arm", "sled", "bushing"):
        s = build.on_bed(n, parts.PRINTED[n]())
        bb = s.val().BoundingBox()
        shapes["bed_" + n] = s.translate((px - bb.xmin, -(bb.ymin + bb.ymax) / 2, 0))
        px += bb.xlen + 8.0
    flip = lambda s: s.translate((-WHEEL[0], -WHEEL[1], 0)).rotate((0, 0, 0), (1, 0, 0), 180).translate((0, 0, DISC_Z[1]))
    shapes["up_wheel"] = flip(parts.wheel())
    shapes["up_bearing"] = flip(vitamins.bearing(*WHEEL))
    for n, s in shapes.items():
        cq.exporters.export(s, os.path.join(work, "stl", n + ".stl"), tolerance=0.02, angularTolerance=0.15)
    return names


def part(name, offset=(0, 0, 0), opacity=1.0, color=None):
    return {"file": name + ".stl", "color": color or color_of(name), "offset": list(offset), "opacity": opacity,
            "metal": name.startswith(METAL), "edges": not name.startswith(("spring", "filament")), "name": name}


def scene(name, plist, pos, target, size=(1600, 1200), fov=24, ortho=None, up=(0, 0, 1), ground=-FLOOR, points=None, transparent=False):
    cam = {"pos": list(pos), "target": list(target), "fov": fov, "up": list(up)}
    if ortho:
        cam["ortho"] = ortho
    return {"name": name, "parts": plist, "camera": cam, "size": list(size), "ground": ground, "points": points or {},
            "transparent": transparent}


def lifted(names, dz, dx=0.0, dy=0.0, opacity=1.0):
    return [part(n, offset=(dx, dy, dz), opacity=opacity) for n in names]


def scenes(names, debug=False):
    vit = [n for n in names if n not in parts.PRINTED]
    lid_screws = [n for n in vit if n.startswith("screw_lid")]
    switch = ["switch_body", "switch_metal", "switch_plunger"]
    opto = ["opto_pcb", "opto_black", "opto_pins"]
    arm = ["arm", "bearing_idler"]
    wheel = ["wheel", "bearing_wheel"]
    inside = ["wheel", "arm", "sled", "bearing_wheel", "bearing_idler", "screw_axle", "screw_pivot", "washer_pivot", "screw_adjust", "spring"] + switch + opto
    P = lambda ns: [part(n) for n in ns]
    mid = (-10, 7, 5)
    eye = (-150, -190, 210)
    zf = ZF
    out = []
    if debug:
        out.append(scene("dbg_top", P(["base"] + inside), (-10, 7, 400), (-10, 7, 0), up=(0, 1, 0), ortho=100, size=(1800, 1400)))
        out.append(scene("dbg_iso2", P(["base"] + inside), (140, 200, 170), mid, fov=22))
        out.append(scene("dbg_base", [part("base")], (-120, -170, 230), mid, fov=22))
        out.append(scene("dbg_base2", [part("base")], (130, 190, 200), mid, fov=22))
        out.append(scene("dbg_lid", [part("lid")], (-120, -150, -160), (-10, 7, 12), fov=22, ground=None))
        return out

    # --- what it is ---
    out.append(scene("open", P(["base", "filament", "ptfe_in", "ptfe_out"] + inside), eye, mid, fov=21, size=(1600, 1150), points={
        "wheel": (-9, RF + 9, DISC_Z[1]), "opto": (0, PCB_Y - 4, 13.2), "idler": (3, -8, 6), "spring": (28, SPRING_Y, 4),
        "switch": (-30, -14, 7), "adjust": (parts.ADJ_X, parts.OY0 - 14, ADJ_Z), "tube_out": (58, 0, zf + 2), "tube_in": (-78, 0, zf + 2),
        "cable": (parts.OX0, 20, 8), "ear": (10, parts.OY0 - 6, 0), "pivot": (PIVOT[0], PIVOT[1], 9)}))
    # the same view for the exhibition stand (submission/stand/img/stand_sensor.png): no background, no shadow, framed tight, print size
    out.append(scene("stand_sensor", P(["base", "filament", "ptfe_in", "ptfe_out"] + inside), eye, (-7, 5, 1), fov=16.5, size=(2400, 1500),
                     ground=None, transparent=True))
    out.append(scene("closed", P(["base", "lid", "filament", "ptfe_in", "ptfe_out", "screw_adjust"] + lid_screws), eye, (-10, 7, 8), fov=21, size=(1600, 1150),
                     points={"arrow": (-4, -15, INNER_H + LID_T), "in": (-78, 0, zf), "out": (58, 0, zf)}))
    ex = (P(["base"]) + lifted(arm + ["spring"], 26) + lifted(["washer_pivot"], 40) + lifted(["screw_pivot"], 50) + lifted(wheel, 44)
          + lifted(["screw_axle"], 66) + lifted(["sled"], 22) + lifted(switch, 38) + lifted(opto, 30) + lifted(["screw_adjust"], 0, dy=-16)
          + lifted(["lid"], 92) + lifted(lid_screws, 112) + lifted(["ptfe_in"], 0, dx=-14) + lifted(["ptfe_out"], 0, dx=14))
    out.append(scene("exploded", ex, (-242, -315, 310), (-10, 7, 64), fov=24, size=(1500, 1750), ground=None, points={
        "base": (-40, parts.OY0, 6), "lid": (-40, parts.OY0, 92 + INNER_H + 1), "wheel": (-12, RF - 12, 44 + DISC_Z[1]), "arm": (10, -9, 26 + 6),
        "sled": (parts.SLED_X0 + 3, -19, 22 + 3), "switch": (-34, -13, 38 + 7), "opto": (-20, PCB_Y, 30 + 14), "spring": (27, SPRING_Y, 26 + 3),
        "screw_axle": (0, RF, 66 + 8), "screw_pivot": (PIVOT[0], PIVOT[1], 50 + 9), "washer": (PIVOT[0], PIVOT[1], 40 + 6.5),
        "adjust": (parts.ADJ_X, parts.OY0 - 19 - 16, ADJ_Z), "lid_screw": (POSTS[2][0], POSTS[2][1], 112 + INNER_H + 5),
        "brg_wheel": (0, RF - 4, 44 + 1.8), "brg_idler": (-4, IDLER[1] - 3, 26 + 3), "tube_in": (-85, 0, zf + 2), "tube_out": (70, 0, zf + 2)}))
    bed = ["bed_base", "bed_lid", "bed_wheel", "bed_arm", "bed_sled", "bed_bushing"]
    out.append(scene("plate", [part(n, color=PRINT_COLORS[n[4:]]) for n in bed], (165, -250, 330), (165, -6, 0), fov=22, size=(1800, 760), ground=0,
                     points={"base": (46, -46, 8), "lid": (147, -36, 4), "wheel": (219, -20, 4), "arm": (258, -13, 3), "sled": (292, -8, 3), "bushing": (322, -9, 2)}))

    # --- assembly steps ---
    out.append(scene("s1", [part("up_wheel", color=PRINT_COLORS["wheel"]), part("up_bearing", offset=(0, 0, 14)), part("arm", offset=(42, 12, -0.3)),
                            part("bearing_idler", offset=(42, 12, 13))], (-60, -120, 110), (18, 2, 6), fov=22, size=(1500, 900), ground=0,
                     points={"b1": (0, 0, 14 + 3), "hub": (0, 0, 8.5), "post_top": (42, 12 + IDLER[1], 7.5), "w": (-12, -8, 1.6), "b2": (42, 12 + IDLER[1], 13 + 4), "post": (42 + 5, 12 + IDLER[1], 1.5),
                             "ring": (42 + PIVOT[0], 12 + PIVOT[1], 6)}))
    step_eye, step_size = (-140, -200, 215), (1600, 1250)
    out.append(scene("s2", P(["base"]) + lifted(arm, 22) + lifted(["washer_pivot"], 34) + lifted(["screw_pivot"], 44) + lifted(["spring"], 16),
                     step_eye, (-6, 4, 14), fov=21, size=step_size, points={
        "boss": (PIVOT[0], PIVOT[1], PIVOT_BOSS_H), "ring": (PIVOT[0], PIVOT[1], 22 + 3), "arm": (8, -8, 22 + 6), "screw": (PIVOT[0], PIVOT[1], 44 + 9.5), "washer": (PIVOT[0] + 3.5, PIVOT[1], 34 + 6.6),
        "spring": (27, SPRING_Y, 16 + 5), "trough": (27, SPRING_Y, 1), "axle": (0, RF, 2)}))
    done = ["base"] + arm + ["washer_pivot", "screw_pivot", "spring"]
    out.append(scene("s3", P(done) + lifted(wheel, 26) + lifted(["screw_axle"], 46), step_eye, (-6, 4, 14), fov=21, size=step_size, points={
        "wheel": (-14, RF - 6, 26 + DISC_Z[1]), "hub": (0, RF, 26 + 2), "screw": (0, RF, 46 + 8.8), "axle": (0, RF, 3), "idler": (0, IDLER[1], 6)}))
    done += wheel + ["screw_axle"]
    out.append(scene("s4", P(done) + lifted(["sled"], 16) + lifted(switch, 32) + lifted(["screw_adjust"], 0, dy=-14), step_eye, (-8, 0, 12), fov=21, size=step_size,
                     points={"sled": (parts.SLED_X0 + 4, -19, 16 + 3), "switch": (-34, -13, 32 + 7), "screw": (parts.ADJ_X, parts.OY0 - 19 - 14, ADJ_Z),
                             "rails": (parts.SLED_X0 - 1, -20, 3), "term": (SW_X0 + 10.4, SW_TOP_Y - SW_H - 3.5, 32 + 4), "lever": (SW_X0 + 16.5, -3.3, 32 + 7),
                             "boss": (parts.ADJ_X, parts.OY0 - 3.6, 5)}))
    done += ["sled", "screw_adjust"] + switch
    out.append(scene("s5", P(done) + lifted(opto, 20, dx=parts.OPTO_SLIDE, opacity=0.4) + lifted(opto, 0), (-90, -215, 225), (0, 12, 10), fov=21, size=step_size,
                     points={"up": (parts.OPTO_SLIDE - 12, PCB_Y, 20 + PCB_W), "down": (parts.OPTO_SLIDE - 12, PCB_Y, PCB_W), "home": (-12, PCB_Y, PCB_W),
                             "stop": (-4.5, PCB_Y - 8, 3), "slot": (0, OPTO_TIP_Y + 1, 12), "pins": (-25, PCB_Y - 6, 7), "ridge": (-22, PCB_Y, 0.5)}))
    done += opto
    out.append(scene("s6", P(done + ["filament"]), (-10, 7, 400), (-10, 7, 0), up=(0, 1, 0), ortho=92, size=(1800, 1400), points={
        "adjust": (parts.ADJ_X, parts.OY0 - 9, ADJ_Z), "roller": (SW_X0 + 16.5, -3.3, 7), "plunger": (SW_X0 + 13, SW_TOP_Y + 0.4, 5), "sled": (parts.SLED_X2 - 2, -14, 3),
        "wheel": (10, RF + 8, DISC_Z[1]), "idler": (0, IDLER[1], 6), "opto": (0, PCB_Y - 5, 13), "fil": (-66, 0, zf), "spring": (27, SPRING_Y, 5),
        "cable": (parts.OX0, 20, 8), "pivot": (PIVOT[0], PIVOT[1], 9), "fence": (parts.WINDOW_X[0] - 2.5, 1.0, 11)}))
    out.append(scene("s7", P(done + ["filament", "ptfe_in", "ptfe_out"]) + lifted(["lid"], 34) + lifted(lid_screws, 58), (-180, -246, 262), (-8, 4, 34), fov=22,
                     size=(1600, 1350), points={"lid": (-30, parts.OY0, 34 + INNER_H + 1), "screw": (POSTS[2][0], POSTS[2][1], 58 + INNER_H + 5),
                                                "tube_in": (-70, 0, zf + 2), "tube_out": (52, 0, zf + 2), "cable": (parts.OX0, 20, 8), "post": (POSTS[2][0], POSTS[2][1], INNER_H)}))
    out.append(scene("lid_in", [part("lid")], (-110, -160, -170), (-10, 7, 12), fov=22, ground=None, size=(1500, 1050), points={
        "clamp": (parts.OX0 + 5, 0, zf + 1), "pcb": (10, PCB_Y, PCB_W), "sw": (SW_X0 + 10, -10, 8), "spring": (27, SPRING_Y, 7), "opto": (parts.OPTO_STOP, PCB_Y - 8, 10)}))
    return out


if __name__ == "__main__":
    work = sys.argv[1]
    names = export_all(work)
    json.dump(scenes(names, debug="--debug" in sys.argv), open(os.path.join(work, "scenes.json"), "w"), indent=1)
    print("scenes written to", work)
