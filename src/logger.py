"""Raw data logging to the SD card.

One numbered folder per time the unit is switched on (an "outing"), under
config.LOG_ROOT. Everything is stamped with milliseconds since power-on.

    meta.json    what the files contain and the sensor scale factors
    imu.bin      accelerometer and gyroscope samples, in blocks: a 6-byte
                 header "<IH" (time the block was read in ms, sample count)
                 then 12 bytes per sample "<6h" (ax, ay, az, gx, gy, gz).
                 The last sample of a block was taken just before the
                 block's time; the rest precede it at the sample rate.
    gps.txt      one line per GPS sentence: "ms,sentence"
    events.csv   one line per event: "ms,event,detail"
    strokes.csv  one line per detected stroke: time, stroke rate, boat speed
                 and session distance at that moment

tools/read_log.py turns a folder into CSV files on a computer.
"""
import json
import os
import struct
import time

import config
from hardware import imu


def _next_dir(root):
    try:
        os.mkdir(root)
    except OSError:
        pass  # already there
    highest = 0
    for name in os.listdir(root):
        try:
            highest = max(highest, int(name))
        except ValueError:
            pass
    path = "%s/%04d" % (root, highest + 1)
    os.mkdir(path)
    return path, highest + 1


class OutingLog:
    """Writes one outing's files. If the card fails, logging stops quietly
    and `ok` goes False; the unit carries on without it."""

    def __init__(self, root=config.LOG_ROOT):
        self.ok = False
        self.number = 0
        self.imu_samples = 0
        self._header = bytearray(6)
        self._last_flush = 0
        try:
            self.path, self.number = _next_dir(root)
            with open(self.path + "/meta.json", "w") as f:
                json.dump(
                    {
                        "format": 1,
                        "imu_sample_hz": imu.SAMPLE_HZ,
                        "acc_lsb_per_g": imu.ACC_LSB_PER_G,
                        "gyro_lsb_per_dps": imu.GYRO_LSB_PER_DPS,
                    },
                    f,
                )
            self._imu = open(self.path + "/imu.bin", "wb")
            self._gps = open(self.path + "/gps.txt", "wb")
            self._events = open(self.path + "/events.csv", "wb")
            self._strokes = open(self.path + "/strokes.csv", "wb")
            self._strokes.write(b"ms,rate_spm,speed_mps,distance_m\n")
            self._events.write(b"ms,event,detail\n")
            self._events.flush()
            self.ok = True
        except OSError:
            pass

    def _fail(self):
        self.ok = False

    def imu(self, ms, samples):
        if not self.ok or not samples:
            return
        n = len(samples) // imu.SAMPLE_BYTES
        struct.pack_into("<IH", self._header, 0, ms, n)
        try:
            self._imu.write(self._header)
            self._imu.write(samples)
            self.imu_samples += n
        except OSError:
            self._fail()

    def gps(self, ms, sentence):
        if not self.ok:
            return
        try:
            self._gps.write(b"%d," % ms)
            self._gps.write(sentence)
            self._gps.write(b"\n")
        except OSError:
            self._fail()

    def stroke(self, ms, rate, speed_mps, distance_m):
        if not self.ok:
            return
        try:
            self._strokes.write(
                ("%d,%s,%.2f,%.1f\n" % (ms, "" if rate is None else "%.1f" % rate, speed_mps, distance_m)).encode()
            )
        except OSError:
            self._fail()

    def event(self, ms, name, detail=""):
        """Events are rare and important, so they go to the card at once."""
        if not self.ok:
            return
        try:
            self._events.write(("%d,%s,%s\n" % (ms, name, detail)).encode())
            self._events.flush()
        except OSError:
            self._fail()

    def service(self, ms):
        """Call often. Pushes buffered data to the card every few seconds."""
        if not self.ok or time.ticks_diff(ms, self._last_flush) < config.LOG_FLUSH_MS:
            return
        self._last_flush = ms
        try:
            self._imu.flush()
            self._gps.flush()
            self._strokes.flush()
        except OSError:
            self._fail()

    def close(self):
        if not self.ok:
            return
        self.ok = False
        for f in (self._imu, self._gps, self._events, self._strokes):
            try:
                f.close()
            except OSError:
                pass
