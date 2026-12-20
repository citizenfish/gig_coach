import time

from machine import Pin

SHORT = "short"
LONG = "long"


class Button:
    """Active-low push button. poll() returns SHORT on release of a brief
    press, LONG once when held for long_ms, otherwise None."""

    def __init__(self, pin, long_ms=2000, debounce_ms=30):
        self.pin = pin if isinstance(pin, Pin) else Pin(pin, Pin.IN, Pin.PULL_UP)
        self.long_ms = long_ms
        self.debounce_ms = debounce_ms
        self._down_at = None
        self._long_sent = False
        # A button already held at start-up (the power-on press) is ignored
        # until it has been released once.
        self._armed = bool(self.pin.value())

    def poll(self):
        now = time.ticks_ms()
        if not self.pin.value():  # pressed
            if not self._armed:
                return None
            if self._down_at is None:
                self._down_at = now
                self._long_sent = False
            elif not self._long_sent and time.ticks_diff(now, self._down_at) >= self.long_ms:
                self._long_sent = True
                return LONG
            return None
        self._armed = True
        if self._down_at is None:
            return None
        held = time.ticks_diff(now, self._down_at)
        self._down_at = None
        if not self._long_sent and held >= self.debounce_ms:
            return SHORT
        return None
