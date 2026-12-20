# gig_coach
Stroke Coach Variant for gig rowing

Inspired by the code at: https://github.com/chabann/SpeedCoach

# Current Hardware

Core Board & Compute
Board: Waveshare ESP32-S3-Touch-LCD-2.8
Processor & Memory: ESP32-S3 with 8MB PSRAM
Firmware: MicroPython (ESP32_GENERIC_S3 SPIRAM variant)
Display & Input
Screen: 2.8" ST7789 TFT LCD (240×320, 16-bit RGB565)
Display Bus: Hardware SPI(2) at 20 MHz (MOSI: 45, SCLK: 40, CS: 42, DC: 41, RST: 39, BL: 5)
Touch: CST328 capacitive touch controller (I2C)
Sensors & Power
IMU: QMI8658 6-axis accelerometer/gyroscope on I2C(0) (SDA: 11, SCL: 10, address 0x6B)
Battery: 3.7V LiPo via MX1.25 connector with onboard USB-C charging (green charge LED)
Power Circuit: Soft-latch power switch (requires holding a GPIO pin HIGH in boot.py to stay on under battery power)
GPS: GTU8 module (UART)
Storage: SPI SD card slot for CSV/GPX logging

GPS unit->ATGM336H GPS+BDS Dual-Mode Module, Navigation Module, Fly Control, Satellite Positioning Navigator, 
GPS Module, Replacement NEO-M8N, Compatible with Arduino
