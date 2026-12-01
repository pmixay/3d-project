"""What is inlaid in white on the front of the cover: the printer name and the hammer-and-anvil icon.

Everything here is flat, in the plane of the front wall: u runs to the right as seen from the front
(head +Z), v runs up (head +Y); (0, 0) is the middle of the wall at head y = 0.  cover.py cuts the
outlines into the wall as pockets, inlays.py makes the white pieces that go into them.
"""
import math
import os

import cadquery as cq
from OCP.BRepBuilderAPI import BRepBuilderAPI_NurbsConvert

HERE = os.path.dirname(os.path.abspath(__file__))
FONT = os.path.join(HERE, "..", "..", "submission", "tools", "fonts", "Benzin-Semibold.ttf")

TEXT, TEXT_W, TEXT_V = "HEFEST", 52.0, 54.8        # the word, its width, the height of its middle
ICON_H, ICON_V = 31.0, 31.2                         # height of the icon, the height of its middle
ROUND = 0.7                                         # corner radius of the icon, in drawing units

# the icon is drawn in its own units and scaled to ICON_H
ANVIL = [(-19.5, 14.6), (-7.0, 15.0), (14.0, 15.0), (14.0, 11.4), (9.0, 10.0), (5.5, 7.8), (5.5, 5.4), (12.0, 3.2), (12.0, 0.0),
         (6.5, 0.0), (4.5, 2.0), (-4.0, 2.0), (-6.0, 0.0), (-11.5, 0.0), (-11.5, 3.2), (-5.0, 5.4), (-5.0, 7.8), (-8.0, 9.8), (-19.5, 12.4)]
HAMMER_C, HAMMER_TILT = (-5.0, 27.5), -28.0         # middle of the hammer head; the handle points down to the right
HAMMER_HEAD = [(-3.75, -6.75), (3.75, -6.75), (3.75, 6.75), (-3.75, 6.75)]       # along the handle, across it
HAMMER_HANDLE = [(-5.8, -1.6), (19.0, -1.6), (19.0, 1.6), (-5.8, 1.6)]


def _outline_face(pts):
    return cq.Face.makeFromWires(cq.Wire.makePolygon([cq.Vector(x, y, 0) for x, y in pts], close=True))


def _rounded(face, r):
    """Round every corner of a flat face: convex ones, then concave ones."""
    wp = cq.Workplane("XY").add(face.outerWire()).toPending()
    wire = wp.offset2D(-r).offset2D(2 * r).offset2D(-r).val()
    return cq.Face.makeFromWires(wire)


def _turned(pts, centre, deg):
    a = math.radians(deg)
    return [(centre[0] + x * math.cos(a) - y * math.sin(a), centre[1] + x * math.sin(a) + y * math.cos(a)) for x, y in pts]


def icon_faces():
    """The icon as two flat faces, anvil and hammer, in place on the front wall."""
    head = cq.Workplane("XY").polyline(_turned(HAMMER_HEAD, HAMMER_C, HAMMER_TILT)).close().extrude(1)
    handle = cq.Workplane("XY").polyline(_turned(HAMMER_HANDLE, HAMMER_C, HAMMER_TILT)).close().extrude(1)
    hammer = head.union(handle, clean=True).faces("<Z").val()
    faces = [_rounded(_outline_face(ANVIL), ROUND), _rounded(hammer, ROUND)]
    b = cq.Compound.makeCompound(faces).BoundingBox()
    k = ICON_H / (b.ymax - b.ymin)
    to_place = cq.Vector(-(b.xmin + b.xmax) / 2 * k, ICON_V - (b.ymin + b.ymax) / 2 * k, 0)
    return [f.scale(k).translate(to_place) for f in faces]


def text_faces():
    """The letters of the printer name as flat faces, in place on the front wall."""
    size = 8.0
    for _ in range(2):                    # scale the font so the word is TEXT_W wide
        t = cq.Workplane("XY").text(TEXT, size, 1.0, fontPath=FONT, halign="center", valign="center", combine=False)
        b = t.val().BoundingBox()
        size *= TEXT_W / (b.xmax - b.xmin)
    dv = TEXT_V - (b.ymin + b.ymax) / 2
    faces = []
    for glyph in t.val().Solids():
        # each letter is rebuilt from its outline alone: the font's "T" carries a stray contour that breaks the solid
        # (fine for this word, none of its letters has a hole)
        bottom = min((f for f in glyph.Faces() if abs(f.normalAt().z) > 0.99), key=lambda f: f.Center().z)
        faces.append(cq.Face.makeFromWires(bottom.outerWire()).translate((0, dv, -bottom.Center().z)))
    return sorted(faces, key=lambda f: f.Center().x)


def shrunk(face, by):
    """The face with its outline moved inwards by `by`: the piece that goes into a pocket of this outline."""
    wires = cq.Workplane("XY").add(face.outerWire()).toPending().offset2D(-by).vals()
    inner = cq.Face.makeFromWires(max(wires, key=lambda w: cq.Face.makeFromWires(w).Area()))
    # the offset leaves "offset curves", which stop being valid once the piece is turned: make them plain splines
    return cq.Shape.cast(BRepBuilderAPI_NurbsConvert(inner.wrapped).Shape())


def plate(face, thickness):
    """A flat face made into a plate lying on z = 0."""
    return cq.Solid.extrudeLinear(face, cq.Vector(0, 0, thickness))


if __name__ == "__main__":
    for name, faces in (("text", text_faces()), ("icon", icon_faces())):
        b = cq.Compound.makeCompound(faces).BoundingBox()
        print(f"{name}: {len(faces)} pieces, u[{b.xmin:.1f},{b.xmax:.1f}] v[{b.ymin:.1f},{b.ymax:.1f}], "
              f"area {sum(f.Area() for f in faces):.0f} mm2")
