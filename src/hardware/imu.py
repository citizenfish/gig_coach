"""QMI8658 accelerometer and gyroscope, read through its on-chip buffer.

The chip stores samples itself (up to 128), so none are lost while the main
loop is busy drawing, playing a sound or writing to the card, provided
read() is called at least about once a second.

Measured on the board: samples arrive at about 106 per second, and roughly
one read in twenty drops a single sample, so read a few times a second
rather than as fast as possible.
"""
import time

from machine import I2C, Pin

import config

_ADDR = 0x6B
_WHO_AM_I = 0x00
_CTRL1 = 0x02
_CTRL2 = 0x03
_CTRL3 = 0x04
_CTRL7 = 0x08
_CTRL8 = 0x09
_CTRL9 = 0x0A
_FIFO_WTM_TH = 0x13
_FIFO_CTRL = 0x14
_FIFO_SMPL_CNT = 0x15
_FIFO_STATUS = 0x16
_FIFO_DATA = 0x17
_STATUSINT = 0x2D

_CMD_ACK = 0x00
_CMD_RST_FIFO = 0x04
_CMD_REQ_FIFO = 0x05
_FIFO_MODE = 0x0D  # 128 samples, stop when full ("FIFO" mode)

SAMPLE_HZ = 106  # measured; the chip's nominal figure with both sensors on is 112
SAMPLE_BYTES = 12  # ax, ay, az, gx, gy, gz as little-endian int16
ACC_LSB_PER_G = 8192  # +/-4 g
GYRO_LSB_PER_DPS = 64  # +/-512 degrees per second


class IMU:
    def __init__(self):
        self.i2c = I2C(0, sda=Pin(config.PIN_I2C_SDA), scl=Pin(config.PIN_I2C_SCL), freq=400_000)
        if self.i2c.readfrom_mem(_ADDR, _WHO_AM_I, 1)[0] != 0x05:
            raise OSError("QMI8658 not found")
        self.overflows = 0
        self._buf = bytearray(128 * SAMPLE_BYTES)
        self._view = memoryview(self._buf)
        w = self._write
        w(_CTRL7, 0x00)  # sensors off while configuring
        w(_CTRL1, 0x40)  # register address auto-increment
        w(_CTRL8, 0x80)  # command completion reported in STATUSINT
        w(_CTRL2, 0x16)  # accelerometer +/-4 g, 117.5 Hz
        w(_CTRL3, 0x56)  # gyroscope +/-512 dps, 117.5 Hz
        w(_FIFO_WTM_TH, 64)
        w(_FIFO_CTRL, _FIFO_MODE)
        self._command(_CMD_RST_FIFO)
        w(_CTRL7, 0x03)  # accelerometer and gyroscope on

    def _write(self, reg, value):
        self.i2c.writeto_mem(_ADDR, reg, bytes((value,)))

    def _command(self, cmd):
        self._write(_CTRL9, cmd)
        for _ in range(20):
            if self.i2c.readfrom_mem(_ADDR, _STATUSINT, 1)[0] & 0x80:
                break
            time.sleep_ms(1)
        self._write(_CTRL9, _CMD_ACK)

    def read(self):
        """Return a memoryview of all samples buffered since the last call
        (a multiple of SAMPLE_BYTES, possibly empty). The view is reused by
        the next call."""
        status = self.i2c.readfrom_mem(_ADDR, _FIFO_SMPL_CNT, 2)
        n = (status[0] | (status[1] & 0x03) << 8) * 2  # the count is in 2-byte words
        n -= n % SAMPLE_BYTES
        if not n:
            return self._view[:0]
        if n >= len(self._buf):
            # A full buffer stops filling, so samples have been missed.
            self.overflows += 1
            n = len(self._buf)
        self._command(_CMD_REQ_FIFO)
        view = self._view[:n]
        self.i2c.readfrom_mem_into(_ADDR, _FIFO_DATA, view)
        self._write(_FIFO_CTRL, _FIFO_MODE)  # leave read mode
        return view
