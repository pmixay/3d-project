"""Printed parts of the Hefest filament sensor v2, in assembly coordinates (see params.py).

  base()     box with the filament channel, the seats of the wheel, arm, switch sled and sensor board
  lid()      flat lid; it also clamps the PTFE tubes and holds the board and the switch down
  wheel()    encoder wheel: V-groove hub on a 623 bearing and a 16-tooth disc for the optical sensor
  arm()      idler arm: presses the filament into the groove of the wheel with a second 623 bearing
  sled()     tray of the runout microswitch, moved by the adjusting screw
  bushing()  optional: centres the PTFE tube in the 10 mm filament hole of the head cover

Run build.py to export them.
"""
import math

import cadquery as cq

from params import *          # noqa: F401,F403  (plain dimensions)

OX0, OX1, OY0, OY1 = X0 - WALL, X1 + WALL, Y0 - WALL, Y1 + WALL          # outside of the box
SOCK_IN = OX0 + SOCKET_L                  # inner end of the inlet tube socket
SOCK_OUT = OX1 - SOCKET_L
SLED_X0 = SW_X0 - SLED_PLAY - SLED_WALL
SLED_X1 = SW_X0 + SW_L + SLED_PLAY + SLED_WALL
SLED_X2 = SLED_X1 + SLED_LUG              # end of the lug
ADJ_X = (SLED_X1 + SLED_X2) / 2           # adjusting screw
WINDOW_X = (-42.5, -21.0)                 # the channel is open to the switch lever here
GUIDE_Y = (-2.6, 3.4)                     # inlet guide block; its +Y wall backs the filament against the lever
OUT_Y = (-2.6, 2.6)
OPTO_STOP = OPTO_T / 2 + 0.45             # the ribs that locate the slot sensor along X
OPTO_SLIDE = 17.0                         # the sensor board is put in this far to the +X side and slid into place
GUIDE_H = 6.4                             # the guides pass under the toothed disc
NIP_X = 6.0                               # the guides end this far from the pinch point
EAR = ((2.0, 18.0), (-18.0, -2.0))        # X range of the front and of the rear mounting ear
EAR_REACH, EAR_SLOT = 10.0, (8.0, 4.5)


def W(shape):
    return cq.Workplane("XY").newObject([shape])


def box(x0, x1, y0, y1, z0, z1):
    return cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))


def zcyl(d, z0, z1, x=0.0, y=0.0):
    return W(cq.Solid.makeCylinder(d / 2, z1 - z0, cq.Vector(x, y, z0), cq.Vector(0, 0, 1)))


def xcyl(d, x0, x1, y=0.0, z=0.0):
    return W(cq.Solid.makeCylinder(d / 2, x1 - x0, cq.Vector(x0, y, z), cq.Vector(1, 0, 0)))


def ycyl(d, y0, y1, x=0.0, z=0.0):
    return W(cq.Solid.makeCylinder(d / 2, y1 - y0, cq.Vector(x, y0, z), cq.Vector(0, 1, 0)))


def xcone(d0, d1, x0, x1, y=0.0, z=0.0):
    return W(cq.Solid.makeCone(d0 / 2, d1 / 2, x1 - x0, cq.Vector(x0, y, z), cq.Vector(1, 0, 0)))


def zcone(d0, d1, z0, z1, x=0.0, y=0.0):
    return W(cq.Solid.makeCone(d0 / 2, d1 / 2, z1 - z0, cq.Vector(x, y, z0), cq.Vector(0, 0, 1)))


def rrect(x0, x1, y0, y1, z0, z1, r):
    s = cq.Workplane("XY").rect(x1 - x0, y1 - y0).extrude(z1 - z0)
    if r > 0:
        s = s.edges("|Z").fillet(r)
    return s.translate(((x0 + x1) / 2, (y0 + y1) / 2, z0))


def union(shapes):
    out = shapes[0]
    for s in shapes[1:]:
        out = out.union(s)
    return out


