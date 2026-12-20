import time

from machine import ADC, Pin

import config

# Resting LiPo voltage to state of charge, highest first.
_BAT_CURVE = (
    (4.20, 100), (4.10, 90), (4.00, 80), (3.92, 70), (3.85, 60), (3.80, 50),
    (3.76, 40), (3.72, 30), (3.68, 20), (3.60, 10), (3.30, 0),
)


class Power:
    """Soft-latch power control, the power button and battery voltage."""

    def __init__(self):
        self.latch = Pin(config.PIN_PWR_LATCH, Pin.OUT, value=1)
        self.key = Pin(config.PIN_PWR_KEY, Pin.IN, Pin.PULL_UP)
        self._adc = ADC(Pin(config.PIN_BAT_ADC), atten=ADC.ATTN_11DB)
        self._released = False  # ignore the press that switched the unit on
        self._pressed_at = None

    def battery_volts(self, samples=100):
        uv = 0
        for _ in range(samples):
            uv += self._adc.read_uv()
        return uv / samples * 3 / 1_000_000

    def battery_percent(self):
        v = self.battery_volts()
        if v >= _BAT_CURVE[0][0]:
            return 100
        for (v_hi, p_hi), (v_lo, p_lo) in zip(_BAT_CURVE, _BAT_CURVE[1:]):
            if v >= v_lo:
                return int(p_lo + (p_hi - p_lo) * (v - v_lo) / (v_hi - v_lo))
        return 0

    def off_requested(self, hold_ms=2000):
        """True once the power button has been held for hold_ms. Call often."""
        if self.key.value():
            self._released = True
            self._pressed_at = None
            return False
        if not self._released:
            return False
        now = time.ticks_ms()
        if self._pressed_at is None:
            self._pressed_at = now
        return time.ticks_diff(now, self._pressed_at) >= hold_ms

    def off(self):
        """Release the latch once the button is let go. Returns only on USB power."""
        while not self.key.value():
            time.sleep_ms(20)
        self.latch.value(0)
        time.sleep(1)
        self.latch.value(1)
        self._pressed_at = None
