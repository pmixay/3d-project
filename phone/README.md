# Hefest phone app

Android app for the Hefest printer. It talks to Klipper through Moonraker and to the
Hercules AI camera (`ai/hercules`) over the local network. There is no cloud and no account.

## What it does

- **Home:** the Hefest render with nozzle and bed temperatures, the current print
  (progress, layer, elapsed and remaining time, pause, stop), the live camera, the AI
  guard status and control cards for every part of the machine.
- **Control sheets:** nozzle (presets, extrude and retract), heatbed, part fan,
  speed (M220), the two LED strips, and motion (jog X/Y/Z, home, motors off,
  emergency stop).
- **Camera:** full screen MJPEG from Hercules with pinch zoom. AI view (the guard's
  annotated stream) or plain view (raw snapshots). Light toggle, save photo.
- **AI guard:** switch monitoring on and off, risk bar, camera health, the start check
  with its last photo, saving an empty bed reference, and the list of incidents with
  their evidence frames. "Pause print" and "False alarm" act on an open incident.
- **Files:** G-code on the printer with slicer thumbnails, time and filament, and start.
- **Settings:** address, ports, optional Hercules token, and a Wi-Fi scan that finds
  Moonraker on the local /24 network.

Limits follow `klipper/printer.cfg`: nozzle up to 280 °C (Klipper max 290), bed up to
110 °C (max 120), extrusion only above 170 °C and never during a print.

## Endpoints used

| Service | Port | Calls |
| :--- | ---: | :--- |
| Moonraker | 7125 | `/server/info`, `/printer/objects/query`, `/printer/gcode/script`, `/printer/print/*`, `/printer/emergency_stop`, `/printer/firmware_restart`, `/server/files/list`, `/server/files/metadata`, thumbnails |
| Hercules | 8090 | `/api/status`, `/api/incidents`, `/api/incidents/<id>/dismiss` and `/pause`, `/api/monitoring`, `/api/start_check/run` and `/reference`, `/stream.mjpg`, `/snapshot.jpg`, evidence and last check images |

Moonraker accepts the phone because `moonraker.conf` trusts private networks. If Hercules
is started with a token, enter it in Settings; the app sends it as `X-Hercules-Token`.

## Build

JDK 17 and Android SDK 34. Create `local.properties` with `sdk.dir=...`, then:

```bash
./gradlew testDebugUnitTest      # parser, G-code and MJPEG tests
./gradlew assembleRelease        # app/build/outputs/apk/release/app-release.apk
```

The release build is minified and signed with the debug key, so it installs directly.
Package `com.hefest.app`, minSdk 26. English and Russian.

Renders in `app/src/main/res/drawable-nodpi` come from `model/out` through
`model/tools/render.mjs` (a black and a white pass give the alpha channel).
