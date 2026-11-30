"""Start check: is the bed clear before a print begins?

At the start of every new print (Moonraker state -> "printing"; the START_PRINT
macro is usually heating with the head parked), a few frames are collected and
their per-pixel median is compared with a saved reference picture of the empty
bed. Two independent tests:

1. objects   - regions that differ from the empty-bed reference: a finished part
               that was not removed, a tool, a scraper, a lump of purge.
               Steps: crop the ROI, align (phase correlation, compensates small
               camera shifts), normalise brightness and contrast (lighting
               changes), Lab colour difference, a 5x5 min-filter (drops thin edges
               from residual misalignment), threshold, morphological cleanup,
               connected components larger than min_object_frac of the ROI.
2. spaghetti - the failure network on the same image: leftover spaghetti from
               a previous failed print.

Without a reference only test 2 runs. The median over several frames removes
anything that moves (the head while homing, a hand passing by).
"""
from __future__ import annotations

import dataclasses as dc
import json
import os
import time

import cv2
import numpy as np

from .config import PipelineCfg, StartCheckCfg


@dc.dataclass
class StartCheckResult:
    status: str                     # pass | fail | no_reference_pass | error
    reasons: list
    objects: list                   # [[x0,y0,x1,y1, area_frac], ...] normalised to the full frame
    changed_frac: float
    spaghetti_p: float
    spaghetti_boxes: list
    t: float
    frames: int
    reference_time: float | None

    def to_dict(self):
        d = dc.asdict(self)
        d["changed_frac"] = round(d["changed_frac"], 5)
        d["spaghetti_p"] = round(d["spaghetti_p"], 3)
        return d


def median_frame(frames: list[np.ndarray]) -> np.ndarray:
    frames = [f for f in frames if f is not None and f.shape == frames[0].shape]
    if len(frames) == 1:
        return frames[0]
    return np.median(np.stack(frames), axis=0).astype(np.uint8)


def _roi_px(roi, w, h):
    x0, y0, x1, y1 = roi
    return int(x0 * w), int(y0 * h), max(int(x1 * w), int(x0 * w) + 2), max(int(y1 * h), int(y0 * h) + 2)


def _diff_map(ref, cur, roi, cfg, work_width):
    H, W = cur.shape[:2]
    if ref.shape[:2] != (H, W):
        ref = cv2.resize(ref, (W, H), interpolation=cv2.INTER_AREA)
    x0, y0, x1, y1 = _roi_px(roi, W, H)
    r, c = ref[y0:y1, x0:x1], cur[y0:y1, x0:x1]
    s = work_width / r.shape[1]
    size = (work_width, max(8, round(r.shape[0] * s)))
    r = cv2.GaussianBlur(cv2.resize(r, size, interpolation=cv2.INTER_AREA), (5, 5), 0)
    c = cv2.GaussianBlur(cv2.resize(c, size, interpolation=cv2.INTER_AREA), (5, 5), 0)

    # align: small camera shifts (vibration, a bumped mount)
    rg = cv2.cvtColor(r, cv2.COLOR_BGR2GRAY).astype(np.float32)
    cg = cv2.cvtColor(c, cv2.COLOR_BGR2GRAY).astype(np.float32)
    win = cv2.createHanningWindow(rg.shape[::-1], cv2.CV_32F)
    (dx, dy), _ = cv2.phaseCorrelate(rg, cg, win)
    if abs(dx) < 0.1 * size[0] and abs(dy) < 0.1 * size[1]:
        c = cv2.warpAffine(c, np.float32([[1, 0, -dx], [0, 1, -dy]]), size, borderMode=cv2.BORDER_REPLICATE)

    rl = cv2.cvtColor(r, cv2.COLOR_BGR2LAB).astype(np.float32)
    cl = cv2.cvtColor(c, cv2.COLOR_BGR2LAB).astype(np.float32)
    # lighting: match the lightness distribution of the current image to the reference
    m_r, s_r = rl[..., 0].mean(), rl[..., 0].std() + 1e-3
    m_c, s_c = cl[..., 0].mean(), cl[..., 0].std() + 1e-3
    cl[..., 0] = (cl[..., 0] - m_c) / s_c * s_r + m_r
    d = np.maximum(np.abs(cl[..., 0] - rl[..., 0]),
                   cfg.chroma_weight * np.maximum(np.abs(cl[..., 1] - rl[..., 1]), np.abs(cl[..., 2] - rl[..., 2])))
    return cv2.erode(d, np.ones((5, 5), np.uint8)), (x0, y0, s)  # erode: drop thin misalignment edges


def bed_difference(refs, cur: np.ndarray, roi, cfg: StartCheckCfg, ignore_zones=(), work_width: int = 400):
    """Objects present in `cur` but in none of the empty-bed references (BGR images).

    With several references (different lighting, head positions) a region counts
    only if it differs from every one of them: the per-pixel minimum difference."""
    if isinstance(refs, np.ndarray):
        refs = [refs]
    H, W = cur.shape[:2]
    d, (x0, y0, s) = None, (0, 0, 1.0)
    for ref in refs:
        di, (x0, y0, s) = _diff_map(ref, cur, roi, cfg, work_width)
        d = di if d is None else np.minimum(d, di)
    for z in ignore_zones or ():           # e.g. the parked head
        zx0, zy0 = int((z[0] * W - x0) * s), int((z[1] * H - y0) * s)
        zx1, zy1 = int((z[2] * W - x0) * s), int((z[3] * H - y0) * s)
        d[max(0, zy0):max(0, zy1), max(0, zx0):max(0, zx1)] = 0
    mask = (d > cfg.diff_threshold).astype(np.uint8)
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8))
    n, lab, stats, _ = cv2.connectedComponentsWithStats(mask, 8)
    area = mask.shape[0] * mask.shape[1]
    objects = []
    for i in range(1, n):
        x, y, w, h, a = stats[i]
        frac = a / area
        if frac >= cfg.min_object_frac:
            # back to normalised full-frame coordinates
            fx0 = (x0 + x / s) / W
            fy0 = (y0 + y / s) / H
            fx1 = (x0 + (x + w) / s) / W
            fy1 = (y0 + (y + h) / s) / H
            objects.append([round(fx0, 4), round(fy0, 4), round(fx1, 4), round(fy1, 4), round(float(frac), 5)])
    objects.sort(key=lambda o: -o[4])
    return objects, float(mask.mean())


