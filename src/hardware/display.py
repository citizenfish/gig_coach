import time

import framebuf
from machine import SPI, Pin

import config


class Display:
    """ST7789 panel with a full-screen RGB565 framebuffer in PSRAM."""

    def __init__(self):
        self.width = config.SCREEN_W
        self.height = config.SCREEN_H

        self.cs = Pin(config.PIN_TFT_CS, Pin.OUT, value=1)
        self.dc = Pin(config.PIN_TFT_DC, Pin.OUT, value=0)
        self.rst = Pin(config.PIN_TFT_RST, Pin.OUT, value=1)
        self.bl = Pin(config.PIN_TFT_BL, Pin.OUT, value=0)

        self.spi = SPI(
            2,
            baudrate=20_000_000,
            sck=Pin(config.PIN_TFT_SCLK),
            mosi=Pin(config.PIN_TFT_MOSI),
            # The panel has no MISO. Leaving it unset selects the default,
            # GPIO 37, which is an octal PSRAM pin and crashes the board.
            miso=None,
            polarity=0,
            phase=0,
        )

        self.buffer = bytearray(self.width * self.height * 2)
        self.fb = framebuf.FrameBuffer(self.buffer, self.width, self.height, framebuf.RGB565)

        self._reset()
        self._init_panel()
        self.update()  # clear the panel before the backlight comes on
        self.bl.value(1)

    def _write(self, cmd, data=None):
        self.dc.value(0)
        self.cs.value(0)
        self.spi.write(bytes([cmd]))
        if data is not None:
            self.dc.value(1)
            self.spi.write(data)
        self.cs.value(1)

    def _reset(self):
        self.rst.value(0)
        time.sleep_ms(100)
        self.rst.value(1)
        time.sleep_ms(100)

    def _init_panel(self):
        self._write(0x01)  # software reset
        time.sleep_ms(150)
        self._write(0x11)  # sleep out
        time.sleep_ms(150)
        self._write(0x3A, b"\x05")  # 16 bits per pixel
        self._write(0x36, b"\x00")  # portrait, RGB order
        self._write(0x21)  # inversion on
        self._write(0x13)  # normal display mode
        self._write(0x29)  # display on
        time.sleep_ms(100)

    def update(self):
        """Push the framebuffer to the panel."""
        self._write(0x2A, bytes([0, 0, (self.width - 1) >> 8, (self.width - 1) & 0xFF]))
        self._write(0x2B, bytes([0, 0, (self.height - 1) >> 8, (self.height - 1) & 0xFF]))
        self._write(0x2C, self.buffer)
