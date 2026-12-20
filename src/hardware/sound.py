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


def play_wav(path):
    """Play a 16-bit PCM WAV file, blocking. Returns False if the file is
    missing or not playable, so the caller can fall back to a beep."""
    try:
        f = open(path, "rb")
    except OSError:
        return False
    try:
        header = f.read(12)
        if header[:4] != b"RIFF" or header[8:12] != b"WAVE":
            return False
        channels = rate = 0
        while True:
            chunk = f.read(8)
            if len(chunk) < 8:
                return False
            size = int.from_bytes(chunk[4:8], "little")
            if chunk[:4] == b"fmt ":
                fmt = f.read(size)
                channels = int.from_bytes(fmt[2:4], "little")
                rate = int.from_bytes(fmt[4:8], "little")
                if int.from_bytes(fmt[0:2], "little") != 1 or int.from_bytes(fmt[14:16], "little") != 16:
                    return False
            elif chunk[:4] == b"data":
                break
            else:
                f.seek(size + (size & 1), 1)
        if channels not in (1, 2) or not rate:
            return False
        audio = I2S(
            0,
            sck=Pin(config.PIN_I2S_BCK),
            ws=Pin(config.PIN_I2S_LRCK),
            sd=Pin(config.PIN_I2S_DIN),
            mode=I2S.TX,
            bits=16,
            format=I2S.STEREO if channels == 2 else I2S.MONO,
            rate=rate,
            ibuf=8192,
        )
        try:
            buf = bytearray(2048)
            view = memoryview(buf)
            while size > 0:
                n = f.readinto(buf)
                if not n:
                    break
                n = min(n, size)
                audio.write(view[:n])
                size -= n
            silence = bytearray(2048)
            for _ in range(4):  # flush the tail out of the I2S buffer
                audio.write(silence)
        finally:
            audio.deinit()
        return True
    finally:
        f.close()


def startup_beep():
    """BBC Micro style power-on sound: a low "boo" then the higher "beep"."""
    play(((258, 350), (516, 300)))
