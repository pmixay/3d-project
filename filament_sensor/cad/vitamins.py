"""Simplified models of the bought parts, in assembly coordinates.  For fit checks and pictures only."""
import math

import cadquery as cq

from params import *          # noqa: F401,F403
from parts import ADJ_X, OX1, OY0, SOCK_OUT, box, union, xcyl, ycyl, zcyl


def bearing(x, y):
    z0 = ZF - BRG_W / 2
    return zcyl(BRG_OD, z0, z0 + BRG_W, x, y).cut(zcyl(BRG_ID, z0 - 1, z0 + BRG_W + 1, x, y))


def screw_z(x, y, z_head, length, head_d=5.5, head_h=3.0):
    """M3 cap screw pointing down; z_head is the underside of the head."""
    return union([zcyl(head_d, z_head, z_head + head_h, x, y), zcyl(3.0, z_head - length, z_head, x, y)]).cut(
        zcyl(2.6, z_head + head_h - 1.6, z_head + head_h + 1, x, y))


def washer(x, y, z):
    return zcyl(7.0, z, z + 0.5, x, y).cut(zcyl(3.2, z - 1, z + 1, x, y))


def adj_screw(tip_y, length=16.0):
    return union([ycyl(3.0, tip_y - length, tip_y, ADJ_X, ADJ_Z), ycyl(5.5, tip_y - length - 3.0, tip_y - length, ADJ_X, ADJ_Z)])


def switch(top_y=SW_TOP_Y):
    """KW11-3Z-5 type microswitch with a roller lever, lying flat, lever towards the filament."""
    x0, x1 = SW_X0, SW_X0 + SW_L
    z0 = SLED_FLOOR
    body = box(x0, x1, top_y - SW_H, top_y, z0, z0 + SW_T)
    for dx in (5.15, 5.15 + 9.5):
        body = body.cut(zcyl(2.4, z0 - 1, z0 + SW_T + 1, x0 + dx, top_y - SW_H + 2.9))
    zc = z0 + SW_T / 2
    terminals = union([box(x0 + dx - 1.6, x0 + dx + 1.6, top_y - SW_H - 4.0, top_y - SW_H, zc - 0.25, zc + 0.25) for dx in (1.6, 10.4, 17.7)])
    # lever from the hinge at the -X end to the roller, which rests on the filament
    roller = (x0 + 16.5, -FIL_D / 2 - 2.4)
    hinge = (x0 + 1.5, top_y + 0.6)
    ang = math.degrees(math.atan2(roller[1] - 1.2 - hinge[1], roller[0] - hinge[0]))
    length = math.hypot(roller[0] - hinge[0], roller[1] - 1.2 - hinge[1]) + 1.0
    lever = box(0, length, -0.2, 0.2, zc - 1.8, zc + 1.8).rotate((0, 0, 0), (0, 0, 1), ang).translate((hinge[0], hinge[1], 0))
    wheel = zcyl(4.8, zc - 1.6, zc + 1.6, *roller)
    plunger = box(x0 + 12.2, x0 + 13.8, top_y, top_y + 0.7, zc - 1.0, zc + 1.0)
    return {"switch_body": body, "switch_metal": union([terminals, lever, wheel]), "switch_plunger": plunger}


def opto_module():
    """FC-33 / FC-03 slot sensor board standing on its long edge, the slot over the teeth of the wheel."""
    sgn = -1                                  # the board points to -X
    xa, xb = sorted((sgn * (PCB_L - OPTO_T / 2 - 0.6), -sgn * (OPTO_T / 2 + 0.6)))
    pcb = box(xa, xb, PCB_Y, PCB_Y + PCB_T, PCB_Z0, PCB_Z0 + PCB_W)
    zc = PCB_Z0 + PCB_W / 2
    post = (OPTO_L - OPTO_SLOT) / 2
    base_t = OPTO_H - OPTO_SLOT_DEPTH
    opto = union([
        box(-OPTO_T / 2, OPTO_T / 2, PCB_Y - base_t, PCB_Y, zc - OPTO_L / 2, zc + OPTO_L / 2),
        box(-OPTO_T / 2, OPTO_T / 2, OPTO_TIP_Y, PCB_Y, zc - OPTO_L / 2, zc - OPTO_SLOT / 2),
        box(-OPTO_T / 2, OPTO_T / 2, OPTO_TIP_Y, PCB_Y, zc + OPTO_SLOT / 2, zc + OPTO_L / 2),
    ])
    hx = sgn * (PCB_L - OPTO_T / 2 - 0.6 - 2.5)
    header = box(hx - 1.25, hx + 1.25, PCB_Y - 2.5, PCB_Y, zc - 3.81, zc + 3.81)
    pins = union([box(hx - 0.32, hx + 0.32, PCB_Y - 8.5, PCB_Y + PCB_T + 1.5, zc + dz - 0.32, zc + dz + 0.32) for dz in (-2.54, 0, 2.54)])
    chip = box(sgn * 9.0 - 2.5, sgn * 9.0 + 2.5, PCB_Y - 1.5, PCB_Y, zc - 2.0, zc + 2.0)
    return {"opto_pcb": pcb, "opto_black": union([opto, header, chip]), "opto_pins": pins}


def spring(length=None):
    x0, x1 = TAB_X[1], X1
    n = 9
    rings = []
    for k in range(n):
        x = x0 + 0.4 + (x1 - x0 - 0.8) * k / (n - 1)
        rings.append(cq.Workplane("XY").newObject([cq.Solid.makeTorus(2.0, 0.25, cq.Vector(x, SPRING_Y, 2.8), cq.Vector(1, 0, 0))]))
    return union(rings)


def filament(x0=-80.0, x1=62.0):
    return xcyl(FIL_D, x0, x1, 0, ZF)


def ptfe(x0=SOCK_OUT, x1=OX1 + 30.0):
    return xcyl(PTFE_D, x0, x1, 0, ZF).cut(xcyl(2.0, x0 - 1, x1 + 1, 0, ZF))


def all_vitamins(with_lid_screws=True, tube_in=False):
    v = {
        "bearing_wheel": bearing(*WHEEL),
        "bearing_idler": bearing(*IDLER),
        "screw_axle": screw_z(*WHEEL, ZF + BRG_W / 2, 8.0),
        "screw_pivot": screw_z(*PIVOT, PIVOT_BOSS_H + 0.5, 8.0),
        "washer_pivot": washer(*PIVOT, PIVOT_BOSS_H),
        "screw_adjust": adj_screw(SW_TOP_Y - SW_H - 1.4),
        "spring": spring(),
        "filament": filament(),
        "ptfe_out": ptfe(),
    }
    if tube_in:
        v["ptfe_in"] = ptfe(X0 - WALL - 30.0, X0 - WALL + SOCKET_L)
    v.update(switch())
    v.update(opto_module())
    if with_lid_screws:
        for i, (x, y) in enumerate(POSTS):
            v[f"screw_lid{i}"] = screw_z(x, y, INNER_H + LID_T, 8.0)
    return v
