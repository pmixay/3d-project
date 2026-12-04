"""Camera acquisition.

Every source runs in its own thread and publishes into a single-slot
"latest frame" buffer. The consumer (the analyser) always takes the newest
frame; older ones are dropped and counted. This keeps memory bounded and
means slow inference can never build a backlog of stale frames.

Supported sources (CameraCfg.source):
  "0", "1", "/dev/video0"        USB / V4L2 camera
  "http://.../?action=stream"     MJPEG stream (Crowsnest / ustreamer / mjpg-streamer)
  "http://.../?action=snapshot"   single-JPEG URL, polled every snapshot_interval_s
  "/path/video.mp4"               video file replay (paced by the file's fps)
  "/path/dir/"                    directory of JPEG/PNG frames (paced by frames.csv t_s)
  "csi" / "csi:1"                 Raspberry Pi CSI ribbon camera (OV5647, IMX219, ...) read
                                  through rpicam-vid / libcamera-vid; number = camera index.
                                  The command line is built here from fixed arguments and
                                  validated numbers only: nothing user-supplied reaches it.

Cheap cameras: CameraCfg.average_frames > 1 averages the last N captured
frames before analysis (temporal denoising, see Camera.averaged).
"""
from __future__ import annotations

import collections
import csv
import dataclasses as dc
import glob
import logging
import os
import shutil
import subprocess
import threading
import time

import cv2
import numpy as np
import requests

from .config import CameraCfg

log = logging.getLogger("hercules.camera")


@dc.dataclass
class Frame:
    image: np.ndarray
    seq: int
    t_wall: float           # time.time() when the frame arrived
    t_media: float | None   # position in a replayed file (s), None for live sources
    label: str = ""         # e.g. replayed file name


class LatestFrame:
    def __init__(self):
        self._cond = threading.Condition()
        self._frame: Frame | None = None
        self._seq = 0
        self._taken_seq = 0
        self.dropped = 0

    def put(self, image: np.ndarray, t_media: float | None = None, label: str = "") -> None:
        with self._cond:
            self._seq += 1
            if self._frame is not None and self._frame.seq > self._taken_seq:
                self.dropped += 1
            self._frame = Frame(image, self._seq, time.time(), t_media, label)
            self._cond.notify_all()

    def get(self, newer_than: int = 0, timeout: float | None = None) -> Frame | None:
        with self._cond:
            if timeout:
                self._cond.wait_for(lambda: self._frame is not None and self._frame.seq > newer_than, timeout)
            f = self._frame
            if f is None or f.seq <= newer_than:
                return None
            self._taken_seq = max(self._taken_seq, f.seq)
            return f

    def peek(self) -> Frame | None:
        return self._frame


