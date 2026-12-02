# Firmware for Hefest

All built from Klipper `v0.14.0-7-ge6c3e65f` (commit `e6c3e65fd583f2759f60dbec20a559e45d08fbd3`),
the exact version installed on the BTT Pi, with `arm-none-eabi-gcc 13.2.1`. Each `.config` file is
the `make menuconfig` result: copy it to `~/klipper/.config`, then `make olddefconfig && make`.

| File | Board | Settings | Flash address |
| :--- | :--- | :--- | :--- |
| `skr3ez-usb-can-bridge.bin` | SKR 3 EZ (STM32H723) | 25 MHz, 128 KiB bootloader, USB-to-CAN bridge: USB PA11/PA12, CAN PB8/PB9, 1 Mbit/s | `0x08020000` (keeps BTT bootloader) |
| `ebb42-gen2-usb.bin` | EBB42 GEN2 (STM32G0B1) | 8 MHz, no bootloader, USB PA11/PA12 | `0x08000000` |
| `ebb42-gen2-can.bin` | EBB42 GEN2 (STM32G0B1) | 8 MHz, no bootloader, CAN PB12/PB13, 1 Mbit/s | `0x08000000` |

Currently flashed (02.12.2026): SKR = `skr3ez-usb-can-bridge`, EBB42 = `ebb42-gen2-usb`.

## Flashing
**SKR 3 EZ, either way:**
- microSD: copy the file as `firmware.bin` to a FAT32 card in the SKR slot, power-cycle, and wait for `FIRMWARE.CUR`.
- DFU: hold BOOT, press RESET, release BOOT, then
  `sudo dfu-util -a 0 -d 0483:df11 -s 0x08020000:leave -D skr3ez-usb-can-bridge.bin`

**EBB42 GEN2:**
1. Enter DFU, either way:
   - jumper USB/CAN on USB, hold BOOT, press RST;
   - or, if it already runs Klipper over USB:
     `~/klippy-env/bin/python -c "import sys;sys.path.insert(0,'/home/admin/klipper/scripts');import flash_usb;flash_usb.enter_bootloader('/dev/serial/by-id/usb-Klipper_stm32g0b1xx_...-if00')"`
2. Flash: `sudo dfu-util -a 0 -d 0483:df11 -s 0x08000000:leave -D ebb42-gen2-usb.bin`

`dfu-util` ends with "Error during download get_status" after `:leave`. That's normal: the board resets.
Tell the boards apart in DFU with `dfu-util -l`: SKR shows `8*128Kg`, EBB42 shows `64*02Kg`.

## Original Marlin (SKR 3 EZ)
Full 1 MB flash dump (BTT bootloader + Marlin bugfix-2.1.x of 29.12.2022), taken before the first flash.
It's on the BTT Pi: `~/firmware/backup/skr3ez-marlin-full-flash-20261201.bin`
(sha256 `e4ebda74f3cf12e9d63efd5738df5db031794181b4ac4c71b31a4b65eecd1652`).
Restore: `sudo dfu-util -a 0 -d 0483:df11 -s 0x08000000:leave -D skr3ez-marlin-full-flash-20261201.bin`