# --- base -----------------------------------------------------------------------------------------
def guides():
    """Filament channel: inlet guide with the window for the switch lever, funnel into the pinch, outlet guide."""
    g = union([
        box(SOCK_IN, -NIP_X, *GUIDE_Y, 0, GUIDE_H),
        box(OX0, SOCK_IN, -SOCKET_W / 2, SOCKET_W / 2, 0, ZF),               # lower half of the inlet tube clamp
        box(NIP_X, SOCK_OUT, *OUT_Y, 0, GUIDE_H),
        box(SOCK_OUT, OX1, -SOCKET_W / 2, SOCKET_W / 2, 0, ZF),              # lower half of the outlet tube clamp
    ])
    cuts = [
        xcyl(PTFE_D, OX0 - 1, SOCK_IN, 0, ZF),
        xcone(PTFE_D, BORE_D, SOCK_IN - 0.01, SOCK_IN + 1.8, 0, ZF),
        xcyl(BORE_D, SOCK_IN, -NIP_X + 1, 0, ZF),
        box(*WINDOW_X, GUIDE_Y[0] - 1, -0.4, 0, GUIDE_H + 1),                # window for the lever of the switch
        xcone(5.0, BORE_D, WINDOW_X[1] - 0.01, WINDOW_X[1] + 2.8, 0, ZF),    # catches the tip after the lever
        xcone(4.6, BORE_D, NIP_X - 0.01, NIP_X + 2.6, 0, ZF),                # catches the tip after the wheel
        xcyl(BORE_D, NIP_X - 1, SOCK_OUT, 0, ZF),
        xcone(BORE_D, PTFE_D, SOCK_OUT - 1.8, SOCK_OUT + 0.01, 0, ZF),
        xcyl(PTFE_D, SOCK_OUT, OX1 + 1, 0, ZF),
        zcyl(2 * (HUB_R + 0.7), -1, GUIDE_H + 1, *WHEEL),                    # room for the hub
        zcyl(BRG_OD + 1.6, -1, GUIDE_H + 1, 0, IDLER[1] + 0.7),              # room for the idler, closed ...
        zcyl(BRG_OD + 1.6, -1, GUIDE_H + 1, 0, IDLER[1] - 1.6),              # ... and open
    ]
    for c in cuts:
        g = g.cut(c)
    return g


def base():
    b = rrect(OX0, OX1, OY0, OY1, -FLOOR, INNER_H, CORNER_R).cut(rrect(X0, X1, Y0, Y1, 0, INNER_H + 1, CORNER_R - WALL))
    add = [guides()]
    # fence on the inlet guide: the wires of the switch cross the filament here, between the tube clamp of the lid
    # and this fence, and cannot fall onto the lever
    add.append(box(WINDOW_X[0] - 1.0, WINDOW_X[0], *GUIDE_Y, GUIDE_H - 0.1, 11.0))
    # wheel axle boss and arm pivot
    add.append(zcone(9.0, 5.0, 0, ZF - BRG_W / 2, *WHEEL))
    add.append(zcyl(PIVOT_BOSS_D, 0, PIVOT_BOSS_H, *PIVOT))
    add.append(zcone(PIVOT_BOSS_D + 3, PIVOT_BOSS_D, 0, 0.25, *PIVOT))       # the arm rides on this ring, clear of the floor
    # spring trough: front wall on one side, this rib on the other
    add.append(box(TAB_X[1] + 2.2, X1, SPRING_Y + SPRING_D / 2, SPRING_Y + SPRING_D / 2 + 1.2, 0, 6.0))
    # rails of the switch sled
    for x0 in (SLED_X0 - 2 * SLED_PLAY - 1.2, SLED_X2 + 2 * SLED_PLAY):
        add.append(box(x0, x0 + 1.2, Y0 + 0.5, -4.0, 0, 3.0))
    # boss of the adjusting screw, outside the front wall
    add.append(box(ADJ_X - 4, ADJ_X + 4, OY0 - 3.6, OY0 + 0.1, -FLOOR, 7.0))
    # sensor board: stands on the floor between two ridges.  It is put in OPTO_SLIDE to the +X side of its place,
    # where the teeth do not reach, and slid along the ridges until the slot sensor meets the stop rib.  The front
    # ridge therefore exists only on the -X side, and a rib of the lid closes the +X side afterwards.
    add.append(box(PCB_X[0], -5.5, PCB_Y - 1.2, PCB_Y, 0, 1.2))
    add.append(box(PCB_X[0], OPTO_SLIDE + 8.0, PCB_Y + PCB_T + 0.2, PCB_Y + PCB_T + 1.4, 0, 1.2))
    add.append(box(-OPTO_STOP - 1.2, -OPTO_STOP, OPTO_TIP_Y + 1.0, PCB_Y - 4.0, 0, 3.0))
    # posts for the lid screws
    for x, y in POSTS:
        add.append(zcyl(POST_D, 0, INNER_H, x, y))
    # mounting ears
    (fx0, fx1), (rx0, rx1) = EAR
    add.append(box(fx0, fx1, OY0 - EAR_REACH, OY0 + 0.1, -FLOOR, 0).edges("|Z").edges("<Y").fillet(3.0))
    add.append(box(rx0, rx1, OY1 - 0.1, OY1 + EAR_REACH, -FLOOR, 0).edges("|Z").edges(">Y").fillet(3.0))
    b = union([b] + add)

    cuts = [
        # the tube clamps: the walls are open above the tube axis, the lid fills the gap
        box(OX0 - 1, X0 + 0.01, -SOCKET_W / 2, SOCKET_W / 2, ZF, INNER_H + 1),
        box(X1 - 0.01, OX1 + 1, -SOCKET_W / 2, SOCKET_W / 2, ZF, INNER_H + 1),
        xcyl(PTFE_D, OX0 - 1, SOCK_IN, 0, ZF),
        xcyl(PTFE_D, SOCK_OUT, OX1 + 1, 0, ZF),
        # self-tapping holes
        zcyl(PILOT_D, -FLOOR - 1, ZF, *WHEEL),
        zcyl(PILOT_D, -FLOOR - 1, PIVOT_BOSS_H + 1, *PIVOT),
        ycyl(2.8, OY0 - 5, Y0 + 1, ADJ_X, ADJ_Z),
        # cable exit in the inlet end wall, with two slots for a cable tie
        box(OX0 - 1, X0 + 0.5, 16.0, 24.0, 1.5, INNER_H + 1),
        box(-50.0, -46.0, 15.4, 17.2, -FLOOR - 1, 1),
        box(-50.0, -46.0, 22.8, 24.6, -FLOOR - 1, 1),
    ]
    for x, y in POSTS:
        cuts.append(zcyl(PILOT_D, 3.0, INNER_H + 1, x, y))
    for (ex0, ex1), yc in zip(EAR, (OY0 - EAR_REACH / 2 - 0.5, OY1 + EAR_REACH / 2 + 0.5)):
        cuts.append(cq.Workplane("XY").slot2D(*EAR_SLOT).extrude(FLOOR + 2).translate(((ex0 + ex1) / 2, yc, -FLOOR - 1)))
    for c in cuts:
        b = b.cut(c)
    return b


