"""Speaker test: plays three rising beeps through the PCM5101 I2S DAC.

Run from the host:  uvx mpremote run prototyping/speaker_test.py

Needs a speaker plugged into the board's speaker connector.
"""
import math
import struct
import time

from machine import I2S, Pin

PIN_BCK = 48
PIN_LRCK = 38
PIN_DIN = 47

RATE = 22050
VOLUME = 0.3  # 0..1


def tone(freq, ms):
    """One stereo 16-bit buffer holding a whole number of cycles, repeated."""
    n = RATE // freq
    cycle = bytearray(n * 4)
    for i in range(n):
        v = int(32767 * VOLUME * math.sin(2 * math.pi * i / n))
        struct.pack_into("<hh", cycle, i * 4, v, v)
    for _ in range(freq * ms // 1000):
        audio.write(cycle)


audio = I2S(
    0,
    sck=Pin(PIN_BCK),
    ws=Pin(PIN_LRCK),
    sd=Pin(PIN_DIN),
    mode=I2S.TX,
    bits=16,
    format=I2S.STEREO,
    rate=RATE,
    ibuf=8192,
)
silence = bytearray(2048)
try:
    for freq in (440, 660, 880):
        print("tone %d Hz" % freq)
        tone(freq, 400)
        for _ in range(4):
            audio.write(silence)
    time.sleep_ms(300)
finally:
    audio.deinit()
print("done")
