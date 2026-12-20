# Hold the soft-latch power circuit on. Without this the board only stays
# powered from the battery while the power button is physically held down.
from machine import Pin

PWR_LATCH = Pin(7, Pin.OUT, value=1)
