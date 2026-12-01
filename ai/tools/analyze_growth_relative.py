#!/usr/bin/env python3
"""Relative-growth variant of the clog detector, evaluated on the traces saved by
eval_growth.py (raw growth per sample, normal printing and simulated clogs).

relative(t) = growth(t) / median(growth over this print up to t - compare_s), as in
hercules/growth.py (relative = True). Threshold by leave-one-view-out: margin x the
lowest relative growth seen during normal printing in the other two views."""
import json
import sys

import numpy as np

src = sys.argv[1]
margin = float(sys.argv[2]) if len(sys.argv) > 2 else 0.7
out = sys.argv[3] if len(sys.argv) > 3 else None
smooth_s = float(sys.argv[4]) if len(sys.argv) > 4 else 0.0     # rolling median of the relative value
d = json.load(open(src))
cfg = d["config"]
compare, alert_after, min_hist = cfg["compare_s"], cfg["alert_after_s"], cfg.get("min_history_s", 600.0)
rois = json.load(open("datasets/labels/rois.json"))["sessions"]


def relative(series, thr):
    """Same logic as hercules/growth.py: low samples never enter the baseline; optional
    rolling median (smooth_s) of the relative value before the threshold."""
    hist, rel, raw = [], [], []
    for t, g in series:
        r = None
        if g is not None:
            past = [x for tg, x, low in hist if tg <= t - compare and not low]
            if len(past) >= 5 and t - hist[0][0] >= min_hist:
                base = float(np.median(past))
                r = g / base if base > 1e-6 else None
            if r is not None:
                raw.append((t, r))
                if smooth_s:
                    r = float(np.median([x for tr, x in raw if tr >= t - smooth_s]))
            hist.append((t, g, r is not None and r < thr))
        rel.append((t, r))
    return rel


def alerts(rel, thr, after=None, before=None):
    since, first, count, fired = None, None, 0, False
    for t, r in rel:
        if before is not None and t >= before:
            break
        low = r is not None and r < thr
        if low:
            since = t if since is None else since
            if not fired and t - since >= alert_after:
                fired = True
                count += 1
                if first is None and (after is None or t >= after):
                    first = t
        else:
            since, fired = None, False
    return count, first


normal = {n: relative(s, -1.0) for n, s in d["series"]["normal"].items()}   # low never set: plain minima
clogs = d["series"]["clogs"]
views = sorted(set(rois.values()))
res = {"margin": margin, "smooth_s": smooth_s, "per_view": {}}
tot = {"fa": 0, "h": 0.0, "det": 0, "n": 0, "lat": []}
for v in views:
    other = [min(r for t, r in normal[n] if r is not None) for n in normal if rois[n] != v]
    thr = margin * min(other)
    fa = sum(alerts(relative(d["series"]["normal"][n], thr), thr)[0] for n in normal if rois[n] == v)
    hours = sum(normal[n][-1][0] / 3600 for n in normal if rois[n] == v)
    det, lat = 0, []
    for c in clogs:
        if c["view"] != v:
            continue
        # false alarm before the clog counts above; detection = first alert after T
        _, first = alerts(relative(c["series"], thr), thr, after=c["T"])
        if first is not None and first >= c["T"]:
            det += 1
            lat.append(round(first - c["T"], 1))
    n = sum(1 for c in clogs if c["view"] == v)
    res["per_view"][v] = {"threshold": round(thr, 3), "false_alarms": fa, "hours": round(hours, 2),
                          "detected": det, "clogs": n, "latency_s": lat}
    print(f"{v:15s} thr {thr:.3f}  FA {fa} in {hours:.2f} h  clogs {det}/{n}  latency {lat}")
    tot["fa"] += fa; tot["h"] += hours; tot["det"] += det; tot["n"] += n; tot["lat"] += lat
mins = {n: round(min(r for t, r in v if r is not None), 3) for n, v in normal.items()}
allmin = min(mins.values())
res["summary"] = {"false_alarms": tot["fa"], "hours": round(tot["h"], 2), "detected": tot["det"], "clogs": tot["n"],
                  "latency_s": tot["lat"], "latency_median_s": float(np.median(tot["lat"])) if tot["lat"] else None,
                  "deploy_threshold": round(margin * allmin, 3), "normal_relative_min": mins}
print("normal relative minimum per print:", mins)
print("clog relative after settling (max):", sorted(round(max([r for t, r in relative(c['series'], 0.36) if r is not None and t > c['T'] + compare + cfg['median_window_s']] or [9]), 2) for c in clogs))
print("SUMMARY", json.dumps(res["summary"]))
if out:
    json.dump(res, open(out, "w"), indent=1)
