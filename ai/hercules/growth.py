"""Nozzle clog / extrusion stopped: the head keeps moving but the print stops growing.

The static scene (bed + print) is the per-pixel median of the frames of the last
`median_window_s`: the moving head disappears from it. While extrusion works, the
static scene keeps changing (new layers, a taller part, infill on top). When the
nozzle is clogged or the filament has run out, the head goes on moving and the static
scene freezes. "Growth" is the mean absolute difference between the static scene now
and `compare_s` ago (brightness-matched, ROI only, greyscale 160 px wide).

An alarm needs low growth for `alert_after_s`, and, when Moonraker reports layers or
progress, the printer must have advanced by at least `min_layers` layers or
`min_progress` in the same time (otherwise a long pause, a slow single layer or
the end of a print would look the same).
"""
from __future__ import annotations

import collections
import dataclasses as dc

import cv2
import numpy as np

from .config import GrowthCfg


@dc.dataclass
class GrowthState:
    t: float
    growth: float | None        # None until enough history
    relative: float | None      # growth / typical growth earlier in this print (relative mode)
    stalled: bool               # growth below threshold (and printer advancing, if known)
    layers_advanced: float | None
    progress_advanced: float | None


class GrowthMonitor:
    def __init__(self, cfg: GrowthCfg):
        self.cfg = cfg
        self.reset()

    def reset(self):
        self.samples: collections.deque = collections.deque()   # (t, small grey ROI image)
        self.statics: collections.deque = collections.deque()   # (t, static scene)
        self.printer: collections.deque = collections.deque()   # (t, layer, progress)
        self.history: list = []          # (t, growth, low) - low samples never enter the baseline
        self.raw_rel: collections.deque = collections.deque()    # (t, relative) for smoothing
        self._last_sample = -1e9

    def _small(self, img, roi):
        H, W = img.shape[:2]
        x0, y0, x1, y1 = roi
        crop = img[int(y0 * H):max(int(y1 * H), int(y0 * H) + 2), int(x0 * W):max(int(x1 * W), int(x0 * W) + 2)]
        g = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY) if crop.ndim == 3 else crop
        w = 160
        g = cv2.resize(g, (w, max(4, round(g.shape[0] * w / g.shape[1]))), interpolation=cv2.INTER_AREA)
        return cv2.GaussianBlur(g, (3, 3), 0)

    def update(self, t: float, img, roi, layer: float | None = None, progress: float | None = None) -> GrowthState:
        c = self.cfg
        horizon = c.compare_s + c.median_window_s + c.alert_after_s + 60
        if layer is not None or progress is not None:
            self.printer.append((t, layer, progress))
        while self.printer and self.printer[0][0] < t - horizon:
            self.printer.popleft()
        if t - self._last_sample >= c.sample_s:
            small = self._small(img, roi)
            if self.samples and self.samples[-1][1].shape != small.shape:
                self.reset()                          # ROI or camera changed
            self.samples.append((t, small))
            self._last_sample = t
            while self.samples and self.samples[0][0] < t - c.median_window_s:
                self.samples.popleft()
            if len(self.samples) >= c.min_samples:
                med = np.median(np.stack([s for _, s in self.samples]), axis=0).astype(np.float32)
                self.statics.append((t, med))
            while self.statics and self.statics[0][0] < t - horizon:
                self.statics.popleft()

        growth = None
        if self.statics and self.statics[-1][0] - self.statics[0][0] >= c.compare_s:
            t_now, now = self.statics[-1]
            past = next((s for ts, s in self.statics if ts >= t_now - c.compare_s - 1e-6), None)
            if past is not None and past.shape == now.shape:
                p = past - past.mean() + now.mean()        # brightness drift
                growth = float(np.abs(now - p).mean())

        relative = None
        if growth is not None and c.relative:
            # typical growth of this print: older than compare_s, and only from samples that
            # were not themselves stalled, so a clog cannot teach the baseline that zero is normal
            past = [g for tg, g, low in self.history if tg <= t - c.compare_s and not low]
            if len(past) >= 5 and t - self.history[0][0] >= c.min_history_s:
                base = float(np.median(past))
                relative = growth / base if base > 1e-6 else None
            if relative is not None and c.smooth_s > 0:
                # rolling median: traces of the moving head make single samples jumpy
                self.raw_rel.append((t, relative))
                while self.raw_rel and self.raw_rel[0][0] < t - c.smooth_s:
                    self.raw_rel.popleft()
                relative = float(np.median([r for _, r in self.raw_rel]))
        if growth is not None and (not self.history or self.history[-1][0] != t):
            low = relative is not None and relative < c.growth_threshold
            self.history.append((t, growth, low))

        layers_adv = progress_adv = None
        if self.printer:
            old = [x for x in self.printer if x[0] <= t - c.compare_s]
            if old:
                t0, l0, p0 = old[-1]
                _, l1, p1 = self.printer[-1]
                layers_adv = (l1 - l0) if (l0 is not None and l1 is not None) else None
                progress_adv = (p1 - p0) if (p0 is not None and p1 is not None) else None
        advancing = True
        if layers_adv is not None:
            advancing = layers_adv >= c.min_layers
        elif progress_adv is not None:
            advancing = progress_adv >= c.min_progress
        value = relative if c.relative else growth
        stalled = value is not None and value < c.growth_threshold and advancing
        return GrowthState(t, growth, relative, stalled, layers_adv, progress_adv)
