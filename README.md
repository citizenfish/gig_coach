# gig_coach
Stroke Coach Variant for gig rowing

Inspired by the code at: https://github.com/chabann/SpeedCoach

# Current Hardware

This is the prototype hardware. Bring-up notes and test results are in
[planning/01-hardware-bringup.md](planning/01-hardware-bringup.md).

## Core Board & Compute

- Board: Waveshare ESP32-S3-Touch-LCD-2.8
- Processor & Memory: ESP32-S3R8 with 16MB flash and 8MB octal PSRAM
- Firmware: MicroPython 1.28.0, `ESP32_GENERIC_S3-SPIRAM_OCT` variant
- GPIO 33-37 are used by the PSRAM and must not be assigned to anything else

## Display & Input

- Screen: 2.8" ST7789 TFT LCD (240×320, 16-bit RGB565)
- Display Bus: Hardware SPI(2) at 20 MHz (MOSI: 45, SCLK: 40, CS: 42, DC: 41, RST: 39, BL: 5), created with `miso=None`
- Touch: CST328 capacitive touch controller (I2C)

## Sensors & Storage

- IMU: QMI8658 6-axis accelerometer/gyroscope on I2C(0) (SDA: 11, SCL: 10, address 0x6B)
- Storage: SPI SD card slot for CSV/GPX logging

## Power

- Battery: 3.7V LiPo via MX1.25 connector with onboard USB-C charging (green charge LED)
- Power Circuit: Soft-latch power switch. `boot.py` must drive GPIO 7 HIGH for the board to stay on under battery power
- Power button: GPIO 6 (LOW while pressed)
- Battery voltage: GPIO 8 (ADC, through a 1/3 divider)

## GPS

- Module: GT-U8 breakout with an ATGM336H GPS+BDS dual-mode receiver
- Interface: UART(1) at 9600 baud, NMEA output at 1 Hz by default
- Status: used for bench testing only. Its small antenna gives a weak signal, so a better unit will be sourced for use in the boat

Wiring, to the board's 12-pin header:

| GPS pin | Board pin | Note |
|---------|-----------|------|
| VCC | 3V3 | Not VBus: 5V is only present on USB power |
| GND | GND | |
| TX | IO18 | ESP32 receives on GPIO 18 |
| RX | IO15 | ESP32 transmits on GPIO 15 |
| PPS | not connected | |

GPIO 43/44 (the 4-pin UART connector) are not used because they are the ESP32's UART0 console pins.
