# 01 — Hardware bring-up

Goal: get the prototype board set up, reachable from the development machine,
and prove the accelerometer and GPS work before any application code is written.

Status as of 2026-12-20.

| Step | What | Status |
|------|------|--------|
| 1 | Host tooling | Done |
| 2 | Connect to the board | Done |
| 3 | Firmware | Done, reflashed with PSRAM build (8.3 MB free) |
| 4 | IMU (QMI8658) | Done, working |
| 5 | GPS (ATGM336H) | Done, talking; no fix indoors |
| 6 | Outdoor GPS fix test | Not started |

## 1. Host tooling

No install needed; `uv` runs the tools on demand:

```sh
uvx mpremote connect list          # find the board
uvx mpremote                       # REPL (Ctrl-] to exit)
uvx mpremote run prototyping/imu_test.py
uvx mpremote reset
```

`esptool` (only needed for flashing firmware) is run the same way: `uvx esptool ...`.

## 2. Connection

- The board appears as `/dev/cu.usbmodem113301`, USB ID `303a:4001`
  (Espressif, native USB CDC). `mpremote` finds it automatically.
- The port name can change with the USB socket used.

## 3. Firmware

Found on the board:

- MicroPython v1.28.0 (2026-04-06), build `ESP32_GENERIC_S3`
- 16 MB flash, 160 MHz
- **Free heap about 225 KB, so PSRAM is not enabled.** The README says the
  SPIRAM variant is in use; the board is actually running the plain build.

Why it matters: the full-screen RGB565 framebuffer is 240 x 320 x 2 = 153,600
bytes, which is two thirds of the heap. There is not enough left for GPS
parsing, logging and UI.

Action: reflash with the `ESP32_GENERIC_S3-SPIRAM_OCT` variant (the module is an
ESP32-S3R8 with 8 MB octal PSRAM). Flashing erases the filesystem, so the files
on the board must be copied off first. After flashing, `gc.mem_free()` should
report around 8 MB.

## 4. IMU — QMI8658

Test script: `prototyping/imu_test.py`

Results:

- I2C(0) on SDA 11 / SCL 10 at 400 kHz. Devices found: `0x6B` (QMI8658) and
  `0x51` (the on-board PCF85063 real-time clock).
- WHO_AM_I = `0x05` (correct), revision `0x7C`.
- At rest: accel (+0.038, +0.655, -0.782) g, magnitude 1.02 g. Readings stable
  to about 0.001 g.
- Gyro at rest: about -3.0 dps on X, under 0.5 dps on Y and Z. The X bias needs
  a zero-offset calibration at start-up.
- Die temperature 25.8 C.

Configuration used: accel +/-4 g, gyro +/-512 dps, both 117.5 Hz.

Still to do: decide the sample rate and range for stroke detection, and work out
which axis is fore-and-aft once the mounting position is known.

## 5. GPS — ATGM336H

Test script: `prototyping/gps_test.py`

Wired to the board's 12-pin header:

| GPS pin | Board pin (12-pin header) | Note |
|---------|---------------------------|------|
| VCC | 3V3 (pin 6) | Not VBus: 5 V is only present on USB, not on battery |
| GND | GND (pin 5) | |
| TX | IO18 (pin 11) | ESP32 receives on GPIO 18 |
| RX | IO15 (pin 12) | ESP32 transmits on GPIO 15 |
| PPS | not connected | No spare pin; not needed for speed/distance |

GPIO 18 and 15 are the board's two spare pins. GPIO 43/44 (the 4-pin UART
connector) are avoided because they are the ESP32's UART0 console pins, so GPS
data could end up being fed into the MicroPython REPL.

Result (indoors): 150 clean NMEA sentences in 15 s at 9600 baud, 1 Hz, from
both GPS and BeiDou (`$GP`, `$BD`, `$GN` talkers). The module reports
`ANTENNA OK`. No fix and no satellites in view, as expected indoors.

## 6. Outdoor GPS test (after step 5)

