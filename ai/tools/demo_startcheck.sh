#!/usr/bin/env bash
# Start-check demo: the previous print failed and left a spaghetti nest on the bed.
# A new print is started on the simulated printer; the start check must block it.
#
#   ./tools/demo_startcheck.sh            # then open http://localhost:8090
#
# Uses a real recording: the empty-bed reference comes from the start of a print,
# the "bed now" frames from the end of the same camera's failed print.
set -euo pipefail
cd "$(dirname "$0")/.."
PY="${PYTHON:-$( [ -x .venv/bin/python ] && echo .venv/bin/python || echo python3 )}"
SESSION="${1:-data/zenodo_fffqc/test_extrusion_error_print_camera2}"
[ -d "$SESSION" ] || { echo "missing $SESSION - run: $PY datasets/fetch_zenodo_fffqc.py"; exit 1; }
STATE=state-demo-startcheck
rm -rf "$STATE" && mkdir -p "$STATE/leftover"

$PY - "$SESSION" "$STATE" <<'EOF'
import csv, glob, os, sys
import cv2
sys.path.insert(0, ".")
from hercules.startcheck import ReferenceStore, median_frame
session, state = sys.argv[1], sys.argv[2]
files = sorted(glob.glob(os.path.join(session, "frame_*.jpg")))
ref = median_frame([cv2.imread(f) for f in files[:5]])            # clean bed at the start of a print
ReferenceStore(state).save(ref, [0.0, 0.0, 1.0, 1.0])
with open(os.path.join(state, "leftover", "frames.csv"), "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["index", "file", "t_s"])
    for i, src in enumerate(files[-40:]):                         # the spaghetti nest left behind
        name = f"frame_{i:06d}.jpg"
        os.symlink(os.path.abspath(src), os.path.join(state, "leftover", name))
        w.writerow([i, name, i * 1.0])
print("reference saved, leftover frames ready")
EOF

$PY tools/mock_moonraker.py --port 7125 &
MOCK=$!
trap 'kill $MOCK 2>/dev/null' EXIT
sleep 1
( sleep 12; echo ">>> starting a new print on the simulated printer"; \
  curl -s -X POST "http://127.0.0.1:7125/mock/start?filename=next_part.gcode&duration_s=3600" >/dev/null ) &
HERCULES_STATE_DIR="$STATE" \
HERCULES_CAMERA__SOURCE="$STATE/leftover" HERCULES_CAMERA__LOOP=true HERCULES_CAMERA__REPLAY_SPEED=1 \
HERCULES_MOONRAKER__URL=http://127.0.0.1:7125 \
HERCULES_ACTIONS__PAUSE_POLICY=auto \
HERCULES_DECISION__WARMUP_S=600 \
  $PY -m hercules --config config/hercules.toml run
