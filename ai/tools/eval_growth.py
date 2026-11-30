#!/usr/bin/env python3
"""Evaluate the nozzle-clog ("print not growing") detector on the recorded prints.

Normal printing: every print up to its failure onset (5.38 h), replayed through
GrowthMonitor with the view's ROI and WITHOUT Moonraker layer information (the
detector then relies on time alone: the harder case for false alarms).

Simulated clogs (no public recording of a real clog exists): from time T the
recording continues by playing the 60 s before T back and forth (ping-pong). The
head keeps moving exactly as it did, the print stops growing - what a clogged
nozzle or an empty spool looks like from the camera. T = 10, 20 and 28 min in
every print (all before any failure onset).

The threshold is chosen by leave-one-view-out: for the prints of each camera view,
growth_threshold = `--margin` x the lowest growth seen during normal printing in
the OTHER two views. Reported numbers are for the held-out view only.
"""
import argparse
import csv
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import cv2  # noqa: E402
import numpy as np  # noqa: E402

from hercules.config import Config  # noqa: E402
from hercules.growth import GrowthMonitor  # noqa: E402


def load_session(d, step):
    rows = list(csv.DictReader(open(os.path.join(d, "frames.csv"))))[::step]
    return [(float(r["t_s"]), os.path.join(d, r["file"]), int(r["index"])) for r in rows]


def onset_t(rows, idx):
    return next((t for t, f, i in rows if i >= idx), None) if idx is not None else None


def replay(seq, cfg, roi, cache):
    gm = GrowthMonitor(cfg)
    out = []
    for t, f in seq:
        img = cache.get(f)
        if img is None:
            img = cache[f] = cv2.imread(f)
        st = gm.update(t, img, roi)
        out.append((t, st.growth, st.stalled))
    return out


def first_alert(series, cfg, after_t):
    since = None
    for t, g, stalled in series:
        if t < after_t:
            continue
        if stalled:
            since = t if since is None else since
            if t - since >= cfg.alert_after_s:
                return t
        else:
            since = None
    return None


def false_alerts(series, cfg, end_t):
    n, since, fired = 0, None, False
    for t, g, stalled in series:
        if t >= end_t:
            break
        if stalled:
            since = t if since is None else since
            if not fired and t - since >= cfg.alert_after_s:
                n += 1
                fired = True
        else:
            since, fired = None, False
    return n


