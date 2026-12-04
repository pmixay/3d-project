"""Build the printed parts: STEP in assembly position, STL lying on the bed in print orientation.

Run:  python3 build.py            (writes ../out/)
"""
import os

import cadquery as cq

import parts
from params import DISC_Z, FLOOR, INNER_H, LID_T, MM_PER_EDGE, RF, ARM_Z, WHEEL

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "out")


def on_bed(name, shape):
    """The part as it lies on the print bed (z = 0), without supports."""
    if name == "base":
        return shape.translate((0, 0, FLOOR))
    if name == "lid":                         # outer face down
        return shape.rotate((0, 0, 0), (1, 0, 0), 180).translate((0, 0, INNER_H + LID_T))
    if name == "wheel":                       # toothed disc down
        return shape.translate((-WHEEL[0], -WHEEL[1], 0)).rotate((0, 0, 0), (1, 0, 0), 180).translate((0, 0, DISC_Z[1]))
    if name == "arm":
        return shape.translate((0, 0, -ARM_Z[0]))
    return shape


def main():
    os.makedirs(OUT, exist_ok=True)
    print(f"filament axis on the wheel: r = {RF:.3f} mm, {MM_PER_EDGE:.3f} mm of filament per signal change")
    for name, fn in parts.PRINTED.items():
        s = fn()
        v = s.val()
        assert v.isValid(), name
        assert len(v.Solids()) == 1, (name, len(v.Solids()))
        p = on_bed(name, s)
        b = p.val().BoundingBox()
        assert abs(b.zmin) < 1e-6, (name, b.zmin)
        cq.exporters.export(s, os.path.join(OUT, f"{name}.step"))
        cq.exporters.export(p, os.path.join(OUT, f"{name}.stl"), tolerance=0.02, angularTolerance=0.15)
        print(f"{name:8s} volume {v.Volume() / 1000:6.2f} cm3   on the bed {b.xlen:5.1f} x {b.ylen:5.1f} mm, height {b.zlen:4.1f} mm")


if __name__ == "__main__":
    main()