def run_check(frames: list[np.ndarray], references, detector, pcfg: PipelineCfg,
              cfg: StartCheckCfg, reference_time: float | None = None) -> tuple[StartCheckResult, np.ndarray]:
    """status: fail (blocks the print: leftover spaghetti, or objects when objects_action = block),
    warn (objects found, objects_action = warn), pass, no_reference_pass."""
    img = median_frame(frames)
    if isinstance(references, np.ndarray):
        references = [references]
    references = [r for r in (references or []) if r is not None]
    reasons, objects, changed = [], [], 0.0
    block = warn = False
    if references:
        objects, changed = bed_difference(references, img, pcfg.roi, cfg, pcfg.ignore_zones)
        if objects:
            reasons.append(f"{len(objects)} object(s) on the bed that are not in the empty-bed reference "
                           f"(largest {100 * objects[0][4]:.1f} % of the region)")
            block |= cfg.objects_action == "block"
            warn |= cfg.objects_action != "block"
    det = detector.detect(img, pcfg)
    spag_boxes = [b.as_list() for b in det.boxes if b.in_roi]
    if det.p >= cfg.spaghetti_p:
        reasons.append(f"spaghetti / filament mess already on the bed (score {det.p:.2f})")
        block = True
    if block:
        status = "fail"
    elif warn:
        status = "warn"
    else:
        status = "pass" if references else "no_reference_pass"
    res = StartCheckResult(status, reasons, objects, changed, det.p, spag_boxes, time.time(), len(frames),
                           reference_time)
    return res, img


def annotate(img, res: StartCheckResult, roi):
    from . import overlay
    out = overlay.draw(img, res.spaghetti_boxes, roi, (), "critical" if res.status == "fail" else "ok",
                       None, f"start check: {res.status}")
    H, W = out.shape[:2]
    for o in res.objects:
        cv2.rectangle(out, (int(o[0] * W), int(o[1] * H)), (int(o[2] * W), int(o[3] * H)), (0, 200, 255), 2)
        cv2.putText(out, "object", (int(o[0] * W) + 2, max(12, int(o[1] * H) - 4)),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 200, 255), 1, cv2.LINE_AA)
    return out


class ReferenceStore:
    """Empty-bed reference images (up to `keep`), kept in <state_dir>/start_check/.

    ref_0.jpg is the one saved by the operator ("bed is clear" in the dashboard);
    passing start checks may add theirs (ref_1..), the oldest added one is dropped."""

    def __init__(self, state_dir: str, keep: int = 5):
        self.dir = os.path.join(state_dir, "start_check")
        self.keep = keep
        os.makedirs(self.dir, exist_ok=True)
        self.meta_path = os.path.join(self.dir, "references.json")

    def _meta(self) -> list:
        if os.path.exists(self.meta_path):
            with open(self.meta_path) as f:
                return json.load(f)
        return []

    def _write(self, meta):
        tmp = self.meta_path + ".tmp"
        with open(tmp, "w") as f:
            json.dump(meta, f)
        os.replace(tmp, self.meta_path)

    def save(self, img: np.ndarray, roi) -> dict:
        """Operator reference: replaces all references (new camera position, new ROI ...)."""
        self.clear()
        cv2.imwrite(os.path.join(self.dir, "ref_0.jpg"), img, [cv2.IMWRITE_JPEG_QUALITY, 95])
        meta = [{"file": "ref_0.jpg", "time": time.time(), "roi": list(roi), "source": "operator"}]
        self._write(meta)
        return meta[0]

    def add(self, img: np.ndarray, roi) -> None:
        """Reference from a passing start check (covers lighting changes over time)."""
        meta = self._meta()
        if not meta:                       # only learn on top of an operator reference
            return
        auto = [m for m in meta if m["source"] == "auto"]
        if len(meta) >= self.keep:
            if not auto:
                return
            old = auto[0]                  # drop the oldest learned reference
            meta.remove(old)
            p = os.path.join(self.dir, old["file"])
            if os.path.exists(p):
                os.remove(p)
        name = f"ref_{int(time.time() * 1000)}.jpg"
        cv2.imwrite(os.path.join(self.dir, name), img, [cv2.IMWRITE_JPEG_QUALITY, 95])
        meta.append({"file": name, "time": time.time(), "roi": list(roi), "source": "auto"})
        self._write(meta)

    def load(self):
        meta = self._meta()
        imgs = [cv2.imread(os.path.join(self.dir, m["file"])) for m in meta]
        imgs = [i for i in imgs if i is not None]
        return imgs, meta

    def clear(self):
        for m in self._meta():
            p = os.path.join(self.dir, m["file"])
            if os.path.exists(p):
                os.remove(p)
        if os.path.exists(self.meta_path):
            os.remove(self.meta_path)
