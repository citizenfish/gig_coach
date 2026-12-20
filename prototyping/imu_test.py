"""QMI8658 IMU bring-up test.

Run from the host:  uvx mpremote run prototyping/imu_test.py

Scans I2C(0), checks WHO_AM_I, then prints accel (g), gyro (dps) and
temperature. With the board at rest |accel| should be close to 1 g.
"""
import struct
import time

from machine import I2C, Pin

PIN_SDA = 11
PIN_SCL = 10
ADDR = 0x6B

REG_WHO_AM_I = 0x00
REG_CTRL1 = 0x02
REG_CTRL2 = 0x03
REG_CTRL3 = 0x04
REG_CTRL7 = 0x08
REG_TEMP_L = 0x33
REG_AX_L = 0x35

ACC_LSB_PER_G = 8192  # +/-4 g
GYRO_LSB_PER_DPS = 64  # +/-512 dps

i2c = I2C(0, sda=Pin(PIN_SDA), scl=Pin(PIN_SCL), freq=400_000)
print("I2C scan:", [hex(a) for a in i2c.scan()])

who = i2c.readfrom_mem(ADDR, REG_WHO_AM_I, 1)[0]
print("WHO_AM_I: 0x%02x (%s)" % (who, "ok" if who == 0x05 else "UNEXPECTED"))

i2c.writeto_mem(ADDR, REG_CTRL1, b"\x40")  # register auto-increment
i2c.writeto_mem(ADDR, REG_CTRL2, b"\x16")  # accel +/-4 g, 117.5 Hz
i2c.writeto_mem(ADDR, REG_CTRL3, b"\x56")  # gyro +/-512 dps, 117.5 Hz
i2c.writeto_mem(ADDR, REG_CTRL7, b"\x03")  # enable accel + gyro
time.sleep_ms(200)

for _ in range(50):
    ax, ay, az, gx, gy, gz = struct.unpack("<6h", i2c.readfrom_mem(ADDR, REG_AX_L, 12))
    temp = struct.unpack("<h", i2c.readfrom_mem(ADDR, REG_TEMP_L, 2))[0] / 256
    ax, ay, az = ax / ACC_LSB_PER_G, ay / ACC_LSB_PER_G, az / ACC_LSB_PER_G
    mag = (ax * ax + ay * ay + az * az) ** 0.5
    print(
        "acc g %+.3f %+.3f %+.3f |a|=%.3f  gyro dps %+7.2f %+7.2f %+7.2f  T %.1fC"
        % (ax, ay, az, mag, gx / GYRO_LSB_PER_DPS, gy / GYRO_LSB_PER_DPS, gz / GYRO_LSB_PER_DPS, temp)
    )
    time.sleep_ms(100)