class Camera:
    """Owns the acquisition thread for one source; restart() swaps sources."""

    def __init__(self, cfg: CameraCfg):
        self.cfg = cfg
        self.buffer = LatestFrame()
        self.state = "stopped"          # connecting | online | stalled | offline | ended | stopped
        self.error = ""
        self.kind = ""
        self.resolution = (0, 0)
        self.fps = 0.0
        self.frames = 0
        self.reconnects = 0
        self.last_frame_wall = 0.0
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self._lock = threading.Lock()
        self._recent: collections.deque = collections.deque(maxlen=max(1, cfg.average_frames))
        self._proc: subprocess.Popen | None = None
        self.source_in_use = cfg.source       # what "auto" resolved to

    # ---- lifecycle -------------------------------------------------------
    def start(self) -> None:
        with self._lock:
            self._stop.clear()
            self.kind = source_kind(self.cfg.source)
            self.source_in_use = self.cfg.source
            self.state = "connecting"
            self._thread = threading.Thread(target=self._run, name="camera", daemon=True)
            self._thread.start()

    def stop(self) -> None:
        with self._lock:
            self._stop.set()
            t = self._thread
            proc = self._proc
        if proc and proc.poll() is None:
            proc.terminate()               # unblocks the reader thread
        if t:
            t.join(timeout=5)
        self.state = "stopped"

    def restart(self) -> None:
        self.stop()
        self.buffer = LatestFrame()
        self._recent = collections.deque(maxlen=max(1, self.cfg.average_frames))
        self.frames = 0
        self.fps = 0.0
        self.start()

    def averaged(self, frame: "Frame") -> np.ndarray:
        """Temporal denoising for cheap/noisy cameras: mean of the last
        `average_frames` captured frames of the same size.

        Sensor noise is independent between frames, so averaging N frames
        divides it by sqrt(N) without the spatial smoothing that made the
        network fire more (quality.py). Static parts (bed, print, spaghetti)
        stay sharp; the moving head ghosts, which is harmless because failures
        are judged over minutes, not single frames. Done once per analysis."""
        n = self.cfg.average_frames
        if n <= 1 or frame.t_media is not None:       # replays: frames are seconds apart
            return frame.image
        imgs = [im for im in list(self._recent)[-n:] if im.shape == frame.image.shape]
        if len(imgs) < 2:
            return frame.image
        acc = np.zeros(frame.image.shape, np.float32)
        for im in imgs:
            acc += im
        return (acc / len(imgs)).astype(np.uint8)

    def status(self) -> dict:
        age = time.time() - self.last_frame_wall if self.last_frame_wall else None
        state = self.state
        if state == "online" and age is not None and age > self.cfg.stale_after_s:
            state = "stalled"
        return {
            "state": state, "kind": self.kind, "source": self.cfg.source, "source_in_use": self.source_in_use,
            "error": self.error, "resolution": list(self.resolution),
            "fps": round(self.fps, 2), "frames": self.frames,
            "dropped": self.buffer.dropped, "reconnects": self.reconnects,
            "frame_age_s": None if age is None else round(age, 2),
        }

    # ---- internals -------------------------------------------------------
    def _publish(self, img: np.ndarray, t_media=None, label="") -> None:
        if img is None or img.size == 0:
            return
        rot = self.cfg.rotate
        if rot == 90:
            img = cv2.rotate(img, cv2.ROTATE_90_CLOCKWISE)
        elif rot == 180:
            img = cv2.rotate(img, cv2.ROTATE_180)
        elif rot == 270:
            img = cv2.rotate(img, cv2.ROTATE_90_COUNTERCLOCKWISE)
        now = time.time()
        if self.last_frame_wall:
            dt = now - self.last_frame_wall
            if dt > 0:
                inst = 1.0 / dt
                self.fps = inst if self.fps == 0 else 0.9 * self.fps + 0.1 * inst
        self.last_frame_wall = now
        self.frames += 1
        self.resolution = (img.shape[1], img.shape[0])
        if self.state != "online":
            log.info("camera online: %s %dx%d", self.cfg.source, img.shape[1], img.shape[0])
        self.state = "online"
        self.error = ""
        if self.cfg.average_frames > 1:
            if self._recent.maxlen != self.cfg.average_frames:
                self._recent = collections.deque(self._recent, maxlen=self.cfg.average_frames)
            self._recent.append(img)
        self.buffer.put(img, t_media, label)

    def _run(self) -> None:
        backoff = 1.0
        while not self._stop.is_set():
            try:
                if source_kind(self.cfg.source) == "auto":   # re-resolve on every (re)connect
                    self.source_in_use = resolve_source(self.cfg.source)
                    self.kind = source_kind(self.source_in_use)
                    log.info("camera.source auto -> %s", self.source_in_use)
                runner = {"usb": self._run_usb, "mjpeg": self._run_http, "http": self._run_http,
                          "video": self._run_video, "dir": self._run_dir, "csi": self._run_csi}[self.kind]
                finished = runner()
                if finished:          # replay reached the end and loop is off
                    self.state = "ended"
                    return
                backoff = 1.0
            except Exception as e:  # noqa: BLE001 - any source error -> reconnect
                self.error = f"{type(e).__name__}: {e}"
                log.warning("camera error (%s): %s", self.cfg.source, self.error)
            if self._stop.is_set():
                break
            self.state = "offline"
            self.reconnects += 1
            self._stop.wait(backoff)
            backoff = min(backoff * 2, self.cfg.reconnect_max_s)

    def _run_usb(self) -> bool:
        src = self.source_in_use
        dev = usb_device_arg(src)
        cap = cv2.VideoCapture(dev, cv2.CAP_V4L2) if os.name == "posix" else cv2.VideoCapture(dev)
        try:
            if not cap.isOpened():
                raise IOError(f"cannot open USB camera {src}")
            if self.cfg.fourcc:
                cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*self.cfg.fourcc))
            cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.cfg.width)
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.cfg.height)
            cap.set(cv2.CAP_PROP_FPS, self.cfg.fps)
            cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
            fails = 0
            while not self._stop.is_set():
                ok, img = cap.read()
                if not ok:
                    fails += 1
                    if fails > 10:
                        raise IOError("USB camera stopped delivering frames (unplugged?)")
                    time.sleep(0.1)
                    continue
                fails = 0
                self._publish(img)
        finally:
            cap.release()
        return False

    def _run_http(self) -> bool:
        url = self.cfg.source
        with requests.get(url, stream=True, timeout=(5, 10)) as r:
            r.raise_for_status()
            ctype = r.headers.get("Content-Type", "")
            if "multipart" in ctype:
                self.kind = "mjpeg"
                self._read_mjpeg(r)
                return False
            self.kind = "http"
            img = _decode(r.content)
        if img is None:
            raise IOError(f"URL did not return an image or MJPEG stream (Content-Type {ctype!r})")
        self._publish(img)
        sess = requests.Session()
        while not self._stop.wait(self.cfg.snapshot_interval_s):
            r = sess.get(url, timeout=(5, 10))
            r.raise_for_status()
            img = _decode(r.content)
            if img is None:
                raise IOError("snapshot URL returned undecodable data")
            self._publish(img)
        return False

    def _run_csi(self) -> bool:
        cmd = csi_command(self.cfg)          # fixed executable + validated numbers, no shell
        tail: collections.deque = collections.deque(maxlen=8)
        proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, bufsize=0)
        with self._lock:
            self._proc = proc

        def drain():                         # keep stderr from blocking; remember the last lines
            for line in iter(proc.stderr.readline, b""):
                tail.append(line.decode(errors="replace").strip())
        threading.Thread(target=drain, daemon=True).start()
        try:
            self._read_mjpeg_chunks(iter(lambda: proc.stdout.read(32768), b""), "CSI camera stream")
        except IOError as e:
            if self._stop.is_set():
                return False
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                pass
            msg = " | ".join(x for x in tail if x)[-300:]
            raise IOError(f"{e}; exit code {proc.returncode}; {msg or 'no stderr'}") from None
        finally:
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    proc.kill()
            with self._lock:
                self._proc = None
        return False

    def _read_mjpeg(self, r: requests.Response) -> None:
        self._read_mjpeg_chunks(r.iter_content(chunk_size=32768), "MJPEG stream")

    def _read_mjpeg_chunks(self, chunks, what: str) -> None:
        # Robust to boundary formats: find JPEG SOI/EOI markers in the byte stream.
        buf = b""
        for chunk in chunks:
            if self._stop.is_set():
                return
            buf += chunk
            while True:
                a = buf.find(b"\xff\xd8")
                if a < 0:
                    buf = buf[-1:]
                    break
                b = buf.find(b"\xff\xd9", a + 2)
                if b < 0:
                    buf = buf[a:]
                    if len(buf) > 20_000_000:
                        raise IOError("MJPEG frame larger than 20 MB, stream corrupt")
                    break
                img = _decode(buf[a:b + 2])
                buf = buf[b + 2:]
                if img is not None:
                    self._publish(img)
        raise IOError(f"{what} closed")

    def _run_video(self) -> bool:
        cap = cv2.VideoCapture(self.cfg.source)
        if not cap.isOpened():
            raise IOError(f"cannot open video {self.cfg.source}")
        fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
        try:
            while not self._stop.is_set():
                t0 = time.time()
                n = 0
                cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                while not self._stop.is_set():
                    ok, img = cap.read()
                    if not ok:
                        break
                    t_media = n / fps
                    self._publish(img, t_media, f"{os.path.basename(self.cfg.source)}#{n}")
                    n += 1
                    _pace(self._stop, t0, t_media, self.cfg.replay_speed)
                if not self.cfg.loop:
                    return True
        finally:
            cap.release()
        return False

    def _run_dir(self) -> bool:
        files, times = list_frames(self.cfg.source, self.cfg.replay_frame_interval_s)
        if not files:
            raise IOError(f"no images in {self.cfg.source}")
        while not self._stop.is_set():
            t0 = time.time()
            for f, t_media in zip(files, times):
                if self._stop.is_set():
                    return False
                img = cv2.imread(f)
                self._publish(img, t_media, os.path.basename(f))
                _pace(self._stop, t0, t_media, self.cfg.replay_speed)
            if not self.cfg.loop:
                return True
        return False


