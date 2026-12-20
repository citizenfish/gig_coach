"""Session presets and the session state machine.

Pure logic with no hardware access, so it also runs under ordinary Python.
Times are milliseconds from any steadily increasing clock.
"""
import json

SELECT = "select"
COUNTDOWN = "countdown"
RUNNING = "running"
FINISHED = "finished"

DEFAULT_PRESETS = [
    {"name": "JUST ROW", "distance_m": None, "rate_target": None},
    {"name": "500m", "distance_m": 500, "rate_target": None},
    {"name": "1km TT", "distance_m": 1000, "rate_target": None},
    {"name": "2km TT", "distance_m": 2000, "rate_target": None},
]


def load_presets(path="sessions.json"):
    """Read presets from a JSON file, falling back to the defaults if the
    file is missing or unusable."""
    try:
        with open(path) as f:
            raw = json.load(f)
        presets = [
            {
                "name": str(p["name"]),
                "distance_m": p.get("distance_m"),
                "rate_target": p.get("rate_target"),
            }
            for p in raw
        ]
        return presets or DEFAULT_PRESETS
    except (OSError, ValueError, KeyError, TypeError):
        return DEFAULT_PRESETS


class SessionController:
    """Select a preset, count down, run, finish.

    Buttons call press_next() and press_start(); the main loop calls update()
    often. update() returns events for the caller to turn into sounds:
    ("tick", seconds_left), ("go",), ("split", number), ("finish",).
    """

    def __init__(self, presets, countdown_s=10, split_m=500):
        self.presets = presets
        self.countdown_s = countdown_s
        self.split_m = split_m
        self.index = 0
        self.state = SELECT
        self._reset_run()

    def _reset_run(self):
        self.distance_m = 0.0
        self.elapsed_ms = 0
        self.countdown_left = self.countdown_s
        self._t0 = 0
        self._last = 0
        self._last_tick = None
        self._splits = 0
        self._rate_sum = 0.0
        self._rate_ms = 0

    @property
    def preset(self):
        return self.presets[self.index]

    @property
    def target_m(self):
        return self.preset["distance_m"]

    @property
    def elapsed_s(self):
        return self.elapsed_ms / 1000

    @property
    def remaining_m(self):
        if self.target_m is None:
            return None
        return max(self.target_m - self.distance_m, 0)

    @property
    def avg_pace_s(self):
        """Average seconds per 500 m, or None before any distance is covered."""
        if self.distance_m < 1:
            return None
        return self.elapsed_ms / 1000 / self.distance_m * 500

    @property
    def avg_rate(self):
        if not self._rate_ms:
            return None
        return self._rate_sum / self._rate_ms

    def press_next(self):
        if self.state == SELECT:
            self.index = (self.index + 1) % len(self.presets)

    def press_start(self, now):
        if self.state == SELECT:
            self._reset_run()
            self._t0 = now
            self.state = COUNTDOWN
        elif self.state == COUNTDOWN:
            self.state = SELECT  # cancel
        elif self.state == RUNNING:
            self.state = FINISHED  # stopped early
        else:
            self.state = SELECT

    def update(self, now, speed_mps, rate):
        """Advance to time now. speed_mps is boat speed; rate is strokes per
        minute or None."""
        events = []
        if self.state == COUNTDOWN:
            since = now - self._t0
            if since < self.countdown_s * 1000:
                left = self.countdown_s - since // 1000
                self.countdown_left = left
                if left != self._last_tick:
                    self._last_tick = left
                    events.append(("tick", left))
                return events
            # The run starts exactly when the countdown ends, however late
            # this call is.
            self._last = self._t0 + self.countdown_s * 1000
            self._t0 = self._last
            self.countdown_left = 0
            self.state = RUNNING
            events.append(("go",))

        if self.state == RUNNING:
            dt_ms = now - self._last
            self._last = now
            self.distance_m += speed_mps * dt_ms / 1000
            self.elapsed_ms = now - self._t0
            if rate is not None:
                self._rate_sum += rate * dt_ms
                self._rate_ms += dt_ms

            target = self.target_m
            if target is not None and self.distance_m >= target:
                # Take back the time spent past the line.
                if speed_mps > 0:
                    self.elapsed_ms -= int((self.distance_m - target) / speed_mps * 1000)
                self.distance_m = float(target)
                self.state = FINISHED
                events.append(("finish",))
            else:
                splits = int(self.distance_m // self.split_m)
                if splits > self._splits:
                    self._splits = splits
                    events.append(("split", splits))
        return events
