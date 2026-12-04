# Hefest — a new 3D printer on the frame of an Imprinta Hercules H18

Technical plan for the Hefest project: an Imprinta Hercules H18 (2018) rebuilt with new electronics, a new print head and Klipper firmware.

- **Base platform:** Imprinta Hercules H18 (2018) — rigid steel enclosure, linear rails on X and Y, cantilevered bed on Z.
- **Firmware and control:** Klipper, with the host running on a BigTreeTech BTT Pi v1.2 single-board computer. The printer was moved from Marlin to Klipper.
- **Goal:** bring print accuracy, speed and automation close to the level of Bambu Lab printers.
- **New electronics:** BigTreeTech SKR 3 EZ mainboard (bought as a kit with 5 EZ2209 drivers) + BIGTREETECH EBB42 GEN2 V1.0 toolhead board.
- **State on the machine (02.12.2026):** the boards are flashed and Klipper runs; what was found during the bring-up, and where the machine differs from this plan, is in [`klipper/README.md`](klipper/README.md).

## Cost of the rebuild

All components, prices and order numbers are in one spreadsheet, [`Hefest_komplektuyushchie.xlsx`](Hefest_komplektuyushchie.xlsx) (in Russian). It replaces every component table that used to be in this repository.

| Stage | What it covers | Total |
| :--- | :--- | ---: |
| Stage 1 | Hotend, extruder, power supply, part cooling | 6 121 ₽ |
| Stage 2 | Mainboard with 5 drivers, toolhead board, bed probe, nozzle, nozzle cleaning, hotend fan, camera | 13 465 ₽ |
| **Total** | | **19 586 ₽** |

- **Stage 2:** 11 865 ₽ is what was actually paid (five orders of November 10, 2026, delivery November 22–24, plus the hotend fan). The camera is counted at 1 600 ₽; the spreadsheet still lists it as to be bought, although the team has it now.
- **Stage 1:** the spreadsheet holds the actual purchase prices: hotend 2 571 ₽, extruder motor 719 ₽, 5015 blower 279 ₽. The LED strip is not installed and is not counted.
- The BTT Pi board and the new belts are counted at zero cost.

## Team

Team name: **«Печатники»**. Captain: Курышев Андрей Валерьевич. All members study at Университетский лицей № 1523 предуниверситария НИЯУ МИФИ.

| Member | Role |
| :--- | :--- |
| Ляхов Еремей Константинович | Electronics: modernised the electronics and moved the printer to Klipper. |
| Курышев Андрей Валерьевич (captain) | Design engineer: designed the print head and the part-cooling system. |
| Ворновский Илья Андреевич | Assembly: assembled the printer and implemented bed calibration and nozzle cleaning. |
| Голубев Павел Александрович | Computer vision: developed the computer-vision system, so the printer sees defects itself and stops the print. |
| Кузнецов Пётр Алексеевич | Purchasing: bought the components and helped with the programming. |

## Repository contents