def _pace(stop: threading.Event, t0: float, t_media: float, speed: float) -> None:
    if speed and speed > 0:
        delay = t0 + t_media / speed - time.time()
        if delay > 0:
            stop.wait(delay)


def _decode(data: bytes):
    if not data:
        return None
    return cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)


CSI_TOOLS = ("rpicam-vid", "libcamera-vid")   # Raspberry Pi OS Bookworm+, Bullseye


def csi_command(cfg: CameraCfg) -> list[str]:
    """Command that streams a Raspberry Pi CSI camera as MJPEG to stdout.

    Only fixed arguments and validated integers: the camera source string can be
    changed from the dashboard, so it must never be able to inject a command."""
    idx = cfg.source.strip().partition(":")[2] or "0"
    if not idx.isdigit():
        raise IOError(f"invalid CSI camera index {idx!r}; use csi or csi:<number>")
    exe = next((shutil.which(t) for t in CSI_TOOLS if shutil.which(t)), None)
    if exe is None:
        raise IOError("CSI camera needs rpicam-vid or libcamera-vid: on Raspberry Pi OS run "
                      "'sudo apt install rpicam-apps'. Boards without a CSI port (BTT Pi, PCs) "
                      "cannot use ribbon-cable cameras.")
    w, h, fps = int(cfg.width), int(cfg.height), int(cfg.fps)
    return [exe, "--camera", str(int(idx)), "-t", "0", "-n", "--codec", "mjpeg", "--quality", "85",
            "--width", str(w), "--height", str(h), "--framerate", str(fps), "--flush", "-o", "-"]


