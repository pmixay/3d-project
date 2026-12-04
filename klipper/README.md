# Klipper on the Hefest: state of the bring-up

Working files from setting up Klipper and the boards on the real machine, 30.11 – 02.12.2026, and what was found while doing it. The plan the machine was built to is in the [project README](../README.md); this page says what is true on the machine now.

Status marks: ✅ verified on the hardware · 🔧 configured, not yet tested on the hardware · ❓ still open.

| File | Contents |
| :--- | :--- |
| [`printer.cfg`](printer.cfg) | Config on the printer on 02.12: H-bot limits, sensorless X, EBB42 over USB, fans, LEDs, filament sensor, Z-max safety stop. Lines marked `VERIFY` are not checked on the machine yet, lines marked `TUNE` are set by calibration. |
| [`printer.cfg.can-version-2026-12-01`](printer.cfg.can-version-2026-12-01) | The same printer with the EBB42 over CAN, before the switch to USB. |
| [`flow_guard.cfg`](flow_guard.cfg), [`extras/flow_guard.py`](extras/flow_guard.py) | Config and Klipper module for the v2 filament sensor ([`../filament_sensor/`](../filament_sensor/)): encoder wheel on E1DET. 🔧 Tested only against a simulated printer ([`extras/test_flow_guard.py`](extras/test_flow_guard.py)); not on the machine, and not included from `printer.cfg` yet. |
| [`moonraker.conf`](moonraker.conf) | Moonraker config with the repaired `trusted_clients`. |
| [`pi-system/`](pi-system) | BTT Pi system changes: `can0` through systemd-networkd, udev queue length, the root line of `fstab`. |
| [`firmware/`](firmware) | The three firmware builds with their `.config`, and [`BUILD.md`](firmware/BUILD.md): how they were built and flashed. |

Two things in `printer.cfg` are behind the machine: its header still says the toolhead is on CAN, and `[heater_bed]` is active in the file while on the machine it is commented out until the bed thermistor is connected (section 5).

## 1. Boards and links

| Link | Now | Status |
| :--- | :--- | :--- |
| BTT Pi → SKR 3 EZ | USB. The SKR runs Klipper as a USB-to-CAN bridge (`canbus_uuid: 6b30b721e92c`). | ✅ |
| BTT Pi → EBB42 GEN2 | **USB**, through the adapter board from the kit. The adapter has a USB hub and its own 24 V input; the MX3.0-to-XT30 cable carries 24 V and the USB data on its H and L wires. The MCU is called `EBB` in the config. | ✅ |
| SKR 3 EZ → EBB42 GEN2 | Nothing. The `CAN FD` header of the SKR stays empty while the EBB42 is on USB: with loose wires on it the SKR logged thousands of `rx_error` per second. | ✅ |

CAN is still the target; section 6 says what going back to it needs.

On the SKR 3 EZ the CAN FD transceiver (MCP2542FD) is on PB8 (RX) and PB9 (TX), separate from USB on PA11 and PA12 (from the BTT schematic). PD0 is the UART of the Y driver, so "CAN on PD0/PD1" is wrong for this board.

Jumpers:

| Board | Jumper | Position | Why |
| :--- | :--- | :--- | :--- |
| SKR 3 EZ | VUSB | off | The board is powered from 24 V. With the jumper on it draws power from the Pi through USB. |
| SKR 3 EZ | V-FAN | VIN | 24 V on the fan ports, for the LED strips (not installed yet). |
| SKR 3 EZ | DIAG, next to the X driver | on | Sensorless homing of X. |
| EBB42 GEN2 | USB/CAN | USB | The board talks to the Pi over USB for now. |
| EBB42 GEN2 | VPROBE | 5 V | Set before the probe is plugged in: the other position puts 24 V on the port. |
| EBB42 GEN2 | VFAN0, VFAN1 | VIN | Both fans are 24 V. |

## 2. Motion