| File | What it is |
| :--- | :--- |
| `Hefest_komplektuyushchie.xlsx` | The single list of components with prices, status and order numbers, split into two stages, with totals (in Russian). |
| `Hefest_Spec_and_Plan-v3.docx` | Upgrade plan (v3): architecture of the new boards and notes from photos of the build. |
| `model/` | Parametric CadQuery model of the whole printer (`printer.py`, dimensions in `params.py`), exported to STEP / GLB / STL in `model/out/`, with renders and the list of components seen on the machine (`COMPONENTS.md`). The GLB carries the Hefest head on the X carriage. Only the outer size and build volume are published figures; the rest is measured on photos. |
| `head/` | Explanatory note for the Hefest print head (in Russian): why each part and component is needed, the toolhead board on the side wall of the frame, the MicroProbe mount, the head cover and the current budget of the head cable. `head/v3/` holds the printable parts and the CadQuery scripts that build them. |
| `klipper/` | **Klipper on the machine:** the state of the bring-up of 30.11 – 02.12.2026 ([`klipper/README.md`](klipper/README.md)), `printer.cfg`, `moonraker.conf`, the BTT Pi system changes and the firmware builds for the SKR 3 EZ and the EBB42 GEN2. |
| `mainboard/` | Sizes and mounting holes of the MKS Gen V1.4 and the SKR 3 EZ, and a printed adapter frame that puts the SKR 3 EZ on the standoffs of the old board ([`mainboard/README.md`](mainboard/README.md)). |
| `submission/` | Application for the "3D Profi" championship: presentation and project description (in Russian). |
| `ai/` | **Hercules AI** — the camera subsystem: print failure detection with a pretrained neural network, our temporal decision engine, Moonraker integration (verified pause), local web dashboard, evaluation on recorded prints. See [`ai/README.md`](ai/README.md). |
| `phone/` | **Hefest Android app:** printer control over Moonraker on the home Wi-Fi (temperatures, fans, light, speed, motion, files, print start/pause/stop) with our own printer and head renders, plus the Hercules AI camera (live view, guard status, start check, incidents). See [`phone/README.md`](phone/README.md). |

---

## 1. What is kept and what is new

**Kept from the Hercules H18:** steel frame, X and Y rails, Z axis, bed with its 4 mm borosilicate glass on clips, `NEMA17` axis motors, the display with encoder (`EXP1` and `EXP2` ribbon cables) and the green fuse board in the electronics tray.

**New:**

1. **Hotend:** TriangleLab CHC Pro (24 V, 115 W ceramic PTC heater, stock NTC 100K thermistor `ATC Semitec 104NT-4`, up to 300 °C) with a TriangleLab Volcano NCB nozzle.
2. **Feeder:** printed `K3D Minifeeder` extruder + `NEMA14` 36 mm stepper (round pancake, 10T gear, 98 g) + BMG gear set (50:10 reduction, 5:1 ratio).
3. **Electronics:** SKR 3 EZ mainboard with `EZ2209` drivers, EBB42 GEN2 toolhead board (extruder driver and accelerometer on board), BTT Pi v1.2 host.
4. **Cooling:** one 24 V `5015` blower for the part and a `3010` fan for the hotend heatsink.
5. **Power:** `MeanWell LRS-350-24` power supply (24 V, 350 W). The stock printer ran on 12 V; the rebuild moves it to 24 V. Chamber lighting is not installed; the config keeps the `FAN0` and `FAN1` ports of the mainboard for two 24 V LED strips.
6. **Belts:** the GT2 belts on X and Y are replaced with new ones.
7. **Bed probe and nozzle cleaning:** BIQU MicroProbe V2 and silicone wiper brushes.
8. **Camera:** Creality Nebula Camera (model NC01) for machine-learning defect detection — see section 4.3.
9. **Filament sensor:** today a switch sensor on the `E0DET` port of the mainboard; it pauses the print when the filament runs out. Its replacement is designed in [`filament_sensor/`](filament_sensor/): the same switch plus an encoder wheel, which also catches a stuck filament, a clogged nozzle and an extruder that does not feed. Not built yet.

Standoffs for the toolhead board are not bought: a team member already has them.

---

## 3. Engineering rationale

### 3.1. Why the old `MKS Gen v1.4` has to be replaced

1. **Step rate limit.** The `MKS Gen v1.4` uses an 8-bit `ATmega2560` at 16 MHz with 8 KB of RAM. Under Klipper its ceiling with three or more motors running is about 99 000 steps/s.
   - The machine is an H-bot: both motors run for any X or Y move (160 steps/mm per motor at 1/32 microstepping).
   - The peak load comes from the geared `K3D Minifeeder` (5:1): feeding 1 mm of filament takes 705.5 steps at 1/16 microstepping or 1 411 steps at 1/32. On sharp corners, with Pressure Advance moving at 100 mm/s, the extruder motor alone asks for 70 550 – 141 100 steps/s.
   - The `ATmega2560` is flooded with interrupts and aborts the print with `MCU 'mcu' shutdown: Rescheduled timer in the past`.