def find_uvc_cameras(sys_root: str = "/sys/class/video4linux") -> list[str]:
    """USB (UVC) cameras, e.g. the Creality Nebula: /dev/videoN nodes whose driver is uvcvideo.

    Only node index 0 of each device is a picture stream (index 1 is UVC metadata).
    A Raspberry Pi also lists ISP / codec / CSI nodes here; their driver is not uvcvideo."""
    found = []
    if not os.path.isdir(sys_root):
        return found
    names = [n for n in os.listdir(sys_root) if n.startswith("video") and n[5:].isdigit()]
    for n in sorted(names, key=lambda x: int(x[5:])):
        d = os.path.join(sys_root, n)
        driver = os.path.basename(os.path.realpath(os.path.join(d, "device", "driver")))
        try:
            with open(os.path.join(d, "index")) as f:
                index = int(f.read().strip() or 0)
        except (OSError, ValueError):
            index = 0
        if driver == "uvcvideo" and index == 0:
            found.append("/dev/" + n)
    return found


def resolve_source(src: str, sys_root: str = "/sys/class/video4linux") -> str:
    """'auto' -> the first USB webcam, else the Raspberry Pi CSI camera; others unchanged."""
    if src.strip() != "auto":
        return src
    uvc = find_uvc_cameras(sys_root)
    if uvc:
        return uvc[0]
    if any(shutil.which(t) for t in CSI_TOOLS):
        return "csi"
    raise IOError("camera.source = auto: no USB webcam found (check the cable, 'v4l2-ctl --list-devices') "
                  "and no Raspberry Pi CSI camera tools installed")


def usb_device_arg(src: str) -> int | str:
    """Resolve a USB camera source ('4', '/dev/video4', or a /dev/v4l/by-id/... symlink)
    to its integer V4L2 index when possible (OpenCV 5's V4L2 backend rejects string paths)."""
    s = src.strip()
    if s.isdigit():
        return int(s)
    real = os.path.realpath(s)
    if real.startswith("/dev/video") and real[10:].isdigit():
        return int(real[10:])
    return s


def source_kind(src: str) -> str:
    s = src.strip()
    if s == "auto":
        return "auto"
    if s == "csi" or s.startswith("csi:"):
        return "csi"
    if s.isdigit() or s.startswith(("/dev/video", "/dev/v4l/")):
        return "usb"
    if s.startswith(("http://", "https://")):
        return "http"
    if os.path.isdir(s):
        return "dir"
    return "video"


def list_frames(directory: str, default_interval: float = 0.0):
    """Frames of a recorded session in order, with media timestamps (s).

    Uses frames.csv (file,t_s) written by our dataset/record tools when present,
    otherwise sorted file names spaced default_interval (or 1 s) apart.
    """
    meta = os.path.join(directory, "frames.csv")
    if os.path.exists(meta) and not default_interval:
        with open(meta) as f:
            rows = list(csv.DictReader(f))
        files = [os.path.join(directory, r["file"]) for r in rows]
        times = [float(r["t_s"]) for r in rows]
        keep = [i for i, p in enumerate(files) if os.path.exists(p)]
        return [files[i] for i in keep], [times[i] for i in keep]
    files = sorted(p for ext in ("jpg", "jpeg", "png")
                   for p in glob.glob(os.path.join(directory, f"*.{ext}")))
    step = default_interval or 1.0
    return files, [i * step for i in range(len(files))]
