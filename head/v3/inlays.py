"""The white pieces of the cover: the printer name and the hammer-and-anvil icon.

The front wall of the cover (cover.py) has a pocket for every letter and for the two parts of the
icon (marks.py).  This script makes the pieces that go into them, to be printed in white:
  out/inlay_text.stl, .step   the six letters of the name;
  out/inlay_icon.stl, .step   the anvil and the hammer.
Each piece is the outline of its pocket moved CLEAR inwards and is as thick as the pocket is deep,
so it sits flush.  Press them in; a drop of glue holds them.

Printing: the files lie as they print, the visible face on the bed (so the name reads mirrored
in the slicer), the pieces in the places they have on the cover.  0.2 mm layers, 4 layers.

Run:  python3 inlays.py
"""
import os

import cadquery as cq

import cover
import marks

OUT = cover.OUT
CLEAR = 0.1                                # between a piece and the wall of its pocket, all round
THICKNESS = cover.MARK_DEPTH


def pieces(faces):
    """The pieces for the given outlines, in the plane of marks.py: visible face at z = THICKNESS."""
    return [marks.plate(marks.shrunk(f, CLEAR), THICKNESS) for f in faces]


def in_place(parts):
    """The pieces in their pockets on the cover, for the head model and the fit check."""
    return [cover.on_front(p.translate((0, 0, -THICKNESS))) for p in parts]


def on_bed(parts):
    """The pieces as they print: turned over, visible face on z = 0, the lot centred on the origin."""
    turned = [p.rotate((0, 0, 0), (0, 1, 0), 180).translate((0, 0, THICKNESS)) for p in parts]
    b = cq.Compound.makeCompound(turned).BoundingBox()
    return [p.translate((-(b.xmin + b.xmax) / 2, -(b.ymin + b.ymax) / 2, 0)) for p in turned]


def text():
    return pieces(marks.text_faces())


def icon():
    return pieces(marks.icon_faces())


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for name, parts in (("inlay_text", text()), ("inlay_icon", icon())):
        flat = on_bed(parts)
        assert all(p.isValid() and p.Volume() > 0 for p in flat)
        body = cq.Workplane("XY").add(cq.Compound.makeCompound(flat))
        cq.exporters.export(body, os.path.join(OUT, name + ".step"))
        cq.exporters.export(body, os.path.join(OUT, name + ".stl"), tolerance=0.01, angularTolerance=0.1)
        b = body.val().BoundingBox()
        print(f"{name}: {len(flat)} pieces, {b.xlen:.1f} x {b.ylen:.1f} x {b.zlen:.1f} mm, "
              f"volume {sum(p.Volume() for p in flat) / 1000:.2f} cm3, smallest piece {min(p.Volume() for p in flat):.0f} mm3")
