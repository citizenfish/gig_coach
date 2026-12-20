import config
from ui.segments import draw_number, draw_number_right, draw_text, text_width

_MARGIN = 8
_RIGHT = config.SCREEN_W - _MARGIN

# Large rows: pace and stroke rate.
_BIG_W, _BIG_H, _BIG_T, _BIG_GAP = 60, 96, 14, 8
_PACE_Y = 22
_RATE_Y = 146

# Bottom row: distance and time.
_SMALL_W, _SMALL_H, _SMALL_T, _SMALL_GAP = 18, 44, 5, 3
_BOTTOM_Y = 270


def _format_pace(seconds):
    if seconds is None or seconds >= 600:
        return "-:--"
    seconds = int(seconds + 0.5)
    return "%d:%02d" % (seconds // 60, seconds % 60)


def _format_time(seconds):
    seconds = int(seconds)
    if seconds >= 3600:
        return "%d:%02d:%02d" % (seconds // 3600, seconds // 60 % 60, seconds % 60)
    return "%02d:%02d" % (seconds // 60, seconds % 60)


def _pace_color(seconds):
    if seconds is None or seconds >= 600:
        return config.WHITE
    seconds = int(seconds + 0.5)  # judge the value as displayed
    if seconds > config.PACE_RED_S:
        return config.RED
    if seconds > config.PACE_AMBER_S:
        return config.AMBER
    return config.GREEN


def _rate_color(rate, target):
    if rate is None or target is None:
        return config.YELLOW
    diff = int(rate + 0.5) - target
    if diff < -config.RATE_TARGET_TOLERANCE:
        return config.RED
    if diff > config.RATE_TARGET_TOLERANCE:
        return config.AMBER
    return config.GREEN


class MainScreen:
    """The on-water screen: pace per 500 m, stroke rate, distance and time."""

    def __init__(self, display):
        self.display = display

    def render(
        self,
        pace_s,
        rate,
        distance_m,
        time_s,
        rate_target=None,
        status="",
        status_color=config.GREY,
        battery_pct=None,
        dist_label="DIST m",
    ):
        """pace_s: seconds per 500 m, or None when not moving.
        rate: strokes per minute, or None when not rowing.
        rate_target: the session's target stroke rate, or None for no target."""
        fb = self.display.fb
        fb.fill(config.BLACK)

        # Pace
        draw_text(fb, "PACE", _MARGIN, 2, config.GREY)
        draw_text(fb, "/500m", _RIGHT - text_width("/500m"), 2, config.GREY)
        draw_number(fb, _format_pace(pace_s), _MARGIN, _PACE_Y, _BIG_W, _BIG_H, _BIG_T, _BIG_GAP, _pace_color(pace_s))
        fb.hline(0, 122, config.SCREEN_W, config.GREY)

        # Stroke rate, with status and battery in the spare space beside it
        draw_text(fb, "RATE", _MARGIN, 127, config.GREY)
        rate_text = "--" if rate is None else "%2d" % min(int(rate + 0.5), 99)
        draw_number(fb, rate_text, _MARGIN, _RATE_Y, _BIG_W, _BIG_H, _BIG_T, _BIG_GAP, _rate_color(rate, rate_target))
        draw_text(fb, "spm", 148, _RATE_Y + _BIG_H - 16, config.GREY)
        if status:
            draw_text(fb, status, _RIGHT - text_width(status), _RATE_Y, status_color)
        if battery_pct is not None:
            bat = "%d%%" % battery_pct
            draw_text(fb, bat, _RIGHT - text_width(bat), _RATE_Y + 22, config.RED if battery_pct < 20 else config.GREY)
        if rate_target is not None:
            tgt = "TGT %d" % rate_target
            draw_text(fb, tgt, _RIGHT - text_width(tgt), _RATE_Y + 44, config.GREY)
        fb.hline(0, 246, config.SCREEN_W, config.GREY)

        # Distance and time
        draw_text(fb, dist_label, _MARGIN, 251, config.GREY)
        draw_text(fb, "TIME", _RIGHT - text_width("TIME"), 251, config.GREY)
        dist_text = "%d" % min(int(distance_m), 99999)
        draw_number(fb, dist_text, _MARGIN, _BOTTOM_Y, _SMALL_W, _SMALL_H, _SMALL_T, _SMALL_GAP, config.WHITE)
        draw_number_right(
            fb, _format_time(time_s), _RIGHT, _BOTTOM_Y, _SMALL_W, _SMALL_H, _SMALL_T, _SMALL_GAP, config.WHITE
        )

        self.display.update()