def deployed(a, cfg):
    """Shipped detector end to end: its own `stalled` flag + alert_after_s persistence."""
    labels = json.load(open(a.labels))["sessions"]
    rois = json.load(open(a.rois))
    fa, hours, det, n, lats = 0, 0.0, 0, 0, []
    for name, view in rois["sessions"].items():
        rows = load_session(os.path.join(a.data, name), a.step)
        on = onset_t(rows, labels[name].get("onset_index"))
        end = on if on is not None else rows[-1][0]
        cache = {}
        series = replay([(t, f) for t, f, i in rows if t < end], cfg, rois["views"][view], cache)
        k = false_alerts(series, cfg, end)
        fa += k
        hours += end / 3600
        for T in [m * 60 for m in a.clog_at_min]:
            if T + 60 > end:
                continue
            before = [(t, f) for t, f, i in rows if t <= T]
            loop = [f for t, f, i in rows if T - a.loop_s <= t <= T]
            pingpong = loop + loop[-2:0:-1]
            dt = before[-1][0] - before[-2][0]
            seq, t, j = list(before), T, 0
            while t < T + a.clog_duration_min * 60:
                t += dt
                seq.append((t, pingpong[j % len(pingpong)]))
                j += 1
            at = first_alert(replay(seq, cfg, rois["views"][view], cache), cfg, T)
            n += 1
            if at is not None:
                det += 1
                lats.append(round(at - T, 1))
        print(f"{name:42s} false alarms {k}", flush=True)
    summary = {"config": vars(cfg), "false_alarms": fa, "normal_hours": round(hours, 2), "clogs_detected": det,
               "clogs": n, "latency_s": lats, "latency_s_median": float(np.median(lats)) if lats else None}
    print("SUMMARY", json.dumps(summary))
    with open(a.out, "w") as f:
        json.dump(summary, f, indent=1)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", default="data/zenodo_fffqc")
    ap.add_argument("--labels", default="datasets/labels/sessions.json")
    ap.add_argument("--rois", default="datasets/labels/rois.json")
    ap.add_argument("--step", type=int, default=4, help="use every Nth recorded frame (~5.5 s)")
    ap.add_argument("--margin", type=float, default=0.5)
    ap.add_argument("--clog-at-min", type=float, nargs="+", default=[10, 20, 28])
    ap.add_argument("--loop-s", type=float, default=60)
    ap.add_argument("--clog-duration-min", type=float, default=15)
    ap.add_argument("--median-window-s", type=float, default=None)
    ap.add_argument("--deployed", action="store_true",
                    help="run hercules.growth with the shipped config and count its own alarms")
    ap.add_argument("--out", default="docs/results/eval_growth.json")
    a = ap.parse_args()
    labels = json.load(open(a.labels))["sessions"]
    rois = json.load(open(a.rois))
    cfg = Config().growth
    if a.deployed:
        return deployed(a, cfg)
    cfg.growth_threshold = -1.0           # record raw growth first; thresholds applied afterwards
    if a.median_window_s:
        cfg.median_window_s = a.median_window_s
    sessions = {}
    for name, view in rois["sessions"].items():
        rows = load_session(os.path.join(a.data, name), a.step)
        on = onset_t(rows, labels[name].get("onset_index"))
        sessions[name] = {"view": view, "rows": rows, "normal_end": on if on is not None else rows[-1][0]}

    # 1. growth during normal printing
    normal = {}
    for name, s in sessions.items():
        cache = {}
        seq = [(t, f) for t, f, i in s["rows"] if t < s["normal_end"]]
        series = replay(seq, cfg, rois["views"][s["view"]], cache)
        normal[name] = series
        g = [x[1] for x in series if x[1] is not None]
        print(f"{name:42s} {s['view']:15s} normal {s['normal_end'] / 60:5.1f} min  growth min {min(g):.2f} "
              f"p5 {np.percentile(g, 5):.2f} median {np.median(g):.2f}", flush=True)

    # 2. simulated clogs (raw growth series)
    clogs = []
    for name, s in sessions.items():
        cache = {}
        rows = s["rows"]
        for T in [m * 60 for m in a.clog_at_min]:
            if T + 60 > s["normal_end"]:
                continue
            before = [(t, f) for t, f, i in rows if t <= T]
            loop = [f for t, f, i in rows if T - a.loop_s <= t <= T]
            pingpong = loop + loop[-2:0:-1]
            dt = before[-1][0] - before[-2][0]
            seq = list(before)
            t, k = T, 0
            while t < T + a.clog_duration_min * 60:
                t += dt
                seq.append((t, pingpong[k % len(pingpong)]))
                k += 1
            clogs.append({"session": name, "view": s["view"], "T": T,
                          "series": replay(seq, cfg, rois["views"][s["view"]], cache)})
        print("clogs simulated for", name, flush=True)

    # 3. leave-one-view-out thresholds
    views = sorted({s["view"] for s in sessions.values()})
    report = {"margin": a.margin, "per_view": {}, "config": vars(cfg)}
    tot_fa, tot_hours, tot_det, tot_clog, lats = 0, 0.0, 0, 0, []
    for v in views:
        others = [min(x[1] for x in normal[n] if x[1] is not None) for n, s in sessions.items() if s["view"] != v]
        thr = a.margin * min(others)
        c = Config().growth
        c.growth_threshold = thr
        fa = hours = 0
        for n, s in sessions.items():
            if s["view"] != v:
                continue
            ser = [(t, g, g is not None and g < thr) for t, g, _ in normal[n]]
            fa += false_alerts(ser, c, s["normal_end"])
            hours += s["normal_end"] / 3600
        det, lat = 0, []
        vc = [x for x in clogs if x["view"] == v]
        for x in vc:
            ser = [(t, g, g is not None and g < thr) for t, g, _ in x["series"]]
            # an alert before the clog is a false alarm, counted above; detection = alert after T
            at = first_alert(ser, c, x["T"])
            if at is not None:
                det += 1
                lat.append(round(at - x["T"], 1))
        report["per_view"][v] = {"threshold": round(thr, 3), "false_alarms": fa, "normal_hours": round(hours, 2),
                                 "clogs_detected": det, "clogs": len(vc), "latency_s": lat}
        print(f"held-out view {v}: threshold {thr:.2f}  false alarms {fa} in {hours:.2f} h  "
              f"clogs detected {det}/{len(vc)}  latency {lat}", flush=True)
        tot_fa += fa
        tot_hours += hours
        tot_det += det
        tot_clog += len(vc)
        lats += lat
    all_min = min(min(x[1] for x in normal[n] if x[1] is not None) for n in sessions)
    report["summary"] = {"false_alarms": tot_fa, "normal_hours": round(tot_hours, 2),
                         "false_alarms_per_hour": round(tot_fa / tot_hours, 3),
                         "clogs_detected": tot_det, "clogs": tot_clog, "latency_s": lats,
                         "latency_s_median": float(np.median(lats)) if lats else None,
                         "deploy_threshold": round(a.margin * all_min, 3),
                         "normal_growth_min_all": round(all_min, 3)}
    report["normal_growth"] = {n: {"min": round(min(x[1] for x in v if x[1] is not None), 3),
                                   "p5": round(float(np.percentile([x[1] for x in v if x[1] is not None], 5)), 3),
                                   "median": round(float(np.median([x[1] for x in v if x[1] is not None])), 3)}
                               for n, v in normal.items()}
    report["clog_growth_after_settle"] = [
        {"session": x["session"], "T_min": x["T"] / 60,
         "max_growth_after_T_plus_settle": round(max([g for t, g, _ in x["series"]
                                                      if g is not None and t > x["T"] + cfg.compare_s + cfg.median_window_s] or [0]), 3)}
        for x in clogs]
    report["series"] = {"normal": {n: [[round(t, 1), None if g is None else round(g, 3)] for t, g, _ in v]
                                   for n, v in normal.items()},
                        "clogs": [{"session": x["session"], "view": x["view"], "T": x["T"],
                                   "series": [[round(t, 1), None if g is None else round(g, 3)] for t, g, _ in x["series"]]}
                                  for x in clogs]}
    print("SUMMARY", json.dumps(report["summary"]))
    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    with open(a.out, "w") as f:
        json.dump(report, f, indent=1)


if __name__ == "__main__":
    main()
