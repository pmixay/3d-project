#!/usr/bin/env python3
"""Cross-validated tuning of the decision engine (leave-one-camera-view-out).

For each of the 3 physical camera views: search ewm_tau_s x warn_threshold x
min_positive_frames on the prints of the OTHER two views, keep the settings with
zero false alarms there, choose the fastest (mean warning latency, then a margin
tie-break), and report what that choice does on the held-out view. Only held-out
numbers are reported as results. Uses cached detections (score_sessions.py) and
skips the image-based frame checks (they skip 0-0.2 % of frames on these recordings).

  python tools/tune_decision.py --interval 12 --out docs/results/tune_decision.json
"""
import argparse
import copy
import itertools
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from evaluate import evaluate  # noqa: E402
from hercules.config import Config  # noqa: E402

GRID = {"ewm_tau_s": [15, 30, 45, 60, 90], "warn_threshold": [0.25, 0.3, 0.38, 0.45, 0.55],
        "min_positive_frames": [1, 2, 3]}


def run(params, sessions, a, labels):
    cfg = Config()
    cfg.pipeline.skip_duplicates = cfg.pipeline.skip_blurred = False
    for k, v in params.items():
        setattr(cfg.decision, k, v)
    r = evaluate(copy.deepcopy(cfg), labels, a.data, a.cache, a.interval, read_images=False, sessions=sessions,
                 tta_cache=a.tta_cache)
    s = r["summary"]
    margin = max([v["max_score_normal"] for v in r["sessions"].values()] or [0]) / params["warn_threshold"]
    return s, margin


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--labels", default="datasets/labels/sessions.json")
    ap.add_argument("--rois", default="datasets/labels/rois.json")
    ap.add_argument("--data", default="data/zenodo_fffqc")
    ap.add_argument("--cache", default="data/cache")
    ap.add_argument("--tta-cache", default=None)
    ap.add_argument("--interval", type=float, default=12.0)
    ap.add_argument("--max-margin", type=float, default=None,
                    help="also require: highest normal-print score on the training views <= this x warn threshold")
    ap.add_argument("--out")
    a = ap.parse_args()
    labels = json.load(open(a.labels))
    views = json.load(open(a.rois))["sessions"]
    grid = [dict(zip(GRID, v)) for v in itertools.product(*GRID.values())]
    results = {"interval_s": a.interval, "grid": GRID, "tta": bool(a.tta_cache), "max_margin": a.max_margin,
               "folds": []}
    held = {"fa": 0, "det": 0, "n": 0, "lat": [], "crit": []}
    for v in sorted(set(views.values())):
        train = [s for s, vv in views.items() if vv != v]
        test = [s for s, vv in views.items() if vv == v]
        best = None
        for p in grid:
            s, margin = run(p, train, a, labels)
            if s["false_alarms"] or s["detected"] < s["target_sessions"]:
                continue
            if a.max_margin is not None and margin > a.max_margin:
                continue
            key = (s["latency_s_mean"], margin)
            if best is None or key < best[0]:
                best = (key, p, s)
        if best is None:
            print("no zero-false-alarm setting for fold", v)
            continue
        _, p, s_train = best
        s_test, _ = run(p, test, a, labels)
        default = {"ewm_tau_s": 60.0, "warn_threshold": 0.38, "min_positive_frames": 3}
        s_def, _ = run(default, test, a, labels)
        fold = {"held_out_view": v, "chosen": p, "train": {k: s_train[k] for k in ("false_alarms", "latency_s")},
                "test": {k: s_test[k] for k in ("detected", "target_sessions", "false_alarms", "latency_s",
                                                "critical_latency_s", "normal_print_hours")},
                "test_default_params": {k: s_def[k] for k in ("detected", "false_alarms", "latency_s",
                                                              "critical_latency_s")}}
        results["folds"].append(fold)
        print(f"held-out {v:15s} chosen {p}  ->  test: detected {s_test['detected']}/{s_test['target_sessions']} "
              f"FA {s_test['false_alarms']} latency {s_test['latency_s']} critical {s_test['critical_latency_s']} "
              f"| defaults: latency {s_def['latency_s']} FA {s_def['false_alarms']}", flush=True)
        held["fa"] += s_test["false_alarms"]
        held["det"] += s_test["detected"]
        held["n"] += s_test["target_sessions"]
        held["lat"] += s_test["latency_s"]
        held["crit"] += s_test["critical_latency_s"]
    results["held_out_summary"] = held
    # final choice for deployment: the same selection rule on all three views
    best = None
    for p in grid:
        s, margin = run(p, list(views), a, labels)
        if s["false_alarms"] or s["detected"] < s["target_sessions"]:
            continue
        if a.max_margin is not None and margin > a.max_margin:
            continue
        key = (s["latency_s_mean"], margin)
        if best is None or key < best[0]:
            best = (key, p, s)
    results["all_views_choice"] = {"params": best[1], "latency_s": best[2]["latency_s"]} if best else None
    print("held-out total:", held)
    print("selection on all views:", results["all_views_choice"])
    if a.out:
        with open(a.out, "w") as f:
            json.dump(results, f, indent=1)


if __name__ == "__main__":
    main()
