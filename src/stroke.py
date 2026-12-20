"""Stroke detection from the unit's own accelerometer.

The boat surges forward once per stroke. The unit is fixed to the seat with
the screen facing aft, so the fore-and-aft direction is the level part of
the line through the screen. The detector finds gravity, takes the
acceleration along that fore-and-aft line, smooths it and counts one stroke
per swing from one side of zero to the other.

Pure logic: runs on the unit and on a computer (tools/read_log.py replays a
logged outing through it). Not yet tuned against data from a real outing.
"""
import struct

_SAMPLE_BYTES = 12
_DECIMATE = 4  # samples averaged together before filtering
_GRAVITY_TAU_S = 4.0
_SMOOTH_TAU_S = 0.25
_ENVELOPE_TAU_S = 6.0
_THRESHOLD_OF_PEAK = 0.35
_RATE_STROKES = 3  # stroke rate is averaged over this many strokes
_LOST_S = 6.0  # no stroke for this long: rate unknown


class StrokeDetector:
    def __init__(self, sample_hz, lsb_per_g, min_g=0.03, max_spm=60):
        self._dt = _DECIMATE / sample_hz
        self._scale = 1 / (lsb_per_g * _DECIMATE)
        self._min_g = min_g
        self._min_interval = 60 / max_spm
        self._gravity_k = self._dt / _GRAVITY_TAU_S
        self._smooth_k = self._dt / (_SMOOTH_TAU_S + self._dt)
        self._decay = 1 - self._dt / _ENVELOPE_TAU_S
        self._sum = [0, 0, 0]
        self._count = 0
        self._g = None
        self._s = 0.0
        self._env = 0.0
        self._armed = False
        self._t = 0.0  # seconds of data seen
        self._last = None  # time of the last stroke
        self._intervals = []
        self.strokes = 0
        self.surge_g = 0.0  # latest smoothed fore-and-aft acceleration

    @property
    def rate(self):
        """Strokes per minute over the last few strokes, or None."""
        if not self._intervals or self._t - self._last > _LOST_S:
            return None
        return 60 * len(self._intervals) / sum(self._intervals)

    def feed(self, samples):
        """Take a block of raw samples ("<6h" each). Returns the number of
        strokes detected in it."""
        found = 0
        acc = self._sum
        for pos in range(0, len(samples) - _SAMPLE_BYTES + 1, _SAMPLE_BYTES):
            ax, ay, az = struct.unpack_from("<3h", samples, pos)
            acc[0] += ax
            acc[1] += ay
            acc[2] += az
            self._count += 1
            if self._count == _DECIMATE:
                self._count = 0
                k = self._scale
                found += self._step(acc[0] * k, acc[1] * k, acc[2] * k)
                acc[0] = acc[1] = acc[2] = 0
        return found

    def _step(self, ax, ay, az):
        self._t += self._dt
        g = self._g
        if g is None:
            self._g = [ax, ay, az]
            return 0
        k = self._gravity_k
        g[0] += k * (ax - g[0])
        g[1] += k * (ay - g[1])
        g[2] += k * (az - g[2])
        gx, gy, gz = g
        g2 = gx * gx + gy * gy + gz * gz
        if g2 < 0.01:
            return 0
        dx, dy, dz = ax - gx, ay - gy, az - gz
        # Fore-and-aft: the screen's axis (z) with its vertical part removed.
        # If the screen is lying nearly flat, use the board's long axis (y)
        # instead: the bottom of the screen then points at the cox.
        level2 = 1 - gz * gz / g2
        if level2 > 0.1:
            surge = (dz - (dx * gx + dy * gy + dz * gz) * gz / g2) / level2**0.5
        else:
            level2 = 1 - gy * gy / g2
            surge = (dy - (dx * gx + dy * gy + dz * gz) * gy / g2) / level2**0.5

        s = self._s = self._s + self._smooth_k * (surge - self._s)
        self.surge_g = s
        self._env = max(abs(s), self._env * self._decay)
        threshold = max(self._min_g, self._env * _THRESHOLD_OF_PEAK)
        if s < -threshold:
            self._armed = True
        elif s > threshold and self._armed:
            last = self._last
            if last is None or self._t - last >= self._min_interval:
                self._armed = False
                self._last = self._t
                self.strokes += 1
                if last is not None:
                    interval = self._t - last
                    if interval > _LOST_S:
                        self._intervals = []
                    else:
                        self._intervals.append(interval)
                        if len(self._intervals) > _RATE_STROKES:
                            self._intervals.pop(0)
                return 1
        return 0
