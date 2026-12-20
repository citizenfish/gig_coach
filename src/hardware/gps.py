from machine import UART

import config


class GPS:
    """Reads NMEA sentences from the GPS module without blocking."""

    def __init__(self):
        self.uart = UART(
            1, baudrate=9600, rx=config.PIN_GPS_RX, tx=config.PIN_GPS_TX, rxbuf=4096, timeout=0
        )
        self._partial = b""

    def sentences(self):
        """Return the complete sentences received since the last call."""
        data = self.uart.read()
        if not data:
            return ()
        parts = (self._partial + data).split(b"\n")
        self._partial = parts.pop()
        if len(self._partial) > 200:  # noise, not a sentence
            self._partial = b""
        out = []
        for p in parts:
            p = p.strip()
            if p.startswith(b"$"):
                out.append(p)
        return out