**The machine is an H-bot, not a CoreXY** ✅ (stated by the team). `kinematics: corexy` stays: Klipper uses the same equations for an H-bot. An H-bot gantry racks under acceleration, so the starting limits are lower than planned: `max_velocity: 200`, `max_accel: 3000`. Raise them after `SHAPER_CALIBRATE`, and check squareness with `SKEW_CORRECTION`.

Endstops and homing 🔧:

| Axis | What is there | How Klipper uses it |
| :--- | :--- | :--- |
| X | no switch | Sensorless homing (TMC2209 StallGuard): `diag_pin: ^PC1`, `driver_SGTHRS: 100` (to tune). Homes to the left, with the motor current lowered to 0.5 A for the move. |
| Y | microswitch at the rear of the right rail | `Y-STOP` (PC3). Homes to Y max, the rear. |
| Z | microswitch at the bottom of travel (Z max) | Safety stop only: `[gcode_button z_max_limit]` on `Z-STOP` (PC0) raises an emergency stop. Z homes with the MicroProbe over the bed centre. |

Steps:

- XY: 160 steps/mm per motor at 1/32, `rotation_distance: 40` (GT2, 20 teeth) ✅ from the project README.
- Extruder: 705.5 steps/mm at 1/16, `rotation_distance: 22.6789511`, `gear_ratio: 50:10` ✅ from the project README.
- Z: the lead of the screw is not stated anywhere ❓. The config assumes 8 mm per turn; check with `G1 Z10`.

## 3. What is connected where

SKR 3 EZ:

| Function | Connector | MCU pins |
| :--- | :--- | :--- |
| Motor A (`stepper_x`) | XM | STEP PD4, DIR PD3, EN PD6, UART PD5 |
| Motor B (`stepper_y`) | YM | STEP PA15, DIR PA8, EN PD1, UART PD0 |
| Z motor | ZAM | STEP PE2, DIR PE3, EN PE0, UART PE1 |
| X homing (StallGuard) | DIAG jumper | PC1 |
| Y endstop | Y-STOP | PC3 |
| Z-max safety switch | Z-STOP | PC0 |
| Bed heater, bed thermistor | BED, TB | PD7, PA1 |
| LED strip 1 (`led1`), not installed | FAN0 | PB7 |
| LED strip 2 (`led2`), not installed | FAN1 | PB6 |
| Filament runout sensor 🔧 | E0DET (+5V, GND, signal) | PC2 |
| Encoder of the v2 filament sensor (planned) | E1DET (+5V, GND, signal) | PA0 |
| Stock display (ST7920 and encoder) | EXP1, EXP2 | see `[board_pins]` in `printer.cfg` |
| Host | USB | PA11, PA12 |
| Power | DCIN and Motor Power | 24 V on both: Motor Power feeds the drivers |

EBB42 GEN2 (pins carry the prefix `EBB:` in `printer.cfg`):

| Function | Connector | MCU pins |
| :--- | :--- | :--- |
| Extruder motor NEMA14 | Motor | STEP PD3, DIR PD2, EN PB6, UART PB3 |
| CHC Pro heater, thermistor | HE, TH | PB0, PA1 |
| 5015 part-cooling blower ✅ spun at 100 % on 02.12 | FAN0 (2-pin) | PB8 |
| 3010 heatsink fan ✅ switched on when the nozzle was heated on 02.12 | FAN1 (2-pin) | PB15 |
| MicroProbe V2 🔧 | PROBE (5-pin PH2.0) | control PA4, signal PA5 |
| LIS2DW accelerometer | on board | SPI2: CS PB1 |
| Driver thermistor | on board | PA0 |
| Power and data | XT30 (2+2) | 24 V, GND, H, L |

Notes:

