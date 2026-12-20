from machine import I2S, Pin

import config

_RATE = 22050


def play(notes, volume=0.3):
    """Play square-wave notes, blocking. notes is a sequence of (hz, ms);
    a frequency of 0 is a rest."""
    amp = int(32767 * volume)
    audio = I2S(
        0,
        sck=Pin(config.PIN_I2S_BCK),
        ws=Pin(config.PIN_I2S_LRCK),
        sd=Pin(config.PIN_I2S_DIN),
        mode=I2S.TX,
        bits=16,
        format=I2S.STEREO,
        rate=_RATE,
        ibuf=8192,
    )
    silence = bytearray(2048)
    try:
        for freq, ms in notes:
            if not freq:
                for _ in range(_RATE * 4 * ms // 1000 // len(silence)):
                    audio.write(silence)
                continue
            n = _RATE // freq
            cycle = bytearray(n * 4)
            for i in range(n):
                v = amp if i < n // 2 else -amp
                cycle[i * 4] = cycle[i * 4 + 2] = v & 0xFF
                cycle[i * 4 + 1] = cycle[i * 4 + 3] = (v >> 8) & 0xFF
            for _ in range(freq * ms // 1000):
                audio.write(cycle)
        for _ in range(5):  # flush the tail out of the I2S buffer
            audio.write(silence)
    finally:
        audio.deinit()


def startup_beep():
    """BBC Micro style power-on sound: a low "boo" then the higher "beep"."""
    play(((258, 350), (516, 300)))
