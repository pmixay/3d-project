# Hercules AI — print failure monitor

The camera subsystem of the Hefest / Hercules printer rebuild (owner: Голубев Павел). It watches the print through a camera and runs a neural network on the frames. On the Hefest printer it runs on the **BTT Pi** itself, next to Klipper, with a Creality Nebula USB camera (since 01.12.2026, [measured](#running-on-the-btt-pi-itself)); it was designed for a separate **Raspberry Pi** with a CSI ribbon camera and supports that setup as before. A temporal decision engine sits between the network and the alerts, so it only raises an incident when a failure is persistent. It shows everything on a local dashboard and can pause the print through Moonraker. Klipper keeps full control of the printer. This process can only **pause**: it never resumes, cancels, heats or moves anything.

Everything runs locally: no cloud service, account or subscription is needed.

| Document | Contents |
| :--- | :--- |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | Pipeline diagram, design decisions, Obico vs. own pipeline, what is ours and what is third-party |
| [docs/RESEARCH.md](docs/RESEARCH.md) | Models, datasets, licences, camera compatibility (Creality Nebula) |
| [docs/EVALUATION.md](docs/EVALUATION.md) | **Measured** detection quality, false alarms per hour, latency, inference interval and hardware benchmarks |
| [docs/RASPBERRY_PI.md](docs/RASPBERRY_PI.md) | Separate Raspberry Pi + CSI camera (the original target setup) — hardware, camera check, install, Pi defaults, how to measure the Pi |
| [docs/DEMO.md](docs/DEMO.md) | Step-by-step competition demonstration (December 3, 2026) |
| [docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md) | Camera, Moonraker, performance and service problems |

## What it detects (and what it does not)

| Category | Status | Evidence |
| :--- | :--- | :--- |
| Spaghetti / filament mess / extrusion into the air | **Supported** | 3/3 recorded spaghetti failures detected, 1–4 min after the first loose strand; 0 false alarms in 5.4 h of normal printing (one public dataset, another printer; 95 % upper bound 0.56 false alarms/h) ([EVALUATION](docs/EVALUATION.md)) |
| Camera offline / stream unavailable / stalled | **Supported** | automated tests (USB, MJPEG, snapshot, reconnect) |
| Frozen image, covered lens, unusable lighting, heavy sensor noise | **Supported** | automated tests; noise flag: 0/340 clean vs 87/87 noisy real frames flagged |
| **Start check: leftover spaghetti on the bed** before a print | **Supported, blocks the print** | 9/9 leftover nests blocked, 0/18 clear beds blocked (EVALUATION § 10) |
| **Start check: leftover part / forgotten object** before a print | **Supported, warns** (can be set to block) | objects ≥ ~2 cm found 108/108 on an unchanged scene; dark-on-dark and smaller objects missed; false warnings must be checked on our printer (EVALUATION § 10) |
| **Nozzle clog / filament out** ("the print stops growing") | **Supported** | 25/25 simulated clogs detected after ~8.6 min, 0 false alarms in 5.4 h (EVALUATION § 11) |
| Nozzle clumping / blob on the nozzle | Partly: through the spaghetti detector and the clog detector | **not validated**, no public data (EVALUATION § 12) |
| Part detached from the bed | Partly: only once the loose part produces visible mess | not separately validated, no labelled data |
| Layer shift, warping, under-extrusion (partial clog), first-layer defects | **Not supported** | 0/3 recorded layer shifts alerted (max. score 0.30 < warning 0.38); the network was not trained for these classes (see EVALUATION) |

We do not claim a defect class unless a measurement supports it.

## Quick start (offline, no printer needed)

```bash
cd ai
python3 -m venv .venv && . .venv/bin/activate
pip install -e ".[dev,datasets]"
python -m hercules download-model                       # 192 MB, SHA-256 verified
python datasets/fetch_zenodo_fffqc.py --kinds extrusion_error_print --cams camera2   # one recorded failing print
python tools/mock_moonraker.py --start-print demo.gcode &                           # simulated printer on :7125
HERCULES_CAMERA__SOURCE=data/zenodo_fffqc/test_extrusion_error_print_camera2 \
HERCULES_CAMERA__REPLAY_SPEED=10 HERCULES_PIPELINE__INTERVAL_S=0.3 \
HERCULES_MOONRAKER__URL=http://127.0.0.1:7125 python -m hercules run
# open http://localhost:8090
```

For replays the decision engine runs on the **recording's clock**, so the 10× replay makes the same decisions at the same points of the print as real time would. 0.3 s of wall time at 10× is 3 s of print time, the default interval.

## Install

The Hefest printer has no separate Raspberry Pi: the monitor is installed on the BTT Pi, see [Running on the BTT Pi itself](#running-on-the-btt-pi-itself). The setup below is the one the monitor was designed for.

### Separate Raspberry Pi with a CSI camera (the original target)

```
CSI camera ──ribbon──► Raspberry Pi (Hercules AI + dashboard) ──LAN──► BTT Pi (Moonraker → Klipper)
```
The BTT Pi has no CSI connector, and running the network on the Klipper host would compete with Klipper. A separate Raspberry Pi takes the camera and the AI load. Step-by-step guide, Pi defaults and the (still missing) Pi measurements: **[docs/RASPBERRY_PI.md](docs/RASPBERRY_PI.md)**.

```bash
git clone https://github.com/pmixay/3d-project && cd 3d-project/ai
./deploy/install.sh               # 64-bit check, rpicam-apps, venv, model, Pi config preset, systemd service
nano config/hercules.local.toml   # moonraker.url = "http://<btt-pi-ip>:7125"
sudo systemctl restart hercules
journalctl -u hercules -f         # logs (also state/logs/hercules.log, rotated)
```

Our Pi has **1 GB RAM**, so the Pi preset uses the **INT8 model**. It measured 268 MB instead of 433 MB and ran 2.25× faster, with the same detections and no false alarms, but warns 12–48 s later (EVALUATION § 7). Building it needs ~1.2 GB, so build it once on the laptop and copy it:
```bash
./tools/build_int8.sh             # on the laptop, inside 3d-project/ai
scp models/obico-failure-int8-qdq.onnx <user>@<raspberry-pi-ip>:3d-project/ai/models/
```
Until the file is there, the Pi runs the full FP32 model as a fallback, shown in the dashboard as "model FP32 (fallback)".

The service restarts automatically after a crash (`Restart=always`). It runs at low CPU priority (`Nice=10`, `CPUWeight=20`) with a memory cap. Hardware requirements are in [EVALUATION § hardware](docs/EVALUATION.md#hardware-requirements).

### Other camera sources

| `camera.source` | Camera |
| :--- | :--- |
| `csi`, `csi:1` | Raspberry Pi CSI ribbon camera (OV5647, IMX219, IMX708, …) through `rpicam-vid` |
| `/dev/video0` or `0` | USB webcam (UVC) on the computer running Hercules |
| `http://<host>/webcam/?action=snapshot` | Crowsnest/ustreamer on another machine, one JPEG per analysis |
| `http://<host>/webcam/?action=stream` | the same as an MJPEG stream (smoother live view, more bandwidth) |
| a video file or a folder of frames | offline replay for tests and the demo |

Any other Linux computer (x86 PC, laptop) works the same way with a USB or network camera; the installer then uses `config/hercules.toml`.

### Cheap / low-quality cameras

Small CSI modules with M12 lenses are noisy in dim light, and noise caused false alarms in testing. In order of measured effect (EVALUATION § 5c):
1. **Draw the region of interest around the bed** (dashboard → Settings → Region of interest). In every simulated noisy or cheap-camera condition, this removed all false alarms, which came from background clutter. In the default crop mode it also speeds up detection on distant views, because the print fills more of the network's input.
2. **Resolution: 1280×720, at least 640×480.** At 320×180, detection dropped to 1 of 3 failures.
3. **Light the bed** (a 24 V LED strip is planned, not installed yet).
4. If the picture is still grainy, set `camera.average_frames = 4`. It averages the last 4 frames before each analysis, which recovered detection under strong noise (2/3 → 3/3).

These results come from simulated degradations of another printer's footage. Record a normal print with our own module to confirm them.

### Running on the BTT Pi itself

This is how the monitor runs on the Hefest printer since 01.12.2026. There is no separate Raspberry Pi: Hercules is installed on the BTT Pi v1.2 (`~/3d-project/ai`, service `hercules`, dashboard on port 8090), next to Klipper, with the Creality Nebula camera on a USB port of the BTT Pi. The board has 4 Cortex-A53 cores and 969 MB of RAM, shared with Klipper, so the monitor is limited:

| Setting | Raspberry Pi preset | BTT Pi | Why |
| :--- | :--- | :--- | :--- |
| `moonraker.url` | `http://<btt-pi-ip>:7125` | `http://127.0.0.1:7125` | same board |
| `detector.threads` | 3 | **2** | two cores stay free for Klipper |
| `actions.pause_policy` | `auto` | **`confirm`** | for the first supervised live tests |
| systemd drop-in | none | `CPUQuota=200%`, `Nice=15`, `MemoryHigh=500M`, `MemoryMax=600M`, `OOMScoreAdjust=800` | the unit's `MemoryMax=1500M` is more than the board has; with the drop-in the kernel stops Hercules before Klipper |

`tta_flip = true` and `interval_s = 12` are unchanged. The settings are in [`config/hercules.btt-pi.toml`](config/hercules.btt-pi.toml), the limits in [`deploy/10-btt-pi-limits.conf`](deploy/10-btt-pi-limits.conf):

```bash
./deploy/install.sh
cp config/hercules.btt-pi.toml config/hercules.local.toml
sudo mkdir -p /etc/systemd/system/hercules.service.d
sudo cp deploy/10-btt-pi-limits.conf /etc/systemd/system/hercules.service.d/
sudo systemctl daemon-reload && sudo systemctl restart hercules
```
The INT8 model is built on a PC and copied, as for a Raspberry Pi (above).

**Measured on the BTT Pi** ([`docs/results/benchmark_btt-pi.json`](docs/results/benchmark_btt-pi.json)). One network pass without TTA, median / p95:

| Model | 1 thread | 2 threads | 3 threads | 4 threads | Process RAM | Load time |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| FP32 | 7.90 / 8.15 s | 4.21 / 4.37 s | 2.96 / 3.23 s | 2.47 / 3.54 s | 389 MB | 9.2–9.7 s |
| INT8 (QDQ) | 4.45 / 4.74 s | 2.51 / 3.21 s | 2.20 / 2.95 s | 1.86 / 3.03 s | 294 MB | 1.3 s |
| OpenCV DNN, FP32 | — | — | — | 5.43 / 7.04 s | 350 MB | 11.4 s |

- **The configuration in use** (INT8, 2 threads, TTA on): a full analysis took 4.86 s median, 4.87 s p95 and 4.92 s at most over 13 frames, with the process at 280 MB. That is well inside the 12 s interval.
- **Sustained load** (the benchmark's default: FP32, 4 threads, no TTA): 18 % of the machine at a 12 s interval, 27 % at 6 s, 45 % at 3 s; peak process RAM 352 MB.
- **Resolution makes no difference:** 640×360, 1280×720 and 1920×1080 gave 2.50, 2.52 and 2.50 s per step.
- **Temperature:** 58–59 °C under full load, 42–45 °C idle. Throttling was not measured: `vcgencmd` does not exist on this board.
- **Tests on the BTT Pi:** 59 passed, 5 skipped (the FP32 model was not on the board at the time).

**Not measured yet:** Klipper's timing while the monitor analyses during a real print. Watch for `Timer too close` and other MCU errors on the first print; the fallback is `interval_s = 20` or `threads = 1`. Also still to do: mount and aim the camera, draw the region of interest, save the empty-bed reference, and run the supervised live tests.

## Configuration

`config/hercules.toml` documents every key. The order of precedence is: the file, then environment variables `HERCULES_<SECTION>__<KEY>` (for example `HERCULES_MOONRAKER__URL`), then dashboard edits, which are saved to `state/settings.json`. The keys that matter most:

| Key | Default | Meaning |
| :--- | :--- | :--- |
| `pipeline.interval_s` | 3.0 | seconds between analyses (measured trade-off in EVALUATION) |
| `pipeline.monitor_when` | printing | analyse only while Moonraker reports `printing`; `always` for demos |
| `pipeline.roi` | full frame | `[x0,y0,x1,y1]` 0..1: boxes outside are ignored (set it in the dashboard by dragging) |
| `decision.warn_threshold` | 0.38 | warning level of the decision score (critical = × `critical_factor` 1.75) |
| `decision.min_positive_frames` | 3 | evidence gate: frames with p ≥ 0.2 within 120 s needed to alert |
| `actions.pause_policy` | **auto** | `auto` (pause, verified) / `confirm` (dashboard button) / `notify` (alert only) |

**Automatic pausing is on by default.** On a confirmed failure the print is paused through Moonraker and the pause is verified. The detection numbers come from another printer, so watch the first prints on yours: a false alarm only pauses the print, and you resume it from Mainsail. If false alarms occur, switch to `confirm` or `notify` in the dashboard and record the session for evaluation. The AI never resumes a print. If this service stops, the printer simply carries on under Klipper's own protections: thermal runaway, heater limits and emergency stop do not depend on it.

**Network security.** The dashboard is meant for the workshop LAN. Anyone who can reach port 8090 can see the camera and, unless `web.auth_token` is set, change settings or press Pause. On a shared network, set `auth_token` (state-changing requests then need the `X-Hercules-Token` header; the dashboard asks for it once). Never expose the port to the internet. The service needs only *outgoing* access to Moonraker and the camera.

## Repository layout

```
ai/
  hercules/            the application (Python package)
    camera.py          CSI (rpicam-vid) / USB / MJPEG / snapshot / video / frame-folder sources, reconnect,
                       bounded buffer, temporal frame averaging
    quality.py         frame validation: dark, overexposed, noise, blur, duplicate, frozen, obstructed
    detector.py        ONNX Runtime / OpenCV DNN wrapper for the Obico model, ROI, ignore zones
    temporal.py        time-normalised decision engine, evidence gate, hysteresis
    pipeline.py        Analyzer: the single code path for live and offline runs
    monitor.py         orchestration, incidents, actions, camera-health incidents
    moonraker.py       printer state, verified pause, on-printer notification
    incidents.py       SQLite log, evidence images, HTML/JSON reports
    web.py, static/    dashboard
  tools/               mock_moonraker, evaluate, score_sessions, benchmark, quantize_model, contact_sheet
  datasets/            dataset fetcher + our onset labels (labels/sessions.json)
  tests/               pytest suite (44 tests, offline)
  deploy/              install.sh, systemd unit
  docs/                architecture, research, evaluation, demo, troubleshooting
```

## Tests

```bash
pip install -e ".[dev]" && python -m pytest -q
```
The suite covers camera sources (including disconnect and reconnect), frame validation, the decision engine, detector post-processing (parity with Obico's reference code), Moonraker outages and recovery, the verified pause, the configuration, and end-to-end runs: monitor + mock printer + dashboard API under all three pause policies.

## Licences

Our code in `ai/` is published as part of this repository. The detector weights belong to the **Obico** project (AGPL-3.0). They are downloaded at install time and not stored in this repository. If you distribute a modified network service built on them, the AGPL obligations apply; see [RESEARCH § licences](docs/RESEARCH.md#5-licences). The evaluation frames are CC-BY-4.0 (Zenodo record 18628777) and are also downloaded on demand, not redistributed.