2. **Narrow link and micro-stutters.** The USB-UART link (250 000 baud) and the tiny RAM buffer cannot keep up with the command stream when printing arcs with Input Shaper enabled, causing `Timer too close` errors and blobs on curves.
3. **No UART for the drivers.** The board has no UART routing under the driver slots, so without soldering wires to the driver pins it is impossible to set current in software or run `klipper_tmc_autotune` against vertical fine artifacts (VFA).
4. **What the `BTT SKR 3 EZ` gives instead:**
   - A 32-bit `STM32H7` MCU (480–550 MHz) with a limit above 1 800 000 steps/s.
   - A built-in CAN transceiver, so the toolhead board connects directly without a separate `BTT U2C` adapter.
   - `EXP1`/`EXP2` connectors for the stock display.
   - EZ-format driver slots: the pinless `EZ2209` drivers slide into enclosed slots like memory cards and cannot be inserted the wrong way round. The ordered kit (6 129 ₽) corresponds to the board with 5 `EZ2209` drivers; three are needed (X, Y, Z), since the extruder is driven from the toolhead board.
   - If the order arrives as a bare board without drivers, it will need `EZ2209`-format drivers.

### 3.2. What the toolhead board replaces

The `BTT EBB42` format (the GEN2 board is 40×45 mm with a 31×31 mm mounting pattern) was chosen over the elongated `EBB36` (51.5×38 mm) because its compact square format fits on the side wall of the head frame.

One toolhead board removes six old parts and problems:

1. **The stock green breakout board with hot-glued connectors.** Its JST-XH pin headers are rated for 2–3 A at most and would overheat with the 115 W `CHC Pro` hotend (4.79 A peak).
2. **The external accelerometer board on the toolhead and its USB cable.** The EBB42 GEN2 has an on-board `LIS2DW` accelerometer for Input Shaper.
3. **The separate extruder driver in the tray.** The `TMC2209` extruder driver is on the toolhead board, 5 cm from the `NEMA14` motor.
4. **The thick 12-wire braided harness.** Keeping the old breakout board while adding the probe (+5 wires) and the accelerometer (+4 wires) would grow the bundle to 21 wires. A stiff harness pulls on the carriage and distorts Input Shaper measurements. With the toolhead board, a single 4-wire cable goes to the head (24 V, GND, CAN_H, CAN_L). While the board runs over USB (section 4.1), the same two data wires carry USB.
5. **Long cable runs for the bed probe and fans.** The `BIQU MicroProbe V2` plugs into the 5-pin `PROBE` port on the toolhead board with its short lead; the heater, thermistor and fans connect with 5–15 cm leads.
6. **Extruder step generation on the mainboard.** The toolhead board's own 32-bit `STM32G0B1` MCU generates the extruder steps, including the 141 100 steps/s peaks on corners.

The `CHC Pro` uses a standard NTC 100K thermistor, which connects directly to the thermistor port; no PT100/PT1000 amplifier is needed.

### 3.3. Why the second-generation `EBB42 GEN2 V1.0`

Compared with the first-generation `EBB42 CAN v1.2` (Molex Micro-Fit 3.0 connector on the board, rated to 9 A), the ordered GEN2 has:

- A 15 A **XT30 (2+2)** power connector soldered on the toolhead board itself.
- Short-circuit, overload and ESD protection on all power outputs: shorting the `CHC Pro` heater wires trips the protection instead of destroying the board.
- A dedicated thermistor right under the extruder driver IC; the board is rated for ambient temperatures up to 75 °C.
- A 3-pin hotend fan port with tachometer, to detect a stalled fan. It is not used yet: both fans on the machine are 2-wire and sit on the 2-pin ports (section 4.1).
- A factory 2.2 m shielded `MX3.0 to XT30` cable and a mating adapter board in the kit.

### 3.4. Thermal and current budget

A toolhead board with a single cable is the industry-standard architecture (Bambu Lab X1/P1/A1, Prusa XL, Creality K1/K2). For this build at 24 V:

