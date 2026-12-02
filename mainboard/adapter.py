"""Adapter frame: BIGTREETECH SKR 3 EZ on the mounting points of the MKS Gen V1.4.

The printer's MKS Gen V1.4 sits on four standoffs, 135 x 76 mm apart.  The SKR 3 EZ has its
holes elsewhere (boards.py), so it cannot go on them.  This frame is screwed to the four
standoffs in place of the old board, with the screws that held it, and carries four posts
for the SKR 3 EZ.

Layout (coordinates of the MKS Gen V1.4 outline, boards.py):
  - the frame is the outline of the old board, 143 x 84 mm, with rails 8 mm wide on the lines of
    its holes; nothing but the tab below reaches outside that outline (and one post, by 0.3 mm);
  - the SKR 3 EZ lies centred along the long side, with its lower row of holes (USB, SD card side)
    on one rail.  Its 76.30 mm hole distance is 0.30 mm more than the 76.00 mm of the old board, so
    the third hole lands on the other rail; the fourth hole is on a tab that reaches 15 mm outside the frame;
  - the SKR 3 EZ is 98 mm wide against 84 mm, so on the motor-connector side it reaches 14 mm
    past the outline of the old board.  The frame fits the standoffs both ways round: turn it by
    180 degrees to put that side where there is room;
  - the four screws to the standoffs stay outside the SKR 3 EZ, 12.6 mm from its edges, so the
    board can be fixed to the frame on the bench and the two put into the printer together.

Screws: the corners are stepped down to CORNER_T, 0.4 mm more than the old board was thick, so the
old screws hold as before.  The SKR 3 EZ goes on M3 heat-set inserts in the posts (the same as in the
head: 4.0 mm hole, right through) with M3 x 6 or M3 x 8 screws.  Without inserts: set INSERT_D = 2.6
and drive M3 x 8 screws straight into the plastic.

Printing: flat, posts up, no supports.  PETG or ABS: the frame sits next to the stepper drivers.

Run:  python3 adapter.py
"""
import os

import cadquery as cq

import boards as B

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
NAME = "skr3ez_to_mksgen14_adapter"

T = 3.0                                    # frame thickness
RAIL = 8.0                                 # rail width: 4 mm either side of the hole lines, flush with the old outline
CORNER, CORNER_T = 9.0, 2.0                # the corners, CORNER square, are stepped down to CORNER_T under the screw heads
MKS_SCREW_D = 3.2                          # close-fit holes for the M3 screws of the standoffs: 0.1 mm of play all round
POST_D, POST_H = 8.0, 6.0                  # posts under the SKR 3 EZ: its pins end 2.9 mm above the frame
INSERT_D = 4.0                             # holes in the posts for the SKR 3 EZ: for M3 heat-set inserts, right through
INNER_R = 3.0                              # inside corners of the frame

# where the lower left corner of the SKR 3 EZ is: centred along X, lower hole row on the lower rail
SKR_AT = (B.MKS_SIZE[0] / 2 - (B.SKR_HOLES[0][0] + B.SKR_HOLES[1][0]) / 2, B.MKS_HOLES[0][1] - B.SKR_HOLES[0][1])
POSTS = tuple((SKR_AT[0] + x, SKR_AT[1] + y) for x, y in B.SKR_HOLES)
BOARD_Z = T + POST_H                       # underside of the SKR 3 EZ


def box(x0, x1, y0, y1, z0, z1):
    return cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))


def zcyl(d, z0, z1, x, y):
    return cq.Workplane("XY").circle(d / 2).extrude(z1 - z0).translate((x, y, z0))


def build():
    w, h = B.MKS_SIZE
    frame = box(0, w, 0, h, 0, T).edges("|Z").fillet(RAIL / 2)
    frame = frame.cut(box(RAIL, w - RAIL, RAIL, h - RAIL, -1, T + 1).edges("|Z").fillet(INNER_R))
    # tab for the fourth hole of the SKR 3 EZ, outside the frame
    tx, ty = POSTS[3]
    tab = box(tx - RAIL / 2, tx + RAIL / 2, h - RAIL / 2, ty, 0, T).union(zcyl(RAIL, 0, T, tx, ty))
    frame = frame.union(tab, clean=True)
    for x, y in POSTS:
        assert y - RAIL / 2 > -0.5 and RAIL / 2 - 0.5 < x < w - RAIL / 2 + 0.5, "a post is off the frame"
        frame = frame.union(zcyl(POST_D, 0, BOARD_Z, x, y), clean=True)      # from the bed up: the third post is 0.3 mm over the edge
    for x, y in B.MKS_HOLES:               # step under the head of each standoff screw, and its hole
        cx, cy = (0 if x < w / 2 else w - CORNER), (0 if y < h / 2 else h - CORNER)
        frame = frame.cut(box(cx - 1 if cx == 0 else cx, cx + CORNER + (0 if cx == 0 else 1),
                              cy - 1 if cy == 0 else cy, cy + CORNER + (0 if cy == 0 else 1), CORNER_T, T + 1))
        frame = frame.cut(zcyl(MKS_SCREW_D, -1, T + 1, x, y))
    for x, y in POSTS:
        hole = zcyl(INSERT_D, -1, BOARD_Z + 1, x, y)
        lead = cq.Workplane("XY").circle(INSERT_D / 2 + 0.5).workplane(offset=-0.5).circle(INSERT_D / 2).loft().translate((x, y, BOARD_Z))
        frame = frame.cut(hole).cut(lead)
    return frame


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    a = build()
    cq.exporters.export(a, os.path.join(OUT, NAME + ".step"))
    cq.exporters.export(a, os.path.join(OUT, NAME + ".stl"), tolerance=0.02, angularTolerance=0.15)
    s = a.val()
    b = s.BoundingBox()
    assert s.isValid() and len(s.Solids()) == 1
    print(f"adapter: solids={len(s.Solids())} volume={s.Volume() / 1000:.2f} cm3 "
          f"{b.xlen:.1f} x {b.ylen:.1f} x {b.zlen:.1f} mm  x[{b.xmin:.1f},{b.xmax:.1f}] y[{b.ymin:.1f},{b.ymax:.1f}]")
    print(f"SKR 3 EZ corner at ({SKR_AT[0]:.2f}, {SKR_AT[1]:.2f}): board x[{SKR_AT[0]:.1f},{SKR_AT[0] + B.SKR_SIZE[0]:.1f}] "
          f"y[{SKR_AT[1]:.1f},{SKR_AT[1] + B.SKR_SIZE[1]:.1f}], underside {BOARD_Z:.1f} mm above the standoffs")
    print("posts (x, y):", ", ".join(f"({x:.2f}, {y:.2f})" for x, y in POSTS))