# --- lid ------------------------------------------------------------------------------------------
def lid():
    top = INNER_H + LID_T
    l = rrect(OX0, OX1, OY0, OY1, INNER_H, top, CORNER_R)
    add = []
    # upper halves of the two tube clamps; they also close the gaps in the end walls
    for x0, x1 in ((OX0, SOCK_IN), (SOCK_OUT, OX1)):
        blk = box(x0, x1, -SOCKET_W / 2 + 0.1, SOCKET_W / 2 - 0.1, ZF + 0.3, INNER_H + 0.1)
        blk = blk.cut(xcyl(PTFE_D - 0.2, x0 - 1, x1 + 1, 0, ZF))
        for xr in (x0 + 3.0, x1 - 3.8):                                       # two ridges that bite into the tube
            blk = blk.union(box(xr, xr + 0.8, -1.0, 1.0, ZF + PTFE_D / 2 - 0.35, ZF + PTFE_D / 2))
        add.append(blk)
    # the top edge of the sensor board sits between two ribs
    add.append(box(PCB_X[0], -5.5, PCB_Y - 1.3, PCB_Y - 0.1, PCB_W - 1.0, INNER_H + 0.1))
    add.append(box(5.5, PCB_X[1], PCB_Y - 1.3, PCB_Y - 0.1, PCB_W - 1.0, INNER_H + 0.1))
    add.append(box(*PCB_X, PCB_Y + PCB_T + 0.3, PCB_Y + PCB_T + 1.5, PCB_W - 1.0, INNER_H + 0.1))
    add.append(box(*PCB_X, PCB_Y - 1.3, PCB_Y + PCB_T + 1.5, PCB_Z0 + PCB_W + 0.15, INNER_H + 0.1))
    # keeps the slot sensor against its stop rib; the teeth pass under this rib
    add.append(box(OPTO_STOP, OPTO_STOP + 1.2, OPTO_TIP_Y + 1.0, PCB_Y - 4.0, DISC_Z[1] + 1.3, INNER_H + 0.1))
    # holds the switch down in its tray, wherever the tray is set
    add.append(box(SW_X0 + 8.0, SW_X0 + 12.0, -17.0, -4.0, SLED_FLOOR + SW_T + 0.15, INNER_H + 0.1))
    # keeps the spring in its trough
    add.append(box(TAB_X[1] + 2.5, X1 - 1.0, SPRING_Y - 1.0, SPRING_Y + 1.0, 6.3, INNER_H + 0.1))
    l = union([l] + add)
    for x, y in POSTS:
        l = l.cut(zcyl(CLEAR_D, INNER_H - 1, top + 1, x, y))
    # arrow on top: the way the filament goes.  Narrow strokes 0.4 mm deep: the lid prints with this face on the bed
    strokes = [box(-14, 14, -1.2, 1.2, 0, 1)]
    for sgn in (-1, 1):
        strokes.append(box(-9, 0, -1.2, 1.2, 0, 1).rotate((0, 0, 0), (0, 0, 1), sgn * 35).translate((14, 0, 0)))
    arrow = union(strokes).translate((-9.0, -15.0, top - 0.4))
    return l.cut(arrow)


