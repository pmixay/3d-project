#!/usr/bin/env python3
"""Evaluate the start check (hercules/startcheck.py) on the recorded prints.

The 9 prints come from 3 fixed camera views (datasets/labels/rois.json), 3 prints each.
Per view, for every ordered pair of prints (reference print i, test print j):

  clear bed     reference = start of print i, test = start of print j (i != j)
                -> must PASS (no object, no spaghetti)
  part left     test = end of print j (finished part or broken print still on the bed)
                -> must FAIL (objects); ends of the spaghetti prints must also be
                   flagged as spaghetti by the network
  forgotten     synthetic objects (ellipses of several sizes and colours, e.g. a tool or
  object        a lump of filament) pasted onto the start of print j -> must FAIL

"start" / "end" = per-pixel median of the first / last K frames (K * 1.4 s), the same
median the live check uses. Caveat: in these recordings the head is already printing
the first layer at the start, while the live check runs during heating with the head
parked, so the head is a source of differences here that it would not be live.
"""
import argparse
import glob
import itertools
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import cv2  # noqa: E402
import numpy as np  # noqa: E402

from hercules.config import Config  # noqa: E402
from hercules.detector import Detector  # noqa: E402
from hercules.startcheck import run_check  # noqa: E402


def frames(session, which, k):
    fs = sorted(glob.glob(os.path.join(session, "frame_*.jpg")))
    sel = fs[:k] if which == "start" else fs[-k:]
    return [cv2.imread(f) for f in sel]


def paste_object(img, roi, frac, color, seed):
    """An ellipse covering `frac` of the ROI area at a random spot on the lower ROI (the bed)."""
    rng = np.random.default_rng(seed)
    H, W = img.shape[:2]
    x0, y0, x1, y1 = roi
    rw, rh = (x1 - x0) * W, (y1 - y0) * H
    a = np.sqrt(frac * rw * rh / np.pi / 0.6)       # semi-axes a, 0.6a
    cx = int(x0 * W + rng.uniform(0.2, 0.8) * rw)
    cy = int(y0 * H + rng.uniform(0.55, 0.9) * rh)
    out = img.copy()
    cv2.ellipse(out, (cx, cy), (int(a), int(0.6 * a)), float(rng.uniform(0, 180)), 0, 360, color, -1)
    shade = out.copy()                                # simple shading so it is not a flat cut-out
    cv2.ellipse(shade, (cx - int(a / 4), cy - int(a / 6)), (int(a / 2), int(0.3 * a)), 0, 0, 360,
                tuple(min(255, int(v * 1.25) + 15) for v in color), -1)
    return cv2.addWeighted(out, 0.75, shade, 0.25, 0)