1. **Peak current (first 10–15 s of a cold start):** the ceramic PTC element draws 115 W (4.79 A) only when cold. With the motor and fans the inrush is **5.44 A**.
2. **Operating current while printing:** as the PTC warms up its power drops to 45–65 W (about 2.3 A). With the `NEMA14` (about 0.35 A on the 24 V line) and two fans (0.25 A), the continuous current is **2.94 A** — more than a 5× margin against the 15 A XT30 rating. Losses over the whole cable stay under 0.44 W.
3. **Heat on the toolhead board:** at a motor current of 0.55–0.60 A the extruder driver dissipates about 0.29 W. The open-top Hercules enclosure lets heat escape freely.
4. **Monitoring in Klipper:** a temperature sensor section in `printer.cfg` plots the toolhead board temperature and shuts the printer down above the threshold:
   ```ini
   [temperature_sensor EBB42_toolhead]
   sensor_type: temperature_mcu
   sensor_mcu: EBB
   min_temp: 0
   max_temp: 85
   ```

### 3.5. Keeping the glass on clips and choosing a contact probe

- The stock aluminium bed plate is thin and warps when heated to 80–110 °C. A soft magnetic sticker with a 0.5 mm flexible PEI sheet would follow every irregularity of the aluminium, while rigid 4 mm borosilicate glass on clips holds the reference plane.
- Eddy-current scanners (`BTT Eddy`) and inductive probes **do not work through 4 mm of glass** — they only sense metal at 1.5–3 mm. Hence the contact probe **`BIQU MicroProbe V2`** (6 g, 0.002 mm repeatability), which touches the top surface of the glass with a metal pin.

---

## 4. Wiring and Klipper software

### 4.1. Assembly and wiring

