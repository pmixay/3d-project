"""Can the parts be printed without supports?  Checks the STLs of ../out as they lie on the bed.

Lists every surface that faces down more steeply than LIMIT_DEG from the vertical and is not on the bed.
A surface is accepted when it is the top of a small horizontal hole or a short bridge (narrow side up to
BRIDGE mm), a lip that sticks out no more than LIP mm, or the ceiling of a mark engraved no deeper than
MARK mm into the face on the bed.  Anything else is a failure.

Run:  python3 print_check.py     (after build.py)
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "out")
LIMIT_DEG = 47.0                # 45 is the design angle; the margin covers the facets of the STL
BRIDGE, LIP, MARK = 6.0, 0.8, 0.6
PARTS = ("base", "lid", "wheel", "arm", "sled", "bushing")


def load(path):
    d = open(path, "rb").read()
    n = int.from_bytes(d[80:84], "little")
    rec = np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])
    return np.frombuffer(d, dtype=rec, count=n, offset=84)["v"].astype(float)


def check(name):
    tri = load(os.path.join(OUT, name + ".stl"))
    nrm = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    area = np.linalg.norm(nrm, axis=1) / 2
    nrm /= np.maximum(np.linalg.norm(nrm, axis=1), 1e-12)[:, None]
    down = nrm[:, 2] < -np.cos(np.radians(90 - LIMIT_DEG))
    on_bed = tri[:, :, 2].max(axis=1) < 0.05
    idx = np.flatnonzero(down & ~on_bed & (area > 1e-6))
    size = tri.reshape(-1, 3).max(0) - tri.reshape(-1, 3).min(0)
    print(f"{name}: {size[0]:.1f} x {size[1]:.1f} x {size[2]:.1f} mm, on the bed {area[down & on_bed].sum():.0f} mm2")
    # group the overhanging triangles into patches that share vertices
    parent = list(range(len(idx)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    seen = {}
    for k, t in enumerate(idx):
        for v in tri[t]:
            key = tuple(np.round(v, 3))
            if key in seen:
                parent[find(k)] = find(seen[key])
            else:
                seen[key] = k
    groups = {}
    for k, t in enumerate(idx):
        groups.setdefault(find(k), []).append(t)
    fails = 0
    for g in sorted(groups.values(), key=lambda g: -area[g].sum()):
        pts = tri[g].reshape(-1, 3)
        lo, hi = pts.min(0), pts.max(0)
        span = sorted(hi[:2] - lo[:2])
        a = area[g].sum()
        if a < 0.3:
            continue
        kind = "bridge / hole top" if span[0] <= BRIDGE else "NEEDS SUPPORT"
        if hi[2] <= MARK:
            kind = "engraved mark"
        if span[0] <= LIP:
            kind = "lip"
        fails += kind == "NEEDS SUPPORT"
        print(f"  {kind:17s} {a:6.1f} mm2, {span[1]:.1f} x {span[0]:.1f} mm, at z {lo[2]:.1f}-{hi[2]:.1f}, x {lo[0]:.1f}..{hi[0]:.1f}, y {lo[1]:.1f}..{hi[1]:.1f}")
    return fails


if __name__ == "__main__":
    total = sum(check(p) for p in PARTS)
    print("ALL PRINTABLE WITHOUT SUPPORTS" if total == 0 else f"{total} surface(s) need support")
    sys.exit(1 if total else 0)