def perturb_scene(img):
    out = np.roll((img.astype(np.float32) * 0.9).astype(np.uint8), 2, axis=1)
    return cv2.imdecode(cv2.imencode(".jpg", out, [cv2.IMWRITE_JPEG_QUALITY, 80])[1], cv2.IMREAD_COLOR)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", default="data/zenodo_fffqc")
    ap.add_argument("--rois", default="datasets/labels/rois.json")
    ap.add_argument("--k", type=int, default=5, help="frames in the median (like start_check.frames)")
    ap.add_argument("--out", default="docs/results/eval_startcheck.json")
    ap.add_argument("--save-examples", default="")
    a = ap.parse_args()
    rois = json.load(open(a.rois))
    cfg = Config()
    det = Detector(cfg.detector)
    sc = cfg.start_check
    by_view = {}
    for s, v in rois["sessions"].items():
        by_view.setdefault(v, []).append(s)
    colors = {"black": (25, 25, 25), "grey": (120, 120, 120), "white": (225, 225, 225), "red": (40, 40, 200),
              "blue": (190, 90, 30)}
    sizes = [0.002, 0.005, 0.01, 0.02, 0.05]
    out = {"k": a.k, "config": vars(sc), "clear": [], "part_left": [], "objects": []}
    for view, sessions in by_view.items():
        cfg.pipeline.roi = rois["views"][view]
        start = {s: frames(os.path.join(a.data, s), "start", a.k) for s in sessions}
        end = {s: frames(os.path.join(a.data, s), "end", a.k) for s in sessions}
        for i, j in itertools.permutations(sessions, 2):
            ref = np.median(np.stack(start[i]), axis=0).astype(np.uint8)
            r, img = run_check(start[j], ref, det, cfg.pipeline, sc)
            out["clear"].append({"view": view, "refs": [i], "test": j, "status": r.status, "reasons": r.reasons,
                                 "objects": r.objects, "spaghetti_p": round(r.spaghetti_p, 3)})
        for j in sessions:                    # reference set: both other prints of the view
            refs = [np.median(np.stack(start[i]), axis=0).astype(np.uint8) for i in sessions if i != j]
            r, img = run_check(start[j], refs, det, cfg.pipeline, sc)
            out.setdefault("clear_refset", []).append({"view": view, "test": j, "status": r.status,
                                                       "reasons": r.reasons, "objects": r.objects})
            if a.save_examples and r.status == "fail":
                from hercules.startcheck import annotate
                cv2.imwrite(os.path.join(a.save_examples, f"clear_FAIL_{i[5:]}__{j[5:]}.jpg"),
                            annotate(img, r, cfg.pipeline.roi))
        for i in sessions:
            ref = np.median(np.stack(start[i]), axis=0).astype(np.uint8)
            for j in sessions:
                r, img = run_check(end[j], ref, det, cfg.pipeline, sc)
                kind = "spaghetti" if "extrusion" in j else "part"
                out["part_left"].append({"view": view, "ref": i, "test_end_of": j, "left_on_bed": kind,
                                         "status": r.status, "objects": len(r.objects),
                                         "spaghetti_p": round(r.spaghetti_p, 3), "reasons": r.reasons})
            # sensitivity with the bed scene unchanged (the parked-head situation of the live check):
            # the reference is print i's start; the test is the same scene with realistic small
            # differences (10 % darker, 2 px camera shift, JPEG re-compression) plus a pasted object
            base = [perturb_scene(f) for f in start[i]]
            r0, _ = run_check(base, ref, det, cfg.pipeline, sc)
            out.setdefault("same_scene_clean", []).append({"view": view, "ref": i, "status": r0.status,
                                                           "objects": len(r0.objects)})
            for j in [i]:
                for (cname, col), frac in itertools.product(colors.items(), sizes):
                    test = [paste_object(f, cfg.pipeline.roi, frac, col, seed=hash((j, cname, frac)) % 2**31)
                            for f in base]
                    r, img = run_check(test, ref, det, cfg.pipeline, sc)
                    out["objects"].append({"view": view, "ref": i, "test": j, "color": cname, "size_frac": frac,
                                           "status": r.status, "objects": len(r.objects)})
                    if a.save_examples and frac == 0.01 and cname == "black" and i == sessions[0]:
                        from hercules.startcheck import annotate
                        cv2.imwrite(os.path.join(a.save_examples, f"object_{view}_{j[5:]}.jpg"),
                                    annotate(img, r, cfg.pipeline.roi))

    clear = out["clear"]
    pl = out["part_left"]
    ok = lambda x: x["status"] in ("pass", "no_reference_pass")   # noqa: E731
    print(f"clear bed, 1 reference: {sum(ok(x) for x in clear)}/{len(clear)} clean "
          f"({sum(x['status'] == 'fail' for x in clear)} blocked, {sum(x['status'] == 'warn' for x in clear)} object warnings)")
    crs = out["clear_refset"]
    print(f"clear bed, 2 references: {sum(ok(x) for x in crs)}/{len(crs)} clean "
          f"({sum(x['status'] == 'fail' for x in crs)} blocked, {sum(x['status'] == 'warn' for x in crs)} object warnings)")
    for x in clear + crs:
        if not ok(x):
            print("   ", x["status"], x["view"], x.get("refs"), "->", x["test"][5:], x["reasons"])
    for kind in ("part", "spaghetti"):
        sub = [x for x in pl if x["left_on_bed"] == kind]
        print(f"{kind} left on bed: {sum(x['status'] == 'fail' for x in sub)}/{len(sub)} blocked; "
              f"objects found {sum(x['objects'] > 0 for x in sub)}/{len(sub)}, "
              f"warned or blocked {sum(x['status'] in ('fail', 'warn') for x in sub)}/{len(sub)}, "
              f"network flagged spaghetti {sum(x['spaghetti_p'] >= sc.spaghetti_p for x in sub)}/{len(sub)}")
    sc_clean = out["same_scene_clean"]
    print(f"same scene, no object (lighting -10 %, 2 px shift, JPEG): "
          f"{sum(x['objects'] == 0 for x in sc_clean)}/{len(sc_clean)} without object findings")
    print("forgotten objects on an unchanged scene, found / total by size and colour:")
    table = {}
    for x in out["objects"]:
        k = (x["size_frac"], x["color"])
        table.setdefault(k, [0, 0])
        table[k][0] += x["objects"] > 0
        table[k][1] += 1
    print("   size  " + "  ".join(f"{c:>6}" for c in colors))
    for frac in sizes:
        print(f"   {100 * frac:4.1f}% " + "  ".join(f"{table[(frac, c)][0]:>2}/{table[(frac, c)][1]:<3}" for c in colors))
    out["summary"] = {
        "same_scene_no_object_clean": [sum(x["objects"] == 0 for x in sc_clean), len(sc_clean)],
        "clear_1ref_clean": sum(ok(x) for x in clear), "clear_1ref_total": len(clear),
        "clear_1ref_blocked": sum(x["status"] == "fail" for x in clear),
        "clear_2ref_clean": sum(ok(x) for x in crs), "clear_2ref_total": len(crs),
        "clear_2ref_blocked": sum(x["status"] == "fail" for x in crs),
        "objects_table": {f"{f}|{c}": table[(f, c)] for f, c in table},
    }
    for kind in ("part", "spaghetti"):
        sub = [x for x in pl if x["left_on_bed"] == kind]
        out["summary"][f"{kind}_left_blocked"] = [sum(x["status"] == "fail" for x in sub), len(sub)]
        out["summary"][f"{kind}_left_network_flagged"] = [sum(x["spaghetti_p"] >= sc.spaghetti_p for x in sub), len(sub)]
    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    with open(a.out, "w") as f:
        json.dump(out, f, indent=1)


if __name__ == "__main__":
    main()