- **Keep the stock fuse board in the tray.** Feed 24 V from the `MeanWell LRS-350-24` through it to the `BTT SKR 3 EZ` power inputs and to the toolhead cable.
- **Toolhead link.** The EBB42 GEN2 works over CAN or USB, selected by a jumper on the board. CAN is the target. **On the machine it runs over USB for now** (02.12.2026): through the adapter board from the kit, which has a USB hub and its own 24 V input, with the USB data on the H and L wires of the kit cable. In `printer.cfg` the board is the MCU `EBB`.
- **Why not CAN yet.** The MX3.0 plug of the kit cable does not fit the `CAN FD` port of the SKR 3 EZ, which is a single-row 2.54 mm header (GND, GND, CAN-H, CAN-L, VBB, VBB). CAN needs two twisted wires from that header to the H and L wires of the head cable, with 24 V for the head still coming from the supply. The CAN config and firmware are kept in [`klipper/`](klipper/README.md#6-going-back-to-can).
- **CAN bus termination (for CAN).** Enable the 120 Ω termination resistors at both ends of the line (the `120R` jumpers on the mainboard and on the toolhead board).
- **Mainboard firmware.** The SKR 3 EZ runs Klipper as a USB-to-CAN bridge. Its CAN transceiver is on PB8/PB9, separate from USB on PA11/PA12.
- **Kinematics and homing.** The machine is an H-bot; Klipper drives it with `kinematics: corexy`, the same equations. An H-bot gantry racks under acceleration, so the starting limits are `max_velocity: 200` and `max_accel: 3000`, to be raised after input shaper calibration. X has no switch and homes sensorless (TMC2209 StallGuard); Y homes on the microswitch at the rear of the right rail; Z homes with the MicroProbe over the bed centre, and the microswitch at the bottom of Z travel is a safety stop only.
- **Fans.** The 5015 part blower is on `FAN0` of the toolhead board and the 3010 heatsink fan on `FAN1`, both 2-pin, with the `VFAN` jumpers on VIN. Without a tachometer a stalled heatsink fan is not detected; moving the 3010 to the 3-pin `FAN2` port brings that back.
- **LED strips (not installed).** The config keeps `FAN0` and `FAN1` of the SKR 3 EZ for two 24 V strips, with the V-FAN jumper on VIN. Keep each strip under about 1 A.
- **Filament runout sensor.** On `E0DET` of the SKR 3 EZ (+5V, GND, signal on PC2). The v2 sensor ([`filament_sensor/`](filament_sensor/)) keeps this port for its switch and adds an encoder on `E1DET` (PA0), read by the `[flow_guard]` module in [`klipper/extras/`](klipper/extras/).
- **Heated bed.** The stock Hercules ran on 12 V. If the bed heater is the stock 12 V one, at 24 V it draws twice the current and four times the power: measure its resistance before the first heat-up. Until then the config limits it to `max_power: 0.25`.
- **Config and firmware.** The files from the machine are in [`klipper/`](klipper/README.md): `printer.cfg`, `moonraker.conf`, the BTT Pi system changes and the three firmware builds.
- **Accelerometer orientation.** Set `axes_map` in the `[lis2dw]` section to match how the toolhead board is actually mounted.
- **Mounting the toolhead board.** On the side wall of the head frame, on the 31×31 mm hole pattern (frame v3, see [`head/README.md`](head/README.md)). The board is not mounted on top of the head.

### 4.2. Klipper stack

With the new mainboard and toolhead board the electronics are no longer the bottleneck: Klipper has headroom for high speeds, and new functions are added by configuration instead of new hardware. Calibration is done by the firmware as well.

1. **`Klippain Shake&Tune`** — spectral analysis of the mechanics through the toolhead board's accelerometer: symmetric tensioning of the A and B belts by frequency peaks, detection of carriage skew, and precise Input Shaper filter selection.
2. **`klipper_tmc_autotune`** — automatic calculation of TMC2209 registers and current tables for 24 V and the specific motors (less noise and heat, no VFA at 80–160 mm/s).
3. **Nozzle auto-cleaning and adaptive bed mesh (`Adaptive Bed Mesh` + `KAMP`)** — the `START_PRINT` macro heats the nozzle to 150 °C (so filament does not ooze), wipes it on the silicone brush at the edge of the bed, measures the Z-offset precisely, and meshes the glass with the MicroProbe only within the footprint of the printed part (`BED_MESH_CALIBRATE ADAPTIVE=1`).
4. **Extrusion tuning in `OrcaSlicer`** — a short `smooth_time: 0.02` and Adaptive Pressure Advance (for the short `K3D Minifeeder` + `CHC Pro` path, PA values around 0.015–0.035 are expected).
5. **Camera with machine-learning defect detection ([`ai/`](ai/README.md))** — a webcam watches the print; our own pipeline runs the pretrained Obico failure network locally, confirms failures over time and notifies or pauses the print through Moonraker. Measured results and limits (what it does and does not detect) are in [`ai/docs/EVALUATION.md`](ai/docs/EVALUATION.md).

### 4.3. Camera for defect detection

The camera feeds the Hercules AI monitor ([`ai/`](ai/README.md)), which recognises print failures and can pause the print. On the machine the monitor runs on the BTT Pi itself, next to Klipper, with the camera on a USB port of the BTT Pi; the measured load is in [`ai/README.md`](ai/README.md#running-on-the-btt-pi-itself). The camera is the **Creality Nebula Camera** (model NC01):

- **USB, 1920×1080:** plugs into a USB port of the BTT host; no camera connector on the board is needed.
- **Manual focus:** it can be set once for the 25–30 cm distance to the bed and does not hunt while the head moves.
- **95° horizontal field of view:** covers the whole 200 × 200 mm bed from a top corner of the enclosure.
- **Made for 3D printers:** compact (55 × 40 × 35 mm), with its own mount and infrared night vision.

Creality lists it only for its own printers and pads, and public reports on generic Linux hosts conflicted. **Tested on the BTT Pi on 01–02.12.2026: it works** as a standard UVC webcam, with MJPEG up to 1920×1080 at 30 fps; details are in [`ai/docs/RESEARCH.md`](ai/docs/RESEARCH.md#4-camera-creality-nebula-camera-model-nc01--works-uvc-mjpg-up-to-1080p30). In dim room light the picture is nearly grey (infrared mode), so the bed needs the LED strips. Still to do: mount the camera, aim it at the bed and draw the region of interest.

---

## 5. Next steps and open items

**After the bring-up of 30.11 – 02.12.2026, before the first print** (details in [`klipper/README.md`](klipper/README.md)):

1. Connect the bed thermistor to `TB`, measure the bed heater resistance, re-enable `[heater_bed]`.
2. Run `QUERY_PROBE` and `PROBE_ACCURACY`, then the first `G28`, with a hand on the power switch.
3. Tune sensorless homing of X (`driver_SGTHRS`).
4. Check the motor directions and the lead of the Z screw (the config assumes 8 mm per turn).
5. PID for the hotend (240 °C) and the bed (70 °C).
6. Input shaper, extruder steps, pressure advance.
7. Check the polarity of the filament runout sensor with the real sensor; print and assemble the v2 sensor ([manual, in Russian](filament_sensor/Hefest_filament_sensor_v2_assembly_RU.pdf)) and test it on the machine.
8. Replace the SD card of the BTT Pi with a branded A1/A2 card, and always shut the Pi down from Fluidd before cutting the power.

**Before the orders arrive (November 22–24):**

1. Print the head parts from `head/v3/out/`: the frame with the cover boss (`frame_v3_cover.stl`), the front hotend mount with the MicroProbe seat (`hotend_mount_2_probe.stl`) the head cover (`head_cover.stl`, top face on the bed, no supports), its back panel (`back_panel.stl`) and the white inlays (`inlay_text.stl`, `inlay_icon.stl`); fit five M3 heat-set inserts: three for the cover screws and two in the back panel.

**To verify on the hardware:**

- **MicroProbe height.** The probe seat has no height adjustment and assumes 71.2 mm from the top of the hotend heatsink to the nozzle tip. Measure this on the assembled CHC Pro before printing the front hotend mount: the seat tolerates a hotend up to 1.0 mm longer or 1.3 mm shorter. If it is off by more than 0.5 mm, correct `NOZZLE` in `head/v3/probe.py` and rebuild the part. On the printer, with the nozzle on the glass, the retracted pin must clear the glass by about 1.3 mm.
- **MicroProbe wiring.** Set the probe voltage jumper on the EBB42 GEN2 to 5 V before plugging the probe in (the other position puts 24 V on the port). The `PROBE` port is a 5-pin PH2.0 header, the probe itself has a 1.25 mm connector: check what the supplied 150 mm lead ends in and re-crimp the board end if needed. The port inverts the signal through an opto-coupler, so for the V2 probe start with `pin: EBB:PA5` (no `!`), control on `PA4`, and confirm with `QUERY_PROBE`. On 02.12 the probe was deployed and retracted from Fluidd; `QUERY_PROBE` and `PROBE_ACCURACY` are still to run.
- **Toolhead board size.** The head assembly shows the board as a 40 × 40 mm placeholder; the real EBB42 GEN2 is 40 × 45 mm and ends 5 mm above the frame (`head/v3/board.py`). The cover has a slot in its top for the board and the XT30 plug.
- **Toolhead board clearance.** Check that the board on the side wall of the head does not touch the X-axis end parts at the end of travel.
- **SKR 3 EZ package.** Confirm on arrival that the kit includes the 5 `EZ2209` drivers.
- **`printer.cfg`.** It is written and runs on the machine: [`klipper/printer.cfg`](klipper/printer.cfg). Its lines marked `VERIFY` are still to be checked on the hardware. The reference for the EBB42 GEN2 pin names is BigTreeTech's [sample config](https://github.com/bigtreetech/EBB/blob/master/EBB_GEN2/EBB42_GEN2/sample-bigtreetech-ebb42-gen2-v1.0.cfg).
