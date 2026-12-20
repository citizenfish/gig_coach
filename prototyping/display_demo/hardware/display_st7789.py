from machine import Pin, SPI
import time
import framebuf
import config


class Display:
    def __init__(self):
        self.width = 240
        self.height = 320

        self.cs = Pin(config.PIN_TFT_CS, Pin.OUT, value=1)
        self.dc = Pin(config.PIN_TFT_DC, Pin.OUT, value=0)
        self.rst = Pin(config.PIN_TFT_RST, Pin.OUT, value=1)
        self.bl = Pin(config.PIN_TFT_BL, Pin.OUT, value=1)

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
        self.fb = framebuf.FrameBuffer(
            self.buffer, self.width, self.height, framebuf.RGB565
        )

        self._reset()
        self._init_display()

    def _write_cmd(self, cmd):
        self.dc.value(0)
        self.cs.value(0)
        self.spi.write(bytearray([cmd]))
        self.cs.value(1)

    def _write_data(self, data):
        self.dc.value(1)
        self.cs.value(0)
        self.spi.write(bytearray([data]))
        self.cs.value(1)

    def _reset(self):
        self.rst.value(0)
        time.sleep(0.1)
        self.rst.value(1)
        time.sleep(0.1)

    def _init_display(self):
        self._write_cmd(0x01)  # Soft Reset
        time.sleep(0.15)
        self._write_cmd(0x11)  # Sleep OUT
        time.sleep(0.15)
        self._write_cmd(0x3A)
        self._write_data(0x05)
        self._write_cmd(0x36)
        self._write_data(0x00)
        self._write_cmd(0x21)  # Inversion ON
        self._write_cmd(0x13)  # Normal Display
        self._write_cmd(0x29)  # Display ON
        time.sleep(0.1)

    def update(self):
        """Pushes the RAM buffer to the glass."""
        self._write_cmd(0x2A)
        self._write_data(0x00)
        self._write_data(0x00)
        self._write_data(0x00)
        self._write_data(0xEF)
        self._write_cmd(0x2B)
        self._write_data(0x00)
        self._write_data(0x00)
        self._write_data(0x01)
        self._write_data(0x3F)
        self._write_cmd(0x2C)

        self.dc.value(1)
        self.cs.value(0)
        self.spi.write(self.buffer)
        self.cs.value(1)
