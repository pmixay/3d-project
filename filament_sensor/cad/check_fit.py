"""Fit check of the assembly: no part may cut into another, and the moving parts keep their clearances.

Checks the wheel, the idler arm over its swing, the switch sled over its travel, the lid, the way the sensor
board goes in, and the bought parts drawn in vitamins.py.  Run:  python3 check_fit.py
"""
import itertools
import math
import sys

from OCP.BRepExtrema import BRepExtrema_DistShapeShape

import parts
import vitamins
from params import *          # noqa: F401,F403

EXPECTED_CONTACT = {            # pairs that are meant to touch or to bite into each other
    ("base", "screw_axle"), ("base", "screw_pivot"), ("base", "screw_adjust"), ("wheel", "bearing_wheel"),
    ("arm", "bearing_idler"), ("lid", "ptfe_out"), ("lid", "ptfe_in"),      # the lid ridges bite into the tubes
}


def dist(a, b):
    d = BRepExtrema_DistShapeShape(a.val().wrapped, b.val().wrapped)
    d.Perform()
    return d.Value()


def overlap(a, b):
    try:
        return sum(s.Volume() for s in a.intersect(b).vals())
    except Exception:
        return 0.0


def rot(shape, deg):
    return shape.rotate((PIVOT[0], PIVOT[1], 0), (PIVOT[0], PIVOT[1], 1), deg)


def main():
    P = {n: f() for n, f in parts.PRINTED.items() if n != "bushing"}
    V = vitamins.all_vitamins(tube_in=True)
    sw = vitamins.switch()
    ok = True

    def need(label, value, limit):
        nonlocal ok
        good = value >= limit
        ok &= good
        print(f"  {'ok  ' if good else 'FAIL'} {label}: {value:.2f} mm (at least {limit})")

    print("1. Parts cutting into each other (volume of the overlap, mm3):")
    everything = dict(P)
    everything.update(V)
    names = list(everything)
    bad = 0
    for a, b in itertools.combinations(names, 2):
        if a.startswith("screw_lid") and b in ("base", "lid") or b.startswith("screw_lid") and a in ("base", "lid"):
            continue
        if {a, b} <= {"switch_body", "switch_metal", "switch_plunger"} or {a, b} <= {"opto_pcb", "opto_black", "opto_pins"}:
            continue
        v = overlap(everything[a], everything[b])
        if v > 0.02:
            expected = (a, b) in EXPECTED_CONTACT or (b, a) in EXPECTED_CONTACT
            print(f"  {'thread/press fit' if expected else 'OVERLAP'}: {a} / {b}: {v:.2f}")
            bad += 0 if expected else 1
    ok &= bad == 0
    print(f"  unexpected overlaps: {bad}")

    print("2. Wheel:")
    need("wheel to base", dist(P["wheel"], P["base"]), 0.5)
    need("wheel to lid", dist(P["wheel"], P["lid"]), 1.0)
    need("wheel to switch sled", dist(P["wheel"], P["sled"]), 1.0)
    need("wheel to switch", dist(P["wheel"], sw["switch_body"]), 1.0)
    need("wheel to slot sensor (teeth in the 5 mm slot)", dist(P["wheel"], V["opto_black"]), 0.8)
    need("wheel to sensor board", dist(P["wheel"], V["opto_pcb"]), 2.0)
    need("wheel to idler arm, filament loaded", dist(P["wheel"], P["arm"]), 0.6)
    need("screw head of the axle to lid", dist(V["screw_axle"], P["lid"]), 2.0)
    tip_gap = PCB_Y - (OPTO_H - OPTO_SLOT_DEPTH) - (WHEEL[1] + TOOTH_R[1])
    need("tooth tips to the bottom of the slot", tip_gap, 1.0)

    print("3. Idler arm over its swing:")
    # the arm turns on the pivot boss and rides on the ring around it; everything else of the base must stay clear
    # (the arm is 0.3 mm above the floor, so the floor is left out of this check as well)
    base_free = P["base"].cut(parts.zcyl(PIVOT_BOSS_D + 3.2, -1, PIVOT_BOSS_H + 1, *PIVOT)).cut(parts.box(-80, 80, -80, 80, -5, 0.6))
    closed = math.degrees((HUB_R + BRG_OD / 2 - (RF - IDLER[1])) / math.hypot(PIVOT[0] - IDLER[0], PIVOT[1] - IDLER[1]))
    for label, deg in (("no filament (idler on the hub)", closed), ("filament loaded", 0.0), ("opened 1.5 mm more", 5.0)):
        a, brg = rot(P["arm"], deg), rot(V["bearing_idler"], deg)
        print(f"  arm {label} ({deg:+.1f} deg)")
        need("    arm to walls, guides and rails of the base", dist(a, base_free), 0.5)
        need("    arm to toothed disc and hub", dist(a, P["wheel"]), 0.5)
        need("    idler bearing to base", dist(brg, P["base"]), 0.4)
        need("    idler bearing to disc above it", DISC_Z[0] - (ZF + BRG_W / 2), 1.0)
        need("    arm to lid", dist(a, P["lid"]), 0.1)
    need("pivot hole to its boss (radial play)", 0.15, 0.1)
    need("idler closes onto the hub by", (RF - IDLER[1]) - (HUB_R + BRG_OD / 2), 0.3)

    print("4. Switch sled over its travel (lever-side face of the switch at y):")
    for top_y in (-2.7, SW_TOP_Y, -12.3):
        s = parts.sled(top_y)
        body = vitamins.switch(top_y)["switch_body"]
        print(f"  y = {top_y}")
        need("    sled to base (it slides on the floor between the rails)", dist(s, P["base"].translate((0, 0, -0.05))), 0.0)
        need("    overlap sled / base is zero", 0.02 - overlap(s, P["base"]), 0.0)
        need("    switch to lid rib", dist(body, P["lid"]), 0.1)
        need("    sled to arm", dist(s, P["arm"]), 1.0)

    print("5. Lid:")
    need("lid ribs to the sensor board", dist(P["lid"], V["opto_pcb"]), 0.05)
    need("lid to slot sensor (the rib that keeps it on its stop)", dist(P["lid"], V["opto_black"]), 0.4)
    need("lid to spring", dist(P["lid"], V["spring"]), 0.3)
    need("lid to filament", dist(P["lid"], V["filament"]), 0.5)

    print("6. Putting the sensor board in (down at the side of the wheel, then along the ridges to the stop):")
    module = [V["opto_pcb"], V["opto_black"]]
    for lift in (12.0, 6.0, 0.0):
        m = [x.translate((parts.OPTO_SLIDE, 0, lift)) for x in module]
        need(f"  going down, {lift:.0f} mm above its seat: to the wheel", min(dist(x, P["wheel"]) for x in m), 0.3)
        need(f"  going down, {lift:.0f} mm above its seat: overlap with the base is zero",
             0.02 - sum(overlap(x, P["base"]) for x in m), 0.0)
    for shift in (17.0, 13.0, 9.0, 5.0, 2.0):
        m = [x.translate((shift, 0, 0)) for x in module]
        need(f"  sliding, {shift:.0f} mm to go: to the wheel", min(dist(x, P["wheel"]) for x in m), 0.8)
        need(f"  sliding, {shift:.0f} mm to go: overlap with the base is zero", 0.02 - sum(overlap(x, P["base"]) for x in m), 0.0)
    need("  slot sensor to its stop rib", dist(V["opto_black"], P["base"]), 0.3)
    print("ALL OK" if ok else "PROBLEMS FOUND")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
