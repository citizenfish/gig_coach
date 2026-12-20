from machine import UART

import config

_KNOT_MPS = 0.514444
_HISTORY_MS = 10_000


def _checksum_ok(sentence):
    star = sentence.rfind(b"*")
    if star < 0:
        return False
    total = 0
    for c in sentence[1:star]:
        total ^= c
    try:
        return total == int(sentence[star + 1 : star + 3], 16)
    except ValueError:
        return False


class GPS:
    """Reads NMEA sentences from the GPS module without blocking, and keeps
    the latest speed."""

    def __init__(self):
        self.uart = UART(
            1, baudrate=9600, rx=config.PIN_GPS_RX, tx=config.PIN_GPS_TX, rxbuf=4096, timeout=0
        )
        self._partial = b""
        self._fix_at = None
        self._speeds = []  # (ms, metres per second) for the last few seconds
        self.satellites = 0
        self.utc = None  # date and time of the latest fix, as text

    def sentences(self, now):
        """Return the complete sentences received since the last call, and
        take the speed from them. now is the time in ms."""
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
                self._parse(p, now)
        return out

    def _parse(self, sentence, now):
        kind = sentence[3:6]
        if kind != b"RMC" and kind != b"GGA":
            return
        if not _checksum_ok(sentence):
            return
        f = sentence.split(b",")
        try:
            if kind == b"GGA":
                self.satellites = int(f[7] or 0)
            elif f[2] == b"A":
                self._speeds.append((now, float(f[7]) * _KNOT_MPS))
                self._fix_at = now
                t, d = f[1].decode(), f[9].decode()
                if len(t) >= 6 and len(d) == 6:
                    self.utc = "20%s-%s-%sT%s:%s:%sZ" % (d[4:6], d[2:4], d[0:2], t[0:2], t[2:4], t[4:6])
                while now - self._speeds[0][0] > _HISTORY_MS:
                    self._speeds.pop(0)
        except (ValueError, IndexError):
            pass

    def has_fix(self, now):
        return self._fix_at is not None and now - self._fix_at <= config.GPS_STALE_MS

    def speed(self, now):
        """Latest speed in metres per second; 0 without a fix or when the
        figure is too small to be real movement."""
        if not self.has_fix(now):
            return 0.0
        v = self._speeds[-1][1]
        return v if v >= config.GPS_MIN_SPEED else 0.0

    def average_speed(self, now, window_ms):
        """Mean speed over the last window_ms, or None without a fix."""
        if not self.has_fix(now):
            return None
        total = n = 0
        for t, v in self._speeds:
            if now - t <= window_ms:
                total += v
                n += 1
        if not n:
            return self._speeds[-1][1]
        return total / n