- **Fans.** Both fans are 2-wire, on 2-pin ports, so there is no tachometer and a stalled heatsink fan is not detected. The 3-pin port with a tachometer is FAN2 (PB4, tachometer PB9): moving the 3010 there brings that back. The heatsink fan runs above 50 °C.
- **LED strips.** Not installed yet; the outputs are configured. Dimmable from Fluidd, off at start. Keep each strip under about 1 A (strip watts ÷ 24 V): that is the limit of a fan port.
- **Filament sensor.** `[filament_switch_sensor filament_sensor]`, `switch_pin: ^PC2`, pauses on runout; Fluidd's `RESUME` refuses to continue while it reads empty. With nothing connected it reads "detected" (pull-up) ❓: check the polarity with the real sensor, `QUERY_FILAMENT_SENSOR SENSOR=filament_sensor`. The v2 sensor wires its switch C + NO, which needs `switch_pin: ^!PC2`, and adds `[include flow_guard.cfg]`; the steps are at the top of [`flow_guard.cfg`](flow_guard.cfg).
- **MicroProbe.** It was deployed and retracted from Fluidd on 02.12. Not yet verified with `QUERY_PROBE` and `PROBE_ACCURACY`. The offsets come from [`head/README.md`](../head/README.md): `x_offset: -17.9`, `y_offset: -13.6`; the signs still need checking.

## 4. Host (BTT Pi)

| Item | State |
| :--- | :--- |
| OS | Armbian 26.8.1 (Debian 13), user `admin` |
| Klipper / Moonraker / Fluidd | v0.14.0-7-ge6c3e65f / v0.11.0-4 / v1.38.1 |
| Fluidd asked for a login (fixed 30.11) | `moonraker.conf` had been emptied by a power cut, and its hand-written replacement did not trust nginx (127.0.0.1). `trusted_clients` now holds the loopback, private and link-local ranges. |
| Empty config files (fixed) | `printer.cfg`, `fluidd.cfg`, `moonraker.conf` and `~/fluidd-config` were zero-length after the power was pulled. Cause: ext4 with `data=writeback` and `commit=120`. Now `data=ordered` and `commit=30`, and a file-system check every 30 mounts. |
| SD card | A generic 16 GB card: one hardware I/O error on 30.11 during a heavy write. Replace it with a branded A1/A2 card. |
| Power | The Pi rebooted twice while boards drew power from its USB ports. Power the boards from 24 V; the Pi needs a proper 5 V 3 A supply. |
| CAN | `can0` through systemd-networkd (`80-can.network`, 1 Mbit/s) and udev `tx_queue_len 128`. |

**Shut the Pi down from Fluidd ("Shutdown host"), wait about 20 s, then cut the power.** Pulling the plug is what emptied the config files.

After a Klipper update through Fluidd, both boards must be re-flashed with the same version.

## 5. Heated bed ❓

The stock Hercules ran on 12 V. If the bed heater is the stock 12 V one, at 24 V it draws twice the current and four times the power. The config limits it to `max_power: 0.25`, the same average power as on 12 V. **Measure the heater resistance** with the power off: the current at 24 V is 24 / R and must stay under about 10 A, the limit of the `BED` output.

On the machine `[heater_bed]` is commented out: the bed thermistor read −109 °C, because it is not connected to `TB` yet.

## 6. Going back to CAN

The config and the firmware for CAN are kept: `printer.cfg.can-version-2026-12-01`, `firmware/ebb42-gen2-can.bin`.

The MX3.0 plug of the kit cable does not fit the `CAN FD` port of the SKR 3 EZ. That port is a single-row 2.54 mm header: GND, GND, CAN-H, CAN-L, VBB, VBB. CAN therefore needs:

1. two twisted wires, CAN-H to H and CAN-L to L, with a common ground;
2. 24 V for the head from the supply or the fuse board, not through the header pins;
3. the 120 Ω jumpers on both boards, and the USB/CAN jumper of the EBB42 on CAN.

## 7. Still open before printing

1. Bed thermistor to `TB`; measure the bed heater resistance; re-enable `[heater_bed]`.
2. `QUERY_PROBE`, `PROBE_ACCURACY`, then the first `G28`, with a hand on the power switch.
3. Tune sensorless X (`driver_SGTHRS`).
4. Motor directions and the lead of the Z screw.
5. PID: hotend at 240 °C, bed at 70 °C. With the sample values the hotend overshot to 155 °C at a target of 150 °C.
6. Input shaper, extruder steps, pressure advance.

The order of the calibration commands is at the end of `printer.cfg`.