# --- wheel ----------------------------------------------------------------------------------------
def wheel():
    r_bore, r_head = BRG_OD / 2, BRG_OD / 2 - 0.8
    z0, z1 = HUB_Z[0], DISC_Z[1]
    z_seat = ZF + BRG_W / 2                                   # the wheel rests on the outer ring of the bearing
    half = V_DEPTH                                            # half width of the 90 degree groove at the hub surface
    prof = [(r_bore, z0), (HUB_R, z0), (HUB_R, ZF - half), (HUB_R - V_DEPTH, ZF), (HUB_R, ZF + half), (HUB_R, DISC_Z[0]),
            (TOOTH_R[0], DISC_Z[0]), (TOOTH_R[0], z1), (r_head, z1), (r_head, z_seat), (r_bore, z_seat)]
    w = cq.Workplane("XZ").polyline(prof).close().revolve(360, (0, 0, 0), (0, 1, 0))
    step = 2 * math.pi / TEETH
    teeth = []
    for k in range(TEETH):
        a0, a1 = k * step, k * step + step / 2
        ang = [a0 + (a1 - a0) * i / 4 for i in range(5)]
        pts = [((TOOTH_R[0] - 0.3) * math.cos(a), (TOOTH_R[0] - 0.3) * math.sin(a)) for a in ang]
        pts += [(TOOTH_R[1] * math.cos(a), TOOTH_R[1] * math.sin(a)) for a in reversed(ang)]
        teeth.append(cq.Workplane("XY").polyline(pts).close().extrude(DISC_Z[1] - DISC_Z[0]).translate((0, 0, DISC_Z[0])))
    w = union([w] + teeth)
    w = w.cut(zcone(BRG_OD + 0.8, BRG_OD, z0 - 0.01, z0 + 0.4))                # lead-in for the bearing
    return w.translate((WHEEL[0], WHEEL[1], 0))


# --- idler arm ------------------------------------------------------------------------------------
def arm():
    px, py = PIVOT
    ix, iy = IDLER
    length = math.hypot(ix - px, iy - py)
    ang = math.degrees(math.atan2(iy - py, ix - px))
    z0, z1 = ARM_Z
    beam = box(0, length, -2.5, 2.5, z0, z1).rotate((0, 0, 0), (0, 0, 1), ang).translate((px, py, 0))
    beam = beam.cut(zcyl(BRG_OD + 1.4, 1.6, z1 + 1, ix, iy))                   # the bearing sits here
    a = union([
        beam,
        zcyl(PIVOT_BOSS_D + 4.0, z0, z1, px, py),
        box(*TAB_X, *TAB_Y, z0, z1),
        zcyl(8.4, z0, 1.6, ix, iy),                                            # pad under the bearing
        zcyl(5.0, 1.6, ZF - BRG_W / 2, ix, iy),                                # only the inner ring rests on it
        zcyl(BRG_ID - 0.05, ZF - BRG_W / 2, ZF + BRG_W / 2 - 0.3, ix, iy),     # printed axle of the idler bearing
        zcone(BRG_ID - 0.05, BRG_ID - 0.6, ZF + BRG_W / 2 - 0.3, ZF + BRG_W / 2, ix, iy),
        xcone(3.0, 2.0, TAB_X[1] - 0.01, TAB_X[1] + 1.5, SPRING_Y, 2.8),       # keeps the end of the spring in place
    ])
    return a.cut(zcyl(PIVOT_BOSS_D + 0.3, z0 - 1, z1 + 1, px, py))


# --- switch sled ----------------------------------------------------------------------------------
def sled(top_y=SW_TOP_Y):
    y1 = top_y
    y0 = top_y - SW_H - 1.4
    return union([
        box(SLED_X0, SLED_X1, y0, y1, 0, SLED_FLOOR),
        box(SLED_X0, SLED_X0 + SLED_WALL, y0, y1, 0, 5.0),
        box(SLED_X1 - SLED_WALL, SLED_X1, y0, y1, 0, 5.0),
        box(SLED_X0, SLED_X1, y0, y0 + 1.4, 0, 2.6),                           # low, to clear the terminals
        box(SLED_X1, SLED_X2, y0, y0 + 6.0, 0, 6.0),                           # the adjusting screw pushes here
    ])


# --- bushing for the head cover (optional) --------------------------------------------------------
def bushing():
    """Sits in the 10 mm filament hole of the head cover (wall 1.6 mm) and holds the end of the PTFE tube."""
    b = union([zcyl(13.0, 0, 1.2), zcyl(9.8, 1.2, 3.2), zcone(9.8, 9.0, 3.2, 3.8)])
    b = b.cut(zcyl(PTFE_D, -1, 5)).cut(box(-0.4, 0.4, 0, 8, -1, 5))            # the slit lets it grip the tube
    return b


PRINTED = {"base": base, "lid": lid, "wheel": wheel, "arm": arm, "sled": sled, "bushing": bushing}
