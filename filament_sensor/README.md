# Filament sensor v2

Replaces the bare limit switch on the filament path. It still reports that the filament ran out, and it adds an encoder
wheel that measures how much filament really passes. Klipper compares that with what the extruder was told to feed and
pauses the print when they disagree, then names the likely cause.

**Status: designed and checked by calculation and simulation; not built or run on the printer yet.**

![The sensor without its lid](docs/img/open.jpg)

| Fault | How it is seen | Console message |
|---|---|---|
| Filament ran out | The microswitch opens. | `Filament runout` / `RUNOUT` |
| Filament stuck (tangled spool, pinched tube) | 10 mm fed with no signal from the wheel. | `JAM`, then `BLOCKED` |
| Nozzle clogged | Fully: as a jam. Partly: less than 60 % of the commanded filament passes over two 30 mm windows. | `JAM` / `LOW FLOW`, then `BLOCKED` / `PARTIAL CLOG` |
| Extruder fault (gears slip or are packed, lever loose, motor dead) | As a jam or low flow; in the self-test the filament moves neither back nor forward. | `EXTRUDER` |

After the pause the printer runs a self-test: 12 mm back, 12 mm forward, 12 mm more at 2 mm/s, watching the wheel.
A tangled spool and a fully clogged nozzle look the same to it (the filament goes back but not forward); the message
says to look at the spool first.

## Files

| Path | What it is |
|---|---|
| [`Hefest_filament_sensor_v2_assembly_RU.pdf`](Hefest_filament_sensor_v2_assembly_RU.pdf) | Assembly, wiring and setup manual, in Russian. |
| [`out/`](out) | Printable STL (already in print orientation, no supports) and STEP of `base`, `lid`, `wheel`, `arm`, `sled`, `bushing`. |
| [`cad/`](cad) | CadQuery source. `params.py` holds every dimension; `build.py` writes `out/`; `check_fit.py` checks overlaps, clearances, the swing of the arm, the travel of the switch and the way the sensor board goes in; `print_check.py` checks that nothing needs supports; `render.py` + `render.mjs` draw the pictures. |
| [`docs/`](docs) | `build_manual.py` + `print_pdf.mjs` build the manual from the pictures. |
| [`../klipper/extras/flow_guard.py`](../klipper/extras/flow_guard.py) | Klipper module `[flow_guard]`. |
| [`../klipper/extras/test_flow_guard.py`](../klipper/extras/test_flow_guard.py) | Its tests against a simulated printer (19 cases). |
| [`../klipper/flow_guard.cfg`](../klipper/flow_guard.cfg) | Its config, with install steps and a fallback on Klipper's own `[filament_motion_sensor]`. |

## Parts to buy

2 × 623ZZ bearing, 1 × FC-33 / FC-03 slot sensor module (LM393 "speed sensor", 5 mm slot), 1 × KW11-3Z microswitch with
a lever (the old one can be reused), a ballpoint-pen spring, 8 × M3×8, 1 × M3×16, 1 × M3 washer, PTFE tube 4×2 mm.

## How it works

- The filament runs in a V groove of a printed wheel on a bearing; a spring-loaded idler bearing presses it in.
  The wheel has 16 teeth that pass through the slot sensor: one signal change per 2.089 mm of filament.
- The microswitch sits on a sled set by one screw from outside, so switches with different levers fit.
- The sensor mounts on the frame. The filament must run in a PTFE tube fixed at both ends from the sensor to the
  print head; otherwise head moves pull filament through the wheel. `bushing.stl` holds the tube in the 10 mm filament
  hole of the head cover.
- Wiring on the SKR 3 EZ: switch C + NO to `E0DET` (GND, PC2; `switch_pin: ^!PC2`, so a broken wire reads "empty");
  module VCC / GND / OUT to `E1DET` (+5V, GND, PA0).

## What is and is not verified

- `check_fit.py`: no part cuts into another, clearances hold over the motion of the arm and the sled. `print_check.py`:
  all six parts print without supports.
- `test_flow_guard.py`: the module's logic against stand-ins for the Klipper objects it calls (the calls were read from
  Klipper v0.14.0, the version on the machine). It has **not** been loaded into a running Klipper.
- The sizes of the sensor module and of the switch are typical values, marked `[CHECK]` in `params.py`: measure the
  parts in hand before printing.
- Low-flow detection is deliberately conservative: the single-channel encoder counts retractions as movement.

## Rebuild

```
cd cad && python3 build.py && python3 check_fit.py && python3 print_check.py
cd ../../klipper/extras && python3 test_flow_guard.py
```