- Cold-start time to first fix under open sky.
- Check GGA fix quality and satellite count, and that both GPS and BeiDou
  satellites are used (`$GN` / `$BD` sentences).
- Raise the update rate from 1 Hz to 5 or 10 Hz (PCAS command) and confirm it
  holds; speed and distance need more than 1 Hz.

## Other notes

- The board already has a small display demo on it (`main.py`, `config.py`,
  `hardware/display_st7789.py`, `ui/`) that shows a counter. It is not yet in
  this repository.
- Not yet tested: touch (CST328), SD card, battery power latch, RTC.

## Power latch and battery (added during GPS testing)

- Power latch: GPIO 7, driven high in `boot.py`. Power button: GPIO 6, low
  while pressed. Battery voltage: GPIO 8 through a 1/3 divider (read 4.12 V).
- `prototyping/gps_status/` is a standalone GPS status screen for use on
  battery, away from the laptop. It is currently installed as the board's
  `boot.py` and `main.py`. The original counter demo is saved in
  `prototyping/display_demo/`.
- Indoors by a window the module saw zero satellites over four minutes;
  antenna position is the suspect.

## GPS outcome and decision

- The ATGM336H got a fix outdoors on battery. By a window the best signal was
  only 22 dB, with three satellites in view.
- Decision (2026-12-20): this unit is for bench testing only; a better GPS will
  be sourced for the boat. Code must therefore talk to the GPS through standard
  NMEA sentences and keep module-specific commands (update rate, constellation
  setup) in one place so the module can be swapped.
- Requirements for the replacement: 3.3 V UART, NMEA output, 10 Hz or better
  update rate, multi-constellation, and a larger antenna (25 mm patch or an
  external active antenna).

## Reflash with PSRAM firmware (done 2026-12-20)

- Now running MicroPython 1.28.0 `ESP32_GENERIC_S3-SPIRAM_OCT`; `gc.mem_free()`
  reports about 8.3 MB.
- Procedure: `uvx esptool erase-flash`, then
  `uvx esptool --after watchdog-reset write-flash 0 <firmware.bin>`. A plain
  hard reset leaves the board in the bootloader; the watchdog reset starts the
  new firmware.
- **Gotcha:** GPIO 33-37 belong to the octal PSRAM. `SPI(2)` defaults MISO to
  GPIO 37, so the display SPI bus must be created with `miso=None`. Without it
  the board crashes and restarts in a loop too fast for USB to come up.
  Recovery: hold BOOT, tap RESET, release BOOT, then erase and reflash.
- General rule: never let a peripheral default onto GPIO 33-37.

## Battery and charging (investigation open)

From the Waveshare schematic:

- Charger: ETA6098 switching charger, fed from USB 5 V and wired straight to
  the battery connector. Charging does not depend on the power latch or button.
- Charge LED: red, driven by the charger's STAT pin; lit while charging, off
  when full.
- No GPIO carries charger status or USB presence, so software can only infer
  the state from the battery voltage trend.
- When USB is present a transistor switches the battery out of the supply path,
  so on USB the battery voltage only changes if it is being charged.
- Battery sense: GPIO 8 through 200K/100K (x3). Latch GPIO 7, button GPIO 6.

Observations (2026-12-20):

- 4.12 V on USB before battery use; 3.985 V on USB after a session on battery.
- On USB, 3.985 V stayed flat to within 1 mV for three minutes, with the latch
  on or off. No charge LED seen. So the battery is neither charging nor
  discharging on USB.

Not yet known: whether the charger is faulty or not receiving USB power, or
whether it considers the battery full enough not to start (the ADC reading is
uncalibrated). Next: check the ADC against a multimeter, run the battery down
below about 3.8 V, then plug into a wall charger and watch the LED and trend.

`prototyping/gps_status/main.py` now shows battery percentage, voltage and a
state guess from the 2-minute voltage trend: CHARGING (rising 3 mV or more),
ON BATTERY (falling 1.5 mV or more), otherwise USB NO CHARGE.
