"""Turn an outing folder from the SD card into CSV files.

    python3 tools/read_log.py /Volumes/CARD/gig/0007

Writes imu.csv (time in ms, acceleration in g, rotation in degrees per
second) and gps.csv next to the originals, and prints a summary. It also
runs the accelerometer data through the firmware's stroke detector again,
so changes to src/stroke.py can be tried against a real outing.
"""
import json
import pathlib
import struct
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "src"))
from stroke import StrokeDetector  # noqa: E402


def read_imu(folder, meta):
    data = (folder / "imu.bin").read_bytes()
    step_ms = 1000 / meta["imu_sample_hz"]
    acc, gyro = meta["acc_lsb_per_g"], meta["gyro_lsb_per_dps"]
    rows, blocks, pos = [], [], 0
    while pos + 6 <= len(data):
        ms, n = struct.unpack_from("<IH", data, pos)
        pos += 6
        if pos + n * 12 > len(data):
            break  # power was cut mid-block
        blocks.append((ms, n))
        for i in range(n):
            v = struct.unpack_from("<6h", data, pos + i * 12)
            t = ms - (n - 1 - i) * step_ms
            rows.append((t, v[0] / acc, v[1] / acc, v[2] / acc, v[3] / gyro, v[4] / gyro, v[5] / gyro))
        pos += n * 12
    return rows, blocks


def replay_strokes(folder, meta):
    data = (folder / "imu.bin").read_bytes()
    detector = StrokeDetector(meta["imu_sample_hz"], meta["acc_lsb_per_g"])
    times, pos = [], 0
    while pos + 6 <= len(data):
        ms, n = struct.unpack_from("<IH", data, pos)
        pos += 6
        if detector.feed(data[pos : pos + n * 12]):
            times.append((ms, detector.rate))
        pos += n * 12
    print("strokes replayed with the current detector: %d" % detector.strokes)
    with open(folder / "strokes_replay.csv", "w") as f:
        f.write("ms,rate_spm\n")
        for ms, rate in times:
            f.write("%d,%s\n" % (ms, "" if rate is None else "%.1f" % rate))


def main():
    folder = pathlib.Path(sys.argv[1])
    meta = json.loads((folder / "meta.json").read_text())
    rows, blocks = read_imu(folder, meta)
    with open(folder / "imu.csv", "w") as f:
        f.write("ms,ax_g,ay_g,az_g,gx_dps,gy_dps,gz_dps\n")
        for r in rows:
            f.write("%.1f,%.4f,%.4f,%.4f,%.2f,%.2f,%.2f\n" % r)
    if blocks:
        span = (blocks[-1][0] - blocks[0][0]) / 1000
        counted = sum(n for _, n in blocks[1:])
        print("imu: %d samples in %d blocks over %.1f s" % (len(rows), len(blocks), span))
        if span > 0:
            print("     %.1f samples per second" % (counted / span))
        full = sum(1 for _, n in blocks if n >= 128)
        gaps = [b[0] - a[0] for a, b in zip(blocks, blocks[1:])]
        print("     full blocks (samples lost): %d, longest gap between reads: %d ms" % (full, max(gaps, default=0)))

    lines = (folder / "gps.txt").read_text(errors="replace").splitlines()
    with open(folder / "gps.csv", "w") as f:
        f.write("ms,sentence\n")
        for line in lines:
            f.write(line + "\n")
    kinds = {}
    for line in lines:
        kind = line.split(",")[1][3:6] if line.count(",") else "?"
        kinds[kind] = kinds.get(kind, 0) + 1
    print("gps: %d sentences %s" % (len(lines), kinds))

    logged = folder / "strokes.csv"
    if logged.exists():
        print("strokes logged on the unit: %d" % (len(logged.read_text().splitlines()) - 1))
    replay_strokes(folder, meta)

    events = (folder / "events.csv").read_text().splitlines()[1:]
    print("events: %d" % len(events))
    for e in events:
        print("    ", e)


if __name__ == "__main__":
    main()
