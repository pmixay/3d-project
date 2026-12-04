# Laptop test report — Hercules AI + Creality Nebula (2026-12-04)

Tested on Arch Linux (`likikikpa`, 8 logical cores, 15,797 MB RAM) with the Creality Nebula camera (`CCX2F3298`, USB ID `a108:2231`) connected to the laptop and `tools/mock_moonraker.py` simulating the printer.

## 1. Setup
- **Python:** `3.14.10` in `ai/.venv` (`pip install -e ".[dev,datasets]"`)
- **Key wheels:** `onnxruntime 1.32.0`, `opencv-python-headless 5.1.0.95`
- **Model:** `models/obico-failure-5a6b1be1fa.onnx` (FP32, 192 MB, SHA-256 verified, `tta_flip = true`, load time `0.38 s`)
- **Tests (`pytest`):**
  - Before model download: `59 passed, 5 skipped` (`92.19 s`)
  - After model download: `61 passed, 3 skipped` (`76.87 s`)
  - After `laptop-test` fixes + new unit tests (`tests/test_camera.py`, `tests/test_config.py`): `64 passed, 3 skipped` (`77.23 s`)
- **System changes:** None (no `pacman` or `sudo` changes; ACL already granted `rw-` on `/dev/video4`).
- **Branch `laptop-test` code changes:**
  - `hercules/config.py`, `hercules/camera.py`, `hercules/__main__.py`: added validated `camera.rotate` (`0`/`90`/`180`/`270`) and `--rotate` CLI option (set to `180` in gitignored `config/hercules.local.toml`); documented in `config/hercules.toml`, `config/hercules.rpi.toml`, and `config/hercules.btt-pi.toml`.
  - `hercules/camera.py`: resolved `/dev/videoN` and `/dev/v4l/by-id/...` symlinks via `os.path.realpath` to integer index `N` in `usb_device_arg` / `Camera._run_usb` because OpenCV 5.1.0's V4L2 backend rejects string paths (`backend is generally available but can't be used to capture by name`).
  - `tests/test_camera.py`, `tests/test_config.py`: added unit tests for `camera.rotate` validation and frame rotation, `source_kind("/dev/v4l/...")`, and `usb_device_arg` symlink resolution.

## 2. Camera
- **Device node:** `/dev/video4` (`/dev/video5` metadata) — `CCX2F3298` (`a108:2231`).
- **Formats:** `MJPG` discrete `1920×1080`, `1280×960`, `1280×720`, `800×600`, `640×480`, `640×360` at 5–30 fps.
- **`check-camera` (`--source /dev/video4 --seconds 5 --rotate 180`):** `state: 'online'`, `1280×720`, `26` frames (`7.32 fps`), `0` reconnects. (10 s run with `--source 4`: `65` frames, `7.51 fps`, `0` reconnects.)
- **Image quality (`/tmp/nebula.jpg`):** colour (`mean_sat = 64.9`, `chroma_diff = 33.8`), brightness `80.1`, sharpness `557.2`, `noise_sigma = 1.74`, no quality flags; orientation verified on dashboard at `http://localhost:8090`.
- **Auto night mode (IR):** `v4l2-ctl --list-ctrls-menus` exposes no standard V4L2 IR/night-mode control (only a vendor UVC Extension Unit `bUnitID 6`, `{41769ea2-04de-e347-8b2b-f4341aff003b}`). Keeping the bed well lit prevents IR mode activation.

## 3. Live scenes 1–5

| Scene | Max frame `p` | Max decision score | Warning (time) | Pause (time) | Notes |
| :--- | ---: | ---: | :--- | :--- | :--- |
| 1. Normal scene (3.3 min, 65 steps) | 0.0803 | 0.0039 | No | No | All `ok`, 0 incidents |
| 2. Wire (substitute for filament, 3.6 min, 73 steps) | 0.0000 | 0.0010 | No | No | Wire does not resemble spaghetti; thresholds unchanged |
| 3. Spaghetti photo (`/tmp/spaghetti_test.jpg` on screen) | 1.1624 (`max_conf 0.48`) | 0.4665 | Yes (33.0 s after 1st positive frame, Incident #2) | No | `M117` sent to mock Moonraker; camera moved before reaching critical `0.665`; incident auto-closed after decay |
| 4. Region of interest (ROI) | — | — | — | — | Not verified |
| 5a. Start check — clear bed (`16:21:01`) | 0.0000 | — | Pass | No | Reference saved & learned (`references: 1 -> 2`) |
| 5b. Start check — object in view (`16:21:32`) | 0.0000 | — | Warn (Incident #4) | No | 1 object detected (largest 1.0% of region); `M117` sent (expected under `objects_action = "warn"`) |
| 5c. Start check — spaghetti photo (`16:23:24`) | 0.0000 (`spaghetti_p`) | — | Warn (Incident #5) | No (did not block) | 6 objects detected (largest 37.6%, 50.3% changed), `spaghetti_p = 0.0 < 1.5` |
| Bonus: USB disconnect / reconnect | — | — | Yes (`camera_offline`, Incident #1) | No | Auto-reconnected (`offline -> online`) and closed Incident #1 after re-plug |

## 4. Load (FP32 + `tta_flip = true`, 3 s interval)
- **RAM:** `546.6–637.0 MB` (`/api/status`), `564,668–652,328 KB` RSS (`ps -o rss`)
- **CPU:** `40.5–45.9%` of 1 core (`ps -o pcpu`, 8 logical cores)
- **Analysis duration:** `174–212 ms` mean full analysis (`240–256 ms` inference mean, `337–349 ms` p95)

## 5. Problems encountered
1. `/dev/video4` initially busy (`VIDIOC_S_FMT: failed: Device or resource busy`): held by `ffplay` (PID 77335); resolved once closed.
2. OpenCV 5.1.0 V4L2 failed on string `/dev/video4` (`VIDEOIO(V4L2): backend is generally available but can't be used to capture by name`); fixed in `hercules/camera.py`.
3. Camera image inverted 180°; fixed with `camera.rotate = 180`.
4. Intermittent USB disconnect (`failed VIDIOC_REQBUFS: errno=19 (No such device)`) when cable moved; Hercules recovered automatically after re-plug.

## 6. Not verified
- Step 4 offline Zenodo replay (`tools/demo.sh`) and verified auto-pause (`print_stats.state == paused`) — skipped per user request.
- Live auto-pause reaching `critical` (`score >= 0.665`) in Scene 3.
- Real filament spaghetti tangle in Scene 2 and Start Check `block` (`spaghetti_p >= 1.5`) on real spaghetti.
- Scene 4 (ROI in Settings).
- INT8 quantization/benchmark (`tools/build_int8.sh`).
- Step 6 (real printer Moonraker read-only check).
