"""Back panel of the head cover.

The cover (cover.py) slides on from the front, so its back cannot be part of it.  This panel
closes the back above the rail: the space behind the NEMA14, between the +Z wall of the cover,
its top and the side wall of the frame.  It is a plate set PLATE_T deep into the back edge of
the cover, flush with it, 1.5 mm behind the end of the frame's side wall.

Fixing: two M3 x 8 screws of the cover's kind into M3 heat-set inserts in two bosses on the inside
of the plate (cover_points.py): one through the +Z wall of the cover, one through its top.  The
bosses stand free in the space behind the motor.

Left open: a notch on the board side, for the wires that run from inside the cover to the board
round the end of the frame's wall.  Below the panel the rail and the belts stay open, as in the cover.

Printing: outer face on the bed, bosses up, no supports.  print_check.py verifies this on the STL.

Run:  python3 back_panel.py
"""
import os

import cadquery as cq

import board as B
import cover
import cover_points as CP

OUT = cover.OUT
PLATE_T = 2.0
FIT = 0.2                                  # between the plate and the walls of the cover
X0, X1 = cover.X_BACK - PLATE_T, cover.X_BACK                        # 27 .. 29: the frame's side wall ends at 25.5
Y0, Y1 = cover.Y_RAIL, cover.Y_TOP - cover.WALL - FIT                # from the lower edge of the cover's side wall to its top
Z0, Z1 = B.WALL_OUT_Z, cover.Z1 - cover.WALL - FIT                   # from the outer face of the frame's wall to the +Z wall
BOSS_W, BOSS_LEN, BOSS_DEPTH = 8.0, 9.0, 9.0                         # across the screw, along X, along the screw
SIDE_FACE_Z = cover.Z1 - cover.WALL - cover.SIDE_PAD[1] - FIT          # 28.5: face of the side boss, 0.2 mm from the cover's pad
TOP_FACE_Y = Y1                                                      # 63.0: face of the top boss, 0.2 mm under the cover's top
NOTCH_Y, NOTCH_Z, NOTCH_R = (27.0, 43.0), -13.0, 3.0                 # wire notch: from the board-side edge in to NOTCH_Z
EDGE = 0.5                                                           # chamfer round the outer face

box, ycyl, zcyl = CP.box, CP.ycyl, CP.zcyl


def build():
    notch = box(X0 - 1, X1 + 1, NOTCH_Y[0], NOTCH_Y[1], Z0 - NOTCH_R - 1, NOTCH_Z).edges("|X").fillet(NOTCH_R)
    plate = box(X0, X1, Y0, Y1, Z0, Z1).cut(notch)
    plate = plate.faces(">X").edges().chamfer(EDGE)
    sx, sy = CP.PANEL_SIDE_XY
    tx, tz = CP.PANEL_TOP_XZ
    assert abs(sx - (X0 - BOSS_LEN + 4.0)) < 1e-6 and abs(tx - sx) < 1e-6, "the screws are 4 mm from the free end of the bosses"
    side = box(X0 - BOSS_LEN, X0 + 0.1, sy - BOSS_W / 2, sy + BOSS_W / 2, SIDE_FACE_Z - BOSS_DEPTH, SIDE_FACE_Z)
    top = box(X0 - BOSS_LEN, X0 + 0.1, TOP_FACE_Y - BOSS_DEPTH, TOP_FACE_Y, tz - BOSS_W / 2, tz + BOSS_W / 2)
    panel = plate.union(side, clean=True).union(top, clean=True)
    panel = panel.cut(zcyl(CP.INSERT_D, SIDE_FACE_Z - CP.PANEL_INSERT_DEPTH, SIDE_FACE_Z + 1, sx, sy))
    panel = panel.cut(ycyl(CP.INSERT_D, TOP_FACE_Y - CP.PANEL_INSERT_DEPTH, TOP_FACE_Y + 1, tx, tz))
    return panel


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    p = build()
    cq.exporters.export(p, os.path.join(OUT, "back_panel.step"))
    cq.exporters.export(p, os.path.join(OUT, "back_panel.stl"), tolerance=0.02, angularTolerance=0.15)
    s = p.val()
    b = s.BoundingBox()
    assert s.isValid() and len(s.Solids()) == 1
    print(f"back panel: solids={len(s.Solids())} volume={s.Volume() / 1000:.2f} cm3 "
          f"x[{b.xmin:.1f},{b.xmax:.1f}] y[{b.ymin:.1f},{b.ymax:.1f}] z[{b.zmin:.1f},{b.zmax:.1f}]")
